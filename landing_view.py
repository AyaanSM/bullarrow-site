"""Home: a search, the market, what changed in the visitor's own stocks, today's stories, and headlines from other sites.

One story stands there in full and the others are rows that open. Everything else has a page of its own, so that Home stays short.
Only drawing happens here. home_today_view.py draws the market and the headlines, home_stories.py picks the stories and stock_changes.py
the list of changes. home_page/home.js does what needs the browser. fast_site/build.py draws the same page as a file, and
saves every change for fast_site/site.js to put in it.
"""

import functools
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import chart_tool
import company_news
import company_page
import countries
import country_choice
import day_stories
import home_findings
import home_own_view
import home_stories
import home_today
import home_today_view
import investor_list
import look
import market_board
import market_stories
import market_today
import members
import news_feed
import option_activity as activity
import option_activity_view
import own_warnings_view
import portfolio_book as book
import portfolio_editor
import portfolio_engine as xray
import portfolio_store
import pulse_view
import search_box
import small_candles
import story_record
import story_price
import story_sheet
import smart_money_view
import stock_changes
import today_view
import tool_data
import top_bar
import visitor_tools
import watchlist_view
from forensic_view import load_flags
from portfolio_view import dollars

SCRIPT = visitor_tools.safe((Path(__file__).resolve().parent / "home_page" / "home.js").read_text())
SEARCH = "home_search"
SHOWN = 3  # stories that go by the newest closing prices
DAYS = 3  # whose closing prices have stories on Home
NEWS_STORIES = 4
FACTS = 2  # rows that also say the one thing to know about their company, so that Home stays short
ROWS, SHOWN_ROWS, FEWEST = 5, 4, 4  # stories below the first one. Older ones come along only where fewer than FEWEST are new
PRICES, OF_PRICES = 3, ("market", "move", "high")  # stories about prices, which other sites have too, and their kinds
# A picture that somebody shares is light gray, or yellow for a warning.
# For each kind: its background, its words, quieter words, its line, and the plainer part of a drawing. tools.js has the same.
LOOKS = {
    "warning": ("#ffd976", "#111111", "#4a4128", "#111111", "#b99b4f"),
    **dict.fromkeys(("investor", "option", "move", "market", "high"), ("#f3f3f3", "#111111", "#555555", "#111111", "#b3b3b3")),
    "written": ("#ffffff", "#111111", "#555555", "#444444", "#c8c8c8"),
}
# On the site every story is white. For each kind: the color of its label, the color of a drawing, and its plainer part
CARDS = {
    "warning": ("#97590a", "#c77a12", "#c8c8c8"),
    **dict.fromkeys(("investor", "option", "move", "market", "high", "written"), ("#111111", "#444444", "#c8c8c8")),
}
TOPICS = {"market": "Market", "move": "Moves", "investor": "Investors", "warning": "Warnings", "option": "Options", "high": "New Highs", "written": "In Depth"}  # by the kind of a story
escaped = functools.partial(html.escape, quote=True)


RESEARCH = "BullArrow Research"


def topic_of(one):
    """What an entry of story_record.py is about, for the buttons on the page with all stories."""
    kind, label = one["story"]["kind"], one["story"]["label"]
    if label == "Sectors":
        return "Sectors"
    if one["by"] == "daily" or label == "The Whole Market":
        return TOPICS["market"]
    if one["by"] == "news" and kind != "written":
        return "Company News"
    return "Sectors" if label == "Strong and Weak" else TOPICS.get(kind, "")


def story_styles():
    """How a story looks, on Home and on the page with all of them."""
    kinds = "".join(f'.story[data-kind="{kind}"] {{--line: {line}; --plain: {plain}; --top: {top};}}\n' for kind, (top, line, plain) in CARDS.items())
    return f"""
.story {{position: relative; grid-column: span 4; display: flex; flex-direction: column; min-width: 0; box-sizing: border-box; background: #ffffff; color: #111111; --quiet: #555555; border: 1px solid #dedede; border-radius: 14px; padding: 1.1rem 1.4rem 1rem; font-size: var(--text); line-height: 1.45;}}
{kinds}
.story[data-first] .pair {{--line: {CARDS["market"][2]}; --plain: {CARDS["market"][1]};}}
.story small {{display: flex; justify-content: space-between; gap: .8rem; font-size: var(--text); font-weight: 500; color: var(--quiet);}}
.story small span {{display: inline-flex; align-items: center; color: var(--top); font-weight: 600;}}
.story .from {{color: var(--quiet); font-size: var(--small); margin-top: .5rem;}}
.story time {{font-weight: 400; white-space: nowrap;}}
:is(.st-key-landing, .st-key-stories_page) .story h2 {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em; line-height: 1.18; margin: .2rem 0 .8rem; text-wrap: balance; color: inherit;}}
.story > p {{color: var(--quiet); margin-top: .8rem;}}
.story figure {{position: relative; flex: 1 1 auto; min-height: 6rem; display: flex; flex-direction: column;}} .story figure > :is(.line, .pair, .points, .dots, .ruler) {{position: relative; flex: 1 1 auto; min-height: 0; display: flex;}}
.story figcaption {{margin-bottom: .8rem; line-height: 1.35;}} .story figcaption b {{display: block; font-size: var(--text); font-weight: 600; text-wrap: balance;}} .story figcaption span {{display: block; font-size: var(--small); color: var(--quiet);}}
.story .means {{margin-top: .9rem; padding-top: .7rem; border-top: 1px solid #c8c8c8; font-weight: 500; line-height: 1.45; text-wrap: pretty;}}
/* All of a card leads to the story's page: its title's link lies over it, below what has a press of its own */
.story h2 .to {{color: inherit; text-decoration: none;}} .story .to::after {{content: ""; position: absolute; inset: 0; z-index: 1; border-radius: inherit;}} .story .to:focus-visible {{outline: 0;}} .story .to:focus-visible::after {{outline: 2px solid currentColor; outline-offset: -2px;}}
.story:has(.to:hover) h2 {{text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px;}} .story:has(.to) :is(.whose a, .foot button) {{position: relative; z-index: 2;}}
.story .on {{font-weight: 600; text-decoration: underline; text-underline-offset: 3px;}}
.story figure > .line {{flex-direction: column;}}
.story .plot {{position: relative; flex: 1; min-height: 5rem; margin: .5rem .45rem .5rem 0;}}
.story .plot > * {{position: absolute;}}
.story .plot img {{inset: 0; width: 100%; height: 100%;}}
.story .drop {{bottom: -.5rem; border-left: 1.5px dashed var(--plain);}}
.story .dot {{width: 12px; height: 12px; margin: -6px 0 0 -6px; border-radius: 50%; background: currentColor; border: 2px solid #ffffff; box-sizing: border-box;}}
.story em {{position: relative; width: fit-content; font-style: normal; color: var(--quiet); line-height: 1.3;}}
.story em[style^="right"] {{align-self: flex-end;}}
.story .line > b {{align-self: flex-end; font-size: var(--story); font-weight: 700; line-height: 1.1; color: var(--line);}}
.story .foot {{display: flex; align-items: center; justify-content: space-between; gap: .8rem; margin-top: .8rem;}}
.story .foot a {{font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}
.story .foot button {{flex: none; background: none; color: inherit; border: 1.5px solid currentColor; border-radius: 10px; padding: .25rem .8rem; font-weight: 500;}}
.story .foot button:hover {{background: color-mix(in srgb, currentColor 14%, transparent);}}
.story .foot [data-send]:first-child, .story .both {{margin-left: auto;}}
.story .foot:has(.both) {{flex-wrap: wrap;}} .story .both {{display: flex; gap: .6rem;}}
.mine {{display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: 1rem 0 0; padding: .9rem 0 0; border-top: 1px solid #dedede; line-height: 1.3;}}
.mine > b {{flex: 1 1 8rem; font-weight: 600;}}
.mine input {{width: 6rem; box-sizing: border-box; min-height: 2.75rem; padding: 0 .7rem; font: inherit; color: inherit; background: #ffffff; border: 1px solid #b3b3b3; border-radius: 10px; text-transform: uppercase;}} .mine input::placeholder {{text-transform: none; color: var(--quiet);}}
.mine button {{min-height: 2.75rem; padding: 0 1.1rem; font: inherit; font-weight: 600; color: #ffffff; background: #111111; border: 0; border-radius: 10px; cursor: pointer;}}
.mine ul {{flex: 1 1 100%; list-style: none; margin: 0; padding: 0;}} .mine ul:empty {{display: none;}} .mine li {{display: flex; gap: .6rem; margin: 0; padding: .4rem 0; font-size: var(--small);}} .mine li + li {{border-top: 1px solid #dedede;}} .mine li > :first-child {{flex: 0 0 3.6rem; font-weight: 600; color: inherit;}}
.story[data-kind="investor"] > p {{margin: 0 0 .6rem;}}
.story .pair {{align-items: stretch; gap: .8rem;}} .story figure:has(> .pair) {{min-height: 11rem;}}
.story .pair div {{flex: 1; display: flex; flex-direction: column; justify-content: flex-end; min-width: 0;}}
.story .pair strong {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em; line-height: 1.2;}}
.story .pair .room {{flex: 1; justify-content: flex-end;}}
.story .pair i {{height: calc(var(--size) * 100%); min-height: 3px; background: var(--plain); border-radius: 6px 6px 0 0;}}
.story .pair div + div i {{background: var(--line);}}
.story .pair span {{padding-top: .25rem; font-weight: 500;}}
@media (min-width: 641px) {{.story figure > .pair {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); grid-template-rows: minmax(0, 1fr) auto;}} .story .pair > div {{display: contents;}} .story .pair .room {{grid-row: 1;}} .story .pair > div > span {{grid-row: 2;}}}} /* all bars stand on one line, however long their names are */
.story figure > .pair.many {{display: flex; flex-direction: column; justify-content: space-evenly; gap: .5rem; text-align: left;}} .story .pair.many > div {{display: flex; flex: none; flex-direction: row-reverse; justify-content: flex-end; align-items: center; gap: .6rem;}} .story .pair.many > div > span {{flex: 0 0 40%; padding: 0; line-height: 1.25; text-wrap: pretty;}} .story .pair.many .room {{flex: 1; flex-direction: row-reverse; justify-content: flex-end; align-items: center; gap: .5rem;}} :is(.lead, .first, .cards, .row, .story) .story .pair.many i, .story figure .pair.many i, .story figure .pair.many div + div i {{flex: none; height: 1rem; min-height: 0; width: calc(var(--size) * 88%); max-width: none; min-width: 3px; border-radius: 0 4px 4px 0;}} :is(.st-key-landing, .st-key-stories_page) .story .pair.many strong {{margin: 0; font-size: var(--text); white-space: nowrap;}}
.story figure > .ruler {{display: block; min-height: 5.4rem; align-content: center;}}
.story .ruler i {{display: block; height: 10px; border-radius: 9px; margin: .4rem 0 .5rem;
  background: linear-gradient(90deg, var(--plain) 0 var(--part), transparent var(--part)), repeating-linear-gradient(90deg, var(--line) 0 8px, transparent 8px 13px);}}
.story .ruler.puts i {{background: repeating-linear-gradient(90deg, transparent 0 5px, #ffffff 5px 13px) no-repeat right / calc(100% - var(--part)) 100%, linear-gradient(90deg, var(--plain) 0 var(--part), #c77a12 var(--part));}}
.story .ruler div {{display: flex; justify-content: space-between; gap: 1rem;}}
.story .ruler div p + p {{text-align: right;}}
.story .ruler strong {{display: block; font-size: var(--block-title); font-weight: 700;}}
.story .ruler p {{color: var(--quiet);}}
.story .ruler strong {{color: inherit;}}
.story:is([data-kind="market"], [data-kind="move"]) .line > b {{color: inherit;}}
.story .dots {{flex-direction: column; gap: .7rem;}}
.story .dots img {{width: 100%; height: auto; display: block;}}
.story .named {{position: relative;}} .story .named span {{position: absolute; transform: translate(-50%, calc(-100% - .45rem)); padding: .05rem .45rem; background: #111111; color: #ffffff; border-radius: 6px; font-size: var(--small); font-weight: 600; line-height: 1.4; white-space: nowrap;}} .story .named span::after {{content: ""; position: absolute; left: 50%; top: 100%; transform: translateX(-50%); border: 5px solid transparent; border-top-color: #111111; border-bottom: 0;}}
.story .dots i {{display: inline-block; width: .7rem; height: .7rem; border-radius: 50%; margin-right: .5rem;}}
.story .points {{flex-direction: column; gap: .7rem;}}
.story .points li {{display: grid; grid-template-columns: 6.4rem minmax(0, 1fr); gap: .5rem; align-items: center; line-height: 1.25;}}
.story .points li > div {{display: flex;}}
.story .points li p {{display: flex; align-items: center; gap: .4rem; box-sizing: border-box; min-height: 1.9rem; margin: 0;}}
.story .points .took {{justify-content: flex-end;}}
.story .points .gave {{border-left: 1px solid var(--quiet);}}
.story .points .took i {{background: var(--plain); border-radius: 4px 0 0 4px;}}
.story .points .gave i {{background: var(--line); border-radius: 0 4px 4px 0;}}
.story .points i {{height: 1.2rem; min-width: 2px;}}
.story .points strong {{font-weight: 600;}}
{story_sheet.styles()}"""


