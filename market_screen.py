"""Overview, the first tab of the Markets page, for both countries: what the market did, its main indexes, a map of the largest companies and
what stood out, the past five years, how many stocks rose, the signals of every sector, what is new this week and what comes next.

Python writes the page with the prices of the last snapshot, about a minute old. On bullarrow.com fast_site/prices.js then renews
the main markets every 15 seconds in the USA and lights up those that changed.
"""

import contextlib
import html
from urllib.parse import quote, urlencode

import pandas as pd
import streamlit as st

import blocks
import chart_tool
import coming as dates
import company_map
import country_choice
import countries
import live_marks as live
import market_board as board
import market_groups
import market_history
import market_today as market
import movers_view
import pulse_view
import pulse_week_view as week
import research_view as research
import site_chart
import story_view
import today_view as today
import tool_data as data
import visitor_tools
import what_moves_view

VIEW = "Overview"
HEALTH = "Market Health"
HEALTH_PAGE = "/what-happens-next?part=market&show=health"
TALL = 100  # the height of the small drawings on Home, which are stretched to their box
EDGE = 5  # what stays free above and below their line
LITTLE = .005  # an index that moves less than this moved a little
MOST = .55  # from this share on, most stocks went one way
CHART_HEIGHT = 330
LATE = "Small Companies, the fear gauge and the 10-year rate are about 15 minutes late."  # measured on 2026-12-28 in trading hours
# The markets of the row, the first of which has the chart and the headline. The first four are the indexes of the table
ROW = {
    "us": (("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow 30"), ("^RUT", "Small Companies"), ("^VIX", "Fear Gauge"), ("^TNX", "10-Year Rate")),
    "in": (("^NSEI", "Nifty 50"), ("^BSESN", "Sensex"), ("NIFTYMIDCAP150.NS", "Midcap 150"), ("^CRSLDX", "Nifty 500"), ("^INDIAVIX", "Fear Gauge"), ("INR=X", "US Dollar")),
}
SECTORS = {"us": "sectors", "in": "in_sectors"}
PRICES, MOVERS, CALENDAR = "Prices", "Movers", "Calendar"  # other tabs
STOCKS = {"us": "US Stocks", "in": "Indian Stocks"}  # a part of Prices
ABOUT = {  # what a beginner has to know about each market of the row
    "^GSPC": "500 largest companies", "^IXIC": "Mostly technology", "^DJI": "30 famous companies", "^RUT": "2,000 smaller ones", "^VIX": "Up when people worry", "^TNX": "What US debt pays",
    "^NSEI": "50 largest companies", "^BSESN": "30 famous companies", "NIFTYMIDCAP150.NS": "Medium-sized ones", "^CRSLDX": "Nearly the whole market", "^INDIAVIX": "Up when people worry", "INR=X": "Rupees for one dollar",
}
PERIODS = {
    "1 Day": "day", "1 Month": "month", "3 Months": "quarter", "This Year": "year_to_date", "1 Year": "year",
    "3 Years, a Year": "years3", "5 Years, a Year": "years5", "10 Years, a Year": "years10",
}
SCALES = {"day": 1, "month": 3, "quarter": 5}  # how much larger a usual change is than that of a day, for the color of a return
YEARS = 8  # the same for a year and longer
NOTES = {
    "us": ("Prices only, without dividends.", "Measured with funds, payouts included."),
    "in": ("Prices only, without dividends.", "The exchange's own numbers, without dividends."),
}


def address(view, part=""):
    """Another tab of the page, or one of its parts."""
    return f"markets?{urlencode({'view': view} | ({'part': part} if part else {}))}"


def place(value, low, high):
    """How far down a small drawing a price is. fast_site/prices.js has the same sum."""
    return TALL / 2 if high <= low else EDGE + (high - value) / (high - low) * (TALL - 2 * EDGE)


