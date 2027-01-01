"""What became of US stock funds in the ten years after 2016, by what they cost then: one count from the SEC's public prospectus data sets.

The rule was written before the count, see docs/fund-check-up.md. Usage:  python fetch_fund_past.py    (about a minute, needs SEC_USER_AGENT)
"""

import io
import re
import zipfile

import pandas as pd

import fetch_fund_reports as reports
import fetch_institutions as institutions

START, SINCE = "2016_rr1", "20250701"
GROUPS = (0, .006, .01, 1)  # under 0.20% alone is only about 60 funds
NAMES = ("Under 0.60%", "0.60% to 0.99%", "1.00% and More")
TEN = {"AverageAnnualReturnYear10"}
BROAD = ("S&P 500", "Russell 3000", "Russell 1000", "S&P 1500", "Total US Market", "MSCI World", "MSCI ACWI")
FAMILIES = (
    (r"indexsp001", "S&P 500"), (r"(s(and|&|a?nd)?p|standard(and|&)?poor'?s?)(composite)?midcap400|(s(and|&)?p)400", "S&P MidCap 400"), (r"(s(and|&)?p)(smallcap)?600|smallcap600", "S&P SmallCap 600"), (r"(s(and|&)?p)(composite)?1500", "S&P 1500"),
    (r"(s(and|&)?p|standard(and)?poors?).{0,12}500", "S&P 500"), (r"russell.{0,4}1000", "Russell 1000"), (r"russell.{0,4}2500", "Russell 2500"), (r"russell.{0,4}2000", "Russell 2000"), (r"russell.{0,4}3000", "Russell 3000"), (r"russellmid", "Russell Midcap"),
    (r"eafe", "MSCI EAFE"), (r"(acwi|allcountryworld|acworld).{0,12}(?<!ind)ex", "MSCI ACWI ex USA"), (r"acwi|allcountryworld|acworld", "MSCI ACWI"), (r"mscieme|msciem", "MSCI Emerging Markets"), (r"msciworld", "MSCI World"), (r"dowjonesustotal|wilshire5000|crspustotal", "Total US Market"),
    (r"nasdaq100", "Nasdaq 100"), (r"msciusreit|msciusrealestate", "MSCI US REIT"),
)
BONDS = re.compile(r"bond|aggregate|treasur|municipal|muni|credit|corporate|govern|libor|tbill|highyield|indexlb|indexml|fixed|lipper|blend|composite(index)?$|benchmark|custom")
FOREIGN = ("MSCI EAFE", "MSCI ACWI ex USA", "MSCI Emerging Markets", "MSCI World", "MSCI ACWI")
OTHER_KIND = re.compile(r"target|20[1-6]\d\b|freedom|lifetime|lifecycle|lifestyle|lifepath|allocation|balanced|asset|retirement|income (?:builder|strateg|&|and)|conservative|moderate|aggressive|inverse|ultra|\bbear\b|\bbull\b|\bshort\b|[23]x\b|hedge|long[ /-]short|market neutral|covered call|option|multi-?strategy|absolute|managed futures|alternativ|convertible|real return|commodit|strategic (?:income|growth)|total return", re.IGNORECASE)  # of a fund's name in 2016
BEFORE_TAX = re.compile(r"^$|before_?tax|^basedonnav$|^nav$", re.IGNORECASE)


def family(measure):
    """The index that a filer's own word for it means, "Bonds" for one that isn't of stocks, or ""."""
    said = re.sub(r"[^a-z0-9&]", "", measure.lower())
    said = re.sub(r"reflects?no.*|returns?reflect.*", "", said)
    for words, digits in (("tenhundred", "1000"), ("twentyfivehundred", "2500"), ("twentyhundred", "2000"), ("thirtyhundred", "3000"), ("twothousandfivehundred", "2500"), ("fifteenhundred", "1500"), ("twothousand", "2000"), ("threethousand", "3000"), ("fivethousand", "5000"), ("onethousand", "1000"), ("thousand", "1000"), ("fivehundred", "500"), ("fourhundred", "400"), ("sixhundred", "600")):
        said = said.replace(words, digits)
    if BONDS.search(said):
        return "Bonds"
    for pattern, name in FAMILIES:
        if re.search(pattern, said):
            return name + (" Growth" if "growth" in said else " Value" if "value" in said else "") + (" Small Cap" if "small" in said and "MSCI" in name else "")
    return ""


