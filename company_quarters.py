"""The quarters of every US company, on the same terms as the yearly table in company_database.py.

Pure logic: no Streamlit, no network, no file access. fetch_company_database.py downloads and saves.

Every quarter has each figure twice: as the quarter's own report first stated it, with the day it became public, and as it
stands after later corrections. All figures are of the three months alone, never of the year to date.

How a quarter is read:
- Taken: the report states the three months.
- Worked out: the report states only the year to date, as for all cash flows, so the months before are taken off. The fourth
  quarter is the year less its first nine months, because annual reports don't state it.
- First version: one of the two totals was corrected later and the other wasn't, as after the sale of a business. Taking one
  from the other would mix two different companies, so both are read as they stood in the quarter's own report.

Known gaps:
- The number of shares isn't stated for a fourth quarter. It stays blank.
- Earnings per share of a fourth quarter are a difference of two averages. They are blank if they don't fit the profit.
- Quarters that a company never stated apart, such as those of most foreign companies, aren't here.
- A blank is better than a wrong number, and a blank doesn't mean zero.
"""

import numpy as np
import pandas as pd

import company_database as database
import company_history as history
import point_in_time as pit
import statements

BALANCES = ("assets", "equity", *(name for name in database.EXTRA if name in statements.BALANCES))
FIGURES = tuple(name for name in database.MAIN if name != "debt") + database.EXTRA
FIRST_VERSION = "first version"
MOVED = 0.01  # a total that changed by more than this was corrected
ADDS_UP = 0.02  # four quarters may miss the year by this much
QUARTERLY = ("10-Q",)
LATEST_REPORT = 300  # days after the quarter's end; a "first" report later than this isn't the quarter's own
WINDOW = 420  # days before a quarter's end that hold everything it is worked out from
FITS_EPS = 0.1  # a fourth quarter's earnings per share against its profit divided by shares
SMALL_EPS = 0.03  # dollars, which rounding alone can make


def parts(facts, end):
    """(total, what comes off it) for the three months ending on the day, or None. The second is None for a stated quarter."""
    ending = [f for f in facts if f.start is not None and abs(f.end - end) <= pit.TOLERANCE]
    for fact in ending:
        if 75 <= fact.end - fact.start <= 105:
            return fact, None
    for low, high, weeks in ((75, 105, False), (106, statements.LONGEST_QUARTER, True)):
        for total in ending:
            if weeks and low <= total.end - total.start <= high and (total.end - total.start + 1) % 7 == 0:
                return total, None
            for before in facts:
                apart = total.end - before.end
                if before.start is not None and low <= apart <= high and abs(before.start - total.start) <= pit.TOLERANCE and not (weeks and apart % 7):
                    return total, before
    return None


def _value(found):
    return np.nan if found is None else found[0].val - (found[1].val if found[1] else 0)


def quarterly_reports(facts):
    """{day a quarter ends: (day its own report was filed, the SEC's number of it)} from quarterly reports."""
    own = facts[facts["form"].str.startswith(QUARTERLY, na=False) & facts["tag"].isin(history.TAGS) & facts["start"].notna()]
    own = own[(own["end"] - own["start"]).dt.days.between(75, 290)]
    found = {}
    for (filed, number), end in own.groupby(["filed", "number"])["end"].max().items():
        day = end.toordinal()
        if 0 < filed.toordinal() - day <= LATEST_REPORT and not any(abs(day - other) <= pit.TOLERANCE for other in found):
            found[day] = (filed.toordinal(), number)
    return found


def quarter_ends(facts, reports, years):
    """Every quarter's last day, oldest first: those with a report, the ends of fiscal years, and those shown beside one a year later."""
    days = (facts["end"] - facts["start"]).dt.days
    seen = {end.toordinal() for end in facts.loc[facts["tag"].isin(history.TAGS) & days.between(75, 290), "end"].unique()}
    ends = sorted({*reports, *years})
    for end in reports:
        before = [day for day in seen if abs(end - day - pit.YEAR) <= pit.TOLERANCE]
        if before:
            day = min(before, key=lambda day: abs(end - day - pit.YEAR))
            if all(abs(day - other) > 70 for other in ends):
                ends.append(day)
    return sorted(ends)


