"""What a stock's page says when its newest price is days old, or from after a merger of its shares."""

import numpy as np
import pandas as pd
import pytest

import company_page
import countries
import today_view

CLOSED = pd.Timestamp("2026-12-31 21:00", tz="UTC")


def snapshot(**row):
    stock = {"ticker": "AAA", "price": 10.0, "change": 0.01, "time": CLOSED.timestamp(), **row}
    return {"country": countries.US.code, "state": "CLOSED", "taken": CLOSED.isoformat(), "marketTime": CLOSED.isoformat(), "stocks": [stock]}


@pytest.fixture
def page(monkeypatch):
    def words(**row):
        shot = snapshot(**row)
        monkeypatch.setattr(today_view, "latest", lambda: shot)
        monkeypatch.setattr(today_view, "quote", lambda ticker: shot["stocks"][0])
        monkeypatch.setattr(today_view, "now", lambda: pd.Timestamp("2027-01-02 12:00", tz="UTC"))
        return today_view.price_now("AAA")[2]
    return words


def test_a_stock_that_traded_last_days_ago_says_so(page):
    assert page(time=pd.Timestamp("2026-12-23 21:00", tz="UTC").timestamp()) == "Last traded on Wednesday, December 23."


def test_a_stock_that_traded_on_the_newest_day_names_that_day(page):
    assert page().startswith("Closing prices from Thursday, December 31.")


@pytest.mark.parametrize("price, value, pe", [(1.2, 1200.0, 24.0), (16.0, 1000.0, np.nan)])
def test_a_merger_of_shares_does_not_make_a_company_worth_more(monkeypatch, price, value, pe):  # Werewolf Therapeutics showed 16 times its value
    monkeypatch.setattr(company_page, "quote", lambda ticker: {"price": price})
    table = pd.DataFrame({"price": [1.0], "marketCap": [1000.0], "trailingPE": [20.0], "forwardPE": [16.0], "priceToBook": [4.0], "priceToSales": [2.0], "dividendYield": [0.02], "enterpriseValue": [1200.0]}, index=["AAA"])
    row = company_page.at_live_price(table, "AAA").loc["AAA"]
    assert row["price"] == price and row["marketCap"] == pytest.approx(value) and row["trailingPE"] == pytest.approx(pe, nan_ok=True)
