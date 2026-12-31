"""Checks for prices that miss a split, on small made-up tables in Yahoo's own shape."""

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import fetch_bars
import fetch_data
import filed_figures
import share_mergers as mergers


@pytest.fixture(autouse=True)
def nothing_confirmed(monkeypatch):
    listed(monkeypatch)


def listed(monkeypatch, *rows):
    table = pd.DataFrame(rows, columns=["ticker", "date", "ratio"])
    monkeypatch.setattr(mergers, "confirmed", lambda: table.assign(date=pd.to_datetime(table["date"])))


def raw(closes, splits=None, volumes=None, paid=None, name="A", opens=None):
    """closes by day. Every bar opens at its close unless opens says otherwise."""
    closes = pd.Series(closes, dtype=float)
    closes.index = pd.DatetimeIndex(closes.index, name="Date")
    by_day = lambda values: pd.Series(values or {}, dtype=float).rename(pd.Timestamp).reindex(closes.index).fillna(0)
    volume = pd.Series(volumes if volumes is not None else 1000.0, index=closes.index)
    fields = {"Adj Close": closes, "Close": closes, "High": closes, "Low": closes, "Open": closes if opens is None else pd.Series(opens, index=closes.index),
              "Volume": volume, "Dividends": by_day(paid), "Stock Splits": by_day(splits)}
    return pd.concat({(field, name): values for field, values in fields.items()}, axis=1).rename_axis(columns=["Price", "Ticker"])


def closes_of(table):
    return table["Close"].iloc[:, 0].dropna().round(4).tolist()


def test_prices_that_know_a_merger_only_since_new_year():
    """New Fortress Energy, one share for fifty on September 14, 2026."""
    days = ["2025-12-30", "2025-12-31", "2026-01-02", "2026-01-05", "2026-09-11", "2026-09-14"]
    table, steps = mergers.mend(raw(dict(zip(days, [1.10, 1.14, 55.5, 54.5, 10, 9])), {"2026-09-14": .02}, [7e6, 6e6, 1e5, 2e5, 1e5, 1e5]))
    assert closes_of(table) == [55, 57, 55.5, 54.5, 10, 9]
    assert table["Volume"]["A"].iloc[:3].tolist() == pytest.approx([140000, 120000, 100000])
    assert steps.values.tolist() == [["A", pd.Timestamp("2026-01-02"), .02]]


def test_right_prices_stay_as_they_are():
    days = ["2025-12-31", "2026-01-02", "2026-06-12", "2026-06-15", "2026-06-16"]
    before = raw(dict(zip(days, [50, 51, 60, 61, 20])), {"2026-06-15": .1})
    table, steps = mergers.mend(before)
    assert closes_of(table) == [50, 51, 60, 61, 20] and steps.empty


def test_a_real_leap_after_a_merger_stays():
    """It tripled on five times the trades, two days after one share was made of three."""
    days = pd.bdate_range("2026-06-01", periods=5)
    table, steps = mergers.mend(raw(dict(zip(days, [10, 10, 10, 10, 31])), {days[2]: 1 / 3}, [1e5, 1e5, 1e5, 1e5, 5e5]))
    assert closes_of(table) == [10, 10, 10, 10, 31] and steps.empty


def test_more_shares_for_one_and_no_price_on_the_day():
    """Embraer, four for one on November 16, 2026, a day that Yahoo has no price for."""
    days = ["2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17"]
    table, steps = mergers.mend(raw(dict(zip(days, [80, 78.73, np.nan, 18.9])), {"2026-11-16": 4}, [1.1e6, 1.5e6, np.nan, 6.4e6]))
    assert closes_of(table) == [20, 19.6825, 18.9] and len(steps) == 1
    assert table["Stock Splits"]["A"].dropna().tolist() == [0, 0, 4]  # split_history.csv.gz keeps rows with a price only


def test_a_merger_that_only_our_list_has(monkeypatch):
    listed(monkeypatch, ("A", "2026-12-18", 1 / 80))
    days = pd.bdate_range("2026-12-15", periods=5)
    table, _ = mergers.mend(raw(dict(zip(days, [.027, .025, .02, 1.14, 1.2])), None, [1e8, 1e8, 1e8, 8e5, 5e5]))
    assert closes_of(table) == [2.16, 2, 1.6, 1.14, 1.2]
    assert table["Stock Splits"]["A"].iloc[3] == 1 / 80


def test_our_list_does_not_count_a_split_twice(monkeypatch):
    listed(monkeypatch, ("A", "2026-12-17", .05))
    days = pd.bdate_range("2026-12-15", periods=5)
    table, steps = mergers.mend(raw(dict(zip(days, [20, 21, 20, 19, 20])), {days[3]: .05}))
    assert closes_of(table) == [20, 21, 20, 19, 20] and steps.empty and table["Stock Splits"]["A"].sum() == .05


def test_what_was_paid_is_taken_from_prices_in_todays_shares():
    """Yahoo gives the ten cents as five dollars, in today's shares, and takes them from a price of eleven."""
    days = ["2024-09-12", "2024-09-13", "2024-12-31", "2025-01-02", "2025-06-02"]
    before = raw(dict(zip(days, [11, 11, 12, 600, 610])), {"2025-06-02": .02}, [7e6, 7e6, 7e6, 1e5, 1e5], {"2024-09-13": 5})
    before[("Adj Close", "A")] = [6, 11, 12, 600, 610]
    assert closes_of(mergers.mend(before.copy())[0]) == [545, 550, 600, 600, 610]
    assert closes_of(mergers.mend(before, dividends=False)[0]) == [550, 550, 600, 600, 610]


