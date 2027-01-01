"""The numbers of the Markets page's Research tab: what an index hides, how the signals of a sector disagree, where warnings
gather, what followed weeks like this one, and what happened beside the big moves. No Streamlit, no network and no files.

Every part returns None or an empty table when there is too little to go on, and the page then leaves that part out. Nothing
here is a forecast, and nothing says what to buy.
"""

import numpy as np
import pandas as pd

PERIODS = {"Day": 1, "Week": 5, "Month": 21, "3 Months": 63}  # trading days
CALENDAR = {"Month": 1, "3 Months": 3}  # those that start on the same day of an earlier month, as on every other page
QUARTER, MONTH, WEEK = 63, 21, 5
GAP = 5  # days without a price that the last one stands in for, such as a local holiday
LEAST_STOCKS = 50
ANALYSTS = 3  # who have to follow a company before a change of its forecast counts
LEAST_CHECKED = 20  # companies in an industry of the warning map
NOT_A_WARNING = "dilution"  # selling new shares is how young drug makers pay their bills, so it says little about a sector
UNCHECKED = "Financials"  # banks and insurers get only the check on new shares
LEAST_WEEKS = 30
BINS = np.array([-np.inf, *np.arange(-.10, .11, .02), np.inf])
SIZES = ((50, "50 Largest"), (200, "Next 200"), (250, "Next 250"), (None, "All Others"))


# ---------------------------------------------------------------- under the surface

def periods(dates):
    """{name: trading days} up to the last of these days. A period that begins before the first day is left out."""
    ago = lambda months: len(dates) - dates.searchsorted(dates[-1] - pd.DateOffset(months=months), side="right")
    found = {name: ago(CALENDAR[name]) if name in CALENDAR else days for name, days in PERIODS.items()}
    return {name: days for name, days in found.items() if days < len(dates)}


def returns(prices, days):
    """Each stock's change over so many trading days, without the stocks that have no price on either end."""
    filled = prices.ffill(limit=GAP)
    return (filled.iloc[-1] / filled.iloc[-1 - days] - 1).dropna() if len(filled) > days else pd.Series(dtype=float)


def surface(prices, index, days, equal=None):
    """What an index did over some days against its stocks, or None.

    prices are the closes of its stocks, index those of a fund that follows it, and equal those of a fund that holds the same
    amount of each. Without that fund the middle stock stands in for it.
    """
    index = index.dropna()
    if not len(index) or len(prices) <= days:
        return None
    prices = prices.ffill(limit=GAP)
    index = index.reindex(prices.index).ffill(limit=GAP)
    moves = returns(prices, days)
    start = -1 - days
    if len(moves) < LEAST_STOCKS or index.iloc[[start, -1]].isna().any():
        return None
    line = index.iloc[start:] / index.iloc[start] - 1
    if equal is not None:
        equal = equal.reindex(prices.index).ffill(limit=GAP)
        if equal.iloc[[start, -1]].isna().any():
            return None
        other = equal.iloc[start:] / equal.iloc[start] - 1
    else:
        held = prices[moves.index].iloc[start:]
        other = (held / held.iloc[0]).median(axis=1) - 1
    return {
        "days": days, "since": prices.index[start], "until": prices.index[-1], "index": float(line.iloc[-1]), "other": float(other.iloc[-1]),
        "up": int((moves > 0).sum()), "total": len(moves), "line": line.ffill().tolist(), "other_line": other.ffill().tolist(),
    }


def surprise(found):
    """How far the stocks went against their index, from 0. It picks the period that the page opens with."""
    share = found["up"] / found["total"]
    against = (.5 - share if found["index"] > 0 else share - .5) if abs(found["index"]) >= .001 else 0
    return max(against, 0)


def contributions(moves, sizes, index):
    """What each stock added to or took off an index that weighs by size, in points, largest first in the index's direction.

    It is an estimate from what the companies are worth today, so it is empty when the sum is far from what the index did."""
    sizes = sizes.reindex(moves.index)
    before = (sizes / (1 + moves)).where(moves > -1)
    points = (before * moves / before.sum()).dropna() * 100
    if not len(points) or abs(points.sum() - index * 100) > min(max(.15, abs(index) * 25), 1):
        return pd.Series(dtype=float)
    return points.sort_values(ascending=index < 0)


def by_size(moves, sizes):
    """How many stocks rose among the largest companies, the next largest and so on: [(name, stocks, share up, middle move)]."""
    order = moves.reindex(sizes.reindex(moves.index).dropna().sort_values(ascending=False).index)
    out, at = [], 0
    for count, name in SIZES:
        group = order.iloc[at:at + count] if count else order.iloc[at:]
        at += count or 0
        if len(group):
            out.append((name, len(group), float((group > 0).mean()), float(group.median())))
    return out


# ---------------------------------------------------------------- signals of each sector

