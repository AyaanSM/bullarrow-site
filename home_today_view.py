"""Draws the market on Home, headlines from other sites, and where to start.

home_today.py picks what is shown. On the Streamlit site the block draws itself again every half minute. On bullarrow.com
fast_site/live.py draws it with every new snapshot, fast_site/site.js puts the newer one into an open page, and
fast_site/prices.js renews the prices and lines every 15 seconds.
"""

import functools
import html
import json
from urllib.parse import quote

import pandas as pd
import streamlit as st

import backtest_view
import chart_tool
import coming
import company_map
import countries
import country_choice
import live_marks as live
import look
import market_board as board
import market_screen as screen
import market_risk_view
import risk_dials as dials
import market_today as market
import news_feed
import home_today as home
import home_stories
import investor_list
import screener_engine as screener
import story_record
import today_view as today
import tool_data as data
from settings import PRESETS, shown_name

NEWS = {"us": 3, "in": 3}  # headlines, last on the page
REDRAW_EVERY = 30  # seconds
INDEX_PAGE = {"us": "markets?part=US+Stocks", "in": "markets?part=Indian+Stocks"}  # has the details of each index
OF_FUTURE = {"ES=F": "^GSPC", "NQ=F": "^NDX", "YM=F": "^DJI"}
ALL_NEWS = "markets?view=Big+Movers&part=News"
escaped = functools.partial(html.escape, quote=True)


