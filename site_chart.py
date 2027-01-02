"""The one chart that every page uses, so that charts look and work the same everywhere.

    site_chart.stock("AAPL", colors, key="stock_chart")                     one stock, index, fund, currency or commodity
    site_chart.compare(["^GSPC", "^DJI", "^NDX"], colors, key="home")       several in percent, the first as candles
    site_chart.lines(table, colors, key="growth", unit="$")                 any values over time, one line per column

Which symbols have prices: every stock, everything in chart_symbols.py and the funds in data/funds.csv. A visitor's
drawings are shared between pages. Their settings are too, except where a page passes store, which gives it its own.
"""

import sys

import pandas as pd
import streamlit as st

import chart_symbols
import chart_tool
import countries
import country_choice
import fundamentals
import index_figures
import indian_markets
import macro_engine
import market_groups
import market_history
import market_names
import market_today
import tool_data as data
from today_view import REDRAW_EVERY, bar_today, latest, price_now

MOST_CHOSEN = 4
CANDLES_NOTE = "Each candle is a day, a week or a month of closing values: green if it ended higher and red if it ended lower. Moves within a day aren't in it."
MENU_TITLES = {  # short ones, as they stand side by side
    "us": "Indexes", "sectors": "Sectors", "bonds": "Bonds", "world": "World", "currencies": "Currencies", "commodities": "Gold and Oil", "yields": "Interest Rates",
}
NOT_DOLLARS = {*chart_symbols.INDEXES, *indian_markets.INDEXES, *indian_markets.SECTORS, "DX-Y.NYB", "JPY=X"}
SHORT_NAMES = {
    "^GSPC": "S&P 500", "^DJI": "Dow Jones", "^IXIC": "Nasdaq", "^NDX": "Nasdaq 100", "^RUT": "Russell 2000", "^VIX": "VIX", "^TNX": "10-Year Yield",
    "^FVX": "5-Year Yield", "DX-Y.NYB": "US Dollar", "EURUSD=X": "Euro", "GBPUSD=X": "British Pound", "JPY=X": "Japanese Yen", "BTC-USD": "Bitcoin",
    "GC=F": "Gold", "SI=F": "Silver", "HG=F": "Copper", "CL=F": "Crude Oil", "BZ=F": "Brent Oil", "NG=F": "Natural Gas",
    "^NSEI": "Nifty 50", "^BSESN": "Sensex", "^CRSLDX": "Nifty 500", "NIFTYMIDCAP150.NS": "Midcap 150", "^INDIAVIX": "India VIX", "INR=X": "Rupees per Dollar",
}


def names():
    """Everything a chart can show, as {symbol: name}, stocks first."""
    if country_choice.current() is countries.INDIA:
        return {**data.scan_table()["company"].to_dict(), **{symbol: chart_symbols.NAMES[symbol] for symbol in market_names.WORLD}, **indian_markets.NAMES}
    funds = data.load("fund_list")
    known = dict(zip(funds["ticker"], funds["name"])) if len(funds) else {}
    return {**data.scan_table()["company"].to_dict(), **known, **chart_symbols.NAMES}


def home(symbol):
    """The country whose money and hours a symbol's chart is in. India's pages also show markets of other countries, whose prices and times are those of the USA's."""
    country = country_choice.current()
    return country if country is countries.US or symbol in indian_markets.NAMES else countries.of(symbol)


def _sign(symbol):
    """What stands before a price, which is nothing for an index and for what is counted in cents."""
    return "" if symbol in NOT_DOLLARS else market_names.sign(symbol, home(symbol).sign)


def _asked(key, name):
    """What the visitor asked the chart for just now, or None."""
    return getattr(st.session_state.get(key), name, None)


def _keep_compared(key):
    wanted = _asked(key, "compare")
    if isinstance(wanted, list):
        st.session_state[f"{key}_compared"] = [symbol for symbol in wanted if isinstance(symbol, str)][:MOST_CHOSEN]


def _bars(symbol):
    return data.load_bars(symbol), data.load_bars(symbol, within_day=True)


@st.cache_data(show_spinner=False, max_entries=300)
def _trends(symbol, sector, closes, periods):
    return fundamentals.trends(periods, closes, sector)


