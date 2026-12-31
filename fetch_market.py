"""Takes a snapshot of today's market. Runs on a schedule on GitHub, never for a visitor.

Usage:  python fetch_market.py            today's snapshot, in about a minute
        python fetch_market.py --watch    a new snapshot every minute until the market closes, each one published. Where there
                                         is private storage, the main markets go there every 15 seconds too
        python fetch_market.py --closes   the daily closes every other page uses, in about twenty minutes

Writes  data/market_today.json.gz   quotes for every stock, index moves and what comes next
                                    before the open, the last one stays and gets the futures as "early"
        night_us.json               coins, currencies, commodities and indexes abroad, once a minute day and night, from fetch_feed.py
        now_us.json                 the main markets of the last seconds, only in the private storage, see market_files.py
        largest_us.json             the largest companies of the same seconds, as many as fit in that one request
        prices_us.json              every price of the last snapshot. The site shows these two at once, without waiting for live.py
        data/prices.csv, breadth.csv, fund_prices.csv and commodities.csv, with --closes

Yahoo answers 300 symbols in one request, so a snapshot takes about 20 requests. While watching, the 1,200 core stocks are renewed every minute and the 4,000 smaller ones every 5 minutes.
Measured on 2026-12-24: Yahoo gives most US stocks within seconds, but about 300 of the 1,200 in the core, nearly all listed on the New York Stock Exchange, about 15 minutes late. The "time" column has the time of each price.
"""

import argparse
import functools
import json
import os
import sys
import threading
import time

import pandas as pd
import yfinance as yf
from yfinance.data import YfData

import day_stories
import fetch_data as source
import home_stories
import market_feed as feed
import market_files
import market_groups as groups
import market_today as market
import time_limit
import twelve_data
import us_holidays

QUOTES_URL = "https://query1.finance.yahoo.com/v7/finance/quote"
CALENDAR_URL = "https://query1.finance.yahoo.com/v1/finance/visualization"
QUOTES_PER_REQUEST = 300
WAITS = (5, 20, 60)
WATCH_WAITS = (2, 5)  # shorter while watching, since the next round comes within a minute anyway
WATCH_EVERY = 60  # seconds between snapshots
ROUND_LIMIT = 240  # seconds. A round usually takes ten
LINES_EVERY, EVENTS_EVERY, MORE_EVERY = 5 * 60, 15 * 60, 5 * 60
EARLY_EVERY = 5 * 60  # seconds between looks at the futures before the open
QUICK_FILE, LARGEST_FILE, PRICES_FILE, NIGHT_FILE = "now_us.json", "largest_us.json", "prices_us.json", "night_us.json"
AWAKE = 60 * 60  # seconds since its last trade in which a market counts as open. Many exchanges are 15 minutes late, and the page says how old each price is
QUICK_EVERY = 15  # seconds between looks at the main markets
QUICK_LONGEST = 240  # seconds that they wait at most after Yahoo refused several times
WATCH_LIMIT = 5.6 * 3600  # GitHub stops a job after six hours, and the next one in line takes over
MOST_FAILURES = 20  # in a row. After that the job ends with an error, which GitHub reports by email