def styles(colors):
    down = board.FALLING["light" if colors["surface"] == "#ffffff" else "dark"]
    return f"""<style>
    .st-key-overview {{gap: .75rem; font-variant-numeric: tabular-nums;}}
    .ov {{color: {colors["ink"]}; line-height: 1.4; font-variant-numeric: tabular-nums;}} .ov :is(h1, h2, h3, p, ul, li, dl, dd) {{margin: 0 !important; padding: 0; letter-spacing: -.01em;}} .ov ul {{list-style: none; padding: 0 !important;}}
    .ov h1 {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em;}} .ov h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3;}}
    .ov a {{color: inherit; text-decoration: none;}} .ov a:is(:hover, :focus-visible) {{color: {colors["accent"]}; text-decoration: underline; text-underline-offset: 3px;}}
    .ov small, .ov-note {{color: {colors["muted"]}; font-size: var(--small);}}
    .mw-fresh {{color: {colors["muted"]}; font-size: var(--text);}} .mw-fresh b {{font-weight: 600; color: {colors["ink"]};}}
    .mw-fresh::before {{content: ""; display: inline-block; width: .55rem; height: .55rem; border-radius: 50%; background: {colors["edge"]}; margin-right: .5rem;}} .mw-fresh.mw-on::before {{background: {colors["up"]};}} .mw-fresh.mw-on b {{color: {colors["up"]};}}
    .ov-card {{background: {colors["surface"]}; border: 1px solid {colors["line"]}; border-radius: 16px; padding: 1rem 1.1rem;}}
    .ov-up {{color: {colors["up"]};}} .ov-down {{color: {down};}} .ov-flat {{color: {colors["muted"]};}} .ov .ov-calm {{color: {colors["ink"]};}}
    .ov-row {{display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); padding: .85rem 0;}}
    .ov-row a {{display: block; padding: 0 1.1rem; border-left: 1px solid {colors["line"]}; min-width: 0;}} .ov-row a:first-child {{border-left: 0;}} .ov-row a:is(:hover, :focus-visible) {{text-decoration: none;}} .ov-row a:hover small {{text-decoration: underline;}}
    .ov-row small {{display: block; white-space: nowrap;}} .ov-row b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.25; letter-spacing: -.02em; color: {colors["ink"]};}} .ov-row i {{display: inline-block; font-style: normal; font-weight: 600; font-size: var(--text); margin-top: .15rem;}}
    .ov-row i:is(.ov-up, .ov-down, .ov-flat):not(.ov-calm) {{padding: .05rem .5rem; border-radius: 6px; color: {colors["on_tag"]};}} .ov-row i.ov-up:not(.ov-calm) {{background: {colors["tag_up"]};}} .ov-row i.ov-down:not(.ov-calm) {{background: {colors["tag_down"]};}} .ov-row i.ov-flat:not(.ov-calm) {{background: {colors["tag_flat"]};}}
    {company_map.styles(colors)} .ov .cm-top a {{font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}} .ov .cm-map a:is(:hover, :focus-visible) {{text-decoration: none;}}
    .ov td.heat, .ov td.heat span {{color: {colors["on_map"]};}} .ov td.heat {{font-weight: 600; border: 2px solid {colors["surface"]}; border-radius: 6px;}}
    .st-key-ov_middle [data-testid="stColumn"] > div {{height: 100%;}} .st-key-block_ov_chart {{padding: .7rem .9rem; border-radius: 16px;}} .st-key-block_ov_health {{padding: 1rem 1.1rem; border-radius: 16px;}}
    .ov-health h2 + ul {{margin-top: .2rem !important;}} .ov-health ul + h2 {{margin-top: 1rem !important;}}
    .ov .ov-pair {{display: flex; justify-content: space-between; margin-top: .5rem !important; font-size: var(--text);}} .ov-pair b {{font-weight: 700;}}
    .ov-share {{display: block; height: .55rem; border-radius: 9px; overflow: hidden; background: {down}; margin: .3rem 0 .6rem;}} .ov-share u {{display: block; height: 100%; background: {colors["up"]}; border-right: 2px solid {colors["surface"]};}}
    .ov-health li {{display: flex; justify-content: space-between; gap: 1rem; border-top: 1px solid {colors["line"]}; padding: .5rem 0 !important; font-size: var(--text);}} .ov-health li b {{font-weight: 600; white-space: nowrap;}} .ov-health .ov-note {{margin-top: .6rem !important;}} .ov-health .ov-of {{margin: -.3rem 0 .6rem !important;}}
    .ov-returns input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}}
    .ov-chips {{display: flex; flex-wrap: wrap; gap: .4rem; margin: .5rem 0 .3rem;}} .ov-chips label {{position: relative; white-space: nowrap; cursor: pointer; font-size: var(--text); font-weight: 500; border: 1px solid {colors["line"]}; border-radius: 99px; padding: .3rem .85rem;}}
    .ov-chips label:has(:checked) {{background: {colors["tint"]}; color: {colors["accent"]}; border-color: {colors["accent"]};}} .ov-chips label:has(:focus-visible) {{outline: 2px solid {colors["accent"]}; outline-offset: 2px;}}
    .ov-top {{display: flex; justify-content: space-between; align-items: flex-end; gap: .6rem 2rem;}} .ov .ov-lead {{font-size: var(--text); margin: .25rem 0 .2rem !important;}} .ov-top .share-it {{flex: none;}}
    .ov-row .ov-about {{margin-top: .25rem; overflow: hidden; text-overflow: ellipsis;}} .ov h3 {{font-size: var(--text); font-weight: 600; line-height: 1.3;}}
    .ov-two {{display: grid; grid-template-columns: minmax(0, 13fr) minmax(0, 7fr); gap: .75rem;}} .ov-two > :only-child {{grid-column: 1 / -1;}} .ov-two > div {{min-width: 0;}} .ov-out {{display: flex; flex-direction: column;}} .ov-out .ov-lines {{flex: 1; display: grid;}}
    .ov-lines {{margin-top: .4rem !important;}} .ov-lines li + li {{border-top: 1px solid {colors["line"]};}} .ov .ov-line {{display: grid; grid-template-columns: 2.4rem minmax(0, 1fr) auto; gap: .75rem; align-items: center; height: 100%; box-sizing: border-box; padding: .6rem 0; text-decoration: none;}}
    .ov-line:is(:hover, :focus-visible) .ov-what b {{text-decoration: underline; text-underline-offset: 3px;}} .ov-what b {{display: block; font-weight: 600; font-size: var(--text); color: {colors["ink"]};}} .ov-what small {{display: block; line-height: 1.35;}}
    .ov-line strong {{font-weight: 700; font-size: var(--block-title); white-space: nowrap; text-align: right;}} .ov-line strong small {{display: block; font-weight: 400;}} .ov-new .ov-line strong {{font-size: var(--text); font-weight: 600;}}
    .ov-icon {{font-family: "Material Symbols Rounded"; font-feature-settings: "liga"; font-size: var(--block-title); line-height: 1; width: 2.4rem; height: 2.4rem; display: grid; place-items: center; border-radius: 10px; background: {colors["tint"]}; color: {colors["ink"]}; overflow: hidden;}}
    .ov-logo {{line-height: 0;}} .ov-logo .logo {{width: 2.4rem; height: 2.4rem; margin: 0; border-radius: 10px;}} .ov-line:not(:has(.logo, .ov-icon)) {{grid-template-columns: minmax(0, 1fr) auto;}} .ov-line:not(:has(.logo, .ov-icon)) .ov-logo {{display: none;}}
    .ov .ov-more {{margin-top: .5rem !important;}} .ov .ov-more a, .ov .ov-button {{display: inline-block; font-weight: 500; font-size: var(--text); border: 1px solid {colors["edge"]}; border-radius: 99px; padding: .4rem .95rem; text-decoration: none;}} .ov :is(.ov-more a, .ov-button):hover {{background: {colors["tint"]};}}
    .ov input[type=radio] {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}} .ov-span {{display: none;}} .ov .ov-big {{font-size: var(--text); margin-top: .6rem !important;}} .ov-big b {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em;}}
    .ov-pairs span {{display: flex; justify-content: space-between; gap: 1rem; font-size: var(--text); padding: .15rem 0;}} .ov-pairs b {{font-weight: 600;}} .ov-rose h3 {{margin-top: 1rem !important;}} .ov .ov-when {{margin-top: .6rem !important;}}
    .ov-pulls li {{display: grid; grid-template-columns: 1.7rem minmax(0, 8rem) minmax(0, 1fr) 3rem; gap: .6rem; align-items: center; padding: .28rem 0; font-size: var(--table);}} .ov-pulls span:not(.ov-logo) {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .ov-pulls li b {{text-align: right; font-weight: 600;}}
    .ov-pulls .ov-logo .logo {{width: 1.6rem; height: 1.6rem; border-radius: 7px;}} .ov-pulls li:not(:has(.logo)) {{grid-template-columns: minmax(0, 9rem) minmax(0, 1fr) 3rem;}} .ov-pulls li:not(:has(.logo)) .ov-logo {{display: none;}} .ov-pulls small {{display: block;}}
    .ov-pulls u {{display: block; height: .7rem; width: var(--w); min-width: 2px; border-radius: 3px; background: {colors["mark"]};}} .ov-pulls .ov-rose {{background: {colors["up"]};}} .ov-pulls .ov-fell {{background: {down};}}
    .ov-three {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 2rem; margin-top: .7rem;}} .ov-new {{min-width: 0; display: flex; flex-direction: column;}} .ov-new .ov-lines {{flex: 1;}} .ov-pulse .ov-chips {{display: none;}}
    .ov-beside {{border-top: 1px solid {colors["line"]}; margin-top: 1rem; padding-top: 1rem;}} .ov-beside .ov-head {{flex-wrap: wrap; gap: .3rem 1rem;}} @media (min-width: 641px) and (max-width: 1100px) {{.ov-row b {{font-size: var(--block-title);}} .ov-row .ov-about {{white-space: normal;}}}} .ov-beside .ov-dates {{grid-template-columns: 1fr 1fr;}} .ov-beside ul {{list-style: none; margin: .5rem 0 0 !important; padding: 0;}} .ov-beside li {{margin: 0 !important; padding: 0;}} .ov-beside li + li {{border-top: 1px solid {colors["line"]};}} .ov-beside li a {{display: block; padding: .55rem 0; color: inherit; text-decoration: none; font-size: var(--text); line-height: 1.4;}} .ov-beside li a:hover {{text-decoration: underline;}}
    .ov-head {{display: flex; justify-content: space-between; align-items: center; gap: 1rem;}} .ov-dates {{display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: .8rem 1.4rem; margin-top: .7rem;}} .ov-dates > div {{border-left: 3px solid {colors["line"]}; padding-left: .8rem;}} .ov-dates b {{display: block; font-weight: 600; font-size: var(--text);}} .ov-dates small {{display: block;}}
    .ov-list {{display: none;}} {"".join(f'.ov-returns:has([value="{name}"]:checked) .ov-list-{name} {{display: block;}}' for name in ("indexes", "sectors"))}
    .ov-swipe {{overflow-x: auto; scrollbar-width: none;}} .ov table {{width: 100%; border-collapse: collapse; margin: 0; font-size: var(--table);}}
    .ov :is(td, th) {{border: 0; border-top: 1px solid {colors["line"]}; border-left: 1px solid {colors["line"]}; padding: .5rem .85rem; text-align: right; white-space: nowrap; font-weight: 500; line-height: 1.35;}}
    .ov thead th {{border-top: 0; font-size: var(--small); font-weight: 400; color: {colors["muted"]};}} .ov tr > th:first-child {{border-left: 0; padding-left: 0; text-align: left; color: {colors["ink"]};}} .ov-returns .ov-note {{margin-top: .5rem !important;}}
    @media (max-width: 900px) {{
      .st-key-ov_middle [data-testid="stHorizontalBlock"] {{flex-direction: column; gap: .75rem;}} .st-key-ov_middle [data-testid="stColumn"] {{width: 100%; flex: 1 1 auto;}}
      .ov-two, .ov-three {{grid-template-columns: minmax(0, 1fr);}} .ov-pulse .ov-chips {{display: flex; margin-top: .6rem;}} .ov-new {{display: none;}}
      .ov-swipe {{-webkit-mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent);}} .ov :is(td, thead th):last-child {{padding-right: 2.2rem;}}
      .ov tr > th:first-child {{position: sticky; left: 0; z-index: 1; background: {colors["surface"]}; min-width: 6.6rem; max-width: 7.6rem; white-space: normal;}}
    }}
    @media (max-width: 640px) {{
      .ov-row {{grid-template-columns: repeat(3, minmax(0, 1fr)); row-gap: .9rem;}} .ov-row a {{padding: 0 .3rem 0 .75rem;}} .ov-row a:nth-child(4) {{border-left: 0;}} .ov-row b {{font-size: var(--block-title);}} .ov-row i {{font-size: var(--table);}}
      .ov-card {{padding: .9rem .85rem;}} .ov-card.ov-row {{padding: .85rem 0;}} .st-key-block_ov_chart {{padding: .6rem;}} .st-key-block_ov_health {{padding: .9rem .85rem;}} .ov-chips label {{padding: .65rem .8rem;}} .ov-top {{align-items: flex-start;}} .ov-row .ov-about {{white-space: normal; line-height: 1.25; letter-spacing: -.01em;}}
    }}
    </style>"""


