"""The Strategies page of the USA: all strategies against the market, the themes, and a page for each of them.

Every return is for the years up to the last day of the tests, with that of the S&P 500 beside it. Results, rules and dates are open to
everybody, and the full list of stocks is for people with an account (members.py). The words say what a strategy does, the same for everyone,
and never what the reader should do (terms_view.py). Only drawing happens here. baskets.py and fall_odds.py have the
math, and strategy_update.py what changed last and when the strategies trade.
"""

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import backtest_engine as backtest
import backtest_view
import baskets
import blocks
import chart_tool
import fall_odds
import live_test
import live_test_view
import look
import market_board
import members
import option_tool
import portfolio_health
import small_candles
import strategy_test
import strategy_tool
import strategy_update
import strategy_update_view
import tool_data as data
import visitor_tools
from settings import ABOUT_TESTED, BLENDS, DE_OFF, FEW, GROWTH_OFF, MANY, PE_OFF, PRESETS, ROE_OFF, SHARE_COUNTS, STRATEGY_BUYS, STRATEGY_WORDS, THEME_STOCKS, THEME_WORDS, THEMES, shown_name

SIZE, THEME, WITH, LIST = "size", "theme", "with", backtest_view.LIST  # what an address calls them, next to ?pick=
THEMES_LIST = backtest_view.THEMES_LIST
NAMED = 4  # how many stocks everybody sees, and how many of those that left are named
RANKED = {  # by what a strategy ranks, as (what it takes, how that is measured)
    "fcfYield": ("that make the most cash for their price", "Spare cash of a year, divided by what the company is worth on the stock market."),
    "revenueGrowth": ("whose sales grew the most", "The latest quarter against the same quarter a year earlier."),
    "halfTrend": ("that rose most over six months", "The latest month is left out of the rise."),
    "yearTrend": ("that rose most over twelve months", "The latest month is left out of the rise."),
}
WEIGHED = {"w_val": "a low price", "w_qual": "high profits", "w_growth": "growth", "w_risk": "small swings"}
AMOUNT = 10_000
TOOLS = Path(__file__).resolve().parent / "visitor_tools"
SAVE, NEXT, PLACE = None, None, None  # fast_site/build.py puts in what saves the figures and the code of the finished page, and what gives the address of each
_part = st.components.v2.component("offherd_strategies", isolate_styles=False, js=(TOOLS / "strategies_start.js").read_text())
YEARS = strategy_test.LAST_YEARS
SORTS = {"return": f"{YEARS[-1]} Years", "fell": "Worst Fall", "trades": "Trades", "checks": "Checks"}
MARKETS = {backtest.BENCHMARK: "S&P 500", "QQQ": "Nasdaq-100"}  # what everything is compared with, as the funds that follow them
PICTURES = {
    "Quality Leaders": '<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6-5.4-3-5.4 3 1.2-6L3.3 9.3l6.1-.7z"/>',
    "Six-Month Trend": '<path d="M3 17l6-6 4 4 8-9M15 6h6v6"/>',
    "Cash on the Rise": '<circle cx="8" cy="15" r="5"/><path d="M8 13v4M14 9l4-5 4 5M18 4v11"/>',
    "Cash Machines": '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9v0M18 15v0"/>',
    "Fast Growers": '<path d="M12 21v-9M12 12C12 7 8 5 4 5c0 5 3 7 8 7zM12 14c0-4 3-6 8-6 0 4-3 6-8 6z"/>',
    "Balanced GARP": '<path d="M12 4v16M6 20h12M4 8h16M4 8l-2 6h5zM20 8l-3 6h5z"/>',
    "Deep Value": '<path d="M3 11V4h7l11 11-7 6z"/><circle cx="7.5" cy="8" r="1.4"/>',
    "Quality Compounder": '<path d="M4 20v-5h4v5M10 20v-9h4v9M16 20V5h4v15M3 20h18"/>',
    "Defensive / Low Beta": '<path d="M12 3l8 3v6c0 5-3.5 7.6-8 9-4.5-1.4-8-4-8-9V6z"/>',
    "Trend": '<path d="M3 19c6 0 6-12 18-14M21 5l-5-1M21 5l-3 4"/>',
    "Chip Makers": '<rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    "Power Companies": '<path d="M13 2L5 14h6l-1 8 9-13h-6z"/>',
    "Defense and Space": '<path d="M12 2c4 4 4 9 3 14H9C8 11 8 6 12 2zM9 13l-4 4v3l4-2M15 13l4 4v3l-4-2"/><circle cx="12" cy="9" r="1.5"/>',
    "Software": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 8.5h18M9.5 12l-2.5 2.5L9.5 17M14.5 12l2.5 2.5-2.5 2.5"/>',
    "Big Banks": '<path d="M3 9l9-5 9 5zM5 9v8M10 9v8M14 9v8M19 9v8M3 20h18"/>',
    "Drug Makers": '<rect x="2.5" y="8" width="19" height="8" rx="4" transform="rotate(-40 12 12)"/><path d="M9.4 8.9l5.2 6.2"/>',
    "Medical Devices": '<path d="M2 12h5l2-6 4 13 3-9 1.5 2H22"/>',
    "Everyday Brands": '<path d="M3 9h18l-1.6 10.5H4.6zM8 9l3-5M16 9l-3-5M9 13v3M15 13v3"/>',
    "Shops and Restaurants": '<path d="M6 8h12l1.2 12.5H4.8zM9 10.5V7a3 3 0 0 1 6 0v3.5"/>',
    "Oil and Gas": '<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11zM9 14.5a3 3 0 0 0 3 3"/>',
}
COLORS = {  # behind the picture of a theme, the same by day and by night
    "Chip Makers": "#17406b", "Software": "#40327a", "Big Banks": "#4a4326", "Drug Makers": "#6b2347", "Medical Devices": "#0f5560",
    "Everyday Brands": "#7a4312", "Shops and Restaurants": "#7a2f26", "Oil and Gas": "#2c3a45", "Power Companies": "#6b5200", "Defense and Space": "#2f4a2c",
}
PARTS = {  # for "9 of the 20 are ..."
    "Information Technology": "technology companies", "Communication Services": "media, internet and telecom companies",
    "Consumer Discretionary": "companies that depend on shoppers' spending", "Consumer Staples": "makers and sellers of everyday goods",
    "Health Care": "healthcare companies", "Financials": "banks, insurers and other financial companies", "Industrials": "industrial companies",
    "Energy": "energy companies", "Utilities": "utilities", "Real Estate": "real estate companies", "Materials": "materials companies",
}
HINDSIGHT = ("The test picks each theme's companies by their size at the time, so it doesn't know who would win. But everyone knows today which kinds of company did well, "
             "and a kind that led for ten years can trail for the next ten.")
HINDSIGHT_BRIEF = "One that led for ten years can trail for the next ten."
LOGOS = 5  # companies shown beside a theme
ASKED = {  # each of strategy_test.CHECKS, in the words of a visitor
    "firstPeriod": "Ahead of the S&P 500 up to the end of 2018", "secondPeriod": "Ahead since 2019",
    "afterAllowance": "Still ahead with doubled trading costs and an allowance for missing companies",
    "otherMonths": "Still ahead when it trades one or two months later", "earlyYears": "Ahead from 2012 to early 2017, years that no earlier test had used",
}


def write(text):
    return html.escape(str(text), quote=True)


def percent(value, digits=0, sign=False):
    text = f"{abs(value):.{digits}%}"
    zero = float(text[:-1]) == 0
    return text if zero else f"{chr(0x2212) if value < 0 else '+' if sign else ''}{text}"


def picture(name, size=""):
    color = "#ffffff" if name in THEMES else look.LIGHT["accent"]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-9 -9 42 42"><rect x="-9" y="-9" width="42" height="42" rx="11" fill="{COLORS.get(name, look.LIGHT["hero"])}"/>'
           f'<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{PICTURES[name]}</g></svg>')
    return f'<span class="bk-pic {size}">{look.svg_image(svg, "")}</span>'


NASDAQ_LINE = "#999999"
DOW = "DIA"  # one more to compare with in the chart, also a fund, so that dividends count
STYLES = {backtest.BENCHMARK: (look.LIGHT["ink"], 1.6), "QQQ": (NASDAQ_LINE, 1.2), DOW: ("#666666", 1.6, "5 3"), backtest_view.EVERYTHING: (NASDAQ_LINE, 1.2)}  # of the markets' lines: color, width, dashes
SLOTS = ("#1d4ed8", "#d97706", "#db2777", "#0891b2")  # and of further strategies. Told apart by the color-blind too, so check any new one
BLANK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 250"/>'
GRAY = "#f1f2f3"  # behind the markets, so that green always says ahead