def new_styles(c):
    """The Home of the USA: our findings across the page, then rows of two blocks that end level. What Streamlit puts around the blocks doesn't count."""
    return f"""{home_findings.styles(c)}{home_own_view.styles(c)}
.st-key-home_new {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.7rem 1.4rem; align-items: stretch; margin-top: .6rem;}}
.st-key-home_new div:has(:is(.hb, .mkt, .risk, .go4)), .st-key-home_new :is(.now, .dates):not(section) {{display: contents;}}
.st-key-home_new :is(.hb, .mkt, .risk, .go4, .next) {{display: flex; flex-direction: column; min-width: 0; margin: 0 !important;}}
.hb-found {{grid-column: 1 / -1; order: 0;}} .st-key-home_new > :has(> .st-key-block_changes), .st-key-home_new > .st-key-block_changes {{order: 1;}} .hb-story {{order: 2;}} .st-key-home_new .mkt {{order: 3;}} .st-key-home_new .risk {{order: 4;}} .st-key-home_new .go4 {{order: 5;}} .st-key-home_new .next {{order: 7;}} .st-key-home_new .next.came {{order: 6;}}
.st-key-home_new :is(.mk, .card, .lead, .story) {{flex: 1;}} .st-key-home_new .lead {{display: flex;}} .st-key-home_new .lead .story {{display: flex; flex-direction: column; box-sizing: border-box; min-width: 0; height: auto;}} .st-key-home_new .story .foot {{margin-top: auto; padding-top: 1rem;}}
.st-key-home_new .next:last-child:nth-child(even) {{grid-column: 1 / -1;}} /* Just Out takes its place beside the strategies */
.st-key-home_new .mk {{display: flex; flex-direction: column;}} .st-key-home_new .mk section {{flex: 1;}} .st-key-home_new .next ul.card {{display: flex; flex-direction: column;}} .st-key-home_new .next ul.card > li {{flex: 1 1 auto; align-content: center;}}
/* What changed in the visitor's stocks: its title stands above the card, like all others */
.st-key-home_new .st-key-block_changes {{display: flex; flex-direction: column; gap: 0; height: 100%; padding: 0; border: 0; background: none;}}
.st-key-block_changes:has(.own) > :first-child, .st-key-block_changes:has(.own) > :first-child :has(> .own), .st-key-block_changes > :has(> .own) {{display: flex; flex-direction: column; flex: 1;}}
.st-key-home_new .own {{box-sizing: border-box; padding: 1.1rem 1.1rem 4.6rem; border: 1px solid {c["line"]}; border-radius: 14px; background: {c["surface"]};}} .st-key-home_new .changes {{box-sizing: border-box; flex: 1; padding: 1rem 1.1rem; border: 1px solid {c["line"]}; border-radius: 14px;}}
.st-key-home_new .st-key-block_changes:has(.own) .st-key-portfolio_open {{top: auto; bottom: 1.1rem; left: 1.1rem; right: 1.1rem; width: auto !important;}} .st-key-home_new .st-key-block_changes:has(.own) .st-key-portfolio_open :is(button, .button) {{width: 100%; min-height: 2.75rem;}} .st-key-home_new .st-key-block_changes:not(:has(.own)) .st-key-portfolio_open {{top: -.5rem; right: 0;}}
@media (max-width: 820px) {{.st-key-home_new {{grid-template-columns: minmax(0, 1fr); gap: 1.4rem;}} .st-key-home_new > :has(> .st-key-block_changes [data-mine]), .st-key-home_new > .st-key-block_changes:has([data-mine]) {{order: -1;}} .st-key-home_new .next {{grid-column: 1 !important;}}}}
@media (max-width: 640px) {{.st-key-home_new {{margin-top: .2rem;}} .st-key-home_new .own {{padding: .85rem .85rem 4.4rem;}} .own .tiles[style*="6"], .own .tiles[style*="5"] {{--n: 3 !important;}} .st-key-home_new .st-key-block_changes:has(.own) .st-key-portfolio_open {{top: auto; bottom: .85rem; left: .85rem; right: .85rem;}}}}
"""


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""
<style>
[data-testid="stMain"]:has(.st-key-landing) {{background: {c["page"]};}}
.block-container:has(.st-key-landing) {{padding-top: calc(var(--bar-full) + .75rem); padding-bottom: 2rem;}}
.st-key-landing {{gap: 1rem; font-variant-numeric: tabular-nums; font-size: var(--text); width: 100%; max-width: 70rem; margin: 0 auto;}}
.st-key-landing :is(h1, h2, h3, p, ul, dl, figure) {{margin: 0; padding: 0;}}
.st-key-landing :is(ul, li) {{list-style: none !important; margin: 0 !important;}}
.st-key-landing > :has(> [class*="st-key-browser-store"]) {{position: absolute;}}
.st-key-landing a:not(.button, .go) {{color: inherit;}}
.st-key-landing :is(.go, .quiet, .story button) {{font: inherit; cursor: pointer;}}
.st-key-landing :is(.go, a.go) {{display: inline-block; background: {c["accent"]}; color: {c["on_accent"]}; border: 0; padding: .55rem 1rem; border-radius: 10px; font-weight: 500; text-decoration: none;}}
.st-key-landing .go.second {{background: none; color: {c["ink"]}; box-shadow: inset 0 0 0 1px {c["edge"]};}}
.st-key-landing .quiet {{background: none; color: {c["ink"]}; border: 0; padding: .3rem 0; font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}
.st-key-landing :is(.go, .quiet, .story button, .story a):focus-visible {{outline: 2px solid currentColor; outline-offset: 2px;}}

/* The search. It is the only one on Home, so the bar goes without its own */
:root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-search) {{display: none;}}
.st-key-first_look {{display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0; padding: 1.5rem 0 .4rem;
  --search-tall: 3.5rem; --search-size: var(--text); --search-back: {c["surface"]}; --search-ink: {c["ink"]}; --search-edge: {c["accent"]}; --go-back: {c["accent"]}; --go-ink: {c["on_accent"]};}}
/* The list under the search lies over everything below it. Streamlit wraps the search once more, and each part of a page can be a layer of its own */
.st-key-first_look, .st-key-landing > :has(> .st-key-first_look) {{position: relative; z-index: 30;}}
.st-key-first_look > * {{width: 100% !important; min-width: 0;}}
.st-key-first_look > :nth-child(1) {{text-align: center;}}
.st-key-first_look > :nth-child(2) {{position: relative; z-index: 1; max-width: 42rem; margin: 1rem 0 0;}}
.st-key-landing h1 {{font-size: var(--opening); font-weight: 700; letter-spacing: -.035em; line-height: 1.1; color: {c["ink"]}; text-wrap: balance;}}
.st-key-first_look h1 + p {{margin-top: .35rem; color: {c["ink"]}; text-wrap: balance;}}

