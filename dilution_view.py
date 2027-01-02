"""The page Share Dilution Risk: a tool that lists every rated company, shows what its filings say about new shares, and how often the rating was right.

Only the files for it are made here. build_new_shares.py makes the private ratings with the help of new_shares.py and share_deals.py, and
visitor_tools/dilution.js draws the tool in the visitor's browser. On the fast site nobody gets the files whole: fast_site/dilution.js answers with the rows on the screen. docs/new-shares.md has the rules, the test and the short names of the fields.
"""

import datetime
import gzip
import json
import math
import re
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks
import rating_scale
import share_prices
import tool_data as data

ROOT = Path(__file__).resolve().parent
FILE = ROOT / ".cache" / "new-shares" / "new-shares.json.gz"  # private: see build_new_shares.py
MODEL = ROOT / "data" / "new_shares_model.json"
TEST = ROOT / "data" / "new_shares_test.json"  # finer results of the test, from the same ratings as those in MODEL
YEAR = ROOT / "data" / "new_shares_2024.json.gz"  # every rating of one year with its result, to check the test with
TITLE = "Share Dilution Risk"
LEAD = "When a company adds new shares, each of yours owns less of it. This tool shows which US companies may soon add many, from their own filings."
DRAWERS = 64
SHOWN = 5  # years of prices
MID = 1e9  # dollars of market value from which a plan larger than the company is taken for an error
BEFORE = 110  # days back to the chance of about three months ago, at most
# For companies that our list of industries has nowhere: the first and last of the SEC's industry codes. The first that fits counts
CODES = ((2833, 2836, "Medicines"), (8731, 8734, "Medicines"), (3841, 3851, "Medical Devices"), (7370, 7379, "Software, Internet"), (3570, 3579, "Computers and Networks"), (3670, 3679, "Chips and Electronics"), (3820, 3829, "Lab and Test Tools"),
         (1000, 1099, "Mining and Metals"), (1200, 1299, "Mining and Metals"), (1400, 1499, "Mining and Metals"), (3300, 3399, "Mining and Metals"), (1300, 1399, "Oil and Gas"), (2900, 2999, "Oil and Gas"), (2800, 2899, "Chemicals"), (8000, 8099, "Hospitals"),
         (4900, 4941, "Utilities"), (3710, 3716, "Cars and Parts"), (3720, 3729, "Defense, Aircraft"), (3760, 3769, "Defense, Aircraft"), (3812, 3812, "Defense, Aircraft"), (3600, 3699, "Electrical Equipment"), (3500, 3599, "Machinery"), (2000, 2099, "Food and Drinks"),
         (1500, 1799, "Construction"), (4800, 4899, "Phone and Cable"), (7800, 7999, "TV and Media"), (5800, 5899, "Restaurants"), (5000, 5199, "Wholesale"), (5200, 5999, "Stores"), (8200, 8299, "Schools"), (2300, 2399, "Clothes and Shoes"), (2600, 2799, "Paper and Packaging"))
NOTES = {"TSLA": "424M of its shares are pay that its CEO must still earn, and 286M came from the CEO's 2018 pay plan and can't be sold before 2028. Tesla doesn't count them in its earnings per share yet."}  # sources in docs/new-shares.md. Only said while the reports still leave many shares out
UNCOUNTED = "Many of its shares aren't in its earnings per share, as with stock that is still to be earned or that a part of the company holds."
FIRST_VERSIONS = ("First version, without the price", "First version of the same sale")  # a second filing on the same sale
SAVE = None  # fast_site/build.py puts in what saves the files and gives their address. The Streamlit site has none of this
_part = st.components.v2.component("offherd_dilution", isolate_styles=False, js=(ROOT / "visitor_tools" / "dilution.js").read_text().replace('"/* dilution.css */"', json.dumps((ROOT / "visitor_tools" / "dilution.css").read_text())))


def drawer(ticker):
    """The file with the details of a company. The same as in fast_site/dilution.js."""
    number = 0
    for letter in ticker:
        number = (number * 31 + ord(letter)) % 65536
    return number % DRAWERS


def load():
    """The ratings, or None without the private file or with one from before the sales were in it."""
    saved = json.loads(gzip.decompress(FILE.read_bytes())) if FILE.exists() else None
    return saved if saved and any("deals" in one for one in saved["companies"].values()) else None


