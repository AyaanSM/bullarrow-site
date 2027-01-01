"""What has to happen for an option contract, drawn on its share's own chart. No Streamlit, no network, no file access.

    needs(row)                              how far the share has to go, and the price it has to pass
    draw(row, closes)                       the picture as HTML, or nothing if the share's prices are missing

The candles run up to the newest day. From the day of the trades on, three areas say how a buyer who holds the contract to its end does at
each share price. No line leads there, because it would look like a forecast. Prices are to scale. The days before the trades and
those after them each are, too.
"""

import html
import math
from typing import NamedTuple

import pandas as pd

import chart_tool
import look
import small_candles

CALL = "Call"
SHORTEST, LONGEST = 30, 365  # days of candles
AHEAD = 1.2  # as many days of candles for each day that is left
ROOM = .24  # of the prices' range stays free beyond the two prices of the contract, for their labels
WIDE, TALL, EDGE = 600, 200, 4
LEAST, MOST = 42, 64  # percent of the width for the days before the trades
APART = 21  # percent of the height between two labels
NAMED = 13  # percent of the height that an area needs for its name
THIN = 5  # and the narrow one between the two prices, whose name says the most
SPLIT = .05  # a close this far from the price saved with the trades means that the share was split since, so the strike no longer fits


class Needs(NamedTuple):
    even: float  # the share price at which a buyer has the money back on the last day
    move: float  # how far the share has to go there from its price on the day of the trades


def needs(row):
    even = row.strike + row.price if row.kind == CALL else max(row.strike - row.price, 0)
    return Needs(even, even / row.share - 1)


def dollars(price):
    return f"${price:,.2f}".removesuffix(".00")


def rounded(price):
    """A price without cents where they no longer matter: $1,184, but $111.60."""
    return f"${price:,.0f}" if price >= 1000 else dollars(price)


def day_name(day, year=True):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}" + (f", {day.year}" if year else "")


def closes_for(closes, row, day):
    """The share's closes that belong in the picture, or None. closes has a day for each price."""
    if closes is None:
        return None
    day, ends = pd.Timestamp(day), pd.Timestamp(row.ends)
    closes = closes.dropna()
    closes = closes[(closes.index <= ends) & (closes.index >= day - pd.Timedelta(days=min(max(row.days * AHEAD, SHORTEST), LONGEST)))]
    if len(closes) < 10 or day not in closes.index or abs(closes[day] / row.share - 1) > SPLIT:
        return None
    return closes


def _steps(low, high):
    """Two to four round prices between low and high."""
    size = 10 ** math.floor(math.log10(high - low))
    step = next(size * part for part in (.2, .25, .5, 1, 2, 2.5, 5) if (high - low) / (size * part) <= 4.5)
    return [round(step * number, 4) for number in range(math.ceil(low / step), math.floor(high / step) + 1)]


def draw(row, closes, day):
    newest = None if closes is None else closes.last_valid_index()
    closes = closes_for(closes, row, day)
    if closes is None:
        return ""
    even, rises = needs(row).even, row.kind == CALL
    day, ends, first, last = pd.Timestamp(day), pd.Timestamp(row.ends), closes.index[0], closes.index[-1]
    low, high = min(closes.min(), even, row.strike), max(closes.max(), even, row.strike)
    room = (high - low or high * .1) * ROOM
    low, high = max(min(closes.min() - room * .45, min(even, row.strike) - room), 0), max(closes.max() + room * .45, max(even, row.strike) + room)
    span = (day - first) / (ends - first) * 100
    share = min(max(span, LEAST), MOST)  # a new share has few days and some contracts have few left, which would be too narrow to see
    at = lambda moment: (moment - first) / (day - first) * share if moment <= day else share + (moment - day) / (ends - day) * (100 - share)
    top = lambda value: small_candles.place(value, low, high, TALL, EDGE) / TALL * 100
    past, traded, aim, strike = at(last), at(day), top(even), top(row.strike)
    drawn = lambda part, most: look.svg_image(small_candles.stretched(
        part.tolist(), chart_tool.UP[False], chart_tool.DOWN[False], WIDE, TALL, EDGE, most=most, low=low, high=high), "") if len(part) > 1 else ""
    before, since = drawn(closes[closes.index <= day], 30), drawn(closes[closes.index >= day], 20)  # apart, as their days aren't equally wide
    over = ends <= newest
    # From the top down. Between the two prices the buyer gets a part of the money back
    zones = [("gain", 0, aim, "Gain"), ("part", aim, strike, "Lose a Part"), ("lost", strike, 100, "Lose All")]
    if not rises:
        zones = [("lost", 0, strike, "Lose All"), ("part", strike, aim, "Lose a Part"), ("gain", aim, 100, "Gain")]
    bands = "".join(f'<i class="op-{name}" style="top:{start:.1f}%;height:{max(end - start, 0):.1f}%">{f"<em>{word}</em>" if end - start > NAMED else f'<em class="{"thin" if end - start > THIN else "over"}">{word}</em>' if name == "part" and end > start else ""}</i>' for name, start, end, word in zones)
    apart = max(APART - abs(aim - strike), 0) / 2 * (1 if aim > strike else -1)  # two labels never touch
    signs = f'<p style="top:{aim + apart:.1f}%"><b>{rounded(even)}</b>Break Even</p><p style="top:{strike - apart:.1f}%"><b>{dollars(row.strike)}</b>Strike</p>'
    scale = "".join(f'<p style="top:{top(price):.1f}%">${price:,g}</p>' for price in _steps(low, high) if 5 < top(price) < 95)
    start = f'<p class="from{" near" if traded < 54 else ""}">{f"{first:%b %Y}" if (day - first).days > 300 else day_name(first, False)}</p>' if traded > 41 else ""
    say = f"{row.ticker} from {day_name(first)} to {day_name(last)}, last at {rounded(closes.iloc[-1])}, and the {rounded(even)} a buyer needs by {day_name(ends)}"
    return (
        f'<figure class="op-pic" role="img" aria-label="{html.escape(say, quote=True)}"><div class="op-scale">{scale}</div><div class="op-plot">'
        f'<div class="op-zones" style="left:{traded:.1f}%">{bands}<b>At the End</b></div><span style="left:0;width:{traded:.1f}%">{before}</span><span class="op-since" style="left:{traded:.1f}%;width:{past - traded:.1f}%">{since}</span><i class="op-day" style="left:{traded:.1f}%"></i>'
        f'<i class="op-dot" style="left:{traded:.1f}%;top:{top(row.share):.1f}%"></i></div><div class="op-signs">{signs}</div>'
        f'<div class="op-days">{start}<p class="{"back" if traded > 58 else "mid" if traded > 20 else "fore"}" style="left:{traded:.1f}%"><b>{day_name(day, False)}</b>Share at {rounded(row.share)}</p></div>'
        f'<p class="op-ends"><b>{day_name(ends)}</b>{"Ended" if over else "Contract ends"}</p></figure>'
    )