INDEXES = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^DJI": "Dow 30", "^RUT": "Small companies"}
HOME = ("^GSPC", "^IXIC", "^DJI")  # the row at the top of Home, as in home_today.ROWS
# What Home shows of the same markets while they are closed. Yahoo is 10 minutes late with them
FUTURES = {"ES=F": "S&P 500", "NQ=F": "Nasdaq 100", "YM=F": "Dow 30"}
NIGHT_STARTS = pd.Timedelta(minutes=30)  # futures pause for an hour a day, and a longer gap than this is that pause
# name, and how the value is written
OTHERS = {
    "^VIX": ("Fear gauge (VIX)", "number"), "^TNX": ("10-year Treasury yield", "yield"), "CL=F": ("Oil", "dollars"),
    "GC=F": ("Gold", "dollars"), "BTC-USD": ("Bitcoin", "dollars"), "DX-Y.NYB": ("US dollar index", "number"),
}
SECTORS = {
    "XLK": "Information Technology", "XLF": "Financials", "XLV": "Health Care", "XLE": "Energy", "XLI": "Industrials",
    "XLY": "Consumer Discretionary", "XLP": "Consumer Staples", "XLU": "Utilities", "XLC": "Communication Services",
    "XLB": "Materials", "XLRE": "Real Estate",
}
# The start of Yahoo's name for each release, and a plain one. Hundreds more are left out.
EVENTS = {
    "fomc decision fed funds": "Federal Reserve interest rate decision",
    "non-farm payrolls": "Jobs report: jobs added", "unemployment rate": "Jobs report: unemployment rate",
    "cpi yy, nsa": "Consumer inflation (CPI)", "core cpi yy": "Consumer inflation without food and energy",
    "ppi final demand yy": "Producer inflation (PPI)", "pce price index yy": "The Fed's inflation measure (PCE)",
    "core pce price index yy": "The Fed's inflation measure without food and energy",
    "gdp advance": "Economic growth (GDP), first estimate", "gdp 2nd estimate": "Economic growth (GDP), second estimate",
    "gdp final": "Economic growth (GDP), final", "retail sales mm": "Retail sales",
    "ism manufacturing pmi": "Factory activity (ISM)", "ism n-mfg pmi": "Services activity (ISM)",
    "jolts job openings": "Job openings", "initial jobless clm": "New unemployment claims",
    "adp national employment": "Private jobs added (ADP)", "consumer confidence": "Consumer confidence",
    "u mich sentiment": "Consumer sentiment", "durable goods": "Factory orders for long-lasting goods",
}
EVENT_DAYS = 16
ASKED_FOR_STATE = ["AAPL", "MSFT", "KO"]  # with Twelve Data's prices, Yahoo still says whether the market is open


def forget_login():
    """Make yfinance ask Yahoo for a new access code.

    When Yahoo refuses the code request, yfinance keeps the refusal text as if it were the code, and every
    later request in the same run fails with HTTP 401.
    """
    yahoo = YfData()
    yahoo._crumb = None


def ask(call, waits=WAITS):
    """Run a request, waiting and retrying when Yahoo refuses it."""
    for wait in (*waits, None):
        try:
            answer = call()
            if answer.status_code == 200:
                return answer.json()
            problem = f"HTTP {answer.status_code}"
            if answer.status_code == 401:
                forget_login()
        except Exception as exc:
            problem = type(exc).__name__
        if wait is None:
            print(f"    gave up: {problem}")
            return None
        print(f"    {problem}, waiting {wait}s", flush=True)
        time.sleep(wait)


def fetch_quotes(symbols, waits=WAITS, timeout=30):
    quotes = {}
    for start in range(0, len(symbols), QUOTES_PER_REQUEST):
        batch = symbols[start:start + QUOTES_PER_REQUEST]
        answer = ask(lambda: YfData().get(QUOTES_URL, params={"symbols": ",".join(batch)}, timeout=timeout), waits)
        for quote in ((answer or {}).get("quoteResponse") or {}).get("result") or []:
            quotes[quote["symbol"]] = quote
        time.sleep(source.REQUEST_DELAY)
    return quotes


def change_of(quote):
    percent = source.to_number(quote.get("regularMarketChangePercent"))
    return None if percent is None else round(percent / 100, 6)


