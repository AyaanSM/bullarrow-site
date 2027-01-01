"""The sales behind a rating of Share Dilution Risk: what the filings of a year say was sold, and what came in after the newest report.

build_new_shares.py calls it after the ratings. deal_terms.py reads one filing, this file puts the filings of a company together: two filings on the same
sale are one sale, splits are taken out, and a sum that doesn't fit the price, the share count or the cash of the company is named but not counted.
data/share_deals_read.json has the few filings that were read by hand.
"""

import datetime
import gzip
import hashlib
import html
import json
import re
import threading
import time
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

import deal_terms
import new_shares
import sec_filings
import share_rights
import tool_data as data

ROOT = Path(__file__).resolve().parent
READ = json.loads((ROOT / "data" / "share_deals_read.json").read_text())  # {filing: [what it says, dollars, new shares, new warrants]}
SPLITS = ROOT / "data" / "split_history.csv.gz"
FILING = "https://www.sec.gov/Archives/edgar/data/{}"
LONGEST = 2_000_000  # letters of one filing
LEAST_READ = .9  # of the filings. Below it the ratings keep last week's sales
WORKERS, SPACING = 8, .14  # seconds between two requests. The SEC allows ten a second
QUARTER = datetime.timedelta(days=91)
PROSPECTUSES = ("424B5", "424B4", "424B3", "424B1", "424B2")
TURNS = ("notes", "preferred")  # what can turn into shares later
SAME_SALE, TOLD_AGAIN = 7, 30  # days between two filings on one sale, and when both name the same number of shares
FAR = (.3, 3.3)  # a price per share this far from those of the months around can't be right
DEAR = 2  # times the price, for shares sold privately without a price for one
FITS = (.55, 1.2)  # money against shares times price. Outside, a part was sold in another form
GREW = 1.35  # times the new shares that the next report shows at most
CLOSE = .05  # by how much two sums of the same may differ
ODD_COUNT = (.9, 4)  # times the count known before, for a newer one from the first page of a report
NEAR = 5  # days around the end of a quarter in which a private sale may or may not be in its cash
FEES = re.compile(r"filing_?fee|ex-?fil|ex[-_]?107", re.I)  # a page of fees, which the SEC's list names in place of the filing itself when it was the newest file
_turn, _last = threading.Lock(), [0.0]


# ---------------------------------------------------------------- reading

def rows_of(record):
    """[(day, form, items, number, document)] of the newest filings, as text. The newest first."""
    recent = record["filings"]["recent"]
    return [(day, form, items or "", number, f"{number.replace('-', '')}/{document}") for day, form, items, number, document in zip(recent["filingDate"], recent["form"], recent["items"], recent["accessionNumber"], recent["primaryDocument"])]


def wanted(record, end, level, day):
    """[(day, kind, filing)] to read of one company: its newest report, what it filed on sales in a year, and its agreements since the day of its figures."""
    ago, out, report = str(day - new_shares.YEAR), [], False
    for filed, form, items, _, path in rows_of(record):
        if form in ("10-Q", "10-K") and not report:
            report = True
            out.append((filed, "report", path))
        elif filed >= ago and form[:3] in ("S-3", "S-1") and not form.endswith(("MEF", "/A")):
            out.append((filed, "plan", path))
        elif filed >= ago and form[:5] in PROSPECTUSES and not (form[:5] == "424B2" and level < 2):  # at sound companies those are bonds
            out.append((filed, form[:5], path))
        elif filed >= ago and form == "8-K" and "3.02" in items:
            out.append((filed, "sold", path))
        elif filed > end and form == "8-K" and "1.01" in items:
            out.append((filed, "agreed", path))
    return out


def words(page):
    page = re.sub(r"(?is)<(script|style|ix:header)\b.*?</\1>", " ", page)
    page = re.sub(r"(?i)</(p|div|tr|h\d|li)>|<br\s*/?>", "\n", page)
    page = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r" ?\n\s*", "\n", re.sub(r"[ \t\xa0\r]+", " ", page)).strip()


