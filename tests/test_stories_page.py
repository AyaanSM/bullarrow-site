import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import countries
import landing_view
import stories_view
import story_record
from home_stories import Story

LINE = {"type": "line", "values": [10, 12, 11, 14]}
DRAWN = [
    LINE, {"type": "pair", "names": ("A", "B"), "texts": ("1", "2"), "sizes": (1, 2)}, {"type": "ruler", "now": "$87", "aim": "$275", "part": 0.3, "up": True, "ends": "by January 21"},
    {"type": "dots", "title": "Each Dot", "total": 100, "groups": [["One", 1], ["Some", 5]], "rest": "Others"}, {"type": "points", "title": "Points", "rows": [["A", -3.0], ["B", 2.0]]},
]


@pytest.fixture(autouse=True)
def still_2026(monkeypatch):
    """The made-up days are in 2026, and a date of another year is shown with its year."""
    monkeypatch.setattr(countries, "this_year", lambda country: 2026)


def told(title, at, by="day", kind="move", drawing=LINE, text="It fell.", key="", day=None, ticker="KO", **more):
    at = pd.Timestamp(at)
    return json.loads(json.dumps(story_record.entry(Story(kind, "Big Move", title, text, ticker, drawing), "us", at.timestamp(), pd.Timestamp(day or at), by, key=key or title, **more)))


@pytest.fixture
def found(monkeypatch):
    all_of_them = [told("Older", "2026-12-24T15:00Z"), told("Asked", "2026-12-28T21:00Z", "close", "quiz"), told("Evening", "2026-12-29T02:00Z", "news", "written"), told("The Day", "2026-12-28T21:00Z", "daily", "market"), told("Morning", "2026-12-28T15:00Z")]
    monkeypatch.setattr(landing_view, "every_story", lambda snapshot, now: all_of_them)
    monkeypatch.setattr(stories_view.today_view, "latest", lambda: None)
    return stories_view.entries()


def test_the_newest_day_comes_first_and_starts_with_what_the_market_did(found):
    assert [one["id"] for one in found] == ["The Day", "Evening", "Morning", "Older"]  # nobody can answer an old question
    assert stories_view.addresses() == ["/stories?day=2026-12-28", "/stories?day=2026-12-24", "/stories?month=2026-12", *(f"/{story_record.link_of(one)}" for one in found)]  # nine in the evening in New York is still that day


def test_every_kind_has_a_topic_and_every_chart_a_small_picture():
    assert set(landing_view.TOPICS) == set(landing_view.LOOKS)
    assert {drawing["type"] for drawing in DRAWN} == set(landing_view.DRAWINGS)
    assert set(landing_view.CARDS) == set(landing_view.LOOKS)
    for drawing in DRAWN:
        assert "<img" in landing_view.small_picture(story_record.story_of(told("A", "2026-12-28T15:00Z", drawing=drawing)))
    assert landing_view.topic_of(told("A", "2026-12-28T15:00Z", "daily", "written")) == "Market"
    assert landing_view.topic_of(told("A", "2026-12-28T15:00Z", "news")) == "Company News"


def test_a_story_has_a_page_with_all_of_it_and_what_was_corrected():
    one = told("A <b>", "2026-12-28T15:00Z", "news", "written", text="First.\n\nSecond.", sources=[{"name": "SEC", "link": "https://www.sec.gov/"}]) | {"corrections": [{"at": "2026-12-29", "said": "It was 5%."}]}
    page = landing_view.page_html(one, "<time>Now</time>")
    assert all(words in page for words in ('<h1 class="page-title">A &lt;b&gt;</h1>', "First.", "Second.", "SEC", "It was 5%.", "data-send", "data-read")) and "<details" not in page
    for start in (stories_view.row_html(one, countries.US), stories_view.card_html(one, countries.US), landing_view.row_html(one, "Now")):
        assert start.count('href="stories?story=A%20%3Cb%3E"') == 1 and "Second." not in start and "<details" not in start


