"""The Watchlist's first view: a dense list with the price first, and a quick look at one stock beside it or, on a phone, over it.

This writes the rows with everything the quick look needs, so that opening one asks for nothing. visitor_tools/look.js draws the
candles and the quick look, sorts the list and remembers what was open.
"""

import functools
import html
import json
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import filings_engine
import live_marks as live
import market_board
import own_warnings_view
import portfolio_health
import price_signals as signals
import scan_engine as scans
import today_view
import tool_data as data
import visitor_tools
import warning_odds
from home_stories import short_name

FIGURES = "Market Cap", "P/E", "Revenue Growth", "Profit Growth", "Net Margin", "Return on Equity", "Debt to Equity", "Dividend Yield"
NEWS = 2  # lines in the quick look
WEIGHTS = (  # how much a line says about the company, the most first
    (5, "^(New )?[Ww]arning|came late|cyberattack|" + "|".join(re.escape(topic) for topic in sorted(filings_engine.SERIOUS))), (4, r"[Rr]esults|[Mm]erger|[Tt]akeover|[Aa]cqui|^(Rose|Fell) "),
    (1, r"unusual options"), (2, r"^New report|^Closed at|\bsold\b|^Shareholder Vote$|^Change to Company Rules$"),
)
LINES = 6  # that a row knows of
LARGE = {"us": (1e9, "$1 billion"), "in": (2e10, "₹2,000 crore")}  # the companies of its sector that a stock is compared with are worth more than this
FEWEST = 20  # of them, or nothing is said
LEAST = 3  # weight of a line that stands in the list
COLUMNS = "Market Cap", "P/E", "Forward P/E", "Revenue Growth", "Profit Growth", "Net Margin", "Return on Equity", "Free Cash Flow Yield", "Debt to Equity", "Dividend Yield"  # of the table of key numbers
FRESH = 21  # days in which news of the company comes before what others traded
MARK = '<i class="wo-mark" role="img" aria-label="Warned the SEC" title="Warned the SEC, see below the list">!</i>'
SPANS = {"1M": signals.MONTH, "3M": signals.QUARTER, "6M": signals.HALF, "1Y": signals.YEAR}  # days of trading
YEARS = 5  # that the longest range of its chart goes back
CLOSED = {"us": 21, "in": 10}  # the hour in UTC when a day's trading is over, in winter
COMING = 4  # next results in sight, and the rest below a line that opens them
MOST_UNDATED = 6  # companies without a date, by name


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
    .wo {{display: grid; grid-template-columns: minmax(0, 1.8fr) minmax(0, 1fr); gap: 0 1.8rem; align-items: start; font-size: var(--text); line-height: 1.4; font-variant-numeric: tabular-nums;}}
    .wo-side {{container-type: inline-size; min-width: 0;}}
    .wo-heads, .wo-list li {{display: grid; grid-template-columns: minmax(8.5rem, 1fr) 5.2rem 4.4rem 5.4rem minmax(0, 1.55fr); column-gap: .9rem; align-items: center;}}
    .wo-heads {{color: {c['muted']}; font-size: var(--small); font-weight: 500; padding: 0 .7rem;}}
    .wo-heads > * {{font: inherit; color: inherit; background: none; border: 0; padding: .55rem 0; margin: 0; min-height: 2.4rem; text-align: right; white-space: nowrap;}} .wo-heads > :first-child {{text-align: left;}} .wo-heads > span {{line-height: 1.3rem;}}
    .wo-heads button {{cursor: pointer;}} .wo-heads button:hover, .wo-heads button[data-way] {{color: {c['ink']};}} .wo-heads button::after {{content: "\\00a0\\2195\\fe0e"; color: {c['edge']};}} .wo-heads button[data-way]::after {{content: "\\00a0\\2193"; color: inherit;}} .wo-heads button[data-way="up"]::after {{content: "\\00a0\\2191";}}
    .wo-order {{display: none; position: relative; align-items: center; justify-self: start; color: {c['ink']};}} .wo-order::after {{content: "\\2195\\fe0e"; margin-left: .3em; color: {c['muted']};}} .wo-order select {{position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; font-size: var(--text); cursor: pointer;}} .wo-order:focus-within {{outline: 2px solid {c['accent']}; border-radius: 6px;}}
    .wo-list {{list-style: none; margin: 0 !important; padding: 0 !important; border-bottom: 1px solid {c['line']};}}
    .wo-list li {{position: relative; margin: 0 !important; padding: .55rem .7rem !important; min-height: 3.6rem; border-top: 1px solid {c['line']};}}
    .wo-open {{position: absolute; inset: 0; width: 100%; background: none; border: 0; padding: 0; margin: 0; cursor: pointer; border-radius: 0;}} .wo-open:focus-visible {{outline: 2px solid {c['accent']}; outline-offset: -2px;}}
    .wo-who {{position: relative; z-index: 1; justify-self: start; max-width: 100%; display: grid; grid-template-columns: minmax(0, 1fr); align-items: center; column-gap: .75rem; color: {c['link']}; text-decoration: none; min-width: 0;}} .wo-who:has(> img) {{grid-template-columns: auto minmax(0, 1fr);}}
    .wo-who > img {{grid-row: span 2; width: 36px; height: 36px; margin: 0; border-radius: 8px;}} .wo-who:hover b {{text-decoration: underline;}}
    .wo-who b {{font-weight: 600; flex: none;}} .wo-who span {{color: {c['muted']}; font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
    .wo-month {{display: grid; grid-template-columns: minmax(0, 1fr) 3.7rem; gap: .6rem; align-items: center;}} .wo-month > span {{text-align: right; font-size: var(--table);}} .wo-line, .wo-line svg {{display: block; width: 100%; height: 36px;}}
    .wo-price {{text-align: right; font-weight: 600;}} .wo-today {{text-align: right; font-size: var(--table); white-space: nowrap;}} .wo-today span + span {{margin-left: .45em;}}
    :is(.wo, .ql, .wl-count) :is(.go-up) {{color: {c['up']};}} :is(.wo, .ql, .wl-count) :is(.go-down) {{color: {down};}}
    :is(.wo, .ql) g.up {{fill: {c['up']}; stroke: {c['up']};}} :is(.wo, .ql) g.dn {{fill: {down}; stroke: {down};}} :is(.wo, .ql) g rect {{stroke: none;}}
    .wo-chart {{display: none !important;}}
    .wo-soon {{margin: 1.3rem .7rem 0;}} .wo-soon h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .3rem; padding: 0;}} .wo-soon ul {{list-style: none; margin: 0 !important; padding: 0 !important; display: grid; }} .wo-soon p {{margin: .3rem 0 0; font-size: var(--small); color: {c['muted']};}}
    .wo-soon details.words {{margin: 0; border-top: 1px solid {c["line"]};}} .wo-soon li {{display: grid; grid-template-columns: 4.6rem minmax(0, 15rem) auto; justify-content: start; align-items: baseline; margin: 0 !important; padding: .5rem 0 !important; border-top: 1px solid {c['line']};}} .wo-soon small {{color: {c['muted']}; font-size: var(--small);}} .wo-soon time {{color: {c['muted']};}}
    .wo-tick {{display: flex; align-items: center; gap: .4rem; min-width: 0;}} .wo-who .wo-tick {{overflow: visible; font-size: var(--text); color: inherit;}} .wo-mark, .st-key-block_own_warnings summary::before {{content: "!"; flex: none; display: inline-grid; place-items: center; width: 1.1rem; height: 1.1rem; border-radius: 50%; background: {own_warnings_view.AMBER['light'][1]}; color: {c['watch']}; font-size: var(--small); font-weight: 700; font-style: normal; line-height: 1;}}
    .st-key-block_own_warnings {{border-left-width: 1px; padding: 0 1rem;}} .st-key-block_own_warnings .ow-line summary {{padding: .5rem 0;}} .wo-heads > [data-by="month"], .wo-list .wo-month {{order: 9;}} .wo-heads > [data-by="new"], .wo-news {{order: 10;}} .wo-heads > [data-by="new"] {{text-align: left; padding-left: .5rem;}} .wo-heads > [data-by="new"][data-way]::after {{content: "\\00a0\\2193\\00a0Newest" !important;}} .wo-still .wo-heads > [data-by="new"], .wo-still .wo-news {{display: none;}} .wo-still :is(.wo-heads, .wo-list li) {{grid-template-columns: minmax(0, 1fr) 6.4rem 5.6rem 6.6rem;}}
    .wo-news {{padding-left: .5rem; min-width: 0; font-size: var(--table); line-height: 1.35;}} .wo-news p {{margin: 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;}} .wo-news time, .wo-news .none {{color: {c['muted']}; white-space: nowrap;}} .wo-news time, .wo-news .why {{font-size: var(--small);}} .wo-news .why {{color: {c['muted']};}} .wo-line path {{fill: none; stroke-width: 2; stroke-linejoin: round; vector-effect: non-scaling-stroke;}} .wo-line .from {{stroke: {c['edge']}; stroke-width: 1; stroke-dasharray: 3 3;}} .wo-line .up {{stroke: {c['up']};}} .wo-line .dn {{stroke: {down};}} .wo-news b {{color: {c['accent']}; font-weight: 600;}} .wo-news .wo-mark {{display: inline-grid; vertical-align: -.15em;}}
    .wo-since {{margin: .7rem .7rem .5rem;}} .wo-since:empty {{display: none;}} .wo-since b {{font-weight: 600;}} .wo-since button {{font: inherit; font-weight: 500; color: {c["accent"]}; background: none; border: 0; padding: .4rem 0; margin: -.4rem 0; position: relative; z-index: 1; cursor: pointer; white-space: nowrap;}} .wo-list .wo-month {{grid-template-columns: minmax(0, 1fr);}} .wo-list .wo-line {{display: none;}} .st-key-block_own_warnings .ow-line summary small {{display: inline; margin-left: .4rem;}}
    .wo-today span:first-child, .ql-now > div:first-child span + span ~ small {{font-weight: 400;}} .wo-today span:first-child {{color: {c['muted']} !important;}} .wo-today span + span {{font-weight: 600;}}
    .wo-both {{display: flex; flex-wrap: wrap; gap: .2rem 1.6rem; margin: .5rem .7rem 0;}} .wo-both a {{display: inline-flex; align-items: center; min-height: 2.75rem; color: {c['link']}; font-weight: 500; text-decoration: underline; text-decoration-color: {c['edge']}; text-underline-offset: .2em;}}
    .wo-age {{margin: 1rem .7rem 0; font-size: var(--small); color: {c['muted']};}}

    .ql {{color: {c['ink']}; font-size: var(--text); line-height: 1.4; font-variant-numeric: tabular-nums;}} .wo > .ql {{position: sticky; top: calc(var(--bar, 64px) + 1rem); border-left: 1px solid {c['line']}; padding-left: 1.8rem; min-height: 30rem;}}
    .ql-top {{display: flex; align-items: center; gap: .75rem;}} .ql-top img {{flex: none; width: 44px; height: 44px; margin: 0; border-radius: 10px;}} .ql-top a {{color: {c['link']}; text-decoration: none; min-width: 0; margin-right: auto;}} .ql-top a:hover b {{text-decoration: underline;}}
    .ql-top b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 1.3; overflow-wrap: anywhere;}} .ql-top small {{color: {c['muted']}; font-size: var(--small);}}
    .ql-top button {{flex: none; display: grid; place-items: center; width: 44px; height: 44px; margin: 0; padding: 0; border: 0; border-radius: 50%; background: {c['panel']}; color: {c['ink']}; cursor: pointer;}} .ql-top button:disabled {{opacity: .35; cursor: default;}} .ql-top svg {{width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round;}}
    .ql-now {{display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem; margin: .7rem 0 .5rem;}} .ql-now b {{display: block; font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.2;}} .ql-now small {{color: {c['muted']}; font-size: var(--small);}} .ql-now span + span {{margin-left: .4em;}}
    .ql-now > div:last-child {{text-align: right;}} .ql-now > div:last-child > span {{font-weight: 600;}} .ql-now > div:last-child small {{display: block;}}
    .ql-chart {{position: relative; touch-action: pan-y;}} .ql-chart svg {{display: block; width: 100%; overflow: visible;}} .ql-chart text {{font-size: var(--small); fill: {c['muted']};}} .ql-chart .grid {{stroke: {c['line']};}} .ql-chart .cross {{stroke: {c['edge']}; stroke-dasharray: 3 3;}}
    .ql-chart output {{position: absolute; top: -4px; left: 0; background: {c['surface']}; padding: 0 .5rem 0 0; font-size: var(--small); font-weight: 500;}}
    .ql-ranges {{display: flex; justify-content: space-between; gap: .2rem; margin: .4rem 0 .9rem;}} .ql-ranges button {{flex: 1; min-height: 2.25rem; margin: 0; padding: 0; border: 0; border-radius: 999px; background: none; font: inherit; font-size: var(--table); font-weight: 500; color: {c['muted']}; cursor: pointer;}} .ql-ranges button[aria-pressed="true"] {{background: {c['tint']}; color: {c['accent']};}}
    .ql-figures {{display: grid; grid-template-columns: 1fr 1fr; gap: 0 1.6rem; margin: 0;}} .ql-figures > div {{display: flex; justify-content: space-between; gap: .5rem; padding: .42rem 0; border-top: 1px solid {c['line']};}} .ql-figures dt {{color: {c['muted']}; font-size: var(--small); line-height: 1.6; font-weight: 400; margin: 0;}} .ql-figures dt small {{display: block; white-space: nowrap; margin-top: .15rem; font-size: var(--small); line-height: 1.3; color: {c['ink']};}} .wo-cell small {{display: block; font-size: var(--small); line-height: 1.3; color: {c['muted']};}} .ql-figures dd {{margin: 0; font-weight: 600; font-size: var(--table); white-space: nowrap;}}
    .ql .wo-year {{border-top: 1px solid {c['line']}; padding: .8rem 0 .3rem;}} .ql h3 {{font-size: var(--text); font-weight: 600; margin: .9rem 0 .2rem; padding: 0;}} .ql-figures dt button {{font: inherit; color: inherit; background: none; border: 0; padding: 0; margin: 0; text-align: left; cursor: pointer; text-decoration: underline dotted {c['edge']}; text-underline-offset: .25em;}} .ql-about {{margin: .3rem 0 .4rem; padding: .6rem .8rem; border-radius: 10px; background: {c['panel']}; font-size: var(--small);}} .ql-news .ql-warn {{color: {c['watch']}; font-weight: 500;}} .ql-news .ql-warn time {{color: inherit; font-weight: 400;}}
    .ql-sector {{margin: .7rem 0 0; font-size: var(--small); color: {c['muted']};}} .ql-news p {{margin: 0; padding: .2rem 0;}} .ql-news time {{color: {c['muted']}; font-size: var(--small); white-space: nowrap;}}
    .ql-more {{display: flex; gap: .6rem; margin-top: 1rem;}} .ql-more a {{flex: 1; display: grid; place-items: center; min-height: 2.75rem; border: 1px solid {c['edge']}; border-radius: 10px; font-weight: 500; text-decoration: none; color: {c['ink']};}} .ql-more a:first-child {{background: {c['accent']}; border-color: {c['accent']}; color: {c['on_accent']};}}
    .ql-sheet .ql-figures {{column-gap: .9rem;}} .ql-sheet {{border: 0; padding: 0; background: {c['surface']};}} .ql-sheet::backdrop {{background: rgba(20, 30, 26, .45);}}
    .wo-list .wo-today span:first-child:not(:only-child) {{display: none;}} .wo-list .wo-today span + span {{margin: 0;}}
    @media (max-width: 999px) {{
      .wo {{grid-template-columns: minmax(0, 1fr);}} .wo > .ql {{display: none;}} .wo-open {{z-index: 2; -webkit-tap-highlight-color: {c['tint']};}}
      .ql-sheet {{position: fixed; inset: auto 0 0; width: 100%; max-width: 40rem; max-height: 92dvh; margin: 0 auto; overflow-y: auto; overscroll-behavior: contain; border-radius: 18px 18px 0 0; padding: 1rem 1rem calc(1rem + env(safe-area-inset-bottom));}}
      .ql-sheet[open] {{animation: ql-rise .22s ease-out;}} @keyframes ql-rise {{from {{transform: translateY(40%); opacity: .4;}}}}
      .ql-ranges button {{min-height: 2.75rem;}} .ql-sheet .ql-more {{position: sticky; bottom: calc(-1rem - env(safe-area-inset-bottom)); margin: .6rem -1rem calc(-1rem - env(safe-area-inset-bottom)); padding: .7rem 1rem calc(.8rem + env(safe-area-inset-bottom)); background: {c['surface']}; border-top: 1px solid {c['line']};}}
    }}
    @media (min-width: 900px) {{.wo-age {{display: none;}} .st-key-block_list:has(.block-head) .wo-age {{display: block;}}}}
    @media (min-width: 1000px) {{.wo > .ql .ql-top button {{display: none;}} .ql-sheet {{position: fixed; inset: 0 0 0 auto; width: 27rem; height: 100dvh; max-height: none; margin: 0; padding: 1.4rem 1.6rem; overflow-y: auto; overscroll-behavior: contain;}} .ql-sheet[open] {{animation: ql-side .2s ease-out;}} @keyframes ql-side {{from {{transform: translateX(30%); opacity: .4;}}}}
      .wo-list li:hover {{background: {c['stripe']};}} .wo-list li[data-open] {{background: {c['tint']};}}}}
    @media (max-width: 640px) {{
      .wo-heads, .wo-list li {{grid-template-columns: minmax(0, 1fr) 5rem auto !important; column-gap: .7rem;}} .wo-who {{column-gap: .5rem;}} .wo-who > img {{width: 34px; height: 34px;}} .wo-heads {{margin-top: -.7rem !important;}} .wo-heads, .wo-soon, .wo-age, .wo-both {{padding-left: 0; padding-right: 0; margin-left: 0; margin-right: 0;}} .wo-list li {{padding: .6rem 0 !important; min-height: 4rem;}}
      .wo-order {{display: flex !important; order: -1;}} .wo:not(.wo-table) .wo-heads > button {{pointer-events: none;}} .wo:not(.wo-table) .wo-heads > button::after {{content: none;}} .wo:not(.wo-table) .wo-heads > :is([data-by="name"], [data-by="price"]) {{display: none;}} .wo:not(.wo-table) .wo-heads > [data-by="month"] {{order: 0; justify-self: center;}} .wo:not(.wo-table) .wo-heads > [data-by="today"] {{min-width: 5.4rem;}} .wo:not(.wo-table) .wo-heads > [data-by="today"]::before {{content: "Price ";}} .wo-heads > * {{min-height: 2.75rem;}}
      .wo-list .wo-who {{grid-row: span 2;}} .wo-list .wo-month {{grid-row: span 2; order: 0;}} .wo-list .wo-month {{gap: .1rem;}} .wo-list .wo-line {{display: block;}} .wo-list .wo-month > span {{text-align: center; font-size: var(--small); line-height: 1.2;}} .wo-line, .wo-line svg {{height: 36px;}}
      .wo-price {{align-self: end; min-width: 5.4rem;}} .wo-today {{grid-column: 3; align-self: start; font-size: var(--table);}} .wo-list li {{row-gap: 0;}} .wo-heads > [data-by="new"] {{display: none !important;}} .wo-news {{display: none; grid-column: 1 / -1; padding: .35rem 0 0;}} .wo-news:not(:empty) {{display: block;}} .wo-since {{margin: .6rem 0 .8rem;}}
    }}
    .wo-table {{display: block;}} .wo-table .wo-side {{overflow-x: auto; scrollbar-width: none;}} .wo-table :is(.wo-heads, .wo-list li) {{grid-template-columns: minmax(10.5rem, 1.5fr) minmax(6.2rem, 1fr) minmax(var(--money), 1fr) repeat(calc(var(--figures) - 1), minmax(0, 1fr)); column-gap: 0; align-items: stretch;}} .wo-table :is(.wo-heads, .wo-list) {{min-width: 0;}}
    .wo-table .wo-heads > * {{white-space: normal; padding: .5rem; line-height: 1.3;}} .wo-table .wo-heads > :not(:first-child) {{text-align: right;}} .wo-table .wo-heads {{padding: 0; align-items: end;}} .wo-table .wo-heads > :first-child {{padding-left: .3rem;}} .wo-table .wo-list li {{padding: 0 !important;}} .wo-table .wo-who {{padding: .55rem .3rem; align-self: center;}}
    .wo-cell {{display: grid; align-content: center; text-align: right; padding: .5rem; border-left: 1px solid {c['line']}; font-size: var(--table); white-space: nowrap;}} .wo-cell .wo-today {{font-size: var(--small);}} .wo-cell .wo-today span:first-child:not(:only-child) {{display: none;}} .wo-cell .wo-today span + span {{margin: 0; font-weight: 500;}} .wo-table .wo-open {{z-index: 0;}} .wo-table .wo-cell {{position: relative; pointer-events: none;}}
    @media (max-width: 899px) {{.wo-table .wo-side {{--cut: 0px; mask-image: linear-gradient(to left, transparent, #000 var(--cut));}} @supports (animation-timeline: scroll()) {{.wo-table .wo-side {{animation: sc-cut linear both; animation-timeline: scroll(self inline);}}}} .wo-table :is(.wo-heads, .wo-list) {{width: max-content; min-width: 100%;}} .wo-table :is(.wo-heads, .wo-list li) {{grid-template-columns: 11rem 6.6rem var(--cap) repeat(calc(var(--figures) - 1), 6.2rem) !important;}} .wo-table :is(.wo-heads > :first-child, .wo-who) {{position: sticky; left: 0; background: {c['surface']}; z-index: 1; align-self: stretch; justify-self: stretch; align-content: center;}} .wo-table .wo-open {{z-index: 0;}} .wo-table .wo-heads > * {{min-height: 3.2rem;}}}}
    @media (max-width: 640px) {{.wo-table :is(.wo-heads, .wo-list li) {{grid-template-columns: var(--who) var(--paid) var(--cap) 3.6rem repeat(calc(var(--figures) - 2), 4.6rem) !important; column-gap: 0;}} .wo-table .wo-heads {{margin: -.4rem 0 0 !important; font-size: var(--small);}} .wo-table .wo-heads > * {{display: block; padding: .4rem .45rem; min-width: 0;}} .wo-table .wo-heads > :first-child {{padding-left: 0;}} .wo-table .wo-list .wo-who {{grid-row: auto; padding: .5rem 0;}} .wo-table .wo-who .wo-name {{display: none;}} .wo-table .wo-cell {{padding: .5rem .4rem;}} .wo-table .wo-side {{margin-right: -1rem;}} .wo-table.long .wo-who {{grid-template-columns: minmax(0, 1fr);}} .wo-table.long img {{display: none;}} .wo-table .wo-cell :is(.wo-price, .wo-today) {{grid-column: 1; min-width: 0;}} .wo-table .wo-who > img {{grid-row: auto;}} .wo-table:not(.long) .wo-mark {{position: absolute; left: 1.55rem; top: .3rem; box-shadow: 0 0 0 2px {c['surface']};}} .st-key-block_own_warnings .ow-day {{display: none;}} .st-key-block_own_warnings .ow-short {{display: inline;}} .st-key-block_own_warnings .ow-line summary {{padding: .35rem 0;}} .st-key-block_own_warnings .ow-line summary small {{margin: 0; font-size: inherit;}}}}
    @media (max-width: 375px) {{.wo-heads, .wo-list li {{grid-template-columns: minmax(0, 1fr) 3.9rem auto !important; column-gap: .55rem;}} .wo-table :is(.wo-heads, .wo-list li) {{grid-template-columns: var(--who) var(--paid) var(--cap) 3.6rem repeat(calc(var(--figures) - 2), 4.6rem) !important; column-gap: 0;}} .wo-table .wo-heads {{column-gap: 0;}}}}
    @media (prefers-reduced-motion: reduce) {{.ql-sheet[open] {{animation: none;}}}}
    </style>""")


def series(prices, monthly, ticker, price, day):
    """(closes of the past year, closes of the months before them), with the newest price as the last one. A day before the first has None."""
    if ticker not in prices:
        return [], []
    closes = prices[ticker]
    values = [None if pd.isna(value) else float(f"{value:.6g}") for value in closes]
    if price > 0 and values and values[-1] and day > prices.index[-1] and abs(price / values[-1] - 1) > 5e-5:  # else the market has not opened yet
        values.append(float(f"{price:.6g}"))
    older = []
    if ticker in monthly:
        months = monthly[ticker]
        older = [None if pd.isna(value) else float(f"{value:.6g}") for value in months[months.index > day - pd.DateOffset(years=YEARS, days=16)]]
    return values, older


def starts(prices, country):
    """The day from which each range counts, {"1M": "2026-11-27", ...}, the same as in every table: see price_signals.measure."""
    market = data.load("funds").get(country.benchmark, pd.Series(dtype=float))
    days = prices.index[prices.index >= market.first_valid_index()] if market.notna().any() else prices.index
    return {name: f"{days[max(len(days) - 1 - count, 0)]:%Y-%m-%d}" for name, count in SPANS.items()}


def coming(table, tickers):
    """The next results of these companies as [(day, company, whether the day is a guess)], the nearest first, and the companies whose day isn't known."""
    rows = table.loc[tickers]
    known = rows["daysToResults"] >= 0  # a day that has passed says nothing about the next one
    dated = rows[known].sort_values("daysToResults", kind="stable")
    return [(pd.Timestamp(row.nextEarnings), short_name(row.company), str(row.nextEarningsIsEstimate) == "True") for row in dated.itertuples()], [short_name(name) for name in rows.loc[~known, "company"]]


def _named(names):
    """Nike, Visa and 3 more"""
    said = names[:MOST_UNDATED] + ([f"{len(names) - MOST_UNDATED} more"] if len(names) > MOST_UNDATED else [])
    return " and ".join(filter(None, [", ".join(said[:-1]), said[-1]]))


def summary(table, tickers):
    """Such as "7 stocks, 3 up and 4 down today. Biggest move: Nike −2.10%. S&P 500 −0.20%.", as HTML. A phone leaves the first part out."""
    moves = table.loc[tickers, "return1d"]
    up, down, count = int((moves > 0.00005).sum()), int((moves < -0.00005).sum()), len(tickers)
    most = moves.abs().idxmax() if up + down and count > 1 else None
    largest = "" if most is None else f'. Biggest move: {html.escape(short_name(table.loc[most, "company"]))} <b class="go-{"up" if moves[most] > 0 else "down"}"{live.move(most)}>{_signed(moves[most], "{:.2%}".format)}</b>'
    parts = [f"{number} {word}" for number, word in ((up, "up"), (down, "down")) if number]
    whole = f"{count} {'stock' if count == 1 else 'stocks'}"
    said = f"<span>{whole}, </span>{' and '.join(parts)} today{largest}" if parts else whole
    snapshot = today_view.latest()
    index = next((item for item in (snapshot or {}).get("indexes", ()) if item["symbol"] == country_choice.current().index and item.get("change") is not None), None)
    if not index:
        return said
    way = "flat" if abs(index["change"]) < 0.00005 else "up" if index["change"] > 0 else "down"
    return f'{said}. {html.escape(index["name"])} <b class="go-{way}"{live.move(index["symbol"])}>{_signed(index["change"], "{:.2%}".format)}</b>'


def _signed(value, write):
    return "" if pd.isna(value) else f'{"" if write(abs(value)).strip("0.%") == "" else "+" if value > 0 else chr(0x2212)}{write(abs(value))}'


def weight(text):
    """How much a line says, from 1 to 5. What isn't named in WEIGHTS, such as an insider's trade or an announcement, has 3."""
    return next((points for points, words in WEIGHTS if re.search(words, text)), 3)


def against_sector(tickers, names):
    """{name: {ticker: ("High", "Low" or "", the middle of its sector as text)}}, among companies of its sector of some size. High is above nine in ten of them, Low below nine in ten."""
    every, found = data.scan_table(), {}
    peers = every[every["marketCap"] > LARGE[country_choice.current().code][0]]
    for name in names:
        if name == "Market Cap":
            continue
        column, found[name] = scans.FIELDS[name].column, {}
        values = pd.to_numeric(peers[column], errors="coerce")
        middle = data.written(values.groupby(peers["sector"]).median().to_frame(column), name)
        for ticker in tickers:
            own, sector = pd.to_numeric(every.at[ticker, column], errors="coerce"), every.at[ticker, "sector"]
            others = values[peers["sector"] == sector].dropna()
            if pd.isna(own) or len(others) < FEWEST:
                continue
            word = "High" if (others < own).mean() >= .9 else "Low" if (others > own).mean() >= .9 and name != "Dividend Yield" else ""
            found[name][ticker] = word, middle[sector]
    return found


def draw(table, tickers, news, age, day, numbers=False, visit="", why={}):
    """numbers shows the key figures of each stock in columns, and the quick look over them. Otherwise it stands beside the list.
    table has the newest prices, news is every line about these stocks, the newest first, and age says from when the prices are. visit is what the browser calls the time of the last visit, or "" without one."""
    country, prices, monthly = country_choice.current(), data.load("prices"), data.load("monthly")
    write = lambda text: html.escape(str(text), quote=True)
    as_json = lambda value: write(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
    known, warnings = data.metrics(), data.load("warnings")
    figures = [name for name in FIGURES if name in known]
    columns = [name for name in COLUMNS if name in known] if numbers else figures
    texts = {name: data.written(table.loc[tickers], name) for name in {*figures, *columns}}
    compared = against_sector(tickers, texts)
    beside = lambda name, ticker: compared.get(name, {}).get(ticker, ("", ""))
    exact = functools.partial(countries.exact, country=country)
    days = [f"{when:%Y-%m-%d}" for when in prices.index] + ([f"{day:%Y-%m-%d}"] if day > prices.index[-1] else [])
    months = [f"{when:%Y-%m-%d}" for when in monthly.index if when > day - pd.DateOffset(years=YEARS, days=16)]
    values = {name: scans.in_units(table.loc[tickers], name) for name in columns} if numbers else {}
    rows = ""
    for ticker in tickers:
        row = table.loc[ticker]
        price, change = row["price"], row["return1d"]
        closes, older = series(prices, monthly, ticker, price, day)
        own = news[news["ticker"] == ticker]
        lines = [[line.text, when := f"{line.day:%Y-%m-%d}", weight(line.text), why.get((ticker, when, line.text), "")] for line in own.itertuples() if weight(line.text) >= LEAST][:LINES]
        options = own["text"].str.contains("unusual options")  # what happened at the company says more to most people than what others traded
        if (~options & (own["day"] > day - pd.Timedelta(days=FRESH))).any():
            own = own[~options]
        warned = warnings[warnings["ticker"] == ticker].head(1)
        market = "Nasdaq" if str(row["exchange"]).startswith("Nasdaq") else row["exchange"] if pd.notna(row["exchange"]) else ""
        about = {
            "ticker": countries.short(ticker), "name": name if (name := short_name(row["company"])) != countries.short(ticker) else portfolio_health.short_name(row["company"]), "market": market, "sector": row["sector"] if isinstance(row["sector"], str) else "", "closes": closes, "months": older,
            "figures": [[data.words(name), texts[name][ticker], data.words(blocks.explain(name)), *beside(name, ticker)] for name in figures],
            "news": [[line.text, f"{line.day:%B} {line.day.day}", line.url if isinstance(line.url, str) and line.url.startswith("https://www.sec.gov/") else ""] for line in own.head(NEWS).itertuples()],
        }
        if len(warned):
            given = warned.iloc[0]
            about["warning"] = [f"Told the SEC: {warning_odds.SIGNS[given.sign].name}", portfolio_health.day_text(given.filed), str(given.filed)[:10], warning_odds.SIGNS[given.sign].name]
        way = "flat" if pd.isna(change) or abs(change) < 0.00005 else "up" if change > 0 else "down"
        points = price - price / (1 + change)
        today = "" if pd.isna(change) or pd.isna(price) else (
            f'<span class="go-{way}"{live.move(ticker)}>{_signed(points, ("{:.0f}" if abs(points) >= 100 else "{:.2f}").format)}</span>'
            f'<span class="go-{way}"{live.move(ticker)}>{_signed(change, "{:.2%}".format)}</span>')
        rows += (
            f'<li data-stock="{write(ticker)}" data-about="{as_json(about)}" data-today="{0 if pd.isna(change) else change:.5f}" data-price="{0 if pd.isna(price) else price:.6g}"{f' data-values="{as_json([None if pd.isna(values[name][ticker]) else float(values[name][ticker]) for name in values])}"' if numbers else ""}>'
            f'<a class="wo-who" href="stock?stock={quote(ticker)}" target="_self"><span class="wo-tick"><b>{write(about["ticker"])}</b>{MARK if len(warned) and numbers else ""}</span><span class="wo-name">{write(about["name"])}</span></a>'
            + ("" if numbers else f'<div class="wo-month"><div class="wo-line"></div><span></span></div><div class="wo-news" data-lines="{as_json(lines)}"></div>')
            + ('<div class="wo-cell wo-paid">' if numbers else "") + f'<div class="wo-price">{"" if pd.isna(price) else f"<span{live.price(ticker)}>{write(exact(price))}</span>"}</div><div class="wo-today">{today}</div>{"</div>" if numbers else ""}{"".join(f'<div class="wo-cell">{write(texts[name][ticker])}{f"<small>{beside(name, ticker)[0]}</small>" if beside(name, ticker)[0] else ""}</div>' for name in values)}<a class="wo-chart" href="charts?symbol={quote(ticker)}" target="_self" hidden>Chart</a></li>'
        )
    dates, undated = coming(table, tickers)
    unsure = "" if not any(guess for *_, guess in dates) else "Dates are expected, not confirmed." if all(guess for *_, guess in dates) else "Dates with a star are expected, not confirmed."
    star = "*" if "star" in unsure else ""
    away = lambda left: "today" if left < 1 else "tomorrow" if left == 1 else f"in {left} days"
    soon = [f'<li><time>{when:%b} {when.day}{star if guess else ""}</time>{write(name)}<small>{away((when - day).days)}</small></li>' for when, name, guess in dates]
    first = COMING if len(soon) > COMING + 1 else len(soon)  # a line that opens one more would take as much room as that one
    soon = (f"<ul>{''.join(soon[:first])}</ul>" if soon else "") + (f'<details class="words"><summary>Show {len(soon) - first} More</summary><ul>{"".join(soon[first:])}</ul></details>' if soon[first:] else "")
    unsure = " ".join(filter(None, [f"No date yet for {_named(undated)}." if undated else "", unsure]))
    listed = quote(",".join(tickers[:10]), safe=",")
    both = f'<p class="wo-both"><a href="returns?hold={listed}" target="_self">Compare Returns</a><a href="compare?stocks={listed}" target="_self">Compare Side by Side</a></p>' if len(tickers) > 1 else ""
    if numbers:
        heads = '<span data-by="name">Stock</span><span data-by="price">Price</span>' + "".join(f'<span data-by="{at}">{write(data.words(name))}</span>' for at, name in enumerate(columns))
        st.html(f'<div class="wo wo-table{" long" if any(len(countries.short(ticker)) > 5 for ticker in tickers) else ""}" style="--figures: {len(columns)}; {"--cap: 4.6rem; --who: 5.8rem; --paid: 4.7rem; --money: 4rem" if country.code == "us" else "--cap: 7.4rem; --who: 6.4rem; --paid: 6rem; --money: 7.4rem"}" data-days="{as_json(days)}" data-months="{as_json(months)}" data-from="{as_json(starts(prices, country))}"><div class="wo-side"><div class="wo-heads">{heads}</div><ul class="wo-list">{rows}</ul></div></div>')
        st.caption(f"High and Low: above or below 9 in 10 companies of its sector that are worth over {LARGE[country.code][1]}. Neither is good or bad by itself.")
        blocks.metric_words(columns, "What the Columns Mean")
        visitor_tools.draw_look_script()
        return
    st.html(
        f'<div class="wo" data-days="{as_json(days)}" data-months="{as_json(months)}" data-from="{as_json(starts(prices, country))}" data-since="{write(visit)}" data-closed="{CLOSED[country.code]}"><div class="wo-side"><p class="wo-since"></p>'
        '<div class="wo-heads"><span data-by="name">Stock</span><span data-by="month">Past Month</span><span data-by="price">Price</span><span data-by="today">Today</span><span data-by="new">What\'s New</span></div>'
        f'<ul class="wo-list">{rows}</ul>{f"<div class=wo-soon><h3>Earnings Coming Up</h3>{soon}{f"<p>{write(unsure)}</p>" if unsure else ""}</div>" if soon or undated else ""}<p class="wo-age">{write(age)}</p>{both}</div>'
        '<section class="ql" aria-label="Quick Look"></section></div>')
    visitor_tools.draw_look_script()
