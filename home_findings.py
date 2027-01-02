"""BullArrow Insights on Home: three findings of our own research, which change every day. insights.py makes them.

Every finding is in the page, and home_page/home.js shows the three of the day, so that they also change on days when nothing is built.
The job that draws Home while the market is open has no data for them: fast_site/build.py leaves them in live.json, and live.py puts them in KEPT.
"""

import html

import pandas as pd
import streamlit as st

import insights
import logos

TITLE = "BullArrow Insights"
SHOWN = 3
FIRST_DAY = "2027-01-02"  # had the first three of ORDER
ORDER = ("Company Fears", "Companies Being Bought", "Industry Sales", "Private Loans", "What Bosses Are Paid For", "Share Dilution Risk", "Realistic Growth", "Fund Reports")
KEPT = None  # the finished cards, where the data isn't
drawn = []  # those that Home showed last, for live.json


def styles(c):
    return f"""
.hf {{display: grid; grid-template-columns: 1.35fr 1fr 1fr; gap: 1rem;}} .hf[hidden], .hf > a:not(.on) {{display: none !important;}}
.st-key-landing .hf > a {{display: flex; flex-direction: column; box-sizing: border-box; min-width: 0; order: var(--at); padding: 1.1rem 1.2rem; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 14px; color: {c["ink"]}; text-decoration: none;}}
@media (hover: hover) {{.hf > a:hover {{border-color: {c["accent"]} !important;}}}} .hf > a:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.hf .from {{display: flex; align-items: center; gap: .5rem; font-size: var(--small); font-weight: 600; line-height: 1.3; color: {c["muted"]};}}
.hf .from::after {{content: ""; flex: none; width: .42rem; height: .42rem; margin-left: auto; border: solid {c["muted"]}; border-width: 1.5px 1.5px 0 0; transform: rotate(45deg);}}
.hf .who {{display: flex; align-items: center; margin-top: .6rem;}} .hf .who .logo {{width: 2.1rem; height: 2.1rem; margin: 0; border-radius: 9px;}} .hf .who .logo + .logo {{margin-left: -.4rem;}}
.st-key-landing .hf h3 {{margin: .6rem 0 0; font-size: var(--block-title); font-weight: 700; line-height: 1.25; letter-spacing: -.015em; text-wrap: balance;}}
.hf .pic {{margin: auto 0; padding: .9rem 0 .3rem;}} .hf .why {{font-size: var(--text); font-weight: 500; line-height: 1.35;}} .hf .when {{margin-top: .3rem !important; font-size: var(--small); line-height: 1.35; color: {c["muted"]};}}
.hf .bars {{display: grid; gap: .7rem; font-size: var(--small); color: {c["muted"]};}} .hf .bars b {{margin-right: .4rem; font-size: var(--block-title); font-weight: 700; letter-spacing: -.02em; color: {c["ink"]};}}
.hf .bars i {{display: block; width: var(--w); min-width: 3px; height: 15px; margin-top: .25rem; border-radius: 0 4px 4px 0; background: {c["bars"]};}} .hf .bars .ink {{background: {c["ink"]};}} .hf .bars .watch {{background: {c["watch_mark"]};}} .hf .bars .down {{background: {c["tag_down"]};}}
.hf .many b {{display: block; font-size: var(--number); font-weight: 700; letter-spacing: -.03em; line-height: 1.1; white-space: nowrap;}} .hf .many small {{font-size: var(--small); color: {c["muted"]};}}
.hf .many div {{display: grid; grid-template-columns: repeat(var(--n), 1fr); gap: var(--gap); margin-top: .6rem;}} .hf .many i {{aspect-ratio: 1; border-radius: 22%; background: {c["line"]};}} .hf .many .y {{background: {c["ink"]};}}
.hf .big, .hf .rise, .hf .lead .in-title {{display: none;}}
.hf .lead .head {{display: flex; align-items: flex-end; gap: 1.1rem;}} .hf .lead .big {{display: block; margin-top: .6rem; font-size: var(--first-number); font-weight: 700; letter-spacing: -.05em; line-height: 1;}}
.hf .lead:has(.rise) .pic > .bars {{display: none;}} .hf .lead .rise {{display: block; width: 100%; overflow: visible;}} .rise text {{font-size: var(--small); fill: {c["muted"]};}} .rise .b {{font-size: var(--block-title); font-weight: 700; fill: {c["ink"]};}}
.rise polygon {{fill: {c["watch_mark"]}; opacity: .2;}} .rise polyline {{fill: none; stroke: {c["watch_mark"]}; stroke-width: 3;}} .rise circle {{fill: {c["watch_mark"]};}}
.hf .lead:has(.big) .who {{order: 1; margin: .2rem 0 .7rem;}} .hf .lead:has(.big) :is(.why, .when) {{order: 2;}} .hf .who small {{margin-right: .5rem; font-size: var(--small); color: {c["muted"]};}} .hf .lead:has(.big) .who .logo + .logo {{margin-left: .4rem;}} .hf > a:not(.lead) .who small {{display: none;}} .hf .lead .many {{max-width: 24rem;}}
@media (max-width: 1000px) and (min-width: 641px) {{.hf {{grid-template-columns: 1fr 1fr;}} .hf .lead {{grid-column: 1 / -1;}}}}
@media (max-width: 640px) {{
  .hf {{grid-template-columns: 1fr 1fr; gap: .6rem;}} .st-key-landing .hf > a {{padding: .85rem;}} .hf .lead {{grid-column: 1 / -1;}} .hf .lead .head {{gap: .8rem;}}
  .st-key-landing .hf > a:not(.lead) h3 {{font-size: var(--text);}} .hf > a:not(.lead) .from {{min-height: 2.2rem; align-items: flex-start;}} .hf > a:not(.lead) .from::after {{margin-top: .3rem;}} .hf > a:not(.lead) .many div {{--n: var(--few) !important;}}
}}
"""


