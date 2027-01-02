"""The page Is This Growth Realistic? Only drawing happens here: growth_price.py has the sums, growth_odds.py the counts and docs/growth-odds.md the rules."""

import html
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import growth_odds as odds
import growth_price as price
import home_stories
import look
import portfolio_book
import portfolio_store
import tool_data as data
import tool_look
import watchlist_view

TITLE = "Is This Growth Realistic?"
LEAD = "How fast a company has to grow to be worth its price, and how often others did that."
ONE, TWO, OWN, PAST = "One Company", "Two Companies", "Your Stocks", "Past Cases"
START, SECOND = "AAPL", "NVDA"  # the companies of the first visit
QUICK = ("AAPL", "NVDA", "TSLA", "COST", "AMZN")  # one press away
FIRST = 3  # companies in view, the others open with a press
BY_PRICE, BY_HAND = "From the Price", "My Own"
TOOLS = Path(__file__).resolve().parent / "visitor_tools"
SAVE, NEXT = None, None  # fast_site/build.py puts in what saves the figures and the code of the new page, and gives their addresses
_part = st.components.v2.component("offherd_realistic", isolate_styles=False, js=(TOOLS / "realistic_start.js").read_text())
SOURCE = "Yearly reports to the SEC, starts from 2009 on, results up to 2025"


def script():
    """The page of the finished site as one tool. What is drawn below stays on the Streamlit site."""
    return (TOOLS / "realistic.js").read_text().replace('"/* realistic.css */"', json.dumps((TOOLS / "realistic.css").read_text()))


def draw_finished(table, starts, final_pe, c):
    """The finished page: what starts the tool, and one company's answer in words for search engines, browsers without scripts and the day the tool doesn't load."""
    _part(key="realistic", data={"next": NEXT(), "file": SAVE(price.for_tool()), "credit": CREDIT, "example": [lot["ticker"] for lot in portfolio_store.example()[0]]})
    st.html("<style>@media (scripting: enabled) {.block-container:not(.older) #page > :not(:has([data-part=offherd_realistic])) {visibility: hidden;}}</style>")
    ask = Ask(START, table.loc[START], starts.loc[START], final_pe, price.YEARS, price.WANTED / 100)
    st.html(f'<div class="gr gr-answer"><div><h2>{headline(ask)}</h2><p class="gr-lead">{lead(ask)}</p><p class="gr-verdict">{verdict(ask)}</p>{cards_html(ask)}{like_html(ask)}{known_html(ask)}</div>{picture_html(ask, c)}{why_html(ask)}</div>')
    st.html(f'<p class="tl-note">Source: {SOURCE}. Prices of the last close.</p>')