/* The market and the news */
{home_today_view.styles(c)}
/* The stories and the headlines: on a wide screen the first story and the strategies to the left, and the other stories, the dates and the headlines to the right. The blocks that Streamlit puts around them don't count */
.st-key-home_both :is(div:has(.now, .go4), .now) {{display: contents;}}
.st-key-home_both {{display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); grid-template-rows: auto auto auto 1fr auto auto; gap: 0 2.6rem; align-items: start;}}
.st-key-home_both > :has(> .st-key-block_changes), .st-key-home_both > .st-key-block_changes {{grid-column: 1 / -1; grid-row: 1; margin-bottom: 1.4rem;}}
.st-key-home_both .now > .top {{grid-column: 1 / -1; grid-row: 2;}}
.st-key-home_both .lead {{grid-column: 1; grid-row: 3 / span 2;}}
.st-key-home_both .mkt {{grid-column: 2; grid-row: 3; margin-bottom: 1.2rem;}}
/* Both sides end level, where the chart can take the room */
.st-key-home_both .lead:has(.pair, .line, .ruler, .points, .dots) {{align-self: stretch;}} .lead .story {{height: 100%;}} .lead .story .dots {{justify-content: space-evenly;}} .lead .story h2 + p + figure {{margin-top: .9rem;}} .st-key-landing .lead .story > header h2 {{margin-top: .7rem;}} .lead .story > header + p:has(+ figure > .means) {{display: none;}} .lead .story > header ~ figure {{margin-top: .4rem;}} /* the chart says what it means */
.st-key-home_both .rows {{grid-column: 2; grid-row: 4;}} .st-key-landing .rows > h2 {{display: none;}}
.st-key-home_both .dates {{grid-column: 2; grid-row: 5; margin-top: 1.5rem;}}
.st-key-home_both .latest {{grid-column: 2; grid-row: 6; margin-top: 1.5rem;}}
.st-key-home_both :is(.go4, .start) {{grid-column: 1; grid-row: 5 / span 2; margin-top: 1.5rem;}} .st-key-home_both div.start:has(.go4) {{display: block;}}
@media (min-width: 821px) {{
  .st-key-home_both .start > :first-child {{margin-top: 0;}}
  /* The market and its risk stand side by side, above the stories. India has no Risk Monitor, so its market stays beside the first story */
  .st-key-home_both:not(:has(.risk)) .now > .top {{grid-column: 1;}} .st-key-home_both:not(:has(.risk)) .mkt {{grid-row: 2 / span 2;}}
  .st-key-home_both:has(.risk) {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); grid-template-rows: auto auto auto auto 1fr auto;}} .st-key-home_both:has(.risk) div.start:has(.go4) {{display: contents;}}
  .st-key-home_both:has(.risk) .mkt {{grid-column: 1; grid-row: 2; align-self: stretch; display: flex; flex-direction: column; margin-bottom: 1.5rem;}} .st-key-home_both .risk {{grid-column: 2; grid-row: 2; margin-bottom: 1.5rem;}}
  .st-key-home_both:has(.risk) .mk {{flex: 1; display: flex; flex-direction: column;}} .st-key-home_both:has(.risk) .mk section {{flex: 1;}} .st-key-home_both:has(.risk) .mk section > a {{grid-template-rows: auto auto auto minmax(2.6rem, 1fr);}} .st-key-home_both:has(.risk) .mk .mw-line {{height: 100%;}}
  .st-key-home_both:has(.risk) .now > .top {{grid-row: 3;}} .st-key-home_both:has(.risk) .lead {{grid-row: 4 / span 2;}} .st-key-home_both:has(.risk) .rows {{grid-row: 4;}}
  .st-key-home_both:has(.risk) .dates {{grid-row: 5;}} .st-key-home_both:has(.risk) :is(.go4, .latest) {{grid-row: 6;}}
  /* Both columns end level: the last card of the right one takes what is left */
  .st-key-home_both .now > .dates, .st-key-home_both .latest {{align-self: stretch; display: flex; flex-direction: column;}} .dates .next:last-child {{flex: 1; display: flex; flex-direction: column;}}
  :is(.dates .next:last-child, .latest) > ul {{flex: 1; display: flex; flex-direction: column;}} :is(.dates .next:last-child, .latest) > ul > li {{flex: 1 1 auto; align-content: center;}}
  .st-key-home_both .go4:not(.ways) .lists {{grid-auto-flow: row;}}
  .st-key-home_both .go4:not(.ways) .lists > a + a {{border-left: 0; border-top: 1px solid {c["line"]};}}
  .st-key-home_both .go4:not(.ways) .lists > a {{display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;}}
}}
{new_styles(c)}
.st-key-landing .top {{display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; margin-bottom: .6rem;}}
.st-key-landing .top h2 {{font-size: var(--block-title); font-weight: 700; letter-spacing: -.01em; line-height: 1.25; color: {c["ink"]};}}
.st-key-landing .top a {{padding: .7rem 0; margin: -.7rem 0; font-weight: 500; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}}
{story_styles()}
@media (min-width: 641px) {{ .lead .story .pair i {{width: 100%; max-width: 8rem;}} }}
.lead .story .foot {{margin-top: 1.1rem;}} .lead .story .foot button {{border-width: 1px; border-color: {c["edge"]};}}
.row {{border-top: 1px solid {c["line"]};}} .rows .row:first-child {{border-top: 0;}}
.st-key-landing a.row {{display: grid; grid-template-columns: 2.6rem minmax(0, 1fr); gap: 0 .9rem; align-items: start; padding: .8rem 0; text-decoration: none;}}
.row:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.row:hover h3 {{text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px;}}
.st-key-landing .row h3 {{font-size: var(--text); font-weight: 600; line-height: 1.35; letter-spacing: 0; color: {c["ink"]}; text-wrap: pretty;}}
.st-key-landing .row p {{color: {c["muted"]}; font-size: var(--small); margin-top: .15rem;}}
.st-key-landing .row .fact {{color: {c["ink"]}; line-height: 1.4; margin-top: .25rem;}} .row .fact b {{font-weight: 600;}}
.row .mark {{display: block; width: 2.6rem; height: 2.6rem;}}
.row .mark .logo {{width: 100%; height: 100%; margin: 0; border-radius: 9px;}} .row .mark .logo + .small {{display: none;}}
.row .small {{display: block; box-sizing: border-box; width: 100%; height: 100%; padding: .35rem; border-radius: 9px; background: {c["stripe2"]};}} .row .small img {{display: block; width: 100%; height: 100%;}}
.st-key-landing .row .fact small {{color: {c["muted"]}; font-size: inherit;}}
.now:has(.came) .row:nth-child(n+3) {{display: none;}} /* what just came out takes their place, so that a busy day doesn't make Home longer */
@media (min-width: 900px) {{.now:has(.came):has(.lead .many) .row:nth-child(3) {{display: grid;}}}} /* beside a tall story there is room */

/* What changed */
.changes .up {{color: {c["up"]}; font-style: normal;}}
.changes .down {{color: {down}; font-style: normal;}}
.st-key-block_changes {{position: relative; display: block; box-sizing: border-box; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 14px; padding: .7rem 1.1rem;}}
/* The button stands beside the first lines, which leave room for it */
.st-key-block_changes .st-key-portfolio_open {{position: absolute; top: .55rem; right: .7rem; width: auto !important;}}
.changes > p:is(.worth, :only-child) {{padding-right: 9.5rem !important;}}
.changes .when {{color: {c["muted"]};}}
.changes > p:only-child {{align-content: center; min-height: 2.1rem;}}
.changes {{font-size: var(--text); line-height: 1.4;}}
.changes .said {{color: {c["muted"]};}} .changes .said b {{color: {c["ink"]}; font-weight: 600;}}
.changes .worth b {{font-size: var(--block-title); font-weight: 600; margin: 0 .5rem 0 .3rem;}}
.changes ul {{margin-top: .4rem !important;}}
.changes li {{display: flex; gap: .7rem; align-items: center; border-top: 1px solid {c["line"]}; padding: .4rem 0 !important; line-height: 1.3;}}
.changes li .logo {{width: 1.8rem; height: 1.8rem; margin: 0;}}
.changes li a {{flex: 1; text-decoration: none; min-width: 0;}}
.changes li a:is(:hover, :focus-visible) b {{text-decoration: underline;}}
.changes li b {{display: block; font-weight: 600;}}
.changes li em {{font-style: normal; font-weight: 500; background: {own_warnings_view.AMBER["light" if c["surface"] == "#ffffff" else "dark"][1]}; color: {c["ink"]}; border-radius: 6px; padding: 0 .45rem;}}
.changes time {{color: {c["muted"]}; font-size: var(--small);}}

.st-key-landing .source {{margin-top: .6rem; color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}}

