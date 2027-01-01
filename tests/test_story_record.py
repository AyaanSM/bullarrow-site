"""The record of every story that Home has shown (story_record.py)."""

import io
import json
import urllib.error

import pandas as pd
import pytest

import story_record as record
from home_stories import Story

DAY = pd.Timestamp("2026-12-28")
STORY = Story("move", "Big Move", "AAA is down 7% today.", "Text", "AAA", {"type": "line", "values": [1.5, 2.0], "end": "$2.00"}, "stock?stock=AAA", "Look Inside", (("AAA", "Triple A"),))


def made(title="AAA is down 7% today.", by="day", ticker="AAA", **more):
    return record.entry(STORY._replace(title=title, ticker=ticker), "us", 100, DAY, by, **more)


@pytest.fixture
def store(monkeypatch):
    """The files, by name."""
    files = {}

    def opened(address, *_):
        name = address.split("/")[-1]
        if name not in files:
            raise urllib.error.HTTPError(address, 404, "", {}, None)
        return io.BytesIO(files[name])

    monkeypatch.setattr(record.market_files, "open_file", opened)
    monkeypatch.setattr(record.market_files, "put", lambda path: files.update({path.name: path.read_bytes()}))
    monkeypatch.setattr(record, "_most", {})
    return files


def test_a_story_comes_back_as_it_was_shown(store):
    assert record.save("us", [made()]) == 1
    kept = record.read("us")[0]
    shown = record.story_of(kept)
    assert shown.title == STORY.title and shown.drawing == STORY.drawing and [tuple(one) for one in shown.choices] == list(STORY.choices)
    assert kept["id"] == "2026-12-28-move-AAA" and kept["added"] == 100


def test_the_text_settles_once_and_then_stays(store):
    record.save("us", [made(settled=False)])
    record.save("us", [made("AAA fell 5% on Monday.")])
    record.save("us", [made("Something else.")])
    kept, = record.read("us")
    assert kept["story"]["title"] == "AAA fell 5% on Monday." and kept["first"]["title"] == "AAA is down 7% today." and kept["added"] == 100


def test_the_stories_of_a_close_are_chosen_once(store):
    record.save("us", [made(by="close"), made(by="close", ticker="BBB")])
    assert record.save("us", [made(by="close", ticker="CCC"), made(by="day", ticker="DDD")]) == 1
    assert [one["story"]["ticker"] for one in record.read("us")] == ["AAA", "BBB", "DDD"]


def test_nothing_is_written_when_the_old_file_cannot_be_read(store, monkeypatch):
    record.save("us", [made(), made(ticker="BBB")])
    before = dict(store)
    store["stories_us.json.gz"] = b"broken"
    with pytest.raises(OSError):
        record.save("us", [made(ticker="CCC")])
    store.clear()  # gone, although this process has seen it
    with pytest.raises(RuntimeError):
        record.save("us", [made(ticker="CCC")])
    store.update(before)
    monkeypatch.setattr(record.market_files, "open_file", lambda *_: (_ for _ in ()).throw(urllib.error.HTTPError("", 503, "", {}, None)))
    with pytest.raises(urllib.error.HTTPError):
        record.save("us", [made(ticker="CCC")])
    assert store == before


def test_a_correction_shows_and_keeps_what_was_wrong():
    fix = [{"id": "2026-12-28-move-AAA", "at": "2026-12-29", "said": "It was 6%.", "title": "AAA is down 6% today."}]
    once = record.corrected([made(), made(ticker="BBB")], fix)
    assert once[0]["story"]["title"] == "AAA is down 6% today." and once[0]["first"]["title"] == STORY.title and once[0]["corrections"] == [{"at": "2026-12-29", "said": "It was 6%."}]
    assert record.corrected(once, fix) == once and once[1] == made(ticker="BBB")


def test_the_corrections_file_can_be_used():
    for one in json.loads(record.CORRECTIONS.read_text(encoding="utf-8")):
        assert {"id", "at", "said"} <= one.keys() <= {"id", "at", "said", "title", "text", "drawing", "words", "limits", "tickers", "sources"}


def test_a_correction_is_shown_under_the_story():
    import landing_view
    kept = record.entry(STORY, "us", 1, pd.Timestamp("2026-12-28"), "news", key="2026-0") | {"corrections": [{"at": "2026-12-29", "said": "It was <6%."}]}
    assert "<b>Corrected December 29.</b> It was &lt;6%." in landing_view.page_html(kept, "")


def test_a_change_of_words_stands_at_the_end_of_the_whole_story():
    import landing_view
    drawing = {"type": "dots", "title": "Each Dot Is One Company", "total": 100, "groups": [["Both", 1], ["Only sales", 5]], "rest": "Everyone else"}
    kept = record.entry(Story("written", "One", "Only one.", "First.\n\nSecond.", "", drawing), "us", 1, pd.Timestamp("2026-12-28"), "news", key="2026-1")
    one, = record.corrected([kept], [{"id": "2026-1", "at": "2026-12-29", "said": "Clearer <words>.", "words": True, "title": "Only A & B", "drawing": {"named": "A & B"}}])
    assert one["story"]["drawing"] == drawing | {"named": "A & B"} and one["first"]["title"] == "Only one." and "named" not in kept["story"]["drawing"]
    landing_view.APPLIES, before = lambda name, text: "/applies.json", landing_view.APPLIES
    try:
        shown = landing_view.page_html(one | {"applies": {"says": "{}", "without": "No.", "of": {"1": "KO"}, "ask": "Did Yours?"}}, "")
    finally:
        landing_view.APPLIES = before
    places = [shown.index(words) for words in (">Only A &amp; B</h1>", ">First.", "Second.", "<figure", ">A &amp; B</span>", "Changed December 29: Clearer &lt;words&gt;.", "data-send", "Did Yours?")]
    assert places == sorted(places) and "Corrected" not in shown


