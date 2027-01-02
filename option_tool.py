"""The figures of Unusual Options for its page, visitor_tools/trades.js. No Streamlit and no network.

    day_file(session, ...)     every unusual contract of one day, and what the page needs to know of each stock or fund
    later_file(sessions, ...)  what the most unusual contracts of each day since December 24, 2026 are worth now, losers included

Yahoo's prices are those of finished days only, see option_activity.py. Days that were put together later aren't followed here: their
lists are incomplete, and the count of our results starts with the first day that was recorded.
"""

import math
import re

import numpy as np
import pandas as pd

import option_activity as activity
import option_greeks as greeks
import option_picture as picture
import option_score as scoring

ROW = ["ticker", "kind", "strike", "ends", "volume", "open", "later", "price", "share", "score", "times_points", "money_points", "days_points", "away_points", "swing", "rate", "payout", "after", "linked"]
LATER = ["ticker", "kind", "strike", "ends", "price", "share", "score", "now", "share_now", "worth", "share_end"]
AFTER = {activity.KEPT: "kept", activity.PARTLY: "part", activity.CLOSED: "gone", "": ""}
CLOSES = 130  # trading days of a share's chart
SWINGS = 60  # trading days that say how much a share swung
FIRST = "2026-12-24"  # the first day of our record
NEEDED = 60  # trading days before we publish what became of these trades


def _number(value, digits=4):
    return None if value is None or pd.isna(value) or math.isinf(value) else round(float(value), digits)


def _whole(value):
    return None if value is None or pd.isna(value) else int(value)


def plain(name):
    """Boeing for The Boeing, as half a name looks odd."""
    return re.sub(r"^The (?=[A-Z])", "", str(name))


def _fits(closes, day, share):
    """Whether a share's closes still have the size of the price saved that day. After a split they don't, and no strike fits them."""
    return closes is not None and pd.Timestamp(day) in closes.index and abs(closes[pd.Timestamp(day)] / share - 1) <= picture.SPLIT


def _swing(closes, day):
    """How much the share swung in the 60 trading days up to this one, as a year's swing."""
    past = closes[closes.index <= pd.Timestamp(day)].dropna().tail(SWINGS + 1) if closes is not None else []
    return _number(np.log(past / past.shift(1)).std() * 252 ** .5, 3) if len(past) > SWINGS / 2 else None


def _link(found):
    if not found:
        return None
    return [found["kind"][0], found["strike"], found["volume"], found["price"], found["open"], found["days"], found["before"], found["others"]]


def day_file(session, names, known, closes, payouts, results):
    """names gives a company's short name, known the tickers with a page of their own, closes each share's prices, results the day of the next results and whether it is only expected."""
    table, linked = scoring.add(activity.measure(session)).sort_values("money", ascending=False, kind="stable"), session.get("linked", {})
    rows = []
    for row in table.itertuples():
        payout, rate = float(payouts.get(row.ticker, 0) or 0), greeks.rate_for(session.get("rates", {}), row.days)
        seen = greeks.estimate(row.kind, row.share, row.strike, row.days, row.price, rate, payout)
        rows.append([
            row.ticker, row.kind[0], float(row.strike), row.ends, int(row.volume), _whole(row.open), _whole(row.later), _number(row.price), _number(row.share), float(row.score), int(row.times_points), int(row.money_points), int(row.days_points), int(row.away_points),
            _number(seen.swing) if seen else None, _number(rate, 5), _number(payout, 5), AFTER[row.after], _link(linked.get(row.symbol))])
    shares = {}
    for ticker, row in table.drop_duplicates("ticker").set_index("ticker").iterrows():
        fits = _fits(closes.get(ticker), session["day"], row["share"])
        due = results.get(ticker)
        shares[ticker] = {"n": plain(names(row["company"])), "f": int(row["type"] == activity.FUND), "k": int(ticker in known), "h": _swing(closes[ticker], session["day"]) if fits else None, "c": int(fits),
                          "r": [f"{due[0]:%Y-%m-%d}", int(bool(due[1]))] if due else None}
    return {"day": session["day"], "rebuilt": bool(session.get("rebuilt")), "most": activity.at_most(session), "fields": ROW, "rows": rows, "shares": shares}


def closes_file(sessions, closes):
    """The charts of every share with unusual contracts: the last closes, by day."""
    tickers = sorted({ticker for session in sessions for ticker in session["shares"] if closes.get(ticker) is not None})
    days = sorted({day for ticker in tickers for day in closes[ticker].index})[-CLOSES - activity.DAYS_KEPT:]
    return {"days": [f"{day:%Y-%m-%d}" for day in days], "closes": {ticker: [_number(value, 2) for value in closes[ticker].reindex(days)] for ticker in tickers}}


def later_file(sessions, names, known, closes):
    """One contract for each stock, as on the day itself. A contract that ended is worth what its share made it worth on its last day."""
    days, shares, priced = {}, {}, ""
    for session in sessions:
        if session["day"] < FIRST or session.get("rebuilt") or not session.get("next"):
            continue
        table = scoring.highest_first(scoring.add(activity.what_next(session)))
        table, rows = table[table["type"].eq(activity.STOCK)], []
        priced = max([priced, *table["traded"]])
        for row in table.itertuples():
            share, worth = closes.get(row.ticker), None
            over = pd.Timestamp(row.ends)
            at_end = float(share[over]) if _fits(share, session["day"], row.share) and over in share.index and pd.notna(share[over]) else None
            if at_end is not None:
                worth = max(at_end - row.strike if row.kind == activity.CALL else row.strike - at_end, 0)
            rows.append([row.ticker, row.kind[0], float(row.strike), row.ends, _number(row.price), _number(row.share), float(row.score), None if pd.isna(row.change) else _number(row.now), _number(row.share * (1 + row.share_change)), _number(worth), _number(at_end)])
            shares[row.ticker] = [plain(names(row.company)), int(row.ticker in known)]
        if rows:
            days[session["day"]] = rows
    return {"fields": LATER, "days": days, "shares": shares, "priced": priced}
