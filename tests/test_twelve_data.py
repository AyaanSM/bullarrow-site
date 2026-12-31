"""Checks the prices of Twelve Data without asking them for anything."""

import json
import sys
import urllib.parse
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fetch_market
import market_today as market
import twelve_data

MONDAY = pd.Timestamp("2026-12-28 15:00", tz="America/New_York").timestamp()
TUESDAY = pd.Timestamp("2026-12-29 09:31", tz="America/New_York").timestamp()


def theirs(price=110.0, before=100.0, when=MONDAY, **more):
    return {"close": str(price), "previous_close": str(before), "open": "101", "high": "111", "low": "99", "last_quote_at": when, "volume": "5", "fifty_two_week": {"low": "50", "high": "120"}} | more


@pytest.fixture
def prices(monkeypatch):
    clock = type("Clock", (), {"now": MONDAY, "__call__": lambda self: self.now})()
    made = twelve_data.Prices(["AAA", "BRK-B", "^GSPC", "CCC"], ["DDD"], ["EEE", "FUNDX", "BTC-USD"], {"AAA": 100.0, "EEE": 100.0}, credits=8, room=2, clock=clock)
    made.asks, made.flowing = [], frozenset({"AAA", "BRK-B"})
    monkeypatch.setattr(made, "ask", lambda tickers: made.asks.append(tickers) or {ticker: theirs() for ticker in tickers})
    return made


def test_a_quote_reads_like_one_of_yahoo():
    quote = twelve_data.as_quote(theirs(), 100.0)
    assert fetch_market.usable(quote) and fetch_market.change_of(quote) == 0.1 and "regularMarketVolume" not in quote  # theirs is a part of all trades
    assert fetch_market.board_row(quote) == {"price": 110.0, "change": 0.1, "points": 10.0, "time": MONDAY, "open": 101.0, "dayHigh": 111.0, "dayLow": 99.0, "volume": 0}
    assert twelve_data.as_quote({"code": 404, "message": "no"}) is None


def test_a_split_that_one_side_missed_shows_no_change():
    quote = twelve_data.as_quote(theirs(before=10.0), 100.0)
    assert quote["regularMarketPrice"] == 110.0 and fetch_market.change_of(quote) is None and not fetch_market.usable(quote)


def test_only_stocks_and_funds_are_asked_for(prices):
    assert prices.streamed == ["AAA", "BRK-B"]
    assert prices.group == {"AAA": "stream", "BRK-B": "stream", "CCC": "core", "DDD": "core", "EEE": "more"}


def test_core_stocks_come_more_often(prices):
    asked = {}
    for _ in range(60 * 12):
        prices.renew()
        prices.clock.now += 5
    for tickers in prices.asks:
        for ticker in tickers:
            asked[ticker] = asked.get(ticker, 0) + 1
    assert asked["CCC"] == asked["DDD"] == 60  # once a minute, as there are credits left
    prices.clock.now += 100
    prices.batch = 1
    assert prices.due() == ["CCC"]  # waited the largest part of its usual time


def test_without_the_stream_its_prices_are_asked_for(prices):
    prices.renew()
    prices.clock.now += 4 * 60
    prices.batch = 1
    assert "AAA" not in prices.due()
    prices.flowing = frozenset({"BRK-B"})  # as when they refuse one, or the line breaks
    assert prices.due() == ["AAA"]
    prices.clock.now += 7 * 60
    assert "AAA" not in prices.quotes() and "BRK-B" in prices.quotes()


def test_what_the_stream_accepts_is_remembered(prices, monkeypatch):
    import websockets.sync.client as client

    class Line:
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        send = lambda self, text: None

        def recv(self, timeout):
            prices.stopped.set()
            return json.dumps({"event": "subscribe-status", "success": [{"symbol": "BRK.B"}], "fails": [{"symbol": "AAA"}]})
    monkeypatch.setattr(client, "connect", lambda *_, **__: Line())
    prices.flowing = frozenset()
    prices.listen()
    assert prices.flowing == {"BRK-B"}


