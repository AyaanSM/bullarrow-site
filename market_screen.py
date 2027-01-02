"""Overview, the first tab of the Markets page, for both countries: what the market did, its main indexes, how many stocks took part, what
each index returned over longer times, a map of the largest companies, and three findings that lead to Research.

Python writes the page with the prices of the last snapshot, about a minute old. On bullarrow.com fast_site/prices.js then renews
the main markets every 15 seconds in the USA and lights up those that changed.
"""

import contextlib
import html

import pandas as pd
import streamlit as st

import blocks
import chart_tool
import company_map
import country_choice
import countries
import live_marks as live
import market_board as board
import market_groups
import market_history
import market_today as market
import research_engine as engine
import research_view as research
import site_chart
import story_view
import today_view as today
import tool_data as data
import visitor_tools

VIEW = "Overview"
HEALTH = "Market Health"
HEALTH_PAGE = "/what-happens-next?part=market&show=health"
TALL = 100  # the height of the small drawings on Home, which are stretched to their box
EDGE = 5  # what stays free above and below their line
LITTLE = .005  # an index that moves less than this moved a little
MOST = .55  # from this share on, most stocks went one way
CHART_HEIGHT = 330
LATE = "Small Companies, the fear gauge and the 10-year rate are about 15 minutes late."  # measured on 2026-12-28 in trading hours
# The markets of the row, the first of which has the chart and the headline. The first four are the indexes of the table
ROW = {
    "us": (("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow 30"), ("^RUT", "Small Companies"), ("^VIX", "Fear Gauge"), ("^TNX", "10-Year Rate")),
    "in": (("^NSEI", "Nifty 50"), ("^BSESN", "Sensex"), ("NIFTYMIDCAP150.NS", "Midcap 150"), ("^CRSLDX", "Nifty 500"), ("^INDIAVIX", "Fear Gauge"), ("INR=X", "US Dollar")),
}
SECTORS = {"us": "sectors", "in": "in_sectors"}
STOCKS = {"us": "US Stocks", "in": "Indian Stocks"}
PERIODS = {
    "1 Day": "day", "1 Month": "month", "3 Months": "quarter", "This Year": "year_to_date", "1 Year": "year",
    "3 Years, a Year": "years3", "5 Years, a Year": "years5", "10 Years, a Year": "years10",
}
SCALES = {"day": 1, "month": 3, "quarter": 5}  # how much larger a usual change is than that of a day, for the color of a return
YEARS = 8  # the same for a year and longer
NOTES = {
    "us": ("Prices only, without dividends.", "Measured with funds, payouts included."),
    "in": ("Prices only, without dividends.", "The exchange's own numbers, without dividends."),
}


def address(part="", view=""):
    """A part of this tab, or another tab. Market Health is on Risk Monitor in the USA since January 2, 2027."""
    if part == HEALTH and country_choice.current() is countries.US:
        return HEALTH_PAGE
    return f"markets?{f'part={part}' if part else f'view={view}'}".replace(" ", "+")


def place(value, low, high):
    """How far down a small drawing a price is. fast_site/prices.js has the same sum."""
    return TALL / 2 if high <= low else EDGE + (high - value) / (high - low) * (TALL - 2 * EDGE)


