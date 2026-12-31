"""What the moving part of Home shows: the main indexes, or their futures before the open, and which stories are new.

Pure logic: no Streamlit, no network and no file access. home_today_view.py draws it. It shows what is newest at any hour and
never writes a text for a time of day.
"""

from typing import NamedTuple

import pandas as pd

import countries
import market_today as market
import us_holidays

STEP = 5  # minutes between two points of a line in a snapshot
ROWS = {  # the indexes that people quote
    "us": {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^DJI": "Dow 30"},
    "in": {"^NSEI": "Nifty 50", "^BSESN": "Sensex"},
}
LARGE = {"us": 25e9, "in": 1e12}  # in the country's currency. 1e12 rupees are 1 lakh crore
EARLY_LASTS = pd.Timedelta(minutes=45)  # futures older than this are left out


class Row(NamedTuple):
    symbol: str
    name: str
    note: str  # under the name, or ""
    price: float
    change: float
    points: float
    line: list  # [(minutes since the line starts, price)], or [] without one
    before: float  # the close that the change is measured from
    started: int  # when the line starts, in seconds since 1970
    length: float  # minutes from there to the end of the drawing


def opens_on(day, country):
    return pd.Timestamp.combine(pd.Timestamp(day).date(), country.opens).tz_localize(country.zone)


def trades_on(day, country):
    """countries.trades_on, with New York's holidays."""
    return us_holidays.trades_on(pd.Timestamp(day)) if country is countries.US else countries.trades_on(day, country)


def early_of(snapshot, now):
    """The futures, as long as the market hasn't opened yet and they are new."""
    early, country = snapshot.get("early"), market.country_of(snapshot)
    if not early:
        return None
    local, age = countries.local(now, country), pd.Timestamp(now) - pd.Timestamp(early["taken"])
    return early if trades_on(local.date(), country) and local.time() < country.opens and age < EARLY_LASTS else None


def _row(symbol, name, note, quote, closes, started, length):
    minute = min(max((quote["time"] - started) / 60, 0), length)
    line = [(at * STEP, value) for at, value in enumerate(closes) if at * STEP < minute]
    points = quote["points"] or 0
    return Row(symbol, name, note, quote["price"], quote["change"], points, [*line, (round(minute, 1), quote["price"])] if line else [], round(quote["price"] - points, 2), int(started), length)


def rows_of(snapshot, now):
    """The indexes with their day so far. Before the open these are the futures, since the evening before."""
    country, early = market.country_of(snapshot), early_of(snapshot, now)
    if early:
        opened = opens_on(countries.local(now, country), country).timestamp()
        return [_row(one["symbol"], one["name"], "Futures", one, one["line"], one["started"] or opened, max((opened - (one["started"] or opened)) / 60, 1)) for one in early["futures"]]
    lines = {one["symbol"]: one["line"] for one in snapshot["indexes"]} | snapshot.get("lines", {})
    opened, length = opens_on(market.session_date(snapshot), country).timestamp(), (country.closes.hour - country.opens.hour) * 60 + country.closes.minute - country.opens.minute
    board = snapshot.get("board") or {}
    return [_row(symbol, name, "", board[symbol], lines.get(symbol) or [], opened, length) for symbol, name in ROWS[country.code].items() if board.get(symbol) and board[symbol].get("time")]


def candle_minutes(length):
    """Half an hour a candle on a trading day, so that each can still be seen in a small drawing, and an hour for the long night of the futures."""
    return 30 if length <= 400 else 60


def candles(line, minutes):
    """[(minute it starts, open, high, low, close)] of a line. Each one starts at the last price before it. fast_site/prices.js has the same."""
    found = {}
    for minute, price in line:
        found.setdefault(min(minute, line[-1][0]) // minutes, []).append(price)
    out, before = [], line[0][1] if line else None
    for place, prices in sorted(found.items()):
        out.append((place * minutes, before, max(before, *prices), min(before, *prices), prices[-1]))
        before = prices[-1]
    return out


def next_open(now, country):
    local = countries.local(now, country)
    day = local.normalize().tz_localize(None)
    if local.time() >= country.opens:
        day += pd.Timedelta(days=1)
    while not trades_on(day, country):
        day += pd.Timedelta(days=1)
    return opens_on(day, country)


SETTLED = pd.Timedelta(hours=4)  # after the close, by which the files of the day are in


def day_after(moment, country):
    """The trading day that something belongs to: its own, or the next one when it came after the close or on a day without trading."""
    then = countries.local(pd.Timestamp(moment, unit="s", tz="UTC"), country)
    day = then.normalize().tz_localize(None) + pd.Timedelta(days=int(then.time() >= country.closes))
    while not trades_on(day, country):
        day += pd.Timedelta(days=1)
    return day


def fresh_until(added, by, country):
    """When a story stops being new, in seconds since 1970: a day after it came in, or after a weekend or a holiday at the same time on
    the next trading day. The ones by the closing prices stay until the next day's are in."""
    until = countries.local(pd.Timestamp(added, unit="s", tz="UTC"), country) + pd.DateOffset(days=1)
    while not trades_on(until.normalize().tz_localize(None), country):
        until += pd.DateOffset(days=1)
    return int((until + (SETTLED if by == "close" else pd.Timedelta(0))).timestamp())


def large(table, code):
    return table[table["marketCap"].ge(LARGE[code]) & table["change"].notna()]
