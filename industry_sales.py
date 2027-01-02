"""Industry Sales, the parts that follow the newest reports: every listed company beside its industry, profit beside sales, and who has reported already.

Pure logic: no Streamlit, no network. The figures come from filed_history.parquet, which is renewed every night, and the industries
from data/company_industries.csv. docs/company-signs.md has the rules.
"""

import pandas as pd

OTHERS = "All Others"
LEAST_SALES = 25e6  # in the quarter a year before
LEAST = 10  # companies, under which an industry's share or middle isn't shown
MOST_IN = 0.75  # of the companies of the quarter before have to be in, until a quarter becomes the page's own
DAYS = 30  # a report is new for so long
LATE = pd.Timedelta(days=45)  # half a quarter: it counts for the calendar quarter that most of its days are in
NEWS = 60  # days after a quarter, within which an announcement is of this quarter
PAST = 9  # quarters of a company in the evidence: the newest and eight before it, so that each of the last has its year before
AGAIN = 8  # quarters that are counted again from the listed companies, as many as the tab Quarter by Quarter shows
COLUMNS = ["ticker", "kind", "end", "firstFiled", "sales", "operatingIncome"]


def growth_table(rows, industries):
    """A row for each company and calendar quarter that has the same one a year before. industries is {ticker: industry}, without banks, insurers and property."""
    rows = rows[rows["kind"].eq("quarter") & rows["sales"].gt(0) & rows["ticker"].isin(industries)][COLUMNS]
    rows = rows.assign(end=pd.to_datetime(rows["end"]), filed=pd.to_datetime(rows["firstFiled"]))
    rows["quarter"] = (rows["end"] - LATE).dt.to_period("Q")
    rows = rows.sort_values(["ticker", "end"]).drop_duplicates(["ticker", "quarter"], keep="last")
    before = rows.assign(quarter=rows["quarter"] + 4)[["ticker", "quarter", "sales", "operatingIncome"]]
    both = rows.merge(before, on=["ticker", "quarter"], suffixes=("", "Before"))
    both = both[both["salesBefore"] >= LEAST_SALES].reset_index(drop=True)
    both["industry"] = both["ticker"].map(industries)
    both["growth"] = 100 * (both["sales"] / both["salesBefore"] - 1)
    known = both["operatingIncome"].notna() & both["operatingIncomeBefore"].notna()
    both["margin"] = (100 * both["operatingIncome"] / both["sales"]).where(known)
    both["marginBefore"] = (100 * both["operatingIncomeBefore"] / both["salesBefore"]).where(known)
    return both.drop(columns=["kind", "firstFiled", "operatingIncome", "operatingIncomeBefore"])


def main_quarter(table):
    """The newest quarter that nearly everybody has reported."""
    counts = table.groupby("quarter").size().sort_index()
    full = [quarter for quarter, count in counts.items() if count >= MOST_IN * counts.get(quarter - 1, 0)]
    return full[-1]


def of_industry(own):
    """What one industry's companies say together about a quarter."""
    known = own.dropna(subset=["margin", "marginBefore"])
    moved = known["margin"] - known["marginBefore"]
    enough = len(known) >= LEAST
    return {
        "n": len(own), "grew": int(own["growth"].gt(0).sum()), "typical": round(float(own["growth"].median()), 1),
        "known": len(known), "wider": int(moved.gt(0).sum()), "margin": round(float(known["margin"].median()), 1) if enough else None, "moved": round(float(moved.median()), 1) if enough else None,
    }


def with_places(own):
    """Each company's part of the sales of its industry's listed companies, in percent, and how it moved in a year. Only companies with both quarters count, so a newcomer moves nobody."""
    part, before = 100 * own["sales"] / own["sales"].sum(), 100 * own["salesBefore"] / own["salesBefore"].sum()
    return own.assign(part=part, taken=part - before)


def put_together(rows, industries, names):
    """Everything that visitor_tools/industries.js draws. names is {ticker: company}."""
    table = growth_table(rows, industries)
    main = main_quarter(table)
    now, last = table[table["quarter"] == main], table[table["quarter"] == main - 1].set_index("ticker")["growth"]
    order = sorted(set(now["industry"]) - {OTHERS}) + [OTHERS]
    number = lambda value, digits=1: None if pd.isna(value) else round(float(value), digits)
    whole, companies = [], []
    for at, name in enumerate(order):
        own = with_places(now[now["industry"] == name])
        whole.append({"name": name} | of_industry(own))
        for row in own.itertuples():
            companies.append([row.ticker, names.get(row.ticker, row.ticker), at, number(row.sales / 1e6), number(row.growth), number(row.margin), number(row.marginBefore), number(row.part, 2), number(row.taken, 2), number(last.get(row.ticker)), f"{row.end:%Y-%m-%d}", number(row.salesBefore / 1e6)])
    until = table["filed"].max()
    since = until - pd.Timedelta(days=DAYS)
    before = table.assign(quarter=table["quarter"] + 1)[["ticker", "quarter", "growth"]]
    newer = table[(table["filed"] >= since) & (table["quarter"] >= main)].merge(before, on=["ticker", "quarter"], how="left", suffixes=("", "Last")).sort_values(["quarter", "filed", "sales"]).drop_duplicates("ticker", keep="last").sort_values(["filed", "sales"], ascending=False)
    newer = newer[newer["industry"].isin(order)]
    fresh = [[row.ticker, names.get(row.ticker, row.ticker), order.index(row.industry), f"{row.end:%Y-%m-%d}", f"{row.filed:%Y-%m-%d}", number(row.sales / 1e6), number(row.growth), number(row.growthLast)] for row in newer.itertuples()]
    early = table[(table["quarter"] == main + 1) & table["industry"].isin(order)].merge(before, on=["ticker", "quarter"], how="left", suffixes=("", "Last")).sort_values(["filed", "sales"], ascending=False)
    early = [[row.ticker, names.get(row.ticker, row.ticker), order.index(row.industry), f"{row.end:%Y-%m-%d}", f"{row.filed:%Y-%m-%d}", number(row.sales / 1e6), number(row.growth), number(row.growthLast)] for row in early.itertuples()]
    return {"quarter": str(main), "next": str(main + 1), "came": int(table["quarter"].eq(main + 1).sum()), "since": f"{since:%Y-%m-%d}", "until": f"{until:%Y-%m-%d}", "industries": whole, "companies": companies, "fresh": fresh, "early": early}


