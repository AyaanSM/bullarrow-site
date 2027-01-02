"""What the browser gets for the overview of Portfolio and Watchlist, my_stocks_view.py."""

import re
from pathlib import Path

import pandas as pd
import pytest

import my_stocks_view as mine

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name, ticker, said", [("JELD-WEN Holding, Inc.", "JELD", "JELD-WEN"), ("Apple Inc.", "AAPL", "Apple"), ("", "ZZZZ", "ZZZZ")])
def test_names_are_short(name, ticker, said):
    assert mine._name(name, ticker) == said


def test_who_moved_it_has_the_largest_loss_first():
    table = pd.DataFrame({"gain": [50.0, -200.0, 0.2, None]}, index=["AAA", "BBB", "CCC", "DDD"])
    page = mine.moved_html(table, {}, lambda value, sign=False: f"{value:+,.2f}")
    assert re.findall(r"<span>(\w+)</span>", page) == ["BBB", "AAA"] and "-200" in page and "100.0%" in page
    assert mine.moved_html(table.iloc[2:], {}, str) == ""


def test_a_reason_in_own_words_cant_be_checked(monkeypatch):
    monkeypatch.setattr(mine.data, "yearly_figures", lambda: pd.DataFrame({"ticker": []}))
    monkeypatch.setattr(mine.data, "_today", lambda: pd.Timestamp("2027-01-02"))
    assert mine.reasons_of(["AAA"], {"AAA": {"why": mine.own_reasons.OTHER, "said": "I like it"}, "BBB": {"why": "profit"}}, {}) == {"AAA": ("“I like it”", "?")}


def test_a_stock_is_never_called_better_without_an_answer():
    script = (ROOT / "visitor_tools/my_stocks.js").read_text()
    assert "stateOf" in script and "Nothing Found" in script
    assert not re.search(r"\b(buy|sell) (now|this|it)\b", script, re.I)


def test_india_keeps_its_pages(monkeypatch):
    monkeypatch.setattr(mine, "IS_ON", True)
    for country, on in ((mine.countries.US, True), (mine.countries.INDIA, False)):
        monkeypatch.setattr(mine.country_choice, "current", lambda country=country: country)
        assert mine.is_on() is on