def test_the_credits_of_a_minute_are_never_passed():
    for credits in (8, 610, 1597):
        made = twelve_data.Prices([], [], [], {}, credits=credits)
        assert 60 / made.pause * made.batch <= credits


def test_the_stream_moves_a_price_and_starts_a_new_day(prices):
    prices.take({"event": "price", "symbol": "AAA", "price": 90, "timestamp": MONDAY})
    assert prices.quotes() == {}  # nothing yet to measure it against
    prices.renew()
    prices.take({"event": "price", "symbol": "AAA", "price": 90, "timestamp": MONDAY + 5})
    assert fetch_market.change_of(prices.quotes()["AAA"]) == -0.1 and prices.quotes()["AAA"]["regularMarketDayLow"] == 90
    prices.take({"event": "price", "symbol": "AAA", "price": 200, "timestamp": MONDAY - 5})  # late, so left out
    prices.take({"event": "price", "symbol": "BRK.B", "price": 121, "timestamp": TUESDAY})
    found = prices.quotes()
    assert found["AAA"]["regularMarketPrice"] == 90
    assert fetch_market.change_of(found["BRK-B"]) == 0.1 and found["BRK-B"]["regularMarketDayLow"] == 121  # against Monday's 110


def test_an_older_answer_does_not_undo_the_stream(prices):
    prices.renew()
    prices.take({"event": "price", "symbol": "AAA", "price": 121, "timestamp": TUESDAY})
    prices.clock.now = TUESDAY
    prices.renew()  # still answers with Monday's price
    assert fetch_market.change_of(prices.quotes()["AAA"]) == 0.1 and prices.quotes()["AAA"]["regularMarketPrice"] == 121


def test_a_price_that_stopped_coming_goes_back_to_yahoo(prices, monkeypatch):
    prices.renew()
    asked = []
    monkeypatch.setattr(fetch_market, "fetch_quotes", lambda symbols, *_: asked.append(symbols) or {symbol: {"symbol": symbol} for symbol in symbols})
    found = fetch_market.fetch_prices(["^GSPC", "AAA", "ZZZ"], prices)
    assert asked == [["^GSPC", "ZZZ"]] and found["AAA"]["regularMarketPrice"] == 110.0
    prices.clock.now += twelve_data.OLD["stream"]
    fetch_market.fetch_prices(["AAA"], prices)
    assert asked[-1] == ["AAA"]


def test_the_key_stays_out_of_the_address_and_errors_are_noticed(monkeypatch):
    monkeypatch.setenv("TWELVE_DATA_KEY", "secret")
    made, sent, body = twelve_data.Prices(["AAA", "BRK-B"], [], [], {}), [], {}

    class Answer:
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        read = lambda self: json.dumps(body).encode()
    monkeypatch.setattr(twelve_data.urllib.request, "urlopen", lambda request, timeout: sent.append(request) or Answer())
    body.update({"AAA": theirs(), "BRK.B": theirs()})
    assert set(made.ask(["AAA", "BRK-B"])) == {"AAA", "BRK-B"}
    assert "secret" not in sent[0].full_url and urllib.parse.unquote(sent[0].full_url).endswith("symbol=AAA,BRK.B")
    body.clear(), body.update(theirs(symbol="BRK.B"))
    assert set(made.ask(["BRK-B"])) == {"BRK-B"}
    body.clear(), body.update({"code": 429, "status": "error", "message": "no"})
    with pytest.raises(RuntimeError, match="429"):
        made.ask(["AAA"])


@pytest.mark.parametrize("bucket, on", [("", False), ("bucket", True)])
def test_it_never_starts_while_the_files_are_public(monkeypatch, bucket, on):
    monkeypatch.delenv("PRICES_FROM", raising=False)
    assert not twelve_data.is_on() and fetch_market.follow_twelve() is None
    for name, value in {"PRICES_FROM": "twelve", "TWELVE_DATA_KEY": "k", "PRIVATE_FILES": bucket}.items():
        monkeypatch.setenv(name, value)
    if on:
        assert twelve_data.is_on()
    else:
        with pytest.raises(RuntimeError, match="PRIVATE_FILES"):
            twelve_data.is_on()


