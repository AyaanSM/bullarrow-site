"""Packs the site's own Python for the visitor's browser, for what can't be known ahead: own rules, own holdings, own picks.

It saves three kinds of files. runner.js starts them in the background of a page (see there):

    assets/code.*.zip      app.py and every module that its pages use, with this folder's
    assets/kept.*.pkl.gz   the tables that the pages had to work out while the site was built, one file each
    assets/runner.*.json   where all of those are, with the versions of Python and pandas to load

The browser takes a table only once a page asks for it, so nobody downloads what they don't use. The closes of every company
aren't among them: a browser gets those one company at a time, see own_prices.py.
"""

import gzip
import io
import json
import pickle
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import browser_python
import country_choice
import members
import option_activity_view
import own_history
import own_prices
import my_stocks_view
import own_risks_view
import countries
import page_writer
import today_view
import tool_data
import visits
import writing
from writing import HERE, LIVE, ROOT, Site, named_by_content

FOLDERS = ("chart_tool", "home_page", "search_box", "ticker_picker", "picture_reader", "visitor_tools", "flags")
NOT_KEPT = {"_bars", "_periods", "_bars_file", "_kept_bars", "_kept_news", "_live", "_small_table", "_filed_names", "_filed_whole"}  # files and downloads, which a browser doesn't have
MOST = 40_000_000  # bytes of one table before it is packed


def name_of(module, function, key):
    """The same table has the same name here and in the browser."""
    return f"{module}.{function} {page_writer.hashed(key)}"


def _code():
    """The modules come compiled, as the browser would take half a second for that. app.py is run from its text, see visits.py."""
    used = {Path(module.__file__).resolve() for module in list(sys.modules.values()) if getattr(module, "__file__", None)}
    ours = {path for path in used if path.suffix == ".py" and path.parent in (ROOT, HERE) and path.name not in ("app.py", "build.py", "engine.py")} | {HERE / "runner.py", HERE / "visits.py"}
    others = [path for folder in FOLDERS for path in (ROOT / folder).rglob("*") if path.is_file()]
    files = {path.relative_to(ROOT): path.read_bytes() for path in (*others, ROOT / "app.py", HERE / "fonts" / "icons.txt")}
    with tempfile.TemporaryDirectory() as folder:
        for path in ours:
            place = Path(folder) / path.relative_to(ROOT)
            place.parent.mkdir(exist_ok=True)
            shutil.copy(path, place)
        browser_python.compiled(folder, "/site")
        files |= {path.relative_to(folder): path.read_bytes() for path in Path(folder).rglob("*.pyc")}
        if missing := {path.relative_to(ROOT).with_suffix(".pyc") for path in ours} - files.keys():
            raise RuntimeError(f"Not compiled: {missing}")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as file:
        for path, data in sorted(files.items()):
            entry = zipfile.ZipInfo(path.as_posix())  # without a time, so that the same code gives the same file
            entry.compress_type = zipfile.ZIP_DEFLATED
            file.writestr(entry, data)
    return out.getvalue()


def _packed(value):
    data = pickle.dumps(value, protocol=5)
    return gzip.compress(data, 6, mtime=0) if len(data) <= MOST else None


def save_tables():
    """Every value in the caches of the page files, as {name: address}."""
    found = {}
    for (module, function), values in page_writer.kept_values().items():
        if function.split(".")[0] in NOT_KEPT:
            continue
        for key, value in values.items():
            if own_prices.is_whole(module, function, key):
                continue
            try:
                data = _packed(value)
            except (pickle.PicklingError, AttributeError, TypeError):  # it holds code, so the browser makes it itself
                continue
            if data:
                found[name_of(module, function, key)] = named_by_content("kept.pkl.gz", data)
    return found


SAMPLES = {"us": ("AAPL", "MSFT"), "in": ("RELIANCE.NS", "TCS.NS")}  # companies in a list that stands for a visitor's own


def needed(tables):
    """{address: the files that a visitor's own version of it takes}, so that runner.js gets them all at once, beside Python itself.

    Python by itself asks for one after the other, and on a phone each of 20 takes a while. What isn't in here still comes, only later."""
    ending, samples = "" if Site.country.code == "us" else f"-{Site.country.code}", SAMPLES[Site.country.code]
    own = {f"portfolio{ending}": json.dumps({"lots": [{"ticker": ticker, "shares": 5, "cost": 60, "date": "2025-01-06"} for ticker in samples]}), f"watchlist{ending}": json.dumps(samples)}
    found, usual_kept, usual_bars = {}, page_writer.KEPT, tool_data.load_bars
    for address in ("portfolio", "watchlist", "compare", "over-the-years", "screener"):
        if address not in writing.PAGES:
            continue
        page_writer.KEPT, page_writer.TAKEN, symbols = own, set(), {}
        tool_data.load_bars = lambda symbol, within_day=False: symbols.setdefault(symbol, True) and usual_bars(symbol, within_day)
        try:
            visits.open(address)
        finally:
            taken, page_writer.TAKEN, page_writer.KEPT, tool_data.load_bars = page_writer.TAKEN, None, usual_kept, usual_bars
        others = [f"{Site.base}/prices/{writing.file_name(symbol)}.{ending}" for symbol in symbols if symbol not in samples for ending in ("json", "older.json")]
        found[address] = sorted({tables[name] for each in taken if (name := name_of(*each)) in tables}) + others + [f"{Site.base}/live/snapshot.gz"] * Site.follows
    return found


def save_all(python):
    """python has the addresses of the files of Python itself. Gives the address of the list of everything."""
    if Site.country is countries.US:
        tool_data.yearly_figures()  # no page file shows the reasons on Portfolio, so nothing has made their table yet
    tables = save_tables()
    extra = {"snapshot": own_prices.without_stocks(today_view.latest()), "closes": own_prices.save_closes(), "quoted": list(writing.all_prices()), "news": tool_data._news(), "options": option_activity_view._live().current(), "filed": own_history.save()}
    return named_by_content("runner.json", json.dumps({
        "python": python, "needed": needed(tables), "code": named_by_content("code.zip", _code()), "tables": tables,
        "extra": {name: named_by_content("kept.pkl.gz", _packed(value)) for name, value in extra.items()},
        "modified": {name: tool_data.modified(name) for name in tool_data.SOURCES}, "today": str(tool_data._today()),
        "files": {str(path.relative_to(ROOT)): path.stat().st_mtime_ns for path in (ROOT / "data").rglob("*") if path.is_file()},  # the caches know a table by its file's age
        "base": Site.base, "root": Site.root, "country": Site.country.code, "live": LIVE, "filed": country_choice.has("Over the Years"), "follow": Site.follows, "accounts": Site.accounts, "members": members.IN_FILES, "own_risks": own_risks_view.IS_ON, "my_stocks": my_stocks_view.IS_ON, "stocks": sorted(Site.stocks), "symbols": sorted(Site.symbols), "pages": sorted(writing.PAGES), "places": writing.PLACES,
    }))


