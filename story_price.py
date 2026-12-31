"""The share price of a company with the dated events of its story, side by side: what the open story shows when its events are prices of one share.

Only where our own daily prices agree with the ones that the story names. Otherwise None, and the story keeps its bars. No Streamlit.
"""

import html

import pandas as pd

import chart_tool
import look
import small_candles

BEFORE = 12  # trading days in the picture before the first event
SHORTEST, LONGEST = 15, 320  # trading days in all
NEAR = .02  # how far a price may be from the story's, as ours are adjusted for later dividends
PHONE, WIDE = (300, 250), (640, 340)  # the usual sizes of the picture, for the places of the numbers
MARK = 26  # a number's circle with its room
TOP, BOTTOM = .13, .13  # what stays free for the numbers, as a part of the height
UNIT = "price of one share"  # how the unit of such a story begins


def _days(events, sizes, closes, day):
    """The place in closes of each event: its own day or, for news after the close or on a weekend, the next one. None if a price is another."""
    found, last = [], pd.Timestamp(day)
    for event, size in zip(events, sizes):
        when = pd.to_datetime(f"{event['date'].replace('.', '')} {last.year}", format="%b %d %Y", errors="coerce")
        if pd.isna(when):
            return None
        if when > last + pd.Timedelta(days=1):
            when -= pd.DateOffset(years=1)
        start = closes.index.searchsorted(when)
        near = [at for at in range(start, min(start + 2, len(closes))) if abs(closes.iloc[at] / size - 1) <= NEAR]
        if not near:
            return None
        found.append(min(near, key=lambda at: abs(closes.iloc[at] / size - 1)))
    return found if found == sorted(found) and len(set(found)) == len(found) else None


def _places(spots, size):
    """The height of each number in pixels, away from its candle and from the numbers beside it. spots is [(x, y, below)] in parts of the picture."""
    wide, tall = size
    out = []
    for x, y, below in spots:
        at, way = y * tall + (MARK * .8 if below else -MARK * .8), 1 if below else -1
        while any(abs(x * wide - left) < MARK and abs(at - top) < MARK for left, top in out):
            at += way * 4
        out.append((x * wide, min(max(at, MARK / 2), tall - MARK / 2)))
    return [top / tall for _, top in out]


