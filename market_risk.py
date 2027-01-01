"""Signs of trouble in the stock market and the economy: whether each is on, and how often a big fall or a recession followed. No Streamlit and no web requests.

fetch_market_risk.py saves two files. data/risk_months.csv has a row per month since 1962 with every sign and what came after, and
data/risk_today.json the newest figures. The rules were written down before the results were seen: docs/risk-monitor.md.
"""

import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
MONTHS, TODAY = DATA_DIR / "risk_months.csv", DATA_DIR / "risk_today.json"
MARKET, ECONOMY = "market", "economy"
FALL = .20  # of the S&P 500, below the price of the day that is counted from
AVERAGE, ROUGH_DAYS, ROUGH, RUN_UP, RATE_UP, EXTRA_UP = 200, 21, .01, .5, 1, .5
JOBS_UP, LATE_UP, HIGH_PRICES = .5, .25, 4
CLEAR = 1.5  # a sign warned if trouble came at least this many times as often after it, in both halves of its years
FIRST = "1962-01"
# The months after the peak through the low, as the NBER dates them. A new recession has to be added by hand once it is announced
RECESSIONS = (("1970-01", "1970-11"), ("1973-12", "1975-03"), ("1980-02", "1980-07"), ("1981-08", "1982-11"), ("1990-08", "1991-03"), ("2001-04", "2001-11"), ("2008-01", "2009-06"), ("2020-03", "2020-04"))


class Sign(NamedTuple):
    part: str
    name: str
    about: str  # when it is on
    why: str


SIGNS = {
    "trend": Sign(MARKET, "S&P 500 Below Its Average", "The S&P 500 is below its average of the past 200 trading days", "Large falls start with small ones. Most small ones stop there."),
    "rough": Sign(MARKET, "Large Daily Moves", "The S&P 500 moved 1% or more a day on average, up or down, over the past 21 trading days", "Prices jump both ways when investors disagree about what is coming."),
    "lenders": Sign(MARKET, "Companies Pay More to Borrow", "What strong companies pay above the government for 10 years is up half a point or more from its low of the past year", "Lenders ask for more when they fear that they won't be paid back."),
    "runup": Sign(MARKET, "Up 50% in Three Years", "The S&P 500 rose 50% or more in three years", "Many people expect a fall after a long rise."),
    "rates": Sign(MARKET, "Interest Rates Up a Point", "The 10-year government rate rose a full point or more in a year", "Higher rates make loans dear and savings a rival to stocks."),
    "curve": Sign(ECONOMY, "Short Loans Cost More Than Long Ones", "The government pays more to borrow for 1 year than for 10", "Lenders expect rates to fall, as they do when the economy weakens."),
    "jobs": Sign(ECONOMY, "Unemployment Is Rising", "Unemployment, averaged over three months, is up half a point or more from its low of the past year", "People without pay buy less, which costs more jobs."),
    "output": Sign(ECONOMY, "Factories Make Less", "Factories, mines and power plants make less than a year before", "Factories feel falling orders early."),
    "late": Sign(ECONOMY, "More Loans Are Paid Late", "The share of bank loans 30 days or more late is up a quarter point or more in a year", "People and companies that run short of money pay late first."),
    "prices": Sign(ECONOMY, "Inflation of 4% or More", "Consumer prices rose 4% or more in a year", "High inflation often makes the Federal Reserve raise rates."),
}
AFTER = {MARKET: "fall", ECONOMY: "recession"}


def signs_of(part):
    return [key for key, sign in SIGNS.items() if sign.part == part]


# ---------------------------------------------------------------- whether a sign is on

def market_figures(prices, day):
    """The three figures that come from the S&P 500's closes, as they stood on a day."""
    known = prices[:day]
    three = prices[:day - pd.DateOffset(years=3)]
    return {
        "trend": known.iloc[-1] / known.iloc[-AVERAGE:].mean() - 1, "rough": known.iloc[-ROUGH_DAYS - 1:].pct_change().abs().mean(),
        "runup": known.iloc[-1] / three.iloc[-1] - 1,
    }