def styles(colors):
    down = board.FALLING["light" if colors["surface"] == "#ffffff" else "dark"]
    return f"""<style>
    .st-key-overview {{gap: .75rem; font-variant-numeric: tabular-nums;}}
    .ov {{color: {colors["ink"]}; line-height: 1.4; font-variant-numeric: tabular-nums;}} .ov :is(h1, h2, h3, p, ul, li, dl, dd) {{margin: 0 !important; padding: 0; letter-spacing: -.01em;}} .ov ul {{list-style: none; padding: 0 !important;}}
    .ov h1 {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em;}} .ov h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3;}}
    .ov a {{color: inherit; text-decoration: none;}} .ov a:is(:hover, :focus-visible) {{color: {colors["accent"]}; text-decoration: underline; text-underline-offset: 3px;}}
    .ov small, .ov-note {{color: {colors["muted"]}; font-size: var(--small);}}
    .mw-fresh {{color: {colors["muted"]}; font-size: var(--text);}} .mw-fresh b {{font-weight: 600; color: {colors["ink"]};}}
    .mw-fresh::before {{content: ""; display: inline-block; width: .55rem; height: .55rem; border-radius: 50%; background: {colors["edge"]}; margin-right: .5rem;}} .mw-fresh.mw-on::before {{background: {colors["up"]};}} .mw-fresh.mw-on b {{color: {colors["up"]};}}
    .ov-card {{background: {colors["surface"]}; border: 1px solid {colors["line"]}; border-radius: 16px; padding: 1rem 1.1rem;}}
    .ov-up {{color: {colors["up"]};}} .ov-down {{color: {down};}} .ov-flat {{color: {colors["muted"]};}} .ov .ov-calm {{color: {colors["ink"]};}}
    .ov-row {{display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); padding: .85rem 0;}}
    .ov-row a {{display: block; padding: 0 1.1rem; border-left: 1px solid {colors["line"]}; min-width: 0;}} .ov-row a:first-child {{border-left: 0;}} .ov-row a:is(:hover, :focus-visible) {{text-decoration: none;}} .ov-row a:hover small {{text-decoration: underline;}}
    .ov-row small {{display: block; white-space: nowrap;}} .ov-row b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.25; letter-spacing: -.02em; color: {colors["ink"]};}} .ov-row i {{display: inline-block; font-style: normal; font-weight: 600; font-size: var(--text); margin-top: .15rem;}}
    .ov-row i:is(.ov-up, .ov-down, .ov-flat):not(.ov-calm) {{padding: .05rem .5rem; border-radius: 6px; color: {colors["on_tag"]};}} .ov-row i.ov-up:not(.ov-calm) {{background: {colors["tag_up"]};}} .ov-row i.ov-down:not(.ov-calm) {{background: {colors["tag_down"]};}} .ov-row i.ov-flat:not(.ov-calm) {{background: {colors["tag_flat"]};}}
    {company_map.styles(colors)} .ov .cm-top a {{font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}} .ov .cm-map a:is(:hover, :focus-visible) {{text-decoration: none;}}
    .ov-bars li {{display: grid !important; grid-template-columns: minmax(0, 10rem) minmax(0, 1fr) 3.6rem; gap: .5rem !important; align-items: center; border: 0 !important; padding: .24rem 0 !important; font-size: var(--small) !important; line-height: 1.25;}} .ov-bars u {{display: block; height: .95rem; width: var(--w); min-width: 2px; border-radius: 0 4px 4px 0; background: {colors["mark"]};}} .ov-bars li:has(.ov-up) u {{background: {colors["up"]};}} .ov-bars li:has(.ov-down) u {{background: {down};}} .ov-bars b {{text-align: right;}}
    .ov td.heat, .ov td.heat span {{color: {colors["on_map"]};}} .ov td.heat {{font-weight: 600; border: 2px solid {colors["surface"]}; border-radius: 6px;}}
    .st-key-ov_middle [data-testid="stColumn"] > div {{height: 100%;}} .st-key-block_ov_chart {{padding: .7rem .9rem; border-radius: 16px;}} .st-key-block_ov_health {{padding: 1rem 1.1rem; border-radius: 16px;}}
    .ov-health h2 + ul {{margin-top: .2rem !important;}} .ov-health ul + h2 {{margin-top: 1rem !important;}}
    .ov .ov-pair {{display: flex; justify-content: space-between; margin-top: .5rem !important; font-size: var(--text);}} .ov-pair b {{font-weight: 700;}}
    .ov-share {{display: block; height: .55rem; border-radius: 9px; overflow: hidden; background: {down}; margin: .3rem 0 .6rem;}} .ov-share u {{display: block; height: 100%; background: {colors["up"]}; border-right: 2px solid {colors["surface"]};}}
    .ov-health li {{display: flex; justify-content: space-between; gap: 1rem; border-top: 1px solid {colors["line"]}; padding: .5rem 0 !important; font-size: var(--text);}} .ov-health li b {{font-weight: 600; white-space: nowrap;}} .ov-health .ov-note {{margin-top: .6rem !important;}} .ov-health .ov-of {{margin: -.3rem 0 .6rem !important;}}
    .ov-returns input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}}
    .ov-chips {{display: flex; gap: .4rem; margin: .5rem 0 .3rem;}} .ov-chips label {{position: relative; cursor: pointer; font-size: var(--text); font-weight: 500; border: 1px solid {colors["line"]}; border-radius: 99px; padding: .3rem .85rem;}}
    .ov-chips label:has(:checked) {{background: {colors["tint"]}; color: {colors["accent"]}; border-color: {colors["accent"]};}} .ov-chips label:has(:focus-visible) {{outline: 2px solid {colors["accent"]}; outline-offset: 2px;}}
    .ov-list {{display: none;}} {"".join(f'.ov-returns:has([value="{name}"]:checked) .ov-list-{name} {{display: block;}}' for name in ("indexes", "sectors"))}
    .ov-swipe {{overflow-x: auto; scrollbar-width: none;}} .ov table {{width: 100%; border-collapse: collapse; margin: 0; font-size: var(--table);}}
    .ov :is(td, th) {{border: 0; border-top: 1px solid {colors["line"]}; border-left: 1px solid {colors["line"]}; padding: .5rem .85rem; text-align: right; white-space: nowrap; font-weight: 500; line-height: 1.35;}}
    .ov thead th {{border-top: 0; font-size: var(--small); font-weight: 400; color: {colors["muted"]};}} .ov tr > th:first-child {{border-left: 0; padding-left: 0; text-align: left; color: {colors["ink"]};}} .ov-returns .ov-note {{margin-top: .5rem !important;}}
    .ov-finds {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: .6rem;}} .ov-finds > div {{padding: 0 1.1rem; border-left: 1px solid {colors["line"]}; display: flex; flex-direction: column;}} .ov-finds > div:first-child {{border-left: 0; padding-left: 0;}}
    .ov-finds h3 {{font-size: var(--text); font-weight: 600; line-height: 1.35;}} .ov-finds p {{color: {colors["muted"]}; font-size: var(--text); margin: .2rem 0 .4rem !important;}} .ov-finds a {{color: {colors["accent"]}; font-weight: 500; font-size: var(--text); margin-top: auto;}}
    @media (max-width: 900px) {{
      .st-key-ov_middle [data-testid="stHorizontalBlock"] {{flex-direction: column; gap: .75rem;}} .st-key-ov_middle [data-testid="stColumn"] {{width: 100%; flex: 1 1 auto;}}
      .ov-finds {{grid-template-columns: minmax(0, 1fr);}} .ov-finds > div {{border-left: 0; border-top: 1px solid {colors["line"]}; padding: .8rem 0;}} .ov-finds > div:first-child {{border-top: 0; padding-top: 0;}} .ov-finds > div:last-child {{padding-bottom: 0;}}
      .ov-swipe {{-webkit-mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent);}} .ov :is(td, thead th):last-child {{padding-right: 2.2rem;}}
      .ov tr > th:first-child {{position: sticky; left: 0; z-index: 1; background: {colors["surface"]}; min-width: 6.6rem; max-width: 7.6rem; white-space: normal;}}
    }}
    @media (max-width: 640px) {{
      .ov-row {{grid-template-columns: repeat(3, minmax(0, 1fr)); row-gap: .9rem;}} .ov-row a {{padding: 0 .3rem 0 .75rem;}} .ov-row a:nth-child(4) {{border-left: 0;}} .ov-row b {{font-size: var(--block-title);}} .ov-row i {{font-size: var(--table);}}
      .ov-card {{padding: .9rem .85rem;}} .ov-card.ov-row {{padding: .85rem 0;}} .st-key-block_ov_chart {{padding: .6rem;}} .st-key-block_ov_health {{padding: .9rem .85rem;}} .ov-chips label {{padding: .65rem .95rem;}} .ov-finds a {{padding: .5rem 0 .1rem;}}
    }}
    </style>"""


