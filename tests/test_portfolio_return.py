import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fetch_bars
import fetch_india
import portfolio_book as book
import portfolio_return as returns
import price_bars

DAYS = pd.date_range("2024-01-01", "2026-01-01")
FLAT = pd.Series(100.0, index=DAYS)
TODAY = pd.Timestamp("2026-01-01")


def lot(ticker="AAPL", shares=10.0, cost=100.0, date="2024-01-01", **more):
    return {"ticker": ticker, "shares": shares, "cost": cost, "date": date, **more}


def paid(*days):
    return pd.Series([amount for _, amount in days], index=pd.DatetimeIndex([day for day, _ in days]), dtype=float)


NONE = paid()


def test_money_that_doubles_in_two_years_earns_41_percent_a_year():
    found = returns.measure([lot()], [], {"AAPL": 200.0}, {"AAPL": NONE}, FLAT, TODAY)
    assert found.rate == pytest.approx(2 ** (365.25 / 731) - 1, abs=1e-3)
    assert found.market_rate == pytest.approx(0, abs=1e-6) and found.market_value == pytest.approx(1000)
    assert (found.value, found.counted, found.purchases, found.without_dividends) == (2000, 1, 1, ())


def test_a_sale_and_its_dividends_count_as_money_received():
    sale = lot(soldFor=150.0, soldOn="2025-01-01")
    payouts = {"AAPL": paid(("2024-01-01", 9), ("2024-07-01", 1), ("2025-01-01", 1), ("2025-01-02", 9))}
    gains = returns.gains([], [sale], {}, payouts)
    # Neither the day of the purchase nor any after the sale. Who sells on the first day without the dividend still gets it
    assert (gains.sold, gains.dividends, gains.owned, gains.total, gains.spent, gains.sales) == (500, 20, 0, 520, 1000, 1)
    found = returns.measure([], [sale], {}, payouts, FLAT, TODAY)
    assert found.rate > .5 and found.value == 0
    assert found.market_value == pytest.approx(-520)  # an index that stood still couldn't have paid for that


def test_what_cannot_be_dated_is_left_out_and_counted():
    lots = [lot(), lot("KO", date=None), lot("MSFT", cost=None), lot("GONE"), lot("CASH", price=1.0, name="Cash", kind="Cash")]
    found = returns.measure(lots, [], {"AAPL": 100.0, "KO": 50.0, "MSFT": 9.0}, {}, FLAT, TODAY)
    assert (found.counted, found.purchases, found.without_dividends) == (1, 5, ("AAPL",))
    gains = returns.gains(lots, [], {"AAPL": 100.0, "KO": 50.0, "MSFT": 9.0}, {})
    assert gains.spent == 3000 and gains.owned == -500 - 990  # with KO, whose cost is known, and the visitor's own price of CASH
    assert returns.measure(lots[1:3], [], {"KO": 50.0}, {}, FLAT, TODAY) is None
    assert returns.gains([lot(cost=None)], [], {"AAPL": 1.0}, {}) is None


def test_under_a_year_it_is_the_return_of_the_whole_time():
    found = returns.measure([lot(date="2025-07-01")], [], {"AAPL": 110.0}, {"AAPL": NONE}, FLAT, TODAY)
    assert found.rate == pytest.approx(.1, abs=1e-6) and found.days == 184
    new = returns.measure([lot(date="2025-12-20")], [], {"AAPL": 110.0}, {"AAPL": NONE}, FLAT, TODAY)
    assert new.rate is None and new.market_rate is None


def test_an_index_that_starts_later_is_not_compared():
    found = returns.measure([lot()], [], {"AAPL": 110.0}, {"AAPL": NONE}, FLAT["2024-06-01":], TODAY)
    assert found.rate and found.market_rate is None and found.market_value is None


def test_payouts_are_kept_with_the_prices(tmp_path):
    day = pd.Timestamp("2025-03-03")
    raw = pd.DataFrame(
        {("Open", "KO"): [10., 10.], ("High", "KO"): [11., 11.], ("Low", "KO"): [9., 9.], ("Close", "KO"): [10., 10.], ("Volume", "KO"): [5, 5],
         ("Dividends", "KO"): [0, .5], ("Capital Gains", "KO"): [0, .25], ("Stock Splits", "KO"): [0, 0]},
        index=pd.DatetimeIndex([day, day + pd.Timedelta(days=1)]),
    ).rename_axis(columns=["Price", "Ticker"])
    bars = fetch_bars.tidy(raw)
    path = tmp_path / price_bars.LOCAL_PAYOUTS.name
    fetch_bars.save(fetch_bars.payouts_of(bars), path)
    assert price_bars.read_payouts(path, "KO").to_dict() == {day + pd.Timedelta(days=1): .75}
    assert price_bars.read_payouts(path, "NONE").empty


