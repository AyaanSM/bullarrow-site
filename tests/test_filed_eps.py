"""Earnings per share in the company history: last quarters, and what a later report changed. And the debt of the newest quarter."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_database as database
import filed_history as history
import point_in_time as pit
import statements

YEAR_END = pd.Timestamp("2024-12-31").toordinal()


def line(start, end, value):
    return pit.Fact(*(pd.Timestamp(day).toordinal() for day in (start, end, "2025-02-01")), value)


def known(year, nine):
    return {"WeightedAverageNumberOfDilutedSharesOutstanding": [line("2024-01-01", "2024-09-30", nine), line("2024-01-01", "2024-12-31", year)]}


def test_a_last_quarter_is_its_profit_over_its_own_shares():
    # Intel, late 2024: 4,280 million shares over the year and 4,264 million over nine months, so 4,328 million in the quarter
    value, agree = statements.fourth_eps(known(4280e6, 4264e6), YEAR_END, {"netIncome": -126e6, "commonIncome": np.nan}, -0.01)
    assert agree and round(value, 2) == -0.03


def test_two_ways_that_disagree_are_told():
    value, agree = statements.fourth_eps(known(100e6, 100e6), YEAR_END, {"netIncome": 50e6, "commonIncome": np.nan}, 1.5)
    assert not agree and value == 1.5


def periods(*rows):
    table = pd.DataFrame(rows, columns=["eps", "epsFirst", "splitDone", "netIncome", "netIncomeFirst"])
    return table.assign(cik=1, epsState=database.TAKEN)


def test_a_later_correction_of_earnings_per_share_is_kept():
    assert history.first_eps(periods([-6.00, -6.16, 1.0, -6337e6, -6520e6])).tolist() == [-6.16]  # General Electric, 2021


def test_a_split_alone_corrects_nothing():
    # one for eight: -0.26 as first told is -2.08 today, and what is left is rounding
    found = history.first_eps(periods([-2.12, -0.26, 0.125, -1987e6, -1980e6], [7.0, 0.7, 0.1, 700e6, np.nan], [-8.24, -0.72, 0.125, -8484e6, -5786e6]))
    assert found.isna().tolist() == [True, True, False] and found[2] == -5.76


def test_a_stock_dividend_is_not_a_correction():
    assert history.first_eps(periods([1.14, 1.20, 1.0, 5.4e6, np.nan], [1.14, 1.20, 1.05, 5.4e6, 5.0e6])).isna().all()


def saved(debt):
    row = dict.fromkeys(history.COLUMNS, np.nan) | {"how": "t" * len(history.FIGURES)}
    return pd.DataFrame([row | {"kind": "year", "end": pd.Timestamp("2025-12-27"), "debt": debt, "assets": 211e9}, row | {"kind": "quarter", "end": pd.Timestamp("2026-09-26"), "assets": 228574e6}])


PERIODS = pd.DataFrame({"kind": ["year", "quarter"], "periodEnd": ["2025-12-27", "2026-09-26"], "debt": [46585.0, 50134.0], "assets": [211429.0, 228574.0]})


def test_the_newest_quarter_has_its_debt():
    assert history.with_newest_debt(saved(46585e6), PERIODS)["debt"].tolist() == [46585e6, 50134e6]


def test_debt_that_counts_other_loans_is_not_put_beside_the_years():
    assert np.isnan(history.with_newest_debt(saved(90000e6), PERIODS)["debt"].iloc[1])
    assert np.isnan(history.with_newest_debt(saved(46585e6), PERIODS.iloc[:0])["debt"].iloc[1])