def draw_style(c):
    st.html(f"""<style>
    .st-key-gr_ask {{display: grid !important; grid-template-columns: minmax(0, 1.5fr) minmax(0, .8fr) auto auto; gap: .9rem 1.4rem; align-items: start;}} .st-key-gr_ask > * {{width: auto !important; min-width: 0;}}
    .st-key-gr_ask label p {{white-space: nowrap;}} .st-key-gr_ask button {{min-height: 2.45rem;}} .st-key-gr_ask [class*="st-key-tl_pills"] [data-testid="stButtonGroup"] > div {{padding-right: 0; mask-image: none;}}
    .gr {{color: {c['ink']}; font-size: var(--text); line-height: 1.5;}} .gr :is(p, h2, h3) {{margin: 0; padding: 0;}} .gr small, .gr .gr-small {{color: {c['muted']}; font-size: var(--small); line-height: 1.45;}} .gr b {{font-weight: 600;}} .gr a {{color: {c['link']}; text-decoration: underline; text-underline-offset: 3px;}}
    .gr-rows {{display: grid; gap: .1rem; margin: 0; padding: 0;}} .gr-rows > div {{display: grid; grid-template-columns: 9.5rem minmax(0, 1fr) 3.2rem; gap: .9rem; align-items: center; min-height: 2.1rem; font-size: var(--table); font-variant-numeric: tabular-nums;}} .gr-rows > div > span:last-child {{text-align: right;}}
    .gr-rows i {{display: block; height: 14px; min-width: 3px; width: var(--w); border-radius: 0 4px 4px 0; background: {c['bars']};}} .gr-rows i.none {{visibility: hidden;}} .gr-rows > div:has(em) {{padding: .3rem 0;}} .gr-rows .own i {{background: {c['accent']};}} .gr-rows .own {{font-weight: 600;}} .gr-rows .out i {{background: none; border: 1.5px dashed {c['herd']};}} .gr-rows em {{display: block; color: {c['muted']}; font-size: var(--small); font-style: normal; font-weight: 400; line-height: 1.3;}}
    .gr-say {{margin: 0 0 .9rem !important; max-width: 46em;}} .gr p.gr-more {{margin-top: .9rem; padding-top: .9rem; border-top: 1px solid {c['rule']};}}
    .gr-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.1rem;}}
    .gr-did {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .gr-did :is(th, td) {{padding: .6rem 0 .6rem 1rem; border: 0; border-bottom: 1px solid {c['rule']}; background: none; color: {c['ink']}; text-align: right; font-weight: 400; line-height: 1.35;}} .gr-did thead th {{color: {c['muted']}; font-size: var(--small);}} .gr-did :is(th, td):first-child {{padding-left: 0; text-align: left;}} .gr-did tbody tr:last-child > * {{border-bottom: 0;}}
    .gr-did th:first-child {{width: 36%; hyphens: auto; overflow-wrap: anywhere;}} .gr-did a {{text-decoration: none; font-weight: 600;}} .gr-did a:hover {{text-decoration: underline;}} .gr-did small {{display: block; white-space: nowrap;}}
    .gr-rest summary {{display: flex; align-items: center; justify-content: center; min-height: 2.75rem; border-top: 1px solid {c['rule']}; font-weight: 600; cursor: pointer; list-style: none;}} .gr-rest summary::-webkit-details-marker, .gr-rest[open] summary, .gr-rest thead {{display: none;}}
    .gr-did {{table-layout: fixed;}}
    .gr-limits {{display: grid; gap: .5rem; max-width: 62em;}} .gr-limits h3 {{margin-top: .3rem; font-size: var(--text); font-weight: 600; line-height: 1.4;}} .gr-limits ul {{display: grid; gap: .25rem; margin: 0; padding: 0 0 0 1.2rem;}} .gr-limits li {{margin: 0; padding: 0;}}
    @media (max-width: 900px) {{.gr-two {{grid-template-columns: minmax(0, 1fr);}} .st-key-gr_ask {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}}}}
    @media (max-width: 640px) {{
      .st-key-gr_ask {{grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: .7rem .8rem;}} .st-key-gr_ask :is(input:not([type="range"]), select, .finder, .field) {{height: 2.75rem; min-height: 0;}}
      .st-key-gr_ask button {{min-height: 2.75rem !important; padding: .3rem .6rem !important;}} .st-key-gr_ask label {{font-size: var(--small); white-space: nowrap; min-height: 1.3rem;}}
      .gr-rows > div {{grid-template-columns: 7.8rem minmax(0, 1fr) 2rem; gap: .6rem;}} .gr-did :is(th, td) {{padding-left: .4rem;}} .gr-did th:first-child {{width: 39%;}} .gr-did a {{display: inline-flex; align-items: center; min-height: 2.75rem;}}
    }}
    .st-key-gr_ask {{display: grid !important; grid-template-columns: minmax(0, 24rem) minmax(0, 1fr); gap: .5rem 1.6rem; align-items: end;}} .st-key-gr_ask.two, .st-key-gr_pair {{display: grid !important; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .8rem 3.5rem;}} .st-key-gr_pair > * {{width: auto !important; min-width: 0;}}
    .st-key-gr_quick {{flex-direction: row !important; flex-wrap: wrap; gap: .4rem !important;}} .st-key-gr_quick > * {{width: auto !important; flex: none !important;}} .st-key-gr_quick button {{border: 1px solid {c['line']}; border-radius: 99px; min-height: 2.1rem; padding: .3rem .85rem; background: {c['surface']};}} .st-key-gr_quick button p {{font-size: var(--text); font-weight: 500; white-space: nowrap;}}
    .st-key-gr_sums {{display: grid !important; grid-template-columns: auto auto minmax(0, 11rem) minmax(0, 11rem) minmax(0, 11rem); gap: .8rem 1.6rem; align-items: start;}} .st-key-gr_sums > * {{width: auto !important; min-width: 0;}} .st-key-gr_sums label p {{white-space: nowrap;}} .st-key-gr_sums [class*="st-key-tl_pills"] [data-testid="stButtonGroup"] > div {{padding-right: 0; mask-image: none;}}
    .gr-answer {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); gap: 1.4rem 3.2rem; margin-top: .9rem; padding-top: 1.3rem; border-top: 1px solid {c['line']};}} .gr-answer h2, .gr-half h2 {{font-size: var(--number); font-weight: 700; line-height: 1.2; text-wrap: balance;}} .gr-answer h2 + p, .gr-half h2 + p {{margin-top: .5rem;}}
    .gr .gr-lead {{margin-top: .3rem; color: {c['muted']}; font-size: var(--small);}} .gr .gr-verdict {{margin: .35rem 0 .7rem; font-size: var(--block-title); font-weight: 600; line-height: 1.35;}}
    .gr-cards {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: 1rem 0; border: solid {c['line']}; border-width: 1px 0;}} .gr-cards > div {{padding: .8rem 1.2rem .9rem 0; line-height: 1.4;}} .gr-cards > div + div {{padding-left: 1.2rem; padding-right: 0; border-left: 1px solid {c['line']};}} .gr-cards :is(small, b, span) {{display: block;}} .gr-cards b {{margin: .35rem 0 .3rem; font-size: var(--number); font-weight: 700; line-height: 1.2; font-variant-numeric: tabular-nums;}}
    .gr-cards em {{font-size: var(--text); font-style: normal; font-weight: 400;}} .gr-cards img {{display: block; width: 100%; max-width: 17rem; margin: .1rem 0 .4rem;}}
    .gr-known {{display: grid; margin-top: .9rem;}} .gr-known > div {{display: grid; grid-template-columns: 8.6rem minmax(0, 1fr) 6rem; gap: .8rem; align-items: center; min-height: 1.75rem;}} .gr-known b {{text-align: right; font-weight: 400; white-space: nowrap; font-variant-numeric: tabular-nums;}} .gr-known .need :is(span, b) {{font-weight: 600;}} .gr-known .bar {{position: relative; height: 12px;}} .gr-known i {{position: absolute; inset: 0 auto 0 0; border-radius: 3px; background: {c['bars']};}} .gr-known .need i {{background: color-mix(in srgb, {c['accent']} 45%, {c['surface']});}} .gr-known .need .sure {{background: {c['accent']};}} .gr-known + p {{margin-top: .3rem;}}
    .gr-bars > div {{display: grid; grid-template-columns: 10.5rem minmax(0, 1fr) 3.4rem; gap: .9rem; align-items: center; min-height: 2.3rem;}} .gr-bars i {{display: block; height: 16px; width: var(--w); min-width: 3px; border-radius: 0 4px 4px 0; background: {c['bars']};}} .gr-bars i.up {{background: {c['up']};}} .gr-bars b {{text-align: right;}} .gr-bars + p + .gr-fold {{margin-top: .8rem;}}
    .gr-pic h3 {{font-size: var(--text); font-weight: 600; line-height: 1.4;}} .gr-draw {{position: relative; height: 21rem; margin: .7rem 4.6rem 1.7rem 0;}} .gr-half .gr-draw {{height: 13rem;}} .gr-draw img {{position: absolute; inset: 0; width: 100%; height: 100%; animation: gr-open 1s ease-out;}} @keyframes gr-open {{from {{clip-path: inset(0 100% 0 0);}} to {{clip-path: inset(0);}}}} @media (prefers-reduced-motion: reduce) {{.gr-draw img {{animation: none;}}}} .gr-draw .x, .gr-draw .y {{position: absolute; color: {c['muted']}; font-size: var(--small); line-height: 1.25; white-space: nowrap; font-variant-numeric: tabular-nums;}} .gr-draw .x {{top: calc(100% + .35rem); transform: translateX(-50%);}} .gr-draw .y {{left: calc(100% + .5rem); transform: translateY(-50%); color: {c['ink']}; font-weight: 600;}} .gr-draw .y small {{display: block; font-weight: 400;}} .gr-draw .now {{color: {c['ink']}; font-weight: 600;}}
    .gr-lines {{display: grid; grid-template-columns: repeat(2, minmax(0, max-content)); gap: .3rem 1.8rem; margin: 0 !important; padding: 0 !important; list-style: none; font-size: var(--table);}} .gr-lines li {{display: flex; gap: .6rem; align-items: center; margin: 0; padding: 0; line-height: 1.4;}} .gr-lines i {{flex: none; width: 1.5rem; height: 0; border-top: 3px solid {c['ink']};}} .gr-lines .need {{border-top-style: dashed;}} .gr-lines img {{flex: none; width: 1.5rem; height: .75rem; border-radius: 2px;}}
    .gr-more3 {{grid-column: 1 / -1; display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: .9rem 2.4rem; padding-top: 1.1rem; border-top: 1px solid {c['line']}; line-height: 1.45;}} .gr-more3 p > b:first-child {{display: block;}}
    .gr-table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .gr-table :is(th, td) {{padding: .6rem .9rem; border: 0; border-bottom: 1px solid {c['line']}; border-left: 1px solid {c['line']}; background: none; color: {c['ink']}; text-align: right; font-weight: 400; line-height: 1.35; vertical-align: middle;}} .gr-table :is(th, td):first-child {{border-left: 0; padding-left: 0; text-align: left;}} .gr-table thead th {{color: {c['muted']}; font-size: var(--small); vertical-align: bottom;}} .gr-table tbody tr:last-child > * {{border-bottom: 0;}} .gr-table small {{display: block;}} .gr-table .mine > * {{font-weight: 600; background: {c['tint']};}} .gr-table .mine small {{font-weight: 400;}} .gr-table .mine > :first-child {{padding-left: .6rem;}} .gr-table a {{text-decoration: none; font-weight: 600;}} .gr-table a:hover {{text-decoration: underline;}}
    .st-key-gr_quick button[data-testid="stBaseButton-primary"] {{border-color: {c['ink']} !important; background: {c['tint']} !important; color: {c['ink']} !important;}} .gr-own thead th:nth-child(2) {{text-align: left;}} .gr-lines .gr-track i {{width: 100%; height: auto; border: 0;}} .gr-near {{display: none;}}
    .gr-track {{position: relative; display: block; height: 12px; margin-top: .3rem; background: linear-gradient({c['line']}, {c['line']}) 0 50% / 100% 2px no-repeat;}} .gr-track i {{position: absolute; inset: 1px auto 1px var(--from); width: max(calc(var(--to) - var(--from)), 4px); border-radius: 3px; background: color-mix(in srgb, {c['muted']} 60%, {c['surface']});}} .gr-track::before {{content: ""; position: absolute; left: var(--none); top: 0; bottom: 0; width: 1px; background: {c['muted']};}} .gr-track em {{position: absolute; top: 1px; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: {c['accent']}; box-shadow: 0 0 0 1.5px {c['surface']};}} .gr-key .gr-track {{flex: none; width: 1.5rem; margin: 0;}} .gr-key .gr-track::before {{display: none;}} .gr-key .none {{background: none;}} .gr .gr-key {{margin: 0 0 .5rem !important;}} .gr-track em.over, .gr-track em.under {{border-radius: 0; box-shadow: none; clip-path: polygon(0 0, 100% 50%, 0 100%);}} .gr-track em.under {{clip-path: polygon(100% 0, 0 50%, 100% 100%);}} .gr-zero {{width: 1px; height: 12px; background: {c['muted']};}} .gr-key {{display: flex !important; flex-wrap: wrap;}} .gr-noun {{color: {c['muted']}; font-size: var(--small);}} .gr-table td.wide {{width: 42%; text-align: left;}}
    .gr-draw .start {{position: absolute; transform: translate(-108%, -125%); font-size: var(--small); font-weight: 600;}}
    .gr-up {{color: {c['up']}; font-weight: 600;}} .gr-down {{color: {c['tag_down'] if c['surface'] == '#ffffff' else '#ff8f8f'}; font-weight: 600;}}
    .gr-say b {{font-weight: 600;}} .gr .gr-first {{font-size: var(--block-title); font-weight: 600; line-height: 1.4; margin-bottom: .8rem; max-width: 46em; text-wrap: pretty;}}
    .gr-fold {{border-top: 1px solid {c['line']};}} .gr-fold:first-child {{border-top: 0;}} .gr-fold > summary {{display: flex; align-items: center; justify-content: space-between; min-height: 2.75rem; font-weight: 600; cursor: pointer; list-style: none;}} .gr-fold > summary::-webkit-details-marker {{display: none;}} .gr-fold > summary::after {{content: ""; width: .5rem; height: .5rem; margin-right: .3rem; border: solid {c['muted']}; border-width: 0 2px 2px 0; transform: rotate(45deg);}} .gr-fold[open] > summary::after {{transform: rotate(-135deg);}} .gr-fold > div {{padding: .2rem 0 1.2rem;}} .gr-fold h3 {{margin: 1.2rem 0 .3rem; font-size: var(--text); font-weight: 600;}} .gr-fold ul {{display: grid; gap: .3rem; margin: 0; padding: 0 0 0 1.2rem; max-width: 62em;}} .gr-fold li {{margin: 0; padding: 0;}} .gr-fold .gr-two h3 {{margin-top: 0;}}
    .gr-half {{padding-top: 1.1rem; border-top: 1px solid {c['line']};}}
    .gr-hero {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 1rem 0; border: solid {c['line']}; border-width: 1px 0;}} .gr-hero > div {{padding: .9rem 1.2rem; border-left: 1px solid {c['line']}; line-height: 1.4;}} .gr-hero > div:first-child {{padding-left: 0; border: 0;}} .gr-hero b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.25; font-variant-numeric: tabular-nums;}}
    .gr-go {{display: inline-block; margin: .2rem 0 1rem; padding: .65rem 1.3rem; border-radius: 8px; background: {c['accent']}; color: {c['on_accent']} !important; font-weight: 600; text-decoration: none !important;}}
    @media (max-width: 900px) {{.gr-answer {{grid-template-columns: minmax(0, 1fr);}} .st-key-gr_sums {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}}}}
    @media (max-width: 640px) {{
      .tl-head .page-lead {{display: none;}} .gr-cards > div {{padding-right: .8rem;}} .gr-cards > div + div {{padding-left: .8rem;}} .gr-known > div {{grid-template-columns: 7.2rem minmax(0, 1fr) 5.2rem; gap: .5rem; font-size: var(--small);}} .gr-table td {{white-space: nowrap;}} .gr-bars > div {{grid-template-columns: 8.2rem minmax(0, 1fr) 2.8rem; gap: .6rem;}} .st-key-gr_ask {{grid-template-columns: minmax(0, 1fr); gap: .6rem;}} .st-key-gr_ask .st-key-gr_company label {{position: absolute; clip-path: inset(50%);}} .st-key-gr_quick {{flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; margin-right: -1rem; width: calc(100% + 1rem) !important; padding-right: 1rem;}} .st-key-gr_quick button {{min-height: 2.75rem; padding: .3rem .8rem;}} .st-key-gr_pair {{grid-template-columns: minmax(0, 1fr); gap: 1.2rem;}} .st-key-gr_sums > :has([class*="tl_pills"]) {{grid-column: 1 / -1;}}
      .gr-answer {{gap: 1.1rem; margin-top: .5rem; padding-top: .9rem;}} .gr-draw, .gr-half .gr-draw {{height: 14rem; margin-right: 4.1rem;}} .gr-lines {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .3rem .8rem; font-size: var(--small);}}
      .gr-table :is(th, td) {{padding: .55rem .4rem;}} .gr-table .mine > :first-child {{padding-left: .4rem;}} .gr-table .far {{display: none;}} .gr-near {{display: inline; float: right; font-size: var(--small);}} .gr-near i {{display: inline-block; width: 8px; height: 8px; margin-right: .25rem; border-radius: 50%; background: {c['accent']};}} .gr-table td.wide {{width: 56%;}} .gr-noun.wide-only, .gr-own th img {{display: none !important;}} .gr-own th a {{white-space: nowrap;}} .gr-table a, .gr-did a {{position: relative; display: inline-block; min-height: 0; line-height: 1.3;}} .gr-table a::after, .gr-did a::after {{content: ""; position: absolute; inset: -.7rem 0;}} .gr-did th:first-child {{width: 38%;}} .gr-did th:nth-child(2) {{width: 24%;}} .gr-both {{white-space: nowrap;}} .gr-table :is(th, td) {{padding-left: .3rem; padding-right: .3rem;}} .gr-hero {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}} .gr-hero > div {{padding: .7rem .8rem;}} .gr-hero > div:nth-child(odd) {{padding-left: 0; border-left: 0;}} .gr-hero > div:nth-child(n + 3) {{border-top: 1px solid {c['line']};}}
    }}
    </style>""")