/* Home's search is in the page, so on a computer its bar needs one row: the main pages stand beside the logo, at about the same place as on other pages, and stay while scrolling */
@media (min-width: 1241px) {{
  :root:has(.st-key-landing) {{--bar-full: 3.65rem; --bar: 3.65rem !important; --links: 3.65rem; --pad: clamp(.2rem, 3.6vw - 2.58rem, .75rem);}}
  :root:has(.st-key-landing) .st-key-top_bar {{flex-wrap: nowrap;}}
  :root:has(.st-key-landing) .st-key-top_bar::after {{display: none;}}
  :root:has(.st-key-landing) .st-key-top_bar > :is(:has(> .st-key-main_pages), :has(> .st-key-more)) {{order: 0; opacity: 1 !important; visibility: visible !important;}}
  /* the country is a setting, not a page: a thin line parts it from the menu, and its flag stands without the name, which the list and screen readers still give */
  :root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-country) {{margin-left: 0; position: relative;}}
  :root:has(.st-key-landing) .st-key-top_bar :is(.st-key-country, :has(> .st-key-country)) {{width: 3.5rem !important; min-width: 0; flex: none;}}
  :root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-country)::before {{content: ""; position: absolute; left: -.8rem; top: calc(50% - .7rem); height: 1.4rem; border-left: 1px solid {c["faded"]};}}
  :root:has(.st-key-landing) .st-key-country :is(select, input) {{color: transparent !important;}} :root:has(.st-key-landing) .st-key-country option {{color: {c["ink"]};}}
  :root:has(.st-key-landing) .st-key-main_pages .st-key-open_page a::after {{bottom: .6rem;}} /* as close to it as in the lower row of the other pages */
}}
@media (min-width: 1360px) {{:root:has(.st-key-landing) {{--pad: clamp(.2rem, 3.6vw - 2.68rem, .75rem);}}}} /* from here on the button for light or dark stands in the bar too */
@media (min-width: 1241px) and (max-width: 1279px) {{:root:has(.st-key-landing) .st-key-top_bar {{gap: .6rem;}} :root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-more) {{margin-left: -.5rem;}}}}
@media (max-width: 1240px) {{:root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-country) {{margin-left: auto;}} :root:has(.st-key-landing) .st-key-top_bar > :has(> .st-key-all_pages) {{margin-left: 0;}}}}
@media (max-width: 820px) {{
  /* Our research first, then the market and the other stories, and the headlines last. Whoever has saved stocks sees these before all else */
  .st-key-home_both > :has(> .st-key-block_changes), .st-key-home_both > .st-key-block_changes {{order: 2; margin: .8rem 0 0;}} .st-key-home_both > :has(> .st-key-block_changes [data-changes]), .st-key-home_both > .st-key-block_changes:has([data-changes], li) {{order: -1; margin: 0 0 1.2rem;}}
  .st-key-home_both {{display: flex; flex-direction: column; align-items: stretch;}} .lead .story {{height: auto;}}
  .st-key-home_both .mkt {{order: 1; margin: 1rem 0 0;}} .st-key-home_both .rows {{order: 3; margin-top: 1.2rem;}} .st-key-home_both div.start:has(.go4) {{display: contents;}} .st-key-home_both .risk {{order: 1; margin-top: 1.2rem;}} .st-key-home_both .go4 {{order: 4;}} .st-key-home_both .dates {{order: 5;}} .st-key-home_both .latest {{order: 6;}}
  .st-key-landing .rows > h2 {{display: block; font-size: var(--block-title); font-weight: 700; letter-spacing: -.01em; line-height: 1.25; margin-bottom: .6rem; color: {c["ink"]};}}
}}
@media (max-width: 640px) {{
  .block-container:has(.st-key-landing) {{padding: calc(var(--bar-full) + .6rem) .7rem 1.5rem;}}
  .st-key-landing {{gap: .8rem;}}
  :root:has(.st-key-landing) {{--bar-full: 3.8rem; --bar: 3.8rem !important;}}
  .st-key-first_look {{padding: 1rem 0 .1rem;}}
  .st-key-first_look > :nth-child(2) {{margin-top: .8rem;}}
  .st-key-block_changes {{padding: .6rem .7rem;}} .changes .why {{display: none;}} .changes .said b {{display: block;}}
  .changes > p.worth:first-child {{padding-right: 0 !important;}} .changes .worth i {{white-space: nowrap;}} .changes .worth > span:first-child {{display: block; padding-right: 7rem;}} .changes .worth b {{margin-left: 0;}} .changes .when {{display: none;}} /* the market above says which day it was */
  /* While a name is typed, the search moves to the top and nothing else is on the screen, so that the list has room above the keyboard */
  :root[data-typing] .st-key-first_look {{padding-top: 0;}}
  :root[data-typing] .st-key-first_look > :nth-child(1) {{display: none;}}
  :root[data-typing] .st-key-first_look > :nth-child(2) {{margin-top: .2rem;}}
  :root[data-typing] .st-key-landing > :not(:has(> .st-key-first_look)) {{visibility: hidden;}}
  .mine > b {{flex-basis: 100%;}} .mine input {{flex: 1;}} .st-key-landing .row:nth-child(4) {{display: none;}} /* it is with all stories */
  .story {{padding: .8rem 1rem .75rem; border-radius: 14px;}}
  .st-key-landing .story h2 {{font-size: var(--block-title); line-height: 1.22; margin: .15rem 0 .45rem;}}
  .story > p {{margin-top: .45rem; line-height: 1.4;}}
  .story .foot {{margin-top: .45rem;}}
  .story .foot button {{padding: .15rem .7rem;}}
  .story .line > b {{font-size: var(--block-title);}}
  .story .plot {{min-height: 3.6rem; margin-top: .3rem;}}
  /* Two bars lie down, each with its name before it */
  .story .pair {{flex-direction: column; gap: .4rem; margin: .2rem 0;}} .story figure:has(> .pair) {{min-height: 0;}}
  .story .pair div {{flex-direction: row-reverse; justify-content: flex-end; align-items: center;}}
  .story .pair span {{flex: 0 0 38%; padding: 0; line-height: 1.2;}}
  .story .pair .room {{gap: .5rem;}}
  .story .pair i, .story .pair div + div i {{height: .8rem; min-height: 0; width: calc(var(--size) * 72%); min-width: 3px; border-radius: 0 4px 4px 0;}}
  .story .pair strong {{font-size: var(--text); white-space: nowrap;}}
  .story .more {{display: none;}}
  /* A finger needs 44 px, also where the button or link looks smaller */
  .st-key-landing .story .foot button {{position: relative;}}
  .st-key-landing .story .foot button::after {{content: ""; position: absolute; inset: -.7rem 0;}}
  .st-key-portfolio_open :is(button, .button) {{min-height: 2.75rem !important;}} .st-key-block_changes .st-key-portfolio_open {{top: .4rem;}} .st-key-block_changes:has(.changes > p.worth:first-child) .st-key-portfolio_open {{top: 0;}} /* level with "My Portfolio", clear of the figures below it */ .changes > p:only-child {{min-height: 2.4rem;}}
  .changes > p.said:first-child:not(:only-child) {{display: flex; align-items: center; min-height: 2.6rem; padding-right: 6rem; line-height: 1.3;}} /* My Stocks stands beside it */
  .story figure {{min-height: 0;}}
}}
</style>
""")


# ---------------------------------------------------------------- drawings

def candle_picture(values, mark=0, most=32):
    """Closes as candles, in a picture that stretches to its box. The ones before the mark are paler."""
    return look.svg_image(small_candles.stretched(values, chart_tool.UP[False], chart_tool.DOWN[False], most=most, faded=round(mark * (len(values) - 1))), "")


def _spot(values, at):
    """Where a close stands in candle_picture, from the left and from the top."""
    return at / (len(values) - 1), small_candles.place(values[at], min(values), max(values)) / 200


def _line(drawing, _):
    values, mark = drawing["values"], drawing.get("mark", 0)
    out, after = candle_picture(values, mark), ""
    if mark:
        left, top = _spot(values, round(mark * (len(values) - 1)))
        out += f'<span class="drop" style="left: {left:.1%}; top: {top:.1%}"></span><span class="dot" style="left: {left:.1%}; top: {top:.1%}"></span>'
        after = f'<em style="{f"right: {1 - left:.1%}" if left > 0.5 else f"left: {left:.1%}"}">{escaped(drawing["marked"])}</em>'
    above = f'<b>{escaped(drawing["end"])}</b>' if drawing.get("end") else ""
    return f'<div class="line">{above}<div class="plot">{out}</div>{after}</div>'


def _colored(drawing, first, second):
    """The two colors that a drawing brings along itself, green for up and red for down."""
    return f' style="--{first}: {drawing["colors"][0]}; --{second}: {drawing["colors"][1]}"' if drawing.get("colors") else ""


# What the chart of a found story shows and what its numbers are. Written stories bring their own words along
SPANS = {"investor": "Share Price, One Year", "high": "Share Price, One Year", "move": "Share Price, Three Months"}  # by the kind of a story with a line
PAIRS = {  # by the names of the two bars
    ("Near the High", "Down 30% or More"): ("Large Companies and Their High of the Year", "Number of companies"),
    ("Rose", "Fell"): ("Large Companies in the Past Month", "Number of companies"),
    ("Up", "Down"): ("Large Companies That Day", "Number of companies"),
    ("Stocks Up", "Stocks Down"): ("All Stocks That Day", "Number of stocks"),
    ("Sales", "Unsold Goods"): ("Sales and Unsold Goods", "Change in a year"),
    ("Sales", "Money Owed"): ("Sales and What Customers Owe", "Change in a year"),
    ("A Year Ago", "Now"): ("How Many Shares There Are", "For every 100 shares a year ago"),
    ("Profit", "Cash Used"): ("Profit and Cash Used", "Total of twelve months"),
    ("Profit", "Cash from It"): ("Profit and Cash That Arrived", "Total of twelve months"),
    ("All Profit", "From Outside"): ("Profit and the Part from Outside the Business", "Total of twelve months"),
}


def with_words(story):
    """The same story, whose drawing says what it shows ("title") and what its numbers are ("unit")."""
    drawing, words = story.drawing, ()
    if drawing["type"] == "line":
        words = "The Index, One Day" if story.kind == "market" else SPANS.get(story.kind, ""), ""
    elif drawing["type"] == "ruler":
        words = "The Price Now and the Price in the Contract", "Price of one share"
    elif drawing["type"] == "pair":
        names = tuple(drawing["names"])
        words = ("Companies That Rose in a Month", "Share of the large companies in each sector") if story.label == "Strong and Weak" else ("How Far Below the High of the Year", "In percent") if names[-1] == "Typical Company" else PAIRS.get(names, ())
    found = {name: said for name, said in zip(("title", "unit"), words) if said and not drawing.get(name)}
    return story._replace(drawing={**drawing, **found}) if found else story


def figure_of(story):
    """The drawing with what it shows above it and what it means below."""
    drawing = story.drawing
    said = "".join(f"<{tag}>{escaped(drawing[name])}</{tag}>" for name, tag in (("title", "b"), ("unit", "span")) if drawing.get(name))
    means = f'<p class="means">{escaped(drawing["means"])}</p>' if drawing.get("means") else ""
    return f'<figure>{f"<figcaption>{said}</figcaption>" if said else ""}{DRAWINGS[drawing["type"]](drawing, LOOKS[story.kind])}{means}</figure>'


MANY = 3  # bars that still have room side by side. More lie below each other, each with its name before it


def _pair(drawing, _):
    most = max(drawing["sizes"]) or 1
    return f'<div class="pair{" many" if len(drawing["names"]) > MANY else ""}"{_colored(drawing, "plain", "line")}>' + "".join(
        f'<div><div class="room" style="--size: {size / most * 0.82:.3f}"><strong>{escaped(text)}</strong><i></i></div><span>{escaped(name)}</span></div>' for name, text, size in zip(drawing["names"], drawing["texts"], drawing["sizes"])
    ) + "</div>"


def _ruler(drawing, _):
    ends = [(drawing["now"], "Share Price"), (drawing["aim"], drawing["ends"])]
    return f'<div class="ruler{"" if drawing["up"] else " puts"}" style="--part: {drawing["part"]:.1%}"><i></i><div>' + "".join(
        f"<p><strong>{escaped(amount)}</strong>{escaped(about)}</p>" for amount, about in (ends if drawing["up"] else ends[::-1])
    ) + "</div></div>"


DOTS = 53  # in a row, as in visitor_tools/tools.js


def dots_of(total, counts):
    """{place: group} of the dots that stand out, scattered so that they make no pattern. tools.js places them the same way."""
    places = {}
    for group, count in enumerate(counts):
        for number in range(1, count + 1):
            place = (number * 577 + number * number * 131) % total
            while place in places:
                place = (place + 1) % total
            places[place] = group
    return places


def _dots(drawing, look_of):
    total, groups = drawing["total"], drawing["groups"]
    line, plain = look_of[3:5]
    # Every row but the last is full. One dot as a pattern stands for all the others
    rows, last = divmod(total, DOTS)
    back = "#dedede"
    dots = f'<defs><pattern id="d" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="2.7" fill="{back}"/></pattern></defs><path fill="url(#d)" d="M0 0H{DOTS * 10}V{rows * 10}H{last * 10}V{rows * 10 + 10}H0z"/>'
    colors, sizes = (line, plain), (5.4, 4)
    for place, group in sorted(dots_of(total, [count for _, count in groups]).items(), key=lambda one: -one[1]):
        dots += f'<circle cx="{place % DOTS * 10 + 5}" cy="{place // DOTS * 10 + 5}" r="{sizes[group]}" fill="{colors[group]}"/>'
    picture = look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {DOTS * 10 + 4} {(rows + bool(last)) * 10 + 4}">{dots}</svg>', f"{total:,} dots, {groups[0][1]:,} of them marked")
    if named := drawing.get("named"):  # the name of the one dot of the first group
        place = next(place for place, group in dots_of(total, [count for _, count in groups]).items() if group == 0)
        x, y = (place % DOTS * 10 + 7) / (DOTS * 10 + 4), (place // DOTS * 10 + 7) / ((rows + bool(last)) * 10 + 4)
        picture = f'<div class="named">{picture}<span style="left: {x:.1%}; top: {y:.1%}">{escaped(named)}</span></div>'
    legend = [*((name, count, color) for (name, count), color in zip(groups, colors)), (drawing["rest"], total - sum(count for _, count in groups), back)]
    return f'<div class="dots">{picture}<ul>' + "".join(f'<li><i style="background: {color}"></i>{escaped(name)}: {count:,}</li>' for name, count, color in legend) + "</ul></div>"


def signed(value):
    return "0.0" if abs(value) < .05 else f"{'−' if value < 0 else '+'}{abs(value):.1f}"


def _points(drawing, _):
    """What each took from a sum to the left and what it added to the right, on one scale. Both sides keep room for the number."""
    values = [value for _, value in drawing["rows"]]
    down, up = max(0, -min(values)), max(0, *values)
    wide = lambda most: f"calc({'3.2rem' if most else '0rem'} + (100% - {3.2 * (bool(down) + bool(up)):.1f}rem) * {most / (down + up or 1):.4f})"
    rows = ""
    for name, value in drawing["rows"]:
        bar, text = f'<i style="width: calc((100% - 3.2rem) * {abs(value) / ((down if value < 0 else up) or 1):.4f})"></i>', f"<strong>{signed(value)}</strong>"
        rows += f'<li><span>{escaped(name)}</span><div><p class="took" style="width: {wide(down)}">{text + bar if value < 0 else ""}</p><p class="gave" style="width: {wide(up)}">{bar + text if value >= 0 else ""}</p></div></li>'
    return f'<div class="points"{_colored(drawing, "line", "plain")}><ul>{rows}</ul></div>'


DRAWINGS = {"line": _line, "pair": _pair, "ruler": _ruler, "dots": _dots, "points": _points}


def _bars(sizes, colors):
    """Bars that stand side by side, one for each size."""
    most, wide = max(map(abs, sizes)) or 1, 100 / len(sizes)
    return "".join(f'<rect x="{at * wide + wide * .15:.1f}" y="{60 - 52 * abs(size) / most:.1f}" width="{wide * .7:.1f}" height="{52 * abs(size) / most:.1f}" rx="2" fill="{color}"/>' for at, (size, color) in enumerate(zip(sizes, colors)))


def small_picture(story):
    """The story's own chart without its words."""
    drawing, (_, line, plain) = story.drawing, CARDS[story.kind]
    line, plain = (plain, line) if _strong_first(story) else (line, plain)
    if drawing.get("colors"):
        line, plain = drawing["colors"] if drawing["type"] == "points" else drawing["colors"][::-1]
    if drawing["type"] == "line":
        return candle_picture(drawing["values"], drawing.get("mark", 0), most=16)
    if drawing["type"] == "pair":
        inside = _bars(drawing["sizes"], (plain, line))
    elif drawing["type"] == "points":
        inside = _bars([value for _, value in drawing["rows"]], [plain if value < 0 else line for _, value in drawing["rows"]])
    elif drawing["type"] == "ruler":
        part = min(max(drawing["part"], .04), .96) * 100
        inside = f'<rect y="25" width="{part:.1f}" height="10" rx="3" fill="{plain}"/><rect x="{part + 2:.1f}" y="25" width="{98 - part:.1f}" height="10" rx="3" fill="{line}"/>'
    else:
        inside = "".join(f'<circle cx="{at % 9 * 11 + 6}" cy="{at // 9 * 11 + 8}" r="{4.6 if at == 22 else 3}" fill="{line if at == 22 else plain}"/>' for at in range(45))
    return look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60">{inside}</svg>', "")


