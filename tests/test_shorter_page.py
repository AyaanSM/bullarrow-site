"""The short forms that keep a stock's page short on a phone, and that nothing is lost behind them."""

import html
import re
import types

import pandas as pd

import moat_checks
import stock_lines


def _found(past=None):
    checks = [types.SimpleNamespace(title="Keeps a Lot", passed=True), types.SimpleNamespace(title="Tough in Bad Years", passed=False), types.SimpleNamespace(title="Turns Into Cash", passed=None)]
    return types.SimpleNamespace(checks=checks, passed=1, known=2, past=past)


def _text(page):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", page)).strip()


def test_moat_names_every_check_with_its_result():
    said = _text(html.unescape(stock_lines.moat(_found(), ["Cost Advantage"])))
    assert said == "Could Protect It Cost Advantage Keeps a Lot Passed Tough in Bad Years Not Passed Turns Into Cash Can't Tell"
    assert "Could Protect It" not in stock_lines.moat(_found(), [])


def test_moat_that_passed_everything_needs_no_list():
    passed = types.SimpleNamespace(checks=[types.SimpleNamespace(title="Keeps a Lot", passed=True)] * 6, passed=6, known=6, past=None)
    assert stock_lines.moat(passed, []) == "" and "Keeps a Lot" not in stock_lines.moat(passed, ["Brands"])


def test_moat_says_what_happened_to_such_companies():
    past = {"said": "all six", "strong": 60, "against": "two or fewer", "other": 21}
    assert moat_checks.summary(_found(past)) == "Passes 1 of 2 checks. Of 100 companies that passed all six, 60 earned at least as much five years later, without a loss on the way. Of 100 that passed two or fewer, it was 21. A sign of a moat, not proof."
    assert moat_checks.summary(_found()) == "Passes 1 of 2 checks. A sign of a moat, not proof."


def test_newest_documents_are_the_newest_of_each_kind(monkeypatch):
    import company_page

    filings = pd.DataFrame({"ticker": ["A", "A", "B"], "form": ["8-K", "8-K", "8-K"], "topic": ["Old", "Quarterly Results", "Other"], "filed": ["2026-01-02", "2026-11-02", "2026-12-01"], "url": ["", "", ""]})
    reports = pd.DataFrame({"kind": ["annual", "annual", "quarterly"], "filed": ["2025-11-01", "2026-02-20", "2026-08-01"], "period": ["2024-09-28", "2026-01-03", "2026-06-27"], "url": ["", "", ""]})
    monkeypatch.setattr(company_page.data, "load", lambda name: filings)
    assert company_page.newest_documents("A", reports) == [("Announcement", "Quarterly Results", "Nov 2, 2026"), ("Annual Report", "Fiscal Year 2025", "Feb 20, 2026"), ("Quarterly Report", "Quarter to Jun 2026", "Aug 1, 2026")]
    assert company_page.newest_documents("C", reports.iloc[:0]) == []
