"""The gauges and warning lights of Risk Monitor, for its page and for Home. They only draw what they are given, and market_risk_view.py works it out."""

import html
import math

import market_board

LOWER, ABOUT, HIGHER = "Lower Than Usual", "About as Usual", "Higher Than Usual"
ZONES = ((LOWER, "low"), (ABOUT, "mid"), (HIGHER, "high"))
TRIP = .72  # where on its scale every sign turns on
NEAR = .85  # of the way there, from which the scale turns amber


def place_of(share, usual, least, most, lower, higher):
    """Where the needle stands, 0 to 1. Each answer has a third of the gauge. Its left end is the least and its right end the most often that trouble ever followed.

    lower and higher are how many times the usual share the answers change at."""
    step = lambda value, low, high: min(max(math.log(max(value, 1e-9) / low) / math.log(high / low), 0), 1) if high > low else .5  # noqa: E731
    ratio = share / usual
    if ratio <= lower:
        found = step(ratio, min(least / usual, lower), lower) / 3
    elif ratio >= higher:
        found = (2 + step(ratio, higher, max(most / usual, higher))) / 3
    else:
        found = (1 + step(ratio, lower, higher)) / 3
    return min(max(found, .04), .96)


def _arc(first, last, radius=80):
    point = lambda part: f"{100 - radius * math.cos(math.pi * part):.1f} {100 - radius * math.sin(math.pi * part):.1f}"  # noqa: E731
    return f"M{point(first)}A{radius} {radius} 0 0 1 {point(last)}"


def gauge(label, answer=None, place=None):
    """Three zones, green, grey and red, with a needle on today, or a gray one without a needle as long as nothing is known."""
    zones = "".join(f'<path class="rd-{color}{" rd-in" if name == answer else ""}" d="{_arc(at / 3 + (.012 if at else 0), (at + 1) / 3 - (.012 if at < 2 else 0))}"/>' for at, (name, color) in enumerate(ZONES))
    needle = f'<g class="rd-needle" style="--turn: {place * 180 - 90:.0f}deg"><path d="M96.5 100L99.2 36h1.6L103.5 100z"/><circle cx="100" cy="100" r="8"/></g>' if place is not None else ""
    return f'<svg class="rd-gauge{"" if answer else " rd-none"}" viewBox="8 8 184 104" role="img" aria-label="{html.escape(f"{label}: {answer or "not checked yet"}", quote=True)}">{zones}{needle}</svg>'


def light(is_on, near=False):
    return f'<i class="rd-light{" rd-lit" if is_on else " rd-near" if near else ""}" aria-hidden="true"></i>'


def way(value, calm, limit):
    """How far a figure is on the way from calm, 0, to the point at which its sign turns on, 1."""
    return (value - calm) / (limit - calm)


def meter(value, calm, limit):
    """How close a figure is to the point at which its sign turns on, which is the line. calm is the figure at the left end."""
    part = min(max(way(value, calm, limit) * TRIP, .02), 1)
    color = "high" if part >= TRIP - 1e-9 else "near" if part >= NEAR * TRIP else "low"
    return f'<u class="rd-meter" aria-hidden="true"><i class="rd-{color}" style="width: {part:.0%}"></i><s></s></u>'


def styles(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    colors = {"low": c["up"], "mid": c["mark"], "near": c["watch_mark"], "high": red}  # as usual is grey, since amber only warns that a sign is close
    return "".join(f".rd-gauge .rd-{name} {{stroke: {color};}} i.rd-{name} {{background: {color} !important;}}" for name, color in colors.items()) + f"""
.rd-gauge {{display: block; width: 100%; height: auto;}} .rd-gauge > path {{fill: none; stroke-width: 20; opacity: .28;}} .rd-gauge > .rd-in {{opacity: 1;}} .rd-none > path {{stroke: {c["line"]} !important; opacity: 1;}}
.rd-needle {{fill: {c["ink"]}; transform-origin: 100px 100px; transform: rotate(var(--turn)); animation: rd-swing 1.1s cubic-bezier(.3, 1.35, .5, 1);}}
.rd-light {{flex: none; display: inline-block; width: .85rem; height: .85rem; border-radius: 50%; background: {c["up"]};}}
.rd-light.rd-near {{background: {c["watch_mark"]};}} .rd-word {{color: {c["up"]};}} .rd-word.rd-lit {{color: {red};}} .rd-word.rd-near {{color: {c["watch"]};}}
.rd-light.rd-lit {{background: {red}; box-shadow: 0 0 0 0 {red}66; animation: rd-pulse 1.4s ease-out .9s 2;}}
.rd-meter {{position: relative; display: block; height: 8px; border-radius: 4px; background: {c["panel"]}; text-decoration: none;}} .rd-meter i {{display: block; height: 100%; border-radius: 4px;}} .rd-meter s {{position: absolute; left: {TRIP:.0%}; top: -4px; bottom: -4px; width: 2px; background: {c["ink"]};}}
@keyframes rd-swing {{from {{transform: rotate(-90deg);}}}} @keyframes rd-pulse {{70% {{box-shadow: 0 0 0 .5rem {red}00;}} 100% {{box-shadow: 0 0 0 0 {red}00;}}}}
@media (prefers-reduced-motion: reduce) {{.rd-needle, .rd-light.rd-lit {{animation: none;}}}}
"""