def styles(c):
    down = board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    return f"""{company_map.styles(c)}
.mk {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 14px;}}
.mk section {{display: grid; grid-template-columns: repeat(var(--markets), minmax(0, 1fr));}}
.mk section > a {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 0 1.3rem; align-items: center; padding: .7rem 1.1rem .6rem; text-decoration: none; color: {c["ink"]};}}
.mk section > a + a {{border-left: 1px solid {c["line"]};}}
.mk section > a:hover .n {{text-decoration: underline;}}
.mk :is(.n, .v, .m) {{grid-column: 1;}}
.mk .n {{font-weight: 500; color: {c["muted"]};}}
.mk .v {{font-size: var(--block-title); font-weight: 700; letter-spacing: -.01em; line-height: 1.3;}}
.mk .v span {{display: inline-block;}}
.mk .m {{font-weight: 600; white-space: nowrap;}} .mk .m > :is(.up, .down, .flat):last-child {{display: inline-block; padding: .05rem .45rem; border-radius: 6px; color: {c["on_tag"]}; background: {c["tag_flat"]};}} .mk .m > .up:last-child {{background: {c["tag_up"]};}} .mk .m > .down:last-child {{background: {c["tag_down"]};}} .mk .pts {{margin-right: .35rem;}}
.mk :is(.up, .mw-up) {{color: {c["up"]};}} .mk :is(.down, .mw-down) {{color: {down};}}
.mk .mw-line {{grid-column: 2; grid-row: 1 / 4; height: 3.4rem; position: relative;}}
.mk .mw-line :is(img, svg) {{position: absolute; inset: 0; width: 100%; height: 100%; display: block;}}
.mk footer {{display: flex; justify-content: space-between; gap: .1rem 1.4rem; border-top: 1px solid {c["line"]}; padding: .5rem 1.1rem; font-size: var(--small); line-height: 1.45; color: {c["muted"]};}}
.mk footer b {{font-weight: 600; color: {c["ink"]};}}
.mk .mw-on b {{color: {c["up"]};}}
.mk .mw-on b::before {{content: ""; display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: {c["up"]}; margin-right: .4rem;}}
.mk footer a {{padding: .7rem 0; margin: -.7rem 0; font-weight: 500; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}}
.go4 {{margin-top: 1.4rem;}}
.go4 .lists {{display: grid; grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 14px; overflow: hidden;}}
.go4 .lists > a {{padding: .7rem 1.1rem; text-decoration: none; font-size: var(--small); line-height: 1.4; color: {c["muted"]} !important;}}
.go4 .lists > a + a {{border-left: 1px solid {c["line"]};}}
.go4 b {{display: block; font-size: var(--text); font-weight: 600; color: {c["accent"]};}} /* as nothing else says that these are links */ .go4 a b {{text-decoration: underline {c["edge"]}; text-underline-offset: 3px;}} .go4 a:is(:hover, :focus-visible) b {{text-decoration-color: currentColor;}}
.mk .wide {{display: flex; align-items: center; gap: .7rem; border-top: 1px solid {c["line"]}; padding: .45rem 1.1rem; font-size: var(--small); font-weight: 600; line-height: 1.4; white-space: nowrap;}}
.mk .wide small {{font-size: inherit; font-weight: 400; color: {c["muted"]};}}
.mk .bar {{flex: 1; display: flex; gap: 2px; height: 6px;}} .mk .bar i {{background: {c["edge"]};}} .mk .bar i:first-child {{background: {c["up"]}; border-radius: 3px 0 0 3px;}} .mk .bar i:last-child {{background: {down}; border-radius: 0 3px 3px 0;}}
.card {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 14px; box-sizing: border-box; padding: .3rem 1.1rem !important;}}
.latest li {{border-top: 1px solid {c["line"]};}} .latest li:first-child {{border-top: 0;}}
.ways :is(.heads, li > :is(a, p)) {{display: grid; grid-template-columns: minmax(0, 1fr) 6rem 4.6rem; gap: .2rem .6rem; align-items: center;}}
.ways .note {{padding-top: .55rem; font-size: var(--small); color: {c["muted"]};}} .ways .heads {{padding: .4rem 0 .3rem; white-space: nowrap; font-size: var(--small); color: {c["muted"]};}} .ways :is(.heads span + span, strong, i) {{text-align: right; font-style: normal;}}
.ways li {{border-top: 1px solid {c["line"]};}} .ways li > :is(a, p) {{padding: .6rem 0; line-height: 1.35; text-decoration: none;}} .ways li strong {{font-weight: 600;}}
.ways li b {{display: block; font-size: var(--text); font-weight: 600; color: {c["accent"]};}} .ways .index b {{color: {c["ink"]};}} .ways .index {{background: {c["stripe2"]}; margin: 0 -1.1rem !important; padding: 0 1.1rem !important;}} .ways li small {{display: block; font-size: var(--small); color: {c["muted"]};}}
.ways .said {{border-top: 1px solid {c["line"]}; padding: .55rem 0 .5rem; font-size: var(--small); line-height: 1.4; color: {c["muted"]};}}
.st-key-landing .ways h3 {{margin: 1.1rem 0 .5rem; font-size: var(--block-title); font-weight: 700; letter-spacing: -.01em; line-height: 1.25; color: {c["ink"]};}}
{dials.styles(c)}
.risk .card {{padding: 0 !important; overflow: hidden;}} .risk .card a {{text-decoration: none; color: {c["ink"]};}} .risk .main {{display: grid; grid-template-columns: 11rem minmax(0, 1fr); gap: 1.4rem; align-items: center; padding: .9rem 1.1rem;}} .risk .main > div {{text-align: center; line-height: 1.35;}} .risk .card span {{color: {c["muted"]};}} .risk .main div span {{display: block; font-size: var(--small); margin-top: .3rem;}} .risk .card b {{font-weight: 600;}}
.risk ul {{margin: 0 !important; padding: 0 !important; list-style: none !important;}} .risk li {{display: flex; align-items: center; gap: .6rem; margin: 0 !important; padding: .5rem 0 !important; line-height: 1.3;}} .risk li + li {{border-top: 1px solid {c["line"]};}} .risk li span {{flex: 1; color: {c["ink"]} !important;}} .risk .others .rd-light {{width: .7rem; height: .7rem; margin-right: .4rem;}} .risk p em {{font-style: normal;}}
.risk .others {{display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid {c["line"]};}} .risk .others a {{padding: .55rem 1.1rem; line-height: 1.35;}} .risk .others a + a {{border-left: 1px solid {c["line"]};}} .risk .others span {{margin-right: .5rem;}} .risk .card a:is(:hover, :focus-visible) b {{text-decoration: underline; text-underline-offset: 3px;}}
.risk .card p {{border-top: 1px solid {c["line"]}; padding: .45rem 1.1rem; font-size: var(--small); line-height: 1.4; color: {c["muted"]};}}
.latest li {{padding: .65rem 0 !important; line-height: 1.35;}}
.next + .next {{margin-top: 1.5rem;}}
.next li + li {{border-top: 1px solid {c["line"]};}} .next li a {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .05rem 1rem; align-items: baseline; padding: .55rem 0; line-height: 1.35; text-decoration: none;}}
.next b {{font-weight: 500;}} .next li a:is(:hover, :focus-visible) b {{text-decoration: underline; text-underline-offset: 3px;}} .next :is(li span, small, p) {{color: {c["muted"]}; font-size: var(--small);}} .next li span {{white-space: nowrap;}}
.next small {{grid-column: 1 / -1;}} .next li small:is(.came *, .ours) {{color: {c["ink"]};}} .came .card > p {{border-top: 1px solid {c["line"]}; padding: .55rem 0; line-height: 1.4;}} .next .yours {{color: {c["accent"]}; font-weight: 600; font-style: normal;}}
.next .guess {{grid-column: 1 / -1; display: block; margin: .5rem 0 .2rem;}} .next .guess > b {{display: block; width: max-content; max-width: 100%; margin: 0 auto 0 clamp(0px, calc(var(--at) - 5rem), calc(100% - 11rem)); font-size: var(--block-title); font-weight: 700; letter-spacing: -.015em; color: {c["ink"]};}}
.guess .line {{position: relative; display: block; height: 1.9rem; margin: .15rem 0;}} .guess .line::before {{content: ""; position: absolute; inset: calc(50% - 1px) 0 auto; height: 3px; background: {c["line"]};}} .guess i {{position: absolute; top: 50%; transform: translateY(-50%);}}
.guess .likely {{height: 1rem; border-radius: 3px; background: {c["edge"]};}} .guess .dot {{width: 1.2rem; height: 1.2rem; margin-left: -.6rem; border-radius: 50%; background: {c["ink"]};}} .guess .last {{width: 3px; height: 1.9rem; background: {c["watch_mark"]};}}
.next .guess .ends {{display: flex; justify-content: space-between; gap: .2rem 1rem; flex-wrap: wrap; white-space: normal;}} .next .guess .ends span {{color: {c["ink"]};}} .next .guess .before::before {{content: ""; display: inline-block; width: 3px; height: .8rem; margin-right: .4rem; vertical-align: -1px; background: {c["watch_mark"]};}} .next .guess > small {{display: block; margin-top: .2rem;}}
.latest li p {{color: {c["muted"]}; font-size: var(--small); margin-top: .15rem !important;}}
.latest li > a {{font-weight: 500; text-decoration: none; text-wrap: pretty;}} .latest li > a:is(:hover, :focus-visible) {{text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 1000px) {{ .mk section > a {{padding: .65rem .9rem .55rem; gap: 0 .8rem;}} .mk .pts {{display: none;}} }}
@media (min-width: 821px) {{ /* half of the page's width */
  .mk section > a {{grid-template-columns: minmax(0, 1fr); padding: .6rem .9rem .5rem;}} .mk .mw-line {{grid-column: 1; grid-row: auto; height: 2.6rem; margin: .35rem 0 .1rem;}} .mk .pts {{display: none;}} .mk .v {{font-size: var(--text);}}
  .mk .wide {{flex-wrap: wrap; gap: .1rem .6rem; padding: .4rem .9rem;}} .mk .wide small {{flex-basis: 100%;}} .mk footer {{padding: .5rem .9rem;}}
}}
@media (max-width: 640px) {{
  .mk section > a {{padding: .55rem .7rem .5rem;}}
  .mk :is(.n, .m) {{font-size: var(--small);}} .mk .n small {{display: none;}} /* the line below says that these are futures */ .mk .v {{font-size: var(--text);}}
  .mk section > a {{grid-template-columns: minmax(0, 1fr);}} .mk .mw-line {{grid-column: 1; grid-row: auto; height: 2.5rem; margin: .3rem 0 .1rem;}} /* below the numbers */
  .go4 .lists {{grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-flow: row;}} .go4 .lists > a {{padding: .6rem .7rem;}} .go4 .lists > a:nth-child(3) {{border-left: 0;}} .go4 .lists > a:nth-child(n+3) {{border-top: 1px solid {c["line"]};}}
  .ways :is(.heads, li > :is(a, p)) {{grid-template-columns: minmax(0, 1fr) 5rem 4.1rem; gap: .2rem .6rem;}}
  .ways .lists {{grid-template-columns: repeat(3, minmax(0, 1fr));}} .ways .lists > a:nth-child(n) {{border-top: 0; padding: .6rem .5rem .6rem .7rem;}} .ways .lists b {{font-size: var(--small);}} .ways .lists > a:nth-child(3) {{border-left: 1px solid {c["line"]};}}
  .risk .main {{grid-template-columns: 7.6rem minmax(0, 1fr); gap: .9rem; padding: .7rem;}} .risk li {{font-size: var(--small); padding: .45rem 0 !important;}} .risk .others a {{padding: .5rem .7rem;}} .risk .others span {{display: block; font-size: var(--small);}} .risk .card p {{padding: .45rem .7rem;}}
  .latest li:nth-child(n+4) {{display: none;}} .latest li {{position: relative;}} .latest li > a::after {{content: ""; position: absolute; inset: 0;}} /* the whole row opens it */
  .mk .wide {{padding: .4rem .7rem; gap: .1rem .5rem; flex-wrap: wrap;}} .mk .wide small {{flex-basis: 100%;}}
  .mk footer a {{padding: .9rem 0; margin: -.9rem 0;}} .mk footer {{display: block; padding: .5rem .7rem;}} .mk footer p {{display: inline;}} .mk footer a {{margin-left: .4rem;}}
}}
"""