# ---------------------------------------------------------------- words

def headline(change, counts, is_open):
    """What the market did, in a few words. It says so when most stocks went the other way."""
    up, moved = counts["up"], max(counts["up"] + counts["down"], 1)
    if abs(change) < market.LITTLE_CHANGED:
        return "The Market Is Almost Flat" if is_open else "The Market Barely Moved"
    rose = change > 0
    first = f"The Market Is {'Up' if rose else 'Down'}" if is_open else f"The Market {'Rose' if rose else 'Fell'}"
    if (moved - up if rose else up) / moved >= MOST:
        return f"{first}, Most Stocks {'Are Down' if rose else 'Are Up'}" if is_open else f"{first}, Most Stocks {'Fell' if rose else 'Rose'}"
    return f"{first}{' a Little' if abs(change) < LITTLE else ''}"


def minus(text):
    return text.replace("-", "−")


def move_html(symbol, kind, row, tag="i", alone=False, digits=2):
    """Today's change. The fear gauge and interest rates have no color, because their rise is neither good nor bad."""
    way = board.direction_of(kind, row)
    text = board.change_text(kind, row) + (" points" if kind == "yield" else "") if digits == 2 else returns_text(row["change"])
    return f'<{tag} class="ov-{way}{" ov-calm" if market_groups.is_calm(symbol) else ""}"{live.move(symbol, alone)}>{minus(text)}</{tag}>'


