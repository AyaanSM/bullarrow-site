"""The Charts page: a full charting tool for one stock at a time. The chart itself is in site_chart.py."""

import pandas as pd
import streamlit as st

import blocks
import chart_engine as charts
import countries
import country_choice
import market_names
import page_look
import site_chart
import tool_data as data
import watchlist_view

STARTS = {"us": "AAPL", "in": "RELIANCE.NS"}
TOOL = "chart_tool"
BIGGEST = 15  # companies offered before the visitor searches
OWN = "My Watchlist"  # site.js names its own list the same
HOW = (
    "- **Move around:** drag the chart sideways, and scroll or pinch to zoom. Drag the price scale to stretch it, and double-click it to reset.\n"
    "- **Another stock:** press the name on top, or pick one from the list beside the chart. The up and down keys go through that list.\n"
    "- **Numbers on the chart:** days with a big move. Press one to see what the company or the market told that day. A dashed one has no known reason.\n"
    "- **R and D on the chart:** a day with results and a day with a dividend. Press one to see what happened.\n"
    "- **Technical or Fundamental:** the first shows the price with indicators. The second shows sales, profit, P/E and the rest of the business below the price.\n"
    "- **Draw:** pick a tool, then press on the chart. Press a drawing to change its color or remove it.\n"
    "- **What is kept:** your drawings, indicators and settings stay in this browser.\n"
)
FRESH = {
    True: "- **How fresh:** day, week and month candles go back as far as the free data does, 20 years or more for most companies, and add today's price while the market is open, with a delay. Shorter ones go back 60 days and are updated after each close.\n",
    False: "- **How fresh:** day, week and month candles go back as far as the free data does, up to the last saved close. Shorter ones go back 60 days and are updated after each close.\n",
}


def facts_line(facts, name, coming=""):
    """One sentence on where the price stands, and one on the next results. The price itself is above the chart."""
    parts = []
    if facts["fullYear"]:
        parts.append("at its highest close in a year" if facts["belowHigh"] < 0.0005 else f"{facts['belowHigh']:.0%} below its highest close in a year")
    for count in (50, 200):
        over = facts[f"over{count}"]
        if over is not None:
            parts.append(f"level with its {count}-day average" if abs(over) < 0.005 else f"{abs(over):.0%} {'above' if over > 0 else 'below'} its {count}-day average")
    text = ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1] if parts else "too newly listed for averages"
    return f"**{name}** is {text}.{coming}"


def next_results(row, today):
    """When the company publishes results next, as a sentence that follows another, or nothing if that isn't known."""
    day = pd.to_datetime(row.get("nextEarnings"), errors="coerce")
    if pd.isna(day) or day.date() < today.date():
        return ""
    return f" Its next results are {'expected around' if str(row.get('nextEarningsIsEstimate')).lower() == 'true' else 'due on'} {day:%B} {day.day}."


def facts_of(ticker, closes):
    """The sentences below a symbol's chart. The fast site saves them with the prices, see build_prices in build.py."""
    stocks = data.load("stocks")
    row = stocks[stocks["ticker"].eq(ticker)]
    return facts_line(charts.describe(closes), site_chart.names()[ticker], next_results(row.iloc[0], pd.Timestamp(data._today())) if len(row) else f" {market_names.counted_in(ticker)}".rstrip())


def own_list(names):
    """The visitor's watchlist. On the finished pages site.js adds it, so that they don't have to wait for Python."""
    return watchlist_view.saved_list(names)


def _change_stock(ticker):
    st.session_state["chart_stock"] = ticker


def draw_links(ticker):
    first, second = st.columns(2)
    with first:
        data.link_to("Stock", f"Open {countries.short(ticker)}'s Page", ":material/description:", stock=ticker)
    with second:
        data.link_to("Returns", "Compare Its Returns", ":material/show_chart:", hold=ticker)


def draw_charts(colors):
    names, country = site_chart.names(), country_choice.current()
    asked = st.query_params.get("symbol", "").upper()
    ticker = st.session_state.get("chart_stock", asked)
    if asked and asked not in names:  # another company's chart would be taken for the one that was asked for
        with blocks.block("chart"):
            data.page_title("Charts", f"There is no chart for {asked} here. Check the ticker, or choose the other country at the top of the page.")
            data.link_to("Charts", f"Open {names[STARTS[country.code]]}'s Chart", ":material/candlestick_chart:", symbol=STARTS[country.code])
        return
    if ticker not in names:
        ticker = asked if asked in names else STARTS[country.code]
    # A link to another stock's chart changes the address, and the chart itself changes chart_stock
    if asked in names and asked != st.session_state.get("chart_address"):
        ticker = asked
    st.session_state["chart_stock"] = st.session_state["chart_address"] = st.query_params["symbol"] = ticker

    daily = data.load_bars(ticker)
    if daily.empty:
        with blocks.block("chart"):
            data.page_title("Charts", f"There are no price bars for {countries.short(ticker)} yet.")
            data.missing("fetch_bars.py")
        return
    dark = page_look.chart_is_dark()
    draw_style()
    with st.container(key="chart_head"):  # out of sight: the chart shows the name of its stock on top, and has this button among its own
        st.html('<h1 class="page-title">Charts</h1>')
        page_look.draw_switch(dark)
    largest = data.scan_table()["marketCap"].nlargest(BIGGEST).index
    choices = {"Big Companies": {symbol: names[symbol] for symbol in largest}, **site_chart.market_choices()}
    own = {symbol: names[symbol] for symbol in own_list(names)}
    if own:
        choices = {OWN: own, **choices}
    box, chart_colors = page_look.dark_box("chart", dark)
    with box:
        site_chart.stock(ticker, chart_colors, TOOL, change=_change_stock, choices=choices, search=True, desk=True)
    with blocks.block("about"):
        with st.container(key="chart_facts"):  # chartPage() in page.js puts another stock's here
            st.markdown(facts_of(ticker, daily["close"]))
        if ticker in data.scan_table().index:
            with st.container(key="chart_links"):
                draw_links(ticker)
        with st.expander("How to Use the Chart"):
            st.markdown(HOW + FRESH[country is countries.US])


def draw_style():
    """The chart is the page here: as wide as the screen allows, with its own white block and nothing above it."""
    st.html("""<style>
.block-container:has(.st-key-chart_head) {max-width: 1720px; padding: calc(var(--bar-full) + .75rem) max(1.5rem, var(--side-right)) 4rem max(1.5rem, var(--side-left));}
.st-key-chart_head .st-key-look_switch {visibility: hidden;}
.st-key-chart_head {position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);}
[data-testid="stMain"]:has(.st-key-chart_head) .st-key-dark_box_chart {padding: 0; border-radius: 16px;}
.st-key-block_about {padding: 1.1rem 1.25rem;}
.st-key-chart_facts p {text-wrap: pretty;}
.st-key-chart_links [data-testid="stPageLink"] a {padding-left: 0;}
.st-key-chart_links .stHorizontalBlock {gap: .2rem 1.6rem; flex-wrap: wrap;}
.st-key-chart_links .stHorizontalBlock > .stColumn {flex: 0 0 auto !important; width: auto !important; min-width: 0;}
.st-key-block_about [data-testid="stExpander"] details {border: 0; border-top: 1px solid var(--line, #e3e8e6); border-radius: 0;}
.st-key-block_about [data-testid="stExpander"] summary {padding-left: 0; min-height: 44px;}
@media (max-width: 640px) {
  .block-container:has(.st-key-chart_head) {padding: calc(var(--bar-full) + .5rem) .5rem 3rem;}
  .st-key-block_about {padding: .9rem;}
}
</style>""")
