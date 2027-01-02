"""The map of the largest companies: a tile for each, as large as the company, with its logo and the color of today's price change.

Home shows it low, and Markets high and with Play the Day, which colors the tiles as the day went, from 15-minute prices. The tiles
have two places each, one for phones and one for wider screens, so nothing is worked out in the browser. What fits into a tile
is up to its styles. fast_site/prices.js colors the tiles again with newer prices, and visitor_tools/day.js plays the day.

heat() and heat_styles() are for any other box that is colored by a change, such as a cell of the returns.
"""

import html
import json
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

import pandas as pd
import streamlit as st

import countries
import home_stories
import live_marks as live
import look
import market_board as board
import price_bars
import small_candles
import smart_money
import tool_data as data

FULL, DEEPEST = .02, .05  # a change that gets the whole color, and one that gets the darkest
STEP = pd.Timedelta(minutes=15)  # of the prices that Play the Day has
FEWEST = 10  # with fewer companies there is no map


class Size(NamedTuple):
    """How many companies a map has, and its box in pixels at a usual width of the page, once for phones and once for wider screens."""
    phone: tuple
    wide: tuple


SMALL, LARGE = Size((13, 366, 225), (32, 1120, 270)), Size((24, 366, 440), (56, 1160, 500))
OWN = Size((13, 326, 200), (32, 1120, 200))
TODAY = "Day"
SCALES = {"Month": 3, "3 Months": 5, "Year": 8}  # how much larger a usual change is over a longer time, for its color
LEAST = .02  # the share of a map that a visitor's smallest stock still gets, or nobody could press it


# ---------------------------------------------------------------- the colors

def heat(change, scale=1):
    """The classes and the style of a box for a change of today. A longer time is divided by scale. prices.js has the same sums."""
    size, way = abs(change) / scale, board.direction(change)
    near = 0 if way == "flat" else min(1, .35 + .65 * size / FULL)
    far = max(0, min(1, (size - FULL) / (DEEPEST - FULL)))
    return f"heat heat-{way}", f"--near: {near:.0%}; --far: {far:.0%}"


def heat_styles(c):
    return f"""
.heat {{background: color-mix(in srgb, color-mix(in srgb, var(--deep) var(--far), var(--full)) var(--near), {c["map_flat"]}); color: {c["on_map"]};}}
.heat, .heat-up {{--full: {c["map_up"]}; --deep: {c["map_up_deep"]};}} .heat-down {{--full: {c["map_down"]}; --deep: {c["map_down_deep"]};}}
"""


