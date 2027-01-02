"""The Stories page: every story that Home has shown (story_record.py). Our own research comes first, each with a large picture (story_covers.py),
and what our rules found stands in a tab of its own, as tiles under their days (story_tiles.py). All of them lead to the page of their story, as those on Home do.

    /stories                      research, and the newest moves with a choice by topic. Below them a link to every month, which has all stories
    /stories?story=2026-12-30-x   one story on a page of its own, whole and from its top, with other stories below it
    /stories?month=2026-12        the titles of one month
    /stories?day=2026-12-28       all stories of one day

Only drawing happens here. On bullarrow.com each of these has a finished file of its own. live.py draws the first page again during the day, and the
stories that came after the site was built.
"""

import re

import pandas as pd
import streamlit as st

import countries
import country_choice
import landing_view
import market_stories
import story_covers
import story_record
import story_tiles
import today_view
import tool_data
import visitor_tools

DAY, MONTH, STORY = "day", "month", "story"
RESEARCH, MORE_RESEARCH = 20, 40  # that stand there at once, and after a press. The others are on the pages of their months
EACH, FEWEST = 20, 6  # moves on the first page: so many of each topic, and how many show before a press on Show Earlier Days
CARDS = 3  # stories of a day that stand as cards on the page of that day
MORE_CARDS, MORE_ROWS = 3, 5  # below a story on its own page
KEPT = 90  # days that a story found by a rule keeps its own page. After that its day still has it, and 404.html leads there. Written ones stay for good
ALL = "All"
HAS_PAGE = None  # fast_site/live.py sets it to the days, months and stories that have a file. None is for all of them
escaped = landing_view.escaped


def day_of(one, country):
    """The day it came out, as 2026-12-28."""
    return f"{countries.local(pd.Timestamp(one['added'], unit='s', tz='UTC'), country):%Y-%m-%d}"


def long_day(day):
    day = pd.Timestamp(day)
    return f"{day:%A, %B} {day.day}, {day.year}"


def entries():
    """All stories, newest first, but for the questions, which are over the next day."""
    found = [one for one in landing_view.every_story(today_view.latest(), today_view.now()) if one["story"]["kind"] in landing_view.TOPICS]
    return sorted(found, key=lambda one: (day_of(one, country_choice.current()), one["by"] == "daily", one["added"], -one.get("place", 0)), reverse=True)


def named(name):
    """The story with this id, or None."""
    return next((one for one in entries() if one["id"] == name), None)


def words_of(one):
    """(title, description) of a story's page for search engines and chats. What a rule found can have the same words on another day, so it names its day."""
    title, day = one["story"]["title"].removesuffix("."), pd.Timestamp(day_of(one, countries.named(one["country"])))
    return title if one["by"] == "news" else f"{title} ({day:%b} {day.day}, {day.year})", landing_view.in_short(one["story"]["text"].strip().split("\n\n")[0])[0]


def keeps_page(one):
    return one["by"] in ("news", "daily") or today_view.now().timestamp() - one["added"] < KEPT * 86400


def address_of(one):
    return f"/{story_record.link_of(one)}"


def addresses():
    """The address of every day and month that has a story, newest first, and of every story."""
    country, found = country_choice.current(), entries()
    days = sorted({day_of(one, country) for one in found}, reverse=True)
    return [*(f"/stories?{DAY}={day}" for day in days), *(f"/stories?{MONTH}={month}" for month in dict.fromkeys(day[:7] for day in days)), *(address_of(one) for one in found if keeps_page(one))]


def changed_since(built, known):
    """The addresses of the stories that a site made at that time doesn't have, or has with words that weren't final. known has the addresses with a file."""
    return [address_of(one) for one in entries() if keeps_page(one) and (address_of(one) not in known or not one["settled"] or one["added"] > built - 3600)]


# ---------------------------------------------------------------- drawing

def has_page(when):
    return HAS_PAGE is None or when in HAS_PAGE


def numbers_html(story):
    """The main figures of a story at the end of its row: the price with its chart, or the amounts that it compares."""
    drawing, pairs = story.drawing, []
    if drawing["type"] == "line":
        return f'<span class="nums chart">{landing_view.small_picture(story)}{f"<b>{escaped(drawing['end'])}</b>" if drawing.get("end") else ""}</span>'
    if drawing["type"] == "pair":
        pairs = list(zip(drawing["names"], drawing["texts"]))
    elif drawing["type"] == "points" and len(drawing["rows"]) > 1:
        rows = sorted(drawing["rows"], key=lambda row: -row[1])
        unit = "%" if "percent" in drawing["title"] else ""
        pairs = [(name, landing_view.signed(value) + unit) for name, value in (rows[0], rows[-1])]
    elif drawing["type"] == "ruler":
        pairs = [("Share Price", drawing["now"]), (drawing["ends"][:1].upper() + drawing["ends"][1:], drawing["aim"])]
    return f'<span class="nums">{"".join(f"<span>{escaped(name)}<b>{escaped(text)}</b></span>" for name, text in pairs)}</span>'


def link_of(one, country):
    """A story's own page, or its day where it has none any more."""
    return story_record.link_of(one) if has_page(one["id"]) and keeps_page(one) else f"stories?{DAY}={day_of(one, country)}"