def above_low(series, last):
    """How far a monthly figure is above its lowest of the 12 months before, None without a full year."""
    known = series[:last].dropna()
    return known.iloc[-1] - known.iloc[-13:-1].min() if len(known) >= 13 else None


def figures(sources, day, newest=False):
    """What each sign measures on a day, None where the figure doesn't go back that far. sources is what fetch_market_risk.py downloads.

    For a past day only what was published by then counts: the month before, and a quarter two months after its end. newest takes the last
    figure of every source instead.
    """
    month = pd.Period(day, "M")
    rates, before = sources["rates"][:day], sources["rates"][:day - pd.DateOffset(years=1)]
    quarter = (month - 2).asfreq("Q") if (month - 2).month % 3 == 0 else (month - 2).asfreq("Q") - 1
    last, made = (month, sources["output"].index[-1]) if newest else (month - 1, month - 1)
    if newest:
        quarter = sources["late"].index[-1]
    output, late, prices = sources["output"], sources["late"], sources["prices"][:last]
    return market_figures(sources["closes"], day) | {
        "curve": rates["y10"].iloc[-1] - rates["y1"].iloc[-1], "rates": rates["y10"].iloc[-1] - before["y10"].iloc[-1] if len(before) else None,
        "lenders": above_low(sources["extra"], last), "jobs": above_low(sources["jobs"].rolling(3).mean(), last), "output": output[made] / output[made - 12] - 1,
        "late": late[quarter] - late[quarter - 4] if quarter - 4 in late.index else None, "prices": prices.iloc[-1],
    }


ON = {
    "trend": lambda value: value < 0, "rough": lambda value: value >= ROUGH, "runup": lambda value: value >= RUN_UP, "rates": lambda value: value >= RATE_UP - 1e-9,
    "lenders": lambda value: value >= EXTRA_UP - 1e-9, "curve": lambda value: value < 0, "jobs": lambda value: value >= JOBS_UP - 1e-9, "output": lambda value: value < 0,
    "late": lambda value: value >= LATE_UP - 1e-9, "prices": lambda value: value >= HIGH_PRICES,
}


def is_on(key, value):
    return None if value is None else bool(ON[key](value))


def since(sources, table, now):
    """The day from which each sign has been as it is now, on or off. For the monthly figures the end of the first month. now holds today's figures."""
    closes, rates = sources["closes"], sources["rates"]
    ago = lambda series: series.asof(series.index - pd.DateOffset(years=1)).to_numpy()  # noqa: E731
    three = closes.asof(closes.index - pd.DateOffset(years=3)).to_numpy()
    daily = {
        "trend": closes / closes.rolling(AVERAGE).mean() - 1, "rough": closes.pct_change().abs().rolling(ROUGH_DAYS).mean(), "runup": closes / three - 1,
        "curve": rates["y10"] - rates["y1"], "rates": rates["y10"] - ago(rates["y10"]),
    }
    found = {}
    for key in SIGNS:
        states = ON[key](daily[key].dropna()) if key in daily else table.set_index("day")[key].dropna().eq(1)
        if bool(states.iloc[-1]) != is_on(key, now[key]):  # new with the last figure
            found[key] = closes.index[-1]
            continue
        other = states[states.ne(states.iloc[-1])]
        found[key] = states.index[0] if other.empty else states.index[states.index > other.index[-1]][0]
    return found


# ---------------------------------------------------------------- what came after

def recession_months():
    return {month for first, last in RECESSIONS for month in pd.period_range(first, last, freq="M")}


