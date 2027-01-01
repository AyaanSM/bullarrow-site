"""Past prices of US stocks and funds from Twelve Data, in the shape of yfinance's answers. Every file of past prices comes through download().

OFF until the repository variable HISTORY_FROM is "twelve". Without it, download() is yfinance's. It also needs, and says so when one is missing:
    TWELVE_DATA_KEY       the key, a secret
    PRIVATE_FILES         and PUBLIC_FILES "off": their terms don't allow whole files of prices where anybody can download them
    REPOSITORY_PRIVATE    "true", as the jobs save closing prices in data/. The workflows fill it in from GitHub
    TWELVE_CREDITS        prices a minute that the plan allows (610 for $149 a month, 1597 for $299), a variable

It is apart from PRICES_FROM (twelve_data.py), because live prices can be switched while the repository is still public.

One credit buys up to 5,000 bars of one stock in one kind of adjustment. Daily bars need three kinds: "splits" is Yahoo's Close, "all" its
Adj Close, and "none" tells the splits. The lists of dividends and splits themselves cost 20 credits a stock, so both are worked out from
the prices instead. A split that they don't list is taken from data/split_history.csv.gz, and share_mergers.py then puts the prices right.

Stocks that paid something before a merger of shares or a business given to the owners stay with Yahoo too, see doubtful(). With a paid
plan, look whether their list of dividends has those right.

Indexes, currencies, futures, coins, mutual funds, foreign stocks and whatever they have no answer for stay with Yahoo. Each answer from
there is printed, as those may not be shown to people who pay. They have no prices of companies that are gone.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd
import yfinance as yf

import share_mergers
import twelve_data

ADDRESS = "https://api.twelvedata.com/time_series"
INTERVALS = {"1d": "1day", "1mo": "1month", "15m": "15min"}
MOST = 5000  # bars in an answer
BATCH = 20  # stocks in a request
CALM, BUSY = 0.9, 0.04  # the share of the credits used here. While shares trade, twelve_data.py uses the others
OPEN = (pd.Timedelta(hours=9), pd.Timedelta(hours=16, minutes=20))
TRIES, WAIT = 4, 61
FIELDS = {"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}
SPLITS_FILE = Path(__file__).resolve().parent / "data" / "split_history.csv.gz"
SMALLEST_SPLIT = 0.01  # a smaller change of the ratio is rounding
NEAR = pd.Timedelta(days=10)  # two sources can mean the same split
SMALLEST_PAID = 0.00002  # of the price. NVIDIA pays 0.00005 of it


def is_on():
    if os.environ.get("HISTORY_FROM") != "twelve":
        return False
    needed = {"TWELVE_DATA_KEY": bool(os.environ.get("TWELVE_DATA_KEY")), "PRIVATE_FILES": bool(os.environ.get("PRIVATE_FILES")),
              'PUBLIC_FILES "off"': os.environ.get("PUBLIC_FILES") == "off", "a private repository": os.environ.get("REPOSITORY_PRIVATE") == "true"}
    if missing := [name for name, there in needed.items() if not there]:
        raise RuntimeError(f"HISTORY_FROM is twelve, which needs {', '.join(missing)}")
    return True


# ---------------------------------------------------------------- asking

class Budget:
    """Lets no more credits through in a minute than the plan has."""

    def __init__(self, clock=time.monotonic, wait=time.sleep):
        self.clock, self.wait, self.used, self.lock = clock, wait, [], threading.Lock()

    def room(self):
        now = pd.Timestamp.now(tz="America/New_York")
        trading = now.weekday() < 5 and OPEN[0] <= now - now.normalize() <= OPEN[1]
        return max(int(int(os.environ.get("TWELVE_CREDITS") or 610) * (BUSY if trading else CALM)), 1)

    def take(self, credits):
        with self.lock:
            while True:
                now = self.clock()
                self.used = [(when, count) for when, count in self.used if now - when < WAIT]
                if not self.used or sum(count for _, count in self.used) + credits <= self.room():
                    self.used.append((now, credits))
                    return
                self.wait(max(self.used[0][0] + WAIT - now, 0.1))


BUDGET = Budget()


def ask(tickers, **more):
    """{ticker: bars} for one request, oldest first. A stock that they don't have is left out. Raises after several failures."""
    names = {twelve_data.their_name(ticker): ticker for ticker in tickers}
    query = urllib.parse.urlencode({"symbol": ",".join(names), "order": "asc", "dp": 8, **more})
    request = urllib.request.Request(f"{ADDRESS}?{query}", headers={"Authorization": f"apikey {os.environ['TWELVE_DATA_KEY']}", "User-Agent": "Mozilla/5.0"})
    for left in range(TRIES)[::-1]:
        BUDGET.take(len(names))
        try:
            with urllib.request.urlopen(request, timeout=120) as answer:
                found = json.load(answer)
            code = found.get("code") if found.get("status") == "error" else None
        except urllib.error.HTTPError as error:
            found, code = {}, error.code
        except (OSError, ValueError):
            found, code = {}, 500
        if code in (400, 404):  # none of these stocks, or none of these days
            return {}
        if code is None:
            answers = {next(iter(names)): found} if len(names) == 1 else found
            busy = [name for name in names if (answers.get(name) or {}).get("code") == 429]
            if not busy:
                return {names[name]: one["values"] for name, one in answers.items() if name in names and isinstance(one, dict) and one.get("values")}
            code = 429
        if not left or code in (401, 403):
            raise RuntimeError(f"Twelve Data answered {code}")
        BUDGET.wait(WAIT if code == 429 else 5)


