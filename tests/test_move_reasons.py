"""What stands under a big move: a filing, its industry, its market, or that nothing is known."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import filings_engine
import move_reasons as reasons
import stock_changes
import watch_changes

DAYS = pd.DatetimeIndex(["2026-12-15", "2026-12-16", "2026-12-17"])
PEERS = [f"CHIP{number}" for number in range(6)]
STOCKS = pd.DataFrame({"ticker": ["NVDA", *PEERS], "industry": "Semiconductors", "marketCap": 5e10})


def told(*rows):
    return pd.DataFrame(rows, columns=["ticker", "filed", "topic", "alsoAbout"])


LOOKED = told(["KO", "2026-12-17", "Other News", None])  # another company's filing shows that the list has the day


def find(peers=0.08, own=0.12, filed=told(), index=0.0, covered=("NVDA",), read={}):
    prices = pd.DataFrame({"NVDA": [100, 100, 100 * (1 + own)], **{peer: [50, 50, 50 * (1 + peers)] for peer in PEERS}}, index=DAYS, dtype=float)
    return reasons.of_moves(prices, STOCKS, filed, set(covered), pd.Series([10, 10, 10 * (1 + index)], index=DAYS), "S&P 500", read).get(("NVDA", "2026-12-17"))


class Reasons(unittest.TestCase):
    def test_an_industry_that_moved_the_same_way(self):
        self.assertEqual(find(), "Its industry, Semiconductors, rose 8% that day")

    def test_an_industry_that_went_the_other_way_is_no_reason(self):
        self.assertEqual(find(own=-0.12, filed=LOOKED), reasons.NOTHING)

    def test_results_from_the_evening_before_come_first(self):
        self.assertEqual(find(filed=told(["NVDA", "2026-12-16", "Quarterly Results", None])), "It had just reported its results")

    def test_a_filing_of_the_day(self):
        self.assertEqual(find(peers=0, filed=told(["NVDA", "2026-12-17", "Shareholder Vote", "Change of Auditor"])), "It told the SEC that day: Change of Auditor")
        self.assertEqual(find(peers=0, filed=told(["NVDA", "2026-12-17", "Other News", None])), "It sent news to the SEC that day")

    def test_a_filing_of_the_evening_before(self):
        self.assertEqual(find(peers=0, filed=told(["NVDA", "2026-12-16", "Change of Auditor", None], ["KO", "2026-12-17", "Other News", None])), "It told the SEC the day before: Change of Auditor")
        self.assertEqual(find(peers=0, filed=told(["NVDA", "2026-12-16", "Other News", None])), "It sent news to the SEC the day before")
        self.assertEqual(find(filed=told(["NVDA", "2026-12-16", "Change of Auditor", None])), "Its industry, Semiconductors, rose 8% that day")

    def test_the_whole_market(self):
        self.assertEqual(find(peers=0, own=-0.12, index=-0.05), "The S&P 500 fell 5% that day")

    def test_says_nothing_about_a_day_whose_filings_are_not_in_the_list_yet(self):
        self.assertIsNone(find(peers=0, filed=told(["KO", "2026-12-16", "Other News", None])))
        self.assertEqual(find(filed=told(["KO", "2026-12-16", "Other News", None])), "Its industry, Semiconductors, rose 8% that day")

    def test_says_that_nothing_is_known(self):
        self.assertEqual(find(peers=0, filed=LOOKED), reasons.NOTHING)
        self.assertEqual(find(peers=0, covered=("KO",)), reasons.UNKNOWN)  # we don't follow its filings, so their silence says nothing

    def test_a_country_without_filings_has_only_reasons_that_are_known(self):
        self.assertIsNone(find(peers=0, covered=()))
        self.assertIn("Semiconductors", find(covered=()))

    def test_what_was_read_in_a_filing_comes_first(self):
        self.assertEqual(find(read={("NVDA", "2026-12-17"): "Merger talks ended that day"}), "Merger talks ended that day")

    def test_a_company_from_abroad_has_one_notice_a_day(self):
        record = {"filings": {"recent": {"filingDate": ["2026-12-17", "2026-12-17", "2026-12-16", "2026-12-15"], "form": ["6-K", "6-K", "6-K", "20-F"], "items": [""] * 4, "accessionNumber": ["1-1", "1-2", "1-3", "1-4"], "primaryDocument": ["a.htm"] * 4}}}
        found = filings_engine.tidy_filings("ASML", 937966, record, "2026-12-18")
        self.assertEqual([(row["filed"], row["topic"]) for row in found], [("2026-12-17", "Other News"), ("2026-12-16", "Other News"), ("2026-12-15", "Annual Report")])

    def test_a_small_move_has_none(self):
        self.assertIsNone(find(own=0.05))

    def test_knows_the_line_of_a_move(self):
        self.assertTrue(stock_changes.is_move("Rose 12% in a day, to its highest close in a year"))
        self.assertFalse(stock_changes.is_move("Rose above its forecast"))


class LateReports(unittest.TestCase):
    LINES = pd.DataFrame({"day": pd.to_datetime(["2026-12-04"]), "ticker": ["NVDA"], "text": ["Quarterly Report Is Late"], "url": ["x"]})

    def test_a_late_report_that_came(self):
        line = watch_changes.came_late(self.LINES, {"NVDA": "2026-12-09"}).iloc[0]
        self.assertEqual((line["text"], f"{line['day']:%d}", line["url"]), ("Quarterly report came late", "09", "x"))

    def test_one_that_is_still_missing(self):
        self.assertEqual(watch_changes.came_late(self.LINES, {"NVDA": "2026-09-09"}).iloc[0]["text"], "Quarterly Report Is Late")


if __name__ == "__main__":
    unittest.main()
