"""What a strategy changed when it last picked its stocks, and how those have done since. No Streamlit and no network.

The strategies pick again after the last trading day of every quarter, and buy at the close of the day after (backtest_engine.py).
So the time since is measured from that close, with the same amount in each stock, before trading costs.
"""

from typing import NamedTuple

import pandas as pd

import us_holidays

NEW_YORK = "America/New_York"
CLOSE = 16  # the hour there at which trading ends


class Update(NamedTuple):
    day: pd.Timestamp  # the last day of the quarter, when it picked
    until: pd.Timestamp  # the newest close
    added: pd.Series  # the change of each stock since then, by ticker
    dropped: pd.Series
    held: pd.Series  # of all it owns now, best first. Stocks without prices are left out
    change: float
    market: float


def last_update(picks, prices, market):
    """The newest of a strategy's picks. None without an earlier one to compare with. Until the second close after it, the changes are unknown.

    picks maps each day to its tickers. prices has a column for each ticker, and market is a series of the S&P 500.
    """
    if len(picks) < 2:
        return None
    before, day = sorted(picks)[-2:]
    known = [ticker for ticker in dict.fromkeys([*picks[before], *picks[day]]) if ticker in prices]
    since, own = prices[known].loc[lambda table: table.index > day], market[market.index > day].dropna()
    if len(since) < 2 or len(own) < 2:  # nothing has happened since, so only the names are known
        unknown = lambda now, then: pd.Series(float("nan"), [ticker for ticker in picks[now] if ticker not in picks[then]], dtype=float)
        return Update(day, day, unknown(day, before), unknown(before, day), pd.Series(dtype=float), float("nan"), float("nan"))
    since = since.ffill()  # a company that was bought keeps its last price
    changes = (since.iloc[-1] / since.iloc[0] - 1).dropna()
    of = lambda tickers: changes.reindex(tickers)
    held = of(picks[day]).dropna().sort_values(ascending=False)
    if held.empty:
        return None
    return Update(
        day, since.index[-1], of([ticker for ticker in picks[day] if ticker not in picks[before]]), of([ticker for ticker in picks[before] if ticker not in picks[day]]),
        held, held.mean(), own.iloc[-1] / own.iloc[0] - 1,
    )



class Trade(NamedTuple):
    picked: pd.Timestamp  # the last trading day of a quarter, after whose close the lists are made
    day: pd.Timestamp  # the next trading day, at whose close the strategies buy and sell


def next_day(day):
    """The first trading day after a day."""
    day = pd.Timestamp(day).normalize() + pd.Timedelta(days=1)
    while not us_holidays.trades_on(day):
        day += pd.Timedelta(days=1)
    return day


def next_trades(now, count=4):
    """The next times that the strategies trade. now has a time zone. A day counts until its close."""
    now = now.tz_convert(NEW_YORK).tz_localize(None)
    quarter, found = now.to_period("Q") - 1, []
    while len(found) < count:
        picked = quarter.end_time.normalize()
        while not us_holidays.trades_on(picked):
            picked -= pd.Timedelta(days=1)
        if now < (day := next_day(picked)) + pd.Timedelta(hours=CLOSE):
            found.append(Trade(picked, day))
        quarter += 1
    return found