def row_html(one, country):
    """A story as a row that leads to its page."""
    story = story_record.story_of(one)
    return (
        f'<a class="told row" href="{escaped(link_of(one, country))}" target="_self"><span class="mark"{landing_view.pictured(story)}><span class="small">{landing_view.small_picture(story)}</span></span>'
        f'<span class="what"><h3>{escaped(story.title.removesuffix("."))}</h3><small>{escaped(landing_view.whom_of(one))}, {landing_view.told_at(one, today_view.latest(), country)}</small></span>{numbers_html(story)}</a>'
    )


def card_html(one, country, leads=False):
    """A story with its chart and first words."""
    return landing_view.card_html(one, f"<time>{landing_view.told_at(one, today_view.latest(), country)}</time>", 'class="story told"', leads)


def by_day(found, country):
    days = {}
    for one in found:
        days.setdefault(day_of(one, country), []).append(one)
    return days


def heading_html(day):
    weekday, date = long_day(day).split(", ", 1)
    said = f"<span>{weekday},</span> <span>{date}</span>"
    heading = f'<a href="stories?{DAY}={day}" target="_self">{said}</a>' if has_page(day) else said
    return f"<h2>{heading}</h2>"


def rows_html(its, country):
    return f'<div class="rows">{"".join(row_html(one, country) for one in its)}</div>' if its else ""


def cards_html(its, country):
    return f'<div class="cards">{"".join(card_html(one, country) for one in its)}</div>' if its else ""


def list_html(found, country):
    """Rows under their days."""
    return "".join(f'<section class="told-on">{heading_html(day)}{rows_html(its, country)}</section>' for day, its in by_day(found, country).items())


def without_repeats(found):
    """The same finding on the next day, with other numbers, only counts once. The page of its day still has it."""
    seen, out = set(), []
    for one in found:
        asked = re.sub(r"\d[\d,.]*", "0", one["story"]["title"])
        if one["by"] == "close" and asked in seen:
            continue
        seen.add(asked)
        out.append(one)
    return out


def for_a_card(one):
    """What the market did comes first, then stories about a company or an investor, and other counts of the whole market last."""
    return one["by"] != "daily", one["story"]["kind"] in ("market", "move"), one["story"]["kind"] == "market"


def is_ours(one):
    """Whether a story stands in the first tab: what we wrote, but for what the market did that day."""
    return one["story"]["kind"] == "written" and one["by"] != "daily"


def cover_html(one, country, more):
    """A story as a large picture with its title. Its size is in more, for the class. On a computer the first one has room for a sentence too."""
    story = story_record.story_of(one)
    picture = story_covers.cover_of(one, (one.get("tickers") or [landing_view.company_in(story)])[0], lambda ticker: tool_data.load("prices").get(ticker))
    return (
        f'<a class="covered told{more}" href="{escaped(link_of(one, country))}" target="_self">{picture}'
        f'<div><h3>{escaped(story.title.removesuffix("."))}</h3>{f"<p>{escaped(landing_view.in_short(story.text.strip().split(chr(10) * 2)[0])[0])}</p>" if "first" in more else ""}<time>{landing_view.told_at(one, today_view.latest(), country)}</time></div></a>'
    )


