"""What a visitor's money really earned: the yearly return that counts when money went in and came out, dividends and past
sales included, and what the same money would have earned in an index. No Streamlit, no network and no file access.

The yearly return is the money-weighted one, called XIRR in spreadsheets (valuation.money_weighted_return). Buying is money
that goes in. Selling and dividends are money that comes out. What is still owned counts at today's price.

Limits: a dividend counts on the first day on which a buyer no longer got it, a few weeks before it is paid. Taxes and fees are
left out, unless the visitor put them into the cost. A purchase without a date or a cost can't be counted, and neither can a custom
holding, which has no past. The index is bought and sold at the day's closing price, and its dividends are put back into it.
"""

from typing import NamedTuple

import pandas as pd

import portfolio_book as book
import valuation

LEAST_DAYS = 30  # a shorter time says nothing
YEAR = 365.25


class Gains(NamedTuple):
    """Where the gain came from, in money. Each covers only purchases whose cost is known, and spent is what those cost."""

    owned: float
    sold: float
    dividends: float
    spent: float
    sales: int  # past sales with a known cost

    @property
    def total(self):
        return self.owned + self.sold + self.dividends


class Return(NamedTuple):
    """rate and market_rate are for one year, or for the whole time if that is shorter than a year. Each can be None."""

    rate: float | None
    market_rate: float | None
    value: float  # what the counted purchases are worth today
    market_value: float | None  # what the same money in the index would be. Below zero if it would have run out
    first: pd.Timestamp
    days: int
    counted: int  # purchases, past sales included
    purchases: int
    without_dividends: tuple  # tickers whose dividends aren't known


def _dated(purchase):
    return bool(purchase["date"] and purchase["cost"])


def _paid(purchase, payouts, until=None):
    """The dividends of one purchase, by day. Whoever buys on the first day without the dividend doesn't get it, and whoever sells then does."""
    paid = payouts.get(purchase["ticker"])
    if paid is None or paid.empty:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    paid = paid[paid.index > pd.Timestamp(purchase["date"])]
    return (paid if until is None else paid[paid.index <= pd.Timestamp(until)]) * purchase["shares"]


def _counted(lots, sales, prices):
    """(purchases that are still owned, sales) with all that the sums need."""
    return [lot for lot in lots if not book.is_custom(lot) and _dated(lot) and prices.get(lot["ticker"])], [sale for sale in sales if _dated(sale)]


def gains(lots, sales, prices, payouts):
    """The gain on what is owned, on past sales and from dividends, or None without a single cost.

    prices has today's price of each ticker, and payouts maps a ticker to what one share was paid by day. A custom holding counts
    at the visitor's own price.
    """
    price = lambda lot: lot["price"] if book.is_custom(lot) else prices.get(lot["ticker"])
    owned = [(lot["shares"] * lot["cost"], lot["shares"] * price(lot)) for lot in lots if lot["cost"] and price(lot)]
    sold = [(sale["shares"] * sale["cost"], sale["shares"] * sale["soldFor"]) for sale in sales if sale["cost"]]
    if not owned and not sold:
        return None
    held, gone = _counted(lots, sales, prices)
    dividends = sum(float(_paid(lot, payouts).sum()) for lot in held) + sum(float(_paid(sale, payouts, sale["soldOn"]).sum()) for sale in gone)
    difference = lambda pairs: float(sum(now - before for before, now in pairs))
    return Gains(difference(owned), difference(sold), dividends, float(sum(before for before, _ in [*owned, *sold])), len(sold))


def received(lots, prices, payouts):
    """{ticker: the dividends of what is still owned}, counted as in gains(), so that the holdings add up to the total beside them."""
    out = {}
    for lot in _counted(lots, [], prices)[0]:
        out[lot["ticker"]] = out.get(lot["ticker"], 0) + float(_paid(lot, payouts).sum())
    return out


def _rate(flows, days):
    """The yearly return, or that of the whole time if it is shorter, because a good month would look like a miracle over a year."""
    try:
        rate = valuation.money_weighted_return(flows)
    except ValueError:
        return None
    return rate if rate is None or days >= YEAR else (1 + rate) ** (days / YEAR) - 1


