"""One clean table of yearly figures for every US company, those that no longer exist included.

Pure logic: no Streamlit, no network, no file access. fetch_company_database.py downloads and saves.

Every fiscal year has each main figure twice: as the annual report first stated it, with the day it became public, and as it
stands after later corrections. A test of a strategy needs the first, a chart of a company's past the second.

Rules:
- A blank is better than a wrong number. The state of a figure says whether it was taken from a filing, worked out from several
  figures, or left blank, and why.
- "First" is blank for years that are only known from a later report, such as those before computer-readable filings.
- Earnings per share and shares are first given as they were stated. The latest are on the basis of the last split we can see.

Known gaps:
- Companies outside US GAAP, and those that never had LEAST_ASSETS, aren't here.
- A year is missing when no annual report with readable figures covers it.
- Debt from yearly_table() is "not confirmed": don't show it. with_debt() replaces it by the sum of the loans on the balance
  sheet itself (balance_debt.py). It is blank for about one year in fifteen, and loans shown only in the notes aren't in it.
- Operating profit can be a sum over segments at the few companies that state only that, such as Lear.
- How a company ended is read from the kinds of forms it filed, so it is a likely reason and not a certain one.
"""

import numpy as np
import pandas as pd

import company_history as history
import point_in_time as pit
import statements

LEAST_ASSETS = 5e7  # dollars, at any time since 2008. Below it are mostly shells
MAIN = ("sales", "operatingIncome", "netIncome", "operatingCash", "capitalSpending", "assets", "equity", "debt", "eps", "shares")
# The other lines of the statements. A company that doesn't state one has a blank, which isn't a zero.
EXTRA = (
    "costOfSales", "research", "selling", "depreciation", "stockPay", "interest", "netInterestIncome", "pretax", "tax",
    "investingCash", "financingCash", "acquisitions", "dividends", "buybacks",
    "cash", "shortInvestments", "receivables", "inventory", "currentAssets", "property", "goodwill", "intangibles", "longInvestments",
    "payables", "currentLiabilities", "deposits", "minority", "liabilities",  # a new one goes at the end, see filed_history.complete()
)
WITHOUT_SIGN = ("capitalSpending", "interest", "dividends", "buybacks")  # some companies file these costs as negative numbers
PER_SHARE = ("eps", "shares")
TAGS_OF = {
    "sales": history.REVENUE, "operatingIncome": pit.OPERATING_INCOME, "netIncome": pit.NET_INCOME, "operatingCash": pit.OPERATING_CASH,
    "capitalSpending": pit.CAPEX, "assets": ("Assets",), "equity": pit.EQUITY, "eps": pit.EPS, "shares": pit.DILUTED_SHARES,
} | {name: statements.FLOWS.get(name) or statements.BALANCES[name] for name in EXTRA}
BOTH_SIDES = "LiabilitiesAndStockholdersEquity"  # has to be the same as total assets
ALL_COSTS = "CostsAndExpenses"
TAGS = set(statements.TAGS) | {BOTH_SIDES, ALL_COSTS}
ANNUAL = ("10-K", "20-F", "40-F")
LATEST_REPORT = 550  # days after the year's end; a "first" report later than this isn't the year's own
SLIP = 500  # two versions of one figure this many times apart: one is in the wrong units
USUAL = 30  # a figure within this many times of the company's usual ones is believable
EXACT = 0.001
FITS = 1.5  # profit divided by earnings per share may differ this much from the shares, for preferred dividends and the like
CLEAR_EPS = 0.05  # dollars; below it earnings per share are too rounded to compare with
FEWEST_SHARES = 1e5
QUIET = 550  # days without an annual or quarterly report: the company no longer reports
LAST_MONTHS = 550  # days before the last filing in which the reason for the end is looked for
BOUGHT = ("DEFM14A", "PREM14A", "DEFM14C", "PREM14C", "SC 14D9", "SC TO-T", "SC 13E3", "425")
TAKEN, WORKED_OUT, NOT_FOUND, STOPPED = "taken", "worked out", "not found", "stopped by a check"
UNCONFIRMED = "not confirmed"  # debt: a check against 200 reports found about one in ten wrong, because loans stand under many names
ADDED_UP = "added up"  # debt from the balance sheet itself
SAME_SHEET = 0.01  # total assets may differ this much between the table and the balance sheet that debt comes from
MOST_DEBT = 3  # times the assets


