"""The Market Dashboard: its two rows of buttons, and the views of market health, industries and past returns.

VIEWS holds every view and its parts, so a page without one of them only has to leave it out there. India's are in indian_market_view.py.
"""

from functools import partial
from typing import NamedTuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import calendar_view as calendar
import chart_tool
import industry_map_view
import listings_view
import macro_view as macro
import market_look as look
import market_screen
import market_today
import market_sections as sections
import movers_view
import payouts_view
import price_signals as signals
import pulse_view as pulse
import our_record_view
import reports_view
import research_view as research
import results_week_view
import site_chart
import tables
import today_view as today
import tool_data as data
import what_moves_view
import wording
from dashboard_view import draw_method, draw_top

AVERAGES = {"200-Day Average": "above200", "50-Day Average": "above50", "20-Day Average": "above20"}


def describe(last, before):
    share = last["above200"]
    if share >= 0.6:
        mood = "Most of the market is rising."
    elif share >= 0.4:
        mood = "The market is split."
    else:
        mood = "Most of the market is falling."
    change = (share - before["above200"]) * 100
    moved = "about the same as" if abs(change) < 2 else f"{abs(change):.0f} points {'more' if change > 0 else 'fewer'} than"
    return mood, (
        f"{share:.0%} of stocks trade above their 200-day average, {moved} a month ago. "
        "When only a few large companies carry an index, this number falls first."
    )


