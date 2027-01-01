"""What the pages of the Markets page's Calendar, Big Movers and Company Results have in common: a dark box that says the most important
thing, a line about the visitor's own stocks, and a white card with chips, each of which shows one list. On a phone every row stacks, so
that nothing is cut off. The chips work with styles and no Python, as on Research, and visitor_tools/moves.js fills in the own stocks.
"""

import html
import json
from typing import NamedTuple

import streamlit as st

import browser_store
import country_choice
import market_board
import research_view as research
import results_moves
import watchlist_view

LARGE = .2


class Choice(NamedTuple):
    rows: str  # the list's <li> elements
    label: str = ""  # what the chip says, if not the name of the choice


def draw_styles(c):
    """Call it once on a page that uses the pieces below, before them."""
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    amber = research.AMBER["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    st.html(f"""<style>
    [data-testid="stMain"]:has(.st-key-rw_page) {{background: {c['page']};}} .st-key-rw_page [data-testid="stExpander"] details {{background: {c['surface']};}}
    .st-key-rw_page {{gap: .75rem;}}
    .rw {{display: grid; grid-template-columns: minmax(0, 1fr); gap: .75rem; line-height: 1.4; font-variant-numeric: tabular-nums; color: {c['ink']};}}
    .rw :is(h1, h2, p, ul, li) {{margin: 0 !important; padding: 0; letter-spacing: -.01em;}} .rw ul {{list-style: none; padding: 0 !important;}}
    .rw a {{color: inherit; text-decoration: none;}} .rw a:is(:hover, :focus-visible), .rw-own a {{text-decoration: underline; text-underline-offset: 3px;}}
    .rw-hero {{position: relative; background: {c['hero']}; color: {c['hero_text']}; border-radius: 16px; padding: 1.2rem 1.5rem;}} .rw-hero > p {{color: {c['hero_muted']}; font-size: var(--text);}}
    .rw-hero h1 {{font-size: var(--page-title); font-weight: 700; line-height: 1.15; letter-spacing: -.025em; color: {c['hero_text']}; margin: .3rem 0 .5rem !important; max-width: 30em; text-wrap: balance;}}
    .rw-hero .share-it {{position: absolute; top: 1rem; right: 1.2rem;}}
    .rw-own {{background: {c['tint']}; border-radius: 12px; padding: .7rem 1.1rem !important; font-size: var(--text);}} .rw-own[hidden] {{display: none;}} .rw-own b {{font-weight: 600;}}
    .rw-card {{background: {c['surface']}; border: 1px solid {c['line']}; border-radius: 16px; padding: 1rem 1.1rem .4rem;}}
    .rw-card h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.25; color: {c['ink']};}} .rw-card > p {{color: {c['muted']}; font-size: var(--text);}}
    .rw input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}}
    .rw-days {{display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; margin: .8rem -1.1rem .6rem 0; padding: 1px 1.1rem 2px 0;}}
    .rw-days label {{position: relative; flex: none; cursor: pointer; font-size: var(--text); border: 1px solid {c['edge']}; border-radius: 99px; padding: .35rem .85rem;}}
    .rw-days label:hover {{background: {c['panel']};}} .rw-days label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: -2px;}} .rw-days label:has(:checked) {{background: {c['tint']}; color: {c['accent']}; border-color: {c['accent']};}}
    .rw-list {{display: none;}}
    .rw-list li {{display: grid; grid-template-columns: minmax(0, 15rem) 15rem 6.5rem minmax(0, 1fr); gap: .3rem 1.4rem; align-items: center; padding: .55rem 0 !important; border-top: 1px solid {c['line']}; font-size: var(--table);}}
    .rw-name b {{display: block; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} :is(.rw-name, .rw-usual) span, .rw-none, .rw-end {{font-size: var(--small); color: {c['muted']};}}
    .rw-bars {{display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 4px; height: 2.6rem; background: linear-gradient({c['edge']}, {c['edge']}) center / 100% 1px no-repeat;}}
    .rw-bars i {{height: calc(var(--h, 0) * 1.3rem);}} .rw-bars .rw-up {{background: {c['up']}; align-self: end; margin-bottom: 1.3rem; border-radius: 2px 2px 0 0;}} .rw-bars .rw-dn {{background: {red}; margin-top: 1.3rem; border-radius: 0 0 2px 2px;}} .rw-usual b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 1.15;}} .rw-none {{grid-column: span 2;}}
    .rw-tags {{display: flex; flex-wrap: wrap; gap: .3rem;}} .rw-tags i {{font-style: normal; font-size: var(--small); border-radius: 6px; padding: .15rem .5rem; background: {c['panel']};}}
    .rw-tags .rw-g {{color: {c['up']}; background: color-mix(in srgb, {c['up']} 14%, transparent);}} .rw-tags .rw-r {{color: {red}; background: color-mix(in srgb, {red} 14%, transparent);}} .rw-tags .rw-a {{background: color-mix(in srgb, {amber} 32%, transparent);}}
    .rw-end {{border-top: 1px solid {c['line']}; padding: .6rem 0 !important;}} .rw-card > .rw-end {{font-size: var(--small);}}
    .rw-move {{display: inline-block; min-width: 4.6rem; text-align: center; font-weight: 600; border-radius: 8px; padding: .25rem .5rem; background: {c['panel']};}} .rw-move.rw-up {{color: {c['up']}; background: color-mix(in srgb, {c['up']} 14%, transparent);}} .rw-move.rw-dn {{color: {red}; background: color-mix(in srgb, {red} 14%, transparent);}}
    .rw-share {{height: .55rem; border-radius: 99px; background: {c['panel']}; overflow: hidden;}} .rw-share i {{display: block; height: 100%; width: calc(var(--w) * 100%); background: {c['mark']}; border-radius: 99px;}} .rw-share .rw-over {{background: {red};}} .rw-part span {{font-size: var(--small); color: {c['muted']};}}
    .rw-two {{display: grid; height: .7rem; background: linear-gradient({c['edge']}, {c['edge']}) center / 1px 100% no-repeat;}} .rw-two i {{border-radius: 2px; width: calc(var(--w) * 50%);}} .rw-two .rw-up {{background: {c['up']}; margin-left: 50%;}} .rw-two .rw-dn {{background: {red}; justify-self: end; margin-right: 50%;}}
    .rw-moves li {{grid-template-columns: minmax(0, 17rem) 5.5rem 10rem minmax(0, 1fr);}} .rw-sum li {{grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) 7rem; padding: .35rem 0 !important;}} .rw-sum li > b {{font-weight: 600; text-align: right;}} .rw-times b {{display: block; font-weight: 600;}} .rw-headline {{grid-column: 1 / -1; font-size: var(--small); color: {c['muted']};}} .rw-headline a {{color: {c['ink']}; font-size: var(--table);}} .rw .rw-group {{display: block; border-top: 0; padding: .7rem 0 .2rem !important; font-weight: 600;}}
    .rw .rw-news li {{grid-template-columns: 5.5rem minmax(0, 1fr);}} .rw-news a {{font-weight: 500;}} .rw-news div > span {{display: block; font-size: var(--small); color: {c['muted']};}} .rw-news div > span b {{color: {c['ink']}; font-weight: 600;}} .rw-news .rw-move {{align-self: start; margin-top: .1rem;}}
    .rw-why > span {{display: block; font-size: var(--table);}} .rw-why .rw-tags:not(:empty) {{margin-top: .3rem;}} .rw-splits li {{grid-template-columns: minmax(0, 15rem) 15rem minmax(0, 1fr);}} .rw-words {{font-size: var(--table);}} .rw-list li:has(.rw-came) {{grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) 7rem;}} .rw:has([value="Already Out"]:checked) .rw-card > p {{display: none;}} .rw-came a {{text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}} .rw-usual .rw-move + span {{display: block;}}
    .rw-list.rw-due li {{grid-template-columns: minmax(0, 13rem) 10rem 8rem 10.5rem 6rem minmax(0, 1fr); gap: .3rem 1.2rem;}} .rw-list.rw-due.rw-plain li {{grid-template-columns: minmax(0, 15rem) 10rem 10rem minmax(0, 1fr);}} .rw-list.rw-due li:has(.rw-came) {{grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) 7rem;}}
    .rw-list.rw-due.rw-ours li:not(:has(.rw-came)) {{grid-template-columns: minmax(0, 12rem) 8.5rem 7rem 8.5rem 9rem 5.5rem minmax(0, 1fr); gap: .3rem 1.1rem;}}
    .rw-list .rw-head {{font-size: var(--small); color: {c['muted']}; padding: .3rem 0 !important; align-items: end;}} .rw-phone {{display: none;}} .rw-figure i {{display: none; font-style: normal;}} .rw-figure b {{display: block; font-weight: 600;}} .rw-figure span {{font-size: var(--small); color: {c['muted']};}}
    .rw-list:not(.rw-news) li:not(:has(> :nth-child(3))) {{grid-template-columns: minmax(0, 24rem) minmax(0, 1fr);}}
    .rw-mine[hidden] {{display: none;}} .rw-mine .rw-list, .rw-only .rw-list {{display: block; margin-top: .6rem !important;}}
    @media (max-width: 900px) {{
      .rw-moves li, .rw-sum li {{grid-template-columns: minmax(0, 1fr) auto;}} .rw-moves .rw-part {{grid-column: 1 / -1;}} .rw-times {{display: flex; gap: .5rem; align-items: baseline;}} .rw-sum .rw-two {{grid-column: 1 / -1; grid-row: 2;}} .rw-hero:has(.share-it) > p:first-of-type {{min-height: 2.1rem; padding-right: 5rem;}} .rw .rw-news li {{grid-template-columns: 4.6rem minmax(0, 1fr);}} .rw-why, .rw-splits li > * {{grid-column: 1 / -1;}} .rw .rw-list:not(.rw-news) li:not(:has(> :nth-child(3))) {{grid-template-columns: minmax(0, 1fr);}} .rw-list .rw-part {{grid-column: 1 / -1;}} .rw-list.rw-due li, .rw-list.rw-due.rw-plain li, .rw-list li:has(.rw-came), .rw-list.rw-due li:has(.rw-came) {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .45rem .8rem;}} .rw .rw-list .rw-head {{display: none;}} .rw-due .rw-came + .rw-usual {{grid-area: 1 / 2; text-align: right;}} .rw-due .rw-bars, .rw-due .rw-none {{display: none;}} .rw .rw-due li:not(:has(.rw-came)) {{grid-template-columns: repeat(3, minmax(0, 1fr)) !important; align-items: start;}} .rw .rw-due.rw-ours li:not(:has(.rw-came)) {{grid-template-columns: repeat(2, minmax(0, 1fr)) !important;}} .rw-due li:not(:has(.rw-came)) .rw-name {{grid-column: 1 / -1;}} .rw-due .rw-usual.rw-figure {{grid-area: auto; text-align: left;}} .rw .rw-phone {{display: block;}} .rw-due .rw-usual.rw-figure b {{font-size: inherit; line-height: inherit;}}
      .rw-figure i {{display: block; font-size: var(--small); color: {c['muted']};}} .rw-due > li > div:empty {{display: none;}}
      .rw-came {{grid-column: 1 / -1;}}
      .rw {{gap: .6rem;}} .rw-days {{margin-right: -.95rem;}} .rw-days label {{padding: .65rem .95rem;}} .rw-part:empty {{display: none;}} .rw-hero {{padding: 1rem;}} .rw-hero .share-it {{top: .8rem; right: .9rem;}} .rw-card {{padding: .95rem .95rem .3rem;}}
      .rw-list li {{grid-template-columns: minmax(0, 1fr) auto; gap: .4rem .8rem;}} .rw-usual {{grid-area: 1 / 2; text-align: right;}} .rw-bars, .rw-tags, .rw-none {{grid-column: 1 / -1;}} .rw-bars {{height: 2.2rem;}} .rw-bars i {{height: calc(var(--h, 0) * 1.1rem);}} .rw-bars .rw-up {{margin-bottom: 1.1rem;}} .rw-bars .rw-dn {{margin-top: 1.1rem;}}
    }}
    </style>""")


def bars_html(moves, large=LARGE, keep=results_moves.KEEP):
    """A bar for each report, up or down from the middle. A move of large or more fills its half."""
    said = f"Moves after the last {len(moves)} reports: {', '.join(research.percent(move, 1) for move in moves)}"
    drawn = "<i></i>" * (keep - len(moves))
    drawn += "".join(f'<i class="rw-{"up" if move > 0 else "dn"}" style="--h: {max(min(abs(move) / large, 1), .04):.2f}" title="{research.percent(move, 1)}"></i>' for move in moves)
    return f'<div class="rw-bars" role="img" aria-label="{said}">{drawn}</div>'


def tags_html(tags):
    """tags are (kind, words): g for good, r for bad, a for a warning and nothing for neither."""
    return f'<div class="rw-tags">{"".join(f'<i class="rw-{kind or "n"}">{words}</i>' for kind, words in tags)}</div>'


def move_html(move, digits=1, mark=""):
    """A move in its color. One that rounds to nothing has none. mark comes from live_marks.py."""
    text = research.percent(move, digits)
    return f'<b class="rw-move{" rw-up" if text[0] == "+" else " rw-dn" if text[0] == "−" else ""}"{mark}>{text}</b>'


def two_html(value, most=1):
    """A bar to the right for a gain and to the left for a loss. most fills its half."""
    return f'<div class="rw-two" aria-hidden="true"><i class="rw-{"up" if value > 0 else "dn"}" style="--w: {min(abs(value) / most, 1):.2f}"></i></div>'


def hero(small, title, detail, shared=""):
    return f'<section class="rw-hero">{shared}<p>{small}</p><h1>{title}</h1><p>{detail}</p></section>'


def own_place():
    """Where the browser keeps the watchlist."""
    return f"{browser_store.PREFIX}{country_choice.stored(watchlist_view.NAME)}"


def packed(value):
    return html.escape(json.dumps(value, ensure_ascii=False, separators=(",", ":")), quote=True)


def own_line(everyone, label="On Your Watchlist"):
    """A line that names those of the visitor's stocks that are in everyone: [[ticker, name, when]]."""
    return f'<p class="rw-own" hidden data-list="{own_place()}" data-label="{label}" data-all="{packed(everyone)}"></p>'


