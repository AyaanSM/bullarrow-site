"""What well-known investors own, and what they bought and sold in their latest quarter.

Pure logic: no Streamlit, no network, no file access. fetch_smart_money.py downloads the reports this works on.

US investors with $100 million or more in US stocks send the SEC a list of them (Form 13F) within 45 days of each
quarter's end. The list has shares and options on them. It has no short positions, no cash, no bonds and few foreign
stocks, so it is not everything an investor owns.
"""

import functools
import itertools

import numpy as np
import pandas as pd

import institution_history as history

HOLDING_COLUMNS = ["investor", "ticker", "name", "kind", "shares", "value", "sharesBefore", "valueBefore", "weight"]
MOVE_COLUMNS = ["investor", "quarter", "ticker", "name", "shares", "sharesBefore", "amount", "weight"]
STOCK, PUT, CALL = "", "put", "call"
KEPT, KEPT_SOLD = 400, 100  # holdings per investor in the file, the largest first
KEPT_OF_EVERYONE, KEPT_SMALLER = 100, 20  # the same for the thousands of investors who aren't in investor_list.py. The second is for new and sold ones
KEPT_MOVES = 150  # changes per investor and quarter in the file, the largest first
SAME_COMPANY = {"GOOG": "GOOGL"}  # two kinds of share with nearly the same price, of which the app has one
SAME = 0.005  # a change in shares smaller than this is none
MOST_CHANGE = 10  # ten times as many shares more
PICKY = 150  # an investor with more stocks than this isn't choosing single companies, so the shared lists leave them out
BIG_BET = 0.05
NEW, ADDED, HELD, TRIMMED, SOLD = "New", "Increased", "Unchanged", "Reduced", "Sold Out"
COUNTS = {"new": NEW, "added": ADDED, "trimmed": TRIMMED, "out": SOLD}  # columns with the number of stocks each happened to
QUARTER_COLUMNS = ["investor", "quarter", "filed", "value", "positions", *COUNTS]


def in_dollars(lines, closes):
    """The lines of one report with values in dollars. Some still report thousands, which their prices give away.

    closes maps a ticker to its price that day. lines has ticker, shares and value."""
    price = lines["value"] / lines["shares"]
    ratio = (price / lines["ticker"].map(closes).astype(float)).where(lambda r: r > 0).dropna()
    thousands = len(ratio) > 0 and abs(np.log(ratio.median() * history.THOUSANDS)) < np.log(3)
    return lines.assign(value=lines["value"] * (history.THOUSANDS if thousands else 1))


def settle(lines, closes):
    """Every investor's lines, in dollars and in today's shares, without the slips in single reports.

    lines also has investor, period and cusip. closes maps a period to {ticker: price}, in today's shares."""
    lines = pd.concat([in_dollars(part, closes[period]) for (_, period), part in lines.groupby(["investor", "period"], sort=False)], ignore_index=True)
    price = (lines["value"] / lines["shares"]).where(lambda p: p > 0)
    same = [lines["cusip"], lines["period"]]
    # The price most reports agree on. Alone, a report can only be checked against the stock's own price.
    usual = price.groupby(same).transform("median").where(price.groupby(same).transform("count") >= history.FEW_REPORTS)
    close = pd.Series([closes[period].get(ticker, np.nan) for period, ticker in zip(lines["period"], lines["ticker"])], index=lines.index, dtype=float)
    split_since = functools.lru_cache(100_000)(history.split_since)  # most lines have the price that others have too
    splits = pd.Series([split_since(then, now) for then, now in zip(usual.fillna(price), close)], index=lines.index, dtype=float)
    other = usual.notna() & close.notna() & splits.isna()  # a symbol that has gone to another company since
    splits = splits.fillna(1.0)
    expected = usual.fillna(close * splits)
    # A price far from everybody else's comes from a wrong number of shares far more often than from a wrong value
    wrong = np.abs(np.log(price / expected)) > np.log(np.where(usual.notna(), history.SAME_PRICE, 2 * history.SAME_PRICE))  # a spin-off moves the close
    shares = lines["shares"].where(~wrong, lines["value"] / expected)
    return lines.assign(shares=(shares * splits).round(), ticker=lines["ticker"].mask(other, ""))