def test_a_written_story_has_a_page():
    import landing_view
    drawing = {"type": "dots", "title": "Each Dot Is One Company", "total": 1487, "groups": [["Both rose", 2], ["Only sales", 87]], "rest": "Everyone else"}
    story = Story("written", "One in a Thousand", "We checked 1,487 companies.", "First part.\n\nSecond <part>.", "", drawing)
    shown = landing_view.page_html(record.entry(story, "us", 1, pd.Timestamp("2026-12-28"), "news", key="2026-3", sources=[{"name": "SEC", "link": "https://www.sec.gov/"}, {"name": "Our own records", "link": ""}]), "")
    assert shown.index("First part.</p>") < shown.index("<p>Second &lt;part&gt;.</p>") and "Everyone else: 1,398" in shown
    assert 'Where the Numbers Come From</b><ul><li><a href="https://www.sec.gov/"' in shown and "Second" not in shown.split('data-share="')[1].split('"')[0]
    places = landing_view.dots_of(1487, [2, 87])
    assert len(places) == 89 and max(places) < 1487 and list(places.values()).count(0) == 2


def test_points_taken_and_added_share_one_scale():
    import landing_view
    shown = landing_view.DRAWINGS["points"]({"type": "points", "title": "Points", "rows": [["A & B", -3.0], ["C", -1.5], ["Others", 1.0]]}, None)
    assert "A &amp; B" in shown and "−3.0" in shown and "+1.0" in shown and shown.count("<li>") == 3
    assert "* 0.7500)" in shown and "* 0.2500)" in shown and "* 0.5000)" in shown  # the sides by their largest, and a bar by its side
    only_up = landing_view.DRAWINGS["points"]({"type": "points", "title": "Points", "rows": [["A", 2.0]]}, None)
    assert "* 1.0000)" in only_up and "calc(0rem" in only_up


def test_our_page_about_the_fed_does_not_take_the_place_of_the_research():
    import landing_view
    one = lambda key, by="news", kind="written": {"id": key, "by": by, "story": {"kind": kind}}
    assert landing_view.is_research(one("2026-12-30-midday"))
    assert not any(map(landing_view.is_research, (one("2026-12-30-fed-minutes"), one("2026-12-30-daily-market", "daily"), one("2026-12-30-KO", kind="move"))))


def test_every_page_that_live_draws_reaches_the_worker():
    """Without it the Stories page kept its last full publish for hours, while Home already had the new story."""
    import re
    from pathlib import Path
    root = Path(__file__).parent.parent / "fast_site"
    live = re.search(r"^LIVE_PAGES = \{(.*?)\}", (root / "pages.py").read_text(encoding="utf-8"), re.M)[1].replace('"', "").split(", ")
    first = (root / "wrangler.jsonc").read_text(encoding="utf-8").split('"run_worker_first"')[1].split("]")[0]
    assert "stories" in live and all(f'"{folder}/{name}"' in first for name in live for folder in ("", "/in"))
    assert '"/stories/*"' in first and '"/in/stories/*"' in first  # a story that came after the build has its page only there


def test_an_open_story_has_its_events_headings_limits_and_companies():
    import landing_view
    import story_sheet
    drawing = {"type": "pair", "title": "Price", "names": ["Oct. 6", "Dec. 30"], "texts": ["$30", "$15"], "sizes": [30, 15], "unit": "Dollars", "means": "It fell.", "events": [{"date": "Oct 6", "text": "A & B"}, {"date": "Dec 30", "text": "Newest price"}], "note": "Price by profit."}
    kept = record.entry(Story("written", "Why", "Why?", "The answer.\n\n## What Happened\nIt fell.\n\nThen it rose.", "NVDA", drawing), "us", 1, pd.Timestamp("2026-12-28"), "news", key="2026-2", limits="Nobody knows.", tickers=["CSCO", "NVDA"])
    shown = landing_view.page_html(kept, "<time>Now</time>")
    sheet = shown[shown.index('class="whole"'):]
    places = [sheet.index(words) for words in ("stock=CSCO", "stock=NVDA", ">Why?</h1>", "BullArrow Research", "The answer.", "<h3>What Happened</h3><p>It fell.", "Then it rose.", "What This Doesn’t Prove", "Nobody knows.", "A &amp; B", "$30", "Newest price", "Price by profit.")]
    assert places == sorted(places) and "##" not in shown
    written = {"story": kept["story"], "limits": "Nobody knows.", "tickers": ["CSCO"]}
    assert not story_sheet.wrong_with(written)
    for wrong in ({"limits": ""}, {"limits": "<b>"}, {"tickers": []}, {"tickers": ["A", "B", "C", "D"]}, {"story": kept["story"] | {"text": "## First\nNo answer."}}, {"story": kept["story"] | {"text": "One.\n\n## Alone"}}, {"story": kept["story"] | {"drawing": drawing | {"events": drawing["events"][:1]}}}):
        assert story_sheet.wrong_with(written | wrong), wrong


def test_every_written_correction_can_be_drawn():
    import story_sheet
    for one in json.loads(record.CORRECTIONS.read_text(encoding="utf-8")):
        parts = {"story": {"text": one.get("text", "One."), "drawing": {"type": "pair", "sizes": one["drawing"]["events"], **one["drawing"]} if "events" in one.get("drawing", {}) else {"type": "dots"}}}
        parts["story"]["drawing"] |= {name: parts["story"]["drawing"].get(name) or "Said in the story" for name in story_sheet.WORDS}
        assert not story_sheet.wrong_with(parts | {name: one[name] for name in ("limits", "tickers") if name in one}), one["id"]
