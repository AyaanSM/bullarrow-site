"""How fast a company would have to grow to be worth today's price, and what came of such prices before.

No drawing here. The growth that a price needs comes from stock_case.py, so it is the same as on the company's stock page; this page lets a visitor
change its three assumptions. It is arithmetic, not a forecast. data/growth_paths.json has 100 real paths for each group of growth_odds.py, and what
came of past prices. How both were made: docs/growth-odds.md.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import growth_odds as odds
import home_stories
import stock_case as case
import statement_tables as tables
import stock_facts as facts
import tool_data as data
from statements import LATEST, YEAR

FILE = Path(__file__).resolve().parent / "data" / "growth_paths.json"
USUAL_FILE = FILE.with_name("usual_pe.csv")
WANTED, YEARS = round(case.WANTED["us"] * 100), case.YEARS  # what the stock page assumes, and the page's first visit
STEADY = .15  # a year, for the sentence that says the price in years
EARLIER = 6  # of its own years drawn before today
LONG = 60  # years, beyond which a number says nothing
WAS = {"<5": "had grown sales by less than 5% a year", "5-15": "had grown sales by 5% to 15% a year", "15-30": "had grown sales by 15% to 30% a year", "30+": "had grown sales by 30% or more a year"}
MONTH = 21  # trading days, for what the count was a month ago
LARGEST = 50  # companies that the new page shows by their logos
HOLDS = .01  # a year. Growth nearer to zero than this only asks the profit to hold


@st.cache_data
def paths():
    return json.loads(FILE.read_text())


@st.cache_data
def usual_pes():
    return pd.read_csv(USUAL_FILE, index_col="ticker", keep_default_na=False, na_values=[""])["usual"]


def _before(periods, column, now):
    """The company's own past years, oldest first, or nothing where its reports are in another currency or measure something else than today's figure."""
    years = tables.pick(periods, YEAR).tail(EARLIER) if len(periods) else periods
    newest = tables.pick(periods, LATEST)[column].dropna() if len(periods) else ()
    if not len(newest) and len(years):  # the last twelve months are the last full year, which is today's figure then
        newest, years = years[column].tail(1).dropna(), years.iloc[:-1]
    if not len(newest) or not now / 1.5 < newest.iloc[-1] * 1e6 < now * 1.5 or years[column].isna().any():
        return []
    return [float(value) * 1e6 for value in years[column]]


def counted_by(found, row):
    """(what all shares earn, from the same start as the sums, and whether profit or sales are counted). Where little of the sales is kept, profit can grow by any percentage."""
    profit = found.base * facts.number(row, "marketCap") / found.price
    return profit, odds.PROFIT if found.measure == "eps" and profit / float(row["totalRevenue"]) >= odds.LEAST_MARGIN else odds.SALES


def _start(ticker, row, final_pe, margin, today):
    periods = data.load_periods(ticker)
    found = case.asked(row, periods, data.estimates_of(ticker), final_pe, margin, case.WANTED["us"], today, usual_pes().get(ticker, np.nan))
    if found is None:
        return None
    sales, (profit, what) = float(row["totalRevenue"]), counted_by(found, row)
    by_profit = what == odds.PROFIT
    past, counted, expected = found.past, found.counted, found.expected
    if found.measure == "eps" and not by_profit:  # its sales are counted, so its past and the forecasts beside them are those of sales as well
        past, counted = next(((row[name], many) for name, many in (("revenueGrowth5y", 5), ("revenueGrowth3y", 3)) if pd.notna(row.get(name))), (np.nan, 0))
        coming = facts.estimates(data.estimates_of(ticker))
        ahead, last = [year.sales for year in coming if year.forecast and year.sales > 0], next((year.sales for year in coming if not year.forecast), np.nan)
        expected = (ahead[-1] / last) ** (1 / len(ahead)) - 1 if ahead and last > 0 else np.nan
    return {"measure": found.measure, "price": found.price, "base": found.base, "dividend": found.dividend, "margin": found.margin, "usual": found.usual, "past": past, "counted": counted, "expected": expected,
            "adjusted": found.adjusted, "sales": sales, "profit": profit, "reported": profit if found.adjusted else _reported(periods, profit), "what": what, "thin": found.measure == "eps" and not by_profit,
            "before": _before(periods, "netIncome" if by_profit else "revenue", profit if by_profit else sales)}


def _reported(periods, now):
    """The profit of the last twelve months as in the reports. The sums start from profit per share, which times today's shares comes a little off after buybacks."""
    newest = tables.pick(periods, LATEST)["netIncome"].dropna() if len(periods) else ()
    if not len(newest) and len(periods):  # the last twelve months are the last full year
        newest = tables.pick(periods, YEAR)["netIncome"].tail(1).dropna()
    return float(newest.iloc[-1]) * 1e6 if len(newest) and now / 1.15 < newest.iloc[-1] * 1e6 < now * 1.15 else now