def beside(now, before):
    """One investor's holdings now, with those of the quarter before beside them. Both have ticker, cusip, name, kind,
    shares and value. A stock that was sold out has 0 shares now. Before the first report, nothing is known (NaN)."""
    def added_up(lines):
        lines = lines.assign(id=lines["ticker"].where(lines["ticker"].ne(""), lines["cusip"]))
        return lines.groupby(["id", "kind"]).agg(ticker=("ticker", "first"), name=("name", "first"), shares=("shares", "sum"), value=("value", "sum"))

    new = added_up(now)
    if before is None:
        out = new.assign(sharesBefore=np.nan, valueBefore=np.nan)
    else:
        old = added_up(before)
        out = new.join(old[["shares", "value"]].add_suffix("Before"), how="outer")
        for column in ("ticker", "name"):
            out[column] = out[column].fillna(old[column])
        out[["shares", "value", "sharesBefore", "valueBefore"]] = out[["shares", "value", "sharesBefore", "valueBefore"]].fillna(0)
    out = out.reset_index("kind")
    stocks = out["kind"].eq(STOCK)
    return out.assign(weight=(out["value"] / out.loc[stocks, "value"].sum()).where(stocks)).reset_index(drop=True)


def compare(now, before):
    """beside(), with only the largest holdings and the largest that were sold out."""
    out = beside(now, before)
    held = out[out["shares"] > 0].nlargest(KEPT, "value")
    sold = out[~(out["shares"] > 0)].nlargest(KEPT_SOLD, "valueBefore")
    return pd.concat([held, sold]).reset_index(drop=True)


def of_everyone(lines, now, before):
    """(the largest holdings of every investor who reported for now, one row per investor with the totals).

    lines has investor, period, ticker, cusip, name, shares and value, without options. It is what compare() does, but for
    thousands of investors at once. An investor without a report for before has nothing to compare with (NaN)."""
    lines = lines.assign(id=lines["ticker"].where(lines["ticker"].ne(""), lines["cusip"]))
    names = lines.drop_duplicates("id").set_index("id")[["ticker", "name"]]
    held = lines.groupby(["period", "investor", "id"])[["shares", "value"]].sum()
    new, old = (held.loc[period] if period in held.index.levels[0] else held.iloc[:0].droplevel("period") for period in (now, before))
    who, known = new.index.unique("investor"), old.index.unique("investor")
    out = new.join(old[old.index.get_level_values("investor").isin(who)].add_suffix("Before"), how="outer").fillna(0).reset_index()
    out[["sharesBefore", "valueBefore"]] = out[["sharesBefore", "valueBefore"]].where(out["investor"].isin(known))
    out = out.join(names, on="id")
    by, did = out.groupby("investor"), action(out)
    totals = by.agg(value=("value", "sum"), positions=("shares", lambda shares: (shares > 0).sum()), valueBefore=("valueBefore", lambda values: values.sum(min_count=1)))
    for name, what in COUNTS.items():
        totals[name] = did.eq(what).groupby(out["investor"]).sum()
    out = out.assign(weight=out["value"] / out["investor"].map(totals["value"]))
    out = out.assign(size=out["value"].where(out["shares"] > 0, out["valueBefore"]), sold=~(out["shares"] > 0)).sort_values(["investor", "sold", "size"], ascending=[True, True, False])
    place, new = out.groupby(["investor", "sold"]).cumcount(), did.reindex(out.index).eq(NEW)
    kept = (place < np.where(out["sold"], KEPT_SMALLER, KEPT_OF_EVERYONE)) | (new & (new.groupby(out["investor"]).cumsum() <= KEPT_SMALLER))
    return out[kept].drop(columns=["id", "size", "sold"]).reset_index(drop=True), totals.reset_index()


