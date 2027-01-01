"""Which stocks usually do better or worse than their market's index on days when something else makes a big move, such as oil or bitcoin.
No Streamlit, no network and no file access. fetch_reactions.py runs this once a day for the USA and fetch_india.py for India, and what_moves_view.py shows it.

How a list is made: the days of the past five years on which the something moved at least as much as its limit are split at a year
ago. The ten stocks whose lead over the index was steadiest before that (its average divided by its error) are the list, and the
past year shows whether the list went on being right. A list that was right less than HELD of the time isn't shown.

Limits: today's companies are used for past days, so those that failed or were bought are missing. A lead on the same day can't be
earned by somebody who learns of the move later.

Oil, gold, copper, the dollar and bitcoin are measured with funds that follow them, because those close at the same time as stocks.
Bitcoin's own day ends hours after the stock market, and the price of a commodity jumps when one month's contract follows another.
A day counts only if the thing itself moved the same way too, since a payout that isn't recorded yet makes a fund seem to fall.

India's stocks close before New York opens. So what happened there counts for the next Indian trading day, see night_before().
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

YEARS = 5
LISTED = 10  # stocks that are chosen, and that the past year is checked with
HELD = .6  # share of cases in the past year in which a list must have been right
FEWEST_DAYS, FEWEST_LATER = 12, 5  # before a year ago, and since
KNOWN = .8  # share of those days for which a stock needs a price
AGREES = .5


class Event(NamedTuple):
    symbol: str
    limit: float  # the smallest move that counts, as a share, or in points for an interest rate. Below zero for a fall
    label: str  # on its button
    said: str  # of the last one, before its size
    what: str  # which days count
    points: bool = False
    follows: str = ""  # what a fund follows. It must have moved the same way, at least AGREES of the limit
    night: bool = False  # whether it trades in New York, and counts for India's next trading day


EVENTS = {
    "oil_up": Event("USO", .04, "Oil Jumps", "Oil Jumped", "an oil fund rose 4% or more", follows="CL=F"),
    "oil_down": Event("USO", -.04, "Oil Falls", "Oil Fell", "an oil fund fell 4% or more", follows="CL=F"),
    "rates_up": Event("^TNX", .10, "Rates Jump", "The 10-Year Rate Jumped", "the US 10-year interest rate rose 0.10 points or more", True),
    "rates_down": Event("^TNX", -.10, "Rates Fall", "The 10-Year Rate Fell", "the US 10-year interest rate fell 0.10 points or more", True),
    "market_down": Event("SPY", -.015, "Stocks Fall", "The S&P 500 Fell", "the S&P 500 fell 1.5% or more"),
    "fear_up": Event("^VIX", .20, "Fear Jumps", "The Fear Gauge Jumped", "the fear gauge (VIX) rose 20% or more"),
    "bitcoin_up": Event("BITO", .06, "Bitcoin Jumps", "Bitcoin Jumped", "a bitcoin fund rose 6% or more", follows="BTC-USD"),
    "bitcoin_down": Event("BITO", -.06, "Bitcoin Falls", "Bitcoin Fell", "a bitcoin fund fell 6% or more", follows="BTC-USD"),
    "gold_up": Event("GLD", .02, "Gold Jumps", "Gold Jumped", "a gold fund rose 2% or more", follows="GC=F"),
    "copper_up": Event("CPER", .025, "Copper Jumps", "Copper Jumped", "a copper fund rose 2.5% or more", follows="HG=F"),
    "dollar_up": Event("UUP", .007, "Dollar Jumps", "The Dollar Jumped", "a US dollar fund rose 0.7% or more", follows="DX-Y.NYB"),
    "china_up": Event("MCHI", .03, "China Stocks Jump", "Chinese Stocks Jumped", "a fund of Chinese stocks rose 3% or more"),
    "taiwan_down": Event("EWT", -.025, "Taiwan Stocks Fall", "Taiwanese Stocks Fell", "a fund of Taiwanese stocks fell 2.5% or more"),
}
INDIAN_EVENTS = {
    "market_down": Event("^NSEI", -.015, "Stocks Fall", "The Nifty 50 Fell", "the Nifty 50 fell 1.5% or more"),
    "market_up": Event("^NSEI", .015, "Stocks Jump", "The Nifty 50 Jumped", "the Nifty 50 rose 1.5% or more"),
    "fear_up": Event("^INDIAVIX", .10, "Fear Jumps", "The Fear Gauge Jumped", "India's fear gauge (VIX) rose 10% or more"),
    "gold_up": Event("GOLDBEES.NS", .015, "Gold Jumps", "Gold Jumped", "a fund of gold in rupees rose 1.5% or more"),
    "gold_down": Event("GOLDBEES.NS", -.015, "Gold Falls", "Gold Fell", "a fund of gold in rupees fell 1.5% or more"),
    "dollar_up": Event("INR=X", .005, "Dollar Jumps", "The Dollar Jumped", "the dollar rose 0.5% or more against the rupee"),
    "us_down": Event("SPY", -.015, "US Stocks Fall", "US Stocks Fell", "the S&P 500 had fallen 1.5% or more the night before", night=True),
    "us_up": Event("SPY", .015, "US Stocks Jump", "US Stocks Jumped", "the S&P 500 had risen 1.5% or more the night before", night=True),
    "oil_up": Event("USO", .04, "Oil Jumps", "Oil Jumped", "an oil fund in New York had risen 4% or more the night before", follows="CL=F", night=True),
    "oil_down": Event("USO", -.04, "Oil Falls", "Oil Fell", "an oil fund in New York had fallen 4% or more the night before", follows="CL=F", night=True),
    "copper_up": Event("CPER", .025, "Copper Jumps", "Copper Jumped", "a copper fund in New York had risen 2.5% or more the night before", follows="HG=F", night=True),
    "copper_down": Event("CPER", -.025, "Copper Falls", "Copper Fell", "a copper fund in New York had fallen 2.5% or more the night before", follows="HG=F", night=True),
}


class Place(NamedTuple):
    """A country's market, and what is measured there."""
    events: dict
    market: str  # what a stock's lead is measured against, which also says which days are trading days
    index: str  # what the page calls it
    from_size: float  # in the country's money. A smaller company jumps on its own news too often


