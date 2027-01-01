"""Every market on one screen: tabs, a list to pick from, and one chart that follows the pick.

    market_explorer.draw("home", colors, height=340)

The chart shows one market with candles, a tab's first one until a visitor picks another in the list or in the chart
itself. A second click on it, or the button below the chart, compares the tab's main markets. key keeps the choices of two pages apart. Which markets
there are is listed in market_groups.py, and market_board.py draws the list. The dashboard's other views pass their own
tabs, and periods=True, which lists what each market did over a month and a year too.
"""

import html
from typing import NamedTuple

import pandas as pd
import streamlit as st

import country_choice
import live_marks as live
import market_board
import market_groups
import market_history
import site_chart
import today_view as today
import tool_data as data


class Tab(NamedTuple):
    title: str
    groups: tuple  # keys of market_groups.GROUPS, drawn below each other
    compared: tuple  # the first is what the chart opens with, and all are what it compares, at most four so that the lines can be told apart
    wide: bool = False  # for indexes: more figures for each, in a table as wide as the block, with the chart below it


# Small groups share a tab, so that the list is about as tall as the chart. The fear gauge and Bitcoin would flatten the
# other lines, the yen is quoted the other way around, and the change of a rate in percent of itself misleads, so
# those only show when picked.
TABS = {
    "us": Tab("US Stocks", ("us", "styles"), ("^GSPC", "^DJI", "^NDX", "^RUT")),
    "sectors": Tab("Sectors", ("sectors",), ("XLK", "XLF", "XLV", "XLE")),
    "world": Tab("World", ("world",), ("EFA", "EEM", "EWJ", "MCHI")),
    "bonds": Tab("Bonds and Rates", ("bonds", "yields"), ("GOVT", "TIP", "LQD", "HYG")),
    "money": Tab("Currencies, Gold and Oil", ("currencies", "commodities"), ("EURUSD=X", "GBPUSD=X", "GC=F", "CL=F")),
}


def tab_of(symbol, tabs=TABS):
    """The key of the tab a market is in, or None for anything else, such as a stock picked in the chart."""
    return next((
        key for key, tab in tabs.items() for group in tab.groups
        if any(symbol == market.symbol for market in market_groups.markets(group))
    ), None)


def _styles(colors):
    st.html(f"""<style>
    [class*="st-key-explorer_"] {{gap: .6rem;}}
    [class*="st-key-tabs_"] [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none;}}
    [class*="st-key-tabs_"] [data-testid="stButtonGroup"] > div {{gap: .4rem;}}
    [class*="st-key-tabs_"] button {{flex: 0 0 auto; border: 1px solid {colors['line']} !important; border-radius: 99px !important; margin: 0 !important; background: {colors['surface']};}}
    [class*="st-key-tabs_"] button:is([aria-checked="true"], [data-testid*="Active"]) {{background: {colors['tint']} !important; border-color: {colors['accent']} !important;}}
    .me-title {{font-size: var(--text); font-weight: 600; margin: .3rem 0 0; padding: 0; color: {colors['muted']};}}
    [class*="st-key-chart_"] {{scroll-margin-top: 6rem;}}
    [class*="st-key-tabs_"] button p {{font-size: var(--text); font-weight: 500; white-space: nowrap;}}
    @media (max-width: 640px) {{[class*="st-key-tabs_"] button {{padding: .3rem .7rem;}}}}
    @media (max-width: 900px) {{
      [class*="st-key-explorer_"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chart_"]) {{flex-direction: column; gap: .6rem;}}
      [class*="st-key-explorer_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{width: 100%; flex: 1 1 auto;}}
      [class*="st-key-explorer_"] [data-testid="stColumn"]:has([class*="st-key-chart_"]) {{order: -1;}}
    }}
    {market_board.styles(colors)}</style>""")


HEADS = (
    market_board.Head("Price", extra=True), market_board.Head("Today"), market_board.Head("1 Month"),
    market_board.Head("This Year", extra=True), market_board.Head("1 Year"),
)


KEY_HEADS = tuple(market_board.Head(title) for title in ("Price", "Today", "1 Month", "This Year", "1 Year", "From Year's High", "Day's Low to High"))


def _key_rows(group, board):
    """One row per index with everything we know about it, up to its newest price."""
    rows, zone = [], country_choice.current().zone
    for market in market_groups.markets(group):
        now = board.get(market.symbol)
        day = pd.Timestamp(now["time"], unit="s", tz="UTC").tz_convert(zone).tz_localize(None).normalize() if now and now.get("time") else None
        figures = market_history.key_figures(data.load_bars(market.symbol), now if day else None, day)
        if not figures:
            continue
        now = now or {"price": figures["price"], "change": figures["day"], "points": None}
        text = lambda price: market_board.price_text(market.kind, price)
        low, high, below = figures["low"], figures["high"], figures["below_high"]
        cells = [
            market_board.Cell(text(now["price"]), mark=live.price(market.symbol)),
            market_board.Cell(market_board.change_text(market.kind, now), now["change"], market_board.direction(now["change"]), live.move(market.symbol)),
            *(market_board.percent_cell(figures[period]) for period in ("month", "year_to_date", "year")),
            market_board.Cell("At Its High" if below > -.0005 else f"{below:.1%}", below),
            market_board.Cell(f"{text(low)} to {text(high)}", (high - low) / now["price"]),
        ]
        rows.append(market_board.Row(market.symbol, market.name, market.about, market.icon, tuple(cells)))
    return rows


