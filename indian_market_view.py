"""India's part of the Markets page. It has the USA's tabs in the same order, drawn by the same code, and leaves out what nobody
publishes for India: headlines about its companies, new companies, and the days of coming dividends and splits.

The prices are those of the newest snapshot that fetch_india.py has saved, about a minute old. Without one that is newer
than the saved closes, everything comes from the closes and says which day they are from.
"""

import html

import streamlit as st

import blocks
import calendar_view as calendar
import countries
import dashboard_view
import macro_view as macro
import market_groups
import market_look as look
import market_screen
import market_sections as sections
import market_today as market
import markets_view
import movers_view
import pulse_view as pulse
import reports_view
import research_view as research
import results_week_view
import today_view as today
import tool_data as data
import visitor_tools
import what_moves_view
from markets_view import View

STOCKS = "Indian Stocks"
INDEXES = ("^NSEI", "^BSESN", "NIFTYMIDCAP150.NS", "^CRSLDX")  # that the sentence at the top is shared with
NAMES = {one.symbol: one.name for group in market_groups.INDIAN.values() for one in group.markets}


# ---------------------------------------------------------------- numbers

def last_move(closes):
    """The last close and its change from the one before, as market_board wants them, or None."""
    closes = closes.dropna()
    if len(closes) < 2:
        return None
    last, before = float(closes.iloc[-1]), float(closes.iloc[-2])
    return {"price": last, "points": last - before, "change": last / before - 1}


def board():
    """{symbol: its last move} for every market in NAMES that has prices."""
    found = dict((today.latest() or {}).get("board") or {})
    for symbol in [name for name in NAMES if name not in found]:
        bars = data.load_bars(symbol)
        if len(bars) and (move := last_move(bars["close"])):
            found[symbol] = move
    return found


def headline(table, moves, day):
    index = moves.get("^NSEI")
    move = index["change"] if index else table["return1d"].median()
    when = f"on {day:%A}"
    if abs(move) < market.LITTLE_CHANGED:
        return f"The market barely moved {when}"
    return f"The market went {'up' if move > 0 else 'down'} {when}"


# ---------------------------------------------------------------- the views

def hero_html(table, moves, day, snapshot=None):
    up, flat, down = market.out_of_ten(table.assign(change=table["return1d"]))
    marks = [("md-u", "▲")] * up + [("md-f", "")] * flat + [("md-d", "▼")] * down
    dots = "".join(f'<i class="{kind}" style="--n: {n}">{arrow}</i>' for n, (kind, arrow) in enumerate(marks))
    title, label, note = headline(table, moves, day), "Market Closed", f"Closing prices of {day:%B} {day.day}, {day.year}."
    if snapshot:
        state = market.freshness(snapshot, today.now())
        title, label, note = market.plain_title(snapshot, market.stock_table(snapshot), today.now()), state["label"], state["detail"]
    rare = research.rare_text("^NSEI", index["change"]) if (index := moves.get("^NSEI")) else ""
    rows = [(NAMES[symbol], research.percent(moves[symbol]["change"], 2), round(moves[symbol]["change"], 5)) for symbol in INDEXES if symbol in moves]
    shared = research.share("move", "The Market in Numbers", title, {"type": "bars", "rows": rows}, f"{note} {up or 'None'} of every 10 Indian stocks went up. {rare}".strip(), part=STOCKS)
    return (
        f'<div class="hero md-hero"><div><h1 class="finding">{title}</h1>'
        f'<p role="status"><b>{label}.</b> {html.escape(note)}{f" {rare}" if rare else ""}</p></div>'
        f'<figure><div class="md-dots" aria-hidden="true">{dots}</div>'
        f"<figcaption>{market.rose_and_fell(table.assign(change=table["return1d"]))}</figcaption></figure>{shared}</div>"
    )


def draw_research(colors):
    snapshot = today.latest()
    research.draw(colors, market.stock_table(snapshot) if snapshot else None, snapshot)
    if snapshot:
        today.watch_for_news(snapshot["taken"])


def draw_stocks(colors):
    """What the market did, every industry, and the indexes and sectors, as draw_us_stocks in markets_view.py."""
    look.draw_styles(colors)
    dashboard_view.draw_styles(colors)
    visitor_tools.draw_script()
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    table, snapshot = data.scan_table(), today.latest()
    if snapshot:
        table, _ = today.with_live_prices(table)
    with st.container(key="dashboard"):
        st.html(hero_html(table, board(), data.load("prices").index.max(), snapshot))
    sections.draw_section("in", colors)
    with st.container(key="rw_page"):
        markets_view.draw_industries(colors)
    with st.expander("How This Page Works"):
        st.markdown(METHOD)


def draw_industries(colors):
    """The page behind the Pulse's row for industries, with the sectors beside them."""
    with blocks.block("intro"):
        data.page_title("Sectors and Industries", "Which parts of the market lead, measured by their typical stock.")
    markets_view.draw_groups(data.scan_table())


def draw_overview(colors):
    snapshot, table = today.latest(), data.scan_table()
    table = market.stock_table(snapshot) if snapshot else table.assign(change=table["return1d"])
    market_screen.draw(colors, board(), table, data.load("prices").index.max())


VIEWS = {
    markets_view.FIRST: View("sell", {
        market_screen.VIEW: draw_overview,
        STOCKS: draw_stocks,
        "World": lambda colors: markets_view._one_of(markets_view.WORLD, colors),
        "Rates and Bonds": lambda colors: markets_view._one_of(RATES, colors),
        "Currencies, Gold and Oil": markets_view._section("money"),
        "Market Health": markets_view.draw_health_view,
    }),
    research.VIEW: View(research.ICON, {research.VIEW: draw_research}),
    what_moves_view.VIEW: View(what_moves_view.ICON, {what_moves_view.VIEW: what_moves_view.draw}),
    markets_view.CALENDAR: View("calendar_month", {results_week_view.VIEW: calendar.draw_results, reports_view.VIEW: reports_view.draw}),
    "Big Movers": View("swap_vert", {movers_view.VIEW: movers_view.draw_movers}),
    pulse.VIEW: View(pulse.ICON, {pulse.VIEW: lambda colors: pulse.draw_pulse(colors, draw_industries)}),
}
RATES = {"Around the World": macro.draw_world_rates, **{name: draw for name, draw in markets_view.RATES.items() if name != "Other Countries"}}


def draw_markets(colors):
    markets_view.draw_markets(colors, VIEWS)


METHOD = f"""
- **Prices are usually one to two minutes old** while the exchange is open, from 9:15 AM to 3:30 PM Indian time. Yahoo Finance promises them only
  within 15 minutes, so they can be later. The time above them says when they are from. After that they are closing prices.
- **Industry map.** Prices and sales are those of the middle stock, so one giant can't decide an industry. Industries with fewer than five stocks here are left out.
  Warnings need at least 10 checked companies, and banks and insurers aren't checked. There are no figures on insiders, because India's exchanges charge for showing them.
- **Indexes and sectors** are the exchanges' own numbers, without dividends. A company can be in more than one sector index.
- **Gold** is one share of a fund that holds gold in India, so its price is in rupees.
- **Out of every 10 stocks** is a rounded share of the Indian companies covered here.
- **The lists of Big Movers** leave out companies worth less than {countries.money(movers_view.LEAST_SIZE["in"], countries.INDIA)}, whose prices jump on very little trading.
- **Everything comes from Yahoo Finance** and can be late or wrong.
"""
