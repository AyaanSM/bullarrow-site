"""What happened to companies in the same spot as this one, counted over every US-listed company. No Streamlit, network or files.

like_group() and cash_group() put a company in its group, both when fetch_answer_odds.py counts the past and when a stock's page
looks for the group of today. The rules and their limits are in docs/answer-odds.md.

It says how such companies did, not what one of them will do.
"""

import numpy as np
import pandas as pd

LIKE_YEARS = (2012, 2020)  # fiscal years that a case can start in
AFTER = 5  # years between a case and its outcome
BACK = 3  # years over which the growth of sales is measured
CASH_YEARS = (2016, 2024)
SMALLEST_FLOAT = 25e6  # dollars of shares in public hands. It also leaves out subsidiaries, which have none
FEWEST = 50  # companies. A smaller group isn't shown
IN_100 = 100  # companies. Below it the plain count is shown and no rate

SIZES = {"small": (20e6, 100e6, "$20 million to $100 million"), "middle": (100e6, 1e9, "$100 million to $1 billion"), "large": (1e9, np.inf, "$1 billion or more")}
SPEEDS = {  # sales per year over three years, and the words after "companies whose sales"
    "falling": (-np.inf, -0.08, "shrank 8% a year or more"), "shrinking": (-0.08, -0.01, "shrank 1% to 8% a year"),
    "steady": (-0.01, 0.08, "held steady or grew up to 8% a year"), "growing": (0.08, 0.25, "grew 8% to 25% a year"), "fast": (0.25, np.inf, "grew 25% a year or more"),
}
FATES = ("better", "worse", "bought", "bankrupt", "unclear")  # better is higher sales for a company with a profit, and a profit for one with a loss

CASH_SIZES = {"small": (0, 100e6, "less than $100 million"), "middle": (100e6, 500e6, "$100 million to $500 million"), "large": (500e6, np.inf, "$500 million or more")}
RUNWAYS = {"under12": (0, 12, "Less than 12 months"), "under24": (12, 24, "12 to 24 months"), "over24": (24, np.inf, "More than 24 months")}  # months until the cash is used up
NO_BURN = "none"  # the business and its spending bring in cash
MORE_SHARES = 0.10


def _within(value, groups):
    return next((key for key, (low, high, _) in groups.items() if low <= value < high), None)


def yearly_growth(now, before, years=BACK):
    return (now / before) ** (1 / years) - 1 if now > 0 and before > 0 else np.nan


def like_group(sales, growth, profit):
    """"large-shrinking-profit", or None for a company that is too small or whose figures are missing."""
    size, speed = _within(sales, SIZES), _within(growth, SPEEDS)
    return f"{size}-{speed}-{'profit' if profit > 0 else 'loss'}" if size and speed and pd.notna(profit) else None


def months_left(cash, operating, spending):
    """Months until the cash is used up at the pace of the past year. Infinite if none is used up."""
    left = operating - spending
    return cash / -left * 12 if left < 0 else np.inf


def cash_group(cash, operating, spending, profit):
    """"large-under24", or None if the figures are missing, if it made a profit all the same, or if only the spending on equipment uses up the cash: a business
    that earns cash and builds a plant isn't in the same spot."""
    size, left = _within(cash, CASH_SIZES), operating - spending
    if size is None or pd.isna(left):
        return None
    if left >= 0:
        return f"{size}-{NO_BURN}"
    return f"{size}-{_within(months_left(cash, operating, spending), RUNWAYS)}" if operating < 0 and profit <= 0 else None


def like_rates(cases):
    """{group: companies and how many had each fate}. cases has cik, year, group and fate. A company counts once in a group, with its first case."""
    first = cases.sort_values("year").drop_duplicates(["cik", "group"])
    counted = first.groupby(["group", "fate"]).size().unstack(fill_value=0).reindex(columns=FATES, fill_value=0)
    return {group: {"companies": int(row.sum()), **{fate: int(row[fate]) for fate in FATES}} for group, row in counted.iterrows()}


def cash_rates(cases):
    """{group: cases, companies and the share of cases with at least 10% more shares a year later}. cases has cik, group and grew."""
    return {group: {"cases": len(rows), "companies": int(rows["cik"].nunique()), "more": round(float((rows["grew"] >= MORE_SHARES).mean()), 4)} for group, rows in cases.groupby("group")}


def in_100(counts):
    """Whole numbers that add up to 100, each as close to its share as that allows."""
    exact = np.array(counts, dtype=float) / sum(counts) * 100
    whole = np.floor(exact).astype(int)
    for at in np.argsort(whole - exact, kind="stable")[:100 - whole.sum()]:
        whole[at] += 1
    return whole.tolist()