# ---------------------------------------------------------------- the stories

def _strong_first(story):
    """Whether the first of two bars is the one that stands out. Everywhere else it is the second."""
    return story.label == "Strong and Weak"


KNOWN_WELL = 500  # the largest companies, which a title can name without a ticker


@st.cache_resource(show_spinner=False)
def _finder(modified, country):
    largest = tool_data.load("stocks", countries.COUNTRIES[country]).nlargest(KNOWN_WELL, "marketCap")
    return company_news.Finder(dict(zip(largest["ticker"], largest["company"])))


def company_in(story):
    """The ticker of the company that a story is about, or nothing. A written story without a ticker is about the only company in its title."""
    if story.ticker or story.kind != "written":
        return story.ticker
    named = _finder(tool_data.modified("stocks"), country_choice.current().code).find(story.title)
    return named.pop() if len(named) == 1 else ""


def pictured(story):
    """An attribute that has bullarrow.com put the company's logo or the investor's photo in front."""
    if story.kind == "investor" and (key := re.search(r"[?&]investor=([^&]+)", story.link)):
        return f' data-face="{escaped(key[1])}"'
    ticker = company_in(story) if story.kind in ("move", "warning", "option", "high", "written") else ""
    return f' data-logo="{escaped(ticker)}"' if ticker else ""


def read_mark(one):
    """The name under which fast_site/site.js counts how often a story is read."""
    return f' data-read="{one["country"]}.{re.sub(r"[^A-Za-z0-9]+", "-", one["id"])[-80:].strip("-")}"'


SHORT = 60  # letters that a card shows at least
ASK = "How Did Your Stock Do?"
APPLIES = None  # fast_site/build.py puts in what saves a file and gives its address. The Streamlit site has none of this


def applies_html(applies):
    """A visitor's own stocks beside the finding. site.js fills it, and only then loads the file with every company."""
    if not applies or not APPLIES:
        return ""
    return (
        f'<form class="mine" data-of="{APPLIES("applies.json", json.dumps(applies["of"], separators=(",", ":")))}" data-says="{escaped(applies["says"])}" data-without="{escaped(applies["without"])}">'
        f'<b>{escaped(applies.get("ask") or ASK)}</b><input name="ticker" aria-label="Ticker of your stock" placeholder="Like AAPL" maxlength="10" autocomplete="off" autocapitalize="characters" spellcheck="false" required><button>Check</button><ul aria-live="polite"></ul></form>'
    )


def chart_of(one):
    """What Use This Chart needs for an entry: the words of the copy, and the address of its story. None where others may not use the chart."""
    if not one.get("chart"):
        return None
    return one["chart"] | {"page": page_of(one)}


def page_of(one):
    """The whole address of a story's own page, for people who share it."""
    return visitor_tools.public(story_record.link_of(one))


def whom_of(one):
    """What stands beside the picture of a story that isn't open. A company's logo has the company's name beside it, and never ours."""
    story = story_record.story_of(one)
    companies = companies_of(story, one.get("tickers", ())) if story.kind == "written" else []
    return " and ".join(name for _, name in companies) or ("The Market" if one["by"] == "daily" else story.label)


def companies_of(story, tickers=()):
    """[(ticker, name)] of the companies that a written story is about."""
    return [(ticker, home_stories.short_name(_company_of(ticker))) for ticker in tickers or filter(None, [company_in(story)])]


def in_short(text):
    """(the start of a text, the rest of it), cut after a sentence. The start is long enough to say something."""
    ends = [found.start() for found in re.finditer(r"(?<=[A-Za-z0-9%)]{2}\.) (?=[A-Z0-9$₹])", text)]
    at = next((end for end in ends if end >= SHORT), None)
    return (text[:at], text[at + 1:]) if at else (text, "")


