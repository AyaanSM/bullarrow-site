"""Prices that light up: the Overview, the marks on every page, the quick feed of the main markets and the browser's part."""

import html
import json
import re
import shutil
import subprocess
import time
import threading
from pathlib import Path

import pandas as pd
import pytest

import countries
import fetch_market
import live_marks
import market_board
import market_files
import market_groups
import market_screen
import research_view

ROOT = Path(__file__).resolve().parents[1]
OPENED = int(pd.Timestamp("2026-12-28 09:30-05:00").timestamp())
NOON = pd.Timestamp("2026-12-28 12:00-05:00")
NOW = int(pd.Timestamp.now().timestamp())


def _snapshot(**changes):
    board = {one.symbol: {"price": 100.0, "change": .01, "points": 1.0, "time": NOON.timestamp()} for group in market_groups.GROUPS.values() for one in group.markets}
    board["^TNX"] = {"price": 4.12, "change": -.005, "points": -.02, "time": NOON.timestamp()}
    stocks = [{"ticker": name, "company": f"{name} Inc.", "sector": "Energy", "price": 20.0, "change": change, "volume": 1e6, "averageVolume": 1e6, "marketCap": 1e9, "open": 20, "dayHigh": 21, "dayLow": 19, "yearHigh": 30, "yearLow": 10, "daysListed": 900, "time": NOON.timestamp()}
              for name, change in (("AAA", .2), ("BBB", .1), ("CCC", -.1), ("D&D", -.3))]
    return {"taken": NOON.isoformat(), "marketTime": NOON.isoformat(), "state": "REGULAR", "indexes": [{"symbol": "^GSPC", "name": "S&P 500", "price": 100.0, "change": .01, "line": [99.0, 99.5, 100.2]}],
            "others": [], "sectors": [], "board": board, "stocks": stocks, "events": [], **changes}


TABLE = pd.DataFrame({"change": [.02, .01, -.01, -.03], "company": ["A", "B", "C", "D"]}, index=["AAA", "BBB", "CCC", "D&D"])
COUNTS = lambda up, down: {"up": up, "down": down, "flat": 0, "total": up + down}


# ---------------------------------------------------------------- the Overview

@pytest.mark.parametrize("change, up, is_open, words", [
    (-.0016, 50, False, "The Market Fell a Little"), (.012, 70, False, "The Market Rose"), (.012, 40, False, "The Market Rose, Most Stocks Fell"), (-.012, 60, True, "The Market Is Down, Most Stocks Are Up"),
    (.002, 60, True, "The Market Is Up a Little"), (.0001, 50, False, "The Market Barely Moved"), (0, 50, True, "The Market Is Almost Flat"),
])
def test_the_headline_says_when_most_stocks_went_the_other_way(change, up, is_open, words):
    assert market_screen.headline(change, COUNTS(up, 100 - up), is_open) == words


def test_each_main_market_stands_in_the_row_once_with_its_mark():
    page = market_screen.row_html(_snapshot()["board"], countries.US)
    for symbol, _ in market_screen.ROW["us"]:
        assert page.count(f'data-move="{symbol}"') == page.count(f'data-tick="{symbol}"') == 1, symbol
    assert '<i class="ov-down ov-calm" data-move="^TNX">−0.02 points</i>' in page and "4.12%" in page  # a rate moves in points, and its rise is neither good nor bad
    assert '<i class="ov-up ov-calm" data-move="^VIX">' in page and '<i class="ov-up" data-move="^GSPC">+1.00%</i>' in page
    assert 'href="markets?part=US+Stocks#index=IXIC"' in page and "S&amp;P 500" in page
    assert market_screen.row_html({}, countries.US) == ""


def test_market_health_has_every_sector_as_a_bar_best_first():
    sectors = market_groups.markets("sectors")
    board = lambda *changes: {one.symbol: {"price": 1.0, "change": change, "points": 0} for one, change in zip(sectors, changes)}
    page = market_screen.health_html(TABLE, board(*(number / 1000 for number in range(len(sectors)))), countries.US, None)
    assert '<b class="ov-up">2</b> Rose' in page and f"{len(sectors) - 1} of {len(sectors)} Sectors Rose" in page
    places = [page.index(f"<li>{html.escape(one.name)}<u") for one in sectors]
    assert places == sorted(places, reverse=True) and page.count("--w: 100%") == 1
    assert "Sectors Fell" in market_screen.health_html(TABLE, board(*[-.01] * len(sectors)), countries.US, None)
    assert "Sectors" not in market_screen.health_html(TABLE, {}, countries.US, None)


