"""What all companies of the S&P 500 earn, pay out and cost together, for the Fundamental side of the index's chart.

Pure logic: no Streamlit, no network, no file access. An index files no reports of its own, and S&P does not let others
publish its figures, so these are added up from the companies' own reports to the SEC. fetch_index_figures.py saves a row
for each month's end, and trends() turns them into the lists that the chart draws, in the shape of fundamentals.trends().

A P/E of the whole is the value of all companies divided by what all of them earned, losses included. Checked on 2026-12-31
against published figures of the index: every year from 2017 to 2025 within about 6%.
"""

import numpy as np
import pandas as pd

SYMBOL = "^GSPC"
FIRST = "2017-01-31"  # before this too many of the companies of that time are missing
COLUMNS = ["date", "members", "used", "pe", "dividendYield"]
YEAR_WAIT, QUARTER_WAIT = 60, 45  # days after its end until nearly everybody has reported a year or a quarter
OLDEST = 500  # days after which a report no longer counts
FEWEST = .7  # share of the companies with figures, or a month is left out
MONEY = ["netIncome", "dividends"]


def twelve_months(statements):
    """What each company earned and paid out in a year, by the end of that year: its yearly reports, the newest 12 months and any four quarters in a row."""
    years = statements[statements["kind"].isin(["year", "ttm"])]
    quarters = statements[statements["kind"] == "quarter"].sort_values(["ticker", "periodEnd"]).drop_duplicates(["ticker", "periodEnd"])
    by_ticker = quarters.groupby("ticker")
    sums = quarters[["ticker", "periodEnd", "shares"]].assign(
        kind="quarters", netIncome=by_ticker["netIncome"].transform(lambda own: own.rolling(4).sum()), dividends=by_ticker["dividends"].transform(lambda own: own.rolling(4, min_periods=1).sum()))
    in_a_row = (quarters["periodEnd"] - by_ticker["periodEnd"].shift(3)).dt.days.between(255, 290)
    both = pd.concat([years[["ticker", "periodEnd", "shares", "kind", *MONEY]], sums[in_a_row & sums["netIncome"].notna()]], ignore_index=True)
    both["known"] = both["periodEnd"] + pd.to_timedelta(np.where(both["kind"] == "year", YEAR_WAIT, QUARTER_WAIT), unit="D")
    return both.sort_values("periodEnd", kind="stable").drop_duplicates(["ticker", "periodEnd"])


def by_month(statements, closes, members_on, same_company=None):
    """A row for each month's end. closes are quoted prices by month and ticker, members_on(date) gives the tickers of the index on that day,
    and same_company maps tickers to a number that two kinds of one company's shares have in common."""
    known, rows = twelve_months(statements), []
    for date in closes.index[closes.index >= FIRST]:
        members = set(members_on(date))
        own = known[known["ticker"].isin(members) & (known["known"] <= date) & (known["periodEnd"] > date - pd.Timedelta(days=OLDEST))].groupby("ticker").last()
        own["value"] = closes.loc[date].reindex(own.index) * own["shares"]
        own = own.dropna(subset=["value", "netIncome"])
        if same_company is not None:
            number = same_company.reindex(own.index)
            own = own[~(number.notna() & number.duplicated())]
        if not members or len(own) < FEWEST * len(members) or own["netIncome"].sum() <= 0:
            continue
        value = own["value"].sum()
        rows.append((date, len(members), len(own), value / own["netIncome"].sum(), own["dividends"].abs().sum() / value))
    return pd.DataFrame(rows, columns=COLUMNS)


def _seconds(dates):
    return pd.DatetimeIndex(dates).as_unit("s").astype("int64").tolist()


def _plain(values):
    return [float(f"{value:.6g}") if np.isfinite(value) else None for value in values]


def trends(table, closes, rates):
    """The figures for the browser, or None. closes are the index's daily closes, rates the 10-year rate by day in percent.

    What a share of the index earned is its price divided by the P/E. A year's profit is known at the end of March after it."""
    closes, rates = closes.dropna(), rates.dropna()
    if closes.empty or table.empty or rates.empty:
        return None
    closes = pd.Series(closes.to_numpy(), pd.DatetimeIndex(closes.index).tz_localize(None).normalize())
    table = table.set_index(pd.DatetimeIndex(table["date"]))
    level = closes.asof(table.index)
    table = table.assign(profit=level / table["pe"], paid=level * table["dividendYield"])[level.notna()]
    if table.empty:
        return None
    newest, today = table.iloc[-1], closes.index[-1]
    if today > table.index[-1]:  # this month so far, at today's price
        now = pd.DataFrame({"pe": closes.iloc[-1] / newest["profit"], "dividendYield": newest["paid"] / closes.iloc[-1]}, index=[today])
        monthly = pd.concat([table[["pe", "dividendYield"]], now])
    else:
        monthly = table[["pe", "dividendYield"]]
    march = table[(table.index.month == 3) & (table.index.year > pd.Timestamp(FIRST).year)]
    ends = [pd.Timestamp(year - 1, 12, 31) for year in march.index.year]
    last = (table.index[-1] - pd.Timedelta(days=QUARTER_WAIT)).to_period("Q").start_time - pd.Timedelta(days=1)  # the newest quarter that everybody has reported
    newer = not ends or last > ends[-1]
    return {
        "yearly": {"t": _seconds([*ends, *([last] if newer else [])]), "latest": bool(newer), "values": {"indexProfit": _plain([*march["profit"], *([newest["profit"]] if newer else [])])}},
        "quarterly": {"t": [], "latest": False, "values": {}},
        "monthly": {"t": _seconds(monthly.index), "values": {
            "indexPe": _plain(monthly["pe"]), "indexYield": _plain(monthly["dividendYield"]), "tenYear": _plain(rates.sort_index().asof(monthly.index) / 100)}},
        "whole": {"used": int(newest["used"]), "members": int(newest["members"])},
    }
