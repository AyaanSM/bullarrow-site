"""Which option contracts trade far more than usual, and how a few days of them are kept. No Streamlit and no network.

A contract counts as unusual when more of it traded in one day than were open before that day, which can't happen by the
same positions changing hands once. The rest of the rules drop trades that are rarely a view on a share:

- contracts that end the same day, which people trade in and out of for hours
- contracts far in the money, which mostly serve to collect dividends, to borrow or to exercise
- contracts of an index, most of which hedge large funds
- contracts changed after a takeover, a spin-off or an uneven split, which are for another number of shares

Yahoo doesn't say whether a trade was bought or sold, so nothing here calls one bullish or bearish.
"""

import gzip
import json

import pandas as pd

MIN_VOLUME = 500  # contracts in a day, for 100 shares each
MIN_MONEY = 100_000  # dollars
DEEP = 0.05  # in the money by more than this share of the price
SHARES = 100  # per contract
MOST_ROWS = 2000  # kept for a day, the largest by money
DAYS_KEPT = 10
FOLLOWED = 40  # contracts of each day, one for each stock, and as many for funds, whose later prices are kept
STOCK, FUND = "EQUITY", "ETF"  # as Yahoo writes them
CALL, PUT = "Call", "Put"
COLUMNS = ["symbol", "ticker", "kind", "strike", "ends", "volume", "open", "price", "time", "later"]
# The points a contract gets for being rare, one for each step that it reaches. The sizes were chosen by looking at the days of
# December 2026, so that a handful of stocks a day come close to the 10 points. They say nothing about profit.
TIMES_STEPS = (2, 5, 10, 25)  # traded, by the number open before
MONEY_STEPS = (500_000, 2_000_000, 10_000_000)  # dollars
DAYS_STEPS = (15, 46)  # until it ends. New contracts for the next two weeks appear all the time, so they nearly always look unusual
AWAY_STEPS = (0.10,)  # how far the share has to move before the contract is worth anything on its last day
MOST_POINTS = len(TIMES_STEPS) + len(MONEY_STEPS) + len(DAYS_STEPS) + len(AWAY_STEPS)
LATE = 0.02  # of a day's contracts. More that gained more than traded can't be small gaps in Yahoo's numbers
KEPT, PARTLY, CLOSED = "Mostly Kept Open", "Partly Kept Open", "Mostly Closed"


# ---------------------------------------------------------------- the rules


def changed(symbol):
    """Whether a contract no longer stands for 100 shares of its stock. The exchanges then put a digit behind the ticker, as in
    ABC1270115C00065000, so neither its strike nor its price can be compared with the share."""
    return symbol[:-15][-1:].isdigit()  # the end date, C or P, and the strike are the last 15 characters


def without_changed(session):
    """A saved day without such contracts, and without the shares that only they needed."""
    place, ticker = COLUMNS.index("symbol"), COLUMNS.index("ticker")
    rows = [row for row in session["rows"] if not changed(row[place])]
    if len(rows) == len(session["rows"]):
        return session
    gone = {row[ticker] for row in session["rows"]} - {row[ticker] for row in rows}
    session = session | {"rows": rows, "shares": {name: share for name, share in session["shares"].items() if name not in gone}}
    if "next" in session:
        session["next"] = {symbol: later for symbol, later in session["next"].items() if not changed(symbol)}
    return session


