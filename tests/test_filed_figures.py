import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_checks as checks
import fetch_data
import filed_figures as figures
import statements

TODAY = "2026-12-24"
MONTHS = pd.date_range("2021-09-30", "2026-11-30", freq="ME")


def stock(**changes):
    """Nike-like, with Yahoo's figures for a company of 1,000 shares at $50."""
    row = dict.fromkeys(fetch_data.STOCK_COLUMNS) | {
        "ticker": "NKE", "company": "Nike", "sector": "Consumer Discretionary", "price": 50.0, "marketCap": 50000e6, "trailingEps": 2.0, "trailingPE": 25.0,
        "forwardEps": 2.5, "forwardPE": 20.0, "totalRevenue": 40000e6, "priceToSales": 1.25, "freeCashflow": 700e6, "profitMargins": 0.05,
        "operatingMargins": 0.08, "revenueGrowth": 0.01, "earningsGrowth": 0.02, "priceToBook": 5.0, "beta": 1.2, "dividendYield": 0.03,
        "grossMargins": 0.4, "totalDebt": 10000e6, "totalCash": 8000e6, "enterpriseValue": 52000e6, "ebitda": 4000e6, "evToEbitda": 13.0,
        "lastQuarter": "2026-09-30", "yearHigh": 60.0, "allTimeHigh": 100.0,
    }
    return row | changes


def reports(ticker="NKE", **changes):
    """Four quarters, a year and the latest twelve months, in millions."""
    base = dict.fromkeys(statements.COLUMNS, np.nan) | {"ticker": ticker, "isBank": False}
    quarters = [
        base | {"kind": "quarter", "periodEnd": end, "revenue": 10000.0, "operatingIncome": 900.0, "netIncome": 500.0}
        for end in ("2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")
    ]
    year = base | {"kind": "year", "periodEnd": "2025-12-31", "revenue": 39000.0, "netIncome": 1900.0, "eps": 1.9, "operatingCash": 3000.0, "capitalSpending": 800.0}
    latest = base | {
        "kind": "ttm", "periodEnd": "2026-09-30", "revenue": 40000.0, "netIncome": 2000.0, "eps": 2.0, "operatingCash": 3500.0, "capitalSpending": 500.0,
        "equity": 10000.0,
    } | changes
    return pd.DataFrame([*quarters, year, latest])


def closes(value=50.0, tickers=("NKE", "SPY")):
    """Daily closes that end at the value."""
    return pd.DataFrame({ticker: [value] * 5 for ticker in tickers}, index=pd.date_range("2026-12-18", periods=5).strftime("%Y-%m-%d"))


def monthly(move=1.0, tickers=("NKE",)):
    """The market up and down by turns, and stocks that move that many times as much."""
    market = pd.Series(np.where(np.arange(len(MONTHS)) % 2, 0.04, -0.03), MONTHS)
    return pd.DataFrame({**{ticker: 50 * (1 + move * market).cumprod() for ticker in tickers}, "SPY": 100 * (1 + market).cumprod()})


def correct(row=None, periods=None, estimates=None, history=None, quoted=None, daily=None, **more):
    history = monthly() if history is None else history
    # Lowering earlier months a little stands for a dividend that was paid within the year.
    paid = history.copy()
    paid.iloc[:-3] *= 0.98
    table, done = figures.correct(
        pd.DataFrame([row or stock()]), reports() if periods is None else periods, pd.DataFrame(columns=["thisEnd", "nextEps"]) if estimates is None else estimates,
        paid, history if quoted is None else quoted, closes() if daily is None else daily, "SPY", TODAY, **more,
    )
    return table.iloc[0], done


def forecast(this, following, end="2027-05-31"):
    return pd.DataFrame([{"ticker": "NKE", "thisEnd": end, "thisEps": this, "nextEps": following}]).set_index("ticker")


def test_free_cash_flow_is_cash_from_operations_less_equipment():
    assert correct()[0]["freeCashflow"] == 3000e6


def test_free_cash_flow_without_a_report_is_blank_instead_of_yahoos():
    assert np.isnan(correct(periods=reports("OTHER"))[0]["freeCashflow"])


def test_free_cash_flow_is_blank_when_the_newest_report_leaves_out_the_equipment():
    """AppLovin's last figure for equipment was from 2024, Cigna's from 2019, and both passed for the latest twelve months."""
    assert np.isnan(correct(periods=reports(capitalSpending=np.nan))[0]["freeCashflow"])
    assert np.isnan(correct(periods=reports(operatingCash=np.nan))[0]["freeCashflow"])