def place(end, years):
    """(the fiscal year's last day, which quarter of it) for a quarter's end. The day is a guess for a year that isn't over."""
    after = next((year for year in years if year >= end - pit.TOLERANCE), None)
    if after is None:
        after = years[-1]
        while after < end - pit.TOLERANCE:
            after += pit.YEAR
    while after - end > 3.5 * pit.YEAR / 4:  # its own year has no report that can be read
        after -= pit.YEAR
    return after, 4 - round((after - end) / (pit.YEAR / 4))


def _slices(facts, ends):
    """The facts that each quarter can be worked out from."""
    day = np.array([end.toordinal() for end in facts["end"]], dtype="int64")
    return [facts[(day >= end - WINDOW) & (day <= end + pit.TOLERANCE)] for end in ends]


def _ready(facts, date):
    known = pit.known_on(facts, date)
    return statements.fix_fourth_quarters(known | pit.pooled(known, pit.CAPEX))


def _tags(name):
    return (*database.TAGS_OF[name], "pooled") if name == "capitalSpending" else database.TAGS_OF[name]


def _changed(now, then):
    return abs(now.val - then.val) > MOVED * max(abs(then.val), 1)


def _mixed(now, then):
    """True if one of two totals was corrected and the other wasn't."""
    if not (now and then and now[1] and then[1]):
        return False
    whole = _changed(now[0], then[0])
    return whole != _changed(now[1], then[1]) and not statements.same_basis(now[0], now[1], whole)


def _lines(known, name, end, value):
    """[names of the lines that add up to the value] for the quarter: one line, or a bank's two."""
    for tag in _tags(name):
        found = _value(parts(known.get(tag, []), end))
        if np.isfinite(found) and abs(abs(found) - abs(value)) <= database.EXACT * abs(value):
            return [tag]
    if name == "sales":
        both = [_value(parts(known.get(tag, []), end)) for tag in history.BANK_REVENUE]
        if np.isfinite(both).all() and abs(sum(both) - value) <= database.EXACT * abs(value):
            return list(history.BANK_REVENUE)
    return []


def _flow(name, value, known, then, end, beside=()):
    """(latest, first, state) of one figure of a quarter. then is what was known when its own report came out, or None. beside holds the quarters before."""
    if not np.isfinite(value):
        return np.nan, np.nan, database.NOT_FOUND
    lines = _lines(known, name, end, value)
    now = [parts(known.get(tag, []), end) for tag in lines]
    before = [parts(then.get(tag, []), end) for tag in lines] if then else [None] * len(lines)
    if name in database.WITHOUT_SIGN and any(found and found[1] and _value(found) * found[0].val < 0 for found in now):
        return np.nan, np.nan, database.STOPPED  # less for the year to date than three months before: something was moved
    sign = (lambda v: abs(v)) if name in database.WITHOUT_SIGN else (lambda v: v)
    first = sign(sum(_value(found) for found in before)) if lines and all(before) else np.nan
    if any(_mixed(a, b) for a, b in zip(now, before)):
        fits = statements.fitting(first, value, beside) if name == "sales" else first
        return fits, first, FIRST_VERSION if fits == first else database.WORKED_OUT if np.isfinite(fits) else database.STOPPED
    if name == "sales" and lines and not then and any(found and found[1] for found in now) and statements.stands_out(value, beside):
        return np.nan, np.nan, database.STOPPED  # BrightSpring Health 2023: the year was restated, and its first report isn't among the SEC's figures
    stated = bool(lines) and "pooled" not in lines and all(found and found[1] is None for found in now)
    return value, first, database.TAKEN if stated else database.WORKED_OUT