# ---------------------------------------------------------------- words

def headline(change, counts, is_open):
    """What the market did, in a few words. It says so when most stocks went the other way."""
    up, moved = counts["up"], max(counts["up"] + counts["down"], 1)
    if abs(change) < market.LITTLE_CHANGED:
        return "The Market Is Almost Flat" if is_open else "The Market Barely Moved"
    rose = change > 0
    first = f"The Market Is {'Up' if rose else 'Down'}" if is_open else f"The Market {'Rose' if rose else 'Fell'}"
    if (moved - up if rose else up) / moved >= MOST:
        return f"{first}, Most Stocks {'Are Down' if rose else 'Are Up'}" if is_open else f"{first}, Most Stocks {'Fell' if rose else 'Rose'}"
    return f"{first}{' a Little' if abs(change) < LITTLE else ''}"


def minus(text):
    return text.replace("-", "−")


def move_html(symbol, kind, row, tag="i", alone=False, digits=2):
    """Today's change. The fear gauge and interest rates have no color, because their rise is neither good nor bad."""
    way = board.direction_of(kind, row)
    text = board.change_text(kind, row) + (" points" if kind == "yield" else "") if digits == 2 else returns_text(row["change"])
    return f'<{tag} class="ov-{way}{" ov-calm" if market_groups.is_calm(symbol) else ""}"{live.move(symbol, alone)}>{minus(text)}</{tag}>'