def months(sources):
    """A row for the last trading day of every full month: each sign (1 or 0, empty where unknown), and whether a fall and a recession came within a year (empty while the year isn't over)."""
    closes, bad = sources["closes"], recession_months()
    days = closes[FIRST:].groupby(closes[FIRST:].index.to_period("M")).tail(1).index
    newest, rows = closes.index[-1], []
    for day in days:
        month, end = day.to_period("M"), day + pd.DateOffset(months=12)
        if month == newest.to_period("M") and (newest + pd.offsets.BDay(1)).to_period("M") == month:
            continue  # it isn't over
        found = {key: is_on(key, value) for key, value in figures(sources, day).items()}
        after, done = closes[day:end], newest >= end
        rows.append({
            "day": day, **{key: None if found[key] is None else int(found[key]) for key in SIGNS}, "fall": int(after.min() <= closes[day] * (1 - FALL)) if done else None,
            "recession": int(any(month + n in bad for n in range(1, 13))) if done else None, "change": round(after.iloc[-1] / closes[day] - 1, 4) if done else None,
        })
    return pd.DataFrame(rows).astype({name: "Int64" for name in (*SIGNS, "fall", "recession")})


def falls(closes, least=FALL, since="1962"):
    """Every fall of the S&P 500 from a record close, at least this deep: (day of the high, day of the low, depth, day it was back or None)."""
    found, high, low = [], closes.index[0], None
    for day, price in closes.items():
        if price >= closes[high]:
            if low is not None and closes[low] <= closes[high] * (1 - least):
                found.append((high, low, closes[low] / closes[high] - 1, day))
            high, low = day, None
        elif low is None or price < closes[low]:
            low = day
    if low is not None and closes[low] <= closes[high] * (1 - least):
        found.append((high, low, closes[low] / closes[high] - 1, None))
    return [fall for fall in found if fall[1] >= pd.Timestamp(since)]


# ---------------------------------------------------------------- the counts

class Rate(NamedTuple):
    on: int  # months with the sign
    after: float  # share of them followed by trouble within a year
    off: int
    without: float
    first: int  # year
    warned: bool  # whether it passes the test of CLEAR
    halves: tuple  # (first year, share with the sign, share without it) of both halves of its years


def _shares(rows, key, outcome):
    on, off = rows[rows[key].eq(1)], rows[rows[key].eq(0)]
    return len(on), float(on[outcome].mean()) if len(on) else np.nan, len(off), float(off[outcome].mean()) if len(off) else np.nan


def rate(table, key, outcome=None):
    outcome = outcome or AFTER[SIGNS[key].part]
    rows = table.dropna(subset=[key, outcome])
    half = len(rows) // 2
    halves = tuple((part["day"].iloc[0].year, *_shares(part, key, outcome)[1::2]) for part in (rows[:half], rows[half:]))
    return Rate(*_shares(rows, key, outcome), rows["day"].iloc[0].year, all(after >= CLEAR * without for _, after, without in halves), halves)


def together(table, keys, outcome):
    """How often trouble came by how many of the signs were on, from the first month that has them all: ({number: (months, share)}, year)."""
    rows = table.dropna(subset=[*keys, outcome])
    count = rows[list(keys)].sum(axis=1)
    most = int(count.max())
    while most > 1 and (count >= most).sum() < 24:  # too few months to stand alone
        most -= 1
    groups = {number: rows[count.eq(number) if number < most else count.ge(number)] for number in range(most + 1)}
    return {number: (len(own), float(own[outcome].mean())) for number, own in groups.items()}, rows["day"].iloc[0].year


def runs(table, key):
    """The stretches of months in which a sign was on: [(first month, last month)]."""
    on, found = [day.to_period("M") for day in table.loc[table[key].eq(1), "day"]], []
    for month in on:
        if found and month == found[-1][1] + 1:
            found[-1][1] = month
        else:
            found.append([month, month])
    return [tuple(run) for run in found]


def read():
    """(the months, today's figures), or (None, None) before the first download."""
    if not (MONTHS.exists() and TODAY.exists()):
        return None, None
    return pd.read_csv(MONTHS, parse_dates=["day"], dtype={name: "Int64" for name in (*SIGNS, "fall", "recession")}), json.loads(TODAY.read_text())