def test_a_story_of_one_paragraph_has_its_answer_and_the_rest():
    text = "It went from 1.4 million to 2.6 million shares between July and September. The firm is ARK Invest. Its report doesn't say on which days."
    page = landing_view.page_html(told("A", "2026-12-28T15:00Z", kind="investor", text=text), "")
    assert '<p class="answer">It went from 1.4 million to 2.6 million shares between July and September.</p>' in page and "<p>The firm is ARK Invest." in page


def test_what_a_rule_says_again_has_its_day_in_the_title():
    twice = [stories_view.words_of(told("82 are far below.", f"2026-12-{day}T21:00Z", "close", "market"))[0] for day in (29, 30)]
    assert twice == ["82 are far below (Dec 29, 2026)", "82 are far below (Dec 30, 2026)"]
    assert stories_view.words_of(told("Why?", "2026-12-29T21:00Z", "news", "written", text="So.\n\nMore.")) == ("Why?", "So.")


def test_other_stories_stand_below_a_story_but_not_itself(found):
    more = stories_view.more_html(found, found[0], countries.US)
    assert found[0]["id"] not in more and all(one["id"].replace(" ", "%20") in more for one in found[1:]) and 'href="stories"' in more
    assert stories_view.more_html(found[:1], found[0], countries.US) == ""


def test_a_story_that_came_after_the_build_gets_a_page_from_live(found, monkeypatch):
    monkeypatch.setattr(stories_view.today_view, "now", lambda: pd.Timestamp("2026-12-29T03:00Z"))
    known = {f"/{story_record.link_of(one)}" for one in found if one["id"] != "Older"}
    at = lambda time: stories_view.changed_since(pd.Timestamp(time).timestamp(), known)
    assert at("2026-12-29T09:00Z") == ["/stories?story=Older"] and at("2026-12-29T02:30Z") == ["/stories?story=Evening", "/stories?story=Older"]
    found[2]["settled"] = False  # its words can still change
    assert "/stories?story=Morning" in at("2026-12-29T09:00Z")


def test_a_found_story_loses_its_page_after_a_while_and_a_written_one_never(found, monkeypatch):
    monkeypatch.setattr(stories_view.today_view, "now", lambda: pd.Timestamp("2027-06-01T03:00Z"))
    kept = [link for link in stories_view.addresses() if "story=" in link]
    assert kept == ["/stories?story=The%20Day", "/stories?story=Evening"]
    assert 'href="stories?day=2026-12-28"' in stories_view.row_html(found[2], countries.US)


def test_only_days_and_months_with_a_page_get_a_link(found, monkeypatch):
    monkeypatch.setattr(stories_view, "MOST", 3)
    assert 'href="stories?day=2026-12-24' in stories_view.list_html(found, countries.US)
    assert "month=2026-12" in stories_view.months_html(found, countries.US) and "4 Stories" in stories_view.months_html(found, countries.US)
    monkeypatch.setattr(stories_view, "HAS_PAGE", {"2026-12-28", *(one["id"] for one in found)})
    assert 'href="stories?day=2026-12-24' not in stories_view.list_html(found, countries.US)
    assert not stories_view.months_html(found, countries.US)


def test_research_leads_and_the_newest_day_needs_no_press(found):
    html = stories_view.front_html(found, countries.US)
    lead, rest = html.split("</section>", 1)
    assert 'story=Evening"' in lead and "BullArrow Research" in lead and 'story=Evening"' not in rest  # nothing stands there twice
    assert rest.count("<article") == 3  # so few that the day before has cards too
    assert all(html.count(f'href="{story_record.link_of(one)}"') == 1 for one in found)


def test_a_full_day_has_three_cards_and_the_rest_are_rows(monkeypatch):
    day = [told("The Day", "2026-12-28T21:00Z", "daily", "market"), *(told(f"Count {n}", "2026-12-28T21:00Z", "close", "market") for n in "ab"), told("Fell", "2026-12-28T15:00Z"), told("Owner", "2026-12-28T21:00Z", "close", "investor")]
    html = stories_view.front_html([*day, told("Before", "2026-12-24T15:00Z")], countries.US)
    assert html.count("<article") == 4 and html.index("story=The%20Day") < html.index("story=Owner") < html.index("story=Fell") < html.index('<a class="told row')
    assert '<a class="told row of-moves" href="stories?story=Before"' in html


