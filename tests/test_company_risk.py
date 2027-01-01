"""Checks the risk reports on Risk Monitor. No network needed, and not the private file either."""

import json

import pandas as pd
import pytest

import company_risk as risk
import company_risk_view as view
from look import LIGHT as COLORS

TODAY = "2026-12-30"


def record(events=(), cash=(("2025-12-31", 5e8),), **more):
    return {"checked": True, "events": [list(event) for event in events], "lender": False, "cash": [list(year) for year in cash], "report": "0001-26-000001", "cik": 7,
            "due": {"end": "2025-12-31", "years": [2e8, 0.0, None, 1e8, 0.0], "later": 3e8, "covers": 5, "report": float("nan"), "cash": 1e9}, **more}


WARNED = [("2026-09-01", "debt", "https://www.sec.gov/d")]
LOST = [("2024-12-31", 1e6), ("2025-12-31", -2e6)]
COUNTED = {number: risk.Group(number, *numbers) for number, numbers in enumerate([(1000, 900, 8, .005, .01), (500, 400, 14, .02, .04), (200, 150, 18, .07, .12), (300, 200, 57, .16, .22)])}


GOOD, LATE = [("2025-12-31", 1)], [("2026-09-01", "late", "u")]


@pytest.mark.parametrize("events, cash, group", [
    ((), GOOD, 0), ((), LOST, 1), (LATE, GOOD, 1), (LATE, LOST, 2), (WARNED, GOOD, 3), (WARNED, LOST, 3),
    ([("2025-12-01", "debt", "u")], GOOD, 0),  # over a year ago
    ([("2026-09-01", "layoffs", "u")], GOOD, 0),  # not a serious one
    ([("2020-01-01", "bankrupt", "u")], LOST, None),
])
def test_the_group(events, cash, group):
    assert risk.group_of(record(events, cash), TODAY) == group


def test_nothing_is_said_about_what_is_not_known():
    assert risk.group_of(record(checked=False), TODAY) is None and risk.group_of(record(lender=True), TODAY) is None and risk.group_of(record(cash=()), TODAY) is None
    assert risk.group_of(record(cash=[("2024-12-31", 1)]), TODAY) is None, "that yearly report is too old"


def test_the_report():
    says = view.report_html("X", "Weak &amp; Wide", (COUNTED, 900, {"X": record(WARNED, LOST)}, TODAY), COLORS)
    assert "1 Serious Warning<" in says and "19 went bankrupt within two years. 81 did not." in says and "https://www.sec.gov/d" in says and "Weak &amp; Wide" in says
    assert "2,000 cases from 900 US companies" in says and "nan" not in says.lower().replace("finan", "")
    calm = view.report_html("X", "Fine", (COUNTED, 900, {"X": record()}, TODAY), COLORS)
    assert "No Serious Warning" in calm and "fewer than 1 went bankrupt" in calm
    assert "Not Fully Checked" in view.report_html("X", "New", (COUNTED, 900, {"X": record(checked=False)}, TODAY), COLORS)


def test_newer_warnings_and_bankruptcies_are_added(monkeypatch, tmp_path):
    assert view.load() is None or view.FILE.exists()
    monkeypatch.setattr(view, "FILE", tmp_path / "risk.json")
    assert view.load() is None, "the page then answers as before"
    monkeypatch.setattr(view, "NEWEST", tmp_path / "warnings.csv")
    monkeypatch.setattr(view, "CHECKS", tmp_path / "checks.csv")
    view.FILE.write_text(json.dumps({"day": "2026-12-01", "counted": [list(group) for group in COUNTED.values()], "companiesCounted": 900, "companies": {"A": record(), "B": record()}}))
    view.NEWEST.write_text("ticker,filed,sign,large,url\nA,2026-12-20,debt,0,https://www.sec.gov/new\nA,2026-11-20,late,0,https://www.sec.gov/old\nZ,2026-12-20,debt,0,z\n")
    view.CHECKS.write_text("ticker,note,url\nA,,\nB,bankruptcy,https://www.sec.gov/b\n")
    counted, companies, records, today = view.load()
    assert records["A"]["events"] == [["2026-12-20", "debt", "https://www.sec.gov/new"]] and records["B"]["events"] == [["", "bankrupt", "https://www.sec.gov/b"]]
    says = view.report_html("B", "Broke", (counted, companies, records, TODAY), COLORS)
    assert "It reported a bankruptcy <a" in says and "Not Compared With Others" in says
