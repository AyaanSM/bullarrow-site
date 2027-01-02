"""Loads the saved files behind the Scans, Markets, Compare, Owners and Filings pages, and shared drawing.

Everything is cached until a file changes. A file that hasn't been created yet gives an empty table, so
each page can say what is missing instead of failing.
"""

import functools
import html
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

import background
import big_moves
import blocks
import chart_tool
import company_news
import countries
import country_choice
import filed_figures
import index_figures
import forecast_changes
import indian_markets
import memory
import own_reasons
import ownership_engine as ownership
import person_names
import portfolio_company
import price_bars
import price_signals as signals
import relative_returns as relative
import scan_engine as scans
import scan_library as library
import list_history
import look
import market_moves
import small_candles
import stock_view
import tables
import takeovers
import wording
from forensic_view import FLAGS_FILE, SUMMARY_FILE
from screener_engine import LISTED, in_core

DATA_DIR = Path(__file__).resolve().parent / "data"
STATEMENTS_FILE = DATA_DIR / "statements.parquet"
PAST_MOVES_FILE = DATA_DIR / "past_moves.parquet"
STORY_DAYS_FILE = DATA_DIR / "story_days.csv"  # big days whose letters to the SEC somebody read, with a few words for each
PAST_REPORTS_FILE = DATA_DIR / "past_reports.csv"  # days of the inflation report, the jobs report and the Fed's decisions from 2005 to January 2021, from their archives, read on 2026-12-31
LONG_RECORD_FILE = DATA_DIR / "long_record.parquet"
FILED_FILE, FOREIGN_FILE = country_choice.FILED_FILE, country_choice.FOREIGN_FILE
INSIDER_DAYS = 90
OLD_FORECAST = 100  # days after the end of the year it is for
BARS_EVERY, NEWS_EVERY = 3 * 3600, 30 * 60  # seconds between downloads
FILES = 3 * price_bars.PARTS + 7  # that can be downloaded: the bars and dividends of the core, of the others and of India, and the statements of the others
SOURCES = {
    "stocks": DATA_DIR / "stock_data.csv",
    "prices": DATA_DIR / "prices.csv",
    "funds": DATA_DIR / "fund_prices.csv",
    "long_term": DATA_DIR / "long_term.csv",
    "flags": SUMMARY_FILE,
    "flag_details": FLAGS_FILE,
    "trades": DATA_DIR / "insider_trades.csv.gz",
    "owners": DATA_DIR / "institutional_owners.csv.gz",
    "holders": DATA_DIR / "holders.csv.gz",
    "ownership": DATA_DIR / "ownership.csv.gz",
    "filings": DATA_DIR / "filings.csv.gz",
    "reports": DATA_DIR / "reports.csv.gz",
    "monthly": DATA_DIR / "monthly_prices.csv.gz",
    "monthly_closes": DATA_DIR / "monthly_closes.csv.gz",
    "breadth": DATA_DIR / "breadth.csv",
    "commodities": DATA_DIR / "commodities.csv",
    "fund_list": DATA_DIR / "funds.csv",
    "fund_holdings": DATA_DIR / "fund_holdings.csv",
    "fund_monthly": DATA_DIR / "fund_monthly.csv",
    "new_listings": DATA_DIR / "new_listings.csv",
    "coming_listings": DATA_DIR / "coming_listings.csv",
    "volume": DATA_DIR / "volume.csv",
    "estimates": DATA_DIR / "estimates.csv",
    "own_estimates": DATA_DIR / "own_estimates.csv",
    "own_quarters": DATA_DIR / "own_quarters.csv",
    "forecast_changes": DATA_DIR / "forecast_changes.csv",
    "about": DATA_DIR / "about.csv",
    "company_words": DATA_DIR / "company_words.csv",
    "price_returns": DATA_DIR / "price_returns.csv",
    "dividends": DATA_DIR / "dividends.csv",
    "dividend_days": DATA_DIR / "dividend_days.csv",
    "splits": DATA_DIR / "splits.csv",
    "split_history": DATA_DIR / "split_history.csv.gz",
    "calls": DATA_DIR / "calls.csv",
    "results_moves": DATA_DIR / "results_moves.csv.gz",
    "actions": DATA_DIR / "actions.csv",
    "pulse_filings": DATA_DIR / "pulse_filings.csv.gz",
    "pulse_trades": DATA_DIR / "pulse_trades.csv.gz",
    "foreign_flows": DATA_DIR / "foreign_flows.csv",
    "world_events": DATA_DIR / "world_events.csv",
    "report_days": DATA_DIR / "report_days.csv",
    "economic_estimate_tests": DATA_DIR / "economic_estimate_tests.csv",
    "estimate_results": DATA_DIR / "estimate_results.csv",
    "economic_estimates": DATA_DIR / "economic_estimates.csv",
    "lists": DATA_DIR / "list_history.csv.gz",
    "fall_odds": DATA_DIR / "fall_odds.csv",
    "warning_odds": DATA_DIR / "warning_odds.csv",
    "warnings": DATA_DIR / "warnings.csv",
    "warning_checks": DATA_DIR / "warning_checks.csv",
    "risk_companies": DATA_DIR / "risk_companies.csv",
    "crash_changes": DATA_DIR / "crash_changes.csv",
    "read_filings": DATA_DIR / "read_filings.csv",
    "big_moves": DATA_DIR / "big_moves.csv",
    "takeovers": DATA_DIR / "takeovers.csv",
    "changed_estimates": DATA_DIR / "changed_estimates.csv",
    "index_figures": DATA_DIR / "index_figures.csv",
    "universe": DATA_DIR.parent / "tickers.csv",
}
PRIVATE_LOANS_FILE = DATA_DIR / "private_loans.json"  # see fetch_private_loans.py
PRIVATE_COMPANIES_FILE = DATA_DIR / "private_companies.json"  # companies whose loans can't be compared, from the same program
PRIVATE_MARKET_FILE = DATA_DIR / "private_market.json"  # see fetch_private_market.py
PRIVATE_PAST_FILE = DATA_DIR / "private_loan_history.json"  # see docs/private-loans.md
COMMON = ("commodities",)  # the same for every country
NAMED = {"filings": ("topic", "alsoAbout"), "pulse_filings": ("topic", "alsoAbout"), "flag_details": ("title",), "fund_list": ("kind",), "world_events": ("name",)}  # columns shown as titles
PEOPLE = {"trades": ("insider", None), "pulse_trades": ("insider", None), "holders": ("holder", ("group", "Insider"))}  # columns with the SEC's names of people, and which rows have them
MONTHLY = ("monthly", "monthly_closes")
DATED = ("prices", "funds", "monthly", "monthly_closes", "breadth", "commodities", "fund_monthly")
EMPTY = {
    "warnings": ["ticker", "filed", "sign", "large", "url"],
    "warning_checks": ["ticker", "note", "url"],
    "read_filings": ["ticker", "day", "said", "url"],
    "big_moves": big_moves.COLUMNS,
    "takeovers": takeovers.COLUMNS,
    "changed_estimates": ["ticker", "report", "filed", "end", "effect", "what"],
    "index_figures": index_figures.COLUMNS,
    "trades": ownership.TRADE_COLUMNS, "owners": ownership.HOLDER_COLUMNS,
    "lists": list_history.COLUMNS,
    "holders": ["ticker", "group", "holder", "role", "reported", "shares", "share", "change"], "ownership": ["ticker", "quarter", "insiders", "institutions", "institutionCount"],
}