def draw_style(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
.bk-name {{display: flex; gap: .8rem; align-items: center; min-width: 0;}} .bk-name b {{display: block; font-weight: 600; line-height: 1.3;}}
.bk-pic {{flex: none; width: 38px; height: 38px;}} .bk-pic img {{display: block; width: 100%; height: 100%;}} .bk-pic.big {{width: 56px; height: 56px;}}
.bk-both {{background: {c["tag_up"]}; color: {c["on_tag"]}; font-weight: 600;}} .bk-one {{background: color-mix(in srgb, {c["up"]} 16%, {c["surface"]}); color: {c["ink"]}; font-weight: 600;}} .bk-none {{color: {c["muted"]};}}
.bk-legend {{display: flex; flex-wrap: wrap; gap: .4rem 1.2rem; margin: .8rem 0 .6rem; color: {c["muted"]}; font-size: var(--small);}} .bk-legend > span {{display: flex; gap: .45rem; align-items: center;}}
.bk-legend i {{width: .9rem; height: .9rem; border-radius: 4px;}} .bk-legend b {{font-weight: 600;}}
.bk-note {{margin: .7rem 0 0; color: {c["muted"]}; line-height: 1.5;}} .bk-note.small {{font-size: var(--small);}} .bk-note b {{color: {c["ink"]}; font-weight: 600;}}
.bk-up {{color: {c["up"]};}} .bk-dn {{color: {red};}}
.bk-bars {{display: grid; gap: .5rem; margin: 0;}} .bk-bars div {{display: grid; grid-template-columns: 7.5rem minmax(0, 1fr) 4.8rem; gap: .6rem; align-items: center;}}
.bk-bars i {{display: block; height: 10px; border-radius: 5px; background: {c["up"]};}} .bk-bars.falls i {{background: {red};}} .bk-bars b {{text-align: right; font-weight: 600; white-space: nowrap;}}
.sg-back {{color: {c["muted"]}; text-decoration: none; display: inline-block; padding: .2rem 0;}} .sg-back:hover {{text-decoration: underline;}}
.sg-head {{display: flex; gap: 1rem; align-items: flex-start; margin: .6rem 0 0;}} .sg-head > div {{flex: 1; min-width: 0;}} .sg-head h1 {{margin: 0; padding: 0;}} .sg-head p {{margin: .2rem 0 0;}}
.st-key-block_basket {{position: relative;}} .st-key-block_basket .su-follow {{top: 1.5rem; width: 15rem; margin: 0; text-align: center;}} .su-follow button {{width: 100%;}} .su-follow small {{display: block; margin-top: .4rem; color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}}
.sg-pills {{display: flex; gap: .5rem; align-items: center; margin: 1rem 0 .4rem; overflow-x: auto; scrollbar-width: none;}}
.sg-pills > :is(a, button) {{font: inherit; font-weight: 500; white-space: nowrap; cursor: pointer; border: 1px solid {c["edge"]}; border-radius: 999px; padding: .35rem .9rem; color: {c["ink"]}; background: {c["surface"]}; text-decoration: none;}}
.sg-pills > :is([aria-current], [aria-pressed="true"]) {{background: {c["tint"]}; border-color: {c["accent"]}; color: {c["accent"]};}} .sg-pills > :focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.sg-sort {{display: flex; justify-content: space-between; align-items: center; gap: 1rem;}} .sg-sort .sg-pills {{margin: 0 0 .4rem;}} .sg-sort .bk-legend {{margin: 0 0 .4rem;}}
.sg-sort .sg-pills {{flex: none;}} .sg-sort .bk-legend {{justify-content: flex-end; gap: .1rem 1.2rem;}} .sg-pills small {{white-space: nowrap; color: {c["muted"]}; font-size: var(--small);}}
.sg-compare {{margin: .3rem 0 .5rem;}} .sg-compare a {{color: {c["accent"]}; font-weight: 500; display: inline-block; padding: .35rem 0; text-underline-offset: 3px;}}
.sg-top {{display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 2.4rem; align-items: center; margin-top: 1.2rem;}} .sg-head ~ .sg-top {{align-items: start;}} .sg-head ~ .sg-top .sg-chart img {{height: 320px;}}
.sg-returns {{width: 100%; border-collapse: collapse; margin: 1.1rem 0 0; font-variant-numeric: tabular-nums;}} .sg-returns :is(th, td) {{border: 0; border-top: 1px solid {c["line"]}; padding: .4rem .2rem; text-align: center; font-weight: 400; white-space: nowrap;}} .sg-returns thead th {{border: 0; color: {c["muted"]}; font-size: var(--small);}}
.sg-returns tr > :first-child {{text-align: left; padding-left: 0; white-space: normal;}} .sg-returns .own th {{font-weight: 600;}} .sg-returns tbody th {{white-space: nowrap !important;}} .sg-returns i {{font-style: normal; display: block; padding: .15rem .2rem; border-radius: 7px;}}
.st-key-block_baskets details.words summary {{color: {c["accent"]}; font-weight: 500;}}
.sg-dots {{display: inline-flex; gap: 3px; margin-right: .45rem; vertical-align: .08em;}} .sg-table .sg-dots i {{min-width: 0; width: 8px; height: 8px; padding: 0; border-radius: 50%; border: 1px solid {c["accent"]};}} .sg-table .sg-dots .on {{background: {c["accent"]};}}
.sg-all {{margin: .2rem 0 0; font-weight: 600;}} .sg-all span {{color: {c["muted"]}; font-weight: 400; display: inline-block; white-space: nowrap;}} .sg-all b {{margin-right: .5rem;}}
.sg-next {{margin: .35rem 0 0 !important; color: {c["accent"]}; font-weight: 600;}}
.sg-answer {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em; margin: 0 0 .5rem; padding: 0; color: {c["ink"]};}} .sg-said {{margin-top: 1rem;}} .st-key-block_baskets .block-note {{max-width: none;}} .sg-also {{display: flex; flex-wrap: wrap; justify-content: space-between; gap: .2rem 2rem; margin: .6rem 0 0; color: {c["accent"]}; font-weight: 600;}} .sg-also .sg-next {{margin: 0 !important;}} .sg-dates h2 {{margin: 0; padding: 0;}} .sg-dates .sg-soon {{display: grid;}} .sg-dates .sg-soon > * {{padding-block: 1.05rem;}} .sg-picks .sg-pills {{flex-wrap: wrap;}} .sg-picks > .sg-top {{align-items: start;}}
.sg-picks input {{position: absolute; opacity: 0;}} .sg-picks label {{position: relative; flex: none; font-weight: 500; white-space: nowrap; cursor: pointer; border: 1px solid {c["edge"]}; border-radius: 999px; padding: .35rem .9rem;}} .sg-picks label:has(input:checked) {{background: {c["tint"]}; border-color: {c["accent"]}; color: {c["accent"]};}} .sg-picks label:has(input:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.sg-picks > .sg-top {{display: none;}} {", ".join(f'.sg-picks:has(input[value="{at}"]:checked) > [data-pick="{at}"]' for at in range(len(PRESETS)))} {{display: grid;}} .sg-picks .sg-chart img {{height: 300px;}}
.sg-add {{appearance: none; font: inherit; font-weight: 500; color: {c["accent"]}; width: 100%; min-height: 44px; margin: .3rem 0 0; padding: 0 .9rem; text-align: center; text-align-last: center; background: {c["surface"]}; border: 1px dashed {c["accent"]}; border-radius: 10px; cursor: pointer;}} .sg-add:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 1px;}} .sg-add:disabled {{color: {c["muted"]}; border-color: {c["edge"]}; opacity: 1; cursor: default;}}
.sg-picks .sg-open {{margin-right: .6rem;}} .sg-top [data-with] {{background: none; border: 1px solid {c["accent"]}; color: {c["accent"]} !important; box-sizing: border-box;}} .sg-top [data-with][hidden] {{display: none;}} .sg-picks .sg-key {{display: none;}} .sg-facts i {{font-style: normal;}}
.sg-example {{margin: 0;}} .sg-example b {{display: block; font-weight: 700; font-size: var(--number); line-height: 1.25;}} .sg-example span, .sg-facts span {{color: {c["muted"]};}} .sg-facts {{margin: 1.1rem 0 0;}} .sg-facts b {{display: block; font-weight: 600;}} .sg-facts .sg-often {{display: block;}} .sg-open {{display: inline-flex; align-items: center; min-height: 2.75rem; margin: 1.1rem 0 0; padding: 0 1.3rem; border-radius: 10px; background: {c["accent"]}; color: #ffffff !important; font-weight: 600; text-decoration: none !important;}} :is(.sg-top, .sg-said) p {{line-height: 1.5;}} .sg-said .sg-answer {{line-height: 1.2;}} .sg-quiet {{margin: 0; color: {c["muted"]};}} .sg-quiet b {{color: {c["ink"]}; font-weight: 600;}}
.sg-money {{display: grid; grid-template-columns: 1fr 1fr; gap: 1.4rem; margin: 1rem 0 0;}} .sg-money :is(small, span) {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.45;}}
.sg-money strong {{display: block; font-weight: 500;}} .sg-money b {{display: block; font-size: var(--number); line-height: 1.25; font-weight: 700; font-variant-numeric: tabular-nums;}}
.sg-quiet img.logo {{display: none;}} .su-follow p:not([hidden]) + small {{display: none;}}
.sg-key {{display: flex; flex-wrap: wrap; white-space: nowrap; gap: .2rem 1.1rem; margin: 0 0 .6rem; font-size: var(--small);}} .sg-key span {{display: flex; gap: .4rem; align-items: center;}}
.sg-short, .sg-grown {{display: none;}} .sg-grown {{width: 100%; border-collapse: collapse; margin: .8rem 0 1rem; font-variant-numeric: tabular-nums;}} .sg-picks .sg-grown {{display: table; margin-bottom: .4rem;}} .sg-picks .sg-grown tr > :last-child {{padding: 0; width: 30px;}} .sg-picks .sg-grown tr > :not(:first-child) {{padding-left: .3rem;}} .sg-grown button {{font: inherit; font-size: var(--block-title); line-height: 1; width: 44px; height: 40px; margin: -4px -14px -4px 0; color: {c["muted"]}; background: none; border: 0; cursor: pointer;}} .sg-grown button:hover {{color: {c["ink"]};}} .sg-grown button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -4px;}} :is(.sg-key, .sg-grown) .candle {{width: 12px; height: 12px; background: linear-gradient(90deg, {chart_tool.UP[False]} 45%, transparent 45% 55%, {chart_tool.DOWN[False]} 55%);}} .sg-key .line, .sg-grown .line {{width: 16px; height: 2px; background: {c["ink"]};}} .sg-key .nasdaq, .sg-grown .nasdaq {{background: {NASDAQ_LINE};}}
.sg-grown :is(th, td) {{border: 0; border-top: 1px solid {c["line"]}; padding: .4rem 0 .4rem .5rem; text-align: right; font-weight: 500; white-space: nowrap;}} .sg-grown tr > :first-child {{text-align: left; font-weight: 400; padding-left: 0; white-space: normal;}} .sg-grown thead th {{border: 0; padding-block: 0 .3rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.sg-grown .own :is(th, td) {{font-weight: 700;}} .sg-grown tbody th {{padding-left: 1.5rem !important; text-indent: -1.5rem;}} .sg-grown i {{text-indent: 0;}} .sg-grown .own td {{font-size: var(--block-title);}} .sg-grown i {{display: inline-block; margin-right: .5rem; vertical-align: middle;}} .sg-grown .candle {{width: 16px;}}
.sg-chart {{position: relative; margin: 0 3.2rem 1.6rem 0; border-bottom: 1px solid {c["line"]};}} .sg-chart img {{display: block; width: 100%; height: 250px;}}
.sg-chart :is(.up, .along) span {{position: absolute; color: {c["muted"]}; font-size: var(--small);}} .sg-chart .up span {{left: calc(100% + .4rem); transform: translateY(-50%);}} .sg-chart .along span {{top: calc(100% + .1rem); transform: translateX(-50%);}}
.sg-chart .up b {{position: absolute; left: calc(100% + 1px); transform: translateY(-50%); padding: 0 .3rem; border-radius: 3px; color: #ffffff; font-size: var(--small); font-weight: 600; line-height: 1.5; font-variant-numeric: tabular-nums;}} .sg-chart .up em {{position: absolute; padding: 0 .3rem; color: {c["muted"]}; font-size: var(--small); font-style: normal; line-height: 1.2; font-variant-numeric: tabular-nums; pointer-events: none; text-shadow: 0 0 3px {c["surface"]}, 0 0 3px {c["surface"]}, 0 0 3px {c["surface"]};}} .sg-chart .up em.left {{transform: translateX(-100%);}} .sg-chart .up .top {{margin-top: -.6em;}} .sg-chart .up .low {{margin-top: .2em;}}
.sg-foot {{display: flex; align-items: center; gap: .15rem; margin: .3rem 0 .6rem;}} .sg-foot button {{font: inherit; font-size: var(--table); font-weight: 500; min-height: 36px; padding: 0 .6rem; border: 0; border-radius: 6px; color: {c["ink"]}; background: none; white-space: nowrap; cursor: pointer;}} .sg-foot button:hover {{background: {GRAY};}} .sg-foot button[aria-pressed="true"] {{background: {c["tint"]}; color: {c["accent"]};}} .sg-foot button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.sg-foot .sg-full {{display: flex; align-items: center; gap: .45rem; margin-left: auto; border: 1px solid {c["line"]};}} .sg-full svg {{width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;}} @supports not selector(:popover-open) {{.sg-foot .sg-full {{display: none;}}}}
/* the full screen: the same part of the page, above everything else */
.sg-top.big {{position: fixed; inset: 0; width: 100vw; height: 100dvh; max-width: none; max-height: none; margin: 0 !important; padding: max(1rem, env(safe-area-inset-top)) max(1.4rem, env(safe-area-inset-right)) max(.8rem, env(safe-area-inset-bottom)) max(1.4rem, env(safe-area-inset-left)); border: 0; box-sizing: border-box; overflow: auto; overscroll-behavior: contain; background: {c["surface"]}; color: {c["ink"]}; display: grid; grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); gap: .8rem 2.4rem; align-items: stretch;}}
.sg-picks .sg-top.big {{grid-template-columns: 21rem minmax(0, 1fr);}} .sg-top.big > .sg-bar {{grid-column: 1 / -1; order: -3 !important; display: flex !important; justify-content: space-between; align-items: center; gap: 1rem;}} .sg-bar b {{font-size: var(--block-title); font-weight: 600;}} .sg-bar button {{font: inherit; font-weight: 500; display: flex; align-items: center; gap: .45rem; min-height: 44px; padding: 0 .9rem; border: 1px solid {c["line"]}; border-radius: 8px; color: {c["ink"]}; background: none; cursor: pointer;}} .sg-bar button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 1px;}}
.sg-top.big > div:has(> .sg-chart) {{display: flex; flex-direction: column; min-width: 0; min-height: 0;}} .sg-top.big .sg-chart {{flex: 1 1 0; min-height: 200px;}} .sg-top.big .sg-chart img {{height: 100% !important;}} .sg-top.big :is(.sg-full, .bk-note, .sg-open, .sg-example), .sg-top:not([data-pick]).big > div:not(.sg-bar, :has(> .sg-chart)) {{display: none !important;}} .sg-top.big .sg-key {{display: flex;}} .sg-picks .sg-top.big .sg-key {{display: none;}}
.sg-chart .along .start {{left: 0; transform: none;}} .sg-chart .along .end {{left: auto; right: 0; transform: none;}}
[data-lines] {{touch-action: pan-y; cursor: crosshair; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none;}} [data-lines]:focus {{outline: none;}} [data-lines]:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 4px;}} [data-lines] img {{pointer-events: none;}}
.sg-chart.live > :is(img, .up, .along) {{visibility: hidden;}} .sg-chart .drawn {{position: absolute; inset: 0;}} .sg-chart .drawn svg {{display: block; width: 100%; height: 100%; overflow: visible;}}
.sg-day {{position: absolute; top: 0; bottom: 0; border-left: 1px solid {c["ink"]}; pointer-events: none;}} :is(.sg-day, .sg-fell) i {{position: absolute; width: 9px; height: 9px; margin: -5.5px 0 0 -6px; border: 1px solid {c["surface"]}; border-radius: 50%;}}
.sg-fell {{position: absolute; top: 0; bottom: 0; box-sizing: border-box; min-width: 2px; background: color-mix(in srgb, {red} 13%, transparent); border: solid {red}; border-width: 0 1px; pointer-events: none;}} .sg-fell i {{background: {red};}}
.sg-told {{margin: 0 0 .6rem;}}
.sg-read {{display: flex; flex-wrap: wrap; align-items: center; align-content: center; gap: 0 .9rem; min-height: 2.7rem; line-height: 1.35rem; margin: 0 0 .5rem; color: {c["muted"]}; font-size: var(--small); font-variant-numeric: tabular-nums;}} .sg-read.on {{color: {c["ink"]}; font-weight: 500;}} .sg-read b {{font-weight: 600;}} .sg-read span {{display: inline-flex; align-items: center; gap: .35rem; min-width: 0; white-space: nowrap;}} .sg-read i {{flex: none;}} .sg-read em {{overflow: hidden; text-overflow: ellipsis; color: {c["muted"]}; font-style: normal; font-weight: 400;}} .sg-read .line {{width: 14px; height: 3px; border-radius: 2px;}} .sg-read .candle {{width: 12px; height: 12px; background: linear-gradient(90deg, {chart_tool.UP[False]} 45%, transparent 45% 55%, {chart_tool.DOWN[False]} 55%);}}
.sg-money i {{font-style: normal;}} .sg-key {{margin-bottom: .3rem !important;}}
.sg-table {{width: 100%; border-collapse: collapse; margin: 0; border: 0;}}
.sg-table :is(td, th) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .5rem .7rem; text-align: right; font-weight: 400; font-variant-numeric: tabular-nums; vertical-align: middle; white-space: nowrap;}}
.sg-table th {{color: {c["muted"]}; font-size: var(--small);}} .sg-table :is(td, th) + * {{border-left: 1px solid {c["line"]};}} .sg-table tr > :first-child {{text-align: left; padding-left: .2rem;}}
.sg-table .bk-year {{text-align: center;}} :is([data-by="return"] :is(th, td).c-10, [data-by="now"] :is(th, td).c-now, [data-by="fell"] th.c-fell, [data-by="fell"] td.c-fell:not(.bk-dn), [data-by="trades"] :is(th, td).c-trades, [data-by="checks"] :is(th, td).c-last) {{color: {c["ink"]}; font-weight: 600;}} .sg-table i {{font-style: normal; display: inline-block; min-width: 4.2rem; padding: .25rem .4rem; border-radius: 7px;}}
.sg-table .market td {{background: {GRAY}; font-weight: 600;}} .sg-table .market td:first-child {{padding-left: calc(38px + 1rem);}} .sg-table small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400; line-height: 1.35;}} .sg-table b {{font-weight: 600;}}
.sg-table a {{color: {c["ink"]}; text-decoration: none;}} [data-sorted] {{container-type: inline-size;}} .sg-table td:first-child {{position: relative;}} .sg-table a::after {{content: ""; position: absolute; inset: 0 auto 0 0; width: 100cqw;}} /* the whole row, from its first cell: Safari can't measure from a row */ .sg-table a:focus-visible::after {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}} .sg-table a > span > b:first-child::after {{content: "\\00a0›"; color: {c["muted"]};}} .sg-table tbody tr:not(.market):hover {{background: {GRAY};}} .sg-more, .sg-go, .sg-fold input {{display: none;}} .sg-logos {{display: flex; gap: .3rem; margin: .35rem 0 0 calc(38px + .8rem);}} .sg-logos:not(:has(img)) {{display: none;}} .sg-logos img {{display: block; width: 22px; height: 22px; border-radius: 6px; margin: 0;}} .sg-line {{width: 17rem;}} .sg-line div {{display: flex; gap: .6rem; align-items: center;}} .sg-line img {{display: block; flex: 1; width: 0; min-width: 0; height: 64px;}} .sg-line b {{width: 4.4rem;}} .has-now .sg-line {{width: 12.4rem;}} .has-now .bk-year i {{min-width: 3.8rem; padding-inline: .3rem;}} .sg-table td:first-child small {{white-space: normal;}}
.sg-two {{display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 2.6rem;}} .sg-two > :only-child {{grid-column: 1 / -1;}} .sg-two.even {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}} .sg-two > div > h2 {{margin: 0; padding: 0;}}
.sg-moved {{list-style: none; margin: .8rem 0 0 !important; padding: 0 !important;}} .sg-moved li {{display: grid; grid-template-columns: 11rem minmax(0, 1fr) 4.2rem; gap: .8rem; align-items: center; padding: .5rem 0; margin: 0 !important; font-size: var(--text);}}
.sg-moved div {{position: relative; height: 14px;}} .sg-moved i {{position: absolute; top: 0; height: 14px; border-radius: 3px;}} .sg-moved u {{position: absolute; top: -6px; height: 26px; width: 1px; background: {c["edge"]};}}
.sg-moved b {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}} .sg-moved .market {{font-weight: 600;}}
.sg-steps {{list-style: none; margin: .8rem 0 0 !important; padding: 0 !important;}} .sg-steps li {{padding: .75rem 0 !important; border-top: 1px solid {c["line"]}; margin: 0 !important; font-size: var(--text); line-height: 1.5;}} .sg-steps b {{display: block; font-weight: 600;}} .sg-steps a {{color: inherit;}}
.sg-steps:is(.side, .two) {{margin-top: 0 !important;}} .sg-steps.side {{display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 0 2rem;}} .sg-steps.two {{display: grid; grid-template-columns: 1fr 1fr; gap: 0 2.4rem;}}
.sg-soon {{display: none; grid-template-columns: auto minmax(0, 1fr); margin: .5rem 0 0; line-height: 1.45;}} .sg-soon > * {{padding: .55rem 0; border-top: 1px solid {c["line"]};}} .sg-soon > span {{color: {c["accent"]}; font-weight: 600; padding-right: .8rem; white-space: nowrap;}} .sg-soon b {{display: block; font-weight: 600;}}
.sg-steps.numbered li {{padding: .95rem 0 !important; display: grid; grid-template-columns: 1.9rem minmax(0, 1fr); gap: .8rem;}} .sg-steps u {{text-decoration: none; width: 1.9rem; height: 1.9rem; border-radius: 50%; background: {c["tint"]}; color: {c["accent"]}; font-weight: 600; display: grid; place-items: center;}}
.sg-flow {{display: grid; grid-template-columns: repeat(3, 1fr); border: 1px solid {c["line"]}; border-radius: 10px; overflow: hidden; line-height: 1.5;}} .sg-flow div {{padding: .8rem 1rem; border-left: 1px solid {c["line"]};}} .sg-flow div:first-child {{border: 0; background: {c["tint"]};}}
.sg-flow small {{color: {c["muted"]}; font-size: var(--small);}} .sg-flow b {{display: block; font-weight: 600; font-size: var(--block-title); margin: .1rem 0;}}
.sg-won {{display: grid; grid-template-columns: repeat({len(WON)}, minmax(0, 1fr)); gap: 0 2.4rem; margin-top: .4rem;}} .sg-won :is(small, span) {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}} .sg-won small {{font-size: var(--text); color: {c["ink"]};}} .sg-won b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.3; font-variant-numeric: tabular-nums;}} .sg-won div > i {{display: block; height: 6px; margin: .3rem 0 .5rem; border-radius: 3px; background: {c["line"]};}} .sg-won i i {{display: block; height: 100%; border-radius: 3px; background: {c["mark"]};}} .sg-by {{margin: 1.3rem 0 .5rem; font-weight: 600;}}
.sg-years {{display: grid; grid-template-columns: repeat(var(--count), 1fr); border: 1px solid {c["line"]}; border-radius: 10px; overflow: hidden;}} .sg-years div {{text-align: center; padding: .6rem .1rem; margin: -1px 0 0 -1px; border: solid {c["line"]}; border-width: 1px 0 0 1px;}}
.sg-years .ahead {{background: {c["tint"]};}} .sg-years b {{display: block; font-weight: 600; font-variant-numeric: tabular-nums;}} .sg-years small {{display: block; color: {c["muted"]}; font-size: var(--small);}}
.sg-stocks {{list-style: none; padding: 0 !important; margin: .4rem 0 0 !important; columns: 2; column-gap: 2.4rem;}} .sg-stocks li {{display: flex; gap: .7rem; align-items: center; padding: .5rem 0 !important; margin: 0 !important; min-height: 2.75rem; border-bottom: 1px solid {c["line"]}; break-inside: avoid; font-size: var(--text);}}
.sg-since {{display: grid; grid-template-columns: 1fr 1fr; column-gap: 2.4rem; margin: .4rem 0 0; color: {c["muted"]}; font-size: var(--small); text-align: right;}} .sg-since + .sg-stocks {{margin-top: 0 !important;}}
.sg-stocks a {{display: flex; gap: .7rem; align-items: center; min-width: 0; color: {c["ink"]}; text-decoration: none;}} .sg-stocks a:hover {{text-decoration: underline;}} .sg-stocks img.logo {{width: 26px; height: 26px; border-radius: 6px; margin: 0;}}
.sg-stocks b {{margin-left: auto; font-weight: 600; font-variant-numeric: tabular-nums;}} .sg-stocks em {{font-style: normal; font-size: var(--small); color: {c["accent"]}; background: {c["tint"]}; border-radius: 99px; padding: .05rem .5rem;}} .sg-stocks small {{color: {c["muted"]}; font-size: var(--small); font-variant-numeric: tabular-nums;}}
.sg-checks {{list-style: none; margin: .4rem 0 0 !important; padding: 0 !important;}} .sg-checks li {{display: flex; justify-content: space-between; gap: 1rem; margin: 0 !important; padding: .6rem 0 !important; border-top: 1px solid {c["line"]}; font-size: var(--text); line-height: 1.4;}}
.sg-checks small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .sg-checks b {{font-weight: 600;}} .sg-checks .yes b {{color: {c["up"]};}} .sg-checks .no b {{color: {red};}}
.sg-fold summary {{cursor: pointer; color: {c["accent"]}; font-weight: 500; padding: .6rem 0;}}
@supports selector(::details-content) {{@media (min-width: 641px) {{.sg-fold summary {{display: none;}} .sg-fold::details-content {{content-visibility: visible; display: block;}}}}}} /* on a phone they open with a press */
.sg-take {{display: flex; flex-wrap: wrap; gap: .6rem; align-items: center; margin: .9rem 0 0;}} .sg-take label {{display: flex; gap: .6rem; align-items: center; color: {c["muted"]};}}
.sg-take input {{font: inherit; font-weight: 600; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["accent"]}; border-radius: 10px; padding: .5rem .8rem; width: 8.5rem;}}
.sg-take button {{font: inherit; font-weight: 500; cursor: pointer; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 10px; padding: .5rem .95rem; min-height: 2.75rem;}}
.sg-take button:hover {{border-color: {c["accent"]};}} .sg-take :is(input, button):focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
@media (min-width: 1001px) {{.sg-head:has(~ .su-follow) {{padding-right: 17rem;}}}}
@media (max-width: 1000px) {{.st-key-block_basket .su-follow {{position: static; width: 100%; max-width: 24rem; margin: 1.2rem auto 0;}} .sg-top, .sg-two, .sg-two.even {{grid-template-columns: minmax(0, 1fr); gap: 1.3rem;}}}}
@media (min-width: 641px) and (max-width: 1080px) {{.sg-table :is(td, th) {{padding-inline: .3rem;}} .sg-table i {{min-width: 3.4rem; padding-inline: .2rem;}} .sg-table .sg-dots {{display: none;}}}} /* tablets: every column that fits, none past the edge */
@media (min-width: 641px) and (max-width: 920px) {{.sg-table :is(.c-1, .c-3) {{display: none;}}}}
@media (min-width: 641px) and (max-width: 760px) {{.sg-table:not([data-by="checks"]) .c-last, .sg-table[data-by="checks"] .c-trades {{display: none;}}}}
.has-now th.c-last {{white-space: normal;}}
@media (min-width: 641px) and (max-width: 1200px) {{.has-now .sg-line {{width: auto;}} .has-now .sg-line img, .has-now th.c-last small {{display: none;}} .has-now :is(td, th) {{padding-inline: .3rem;}}}} /* no room for the small charts, the large one stands below */
@media (min-width: 641px) and (max-width: 920px) {{.has-now :is(.c-1, .c-3, .c-trades) {{display: none;}}}}
@media (min-width: 641px) and (max-width: 760px) {{.has-now .c-last {{display: none;}}}}
@media (max-width: 1150px) {{.sg-read {{min-height: calc(var(--rows, 2) * 1.35rem);}}}}
@media (max-width: 380px) {{[data-sorted] .sg-pills small {{display: none;}}}}
@media (max-width: 640px) {{
  .bk-name {{gap: .6rem;}} .bk-pic {{width: 34px; height: 34px;}} .bk-pic.big {{width: 46px; height: 46px;}}
  .sg-head {{flex-wrap: wrap;}} .su-follow button, .sg-pills > :is(a, button) {{min-height: 2.75rem;}} .sg-pills > a {{display: inline-flex; align-items: center;}}
 .sg-long {{display: none;}}
  .sg-answer {{font-size: 1.375rem !important;}} .sg-top {{margin-top: .4rem;}} .sg-back-at {{display: none !important;}} .st-key-block_intro {{gap: .5rem;}} .sg-chart img, .sg-head ~ .sg-top .sg-chart img {{height: 210px;}} .sg-foot {{justify-content: space-between; gap: 0;}} .sg-foot button {{min-height: 44px; padding: 0 .55rem;}} .sg-foot .sg-full {{margin: 0; width: 44px; justify-content: center; padding: 0;}} .sg-full span {{display: none;}} .sg-picks .sg-top.big {{grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(220px, 1fr) auto;}} .sg-top.big > div:has(> .sg-chart) {{order: -1 !important;}} .sg-top.big .sg-facts {{display: none;}} .sg-top.big .sg-bar + div {{display: block !important;}} .sg-returns {{table-layout: fixed; font-size: var(--small);}} .sg-returns :is(th, td) {{padding: .4rem 0;}} .sg-returns tr > :first-child {{width: 5.4rem;}} .sg-returns i {{padding: .15rem 0; margin: 0 .1rem;}} .sg-years {{grid-template-columns: repeat(5, 1fr);}} .sg-won {{gap: 0 .9rem;}} .sg-stocks {{columns: 1;}} .sg-since {{grid-template-columns: 1fr;}} .sg-since span + span {{display: none;}}
  .sg-head {{align-items: flex-start;}} .sg-head ~ .sg-top {{gap: 0;}} .sg-head ~ .sg-top > div:first-child {{display: contents;}} .sg-head ~ .sg-top .sg-grown {{order: -2;}} .sg-head ~ .sg-top > div:has(> .sg-chart) {{order: -1;}} .sg-pills:not([role]) {{display: grid; grid-template-columns: 1fr 1fr;}} .sg-pills:not([role]) small {{grid-column: 1 / -1;}} .sg-pills > a {{justify-content: center;}}
 
  .sg-read.on {{gap: 0 .5rem;}} .sg-read.on b + span {{flex: 1 1 calc(100% - 7rem);}} .sg-read.on span ~ span {{flex: 0 0 calc(50% - .25rem);}} .sg-read.on span {{gap: .2rem;}} .sg-read .line {{width: 10px;}} .sg-short {{display: inline;}} .sg-money, .sg-top:has(.sg-grown) .sg-key {{display: none;}} .sg-grown {{display: table;}}
  .sg-head:has(.big) {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .5rem .8rem; align-items: center;}} .sg-head:has(.big) > div {{display: contents;}} .sg-head:has(.big) p {{grid-column: 1 / -1; margin: 0 !important;}}
  .sg-steps.two {{grid-template-columns: minmax(0, 1fr);}} .sg-soon {{display: grid;}} .sg-soon ~ :is(.sg-steps, .sg-flow) {{display: none;}}
  .sg-moved li {{padding: .24rem 0; grid-template-columns: 8.6rem minmax(0, 1fr) 3.8rem; gap: .4rem;}} .sg-moved span {{font-size: var(--small);}}
  /* one line for each: name, longest return, worst fall. A press shows the rest */
  [data-sorted] {{display: flex; flex-direction: column;}} .sg-sort {{display: contents;}} .sg-sort .bk-legend {{order: 1;}} [data-sorted] .sg-pills {{gap: .4rem;}} [data-sorted] .sg-pills > button {{padding: .35rem .6rem; flex: 1;}} [data-sort="trades"] {{display: none;}}
  .sg-table, .sg-table :is(thead, tbody) {{display: block; width: 100%;}} .sg-table thead {{position: sticky; top: var(--bar, 0px); z-index: 3; background: {c["surface"]};}}
  .sg-table tr {{display: flex; flex-wrap: wrap; align-items: center; border-bottom: 1px solid {c["line"]}; padding: .25rem 0;}} .sg-table :is([data-return], .market) {{position: relative;}} /* a flex box here and no table row, so Safari does measure from it */ .sg-table :is(td, th) {{display: none; order: 3; border: 0 !important; padding: 0 !important; text-align: center !important;}}
  .sg-table tr > :first-child {{display: block; order: 0; flex: 0 0 calc(100% - 9.2rem); text-align: left !important; position: static; min-width: 0; white-space: normal;}} .sg-table tr > .c-10 {{display: block; order: 1; flex: 0 0 4.3rem;}} .sg-table tr > .c-fell, .sg-table[data-by="checks"] tr > .c-last {{display: block; order: 2; flex: 0 0 3.7rem; white-space: normal;}} .sg-table[data-by="checks"] tr:not(.open) > .c-fell, .sg-table .market.open > .c-trades, .sg-table:not([data-by="checks"]) .market.open > .c-last {{display: none !important;}} .sg-table th {{line-height: 1.2;}}
  .sg-table i {{display: block; min-width: 0; padding: .2rem 0;}} .sg-table tr:not(.open) .sg-dots {{display: none;}} .sg-table a::after {{display: none;}} .sg-table .bk-name {{min-height: 44px; gap: .6rem;}} .sg-table .bk-name b::after {{display: none;}} .sg-table tr:not(.open) > td:first-child small {{display: none;}}
  .sg-more {{-webkit-tap-highlight-color: transparent; display: block; position: absolute; inset: 0; z-index: 1; width: 100%; background: none; border: 0; cursor: pointer;}} .sg-more::after {{content: ""; position: absolute; right: .3rem; top: 1.35rem; width: 7px; height: 7px; border: solid {c["muted"]}; border-width: 0 1.6px 1.6px 0; transform: rotate(45deg);}} .open .sg-more::after {{transform: rotate(225deg); top: 1.6rem;}} .sg-more:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
  .sg-table .open {{padding-bottom: .8rem;}} .sg-table .open > :is(.c-1, .c-3, .c-5) {{display: block; order: 3; flex: 1 0 30%; margin-top: .5rem;}} .sg-table .open > :is(.c-trades, .c-last) {{display: block; order: 4; flex: 1 0 45%; margin-top: .6rem;}} .sg-table .open > .sg-go {{display: block; order: 5; flex: 0 0 100%; margin-top: .8rem;}}
  .sg-table .open td[data-of]::before {{content: attr(data-of); display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}} .sg-table:not([data-by="checks"]) .open > .c-fell::before, .sg-table[data-by="checks"] .open > .c-last::before, .sg-table .open > .c-10::before {{display: none !important;}} .sg-table[data-by="checks"] .open > .c-fell {{order: 4; flex: 1 0 45%; margin-top: .6rem;}} .sg-table[data-by="checks"] .open > .c-last {{order: 2; flex: 0 0 3.7rem; margin-top: 0;}} .sg-table[data-by="checks"] .open .sg-dots {{display: none;}} .sg-table .open > :is(.c-1, .c-3, .c-5) i {{margin: 0 .15rem;}} .sg-table .open .sg-line div {{justify-content: center;}} .sg-table .open .sg-line img {{display: none;}} .sg-table .open .sg-line b {{width: auto;}}
  .has-now tr > :first-child {{flex-basis: calc(100% - 9.8rem);}} .has-now tr > .c-now {{display: block; order: 2; flex: 0 0 4.3rem;}} .has-now[data-by="fell"] tr:not(.open) > .c-now, .has-now:not([data-by="fell"]) tr:not(.open) > .c-fell, .has-now:not([data-by="fell"]) thead .c-fell {{display: none;}} .has-now tr > .c-fell {{flex-basis: 4.3rem;}} .has-now tr > :is(.c-10, .c-now) i {{margin: 0 .15rem;}} .has-now tr:not(.open) .sg-more::after {{top: calc(50% - 6px);}}
  .has-now[data-by="fell"] .open > .c-now, .has-now:not([data-by="fell"]) .open > .c-fell {{order: 4; flex: 1 0 30%; margin-top: .6rem;}} .has-now:not([data-by="fell"]) .open > .c-now::before {{display: none !important;}} .has-now:not([data-by="fell"]) .open > .c-fell::before {{display: block !important;}} .has-now .open > :is(.c-trades, .c-last) {{flex: 1 0 30%;}} .sg-logos {{margin: -.1rem 0 .3rem calc(34px + .6rem);}} .sg-logos img {{width: 18px; height: 18px; border-radius: 5px;}} .has-now .sg-pills > button[data-sort] {{flex: 1 0 auto;}}
  .sg-go a {{position: relative; z-index: 2; display: flex; align-items: center; justify-content: center; min-height: 44px; border: 1px solid {c["accent"]}; border-radius: 10px; color: {c["accent"]}; font-weight: 600;}}
  .sg-table .market {{background: {GRAY};}} .sg-table .market td {{background: none;}} .sg-table .market td:first-child {{padding: .55rem .7rem !important;}} .sg-table .market:last-of-type {{border-radius: 0;}}
  @media (scripting: none) {{.sg-more {{display: none;}} .sg-table a::after {{display: block; inset: 0; width: auto;}}}}
  .st-key-block_baskets .block-note, .st-key-block_themes .block-note, .st-key-block_example .block-note {{display: none;}} [data-testid="stLayoutWrapper"]:has(> .st-key-block_intro) {{order: -2;}} [data-testid="stLayoutWrapper"]:has(> .st-key-block_example) {{order: -1;}} /* the chart right below the result */
  .sg-two:has(.sg-fold) {{gap: 0;}} .sg-fold label {{display: flex; justify-content: space-between; align-items: center; min-height: 48px; cursor: pointer;}} .sg-fold input {{display: block; position: absolute; opacity: 0;}} .sg-fold label::after {{content: ""; margin: -4px .4rem 0 0; width: 8px; height: 8px; border: solid {c["muted"]}; border-width: 0 1.6px 1.6px 0; transform: rotate(45deg);}} .sg-fold:has(:checked) label::after {{transform: rotate(225deg); margin-top: 6px;}} .sg-fold:has(:focus-visible) {{outline: 2px solid {c["accent"]};}} .sg-fold:has(input:not(:checked)) ~ * {{display: none !important;}} .st-key-block_quarter .sg-dates {{border-bottom: 1px solid {c["line"]};}} .sg-dates:has(:checked) {{padding-bottom: 1rem;}}
  .bk-legend {{gap: .3rem .7rem;}} .bk-legend > span {{gap: .3rem;}} .st-key-block_baskets {{gap: 0;}} .st-key-block_baskets:has(.sg-fold input:not(:checked)) details {{display: none;}} .sg-said {{margin-top: .3rem;}} .st-key-block_quarter .sg-dates {{order: -1;}} .sg-dates .sg-soon > * {{padding-block: .55rem;}} .sg-picks .sg-pills {{flex-wrap: nowrap; gap: .4rem; margin-top: .2rem;}} .sg-picks label {{display: inline-flex; align-items: center; min-height: 2.75rem; padding: .35rem .7rem;}} .sg-picks .sg-example b {{display: none;}} .sg-picks > .sg-top > div:first-child {{display: contents;}} .sg-picks > .sg-top {{gap: 0;}} .sg-picks > .sg-top > div:last-child {{order: -1;}} .sg-picks .sg-facts {{order: 2; margin: .4rem 0 0;}} .sg-picks .sg-open {{order: 3; justify-content: center; margin-right: 0;}} .sg-add {{margin-bottom: .8rem;}} .sg-top [data-with] {{margin: .6rem 0 0;}} .sg-picks .sg-chart img {{height: 190px;}} .sg-sort .bk-legend {{justify-content: flex-start; margin: .7rem 0 0; gap: .1rem .7rem;}} .bk-legend i {{width: .75rem; height: .75rem;}}
}}
/* all of them by what $10,000 became, with the chosen one beside them */
.race {{display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 0 2.4rem; align-items: start; margin-top: 1.1rem;}} .sg-picks.race > .sg-top {{margin: 0; gap: .5rem; grid-template-columns: minmax(0, 1fr);}} .sg-picks.race .sg-chart img {{height: 205px;}} .race .sg-read {{min-height: 1.4rem; margin-bottom: .3rem;}} .race .sg-foot {{margin-bottom: 0;}}
.sg-rank {{font-variant-numeric: tabular-nums;}} .sg-picks .sg-rank :is(label, .market), .sg-rank-head {{display: grid; grid-template-columns: minmax(0, 1fr) 5.2rem 5rem; align-items: center; min-height: 37px; margin: 0; padding: 0 .6rem; border: 0; border-bottom: 1px solid {c["line"]}; border-radius: 0; box-sizing: border-box; font-weight: 400;}} .sg-rank :is(label, .market, .sg-rank-head) > :not(:first-child) {{text-align: right;}} .sg-rank b {{font-weight: 600;}}
.sg-rank-head {{min-height: 28px !important; color: {c["muted"]}; font-size: var(--small);}} .sg-picks .sg-rank label > span:first-child {{font-weight: 500;}} .sg-rank .line {{display: inline-block; width: 16px; height: 3px; margin-right: .5rem; vertical-align: middle; background: {c["ink"]};}} .sg-rank .nasdaq {{background: {NASDAQ_LINE};}} .sg-rank [data-rank] {{position: relative;}} .sg-rank [data-rank]::after {{content: ""; position: absolute; left: 0; bottom: -1px; height: 4px; width: var(--long); border-radius: 0 2px 2px 0; background: {c["ink"]}; transition: width .35s;}} .sg-rank [data-rank="QQQ"]::after {{background: {NASDAQ_LINE};}} .sg-rank [data-beat="yes"]::after {{background: {c["up"]};}} .sg-rank [data-beat="no"]::after {{background: {market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]};}} @media (prefers-reduced-motion: reduce) {{.sg-rank [data-rank]::after {{transition: none;}}}} .sg-picks .sg-rank .market span:first-child {{font-weight: 500;}} @media (hover: hover) {{.sg-picks .sg-rank label:hover {{background: {GRAY};}}}} .sg-picks .sg-rank label:has(input:checked) {{background: {c["tint"]}; color: {c["ink"]}; box-shadow: inset 3px 0 0 {c["accent"]};}} .sg-rank label:has(:checked) > span:first-child {{font-weight: 700 !important;}}
.st-key-block_baskets .block-note {{margin-bottom: .9rem;}}
.sg-own {{display: flex; justify-content: space-between; align-items: center; gap: 1rem;}} .sg-own p {{margin: 0;}} .sg-own b {{font-size: var(--block-title); font-weight: 600; margin-right: .6rem;}} .sg-own span {{color: {c["muted"]};}} .sg-picks .sg-own .sg-open {{flex: none; margin: 0; min-height: 2.4rem; padding: 0 1rem;}}
.race .sg-top:not(.big) .sg-tools {{display: flex; flex-wrap: wrap; align-items: center; gap: .3rem 1rem;}} .race .sg-top:not(.big) .sg-tools :is(.sg-grown, tbody) {{display: flex; flex-wrap: wrap; gap: .1rem 1rem; margin: 0; width: auto;}} .race .sg-top:not(.big) .sg-tools tr {{display: flex; align-items: center;}} .race .sg-top:not(.big) .sg-tools :is(thead, [data-end], [data-fell]) {{display: none;}} .race .sg-top:not(.big) .sg-tools :is(th, td) {{border: 0; padding: 0 !important; text-indent: 0; font-size: var(--small); width: auto; font-weight: 500;}} .race .sg-top:not(.big) .sg-tools button {{width: 28px; height: 28px; margin: 0;}} .race .sg-top:not(.big) .sg-add {{width: auto; min-height: 32px; margin: 0 0 0 auto; padding: 0 .8rem; font-size: var(--small); border-radius: 8px;}}
.sg-holds {{border: solid {c["line"]}; border-width: 1px 0; padding: .6rem 0;}} .sg-holds p {{margin: 0; display: flex; justify-content: space-between; gap: 1rem;}} .sg-holds p > b {{font-weight: 600;}} .sg-holds p span {{color: {c["muted"]}; font-size: var(--small);}} .sg-holds ul {{list-style: none; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0 2rem; margin: .3rem 0 !important; padding: 0 !important;}} .sg-holds li {{display: flex; justify-content: space-between; align-items: center; gap: .6rem; min-height: 32px; margin: 0 !important; padding: 0 !important; font-variant-numeric: tabular-nums;}} .sg-holds li a {{color: {c["ink"]}; font-weight: 500; text-decoration: none; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .sg-holds li a:hover {{text-decoration: underline;}} .sg-holds li b {{font-weight: 500;}} .sg-since-all {{display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 1rem; color: {c["muted"]}; font-size: var(--small);}} .sg-since-all div {{display: inline;}} .sg-since-all b {{color: {c["ink"]}; font-weight: 600;}}
.sg-picks.race .sg-top.big {{grid-template-columns: 21rem minmax(0, 1fr); padding: 1.4rem;}} .race .sg-top.big > :is(.sg-own, .sg-holds) {{display: none !important;}} .race .sg-top.big > .sg-tools {{order: -1;}} .sg-picks.race .sg-top.big .sg-chart img {{height: 100%;}}
:is(.st-key-block_intro, .st-key-block_pair) [data-testid="stElementContainer"]:has(h1) {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);}} /* the open tab says the same word */
@media (max-width: 1000px) {{.race {{grid-template-columns: minmax(0, 1fr); gap: 1.2rem;}}}}
@media (max-width: 640px) {{
  .sg-picks.race {{display: flex; flex-direction: column; gap: .7rem; margin-top: .7rem;}} {", ".join(f'.sg-picks.race:has(input[value="{at}"]:checked) > [data-pick="{at}"]:not(.big)' for at in range(len(PRESETS)))} {{display: contents !important;}} .race > .sg-top:not(.big) > div {{display: block !important; order: 2 !important;}} .race > .sg-top:not(.big) > .sg-tools {{order: 3 !important;}} .sg-holds p > span {{display: none;}} .race > .sg-top:not(.big) > .sg-holds.first {{order: -1 !important; border: 0; padding: 0;}} .sg-rank {{order: 0;}} .race > .sg-top:not(.big) > .sg-own {{display: flex !important;}} .sg-own span {{display: block;}} .sg-holds ul {{gap: 0 1.2rem; grid-template-columns: fit-content(62%) minmax(0, 1fr);}}
  .sg-picks .sg-rank :is(label, .market), .sg-rank-head {{grid-template-columns: minmax(0, 1fr) 4.6rem 4.4rem; padding: 0 .4rem;}} .sg-picks .sg-rank label {{min-height: 44px !important;}} .sg-holds li b {{display: none;}} .race .sg-read {{min-height: calc(var(--rows, 2) * 1.35rem);}} .race .sg-top:not(.big) .sg-tools button {{width: 44px; height: 44px;}} .race .sg-top:not(.big) .sg-add {{width: 100%; min-height: 44px; margin: .4rem 0 0;}} .sg-picks.race .sg-own .sg-open {{min-height: 44px;}}
  .sg-picks.race .sg-top.big {{grid-template-columns: minmax(0, 1fr); padding: 1rem;}} .race .sg-top.big > .sg-tools {{order: 1;}}
}}
</style>""")


# ---------------------------------------------------------------- what the parts are made of

def odds():
    """(how often each group fell, the group of each S&P 500 stock by its last year), or None before it has been counted."""
    counted = data.load("fall_odds")
    if counted.empty:
        return None
    table = data.scan_table()
    inside = table[table["indexes"].fillna("").str.contains("S&P 500", regex=False)] if "indexes" in table else table.iloc[:0]
    return fall_odds.rates(counted), _groups(data.modified("prices"), tuple(inside.index))


@st.cache_data(show_spinner=False, max_entries=2)
def _groups(modified, tickers):
    prices = data.load("prices")
    return fall_odds.group(fall_odds.swings(prices[[ticker for ticker in tickers if ticker in prices]]))


def in_100(rate):
    return f"{rate * 100:.0f} in 100"


def _stock(ticker, company, text=None):
    return f'<a href="stock?stock={quote(ticker)}" target="_self">{write(text or ticker)}</a>' if ticker in company.index else write(text or ticker)


def _companies():
    return data.load("stocks").set_index("ticker")


# ---------------------------------------------------------------- what both kinds of page show

def _trades(picks):
    swapped = baskets.replaced(picks)
    return None if swapped is None else round(2 * swapped)


def _passed(row):
    return sum(bool(row[check]) for check in strategy_test.CHECKS)


def _markets():
    """The two markets with their returns, as rows of a table of returns."""
    known = backtest_view.load_markets()
    return known.loc[list(MARKETS)]


def _day(day, year=False):
    return f"{day:%B} {day.day}" + (f", {day.year}" if year else "")


def _until():
    return _day(pd.Timestamp(backtest_view.load_markets()["until"].iloc[0]), year=True)


def _listed(texts):
    return f"{', '.join(texts[:-1])} and {texts[-1]}" if len(texts) > 1 else "".join(texts)


def _luck(row, market):
    """Whether it was ahead by so little that chance alone could have done it."""
    return row["cagr"] > market["cagr"] and abs(row["tStatVsSPY"]) < backtest_view.LUCK_LIMIT


def _some(values, step=5):
    """[(place, value)] of every fifth day and the last: enough for a line, in a smaller file."""
    return [(at, value) for at, value in enumerate(values) if at % step == 0 or at == len(values) - 1]


def _title(name):
    return "Dow Jones" if name == DOW else MARKETS.get(name) or shown_name(name)


def _growth(values, beside=MARKETS):
    """The values behind a chart for visitor_tools/growth.js, hidden in the page: whole dollars, each as the step from the one before. Every day
    of the last year and every fifth before, with the days on which a line fell the deepest."""
    last, step = len(values) - 1, 5
    starts = {years: max(values.index.searchsorted(values.index[-1] - pd.DateOffset(years=years), side="right") - 1, 0) for years in YEARS}  # as strategy_test.last_years counts them
    falls = {(name, years): baskets.deepest_fall(values[name].iloc[start:]) for name in values for years, start in starts.items()}
    place = {day: at for at, day in enumerate(values.index)}
    kept = sorted({*range(last, starts[1], -1), *range(last, 0, -step), *starts.values(), 0, *(place[day] for fall in falls.values() for day in (fall.top, fall.bottom))})
    where = {at: number for number, at in enumerate(kept)}
    steps = lambda some: [int(one) for one in [some[0], *(b - a for a, b in zip(some, some[1:]))]]
    told = lambda name, years, fall: [round(values[name].iloc[-1] / values[name].iloc[starts[years]] * AMOUNT), round(-fall.share * 100), where[place[fall.top]], where[place[fall.bottom]], _fell_when(fall), _back(fall)]
    found = {
        "at": steps(kept), "day": steps([(values.index[at] - pd.Timestamp(0)).days for at in kept]), "from": {years: where[start] for years, start in starts.items()},
        "lines": {name: steps([round(value * AMOUNT) for value in (values[name] / values[name].iloc[0]).iloc[kept]]) for name in values},
        "falls": {name: {years: told(name, years, falls[name, years]) for years in YEARS} for name in values},
        "titles": {name: _title(name) for name in values}, "styles": STYLES, "slots": SLOTS, "usual": list(beside),
    }
    return f'<div hidden data-growth="{html.escape(json.dumps(found, separators=(",", ":")))}"></div>'


def _reader(lines, low, high, **more):
    """What growth.js has to know about a picture: its lines as (name, color, width, dashes), and its scale."""
    more = "".join(f' data-{key}="{value}"' for key, value in more.items())
    return f'data-lines="{html.escape(json.dumps(lines))}" data-low="{low:.2f}" data-high="{high:.2f}"{more} tabindex="0" role="group" aria-label="Chart. The left and right arrow keys show one day after another"'


READ = "Move across the chart to see any day"


CANDLE_DAYS = 21  # trading days in a candle of the longest time, as in growth.js
FULL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/></svg>'  # the same sign as on the Charts page


def _scale(low, high):
    """With room below and above for the words at the lowest and the highest day, as in growth.js."""
    return low - (high - low) * .1, high + (high - low) * .06


def _short(amount):
    return f"${amount / 1000:.1f}k"


def _when(name, values):
    """Where its lead over the S&P 500 over the longest time came from, or its lag: how many full years it was ahead in, and what is left of it without its largest year."""
    moved = backtest_view.years_ahead(values, name)
    moved = moved[moved.index > values.index[0].year]  # full years, as under How Often Did It Win?
    if len(moved) < 3:
        return ""
    own, market = moved[name], moved[backtest.BENCHMARK]
    total = values[[name, backtest.BENCHMARK]].iloc[-1] / values[[name, backtest.BENCHMARK]].iloc[0]
    lead = total[name] > total[backtest.BENCHMARK]
    ratio = (1 + own) / (1 + market)
    most = ratio.idxmax() if lead else ratio.idxmin()
    left = total[name] / total[backtest.BENCHMARK] / ratio[most]
    after = f"Without that year, it would {'still be' if (left > 1) == lead else 'be'} {'ahead' if left > 1 else 'behind'}."
    return f"Ahead of the S&P 500 in {(own > market).sum()} of {len(moved)} years. Its {'best' if lead else 'worst'} year against it was {most}{' so far' if most == values.index[-1].year and values.index[-1].dayofyear < 355 else ''}: {percent(own[most], sign=True)}, against {percent(market[most], sign=True)}. {after}"


def _chart(name, values, step=5, beside=MARKETS, whole=f"{YEARS[-1]}Y", later=False):
    """$10,000 in it as candles, with the S&P 500 and the Nasdaq-100, or what stands beside it, as lines on the same scale. It looks like the
    charts of prices (chart_tool): its last value on the scale, its highest and lowest day, the times below it and a button for the full screen.
    growth.js can add other lines.
    whole is the name of the longest time. With later, growth.js draws the picture once it is seen, for a page with many."""
    second = list(beside)[1]
    daily = values[[name, *beside]] * AMOUNT  # every day, so that the candles reach the worst fall
    wide, tall, last, (low, high) = 640, 250, len(daily) - 1, _scale(daily.min().min(), daily.max().max())
    apart = next(size for size in (5_000, 10_000, 20_000, 50_000, 100_000, 200_000, 500_000) if high / size < 5)
    marks = [AMOUNT, *(mark for mark in range(apart, int(high) + 1, apart) if mark - AMOUNT > (high - low) / 12)]  # from where it started
    y = lambda value, box=tall: small_candles.place(value, low, high, box, 0)
    line = lambda one, color, width: (f'<polyline points="{" ".join(f"{at / last * wide:.1f},{y(value):.1f}" for at, value in _some(daily[one], step))}" fill="none" stroke="{color}" '
                                      f'stroke-width="{width}" vector-effect="non-scaling-stroke"/>')
    ends = daily[name].iloc[-1], daily[name].iloc[max(last - CANDLE_DAYS, 0)]
    tone = chart_tool.UP[False] if ends[0] >= ends[1] else chart_tool.DOWN[False]
    drawn = small_candles.stretched(
        daily[name].tolist(), chart_tool.UP[False], chart_tool.DOWN[False], wide, tall, 0, -(-last // CANDLE_DAYS), low=low, high=high,
        below="".join(f'<path d="M0 {y(mark):.1f}H{wide}" stroke="{look.LIGHT["line"]}" vector-effect="non-scaling-stroke"/>' for mark in marks),
        above=f'<path d="M0 {y(daily[name].iloc[-1]):.1f}H{wide}" stroke="{tone}" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>' + line(second, NASDAQ_LINE, 1.2) + line(backtest.BENCHMARK, look.LIGHT["ink"], 1.6))
    starts = [(at, day.year) for at, day in enumerate(daily.index) if at and day.year != daily.index[at - 1].year and at < last * .97]
    first = starts.pop(0)[1] if starts and starts[0][0] < last * .05 else daily.index[0].year  # a chart from late December starts with the next year
    starts = starts[1::2] if len(starts) > 5 else starts
    amounts = "".join(f'<span style="top: {y(mark, 100):.1f}%">${mark // 1000}k</span>' for mark in marks if abs(y(mark, 100) - y(ends[0], 100)) > 8)
    amounts += f'<b style="top: {y(ends[0], 100):.1f}%; background: {tone}">{_short(ends[0])}</b>' + "".join(
        f'<em class="{side}{" left" if at > last / 2 else ""}" style="left: {at / last:.1%}; top: {y(value, 100):.1f}%">{_short(value)}</em>' for side, at, value in (("top", int(daily[name].argmax()), daily[name].max()), ("low", int(daily[name].argmin()), daily[name].min())))
    below = f'<span class="start">{first}</span>' + "".join(f'<span style="left: {at / last:.1%}">{year}</span>' for at, year in starts)
    title = f"$10,000 in {shown_name(name)} and in both indexes since {values.index[0]:%B %Y}"
    years = "".join(f'<button type="button" data-span="{one}" aria-pressed="{str(one == YEARS[-1]).lower()}" aria-label="{one} year{"" if one == 1 else "s"}">{whole if one == YEARS[-1] else f"{one}Y"}</button>' for one in YEARS)
    lines = [[name, chart_tool.UP[False], 0], *([one, *STYLES[one]] for one in beside)]
    told = _when(name, values) if backtest.BENCHMARK in beside else ""
    return (f'{f"""<p class="sg-told">{write(told)}</p>""" if told else ""}<p class="sg-key"><span><i class="candle"></i>{write(shown_name(name))}</span><span><i class="line"></i>S&amp;P 500</span><span><i class="line nasdaq"></i>{write(beside[second])}</span></p><p class="sg-read" data-read aria-live="polite">{READ}</p>'
            f'<div class="sg-chart" {_reader(lines, low, high, grid=look.LIGHT["line"], falling=chart_tool.DOWN[False], **({"live": ""} if later else {}))}>{look.svg_image(BLANK if later else drawn, title)}{"" if later else f"""<div class="up">{amounts}</div><div class="along">{below}</div>"""}</div>'
            f'<div class="sg-foot" role="group" aria-label="Years in the chart">{years}<button type="button" data-fall aria-pressed="false">Worst Fall</button><button type="button" class="sg-full" data-full aria-label="Full Screen">{FULL}<span>Full Screen</span></button></div>')


MUCH_DEEPER = .10  # points further down than the S&P 500: only those falls are red


def _much_deeper(fell, market):
    return round(market, 2) - round(fell, 2) >= MUCH_DEEPER - 1e-9  # as they are shown


def _grown(name, values, others=(), beside=MARKETS):
    """The figures of _money as one small table. Its marks also say which line of the chart is which. others are those that can be added to it and the chart."""
    much = " class=bk-dn" if _much_deeper(*(baskets.deepest_fall(values[one]).share for one in (name, backtest.BENCHMARK))) else ""
    off = lambda one: "" if not others else "<td></td>" if one == name else f'<td><button type="button" data-off="{one}" aria-label="Remove {write(_title(one))}">×</button></td>'
    rows = "".join(
        f'<tr{" class=own" if one == name else ""}><th scope="row"><i class="{mark}"></i>{write(_title(one))}</th><td data-end="{one}">${values[one].iloc[-1] / values[one].iloc[0] * AMOUNT:,.0f}</td><td{much if one == name else ""} data-fell="{one}" data-sign="−"{" data-red" if one == name else ""}>{percent(baskets.deepest_fall(values[one]).share)}</td>{off(one)}</tr>'
        for one, mark in ((name, "candle"), *zip(beside, ("line", "line nasdaq"))))
    options = lambda some: "".join(f'<option value="{one}"{" disabled" if one in MARKETS else ""}>{write(_title(one))}</option>' for one in some)
    add = f'<select class="sg-add" aria-label="Add to the chart"><option value="">+ Compare With Another</option><optgroup label="{"Themes" if name in THEMES else "Strategies"}">{options(others)}</optgroup><optgroup label="Indexes">{options((*MARKETS, DOW))}</optgroup></select>' if others else ""
    return f'<table class="sg-grown"><thead><tr><th>${AMOUNT:,} in <span data-since="short">{values.index[0]:%b %Y}</span></th><th>Became</th><th>Worst Fall</th>{"<th></th>" if others else ""}</tr></thead><tbody>{rows}</tbody></table>{add}'


def _back(fell):
    return f"Back at its old high in {fell.back:%B %Y}." if fell.back is not None else "Not back at its old high yet."


def _fell_when(fell):
    return f"{fell.top:{'%B' if fell.top.year == fell.bottom.year else '%B %Y'}} to {fell.bottom:%B %Y}"


def _dated_fall(name, values):
    """When it fell the most, for a phone, where the small table has no room for it."""
    return f'<span class="sg-short"> Its worst fall: <span data-when="{name}">{_fell_when(baskets.deepest_fall(values[name]))}</span>.</span>'


def _money(name, values):
    """What $10,000 became, and the worst fall on the way."""
    fell, market = baskets.deepest_fall(values[name]), baskets.deepest_fall(values[backtest.BENCHMARK])
    end = lambda column: f"${values[column].iloc[-1] / values[column].iloc[0] * AMOUNT:,.0f}"
    second = list(MARKETS)[1]
    return (f'<div class="sg-money"><div><small>${AMOUNT:,} became</small><b data-end="{name}">{end(name)}</b><strong>S&amp;P 500: <i data-end="{backtest.BENCHMARK}">{end(backtest.BENCHMARK)}</i></strong><strong>{MARKETS[second]}: <i data-end="{second}">{end(second)}</i></strong><span>Since <i data-since="long">{values.index[0]:%B %Y}</i></span></div>'
            f'<div><small>At its worst it lost</small><b{" class=bk-dn" if _much_deeper(fell.share, market.share) else ""} data-fell="{name}" data-red>{percent(-fell.share)}</b><strong>S&amp;P 500: <i data-fell="{backtest.BENCHMARK}">{percent(-market.share)}</i></strong><strong>{MARKETS[second]}: <i data-fell="{second}">{percent(-baskets.deepest_fall(values[second]).share)}</i></strong><span><i data-when="{name}">{_fell_when(fell)}</i><span class="sg-back-at" data-back="{name}">{_back(fell)}</span></span></div></div>{_grown(name, values)}')


def _returns(name, record):
    """The returns of the list page once more for one strategy, between the two markets, so that nobody has to go back for them."""
    markets = _markets()
    row = lambda title, cells, kind="": f'<tr{kind}><th scope="row">{write(title)}</th>{cells}</tr>'
    return (f'<table class="sg-returns"><thead><tr><th>Return a Year</th>{"".join(f"<th>{years} Year{str() if years == 1 else 's'}</th>" for years in YEARS)}</tr></thead><tbody>'
            f'{row("Theme" if name in THEMES else "Strategy", _cells(record["metrics"].loc[name], markets), " class=own")}{"".join(row(MARKETS[one], _cells(market)) for one, market in markets.iterrows())}</tbody></table>')


def _ahead(row):
    """How far it was ahead of or behind each market over the longest time, from the figures as they are shown."""
    longest = f"last{YEARS[-1]}"
    lead = [round(round(row[longest] * 100, 1) - round(market * 100, 1), 1) for market in _markets()[longest].astype(float)]
    words = lambda points, market: f"{f'{abs(points):.1f} points' if points else 'level'} {('ahead of' if points > 0 else 'behind') if points else 'with'} the {market}"
    return f"Its yearly return over {YEARS[-1]} years was {' and '.join(words(points, market) for points, market in zip(lead, MARKETS.values()))}."


def _trade_days():
    return strategy_update.next_trades(pd.Timestamp.now(tz=strategy_update.NEW_YORK))


def _brief_days(trade):
    """The days as short rows, for a phone. trade says what happens on the first of them."""
    first, second, third, fourth = _trade_days()
    rows = ((_day(first.day), trade), (f"Until {_day(second.day)}", "Nothing changes, even when a stock falls hard"), (_day(second.day), f"The same again, also on {_day(third.day)} and {_day(fourth.day)}"))
    return f'<div class="sg-soon">{"".join(f"<span>{day}</span><div>{text}</div>" for day, text in rows)}</div>'


def _next_trades():
    first, second = _trade_days()[:2]
    return f"Next trades: {_day(first.day)}, then {_day(second.day)}"


CANDLES = "Each candle is about <span data-candle>a month</span>, green if it rose and red if it fell.<span class=\"sg-long\"> Its thin line reaches the highest and the lowest day.</span>"
NOT_ADVICE = "This is what {}, the same for everyone. It is not advice for you."


# ---------------------------------------------------------------- all strategies

def _cells(row, markets=None):
    """The returns of one row. With markets, each says by its color how many of them it was ahead of."""
    cells = ""
    for years in YEARS:
        own = row[f"last{years}"]
        if own != own:
            cells += f'<td class="bk-year c-{years}" data-of="{_span(years)}"><i>–</i></td>'
            continue
        ahead = None if markets is None else int((round(own, 3) > markets[f"last{years}"].astype(float).round(3)).sum())  # as shown, so that a tie isn't a lead
        cells += f'<td class="bk-year c-{years}" data-of="{_span(years)}"><i{"" if ahead is None else " class=" + ("bk-none", "bk-one", "bk-both")[ahead]}>{percent(own, 1)}</i></td>'
    return cells


def _span(years):
    return f"{years} Year{'' if years == 1 else 's'}"


def _this_year(values):
    """(the year of the newest day, what each column returned in it so far)"""
    year = values.index[-1].year
    return year, values.iloc[-1] / values[values.index.year < year].iloc[-1] - 1


def _colored(own, markets):
    """A return that says by its color how many of the markets it was ahead of, or without a color for a market."""
    ahead = None if markets is None else sum(round(own, 3) > round(market, 3) for market in markets)
    return f'<i{"" if ahead is None else " class=" + ("bk-none", "bk-one", "bk-both")[ahead]}>{percent(own, 1)}</i>'


def _logos(tickers):
    """The largest companies as pictures. Only bullarrow.com has them (logos.py)."""
    return f'<span class="sg-logos" role="img" aria-label="Among them {write(", ".join(tickers))}">{"".join(f"""<span data-logo="{write(one)}"></span>""" for one in tickers)}</span>'


def _more(name):
    """On a phone a row is one line, and a press anywhere on it shows the rest (visitor_tools/baskets.js)."""
    return f'<button type="button" class="sg-more" aria-expanded="false" aria-label="More about {write(name)}"></button>'


def _market_rows(markets, last, now={}):
    return "".join(
        f'<tr class="market"><td><b>{write(MARKETS[name])}</b><small>The {name} fund</small>{_more(MARKETS[name])}</td>{now.get(name, "")}{_cells(row)}<td class="bk-wide c-fell" data-of="Worst Fall">{percent(row["lastDrawdown"])}</td><td class="bk-wide c-trades">–</td><td class="bk-wide c-last">{last.get(name, "–")}</td></tr>'
        for name, row in markets.iterrows())


def _deep(row, markets):
    return " bk-dn" if _much_deeper(row["lastDrawdown"], float(markets["lastDrawdown"].iloc[0])) else ""


def _legend():
    return f'<p class="bk-legend"><span><i class="bk-both"></i>Beat both indexes</span><span><i class="bk-one"></i>Beat one</span><span><b class="bk-dn">Red</b>Fell {MUCH_DEEPER * 100:.0f}+ points more than the S&amp;P 500</span></p>'


def _row(name, record, markets, words, address, last, now="", order="", under=""):
    """A strategy or a theme. visitor_tools/baskets.js puts the rows in another order by what their data says. last is the last cell,
    now the first after the name, order more to sort by, and under stands below the name."""
    row = record["metrics"].loc[name]
    trades, passed = _trades(record["holdings"][name]), None if address == THEME else _passed(row)
    return (
        f'<tr data-return="{row[f"last{YEARS[-1]}"]:.5f}" data-fell="{row["lastDrawdown"]:.5f}" data-trades="{trades}" data-checks="{passed or 0}"{order}>'
        f'<td><a class="bk-name" href="strategies?{address}={quote(name)}" target="_self">{picture(name)}<span><b>{write(shown_name(name))}</b><small>{write(words)}</small></span></a>{under}{_more(shown_name(name))}</td>'
        f'{now}{_cells(row, markets)}<td class="bk-wide c-fell{_deep(row, markets)}" data-of="Worst Fall">{percent(row["lastDrawdown"])}</td><td class="bk-wide c-trades" data-of="Trades a Year">{trades}</td>{last}<td class="sg-go"><a href="strategies?{address}={quote(name)}" target="_self">Open This {"Theme" if address == THEME else "Strategy"}</a></td></tr>'
    )


def _table(title, sorts, last, rows, markets, ends={}, now=None):
    """The rows below the two markets, with the buttons that sort them and what the colors say. last is the title of the last column, ends what it says for a market.
    now is (the title of a first column, its cells of the markets)."""
    buttons = "".join(f'<button type="button" data-sort="{key}" aria-pressed="{"true" if key == "return" else "false"}">{SORTS.get(key) or now[0]}</button>' for key in sorts)
    heads = (f'<th class="bk-year c-now">{now[0]}</th>' if now else "") + "".join(f'<th class="bk-year c-{years}">{_span(years)}</th>' for years in YEARS) + "".join(f'<th class="bk-wide {kind}">{word}</th>' for kind, word in (("c-fell", "Worst Fall"), ("c-trades", "Trades a Year"), ("c-last", last)))
    return (f'<section data-sorted><div class="sg-sort"><div class="sg-pills" role="group" aria-label="Sort by"><small>Sort by</small>{buttons}</div>{_legend()}</div><table class="sg-table{" has-now" if now else ""}" data-by="return"><thead><tr><th>{title}</th>{heads}</tr></thead>'
            f'<tbody>{_market_rows(markets, ends, now[1] if now else {})}{rows}</tbody></table></section>')


def finding(metrics, markets):
    """(how many strategies were ahead of the S&P 500 in every one of the periods, and whether luck could explain it), as two sentences."""
    columns = [f"last{years}" for years in YEARS]
    ahead = metrics.index[(metrics[columns].round(3) > markets.iloc[0][columns].astype(float).round(3)).all(axis=1)]
    text = f"In our tests, {len(ahead) or 'none'} of {len(metrics)} strategies beat the S&P 500 over {', '.join(map(str, YEARS[:-1]))} and {YEARS[-1]} years."
    sure = metrics.index[metrics["tStatVsSPY"] >= backtest_view.LUCK_LIMIT]
    return text, "No lead was large enough to rule out luck." if not len(sure) else f"Only the lead of {_listed([shown_name(name) for name in sure])} was too large for luck alone."


def example_of(metrics):
    """The strategy that the top of the page shows: the highest return among those that passed the most checks."""
    checks = metrics[list(strategy_test.CHECKS)].sum(axis=1)
    return metrics.loc[checks == checks.max(), "cagr"].idxmax()


def _fold(title, opened=True):
    """A title that closes and opens what stands below it on a phone, without any script. On a computer that is always open."""
    return f'<h2 class="block-title sg-fold"><label>{title}<input {"checked " if opened else ""}type="checkbox"></label></h2>'


def _moved(record, metrics):
    """How each has done since the strategies last traded, or nothing in the first days after that."""
    updates = {name: strategy_update_view.newest(record, name) for name in metrics.index}
    known = {name: update for name, update in updates.items() if update and update.change == update.change}
    if len(known) < len(updates):
        return ""
    first = next(iter(known.values()))
    rows = sorted([(shown_name(name), update.change, False) for name, update in known.items()] + [("S&P 500", first.market, True)], key=lambda row: -row[1])
    low, high = min(0, rows[-1][1]), max(0, rows[0][1])
    span = high - low or 1
    zero, lines = -low / span, ""
    for name, change, market in rows:
        size = abs(change) / span
        color = look.LIGHT["muted"] if market else chart_tool.UP[False] if change >= 0 else chart_tool.DOWN[False]
        lines += (f'<li{" class=market" if market else ""}><span>{write(name)}</span><div><i style="left: {zero if change >= 0 else zero - size:.1%}; width: {size:.1%}; background: {color}"></i><u style="left: {zero:.1%}"></u></div>'
                  f"<b>{percent(change, 1, sign=True)}</b></li>")
    ahead = sum(update.change > first.market for update in known.values())
    worst = min(known, key=lambda name: known[name].change)
    weakest = f" The weakest, {shown_name(worst)}, lost {percent(-known[worst].change)}." if known[worst].change < 0 else ""
    traded, gained = strategy_update.next_day(first.day), sum(update.change > 0 for update in known.values())
    market = f"{'gained' if first.market >= 0 else 'lost'} {percent(abs(first.market), 1)}"
    return (f'<div>{_fold("This Quarter So Far")}<p class="block-note">{gained or "None"} of {len(known)} gained since {_day(traded)}. {ahead or "None"} did better than the S&amp;P 500, which {market}.{write(weakest)}</p>'
            f'<ul class="sg-moved">{lines}</ul><p class="bk-note small">Price changes with dividends, {_day(traded)} to {_day(first.until, year=True)}, before trading costs. A few months say little about a strategy.</p></div>')


def _strip(boxes):
    return f'<div class="sg-flow">{"".join(f"<div><small>{when}</small><b>{title}</b><span>{text}</span></div>" for when, title, text in boxes)}</div>'


def _when_all(count):
    first, second, third, fourth = _trade_days()
    rows = (
        (_day(first.day), "Sell and Buy", f"Each sells what left its list, buys what joined, and makes all {MANY} equal again."),
        (f"Until {_day(second.day)}", "Hold", "Nothing changes, even when a stock falls hard."),
        (_day(second.day), "Sell and Buy Again", f"The same with a new list. Then again on {_day(third.day)} and {_day(fourth.day)}."),
    )
    return (f'<div class="sg-dates">{_fold("When They Buy and Sell")}<p class="block-note">All {count} trade on the same four days a year, at the closing price.</p>'
            f'<div class="sg-soon">{"".join(f"<span>{day}</span><div><b>{title}</b>{text}</div>" for day, title, text in rows)}</div>'
            f'<p class="bk-note small">The lists are made on the last trading day before. A new start buys all {MANY}. {NOT_ADVICE.format("each strategy does")}</p></div>')


def _picker(record, metrics, markets, words_of=STRATEGY_WORDS, address="pick"):
    """The ten years of any strategy or theme, chosen with one press. Every chart is on the page, and the styles show the chosen one."""
    themes = address == THEME
    start, buttons, panels = metrics.index[0] if themes else example_of(metrics), "", ""
    longest, decade = f"last{YEARS[-1]}", record["decade"]
    for number, name in enumerate(metrics.index):
        row = metrics.loc[name]
        fell = baskets.deepest_fall(decade[name])
        won = baskets.started(decade, name, WON).ahead
        passed, trades = "" if themes else f"{_passed(row)} of {len(ASKED)} checks passed, ", _trades(record["holdings"][name])
        buttons += f'<label><input type="radio" name="sg-pick" value="{number}"{" checked" if name == start else ""}>{write(shown_name(name))}</label>'
        lead = round(round(row[longest] * 100, 1) - round(float(markets[longest].iloc[0]) * 100, 1), 1)
        words = f"{abs(lead):.1f} points a year {'ahead of' if lead > 0 else 'behind'} the S&P 500" if lead else "Level with the S&P 500"
        full = "".join(f'<a class="sg-open" data-with="{other}" href="{pair_address(name, other)}" target="_self" hidden>Full Comparison With {write(shown_name(other))}</a>' for other in metrics.index if other != name and not themes)
        panels += (f'<div class="sg-top" data-pick="{number}"><div><p class="sg-example"><b>{write(shown_name(name))}</b><span>{write(words_of[name])}</span></p>{_grown(name, decade, [one for one in metrics.index if one != name])}'
                   f'<p class="sg-facts"><b>{write(words)}, over {YEARS[-1]} years</b><span>{passed}{trades} trades a year</span><span class="sg-often">Ahead in {percent(won[1])} of all 1-year and {percent(won[3])} of all 3-year periods, which overlap</span><span class="sg-long"><i>Worst fall: <i data-when="{name}">{_fell_when(fell)}</i>. <i data-back="{name}">{_back(fell)}</i></i></span></p>'
                   f'<a class="sg-open" href="strategies?{address}={quote(name)}" target="_self">Open This {"Theme" if themes else "Strategy"}</a>{full}</div><div>{_chart(name, decade, 10)}</div></div>')
    return f'<div class="sg-picks"><div class="sg-pills" role="radiogroup" aria-label="{"Theme" if themes else "Strategy"}">{buttons}</div>{panels}{_growth(decade[[*metrics.index, *MARKETS, DOW]])}</div>'


def _holding(name, picks, stocks, update, first=False):
    """The first few of its stocks, the same few that its own page shows to everybody, and how all of them did since it bought them. first is
    whether a phone shows them above the list of all strategies."""
    day, trade = max(picks), _trade_days()[0]
    tickers = picks[day]
    waiting = day >= trade.picked  # a new list that the strategy hasn't bought yet
    rows = ""
    for ticker, link in zip(tickers[:NAMED], _names_of(tickers, stocks)):
        change = update.held.get(ticker, float("nan")) if update else float("nan")
        rows += f'<li>{link}{"" if change != change else f"""<b class="{'bk-up' if change >= 0 else 'bk-dn'}">{percent(change, 1, sign=True)}</b>"""}</li>'
    held = _day(strategy_update.next_day(update.day)) if update and update.change == update.change else ""
    since = f'All {len(tickers)}<span class="sg-short"> since {held}</span>: <b>{percent(update.change, 1, sign=True)}</b>. S&amp;P 500: {percent(update.market, 1, sign=True)}.' if held else ""
    more = f"{len(tickers) - NAMED} more {members.html_for('on its page', 'with a free account')}"
    return (f'<div class="sg-holds{" first" if first else ""}"><p><b>Its Test Portfolio {"From" if waiting else "Until"} {_day(trade.day)}</b>{f"<span>Since {held}</span>" if held else ""}</p><ul>{rows}</ul>'
            f'<div class="sg-since-all"><span>{since}</span><span>{more}</span></div></div>')


def _race(record, metrics, stocks):
    """The top of the page: all of them and the markets by what $10,000 became, and beside them the chart and the stocks of the one that is chosen, which
    is the first until somebody presses another. growth.js puts them in a new order when other years are chosen."""
    decade = record["decade"]
    order = sorted([*metrics.index, *MARKETS], key=lambda one: -decade[one].iloc[-1] / decade[one].iloc[0])
    start = next(one for one in order if one not in MARKETS)
    market = baskets.deepest_fall(decade[backtest.BENCHMARK]).share
    grew = {one: decade[one].iloc[-1] / decade[one].iloc[0] for one in order}
    rows = panels = ""
    for one in order:
        fell = baskets.deepest_fall(decade[one]).share
        long = f' style="--long: {grew[one] / grew[order[0]]:.1%}"'  # the line under each is as long as its money, growth.js has it for other years
        cells = f'<b data-end="{one}">${decade[one].iloc[-1] / decade[one].iloc[0] * AMOUNT:,.0f}</b><span data-fell="{one}" data-sign="−"{"" if one in MARKETS else " data-red"}{" class=bk-dn" if one not in MARKETS and _much_deeper(fell, market) else ""}>{percent(fell)}</span>'
        if one in MARKETS:
            rows += f'<div class="market" data-rank="{one}"{long}><span><i class="line{" nasdaq" if one == "QQQ" else ""}"></i>{write(_title(one))}</span>{cells}</div>'
        else:
            rows += f'<label data-rank="{one}" data-beat="{"yes" if grew[one] > grew[backtest.BENCHMARK] else "no"}"{long}><span><input type="radio" name="sg-pick" value="{list(metrics.index).index(one)}"{" checked" if one == start else ""}>{write(shown_name(one))}</span>{cells}</label>'
    for number, name in enumerate(metrics.index):
        full = "".join(f'<a class="sg-open" data-with="{other}" href="{pair_address(name, other)}" target="_self" hidden>Full Comparison With {write(shown_name(other))}</a>' for other in metrics.index if other != name)
        panels += (f'<div class="sg-top" data-pick="{number}"><div class="sg-own"><p><b>{write(shown_name(name))}</b><span>{write(STRATEGY_WORDS[name])}</span></p><a class="sg-open" href="strategies?pick={quote(name)}" target="_self">Open This Strategy</a></div>'
                   f'{_holding(name, record["holdings"][name], stocks, strategy_update_view.newest(record, name), name == start)}<div class="sg-tools">{_grown(name, decade, [one for one in metrics.index if one != name])}{full}</div><div>{_chart(name, decade, 10)}</div></div>')
    head = f'<p class="sg-rank-head"><span>${AMOUNT:,} in <span data-since="short">{decade.index[0]:%b %Y}</span></span><span>Became</span><span>Worst Fall</span></p>'
    return f'<div class="sg-picks race"><div class="sg-rank" role="radiogroup" aria-label="Strategy">{head}{rows}<p class="bk-note small">Lines: what $10,000 became. Green beat the S&amp;P 500, red did not. Each holds {MANY} US stocks and trades four times a year. Through {_until()}, with dividends and trading costs, before taxes. Some companies that failed or were bought are missing, which can flatter older results.</p></div>{panels}{_growth(decade[[*metrics.index, *MARKETS, DOW]])}</div>'


def _best(decade, names):
    """The one that made the most of $10,000, next to both markets, as two sentences."""
    became = lambda one: f"${decade[one].iloc[-1] / decade[one].iloc[0] * AMOUNT:,.0f}"
    first = max(names, key=lambda one: decade[one].iloc[-1] / decade[one].iloc[0])
    near = ", almost as much" if became("QQQ") != became(first) and .95 < decade["QQQ"].iloc[-1] / decade["QQQ"].iloc[0] / (decade[first].iloc[-1] / decade[first].iloc[0]) < 1 else ""
    return (f"In our tests, {shown_name(first)} did best: ${AMOUNT:,} became {became(first)} in {YEARS[-1]} years.",
            f"{MARKETS[backtest.BENCHMARK]}: {became(backtest.BENCHMARK)}. {MARKETS['QQQ']}: {became('QQQ')}{near}.")


def script():
    """The Strategies page of the finished site as one tool, visitor_tools/strategies.js. What is drawn in Python stays on the Streamlit site."""
    return (TOOLS / "strategies.js").read_text().replace('"/* strategies.css */"', json.dumps((TOOLS / "strategies.css").read_text()))


def _company(ticker):
    stocks = _companies()
    return option_tool.plain(portfolio_health.short_name(stocks["company"][ticker])) if ticker in stocks.index else ticker


def figures(record):
    """Every figure of the finished page that is open to everybody."""
    about = lambda name: data.words(PRESETS[name]["about"]) if name in PRESETS else ABOUT_TESTED[name]
    return strategy_tool.page_file(record, _markets(), PRESETS, STRATEGY_WORDS, STRATEGY_BUYS, shown_name, about, backtest_view.check_numbers, _trades, _company, BLENDS, NAMED, live_test.load())


def _table_of_all(record, metrics, markets):
    rows = "".join(_row(one, record, markets, STRATEGY_WORDS[one], "pick", f'<td class="bk-wide c-last" data-of="Checks Passed">{_dots(_passed(metrics.loc[one]))}{_passed(metrics.loc[one])} of {len(ASKED)}</td>') for one in metrics.index)
    return _table("Strategy", SORTS, "Checks Passed", rows, markets)


def draw_finished(record):
    """The finished page: what starts the tool, and the returns in one table for search engines, browsers without scripts and the day the tool doesn't load."""
    metrics, markets, live = record["metrics"].loc[list(PRESETS)].sort_values(f"last{YEARS[-1]}", ascending=False), _markets(), live_test.has_page()
    one = metrics[f"last{YEARS[-1]}"].idxmax()  # Compare opens with the one that earned most and the one that fell least
    other = metrics["lastDrawdown"].abs().drop(one).idxmin()
    place = lambda address: PLACE(f"/{address}")
    _part(key="strategies", data={
        "next": NEXT(), "file": SAVE(figures(record)), "locked": members.has_outsiders(), "pictures": {name: PICTURES[name] for name in PRESETS}, "trades": [[f"{trade.picked:%Y-%m-%d}", f"{trade.day:%Y-%m-%d}"] for trade in _trade_days()],
        "pages": {name: place(f"strategies?pick={quote(name)}") for name in PRESETS}, "live": {name: place(live_test_view.address(name)) for name in PRESETS} if live else {},
        "compare": place(pair_address(one, other)), "themes": place(f"strategies?{LIST}={THEMES_LIST}"), "professionals": PLACE("/backtest") + "#professionals", "starts": f"{live_test.STARTS:%Y-%m-%d}", "ends": f"{live_test.ENDS:%Y-%m-%d}"})
    st.html("<style>@media (scripting: enabled) {.block-container:not(.older) .st-key-screener:has([data-part=offherd_strategies]) > :not(:has([data-part=offherd_strategies]), [data-part=offherd_strategies]) {visibility: hidden;}}</style>")
    members.only("lists", lambda: st.html(f'<div hidden data-strategy-lists="{write(json.dumps(strategy_tool.lists(record, PRESETS, _company)))}"></div>'))
    text, luck = finding(metrics, markets)
    best, beside = _best(record["decade"], metrics.index)
    with blocks.block("intro"):
        st.html('<h1 class="page-title">Strategies</h1>')
        backtest_view.draw_tabs("Overview")
        st.html(f'<div class="sg-said"><p class="sg-answer">{write(best)}</p><p class="sg-quiet">{write(beside)} Past prices, not real trades or advice. <b>{write(luck)}</b></p></div>')
    with blocks.block("baskets", "Return a Year, Trades and Checks", write(text)):
        st.html(_table_of_all(record, metrics, markets) + f'<p class="bk-note small">Through {_until()}, with dividends and trading costs, before taxes.</p>')
        blocks.words([(f"Check {number}", words) for number, words in enumerate(ASKED.values(), 1)], f"What the {len(ASKED)} Checks Ask")