def _by_one_line(reads, known, whole, ends, years, year_sales):
    """Reads the quarters of a year from the same line as the year itself, where different lines don't make the year's total.

    Philip Morris states sales with and without excise taxes, and others name their spending differently in annual reports. A
    quarter from another line than the year's is left blank if no single line makes the total.
    """
    index = {end: at for at, end in enumerate(ends)}
    for year in years:
        own = [index[end] for end in ends if place(end, years) == (year, 4 - round((year - end) / (pit.YEAR / 4)))]
        total = statements._flows(whole, year, history.yearly) | {"sales": year_sales[year]}
        for name in FIGURES:
            value = total.get(name, np.nan)
            if name in BALANCES or not np.isfinite(value) or not own:
                continue
            found = [reads[at][name] for at in own]
            if len(own) == 4 and abs(sum(found) - value) <= ADDS_UP * abs(value):
                continue
            # "pooled" can take a total from one line and what comes off it from another, so it is only right if the year's total fits.
            tags = [tag for tag in database.TAGS_OF[name] if abs(abs(history.yearly(whole.get(tag, []), year)) - abs(value)) <= database.EXACT * abs(value)]
            lines = [_lines(known[at], name, ends[at], each) if np.isfinite(each) else tags for at, each in zip(own, found)]
            if not tags or all(set(line) & set(tags) for line in lines):
                continue  # the same line all year, so something was corrected in between
            for at, line in zip(own, lines):
                if not set(line) & set(tags):
                    other = next((v for tag in tags if np.isfinite(v := _value(parts(known[at].get(tag, []), ends[at])))), np.nan)
                    reads[at][name] = abs(other) if name in database.WITHOUT_SIGN else other
    for at, end in enumerate(ends):
        spent = reads[at]["capitalSpending"]
        if place(end, years)[0] not in years and np.isfinite(spent) and _lines(known[at], "capitalSpending", end, spent) == ["pooled"]:
            reads[at]["capitalSpending"] = np.nan  # no year yet to hold it against


def _balance(name, value, then, end):
    first = statements._first(then, _tags(name), end, statements._on_day) if then and np.isfinite(value) else np.nan
    return value, first, database.TAKEN if np.isfinite(value) else database.NOT_FOUND


def _fits_profit(row, eps, shares):
    """Whether a fourth quarter's earnings per share go with its profit."""
    profits = [row[name] / shares for name in ("netIncome", "commonIncome") if np.isfinite(row[name])]
    return any(abs(eps - each) <= max(FITS_EPS * abs(each), SMALL_EPS) for each in profits)


def quarterly_table(companyfacts):
    """One row for each quarter with every figure, first and latest, in dollars, and the state of each."""
    return from_facts(database.with_sources(companyfacts))