# ---------------------------------------------------------------- the market

def candles_html(row):
    """The day so far as candles, against the last close as a dashed line. fast_site/prices.js goes on with it by itself."""
    if len(row.line) < 2:
        return ""
    prices, minutes = [value for _, value in row.line], home.candle_minutes(row.length)
    low, high = min(*prices, row.before), max(*prices, row.before)
    at, (up, down) = lambda value: screen.place(value, low, high), (chart_tool.UP[False], chart_tool.DOWN[False])
    drawn = ""
    for start, first, top, bottom, last in home.candles(row.line, minutes):
        color, middle, body = up if last >= first else down, start + minutes / 2, minutes * .66
        drawn += (
            f'<path d="M{middle:g} {at(top):.2f}V{at(bottom):.2f}" stroke="{color}" stroke-width="1.25" vector-effect="non-scaling-stroke"/>'
            f'<rect x="{middle - body / 2:g}" y="{min(at(first), at(last)):.2f}" width="{body:g}" height="{max(abs(at(first) - at(last)), screen.TALL * .015):.2f}" fill="{color}"/>'
        )
    drawing = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {row.length:g} {screen.TALL}" preserveAspectRatio="none">'
        f'<path d="M0 {at(row.before):.2f}H{row.length:g}" stroke="{look.LIGHT["edge"]}" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>{drawn}</svg>'
    )
    about = escaped(json.dumps({"symbol": row.symbol, "points": row.line, "before": row.before, "opened": row.started, "edge": screen.EDGE, "tall": screen.TALL, "day": row.length, "candles": [minutes, up, down]}))
    return f'<span class="mw-line" data-line="{about}">{look.svg_image(drawing, "")}</span>'


