"""A written story once it is open: whose it is, the answer, its chart or its dated events, short headings, what it can't prove, and its sources.

A story needs none of the extra parts. The older ones have only paragraphs, and get the same page without headings:
    "## Heading" on the line above a paragraph        a heading, two at most
    drawing["events"] = [{"date": "Nov 11", "text": "Boss Jensen Huang resigns"}, ...]
                                                      one for each bar of a "pair". Open, the story shows these with the bars, in place of the plain chart
    drawing["title"], ["unit"], ["means"]             what the chart shows, what its numbers are, and what it means in one sentence. Every new story needs all three
    drawing["note"]                                   how the figures of the chart were made, in one sentence
    entry["limits"] = "Nobody can prove ..."          one short text, or {"title": ..., "text": ...}
    entry["tickers"] = ["CSCO", "NVDA"]               the companies that it is about, three at most. Without them, its own ticker
"""

import functools
import html
import re
from urllib.parse import quote

import look
import story_price

HEADINGS, COMPANIES, EVENTS = 2, 3, 8  # at most
WORDS = ("title", "unit", "means")  # that a chart needs, so that somebody who sees nothing else can tell what it says
LIMITS = "What This Doesn’t Prove"
escaped = functools.partial(html.escape, quote=True)


def paragraphs(text):
    """[(heading or "", text)], in order."""
    found = []
    for part in re.split(r"\n\s*\n", text.strip()):
        heading, _, rest = part.partition("\n") if part.startswith("## ") else ("", "", part)
        found.append((heading.removeprefix("## ").strip(), rest.strip()))
    return found


def limits_of(limits):
    """(title, text)"""
    return (limits.get("title") or LIMITS, limits["text"]) if isinstance(limits, dict) else (LIMITS, limits)


def wrong_with(written):
    """What is wrong with the extra parts of a story, or nothing."""
    drawing, parts = written["story"]["drawing"], paragraphs(written["story"]["text"])
    events, limits, tickers = drawing.get("events"), written.get("limits"), written.get("tickers")
    plain = lambda text: isinstance(text, str) and text.strip() and not any(mark in text for mark in "<>")
    if parts[0][0] or sum(bool(heading) for heading, _ in parts) > HEADINGS or not all(text for _, text in parts) or "\n## " in "\n".join(text for _, text in parts):
        return f"A story begins without a heading, has {HEADINGS} at most, and each stands on the line above its paragraph"
    if events is not None and not (drawing["type"] == "pair" and 1 < len(events) <= EVENTS and len(events) == len(drawing["sizes"]) and all(set(one) == {"date", "text"} and plain(one["date"]) and plain(one["text"]) for one in events)):
        return "Each bar of the chart needs one event with a date and a text"
    if missing := [name for name in WORDS if not plain(drawing.get(name))]:
        return f"The chart doesn't say what it shows, what its numbers are or what it means: {', '.join(missing)}"
    if "note" in drawing and not plain(drawing["note"]):
        return "The note of the chart is empty, or has a tag in it"
    if limits is not None and not (plain(limits) or isinstance(limits, dict) and set(limits) <= {"title", "text"} and all(plain(text) for text in limits_of(limits))):
        return "The limits are empty, or have a tag in them"
    if tickers is not None and not (isinstance(tickers, list) and 0 < len(tickers) <= COMPANIES and all(re.fullmatch(r"[A-Z0-9.&-]+", one) for one in tickers)):
        return f"The tickers are a list of one to {COMPANIES}"
    return ""


def mark(colors):
    """Our arrowhead, for what we wrote ourselves."""
    return look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-142 -14 122 122"><path fill="{colors["brand"]}" d="{look.ARROW}"/></svg>', "", 'class="ours"')


def written_by(name, when):
    return f'<p class="by">{mark(look.LIGHT)}<b>{escaped(name)}</b>{when}</p>'


def whose(companies, topic=""):
    """The companies of a story, each with a link that gets its logo on bullarrow.com. companies is [(ticker, name)]."""
    if companies:
        return '<div class="whose">' + "".join(f'<a href="stock?stock={quote(ticker)}" target="_self"><span><b>{escaped(name)}</b><small>{escaped(ticker.removesuffix(".NS"))}</small></span></a>' for ticker, name in companies) + "</div>"
    return f'<p class="topic">{escaped(topic)}</p>' if topic else ""


