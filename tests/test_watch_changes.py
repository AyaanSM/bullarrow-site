import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import option_activity as options
import watch_changes as changes

TODAY = pd.Timestamp("2026-12-26")
SUMMARY = pd.DataFrame({"status": ["checked", "partial", "checked", "unavailable"], "flags": [0, 2, 1, 0], "filed": ["2026-12-16", "2026-12-08", "2026-12-08", "2026-12-20"]}, index=["A", "B", "C", "D"])
FLAGS = pd.DataFrame({"ticker": ["B", "B", "C"], "since": ["2026-09-08", np.nan, "2026-12-08"]})


def test_reports_say_what_the_checks_found():
    found = changes.reports(SUMMARY, FLAGS, ["A", "B", "C", "D", "X"], TODAY)
    assert found[["ticker", "text"]].values.tolist() == [["A", "New report, no warning signs found"], ["B", "New report, 2 earlier warning signs still there"]]
    assert changes.reports(SUMMARY, FLAGS, ["A"], TODAY + pd.Timedelta(days=60)).empty


def contract(ticker, kind, volume, price):
    return [{"ticker": ticker, "kind": kind, "volume": volume, "price": price}.get(name) for name in options.COLUMNS]


def test_only_the_busiest_option_day_counts():
    sessions = [
        {"day": "2026-12-23", "rows": [contract("A", "Call", 10_000, 12.0), contract("B", "Put", 100, 1.0)]},
        {"day": "2026-12-18", "rows": [contract("A", "Call", 30_000, 10.0), contract("A", "Put", 10_000, 10.0), contract("Z", "Put", 90_000, 10.0)]},
    ]
    found = changes.busy_options(sessions, ["A", "B"], lambda amount: f"${amount / 1e6:.0f}M")
    assert found.values.tolist() == [[pd.Timestamp("2026-12-18"), "A", "$40M of unusual options traded in one day, 75% of it calls"]]


def test_next_results_only_when_they_are_near():
    row = {"daysToResults": 5, "nextEarnings": "2026-12-31", "nextEarningsIsEstimate": True}
    assert changes.next_results(row) == "Reports on December 31, expected"
    assert changes.next_results(row | {"nextEarningsIsEstimate": False}) == "Reports on December 31"
    assert changes.next_results(row | {"daysToResults": 40}) == changes.next_results(row | {"daysToResults": np.nan}) == ""


def test_lines_come_newest_first_and_once():
    lines = pd.DataFrame({"day": pd.to_datetime(["2026-12-01", "2026-12-09"]), "ticker": "A", "text": ["Old", "New"]})
    assert changes.merged(lines, lines.head(1), lines.iloc[:0])["text"].tolist() == ["New", "Old"]
    assert changes.merged().empty


@pytest.mark.parametrize("last, at", [("2026-12-22T15:00Z", 0), ("2026-12-22T22:00Z", 1), ("2026-12-27T08:00Z", 2), ("2026-12-01T08:00Z", -1)])
def test_a_visit_during_the_day_has_not_seen_that_day_s_close(last, at):
    code = (ROOT / "visitor_tools" / "watch.js").read_text().split("const seenAt = ")[1].split("\n  };")[0] + "\n}"
    closes = [["2026-12-21", 1], ["2026-12-22", 2], ["2026-12-24", 3]]
    done = subprocess.run(["node", "-e", f"const seenAt = {code}; console.log(seenAt({json.dumps(closes)}, Date.parse('{last}'), 21))"], capture_output=True, text=True)
    assert done.stdout.strip() == str(at), done.stderr


def test_a_quiet_stock_says_how_far_it_is_from_its_high():
    prices = pd.DataFrame({"A": [100.0, 120.0, 90.0], "B": [1.0, 2.0, 3.0]})
    assert changes.below_high(prices, "A") == "25% below its highest close in a year."
    assert changes.below_high(prices, "B") == "At its highest close in a year." and changes.below_high(prices, "NONE") == ""


def test_the_watchlists_small_lines_have_their_colors():
    drawn, styles, look = ((ROOT / name).read_text() for name in ("visitor_tools/tools.js", "watchlist_view.py", "quick_look.py"))
    assert 'class="from"' in drawn and "'up' : 'dn'" in drawn
    for way in ("from", "up", "dn"):
        assert f".wo-line .{way} {{{{stroke:" in look and (f".wl-line .{way} {{{{stroke:" in styles or f".wl-line path.{way} {{{{stroke:" in styles), "without a style they can't be seen"
