"""The Options page, Unusual Options in the menu: a tab with unusual trades, drawn by option_activity_view.py, and one with option strategies.

Each strategy has a few words, a drawing and a small example. ?view=strategies in the address opens their list, and
?strategy=covered-call one of them. The math is in option_strategies.py. A country without data on trades has no tabs.
"""

import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import look
import market_board
import members
import option_activity_view
import option_strategies as options
import option_tool
import tool_data as data
import visitor_tools

PARAM, STRATEGIES = "strategy", "strategies"  # what an address calls one of them, and the view of all
UNUSUAL_TAB, STRATEGIES_TAB = "Unusual Options", "Option Strategies"
SPAN = (75, 125)  # the share prices a drawing covers
TOOLS = Path(__file__).resolve().parent / "visitor_tools"
SAVE, NEXT = None, None  # fast_site/build.py puts in what saves a file of figures and the code of the page, and gives their addresses
LESSONS = {"C": "long-call", "P": "long-put"}
_part = st.components.v2.component("offherd_trades", isolate_styles=False, js=(TOOLS / "trades_start.js").read_text())
SCALE = {"us": 1, "in": 10}  # the example's share costs $100, or ₹1,000


def open_strategy(key=None):
    st.query_params.from_dict({PARAM: key} if key else {"view": STRATEGIES})


def script():
    """The Unusual Options of the finished site, visitor_tools/trades.js. What option_activity_view.py draws stays on the Streamlit site."""
    return (TOOLS / "trades.js").read_text().replace('"/* trades.css */"', json.dumps((TOOLS / "trades.css").read_text()))


def files():
    """Every figure of the page: {name: content}, with "days" holding one for each day, the newest first."""
    sessions, names, known = option_activity_view._days()[0], option_activity_view._short_name, option_activity_view._known()
    closes = option_activity_view._closes(sorted({ticker for session in sessions.values() for ticker in session["shares"]}))
    payouts, results = option_activity_view._payouts(), option_activity_view._results()
    return {
        "days": {day: option_tool.day_file(session, names, known, closes, payouts, results) for day, session in sessions.items()},
        "closes": option_tool.closes_file(sessions.values(), closes), "later": option_tool.later_file(sessions.values(), names, known, closes)}


def draw_finished():
    """The finished page: what starts the tool, and the day's most unusual contracts for search engines, browsers without scripts and the day the tool doesn't load."""
    found, days = files(), data.load("prices").index
    _part(key="trades", data={
        "next": NEXT(), "days": {day: SAVE(content) for day, content in found["days"].items()}, "closes": SAVE(found["closes"]), "later": SAVE(found["later"]),
        "saved": int((days >= option_tool.FIRST).sum()), "needed": option_tool.NEEDED, "locked": members.has_outsiders(), "strategies": f"/options/view-{STRATEGIES}", "lessons": {kind: f"/options/{PARAM}-{key}" for kind, key in LESSONS.items()}})
    # Every file of this page, the strategies too, gets these styles
    st.html("<style>@media (scripting: enabled) {.block-container:not(.older) #page:has([data-part=offherd_trades]) > :not(:has([data-part=offherd_trades])) {visibility: hidden;}}</style>")
    st.html(list_html(*next(iter(found["days"].items()))))


