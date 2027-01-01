"""Insights: one finding for each page, for the menu and the front page."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import insights
import insights_view
import top_bar

PRIVATE = {"Company Fears"}  # its file isn't in the repository


def test_every_page_has_a_finding():
    found = insights.everything()
    assert {item.page for item in top_bar.MENU[top_bar.INSIGHTS]} <= set(insights.FINDERS)
    assert set(insights.FINDERS) - set(found) <= PRIVATE
    for page, one in found.items():
        assert one.line.count("**") == 2 and len(one.line) <= 86 and len(one.title) <= 62, page  # two lines in the menu
        assert one.rows and "nan" not in str(one).lower(), page
        assert "$" not in one.line.replace("\\$", ""), page  # a label would take it for mathematics


def test_the_figures_are_those_of_the_pages():
    found = insights.everything()
    shares = found["Share Dilution Risk"]
    assert shares.rows[-1].value in shares.title and shares.rows[-1].tone == "down"
    industry = found["Industry Sales"]
    assert industry.rows[-1].value in industry.title and industry.rows[0].value in industry.text and industry.rows[0].value in industry.line
    offers = found["Companies Being Bought"]
    assert insights.lead(found) == "Companies Being Bought" and 1 <= len(offers.rows) <= 3


def test_the_finding_on_funds_speaks_of_no_grades():
    assert "grade" not in str(insights.everything()["Fund Reports"]).lower()


def test_half_is_rounded_up_as_in_the_browser():
    assert [insights._whole(value) for value in (18.5, 7.4, 55.6)] == ["19", "7", "56"]


def test_a_finding_that_fails_leaves_the_others(monkeypatch):
    insights._all.cache_clear()
    monkeypatch.setitem(insights.FINDERS, "Industry Sales", lambda: 1 / 0)
    found = insights.everything()
    insights._all.cache_clear()
    assert "Industry Sales" not in found and "Share Dilution Risk" in found


def test_words_are_escaped_and_a_bar_never_passes_its_end():
    rows = (insights.Row("A <b>", "$85", 85), insights.Row("B", "$40", 40, "down"))
    drawn = insights_view.rows_html(rows, 100)
    assert "A &lt;b&gt;" in drawn and "--w: 85.0%" in drawn and "--w: 40.0%" in drawn
