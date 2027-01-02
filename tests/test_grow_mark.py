"""The label on the parts that will be paid later. Its words are a promise to visitors."""

import re
from pathlib import Path

import blocks
import years_view

ROOT = Path(__file__).resolve().parent.parent


def test_each_mark_says_what_becomes_paid_and_what_stays_free():
    for part, (what, free) in blocks.GROWS.items():
        mark = blocks.grow_mark(part)
        assert what in mark and free in mark and "we will tell you before that changes" in mark and "BullArrow Pro · Free for Now" in mark
    tool = blocks.grow_mark("shares", blocks.TOOL_MARK)
    assert "<summary>BullArrow Pro</summary>" in tool and "For now it is free for everybody" in tool


def test_only_the_parts_of_the_plan_carry_it():
    used = [found for file in ROOT.glob("*.py") for found in re.findall(r'(?:grows=|grow_mark\()"(\w+)"', file.read_text())]
    assert sorted(used) == ["bosses", "fears", "funds", "growth", "history", "industries", "loans", "offers", "past", "past", "shares", "years"]


def test_the_promised_downloads_are_the_ones_we_count():
    a_month = re.search(r"A_MONTH = (\d+)", (ROOT / "fast_site" / "tables.js").read_text())[1]
    assert f"{a_month} Excel tables a month" in blocks.GROWS["history"][1]


def test_what_must_reach_everybody_carries_no_mark():
    """Warnings, our record of hits and misses, and pages that rest on prices we may not sell."""
    for page in ("what_next_view.py", "outlooks_view.py", "option_activity_view.py", "portfolio_view.py", "screener_view.py"):
        assert "grows=" not in (ROOT / page).read_text() and "grow_mark" not in (ROOT / page).read_text(), page


def test_the_promised_companies_side_by_side_are_as_many_as_fit():
    assert years_view.MOST == 6 and "Up to six companies" in blocks.GROWS["years"][1]