def from_facts(facts):
    """quarterly_table() from the lines that database.with_sources() gives, or that filed.parquet keeps."""
    facts = database.without_slips(facts)
    if facts.empty:
        return pd.DataFrame()
    facts = history.drop_mislabeled(facts)
    annual = database.annual_reports(facts)
    years = database.fiscal_years(facts, annual)
    if not years:
        return pd.DataFrame()
    reports = quarterly_reports(facts)
    reports = {day: found for day, found in reports.items() if all(abs(day - year) > pit.TOLERANCE for year in years)}
    ends = quarter_ends(facts, reports, years)
    reports |= annual
    splits, last = statements.find_splits(facts), facts["filed"].max() + pd.Timedelta(days=1)
    whole = _ready(facts, last)
    by_end = {}  # the lines of each quarter alone, so that a long history isn't read again for every figure
    near = _slices(facts, ends)
    sheets = _slices(facts[facts["tag"].isin(["Assets", database.BOTH_SIDES])], ends)
    known = [_ready(part, last) for part in near]
    index = {end: at for at, end in enumerate(ends)}

    def measure(rows, end):
        tag = by_end.get(id(rows))
        return _value(parts(known[index[end]].get(tag, []), end)) if tag else np.nan

    for tag, rows in whole.items():
        by_end[id(rows)] = tag
    sales = history.revenue_series(whole, ends, measure)
    year_sales = dict(zip(years, history.revenue_series(whole, years)))
    sales = statements.by_the_years_line(sales, whole, ends, years, list(year_sales.values()))
    year_shares = {year: statements._shares(whole, year, history.yearly, splits) for year in years}
    reads = [statements._flows(now, end, statements.quarter) | {"sales": total} for now, end, total in zip(known, ends, sales)]
    _by_one_line(reads, known, whole, ends, years, year_sales)
    rows = []
    for at, end in enumerate(ends):
        now, then, filed, number = known[at], None, None, None
        if end in reports:
            filed, number = reports[end]
            then = _ready(near[at], pd.Timestamp.fromordinal(filed + 1))
        read = reads[at] | statements._balances(now, end)
        read["statedShares"] = statements._shares(now, end, statements.quarter, splits)
        read["eps"] = statements._per_share(now, pit.EPS, end, statements.quarter, splits)
        read["shares"] = database._right_shares(read | {"shares": read["statedShares"]})
        read["allCosts"], read["bothSides"] = _value(parts(now.get(database.ALL_COSTS, []), end)), database._other_side(sheets[at], end)
        year, count = place(end, years)
        row = {
            "quarterEnd": pd.Timestamp.fromordinal(end), "yearEnd": pd.Timestamp.fromordinal(year), "quarter": count,
            "firstFiled": pd.Timestamp.fromordinal(filed) if filed else pd.NaT, "report": number, "bank": np.isfinite(read["netInterestIncome"]),
        }
        found = {}
        for name in FIGURES:
            if name in BALANCES:
                found[name] = _balance(name, read[name], then, end)
            elif name == "shares":
                first = statements._shares(then, end, statements.quarter, ()) if then else np.nan
                size = round(read["shares"] / read["statedShares"], 3) if np.isfinite(read["shares"]) else 1  # filed in thousands
                found[name] = read[name], first * size if np.isfinite(read[name]) else np.nan, database.TAKEN if np.isfinite(read[name]) else database.NOT_FOUND
            elif name == "eps":
                first = statements._per_share(then, pit.EPS, end, statements.quarter, ()) if then else np.nan
                stated = any((hit := parts(now.get(tag, []), end)) and hit[1] is None for tag in pit.EPS)
                if not stated:
                    read[name], agree = statements.fourth_eps(now, end, read, read[name], splits)
                    first = statements.fourth_eps(then, end, statements._flows(then, end, statements.quarter), first)[0] if then else np.nan
                    read[name], first = (read[name], first) if agree else (np.nan, np.nan)
                found[name] = read[name], first, database.NOT_FOUND if not np.isfinite(read[name]) else database.TAKEN if stated else database.WORKED_OUT
            else:
                found[name] = _flow(name, read[name], now, then, end, [each["sales"] for each in reads[max(at - 3, 0):at]])
        checked = read | {name: values[0] for name, values in found.items()}
        wrong = database.problems(checked | {"debt": np.nan})
        if np.isfinite(checked["capitalSpending"]):
            lines = set(_lines(now, "capitalSpending", end, checked["capitalSpending"]))
            if lines and not lines - statements.PARTIAL_SPENDING:
                wrong["capitalSpending"] = "only a part of the spending"
        if found["eps"][2] == database.WORKED_OUT and not _fits_profit(checked, checked["eps"], year_shares.get(year, np.nan)):
            wrong["eps"] = "doesn't fit the profit"
        if checked["sales"] > (1 + ADDS_UP) * year_sales.get(year, np.nan):
            wrong["sales"] = "more than the whole year"
        for name, (latest, first, state) in found.items():
            stop = name in wrong
            row |= {name: np.nan if stop else latest, f"{name}State": database.STOPPED if stop else state, f"{name}First": np.nan if stop else first}
        rows.append(row)
    table = pd.DataFrame(rows)
    table = _far_off(table)
    table["addsUp"] = _adds_up(table, year_sales)
    return table[table[["netIncome", "operatingCash", "sales"]].notna().any(axis=1) | (table["assets"].notna() & table["report"].notna())].reset_index(drop=True)


def _far_off(table):
    """Blank a figure that is hundreds of times off both quarters beside it."""
    for name in ("assets", "sales", "shares"):
        value, before, after = table[name], table[name].shift(), table[name].shift(-1)
        low, high = np.fmin(before, after), np.fmax(before, after)
        off = (before > 0) & (after > 0) & (value > 0) & ((value < low / database.SLIP) | (value > high * database.SLIP))
        table.loc[off, [name, f"{name}First"]] = np.nan
        table.loc[off, f"{name}State"] = database.STOPPED
    return table


def _adds_up(table, year_sales):
    """For each quarter: whether the four quarters' sales make the year's. None if one of them isn't known."""
    total = table.groupby("yearEnd")["sales"].agg(["sum", "count", "size"])
    year = table["yearEnd"].map(lambda day: year_sales.get(day.toordinal(), np.nan))
    known = table["yearEnd"].map(total["count"].eq(4) & total["size"].eq(4)) & year.notna()
    fits = (table["yearEnd"].map(total["sum"]) - year).abs() <= ADDS_UP * year.abs()
    return fits.astype("boolean").mask(~known)