def extremes_figure(breadth, pair, colors):
    """A green bar up and a red bar down for each day. pair is (columns, names), the rising side first."""
    figure = go.Figure()
    for column, name, sign, color in zip(*pair, (1, -1), (chart_tool.UP[False], chart_tool.DOWN[False])):
        figure.add_bar(x=breadth.index, y=sign * breadth[column], name=name, marker={"color": color, "line": {"width": 0}}, customdata=breadth[column], hovertemplate="%{customdata:.0f}")
    text = {"color": colors["muted"]}
    figure.update_layout(
        height=350, barmode="relative", bargap=.15, margin={"t": 8, "r": 8, "b": 8, "l": 8}, hovermode="x unified", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", dragmode=False,
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0, "font": text}, hoverlabel={"bgcolor": colors["surface"], "font": {"color": colors["ink"]}},
    )
    most = int(breadth[list(pair[0])].to_numpy().max())
    step = max(int(round(most / 2, 1 - len(str(max(most // 2, 1))))), 1)  # one round number on each side of zero, without its minus sign
    ticks = [n * step for n in range(-(most // step), most // step + 1)]
    figure.update_xaxes(showgrid=False, tickfont=text, fixedrange=True, automargin=True)
    figure.update_yaxes(gridcolor=colors["line"], zerolinecolor=colors["edge"], tickvals=ticks, ticktext=[f"{abs(tick):g}" for tick in ticks], tickfont=text, fixedrange=True, automargin=True)
    return figure


def draw_breadth(breadth, colors, intro):
    last, before = breadth.iloc[-1], breadth.iloc[-min(22, len(breadth))]
    mood, detail = describe(last, before)
    with intro:
        data.page_title(mood, detail)
        tiles = st.container(key="kpis").columns(4)
        tiles[0].metric("Above 200-Day Average", f"{last['above200']:.0%}", f"{(last['above200'] - before['above200']) * 100:+.0f} pts in a month", delta_color="off")
        tiles[1].metric("Above 50-Day Average", f"{last['above50']:.0%}", f"{(last['above50'] - before['above50']) * 100:+.0f} pts in a month", delta_color="off")
        tiles[2].metric("New Yearly Highs", f"{last['highs']:.0f}", help="Stocks that closed at a 52-week high on the last trading day")
        tiles[3].metric("New Yearly Lows", f"{last['lows']:.0f}", help="Stocks that closed at a 52-week low on the last trading day")

        blocks.words([
            ("200-Day Average", "The average price of the past 200 trading days. Trading above it is a simple sign that a stock is rising"),
            ("50-Day Average", "The same over 50 trading days, so it turns sooner"),
            ("New Yearly Highs", "Stocks at their highest closing price in a year"),
            ("New Yearly Lows", "Stocks at their lowest closing price in a year"),
        ])

    left, right = st.columns(2)
    with left, blocks.block("breadth", "Share of Stocks Above Their Average", "A higher value means that more of the market is rising.", fill=True):
        name = st.segmented_control("Average", list(AVERAGES), default="200-Day Average", required=True, label_visibility="collapsed", key="breadth_average")
        share = (breadth[[AVERAGES[name]]] * 100).set_axis([f"Above {name}"], axis=1)
        site_chart.lines(share, colors, "breadth_line", unit="%", together=False, height=320, digits=0, candles=True)
    with right, blocks.block("extremes", "Stocks Making Extreme Moves", "How many moved up and how many moved down each day.", fill=True):
        kind = st.segmented_control(
            "Moves", ["Yearly Highs and Lows", "Days of 4% or More"], default="Yearly Highs and Lows", required=True,
            label_visibility="collapsed", key="breadth_moves",
        )
        pair = (("highs", "lows"), ("New Highs", "New Lows")) if kind.startswith("Yearly") else (("up4", "down4"), ("Up 4% or More", "Down 4% or More"))
        blocks.draw_figure(extremes_figure(breadth, pair, colors), key="breadth_moves_chart", config={"displayModeBar": False})


def percent_columns(names):
    return {name: st.column_config.NumberColumn(format="%.1f%%") for name in names}


def group_table(groups, first):
    tables.draw(
        pd.DataFrame({
            first: groups.index, "Stocks": groups["stocks"], "Strength": groups["strength"],
            "1 Month": groups["return1m"] * 100, "3 Months": groups["return3m"] * 100, "1 Year": groups["return1y"] * 100,
            "In an Uptrend": groups["above200"] * 100, "Sales Growth": groups["revenueGrowth"] * 100,
            "Profit Growth": groups["incomeGrowth"] * 100, "Forward P/E": groups["forwardPE"],
        }),
        hide_index=True, row_height=36, placeholder="n/a", height=36 * (min(len(groups), 14) + 1) + 3,
        column_config={
            "Strength": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f", color="primary", help="Median return rank of its stocks, from 0 to 100"),
            **percent_columns(["1 Month", "3 Months", "1 Year", "Sales Growth", "Profit Growth"]),
            "In an Uptrend": st.column_config.NumberColumn(format="%.0f%%", help="Share of its stocks above their 200-day average"),
            "Forward P/E": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    note = "Every figure is the median stock, so one giant can't decide a whole group."
    if first == "Industry":
        note += " Industries with fewer than five stocks here are left out."
    st.caption(note)
    blocks.words([
        ("Strength", blocks.explain("Strength")), ("In an Uptrend", "Share of its stocks above their 200-day average price"),
        ("Sales Growth", blocks.explain("Revenue Growth")), ("Forward P/E", blocks.explain("Forward P/E")),
    ])


def draw_groups(table):
    with blocks.block("groups", "How Each Group Is Doing", "The groups with the strongest prices come first."):
        by = st.segmented_control("Group By", ["Sectors", "Industries"], default="Sectors", required=True, label_visibility="collapsed", key="group_by")
        column = "sector" if by == "Sectors" else "industry"
        if table[column].notna().any():
            group_table(signals.group_strength(table, column), "Sector" if by == "Sectors" else "Industry")
        else:
            data.missing("fetch_data.py")


def draw_health(breadth, colors, intro):
    if breadth.empty:
        with intro:
            data.page_title("Market Health", "How many stocks are taking part in the market's moves.")
            data.missing("fetch_data.py")
        return
    draw_breadth(breadth, colors, intro)
    st.caption(
        f"Counts cover the {int(breadth['stocks'].iloc[-1]):,} largest and most-traded stocks, not the whole exchange, "
        f"through {breadth.index.max():%B %d, %Y}. Today's list is used for past dates, so companies that failed "
        "or were bought are missing."
    )


def draw_health_view(colors):
    draw_health(data.load("breadth"), colors, blocks.block("intro"))


class View(NamedTuple):
    icon: str
    parts: dict  # {name: function that draws it}. A view with one part has no second row of buttons


def _section(key):
    return partial(sections.draw_section, key)


def draw_research(colors):
    snapshot = today.latest()
    now = market_today.stock_table(snapshot) if snapshot else None
    research.draw(colors, now, snapshot)
    if snapshot:
        today.watch_for_news(snapshot["taken"])


def draw_industries(colors):
    """The map of all industries, and what else we know about each in a table."""
    industry_map_view.draw(colors)
    groups = signals.group_strength(data.core_table(), "industry")
    if len(groups):
        with st.expander(f"All {len(groups)} Industries in a Table"):
            group_table(groups, "Industry")


def draw_us_stocks(colors):
    """What the market did, its indexes and sectors, and every industry: all that is about US prices, in one place."""
    look.draw_styles(colors)
    draw_top(colors)
    sections.draw_section("us", colors)
    with st.container(key="rw_page"):
        draw_industries(colors)
    draw_method()


WORLD = {"Stock Markets": _section("world"), "Economies": macro.draw_economies}
RATES = {
    "US Rates": macro.draw_curve, "Other Countries": macro.draw_world_rates, "Rate Gaps": macro.draw_gaps,
    "Bond Returns": _section("bonds"), "What Drives Bonds": sections.draw_drivers,
}


def _one_of(choices, colors):
    """A part that is about one subject and has a few pictures of it, of which one shows at a time."""
    wanted = st.session_state.get("show", st.query_params.get("show"))
    st.session_state["show"] = wanted if wanted in choices else next(iter(choices))  # the last part's choice means nothing here
    choices[switch("Show", list(choices), "show")](colors)


FIRST, CALENDAR = market_screen.VIEW, "Calendar"
STOCKS = "US Stocks"  # a part of the Overview
VIEWS = {
    FIRST: View("sell", {
        market_screen.VIEW: market_screen.draw_us,
        STOCKS: draw_us_stocks,
        "World": lambda colors: _one_of(WORLD, colors),
        "Rates and Bonds": lambda colors: _one_of(RATES, colors),
        "Currencies, Gold and Oil": _section("money"),
        "Market Health": draw_health_view,
    }),
    research.VIEW: View(research.ICON, {research.VIEW: draw_research}),
    what_moves_view.VIEW: View(what_moves_view.ICON, {what_moves_view.VIEW: what_moves_view.draw}),
    CALENDAR: View("calendar_month", {
        results_week_view.VIEW: calendar.draw_results,
        reports_view.VIEW: reports_view.draw,
        our_record_view.VIEW: our_record_view.draw,
        payouts_view.VIEW: payouts_view.draw,
        listings_view.VIEW: listings_view.draw,
    }),
    "Big Movers": View("swap_vert", {movers_view.VIEW: movers_view.draw_movers, movers_view.NEWS: movers_view.draw_news}),
    pulse.VIEW: View(pulse.ICON, {pulse.VIEW: pulse.draw_pulse}),
}
OLD_VIEWS = {  # names in addresses from before, and where they are now
    "Prices": (FIRST, None),
    "Today": (FIRST, None), "Dashboard": (FIRST, None), "Other Markets": (FIRST, None), "Past Returns": (FIRST, STOCKS), "News": ("Big Movers", "News"), "News and Dates": ("Big Movers", "News"),
    "Market Health": (FIRST, "Market Health"), "Sectors and Industries": (FIRST, STOCKS), "US Stocks": (FIRST, STOCKS), "World": (FIRST, "World"),
    "Rates and Bonds": (FIRST, "Rates and Bonds"), "Currencies and Commodities": (FIRST, "Currencies, Gold and Oil"),
}
OLD_PARTS = {  # parts that went elsewhere than the rest of their view. None is for those that went along
    **{part: (FIRST, part) for part in (STOCKS, "Indian Stocks", "World", "Rates and Bonds", "Currencies, Gold and Oil")}, "Whole Market": (FIRST, None),
    "Past Returns": (FIRST, STOCKS), "Market Health": (FIRST, "Market Health"), "Economies": (FIRST, "World"), "Bonds": (FIRST, "Rates and Bonds"), "What Drives Bonds": (FIRST, "Rates and Bonds"),
    "Results Week": (CALENDAR, results_week_view.VIEW),
    "All Markets": (FIRST, None), "Currencies and Commodities": (FIRST, "Currencies, Gold and Oil"), "Interest Rates": (FIRST, "Rates and Bonds"),
    **dict.fromkeys(("Sectors", "Industries", "Kinds of Stocks"), (FIRST, STOCKS)),
    **dict.fromkeys(("World Indexes", "Countries", "Yield Curve", "World Rates", "Rate Gaps", "Currencies", "Commodities")),
}
OLD_SHOWS = {  # old parts that are now one of the pictures of a part
    "Economies": "Economies", "World Rates": "Other Countries", "Rate Gaps": "Rate Gaps", "Bonds": "Bond Returns", "What Drives Bonds": "What Drives Bonds",
}
MOVED_WITHIN = (CALENDAR,)  # views that kept their name while some of their parts moved


def moved(view, part=""):
    """(view, part) that an address from before leads to now, or None for one that is still right."""
    if view in OLD_VIEWS or view in MOVED_WITHIN and part not in VIEWS[view].parts and OLD_PARTS.get(part):
        return OLD_PARTS.get(part) or OLD_VIEWS.get(view)


def other_addresses(views=VIEWS):
    """[(an old address, the one that it opens)] for the fast site, both as {name: value}, with addresses that name the first view or a view's first part."""
    asked = lambda view, part=None, show=None: {"view": view} | ({"part": part} if part else {}) | ({"show": show} if show else {})
    now = lambda view, part, show=None: asked(view, part, show) if part in list(views[view].parts)[1:] else asked(view)
    old = [(asked(view, part), now(*moved(view, part or ""), OLD_SHOWS.get(part))) for view in (*OLD_VIEWS, *MOVED_WITHIN) for part in (None, *OLD_PARTS) if moved(view, part or "")]
    rows = [({"view": pulse.VIEW, pulse.PARAM: row}, now(*there)) for row, there in pulse.ELSEWHERE.items()] if views is VIEWS else []  # India's Pulse still has them
    return old + rows + [(asked(FIRST), asked(FIRST))] + [(asked(name, part), now(name, part)) for name, view in views.items() for part in list(view.parts)[:None if name == FIRST else 1]]


def go_to(view, part=None):
    """Runs when a button to another view is clicked."""
    st.session_state["view"] = view
    if part:
        st.session_state["part"] = part


def follow_old_link():
    """Addresses from before a view was renamed or moved still open the right one."""
    data.renew_address("view", "part", "movers")
    asked = wording.title(st.query_params.get("view", ""))
    if now := moved(asked, part := wording.title(st.query_params.get("part", ""))):
        go_to(*now)
        if part in OLD_SHOWS:
            st.session_state["show"] = OLD_SHOWS[part]
    elif not asked and "movers" in st.query_params and "view" not in st.session_state:
        go_to("Big Movers")


def switch(label, options, key, shown=str):
    """A row of choices. The choice is kept in the address, so a link or the Back button returns to it."""
    with st.container(key=f"mk_{key}s"):
        return st.segmented_control(label, options, default=options[0], required=True, format_func=shown, label_visibility="collapsed", key=key, bind="query-params")


def tab_grid(columns="auto auto auto"):
    """On a phone the page's tabs stand in rows, so that none hides behind a swipe."""
    return f"""@media (max-width: 640px) {{
      .st-key-mk_views [data-testid="stButtonGroup"] > div {{display: grid; width: 100%; grid-template-columns: {columns}; gap: 0 .8rem; justify-content: space-between; justify-items: start;}}
      .st-key-mk_views, .st-key-mk_views :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"]) {{width: 100% !important;}}
      .st-key-mk_views button {{min-height: 2.75rem; padding: 0 .1rem !important;}}
    }}"""


# One look for each job: the views of the page are underlined words, and every smaller choice is a pill in one row, which a phone swipes.
PILLS = ":is(.st-key-mk_parts, .st-key-mk_shows)"
OPEN = 'button:is([aria-checked="true"], [data-testid*="Active"])'


def draw_styles(colors):
    st.html(f"""<style>
    .block-container:has(.st-key-mk_views) {{max-width: 1560px; padding-top: calc(var(--bar-full) + .5rem);}}
    .st-key-mk_views {{border-bottom: 1px solid {colors['line']};}}
    .st-key-mk_views [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; gap: 1.6rem;}}
    .st-key-mk_views button {{flex: 0 0 auto; background: transparent !important; border: 0 !important; border-radius: 0 !important; margin: 0 !important; min-height: 2.75rem; padding: 0 .1rem !important;}}
    .st-key-mk_views button p {{font-size: var(--text); font-weight: 500; white-space: nowrap; color: {colors['muted']};}}
    .st-key-mk_views button:hover p {{color: {colors['ink']};}}
    .st-key-mk_views {OPEN} {{box-shadow: inset 0 -3px 0 {colors['accent']} !important;}} .st-key-mk_views {OPEN} p {{color: {colors['accent']};}}
    {tab_grid()}
    {PILLS} [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: .4rem;}}
    {PILLS} button {{flex: 0 0 auto; border: 1px solid {colors['line']} !important; border-radius: 99px !important; min-height: 2.1rem; padding: .3rem .85rem; margin: 0 !important; background: {colors['surface']};}}
    {PILLS} button p {{font-size: var(--text); font-weight: 500; white-space: nowrap;}}
    {PILLS} {OPEN} {{background: {colors['tint']} !important; border-color: {colors['accent']} !important;}} {PILLS} {OPEN} p {{color: {colors['accent']};}}
    @media (max-width: 640px) {{
      {PILLS} button p {{font-size: var(--table);}} {PILLS} button {{min-height: 2.75rem;}}
      {PILLS}, {PILLS} :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"]) {{width: 100% !important; min-width: 0;}}
      .st-key-mk_parts {{margin-right: -.75rem; width: calc(100% + .75rem) !important;}} .st-key-mk_parts [data-testid="stButtonGroup"] > div {{padding-right: 1rem;}} /* up to the edge of the screen, so that a cut-off name shows that there is more */
    }}
    [data-testid="stVerticalBlock"]:has(> div > .st-key-mk_views) {{gap: .75rem;}}
    [data-testid="stLayoutWrapper"]:has(> .st-key-mk_open) {{position: absolute;}}
    .ms-head p {{color: {colors['muted']}; font-size: var(--text); line-height: 1.45; margin: 0;}}
    .ms-head .page-title {{font-size: var(--number); margin: 0 0 .15rem; line-height: 1.15;}}
    [class*="st-key-block_ms_"], :is(.st-key-block_curve, .st-key-block_gaps, .st-key-block_economies, .st-key-block_world_rates, [class*="st-key-block_cal_"]) {{padding: 1.1rem 1.2rem; gap: .7rem;}}
    @media (max-width: 900px) {{
      :is([class*="st-key-block_ms_"], .st-key-block_curve, .st-key-block_gaps, .st-key-block_economies, .st-key-block_world_rates) [data-testid="stHorizontalBlock"]:has([class*="st-key-chart_"]) {{flex-direction: column; gap: .6rem;}}
      [data-testid="stHorizontalBlock"]:has([class*="st-key-chart_"]) > [data-testid="stColumn"] {{width: 100%; flex: 1 1 auto;}}
      [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([class*="st-key-chart_"]) {{order: -1;}}
    }}
    @media (max-width: 640px) {{[class*="st-key-block_ms_"], [class*="st-key-block_cal_"], :is(.st-key-block_curve, .st-key-block_gaps, .st-key-block_economies, .st-key-block_world_rates) {{padding: .85rem;}}}}
    </style>""")


def draw_markets(colors, views=VIEWS):
    """views are those of the visitor's country."""
    follow_old_link()
    draw_styles(colors)
    view = switch("View", list(views), "view")
    parts = views[view].parts
    if view != pulse.VIEW:
        pulse.close()
    part = next(iter(parts))
    if len(parts) > 1:
        wanted = st.session_state.get("part", st.query_params.get("part"))
        st.session_state["part"] = wanted if wanted in parts else part  # the last view's part means nothing here
        part = switch("Part", list(parts), "part", lambda name: "All Markets" if name == view else name)  # not the name of the tab once more
    with st.container(key="mk_open"):
        blocks.show_open(f"{view}/{part}")
    parts[part](colors)