def _parts(one):
    """(story, its paragraphs, the attributes that Share and the styles need)"""
    story = with_words(story_record.story_of(one))
    texts = re.split(r"\n\s*\n", story.text.strip())
    shared = visitor_tools.to_share(kind=story.kind, label=story.label, title=story.title, text=texts[0], drawing=story.drawing, page=page_of(one))
    return story, texts, f'data-kind="{story.kind}"{" data-first" if _strong_first(story) else ""} data-share="{shared}"'


def head_of(one, story, title, when):
    """Whose story it is, its title, and who wrote it when."""
    topic = "" if story.label == RESEARCH else "The Market" if one["by"] == "daily" else story.label
    companies = companies_of(story, one.get("tickers", ()))
    return f'{story_sheet.whose(companies, topic) if companies or story.kind != "investor" else f"<p class=topic><span{pictured(story)}>{escaped(topic)}</span></p>"}{title}{story_sheet.written_by(RESEARCH if is_research(one) else "BullArrow", when)}'


def card_html(one, when, attributes='class="story"', leads=False, shared=True):
    """The start of a story with its chart. All of it leads to the story's own page. leads is for the one at the top of a page, which can be shared from there."""
    story, texts, about = _parts(one)
    title = f'<h2><a class="to" href="{escaped(story_record.link_of(one))}" target="_self">{escaped(story.title.removesuffix("."))}</a></h2>'
    if len(texts) > 1:
        first, rest = re.match(r"(.*?[a-z%]\.)( [A-Z].*)?$", texts[0], re.S).groups() if re.match(r".*?[a-z%]\.", texts[0], re.S) else (texts[0], None)
        above = f"<header>{head_of(one, story, title, when)}</header>"
    else:
        first, rest, label = texts[0] if leads else in_short(texts[0])[0], None, RESEARCH if is_research(one) else "The Market" if one["by"] == "daily" else story.label
        name = companies_of(story)[0][1] if story.kind in ("move", "warning", "option", "high") and story.ticker else ""  # a logo has the name of its company beside it
        mark = story_sheet.mark(look.LIGHT) if label == RESEARCH else ""
        above = f'<small><span{"" if mark else pictured(story)}>{mark}{escaped(name or label)}</span>{when.replace("<time>", f"<time>{escaped(label)}, ", 1) if name else when}</small>{title}'
    text = f'<p>{escaped(first)}{f"<span class=more>{escaped(rest)}</span>" if rest else ""}</p>'
    inside = f"{text}{figure_of(story)}" if story.kind == "investor" or len(texts) > 1 else f"{figure_of(story)}{text}"
    send = '<button type="button" data-send>Share</button>' if leads and shared else ""
    return f'<article {attributes} {about}>{above}{inside}<div class="foot"><span class="on">Read the Whole Story</span>{send}</div></article>'


def priced_of(one, story):
    """The share price beside the dated events of a story about one company, or nothing."""
    if not story.ticker or not (story.drawing or {}).get("events"):
        return ""
    return story_price.picture(story.drawing, tool_data.load_bars(story.ticker), one["day"]) or ""


def page_html(one, when, news=""):
    """The whole story, as its own page shows it. news is a finished line about what was in the news."""
    story, texts, about = _parts(one)
    changes = [f"Changed {pd.Timestamp(it['at']):%B} {pd.Timestamp(it['at']).day}: {escaped(it['said'])}" for it in one.get("corrections", ()) if it.get("words")]
    title = f'<h1 class="page-title">{escaped(story.title.removesuffix("."))}</h1>'
    if len(texts) == 1:  # its first sentences are the answer
        story = story._replace(text="\n\n".join(filter(None, in_short(texts[0]))))
    inside = story_sheet.sheet_html(story, figure_of(story), head_of(one, story, title, when), one.get("sources", ()), one.get("limits", ""), changes, priced_of(one, story)) + news
    inside += "".join(f"<p><b>Corrected {pd.Timestamp(it['at']):%B} {pd.Timestamp(it['at']).day}.</b> {escaped(it['said'])}</p>" for it in one.get("corrections", ()) if not it.get("words"))
    outside = story.link.startswith("http")  # the original of something official
    link = f'<a href="{escaped(story.link)}" {'target="_blank" rel="noopener noreferrer"' if outside else 'target="_self"'}>{escaped(story.link_text)}</a>' if story.link else ""
    chart, send = chart_of(one), '<button type="button" data-send>Share</button>'
    use = f'<button type="button" data-use="{visitor_tools.to_share(**chart)}">Use This Chart</button>' if chart else ""
    return f'<article class="story full" id="{escaped(one["id"])}"{read_mark(one)} {about}>{inside}<div class="foot">{link}{f"<span class=both>{use}{send}</span>" if use else send}</div>{applies_html(one.get("applies"))}</article>'


def news_html(news):
    """The headline from behind(), below a move."""
    return f'<p class="told-by"><b>In the News</b> <a href="{escaped(news["link"])}" target="_blank" rel="noopener noreferrer">{escaped(news["title"])}</a>, {escaped(news["publisher"])}, {countries.stamp(news["time"], country_choice.current())}. It doesn’t have to be the reason for the move.</p>'


def _options(day):
    """The contracts of the newest finished day, one per stock, and the first stock of the day before. A day appears once the next one opens."""
    sessions, taken = option_activity_view._days()
    if not sessions:
        return None, [], None
    newest, *older = sessions
    of = lambda name: activity.one_per_stock(option_activity_view._measure(taken, name, sessions[name]).loc[lambda table: table["type"].eq(activity.STOCK)])
    return of(newest), list(of(older[0])["ticker"].head(1)) if older else [], newest


@st.cache_data(show_spinner=False, max_entries=12)
def _stories(modified, code, taken, back=0, used=()):
    """(the stories that go by the closing prices, the day of these), the same for every visitor. back is how many trading days ago."""
    country, stocks, prices = countries.named(code), home_stories.based_at_home(tool_data.load("stocks"), code).set_index("ticker", drop=False), tool_data.load("prices")
    prices = prices.iloc[:len(prices) - back]
    exact = functools.partial(countries.exact, country=country)
    day, used, found = prices.index[-1], list(used), []

    def add(story):
        if story:
            found.append(story)
            used.append(story.ticker)

    def of_an_investor():
        people = investor_list.of_country(code)
        if country is countries.US:
            return home_stories.investor(smart_money_view.load()[1], people, investor_list.FAMOUS, stocks, prices, day, exact, used)
        return home_stories.indian_investor(smart_money_view.load_indian(), people, stocks, prices, day, exact, used)

    def of_a_warning():
        _, flags = load_flags()
        return home_stories.warning(flags, stocks, day, used) if flags is not None else None

    def of_an_option():
        contracts, before, session = _options(day) if country is countries.US else (None, [], None)
        return home_stories.option(contracts, before, stocks, session, exact, functools.partial(countries.money, country=country), used) if session else None

    # The third one takes turns. The others only stand in where a story is missing
    turns = [lambda: home_stories.at_high(stocks, prices, day, exact, used), of_an_option if country is countries.US else lambda: home_stories.big_move(stocks, prices, exact, used)]
    first = home_stories.turn(day) % len(turns)
    tellers = (of_an_investor, of_a_warning, *turns[first:], *turns[:first])
    # Of an earlier day only what was true then: which options stood out isn't kept
    for tell in tellers if not back else (of_an_investor, of_a_warning, turns[0]):
        if len(found) < SHOWN - bool(back):
            add(tell())
    funds = tool_data.load("funds")
    strength = market_stories.strength(stocks, prices, funds[country.benchmark], country.index_name, day) if country.benchmark in funds else None
    return [*([strength] if strength else []), *found], day


def _of_the_day(snapshot, now):
    """What day_stories.py found in the snapshots of the past days, as entries of story_record.py."""
    country, prices = market_today.country_of(snapshot), tool_data.load("prices")
    is_open, session = market_today.is_open(snapshot, now), f"{market_today.session_date(snapshot)}"
    exact, found = functools.partial(countries.exact, country=country), []
    stocks = home_stories.based_at_home(tool_data.load("stocks"), country.code).set_index("ticker")
    whole = _of_the_market(snapshot, stocks, country, is_open)
    for one in snapshot.get("told", []):
        if one["kind"] == "market" and whole and one["day"] == session or one["kind"] != "market" and one["ticker"] not in stocks.index:
            continue
        is_today = is_open and one["day"] == session
        story = day_stories.story_of(one, prices, is_today, exact, country)
        if story:
            found.append(story_record.entry(story, country.code, pd.Timestamp(one["added"]).timestamp(), pd.Timestamp(one["day"]), "day", settled=not is_today, sources=[PRICES_FROM]))
    return [*whole, *found]


def day_in_short(snapshot, now):
    """How the last day went, for the line below the indexes. Nothing while the market is open, or once the futures stand there."""
    country = market_today.country_of(snapshot)
    if snapshot["state"] == "REGULAR" or home_today.early_of(snapshot, now):
        return ""
    stocks = home_stories.based_at_home(tool_data.load("stocks"), country.code).set_index("ticker")
    table = home_today.large(today_view.stocks_of(snapshot), country.code)
    return market_stories.in_short(table[table.index.isin(stocks.index)], stocks["sector"], pd.Timestamp(market_today.session_date(snapshot)))