def sizes(count):
    """The width of each picture after the first one, in sixths of a row, so that no row ends with a gap: two large ones, then three in a row, and what is left in twos."""
    if count < 4:
        return [6 // count] * count if count else []
    pairs = {0: 0, 1: 4, 2: 2}[(count - 2) % 3]
    return [3, 3] + [2] * (count - 2 - pairs) + [3] * pairs


def research_html(found, country):
    """The first tab. Our newest finding leads."""
    ours = sorted(filter(is_ours, found), key=lambda one: one["added"], reverse=True)
    if not ours:
        return ""
    lead = next(filter(landing_view.is_research, ours), ours[0])
    rest = [one for one in ours if one is not lead][:MORE_RESEARCH - 1]
    wide = sizes(min(len(rest), RESEARCH - 1)) + sizes(max(len(rest) - RESEARCH + 1, 0))
    later = [" later" if at >= RESEARCH - 1 else "" for at in range(len(rest))]
    return f'<div class="covers">{cover_html(lead, country, " first")}{"".join(cover_html(one, country, f" w{size}{more}") for one, size, more in zip(rest, wide, later))}</div>{press_html("research", "Show More Stories") if any(later) else ""}'


def press_html(name, words):
    """A button that the browser itself answers: once pressed, draw_style shows what was hidden."""
    return f'<label class="press"><input type="checkbox" name="rs-more-{name}" value="{name}"><span>{words}</span></label>'


def moves_of(found, country):
    """What the second tab shows: the newest of each topic that say something."""
    seen, out = {}, []
    for one in found:
        pill = story_tiles.pill_of(one)
        if not is_ours(one) and seen.get(pill, 0) < EACH and story_tiles.says_something(one, country):
            seen[pill] = seen.get(pill, 0) + 1
            out.append(one)
    return out


def moves_html(moves, country):
    """The second tab: the days, each with our story of the market first and tiles below it. Earlier days wait for a press, or for a topic."""
    out, shown, waits = "", 0, False
    for day, its in by_day(moves, country).items():
        older, waits = shown >= FEWEST, waits or shown >= FEWEST
        shown += len(its)
        lead = next((one for one in its if one["by"] == "daily" and one["story"]["kind"] == "written"), None)
        out += f'<section class="told-on day{" older" if older else ""}">{heading_html(day)}{cover_html(lead, country, f" first of-{slug(story_tiles.pill_of(lead))}") if lead else ""}{story_tiles.tiles_html([one for one in its if one is not lead], country, link_of, slug)}</section>'
    return f'<div class="days">{out}</div>{press_html("days", "Show Earlier Days") if waits else ""}' if out else ""


def pills_of(moves):
    there = {story_tiles.pill_of(one) for one in moves}
    return [name for name in story_tiles.PILLS if name in there]


def topics_html(moves):
    """The buttons. The browser itself shows and hides the tiles (see draw_style), with no answer from anywhere that could fail."""
    return f'<div class="topics" role="radiogroup" aria-label="Topic">{"".join(f'<label><input type="radio" name="rs-topic" value="{escaped(name)}"{" checked" if name == ALL else ""}><span>{escaped(name)}</span></label>' for name in (ALL, *pills_of(moves)))}</div>'


def front_html(found, country):
    """The first page: our research and what the market did, each in a tab. Where there is no research, as in India, the market stands alone."""
    found = without_repeats(found)
    moves = moves_of(found, country)
    ours, market = research_html(found, country), moves_html(moves, country)
    market = f"{topics_html(moves)}{market}" if market else ""
    if not (ours and market):
        return ours or market
    tabs = "".join(f'<label><input type="radio" name="rs-view" value="{name}"{" checked" if not at else ""}><span>{said}</span></label>' for at, (name, said) in enumerate((("research", "Our Research"), ("moves", "Market Moves"))))
    return f'<div class="views" role="radiogroup" aria-label="Stories">{tabs}</div><div class="view research">{ours}</div><div class="view moves">{market}</div>'


def slug(topic):
    return topic.lower().replace(" ", "-")


def topic_styles():
    """A picked topic hides the other tiles and puts those of all days into one grid, each with its date."""
    page = ".st-key-stories_page"
    picked = lambda name: f'{page}:has([name="rs-topic"][value="{name}"]:checked)'
    return "\n".join([
        f'{page}:has([name="rs-view"][value="research"]:checked) .view.moves, {page}:has([name="rs-view"][value="moves"]:checked) .view.research {{display: none;}}',
        f'{page}:has([name="rs-more-days"]:checked) .day.older, {page}:has([name="rs-more-research"]:checked) .covered.later {{display: block;}}',
        *(f"{picked(name)} .days .told:not(.of-{slug(name)}) {{display: none;}}" for name in story_tiles.PILLS),
    ])


def long_month(month):
    return f"{pd.Timestamp(month):%B %Y}"


def months_html(found, country):
    """A link to every month, with how many stories it has."""
    counts = {}
    for one in found:
        month = day_of(one, country)[:7]
        counts[month] = counts.get(month, 0) + 1
    return "".join(f'<a class="month" href="stories?{MONTH}={month}" target="_self"><b>{long_month(month)}</b><span>{count} {"Story" if count == 1 else "Stories"}</span></a>' for month, count in sorted(counts.items(), reverse=True) if has_page(month))


def ways_html(when, every, name, say):
    """Links from one day or month to the one before and the one after. every has the newest first."""
    earlier, later = next((one for one in every if one < when), None), next((one for one in reversed(every) if one > when), None)
    link = lambda one, words, side: f'<a class="{side}" href="stories?{name}={one}" target="_self"><small>{words}</small>{say(one)}</a>' if one else "<span></span>"
    return f'<nav class="ways">{link(earlier, "Earlier", "back")}{link(later, "Later", "on")}</nav>' if earlier or later else ""


def draw_style(c):
    st.html(f"""<style>
{landing_view.story_styles()}
[data-testid="stMain"]:has(.st-key-stories_page) {{background: {c["page"]};}}
.st-key-stories_page {{gap: 1.4rem; font-variant-numeric: tabular-nums;}}
.st-key-stories_page :is(h2, h3, p, ul, figure) {{margin: 0; padding: 0;}}
.st-key-stories_page :is(ul, li) {{list-style: none !important; margin: 0 !important;}}
.told-on + .told-on {{margin-top: 2.2rem;}} .first + .told-on:not(:has(> h2)) {{margin-top: 1rem;}}
.st-key-stories_page .told-on > h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3; letter-spacing: 0; margin-bottom: .8rem;}}
.st-key-stories_page .story .line > b {{color: inherit;}}
.told-on > h2 span {{white-space: nowrap;}}
.st-key-stories_top {{gap: .4rem;}}
.st-key-stories_page .row small {{text-wrap: balance;}}
.st-key-stories_page .story :is(a, button) {{color: inherit;}}
.st-key-stories_page .story button {{font: inherit; cursor: pointer;}}
.st-key-stories_page .story .foot {{margin-top: auto; padding-top: .8rem;}}
.st-key-stories_page .story .foot button {{border: 0; padding: .25rem 0; color: {c["muted"]};}}
.st-key-stories_page .story .foot button:hover {{background: none; text-decoration: underline; text-underline-offset: 3px;}}
.st-key-stories_page .story .mine button {{color: #ffffff; font-weight: 600;}}
.st-key-stories_page .story > small {{font-size: var(--small);}}

/* The cards */
.story.told {{overflow: hidden;}}
.st-key-stories_page article.told > figure {{order: -1; flex: none; box-sizing: border-box; background: {c["stripe2"]}; padding: 1.1rem 1.4rem; margin: 0; max-width: none;}} /* the chart is the picture of a story */
.st-key-stories_page article.told > figure:has(> .dots) {{background: {c["page"]};}}
article.told .line > b {{font-size: var(--block-title);}} article.told figure:has(> .line) figcaption {{position: absolute; margin: 0; max-width: 65%;}} article.told figure:has(> .line) figcaption b {{font-size: var(--small); font-weight: 400; color: var(--quiet); line-height: 1.7;}} /* beside its last price */
article.told .pair strong {{margin-bottom: .3rem; font-size: var(--block-title);}}
@media (min-width: 641px) {{article.told .pair {{text-align: center;}} article.told .pair .room {{align-items: center;}} article.told .pair i {{width: 4.5rem; max-width: 80%;}} article.told .pair > div > span {{line-height: 1.25; text-wrap: balance;}}}}
.cards {{display: grid; gap: 1.2rem; grid-template-columns: repeat(3, minmax(0, 1fr));}}
.cards .story {{grid-column: auto; padding: 0 0 1.2rem;}}
.cards .story > :not(figure) {{margin-left: 1.4rem !important; margin-right: 1.4rem !important;}} .cards {{grid-auto-flow: dense;}}
.cards .story > header {{margin-top: 1rem; margin-bottom: 0;}} .st-key-stories_page .cards .story > header h2 {{margin: .7rem 0 .4rem !important;}} .cards .story > header .logo {{width: 2.5rem; height: 2.5rem; border-radius: 10px;}} .cards .story > header .whose b {{font-size: var(--text);}} .cards .story > header .topic {{font-size: var(--text);}} .st-key-stories_page .cards .story > header + p {{margin-top: .7rem;}} .st-key-stories_page .cards:has(.means) .story > figure {{height: 23rem;}} .st-key-stories_page .cards:has(.many) .story > figure {{height: 29.5rem;}} .cards .story .pair.many > div > span {{font-size: var(--small);}}
article.told:hover {{border-color: {c["edge"]};}}
.st-key-stories_page .cards .story > figure {{height: 15rem; min-height: 0;}}
.st-key-stories_page .cards .story > small {{position: relative; flex-direction: column; justify-content: center; gap: .05rem; line-height: 1.35; margin-top: 1rem;}}
.cards .story > small:has(img) {{padding-left: 3.2rem; min-height: 2.5rem;}}
.cards .story > small img {{position: absolute; left: 0; top: 0; width: 2.5rem; height: 2.5rem; margin: 0;}} .cards .story > small .logo {{border-radius: 10px;}}
.st-key-stories_page .cards .story h2 {{font-size: var(--block-title); font-weight: 600; letter-spacing: -.01em; line-height: 1.3; margin: .7rem 0 .45rem; text-wrap: pretty;}}
.st-key-stories_page .cards .story > p {{margin-top: 0; margin-bottom: 0; text-wrap: pretty;}}
.cards .story .points {{gap: .4rem; justify-content: space-between;}}
.cards .story .points ul {{flex: 1; display: flex; flex-direction: column; justify-content: space-between;}}
.cards .story .points li {{grid-template-columns: 8.7rem minmax(0, 1fr); white-space: nowrap;}} .cards .story .points :is(b, li, li p) {{font-size: var(--small); min-height: 0; line-height: 1.2;}} .cards .story .points i {{height: .7rem;}}

/* The story that leads */
.first .story {{padding: 0;}}
.st-key-stories_page .first .story h2 {{font-size: var(--opening); letter-spacing: -.03em; line-height: 1.12; margin: .5rem 0 1rem;}}
.st-key-stories_page .first .story p {{color: inherit; line-height: 1.55; margin-top: .9rem;}} .st-key-stories_page .first .story > p {{margin-top: 0; text-wrap: pretty;}}
.first .story .on {{color: {c["on_accent"]}; background: {c["accent"]}; border-radius: 10px; padding: .55rem 1.1rem; text-decoration: none;}}
.st-key-stories_page .first .story .foot button {{color: inherit; border: 1px solid {c["edge"]}; border-radius: 10px; padding: .5rem 1.1rem; background: #ffffff;}}

/* Earlier days */
.rows {{background: #ffffff; border: 1px solid {c["line"]}; border-radius: 14px; padding: 0 1.4rem;}}
.cards + .rows {{margin-top: 1rem;}}
.row + .row {{border-top: 1px solid {c["line"]};}}
a.row {{display: grid; grid-template-columns: 3.25rem minmax(0, 1fr) 13rem; align-items: center; gap: 1.1rem; padding: 1rem 0; color: inherit; text-decoration: none;}}
.row:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
:is(a.row):is(:hover, :focus-visible) h3 {{text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px;}}
.st-key-stories_page .row h3 {{font-size: var(--block-title); font-weight: 600; letter-spacing: -.01em; line-height: 1.3; text-wrap: pretty;}}
.row .what small {{display: block; margin-top: .15rem; color: {c["muted"]}; font-size: var(--small);}}
.row .mark {{display: block; width: 3.25rem; height: 3.25rem;}}
.row .mark > :is(.logo, .face) {{width: 100%; height: 100%; margin: 0;}} .row .mark > .logo {{border-radius: 10px;}} .row .mark > :is(.logo, .face) + .small {{display: none;}}
.row .small {{display: block; box-sizing: border-box; width: 100%; height: 100%; padding: .4rem; border-radius: 10px; background: {c["stripe2"]};}} .row .small img {{display: block; width: 100%; height: 100%;}}
.nums {{display: grid; gap: .2rem; color: {c["muted"]}; font-size: var(--small);}}
.nums > span {{display: flex; justify-content: space-between; gap: .8rem;}} .nums b {{color: {c["ink"]}; font-weight: 600; white-space: nowrap;}}
.nums.chart {{grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 1rem;}} .nums.chart img {{width: 100%; height: 2.4rem;}}
{topic_styles()}

/* The two tabs, and the pictures of our research */
.views {{display: flex; gap: 1.75rem; border-bottom: 1px solid {c["line"]}; margin-bottom: 1.2rem;}}
.views label {{position: relative; cursor: pointer;}} .views input {{position: absolute; inset: 0; opacity: 0; margin: 0; width: 100%; height: 100%; cursor: pointer;}}
.views span {{display: flex; align-items: center; min-height: 2.9rem; margin-bottom: -1px; border-bottom: 3px solid transparent; font-size: var(--block-title); font-weight: 500; color: {c["muted"]};}}
.views input:checked + span {{color: {c["ink"]}; font-weight: 650; border-color: {c["accent"]};}} .views label:hover span {{color: {c["ink"]};}}
.views input:focus-visible + span {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.covers {{display: grid; gap: 1.1rem;}}
.covered {{display: block; min-width: 0; border: 1px solid {c["line"]}; border-radius: 16px; overflow: hidden; background: #ffffff; color: inherit !important; text-decoration: none !important;}}
.covered:is(:hover, :focus-visible), .tile:is(:hover, :focus-visible) {{border-color: {c["accent"]};}} :is(.covered, .tile):focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.covered > div:last-child {{padding: .9rem 1.1rem 1rem;}}
.st-key-stories_page .covered h3 {{font-size: var(--block-title); font-weight: 650; letter-spacing: -.015em; line-height: 1.28; text-wrap: pretty;}}
.st-key-stories_page .covered.first h3 {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.025em; line-height: 1.16;}}
:is(.covered, .tile) time {{display: block; margin-top: .5rem; font-size: var(--small); color: {c["muted"]};}}
.cover {{position: relative; background: {c["stripe2"]};}} .cover > svg {{display: block; width: 100%; height: auto; font-family: inherit;}}
.cover text {{fill: {c["ink"]};}} .cover text.soft {{fill: {c["muted"]};}} .cover text[font-size="34"], .cover text[font-size="30"] {{letter-spacing: -.03em;}}
.cover .main {{fill: {c["mark"]};}} .cover .mid {{fill: {c["herd"]};}} .cover .plain {{fill: {c["faded"]};}} .cover .faint {{fill: {c["bars"]};}} .cover .rule {{stroke: {c["mark"]}; fill: none;}}
.cover .up {{fill: {c["up"]};}} .cover .down {{fill: {market_stories.UP_AND_DOWN[1]};}} .cover .line {{stroke-width: 2;}} .cover .line.up {{stroke: {c["up"]};}} .cover .line.down {{stroke: {market_stories.UP_AND_DOWN[1]};}} .cover .ringed {{stroke: {c["stripe2"]}; stroke-width: 2;}}
.cover > span {{position: absolute; aspect-ratio: 1;}} .st-key-stories_page .cover .logo {{display: block; width: 100%; height: 100%; margin: 0; border-radius: 22%;}}
.covered.later, .day.older, .covered p {{display: none;}}
.press {{position: relative; display: block; max-width: 20rem; margin: 1.1rem auto 0; cursor: pointer;}} .press input {{position: absolute; inset: 0; opacity: 0; margin: 0; width: 100%; height: 100%; cursor: pointer;}}
.press span {{display: flex; justify-content: center; align-items: center; min-height: 3rem; border: 1px solid {c["edge"]}; border-radius: 12px; font-weight: 600; background: #ffffff;}} .press:hover span {{border-color: {c["accent"]};}}
.press input:focus-visible + span {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}} .press:has(:checked) {{display: none;}}

/* The tiles of the market */
.topics + .days {{margin-top: 1.1rem;}} .day > .covered {{margin-bottom: .75rem;}}
.tiles {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .75rem; grid-auto-flow: dense;}} .tiles > .line {{display: contents;}}
.tile {{display: flex; flex-direction: column; min-width: 0; box-sizing: border-box; border: 1px solid {c["line"]}; border-radius: 16px; padding: .9rem; background: #ffffff; color: inherit !important; text-decoration: none !important;}}
.tile:is(.wide, .alone) {{grid-column: span 2;}} .tile time {{margin-top: auto; padding-top: .6rem;}} .tile time span {{display: none;}}
.st-key-stories_page .tile h3 {{font-size: var(--text); font-weight: 650; line-height: 1.3; letter-spacing: -.01em; text-wrap: balance; overflow-wrap: break-word; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 4; overflow: hidden;}}
.top {{display: flex; justify-content: space-between; align-items: center; gap: .4rem; margin-bottom: .6rem; min-height: 2.6rem;}} .who {{display: flex;}}
.st-key-stories_page .tile :is(.logo, .face) {{display: block; width: 2.6rem; height: 2.6rem; margin: 0; border-radius: 10px;}} .st-key-stories_page .tile .face {{border-radius: 50%;}}
.who > span + span {{margin-left: -.75rem;}} .who > span + span .logo {{border: 2px solid {c["surface"]}; box-sizing: border-box;}}
.tag {{border-radius: 7px; padding: .3rem .5rem; font-size: var(--text); font-weight: 700; line-height: 1.25; text-align: center; white-space: nowrap; color: {c["on_tag"]};}} .tag small {{display: block; font-size: .7rem; font-weight: 500; line-height: 1;}}
.tag.up {{background: {c["tag_up"]};}} .tag.down {{background: {c["tag_down"]};}} .tag.word {{font-size: var(--small);}} .tag.flat {{background: {c["stripe2"]}; color: {c["ink"]};}} .tag.warn {{background: {c["watch_back"]}; color: {c["watch"]};}}
.tile .said {{display: block; margin-top: .25rem; font-size: var(--small); line-height: 1.35; color: {c["muted"]}; text-wrap: pretty;}} .tile .said small {{display: block; font-size: var(--small); margin-top: .15rem;}}
.tile.wide .said {{color: {c["ink"]};}} .tile.wide .said small {{color: {c["muted"]};}}
.tile > .chart {{display: block; flex: 1; min-height: 3.6rem; margin-top: .6rem; position: relative;}} .tile > .chart img {{position: absolute; inset: 0; width: 100%; height: 100%;}}
.bars {{display: grid; gap: .55rem; margin-top: .75rem;}} .bars > span {{display: grid; grid-template-columns: 1fr auto; gap: .25rem .4rem; font-size: var(--small);}} .tile em {{font-style: normal;}}
.bars i {{grid-column: 1 / -1; height: .65rem; border-radius: 3px; background: {c["faded"]};}} .bars i.main {{background: {c["mark"]};}} .wide .bars i {{height: 1.1rem;}} :is(.bars i, .sectors u).up {{background: {c["up"]};}} :is(.bars i, .sectors u).down {{background: {market_stories.UP_AND_DOWN[1]};}} .sectors u.flat {{background: {c["herd"]};}}
.eight {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .9rem .3rem; margin-top: .8rem;}} .eight > span {{display: grid; justify-items: center; align-content: end; gap: .3rem; font-size: var(--small);}} .eight em {{max-width: 100%; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; color: {c["muted"]};}} .eight > span {{min-width: 0; grid-template-columns: minmax(0, 1fr);}} .eight .logo {{justify-self: center;}}
.eight b.up {{color: {c["up"]};}} .eight b.down {{color: {market_stories.UP_AND_DOWN[1]};}}
.sectors {{display: grid; gap: .45rem; margin-top: .75rem;}} .sectors > span {{display: grid; grid-template-columns: 8.4rem minmax(0, 1fr) 3.1rem; align-items: center; gap: .6rem; font-size: var(--small);}} .sectors u {{display: block; height: .75rem; border-radius: 3px;}} .sectors b {{text-align: right;}} .sectors small {{font-size: var(--small); color: {c["muted"]};}}
/* A topic puts the tiles of all days into one grid */
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .days {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .75rem; grid-auto-flow: dense;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) :is(.day, .tiles, .line) {{display: contents;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .day > h2 {{display: none;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .day > .covered {{grid-column: 1 / -1; margin: 0;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .tile time span {{display: inline;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .tile.alone {{grid-column: auto;}}
.st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .days + .press {{display: none;}}
.topics {{display: flex; gap: .5rem; overflow-x: auto; scrollbar-width: none; padding: 3px; margin: 0 -3px;}}
.topics label {{position: relative; display: block; flex: none; cursor: pointer;}}
.topics input {{position: absolute; inset: 0; opacity: 0; margin: 0; width: 100%; height: 100%; cursor: pointer;}}
.topics span {{display: flex; align-items: center; min-height: 2.2rem; padding: 0 .9rem; border: 1px solid {c["edge"]}; border-radius: 99px; font-size: var(--small); color: {c["ink"]}; background: {c["paper"] if "paper" in c else "#fff"};}}
.topics input:checked + span {{border-color: {c["accent"]}; background: {c["stripe2"]}; color: {c["accent"]};}}
.topics label:hover span {{border-color: {c["accent"]};}}
.topics input:focus-visible + span {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.st-key-stories_page .all {{color: {c["accent"]}; font-weight: 600;}} .told-on > .all {{display: inline-block; margin-top: .6rem; padding: .7rem 0; text-decoration: underline; text-underline-offset: 3px;}} .full {{margin-top: 1rem;}}
.told-on h2 a {{color: inherit; text-decoration: none;}}
.told-on h2 a:is(:hover, :focus-visible) {{text-decoration: underline; text-underline-offset: 3px;}}
.months {{display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 17rem), 1fr)); gap: .75rem;}}
.month {{display: flex; justify-content: space-between; align-items: center; min-height: 3rem; padding: 0 1rem; border: 1px solid {c["line"]}; border-radius: 12px; background: #ffffff; color: inherit; text-decoration: none;}}
.month b {{font-weight: 600;}} .month:hover {{border-color: {c["accent"]};}}
.month span {{color: {c["muted"]}; font-size: var(--small);}}
.month:is(:hover, :focus-visible) b {{text-decoration: underline; text-underline-offset: 3px;}}
.ways {{display: flex; justify-content: space-between; gap: 1rem;}}
.ways a {{color: inherit; font-weight: 600; text-decoration: none; padding: .4rem 0;}}
.ways a:is(:hover, :focus-visible) {{text-decoration: underline; text-underline-offset: 3px;}}
.ways small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.ways .on {{text-align: right;}}
@media (min-width: 900px) {{
  /* No row of cards has a gap at its end */
  .cards > :first-child:is(:nth-last-child(3n+1), :nth-last-child(3n+2)), .cards > :first-child:nth-last-child(3n+1) ~ :nth-child(4) {{grid-column: span 2;}}
  .cards > :only-child {{grid-column: 1 / -1 !important;}}
  .covers {{grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 1.25rem;}} .w2 {{grid-column: span 2;}} .w3 {{grid-column: span 3;}} .w6, .covered.first {{grid-column: 1 / -1;}} .st-key-stories_page .w3 h3 {{font-size: var(--story);}}
  .covered.first {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);}} .covered.first > .cover {{order: 2;}} .st-key-stories_page .covered.first p {{display: block; margin-top: .9rem; line-height: 1.5; text-wrap: pretty;}} .covered.first .cover text.soft {{font-size: 10px;}} .covered.first > div:last-child {{align-self: center; padding: 1.75rem 2rem;}}
  .st-key-stories_page .research .first h3 {{font-size: var(--opening); letter-spacing: -.03em; line-height: 1.08;}}
  .tiles {{display: block;}} .tiles > .line {{display: flex; gap: 1rem;}} .line + .line {{margin-top: 1rem;}} .day > .covered {{margin-bottom: 1rem;}} .tile {{flex: 1 1 0;}} .tile.wide {{flex: 2 1 1rem;}}
  .st-key-stories_page:has([name="rs-topic"]:not([value="{ALL}"]):checked) .days {{grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 1rem;}}
  /* The words to the left, and the chart to the right */
  .first .story {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.12fr); grid-template-rows: 1fr repeat(6, auto) 1fr; column-gap: 2rem; min-height: 23rem;}} .first .story::before {{content: ""; grid-column: 1; height: 1.6rem;}} /* the words stand in the middle beside the chart */
  .first .story > :not(figure) {{grid-column: 1; margin-left: 2rem !important;}}
  .st-key-stories_page .first .story > figure {{grid-column: 2; grid-row: 1 / span 8; padding: 1.8rem 2rem;}} .first .story > figure > .dots {{justify-content: center;}}
  .first .story > figure > .line > b {{font-size: var(--story);}}
}}
@media (min-width: 641px) and (max-width: 899px) {{
  .cards {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .cards > :first-child:nth-last-child(odd) {{grid-column: 1 / -1;}}
}}
@media (max-width: 640px) {{
  .st-key-stories_page {{gap: 1rem;}}
  .first .story figure > .line {{min-height: 11rem;}} .first .story .dots {{gap: .5rem;}}
  .st-key-stories_page .tile .who :is(.logo, .face) {{width: 2.3rem; height: 2.3rem;}} .who {{flex: none;}} .who > span + span {{margin-left: -.9rem;}} .tag {{min-width: 0; padding: .3rem .4rem;}} .tag small {{font-size: .65rem; white-space: normal;}}
  .topics {{margin-right: -.7rem; padding-right: 2.5rem; mask-image: linear-gradient(90deg, #000 calc(100% - 2.2rem), transparent);}} .topics span {{min-height: 2.75rem;}}
  .told-on + .told-on {{margin-top: 1.6rem;}}
  .first .story > :not(figure) {{margin-left: 1rem !important; margin-right: 1rem !important;}} .first .story > :is(small, header) {{margin-top: 1rem;}}
  .st-key-stories_page .first .story h2 {{font-size: var(--page-title); line-height: 1.15; margin: .35rem 0 .7rem;}}
  .st-key-stories_page .first .story > figure {{padding: 1rem;}}
  .first .story > :is(header, small, h2, header + p, h2 + p) {{order: -2;}} .st-key-stories_page .first .story > :is(h2, header) + p {{margin-bottom: .9rem;}} .st-key-stories_page .first .story > figure {{margin-bottom: 1rem;}}
  .first .story > .foot {{margin-bottom: 1rem;}}
  .cards {{gap: .9rem;}} .cards {{grid-template-columns: minmax(0, 1fr);}}
  .cards .story {{padding-bottom: 1rem;}} .cards .story > :not(figure) {{margin-left: 1rem !important; margin-right: 1rem !important;}}
  .st-key-stories_page .cards .story > figure, .st-key-stories_page .cards:is(:has(.means), :has(.many)) .story > figure {{height: auto; padding: .9rem 1rem;}} .st-key-stories_page .cards .story > figure:has(> .line) {{height: 10rem;}}
  /* Two bars lie down, each with its name before it */
  article.told .pair {{flex-direction: column; gap: .35rem;}}
  article.told .pair div {{flex: none; gap: .6rem; flex-direction: row-reverse; justify-content: flex-end; align-items: center;}}
  article.told .pair span {{flex: 0 0 38%; padding: 0; line-height: 1.2;}}
  article.told .pair .room {{flex: 1; gap: .5rem;}}
  article.told .pair i {{height: .8rem; min-height: 0; width: calc(var(--size) * 72%); min-width: 3px; border-radius: 0 4px 4px 0;}}
  article.told .pair strong {{font-size: var(--text); white-space: nowrap;}}
  .rows {{padding: 0 1rem;}}
  a.row {{grid-template-columns: 2.75rem minmax(0, 1fr); gap: .2rem .9rem; align-items: start; padding: .9rem 0;}}
  .row .mark {{width: 2.75rem; height: 2.75rem; }} .st-key-stories_page .row h3 {{font-size: var(--text);}}
  .nums {{display: none;}}
}}
</style>""")


def draw_day(found, day, country):
    its = [one for one in found if day_of(one, country) == day]
    with st.container(key="stories_top"):
        said = " ".join(f"{one['story']['title'].rstrip('.')}." for one in its[:1]) or "There are no stories of this day."
        st.html('<a class="all" href="stories" target="_self">All Stories</a>')
        tool_data.page_title(f"The {'US' if country is countries.US else 'Indian'} Stock Market on {long_day(day).split(', ', 1)[1]}", said)
    if its:
        lead = max(filter(landing_view.is_research, its), key=lambda one: one["added"], default=its[0])
        others = sorted((one for one in its if one is not lead), key=for_a_card)
        st.html(f'<section class="told-on first">{card_html(lead, country, leads=True)}</section><section class="told-on">{cards_html(others[:CARDS], country)}{rows_html(others[CARDS:], country)}</section>')
    if ways := ways_html(day, sorted({day_of(one, country) for one in found}, reverse=True), DAY, lambda one: long_day(one).split(", ")[1]):
        st.html(ways)


def draw_month(found, month, country):
    its = [one for one in found if day_of(one, country).startswith(month)]
    with st.container(key="stories_top"):
        st.html('<a class="all" href="stories" target="_self">All Stories</a>')
        tool_data.page_title(f"{'US' if country is countries.US else 'Indian'} Stock Market Stories of {long_month(month)}", f"{len(its)} {'story' if len(its) == 1 else 'stories'}, the newest first." if its else "There are no stories of this month.")
    if its:
        st.html(list_html(its, country))
    if ways := ways_html(month, sorted({day_of(one, country)[:7] for one in found}, reverse=True), MONTH, long_month):
        st.html(ways)


def more_html(found, one, country):
    """Other stories for somebody who has read this one: the newest ones first, as cards and rows."""
    others = without_repeats([other for other in found if other["id"] != one["id"]])
    others.sort(key=lambda other: other["added"], reverse=True)
    cards = others[:MORE_CARDS]
    rows = others[MORE_CARDS:MORE_CARDS + MORE_ROWS]
    return f'<section class="told-on"><h2>More Stories</h2>{cards_html(cards, country)}{rows_html(rows, country)}<a class="all" href="stories" target="_self">All Stories</a></section>' if others else ""


def draw_story(found, name, country):
    one = next((one for one in found if one["id"] == name), None)
    if not one:
        raise ValueError(name)
    news = landing_view.behind(one, today_view.now()) if country is countries.US else None
    st.html(f'<a class="all" href="stories" target="_self">All Stories</a>{landing_view.page_html(one, f"<time>{landing_view.told_at(one, today_view.latest(), country)}</time>", landing_view.news_html(news) if news else "")}')
    if more := more_html(found, one, country):
        st.html(more)


def draw_stories(colors):
    country = country_choice.current()
    draw_style(colors)
    visitor_tools.draw_style(colors)
    try:
        found = entries()
    except FileNotFoundError:
        found = []
    with st.container(key="stories_page"):
        for name, draw, form in ((STORY, draw_story, ""), (DAY, draw_day, "%Y-%m-%d"), (MONTH, draw_month, "%Y-%m")):
            if asked := st.query_params.get(name):
                try:
                    draw(found, pd.to_datetime(asked, format=form).strftime(form) if form else asked, country)
                    visitor_tools.draw_script()
                    return
                except ValueError:  # not a date, or no such story
                    pass
        with st.container(key="stories_top"):
            st.html('<h1 class="page-title">Stories</h1>')
        st.html(front_html(found, country) or "<p>The first stories appear here after the next trading day.</p>")
        if months := months_html(found, country):
            st.html(f'<section class="told-on"><h2>Every Story, by Month</h2><div class="months">{months}</div></section>')
        st.html(f'<p class="block-note">Prices come from Yahoo Finance, and what companies and large investors report from {'their SEC filings' if country is countries.US else 'company reports and the news'}. If we find a mistake, we correct it and say so under the story. This is information, not investment advice.</p>')
        visitor_tools.draw_script()
