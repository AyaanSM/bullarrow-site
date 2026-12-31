"""Your Stocks and Theirs on Top Investors: which of the investors own what a visitor has in their portfolio and watchlist.

The two lists are in the visitor's browser. On the Streamlit site this page reads them and writes a row for each stock. The fast
site saves the rows of all stocks in one file instead (all_rows), and visitor_tools/theirs.js picks the visitor's own. On both,
theirs.js puts them in order and finds the investor with the most of the same stocks.
"""

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import browser_store
import countries
import country_choice
import investor_list
import market_board
import portfolio_health
import portfolio_store
import smart_money as smart
import tool_data as data
import visitor_tools
import watchlist_view

MOVES = 2  # of a stock that are named
SOURCE = None  # the address of the file with all rows. Only fast_site/build.py sets it


def _write(text):
    return html.escape(str(text), quote=True)


def _name(ticker, names):
    return f'<a href="stock?stock={quote(ticker)}" target="_self"><b>{_write(countries.short(ticker))}</b><span>{_write(portfolio_health.short_name(names[ticker]))}</span></a>'


def _investor(key, investors):
    return f'<a href="top-investors?investor={key}" target="_self">{_write(investors[key].name)}</a>'


def _row(ticker, names, owners, by, counts, words, size):
    """data-by names the owners for theirs.js, and data-size puts the rows in order."""
    count = f'<p class="yt-count"><b>{owners}</b> {"Owns" if owners == 1 else "Own"} It</p>' if owners else '<p class="yt-count">Nobody Now</p>'
    return f'<li data-ticker="{_write(ticker)}" data-by="{" ".join(by)}" data-size="{size}">{_name(ticker, names)}{count}<p class="yt-moves">{counts}</p><p class="yt-words">{words}</p></li>'


def american_rows(holdings, quarters, names, tickers=None):
    """A row for each stock that one of the investors with a choosy portfolio owns or sold in the newest quarter, by ticker."""
    investors, picked = investor_list.INVESTORS, smart.comparable(quarters)
    table = holdings[holdings["investor"].isin(picked) & holdings["kind"].eq(smart.STOCK) & holdings["ticker"].isin(names.index if tickers is None else tickers)]
    table = table.assign(action=smart.action(table), amount=smart.amount(table))
    rows = {}
    for ticker, own in table.groupby("ticker"):
        if ticker not in names.index:
            continue
        by = own.loc[own["shares"] > 0, "investor"].unique()
        bought, sold = int(own["action"].isin([smart.NEW, smart.ADDED]).sum()), int(own["action"].isin([smart.TRIMMED, smart.SOLD]).sum())
        if not len(by) and not sold:
            continue
        moved = own[own["action"].isin([smart.NEW, smart.ADDED, smart.TRIMMED, smart.SOLD])]
        moved = moved.loc[moved["amount"].abs().sort_values(ascending=False).index].head(MOVES)
        words = ", ".join(
            f'{_investor(row.investor, investors)} {"sold all" if row.action == smart.SOLD else "sold" if row.amount < 0 else "bought"} {countries.money(abs(row.amount))}{" as a new stake" if row.action == smart.NEW else ""}'
            for row in moved.itertuples())
        counts = f'<b class="up">{bought} Bought</b>, <b class="dn">{sold} Sold</b>' if bought or sold else "No Changes"
        rows[ticker] = _row(ticker, names, len(by), by, counts, words, len(by) + bought + sold)
    return rows


def indian_rows(table, names, tickers=None):
    """The same for India, from the stakes that the news reported."""
    investors, rows = investor_list.INDIAN_INVESTORS, {}
    for ticker, own in table[table["ticker"].isin(names.index if tickers is None else tickers) & table["ticker"].isin(names.index)].groupby("ticker"):
        held = own[~own["action"].isin((smart.SOLD, "Off the List"))].drop_duplicates("investor")
        if held.empty:
            continue
        words = ", ".join(f'{_investor(row.investor, investors)}{f" {row.stake:.1f}%" if pd.notna(row.stake) else ""}' for row in held.sort_values("stake", ascending=False).head(MOVES + 1).itertuples())
        rows[ticker] = _row(ticker, names, len(held), held["investor"], f"Reported {pd.Timestamp(held['quarter'].max()):%b %Y}", words, len(held))
    return rows