def test_every_count_of_stocks_that_rose_says_which_stocks_and_which_day():
    """Markets counts about 1,200 large stocks and Research the S&P 500's, which looked like a mistake without their names."""
    page = market_screen.health_html(TABLE, {}, countries.US, pd.Timestamp("2026-12-29").date())
    assert f"Of {len(TABLE):,} large US stocks, December 29</p>" in page
    assert f"Of {len(TABLE):,} Indian stocks, December 30</p>" in market_screen.health_html(TABLE, {}, countries.INDIA, pd.Timestamp("2026-12-30").date())
    day = {"up": 206, "total": 500, "points": None, "days": 1, "since": pd.Timestamp("2026-12-28"), "until": pd.Timestamp("2026-12-29")}
    count = lambda found: research_view.beside_html(found, TABLE, countries.US, {})
    assert "206 of 500 Stocks Rose" in count(day) and "<p>The stocks of the S&amp;P 500, on December 29.</p>" in count(day)
    assert "from December 21 to December 29." in count(day | {"days": 5, "since": pd.Timestamp("2026-12-21")})


def test_returns_go_up_to_the_newest_price_and_miss_what_an_index_is_too_young_for(monkeypatch):
    days = pd.bdate_range("2020-12-28", "2026-12-24")
    closes = pd.Series(100.0, index=days)
    closes[days > "2023-12-28"] = 200.0
    monkeypatch.setattr(market_screen.data, "load_bars", lambda _: pd.DataFrame({"close": closes, "high": closes, "low": closes}))
    now = {"price": 220.0, "change": .1, "points": 20, "time": NOON.timestamp()}
    table, until = market_screen.returns_table([("^GSPC", "S&P 500")], {"^GSPC": now}, countries.US.zone)
    cells = re.findall(r">([^<>]+)</(?:td|span)>", table)
    assert cells == ["+10.0%", "+10.0%", "+10.0%", "+10.0%", "+10.0%", "+30.1%", "+17.1%", "n/a"] and until == pd.Timestamp("2026-12-28")  # 2.2 to the power of a third and of a fifth
    assert market_screen.returns_table([], {}, countries.US.zone)[0] == ""


def test_the_findings_lead_to_research(monkeypatch):
    part = {"days": 63, "since": pd.Timestamp("2026-09-28"), "until": pd.Timestamp("2026-12-28"), "index": -.034, "other": .04, "up": 324, "total": 499, "sizes": [], "points": pd.Series({"NVDA": -3.0, "GOOG": -.9})}
    table = pd.DataFrame({"company": ["NVIDIA Corporation", "Alphabet Inc."]}, index=["NVDA", "GOOG"])
    found = {"surfaces": {"3 Months": part}, "rows": pd.DataFrame()}
    (first, text, _, anchor), (second, more, *_) = market_screen.findings(found, table, countries.US)
    assert first == "Most Stocks Rose While the Index Fell" and text == "In the three months to December 28, 324 of the S&P 500's 499 stocks went up." and anchor == "surface"
    assert second.endswith("Alone Took Off 3.0 Points") and "The index fell 3.4%" in more and "0.9 points, by our estimate" in more
    page = market_screen.findings_html(found, table, countries.US)
    assert page.count('href="markets?view=Research#surface"') == 2
    calm = {"surfaces": {"Day": part | {"index": .01, "points": None, "up": 400, "sizes": [("50 Largest", 50, .74, .1), ("All Others", 900, .23, -.1)]}}, "rows": pd.DataFrame()}
    assert [title for title, *_ in market_screen.findings(calm, table, countries.US)] == ["Most Stocks Rose, Like the Index", "Large Companies Did Better"]
    assert market_screen.findings_html({"surfaces": {}, "rows": pd.DataFrame()}, table, countries.US) == ""