US = Place(EVENTS, "SPY", "S&P 500", 5e9)
INDIA = Place(INDIAN_EVENTS, "^NSEI", "Nifty 50", 2e11)


# What follows each thing during the day, and what the page calls it. The funds of EVENTS close with the stocks but aren't in the snapshots
NOW = {
    "USO": ("CL=F", "Oil"), "GLD": ("GC=F", "Gold"), "CPER": ("HG=F", "Copper"), "UUP": ("DX-Y.NYB", "Dollar"), "BITO": ("BTC-USD", "Bitcoin"), "^TNX": ("^TNX", "Rates"), "SPY": ("^GSPC", "S&P 500"),
    "^VIX": ("^VIX", "Fear Gauge"), "MCHI": ("MCHI", "China Stocks"), "EWT": ("EWT", "Taiwan Stocks"), "^NSEI": ("^NSEI", "Nifty 50"), "^INDIAVIX": ("^INDIAVIX", "Fear Gauge"), "GOLDBEES.NS": ("GOLDBEES.NS", "Gold"), "INR=X": ("INR=X", "Dollar"),
}


class Moving(NamedTuple):
    name: str
    move: float  # as a share, or in points for an interest rate
    points: bool
    key: str  # the event that it is on its way to, or "" where a move that way is none
    part: float  # of the way there. From 1 it is a big move


def moving(board, events, since):
    """What each thing does today, the nearest to a big move first. Quotes from before since, in seconds, are left out."""
    found = {}
    for key, event in events.items():
        symbol, name = NOW.get(event.symbol, (None, ""))
        quote = board.get(symbol) or {}
        move = quote.get("points" if event.points else "change")
        if event.night or move is None or (quote.get("time") or 0) < since:
            continue
        part = max(move / event.limit, 0)
        if name not in found or part > found[name].part:
            found[name] = Moving(name, move, event.points, key if part else "", part)
    return sorted(found.values(), key=lambda one: -one.part)


def night_before(closes, days):
    """New York's closes as they were known on the morning of each Indian trading day: the last ones of an earlier date."""
    known = closes.sort_index().ffill()
    places = known.index.searchsorted(days, side="left") - 1
    return known.iloc[places.clip(0)].set_axis(days)[places >= 0].reindex(days)