def returns_text(change):
    return "0.0%" if abs(change) < .0005 else f"{change:+.1%}"


# ---------------------------------------------------------------- the blocks

def head_html(snapshot, title, second, lead, state, note, shared=""):
    """title is what the market did, second what else moved a lot, and lead how many stocks took part."""
    is_on = state["open"] and not state["late"]
    taken = f' data-taken="{html.escape(snapshot["taken"])}"' if snapshot else ""
    live_on = " data-open" if state["open"] and country_choice.current() is countries.US else ""
    return (
        f'<div class="ov ov-top"><div><h1 class="page-title">{title}{f". {second}" if second else ""}.</h1>{f"""<p class="ov-lead">{lead}</p>""" if lead else ""}'
        f'<p class="mw-fresh{" mw-on" if is_on else ""}"{taken}{live_on}><b>{state["label"]}.</b> <span>{html.escape(state["detail"])}</span></p>{f"<small>{note}</small>" if note else ""}</div>{shared}</div>'
    )


def row_html(prices, country):
    cells = ""
    for symbol, name in ROW[country.code]:
        row = prices.get(symbol)
        if not row or row.get("price") is None or row.get("change") is None:
            continue
        kind = {"^TNX": "yield"}.get(symbol, "number")
        text = f"{row['price']:.2f}%" if kind == "yield" else f"{'₹' if symbol == 'INR=X' else ''}{countries.grouped(row['price'], 2, country)}"
        to = address(PRICES, "Currencies") if symbol == "INR=X" and country is countries.US else f"{address(PRICES)}#index={html.escape(symbol.strip('^'))}"
        cells += f'<a href="{to}" target="_self"><small>{html.escape(name)}</small><b><span{live.price(symbol)}>{text}</span></b>{move_html(symbol, kind, row)}<small class="ov-about">{ABOUT[symbol]}</small></a>'
    return f'<div class="ov"><section class="ov-card ov-row" aria-label="Main Markets">{cells}</section></div>' if cells else ""


# ---------------------------------------------------------------- the headline

CALM_MOVE = .02  # a move of oil, gold or Bitcoin from which the headline names it


def second_headline(moving):
    """What else moved a lot that day, as a short sentence, or "". moving comes from what_moves.moving."""
    for one in moving:
        if one.part < 1 or one.name in ("S&P 500", "Nifty 50"):
            continue
        name = "Interest Rates" if one.points else f"The {one.name}" if one.name in ("Dollar", "Fear Gauge") else one.name
        return f"{name} {'Jumped' if one.move > 0 else 'Fell Sharply'}"
    return ""


def moving_now(snapshot):
    """(what each thing did in the newest session, whether the market is open). Nothing between two days."""
    place = what_moves_view.place()
    if not snapshot or not market.is_open(snapshot, today.now()) and snapshot["state"] == "REGULAR":
        return [], False
    since = pd.Timestamp(market.session_date(snapshot)).tz_localize(country_choice.current().zone).timestamp()
    return what_moves_view.what_moves.moving(snapshot.get("board") or {}, place.events, since), market.is_open(snapshot, today.now())


def taking_part(day, words, is_open):
    """How many stocks went along, out of 100."""
    if not day:
        return ""
    fell = day["index"] < 0
    count = day["total"] - day["up"] if fell else day["up"]
    who = f"stocks in the {words['name']}" if words["stock"].startswith("of") else "Indian stocks"
    return f"{round(100 * count / day['total'])} of 100 {who} {('are down' if is_open else 'fell') if fell else ('are up' if is_open else 'rose')}."