def draw_all(record):
    """All of them with their returns, the highest over the longest time first."""
    if SAVE:
        return draw_finished(record)
    metrics, markets = record["metrics"].loc[list(PRESETS)].sort_values(f"last{YEARS[-1]}", ascending=False), _markets()
    text, luck = finding(metrics, markets)
    every = sum(_passed(metrics.loc[one]) == len(ASKED) for one in metrics.index)
    with blocks.block("intro"):
        st.html('<h1 class="page-title">Strategies</h1>')
        backtest_view.draw_tabs(backtest_view.STRATEGIES_TAB)
        best, beside = _best(record["decade"], metrics.index)
        st.html(f'<div class="sg-said"><p class="sg-answer">{write(best)}</p><p class="sg-quiet">{write(beside)} Past prices, not real trades or advice. <b>{write(luck)}</b></p></div>{_race(record, metrics, _companies())}')
        visitor_tools.draw_growth_script()
    live = live_test.load()
    live_test_view.draw_all(live, shown_name)
    note = f"{write(text.removeprefix('In our tests, ').capitalize().replace('s&p', 'S&P'))} {every or 'None'} passed all {len(ASKED)} checks."
    with blocks.block("baskets"):
        st.html(
            f'<div>{_fold("Return a Year, Trades and Checks", opened=False)}<p class="block-note">{note}</p>' + _table_of_all(record, metrics, markets) +
            f'<p class="bk-note small"><span class="sg-short">Press a line for more. </span>Through {_until()}, with dividends and trading costs, before taxes.</p></div>')
        blocks.words([(f"Check {number}", words) for number, words in enumerate(ASKED.values(), 1)], f"What the {len(ASKED)} Checks Ask")
        visitor_tools.draw_baskets_script()
    moved = "" if live is not None and len(live) > 1 else _moved(record, metrics)  # the live test says it then
    with blocks.block("quarter"):
        st.html(f'<div class="sg-two">{moved}{_when_all(len(metrics))}</div>')