def test_the_place_in_a_small_drawing():
    assert market_screen.place(5, 5, 5) == 50 and market_screen.place(10, 0, 10) == 5 and market_screen.place(0, 0, 10) == 95


def test_marks_hold_any_symbol():
    assert live_marks.price('A"B') == ' data-tick="A&quot;B"'
    assert live_marks.move("X") == ' data-move="X"' and live_marks.move("X", True) == ' data-move="X" data-alone'
    assert 'data-move="XLK"' in market_board.move_html("dollars", {"price": 1, "change": .01, "points": 0}, "XLK")


# ---------------------------------------------------------------- the quick feed

class Answer:
    status_code = 200

    def __init__(self, symbols):
        self.symbols = symbols

    def json(self):
        return {"quoteResponse": {"result": [{"symbol": symbol, "regularMarketPrice": 10.0, "regularMarketChangePercent": 1.0, "regularMarketChange": .1, "regularMarketTime": NOW, "marketState": "REGULAR"} for symbol in self.symbols]}}


def _yahoo(monkeypatch, give):
    asked = []
    monkeypatch.setattr(fetch_market, "YfData", lambda: type("Yahoo", (), {"get": staticmethod(lambda *_, params, **__: asked.append(params["symbols"].split(",")) or give(asked[-1]))}))
    return asked


def test_one_request_brings_all_main_markets(monkeypatch):
    asked = _yahoo(monkeypatch, Answer)
    found, companies = fetch_market.read_quick()
    companies = json.loads(companies)
    assert len(asked) == 1 and len(asked[0]) == fetch_market.QUOTES_PER_REQUEST and {"AAPL", "MSFT", "NVDA"} < companies["prices"].keys()
    assert companies["taken"] == found["taken"] and companies["prices"]["AAPL"] == [10.0, .01, NOW]
    assert set(found["quotes"]) == set(asked[0]) - companies["prices"].keys() == {one.symbol for group in market_groups.GROUPS.values() for one in group.markets} | {"^GSPC", "^IXIC", "^DJI"}
    assert len(asked[0]) == len(set(asked[0]))
    assert found["quotes"]["XLK"] == [10.0, .01, .1, NOW] and found["state"] == "REGULAR"
    _yahoo(monkeypatch, lambda symbols: Answer(symbols[:5]))
    with pytest.raises(RuntimeError, match="only 5"):
        fetch_market.read_quick()


def test_the_quick_feed_goes_on_after_a_failure_and_leaves_yahoo_alone_for_longer(monkeypatch):
    results, sent, waits = iter([RuntimeError("HTTP 429"), RuntimeError("HTTP 429"), ({"quotes": {}}, b"{}")]), [], []

    def read(own=None):
        found = next(results)
        if isinstance(found, Exception):
            raise found
        return found

    class Stop:
        def wait(self, seconds):
            waits.append(round(seconds))
            return len(waits) == 3

    monkeypatch.setattr(fetch_market, "read_quick", read)
    monkeypatch.setattr(market_files, "put_quick", lambda name, content: sent.append((name, content)))
    fetch_market.follow_quickly(Stop())
    assert waits == [30, 60, 15] and sent == [("now_us.json", b'{"quotes":{}}'), ("largest_us.json", b"{}")]


def test_what_trades_at_night_goes_to_the_site_and_nothing_that_is_closed(monkeypatch):
    sent, now = [], time.time()
    row = lambda symbol, price, change, ago: {"symbol": symbol, "regularMarketPrice": price, "regularMarketChangePercent": change, "regularMarketChange": change, "regularMarketTime": now - ago}
    quotes = [row("BTC-USD", 50_000, 4.0, 5), {**row("GC=F", 3575, None, 900), "regularMarketPreviousClose": 3533.6}, row("^GSPC", 7000, 1.0, 9 * 3600), {"symbol": "ETH-USD"}]
    asked = _yahoo(monkeypatch, lambda symbols: type("All", (Answer,), {"json": lambda self: {"quoteResponse": {"result": quotes}}})(symbols))
    monkeypatch.setattr(fetch_market.source, "REQUEST_DELAY", 0)
    monkeypatch.setattr(market_files, "put_quick", lambda name, content: sent.append((name, json.loads(content))))
    assert fetch_market.send_night() == 2 and set(asked[0]) == set(market_groups.MARKETS)
    (name, found), = sent
    assert name == "night_us.json" and found["quotes"] == {"BTC-USD": [50_000, .04, 4.0, now - 5, None], "GC=F": [3575, None, None, now - 900, 3533.6]}
    quotes.clear()
    assert fetch_market.send_night() == 0 and len(sent) == 1  # Yahoo gave nothing, and the last ones stay