@st.cache_data(show_spinner=False, max_entries=3)
def _index_trends(closes, changed):
    rates = macro_engine.read_rates()
    return index_figures.trends(data.load("index_figures", countries.US), closes, rates["y10"]) if len(rates) else None


def _figures(symbol, daily):
    """A company's results over time, or None for a fund, another index than the S&P 500 and the few companies whose filings can't be read."""
    if symbol == index_figures.SYMBOL:
        return _index_trends(daily["close"], data.modified("index_figures", countries.US)) if sys.platform != "emscripten" else None
    table, closes = data.scan_table(), data.load("monthly_closes")
    periods = data.load_periods(symbol) if symbol in table.index else pd.DataFrame()
    if periods.empty:
        return None
    closes = closes[symbol].dropna() if symbol in closes else pd.Series(dtype=float)
    if len(closes) and daily.index[-1] > closes.index[-1]:  # this month so far
        closes.loc[daily.index[-1]] = daily["close"].iloc[-1]
    return _trends(symbol, table.at[symbol, "sector"], closes, periods)


def _dark(colors):
    """Whether these are the dark colors. A chart can differ from the page around it, see page_look.py."""
    return colors["surface"] != "#ffffff"


def _today(symbol, last_day):
    """Today's bar if it is newer than the last one on file, or None."""
    today = bar_today(symbol)
    return {"time": chart_tool.seconds(pd.DatetimeIndex([today[0]]), home(symbol))[0], **today[1]} if today and today[0] > last_day else None


@st.fragment(run_every=REDRAW_EVERY)
def _follow_prices(symbol, last_days, key):
    """Adds today's prices to the chart while the market is open, without sending the rest again."""
    bars, price = {other: _today(other, day) for other, day in last_days.items()}, price_now(symbol)
    others = {other: {"time": bar["time"], "close": bar["close"]} for other, bar in bars.items() if bar and other != symbol}
    chart_tool.send_quote(symbol, bars[symbol], others, price[2] if price else "", key)


def _labels(known):
    """Short names for lines and lists. An Indian ticker is written without its ending."""
    return {**SHORT_NAMES, **{symbol: countries.short(symbol) for symbol in known if countries.short(symbol) != symbol and symbol not in SHORT_NAMES}}


def _draw(symbol, colors, key, compared, options, change=None, pick=None, company=False):
    """False if there are no prices for the symbol."""
    daily, within = _bars(symbol)
    if daily.empty:
        return False
    known, choices = names(), {choice for group in (options.get("choices") or {}).values() for choice in group}
    if home(symbol) is not country_choice.current():
        # A new one, as the finished site draws every page with the same names. Nifty 50 was called India after a foreign chart
        known = {**{other: market.name for other, market in market_groups.MARKETS.items() if other in choices}, **known}
    offered = {*known, *choices}

    def changed():
        wanted = _asked(key, "symbol")
        if isinstance(wanted, str) and wanted in offered:
            change(wanted)

    def picked():
        wanted = _asked(key, "compare")
        if isinstance(wanted, list):
            pick([other for other in wanted if other in known])

    others = {other: _bars(other) for other in compared if other in known and other != symbol}
    others = {other: bars for other, bars in others.items() if len(bars[0])}
    options = {
        "search": change is not None, "digits": chart_symbols.decimals(symbol), "title": SHORT_NAMES.get(symbol, countries.short(symbol) if symbol in known else None), "labels": _labels(known), **options,
    }
    chart_tool.draw(
        symbol, daily, within, others, known, [*indian_markets.INDEXES, *indian_markets.FUNDS] if country_choice.current() is countries.INDIA else [*chart_symbols.FUNDS, *chart_symbols.INDEXES],
        colors, _dark(colors), options, changed, picked if pick else lambda: _keep_compared(key), key,
        {name: _figures(name, bars) for name, bars in {symbol: daily, **{other: bars[0] for other, bars in others.items()}}.items()} if company else None, home(symbol), days_of(symbol, options.get("moves")) if options.get("desk") or options.get("grow") else None,
    )
    _follow_prices(symbol, {symbol: daily.index[-1], **{other: bars[0].index[-1] for other, bars in others.items()}}, f"{key}_quote")
    return True


