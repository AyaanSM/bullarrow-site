"""A grade and the facts of a report for every US stock fund, for /admin/fund-reports. fund_grade.py has the rule and the test on the past.

Usage:  python build_fund_grades.py        after fetch_fund_history.py. Needs SEC_USER_AGENT

Writes .cache/fund-check/grades.bin: a head with every fund's name and grade, then one packed part for each fund. It goes into the private storage.
Logs of the job are public, so it prints counts and never a list of grades.
"""

import gzip
import html
import io
import json
import math
import random
import re
import struct
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import fetch_fund_reports as reports
import fetch_institutions as institutions
import fund_grade as grade
import more_funds as more

OUT = Path(__file__).resolve().parent / ".cache" / "fund-check" / "grades.bin"
KINDS = {"US large": "funds of large US companies", "US smaller": "funds of smaller US companies", "foreign": "foreign and world stock funds"}
# What became of the funds graded in 2018 to 2020 after five years, in 100: kept up, fell behind, gone. docs/fund-grade.md
ODDS = {
    "all": {"A": [38, 45, 17], "B": [27, 48, 25], "C": [25, 44, 31], "D": [23, 41, 36], "E": [17, 38, 45]},
    # by kind without plain index funds, which have odds of their own. With C to E there were only 65 of them, so those count together
    "US large": {"A": [29, 52, 19], "B": [22, 54, 24], "C": [18, 52, 30], "D": [14, 51, 35], "E": [8, 49, 43]},
    "US smaller": {"A": [44, 40, 16], "B": [40, 36, 24], "C": [36, 35, 29], "D": [37, 27, 36], "E": [30, 27, 43]},
    "foreign": {"A": [35, 44, 21], "B": [26, 44, 30], "C": [28, 35, 37], "D": [26, 37, 37], "E": [20, 29, 51]},
    "index": {"A": [49, 41, 10], "B": [22, 53, 25], "C": [5, 55, 40], "D": [5, 55, 40], "E": [5, 55, 40]},
}
ANY = {"all": [26, 43, 31], "US large": [18, 52, 30], "US smaller": [37, 33, 30], "foreign": [27, 38, 35], "index": [39, 45, 16]}  # whatever their grade
GRADES = {"all": 10_795, "US large": 4_534, "US smaller": 2_397, "foreign": 3_054, "index": 670}  # how many that was counted on
# Funds that buy one industry or one part of the world, though many name a broad index
ONE_INDUSTRY = re.compile(r"\b(?:Real Estate|REITs?|Health ?care|Health Sciences?|Biotech\w*|Technolog\w+|Semiconductors?|Software|Internet|Energy|Natural Resources|Utilit\w+|Financials?|Financial Services|Banks|Banking|Gold|Precious Metals|Mining|Miners|Materials|Industrials|Infrastructure|Consumer|Communicat\w+|Telecom\w*|Medical|Pharma\w*|Insurance|Clean|Solar|Water|Transportation|Aerospace)\b", re.IGNORECASE)
ONE_PLACE = re.compile(r"\b(?:China|India|Japan|Vietnam|Korea|Brazil|Latin America|Taiwan|Mexico|Germany|United Kingdom|Canada|Australia|Asia|Europe(?:an)?|Africa|Israel|Frontier|Emerging)\b", re.IGNORECASE)
FEWEST = 2_000  # funds, or something went wrong
HEADING = re.compile(r"\b(?:Co-)?(?:Portfolio Manage(?:rs?(?: ?\(s\))?|ment(?: Team)?)|Fund Managers?|Investment (?:Team|Professionals?)|Management of the Fund|Portfolio Managers? and)\b")
NEXT_PART = re.compile(r"Purchase(?:s)? and (?:Sale|Redemption)|Purchas(?:e|ing),? |Buying and Selling|How to (?:Buy|Purchase)|Tax Information|Tax Considerations|Buying or Selling|Other Important Information|Important Additional Information|Payments? to Broker|(?i:Purchases? and (?:Sale|Redemption)s? of|Tax Information|Payments? to Broker)")
LEAVES = re.compile(r"(?:will|expected to|intends? to|plans? to|expects to) (?:\w+ ){0,3}?(?:retire|step down|no longer|cease|leave|depart)|\bretirement of\b|(?:his|her|their) retirement", re.IGNORECASE)
YEAR = re.compile(r"\b(?:19[6-9]\d|20[0-3]\d)\b")
BEFORE, LONGEST = 9_000, 900  # letters