def test_yearly_cash_flows_count_where_companies_report_them_once_a_year():
    yearly = reports(capitalSpending=np.nan)
    assert correct(periods=yearly, own_reports=False)[0]["freeCashflow"] == 2200e6
    yearly.loc[yearly["kind"].eq("year"), "periodEnd"] = "2024-12-31"
    assert np.isnan(correct(periods=yearly, own_reports=False)[0]["freeCashflow"])


def test_bank_has_no_free_cash_flow():
    assert np.isnan(correct(stock(sector="Financials", freeCashflow=5e9), reports(isBank=True))[0]["freeCashflow"])


def test_reported_earnings_decide_the_pe():
    row, _ = correct(stock(trailingEps=1.5, trailingPE=33.3))
    assert (row["trailingEps"], row["trailingPE"]) == (2.0, 25.0)


def test_pe_leaves_out_a_business_that_was_sold():
    row, _ = correct(stock(trailingEps=1.6), reports(eps=2.1, epsContinuing=1.7))
    assert row["trailingPE"] == pytest.approx(50 / 1.7)


def test_a_split_after_the_report_keeps_yahoos_earnings():
    row, _ = correct(stock(price=25.0, trailingEps=1.0, forwardEps=None, forwardPE=None), daily=closes(25.0))
    assert row["trailingPE"] == 25


def test_a_newer_quarter_at_yahoo_is_kept():
    row, _ = correct(stock(trailingEps=1.5, lastQuarter="2026-11-30"))
    assert row["trailingEps"] == 1.5


def test_sales_far_below_yahoos_count_when_the_last_four_quarters_confirm_them():
    """Northern Oil and Gas: Yahoo left out losses on hedges and said $2.2 billion, up 44%. Its report said $1.7 billion, down 38%."""
    row, _ = correct(stock(totalRevenue=52000e6, revenueGrowth=0.4, priceToSales=0.96))
    assert row["totalRevenue"] == 40000e6 and row["priceToSales"] == pytest.approx(1.25)
    assert row["revenueGrowth"] == pytest.approx(0) and row["profitMargins"] == pytest.approx(0.05)


def test_sales_far_below_yahoos_that_the_quarters_do_not_confirm_are_not_used():
    """ClearSign: the twelve months were read from a part of the sales, 3.6 million, and its quarters add up to 5.1 million."""
    periods = reports()
    periods.loc[periods["kind"].eq("ttm"), "revenue"] = 28000.0
    row, _ = correct(stock(totalRevenue=40000e6), periods)
    assert row["totalRevenue"] == 40000e6 and row["revenueGrowth"] == 0.01


def test_loss_has_no_pe():
    assert np.isnan(correct(stock(trailingEps=-1.0), reports(eps=-1.0, netIncome=-1000.0))[0]["trailingPE"])


def test_net_margin_of_a_large_loss_is_not_zero():
    row, _ = correct(stock(profitMargins=0.0), reports(netIncome=-60000.0, eps=-60.0))
    assert row["profitMargins"] == -1.5


def test_operating_margin_and_growth_are_the_latest_quarter_as_reported():
    row, _ = correct()
    assert row["operatingMargins"] == pytest.approx(0.09)
    assert row["revenueGrowth"] == 0


def test_after_a_sale_the_twelve_months_are_blank():
    row, done = correct(periods=reports(revenue=np.nan))
    assert row[["trailingPE", "priceToSales", "profitMargins", "evToEbitda"]].isna().all()
    assert done["sold or bought a business"] == 1


def test_expected_pe_is_for_the_next_twelve_months():
    # Five months of this year's 2.40 and seven of next year's 2.60
    row, _ = correct(estimates=forecast(2.4, 2.6))
    left = (pd.Timestamp("2027-05-31") - pd.Timestamp(TODAY)).days / 365.25
    assert row["forwardPE"] == pytest.approx(50 / (2.4 * left + 2.6 * (1 - left)))


def test_forecasts_of_different_kinds_give_no_expected_pe():
    row, done = correct(stock(forwardEps=4.9), estimates=forecast(4.3, 2.2))
    assert np.isnan(row["forwardPE"]) and np.isnan(row["forwardEps"])
    assert done["forecasts that disagree"] == 1


def test_a_forecast_for_a_year_long_past_is_not_used():
    assert correct(estimates=forecast(9.0, 9.0, "2022-12-31"))[0]["forwardPE"] == 20