@st.cache_data(show_spinner="Working out what each price needs")
def _starts(files, today):
    """For every company the counts can speak for, what the sums start from. A table, so that bullarrow.com can send it to a browser."""
    stocks = data.scan_table()
    table = stocks[~stocks["sector"].isin(odds.LEFT_OUT) & (stocks["totalRevenue"] >= odds.SIZES[0][1])]
    final_pe, margins = case.ordinary_pe(stocks, "us"), {sector: case.ordinary_margin(stocks, sector, "us") for sector in table["sector"].dropna().unique()}
    found = {ticker: _start(ticker, row, final_pe, margins.get(row["sector"], np.nan), pd.Timestamp(today)) for ticker, row in table.iterrows()}
    return final_pe, pd.DataFrame.from_dict({ticker: one for ticker, one in found.items() if one}, orient="index")


def starts():
    """(the middle P/E of large US companies today, the table of what the sums start from)."""
    return _starts((data.modified("stocks"), data.modified("estimates"), data.modified("monthly_closes"), USUAL_FILE.stat().st_mtime_ns), str(pd.Timestamp.now().date()))


def start_of(ticker):
    """(the middle P/E, what the sums of one company start from or None, its line of the table), without working out all the others."""
    stocks = data.scan_table()
    if ticker not in stocks.index:
        return None, None, None
    row = stocks.loc[ticker]
    final_pe = case.ordinary_pe(stocks, "us")
    return final_pe, _start(ticker, row, final_pe, case.ordinary_margin(stocks, row["sector"], "us"), pd.Timestamp.now().normalize()), row


def needed(one, years, wanted, final_pe):
    """The yearly growth that turns today's price into wanted a year, dividends included."""
    return case.needed_growth(one["price"], one["base"], one["dividend"], final_pe, wanted, years)


def pe_of(one):
    """What a buyer pays today for each dollar of the profit that the sums start from."""
    return one["price"] / one["base"]


def years_at(one, growth, wanted, final_pe):
    """How many years of this growth the price already counts on, or None where they never add up. Zero or less means none at all."""
    ahead = math.log((1 + growth) / (1 + wanted - one["dividend"]))
    many = math.log(pe_of(one) / final_pe)
    return 0 if many <= 0 else many / ahead if ahead > 0 and many / ahead <= LONG else None


def _key(what, years, size, past):
    return f"{what}-{years}-{size}-{past or ''}"


def group(what, years, size, past):
    """The counts of growth_odds.py for one kind of company, with those of shrinking in front."""
    whole = odds.group(what, years, size)
    return (whole["past"][past] if past else whole), paths()["below"][_key(what, years, size, past)]


def shares(what, years, size, past):
    """How many of 100 grew at least as fast, for each whole percent from -paths()["low"] on. Faster than the last one counted reads as that one, which is a little too many."""
    counts, below = group(what, years, size, past)
    return [odds.share(count, counts["n"]) for count in [*below, *counts["did"]]]


def reached(what, years, size, past, growth):
    """How many of 100 grew at least this fast, between the whole percents that were counted."""
    return case.share_at(shares(what, years, size, past), -paths()["low"], growth)


def past_of(what, years, size, growth):
    """The key of how fast the company's sales have grown, where that is counted apart. For profit it made no difference."""
    past = odds.past_of(float(growth)) if what == odds.SALES and pd.notna(growth) else None
    return past if past in odds.group(what, years, size)["past"] else None


def like(what, years, size, past):
    """Which companies were counted."""
    return "companies with " + ("more than $10 billion" if past and size in odds.TOP else odds.group_name(what, years, size)) + f" in sales{', which ' + WAS[past] + ',' if past else ''}"


def on_stock_page(found, row):
    """The same count for the stock page and the printed report: (shares, their first percent, which companies, what grew, cases), or None where nothing is counted."""
    size = odds.size_of(facts.number(row, "totalRevenue"))
    if size is None or row.get("sector") in odds.LEFT_OUT or not facts.number(row, "marketCap") > 0:
        return None
    what = counted_by(found, row)[1]
    past = past_of(what, YEARS, size, row.get("revenueGrowth3y"))
    return shares(what, YEARS, size, past), -paths()["low"], like(what, YEARS, size, past), "profit" if what == odds.PROFIT else "sales", group(what, YEARS, size, past)[0]["n"]


def middle(what, years, size, past):
    """The growth that half of those still reporting reached, in whole percent."""
    counts, below = group(what, years, size, past)
    every, there = [*below, *counts["did"]], counts["n"] - counts["gone"]
    return next((at - paths()["low"] for at in range(len(every) - 1, -1, -1) if every[at] >= there / 2), -paths()["low"]) / 100


def lines(what, years, size, past):
    """100 companies, fastest first: (its growth a year or None if it stopped reporting, its size each year after with the start as 100)."""
    return paths()["paths"][_key(what, years, size, past)]


def past_prices(years, growth):
    """(all groups of past prices by the growth they needed, the place of the one that this growth belongs to)."""
    groups = paths()["asked"][str(years)]["groups"]
    return groups, next(at for at, one in enumerate(groups) if one["to"] is None or growth < one["to"])