def row_html(row, country):
    quote, places = {"price": row.price, "change": row.change, "points": row.points}, 2
    way, sign = board.direction(row.change), "−" if row.points < 0 else "+"
    figure = countries.grouped(row.price, places, country)
    points = f'{sign}{countries.grouped(abs(row.points), places, country)}'
    note = f" <small>{escaped(row.note)}</small>" if row.note else ""
    return (
        f'<a href="{escaped(INDEX_PAGE[country.code])}#index={OF_FUTURE.get(row.symbol, row.symbol).lstrip("^")}" target="_self"><span class="n">{escaped(row.name)}{note}</span><span class="v"><span{live.price(row.symbol)}>{figure}</span></span>'
        f'<span class="m"><span class="pts"><span class="{way}"{live.move(row.symbol)}>{points}</span> </span><span class="{way}"{live.move(row.symbol)}>{board.change_text("number", quote).replace("-", "−")}</span></span>{candles_html(row)}</a>'
    )


def status_html(snapshot, now, day=""):
    """How new the prices are, and after the close how the day went. home.js counts the minutes to the open, and prices.js the seconds since the last price."""
    country, state = market.country_of(snapshot), market.freshness(snapshot, now)
    if home.early_of(snapshot, now):
        opens = home.next_open(now, country)
        return f'<p class="opens" data-opens="{int(opens.timestamp())}"><b>Opens at {market.clock(opens)}.</b> Futures, 10 minutes late</p>'
    is_on = state["open"] and not state["late"]
    seconds = f' data-taken="{escaped(snapshot["taken"])}" data-open' if state["open"] and country is countries.US else ""
    return f'<p class="mw-fresh{" mw-on" if is_on else ""}"{seconds}><b>{state["label"]}.</b> <span>{escaped(day or state["detail"])}</span></p>'