def _write(text):
    return html.escape(str(text).replace("'", "’"))


def money(amount):
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if amount >= size:
            value = amount / size
            return f"${value:,.{0 if value >= 100 and size < 1e12 else 1}f}".removesuffix(".0") + f"\u00a0{word}"
    return f"${amount:,.0f}"


def short(amount):
    return money(amount).replace("\u00a0", " ").replace(" trillion", "T").replace(" billion", "B").replace(" million", "M")


def fitting(table):
    """The stocks whose company the counts can speak for."""
    return table[~table["sector"].isin(odds.LEFT_OUT) & (table["totalRevenue"] >= odds.SIZES[0][1])]


def rows_html(rows):
    """Bars that all start on one line. rows holds (name, small words, out of 100, class)."""
    most = max(value for _, _, value, _ in rows) or 1
    return '<div class="gr-rows">' + "".join(f'<div class="{kind}"><span>{name}{f"<em>{small}</em>" if small else ""}</span><i style="--w: {100 * value / most:.1f}%"{"" if value else ' class="none"'}></i><span>{"&lt;1" if 0 < value < .95 else f"{value:.0f}"}</span></div>' for name, small, value, kind in rows) + "</div>"


def speeds_html(counted, growth):
    rows = []
    for low, high, cases in odds.speeds(counted):
        name = "Shrank" if low is None else f"{low}% or More" if high is None else f"{low}% to {high}%"
        mine = low is not None and low <= growth and (high is None or growth < high)
        rows.append((name, "Your number" if mine else "", odds.share(cases, counted["n"]), "own" if mine else ""))
    rows.append(("Stopped Reporting", "Bought, bankrupt or left", odds.share(counted["gone"], counted["n"]), "out"))
    middle = usual(counted)
    say = f'<p class="gr-say">Half of those still reporting grew less than {middle + 1}% a year.</p>' if middle is not None else '<p class="gr-say">More than half of those still reporting shrank.</p>'
    return say + rows_html(rows)


def usual(counted):
    """The speed that half of those still there stayed under, in whole percent, or None if half of them shrank."""
    there = counted["n"] - counted["gone"]
    return next((x for x in range(odds.MOST) if counted["did"][x] >= there / 2 > counted["did"][x + 1]), None)


def changed_html(counted, growth, size):
    early, late = counted["then"]
    first, last = (odds.in_100(odds.share(part[3][growth], part[2])).lower() for part in (early, late))
    return f'<p class="gr-more"><b>{"It hasn’t changed much." if abs(odds.share(early[3][growth], early[2]) - odds.share(late[3][growth], late[2])) < 3 else "It has changed."}</b> Of all companies with {size} in sales that started from {early[0]} to {early[1]}, {first} in 100 did it. Of those from {late[0]} to {late[1]}, it was {last}.</p>'


def past_html(counted, growth, own, what, size, profit):
    """profit is the same size's counts of profit, for one sentence beside those of sales."""
    found = odds.pasts(counted, growth)
    if len(found) < 2:
        return ""
    slow, fast = found[0][2], found[-1][2]
    if fast > slow * 1.3 and fast - slow >= 2:
        say = "Those that had grown fast before did it more often" + (", but most of them still didn’t." if fast < 50 else ".")
    else:
        say = "Fast growth before made little difference."
    rows = [(title, f"{firms} companies", share, "own" if key == own else "") for key, title, share, _, firms in found]
    other = ""
    gains = odds.pasts(profit, growth) if what == odds.SALES else []
    if len(gains) > 1:
        low, high = gains[0][2], gains[-1][2]
        if gains[-1][0] == "30+" and gains[0][0] == "<5" and abs(high - low) < 4:
            other = f'<p class="gr-more"><b>Profit is different.</b> Whether it had grown fast or slowly before, about {(low + high) / 2:.0f} in 100 grew it {growth}% a year or more.</p>'
    return f'<p class="gr-say">{say}</p>{rows_html(rows)}{other}{changed_html(counted, growth, size)}'


