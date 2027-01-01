"""Headlines have to be about the company on whose page they stand, and its competitors have to do the same kind of business."""

import pandas as pd
import pytest

import company_news as news
import compare_view

FINDER = news.Finder({"AAPL": "Apple Inc.", "MU": "Micron Technology, Inc.", "NVDA": "Nvidia Corporation", "KNTK": "Kinetik Holdings Inc.", "TRGP": "Targa Resources Corp.", "MA": "Mastercard Incorporated",
                      "SBUX": "Starbucks Corporation", "UNF": "UniFirst Corporation", "CTAS": "Cintas Corporation"})


@pytest.mark.parametrize("title, ticker, fits", [
    ("Micron Technology stock: Why did shares surge over 7.5% after $8.5 billion Apple deal?", "AAPL", False),
    ("Micron Technology stock: Why did shares surge over 7.5% after $8.5 billion Apple deal?", "MU", True),
    ("Micron's Apple deal is the latest in a string of wins. Now the big test", "AAPL", False),
    ("US markets today: Micron shares rise on Apple deal; Nvidia rises after Wall Street rebound", "NVDA", False),
    ("Targa Resources To Acquire Kinetik In $13.3 Bln Cash-And-Stock Deal", "KNTK", True),
    ("Cintas Vows To Defend UniFirst Acquisition Deal", "UNF", True),
    ("Starbucks Sues Mastercard Over Swipe Fees", "MA", True),
    ("Micron and Nvidia shares fall after results", "NVDA", True),
    ("Apple stock is not cheap", "AAPL", True),
])
def test_a_headline_belongs_to_the_company_it_is_about(title, ticker, fits):
    assert ticker in FINDER.find(title) and FINDER.is_subject(title, ticker) is fits


def test_saved_headlines_about_others_go_too():
    now = 1_800_000_000
    item = lambda title: {"title": title, "publisher": "CNBC", "link": "https://x", "time": now - 60}
    kept = news.add({"AAPL": [item("Micron shares rise on Apple deal"), item("Apple stock is not cheap this year")]}, [], FINDER, now)
    assert [one["title"] for one in kept["AAPL"]] == ["Apple stock is not cheap this year"]


def test_curiosities_fill_no_gap_beside_real_news():
    item = lambda title: {"title": title, "publisher": "CNBC", "link": "https://x", "time": 1}
    real, odd = item("Apple stock is not cheap this year"), item("Trump Accounts Top Apple's App Store")
    assert news.telling([odd, real]) == [real] and news.telling([odd]) == [odd]


def test_what_a_company_makes_counts_beside_its_size(monkeypatch):
    names = {"PLUG": "Plug", "FUEL": "Fuel", "BATT": "Batteries", "WIRE": "Wires", "LAMP": "Lamps"}
    table = pd.DataFrame({"company": names.values(), "sector": "Industrials", "industry": "Electrical", "marketCap": [1.5e9, 5e8, 1.6e9, 1.4e9, 1.3e9]}, index=list(names))
    monkeypatch.setattr(compare_view, "_described", lambda *key: {"PLUG": {"hydrogen": 9, "electric": 1}, "FUEL": {"hydrogen": 9}, "BATT": {"electric": 1, "alkaline": 9}})
    assert compare_view.closest_peers(table, "PLUG", 2)[0] == "FUEL"
    monkeypatch.setattr(compare_view, "_described", lambda *key: {})
    assert compare_view.closest_peers(table, "PLUG", 2) == ["BATT", "WIRE"]