def _bars(drawing):
    most, colors, events = max(map(abs, drawing["sizes"])) or 1, drawing.get("colors") or ("#444444", "#c8c8c8"), drawing.get("events")
    main = {0, len(events) - 1} if events else {0}  # where it began, and where it is now
    bar = lambda at: f'<span class="bar"><i style="width: {abs(drawing["sizes"][at]) / most * 70:.1f}%; background: {escaped(colors[at not in main])}"></i><b>{escaped(drawing["texts"][at])}</b></span>'
    if events:
        return '<ol class="events">' + "".join(f'<li><time>{escaped(one["date"])}</time><div><p>{escaped(one["text"])}</p>{bar(at)}</div></li>' for at, one in enumerate(events)) + "</ol>"
    return '<ul class="bars">' + "".join(f"<li><p>{escaped(name)}</p>{bar(at)}</li>" for at, name in enumerate(drawing["names"])) + "</ul>"


def _source(at, one):
    name = one["name"].strip()
    name = name[4:] if at and name.startswith("and ") else name
    name = escaped(name[:1].upper() + name[1:])
    return f'<li><a href="{escaped(one["link"])}" target="_blank" rel="noopener noreferrer">{name}</a></li>' if one.get("link") else f"<li>{name}</li>"


def sheet_html(story, figure, head="", sources=(), limits="", changes=(), priced=""):
    """priced is the share price with the events, from story_price.py, where there is one: it takes the place of the figure. figure is the drawing as Home shows it. head is empty where the title already stands above, as in a row that opens. changes are finished sentences."""
    drawing, (first, *others) = story.drawing, paragraphs(story.text)
    if drawing["type"] == "pair":
        said = "".join(f"<{tag}>{escaped(drawing[name])}</{tag}>" for name, tag in (("title", "h3"), ("unit", "small")) if drawing.get(name))
        figure = said + _bars(drawing) + (f'<p class="means">{escaped(drawing["means"])}</p>' if drawing.get("means") else "")
    note = f'<small>{escaped(drawing["note"])}</small>' if drawing.get("note") else ""
    body = "".join(f"{f'<h3>{escaped(heading)}</h3>' if heading else ''}<p>{escaped(text)}</p>" for heading, text in others)
    if limits:
        title, text = limits_of(limits)
        body += f'<div class="limits"><b>{escaped(title)}</b><p>{escaped(text)}</p></div>'
    end = f'<b>Where the Numbers Come From</b><ul>{"".join(_source(at, one) for at, one in enumerate(sources))}</ul>' if sources else ""
    end += "".join(f'<p class="changed">{one}</p>' for one in changes)
    return (
        f'<div class="whole"><div class="sheet">{f"<header>{head}</header>" if head else ""}<p class="answer">{escaped(first[1])}</p>'
        f'{priced}<div class="body">{body}</div><div class="side">{"" if priced else f"<aside>{figure}{note}</aside>"}{f"<div class=ends>{end}</div>" if end else ""}</div></div></div>'
    )


