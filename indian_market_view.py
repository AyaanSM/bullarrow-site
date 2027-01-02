"""India's part of the Markets page. It has the USA's tabs in the same order, drawn by the same code, and leaves out what nobody
publishes for India: headlines about its companies, new companies, and the days of coming dividends and splits.

The prices are those of the newest snapshot that fetch_india.py has saved, about a minute old. Without one that is newer
than the saved closes, everything comes from the closes and says which day they are from.
"""



import blocks
import calendar_all_view
import calendar_view as calendar
import countries
import market_groups
import market_screen
import market_today as market
import markets_view
import movers_view
import prices_view
import pulse_view as pulse
import reports_view
import results_week_view
import today_view as today
import tool_data as data
import what_moves_view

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


# ---------------------------------------------------------------- the views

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
    markets_view.FIRST: markets_view.VIEWS[markets_view.FIRST]._replace(parts={market_screen.VIEW: draw_overview}),
    markets_view.PRICES: markets_view.VIEWS[markets_view.PRICES]._replace(parts=prices_view.parts(STOCKS, markets_view.draw_health_view)),
    markets_view.MOVERS: markets_view.VIEWS[markets_view.MOVERS]._replace(parts={markets_view.MOVERS: movers_view.draw_movers, pulse.VIEW: lambda colors: pulse.draw_pulse(colors, draw_industries)}),
    what_moves_view.VIEW: markets_view.VIEWS[what_moves_view.VIEW],
    markets_view.CALENDAR: markets_view.VIEWS[markets_view.CALENDAR]._replace(parts={calendar_all_view.VIEW: calendar_all_view.draw, results_week_view.VIEW: calendar.draw_results, reports_view.VIEW: reports_view.draw}),
}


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
- **The lists of Movers** leave out companies worth less than {countries.money(movers_view.LEAST_SIZE["in"], countries.INDIA)}, whose prices jump on very little trading.
- **Everything comes from Yahoo Finance** and can be late or wrong.
"""