def managers(text, figures):
    """What a prospectus says about who runs a fund, word for word, or "". One prospectus can hold many funds, so the passage counts only if two of this fund's own
    average returns stand shortly before it, and no closer passage says so too."""
    figures = {one for one in figures if one}
    if len(figures) < 2:
        return ""
    for found in HEADING.finditer(text):
        start = found.start()
        if re.match(r",| \([A-Z]{2,}\)", text[found.end():found.end() + 12]):  # in the middle of a sentence, which may have named somebody before
            earlier = list(re.finditer(r"(?<=[a-z\d)]\.) (?=[A-Z])", text[max(0, start - 300):start]))
            start = max(0, start - 300) + earlier[-1].end() if earlier else start
        ahead = text[start:start + 3_000]
        end = NEXT_PART.search(ahead, 40 + found.start() - start)
        said = ahead[:min(end.start() if end else LONGEST, LONGEST + 300)].strip()
        if not YEAR.search(said) or len(said) < 40:
            continue
        before = text[max(0, found.start() - BEFORE):found.start()]
        if sum(re.search(rf"(?<![\d.]){re.escape(one)}(?!\d)", before) is not None for one in figures) >= min(3, len(figures)):
            said = re.sub(r"\s*(?:\d{3}[.-]\d{3}[.-]\d{4} \| )?\S+\.com \d+$", "", said)  # the foot of a page
            said = re.sub(r"[●•▪■]\s*", "", said)
            said = re.sub(r"^" + HEADING.pattern + r"(?: ?\(s\))?(?:\s*[:.–-])?\s+(?=[A-Z])", "", re.sub(r"\( (?=\w)", "(", said).replace("Co- ", "Co-"))
            said = re.sub(r"^\w{1,2} (?=Name\b)", "", said)
            return said if len(said) <= LONGEST else re.sub(r"\s\S*$", "", said[:LONGEST]) + " …"
    return ""


BUYING = re.compile(r"\b(?:Purchases?(?:,)? (?:and|&|or) (?:Sales?|Redemptions?)|Buying and Selling|Purchasing and (?:Selling|Redeeming)|Purchase, (?:Exchange|Redemption)|How to (?:Buy|Purchase))\b", re.IGNORECASE)
BUYING_ENDS = re.compile(r"\b(?:Tax Information|Taxes|Tax Considerations|Dividends and (?:Capital|Tax)|Payments? to (?:Broker|Financial|Intermediar)|Financial Intermediary Compensation|(?:Potential )?Conflicts? of Interest)\b")
LIMITS = re.compile(
    r"not (?:currently |generally )?(?:being )?(?:offered|available|sold|open) (?:for (?:sale|purchase) )?(?:directly )?to (?:the )?(?:general )?(?:public|new investors|individual investors|retail)|closed to (?:most )?new investors"
    r"|(?:available|offered|sold|open|issued)(?: for purchase)? (?:only|solely|exclusively) (?:to|by|through|for|in)\b|(?:only|solely|exclusively) (?:be )?(?:available|offered|sold) (?:to|for|in|through)\b", re.IGNORECASE)


ONE_CLASS = re.compile(r"\bClass(?:es)? [A-Z]|\b(?:Institutional|Investor|Service|Advisor|Retirement|Premier) (?:Class|Shares)\b|\bintermediar", re.IGNORECASE)  # a sentence on one share class says nothing about the others


def buying(text, said):
    """What a prospectus says about buying this fund: the passage that follows the one about its managers, or "". Which fund a passage is about is only sure there."""
    found = {}
    at = text.find(said[:60]) if said else -1
    while at >= 0:
        after = text[at + max(len(said) - 60, 0):][:9_000]
        if start := BUYING.search(after):
            after = after[start.start():]
            end = BUYING_ENDS.search(after, 60)
            words_ = after[:min(end.start() if end else 1_600, 1_600)].strip()
            found.setdefault(re.sub(r"\W+", "", words_[:300]).lower(), words_)
        at = text.find(said[:60], at + 60)
    if len(found) != 1:  # one team can run several funds of a filing, each with rules of its own
        return ""
    return re.sub(r"^" + BUYING.pattern + r"(?: of (?:the )?(?:fund )?(?:shares?|fund|funds))?\s*[:.–-]?\s*", "", next(iter(found.values())), flags=re.IGNORECASE)  # its heading