def list_html(day, book, count=20):
    """One contract of each of the stocks with the highest scores."""
    when, lines, shown = lambda day: f"{pd.Timestamp(day):%b} {pd.Timestamp(day).day}, {pd.Timestamp(day).year}", "", set()
    for row in sorted((dict(zip(book["fields"], row)) for row in book["rows"]), key=lambda row: -row["score"]):
        share = book["shares"][row["ticker"]]
        if share["f"] or row["ticker"] in shown or len(shown) == count:
            continue
        shown.add(row["ticker"])
        name = html.escape(share["n"])
        name = f'<a href="/stock/{html.escape(row["ticker"])}">{name}</a>' if share["k"] else name
        lines += f'<tr><th>{name}</th><td>${row["strike"]:,g} {"Call" if row["kind"] == "C" else "Put"}</td><td>{when(row["ends"])}</td><td>{row["volume"]:,}</td><td>{row["score"]:.1f}</td></tr>'
    return f"""<div class="op-list"><h2>The Most Unusual Options of {when(day)}</h2>
<p>More of these contracts traded in one day than existed before. A call gains if the share rises, a put if it falls. Who bought and who sold isn't known.</p>
<table><thead><tr><th>Company</th><th>Contract</th><th>Ends</th><th>Traded</th><th>Score of 10</th></tr></thead><tbody>{lines}</tbody></table>
<p>Information only, not advice to trade.</p></div>
<style>.op-list table {{width: 100%; border-collapse: collapse;}} .op-list :is(th, td) {{padding: .6rem .5rem .6rem 0; font-size: var(--small); text-align: left;}} .op-list td {{white-space: nowrap;}}</style>"""


def _loss_color(c):
    return market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]


def sketch(strategy):
    """The gain above the line and the loss below it, from a low share price on the left to a high one on the right.

    Drawn with the page's own colors: those of the fast site don't reach into a picture.
    """
    prices = np.linspace(*SPAN, 101)
    results = options.result(strategy, prices)
    top, bottom = max(results.max(), 0), min(results.min(), 0)
    place = lambda value: (top - value) / (top - bottom) * 100
    zero = f"{place(0):.1f}%"
    parts = ""
    for name, values in (("up", np.maximum(results, 0)), ("down", np.minimum(results, 0))):
        corners = [number for number in range(len(values)) if number in (0, len(values) - 1) or abs(values[number - 1] + values[number + 1] - 2 * values[number]) > 1e-6]
        shape = ", ".join(f"{number}% {place(values[number]):.1f}%" for number in corners)
        parts += f'<i class="op-{name}" style="clip-path: polygon(0% {zero}, {shape}, 100% {zero})"></i>'
    return f'<span class="op-draw" role="img" aria-label="Gain and loss by share price">{parts}<i class="op-zero" style="top: {zero}"></i></span>'


def _money(per_share, digits=0):
    """An amount for one contract of the example, in the visitor's currency."""
    country = country_choice.current()
    return countries.exact(per_share * SCALE[country.code] * options.SHARES, country, digits)


def _price(value):
    country = country_choice.current()
    value *= SCALE[country.code]
    return countries.exact(value, country, 0 if float(value).is_integer() else 2)


def _limit(value):
    return "No Limit" if value == options.UNLIMITED else _money(value)


def _unlimited(key):
    return options.outcome(options.STRATEGIES[key]).loss == options.UNLIMITED