def with_sources(companyfacts):
    """tidy_facts() with two more columns: the form and the SEC's number of the filing each figure came from."""
    facts = pit.tidy_facts(companyfacts, {**pit.USED_TAGS, "us-gaap": TAGS})
    rows = [
        (tag, entry.get("start"), entry["end"], entry["filed"], float(entry["val"]), entry.get("form", ""), entry.get("accn", ""))
        for tags in companyfacts.get("facts", {}).values() for tag, body in tags.items() if tag in TAGS or tag == pit.COVER_SHARES
        for entries in body.get("units", {}).values() for entry in entries
    ]
    if facts.empty:
        return facts.assign(form="", number="")
    sources = pd.DataFrame(rows, columns=[*pit.COLUMNS, "form", "number"])
    for name in ("start", "end", "filed"):
        sources[name] = pd.to_datetime(sources[name])
    return facts.drop_duplicates().merge(sources.drop_duplicates(pit.COLUMNS), on=pit.COLUMNS, how="left")


def without_slips(facts):
    """The facts without versions in the wrong units, such as 34,792 where another filing says 34,792,000, or a zero.

    Only a figure that was filed twice can show it. The version nearer to the company's usual size stays, and when neither
    fits, both stay.
    """
    if facts.empty:
        return facts
    size = facts["val"].abs()
    period = [facts["tag"], facts["start"].fillna(pd.Timestamp(0)), facts["end"]]
    most, least = size.groupby(period).transform("max"), size.groupby(period).transform("min")
    slipped = most > SLIP * least
    if not slipped.any():
        return facts
    usual = facts["tag"].map(size[~slipped & (size > 0)].groupby(facts["tag"]).median())
    fits = size.between(usual / USUAL, usual * USUAL)
    any_fits = fits.groupby(period).transform("any")
    return facts[~(slipped & any_fits & ~fits)]


def annual_reports(facts):
    """{day a fiscal year ends: (day its own annual report was filed, the SEC's number of it)}, oldest first."""
    from_annual = facts[facts["form"].str.startswith(ANNUAL, na=False) & facts["tag"].isin(history.TAGS) & facts["start"].notna()]
    years = from_annual[(from_annual["end"] - from_annual["start"]).dt.days.between(350, 380)]
    found = {}
    # The newest year in a report is its own. The others are there to compare with.
    for (filed, number), end in years.groupby(["filed", "number"])["end"].max().items():
        day = end.toordinal()
        if 0 < filed.toordinal() - day <= LATEST_REPORT and not any(abs(day - other) <= pit.TOLERANCE for other in found):
            found[day] = (filed.toordinal(), number)
    return dict(sorted(found.items()))


def fiscal_years(facts, reports):
    """Day counts of all fiscal year ends, oldest first: those with a report, and those shown beside them in one."""
    annual = facts[facts["tag"].isin(history.TAGS) & (facts["end"] - facts["start"]).dt.days.between(350, 380)]
    seen, years = sorted({end.toordinal() for end in annual["end"]}), set(reports)
    for own in reports:
        end = own
        for _ in range(4):
            before = [day for day in seen if 350 <= end - day <= 380]
            if not before:
                break
            end = min(before, key=lambda day: abs(end - day - pit.YEAR))
            if any(abs(end - year) < 350 - pit.TOLERANCE for year in years):
                break  # already there, or it overlaps another fiscal year after the company moved its year end
            years.add(end)
    return sorted(years)


def _whole_spending(sizes, value):
    """False when the spending on equipment comes from a line that names only a part of it."""
    lines = _lines_with(sizes, "capitalSpending", value)
    return not lines or bool(lines - statements.PARTIAL_SPENDING)