def stock_row(ticker, company, sector, quote, now):
    number = lambda key: source.to_number(quote.get(key))
    first = number("firstTradeDateMilliseconds")
    return {
        "ticker": ticker, "company": company, "sector": sector, "price": number("regularMarketPrice"),
        "change": change_of(quote), "volume": number("regularMarketVolume"),
        "averageVolume": number("averageDailyVolume3Month"), "marketCap": number("marketCap"),
        "open": number("regularMarketOpen"), "dayHigh": number("regularMarketDayHigh"), "dayLow": number("regularMarketDayLow"),
        "yearHigh": number("fiftyTwoWeekHigh"), "yearLow": number("fiftyTwoWeekLow"),
        "daysListed": None if first is None else int((now.timestamp() - first / 1000) // 86400),
        "time": number("regularMarketTime"), "nextEarnings": number("earningsTimestampStart"),
        "nextEarningsIsEstimate": bool(quote.get("isEarningsDateEstimate")),
    }


def board_row(quote):
    """A market on the dashboard. points is the change in the price itself."""
    points = source.to_number(quote.get("regularMarketChange"))
    return {
        "price": source.to_number(quote.get("regularMarketPrice")), "change": change_of(quote),
        "points": None if points is None else round(points, 6), "time": source.to_number(quote.get("regularMarketTime")),
        "open": source.to_number(quote.get("regularMarketOpen")), "dayHigh": source.to_number(quote.get("regularMarketDayHigh")),
        "dayLow": source.to_number(quote.get("regularMarketDayLow")), "volume": source.to_number(quote.get("regularMarketVolume")) or 0,
        **({"supply": supply, "most": source.to_number(quote.get("maxSupply"))} if (supply := source.to_number(quote.get("circulatingSupply"))) else {}),  # how many coins there are, and can be
    }


def usable(quote):
    return bool(quote) and source.to_number(quote.get("regularMarketPrice")) is not None and change_of(quote) is not None


def fetch_day_lines(symbols):
    """Five-minute prices of the latest session, for the small charts. Empty lists on failure."""
    try:
        raw = yf.download(list(symbols), period="1d", interval="5m", progress=False, threads=False, auto_adjust=True)
        closes = raw["Close"]
        return {symbol: closes[symbol].dropna().round(2).tolist() if symbol in closes else [] for symbol in symbols}
    except Exception as exc:
        print(f"    no day lines: {type(exc).__name__}")
        return {symbol: [] for symbol in symbols}


def since_the_pause(closes):
    """The prices since futures last started trading, which is 6 PM the evening before in New York."""
    closes = closes.dropna()
    starts = closes.index[closes.index.to_series().diff() > NIGHT_STARTS]
    return closes[starts[-1]:] if len(starts) else closes


def read_early():
    """The futures as {taken, futures: [{symbol, name, price, change, points, time, line, started}]}. started is when the first point of the line is from."""
    quotes = fetch_quotes(list(FUTURES), WATCH_WAITS, timeout=15)
    if not all(usable(quotes.get(symbol)) for symbol in FUTURES):
        raise RuntimeError("Yahoo didn't answer for the futures")
    closes, rows = yf.download(list(FUTURES), period="2d", interval="5m", progress=False, threads=False)["Close"], []
    for symbol, name in FUTURES.items():
        row, line = board_row(quotes[symbol]), since_the_pause(closes[symbol]) if symbol in closes else pd.Series(dtype=float)
        rows.append({
            "symbol": symbol, "name": name, **{part: row[part] for part in ("price", "change", "points", "time")},
            "line": line.round(2).tolist(), "started": int(line.index[0].timestamp()) if len(line) else None,
        })
    return {"taken": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), "futures": rows}


def publish_early():
    """The last snapshot again, with the futures. Every price in it keeps its own time."""
    last = feed.newest(feed.read_local(), feed.read_remote())
    if last is None:
        raise RuntimeError("there is no snapshot yet")
    early = read_early()
    save_snapshot(last | {"taken": early["taken"], "early": early, "events": fetch_events(pd.Timestamp(early["taken"])) or last["events"]})
    publish()


def plain_event(name):
    """The plain name for a release worth showing, or None. The longest match wins."""
    name = name.lower().strip()
    matches = [start for start in EVENTS if name.startswith(start)]
    return EVENTS[max(matches, key=len)] if matches else None


def fetch_events(now):
    """Important US economic releases in the coming two weeks."""
    fields = ["econ_release", "startdatetime", "period", "consensus_estimate", "prior_release_actual"]
    rows = []
    for offset in (0, 100, 200):
        body = {
            "sortType": "ASC", "entityIdType": "economic_event", "sortField": "startdatetime",
            "includeFields": fields, "size": 100, "offset": offset,
            "query": {"operator": "and", "operands": [
                {"operator": "gte", "operands": ["startdatetime", f"{now:%Y-%m-%d}"]},
                {"operator": "lte", "operands": ["startdatetime", f"{now + pd.Timedelta(days=EVENT_DAYS):%Y-%m-%d}"]},
                {"operator": "eq", "operands": ["country_code", "US"]},
            ]},
        }
        answer = ask(lambda: YfData().post(CALENDAR_URL, params={"lang": "en-US", "region": "US"}, body=body))
        try:
            document = answer["finance"]["result"][0]["documents"][0]
            names = [column["id"] for column in document["columns"]]
            page = [dict(zip(names, row)) for row in document["rows"]]
        except (KeyError, IndexError, TypeError):
            break
        rows += page
        if len(page) < 100:
            break
    events = {}
    for row in rows:
        name = plain_event(row["econ_release"])
        if name:
            events.setdefault((name, row["startdatetime"]), {
                "name": name, "time": row["startdatetime"], "period": row.get("period") or "",
            })
    return sorted(events.values(), key=lambda event: event["time"])