def line_colors(count, colors):
    """The color of each line in compare() and lines(), in order, for a page that shows them beside the chart."""
    return [colors["accent"], *chart_tool.MANY[_dark(colors)]][:count]


def market_choices(*groups):
    """The markets in market_groups.GROUPS as choices for a chart's list, for all groups or the ones named. India has its own."""
    if country_choice.current() is countries.INDIA:
        return {"Indexes": indian_markets.INDEXES, "Sectors": indian_markets.SECTORS, "Gold and the Dollar": {**indian_markets.FUNDS, **indian_markets.CURRENCIES}}
    return {
        MENU_TITLES.get(key, market_groups.GROUPS[key].title): {market.symbol: market.name for market in market_groups.GROUPS[key].markets}
        for key in groups or MENU_TITLES
    }


@st.cache_data(show_spinner=False, max_entries=20)
def first_prices(symbols, day, code):
    """{symbol: [newest price, that day's change, the day]} for the list beside the chart. day and code only tell one answer from another.
    A function with a cache, as fast_site/ saves its answer: a browser has no table with all of these prices."""
    found = {}
    for symbol in symbols:
        daily, today = data.load_bars(symbol)["close"].dropna(), bar_today(symbol)
        closes = {**dict(daily.tail(2).items()), **({today[0]: today[1]["close"]} if today and len(daily) and today[0] > daily.index[-1] else {})}
        if len(closes) > 1:
            (_, before), (when, last) = list(closes.items())[-2:]
            found[symbol] = [round(float(last), 4), round(float(last / before - 1), 6), f"{when:%Y-%m-%d}"]
    return found


def market_prices(symbols):
    """The same for markets, from the prices that the tables on Markets show. For a page that is drawn again while the market is open."""
    snapshot = latest()
    board, day = (snapshot.get("board") or {}, market_today.session_date(snapshot)) if snapshot else ({}, None)
    found = {}
    for symbol in symbols:
        past, now = market_history.changes(symbol), board.get(symbol)
        if now and now.get("change") is not None:
            found[symbol] = [round(float(now["price"]), 4), round(float(now["change"]), 6), f"{day:%Y-%m-%d}"]
        elif past:
            found[symbol] = [round(past["price"], 4), round(past["day"], 6), f"{past['until']:%Y-%m-%d}"]
    return found


def days_of(symbol, moves=False):
    """The days on which a company published results, on which its shares lost the right to a dividend, and, if a chart numbers them, on which they moved a lot, for its marks. Python in a visitor's browser has no file for the last ones, and site.js puts them in."""
    reports, paid = data.load("reports"), data.load_payouts(symbol)
    told = reports.loc[reports["ticker"].eq(symbol) & reports["kind"].eq("release"), "period"] if len(reports) else []
    return {"results": sorted(set(told)), "paid": [] if paid is None else [[f"{day:%Y-%m-%d}", round(float(amount), 6)] for day, amount in paid.items()], "moves": data.moves_of(symbol) if moves and sys.platform != "emscripten" else []}


