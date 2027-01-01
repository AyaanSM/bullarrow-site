"""The picture that a chat or a social network shows beside a link to a story: our name, the title and the story's own chart, 1200 x 630."""

import functools
import io
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import look

WIDE, HIGH, EDGE = 1200, 630, 64
INK, QUIET, MAIN, PLAIN, LINE = "#111111", "#555555", "#444444", "#c8c8c8", "#dedede"
FONT = Path(__file__).resolve().parent / "fonts" / "inter.woff2"
BARS = 8  # that still have room
RUPEE = "₹"  # Inter as we have it has no sign for it


@functools.cache
def font(size, weight):
    found = ImageFont.truetype(str(FONT), size)
    found.set_variation_by_axes([weight])
    return found


def plain(text):
    return text.replace(RUPEE, "Rs ")


def lines_of(text, size, weight, wide):
    """The text in lines that fit."""
    out = [""]
    for word in plain(text).split():
        longer = f"{out[-1]} {word}".strip()
        if out[-1] and font(size, weight).getlength(longer) > wide:
            out.append(word)
        else:
            out[-1] = longer
    return out


def cut(text, size, weight, wide):
    """One line of the text, with dots where it goes on."""
    text = plain(text)
    while text and font(size, weight).getlength(text) > wide:
        text = text[:-2].rstrip(" …") + "…"
    return text


def _name(pen):
    """Our arrowhead and name."""
    size = 44 / 122
    for shape in re.findall(r"M([^MZ]+)Z", look.ARROW):
        points, at = [], [0, 0]
        for kind, numbers in re.findall(r"([LV]?)([-\d. ]+)", shape):
            found = [float(number) for number in re.findall(r"-?[\d.]+", numbers)]
            at = [at[0], found[0]] if kind == "V" else found
            points.append((EDGE + (at[0] + 136) * size, 48 + (at[1] + 8) * size))
        pen.polygon(points, fill=look.LIGHT["brand"])
    pen.text((EDGE + 56, 48 + 19), "BullArrow", font=font(32, 700), fill=INK, anchor="lm")


def _bars(pen, rows, top):
    """rows is [(name, text, size, color)]. Bars below zero have their minus in the text."""
    rows = rows[:BARS]
    most, high = max(abs(size) for _, _, size, _ in rows) or 1, min((HIGH - 44 - top) / len(rows), 78)
    small, large = (26, 28) if len(rows) < 6 else (22, 23)
    names = min(max(font(small, 500).getlength(plain(name)) for name, *_ in rows), 420)
    left, room = EDGE + names + 28, WIDE - EDGE * 2 - names - 28 - max(font(large, 700).getlength(plain(text)) for _, text, _, _ in rows) - 18
    tall = min(15, high * .32)
    for at, (name, text, size, color) in enumerate(rows):
        middle, wide = top + high * (at + .5), max(abs(size) / most * room, 4)
        pen.text((EDGE, middle), cut(name, small, 500, names + 1), font=font(small, 500), fill=INK, anchor="lm")
        pen.rounded_rectangle((left, middle - tall, left + wide, middle + tall), 4, fill=color)
        pen.text((left + wide + 18, middle), plain(text), font=font(large, 700), fill=INK, anchor="lm")


def _line(pen, values, end, top):
    low, high, right = min(values), max(values), WIDE - EDGE - (font(34, 700).getlength(plain(end)) + 28 if end else 0)
    place = lambda at: (EDGE + (right - EDGE) * at / (len(values) - 1), top + 12 + (HIGH - EDGE - top - 24) * (high - values[at]) / ((high - low) or 1))
    points = [place(at) for at in range(len(values))]
    pen.line(points, fill=MAIN, width=5, joint="curve")
    pen.ellipse([points[-1][0] - 9, points[-1][1] - 9, points[-1][0] + 9, points[-1][1] + 9], fill=INK)
    if end:
        pen.text((points[-1][0] + 28, min(max(points[-1][1], top + 20), HIGH - EDGE - 20)), plain(end), font=font(34, 700), fill=INK, anchor="lm")


def _rows(drawing):
    if drawing["type"] == "points":
        up, down = drawing.get("colors") or (MAIN, PLAIN)
        ranked = sorted(drawing["rows"], key=lambda row: -abs(row[1]))
        return [(name, f"{'−' if value < 0 else '+'}{abs(value):.1f}", value, down if value < 0 else up) for name, value in ranked]
    if drawing["type"] == "dots":
        return [(name, f"{count:,}", count, MAIN if not at else PLAIN) for at, (name, count) in enumerate(drawing["groups"])] + [(drawing["rest"], f"{drawing['total'] - sum(count for _, count in drawing['groups']):,}", drawing["total"], LINE)]
    first, others = drawing.get("colors") or (PLAIN, MAIN)
    return [(name, text, size, others if at else first) for at, (name, text, size) in enumerate(zip(drawing["names"], drawing["texts"], drawing["sizes"]))]


def drawn(story):
    """The picture as PNG. story is from landing_view.with_words()."""
    picture = Image.new("RGB", (WIDE, HIGH), "#ffffff")
    pen, drawing = ImageDraw.Draw(picture), story.drawing
    _name(pen)
    size = next((size for size in (60, 52, 46) if len(lines_of(story.title, size, 700, WIDE - 2 * EDGE)) <= 2), 42)
    top = 128
    for line in lines_of(story.title.removesuffix("."), size, 700, WIDE - 2 * EDGE)[:3]:
        pen.text((EDGE, top), line, font=font(size, 700), fill=INK)
        top += size * 1.18
    top += 26
    pen.line((EDGE, top, WIDE - EDGE, top), fill=LINE, width=2)
    top += 22
    said = [drawing.get("unit")] if drawing["type"] == "dots" else [drawing.get("title"), drawing.get("unit")]  # here the dots are bars
    for at, one in enumerate(line for part in filter(None, said) for line in lines_of(part, 24, 500, WIDE - 2 * EDGE)):
        pen.text((EDGE, top), one, font=font(24, 600 if not at else 500), fill=INK if not at else QUIET)
        top += 32
    top += 12
    if drawing["type"] == "line":
        _line(pen, drawing["values"], drawing.get("end", ""), top)
    elif drawing["type"] == "ruler":
        for at, (amount, about) in enumerate(((drawing["now"], "Share Price"), (drawing["aim"], drawing["ends"]))):
            pen.text((EDGE + at * 480, top + 40), plain(amount), font=font(76, 700), fill=INK)
            pen.text((EDGE + at * 480, top + 136), about, font=font(28, 500), fill=QUIET)
    else:
        _bars(pen, _rows(drawing), top)
    out = io.BytesIO()
    picture.quantize(64).save(out, "PNG", optimize=True)
    return out.getvalue()
