"""Prices from before several shares were made into one (or one into several), where Yahoo forgot to change them. No Streamlit and no network.

Yahoo lists nearly every such day, but corrects the prices before it only back to January 1 for some stocks, and not at all for others.
New Fortress Energy made one share of fifty on September 14, 2026, and seemed to leap from $1.14 to $55.50 on January 2. A few of these
days Yahoo doesn't list at all. Those are in data/share_mergers.csv, each with the announcement or the report that says so.

    mend(raw)            Yahoo's own table of daily prices, put right
    mend_later(closes)   bars within the day, with the steps that mend() found

A leap that no list explains isn't corrected, as nobody knows by how much. The prices before it are left out, if it is less than a year old,
because a gain measured from them would be wrong.
"""

import functools
from pathlib import Path

import numpy as np
import pandas as pd

CONFIRMED_FILE = Path(__file__).resolve().parent / "data" / "share_mergers.csv"  # shares is how many were made into one, and date the first day of trading after it
STEPS_FILE = CONFIRMED_FILE.with_name("price_steps.csv")  # what fetch_bars.py found: ticker, date, ratio (empty for a leap that isn't explained)
SPLIT, PAID = "Stock Splits", ("Dividends", "Capital Gains")
PRICES = ["Open", "High", "Low", "Close"]
SMALL = (0.75, 1.5)  # splits in between look like any bad or good day
NEAR = pd.Timedelta(days=7)  # between the day that Yahoo gives and the day of the leap
SAME = pd.Timedelta(days=10)  # two sources can mean the same split
YEAR = pd.Timedelta(days=366)
EXACT = 0.15  # how far the first price of the day may lie from what the split explains
LOOSE = 1 / 3  # the same as a part of the split itself, for a day on which fewer shares changed hands than the day before
LEAP, LEAP_CLOSE = 4, 3  # times the last close, for a leap that no list explains
QUIET_DAYS = (20, 5)  # what is usual, and the fewest days that say so
NO_STEPS = pd.DataFrame({"ticker": pd.Series(dtype=str), "date": pd.Series(dtype="datetime64[ns]"), "ratio": pd.Series(dtype=float)})


@functools.cache
def confirmed():
    table = pd.read_csv(CONFIRMED_FILE, keep_default_na=False, parse_dates=["date"])
    return table.assign(ratio=1 / table["shares"])


def known_splits(listed, extra):
    """Yahoo's splits, and the confirmed ones that it doesn't have. Both are ratios by day."""
    missing = [day for day in extra.index if not (abs(listed.index - day) <= SAME).any()]
    return pd.concat([listed, extra.loc[missing]]).sort_index()


def _usual(volumes):
    return volumes.rolling(QUIET_DAYS[0], min_periods=QUIET_DAYS[1]).median().shift()


def false_steps(opens, closes, volumes, splits):
    """[(day, ratio)]: from which day on the prices know a split that the ones before it don't. The first price of that day is as many times
    the last close as the split explains. It comes within a week of the split, or on the first day of trading in its year."""
    days = closes.index
    before, quiet = closes.shift(), (volumes < volumes.shift()) | (volumes < _usual(volumes))  # nobody trades while a stock is halted
    new_year = pd.Series(days.year, index=days).diff().gt(0)
    found = {}
    for split, ratio in splits.items():
        if SMALL[0] < ratio < SMALL[1]:
            continue
        there = (abs(days - split) <= NEAR) | (new_year.to_numpy() & (days <= split) & (days > split - YEAR))
        off = np.log(opens[there] / before[there] * ratio).abs().dropna()
        first = days == days[min(days.searchsorted(split), len(days) - 1)]  # the split's own day, or the next one with a trade
        sure = (off <= EXACT) & (quiet | new_year | first)[off.index]
        off = off[sure | ((off <= LOOSE * abs(np.log(ratio))) & quiet[off.index] & (ratio < 1))]
        off = off[[_still(before[day], closes[day], ratio) for day in off.index]]
        if len(off) and off.min() < found.get(off.idxmin(), (9, 0))[0]:
            found[off.idxmin()] = off.min(), ratio
    return sorted((day, ratio) for day, (_, ratio) in found.items())


def unexplained(opens, closes, volumes, steps):
    """The last day of the past year on which a price leapt on few trades for no known reason, or None. Real news brings many more trades."""
    before = closes.shift()
    leaps = (opens >= LEAP * before) & (closes >= LEAP_CLOSE * before) & (volumes < _usual(volumes)) & (closes.index > closes.index[-1] - YEAR)
    left = leaps.index[leaps].difference([day for day, _ in steps])
    return left[-1] if len(left) else None


def shares_since(days, steps):
    """What to multiply a price of each day with, for today's shares."""
    times = pd.Series(1.0, index=days)
    for day, ratio in steps:
        times[days < day] /= ratio
    return times


def adjustment(closes, paid):
    """What to multiply a price of each day with, for a return with everything that was paid later: Yahoo's own way of counting.
    closes and paid are both in today's shares."""
    kept = (1 - paid / closes.shift()).where(paid > 0, 1.0).clip(lower=0)
    return kept[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)