def understood(kind, text):
    """What a filing says, short enough to keep."""
    if kind == "report":
        count = deal_terms.cover(text)
        return {"room": deal_terms.room(text), "drip": deal_terms.drip(text), "doubt": deal_terms.doubt(text), "lasts": deal_terms.lasts(text), "cover": count, "promised": deal_terms.promised(text, *(count or ())[1:])}
    if kind == "plan":
        return deal_terms.plan(text)
    return deal_terms.terms(kind if kind.startswith("424") else "8-K", text)


def ask(path):
    """The SEC's answer, or None."""
    for wait in (0, 3, 20):
        with _turn:
            time.sleep(max(0.0, _last[0] + SPACING - time.time()) + wait)
            _last[0] = time.time()
        try:
            answer = requests.get(FILING.format(path), headers=sec_filings.SEC_HEADERS, timeout=60)
            if answer.ok:
                return answer
        except requests.RequestException:
            pass
    return None


def fetch(path):
    answer = ask(path)
    return words(answer.content.decode("utf8", "replace"))[:LONGEST] if answer else None


def itself(names):
    """The filing among the files of its folder, [(name, size)]: the largest page that is no exhibit. None when there is none."""
    pages = [(size, name) for name, size in names if re.search(r"\.html?$", name, re.I) and not FEES.search(name) and not re.search(r"(?<![a-z])ex[-_]?\d|dex\d|^R\d+\.|index", name, re.I)]
    return max(pages)[1] if pages else None


def behind(path):
    """The filing that a page of fees belongs to. That page alone can't tell a sale from a plan to sell bit by bit: GameStop's for $15.1 billion was a plan."""
    folder = path.rsplit("/", 1)[0]
    answer = ask(f"{folder}/index.json")
    try:
        name = itself([(each["name"], int(each["size"] or 0)) for each in answer.json()["directory"]["item"]]) if answer else None
    except (ValueError, KeyError):
        name = None
    return name and f"{folder}/{name}"


def read_all(asked, file):
    """{filing: what it says} of [(filing with the company's number, kind)]. Under a page of fees stands what its filing says, and "main" is the address of that. file keeps them, so that a week later only the new ones are fetched. A change of deal_terms.py starts anew."""
    rules = hashlib.md5((ROOT / "deal_terms.py").read_bytes()).hexdigest()
    kept = json.loads(gzip.decompress(file.read_bytes())) if file.exists() else {}
    found = {path: kept["found"][path] for path, _ in asked if path in kept["found"]} if kept.get("rules") == rules else {}
    found = {path: says for path, says in found.items() if not FEES.search(path) or "main" in says}
    missing = [(path, kind) for path, kind in asked if path not in found]
    with ProcessPoolExecutor() as readers, ThreadPoolExecutor(WORKERS) as pool:
        def one(job):
            main = behind(job[0]) if FEES.search(job[0]) else None
            text = None if FEES.search(job[0]) and not main else fetch(main or job[0])
            says = readers.submit(understood, job[1], text).result() if text else None
            return job[0], says | {"main": main} if says and main else says
        found |= {path: says for path, says in pool.map(one, missing) if says}
    file.write_bytes(gzip.compress(json.dumps({"rules": rules, "found": found}, separators=(",", ":")).encode()))
    print(f"{len(asked):,} filings on sales, {len(missing):,} of them new, {sum(path not in found for path, _ in asked):,} not read", flush=True)
    return found


def rights_of(xml, end, shares):
    try:
        return share_rights.read(xml, end, shares)
    except (ElementTree.ParseError, AttributeError, KeyError):
        return None