# ---------------------------------------------------------------- what stood out

STOOD_OUT = 5
ICONS = {"Rates": "percent", "Oil": "oil_barrel", "Gold": "diamond", "Bitcoin": "currency_bitcoin", "Copper": "cable", "Dollar": "attach_money", "Fear Gauge": "speed"}
LEAST_WORTH = {"us": 2e9, "in": 2000 * countries.CRORE}


def line_html(to, picture, name, text, number, way="", outside=""):
    """One line: a picture, what it is, a few words and its move. outside is a link inside of the words."""
    return (f'<li><a class="ov-line" href="{html.escape(to, quote=True)}" target="_self" data-plain>{picture}<span class="ov-what"><b>{name}</b><small>{text}</small></span>'
            f'<strong class="{f"ov-{way}" if way else ""}">{number}</strong></a></li>')


def icon_html(name):
    return f'<span class="ov-icon" aria-hidden="true">{ICONS.get(name, "public")}</span>'


def logo_html(ticker):
    return f'<span class="ov-logo" data-logo="{html.escape(ticker, quote=True)}"></span>'


def events_out(snapshot, moving):
    """Lines for what made a big move that stocks usually follow, with how many of the list did so again."""
    found, lines = what_moves_view.load(), []
    for one in moving:
        event = what_moves_view.place().events.get(one.key)
        if one.part < 1 or event is None or one.name in ("S&P 500", "Nifty 50"):
            continue
        about = (found or {"events": {}})["events"].get(one.key)
        text = f"A big move for it: it counts from {what_moves_view.limit_text(event)}."
        if about and snapshot and about["last"] == f"{market.session_date(snapshot):%Y-%m-%d}":
            text = what_moves_view.again_text(found, one.key) or text
        number = f"{one.move:+.2f}".replace("-", "−") + "<small>points</small>" if one.points else research.percent(one.move, 1)
        lines.append(line_html(f"{address(what_moves_view.VIEW)}#event={one.key}", icon_html(one.name), {"Rates": "10-Year Rate"}.get(one.name, one.name), text, number, "" if one.points or one.name == "Fear Gauge" else "up" if one.move > 0 else "down"))
    return lines


def movers_out(snapshot, country, count):
    """Lines for the stocks whose day was the most unusual for them, with what we found beside the move."""
    table = movers_view.with_usual(movers_view.listed(snapshot), data.load("prices"), market.session_date(snapshot))
    top = movers_view.ranked(table[table["marketCap"].ge(LEAST_WORTH[country.code])], movers_view.UNUSUAL, count)
    notes = research.notes_on(top.index, market.session_date(snapshot)) if len(top) else {}
    lines = []
    for row in top.itertuples():
        said = [f"{row.times:.0f} times its usual day."]
        if pd.notna(row.best) and row.change > max(row.best, 0):
            said = ["Its best day in a year."]
        elif pd.notna(row.worst) and row.change < min(row.worst, 0):
            said = ["Its worst day in a year."]
        filed = next((note for note in notes.get(row.Index, "").split(", ") if note.startswith("Filed: ")), "")
        said.append(f"{filed.replace('Filed: ', 'It told the SEC about: ')}. That may not be the reason." if filed else "")
        lines.append(line_html(f"stock?stock={quote(row.Index)}", logo_html(row.Index), html.escape(research.short_name(row.company)), html.escape(" ".join(filter(None, said))), research.percent(row.change, 1), "up" if row.change > 0 else "down"))
    return lines


def stood_out_html(snapshot, moving, country):
    first = events_out(snapshot, moving)[:2]
    lines = first + movers_out(snapshot, country, STOOD_OUT - len(first))
    return f'<h2>What Stood Out</h2><ul class="ov-lines">{"".join(lines)}</ul><p class="ov-more"><a href="{address(MOVERS)}" target="_self">See All Movers</a></p>' if lines else ""


# ---------------------------------------------------------------- how many stocks rose

def rose_html(surfaces, table, country, is_open=False):
    """How many stocks rose over four times, the index beside the same with every stock counted equally, and what moved the index the most."""
    if not surfaces:
        return ""
    words, parts = research.INDEXES[country.code], ""
    for number, (name, part) in enumerate(surfaces.items()):
        share, tone = part["up"] / part["total"], lambda value: "flat" if abs(value) < .0005 else "up" if value > 0 else "down"
        live_day = name == "Day" and is_open
        out = f'<p class="ov-big"><b>{part["up"]:,}</b> of {part["total"]:,} {"stocks" if country is countries.US else "Indian stocks"} {"are up" if live_day else "rose"}</p><i class="ov-share" aria-hidden="true"><u style="width: {share:.1%}"></u></i>'
        out += (f'<p class="ov-pairs"><span>{words["name"]} <b class="ov-{tone(part["index"])}">{research.percent(part["index"], 1)}</b></span>'
                f'<span>{"Every Stock Counted the Same" if words["equal"] else "The Middle Stock"} <b class="ov-{tone(part["other"])}">{research.percent(part["other"], 1)}</b></span></p>')
        points = part.get("points")
        if points is not None and len(points) and country is countries.US:
            digits, most, fell = 1 if abs(points.iloc[0]) >= .5 else 2, points.abs().max(), points.iloc[0] < 0
            rows = "".join(
                f'<li>{logo_html(ticker)}<span>{html.escape(research.short_name(table["company"].get(ticker, ticker)))}</span><u class="ov-{"fell" if value < 0 else "rose"}" style="--w: {abs(value) / most:.0%}"></u>'
                f'<b>{"−" if value < 0 else "+"}{abs(value):.{digits}f}</b></li>' for ticker, value in points.items())
            out += f'<h3>What {"Pulled It Down" if fell else "Lifted It"} the Most</h3><p class="ov-note">Points of its {abs(part["index"]):.1%} {"fall" if part["index"] < 0 else "rise"}, our estimate</p><ul class="ov-pulls">{rows}</ul>'
        else:
            rows = "".join(f'<li class="ov-wide"><span>{html.escape(size)}<small>Middle stock {research.percent(middle, 1)}</small></span><u class="ov-calmer" style="--w: {up:.0%}"></u><b>{up:.0%}</b></li>' for size, _, up, middle in part["sizes"])
            out += f'<h3>How Many Rose, by Company Size</h3><ul class="ov-pulls">{rows}</ul>' if rows else ""
        out += f'<p class="ov-note ov-when">{"So far on" if live_day else "On" if part["days"] == 1 else "From " + research.day_name(part["since"]) + " to"} {research.day_name(part["until"])}.</p>'
        parts += f'<div class="ov-span ov-span-{number}">{out}</div>'
    picks = "".join(research.radio("rose", name, not number, name) for number, name in enumerate(surfaces))
    shown = "".join(f'.ov-rose:has([name="rs-rose"][value="{name}"]:checked) .ov-span-{number} {{display: block;}}' for number, name in enumerate(surfaces))
    return f'<style>{shown}</style><div class="ov ov-rose"><h2>How Many Stocks {"Are Up" if is_open else "Rose"}?</h2><div class="ov-chips" role="radiogroup" aria-label="Period">{picks}</div>{parts}</div>'


