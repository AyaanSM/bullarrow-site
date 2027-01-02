"""The Top Investors page: what well-known investors own, what they bought and sold, and when.

    (no address)       what most of them bought and sold last quarter, and everyone in one table
    ?investor=buffett  the page of one of them
    ?firm=1067983      anyone else who reports to the SEC, by the number they have there. Only the search leads to them
    ?list=together     the other tabs, see TABS

The USA's figures come from the SEC (fetch_smart_money.py) and India's
from dated news reports, because India has no list of what one investor owns. The math is in smart_money.py.
"""

import html
import json
import re
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import browser_store
import countries
import country_choice
import home_stories
import investor_list
import investor_past_view
import investor_story
import investor_story_view as story_view
import logos
import members
import portfolio_health
import search_box
import smart_money as smart
import stock_view
import tables
import their_moves_view
import tool_data as data
import us_holidays
import visitor_tools
import wording

DATA_DIR = Path(__file__).resolve().parent / "data"
HOLDINGS_FILE, MOVES_FILE, QUARTERS_FILE = (DATA_DIR / name for name in ("smart_money.parquet", "smart_money_moves.parquet", "smart_money_quarters.csv"))
FIRMS_FILE, FIRM_TOTALS_FILE = DATA_DIR / "all_investors.parquet", DATA_DIR / "all_investor_totals.parquet"
INDIAN_FILE = DATA_DIR / "in" / "smart_money.csv"
TITLE = "Top Investors"
FINISHED = None  # what draws the page as one tool, top_investors_view.draw_page. Only fast_site/build.py sets it
PARAM, FIRM, LIST = "investor", "firm", "list"
EVERYONE, TOGETHER, OWNERS = "all", "together", "owners"
OLD_LISTS = ("top", "all")  # in the USA, everyone had a table of their own until December 2026. Now it is on the page itself
FIRST_ROWS = 15  # of the table of everyone, before a button brings the rest
TEASED, TEASED_SHARED = 4, 8  # rows of a table that everybody sees, and of the stocks that many own
LARGEST_TRADES = 2  # purchases of each of these, and as many sales
STOCKS_BY_LOGO = 8  # whose charts stand on By Stock
OWNED = 2  # largest holdings of each investor in the table of everyone
MOST_SHARED = 4  # stocks that the most investors bought, and as many that they sold
SEARCH = "investor_search"
MISSING = "No investor here has a name like that. Try the last name, or the name of the firm."
HINT = "Find an investor or firm"
OPTION_NAMES = {smart.CALL: "Calls (Gain If It Rises)", smart.PUT: "Puts (Gain If It Falls)"}
OFF_LIST = "Off the List"
SAID = {"SPCX": "SpaceX", "TSM": "TSMC", "AMD": "AMD", "IBM": "IBM", "STX": "Seagate", "EL": "Estée Lauder", "UNH": "UnitedHealth", "WBD": "Warner Bros.", "META": "Meta", "MELI": "Mercado Libre", "MU": "Micron", "MOH": "Molina", "QSR": "Restaurant Brands"}  # companies that few people know by their full name
GONE = (smart.SOLD, OFF_LIST)
FEW_ON_MAP = 3  # with fewer, a map says nothing
UNDER = {"Ticker": "Company"}  # on bullarrow.com the second stands below the first, which leaves a phone room for the numbers
MUCH = 0.2  # a change in shares from which the map's color is strong
SHAPES = {"wide": (1140, 380, 24), "middle": (720, 330, 20), "tall": (320, 350, 14)}  # of the map, on a computer, a tablet and a phone: about how many pixels it takes, and holdings on it
LETTER, LARGE_LETTER, NAME_LETTER, SMALL_LETTER, LINE = 9.5, 13, 10.4, 7.2, 18  # pixels that a capital, a letter of a name in both sizes and a line of its text take


class Tab(NamedTuple):
    name: str
    about: str


TABS = {  # by country, and by what stands in the address
    "us": {"": Tab("Investors", ""), TOGETHER: Tab("Where They Agree", "Stocks that many of them own"), OWNERS: Tab("By Stock", "Pick a stock to see its owners")},
    "in": {"": Tab("Investors", ""), EVERYONE: Tab("Every Stake", "All reported stakes in one table")},
}
KINDS = {  # the choices above the table, by what the text of investor_list.py starts with. The rest are under All
    "value": ("Value", (investor_list.VALUE,)), "quality": ("Quality", (investor_list.QUALITY,)), "growth": ("Growth", (investor_list.GROWTH,)),
    "tech": ("Technology", (investor_list.TECH,)), "activist": ("Activists", (investor_list.ACTIVIST,)), "macro": ("Economy", (investor_list.MACRO,)),
    "health": ("Health Care", (investor_list.HEALTH,)), "trading": ("Trading Firms", (investor_list.QUANT, investor_list.MULTI)),
}


METHOD = f"""
- **Top Investors** reads the Form 13F reports that investors with $100 million or more in US stocks send to the SEC each quarter, up to 45 days
  after it ends. They show shares and options, but no bets against stocks, no cash, no bonds and few foreign stocks.
- **Who is in it** was chosen by hand: people and firms that investors often ask about. Their past results weren't a condition.
- **The order** of the list is our own, the names people ask about most first. It isn't a ranking of results.
- **Changes** compare the number of shares with the quarter before, corrected for splits. Under {smart.SAME:.1%} counts as unchanged. The reports
  name no days, so a change happened at some point in its quarter. Its size is the number of shares times the price at the quarter's end.
  Up to {smart.KEPT_MOVES} changes per investor and quarter are listed, the largest first.
- **Since the Report** is how far the stocks in a report moved since the quarter's end, with dividends, as if nothing was bought or sold. It isn't
  the investor's own return. It is left out where we have no price for more than a tenth of the portfolio.
- **Portfolios Most Like This One** adds up, stock by stock, the smaller of the two parts that both investors have in it.
- **Everyone else** who sends these reports is found by the search, with their {smart.KEPT_OF_EVERYONE} largest holdings and the {smart.KEPT_SMALLER} largest
  that they bought for the first time or sold out. Their figures are renewed once a quarter, about two weeks after the reports were due.
- **Where They Agree** counts only investors with up to {smart.PICKY} stocks and a report for the newest quarter. Firms with thousands of stocks
  own a little of everything, which says nothing about one company.
- **Option Strategies** use a made-up share with a price that swings 30% a year. The option prices come from the Black-Scholes formula at an
  interest rate of 4%, so they fit together, but they aren't quotes. Fees, taxes, dividends and being made to buy or sell early are left out.
"""
INDIAN_METHOD = """
- **Top Investors** lists stakes that dated news articles reported, copied by hand. Companies in India name whoever holds 1% or more of them, but the
  exchanges don't allow their lists to be shown without a license. So stakes are missing, and none is newer than its date.
- **Sizes** are the reported share of the company, or the reported number of shares divided by all shares. The worth uses today's market value.
  Where two articles disagreed on a stake, it was left out.
- **Option Strategies** use a made-up share with a price that swings 30% a year. The option prices come from the Black-Scholes formula at an
  interest rate of 4%, so they fit together, but they aren't quotes. Fees, taxes, dividends and being made to buy or sell early are left out.
"""


@st.cache_resource(show_spinner=False, max_entries=2)
def _read(modified):
    holdings, moves = (table.assign(action=smart.action(table), change=smart.change(table)) for table in map(pd.read_parquet, (HOLDINGS_FILE, MOVES_FILE)))
    return holdings, moves, pd.read_csv(QUARTERS_FILE)


def load():
    """(holdings, moves, quarters) of the US investors."""
    return tuple(table.copy(deep=False) for table in _read(tuple(path.stat().st_mtime_ns for path in (HOLDINGS_FILE, MOVES_FILE, QUARTERS_FILE))))


@st.cache_data(show_spinner=False, max_entries=2)
def _read_firms(modified):
    table = pd.read_parquet(FIRM_TOTALS_FILE)
    known = {cik for item in investor_list.INVESTORS.values() for cik in item.ciks}
    table = table[~table["investor"].isin(known) & table["name"].ne("")].sort_values("value", ascending=False)
    return table.set_index(table["investor"].astype(str)).drop(columns="investor")


def load_firms():
    """Everyone who reports to the SEC and isn't in our own list, the largest first, by their number at the SEC."""
    return _read_firms(FIRM_TOTALS_FILE.stat().st_mtime_ns) if FIRM_TOTALS_FILE.exists() else pd.DataFrame(columns=["name", "city"])


@st.cache_data(show_spinner=False, max_entries=20)
def _read_firm(key, modified):
    table = pd.read_parquet(FIRMS_FILE, filters=[("investor", "==", int(key))]).astype(dict.fromkeys(("shares", "value", "sharesBefore", "valueBefore"), "float64"))
    return table.assign(weight=table["value"] / load_firms().at[key, "value"], action=smart.action(table), change=smart.change(table))


@st.cache_data(show_spinner=False, max_entries=2)
def _read_indian(modified):
    table = pd.read_csv(INDIAN_FILE, keep_default_na=False, na_values={name: [""] for name in ("stake", "stakeBefore", "shares")})
    return table.assign(action=wording.titles(table["action"]))


def load_indian():
    """What news reports said the Indian investors own, with their share of each company and what it is worth today."""
    table, stocks = _read_indian(INDIAN_FILE.stat().st_mtime_ns), data.scan_table()
    counted = table["shares"] / table["ticker"].map(stocks["sharesOutstanding"]) * 100
    stake = table["stake"].fillna(counted)
    return table.assign(stake=stake, value=stake / 100 * table["ticker"].map(stocks["marketCap"]))


def open_investor(key):
    st.query_params.from_dict({PARAM: key})


def open_firm(key):
    st.query_params.from_dict({FIRM: key})


def _open_found(labels):
    if found := search_box.picked(labels, SEARCH):
        (open_firm if found[0] == FIRM else open_investor)(found[1])


@st.cache_data(show_spinner=False, max_entries=2)
def _firm_labels(modified):
    firms = load_firms()
    return {(FIRM, key): f"{name}, {city}" if city else name for key, name, city in zip(firms.index, firms["name"], firms["city"])}


def draw_search(first):
    labels = {("investor", key): label for key, label in investor_list.labels(country_choice.current().code).items()}
    if country_choice.current() is countries.US and FIRM_TOTALS_FILE.exists():
        labels |= _firm_labels(FIRM_TOTALS_FILE.stat().st_mtime_ns)
    with st.container(key="sm_search"):
        search_box.draw(
            labels, lambda: _open_found(labels), also={("investor", key): words for key, words in investor_list.other_names().items()}, key=SEARCH,
            place=browser_store.PREFIX + country_choice.stored("investors"), hint=HINT, first=[("investor", key) for key in first], missing=MISSING,
        )


def _down(c):
    return "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"