def _read(facts, date, ends, splits=()):
    """The main figures as known on the day, one dict for each year end."""
    known = pit.known_on(facts, date)
    known = statements.fix_fourth_quarters(known | pit.pooled(known, pit.CAPEX))
    sales = history.revenue_series(known, ends)
    rows = []
    for end, total in zip(ends, sales):
        row = statements.one_year(known, end, splits) | {"sales": total, "allCosts": history.yearly(known.get(ALL_COSTS, []), end)}
        row["statedShares"], row["shares"] = row["shares"], _right_shares(row)
        rows.append(row)
    return rows


def _first_stated(own, name, latest):
    """What the year's own report said, from the same line that the latest figure comes from. NaN if it had no such line.

    own has (line, days it covers, value) of every figure for the year in the report.
    """
    if name == "eps":  # the diluted one first, as the two can be the same today and weren't then
        own = sorted((line for line in own if line[0] in pit.EPS), key=lambda line: pit.EPS.index(line[0]))
    for tag, days, value in own:
        if tag in latest and tag in TAGS_OF.get(name, ()) and (name in ("assets", "equity", "cash", "receivables", "inventory") or 350 <= days <= 380):
            return value
    return np.nan


def _lines_with(sizes, name, value):
    """The names of the lines that hold the value for the year. sizes has the values of each line, without their signs."""
    return {tag for tag in TAGS_OF.get(name, ()) if abs(value) in sizes.get(tag, ())}


def _other_side(facts, end):
    """Total liabilities and equity in the newest filing with the year's total assets, or NaN if it doesn't state them.

    Another filing can't be used: when a new accounting rule changes the assets of a past year, often only they are restated.
    """
    near = facts[facts["tag"].isin(["Assets", BOTH_SIDES]) & ((facts["end"] - pd.Timestamp.fromordinal(end)).dt.days.abs() <= pit.TOLERANCE)]
    assets = near[near["tag"].eq("Assets")].sort_values("filed", kind="stable")
    if assets.empty:
        return np.nan
    newest = assets.iloc[-1]
    other = near[near["tag"].eq(BOTH_SIDES) & near["number"].eq(newest["number"]) & near["end"].eq(newest["end"])]
    return other["val"].iloc[-1] if len(other) else np.nan


def _right_shares(row):
    """The number of shares, in single ones, or NaN when it doesn't fit profit and earnings per share.

    Some companies file it in thousands, and some state only one class of their shares.
    """
    shares, eps = row["shares"], row["eps"]
    if not shares > 0:
        return np.nan
    if np.isfinite(eps) and abs(eps) >= CLEAR_EPS:
        implied = [abs(row[name] / eps) for name in ("netIncome", "commonIncome") if np.isfinite(row[name]) and row[name]]
        for size in (1, 1e3, 1e6):
            if any(1 / FITS <= shares * size / count <= FITS for count in implied):
                return shares * size
        if implied:
            return np.nan
    return shares if shares >= FEWEST_SHARES else np.nan


def _same(a, b):
    return bool(np.isfinite(a) and np.isfinite(b) and abs(a - b) <= EXACT * max(abs(a), abs(b)))


def problems(row, before=None, after=None):
    """{figure: why it can't be right} for one year. before and after are the years beside it."""
    found = {}
    assets, both = row["assets"], row.get("bothSides", np.nan)
    if np.isfinite(assets) and np.isfinite(both) and abs(assets - both) > EXACT * max(abs(assets), abs(both)):
        found["assets"] = "the two sides of the balance sheet differ"
    if row["equity"] > assets * (1 + EXACT):
        found["equity"] = "more equity than assets"
    if row["debt"] > assets * MOST_DEBT:
        found["debt"] = "three times as much debt as assets"
    if np.isfinite(row["statedShares"]) and not np.isfinite(row["shares"]):
        found["shares"] = "doesn't fit profit and earnings per share"
    operating, pretax = row["operatingIncome"], row["pretax"]
    left = row["sales"] - row.get("allCosts", np.nan)  # what sales leave after all costs
    if not np.isfinite(operating):
        pass
    elif operating == row["netIncome"] and np.isfinite(pretax) and not _same(operating, pretax):
        found["operatingIncome"] = "it is the net profit"
    elif np.isfinite(left) and _same(left, pretax) and not _same(operating, pretax):
        found["operatingIncome"] = "a sum over segments, because all costs were taken off before the profit before tax"
    if row["sales"] < 0:
        found["sales"] = "negative sales"
    for name in ("assets", "sales", "shares"):
        beside = [other[name] for other in (before, after) if other and other[name] > 0]
        if len(beside) == 2 and row[name] > 0 and (row[name] < min(beside) / SLIP or row[name] > max(beside) * SLIP):
            found[name] = "far from the years beside it"
    return found