def fetch_prices(symbols, own, waits=WAITS, timeout=30):
    """Quotes by symbol. own is twelve_data.Prices or None. What it has no newer price of comes from Yahoo."""
    theirs = own.quotes() if own else {}
    found = fetch_quotes([symbol for symbol in symbols if symbol not in theirs], waits, timeout)
    return found | {symbol: theirs[symbol] for symbol in symbols if symbol in theirs}


@functools.lru_cache(maxsize=1)
def _saved_facts(folder=source.DATA_DIR):
    """What Twelve Data's prices come without: each company's size at its last saved close, and the rest of its quote at Yahoo."""
    table = pd.read_csv(folder / "stock_data.csv", index_col="ticker", keep_default_na=False, na_values=[""], usecols=["ticker", "price", "marketCap", "averageVolume", "listedSince", "nextEarnings", "nextEarningsIsEstimate"])
    seconds = lambda column: {ticker: day.timestamp() for ticker, day in pd.to_datetime(table[column], errors="coerce", utc=True).dropna().items()}
    listed, reports, last = seconds("listedSince"), seconds("nextEarnings"), last_closes(folder)
    facts = {}
    for ticker, row in table.iterrows():
        close = last.get(ticker) or row["price"]
        facts[ticker] = {
            "size": row["marketCap"] * close / row["price"] if row["price"] > 0 and row["marketCap"] > 0 else None, "averageDailyVolume3Month": row["averageVolume"],
            "firstTradeDateMilliseconds": listed[ticker] * 1000 if ticker in listed else None, "earningsTimestampStart": reports.get(ticker), "isEarningsDateEstimate": str(row["nextEarningsIsEstimate"]) == "True",
        }
    return facts


def with_facts(ticker, quote):
    """A quote of Twelve Data with the rest from the saved figures. The size moves with the price. Yahoo's quotes stay as they are."""
    if "before" not in quote:
        return quote
    facts = _saved_facts().get(ticker, {})
    size, percent = facts.get("size"), quote["regularMarketChangePercent"]
    return quote | {name: value for name, value in facts.items() if name != "size"} | {"marketCap": size * (1 + percent / 100) if size and percent is not None else size}


def last_closes(folder=source.DATA_DIR):
    return _closes(folder / "prices.csv").ffill().iloc[-1].dropna().to_dict()