def draw_style(c):
    st.html(f"""
<style>
/* What the search finds lies over whatever comes after it */
.st-key-sm_search {{max-width: 34rem;}}
[data-testid="stLayoutWrapper"]:has(> .st-key-sm_search) {{position: relative; z-index: 20;}}
.ti-tabs {{display: flex; gap: 1.7rem; border-bottom: 1px solid {c["line"]}; margin-top: .2rem;}}
.ti-tabs {{overflow-x: auto; overflow-y: hidden; scrollbar-width: none;}} .ti-tabs a {{display: flex; align-items: center; min-height: 2.75rem; border-bottom: 2px solid transparent; color: {c["muted"]}; font-size: var(--table); font-weight: 500; text-decoration: none; white-space: nowrap;}}
.ti-tabs a:hover {{color: {c["ink"]};}} .ti-tabs a[aria-current] {{color: {c["ink"]}; border-bottom-color: {c["accent"]};}}
.ti-title.page-title {{font-size: var(--block-title); font-weight: 600; letter-spacing: 0;}}
.ti-page p, .ti-page h1, .ti-page h2 {{margin: 0; padding: 0;}}
.ti-small {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}}
.ti-up {{color: {c["up"]};}} .ti-down {{color: {_down(c)};}}
.ti-page a:not(.ti-more-link, .ti-back) {{color: {c["link"]}; text-decoration: none;}} .ti-page a:hover b {{text-decoration: underline;}}
.ti-who {{display: inline-flex; align-items: center; max-width: 100%; vertical-align: middle;}} .ti-who > span {{min-width: 0;}}
.ti-who small {{display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .ti-who b {{display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; font-weight: 600;}} .ti-who small, .ti-page td > small {{color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}}
.ti-more-link {{display: inline-block; padding: .4rem 0; color: {c["ink"]}; font-weight: 500; text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: .2em;}}
/* What they did last quarter: the answer, and beside it the stocks behind it */
.ti-answer {{display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 1.5rem 3.5rem; margin-top: .3rem;}} .ti-answer > div {{display: flex; flex-direction: column;}} .ti-answer > div > :last-child {{margin-top: auto; padding-bottom: .8rem;}}
.ti-page :is(.ti-answer, .ti-agreed) h2, .ti-answer h2, .ti-agreed h2 {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; text-wrap: balance;}}
.ti-page .said {{margin: .7rem 0 .9rem; color: {c["muted"]}; font-size: var(--text); line-height: 1.6; max-width: 34em;}} .ti-page .said b {{color: {c["ink"]}; font-weight: 600;}}
.ti-both {{width: 100%; border-collapse: collapse; table-layout: fixed; font-size: var(--table);}}
.ti-both :is(th, td) {{padding: 0; height: 2.55rem; vertical-align: middle; border: 0; border-bottom: 1px solid {c["line"]};}} .ti-both tr:last-child td {{border-bottom: 0;}}
.ti-both th {{height: 1.9rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400; text-align: left;}}
.ti-both :is(th, td):first-child {{width: 32%; padding-right: .6rem;}} .ti-both .since {{width: 17%; text-align: right; font-variant-numeric: tabular-nums;}} .ti-both td.since {{font-weight: 600;}}
.ti-both .sold {{text-align: right; border-right: 1px solid {c["edge"]};}} .ti-both th:is(.sold, .got) {{padding: 0 .5rem;}} .ti-both td b {{line-height: 1.25;}}
.ti-both i {{display: inline-block; width: calc(var(--n) * 72%); height: 1rem; vertical-align: middle; border-radius: 3px;}} .ti-both .sold i {{background: {_down(c)}; border-radius: 3px 0 0 3px;}} .ti-both .got i {{background: {c["up"]}; border-radius: 0 3px 3px 0;}}
.ti-both td:is(.sold, .got, .since) {{white-space: nowrap;}} .ti-both :is(.sold, .got) span {{padding: 0 .45rem; font-variant-numeric: tabular-nums;}}
.ti-new :is(th, td):nth-child(1) {{width: 38%;}} .ti-new :is(th, td):nth-child(2) {{width: 26%; padding-right: .5rem;}} .ti-new :is(th, td):nth-child(3) {{width: 17%; text-align: right;}} .ti-new :is(th, td):nth-child(4) {{width: 19%; text-align: right;}} .ti-both td.num b {{font-weight: 600;}}
.ti-count {{list-style: none; margin: 0 0 1rem !important; padding: 0 !important; max-width: 20rem;}} .ti-count li.ti-small {{font-size: var(--small);}} .ti-count li:not(.ti-small) {{display: flex; justify-content: space-between; align-items: center; margin: 0; padding: .3rem 0; font-size: var(--table);}} .ti-count li {{display: flex; justify-content: space-between;}} .ti-count .face {{width: 28px; height: 28px; margin-right: .6rem;}} .ti-count > li > b {{font-weight: 600;}}
/* Where they agree: the same bars, with how many own each stock and who bet the most on it */
.ti-agreed {{margin-top: 1rem;}} .ti-agree {{margin-top: 1rem;}} .ti-agree th {{position: sticky; top: var(--bar); z-index: 2; background: {c["surface"]};}} .ti-agree td {{height: 3.2rem;}}
.ti-agree :is(th, td):first-child {{width: 27%;}} .ti-agree .own {{width: 10%; text-align: right; font-variant-numeric: tabular-nums;}} .ti-agree .own b {{font-weight: 600;}} .ti-agree td:is(.own, .bet) :is(b, small) {{display: block;}} .ti-agree td small {{color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}} .ti-agree .bet {{width: 21%; padding-left: 1.6rem;}} .ti-agree .since {{width: 11%;}}
.ti-both .group th {{height: 2.4rem; width: auto; vertical-align: bottom; padding: 0 0 .4rem; color: {c["ink"]}; font-size: var(--table); font-weight: 600;}}
.ti-new td:first-child small {{display: none;}}  /* phones show the buyer there and not in a column */
.ti-for {{margin: .9rem 0 0 !important;}} .ti-copied {{display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 1.2rem 3.5rem; margin-top: 1.2rem;}} .ti-copied h2 {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.22; text-wrap: balance;}}
.ti-copied section {{display: grid; grid-template-columns: 10.5rem minmax(0, 1fr); gap: 1rem; padding: .7rem 0; border-top: 1px solid {c["line"]};}} .ti-copied section:first-child {{border: 0; padding-top: 0;}} .ti-copied h3 {{margin: 0; padding: 0; font-size: var(--table); font-weight: 600; letter-spacing: 0;}} .ti-copied h3 small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.ti-copied ul {{list-style: none; margin: 0 !important; padding: 0 !important;}} .ti-copied li {{display: grid; grid-template-columns: 6.2rem minmax(0, 1fr) 4rem; align-items: center; gap: .6rem; margin: 0; font-size: var(--table); line-height: 1.6;}} .ti-copied li b {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}}
.ti-copied li i {{position: relative; height: 1.05rem;}} .ti-copied li u {{position: absolute; top: .1rem; bottom: .1rem; border-radius: 2px; background: {c["herd"]};}} .ti-copied li s {{position: absolute; top: -.2rem; bottom: -.2rem; width: 1px; background: {c["ink"]};}} .ti-copied .bought u {{background: {c["mark"]};}} .ti-copied .market u {{background: {c["bars"]};}}
.ti-behind {{margin-top: .8rem;}} .ti-behind summary {{min-height: 2.75rem; line-height: 2.75rem; font-weight: 500; cursor: pointer;}} .ti-behind p {{margin: 0 0 .7rem !important; font-size: var(--small); line-height: 1.6;}}
/* The first lines of a table */
.ti-some td:first-child small {{display: none;}} .ti-some .since {{padding-right: 0;}}
.ti-some {{width: 100%; border-collapse: collapse; font-size: var(--table);}} .ti-some :is(th, td) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .55rem 0 .55rem .7rem; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums;}}
.ti-some th {{color: {c["muted"]}; font-size: var(--small); font-weight: 400;}} .ti-some :is(th, td):first-child {{text-align: left; padding-left: 0; width: 34%; max-width: 0;}} .ti-some td b {{display: block; font-weight: 500;}} .ti-some td:not(:first-child) small {{display: none;}}
/* The choices of the tables, one look for all */
:is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) {{width: 100% !important; min-width: 0;}}
:is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: .4rem;}}
:is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) button {{flex: 0 0 auto; border: 1px solid {c["line"]} !important; border-radius: 99px !important; min-height: 2.1rem; padding: .3rem .85rem; margin: 0 !important; background: {c["surface"]};}}
:is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) button p {{font-size: var(--table); font-weight: 500; white-space: nowrap;}}
:is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) button:is([aria-checked="true"], [data-testid*="Active"]) {{background: {c["tint"]} !important; border-color: {c["accent"]} !important;}} :is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) button:is([aria-checked="true"], [data-testid*="Active"]) p {{color: {c["accent"]};}}
/* Everyone */
.ti-choose {{display: flex; align-items: center; gap: .8rem; margin: .2rem 0 .6rem;}}
.ti-views, .ti-count li.ti-narrow, .ti-short, .ti-who .ti-line {{display: none !important;}} .ti-link {{display: inline-flex; align-items: center; min-height: 2.75rem; font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}
.ti-pills {{display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; min-width: 0; flex: 1;}}
.ti-pills button {{flex: none; font: inherit; font-size: var(--table); font-weight: 500; padding: .3rem .85rem; min-height: 2.1rem; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}}
.ti-pills button:hover {{border-color: {c["accent"]};}} .ti-pills [aria-pressed="true"] {{background: {c["tint"]}; border-color: {c["accent"]}; color: {c["accent"]};}}
.ti-choose select {{display: none; font: inherit; font-size: var(--text); font-weight: 500; min-height: 2.75rem; padding: 0 .7rem; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 12px;}}
.ti-list {{width: 100%; border-collapse: collapse; table-layout: fixed; font-size: var(--table);}}
.ti-list :is(th, td) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .55rem .8rem; text-align: left; vertical-align: middle; line-height: 1.4;}} .ti-list :is(th, td) + :is(th, td) {{border-left: 1px solid {c["line"]};}}
.ti-list :is(th, td):first-child {{padding-left: 0; width: 24%;}} .ti-list[data-name="us"] :is(th, td):first-child {{width: 23%;}} .ti-list[data-name="us"] :is(th, td):nth-child(2) {{width: 20.5%;}} .ti-list[data-name="us"] :is(th, td):nth-child(5) {{width: 9.5%;}} .ti-list td.num small {{white-space: nowrap;}} .ti-list[data-name="us"] :is(th, td):last-child {{width: 11.5%; padding-right: 0;}}
.ti-list[data-name="us"] td {{height: 5.4rem; padding-top: .4rem; padding-bottom: .4rem;}} .ti-list td.move small i {{font-style: normal; font-weight: 600;}} .ti-list td:first-child .face {{width: 68px; height: 68px; margin-right: .85rem;}} .ti-list td:first-child b {{font-size: var(--text);}} .ti-list[data-name="us"] td:first-child .ti-who small {{white-space: normal;}}
.ti-list td.move .ti-who small {{white-space: normal;}} .ti-list td.owns .ti-who {{display: flex; min-height: 1.75rem;}} .ti-list td.owns .ti-who > span {{display: flex; flex: 1; align-items: baseline; justify-content: space-between; gap: .5rem;}} .ti-list td.owns b {{display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500;}} .ti-list td.owns small {{flex: none; font-variant-numeric: tabular-nums;}} .ti-list td.owns .logo {{width: 22px; height: 22px; margin-right: .5rem;}} .ti-list[data-name="in"] :is(th, td):nth-child(2) {{width: 14%;}} .ti-list[data-name="in"] :is(th, td):nth-child(3) {{width: 16%;}} .ti-none {{color: {c["muted"]};}} .ti-legend, .said-so {{display: none !important;}} .ti-list th small {{display: block; font-size: var(--small);}} .ti-list .num {{text-align: right; font-variant-numeric: tabular-nums;}} .ti-list td.num b {{font-weight: 600;}} .ti-list td.num small {{display: block;}}
.ti-list th {{position: sticky; top: var(--bar); z-index: 2; background: {c["surface"]}; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.ti-list th button {{font: inherit; color: inherit; background: none; border: 0; padding: .2rem 0; cursor: pointer; text-align: inherit;}} .ti-list th button:hover {{color: {c["ink"]}; text-decoration: underline;}}
.ti-list th button::after {{content: " ↕\\fe0e"; color: {c["edge"]};}} .ti-list th.num button {{position: relative; text-align: right;}} .ti-list th.num button::after {{position: absolute; right: 100%; padding-right: .2rem;}} .ti-list[data-name="us"] th:last-child button::after {{position: static; padding: 0;}} .ti-list [aria-sort="descending"] button::after {{content: " ↓"; color: {c["accent"]};}} .ti-list [aria-sort="ascending"] button::after {{content: " ↑"; color: {c["accent"]};}} .ti-list th:not([aria-sort="none"]) button {{color: {c["ink"]}; font-weight: 500;}}
.ti-list [hidden] {{display: none !important;}}
.ti-list tbody tr:hover {{background: {c["stripe"]};}}
.ti-list td .ti-small {{white-space: nowrap;}}
.ti-some + *, .ti-page > .ti-small {{margin-bottom: .3rem;}} .ti-more {{display: block; width: 100%; min-height: 2.75rem; margin-top: .9rem; font: inherit; font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px; cursor: pointer;}} .ti-more[hidden] {{display: none;}} .ti-more:hover {{border-color: {c["accent"]}; background: {c["tint"]};}}
.ti-page :is(a, button, select):focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
/* One investor */
.ti-back {{display: inline-flex; align-items: center; min-height: 2.2rem; color: {c["muted"]}; font-weight: 500; text-decoration: none;}} .ti-back:hover {{color: {c["ink"]}; text-decoration: underline;}}
.ti-head {{display: flex; align-items: center; gap: 1.1rem; margin-top: .3rem;}} .ti-head .face {{width: 76px; height: 76px; margin: 0;}} .ti-head .page-lead {{margin-top: .25rem;}}
.ti-facts {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 1.5rem 0 .4rem;}}
.ti-facts div {{padding: 0 1.2rem; border-left: 1px solid {c["line"]}; min-width: 0;}} .ti-facts div:first-child {{padding-left: 0; border: 0;}}
.ti-facts div > :is(span, small) {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.45;}} .ti-facts b {{display: block; margin: .15rem 0; font-size: var(--block-title); font-weight: 600; line-height: 1.35; overflow-wrap: anywhere;}}
.ti-like {{display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 0 2.2rem; margin-top: .4rem;}}
.ti-like > div {{border-top: 1px solid {c["line"]}; padding: .9rem 0;}} .ti-like > div > b {{display: block; margin-top: .5rem; font-weight: 600;}}
.ti-page .face, .ti-page .logo {{flex: none;}} .ti-who .face {{width: 40px; height: 40px; margin: 0 .75rem 0 0;}} .ti-who .logo {{width: 28px; height: 28px; margin: 0 .6rem 0 0; border-radius: 6px;}} .ti-both .logo {{width: 24px; height: 24px;}}
@media (min-width: 1001px) {{.st-key-sm_everyone .block-note {{max-width: none; padding: .4rem 20rem .2rem 0;}} .st-key-sm_everyone {{position: relative;}} .st-key-sm_everyone [data-testid="stLayoutWrapper"]:has(> .st-key-sm_search) {{position: absolute; top: -.2rem; right: 0; width: 19rem;}}}}
@media (max-width: 1000px) {{
  .ti-answer {{grid-template-columns: minmax(0, 1fr); align-items: start;}}
  .ti-list[data-name="us"] :is(th, td):nth-child(n+5), .ti-list[data-name="in"] :is(th, td):nth-child(3), .ti-list td.move .wide {{display: none;}} .ti-list[data-name="us"] :is(th, td):nth-child(2) {{width: 26%;}} .ti-list[data-name="us"] td:first-child small {{white-space: normal;}} .ti-count {{display: none;}} .ti-list :is(th, td):first-child, .ti-list[data-name="us"] :is(th, td):first-child {{width: 26%;}} .ti-list[data-name="in"] :is(th, td):nth-child(2) {{width: 13%;}} .ti-list td:first-child .face {{width: 36px; height: 36px; margin-right: .6rem;}} .ti-list .logo {{width: 22px; height: 22px; margin-right: .45rem;}} .ti-list small {{white-space: nowrap;}} .ti-list[data-name="in"] :is(th, td):nth-child(n+4) {{width: 30%;}} .ti-list :is(th, td) {{padding-left: .5rem; padding-right: .5rem;}}
}}
@media (max-width: 640px) {{
  :is([class*="st-key-sm_what_"], .st-key-sm_list, [class*="st-key-sm_own_"][class*="_what"], .st-key-sm_stakes_what) button {{min-height: 2.75rem;}}
  .ti-tabs {{gap: 1.2rem;}} .ti-copied {{grid-template-columns: minmax(0, 1fr); margin-top: .6rem;}} .ti-copied h2 {{font-size: var(--block-title); line-height: 1.35;}} .ti-copied section {{grid-template-columns: minmax(0, 1fr); gap: .4rem;}} .ti-copied h3 small {{display: inline; margin-left: .5rem;}} .ti-copied {{gap: .8rem;}} .ti-copied > div:first-child {{display: contents;}} .ti-copied > div:last-child {{order: 1;}} .ti-copied > div > :is(.ti-small, details) {{order: 2; margin: 0 !important;}}
  .ti-page .ti-views {{display: flex !important; margin: .5rem 0 .2rem;}} .ti-count li.ti-narrow {{display: flex !important;}}
  .ti-answer[data-view="1"] .ti-both {{display: none;}} .ti-answer[data-view="1"] .ti-count {{display: block; max-width: none; margin: .6rem 0 .8rem !important;}} .ti-count li:not(.ti-small) {{min-height: 2.9rem; border-top: 1px solid {c["line"]}; font-size: var(--text);}} .ti-count li.ti-small {{padding-bottom: .5rem;}}
  .ti-answer {{margin-top: .3rem;}} .ti-page .said {{margin: .5rem 0 .4rem;}} .ti-answer > div {{display: contents;}} .ti-answer > div > :last-child {{padding: 0; order: 3;}} .ti-answer {{gap: 0;}} .ti-answer table {{margin: .6rem 0 .8rem;}} .ti-agreed {{margin-top: .3rem;}}
  .ti-both :is(th, td):first-child {{width: 41%;}} .ti-both i {{width: calc(var(--n) * 58%);}} .ti-both :is(.sold, .got) span {{padding: 0 .3rem;}} .ti-both th:is(.sold, .got) {{padding: 0 .3rem;}} .ti-both td {{height: 2.75rem;}} .ti-both .since {{width: 16%;}}
  .ti-both :is(th, td):first-child {{padding-right: .2rem;}} .ti-both .ti-who .logo {{margin-right: .5rem;}} .ti-count {{display: none;}} .ti-agree .bet, .ti-agree td small, .ti-agree td.own small {{display: none;}} .ti-agree :is(th, td):first-child {{width: 40%; padding-right: .2rem;}} .ti-agree .own {{width: 11%; padding-right: .3rem;}} .ti-agree .since {{width: 15%;}} .ti-agree i {{width: calc(var(--n) * 40%);}} .ti-agree td {{height: 3rem;}} .ti-agree td:first-child .logo {{margin-right: .5rem;}}
  .ti-some .wide {{display: none;}} .ti-some :is(td, td:not(:first-child)) small {{display: block;}} .ti-some td:first-child small {{display: block;}} .ti-some :is(th, td):first-child {{width: 52%; white-space: normal;}}
  .ti-both .fourth {{display: none;}} .ti-both .group th {{height: 2.2rem;}}
  .ti-new :is(th, td):nth-child(2) {{display: none;}} .ti-new :is(th, td):nth-child(1) {{width: 50%;}} .ti-new :is(th, td):nth-child(3) {{width: 20%;}} .ti-new :is(th, td):nth-child(4) {{width: 28%;}} .ti-new td {{height: 3.3rem; padding-top: .4rem; padding-bottom: .4rem;}} .ti-new td:first-child small {{display: block;}}
  .ti-like > div {{display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: .3rem .8rem;}} .ti-like > div > b {{margin: 0;}} .ti-like > div > p {{grid-column: 1 / 3;}}
  .stDataFrame table.two td.words:not(:nth-child(2)) {{white-space: nowrap; max-width: none;}} :is([data-table*="stakes"], [data-table*="sm_own_"], [data-table*="sm_some_"]) table.two :is(th, td):first-child {{min-width: 9.6rem;}} .st-key-block_intro:has(.st-key-sm_together, .st-key-sm_who, [data-table*="stakes"]) .stDataFrame td {{height: 3.1rem !important;}}
  .ti-choose {{flex-direction: column; align-items: stretch; gap: .6rem; margin-top: .5rem;}} .ti-choose select {{display: block;}} .ti-pills {{margin-right: -1.2rem; padding-right: 1.2rem;}} .ti-pills button {{min-height: 2.75rem;}}
  .ti-list, .ti-list tbody {{display: block;}} .ti-list thead {{display: none;}}
  .st-key-sm_everyone .ti-page:has(.ti-list) {{position: relative; display: flex; flex-direction: column;}} .ti-page .ti-legend {{order: -1;}} .ti-list td:first-child {{padding-right: .5rem;}} .ti-choose select {{position: absolute; top: 0; right: 0; width: 9.7rem; min-height: 2.75rem; appearance: none; -webkit-appearance: none; padding: 0 2.3rem 0 .95rem; border-radius: 99px; font-size: var(--table); background: {c["surface"]} url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' fill='none' stroke='%234c5652' stroke-width='2'%3E%3Cpath d='M1 1l5 5 5-5'/%3E%3C/svg%3E") no-repeat right .95rem center;}} .ti-legend {{display: flex !important; align-items: center; min-height: 2.75rem; padding-right: 10.2rem !important; color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}}
  .ti-list tr {{display: grid; grid-template-columns: 64px minmax(0, 1fr) auto; column-gap: 0; padding: .85rem 0; border-bottom: 1px solid {c["line"]};}}
  .ti-list td, .ti-list td + td {{display: block; border: 0; padding: 0; width: auto !important;}} .ti-list td:empty, .ti-list td.none {{display: none;}}
  .ti-list td:first-child .face {{width: 54px; height: 54px; margin-right: .6rem;}} .ti-list td:nth-child(1) {{grid-area: 1 / 1 / 2 / 3;}} .ti-list[data-name="us"] td:nth-child(5), .ti-list[data-name="in"] td:nth-child(2) {{grid-area: 1 / 3 / 2 / 4; display: block; align-self: start;}}
  .ti-list td.move {{grid-column: 2 / 4; margin-top: .4rem;}} .ti-list td.last {{grid-column: 2 / 4; display: flex; justify-content: space-between; margin-top: .35rem; padding: 0 !important; font-size: var(--small);}} .ti-list td.last::before {{content: attr(data-says); color: {c["muted"]};}}
  .ti-list td.move .ti-who {{display: flex;}} .ti-list td.move .ti-who > span {{display: flex; flex: 1; align-items: baseline; justify-content: space-between; gap: .6rem;}} .ti-list td.move b {{font-weight: 500;}} :is(.ti-list, .ti-both) .wide {{display: none;}} .ti-list td.move small {{flex: none;}}
  .ti-list td.move .logo {{width: 20px; height: 20px; margin-right: .45rem;}} .ti-list .said-so {{display: inline !important;}} 
  /* The investors come first: one sentence above them, two lines for each, and their own search below them, as the one at the top finds them too */
  .ti-page .ti-short, .ti-page.ti-short, .ti-who .ti-line {{display: block !important;}} .ti-page .ti-link.ti-short {{display: inline-flex !important; order: 1; color: {c["accent"]}; font-size: var(--table); text-decoration: none;}} .ti-page.ti-short {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5; margin: .2rem 0;}}
  .ti-page.ti-lead h2, .ti-page.ti-agreed h2 {{font-size: var(--block-title); letter-spacing: -.01em; line-height: 1.35;}} .ti-lead .said {{margin: .3rem 0 0 !important;}} .ti-lead .said .wide, .ti-lead .ti-both, .ti-page.ti-lead .ti-views, .ti-lead .ti-count, .ti-lead p.ti-small {{display: none !important;}}
  .st-key-sm_everyone > .stElementContainer:has(.block-head), :is(.st-key-sm_everyone, .st-key-sm_together) > .stElementContainer:has([data-testid="stCaptionContainer"]) {{display: none !important;}}
  .st-key-sm_everyone [data-testid="stLayoutWrapper"]:has(> .st-key-sm_search) {{order: 1;}} .st-key-sm_everyone > .stElementContainer:has(details.words) {{order: 2;}}
  .ti-list td:first-child .ti-who small:not(.ti-line), .ti-list td.owns, .ti-list[data-name="in"] td.move, .ti-list td.last {{display: none;}} .ti-list[data-name="us"] td {{height: auto; padding: 0;}} .ti-list[data-name="us"] td:first-child {{padding-right: .5rem;}}
  .ti-list[data-name="us"] td.move:not(.none) {{display: grid; grid-template-columns: 3.4rem minmax(0, 1fr); align-items: center; margin-top: .3rem; font-size: var(--table);}} .ti-list[data-name="us"] td.move::before {{content: attr(data-says); color: {c["muted"]}; font-size: var(--small);}} .ti-list[data-name="us"] td.move b {{display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .ti-list[data-name="us"] td.move small {{color: {c["ink"]}; font-variant-numeric: tabular-nums;}}
  /* What the list is ordered by shows too */
  .ti-list[data-name="in"][data-by="new"] td.got:not(.none) {{display: block;}} .ti-list[data-by="since"] td.last {{display: flex;}} .ti-list[data-by="worth"] td:nth-child(3) {{display: block; grid-column: 2 / 4; margin-top: .3rem; text-align: left;}}
  .ti-list td small.wide {{display: none;}} .ti-list tbody {{display: flex; flex-direction: column;}} .ti-list tr:has(.ti-old) {{order: 1;}} .ti-who .ti-line {{overflow: visible; white-space: normal;}} .ti-who .ti-line b {{font-weight: 500; color: {c["ink"]};}}
  .ti-pills {{mask-image: linear-gradient(to right, #000 calc(100% - 3rem), transparent); -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 3rem), transparent);}}
  .ti-head .face {{width: 60px; height: 60px;}} .ti-head {{gap: .9rem;}}
  .ti-facts {{grid-template-columns: 1fr 1fr; gap: 1.1rem 0; margin-top: 1.1rem;}} .ti-facts div {{padding: 0 .9rem;}} .ti-facts div:nth-child(odd) {{padding-left: 0; border: 0;}} .ti-facts div:nth-child(even) {{padding-right: 0;}}
}}
/* A wide table swipes on a phone. What its edge cuts off fades until the end is reached, so that nobody reads half a number */
@keyframes ti-edge {{0%, 98% {{mask-image: linear-gradient(to right, #000 calc(100% - 1rem), transparent); -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 1rem), transparent);}} 100% {{mask-image: none; -webkit-mask-image: none;}}}}
@media (max-width: 1000px) {{@supports (animation-timeline: scroll()) {{:is(.st-key-block_intro, .st-key-block_changes, .st-key-block_investor) .stDataFrame {{animation: ti-edge linear both; animation-timeline: scroll(self inline);}}}}}}
.sm-map {{position: relative; width: 100%; margin: .2rem 0 .3rem;}}
.sm-map > * {{position: absolute; border: 1px solid {c["surface"]}; border-radius: 6px; overflow: hidden; display: flex; flex-direction: column; align-items: center;
  justify-content: center; text-align: center; line-height: 1.25; color: {c["ink"]} !important; background: {c["line"]}; font-size: var(--small); text-decoration: none !important;}}
.sm-map b {{font-weight: 600; font-size: var(--small);}}
.sm-map .large b {{font-size: var(--block-title); max-width: calc(100% - 14px);}}
.sm-map .large {{font-size: var(--text);}}
.sm-map i {{font-style: normal;}}
.sm-map .up {{background: color-mix(in srgb, {c["up"]} 26%, {c["surface"]});}}
.sm-map .down {{background: color-mix(in srgb, {_down(c)} 24%, {c["surface"]});}}
.sm-map .up.much {{background: {c["up"]}; color: {c["on_accent"]} !important;}}
.sm-map .down.much {{background: {_down(c)}; color: {c["on_accent"]} !important;}}
.sm-map a:is(:hover, :focus-visible) {{outline: 2px solid {c["ink"]}; outline-offset: -2px;}}
.sm-map:is(.sm-middle, .sm-tall) {{display: none;}}
@media (max-width: 1000px) {{.sm-map.sm-wide {{display: none;}} .sm-map.sm-middle {{display: block;}}}}
@media (max-width: 640px) {{.sm-map.sm-middle {{display: none;}} .sm-map.sm-tall {{display: block;}}}}
</style>
""")