def returns_text(change):
    return "0.0%" if abs(change) < .0005 else f"{change:+.1%}"


# ---------------------------------------------------------------- the blocks

def head_html(snapshot, table, change, state, note):
    is_on = state["open"] and not state["late"]
    taken = f' data-taken="{html.escape(snapshot["taken"])}"' if snapshot else ""
    live_on = " data-open" if state["open"] and country_choice.current() is countries.US else ""
    return (
        f'<div class="ov"><h1 class="page-title">{headline(change, market.breadth(table), state["open"])}</h1>'
        f'<p class="mw-fresh{" mw-on" if is_on else ""}"{taken}{live_on}><b>{state["label"]}.</b> <span>{html.escape(state["detail"])}</span></p>{f"<small>{note}</small>" if note else ""}</div>'
    )


def row_html(prices, country):
    cells = ""
    for symbol, name in ROW[country.code]:
        row = prices.get(symbol)
        if not row or row.get("price") is None or row.get("change") is None:
            continue
        kind = {"^TNX": "yield"}.get(symbol, "number")
        text = f"{row['price']:.2f}%" if kind == "yield" else f"{'₹' if symbol == 'INR=X' else ''}{countries.grouped(row['price'], 2, country)}"
        to = address("Rates and Bonds") if kind == "yield" else address("Currencies, Gold and Oil") if symbol == "INR=X" else f"{address(STOCKS[country.code])}#index={html.escape(symbol.strip('^'))}"
        cells += f'<a href="{to}" target="_self"><small>{html.escape(name)}</small><b><span{live.price(symbol)}>{text}</span></b>{move_html(symbol, kind, row)}</a>'
    return f'<div class="ov"><section class="ov-card ov-row" aria-label="Main Markets">{cells}</section></div>' if cells else ""