def longer(found, rows, industries):
    """The counts of company_signs.json, with the newest quarters counted again from the listed companies, so that every tab says the same and they can be compared with each other. A quarter comes in once nearly everybody has reported it."""
    table = growth_table(rows, industries)
    held_until, last = pd.Period(found["quarters"][-1]), main_quarter(table)
    if held_until > last:
        return found
    first = max(last - AGAIN + 1, pd.Period(found["quarters"][0]))
    first = min(first, held_until)
    keep = found["quarters"].index(str(first))
    span = [str(quarter) for quarter in pd.period_range(first, last)]
    prices = found["prices"] + [None] * (last - held_until).n

    def more(own, held, named=False):
        by = {str(quarter): part for quarter, part in own.groupby("quarter")}
        parts = [by.get(quarter, own.iloc[:0]) for quarter in span]
        out = held | {"n": held["n"][:keep] + [len(part) for part in parts], "grew": held["grew"][:keep] + [int(part["growth"].gt(0).sum()) for part in parts], "middle": held["middle"][:keep] + [round(float(part["growth"].median()), 1) if len(part) else 0.0 for part in parts]}
        if "real" in held:
            out["real"] = held["real"][:keep] + [None if price is None else int(part["growth"].gt(price).sum()) for part, price in zip(parts, prices[-len(span):])]
        if named:
            out["named"] = [[row.ticker, round(row.sales / 1e6, 1), round(row.salesBefore / 1e6, 1)] for row in parts[-1].nlargest(8, "sales").itertuples()]
        return out

    return found | {"quarters": found["quarters"][:keep] + span, "prices": prices, "all": more(table, found["all"]), "others": more(table[table["industry"] == OTHERS], found["others"]),
        "industries": {name: more(table[table["industry"] == name], held, True) for name, held in found["industries"].items()}}


def evidence(rows, reports, among):
    """What stands behind each company's figure, for the page's right side: {ticker: [[end, sales in millions, report, kind, day it was filed]]}, the newest last. among are the
    tickers on the page. reports has a row for each report to the SEC. Until a report is filed, the company's announcement to the SEC stands in. The address is without the part that all have in common, and only there where the page links it."""
    start = "https://www.sec.gov/Archives/edgar/data/"
    rows = rows[rows["kind"].eq("quarter") & rows["sales"].gt(0) & rows["ticker"].isin(among)].assign(end=lambda table: table["end"].astype(str).str[:10])
    rows = rows.sort_values(["ticker", "end"]).drop_duplicates(["ticker", "end"], keep="last").groupby("ticker").tail(PAST)
    known = {(row.ticker, str(row.period)[:10]): row for row in reports[reports["ticker"].isin(among) & reports["kind"].ne("release") & reports["url"].str.startswith(start, na=False)].itertuples()}
    news = reports[reports["ticker"].isin(among) & reports["kind"].eq("release") & reports["url"].str.startswith(start, na=False)].groupby("ticker")
    news = {ticker: list(own.itertuples()) for ticker, own in news}
    found = {}
    for row in rows.itertuples():
        report = known.get((row.ticker, row.end)) or next((one for one in news.get(row.ticker, []) if 0 < (pd.Timestamp(one.filed) - pd.Timestamp(row.end)).days <= NEWS), None)
        found.setdefault(row.ticker, []).append([row.end, round(row.sales / 1e6, 3), *([report.url[len(start):], {"annual": "year", "release": "news"}.get(report.kind, "quarter"), str(report.filed)[:10]] if report else [])])
    return found


def unproven(companies, proof):
    """Tickers of companies whose growth has no report behind it for the quarter or the one a year before. They never carry a finding that the page opens with."""
    def proven(ticker, end):
        behind = [row[0] for row in proof.get(ticker, []) if len(row) > 2]
        return end in behind and any(abs((pd.Timestamp(end) - pd.Timestamp(day)).days - 365) < 25 for day in behind)
    return [row[0] for row in companies if not proven(row[0], row[10])]