def test_beta_is_measured_against_the_stocks_own_market():
    assert correct(history=monthly(1.5))[0]["beta"] == pytest.approx(1.5, abs=0.05)


def test_young_stock_has_no_beta():
    history = monthly()
    history.iloc[:-20, 0] = np.nan
    assert np.isnan(correct(history=history)[0]["beta"])


def test_yield_needs_a_payment_within_the_year():
    history = monthly()
    long_ago = history.copy()
    long_ago.iloc[:20] *= 0.9
    table, done = figures.correct(pd.DataFrame([stock()]), reports(), pd.DataFrame(columns=["thisEnd", "nextEps"]), long_ago, history, closes(), "SPY", TODAY)
    assert np.isnan(table.iloc[0]["dividendYield"]) and done["yield without a payment"] == 1
    assert correct()[0]["dividendYield"] == 0.03


def test_yield_stays_when_no_payment_was_ever_recorded():
    history = monthly()
    table, _ = figures.correct(pd.DataFrame([stock()]), reports(), pd.DataFrame(columns=["thisEnd", "nextEps"]), history, history, closes(), "SPY", TODAY)
    assert table.iloc[0]["dividendYield"] == 0.03


def test_old_price_is_replaced_by_the_last_close():
    row, _ = correct(daily=closes(55.0))
    assert row["price"] == 55
    assert row["marketCap"] == pytest.approx(55000e6)
    assert row["trailingPE"] == pytest.approx(27.5)


def priced(saved, last, **figures_of_it):
    """What a visitor sees of a stock that was saved at one price and has closed at another since."""
    row = {"ticker": "AAA", "price": saved, "marketCap": 1000.0, "trailingPE": 20.0, "forwardPE": 16.0, "dividendYield": 0.02, "enterpriseValue": 1200.0,
           "evToEbitda": 12.0, "priceToBook": 4.0, "priceToSales": 2.0, "pegRatio": 1.0, "trailingEps": 5.0, "forwardEps": 6.25, "yearHigh": 110.0, "allTimeHigh": 110.0, **figures_of_it}
    days = pd.date_range("2026-12-24", periods=2)
    return figures.at_last_close(pd.DataFrame([row]), pd.DataFrame({"AAA": [saved, last]}, index=days)).iloc[0]


def test_everything_that_depends_on_the_price_moves_with_the_last_close():
    row = priced(100.0, 99.5)
    assert row["price"] == 99.5
    assert row[["marketCap", "trailingPE", "forwardPE", "priceToBook", "priceToSales"]].tolist() == pytest.approx([995, 19.9, 15.92, 3.98, 1.99])
    assert row["enterpriseValue"] == pytest.approx(1195) and row["evToEbitda"] == pytest.approx(11.95)
    assert row["dividendYield"] == pytest.approx(0.02 / 0.995)


@pytest.mark.parametrize("margin, pe", [(-0.08, None), (0.08, 20.0)])
def test_a_company_that_lost_money_has_no_pe(margin, pe):  # SpaceX showed a P/E of 662 beside a net margin of -8.6%
    row = priced(100.0, 100.0, profitMargins=margin)
    assert np.isnan(row["trailingPE"]) and np.isnan(row["trailingEps"]) if pe is None else row["trailingPE"] == pe


def test_a_new_high_counts_as_the_highest_price():
    assert priced(100.0, 115.0)[["yearHigh", "allTimeHigh"]].tolist() == [115, 115]


def test_after_a_split_the_figures_for_one_share_are_blank():
    row = priced(10.0, 100.0)
    assert row["price"] == 100 and row["marketCap"] == 1000 and row["enterpriseValue"] == 1200
    assert row[["trailingPE", "forwardPE", "priceToBook", "dividendYield"]].isna().all()


def week(saved, closes, others=100.0):
    """A stock saved at a price on the first of these days, among others that hardly move."""
    row = {"price": saved, "marketCap": 1000.0, "trailingPE": 20.0, "forwardPE": 16.0, "dividendYield": 0.02, "enterpriseValue": 1200.0, "evToEbitda": 12.0, "priceToBook": 4.0, "priceToSales": 2.0,
           "pegRatio": 1.0, "trailingEps": 5.0, "forwardEps": 6.25, "yearHigh": 110.0, "allTimeHigh": 110.0}
    stocks = pd.DataFrame([row | {"ticker": "AAA"}] + [row | {"ticker": name, "price": others} for name in ("BBB", "CCC", "DDD")])
    days = pd.date_range("2026-12-24", periods=len(closes))
    return figures.at_last_close(stocks, pd.DataFrame({"AAA": closes} | {name: [others + 3 * i for i in range(len(closes))] for name in ("BBB", "CCC", "DDD")}, index=days)).iloc[0]