def bars(tickers, interval, adjust, since=None):
    """{ticker: table with a row per bar}, in one kind of adjustment, from the day since or as far back as they go."""
    room, found, queue = min(BATCH, BUDGET.room()), {}, [(ticker, None) for ticker in tickers]
    more = {"interval": INTERVALS[interval], "adjust": adjust, "outputsize": MOST, **({"timezone": "UTC"} if interval.endswith("m") else {})}
    if since is not None:
        more["start_date"] = f"{since:%Y-%m-%d}"
    while queue:
        until = queue[0][1]
        batch = [ticker for ticker, day in queue if day == until][:room]
        queue = [one for one in queue if one not in {(ticker, until) for ticker in batch}]
        for ticker, values in ask(batch, **more, **({"end_date": until} if until else {})).items():
            table = pd.DataFrame(values)
            table.index = pd.DatetimeIndex(pd.to_datetime(table.pop("datetime")), name="Date")
            table = table.reindex(columns=list(FIELDS)).apply(pd.to_numeric, errors="coerce").rename(columns=FIELDS).sort_index()
            pages = found.setdefault(ticker, [])
            further = not pages or table.index[0] < pages[-1].index[0]
            pages.append(table)
            # A full answer holds the newest bars, so the older ones are asked for next
            if len(values) >= MOST and further and (since is None or table.index[0] > since):
                queue.append((ticker, f"{table.index[0]:%Y-%m-%d}"))
    return {ticker: _joined(tables) for ticker, tables in found.items()}


def _joined(tables):
    whole = pd.concat(tables).sort_index()
    return whole[~whole.index.duplicated(keep="last")]


# ---------------------------------------------------------------- what the prices tell

def splits_of(plain, split):
    """{day: ratio} from prices as they were paid and prices in today's shares: how many shares one became."""
    times = (plain / split).dropna()
    # one share of $0.02 is rounded so much that the ratio wavers. A split stays
    before, after = times.rolling(3, min_periods=1).median().shift(), times[::-1].rolling(3, min_periods=1).median()[::-1]
    step, kept = times.shift() / times, before / after
    real = (abs(step - 1) > SMALLEST_SPLIT) & (abs(kept / step - 1) < SMALLEST_SPLIT)
    return step[real].map(_tidy)


def _tidy(ratio):
    """1.9999997 is 2, and 0.0333334 is one of 30."""
    for value in (ratio, 1 / ratio):
        if abs(value - round(value)) < 0.002 * value and round(value) >= 1:
            return float(round(value)) if value == ratio else 1 / round(value)
    return round(ratio, 5)


def paid_of(split, whole):
    """What was paid per share on each day, in today's shares, from prices without and with it."""
    kept = whole / split
    share = kept / kept.shift() - 1  # they lower a price P by P / (P + paid)
    paid = (share * split.shift()).where(share > SMALLEST_PAID, 0.0).fillna(0.0)
    now = pd.Timestamp.now(tz="America/New_York")
    if now - now.normalize() < OPEN[1]:  # the two kinds of prices came a moment apart, so today's differ while shares trade
        paid[paid.index >= now.tz_localize(None).normalize()] = 0.0
    return paid


def doubtful(splits, paid):
    """Whether what was paid can't be trusted. Before a split that isn't one share into two, three and so on, such as a merger of shares
    or a business given to the owners, they count the split twice. Seen at GE, AT&T and Realty Income on 2026-12-31."""
    odd = [day for day, ratio in splits.items() if ratio < 1 or abs(ratio - round(ratio)) > 0.001]
    return bool(odd) and bool(paid[paid.index < max(odd)].any())


def with_known(ticker, splits, days):
    """The splits, and those in our own list that theirs misses."""
    known = _known_splits()
    known = known[known["ticker"].eq(ticker) & known["date"].between(days[0], days[-1])]
    missing = [(day, ratio) for day, ratio in zip(known["date"], known["ratio"]) if not (abs(splits.index - day) <= NEAR).any()]
    for day, ratio in missing:
        later = days[days >= day]
        if len(later):
            splits[later[0]] = ratio
    return splits


def _known_splits():
    if not hasattr(_known_splits, "table"):
        _known_splits.table = pd.read_csv(SPLITS_FILE, keep_default_na=False, parse_dates=["date"])
    return _known_splits.table