def _rows(tickers=None):
    import smart_money_view  # it draws this block, so it can't be asked for at the top

    names = data.load("stocks").set_index("ticker")["company"]
    if country_choice.current() is countries.US:
        holdings, _, quarters = smart_money_view.load()
        return american_rows(holdings, quarters, names, tickers)
    return indian_rows(smart_money_view.load_indian(), names, tickers)


def all_rows():
    """For the fast site: every stock's row, and nothing for a stock that none of them owns."""
    return dict.fromkeys(data.load("stocks")["ticker"], "") | _rows()


def own_tickers():
    """What the visitor has, the portfolio first. Whatever the browser held may be anything, so only known tickers count."""
    known = set(data.load("stocks")["ticker"])
    saved = browser_store.read(country_choice.stored(portfolio_store.SAVED), {})
    lots = saved.get("lots") if isinstance(saved, dict) else None
    mine = [lot.get("ticker") for lot in lots if isinstance(lot, dict)] if isinstance(lots, list) else []
    return list(dict.fromkeys([*(ticker for ticker in mine if isinstance(ticker, str) and ticker in known), *watchlist_view.saved_list(known)]))


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
:is(.st-key-block_yours, [data-testid="stLayoutWrapper"]:has(> .st-key-block_yours)):has(.yt[data-any="false"]) {{display: none;}}
.yt {{list-style: none; margin: .4rem 0 0 !important; padding: 0 !important; line-height: 1.5;}}
.yt li {{display: grid; grid-template-columns: 11rem 6rem 10.5rem minmax(0, 1fr); gap: .2rem 1.1rem; align-items: center; margin: 0 !important; padding: .65rem 0 !important; border-top: 1px solid {c["line"]};}}
.yt [hidden], :is(.yt-lead, .yt-names)[hidden] {{display: none !important;}}
.yt p, .yt-lead {{margin: 0;}} .yt-lead a, .yt a {{color: {c["link"]}; text-decoration: none;}} :is(.yt, .yt-lead) a:hover {{text-decoration: underline;}}
.yt li > a {{overflow: hidden;}} .yt li > a b {{display: block; font-weight: 600;}} .yt li > a span {{display: block; color: {c["muted"]}; font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.yt b, .yt-lead b {{font-weight: 600;}} .yt .up {{color: {c["up"]};}} .yt .dn {{color: {down};}} .yt-count, .yt-none {{color: {c["muted"]};}} .yt-count b {{color: {c["ink"]};}}
.yt-words a {{font-weight: 500;}}
.yt-more {{font: inherit; font-weight: 500; color: {c["ink"]}; background: none; border: 0; padding: .5rem 0; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 1000px) {{
  .yt li {{grid-template-columns: minmax(0, 1fr) auto;}} .yt-count {{text-align: right;}} .yt :is(.yt-moves, .yt-words) {{grid-column: 1 / -1;}}
}}
</style>""")


def draw(note):
    """The block, which theirs.js hides from a visitor without stocks. note says whose reports these are."""
    if SOURCE is None:
        tickers = own_tickers()
        if not tickers:
            return
        inside = f'data-mine="{_write(" ".join(tickers))}">{"".join(_rows(tickers).values())}'
    else:
        inside = f'data-src="{SOURCE}" data-lists="{country_choice.stored(portfolio_store.SAVED)} {country_choice.stored(watchlist_view.NAME)}">'
    investors = investor_list.of_country(country_choice.current().code)
    links = "".join(f'<a data-key="{key}" href="top-investors?investor={key}" target="_self">{_write(item.name)}</a>' for key, item in investors.items())
    with blocks.block("yours", "Your Stocks and Theirs", note):
        st.html(f'<p class="yt-lead" hidden></p><ul class="yt" data-any="false" {inside}</ul><p class="yt-names" hidden>{links}</p>')
    visitor_tools.draw_theirs_script()