def percent(value, digits=0):
    said = f"{value:.{digits}%}".replace("-", "−")
    return said.lstrip("−-") if float(said.strip("%−-+").replace(",", "") or 0) == 0 else said


def signed(value, market=None):
    """A share's return: red for a loss, green for a gain, but where the market's return stands beside it only for one that beat it. A rounded zero has no color."""
    whole = round(value * 100)
    kind = "down" if whole < 0 else "up" if whole > 0 and (market is None or value > market) else "flat"
    return f'<span class="gr-{kind}">{"+" if whole > 0 else ""}{percent(whole / 100)}</span>'


def few(of_100):
    """A number of 100 as short as a table needs it."""
    return "&lt;1" if of_100 < .95 else f"{of_100:.0f}"


def to(low, high):
    """Two figures as a range, or one where they read the same."""
    return low if low == high else f"{low} to {high}"


def company_html(ticker, stocks, small=""):
    return f'<th scope="row"><a href="stock?stock={quote(ticker)}" target="_self">{_write(home_stories.short_name(stocks["company"][ticker]))}</a>{f"<small>{small}</small>" if small else ""}</th>'


def table_html(head, rows, first=FIRST, kind="gr-table"):
    """The first few rows, the others open with a press."""
    head = f'<thead><tr>{"".join(f"<th{far}>{name}</th>" for name, far in ((name.removeprefix("~"), " class=far" if name.startswith("~") else "") for name in head))}</tr></thead>'
    rest = f'<details class="gr-rest"><summary>Show {len(rows) - first} More</summary><table class="{kind}">{head}<tbody>{"".join(rows[first:])}</tbody></table></details>' if len(rows) > first else ""
    return f'<table class="{kind}">{head}<tbody>{"".join(rows[:first])}</tbody></table>{rest}'


# ---------------------------------------------------------------- what is asked


class Ask:
    """One company with the visitor's assumptions, and everything the page says about it."""

    def __init__(self, ticker, row, one, final_pe, years, wanted, own=None):
        self.ticker, self.row, self.one, self.final_pe, self.years, self.wanted = ticker, row, one, final_pe, years, wanted
        self.name, self.what, self.by_hand = home_stories.short_name(row["company"]), one["what"], own is not None
        self.noun = "profit" if self.what == odds.PROFIT else "sales"
        self.growth = own if self.by_hand else price.needed(one, years, wanted, final_pe)
        self.amount = one["profit"] if self.what == odds.PROFIT else one["sales"]
        self.goal = self.amount * (1 + self.growth) ** years
        self.size = odds.size_of(one["sales"])
        self.past = price.past_of(self.what, years, self.size, row.get("revenueGrowth3y"))
        self.of_100 = price.reached(self.what, years, self.size, self.past, self.growth)
        self.usual = one["usual"] if pd.notna(one["usual"]) else None
        self.kept = price.needed(one, years, wanted, self.usual) if self.usual else None
        self.two = self.usual is not None and not self.by_hand and percent(self.kept) != percent(self.growth)  # two answers, one for each P/E at the end
        self.usual_100 = price.reached(self.what, years, self.size, self.past, self.kept) if self.two else self.of_100

    @property
    def range(self):
        """The growth it needs, slowest first: at its usual P/E and at that of large companies."""
        return sorted((self.growth, self.kept)) if self.two else [self.growth] * 2

    @property
    def rate(self):
        return to(*map(percent, self.range))

    @property
    def odds(self):
        """How many of 100 did it, in the order of the growth: those for the slower one first."""
        return (self.usual_100, self.of_100) if self.two and self.kept < self.growth else (self.of_100, self.usual_100)

    @property
    def number(self):
        """The same for a sentence."""
        many, less = self.odds
        return "fewer than 1" if many < .95 else f"at most {many:.0f}" if less < .95 else to(f"{many:.0f}", f"{less:.0f}")

    @property
    def short(self):
        return to(*map(few, self.odds))

    @property
    def like(self):
        return price.like(self.what, self.years, self.size, self.past)


def headline(ask):
    noun, owner, (low, high) = "Profit" if ask.what == odds.PROFIT else "Sales", _write(home_stories.possessive(ask.name)), ask.range
    if ask.by_hand:
        return f"{_write(ask.name)} Growing {percent(ask.growth)} a Year for {ask.years} Years"
    if high < -price.HOLDS:
        return f"{owner} Price Would Fit {noun} Falling {to(percent(-high), percent(-low))} a Year"
    if high <= price.HOLDS:
        return f"{owner} Price Doesn’t Need {noun} to Grow"
    return f"{owner} Price Needs {'up to ' if low <= price.HOLDS and ask.two else ''}{percent(high) if low <= price.HOLDS else ask.rate} More {noun} a Year"


def verdict(ask):
    """How the growth compares with what the company did and what analysts expect, without a word on whether to buy."""
    low, high = ask.range
    known = [one for one in ((f"its past {ask.one['counted']:.0f} years", f"its past {ask.one['counted']:.0f} years", ask.one["past"]), ("analysts expect", "analysts’ forecasts", ask.one["expected"])) if pd.notna(one[2])]
    apart = [("more than " if low > value + .005 else "less than ") + who for who, _, value in known if low > value + .005 or high < value - .005]
    inside = [(who, name, value) for who, name, value in known if low <= value + .005 and high >= value - .005]
    if inside and not ask.two:
        apart += [f"about {who}".replace("about analysts", "about what analysts") for who, _, _ in inside]
        inside = []
    said = [f"That is {', and '.join(apart)}."] if apart else []
    if inside:
        names, slow = " and ".join(name for _, name, _ in inside), max(value for _, _, value in inside) < low + (high - low) / 4
        said.append(f"{names[0].upper()}{names[1:]} {'reach only the low end of that' if slow else 'fall inside that range'}.")
    if said:
        return " ".join(said)
    return f"{ask.number[0].upper()}{ask.number[1:]} in 100 companies like it did {'at least ' if high <= price.HOLDS else ''}that."


def lead(ask):
    """What the answer rests on, right below it."""
    if ask.by_hand:
        return f"It would go from {money(ask.amount)} to {money(ask.goal)} of {ask.noun}."
    today = f", {price.pe_of(ask.one):.0f} now" if ask.one["measure"] == "eps" else ""
    return f"To earn {percent(ask.wanted)} a year over {ask.years} years. P/E is the price per $1 of profit{today}."


DOTS = 25  # in a row