def test_a_card_shows_the_start_and_leads_to_the_rest():
    text = "Of $1.6B in profit over twelve months, only $940M arrived as cash. Its report was the first to show it. It can be harmless: a U.S. tax benefit."
    assert landing_view.in_short(text) == (text[:66], text[67:]) and landing_view.in_short("It fell 5%.") == ("It fell 5%.", "")
    for kind in ("warning", "investor", "move"):
        card = stories_view.card_html(told("A", "2026-12-28T15:00Z", kind=kind, text=text), countries.US)
        assert "Read the Whole Story" in card and f"<p>{text[:66]}</p>" in card and "Its report" not in card.split("data-share")[1].split(">", 1)[1]


def test_the_same_count_of_another_day_only_stands_there_once():
    counts = [told(f"{n} of the 492 largest companies are far below their high.", f"2026-12-2{n}T21:00Z", "close", "market") for n in (9, 8)]
    moves = [told("KO fell 3% on Monday.", "2026-12-28T15:00Z"), told("KO fell 4% on Monday.", "2026-12-21T15:00Z")]
    assert stories_view.without_repeats([*counts, *moves]) == [counts[0], *moves]


def test_a_row_ends_with_its_main_figures():
    numbers = lambda drawing: stories_view.numbers_html(story_record.story_of(told("A", "2026-12-28T15:00Z", drawing=drawing)))
    line, pair, ruler, dots, points = map(numbers, DRAWN)
    assert "<img" in line and "A<b>1</b>" in pair and "$275" in ruler and dots == '<span class="nums"></span>'
    assert points.index("B<b>+2.0</b>") < points.index("A<b>−3.0</b>")
    assert "+2.0%" in numbers(DRAWN[4] | {"title": "Change in percent"})


def test_the_months_wait_until_the_first_page_is_full(found):
    assert not stories_view.months_html(found, countries.US)


def test_a_month_lists_titles_that_lead_to_their_story(found):
    html = stories_view.list_html(found, countries.US)
    assert 'href="stories?story=Older"' in html and "It fell." not in html


def test_each_day_leads_to_the_one_before_and_after():
    every = ["2026-12-28", "2026-12-24", "2026-12-23"]
    ways = stories_view.ways_html("2026-12-24", every, "day", stories_view.long_day)
    assert "day=2026-12-23" in ways.split("Earlier")[0] and "day=2026-12-28" in ways.split("Earlier")[1]
    assert "Later" not in stories_view.ways_html(every[0], every, "day", stories_view.long_day)
    assert not stories_view.ways_html("2026-12", ["2026-12"], "month", stories_view.long_month)


# ---------------------------------------------------------------- the stories on Home

NIGHT = pd.Timestamp("2026-12-28 22:00-05:00")


def _home(monkeypatch, *entries, line="On Monday, most rose.", now=NIGHT):
    monkeypatch.setattr(landing_view, "new_stories", lambda *_: list(entries))
    monkeypatch.setattr(story_record, "current", lambda code: [])
    monkeypatch.setattr(landing_view, "day_in_short", lambda *_: line)
    monkeypatch.setattr(landing_view.market_today, "session_date", lambda snapshot: pd.Timestamp("2026-12-28").date())
    lead, rest, said = landing_view.chosen_stories({"any": 1}, now)
    return lead["id"], [one["id"] for one in rest], said


def test_the_line_below_the_market_and_the_stories_say_nothing_twice(monkeypatch):
    move, old = told("Fell", "2026-12-28T15:00Z"), told("Before", "2026-12-24T15:00Z")
    by_rule = told("The Day", "2026-12-28T21:00Z", "daily", "market")
    move["story"]["ticker"], by_rule["story"]["ticker"] = "KO", ""
    old["story"]["ticker"] = "PEP"
    assert _home(monkeypatch, by_rule, move, old) == ("The Day", ["Fell", "Before"], "")  # until midnight it stands there in full
    morning = pd.Timestamp("2026-12-29 07:00-05:00")
    assert _home(monkeypatch, by_rule, move, old, now=morning) == ("Fell", ["Before"], "On Monday, most rose.")
    assert _home(monkeypatch, by_rule, move, old, line="", now=morning)[2] == ""
    # The written story of the day is the first one, and says more than the line
    assert _home(monkeypatch, move, old, told("Written", "2026-12-28T22:30Z", "daily", "written", ticker="")) == ("Written", ["Fell", "Before"], "")