def _of_the_market(snapshot, stocks, country, is_open):
    """What the market does on the day of the snapshot, as entries of story_record.py: the whole of it, its sectors and its largest companies.
    They change with the prices until the close, and then stay. The Story Writer can write a better first one with the same id."""
    index = next((one for one in snapshot["indexes"] if one["symbol"] == country.index), None)
    if snapshot["state"] == "REGULAR" and not is_open or not index:
        return []
    table, day = home_today.large(today_view.stocks_of(snapshot), country.code), pd.Timestamp(market_today.session_date(snapshot))
    table, moment = table[table.index.isin(stocks.index)], pd.Timestamp(snapshot["marketTime"]).timestamp()
    opened = pd.Timestamp.combine(day.date(), country.opens).tz_localize(country.zone).timestamp()
    entry = lambda story, added, by, key: story_record.entry(story, country.code, added if is_open else moment, day, by, key=f"{day:%Y-%m-%d}-{key}", settled=not is_open, sources=[PRICES_FROM])
    found, told = [], {one["ticker"] for one in snapshot.get("told", []) if one["day"] == f"{day:%Y-%m-%d}"}
    if len(table) >= 50 and moment >= opened + FIRST_LOOK:
        sectors = market_stories.sectors_of_the_day(table, stocks["sector"], day, is_open)
        giants = market_stories.giants_of_the_day(table, day, is_open, "US" if country is countries.US else "Indian", functools.partial(countries.money, country=country))
        found = [entry(story, opened + FIRST_LOOK, "day", key) for story, key in ((sectors, "day-sectors"), (giants, "day-largest")) if story]
    everyone, names = today_view.stocks_of(snapshot), {}
    if country is countries.US:
        listed = tool_data.load("universe")
        members = everyone[everyone.index.isin(listed.loc[listed["source"].fillna("").str.contains(country.index_name, regex=False), "ticker"]) & everyone["change"].notna()]
        names = {ticker: home_stories.short_name(members.at[ticker, "company"]) for ticker in market_stories.pullers(members, index["change"] or 0, stocks.index)}
    whole = market_stories.daily(index, table, stocks["sector"], day, is_open, told, list(names.values()))
    if whole and names:
        whole = whole._replace(drawing=whole.drawing | {"leads": list(names)})  # whose news behind() looks for
    return [*([entry(whole, opened, "daily", "daily-market")] if whole else []), *found]


def _of_the_reporter(now):
    """The same for what the news reporter read in an original document and what matters to many people."""
    country, stocks, prices, funds = country_choice.current(), home_stories.based_at_home(tool_data.load("stocks"), country_choice.current().code).set_index("ticker"), tool_data.load("prices"), tool_data.load("funds")
    exact, found = functools.partial(countries.exact, country=country), []
    for item in news_feed.current(country.code):
        if day_stories.is_story(item, now) and country.benchmark in funds:
            story = day_stories.from_news(item, stocks, prices, funds[country.benchmark], country.index_name, exact)
            if story:
                found.append(story_record.entry(story, country.code, item["time"], home_today.day_after(item["time"], country), "news", key=f"news-{item['id']}", sources=[{"name": item["source"], "link": item["link"]}, PRICES_FROM]))
    return found[:NEWS_STORIES]


FIRST_LOOK = 1800  # seconds after the open. Before that the prices jump, and sectors change places
PRICES_FROM = {"name": "Yahoo Finance", "link": ""}


def _sources(kind, country):
    """Where the figures of a story by the closing prices come from. The page names the same ones at its end."""
    figures = {"warning": "SEC" if country.filings else "Company reports, through Yahoo Finance", "investor": "SEC" if country.filings else "News reports and exchange filings", "option": "Option prices, 15 minutes late"}
    return [*([{"name": figures[kind], "link": ""}] if kind in figures else []), PRICES_FROM]


def new_stories(snapshot, now, kept=()):
    """The stories that today's data leads to, for the days whose stories by the closing prices aren't kept yet."""
    country = country_choice.current()
    taken = option_activity_view._days()[1] if country is countries.US else ""
    modified = tuple(tool_data.modified(name) for name in ("stocks", "prices", "flag_details", "funds"))
    found, used = [*(_of_the_day(snapshot, now) if snapshot else []), *_of_the_reporter(now)], []
    found += _left_behind(snapshot, now, kept, found) if snapshot else []
    chosen = {one["day"] for one in kept if one["by"] == "close"}
    for back in range(DAYS):
        stories, day = _stories(modified, country.code, taken, back, tuple(used))
        used += [story.ticker for story in stories]
        if f"{day:%Y-%m-%d}" not in chosen:
            closed = pd.Timestamp.combine(day.date(), country.closes).tz_localize(country.zone).timestamp()
            found += [story_record.entry(story, country.code, closed, day, "close", place=place, sources=_sources(story.kind, country)) for place, story in enumerate(stories)]
    return found


def _left_behind(snapshot, now, kept, found):
    """The kept stories of a day that is over which the snapshot doesn't tell any more, as they weren't true at the close, with how that day ended."""
    country, prices, again = country_choice.current(), tool_data.load("prices"), {one["id"] for one in found}
    exact, session, out = functools.partial(countries.exact, country=country), f"{market_today.session_date(snapshot)}", []
    for one in kept:
        if one["settled"] or one["by"] != "day" or one["story"]["kind"] == "market" or one["id"] in again or one["day"] > session or one["day"] == session and market_today.is_open(snapshot, now):
            continue
        ticker, day, change, price = one["story"]["ticker"], pd.Timestamp(one["day"]), None, None
        table = today_view.stocks_of(snapshot) if one["day"] == session else None
        if table is not None and ticker in table.index:
            change, price = table.at[ticker, "change"], table.at[ticker, "price"]
        elif ticker in prices and day in prices.index and len(closes := prices.loc[:day, ticker].dropna()) > 1 and closes.index[-1] == day:
            change, price = closes.iloc[-1] / closes.iloc[-2] - 1, closes.iloc[-1]
        elif one["day"] == session:
            continue  # its close is still to come
        out.append(one | {"story": day_stories.ended(one["story"], day, change, price, prices, exact), "settled": True})
    return out


def _once_known(one, country):
    """An entry with the time at which its story had happened. A job that starts late finds a move of the day hours after the close."""
    if one["by"] != "day":
        return one
    closed = pd.Timestamp.combine(pd.Timestamp(one["day"]).date(), country.closes).tz_localize(country.zone).timestamp()
    return one | {"added": min(one["added"], int(closed))}


def every_story(snapshot, now):
    """All entries of story_record.py that can be drawn, with what today's data adds to them."""
    country = country_choice.current()
    kept = [one for one in story_record.current(country.code) if one["story"]["kind"] in LOOKS and one["story"]["drawing"]["type"] in DRAWINGS]  # the reporter can write kinds that Home cannot draw
    return [_once_known(one, country) for one in story_record.joined(kept, story_record.corrected(new_stories(snapshot, now, kept)))]


def is_research(one):
    """Whether a story is a finding of our own, and not what the market did or the Fed said."""
    return one["story"]["kind"] == "written" and one["by"] != "daily" and not one["id"].endswith("fed-minutes")


def chosen_stories(snapshot, now):
    """(the entry that stands on Home in full, those in the rows below it, how the day went for the line below the indexes). A story is new for a day.
    The first one is our newest research, which stays until there is a newer one. Below it comes what the market does, few other stories
    about prices, what came in today, and older stories only fill up. Without research the market's day leads from the open until midnight."""
    country, today = country_choice.current(), f"{countries.local(now, country_choice.current()):%Y-%m-%d}"
    entries = [one for one in every_story(snapshot, now) if one["settled"] or one["by"] != "daily" or one["day"] == today]  # one that stayed open says "today" of another day
    of_today = next((one for one in entries if one["by"] == "daily" and one["day"] == today), None)
    line = day_in_short(snapshot, now) if snapshot and not of_today else ""
    of_the_day = next((one for one in entries if one["by"] == "daily" and one["day"] == f"{market_today.session_date(snapshot)}"), None) if line else None
    if of_the_day and of_the_day["story"]["kind"] == "written":  # it says more than the line
        line = ""
    elif of_the_day:  # the line and the indexes say what it says
        entries.remove(of_the_day)
    entries.sort(key=lambda one: (one["day"], one["by"] != "close", one["added"], -one.get("place", 0)), reverse=True)
    is_new = lambda one: home_today.fresh_until(one["added"], one["by"], country) > now.timestamp()
    new = [one for one in entries if is_new(one)]
    of_market = of_today or next((one for one in new if one["by"] == "daily" and one["story"]["kind"] == "written"), None)
    lead = max(filter(is_research, entries), key=lambda one: one["added"], default=None) or of_market or (entries[0] if entries else None)
    if of_today:  # what the market did on other days is on the page with all stories
        entries = [one for one in entries if one["day"] == today or one["story"]["kind"] != "market"]
    came_today = lambda one: one["by"] != "close" and f"{countries.local(pd.Timestamp(one['added'], unit='s', tz='UTC'), country):%Y-%m-%d}" == today
    new = sorted((one for one in entries if is_new(one)), key=lambda one: (one is not of_market, not came_today(one), one["story"]["kind"] != "written", one["id"].endswith(("day-sectors", "day-largest"))))
    of_prices = lambda chosen: sum(one["story"]["kind"] in OF_PRICES or one["by"] == "daily" for one in chosen)
    rest, named = [], {lead["story"]["ticker"]} if lead else set()
    for one in [*new, *(one for one in entries if one not in new)]:
        ticker = one["story"]["ticker"]
        if one is not lead and len(rest) < (ROWS if is_new(one) else FEWEST) and not (ticker and ticker in named) and not (one["story"]["kind"] in OF_PRICES and of_prices([lead, *rest]) >= PRICES):  # no company twice
            rest.append(one)
            named.add(ticker)
    return lead, rest, line


def day_line(snapshot, now):
    try:
        return chosen_stories(snapshot, now)[2]
    except FileNotFoundError:
        return ""


@st.cache_data(show_spinner=False, max_entries=60)
def _fact(modified, ticker):
    """The one thing to know about a company, which its own page opens with, as (name, fact), or None where nothing is strong enough."""
    if ticker not in (known := tool_data.scan_table()).index or not (lead := company_page.lead_of(ticker)):
        return None
    name = home_stories.short_name(known.at[ticker, "company"])
    return name, f"It {lead.text[len(name) + 1:]}" if lead.text.startswith(f"{name} ") else lead.text


def facts_of(entries):
    """{id: (name, fact)} for the first of these stories about one company. A warning already is a fact about its figures."""
    modified, found = tuple(tool_data.modified(name) for name in ("stocks", "prices", "estimates")), {}
    for one in entries:
        story = one["story"]
        if len(found) < FACTS and story["kind"] in ("move", "high", "option", "investor") and story["ticker"] and (fact := _fact(modified, story["ticker"])):
            found[one["id"]] = fact
    return found


