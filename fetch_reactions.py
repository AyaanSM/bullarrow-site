"""How stocks react: to big moves of oil, interest rates, bitcoin and more, and to their own results. Runs once a day on GitHub.

Usage:  python fetch_reactions.py       after fetch_bars.py, about five minutes

Writes  data/what_moves.json.gz      which stocks usually lead or lag on such days (see what_moves.py)
        data/results_moves.csv.gz    what the companies that report in the next weeks did after their last 12 reports (see results_moves.py)

Reads the daily prices that fetch_bars.py has just written, or the last ones that GitHub published, and the SEC's lists of filings.
"""

import gzip
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pyarrow.parquet as parquet

import fetch_data as source
import price_bars
import results_moves
import sec_filings
import what_moves

WHAT_FILE = source.DATA_DIR / "what_moves.json.gz"
RESULTS_FILE = source.DATA_DIR / "results_moves.csv.gz"
AHEAD = 24  # days. The page shows two weeks, and a run that fails shouldn't leave holes in them
FROM_SIZE = 1e9  # dollars that a company is worth, to be looked up
FROM_DAY = pd.Timedelta(days=5 * 366)
WORKERS = 4
OLDER = "https://data.sec.gov/submissions/{}"  # a company with many filings has the older ones in files of their own
LEAST = .9  # share of companies whose filings must arrive


def prices_file():
    return price_bars.LOCAL_FILE if price_bars.LOCAL_FILE.exists() else price_bars.download(price_bars.RELEASE + price_bars.LOCAL_FILE.name)


def closes_of(path, wanted, since, column="close"):
    """Closes, first prices of the day, or shares traded, with a column per symbol, for those of the wanted ones that the file has."""
    prices = column != "volume"
    packed = parquet.read_table(path, columns=list(dict.fromkeys(["ticker", "date", column, *(["close"] if prices else [])])), filters=[("ticker", "in", list(wanted))]).to_pandas()
    if prices:
        close = packed.groupby("ticker")["close"].cumsum()  # stored as the distance from the day before, and the other prices from the close
        packed[column] = (close if column == "close" else packed[column] + close) * price_bars.UNIT
    packed["date"] = pd.to_datetime(packed["date"])
    return packed[packed["date"] >= since].pivot(index="date", columns="ticker", values=column).sort_index()


def closes_of_funds(since):
    """Closes of the funds that stand for oil, gold, copper, the dollar and bitcoin, from Yahoo Finance."""
    funds = sorted({event.symbol for event in what_moves.EVENTS.values() if event.follows})
    closes = source.drop_unfinished_day(source.download_closes(funds, start=f"{since:%Y-%m-%d}"))
    return closes if set(funds) <= set(closes) else None


def save_what(found, path):
    """Writes the numbers of what_moves.measure, and says what they are."""
    path.write_bytes(gzip.compress(json.dumps(found, separators=(",", ":")).encode(), mtime=0))
    for key, about in found["events"].items():
        print(f"{key}: {about['days']} days, last {about['last']} {about['move']:+.3f}, right in the past year: { {name: part['held'] for name, part in about['lists'].items()} }")


def filings_of(cik, since):
    """A company's filings back to that day, from the SEC."""
    record = sec_filings.load_record(cik)
    if not record:
        return None
    parts = [record["filings"]["recent"]]
    for older in record["filings"].get("files", []):
        if older["filingTo"] >= since:
            parts.append(sec_filings.get_json(OLDER.format(older["name"])) or {})
    return pd.concat([
        pd.DataFrame({"form": part["form"], "items": part["items"], "about": part["reportDate"], "accepted": part["acceptanceDateTime"], "number": part["accessionNumber"], "document": part["primaryDocument"]}) for part in parts if part.get("form")
    ], ignore_index=True)


def results(stocks, daily_from):
    """COLUMNS for every company that is about to report, or None if the SEC didn't answer for enough of them."""
    now = pd.Timestamp.now().normalize()
    when = pd.to_datetime(stocks["nextEarnings"], errors="coerce")
    coming = stocks[when.between(now - pd.Timedelta(days=3), now + pd.Timedelta(days=AHEAD)) & stocks["marketCap"].ge(FROM_SIZE)]
    ciks = sec_filings.load_ciks()
    tickers = [ticker for ticker in coming.index if ticker in ciks]
    since = f"{now - 4 * pd.Timedelta(days=366):%Y-%m-%d}"

    def ask(ticker):
        try:
            return filings_of(ciks[ticker], since)
        except (RuntimeError, KeyError) as error:
            print(f"    {ticker}: {error}")
            return None

    with ThreadPoolExecutor(WORKERS) as pool:
        found = {ticker: filings for ticker, filings in zip(tickers, pool.map(ask, tickers)) if filings is not None}
    print(f"filings of {len(found)} of {len(tickers)} companies that report soon")
    if len(found) < LEAST * len(tickers):
        return None
    closes, volumes = daily_from(found, "close"), daily_from(found, "volume")
    rows = [
        {"ticker": ticker, "day": f"{day:%Y-%m-%d}", "move": round(move, 5)}
        for ticker, filings in found.items() if ticker in closes for day, move in results_moves.reactions(results_moves.times(filings), closes[ticker], volumes[ticker])
    ]
    return pd.DataFrame(rows, columns=results_moves.COLUMNS)


def main():
    path = prices_file()
    if path is None:
        print("NOT SAVED: there are no prices to work with.")
        return 1
    stocks = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, na_values=[""]).set_index("ticker")
    core, since = source.core_of(stocks.index), price_bars.last_day(path) - FROM_DAY - pd.Timedelta(days=10)
    closes = closes_of(path, {*core, what_moves.US.market, *(event.follows or event.symbol for event in what_moves.EVENTS.values())}, since)
    funds = closes_of_funds(since)
    if funds is None or closes[what_moves.US.market].last_valid_index() not in funds.index:
        print("NOT SAVED: the prices of the funds for oil, gold, copper, the dollar and bitcoin didn't arrive.")
        return 1
    closes = closes.drop(columns=closes.columns.intersection(funds.columns)).join(funds)
    found = what_moves.measure(closes, stocks.loc[core, "marketCap"].fillna(0))
    if not found["events"]:
        print("NOT SAVED: no event was found.")
        return 1
    save_what(found, WHAT_FILE)

    def daily_from(wanted, column):
        """The core's prices are in the first file. A smaller company's are in one of ten others."""
        parts = {path: [ticker for ticker in wanted if ticker in closes]}
        for ticker in set(wanted) - set(closes):
            local = price_bars.part_of(price_bars.LOCAL_FILE, ticker)
            parts.setdefault(local, []).append(ticker)
        return pd.concat([closes_of(local, tickers, since, column) for local, tickers in parts.items() if local.exists()], axis=1)

    table = results(stocks, daily_from)
    if table is None:
        print("results NOT SAVED: the SEC didn't answer in full.")
        return 1
    table.to_csv(RESULTS_FILE, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"results: {len(table)} rows for {table['ticker'].nunique()} companies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
