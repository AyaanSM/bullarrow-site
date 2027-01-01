"""What a visitor's holdings gained since each day of the past month."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import since_view

DAYS = pd.DatetimeIndex(["2026-12-01", "2026-12-02", "2026-12-03"])
CLOSES = {"KO": pd.Series([50.0, 52.0, 54.0], index=DAYS)}


def lot(shares=10, cost=40.0, date="2024-01-02", ticker="KO"):
    return {"ticker": ticker, "shares": shares, "cost": cost, "date": date}


class Gains(unittest.TestCase):
    def test_counts_from_the_close_of_each_day(self):
        self.assertEqual(list(since_view.gains([lot()], CLOSES, {"KO": 55.0}, DAYS)["KO"]), [50, 30, 10])

    def test_a_later_purchase_counts_from_its_cost(self):
        self.assertEqual(list(since_view.gains([lot(cost=53.0, date="2026-12-03")], CLOSES, {"KO": 55.0}, DAYS)["KO"]), [20, 20, 10])

    def test_a_later_purchase_without_a_cost_counts_from_the_close_of_its_day(self):
        self.assertEqual(list(since_view.gains([lot(cost=None, date="2026-12-03")], CLOSES, {"KO": 55.0}, DAYS)["KO"]), [10, 10, 10])

    def test_adds_up_purchases_and_leaves_out_what_has_no_price(self):
        found = since_view.gains([lot(), lot(5), lot(ticker="XYZ")], CLOSES, {"KO": 55.0}, DAYS)
        self.assertEqual({ticker: list(values) for ticker, values in found.items()}, {"KO": [75, 45, 15]})


if __name__ == "__main__":
    unittest.main()
