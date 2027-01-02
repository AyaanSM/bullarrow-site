"""Puts one written story on Home, where it is kept for good (story_record.py). Run by publish-story.yml after the owner's yes.

    python publish_story.py story.json          checks it and saves it
    python publish_story.py story.json --try    checks it only
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd

import landing_view
import story_covers
import story_record
import story_sheet
from home_stories import Story

KNOWN = {"id", "country", "day", "dated", "by", "story", "sources", "applies", "chart", "limits", "tickers", "cover"}  # dated is only for the writer
DRAWN = {"type", "title", "names", "texts", "sizes", "colors", "unit", "means", "events", "note", "total", "groups", "rest", "named", "rows", "values", "mark", "marked", "end", "now", "aim", "ends", "part", "up", "leads"}
BY = ("daily", "news")  # what the market did that day, or any other story of the reporter


def fits(applies):
    """{"says": "Sales rose in {} of 15 years, profit in {}.", "of": {"14 7": "WMT ..."}, "without": what stands beside a company that isn't there,
    "ask": the question above it, if it isn't landing_view.ASK}.

    The words before each group of tickers fill the gaps in "says"."""
    texts = [applies["says"], applies["without"], *applies["of"], *applies["of"].values(), applies.get("ask", landing_view.ASK)]
    return applies["of"] and all(texts) and not any(mark in text for text in texts for mark in '<>"') and all(len(group.split()) == applies["says"].count("{}") for group in applies["of"])


def may_be_used(chart, written):
    """{"title": what the chart shows, for somebody who hasn't read the story, "about": who was counted, when, and what it doesn't prove, "from": the official source}.

    Others may copy such a chart (terms_view.py), so all of its figures have to come from official sources that allow it, such as reports to
    the SEC or the Fed. Prices from Yahoo aren't ours to give away: a story that uses any of them can't have it, and neither can a drawing of a price."""
    texts = [chart.get(name) for name in ("title", "about", "from")]
    return (
        set(chart) == {"title", "about", "from"} and all(texts) and not any(mark in text for text in texts for mark in "<>")
        and written["by"] != "daily" and written["story"]["drawing"]["type"] not in ("line", "ruler") and not any("yahoo" in one["name"].lower() for one in written["sources"])
    )


def entry_of(written, now):
    """The entry for the record. Raises a ValueError that says what is wrong with the story."""
    story, sources = Story(**written["story"]), written["sources"]
    if written["country"] not in ("us", "in") or written["by"] not in BY or story.kind != "written":
        raise ValueError("The country, by or kind isn't known")
    if not (story.label and story.title and story.text) or any(mark in story.title + story.text for mark in "<>"):
        raise ValueError("A text is missing, or has a tag in it")
    if story.drawing.get("type") not in landing_view.DRAWINGS:
        raise ValueError(f"Home can't draw {story.drawing.get('type')}")
    if not sources or any(not one["name"] or one["link"] and not one["link"].startswith("https://") for one in sources):
        raise ValueError("Each source needs a name, and a safe link or none")
    if wrong := story_sheet.wrong_with(written):
        raise ValueError(wrong)
    if unknown := written.keys() - KNOWN or written["story"]["drawing"].keys() - DRAWN:
        raise ValueError(f"Nothing shows this: {', '.join(sorted(unknown))}")
    applies = written.get("applies")
    if applies and not fits(applies):
        raise ValueError("What the story says of each company is incomplete, or has a tag in it")
    chart = written.get("chart")
    if chart and not may_be_used(chart, written):
        raise ValueError("The chart's own words are incomplete, or it isn't one that others may use")
    cover = written.get("cover")
    if cover and not story_covers.fits(cover):
        raise ValueError("The large picture is incomplete, or its kind isn't known")
    day = pd.Timestamp(written["day"])
    if not written["id"].startswith("20") or day > pd.Timestamp(now, unit="s"):
        raise ValueError("The id begins with the day, which can't be in the future")
    return story_record.entry(story, written["country"], now, day, written["by"], key=written["id"], sources=sources, applies=applies, chart=chart, limits=written.get("limits"), tickers=written.get("tickers"), cover=cover)


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("file", type=Path)
    ask.add_argument("--try", dest="only_try", action="store_true")
    asked = ask.parse_args()
    entry = entry_of(json.loads(asked.file.read_text(encoding="utf-8")), int(time.time()))
    if asked.only_try:
        print(f"Ready: {entry['id']}")
        return
    new = story_record.save("written", [entry])
    print(f"Saved: {entry['id']}" if new else f"Already there, and not changed: {entry['id']}")


if __name__ == "__main__":
    main()
