"""Prices, the second tab of the Markets page: every market in one table with its chart beside it, in parts from the main ones to crypto.

The lists are in market_sections.py. Below the main ones stand the best and the weakest countries, what the US government pays to borrow
and the map of all industries. India has the same parts with its own stocks in front.
"""

import html

import streamlit as st

import countries
import country_choice
import industry_map_view
import macro_engine
import macro_view as macro
import market_board
import market_groups
import market_history
import market_screen
import market_sections as sections
import market_today as market
import price_signals as signals
import research_view as research
import today_view as today
import tool_data as data
import wording

VIEW, ICON = "Prices", "sell"
MAIN, SECTORS, INDUSTRIES, WORLD, ECONOMIES, RATES, CURRENCIES, RAW, HEALTH = "Main Ones", "Sectors", "Industries", "World", "Economies", "Rates and Bonds", "Currencies", "Gold, Oil and Crypto", "Market Health"
NAMED = (("CL=F", "Oil"), ("GC=F", "Gold"), ("BTC-USD", "Bitcoin"))  # beside stocks in the sentence on top, if they moved a lot
LARGE_MOVE = .02
ENDS = 5  # countries at each end of the list


def board():
    return (today.latest() or {}).get("board") or {}


def headline(now, index):
    """What stocks did, and which of oil, gold and Bitcoin made a large move, the largest first."""
    if index not in now:
        return ""
    change = now[index]["change"]
    said = ["Stocks Barely Moved" if abs(change) < market.LITTLE_CHANGED else "Stocks Rose" if change > 0 else "Stocks Fell"]
    large = sorted(((name, now[symbol]["change"]) for symbol, name in NAMED if symbol in now and abs(now[symbol]["change"]) >= LARGE_MOVE), key=lambda one: -abs(one[1]))
    said += [f"{name} {'Rose' if move > 0 else 'Fell'} {abs(move):.0%}" for name, move in large[:2]]
    return ", ".join(said) + "."


def draw_styles(c):
    mode = "light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"
    st.html(f"""<style>
    .pr-two {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .75rem; line-height: 1.4; font-variant-numeric: tabular-nums;}} .pr-card {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 16px; padding: 1.1rem 1.2rem; min-width: 0; display: flex; flex-direction: column;}}
    .pr-card :is(h2, p, ul, li) {{margin: 0 !important; padding: 0;}} .pr-card h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.25;}} .pr-card p {{color: {c["muted"]}; font-size: var(--small);}}
    .pr-card ul {{list-style: none; padding: 0 !important; margin: .8rem 0 .9rem !important; flex: 1; display: grid; align-content: space-between;}} .pr-card li {{display: grid; grid-template-columns: 11.5rem minmax(0, 1fr) 4rem; gap: .7rem; align-items: center; padding: .25rem 0; font-size: var(--table);}}
    .pr-card li > span {{display: flex; align-items: center; gap: .55rem; font-weight: 500;}} .pr-card li i {{display: block; height: .8rem; width: calc(var(--w) * 100%); min-width: 2px; border-radius: 3px; background: {c["up"]};}} .pr-card li.pr-fell i {{background: {market_board.FALLING[mode]};}}
    .pr-card li b {{text-align: right; font-weight: 600;}} .pr-card li.pr-gap {{border-top: 1px solid {c["line"]}; margin-top: .4rem !important; padding-top: .65rem;}}
    .pr-card svg {{width: 100%; height: auto; display: block; margin: .6rem 0 .8rem; flex: 1;}} .pr-card .pr-little {{display: none;}} .pr-card svg text {{fill: {c["muted"]}; font-size: var(--small);}} .pr-card svg .pr-grid {{stroke: {c["line"]};}} .pr-card svg polyline {{fill: none; stroke-width: 2; stroke: {c["faded"]}; stroke-linejoin: round;}}
    .pr-card svg .pr-ago {{stroke: {c["muted"]}; stroke-dasharray: 5 4;}} .pr-card svg .pr-now {{stroke: {c["ink"]}; stroke-width: 3;}} .pr-card svg circle {{fill: {c["ink"]};}} .pr-card svg .pr-said {{fill: {c["ink"]}; font-weight: 600;}}
    .pr-keys {{display: flex; flex-wrap: wrap; gap: .1rem 1.1rem; margin-top: .5rem !important;}} .pr-keys span::before {{content: ""; display: inline-block; width: 1.1rem; height: 0; border-top: 3px solid {c["ink"]}; vertical-align: middle; margin-right: .4rem;}} .pr-keys span:nth-child(2)::before {{border-top: 2px dashed {c["muted"]};}} .pr-keys span:nth-child(3)::before {{border-color: {c["faded"]}; border-width: 2px;}}
    .pr-card .pr-more {{align-self: flex-start; display: inline-block; color: {c["ink"]}; font-weight: 500; font-size: var(--text); border: 1px solid {c["edge"]}; border-radius: 99px; padding: .4rem .95rem; text-decoration: none;}} .pr-card .pr-more:hover {{background: {c["tint"]};}}
    [data-testid="stVerticalBlock"]:has(> div > .pr-two) {{gap: .75rem;}}
    @media (max-width: 900px) {{.pr-two {{grid-template-columns: minmax(0, 1fr);}}}} @media (max-width: 640px) {{.pr-card {{padding: 1rem;}} .pr-card .pr-large {{display: none;}} .pr-card .pr-little {{display: block;}} .pr-card li {{grid-template-columns: 9.3rem minmax(0, 1fr) 3.6rem;}}}}
    </style>""")