def styles():
    s = ".st-key-stories_page .story .whole .sheet"
    return story_price.styles(s) + f"""
.whose {{display: flex; flex-wrap: wrap; gap: .7rem 1.6rem;}}
.story .whose a {{display: flex; align-items: center; gap: .75rem; color: inherit; text-decoration: none;}} .story .whose a:hover b {{text-decoration: underline; text-underline-offset: 3px;}}
.story .whose .logo {{width: 3.25rem; height: 3.25rem; box-sizing: border-box; margin: 0; border-radius: 12px;}}
.story .whose b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 1.25;}} .story .whose small {{display: block; font-size: var(--small); font-weight: 400;}}
.story .topic {{font-size: var(--block-title); font-weight: 600; color: var(--quiet); margin: 0;}}
.story .by {{display: flex; align-items: center; gap: .45rem; margin: 0; font-size: var(--small); color: var(--quiet);}} .story .by b {{color: #111111; font-weight: 600;}} .story .by .ours {{width: 1rem; height: 1rem;}} .story .by time::before {{content: "·"; margin-right: .45rem;}}
.st-key-stories_page .story > header h2 {{margin-top: .9rem !important;}} .story > header {{margin-bottom: .9rem;}}
.story.full {{border: 0; background: none; padding: 0; border-radius: 0;}}
.whole {{container-type: inline-size;}}
.sheet {{display: flex; flex-direction: column;}} .sheet > .side {{display: contents;}} .side > aside {{order: 1;}} .sheet > .body {{order: 2;}} .side > .ends {{order: 3;}} /* in one column the chart stands before the text */
{s} :is(p, h1, h3, ul, ol, li) {{margin: 0; padding: 0; max-width: none;}}
{s} h1 {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.15; margin: .85rem 0 .6rem; text-wrap: balance;}} {s} header .topic + h1 {{margin-top: .3rem;}}
{s} h3 {{font-size: var(--block-title); font-weight: 600; letter-spacing: -.01em; line-height: 1.3;}}
{s} .answer {{font-size: var(--block-title); font-weight: 600; line-height: 1.5; color: inherit; border-left: 3px solid #111111; padding-left: 1rem; margin: 1.2rem 0 0; text-wrap: pretty;}} {s} > .answer:first-child {{margin-top: .4rem;}}
{s} aside {{background: #f5f5f5; border-radius: 12px; padding: 1.1rem 1.2rem; margin-top: 1.3rem; min-width: 0;}}
{s} aside > h3 + small {{margin-top: .15rem !important;}} {s} aside > figure b {{font-size: var(--block-title);}} {s} aside .means {{margin-top: 1rem; padding-top: .8rem;}}
{s} aside > small {{display: block; margin-top: 1rem; font-size: var(--small); font-weight: 400; line-height: 1.45; color: var(--quiet);}}
{s} aside > figure {{margin: 0; min-height: 12rem;}} {s} aside > figure:has(> .points, > .dots) {{min-height: 0;}}
{s} .bars {{display: grid; gap: 1.1rem; padding-top: 1rem; list-style: none;}} {s} .bars:first-child {{padding-top: 0;}}
{s} aside li {{list-style: none; line-height: 1.4;}}
{s} .bar {{display: flex; align-items: center; gap: .6rem; margin-top: .35rem;}} {s} .bar i {{flex: none; height: 1.1rem; min-width: 3px; border-radius: 0 4px 4px 0;}} {s} .bar b {{font-weight: 600; white-space: nowrap;}}
{s} .events {{padding-top: 1rem; list-style: none;}} {s} .events .bar i {{height: .7rem;}}
{s} .events li {{position: relative; display: grid; grid-template-columns: 3.3rem minmax(0, 1fr); gap: 1.6rem; padding-bottom: 1.05rem;}} {s} .events li:last-child {{padding-bottom: 0;}}
{s} .events time {{font-size: var(--small); font-weight: 600; line-height: 1.6;}}
{s} .events li::before {{content: ""; position: absolute; left: 3.85rem; top: .42rem; width: .5rem; height: .5rem; border-radius: 50%; background: #111111; z-index: 1;}}
{s} .events li:not(:last-child)::after {{content: ""; position: absolute; left: calc(4.1rem - .5px); top: .7rem; bottom: -.5rem; width: 1px; background: #bbbbbb;}}
{s} .body {{margin-top: 1.3rem;}} {s} .body p {{line-height: 1.6; color: inherit; text-wrap: pretty;}} {s} .body p + p {{margin-top: .8rem;}} {s} .body h3 + p {{margin-top: .4rem;}} {s} .body p + h3 {{margin-top: 1.4rem;}}
{s} .limits {{margin-top: 1.4rem; padding-top: 1.1rem; border-top: 1px solid #dedede; font-size: var(--small);}} {s} .limits b, {s} .ends b {{font-weight: 600;}}
{s} .limits p {{margin-top: .2rem; line-height: 1.5; color: var(--quiet);}}
{s} .ends {{margin-top: 1.4rem; font-size: var(--small); line-height: 1.5;}} {s} .ends :is(ul, p) {{color: var(--quiet);}} {s} .ends li {{list-style: none; padding-top: .25rem;}} {s} .ends a {{color: inherit; text-decoration: underline; text-underline-offset: 2px;}} {s} .changed {{padding-top: .6rem;}}
.st-key-stories_page .story.full > .foot {{border-top: 1px solid #dedede; margin-top: 1.6rem; padding-top: 1rem;}} .st-key-stories_page .story .told-by {{margin-top: 1.2rem; color: inherit;}} .told-by b {{display: block; font-weight: 600;}}
@container (min-width: 820px) {{
  .sheet {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); column-gap: 3.2rem; grid-template-rows: auto auto 1fr;}}
  .sheet > * {{grid-column: 1;}} .sheet > header {{grid-row: 1;}} .sheet > .answer {{grid-row: 2;}} .sheet > .body {{grid-row: 3;}} .sheet > .side {{display: block; grid-column: 2; grid-row: 1 / span 3;}}
  {s} aside {{margin-top: 0; padding: 1.3rem 1.4rem;}} {s} .ends {{padding: 0 1.4rem;}}
  {s} h1 {{font-size: var(--opening); letter-spacing: -.03em; margin: 1.1rem 0 .8rem;}} {s} .answer {{margin-top: 1.6rem;}} {s} .body {{margin-top: 1.5rem;}}
}}
@media (max-width: 640px) {{
  .story .whose .logo {{width: 3rem; height: 3rem;}} {s} aside {{padding: 1.1rem 1rem;}}
}}"""