def test_every_price_goes_to_the_site_without_waiting_for_its_pages(monkeypatch):
    sent, row = [], {"price": 5.0, "change": .1, "time": NOW}
    snapshot = {"taken": pd.Timestamp(NOW, unit="s", tz="UTC").isoformat(), "stocks": [{"ticker": "NKE", **row}], "more": [{"ticker": "TINY", **row, "time": NOW - 4 * 86400}, {"ticker": "ODD", **row, "change": None}], "funds": [{"ticker": "SPY", **row}], "board": {"GC=F": row}}
    monkeypatch.setattr(market_files, "put_quick", lambda name, content: sent.append((name, json.loads(content))))
    monkeypatch.delenv("PRIVATE_FILES", raising=False)
    fetch_market.send_prices(snapshot)
    assert not sent
    monkeypatch.setenv("PRIVATE_FILES", "files")
    fetch_market.send_prices(snapshot)
    fresh = [5.0, .1, NOW]
    assert sent == [("prices_us.json", {"taken": snapshot["taken"], "prices": {"SPY": fresh, "NKE": fresh, "GC=F": fresh}})]
    monkeypatch.setattr(market_files, "put_quick", lambda *_: 1 / 0)
    fetch_market.send_prices(snapshot)  # the snapshot goes out all the same