def read(wanted):
    """The rows of the data sets that count, with the fund each belongs to."""
    frames = []
    for link in institutions.links(reports.FEES_PAGE):
        name = link.rsplit("/", 1)[-1].removesuffix(".zip")
        if not wanted(name):
            continue
        with zipfile.ZipFile(io.BytesIO(institutions.download(link))) as pack:
            numbers, sent = reports.table(pack, "num"), reports.table(pack, "sub")
        ten = numbers["tag"].isin(TEN) | (numbers["tag"].eq(reports.more.AVERAGE) & numbers["qtrs"].eq("40"))
        fee = numbers["tag"].isin([reports.report.FEE, reports.report.NET_FEE])
        rows = numbers[ten | fee].assign(ten=ten[ten | fee]).merge(sent.drop_duplicates("adsh")[["adsh", "cik", "filed"]], on="adsh")
        rows["value"] = pd.to_numeric(rows["value"], errors="coerce")
        rows["class"] = rows["class"].where(~rows["otherdims"].str.contains("ShareClass=C0"), rows["otherdims"].str.extract(r"ShareClass=(C\d+)", expand=False))
        named = rows["otherdims"].str.extract(r"LegalEntity=(S\d{9})", expand=False)
        rows["series"] = rows["series"].where(rows["series"].ne(""), named.fillna(""))
        alone = rows[rows["series"].ne("")].groupby("adsh")["series"].agg(lambda one: one.iloc[0] if one.nunique() == 1 else "")  # a filing about one fund
        rows["series"] = rows["series"].where(rows["series"].ne(""), rows["adsh"].map(alone).fillna(""))
        frames.append(rows.dropna(subset=["value"]))
        print(name, len(rows), flush=True)
    return pd.concat(frames, ignore_index=True)


def fees_of(rows):
    """The fee of each fund at its cheapest share class, from its newest prospectus with fees."""
    fees = rows[~rows["ten"] & rows["series"].ne("")]
    wide = fees.pivot_table(index=["series", "class", "adsh", "filed"], columns="tag", values="value", aggfunc="last").reset_index()
    wide["fee"] = wide[reports.report.NET_FEE].fillna(wide[reports.report.FEE])
    wide = wide[wide["fee"].between(0, .15)].sort_values("filed").drop_duplicates(["series", "class"], keep="last")
    return wide.groupby("series")["fee"].min()


def count(start, own):
    """The table of outcomes. own has for each fund its fee, index and outcome."""
    table = pd.crosstab(pd.cut(own["fee"], GROUPS, right=False, labels=NAMES), own["outcome"]).reindex(columns=["ahead", "behind", "gone", "no figure"], fill_value=0)
    table["funds"] = table.sum(axis=1)
    known = table["funds"] - table["no figure"]
    return table.assign(**{f"{name} %": (table[name] / known * 100).round(1) for name in ("ahead", "behind", "gone")}, median_gap=own.groupby(pd.cut(own["fee"], GROUPS, right=False, labels=NAMES), observed=False)["gap"].median().round(4))


def plain(address):
    text = reports.read(address).decode("utf8", "replace")
    return re.sub(r"\s+", " ", re.sub(r"&#?\w+;", " ", re.sub(r"<[^>]+>", " ", text)))