def _write(text):
    return html.escape(str(text), quote=True)


def _short(ticker, name):
    """A company's name as people say it, without the symbol that the reports write behind some."""
    return SAID.get(ticker) or portfolio_health.short_name(tables.plain_name(name))


def _stock(ticker, name, small="", known=()):
    """A company with a line below it, as a link where we have a page for it. bullarrow.com puts its logo in front."""
    inside = f"<span><b>{_write(_short(ticker, name))}</b>{f'<small>{small}</small>' if small else ''}</span>"
    return f'<a class="ti-who" href="stock?stock={quote(ticker)}" target="_self">{inside}</a>' if ticker in known else f'<span class="ti-who">{inside}</span>'


def _investor(key, item, small=None, line=""):
    """A link with the name and the firm. line is what a phone shows instead of the firm."""
    small = small if small is not None else item.firm if item.person else ""
    return f'<a class="ti-who" href="top-investors?{PARAM}={key}" target="_self"><span><b>{_write(item.name)}</b>{f"<small>{_write(small)}</small>" if small else ""}{f"<small class=ti-line>{line}</small>" if line else ""}</span></a>'


def _moved_text(value, digits=1):
    """A change in percent, in green or red."""
    if pd.isna(value):
        return ""
    text = f"{abs(value):.{digits}%}"
    return text if not text.strip("0.%") else f'<span class="{"ti-up" if value > 0 else "ti-down"}">{"+" if value > 0 else "−"}{text}</span>'


def _plain(value):
    """A change in percent without a color: −2.8%."""
    return f"{value:+.1%}".replace("-", "−")


def draw_tabs(open_tab):
    """The page's title and its tabs. Every tab has an address of its own."""
    links = "".join(f'<a href="top-investors{f"?{LIST}={which}" if which else ""}" target="_self"{" aria-current=page" if which == open_tab else ""}>{_write(tab.name)}</a>'
                    for which, tab in TABS[country_choice.current().code].items())
    st.html(f'<div class="ti-page"><h1 class="page-title ti-title">{TITLE}</h1><nav class="ti-tabs" aria-label="{TITLE}">{links}</nav></div>')