def test_a_fact_about_the_company_isnt_given_as_the_reason(monkeypatch):
    monkeypatch.setattr(landing_view, "_fact", lambda modified, ticker: ("Coke", "It lost <$2B>."))
    entries = [told("Warned", "2026-12-28T15:00Z", kind="warning"), *(told(f"Fell {n}", "2026-12-28T15:00Z") for n in range(3))]
    facts = landing_view.facts_of(entries)
    assert list(facts) == ["Fell 0", "Fell 1"]
    row = landing_view.row_html(entries[1], "Dec 28", *facts["Fell 0"])
    assert "One Thing to Know About Coke:</b> It lost &lt;$2B&gt;." in row and "One Thing to Know" not in landing_view.row_html(entries[0], "Dec 28")


def test_old_stories_only_fill_up(monkeypatch):
    new, old = [told(f"New {n}", f"2026-12-28T1{n}:00Z", ticker=f"N{n}") for n in range(8)], [told(f"Old {n}", f"2026-12-23T1{n}:00Z", ticker=f"O{n}") for n in range(8)]
    lead, rest, _ = _home(monkeypatch, *new, *old)
    assert lead == "New 7" and rest == ["New 6", "New 5"]  # three about prices are enough
    owners = [one | {"story": one["story"] | {"kind": "investor"}} for one in new]
    assert _home(monkeypatch, *owners, *old)[1] == ["New 6", "New 5", "New 4", "New 3", "New 2"]
    old = [one | {"story": one["story"] | {"kind": "warning"}} for one in old]
    lead, rest, _ = _home(monkeypatch, *new[:2], *old)
    assert lead == "New 1" and rest == ["New 0", "Old 7", "Old 6", "Old 5"]


def test_an_open_market_stands_first_with_what_came_in_today(monkeypatch):
    noon = pd.Timestamp("2026-12-29 12:00-05:00")
    live = told("Now", "2026-12-29T14:30Z", "daily", "market", ticker="", settled=False)
    entries = [
        live, told("Moved", "2026-12-29T15:00Z", ticker="MRNA"), told("Moved Yesterday", "2026-12-28T21:00Z", ticker="MRNA"), told("Morning", "2026-12-29T11:50Z", "news", "written", ticker=""),
        told("Yesterday", "2026-12-28T21:00Z", "daily", "market", ticker=""), told("Owner", "2026-12-28T21:00Z", "close", "investor", ticker="APO"), told("Sectors", "2026-12-28T21:00Z", "close", "market", ticker=""),
    ]
    assert _home(monkeypatch, *entries, line="", now=noon) == ("Morning", ["Now", "Moved", "Owner"], "")  # our research leads. No company twice, and no other day of the market
    assert _home(monkeypatch, *(one for one in entries if one["id"] != "Morning"), line="", now=noon)[0] == "Now"
    later = noon + pd.Timedelta(days=20)  # it stays until there is a newer one
    assert _home(monkeypatch, *entries, line="", now=later)[0] == "Morning" and _home(monkeypatch, *entries, told("Newer", "2027-01-05T11:50Z", "news", "written", ticker=""), line="", now=later)[0] == "Newer"
    # If the prices stopped before the close, the next day doesn't say "today" of that day
    assert _home(monkeypatch, *entries, line="", now=noon + pd.Timedelta(days=1))[0] != "Now"


def test_the_time_of_a_market_story_is_the_close_once_it_is_over():
    live, over = (told(title, at, "daily", "market", key="2026-12-29-daily-market", settled=settled) for title, at, settled in (("Is down", "2026-12-29T14:30Z", False), ("Fell", "2026-12-29T21:00Z", True)))
    one, = story_record.joined([live], [over])
    assert one["settled"] and one["added"] == over["added"] and one["story"]["title"] == "Fell" and one["first"]["title"] == "Is down"
    assert story_record.joined([one], [live]) == [one]


