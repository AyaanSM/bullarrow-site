"""The page of the 2027 Live Test, with numbers made for these tests."""

import json
import re

import numpy as np
import pandas as pd
import pytest

import basket_view
import live_test
import live_test_page
import members
import us_holidays
from settings import PRESETS, shown_name
from test_baskets import _open

ONE = "Cash on the Rise"


@pytest.fixture
def made(tmp_path, monkeypatch):
    """Saves a test of six weeks and one of one day. Both hold the newest lists that the site has."""
    holdings = pd.read_csv(live_test.DATA / "strategy_holdings.csv")
    newest = holdings[holdings["name"].isin(PRESETS)].groupby("name")["date"].max().max()
    lists = live_test.with_lists(pd.DataFrame(columns=live_test.LIST_COLUMNS), holdings[holdings["name"].isin(PRESETS) & (holdings["date"] == newest)].assign(date="2026-12-31"), list(PRESETS), pd.Timestamp("2027-01-01 08:00", tz="UTC"))
    days = pd.DatetimeIndex([day for day in pd.date_range("2027-01-04", "2027-02-12") if us_holidays.trades_on(day)])
    tickers = sorted({ticker for one in lists["tickers"] for ticker in one.split()})
    chance = np.random.default_rng(5)
    closes = pd.DataFrame(50 * np.cumprod(1 + chance.normal(0, .02, (len(days), len(tickers))), axis=0), days, tickers)

    def save(count):
        values, stocks, trades = live_test.with_days(lists, pd.DataFrame(columns=live_test.DAY_COLUMNS), {}, pd.DataFrame(columns=live_test.TRADE_COLUMNS), closes[:count], pd.Series(700 * np.cumprod(1 + chance.normal(0, .01, count)), days[:count]))
        for name, table in (("DAYS", values), ("TRADES", trades)):
            monkeypatch.setattr(live_test, name, tmp_path / name)
            table.to_csv(tmp_path / name, index=False)
        monkeypatch.setattr(live_test, "STOCKS", tmp_path / "STOCKS")
        (tmp_path / "STOCKS").write_text(json.dumps(stocks))
        return lists

    return save


def test_what_a_stock_cost_follows_its_trades():
    trades = pd.DataFrame([
        ["2027-01-04", "X", "A", 0, 500, 10.0], ["2027-01-04", "X", "B", 0, 500, 20.0],
        ["2027-04-01", "X", "A", 600, 450, 12.0], ["2027-04-01", "X", "B", 400, 0, 16.0], ["2027-04-01", "X", "C", 0, 450, 5.0]], columns=live_test.TRADE_COLUMNS)
    held, done = live_test.positions(trades, {"A": 1.1, "C": .9})
    assert held.at["A", "cost"] == pytest.approx(375) and held.at["A", "worth"] == pytest.approx(495) and held.at["A", "since"] == "2027-01-04"
    assert held.at["C", "gain"] == pytest.approx(-45) and set(held.index) == {"A", "C"}
    assert list(done["kind"]) == ["Buy", "Buy", "Even Out", "Sell", "Buy"] and done["gain"].dropna().tolist() == [-100]


def test_the_block_opens_the_page(made):
    made(29)
    text = _open()
    assert "2027 Live Test" in text and "See Holdings and Trades" in text and "This Quarter So Far" not in text
    assert "strategies?live=Cash%20on%20the%20Rise" in text and "strategies?live=Cash%20on%20the%20Rise" in basket_view.addresses()


def test_the_first_day_has_no_result_yet(made):
    made(1)
    text = _open()
    assert "The first result comes after the next trading day" in text and "are ahead of" not in text
    assert not any("live=" in address for address in basket_view.addresses())
    assert "Return a Year, Trades and Checks" in _open(live=ONE)  # its page isn't there yet, so the first one shows


def test_every_strategy_has_its_page(made):
    made(29)
    for name in PRESETS:
        text = _open(live=name)
        assert f">{shown_name(name)}<" in text and "Biggest Fall So Far" in text and "The Rules of the Test" in text and not re.search(r"\bnan\b", text), name


def test_the_full_lists_are_for_members(made, monkeypatch):
    held = made(29).set_index("name").at[ONE, "tickers"].split()
    links = lambda: set(re.findall(r'stock\?stock=([^"&]+)', _open(live=ONE)))
    with_page = lambda some: set(some) & set(live_test_page._names().index)  # a second share class, such as FOX, has none and stands there without a link
    assert links() == with_page(held) and all(f">{ticker}<" in _open(live=ONE) for ticker in held)
    monkeypatch.setattr(members, "_shown", lambda: (False, True))
    assert links() == with_page(held[: live_test_page.FIRST])  # the first by its rule, not those that gained the most
    assert "See Every Trade" in _open(live=ONE)


def test_a_company_links_to_its_page_only_if_it_has_one():
    names = pd.Series({"M&M": "Some Company"})
    assert 'href="stock?stock=M%26M"' in live_test_page._company("M&M", names) and "href" not in live_test_page._company("GOOG", names)