def _by(values, sector, how):
    return getattr(values.groupby(sector.reindex(values.index)), how)()


def warned(summary, flags):
    """(whether each checked company has a warning, the warnings that count)."""
    flags = flags[flags["flag"].ne(NOT_A_WARNING)]
    checked = summary.loc[summary["status"].ne("unavailable")]
    return pd.Series(checked.index.isin(flags["ticker"]), index=checked.index), flags


def sector_warnings(table, summary, flags):
    has, _ = warned(summary, flags)
    sector = table["sector"]
    out = pd.DataFrame({"warn": _by(has, sector, "mean"), "warned": _by(has, sector, "sum"), "checked": _by(has, sector, "size")})
    return out.where(out["checked"] >= LEAST_CHECKED).drop(index=UNCHECKED, errors="ignore")


def sector_forecasts(table):
    known = table.loc[table["forecastAnalysts"].ge(ANALYSTS), ["sector", "forecastChange"]].dropna()
    raised = known["forecastChange"].round(3).gt(0)
    return pd.DataFrame({"raised": raised.groupby(known["sector"]).mean(), "followed": known.groupby("sector").size()})


def investor_moves(moves, table):
    """The newest quarter's moves of the followed investors, with net for the dollars that went in or, below zero, out."""
    newest = moves[moves["quarter"].eq(moves["quarter"].max()) & moves["ticker"].isin(table.index)]
    return newest.assign(net=np.sign(newest["shares"] - newest["sharesBefore"].fillna(0)) * newest["amount"], sector=newest["ticker"].map(table["sector"]))


def insider_companies(trades, table, today, days=30):
    """The trades of the past days, each once. Two owners who report the same trade together are one."""
    since = f"{pd.Timestamp(today) - pd.Timedelta(days=days):%Y-%m-%d}"
    recent = trades[trades["date"].ge(since) & trades["ticker"].isin(table.index)]
    recent = recent.drop_duplicates(["ticker", "date", "kind", "shares", "price"])
    return recent.assign(sector=recent["ticker"].map(table["sector"]))


def option_money(sessions, table, days=5):
    """Dollars of unusual option trades by stock over the newest finished days. sessions are those of option_activity.py."""
    newest = sorted(sessions, key=lambda session: session["day"])[-days:]
    rows = [(row[1], (row[5] or 0) * (row[7] or 0) * 100) for session in newest for row in session["rows"]]
    money = pd.DataFrame(rows, columns=["ticker", "money"]).groupby("ticker")["money"].sum()
    return money[money.index.isin(table.index)].sort_values(ascending=False)


def sectors(table, core, summary=None, flags=None, moves=None, trades=None, options=None):
    """One row per sector. table has every stock and core the ones whose prices count, both by ticker."""
    known = core[core["sector"].notna() & core["sector"].ne("Unknown")]
    groups = known.groupby("sector")
    out = pd.DataFrame({
        "stocks": groups.size(), "price": groups["return3m"].median(), "sales": groups["quarterSalesGrowth"].median(),
        "above": groups["overAverage200"].agg(lambda over: over.gt(0).sum() / max(over.notna().sum(), 1)),
    })
    out = out[out["stocks"] >= 5].join(sector_forecasts(table))
    if summary is not None:
        out = out.join(sector_warnings(table, summary, flags))
    if moves is not None and len(moves):
        out = out.join(moves.groupby("sector")["net"].sum().rename("invested")).join(moves.groupby("sector")["amount"].sum().rename("moved"))
    if trades is not None and len(trades):
        for name, kind in (("buying", "Buy"), ("selling", "Sale")):
            out[name] = trades[trades["kind"].eq(kind)].groupby("sector")["ticker"].nunique().reindex(out.index, fill_value=0)
    if options is not None and len(options):
        out["options"] = _by(options, table["sector"], "sum").reindex(out.index, fill_value=0.0)
    return out


def scores(rows):
    """Each signal of each sector from -1 for a bad sign to 1 for a good one. It colors the table and finds what disagrees.

    Insiders sell for many reasons, so more sellers than buyers is no sign at all. Option money can bet either way, so it has none."""
    out = pd.DataFrame(index=rows.index)
    out["price"] = rows["price"] / .12
    out["raised"] = (rows["raised"] - .5) / .3
    if "invested" in rows:
        out["invested"] = rows["invested"] / rows["moved"] / .25
    if "buying" in rows:
        out["insiders"] = ((rows["buying"] / rows["selling"].clip(lower=1) - 1) * 1.6 + .3).where(rows["buying"] > rows["selling"], 0)
    else:
        out["sales"] = rows["sales"] / .3
        out["above"] = (rows["above"] - .5) / .4
    if "warn" in rows:
        usual = (rows["warned"].sum() / rows["checked"].sum()) if rows["checked"].sum() else 0
        out["warn"] = -((rows["warn"] - usual / 2) / max(usual, .01)).clip(lower=0)
    return out.clip(-1, 1)