# ---------------------------------------------------------------- new this week

NEWS_ROWS = 3


def pulse_html(country):
    """The week's warnings, purchases by insiders and mergers, three of each, with the way to all of them."""
    if not country.filings:
        return ""
    day, found, names = pulse_view.this_day(), pulse_view.events(), pulse_view.names()
    name = lambda ticker: html.escape(research.short_name(names.get(ticker, countries.short(ticker))))
    row = lambda ticker, text, end="": (f'<li><a class="ov-line" href="stock?stock={quote(ticker)}" target="_self" data-plain>{logo_html(ticker)}<span class="ov-what"><b>{name(ticker)}</b><small>{text}</small></span>{f"<strong>{end}</strong>" if end else ""}</a></li>')
    groups, lately = [], week.warned_lately(day)
    if lately:
        warned, counted, _, _ = lately
        said = lambda one: f"{week.KIND[one.sign]}." + (f" After this warning, {week.next_view.in_100(counted.loc[one.sign, 'rate']).lower()} went bankrupt in two years" if week.next_view.enough(counted.loc[one.sign]) else "")
        rows = "".join(row(one.ticker, html.escape(said(one))) for one in warned.drop_duplicates("sign").head(NEWS_ROWS).itertuples())
        groups.append(("Warnings", f"{len(warned)} {'Company' if len(warned) == 1 else 'Companies'} Gave the SEC a Warning", "Most companies with such a warning did not go bankrupt", rows, movers_view.WARNINGS))
    bought = pulse_view.pulse.largest_buys(found.get("insiders"), day)
    if len(bought):
        rows = "".join(row(one.ticker, html.escape(one.who if one.people == 1 else f"{one.people} insiders"), countries.money(one.value)) for one in bought.head(NEWS_ROWS).itertuples())
        groups.append(("Insiders", "Insiders Bought the Most Here", "Directors, bosses and large owners. A purchase alone says little", rows, movers_view.INSIDERS))
    deals = pulse_view.pulse.deals([found.get(key) for key in ("stakes", "mergers")], day)
    if len(deals):
        rows = "".join(row(one.tickers[0], html.escape(one.text), week.day_text(one.day)) for one in deals.head(NEWS_ROWS).itertuples())
        groups.append(("Mergers", "Mergers and Large Stakes", "The largest companies first", rows, movers_view.DEALS))
    if not groups:
        return ""
    picks = "".join(research.radio("pulse", key, not number, key) for number, (key, *_) in enumerate(groups))
    shown = "".join(f'.ov-pulse:has([name="rs-pulse"][value="{key}"]:checked) .ov-new-{number} {{display: block;}}' for number, (key, *_) in enumerate(groups))
    blocks_ = "".join(f'<div class="ov-new ov-new-{number}"><h3>{title}</h3><p class="ov-note">{about}</p><ul class="ov-lines">{rows}</ul><p class="ov-more"><a href="{address(MOVERS)}#new={quote(to)}" target="_self">See All in Movers</a></p></div>' for number, (_, title, about, rows, to) in enumerate(groups))
    return f'<style>@media (max-width: 900px) {{{shown}}}</style><div class="ov ov-card ov-pulse"><h2>Market Pulse: New This Week</h2><div class="ov-chips" role="radiogroup" aria-label="What Is New">{picks}</div><div class="ov-three">{blocks_}</div></div>'


# ---------------------------------------------------------------- what comes next

NEXT = 4


