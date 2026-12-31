"""Downloads price bars for every price chart: open, high, low, close and volume. Takes about half an hour.

Usage:  python fetch_bars.py

Writes  data/price_history.parquet   daily bars as far back as Yahoo has them, one row per stock and day, sorted by stock
        data/intraday_history.parquet   60 days of 15-minute bars, which is as far back as Yahoo goes
        data/price_history_more_0.parquet and so on   the same two for the companies outside the core, in ten parts each
        data/payout_history.parquet and its parts   every dividend, and what funds paid out of their gains, for the yearly return on Portfolio
        data/price_steps.csv   from which day on Yahoo's own prices knew a split that the ones before it didn't. See share_mergers.py
        data/split_history.csv.gz   every split since 2005, and businesses given to the owners, which Yahoo writes as splits. This one is in the repository

Prices are adjusted for splits, and daily ones for dividends too, so an old bar is lower than the price people paid
that day. GitHub runs this after every close and publishes the files outside the repository. See price_bars.py.
"""

import sys
import time

import pandas as pd

import chart_symbols
import fetch_data as source
import price_bars
import share_mergers
import twelve_history

FIELDS = price_bars.COLUMNS
SPLIT, SPLITS_SINCE = "stock splits", pd.Timestamp("2005-01-01")
PAID = ("dividends", "capital gains")  # Yahoo's columns for what a share was paid, in today's shares
DAILY = {"period": "max", "interval": "1d", "actions": True}
INTRADAY = {"period": "60d", "interval": "15m"}
RETRY_SIZE = 5
OUTSIDE = 0.05  # how far a close may lie outside the day's highest and lowest price
LEAST_OF_SMALL = 0.8  # many of the smallest companies go days without a trade


def tidy(raw):
    """Yahoo's wide answer as one row per stock and bar. Bars that can't be right are dropped."""
    raw = raw.rename_axis(index="date")
    table = raw.stack(level="Ticker", future_stack=True).rename(columns=str.lower).reset_index()
    table.columns = [str(name).lower() for name in table.columns]
    paid = [name for name in PAID if name in table]
    if paid:
        table["paid"] = table[paid].fillna(0).sum(axis=1)
    table = table[["ticker", "date", *FIELDS, *(["paid"] if paid else []), *([SPLIT] if SPLIT in table else [])]].dropna(subset=["open", "high", "low", "close"])
    top, bottom = table[["open", "close"]].max(axis=1), table[["open", "close"]].min(axis=1)
    possible = (table["low"] > 0) & (table["high"] >= top * (1 - OUTSIDE)) & (table["low"] <= bottom * (1 + OUTSIDE)) & (table["high"] >= table["low"])
    # The official close of coffee or cotton is settled apart from the trades, so it can lie a little outside them. Without that day,
    # the next one would be compared with the wrong close
    table["high"], table["low"] = table["high"].clip(lower=top), table["low"].clip(upper=bottom)
    return table[possible]


def fetch_batch(tickers, span):
    """One row per stock and bar. The steps that share_mergers found in daily prices are in attrs["steps"]."""
    daily = span is DAILY
    try:
        raw = twelve_history.download(tickers, **span, auto_adjust=not daily, progress=False, threads=source.PRICE_THREADS, group_by="column")
        if raw is None or raw.empty:
            return pd.DataFrame()
        if not daily:
            return tidy(raw)
        raw, steps = share_mergers.mend(raw)
        table = tidy(raw)
        table.attrs["steps"] = steps
        return table
    except Exception as exc:
        print(f"    failed: {type(exc).__name__}: {exc}")
        return pd.DataFrame()


