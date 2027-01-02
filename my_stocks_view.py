"""My Stocks around what changed: what Portfolio and Watchlist give the browser for their Overview, Changes and Waiting For.

Only the places are drawn here, with the visitor's own list beside them. visitor_tools/my_stocks.js asks the server what changed at these companies
(fast_site/own_changes.js) and draws it. Where there is no such server, IS_ON is False and both pages stay as they were.
"""

import html
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import countries
import country_choice
import home_stories
import own_reasons
import portfolio_book as book
import portfolio_health as health
import tool_data as data
import visitor_tools

IS_ON = False  # fast_site/build.py turns it on where the server can answer
OVERVIEW, CHANGES, WAITING, NUMBERS = "Overview", "Changes", "Waiting For", "Numbers"
STYLE = (Path(__file__).resolve().parent / "visitor_tools" / "my_stocks.css").read_text()
MONTHS = 64  # closes in three months
OK = {own_reasons.TRUE: "Y", own_reasons.ONCE: "M", own_reasons.WEAKER: "M", own_reasons.NO: "N", own_reasons.NEVER: "X"}


def is_on():
    return IS_ON and country_choice.current() is countries.US


def draw_style():
    st.html(f"<style>{STYLE}</style>")


def _name(name, ticker):
    """The shorter of two ways to say a company's name: JELD-WEN and not JELD-WEN Holding, SpaceX and not Space Exploration Technologies."""
    said = [one for one in (home_stories.short_name(name or ""), health.short_name(name or ticker)) if one and one != ticker]
    return min(said, key=len) if said else ticker


def name_of(ticker):
    return _name(data.scan_table()["company"].get(ticker, ""), ticker)


def _picture(ticker):
    file = "".join(letter if letter.isalnum() or letter in ".-" else "_" for letter in ticker)
    return f'<span class="mc"><i class="lg">{html.escape(ticker[0])}<img src="/logos/{file}.webp" alt="" loading="lazy"></i></span>'


def who_html(ticker, name):
    return f'<a class="ms-who" href="stock?stock={quote(ticker)}" target="_self" data-plain>{_picture(ticker)}{html.escape(name)}</a>'


def draw_own(page, rows, soon, example=False):
    """The visitor's list, for the browser only. Comes before the places that show it."""
    about = {"page": page, "example": example, "rows": rows, "soon": soon}
    st.html(f'<div class="mc-own" hidden data-own="{html.escape(json.dumps(about, separators=(",", ":"), ensure_ascii=False), quote=True)}"></div>')


def draw_part(part):
    """The place of one part: over, cards, changes or wait."""
    st.html(f'<div class="mc" data-part="{part}"></div>')


def draw_script():
    visitor_tools.draw_my_stocks_script()


# ---------------------------------------------------------------- the lists

def _number(value, digits=4):
    return None if value is None or pd.isna(value) else round(float(value), digits)


def reasons_of(tickers, saved, sectors):
    """{ticker: (why it was bought, Y, M, N, X or ?)} for those with a reason."""
    mine = {ticker: saved[ticker] for ticker in tickers if ticker in saved}
    if not mine:
        return {}
    figures, today = data.yearly_figures(), data._today()
    rows = {ticker: part for ticker, part in figures[figures["ticker"].isin(list(mine))].groupby("ticker", observed=True)}
    out = {}
    for ticker, one in mine.items():
        if one["why"] == own_reasons.OTHER:
            out[ticker] = f"“{one['said']}”", "?"
            continue
        check = own_reasons.check(rows.get(ticker), one["why"], today) if sectors.get(ticker) not in own_reasons.LEFT_OUT else None
        out[ticker] = own_reasons.REASONS[one["why"]].name, OK.get(check.state, "?") if check else "?"
    return out


def portfolio_rows(table, names, lots, stocks, saved):
    """One row for each holding, the largest first. table is from portfolio_book.positions, with dividends."""
    custom, companies = {lot["ticker"] for lot in lots if book.is_custom(lot)}, set(stocks["ticker"])
    why = reasons_of(list(table.index), saved, stocks.set_index("ticker")["sector"].to_dict())
    whole, results, rows = float(table["value"].sum()) or 1, _results(table.index), []
    for ticker, row in table.dropna(subset=["value"]).sort_values("value", ascending=False).iterrows():
        kind = "custom" if ticker in custom else "stock" if ticker in companies else "fund"
        said, ok = why.get(ticker, ("", ""))
        day, guess = results.get(ticker, ("", False))
        rows.append({"t": ticker, "n": _name(names.get(ticker, ""), ticker), "k": kind, "v": round(float(row["value"])), "w": round(float(row["value"]) / whole, 4), "g": _number(row["gain"], 0), "r": _number(row["gainShare"]), "y": said, "ok": ok, "x": day, "e": guess})
    return rows


def _results(tickers):
    """{ticker: (the day of its next results, whether that is a guess)}"""
    table = data.scan_table()
    rows = table.loc[table.index.intersection(list(tickers))]
    return {row.Index: (f"{pd.Timestamp(row.nextEarnings):%Y-%m-%d}", str(row.nextEarningsIsEstimate) == "True") for row in rows[rows["daysToResults"] >= 0].itertuples()}


def watchlist_rows(table, tickers):
    """One row for each stock in the visitor's order, with the closes of three months. table has the newest prices."""
    prices, results, rows = data.load("prices"), _results(tickers), []
    for ticker in tickers:
        row = table.loc[ticker]
        closes = [float(f"{value:.5g}") for value in prices[ticker].dropna().tail(MONTHS)] if ticker in prices else []
        price = _number(row["price"], 2)
        if price and closes and abs(price / closes[-1] - 1) > 5e-5:
            closes.append(price)
        day, guess = results.get(ticker, ("", False))
        cash = _number(row["freeCashflow"], 0)
        rows.append({
            "t": ticker, "n": _name(row["company"], ticker), "k": "stock", "p": price, "d": _number(row["return1d"], 5), "c": closes, "x": day, "e": guess,
            "pe": _number(row["forwardPE"], 1) if row["forwardPE"] > 0 else None, "growth": _number(row["revenueGrowth"]), "cash": cash, "cashText": "" if cash is None else countries.money(abs(cash), country_choice.current()).lstrip("$"),
        })
    return rows


def soon_of(events):
    """[[ticker, day, words]] from portfolio_news.coming, the nearest first."""
    return [[row.ticker, f"{row.day:%Y-%m-%d}", str(row.text)] for row in events.itertuples()][:20]


def moved_html(table, names, dollars):
    """Who moved the money since it was put in: a bar for each holding, the largest loss first."""
    gains = table["gain"].dropna()
    gains = gains[gains.abs() >= .5]
    if gains.empty:
        return ""
    if len(gains) > 8:  # the largest moves say who did it
        gains = gains[gains.abs().nlargest(8).index]
    most = gains.abs().max()
    return '<div class="ms-moved"><h3>Who Moved It</h3>' + "".join(
        f'<div class="mv">{_picture(ticker)}<span>{html.escape(_name(names.get(ticker, ""), ticker))}</span><u class="{"l" if value < 0 else "r"}" style="width: {abs(value) / most:.1%}"></u><b class="{"pf-down" if value < 0 else "pf-up"}">{dollars(round(value), sign=True).split(".")[0]}</b></div>'
        for ticker, value in gains.sort_values().items()) + "</div>"