def main():
    pd.set_option("display.width", 300, "display.max_columns", 40, "display.max_rows", 500, "display.max_colwidth", 90)
    start, now = read(lambda name: name == START), read(lambda name: name >= "2025q3" and name[:4] in ("2025", "2026"))
    now = now[now["filed"] >= SINCE]
    page = institutions.download(reports.NAMES_PAGE).decode("utf8", "replace")
    links = re.findall(r'href="([^"]+\.csv)"', page)
    lists = lambda link: pd.read_csv(io.BytesIO(institutions.download(institutions.SITE + link if link.startswith("/") else link)), dtype=str, keep_default_na=False, encoding_errors="replace")
    listed = lists(links[0])
    print("lists", links, len(listed))
    lists_then = []
    for link in links:
        if re.search(r"201[5-8]|class\.csv", link):
            one = lists(link)
            one.columns = [re.sub(r"\W+", " ", name).strip().title().replace(" Id", " ID") for name in one.columns]
            print(link.rsplit("/", 1)[-1], len(one), list(one.columns)[:12])
            if {"Series ID", "Series Name"} <= set(one.columns):
                lists_then.append(one)
    with zipfile.ZipFile(io.BytesIO(institutions.download(next(link for link in institutions.links(reports.FEES_PAGE) if START in link)))) as pack:
        heads = reports.table(pack, "txt").loc[lambda rows: rows["tag"].eq("RiskReturnHeading") & rows["series"].ne("")]
    heads = heads.assign(name=heads["value"].map(lambda one: " ".join(re.sub(r"&#?\w+;|<[^>]+>", " ", one).split())))
    called = heads.drop_duplicates("series").set_index("series")["name"]
    called = called[called.str.len().between(6, 120)]
    for one in [*lists_then, listed]:  # some headings only say Fund Summary
        names_of = one.drop_duplicates("Series ID").set_index("Series ID")["Series Name"]
        weak = called.index[called.str.contains(r"^(?:fund )?summary|^risk", case=False) & called.index.isin(names_of.index)]
        called[weak] = names_of[weak]
        called = pd.concat([called, names_of[~names_of.index.isin(called.index)]])
    by_class = dict(zip(listed["Class ID"], listed["Series ID"]))
    now["series"] = now["series"].where(now["series"].ne(""), now["class"].map(by_class).fillna(""))
    there = set(listed["Series ID"]) | set(now["series"])

    fees = fees_of(start)
    said = start[start["ten"].eq(True) | start["measure"].ne("")]
    said = start[start["measure"].ne("") & start["series"].ne("")].assign(family=lambda rows: rows["measure"].map(family))
    print("2016 names not sorted:", said.loc[said["family"].eq("") & ~said["measure"].str.contains("tax|market|nav", case=False), "measure"].value_counts().head(60).to_dict())
    names = said[said["family"].ne("")].groupby("series")["family"].agg(lambda one: list(dict.fromkeys(one)))
    stock = names[names.map(lambda one: "Bonds" not in one)]
    stock = stock[stock.index.isin(called.index)]
    other = stock.index.map(called).str.contains(OTHER_KIND)
    print("without a name", (~names[names.map(lambda one: "Bonds" not in one)].index.isin(called.index)).sum())
    print(len(stock), "name only stock indexes,", other.sum(), "are of another kind by their name, such as", list(stock.index[other].map(called)[:40]))
    stock = stock[~other]
    specific = stock.map(lambda one: next((name for name in one if name not in BROAD), one[0]))
    broad = stock.map(lambda one: next((name for name in one if name in BROAD), one[0]))

    ten = now[now["ten"] & now["series"].ne("")]
    ten = ten.assign(family=ten["measure"].map(family), before=ten["measure"].map(lambda one: bool(BEFORE_TAX.search(one))) & ten["class"].ne(""))
    newest = ten[ten["before"]].sort_values("filed").drop_duplicates("series", keep="last").set_index("series")["adsh"]
    mine = ten[ten["adsh"].eq(ten["series"].map(newest))]
    returns, filed = mine[mine["before"]].groupby("series")["value"].max().loc[lambda one: one.abs() < .6], mine.groupby("series")["filed"].max()
    indexes = mine[~mine["before"] & mine["family"].ne("")].groupby(["series", "family"])["value"].median()
    year = lambda day: 2025 if day >= "20260301" else 2024 if day < "20260101" else 0
    known = mine[~mine["before"]].assign(year=lambda rows: rows["filed"].map(year))
    middle = known[known["family"].ne("")].groupby(["family", "year"])["value"].agg(["median", "count"])
    print("What funds say about an index over ten years\n", middle[middle["count"] >= 5].to_string())

    def outcomes(index):
        rows = []
        for series, name in index.items():
            if series not in fees.index:
                continue
            row = {"series": series, "fee": fees[series], "index": name, "outcome": "gone", "gap": None, "fund": None, "theirs": None}
            if series in there:
                theirs = indexes.get((series, name))
                if theirs is None and series in filed.index and (name, year(filed[series])) in middle.index and year(filed[series]):
                    theirs = middle.at[(name, year(filed[series])), "median"]
                row["outcome"] = "no figure"
                if series in returns.index and theirs is not None:
                    gap = returns[series] - theirs
                    row |= {"outcome": "ahead" if gap > 0 else "behind", "gap": gap, "fund": returns[series], "theirs": theirs, "adsh": newest[series]}
            rows.append(row)
        return pd.DataFrame(rows)

    own = outcomes(specific)
    print("\n==== against the most specific index\n", count(start, own).to_string())
    print("\n==== against the broad one\n", count(start, outcomes(broad)).to_string())
    foreign = own["index"].str.startswith(FOREIGN)
    print("\n==== US indexes\n", count(start, own[~foreign]).to_string(), "\n==== foreign and world indexes\n", count(start, own[foreign]).to_string())
    print("\nindexes", own["index"].value_counts().to_dict())
    cik = now.drop_duplicates("adsh").set_index("adsh")["cik"]
    told = own.dropna(subset=["fund"]).sample(12, random_state=11)
    print("\n==== to check by hand\n", told.assign(name=told["series"].map(called), cik=told["adsh"].map(cik)).to_string())
    for row in told.itertuples():
        text = plain(f"https://www.sec.gov/Archives/edgar/data/{cik[row.adsh]}/{row.adsh.replace('-', '')}/{row.adsh}.txt")
        at = [found.start() for found in re.finditer(re.escape(f"{row.fund * 100:.2f}"), text)]
        words = [word for word in re.findall(r"[a-z0-9]+", called[row.series].lower()) if word not in ("fund", "summary", "portfolio", "the", "of", "series", "overview", "key", "facts", "about")][-4:]
        near = [text[max(0, one - 300):one + 40] for one in at if all(word in text[max(0, one - 900):one].lower() for word in words) and re.search(r"10 ?-?years?|ten years?", text[max(0, one - 900):one], re.IGNORECASE)][:2]
        print("--", row.series, called[row.series], f"{row.fund:.2%}", near or f"{len(at)} times, none near a table")
    gone = own[own["outcome"].eq("gone")].sample(14, random_state=7)
    print(gone.assign(name=gone["series"].map(called))[["series", "fee", "index", "name"]].to_string())
    names_now = listed["Series Name"].str.lower()
    print("same name today under another number:", {name: list(listed.loc[names_now.eq(name.lower()), "Series ID"].unique()) for name in gone["series"].map(called)})
    print("largest gaps\n", own.dropna(subset=["gap"]).assign(name=own["series"].map(called)).sort_values("gap").pipe(lambda rows: pd.concat([rows.head(10), rows.tail(10)])).to_string())


if __name__ == "__main__":
    main()