def yearly_table(companyfacts):
    """One row for each fiscal year with every main figure, first and latest, in dollars, and the state of each."""
    return yearly_from(with_sources(companyfacts))


def yearly_from(facts):
    """yearly_table() from the lines that with_sources() gives, or that filed.parquet keeps."""
    facts = without_slips(facts)
    if facts.empty:
        return pd.DataFrame()
    facts = history.drop_mislabeled(facts)
    reports = annual_reports(facts)
    ends = fiscal_years(facts, reports)
    if not ends:
        return pd.DataFrame()
    last = facts["filed"].max() + pd.Timedelta(days=1)
    latest = _read(facts, last, ends, statements.find_splits(facts))
    rows = []
    for i, end in enumerate(ends):
        of_year = facts[(facts["end"] - pd.Timestamp.fromordinal(end)).dt.days.abs() <= pit.TOLERANCE]
        sizes = {tag: set(values) for tag, values in of_year["val"].abs().groupby(of_year["tag"])}
        now = latest[i] | {"bothSides": _other_side(of_year, end)}
        wrong = problems(now, latest[i - 1] if i else None, latest[i + 1] if i + 1 < len(ends) else None)
        if not _whole_spending(sizes, now["capitalSpending"]):
            wrong["capitalSpending"] = "only a part of the spending"
        row = {"yearEnd": pd.Timestamp.fromordinal(end), "firstFiled": pd.NaT, "report": None, "bank": np.isfinite(now["netInterestIncome"])}
        row["signsOfDebt"] = bool((of_year["tag"].isin(pit.DEBT_TAGS + pit.DEBT_SIGNS) & of_year["start"].isna() & (of_year["val"] > 0)).any())
        own = then = None
        if end in reports:
            filed, number = reports[end]
            row |= {"firstFiled": pd.Timestamp.fromordinal(filed), "report": number}
            own = of_year[of_year["number"].eq(number)]
            own = list(zip(own["tag"], (own["end"] - own["start"]).dt.days, own["val"]))
            around = facts[(facts["end"] > pd.Timestamp.fromordinal(int(end - 3 * pit.YEAR))) & (facts["filed"] <= pd.Timestamp.fromordinal(filed))]
            then = _read(around, pd.Timestamp.fromordinal(filed + 1), [year for year in ends if end - 2 * pit.YEAR - 30 <= year <= end])[-1]
        for name in MAIN + EXTRA:
            value = now[name]
            lines = _lines_with(sizes, name, value) if np.isfinite(value) else set()
            row[name] = np.nan if name in wrong else value
            row[f"{name}State"] = STOPPED if name in wrong else NOT_FOUND if not np.isfinite(value) else UNCONFIRMED if name == "debt" else TAKEN if lines else WORKED_OUT
            first = np.nan
            if own is not None and name not in wrong:
                first = _first_stated(own, name, lines)
                first = then[name] if name == "shares" or not np.isfinite(first) else abs(first) if name in WITHOUT_SIGN else first
            row[f"{name}First"] = first
        rows.append(row)
    table = pd.DataFrame(rows)
    figures = table[list(MAIN)]
    return table[figures[["netIncome", "assets", "operatingCash"]].notna().any(axis=1)].reset_index(drop=True)


def lends(industry_code):
    """Whether the SEC's industry code is one of banks, lenders and brokers, whose business is to borrow. True for a missing code."""
    return not industry_code or 6000 <= int(industry_code) < 6300