def industry(listed, name, code):
    """One industry for all that make medicines, else the one of our lists, else the one of the SEC's code."""
    if listed == "Biotechnology" or str(listed).startswith("Drug Man"):
        return "Medicines"
    if listed == "Aerospace & Defense":
        return "Defense, Aircraft"
    if name not in (None, "Other", "All Others"):
        return name
    return next((found for first, last, found in CODES if str(code or "").isdigit() and first <= int(code) <= last), "All Others")


def _apart(first, last):
    return (datetime.date.fromisoformat(last) - datetime.date.fromisoformat(first)).days


def grown_by_counts(one, cut):
    """[growth in a year, growth in the year before, share counts] from the covers of the reports alone, for a company whose splits can't be read from its averages. None when they can't be compared. cut are the days of its splits."""
    counts = sorted((row[0], row[2]) for row in one["pro"]["counts"])
    whole = lambda first, last: not any(first < day <= last for day in cut)

    def year_before(day):
        near = [row for row in counts if abs(_apart(row[0], day) - 365) <= 40 and whole(row[0], day)]
        return min(near, key=lambda row: abs(_apart(row[0], day) - 365), default=None)
    if not counts or not (ago := year_before(counts[-1][0])):
        return None
    day, count = counts[-1]
    grown, average = count / ago[1], one["grown"]
    if not .8 <= grown <= 4 or average and not .7 <= grown / average <= 1.4:
        return None
    before = year_before(ago[0])
    earlier = ago[1] / before[1] if before else None
    return round(grown, 4), round(earlier, 4) if earlier and .8 <= earlier <= 4 else None, [row for row in counts if whole(row[0], day)]


def with_count(one):
    """The rating of a company with the share count on the first page of its newest report, where the SEC's data don't have it yet."""
    day, number, filed, path = one["deals"]["count"]
    grew, pro = number / one["shares"], one["pro"]
    return one | {"shares": number, "grown": one["grown"] and round(one["grown"] * grew, 3), "quarters": [*one["quarters"], [day, round(number)]],
                  "pro": pro | {"grown": pro["grown"] and round(pro["grown"] * grew, 4), "counts": [[day, filed, number, round(grew, 4), ""], *pro["counts"]]}, "deals": one["deals"] | {"reports": [path, *one["deals"]["reports"]], "count": None}}


def _asked(amount, said):
    """The dollars that a company itself may raise with a filing. said is what share_deals.in_words or planned made of it."""
    _, kind, dollars = said or (None, None, None)
    return None if kind == "resale" else dollars if kind == "both" else amount or dollars


def _before_split(words, path, one, split):
    """What a filing says, with a word of warning where shares were merged or split since: its counts and prices are those of its day."""
    filed = next((each[0] for each in (*((row[0], row[3]) for row in one["sales"]), *((row[0], row[1]) for row in one["deals"]["after"])) if each[1] == path), None)
    later = [(day, ratio) for day, ratio in split if filed and day > filed]
    if not later or not re.search(r"\d[KMB]? shares|at \$", words):
        return words
    day, ratio = later[0]
    return f"{words} (as of that day, before {f'{1 / ratio:g} shares were merged into 1' if ratio < 1 else f'each share became {ratio:g}'} on {datetime.date.fromisoformat(day):%B %-d})"


def _newest_program(sales, said):
    """The filings with the dollars of a plan to sell bit by bit only in its newest one: a raised or renewed plan is filed again and replaces the one before."""
    out, seen = [], False
    for day, form, amount, path, who in sales:
        again = form[0] == "4" and "bit by bit" in (said.get(path) or [""])[0]
        out.append([day, form, None if again and seen else amount, path, who])
        seen = seen or again and bool(amount)
    return out


def _adjusted(rights, newer):
    """What can still turn into shares, in the shares of today: [lines, totals, whether the warrants are checked]."""
    if not rights:
        return None
    times = lambda day: math.prod(ratio for when, ratio in newer if when > day)
    return [[[kind, name, round(shares * times(seen)), price and round(price / times(seen), 4), until, seen, owed] for kind, name, shares, price, until, seen, owed in rights["lines"]], rights["totals"], int(rights["checked"])]


def _late(rights, end, newer):
    """The warrants of the report's own list that were given after its last day, in the shares of today. IonQ's has those of its sale two weeks later."""
    return round(sum(shares * math.prod(ratio for when, ratio in newer if when > seen) for kind, _, shares, _, _, seen, _ in (rights or {"lines": []})["lines"] if kind == "warrants" and seen > end))


def with_late(newest, warrants):
    """What came after the report, with the warrants that only the report's own list names."""
    if not newest or len(newest) < 5:
        return newest
    return [*newest[:4], max(newest[4], warrants), *newest[5:]]


