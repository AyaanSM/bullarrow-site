"""What changed for a visitor's own holdings since their last visit: what they gained or lost, and what their companies told.

Only drawing happens here. It writes the past month, because only the browser knows when that visit was, and visitor_tools/since.js
keeps what is newer. The time of a visit never leaves the browser.
"""

import html
import json
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import own_warnings_view
import portfolio_book as book
import portfolio_health
import quick_look
import stock_changes
import tool_data as data
import visitor_tools
import watchlist_view

DAYS = 32  # that the page looks back


def gains(lots, closes, prices, days):
    """{ticker: what it gained from the close of each day until now}. A purchase from after a day counts from what it cost."""
    out = {}
    for lot in lots:
        ticker, close = lot["ticker"], closes.get(lot["ticker"])
        if book.is_custom(lot) or close is None or ticker not in prices:
            continue
        before, bought = close.reindex(days, method="ffill"), pd.Timestamp(lot["date"]) if lot["date"] else None
        if bought is not None:
            before[days < bought] = lot["cost"] or close.asof(bought)
        out[ticker] = out.get(ticker, 0) + lot["shares"] * (prices[ticker] - before.bfill())
    return out


def draw_style(c, down):
    amber = own_warnings_view.AMBER["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
.st-key-block_since:not(:has(.sv.on)) {{display: none;}} html:has(.sv .sv-warned) .st-key-block_own_warnings {{display: none;}}
.sv {{display: grid; grid-template-columns: 17rem minmax(0, 1fr); gap: 0 2.4rem; font-size: var(--text); line-height: 1.45; font-variant-numeric: tabular-nums;}}
.sv h2 {{grid-column: 1 / -1; margin: 0 0 .5rem; padding: 0; font-size: var(--block-title); font-weight: 600;}} .sv h2 small {{margin-left: .5rem; font-size: var(--table); font-weight: 400; color: {c["muted"]};}}
.sv p {{margin: 0;}} .sv dt, .sv dd {{white-space: nowrap;}} .sv .up {{color: {c["up"]};}} .sv .down {{color: {down};}}
.sv-money > p:first-child b {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.3; margin-right: .5rem;}}
.sv-money > p:nth-child(2) {{color: {c["muted"]}; font-size: var(--table);}} .sv-money dl {{margin: .7rem 0 0; padding-top: .5rem; border-top: 1px solid {c["line"]};}} .sv-money dl div {{display: flex; justify-content: space-between; gap: .6rem; padding: .15rem 0;}} .sv-money :is(dt, dd) {{margin: 0;}}
.sv ul {{list-style: none; margin: 0 !important; padding: 0 !important;}} .sv li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 1rem; align-items: baseline; margin: 0 !important; padding: .55rem 0 !important; border-top: 1px solid {c["line"]};}} .sv li:first-child {{border-top: 0; padding-top: .2rem !important;}}
.sv li a {{font-weight: 600; color: inherit; text-decoration: none; margin-right: .45rem;}} .sv li a:hover {{text-decoration: underline;}} .sv time {{color: {c["muted"]}; font-size: var(--table); white-space: nowrap;}}
.sv .tag {{border-radius: 6px; padding: 0 .45rem; font-weight: 500; background: {amber[1]};}} .sv button {{font: inherit; font-weight: 500; color: {c["accent"]}; background: none; border: 0; padding: .5rem 0 .1rem; min-height: 44px; cursor: pointer;}}
.sv :is(.none, .next) {{color: {c["muted"]};}} .sv .none {{white-space: nowrap;}} .sv .next a {{color: {c["ink"]}; font-weight: 600; text-decoration: none;}} .sv .next a:hover {{text-decoration: underline;}} .sv.bare {{grid-template-columns: minmax(0, 1fr);}} .sv.bare .sv-money {{display: none;}}
@media (min-width: 641px) {{.sv.quiet:not(.bare) {{grid-template-columns: auto 1fr;}} .sv.quiet .sv-money, .sv.quiet dl {{display: flex; align-items: baseline; gap: 0 1.6rem;}} .sv.quiet dl {{margin: 0; padding: 0; border: 0;}} .sv.quiet .sv-news {{align-self: center; text-align: right;}}}}
@media (max-width: 640px) {{.sv {{grid-template-columns: minmax(0, 1fr);}} .sv h2 {{margin-bottom: .2rem;}} .sv-money dl {{display: none;}} .sv-money {{padding-bottom: .6rem;}} .sv-money > p {{display: inline;}} .sv-money > p:nth-child(2) {{margin-left: .6rem;}}
  .sv-news {{border-top: 1px solid {c["line"]}; padding-top: .55rem;}} .sv.bare .sv-news {{border-top: 0; padding-top: 0;}} .sv li a {{display: inline-block; padding: .1rem 0;}}}}
</style>""")


def next_results(table, tickers):
    """[company, its address, day, whether the day is a guess] of the next of these companies that reports, or None."""
    known = table.index.intersection(tickers)
    dates = quick_look.coming(table, known)[0] if len(known) else []
    if not dates:
        return None
    day, name, guess = dates[0]
    ticker = next(ticker for ticker in known if quick_look.short_name(table.at[ticker, "company"]) == name)
    return [name, f"stock?stock={quote(ticker)}", f"{day:%Y-%m-%d}", guess]


def draw(lots, table, names, closes, market, index_name, day, colors, down):
    """table has the holdings at the newest prices, market the closes of the index, and day is that of the prices."""
    country, companies = country_choice.current(), [ticker for ticker in table.index if ticker in closes]
    held = [day_ for day_ in market.index if pd.Timestamp(day) - pd.Timedelta(days=DAYS) < day_ < pd.Timestamp(day)]
    if not companies or not held:
        return
    days = pd.DatetimeIndex(held)
    moved = gains(lots, closes, table["price"].to_dict(), days)
    lines = watchlist_view.news_of(companies)
    lines = lines.assign(weight=[quick_look.weight(text) for text in lines["text"]]) if len(lines) else lines
    say = lambda ticker: portfolio_health.short_name(names.get(ticker, countries.short(ticker)))
    about = {
        "days": [f"{one:%Y-%m-%d}" for one in days], "closed": quick_look.CLOSED[country.code], "sign": country.sign, "worth": round(float(table["value"].sum()), 2), "index": index_name, "market": [round(float(market.iloc[-1] / market[one] - 1), 5) for one in days],
        "moved": [[say(ticker), [round(float(value), 2) if pd.notna(value) else 0 for value in moved[ticker]]] for ticker in moved],
        "lines": [[f"{line.day:%Y-%m-%d}", say(line.ticker), f"stock?stock={quote(line.ticker)}", line.text, line.weight] for line in lines.itertuples() if line.weight >= quick_look.LEAST] if len(lines) else [],
    }
    about["next"] = next_results(data.scan_table(), companies)
    draw_style(colors, down)
    with blocks.block("since"):
        st.html(f'<div class="sv" data-about="{html.escape(json.dumps(about, separators=(",", ":"), ensure_ascii=False), quote=True)}"></div>')
    visitor_tools.draw_since_script()