def sectors_html(prices, country):
    """Every sector as a bar, best first."""
    known = sorted((one for one in market_groups.markets(SECTORS[country.code]) if (prices.get(one.symbol) or {}).get("change") is not None), key=lambda one: -prices[one.symbol]["change"])
    if len(known) < 4:
        return ""
    most = max(max(abs(prices[one.symbol]["change"]) for one in known), .005)
    rows = "".join(f'<li>{html.escape(one.name)}<u style="--w: {abs(prices[one.symbol]["change"]) / most:.0%}"></u>{move_html(one.symbol, "number", prices[one.symbol], "b")}</li>' for one in known)
    up = sum(board.direction(prices[one.symbol]["change"]) == "up" for one in known)
    down = sum(board.direction(prices[one.symbol]["change"]) == "down" for one in known)
    title = f"All {len(known)} Sectors {'Rose' if up else 'Fell'}" if len(known) in (up, down) else f"{up} of {len(known)} Sectors Rose"
    return f'<h2>{title}</h2><ul class="ov-bars">{rows}</ul>'


def health_html(table, prices, country, day):
    """How many stocks took part, and how each sector did. day is that of the prices. The part Market Health has the averages, highs and lows."""
    counts = market.breadth(table)
    share = counts["up"] / max(counts["up"] + counts["down"], 1)
    out = (
        f'<h2><a href="{address(HEALTH)}" target="_self">Market Health</a></h2><p class="ov-pair"><span><b class="ov-up">{counts["up"]:,}</b> Rose</span><span><b class="ov-down">{counts["down"]:,}</b> Fell</span></p>'
        f'<i class="ov-share" aria-hidden="true"><u style="width: {share:.1%}"></u></i>'
        f'<p class="ov-note ov-of">Of {counts["total"]:,} {"large US" if country is countries.US else "Indian"} stocks{f", {research.day_name(pd.Timestamp(day))}" if day else ""}</p>'
    )
    out += sectors_html(prices, country)
    return f'<div class="ov ov-health">{out}</div>'


def returns_table(markets, prices, zone):
    """One row per (symbol, name) with its changes up to the newest price, and the newest day of any of them."""
    rows, newest = "", None
    for symbol, name in markets:
        now = prices.get(symbol)
        day = pd.Timestamp(now["time"], unit="s", tz="UTC").tz_convert(zone).tz_localize(None).normalize() if now and now.get("time") else None
        found = market_history.key_figures(data.load_bars(symbol), now if day is not None else None, day)
        if not found:
            continue
        newest = max(newest or found["until"], found["until"])
        cells = ""
        for period in PERIODS.values():
            change = now["change"] if period == "day" and now else found[period]
            if change is None:
                cells += '<td class="ov-flat">n/a</td>'
                continue
            kind, style = company_map.heat(change, SCALES.get(period, YEARS))
            if period == "day":
                cells += f'<td class="{kind}" style="{style}">{move_html(symbol, "number", {"change": change}, "span", True, 1)}</td>'
            else:
                cells += f'<td class="{kind}" style="{style}">{minus(returns_text(change))}</td>'
        rows += f'<tr><th scope="row">{html.escape(name)}</th>{cells}</tr>'
    head = "".join(f'<th scope="col">{name}</th>' for name in PERIODS)
    return f'<div class="ov-swipe"><table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>' if rows else "", newest


def returns_html(prices, country):
    chips = lists = ""
    groups = (("indexes", "Indexes", ROW[country.code][:4]), ("sectors", "Sectors", [(one.symbol, one.name) for one in market_groups.markets(SECTORS[country.code])]))
    for (key, title, markets), note in zip(groups, NOTES[country.code]):
        table, until = returns_table(markets, prices, country.zone)
        if table:
            chips += f'<label><input type="radio" name="ov-returns" value="{key}"{"" if chips else " checked"}>{title}</label>'
            lists += f'<div class="ov-list ov-list-{key}">{table}<p class="ov-note">{note} Through {research.day_name(until)}.</p></div>'
    return f'<div class="ov ov-card ov-returns"><h2>Returns</h2><div class="ov-chips" role="radiogroup" aria-label="Returns of">{chips}</div>{lists}</div>' if chips else ""


