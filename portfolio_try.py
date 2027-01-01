"""What one more stock would have changed in a portfolio's risk over the past year. No Streamlit and no network.

The visitor names the stock and its share. Nothing here picks a stock, ranks one or says whether to buy it. The share comes out of all other
holdings evenly, both mixes are measured over the same days, and returns are left out on purpose: a year's gain says little about the next.
"""

from typing import NamedTuple

import pandas as pd

import portfolio_engine as xray

WORST = 8  # of the portfolio's worst days
SAME = .0005  # a smaller difference in the yearly swing isn't one


class Mix(NamedTuple):
    swing: float  # how far a year's return usually strays, one standard deviation
    fall: float  # the deepest fall from a high, below zero
    sector: tuple | None  # (name, share) of the largest one


class Tried(NamedTuple):
    now: Mix
    then: Mix
    share: float  # of the money, with what was held before
    added: float  # of the money, by this try
    held: float  # of the money, before the try
    days: pd.DataFrame  # the portfolio's worst days: its return and the stock's
    path: pd.DataFrame  # every day, how far each mix stood below its high


def with_added(weights, ticker, share):
    """The mix after share of the money moves into ticker, evenly out of every other holding. None if the others don't hold that much."""
    before = weights / weights.sum()
    others = before.drop(ticker, errors="ignore")
    if others.sum() < share:
        return None
    after = others * (1 - share / others.sum())
    after[ticker] = before.get(ticker, 0) + share
    return after[after > 0]


def below_high(daily):
    """How far the money stood below its highest point so far, each day. The start counts as one."""
    worth = (1 + daily).cumprod()
    return worth / worth.cummax().clip(lower=1) - 1


def _largest(table):
    table = table[table > 0]
    return (table.idxmax(), float(table.max())) if len(table) else None


def _mix(weights, returns, sectors, funds):
    risk = xray.measure_risk(weights, returns)
    inside = xray.sector_exposure(weights / weights.sum(), sectors, funds)
    inside = inside[[name for name in inside.index if name not in xray.OUTSIDE_SECTORS and name != "Unknown"]]
    return Mix(float(risk["volatility"]), float(below_high(risk["daily"]).min()), _largest(inside)), risk


def measure(weights, ticker, share, prices, sectors, funds):
    """The mix now and with the stock, or None if either has too few prices.

    weights are what the holdings are worth, prices the daily closes of them and the stock, sectors maps a stock to its sector."""
    weights = weights[weights > 0]
    returns = xray.aligned_returns(prices, list(dict.fromkeys([*weights.index, ticker])))
    held = [name for name in weights.index if name in returns]
    if ticker not in returns or not held or len(returns) < xray.MIN_HISTORY:
        return None
    sectors = {name: sectors.get(name, xray.NO_SECTOR) for name in [*weights.index, ticker]}
    now, risk = _mix(weights[held], returns[held], sectors, funds)
    after = with_added(weights[held], ticker, share)
    if after is None:
        return None
    then, risk_then = _mix(after, returns[after.index], sectors, funds)
    worst = risk["daily"].nsmallest(WORST).index.sort_values()
    return Tried(now, then, float(after[ticker]), share, float((weights[held] / weights[held].sum()).get(ticker, 0)),
                 pd.DataFrame({"mine": risk["daily"][worst], "its": returns.loc[worst, ticker]}), pd.DataFrame({"now": below_high(risk["daily"]), "then": below_high(risk_then["daily"])}))
