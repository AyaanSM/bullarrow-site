"""The large picture of a research story on the Stories page. No Streamlit, no network and no file access but for covers.json.

A cover is drawn from a few words and numbers that the story itself has, so it needs no image file, works on dark screens and can be read by everybody:
    {"kind": "bars", "rows": [[name, size, text]], "logo": "NFLX", "note": what the numbers are}    bars that lie, each with its name above it
    {"kind": "ranks", "rows": [[ticker, size, text]], "note"}                                       bars that lie behind a logo
    {"kind": "columns", "rows": [[name or nothing, size, text, ticker]], "logo", "note"}            bars that stand. Below zero they hang, in red
    {"kind": "count", "marked": 9, "total": 14, "says": what the marked ones did, "logo", "note", "good": true for green}    one dot for each
    {"kind": "groups", "rows": [[name, count]], "note"}                                             dots in up to three grays
    {"kind": "piles", "rows": [[name, count]], "note", "first": true if the first one is the plain one}    dots above a line
    {"kind": "sides", "rows": [[ticker, value, text]], "note"}                                      what each lost to the left, and gained to the right
    {"kind": "price", "ticker", "until": "2026-12-30", "days": 126, "text": "−43%", "note"}         the share price as candles

A story brings its own as "cover" (publish_story.py), covers.json has those of older ones, and any other story gets one made from its chart.
"""

import functools
import html
import json
from pathlib import Path

import small_candles
from market_stories import UP_AND_DOWN

FILE = Path(__file__).resolve().parent / "covers.json"
WIDE, TALL = 360, 220
NEEDS = {  # what each kind has to have, and how many parts a row has
    "bars": ({"rows", "note"}, 3), "ranks": ({"rows", "note"}, 3), "columns": ({"rows", "note"}, 4), "count": ({"marked", "total", "says", "note"}, 0), "groups": ({"rows", "note"}, 2),
    "piles": ({"rows", "note"}, 2), "sides": ({"rows", "note"}, 3), "price": ({"ticker", "until", "days", "note"}, 0),
}
MAY = {"kind", "logo", "good", "first", "text"}
MOST_ROWS = {"bars": 3, "ranks": 3, "columns": 4, "groups": 3, "piles": 3, "sides": 7}
DOTS = 200  # more than these are a pattern, with one of them marked
escaped = functools.partial(html.escape, quote=True)


@functools.cache
def older():
    return json.loads(FILE.read_text(encoding="utf-8"))


def fits(cover):
    """Whether a story's own cover can be drawn."""
    needed, parts = NEEDS.get(cover.get("kind"), (None, 0))
    texts = [value for value in cover.values() if isinstance(value, str)] + [part for row in cover.get("rows", []) for part in row if isinstance(part, str)]
    return (
        needed is not None and needed <= cover.keys() <= needed | MAY and not any(mark in text for text in texts for mark in "<>")
        and (not parts or 1 < len(cover["rows"]) <= MOST_ROWS[cover["kind"]] and all(len(row) == parts for row in cover["rows"]))
    )


# ---------------------------------------------------------------- pieces

def _text(x, y, text, size=13, strong=0, at="start", more=""):
    """Classes carry the colors, so that dark screens have their own."""
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}"{f' font-weight="{strong}"' if strong else ""}{f' text-anchor="{at}"' if at != "start" else ""}{f' class="{more}"' if more else ""}>{escaped(text)}</text>'


def _note(text):
    return _text(20, 207, text, more="soft")


def _bar(x, y, wide, tall, color):
    wide, tall = max(wide, 1.2), max(tall, 1.2)
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{wide:.1f}" height="{tall:.1f}" rx="{min(4, wide / 2, tall / 2):.1f}" class="{color}"/>'


def _dot(x, y, r, color):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{color}"/>'


def _logo(ticker, x, y, size):
    """bullarrow.com puts the picture in here. It stands above the drawing."""
    return f'<span data-logo="{escaped(ticker)}" style="left: {x / WIDE:.2%}; top: {y / TALL:.2%}; width: {size / WIDE:.2%}"></span>' if ticker else ""


# ---------------------------------------------------------------- kinds. Each gives (the drawing, its logos)

def _bars(cover, _):
    rows, logo = cover["rows"], _logo(cover.get("logo"), 20, 18, 52)
    top, most = (90 if logo else 34), max(abs(row[1]) for row in rows) or 1
    step = (192 - top) / len(rows) if len(rows) > 2 or logo else 76
    tall = min(24, step * .4)
    out = ""
    for at, (name, size, text) in enumerate(rows):
        y, wide = top + at * step, max(abs(size) / most * 210, 2)
        out += _text(20, y + 7, name) + _bar(20, y + 14, wide, tall, "main" if at == len(rows) - 1 else "plain") + _text(30 + wide, y + 14 + tall * .82, text, 22 if step > 45 else 18, 700)
    return out, logo