def style(c):
    return f"""
.op-pic {{display: grid; grid-template-columns: auto minmax(0, 1fr) 4.9rem; grid-template-rows: minmax(12rem, 1fr) auto; column-gap: .55rem; margin: 1.2rem 0 0; font-size: var(--small); color: {c["muted"]};}}
.op-pic p {{margin: 0; font-size: var(--small); line-height: 1.3; white-space: nowrap;}} .op-pic b {{display: block; color: {c["ink"]}; font-weight: 600;}}
.op-plot {{position: relative; border-bottom: 1px solid {c["line"]};}}
.op-plot > span {{position: absolute; top: 0; bottom: 0;}} 
.op-plot img {{position: absolute; inset: 0; width: 100%; height: 100%; display: block;}}
.op-day {{position: absolute; top: 0; bottom: 0; width: 1px; background: {c["faded"]};}}
.op-dot {{position: absolute; width: 9px; height: 9px; margin: -4.5px 0 0 -4.5px; border-radius: 50%; background: {c["ink"]}; box-shadow: 0 0 0 2px {c["surface"]};}}
.op-zones {{position: absolute; top: 0; bottom: 0; right: 0;}} .op-zones i {{position: absolute; left: 0; right: 0; display: flex; align-items: center; justify-content: center; font-style: normal; font-size: var(--small); font-weight: 500; line-height: 1.2; color: {c["ink"]}; box-sizing: border-box;}}
.op-zones em {{font-style: normal; white-space: nowrap;}} .op-zones > b {{position: absolute; bottom: 100%; left: 0; right: 0; text-align: center; font-weight: 500; line-height: 1.7; color: {c["muted"]};}} .op-part {{z-index: 1;}} .op-zones .thin {{line-height: 1;}} .op-zones .over {{background: {c["surface"]}; border: 1px solid {c["muted"]}; border-radius: 99px; padding: .1rem .5rem; line-height: 1.2;}} /* a name wider than its area */
.op-scale {{position: relative; width: 2.2rem;}} .op-scale p {{position: absolute; right: 0; transform: translateY(-50%);}}
.op-gain {{background: {c["up_tint"]};}} .op-part {{background: #fdf8f7; border: solid {c["muted"]}; border-width: 1px 0;}} .op-lost {{background: #fbeeec;}}
.op-signs {{position: relative;}} .op-signs p {{position: absolute; left: .2rem; transform: translateY(-50%);}} .op-signs b {{font-size: var(--text);}}
.op-days {{grid-column: 2; position: relative; height: 2.4rem; margin-top: .35rem;}} .op-days p {{position: absolute; top: 0;}}
.op-days .from {{left: 0;}} .op-days .fore {{transform: translateX(-4px);}} .op-days .mid {{transform: translateX(-50%);}} .op-days .back {{transform: translateX(calc(-100% - .7rem)); text-align: right;}}
@media (max-width: 1000px) {{.op-days .near {{display: none;}}}} /* no room beside the day of the trades */
.op-ends {{margin-top: .35rem !important; margin-left: -1.1rem !important;}}
"""
