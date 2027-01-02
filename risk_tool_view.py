"""Risk Monitor of the finished site as one tool, visitor_tools/risks.js: its figures, and what stands on the page without scripts.

Only drawing happens here. risk_tool.py and market_risk.py have the sums and docs/risk-monitor.md the rules. What is drawn in Python, what_next_view.py,
stays on the Streamlit site."""

import html
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import company_risk_view
import company_worries_view
import market_risk as risk
import market_risk_view as wide
import portfolio_health as health
import portfolio_store as store
import risk_dials as dials
import risk_tool as tool
import tool_data as data
import warning_odds as odds

TOOLS = Path(__file__).resolve().parent / "visitor_tools"
SAVE, KNOWN, NEXT, STYLED = None, None, None, None  # fast_site/build.py puts in what saves the two files and the code, and what lets styles follow a dark screen
_part = st.components.v2.component("offherd_risks", isolate_styles=False, js=(TOOLS / "risks_start.js").read_text())
LIGHTS = {risk.MARKET: ("trend", "rough", "lenders"), risk.ECONOMY: ("curve", "late", "output", "jobs")}  # the order on the page


def script():
    return (TOOLS / "risks.js").read_text().replace('"/* risks.css */"', json.dumps((TOOLS / "risks.css").read_text()))


def _ordered(found, part):
    clear = found[3][part]
    return [key for key in LIGHTS[part] if key in clear] + [key for key in clear if key not in LIGHTS[part]]


def _place(share, usual, every):
    return dials.place_of(share, usual, min(every), max(every), wide.LOWER, wide.HIGHER)


def _warned(stocks):
    """([ticker, name, warning, day, market value, filing, sector] of each company warned in 12 months, the largest first, how many such companies went bankrupt, months)."""
    table, loaded, rows = stocks.set_index("ticker"), company_risk_view.load(), []
    if loaded:
        for ticker in company_risk_view.both(loaded, stocks):
            filed, sign, url = next(event for event in reversed(loaded[2][ticker]["events"]) if event[1] in company_risk_view.risk.HARDEST)
            rows.append((ticker, filed, sign, url))
    else:  # a test on one's own computer has only the warnings of four months
        given = data.load("warnings")
        rows = [(row.ticker, row.filed, row.sign, row.url) for row in given[given["sign"].isin(company_risk_view.risk.HARDEST)].drop_duplicates("ticker").itertuples() if row.ticker in table.index]
    size = lambda ticker: table.at[ticker, "marketCap"] if table.at[ticker, "marketCap"] == table.at[ticker, "marketCap"] else 0  # noqa: E731
    named = [[ticker, health.short_name(table.at[ticker, "company"]), sign, f"{pd.Timestamp(filed):%Y-%m-%d}", company_risk_view.money(size(ticker)) if size(ticker) else "n/a", url, table.at[ticker, "sector"]] for ticker, filed, sign, url in sorted(rows, key=lambda row: -size(row[0]))]
    return named, round(loaded[0][3].rate, 4) if loaded else None, 12 if loaded else 4


def _example(stocks, known):
    """The made-up portfolio that stands under Your Stocks until somebody has one of their own, with what the browser would fetch for it."""
    lots = store.example()[0]
    held, closes = [lot["ticker"] for lot in lots], data.load("prices")
    last = closes.ffill().iloc[-1]
    return {"lots": [[lot["ticker"], lot["shares"]] for lot in lots], "prices": {ticker: round(float(last[ticker]), 4) for ticker in held if ticker in last} | {ticker: known["last"][ticker] for ticker in held if ticker in known["last"]}, "pairs": tool.closest_pairs(closes, held),
            "stocks": {ticker: known["stocks"][ticker] for ticker in held if ticker in known["stocks"]}, "funds": {ticker: known["funds"][ticker] for ticker in {*held, data.benchmark()} if ticker in known["funds"]}}


def _known(stocks):
    funds, _, closes = store.fund_table()
    return tool.known_file(stocks, data.load("crash_changes"), funds, health.short_name) | {"last": {ticker: round(float(closes[ticker].dropna().iloc[-1]), 4) for ticker in funds.index if ticker in closes and closes[ticker].notna().any()}}