def styles(c):
    return f"""{heat_styles(c)}
.cm {{--map-flat: {c["map_flat"]}; --map-up: {c["map_up"]}; --map-up-deep: {c["map_up_deep"]}; --map-down: {c["map_down"]}; --map-down-deep: {c["map_down_deep"]};}}
.cm-map {{position: relative; height: var(--phone); border-radius: 12px; overflow: hidden;}}
.cm-map a {{position: absolute; left: var(--x); top: var(--y); width: var(--w); height: var(--h); box-sizing: border-box; border: 1px solid {c["surface"]}; container-type: size; overflow: hidden; text-decoration: none; transition: background-color .35s;}}
.cm-map a:nth-child(n+{SMALL.phone[0] + 1}) {{display: none;}} .cm-large .cm-map a:nth-child(-n+{LARGE.phone[0]}) {{display: block;}}
.cm-in {{height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .3rem; line-height: 1.15; text-align: center;}}
.cm-map .cm-in > * {{color: {c["on_map"]} !important; max-width: 100%; white-space: nowrap;}}
.cm-map .cm-in .logo {{width: min(4.4rem, 62cqmin); height: min(4.4rem, 62cqmin); margin: 0; border: 0; border-radius: 22%;}} .cm-logo:has(.logo) + .cm-ticker, .cm-logo:empty {{display: none;}} .cm-logo {{line-height: 0;}}
.cm-ticker {{font-weight: 700; font-size: var(--small);}} .cm-in :is(.cm-name, .cm-change, .cm-then) {{display: none;}} .cm-name {{font-size: var(--small); font-weight: 500; overflow: hidden; text-overflow: ellipsis;}}
.cm-change, .cm-then {{font-weight: 700; font-size: var(--small);}}
.cm-over {{display: none; position: absolute; inset: 0;}} .cm-over, .cm-long {{pointer-events: none;}} .cm-in {{position: relative;}} .cm-long {{display: none; font-weight: 700; font-size: var(--small);}}
.cm-large:has([name="rs-map"][value="Month"]:checked) .cm-over-1 {{display: block;}} .cm-large:has([name="rs-map"][value="Month"]:checked) .cm-long::after {{content: attr(data-1);}}
.cm-large:has([name="rs-map"][value="3 Months"]:checked) .cm-over-2 {{display: block;}} .cm-large:has([name="rs-map"][value="3 Months"]:checked) .cm-long::after {{content: attr(data-2);}}
.cm-large:has([name="rs-map"][value="Year"]:checked) .cm-over-3 {{display: block;}} .cm-large:has([name="rs-map"][value="Year"]:checked) .cm-long::after {{content: attr(data-3);}}
.cm-large:has([name="rs-map"]:checked:not([value="Day"])) :is(.cm-play, .cm-day, .cm-in .cm-change, .cm-in .cm-then) {{display: none !important;}}
.cm-picks {{display: flex; flex-wrap: wrap; gap: .35rem;}} .cm-picks input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0;}}
.cm-picks label {{display: inline-flex; align-items: center; min-height: 2.1rem; padding: 0 .8rem; border: 1px solid {c["edge"]}; border-radius: 99px; font-size: var(--small); font-weight: 500; cursor: pointer;}} .cm-picks label:has(:checked) {{background: {c["ink"]}; border-color: {c["ink"]}; color: {c["surface"]};}} .cm-picks label:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
@container (min-width: 50px) and (min-height: 58px) {{.cm-large:has([name="rs-map"]:checked:not([value="Day"])) .cm-long {{display: block;}} .cm-map .cm-in .logo {{width: min(4.4rem, 44cqmin); height: min(4.4rem, 44cqmin);}} .cm-in .cm-change {{display: block;}} .cm-playing .cm-in .cm-change {{display: none;}} .cm-playing .cm-in .cm-then {{display: block;}}}}
@container (min-width: 84px) and (min-height: 104px) {{.cm-in .cm-name {{display: block;}}}}
@container (min-width: 120px) and (min-height: 120px) {{.cm-change, .cm-then, .cm-long {{font-size: var(--block-title);}} .cm-name {{font-size: var(--text);}}}}
.cm-map a:focus-visible {{outline: 3px solid {c["ink"]}; outline-offset: -4px; z-index: 1;}} .cm-map a:hover .cm-in {{background: rgba(0, 0, 0, .16);}}
.cm-said {{margin: .1rem 0 .7rem; font-size: var(--text); line-height: 1.5;}} .cm-said b {{font-weight: 600;}} .cm-said b.up {{color: {c["up"]};}} .cm-said b.down {{color: {board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]};}}
.cm .cm-note {{margin: .55rem 0 0 !important; color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}}
.cm-top {{display: flex; justify-content: space-between; align-items: baseline; gap: .2rem 1rem; margin-bottom: .6rem;}}
.cm-play {{display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: .2rem 1.1rem; align-items: center; margin-bottom: .7rem;}}
.cm-play button {{font: inherit; font-weight: 600; min-height: 2.75rem; min-width: 8.6rem; padding: 0 1.1rem; border: 0; border-radius: 10px; background: {c["accent"]}; color: {c["on_accent"]}; cursor: pointer;}} .cm-play button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.cm-track {{position: relative; height: 3.2rem;}} .cm-track img {{position: absolute; inset: 0; width: 100%; height: 100%;}} .cm-track::after {{content: ""; position: absolute; inset: 0 0 0 calc(var(--at, 1) * 100%); background: {c["surface"]}; opacity: .8;}}
.cm-track input {{position: absolute; z-index: 1; inset: 0; width: 100%; height: 100%; margin: 0; background: none; appearance: none; -webkit-appearance: none; cursor: ew-resize;}}
.cm-track input::-webkit-slider-thumb {{-webkit-appearance: none; width: 4px; height: 3.2rem; border-radius: 2px; background: {c["ink"]};}} .cm-track input::-moz-range-thumb {{width: 4px; height: 3.2rem; border: 0; border-radius: 2px; background: {c["ink"]};}} .cm-track input:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.cm-now {{text-align: right; line-height: 1.3; min-width: 8.5rem; font-variant-numeric: tabular-nums;}} .cm-now b {{display: block; font-weight: 700;}} .cm-now i {{font-style: normal;}} .cm-now span {{color: {c["muted"]}; font-size: var(--small);}}
@media (min-width: 641px) {{
  .cm-map {{height: var(--wide);}} .cm-map a {{left: var(--X); top: var(--Y); width: var(--W); height: var(--H);}} .cm-map a:nth-child(n) {{display: block;}}
}}
@media (max-width: 640px) {{.cm-large .cm-top {{flex-wrap: wrap;}} .cm-picks label {{min-height: 2.5rem;}} .cm-play {{grid-template-columns: auto minmax(0, 1fr);}} .cm-track {{grid-column: 1 / -1; grid-row: 2;}}}}
@media (prefers-reduced-motion: reduce) {{.cm-map a {{transition: none;}}}}
"""


# ---------------------------------------------------------------- the companies