def _round_steps(low, high):
    """Two to four round prices between low and high."""
    for step in (one * 10 ** power for power in range(5, -3, -1) for one in (5, 2, 1)):
        found = [step * at for at in range(int(low // step) + 1, int(high // step) + 1)]
        if len(found) >= 2:
            return found
    return []


def picture(drawing, bars, day):
    """HTML with the chart and the events, or None. bars are the daily ones of the story's company, and day is the story's."""
    events, sizes = drawing.get("events"), drawing.get("sizes")
    if not events or not str(drawing.get("unit", "")).lower().startswith(UNIT) or bars is None or not len(bars) or min(sizes) <= 0:
        return None
    bars = bars[bars.index <= pd.Timestamp(day)]
    days = _days(events, sizes, bars["close"], day) if len(bars) else None
    if not days:
        return None
    first = max(0, days[0] - BEFORE)
    shown, days = bars.iloc[first:days[-1] + 1], [at - first for at in days]
    if not SHORTEST <= len(shown) <= LONGEST:
        return None
    escaped = lambda text: html.escape(str(text), quote=True)
    low, high = float(shown["low"].min()), float(shown["high"].max())
    room = (high - low) / (1 - TOP - BOTTOM)
    bottom, top = low - room * BOTTOM, high + room * TOP
    y, x = lambda price: (top - price) / (top - bottom), lambda at: (at + .5) / len(shown)

    up, down, drawn = chart_tool.UP[False], chart_tool.DOWN[False], ""
    for at, bar in enumerate(shown.itertuples()):
        color, high_end, low_end = (up if bar.close >= bar.open else down), y(max(bar.open, bar.close)), y(min(bar.open, bar.close))
        drawn += (f'<path d="M{x(at) * 1000:.1f} {y(bar.high) * 400:.1f}V{y(bar.low) * 400:.1f}" stroke="{color}" vector-effect="non-scaling-stroke"/>'
                  f'<path d="M{(x(at) - .34 / len(shown)) * 1000:.1f} {high_end * 400:.1f}h{680 / len(shown):.1f}v{max(low_end - high_end, .003) * 400:.1f}h-{680 / len(shown):.1f}z" fill="{color}"/>')
    lines, sign = _round_steps(low, high), "₹" if str(drawing["texts"][0]).startswith("₹") else "$"
    grid = "".join(f'<path d="M0 {y(price) * 400:.1f}H1000" stroke="#dedede" vector-effect="non-scaling-stroke"/>' for price in lines)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 400" preserveAspectRatio="none">{grid}{drawn}</svg>'

    spots = []
    for at in days:
        fell = at and shown["close"].iloc[at] < shown["close"].iloc[at - 1]
        spots.append((x(at), y(shown["low" if fell else "high"].iloc[at]), fell))
    phone, wide = _places(spots, PHONE), _places(spots, WIDE)
    marks = "".join(
        f'<i style="--x: {spot[0]:.2%}; --from: {spot[1]:.2%}; --y: {small:.2%}; --Y: {large:.2%}"></i><b style="--x: {spot[0]:.2%}; --y: {small:.2%}; --Y: {large:.2%}">{number}</b>'
        for number, (spot, small, large) in enumerate(zip(spots, phone, wide), 1))
    prices = "".join(f'<span class="at-price" style="top: {y(price):.2%}">{sign}{price:,.{0 if price == int(price) else 2}f}</span>' for price in lines)
    months = [(at, one) for at, (one, before) in enumerate(zip(shown.index[1:], shown.index), 1) if one.month != before.month]
    months = months[::-(-len(months) // 5) or 1]
    dates = "".join(f'<span class="at-month" style="left: {x(at):.2%}">{one:%b}</span>' for at, one in months if .03 < x(at) < .95)

    rows, start = "", sizes[0]
    for number, (event, size, text) in enumerate(zip(events, sizes, drawing["texts"]), 1):
        change = size / start - 1
        tag = f'<b class="{"rose" if change > 0 else "fell"}">{"+" if change > 0 else "−"}{abs(change):.0%}</b>' if number > 1 and abs(change) >= .005 else "<b>0%</b>" if number > 1 else ""
        rows += f'<li><i>{number}</i><div><time>{escaped(event["date"])}, {escaped(text)}</time><p>{escaped(event["text"])}</p></div>{tag}</li>'
    said = f"Share price from {shown.index[0]:%B} {shown.index[0].day} to {shown.index[-1]:%B} {shown.index[-1].day}, {shown.index[-1].year}"
    return (
        f'<div class="priced"><div><h3>{escaped(drawing["title"])}</h3><small>{escaped(drawing["unit"])}, a candle for each day</small>'
        f'<div class="candles" role="img" aria-label="{said}">{look.svg_image(svg, "")}{marks}{prices}{dates}</div></div>'
        f'<div><ol>{rows}</ol><small>Tags: change since {escaped(events[0]["date"])}.{f" {escaped(drawing["note"])}" if drawing.get("note") else ""}</small></div>'
        f'{f"""<p class="means">{escaped(drawing["means"])}</p>""" if drawing.get("means") else ""}</div>')


def styles(s):
    """s is the selector of the open story."""
    c = look.colors(False)
    return f"""
{s} .priced {{order: 1; margin-top: 1.4rem; min-width: 0;}} {s} .priced small {{display: block; color: var(--quiet); font-size: var(--small); line-height: 1.45;}} {s} .priced .means {{margin-top: 1rem; padding-top: .9rem; line-height: 1.5;}}
{s} .candles {{position: relative; height: {PHONE[1]}px; margin: .6rem 2.6rem 1.7rem 0;}} {s} .candles img {{position: absolute; inset: 0; width: 100%; height: 100%;}}
{s} .candles b {{position: absolute; left: var(--x); top: var(--y); width: 22px; height: 22px; margin: -11px; border-radius: 50%; background: #111111; color: #ffffff; font-size: var(--small); font-weight: 600; line-height: 22px; text-align: center;}}
{s} .candles i {{position: absolute; left: var(--x); top: min(var(--from), var(--y)); height: max(var(--from) - var(--y), var(--y) - var(--from)); width: 1px; background: #111111;}}
{s} .candles span {{position: absolute; color: var(--quiet); font-size: var(--small); line-height: 1; white-space: nowrap;}} {s} .candles .at-price {{left: calc(100% + .4rem); transform: translateY(-50%);}} {s} .candles .at-month {{top: calc(100% + .5rem); transform: translateX(-50%);}}
{s} .priced ol {{list-style: none; margin-bottom: .7rem;}} {s} .priced li {{display: grid; grid-template-columns: 22px minmax(0, 1fr) auto; gap: .8rem; align-items: center; padding: .6rem 0; border-top: 1px solid #dedede; line-height: 1.4;}} {s} .priced li:first-child {{border: 0;}}
{s} .priced li i {{width: 22px; height: 22px; border-radius: 50%; background: #111111; color: #ffffff; font-size: var(--small); font-weight: 600; font-style: normal; line-height: 22px; text-align: center;}}
{s} .priced time {{display: block; color: var(--quiet); font-size: var(--small);}} {s} .priced li b {{padding: .05rem .5rem; border-radius: 6px; background: {c["tag_flat"]}; color: {c["on_tag"]}; font-weight: 600; font-variant-numeric: tabular-nums;}} {s} .priced li b.rose {{background: {c["tag_up"]};}} {s} .priced li b.fell {{background: {c["tag_down"]};}}
@container (min-width: 820px) {{
  .sheet:has(> .priced) {{grid-template-rows: auto auto auto 1fr;}} .sheet:has(> .priced) > :is(header, .answer, .priced) {{grid-column: 1 / -1;}} .sheet > .priced {{grid-row: 3;}} .sheet:has(> .priced) > .body {{grid-row: 4;}} .sheet:has(> .priced) > .side {{grid-row: 4;}}
  {s} .priced {{display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: 0 2.4rem; margin-top: 1.8rem;}} {s} .priced .means {{grid-column: 1 / -1;}}
  {s} .priced > div:first-child {{display: flex; flex-direction: column;}} {s} .candles {{height: auto; min-height: {WIDE[1]}px; flex: 1;}} {s} .candles b {{top: var(--Y);}} {s} .candles i {{top: min(var(--from), var(--Y)); height: max(var(--from) - var(--Y), var(--Y) - var(--from));}}
  .sheet:has(> .priced) .ends {{margin-top: 1.5rem; padding: 0 !important;}}
}}"""