def unusual(contracts, shares, day):
    """The unusual ones among contracts, largest first.

    contracts has COLUMNS without later, with time in seconds. shares maps a ticker to its {"type", "price"}. day is the
    trading day as text: contracts that last traded earlier still carry the volume of that earlier day.
    """
    table = contracts.drop_duplicates("symbol")
    traded = pd.to_datetime(table["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
    price = table["ticker"].map({ticker: share["price"] for ticker, share in shares.items() if share["type"] in (STOCK, FUND)})
    deep = (table["strike"] < price * (1 - DEEP)).where(table["kind"].eq(CALL), table["strike"] > price * (1 + DEEP))
    money = table["volume"] * table["price"] * SHARES
    # A missing number of open contracts isn't the same as none, so those rows can't be judged and price.notna() drops indexes
    good = (traded.eq(day) & price.notna() & ~deep & (table["ends"] > day) & (table["volume"] >= MIN_VOLUME)
            & (table["volume"] > table["open"]) & (money >= MIN_MONEY) & ~table["symbol"].map(changed).astype(bool))
    return table[good].assign(money=money[good]).sort_values("money", ascending=False).head(MOST_ROWS).drop(columns="money").reset_index(drop=True)


def measure(session):
    """The rows of a saved day with everything the page shows."""
    table = pd.DataFrame(session["rows"], columns=COLUMNS)
    shares = session["shares"]
    for name in ("volume", "open", "price", "strike", "later"):
        table[name] = pd.to_numeric(table[name])
    part = lambda name: table["ticker"].map({ticker: share[name] for ticker, share in shares.items()})
    price = pd.to_numeric(part("price"))
    table = table.assign(
        company=part("name"), type=part("type"), share=price, change=pd.to_numeric(part("change")),
        money=table["volume"] * table["price"] * SHARES,
        times=(table["volume"] / table["open"]).where(table["open"] > 0),
        away=table["strike"] / price - 1,
        days=(pd.to_datetime(table["ends"]) - pd.Timestamp(session["day"])).dt.days,
        after=[after(*row) for row in zip(table["volume"], table["open"], table["later"])],
        at_most=at_most(session),
    )
    out = table["away"].where(table["kind"].eq(CALL), -table["away"])
    return table.assign(
        times_points=_steps(table["times"].where(table["open"] > 0, float("inf")), TIMES_STEPS),  # none open before is the rarest of all
        money_points=_steps(table["money"], MONEY_STEPS), days_points=_steps(table["days"], DAYS_STEPS), away_points=_steps(out, AWAY_STEPS),
    ).assign(points=lambda rows: rows[["times_points", "money_points", "days_points", "away_points"]].sum(axis=1))


def _steps(values, steps):
    """How many of the steps each value reaches."""
    return sum(values.ge(step).astype(int) for step in steps)


def most_unusual(table):
    """The rows of measure() with the most points first, and with more money first among equals."""
    return table.sort_values(["points", "money"], ascending=False, kind="stable")


def soonest_first(table, newest):
    """The rows of measure() with the next end date first, and the most points first among equals. newest is the last finished
    day: contracts that ended by then come last."""
    return most_unusual(table).sort_values("ends", key=lambda ends: ends.where(ends > newest, "9999" + ends), kind="stable")


def one_per_stock(table):
    """The most unusual contract of each stock, most unusual first, so that one busy stock doesn't fill the list."""
    return most_unusual(table).drop_duplicates("ticker")


def after(volume, before, later):
    """What became of a day's trades, by how many contracts were open the next morning. Empty until that is known."""
    if pd.isna(later):
        return ""
    kept = (later - before) / volume
    return KEPT if kept >= 0.5 else PARTLY if kept > 0.1 else CLOSED


def by_ticker(table):
    """One row per stock, with the money in calls and in puts, largest first."""
    money = table.pivot_table(index="ticker", columns="kind", values="money", aggfunc="sum", fill_value=0).reindex(columns=[CALL, PUT], fill_value=0)
    first = table.drop_duplicates("ticker").set_index("ticker")[["company", "share", "change"]]
    found = first.join(money).join(table.groupby("ticker").agg(contracts=("symbol", "size"), volume=("volume", "sum")))
    return found.assign(money=found[CALL] + found[PUT]).sort_values("money", ascending=False)


# ---------------------------------------------------------------- what happened next


def followed(session):
    """The contracts of a day whose later prices are kept: the most unusual ones, one for each stock or fund."""
    first = one_per_stock(measure(session))
    return pd.concat([first[first["type"].eq(kind)].head(FOLLOWED) for kind in (STOCK, FUND)])


def add_next(session, contracts, shares):
    """The day with the latest price of each followed contract, and the change of its share since.

    Both map a symbol to its closing prices by day, None where Yahoo has none. A contract keeps the price it had before
    then, so one that ended or can't be asked for any more stays on the list.
    """
    kept = dict(session.get("next", {}))
    for row in followed(session).itertuples():
        prices, share = (None if closes is None else closes[closes.index >= session["day"]].dropna() for closes in (contracts.get(row.symbol), shares.get(row.ticker)))
        if prices is None or prices.empty or share is None or share.empty or share.index[0] != session["day"] or share.index[-1] == session["day"]:
            continue
        kept[row.symbol] = [round(float(prices.iloc[-1]), 4), prices.index[-1], round(float(share.iloc[-1] / share.iloc[0] - 1), 6)]
    return session | {"next": kept}


def what_next(session):
    """The followed contracts whose later prices are known, most unusual first.

    change is empty for a contract that hasn't traded since, because its price is still the one of that day.
    """
    later, table = session.get("next", {}), followed(session)
    table = table[table["symbol"].isin(list(later))]
    of = lambda place: [later[symbol][place] for symbol in table["symbol"]]
    table = table.assign(now=pd.Series(of(0), table.index, dtype=float), traded=pd.Series(of(1), table.index, dtype=object), share_change=pd.Series(of(2), table.index, dtype=float))
    return table.assign(change=(table["now"] / table["price"] - 1).where(table["traded"] > session["day"]))


def day_to_follow(sessions, chosen):
    """The day whose contracts are followed up: the chosen one, or the oldest while nothing came after the chosen one."""
    known = [day for day, session in sessions.items() if session.get("next")]
    return chosen if chosen in known else min(known, default=None)


# ---------------------------------------------------------------- the saved days


def add_day(sessions, session):
    """The days with this one added, newest first."""
    return sorted([*sessions, session], key=lambda day: day["day"], reverse=True)[:DAYS_KEPT]


def add_later(session, opened):
    """The day with the contracts open the next morning, by symbol, and with "counted", how many of them are known.

    Yahoo renews its counts one by one through the morning, about half of them by noon on 2026-12-29. Hardly any contract
    that traded this much has the same count twice, so an unchanged number is taken as one that isn't renewed yet.
    """
    rows = [dict(zip(COLUMNS, row)) for row in session["rows"]]
    for row in rows:
        row["later"] = opened.get(row["symbol"]) if opened.get(row["symbol"]) != row["open"] else None
    return session | {"counted": sum(row["later"] is not None for row in rows), "rows": [[row[name] for name in COLUMNS] for row in rows]}


def at_most(session):
    """Whether open is the most that can have been open before the day, instead of a count."""
    return bool(session.get("rebuilt") or session.get("at_most"))


def is_late(session):
    """Whether open may leave out the trades of the day before.

    Yahoo sometimes counts a day late, as on 2026-12-24. It shows the next morning: a contract can't have gained more open
    contracts than traded in a day. Without that second count nothing proves that the first was on time.
    """
    table = pd.DataFrame(session["rows"], columns=COLUMNS)
    known = table[table["later"].notna()]
    return known.empty or (known["later"] - known["open"] > known["volume"] * (1 + LATE)).mean() > LATE


def correct(session, before):
    """A day whose open contracts leave out the trades of the day before. before has how many those were, by symbol.

    At most all of those trades opened a contract, so open becomes that highest number, and only the contracts that traded
    more than it stay. What became of them is kept where both the lowest and the highest number say the same. A change that
    the trades of the day before can explain says nothing, as the second count may be as late as the first.
    """
    rows = []
    for row in (dict(zip(COLUMNS, row)) for row in session["rows"]):
        earlier = before.get(row["symbol"])
        if earlier is None:
            continue
        first, later = row["open"], row["later"]
        most = max(first + earlier, (later or 0) - row["volume"])
        if row["volume"] > most:
            sure = later is not None and abs(later - first) > earlier and after(row["volume"], first, later) == after(row["volume"], most, later)
            rows.append([(row | {"open": most, "later": later if sure else None})[name] for name in COLUMNS])
    kept = {row[COLUMNS.index("ticker")] for row in rows}
    return session | {"at_most": True, "shares": {ticker: share for ticker, share in session["shares"].items() if ticker in kept}, "rows": rows}


def pack(book):
    # mtime=0 makes identical data give an identical file.
    return gzip.compress(json.dumps(book, separators=(",", ":"), allow_nan=False).encode(), mtime=0)


def unpack(raw):
    book = json.loads(gzip.decompress(raw))
    if not {"taken", "sessions"} <= book.keys() or not book["sessions"]:
        raise ValueError("The option file is incomplete")
    return book | {"sessions": [without_changed(day) for day in book["sessions"]]}


def unpack_held(raw):
    session = json.loads(gzip.decompress(raw))
    if not {"day", "shares", "rows"} <= session.keys():
        raise ValueError("The held day is incomplete")
    return without_changed(session)