def daily(tickers, since):
    """{ticker: table with yfinance's columns for auto_adjust=False and actions=True}"""
    split = bars(tickers, "1d", "splits", since)
    whole, plain = bars(list(split), "1d", "all", since), bars(list(split), "1d", "none", since)
    tables = {}
    for ticker, table in split.items():
        if ticker not in whole or ticker not in plain:
            continue
        own = table.dropna(subset=["Close"])
        if own.empty:
            continue
        paid = paid_of(own["Close"], whole[ticker]["Close"].reindex(own.index).fillna(own["Close"]))
        splits = with_known(ticker, splits_of(plain[ticker]["Close"], own["Close"]), own.index)
        if doubtful(splits, paid):
            continue
        # Lowered in Yahoo's way, so that a return is the same as before the switch
        own = own.assign(**{"Adj Close": own["Close"] * share_mergers.adjustment(own["Close"], paid), "Dividends": paid, "Stock Splits": splits.reindex(own.index).fillna(0.0)})
        tables[ticker] = own
    return tables


# ---------------------------------------------------------------- what the others use

def since_of(period=None, start=None):
    if start is not None:
        return pd.Timestamp(start).tz_localize(None)
    if period in (None, "max"):
        return None
    count, unit = int(period.rstrip("dmoy")), period.lstrip("0123456789")
    if unit == "d":  # yfinance counts days of trading
        return pd.Timestamp.now().normalize() - pd.offsets.BDay(count + count // 20)
    return pd.Timestamp.now().normalize() - pd.DateOffset(**{{"mo": "months", "y": "years"}[unit]: count})


def ours(tickers, period=None, start=None, interval="1d", auto_adjust=True, actions=False):
    """yfinance's wide table for the stocks that they have: a column per field and ticker."""
    since = since_of(period, start)
    if interval == "1d":
        tables = daily(tickers, since)
        if auto_adjust:
            for table in tables.values():
                lower = table["Adj Close"] / table["Close"]
                table[["Open", "High", "Low", "Close"]] = table[["Open", "High", "Low", "Close"]].mul(lower, axis=0)
        drop = [*(["Adj Close"] if auto_adjust else []), *([] if actions else ["Dividends", "Stock Splits"])]
        tables = {ticker: table.drop(columns=drop) for ticker, table in tables.items()}
    else:  # yfinance doesn't lower bars within the day for dividends either
        if interval == "1mo" and auto_adjust:
            days = daily(tickers, since)
            tables = {ticker: table[["Adj Close"]].groupby(table.index.to_period("M").to_timestamp()).last().rename(columns={"Adj Close": "Close"}) for ticker, table in days.items()}
        else:
            tables = bars(tickers, interval, "splits", since)
    if not tables:
        return pd.DataFrame()
    wide = pd.concat(tables, axis=1, names=["Ticker", "Price"]).swaplevel(axis=1).sort_index(axis=1).sort_index()
    if interval.endswith("m"):
        wide.index = wide.index.tz_localize("UTC").rename("Datetime")
    return wide


def download(tickers, group_by="column", **options):
    """Like yfinance.download, for a list of tickers. While Twelve Data is on, the prices of what it has come from there."""
    interval = options.get("interval", "1d")
    if not is_on() or interval not in INTERVALS:
        return yf.download(tickers, group_by=group_by, **options)
    asked = [ticker for ticker in tickers if twelve_data.has(ticker)]
    parts = [ours(asked, **{name: options[name] for name in ("period", "start", "interval", "auto_adjust", "actions") if name in options})] if asked else []
    got = set(parts[0].columns.get_level_values("Ticker")) if parts and len(parts[0]) else set()
    if others := [ticker for ticker in tickers if ticker not in got]:
        if left := [ticker for ticker in others if ticker in asked]:
            print(f"    No answer from Twelve Data, or payments that can't be right, for {', '.join(left)}. Asking Yahoo", flush=True)
        theirs = yf.download(others, group_by="column", **options)
        if theirs is not None and len(theirs):
            if len(parts) and len(parts[0]) and theirs.index.tz is not None and parts[0].index.tz is None:
                theirs.index = theirs.index.tz_localize(None)
            parts.append(theirs)
    parts = [part for part in parts if part is not None and len(part)]
    if not parts:
        return pd.DataFrame()
    whole = pd.concat(parts, axis=1).sort_index()
    whole.columns.names = ["Price", "Ticker"]
    return whole.swaplevel(axis=1).sort_index(axis=1) if group_by == "ticker" else whole


def one(ticker, since):
    """(close in today's shares, close with everything paid, splits by day) of one stock, or None. For fetch_backtest_data.py."""
    table = daily([ticker], since).get(ticker)
    return None if table is None else (table["Close"], table["Adj Close"], table["Stock Splits"][table["Stock Splits"] > 0])
