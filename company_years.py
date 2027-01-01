"""The figures behind a company's one-page report: its years side by side, its price in each month and what buyers used to pay for its profit.

Pure logic: no Streamlit, no network, no file access. company_sheet.py puts it on the page. The figures come from the company's own reports to
the SEC (filed_history.py), prices and dividends from price_bars.py. A figure that can't be read stays blank and is never a zero.
"""

import math
from typing import NamedTuple

import numpy as np
import pandas as pd

import filed_history as history
import statement_sheets as statements

MOST = 17  # years
FEWEST = 2
OLD = 550  # days since the newest fiscal year ended
TURNS = (0, 6, -6)  # days that the turn of a year can move for dividends
SAME_COUNT = (0.4, 2.5)  # all shares against those of the reports. Outside, one of them counts another class, or a split isn't in both
MANY_PE = 6  # years with a profit, from which a usual P/E can be told
MOST_PE = 60  # a middle P/E above this comes from years with hardly any profit
HIGH_PE = 300
NORMAL, BANK, PLAIN, LANDLORD = "normal", "bank", "plain", "landlord"
MATTERS = 0.05
LOG_ROOM = 1.08


class Price(NamedTuple):
    closes: pd.Series  # as they were quoted, without splits
    months: pd.DataFrame  # open, high, low and close of each month, the same way
    total: pd.Series  # the closes with dividends


def quoted(bars, paid):
    """Daily bars as they were quoted. The saved ones have the dividends taken out: each one lowered every price before it by its share of the price."""
    close, days = bars["close"].to_numpy(dtype=float), bars.index
    added = {}
    for day, amount in paid.items():
        at = days.searchsorted(day)
        if 0 < at < len(days):
            added[at] = added.get(at, 0) + amount
    left, factor, last = np.ones(len(days)), 1.0, len(days)
    for at in sorted(added, reverse=True):
        left[at:last], last = factor, at
        factor *= 1 - added[at] / (close[at - 1] / factor + added[at])
    left[:last] = factor
    return bars[["open", "high", "low", "close"]].div(left, axis=0)


def price_of(bars, paid):
    """The Price of a stock, or None without bars. paid is what one share was paid by day, or None if that isn't known."""
    if not len(bars):
        return None
    days = quoted(bars, paid if paid is not None else pd.Series(dtype=float))
    months = days.groupby(days.index.to_period("M")).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return Price(days["close"], months, bars["close"])


def kind_of(rows, landlord=False):
    """Which figures say something about a company: those of a landlord, a bank, an insurer or fund manager, or the usual ones."""
    return LANDLORD if landlord else BANK if statements.is_bank(rows) else PLAIN if statements.is_plain(rows) else NORMAL


def named(end):
    """The year that a fiscal year is called by. One that ends in the first days of a month belongs to the month before."""
    return (end - pd.Timedelta(days=5)).year


def _whole(rows, part):
    """Where a part is known, or too small in other years to matter."""
    return rows[part].notna() | ~(rows[part].abs().median() > MATTERS * rows["assets"])


def years_of(ready, landlord=False):
    """(the last years, oldest first, with what is worked out from them, the kind of company), or None if there are too few or they are old.
    A year that is missing between two others has a blank row."""
    rows = ready[history.YEAR, False]
    rows = rows[rows[["sales", "netIncome", "assets"]].notna().any(axis=1)].reset_index(drop=True)
    known = np.flatnonzero(rows[["sales", "netIncome"]].notna().any(axis=1).to_numpy())
    if not len(known):
        return None
    rows = rows.iloc[known[0]:].reset_index(drop=True)
    kind = kind_of(rows, landlord)
    # Years from before a large part of the business was sold can't be held against the later ones
    told = ready[history.YEAR, True].drop_duplicates("end").set_index("end")["sales"]  # in each year's own report
    told = rows["end"].map(told).astype(float)
    rows["same"] = np.arange(len(rows)) >= history.comparable_from(pd.DataFrame({"sales": rows["sales"].astype(float), "salesFirst": told}))
    rows["restated"] = (rows["sales"].astype(float) - told).abs() > history.BROKEN * told.abs()
    if kind == NORMAL:
        rows = statements.with_operating(rows)
    figures = [name for name in history.FIGURES if name in rows]
    rows[figures] = rows[figures].astype(float)
    sales, equity = rows["sales"].where(rows["sales"] > 0), rows["equity"].where(rows["equity"] > 0)
    rows["freeCash"] = rows["operatingCash"] - rows["capitalSpending"]
    rows["operatingMargin"], rows["netMargin"] = rows["operatingIncome"] / sales, rows["netIncome"] / sales
    rows["onEquity"] = rows["netIncome"] / equity
    money = rows["equity"] + rows["debt"]
    rows["onCapital"] = rows["operatingIncome"] / money.where(money > 0)
    rows["cushion"] = rows["equity"] / rows["assets"]
    rows["liquid"] = (rows["cash"] + rows["shortInvestments"].fillna(0) + rows["longInvestments"].fillna(0)).where(_whole(rows, "shortInvestments") & _whole(rows, "longInvestments"))
    parts, before = [], None
    for at in range(len(rows)):
        end = rows["end"].iloc[at]
        gap = round((end - before).days / 365.25) - 1 if before is not None else 0
        parts += [pd.DataFrame({"end": [before + pd.DateOffset(years=n)]}) for n in range(1, gap + 1)]
        parts.append(rows.iloc[[at]])
        before = end
    rows = pd.concat(parts, ignore_index=True).tail(MOST).reset_index(drop=True)
    return (rows, kind) if len(rows) >= FEWEST else None