def measure(lots, sales, prices, payouts, market, today):
    """A Return, or None if there is no purchase with a cost and a date.

    market is the index by day, with dividends in it if possible, up to today. today is the day of prices.
    """
    held, gone = _counted(lots, sales, prices)
    if not held and not gone:
        return None
    flows = []
    for purchase in [*held, *gone]:
        flows.append((pd.Timestamp(purchase["date"]), -purchase["shares"] * purchase["cost"]))
        flows += _paid(purchase, payouts, purchase.get("soldOn")).items()
    flows += [(pd.Timestamp(sale["soldOn"]), sale["shares"] * sale["soldFor"]) for sale in gone]
    money = pd.DataFrame(flows, columns=["day", "amount"]).groupby("day")["amount"].sum()
    value, today = float(sum(lot["shares"] * prices[lot["ticker"]] for lot in held)), max(pd.Timestamp(today), money.index[-1])
    end = lambda worth: pd.concat([money, pd.Series([worth], index=[today])])
    first = money.index[0]
    days = (today - first).days
    enough = days >= LEAST_DAYS
    # At a price of the index from long after the first purchase, the same money would have missed the start
    theirs = valuation.grown_like(end(value), market) if enough and len(market) and market.index[0] <= first + pd.Timedelta(days=7) else None
    return Return(
        _rate(end(value), days) if enough else None, None if theirs is None else _rate(end(theirs), days), value, theirs, first, days,
        len(held) + len(gone), len(lots) + len(sales),
        tuple(dict.fromkeys(purchase["ticker"] for purchase in [*held, *gone] if payouts.get(purchase["ticker"]) is None)),
    )


def helped(lots, sales, prices, closes, payouts, market, today, start=None):
    """How many dollars each holding put the portfolio ahead of the same money in the index, or behind it, past sales included.

    Without start, every purchase counts from its day and for its cost, by the rules of measure(), so that the differences add up to
    value less market_value there. With start, it counts from that day at its closing price then, or from a later purchase, and what
    was sold before start is left out. closes maps a ticker to its closes with dividends taken out, as in over_time().

    Returns one row per ticker, the most helpful first: money (what went in), gain, indexGain, effect (gain less indexGain), late
    (the first price is from after start, so fewer days count), sold ("all", "part" or "") and lots, the purchases counted.
    """
    if start is None:
        held, gone = _counted(lots, sales, prices)
    else:
        held = [lot for lot in lots if not book.is_custom(lot) and prices.get(lot["ticker"])]
        gone = [sale for sale in sales if pd.Timestamp(sale["soldOn"]) > start]
    week, today = pd.Timedelta(days=7), pd.Timestamp(today)
    traded, rows = {}, []
    index = lambda day: float(market.iloc[max(market.index.searchsorted(pd.Timestamp(day), side="right") - 1, 0)])
    for purchase in [*held, *gone]:
        ticker, late = purchase["ticker"], False
        day, cost = pd.Timestamp(purchase["date"]) if purchase["date"] else None, purchase["cost"]
        if start is not None and (day is None or day <= start or not cost):
            if ticker not in traded:
                past = closes.get(ticker)
                traded[ticker] = as_traded(past, payouts.get(ticker)) if past is not None else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
            past, day = traded[ticker], max(day, start) if day is not None else start
            before = past[past.index <= day]
            if len(before) and before.index[-1] >= day - week:
                cost = float(before.iloc[-1])
            elif len(after := past[past.index > day]):
                late, day, cost = after.index[0] > day + week, after.index[0], float(after.iloc[0])
            else:
                continue
        end = pd.Timestamp(purchase["soldOn"]) if "soldOn" in purchase else None
        if day > (end or today) or not len(market) or market.index[0] > day + week:
            continue
        shares = purchase["shares"]
        back = list(_paid({**purchase, "date": day}, payouts, end).items())
        if end is not None:
            back.append((end, shares * purchase["soldFor"]))
        worth, money, now = shares * prices[ticker] if end is None else 0.0, shares * cost, float(market.iloc[-1])
        # What the index would have left of the same money, with every dollar that came back taken out on its day
        effect = worth - money * now / index(day) + sum(amount * now / index(paid) for paid, amount in back)
        rows.append((ticker, money, worth + sum(amount for _, amount in back) - money, effect, late, end is not None, 1))
    table = pd.DataFrame(rows, columns=["ticker", "money", "gain", "effect", "late", "gone", "lots"])
    table = table.groupby("ticker", sort=False).agg(money=("money", "sum"), gain=("gain", "sum"), effect=("effect", "sum"), late=("late", "any"), every=("gone", "all"), some=("gone", "any"), lots=("lots", "sum"))
    table["indexGain"] = table["gain"] - table["effect"]
    table["sold"] = ["all" if every else "part" if some else "" for every, some in zip(table["every"], table["some"])]
    return table.drop(columns=["every", "some"]).sort_values("effect", ascending=False, kind="stable")