def behind(one, now):
    """The headline that names a company early since the close before the story's day, as {title, publisher, link, time}, or None. It stands beside
    a move, and doesn't have to be the reason for it. India has no news about single companies."""
    story, day = one["story"], pd.Timestamp(one["day"])
    tickers = story["drawing"].get("leads") or [story["ticker"]] if story["kind"] in OF_PRICES else []
    before = day - pd.offsets.BDay(1)
    since = pd.Timestamp.combine(before.date(), countries.US.closes).tz_localize(countries.US.zone).timestamp()
    for ticker in filter(None, tickers):
        named = [name.lower() for name, _ in company_news.names_of(ticker, _company_of(ticker))]
        found = [
            item for item in tool_data.news_of(ticker) if since <= item["time"] <= min(since + 3 * 86400, now.timestamp()) and company_news.about_business(item) and company_news.worth(item["title"]) < 2
            and any(0 <= item["title"].lower().find(name) < 25 for name in named) and item["publisher"] != company_news.PRESS_RELEASES and not news_feed.NOT_NEWS.search(item["title"])]
        if found:
            return max(found, key=lambda item: (item["publisher"] in company_news.LEADING, item["title"].lower().startswith(tuple(named)), not company_news.worth(item["title"]), item["time"]))
    return None


def _company_of(ticker):
    stocks = tool_data.load("stocks").set_index("ticker")["company"]
    return stocks.get(ticker, ticker)


def told_at(one, snapshot, country):
    """The date and time of a story. One that still changes with the prices has the time of these."""
    is_live = snapshot and one["story"]["kind"] in ("market", "move") and not one["settled"]
    return countries.stamp(pd.Timestamp(snapshot["taken"]) if is_live else one["added"], country)


def row_html(one, when, name="", fact="", news=None, looked=False):
    """A story as a line that leads to its page. Its picture is the company's logo on bullarrow.com, and else its own chart. The fact has a name of its
    own, because it isn't the reason for what the story tells. news is from behind(), and looked says that we searched for it."""
    story, small = story_record.story_of(one), whom_of(one)
    logo = f' data-logo="{escaped(ticker)}"' if (ticker := company_in(story)) else ""
    known = f'<p class="fact"><b>One Thing to Know About {escaped(name)}:</b> {escaped(fact)}</p>' if fact else ""
    if news:
        from_whom = f'{escaped(news["publisher"])}, {countries.stamp(news["time"], country_choice.current())}'
        known = f'<p class="fact"><b>In the News:</b> {escaped(news["title"])}<small>, {from_whom}</small></p>'
    elif looked and story.kind == "move":
        known = '<p class="fact">We found no news report about it so far.</p>'
    return (
        f'<a class="row" href="{escaped(story_record.link_of(one))}" target="_self"><span class="mark"{logo}><span class="small">{small_picture(story)}</span></span>'
        f'<div><h3>{escaped(story.title.removesuffix("."))}</h3><p>{escaped(small)}, {when}</p>{known}</div></a>'
    )


@st.fragment(run_every=home_today_view.REDRAW_EVERY)
def draw_stories():
    country, snapshot, now = country_choice.current(), today_view.latest(), today_view.now()
    try:
        lead, rest, _ = chosen_stories(snapshot, now)
    except FileNotFoundError:
        return
    if not lead:
        return
    when = lambda one: f"<time>{told_at(one, snapshot, country)}</time>"
    is_today = lambda one: countries.local(pd.Timestamp(one["added"], unit="s", tz="UTC"), country).date() == countries.local(now, country).date()
    news = {one["id"]: behind(one, now) for one in rest} if country is countries.US else {}
    if any(news.values()):  # a move that nobody reported on comes after the others
        rest = sorted(rest, key=lambda one: one["story"]["kind"] == "move" and not news[one["id"]])
    if country is countries.US:  # the findings of our research stand above, so one story is enough here
        with st.container(key="home_stories"):
            st.html(f'<div class="now" data-made="{int(now.timestamp())}"><section class="hb hb-story"><div class="top"><h2>Big Story</h2><a href="stories" target="_self">All Stories</a></div><div class="lead">{card_html(lead, when(lead), leads=True, shared=False)}</div></section>{home_today_view.next_html(snapshot, now)}</div>')
        return
    rest = rest[:SHOWN_ROWS]
    facts = facts_of([one for one in rest if not news.get(one["id"]) and (one["story"]["kind"] != "move" or not news)])
    heading = "BullArrow Research" if is_research(lead) else "Today’s Stories" if is_today(lead) else "The Latest Stories"
    with st.container(key="home_stories"):
        st.html(
            f'<div class="now" data-made="{int(now.timestamp())}"><div class="top"><h2>{heading}</h2><a href="stories" target="_self">All Stories</a></div>'
            f'<div class="lead">{card_html(lead, when(lead), leads=True)}</div>'
            f'<div class="rows"><h2>More Stories</h2><div class="card">{"".join(row_html(one, when(one), *facts.get(one["id"], ("", "")), news.get(one["id"]), bool(news)) for one in rest)}</div></div>{home_today_view.next_html(snapshot, now)}</div>'
        )


# ---------------------------------------------------------------- the search

def draw_search(stocks):
    labels, country = top_bar.shared_options(stocks), country_choice.current()
    with st.container(key="first_look"):
        st.html(f"<h1>Know What You Own</h1><p>{'We read what companies must report and show what it means. Free.' if country is countries.US else 'See what looks good and what to watch in Indian stocks. Free.'}</p>")
        search_box.draw(labels, on_found=lambda: top_bar.open_found(labels, SEARCH), also=top_bar.other_names(), key=SEARCH, hint="Type a stock or fund" if tool_data.fund_names() else "Type a stock", button="Search",
                        first=top_bar.well_known(labels))


# ---------------------------------------------------------------- what changed

def changes_of(tickers):
    """The past month of these stocks, as home.js lists it: [day, ticker, company, link, text]."""
    country, day = country_choice.current(), pulse_view.this_day()
    _, flags = load_flags()
    names = tool_data.load("stocks").set_index("ticker")["company"]
    known = [ticker for ticker in dict.fromkeys(tickers) if ticker in names.index]
    if flags is None or not known:
        return []
    found = stock_changes.lately(pulse_view.events(), flags, tool_data.load("prices"), known, day, functools.partial(countries.money, country=country), tool_data.load("warnings"))
    return [[f"{row.day:%Y-%m-%d}", row.ticker, home_stories.short_name(names[row.ticker]), f"stock?stock={quote(row.ticker)}", row.text] for row in found.itertuples()]


def _worth(stocks, lots):
    """What the portfolio is worth and how it moved today, in words. fast_site/home_portfolio.js does the same sums."""
    try:
        names, quotes = portfolio_store.market_data(stocks)
    except FileNotFoundError:
        return {}
    quotes, _ = book.with_custom(lots, portfolio_store.only(quotes, [lot["ticker"] for lot in lots]), names)
    holdings, totals = xray.measure_value(book.as_rows(lots), quotes)
    if holdings is None:
        return {}
    change = totals["change"]
    if change is None:
        return {"worth": dollars(totals["value"])}
    percent = f"{'+' if change >= 0 else chr(0x2212)}{abs(change):.2%}"
    return {"worth": dollars(totals["value"]), "today": f"{dollars(totals['gain'], sign=True)} ({percent})" if totals["gain"] is not None else percent, "way": "up" if change > 0 else "down" if change < 0 else ""}


def own_stocks(stocks):
    """(lots, watched) of this visitor."""
    portfolio_store.restore(stocks)
    return portfolio_store.lots(book.ALL), watchlist_view.saved_list(set(stocks["ticker"]))


def draw_changes(stocks, lots, watched, open_view):
    own = bool(lots or watched)
    about = {"rows": changes_of([*(lot["ticker"] for lot in lots or []), *watched]), **(_worth(stocks, lots) if lots else {})} if own else None
    # fast_site/site.js fills in the same list for a visitor with stocks
    inside = f' data-changes="{escaped(json.dumps(about, ensure_ascii=False))}">' if own else '><p class="said"><b>Own any stocks?</b> See new prices, warnings and forecasts<span class="why"> each time you visit</span>.</p>'
    is_new = country_choice.current() is countries.US
    with st.container(key="block_changes"):
        if is_new and home_own_view.EXAMPLE and not own:
            st.html(home_own_view.block_html())
        else:
            st.html(f'{f"""<div class="top"><h2>{home_own_view.TITLE}</h2></div>""" if is_new else ""}<div class="changes"{inside}</div>')
        leads = "Watchlist" if not lots and (watched or members.has_outsiders()) else "Portfolio"
        if st.button("My Stocks" if own else "Add My Stocks", type="tertiary" if own else "secondary", key="portfolio_open"):
            if not own and leads == "Portfolio":
                portfolio_editor.start()
            open_view(leads)


def draw_script():
    """In one place, so that fast_site/build.py can save it as a file instead."""
    st.html(f"<script>{visitor_tools.SCRIPT}\n{SCRIPT}</script>", unsafe_allow_javascript=True)


def draw_landing(stocks, prices, colors, pages, open_view):
    """Draw the page. open_view(name) takes the visitor to a page or a view of Strategies."""
    draw_style(colors)
    visitor_tools.draw_style(colors)
    with st.container(key="landing"):
        draw_search(stocks)
        if country_choice.current() is countries.US:
            with st.container(key="home_new"):
                home_findings.draw(pages, countries.local(today_view.now(), countries.US).date())
                draw_changes(stocks, *own_stocks(stocks), open_view)
                draw_stories()
                home_today_view.draw_market(day_line)
                st.html(home_today_view.risk_and_strategies_html())
            st.html('<p class="source">Times are in New York. Prices come from Yahoo Finance. What companies report comes from their filings with the SEC.</p>')
            draw_script()
            return
        home_today_view.draw_map()
        with st.container(key="home_both"):
            draw_changes(stocks, *own_stocks(stocks), open_view)
            draw_stories()
            home_today_view.draw_market(day_line)
            home_today_view.draw_starts()
            home_today_view.draw_news()
        st.html(
            f'<p class="source">Times are in India. Prices come from Yahoo Finance. '
            'Headlines are found through the <a href="https://www.gdeltproject.org/" target="_blank" rel="noopener noreferrer">GDELT Project</a>. A headline or a fact isn’t always the reason for a move.</p>'
        )
        draw_script()