def fetch_all(tickers, span, least=source.MIN_COVERAGE):
    """Every stock's bars in one table, or None if more than the share least is missing."""
    frames = []
    for start in range(0, len(tickers), source.PRICE_BATCH_SIZE):
        print(f"{span['interval']} bars {start + 1}-{start + source.PRICE_BATCH_SIZE} of {len(tickers)}", flush=True)
        frames.append(fetch_batch(tickers[start:start + source.PRICE_BATCH_SIZE], span))
        time.sleep(source.REQUEST_DELAY)
    got = set().union(*(frame["ticker"] for frame in frames if len(frame)))
    missing = [t for t in tickers if t not in got]
    for start in range(0, len(missing), RETRY_SIZE):
        frames.append(fetch_batch(missing[start:start + RETRY_SIZE], span))
    frames = [frame for frame in frames if len(frame)]
    steps = [steps for frame in frames if len(steps := frame.attrs.pop("steps", []))]
    bars = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["ticker"])
    if bars["ticker"].nunique() < least * len(tickers):
        print(f"NOT SAVED: got {bars['ticker'].nunique()} of {len(tickers)} stocks. The old file was left alone.")
        return None
    bars["volume"] = bars["volume"].fillna(0)
    bars.attrs["steps"] = pd.concat(steps, ignore_index=True) if steps else share_mergers.NO_STEPS
    return bars


def drop_unrecorded_payouts(bars):
    """Leaves out a mutual fund's last days while Yahoo hasn't recorded a payout. See fetch_data.hide_unrecorded_payouts."""
    recent = bars[bars["date"] >= bars["date"].max() - pd.Timedelta(days=60)]
    closes = recent.pivot_table(index="date", columns="ticker", values="close")
    hidden = source.hide_unrecorded_payouts(closes).isna() & closes.notna()
    gone = hidden.stack()
    gone = gone[gone].index
    return bars[~pd.MultiIndex.from_frame(bars[["date", "ticker"]]).isin(gone)] if len(gone) else bars


def drop_broken_days(bars):
    """Leaves out a day whose close is ten times off the days before and after it, while those two agree. Yahoo has a
    few, such as South Africa's index (^J203.JO) on July 23, 2025. The bars must be sorted by date."""
    closes = bars.groupby("ticker")["close"]
    before, after, close = closes.shift(), closes.shift(-1), bars["close"]
    low, high = close * 10 < pd.concat([before, after], axis=1).min(axis=1), close > 10 * pd.concat([before, after], axis=1).max(axis=1)
    return bars[~((low | high) & (before / after).between(0.5, 2))]


def payouts_of(bars):
    """The days on which a stock or fund paid something."""
    return bars.loc[bars["paid"] > 0, ["ticker", "date", "paid"]]


def save_splits(bars, path=None):
    """Puts the splits of these stocks in the place of their old ones. The others keep theirs."""
    path = path or source.DATA_DIR / "split_history.csv.gz"
    if SPLIT not in bars:
        return
    rows = bars[bars[SPLIT].gt(0) & bars[SPLIT].ne(1) & (bars["date"] >= SPLITS_SINCE)]
    rows = pd.DataFrame({"ticker": rows["ticker"], "date": rows["date"].dt.strftime("%Y-%m-%d"), "ratio": rows[SPLIT].round(7)})
    old = pd.read_csv(path, keep_default_na=False) if path.exists() else rows.iloc[:0]
    kept = old[~old["ticker"].isin(bars["ticker"].unique())]
    pd.concat([kept, rows]).sort_values(["ticker", "date"]).to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})  # the same bytes on a day without a split


def save(bars, path):
    if path.stem.startswith(price_bars.LOCAL_PAYOUTS.stem):
        price_bars.save_payouts(bars, path)
        print(f"Saved {len(bars):,} payouts of {bars['ticker'].nunique()} stocks")
        return
    price_bars.save(bars[["ticker", "date", *FIELDS]].sort_values(["ticker", "date"], ignore_index=True), path)
    print(f"Saved {len(bars):,} bars for {bars['ticker'].nunique()} stocks, {path.stat().st_size / 1e6:.0f} MB")