def read_rights(asked, file):
    """{report: what can still turn into shares} of [(report with the company's number, last day of its figures, shares)], from the data of each report. file keeps them. A change of share_rights.py starts anew."""
    rules = hashlib.md5((ROOT / "share_rights.py").read_bytes()).hexdigest()
    kept = json.loads(gzip.decompress(file.read_bytes())) if file.exists() else {}
    found = {path: kept["found"][path] for path, *_ in asked if path in kept["found"]} if kept.get("rules") == rules else {}
    missing = [job for job in asked if job[0] not in found]
    with ProcessPoolExecutor() as readers, ThreadPoolExecutor(WORKERS) as pool:
        def one(job):
            answer = ask(re.sub(r"\.html?$", "_htm.xml", job[0]))
            return job[0], answer and readers.submit(rights_of, answer.content, *job[1:]).result()
        found |= {path: says for path, says in pool.map(one, missing) if says}
    file.write_bytes(gzip.compress(json.dumps({"rules": rules, "found": found}, separators=(",", ":")).encode()))
    print(f"{len(asked):,} reports on warrants and notes, {len(missing):,} of them new, {sum(path not in found for path, *_ in asked):,} not read", flush=True)
    return found


# ---------------------------------------------------------------- prices and splits, to check the sums with

def months(companies):
    """Closes at each month's end and the newest price, without dividends.

    Without the stocks that merged shares since their last count and seem to have lost nearly everything in one month of the last year: there the merger may be counted twice."""
    closes = data.load("monthly_closes").copy()
    closes.index = pd.to_datetime(closes.index)
    today = pd.Timestamp.today().normalize()
    stocks = data.load("stocks").set_index("ticker")
    if closes.index[-1] < today:
        closes.loc[today] = stocks["price"].reindex(closes.columns)
    last = closes.tail(14).ffill()
    worst, counted = (last / last.shift()).min(), (stocks["marketCap"] / stocks["price"]).reindex(closes.columns)
    odd = [ticker for ticker in closes.columns if ticker in companies and worst[ticker] < .15 and counted[ticker] < companies[ticker]["shares"] / 2]
    return closes.drop(columns=odd)


def splits():
    """{ticker: [(day, new shares for each old one)]}"""
    return {ticker: [(row.date, row.ratio) for row in some.itertuples()] for ticker, some in pd.read_csv(SPLITS).groupby("ticker")}


def since(day, split):
    """How many of today's shares one of that day is."""
    times = 1
    for when, ratio in split:
        if when > day:
            times *= ratio
    return times


def _apart(one, other):
    return (datetime.date.fromisoformat(other) - datetime.date.fromisoformat(one)).days


# ---------------------------------------------------------------- the sales of one company

def in_words(one):
    """[a sentence, kind, dollars of a plan] of a filing for the page, or None when it says nothing on a sale."""
    said = deal_terms.say(one)
    return [said, one["kind"], one["gross"] if one["kind"] == "bit by bit" else None] if said else None


def planned(one):
    """The same for a plan to sell. Its dollars are what the company itself may raise: nothing where only holders sell, None where the plan doesn't say."""
    shares = f" {deal_terms.short(one['shares'])}" if one["shares"] else " their"
    if one["who"] == "holders":
        return [f"Holders may resell{shares} shares. No money for the company", "resale", 0]
    own = f"The company may sell up to ${deal_terms.short(one['gross'])} of shares or other securities" if one["gross"] else "The company may sell shares or other securities"
    return [f"{own}. Holders may resell{shares} shares too" if one["who"] == "both" else own, "both" if one["who"] == "both" else "plan", one["gross"]]


def promises(read, tagged, shares):
    """[{kind: shares}, whether these may be only some] of warrants, options, stock awards and convertible papers, from the notes of the report. None where they can't be told or don't fit the sum that the report has in its data."""
    kinds, sure = read or ({}, 0)
    whole = sum(kinds.values())
    if not kinds or whole > deal_terms.MOST * shares or tagged and sure < 2 and abs(whole / tagged - 1) > CLOSE or tagged and whole < tagged * (1 - CLOSE):
        return None
    return [kinds, int(sure < 2 and not tagged)]