def next_html(snapshot, table, country, listed=False):
    """The next economic reports that we have an estimate for, and the next large companies, soonest first, in a row or, if listed, below each other."""
    now, found = today.now(), []
    local = lambda moment: countries.local(pd.Timestamp(moment), country)
    events = [event for event in (market.coming_events(snapshot, now) if snapshot.get("events") else []) if pd.Timestamp(event["time"]) > now]
    told = [event for event in events if dates.estimates_view.before(event["name"], event["time"]) is not None]
    for event in (told or events)[:2]:
        ours = dates.estimates_view.before(event["name"], event["time"])
        said = f"We expect {dates._in_text(dates.reports_view.figure(event['name'], ours['estimate']))}" if ours is not None else f"At {market.clock(local(event['time']))}"
        found.append((local(event["time"]).tz_localize(None).normalize(), event["name"].split(":")[0].replace(" (CPI)", "").replace(" (PPI)", ""), said))
    due, estimates = dates.due(table, now, country, 21), data.load("estimates")
    estimates = estimates.set_index("ticker") if len(estimates) else estimates
    for day, rows in list(due.groupby("day", sort=True))[:2]:
        first = rows.sort_values("marketCap", ascending=False).iloc[0]
        known = dates.expected_figures(first["ticker"], first["day"], estimates, country) if len(estimates) else []
        more = len(rows) - 1
        found.append((pd.Timestamp(day).tz_localize(None).normalize(), f"{research.short_name(first['company'])}{f' and {more} More' if more else ''}", f"Analysts expect {known[0][1]} a share" if known and known[0][0] == dates.PROFIT else "Results"))
    if not found:
        return ""
    cells = "".join(f'<div><small>{day:%a, %b} {day.day}</small><b>{html.escape(name)}</b><small>{html.escape(said)}</small></div>' for day, name, said in sorted(found, key=lambda one: one[0])[:NEXT])
    return f'<div class="ov {"ov-beside" if listed else "ov-card"} ov-next"><div class="ov-head"><h2>Coming Next</h2><a class="ov-button" href="{address(CALENDAR)}" target="_self">Open the Calendar</a></div><div class="ov-dates">{cells}</div></div>'


# ---------------------------------------------------------------- longer returns, a part of Prices

def returns_table(markets, prices, zone):
    """One row per (symbol, name) with its changes up to the newest price, and the newest day of any of them."""
    rows, newest = "", None
    for symbol, name in markets:
        now = prices.get(symbol)
        day = pd.Timestamp(now["time"], unit="s", tz="UTC").tz_convert(zone).tz_localize(None).normalize() if now and now.get("time") else None
        found = market_history.key_figures(data.load_bars(symbol), now if day is not None else None, day)
        if not found:
            continue
        newest = max(newest or found["until"], found["until"])
        cells = ""
        for period in PERIODS.values():
            change = now["change"] if period == "day" and now else found[period]
            if change is None:
                cells += '<td class="ov-flat">n/a</td>'
                continue
            kind, style = company_map.heat(change, SCALES.get(period, YEARS))
            if period == "day":
                cells += f'<td class="{kind}" style="{style}">{move_html(symbol, "number", {"change": change}, "span", True, 1)}</td>'
            else:
                cells += f'<td class="{kind}" style="{style}">{minus(returns_text(change))}</td>'
        rows += f'<tr><th scope="row">{html.escape(name)}</th>{cells}</tr>'
    head = "".join(f'<th scope="col">{name}</th>' for name in PERIODS)
    return f'<div class="ov-swipe"><table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>' if rows else "", newest


def returns_html(prices, country):
    chips = lists = ""
    groups = (("indexes", "Indexes", ROW[country.code][:4]), ("sectors", "Sectors", [(one.symbol, one.name) for one in market_groups.markets(SECTORS[country.code])]))
    for (key, title, markets), note in zip(groups, NOTES[country.code]):
        table, until = returns_table(markets, prices, country.zone)
        if table:
            chips += f'<label><input type="radio" name="ov-returns" value="{key}"{"" if chips else " checked"}>{title}</label>'
            lists += f'<div class="ov-list ov-list-{key}">{table}<p class="ov-note">{note} Through {research.day_name(until)}.</p></div>'
    return f'<div class="ov ov-card ov-returns"><h2>Returns</h2><div class="ov-chips" role="radiogroup" aria-label="Returns of">{chips}</div>{lists}</div>' if chips else ""


# ---------------------------------------------------------------- the page

@st.fragment
def others_html(stories):
    """What the other indexes did in the same five years, each with a link to its chart."""
    rows = "".join(f'<li><a href="{address("Prices")}#index={quote(symbol)}" target="_self">{html.escape(story["head"])}</a></li>' for symbol, story in stories.items() if symbol != next(iter(stories)))
    return f'<div class="ov ov-beside"><h2>The Other Indexes in Five Years</h2><ul>{rows}</ul></div>' if rows else ""


def draw_chart(index, colors, stories):
    """The stories of the four large indexes, and on a second tab any market that the visitor picks in the chart, which changes nothing else on the page. India has the second alone."""
    with st.container(key="story_box") if stories else contextlib.nullcontext():
        if stories:
            dark = site_chart._dark(colors)
            story_view.draw_style(colors, dark)
            story_view.draw_index(next(iter(stories.values())))
        with st.container(key="chart_of_markets"):
            draw_all_markets(index, colors)
    if stories:
        story_view.draw_script()


def draw_all_markets(index, colors):
    """The chart of any market, with all its tools."""
    choices = site_chart.market_choices()
    listed = {symbol for group in choices.values() for symbol in group}
    picked = st.session_state.get("ov_picked")
    drawn = site_chart.stock(
        picked if picked in listed else index, colors, "ov_chart", change=lambda symbol: st.session_state.update(ov_picked=symbol), height=CHART_HEIGHT, store="market", start={"range": "6M", "indicators": []},
        choices=choices, search=False, desk=True, grow=True, moves=True, alone=True, quotes=site_chart.market_prices(sorted(listed)),
    )
    if not drawn:
        st.caption("There are no past prices for this one yet.")