def dividends_of(ends, paid, first):
    """(dividends for one share, the middle payment) of each fiscal year, or NaN from before the first day with a price.

    A payer whose day falls around the turn of the year can have 11 payments in one year and 13 in the next, which would look like a cut.
    So the turn is moved by up to a week where that gives the years more even numbers."""
    starts = [ends.iloc[at - 1] if at else end - pd.DateOffset(years=1) for at, end in enumerate(ends)]
    best = None
    for days in TURNS:
        move = pd.Timedelta(days=days)
        parts = [paid[(paid.index > start + move) & (paid.index <= end + move)] for start, end in zip(starts, ends)]
        counts = [len(part) for part in parts]
        uneven = sum(one != two for one, two in zip(counts, counts[1:]))
        if best is None or uneven < best[0]:
            best = uneven, parts
    known = [len(part) > 0 or first <= start + pd.Timedelta(days=40) for part, start in zip(best[1], starts)]
    return ([part.sum() if one else np.nan for part, one in zip(best[1], known)], [part.median() if len(part) else 0.0 if one else np.nan for part, one in zip(best[1], known)])


def cuts(rows):
    """Whether dividends fell in each year. Both the sum and the middle payment have to fall, as a special dividend raises the year before.
    A business that was given away took its part of the dividend along, which is no cut."""
    paid, each = rows["dividend"] / rows["away"], rows["payment"] / rows["away"]
    return pd.Series([bool(one < .98 * two and three < .98 * four) for one, two, three, four in zip(paid, paid.shift(), each, each.shift())], index=rows.index)


def with_prices(rows, price, paid, counts_all, splits=None):
    """Adds the share price at each year's end, the P/E, dividends and the figures for one share. counts_all says whether the reports count all shares.
    Prices and dividends are what was paid for one of today's shares, before businesses were given away; "away" has how much lower charts show them."""
    splits = pd.Series(dtype=float) if splits is None else splits
    gone = history.given_away(splits)
    rows = rows.assign(price=np.nan, dividend=np.nan, payment=np.nan, away=[float(gone[gone.index > end].prod()) for end in rows["end"]])
    if price is not None:
        days = price.closes.index
        last = [days.searchsorted(end, side="right") - 1 for end in rows["end"]]
        rows["price"] = [price.closes.iloc[at] if at >= 0 and (end - days[at]).days <= 10 else np.nan for at, end in zip(last, rows["end"])]
        if paid is not None:
            for day in gone.index:  # the business itself can stand among the dividends too
                paid = paid[abs(paid.index - day) > pd.Timedelta(days=4)]
            rows["dividend"], rows["payment"] = dividends_of(rows["end"], paid, days[0])
    for name in ("price", "dividend", "payment"):
        rows[name] *= rows["away"]
    shares, rows["eps"] = rows["shares"].where(rows["shares"] > 0) if counts_all else np.nan, rows["eps"] if counts_all else np.nan
    rows["freeCashShare"], rows["book"], rows["cashShare"] = rows["freeCash"] / shares, rows["equity"] / shares, rows["operatingCash"] / shares
    rows["counted"] = shares
    rows["pe"] = (rows["price"] / rows["eps"]).where(rows["eps"] > 0)
    rows["pe"] = rows["pe"].mask(rows["away"].ne(1) & rows["restated"].eq(True))  # the price still had the business in it, the profit no longer has
    rows["yield"] = rows["dividend"] / rows["price"]
    nothing = rows["dividend"].eq(0) & rows["dividends"].isna()
    given = rows["dividends"].mask(nothing, 0)
    rows["given"] = given + rows["buybacks"] if rows["buybacks"].notna().any() else given
    return rows


def usual_pe(rows):
    """The middle P/E at the ends of the years with a profit, or NaN where that says nothing."""
    known = rows["pe"][rows["pe"].le(HIGH_PE)]
    middle = float(known.median()) if len(known) >= MANY_PE and rows["eps"].tail(1).gt(0).all() else np.nan
    return middle if middle <= MOST_PE else np.nan


