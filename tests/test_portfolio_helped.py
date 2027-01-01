import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portfolio_helped_view as view
import portfolio_return as returns

DAYS = pd.date_range("2024-01-01", "2026-01-01")
TODAY = DAYS[-1]
INDEX = pd.Series(np.linspace(100, 150, len(DAYS)), index=DAYS)
NONE = pd.Series(dtype=float, index=pd.DatetimeIndex([]))


def lot(ticker, shares=10.0, cost=100.0, date="2024-03-01", **more):
    return {"ticker": ticker, "shares": shares, "cost": cost, "date": date, **more}


def line(start, end):
    return pd.Series(np.linspace(start, end, len(DAYS)), index=DAYS)


def test_the_differences_add_up_to_the_amount_at_the_top_of_the_page():
    lots = [lot("UP"), lot("UP", 5, 120, "2025-02-03"), lot("DOWN", 20, 50, "2024-07-01"), lot("KO", date=None), lot("KO", cost=None)]
    sales = [lot("GONE", 10, 80, "2024-05-01", soldFor=60.0, soldOn="2025-06-02"), lot("UP", 3, 100, "2024-03-01", soldFor=130.0, soldOn="2025-01-02")]
    prices = {"UP": 200.0, "DOWN": 40.0, "KO": 60.0}
    payouts = {"UP": pd.Series([2.0, 3.0], index=pd.to_datetime(["2024-09-02", "2025-09-01"])), "DOWN": NONE}
    table = returns.helped(lots, sales, prices, {}, payouts, INDEX, TODAY)
    whole = returns.measure(lots, sales, prices, payouts, INDEX, TODAY)
    assert table["effect"].sum() == pytest.approx(whole.value - whole.market_value)
    assert table["lots"].sum() == whole.counted == 5
    # 10 and 5 shares are still held, and the 3 that were sold got only the first dividend
    assert table.loc["UP", "gain"] == pytest.approx(10 * 100 + 5 * 80 + 3 * 30 + 13 * 2 + 15 * 3)
    assert dict(table["sold"]) == {"UP": "part", "DOWN": "", "GONE": "all"} and table.index[0] == "UP"
    assert (table["gain"] - table["indexGain"]).to_numpy() == pytest.approx(table["effect"].to_numpy())


def test_a_period_starts_at_the_price_of_its_first_day():
    start = pd.Timestamp("2025-01-01")
    closes = {"OLD": line(100, 200), "NEW": line(50, 80), "LATE": line(10, 20)[pd.Timestamp("2025-07-01"):]}
    lots = [lot("OLD", cost=1.0), lot("NEW", 4, 60.0, "2025-03-03"), lot("LATE", date=None, cost=None)]
    sales = [lot("OLD", 1, 1.0, "2024-02-01", soldFor=5.0, soldOn="2024-06-03")]
    table = returns.helped(lots, sales, {"OLD": 200.0, "NEW": 80.0, "LATE": 20.0}, closes, {}, INDEX, TODAY, start)
    before = closes["OLD"][start]
    assert table.loc["OLD", "money"] == pytest.approx(10 * before) and table.loc["OLD", "lots"] == 1  # sold before it began
    assert table.loc["OLD", "indexGain"] == pytest.approx(10 * before * (150 / INDEX[start] - 1))
    assert table.loc["NEW", "money"] == 240  # bought later, at the visitor's own cost
    assert table.loc["LATE", "late"] and table.loc["LATE", "money"] == pytest.approx(10 * closes["LATE"].iloc[0]) and not table.loc["OLD", "late"]


def test_a_dividend_is_not_counted_twice_in_a_period():
    start, day = pd.Timestamp("2025-01-01"), pd.Timestamp("2025-06-02")
    real = pd.Series(100.0, index=DAYS)
    paid = pd.Series([10.0], index=[day])
    adjusted = real.where(real.index >= day, 90.0)  # as files with dividends taken out have it
    table = returns.helped([lot("PAYS")], [], {"PAYS": 100.0}, {"PAYS": adjusted}, {"PAYS": paid}, pd.Series(100.0, index=DAYS), TODAY, start)
    assert table.loc["PAYS", "money"] == pytest.approx(1000) and table.loc["PAYS", "gain"] == pytest.approx(100)


def test_nothing_to_count():
    assert returns.helped([lot("X", date=None)], [], {"X": 1.0}, {}, {}, INDEX, TODAY).empty
    assert returns.helped([lot("X")], [], {"X": 1.0}, {}, {}, INDEX["2025-01-01":], TODAY).empty  # the index begins too late
    assert returns.helped([lot("X")], [], {"X": 1.0}, {}, {}, INDEX, TODAY, pd.Timestamp("2025-01-01")).empty  # no prices on file


def test_the_choice_of_stocks_and_sectors_adds_up():
    lots = [lot("A"), lot("B"), lot("GOLD")]
    prices, fund = {"A": 180.0, "B": 90.0, "GOLD": 130.0}, line(100, 170)
    found = lambda only, index: returns.helped([one for one in lots if only in (None, one["ticker"])], [], prices, {}, {}, index, TODAY)
    table = found(None, INDEX)
    parts = view.by_choice(table, {"A": "Energy", "B": "Energy"}, lambda ticker, _: found(ticker, fund))
    assert sum(parts.values()) == pytest.approx(table["effect"].sum())
    assert parts["sectors"] == pytest.approx(2000 * (170 / fund["2024-03-01"] - 150 / INDEX["2024-03-01"]))
    assert view.by_choice(table, {"A": "Energy"}, lambda ticker, _: found(ticker, fund)) is None  # one stock is no choice of sectors
    assert view.by_choice(table, {"A": "Materials", "B": "Energy"}, lambda *_: table.head(0)) is None


def test_the_sentence_says_what_the_largest_one_did():
    table = pd.DataFrame({"money": [100.0, 100.0], "gain": [90.0, 5.0], "indexGain": [20.0, 25.0], "effect": [70.0, -20.0]}, index=["A", "B"])
    said = view.sentence(table, "S&P 500", view.BOUGHT)
    assert "made <b>+$95</b>" in said and "would have made <b>+$45</b>" in said and "$50 ahead" in said
    assert "<b>A</b> made the biggest difference: with that money in the S&amp;P 500 instead, you would be $20 behind." in said and "1 of 2 holdings did better" in said