def stock(symbol, colors, key, change=None, height=None, store=None, start=None, choices=None, search=None, turn=False, desk=False, grow=False, quotes=None, alone=False, moves=False, taller=0):
    """The full chart for one symbol, with a Technical and, for a company, a Fundamental side. Returns False, and draws nothing, if there are no prices for it.

    change(symbol) is called when the visitor picks another stock in the chart. Without it, they can't.
    height is in pixels, without the toolbars. start may set type, scale, range, period, indicators and mode ("fundamental") for a first visit.

    choices turns the title into a list to pick from, as {"Sectors": {"XLK": "Technology"}}. market_choices() makes one.
    change is then called with the key that was picked. A key that isn't a symbol, such as "sectors", is fine if the page
    knows what to draw for it. With choices, search=True also lets visitors look up every stock.
    taller is how much more height it takes on a computer, where something tall stands beside it.
    turn=True adds arrows that go through choices, for a list of stocks.
    desk=True is for the Charts page: the name and the price on top, choices as a list with prices beside the chart, and more. See chart_tool/desk.js.
    quotes are the prices of its list as first_prices() gives them, for a page that has them already.
    grow=True starts out simple, with the price and how far back, and has a button that opens the whole tool over the page. There a visitor
    has everything that the Charts page has around its chart, with the same settings. store names the settings of the simple one.
    With desk as well, the simple one has the name with its list and the price on top, and on a wide screen four figures below, as on Markets.
    moves=True numbers up to ten days in view on which the stock moved a lot, with what happened then below the chart. The Charts page always has them.
    alone=True says that a pick from the list changes nothing else on the page, so that bullarrow.com only needs the other prices.
    """
    options = {"height": height, "store": store, "start": start or {}, "choices": choices, "chosen": symbol, "turn": turn, "search": change is not None and (not choices if search is None else search)}
    if taller:
        options["taller"] = taller
    if grow:
        options |= {"grow": True, "sign": _sign(symbol), "moves": moves}
    if alone:
        options["alone"] = {choice: {"sign": _sign(choice), "digits": chart_symbols.decimals(choice)} for group in choices.values() for choice in group}
    if desk:
        listed = data.scan_table().index
        offered = tuple(dict.fromkeys(choice for group in choices.values() for choice in group))
        options |= {
            "desk": True, "moves": moves or not grow, "sign": _sign(symbol), "quotes": first_prices(offered, data._today(), country_choice.current().code) if quotes is None else quotes, "companies": [choice for choice in offered if choice in listed],
        }
    return _draw(symbol, colors, key, st.session_state.get(f"{key}_compared", []), options, change, company=True)


def compare(symbols, colors, key, change=None, labels=None, height=None, span="1Y", choices=None, chosen=None, pick=None, search=False):
    """Several symbols that start together, in percent. The page decides which. The first is drawn as candles and the others as lines over it.

    labels maps symbols to the names to show. At most 13 symbols, but five is about as many as people can tell apart.
    change(symbols) is called when the visitor adds or removes a line in the chart. Without it, they can't.

    choices and search are those of stock(), and pick(key) is called when the visitor picks from that list. chosen is the
    key whose name stands as the title, such as "sectors" for all sectors together.
    """
    first, *rest = dict.fromkeys(symbols)
    labels = {**_labels(names()), **(labels or {})}
    start = {"type": "candles", "scale": "percentage", "range": span, "indicators": []}
    options = {"height": height, "store": key, "start": start, "given": True, "choose": change is not None, "labels": labels, "title": labels.get(first),
               "choices": choices, "chosen": chosen, "search": bool(choices and search)}
    return _draw(first, colors, key, rest, options, change=pick, pick=(lambda others: change([first, *others])) if change else None)


def lines(table, colors, key, unit="$", together=True, height=None, digits=2, candles=False, span="All", simple=False, flows=None):
    """Any values over time: a table with dates as its index and one line per column. The first column is the main line.

    together starts every line at the same point, which suits growth. Turn it off for values that mean something by
    themselves, such as a P/E or the share of rising stocks. Those are drawn as they are. unit is "$", "%" or "".
    simple leaves out the bar with tools, draws every column after the second in gray, and lets a finger or the pointer read any day. Percentages are given as 25 for 25%. span is how far back the chart starts out, such as "5Y".

    candles draws the first column as candles, as on every price chart, and the others as lines over them. Use it for a
    value that people can own or trade, such as a portfolio. The table only has a value a day, so a candle goes from one
    closing value to the next and nothing is made up about the hours in between. CANDLES_NOTE tells visitors so.
    flows is money that was added on each day of table, or taken out if below zero. A candle leaves it out, as it is no gain.
    """
    table = table.dropna(how="all")
    first, *rest = table
    options = {
        "only": "lines", "store": key, "candles": candles, "start": {"type": "candles" if candles else "line", "scale": "percentage" if together and rest else "normal", "range": span, "indicators": []},
        "given": True, "choose": False, "search": False, "rebase": together, "unit": unit, "digits": digits, "height": height, "title": str(first), "simple": simple,
        "flows": None if flows is None else [round(float(amount), 2) for amount in flows.reindex(table[first].dropna().index).fillna(0)],
    }
    column = lambda name: table[name].dropna().to_frame("close")
    chart_tool.draw(
        f"{key}: {first}", column(first), pd.DataFrame(), {str(name): (column(name), pd.DataFrame()) for name in rest}, {}, [], colors, _dark(colors), options,
        lambda: None, lambda: None, key, country=country_choice.current(),
    )
