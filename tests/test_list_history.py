import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import countries
import list_history as lists
import scan_library
import tool_data


def _matches(**on):
    return pd.DataFrame({name: [ticker in tickers for ticker in "ABCD"] for name, tickers in on.items()}, index=list("ABCD"))


HISTORY = lists.add_day(lists.add_day(pd.DataFrame(columns=lists.COLUMNS), "2026-12-18", _matches(high="AB", low="")), "2026-12-24", _matches(high="BC", low="D"))


def test_who_joined_and_left():
    change = lists.change(HISTORY, "high", ["C", "B"], "ABCD", "2026-12-24")
    assert (f"{change.since:%Y-%m-%d}", change.joined, change.left) == ("2026-12-18", ["C"], ["A"])
    assert lists.change(HISTORY, "low", ["D"], "ABCD", "2026-12-24").joined == ["D"]  # an empty list is known too
    assert lists.change(HISTORY, "high", ["C", "B"], "BC", "2026-12-24").left == []  # stocks that aren't looked at haven't left


def test_only_a_list_from_about_a_week_ago_counts():
    assert lists.change(HISTORY, "high", ["B"], "ABCD", "2026-12-23") is None
    assert lists.change(HISTORY, "high", ["B"], "ABCD", "2026-12-31").since == pd.Timestamp("2026-12-24")
    assert lists.change(HISTORY, "new list", ["B"], "ABCD", "2026-12-31") is None


def test_a_day_is_saved_once_and_old_days_go():
    again = lists.add_day(HISTORY, "2026-12-24", _matches(high="A"))
    assert again[again["day"] == "2026-12-24"][["list", "tickers"]].values.tolist() == [["high", "A"]]
    for day in pd.date_range("2027-01-01", periods=lists.DAYS_KEPT):
        again = lists.add_day(again, day, _matches(high="A"))
    assert again["day"].nunique() == lists.DAYS_KEPT and again["day"].min() == "2027-01-01"


def test_the_saved_lists_are_the_ones_the_pages_show():
    for country in (countries.US, countries.INDIA):
        saved = tool_data.load("lists", country)
        assert set(saved["list"]) <= set(scan_library.SCANS) and saved["day"].nunique() <= lists.DAYS_KEPT