def draw_style(c):
    unlimited = f":is({', '.join(f'[class*=st-key-pickline_][class*=_{key}]' for key in options.STRATEGIES if _unlimited(key))}) .short"
    st.html(f"""
<style>
.op-draw {{display: block; position: relative; width: 6rem; height: 2.2rem;}}
.op-draw i {{position: absolute; inset: 0; opacity: .7;}}
.op-draw .op-up {{background: {c["up"]};}}
.op-draw .op-down {{background: {_loss_color(c)};}}
.op-draw .op-zero {{bottom: auto; height: 1px; background: {c["muted"]};}}
{unlimited} {{color: {_loss_color(c)};}}
.st-key-op_picks {{row-gap: 0 !important;}}
.st-key-op_picks [class*="st-key-pickline_"] {{border: 0; border-radius: 10px; box-shadow: none; padding: .45rem .75rem; margin: 0 -.75rem; width: calc(100% + 1.5rem) !important; background: none;}}
.st-key-op_picks [class*="st-key-pickline_"]:hover {{background: {c["stripe"]};}}
.st-key-op_picks .list-title {{margin-top: 1.2rem; padding-bottom: .35rem; border-bottom: 1px solid {c["line"]};}}
.op-story {{display: flex; flex-direction: column; gap: 1rem;}}
.op-story :is(p, h2, h3, ol, dl, dd) {{margin: 0 !important; padding: 0;}}
.op-story h3 {{font-size: var(--text); font-weight: 600; line-height: 1.4;}}
.op-story .lead {{color: {c["muted"]}; margin-top: .2rem !important;}}
.op-try {{--at: 50%; border: 1px solid {c["line"]}; border-radius: 12px; padding: 1rem 1.1rem .9rem;}}
.op-answer {{font-size: var(--block-title); line-height: 1.4; font-variant-numeric: tabular-nums;}} .op-answer b {{font-weight: 600;}}
.op-answer .up {{color: {c["up"]};}} .op-answer .dn {{color: {_loss_color(c)};}}
.op-field {{position: relative; height: 12.5rem; margin-top: .9rem;}} .op-field img {{position: absolute; inset: 0; width: 100%; height: 100%;}}
.op-field > i {{position: absolute; top: 0; bottom: 0; width: 1px; background: {c["edge"]};}} .op-field > .now {{left: var(--at); background: {c["muted"]};}}
.op-field > b {{position: absolute; left: var(--at); top: var(--up); width: 12px; height: 12px; margin: -6px 0 0 -6px; border-radius: 50%; background: {c["ink"]}; box-shadow: 0 0 0 2px {c["surface"]};}}
.op-field u {{position: absolute; width: 9px; height: 9px; margin: -4.5px 0 0 -4.5px; border-radius: 50%; background: {c["surface"]}; box-shadow: inset 0 0 0 2px {c["ink"]};}}
.op-field span {{position: absolute; color: {c["muted"]}; font-size: var(--small); line-height: 1.2; font-variant-numeric: tabular-nums;}} .op-field .left {{left: 6px;}} .op-field .right {{right: 6px;}} .op-field .over {{transform: translateY(calc(-100% - 5px));}} .op-field .under {{transform: translateY(6px);}}
.op-try input:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -4px; border-radius: 22px;}}
.st-key-op_top details.words > summary {{display: inline-flex; align-items: center; min-height: 2.75rem; padding: 0 1rem 0 .9rem; border: 1px solid {c["edge"]}; border-radius: 99px; background: {c["surface"]}; color: {c["accent"]}; font-weight: 600;}}
.op-try input {{--track: linear-gradient(90deg, {c["up"]} var(--at), {c["line"]} var(--at)) 11px 50% / calc(100% - 22px) 4px no-repeat; appearance: none; -webkit-appearance: none; display: block; width: calc(100% + 22px); margin: 0 -11px; height: 44px; background: none; cursor: pointer; touch-action: pan-y;}} /* the line is as wide as the picture, the knob stands under its line */
.op-try input::-webkit-slider-runnable-track {{height: 44px; background: var(--track);}} .op-try input::-moz-range-track {{height: 44px; background: var(--track);}}
.op-try input::-webkit-slider-thumb {{-webkit-appearance: none; width: 22px; height: 22px; margin-top: 11px; border: 0; border-radius: 50%; background: {c["accent"]};}} .op-try input::-moz-range-thumb {{width: 22px; height: 22px; border: 0; border-radius: 50%; background: {c["accent"]};}}
.op-ends-row {{display: flex; justify-content: space-between; color: {c["muted"]}; font-size: var(--small);}}
.op-hint {{color: {c["muted"]}; font-size: var(--small); text-align: center; margin-top: .3rem !important;}}
.op-facts {{display: grid; grid-template-columns: repeat(3, auto); justify-content: space-between; gap: .8rem 1.5rem; font-variant-numeric: tabular-nums;}}
.op-facts b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 1.35;}} .op-facts em {{font-style: normal; color: {_loss_color(c)};}} .op-facts span {{color: {c["muted"]}; font-size: var(--small); display: block; line-height: 1.35;}}
.op-steps {{padding-left: 1.2rem !important; line-height: 1.6;}} .op-steps li {{font-size: var(--text); margin: 0;}}
.op-story .op-paid {{font-weight: 600; margin-top: .3rem !important;}}
.op-say {{display: grid; grid-template-columns: 7rem 1fr; gap: .5rem 1.2rem; line-height: 1.55;}} .op-say dt {{font-weight: 600; padding: 0;}} .op-say dd {{color: {c["muted"]};}}
.st-key-op_picks:has(> * > .st-key-picked) [class*="st-key-pickline_open"] {{background: {c["tint"]} !important;}}
@media (min-width: 1001px) {{.st-key-op_picks [class*="st-key-pickline_open"] {{background: {c["tint"]} !important;}} .st-key-op_picks > :has(> [class*="st-key-picked"]) > * {{position: sticky; top: calc(var(--bar) + 1rem);}}}}
@media (max-width: 1000px) {{.st-key-op_picks [class*="st-key-block_"] {{padding: .9rem 0 1.4rem;}} .op-story h2 {{display: none;}}
  .st-key-op_picks .pick {{padding-right: 1.3rem;}} .st-key-op_picks .pick::after {{content: ""; position: absolute; right: .8rem; top: calc(50% - .35rem); width: .45rem; height: .45rem; border: solid {c["soft"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} .st-key-op_picks:has(> * > .st-key-picked) [class*="st-key-pickline_open"] .pick::after {{top: calc(50% - .1rem); transform: rotate(225deg);}}}}
@media (max-width: 640px) {{.op-say {{grid-template-columns: 1fr; gap: .1rem;}} .op-say dd + dt {{margin-top: .6rem;}} .op-facts {{gap: .8rem;}} .op-field {{height: 10.5rem;}}}}
</style>
""")


