"""What each market did over a day, a month and a year, from the daily bars behind the charts."""

from typing import NamedTuple

import pandas as pd
import streamlit as st

import countries
import tool_data as data

LONGEST = 2600  # days of prices, a little over ten years
YEARS_SHOWN = 5  # below a chart
STALE = pd.Timedelta(days=12)  # a market without a close for this long has no recent change to show


def measure(closes, last_day):
    """The last close and the changes up to it, or None. closes has a price per day, and last_day is the newest day of any market."""
    closes = closes.dropna()
    if len(closes) < 2 or closes.index[-1] < last_day - STALE:
        return None
    last, end = closes.iloc[-1], closes.index[-1]

    def since(day):
        before = closes[closes.index <= day]
        # The close has to be from around that day, or the change would cover a longer time than it says
        return float(last / before.iloc[-1] - 1) if len(before) and before.index[-1] >= day - STALE else None

    return {
        "until": end, "price": float(last), "day": float(last / closes.iloc[-2] - 1), "week": since(end - pd.DateOffset(weeks=1)), "month": since(end - pd.DateOffset(months=1)), "quarter": since(end - pd.DateOffset(months=3)),
        "year_to_date": since(pd.Timestamp(end.year - 1, 12, 31)), "year": since(end - pd.DateOffset(years=1)),
    }


def yearly(closes, years):
    """The change a year over several years, or None for a market that is younger."""
    day = closes.index[-1] - pd.DateOffset(years=years)
    before = closes[closes.index <= day]
    return float((closes.iloc[-1] / before.iloc[-1]) ** (1 / years) - 1) if len(before) and before.index[-1] >= day - STALE else None


def changes(symbol):
    """Changes up to the last close, or None for a market without recent prices. Funds count the payouts they made."""
    return _changes(symbol, data.bars_version())


@st.cache_data(show_spinner=False, ttl="30m", max_entries=400)
def _changes(symbol, version):
    bars, market = data.load_bars(symbol), data.load_bars(countries.US.benchmark)
    return measure(bars["close"].iloc[-400:], market.index[-1]) if len(bars) and len(market) else None


class Past(NamedTuple):
    """What one market did over the past years, for below its chart."""
    below_high: float  # the last close against the highest price of a year
    since: int  # the year that the figures below start in
    highest: tuple  # (price, day)
    lowest: tuple
    deepest: float  # the largest fall from a high to a later low
    fell: tuple  # (day of that high, day of that low)
    years: list  # [(year, its change)], the newest last. An interest rate's are in points


def past(symbol, points=False):
    """Past of the last YEARS_SHOWN years, or None for a market without enough prices."""
    return _past(symbol, points, data.bars_version())


@st.cache_data(show_spinner=False, ttl="30m", max_entries=400)
def _past(symbol, points, version):
    bars = data.load_bars(symbol)
    return past_of(bars, points) if len(bars) else None


def past_of(bars, points=False):
    bars = bars[["close", "high", "low"]].dropna(subset="close")
    if len(bars) < 250:
        return None
    end = bars.index[-1]
    year = bars[bars.index > end - pd.DateOffset(years=1)]
    shown = bars[bars.index > end - pd.DateOffset(years=YEARS_SHOWN)]
    closes = shown["close"]
    fall = closes / closes.cummax() - 1
    low = fall.idxmin()
    high = closes[:low].idxmax()
    ends = bars["close"].groupby(bars.index.year).last()
    whole = [now for now in ends.index[1:]][-YEARS_SHOWN:]
    change = lambda now: float(ends[now] - ends[now - 1]) if points else float(ends[now] / ends[now - 1] - 1)
    return Past(
        float(bars["close"].iloc[-1] / year["high"].max() - 1), shown.index[0].year, (float(shown["high"].max()), shown["high"].idxmax()), (float(shown["low"].min()), shown["low"].idxmin()),
        float(fall.min()), (high, low), [(int(now), change(now)) for now in whole if now - 1 in ends.index])


def key_figures(bars, now=None, day=None):
    """What an index's row shows, all up to its newest price: the day's low and high, how far the price is below the highest one of a
    year, and the changes over longer times. bars has a row per day, and now is the price of the snapshot, from that day. None without past prices."""
    bars = bars[["close", "high", "low"]].dropna(subset="close").iloc[-LONGEST:].copy() if len(bars) else bars
    if len(bars) and now and day >= bars.index[-1]:
        price = now["price"]
        bars.loc[day] = {"close": price, "high": max(now.get("dayHigh") or price, price), "low": min(now.get("dayLow") or price, price)}
    past = measure(bars["close"], bars.index[-1]) if len(bars) else None
    if not past:
        return None
    high = bars["high"][bars.index > bars.index[-1] - pd.DateOffset(years=1)].max()
    longer = {f"years{years}": yearly(bars["close"], years) for years in (3, 5, 10)}
    return past | longer | {"until": bars.index[-1], "low": float(bars["low"].iloc[-1]), "high": float(bars["high"].iloc[-1]), "below_high": float(past["price"] / high - 1)}


def against(first, second, years=3):
    """How a first fund grew compared with a second one, starting at 1."""
    return _against(first, second, years, data.bars_version())


@st.cache_data(show_spinner=False, ttl="30m", max_entries=20)
def _against(first, second, years, version):
    both = pd.concat([data.load_bars(first).get("close"), data.load_bars(second).get("close")], axis=1, keys=["first", "second"]).dropna()
    both = both[both.index >= both.index[-1] - pd.DateOffset(years=years)] if len(both) else both
    return (both["first"] / both["second"]) / (both["first"] / both["second"]).iloc[0] if len(both) else pd.Series(dtype=float)
