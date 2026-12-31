"""Prices for a visitor's browser: those of the stocks that a page asks for, and never a file with everybody's.

The builder saves these:

    closes/NKE.json         a year of daily closes and ten years of monthly ones of one company, each as [last day, place of the first, closes]
    live/prices-N.json      {ticker: [price, today's change, name]} of the companies whose shard() is N. live.py makes them again during the day

In the browser, Closes stands in for the three tables of closes, and Quotes for portfolio_store.market_data's. Both look like the
real tables where a page picks some companies out of them. For anything that takes a whole table they raise an error, so a page
that needs one can't show something wrong. What such a page needs has to be worked out by the builder, in a function with a cache.
"""

import json

import pandas as pd

import page_writer
import today_view
import tool_data
import writing

TABLES = ("prices", "monthly", "monthly_closes")
MOST = 60  # companies in one request, as worker.js allows


# ---------------------------------------------------------------- the builder

def is_whole(module, function, key):
    """Whether a value in the builder's caches is one of the three tables."""
    return (module, function) == ("tool_data", "_read") and key[0] in TABLES


def save_closes():
    """Saves the file of each company. Gives the days and the companies of each table, which the browser gets as a whole."""
    tables = {name: tool_data.load(name) for name in TABLES}
    tables = {name: table for name, table in tables.items() if len(table)}
    values = {name: dict(zip(table.columns, table.to_numpy(dtype=float).T)) for name, table in tables.items()}
    for ticker in sorted(set().union(*values.values())):
        writing.save(f"closes/{writing.file_name(ticker)}.json", page_writer.as_json({name: [str(tables[name].index[-1].date()), *_short(found[ticker])] for name, found in values.items() if ticker in found}))
    return {name: (table.index, table.columns) for name, table in tables.items()}


def _short(values):
    """The values from the first that isn't blank, after its place."""
    known = pd.Series(values).first_valid_index()
    return [0] if known is None else [int(known), *(None if value != value else float(value) for value in values[known:])]


def newest_by_shard(prices):
    """{file: content} of writing.all_prices()."""
    shards = {}
    for ticker, found in prices.items():
        shards.setdefault(writing.shard(ticker), {})[ticker] = found
    return {f"live/prices-{number}.json": page_writer.as_json(found).encode() for number, found in shards.items()}


STOCKS = ("stocks", "more", "funds")  # the parts of a snapshot with a row for each company or fund


def without_stocks(snapshot):
    """What the browser gets of the market's snapshot: when it is from, the indexes, and when each company reports next."""
    if snapshot is None:
        return None
    reports, core = today_view.reports_of(snapshot)
    return {name: part for name, part in snapshot.items() if name not in STOCKS} | {"reports": json.loads(reports[today_view.REPORT_FIELDS].to_json(orient="records", double_precision=15)), "core": core}


# ---------------------------------------------------------------- the browser

class Snapshot(dict):
    """without_stocks, which says so when a page asks for the rest."""

    def __missing__(self, name):
        raise KeyError(f"The browser doesn't get {name}, see own_prices.py")

    def get(self, name, other=None):
        return self[name] if name in STOCKS else super().get(name, other)


class Files:
    """The files of closes that were read so far. fetch(address) gives a file's bytes, and raises an error if there is none."""

    def __init__(self, fetch):
        self.fetch, self.read = fetch, {}

    def bring(self, tickers):
        """Reads several at once, which worker.js answers. On a host without it, each comes by itself."""
        missing = [ticker for ticker in dict.fromkeys(tickers) if ticker not in self.read]
        for start in range(0, len(missing), MOST) if len(missing) > 1 else ():
            names = {writing.file_name(ticker): ticker for ticker in missing[start:start + MOST]}
            try:
                found = json.loads(bytes(self.fetch(f"{writing.Site.base}/closes-of?names={','.join(names)}")))
            except Exception:  # the browser's own kinds of errors
                break
            self.read |= {names[name]: values for name, values in found.items() if name in names}
        for ticker in missing:
            if ticker not in self.read:
                self.read[ticker] = json.loads(bytes(self.fetch(f"{writing.Site.base}/closes/{writing.file_name(ticker)}.json")))

    def frame(self, name, index, columns):
        tickers = list(columns)
        self.bring(tickers)
        found = {}
        for ticker in tickers:
            day, start, *values = self.read[ticker][name]
            if day != str(index[-1].date()):  # an open page of the last version, or a file that the browser kept from it
                raise ValueError(f"The closes of {ticker} end on {day}, and the others on {index[-1]:%Y-%m-%d}")
            found[ticker] = [None] * (start if values else len(index)) + values
        return pd.DataFrame(found, index=index, columns=columns, dtype=float)


class Closes:
    """One of the tables of closes: a row for each day and a column for each company."""

    empty = False

    def __init__(self, name, index, columns, files):
        self.name, self.index, self.columns, self.files = name, index, columns, files
        self.known = frozenset(columns)

    def copy(self, deep=False):
        return self

    def __len__(self):
        return len(self.index)

    def __contains__(self, ticker):
        return ticker in self.known

    def __iter__(self):
        return iter(self.columns)

    def __getitem__(self, wanted):
        if isinstance(wanted, str):
            return self[[wanted]][wanted]
        if not (isinstance(wanted, list) and all(isinstance(one, str) for one in wanted)):
            raise TypeError("The browser gets closes by company, see own_prices.py")
        if unknown := [ticker for ticker in wanted if ticker not in self.known]:
            raise KeyError(unknown)
        return self.files.frame(self.name, self.index, pd.Index(wanted, dtype=self.columns.dtype))

    def get(self, ticker, other=None):
        return self[ticker] if ticker in self else other


class Quotes:
    """portfolio_store.market_data's table. read(ticker) gives [price, change, name] or None, and index has every company and fund."""

    def __init__(self, index, read):
        self.index, self.read = index, read

    def of(self, tickers):
        """A real table of some of them."""
        rows = {ticker: found[:2] for ticker in tickers if (found := self.read(ticker))}
        return pd.DataFrame.from_dict(rows, orient="index", columns=["price", "change"], dtype=float)

    def __getitem__(self, column):
        return Column(self.read, ("price", "change").index(column))


class Column:
    def __init__(self, read, at):
        self.read, self.at = read, at

    def get(self, ticker, other=None):
        found = self.read(ticker)
        return other if found is None or found[self.at] is None else found[self.at]

    def __contains__(self, ticker):
        return self.read(ticker) is not None

    def __getitem__(self, ticker):
        if ticker not in self:
            raise KeyError(ticker)
        return self.get(ticker)

    def to_dict(self):
        return self