def draw_help():
    blocks.words(options.TERMS, "New to Options? Learn the Words")


def draw_list(c):
    """Every strategy, grouped by what the visitor expects, with the picked one's story and example after its line."""
    asked = st.query_params.get(PARAM)
    asked = asked if asked in options.STRATEGIES else None
    groups = {view: options.by_view(view) for view in options.VIEWS}
    picked = asked or next(iter(groups.values()))[0]
    blocks.draw_list_style(c, "op_picks", len(groups) + len(options.STRATEGIES))
    with st.container(key="op_picks"):
        for view, keys in groups.items():
            st.html(f'<h2 class="list-title">{view}<span>{options.VIEWS[view]}</span></h2>')
            for key in keys:
                item, here = options.STRATEGIES[key], key == picked
                # A second tap closes it again, which a phone needs
                blocks.pick_line(key, item.name, options.IN_SHORT[key], sketch(item), here, open_strategy, args=(None if here and asked else key,))
                if here:
                    with st.container(key="picked" if asked else "picked_first"):
                        draw_strategy(key)
    blocks.show_picked(asked or "")


def _picture(prices, gains):
    """(the picture, how far from its top a gain stands in percent). The gain or loss at each share price: green above the line, red below it. In fixed colors, as those of the fast site don't reach into a picture."""
    top, bottom = max(gains.max(), 0), min(gains.min(), 0)
    room = (top - bottom) * .15
    place = lambda value: (top + room - value) / (top - bottom + 2 * room) * 200
    x = (prices - SPAN[0]) / (SPAN[1] - SPAN[0]) * 600
    line = lambda values: "L".join(f"{a:.1f} {place(b):.1f}" for a, b in zip(x, values))
    parts = "".join(f'<path d="M0 {place(0):.1f}L{line(values)}L600 {place(0):.1f}Z" fill="{color}" opacity=".2"/>'
                    for values, color in ((np.maximum(gains, 0), look.LIGHT["up"]), (np.minimum(gains, 0), market_board.FALLING["light"])))
    drawn = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 200" preserveAspectRatio="none">{parts}<path d="M0 {place(0):.1f}H600" stroke="{look.LIGHT["edge"]}" vector-effect="non-scaling-stroke"/>'
             f'<path d="M{line(gains)}" fill="none" stroke="{look.LIGHT["ink"]}" stroke-width="2.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>')
    return look.svg_image(drawn, "Gain and loss by share price"), lambda gain: round(float(place(gain)) / 2, 1)