def _dots(many):
    """100 companies as dots, dark for those that did it. As an image, so that site.css turns it for a dark screen."""
    many = round(many)
    dots = "".join(f'<circle cx="{at % DOTS * 10 + 5}" cy="{at // DOTS * 10 + 5}" r="3.9" fill="{"#111" if at < many else "#cfcfcf"}"/>' for at in range(100))
    return look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {DOTS * 10} {1000 // DOTS}">{dots}</svg>', f"{many} of 100")


def cards_html(ask):
    """One answer for each P/E that the share may have at the end."""
    large, now = price.starts()[0], round(price.pe_of(ask.one)) if ask.one["measure"] == "eps" else None
    goes = lambda then: "Is" if now is None else "Falls to" if round(then) < now else "Rises to" if round(then) > now else "Stays at"
    cards = [(f"If P/E {goes(ask.final_pe)} {ask.final_pe:.0f}", "like large companies" if round(ask.final_pe) == round(large) else "your number", ask.growth, ask.of_100)]
    if ask.two:
        cards.insert(0 if ask.kept < ask.growth else 1, (f"If P/E {goes(ask.usual)} {ask.usual:.0f}", "its usual one", ask.kept, ask.usual_100))
    if ask.by_hand:
        cards = [("Your Number", f"over {ask.years} years", ask.growth, ask.of_100)]
    return '<div class="gr-cards">' + "".join(f'<div>{title}<small>{small}</small><b>{percent(value)} <em>a year</em></b>{_dots(many)}<span>{few(many)} in 100 did {"it" if value > price.HOLDS else "at least that"}</span></div>' for title, small, value, many in cards) + "</div>"


def known_html(ask):
    """The growth it needs beside what is known about its growth, as bars on one scale."""
    one, grew = ask.one, "profit per share" if ask.one["measure"] == "eps" and ask.what == odds.PROFIT else ask.noun
    low, high = ask.range
    rows = [("Your Number" if ask.by_hand else "Price Needs", low, high, "need")]
    rows += [(f"Past {one['counted']:.0f} Years", min(one["past"], 0), max(one["past"], 0), "")] if pd.notna(one["past"]) else []
    rows += [("Analysts, 2 Years", min(one["expected"], 0), max(one["expected"], 0), "")] if pd.notna(one["expected"]) else []
    usual = price.middle(ask.what, ask.years, ask.size, ask.past)
    rows.append(("Typical Company", min(usual, 0), max(usual, 0), ""))
    least, most = max(min(0, *(row[1] for row in rows)), -.5), min(max(row[2] for row in rows), 1)
    at = lambda value: 100 * (min(max(value, least), most) - least) / max(most - least, .01)
    drawn = ""
    for name, start, end, kind in rows:
        start_at, value = 0 if kind and low > 0 else start, to(percent(start), percent(end)) if kind else percent(start or end)
        solid = f'<i class="sure" style="left: {at(0):.1f}%; width: {max(at(low) - at(0), .8):.1f}%"></i>' if kind and low > 0 else ""
        drawn += f'<div class="{kind}"><span>{name}</span><span class="bar"><i style="left: {at(start_at):.1f}%; width: {max(at(end) - at(start_at), .8):.1f}%"></i>{solid}</span><b>{value}</b></div>'
    note = f"Past and analysts’ figures: {grew}." if pd.notna(one["past"]) or pd.notna(one["expected"]) else ""
    return f'<div class="gr-known">{drawn}</div><p class="gr-small">Growth of {ask.noun} a year. {note}</p>'


def like_html(ask):
    """Which companies are meant, right below the claim about them."""
    counted = odds.group(ask.what, ask.years, ask.size)
    counted = counted["past"][ask.past] if ask.past else counted
    return f'<p class="gr-small" style="margin-top: .5rem">Like it: {counted["firms"]:,} {ask.like.rstrip(",")}, each counted from every year since 2009.</p>'


# ---------------------------------------------------------------- the picture

WIDE, TALL = 1000, 420
WIDE_AND_NARROW = ("#c6c6c6", "#969696")  # shades that also part from each other and the page when site.css turns them for a dark screen


def _swatch(color):
    """A piece of the picture's shade for the words below it, as an image too, so that it changes with it on a dark screen."""
    return look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 12"><rect width="24" height="12" fill="{color}"/></svg>', "")


def _drawing(c, areas, lines, today):
    """The picture as an image. areas are the outlines of the shaded parts, the widest first, lines holds (points, "own" or "goal")."""
    path = lambda points: "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in points)
    shades = "".join(f'<path d="{path(points)}Z" style="fill:{shade}"/>' for points, shade in zip(areas, WIDE_AND_NARROW))
    drawn = "".join(f'<path d="{path(points)}" stroke="{c["ink"]}" stroke-width="{3.5 if kind == "own" else 3}"{"" if kind == "own" else " stroke-dasharray='7 6'"}/>' for points, kind in lines)
    axes = f'<path d="M{today:.0f} 0V{TALL}" stroke="{c["line"]}"/><path d="M0 {TALL}H{WIDE}" stroke="{c["edge"]}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {TALL}" preserveAspectRatio="none"><style>path{{fill:none;stroke-linejoin:round;vector-effect:non-scaling-stroke}}</style>{shades}{axes}{drawn}</svg>'


def _between(paths, ahead, low, high):
    """For each year, where the companies between low and high of 100 stood, of those that still reported. All start at 100."""
    years = [sorted(path[year] for _, path in paths if len(path) > year and path[year] is not None) for year in range(ahead)]
    place = lambda values, share: values[round(share / 100 * (len(values) - 1))]
    return [(0, 100), *((year, place(values, low)) for year, values in enumerate(years, 1))], [(0, 100), *((year, place(values, high)) for year, values in enumerate(years, 1))]


def _reading(ask, fastest, wide, narrow):
    """What the picture says, in one line."""
    end, line = 100 * (1 + fastest) ** ask.years, "Your line" if ask.by_hand else "The upper line" if ask.two else "The dashed line"
    where = "ends above where 90 of 100 ended" if end > wide else "ends above where 75 of 100 ended" if end > narrow else "stays inside the darker middle, where half of them ended" if end > 100 else "asks for no growth"
    return f'<p class="gr-small">{line} {where}.</p>'


def picture_html(ask, c, words=True):
    """The company's own past, then where 100 companies like it stood in the years after, as if each had started from its size today."""
    paths, before = price.lines(ask.what, ask.years, ask.size, ask.past), list(ask.one["before"])
    back, ahead, owner = len(before), ask.years, _write(home_stories.possessive(ask.name))
    wide, narrow = _between(paths, ahead, 10, 90), _between(paths, ahead, 25, 75)
    goals = sorted({ask.growth, ask.kept} if ask.two else {ask.growth}, reverse=True)
    top = max(ask.amount * (1 + goals[0]) ** ahead * 1.12, ask.amount * wide[1][-1][1] / 100 * 1.05, ask.amount * 1.5, *(value * 1.05 for value in before or [0]))
    x = lambda year: (year + back) / (back + ahead) * WIDE  # today is year 0, and the last full year stands one before it
    y = lambda amount: TALL - max(min(amount, top * 1.3), 0) / top * TALL
    areas = [[(x(year), y(ask.amount * value / 100)) for year, value in [*low, *reversed(high)]] for low, high in (wide, narrow)]
    lines = [([(year, ask.amount * (1 + growth) ** year) for year in range(ahead + 1)], "goal") for growth in goals]
    if before:
        lines.append(([*((at - back, amount) for at, amount in enumerate(before)), (0, ask.amount)], "own"))
    lines = [([(x(year), y(amount)) for year, amount in points], kind) for points, kind in lines]
    now, gone, shades = pd.Timestamp.now().year, sum(growth is None for growth, _ in paths), look.LIGHT if c["ink"].startswith("var") else c
    said = f"{ask.name}: {ask.noun} now {money(ask.amount)}. Its price needs {' or '.join(money(ask.amount * (1 + growth) ** ahead) for growth in goals)} in {ahead} years."
    image = look.svg_image(_drawing(shades, areas, lines, x(0)), said)  # an image can't read the site's shades; site.css turns it for a dark screen
    marks = f'<span class="x now" style="left: {x(0) / WIDE:.1%}{"" if back else "; transform: none"}">Now</span><span class="x" style="left: {x(ahead) / WIDE:.1%}">{now + ahead}</span>' + (f'<span class="x" style="left: 0; transform: none">{now - back}</span>' if back else "")
    ends = [(ask.amount * (1 + growth) ** ahead, "yours" if ask.by_hand else f"at P/E {ask.final_pe if growth == ask.growth else ask.usual:.0f}") for growth in goals]
    heights = [y(amount) / TALL * 100 for amount, _ in ends]
    if len(heights) == 2 and heights[1] - heights[0] < 15:  # so that no two names cover each other
        heights = [sum(heights) / 2 - 7.5, sum(heights) / 2 + 7.5]
    marks += f'<span class="start" style="left: {x(0) / WIDE:.1%}; top: {y(ask.amount) / TALL:.1%}">{short(ask.amount)}</span>' if back else ""
    marks += "".join(f'<span class="y" style="top: {min(max(height, 4), 94):.1f}%">{short(amount)}<small>{small}</small></span>' for (amount, small), height in zip(ends, heights))
    key = f'<ul class="gr-lines">{f"<li><i></i>{owner} {ask.noun}</li>" if before else ""}<li><i class="need"></i>{"Your number" if ask.by_hand else "Price needs"}</li><li>{_swatch(WIDE_AND_NARROW[1])}Half ended here</li><li>{_swatch(WIDE_AND_NARROW[0])}80 of 100 here</li></ul>'
    title = f"<h3>What 100 Companies Like It Did Next</h3>{_reading(ask, goals[0], wide[1][-1][1], narrow[1][-1][1])}" if words else ""
    note = f'<p class="gr-small" style="margin-top: .6rem">Real companies since 2009, as if each had started from {owner} {ask.noun} today, {money(ask.amount)}. History, not a forecast.{f" {gone} stopped reporting." if gone else ""}</p>' if words else ""
    return f'<div class="gr-pic">{title}<div class="gr-draw">{image}{marks}</div>{key}{note}</div>'


# ---------------------------------------------------------------- one company


def why_html(ask):
    """Short answers under the picture."""
    one, said = ask.one, []
    if not ask.by_hand and ask.range[1] < price.HOLDS and ask.one["measure"] == "eps":
        said.append(("Why So Little", f"Buyers pay ${price.pe_of(one):.0f} for each $1 of its yearly profit, less than the ${ask.final_pe:.0f} for large companies. That often means they doubt the profit will last."))
    if ask.one["thin"]:
        said.append(("Why We Count Sales", f"It keeps only {percent(one['profit'] / one['sales'])} of its sales as profit. A thin profit can double or vanish in a year, so we count sales, as if that share stayed the same."))
    elif one["measure"] != "eps":
        said.append(("Why We Count Sales", f"It has little or no profit today. The sums assume that it keeps {percent(one['margin'])} of its sales as profit in the end, like large companies in its sector."))
    if one["adjusted"] and one["measure"] == "eps":
        said.append(("Where the Sums Start", "Its reported profit has large one-time items, so we start from what analysts expect for this fiscal year."))
    return f'<div class="gr-more3">{"".join(f"<p><b>{title}</b>{text}</p>" for title, text in said[:3])}</div>' if said else ""


def group_name(one):
    return f"Under {percent(one['to'])}" if one["from"] is None else f"{percent(one['from'])} or More" if one["to"] is None else f"{percent(one['from'])} to {percent(one['to'])}"


def before_html(ask):
    """What came of past prices that needed as much: three bars, and all groups for who wants them."""
    groups, own = price.past_prices(ask.years, ask.growth)
    mine, whole = groups[own], price.paths()["asked"][str(ask.years)]
    did = round(100 * mine["did"] / mine["n"])
    bars = [(f"{did} That Did", mine["yes"]["ret"]), (f"{100 - did} That Didn’t", mine["no"]["ret"]), ("S&amp;P 500", mine["spy"])]
    most = max(max(value for _, value in bars), .01)
    drawn = "".join(f'<div><span>{name}</span><i class="{"up" if value > mine["spy"] else ""}" style="--w: {100 * max(value, 0) / most:.0f}%"></i><b>{signed(value, mine["spy"])}</b></div>' for name, value in bars)
    rows = [f'<tr><th scope="row">{group_name(one)}</th><td>{100 * one["did"] / one["n"]:.0f} in 100</td><td>{signed(one["yes"]["ret"], one["spy"])}<small>{one["yes"]["beat"]:.0%} beat the S&amp;P 500</small></td><td>{signed(one["no"]["ret"], one["spy"])}<small>{one["no"]["beat"]:.0%} beat it</small></td></tr>' for one in groups]
    return f"""<p class="gr-first">{did} of 100 companies grew as fast as needed. This is what their shares made a year:</p><div class="gr-bars">{drawn}</div>
    <p class="gr-small" style="margin-top: .6rem">Growth of profit over {ask.years} years, since 2009. The typical share, with dividends. Shares that no longer trade are missing, so it looks better than it was.</p>
    <details class="gr-fold"><summary>Prices That Needed Less or More</summary><div>{table_html(("Growth the Price Needed", "Delivered It", "Shares a Year if They Did", "If They Didn’t"), rows, 9)}<p class="gr-small" style="margin-top: .6rem">{whole['n']:,} cases from {whole['firms']:,} companies.</p></div></details>"""


def names_html(found, stocks, noun):
    def share(row):
        return f"<td>{signed(*row[6])}<small>S&amp;P {percent(row[6][1])}</small></td>" if row[6] else "<td>–</td>"
    return table_html(("Company", noun.capitalize(), "Growth a Year", "Share a Year"), [f"""<tr>{company_html(row[0], stocks, f"{row[1][:4]} to {row[3][:4]}")}<td class="gr-both">{short(row[2])}<br>to {short(row[4])}</td><td><b>{percent(row[5])}</b></td>{share(row)}</tr>""" for row in found], kind="gr-did")


def examples_html(ask, stocks):
    """Known companies behind the count."""
    did, fell = ([row for row in rows if row[0] in stocks.index][:20] for rows in price.named(ask.what, ask.years, ask.size, ask.past, ask.growth))
    parts = [f"<div><h3>{title}</h3>{names_html(rows, stocks, ask.noun)}</div>" for title, rows in ((f"Grew {percent(ask.growth)} a Year or More", did), ("Didn’t, in Their Slowest Years", fell)) if rows]
    note = f'<p class="gr-small" style="margin-top: .8rem">Companies like {_write(ask.name)}. {"Profit counts as reported, so some leapt from a bad year or a one-time gain. " if ask.what == odds.PROFIT else ""}A share can do well without fast growth, as many things move a price.</p>'
    return f'<details class="gr-fold"><summary>Companies That Did It, and That Didn’t</summary><div><div class="gr-two">{"".join(parts)}</div>{note}</div></details>' if parts else ""


CREDIT = ("Checking a forecast against what companies really did is an old idea. We took it from Michael J. Mauboussin, who wrote <i>The Base Rate Book</i> with Dan Callahan and Darius Majd (Credit Suisse, 2016). "
          "Reading the growth out of a share’s price follows <i>Expectations Investing</i> by Mauboussin and Alfred Rappaport (revised 2021). The counts here are our own, and they had no part in this page.")


def draw_folds(ask, stocks):
    counted = odds.group(ask.what, ask.years, ask.size)
    like, growth = counted["past"][ask.past] if ask.past else counted, min(max(round(ask.growth * 100), odds.LEAST), odds.MOST)
    size = odds.group_name(ask.what, ask.years, ask.size)
    past = past_html(counted, growth, ask.past, ask.what, size, odds.group(odds.PROFIT, ask.years, ask.size))
    speeds = f"<div><h3>How Fast They Grew over {ask.years} Years, of 100</h3>{speeds_html(like, growth)}</div>"
    many, kept = price.years_at(ask.one, price.STEADY, ask.wanted, ask.final_pe), price.reached(ask.what, 10, ask.size, None, price.STEADY)
    years = f"<p class='gr-say'>Said in years: the price pays for about {many:.0f} years of 15% growth. Of 100 companies its size, {few(kept)} kept that up for 10 years.</p>" if many and not ask.by_hand else ""
    lasts = f"<div><h3>Does Fast Growth Last? How Many of 100 Grew {growth}% a Year, by Their Three Years Before</h3>{past}</div>" if past else ""
    with blocks.block("gr_limits"):
        st.html(f"""<div class="gr">{examples_html(ask, stocks)}<details class="gr-fold"><summary>More Counts</summary>{years}<div class="gr-two">{speeds}{lasts}</div></details>
        <details class="gr-fold"><summary>How We Count, and What It Can’t Say</summary><div><ul>
        <li>None of this says what {_write(ask.name)} will do. A new product or a boom can make any company the exception.</li>
        <li>The growth a price needs is arithmetic. It moves a lot with the return you want and the P/E at the end, so try others above. The same sums stand on each stock’s page.</li>
        <li>{like['n']:,} cases from {like['firms']:,} companies stand behind the number of 100. A company counts once for each year it could start from, so cases overlap and prove less than their number suggests.</li>
        <li>For sales, companies are also matched by how fast they had grown. For profit that made no difference, so only their size counts.</li>
        <li>Companies that were bought, went bankrupt or left stay in that number. They count as not having done it.</li>
        <li>Growth from buying other companies counts, and so does inflation. Profit is the whole company’s; if it buys back shares, profit per share grows faster.</li>
        <li>Banks, insurers, property companies and foreign companies with other reports are left out.</li></ul>
        <h3>Where the Idea Comes From</h3><p style="max-width: 62em">{CREDIT}</p></div></details></div>""")


def _whole(name, fallback, low, high):
    try:
        return min(max(round(float(st.query_params.get(name, fallback))), low), high)
    except (ValueError, OverflowError):
        return fallback


def _pick(ticker):
    st.session_state["gr_company"] = ticker


def draw_one(table, starts, final_pe, stocks, c):
    names = sorted(starts.index)
    asked = st.query_params.get("company", START).upper()
    years, wanted, pe = _whole("years", price.YEARS, 1, 99), _whole("want", price.WANTED, 1, 30), _whole("pe", final_pe, 3, 100)
    years = years if years in odds.YEARS else price.YEARS
    own = _whole("growth", 20, odds.LEAST, odds.MOST) if "growth" in st.query_params else None
    with blocks.block("gr_main"):
        with st.container(key="gr_ask"):
            ticker = st.selectbox("Company", names, index=names.index(asked if asked in starts.index else START), key="gr_company", format_func=data.name_of())
            with st.container(key="gr_quick"):
                for one in QUICK:
                    if one in starts.index:
                        st.button(home_stories.short_name(table["company"][one]), key=f"gr_go_{one}", type="primary" if one == ticker else "secondary", on_click=_pick, args=(one,))
        result = st.container()
        changed = (years, wanted, pe) != (price.YEARS, price.WANTED, round(final_pe)) or own is not None
        with st.expander("Try Your Own Numbers", expanded=changed), st.container(key="gr_sums"):
            with st.container(key="tl_pills_gr_by"):
                by = st.segmented_control("Growth", [BY_PRICE, BY_HAND], default=BY_PRICE if own is None else BY_HAND, required=True, key="gr_by")
            with st.container(key="tl_pills_gr_years"):
                years = st.segmented_control("Years", list(odds.YEARS), default=years, required=True, key="gr_years")
            if by == BY_HAND:
                own = int(st.number_input("Yearly Growth %", odds.LEAST, odds.MOST, own or 20, 1, key="gr_growth"))
            else:
                own = None
                wanted = int(st.number_input("Return a Year, %", 1, 30, wanted, 1, key="gr_want"))
                pe = int(st.number_input("P/E at the End", 3, 100, pe, 1, key="gr_pe"))
        st.query_params["company"] = ticker
        for key, value, usual in (("years", years, price.YEARS), ("want", wanted, price.WANTED), ("pe", pe, round(final_pe)), ("growth", own, None)):
            if value == usual or own is not None and key in ("want", "pe"):
                st.query_params.pop(key, None)
            else:
                st.query_params[key] = str(value)
        ask = Ask(ticker, table.loc[ticker], starts.loc[ticker], float(pe), years, wanted / 100, None if own is None else own / 100)
        with result:
            st.html(f'<div class="gr gr-answer"><div><h2>{headline(ask)}</h2><p class="gr-lead">{lead(ask)}</p><p class="gr-verdict">{verdict(ask)}</p>{cards_html(ask)}{like_html(ask)}{known_html(ask)}</div>{picture_html(ask, c)}{why_html(ask)}</div>')
    if not ask.by_hand:
        groups, own_group = price.past_prices(ask.years, ask.growth)
        possessive = home_stories.possessive(ask.name)
        with blocks.block("gr_before", "Did Prices Like This Pay Off?", f"All US companies we count, small ones too, whose price needed {group_name(groups[own_group]).lower()} a year, as {possessive} does{f" at a P/E of {ask.final_pe:.0f}" if ask.two else ""}."):
            st.html(f'<div class="gr">{before_html(ask)}</div>')
    draw_folds(ask, stocks)
    return ask


# ---------------------------------------------------------------- two companies


def draw_two(table, starts, final_pe, stocks, c):
    names, chosen = sorted(starts.index), []
    with blocks.block("gr_both"):
        with st.container(key="gr_pair"):
            for key, label, usual in (("company", "Company", START), ("with", "Compared With", SECOND)):
                asked = st.query_params.get(key, usual).upper()
                chosen.append(st.selectbox(label, names, index=names.index(asked if asked in starts.index else usual), key=f"gr_two_{key}", format_func=data.name_of()))
                st.query_params[key] = chosen[-1]
        first, second = (Ask(ticker, table.loc[ticker], starts.loc[ticker], final_pe, price.YEARS, price.WANTED / 100) for ticker in chosen)
        more, less = sorted((first, second), key=lambda ask: ask.of_100)
        if chosen[0] != chosen[1]:
            same = abs(more.of_100 - less.of_100) < 2
            say = "Both prices ask for something about as rare." if same else f"{_write(home_stories.possessive(more.name))} price asks for more. At a P/E of {final_pe:.0f}, {few(more.of_100).replace("&lt;1", "fewer than 1")} in 100 companies like it did what it needs, against {few(less.of_100)} for {_write(less.name)}."
            st.html(f'<div class="gr"><p class="gr-first" style="margin: .6rem 0 0">{say}</p></div>')
        rate = lambda value: percent(value) if pd.notna(value) else "–"
        rows = [(f"Needs at a P/E of {final_pe:.0f}", lambda ask: f"<b>{percent(ask.growth)}</b><small>{few(ask.of_100)} in 100 did it</small>"), ("Needs at Its Usual P/E", lambda ask: f"<b>{percent(ask.kept)}</b><small>{few(price.reached(ask.what, ask.years, ask.size, ask.past, ask.kept))} in 100 did it</small>" if ask.usual else "–"), ("Grew in the Past", lambda ask: rate(ask.one["past"])), ("Analysts Expect", lambda ask: rate(ask.one["expected"])),
                ("P/E Now", lambda ask: f"{price.pe_of(ask.one):.0f}" if ask.one["measure"] == "eps" else "No steady profit"), ("Its Usual P/E", lambda ask: f"{ask.usual:.0f}" if ask.usual else "–")]
        body = "".join(f'<tr><th scope="row">{name}</th><td>{write(first)}</td><td>{write(second)}</td></tr>' for name, write in rows)
        st.html(f'<div class="gr"><table class="gr-table"><thead><tr><th>A Year, for Five Years</th><th>{_write(first.name)}</th><th>{_write(second.name)}</th></tr></thead><tbody>{body}</tbody></table></div>')
        st.html(f'<p class="tl-note">For a return of {price.WANTED}% a year, with the P/E at the end at {final_pe:.0f}, like large companies now, or at its usual one. A price that asks for more isn’t a worse one: the company may deliver. Each picture below has its own scale.</p>')
    if chosen[0] == chosen[1]:
        st.html('<p class="tl-note">Choose another company to compare.</p>')
    for place, ask in zip(st.columns(2), (first, second)[:len(set(chosen))]):
        with place, blocks.block(f"gr_side_{ask.ticker}", f"100 Companies Like {ask.name}", f"{ask.noun.capitalize()} now: {short(ask.amount)}.", fill=True):
            st.html(f'<div class="gr gr-half" style="border: 0; padding: 0">{picture_html(ask, c, words=False)}</div>')


# ---------------------------------------------------------------- the visitor's own stocks


def own_stocks(stocks):
    """(tickers in the portfolio and on the watchlist, whether they are only an example)."""
    portfolio_store.restore(stocks)
    lots = portfolio_store.lots() if portfolio_store.is_ready() else []
    mine = [lot["ticker"] for lot in lots if not portfolio_book.is_custom(lot)] + watchlist_view.saved_list(set(stocks.index))
    return (list(dict.fromkeys(mine)), False) if mine else ([lot["ticker"] for lot in portfolio_store.example()[0]], True)


def draw_own(table, starts, final_pe, stocks):
    mine, example = own_stocks(stocks)
    asks = sorted((Ask(ticker, table.loc[ticker], starts.loc[ticker], final_pe, price.YEARS, price.WANTED / 100) for ticker in mine if ticker in starts.index), key=lambda ask: (round(ask.of_100), -ask.growth))
    left = [home_stories.short_name(stocks["company"][ticker]) if ticker in stocks.index else ticker for ticker in mine if ticker not in starts.index]
    title, note = ("Example, Not Your Own Stocks", "This is what you see here once you add your own.") if example else ("What Your Stocks’ Prices Need", "From your portfolio and watchlist, the hardest to reach first.")
    with blocks.block("gr_own", title, note):
        go = '<a class="gr-go" href="portfolio" target="_self">Add Your Stocks</a>' if example else ""
        if not asks:
            st.html(f'<div class="gr">{go}<p>None of your stocks can be counted here. Funds, banks, property companies and foreign companies with other reports are left out.</p></div>')
            return
        first, last = asks[0], asks[-1]
        first_did = few(first.of_100).replace("&lt;1", "fewer than 1")
        say = f"{_write(home_stories.possessive(first.name))} price needs the rarest growth: {percent(first.growth)} a year at a P/E of {final_pe:.0f}, which {first_did} in 100 companies like it reached." + (f" {_write(home_stories.possessive(last.name))} asks for the least: at a P/E of {final_pe:.0f}, {few(last.of_100)} in 100 did it." if len(asks) > 1 else "")
        rate = lambda value: percent(value) if pd.notna(value) else "–"
        known = [value for ask in asks for value in (*ask.range, ask.one["expected"]) if pd.notna(value)]
        least, most = max(min(0, *known), -.3), min(max(known), .6)
        at = lambda value: f"{100 * (min(max(value, least), most) - least) / (most - least):.1f}%"
        track = lambda ask: f'<span class="gr-track" style="--none: {at(0)}; --from: {at(ask.range[0])}; --to: {at(ask.range[1])}"><i></i>{f"""<em{" class=over" if ask.one["expected"] > most else " class=under" if ask.one["expected"] < least else ""} style="left: {at(ask.one["expected"])}"></em>""" if pd.notna(ask.one["expected"]) else ""}</span>'
        rows = [f'<tr>{company_html(ask.ticker, stocks)}<td class="wide"><b>{ask.rate}</b> <span class="gr-noun{"" if ask.noun == "sales" else " wide-only"}">{ask.noun}</span><span class="gr-near">{f"<i></i>{rate(ask.one['expected'])}" if pd.notna(ask.one["expected"]) else ""}</span>{track(ask)}</td><td>{ask.short}</td><td class="far">{rate(ask.one["expected"])}</td><td class="far">{rate(ask.one["past"])}</td></tr>' for ask in asks]
        st.html(f'<div class="gr"><p class="gr-first">{say}</p>{go}<ul class="gr-lines gr-key"><li><span class="gr-track" style="--none: 0%; --from: 0%; --to: 100%"><i></i></span>Price needs</li><li><span class="gr-track none"><em style="left: 50%"></em></span>Analysts expect</li><li><b class="gr-zero"></b>0%</li></ul>{table_html(("Company", "Growth a Year", "Of 100, Did It", "~Analysts Expect", "~Past"), rows, 12, "gr-table gr-own")}</div>')
        st.html(f'<p class="tl-note" style="margin-top: .8rem">Growth of profit where no other word stands, over five years, for a return of {price.WANTED}% a year, with the P/E at the end at {final_pe:.0f}, like large companies now, or at its usual one. Analysts’ figure is for the next two years; an arrow stands for one beyond the line.{f" Not counted: {_write(", ".join(left))}." if left else ""} It describes prices and doesn’t tell you what to do.</p>')


# ---------------------------------------------------------------- famous cases


def draw_past(stocks):
    cisco, cases = price.paths()["cisco"], price.paths()["cases"]
    years, final_pe = 5, price.starts()[0]
    needed = (1 + price.WANTED / 100) * (cisco["pe"] / final_pe) ** (1 / years) - 1
    with blocks.block("gr_cisco", "Cisco: The Profit Doubled, the Share Lost 68%", "From October 2000 to September 2005."):
        st.html(f"""<div class="gr"><p style="max-width: 50em">In 2000, Cisco made the equipment that the internet ran on, and buyers paid $156 for each $1 of its yearly profit. The company did well: after a loss in 2001, its profit had doubled by 2005. But the price had needed far more.</p>
        <div class="gr-hero"><div>Price Needed<b>{percent(needed)}</b>growth a year</div><div>Profit Grew<b>{percent(cisco['got'])}</b>a year, from {short(cisco['profit'][0])} to {short(cisco['profit'][1])}</div><div>The Share Made<b class="gr-down">{percent(cisco['ret'])}</b>a year, from $56 to $18</div><div>S&amp;P 500 Made<b>{percent(cisco['spy'])}</b>a year, with dividends</div></div>
        <p class="gr-small">Profit from Cisco’s <a href="https://www.sec.gov/Archives/edgar/data/0000858877/000109581100003692/f65797e10-k.txt" target="_blank" rel="noopener">report for fiscal 2000</a> and <a href="https://www.sec.gov/Archives/edgar/data/858877/000119312505187168/dex131.htm" target="_blank" rel="noopener">for 2005</a>. Needed for {price.WANTED}% a year with a P/E of {final_pe:.0f} at the end. In 2005 it was {cisco['endPe']:.0f}.</p></div>""")
    met = [one for one in cases if one["got"] >= one["asked"]]
    beat = sum(one["ret"] > one["spy"] for one in cases)
    who = _write(" and ".join(home_stories.short_name(stocks["company"][one["ticker"]]) for one in met))
    known = [one for one in cases if one["ticker"] in stocks.index]
    rows = [f'<tr>{company_html(one["ticker"], stocks, pd.Timestamp(one["day"]).strftime("%b %Y"))}<td class="far">{one["pe"]:.0f}</td><td>{percent(one["asked"])}</td><td><b>{percent(one["got"]) if one["profit"][1] > 0 else "Loss"}</b></td><td>{signed(one["ret"], one["spy"])}</td><td>{percent(one["spy"])}</td></tr>' for one in known]
    with blocks.block("gr_cases", "The Ten of the Past, and What Came of Them"):
        st.html(f"""<div class="gr"><p class="gr-first">Only {who} grew as fast as its price needed. {beat} of the 10 shares beat the S&amp;P 500 over the five years.</p>{table_html(("Company, Start", "~P/E Then", "Price Needed", "Profit Grew", "Share", "S&amp;P 500"), rows, 10)}
        <p class="gr-small" style="margin-top: .8rem">All a year, over five years. Not picked by hand: of the 50 most valuable US companies after their reports for each fiscal year from 2009 to 2020, the ten prices that needed the fastest growth in profit, each company once. Left out are companies whose profit had just fallen, and those whose share is gone. Needed for 10% a year, with the P/E of large companies in that year at the end. A return is green where it beat the S&amp;P 500.</p></div>""")
    today = price.most_today(stocks)
    if len(today):
        asks = [Ask(ticker, stocks.loc[ticker], one, final_pe, years, price.WANTED / 100) for ticker, one in today.iterrows()]
        rows = [f'<tr>{company_html(ask.ticker, stocks)}<td class="far">{price.pe_of(ask.one):.0f}</td><td><b>{percent(ask.growth)}</b></td><td>{few(ask.of_100)}</td><td>{percent(ask.one["expected"]) if pd.notna(ask.one["expected"]) else "–"}</td></tr>' for ask in asks]
        with blocks.block("gr_today", "Today’s Ten", "Of the 50 most valuable US companies, the prices that need the fastest growth in profit now."):
            st.html(f"""<div class="gr">{table_html(("Company", "~P/E Now", "Price Needs a Year", "Of 100, Did It", "Analysts Expect"), rows, 5)}
            <p class="gr-small" style="margin-top: .8rem">The same rule as for the ten above, with a P/E of {final_pe:.0f} at the end. Companies whose sales we count instead of profit, such as Tesla, are left out. Analysts’ figure is for the next two years, not five. Nobody knows which of them will deliver.</p></div>""")


# ---------------------------------------------------------------- the page


def draw_page(c):
    tool_look.draw_styles(c)
    draw_style(c)
    tool_look.head(TITLE, LEAD, grows="growth")
    stocks = data.scan_table()
    final_pe, starts = price.starts()
    table = stocks.loc[starts.index]
    if SAVE:
        return draw_finished(table, starts, final_pe, c)
    views = {"one": ONE, "two": TWO, "own": OWN, "past": PAST}
    with st.container(key="tl_tabs"):
        view = st.segmented_control("View", list(views.values()), default=views.get(st.query_params.get("view"), ONE), required=True, key="gr_view", label_visibility="collapsed")
    # The finished files are known by what they show, so an address may only hold what its tab shows. Or a press leads to another's address.
    for name in {"company", "with", "years", "want", "pe", "growth"} - {ONE: {"company", "years", "want", "pe", "growth"}, TWO: {"company", "with"}}.get(view, set()):
        st.query_params.pop(name, None)
    if view == ONE:
        st.query_params.pop("view", None)
        draw_one(table, starts, final_pe, stocks, c)
    else:
        st.query_params["view"] = next(key for key, name in views.items() if name == view)
        draw_two(table, starts, final_pe, stocks, c) if view == TWO else draw_own(table, starts, final_pe, stocks) if view == OWN else draw_past(stocks)
    st.html(f'<p class="tl-note">Source: {SOURCE}. {"Cisco from its own reports. " if view == PAST else ""}Prices of the last close.</p>')