def place(name, country):
    """Where a country keeps a file. Every country has the same names inside its own folder."""
    path = SOURCES[name]
    return path if country is countries.US or name in COMMON else DATA_DIR / country.folder / path.name


_looked = {}  # when each file was last looked at, and what was found


def modified(name, country=None):
    """When a file last changed, or 0 if there is none. A page asks this hundreds of times, so an answer counts for a second."""
    path, now = place(name, country or country_choice.current()), time.monotonic()
    looked = _looked.get(path)
    if looked is None or now - looked[0] > 1:
        looked = _looked[path] = now, path.stat().st_mtime_ns if path.exists() else 0
    return looked[1]


def fund_names():
    """The names of the funds that have a page, by ticker, the largest first. Empty in a country without them."""
    if not country_choice.has("Funds") or not modified("fund_list"):
        return {}
    listed = load("fund_list").set_index("ticker")
    sizes = listed["assets"].to_dict() | {ticker: one["size"] * 1e9 for ticker, one in _reported_funds()["more"].items()}
    names = listed["name"].to_dict() | {ticker: one["name"] for ticker, one in _reported_funds()["more"].items()}
    return {ticker: names[ticker] for ticker in sorted(names, key=lambda one: -sizes[one] if sizes[one] == sizes[one] else 0)}


FUND_REPORTS = DATA_DIR / "fund_reports.json"  # see fetch_fund_reports.py


def _reported_funds():
    """{"more": the funds that we know from their own reports to the SEC alone, "symbols": other share classes and the ticker of our page}."""
    return _read_reported(FUND_REPORTS.stat().st_mtime_ns) if FUND_REPORTS.exists() else {"more": {}, "symbols": {}}


@st.cache_data(show_spinner=False, max_entries=1)  # so that the browser gets it with the other tables, as it has no files
def _read_reported(modified):
    found = json.loads(FUND_REPORTS.read_text(encoding="utf-8"))
    return {"more": {ticker: {"name": one["name"], "size": one["size"]} for ticker, one in found["funds"].items() if "name" in one}, "symbols": found.get("symbols", {})}


def fund_symbols():
    """{symbol of another share class: the ticker of the page we have of that fund}, as in VFINX: VFIAX."""
    return _reported_funds()["symbols"] if fund_names() else {}


def benchmark():
    """The fund that stands for the whole market in the visitor's country."""
    return country_choice.current().benchmark


def shared(max_entries, spinner=False):
    """Caches a table once for every visitor, where st.cache_data would unpack a copy of it for every use.

    With 5,000 stocks those copies took over a hundred megabytes and most of a second per page. Each caller gets a
    shallow copy instead. pandas copies on write, so adding a column or changing a value never reaches the cached table.
    """
    def wrap(build):
        kept = st.cache_resource(show_spinner=spinner, max_entries=max_entries)(build)

        @functools.wraps(build)
        def read(*key):
            return kept(*key).copy(deep=False)
        return read
    return wrap


def _unusable_months(modified, code):
    """Where Yahoo has a price of zero after dividends, as before Diversified Energy came to New York. No return can start there, and the
    quoted price of such a month isn't in today's shares either."""
    path = place("monthly", countries.named(code))
    return pd.read_csv(path, index_col="date", parse_dates=["date"]).sort_index() <= 0


# The file's modified time is part of the cache key, so refreshed data is picked up at once.
@shared(max_entries=len(SOURCES) * len(countries.COUNTRIES))
def _read(name, modified, code):
    if not modified:
        return pd.DataFrame(columns=EMPTY.get(name, []))
    path = place(name, countries.named(code))
    if name in DATED:
        # copy() joins the thousands of columns into one block, which makes the math on them many times faster
        dated = pd.read_csv(path, index_col="date", parse_dates=["date"]).sort_index()
        if name in MONTHLY:
            dated = dated.mask(_unusable_months(modified, code))
        return dated.rename(columns=wording.title) if name == "commodities" else dated.copy()
    table = pd.read_csv(path, keep_default_na=False, na_values=[""],
                        comment="#" if name == "universe" else None)
    if name in PEOPLE and code == countries.US.code:  # Yahoo Finance's Indian names are put right by fetch_estimates.py
        column, only = PEOPLE[name]
        rows = table[only[0]].eq(only[1]) if only else table[column].notna()
        table.loc[rows, column] = table.loc[rows, column].map(functools.cache(person_names.first_name_first))
    return table.assign(**{column: wording.titles(table[column], "; ") for column in NAMED.get(name, ()) if column in table})


def load(name, country=None):
    """A saved table of the visitor's country, or of the given one."""
    country = country or country_choice.current()
    if name == "stocks" and modified("prices", country):
        return _priced(tuple(modified(each, country) for each in ("stocks", "prices")), country.code)
    return _read(name, modified(name, country), country.code)


@shared(max_entries=len(countries.COUNTRIES))
def _priced(modified, code):
    """The stocks at their last close. Their own file is a week old by Friday, and the pages name the newest day of prices."""
    stocks, prices = (_read(name, when, code) for name, when in zip(("stocks", "prices"), modified))
    return filed_figures.at_last_close(stocks, prices) if len(stocks) else stocks


def _with_market_name(monthly, country):
    """relative_returns.py finds the market's column by one name, whichever fund it is."""
    return monthly.rename(columns={country.benchmark: relative.BENCHMARK})


