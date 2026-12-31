"""The visitor's portfolios, shared by the Portfolio page and Home, and what is needed to price it.

It is kept in the visitor's own browser (browser_store.py) and in this visit's session. No account, and no copy on
the server. The rules for what a portfolio can hold are in portfolio_book.py.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

import browser_store
import countries
import country_choice
import indian_markets
import portfolio_book as book
import portfolio_engine as xray
import today_view
import tool_data
from funds_engine import FACTS as FUND_FACTS
from market_today import all_prices, session_date

DATA_DIR = Path(__file__).resolve().parent / "data"
FUNDS_FILE = DATA_DIR / "funds.csv"
FUND_HOLDINGS_FILE = DATA_DIR / "fund_holdings.csv"
FUND_PRICES_FILE = DATA_DIR / "fund_prices.csv"

SAVED = "portfolio"  # its name in the visitor's browser
LOTS = "portfolio_lots"
NOTE = "portfolio_note"
ALL_NAME = "All Together"
UNITS = {"Shares": "shares", "Dollars": "dollars", "Percent": "percent"}
NOTIONAL = 10_000  # dollars, for a portfolio that was typed in percentages

# (shares, what one cost, when): made-up purchases at that day's real closing price, in today's shares
_EXAMPLES = {"us": {
    "VOO": (40, 539.14, "2024-12-18"), "NVDA": (60, 117.87, "2024-09-19"), "AAPL": (40, 225.0, "2024-11-15"), "MSFT": (20, 409.75, "2025-02-07"),
    "AVGO": (15, 156.03, "2025-04-08"), "TSLA": (15, 284.7, "2025-06-05"), "JPM": (20, 244.82, "2024-12-03"), "COST": (4, 927.08, "2025-03-12"),
    "XOM": (40, 120.35, "2024-10-15"), "KO": (50, 69.38, "2024-08-20"), "LLY": (5, 625.65, "2025-08-08"), "NKE": (60, 72.0, "2025-01-06"),
    "GLD": (10, 245.92, "2024-10-15"), "BND": (60, 75.31, "2024-09-19"),
}, "in": {
    "NIFTYBEES.NS": (200, 270.7, "2024-12-18"), "RELIANCE.NS": (40, 1267.6, "2024-11-14"), "HDFCBANK.NS": (50, 821.53, "2025-01-15"),
    "TCS.NS": (12, 3292.95, "2025-04-08"), "INFY.NS": (25, 1894.2, "2024-09-19"), "ICICIBANK.NS": (30, 1255.5, "2024-10-15"), "TITAN.NS": (8, 3018.95, "2025-03-12"),
    "SUNPHARMA.NS": (15, 1749.8, "2025-02-07"), "MARUTI.NS": (2, 11755.65, "2025-01-06"), "ITC.NS": (80, 437.35, "2025-01-15"), "LT.NS": (8, 3787.05, "2024-12-03"),
    "NTPC.NS": (60, 316.95, "2025-02-07"), "GOLDBEES.NS": (150, 63.86, "2024-10-15"),
}}
_EXAMPLE_SALES = {
    "us": [{"ticker": "NVDA", "shares": 20.0, "cost": 117.87, "date": "2024-09-19", "soldFor": 223.96, "soldOn": "2026-08-07"}, {"ticker": "DIS", "shares": 20.0, "cost": 112.09, "date": "2025-02-06", "soldFor": 101.66, "soldOn": "2026-03-09"}],
    "in": [{"ticker": "ICICIBANK.NS", "shares": 10.0, "cost": 1255.5, "date": "2024-10-15", "soldFor": 1421.0, "soldOn": "2026-08-07"}, {"ticker": "WIPRO.NS", "shares": 60.0, "cost": 317.95, "date": "2025-02-06", "soldFor": 198.75, "soldOn": "2026-03-09"}],
}


# The files' modified times are part of the cache key, so refreshed data is picked up at once.
@st.cache_data(show_spinner=False)
def load_funds(modified):
    read = {"keep_default_na": False, "na_values": [""]}
    # What is left is the name, the share in stocks and one column per sector, as portfolio_engine.py expects.
    funds = pd.read_csv(FUNDS_FILE, **read).set_index("ticker").drop(columns=list(FUND_FACTS), errors="ignore")
    holdings = pd.read_csv(FUND_HOLDINGS_FILE, **read)
    prices = pd.read_csv(FUND_PRICES_FILE, index_col="date", parse_dates=["date"])
    return funds, holdings, prices


def _indian_funds():
    """The same three tables for India. Yahoo doesn't say what is inside its funds, so the one that follows the Nifty 50
    gets the sectors of all companies by their size, and the gold fund holds no stocks."""
    stocks = tool_data.load("stocks")
    sectors = stocks.groupby("sector")["marketCap"].sum() / stocks["marketCap"].sum()
    funds = pd.DataFrame({ticker: {"name": name, "stockShare": 0.0 if "Gold" in name else 1.0, **(sectors * ("Gold" not in name))}
                          for ticker, name in indian_markets.FUNDS.items()}).T
    return funds, pd.DataFrame(columns=["fund", "ticker", "weight"]), tool_data.load("funds")


def fund_table():
    """load_funds with the files as they are now."""
    if country_choice.current() is countries.INDIA:
        return _indian_funds()
    return load_funds(tuple(file.stat().st_mtime_ns for file in (FUNDS_FILE, FUND_HOLDINGS_FILE, FUND_PRICES_FILE)))


def quotes(fund_prices):
    """The newest price and today's change of every stock and fund. A fund whose newest price is older than the
    stocks' has no change, because yesterday's would be passed off as today's."""
    snapshot = today_view.latest()
    table = pd.DataFrame({"price": fund_prices.ffill().iloc[-1], "change": fund_prices.iloc[-1] / fund_prices.iloc[-2] - 1})
    if snapshot is None:
        return table
    if fund_prices.index[-1].date() != pd.Timestamp(session_date(snapshot)).date():
        table["change"] = float("nan")
    live = pd.DataFrame(snapshot.get("funds", []), columns=["ticker", "price", "change"]).set_index("ticker").astype(float)
    live = pd.concat([all_prices(snapshot), live.dropna(subset="price")])
    return pd.concat([live, table.drop(index=[ticker for ticker in table.index if ticker in live.index])])