# ---------------------------------------------------------------- the themes

def _line(name, values):
    """How a theme grew in the test, as a small drawing of candles, with the S&P 500 as a line on the same scale."""
    daily = values[[name, backtest.BENCHMARK]]
    low, high, wide, tall = daily.min().min(), daily.max().max(), 240, 96
    market = " ".join(f"{at / (len(daily) - 1) * wide:.1f},{small_candles.place(value, low, high, tall, 3):.1f}" for at, value in _some(daily[backtest.BENCHMARK], 20))
    return look.svg_image(small_candles.stretched(
        daily[name].tolist(), chart_tool.UP[False], chart_tool.DOWN[False], wide, tall, 3, most=6, low=low, high=high,
        above=f'<polyline points="{market}" fill="none" stroke="{look.LIGHT["ink"]}" stroke-width="1.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
    ), f"{name} and the S&P 500 since {values.index[0].year}")


def draw_themes():
    themed, markets, longest = backtest_view.load_results(backtest_view.THEMED), _markets(), f"last{YEARS[-1]}"
    metrics = themed["metrics"].loc[list(THEMES)].sort_values(longest, ascending=False)
    market, (year, now) = markets[longest].iloc[0], _this_year(themed["decade"])
    ahead = lambda returns, least: int((returns.round(3) > round(least, 3)).sum()) or "none"
    with blocks.block("intro"):
        st.html('<h1 class="page-title">Strategies</h1>')
        backtest_view.draw_tabs(backtest_view.THEMES_TAB)
        st.html(f'<div class="sg-said"><p class="sg-answer">{str(ahead(metrics[longest], market)).capitalize()} of {len(metrics)} themes beat the S&amp;P 500 over {YEARS[-1]} years. In {year}, {ahead(now[list(THEMES)], now[backtest.BENCHMARK])} did.</p>'
                f'<p class="sg-quiet">Each holds the {THEME_STOCKS} largest companies of its kind. {HINDSIGHT_BRIEF}</p><p class="sg-next">{_next_trades()}</p></div>')
    with blocks.block("themes", f"All {len(THEMES)} Against the Market", f"Return a year, the worst fall in {YEARS[-1]} years, and what ${AMOUNT:,} became. {year} is through {_until()}."):
        grown = lambda name: f"${themed['decade'][name].iloc[-1] * AMOUNT:,.0f}"
        cell = lambda name, beside: f'<td class="bk-year c-now" data-of="{year}">{_colored(now[name], beside)}</td>'
        largest = lambda name: themed["holdings"][name][max(themed["holdings"][name])][:LOGOS]
        rows = "".join(_row(
            name, themed, markets, THEME_WORDS[name], THEME, f'<td class="bk-wide c-last sg-line" data-of="${AMOUNT:,} Became"><div>{_line(name, themed["decade"])}<b>{grown(name)}</b></div></td>',
            cell(name, [now[one] for one in MARKETS]), f' data-now="{now[name]:.5f}"', _logos(largest(name))) for name in metrics.index)
        st.html(_table("Theme", ("return", "now", "fell"), f"${AMOUNT:,} After {YEARS[-1]} Years<small>S&amp;P 500 in black, each with its own scale</small>", rows, markets,
                       {one: f"<b>{grown(one)}</b>" for one in markets.index}, (str(year), {one: cell(one, None) for one in MARKETS}))
                + f'<p class="bk-note small"><span class="sg-short">Press a line for more. </span>Tests on past prices through {_until()}, with dividends and trading costs, before taxes. Not real trades.</p>')
        visitor_tools.draw_baskets_script()
    with blocks.block("example", "How Each Theme Did", "Pick one, and add others or an index to compare."):
        st.html(f'{_picker(themed, metrics, markets, THEME_WORDS, THEME)}<p class="bk-note small">Tests on past prices through {_until()}, not real trades. Each candle is about <span data-candle>a month</span>, green if it rose and red if it fell.</p>')
        visitor_tools.draw_growth_script()