def _ranks(cover, _):
    out, logos, most = "", "", max(row[1] for row in cover["rows"]) or 1
    for at, (ticker, size, text) in enumerate(cover["rows"]):
        y, wide = 20 + at * 54, max(size / most * 160, 1.2)
        logos += _logo(ticker, 20, y, 44)
        out += _bar(76, y + 8, wide, 28, "main" if not at else "mid") + _text(85 + wide, y + 29, text, 18, 700)
    return out, logos


def _columns(cover, _):
    rows, out, logos = cover["rows"], "", _logo(cover.get("logo"), 20, 20, 52)
    signed, named = any(row[1] < 0 for row in rows), any(row[0] for row in rows)
    left = 96 if logos else 20
    room, most = (WIDE - 20 - left) / len(rows), max(abs(row[1]) for row in rows) or 1
    wide = min(92, room * .7)
    if signed:
        up, down = max(0, *(row[1] for row in rows)), -min(row[1] for row in rows)
        base = 72 + 52 * up / (up + down)
        scale = min((base - 42) / up if up else 9, (180 - base) / down)
    else:
        base, scale = (138 if any(row[3] for row in rows) else 176 if named else 184), 0
        scale = (base - 50) / most
    for at, (name, size, text, ticker) in enumerate(rows):
        middle, tall = left + room * (at + .5), abs(size) * scale
        color = ("up" if size > 0 else "down") if signed else "main" if at == len(rows) - 1 else "plain"
        out += _bar(middle - wide / 2, base if size < 0 else base - tall, wide, tall, color) + _text(middle, base + tall + 19 if size < 0 else base - max(tall, 2) - 8, text, 17 if signed else 23, 700, "middle")
        if signed:
            logos += _logo(ticker, middle - 21, base + 8 if size >= 0 else base - 50, 42)
        elif ticker:
            logos += _logo(ticker, middle - 42, base + 9, 34)
            out += _text(middle, base + 31, name, 14, 600)
        else:
            out += _text(middle, base + 19, name, 14, 600, "middle")
    return f'{out}<path d="M{left} {base:.1f}H340" class="rule"/>', logos