def breadth_html(snapshot, now):
    """How many of the largest companies rise and fall, as one line. Nothing while the futures stand above it."""
    country = market.country_of(snapshot)
    if home.early_of(snapshot, now):
        return ""
    stocks = home_stories.based_at_home(data.load("stocks"), country.code)["ticker"]
    table = home.large(today.stocks_of(snapshot), country.code)
    counted = market.breadth(table[table.index.isin(stocks)])
    if counted["total"] < 50:
        return ""
    return (
        f'<p class="wide" title="The {counted["total"]} largest companies"><span class="up">{counted["up"]} up</span>'
        f'<span class="bar" aria-hidden="true"><i style="flex: {counted["up"]}"></i><i style="flex: {counted["flat"]}"></i><i style="flex: {counted["down"]}"></i></span><span class="down">{counted["down"]} down</span><small>of {counted["total"]} large {"US" if country is countries.US else "Indian"} companies, {pd.Timestamp(market.session_date(snapshot)):%b %-d}</small></p>')


def market_html(snapshot, now, day=""):
    rows, country = home.rows_of(snapshot, now), market.country_of(snapshot)
    if not rows:
        return ""
    return (
        f'<div class="mkt"><div class="top"><h2>The Market</h2><a href="markets" target="_self">All Markets</a></div><div class="mk"><section aria-label="The Market" style="--markets: {len(rows)}">{"".join(row_html(row, country) for row in rows)}</section>{breadth_html(snapshot, now)}'
        f'<footer>{status_html(snapshot, now, day)}</footer></div></div>'
    )


# ---------------------------------------------------------------- headlines

def few(items, most):
    """The headline of each subject that matters most, then others, and routine filings only where those are too few. fast_site/site.js picks the same ones."""
    is_routine = lambda item: item["kind"] == "filing" and item["weight"] < 3
    items = sorted(items, key=lambda item: (is_routine(item), -item["weight"], -item["time"]))
    first = [item for at, item in enumerate(items) if not is_routine(item) and item["label"] not in {one["label"] for one in items[:at]}]
    chosen = [*first, *(item for item in items if item not in first)][:most]
    return sorted(chosen, key=lambda item: -item["time"])


def range_html(found):
    """Our estimate of a report as a dot on its likely range, with last month's figure as a line."""
    values = [found[key][0] for key in ("low", "high", "estimate", "last") if key in found]
    low, high = min(values), max(values)
    at = lambda key: f"{4 + 92 * (found[key][0] - low) / (high - low or 1):.1f}%"  # noqa: E731
    last = f'<i class="last" style="left: {at("last")}"></i>' if "last" in found else ""
    before = f'<span class="before">Last time {escaped(found["last"][1])}</span>' if last else ""
    return (f'<span class="guess"><b style="--at: {at("estimate")}">We expect {escaped(found["estimate"][1])}</b><span class="line" aria-hidden="true"><i class="likely" style="left: {at("low")}; width: calc({at("high")} - {at("low")})"></i>{last}<i class="dot" style="left: {at("estimate")}"></i></span>'
            f'<span class="ends">{before}<span>Likely {escaped(found["low"][1])} to {escaped(found["high"][1])}</span></span><small>BullArrow estimate of {found["made"]}, not a promise</small></span>')


def _coming_html(line):
    outside = line["link"].startswith("http")
    ticker, logo = (f' data-{name}="{escaped(line["ticker"])}"' if line.get("ticker") else "" for name in ("ticker", "logo"))
    return (
        f'<li{ticker}><a data-plain href="{escaped(line["link"])}" {'target="_blank" rel="noopener noreferrer"' if outside else 'target="_self"'}><b{logo}>{escaped(line["what"])}</b><span>{escaped(line["when"])}</span>'
        f'{f"<small>{escaped(line['said'])}</small>" if line["said"] and not line.get("range") else ""}'
        f'{range_html(line["range"]) if line.get("range") else f'<small class="ours">{escaped(line["ours"])}</small>' if line.get("ours") else ""}</a></li>')