def test_a_move_found_after_the_close_has_the_time_of_the_close(monkeypatch):
    monkeypatch.setattr(story_record, "current", lambda code: [])
    monkeypatch.setattr(landing_view, "new_stories", lambda *_: [told("Late", "2026-12-29T03:47Z", day="2026-12-28"), told("Early", "2026-12-28T15:00Z")])
    late, early = landing_view.every_story(None, NIGHT)
    assert pd.Timestamp(late["added"], unit="s") == pd.Timestamp("2026-12-28 21:00") and pd.Timestamp(early["added"], unit="s") == pd.Timestamp("2026-12-28 15:00")


def test_both_countries_keep_their_own_story_of_a_day():
    here, there = told("USA", "2026-12-28T21:00Z", "daily", "market", key="2026-12-28-daily-market"), told("India", "2026-12-28T10:00Z", "daily", "market", key="2026-12-28-daily-market") | {"country": "in"}
    both = story_record.corrected([here, there], [{"country": "in", "id": here["id"], "at": "2026-12-29", "said": "Wrong.", "title": "Right"}])
    assert [one["story"]["title"] for one in both] == ["USA", "Right"] and not both[0]["corrections"]
    assert len(story_record.joined([here], [there])) == 2


def test_the_buttons_need_nothing_but_the_page(found):
    buttons, rows, style = stories_view.topics_html(found), stories_view.list_html(found, countries.US, sort=True), stories_view.topic_styles()
    assert buttons.count("<input") == 1 + len(stories_view.topics_of(found)) and buttons.count(" checked") == 1
    for name in stories_view.topics_of(found):
        assert f'value="{name}"' in buttons and f"of-{stories_view.slug(name)}" in rows and f'[value="{name}"]:checked' in style


def test_a_rare_topic_keeps_its_stories_on_the_first_page(monkeypatch):
    monkeypatch.setattr(stories_view, "MOST", 3)
    found = [*(told(f"Fell {n}", "2026-12-28T15:00Z") for n in range(30)), told("Deep", "2026-12-24T15:00Z", "news", "written")]
    shown = stories_view.on_first_page(found)
    assert len(shown) == stories_view.EACH + 1 and shown[-1]["id"] == "Deep"
    html = stories_view.list_html(shown, countries.US, sort=True)
    assert html.count(" older\"") == len(shown) - 3 + 1  # the rows after the third, and the day that has only such


def test_what_is_counted_names_a_story_and_nothing_else():
    mark = landing_view.read_mark({"country": "us", "id": "news-https://www.sec.gov/a?b=<1>"})
    assert mark == ' data-read="us.news-https-www-sec-gov-a-b-1"'


def test_every_story_has_its_date_and_time(monkeypatch):
    """A headline such as "is down 0.4% today" changes with the prices, so it has their time and not that of the open."""
    now = {"taken": "2026-12-29T18:11:00+00:00"}
    monkeypatch.setattr(stories_view.today_view, "latest", lambda: now)
    live, closed = told("Is down", "2026-12-29T14:30Z", "daily", "market", settled=False), told("Fell", "2026-12-28T21:00Z", "daily", "market", settled=True)
    assert landing_view.told_at(live, now, countries.US) == "Dec 29, 1:11 PM ET" and landing_view.told_at(live, None, countries.US) == "Dec 29, 9:30 AM ET"
    row = stories_view.row_html(closed, countries.US)
    assert "Dec 28, 4:00 PM ET" in row and "Close" not in row


