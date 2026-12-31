"""Draws the charts of Top Investors: a row of faces or logos, and below it the story of the open one, see investor_story.py. The other ones are on the
page already, so a press only changes what is seen. visitor_tools/held.js draws the charts and changes them.

The past quarters come from the private files of investor_past_view.py. Without those, or in a browser's own Python, nothing is drawn.
"""

import html
import json
import sys

import pandas as pd
import streamlit as st

import investor_past_view as past
import investor_story
import story_chart
import tool_data as data
import visitor_tools

SHOWN = 10  # stocks of one investor
OWN = 2  # words of a firm's name that its own shares have too


def _write(text):
    return html.escape(str(text), quote=True)


def _paid(ticker):
    bars = data.load_bars(ticker)
    if not len(bars):
        return None
    payouts = data.load_payouts(ticker)
    return story_chart.paid_prices(bars, payouts) if payouts is not None else bars


def is_ready():
    return sys.platform != "emscripten" and past.load() is not None


def is_own(firm, name):
    """Whether a stock is the investor's own company, as Icahn Enterprises is for Carl Icahn."""
    return " ".join(firm.split()[:OWN]).lower() == " ".join(name.split()[:OWN]).lower()


@st.cache_data(show_spinner=False, max_entries=300)
def _holding(cik, firm, ticker, name, first, whole, version):
    _, _, _, shares, _, quarters = past.load()
    own = past.of(shares, cik)
    sent = sorted(set(own["quarter"]) | set(past.of(past.load()[0], cik)["quarter"]) & set(quarters))
    count = own[own["id"].eq(ticker)].groupby("quarter")["shares"].sum().reindex(sent).fillna(0)
    count.index = pd.to_datetime(count.index)
    return investor_story.of(firm, name, count, first, whole, _paid(ticker), data.load_periods(ticker))


def stories(cik, firm, short, most=SHOWN, funds=()):
    """[(ticker, short name, part of the portfolio, the row of the largest stocks, story)] of an investor's largest stocks, the largest first. short writes a name."""
    out = []
    if not is_ready():
        return out
    _, _, owned, _, _, quarters = past.load()
    for row in past.of(owned, cik).sort_values("value", ascending=False).itertuples():
        name = short(row.ticker, row.name)
        if row.ticker and row.ticker not in funds and not is_own(firm, name):
            story = _holding(cik, firm, row.ticker, name, row.first, bool(row.whole) and row.first == quarters[0], data.bars_version())
            if story:
                out.append((row.ticker, name, row.part, row, story))
        if len(out) == most:
            break
    return out


@st.cache_data(show_spinner=False, max_entries=60)
def crowd(ticker, name, counts, of_all, version):
    """counts is a tuple of (quarter, bought, sold)."""
    if sys.platform == "emscripten":
        return None
    table = pd.DataFrame(counts, columns=["quarter", "bought", "sold"])
    return investor_story.crowd(name, table.set_index(pd.to_datetime(table["quarter"])), of_all, _paid(ticker), data.load_periods(ticker))


def count(shares):
    """228M shares."""
    for size, sign in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if shares >= size * .9995:
            return f"{shares / size:.{0 if shares / size >= 99.95 else 1}f}{sign}"
    return f"{shares:,.0f}"


def last_quarter(story):
    """What happened to the stock in the newest report, in a word or two, and its color."""
    changed = story["changed"]
    if changed is None:
        return "New", "hs-up"
    if abs(changed) < .005:
        return "No Change", ""
    if changed > 10:
        return "10×+ More", "hs-up"
    return f"{abs(changed):.0%} {'More' if changed > 0 else 'Less'}", "hs-up" if changed > 0 else "hs-down"


def _chart(story):
    keep = {name: story[name] for name in ("firm", "from", "to", "last", "candles", "held", "crowd", "mark", "peak", "figure", "bars") if name in story}
    return f'<div class="hs-chart" data-held="{_write(json.dumps(keep, ensure_ascii=False, separators=(",", ":")))}"></div>'


def facts(rows):
    """rows of (what, figure, class)."""
    return '<dl class="hs-facts">' + "".join(f'<div><dt>{_write(what)}</dt><dd{f" class={style}" if style else ""}>{figure}</dd></div>' for what, figure, style in rows) + "</dl>"