def with_debt(table, sheets):
    """The table of all companies (yearly_table with a column cik) with debt read from the balance sheets (balance_debt.sheets)."""
    table = table.reset_index(drop=True)
    days = table[["cik", "yearEnd", "report", "assets", "assetsFirst", "signsOfDebt"]].reset_index(names="row")
    pairs = days.merge(sheets.rename(columns={"assets": "sheetAssets"}), on="cik")
    pairs = pairs[(pairs["end"] - pairs["yearEnd"]).dt.days.abs() <= pit.TOLERANCE]
    # Another balance sheet in the same report, such as a subsidiary's, shows by its total.
    apart = np.fmin((pairs["assets"] / pairs["sheetAssets"] - 1).abs(), (pairs["assetsFirst"] / pairs["sheetAssets"] - 1).abs())
    unseen = pairs["debt"].eq(0) & pairs["signsOfDebt"]  # the notes speak of loans that the balance sheet doesn't show
    good = pairs[(apart <= SAME_SHEET) & pairs["debt"].notna() & ~unseen & (pairs["debt"] <= MOST_DEBT * pairs["sheetAssets"])]
    first = good[good["own"] & good["number"].eq(good["report"])].drop_duplicates("row").set_index("row")["debt"]
    latest = good.sort_values("filed", kind="stable").drop_duplicates("row", keep="last").set_index("row")["debt"]
    debt = latest.reindex(table.index)
    return table.assign(debt=debt, debtFirst=first.reindex(table.index), debtState=np.where(debt.notna(), ADDED_UP, NOT_FOUND)).drop(columns="signsOfDebt")


def changed(table, name, by=0.01):
    """True for the years in which a figure now differs from its first version. Not for figures per share, which splits change."""
    first, latest = table[f"{name}First"], table[name]
    return first.notna() & latest.notna() & ((latest - first).abs() > by * first.abs())


def life(record, today):
    """Who the company is and what became of it, from the SEC's submissions JSON."""
    recent = pd.DataFrame({name: record["filings"]["recent"].get(name, []) for name in ("form", "filingDate", "items")})
    reports = recent[recent["form"].str.startswith((*ANNUAL, "10-Q"), na=False)]["filingDate"]
    last = reports.max() if len(reports) else None
    row = {
        "cik": int(record["cik"]), "name": record.get("name"), "formerNames": "; ".join(old["name"] for old in record.get("formerNames") or []),
        "tickers": " ".join(filter(None, record.get("tickers") or [])), "industryCode": record.get("sic") or "",
        "industry": record.get("sicDescription") or "", "lastReport": last, "ended": "",
    }
    if last and pd.Timestamp(today) - pd.Timestamp(last) <= pd.Timedelta(days=QUIET) and not _left(recent, last):
        return row
    return row | {"ended": _reason(recent)}


def _left(recent, last_report):
    """True when the company told the SEC after its last report that it stops reporting."""
    return recent["form"].str.startswith("15-", na=False)[recent["filingDate"] >= last_report].any()


def _reason(recent):
    if recent.empty:
        return "unknown"
    days = pd.to_datetime(recent["filingDate"])
    # Papers about old shares can follow for years, so the end is the last report or notice of leaving.
    leaving = recent["form"].str.startswith((*ANNUAL, "10-Q", "15-", "25"), na=False)
    end = days[leaving].max() if leaving.any() else days.max()
    late = recent[days.between(end - pd.Timedelta(days=LAST_MONTHS), end + pd.Timedelta(days=90))]
    items = set(",".join(late["items"].fillna("")).split(","))
    if "1.03" in items:
        return "bankruptcy"
    if late["form"].str.startswith(BOUGHT, na=False).any() or {"2.01", "5.01"} <= items or {"3.01", "5.01"} <= items:
        return "bought or merged"
    if late["form"].str.startswith("15-", na=False).any():
        return "stopped reporting"
    if late["form"].str.startswith("25", na=False).any():
        return "left its exchange"
    return "unknown"