def daily_moves(closes, points=(), market=US.market):
    """Changes from one trading day of the country's market to the next. closes has a day per row and a symbol per column."""
    days = closes.index[closes[market].notna()]
    filled = closes.loc[days].ffill(limit=3)
    moves = filled.pct_change(fill_method=None)
    for symbol in filled.columns.intersection(points):
        moves[symbol] = filled[symbol].diff()
    return moves


def happened(moves, event):
    """The days that count for an event."""
    move = moves[event.symbol]
    way = 1 if event.limit > 0 else -1
    counts = move * way >= event.limit * way
    if event.follows:
        counts &= moves[event.follows] * way >= event.limit * way * AGREES
    return move.index[counts]


def right(leads, way):
    """How often the stocks of a list led (way 1) or lagged (way -1), over all of their days."""
    known = leads.notna().sum().sum()
    return float((leads * way > 0).sum().sum() / known) if known else None


def one_event(moves, event, sizes, place=US):
    """What one event did, or None if there were too few such days or no list went on being right."""
    end = moves.index[-1]
    since, year_ago = end - pd.DateOffset(years=YEARS), end - pd.DateOffset(years=1)
    days = happened(moves[moves.index > since], event)
    before, later = days[days <= year_ago], days[days > year_ago]
    if len(before) < FEWEST_DAYS or len(later) < FEWEST_LATER:
        return None
    large = [ticker for ticker in sizes.index[sizes >= place.from_size] if ticker in moves and ticker != place.market]
    leads = moves.loc[days, large].sub(moves.loc[days, place.market], axis=0)
    first = leads.loc[before]
    usable = first.count() >= max(KNOWN * len(before), FEWEST_DAYS)
    error = first.std() / np.sqrt(first.count())
    steady = (first.mean() / error.where(error > 0))[usable].dropna().sort_values()
    lists = {}
    for name, way, chosen in (("up", 1, steady.index[::-1][:LISTED]), ("down", -1, steady.index[:LISTED])):
        chosen = [ticker for ticker in chosen if steady[ticker] * way > 0]
        held = right(leads.loc[later, chosen], way) if chosen else None
        if held is not None:
            lists[name] = {"tickers": chosen if held >= HELD else [], "held": round(held, 3)}
    if not any(found["tickers"] for found in lists.values()):
        return None
    return {"days": len(days), "later": len(later), "last": f"{days[-1]:%Y-%m-%d}", "move": round(float(moves.at[days[-1], event.symbol]), 5),
            "market": round(float(moves.at[days[-1], place.market]), 5), "lists": lists, "dates": [f"{day:%Y-%m-%d}" for day in days]}


def of_stock(moves, days, ticker, place=US):
    """[average lead, share of days on which it led, its own move on the last day] over an event's days, or None without enough of them."""
    own, market = moves.loc[days, ticker], moves.loc[days, place.market]
    lead = (own - market).dropna()
    if len(lead) < FEWEST_DAYS or pd.isna(own.iloc[-1]):
        return None
    return [round(float(lead.mean()), 4), round(float((lead > 0).mean()), 3), round(float(own.iloc[-1]), 4)]


def measure(closes, sizes, place=US):
    """Everything for the page. sizes has what each company is worth, by ticker. The newest event comes first."""
    moves = daily_moves(closes, [event.symbol for event in place.events.values() if event.points], place.market)
    found = {key: one_event(moves, event, sizes, place) for key, event in place.events.items() if {event.symbol, event.follows or event.symbol} <= {*moves.columns}}
    found = {key: about for key, about in found.items() if about}
    order = sorted(found, key=lambda key: found[key]["last"], reverse=True)
    days = {key: pd.DatetimeIndex(found[key].pop("dates")) for key in order}
    stocks = {}
    for ticker in sizes.index.intersection(moves.columns):
        values = [of_stock(moves, days[key], ticker, place) for key in order]
        if any(values):
            stocks[ticker] = values
    return {"through": f"{moves.index[-1]:%Y-%m-%d}", "events": {key: found[key] for key in order}, "stocks": stocks}