def test_a_large_fall_or_rise_within_a_week_moves_the_market_value():  # Maase fell 55% in December 2026 and kept a market value of $10.7 billion
    fell, rose = week(24.0, [24.0, 20.0, 12.0]), week(2.0, [2.0, 2.9, 3.8])
    assert fell["marketCap"] == pytest.approx(500) and fell["trailingPE"] == pytest.approx(10) and fell["enterpriseValue"] == pytest.approx(700)
    assert rose["marketCap"] == pytest.approx(1900) and rose["dividendYield"] == pytest.approx(0.02 / 1.9)


def test_after_a_split_the_market_value_moves_as_the_closes_since_did():  # 1 for 20: the closes before are in the new shares, the saved price isn't
    row = week(1.0, [20.0, 18.0, 15.0])
    assert row["price"] == 15 and row["marketCap"] == pytest.approx(750) and np.isnan(row["trailingPE"])


def test_a_stock_without_a_close_that_day_keeps_its_figures():
    row = priced(100.0, np.nan)
    assert row["price"] == 100 and row["marketCap"] == 1000


def test_impossible_values_are_blank():
    row, _ = correct(stock(insiderShare=579.4, grossMargins=0.0, shortShare=0.0, priceToBook=-77610.0, dividendYield=1.71))
    assert row[["insiderShare", "grossMargins", "shortShare", "priceToBook", "dividendYield"]].isna().all()


def test_book_value_of_another_kind_of_share_is_corrected():
    assert correct(stock(priceToBook=0.001))[0]["priceToBook"] == 5


def test_columns_and_order_stay():
    table, _ = figures.correct(pd.DataFrame([stock()]), reports(), pd.DataFrame(columns=["thisEnd", "nextEps"]), monthly(), monthly(), closes(), "SPY", TODAY)
    assert list(table) == fetch_data.STOCK_COLUMNS


# ---------------------------------------------------------------- the checks before saving


def many(count=200, **changes):
    table = pd.DataFrame([stock(ticker=f"T{i}") | {"evToEbitda": 13.0} for i in range(count)])
    return checks.numbers(table.assign(**changes))


def test_a_normal_week_passes():
    old, new = many(), many(marketCap=51000e6)
    assert checks.against_last_time(new, old, new.index) == []
    assert checks.adds_up(old) == []


def test_lost_figures_doubled_values_and_missing_companies_stop_the_save():
    old = many()
    assert "beta" in checks.against_last_time(many(beta=np.nan), old, old.index)[0]
    assert any("doubled" in problem for problem in checks.against_last_time(many(marketCap=500000e6), old, old.index))
    assert "there again" in checks.against_last_time(many(100), old, old.index)[0]


def test_figures_that_do_not_fit_each_other_stop_the_save():
    assert "trailingPE" in checks.adds_up(many(trailingPE=30.0))[0]


def test_figures_far_from_the_reports_stop_the_save():
    quoted = many()
    right = pd.DataFrame({"revenue": 40000e6, "eps": 2.0}, index=quoted.index)
    problems, counts = checks.against_reports(quoted, right, quoted.index)
    assert problems == [] and counts["Sales"] == [200, 0]
    problems, _ = checks.against_reports(quoted, right.assign(revenue=20000e6), quoted.index)
    assert "Sales" in problems[0]


def test_statements_that_do_not_add_up_stop_the_save():
    good = pd.concat([reports(f"T{i}") for i in range(20)])
    assert checks.statement_problems(good, good) == []
    bad = pd.concat([reports(f"T{i}", revenue=60000.0) for i in range(20)])
    assert "four quarters" in checks.statement_problems(bad)[0]
    assert "revenue" in checks.statement_problems(good.assign(revenue=np.nan), good)[0]


def test_saved_figures_pass_their_own_checks():
    folder = fetch_data.DATA_DIR
    for path in (folder, folder / "in"):
        table = checks.numbers(pd.read_csv(path / "stock_data.csv", keep_default_na=False, na_values=[""]))
        assert checks.adds_up(table) == []
        for name, (low, high) in figures.BELIEVABLE.items():
            assert table[name].dropna().astype(float).between(low, high).all(), name
