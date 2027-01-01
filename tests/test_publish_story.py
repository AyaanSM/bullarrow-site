"""Run with: python -m pytest"""

import pytest

import publish_story

NOW = 1798510000  # December 29, 2026
STORY = {
    "id": "2026-12-29-one-in-a-thousand", "country": "us", "day": "2026-12-28", "by": "news",
    "story": {"kind": "written", "label": "One in a Thousand", "title": "Only One Never Had a Down Year", "text": "First.\n\nSecond.", "ticker": "ORLY", "link": "", "link_text": "", "choices": [],
              "drawing": {"type": "dots", "title": "Each Dot Is One Company", "unit": "1,240 companies", "means": "Only one raised both.", "total": 1240, "groups": [["Both rose", 1]], "rest": "Everyone else"}},
    "sources": [{"name": "Yearly reports to the SEC", "link": "https://www.sec.gov/search-filings"}],
}


def test_a_good_story_becomes_an_entry():
    entry = publish_story.entry_of(STORY, NOW)
    assert entry["id"] == STORY["id"] and entry["settled"] and entry["day"] == "2026-12-28" and entry["sources"] == STORY["sources"]
    assert publish_story.story_record.unpack(publish_story.story_record.pack([entry]))[0]["story"]["text"] == "First.\n\nSecond."


@pytest.mark.parametrize("wrong", [
    {"country": "uk"}, {"by": "close"}, {"day": "2027-01-04"}, {"id": "no-day"}, {"sources": []}, {"sources": [{"name": "x", "link": "http://x.com"}]},
    {"story": STORY["story"] | {"drawing": {"type": "cake"}}}, {"story": STORY["story"] | {"text": "<b>First.</b>"}}, {"story": STORY["story"] | {"title": ""}},
])
def test_a_story_with_a_fault_is_refused(wrong):
    with pytest.raises(ValueError):
        publish_story.entry_of(STORY | wrong, NOW)


CHART = {"title": "Only One of 1,240", "about": "Every year from 2011 to 2025.", "from": "yearly reports to the SEC"}


def test_others_may_use_a_chart_made_from_official_figures():
    entry = publish_story.entry_of(STORY | {"chart": CHART}, NOW)
    assert entry["chart"] == CHART and "chart" not in publish_story.entry_of(STORY, NOW)
    # The words can come after the story, which stays as it is
    before = publish_story.entry_of(STORY, NOW - 9)
    assert publish_story.story_record.joined([before], [entry]) == [before | {"chart": CHART}]


@pytest.mark.parametrize("wrong", [
    {"chart": CHART | {"from": ""}}, {"chart": {"title": "Only"}}, {"chart": CHART | {"title": "<b>One</b>"}}, {"by": "daily"},
    {"sources": [*STORY["sources"], {"name": "Closing prices (Yahoo Finance)", "link": ""}]},
    {"story": STORY["story"] | {"drawing": {"type": "line", "values": [1, 2]}}},
])
def test_nobody_else_may_use_a_chart_with_prices_or_without_its_source(wrong):
    with pytest.raises(ValueError, match="chart"):
        publish_story.entry_of(STORY | {"chart": CHART} | wrong, NOW)


def test_only_such_a_chart_has_the_button():
    import landing_view
    shown = lambda one: landing_view.page_html(one, "")
    with_it, without = shown(publish_story.entry_of(STORY | {"chart": CHART}, NOW)), shown(publish_story.entry_of(STORY, NOW))
    assert "Use This Chart" in with_it and "bullarrow.com/stories?story=2026-12-29-one-in-a-thousand" in with_it and "data-use" not in without and "data-send" in without