def test_indian_payouts_leave_out_days_without_one():
    bars = pd.DataFrame({"ticker": "TCS.NS", "date": pd.to_datetime(["2025-01-01", "2025-01-02"]), "dividends": [0, 30.0]})
    assert fetch_india.payouts_of(bars)["paid"].tolist() == [30]


def test_prices_as_they_were_come_back_from_ones_without_dividends():
    days = pd.date_range("2024-01-01", periods=6)
    real, dividends = pd.Series([100.0, 102, 99, 105, 104, 106], index=days), paid(("2024-01-03", 2.0), ("2024-01-05", 1.0))
    adjusted, factor = real.copy(), 1.0
    for day, amount in dividends.iloc[::-1].items():  # as Yahoo does it: each dividend takes the same share off every earlier close
        before = real[real.index < day].iloc[-1]
        adjusted[real.index < day] *= 1 - amount / before
    pd.testing.assert_series_equal(returns.as_traded(adjusted, dividends), real)
    assert returns.as_traded(real, NONE) is not None and returns.as_traded(real, None).equals(real)


def test_the_value_over_time_ends_on_the_figures_beside_it():
    rising = pd.Series(range(100, 100 + len(DAYS)), index=DAYS, dtype=float)
    lots, sales = [lot(), lot("KO", shares=5, date="2024-06-03")], [lot("MSFT", date="2024-02-01", soldFor=150.0, soldOn="2025-01-01")]
    prices, payouts = {"AAPL": 130.0, "KO": 90.0}, {"AAPL": paid(("2025-03-03", 1)), "KO": NONE, "MSFT": NONE}
    path = returns.over_time(lots, sales, prices, {"AAPL": FLAT, "KO": FLAT, "MSFT": FLAT}, payouts, rising, TODAY)
    found = returns.measure(lots, sales, prices, payouts, rising, TODAY)
    assert path["value"].iloc[-1] == pytest.approx(found.value) and path["index"].iloc[-1] == pytest.approx(found.market_value)
    assert path["value"].iloc[0] == pytest.approx(1000, rel=.02) and path.loc["2024-12-31", "value"] > path.loc["2025-01-01", "value"]  # what was sold is gone from that day
    put_in = [purchase["shares"] * purchase["cost"] for purchase in [*lots, *sales]]
    assert path["paid"].iloc[-1] == pytest.approx(sum(put_in) - sales[0]["shares"] * 150) and path["paid"].min() > 0  # dividends don't count as money taken out


def test_new_money_is_told_apart_from_gains():
    lots, sales = [lot(), lot("KO", shares=5, date="2024-06-01")], [lot("MSFT", date="2024-02-01", soldFor=150.0, soldOn="2025-01-01")]  # KO on a Saturday
    flat = {ticker: FLAT[FLAT.index.day_of_week < 5] for ticker in ("AAPL", "KO", "MSFT")}
    path = returns.over_time(lots, sales, {"AAPL": 100.0, "KO": 100.0}, flat, {}, FLAT[FLAT.index.day_of_week < 5], TODAY)
    assert path["flow"][path["flow"] != 0].to_dict() == {pd.Timestamp("2024-02-01"): 1000, pd.Timestamp("2024-06-03"): 500, pd.Timestamp("2025-01-01"): -1500}
    gained = path["value"].diff().fillna(0) - path["flow"]
    assert gained[gained != 0].to_dict() == {pd.Timestamp("2025-01-01"): 500}  # it stood at 100 and was sold for 150


def test_the_gains_of_the_holdings_add_up_to_the_total():
    lots = [lot(), lot("KO", shares=5, date="2024-06-03"), lot("KO", shares=5, date=None), lot("MSFT", cost=None)]
    prices, payouts = {"AAPL": 130.0, "KO": 90.0, "MSFT": 5.0}, {"AAPL": paid(("2025-03-03", 1)), "KO": paid(("2025-03-03", 2)), "MSFT": NONE}
    quotes = pd.DataFrame({"price": prices, "change": 0.0})
    table = book.with_dividends(book.positions(lots, quotes), returns.received(lots, prices, payouts))
    total = returns.gains(lots, [], prices, payouts)
    assert table["gain"].sum() == pytest.approx(total.total) and total.dividends == 20
    assert table.loc["AAPL", "gainShare"] == pytest.approx(.31) and pd.isna(table.loc["MSFT", "gain"])


def test_no_value_over_time_where_prices_are_missing():
    late = FLAT["2024-06-01":]
    assert returns.over_time([lot()], [], {"AAPL": 1.0}, {}, {}, FLAT, TODAY) is None
    assert returns.over_time([lot()], [], {"AAPL": 1.0}, {"AAPL": late}, {}, FLAT, TODAY) is None  # its prices begin after it was bought
    assert returns.over_time([lot()], [], {"AAPL": 1.0}, {"AAPL": FLAT}, {}, late, TODAY) is None  # and here those of the index
    assert returns.over_time([lot(date=None)], [], {"AAPL": 1.0}, {"AAPL": FLAT}, {}, FLAT, TODAY) is None