def next_html(snapshot, now):
    """What just came out, for a day, and then what comes next, so that a visitor knows when to come back. site.js adds the visitor's own stocks."""
    if not snapshot:
        return ""
    country, table = market.country_of(snapshot), market.stock_table(snapshot)
    ours = {"Fed Minutes": story_record.link_of(one) for one in story_record.current(country.code) if one["id"].endswith("fed-minutes") and now.timestamp() - one["added"] < 2 * 86400}
    lines, rest = coming.just_out(news_feed.out(), now, table.set_index("ticker")["marketCap"].to_dict(), stories=ours, own=data.load("own_quarters", countries.US)) if country is countries.US else ([], "")
    more = f'<p><a href="{escaped(coming.RESULTS)}" target="_self">{escaped(rest)}</a></p>' if rest else ""
    came = "".join(_coming_html(line | {"when": countries.stamp(line["time"], country)}) for line in lines)
    ahead = "".join(map(_coming_html, coming.ahead(snapshot, now, data.load("world_events", countries.US), data.load("estimates").set_index("ticker"), data.load("own_quarters", country) if country is countries.US else coming.NONE)))
    link = f'<a href="{escaped(coming.RESULTS)}" target="_self">Calendar</a>'
    out = f'<section class="next came"><div class="top"><h2>Just Out</h2></div><div class="card"><ul>{came}</ul>{more}</div></section>' if came else ""
    return f'<div class="dates">{out}<section class="next"><div class="top"><h2>Coming Up</h2>{link}</div><ul class="card">{ahead}</ul></section></div>' if ahead or came else ""


def news_html(items, country):
    """fast_site/site.js writes the same rows from /live/feed.json, which is newer than the page. One about a single company has its logo."""
    logo = lambda item: f' data-logo="{escaped(ticker)}"' if (ticker := news_feed.logo_of(item)) else ""
    rows = "".join(
        f'<li><a{logo(item)} href="{escaped(item["link"])}" target="_blank" rel="noopener noreferrer">{escaped(item["title"])}</a>'
        f'<p>{escaped(item["source"])}, <time data-at="{int(item["time"])}">{countries.stamp(item["time"], country)}</time></p></li>' for item in items)
    more = f'<a href="{escaped(ALL_NEWS)}" target="_self">All News</a>' if country is countries.US else ""
    return f'<section class="latest"><div class="top"><h2>Latest News</h2>{more}</div><ul class="card" data-most="{NEWS[country.code]}">{rows}</ul></section>' if rows else ""


# ---------------------------------------------------------------- the blocks

def _draw(key, inside, now):
    """fast_site/site.js puts the newer content of .now into an open page, where data-made is larger."""
    with st.container(key=key):
        st.html(f'<div class="now" data-made="{int(now.timestamp())}">{inside}</div>')


@st.fragment(run_every=REDRAW_EVERY)
def draw_market(tell):
    """tell(snapshot, now) says in a sentence how the day went, or nothing as long as it isn't over."""
    snapshot, now = today.latest(), today.now()
    if snapshot:
        _draw("home_market", market_html(snapshot, now, tell(snapshot, now)), now)


@st.fragment(run_every=REDRAW_EVERY)
def draw_map():
    """The largest companies as tiles, first on Home."""
    snapshot, now = today.latest(), today.now()
    if snapshot:
        _draw("home_map", company_map.home_html(market.stock_table(snapshot), data.load("stocks"), market.country_of(snapshot), market.session_date(snapshot), now), now)


@st.fragment(run_every=REDRAW_EVERY)
def draw_news():
    now, country = today.now(), country_choice.current()
    _draw("home_news", news_html(few(news_feed.pick(news_feed.current(country.code), now=now.timestamp(), country=country.code), NEWS[country.code]), country), now)


# ---------------------------------------------------------------- where to start

STRATEGIES = {  # one of each kind, however it did: strong companies, growing ones and cheap ones. What each buys, as its page says
    "Quality Leaders": "Most profitable companies",
    "Fast Growers": "Fastest-growing sales",
    "Deep Value": "Cheapest for their profits",
}


def risk_and_strategies_html():
    """Both as blocks of their own, for the new Home of the USA."""
    return risk_html() + strategies_html()


