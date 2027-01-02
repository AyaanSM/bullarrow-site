"""The site's own Python in the visitor's browser. runner.js loads it into a worker, so that the page never waits for it.

    begin(settings, fetch, unpack)      once. fetch(address) gives a file's bytes.
    needs(request)                      the files to bring first
    use(request)                        draws an address, or presses a control, and gives what page.js puts on the screen

There is no network here except fetch, no disk with the site's data, and no pyarrow. So the tables come ready from the
builder (engine.py), by the names that it gave them.
"""

import base64
import functools
import gzip
import importlib
import json
import pickle
import sys
import types
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MADE = {}  # address -> text of files that a page made here


class Later(types.ModuleType):
    """plotly, which takes long to load and which few pages use. It comes with the first figure."""

    unpack = None

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if Later.unpack:
            for module in ("plotly", "plotly.graph_objects", "plotly.express"):
                sys.modules.pop(module, None)
            Later.unpack()
            Later.unpack = None
            importlib.invalidate_caches()
        self.__dict__.update({key: value for key, value in importlib.import_module(self.__name__).__dict__.items() if not key.startswith("__")})
        found = importlib.import_module(self.__name__)
        return getattr(found, name)


class Missing(types.ModuleType):
    """Something that only the builder has, such as Yahoo's library. Loading it is fine, and using it is not."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (Exception,), {})


def _stand_ins():
    for name in ("yfinance", "yfinance.data", "yfinance.exceptions", "requests", "requests.exceptions", "pyarrow", "pyarrow.parquet", "openpyxl", "openpyxl.styles", "openpyxl.utils"):
        sys.modules[name] = Missing(name)
    sys.modules["pyarrow"].parquet = sys.modules["pyarrow.parquet"]
    memory = types.ModuleType("memory")
    memory.keep_low = memory.give_back = lambda: None
    sys.modules["memory"] = memory
    plotly = sys.modules["plotly"] = types.ModuleType("plotly")
    plotly.__path__ = []
    plotly.graph_objects = sys.modules["plotly.graph_objects"] = Later("plotly.graph_objects")
    plotly.express = sys.modules["plotly.express"] = Later("plotly.express")


def begin(settings, fetch, unpack_plotly):
    global writing, visits, page_writer, members
    warnings.simplefilter("ignore")
    settings = json.loads(settings)
    Later.unpack = unpack_plotly
    _stand_ins()
    import page_writer
    read = lambda address: pickle.loads(gzip.decompress(bytes(fetch(address))))
    tables = settings["tables"]

    def ready(module, function, key):
        if own_prices.is_whole(module, function, key) and key[2] == settings["country"]:
            return own_prices.Closes(key[0], *once("closes")[key[0]], files) if key[0] in once("closes") else pd.DataFrame()
        address = tables.get(f"{module}.{function} {page_writer.hashed(key)}")
        return read(address) if address else page_writer.NOT_READY
    page_writer.READY = ready
    import writing
    import visits
    import browser_store
    import own_risks_view
    import my_stocks_view
    import members
    import option_activity_view
    import own_history
    import own_prices
    import portfolio_store
    import story_record
    import today_view
    import tool_data
    browser_store.IN_ACCOUNTS, members.IN_FILES = settings["accounts"], settings["members"]
    own_risks_view.IS_ON, my_stocks_view.IS_ON = settings["own_risks"], settings["my_stocks"]
    writing.go_to(writing.countries.named(settings["country"]), "/", settings["root"])
    writing.Site.stocks = frozenset(settings["stocks"])
    writing.Site.symbols, writing.PAGES, writing.PLACES = frozenset(settings["symbols"]), set(settings["pages"]), settings["places"]
    writing.save = _save
    _remember_ages(settings["files"])
    modified, extra, files, shards = settings["modified"], {}, own_prices.Files(fetch), SHARDS

    def once(name):
        if name not in extra:
            extra[name] = (newest(name) if name in ("snapshot", "news") else None) or read(settings["extra"][name])
        return extra[name]

    def newest(name):
        """What live.py published since the site was built, or None."""
        if not settings["follow"]:
            return None
        try:
            return json.loads(gzip.decompress(bytes(fetch(f"{settings['base']}/live/{name}.gz"))))
        except Exception:  # the browser's own kinds of errors: no connection, or nothing newer
            return None

    def newest_price(ticker):
        """[price, today's change, name] of a company or a fund, or None."""
        number = writing.shard(ticker)
        if number not in shards:
            try:
                shards[number] = json.loads(bytes(fetch(f"{settings['base']}/live/prices-{number}.json")))
            except Exception as error:
                if "404" not in str(error):  # no company has this number
                    raise
                shards[number] = {}
        return shards[number].get(ticker)

    names = {}

    def market_data(stocks):
        if not names:
            funds, *_ = portfolio_store.fund_table()
            names.update({**dict(zip(stocks["ticker"], stocks["company"])), **funds["name"].to_dict()})
        return names, own_prices.Quotes(pd.Index(once("quoted")), newest_price)

    def forget_prices():
        shards.clear()
        for name in ("snapshot", "news"):
            extra.pop(name, None)
    globals()["forget_prices"] = forget_prices

    @functools.cache
    def options():
        return read(settings["extra"]["options"])
    tool_data.modified = lambda name, country=None: modified[name]
    tool_data._today = lambda: pd.Timestamp(settings["today"])
    tool_data._news = lambda: once("news") or {"news": {}}
    snapshot = lambda: None if (found := once("snapshot")) is None else own_prices.Snapshot(found)
    today_view._live = lambda code: types.SimpleNamespace(current=snapshot)
    today_view.newest_prices = lambda _, tickers: own_prices.Quotes((), newest_price).of(tickers).reindex(tickers)
    portfolio_store.market_data = market_data
    story_record.current = lambda code: []  # the finished files have the stories
    option_activity_view._live = lambda: types.SimpleNamespace(current=options)
    writing.charts_without_prices(settings["today"])
    own_history.stand_in(settings["filed"], lambda: once("filed"), fetch)
    tool_data.load_bars = lambda symbol, within_day=False: _bars(fetch, symbol, within_day)
    tool_data.load_payouts = lambda symbol: _payouts(fetch, symbol)


def _remember_ages(files):
    """The data files aren't here, but the pages ask how old they are to find the tables that were made from them."""
    real, ages = Path.stat, {ROOT / name: age for name, age in files.items()}

    def stat(path, **options):
        return types.SimpleNamespace(st_mtime_ns=ages[path], st_mtime=ages[path] / 1e9) if path in ages else real(path, **options)
    Path.stat = stat


@functools.lru_cache(maxsize=60)
def _prices(fetch, symbol):
    return json.loads(bytes(fetch(f"{writing.Site.base}/prices/{writing.file_name(symbol)}.json")))


def _payouts(fetch, symbol):
    """What a share was paid, as tool_data.load_payouts gives it."""
    paid = _prices(fetch, symbol).get("paid") if symbol in writing.Site.symbols else None
    return None if paid is None else pd.Series([amount for _, amount in paid], index=pd.DatetimeIndex([day for day, _ in paid], name="date"), dtype=float)


@functools.lru_cache(maxsize=60)
def _bars(fetch, symbol, within_day):
    """The prices in the files that the charts read (build_prices in build.py), as tool_data.load_bars gives them."""
    import chart_tool
    if symbol not in writing.Site.symbols:
        return pd.DataFrame()
    files = [_prices(fetch, symbol)]
    packed = [files[0]["intraday" if within_day else "daily"]]
    if files[0]["older"] and not within_day:
        packed.insert(0, json.loads(bytes(fetch(f"{writing.Site.base}/prices/{writing.file_name(symbol)}.older.json"))))
    parts = []
    for steps in filter(None, packed):
        part = pd.DataFrame(steps).cumsum()  # each list holds its first value and then the steps
        times = pd.to_datetime(part.pop("t"), unit="s", utc=True).dt.tz_convert(writing.Site.country.zone)
        part.index = pd.DatetimeIndex(times if within_day else times.dt.tz_localize(None).dt.normalize(), name="date")
        parts.append(part)
    if not parts:
        return pd.DataFrame()
    bars = pd.concat(parts).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    return bars.assign(**{name: bars[name] / chart_tool.UNITS for name in ("open", "high", "low", "close")})


def _save(name, content, shared=False):
    address = f"{writing.Site.root if shared else writing.Site.base}/{name}"
    data = content if isinstance(content, bytes) else content.encode()
    MADE[address] = data


def needs(request):
    """The files that use() will ask for, as far as the visitor's own lists tell. runner.js gets them all at once, as Python can only ask for one after another."""
    request, code, base = json.loads(request), writing.Site.country.code, writing.Site.base
    mine = lambda name: json.loads(request["kept"].get(name if code == "us" else f"{name}-{code}") or "null")
    address = request["address"].strip("/")
    try:
        lots = [lot["ticker"] for lot in mine("portfolio")["lots"] if "price" not in lot] if address == "portfolio" else []
        watched = [ticker for ticker in mine("watchlist") or [] if isinstance(ticker, str)] if address == "watchlist" else []
    except (TypeError, KeyError, ValueError):  # an older form, which the page itself brings up to date
        return "[]"
    if not lots and not watched:
        return "[]"
    if request.get("prices"):
        forget_prices()
    named = [writing.file_name(ticker) for ticker in dict.fromkeys(lots) if ticker in writing.Site.symbols and ticker not in ASKED]
    ASKED.update(lots)
    return json.dumps([*(f"{base}/live/prices-{number}.json" for number in sorted({writing.shard(ticker) for ticker in [*lots, *watched]} - SHARDS.keys())), *(f"{base}/prices/{name}.{ending}" for name in named for ending in ("json", "older.json"))])


ASKED = set()  # the companies whose prices are here already
SHARDS = {}  # the newest prices, by writing.shard()
last = {}  # the visit of the page on the screen, so that a press after a press needs no second run


def use(request):
    request = json.loads(request)
    page_writer.KEPT, members.SIGNED_IN, members.ONE_VISITOR = request["kept"], bool(request.get("signed_in")), True
    # The other pages are written ahead for every screen, and site.css suits them to a phone. This one is only made here
    writing.tables.on_phone = lambda: bool(request.get("phone")) and request["address"].strip("/") == "portfolio"
    MADE.clear()
    if request.get("prices"):
        forget_prices()
    if request.get("again") and "visit" in last:
        visit = last["visit"]
    else:
        state = pickle.loads(base64.b64decode(request["state"])) if request.get("state") else {}
        visit = visits.open(request["address"], request["params"], state)
    for name, sent in request["presses"]:
        if name in visit.page.controls:
            visit = visits.press(visit, name, sent)
        if visit.page is None:
            return json.dumps({"go": writing.address(visit.link)})
    last["visit"] = visit
    return json.dumps({
        "html": writing.finished(writing.below_the_bar(visit.page)), "styles": writing.styles_only(visit.page), "link": writing.address(visit.link), "address": visit.address, "params": visit.params, "told": visit.page.told, "messages": visit.page.messages,
        "made": {address: base64.b64encode(data).decode() for address, data in MADE.items()},
    })
