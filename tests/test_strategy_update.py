import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backtest_view
import strategy_update as updates
from settings import PRESETS

DAYS = pd.to_datetime(["2026-09-30", "2026-10-01", "2026-10-02", "2026-12-24"])
PRICES = pd.DataFrame({"A": [50.0, 100, 101, 110], "B": [9.0, 10, 9, 8], "C": [1.0, 2, 2, 2], "GONE": [5.0, 10, 12, None], "NEW": [None, None, None, 4.0]}, index=DAYS)
MARKET = pd.Series([90.0, 100, 100, 95], index=DAYS)
PICKS = {pd.Timestamp("2026-06-30"): ["A", "C"], pd.Timestamp("2026-09-30"): ["A", "B", "GONE"]}


def test_what_changed_and_how_it_has_done():
    update = updates.last_update(PICKS, PRICES, MARKET)
    assert (list(update.added.index), list(update.dropped.index)) == (["B", "GONE"], ["C"])
    assert update.held.to_dict() == pytest.approx({"GONE": 0.2, "A": 0.1, "B": -0.2})  # from the close of the day after, and a bought company keeps its last price
    assert update.change == pytest.approx(0.1 / 3) and update.market == pytest.approx(-0.05)


def test_when_the_strategies_trade():
    days = lambda now: [f"{trade.picked:%m-%d} {trade.day:%m-%d}" for trade in updates.next_trades(pd.Timestamp(now, tz=updates.NEW_YORK))]
    after = ["03-31 04-01", "06-30 07-01", "09-30 10-01"]
    assert days("2026-12-29 02:00") == days("2027-01-04 15:59") == ["12-31 01-04", *after]  # New Year and a weekend lie between
    assert days("2027-01-04 16:00") == [*after, "12-31 01-03"]
    assert updates.next_day("2027-03-25") == pd.Timestamp("2027-03-29")  # over Good Friday


def test_nothing_to_say_yet():
    assert updates.last_update({pd.Timestamp("2026-09-30"): ["A"]}, PRICES, MARKET) is None
    new = updates.last_update(PICKS, PRICES.iloc[:2], MARKET.iloc[:2])  # the list is out, and the strategy has only just bought it
    assert (list(new.added.index), list(new.dropped.index)) == (["B", "GONE"], ["C"]) and new.held.empty and new.change != new.change


def test_it_agrees_with_the_tested_returns():
    """The same time and the same stocks as in the tests, so the two can only differ by trading costs and companies without prices."""
    read = lambda name: pd.read_csv(backtest_view.DATA_DIR / name, index_col=0, parse_dates=True)
    record, prices, funds = backtest_view.load_results(), read("prices.csv"), read("fund_prices.csv")
    for name in PRESETS:
        update, values = updates.last_update(record["holdings"][name], prices, funds["SPY"]), record["values"][name]
        if update is None or update.held.empty:  # it has only just picked
            continue
        tested = values[(values.index > update.day) & (values.index <= update.until)]
        if tested.index[-1] == update.until:
            assert update.change == pytest.approx(tested.iloc[-1] / tested.iloc[0] - 1, abs=0.012), name