def moves(now, before):
    """(the largest changes in one quarter, how many stocks each thing happened to). Options are left out.

    amount is what the shares that came or went were worth at the end of the quarter, or before it for a stock that was sold out."""
    out = beside(now, before)
    out = out[out["kind"].eq(STOCK)]
    did = action(out)
    counts = {name: int(did.eq(what).sum()) for name, what in COUNTS.items()}
    out = out.assign(amount=amount(out).abs())[did.isin(COUNTS.values())]
    return out.nlargest(KEPT_MOVES, "amount").reset_index(drop=True), counts


def action(table):
    """What happened to each holding since the quarter before, in one word."""
    now, before = table["shares"], table["sharesBefore"]
    change = now / before - 1
    picks = np.select([before.isna(), now.eq(0), before.eq(0), change > SAME, change < -SAME], ["", SOLD, NEW, ADDED, TRIMMED], HELD)
    return pd.Series(picks, index=table.index, dtype=object)


def change(table):
    """The change in the number of shares, as a fraction. Empty for new holdings, for those that stayed the same, and
    for a stake that was next to nothing before, where the percentage would say nothing."""
    moved = (table["shares"] / table["sharesBefore"] - 1).where(table["sharesBefore"] > 0)
    return moved.where((moved.abs() > SAME) & (moved <= MOST_CHANGE))


def amount(table):
    """What the shares that came or went were worth: at the price now, or before for a stock that was sold out. Below zero for a sale."""
    price = (table["value"] / table["shares"]).where(table["shares"] > 0, table["valueBefore"] / table["sharesBefore"])
    return (table["shares"] - table["sharesBefore"]) * price


def tiles(sizes, width, height):
    """(left, top, width, height) for each size, largest first, so that they fill a rectangle by area and stay close to squares."""
    scale, left, top, out, waiting = width * height / sum(sizes), 0.0, 0.0, [], [float(size) for size in sizes]

    def longest(row, side):
        thick = sum(row) * scale / side
        return max(max(thick / (size * scale / thick), size * scale / thick / thick) for size in row)

    while waiting:
        side, count = min(width, height), 1
        while count < len(waiting) and longest(waiting[:count + 1], side) <= longest(waiting[:count], side):
            count += 1
        row, waiting = waiting[:count], waiting[count:]
        thick, at = sum(row) * scale / side, 0.0
        for size in row:
            long = size * scale / thick
            out.append((left, top + at, thick, long) if width >= height else (left + at, top, long, thick))
            at += long
        if width >= height:
            left, width = left + thick, width - thick
        else:
            top, height = top + thick, height - thick
    return out


def latest(quarters):
    """Each investor's newest quarter, one row per investor."""
    return quarters.sort_values("quarter").drop_duplicates("investor", keep="last").set_index("investor")


def common(quarters):
    """The quarter that most investors' newest reports are about. A few report weeks before the last day, and until most of them have,
    the pages stay with the quarter before, so that a handful doesn't speak for all."""
    return latest(quarters)["quarter"].mode().max()


def comparable(quarters):
    """The investors behind the shared lists: those whose newest report is on the common quarter and who choose single companies."""
    last = latest(quarters)
    return last.index[last["quarter"].eq(common(quarters)) & last["positions"].le(PICKY)]


def shared(holdings, investors):
    """One row per stock: how many of these investors own it and what they did with it."""
    table = holdings[holdings["investor"].isin(investors) & holdings["kind"].eq(STOCK) & holdings["ticker"].ne("")]
    did = action(table)
    names = table.assign(owner=table["investor"].where(table["shares"] > 0), bet=table["weight"].ge(BIG_BET),
                         new=did.eq(NEW), bought=did.isin([NEW, ADDED]), sold=did.isin([TRIMMED, SOLD]), out=did.eq(SOLD))
    out = names.groupby("ticker").agg(owners=("owner", "nunique"), new=("new", "sum"), bought=("bought", "sum"), sold=("sold", "sum"),
                                      out=("out", "sum"), bets=("bet", "sum"), value=("value", "sum"), weight=("weight", "max"))
    return out.assign(net=out["bought"] - out["sold"])


