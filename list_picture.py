"""Two pictures on top of a list of the Screener: how all stocks shrink to those on it, rule by rule, and how those did on the last day.

    sieve(table, rules, names, kinds)          the first
    day_html(found, table, day, colors)        the second
    strip_html(found, total, day)              both in one line, for a phone

Neither says which stocks are on the list, as visitors without an account see only its first few. The second picture has a small
block for each stock, stacked by the day's change, so a wide or lopsided pile is a day that treated them very differently.
"""

import html
from collections import Counter

import company_map
import look
import scan_engine as scans

CHANGE = "1-Day Return"
STEP, FURTHEST = .25, 4  # percent: the width of a pile, and where the first and last pile start, which hold all beyond
WIDE, TALL, GAP = 480, 84, 2  # of the drawing, in pixels on a computer
TALLEST = 11  # of one block
MOST_RULES = 6  # with a line each. The last line has the rest together
FEWEST = 5  # stocks for a typical one
LEVEL = .05  # percent. What moved less reads 0.0%


def typical(stocks):
    """The change of the stock in the middle on the last day, in percent. None for a very short list."""
    changes = scans.in_units(stocks, CHANGE).dropna()
    return float(changes.median()) if len(changes) >= FEWEST else None


def moved(change):
    return company_map.percent(change / 100)


def way(change):
    """The class of a change: what reads 0.0% is neither up nor down."""
    return "flat" if abs(change) < LEVEL else "up" if change > 0 else "down"


def mark(change):
    """The change in its color."""
    return f'<b class="lp-{way(change)}">{moved(change if way(change) != "flat" else 0)}</b>'


def steps(table, rules, names):
    """[(a rule in words, stocks left after it and those above it)]. rules are the parts of the query that names say in words, in the same order."""
    said = []
    for at, name in enumerate(names):
        last = at == len(names) - 1 or at == MOST_RULES - 1
        until = rules if last else rules[:at + 1]
        left = len(scans.run_query(table, " AND ".join(rule for group in until for rule in group))[0])
        if last and at < len(names) - 1:
            name = f"{len(names) - at} More Rules"
        said.append((name, left))
        if last:
            break
    return said


def sieve_html(total, said):
    rows = [("All Stocks", total), *said]
    title = f"How {total:,} Stocks Became {rows[-1][1]:,}"
    lines = "".join(
        f'<li{' class="lp-last"' if at == len(rows) - 1 else ""}><span>{html.escape(name)}</span><i><b style="width: {left / total:.2%}"></b></i><strong>{left:,}</strong></li>' for at, (name, left) in enumerate(rows))
    return f'<section class="lp lp-sieve"><h3>{title}</h3><ol>{lines}</ol></section>'


def _mixed(near, far, one, two):
    """The color between two, as color-mix does it. far is the share of the second."""
    parts = [(int(near[at:at + 2], 16), int(far[at:at + 2], 16)) for at in (1, 3, 5)]
    return "#" + "".join(f"{round(a * one + b * two):02x}" for a, b in parts)


def _color(change, c):
    """What company_map.heat() gives in the browser, for a drawing."""
    way = company_map.board.direction(change)
    if way == "flat":
        return _mixed(c["map_flat"], c["map_flat"], 1, 0)  # the name of a color means nothing in a drawing
    near = min(1, .15 + 1.25 * abs(change) / company_map.FULL)
    far = max(0, min(1, (abs(change) - company_map.FULL) / (company_map.DEEPEST - company_map.FULL)))
    full = _mixed(c[f"map_{way}"], c[f"map_{way}_deep"], 1 - far, far)
    return _mixed(c["map_flat"], full, 1 - near, near)


def piles(changes):
    """{number of the pile: stocks in it}. 0 is the pile around no change."""
    most = round(FURTHEST / STEP)
    return Counter(max(-most, min(most, round(change / STEP))) for change in changes)


def drawing(changes, c):
    """The piles as an SVG, falls on the left and rises on the right."""
    found, most = piles(changes), round(FURTHEST / STEP)
    room, high = WIDE / (2 * most + 1), min(TALLEST, TALL / max(found.values()))
    gap = min(GAP, high * .3)
    parts = ""
    for pile, count in sorted(found.items()):
        x = (pile + most) * room
        blocks = "".join(f"M{x + GAP / 2:.1f} {TALL - at * high:.1f}h{room - GAP:.1f}v-{high - gap:.1f}h-{room - GAP:.1f}z" for at in range(count))
        parts += f'<path fill="{_color(pile * STEP / 100, c)}" d="{blocks}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDE}" height="{TALL}" viewBox="0 0 {WIDE} {TALL}">{parts}</svg>'


def compared(own, others, count):
    """The typical stock of a list against that of all stocks, as the figures read."""
    if moved(own) == moved(others):
        return f"the same as all {count:,} stocks"
    return f"{'better' if own > others else 'worse'} than the {moved(others)} of all {count:,} stocks"


def day_html(found, everywhere, day, c):
    changes = scans.in_units(found, CHANGE).dropna()
    if len(changes) < FEWEST:
        return ""
    up, down = int((changes >= LEVEL).sum()), int((changes <= -LEVEL).sum())
    own, all_of_them = typical(found), typical(everywhere)
    said = f'<span class="lp-twice"><b class="lp-up">{up:,} rose</b> and <b class="lp-down">{down:,} fell</b>. </span>The typical one moved {mark(own)}, {compared(own, all_of_them, len(everywhere))}.'
    alt = f"{len(changes)} stocks by their change that day: {up} rose, {down} fell"
    return (
        f'<section class="lp lp-day"><h3>How They Did on {day}</h3><p>{said}</p><div class="lp-piles">{look.svg_image(drawing(changes, c), alt)}</div>'
        f'<div class="lp-ends"><span>Down {FURTHEST}%<i> or More</i></span><span>Each Block Is a Stock</span><span>Up {FURTHEST}%<i> or More</i></span></div></section>')