def card(group, title, about, choices, end="", kind="", named="Show"):
    """choices is {name: Choice}. kind is a class for rows with other columns."""
    chips = "".join(research.radio(group, name, not number, choice.label or name) for number, (name, choice) in enumerate(choices.items()))
    lists = "".join(f'<ul class="rw-list {group}-{number} {kind}">{choice.rows}</ul>' for number, choice in enumerate(choices.values()))
    styles = "".join(f'.rw:has([name="rs-{group}"][value="{name}"]:checked) .{group}-{number} {{display: block;}}' for number, name in enumerate(choices))
    return (
        f'<section class="rw-card"><style>{styles}</style><h2>{title}</h2>{f"<p>{about}</p>" if about else ""}<div class="rw-days" role="radiogroup" aria-label="{named}">{chips}</div>{lists}'
        f'{f"""<p class="rw-end">{end}</p>""" if end else ""}</section>'
    )


def plain_card(title, about, rows, end="", kind=""):
    """A card with one list and no chips."""
    return f'<section class="rw-card rw-only"><h2>{title}</h2>{f"<p>{about}</p>" if about else ""}<ul class="rw-list {kind}">{rows}</ul>{f"""<p class="rw-end">{end}</p>""" if end else ""}</section>'


def draw(*parts):
    st.html(f'<div class="rw">{"".join(parts)}</div>')