def _write(text):
    return html.escape(str(text).replace("'", "’"))


def _bars(rows):
    most = max(row[2] for row in rows) or 1
    return '<div class="bars">' + "".join(f'<div><b>{_write(value)}</b>{_write(label)}<i class="{tone}" style="--w: {100 * size / most:.1f}%"></i></div>' for value, label, size, tone in rows) + "</div>"


def _squares(some, of, what):
    wide, few = (20, 10) if of > 30 else (9, 6)
    return (f'<div class="many"><b>{some} of {of}</b><small>{_write(what)}</small><div style="--n: {wide}; --few: {few}; --gap: {"3px" if of > 30 else "5px"}" aria-hidden="true">'
            f'{"<i class=y></i>" * some}{"<i></i>" * (of - some)}</div></div>')


def _rise(years, tall=140, wide=360):
    """The share of companies by year, as one line."""
    most = max(share for _, share in years)
    x, y = lambda at: 18 + at * (wide - 48) / (len(years) - 1), lambda share: tall - 26 - share / most * (tall - 58)
    line, last = " ".join(f"{x(at):.0f},{y(share):.1f}" for at, (_, share) in enumerate(years)), len(years) - 1
    marks = "".join(
        f'<circle cx="{x(at):.0f}" cy="{y(share):.1f}" r="{6 if at == last else 3.5}"/><text{" class=b" if at == last else ""} x="{x(at) - (8 if at == last - 1 else 0):.0f}" y="{y(share) - 12:.1f}" text-anchor="middle">{share:.0f}%</text>'
        f'<text x="{x(at):.0f}" y="{tall - 4}" text-anchor="middle">{year}</text>' for at, (year, share) in enumerate(years))
    about = f"Of 100 companies: {', '.join(f'{share:.0f} in {year}' for year, share in years)}"
    return f'<svg class="rise" viewBox="0 0 {wide} {tall}" role="img" aria-label="{about}"><polygon points="{x(0):.0f},{tall - 22} {line} {x(last):.0f},{tall - 22}"/><polyline points="{line}"/>{marks}</svg>'


def picture_html(picture):
    kind, *rest = picture
    if kind == "line":
        return _rise(rest[0]) + _bars(rest[1])
    return _squares(*rest) if kind == "squares" else _bars(rest[0])


def of_day(count, day):
    """The places of the day's three in a list of this length. home_page/home.js has the same sum."""
    first = (pd.Timestamp(day) - pd.Timestamp(FIRST_DAY)).days * SHOWN
    return [(first + at) % count for at in range(min(SHOWN, count))]


def card_html(name, found, address):
    who = "".join(map(logos.picture, found.tickers))
    who = f'<div class="who">{f"<small>{_write(found.said)}</small>" if found.said and who else ""}{who}</div>' if who else ""
    big = f'<span class="big">{_write(found.big)}</span>' if found.big else ""
    return (f'<a href="{html.escape(address, quote=True)}" target="_self" data-plain><div class="from">{_write(name)}</div>{who}<div class="head">{big}<h3>{f"<span class=in-title>{_write(found.big)} </span>" if big else ""}{_write(found.title)}</h3></div>'
            f'<div class="pic">{picture_html(found.picture)}</div>{f"<p class=why>{_write(found.why)}</p>" if found.why else ""}<p class="when">{_write(found.when)}</p></a>')


def cards(pages):
    """Every finding as a card, in their order. pages are those of app.py."""
    if KEPT is not None:
        return KEPT
    found = insights.everything()
    return [card_html(name, found[name].home, pages[name].url_path) for name in ORDER if name in found and found[name].home]


def section_html(made, day, all_insights):
    places = of_day(len(made), day)
    chosen = lambda at: f'class="on{" lead" if at == places[0] else ""}" style="--at: {places.index(at)}" ' if at in places else ""  # noqa: E731
    shown = "".join(f"<a {chosen(at)}{card[3:]}" for at, card in enumerate(made))
    return f'<section class="hb hb-found"><div class="top"><h2>{TITLE}</h2><a href="{all_insights}" target="_self">All Insights</a></div><div class="hf" data-first="{FIRST_DAY}">{shown}</div></section>'


def draw(pages, day):
    drawn[:] = made = cards(pages)
    if made:
        st.html(section_html(made, day, pages["Insights"].url_path))
