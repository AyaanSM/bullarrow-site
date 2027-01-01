"""BullArrow's own estimates of sales and profit, set next to the analysts' averages.

They are worked out from a company's own SEC reports, with a method tested on 2020 to 2026: forecasts made only with what was
filed by then, and companies that no longer exist counted too. The estimates come ready-made in data/own_estimates.csv. This
file decides which of them can be shown, and holds what the test found. company_panels.py draws them.

Limits, also said on the page: no company guidance, no news and no share price go into them, and analysts were closer more
often. Banks and insurers are left out, because the method was only shown to work for other companies.
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

import stock_facts as facts
from statements import YEAR

OLDEST = 140  # days since the report. A newer one is due by then
SAME_YEAR = 20  # days between two dates that mean the same fiscal year's end
AGREE = 0.02  # how far the sales we started from may be from the statements on the page
SAME_SALES = 0.05  # how far analysts' last full year may be from ours before the two mean different things by sales
TOO_FAR = 0.25  # between analysts' sales for this year and ours. Mostly a business was bought or sold, which the reports don't show yet
SMALL = 0.02  # of sales. The test measured misses in % of profit only for profits above this
NEXT_REPORT = 45  # days after the end of a quarter by which most companies have published it

# From the test on 2020 to 2026, by years ahead and quarters of the year already reported: the middle miss on sales, the
# middle miss on profit, and how often the range held the result for each.
TEST = {
    (1, 0): (0.075, 0.31, 0.74, 0.81), (1, 1): (0.052, 0.24, 0.75, 0.81), (1, 2): (0.031, 0.16, 0.80, 0.81), (1, 3): (0.015, 0.09, 0.81, 0.82),
    (2, 0): (0.136, 0.43, 0.79, 0.82), (2, 1): (0.121, 0.42, 0.79, 0.82), (2, 2): (0.108, 0.40, 0.80, 0.83), (2, 3): (0.088, 0.35, 0.80, 0.83),
}
TESTED_COMPANIES = 3336
# Next quarter's profit per share against the analysts' average, on 2,552 results of 2025 and 2026
AGAINST = {"results": 2552, "ours": 0.20, "analysts": 0.12, "analystsCloser": 60, "oursCloser": 34, "even": 6}


class Figure(NamedTuple):
    low: float
    middle: float
    high: float
    analysts: float  # their average, or NaN
    miss: float  # how far off we usually are, or NaN where the test can't say
    held: float  # how often the range held the result


class Ahead(NamedTuple):
    name: str  # such as FY 2027
    sales: Figure | None
    profit: Figure | None


class Own(NamedTuple):
    years: list
    per_share: bool  # profit is per share, as analysts give it. Otherwise it is the whole company's
    filed: pd.Timestamp  # the report they were made from
    known: int  # quarters of the year in that report
    behind: bool  # the company has probably published a quarter since, which analysts know and we don't


def _share_count(periods):
    """Diluted shares of the newest quarter or year, if profit divided by them gives the reported profit per share."""
    if not {"shares", "eps", "netIncome", "periodEnd"} <= set(periods):
        return np.nan
    known = periods[periods["kind"].isin(["quarter", YEAR])].dropna(subset=["shares", "eps", "netIncome"]).sort_values("periodEnd")
    if not len(known):
        return np.nan
    last = known.iloc[-1]
    if last["shares"] <= 0 or pd.Timestamp(last["periodEnd"]) < pd.to_datetime(periods["periodEnd"]).max() - pd.Timedelta(days=SAME_YEAR):
        return np.nan
    return last["shares"] * 1e6 if abs(last["netIncome"] / last["shares"] - last["eps"]) <= max(0.01, 0.03 * abs(last["eps"])) else np.nan


def _figure(own, name, years, size, analysts, tested):
    low, middle, high = (facts.number(own, f"{name}{years}{part}") / size for part in ("Low", "Middle", "High"))
    return None if pd.isna(middle) or pd.isna(low) or pd.isna(high) else Figure(low, middle, high, analysts, *tested)


def shown(own, periods, expected, today):
    """What can be shown of a company's own estimates, or None. own is its row in own_estimates.csv."""
    if own is None or not len(periods):
        return None
    ended, filed = pd.Timestamp(own["lastFullYearEnd"]), pd.Timestamp(own["reportFiled"])
    full = periods[periods["kind"].eq(YEAR)].sort_values("periodEnd")
    if not len(full) or not 0 <= (today - filed).days <= OLDEST:
        return None
    last = full.iloc[-1]
    # The year we started from has to be the newest on the page, with the same sales.
    if abs((pd.Timestamp(last["periodEnd"]) - ended).days) > SAME_YEAR or not abs(last["revenue"] * 1e6 / own["lastSales"] - 1) <= AGREE:
        return None
    same_profit = abs(last["netIncome"] * 1e6 - own["lastProfit"]) <= AGREE * max(abs(own["lastProfit"]), SMALL * own["lastSales"])
    ends = [ended + pd.DateOffset(years=years) for years in (1, 2)]
    theirs = expected if expected is not None and pd.notna(expected.get("thisEnd")) else None
    if theirs is not None and abs((pd.Timestamp(theirs["thisEnd"]) - ends[0]).days) > SAME_YEAR:
        return None  # analysts are a year further on, so the result is out and ours is too old
    their_last = facts.number(theirs, "lastSales")
    same_sales = abs(their_last / own["lastSales"] - 1) <= SAME_SALES
    if same_sales and abs(facts.number(theirs, "thisSales") / facts.number(own, "sales1Middle") - 1) > TOO_FAR:
        return None
    shares = _share_count(periods)
    known, out = int(own["quartersKnown"]), []
    for years, period, end in zip((1, 2), ("this", "next"), ends):
        sales_miss, profit_miss, sales_held, profit_held = TEST[years, known]
        sales = _figure(own, "sales", years, 1, facts.number(theirs, f"{period}Sales") if same_sales else np.nan, (sales_miss, sales_held))
        profit = None
        if same_profit:
            enough = facts.number(own, f"profit{years}Middle") >= SMALL * own["lastSales"]
            profit = _figure(own, "profit", years, shares if shares > 0 else 1, facts.number(theirs, f"{period}Eps") if shares > 0 else np.nan, (profit_miss if enough else np.nan, profit_held))
        if sales or profit:
            out.append(Ahead(facts.fiscal_year(end), sales, profit))
    if not out:
        return None
    if theirs is not None and pd.notna(theirs.get("soonEnd")):  # the quarter that analysts wait for tells what is out
        waiting = round((ends[0] - pd.Timestamp(theirs["soonEnd"])).days / 91.3)
        behind = waiting < 3 - known
    else:
        behind = (today - (ended + pd.DateOffset(months=3 * (known + 1)))).days > NEXT_REPORT
    return Own(out, shares > 0, filed, known, behind)