def test_a_move_stands_beside_what_was_in_the_news(monkeypatch):
    at = lambda text: int(pd.Timestamp(text).timestamp())
    item = {"title": "Moderna wins U.S. appeal in patent settlement", "publisher": "CNBC", "link": "https://cnbc.com/x", "time": at("2026-12-29T17:30Z")}
    kept = [item, item | {"title": "Merck and others, among them Moderna, meet", "time": at("2026-12-29T17:45Z")}, item | {"title": "Moderna opens a site", "time": at("2026-12-22T17:30Z")}]
    monkeypatch.setattr(landing_view.tool_data, "news_of", lambda ticker: kept)
    monkeypatch.setattr(landing_view, "_company_of", lambda ticker: "Moderna, Inc.")
    now, one = pd.Timestamp("2026-12-29T18:00Z"), told("Is up", "2026-12-29T16:14Z", ticker="MRNA", settled=False)
    assert landing_view.behind(one, now) == item
    row = landing_view.row_html(one, "Dec 29", news=item, looked=True)
    assert "<b>In the News:</b> Moderna wins U.S. appeal in patent settlement<small>, CNBC, Dec 29, 12:30 PM ET</small>" in row and "doesn’t have to be the reason" in landing_view.news_html(item)
    kept[:] = kept[2:]
    assert landing_view.behind(one, now) is None and "We found no news report about it so far." in landing_view.row_html(one, "Dec 29", looked=True)
    assert "no news report" not in landing_view.row_html(one, "Dec 29")  # in India we can't look


def test_a_finding_answers_for_a_visitors_own_stocks(monkeypatch):
    import publish_story
    applies = {"says": "Sales rose in {} of 15 years, profit in {}.", "without": "It isn’t one of them.", "of": {"14 7": "WMT", "15 14": "COST AZO"}}
    assert publish_story.fits(applies) and not publish_story.fits(applies | {"of": {"14": "WMT"}}) and not publish_story.fits(applies | {"without": "<b>"}) and not publish_story.fits(applies | {"of": {}})
    one = told("Research", "2026-12-29T11:50Z", "news", "written", ticker="")
    kept = story_record.joined([one], [one | {"applies": applies, "story": one["story"] | {"title": "Another"}}])
    assert kept == [one | {"applies": applies}]  # it can be added later, and the words stay
    assert story_record.joined(kept, [one]) == kept and story_record.joined(kept, [one | {"applies": applies | {"says": "{} {}"}}]) == [one | {"applies": applies | {"says": "{} {}"}}]
    assert landing_view.applies_html(applies) == ""  # the Streamlit site has none
    saved = []
    monkeypatch.setattr(landing_view, "APPLIES", lambda name, content: saved.append(content) or "/files/1/applies.json")
    page = landing_view.page_html(one | {"applies": applies}, "")
    assert 'data-of="/files/1/applies.json" data-says="Sales rose in {} of 15 years, profit in {}."' in page and json.loads(saved[0]) == applies["of"] and "COST AZO" not in page
    assert "Does This Apply" not in landing_view.page_html(one, "") and landing_view.applies_html(None) == ""


def test_a_card_says_whose_logo_it_shows_and_what_its_chart_means():
    one = story_record.entry(Story("written", landing_view.RESEARCH, "Why?", "The answer.\n\nMore of it.", "NVDA", {"type": "pair", "title": "Its Shares", "unit": "Dollars", "means": "They fell.", "names": list("abcd"), "texts": list("4321"), "sizes": [4, 3, 2, 1]}), "us", 1, pd.Timestamp("2026-12-28"), "news", key="2026-12-28-why", settled=True)
    card = stories_view.card_html(one, countries.US)
    closed = card[card.index("<header>"):]
    assert "data-logo" not in closed and closed.index("Nvidia</b>") < closed.index('class="ours"') < closed.index(f"<b>{landing_view.RESEARCH}</b>")
    assert "<figcaption><b>Its Shares</b><span>Dollars</span></figcaption>" in closed and "They fell." in closed and 'class="pair many"' in closed
    assert "bullarrow.com/stories?story=2026-12-28-why" in card  # what Share gives is the address of the story
    assert landing_view.whom_of(one) == "Nvidia"  # its logo stands beside this


def test_the_chart_of_a_found_story_says_what_it_shows():
    pair = {"type": "pair", "names": ["Sales", "Money Owed"], "texts": ["+5%", "+37%"], "sizes": [5, 37]}
    assert landing_view.with_words(Story("warning", "New Warning", "One.", "Two.", "CPRT", pair)).drawing["unit"] == "Change in a year"
    assert landing_view.with_words(Story("move", "Big Move", "One.", "Two.", "CPRT", {"type": "line", "values": [1, 2]})).drawing["title"] == "Share Price, Three Months"