@pytest.mark.parametrize("bucket", ["", "files"])
def test_the_watch_starts_the_quick_feed_only_with_private_storage(monkeypatch, bucket):
    started, clock = threading.Event(), iter(range(0, 10_000, 20))
    monkeypatch.setattr(market_files, "bucket", lambda: bucket)
    monkeypatch.setattr(fetch_market, "follow_quickly", lambda stop, own=None: started.set() or stop.wait(5))
    monkeypatch.setattr(fetch_market.Watch, "round", lambda self: {"state": "REGULAR"})
    monkeypatch.setattr(fetch_market, "next_step", lambda *_: "go")
    monkeypatch.setattr(fetch_market.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(fetch_market.time, "sleep", lambda _: None)
    assert fetch_market.watch(minutes=4)
    assert started.wait(1) == bool(bucket)


# ---------------------------------------------------------------- the browser and the Worker

def _node(code):
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_browser_writes_prices_as_python_does():
    board = market_board
    prices = [(kind, old, new) for kind in ("dollars", "number", "rate", "yield", "cents") for old, new in ((1234.5, 1300.25), (12.3456, 13.4567), (45678.9, 45680.2)) if kind != "yield" or old < 1000]
    moves = [(kind, {"price": 5, "change": change, "points": change * 5}) for kind in ("dollars", "yield") for change in (.0123, -.0201, .00001)]
    start = {kind: board.change_text(kind, {"price": 5, "change": .05, "points": .3}) for kind in ("dollars", "yield")}
    found = _node(f"""
const {{ priceText, moveText, numberIn, longer }} = await import("{(ROOT / 'fast_site/prices.js').as_uri()}");
console.log(JSON.stringify([{json.dumps([[board.price_text(kind, old), new] for kind, old, new in prices])}.map(([text, price]) => priceText(text, price)),
  {json.dumps([[start[kind], row["change"], row["points"]] for kind, row in moves])}.map((one) => moveText(...one)),
  ["▼−1.20%", "₹1,23,456.70", "n/a", "$1.2T", "+0.02 points"].map((text) => numberIn(text)?.value ?? null),
  [priceText("₹1,23,456.70", 1234567.891, "en-IN"), moveText("0.00%", -.01, null, "−"), moveText("0.02", null, null)],
  longer([[0, 1], [5, 2]], [[4, 9], [6, 3]])]));
""")
    assert found[0] == [board.price_text(kind, new) for kind, _, new in prices]
    assert found[1] == [[board.change_text(kind, row), board.direction_of(kind, row)] for kind, row in moves]
    assert found[2] == [-1.2, 123456.7, None, 1.2, .02]
    assert found[3] == ["₹12,34,567.89", ["−1.00%", "down"], None] and found[4] == [[0, 1], [5, 2], [6, 3]]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_worker_gives_the_newest_prices(tmp_path):
    import sys
    # In a process of its own, as writing.py puts the page builder in Streamlit's place, for every test after this one too
    shards = subprocess.run([sys.executable, "-c", 'import sys; sys.path[:0] = ["fast_site", "."]; import writing; print(writing.shard("NKE"), writing.shard("BRK-B"))'],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    files = {f"live/prices-{shard}.json": {ticker: [price, .01, ticker]} for shard, ticker, price in zip(shards, ("NKE", "BRK-B"), (70, 480))}
    found = _node(f"""
import {{ registerHooks }} from "node:module"; // only Cloudflare has the module that lists_store.js starts from
import {{ gzipSync }} from "node:zlib";
registerHooks({{ resolve: (name, about, next) => (name === "cloudflare:workers" ? {{ url: "data:text/javascript,export class DurableObject {{}}", shortCircuit: true }} : next(name, about)) }});
const {{ default: site }} = await import("{(ROOT / 'fast_site/worker.js').as_uri()}");
const places = {{}}, parts = []; let at = 0;
for (const [name, content] of Object.entries({json.dumps(files)})) {{ const data = gzipSync(JSON.stringify(content)); places[name] = [at, data.length, "x"]; parts.push(data); at += data.length; }}
const head = Buffer.from(JSON.stringify({{ built: 5, taken: "18:00", files: places }})), size = Buffer.alloc(4); size.writeUInt32LE(head.length);
const bundle = Buffer.concat([size, head, ...parts]);
let now = Date.parse("2026-12-28T18:00:00Z"), quick = null, reads = 0; Date.now = () => now;
const file = (data) => ({{ arrayBuffer: async () => new Uint8Array(data).buffer, text: async () => String(data) }});
const env = {{ ASSETS: {{ fetch: async (asked) => (String(asked.url ?? asked).endsWith("live.json") ? Response.json({{ built: 5 }}) : new Response(null, {{ status: 404 }})) }}, FILES: {{ get: async (name) => {{ if (name === "live_us.bin") return file(bundle); reads++; if (name === "night_us.json") return file('{{"taken":"2026-12-28T17:59:30Z","quotes":{{}}}}'); return name === "now_us.json" && quick ? file(quick) : null; }} }} }};
const ask = async (path, use = env) => {{ const answer = await site.fetch(new Request(`https://bullarrow.com${{path}}`), use, {{ waitUntil() {{}} }}); return [answer.status, answer.status === 200 ? await answer.json() : null]; }};
const out = [await ask("/live/prices-of?names=NKE,BRK-B,GONE"), await ask("/live/prices-of?names="), await ask("/live/prices-of?names=" + "A,".repeat(61)), await ask("/live/now.json"), await ask("/in/live/now.json")];
const made = (seconds) => JSON.stringify({{ taken: new Date(Date.parse("2026-12-28T18:00:00Z") + seconds * 1000).toISOString() }});
now += 3000; quick = made(2); out.push(await ask("/live/now.json"));
const before = reads; now += 5000; quick = made(8); await ask("/live/now.json"); out.push(reads - before); // the next one isn't due yet
now += 10000; quick = made(17); out.push((await ask("/live/now.json"))[1].taken); now += 20000; quick = made(3); out.push((await ask("/live/now.json"))[1].taken);
out.push(await ask("/live/now.json", {{ ...env, FILES: undefined }}));
out.push(await ask("/live/night.json"), await ask("/in/live/night.json"));
console.log(JSON.stringify(out));
""")
    assert found[0] == [200, {"NKE": [70, .01, "NKE"], "BRK-B": [480, .01, "BRK-B"]}]
    assert found[1] == [400, None] and found[2] == [400, None] and found[3] == [200, {}] and found[4] == [200, {}]
    assert found[5][1]["taken"].startswith("2026-12-28T18:00:02") and found[6] == 0
    assert found[7].startswith("2026-12-28T18:00:17") and found[8] == found[7]  # never back
    assert found[9] == [200, {}]
    assert found[10] == [200, {"taken": "2026-12-28T17:59:30Z", "quotes": {}}] and found[11] == [200, {}]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_prices_come_straight_from_the_job_also_while_the_site_is_published():
    """Without a file of live.py that fits the site, a visitor gets the prices of the last minute all the same, and the largest companies' of the last seconds."""
    found = _node(f"""
const {{ pricesOf }} = await import("{(ROOT / 'fast_site/newest.js').as_uri()}");
const start = Date.parse("2026-12-28T18:00:00Z"); let now = start; Date.now = () => now; globalThis.fetch = async () => new Response(null, {{ status: 404 }});
const at = (seconds) => new Date(start + seconds * 1000).toISOString(), files = {{}};
const env = {{ ASSETS: {{ fetch: async (asked) => Response.json(String(asked).endsWith("live.json") ? {{ built: 5 }} : {{ AAA: [1, 0, "Big"], BBB: [2, 0, "Small"], CCC: [3, 0, "Quiet"] }}) }}, FILES: {{ get: async (name) => (files[name] ? Response.json(files[name]) : null) }} }};
const ask = (code = "us") => pricesOf(env, {{ waitUntil() {{}} }}, code, ["AAA", "BBB", "CCC", "NONE"]), out = [];
out.push(await ask()); // no file yet
now += 6000; files["prices_us.json"] = {{ taken: at(5), prices: {{ AAA: [10, .1, 4], BBB: [20, .2, 4] }} }}; out.push(await ask());
now += 6000; files["largest_us.json"] = {{ taken: at(11), prices: {{ AAA: [11, .11, 10] }} }}; out.push(await ask(), await ask("in"));
now += 700000; out.push(await ask()); // both jobs stopped
now = Date.parse("2026-12-29T03:00:00Z"); files["prices_us.json"].taken = at(32390); out.push(await ask()); // the market is closed
console.log(JSON.stringify(out));
""")
    quiet = [3, 0, "Quiet"]
    assert found[0] is None and found[1] == {"AAA": [10, .1, "Big", 4], "BBB": [20, .2, "Small", 4], "CCC": quiet}
    assert found[2] == {"AAA": [11, .11, "Big", 10], "BBB": [20, .2, "Small", 4], "CCC": quiet} and found[3:] == [None, None, None]


def test_tables_of_stocks_mark_their_prices():
    import sys
    sys.path.insert(0, str(ROOT / "fast_site"))
    done = subprocess.run([sys.executable, "-c", """
import sys; sys.path[:0] = ["fast_site", "."]
import build, page_writer, pandas as pd
page = page_writer.new_page("screener")
table = pd.DataFrame({"Ticker": ["NKE", "KO"], "Price": [70.5, None], "1-Day Return": [-1.2, 0.0], "Sales": [1, 2]})
page_writer.dataframe_call(table.style.map(lambda value: "color: red", subset=["1-Day Return"]), hide_index=True, key="t")
page_writer.dataframe_call(table[["Price"]], hide_index=True, key="u")
print(page.html())
"""], cwd=ROOT, capture_output=True, text=True, timeout=100)
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout.count("data-tick") == 1 and 'data-tick="NKE"' in done.stdout
    assert re.search(r'<span class="tone-down" data-move="NKE">', done.stdout) and 'class="tone-flat" data-move="KO"' in done.stdout


def test_a_figure_that_follows_the_price_is_written_as_the_page_writes_it():
    import market_page

    values = [-.4421, -.0083, .098, .4, .0996]
    said = subprocess.run(["node", "--input-type=module", "-e", f'const {{ gapText }} = await import("{(ROOT / "fast_site/prices.js").as_uri()}"); console.log(JSON.stringify({json.dumps(values)}.map(gapText)))'], capture_output=True, text=True, check=True).stdout
    assert json.loads(said) == [market_page.share(value) for value in values]