# ---------------------------------------------------------------- what the index doesn't show

SPANS = {"Day": "On {day}", "Week": "In the week to {day}", "Month": "In the month to {day}", "3 Months": "In the three months to {day}"}


def findings(found, table, country):
    """Up to three (title, text, the part of Research that has more), from what research_view.measured() found."""
    out, words, surfaces = [], research.INDEXES[country.code], found["surfaces"]
    if surfaces:
        name = research.first_period(surfaces)
        part = surfaces[name]
        span, up, total, fell = SPANS[name].format(day=research.day_name(part["until"])), part["up"], part["total"], part["index"] < 0
        whose = f"the {words['name']}'s {total:,}" if words["stock"].startswith("of") else f"{total:,} Indian"
        most = "Most Stocks Rose" if up / total > .53 else "Most Stocks Fell" if up / total < .47 else "Half of the Stocks Rose"
        flat = abs(part["index"]) < .001
        title = f"{most} While the Index {'Barely Moved' if flat else 'Fell' if fell else 'Rose'}" if engine.surprise(part) > .03 or flat else f"{most}, Like the Index"
        out.append((title, f"{span}, {up:,} of {whose} stocks went up.", "Under the Surface", "surface"))
        points = part["points"]
        if points is not None and len(points) > 1:
            company = lambda place: html.escape(research.short_name(table["company"].get(points.index[place], points.index[place])))
            first, digits = points.iloc[0], 1 if abs(points.iloc[0]) >= .5 else 2
            size = lambda value: f"{abs(value):.{digits}f} points"
            out.append((
                f"{company(0)} Alone {'Added' if first > 0 else 'Took Off'} {abs(first):.{digits}f} Points",
                f"The index {'rose' if first > 0 else 'fell'} {abs(part['index']):.1%} in that time. {company(1)} comes next with {size(points.iloc[1])}, by our estimate.", "Under the Surface", "surface",
            ))
        elif len(part["sizes"]) > 1:
            (largest, _, one, _), (_, _, other, _) = part["sizes"][0], part["sizes"][-1]
            out.append((
                f"{'Large' if one > other else 'Small'} Companies Did Better", f"{one:.0%} of the {largest.lower()} rose in that time, {'but only' if one > other else 'and'} {other:.0%} of the smallest group.", "Under the Surface", "surface",
            ))
    if len(found["rows"]):
        score = engine.scores(found["rows"])
        score = score.reindex(columns=[key for key in research.signal_keys(found["rows"], country) if key in score])
        name = engine.most_divided(score)
        out.append((f"{html.escape(research.SHORT.get(name, name))}: Signals That Disagree", research.sector_title(name, found["rows"].loc[name], score.loc[name], country), "Signals for Every Sector", "sectors"))
    return out


def findings_html(found, table, country):
    rows = "".join(f'<div><h3>{title}</h3><p>{text}</p><a href="{address("", research.VIEW)}#{anchor}" target="_self">{more}</a></div>' for title, text, more, anchor in findings(found, table, country))
    return f'<div class="ov ov-card"><h2>What the Index Doesn’t Show</h2><div class="ov-finds">{rows}</div></div>' if rows else ""


# ---------------------------------------------------------------- the page

@st.fragment
def draw_chart(index, colors):
    """The stories of the four large indexes, and on a second tab any market that the visitor picks in the chart, which changes nothing else on the page. India has the second alone."""
    stories = data.index_stories() if country_choice.current() is countries.US else []
    with st.container(key="story_box") if stories else contextlib.nullcontext():
        if stories:
            dark = site_chart._dark(colors)
            story_view.draw_style(colors, dark)
            story_view.draw_indexes(stories)
        with st.container(key="chart_of_markets"):
            draw_all_markets(index, colors)
    if stories:
        story_view.draw_script()


