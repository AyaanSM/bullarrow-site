"""Finds stories for Home while the market is open: a large company's big move, a price that is the highest or lowest in a year, a big day of the
whole market. No Streamlit, no network and no file access.

The jobs that take the snapshots call find() after each one and keep what it found in the snapshot, as "told". So a story has the time at
which it was found, stays for a few days, and is on both sites. As long as its day lasts, its numbers move on with the price, and it goes
when it isn't true any more. A quiet day has none. home_stories.py keeps the stories that need closing prices.
"""

from urllib.parse import quote

import pandas as pd

import market_today as market
from home_stories import WELL_KNOWN, Story, count_days, day_name, short_name, thinned

LARGE = {"us": 25e9, "in": 1e12}  # market cap. 1e12 rupees are 1 lakh crore
FAMOUS = {"us": WELL_KNOWN, "in": 5e12}  # for a price that hasn't been this high or low in a year
BIG, STILL = .06, .045  # a move that starts a story, and what has to be left of it for the story to stay
MARKET_BIG, MARKET_STILL = .015, .01
WAITED = 40  # trading days since the last such day, for it to be worth telling
MOST = {"move": 5, "high": 1, "low": 1, "market": 1}  # new ones a day
COMMON = 12  # as many days a year, about one a month, and the move is no surprise
KEEP = pd.Timedelta(days=5)
SHOWN_DAYS = 66  # of closes before the newest price in the drawing


def _record(kind, ticker, company, day, now, row, **more):
    return {"kind": kind, "ticker": ticker, "company": company, "day": f"{day:%Y-%m-%d}", "added": pd.Timestamp(now).isoformat(timespec="seconds"), "change": round(float(row["change"]), 6), "price": float(row["price"]), **more}


def _holds(one, row, closes):
    """Whether a story of today is still true at the newest price."""
    if row is None:
        return True  # no newer price
    if one["kind"] == "move":
        return row["change"] * one["change"] > 0 and abs(row["change"]) >= STILL
    past = closes[one["ticker"]].dropna() if one["ticker"] in closes else []
    return bool(len(past)) and (row["price"] > past.max() if one["kind"] == "high" else row["price"] < past.min())


def _after_a_wait(past, highest):
    """Whether a new high (or low) comes long after the last one, and not the day after another."""
    return len(past) >= 200 and len(past) - 1 - (past.reset_index(drop=True).idxmax() if highest else past.reset_index(drop=True).idxmin()) >= WAITED


def find(snapshot, closes, told, now):
    """The stories that are true now, newest first. told are those of the snapshot before, and closes the daily ones by ticker, for at least a year."""
    country, session = market.country_of(snapshot), pd.Timestamp(market.session_date(snapshot))
    today, code = f"{session:%Y-%m-%d}", country.code
    closes = closes[closes.index < session]
    table = market.stock_table(snapshot)
    index = (snapshot.get("board") or {}).get(country.index)
    row_of = lambda ticker: index if ticker == country.index else table.loc[ticker] if ticker in table.index else None
    kept = []
    for one in told:
        if session - pd.Timestamp(one["day"]) > KEEP:
            continue
        if one["day"] == today:
            row = row_of(one["ticker"])
            if one["kind"] == "market":
                if not index or index["change"] * one["change"] <= 0 or abs(index["change"]) < MARKET_STILL:
                    continue
                one = one | {"up": market.breadth(table)["up"], "down": market.breadth(table)["down"], "total": len(table)}
            elif not _holds(one, row, closes):
                continue
            if row is not None:
                one = one | {"change": round(float(row["change"]), 6), "price": float(row["price"])}
        kept.append(one)
    known = {(one["kind"], one["ticker"], one["day"]) for one in kept}
    room = lambda kind: MOST[kind] - sum(one["kind"] == kind and one["day"] == today for one in kept)

    def add(kind, ticker, company, row, **more):
        if room(kind) > 0 and (kind, ticker, today) not in known:
            kept.append(_record(kind, ticker, company, session, now, row, **more))
            known.add((kind, ticker, today))

    if index and index["change"] is not None and abs(index["change"]) >= MARKET_BIG:
        counts = market.breadth(table)
        add("market", country.index, country.index_name, index, up=counts["up"], down=counts["down"], total=len(table))
    large = table[table["marketCap"].ge(LARGE[code]) & table.index.isin(closes.columns)]
    moved = large[large["change"].abs().ge(BIG)]
    usual = closes[closes.columns.intersection(moved.index)].pct_change(fill_method=None).abs().median()  # what is large for one is an ordinary day for another
    for row in moved.loc[(moved["change"].abs() / usual.reindex(moved.index)).sort_values(ascending=False).index].itertuples():
        add("move", row.ticker, row.company, row._asdict())
    telling = {one["ticker"] for one in kept}
    for row in large[large["marketCap"].ge(FAMOUS[code])].sort_values("marketCap", ascending=False).itertuples():
        past = closes[row.ticker].dropna()
        if row.ticker in telling or not len(past):
            continue
        if row.price > past.max() and _after_a_wait(past, True):
            add("high", row.ticker, row.company, row._asdict())
        elif row.price < past.min() and _after_a_wait(past, False):
            add("low", row.ticker, row.company, row._asdict())
    return sorted(kept, key=lambda one: (one["added"], abs(one["change"])), reverse=True)


