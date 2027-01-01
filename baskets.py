"""What a ready-made basket is worth knowing by: how much it trades, which checks it failed and how it did from any month on. No Streamlit
and no network. The tests behind it are in strategy_test.py, and strategy_update.py has what changed last."""

from typing import NamedTuple

import pandas as pd

import backtest_engine as backtest

MANY_WARNINGS = 2  # from here on a loss followed clearly more often


def replaced(picks):
    """Stocks swapped for others in a year, on average. Each is two trades. Evening out the parts every quarter comes on top."""
    days = sorted(picks)
    if len(days) < 2:
        return None
    return 4 * sum(len(set(picks[now]) - set(picks[before])) for before, now in zip(days, days[1:])) / (len(days) - 1)


class Started(NamedTuple):
    ahead: dict  # the share of starting months from which it was ahead of the market, by years held
    worst: float  # its lowest return over 12 months
    counts: dict  # {years: (starts that ended ahead, all of them)}
    worsts: dict  # {years: its lowest return over that time}


def started(values, name, years=(1, 3, 5)):
    """How it did for those who began at the end of each month."""
    monthly = values[[name, backtest.BENCHMARK]].resample("ME").last()
    monthly = monthly[monthly.index <= values.index[-1]]  # the month that isn't over
    growth = {number: (monthly / monthly.shift(12 * number)).dropna() for number in {1, *years}}
    won = {number: growth[number][name] > growth[number][backtest.BENCHMARK] for number in years}
    return Started({number: float(won[number].mean()) for number in years}, float(growth[1][name].min() - 1),
                   {number: (int(won[number].sum()), len(won[number])) for number in years}, {number: float(growth[number][name].min() - 1) for number in years})


class Fall(NamedTuple):
    share: float  # below zero
    top: pd.Timestamp
    bottom: pd.Timestamp
    back: pd.Timestamp | None  # when it was as high again, if it was


def deepest_fall(values):
    """The largest loss from a high point, and how long it took to get back."""
    below = values / values.cummax() - 1
    bottom = below.idxmin()
    top = values.loc[:bottom].idxmax()
    later = values.loc[bottom:]
    again = later.index[later >= values[top]]
    return Fall(float(below[bottom]), top, bottom, again[0] if len(again) else None)


def largest_part(kinds):
    """(kind, its stocks) for the kind of company the basket holds most of."""
    kinds = kinds.dropna()
    if kinds.empty:
        return None
    kind = kinds.value_counts().sort_index().idxmax()
    return kind, list(kinds.index[kinds == kind])


def most_shared(name, picks):
    """(how many, with which) of the stocks that a strategy holds now are also in the one it shares most with. picks maps each strategy to its {day: tickers}."""
    own = set(picks[name][max(picks[name])])
    return max((len(own & set(days[max(days)])), other) for other, days in picks.items() if other != name)


def shares(amount, count, price):
    """How many shares an equal part of the amount is."""
    return amount / count / price if price and pd.notna(price) else None
