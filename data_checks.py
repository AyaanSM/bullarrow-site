"""Checks that run on new figures before they are saved, so that a mistake in a source never reaches the site.

Pure logic: no Streamlit, no network, no file access. correct_figures.py and fetch_statements.py run them.

Each check returns a list of problems in plain words. Any problem means that the new file isn't saved and the old one stays:
figures that are a week old and right are better than new ones that are wrong. The limits are well above what a normal week
shows (measured on December 27, 2026), so a problem means that a source changed or broke.
"""

import numpy as np
import pandas as pd

MOST_LOST = 0.12  # of the main companies may lose one figure from one week to the next
LEAST_KEPT = 0.9  # of the companies have to be there again
MOST_DOUBLED = 0.02  # of the companies may double or halve in value in a week
TYPICAL_MOVE = 0.25  # the middle company's change in value
SAME = 0.02
# How many of the main companies may differ from their own reports by more than the second number.
SALES_APART, EARNINGS_APART = (0.12, 0.1), (0.2, 0.25)
QUARTERS_APART = 0.03  # of the companies whose four quarters don't add up to the twelve months
WATCHED = ["price", "marketCap", "trailingPE", "forwardPE", "priceToBook", "debtToEquity", "returnOnEquity", "operatingMargins", "profitMargins",
           "revenueGrowth", "freeCashflow", "beta", "dividendYield", "totalRevenue", "totalDebt"]


def _apart(first, second, limit):
    """(how many of both exist, how many of those differ by more than the limit)"""
    both = first.notna() & second.notna() & second.ne(0)
    return int(both.sum()), int(((first / second - 1).abs() > limit)[both].sum())


def against_last_time(new, old, core):
    """What changed too much since the saved file. Both are indexed by ticker."""
    if old is None or not len(old):
        return []
    problems, kept = [], old.index.intersection(new.index)
    if len(kept) < LEAST_KEPT * len(old):
        problems.append(f"only {len(kept)} of {len(old)} companies are there again")
    kept = kept.intersection(core)
    for name in WATCHED:
        had = old.loc[kept, name].notna()
        lost = int((had & new.loc[kept, name].isna()).sum())
        if lost > max(MOST_LOST * had.sum(), 5):
            problems.append(f"{name}: {lost} of {int(had.sum())} companies lost it")
    change = (new.loc[kept, "marketCap"] / old.loc[kept, "marketCap"]).dropna()
    if len(change):
        doubled = int((~change.between(0.5, 2)).sum())
        if doubled > max(MOST_DOUBLED * len(change), 5):
            problems.append(f"{doubled} of {len(change)} companies doubled or halved in value")
        if abs(change.median() - 1) > TYPICAL_MOVE:
            problems.append(f"the middle company's value changed by {change.median() - 1:+.0%}")
    return problems


def adds_up(stocks):
    """Figures on one page that don't fit each other. The visitor could check these with a calculator."""
    problems = []
    for name, top, bottom in (("trailingPE", "price", "trailingEps"), ("forwardPE", "price", "forwardEps"), ("priceToSales", "marketCap", "totalRevenue"),
                              ("evToEbitda", "enterpriseValue", "ebitda")):
        sure = stocks[bottom] > 0.05 if bottom.endswith("Eps") else stocks[bottom] > 0
        both, off = _apart(stocks[name].where(sure), stocks[top] / stocks[bottom].where(sure), SAME)
        if off > 0.01 * max(both, 1):
            problems.append(f"{name}: {off} of {both} aren't {top} divided by {bottom}")
    return problems


def against_reports(quoted, reports, core):
    """(problems, {figure: [compared, differing]}): Yahoo's figures against the companies' own reports.

    When many differ at once, the reports were read wrongly or Yahoo changed what a field means.
    """
    both = quoted.index.intersection(reports.index).intersection(core)
    quoted, reports = quoted.loc[both], reports.loc[both]
    sales = quoted["sector"].ne("Financials")
    counts = {
        "Sales": _apart(quoted["totalRevenue"].where(sales), reports["revenue"], SALES_APART[1]),
        "Earnings per share": _apart(quoted["trailingEps"], reports["eps"], EARNINGS_APART[1]),
    }
    problems = [
        f"{name}: {off} of {compared} are far from the companies' reports"
        for (name, (compared, off)), (most, _) in zip(counts.items(), (SALES_APART, EARNINGS_APART)) if off > most * max(compared, 25)
    ]
    return problems, {name: list(pair) for name, pair in counts.items()}


def statement_problems(periods, old=None):
    """Whether the tables made from the filings fit together, and hold about as much as the saved ones."""
    problems = []
    newest = periods[periods["kind"].isin(["year", "ttm"])].sort_values("periodEnd", kind="stable").drop_duplicates("ticker", keep="last").set_index("ticker")
    four = periods[periods["kind"].eq("quarter")].sort_values(["ticker", "periodEnd"], kind="stable").groupby("ticker").tail(4).groupby("ticker")
    whole, sums = four["revenue"].count().eq(4), four["revenue"].sum()
    compared, off = _apart(newest["revenue"], sums[whole].reindex(newest.index), 0.05)
    if off > QUARTERS_APART * max(compared, 100):
        problems.append(f"sales of four quarters: {off} of {compared} don't add up to the twelve months")
    lone = newest["revenue"].notna() & (newest["netIncome"] > newest["revenue"] * 20) & (newest["revenue"] > 50)
    if lone.sum() > 0.01 * len(newest):
        problems.append(f"{int(lone.sum())} companies earn twenty times their sales")
    if old is not None and len(old):
        for name in ("revenue", "netIncome", "operatingCash", "capitalSpending", "assets", "equity", "debt", "eps"):
            before, now = old[name].notna().sum() / old["ticker"].nunique(), periods[name].notna().sum() / max(periods["ticker"].nunique(), 1)
            if now < 0.9 * before:
                problems.append(f"{name}: {now:.1f} figures a company instead of {before:.1f}")
    return problems


def report(day, compared, done, problems, stocks):
    """What the Methodology page says about the last check, as plain values for a JSON file."""
    blank = stocks[[name for name in WATCHED if name in stocks]].isna().sum()
    return {
        "day": f"{pd.Timestamp(day):%Y-%m-%d}", "companies": len(stocks), "compared": compared, "corrected": {name: int(count) for name, count in done.items()},
        "blank": {name: int(count) for name, count in blank.items() if count}, "problems": list(problems),
    }


def numbers(stocks):
    """stock_data.csv indexed by ticker with the watched columns as numbers."""
    table = stocks.set_index("ticker")
    columns = [name for name in {*WATCHED, "trailingEps", "forwardEps", "priceToSales", "evToEbitda", "enterpriseValue", "ebitda"} if name in table]
    table[columns] = table[columns].astype(float).replace([np.inf, -np.inf], np.nan)
    return table