# ---------------------------------------------------------------- in words

def rarity(change, past):
    """How often the stock moved this much in one day, from its closes of a year."""
    moves = past.pct_change(fill_method=None).dropna()
    same = moves[(moves <= change) if change < 0 else (moves >= change)]
    way = "fall" if change < 0 else "rise"
    if same.empty:
        return f"No other day of the past year brought a larger {way}."
    waited = count_days(moves.index, same.index[-1])
    if waited >= WAITED:
        return f"Its largest one-day {way} since {day_name(same.index[-1])}."
    if len(same) >= COMMON:
        return f"Large swings are common for it: {len(same)} other days of the past year brought a {way} this large."
    return f"{'One other day' if len(same) == 1 else f'{len(same)} other days'} of the past year brought a {way} this large."


def story_of(one, closes, is_today, exact, country):
    """A record as a story to draw. is_today says whether the market is still open on its day, so that it speaks of now."""
    day, name, up = pd.Timestamp(one["day"]), short_name(one["company"]), one["change"] > 0
    when, size, price = f"{day:%A}", f"{abs(one['change']):.1%}", exact(one["price"])
    if one["kind"] == "market":
        said = f"{one['up' if up else 'down']:,} of {one['total']:,} stocks {'are' if is_today else 'were'} {'up' if up else 'down'} with it."
        title = f"The {name} is {'up' if up else 'down'} {size} today." if is_today else f"The {name} {'rose' if up else 'fell'} {size} on {when}."
        return Story("move", "The Whole Market", title, said, one["ticker"], {"type": "pair", "names": ("Stocks Up", "Stocks Down"), "texts": (f"{one['up']:,}", f"{one['down']:,}"), "sizes": (one["up"], one["down"])}, "markets", "See the Whole Market")
    past = closes.loc[closes.index < day, one["ticker"]].dropna() if one["ticker"] in closes else pd.Series(dtype=float)
    if len(past) < 2:
        return None
    line = thinned(pd.concat([past.iloc[-SHOWN_DAYS:], pd.Series([one["price"]], index=[day])]))
    drawing, link = {"type": "line", "values": line, "end": price}, (f"stock?stock={quote(one['ticker'])}", "Look Inside")
    if one["kind"] == "move":
        title = f"{name} is {'up' if up else 'down'} {size} today." if is_today else f"{name} {'jumped' if up else 'fell'} {size} on {when}."
        return Story("move", "Big Move", title, f"{rarity(one['change'], past)} The chart shows three months.", one["ticker"], drawing, *link)
    high = one["kind"] == "high"
    title = f"{name} {'hasn’t cost' if is_today else 'hadn’t cost'} this {'much' if high else 'little'} in a year."
    before = past.idxmax() if high else past.idxmin()
    drawing["values"] = thinned(pd.concat([past, pd.Series([one["price"]], index=[day])]))
    return Story(
        "high" if high else "move", "At a Yearly High" if high else "At a Yearly Low", title,
        f"{price} {'now' if is_today else f'on {when}'}, {'above' if high else 'below'} the {exact(past.max() if high else past.min())} of {day_name(before)}. The chart shows a year.", one["ticker"], drawing, *link,
    )


