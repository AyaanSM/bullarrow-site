import numpy as np
import pandas as pd
import pytest

import backtest_engine as backtest
import live_test
import live_test_view
import us_holidays

NAMES = ["One", "Two"]
DAYS = pd.DatetimeIndex([day for day in pd.date_range("2026-12-28", "2028-01-07") if us_holidays.trades_on(day)])
TICKERS = [f"S{number}" for number in range(24)]
chance = np.random.default_rng(3)
CLOSES = pd.DataFrame(100 * np.cumprod(1 + chance.normal(.0004, .02, (len(DAYS), len(TICKERS))), axis=0), DAYS, TICKERS)
MARKET = pd.Series(500 * np.cumprod(1 + chance.normal(.0004, .01, len(DAYS))), DAYS)
PICKED = ["2026-12-31", "2027-03-31", "2027-06-30", "2027-09-30", "2027-12-31"]
PICKS = {"One": {day: TICKERS[at : at + 20] for at, day in enumerate(PICKED)}, "Two": {day: TICKERS[at * 2 : at * 2 + 4] for at, day in enumerate(PICKED)}}  # the second has money left
HOLDINGS = pd.DataFrame([[name, day, " ".join(tickers)] for name, days in PICKS.items() for day, tickers in days.items()], columns=["name", "date", "tickers"])
NO_LISTS, NO_DAYS, NO_TRADES = (pd.DataFrame(columns=columns) for columns in (live_test.LIST_COLUMNS, live_test.DAY_COLUMNS, live_test.TRADE_COLUMNS))


def at(text):
    return pd.Timestamp(text, tz="UTC")


def all_lists(until=4):
    lists = NO_LISTS
    for day in PICKED[:until]:
        lists = live_test.with_lists(lists, HOLDINGS[HOLDINGS["date"] <= day], NAMES, at(day) + pd.Timedelta(hours=31))
    return lists


def test_lists_buy_at_the_next_close():
    lists = all_lists()
    assert sorted(set(lists["buys"])) == ["2027-01-04", "2027-04-01", "2027-07-01", "2027-10-01"]
    again = live_test.with_lists(lists, HOLDINGS.assign(tickers="S1"), NAMES, at("2027-10-05 08:00"))
    pd.testing.assert_frame_equal(again, lists)  # a kept list never changes, and that of December 31 isn't part of the test


def test_a_late_list_isnt_dated_back():
    first = HOLDINGS[HOLDINGS["date"] == PICKED[0]]
    assert set(live_test.with_lists(NO_LISTS, first, NAMES, at("2027-01-04 17:00"))["buys"]) == {"2027-01-04"}  # noon in New York
    assert set(live_test.with_lists(NO_LISTS, first, NAMES, at("2027-01-04 20:00"))["buys"]) == {"2027-01-05"}
    with pytest.raises(ValueError):
        live_test.with_lists(NO_LISTS, first, NAMES, at("2027-04-02 08:00"))
    with pytest.raises(ValueError):
        live_test.with_lists(NO_LISTS, first, [*NAMES, "Three"], at("2027-01-01 08:00"))


def test_lists_that_are_missing_are_reported():
    assert live_test.without_lists(NO_LISTS, at("2026-12-31 23:00")) == []
    assert live_test.without_lists(NO_LISTS, at("2027-01-01 07:30")) == ["2026-12-31"]
    assert live_test.without_lists(all_lists(1), at("2027-03-31 23:00")) == [] and live_test.without_lists(all_lists(1), at("2027-04-01 07:30")) == ["2027-03-31"]
    assert live_test.without_lists(all_lists(), at("2028-01-03 08:00")) == []  # the list of the last day isn't part of the test


def test_no_list_within_a_quarter():
    """Some tested strategies also pick between quarters, and the newest day of the tests may be any."""
    assert live_test.with_lists(NO_LISTS, HOLDINGS.assign(date="2027-02-26"), NAMES, at("2027-03-01 08:00")).empty


def test_the_values_are_those_of_the_test_engine():
    days, _, _ = live_test.with_days(all_lists(), NO_DAYS, {}, NO_TRADES, CLOSES, MARKET)
    values = days.assign(day=pd.to_datetime(days["day"])).pivot(index="day", columns="name", values="value")
    assert values.index[0] == live_test.STARTS and values.index[-1] == live_test.ENDS
    for name in NAMES:
        expected, _ = backtest.simulate({day: tickers for day, tickers in PICKS[name].items() if day < "2027-12"}, CLOSES.loc[: live_test.ENDS], pd.Series(0.0, DAYS))
        assert np.allclose(values[name], expected * live_test.AMOUNT, atol=.2)
    market = MARKET.loc[live_test.STARTS : live_test.ENDS]
    assert np.allclose(values["SPY"], market / market.iloc[0] * live_test.AMOUNT, atol=.2)