@shared(max_entries=len(countries.COUNTRIES), spinner="Measuring every stock")
def _table(modified, today, code):
    country = countries.named(code)
    read = functools.partial(load, country=country)
    stocks, prices, long_term = read("stocks"), read("prices"), read("long_term")
    funds, monthly, flags = read("funds"), read("monthly"), read("flags")
    monthly = _with_market_name(monthly, country)
    sectors = stocks.set_index("ticker")["sector"]
    market = funds[country.benchmark] if country.benchmark in funds else pd.Series(dtype=float)
    listed = small_companies(country)
    core = [ticker for ticker in prices if ticker not in listed]
    measured = signals.add_sector_gap(signals.measure(prices, market, core), sectors, core)
    against, _ = relative.against_market(prices, monthly, market)
    # Returns up to a year are the same numbers in both tables, so only the new columns are added.
    measured = measured.join(against[[column for column in against if column not in measured]])
    measured = measured.join(relative.steadiness(prices, monthly, market))
    volume, universe = read("volume"), read("universe")
    if len(volume):
        measured = measured.join(volume.set_index("ticker").drop(columns=["date", "daysMeasured"], errors="ignore"))
    if "source" in universe:  # which indexes a stock belongs to, such as "S&P 500; Dow 30"
        measured = measured.join(universe.drop_duplicates("ticker").set_index("ticker")["source"].rename("indexes"))
    if len(monthly):
        measured = measured.join(signals.over_old_high(monthly, prices.ffill().iloc[-1]))
    if len(changes := read("forecast_changes")):
        measured = measured.join(forecast_changes.measure(changes, stocks.set_index("ticker")["price"], today))
    if "lastEarnings" in stocks:
        measured["returnSinceResults"] = signals.return_since(prices, stocks.set_index("ticker")["lastEarnings"])
    trades, owners = read("trades"), read("owners")
    out = scans.build_table(
        stocks, measured,
        long_term.set_index("ticker") if len(long_term) else pd.DataFrame(),
        flags.set_index("ticker") if len(flags) else pd.DataFrame(),
        ownership.insider_summary(trades, today - pd.Timedelta(days=INSIDER_DAYS)) if len(trades) else pd.DataFrame(),
        ownership.institution_changes(owners) if len(owners) else pd.DataFrame(),
        today,
    )
    memory.give_back()  # the averages of 5,000 price histories are no longer needed
    return out


@shared(max_entries=len(countries.COUNTRIES))
def _fund_rows(modified, code):
    """What prices alone say about each fund, in the columns of the scan table."""
    country = countries.named(code)
    prices, monthly, listed = load("funds", country), load("fund_monthly", country), load("fund_list", country)
    names = indian_markets.FUNDS if country is countries.INDIA else dict(zip(listed.get("ticker", []), listed.get("name", [])))
    if country.benchmark not in prices or not names:
        return pd.DataFrame()
    if monthly.empty:  # a country without a fund list keeps its market fund beside the stocks
        monthly = load("monthly", country).reindex(columns=prices.columns)
    market = prices[country.benchmark]
    monthly = monthly.assign(**{relative.BENCHMARK: monthly[country.benchmark]})
    # Strength is a rank among the stocks, so a fund has none.
    measured = signals.measure(prices, market).drop(columns="strength")
    for more in (relative.against_market(prices, monthly, market)[0], relative.steadiness(prices, monthly, market)):
        measured = measured.join(more[[column for column in more if column not in measured]])
    return measured.assign(ticker=measured.index, company=measured.index.map(names), sector="Fund")


def rows_of(tickers):
    """The scan table's rows for these tickers, in their order. A fund has only the figures that come from its prices,
    and a ticker that isn't known here has none."""
    stocks = scan_table()
    funds = _fund_rows(tuple(modified(name) for name in ("funds", "fund_monthly", "fund_list", "monthly")), country_choice.current().code)
    out = stocks.reindex(tickers)
    held = [ticker for ticker in tickers if ticker in funds.index and ticker not in stocks.index]
    for column in funds.columns.intersection(out.columns) if held else []:
        out[column] = out[column].where(~out.index.isin(held), funds[column].reindex(out.index))
    return out.assign(ticker=out.index)


@st.cache_data(show_spinner=False)
def _race(modified, code):
    """The dates and the market fund's return for each period, the fall it went through, and how often leaders led again."""
    country = countries.named(code)
    funds, monthly = load("funds", country), _with_market_name(load("monthly", country), country)
    market = funds[country.benchmark] if country.benchmark in funds else pd.Series(dtype=float)
    _, spans = relative.against_market(load("prices", country), monthly, market)
    repeats = {key: relative.repeat_rate(monthly, period.months) for key, period in relative.PERIODS.items()}
    # Plain tuples, because saved classes stop matching when the code is reloaded after a deploy.
    fall = relative.market_fall(market)
    return ({key: tuple(span) for key, span in spans.items()}, tuple(fall) if fall else None,
            {key: tuple(rate) for key, rate in repeats.items() if rate})


def market_race():
    spans, fall, repeats = _race(tuple(modified(name) for name in ("prices", "funds", "monthly")), country_choice.current().code)
    return (
        {key: relative.Span(*span) for key, span in spans.items()}, relative.Span(*fall) if fall else None,
        {key: relative.Repeat(*rate) for key, rate in repeats.items()},
    )


def _today():
    return pd.Timestamp.now(tz=country_choice.current().zone).tz_localize(None).normalize()


def scan_table():
    """One row per stock with every metric the scans can use."""
    return _table(tuple(modified(name) for name in SOURCES), _today(), country_choice.current().code)


def core_table():
    """The scan table with only the index members and most-traded stocks, for figures about the market as a whole."""
    table = scan_table()
    return table[in_core(table)]


@shared(max_entries=len(countries.COUNTRIES))
def _matches(modified, today, code):
    ready = library.for_country(countries.named(code))
    return scans.match_all(_table(modified, today, code), {key: ready[key] for key in library.LISTED})


@st.cache_data(show_spinner=False)
def _measurable(modified, today, code):
    return scans.measurable(_table(modified, today, code))


def scan_matches():
    """True where a stock is on a screen, with a column for each screen that the pages list."""
    return matches_of(country_choice.current())


def matches_of(country):
    today = pd.Timestamp.now(tz=country.zone).tz_localize(None).normalize()
    return _matches(tuple(modified(name, country) for name in SOURCES), today, country.code)


def list_change(key, now, known):
    """Who joined and left a ready-made list over the past week or so, a list_history.Change. None before two lists were saved."""
    return list_history.change(load("lists"), key, now, known, load("prices").index[-1])


@st.cache_resource(show_spinner=False, max_entries=FILES)
def _kept_bars(name):
    return background.Kept(lambda: price_bars.download(price_bars.RELEASE + name), every=BARS_EVERY, start=lambda: price_bars.downloaded(name))


def _downloaded_bars(name):
    """One copy serves every visitor. Newer bars arrive in the background, so only the first use of a file waits."""
    path = _kept_bars(name).current()
    if path is None:
        raise ConnectionError(f"Could not download {name}")
    return path


_downloaded_bars.clear = _kept_bars.clear


# Kept only briefly, so that a newer download, or one after a failure, is noticed soon.
@st.cache_resource(show_spinner="Loading price bars", ttl="5m", max_entries=FILES)
def _bars_file(local):
    try:
        downloaded = _downloaded_bars(local.name)
    except ConnectionError:
        downloaded = None
    # The small copy never competes with a full one: a single currency with a newer day would make it win
    return price_bars.newest(local, downloaded) or (price_bars.STARTER if local == price_bars.LOCAL_FILE else None)