# ---------------------------------------------------------------- one strategy or theme

def asked_size():
    return FEW if st.query_params.get(SIZE) == str(FEW) else MANY


def addresses():
    """Every page of a strategy or a theme, for fast_site/build.py, which makes each of them ahead."""
    each = [f"strategies?pick={quote(name)}" for name in PRESETS]
    live = [live_test_view.address(name) for name in PRESETS] if live_test.has_page() else []
    return [f"strategies?{LIST}={THEMES_LIST}", *each, *live, *(f"{address}&{SIZE}={FEW}" for address in each), *(f"strategies?{THEME}={quote(name)}" for name in THEMES), *(pair_address(one, other) for one in PRESETS for other in PRESETS if one != other)]


def pair_address(one, other):
    """Two strategies side by side (strategy_pair_view.py)."""
    return f"strategies?pick={quote(one)}&{WITH}={quote(other)}"


def strongest(metrics, but=None):
    """The one that earned most over the longest time: what another is compared with first."""
    return metrics.loc[[name for name in PRESETS if name != but], f"last{YEARS[-1]}"].idxmax()


def _later(row):
    """How much of its lead was left when it traded in other months: what the checks say most about it, and easy to miss there."""
    lead, left = round(row["cagr"] * 100, 1), round(row["worstOtherGap"] * 100, 1)
    lead = round(lead - backtest_view.load_results()["metrics"].at[backtest.BENCHMARK, "cagr"] * 100, 1)
    if not 0 < lead > left:  # also when the test of the other months is missing
        return ""
    return f" Trading one or two months later, it was as little as {left:.1f} points a year ahead." if left > 0 else f" Trading one or two months later, it finished up to {-left:.1f} points a year behind."