def test_a_leap_without_a_reason_leaves_out_what_was_before():
    days = pd.bdate_range("2026-06-01", periods=12)
    closes = [1.0] * 9 + [20, 21, 20]
    table, steps = mergers.mend(raw(dict(zip(days, closes)), None, [1e6] * 9 + [5e4] * 3))
    assert closes_of(table) == [20, 21, 20] and steps["ratio"].isna().tolist() == [True]
    table, steps = mergers.mend(raw(dict(zip(days, closes)), None, [1e6] * 9 + [9e7] * 3))  # with many trades it can be news
    assert len(closes_of(table)) == 12 and steps.empty


def test_other_stocks_in_the_table_are_adjusted_as_yahoo_does():
    days = pd.bdate_range("2026-06-01", periods=3)
    one, other = raw(dict(zip(days, [10, 11, 12]))), raw(dict(zip(days, [1, 20, 21])), {days[1]: .05}, [1e6, 5e4, 5e4], name="B")
    one[("Adj Close", "A")] = [5, 11, 12]
    table, _ = mergers.mend(pd.concat([one, other], axis=1))
    assert table["Close"]["A"].tolist() == [5, 11, 12] and table["Close"]["B"].tolist() == [20, 20, 21]
    assert table["High"]["A"].tolist() == [5, 11, 12] and "Adj Close" not in table


def test_months_come_from_mended_days(monkeypatch):
    monkeypatch.setattr(mergers, "load_steps", lambda: pd.DataFrame([("A", pd.Timestamp("2026-01-02"), .02)], columns=["ticker", "date", "ratio"]))
    days = pd.DataFrame({"A": [54, 55, 50.0]}, index=pd.to_datetime(["2025-12-30", "2025-12-31", "2026-01-30"]))
    monkeypatch.setattr(fetch_data, "download_closes", lambda tickers, **span: days[tickers])
    monkeypatch.setattr(fetch_data.time, "sleep", lambda seconds: None)
    months = pd.DataFrame({"A": [1.2, 1.1, 50], "C": [1, 2, 3.0]}, index=pd.PeriodIndex(["2025-11", "2025-12", "2026-01"], freq="M"))
    mended = fetch_data.mend_months(months, True, "2016-01-01")
    assert mended["A"].fillna(0).tolist() == [0, 55, 50] and mended["C"].tolist() == [1, 2, 3]


def test_bars_within_the_day_follow():
    steps = pd.DataFrame([("A", pd.Timestamp("2026-01-02"), .02), ("B", pd.Timestamp("2026-01-02"), np.nan)], columns=["ticker", "date", "ratio"])
    times = pd.to_datetime(["2025-12-31 20:45", "2026-01-02 14:30"], utc=True)
    bars = pd.DataFrame([("A", time, close, close, close, close, volume) for time, close, volume in zip(times, [1.1, 56], [5000, 100])], columns=["ticker", "date", *fetch_bars.FIELDS])
    mended = fetch_bars.mend_intraday(bars, steps)
    assert mended["close"].tolist() == pytest.approx([55, 56]) and mended["volume"].tolist() == pytest.approx([100, 100])


def test_steps_are_kept_for_stocks_that_were_not_asked_about(tmp_path, monkeypatch):
    monkeypatch.setattr(mergers, "STEPS_FILE", tmp_path / "steps.csv")
    day = pd.Timestamp("2026-01-02")
    mergers.save_steps(pd.DataFrame({"ticker": ["A", "NA"], "date": day, "ratio": [.02, np.nan]}), {"A", "NA"})
    mergers.save_steps(mergers.NO_STEPS, {"A"})
    left = mergers.load_steps()
    assert left["ticker"].tolist() == ["NA"] and left["ratio"].isna().all() and left["date"].tolist() == [day]


def test_the_list_is_whole():
    table = pd.read_csv(mergers.CONFIRMED_FILE)
    assert table["source"].str.startswith("https://").all() and table["shares"].gt(1).all() and not table.duplicated(["ticker", "date"]).any()


def test_the_years_range_in_todays_shares():
    """Embraer's high was still in old shares, and Canaan's low."""
    stocks = pd.DataFrame({"ticker": ["EMBJ", "CAN", "X"], "yearLow": [13.4, .112, .1], "yearHigh": [82.39, 22, 90], "allTimeHigh": [82.39, 39, 90]})
    closes = pd.DataFrame({"EMBJ": [13.5, 20.6], "CAN": [1.2, 21.9], "X": [1, 2.0]})
    out = filed_figures.mend_year_range(stocks, closes, ["EMBJ", "CAN", "GONE"]).set_index("ticker")
    assert out.loc["EMBJ"].tolist() == [13.4, 20.6, 20.6] and out.loc["CAN"].tolist() == [1.2, 22, 39] and out.loc["X"].tolist() == [.1, 90, 90]


def test_a_long_past_is_quick():
    days = pd.bdate_range("1965-01-04", periods=15000)
    begun = time.perf_counter()
    mergers.mend(raw(dict(zip(days, np.full(15000, 10.0))), {day: 2 for day in days[1000::1500]}))
    assert time.perf_counter() - begun < 2


@pytest.mark.parametrize("missing", ["Stock Splits", "Adj Close", "Open"])
def test_a_stock_without_all_columns_does_not_stop_the_others(missing):
    days = pd.bdate_range("2026-06-01", periods=3)
    one, other = raw(dict(zip(days, [10, 11, 12]))), raw(dict(zip(days, [np.nan] * 3)), name="GONE")
    table, _ = mergers.mend(pd.concat([one, other.drop(columns=missing, level=0)], axis=1))
    assert table["Close"]["A"].tolist() == [10, 11, 12]