def _try_it(item):
    """The example with a slider for the share's price on the last day. visitor_tools/options.js moves it."""
    country = country_choice.current()
    scale, prices = SCALE[country.code], np.arange(SPAN[0], SPAN[1] + 1)
    gains = options.result(item, prices) * scale * options.SHARES
    reached = options.outcome(item)
    inside = [even for even in reached.even if SPAN[0] < even < SPAN[1]]
    fine = np.unique(np.concatenate([np.linspace(*SPAN, 201), inside]))
    drawn, place = _picture(fine, options.result(item, fine) * scale * options.SHARES)
    heights = [place(value) for value in gains]
    marks = "".join(f'<u style="left:{(even - SPAN[0]) / (SPAN[1] - SPAN[0]):.1%};top:{place(0)}%"></u>' for even in inside)
    ends = "".join(
        f'<span class="{side} {"under" if gain < inner - .01 else "over"}" style="top:{where}%">{"+" if gain > 0 else "\u2212" if gain < 0 else ""}{countries.exact(abs(round(float(gain))), country, 0)}</span>'
        for side, gain, inner, where in (("left", gains[0], gains[1], heights[0]), ("right", gains[-1], gains[-2], heights[-1])))
    if abs(heights[0] - place(0)) > 15:  # room for a word at the line between gain and loss
        ends += f'<span class="left {"under" if gains[0] > 0 else "over"}" style="top:{place(0)}%">{country.sign}0</span>'
    peak = int(gains.argmax())
    if 0 < peak < len(gains) - 1 and gains[peak] > max(gains[0], gains[-1]) + .5:
        ends += f'<span class="over" style="left:{peak / (SPAN[1] - SPAN[0]):.1%};top:{heights[peak]}%">+{countries.exact(round(float(gains[peak])), country, 0)}</span>'
    start = int(options.PRICE)  # today's, so that no example opens on a win
    here = start - SPAN[0]
    about = html.escape(json.dumps({"sign": country.sign, "scale": scale, "gains": [round(float(value)) for value in gains], "up": heights}, separators=(",", ":")), quote=True)
    gain = round(float(gains[here]))
    result = f'<b data-out="result" class="{"up" if gain > 0 else "dn" if gain < 0 else ""}">{"gain" if gain > 0 else "lose" if gain < 0 else "gain or lose"} {countries.exact(abs(gain), country, 0)}</b>'
    today = (options.PRICE - SPAN[0]) / (SPAN[1] - SPAN[0])
    return (
        f'<div class="op-try" data-try="{about}" style="--at:{here / (SPAN[1] - SPAN[0]):.1%};--up:{heights[here]}%">'
        f'<p class="op-answer">If the share ends at <b data-out="price">{_price(start)}</b>, you {result}</p>'
        f'<div class="op-field">{drawn}<i style="left:{today:.1%}"></i><i class="now"></i>{marks}<b></b>{ends}</div>'
        f'<input type="range" min="{SPAN[0]}" max="{SPAN[1]}" step="1" value="{start}" aria-label="Share price when the option ends">'
        f'<p class="op-ends-row"><span>{_price(SPAN[0])}</span><span>Today {_price(options.PRICE)}</span><span>{_price(SPAN[1])}</span></p><p class="op-hint">Slide to try other prices on the last day.</p></div>')


def _steps(item):
    """What is bought and sold, and what that costs or brings in."""
    dates, premium = _dates(item), options.premium(item)
    steps = []
    for leg in item.legs:
        if leg.kind == options.SHARE:
            steps.append(f"Own {options.SHARES} shares, worth {_money(options.PRICE)}")
            continue
        later = f", ending in {leg.days} days" if dates else ""
        steps.append(f"{options.describe(leg)} with a strike of {_price(leg.strike)}{later}, for {_money(options.cost(leg) * leg.count)}")
    paid = f"You pay {_money(-premium)} for the options" if premium < 0 else f"You receive {_money(premium)} for the options"
    return '<ol class="op-steps">' + "".join(f"<li>{html.escape(step)}</li>" for step in steps) + f'</ol><p class="op-paid">{html.escape(paid)}.</p>'


