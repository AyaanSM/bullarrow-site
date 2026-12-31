import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import their_moves_view as theirs

NAMES = pd.Series({"AAA": "Aaa, Inc.", "BBB": "Bbb Corporation"})
QUARTERS = pd.DataFrame({"investor": ["buffett", "druckenmiller", "ackman"], "quarter": "2026-09-30", "positions": [20, 50, 4000]})


def _holding(investor, ticker, shares, before, kind="stock"):
    return {"investor": investor, "ticker": ticker, "name": ticker, "kind": kind, "shares": shares, "value": shares * 1e6, "sharesBefore": before, "valueBefore": before * 1e6, "weight": 0.1}


HOLDINGS = pd.DataFrame([
    _holding("buffett", "AAA", 10.0, 0.0, theirs.smart.STOCK), _holding("druckenmiller", "AAA", 0.0, 4.0, theirs.smart.STOCK),
    _holding("ackman", "AAA", 99.0, 1.0, theirs.smart.STOCK), _holding("buffett", "XXX", 1.0, 1.0, theirs.smart.STOCK),
])


def test_a_row_says_who_owns_and_who_moved_most():
    rows = theirs.american_rows(HOLDINGS, QUARTERS, NAMES)
    assert list(rows) == ["AAA"]  # not what we have no page for
    text = " ".join(re.sub(r"<[^>]+>", " ", rows["AAA"]).split())
    assert text == "AAA Aaa 1 Owns It 1 Bought , 1 Sold Warren Buffett bought $10.0M as a new stake, Stanley Druckenmiller sold all $4.0M"
    assert 'data-by="buffett"' in rows["AAA"]  # neither who sold out nor who owns thousands of stocks


def test_only_the_visitors_stocks_are_written():
    assert theirs.american_rows(HOLDINGS, QUARTERS, NAMES, ["BBB"]) == {}


def test_a_stake_without_a_size():
    table = pd.DataFrame({"investor": ["kedia"], "ticker": ["AAA"], "stake": [float("nan")], "action": ["New"], "quarter": ["2026-09-30"]})
    assert "Reported Sep 2026" in theirs.indian_rows(table, NAMES)["AAA"] and "nan" not in theirs.indian_rows(table, NAMES)["AAA"]


def test_a_stored_list_can_hold_anything(monkeypatch):
    for saved in ({"lots": [{"ticker": "NVDA"}, {"ticker": 5}, "x"]}, {"lots": "NVDA"}, ["NVDA"], None):
        monkeypatch.setattr(theirs.browser_store, "read", lambda name, default: saved if name == "portfolio" else ["NVDA", "KO", None])
        assert theirs.own_tickers() == ["NVDA", "KO"]