def largest(table, stocks, code, most):
    """The largest companies of this country that traded, largest first. table is that of market_today.stock_table()."""
    ours = table[table.index.isin(home_stories.based_at_home(stocks, code)["ticker"]) & table["marketCap"].gt(0) & table["change"].notna()]
    return ours.nlargest(most, "marketCap")


def places(sizes, most, width, height):
    """(left, top, width, height) of the first ones in percent of the map."""
    return [(100 * x / width, 100 * y / height, 100 * w / width, 100 * h / height) for x, y, w, h in smart_money.tiles(sizes[:most], width, height)]


def percent(change):
    return "0.0%" if abs(change) < .0005 else f"{'−' if change < 0 else '+'}{abs(change):.1%}"


def map_html(rows, size, then=False, longer=None):
    """The tiles of these companies, largest first. With then each has room for its change at another time of the day.
    Where rows has a column linked, only those that have a page here open one. longer is {period: each stock's change over it}."""
    periods = [(number, SCALES.get(name, 1), changes) for number, (name, changes) in enumerate((longer or {}).items(), 1)]
    sizes = rows["marketCap"].tolist()
    phone, wide = places(sizes, *size.phone), places(sizes, *size.wide)
    out = ""
    for at, row in enumerate(rows.itertuples()):
        kind, style = heat(row.change)
        spots = "".join(f"{name}: {value:.2f}%; " for names, found in (("xywh", phone), ("XYWH", wide)) if at < len(found) for name, value in zip((f"--{letter}" for letter in names), found[at]))
        name = html.escape(home_stories.short_name(row.company), quote=True)
        over, said = "", ""
        for number, scale, changes in periods:
            change = changes.get(row.Index)
            way, color = heat(change, scale) if pd.notna(change) else ("heat heat-flat", "--near: 0%; --far: 0%")
            over += f'<i class="cm-over cm-over-{number} {way}" style="{color}"></i>'
            said += f' data-{number}="{percent(change) if pd.notna(change) else "–"}"'
        long = f'<span class="cm-long"{said}></span>' if said else ""
        out += (
            f'<a class="{kind}" data-plain{f' href="stock?stock={quote(row.Index)}" target="_self"' if getattr(row, "linked", True) else ""} title="{name}" aria-label="{name}" style="{spots}{style}">{over}<span class="cm-in"><span class="cm-logo" data-logo="{html.escape(row.Index, quote=True)}"></span>'
            f'<b class="cm-ticker">{html.escape(row.Index.removesuffix(".NS").removesuffix(".BO"))}</b><span class="cm-name">{name}</span><span class="cm-change cm-{board.direction(row.change)}"{live.move(row.Index, True)}>{percent(row.change)}</span>{'<span class="cm-then"></span>' if then else ""}{long}</span></a>')
    return f'<div class="cm-map" style="--phone: {size.phone[2]}px; --wide: {size.wide[2]}px">{out}</div>'


def spoken_day(session, now, country):
    """today, or the day of the week."""
    return "Today" if countries.local(now, country).date() == session else f"on {session:%A}"


def home_html(table, stocks, country, session, now):
    """The low map on Home."""
    rows = largest(table, stocks, country.code, SMALL.wide[0])
    if len(rows) < FEWEST:
        return ""
    return (
        f'<section class="cm cm-small"><div class="top"><h2>Largest Stocks {spoken_day(session, now, country)}</h2><a href="markets#map" target="_self">Full Map</a></div>'
        f'{map_html(rows, SMALL)}</section>')


def own_html(rows, title="", said="", note=""):
    """The low map of a visitor's own stocks. rows is as in map_html, and marketCap may also be the money in each."""
    rows = rows[rows["change"].notna() & rows["marketCap"].gt(0)].nlargest(OWN.wide[0], "marketCap")
    if len(rows) < 2:
        return ""
    rows = rows.assign(marketCap=rows["marketCap"].clip(lower=rows["marketCap"].sum() * LEAST))
    head = f'<h2 class="block-title">{html.escape(title)}</h2>' if title else ""
    return (
        f'<section class="cm cm-small cm-own">{head}{f'<p class="cm-said">{said}</p>' if said else ""}{map_html(rows, OWN)}'
        f'{f'<p class="cm-note">{html.escape(note)}</p>' if note else ""}</section>')