def _worth(worth, price, shares):
    """The market value, worked out anew from the newest count where the site's comes from an old one. A whole number of shares in each traded one, 3 or more, is a foreign company's. None where the two can't belong together."""
    if not worth or not price or pd.isna(worth) or pd.isna(price) or not shares:
        return worth
    counted = worth / price / shares
    if counted < .9:
        if worth > 2e9:  # the first page can count shares that the company itself holds, as PG&E's
            return worth
        each = 1 / counted
        if each > 1000 or round(each) >= 3 and abs(each / round(each) - 1) < .03 and each < 21:
            return worth
        return price * shares if counted > .1 else None
    return None if counted > 4 else worth


def _left(filed, planned, end, drip, market):
    """Dollars left of a plan to sell at the market. drip is what the newest report says was sold: [shares, dollars, months to its end]. Sales from before the plan was filed belong to an older one, as at Scholar Rock. 0 when nothing is left or it can't be told."""
    if not planned:
        return 0
    if _apart(filed, end) <= 31 * drip[2]:  # filed while those sales went on: the quarters tell which came later
        later = [quarter for quarter in market or [] if quarter[0] >= filed]
        if not later or len(later) * 92 < _apart(filed, end) - 92:
            return 0
        sold = sum(quarter[2] or 0 for quarter in later)
    else:
        sold = drip[1]
    left = max(0, round(planned - sold))
    return 0 if left < .01 * sold else left  # all sold, up to what rounding leaves


def _potential(rights, more, end):
    """{kind: shares} that can still come, in the shares of the report, when the report's own list says more than the one sum of its data. Else None."""
    if not rights:
        return None
    kinds, lines = dict(rights["totals"]), {}
    for kind, _, shares, _, _, seen, _ in rights["lines"]:
        if kind != "warrants" or seen <= end:
            lines[kind] = lines.get(kind, 0) + shares
    if more is None or "notes" in lines and kinds:
        kinds = {**lines, **kinds}
    if lines.get("warrants", 0) > 1.02 * kinds.get("warrants", 0):  # some reports leave them out of their own sum
        kinds["warrants"] = lines["warrants"]
    kinds = {kind: shares for kind, shares in kinds.items() if kind in ("warrants", "options", "awards") or shares != kinds.get("warrants")}  # the warrants of a sale of preferred stock, told twice: CervoMed
    return kinds if sum(kinds.values()) > (more or 0) * 1.02 else None


def _agreed(promised, rights):
    """Shares read from the text of a report, without the kinds where the report's own data have far fewer: Eos lists dollars beside its shares, $249,476 thousand for its preferred stock."""
    if not promised or promised[1] == 2 or not rights or not rights["totals"]:
        return promised
    data, kinds = rights["totals"], {}
    for kind, shares in promised[0].items():
        same = data.get("notes", 0) + data.get("preferred", 0) if kind == "convertible" else data.get(kind, 0)
        kinds[kind] = same if same and shares > 1.5 * same else shares
    return [kinds, promised[1]]


def _not_listed(diluted, deals):
    """Shares that the result per share already counts for options, awards, warrants and notes, where the lists of the report don't have them too."""
    read, listed = deals["promised"], sum(line[2] for line in (deals.get("rights") or {"lines": []})["lines"])
    if read and read[1] == 1 and .7 < sum(read[0].values()) / (diluted or 1) < 1.4:  # its table is the way from one average to the other, as GameStop's
        return 0
    return max(0, diluted - listed)


def _in_thousands(deals, price):
    """The same with the dollars of what was sold bit by bit a thousand times as many, where the report names them in thousands without saying so there: Rocket Lab sold 29.3 million shares for "$1,944,367"."""
    drip = deals["drip"]
    if drip and price and drip[1] / drip[0] < price / 100 and price / 10 < 1000 * drip[1] / drip[0] < price * 10:
        return deals | {"drip": [drip[0], drip[1] * 1000, *drip[2:]]}
    return deals


UNCLEAR = re.compile(r"^Gave (?!warrants)|No sum named")
DEAL = "Private share deal. Open the filing for its terms"


def _sure(words):
    """Without a description that is often wrong: a check of 50 filings on January 2, 2027 found credit lines, warrants and units called shares given in a deal."""
    return DEAL if UNCLEAR.search(words) else words


def _trade_words(words):
    """A plan to sell small lots on the exchange under the name that professionals use."""
    return words.replace("of new shares bit by bit", "of new shares at the market (ATM)").replace("bit by bit", "at the market")