def ended(story, day, change, price, closes, exact):
    """A kept story whose day is over and that wasn't true any more at the close, so that no snapshot tells how it ended. story is the dict that
    was kept, and change and price are those of the close, or None where there is none. Without this it would say "today" for good."""
    day, ticker = pd.Timestamp(day), story["ticker"]
    when, title, text, drawing = f"{day:%A}", story["title"], story["text"], story["drawing"]
    known = change is not None and price is not None
    if story["label"] == "Big Move":
        name, size = title.rsplit(" is ", 1)
        size = size.removesuffix(" today.")
        past = closes.loc[closes.index < day, ticker].dropna() if ticker in closes else pd.Series(dtype=float)
        if not known or len(past) < 2:
            return story | {"title": f"{name} was {size} at one point on {when}."}
        flat = abs(change) < .0005
        title = f"{name} ended {when} where it began." if flat else f"{name} {'rose' if change > 0 else 'fell'} {abs(change):.1%} on {when}."
        drawing = drawing | {"values": thinned(pd.concat([past.iloc[-SHOWN_DAYS:], pd.Series([price], index=[day])])), "end": exact(price)}
        return story | {"title": title, "text": f"It had been {size} earlier that day. The chart shows three months.", "drawing": drawing}
    if story["label"] == "The Whole Market":
        return story | {"title": title.replace(" is ", " was ").replace(" today.", f" at one point on {when}."), "text": text.replace(" are ", " were ")}
    return story | {"title": title.replace("hasn’t cost", "hadn’t cost"), "text": text.replace(" now, ", f" at one point on {when}, ", 1) + (f" It closed at {exact(price)}." if known else "")}


# ---------------------------------------------------------------- from the News Reporter

STORY_WEIGHT, STORY_KINDS, STORY_DAYS = 3, ("filing", "official"), 3


def is_story(item, now):
    """Whether an item of news_feed.py is worth a card: read in the original document, and important to many people."""
    return item["weight"] >= STORY_WEIGHT and item["kind"] in STORY_KINDS and 0 <= pd.Timestamp(now).timestamp() - item["time"] < STORY_DAYS * 86400


def from_news(item, stocks, closes, index, index_name, exact):
    """An item as a story, with the price of its company or, without one, the index. index holds the closes of its fund. None without any."""
    ticker = next((one for one in item["tickers"] if one in closes and one in stocks.index), None)
    past = (closes[ticker] if ticker else index).dropna().iloc[-SHOWN_DAYS:]
    if len(past) < 2 or item["tickers"] and not ticker:
        return None
    change, about = past.iloc[-1] / past.iloc[0] - 1, short_name(stocks.at[ticker, "company"]) if ticker else f"The {index_name}"
    said = f"{item['detail']} " if item.get("detail") else ""
    text = f"{said}{item['source']}. {about} {'rose' if change > 0 else 'fell'} {abs(change):.0%} in the three months before, as the chart shows."
    drawing = {"type": "line", "values": thinned(past), **({"end": exact(past.iloc[-1])} if ticker else {})}
    title = item["title"] if item["title"][-1] in ".?!" else f"{item['title']}."
    return Story("move", item["label"], title, text, ticker or "", drawing, *((f"stock?stock={quote(ticker)}", "Look Inside") if ticker else (item["link"], "Read the Original")))