def _dots(passed):
    return f'<span class="sg-dots" aria-hidden="true">{"<i class=on></i>" * passed}{"<i></i>" * (len(ASKED) - passed)}</span>'


def _verdict(row, size):
    passed, count = _passed(row), len(strategy_test.CHECKS)
    return f"With {size} stocks it passed {f'all {count} of our' if passed == count else f'{passed} of our {count}' if passed else f'none of our {count}'} checks.{_later(row)}"


def _about(name, size):
    """What the rule does, as a sentence that says how many it picks."""
    about = data.words(PRESETS[name]["about"])
    return f"Picks {size} stocks every quarter{f'. {about}' if ':' in about else f': {about[0].lower()}{about[1:]}'}"


def _draw_head(name, size, record, day, theme):
    row, market = record["metrics"].loc[name], record["metrics"].loc[backtest.BENCHMARK]
    follow = sizes = ""
    first = _trade_days()[0]
    if theme:
        back, about, verdict = f'<a class="sg-back" href="strategies?{LIST}={THEMES_LIST}" target="_self">‹ All Themes</a>', f"{theme['about']}. The {THEME_STOCKS} largest in the S&P 500, chosen again every quarter.", HINDSIGHT
    else:
        back, about, verdict = '<a class="sg-back" href="strategies" target="_self">‹ All Strategies</a>', _about(name, size), _verdict(row, size)
        verdict += " Luck could still explain its lead." if _luck(row, market) else ""
        follow = f'<div class="su-follow"><button type="button" data-follow="{write(name)}" data-day="{day:%Y-%m-%d}" aria-pressed="false">Follow This Strategy</button><p hidden><a href="watchlist" target="_self">See It on Your Watchlist</a></p><small>Shows it on your Watchlist. No account needed.</small></div>'
        address = f"strategies?pick={quote(name)}"
        sizes = "".join(f'<a href="{address}{"" if one == MANY else f"&{SIZE}={one}"}" target="_self"{" aria-current=page" if one == size else ""}>{one} Stocks{" (Main)" if one == MANY else ""}</a>' for one in (MANY, FEW))
        sizes = f'<nav class="sg-pills" aria-label="How many stocks"><small>Results for</small>{sizes}{"" if size == MANY else "<small>Fewer trades, and more depends on each stock</small>"}</nav><p class="sg-compare"><a href="{pair_address(name, strongest(record["metrics"], name))}" target="_self">Compare With Another Strategy</a></p>'
    with blocks.block("basket"):
        st.html(
            f'{back}<div class="sg-head">{picture(name, "big")}<div><h1 class="page-title">{write(shown_name(name))}</h1><p class="page-lead">{write(about)}</p><p class="sg-next">Next trade: {first.day:%A}, {_day(first.day)}</p></div></div>{sizes}'
            f'<div class="sg-top"><div>{_money(name, record["decade"])}{_returns(name, record)}<p class="bk-note"><b>{write(_ahead(row))}</b> {write(verdict)}</p></div>'
            f'<div>{_chart(name, record["decade"])}<p class="bk-note small">A test on past prices through {_day(record["decade"].index[-1], year=True)}, not real trades. {CANDLES}{_dated_fall(name, record["decade"])}</p></div>{_growth(record["decade"][[name, *MARKETS]])}</div>{follow}')
        visitor_tools.draw_growth_script()
        if follow:
            visitor_tools.draw_follow_script()