def _notes_shares(sale, words):
    """The shares that sold notes can turn into, where only the sentence on the filing has them."""
    found = re.search(r"can turn into ([\d.]+)([KMB]) shares", words) if sale["kind"] in ("notes", "preferred") and not sale["shares"] else None
    return round(float(found[1]) * {"K": 1e3, "M": 1e6, "B": 1e9}[found[2]]) if found else sale["shares"]


def _unsure(deals, end):
    """The dollars of sales that may have come after the report. Notes sold in the days before its last day are in it when its cash flow statement has room for all notes of the year."""
    notes = sum(sale["money"] for sale in deals["sales"] if sale["kind"] == "notes" and sale["day"] <= end)
    known = (deals["raised"] or [{}])[0].get("notes", 0)
    return sum(sale["maybe"] for sale in deals["sales"] if sale["maybe"] > 1 and not (sale["kind"] == "notes" and sale["day"] <= end and known >= .95 * notes))


def _believed(promised, tagged, shares, settled):
    """Shares that may still come, read from a report's notes, without what can't be true: a report whose data say that there are none, and a round sum in thousands that was read a thousand times too large.
    settled is a company that earns money or is worth over a billion: none of those promises a quarter of itself unnoticed. Applied Materials' 1,138,000 was read as 1.1 billion."""
    if promised and not promised[1] and tagged and sum(promised[0].values()) > 3 * tagged:  # two units in one table, CareDx
        return None
    if not promised or not promised[1]:
        return promised
    most = (.25 if settled else 1) * shares
    kinds = {} if tagged == 0 else {kind: count for kind, count in promised[0].items() if count % 1000 or count <= most}
    return [kinds, 1] if kinds else None