def most_today(stocks):
    """The ten that need the fastest growth in profit among the 50 most valuable companies, by the rule of the ten past cases: with a steady profit that hasn't just fallen."""
    final_pe, table = starts()
    large = table.loc[[ticker for ticker in stocks["marketCap"].sort_values(ascending=False).index if ticker in table.index][:50]]
    steady = large[(large["measure"] == "eps") & (large["what"] == odds.PROFIT) & np.array([len(before) > 0 and before[-1] <= profit for before, profit in zip(large["before"], large["profit"])])]
    asked = steady.apply(lambda one: needed(one, YEARS, WANTED / 100, final_pe), axis=1)
    return steady.loc[asked.sort_values(ascending=False).index[:10]]


def named(what, years, size, past, growth):
    """As growth_odds.named, also for profit, and each row with what the share returned a year and the S&P 500 meanwhile, or None."""
    if what == odds.SALES:
        did, fell = odds.named(years, size, past, growth * 100)
    else:
        did, fell = paths()["names"][f"{years}-{size}"]
        did, fell = [row for row in did if row[5] >= growth], [row for row in fell if row[5] < growth]
    returned = paths()["shares"]
    return tuple([(*row, returned.get(f"{years}-{row[0]}-{row[1]}")) for row in rows] for rows in (did, fell))


# ---------------------------------------------------------------- all of it for the new page, visitor_tools/realistic.js


def _number(value, digits=4):
    return None if value is None or value != value or abs(value) == math.inf else round(float(value), digits)


def _millions(value):
    return _number(value / 1e6, 2)


def _rows(stocks, table, before):
    """One row a company, the most valuable first, in the order of FIELDS in the script. Money is in millions."""
    rows, pasts = [], {}  # past_of reads the whole file of counts, so each answer is kept
    for ticker in stocks["marketCap"].reindex(table.index).sort_values(ascending=False).index:
        one, stock = table.loc[ticker], stocks.loc[ticker]
        growth = stock.get("revenueGrowth3y")
        kind = one["what"], odds.size_of(one["sales"]), odds.past_of(growth) if pd.notna(growth) else None
        if kind not in pasts:
            pasts[kind] = [past_of(one["what"], years, kind[1], growth) or "" for years in odds.YEARS]
        rows.append([
            ticker, home_stories.short_name(stock["company"]), stock["industry"] if isinstance(stock.get("industry"), str) else stock["sector"], _millions(stock["marketCap"]), int(one["what"] == odds.PROFIT), int(one["measure"] == "eps"),
            _millions(one["reported"] if one["what"] == odds.PROFIT else one["sales"]), _number(one["price"]), _number(one["base"], 5), _number(one["dividend"], 5), _number(one["usual"], 1), _number(one["past"]), int(one["counted"] or 0), _number(one["expected"]),
            kind[1], pasts[kind], _number(stock.get("revenueGrowth3y")), _number(one["margin"], 3), [_millions(value) for value in one["before"]], _number(before.get(ticker, np.nan)) if len(rows) < LARGEST else None, int(one["adjusted"] and one["measure"] == "eps")])
    return rows


def _examples():
    """Known companies for each group: [[did], [didn't]], each [ticker, from, amount, to, amount, growth a year], over five years. Money is in millions."""
    short = lambda rows: [[row[0], row[1][:4], _millions(row[2]), row[3][:4], _millions(row[4]), row[5]] for row in rows]  # noqa: E731
    found = {f"profit-{size}-": [short(side) for side in paths()["names"][f"{YEARS}-{size}"]] for size, *_ in odds.SIZES}
    saved = odds.table()
    return found | {f"sales-{key.split('-', 1)[1]}": [short(saved["did"][key]), short(saved["fell"][key])] for key in saved["did"] if key.startswith(f"{YEARS}-")}


def for_tool():
    """What the new page reads: every company, how many of 100 grew at least so fast in each group, examples, and what came of past prices."""
    stocks, closes = data.scan_table(), data.load("prices")
    final_pe, table = starts()
    groups = {}
    for what in (odds.PROFIT, odds.SALES):
        for years in odds.YEARS:
            for size, *_ in odds.SIZES:
                for past in ("", *(odds.group(what, years, size)["past"] if what == odds.SALES else ())):
                    counts = group(what, years, size, past or None)[0]
                    groups[_key(what, years, size, past)] = {"of": [round(value, 3) for value in shares(what, years, size, past or None)], "n": counts["n"], "firms": counts["firms"], "gone": round(100 * counts["gone"] / counts["n"], 2), "who": counts.get("who"), "wide": int(bool(counts.get("wide") or past and size in odds.TOP))}
    examples, saved = _examples(), paths()
    named = {row[0] for sides in examples.values() for side in sides for row in side} | {one["ticker"] for one in saved["cases"]}
    return {
        "pe": final_pe, "day": f"{closes.index[-1]:%Y-%m-%d}", "before": f"{closes.index[-1 - MONTH]:%Y-%m-%d}", "low": -saved["low"], "rows": _rows(stocks, table, closes.iloc[-1 - MONTH]), "groups": groups, "examples": examples,
        "names": {ticker: home_stories.short_name(stocks["company"][ticker]) for ticker in sorted(named) if ticker in stocks.index}, "cases": saved["cases"], "asked": saved["asked"][str(YEARS)], "cisco": saved["cisco"],
    }