def draw(colors, prices, table, day):
    """prices is {symbol: its newest price}, table has each stock's change, and day is the day of both without a snapshot."""
    country, snapshot = country_choice.current(), today.latest()
    st.html(styles(colors))
    research.draw_styles(colors)
    if snapshot:
        state = market.freshness(snapshot, today.now())
        day = market.session_date(snapshot)
    else:
        state = {"label": "Market Closed", "detail": f"Closing prices of {day:%B} {day.day}, {day.year}.", "open": False, "late": False}
        day = pd.Timestamp(day).date()
    index, words = ROW[country.code][0][0], research.INDEXES[country.code]
    change = prices[index]["change"] if index in prices else table["change"].median()
    found, known = research.measured(), data.scan_table()
    newest, _, is_open = research.day_now(found, table if snapshot else None, snapshot, country, known, words) if found["surfaces"] else (None, "", False)
    surfaces = found["surfaces"] | ({"Day": newest} if newest else {})
    moving, _ = moving_now(snapshot)
    lead = " ".join(filter(None, (taking_part(newest, words, is_open), research.rare_text(index, change) if index in prices else "")))
    with st.container(key="overview"), st.container(key="research"):
        if snapshot and (new := research.morning_html(snapshot, found, known, country)):
            st.html(new)
        rows = [(name, research.percent(prices[symbol]["change"], 2), round(prices[symbol]["change"], 5)) for symbol, name in ROW[country.code][:4] if symbol in prices]
        title = headline(change, market.breadth(table), state["open"])
        st.html(head_html(snapshot, title, second_headline(moving), lead, state, LATE if state["open"] and country is countries.US else "", research.share("move", "The Market in Numbers", title, {"type": "bars", "rows": rows}, f"{state['detail']} {lead}".strip())))
        st.html(row_html(prices, country))
        if snapshot:
            out = stood_out_html(snapshot, moving, country)
            st.html(f'<div class="ov ov-two"><div class="ov-card">{company_map.market_html(table, data.load("stocks"), country, day, today.now(), chart_tool.UP[False], chart_tool.DOWN[False], longer(known), (prices[index]["price"], change) if index in prices else None, not state["open"])}</div>{f"""<div class="ov-card ov-out">{out}</div>""" if out else ""}</div>')
        stories = data.index_stories() if country is countries.US else {}  # a tall chart, so the dates and the other indexes fill the place beside it
        ahead = next_html(snapshot, market.stock_table(snapshot), country, bool(stories)) if snapshot else ""
        with st.container(key="ov_middle"):
            left, right = st.columns([13, 7], gap="small")
            with left, blocks.block("ov_chart", fill=True):
                draw_chart(index, colors, stories)
            with right, blocks.block("ov_health", fill=True):
                st.html(rose_html(surfaces, known, country, is_open) or '<p class="ov-note">These counts need past prices.</p>')
                if stories:
                    st.html(ahead + others_html(stories))
        if len(found["rows"]):
            st.html(research.sectors_html(found, known, data.core_table(), country, sector_days(table)))
        if country is not countries.US and (warned := research.warnings_html(found, known, country)):
            st.html(f'<div class="rs-cards">{warned}</div>')
        if new := pulse_html(country):
            st.html(new)
        if ahead and not stories:
            st.html(ahead)
    with st.expander("How This Page Works"):
        st.markdown(METHOD[country.code])
        st.markdown(research.METHOD[country.code])
    visitor_tools.draw_script()
    visitor_tools.draw_day_script()
    if snapshot:
        today.watch_for_news(snapshot["taken"])


def longer(table):
    """{the map's other periods: each stock's change over it}."""
    return {name: table[column] for name, column in (("Month", "return1m"), ("3 Months", "return3m"), ("Year", "return1y")) if column in table}


def sector_days(table):
    """What the middle stock of each sector did in the newest session."""
    return table.groupby("sector")["change"].median() if "sector" in table else pd.Series(dtype=float)


def draw_us(colors):
    snapshot, table = today.latest(), data.scan_table()
    prices = dict((snapshot or {}).get("board") or {})
    for symbol, _ in ROW["us"]:
        if symbol not in prices and (past := market_history.changes(symbol)):
            closes = data.load_bars(symbol)["close"].dropna()
            prices[symbol] = {"price": past["price"], "change": past["day"], "points": float(closes.iloc[-1] - closes.iloc[-2])}
    draw(colors, prices, market.stock_table(snapshot) if snapshot else table.assign(change=table["return1d"]), data.load("prices").index.max())


METHOD = {
    "us": """
- **What Stood Out** starts with things whose move was large enough to count on What Moves What. Then come the companies worth $2 billion or more whose move was the most unusual for them. An SEC filing beside a move doesn't have to be its reason.
- **How Many Stocks Rose** counts the stocks of the S&P 500. Every stock counted the same is a fund that holds the same amount of each.
- **On bullarrow.com the main markets are renewed about every 15 seconds** while the New York Stock Exchange is open, and stocks about once a minute. Elsewhere all of them are renewed about once a minute.
- **Some prices reach us late.** Yahoo Finance gives interest rates, the small companies index and the fear gauge about 15 minutes late.
- **The fear gauge and interest rates have no green or red**, because a rise is neither good nor bad by itself.

Prices are for information only. Don't trade on them.
""",
    "in": """
- **Prices are usually one to two minutes old** while the exchange is open, from 9:15 AM to 3:30 PM Indian time. Yahoo Finance promises them only within 15 minutes.
- **The fear gauge has no green or red**, because a rise is neither good nor bad by itself.
- **What Stood Out** has the companies worth ₹2,000 crore or more whose move was the most unusual for them.

Prices are for information only. Don't trade on them.
""",
}