def for_sale(name, ticker, cost):
    """Can anybody buy it? Not the parts of managed accounts and pension plans. Such a fund charges nothing itself, as its owners pay elsewhere; an ETF or a Fidelity ZERO fund at 0.00% is free."""
    if more.is_etf(ticker):  # it trades on an exchange, whatever its name
        return True
    return more.for_sale(name) and not re.search(r"\bK6\b|\(IU\)|\bSMACS\b|^Vanguard Institutional", name) and not (cost == 0 and "ZERO" not in name)


def limits(passage):
    """The sentences that say a fund isn't for everybody. An ETF whose shares are only traded on an exchange is."""
    return " ".join(one for one in re.split(r"(?<=[a-z\d)]\.) (?=[A-Z])", passage) if LIMITS.search(one) and not ONE_CLASS.search(one) and not re.search(r"individual retail investors|\bminimum|secondary market|national securities exchange|creation unit|authorized participant|\bbroker-dealer at market", one, re.IGNORECASE))[:500]


def follows(name, worst):
    """Is it a plain index fund: its name says so, and it was never more than a point behind its index in a year?"""
    return bool(re.search(r"\bindex\b|\bS&P\b|\b500\b|\bRussell\b|\bMSCI\b|\bNasdaq\b|\btotal (?:\w+ ){0,2}market\b", name, re.IGNORECASE)) and (pd.isna(worst) or worst >= -.01)


def risks(numbers):
    """{fund: {"low": its worst quarter, "taxes": [years, average return before taxes, after taxes on distributions]}}, from the newest prospectus that has it."""
    out = {}
    low = numbers[numbers["tag"].str.contains("LowestQuarterlyReturn$", case=False) & numbers["value"].lt(0)].sort_values("filed")
    for who, value in low.drop_duplicates("series", keep="last").set_index("series")["value"].items():
        out.setdefault(who, {})["low"] = number(value)
    spans = numbers["tag"].map({"AverageAnnualReturnYear05": 5, "AverageAnnualReturnYear10": 10}).fillna(numbers["qtrs"].map({"20": 5, "40": 10}).where(numbers["tag"].str.fullmatch("AvgAnnlRtrPct", case=False)))
    rows = numbers.assign(span=spans, said=numbers["measure"].fillna("").str.lower().str.replace(r"[^a-z]", "", regex=True))[spans.notna()]
    after = rows[rows["said"].str.contains("aftertax") & rows["said"].str.contains("distribution") & ~rows["said"].str.contains("sale|sold|redem")]
    before = rows[rows["said"].eq("") | rows["said"].str.contains("beforetax")]
    both = after.merge(before, on=["adsh", "series", "class", "span"], suffixes=("", " before")).sort_values(["filed", "span"])
    for one in both.drop_duplicates("series", keep="last").itertuples(index=False):
        value, first = one.value, one[both.columns.get_loc("value before")]
        if 0 <= first - value < .1:  # more than that is a slip
            out.setdefault(one.series, {})["taxes"] = [int(one.span), number(first), number(value)]
    return out


def words(address):
    """The text of a page, with its own quotes and apostrophes."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", reports.read(address).decode("utf8", "replace"))))


def narrow(name, index):
    """What a fund buys only, if the index of its prospectus is broader: "industry", "place" or ""."""
    for kind, look in (("industry", ONE_INDUSTRY), ("place", ONE_PLACE)):
        found = look.search(name)
        if found and found[0].lower()[:5] not in index.lower() and not re.search(r"\bex[- ]", name, re.IGNORECASE):
            return kind
    return ""


def nice(name):
    """A name in capitals as people write it."""
    if name != name.upper():
        return name
    said = re.sub(r"[A-Za-z][A-Za-z']*", lambda one: one[0] if len(one[0]) < 4 and one[0] not in ("THE", "AND", "OF", "FOR", "NEW", "MID", "CAP", "ALL", "BIG", "LOW") or not re.search("[AEIOUY]", one[0]) else one[0].capitalize(), name)
    return re.sub(r"(?<=\s)(And|Of|The|For)\b", lambda one: one[0].lower(), said)


def number(value, digits=4):
    return None if value is None or pd.isna(value) else round(float(value), digits)


def five_years(years):
    """How far a fund was ahead of its index a year over its last five years, as an investor saw it, or None. The sign itself is the plain average of the yearly gaps."""
    last = years[-5:]
    if len(last) < 5 or last[-1][0] - last[0][0] != 4 or any(None in one for one in last):
        return None
    own = math.prod(1 + one[1] for one in last) ** .2
    return round(own - math.prod(1 + one[2] for one in last) ** .2, 4)


def ten_years(years):
    """A fund's average return a year over its last ten years, and its worst year in them. None without ten years in a row."""
    last = years[-10:]
    if len(last) < 10 or last[-1][0] - last[0][0] != 9 or any(one[1] is None for one in last):
        return [None, None]
    return [round(math.prod(1 + one[1] for one in last) ** .1 - 1, 6), min(one[1] for one in last)]


