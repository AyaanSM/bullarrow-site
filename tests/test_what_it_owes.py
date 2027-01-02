"""Total liabilities on the balance sheet: what the company states, where it can be right, and what stands between debts and equity."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import filed_history as history
import statement_sheets as sheets


def lines(*years):
    """The balance sheet of these years. Each has the amounts in millions."""
    rows = [dict.fromkeys(history.COLUMNS, np.nan) | {"how": "t" * len(history.FIGURES), "kind": "year", "report": "r", "end": pd.Timestamp(2024 + at, 12, 31), "sales": 1e6}
            | {name: value * 1e6 for name, value in year.items()} for at, year in enumerate(years)]
    ready = sheets.prepare(pd.DataFrame(rows))
    return {line.label: [round(value / 1e6, 3) for value in line.values] for group in sheets.balance(ready["year", False]) for line in group.lines}


PREFERRED = dict(assets=1000, equity=500, currentAssets=100, currentLiabilities=50, debt=250, liabilities=300)


def test_preferred_shares_are_not_debts():
    found = lines(PREFERRED, PREFERRED | {"liabilities": 500})
    assert found["Total Liabilities"] == [300, 500] and found["Preferred Shares and Others"] == [200, 0] and found["Long-Term Liabilities"] == [250, 450]


@pytest.mark.parametrize("stated", [np.nan, 40, 240, 600, 498])  # not stated, less than is due soon, less than the loans, more than there is room for, only rounding
def test_a_total_that_cannot_be_right_is_worked_out(stated):
    found = lines(PREFERRED | {"liabilities": stated})
    assert found["Total Liabilities"] == [500] and "Preferred Shares and Others" not in found