def _mend_one(own, extra):
    """One stock: (its days with a price, the steps, the day of an unexplained leap)."""
    splits = known_splits(own[SPLIT][own[SPLIT] > 0], extra)
    own = own.dropna(subset=PRICES).astype(float)
    # Without a trade on the day, Yahoo can repeat the last price and change that one alone, as for DEFSEC on April 23, 2025
    still = own["Volume"].eq(0) & own["High"].eq(own["Low"])
    near = np.zeros(len(own), dtype=bool)
    for day in splits.index:
        near |= abs(own.index - day) <= NEAR
    own = own[~(still & near)].copy()
    own[SPLIT] = 0.0
    for day, ratio in splits.items():  # nobody may have traded on the day itself, as with Cosmos Health on November 13, 2026
        later = own.index[own.index >= day]
        if len(later):
            own.loc[later[0], SPLIT] = ratio * (own.at[later[0], SPLIT] or 1)
    steps = false_steps(own["Open"], own["Close"], own["Volume"], splits)
    if steps:
        times = shares_since(own.index, steps)
        own[PRICES] = own[PRICES].mul(times, axis=0)
        own["Volume"] = own["Volume"] / times
        # Yahoo gives what was paid in today's shares, and took it from prices that weren't
        paid = own[[name for name in PAID if name in own]].fillna(0).sum(axis=1)
        own["Adj Close"] = own["Close"] * adjustment(own["Close"], paid)
    leap = unexplained(own["Open"], own["Close"], own["Volume"], steps)
    if leap is not None:
        own.loc[own.index < leap, [*PRICES, "Adj Close", "Volume"]] = np.nan
    return own, steps, leap


def mend(raw, dividends=True):
    """(table, steps) from Yahoo's daily table, asked for with auto_adjust=False and actions=True. It has a column per field and stock.
    The prices come out in today's shares, and with dividends also lowered by what was paid since. steps has ticker, date and ratio."""
    raw = raw.copy()
    raw.index = raw.index.tz_localize(None) if raw.index.tz is not None else raw.index
    known, steps = confirmed(), []
    moves = (raw["Open"] / raw["Close"].ffill().shift())
    splits = raw[SPLIT].gt(0).any() if SPLIT in raw else pd.Series(dtype=bool)
    # Yahoo leaves out a column of a stock that it has no answer for
    doubtful = ((moves > 2) | (moves < .75)).any() | moves.columns.isin(splits.index[splits]) | moves.columns.isin(known["ticker"])
    for ticker in doubtful.index[doubtful]:
        own = raw.xs(ticker, axis=1, level=1)
        own = own.assign(**{SPLIT: own[SPLIT].fillna(0) if SPLIT in own else 0.0})
        if own["Close"].count() < 2:
            continue
        extra = known[known["ticker"].eq(ticker)].set_index("date")["ratio"].astype(float)
        own, found, leap = _mend_one(own, extra)
        steps += [(ticker, day, ratio) for day, ratio in found]
        if leap is not None:
            print(f"    {ticker}: prices before {leap:%Y-%m-%d} left out. They leapt and no list of splits says why. Look it up for data/{CONFIRMED_FILE.name}", flush=True)
            steps.append((ticker, leap, np.nan))
        for name in own:
            if (name, ticker) in raw:
                raw[(name, ticker)] = own[name].reindex(raw.index)
    if dividends:
        lower = raw["Adj Close"] / raw["Close"]
        for name in PRICES:
            raw[name] = (raw[name] * lower).reindex(columns=raw[name].columns).to_numpy()
    return raw.drop(columns="Adj Close", level=0), pd.DataFrame(steps, columns=[*NO_STEPS]) if steps else NO_STEPS


def lately(today):
    """The stocks with such a step in the past year."""
    steps = load_steps()
    return sorted(set(steps.loc[steps["date"] > today - YEAR, "ticker"]))


def load_steps():
    return pd.read_csv(STEPS_FILE, keep_default_na=False, na_values={"ratio": [""]}, parse_dates=["date"]) if STEPS_FILE.exists() else NO_STEPS


def save_steps(steps, tickers):
    """Puts what was found for these stocks in the place of their old rows."""
    old = load_steps()
    rows = pd.concat([old[~old["ticker"].isin(tickers)], steps]) if len(old) else steps
    rows.sort_values(["ticker", "date"]).to_csv(STEPS_FILE, index=False, date_format="%Y-%m-%d")


def _still(before, after, ratio):
    """Whether two prices around a step still don't fit. Yahoo can correct them any day, and its longer and shorter bars at different times."""
    return before > 0 and after > 0 and abs(np.log(after / before * ratio)) < abs(np.log(after / before))


def mend_later(closes, steps):
    """What to multiply each price of one stock with. steps are the days and ratios."""
    times = pd.Series(1.0, index=closes.index)
    for day, ratio in steps:
        early = closes.index < day
        if early.any() and not early.all():
            before, after = closes[early].dropna(), closes[~early].dropna()
            if pd.isna(ratio):
                times[early] = np.nan
            elif len(before) and len(after) and _still(before.iloc[-1], after.iloc[0], ratio):
                times[early] /= ratio
    return times
