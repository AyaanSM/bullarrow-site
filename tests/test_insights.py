"""Insights: one finding for each page, for the menu and the front page."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_signs_view
import insights
import insights_view
import top_bar

PRIVATE = {"Company Fears"}  # its file isn't in the repository


def test_every_page_has_a_finding():
    found = insights.everything()
    assert {item.page for item in top_bar.MENU[top_bar.INSIGHTS]} <= set(insights.FINDERS)
    assert set(insights.FINDERS) - set(found) <= PRIVATE
    for page, one in found.items():
        assert len(one.title) <= 62, page
        assert one.rows and "nan" not in str(one).lower(), page


def test_the_figures_are_those_of_the_pages():
    found = insights.everything()
    shares = found["Share Dilution Risk"]
    assert shares.rows[-1].value in shares.title and shares.rows[-1].tone == "down"
    industry = found["Industry Sales"]
    assert industry.rows[-1].value in industry.title and industry.rows[0].value in industry.text
    offers = found["Companies Being Bought"]
    assert insights.lead(found) == "Companies Being Bought" and 1 <= len(offers.rows) <= 3


def test_industries_counts_the_newest_quarters_as_its_page_does(monkeypatch):
    def again(found, *_):
        truckers = found["industries"]["Truckers"]
        counted = truckers | {"n": [*truckers["n"][:-1], 1000], "grew": [*truckers["grew"][:-1], 1000]}
        return found | {"industries": {"Truckers": counted}}

    monkeypatch.setattr(company_signs_view.data, "industry_rows", lambda: "the private file")
    monkeypatch.setattr(company_signs_view.industry_sales, "longer", again)
    found = insights.industries()
    assert found.rows[-1].value == "100%" and "1000 of 1000" in found.text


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