def company(ticker, one, stock, closes, split, name, model, made):
    """(the line of a company for the list, its details) with short names, see docs/new-shares.md. stock is its line of the site's stocks."""
    if one["deals"]["count"]:
        one = with_count(one)
    one = one | {"more": one.get("more_now") or one["more"]}  # the rating has the largest count of its report, the page that of the last quarter
    one = one | {"deals": _in_thousands(one["deals"], stock["price"])}
    deals, pro, true = one["deals"], one["pro"], lambda chance: round(rating_scale.corrected(chance, model), 3)
    used, said = one["used"], deals["words"]
    newer = [[day, round(float(ratio), 6)] for day, ratio in split if day > one["quarters"][-1][0]]
    times, worth, price = math.prod(ratio for _, ratio in newer), stock["marketCap"], stock["price"]
    shares = one["shares"] * times
    if newer and not .5 <= worth / (price * shares) <= 2.5:
        worth = price * shares
    if newer and not any(closes[-2:]):  # a price from before the merger of shares can't be told from one after it
        worth = price = None
    worth = _worth(worth, price, shares + (deals["newest"] or [0, 0])[1])
    grown, before, counts, average = pro["grown"] or one["grown"], pro["before"], one["quarters"], int(pro["grown"] is None and bool(one["grown"]))
    if pro["grown"] is None and (found := grown_by_counts(one, [day for day, _ in split])):
        grown, before, counts, average = found[0], found[1] or before, found[2], 0
    sales = [[day, form, _asked(amount, said.get(path)), path, {"resale": 1, "both": 2}.get((said.get(path) or [0, 0])[1], 0)] for day, form, amount, path in one["sales"] if (said.get(path) or [0])[0] not in FIRST_VERSIONS]
    top = max([each for each in (*closes[-13:], price) if each and not pd.isna(each)], default=None)
    dear = {sale["path"] for sale in deals["sales"] if sale["kind"] in ("notes", "preferred") and top and (count := _notes_shares(sale, (said.get(sale["path"]) or [""])[0])) and sale["money"] / count > 3 * top}  # the shares of the extra notes that the banks may buy, not of all
    words = {path: re.sub(r"can turn into [\d.]+[KMB] shares", "can turn into shares", _sure(said[path][0])) if path in dear else _sure(said[path][0]) for path in said}
    wrong = {path for _, _, amount, path, _ in sales if amount and worth and worth > MID < amount > worth and (said.get(path) or [0, 0])[1] != "bit by bit"}  # no larger company sells more than it is worth: a sum of several lines of bonds was read. A plan to sell at the market has one line, and GameStop's was for $15 billion
    sales = _newest_program([[day, form, None if path in wrong else amount, path, kind] for day, form, amount, path, kind in sales], said)
    past, chance = [[day, true(chance), later] for day, chance, later, *_ in pro["past"]], true(one["chance"])
    ago = next((chance for day, chance, _ in reversed(past) if day != made and _apart(day, made) <= BEFORE), None)
    whole = used + deals["equipment"] if used > 0 else None
    bit_by_bit = max((amount or 0 for day, form, amount, path, _ in sales if day > one["end"] and form[0] == "4" and "bit by bit" in (said.get(path) or [""])[0]), default=0)
    if not bit_by_bit and not deals["room"] and deals["drip"]:  # the plan from before the report less what was sold since it was filed
        filed, planned = next(((day, amount) for day, form, amount, path, _ in sales if amount and form[0] == "4" and "bit by bit" in (said.get(path) or [""])[0]), (None, 0))
        bit_by_bit = _left(filed, planned, one["end"], deals["drip"], deals.get("market"))
    counted = sorted((row[0], row[2] * math.prod(float(ratio) for when, ratio in split if when > row[0])) for row in pro["counts"])
    base = lambda day: next((round(count) for when, count in reversed(counted) if when <= day), None)  # the shares there were before a sale, in the shares of today
    line = {
        "t": ticker, "n": stock["company"], "i": name, "v": None if worth is None or pd.isna(worth) else round(float(worth)), "px": None if price is None or pd.isna(price) else float(price), "p": chance, "pb": ago,
        "m": round(one["cash"] / whole * 12, 1) if whole else None, "c": one["cash"], "u": used, "k": deals["equipment"], "pr": pro["profit"], "a": pro["assets"], "e": pro["equity"], "end": one["end"], "s": one["shares"], "kk": round(times, 7),
        "g": grown, "gb": before, "av": average, "mo": None if (pro["profit"] or 0) > 0 and one["more"] and one["more"] % 1000 == 0 and one["more"] > .9 * one["shares"] and not any((deals.get("rights") or {}).get(part) for part in ("lines", "totals")) else one["more"], "q0": pro["counts"][0][0] if pro["counts"] else None, "sp": newer, "rv": int(bool(one["reverse"]) or any(ratio < .7 for _, ratio in newer)), "dl": one["delist"],
        "f": [pro["takedowns"], pro["resales"], pro["s1"], pro["shelf"], pro["private"]], "sl": [[*sale, (said.get(sale[3]) or [None, None])[1]] for sale in sales], "bit": bit_by_bit, "pf": one.get("plans") or {}, "si": deals["after"], "r": deals["report"], "cik": one["cik"],
        "sd": [[sale["day"], sale["path"], None if sale["path"] in dear else _notes_shares(sale, (said.get(sale["path"]) or [""])[0]), sale["price"], sale["money"], int(sale["net"]), sale["warrants"], int(sale["counted"]), sale["kind"], int(sale["odd"]), sale["quiet"], sale["years"], base(sale["day"])] for sale in deals["sales"]], "pn": deals["private"], "pm": _believed(_agreed(deals["promised"], deals.get("rights")), one["more"], one["shares"], (pro["profit"] or 0) > 0 or bool(worth and worth > MID)), "wt": _potential(deals.get("rights"), one["more"], one["end"]), "rs": deals["raised"], "mg": one.get("merger"), "lk": one.get("locked") or 0, "di": _not_listed(one.get("diluted") or 0, deals), "dr": deals["drip"] and deals["drip"][:3],
        "wi": with_late(deals["newest"], _late(deals.get("rights"), one["end"], newer)), "un": int(deals["unclear"]), "nd": int(bool({path for _, path in deals.get("borrowed") or []} - {sale["path"] for sale in deals["sales"]})), "uq": _unsure(deals, one["end"]), "as": deals["added"], "db": int(deals["doubt"]), "la": deals["lasts"] and deals["lasts"][:1], "at": deals["room"] and deals["room"][:1], "wy": deals["moved"],
    }
    paths = {*(sale[3] for sale in sales), *(each[1] for each in deals["after"])}
    details = {
        "h": past, "hs": counts, "x": closes, "q": sorted(([row[0], row[2], path] for row, path in zip(pro["counts"], deals["reports"])), reverse=True), "sg": deals["pushes"], "sc": deals["what_if"], "d": {path: "The company may sell shares or other securities" if path in wrong else _trade_words(_before_split(words[path], path, one, split)) for path in paths if path in said},
        "ql": deals["lasts"] and deals["lasts"][1], "qa": deals["room"] and deals["room"][1], "ln": deals.get("borrowed") or [], "qd": deals["drip"] and deals["drip"][3], "wl": _adjusted(deals.get("rights"), newer), "am": [[day, shares, money, derived, path.split("/", 1)[1]] for day, shares, money, derived, path in (deals.get("market") or [])[::-1]], "nt": NOTES.get(ticker, UNCOUNTED) if one["uncounted"] and (one["grown"] or 1) >= 1.05 else None,
    }
    return line, details