def _count(cover, _):
    marked, total, logo = cover["marked"], cover["total"], _logo(cover.get("logo"), 20, 16, 52)
    left, color = 88 if logo else 20, "up" if cover.get("good") else "down"
    out = _text(left, 46, f"{marked:,} of {total:,}", 34, 700) + _text(left, 67, cover["says"])
    if total > DOTS:
        return (
            f'{out}<defs><pattern id="cover-dots" width="5.4" height="5.4" patternUnits="userSpaceOnUse" x="20" y="84"><circle cx="2.7" cy="2.7" r="1.75" class="plain"/></pattern></defs>'
            f'<rect x="20" y="84" width="319" height="102" fill="url(#cover-dots)"/><path d="M52 74V98" class="line {color}"/>{_dot(52, 104, 6.5, f"{color} ringed")}'), logo
    high = 2 if total <= 20 else 4 if total <= 60 else 5
    across = -(-total // high)
    step = min(320 / across, 104 / high)
    for at in range(total):
        column, row = (at % across, at // across) if high == 2 else (at // high, at % high)  # a few are read line by line, and many column by column
        out += _dot(20 + step * (column + .5), 82 + step * (row + .5), round(step * .38, 1), color if at < marked else "plain")
    return out, logo


def _groups(cover, _):
    colors, rows, out, at = ("main", "mid", "faint"), cover["rows"], "", 0
    total = sum(count for _, count in rows)
    across = -(-total // 4)
    step = min(320 / across, 22)
    for color, (_, count) in zip(colors, rows):
        for _ in range(count):
            out += _dot(20 + step * (at // 4 + .5), 20 + step * (at % 4 + .5), round(step * .39, 1), color)
            at += 1
    for place, (color, (name, count)) in enumerate(zip(colors, rows)):
        x = 20 + place * 320 / len(rows)
        out += f'<rect x="{x:.0f}" y="126" width="26" height="5" rx="2.5" class="{color}"/>' + _text(x, 164, f"{count}", 30, 700) + _text(x, 183, name, 12)
    return out, ""


def _piles(cover, _):
    rows, out = cover["rows"], ""
    for at, (name, count) in enumerate(rows):
        middle, lines = 20 + 320 / len(rows) * (at + .5), -(-count // 3)
        for one in range(count):
            out += _dot(middle + (one % 3 - 1) * 26 if count > 1 else middle, 134 - one // 3 * 26, 11, "plain" if cover.get("first") and not at else "main")
        out += _text(middle, 134 - lines * 26 + 6, f"{count}", 26, 700, "middle") + _text(middle, 170, name, 14, 600, "middle")
    return f'{out}<path d="M20 150H340" class="rule"/>', ""


def _sides(cover, _):
    rows, out, logos = cover["rows"], "", ""
    down, up, step = max(0, -min(row[1] for row in rows)), max(0, *(row[1] for row in rows)), 176 / len(cover["rows"])
    zero = 20 + 44 + (52 if down else 0) + 172 * down / (down + up or 1)
    for at, (ticker, value, text) in enumerate(rows):
        y, size, wide = 12 + at * step, min(step - 4, 30), abs(value) / (down + up or 1) * 172
        logos += _logo(ticker, 20, y + (step - size) / 2, size)
        out += _bar(zero - wide if value < 0 else zero, y + step * .2, wide, step * .6, "down" if value < 0 else "up") + _text(zero - wide - 7 if value < 0 else zero + wide + 7, y + step / 2 + 5.5, text, 15, 700, "end" if value < 0 else "start")
    return f'{out}<path d="M{zero:.1f} 12V188" class="rule"/>', logos


def _candles(values):
    return f'<svg x="20" y="36" width="320" height="140" viewBox="0 0 600 200" preserveAspectRatio="none">{small_candles.stretched(values, *UP_AND_DOWN, most=44).split(">", 1)[1].rsplit("</svg>", 1)[0]}</svg>'


def _price(cover, closes_of):
    values = cover.get("values")
    if not values:
        closes = closes_of(cover["ticker"])
        values = [] if closes is None else closes.dropna().loc[:cover["until"]].iloc[-cover["days"] - 1:].tolist()
        if len(values) <= cover["days"] * .9:  # the prices begin later
            return None
    text = cover.get("text", "")
    return _candles(values) + (_text(340, 42, text, 30, 700, "end", "down" if text.startswith("−") else "") if text else ""), _logo(cover.get("ticker"), 20, 128, 52)


DRAWN = {"bars": _bars, "ranks": _ranks, "columns": _columns, "count": _count, "groups": _groups, "piles": _piles, "sides": _sides, "price": _price}


# ---------------------------------------------------------------- the cover of a story

def _shorter(text, most=46):
    return text if len(text) <= most else f"{text[:most].rsplit(' ', 1)[0]}…"


def made_from(drawing, ticker=""):
    """A cover from the chart that every story has."""
    note = _shorter(drawing.get("unit") or drawing.get("title") or "", 50)
    if drawing["type"] == "pair":
        at = range(min(3, len(drawing["names"])))
        return {"kind": "bars", "rows": [[_shorter(drawing["names"][n]), drawing["sizes"][n], drawing["texts"][n]] for n in at], "logo": ticker, "note": note}
    if drawing["type"] == "points":
        rows = [[_shorter(name), value, f"{'−' if value < 0 else '+'}{abs(value):g}"] for name, value in sorted(drawing["rows"], key=lambda row: -abs(row[1]))[:3]]
        return {"kind": "bars", "rows": rows, "logo": ticker, "note": note}
    if drawing["type"] == "dots" and drawing["groups"]:
        name, count = drawing["groups"][0]
        return {"kind": "count", "marked": count, "total": drawing["total"], "says": _shorter(name, 40), "logo": ticker, "note": note}
    if drawing["type"] == "ruler":
        sizes = (drawing["part"], 1) if drawing["up"] else (1, drawing["part"])
        return {"kind": "bars", "rows": [["Share Price", sizes[0], drawing["now"]], [drawing["ends"].capitalize(), sizes[1], drawing["aim"]]], "logo": ticker, "note": note}
    return {"kind": "price", "ticker": ticker, "values": drawing["values"], "text": drawing.get("end", ""), "note": note}


def cover_of(one, ticker, closes_of):
    """The picture of an entry of story_record.py. closes_of gives the closing prices of a ticker, or None."""
    drawing = one["story"]["drawing"]
    for cover in filter(None, (one.get("cover"), older().get(one["id"]), made_from(drawing, ticker))):
        if drawn := DRAWN[cover["kind"]](cover, closes_of):
            inside, logos = drawn
            return f'<div class="cover"><svg viewBox="0 0 {WIDE} {TALL}" role="img" aria-label="{escaped(drawing.get("title") or cover["note"])}">{inside}{_note(cover["note"])}</svg>{logos}</div>'
    return ""