def market_data(stocks):
    """(names, quotes) of everything with prices. Raises FileNotFoundError if there is no fund data."""
    funds, _, fund_prices = fund_table()
    names = {**stocks.set_index("ticker")["company"].to_dict(), **funds["name"].to_dict()}
    table = quotes(fund_prices)
    if today_view.latest() is None:  # without a snapshot, stocks fall back on the last saved close
        prices = tool_data.load("prices").ffill()
        closes = pd.DataFrame({"price": prices.iloc[-1], "change": prices.iloc[-1] / prices.iloc[-2] - 1})
        table = pd.concat([table, closes[~closes.index.isin(table.index)]])
    return names, table


def only(table, tickers):
    """What market_data found for some tickers. In a browser that is all that ever gets there, see fast_site/own_prices.py."""
    tickers = list(dict.fromkeys(tickers))
    return table.of(tickers) if hasattr(table, "of") else table.loc[[ticker for ticker in tickers if ticker in table.index]]


# ---------------------------------------------------------------- the saved portfolios

def restore(stocks):
    """Bring back the portfolios this browser kept. Call it on every run, before lots()."""
    saved = browser_store.read(country_choice.stored(SAVED), {})
    if is_ready() or not browser_store.is_ready(country_choice.stored(SAVED)):
        return
    saved = saved if isinstance(saved, dict) else {}
    books = book.clean_books(saved)
    if not books["lots"] and isinstance(saved.get("text"), str):
        books = book.put(books, 0, _from_text(saved, stocks), [])
    st.session_state[country_choice.stored(LOTS)] = books


def _from_text(saved, stocks):
    """Until December 25, 2026 the page kept what was typed, such as "AAPL 10 @ 150"."""
    try:
        names, table = market_data(stocks)
    except FileNotFoundError:
        return []
    rows, _ = xray.parse_holdings(saved["text"][:20_000], names, UNITS.get(saved.get("unit"), "shares"))
    lots, _ = book.lots_from_rows(rows, table["price"].to_dict(), NOTIONAL)
    if lots and (rows["unit"].eq("percent").any() or rows["amount"].isna().all()):
        st.session_state[NOTE] = (
            f"Your portfolio was saved in percentages. They are now shares of a ${NOTIONAL:,} portfolio, so that it can be valued. "
            "Edit your holdings to enter the real numbers."
        )
    return lots


def is_ready():
    """Whether it is known what this browser kept."""
    return country_choice.stored(LOTS) in st.session_state


def _books():
    return st.session_state.get(country_choice.stored(LOTS)) or book.clean_books({})


def _keep(books):
    """Follow it with a redraw, because the browser is told on the next restore(). Raises ValueError if it is too much to keep."""
    browser_store.write(country_choice.stored(SAVED), book.to_save(books))
    st.session_state[country_choice.stored(LOTS)] = books


def names():
    """What the portfolios are called, in their order."""
    return list(_books()["names"])


def chosen():
    """The number of the portfolio that is open, or book.ALL."""
    return _books()["open"]


def lots(place=None):
    """What is owned in the open portfolio, or in another one."""
    return book.inside(_books(), "lots", chosen() if place is None else place)


def sales():
    """The past sales of the open portfolio."""
    return book.inside(_books(), "sales", chosen())


def room():
    """(lots, sales) that the other portfolios leave for the open one."""
    books = _books()
    taken = lambda name: sum(item["in"] != books["open"] for item in books[name])
    return book.MOST_LOTS - taken("lots"), book.MOST_SALES - taken("sales")


def save(new, sold=()):
    """Keep the open portfolio."""
    _keep(book.put(_books(), chosen(), book.clean_lots(new), book.clean_sales(list(sold))))
    st.session_state.pop(NOTE, None)


def choose(place):
    _keep({**_books(), "open": place})


def add_book(name):
    """A new and empty portfolio, which is then open. Returns what is wrong with the name, or None."""
    books, name = _books(), book.clean_book_name(name)
    if problem := _wrong_name(name, books["names"]):
        return problem
    if len(books["names"]) >= book.MOST_BOOKS:
        return f"You can keep {book.MOST_BOOKS} portfolios."
    _keep({**books, "names": [*books["names"], name], "open": len(books["names"])})
    return None


def rename_book(place, name):
    books, name = _books(), book.clean_book_name(name)
    if problem := _wrong_name(name, [other for at, other in enumerate(books["names"]) if at != place]):
        return problem
    _keep({**books, "names": [name if at == place else other for at, other in enumerate(books["names"])]})
    return None


def _wrong_name(name, others):
    if not name:
        return "Give the portfolio a name with letters or numbers."
    if name.lower() in (other.lower() for other in [*others, ALL_NAME]):
        return f"There is already a portfolio called {name}."
    return None


def delete_book(place):
    _keep(book.without(_books(), place))


def example():
    """(lots, past sales) to show what the page can do. The purchases are made up, at that day's real closing prices."""
    code = country_choice.current().code
    return [{"ticker": ticker, "shares": float(shares), "cost": cost, "date": date} for ticker, (shares, cost, date) in _EXAMPLES[code].items()], [dict(sale) for sale in _EXAMPLE_SALES[code]]
