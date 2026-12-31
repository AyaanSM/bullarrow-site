import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import countries
import portfolio_company as company

STOCKS = pd.DataFrame([
    ("BIG", 1000.0, 500.0, .1, 100.0, "Industrials", 20.0),
    ("LOSS", 100.0, 50.0, -.2, 0.0, "Technology", None),
    ("BANK", 200.0, 40.0, .5, 900.0, "Financials", 10.0),
    ("ODD", 100.0, 1000.0, .5, 1.0, "Energy", 20.0),  # sales in another currency than the price
], columns=["ticker", "marketCap", "totalRevenue", "profitMargins", "totalDebt", "sector", "trailingPE"])
LONG = pd.DataFrame([
    ("BIG", 130.0, .3, 12.0, 10.0),
    ("LOSS", 12.0, .2, -2.0, -4.0),
    ("BANK", .1, 5.0, 5.0, 5.0),  # a quarter that can't belong to the year
], columns=["ticker", "quarterSales", "quarterSalesGrowth", "quarterIncome", "quarterIncomeYearAgo"])


def test_parts_of_companies_are_added_up():
    figures = company.company_figures(STOCKS, LONG)
    assert set(figures.index) == {"BIG", "LOSS", "BANK"}
    one = company.combine(pd.Series({"BIG": 10.0, "LOSS": 10.0, "BANK": 20.0, "ODD": 5.0}), figures)  # 1%, 10% and 10%
    assert one.sales == pytest.approx(5 + 5 + 4) and one.profit == pytest.approx(.5 - 1 + 2)
    assert one.pe == pytest.approx(40 / 1.5)
    assert one.sales_growth == pytest.approx((1.3 + 1.2) / (1 + 1) - 1)
    assert one.profit_growth is None  # the year before was a loss
    assert one.debt_years is None and one.leader is None  # without the bank there is only a loss


def test_a_single_company_keeps_its_own_figures():
    one = company.combine(pd.Series({"BIG": 77.0}), company.company_figures(STOCKS, LONG))
    assert (one.pe, one.debt_years, one.leader) == (pytest.approx(20), pytest.approx(2), None)
    assert one.sales_growth == pytest.approx(.3) and one.profit_growth == pytest.approx(.2)
    assert company.combine(pd.Series({"ODD": 1.0}), company.company_figures(STOCKS, LONG)) is None


@pytest.mark.parametrize("code, name", [("us", "S&P 500"), ("in", "Nifty 500")])
def test_the_real_index_has_figures_that_can_be_true(code, name):
    import tool_data as data
    country = countries.named(code)
    stocks, universe = data.load("stocks", country), data.load("universe", country)
    members = universe.loc[universe["source"].fillna("").str.contains(name, regex=False), "ticker"]
    sizes = stocks.set_index("ticker")["marketCap"]
    one = company.combine(sizes[sizes.index.isin(members)], company.company_figures(stocks, data.load("long_term", country)))
    assert data.INDEX_COMPANIES[code] == name and len(one.companies) > .85 * len(members)
    assert 10 < one.pe < 45 and -.2 < one.sales_growth < .4 and -.5 < one.profit_growth < .8 and 0 < one.debt_years < 8