def averages(numbers):
    """{(filing, fund): the average returns it gives for one, five and ten years, as printed}."""
    old = numbers["tag"].isin(["AverageAnnualReturnYear01", "AverageAnnualReturnYear05", "AverageAnnualReturnYear10"])
    new = numbers["tag"].str.fullmatch("AvgAnnlRtrPct", case=False) & numbers["qtrs"].isin(["4", "20", "40"])
    rows = numbers[(old | new) & numbers["measure"].fillna("").eq("")]
    return {key: list(dict.fromkeys(f"{abs(value) * 100:.2f}" for value in part)) for key, part in rows.groupby(["adsh", "series"])["value"]}


def texts(filings, documents):
    """{filing: its words}. A filing that can't be read is left out. documents has the name of the prospectus itself, as a whole filing can be ten times as long."""
    def one(key):
        cik, adsh = key
        try:
            return adsh, words(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace('-', '')}/{documents.get(adsh) or adsh + '.txt'}")
        except Exception as error:  # noqa: BLE001 - one filing less, not no file
            return adsh, print("not read", adsh, type(error).__name__) or ""
    with ThreadPoolExecutor(4) as pool:
        yield from pool.map(one, filings)


def class_names():
    """{share class: its name}, from the SEC's newest list."""
    link = re.search(r'href="([^"]+\.csv)"', institutions.download(reports.NAMES_PAGE).decode("utf8", "replace"))[1]
    names = pd.read_csv(io.BytesIO(institutions.download(institutions.SITE + link if link.startswith("/") else link)), dtype=str, keep_default_na=False)
    return names.drop_duplicates("Class ID").set_index("Class ID")["Class Name"].to_dict()


def row_of(who, one):
    """A fund in the head of the file, for the search and the lists."""
    return [who, one["name"], one["ticker"], one["kind"], one["grade"], [symbol for symbol in one["tickers"] if symbol != one["ticker"]], -one["signs"][0][1], five_years(one["years"]), "" if one["ticker"] else one.get("family", ""), *ten_years(one["years"]), one["leaves"], one["cost"], one["sold"], bool(one["limits"]), one["plain"]]