def as_traded(closes, paid):
    """The closing prices as they were, from ones that have dividends taken out of the days before each. Splits stay taken out, as in the visitor's shares.

    A dividend took the same share off every earlier close: 1 - dividend / the last close before it. So that close as it was follows
    from the one on file, from the newest dividend back.
    """
    closes = closes.dropna()
    if paid is None or paid.empty or closes.empty:
        return closes
    days, values, factor = closes.index, closes.to_numpy(dtype=float).copy(), 1.0
    end = len(values)
    for day, amount in paid.sort_index(ascending=False).items():
        at = days.searchsorted(pd.Timestamp(day))  # the first day without the dividend
        if at >= len(values):
            continue  # not yet out of the prices on file
        if at == 0:
            break
        values[at:end] /= factor
        factor, end = factor / (1 + amount * factor / closes.iloc[at - 1]), at
    values[:end] /= factor
    return pd.Series(values, index=days)


def over_time(lots, sales, prices, closes, payouts, market, today):
    """What the counted purchases were worth on each trading day, the same money in the index, and
    the money that went in less what sales brought back: a table with "value", "index" and "paid", and in "flow" what was added
    or, below zero, taken out since the day before.

    It ends on the figures of measure(), with which it shares its arguments and rules. closes maps a ticker to its closes with
    dividends taken out. None if a purchase has no past prices, or if the index begins later than the first purchase.
    """
    held, gone = _counted(lots, sales, prices)
    every = [*held, *gone]
    if not every or market.empty or any(closes.get(purchase["ticker"]) is None or closes[purchase["ticker"]].empty for purchase in every):
        return None
    first, today = min(pd.Timestamp(purchase["date"]) for purchase in every), pd.Timestamp(today)
    if market.index[0] > first:
        return None
    days = market.index[(market.index >= first) & (market.index <= today)]
    if len(days) < 2:
        return None
    real = {ticker: as_traded(closes[ticker], payouts.get(ticker)) for ticker in {purchase["ticker"] for purchase in every}}
    if any(real[purchase["ticker"]].index[0] > max(pd.Timestamp(purchase["date"]), days[0]) + pd.Timedelta(days=7) for purchase in every):
        return None
    worth = {ticker: price.reindex(days.union(price.index)).ffill().bfill()[days] for ticker, price in real.items()}
    for ticker, price in worth.items():
        if prices.get(ticker) and today == days[-1]:
            price.iloc[-1] = prices[ticker]
    value, flows, own = pd.Series(0.0, index=days), [], []
    for purchase in every:
        bought, sold = pd.Timestamp(purchase["date"]), pd.Timestamp(purchase["soldOn"]) if "soldOn" in purchase else None
        owned = (days >= bought) if sold is None else (days >= bought) & (days < sold)
        value += worth[purchase["ticker"]].where(owned, 0.0) * purchase["shares"]
        own.append((bought, purchase["shares"] * purchase["cost"]))
        flows += [(day, -amount) for day, amount in _paid(purchase, payouts, purchase.get("soldOn")).items()]
        if sold is not None:
            own.append((sold, -purchase["shares"] * purchase["soldFor"]))
    by_day = lambda some: pd.DataFrame(some, columns=["day", "amount"]).groupby("day")["amount"].sum()
    money, own = by_day([*own, *flows]), by_day(own).cumsum()
    paid = market.reindex(market.index.union(money.index)).ffill().bfill()[money.index]
    units = (money / paid).cumsum()
    put_in = own.reindex(own.index.union(days)).ffill()[days]
    return pd.DataFrame({"value": value, "index": units.reindex(units.index.union(days)).ffill()[days] * market[days], "paid": put_in, "flow": put_in.diff().fillna(0)})