def follow_twelve():
    """Starts Twelve Data's prices, or gives None while they are off, which they are unless PRICES_FROM says otherwise."""
    if not twelve_data.is_on():
        return None
    known = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker", "marketCap"])
    known["marketCap"] = pd.to_numeric(known["marketCap"], errors="coerce")
    core = set(source.core_of(known["ticker"]))
    largest = known[known["ticker"].isin(core)].sort_values("marketCap", ascending=False)["ticker"].tolist()
    funds = pd.read_csv(source.DATA_DIR / "funds.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    shown = [market.symbol for group in groups.GROUPS.values() for market in group.markets]
    return twelve_data.Prices([*shown, *SECTORS, *largest], [*groups.MARKETS, *funds], [ticker for ticker in known["ticker"] if ticker not in core], last_closes()).start()


def read_market(waits=WAITS, timeout=30, own=None):
    """The prices of a snapshot, without charts, headlines and calendar. None if too few stocks answered. own is as in fetch_prices."""
    now = pd.Timestamp.now(tz="UTC")
    known = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker", "company", "sector"])
    known = known[known["ticker"].isin(source.core_of(known["ticker"]))]
    funds = pd.read_csv(source.DATA_DIR / "funds.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    quotes = fetch_prices(list(dict.fromkeys([*INDEXES, *OTHERS, *SECTORS, *groups.MARKETS, *funds, *known["ticker"]])), own, waits, timeout)
    stocks = [
        stock_row(row.ticker, row.company, row.sector, with_facts(row.ticker, quotes[row.ticker]), now)
        for row in known.itertuples(index=False) if row.ticker in quotes
    ]
    if len(stocks) < source.MIN_COVERAGE * len(known) or "^GSPC" not in quotes:
        print(f"Got {len(stocks)} of {len(known)} stocks, which is too few to use.")
        return None
    # A stock's quote tells whether shares trade right now. Index quotes close a little later. Twelve Data's don't say it.
    states = pd.Series([quotes[row["ticker"]].get("marketState") for row in stocks]).dropna()
    if own:
        states = pd.Series([quote.get("marketState") for quote in fetch_quotes(ASKED_FOR_STATE, waits, timeout).values()]).dropna()
        if states.empty:
            return None
    return {
        "taken": now.isoformat(timespec="seconds"),
        "marketTime": pd.Timestamp(pd.Series([row["time"] for row in stocks]).median(), unit="s", tz="UTC").isoformat(timespec="seconds"),
        "state": states.mode().iloc[0],
        "indexes": [
            {"symbol": symbol, "name": name, "price": quotes[symbol]["regularMarketPrice"], "change": change_of(quotes[symbol]), "line": []}
            for symbol, name in INDEXES.items() if symbol in quotes and change_of(quotes[symbol]) is not None
        ],
        "others": [
            {"symbol": symbol, "name": name, "kind": kind, "price": quotes[symbol]["regularMarketPrice"],
             "change": change_of(quotes[symbol]), "points": source.to_number(quotes[symbol].get("regularMarketChange"))}
            for symbol, (name, kind) in OTHERS.items() if symbol in quotes and change_of(quotes[symbol]) is not None
        ],
        "sectors": [{"name": name, "change": change_of(quotes[symbol])} for symbol, name in SECTORS.items() if symbol in quotes],
        "board": {symbol: board_row(quotes[symbol]) for symbol in groups.MARKETS if usable(quotes.get(symbol))},
        "funds": [{"ticker": ticker, **board_row(quotes[ticker])} for ticker in funds if usable(quotes.get(ticker))],
        "stocks": stocks,
    }


def read_more(waits=WAITS, timeout=30, own=None):
    """The prices of the companies outside the core, or None if too few answered. No list ranks them, so they need less."""
    known = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    core = set(source.core_of(known))
    wanted = [ticker for ticker in known if ticker not in core]
    quotes = fetch_prices(wanted, own, waits, timeout)
    rows = [{"ticker": ticker, **board_row(quotes[ticker])} for ticker in wanted if usable(quotes.get(ticker))]
    for row in rows:
        del row["points"]  # nothing shows it, and the file is read by the app every minute
    return rows if len(rows) >= source.MIN_COVERAGE * len(wanted) else None


def with_lines(prices, lines):
    """Adds the small charts. They are renewed less often than the prices, so each ends at the price shown."""
    return prices | {"indexes": [
        item | {"line": [*lines[item["symbol"]], round(item["price"], 2)] if lines.get(item["symbol"]) else []}
        for item in prices["indexes"]
    ]}


def old_more():
    return (feed.read_local() or {}).get("more", [])


def with_stories(prices, told, folder=source.DATA_DIR):
    """Adds the stories for Home that these prices tell. Whatever goes wrong here, the prices still go out."""
    try:
        closes = _closes(folder / "prices.csv")
        own = set(_own(folder / "stock_data.csv"))
        return prices | {"told": day_stories.find(prices | {"stocks": [one for one in prices["stocks"] if one["ticker"] in own]}, closes, told, prices["taken"])}
    except Exception as exc:
        print(f"    no stories: {type(exc).__name__}: {exc}", flush=True)
        return prices | {"told": told}


@functools.lru_cache(maxsize=2)
def _closes(path):
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


@functools.lru_cache(maxsize=2)
def _own(path):
    """The companies that Home speaks of."""
    return tuple(home_stories.based_at_home(pd.read_csv(path, usecols=["ticker", "country"], keep_default_na=False), "us")["ticker"])


def told_before(local=feed.LOCAL_FILE, remote=feed.REMOTE_FILE):
    return (feed.newest(feed.read_local(local), feed.read_remote(remote)) or {}).get("told", [])


def take_snapshot():
    """Everything the Today page shows, or None if Yahoo didn't answer for enough stocks."""
    prices = read_market()
    if prices is None:
        print("NOT SAVED: the last snapshot was left alone.")
        return None
    return with_stories(with_lines(prices, fetch_day_lines(INDEXES)), told_before()) | {"more": read_more() or old_more()} | {"events": fetch_events(pd.Timestamp(prices["taken"]))}


def save_snapshot(snapshot):
    temporary = feed.LOCAL_FILE.with_suffix(".tmp")
    temporary.write_bytes(feed.pack(snapshot))
    os.replace(temporary, feed.LOCAL_FILE)


def publish(file=feed.LOCAL_FILE):
    """Replace the file that the app and the fast site read. Raises an error if it isn't taken."""
    market_files.put(file, timeout=60)


def next_step(prices, now):
    """What the watch does at this moment: "wait" for the open, "go" on, or "stop"."""
    now = market.as_new_york(now)
    minute = now.hour * 60 + now.minute
    if now.day_of_week > 4 or minute >= 16 * 60 + 5:
        return "stop"
    if minute < 9 * 60 + 30:
        return "wait"
    # On holidays and after an early close Yahoo doesn't report regular trading. It can start a little late.
    trading = prices is None or (prices["state"] == "REGULAR" and market.session_date(prices) == now.date())
    return "go" if trading or minute < 9 * 60 + 45 else "stop"


class Watch:
    """Takes and publishes snapshots, and remembers the parts that aren't renewed every time."""

    def __init__(self, own=None):
        self.own = own
        self.lines, self.events, self.more, self.told, self.lines_due, self.events_due, self.more_due = {}, None, None, None, 0, 0, 0

    def round(self):
        """One snapshot. Returns its prices, or raises an error."""
        started = time.monotonic()
        prices = read_market(WATCH_WAITS, timeout=15, own=self.own)
        if prices is None:
            raise RuntimeError("Yahoo didn't answer for enough stocks")
        if started >= self.lines_due:
            self.lines, self.lines_due = fetch_day_lines(INDEXES), started + LINES_EVERY
        if self.events is None:  # show the first prices without waiting for the calendar
            self.events = (feed.read_local() or {}).get("events") or []
        if started >= self.more_due:
            more = read_more(WATCH_WAITS, timeout=15, own=self.own)
            # After a refusal the old prices stay, each with its own time, and the next round tries again.
            self.more = more or self.more or old_more()
            self.more_due = started + (0 if self.own else MORE_EVERY) if more is not None else 0  # those of Twelve Data are here already
        if self.told is None:
            self.told = told_before()
        prices = with_stories(prices, self.told)
        self.told = prices["told"]
        snapshot = with_lines(prices, self.lines) | {"more": self.more, "events": self.events}
        save_snapshot(snapshot)
        send_prices(snapshot)
        publish()
        if started >= self.events_due:
            self.events, self.events_due = fetch_events(pd.Timestamp(prices["taken"])), started + EVENTS_EVERY  # goes out with the next round
        return prices


def price_list(taken, rows):
    """The newest prices for newest.js, as {taken, prices: {ticker: [price, change, time]}}. Without what hasn't traded today, as its change is of another day."""
    opened = market.as_new_york(taken).normalize().timestamp()
    new = {ticker: [row["price"], row["change"], row["time"]] for ticker, row in rows if None not in (row["price"], row["change"], row["time"]) and row["time"] >= opened}
    return json.dumps({"taken": taken, "prices": new}, separators=(",", ":")).encode()


def send_prices(snapshot):
    """Every price of a snapshot, straight to the site. Without it the site has them a minute later, once live.py has drawn its pages."""
    if not market_files.bucket():
        return
    try:
        rows = [(row["ticker"], row) for name in ("more", "funds", "stocks") for row in snapshot[name] or []]
        market_files.put_quick(PRICES_FILE, price_list(snapshot["taken"], [*rows, *snapshot["board"].items()]))
    except Exception as exc:
        print(f"    prices weren't sent: {type(exc).__name__}: {exc}", flush=True)


@functools.lru_cache(maxsize=1)
def largest(most):
    known = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker", "marketCap"])
    known = known[known["ticker"].isin(source.core_of(known["ticker"]))]
    return pd.to_numeric(known.set_index("ticker")["marketCap"], errors="coerce").nlargest(most).index.tolist()


def read_quick(own=None):
    """What two files get: the main markets right now as {taken, state, quotes: {symbol: [price, change, points, time]}}, and price_list
    of the largest companies, and of all that Twelve Data streams while it is on. One request, tried once."""
    symbols = list(dict.fromkeys([*(market.symbol for group in groups.GROUPS.values() for market in group.markets), *HOME]))
    companies = largest(QUOTES_PER_REQUEST - len(symbols))
    answer = YfData().get(QUOTES_URL, params={"symbols": ",".join([*symbols, *companies])}, timeout=5)
    if answer.status_code != 200:
        raise RuntimeError(f"HTTP {answer.status_code}")
    quotes = {quote["symbol"]: quote for quote in answer.json()["quoteResponse"]["result"]}
    state = quotes.get("SPY", quotes.get("XLK", {})).get("marketState")
    if own:
        quotes |= own.quotes()
        companies = list(dict.fromkeys([*companies, *own.streamed]))
    rows = {symbol: board_row(quotes[symbol]) for symbol in symbols if usable(quotes.get(symbol))}
    if len(rows) < source.MIN_COVERAGE * len(symbols):
        raise RuntimeError(f"only {len(rows)} of {len(symbols)} markets")
    taken = pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")
    return {
        "taken": taken, "state": state,
        "quotes": {symbol: [row["price"], row["change"], row["points"], row["time"]] for symbol, row in rows.items()},
    }, price_list(taken, [(ticker, board_row(quotes[ticker])) for ticker in companies if usable(quotes.get(ticker))])


def send_night():
    """The markets that trade right now, also at night and on weekends, straight to the site as {taken, quotes: {symbol: [price, change, points, time, close before]}}.
    Yahoo leaves the change of many futures empty at night, and then prices.js counts it from that close. It is of the same contract as the price: when one contract
    ends, the last close on the page can be that of the old one, and natural gas would seem to fall 12% on a day when it fell 2%."""
    now = pd.Timestamp.now(tz="UTC")
    quotes = fetch_quotes(list(groups.MARKETS), waits=(), timeout=15)
    rows = {symbol: board_row(quote) for symbol, quote in quotes.items()}
    awake = {symbol: [row["price"], row["change"], row["points"], row["time"], source.to_number(quotes[symbol].get("regularMarketPreviousClose"))] for symbol, row in rows.items() if row["price"] is not None and row["time"] and now.timestamp() - row["time"] < AWAKE}
    if awake:
        market_files.put_quick(NIGHT_FILE, json.dumps({"taken": now.isoformat(timespec="seconds"), "quotes": awake}, separators=(",", ":")).encode())
    return len(awake)


def follow_quickly(stop, own=None):
    """Puts the main markets into the private storage every 15 seconds until stop is set. Runs beside the snapshots and never disturbs
    them: whatever goes wrong here, the site still has the prices of the last minute. It leaves access codes to the snapshots too."""
    failures = 0
    while True:
        started = time.monotonic()
        try:
            markets, companies = read_quick(own)
            market_files.put_quick(QUICK_FILE, json.dumps(markets, separators=(",", ":")).encode())
            market_files.put_quick(LARGEST_FILE, companies)
            failures = 0
        except Exception as exc:
            failures += 1
            print(f"    main markets failed: {type(exc).__name__}: {exc}", flush=True)
        wait = min(QUICK_EVERY * 2 ** min(failures, 5), QUICK_LONGEST) if failures else QUICK_EVERY
        if stop.wait(max(wait - (time.monotonic() - started), 1)):
            return


def watch(minutes=None):
    """Publish a new snapshot every minute until the market closes. minutes sets a fixed length, for a test."""
    stop, own = threading.Event(), follow_twelve()
    try:
        return _watch(minutes, stop, own)
    finally:
        stop.set()
        if own:
            own.stop()


def _watch(minutes, stop, own=None):
    quick = None
    began, watcher, prices, failures, early_due = time.monotonic(), Watch(own), None, 0, 0
    while True:
        length = time.monotonic() - began
        step = next_step(prices, pd.Timestamp.now(tz="UTC"))
        if (length >= minutes * 60) if minutes else (step == "stop" or length >= WATCH_LIMIT):
            return True
        if step == "wait" and not minutes:
            if time.monotonic() >= early_due and us_holidays.trades_on(market.as_new_york(pd.Timestamp.now(tz="UTC")).tz_localize(None)):
                early_due = time.monotonic() + EARLY_EVERY
                try:
                    with time_limit.within(ROUND_LIMIT):
                        publish_early()
                except Exception as exc:  # Home then shows the last closing prices
                    print(f"    no futures: {type(exc).__name__}: {exc}", flush=True)
            time.sleep(20)
            continue
        if quick is None and prices and market_files.bucket():  # after the first snapshot, which gets Yahoo's access code
            quick = threading.Thread(target=follow_quickly, args=(stop, own), daemon=True)
            quick.start()
        started = time.monotonic()
        try:
            with time_limit.within(ROUND_LIMIT):  # one that hangs must not either
                prices, failures, result = watcher.round(), 0, "published"
        except Exception as exc:  # one bad minute must not end the day
            failures, result = failures + 1, f"failed: {type(exc).__name__}: {exc}"
        spent = time.monotonic() - started
        print(f"{pd.Timestamp.now(tz=market.NEW_YORK):%H:%M:%S} {result} ({spent:.0f}s)", flush=True)
        if failures >= MOST_FAILURES:
            print("Stopping: too many failures in a row.")
            return False
        # After failures, leave Yahoo alone for longer: one minute more each time, up to ten.
        time.sleep(max(WATCH_EVERY - spent, 1) + 60 * min(failures, 10))


def has_last_day(prices, fund_prices):
    """Whether nearly all stocks have a price on the newest day. Late in the evening Yahoo can answer for every stock and still leave that day empty."""
    return bool(prices.iloc[-1].notna().sum() >= source.MIN_COVERAGE * prices.iloc[-2].notna().sum() and pd.notna(fund_prices["SPY"].iloc[-1]))


def refresh_closes():
    """The daily closes behind every other page. Each file is replaced only when nearly everything answered."""
    tickers = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    funds = pd.read_csv(source.DATA_DIR / "funds.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    prices, fund_prices = source.fetch_prices(tickers, "2y"), source.fetch_prices(funds)
    # Stocks and SPY are compared with each other, so they have to be replaced together.
    if not source.enough(prices.columns, tickers) or fund_prices.shape[1] < source.MIN_COVERAGE * len(funds) or "SPY" not in fund_prices:
        print(f"Closes NOT SAVED: got {prices.shape[1]} of {len(tickers)} stocks and {fund_prices.shape[1]} of {len(funds)} funds.")
        return False
    if not has_last_day(prices, fund_prices):
        print(f"Closes NOT SAVED: only {prices.iloc[-1].notna().sum()} of {len(tickers)} stocks have a price on {prices.index[-1]}.")
        return False
    source.save_daily_prices(prices)
    source.save_csv(fund_prices, source.DATA_DIR / "fund_prices.csv", index=True)
    source.save_price_returns(prices)
    source.save_commodities()
    print(f"Saved closes through {prices.index[-1]}")
    return True


def main():
    options = argparse.ArgumentParser(description="Take a snapshot of today's market.")
    options.add_argument("--closes", action="store_true", help="refresh the daily closes instead")
    options.add_argument("--watch", action="store_true", help="publish a snapshot every minute until the close")
    options.add_argument("--minutes", type=float, help="watch for this long whatever the market does, for a test")
    chosen = options.parse_args()
    if chosen.closes:
        return 0 if refresh_closes() else 1
    if chosen.watch:
        return 0 if watch(chosen.minutes) else 1
    snapshot = take_snapshot()
    if snapshot is None:
        return 1
    save_snapshot(snapshot)
    print(f"Saved {len(snapshot['stocks'])} quotes, market {snapshot['state']}, "
          f"{len(snapshot['events'])} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