def countries_html():
    """The countries whose stocks did best and worst in a year."""
    listed = [one for group in sections.COUNTRY_GROUPS for one in market_groups.markets(group)]
    found = sorted(((change, one) for one in listed if (change := (market_history.changes(one.symbol) or {}).get("year")) is not None), key=lambda each: -each[0])
    if len(found) < 2 * ENDS:
        return ""
    shown, most = found[:ENDS] + found[-ENDS:], max(abs(change) for change, _ in (*found[:1], *found[-1:])) or 1
    rows = "".join(
        f'<li class="{"pr-fell" if change < 0 else ""}{" pr-gap" if number == ENDS else ""}"><span>{market_board.icon_html(one.icon)}{html.escape(one.name)}</span><i style="--w: {abs(change) / most:.3f}"></i><b>{research.percent(change)}</b></li>'
        for number, (change, one) in enumerate(shown))
    worst, last = found[-1]
    title = f"{html.escape(found[0][1].name)} {'Rose' if found[0][0] > 0 else 'Fell'} {'the Most' if found[0][0] > 0 else 'the Least'} in a Year, {html.escape(last.name)} {'Fell the Most' if worst < 0 else 'Rose the Least'}."
    return f'<div class="pr-card"><h2>{title}</h2><p>The best and the weakest {ENDS} of {len(found)} countries, measured with funds in dollars, payouts included</p><ul>{rows}</ul><a class="pr-more" href="{market_screen.address(VIEW, WORLD)}" target="_self">See All Countries</a></div>'


def curve_drawing(curves, keys, spoken, wide, tall, kind_of):
    """The lines. A phone gets a smaller drawing of its own, so that the words on it stay as large as they are elsewhere."""
    now = curves["Now"]
    values = [row[key] for row in curves.values() for key in keys if row.notna()[key]]
    low, high = min(values) - .1, max(values) + .15
    left, right, top, bottom = 14, 46, 24, 28
    across = lambda number: left + number * (wide - left - right) / (len(keys) - 1)
    down = lambda value: top + (high - value) / (high - low) * (tall - top - bottom)
    step = .5 if high - low < 3 else 1
    steps = [number * step for number in range(int(low / step) + 1, int(high / step) + 1)]
    drawn = "".join(f'<line class="pr-grid" x1="0" x2="{wide - right + 8}" y1="{down(value):.1f}" y2="{down(value):.1f}"/><text x="{wide - 4}" y="{down(value) + 4:.1f}" text-anchor="end">{value:g}%</text>' for value in steps)
    short = lambda key: macro_engine.MATURITIES[key][0].replace(" Months", "M").replace(" Month", "M").replace(" Years", "Y").replace(" Year", "Y")
    drawn += "".join(f'<text x="{across(number):.1f}" y="{tall - 6}" text-anchor="middle">{short(key)}</text>' for number, key in enumerate(keys) if wide > 400 or number % 2 == 0)
    for label, kind in (("A Year Ago", "pr-year"), ("A Month Ago", "pr-ago"), ("Now", "pr-now")):
        if label in curves:
            drawn += f'<polyline class="{kind}" points="{" ".join(f"{across(number):.1f},{down(curves[label][key]):.1f}" for number, key in enumerate(keys) if curves[label].notna()[key])}"/>'
    for key in ("m3", "y2", "y10"):
        if key in keys:
            drawn += f'<circle cx="{across(keys.index(key)):.1f}" cy="{down(now[key]):.1f}" r="4"/><text class="pr-said" x="{across(keys.index(key)):.1f}" y="{down(now[key]) - 11:.1f}" text-anchor="middle">{now[key]:.2f}%</text>'
    return f'<svg class="{kind_of}" viewBox="0 0 {wide} {tall}" role="img" aria-label="{html.escape(spoken, quote=True)}">{drawn}</svg>'