def figures(found, limit):
    """Everything the page shows, apart from the sums of a visitor's own stocks. None before the first download of the market's figures."""
    if found is None:
        return None
    table, now = found[:2]
    stocks, warnings, checks = data.load("stocks"), data.load("warnings"), data.load("warning_checks")
    newest = pd.Timestamp(now["when"]["closes"])
    first = pd.Timestamp(newest.year - tool.YEARS + 1, 1, 1)
    near = lambda key: wide.is_near(found, key)  # noqa: E731
    keys = {part: _ordered(found, part) for part in risk.AFTER}
    parts = {part: tool.part_of(found, part, keys[part], _place, wide.CALM, wide.LIMITS, near) for part in risk.AFTER}
    for part in parts.values():
        for light in part["lights"] + part["others"]:
            light |= {"name": risk.SIGNS[light["key"]].name, "text": tool.light_text(light["key"], now), "clear": bool(found[2][light["key"]].warned)}
    warned, rate, months = _warned(stocks)
    checked = set(checks.loc[checks["note"].fillna("").eq(""), "ticker"])
    size = stocks.set_index("ticker")["marketCap"].to_dict()
    names = stocks.set_index("ticker")["company"].to_dict()
    week, before, largest = tool.this_week(warnings, size, newest)
    company = wide.warned_companies()
    yearly = None if company is None else company[2].tail(tool.YEARS)
    topics = company_worries_view._saved("topics")
    spread = next((row for row in topics["spread"] if row[0] == company_worries_view.ON_COMPANIES), None) if topics and topics.get("spread") else None
    known = _known(stocks)
    down = now.get("down", {})
    return {
        "day": now["when"]["closes"], "before": max((day for day in now.get("past", {}) if pd.Timestamp(day) <= newest - tool.WEEK), default=None) if tool.a_week_ago(now) is not None else None,
        **parts, "hist": {part: tool.past_months(table, keys[part], first) for part in risk.AFTER}, "recessions": [list(run) for run in risk.RECESSIONS], "before_recessions": tool.before_recessions(table, keys[risk.ECONOMY]),
        "falls": [[high, low, round(depth, 4), back, tool.in_time(table, keys[risk.MARKET], (high, low), down[high]) if high in down else None] for high, low, depth, back in now["falls"]],
        "source": {part: wide.source_of(found, part) for part in risk.AFTER},
        "years": [] if yearly is None else [[int(row.year), int(row.companies), int(row.warned)] for row in yearly.itertuples()], "company": round(wide.answers(found)[wide.COMPANIES][2], 4) if company else None,
        "warned": warned, "rate": rate, "months": months, "week": [week, before], "largest": [[ticker, health.short_name(names.get(ticker, ticker)), sign] for ticker, sign in largest],
        "sectors": tool.by_industry([row[0] for row in warned], stocks, checked), "odds": tool.what_followed(data.load("warning_odds")), "signs": {key: sign.name for key, sign in odds.SIGNS.items()},
        "breadth": tool.breadth(data.load("breadth")), "industries": tool.industries(data.load("funds"), wide.SECTORS), "fears": [spread[0], spread[2], spread[3], topics["companies"], f"/company-worries?word={quote(spread[1])}"] if spread else None,
        "crashes": {name: [*days, lost] for (name, days), lost in zip(tool.CRASHES.items(), _index_changes())},
        "own": sorted(set(warnings["ticker"])), "example": _example(stocks, known), "benchmark": data.benchmark(), "limit": limit, "higher": wide.HIGHER, "lower": wide.LOWER, "trip": dials.TRIP,
    }


def _index_changes():
    table = data.load("crash_changes").set_index("ticker")
    return [round(float(value), 4) for value in table.loc["^GSPC", list(tool.CRASHES)]]


def draw(found, limit, c):
    """What starts the tool, and the signs in words for search engines, browsers without scripts and the day the tool doesn't load."""
    import what_next_view  # it asks this file whether the finished page is being made

    stocks = data.load("stocks")
    _part(key="risks", data={"next": NEXT(), "file": SAVE(figures(found, limit)), "known": KNOWN(_known(stocks)), "answers": what_next_view.ANSWERS and what_next_view.ANSWERS(), "styles": STYLED(company_risk_view.styles(c))})
    st.html("<style>@media (scripting: enabled) {.block-container:not(.older) .st-key-block_written {visibility: hidden;}}</style>")
    with blocks.block("written"):
        said = "".join(f"<h2>{wide.NAMES[part]}: {wide.headline(found, part)}</h2><ul>{''.join(f'<li>{html.escape(risk.SIGNS[key].name)}: {'on' if found[5][key] else 'off'}. {html.escape(tool.light_text(key, found[1]))}</li>' for key in _ordered(found, part))}</ul>" for part in risk.AFTER)
        st.html(f'<h1 class="page-title">Risk Monitor</h1><p>{wide.verdict(found) or what_next_view.LEAD}</p>{said}<p>{wide.source_of(found, risk.MARKET)} {wide.source_of(found, risk.ECONOMY)} Describes the past. Not a forecast and not advice.</p>')