def market_html(table, stocks, country, session, now, up, down, longer=None, index=None, ended=False):
    """The high map on Markets, with Play the Day where there are 15-minute prices. longer is {another period: each stock's change over it}. index and ended: see day_of."""
    rows = largest(table, stocks, country.code, LARGE.wide[0])
    if len(rows) < FEWEST:
        return ""
    day = day_of(rows, country, session, index, ended)
    note = " Play the Day uses 15-minute prices." if day else ""
    picks = f'<div class="cm-picks" role="radiogroup" aria-label="Period">{"".join(f"""<label><input type="radio" name="rs-map" value="{name}"{" checked" if name == TODAY else ""}>{name}</label>""" for name in (TODAY, *longer))}</div>' if longer else ""
    return (
        f'<section class="cm cm-large" id="map"><div class="cm-top"><h2>Largest {country.people} Companies<span class="cm-day"> {spoken_day(session, now, country)}</span></h2>{picks}</div>'
        f'{play_html(day, country.index_name, up, down)}{map_html(rows, LARGE, then=bool(day), longer=longer)}'
        f'<p class="cm-note">A larger tile is a larger company. Green rose and red fell, and the stronger the color, the larger the move. Press one to see the company.{note}</p></section>')


# ---------------------------------------------------------------- how the day went

@st.cache_data(show_spinner=False, max_entries=4)
def _closes(path, modified, tickers, zone):
    """15-minute closes by the time at which each ended, a column per ticker, for the newest day that the index has and the one before."""
    packed = pd.read_parquet(path, columns=["ticker", "date", "close"], filters=[("ticker", "in", list(tickers))])
    packed["close"] = packed.groupby("ticker")["close"].cumsum() * price_bars.UNIT
    table = packed.pivot(index="date", columns="ticker", values="close").sort_index()
    table.index = table.index.tz_convert(zone) + STEP
    days = pd.Index(table.index.date)
    return table[days.isin(sorted(set(days))[-2:])]


def day_of(rows, country, session, index=None, ended=False):
    """The newest day of which there are 15-minute prices: {day, same, times, steps, index, before}, or None.
    A step is each company's change since the close before, in hundredths of a percent, in the order of rows. same is whether that is the day of rows.
    index is the newest (price, change) of the index. After the day has ended, the last step has the official closes: in India these are averages of the last
    half hour, which the last 15-minute price can miss by enough to turn a fall into a rise."""
    path = data._file(price_bars.LOCAL_INTRADAY if country is countries.US else price_bars.of_country(price_bars.LOCAL_INTRADAY, country.folder))
    if not path or not len(rows):
        return None
    try:
        table = _closes(str(path), Path(path).stat().st_mtime_ns, (country.index, *rows.index), country.zone)
    except (OSError, ValueError, KeyError):
        return None
    if country.index not in table or table.empty:
        return None
    days = pd.Index(table.index.date)
    last, first = days[-1], days[0]
    today, before = table[days == last], table[days == first].ffill().iloc[-1]
    today = today[today[country.index].notna()]
    if first == last or len(today) < 8 or last > session:
        return None
    today = today.reindex(columns=[country.index, *rows.index]).ffill()
    before = before.reindex(today.columns)
    if last == session:
        before.update(rows["price"] / (1 + rows["change"]))  # the exact close before
        if index:
            before[country.index] = index[0] / (1 + index[1])
        if ended:
            today.loc[today.index[-1], rows.index] = rows["price"]
            if index:
                today.loc[today.index[-1], country.index] = index[0]
    changes = (today / before - 1).fillna(0)[list(rows.index)]
    prices = today[country.index]
    if prices.isna().any() or pd.isna(before[country.index]):
        return None
    return {
        "day": last, "same": last == session, "times": [f"{time:%-I:%M %p}" for time in today.index], "steps": (changes * 1e4).round().astype(int).to_numpy().tolist(),
        "index": prices.round(2).tolist(), "before": round(float(before[country.index]), 2),
    }


def play_html(day, name, up, down):
    """The button, the index of that day as candles with a slider over them, and the time that the map shows."""
    if not day:
        return ""
    said = f"{day['day']:%A}"
    last = day["index"][-1]
    drawing = small_candles.stretched([day["before"], *day["index"]], up, down, wide=1000, tall=100, most=len(day["index"]))
    about = html.escape(json.dumps({"day": said, "short": f"{day["day"]:%a}", "same": day["same"], "times": day["times"], "steps": day["steps"], "index": day["index"], "before": day["before"]}, separators=(",", ":")), quote=True)
    button = "Play the Day" if day["same"] else f"Play {said}"
    return (
        f'<div class="cm-play" data-day="{about}"><button type="button" data-says="{button}">{button}</button>'
        f'<div class="cm-track">{look.svg_image(drawing, "")}<input type="range" min="0" max="{len(day["times"]) - 1}" value="{len(day["times"]) - 1}" aria-label="Time of the Day" aria-valuetext="{said}, {day["times"][-1]}"></div>'
        f'<p class="cm-now"><b>{f"{day["day"]:%a} {day["times"][-1]}" if day["same"] else said}</b><span>{html.escape(name)} <i>{f"{last / day["before"] - 1:+.2%}".replace("-", "−")}</i></span></p></div>')