def curve_html():
    """What the US government pays to borrow, by length of the loan: now, a month ago and a year ago."""
    rates = macro.load("rates")
    if rates.empty:
        return ""
    curves, keys = macro_engine.curves(rates), [key for key in macro_engine.MATURITIES if rates.iloc[-1].notna()[key]]
    now = curves["Now"]
    title = wording.title(macro_engine.curve_words(now)[0])
    spoken = ", ".join(f"{macro_engine.MATURITIES[key][0]} {now[key]:.2f}%" for key in keys)
    return (
        f'<div class="pr-card"><h2>{html.escape(title)}.</h2><p>What the US government pays a year to borrow, by length of the loan, on {macro.day_text(rates.index[-1])}</p><p class="pr-keys">{"".join(f"<span>{label}</span>" for label in curves)}</p>'
        f'{curve_drawing(curves, keys, spoken, 600, 300, "pr-large")}{curve_drawing(curves, keys, spoken, 340, 220, "pr-little")}<a class="pr-more" href="{market_screen.address(VIEW, RATES)}" target="_self">See All Rates and Bonds</a></div>')


def draw_main(colors):
    country = country_choice.current()
    key, index = ("main", "^GSPC") if country is countries.US else ("in_main", "^NSEI")
    now, snapshot = board(), today.latest()
    note = f"{market.priced_at(snapshot)}. Press a row for its chart." if snapshot else ""
    sections.draw_section(key, colors, headline(now, index), note)
    draw_styles(colors)
    if cards := countries_html() + curve_html():
        st.html(f'<div class="pr-two">{cards}</div>')
    industry_map_view.draw(colors)


def draw_stocks(colors):
    """Indexes and kinds of stocks, and what the indexes and sectors returned over one to ten years."""
    country = country_choice.current()
    sections.draw_section("us" if country is countries.US else "in", colors)
    if returns := market_screen.returns_html(board(), country):
        st.html(market_screen.styles(colors))
        st.html(returns)


def draw_sectors(colors):
    sections.draw_section("sectors" if country_choice.current() is countries.US else "in_sectors", colors)


def draw_industries(colors):
    """The map of all industries, and what else we know about each in a table."""
    import markets_view  # it builds its views from this file
    industry_map_view.draw(colors)
    groups = signals.group_strength(data.core_table() if country_choice.current() is countries.US else data.scan_table(), "industry")
    if len(groups):
        with st.expander(f"All {len(groups)} Industries in a Table"):
            markets_view.group_table(groups, "Industry")


def draw_world(colors):
    sections.draw_section("world", colors)


def draw_rates(colors):
    """All that is about interest: the US curve, bonds, other countries, the gaps between rates and which risks paid off."""
    macro.draw_curve(colors)
    sections.draw_section("bonds", colors)
    macro.draw_world_rates(colors)
    macro.draw_gaps(colors)
    sections.draw_drivers(colors)


def draw_currencies(colors):
    sections.draw_section("currencies", colors)


def draw_raw(colors):
    sections.draw_section("raw", colors)


def parts(stocks, health=None):
    """{the name of a part: what draws it}. stocks is what the country's own stocks are called."""
    return {
        MAIN: draw_main, stocks: draw_stocks, SECTORS: draw_sectors, INDUSTRIES: draw_industries, WORLD: draw_world, ECONOMIES: macro.draw_economies,
        RATES: draw_rates, CURRENCIES: draw_currencies, RAW: draw_raw, **({HEALTH: health} if health else {}),
    }