def months(saved):
    """Month's ends with closes of five years, and the closes."""
    closes = share_prices.months(saved["companies"])
    return closes[closes.index >= pd.Timestamp(saved["made"]) - pd.DateOffset(years=SHOWN, days=5)]


def files(saved):
    """{name: content} of all the tool asks for: one line for each company in list.json, its details in one of the drawers, and a year of the test. A company with two stocks is in it once, with the larger."""
    model, industries, splits, closes = json.loads(MODEL.read_text()), data.company_industries(), share_prices.splits(), months(saved)
    stocks = data.load("stocks").set_index("ticker")
    out = {"list.json": [], **{f"{number}.json": {} for number in range(DRAWERS)}}
    tidy = lambda price: None if pd.isna(price) else float(f"{price:.4g}")
    shown = [ticker for ticker, one in saved["companies"].items() if "deals" in one and ticker in stocks.index]
    for ticker in sorted(shown, key=lambda ticker: -(stocks["marketCap"][ticker] if stocks["marketCap"][ticker] > 0 else 0)):
        one, stock = saved["companies"][ticker], stocks.loc[ticker]
        prices = [tidy(price) for price in closes[ticker]] if ticker in closes else []
        line, details = company(ticker, one, stock, prices, splits.get(ticker, []), industry(stock["industry"], industries.get(ticker), one.get("sic")), model, saved["made"])
        out["list.json"].append(line)
        out[f"{drawer(ticker)}.json"][ticker] = details
    if YEAR.exists():
        rows = json.loads(gzip.decompress(YEAR.read_bytes()))
        out["year.json"] = [[row[0], row[1], row[2], round(rating_scale.corrected(row[3], model), 3), row[-3], row[-1], row[4]] for row in rows]
    out["about.json"] = {"made": saved["made"], "limits": limits(model)}
    return out


def limits(model):
    """The chances from which a rating has the next level."""
    return [round(rating_scale.corrected(limit, model), 3) for limit in model["limits"]]


STYLE = """<style>
.block-container:has(.dr-head) {max-width: none; padding: var(--bar-full) 0 0;}
.stVerticalBlock:has(> .stElementContainer :is(.dr-head, [data-part="offherd_dilution"])) {gap: 0;}
.dr-head {display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .8rem; padding: 1rem;} .dr-head h1 {margin: 0; font-size: var(--block-title); line-height: 1.3; letter-spacing: -.02em; white-space: nowrap;} .dr-head p {margin: 0; flex-basis: 100%;}
.dr .dr-head {padding: 0; flex-wrap: nowrap;} .dr .dr-head p {display: none;} .dr-head .free-now {margin: 0;}
.block-container:has(.dr-head) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}
@media print {.terms-line, body > :not(main), .stVerticalBlock > :not(:has([data-part="offherd_dilution"])):not([data-part]) {display: none !important;} .block-container:has(.dr-head) {padding: 0;}}
@media (max-width: 899px) {.dr-head h1 {font-size: var(--page-title);} .dr .dr-head {flex-wrap: wrap;}}
</style>"""


def draw_page(c):
    saved = load() if SAVE else None
    if saved is None:
        data.page_title(TITLE, LEAD)
        st.info("This page is only on bullarrow.com.")
        return
    model, folder = json.loads(MODEL.read_text()), SAVE()
    levels = model["record"]["levels"]
    st.html(STYLE)
    st.html(f'<header class="dr-head"><h1>{TITLE}</h1>{blocks.grow_mark("shares", blocks.TOOL_MARK)}<p>{LEAD}</p></header>')
    _part(key="dilution", data={"folder": folder, "made": saved["made"], "priced": str(data.load("prices").index[-1])[:10], "months": [str(day.date()) for day in months(saved).index], "base": round(rating_scale.base(model), 4), "signs": len(model["weights"]),
                                "usual": round(sum(one["share"] * one["cases"] for one in levels) / sum(one["cases"] for one in levels), 3), "limits": limits(model),
                                "record": {name: model["record"][name] for name in ("levels", "years", "money")}, "test": json.loads(TEST.read_text()), "year": YEAR.exists()})