def strategies_html(others=""):
    """Three strategies with their rule, their result and their worst fall, in order with the S&P 500 between them."""
    metrics, markets = backtest_view.load_results()["metrics"], backtest_view.load_markets()
    index, percent = markets.iloc[0], lambda value, digits=0: f"{'−' if value < 0 else ''}{abs(value):.{digits}%}"
    ahead = int((metrics.loc[list(PRESETS), "last10"].round(3) > round(float(index["last10"]), 3)).sum())
    figures = lambda row: f'<strong>{percent(row["last10"], 1)}</strong><i>{percent(row["lastDrawdown"])}</i>'
    rows = [(metrics.at[name, "last10"], f'<li><a href="strategies?pick={quote(name)}" target="_self"><span><b>{escaped(shown_name(name))}</b><small>{escaped(rule)}</small></span>{figures(metrics.loc[name])}</a></li>') for name, rule in STRATEGIES.items()]
    rows.append((index["last10"], f'<li class="index"><p><span><b>S&amp;P 500</b><small>To compare</small></span>{figures(index)}</p></li>'))
    until = pd.Timestamp(index["until"])
    return (
        '<section class="go4 ways"><div class="top"><h2>Investing Strategies</h2><a href="strategies" target="_self">All Strategies</a></div><div class="card">'
        f'<p class="note">Tests on 10 years to {until:%b} {until.day} with trading costs, not real trades.</p><p class="heads"><span>What it buys</span><span>Return a year</span><span>Worst fall</span></p><ul>{"".join(row for _, row in sorted(rows, reverse=True))}</ul>'
        f'<p class="said">{ahead} of our {len(PRESETS)} strategies did better than the S&amp;P 500. Worst fall is from a high to the low after it.</p></div>'
        f'{f"""<h3>No Stock in Mind? Start Here</h3><div class="lists">{others}</div>""" if others else ""}</section>')


def risk_html():
    """The gauge of market risk with its signs as lights, and a line for the economy and companies. Each leads to its part of Risk Monitor."""
    view, found = market_risk_view, market_risk_view.counted()
    told = view.answers(found)
    if len(told) != 3:
        return ""
    answer, why, place = told[view.MARKET]
    zone = dict(dials.ZONES)
    lights = "".join(f'<li>{view.light(found, key)}<span>{html.escape(view.risk.SIGNS[key].name)}</span>{view.word(found, key)}</li>' for key in view.ordered(found, view.MARKET))
    others = "".join(f'<a href="{view.address(part)}" target="_self"><span>{view.NAMES[part]}</span><b><i class="rd-light rd-{zone[told[part][0]]}" aria-hidden="true"></i>{told[part][0]}</b></a>' for part in (view.ECONOMY, view.COMPANIES))
    return (f'<section class="risk"><div class="top"><h2>Risk Monitor</h2><a href="{view.PAGE}" target="_self">Open Risk Monitor</a></div><div class="card"><a class="main" href="{view.address(view.MARKET)}" target="_self"><div>{dials.gauge("Market Risk", answer, place)}<span>Market</span><b>{answer}</b></div>'
            f'<ul>{lights}</ul></a><div class="others">{others}</div><p>{why}. Not a forecast.</p></div></section>')


def draw_starts():
    """For somebody who has no stock in mind: our strategies, or where these aren't tested, four lists with how much is in each."""
    country, table = country_choice.current(), data.scan_table()
    matches = data.scan_matches().loc[screener.in_core(table)]  # those that the Screener looks through at first
    count = lambda key: int(matches[key].sum()) if key in matches else 0
    growers, payers, people = count("fast-growers"), count("covered-dividends"), len(investor_list.of_country(country.code))
    lists = [
        ("Fast Growers", "screener?scan=fast-growers", growers and f"{growers} stocks with sales and profit up 20% or more"),
        ("Top Investors", "top-investors", people and (f"Buffett and {people - 1} others" if country is countries.US else f"What {people} well-known investors own")),
        ("Dividends", "screener?scan=covered-dividends", payers and f"{payers} stocks that pay over 3% a year"),
        ("Big Movers", "markets?view=Big+Movers", "The biggest gains and falls of the day"),
    ]
    links = [f'<a href="{link}" target="_self"><b>{name}</b>{text}</a>' for name, link, text in lists if text]
    if country is countries.US:
        links = [link.replace("stocks that pay over 3% a year", "stocks pay over 3%").replace("The biggest gains and falls of the day", "Today’s gains and falls") for link in links]
        risk = risk_html()  # takes the place of the lists, which are all in the menu
        st.html(f'<div class="start">{risk}{strategies_html("" if risk else "".join(links[1:]))}</div>')  # one of the strategies buys fast growers
        return
    st.html(f'<section class="go4"><div class="top"><h2>No Stock in Mind? Start Here</h2></div><div class="lists">{"".join(links)}</div></section>')