WON = (1, 3, 5)  # how long someone held it, in years


def _draw_years(name, record):
    years = backtest_view.years_ahead(record["decade"], name)
    years = years[years.index > record["decade"].index[0].year]  # the days before the first full one
    own, market = years[name], years[backtest.BENCHMARK]
    last = record["decade"].index[-1]
    cells = "".join(f'<div class="{"ahead" if own[year] > market[year] else ""}"><small>{year}</small><b class="{"bk-dn" if own[year] < 0 else ""}">{percent(own[year], sign=True)}</b><small>{percent(market[year], sign=True)}</small></div>' for year in years.index)
    found = baskets.started(record["decade"], name, WON)
    boxes = "".join(
        f'<div><small>Any {number} Year{"" if number == 1 else "s"}</small><b>{percent(found.ahead[number])}</b><i aria-hidden="true"><i style="width: {found.ahead[number]:.0%}"></i></i>'
        f'<span>Ahead after {found.counts[number][0]} of {found.counts[number][1]} starts</span><span>Its worst result: {percent(found.worsts[number], sign=True)}</span></div>' for number in WON)
    with blocks.block("years", "How Often Did It Win?", "How often it was ahead of the S&amp;P 500, for a start at the end of any month."):
        st.html(f'<div class="sg-won">{boxes}</div><p class="bk-note"><b>These starts are not separate tests.</b> A start in May and one in June share almost all of their days. {YEARS[-1]} years hold only two 5-year periods that don\'t overlap, so even 100% is no promise.</p>'
                f'<p class="sg-by">Year by Year: Ahead in {int((own > market).sum())} of {len(years)}</p><div class="sg-years" style="--count: {len(years)}">{cells}</div><p class="bk-note small">Its return in bold, the S&amp;P 500\'s below. Green years were ahead. {last.year} ends on {_day(last)}.</p>')