def together(filings):
    """The filings of a year, those on the same sale in one list."""
    groups = []
    for filed, form, path, one in sorted(filings, key=lambda each: each[:3]):
        money = deal_terms.money(one) or 0
        if one["kind"] not in ("sale", "private", *TURNS) or not money and not (one["kind"] == "sale" and one["shares"]):
            continue
        private = form == "sold"
        sure = bool(one["price"] and one["shares"] and one["gross"]) if private else bool(one["net"] or one["price"] and one["shares"])
        row = {"day": filed, "path": path, "shares": one["shares"], "price": one["price"], "money": money, "net": bool(one["net"]), "warrants": one["warrants"], "sure": sure, "public": one["kind"] == "sale" or one["kind"] in TURNS and not private, "quiet": one.get("quiet"), "years": one.get("years"), "kind": one["kind"]}
        last = groups and groups[-1][-1]
        near = last and _apart(last["day"], filed) <= SAME_SALE and (last["public"] != row["public"] or abs(last["money"] / (money or 1) - 1) < .25)
        if near or last and row["shares"] and row["shares"] == last["shares"] and _apart(last["day"], filed) <= TOLD_AGAIN:
            groups[-1].append(row)
        else:
            groups.append([row])
    return groups


def sales_of(filings, company, prices, split):
    """One line for each sale of the past year, the newest first. "counted" are those that came after the day of the figures and are clear enough, "maybe" the dollars of those that aren't.

    company has end, cover (the day of its newest share count), cash, used (in a year, with equipment), level and counts, prices is [(month's end, price)]."""
    end, by_hand, out = company["end"], [filed for filed, _, path, _ in filings if path in READ], []
    for group in together(filings):
        best = dict(max(group, key=lambda row: (row["sure"], row["public"], bool(row["price"]), row["money"])))
        warrants, times = next((row["warrants"] for row in group if row["warrants"]), None), since(best["day"], split)
        place = next((place for place, (month, _) in enumerate(prices) if month >= best["day"]), len(prices) - 1)
        near = [price for _, price in prices[max(0, place - 2):place + 2] if price]
        each = best["money"] / best["shares"] / times if best["shares"] and best["money"] else None
        dear = bool(each and near and not best["price"] and not best["public"] and best["kind"] not in TURNS and each > DEAR * max(near))  # nobody pays twice the price: a loan with a few shares on top, Genelux in December 2026
        if dear or each and near and not min(near) * FAR[0] <= each <= max(near) * FAR[1]:
            best |= {"shares": None, "price": None, "sure": False}
        elif best["shares"] and not best["price"]:
            best["price"] = next((row["price"] for row in group if row["price"] and row["shares"] == best["shares"]), None)
        turns = best["kind"] in TURNS
        if turns and best["price"] and near and best["price"] / times > 4 * max(near):
            best["price"] = None
        after, read = _apart(end, best["day"]), any(abs(_apart(best["day"], filed)) <= SAME_SALE for filed in by_hand)
        new = after > 0 and not (not best["public"] and after <= NEAR)
        clear, most = bool(new and best["sure"] and (not turns or best["public"])), max(row["money"] for row in group)
        unsure = (new or not best["public"] and abs(after) <= NEAR and best["money"] > .25 * company["cash"]) and not read and (not (best["sure"] and (not turns or best["public"])) or most > 1.5 * best["money"])
        out.append(best | {"shares": best["shares"] and round(best["shares"] * times), "price": best["price"] and round(best["price"] / times, 4), "money": round(best["money"]), "warrants": warrants and [round(warrants[0] * times), [round(price / times, 4) for price in warrants[1]]],
                           "quiet": next((row["quiet"] for row in group if row["quiet"]), None), "years": next((row["years"] for row in group if row["years"] and row["warrants"]), None), "counted": clear and not read, "since_cover": best["day"] > company["cover"], "maybe": max(1, round(most - (best["money"] if clear else 0))) if unsure else 0, "odd": dear})
    counts = sorted((day, count * since(day, split)) for day, count in company["counts"])
    for sale in out:
        before, later = [count for day, count in counts if day <= sale["day"]], [count for day, count in counts if _apart(sale["day"], day) >= 25]
        if sale["kind"] not in TURNS and sale["shares"] and before and later and sale["shares"] > GREW * max(later[0] - before[-1], 0) + .03 * before[-1]:  # more than the count grew by until the next report
            sale |= {"sure": False, "counted": False, "odd": True}
        if sale["shares"] and sale["price"] and sale["money"] and not FITS[0] <= sale["money"] / (sale["shares"] * sale["price"]) <= FITS[1]:
            sale |= {"shares": None, "price": None, "sure": False}
        if not sale["public"] and not sale["odd"] and company["level"] and not sale["maybe"] and sale["money"] > 1.25 * (company["cash"] + max(0, company["used"])) + 1e6:  # its cash has no room for it
            sale |= {"sure": False, "counted": False, "odd": True}
    return out[::-1]