def growth(rows, name, span):
    """Growth a year over the last span years, or NaN where it means nothing."""
    end = rows["end"].iloc[-1]
    away = (end - rows["end"]).dt.days / 365.25
    at = np.flatnonzero((away - span).abs() < .06)
    if not len(at) or not rows["same"].iloc[at[0]:].fillna(True).all():
        return np.nan
    values = rows[name].astype(float)
    whole = history.grew(values.iloc[at[0]], values.iloc[-1], history.least_of(values, name))
    return (1 + whole) ** (1 / span) - 1 if np.isfinite(whole) else np.nan


def spans(rows):
    """The three periods for which growth is given, back to the first year with the businesses of today."""
    same = rows["end"][rows["same"].fillna(True).astype(bool)]
    years = (rows["end"].iloc[-1] - same.iloc[0]).days / 365.25
    return next(some for least, some in ((14.9, (15, 10, 5)), (9.9, (10, 5, 3)), (4.9, (5, 3, 1)), (2.9, (3, 1)), (0, (1,))) if years >= least)


def returned(closes, span):
    """What a stock returned a year with dividends over the last span years, or NaN if it wasn't there yet."""
    if not len(closes):
        return np.nan
    start = closes.index[-1] - pd.DateOffset(years=span)
    if closes.index[0] > start:
        return np.nan
    before = closes[:start].iloc[-1]
    return float((closes.iloc[-1] / before) ** (1 / span) - 1) if before > 0 else np.nan


# ---------------------------------------------------------------- the chart


class Chart(NamedTuple):
    rises: str  # paths
    falls: str
    line: str
    marks: list  # (how far down as a share, the price)
    bands: str
    lines: str


def _steps(low, high):
    """Round prices for the scale, two to five of them."""
    found = [base * 10 ** power for power in range(math.floor(math.log10(low)), math.ceil(math.log10(high)) + 1) for base in (1, 2, 5) if low < base * 10 ** power < high]
    if len(found) > 5:
        found = [one for one in found if f"{one:e}"[0] == "1"] if sum(f"{one:e}"[0] == "1" for one in found) >= 2 else found[::2]
    if len(found) < 2:  # a stock that hardly moved
        size = 10 ** math.floor(math.log10(high - low))
        found = [one for one in np.arange(math.ceil(low / size) * size, high, size)]
        found = found[::max(math.ceil(len(found) / 4), 1)]
    return found[::max(math.ceil(len(found) / 5), 1)]


def chart(rows, months, usual, columns, wide, tall):
    """The price of each month over the columns of the years, on a scale where the same step is the same percentage. None without prices."""
    ends = [end.to_period("M") for end in rows["end"] - pd.Timedelta(days=5)]
    step = wide / columns
    begin = ends[0] - 12
    marks = [begin, *ends]
    newest = months.index[-1] if len(months) else begin
    if columns > len(rows):
        marks.append(max(ends[-1] + 12, newest))
    count = [mark.ordinal for mark in marks]

    def across(ordinal):  # where the end of a month stands
        return float(np.interp(ordinal, count, np.arange(len(count)) * step))
    some = months[(months.index > marks[0]) & (months.index <= marks[-1])]
    some = some[(some > 0).all(axis=1)]
    if len(some) < 6:
        return None
    low, high = float(some["low"].min()), float(some["high"].max())
    points = [(across(end.ordinal), usual * eps) if usual == usual and eps > 0 and low / 4 < usual * eps < high * 4 else None for end, eps in zip(ends, rows["eps"] / rows["away"])]
    values = [value for point in points if point for value in point[1:]]
    low, high = min([low, *values]) / LOG_ROOM, max([high, *values]) * LOG_ROOM

    def down(price):
        return 2 + (math.log(high) - math.log(price)) / (math.log(high) - math.log(low)) * (tall - 4)
    rises, falls = [], []
    for month, one in some.iterrows():
        left, right = across(month.ordinal - 1), across(month.ordinal)
        middle, half = (left + right) / 2, max((right - left) * .31, .5)
        top, bottom = down(max(one["open"], one["close"])), down(min(one["open"], one["close"]))
        bottom = max(bottom, top + .8)
        thin = min(half * .45, .4)
        path = (f"M{middle - thin:.1f} {down(one['high']):.1f}H{middle + thin:.1f}V{max(down(one['low']), bottom):.1f}H{middle - thin:.1f}Z"
                f"M{middle - half:.1f} {top:.1f}H{middle + half:.1f}V{bottom:.1f}H{middle - half:.1f}Z")
        (rises if one["close"] >= one["open"] else falls).append(path)
    line, on = "", False
    for point in points:
        if point:
            line += f"{'L' if on else 'M'}{point[0]:.1f} {down(point[1]):.1f}"
        on = bool(point)
    bands = "".join(f"M{at * step:.1f} 0H{(at + 1) * step:.1f}V{tall}H{at * step:.1f}Z" for at in range(columns) if at % 2 != (columns - 1) % 2)
    prices = _steps(low, high)
    return Chart("".join(rises), "".join(falls), line if "L" in line else "", [(down(one) / tall, one) for one in prices], bands, "".join(f"M0 {down(one):.1f}L{wide} {down(one):.1f}" for one in prices))