# A list of stocks: its title, what it says, the column that ranks it and the fewest investors that count
SCREENS = {
    "owned": ("Most Owned", "Stocks that the most of these investors own.", "owners", 2),
    "bought": ("Most Bought", "More of them bought than sold last quarter, counting new and larger stakes.", "net", 2),
    "new": ("New Stakes", "Stocks that several of them bought for the first time last quarter.", "new", 2),
    "bets": ("Biggest Bets", "Stocks that make up 5% or more of an investor's reported stocks.", "bets", 2),
    "sold": ("Most Sold", "More of them sold than bought last quarter.", "net", 2),
}


def screen(table, key, most=50):
    """The stocks of one list, best first."""
    _, _, column, least = SCREENS[key]
    ranked = table.assign(rank=-table[column] if key == "sold" else table[column])
    ranked = ranked[ranked["rank"] >= least]
    return ranked.sort_values(["rank", "owners", "value"], ascending=False).head(most).drop(columns="rank")


MOVED_MUCH = 0.1  # a price that moved this much since the reports is worth a headline


def story_of_the_day(together, moved, turn, most=8):
    """(ticker, "bought" or "sold", what the headline is about): another stock each trading day, first one that they bought, then one
    that they sold. turn counts the trading days, see home_stories.turn. None if the lists are empty.

    What it is about: "price" when that moved much since the quarter's end, "all" when nobody did the opposite, "more" when more did
    this than the opposite. A stock that comes back a few weeks later gets the next of those that are true."""
    sides = [[(ticker, side) for ticker in screen(together, side, most).index] for side in ("bought", "sold")]
    line = [found for pair in itertools.zip_longest(*sides) for found in pair if found]
    if not line:
        return None
    ticker, side = line[turn % len(line)]
    true = ["all" if together.at[ticker, "sold" if side == "bought" else "bought"] == 0 else "more"]
    if abs(moved.get(ticker, 0)) >= MOVED_MUCH:
        true.append("price")
    return ticker, side, true[(turn // 2 + turn // len(line)) % len(true)]


def owners_of(holdings, ticker):
    """Which of the investors own a stock, the largest stake first."""
    found = holdings[holdings["ticker"].eq(ticker) & holdings["kind"].eq(STOCK) & (holdings["shares"] > 0)]
    return found.assign(action=action(found), change=change(found)).sort_values("value", ascending=False)


def closest(holdings, investors, key, most=4, least=0.05):
    """The investors whose portfolio is most like that of key: [(investor, share, tickers)]. share is how much of the two portfolios
    is the same money in the same stocks, from 0 to 1, and tickers has the stocks that add the most to it."""
    table = holdings[holdings["investor"].isin(investors) & holdings["kind"].eq(STOCK) & holdings["ticker"].ne("") & (holdings["shares"] > 0)]
    parts = table.pivot_table(index="ticker", columns="investor", values="weight", aggfunc="sum").fillna(0)
    if key not in parts:
        return []
    same = parts.drop(columns=key).clip(upper=parts[key], axis=0)
    share = same.sum().sort_values(ascending=False).head(most)
    return [(who, float(part), same[who][same[who] > 0].nlargest(3).index.tolist()) for who, part in share.items() if part >= least]


def since(holdings, moved, least=0.9):
    """How much the stocks of each investor's report moved since, as a fraction, if nothing was bought or sold: one value per investor.

    moved has the change of each ticker. Empty for an investor whose stocks with a known price are less than least of the portfolio."""
    table = holdings[holdings["kind"].eq(STOCK) & (holdings["shares"] > 0)]
    change = table["ticker"].map(moved)
    known = table["weight"].where(change.notna())
    by = table["investor"]
    counted = known.groupby(by).sum()
    return ((known * change).groupby(by).sum() / counted).where(counted >= least)


def due(quarter, trades_on):
    """The last day for the reports on a quarter: 45 days after its end, or the next working day."""
    day = pd.Timestamp(quarter) + pd.Timedelta(days=45)
    while not trades_on(day):
        day += pd.Timedelta(days=1)
    return day