def disagreement(score):
    """The best and the worst sign of one sector, as (name, name). The page opens with the sector where they are furthest apart."""
    known = score.dropna()
    return known.idxmax(), known.idxmin()


def most_divided(score):
    apart = score.max(axis=1).clip(lower=0) + (-score.min(axis=1)).clip(lower=0)
    both = score.max(axis=1).gt(.15) & score.min(axis=1).lt(-.15)
    return apart.where(both, apart / 4).idxmax()


# ---------------------------------------------------------------- the warning map

def warning_map(table, summary, flags, today, rows=4):
    """The industries where the most companies have a warning, or None.

    recent holds the companies with a warning that is new in the past 30 days, largest first. It is None where the first day
    of a warning isn't known, as in India."""
    has, counted = warned(summary, flags)
    has = has[has.index.isin(table.index[table["sector"].ne(UNCHECKED)])]
    if has.empty:
        return None
    industry = table["industry"].reindex(has.index)
    groups = pd.DataFrame({"share": has.groupby(industry).mean(), "warned": has.groupby(industry).sum(), "checked": has.groupby(industry).size()})
    groups = groups[groups["checked"] >= LEAST_CHECKED].sort_values("share", ascending=False).head(rows)
    if groups.empty:
        return None
    recent = None
    if "since" in counted and counted["since"].notna().any():
        new = counted.loc[pd.to_datetime(counted["since"], errors="coerce") >= pd.Timestamp(today) - pd.Timedelta(days=30), "ticker"].unique()
        recent = table["marketCap"].reindex([ticker for ticker in new if ticker in has.index]).sort_values(ascending=False).index.tolist()
    return {"groups": groups, "usual": float(has.mean()), "recent": recent}


# ---------------------------------------------------------------- weeks like this one

def weeks_like_this(closes):
    """What an index did in the month after weeks that were as strong or as weak as the last one, or None.

    Two weeks that count start at least a month apart, because one storm would count many times otherwise. A move of less than
    1% is a quiet week, and then all quiet weeks count.
    """
    closes = closes.dropna()
    if len(closes) < 1000:
        return None
    week, after = closes / closes.shift(WEEK) - 1, closes.shift(-MONTH) / closes - 1
    now = float(week.iloc[-1])
    kind = "quiet" if abs(now) < .01 else "strong" if now > 0 else "weak"
    alike = {"quiet": week.abs() < .01, "strong": week >= now - 1e-9, "weak": week <= now + 1e-9}[kind]
    chosen, last = [], -MONTH
    for place in np.flatnonzero(alike.to_numpy() & after.notna().to_numpy()):
        if place - last >= MONTH:
            chosen.append(place)
            last = place
    if len(chosen) < LEAST_WEEKS:
        return None
    found, usual = after.iloc[chosen], float(after.dropna().gt(0).mean())
    share = float(found.gt(0).mean())
    unsure = 2 * (usual * (1 - usual) / len(found)) ** .5  # a gap smaller than this can be chance
    return {
        "move": now, "kind": kind, "count": len(found), "since": int(closes.index[0].year), "share": share, "usual": usual, "middle": float(found.median()),
        "bins": np.histogram(found, BINS)[0].tolist(), "differs": 0 if abs(share - usual) < unsure else 1 if share > usual else -1,
    }


def rarity(closes, move, years=10):
    """In how many trading days one came with a move at least this large in the same direction. 0 if none did, and None for a
    day without a real move or an index without enough past."""
    moves = closes.dropna().pct_change().iloc[-252 * years:].dropna()
    if len(moves) < 1000 or abs(move) < .0005:
        return None
    alike = int((moves >= move - 1e-6).sum() if move > 0 else (moves <= move + 1e-6).sum())
    return len(moves) / alike if alike else 0


# ---------------------------------------------------------------- beside the big moves

def big_moves(table, filings=None, headlines=None, since=None, least=2e9, rows=5, busy=2.0):
    """The largest moves of the newest day beside which something was found: a filing, a headline or heavy trading.

    table is market_today.stock_table(). filings and headlines map a ticker to the newest of each. Only stocks with one of
    the three are listed, so a stock that isn't here may still have had news."""
    filings, headlines = filings or {}, headlines or {}
    large = table[table["marketCap"].ge(least) & table["change"].abs().ge(.01)]
    large = large[large["timesNormal"].ge(busy) | large.index.isin(filings) | large.index.isin(headlines)]
    large = large.reindex(large["change"].abs().sort_values(ascending=False, kind="stable").index).head(rows)
    return [{
        "ticker": ticker, "company": row.company, "change": float(row.change), "times": float(row.timesNormal) if row.timesNormal >= busy else None,
        "filing": filings.get(ticker), "headline": headlines.get(ticker),
    } for ticker, row in large.iterrows()]