def test_a_day_at_a_time_gives_the_same():
    whole, _, trades = live_test.with_days(all_lists(), NO_DAYS, {}, NO_TRADES, CLOSES, MARKET)
    days, stocks, made = NO_DAYS, {}, NO_TRADES
    for day in DAYS[DAYS >= "2027-01-04"]:
        lists = all_lists(sum(picked < f"{day:%Y-%m-%d}" for picked in PICKED[:4]))
        before = days
        days, stocks, made = live_test.with_days(lists, days, stocks, made, CLOSES.loc[:day], MARKET.loc[:day])
        assert days.iloc[: len(before)].equals(before) or before.empty
    assert np.allclose(days["value"].astype(float), whole["value"].astype(float), atol=.05) and list(days["day"]) == list(whole["day"])
    assert made[["day", "name", "ticker"]].equals(trades[["day", "name", "ticker"]]) and np.allclose(made[["before", "after", "price"]].astype(float), trades[["before", "after", "price"]].astype(float), atol=.05)


def test_the_trades_add_up():
    days, stocks, trades = live_test.with_days(all_lists(), NO_DAYS, {}, NO_TRADES, CLOSES, MARKET)
    value = days.set_index(["name", "day"])["value"].astype(float)
    first = trades[(trades["day"] == "2027-01-04") & (trades["name"] == "One")]
    assert len(first) == 20 and (first["before"] == 0).all() and first["after"].sum() == pytest.approx(value["One", "2027-01-04"], abs=.2)
    second = trades[(trades["day"] == "2027-04-01") & (trades["name"] == "One")].set_index("ticker")
    assert second["before"].sum() == pytest.approx(value["One", "2027-04-01"], abs=.2)
    assert second.at["S0", "after"] == 0 and second.at["S20", "before"] == 0  # one left the list and one joined
    assert second.at["S5", "price"] == round(CLOSES.at[pd.Timestamp("2027-04-01"), "S5"], 2)
    last = trades[(trades["day"] == "2027-10-01") & (trades["name"] == "One")].set_index("ticker")["after"]
    held = sum(last[ticker] * stocks["2027-10-01"][ticker] for ticker in last[last > 0].index)
    assert held == pytest.approx(value["One", "2027-12-31"], abs=.3)


def test_a_company_that_is_gone_keeps_its_last_price():
    lists = all_lists(1)
    days, stocks, trades = live_test.with_days(lists, NO_DAYS, {}, NO_TRADES, CLOSES.loc[:"2027-02-01"], MARKET.loc[:"2027-02-01"])
    after, _, _ = live_test.with_days(lists, days, stocks, trades, CLOSES.loc[:"2027-02-02"].drop(columns="S5"), MARKET.loc[:"2027-02-02"])
    stopped = CLOSES.loc[:"2027-02-02"].copy()
    stopped.loc["2027-02-02", "S5"] = stopped.loc["2027-02-01", "S5"]
    same, _, _ = live_test.with_days(lists, days, stocks, trades, stopped, MARKET.loc[:"2027-02-02"])
    assert len(after) == len(days) + 3 and np.allclose(after["value"].astype(float), same["value"].astype(float), atol=.02)


def test_a_day_without_all_its_prices_waits():
    lists, some = all_lists(1), CLOSES.loc[:"2027-01-06"].copy()
    some.loc["2027-01-06", TICKERS[:10]] = np.nan
    assert live_test.with_days(lists, NO_DAYS, {}, NO_TRADES, some, MARKET.loc[:"2027-01-06"])[0]["day"].max() == "2027-01-05"
    some.loc["2027-01-04", TICKERS[:10]] = np.nan
    with pytest.raises(ValueError):
        live_test.with_days(lists, NO_DAYS, {}, NO_TRADES, some, MARKET.loc[:"2027-01-06"])


def test_a_day_that_still_trades_doesnt_count():
    table = CLOSES.loc[:"2027-01-05"]
    assert live_test.finished(table, at("2027-01-05 20:30")).index[-1] == pd.Timestamp("2027-01-04")
    assert live_test.finished(table, at("2027-01-05 21:20")).index[-1] == pd.Timestamp("2027-01-05")


def test_a_stock_without_a_page_is_bought_too():
    lists, some = all_lists(1), CLOSES.drop(columns="S5")
    whole = live_test.with_others(some, lists, {}, lambda ticker: CLOSES[ticker])
    assert whole["S5"].equals(CLOSES["S5"])
    with pytest.raises(ValueError):
        live_test.with_others(some, lists, {}, lambda ticker: None)
    assert "S5" not in live_test.with_others(some, lists, {"2027-01-04": {"S5": 1.1}}, lambda ticker: None)  # bought by another company since


def test_what_the_page_says():
    values = pd.DataFrame({"One": [9990.0, 10100.4], "Two": [9990.0, 9900.0], "SPY": [10000.0, 10100.0]}, pd.to_datetime(["2027-01-04", "2027-01-05"]))
    assert live_test.ahead(values) == 0  # as whole dollars they are level
    assert list(live_test.places(values).index) == ["One", "SPY", "Two"]
    assert "−$200" in live_test_view._against(9900, 10100) and "$0" in live_test_view._against(10100.4, 10100)


def test_the_saved_files_fit():
    """Once the test runs: every strategy on every day, and nothing before it began."""
    if (values := live_test.load()) is None:
        return
    from settings import PRESETS

    assert set(values) == {*PRESETS, "SPY"} and values.notna().all().all()
    assert values.index[0] >= live_test.STARTS and values.index[-1] <= live_test.ENDS