def _draw_when(size, theme, day):
    first, second, third, fourth = _trade_days()
    boxes = (
        (f"Next: {first.day:%A}, {_day(first.day)}", "Sell and Buy", f"It sells what left its list, buys what joined, and makes all {size} equal again. A new start buys all {size}."),
        (f"{_day(first.day + pd.Timedelta(days=1))} to {_day(second.picked)}", "Hold", "It changes nothing for three months, even when a stock falls hard."),
        (f"{_listed([_day(one.day) for one in (second, third, fourth)])}", "Sell and Buy Again", "It does the same with a new list each time."),
    )
    soon = _brief_days(f"Sells what left its list, buys what joined, makes all {size} equal again")
    made = f"The new list was made on {_day(day)} and is above." if day >= first.picked else f"The new list is made on {_day(first.picked)}, after the market closes."
    with blocks.block("when", "When It Buys and Sells", "Four days a year, at the closing price. Nothing in between."):
        st.html(f'{soon}{_strip(boxes)}<p class="bk-note small">{made} {NOT_ADVICE.format("the theme does" if theme else "the strategy does")}</p>')


def _names_of(tickers, stocks):
    return [_stock(ticker, stocks, portfolio_health.short_name(stocks["company"][ticker])) if ticker in stocks.index else write(ticker) for ticker in tickers]


def _stock_rows(tickers, stocks, update, count):
    rows = ""
    for ticker, name in zip(tickers, _names_of(tickers, stocks)):
        price = float(stocks["price"].get(ticker, float("nan")))
        company = portfolio_health.short_name(stocks["company"][ticker]) if ticker in stocks.index else ""
        change = update.held.get(ticker, float("nan")) if update else float("nan")
        new = "<em>New</em>" if update and ticker in update.added.index else ""
        shares = f'<small><span data-price="{price}">{baskets.shares(AMOUNT, count, price):,.2f}</span> shares</small>' if SHARE_COUNTS and price == price else ""
        moved = "<b>–</b>" if change != change else f'<b class="{"bk-up" if change >= 0 else "bk-dn"}">{percent(change, 1, sign=True)}</b>'
        rows += f'<li data-ticker="{write(ticker)}" data-company="{write(company)}" data-cost="{f"{price:.2f}" if price == price else ""}">{name}{new}{shares}{moved}</li>'
    since = f"Since {_day(strategy_update.next_day(update.day))}" if update and len(update.held) else ""
    return (f'<p class="sg-since"><span>{since}</span><span>{since}</span></p>' if since else "") + f'<ul class="sg-stocks">{rows}</ul>'


def _draw_stocks(name, tickers, stocks, update, day, theme):
    """The first few for everybody, and the whole list for people with an account."""
    count = len(tickers)
    first, second = _trade_days()[:2]
    waiting = day >= first.picked  # a new list that the strategy hasn't bought yet
    title = f"The {count} Stocks It Buys on {_day(first.day)}" if waiting else f"The {count} Stocks It Holds Until {_day(first.day)}"
    note = f"{'The largest of their kind on' if theme else 'Picked on'} {_day(day)}, in equal parts, the same for everyone. " + (
        f"It holds them until {_day(second.day)}." if waiting else f"The next list appears here after the close on {_day(first.picked)}.")

    def everything():
        if update:
            gone = _names_of(update.dropped.index[:NAMED], stocks) + ([f"{len(update.dropped) - NAMED} more"] if len(update.dropped) > NAMED else [])
            st.html(f'<p class="sg-quiet">{f"{len(update.added)} joined and {len(update.dropped)} left. Left: {_listed(gone)}." if len(update.dropped) else "It kept the same stocks."}</p>')
        amount = f'<label>Amount <input data-amount type="text" inputmode="decimal" value="${AMOUNT:,}" autocomplete="off"></label>' if SHARE_COUNTS else ""
        key = quote(name.replace(" / ", " ").replace(" ", "-").lower())
        st.html(f'<section data-basket="{count}">{_stock_rows(tickers, stocks, update, count)}<div class="sg-take">{amount}<button type="button" data-copy="Copy the List">Copy the List</button><button type="button" data-save="bullarrow-{write(key)}-{count}">Download</button></div></section>')

    with blocks.block("holds", title, note):
        if update and update.change == update.change:
            st.html(f'<p class="sg-all">All {count} since {_day(strategy_update.next_day(update.day))}: <b>{percent(update.change, 1, sign=True)}</b> <span>S&amp;P 500: {percent(update.market, 1, sign=True)}</span></p>')
        members.part("stocks", f"See All {count} Stocks", "And what joined and left the list this quarter.", everything, lambda: st.html(f'<p class="bk-note small">{f"The {NAMED} largest of the {count}." if theme else f"{NAMED} of the {count}, in the order its rule ranks them."} A higher place does not make a better stock.</p>{_stock_rows(tickers[:NAMED], stocks, update, count)}'))
        if update and len(update.held):
            st.html(f'<p class="bk-note small">Price changes with dividends through {_day(update.until, year=True)}.</p>')
        visitor_tools.draw_baskets_script()


def rule_steps(name, size):
    """[(title, text)]: how a strategy gets from the S&P 500 to its stocks, from its entry in PRESETS."""
    rules = PRESETS[name]
    limits = [text for on, text in (
        (rules["max_pe"] < PE_OFF, f"a price of at most {rules['max_pe']} times yearly profit"),
        (rules["max_de"] < DE_OFF, f"debt of at most {rules['max_de']:g} times the owners' money"),
        (rules["min_roe"] > ROE_OFF, f"a yearly profit of {rules['min_roe']}% or more on the owners' money"),
        (rules["min_growth"] > GROWTH_OFF, "sales that didn't shrink" if rules["min_growth"] == 0 else f"sales growing by {rules['min_growth']}% or more"),
    ) if on]
    steps = [("Start with the S&P 500", "Only companies with cash left over after their bills and investments." if rules["fcf"] else "About 500 of the largest US companies, as the index stood on that day.")]
    if limits:
        steps.append(("Keep those within its limits", f"They need {_listed(limits)}."))
    if rules["shortlist"]:
        steps.append((f"Keep the {rules['shortlist'][1]} that make the most cash for their price", "Spare cash of a year, divided by what the company is worth on the stock market."))
    if rules["rank_by"]:
        title, text = RANKED[rules["rank_by"]]
    else:
        shares = {word: rules[key] for key, word in WEIGHED.items() if rules[key]}
        title = "best scores"
        text = f"The score is all about {next(iter(shares))}." if len(shares) == 1 else f"The score counts {_listed([f'{word} {share}%' for word, share in shares.items()])}."
    return [*steps, (f"Take the {size} {title if rules['rank_by'] else f'with the {title}'}", f"{text} Each gets the same amount, and the steps repeat every quarter.")]


def _warned(tickers, stocks):
    flags = data.load("flags")
    if flags.empty:
        return ""
    many = flags.set_index("ticker")["flags"].reindex(tickers).loc[lambda count: count >= baskets.MANY_WARNINGS]
    if many.empty:
        return ""
    some, none = fall_odds.WARNED[f"{baskets.MANY_WARNINGS} or more"], fall_odds.WARNED["None"]
    one = len(many) == 1
    return (f"<li><b>{len(many)} of the {len(tickers)} {'has' if one else 'have'} two or more warnings in {'its' if one else 'their'} own reports</b>{members.html_for(f'{_listed(_names_of(many.index, stocks))}. ', '')}Of S&amp;P 500 companies with that many, {in_100(some.halved)} lost half their price within a year. "
            f"Without any, {in_100(none.halved)} did. That rests on only {some.companies} companies.</li>")


def _know(name, tickers, stocks, update, record, theme):
    """What could surprise someone who looks at this strategy, from what it holds now and how it did."""
    count, trades = len(tickers), _trades(record["holdings"][name])
    lines = []
    if theme:
        lines += [f"<li><b>What moves them</b>{write(theme['moves'])}</li>", f"<li><b>What can go wrong</b>{write(theme['risk'])}</li>"]
    else:
        part = baskets.largest_part(stocks["sector"].reindex(tickers))
        if part and len(part[1]) >= count / 4:
            lines.append(f"<li><b>{len(part[1])} of the {count} are {PARTS.get(part[0], f'{part[0]} companies')}</b>Stocks of one kind often fall together.</li>")
        most, other = baskets.most_shared(name, {one: record["holdings"][one] for one in PRESETS})
        if most >= count / 4:
            lines.append(f"<li><b>{most} of the {count} are also in {write(shown_name(other))}</b>The two will often rise and fall together.</li>")
    lines.append(f"<li><b>About {trades} trades a year</b>{f"Roughly {trades / 4:.0f} on each of its four days. " if trades >= 8 else ""}The test leaves out taxes on the sales.</li>")
    lines.append(f"<li><b>Its deepest fall was {percent(-baskets.deepest_fall(record['decade'][name]).share)}</b>From its highest point to its lowest, on the way. A deeper one is possible.</li>")
    if known := odds():
        rate, group = known
        wild = sum(group.get(ticker) == len(rate) - 1 for ticker in tickers)
        if wild >= count / 4:
            lines.append(f"<li><b>{f"All {count}" if wild == count else f"{wild} of the {count}"} are among the stocks that swing the most</b>Of these, {in_100(rate[-1])} fell 30% or more within a year. Of the calmest, {in_100(rate[0])}.</li>")
    return "".join(lines) + _warned(tickers, stocks)


def draw_one(name, size, record, theme=None):
    """A strategy: what it made, what it holds, when it trades, how often it won, what to know and its rule. theme is an entry of THEMES, for a page about that."""
    update, stocks, picks = strategy_update_view.newest(record, name), _companies(), record["holdings"][name]
    day = max(picks)
    tickers = picks[day]
    _draw_head(name, size, record, day, theme)
    steps = [("Start with the S&P 500", "About 500 of the largest US companies, as the index stood on that day."), ("Keep one kind of company", f"{theme['about']}."),
             (f"Take the {THEME_STOCKS} largest", "By what the whole company is worth on the stock market. Each gets the same amount, and the steps repeat every quarter.")] if theme else rule_steps(name, size)
    if not theme:
        live_test_view.draw_one(name, live_test.load(), shown_name)
    _draw_stocks(name, tickers, stocks, update, day, theme)
    _draw_when(len(tickers) if theme else size, theme, day)
    _draw_years(name, record)
    with blocks.block("know", "What to Know" if theme else "Know the Risks"):
        st.html(f'<ol class="sg-steps two">{_know(name, tickers, stocks, update, record, theme)}</ol>')
    with blocks.block("rule", "The Rule, Step by Step"):
        st.html(f'<ol class="sg-steps side">{"".join(f"<li><b>{number}. {write(title)}</b>{write(text)}</li>" for number, (title, text) in enumerate(steps, 1))}</ol>')
    if not theme:
        _draw_checks(record["metrics"].loc[name], record["metrics"].loc[backtest.BENCHMARK])


def _draw_checks(row, market):
    """Which of the five checks it passed."""
    numbers = {check: re.sub(r",? (up to the end of|from) \d{4}( to (today|early \d{4}))?", "", text) for check, text in backtest_view.check_numbers(row, market).items()}  # ASKED names the years already
    lines = "".join(f'<li class="{"yes" if row[check] else "no"}"><span>{write(words)}<small>{write(numbers[check])}</small></span><b>{"Passed" if row[check] else "Failed"}</b></li>' for check, words in ASKED.items())
    with blocks.block("checks", f"It Passed {_passed(row) or 'None'} of {len(ASKED)} Checks", "What it had to pass was written down before each test was run. Its returns stand beside those of the S&amp;P 500."):
        st.html(f'<details class="sg-fold"><summary>See the {len(ASKED)} Checks</summary><ul class="sg-checks">{lines}</ul></details>')


# ---------------------------------------------------------------- the same odds on the Screener

def odds_column(tickers):
    """How many of 100 similar stocks fell 30% or more, for a table: blank for a stock outside the S&P 500. None before it has been counted."""
    known = odds()
    if known is None:
        return None
    rate, group = known
    return group.reindex(tickers).map(lambda at: round(rate[int(at)] * 100), na_action="ignore").astype(float)


def draw_odds():
    """What is behind the column, with its limits, closed under its title."""
    known = odds()
    if known is None:
        return
    counted = data.load("fall_odds")
    first, last = counted["year"].min(), counted["year"].max()
    right, years = fall_odds.years_in_order(counted)
    share = counted.assign(share=counted["fell"] / counted["cases"])
    hard = share[share["group"] == 0].sort_values("share").iloc[-1]
    typical = counted.drop_duplicates("group")["typicalReturn"]
    with st.expander("How Often Did Similar Stocks Fall?"):
        st.html(
            f'<p class="bk-note">S&amp;P 500 stocks sorted by how much their prices swung over a year, and how many of them then fell 30% or more within 12 months. {counted["cases"].sum():,} cases, {first} to {last}.</p>'
            '<div class="bk-bars falls">' + "".join(f'<div><span>{name}</span><i style="width: {rate / max(known[0]):.0%}"></i><b>{in_100(rate)}</b></div>' for name, rate in zip(fall_odds.GROUPS, known[0])) + "</div>"
            f'<p class="bk-note">The wildest fifth fell more often than the calmest in {f"each of the {years}" if right == years else f"{right} of the {years}"} years. A crash hits all five: of the calmest, {in_100(hard["share"])} fell that far within 12 months of a quarter\'s end in {int(hard["year"])}. '
            f"<b>It can't tell which stock will rise or fall.</b> Typical returns were {percent(typical.min())} to {percent(typical.max())} over the 12 months in all five groups. "
            "Only S&amp;P 500 stocks were counted, so others have none. Companies that failed and lost their price history are missing, so the true numbers are probably a little higher.</p>")