def draw_head(name, about, key=""):
    """The top of one investor's page. about is a line in plain words."""
    face = f' data-face="{_write(key)}"' if key else ""
    st.html(f'<div class="ti-page"><a class="ti-back" href="top-investors" target="_self">‹ All Investors</a><div class="ti-head">{f"<span{face}></span>" if key else ""}'
            f'<div><h1 class="page-title">{_write(name)}</h1><p class="page-lead">{_write(about)}</p></div></div></div>')


def _facts(rows):
    """rows of (what it is, the figure as HTML, a line about it)."""
    st.html('<div class="ti-page ti-facts">' + "".join(f"<div><span>{_write(name)}</span><b>{value}</b><small>{_write(about)}</small></div>" for name, value, about in rows) + "</div>")


def draw_table(name, columns, rows, kinds, first=FIRST_ROWS, legend=""):
    """The list of investors. columns are (title, what it sorts by or nothing, its class, a line below it), legend
    says on a phone, which has no heads, what the rows show, rows are (HTML of the cells, their kinds, {what it
    sorts by: value}) and kinds {name: title} are the choices above it, which investors.js draws."""
    heads = "".join(f'<th scope="col"{f" class={style}" if style else ""}{f" data-sort={by} data-title={chr(34)}{_write(title)}{chr(34)}" if by else ""}>{_write(title)}{f"<small>{_write(below[0])}</small>" if below else ""}</th>' for title, by, style, *below in columns)
    lines = []
    for cells, own, values in rows:
        about = "".join(f' data-{by}="{value:.6g}"' for by, value in values.items() if pd.notna(value))
        lines.append(f'<tr data-kinds="{" ".join(own)}"{about}{"" if next(iter(kinds)) in own else " hidden"}>{cells}</tr>')
    st.html(f'<div class="ti-page">{f"""<p class="ti-legend">{_write(legend)}</p>""" if legend else ""}<table class="ti-list" data-name="{name}" data-first="{first}" data-kinds="{_write(json.dumps(kinds))}"><thead><tr>{heads}</tr></thead><tbody>{"".join(lines)}</tbody></table></div>')
    visitor_tools.draw_investors_script()


def _change(what, change):
    """The latest change in one word or as a percentage: New, ▲ 99%."""
    if what in (smart.ADDED, smart.TRIMMED):
        arrow = "▲" if what == smart.ADDED else "▼"
        return f"{arrow} {abs(change):,.0%}" if pd.notna(change) else f"{arrow} {what}"
    return "" if what == smart.HELD else what


def _tone(what):
    return "up" if what in (smart.NEW, smart.ADDED) else "down" if what in (smart.TRIMMED, *GONE) else ""


SYMBOL = re.compile(r" \(([A-Z.]+)\)$")  # how the names of securities that we have no page for end


def _symbol(name):
    found = SYMBOL.search(name)
    return found[1] if found else ""


def _label(ticker, name):
    return countries.short(ticker) if ticker else _symbol(name) or name.split()[0]


def _placed(table, width, height, most):
    """(holding, its label, its tile) for as many of the largest holdings as have room for their label, but most at the most."""
    labels = [_label(*pair) for pair in zip(table["ticker"], table["name"])]
    for count in range(min(most, len(table)), 0, -1):
        places = smart.tiles(table["weight"].head(count), width, height)
        if count == FEW_ON_MAP or all(wide > LETTER * len(label) + 4 and tall > LINE for label, (_, _, wide, tall) in zip(labels, places)):
            return zip(table.head(count).itertuples(), labels, places)


def _wrapped(text, room):
    """How many lines a text takes with room for so many letters in each. Endless if a word is longer than that."""
    lines, used = 1, 0
    for word in text.split():
        if len(word) > room:
            return float("inf")
        if used and used + 1 + len(word) > room:
            lines, used = lines + 1, 0
        used += bool(used) + len(word)
    return lines