def pack(head, funds):
    blobs, places, at = [], {}, 0
    for who, about in funds.items():
        blob = gzip.compress(json.dumps(about, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0)
        places[who] = [at, len(blob)]
        blobs.append(blob)
        at += len(blob)
    packed = gzip.compress(json.dumps(head | {"places": places}, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0)
    return b"".join([struct.pack("<I", len(packed)), packed, *blobs])


def main():
    today = date.today()
    now = today.year if today.month >= 7 else today.year - 1  # a grade is as of June 30, when every fund has told the year before
    numbers, _ = grade.load()
    names = grade.lists()
    bars, index, said, fee, turnover = grade.prepare(numbers)
    index.index = index.index.set_names(["family", "year"])
    index = grade.older_years(bars, index, said, fee, names)
    last, companies = numbers.groupby("series")["filed"].max(), numbers.drop_duplicates("series").set_index("series")["cik"]
    known, tickers = json.loads(reports.read(reports.TICKERS)), {}
    called = class_names()
    paid = fee.sort_values("filed").drop_duplicates("class", keep="last").set_index("class")["fee"]
    for _, series, share, symbol in known["data"]:
        if symbol:
            tickers.setdefault(series, []).append((called.get(share, ""), symbol.strip().upper(), float(paid.get(share, math.nan))))
    history, newest, tested = {}, None, []
    for year in range(2011, now + 1):
        funds = grade.grade_year(year, last, bars, index, said, fee, turnover, names, companies)
        funds["grade"] = grade.graded(funds, grade.SIGNS).where(funds["past gap"].notna(), "")  # under three years to compare: counted among the others as in the test, but shown without a grade
        for who, letter, result in funds[["grade", "result"]].itertuples():
            if letter:
                history.setdefault(who, []).append([year, letter, "early" if year + grade.YEARS >= now else result])
        newest = funds
        if 2018 <= year <= 2020:  # the years of the test
            tested.append(funds.assign(grade=grade.graded(funds, grade.SIGNS)))
    assert len(newest) >= FEWEST, f"only {len(newest)} funds"
    known = pd.concat(tested).loc[lambda rows: rows["result"].ne("no figure")]
    print("the test by kind, in 100\n", (pd.crosstab([known["kind"], known["grade"]], known["result"], normalize="index") * 100).round(1).assign(funds=known.groupby(["kind", "grade"]).size()).to_string(), flush=True)
    known["plain"] = [follows(name, worst) for name, worst in zip(known["name"], known["steady"])]
    for plain, part in known.groupby("plain"):
        for what, rows in [("all", part), *part.groupby("kind")]:
            print("INDEX FUNDS" if plain else "OTHER FUNDS", what, len(rows), {letter: [round(float(one["result"].eq(result).mean()) * 100, 1) for result in ("kept up", "behind", "gone")] + [len(one)] for letter, one in [("any", rows), *rows.groupby("grade")]}, flush=True)
    draw = np.random.default_rng(7)
    for kind, part in known.groupby("kind"):  # whole companies are drawn, as their funds move together
        codes, companies_here = pd.factorize(part["company"].fillna("?"))
        ok, a, e, apart = part["result"].eq("kept up").to_numpy() * 100, part["grade"].eq("A").to_numpy(), part["grade"].eq("E").to_numpy(), []
        for _ in range(500):
            weight = np.bincount(draw.integers(0, len(companies_here), len(companies_here)), minlength=len(companies_here))[codes]
            apart.append(np.average(ok[a], weights=weight[a]) - np.average(ok[e], weights=weight[e]))
        print(f"A minus E, {kind}: {ok[a].mean() - ok[e].mean():.1f}, with chance {np.percentile(apart, 2.5):.1f} to {np.percentile(apart, 97.5):.1f}")
    sizes = newest["kind"].value_counts().to_dict()
    lately = bars.sort_values("filed").drop_duplicates(["series", "year"], keep="last")
    lately = {who: part.sort_values("year") for who, part in lately[lately["series"].isin(newest.index)].groupby("series")}
    filing = bars.sort_values("filed").drop_duplicates("series", keep="last").set_index("series")
    fees = grade.cheapest(fee[fee["series"].isin(newest.index)].assign(year=lambda rows: rows["filed"].str[:4].astype(int)).sort_values("filed").drop_duplicates(["series", "class", "year"], keep="last"), ["series", "year"])
    score = newest[[f"rank {sign}" for sign in grade.SIGNS]].mean(axis=1)
    cuts = {kind: [round(float(score[part.index[part["grade"].eq(letter)]].min()), 3) for letter in "ABCD"] for kind, part in newest.groupby("kind")}  # where each grade begins
    among = pd.concat([part.assign(kind=newest.at[who, "kind"]) for who, part in lately.items()]).groupby(["kind", "year"])["value"].agg(["median", "size"])
    middle = {kind: {int(year): round(float(row["median"]), 4) for (_, year), row in part.iterrows() if row["size"] >= 30} for kind, part in among.groupby(level=0)}  # of the funds that exist today
    print("where the grades begin", cuts, "\nthe middle fund by year", middle, flush=True)
    printed, funds, risk = averages(numbers), {}, risks(numbers[numbers["series"].isin(newest.index)])
    print("worst quarter known for", sum("low" in one for one in risk.values()), "funds, taxes for", sum("taxes" in one for one in risk.values()), {who: risk[who] for who in ("S000006037", "S000002839") if who in risk}, flush=True)
    print("words of the measures", numbers.loc[numbers["measure"].fillna("").str.contains("tax", case=False), "measure"].value_counts().head(12).to_dict(), flush=True)
    for who, one in newest.iterrows():
        rows = lately.get(who)
        years = [] if rows is None else [[int(year), number(value), number(index.get((one["index"], year)))] for year, value in rows[["year", "value"]].itertuples(index=False)]
        classes = tickers.get(who, [])  # funds inside insurance and pension plans have none
        own, ours = [symbol for _, symbol, _ in classes], [one for one in classes if more.our_ticker(one[1])]
        shown = next(iter(more.by_class(one["name"], [(said_, symbol, 0 if math.isnan(cost) else cost) for said_, symbol, cost in ours])), "") or next(iter(own), "")
        costs = next((cost for _, symbol, cost in classes if symbol == shown and not math.isnan(cost)), None)
        funds[who] = {
            "name": nice(one["name"]), "ticker": shown, "tickers": sorted(set(own)), "cost": number(costs), "classes": sorted([[said_, symbol, number(cost)] for said_, symbol, cost in classes if not math.isnan(cost)], key=lambda row: row[2]), "sold": bool(ours) and for_sale(nice(one["name"]), shown, costs), "index": one["index"], "kind": one["kind"], "of": sizes[one["kind"]], "grade": one["grade"], "year": now,
            "signs": [[number(one[f"rank {sign}"]), number(one[sign])] for sign in grade.SIGNS], "years": years, "fees": [[int(year), number(value)] for year, value in fees.get(who, pd.Series(dtype=float)).items()] if who in fees.index.get_level_values(0) else [],
            "past": history.get(who, []), "managers": "", "buying": "", "limits": "", "leaves": False, "narrow": narrow(one["name"], one["index"]), "plain": follows(one["name"], one["steady"]), **risk.get(who, {}),
            "filed": f"{filing.at[who, 'filed'][:4]}-{filing.at[who, 'filed'][4:6]}-{filing.at[who, 'filed'][6:]}" if who in filing.index else "", "link": f"https://www.sec.gov/Archives/edgar/data/{int(one['company'])}/{filing.at[who, 'adsh'].replace('-', '')}/{filing.at[who, 'adsh']}-index.htm" if who in filing.index else "",
        }
    cheapest = {}  # the index fund of each index that costs least, with five years behind it
    for who, one in funds.items():
        gap = five_years(one["years"])
        if re.search(r"\bindex\b|S&P 500|\bETF\b", one["name"], re.IGNORECASE) and one["ticker"] and gap is not None and abs(gap) < .003 and all(abs(year[1] - year[2]) < .01 for year in one["years"][-5:]):
            if one["index"] not in cheapest or one["signs"][0][1] > cheapest[one["index"]][1]["signs"][0][1]:
                cheapest[one["index"]] = who, one
    for who, one in funds.items():
        found = cheapest.get(one["index"])
        one["like"] = [found[1]["name"], found[1]["ticker"], -found[1]["signs"][0][1], five_years(found[1]["years"]), found[1].get("taxes")] if found and found[0] != who else None
    print("index funds to hold others against", {index: one["name"] for index, (_, one) in cheapest.items()})
    wanted = {}
    for who in funds:
        if who in filing.index:
            wanted.setdefault((filing.at[who, "cik"], filing.at[who, "adsh"]), []).append(who)
    print(len(wanted), "prospectuses to read", flush=True)
    sent = pd.concat([pd.read_parquet(path) for path in sorted(grade.DATA.glob("*-sub.parquet"))[-20:]]).drop_duplicates("adsh")
    documents = {adsh: name.replace("_htm.xml", ".htm") for adsh, name in zip(sent["adsh"], sent["instance"].fillna("")) if name.endswith("_htm.xml")} if "instance" in sent else {}
    families = dict(zip(sent["adsh"], sent["name"].fillna(""))) if "name" in sent else {}
    per_fund, missed = {}, []
    checked = {"returns": [], "fees": [], "another fund's returns": []}
    print("the prospectus itself is known for", sum(adsh in documents for _, adsh in wanted), "of them", flush=True)
    for at, (((_, adsh), here), (_, text)) in enumerate(zip(wanted.items(), texts(list(wanted), documents))):
        if at % 100 == 0:
            print(f"{at} read, {len(text):,} letters in this one", flush=True)
        for who in here:
            funds[who]["managers"] = managers(text, printed.get((adsh, who), []))
            passage = buying(text, funds[who]["managers"])
            funds[who]["buying"], funds[who]["limits"] = passage, limits(passage)
            funds[who]["family"] = nice(families.get(adsh, ""))
            if text:  # do the figures we show stand in the prospectus? The last line tells how often they would by accident
                stands = lambda share, digits, text=text: re.search(rf"(?<![\d.]){abs(share) * 100:.{digits}f}(?!\d)", text) is not None
                other = funds[draw.choice(list(funds))]["years"][-3:]
                mine = [stands(own, 2) or stands(own, 1) for _, own, _ in funds[who]["years"][-3:] if own is not None]
                checked["returns"] += mine
                if mine:
                    per_fund[f"{sum(mine)} of {len(mine)}"] = per_fund.get(f"{sum(mine)} of {len(mine)}", 0) + 1
                if len(mine) == 3 and sum(mine) in (1, 2):
                    missed.append(f"{funds[who]['name']} {funds[who]['years'][-3:]} {mine} {funds[who]['link']}")
                checked["another fund's returns"] += [stands(own, 2) or stands(own, 1) for _, own, _ in other if own is not None]
                checked["fees"] += [stands(funds[who]["fees"][-1][1], 2)] if funds[who]["fees"] else []
            funds[who]["leaves"] = bool(LEAVES.search(funds[who]["managers"]))
    print("figures found in the prospectus", {what: f"{sum(all_of_it)} of {len(all_of_it)}" for what, all_of_it in checked.items()}, "by fund", per_fund, flush=True)
    print("some of its returns not found, ten of them\n" + "\n".join(random.Random(4).sample(missed, min(10, len(missed)))))
    head = {"made": today.isoformat(), "year": now, "kinds": KINDS, "sizes": sizes, "odds": ODDS, "any": ANY, "grades": GRADES, "cuts": cuts, "middle": middle, "funds": sorted([row_of(who, one) for who, one in funds.items()], key=lambda row: row[1].lower())}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(pack(head, funds))
    with_words, leaving = sum(bool(one["managers"]) for one in funds.values()), sum(one["leaves"] for one in funds.values())
    print(f"Fund grades: {len(funds):,} funds {sizes}, {with_words:,} with the words on managers, {sum(bool(one["ticker"]) for one in funds.values()):,} with a ticker, {leaving} name somebody who leaves, {sum(len(one['years']) >= 10 for one in funds.values()):,} with ten years, {sum(not one["grade"] for one in funds.values()):,} without a grade, {OUT.stat().st_size / 1e6:.1f} MB")
    print("one industry or place against a broad index", pd.Series([one["narrow"] for one in funds.values()]).value_counts().to_dict())
    for one in funds.values():  # what the reports call a change of managers, to be read by a person
        if one["leaves"]:
            print("leaves:", one["name"], "|", " / ".join(part for part in re.split(r"(?<=[a-z\d)]\.) ", one["managers"]) if LEAVES.search(part))[:330])
    told_of = [one for one in funds.values() if one["limits"]]
    print(f"{sum(one['sold'] for one in funds.values()):,} have a ticker and a name that says nothing against buying them, {sum(bool(one['buying']) for one in funds.values()):,} with the words on buying, {len(told_of)} of those name a limit", flush=True)
    for one in random.Random(5).sample(told_of, min(45, len(told_of))):
        print("limit:", one["name"], one["ticker"], one["sold"], "|", one["limits"][:300])
    for one in sorted((one for one in funds.values() if one["ticker"] and (one["cost"] is None or one["cost"] < .0004)), key=lambda one: one["name"])[:150]:
        print("nearly free:", one["name"], one["ticker"], one["sold"], one["classes"][:6], "|", one["limits"][:120])
    print("tickers, but not for sale by name:", [(one["name"], one["ticker"]) for one in funds.values() if one["ticker"] and not one["sold"]][:140])
    for one in random.Random(6).sample([one for one in funds.values() if one["buying"]], 8):
        print("buying:", one["name"], one["ticker"], "|", one["buying"][:700])
    for who in random.Random(4).sample(sorted(funds), 14):  # to compare by hand with the filings. No grades here
        one = funds[who]
        print("--", one["name"], one["ticker"], one["index"], one["years"][-2:], one["fees"][-2:], one.get("low"), one.get("taxes"), one["link"], "\n     ", one["managers"][:420], "| LEAVES" if one["leaves"] else "")


if __name__ == "__main__":
    main()