def test_a_whole_snapshot_with_both_sources(monkeypatch):
    """Real companies with made-up prices: the lists work, the size moves with the price, and volume is blank instead of wrong."""
    known = pd.read_csv(fetch_market.source.DATA_DIR / "stock_data.csv", keep_default_na=False)["ticker"].tolist()
    core = fetch_market.source.core_of(known)
    now, closes = pd.Timestamp.now(tz="UTC").timestamp(), fetch_market.last_closes()
    made = twelve_data.Prices(core, [], [], closes, room=len(core))
    made.known = {ticker: (twelve_data.as_quote(theirs(closes[ticker] * 1.01, closes[ticker], now), closes[ticker]), now) for ticker in core if ticker in closes and twelve_data.has(ticker)}
    yahoo = lambda symbol: {"symbol": symbol, "regularMarketPrice": 100.0, "regularMarketChangePercent": 1.0, "regularMarketTime": now, "marketState": "REGULAR"}
    monkeypatch.setattr(fetch_market, "fetch_quotes", lambda symbols, *_: {symbol: yahoo(symbol) for symbol in symbols})
    snapshot = fetch_market.read_market(own=made)
    assert snapshot["state"] == "REGULAR" and len(snapshot["stocks"]) == len(core)
    table = market.stock_table(snapshot)
    apple = table.loc["AAPL"]
    assert apple["change"] == pytest.approx(0.01, abs=1e-5) and 1e12 < apple["marketCap"] < 2e13 and pd.isna(apple["volume"]) and apple["daysListed"] > 9000
    assert len(market.movers(table, "Gainers")) > 1000


def test_the_files_with_its_prices_stay_private(monkeypatch, tmp_path):
    import market_files

    sent, released = [], []
    monkeypatch.setenv("PRIVATE_FILES", "bucket")
    monkeypatch.setattr(market_files, "_send", lambda path, name: sent.append(name))
    monkeypatch.setattr(market_files.subprocess, "run", lambda command, **_: released.append(command) or type("Done", (), {"returncode": 0}))
    paths = [tmp_path / name for name in ("market_today.json.gz", "live_us.bin", "live_in.bin")]
    market_files.put(*paths)
    assert len(sent) == 3 and all(str(path) in released[-1] for path in paths)
    monkeypatch.setenv("PRICES_FROM", "twelve")
    market_files.put(*paths)
    market_files.put(paths[0])
    assert len(released) == 2 and str(paths[2]) in released[1] and str(paths[0]) not in released[1] and str(paths[1]) not in released[1]


def test_the_fast_file_has_every_company_on_the_stream(monkeypatch):
    now = pd.Timestamp.now(tz="UTC").timestamp()
    made = twelve_data.Prices(["XLK", "AAPL", "TINY"], [], [], {})
    made.known = {ticker: (twelve_data.as_quote(theirs(when=now)), now) for ticker in ("XLK", "AAPL", "TINY")}
    made.flowing = frozenset(made.known)
    yahoo = lambda symbol: {"symbol": symbol, "regularMarketPrice": 100.0, "regularMarketChangePercent": 1.0, "regularMarketChange": 1.0, "regularMarketTime": now, "marketState": "REGULAR"}
    answer = lambda *_, params, **__: type("Answer", (), {"status_code": 200, "json": lambda self: {"quoteResponse": {"result": [yahoo(symbol) for symbol in params["symbols"].split(",")]}}})()
    monkeypatch.setattr(fetch_market, "YfData", lambda: type("Yahoo", (), {"get": staticmethod(answer)}))
    monkeypatch.setattr(fetch_market, "largest", lambda most: ["AAPL", "MSFT"])
    markets, companies = fetch_market.read_quick(made)
    prices = json.loads(companies)["prices"]
    assert markets["state"] == "REGULAR" and markets["quotes"]["XLK"][0] == 110.0 and markets["quotes"]["^GSPC"][0] == 100.0
    assert (prices["AAPL"][0], prices["TINY"][0], prices["MSFT"][0]) == (110.0, 110.0, 100.0)