def draw_map(table, stocks, size_of="part of the portfolio"):
    """The largest holdings as tiles: as large as their part of the portfolio, in the color of what the investor did last. table has
    ticker, name, weight, action and change, the largest first."""
    table = table[table["weight"] > 0]
    if len(table) < FEW_ON_MAP:
        return
    drawn = []
    for shape, (width, height, most) in SHAPES.items():
        cells = []
        for row, label, (left, top, wide, tall) in _placed(table, width, height, most):
            tone, change = _tone(row.action), _change(row.action, row.change)
            name, wanted = _short(row.ticker, row.name), 10 * len(change) + 10
            large = tall > 4 * LINE and wide > wanted
            rest = 1 + bool(change)  # lines below the name
            if large and _wrapped(name, (wide - 24) / NAME_LETTER) * 1.3 + rest < tall / LINE:
                label = name
            elif _wrapped(name, (wide - 5) / SMALL_LETTER) + rest <= tall / LINE:
                label, large = name, False
            else:
                large = large and wide > LARGE_LETTER * len(label) + 8
            much = " much" if tone and (row.action == smart.NEW or abs(row.change) >= MUCH) else ""
            lines = [f"<b>{html.escape(label)}</b>"] + [f"<span>{row.weight:.1%}</span>"] * (wide > 44) + [f"<i>{change}</i>"] * (bool(change) and wide > 7.5 * len(change) + 8)
            size = " large" if large else ""
            place = f"left:{left / width:.2%};top:{top / height:.2%};width:{wide / width:.2%};height:{tall / height:.2%}"
            title = html.escape(f"{row.name}, {row.weight:.1%}" + (f", {change}" if change else ""), quote=True)
            shared, inside = f'class="{tone}{much}{size}" style="{place}" title="{title}"' + " data-plain" * (wide < 50 or tall < (len(lines) + 2.5) * LINE), "".join(lines if label == name else lines[:max(int(tall // LINE), 1)])
            cells.append(f'<a href="stock?stock={quote(row.ticker)}" target="_self" {shared}>{inside}</a>' if row.ticker in stocks.index else f"<div {shared}>{inside}</div>")
        drawn.append(f'<div class="sm-map sm-{shape}" style="aspect-ratio:{width}/{height}">{"".join(cells)}</div>')
    st.html("".join(drawn))
    st.caption(f"Size: {size_of}. Green: bought. Red: sold some. Gray: no change." + (f" Stronger color: new, or a change of {MUCH:.0%} or more." if table["change"].notna().any() else ""))


def _colored(shown, colors):
    """The table with its latest changes in green and red. A security that we have no page for shows its symbol under Ticker, too."""
    shown = shown.assign(Ticker=[ticker or _symbol(name) for ticker, name in zip(shown["Ticker"], shown["Company"])], Company=shown["Company"].str.replace(SYMBOL, "", regex=True))
    tones = {"▲": colors["up"], "N": colors["up"], "+": colors["up"], "▼": _down(colors), "S": _down(colors), "O": _down(colors), "-": _down(colors)}
    return shown.style.map(lambda text: f"color: {tones[text[0]]}" if text and text[0] in tones else "", subset=[name for name in ("Latest Change", "Change", "About How Much") if name in shown]).format({"Ticker": countries.short})


def _table_height(count, most=15):
    return 36 * (min(count, most) + 1) + 3


def _day(text, short=False):
    day = pd.Timestamp(text)
    return f"{day:%b}" * short + f"{day:%B}" * (not short) + f" {day.day}, {day.year}"


def _months(quarter):
    """The months of the quarter that ends on a day: Jul to Sep 2026."""
    end = pd.Timestamp(quarter)
    return f"{end - pd.offsets.MonthBegin(3):%b} to {end:%b %Y}"


# ---------------------------------------------------------------- the USA


def _since(tickers, quarter, stocks):
    """How far each price moved since the report's date, in percent."""
    return since_report(quarter)[0].reindex(tickers).to_numpy() * 100


def since_report(quarter):
    """(the change of every stock since a quarter's end as a fraction, that of the S&P 500, the day of the newest price)"""
    return _moved(tuple(data.modified(name) for name in ("prices", "funds", "monthly_closes")), country_choice.current().code, pd.Timestamp(quarter))


@st.cache_data(show_spinner=False, max_entries=8)
def _moved(modified, code, quarter):
    """From the daily prices, which count dividends. They cover a year, so for an older report the price then is a month's last one."""
    country = countries.named(code)
    prices, funds = data.load("prices", country), data.load("funds", country)
    prices = prices.join(funds[funds.columns.difference(prices.columns)])
    now, day = prices.ffill(limit=5).iloc[-1], prices.index[-1]
    if quarter >= prices.index[0]:
        return now / prices[:quarter].iloc[-1] - 1, funds["SPY"].iloc[-1] / funds["SPY"][:quarter].iloc[-1] - 1, day
    then = data.load("monthly_closes", country)[:quarter].iloc[-1]
    return now / then.reindex(now.index) - 1, funds["SPY"].iloc[-1] / then["SPY"] - 1, day


def _company(table, stocks):
    funds = data.load("fund_list")
    return table["ticker"].map(stocks["company"]).fillna(table["ticker"].map(dict(zip(funds["ticker"], funds["name"])))).fillna(table["name"])


def _money_column(help=None):
    return st.column_config.NumberColumn(format="$%,.0f", help=help)


MOVED = st.column_config.NumberColumn(format="%+.0f%%", help="Change in the number of shares since the quarter before")


def _signed(amounts):
    return ["" if pd.isna(value) or not value else ("+" if value > 0 else "-") + countries.money(abs(value)) for value in amounts]


def _draw_owned(key, table, quarter, stocks, colors, since=True):
    """The newest report: what the investor owns, or what was sold out, with the latest change of each. since adds how far prices moved."""
    shown = pd.DataFrame({
        "Ticker": table["ticker"].to_numpy(), "Company": _company(table, stocks).to_numpy(), "Part of Portfolio": table["weight"].to_numpy() * 100,
        "Latest Change": [_change(*pair) for pair in zip(table["action"], table["change"])], "About How Much": _signed(smart.amount(table).where(table["action"].ne(smart.HELD))),
        "Value": [countries.money(value) for value in table["value"]], "Price Since": _since(table["ticker"], quarter, stocks), "Sector": table["ticker"].map(stocks["sector"]).fillna("").to_numpy(),
    })
    if not since:
        shown = shown.drop(columns="Price Since")
    if not (table["shares"] > 0).any():
        shown = shown.drop(columns=["Part of Portfolio", "Value"])
    elif tables.on_phone():  # what they did is worth more of a small screen than the company's name
        shown = shown[["Ticker", "Latest Change", "Part of Portfolio", *(name for name in shown if name not in ("Ticker", "Latest Change", "Part of Portfolio"))]]
    stock_view.draw_clickable(shown, key, _colored(shown, colors), under=UNDER, row_height=36, height=_table_height(len(shown)), placeholder="", column_config={
        "Company": st.column_config.TextColumn(width=180), "Value": st.column_config.TextColumn(help="On the date of the report"),
        "Latest Change": st.column_config.TextColumn(help="Change in the number of shares since the quarter before"),
        "About How Much": st.column_config.TextColumn(help="The shares they bought or sold, at the price on the last day of the quarter"),
        "Part of Portfolio": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=max(float(table["weight"].max() * 100), 1.0), help="Share of all the stocks in the report"),
        "Price Since": st.column_config.NumberColumn(format="%+.0f%%", help=f"How far the price moved since {_day(quarter)}"),
    })


def _draw_moves(key, found, many, stocks, colors):
    """What the investor bought and sold in an older quarter, or in several."""
    shown = pd.DataFrame({
        "Ticker": found["ticker"].to_numpy(), "Company": _company(found, stocks).to_numpy(), "Change": [_change(*pair) for pair in zip(found["action"], found["change"])],
        "About How Much": _signed(found["amount"].where(found["shares"] > found["sharesBefore"], -found["amount"])), "When": found["quarter"].map(_months).to_numpy(),
        "Part of Portfolio": found["weight"].where(found["shares"] > 0).to_numpy() * 100,
    })
    if not many:  # the quarter stands above the table
        shown = shown.drop(columns="When")
    stock_view.draw_clickable(shown, key, _colored(shown, colors), under=UNDER, row_height=36, height=_table_height(len(shown)), placeholder="", column_config={
        "Company": st.column_config.TextColumn(width=180), "Change": st.column_config.TextColumn(help="Change in the number of shares since the quarter before"),
        "About How Much": st.column_config.TextColumn(help="The shares they bought or sold, at the price on the last day of the quarter"),
        "When": st.column_config.TextColumn(help="The reports name the quarter, not the day"), "Part of Portfolio": st.column_config.NumberColumn(format="%.1f%%", help="After the change")})


def draw_stocks(key, own, moves, past, last, stocks, colors):
    """The stocks of one investor, with buttons for what happened to them and a choice of the quarter. own is the newest report beside
    the one before, and past has one row per quarter."""
    known = past[past["new"].notna()].sort_values("quarter", ascending=False)
    newest, year = last["quarter"], "Past Year"
    quarters = [newest, *(quarter for quarter in known["quarter"] if quarter != newest)]
    left, right = st.columns([3.15, 1], vertical_alignment="bottom")
    chosen = right.selectbox("When", [*quarters, year] if len(known) > 1 else quarters, key=f"sm_when_{key}", label_visibility="collapsed",
                             format_func=lambda quarter: quarter if quarter == year else _months(quarter))
    counts = known.set_index("quarter")[list(smart.COUNTS)].rename(columns=smart.COUNTS)
    counts = (counts.sum() if chosen == year else counts.reindex([chosen]).iloc[0]).fillna(0).astype(int)
    what = left.segmented_control("What They Did", ["All", *counts.index], default="All", required=True, key=f"sm_what_{key}", label_visibility="collapsed",
                                  format_func=lambda name: name if name == "All" else f"{name} ({counts[name]:,})")
    if chosen == newest:
        found = own[own["shares"] > 0] if what == "All" else own[own["action"].eq(what)]
        total = last["positions"] if what == "All" else counts[what]
        found = found.assign(size=found["value"].where(found["shares"] > 0, found["valueBefore"])).sort_values("size", ascending=False)
    else:
        found = moves if chosen == year else moves[moves["quarter"].eq(chosen)]
        found = (found if what == "All" else found[found["action"].eq(what)]).sort_values(["quarter", "amount"], ascending=False)
        total = counts.sum() if what == "All" else counts[what]
    if found.empty:
        st.info("None in this period.")
        return
    table = f"sm_stocks_{key}_{chosen}_{what}"
    if chosen == newest:
        _draw_owned(table, found, newest, stocks, colors)
    else:
        _draw_moves(table, found, chosen == year, stocks, colors)
    st.caption((f"The largest {len(found):,} of {total:,} are listed. " if total > len(found) else "") + "Investors report which quarter they traded in, not the day.")


def _draw_options(table, stocks):
    shown = pd.DataFrame({
        "Ticker": table["ticker"].to_numpy(), "Company": _company(table, stocks).to_numpy(), "Kind": table["kind"].map(OPTION_NAMES).to_numpy(),
        "Shares Behind Them": table["shares"].to_numpy(), "Value of Those Shares": table["value"].to_numpy(),
    })
    stock_view.draw_clickable(shown, "sm_options", under=UNDER, row_height=36, height=_table_height(len(shown)), placeholder="", column_config={
        "Company": st.column_config.TextColumn(width=210), "Kind": st.column_config.TextColumn(width=190),
        "Shares Behind Them": st.column_config.NumberColumn(format="%,.0f"), "Value of Those Shares": _money_column()})
    st.caption("The value is that of the shares behind the options, not what the investor paid. The options themselves cost much less. "
               "A put can also protect shares the investor owns elsewhere.")


def _largest(moves):
    """(the largest purchase, the largest sale) of one investor's changes, or None where there is none."""
    did = smart.action(moves)
    return tuple(next(moves[did.isin(kinds)].sort_values("amount", ascending=False).itertuples(), None) for kinds in ((smart.NEW, smart.ADDED), (smart.TRIMMED, smart.SOLD)))


def _how_much(row):
    """The size of a change and what it was, in a few words: $2.1B, a new stake."""
    size = countries.money(row.amount)
    if row.sharesBefore == 0:
        return f"{size}, a new stake"
    if row.shares == 0:
        return f"{size}, all of it"
    change = row.shares / row.sharesBefore - 1
    return f"{size}, {abs(change):.0%} {'more' if change > 0 else 'less'} than before" if change <= smart.MOST_CHANGE else f"{size}, many times more than before"


def _since_day(quarter, newest):
    """A report's day in a title. The year only stands with an old one."""
    day = _day(quarter, short=True)
    return day.partition(",")[0] if quarter == newest else day


def _change_facts(bought, sold):
    return [("Largest Purchase", _write(_short(bought.ticker, bought.name)) if bought else "None", _how_much(bought) if bought else ""),
            ("Largest Sale", _write(_short(sold.ticker, sold.name)) if sold else "None", _how_much(sold) if sold else "")]


def _size_fact(value, before, positions):
    against = f"{'Up' if value >= before else 'Down'} {abs(value / before - 1):.0%} in the quarter, " if before and before > 0 else ""
    count = f"{positions:,} {'stock' if positions == 1 else 'stocks'}"
    return "Reported US Stocks", countries.money(value), f"{against}{count}"


def _count_changes(table, last):
    """How many changes the report has. The files keep only the largest of a firm with thousands, but its totals count them all."""
    return max(int(smart.action(table).isin(smart.COUNTS.values()).sum()), sum(int(last[name]) for name in smart.COUNTS if name in last and pd.notna(last[name])))


def _largest_changes(table):
    found = table[smart.action(table).isin(smart.COUNTS.values())]
    return found.loc[smart.amount(found).abs().sort_values(ascending=False).index].head(TEASED)


def _draw_holdings(held, stocks):
    ten = held["weight"].nlargest(10).sum()
    blocks.heading("largest", "What They Own", f"{ten:.0%} of the money is in the ten largest." if len(held) > 10 else "")
    draw_map(held.assign(name=_company(held, stocks)).sort_values("weight", ascending=False), stocks)


def draw_investor(key, investors, holdings, moves, quarters, colors):
    item, stocks = investors[key], data.scan_table()
    last = smart.latest(quarters).loc[key]
    own = holdings[holdings["investor"].eq(key)]
    shares, options = own[own["kind"].eq(smart.STOCK)], own[own["kind"].ne(smart.STOCK) & (own["shares"] > 0)]
    held, own_moves = shares[shares["shares"] > 0], moves[moves["investor"].eq(key)]
    newest = smart.common(quarters)
    with blocks.block("investor"):
        draw_head(item.name, f"{item.firm}. {item.style}." if item.person else f"{item.style}.", key)
        if last["quarter"] < newest:
            st.warning(f"This is an old report. {item.name}'s last one shows {_day(last['quarter'])}, and there was none for {_day(newest)}.", icon=":material/schedule:")
        past = quarters[quarters["investor"].eq(key)].sort_values("quarter")
        changed = own_moves[own_moves["quarter"].eq(last["quarter"])]
        moved, market, day = since_report(last["quarter"])
        since = smart.since(shares, moved).get(key)
        _facts([
            _size_fact(last["value"], past["value"].iloc[-2] if len(past) > 1 else None, last["positions"]), *_change_facts(*_largest(changed.assign(name=_company(changed, stocks)))),
            (f"Stocks Since {_since_day(last['quarter'], newest)}", _moved_text(since) or "n/a", f"The S&P 500: {_plain(market)}" if pd.notna(since) else "Too many of them have no price here"),
        ])
        st.caption(f"As of {_day(last['quarter'])}, reported to the SEC on {_day(last['filed'])}. They may have traded since. Prices through {_day(day)}, with dividends.")
        _draw_holdings(held, stocks)
        listed = item.person and any(_short(ticker, name) == item.firm for ticker, name in zip(held["ticker"], _company(held, stocks)))
        if below := (f"{item.firm} is {item.name}'s own firm, whose shares trade on the stock market." if listed else "") + logos.credit(key):
            st.caption(below.strip())
    told = _draw_their_stocks(item, stocks)
    with blocks.block("changes", "What They Bought and Sold", "Press a stock to open its page."):
        draw = lambda: draw_stocks(key, shares, own_moves, past, last, stocks, colors)

        def everything():
            if len(options):
                first, second = st.tabs(["Stocks", f"Options ({len(options):,})"])
                with first:
                    draw()
                with second:
                    _draw_options(options, stocks)
            else:
                draw()

        def some():
            if len(found := _largest_changes(shares)):
                _draw_some(found, _count_changes(shares, last), _since(found["ticker"], last["quarter"], stocks) / 100, stocks)
        members.part("holdings", f"See Everything {item.firm if key in investor_list.NOW else item.name} Bought and Sold", f"All {last['positions']:,} stocks, with what was new, added to, trimmed and sold in each quarter.", everything, first=some)
        draw_limits()
    investor_past_view.draw(item.name, item.ciks[0], lambda ticker, name, small: _stock(ticker, stocks["company"].get(ticker, name), small, stocks.index), colors, years=not told)
    draw_alike(key, investors, holdings, quarters, stocks)


def _story_facts(row, story, quarters):
    changed, style = story_view.last_quarter(story)
    return [("Part of the Portfolio", f"{row.part:.1%}", ""), ("Owned Since", investor_past_view.since_text(row, quarters), ""), ("Last Quarter", changed, style)]


STORY_NOTE = "Shares on the last day of each quarter, corrected for splits. Owned since: in every report from then on. What shares were worth when they came or went is counted at the quarter's average price, as the reports don't name the day. Prices are without dividends."


def _draw_their_stocks(item, stocks):
    """The chart of each of the largest stocks, with what the investor did. False if it can't be drawn."""
    found = story_view.stories(item.ciks[0], item.firm, lambda ticker, name: _short(ticker, stocks["company"].get(ticker, name)))
    found = [one for one in found if one[0] in stocks.index]
    if not found:
        return False
    quarters = investor_past_view.load()[-1]
    long = sum(row.first <= quarters[-21] for *_, row, _ in found)
    with blocks.block("their-stocks", "What They Did with Their Largest Stocks", f"{long} of these {len(found)} have been in every report for five years or more." if long else ""):
        items = []
        for ticker, name, part, row, story in found:
            button = f'<span data-logo="{_write(ticker)}"></span><span>{_write(name)}<small>{"Since " if row.first != quarters[0] else ""}{_write(investor_past_view.since_text(row, quarters))}</small></span><em>{part:.0%}</em>'
            items.append((button, story_view.panel(story, story_view.facts(_story_facts(row, story, quarters)), 3)))
        story_view.draw(items, "Stock", side=True, note=f"{STORY_NOTE} Our records start in December 2016.")
    return True


def _draw_some(table, count, since, stocks):
    """The largest changes, for a visitor who sees only these. since is how far each price moved, or None. A phone shows two columns below others."""
    heads = [("Stock", ""), ("Change", ""), ("About How Much", "wide"), ("Part of Portfolio", "wide"), *([("Price Since", "since")] if since is not None else [])]
    about = f'<p class="ti-small">The {len(table)} largest of {count:,} changes in the newest report.</p>' if count > len(table) else ""
    rows = []
    for row, name, amount, moved in zip(table.itertuples(), _company(table, stocks), smart.amount(table), [None] * len(table) if since is None else since):
        size, part = _write(_signed([amount])[0]).replace("-", "−"), f"{row.weight:.1%}" if row.shares else ""
        rows.append(f'<tr><td>{_stock(row.ticker, name, f"{part} of portfolio" if part else "", stocks.index)}</td><td><b>{_change(row.action, row.change)}</b><small>{size}</small></td>'
                    f'<td class="wide">{size}</td><td class="wide">{part or "–"}</td>{"" if since is None else f"""<td class="since">{_moved_text(moved, 0)}</td>"""}</tr>')
    st.html(f'<div class="ti-page">{about}<table class="ti-some"><thead><tr>{"".join(f"""<th scope="col" class="{style}">{title}</th>""" for title, style in heads)}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def draw_alike(key, investors, holdings, quarters, stocks):
    picked = smart.comparable(quarters)
    found = smart.closest(holdings, picked, key) if key in picked else []
    if not found:
        return
    with blocks.block("alike", "Portfolios Most Like This One", "How much of the money is in the same stocks, in the same proportions."):
        cards = []
        for who, share, tickers in found:
            names = [_write(_short(ticker, stocks.at[ticker, "company"])) for ticker in tickers if ticker in stocks.index]
            words = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}" if names else ""
            cards.append(f'<div>{_investor(who, investors[who])}<b>{share:.0%} the Same</b><p class="ti-small">Mostly {words}</p></div>' if words else f'<div>{_investor(who, investors[who])}<b>{share:.0%} the Same</b></div>')
        st.html(f'<div class="ti-page ti-like">{"".join(cards)}</div>')


def draw_firm(key, firms, colors):
    """Someone who isn't in our own list: the largest holdings and what changed, from one report. The kinds of change are tabs and not
    buttons, so that bullarrow.com needs no more than one small file for each of these thousands of investors."""
    last, stocks = firms.loc[key], data.scan_table()
    table = _read_firm(key, FIRMS_FILE.stat().st_mtime_ns)
    held, before = table[table["shares"] > 0], last["valueBefore"]
    table = table.assign(name=_company(table, stocks), amount=smart.amount(table).abs())
    with blocks.block("investor"):
        draw_head(last["name"], last["city"])
        _facts([_size_fact(last["value"], before, last["positions"]), *_change_facts(*_largest(table)), ("In the Ten Largest", f"{held['weight'].nlargest(10).sum():.0%}", "Of the money in these stocks")])
        st.caption(f"As of {_day(last['quarter'])}, reported to the SEC on {_day(last['filed'])}. They may have traded since.")
        if len(held) >= FEW_ON_MAP:
            blocks.heading("largest", "What They Own")
            draw_map(held.assign(name=_company(held, stocks)), stocks)
        blocks.heading("holdings", "What They Bought and Sold", "Press a stock to open its page.")
        kinds = {"All": (held.head(smart.KEPT_OF_EVERYONE), last["positions"]), **{what: (table[table["action"].eq(what)], last[name]) for name, what in smart.COUNTS.items()}}
        kinds = {what: (found, total) for what, (found, total) in kinds.items() if len(found)}

        def everything():
            for tab, (what, (found, total)) in zip(st.tabs([what if what == "All" else f"{what} ({total:,})" for what, (_, total) in kinds.items()]), kinds.items()):
                with tab:
                    _draw_owned(f"sm_firm_{key}_{what}", found, last["quarter"], stocks, colors, since=False)
                    if total > len(found):
                        st.caption(f"The largest {len(found):,} of {total:,} are listed.")
        members.part("holdings", "See Everything They Bought and Sold", "The largest stocks in the report, with what was new, added to, trimmed and sold.", everything,
                     first=lambda: _draw_some(_largest_changes(table), _count_changes(table, last), None, stocks) if len(_largest_changes(table)) else None)
        draw_limits()
    investor_past_view.draw(last["name"], int(key), lambda ticker, name, small: _stock(ticker, stocks["company"].get(ticker, name), small, stocks.index), colors)


def draw_limits():
    blocks.words([
        ("Where This Comes From", "Investors with $100 million or more in US stocks send a list to the SEC every quarter, called a 13F report"),
        ("It Is Late", "The list shows the last day of a quarter and arrives up to 45 days later"),
        ("It Is Not Everything", "Bets against stocks, cash, bonds and most foreign stocks are not in it. A buy can be one half of a bet we can't see"),
        ("Who Decided", "The report covers the whole firm. A famous founder may not have picked a stock, or may have left"),
        ("It Is Not Advice", "They can be wrong, and they won't tell you when they sell"),
    ], "What This Can't Tell You")


@st.cache_data(show_spinner=False, max_entries=2)
def _copied(modified):
    holdings, moves, quarters = load()
    return investor_story.copied(moves, quarters, data.load("stocks", countries.US)["ticker"], data.load("prices", countries.US), data.load("funds", countries.US)["SPY"])


def copied_rows():
    """What came of the stocks that most of them bought and sold, a row per quarter, see investor_story.copied."""
    return _copied(tuple(data.modified(name) for name in ("prices", "funds", "stocks")) + tuple(path.stat().st_mtime_ns for path in (MOVES_FILE, QUARTERS_FILE)))


def _average(value):
    return "0%" if abs(value) < .0005 else f"{value:+.1%}".replace("-", "−")


def _sold_did(better, ahead, count):
    """How the stocks did that they sold, next to those that they bought and to the market."""
    than = "in every quarter" if better == count else "in no quarter" if not better else f"in {better} of {count}"
    return f"What they sold did better than what they bought {than}, and beat the S&P 500 {'in every one' if ahead == count else 'in none' if not ahead else f'in {ahead} of {count}'}."


def draw_copied(stocks):
    """What the stocks did that most of them bought and sold, from the day on which everybody could read it."""
    rows = copied_rows()
    if len(rows) < 2:
        return
    count, behind = len(rows), sum(row["bought"] < row["market"] for row in rows)
    better = sum(row["sold"] > row["bought"] for row in rows)
    worse = behind * 2 >= count
    head = f"The stocks they bought the most did {'worse' if worse else 'better'} than the S&P 500 after {f'each of the last {count}' if behind in (0, count) else f'{behind if worse else count - behind} of the last {count}'} reports."
    ahead = sum(row["sold"] > row["market"] for row in rows)
    said = f"We followed the {investor_story.COPIED} stocks bought by the most investors and the {investor_story.COPIED} sold by the most, from the day each report was due until the next one. {_sold_did(better, ahead, count)}"
    most = max(abs(row[name]) for row in rows for name in ("bought", "sold", "market"))
    low, high = min(0, *(row[name] for row in rows for name in ("bought", "sold", "market"))), max(0, *(row[name] for row in rows for name in ("bought", "sold", "market")))
    room = high - low or most or 1
    lines = ""
    for row in reversed(rows):
        bars = ""
        for name, title in (("bought", "They Bought"), ("sold", "They Sold"), ("market", "S&amp;P 500")):
            value = row[name]
            start, size = (min(value, 0) - low) / room, abs(value) / room
            bars += f'<li class="{name}"><span>{title}</span><i><u style="left: {start:.2%}; width: {size:.2%}"></u><s style="left: {-low / room:.2%}"></s></i><b class="{"ti-up" if value > 0 else "ti-down"}">{_average(value)}</b></li>'
        lines += f'<section><h3>{_day(row["day"], short=True).split(",")[0]} to {_day(row["until"], short=True).split(",")[0]}{", So Far" if row is rows[-1] else ""}<small>Trades of {_months(row["quarter"])}</small></h3><ul>{bars}</ul></section>'

    def names(found):
        return ", ".join(f"{_write(_short(ticker, stocks['company'].get(ticker, ticker)))} {_average(change)}" for ticker, change in found)
    behind_it = "".join(f'<p><b>{_months(row["quarter"])}.</b> Bought: {names(row["top"])}. Sold: {names(row["low"])}.</p>' for row in reversed(rows))
    st.html(f"""<div class="ti-page ti-copied"><div><h2>{head}</h2><p class="said">{said}</p><p class="ti-small">So few quarters prove little. The investors themselves bought weeks or months earlier, at other prices, so this doesn't say how well they did. Past results don't tell what comes next.</p>
<details class="ti-behind"><summary>The Stocks Behind It</summary><p>Averages with the same money in each stock, with dividends. The order is buyers minus sellers. Counted: investors with up to {smart.PICKY} stocks.</p>{behind_it}</details></div><div>{lines}</div></div>""")


def _agreed(key, row, name, picked):
    """What a list of stocks says in one sentence, from its first line."""
    return {
        "owned": f"{row.owners} of {len(picked)} investors own {name}.", "bought": f"{name} had {row.bought} buyers and {row.sold} {'seller' if row.sold == 1 else 'sellers'}.",
        "new": f"{row.new} investors bought {name} for the first time.", "bets": f"{row.bets} investors have 5% or more of their money in {name}.",
        "sold": f"{name} had {row.sold} sellers and {row.bought} {'buyer' if row.bought == 1 else 'buyers'}.",
    }[key]


ORDER = {  # what each list of draw_shared says below its first sentence
    "owned": "No other stock is in more of their portfolios.", "bought": "The order is buyers minus sellers last quarter.", "new": "Stocks that several of them didn't own before last quarter.",
    "bets": "Stocks that are a large part of someone's portfolio.", "sold": "The order is sellers minus buyers last quarter.",
}


def draw_shared(holdings, quarters, stocks, investors, some=False):
    """What many of them own or did. some shows only the first lines, without the choice of lists."""
    picked, quarter = smart.comparable(quarters), smart.common(quarters)
    together = smart.shared(holdings, picked)
    together = together[together.index.isin(stocks.index)]
    with st.container(key="sm_together"):
        key = "owned" if some else st.segmented_control("List", list(smart.SCREENS), format_func=lambda key: smart.SCREENS[key][0], default="owned", required=True, key="sm_list", label_visibility="collapsed")
        found = smart.screen(together, key).head(TEASED_SHARED if some else None).astype(dict.fromkeys(("owners", "new", "bought", "sold", "bets"), int))
        if found.empty:
            st.info("No stock fits right now.")
            return
        moved, _, day = since_report(quarter)
        held = holdings[holdings["investor"].isin(picked) & holdings["kind"].eq(smart.STOCK) & (holdings["shares"] > 0) & holdings["ticker"].isin(found.index)]
        largest = held.sort_values("weight", ascending=False).drop_duplicates("ticker").set_index("ticker")
        most, lines = max(found[["bought", "sold"]].max()), []
        for row in found.itertuples():
            count, below = {"new": (row.new, f"{row.owners} own it"), "bets": (row.bets, f"{row.owners} own it")}.get(key, (row.owners, f"{row.new} new" if row.new else ""))
            bet = largest.loc[row.Index]
            lines.append(f'<tr><td>{_stock(row.Index, stocks.at[row.Index, "company"], _write(stocks.at[row.Index, "sector"]) if pd.notna(stocks.at[row.Index, "sector"]) else "", stocks.index)}</td><td class="own"><b>{count}</b><small>{below}</small></td>{_bars(row.sold, row.bought, most)}'
                         f'<td class="bet"><a href="top-investors?{PARAM}={bet.investor}" target="_self" data-plain>{_write(investors[bet.investor].name)}</a><small>{bet.weight:.1%} of portfolio</small></td><td class="since">{_moved_text(moved.get(row.Index), 0)}</td></tr>')
        first = next(found.itertuples())
        st.html(f"""<div class="ti-page ti-agreed"><h2>{_agreed(key, first, _write(_short(first.Index, stocks.at[first.Index, "company"])), picked)}</h2><p class="said">{ORDER[key]}</p>
<table class="ti-both ti-agree"><thead><tr><th scope="col">Stock</th><th scope="col" class="own">{dict(new="New", bets="Large Bets").get(key, "Own It")}</th><th scope="col" class="sold">Sold</th><th scope="col" class="got">Bought</th><th scope="col" class="bet">Largest Bet</th><th scope="col" class="since"><span class=wide>Price </span>Since {_since_day(quarter, quarter).replace(" ", "&nbsp;")}</th></tr></thead><tbody>{"".join(lines)}</tbody></table></div>""")
        st.html(f'<p class="ti-page ti-short ti-small">{_counted(picked, quarters)} Reported for {_day(quarter)}.</p>')
        st.caption(f"{_counted(picked, quarters)} Owned on {_day(quarter)}, sold and bought from {_months(quarter)}, as reported to the SEC. Prices through {_day(day)}.")


def _by_quarter(moves, quarters):
    """How many of the investors with up to smart.PICKY stocks bought and sold each stock, by quarter: {ticker: ((quarter, bought, sold), ...)}."""
    choosy = quarters[quarters["positions"].le(smart.PICKY) & quarters["new"].notna() & quarters["quarter"].le(smart.common(quarters))]
    table = moves.merge(choosy[["investor", "quarter"]], on=["investor", "quarter"])
    did = smart.action(table)
    table = pd.DataFrame({"ticker": table["ticker"], "quarter": table["quarter"], "bought": did.isin([smart.NEW, smart.ADDED]).astype(int), "sold": did.isin([smart.TRIMMED, smart.SOLD]).astype(int)})
    each, days = table.groupby(["ticker", "quarter"]).sum(), sorted(choosy["quarter"].unique())[-4:]
    return lambda ticker: tuple((day, *(map(int, each.loc[(ticker, day)]) if (ticker, day) in each.index else (0, 0))) for day in days)


def _largest_trades(table, investors, months):
    """Who bought and who sold the most of one stock in the newest quarter, in dollars."""
    did, lines = smart.action(table), ""
    for title, ways, style in (("Largest Purchases", [smart.NEW, smart.ADDED], "hs-up"), ("Largest Sales", [smart.TRIMMED, smart.SOLD], "hs-down")):
        found = table[did.isin(ways)].assign(size=lambda part: part["amount"].abs()).sort_values("size", ascending=False).head(LARGEST_TRADES)
        if len(found):
            lines += f'<li class="ti-small"><b>{title}</b><small>{months}</small></li>'
            lines += "".join(f'<li>{_investor(row.investor, investors[row.investor], "")}<span class="{style}">{"+" if style == "hs-up" else "−"}{countries.money(row.size)}<small class="ti-none">{_size_of_change(row)}</small></span></li>' for row in found.itertuples())
    return lines


def draw_most_owned(holdings, moves, quarters, investors, stocks):
    """The stocks that the most of them own: who bought and sold in each quarter, below the price, and the largest owners."""
    picked = smart.comparable(quarters)
    together = smart.shared(holdings, picked)
    counts, items, newest_of = _by_quarter(moves, quarters), [], []
    newest = moves[moves["quarter"].eq(smart.common(quarters)) & moves["investor"].isin(picked)]
    for ticker in smart.screen(together[together.index.isin(stocks.index)], "owned").head(STOCKS_BY_LOGO).index:
        name = _short(ticker, stocks.at[ticker, "company"])
        story = story_view.crowd(ticker, name, counts(ticker), (int(together.at[ticker, "owners"]), len(picked)), data.bars_version())
        if not story:
            continue
        lines = _largest_trades(newest[newest["ticker"].eq(ticker)], investors, _months(smart.common(quarters)))
        below = f'<ul class="hs-owners">{lines}</ul>'
        newest_of.append(counts(ticker)[-1])
        items.append((f'<span data-logo="{_write(ticker)}"></span>{_write(name)}', story_view.panel(story, below)))
    if items:
        gaps = [abs(bought - sold) for _, bought, sold in newest_of]
        items.insert(0, items.pop(gaps.index(max(gaps))))  # the one on which they differ the most says the most
        story_view.draw(items, "Stock", note=f"The {len(items)} stocks that the most of them own. {_counted(picked, quarters)} A purchase or sale is a change of {smart.SAME:.1%} or more in the number of shares. Prices are without dividends.")
    return bool(items)


def draw_who_owns(holdings, quarters, investors, stocks, some=False):
    """It opens with the stock that most of them bought, so that nobody starts with an empty page. some shows only the largest owners of that one."""
    together = smart.shared(holdings, smart.comparable(quarters))
    usual = next((ticker for ticker in smart.screen(together, "bought").index if ticker in stocks.index), stocks.index[0])
    with st.container(key="sm_who"):
        blocks.heading("who", "Who Owns a Stock?", "" if some else "Pick a stock to see which of these investors own it.")
        listed = stocks["ticker"].tolist()
        ticker = usual if some else st.selectbox("Stock", listed, index=listed.index(usual), placeholder="Search a ticker or company", format_func=data.name_of(), key="sm_stock", label_visibility="collapsed")
        if not ticker:
            return
        found, last = smart.owners_of(holdings, ticker), smart.latest(quarters)
        if found.empty:
            st.info("None of them reported owning it.")
            return
        st.markdown(f"**{len(found)} of these investors {'owns' if len(found) == 1 else 'own'} {html.escape(stocks.at[ticker, 'company'])}.** The largest stakes come first.")
        found = found.head(TEASED if some else None)
        table = pd.DataFrame({
            "Name": [investors[key].name for key in found["investor"]], "Firm": [investors[key].firm if investors[key].person else "" for key in found["investor"]], "Value": [countries.money(value) for value in found["value"]],
            "Part of Portfolio": found["weight"].to_numpy() * 100, "Latest Change": [_change(*pair) for pair in zip(found["action"], found["change"])],
            "As Of": pd.to_datetime(found["investor"].map(last["quarter"])).to_numpy(),
        }, index=found["investor"].to_numpy())

        def follow():
            row = tables.opened(st.session_state["sm_owners"])
            if row is not None:
                open_investor(table.index[row])
        tables.draw(table, hide_index=True, key="sm_owners", on_select=follow, selection_mode="single-cell", under={"Name": "Firm"}, row_height=36, height=_table_height(len(table), 15), placeholder="", column_config={
            "Name": st.column_config.TextColumn(width=180), "Firm": st.column_config.TextColumn(width=200),
            "Part of Portfolio": st.column_config.NumberColumn(format="%.1f%%"), "Latest Change": st.column_config.TextColumn(help="Change in the number of shares since the quarter before"), "As Of": st.column_config.DateColumn(format="MMM D, YYYY")})


def _reported(investors):
    """(investors with a report, holdings, moves, quarters, each one's newest quarter), or None before the first collection."""
    if not MOVES_FILE.exists():
        data.missing("fetch_smart_money.py")
        return None
    holdings, moves, quarters = load()
    last = smart.latest(quarters)
    return {key: item for key, item in investors.items() if key in last.index}, holdings, moves, quarters, last


def _bars(sold, bought, most):
    """Two cells of a table: a bar to the left for how many sold a stock and one to the right for how many bought it."""
    return f'<td class="sold"><span>{sold}</span><i style="--n:{sold / most:.3f}"></i></td><td class="got"><i style="--n:{bought / most:.3f}"></i><span>{bought}</span></td>'


def _counted(picked, quarters):
    """Who is behind the counts. While the reports on the next quarter come in, those who already sent one aren't among them."""
    last, quarter = smart.latest(quarters), smart.common(quarters)
    early = (last["quarter"].gt(quarter) & last["positions"].le(smart.PICKY)).any()
    return f"Counted: the {len(picked)} of {len(last)} investors who own up to {smart.PICKY} stocks{f' and whose newest report is on {_day(quarter)}' if early else ''}."


def _people(title, what, rows, investors, more=""):
    """A few investors with their faces and a figure each. A phone, where room is short, leaves them out or shows them behind a button,
    and then has room for more of them and for a link."""
    lines = "".join(f"<li{' class=ti-narrow' * (at >= 3 and bool(more))}>{_investor(key, investors[key], '')}<b>{figure}</b></li>" for at, (key, figure) in enumerate(rows))
    return f'<ul class="ti-count"><li class="ti-small"><span>{title}</span><span>{what}</span></li>{lines}{f"<li class=ti-narrow>{more}</li>" if more else ""}</ul>'


def _headline(name, side, about, row, change, since):
    """The day's sentence about one stock, and what the reports say about it. They don't say on which day in the quarter someone traded, so
    prices count from the quarter's end, and a sale can be of some shares or of all."""
    count, other = int(row[side]), "sold" if side == "bought" else "bought"
    if about == "price":
        return f"Top investors {side} {name}. It's {'up' if change > 0 else 'down'} {abs(change):.0%} since {since}."
    if about == "all":
        return f"{count} top investors {side} {name}, and none {other} it."
    return f"More top investors {side} {name} than {other} it."


def _did(row, side, of):
    """'17 of 93 top investors bought it and 5 sold at least some of it, 1 of them all of it'"""
    sold = f"sold at least some of it{f', {int(row.out)} of them all of it' if row.out else ''}"
    said = [f"<b>{int(row[side])}</b> of {of} top investors {'bought it' if side == 'bought' else sold}"]
    if other := int(row["sold" if side == "bought" else "bought"]):
        said.append(f"{other} {'bought it' if side == 'sold' else sold}")
    return ", and ".join(said) if side == "sold" else " and ".join(said)


def _did_short(row, side, of, months):
    """The same for a phone: '13 of 93 bought it from July to September 2026. 4 sold some or all of it.'"""
    other = "sold" if side == "bought" else "bought"
    words = {"bought": "bought it", "sold": "sold some or all of it"}
    return f"<b>{int(row[side])}</b> of {of} {words[side]} from {months}." + (f" {int(row[other])} {words[other]}." if row[other] else "")


def draw_answer(holdings, quarters, stocks, investors):
    """What they did in the newest quarter: a sentence about another stock each trading day, and the stocks that most of them bought and sold.

    A phone has room for the sentence alone, so that the investors come right below it, and a link to Where They Agree."""
    picked, quarter = smart.comparable(quarters), smart.common(quarters)
    together = smart.shared(holdings, picked)
    together = together[together.index.isin(stocks.index)]
    moved, _, day = since_report(quarter)
    story = smart.story_of_the_day(together, moved, home_stories.turn(day))
    sides = {side: smart.screen(together, side, MOST_SHARED).index.tolist() for side in ("bought", "sold")}
    if not story or not all(sides.values()):
        return
    first, side, about = story
    if first not in sides[side]:  # the stock of the day is in the table too
        sides[side] = [first, *sides[side][:MOST_SHARED - 1]]
    elif sides[side].index(first) == MOST_SHARED - 1:  # a phone leaves out the last one
        sides[side] = [first, *sides[side][:-1]]
    most = max(together.loc[sum(sides.values(), []), ["bought", "sold"]].max())
    lines = []
    for kind, tickers in sides.items():
        lines.append(f'<tr class="group"><th colspan="4" scope="colgroup">{"More Sold Than Bought" if kind == "sold" else "More Bought Than Sold"}</th></tr>')
        for at, ticker in enumerate(tickers):
            row = together.loc[ticker]
            lines.append(f'<tr{" class=fourth" if at > 2 else ""}><td>{_stock(ticker, stocks.at[ticker, "company"], known=stocks.index)}</td>{_bars(int(row["sold"]), int(row["bought"]), most)}<td class="since">{_moved_text(moved.get(ticker), 0)}</td></tr>')
    end, name, row = pd.Timestamp(quarter), _write(_short(first, stocks.at[first, "company"])), together.loc[first]
    months, since = f"{end - pd.offsets.MonthBegin(3):%B} to {end:%B %Y}", f"{end:%B} {end.day}"
    change = moved.get(first)
    after = f" Since {since}, its price is {'up' if change > 0 else 'down'} {abs(change):.0%}." if about != "price" and pd.notna(change) and round(abs(change), 2) else ""
    own = holdings[holdings["ticker"].eq(first) & holdings["kind"].eq(smart.STOCK) & holdings["investor"].isin(picked)]
    sizes = smart.amount(own).set_axis(own["investor"])
    sizes = sizes[sizes > 0].nlargest(6) if side == "bought" else -sizes[sizes < 0].nsmallest(6)
    who, sign = ("Buyers", "+") if side == "bought" else ("Sellers", "−")
    whole = f'<a class="ti-link" href="stock?stock={quote(first)}" target="_self">Open {name}\'s Page</a>'
    views = f"""<div class="ti-pills ti-views" role="group" aria-label="What to show"><button type="button" aria-pressed="true">All Stocks</button><button type="button" aria-pressed="false">Who {side.title()} {name}</button></div>
{_people(f"Largest {name} {who}", side.title(), [(key, f"{sign}{countries.money(size)}") for key, size in sizes.items()], investors, whole)}"""
    table = f"""<table class="ti-both"><thead><tr><th scope="col">Stock</th><th scope="col" class="sold">Sold</th><th scope="col" class="got">Bought</th><th scope="col" class="since"><span class=wide>Price </span>Since {_since_day(quarter, quarter).replace(" ", "&nbsp;")}</th></tr></thead><tbody>{"".join(lines)}</tbody></table>"""
    st.html(f"""<div class="ti-page ti-answer ti-lead"><div><h2>{_headline(name, side, about, row, change, since)}</h2>
<p class="said"><span class="wide">From {months}, {_did(row, side, len(picked))}.{after}</span><span class="ti-short">{_did_short(row, side, len(picked), months)}</span></p>
{views}<a class="ti-link ti-short" href="top-investors?{LIST}={TOGETHER}" target="_self" data-plain>See What Else They Bought and Sold ›</a>
<p class="ti-small">Another stock each trading day. {_counted(picked, quarters)} Reported to the SEC for {_day(quarter)}, next due by {_day(smart.due(end + pd.offsets.QuarterEnd(1), us_holidays.trades_on))}. Prices through {_day(day)}, with dividends.</p></div>
{table}</div>""")


def _kinds_of(key, item):
    """The names of the choices above the table that an investor belongs to."""
    return [*(["popular"] if key in investor_list.FAMOUS else []), "all", *(kind for kind, (_, starts) in KINDS.items() if item.style.startswith(starts))]


def _about_list(text):
    """One line above the list of investors. The tab above it is its title already."""
    st.html(f'<div class="block-head" id="everyone"><p class="block-note">{_write(text)}</p></div>')


def draw_faces(investors, stocks):
    """The best-known investors, and what the open one did with the largest stock. Each trading day another one is open, out of those with a photo and a large sale or purchase."""
    items, later = [], []
    for key in investor_list.FAMOUS:
        item = investors.get(key)
        found = story_view.stories(item.ciks[0], item.firm, lambda ticker, name: _short(ticker, stocks["company"].get(ticker, name)), most=1) if item else []
        for ticker, name, _, row, story in found:
            later.append(story["turns"] or story["kind"] not in ("sold", "bought") or key not in logos.credits())
            whole = f'<a class="ti-link" href="top-investors?{PARAM}={key}" target="_self" data-plain>All Stocks of {_write(item.firm)}</a>'
            items.append((f'<span data-face="{key}"></span>{_write(item.name)}', story_view.panel(story, story_view.facts([*([("Who Decides", _write(investor_list.NOW[key]), "")] if key in investor_list.NOW else []), *_story_facts(row, story, investor_past_view.load()[-1])]) + whole)))
    if len(items) > 2:
        plain = [i for i, one in enumerate(later) if not one] or [0]
        first = plain[home_stories.turn(data.load("prices").index[-1]) % len(plain)]
        story_view.draw([items.pop(first), *items], "Investor", note=STORY_NOTE)  # the open one stands first, so a phone shows it without a swipe


def _size_of_change(row):
    """What a purchase or sale was, in two or three words: new stake, 12% more, 10×+ more, sold all."""
    if row.sharesBefore == 0:
        return "new stake"
    if row.shares == 0:
        return "sold all"
    change = row.shares / row.sharesBefore - 1
    if change > smart.MOST_CHANGE:
        return "10×+ more"
    size = f"{abs(change):.0%}" if abs(change) >= 0.01 else "under 1%"
    return f"{size} {'more' if change > 0 else 'less'}"


def draw_everyone(investors, holdings, moves, quarters, last, stocks, firms):
    """The first thing on the page: the best-known investors with their faces, what they own most of, and the largest purchase and sale."""
    keys, newest = list(dict.fromkeys((*(key for key in investor_list.FAMOUS if key in investors), *investors))), smart.common(quarters)
    changed = moves[moves["quarter"].eq(moves["investor"].map(last["quarter"]))]
    changes = {key: _largest(part) for key, part in changed.assign(name=_company(changed, stocks)).groupby("investor")}
    held = holdings[holdings["kind"].eq(smart.STOCK) & (holdings["shares"] > 0)].sort_values("weight", ascending=False)
    held = dict(list(held.assign(name=_company(held, stocks)).groupby("investor").head(OWNED).groupby("investor")))
    moved, market, day = since_report(newest)
    since = smart.since(holdings, moved).where(last["quarter"].eq(newest))  # an older report has another start
    rows, since_day = [], _since_day(newest, newest)
    for key in keys:
        item, about, (bought, sold) = investors[key], last.loc[key], changes.get(key, (None, None))
        own = list(held[key].itertuples())
        old = f"{pd.Timestamp(about['quarter']):%b %Y}" if about["quarter"] != newest else ""
        small = f"in {old}" if old else f"{about['positions']:,} {'stock' if about['positions'] == 1 else 'stocks'}"
        after = f"<b>{_moved_text(since.get(key))}</b>" if pd.notna(since.get(key)) else f'<span class="ti-none">{f"Last Report in {old}" if old else "n/a"}</span>'
        line = f"<b class=ti-old>Last report: {old}</b>" if old else f"Largest: {_write(_short(own[0].ticker, own[0].name))}, {own[0].weight:.0%}"

        if key in investor_list.NOW:  # a phone has no room for the firm, but nobody should take these trades for the famous person's own
            line = f"{_write(investor_list.NOW[key])}<br>{line}"

        def trade(row, style, word):
            if not row:
                return f'<td class="{style} ti-none none">None</td>'
            size = f'<i class={"ti-up" if style == "got" else "ti-down"}>{"+" if style == "got" else "−"}{countries.money(row.amount)}</i><span class=wide>, {_size_of_change(row)}</span>'
            return f'<td class="move {style}{" none" if old else ""}" data-says="{word}">{_stock(row.ticker, row.name, size, stocks.index)}</td>'
        cells = [
            f"<td>{_investor(key, item, investor_list.NOW.get(key), line=line)}</td>",
            f'<td class="owns">{"".join(_stock(row.ticker, row.name, f"{row.weight:.0%}", stocks.index) for row in own)}</td>',
            trade(bought, "got", "Bought"), trade(sold, "gone", "Sold"),
            f'<td class="num"><b>{countries.money(about["value"])}</b><small>{small}</small></td>',
            f'<td class="num last" data-says="{"" if old else f"Their Stocks Since {since_day}"}">{after}</td>',
        ]
        rows.append(("".join(cells), _kinds_of(key, item), {"value": about["value"], "top": own[0].weight, "bought": bought.amount if bought else None, "sold": sold.amount if sold else None, "since": since.get(key)}))
    end = pd.Timestamp(newest)
    about = f"What they held on {_day(newest)}, and traded in the three months before. Next reports by {_since_day(str(smart.due(end + pd.offsets.QuarterEnd(1), us_holidays.trades_on).date()), "")}."
    with st.container(key="sm_everyone"):
        _about_list(about)
        draw_search(investor_list.FAMOUS[:8])
        months = _months(newest)
        draw_table("us", [("Investor", "", ""), ("Largest Holdings", "top", "", "Part of portfolio"), ("Largest Purchase", "bought", "", months), ("Largest Sale", "sold", "", months), ("Portfolio", "value", "num"), (f"Their Stocks Since {since_day.replace(" ", chr(160))}", "since", "num", f"S&P 500: {_plain(market)}")],
                   rows, {"popular": "Popular", "all": f"All {len(keys)}", **{kind: title for kind, (title, _) in KINDS.items()}},
                   legend=f"Largest trades, {months}")
        st.caption(f"Reported to the SEC up to 45 days after each quarter's end, so they may have traded since. Portfolio is the worth of the stocks in the report. Their Stocks Since {since_day} is how far the stocks in the report moved, with dividends, through {_day(day)}. It isn't the investor's own return. n/a: we lack some of the prices."
                   + (f" The search also finds {len(firms):,} other firms." if len(firms) else ""))
        draw_limits()


def draw_american(investors, colors):
    found = _reported(investors)
    if found is None:
        return
    if st.query_params.get(LIST) in OLD_LISTS:
        del st.query_params[LIST]
    investors, holdings, moves, quarters, last = found
    stocks, firms = data.scan_table(), load_firms()
    asked = _asked(investors, TABS["us"], firms.index)
    if FIRM in asked:
        return draw_firm(asked[FIRM], firms, colors)
    if FINISHED and FINISHED(asked, investors, holdings, quarters, last, stocks):
        return
    if PARAM in asked:
        return draw_investor(asked[PARAM], investors, holdings, moves, quarters, colors)
    which = asked.get(LIST, "")
    if which == TOGETHER:
        with blocks.block("intro"):
            draw_tabs(which)
            draw_copied(stocks)
        with blocks.block("agree"):
            members.part("list", "See All the Stocks They Agree On", "What most of them own, bought, sold, and where they bet the most.", lambda: draw_shared(holdings, quarters, stocks, investors), first=lambda: draw_shared(holdings, quarters, stocks, investors, some=True))
    elif which == OWNERS:
        with blocks.block("intro"):
            draw_tabs(which)
            drawn = draw_most_owned(holdings, moves, quarters, investors, stocks)
            members.part("list", "Look Up Any Stock", f"See which of the {len(investors)} investors own it, and who bought or sold.", lambda: draw_who_owns(holdings, quarters, investors, stocks), first=None if drawn else lambda: draw_who_owns(holdings, quarters, investors, stocks, some=True))
    else:
        with blocks.block("intro"):
            draw_tabs(which)
            st.html(f'<p class="ti-page said ti-for">See what {len(investors)} well-known investors bought and sold, and what came of it.</p>')
            draw_faces(investors, stocks)
        with blocks.block("list"):
            draw_everyone(investors, holdings, moves, quarters, last, stocks, firms)
        their_moves_view.draw(f"The {len(smart.comparable(quarters))} investors here who own up to {smart.PICKY} stocks each, and what they did with yours from {_months(smart.common(quarters))}.")
        with blocks.block("together"):
            draw_answer(holdings, quarters, stocks, investors)


# ---------------------------------------------------------------- India

INDIAN_CHANGES = (smart.NEW, smart.ADDED, smart.TRIMMED, OFF_LIST)
PARTIAL = ("India has no public list of everything an investor owns. These stakes come from dated news reports, so some are missing. "
           "Each row says how old it is and who reported it.")


def _when(day):
    """The months of the quarter a report is about, or its day if it isn't the end of a quarter."""
    return _months(day) if pd.Timestamp(day).is_quarter_end else _day(day, short=True)


def _indian_table(table, key, names=None):
    """Stakes as a clickable table. names adds who holds each."""
    shown = pd.DataFrame({
        "Ticker": table["ticker"].to_numpy(), "Company": table["company"].to_numpy(), "Owns": table["stake"].to_numpy(),
        "Worth Today": [countries.money(value, countries.INDIA, blank="") for value in table["value"]],
        "Last Change": table["action"].to_numpy(), "When": table["quarter"].map(_when).to_numpy(), "Reported By": table["source"].to_numpy(),
    })
    if names is not None:
        shown.insert(2, "Investor", names)
    stock_view.draw_clickable(shown, key, under=UNDER, row_height=36, height=_table_height(len(shown)), placeholder="", column_config={
        "Company": st.column_config.TextColumn(width=210), "Owns": st.column_config.NumberColumn(format="%.2f%%", help="Share of the company"),
        "Worth Today": st.column_config.TextColumn(help="The stake at today's market value, if they still hold it"), "When": st.column_config.TextColumn(help="The quarter or the day that the news report is about"),
        "Reported By": st.column_config.TextColumn(width=240)})


def draw_indian_investor(key, investors, table, colors):
    item, own = investors[key], table[table["investor"].eq(key)]
    held = own[~own["action"].isin(GONE)]
    sized = held[held["value"] > 0].sort_values("value", ascending=False)
    known, new = held["value"].sum(), held[held["action"].eq(smart.NEW)]
    with blocks.block("investor"):
        draw_head(item.name, f"{item.firm}. {item.style}.", key)
        _facts([
            ("Stakes in the News", f"{len(held)}", f"The newest is from {_day(own['quarter'].max(), short=True)}"),
            ("Worth Today", countries.money(known, countries.INDIA) if known else "n/a", f"The {len(sized)} whose size is known" if known else "No size was reported"),
            ("Largest Known Stake", _write(_short("", sized["company"].iloc[0])) if len(sized) else "n/a", f"{sized['stake'].iloc[0]:.1f}% of the company" if len(sized) else ""),
            ("New Stakes", f"{len(new)}", _write_list(new["company"]) if len(new) else "None in the reports we found"),
        ])
        st.caption(PARTIAL + logos.credit(key))
        if len(sized) >= FEW_ON_MAP:
            blocks.heading("largest", "Largest Known Stakes", "Only those whose size the news reported.")
            draw_map(sized.assign(name=sized["company"], weight=sized["value"] / known, change=float("nan")), data.scan_table(), "what the stake is worth today")
    with blocks.block("changes", "What They Own", "Press a stock to open its page. Rows without a ticker are small companies we don't cover."):
        members.part("holdings", f"See Every Stake of {item.name} We Know Of", "With its size, what changed, and which news report it comes from.", lambda: _indian_moves(own, investors, f"sm_own_{key}", names=False),
                     first=lambda: _indian_table(held.sort_values(["value", "stake"], ascending=False, na_position="last").head(TEASED), f"sm_some_{key}"))


def _write_list(names, most=2):
    """Two names, and how many more there are."""
    names = [_short("", name) for name in names]
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def _indian_moves(table, investors, key, names=True):
    """Stakes, with buttons for one kind of change."""
    counts = table["action"].value_counts()
    chosen = st.segmented_control("What They Did", ["All", *(name for name in INDIAN_CHANGES if name in counts)], default="All", required=True, key=f"{key}_what", label_visibility="collapsed",
                                  format_func=lambda name: name if name == "All" else f"{name} ({counts[name]})")
    found = table[~table["action"].isin(GONE)] if chosen == "All" else table[table["action"].eq(chosen)]
    found = found.sort_values(["value", "stake"] if not names else ["quarter", "value"], ascending=False, na_position="last")
    _indian_table(found, f"{key}_{chosen}", [investors[key].name for key in found["investor"]] if names else None)
    if chosen == OFF_LIST:
        st.caption("The stake was sold, or fell below 1%, where companies stop naming the owner.")


def draw_indian_answer(investors, table):
    """The newest stakes that the news reported, and who took the most of them."""
    newest = table["quarter"].max()
    new = table[table["action"].eq(smart.NEW) & table["quarter"].eq(newest)]
    if new.empty:
        return
    count = new["investor"].value_counts()
    stocks = data.scan_table()
    shown = new[new["ticker"].isin(stocks.index)].sort_values("value", ascending=False).head(2 * MOST_SHARED)
    known = shown[(shown["value"] > 0) & (shown["stake"] > 0)]
    title, said = f"{len(new)} new stakes by {len(count)} of India's top investors.", f"That is what the news reported from {_when(newest)}."
    short = said
    if len(known):  # the stake of the day
        row = known.iloc[home_stories.turn(data.load("prices").index[-1]) % len(known)]
        title = f"{_write(investors[row.investor].name)} bought {row.stake:.1f}% of {_write(_short(row.ticker, row.company))}."
        said = f"The news reported this new stake from {_when(newest)}. It is worth {countries.money(row.value, countries.INDIA)} today. In all, it reported {len(new)} new stakes by {len(count)} of India's top investors."
        short = f"The news reported it from {_when(newest)}. It is worth {countries.money(row.value, countries.INDIA)} today."
    lines = "".join(f'<tr><td>{_stock(row.ticker, row.company, _write(investors[row.investor].name), stocks.index)}</td><td><a href="top-investors?{PARAM}={row.investor}" target="_self" data-plain>{_write(investors[row.investor].name)}</a></td>'
                    f'<td class="num"><b>{f"{row.stake:.1f}%" if pd.notna(row.stake) else ""}</b></td><td class="num">{countries.money(row.value, countries.INDIA, blank="")}</td></tr>' for row in shown.itertuples())
    st.html(f"""<div class="ti-page ti-answer ti-lead"><div><h2>{title}</h2>
<p class="said"><span class="wide">{said}</span><span class="ti-short">{short}</span></p><a class="ti-link ti-short" href="top-investors?{LIST}={EVERYONE}" target="_self" data-plain>See Every Reported Stake ›</a>{_people("Bought By", "New Stakes", count.head(MOST_SHARED).items(), investors)}<p class="ti-small">{PARTIAL.split(". ")[0]}. These come from dated news reports, so some are missing.{" Another stake each trading day." if len(known) else ""}</p></div>
<table class="ti-both ti-new"><thead><tr><th scope="col">New Stake In</th><th scope="col">Bought By</th><th scope="col">Of the Company</th><th scope="col">Worth Today</th></tr></thead><tbody>{lines}</tbody></table></div>""")


def draw_indian_everyone(investors, table):
    held, stocks, rows, newest = table[~table["action"].isin(GONE)], data.scan_table(), [], table["quarter"].max()
    for key, item in investors.items():
        own = held[held["investor"].eq(key)]
        sized, new = own[own["value"] > 0].sort_values("value", ascending=False), own[own["action"].eq(smart.NEW) & own["quarter"].eq(newest)]  # the same ones as above the table
        top = sized.iloc[0] if len(sized) else None
        line = "No size reported" if top is None else f"{'New' if top['action'] == smart.NEW and top['quarter'] == newest else 'Largest'}: {f"{top['stake']:.1f}% of " if pd.notna(top['stake']) else ""}{_write(_short(top['ticker'], top['company']))}"
        cells = [
            f"<td>{_investor(key, item, line=line)}</td>", f'<td class="num"><b>{len(own)}</b><small class="said-so">&nbsp;{"stake" if len(own) == 1 else "stakes"}</small></td>',
            f'<td class="num"><b>{countries.money(sized["value"].sum(), countries.INDIA)}</b><small>{len(sized)} of {len(own)} known</small></td>' if top is not None else '<td class="num ti-none none">Not reported</td>',
            f'<td class="move">{_stock(top["ticker"], top["company"], f"{countries.money(top.value, countries.INDIA)}<span class=wide>, {top.stake:.1f}%</span>{", new" if top["action"] == smart.NEW and top["quarter"] == newest else ""}", stocks.index)}</td>' if top is not None else '<td class="ti-none none">Not reported</td>',
            f'<td class="move got{" none" if len(new) == 1 and top is not None and new.iloc[0]["ticker"] == top["ticker"] else ""}">{_stock(new.iloc[0]["ticker"], new.iloc[0]["company"], f"and {len(new) - 1} more" if len(new) > 1 else "" if new["value"].iloc[0] > 0 else "size not reported", stocks.index)}</td>' if len(new) else '<td class="ti-none none">None</td>',
        ]
        rows.append(("".join(cells), ["all"], {"count": len(own), "worth": sized["value"].sum() if len(sized) else None, "stake": top["stake"] if top is not None else None, "new": len(new) or None}))
    with st.container(key="sm_everyone"):
        _about_list(f"What they own, from dated news reports, the newest for {_day(newest)}. Some stakes are missing.")
        draw_search(list(investors)[:8])
        draw_table("in", [("Investor", "", ""), ("Stakes Found", "count", "num"), ("Worth Today", "worth", "num"), ("Largest Known Stake", "stake", ""), ("New Stakes", "new", "", _when(newest))], rows, {"all": "All"},
                   legend="From dated news reports")
        blocks.words([
            ("Where This Comes From", "News reports with a date, copied by hand. Companies in India name everyone who holds 1% or more of them"),
            ("It Is Not Everything", "Smaller stakes and those that no report named are missing"),
            ("It Is Late", "A stake may have been sold since the report. Worth Today uses today's price for the reported size"),
            ("It Is Not Advice", "They can be wrong, and they won't tell you when they sell"),
        ], "What This Can't Tell You")


def draw_indian(investors, colors):
    table = load_indian()
    asked = _asked(investors, TABS["in"])
    if PARAM in asked:
        return draw_indian_investor(asked[PARAM], investors, table, colors)
    which = asked.get(LIST, "")

    def everything(some=False):
        blocks.heading("stakes", "Every Reported Stake", html.escape(PARTIAL))
        if some:
            found = table[~table["action"].isin(GONE)].sort_values(["quarter", "value"], ascending=False, na_position="last").head(TEASED)
            _indian_table(found, "sm_some_stakes", [investors[key].name for key in found["investor"]])
        else:
            _indian_moves(table, investors, "sm_stakes")

    with blocks.block("intro"):
        draw_tabs(which)
        if which:
            members.part("list", "See Every Reported Stake", f"All {len(table)} in one table, with what changed and who reported it.", everything, first=lambda: everything(some=True))
        else:
            draw_indian_everyone(investors, table)
    if not which:
        their_moves_view.draw("Who of them owns your stocks, as far as the news reported it.")
        with blocks.block("together"):
            draw_indian_answer(investors, table)


# ---------------------------------------------------------------- both


def _asked(investors, lists, firms=()):
    """The investor, the firm or the tab in the address, as {name: value}. Empty if there is none."""
    if (firm := st.query_params.get(FIRM)) in firms:
        return {FIRM: firm}
    key, which = st.query_params.get(PARAM), st.query_params.get(LIST)
    return {PARAM: key} if key in investors else {LIST: which} if which and which in lists else {}


def draw_smart_investors(colors):
    draw_style(colors)
    their_moves_view.draw_style(colors)
    story_view.draw_style(colors, _down(colors))
    country = country_choice.current()
    (draw_american if country is countries.US else draw_indian)(investor_list.of_country(country.code), colors)