def _period_rows(group, board):
    """One row per market. A price that isn't in the snapshot is the last close."""
    rows = []
    for market in market_groups.markets(group):
        past, now = market_history.changes(market.symbol), board.get(market.symbol)
        now = now or (past and {"price": past["price"], "change": past["day"], "points": None})
        if not now:
            continue
        cells = [market_board.Cell(market_board.price_text(market.kind, now["price"]), mark=live.price(market.symbol)), market_board.Cell(market_board.change_text(market.kind, now), now["change"], market_board.direction(now["change"]), live.move(market.symbol))]
        cells += [market_board.percent_cell((past or {}).get(period)) for period in ("month", "year_to_date", "year")]
        rows.append(market_board.Row(market.symbol, market.name, market.about, market.icon, tuple(cells)))
    return rows


@st.fragment
def draw(key, colors, height=340, tabs=TABS, periods=False):
    """key names the place, and is part of the keys in session_state. height is the chart's, in pixels."""
    tab_key, pick_key = f"{key}_tab", f"{key}_pick"
    state = st.session_state

    def open_choice(choice):
        """A tab's key opens its comparison, and a symbol shows that one alone."""
        state[pick_key] = choice
        tab = choice if choice in tabs else tab_of(choice, tabs)
        if tab and len(tabs) > 1:
            state[tab_key] = tab

    def click(symbol):
        open_choice(chosen if [symbol] == shown else symbol)

    _styles(colors)
    snapshot = today.latest()
    with st.container(key=f"explorer_{key}"):
        chosen = next(iter(tabs))
        if len(tabs) > 1:
            with st.container(key=f"tabs_{key}"):
                chosen = st.segmented_control(
                    "Markets", list(tabs), default=chosen, required=True, format_func=lambda name: tabs[name].title, label_visibility="collapsed", key=tab_key,
                    on_change=lambda: state.update({pick_key: None}),
                )
        tab, pick = tabs[chosen], state.get(pick_key)
        compared = pick == chosen
        shown = list(tab.compared) if compared else [pick or tab.compared[0]]  # one market with candles, until a visitor asks for all of them
        left, right = (st.container(), st.container()) if tab.wide else st.columns([1.15, 1.2] if periods else [1, 1.3], gap="medium")
        with left:
            lines, chart = dict(zip(shown, site_chart.line_colors(len(shown), colors))), f".st-key-chart_{key}"
            for number, group in enumerate(tab.groups):
                if number:
                    st.html(f'<h3 class="me-title">{html.escape(market_groups.title(group))}</h3>')
                if tab.wide:
                    market_board.draw_rows(f"{key}_{group}", KEY_HEADS, _key_rows(group, (snapshot or {}).get("board") or {}), lines, click, chart, wide=True)
                elif periods:
                    market_board.draw_rows(f"{key}_{group}", HEADS, _period_rows(group, (snapshot or {}).get("board") or {}), lines, click, chart)
                else:
                    market_board.draw_picker(f"{key}_{group}", group, colors, lines, click, chart)
        with right, st.container(key=f"chart_{key}"):
            _draw_chart(key, chosen, shown, colors, height, open_choice, tabs)
            draw_switch(key, tab, chosen, compared, open_choice)
    if snapshot:
        today.watch_for_news(snapshot["taken"])


def _choices(tabs=TABS):
    """What the list under the chart's title offers: every market, and each tab's comparison."""
    return {
        tab.title: {key: f"{tab.title}, Compared"} | {
            market.symbol: market.name if group != "yields" else f"US Rate, {market.name}"
            for group in tab.groups for market in market_groups.markets(group)
        }
        for key, tab in tabs.items()
    }


def draw_switch(key, tab, chosen, compared, open_choice):
    """The button below a chart that leads from one market to several of its tab, and back."""
    if len(tab.compared) > 1:
        st.button("Show One Market" if compared else f"Compare {len(tab.compared)} Markets", icon=":material/candlestick_chart:" if compared else ":material/show_chart:", type="tertiary",
                  key=f"{key}_compare", on_click=open_choice, args=(tab.compared[0] if compared else chosen,))


def _draw_chart(key, tab, shown, colors, height, open_choice, tabs):
    name, choices = f"{key}_chart", _choices(tabs)
    if len(shown) == 1:
        start = {"range": "1Y", "indicators": []}
        drawn = site_chart.stock(
            shown[0], colors, name, change=open_choice, height=height, store=f"{key}_simple", start=start, choices=choices, search=True,
            desk=True, grow=True, moves=True, quotes=site_chart.market_prices(sorted({symbol for group in choices.values() for symbol in group} - set(tabs))),
        )
    else:
        # A fund can go by another name elsewhere: SPY is the United States among countries
        here = {market.symbol: market.name for group in tabs[tab].groups for market in market_groups.markets(group)}
        labels = {symbol: market.name for symbol, market in market_groups.MARKETS.items()} | here
        drawn = site_chart.compare(
            shown, colors, name, labels=labels, height=height, choices=choices, chosen=tab, pick=open_choice, search=True,
        )
    if not drawn:
        st.caption("There are no past prices for this one yet. Pick another.")
