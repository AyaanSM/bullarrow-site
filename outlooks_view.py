"""What the Company Changed on US stock pages: its forecast for the year in its newest results next to the one before. outlooks.py has the rules."""

import html

import streamlit as st

import outlooks as rules

INF = float("inf")


def title(name):
    return f"What {name} Changed in Its Forecast"


def _named(line, lines):
    """An item inside a sentence. Its basis is only said where the same item stands there twice and moved differently."""
    split = len({other.turn for other in lines if other.item == line.item}) > 1
    item = line.item[0].lower() + line.item[1:] if line.item[1:2].islower() and not line.item.startswith("Real Estate") else line.item  # FFO stays FFO
    return f"{line.basis} {item}" if split and line.basis else item


def _join(parts):
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"


def headline(page, name):
    month = f"{page.before:%B}"
    by = {way: list(dict.fromkeys(_named(line, page.lines) for line in page.lines if line.turn == way)) for way in (rules.HIGHER, rules.LOWER, rules.SAME, rules.NARROWER, rules.WIDER)}
    moved = [f"{word} {_join(by[way])}" for way, word in ((rules.HIGHER, "higher"), (rules.LOWER, "lower")) if by[way]]
    rest = [text.format(_join(by[way])) for way, text in ((rules.SAME, "the same forecast for {}"), (rules.NARROWER, "a narrower range with the same middle for {}"), (rules.WIDER, "a wider range with the same middle for {}")) if by[way]]
    if not moved:
        return " ".join([f"Compared with {month}, {name} gives {_join(rest)}.", *page.notes])
    said = f"{name} now expects {' but '.join(moved)} than in {month}."
    return " ".join([said, *([f"It gives {_join(rest)}."] if rest else []), *page.notes])


def _marker(line):
    """The newer range on the older one. An open end ("at least") runs to the edge."""
    ends = [value for value in (*line.was, *line.now) if value != INF]
    low, high = min(ends), max(ends)
    width = (high - low) or 1
    at = lambda value: 100 if value == INF else 12 + 76 * ((value - low) / width if high > low else .5)
    kind = "" if line.good is None else " up" if line.good else " down"

    def bar(span, name):
        left, right = at(span.low), at(span.high)
        return f'<i class="{name}" style="left:{left:.1f}%;width:{right - left:.1f}%"></i>' if right > left else f'<i class="{name} dot" style="left:{left:.1f}%"></i>'
    return f'<span class="ol-mark" aria-hidden="true">{bar(line.was, "was")}{bar(line.now, "now" + kind)}</span>'


def _figure(text):
    return html.escape(text[0].upper() + text[1:])


def _row(line, before, filed):
    kind = "" if line.good is None else ' class="up"' if line.good else ' class="down"'
    basis = f"<small>{html.escape(line.basis[0].upper() + line.basis[1:])}</small>" if line.basis else ""
    return (f'<tr><th scope="row">{html.escape(line.item)}{basis}</th><td class="ol-old" data-when="{before}">{_figure(line.old)}</td><td class="ol-new" data-when="{filed}">{_figure(line.new)}</td>'
            f'<td class="ol-way"><b{kind}>{line.turn}</b></td><td class="ol-draw">{_marker(line)}</td></tr>')


def draw(page, name, c):
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    before, filed = f"{page.before:%B}", f"{page.filed:%B}"
    day = lambda when: f"{when:%B} {when.day}, {when.year}"
    adjusted = " Adjusted figures leave out costs and gains that the company calls unusual." if any("adjusted" in line.basis for line in page.lines) else ""
    st.html(f"""<style>
.ol {{color: {c["ink"]}; font-size: var(--text); line-height: 1.5;}} .ol p {{margin: 0;}} .ol .ol-say {{font-size: var(--block-title); font-weight: 600; line-height: 1.4;}} .ol .ol-sub, .ol .ol-small {{color: {c["muted"]};}} .ol .ol-sub {{margin-top: .3rem;}}
.ol table {{width: 100%; margin: 1.1rem 0 0; border-collapse: collapse; font-variant-numeric: tabular-nums;}} .ol :is(th, td) {{padding: .6rem 0 .6rem 1rem; border: 0; border-bottom: 1px solid {c["rule"]}; background: none; color: {c["ink"]}; font-size: var(--text); font-weight: 400; text-align: right; vertical-align: middle; white-space: nowrap;}}
.ol thead th {{color: {c["muted"]}; font-size: var(--small);}} .ol :is(th:first-child, .ol-way, .ol-draw) {{text-align: left;}} .ol th:first-child {{padding-left: 0; white-space: normal;}} .ol th small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.35;}}
.ol .ol-new {{font-weight: 600;}} .ol b {{font-weight: 600;}} .ol .up {{color: {c["up"]};}} .ol .down {{color: {down};}} .ol .ol-way {{padding-left: 1.6rem;}} .ol .ol-draw {{width: 30%;}}
.ol-mark {{display: block; position: relative; height: 1.5rem;}} .ol-mark i {{position: absolute; border-radius: 6px;}} .ol-mark .was {{top: .1rem; height: 1.3rem; background: {c["bars"]};}} .ol-mark .now {{top: .5rem; height: .5rem; background: {c["ink"]};}}
.ol-mark .now.up {{background: {c["up"]};}} .ol-mark .now.down {{background: {down};}} .ol-mark .was.dot {{width: 8px; margin-left: -4px;}} .ol-mark .now.dot {{width: 12px; height: 12px; margin-left: -6px; top: calc(.75rem - 6px); border-radius: 50%;}}
.ol .ol-small {{margin-top: 1rem; font-size: var(--small);}} .ol a {{color: {c["link"]}; text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 640px) {{.ol thead, .ol .ol-draw {{display: none;}} .ol table, .ol tbody {{display: block;}} .ol tr {{display: grid; grid-template-columns: 1fr 1fr; gap: .35rem .8rem; padding: .8rem 0; border-bottom: 1px solid {c["rule"]};}} .ol :is(th, td) {{padding: 0 !important; border: 0; text-align: left;}}
.ol .ol-way {{grid-area: 1 / 2; text-align: right !important;}} .ol :is(.ol-old, .ol-new)::before {{content: attr(data-when); display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400; line-height: 1.35;}} .ol .ol-new {{text-align: right;}}}}
</style><div class="ol"><p class="ol-say">{html.escape(headline(page, name))}</p><p class="ol-sub">Its own forecast for {html.escape(page.period)}, in its results of {day(page.filed)} next to those of {day(page.before)}.</p>
<table><thead><tr><th>It Expects</th><th>{before}</th><th>{filed}</th><th class="ol-way">Change</th><th class="ol-draw">Now, on the Range of {before}</th></tr></thead><tbody>{"".join(_row(line, before, filed) for line in page.lines)}</tbody></table>
<p class="ol-small">Higher and lower compare the middle of each range.{adjusted} A forecast is the company’s own opinion, not a promise, and a higher one doesn’t say where the stock goes. We read these lines in both filings; it may forecast more than is shown here.
Source: {html.escape(name)} at the SEC, <a href="{page.links[1]}" target="_blank" rel="noopener">{day(page.filed)}</a> and <a href="{page.links[0]}" target="_blank" rel="noopener">{day(page.before)}</a>.</p></div>""")