def sieve(table, rules, names, kinds=None):
    """The first picture, empty without a rule. kinds is (words, stocks) for a choice of sectors or sizes that comes before the rules."""
    start = kinds[1] if kinds else table
    said = [*([(kinds[0], len(start))] if kinds else []), *(steps(start, rules, names) if rules else [])]
    return sieve_html(len(table), said) if said else ""


def strip_html(found, total, day):
    """Both in one line above the stocks, for a phone, where they come further down. total is how many were looked through, where the page doesn't say it."""
    changes = scans.in_units(found, CHANGE).dropna()
    up, down = int((changes >= LEVEL).sum()), int((changes <= -LEVEL).sum())
    counted = f"<p><b>{len(found):,}</b> of {total:,} Stocks</p>" if total else f"<p>{day}</p>"
    if not up + down:
        return f'<div class="lp-strip">{counted}</div>' if total else ""
    return f'<div class="lp-strip">{counted}<div><span><b class="lp-up">{up:,} rose</b>, <b class="lp-down">{down:,} fell</b></span><i aria-hidden="true"><b style="flex: {up}"></b><b style="flex: {down}"></b></i></div></div>'


def styles(c):
    return f"""
.st-key-lp {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 2.4rem; align-items: stretch; padding: .3rem 0 0;}} .st-key-lp > :only-child {{grid-column: 1 / -1;}} .st-key-lp > * {{width: auto !important;}} .st-key-lp [data-testid="stHtml"]:has(.lp-sieve) {{height: 100%;}}
.lp-sieve {{height: 100%; display: flex; flex-direction: column;}} .lp-sieve ol {{flex: 1; display: flex; flex-direction: column; justify-content: space-evenly; max-height: 10.5rem;}} .lp-ends i {{font-style: normal;}} .lp-day {{container-type: inline-size;}} @container (max-width: 420px) {{.lp-ends i {{display: none;}}}}
.lp h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .5rem; padding: 0; line-height: 1.4;}} .lp p {{margin: 0; line-height: 1.6; font-size: var(--text);}}
.lp ol {{list-style: none; margin: 0; padding: 0;}} .lp li {{display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) 2.9rem; gap: .8rem; align-items: center; margin: 0; padding: .12rem 0; font-size: var(--table); line-height: 1.35;}}
.lp li i {{display: block; height: 16px; border-radius: 4px; background: {c["tint"]}; overflow: hidden;}} .lp li i b {{display: block; height: 100%; min-width: 3px; border-radius: 4px; background: {c["herd"]}; transform-origin: left; animation: lp-grow .7s cubic-bezier(.2, .7, .3, 1) both;}}
.lp li strong {{text-align: right; font-weight: 500; font-variant-numeric: tabular-nums;}} .lp .lp-last i b {{background: {c["accent"]};}} .lp .lp-last strong {{font-weight: 700; font-size: var(--block-title);}}
.lp-up {{color: {c["up"]}; font-weight: 600;}} .lp-down {{color: {company_map.board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]}; font-weight: 600;}}
.lp-flat {{color: {c["muted"]}; font-weight: 600;}} .lp b {{font-variant-numeric: tabular-nums;}}
.lp-piles {{margin-top: .5rem; border-bottom: 1px solid {c["edge"]}; line-height: 0;}} .lp-piles img {{display: block; width: 100%; height: auto; max-width: none; animation: lp-rise .8s cubic-bezier(.2, .7, .3, 1) both;}}
.lp-ends {{display: flex; justify-content: space-between; gap: .5rem; margin-top: .3rem; font-size: var(--small); color: {c["muted"]};}}
@keyframes lp-grow {{from {{transform: scaleX(0);}}}} @keyframes lp-rise {{from {{clip-path: inset(100% 0 0 0);}} to {{clip-path: inset(0);}}}}
@media (max-width: 640px) {{.st-key-lp, [data-testid="stLayoutWrapper"]:has(> .st-key-lp) {{display: contents;}} .st-key-lp > :has(.lp-day) {{order: 1;}} .st-key-lp > :has(.lp-sieve) {{order: 2;}} .lp li {{grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr) 2.6rem; gap: .6rem; padding: .1rem 0;}} .lp li span {{font-size: var(--small);}} .lp li i {{height: 12px;}} .lp h3 {{margin-bottom: .3rem;}}}} /* both come after the stocks */
.lp-strip {{display: none;}} .lp-strip {{justify-content: space-between; align-items: center; gap: 1rem; font-size: var(--table); line-height: 1.35;}} .lp-strip p {{margin: 0;}} .lp-strip > div {{flex: 0 0 9rem; text-align: right;}} .lp-strip i {{display: flex; gap: 2px; height: 7px; margin-top: .25rem;}} .lp-strip i b {{border-radius: 4px; background: {c["up"]}; min-width: 4px;}} .lp-strip i b:last-child {{background: {company_map.board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]};}} [data-testid="stElementContainer"]:has(.lp-strip) {{display: none;}}
@media (max-width: 640px) {{.lp-twice {{display: none;}} .lp-strip {{display: flex;}} [data-testid="stElementContainer"]:has(.lp-strip) {{display: block;}}}}
.lp.still :is(li i b), .lp.still img {{animation: none;}} /* page.js, where a press left the pictures as they were */
@media (prefers-reduced-motion: reduce) {{.lp li i b, .lp-piles img {{animation: none;}}}}
"""
