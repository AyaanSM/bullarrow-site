"""A visitor's named watchlists, such as "Growth Stocks". No Streamlit, no network and no file access.

The Watchlist itself stays one plain list of tickers, which every page reads. A named list holds some of those same stocks,
so a stock that leaves the Watchlist leaves every named list too. They are kept as
{"lists": [{"name": "Growth Stocks", "stocks": ["NKE"]}], "open": "Growth Stocks"}, where no "open" stands for all stocks.
fast_site/lists.js knows this form as well.
"""

import portfolio_book as book

MOST = 10
MOST_NAME = book.MOST_BOOK_NAME
ALL = "All Stocks"


def clean(value, watched):
    """[(name, tickers)] and the name of the open one ("" for all), from whatever the browser held. watched is the Watchlist."""
    value = value if isinstance(value, dict) else {}
    out, taken = [], {ALL.lower()}
    for one in value.get("lists") if isinstance(value.get("lists"), list) else ():
        name = book.clean_book_name(one.get("name")) if isinstance(one, dict) and isinstance(one.get("name"), str) else ""
        if not name or name.lower() in taken or len(out) == MOST:
            continue
        taken.add(name.lower())
        stocks = one.get("stocks") if isinstance(one.get("stocks"), list) else []
        out.append((name, [ticker for ticker in dict.fromkeys(item for item in stocks if isinstance(item, str)) if ticker in watched]))
    opened = value.get("open")
    return out, opened if opened in [name for name, _ in out] else ""


def to_save(lists, opened=""):
    return {"lists": [{"name": name, "stocks": list(stocks)} for name, stocks in lists], **({"open": opened} if opened else {})}


def wrong_name(name, others):
    """What is wrong with a name, or None."""
    if not name:
        return "Give the list a name with letters or numbers."
    if name.lower() in {other.lower() for other in [*others, ALL]}:
        return f"There is already a list called {name}."
    return None


def put(lists, old, name, stocks):
    """The lists with one of them changed. old is its name until now, or "" for a new one."""
    return [(name, stocks) if one == old else (one, held) for one, held in lists] if old else [*lists, (name, stocks)]


def without(lists, name):
    return [(one, held) for one, held in lists if one != name]