def panel(story, below, level=2):
    """The sentence, what it means and the chart. below is HTML that stands under the words."""
    return f'<div class="hs-words"><h{level}>{_write(story["head"])}</h{level}><p>{_write(story["means"])}</p>{below}</div>{_chart(story)}'


def draw(items, label, side=False, note=""):
    """The first item is open. items are (HTML of the button, HTML of the panel). side puts the buttons in a list beside the panel on a wide screen."""
    buttons = "".join(f'<button type="button" aria-pressed="{"true" if not i else "false"}">{button}</button>' for i, (button, _) in enumerate(items))
    panels = "".join(f'<section class="hs-panel"{"" if not i else " hidden"}>{inside}</section>' for i, (_, inside) in enumerate(items))
    st.html(f'<div class="ti-page hs{" hs-side" if side else ""}">' + (f'<div class="hs-who" role="group" aria-label="{_write(label)}">{buttons}</div>' if len(items) > 1 else "") + f'<div class="hs-open">{panels}</div>{f"""<details class="hs-note"><summary>How This Is Counted</summary><p>{note}</p></details>""" if note else ""}</div>')
    visitor_tools.draw_held_script()


def draw_style(c, down):
    st.html(f"""<style>
.hs {{--hs-up: {c["up"]}; --hs-down: {down}; --hs-ink: {c["ink"]}; --hs-muted: {c["muted"]}; --hs-line: {c["line"]}; --hs-faint: {c["stripe2"]}; --hs-same: {c["herd"]}; --hs-bars: {c["bars"]}; --hs-back: {c["surface"]};}}
.hs-who {{display: flex; gap: .3rem; overflow-x: auto; scrollbar-width: none; margin: .5rem -.4rem 1.1rem; padding: .3rem .4rem 0;}}
.hs-who button {{flex: 1 0 5.4rem; max-width: 8rem; display: flex; flex-direction: column; align-items: center; gap: .45rem; padding: .3rem .1rem .55rem; font: inherit; font-size: var(--small); line-height: 1.25; color: {c["muted"]}; background: none; border: 0; border-bottom: 3px solid transparent; cursor: pointer; text-align: center;}}
.hs-who button:hover {{color: {c["ink"]};}} .hs-who [aria-pressed="true"] {{color: {c["ink"]}; font-weight: 600; border-color: {c["accent"]};}} .hs button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px; border-radius: 8px;}}
.hs-who .face {{width: 62px !important; height: 62px !important; margin: 0 !important;}} .hs-who [aria-pressed="true"] .face {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}} .hs-who .logo {{width: 40px; height: 40px; margin: 0; border-radius: 9px;}}
.hs-panel {{display: grid; grid-template-columns: minmax(0, 4fr) minmax(0, 8fr); gap: 1rem 2.6rem;}} .hs-panel[hidden] {{display: none;}}
.ti-page.hs h2, .ti-page.hs h3 {{margin: 0; padding: 0; font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.22; text-wrap: balance;}} .hs-words {{display: flex; flex-direction: column;}} .hs-words > p {{margin: .8rem 0 1rem !important; line-height: 1.6;}}
.hs-facts {{margin: 0;}} .hs-facts div {{display: flex; justify-content: space-between; gap: 1rem; padding: .55rem 0; border-top: 1px solid {c["line"]}; font-size: var(--table);}} .hs-facts dt {{color: {c["muted"]};}} .hs-facts dd {{margin: 0; font-weight: 600; text-align: right; font-variant-numeric: tabular-nums;}} .hs-up {{color: {c["up"]};}} .hs-down {{color: {down};}}
.hs-words > a:last-child {{align-self: flex-start; padding-top: 1rem; text-decoration: underline !important;}}
.hs-chart {{position: relative; min-height: 440px; min-width: 0;}} .hs-chart svg {{display: block; width: 100%; overflow: visible; touch-action: pan-y;}} .hs-chart text {{font-family: inherit; font-size: var(--small); fill: {c["muted"]}; font-variant-numeric: tabular-nums;}} .hs-chart .name {{fill: {c["ink"]}; font-weight: 600;}} .hs-chart .strong {{fill: {c["ink"]}; font-weight: 600;}} .hs-chart .bought {{fill: {c["up"]}; font-weight: 600;}} .hs-chart .sold {{fill: {down}; font-weight: 600;}}
.hs-tip {{position: absolute; top: 0; pointer-events: none; background: {c["ink"]}; color: {c["surface"]}; border-radius: 8px; padding: 4px 10px; font-size: var(--small); line-height: 1.45; white-space: nowrap; font-variant-numeric: tabular-nums;}}
.hs-note {{margin: .9rem 0 0 !important; color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}} .hs-note summary {{min-height: 2.75rem; line-height: 2.75rem; cursor: pointer;}} .hs-note p {{margin: 0 0 .5rem !important;}}
.hs-owners {{list-style: none; margin: 0 !important; padding: 0 !important;}} .hs-owners li {{display: flex; justify-content: space-between; align-items: center; gap: .8rem; margin: 0; padding: .5rem 0; border-top: 1px solid {c["line"]}; font-size: var(--table);}} .hs-owners .face {{width: 32px !important; height: 32px !important;}} .hs-owners > li > span {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}} .hs-owners > li > span small {{display: block; font-weight: 400;}}
@media (min-width: 1001px) {{
  .hs-side {{display: grid; grid-template-columns: 17rem minmax(0, 1fr); gap: 2.4rem;}} .hs-side .hs-who {{display: grid; grid-auto-rows: 1fr; margin: 0; padding: 0; overflow: visible;}} .hs-side .hs-note {{grid-column: 1 / 3; margin-top: 0 !important;}}
  .hs-side .hs-who button {{display: grid; grid-template-columns: 30px minmax(0, 1fr) auto; gap: .7rem; width: 100%; max-width: none; min-height: 3.35rem; padding: .3rem .7rem; text-align: left; font-size: var(--table); border: 0; border-bottom: 1px solid {c["line"]}; color: {c["ink"]};}} .hs-side .hs-who .logo {{width: 28px; height: 28px; border-radius: 6px;}} .hs-side .hs-who small {{display: block; font-weight: 400;}}
  .hs-side .hs-who [aria-pressed="true"] {{background: {c["tint"]}; box-shadow: inset 3px 0 {c["accent"]};}} .hs-side .hs-who button:hover {{background: {c["tint"]};}} .hs-side .hs-panel {{grid-template-columns: minmax(0, 1fr);}} .hs-side .hs-facts {{display: grid; grid-template-columns: repeat(3, 1fr);}} .hs-side .hs-facts div {{display: block; border: 0; border-left: 1px solid {c["line"]}; padding: 0 1rem;}} .hs-side .hs-facts div:first-child {{border: 0; padding-left: 0;}} .hs-side .hs-facts dd {{text-align: left;}}
}}
.hs-who small {{color: {c["muted"]}; font-size: var(--small);}} .hs-who em {{font-style: normal; font-variant-numeric: tabular-nums;}}
@media (max-width: 1000px) {{.hs-panel {{grid-template-columns: minmax(0, 1fr);}} .hs-side .hs-who :is(small, em) {{display: none;}}}}
@media (max-width: 640px) {{
  .hs:not(.hs-side) .hs-facts {{display: none;}}  /* the list of investors comes sooner. The investor's own page has them */
  .hs-who {{margin: .3rem -1.2rem .8rem; padding: .3rem 1.2rem 0; gap: 0;}} .hs-who button {{flex: 0 0 4.7rem;}} .hs-who .face {{width: 54px !important; height: 54px !important;}}
  .ti-page.hs h2, .ti-page.hs h3 {{font-size: var(--block-title); line-height: 1.35;}} .hs-words {{display: contents;}} .hs-words > :is(h2, h3) {{order: 0;}} .hs-chart {{order: 1; min-height: 390px;}} .hs-words > p {{order: 2; margin: 0 !important;}} .hs-words > :is(dl, ul) {{order: 3;}} .hs-words > a:last-child {{order: 4; padding-top: 0;}} .hs-panel {{gap: .7rem;}}
}}
</style>""")
