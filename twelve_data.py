"""Prices of US stocks and funds from Twelve Data, in the shape of Yahoo's quotes, for fetch_market.py --watch.

OFF until the repository variable PRICES_FROM is "twelve". It also needs, and says so when one is missing:
    TWELVE_DATA_KEY       the key, a secret
    PRIVATE_FILES         their terms don't allow whole files of prices where anybody can download them, see market_files.py
    TWELVE_CREDITS        prices a minute that the plan allows (610 for $149 a month), a variable
    TWELVE_STREAM         prices that the plan sends by itself (500 for $149 a month), a variable

A price asked for costs one credit. A price on the stream costs none and comes as soon as somebody trades, so the funds on the
Markets page and the largest companies are streamed. Everything else takes turns: the other core stocks about every three minutes,
and the smaller ones about every twelve on the $149 plan, as far as the credits reach.

Measured on 2026-12-30: they have no US index, no VIX and no US interest rates, and none of seven small funds and trusts that we list.
Whatever they don't have, or haven't sent for a while, stays with Yahoo. Their live prices come from about 5% of all trades, so
the volume of the day isn't known until it is over, and a small company's price can be older than elsewhere.
"""

import json
import math
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

import market_files

ADDRESS, STREAM = "https://api.twelvedata.com/quote", "wss://ws.twelvedata.com/v1/quotes/price"
SPARED = 0.95  # of the credits are used, as their minute and ours don't start together
BATCH = 50  # prices in a request
EVERY = {"stream": 30 * 60, "core": 3 * 60, "more": 11 * 60}  # seconds between two looks at a price. More credits make all of them shorter
NEW_YORK = ZoneInfo("America/New_York")
SOONEST = 60
OLD = {"stream": 40 * 60, "core": 10 * 60, "more": 40 * 60}  # seconds after which a price that wasn't renewed goes back to Yahoo
UNLIKELY = 0.2  # between their last close and ours. One of the two missed a split, so today's change would be wrong
HEARTBEAT = 10
LONGEST = 300  # seconds to wait after failures


def is_on():
    if os.environ.get("PRICES_FROM") != "twelve":
        return False
    if not os.environ.get("TWELVE_DATA_KEY"):
        raise RuntimeError("PRICES_FROM is twelve, but TWELVE_DATA_KEY is missing")
    if any(market_files.is_public(name) for name in market_files.LIVE_PRICES):
        raise RuntimeError("PRICES_FROM is twelve, which needs PRIVATE_FILES: their prices must not be in public files")
    return True


def their_name(ticker):
    return ticker.replace("-", ".")


def has(ticker):
    """Whether it can be a stock or an exchange-traded fund, and not an index, a currency, a future or a mutual fund."""
    plain = ticker.replace("-", "")
    return plain.isalpha() and plain.isupper() and not ticker.endswith("-USD") and not (len(ticker) == 5 and ticker.endswith("X"))


