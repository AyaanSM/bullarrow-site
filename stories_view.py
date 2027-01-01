"""The Stories page: every story that Home has shown (story_record.py). Our newest research leads, the newest day has cards, and earlier days
are rows. All of them lead to the page of their story, as those on Home do.

    /stories                      the newest ones, with a choice by topic, and below them a link to every month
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
import story_record
import today_view
import tool_data
import visitor_tools

DAY, MONTH, STORY = "day", "month", "story"
MOST, EACH = 13, 20  # on the first page: the newest ones, and at least so many of each topic
CARDS = 3  # stories that can be read without a press, from the newest day and, while that has fewer, from the one before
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


def row_html(one, country, more=""):
    """A story as a row that leads to its page. more is for its class."""
    story = story_record.story_of(one)
    return (
        f'<a class="told row{more}" href="{escaped(link_of(one, country))}" target="_self"><span class="mark"{landing_view.pictured(story)}><span class="small">{landing_view.small_picture(story)}</span></span>'
        f'<span class="what"><h3>{escaped(story.title.removesuffix("."))}</h3><small>{escaped(landing_view.whom_of(one))}, {landing_view.told_at(one, today_view.latest(), country)}</small></span>{numbers_html(story)}</a>'
    )


def card_html(one, country, more="", leads=False):
    """A story with its chart and first words."""
    return landing_view.card_html(one, f"<time>{landing_view.told_at(one, today_view.latest(), country)}</time>", f'class="story told{more}"', leads)


def with_topic(found):
    """[(class, entry)] for the page with the buttons: those after the newest MOST only show with their topic."""
    return [(f" of-{slug(landing_view.topic_of(one))}{' older' if at >= MOST else ''}", one) for at, one in enumerate(found)]


def by_day(sorted_out, country):
    days = {}
    for more, one in sorted_out:
        days.setdefault(day_of(one, country), []).append((more, one))
    return days


def section_html(day, its, country, inside):
    weekday, date = long_day(day).split(", ", 1)
    said = f"<span>{weekday},</span> <span>{date}</span>"
    heading = f'<a href="stories?{DAY}={day}" target="_self">{said}</a>' if has_page(day) else said
    return f'<section class="told-on{" older" if all("older" in more for more, _ in its) else ""}"><h2>{heading}</h2>{inside}</section>'


def rows_html(its, country):
    return f'<div class="rows">{"".join(row_html(one, country, more) for more, one in its)}</div>' if its else ""


def cards_html(its, country):
    return f'<div class="cards">{"".join(card_html(one, country, more) for more, one in its)}</div>' if its else ""


def list_html(found, country, sort=False):
    """Rows under their days."""
    return "".join(section_html(day, its, country, rows_html(its, country)) for day, its in by_day(with_topic(found) if sort else [("", one) for one in found], country).items())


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


def for_a_card(its):
    """What the market did comes first, then stories about a company or an investor, and other counts of the whole market last."""
    one = its[1]
    return one["by"] != "daily", one["story"]["kind"] in ("market", "move"), one["story"]["kind"] == "market"


def front_html(found, country):
    """The first page: our newest research, or what the market did where there is none, then cards of the newest day, and rows."""
    lead = max(filter(landing_view.is_research, found), key=lambda one: one["added"], default=found[0] if found else None)
    out, shown = [], 0
    if lead:
        out.append(f'<section class="told-on first">{card_html(lead, country, f" of-{slug(landing_view.topic_of(lead))}", leads=True)}</section>')
    for day, its in by_day([(more, one) for more, one in with_topic(found) if one is not lead], country).items():
        cards = sorted(its, key=for_a_card)[:CARDS] if shown < CARDS else []
        shown += len(cards)
        out.append(section_html(day, its, country, cards_html(cards, country) + rows_html([one for one in its if one not in cards], country)))
    return "".join(out)


def topics_of(found):
    """The topics that have a story, in the order of their buttons."""
    there = {landing_view.topic_of(one) for one in found}
    return [name for name in dict.fromkeys(["Market", "Sectors", *landing_view.TOPICS.values(), "Company News"]) if name in there]


def on_first_page(found):
    """The newest stories, and the newest of each topic, so that a button never has to load anything."""
    seen, out = {}, []
    for at, one in enumerate(found):
        topic = landing_view.topic_of(one)
        seen[topic] = seen.get(topic, 0) + 1
        if at < MOST or seen[topic] <= EACH:
            out.append(one)
    return out


def topics_html(found):
    """The buttons. The browser itself shows and hides the rows (see draw_style), with no answer from anywhere that could fail."""
    names = [ALL, *topics_of(found)]
    return f'<div class="topics" role="radiogroup" aria-label="Topic">{"".join(f'<label><input type="radio" name="rs-topic" value="{escaped(name)}"{" checked" if name == ALL else ""}><span>{escaped(name)}</span></label>' for name in names)}</div>'


def slug(topic):
    return topic.lower().replace(" ", "-")


def topic_styles():
    """A picked topic hides the other rows, and the days that have none of its rows."""
    page = lambda name: f'.st-key-stories_page:has([name="rs-topic"][value="{name}"]:checked)'
    names = dict.fromkeys(["Market", "Sectors", *landing_view.TOPICS.values(), "Company News"])
    return f"{page(ALL)} .older {{display: none;}}\n" + "\n".join(f"{page(name)} :is(.told:not(.of-{slug(name)}), :is(.told-on, .cards, .rows):not(:has(.of-{slug(name)}))) {{display: none;}}" for name in names)


def long_month(month):
    return f"{pd.Timestamp(month):%B %Y}"


def months_html(found, country):
    """A link to every month, with how many stories it has. Empty while the first page has room for all stories."""
    if len(found) <= MOST:
        return ""
    counts = {}
    for one in found:
        month = day_of(one, country)[:7]
        counts[month] = counts.get(month, 0) + 1
    return "".join(f'<a class="month" href="stories?{MONTH}={month}" target="_self"><b>See All Stories of {long_month(month)}</b><span>{count} {"Story" if count == 1 else "Stories"}</span></a>' for month, count in sorted(counts.items(), reverse=True) if has_page(month))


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
.topics {{display: flex; gap: .5rem; overflow-x: auto; scrollbar-width: none; padding: 3px; margin: .9rem -3px 0;}}
.topics label {{position: relative; display: block; flex: none; cursor: pointer;}}
.topics input {{position: absolute; inset: 0; opacity: 0; margin: 0; width: 100%; height: 100%; cursor: pointer;}}
.topics span {{display: flex; align-items: center; min-height: 2.2rem; padding: 0 .9rem; border: 1px solid {c["edge"]}; border-radius: 99px; font-size: var(--small); color: {c["ink"]}; background: {c["paper"] if "paper" in c else "#fff"};}}
.topics input:checked + span {{border-color: {c["accent"]}; background: {c["stripe2"]}; color: {c["accent"]};}}
.topics label:hover span {{border-color: {c["accent"]};}}
.topics input:focus-visible + span {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.st-key-stories_page .all {{color: {c["accent"]}; font-weight: 600;}} .told-on > .all {{display: inline-block; margin-top: .6rem; padding: .7rem 0; text-decoration: underline; text-underline-offset: 3px;}} .full {{margin-top: 1rem;}}
.told-on h2 a {{color: inherit; text-decoration: none;}}
.told-on h2 a:is(:hover, :focus-visible) {{text-decoration: underline; text-underline-offset: 3px;}}
.month + .month {{border-top: 1px solid {c["line"]};}}
.month {{display: flex; justify-content: space-between; align-items: center; min-height: 3.2rem; color: inherit; text-decoration: none;}}
.month b {{font-weight: 600; text-decoration: underline; text-underline-offset: 3px;}}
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
  .st-key-stories_page:not(:has([value="{ALL}"]:checked)):has(.topics) .cards {{grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr));}} .st-key-stories_page:not(:has([value="{ALL}"]:checked)):has(.topics) .cards > .story {{grid-column: auto;}}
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
        others = sorted((("", one) for one in its if one is not lead), key=for_a_card)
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
    return f'<section class="told-on"><h2>More Stories</h2>{cards_html([("", other) for other in cards], country)}{rows_html([("", other) for other in rows], country)}<a class="all" href="stories" target="_self">All Stories</a></section>' if others else ""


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
            tool_data.page_title("Stories", f"What happened in the {'US' if country is countries.US else 'Indian'} stock market, one short story at a time. Every story stays here.")
            st.html(topics_html(found))
        st.html(front_html(on_first_page(without_repeats(found)), country) or "<p>The first stories appear here after the next trading day.</p>")
        if months := months_html(found, country):
            heading = "<h2>Stories by Month</h2>" if months.count("<a ") > 1 else ""
            st.html(f'<section class="told-on">{heading}<div class="rows">{months}</div></section>')
        st.html(f'<p class="block-note">Prices come from Yahoo Finance, and what companies and large investors report from {'their SEC filings' if country is countries.US else 'company reports and the news'}. If we find a mistake, we correct it and say so under the story. This is information, not investment advice.</p>')
        visitor_tools.draw_script()