def _dates(item):
    """Whether its options end on different days."""
    return len({leg.days for leg in item.legs if leg.kind != options.SHARE}) > 1


def draw_strategy(key):
    item = options.STRATEGIES[key]
    result, dates = options.outcome(item), _dates(item)
    facts = (("Biggest Gain" + (" (about)" if dates else ""), _limit(result.gain)), ("Biggest Loss", f'<em>{_limit(result.loss)}</em>'),
             ("Break-Even Price" + ("s" if len(result.even) > 1 else ""), " and ".join(_price(value) for value in result.even)))
    lot = "One contract covers 100 shares" if country_choice.current() is countries.US else "A lot of 100 shares, though real lots differ by share"
    note = f"A made-up share, with options that end in {options.DAYS} days. {lot}. The option prices come from a standard formula, not real quotes. Fees, taxes and dividends are left out."
    if any(leg.kind == options.SHARE for leg in item.legs):
        note += " Gains and losses include those on the shares."
    if dates:
        note += " The result is on the day the first option ends, with the later one still worth something."
    with blocks.block("option_story"):
        st.html(
            f'<div class="op-story"><div><h2 class="block-title">{html.escape(item.name)}</h2><p class="lead">{html.escape(item.what)}</p></div>{_try_it(item)}'
            f'<div class="op-facts">{"".join(f"<div><b>{value}</b><span>{name}</span></div>" for name, value in facts)}</div>'
            f'<div><h3>What You Do in This Example</h3>{_steps(item)}</div>'
            f'<dl class="op-say"><dt>Use It When</dt><dd>{html.escape(item.when)}</dd><dt>Watch Out</dt><dd>{html.escape(item.watch)}</dd><dt>How Hard</dt><dd>{item.level}</dd></dl></div>')
        st.caption(note)


LEAD = f"{len(options.STRATEGIES)} ways to use options, by what you think a share will do. Some can lose far more than you put in. This is not advice."


def draw_options(c):
    has_unusual = country_choice.has(UNUSUAL_TAB)
    strategies = not has_unusual or PARAM in st.query_params or st.query_params.get("view") == STRATEGIES
    finished = SAVE and not strategies and option_activity_view._days()[0]
    draw_top_style(c)
    (draw_style if strategies else option_activity_view.draw_style)(c)
    with st.container(key="op_top"):
        data.page_title(STRATEGIES_TAB if strategies else UNUSUAL_TAB, LEAD if strategies else option_activity_view.ABOUT)
        if has_unusual:
            data.page_tabs(STRATEGIES_TAB if strategies else UNUSUAL_TAB, {UNUSUAL_TAB: ("Options", {}), STRATEGIES_TAB: ("Options", {"view": STRATEGIES})})
        if strategies or not finished:
            (draw_help if strategies else option_activity_view.draw_choices)()
    if strategies:
        draw_list(c)
    elif finished:
        draw_finished()
    else:
        option_activity_view.draw_unusual_options()
    visitor_tools.draw_options_script()


def draw_top_style(c):
    """The title stands on the page itself, and the two views of the page are underlined words."""
    st.html(f"""<style>
.block-container:has(.st-key-op_top) {{padding-top: calc(var(--bar-full) + 1rem);}}
.st-key-op_top {{gap: .8rem;}}
.st-key-op_top .st-key-page_tabs {{gap: 1.6rem; border-bottom: 1px solid {c["line"]};}}
.st-key-op_top .st-key-page_tabs a {{padding: 0 .1rem; min-height: 2.75rem; border: 0; border-radius: 0; background: none !important;}}
.st-key-op_top .st-key-page_tabs a p {{font-weight: 500; color: {c["muted"]} !important;}} .st-key-op_top .st-key-page_tabs a:hover p {{color: {c["ink"]} !important;}}
.st-key-op_top .st-key-page_tab_open a {{box-shadow: inset 0 -3px 0 {c["accent"]};}} .st-key-op_top .st-key-page_tab_open a p {{color: {c["accent"]} !important;}}
</style>""")