def draw_all_markets(index, colors):
    """The chart of any market, with all its tools."""
    choices = site_chart.market_choices()
    listed = {symbol for group in choices.values() for symbol in group}
    picked = st.session_state.get("ov_picked")
    drawn = site_chart.stock(
        picked if picked in listed else index, colors, "ov_chart", change=lambda symbol: st.session_state.update(ov_picked=symbol), height=CHART_HEIGHT, store="market", start={"range": "6M", "indicators": []},
        choices=choices, search=False, desk=True, grow=True, moves=True, alone=True, quotes=site_chart.market_prices(sorted(listed)),
    )
    if not drawn:
        st.caption("There are no past prices for this one yet.")


def draw(colors, prices, table, day):
    """prices is {symbol: its newest price}, table has each stock's change, and day is the day of both without a snapshot."""
    country, snapshot = country_choice.current(), today.latest()
    st.html(styles(colors))
    if snapshot:
        state = market.freshness(snapshot, today.now())
        day = market.session_date(snapshot)
    else:
        state = {"label": "Market Closed", "detail": f"Closing prices of {day:%B} {day.day}, {day.year}.", "open": False, "late": False}
        day = pd.Timestamp(day).date()
    index = ROW[country.code][0][0]
    change = prices[index]["change"] if index in prices else table["change"].median()
    with st.container(key="overview"):
        st.html(head_html(snapshot, table, change, state, LATE if state["open"] and country is countries.US else ""))
        st.html(row_html(prices, country))
        if snapshot:
            st.html(f'<div class="ov ov-card">{company_map.market_html(table, data.load("stocks"), country, day, today.now(), chart_tool.UP[False], chart_tool.DOWN[False])}</div>')
        with st.container(key="ov_middle"):
            left, right = st.columns([7, 3], gap="small")
            with left, blocks.block("ov_chart", fill=True):
                draw_chart(index, colors)
            with right, blocks.block("ov_health", fill=True):
                st.html(health_html(table, prices, country, day))
        st.html(returns_html(prices, country))
        st.html(findings_html(research.measured(), data.scan_table(), country))
    with st.expander("How Fresh These Prices Are"):
        st.markdown(METHOD[country.code])
    visitor_tools.draw_day_script()
    if snapshot:
        today.watch_for_news(snapshot["taken"])


def draw_us(colors):
    snapshot, table = today.latest(), data.scan_table()
    prices = dict((snapshot or {}).get("board") or {})
    for symbol, _ in ROW["us"]:
        if symbol not in prices and (past := market_history.changes(symbol)):
            closes = data.load_bars(symbol)["close"].dropna()
            prices[symbol] = {"price": past["price"], "change": past["day"], "points": float(closes.iloc[-1] - closes.iloc[-2])}
    draw(colors, prices, market.stock_table(snapshot) if snapshot else table.assign(change=table["return1d"]), data.load("prices").index.max())


METHOD = {
    "us": """
- **On bullarrow.com the main markets are renewed about every 15 seconds** while the New York Stock Exchange is open, and stocks about once a minute. Elsewhere all of them are renewed about once a minute.
- **Some prices reach us late.** Yahoo Finance gives interest rates, the small companies index and the fear gauge about 15 minutes late.
- **The fear gauge and interest rates have no green or red**, because a rise is neither good nor bad by itself.
- **Rose and fell** counts the 1,200 largest and most-traded companies on BullArrow.

Prices are for information only. Don't trade on them.
""",
    "in": """
- **Prices are usually one to two minutes old** while the exchange is open, from 9:15 AM to 3:30 PM Indian time. Yahoo Finance promises them only within 15 minutes.
- **The fear gauge has no green or red**, because a rise is neither good nor bad by itself.
- **Rose and fell** counts the Indian companies covered here.

Prices are for information only. Don't trade on them.
""",
}
