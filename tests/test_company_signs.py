"""Industry Sales: the counts and the page that shows them."""

import re

import pytest
from streamlit.testing.v1 import AppTest

import company_signs as signs
import company_signs_view as view

FOUND = signs.table()


@pytest.mark.parametrize("name", ["all", *FOUND["industries"]])
def test_counts_fit_together(name):
    own = FOUND["all"] if name == "all" else FOUND["industries"][name]
    assert len(own["n"]) == len(own["grew"]) == len(own["middle"]) == len(FOUND["quarters"])
    assert all(0 <= some <= count for some, count in zip(own["grew"], own["n"]))
    for some, count, middle in zip(own["grew"], own["n"], own["middle"]):  # the middle company grew if more than half did
        assert abs(middle) < .11 or (middle > 0) == (some > count / 2) or some * 2 == count
    assert signs.shares(own)[-1] is not None and signs.shares(own)[-5] is not None


def test_the_industries_and_the_others_are_all():
    listed = sum(own["n"][-1] for own in FOUND["industries"].values())
    assert listed + FOUND["others"]["n"][-1] == FOUND["all"]["n"][-1]


def test_quarters_follow_each_other():
    numbers = [int(name[:4]) * 4 + int(name[-1]) for name in FOUND["quarters"]]
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))


def test_too_few_companies_show_nothing():
    assert signs.shares({"n": [9, 10], "grew": [9, 5]}) == [None, 50]
    assert view.path([None, 50, 100]) == "M500.0 50.0 L1000.0 0.0"


def test_only_changes_that_stand_out_have_a_color():
    assert [signs.color(change) for change in (60, 5, 4, 0, -4, -5)] == ["up", "up", "", "", "", "down"]


def test_the_list_runs_from_most_to_fewest():
    found = [signs.shares(own)[-1] for _, own in signs.by_share()]
    assert len(found) == len(FOUND["industries"]) and found == sorted(found, reverse=True) and sum("up" in own for _, own in signs.by_share()) == 8


def test_quarters_are_told_in_months():
    assert [signs.quarter("2026Q3"), signs.months("2026Q3"), signs.months("2025Q4")] == ["Jul–Sep 2026", "July to September 2026", "October to December 2025"]


@pytest.mark.parametrize("now, before, start", [(88, 28, "A year earlier most"), (27, 16, "Most of the industry is shrinking, though"), (30, 40, "Most of the industry is shrinking."), (50, 70, "About half"), (71, 78, "Most companies still grow, but fewer"), (100, 88, "Growth is broad"), (67, 67, "Most companies grow, but")])
def test_what_a_share_means(now, before, start):
    assert signs.meaning(now, before).startswith(start)


def test_the_page_shows_every_industry_and_no_advice():
    app = AppTest.from_string("import company_signs_view, look\ncompany_signs_view.draw_page(look.LIGHT)", default_timeout=60).run()
    assert not app.exception
    page = "\n".join(part.proto.body for part in app.get("html"))
    assert re.search(r"\d\d% of Companies Sold More", page)  # a point off where the private file is there: then the newest quarter is counted from the listed companies
    assert all(page.count(f"<b>{name}<small>") == 1 for name in FOUND["industries"])
    assert not re.search(r"\bQ[1-4]\b", page)  # months, not quarters by number
    assert not re.search(r"\bnan\b|None|[Yy]ou should|\bbuy\b", page)