def newer(record, report_day, end):
    """[[day, filing, kind]] of what came after the newest report: agreements, and sales since the day of its figures. One a day, the newest first."""
    found = {}
    for filed, form, items, _, path in rows_of(record):
        items = items.split(",")
        private, terms = form == "8-K" and "3.02" in items and filed > end, form[:5] in ("424B5", "424B4") and filed > end
        if private or terms or form == "8-K" and "1.01" in items and filed > report_day:
            kind = "private sale" if "3.02" in items else "agreement" if form == "8-K" else "terms of a sale"
            if filed not in found or kind != "agreement" and found[filed][2] == "agreement":
                found[filed] = [filed, path, kind]
    for filed, *_, path in rows_of(record):
        if path in READ:
            found[filed] = [filed, path, "agreement"]
    return sorted(found.values(), reverse=True)


def what_if(company, look, model):
    """[[a change, the chance with it]], to show what the rating hangs on."""
    chance = lambda **change: new_shares.true_chance({**look, **change}, model)
    quiet, used = {"takedowns": 0, "resales": 0, "private": 0, "s1": 0}, -look["operating"]
    out = [["No new sale plan and no private sale for a year", chance(**quiet)], ["Its share count had not grown, and no sale plan", chance(grown=1.0, **quiet)]]
    if used > 0:
        out.append(["Losses and cash use halved", chance(**with_cash(look, look["cash"], -used / 2), profit=look["profit"] + used / 2 if look["profit"] is not None else None)])
        out.append(["A year of cash comes in without new shares", chance(**with_cash(look, look["cash"] + used))])
        if look["cash"] > used / 4:
            out.append(["Three more months like the last ones, no money raised", chance(**with_cash(look, look["cash"] - used / 4))])
    return out


def with_cash(look, cash, operating=None):
    operating, more = look["operating"] if operating is None else operating, cash - look["cash"]
    return {"cash": cash, "assets": max(look["assets"] + more, 1e6), "equity": None if look["equity"] is None else look["equity"] + more, "operating": operating, "months": cash / -operating * 12 if operating < 0 else None}


