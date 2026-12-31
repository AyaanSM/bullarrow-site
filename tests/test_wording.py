"""Checks that titles and labels have a capital on every main word, and that names saved before that still work."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import filings_engine as filings
import forensic_checks as forensic
import funds_view
import indian_market_view
import market_feed
import market_today
import markets_view
import portfolio_book as book
import scan_engine as scans
import scan_library as library
import screener_view
import settings
import top_bar
import wording


@pytest.mark.parametrize("old, new", [
    ("Sales growth", "Sales Growth"), ("Return on equity", "Return on Equity"), ("What to watch", "What to Watch"), ("10-year Treasury yield", "10-Year Treasury Yield"),
    ("Fear gauge (VIX)", "Fear Gauge (VIX)"), ("iShares funds", "iShares Funds"), ("Jobs report: a rate", "Jobs Report: A Rate"), ("P/E next year", "P/E Next Year"),
    ("Debt called in early", "Debt Called In Early"), ("Sign in or create a free account", "Sign In or Create a Free Account"), ("Profit isn't turning into cash", "Profit Isn't Turning into Cash"),
    ("5y return", "5y Return"), ("Numbers to go on", "Numbers to Go On"), ("Profitable, but spending more", "Profitable, but Spending More"), ("", ""),
])
def test_main_words_get_a_capital(old, new):
    assert wording.title(old) == wording.title(new) == new


def test_labels_follow_the_rule():
    labels = [*scans.FIELDS, *library.KINDS, *settings.PRESETS, *settings.KINDS, *filings.TOPICS, *book.KINDS, *funds_view.KINDS]
    labels += [scan.name for scan in library.SCANS.values()] + [check.title for check in forensic.CHECKS.values()]
    labels += [item.name for item in top_bar.ITEMS]
    labels += [*markets_view.VIEWS, *(part for view in markets_view.VIEWS.values() for part in view.parts), *indian_market_view.VIEWS, *(part for view in indian_market_view.VIEWS.values() for part in view.parts), *screener_view.VIEWS, *market_today.LISTS]
    assert {label: wording.title(label) for label in labels if wording.title(label) != label} == {}


def test_cells_with_several_names():
    column = pd.Series(["Investor update; New debt", "", None])
    assert wording.titles(column, "; ").tolist()[:2] == ["Investor Update; New Debt", ""]


def test_screens_saved_with_small_letters_show_today_s_names():
    old = "Return on equity > 15 AND 1-year return vs SPY > 0 AND (p/e < 20 OR roe > 1)"
    assert scans.with_names(old) == "Return on Equity > 15 AND 1-Year Return vs SPY > 0 AND (P/E < 20 OR ROE > 1)"
    assert scans.with_names("no metric in here >") == "no metric in here >"
    assert all(scans.with_names(scan.query) == scan.query for scan in library.SCANS.values())


def test_holdings_saved_with_small_letters_keep_their_kind():
    lot = {"ticker": "HOUSE", "shares": 1, "price": 5, "name": "House", "kind": "Real estate"}
    assert book.clean_lots([lot])[0]["kind"] == "Real Estate"


def test_snapshots_taken_before_the_change():
    snapshot = {name: [] for name in market_feed.NEEDED} | {
        "stocks": [{"ticker": "A"}], "indexes": [{"name": "Small companies"}], "others": [{"name": "US dollar index"}], "events": [{"name": "Consumer sentiment"}],
    }
    read = market_feed.unpack(market_feed.pack(snapshot))
    assert [read[part][0]["name"] for part in ("indexes", "others", "events")] == ["Small Companies", "US Dollar Index", "Consumer Sentiment"]
