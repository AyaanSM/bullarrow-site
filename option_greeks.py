"""How an option's price reacts to the share, to time and to nerves. No Streamlit, no network, no file access.

    estimate(kind, share, strike, days, price, rate, payout)   the four numbers, or nothing if the price can't be right
    rate_for(rates, days)                                      what a loan of that length to the US government pays

They come from the Black-Scholes formula with the share's dividends. Implied volatility is the yearly swing that makes the formula's
price equal the price paid. The chance to use an option before its last day is left out: it is worth next to nothing for the contracts
we list, none of which is far in the money.
"""

import math
from typing import NamedTuple

CALL = "Call"
LEAST, MOST = .01, 5.0  # yearly swings that are looked at
YEAR = 365


class Greeks(NamedTuple):
    swing: float  # implied volatility, .6 for 60% a year
    delta: float  # change of the option's price if the share gains $1
    theta: float  # with each day that passes
    vega: float  # if implied volatility gains one point, such as from 60% to 61%


def _odds(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def _steps(share, strike, years, rate, payout, swing):
    first = (math.log(share / strike) + (rate - payout + swing ** 2 / 2) * years) / (swing * math.sqrt(years))
    return first, first - swing * math.sqrt(years)


def value(kind, share, strike, years, rate, payout, swing):
    first, second = _steps(share, strike, years, rate, payout, swing)
    side = 1 if kind == CALL else -1
    return side * (share * math.exp(-payout * years) * _odds(side * first) - strike * math.exp(-rate * years) * _odds(side * second))


def estimate(kind, share, strike, days, price, rate, payout=0.0):
    if not (share > 0 and strike > 0 and days > 0 and price > 0) or not math.isfinite(rate + payout):
        return None
    years, side = days / YEAR, 1 if kind == CALL else -1
    worth = lambda swing: value(kind, share, strike, years, rate, payout, swing)
    low, high = LEAST, MOST
    if not worth(low) < price < worth(high):  # an old last price, or one below what the option is worth at once
        return None
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if worth(middle) < price else (low, middle)
    first, second = _steps(share, strike, years, rate, payout, high)
    now, later = share * math.exp(-payout * years), strike * math.exp(-rate * years)
    bell = math.exp(-first ** 2 / 2) / math.sqrt(2 * math.pi)
    theta = -now * bell * high / (2 * math.sqrt(years)) + side * (payout * now * _odds(side * first) - rate * later * _odds(side * second))
    return Greeks(high, side * math.exp(-payout * years) * _odds(side * first), theta / YEAR, now * bell * math.sqrt(years) / 100)


def rate_for(rates, days):
    """rates has years and percent, shortest first. Between two lengths it lies between their rates."""
    years, rates = days / YEAR, sorted((float(length), percent) for length, percent in rates.items())
    if not rates:
        return math.nan
    for (short, less), (long, more) in zip(rates, rates[1:]):
        if short <= years <= long:
            return math.log1p((less + (more - less) * (years - short) / (long - short)) / 100)
    return math.log1p((rates[0] if years < rates[0][0] else rates[-1])[1] / 100)