def number(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def as_quote(theirs, last_close=None):
    """One of their quotes with Yahoo's names, or None. last_close is ours, which tells when one side missed a split."""
    price, before = number(theirs.get("close")), number(theirs.get("previous_close"))
    when = number(theirs.get("last_quote_at")) or number(theirs.get("timestamp"))
    if not price or not when:
        return None
    if before and last_close and abs(before / last_close - 1) > UNLIKELY:
        before = None
    year = theirs.get("fifty_two_week") or {}
    return priced({
        "before": before, "regularMarketOpen": number(theirs.get("open")), "regularMarketDayHigh": number(theirs.get("high")),
        "regularMarketDayLow": number(theirs.get("low")), "fiftyTwoWeekHigh": number(year.get("high")), "fiftyTwoWeekLow": number(year.get("low")),
    }, price, when)


def day_of(when):
    return datetime.fromtimestamp(when, NEW_YORK).date()


def priced(quote, price, when):
    """The quote with a newer price. On a new day it is measured against the last price of the quote's own day, which was the close."""
    if "regularMarketTime" in quote and day_of(when) > day_of(quote["regularMarketTime"]):
        quote = quote | {"before": quote["regularMarketPrice"], "regularMarketOpen": price, "regularMarketDayHigh": price, "regularMarketDayLow": price}
    before, high, low = quote["before"], quote["regularMarketDayHigh"], quote["regularMarketDayLow"]
    change = price - before if before else None
    return quote | {
        "regularMarketPrice": price, "regularMarketTime": when, "regularMarketChange": change,
        "regularMarketChangePercent": None if change is None else change / before * 100,
        "regularMarketDayHigh": max(high or price, price), "regularMarketDayLow": min(low or price, price),
    }


class Prices:
    """The newest prices, renewed by two threads of its own from start() to stop()."""

    def __init__(self, stream, core, more, closes, credits=None, room=None, clock=time.time):
        credits, room = credits or int(os.environ.get("TWELVE_CREDITS") or 610), room or int(os.environ.get("TWELVE_STREAM") or 500)
        stream = [ticker for ticker in dict.fromkeys(stream) if has(ticker)]
        self.streamed = stream[:room]
        self.group = {ticker: "more" for ticker in more if has(ticker)} | {ticker: "core" for ticker in (*stream[room:], *core) if has(ticker)}
        self.group |= {ticker: "stream" for ticker in self.streamed}
        self.closes, self.clock, self.key = closes, clock, os.environ.get("TWELVE_DATA_KEY", "")
        self.batch = min(BATCH, max(int(credits * SPARED), 1))
        self.pause = 60 / (credits * SPARED / self.batch)
        self.lock, self.stopped = threading.Lock(), threading.Event()
        self.flowing = frozenset()  # those that the stream really sends. The others of its group are asked for like the core
        self.known, self.asked = {}, {}  # {ticker: (quote, when it came)} and {ticker: when it was asked for}

    def turn(self, ticker):
        group = self.group[ticker]
        return "core" if group == "stream" and ticker not in self.flowing else group

    # ------------------------------------------------------------ what the snapshots take

    def quotes(self):
        """{ticker: quote} of the prices that were renewed lately. For the others, ask Yahoo."""
        now = self.clock()
        with self.lock:
            return {ticker: quote for ticker, (quote, came) in self.known.items() if now - came < OLD[self.turn(ticker)]}

    # ------------------------------------------------------------ prices that we ask for

    def due(self):
        """The next batch: those that waited longest, measured by how often each should come."""
        now = self.clock()
        waited = {ticker: (now - self.asked[ticker]) / EVERY[self.turn(ticker)] if ticker in self.asked else math.inf for ticker in self.group}
        order = {"stream": 0, "core": 1, "more": 2}
        return sorted((ticker for ticker in waited if now - self.asked.get(ticker, -math.inf) >= SOONEST), key=lambda ticker: (-waited[ticker], order[self.group[ticker]]))[:self.batch]

    def ask(self, tickers):
        names = {their_name(ticker): ticker for ticker in tickers}
        request = urllib.request.Request(f"{ADDRESS}?{urllib.parse.urlencode({'symbol': ','.join(names)})}", headers={"Authorization": f"apikey {self.key}", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=20) as answer:
            found = json.load(answer)
        if found.get("status") == "error" and "code" in found:
            raise RuntimeError(f"HTTP {found['code']}")
        return {names[name]: quote for name, quote in ({found.get("symbol"): found} if len(names) == 1 else found).items() if name in names and isinstance(quote, dict)}

    def renew(self):
        """One batch. Gives how many prices came."""
        tickers = self.due()
        if not tickers:
            return 0
        found, now, came = self.ask(tickers), self.clock(), 0
        for ticker in tickers:
            self.asked[ticker] = now
            quote = as_quote(found.get(ticker, {}), self.closes.get(ticker))
            if quote:
                came += 1
                with self.lock:
                    old = self.known.get(ticker, ({},))[0]
                    if old.get("regularMarketTime", 0) > quote["regularMarketTime"]:  # the stream was faster
                        quote = priced(quote, old["regularMarketPrice"], old["regularMarketTime"])
                    self.known[ticker] = quote, now
        return came

    def keep_asking(self):
        failures = 0
        while not self.stopped.wait(self.pause if not failures else min(60 * failures, LONGEST)):
            try:
                self.renew()
                failures = 0
            except Exception as exc:  # an address can hold the key, so only the kind of error is written down
                failures += 1
                print(f"    Twelve Data failed: {type(exc).__name__} {getattr(exc, 'code', '')}", flush=True)

    # ------------------------------------------------------------ prices that come by themselves

    def take(self, message):
        """A trade from the stream."""
        price, when = number(message.get("price")), number(message.get("timestamp"))
        ticker = self.names.get(message.get("symbol")) if message.get("event") == "price" else None
        if not ticker or not price or not when:
            return
        with self.lock:
            quote, _ = self.known.get(ticker, (None, 0))
            if quote and when >= quote["regularMarketTime"]:  # without a quote there is nothing to measure the day's change against
                self.known[ticker] = priced(quote, price, when), self.clock()

    @property
    def names(self):
        return {their_name(ticker): ticker for ticker in self.streamed}

    def listen(self):
        from websockets.sync.client import connect

        with connect(f"{STREAM}?apikey={self.key}", open_timeout=20) as line:
            line.send(json.dumps({"action": "subscribe", "params": {"symbols": ",".join(self.names)}}))
            beat = time.monotonic()
            while not self.stopped.is_set():
                if time.monotonic() - beat >= HEARTBEAT:
                    line.send(json.dumps({"action": "heartbeat"}))
                    beat = time.monotonic()
                try:
                    message = json.loads(line.recv(timeout=HEARTBEAT))
                except TimeoutError:
                    continue
                if message.get("event") == "subscribe-status":
                    self.flowing |= {self.names[one["symbol"]] for one in message.get("success") or [] if one.get("symbol") in self.names}
                    print(f"    Twelve Data streams {len(self.flowing)} of {len(self.streamed)} prices", flush=True)
                self.take(message)

    def keep_listening(self):
        failures = 0
        while not self.stopped.wait(min(5 * 2 ** failures, LONGEST) if failures else 0):
            started = time.monotonic()
            try:
                self.listen()
            except Exception as exc:
                failures = 1 if time.monotonic() - started > LONGEST else failures + 1
                print(f"    Twelve Data's stream ended: {type(exc).__name__}", flush=True)
            self.flowing = frozenset()

    # ------------------------------------------------------------

    def start(self):
        for work in (self.keep_asking, *([self.keep_listening] if self.streamed else [])):
            threading.Thread(target=work, daemon=True).start()
        return self

    def stop(self):
        self.stopped.set()