INDEX_COMPANIES = {"us": "S&P 500", "in": "Nifty 500"}  # what a portfolio as one company is compared with


@shared(max_entries=len(countries.COUNTRIES))
def _company_figures(modified, code):
    country = countries.named(code)
    return portfolio_company.company_figures(load("stocks", country), load("long_term", country))


def company_figures():
    """What portfolio_company.combine needs of every company."""
    return _company_figures(tuple(modified(name) for name in ("stocks", "prices", "long_term")), country_choice.current().code)


@st.cache_data(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _index_as_one(modified, code):
    country = countries.named(code)
    universe = load("universe", country)
    members = universe.loc[universe["source"].fillna("").str.contains(INDEX_COMPANIES[code], regex=False), "ticker"]
    sizes = load("stocks", country).set_index("ticker")["marketCap"]
    return portfolio_company.combine(sizes[sizes.index.isin(members)], company_figures())


def index_as_one():
    """(name, the country's main index as one company), where each company counts by its size, as in the index itself."""
    code = country_choice.current().code
    return INDEX_COMPANIES[code], _index_as_one(tuple(modified(name) for name in ("stocks", "prices", "long_term", "universe")), code)


@st.cache_data(show_spinner=False, max_entries=80)
def _bars(ticker, path, modified=0, zone=price_bars.NEW_YORK):
    return price_bars.read(path, ticker, zone)


def bars_version():
    """Changes when newer daily bars arrive. Part of the key of whatever is worked out from them and cached."""
    country = country_choice.current()
    return str(_bars_file(price_bars.LOCAL_FILE if country is countries.US else price_bars.of_country(price_bars.LOCAL_FILE, country.folder)))


def load_bars(ticker, within_day=False):
    """Every daily bar on file for one symbol, or 60 days of 15-minute ones. Empty if there are none."""
    local = price_bars.LOCAL_INTRADAY if within_day else price_bars.LOCAL_FILE
    country = countries.INDIA if ticker in indian_markets.NAMES else countries.of(ticker)
    if country is not countries.US:
        local = price_bars.of_country(local, country.folder)
    elif ticker in small_companies(country):
        local = price_bars.part_of(local, ticker)
    path = _file(local)
    return _bars(ticker, str(path), Path(path).stat().st_mtime_ns, country.zone) if path else pd.DataFrame()


@st.cache_data(show_spinner=False, max_entries=300)
def _payouts(ticker, path, modified):
    return price_bars.read_payouts(path, ticker)


def load_splits(ticker):
    """{day: how many shares one became}, oldest first. Businesses given to the owners are among them, see company_years.given_away."""
    rows = load("split_history")
    rows = rows[rows["ticker"].eq(ticker)] if len(rows) else rows
    return pd.Series(rows["ratio"].to_numpy(float), index=pd.DatetimeIndex(rows["date"])).sort_index() if len(rows) else pd.Series(dtype=float)


def load_payouts(ticker):
    """What one share was paid on each day, in today's shares. Empty for one that never paid, and None if the file can't be had."""
    local, country = price_bars.LOCAL_PAYOUTS, countries.of(ticker)
    if country is not countries.US:
        local = price_bars.of_country(local, country.folder)
    elif ticker in small_companies(country):
        local = price_bars.part_of(local, ticker)
    path = _file(local)
    return _payouts(ticker, str(path), Path(path).stat().st_mtime_ns) if path else None


@st.cache_data(show_spinner=False)
def _outside_core(modified, code):
    universe = load("universe", countries.named(code))
    return frozenset(universe.loc[universe["source"] == LISTED, "ticker"]) if "source" in universe else frozenset()


def small_companies(country):
    """Tickers outside the core, which have files of their own. India's list has no such part."""
    return _outside_core(modified("universe", country), country.code)


def _file(local):
    """The newest copy of a file that GitHub publishes, or None."""
    path = _bars_file(local)
    if path and not Path(path).exists():  # another copy of the app, or the system, has cleaned up the download
        _downloaded_bars.clear()
        _bars_file.clear()
        path = _bars_file(local)
    return path


@st.cache_data(show_spinner=False, max_entries=300)
def _periods(ticker, path, modified):
    return pd.read_parquet(path, filters=[("ticker", "==", ticker)]).reset_index(drop=True)


def _statements_file(ticker):
    country = countries.of(ticker)
    path = STATEMENTS_FILE.parent / country.folder / STATEMENTS_FILE.name
    if country is countries.US and ticker in small_companies(country):
        path = _file(price_bars.LOCAL_STATEMENTS)
    return path if path and Path(path).exists() else None


def load_periods(ticker):
    """One company's filed statements, a row per year and quarter. Empty for a fund, an index and about 20 stocks."""
    path = _statements_file(ticker)
    return _periods(ticker, str(path), Path(path).stat().st_mtime_ns) if path else pd.DataFrame()


@st.cache_data(show_spinner=False, max_entries=1)
def _private_loans(modified):
    return json.loads(PRIVATE_LOANS_FILE.read_text()) if modified else {}


def private_loans():
    """What fund managers say the same loans are worth, as private_loans.py puts it together."""
    return _private_loans(PRIVATE_LOANS_FILE.stat().st_mtime_ns if PRIVATE_LOANS_FILE.exists() else 0)


@st.cache_data(show_spinner=False, max_entries=1)
def _private_market(modified):
    return json.loads(PRIVATE_MARKET_FILE.read_text()) | {"history": json.loads(PRIVATE_PAST_FILE.read_text())} if modified else {}


def private_market():
    """How the private market is doing, as private_market.py counts it."""
    return _private_market(PRIVATE_MARKET_FILE.stat().st_mtime_ns if PRIVATE_MARKET_FILE.exists() else 0)


@st.cache_data(show_spinner=False)
def _report_days(modified, today):
    return market_moves.report_days(pd.read_csv(PAST_REPORTS_FILE), pd.read_csv(SOURCES["report_days"]), today)


def _fund_kind(symbol):
    """What a fund mostly holds, as market_moves.py calls it, or None."""
    funds = load("fund_list", countries.US).set_index("ticker")
    if symbol not in funds.index:
        return market_moves.STOCKS if symbol in market_moves.STOCK_FUNDS else None
    return next((kind for column, kind in (("stockShare", market_moves.STOCKS), ("bondShare", market_moves.LOANS)) if funds.at[symbol, column] > .5), None)


def market_moves_of(symbol):
    """The same as moves_of() for a US fund, an index, gold, oil or a cryptocurrency, with what other markets did that day. Empty for one whose chart gets no numbers."""
    fund = _fund_kind(symbol)
    if market_moves.kind_of(symbol, fund) is None or not PAST_REPORTS_FILE.exists():
        return []
    others = {other: bars["close"] for other in market_moves.companions(symbol, fund) if len(bars := load_bars(other))}
    bars = load_bars(symbol)
    if not len(bars):
        return []
    reports = _report_days((SOURCES["report_days"].stat().st_mtime_ns, PAST_REPORTS_FILE.stat().st_mtime_ns), f"{pd.Timestamp(_today()):%Y-%m-%d}")
    return market_moves.cards(symbol, bars["close"], others, reports, fund)


STORY_DAYS_OF = {"GLD": "GC=F", "IAU": "GC=F", "SLV": "SI=F", "IBIT": "BTC-USD"}  # a fund that holds nothing else has the same days


def currency_story_days(symbol, closes):
    """The days of a currency with a large move whose official paper somebody read: its own, those of all currencies ("FX") and those of the whole market.
    Yahoo's close of a day is the price when that day begins in London, so what happened on a day is in the next close."""
    days, usual, out = pd.read_csv(STORY_DAYS_FILE), closes.pct_change().abs().tail(1260).median(), []
    dollar = load_bars("DX-Y.NYB").get("close", pd.Series(dtype=float)).pct_change()
    for row in days[days["ticker"].isin([symbol, "FX", "INDEX"]) & ~days["day"].isin(ONE_COMPANY)].itertuples():
        day = pd.Timestamp(row.day)
        before, after = closes[:day], closes[day + pd.Timedelta(days=1):]
        if not len(before) or not len(after) or (after.index[0] - day).days > 4 or (day - before.index[-1]).days > 4:
            continue
        move = float(after.iloc[0] / before.iloc[-1] - 1)
        with_dollar = row.ticker == symbol or move * dollar.get(day, 0) * (-1 if symbol.endswith("USD=X") else 1) > 0  # else its own country was the reason
        if abs(move) >= max(3 * usual, .01) and with_dollar:
            out.append({"day": row.day, "move": move, "title": f"{row.short}.", "text": row.text, "short": row.short, "url": row.url, "link": "Read the Announcement", "found": True, "read": True})
    return sorted(out, key=lambda card: card["day"])


ONE_COMPANY = {"2026-11-23"}  # a day of all stocks because of one company, which moved nothing else

SAME_THING = ({"GC=F", "GLD", "IAU"}, {"SI=F", "SLV"})  # a metal and the funds that keep it


def market_story_days(symbol):
    """The big days of one market with their reasons. A metal closes hours after its funds, so a day can be large for one and not for the other. Both pages show the days with a read reason of both, each with its own move."""
    cards = _own_story_days(symbol)
    for other in next((group - {symbol} for group in SAME_THING if symbol in group), ()):
        have, moves = {card["day"] for card in cards}, load_bars(symbol).get("close", pd.Series(dtype=float)).pct_change().dropna()
        moves.index = moves.index.strftime("%Y-%m-%d")
        cards = cards + [{**card, "move": float(moves[card["day"]])} for card in _own_story_days(other) if card.get("read") and card["day"] not in have and card["day"] in moves.index]
    return sorted(cards, key=lambda card: card["day"])


def _own_story_days(symbol):
    """market_moves_of() with the words of the days whose official papers somebody read, see STORY_DAYS_FILE."""
    days, cards = pd.read_csv(STORY_DAYS_FILE), market_moves_of(symbol)
    lead = {"-USD": "BTC-USD", "SI=F": "GC=F"}.get(symbol[-4:])  # silver often moves on what moved gold, and other coins on what moved bitcoin
    if lead and lead != symbol:
        name = {"BTC-USD": "Bitcoin", "GC=F": "Gold"}[lead]
        cards = big_moves.by_hand(cards, days[days["ticker"].eq(lead) & days["day"].isin([card["day"] for card in cards if card["short"].startswith(name)])])
    whole = {card["day"] for card in cards if any(word in card["title"] for word in (" sectors ", "S&P 500"))} if symbol not in STORY_DAYS_OF and "=" not in symbol else ()  # a day of all US stocks is one of a fund that owns them
    if whole and re.search(r"International|Foreign|Emerging|Developed|ex[- ]US|Europe|Japan|China|India", fund_names().get(symbol, "")):  # what one US company did isn't why these moved
        whole -= ONE_COMPANY
    return big_moves.by_hand(cards, days[days["ticker"].eq(STORY_DAYS_OF.get(symbol, symbol)) | days["ticker"].eq("INDEX") & days["day"].isin(whole)])


def _older_quarters(ticker, periods):
    """periods with the quarters from before them that the private table over the years has, so that results of long ago get their figures too."""
    if not len(periods) or ticker not in filed_tickers():
        return periods
    rows = filed_history(ticker)
    rows = rows[rows["kind"].eq("quarter")]
    first = pd.to_datetime(periods.loc[periods["kind"].eq("quarter"), "periodEnd"]).min()
    rows = rows[pd.to_datetime(rows["end"]) < first - pd.Timedelta(days=45)] if pd.notna(first) else rows
    old = pd.DataFrame({"ticker": ticker, "kind": "quarter", "periodEnd": pd.to_datetime(rows["end"]).dt.strftime("%Y-%m-%d"), "isBank": bool(periods["isBank"].iloc[-1]),
                        "revenue": rows["sales"] / 1e6, "operatingIncome": rows["operatingIncome"] / 1e6, "netIncome": rows["netIncome"] / 1e6})
    return pd.concat([old, periods.astype({"periodEnd": str})], ignore_index=True) if len(old) else periods


def story_of(ticker):
    """What the story chart of a US company draws, see story_chart.py, or None."""
    import home_stories  # as in moves_of()
    import story_chart

    if countries.of(ticker) is not countries.US or sys.platform == "emscripten":
        return None
    stocks = load("stocks", countries.US)
    stock = stocks[stocks["ticker"].eq(ticker)]
    if not len(stock):
        return None
    value = stock["marketCap"].iloc[0]
    story = story_chart.of(
        home_stories.short_name(stock["company"].iloc[0]), load_bars(ticker), load_payouts(ticker), load_bars("^GSPC"), load_periods(ticker), moves_of(ticker),
        float(value) / 1e6 if pd.notna(value) and value > 0 else None,
    )
    return story and {**story, "ticker": countries.short(ticker)}  # stands at the end of its line where the name is too long


STORY_INDEXES = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^DJI": "Dow", "^RUT": "Russell 2000"}


def index_stories():
    """The story charts of the US stock indexes on Markets."""
    return {symbol: story for symbol in STORY_INDEXES if (story := index_story(symbol))}


def index_story(symbol):
    """The story chart of one of them, see story_chart.of_index(), or None. The gray line of the S&P 500 is a fund that holds the same amount of each of its companies."""
    import story_chart

    if sys.platform == "emscripten":
        return None
    days = pd.read_csv(STORY_DAYS_FILE)
    days, whole = days[days["ticker"].eq("INDEX")], load_bars("^GSPC")
    main = symbol == "^GSPC"
    payouts = load_payouts("RSP") if main else None
    others = whole if not main else story_chart.paid_prices(load_bars("RSP"), payouts) if payouts is not None else whole.iloc[:0]
    return story_chart.of_index(STORY_INDEXES[symbol], load_bars(symbol), "Average Stock" if main else "S&P 500", others, big_moves.by_hand(market_moves_of(symbol), days), main)


def moves_of(ticker):
    """What happened on the days on which a US stock moved a lot, for its chart: every one of the past year and the biggest ones since 2005. For a fund or a market see market_moves_of(). Empty for a company whose filings we don't follow."""
    country = countries.of(ticker)
    rows = load("big_moves", country)
    rows = rows[rows["ticker"].eq(ticker)] if len(rows) else rows
    if country is countries.US and PAST_MOVES_FILE.exists():
        past = pd.read_parquet(PAST_MOVES_FILE, filters=[("ticker", "==", ticker)])
        rows = pd.concat([past, rows]) if len(past) and len(rows) else past if len(past) else rows
    if not len(rows):
        return market_moves_of(ticker) if country is countries.US and not load("stocks", country)["ticker"].eq(ticker).any() else []
    import home_stories  # here, as it reads this module's tables

    stocks, read = load("stocks", country), load("read_filings", country)
    stock = stocks[stocks["ticker"].eq(ticker)]
    if not len(stock):
        return []
    read = read[read["ticker"].eq(ticker)]
    cards = big_moves.cards(
        rows.fillna({"topics": "", "filed": "", "url": ""}), load_bars(ticker).index, home_stories.short_name(stock["company"].iloc[0]), stock["industry"].iloc[0], country.index_name, _older_quarters(ticker, load_periods(ticker)),
        {**dict(zip(read["day"], read["said"])), **dict(zip(read["url"], read["said"]))},
    )
    if country is not countries.US:
        return cards
    days = pd.read_csv(STORY_DAYS_FILE)
    return big_moves.by_hand(cards, days[days["ticker"].isin([ticker, "*"])])


@shared(max_entries=1)
def _yearly_figures(statements, stocks):
    files = [STATEMENTS_FILE, _file(price_bars.LOCAL_STATEMENTS)]
    companies, reports = load("stocks", countries.US), load("reports", countries.US)
    rows = pd.concat([pd.read_parquet(path) for path in files if path and Path(path).exists()], ignore_index=True)
    return own_reasons.table(rows, companies.set_index("ticker")["sector"].to_dict(), reports[reports["kind"].eq("annual")])


def yearly_figures():
    """The newest years of every US company whose reasons own_reasons.py can check, one row each."""
    return _yearly_figures(STATEMENTS_FILE.stat().st_mtime_ns, modified("stocks", countries.US))


def long_record(ticker):
    """One company's sales, profit and debt since 2009 or so, oldest first. Empty without a file or for a company that isn't in it.

    They come from the table that is renewed every night. The file of its own is older, and only for a copy of the site without that table.
    """
    country = countries.of(ticker)
    if country is countries.US and ticker in filed_tickers():
        import filed_history as rules  # here, as this module has a function of that name

        rows, about = rules.long_rows(filed_history(ticker)), _row_of("stocks", ticker)
        # Utilities and landlords state interest as banks do, and their debt is worth showing.
        return rows.assign(bank=rows["bank"] & (about is None or about["sector"] == "Financials"))
    path = LONG_RECORD_FILE
    if country is not countries.US or not path.exists():
        return pd.DataFrame(columns=["ticker", "yearEnd", "bank", "sales", "salesFirst", "netIncome", "netIncomeFirst", "debt"])
    return pd.read_parquet(path, filters=[("ticker", "==", ticker)]).sort_values("yearEnd").reset_index(drop=True)


def _filed_file():
    """What pack() of filed_history.py made. It is private, so it isn't in the repository: without it the page isn't offered."""
    return FILED_FILE if FILED_FILE.exists() and country_choice.current() is countries.US and _filed_whole(FILED_FILE.stat().st_mtime_ns) else None


@st.cache_data(show_spinner=False)
def _filed_whole(modified):
    """Whether it has every line that the pages show. After a new line came into the code the saved table lacks it for a night."""
    import filed_history  # here, as this module has a function of that name
    import pyarrow.parquet as pq  # which a visitor's browser doesn't have

    return set(filed_history.COLUMNS) - filed_history.NEWEST <= set(pq.read_schema(FILED_FILE).names)


@st.cache_data(show_spinner=False)
def _filed_names(modified):
    rows = pd.read_parquet(FILED_FILE, columns=["ticker", "firstFiled"])
    return sorted(rows["ticker"].unique()), rows["firstFiled"].max()


def filed_tickers():
    """The companies with figures over the years, or an empty list."""
    path = _filed_file()
    return _filed_names(path.stat().st_mtime_ns)[0] if path else []


@st.cache_data(show_spinner=False)
def _industry_rows(modified):
    import industry_sales

    return pd.read_parquet(FILED_FILE, columns=industry_sales.COLUMNS, filters=[("kind", "==", "quarter")])


def industry_rows():
    """Every listed company's quarters for the page Industry Sales, or None without the private file."""
    path = _filed_file()
    return _industry_rows(path.stat().st_mtime_ns) if path else None


@st.cache_data(show_spinner=False)
def company_industries():
    """{ticker: industry} for companies outside banks, insurers and property, by the SEC's industry code."""
    return pd.read_csv(DATA_DIR / "company_industries.csv", keep_default_na=False).set_index("ticker")["industry"].to_dict()


def filed_until():
    return _filed_names(FILED_FILE.stat().st_mtime_ns)[1]


def filed_history(ticker):
    """One company's figures by year and quarter, see filed_history.py."""
    import filed_history as rules  # here, as this module has a function of that name

    table = rules.possible(pd.read_parquet(FILED_FILE, filters=[("ticker", "==", ticker)]).reset_index(drop=True))
    return rules.on_todays_shares(table, load_splits(ticker))


@st.cache_data(show_spinner=False)
def _foreign_tickers(changed):
    return frozenset(pd.read_parquet(FOREIGN_FILE, columns=["ticker"])["ticker"])


def foreign_history(ticker):
    """The same for a company in another currency or under international rules, with the columns money and ifrs, or an empty tuple.

    Only for the company's own page: these amounts must never stand in a list beside dollars. Shares are ordinary ones, not what trades in New York.
    """
    if not FOREIGN_FILE.exists() or ticker not in _foreign_tickers(FOREIGN_FILE.stat().st_mtime_ns):
        return ()
    return pd.read_parquet(FOREIGN_FILE, filters=[("ticker", "==", ticker)]).reset_index(drop=True)


def statements_version(tickers):
    """Changes when newer statements of any of these companies arrive. For the key of what is worked out from them."""
    paths = dict.fromkeys(_statements_file(ticker) for ticker in tickers)
    return tuple((str(path), Path(path).stat().st_mtime_ns) for path in paths if path)


def past_owners(ticker):
    """(institutions by quarter, largest holders by quarter) from the SEC's 13F reports, or (None, None).

    Only this company's rows are read, so the files take no memory."""
    paths = [DATA_DIR / f"ownership_{name}.parquet" for name in ("history", "holders")]
    if countries.of(ticker) is not countries.US or not all(path.exists() for path in paths):
        return None, None
    return tuple(pd.read_parquet(path, filters=[("ticker", "==", ticker)]) for path in paths)


def _row_of(name, ticker):
    """A stock's row in a file with one row per stock, or None."""
    table = load(name)
    found = table[table["ticker"].eq(ticker)] if "ticker" in table else table
    return found.iloc[0] if len(found) else None


def last_check():
    """What correct_figures.py found when it saved today's figures, or None before its first run."""
    path = place("stocks", country_choice.current()).with_name("figure_checks.json")
    return json.loads(path.read_text()) if path.exists() else None


def estimates_of(ticker):
    """The chief executive and what analysts expect. Forecasts for a year that is long over are blank: Yahoo keeps the last one of a stock nobody follows any more."""
    found = _row_of("estimates", ticker)
    if found is None or pd.isna(found.get("thisEnd")) or pd.Timestamp(found["thisEnd"]) >= pd.Timestamp.now() - pd.Timedelta(days=OLD_FORECAST):
        return found
    return found.where(found.index.isin(["ticker", "chief"]))


def own_estimates_of(ticker):
    """BullArrow's own estimates for a company, or None. own_estimates.py decides what of them can be shown."""
    return _row_of("own_estimates", ticker) if len(load("own_estimates")) else None


def about_company(ticker):
    """What Wikipedia says about a company, with title, text and url, or None."""
    row = _row_of("about", ticker)
    return None if row is None else row.to_dict()


def own_words(ticker):
    """What a company says about itself in its yearly report, in one sentence, or ""."""
    row = _row_of("company_words", ticker)
    return "" if row is None or pd.isna(row["text"]) else row["text"]


def price_only(ticker):
    return _row_of("price_returns", ticker)


@st.cache_resource(show_spinner=False)
def _kept_news():
    return background.Kept(
        lambda: company_news.newest(company_news.read_local(), company_news.read_remote()), every=NEWS_EVERY, start=company_news.read_local)


def _news():
    """The saved copy at first, and the newest one as soon as it has arrived in the background."""
    return _kept_news().current() or {"news": {}}


def news_of(ticker):
    """A company's saved headlines, newest first."""
    return _news()["news"].get(ticker, [])


def news_about(tickers, now, count, besides=(), days=3):
    """The newest headlines about any of these stocks, as (ticker, headline) pairs, without the stories in besides."""
    return company_news.across(_news()["news"], tickers, int(now.timestamp()), count, days, besides)


# ---------------------------------------------------------------- moving between pages


def keep_pages(pages):
    """app.py calls this on every run, so that a tool can open another one by name."""
    st.session_state["tool_pages"] = pages


def link_to(name, label, icon=None, **params):
    """A link to another tool with something already filled in. Draws nothing if that page isn't there."""
    page = st.session_state.get("tool_pages", {}).get(name)
    if page:
        st.page_link(page, label=label, icon=icon, query_params=params)


# ---------------------------------------------------------------- shared drawing


def page_tabs(current, tabs):
    """Links between pages that belong together, drawn as tabs. tabs maps a label to (a page in app.py, what goes into its address)."""
    pages = st.session_state.get("tool_pages", {})
    if not pages or len(tabs) < 2:
        return
    with st.container(key="page_tabs", horizontal=True):
        for number, (label, (name, params)) in enumerate(tabs.items()):
            with st.container(key="page_tab_open" if label == current else f"page_tab_{number}", width="content"):
                st.page_link(pages[name], label=label, query_params=params or None)


def renew_address(*names):
    """Addresses from before December 2026, such as ?view=US stocks, still open the right view. Call it before the control is drawn."""
    for name in names:
        old = st.query_params.get(name)
        if old and wording.title(old) != old and name not in st.session_state:
            st.session_state[name] = wording.title(old)


def page_title(title, lead):
    st.html(f'<h1 class="page-title">{html.escape(title)}</h1><p class="page-lead">{html.escape(lead)}</p>')


def unknown_in(param, known):
    """The tickers in an address that have no data here, so that a page says so instead of showing other companies without a word."""
    asked = (part.strip().partition(":")[0] for part in st.query_params.get(param, "").upper().split(","))
    return [ticker for ticker in dict.fromkeys(asked) if ticker and ticker not in known]


def say_unknown(tickers):
    if tickers:
        st.info(f"No data here for {', '.join(tickers[:10])}. Check the ticker, or choose the other country at the top of the page.")


def missing(script):
    st.info(f"**This data hasn't been collected yet.** Run `python {script}` to create it.", icon=":material/download:")


WRITTEN = {scans.TIMES: "{:.2f}x", "$M": "${:,.1f}M", scans.DAYS: "{:.0f}", scans.COUNT: "{:.0f}", scans.LINK: "{:.2f}"}


def metric_columns(table, names):
    """Values as people write them, with a column format for each."""
    values = {name: scans.in_units(table, name).to_numpy() for name in names}
    config = {
        name: st.column_config.NumberColumn(help=words(scans.FIELDS[name].about))  # _styled writes them
        for name in names
    }
    return tuple({words(name): column for name, column in part.items()} for part in (values, config))


def words(text):
    """One of the app's texts, or a metric's name, as it reads in the visitor's country. countries.py has the differences."""
    return countries.words(text, country_choice.current())


def explain(names, title="What These Words Mean", others=()):
    """blocks.words for metrics, by name. others are pairs of a term and its meaning that come first."""
    blocks.words([*others, *((words(name), words(blocks.explain(name))) for name in names)], title)


def unit_name(unit):
    """A metric's unit as the list of metrics shows it."""
    if unit == scans.BILLIONS and country_choice.current() is not countries.US:
        return "₹ crore"
    return unit or "number"


def metrics():
    """Names of the metrics that at least one stock of the visitor's country has."""
    return list(scans.FIELDS) if country_choice.current() is countries.US else _measurable(
        tuple(modified(name) for name in SOURCES), _today(), country_choice.current().code)


@functools.lru_cache(maxsize=None)
def _needs(key):
    """Names of the metrics that a ready-made screen is made of."""
    scan = scans.SCANS[key]
    return {*scans.metrics_in(scan.query), *scan.columns}


def screens():
    """The ready-made screens that the pages list, by key."""
    known = every_screen()
    return {key: known[key] for key in library.LISTED if key in known}


def every_screen():
    """All ready-made screens for the visitor's country, without those that need a figure nobody has there. Includes the
    retired ones, which only saved screens and old links open."""
    country = country_choice.current()
    if country is countries.US:
        return scans.SCANS
    known = set(metrics())
    return {key: scan for key, scan in library.for_country(country).items() if known.issuperset(_needs(key))}


MOVES = re.compile(r"Return(?! on )|Growth|Speed-Up|Forecast Change|vs |Average$|Upside|Gap|Slope")  # metrics that are good when up and bad when down
CHANGES = re.compile(r"Change$")  # those that are neither


def _writer(name):
    """How a table writes one metric."""
    field, country = scans.FIELDS[name], country_choice.current()
    if name == "Price":
        return lambda value: countries.exact(value, country, 0 if value >= 100_000 else 2)
    if field.unit == scans.BILLIONS:
        return (lambda value: countries.money(value * 1e9, country)) if country is countries.US else lambda value: f"{'-' if value < 0 else ''}\u20b9{countries.grouped(abs(value), 0, country)} cr"
    if field.unit == scans.PERCENT:
        plus = "+" if MOVES.search(name) or CHANGES.search(name) else ""
        # Four digits before the point are easier to take in without one after it
        return lambda value: "0.0%" if abs(value) < 0.05 else f"{value:{plus},.{0 if abs(value) >= 1000 else 1}f}%".replace("-", "\u2212")
    if name == "PEG":  # whole lists of them lie between 0 and 1
        return "{:,.2f}".format
    return lambda value: WRITTEN.get(field.unit, "{:,.1f}").format(value).replace("-", "\u2212")


def written(table, name):
    """One metric of each stock as the tables write it."""
    write, column = _writer(name), scans.in_units(table, name)
    return column.map(lambda value: "n/a" if pd.isna(value) else write(value))


def _styled(shown, names):
    """The same table as people write its numbers, with what rose in green and what fell in red."""
    from market_board import FALLING  # which itself starts from this file

    colors = look.colors(False)
    known = lambda write: lambda value: value if isinstance(value, str) else "n/a" if pd.isna(value) else write(value)  # a page may put words in place of a metric
    tone = lambda value: f"color: {colors['up']}" if value >= 0.05 else f"color: {FALLING['light']}" if value <= -0.05 else ""  # what reads 0.0% has none
    serious = lambda value: f"color: {FALLING['light']}; font-weight: 600" if "Serious" in str(value) else ""
    moves = [words(name) for name in names if scans.FIELDS[name].unit == scans.PERCENT and MOVES.search(name)]
    shown = shown.assign(Ticker=shown["Ticker"].map(countries.short))
    return shown.style.format({words(name): known(_writer(name)) for name in names}).map(tone, subset=moves).map(serious, subset=[name for name in ("Red Flags",) if name in shown])


def _own_columns(table, columns):
    """Columns that aren't metrics, from a title to (values, format). The format may be a whole column config."""
    values, config = {}, {}
    for title, (column, pattern) in (columns or {}).items():
        values[title] = column.reindex(table.index).to_numpy()
        config[title] = st.column_config.NumberColumn(format=pattern) if isinstance(pattern, str) else pattern
    return values, config


def stock_table(table, names, key, rows=15, extra=None, lead=None, early=(), after=None):
    """A clickable table of stocks with the chosen metrics. extra adds columns at the end and lead right after the
    company's name. Both map a title to (values, format). rows is how many show at first.
    early names columns of extra that stand after the first metric instead, or after the metric called after."""
    values, config = metric_columns(table, names)
    first, first_config = _own_columns(table, lead)
    early = [name for name in early if name in (extra or {})]
    last, last_config = _own_columns(table, extra)
    shown = pd.DataFrame({
        "Ticker": table["ticker"].to_numpy(), "Company": table["company"].to_numpy(), **first, **values, **last, "Sector": table["sector"].to_numpy(),
    })
    if early:
        others = [name for name in shown if name not in early]
        start = others.index(after) + 1 if after in others else 3 + len(first)
        shown = shown[[*others[:start], *early, *others[start:]]]
    config |= {**first_config, **last_config, "Ticker": st.column_config.TextColumn(width=70), "Company": st.column_config.TextColumn(width=190),
               "Sector": st.column_config.TextColumn(width=150)}
    stock_view.draw_clickable(
        shown, key, _styled(shown.assign(Company=shown["Company"].map(tables.plain_name)), names), column_config=config, row_height=36, placeholder="n/a",
        height=36 * (min(len(shown), rows) + 1) + 3, under={"Ticker": "Company"}, first=rows,
    )
    return shown


def closes_of(tickers, stocks="prices", funds="funds"):
    """A column of closes for each of these stocks and funds that has some."""
    prices, others = load(stocks), load(funds)
    tickers = list(dict.fromkeys(tickers))
    found = prices[[ticker for ticker in tickers if ticker in prices]].join(others[[ticker for ticker in tickers if ticker in others and ticker not in prices]])
    return found[[ticker for ticker in tickers if ticker in found]]


def small_charts(prices, tickers):
    """A year of candles for each ticker, as pictures for an ImageColumn."""
    return small_candles.pictures(prices, tickers, chart_tool.UP[False], chart_tool.DOWN[False], small_candles.NARROW_STEP if tables.on_phone() else small_candles.STEP)


@st.cache_resource(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _labels(modified, code):
    stocks = load("stocks", countries.named(code)).sort_values("ticker")
    return {ticker: f"{countries.short(ticker)}, {company}" for ticker, company in zip(stocks["ticker"], stocks["company"])}


def name_of():
    """For search boxes: what they show for a ticker, such as "NKE, Nike". Every visitor's boxes point to the same few
    thousand texts, because Streamlit keeps the choices of each box for as long as a visit lasts."""
    labels = _labels(modified("stocks"), country_choice.current().code)  # looked up once, since a box asks for thousands
    return lambda ticker: labels.get(ticker, ticker)


def plain_layout(figure, colors, height, top=12):
    figure.update_xaxes(showgrid=False, title=None)
    figure.update_yaxes(gridcolor=colors["line"], zeroline=False, title=None, nticks=5)
    figure.update_layout(
        height=height, hovermode="x unified", margin={"t": top, "b": 10, "l": 10, "r": 10},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"},
    )
    return figure