def told(company, record, one, found, prices, split, day, model):
    """All that the page shows of a company besides its rating. company is a new_shares.Company, one its rating from build_new_shares.entry, found what its filings say."""
    cik, end, pro, look = one["cik"], one["end"], one["pro"], company.look(day)
    look_of_report = dict(look)
    filings = [(filed, kind, path, found[f"{cik}/{path}"]) for filed, kind, path in wanted(record, end, one["level"], day) if f"{cik}/{path}" in found]
    report = next((each for each in filings if each[1] == "report"), None)
    says = report[3] if report else {"room": None, "doubt": False, "lasts": None}
    about = [each for each in filings if each[1] not in ("report", "agreed", "plan") and not (each[1] == "424B3" and each[3]["kind"] not in ("resale", "bit by bit", "debt"))]  # the other 424B3 are news for older prospectuses
    words_of = {path: said for _, _, path, terms in about if (said := in_words(terms))}
    words_of |= {path: planned(terms) for _, kind, path, terms in filings if kind == "plan"}
    kind_of = lambda path: words_of.get(path, [None, None])[1]
    equipment = company.spent(day, look["end"]) or 0
    cover, count = company.cover(day), None
    if says.get("cover") and report and company.newest_report(day) != report[2].split("/")[0]:  # the SEC's data lack the count of this report
        when, number = datetime.datetime.strptime(says["cover"][0].title(), "%B %d, %Y").date(), says["cover"][1]
        if when > cover[1] and ODD_COUNT[0] <= number / cover[0] <= ODD_COUNT[1]:
            count = [str(when), number, report[0], report[2]]
            look["grown"] = look["grown"] and look["grown"] * number / cover[0]
            look["shares"], cover = number, (number, when)
    sales = sales_of(about, {"end": end, "cover": str(cover[1]), "cash": one["cash"], "used": one["used"] + equipment, "level": one["level"], "counts": [(row[0], row[2]) for row in pro["counts"]]}, prices, split)
    rows = rows_of(record)
    after = newer(record, max((filed for filed, form, *_ in rows if form in ("10-Q", "10-K", "10-Q/A", "10-K/A")), default=""), end)

    # What came in since, and the chance with it
    merged = any(ratio < .7 and when > end for when, ratio in split)
    look["reverse"] = look["reverse"] or merged
    money = sum((READ.get(path) or [0, 0])[1] or 0 for _, path, _ in after) + sum(sale["money"] for sale in sales if sale["counted"])
    shares = sum((READ.get(path) or [0, 0, 0])[2] or 0 for _, path, _ in after) + sum(sale["shares"] or 0 for sale in sales if sale["counted"] and sale["since_cover"])
    warrants = sum(sale["warrants"][0] for sale in sales if sale["warrants"] and sale["day"] > end) + sum((*(READ.get(path) or ()), 0, 0, 0, 0)[3] for _, path, _ in after)
    bonds = sum(kind_of(f"{number.replace('-', '')}/{document}") == "debt" for _, _, number, document in company.filed_since(day, day - new_shares.YEAR, ("424B5", "424B4")))
    newest = None
    if money or shares or bonds or warrants or merged or count:
        change = with_cash(look, look["cash"] + money) if money else {}
        if warrants:
            change["more"] = (look["more"] or 0) + warrants
        if bonds:
            change["takedowns"] = max(0, look["takedowns"] - bonds)
        if shares and look["grown"]:
            change["grown"] = look["grown"] * (1 + shares / look["shares"])
        look |= change
        newest = [money, shares, new_shares.true_chance(look, model), bonds, warrants]

    # Shares sold between the day of the figures and that of the count on the cover
    balance = company.at(("CommonStockSharesOutstanding", "CommonStockSharesIssued"), day, look["end"])
    added = cover[0] / balance - 1 if balance else 0
    added = added if .02 < added < 4 and not any(end < when <= str(cover[1]) for when, _ in split) else 0
    unclear = any(sale["maybe"] for sale in sales) or not any(sale["counted"] for sale in sales) and any(kind != "agreement" and path not in READ and kind_of(path) in (None, "sale", "private") for _, path, kind in after)
    private = [path for _, form, _, path in one["sales"] if form.startswith("8-K")]
    named = sum(kind_of(path) in ("private", *TURNS) and "$" in words_of[path][0] and "No sum" not in words_of[path][0] for path in private)

    old, signs = company.look(day - QUARTER), lambda facts: new_shares.pushes(facts, model)
    documents = {number: path for _, _, _, number, path in rows}
    return {"count": count, "promised": promises(says.get("promised"), look_of_report["more"], look_of_report["shares"]), "report": report[2] if report else documents.get(pro["report"]), "reports": [documents.get(row[4]) for row in pro["counts"]], "equipment": equipment, "raised": company.raised(day, look["end"]), "sales": sales, "newest": newest, "after": [each for each in after if kind_of(each[1]) not in ("first version", "debt")],
            "words": {**words_of, **{path: [READ[path][0], *words_of.get(path, [None, None, None])[1:]] for path in {*words_of, *(path for _, path, _ in after)} if path in READ}}, "added": round(added, 3), "unclear": unclear, "private": [len(private), named],
            "room": says["room"], "drip": drip if (drip := says.get("drip")) and abs(_apart(drip[4], end)) <= 8 else None, "doubt": says["doubt"], "lasts": says["lasts"], "pushes": signs(look), "what_if": what_if(company, look, model),
            "moved": [round(now - then, 2) for now, then in zip(signs(company.look(day)), signs(old))] if old else None}
