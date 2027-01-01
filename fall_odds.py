"""How often stocks that moved about as much as this one fell 30% or more within the next 12 months. No Streamlit, network or files.

At each quarter's end the members of the S&P 500 of that day are sorted by how much their prices swung over the past year and split into
five groups of the same size. Then it is counted how many closed 30% or more below that day's price at any time in the next 12 months.
Prices leave out dividends. docs/fall-odds.md has the results, what was checked and the limits.

It says how such stocks did, not what one of them will do, and nothing about returns: typical returns were about the same in every group.
"""

from typing import NamedTuple

import pandas as pd

import backtest_engine as backtest

GROUPS = ("Calmest Fifth", "Calm", "Middle", "Lively", "Wildest Fifth")
FALL = -0.30
FEWEST_DAYS = 200  # of prices in the year before


def swings(prices):
    """How much each stock's price swung over the last year of these prices, as a decimal. Blank with less than 200 days of prices."""
    year = prices.iloc[-backtest.TRADING_DAYS - 1:]
    return year.pct_change(fill_method=None).std().where(year.notna().sum() >= FEWEST_DAYS) * backtest.TRADING_DAYS ** 0.5


def group(swing):
    """The group of each stock among these, from 0 for the calmest fifth to 4 for the wildest."""
    known = swing.dropna()
    return pd.qcut(known, len(GROUPS), labels=False) if len(known) >= 10 * len(GROUPS) else pd.Series(dtype=float)


def count(snapshots, prices, total):
    """One row for each year and group: cases, how many fell, and the typical return of the 12 months with dividends.

    snapshots has date and ticker, the members on that day. prices are closes without dividends and total those with them.
    A quarter counts once the 12 months after it are over.
    """
    rows = []
    for day, members in snapshots.groupby("date"):
        day = pd.Timestamp(day)
        end = day + pd.DateOffset(years=1)
        if day.month % 3 or end > prices.index[-1]:
            continue
        own = [ticker for ticker in members["ticker"] if ticker in prices]
        year = prices.loc[day:end, own]
        lowest = year.min() / year.iloc[0] - 1
        change = total.loc[day:end, own].ffill().pipe(lambda paid: paid.iloc[-1] / paid.iloc[0] - 1)
        rows.append(pd.DataFrame({"year": day.year, "group": group(swings(prices.loc[:day, own])), "fell": lowest <= FALL, "change": change}).dropna(subset="group"))
    every = pd.concat(rows)
    counted = every.groupby(["year", "group"]).agg(cases=("fell", "size"), fell=("fell", "sum")).reset_index()
    return counted.astype(int).merge(every.groupby("group")["change"].median().round(4).rename("typicalReturn").reset_index())


def rates(counted):
    """The share that fell in each group over all years, calmest first."""
    whole = counted.groupby("group")[["cases", "fell"]].sum()
    return (whole["fell"] / whole["cases"]).tolist()


def years_in_order(counted):
    """(years in which the wildest fifth fell more often than the calmest, years in all)"""
    share = counted.assign(share=counted["fell"] / counted["cases"]).pivot(index="year", columns="group", values="share")
    return int((share[len(GROUPS) - 1] > share[0]).sum()), len(share)


class Warned(NamedTuple):
    cases: int
    companies: int  # that these cases come from
    fell: float  # share that fell 30% or more within 12 months
    halved: float  # share that lost half


# By how many of the six warnings of forensic_checks.py a company had on the day. Counted once, on December 27, 2026, from the reports
# filed by each quarter's end, 2012 to 2025. It needs every company's full reports, so no job repeats it. docs/fall-odds.md says how.
WARNED = {"None": Warned(20342, 0, .1572, .03495), "One": Warned(2805, 0, .1986, .0620), "2 or more": Warned(444, 168, .2387, .0833)}