def save_parts(bars, path):
    """The companies outside the core, spread over a fixed number of files by ticker."""
    parts = bars["ticker"].map({ticker: price_bars.part_of(path, ticker) for ticker in bars["ticker"].unique()})
    for part, rows in bars.groupby(parts):
        save(rows, part)


def mend_intraday(bars, steps):
    """Bars within the day with the steps that the daily ones had."""
    places = bars.groupby("ticker").indices
    for ticker, rows in steps[steps["ticker"].isin(places)].groupby("ticker"):
        own = bars.iloc[places[ticker]].sort_values("date")
        days = pd.DatetimeIndex(own["date"].dt.tz_convert("America/New_York").dt.tz_localize(None))
        times = share_mergers.mend_later(own["close"].set_axis(days), rows[["date", "ratio"]].itertuples(index=False)).to_numpy()
        bars.loc[own.index, FIELDS[:4]] = own[FIELDS[:4]].mul(times, axis=0)
        bars.loc[own.index, "volume"] = own["volume"] / times
    return bars.dropna(subset=["close"])


def has_last_day(daily, intraday):
    """Whether the daily bars reach the last day on which each stock traded, for nearly all of them.

    Late in the evening Yahoo can answer for every stock and leave the day that just ended out of the daily bars. The
    15-minute bars still have it. dates of daily are days, those of intraday are moments in UTC.
    """
    days = pd.Series(intraday["ticker"].to_numpy(), index=intraday["date"].dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize())
    traded = source.drop_unfinished_day(days.sort_index()).reset_index().set_axis(["date", "ticker"], axis=1).groupby("ticker")["date"].max()
    known = daily.groupby("ticker")["date"].max().reindex(traded.index).dropna()
    reached = (known >= traded[known.index]).sum()
    if reached < source.MIN_COVERAGE * len(known):
        print(f"NOT SAVED: the daily bars of only {reached} of {len(known)} stocks reach the last day on which they traded. The old files were left alone.")
        return False
    return True


def collect(tickers, write, least=source.MIN_COVERAGE):
    """Download both kinds of bars and save them with write(bars, path). Returns whether both were saved."""
    daily, intraday = fetch_all(tickers, DAILY, least), fetch_all(tickers, INTRADAY, least)
    if intraday is not None:
        intraday["date"] = pd.to_datetime(intraday["date"], utc=True)
    if daily is not None:
        daily["date"] = pd.to_datetime(daily["date"]).dt.tz_localize(None)
        steps = daily.attrs.pop("steps", share_mergers.NO_STEPS)
        if intraday is not None and not has_last_day(daily, intraday):
            return False
        write(payouts_of(daily), price_bars.LOCAL_PAYOUTS)
        save_splits(daily)
        share_mergers.save_steps(steps, set(daily["ticker"]))
        daily = drop_unrecorded_payouts(daily)
        daily = source.drop_unfinished_day(daily.set_index("date").sort_index()).reset_index()
        write(drop_broken_days(daily), price_bars.LOCAL_FILE)
    if intraday is not None:
        write(mend_intraday(intraday, steps if daily is not None else share_mergers.load_steps()), price_bars.LOCAL_INTRADAY)
    return daily is not None and intraday is not None


def main():
    stocks = pd.read_csv(source.DATA_DIR / "stock_data.csv", keep_default_na=False, usecols=["ticker"])["ticker"].tolist()
    funds = pd.read_csv(source.DATA_DIR / "funds.csv", usecols=["ticker"])["ticker"]
    main_file = list(dict.fromkeys([*source.core_of(stocks), *chart_symbols.NAMES, *funds]))
    others = [ticker for ticker in stocks if ticker not in set(main_file)]
    # The core goes first, so that a problem with the thousands of others can't hold it up.
    done = collect(main_file, save)
    return 0 if (not others or collect(others, save_parts, LEAST_OF_SMALL)) and done else 1


if __name__ == "__main__":
    sys.exit(main())
