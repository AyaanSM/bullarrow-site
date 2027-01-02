"""The Screener page: every ready-made screen in one list, with the stocks of the picked one, and a builder for your own.

On a computer the stocks stand beside the list, and on a phone they take the page, with a way back to the list. Only drawing happens
here. The screens are in scan_library.py, their language is in scan_engine.py, and the comparison with
SPY is in relative_returns.py. The address holds what is open, so every view can be shared:
    ?scan=KEY  one screen     ?beat=1y  stocks ahead of SPY over a period
    ?kind=technical  the first screen of a kind, for links from before December 27, 2026
    ?q=RULES   own rules      ?view=match  stocks found by the most screens, and &as=grid for one row with a column for each list
    ?view=pro  Professional, with &scan=KEY or &q=RULES for what it starts from. screener_pro.py draws it
"""

import html
import re
from typing import NamedTuple
from urllib.parse import quote

import pandas as pd
import streamlit as st

import basket_view
import blocks
import browser_store
import chart_tool
import countries
import country_choice
import list_board
import list_picture
import look
import members
import most_lists
import plain_words
import portfolio_health
import relative_returns as relative
import scan_engine as scans
import scan_library as library
import site_chart
import small_candles
import tables
import tool_data as data
import why_not_view
from forensic_view import flag_labels, load_flags
from screener_engine import in_core

STARTER = "Revenue Growth > 10 AND Return on Equity > 15 AND Forward P/E > 0 AND Forward P/E < 20"
MOST_COLUMNS = 8
ABOUT_LIST = 2  # columns of what a list is about, in its overview. The tabs have the rest
FIRST_PERIOD = "1y"
HUGE = 500  # percent of growth
HUGE_GROWTH = f"Growth of {HUGE}% or more usually means that the year before was very small, so it says little about the years ahead."
LARGE = {"us": (10, "$10 billion"), "in": (50_000, "₹50,000 crore")}  # billions of dollars, or crores of rupees
SIZES = {
    "us": {"Over $100 Billion": (100, None), "$10 to $100 billion": (10, 100), "$2 to $10 billion": (2, 10),
           "$300 million to $2 billion": (0.3, 2), "Under $300 Million": (0, 0.3)},
    "in": {"Over ₹1 Lakh Crore": (100_000, None), "₹25,000 crore to ₹1 lakh crore": (25_000, 100_000), "Under ₹25,000 Crore": (0, 25_000)},
}
INDEXES = {"us": ["S&P 500", "Nasdaq-100", "Dow 30", "S&P MidCap 400"], "in": ["Nifty 500"]}
REPORTS = {  # metric, and the most days it may be
    "Reports Within a Week": ("Days to Results", 7), "Reports Within a Month": ("Days to Results", 31),
    "Reported in the Past Week": ("Days Since Results", 7), "Reported in the Past Month": ("Days Since Results", 31),
}
ROWS = 10  # of a list at first, so that the chart below it is close
OWN_ROWS = 30  # of a visitor's own list
FIRST_COLUMNS = ["Price", "1-Day Return", "Market Cap"]  # every result starts with these, and then what the screen is about
MOST_RANKED = 30  # stocks on On the Most Lists
OPEN_ROWS = 5  # of a list, for visitors without an account
QUOTED = 60  # stocks whose price the chart's list shows from the start. Those further down get theirs once they are seen
MOST_IN_CHART = 1200  # stocks to pick from. Every stock of the market would be a long list to send
ALWAYS = (library.OVERVIEW, library.KEY_NUMBERS)  # the two that a phone has room for. The menu More has all others
LONG = 8  # stocks from which the Watchlist offers its filters
IN_VIEW = (library.OVERVIEW, library.KEY_NUMBERS, "Returns", "Valuation", "Growth", "Profit")  # sets of columns that come first among the tabs. With little room the others stand in the menu More
CORE, EVERYTHING = "Most Traded", "All"
FACES_FROM = 5  # and out of how many of the largest they are picked, so that the same few don't stand everywhere
FACES = 2  # of the largest companies on a list, whose logos stand in front of its name
LIKE = ("Revenue Growth", "Net Margin", "Forward P/E", "1-Year Return", "Volatility", "Debt to Equity")  # what the middle stock of a list is compared by
IN_WORDS = {
    "Revenue Growth": "Sales against a year ago", "Net Margin": "Share of sales left as profit", "Forward P/E": "Price against next year's profit",
    "1-Year Return": "Price and dividends", "Volatility": "How much the price swings", "Debt to Equity": "Debt against the owners' money",
}
FEWEST, MOST_SECTORS = 5, 7  # stocks for such a comparison, and sectors shown by name
CHART_WEEKS, CHART_STEP = 26, 6  # of the small chart beside each stock, and the pixels of a week in it
SAID = {">": "over", "<": "under", ">=": "at least", "<=": "at most", "=": "exactly"}
# What can be set with one choice on Create Your Own: a metric, how the page calls it, and the rules to choose from. An amount follows from
# its rule, see _amount, unless it has words of its own. {large} and the others are sizes in the country's own unit
EARNS = "Earns on Owners' Money"
TOPICS = {
    "Revenue Growth": ("Sales Growth", {f"Revenue Growth > {least}": None for least in (5, 10, 20, 30)}),
    "Return on Equity": (EARNS, {f"Return on Equity > {least}": None for least in (10, 15, 25)}),
    "Forward P/E": ("Price for {money}1 of Profit", {f"Forward P/E > 0 AND Forward P/E < {most}": f"Under {{money}}{most}" for most in (15, 20, 30)}),
    "Market Cap": ("Company Size", {"Market Cap > {giant}": None, "Market Cap > {large}": None, "Market Cap < {small}": None}),
    "Dividend Yield": ("Dividend", {"Dividend Yield > 0": "Pays One", "Dividend Yield > 2": None, "Dividend Yield > 4": None}),
    "Red Flags": ("Red Flags", {"Red Flags = 0": "None", "Red Flags <= 1": "At Most 1"}),
    "Debt to Equity": ("Debt", {"Debt to Equity < 0.5": "Low, under 0.5x", "Debt to Equity < 1": "Fair, under 1x"}),
    "6-Month Return": ("Past 6 Months", {"6-Month Return > 0": "Rising", "6-Month Return > 10": "Up over 10%", "6-Month Return > 25": "Up over 25%", "6-Month Return < 0": "Falling"}),
    "Profit Growth": ("Profit Growth", {"Profit Growth > 0": "Growing", "Profit Growth > 10": None, "Profit Growth > 25": None}),
    "Free Cash Flow": ("Free Cash Flow", {"Free Cash Flow > 0": "Positive"}),
    "Below 52-Week High": ("Below Its Year's High", {"Below 52-Week High < 5": None, "Below 52-Week High < 15": None, "Below 52-Week High > 30": None}),
    "Volatility": ("Price Swings a Year", {"Volatility < 25": None, "Volatility < 40": None}),
}
STARTS = {  # ideas to begin with on Create Your Own, each a few of the choices above
    "Cheap with a Dividend": "Forward P/E > 0 AND Forward P/E < 15 AND Dividend Yield > 2",
    "Growing with Little Debt": "Revenue Growth > 20 AND Debt to Equity < 0.5",
    "Falling but Profitable": "Return on Equity > 15 AND 6-Month Return < 0",
    "Large and Calm": "Market Cap > {giant} AND Volatility < 25",
}
FIRST_TOPICS = 6  # always in view. The others stand under More Rules
TOPIC_SIZES = {"us": {"giant": 100, "large": 10, "small": 2}, "in": {"giant": 100_000, "large": 50_000, "small": 25_000}}
ANY = "Any"
# What the ready-made lists look for, in the order of the columns on On the Most Lists
SIGNS = {
    "Growing": ("Growth and Results",), "Strong Business": ("Strong Businesses",), "Good Price": ("Bargains",),
    "Rising Price": ("Trends and Breakouts", "Trading Volume", "Pullbacks and Turns"), "Other Signs": None,  # every group that isn't named here
    "Warnings": ("Warnings",),
}
LOOKS_FOR = {
    "Growing": "Sales, profit or forecasts go up.", "Strong Business": "Earns a lot, year after year.", "Good Price": "Costs little for what it earns.",
    "Rising Price": "The share price goes up.", "Other Signs": "Dividends, insiders and calm prices.", "Warnings": "Look closer at these.",
}
WARNING = "Warning Signs"
SAID_SHORT = {"Strong Business": "Strong", "Rising Price": "Rising", }  # in a row of On the Most Lists
OTHERS_SAID = {library.INCOME: "Dividend", library.INSIDERS: "Insiders", library.STEADY: "Calm"}  # the same for lists of Other Signs. One without an entry says its own name
MOST_SAVED = 50
NEWEST = 3  # lists with the most new stocks, on top of all
NAMED = 6  # companies that joined or left a list, before the rest is opened
LONGEST_NAME = 60
LISTS, OWN, MOST, PRO = "Ready-\u2060Made Lists", "Create Your Own", "On the Most Lists", "Professional"
# The first has a sign that keeps a line from ending after the hyphen
TABS = {LISTS: ("Screener", {}), OWN: ("Screener", {"view": "build"}), MOST: ("Screener", {"view": "match"}), PRO: ("Screener", {"view": "pro"})}
START = "Start Here"
FIRST_LIST = "reasonable-growth"  # stands on top for whoever is new here, since it looks at growth, profit and price at once


# ---------------------------------------------------------------- moving between views


def _go(**address):
    st.query_params.from_dict(address)


def _remember_scope():
    st.session_state["sc_kept_scope"] = st.session_state["sc_scope"]


def _scope():
    # Kept apart from the control, which Streamlit forgets while another page is open
    return st.session_state.get("sc_kept_scope", CORE)


def in_scope(table, wide=False):
    """The rows of a table by ticker that the Screener looks through now, so that counts elsewhere match what it opens. Only Professional, which is wide, can look through all."""
    if wide and _scope() != CORE:
        return table
    whole = data.scan_table()
    return table.loc[whole.index[in_core(whole)]]


def _draw_head(current):
    """The page's name and its four tabs, the same above each tab. Professional also has which stocks to look through."""
    with blocks.block("intro"):
        with st.container(key="sc_head", horizontal=True, vertical_alignment="center"):
            st.html('<h1 class="page-title">Screener</h1>', width="content")
            with st.container(key="sc_tabs", width="content"):
                data.page_tabs(current, TABS)
            if current == PRO:
                with st.container(key="sc_choices", width="content"):
                    _choose_scope()


def _choose_scope(place=st):
    """Which stocks every screen looks through. Draws nothing for a list without smaller companies, such as India's."""
    whole = data.scan_table()
    core = int(in_core(whole).sum())
    if core == len(whole):
        return
    st.session_state["sc_scope"] = _scope()
    place.container(key="sc_scopes").segmented_control(
        "Stocks to Look Through", [CORE, EVERYTHING], key="sc_scope", required=True, on_change=_remember_scope, label_visibility="collapsed",
        format_func=lambda name: f"{name} ({core if name == CORE else len(whole):,})",
        help="The most-traded stocks include every member of the S&P 500, S&P MidCap 400, Nasdaq-100 and Dow 30. The rest are "
             "smaller companies, which trade less and have more gaps in their figures, and foreign ones such as Toyota and Shell.",
    )


# ---------------------------------------------------------------- saved screens


def _saved():
    """The visitor's saved screens, from their own browser: {"scan": key} or {"name": text, "q": rules}."""
    items = browser_store.read(country_choice.stored("screens"), [])
    good = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not all(isinstance(value, str) for value in item.values()):
            continue
        if item.get("scan") in data.every_screen():
            good.append({"scan": item["scan"]})
        elif item.get("q") and item.get("name"):
            good.append({"name": item["name"][:LONGEST_NAME], "q": scans.with_names(item["q"][:scans.MAX_LENGTH])})
    return good[:MOST_SAVED]


def _save(saved, item):
    browser_store.write(country_choice.stored("screens"), [item, *saved][:MOST_SAVED])


def _forget(saved, item):
    browser_store.write(country_choice.stored("screens"), [other for other in saved if other != item])


def _save_named(saved, query):
    name = st.session_state.get("sc_save_name", "").strip() or "My List"
    _save(saved, {"name": name[:LONGEST_NAME], "q": query})


def _draw_save(place, saved, item, key):
    if item in saved:
        place.button("Saved", icon=":material/bookmark_added:", type="tertiary", on_click=_forget, args=(saved, item), key=key,
                     help="Click to remove it from your saved lists")
    else:
        place.button("Save", icon=":material/bookmark:", type="tertiary", on_click=_save, args=(saved, item), key=key,
                     help="Kept in this browser only")


def _back():
    """Leads to the list, with the screen open that the visitor last picked."""
    st.button("All Lists", icon=":material/arrow_back:", type="tertiary", on_click=_go,
              kwargs=st.session_state.get("sc_picked", {}), key="sc_back")


STOCKS = ':is([class*="st-key-scan_table_"], [class*="st-key-scan_first_"]) .stDataFrame'  # not a visitor's own list, which has a layout of its own
PILLS = ":is(.st-key-sc_scopes, .st-key-sc_periods)"


def draw_style(colors):
    accent, muted, line, ink, edge, surface, tint = (colors[name] for name in ("accent", "muted", "line", "ink", "edge", "surface", "tint"))
    st.html(f"""
<style>
.sc-text {{line-height: 1.55; margin: 0; max-width: 46em;}}
.sc-note {{color: {muted}; font-size: var(--text); line-height: 1.5; margin: 0; max-width: 52em;}}
.sc-bar {{display: flex; height: 12px; gap: 3px; margin: .2rem 0 .45rem;}}
.sc-bar i {{display: block; border-radius: 6px; background: {line}; min-width: 4px;}}
.sc-bar i:first-child {{background: {colors["mark"]};}}
.sc-ends {{display: flex; justify-content: space-between; gap: 1rem; font-size: var(--text); color: {muted};}}
.sc-ends b {{color: {ink}; font-weight: 500;}}

/* Small choices are pills in one row, as on Markets */
{PILLS} [role="radiogroup"] {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: .4rem;}}
{PILLS} [role="radiogroup"] button {{flex: none; border: 1px solid {edge} !important; border-radius: 99px !important; margin: 0 !important; min-height: 2.2rem; padding: .3rem .85rem; background: {surface};}}
{PILLS} [role="radiogroup"] button p {{font-size: var(--text); font-weight: 500; white-space: nowrap;}}
{PILLS} [role="radiogroup"] button[aria-checked="true"] {{background: {tint} !important; border-color: {accent} !important; color: {accent};}}

/* Filters stay in one line that wraps, and column sets look like tabs, all in view on a computer and in one row that slides on a phone */
[class*="st-key-sc_columns"], [class*="st-key-sc_columns"] > div {{width: 100% !important;}}
[class*="st-key-sc_columns"] [role="radiogroup"] {{flex-wrap: wrap; width: 100%; gap: 0 1rem;
  border-bottom: 1px solid {line};}}
[class*="st-key-sc_columns"] [role="radiogroup"] button {{flex: none; background: none; border: 0; border-bottom: 2px solid transparent;
  border-radius: 0; margin: 0; padding: .5rem 0 .6rem; color: {muted};}}
[class*="st-key-sc_columns"] [role="radiogroup"] button p {{font-size: var(--text); font-weight: 500;}}
[class*="st-key-sc_columns"] [role="radiogroup"] button:hover {{color: {ink};}}
[class*="st-key-sc_columns"] [role="radiogroup"] button[aria-checked="true"] {{background: none !important; color: {ink}; border-bottom-color: {accent};}}

/* These pages are about their tables, which use the room that a wide window has beside the other pages */
.block-container:has(:is(.st-key-sc_picks, .st-key-block_list, .st-key-sc_tabs)) {{max-width: 1480px;}}

/* The page's name, its tabs and which stocks, in one row where it fits */
.st-key-sc_head {{gap: 0 2.2rem; align-items: flex-end;}} .st-key-sc_head .page-title {{margin: 0; padding: .3rem 0 .5rem;}}
.st-key-sc_head > :has(.st-key-sc_choices), .st-key-sc_head > .st-key-sc_choices {{margin-left: auto;}} .st-key-sc_choices {{padding-bottom: .45rem;}}
.st-key-block_intro:has(.st-key-sc_head) {{padding-top: .5rem; padding-bottom: 0;}}
.st-key-sc_tabs .st-key-page_tabs {{gap: 0 1.7rem; padding-bottom: 3px;}} .st-key-sc_tabs .st-key-page_tabs a, .st-key-sc_tabs .st-key-page_tabs a:hover {{padding: .95rem 0 .7rem; border: 0; border-bottom: 3px solid transparent; border-radius: 0; background: none !important;}}
.st-key-sc_tabs a p {{color: {muted} !important; font-size: var(--text); font-weight: 500;}} .st-key-sc_tabs a:hover p {{color: {ink} !important;}}
.st-key-sc_tabs .st-key-page_tab_open a {{border-bottom-color: {accent} !important;}} .st-key-sc_tabs .st-key-page_tab_open a p {{color: {ink} !important; font-weight: 600;}}

/* Who joined and left a list */
.sc-new h3 {{font-size: var(--text); font-weight: 600; margin: .3rem 0 .4rem; padding: 0;}}
.sc-new p {{color: {muted}; margin: 0;}}
.sc-new dl {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .2rem 1rem; margin: 0; padding: 0;}}
.sc-new dt {{color: {muted}; font-weight: 400; padding: .2rem 0; white-space: nowrap;}} .sc-new dt b {{color: {ink}; font-weight: 600;}} .sc-new dt:first-child b {{color: {accent};}}
.sc-new dd {{margin: 0; padding: .2rem 0; line-height: 1.55;}}
.sc-new a {{color: {ink}; text-decoration: none;}} .sc-new a:hover {{text-decoration: underline;}} .sc-new a:not(:last-child)::after {{content: ", ";}}
.sc-new summary {{cursor: pointer; width: fit-content; color: {muted}; font-weight: 500; font-size: var(--table); padding: .35rem 0;}}
{list_picture.styles(colors)}
{most_lists.styles(colors)}
{list_board.styles(colors)}
.st-key-sc_duo {{display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 1.2rem 2.2rem; align-items: start; padding: .3rem 0;}} .st-key-sc_duo > * {{width: auto !important; min-width: 0;}} .st-key-sc_duo > :only-child {{grid-column: 1 / -1;}} .st-key-sc_duo .lp-sieve ol {{max-height: none;}} .st-key-sc_duo .lp li i {{height: 10px;}}
.st-key-sc_board_foot {{justify-content: space-between; gap: .8rem 1.5rem;}} .st-key-sc_board_foot > :first-child {{flex: 1 1 14rem; width: auto !important;}} .st-key-sc_board_foot .stPageLink a, .st-key-sc_board_foot [data-testid="stPageLink"] a {{background: {surface}; border: 1px solid {edge}; border-radius: 10px; padding: .55rem 1.1rem;}} .st-key-sc_board_foot a, [class*="st-key-sc_as_"] a, .st-key-sc_board_foot a p, [class*="st-key-sc_as_"] a p {{text-decoration: none !important; border-bottom-width: 0;}} [class*="st-key-sc_as_"] a {{border-bottom-width: 1px;}} .st-key-sc_board_foot a p {{color: {ink} !important; font-weight: 600;}}
.st-key-sc_as {{gap: .4rem; flex-wrap: nowrap;}} [class*="st-key-sc_as_"] a {{border: 1px solid {edge}; border-radius: 99px; padding: .35rem 1rem; background: {surface};}} .st-key-sc_as_on a {{background: {tint}; border-color: {accent};}} [class*="st-key-sc_as_"] a p {{font-size: var(--text); font-weight: 500;}}
.sc-beside {{margin: 0; color: {muted}; font-size: var(--small);}}
.sc-lead i, .sc-rest, .sc-now {{display: none;}} .sc-news {{padding: 0 .5rem;}} .sc-newest-title {{display: block; margin: 1rem 0 .45rem; font-weight: 600;}} .sc-newest {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .5rem;}} .sc-newest a {{display: block; border: 1px solid {line}; border-radius: 12px; padding: .55rem .6rem .6rem; color: {ink}; text-decoration: none; font-size: var(--small); font-weight: 500; line-height: 1.3;}} .sc-newest b {{display: block; color: {colors["up"]}; font-size: var(--story); font-weight: 700; line-height: 1.25;}} 
{STOCKS} td[style*="font-weight: 600"] {{background: #fbeaea;}} /* a serious red flag */

.bordered:has([class*="st-key-sc_open_"]), [data-testid="stVerticalBlock"]:has(> * > [class*="st-key-sc_open_"]) {{position: relative;}}
:is(div, [data-testid="stLayoutWrapper"]):has(> [class*="st-key-sc_open_"]) {{position: absolute; z-index: 1; top: 1rem; right: 1.5rem; width: auto !important;}}
@media (max-width: 640px) {{:is(div, [data-testid="stLayoutWrapper"]):has(> [class*="st-key-sc_open_"]) {{top: .6rem; right: 1.1rem;}}}}

/* The list of lists: rows parted by a line, without a box each */
.st-key-sc_picks {{gap: 0 !important;}}
.st-key-sc_picks [class*="st-key-pickline_"] {{border: 0; border-radius: 0; border-top: 1px solid {line} !important; background: none; box-shadow: none; padding: .45rem .5rem;}}
@media (hover: hover) {{.st-key-sc_picks [class*="st-key-pickline_"]:hover {{background: {tint};}}}}
.st-key-sc_picks .list-title {{display: grid; grid-template-columns: 1fr auto; align-items: baseline; margin: 1.1rem 0 .35rem; padding: 0 .5rem;}}
.st-key-sc_picks .list-title::after {{content: "Stocks"; grid-area: 1 / 2; color: {muted}; font-size: var(--small); font-weight: 400;}}
.st-key-sc_picks .list-title span {{grid-column: 1 / -1;}}
.st-key-sc_picks .pick.with-picture {{gap: 0 .7rem;}}
.st-key-sc_picks .pick .result {{text-align: right; line-height: 1.3;}}
.sc-logos {{display: flex; gap: 4px; width: 60px;}} .sc-logos:not(:has(img)) {{width: 0; margin-right: -.7rem;}}
.sc-logos span {{display: block;}} .sc-logos .logo {{display: block; width: 28px; height: 28px; margin: 0; border-radius: 7px; object-fit: contain;}}
.st-key-sc_title {{display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: start;}} .st-key-sc_title > * {{width: auto !important;}}
.sc-alike {{display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem 2.5rem; border-top: 1px solid {line}; padding-top: 1.1rem;}}
.sc-alike h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .5rem; padding: 0;}} .sc-alike p {{color: {muted}; font-size: var(--small); margin: .5rem 0 0;}}
.sc-alike table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}}
.sc-alike :is(th, td) {{text-align: right; font-weight: 400; padding: .32rem .6rem; border: 0 solid {line}; border-width: 1px 0 0 1px;}} .sc-alike td b {{font-weight: 600;}}
.sc-alike :is(th, td):first-child {{text-align: left; border-left: 0; padding-left: 0;}} .sc-alike thead th {{border-top: 0; color: {muted}; font-size: var(--small);}}
.sc-sectors div {{display: grid; grid-template-columns: minmax(0, 11.5rem) 1fr 2.6rem; align-items: center; gap: .7rem; padding: .32rem 0; font-size: var(--table); line-height: 1.35;}}
.sc-sectors i {{height: 10px; border-radius: 3px; background: {colors["mark"]}; min-width: 3px;}} .sc-sectors b {{font-weight: 600; text-align: right; font-variant-numeric: tabular-nums;}}
.sc-lead {{margin: 0 0 .7rem; padding: 0 .5rem; line-height: 1.45;}} .sc-jump {{display: flex; justify-content: space-between; padding: 0 .5rem;}} .sc-jump a {{color: {ink}; font-size: var(--small); font-weight: 500; text-underline-offset: 4px; text-decoration-color: {edge};}} .st-key-sc_picks .pick .short {{text-wrap: pretty;}} .sc-sorted b {{color: {ink}; font-weight: 500;}}
.members span .join {{display: block; text-align: center;}}
.st-key-sc_sets {{flex-wrap: nowrap; gap: 1rem; border-bottom: 1px solid {line};}} .st-key-sc_sets [class*="st-key-sc_columns"] [role="radiogroup"] {{border-bottom: 0;}}
.st-key-sc_sets > :first-child {{flex: 0 1 auto; min-width: 0; width: auto !important;}} .st-key-sc_sets > :last-child {{flex: none; width: 3.7rem !important;}}
.st-key-sc_sets {{container-type: inline-size;}}
@container (max-width: 325px) {{.stVerticalBlock:not(.st-key-block_list) > * > .st-key-sc_sets [role="radiogroup"] button:nth-of-type(n+3):not([aria-checked="true"]) {{display: none;}}}}
@container (min-width: 0) {{.st-key-sc_sets [role="radiogroup"] button:nth-of-type(n+7):not([aria-checked="true"]) {{display: none;}}}}
.st-key-sc_sets .stSelectbox select {{border: 0; background: none; color: {muted}; font-weight: 500; padding: 0 1.4rem .22rem 0;}} .st-key-sc_sets .stSelectbox::after {{color: {muted}; right: 0; font-size: var(--block-title); bottom: .82rem;}}
.st-key-sc_picks [data-testid="stExpander"] > details {{border: 0;}} .st-key-sc_picks [data-testid="stExpander"] > details > summary {{padding: 0; color: {muted};}}
[class*="st-key-scan_table_"] img[src^="data:"], [class*="st-key-scan_first_"] img[src^="data:"] {{display: block; height: 34px; width: auto; max-width: none; max-height: none;}}
/* A number that is cut off at the edge fades, so that nobody reads half of it. At the end of the table, or where all of it fits, nothing does */
/* Streamlit drops a whole style with an opening bracket before a letter in it, so that one is written as a code */
@property --cut {{syntax: "\\3c length>"; inherits: false; initial-value: 0px;}}
@keyframes sc-cut {{0%, 85% {{--cut: .7rem;}} 100% {{--cut: 0px;}}}}
:is([class*="st-key-scan_table_"], [class*="st-key-scan_first_"], .st-key-block_list) .stDataFrame {{-webkit-mask-image: linear-gradient(to right, #000 calc(100% - var(--cut)), transparent); mask-image: linear-gradient(to right, #000 calc(100% - var(--cut)), transparent);
  animation: sc-cut linear both; animation-timeline: scroll(self inline);}}
.stPopover:has(.choices input:checked, [data-variant][aria-checked="true"]) > div > [data-testid="stPopoverButton"], .stPopover:has(.choices input:checked, [data-variant][aria-checked="true"]) > [data-testid="stPopoverButton"] {{background: {tint}; border-color: {accent}; color: {accent};}}
.st-key-sc_filter_on [data-testid="stPopoverButton"] {{background: {tint}; border-color: {accent}; color: {accent};}}
.st-key-sc_filter_parts {{width: 30rem; max-width: 100%; gap: 1.1rem;}} .st-key-sc_filter_parts > :has(.choices, .finder, .stMultiSelect) {{order: 2;}} .st-key-sc_filter_parts .choices {{max-height: 15rem; overflow: auto; border: 1px solid {line}; border-radius: 10px; padding: .4rem .6rem;}}
[class*="st-key-sc_count_"] > :first-child {{flex: 1 1 0; min-width: 0;}} [class*="st-key-sc_count_"] > :last-child {{flex: none; width: auto !important;}}
[class*="st-key-list_chart_"][class*="st-key-list_chart_"] {{padding: 0 !important; overflow: hidden;}}
.st-key-sc_tools {{gap: 0 !important;}} .st-key-sc_tools [class*="st-key-export_"] {{margin-left: .6rem;}}
.block-container:has(:is(.st-key-sc_picks, .st-key-sc_topics)) .stDataFrame table.two td:nth-last-child(2) {{white-space: nowrap;}}
.block-container:has(:is(.st-key-sc_picks, .st-key-block_stocks)) .stDataFrame table.two :is(th, td):last-child {{display: none;}} .block-container:has(:is(.st-key-sc_picks, .st-key-sc_topics)) .stDataFrame table.two :is(th, td):nth-last-child(2) {{border-right: 0;}} .block-container:has(:is(.st-key-sc_picks, .st-key-sc_topics)) .stDataFrame table.two tr:first-child th:nth-last-child(2) {{border-top-right-radius: 14px;}} /* the sector, which Filter and the bars below have too */
.sc-faces, [data-testid="stElementContainer"]:has(.sc-faces) {{display: none;}} .sc-serious b {{color: #cf2b2b;}} .sc-note > b {{color: {ink}; font-weight: 600;}} .sc-note > span:last-child {{white-space: nowrap;}} .sc-alike th small {{display: block; color: {muted}; font-size: var(--small); line-height: 1.3;}}
.st-key-sc_does {{gap: .2rem 1.4rem;}} .st-key-sc_low, [data-testid="stLayoutWrapper"]:has(> .st-key-sc_low) {{display: none;}}
:is(.st-key-sc_picks, .st-key-block_stocks) details.words > summary {{display: flex; align-items: center; gap: .5rem; list-style: none;}} :is(.st-key-sc_picks, .st-key-block_stocks) details.words > summary::-webkit-details-marker {{display: none;}}
:is(.st-key-sc_picks, .st-key-block_stocks) details.words > summary::before {{content: "expand_more"; font-family: "Material Symbols Rounded"; font-feature-settings: "liga"; font-weight: 400; line-height: 1; width: 1em; overflow: hidden; transform: rotate(-90deg);}} :is(.st-key-sc_picks, .st-key-block_stocks) details.words[open] > summary::before {{transform: none;}}
@media (min-width: 1001px) {{
  .st-key-sc_picks {{grid-template-columns: 18rem minmax(0, 1fr) !important; column-gap: 1.5rem !important; padding: .7rem 0 .4rem .5rem !important;}} /* the table needs the room more than the list */
  .st-key-sc_picks > :first-child .list-title {{margin-top: 0;}}
  .st-key-picked .block-title, .st-key-picked_first .block-title {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em; line-height: 1.25;}}
  .st-key-sc_picks .sc-logos {{display: none;}} .st-key-sc_picks .pick.with-picture {{grid-template-columns: 1fr auto;}}
  .st-key-sc_picks .pick.with-picture :is(b, .short) {{grid-column: 1;}} .st-key-sc_picks .pick.with-picture .result {{grid-column: 2;}} .st-key-sc_picks .pick.with-picture > :first-child {{grid-row: auto;}}
  .st-key-sc_picks [class*="st-key-pickline_"] {{padding: .15rem .5rem;}} .st-key-sc_picks .list-title {{scroll-margin-top: calc(var(--bar) + 1rem);}} [data-testid="stElementContainer"]:has(> * > .sc-jump) + * .list-title {{margin-top: .5rem;}} .st-key-sc_picks .list-title {{margin: .85rem 0 .3rem;}} .sc-alike :is(th, td) {{padding-top: .45rem; padding-bottom: .45rem;}}
  .st-key-sc_picks .pick .short {{font-size: var(--small);}} .st-key-sc_picks .list-title span {{line-height: 1.35;}} {'.st-key-sc_picks [class*="st-key-pickline_"] {padding: .46rem .5rem;}' if country_choice.current().code == "in" else ""}
  /* One line for each list, since what it looks for stands above its stocks */
  .sc-jump, [data-testid="stElementContainer"]:has(> * > .sc-jump), .st-key-sc_picks .list-title span, .st-key-sc_picks .list-title::after, .st-key-sc_picks .pick .short, .sc-lead span, [data-testid="stElementContainer"]:has(.sc-news) {{display: none;}} .sc-lead i {{display: inline; font-style: normal;}} .sc-lead {{color: {muted}; font-size: var(--small); margin: .3rem 0 .5rem; padding: 0 .6rem;}}
  .st-key-sc_picks .list-title {{margin: 1.2rem 0 .3rem; font-size: var(--text); font-weight: 600;}}
  .st-key-sc_picks [class*="st-key-pickline_"] {{border: 0 !important; border-radius: 8px; padding: .42rem .6rem;}} .st-key-sc_picks .list-title {{padding: 0 .6rem;}}
  .st-key-sc_picks .pick b {{font-weight: 400;}} .st-key-sc_picks .pick .result {{color: {muted}; font-size: var(--small); align-self: center;}}
  .st-key-sc_picks [class*="st-key-pickline_open"] {{background: {tint}; box-shadow: none;}} .st-key-sc_picks [class*="st-key-pickline_open"] .pick :is(b, .result) {{color: {accent}; font-weight: 600;}}
  .st-key-sc_picks > :has(> [class*="st-key-picked"]) {{margin: -.7rem 0 -.4rem !important;}}
  .st-key-sc_picks::before {{inset: -.7rem -.5rem -.4rem !important;}}
  .st-key-sc_all, [data-testid="stElementContainer"]:has(> .st-key-sc_all) {{display: none;}} .pick .result .fresh {{color: {colors["up"]}; font-weight: 600; font-size: var(--small); margin-right: .55rem;}} .pick .result .fresh.bad {{color: #cf2b2b;}}
}}
/* With less room, an opened list takes the page, and All Lists leads back */
@media (max-width: 1000px) {{
  .block-container:has(.st-key-picked) [data-testid="stElementContainer"]:has(.sc-news) {{display: none;}}
  .block-container:has(.st-key-picked) :is(.st-key-block_intro, .list-title, [class*="st-key-pickline_"]) {{display: none;}}
  .block-container:has(.st-key-picked) :is([data-testid="stLayoutWrapper"]:has(> :is(.st-key-block_intro, [class*="st-key-pickline_"])), [data-testid="stElementContainer"]:has(.list-title)) {{display: none;}}
  .st-key-sc_picks:has(.st-key-picked) {{padding: 0; background: none; border: 0;}}
  .st-key-sc_picks .st-key-picked > * > [class*="st-key-block_"] {{padding: 1.1rem 1rem; border: 1px solid {line}; border-radius: 14px; background: {surface};}}
  .st-key-picked .st-key-sc_title .block-title {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.15;}}
  .st-key-sc_picks:not(:has(.st-key-picked)) {{padding: 1rem .5rem .5rem !important;}} .st-key-sc_picks > :first-child .list-title {{margin-top: 0;}}
}}

@media (min-width: 1401px) {{.block-container:has(:is(.st-key-sc_picks, .st-key-sc_topics)) .stDataFrame table.two :is(th, td) {{padding-left: .38rem; padding-right: .38rem;}}}}

/* Create Your Own: the rules on the left, as wide as the lists on the first tab, and what fits beside them */
.st-key-sc_rules {{gap: .5rem;}} .st-key-sc_rules button {{border-radius: 99px; min-height: 2.2rem; padding: .3rem .9rem; background: {tint}; border-color: {accent}; color: {accent};}}
.st-key-sc_own_head {{flex-wrap: nowrap; justify-content: space-between;}} .st-key-sc_own_head > :first-child {{flex: 1 1 auto; min-width: 0; width: auto !important;}} .st-key-sc_own_head > :last-child:not(:first-child) {{flex: none; width: auto !important;}} .st-key-sc_clear button {{color: {accent}; min-height: 2.2rem; padding: 0;}}
.st-key-sc_words_row {{gap: .5rem; flex-wrap: nowrap;}} .st-key-sc_words_row > :first-child {{flex: 1 1 auto; min-width: 0;}} .st-key-sc_words_row > :last-child {{flex: none; width: auto !important;}}
.sc-unknown {{margin: 0; color: {muted};}}
.st-key-sc_topics, .st-key-sc_topics_more {{gap: .45rem;}} .st-key-sc_starts {{gap: .4rem; flex-wrap: wrap;}} .st-key-sc_starts button {{border-radius: 99px; min-height: 2.1rem; padding: .2rem .8rem; background: {surface}; border: 1px solid {edge}; color: {ink};}} .st-key-sc_starts button p {{font-size: var(--small); font-weight: 500; white-space: nowrap;}} [class*="st-key-sc_start_on"] button {{background: {tint}; border-color: {accent};}}
[class*="st-key-sc_topic_"] .stSelectbox {{display: grid; grid-template-columns: minmax(0, 1fr) 10.4rem; align-items: center; gap: .5rem;}} [class*="st-key-sc_topic_"] .stSelectbox > label {{margin: 0; min-height: 0;}} [class*="st-key-sc_topic_"] .stSelectbox label p {{font-size: var(--text); font-weight: 400;}}
[class*="st-key-sc_topic_"] .stSelectbox select {{height: 2.3rem; background: {surface}; color: {muted}; border-color: {edge};}} [class*="st-key-sc_topic_"] .stSelectbox::after {{bottom: auto; top: 50%; transform: translateY(-50%);}}
[class*="st-key-sc_topic_on"] .stSelectbox select {{background: {tint}; border-color: {accent}; color: {accent}; font-weight: 600;}} [class*="st-key-sc_topic_on"] .stSelectbox [data-baseweb="select"] > div, [class*="st-key-sc_topic_on"] .stSelectbox .react-aria-ComboBox > div {{background: {tint}; border-color: {accent}; color: {accent};}}
[class*="st-key-sc_topic_on"] .stSelectbox label p {{font-weight: 600;}}
.st-key-sc_fit_head {{flex-wrap: nowrap; justify-content: space-between;}} .st-key-sc_fit_head > :first-child {{flex: 1 1 auto; min-width: 0; width: auto !important;}} .st-key-sc_fit_head > :last-child:not(:first-child) {{flex: none; width: auto !important;}} .st-key-sc_keep .stVerticalBlock {{width: 20rem; max-width: 100%;}}
.st-key-sc_fit_head .block-title {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em; line-height: 1.25;}} .st-key-sc_fit_head .block-note {{max-width: 46rem; text-wrap: pretty;}}
.sc-label {{font-size: var(--text); font-weight: 600; margin: .4rem 0 0;}} .sc-label span {{color: {muted}; font-weight: 400;}}
@media (min-width: 1001px) {{
  .st-key-sc_build {{display: grid; grid-template-columns: 20.5rem minmax(0, 1fr); gap: 1rem; align-items: start;}} .st-key-sc_build > * {{width: 100% !important; min-width: 0;}} .st-key-sc_build > :first-child {{position: sticky; top: calc(var(--bar) + 1rem);}}
  .st-key-sc_add [data-testid="stHorizontalBlock"] {{display: grid; grid-template-columns: 1fr 1fr; gap: .5rem;}} .st-key-sc_add [data-testid="stColumn"] {{width: 100% !important; min-width: 0;}} .st-key-sc_add [data-testid="stColumn"]:first-child {{grid-column: 1 / -1;}} .st-key-sc_add [data-testid="stColumn"]:last-child {{grid-column: 1 / -1;}}
}}

/* On the Most Lists: what each list looks for has a column of its own */
.st-key-sc_most_head .block-title {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em; line-height: 1.25;}}
.st-key-sc_most_foot {{flex-wrap: nowrap; justify-content: space-between; gap: 1rem 2rem;}} .st-key-sc_most_foot > :first-child {{flex: 1 1 auto; min-width: 0; width: auto !important;}} .st-key-sc_most_foot > :last-child {{flex: none; width: auto !important;}}
.st-key-sc_most_head {{flex-wrap: nowrap; justify-content: space-between; gap: 1rem 2rem;}} .st-key-sc_most_head > :first-child {{flex: 1 1 auto; min-width: 0; width: auto !important;}} .st-key-sc_most_head > :last-child {{flex: 0 0 19rem; width: 19rem !important;}}
.sc-check {{border: 1px solid {line}; border-radius: 12px; padding: 1rem 1.2rem 1.1rem;}} .sc-check h3 {{margin: 0 0 .8rem; padding: 0; font-size: var(--block-title); font-weight: 600;}} .sc-check > div {{display: grid; grid-template-columns: repeat({len(_signs())}, minmax(0, 1fr)); gap: 1rem 1.2rem;}}
.sc-check h4 {{margin: 0 0 .4rem; padding: 0; font-size: var(--text); font-weight: 600;}} .sc-check ul {{list-style: none; margin: 0; padding: 0;}} .sc-check li {{display: flex; gap: .4rem; align-items: flex-start; margin: 0; padding: .18rem 0; font-size: var(--small); line-height: 1.4;}}
.sc-check li i {{flex: none; width: .9rem; font-style: normal; font-weight: 700; text-align: center;}} .sc-check .off {{color: {muted};}} .sc-check .off i {{opacity: .5; font-weight: 400;}} .sc-check .on {{font-weight: 600;}} .sc-check .good .on i {{color: {accent};}} .sc-check .bad .on {{color: #cf2b2b;}}
.sc-hear {{position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; white-space: nowrap;}}
@media (max-width: 1000px) {{.sc-check > div {{grid-template-columns: repeat(3, minmax(0, 1fr));}}}}
@media (max-width: 640px) {{
  [class*="st-key-sc_columns"] [role="radiogroup"] {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none;}}
  /* Over a visitor's own list, the filters stay one row that slides sideways */
  [class*="st-key-sc-filters-"] {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none;}}
  [class*="st-key-sc-filters-"] > div {{flex: none;}}
  {PILLS} [role="radiogroup"] button {{min-height: 2.75rem;}} .st-key-sc_rules button, .st-key-sc_clear button, .st-key-sc_keep button {{min-height: 2.75rem;}}
  .pick .result .fresh {{display: none;}} .sc-rest {{display: block;}} .st-key-sc_topics > :has(.sc-rest) {{grid-column: 1 / -1; order: -1;}} .st-key-sc_topics:has(.sc-rest:not([open])) > :not(:has(.sc-rest)), .st-key-block_own:has(.sc-rest:not([open])) [data-testid="stExpander"] {{display: none;}} .sc-rest summary {{cursor: pointer; list-style: none; font-weight: 600; min-height: 2.75rem; display: flex; align-items: center; justify-content: center; border: 1px solid {edge}; border-radius: 10px; box-sizing: border-box;}} .sc-rest summary::-webkit-details-marker {{display: none;}} .sc-rest[open] summary {{border-color: transparent; justify-content: flex-start; min-height: 2rem;}}
  /* Two choices beside each other, each with its name on top */
  .st-key-sc_topics, .st-key-sc_topics_more {{display: grid; grid-template-columns: 1fr 1fr; gap: .55rem .6rem;}} :is(.st-key-sc_topics, .st-key-sc_topics_more) > * {{width: 100% !important; min-width: 0;}} [class*="st-key-sc_topic_"] .stSelectbox {{display: block;}} [class*="st-key-sc_topic_"] .stSelectbox label p {{font-size: var(--small); line-height: 1.3;}} [class*="st-key-sc_topic_"] .stSelectbox select {{height: 2.75rem;}} [class*="st-key-sc_topic_"] .stSelectbox::after {{top: auto; bottom: .72rem; transform: none;}}
  .st-key-sc_starts {{display: grid; grid-template-columns: 1fr 1fr;}} .st-key-sc_starts > * {{width: 100% !important; min-width: 0;}} .st-key-sc_starts :is([class*="st-key-sc_start_"], .stButton, button) {{width: 100% !important;}} .st-key-sc_starts button {{min-height: 2.75rem; border-radius: 12px; padding: .3rem .5rem;}} .st-key-sc_starts button p {{white-space: normal; line-height: 1.25;}}
  .st-key-sc_most_head {{flex-wrap: wrap; gap: .8rem;}} .st-key-sc_most_head > * {{flex: 1 0 100% !important; width: 100% !important;}} .sc-check > div {{grid-template-columns: 1fr 1fr;}} .sc-check {{padding: .9rem;}}
  .st-key-sc_duo, [data-testid="stLayoutWrapper"]:has(> .st-key-sc_duo) {{display: contents;}} .st-key-sc_duo > :has(.lp-sieve) {{order: 1;}} /* the steps come after the stocks */
  .st-key-sc_board_foot {{flex-wrap: wrap;}} .st-key-sc_board_foot > * {{flex: 1 0 100% !important;}} .st-key-sc_board_foot [data-testid="stPageLink"] a {{justify-content: center; min-height: 2.75rem;}}
  .st-key-sc_all button, .st-key-sc_tools :is(button, .button) {{min-height: 2.75rem;}}
  /* basket_view.py hides the title of Strategies on phones and moves its block to the top, and its styles are on this page too */
  [data-testid="stLayoutWrapper"]:has(> .st-key-block_intro):has(.st-key-sc_head) {{order: 0;}}
  .st-key-block_intro:has(.st-key-sc_head) [data-testid="stElementContainer"]:has(h1) {{position: static; width: 100%; height: auto; overflow: visible; clip-path: none;}}
  .st-key-sc_tools .stPopover [data-testid="stPopoverBody"] {{position: fixed; inset: auto 0 var(--bottom-bar) 0; width: auto; max-width: none; max-height: 72vh; border-radius: 16px 16px 0 0; padding-bottom: max(1.2rem, 2.5rem - var(--bottom-bar));}} .st-key-sc_filter_parts {{width: 100%;}} .st-key-sc_filter_parts .choices {{max-height: none;}}
  .st-key-sc_tools [class*="st-key-export_"] :is(button, .button) p {{position: absolute; clip-path: inset(50%); width: 1px; overflow: hidden;}} .st-key-sc_tools [class*="st-key-export_"] :is(button, .button) {{gap: 0; padding: 0; width: 2.75rem; justify-content: center;}} .st-key-sc_tools [class*="st-key-export_"] .icon {{margin: 0;}} /* its picture says it */
  
  [data-testid="stElementContainer"]:has(.list-title.start) + * > [class*="st-key-pickline_"] {{background: {surface} !important; border: 1.5px solid {accent} !important; border-radius: 10px !important; padding: .7rem .5rem !important;}}
  .sc-jump, [data-testid="stElementContainer"]:has(> * > .sc-jump) {{display: none;}} .sc-lead {{margin: .5rem 0 0;}} .block-container:has(.st-key-picked) [data-testid="stElementContainer"]:has(.sc-lead) {{display: none;}}
  .st-key-sc_picks:not(:has(.st-key-picked)) {{padding-top: .4rem !important;}}
  .st-key-block_intro:has(.st-key-sc_head) {{padding: .7rem 1rem .8rem;}} .st-key-sc_head {{flex-wrap: wrap; gap: 0;}} .st-key-sc_head > * {{flex: 1 0 100%; width: 100% !important;}} .st-key-sc_head > :has(.st-key-sc_choices):not(:has(.st-key-sc_scopes)) {{display: none;}} .st-key-sc_head .page-title {{padding: 0 0 .45rem;}}
  .st-key-sc_choices {{padding: .7rem 0 0; width: 100% !important;}}
  .st-key-sc_low, [data-testid="stLayoutWrapper"]:has(> .st-key-sc_low) {{display: block; order: 3;}} .st-key-sc_after, [data-testid="stLayoutWrapper"]:has(> .st-key-sc_after) {{order: 2;}} .sc-sorted {{display: none;}}
  /* Four tabs side by side, each name in two lines, so that all of them show */
  .st-key-sc_tabs, .st-key-sc_tabs > * {{width: 100% !important;}} .st-key-sc_tabs .st-key-page_tabs {{display: grid; grid-template-columns: 1.25fr .8fr .9fr 1.2fr; gap: 0; border-bottom: 1px solid {line}; padding-bottom: 0; width: 100% !important;}}
  .st-key-sc_tabs .st-key-page_tabs :is(div, a) {{width: 100% !important; min-width: 0;}} .st-key-sc_tabs .st-key-page_tabs a, .st-key-sc_tabs .st-key-page_tabs a:hover {{min-height: 3.4rem; padding: .35rem .2rem; justify-content: center; text-align: center; box-sizing: border-box;}} .st-key-sc_tabs a p {{white-space: normal !important; font-size: var(--small) !important; line-height: 1.3; max-width: 6.2rem; text-wrap: balance; margin: 0 auto;}}
  /* A stock takes two rows: its whole name, which stays while the figures below it slide sideways */
  {STOCKS} {{container-type: inline-size;}} {STOCKS} table.two {{display: grid; grid-template-columns: repeat(16, max-content); width: max-content; min-width: 100%;}}
  {STOCKS} table.two :is(thead, tbody, tr) {{display: grid; grid-template-columns: subgrid; grid-column: 1 / -1;}}
  {STOCKS} table.two tr {{border-bottom: 1px solid {line};}} {STOCKS} table.two tr:last-child {{border-bottom: 0;}} {STOCKS} table.two thead tr {{border-bottom: 1px solid {line} !important;}}
  {STOCKS} table.two :is(th, td):not(:first-child) {{height: auto !important; min-width: 25cqw; box-sizing: border-box; border: 0 !important; border-right: 1px solid {line} !important; padding: 0 .5rem .4rem !important; line-height: 1.4rem !important; display: block; text-align: right;}}
  {STOCKS} table.two th:not(:first-child) {{padding: .45rem .5rem !important; align-self: end; width: 0; min-width: 100%; line-height: 1.25 !important; margin: 0; border: 0 !important;}}
  {STOCKS} table.two th:first-child {{display: none;}}
  {STOCKS} table.two td:first-child {{grid-column: 1 / -1; height: auto !important; min-width: 0 !important; width: 100cqw; box-sizing: border-box; border: 0 !important; padding: .4rem .5rem .1rem !important;}}
  {STOCKS} table.two td:first-child .row {{display: flex; align-items: center; column-gap: .5rem !important; min-height: 1.75rem;}} {STOCKS} table.two td:first-child .logo {{width: 24px; height: 24px; min-width: 24px; margin: 0;}}
  {STOCKS} table.two td:first-child small {{max-width: none; font-size: var(--table); overflow: hidden; text-overflow: ellipsis;}} {STOCKS} table.two td.words {{white-space: nowrap; max-width: none;}}
  {STOCKS} table.two td img[src^="data:"] {{height: 1.4rem; margin-left: auto;}}
  /* How many lists stand at the end of the name's row, then the price, and a mark for each kind of list. Their names are a press on Check Any Stock away */
  .st-key-sc_most_head .block-title {{font-size: var(--block-title); letter-spacing: 0;}}
  .st-key-sc_most_foot {{flex-wrap: wrap;}} .st-key-sc_most_foot > :first-child {{flex: 1 0 100%;}}
  /* How many fit stands with the rules, as the stocks themselves are further down */
  .sc-loosen {{display: none;}} .sc-now {{display: inline;}}
  .st-key-sc_fit_head {{position: relative; display: block;}} .st-key-sc_fit_head > :last-child:not(:first-child) {{position: absolute; top: -.2rem; right: 0;}}
  .st-key-block_own [data-testid="stExpander"] > details {{border: 0;}} .st-key-block_own [data-testid="stExpander"] > details > summary {{padding: .3rem 0;}}
  [class*="st-key-list_chart_"] {{margin: 0 -1rem; width: calc(100% + 2rem) !important; max-width: none; border-left: 0; border-right: 0; border-radius: 0;}}
  .st-key-sc_picks .list-title {{scroll-margin-top: 8rem;}} .block-container:has(.st-key-picked) [data-testid="stElementContainer"]:has(.sc-jump) {{display: none;}}
  .st-key-sc_sets {{gap: .6rem;}} .st-key-sc_sets > :last-child {{width: 4.2rem !important;}} .st-key-sc_sets [role="radiogroup"] {{gap: .65rem;}}
  .st-key-sc_sets:has(button:nth-of-type(-n+3)[aria-checked="true"]) [role="radiogroup"] button:nth-of-type(n+4) {{display: none;}} .st-key-sc_sets:has(button:nth-of-type(n+4)[aria-checked="true"]) [role="radiogroup"] button:nth-of-type(n+3):not([aria-checked="true"]) {{display: none;}} .st-key-block_list .st-key-sc_sets:has(button:nth-of-type(n+4)[aria-checked="true"]) [role="radiogroup"] button:nth-of-type(2) {{display: none;}} /* what fits without a cut. More has the others */
  :is(.st-key-sc_picks, .st-key-block_stocks) [class*="st-key-scan_"] .stDataFrame {{margin: 0 -1rem; width: calc(100% + 2rem); max-width: none; border-left: 0; border-right: 0; border-radius: 0;}} /* from edge to edge, so that price and red flags show without a swipe */
  .sc-faces {{display: block; margin: -.5rem 0 0; color: {muted}; font-size: var(--small);}} [data-testid="stElementContainer"]:has(.sc-faces) {{display: block;}}
  .block-container:has(:is(.st-key-sc_picks, .st-key-sc_topics)) .stDataFrame table.two :is(th, td) {{padding-left: .3rem; padding-right: .3rem;}}
  .sc-alike tbody tr:nth-child(n+6), #stocks .block-note {{display: none;}}
  .st-key-sc_title {{grid-template-columns: minmax(0, 1fr);}}
  .st-key-sc_picks .st-key-picked {{scroll-margin-top: 12rem !important;}} /* with the way back in view */
  [class*="st-key-sc_count_"] {{flex-wrap: nowrap; gap: .6rem;}} [class*="st-key-sc_count_"] p {{line-height: 1.4;}}
  {f".stDataFrame table.two :is(th, td):first-child {{min-width: 8.2rem !important;}} .st-key-sc_picks .stDataFrame table.two :is(th, td) {{padding-left: .25rem; padding-right: .25rem;}} .st-key-sc_picks .stDataFrame table.two td:first-child {{font-size: var(--table);}} .st-key-sc_picks .stDataFrame table.two td:first-child .logo {{width: 22px; height: 22px; min-width: 22px;}} .st-key-sc_picks .stDataFrame table.two td .row {{column-gap: .35rem !important;}}" if country_choice.current().code == "in" else ""} /* India's tickers are longer */
  .st-key-sc_choices > :has(> .st-key-sc_scopes), .st-key-sc_scopes {{width: 100% !important;}} 
  .sc-alike {{grid-template-columns: 1fr;}} .sc-sectors div {{grid-template-columns: minmax(0, 10.5rem) 1fr 2.2rem;}}
  .st-key-sc_add [data-testid="stHorizontalBlock"] {{display: grid; grid-template-columns: 1fr 1fr 1fr; gap: .5rem;}} .st-key-sc_add [data-testid="stColumn"] {{width: 100%; min-width: 0;}} .st-key-sc_add [data-testid="stColumn"]:first-child {{grid-column: 1 / -1;}}
  .sc-new dl {{grid-template-columns: 1fr; gap: 0;}} .sc-new dd {{padding: 0 0 .3rem;}}
}}
@media (max-width: 375px) {{
  .st-key-sc_sets, .st-key-sc_sets [role="radiogroup"] {{gap: .45rem !important;}} .st-key-sc_sets > :last-child {{width: 3.95rem !important;}} [class*="st-key-sc_columns"] [role="radiogroup"] button p, .st-key-sc_sets .stSelectbox select {{font-size: var(--table);}} .st-key-block_list .st-key-sc_sets, .st-key-block_list .st-key-sc_sets [role="radiogroup"] {{gap: .3rem !important;}} .st-key-block_list .st-key-sc_sets > :last-child {{width: 3.7rem !important;}} .st-key-block_list .st-key-sc_sets [role="radiogroup"] button p {{letter-spacing: -.01em;}}
}}
</style>
""")


# ---------------------------------------------------------------- the list


class Line(NamedTuple):
    key: str
    name: str
    about: str
    count: int | None  # stocks that fit today
    address: dict
    largest: tuple = ()  # tickers of its largest companies
    joined: int = 0  # stocks on it that weren't about a week ago


def _largest(stocks):
    return tuple(stocks["marketCap"].nlargest(FACES_FROM).index)


def _varied(groups):
    """The same lines, each with two of its five largest companies that stand on the fewest lines above it."""
    seen = {}
    def pick(line):
        own = sorted(sorted(line.largest, key=lambda ticker: seen.get(ticker, 0))[:FACES], key=line.largest.index)
        seen.update({ticker: seen.get(ticker, 0) + 1 for ticker in own})
        return line._replace(largest=tuple(own))
    return [(title, about, [pick(line) for line in lines]) for title, about, lines in groups]


def _logos(tickers):
    """The logos in front of a list's name. Only bullarrow.com has them, and without any the names move to the edge."""
    return '<span class="sc-logos">' + "".join(f'<span data-logo="{html.escape(ticker, quote=True)}"></span>' for ticker in tickers) + "</span>"


def _screen_line(key, table, matches):
    scan = data.every_screen()[key]
    on_it = table.index[matches[key].reindex(table.index, fill_value=False)] if key in matches else scans.run_query(table, scan.query)[0].index  # a retired one isn't counted ahead
    change = data.list_change(key, matches.index[matches[key]], table.index) if key in matches else None
    return Line(key, scan.name, data.words(library.IN_SHORT.get(key, scan.about)), len(on_it), {"scan": key}, _largest(table.loc[on_it]), len(change.joined) if change else 0)


def _saved_line(number, item, table, matches):
    if "scan" in item:
        return _screen_line(item["scan"], table, matches)._replace(key=f"saved_{number}")
    try:
        found = scans.run_query(table, item["q"])[0]
    except scans.QueryError:  # a metric was renamed since, or the visitor edited the stored text
        found = table.iloc[:0]
    return Line(f"saved_{number}", item["name"], "Your own rules", len(found), {"q": item["q"]}, _largest(found))


def _groups(table, matches, saved):
    """The list from top to bottom: (title, a few words, lines) for each part, by what its lists look for."""
    groups = [(WARNING if sign == "Warnings" else sign, LOOKS_FOR[sign], [_screen_line(key, table, matches) for key in keys]) for sign, keys in _signs().items()]
    spans, _, _ = data.market_race()
    if spans:
        period = FIRST_PERIOD if FIRST_PERIOD in spans else next(iter(spans))
        ahead = table[table[relative.PERIODS[period].gap] > 0]
        next(own for name, _, own in groups if name == "Rising Price").append(Line("race", "Beating the Market", data.words(f"Beat SPY over {relative.PERIODS[period].title}"), len(ahead), {"beat": period}, _largest(ahead)))
    if saved:
        groups.insert(0, ("Saved", "Kept in this browser only.", [_saved_line(number, item, table, matches) for number, item in enumerate(saved)]))
    elif FIRST_LIST in data.screens():
        first = _screen_line(FIRST_LIST, table, matches)
        groups = [(START, "New to lists? Open this one first.", [first]), *((name, about, [line for line in own if line.key != FIRST_LIST]) for name, about, own in groups)]
    return _varied(groups)


def _since(groups):
    """What the colored numbers are, where there are any."""
    change = data.list_change(FIRST_LIST, [], [])
    return f", and in color how many are new since {change.since:%b} {change.since.day}" if change and any(line.joined for _, _, own in groups for line in own) else ""


def _newest_html(groups):
    """The lists that most stocks joined over the past week or so, for a phone: a reason to look again."""
    lines = sorted({line.name: line for _, _, own in groups for line in own if line.joined}.values(), key=lambda line: -line.joined)[:NEWEST]
    change = data.list_change(lines[0].address["scan"], [], []) if lines else None
    if change is None:
        return ""
    tiles = "".join(f'<a href="screener?scan={quote(line.address["scan"])}" target="_self"><b>+{line.joined:,}</b>{html.escape(line.name)}</a>' for line in lines)
    return f'<b class="sc-newest-title">Most New Stocks Since {change.since:%B} {change.since.day}</b><span class="sc-newest">{tiles}</span>'


def _asked():
    """The screen in the address, or None. A link to a kind of screen, from when each had a tab, leads to its first one."""
    wanted = st.query_params.get("scan")
    if wanted in data.every_screen():
        return wanted
    slug = st.query_params.get("kind")
    slug = library.OLD_TABS.get(slug, slug)
    return next((key for kind in library.KINDS.values() if kind.slug == slug for key in kind.screens if key in data.screens()), None)


def draw_list(table, matches, saved, colors):
    asked = _asked()
    st.session_state["sc_picked"] = {"scan": asked} if asked else {}
    _draw_head(LISTS)
    groups = _groups(table, matches, saved)
    picked = asked or (FIRST_LIST if FIRST_LIST in data.screens() else next(iter(data.screens())))
    # A saved screen can be in the list twice, and a retired one isn't in it at all
    lines = [line for title, _, own in groups for line in own if line.address == {"scan": picked}]
    is_open = next((line.key for line in lines if line.key == picked), lines[0].key if lines else None)
    blocks.draw_list_style(colors, "sc_picks", 2 + sum(1 + len(own) for *_, own in groups))
    with st.container(key="sc_picks"):
        st.html(f'<div class="sc-lead"><span>{len(data.screens())} lists. Pick one to see its stocks.</span><i>Stocks on each list{_since(groups)}.</i></div>')
        st.html('<nav class="sc-jump" aria-label="Kinds of lists">' + "".join(f'<a href="#lists-{number}">{html.escape(title)}</a>' for number, (title, *_) in enumerate(groups) if title != START) + "</nav>")
        if is_open is None:
            _draw_picked(table, picked, saved, asked)
        for number, (title, about, own) in enumerate(groups):
            if number == 1:
                st.html(f'<div class="sc-news">{_newest_html(groups)}</div>')
            st.html(f'<h2 class="list-title{" start" if title == START else ""}" id="lists-{number}">{html.escape(title)}<span>{html.escape(about)}</span></h2>')
            for line in own:
                new = f'<small class="fresh{" bad" if title == "Warnings" else ""}">+{line.joined:,}</small>' if line.joined else ""
                count = f'{new}{line.count:,}'
                here = line.key == is_open
                blocks.pick_line(line.key, line.name, line.about, count, here, _go, kwargs={} if here and asked else line.address, picture=_logos(line.largest), hint=line.about)
                if here:
                    _draw_picked(table, picked, saved, asked)
    blocks.show_picked(asked or "")


def _draw_picked(table, key, saved, asked):
    with st.container(key="picked" if asked else "picked_first"):
        if asked:
            st.button("All Lists", icon=":material/arrow_back:", type="tertiary", on_click=_go, key="sc_all")  # on a phone, where the list is hidden
        draw_screen(table, key, saved)


def _say(lead, text):
    st.html(f'<div class="notice"><b>{html.escape(lead)}</b> {html.escape(text)}</div>')


# ---------------------------------------------------------------- beating the market


def _points(value):
    return f"{value * 100:+,.0f}"


def _last_day():
    day = data.load("prices").index.max()
    return f"{day:%B} {day.day}"


def _day(date):
    return f"{date:%b} {date.day}, {date.year}"


def _put_period_in_address():
    _go(beat=st.session_state["sc_period"])


def _choose_period(spans, current, on_change=None):
    """current is what the address or the last visit says. A click updates it before the page is drawn again."""
    st.session_state["sc_period"] = next(key for key in (current, FIRST_PERIOD, *spans) if key in spans)
    key = st.container(key="sc_periods").segmented_control(
        "Period", list(spans), key="sc_period", required=True, label_visibility="collapsed",
        format_func=lambda name: relative.PERIODS[name].label, on_change=on_change,
    )
    st.session_state["sc_last_period"] = key
    return key


def _draw_race(table, spans, key):
    """The share of stocks ahead of the market as one sentence and one bar. Returns those stocks, furthest ahead first."""
    period, span = relative.PERIODS[key], spans[key]
    known = table[table[period.gap].notna()]
    ahead = known[known[period.gap] > 0].sort_values(period.gap, ascending=False)
    share = len(ahead) / len(known) if len(known) else 0
    yearly = " a year on average" if period.years else ""
    st.html(data.words(
        f'<p class="sc-text">SPY, a fund that follows the S&amp;P 500, returned <b>{span.market:+.1%}{yearly}</b> over '
        f"{period.title}, from {_day(span.start)} to {_day(span.end)}. "
        f"<b>{len(ahead):,} of {len(known):,}</b> stocks did better over the same dates.</p>"
    ))
    st.html(data.words(
        f'<div class="sc-bar" aria-hidden="true"><i style="flex:{share:.4f}"></i><i style="flex:{1 - share:.4f}"></i></div>'
        f'<div class="sc-ends"><b>{share:.0%} ahead of SPY</b><span>{1 - share:.0%} behind or level</span></div>'
    ))
    return ahead


def _race_caution(key, repeats, young):
    period, notes = relative.PERIODS[key], []
    if key in repeats:
        rate = repeats[key]
        notes.append(
            f"<b>Does a Lead Last?</b> Over the past ten years, {rate.leaders:.0%} of the stocks ahead of SPY in one period of "
            f"this length were ahead again in the next. Among the stocks behind, {rate.others:.0%} were. "
            f"That averages {rate.pairs} pairs of periods."
        )
    else:
        notes.append("A past lead doesn't say what comes next. There isn't enough history here to measure how often it repeats.")
    if period.years:
        notes.append(
            "The list holds today's companies, so those that failed or shrank along the way are missing. "
            "The real share that beat SPY was probably lower."
        )
    if young:
        notes.append(f"{young:,} stocks have no price from the start of the period and are left out.")
    st.html(data.words(f'<p class="sc-note">{" ".join(notes)}</p>'))


def draw_beat(table):
    _draw_head(LISTS)
    _back()
    spans, _, repeats = data.market_race()
    with blocks.block("race"):
        blocks.heading("race_title", "Beating the Market", "Stocks that earned more than the market as a whole. Choose how far back to look.")
        if not spans:
            data.missing("fetch_funds.py")
            return
        key = _choose_period(spans, st.query_params.get("beat"), _put_period_in_address)
        ahead = _draw_race(table, spans, key)
        period = relative.PERIODS[key]
        _race_caution(key, repeats, int(table[period.gap].isna().sum()))
    names = {field.column: name for name, field in scans.FIELDS.items()}
    draw_results(
        table, ahead, (names[period.gap], names[period.column], "Volatility", "Forward P/E"),
        names[period.gap], False, 0, f"beat-{key}", reasons_first=True,
    )


# ---------------------------------------------------------------- one screen


def _filter_choice(label, options, key, several=False):
    """A quiet button that opens a choice. Its text shows what is chosen."""
    chosen = st.session_state.get(key)
    if several and chosen and not set(chosen) <= set(options):  # the list has changed since, so a choice may be gone
        chosen = st.session_state[key] = [name for name in chosen if name in options]
    if several and chosen:
        label = chosen[0] if len(chosen) == 1 else f"{label}: {len(chosen)}"
    elif chosen:
        label = chosen
    with st.popover(label, key=f"{key}_open"):
        if several:
            return st.multiselect("Show Only", options, key=key, placeholder="All")
        return st.pills("Show Only", options, key=key, label_visibility="collapsed")


def _filter_part(label, options, key, several=False):
    """One choice among those behind the Filter button."""
    chosen = st.session_state.get(key)
    if several and chosen and not set(chosen) <= set(options):
        st.session_state[key] = [name for name in chosen if name in options]
    if several:
        return st.multiselect(label, options, key=key, placeholder="All")
    return st.pills(label, options, key=key)


def narrow_behind_button(found, name):
    """The same filters behind one button, which says how many are set."""
    keys = [f"sc_{part}_{name}" for part in ("size", "index", "results", "sector", "industry")]
    count = sum(bool(st.session_state.get(key)) for key in keys)
    with st.container(key="sc_filter_on" if count else "sc_filter_off", width="content"):
        with st.popover(f"Filter ({count})" if count else "Filter", icon=":material/tune:", key=f"sc_filter_{name}"), st.container(key="sc_filter_parts"):
            return narrow(found, name, _filter_part)


def narrow(found, name, choice=None):
    """Filters above a result table. Each lists only what the results contain. choice draws one of them, a button of its own if not given."""
    choice = choice or _filter_choice
    keep = pd.Series(True, index=found.index)
    chosen = choice("Sector", sorted(found["sector"].dropna().unique()), f"sc_sector_{name}", True)
    if chosen:
        keep &= found["sector"].isin(chosen)
    # Industries follow the sector, or the list would be over a hundred long.
    chosen = choice("Industry", sorted(found.loc[keep, "industry"].dropna().unique()), f"sc_industry_{name}", True)
    if chosen:
        keep &= found["industry"].isin(chosen)
    if "indexes" in found:
        chosen = choice("Index", INDEXES[country_choice.current().code], f"sc_index_{name}")
        if chosen:
            keep &= found["indexes"].fillna("").map(lambda text: chosen in text.split("; "))
    sizes = SIZES[country_choice.current().code]
    chosen = choice("Company Size", list(sizes), f"sc_size_{name}")
    if chosen:
        low, high = sizes[chosen]
        worth = scans.in_units(found, "Market Cap")
        keep &= worth.ge(low) & (worth.lt(high) if high else True)
    chosen = choice("Results Date", list(REPORTS), f"sc_results_{name}")
    if chosen:
        metric, most = REPORTS[chosen]
        keep &= scans.in_units(found, metric).le(most)
    return found[keep]


def notes_on(table, key, used):
    """What to keep in mind about a ready-made list, one sentence each. used are the metrics in its rules."""
    notes = [library.COLLECTIONS[data.every_screen()[key].group].caution]
    _, fall, _ = data.market_race()
    if fall and any(scans.FIELDS[name].column == "returnInFall" for name in used):
        notes.append(data.words(f"SPY fell {-fall.market:.1%} from {_day(fall.start)} to {_day(fall.end)}."))
    volume = data.load("volume")
    if len(volume) and any(scans.FIELDS[name].group == scans.TRADING for name in used):
        notes.append(f"Volume and opening gaps are from {_day(pd.Timestamp(volume['date'].max()))}. They are updated weekly.")
    return notes


def draw_screen(table, key, saved):
    """The stocks of one screen, beside the list or below its line."""
    scan = data.every_screen()[key]
    found, used, unknown = scans.run_query(table, scan.query)
    with blocks.block("stocks"):
        with st.container(horizontal=True, vertical_alignment="top", key="sc_title"):
            with st.container():
                joined = _joined(table, found, key)
                blocks.heading("list", scan.name, f"<b>{len(found):,} {'stock' if len(found) == 1 else 'stocks'}</b>{', ' + joined if joined else ''}. {html.escape(scan.about)}")
            with st.container(horizontal=True, width="content", key="sc_does"):
                _draw_save(st, saved, {"scan": key}, "sc_save")
                kept = narrow_behind_button(found, key)
        if found.empty:
            _say("No stocks match right now.", "That is normal for a strict list. Try another, or loosen its rules in Professional.")
        elif kept.empty:
            _say("No stocks are left after the filters.", "Clear one to see some.")
        else:
            _draw_board(table, kept, library.shown_first(key, scan), key, _tests(table, scan.query), unknown, used, notes_on(table, key, used), {"scan": key})
        with st.container(key="sc_after"):
            why_not_view.draw(table, scan.query, plain_rule)
            if not found.empty:
                if basket_view.odds_column(found.index) is not None:
                    basket_view.draw_odds()
                _explain_board(found, library.shown_first(key, scan), used, unknown)


FORECASTS = ("PEG", "Forward P/E", "Forecast Change", "Analysts Raising", "Analysts Cutting", "Analyst Upside")  # metrics that are made of what analysts expect


def _plain_figure(name):
    """A metric's name as the first two tabs say it, without investing terms."""
    return library.PLAIN_NAMES.get(name, data.words(name)).replace("$", _money())


def _write_plain(name):
    """How those tabs write a metric. A price for a profit is an amount of money."""
    if "$1" in library.PLAIN_NAMES.get(name, ""):
        return lambda value: f"{_money()}{value:,.2f}".replace("-", "\u2212")
    return data._writer(name)


def plain_test(words, rules):
    """The words of one rule as a test that a beginner understands: Sales up over 8%."""
    found = [COMPARISON.fullmatch(rule) for rule in rules]
    name = scans.NAMES.get(found[0][1].lower()) if found[0] else None
    if name is None or any(one is None for one in found):
        return words
    over, under = library.PLAIN_TESTS.get(name, ("", ""))
    at_least = next((rule for rule, one in zip(rules, found) if one[2] == ">" and float(one[3].replace(" ", "")) != 0), None)
    most = next((rule for rule, one in zip(rules, found) if one[2] == "<"), None)
    say, rule = (under, most) if most and under else (over, at_least or rules[0]) if over else ("", None)
    if not say or not rule:
        return words
    amount = f"{float(COMPARISON.fullmatch(rule)[3].replace(' ', '')):g}" if "{money}" in say else plain_rule(rule).split(" over ")[-1].split(" under ")[-1]
    return say.format(amount=amount, money=_money())


def _tests(table, query, kinds=None):
    """How all stocks shrink to those on a list, in plain words."""
    groups = grouped_rules(scans.split_rules(query)) if query else []
    return list_picture.sieve(table, [rules for _, rules in groups], [plain_test(words, rules) for words, rules in groups], kinds)


def _draw_board(table, found, pair, name, sieve, unknown, used, notes, address):
    """What a list went through, what to know before trusting it, and its stocks, the largest first. address is how Professional opens the same list."""
    everyone = list_board.warnings(found, *reversed(load_flags()))
    tiles = list_board.tiles(found, table, everyone, unknown)
    about = (["It uses analysts' forecasts, which can be wrong."] if any(one in FORECASTS for one in used) else []) + notes
    with st.container(key="sc_duo"):
        if sieve:
            st.html(sieve)
        st.html(list_board.tiles_html(tiles, " ".join(about)))
    listed = found.sort_values("marketCap", ascending=False, na_position="last")
    writers, values = [_write_plain(one) for one in pair], [scans.in_units(listed, one) for one in pair]
    heads = [(_plain_figure(one), write(middle) if scans.FIELDS[one].unit in (scans.PERCENT, scans.TIMES) + ("",) and one not in library.NO_MIDDLE and pd.notna(middle := scans.in_units(table, one).median()) else "") for one, write in zip(pair, writers)]
    price, moves, write = scans.in_units(listed, "Price"), scans.in_units(listed, "1-Day Return"), data._writer("Price")
    day = list_board.day_html(found, _last_day())

    def rows(stocks):
        charts = _charts(stocks.index)
        return [list_board.Row(
            ticker, countries.short(ticker), portfolio_health.short_name(stocks.at[ticker, "company"]), tuple("n/a" if pd.isna(own[ticker]) else said(own[ticker]) for own, said in zip(values, writers)),
            everyone[ticker], "n/a" if pd.isna(price[ticker]) else write(price[ticker]), None if pd.isna(moves[ticker]) else float(moves[ticker]), charts.get(ticker),
        ) for ticker in stocks.index]

    def everything():
        st.html(list_board.board_html(rows(listed), heads, ROWS, day))
        _offer_charts(listed, name)

    def first():
        st.html(list_board.board_html(rows(listed.head(OPEN_ROWS)), heads, OPEN_ROWS, day, hide=False))

    if len(listed) > OPEN_ROWS:
        members.part("stocks", f"See All {len(listed):,} Stocks", f"These are the {OPEN_ROWS} largest. An account shows the whole list and the chart of every stock in it.", everything, first, after=lambda: _offer_charts(listed.head(OPEN_ROWS), f"{name}_first"))
    else:
        everything()
    with st.container(key="sc_board_foot", horizontal=True, vertical_alignment="center"):
        st.html(f'<p class="sc-note">{ONE_DAY} Prices of {_day(data.load("prices").index.max())}.</p>')
        data.link_to("Screener", "See It in Professional", view="pro", **address)


def _offer_charts(stocks, name):
    """The chart of each stock, once a visitor asks for it, as it is the heaviest part of the page."""
    opened, prices = f"sc_chart_open_{name}", data.load("prices")
    if st.session_state.get(opened):
        draw_chart(stocks, prices, name, look.colors(False))
    elif any(ticker in prices for ticker in stocks.index):
        st.button("Show a Chart of Each Stock", icon=":material/candlestick_chart:", key=f"sc_chart_{name}", on_click=lambda: st.session_state.update({opened: True}))


def _explain_board(found, pair, used, unknown):
    """What the words on a list mean, closed under its title."""
    names = list(dict.fromkeys([*pair, *used]))
    words = [(f"{_plain_figure(name)} ({data.words(name)})" if name in library.PLAIN_NAMES else data.words(name), data.words(blocks.explain(name))) for name in names]
    more = [("Typical Stock", "The one in the middle: half of all stocks here have more, half have less.")]
    if load_flags()[0] is not None:
        more.append(("Red Flag", data.words("A warning sign in the company's SEC filings. Red is serious, amber is minor. It is a question to look into, not proof that something is wrong. Partly Checked means that not every check was possible.")))
    if "PEG" in used:
        more.append(("Price Fits Its Growth", "The PEG, which is the price for a profit divided by how fast that profit is expected to grow. Under 0.2 it usually comes from one unusual year, so such stocks are left out."))
    if any(name in pair or name in used for name in names if "Growth" in name) and _is_huge(found, [name for name in names if "Growth" in name]):
        more.append(("Very High Growth", HUGE_GROWTH))
    if unknown:
        more.append(("Left Out", f"{unknown:,} {'stock' if unknown == 1 else 'stocks'} couldn't be fully checked because a number is missing, and that can keep a stock off the list."))
    blocks.words([*more[:1], *words, *more[1:]])


def _as_chosen(words, rules):
    """The words of Your Rules for these rules, so that both say the same: Price: P/E under 20."""
    return next((f"{title}: {said}" for title, choices in _topics().values() for said, own in choices.items() if set(own) == set(rules)), words)


def _short_flags(labels):
    """The warning signs of each stock in two words: "1 Serious" for "1 high, 1 watch", and "2 Minor" where none is serious."""
    def short(label):
        counts = {word: int(number) for number, word in re.findall(r"(\d+) (high|watch)", label)}
        if not counts:
            return "None" if label == "None found" else label
        return f"{counts['high']} Serious" if counts.get("high") else f"{counts['watch']} Minor"

    return None if labels is None else [short(label) for label in labels]


def _flags(tickers):
    """The column with the warning signs of each stock. Empty without figures on them."""
    labels = _short_flags(flag_labels(tickers))
    return {} if labels is None else {FLAGS: (pd.Series(labels, index=tickers), st.column_config.TextColumn(width=110, help=data.words("Accounting warning signs in the company's SEC filings")))}


def _half_year(rows):
    """Half a year of candles for each of these rows. Only for those that a table shows, as every picture needs a year of prices."""
    return pd.Series(_charts(rows.index), dtype=object), st.column_config.ImageColumn(width=175)


def _drawn(extra, rows):
    """extra with the columns that are made for the rows of a table."""
    return {title: column(rows) if callable(column) else column for title, column in (extra or {}).items()}


CHART, FLAGS = "Past 6 Months", "Red Flags"
EARLY = (FLAGS,)  # stands right after the price, so that a phone shows it too


def _charts(tickers):
    """Half a year of weekly candles for each stock, for a column of the table."""
    return small_candles.pictures(data.load("prices"), tickers, chart_tool.UP[False], chart_tool.DOWN[False], CHART_STEP, CHART_WEEKS)


COMPARISON = re.compile(r"(.+?) (>=|<=|>|<|=) (-? ?[\d.]+)")


def plain_rule(rule):
    """One rule in words: Revenue Growth over 20% for "Revenue Growth > 20". A rule that does sums stays as it is written."""
    found = COMPARISON.fullmatch(rule)
    name = scans.NAMES.get(found[1].lower()) if found else None
    if name is None:
        return data.words(rule)
    value = float(found[3].replace(" ", ""))
    if value == 0 and name == "Red Flags" and found[2] == "=":
        return "No Red Flags"
    if value == 0 and name == "50-Day Over 200-Day Average":
        return f"50-Day Average {'above' if '>' in found[2] else 'below'} the 200-Day Average"
    if value == 0 and (average := re.fullmatch(r"Above (.+ Average)", name)):
        return f"Price {'above' if '>' in found[2] else 'below'} Its {average[1]}"
    if value == 0 and ">" in found[2] and name.endswith(" Slope"):
        return f"{name.removesuffix(' Slope')} Rising"
    unit, country = scans.FIELDS[name].unit, country_choice.current()
    if unit == scans.BILLIONS:
        amount = countries.money(value * 1e9, country) if country is countries.US else f"₹{countries.grouped(value, 0 if value == int(value) else 1, country)} crore"
        amount = amount.replace(".0", "") if re.search(r"\.0(?!\d)", amount) else amount
    else:
        amount = f"{value:g}" + {scans.PERCENT: "%", scans.TIMES: "x", scans.DAYS: " days"}.get(unit, "")
    return f"{data.words(name)} {SAID[found[2]]} {amount.replace("-", "−")}"


def plain_rules(rules):
    """The rules in words, as in grouped_rules()."""
    return [said for said, _ in grouped_rules(rules)]


def grouped_rules(rules):
    """[(words, the rules they say)], with a lowest and a highest value for the same figure as one: Forward P/E between 0 and 20."""
    said, taken = [], set()
    for rule in rules:
        if rule in taken:
            continue
        low = COMPARISON.fullmatch(rule)
        high = low and low[2] == ">" and next((other for other in rules if (found := COMPARISON.fullmatch(other)) and found[1] == low[1] and found[2] == "<"), None)
        least, most = plain_rule(rule), plain_rule(high) if high else ""
        if " over " in least and " under " in most:
            taken.add(high)
            said.append((f"{least.replace(' over ', ' between ')} and {most.split(' under ')[-1]}", [rule, high]))
        else:
            said.append((least, [rule]))
    return said


ONE_DAY = "One day says little about a list."
ODDS = "Similar Fell 30%"
ODDS_ABOUT = "Of the S&P 500 stocks whose prices swung about as much, how many fell 30% or more within 12 months since 2012. It says nothing certain about this stock"


def _joined(table, found, key):
    """How many stocks came to a list since about a week ago, in words. Empty when none did."""
    change = data.list_change(key, found.index, table.index)
    return f"{len(change.joined):,} new since {change.since:%b} {change.since.day}" if change and len(change.joined) else ""


def _draw_alike(table, found):
    """What the stocks of a list are like: the one in the middle against all stocks, and the sectors they come from."""
    if len(found) < FEWEST:
        return
    rows = ""
    for name in LIKE:
        here, everywhere = (scans.in_units(stocks, name).median() for stocks in (found, table))
        if pd.notna(here) and pd.notna(everywhere):
            write = data._writer(name)
            rows += f'<tr><th scope="row">{html.escape(data.words(name))}<small>{html.escape(IN_WORDS[name])}</small></th><td><b>{write(here)}</b></td><td>{write(everywhere)}</td></tr>'
    sectors = found["sector"].value_counts()
    bars = "".join(f'<div><span>{html.escape(name)}</span><i style="width: {count / sectors.iloc[0]:.0%}"></i><b>{count:,}</b></div>' for name, count in sectors.head(MOST_SECTORS).items())
    rest = f'<p>{sectors.iloc[MOST_SECTORS:].sum():,} more in {len(sectors) - MOST_SECTORS} other {"sector" if len(sectors) - MOST_SECTORS == 1 else "sectors"}.</p>' if len(sectors) > MOST_SECTORS else ""
    st.html(
        f'<div class="sc-alike"><section><h3>The Typical Stock</h3><table><thead><tr><th></th><th scope="col">This List</th><th scope="col">All {len(table):,}</th></tr></thead><tbody>{rows}</tbody></table>'
        f'<p>Typical is the one in the middle: half of the stocks have more, half have less.</p></section><section><h3>Sectors on This List</h3><div class="sc-sectors">{bars}</div>{rest}</section></div>'
    )


def _download(shown, name, place):
    place.download_button(
        "Download", shown.drop(columns=CHART, errors="ignore").to_csv(index=False).encode("utf-8-sig"), f"bullarrow-{name}.csv", "text/csv",
        icon=":material/download:", key=f"export_{name}", type="primary",
    )


def _open_more(key):
    if st.session_state[f"{key}_more"]:
        st.session_state[key] = st.session_state[f"{key}_more"]
    st.session_state[f"{key}_more"] = None


def choose_columns(columns, sort, key="sc_columns", more=False, own=None, overview=True):
    """Tabs with other sets of columns. The one the list is sorted by always stays in view. With more, a menu beside them holds those that a narrow screen has no room for.
    own are a page's own tabs in their order, in place of library.COLUMN_SETS: columns, or what draws the tab."""
    known = data.metrics()
    sets = {title: names for title, names in (own or library.COLUMN_SETS).items() if callable(names) or sum(name in known for name in names) >= min(3, len(names))}
    options = [*([library.OVERVIEW] if overview else []), *sets]
    if st.session_state.get(key) not in options:  # nothing chosen yet, or a set that the other country lacks
        st.session_state[key] = options[0]
    if more:
        shown = options if own else sorted(options, key=lambda name: name not in IN_VIEW)
        with st.container(horizontal=True, vertical_alignment="center", key="sc_sets"):
            chosen = st.segmented_control("Columns", shown, key=key, required=True, format_func=data.words, label_visibility="collapsed")
            st.selectbox("More Columns", [name for name in options if name not in ALWAYS], index=None, placeholder="More", key=f"{key}_more", format_func=data.words, on_change=_open_more, args=(key,), label_visibility="collapsed")
    else:
        chosen = st.segmented_control("Columns", options, key=key, required=True, format_func=data.words, label_visibility="collapsed")
    if chosen == library.OVERVIEW or callable(sets[chosen]):
        return chosen, list(columns)
    names = [name for name in sets[chosen] if name in known]
    return chosen, names + [name for name in [sort] if name in scans.FIELDS and name not in names]


def _closes(prices, tickers):
    """{ticker: [newest close, that day's change, the day]} for the chart's list of stocks."""
    if len(prices) < 2:
        return {}
    last = prices[tickers].iloc[-2:]
    return {ticker: [round(float(now), 4), round(float(now / before - 1), 6), f"{last.index[-1]:%Y-%m-%d}"] for ticker, before, now in zip(tickers, *last.to_numpy()) if before > 0 and now > 0}


@st.fragment
def draw_chart(found, prices, name, colors):
    """The chart of the Charts page below a list, for one stock of it with arrows to the others. It is light, as the page around it."""
    key = f"chart_in_{name}"
    listed = {ticker: company for ticker, company in found["company"].items() if ticker in prices}
    tickers = list(listed)[:MOST_IN_CHART]
    if not tickers:
        return
    blocks.heading("list-chart", "Chart of Each Stock")
    at = tickers.index(st.session_state[key]) if st.session_state.get(key) in tickers else 0
    with st.container(border=True, key=f"list_chart_{name}"):
        for ticker in tickers[at:] + tickers[:at]:  # past the few without a price file
            if site_chart.stock(
                ticker, colors, f"{key}_tool", change=lambda picked: st.session_state.update({key: picked}), choices={"This List": {ticker: listed[ticker] for ticker in tickers}}, search=False, turn=True, desk=True, quotes=_closes(prices, tickers[:QUOTED]),
            ):
                return


def draw_results(table, found, columns, sort, ascending, unknown, name, ratio=None, reasons_first=False):
    if found.empty:
        _say("No stocks match right now.", "Loosen a rule to see some.")
        return
    with blocks.block("stocks", "The Stocks That Fit", "Press a ticker or a name to open that stock's page."):
        order = None if ratio is None or sort in scans.FIELDS else ratio
        draw_found(table, found, columns, sort, ascending, name, order, unknown,
                   extra=_flags(found.index) | {CHART: _half_year} | ({} if ratio is None else {"Your Ratio": (ratio, "%,.3f")}), reasons_first=reasons_first, own=name == "custom")


def _is_huge(rows, columns):
    return any((scans.in_units(rows, name) >= HUGE).any() for name in columns if "Growth" in name)


def _say_why_huge(rows, columns):
    """What a growth of hundreds of percent usually comes from, below a table that shows one."""
    if _is_huge(rows, columns):
        st.caption(HUGE_GROWTH)


def draw_own(rows, name, draw_overview, prices, own=None, place=None):
    """The same filters and tabs over a visitor's own list, in its own order.

    rows is like the scan table. draw_overview gets the tickers that are left and draws the first tab, and None leaves that tab out. The
    other tabs leave out what has no figures for them, and say so. own are the tabs, from a title to its columns or to what
    draws it, in place of the usual ones. place is where the Filter button goes, instead of the corner of the block.
    """
    found, opened = rows, f"sc_filter_open_{name}"
    if rows["sector"].notna().sum() > 1 and st.session_state.get(opened):
        with st.container(horizontal=True, gap="small", key=f"sc-filters-{name}"):
            found = narrow(rows, name)
    key, last = f"sc_columns_{name}", f"sc_last_columns_{name}"
    # Streamlit forgets the tab while another page is open, and people come back here after each stock they look at
    st.session_state.setdefault(key, st.session_state.get(last, library.OVERVIEW))
    chosen, columns = choose_columns((), None, key, more=bool(own), own=own, overview=draw_overview is not None)
    st.session_state[last] = chosen
    if rows["sector"].notna().sum() >= (LONG if place else 2) and not st.session_state.get(opened):
        with place or st.container(key=f"sc_open_{name}"):  # a short list rarely needs one, so the filters wait behind a button
            st.button("Filter", icon=":material/tune:", key=f"sc_filter_{name}", on_click=lambda: st.session_state.update({opened: True}))
    if found.empty:
        _say("Nothing on your list fits these filters.", "Clear one to see more.")
        return
    if len(found) < len(rows):
        st.caption(f"Showing {len(found)} of {len(rows)}.")
    if chosen == library.OVERVIEW:
        draw_overview(list(found.index))
    elif own and callable(own[chosen]):
        own[chosen](list(found.index))
    else:
        known = pd.concat([scans.in_units(found, column) for column in columns], axis=1).notna().any(axis=1)
        shown, absent = found[known], list(found.index[~known])
        if shown.empty:
            _say("We have no figures of this kind for these.", "They describe companies, so funds and custom holdings have none.")
        else:
            data.stock_table(shown, columns, f"own_{name}_{chosen}", rows=ROWS if tables.on_phone() else OWN_ROWS)
            _say_why_huge(shown, columns)
            if absent:
                st.caption(f"Not in this tab, because we have no such figures: {', '.join(map(countries.short, absent))}.".replace("$", "\\$"))
            blocks.metric_words(columns, "What the Columns Mean")
    if own and (chosen == library.OVERVIEW or callable(own[chosen])):
        return  # these have charts of their own
    charts = f"sc_chart_open_{name}"
    if st.session_state.get(charts):
        draw_chart(found, prices, name, look.colors(False))
    elif any(ticker in prices for ticker in found.index):
        st.button("Show a Chart of Each Stock", icon=":material/candlestick_chart:", key=f"sc_chart_{name}", on_click=lambda: st.session_state.update({charts: True}))


def draw_found(table, found, columns, sort, ascending, name, order=None, unknown=0, extra=None, lead=None, words=(), reasons_first=False, joined="", caution="", own=False, counted=False, later=False):
    """Filters, sets of columns, the stocks with a download, and a chart below them. Strategies uses it too, so both pages work the same.

    order holds a value for each stock to sort by when sort isn't a metric. lead and extra add columns of their own, as
    in tool_data.stock_table, with extra only in the overview. words explains them.
    reasons_first puts what the list is sorted by next to the names, so that a phone shows it without a swipe, and says that order. joined and caution are what the page says about the list. own keeps the columns as the visitor chose them. counted is for a page that has said how many there are. later leaves the chart behind a button.
    """
    chart = (lambda stocks, prices, name, _: _offer_charts(stocks, name)) if later else draw_chart
    listed = len(found)
    columns = [name for name in columns if name not in FIRST_COLUMNS]
    price, day, size = FIRST_COLUMNS
    chosen, columns = choose_columns([sort, price, day, *[name for name in columns if name != sort][:ABOUT_LIST - 1], size] if reasons_first and not own else [*FIRST_COLUMNS, *columns], sort, more=True)
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key=f"sc_count_{name}"):
        said = st.container()
        with st.container(horizontal=True, gap=None, width="content", key="sc_tools"):
            found = narrow_behind_button(found, name)
            download = st.container(width="content")  # it holds what the table below shows
    if found.empty:
        _say("No stocks are left after the filters.", "Clear one to see some.")
        return
    found = found.assign(_order=scans.in_units(found, sort) if order is None else order.reindex(found.index))
    found = found.sort_values(["_order", "marketCap"], ascending=[ascending, False], na_position="last")
    prices = data.load("prices")
    if reasons_first:  # the odds stand among the key numbers, so that the overview stays easy to read
        extra = {title: column for title, column in (extra or {}).items() if chosen == library.OVERVIEW and title != ODDS or chosen == library.KEY_NUMBERS and title == ODDS}
    elif chosen != library.OVERVIEW and (lead is not None or chosen == library.KEY_NUMBERS):
        extra = None
    ordered = f"{'Lowest' if ascending else 'Highest'} {data.words(sort)} first."
    count = f"**{len(found):,} of {len(table):,} stocks**, with prices through {_day(prices.index.max())}"
    if reasons_first:
        count = ordered if own else (f"**{len(found):,} {'stock' if len(found) == 1 else 'stocks'}** with your filter, {listed:,} without. " if len(found) < listed else f"**{listed:,} {'stock' if listed == 1 else 'stocks'}**{', ' + joined if joined else ''}. " if not counted else f"{joined[:1].upper()}{joined[1:]}. " if joined else "") + ordered

    about = data.words(blocks.explain(sort)).partition(". ")[0] if counted and len(found) == listed else ""
    if about:
        said.html(f'<p class="sc-note"><b>{html.escape(count)}</b><span class="sc-sorted"> {html.escape(data.words(sort))}: {html.escape(about)}.</span></p>')
    else:
        said.markdown(count)

    def explain(rows):
        """One note, and one part to open that has all the rest."""
        note = f"<b>Keep in Mind:</b> {html.escape(caution)} " if caution else ""
        signs = (extra or {}).get(FLAGS)
        if signs is not None and signs[0].reindex(rows.index).astype(str).str.contains("Serious").any():
            note += '<span class="sc-serious"><b>Serious</b> is a warning sign in ' + data.words("the company's SEC filings") + ".</span> "
        if reasons_first:  # elsewhere the line above the table has the date
            note += f"<span>Prices of {_day(prices.index.max())}.</span>"
        if note:
            st.html(f'<p class="sc-note">{note}</p>')
        more = [("Very High Growth", HUGE_GROWTH)] if _is_huge(rows, columns) else []
        if unknown:
            more.append(("Stocks Left Out", f"{unknown:,} {'stock' if unknown == 1 else 'stocks'} couldn't be fully checked because a number is missing, and that can keep a stock off the list."))
        data.explain([*columns, *(name for name in LIKE if reasons_first and name not in columns)], "What These Words Mean", [*words, *more])

    def everything():
        shown = data.stock_table(found, columns, f"scan_table_{name}_{chosen}", lead=lead, rows=ROWS, extra=_drawn(extra, found), early=EARLY, after=FIRST_COLUMNS[0])
        explain(found)
        with download:
            (members.only if len(found) > OPEN_ROWS else lambda _, draw: draw())("download", lambda: _download(shown, name, st))
        chart(found, prices, name, look.colors(False))

    def first():
        data.stock_table(found.head(OPEN_ROWS), columns, f"scan_first_{name}_{chosen}", lead=lead, rows=OPEN_ROWS, extra=_drawn(extra, found.head(OPEN_ROWS)), early=EARLY, after=FIRST_COLUMNS[0])
        explain(found.head(OPEN_ROWS))

    if len(found) > OPEN_ROWS:
        members.part("stocks", f"See All {len(found):,} Stocks", f"These are the first {OPEN_ROWS}. An account shows the whole list, with a download and the chart of every stock in it.", everything, first,
                     after=lambda: chart(found.head(OPEN_ROWS), prices, f"{name}_first", look.colors(False)))
    else:
        everything()


# ---------------------------------------------------------------- writing your own


def _parts():
    """The rules of the list that is being written, one by one. Empty while its text can't be read."""
    try:
        return scans.split_rules(st.session_state.get("scan_query", "")) if st.session_state.get("scan_query", "").strip() else []
    except scans.QueryError:
        return []


def _add_rule():
    state = st.session_state
    rule = f"{state['rule_metric']} {state['rule_sign']} {state['rule_value']:g}"
    text = state.get("scan_query", "").strip()
    state["scan_query"] = f"{text} AND {rule}" if text else rule


def _change_rules(add=(), drop=()):
    state, parts = st.session_state, _parts()
    text = state.get("scan_query", "").strip()
    if add and text and not parts:  # it can't be read yet, so nothing of it is lost
        state["scan_query"] = f"{text} AND {' AND '.join(add)}"
    else:
        state["scan_query"] = " AND ".join([*(part for part in parts if part not in drop), *(part for part in add if part not in parts)])


def _money():
    return "$" if country_choice.current() is countries.US else "₹"


def _topics():
    """{metric: (name, {choice: its rules})} of what can be set with one choice, for what the visitor's country has figures for."""
    sizes, known = TOPIC_SIZES[country_choice.current().code], set(data.metrics())
    out = {}
    for metric, (name, choices) in TOPICS.items():
        if metric in known:
            rules = [(words, scans.split_rules(text.format(**sizes))) for text, words in choices.items()]
            out[metric] = name.format(money=_money()), {words.format(money=_money()) if words else _amount(own): own for words, own in rules}
    return out


def _amount(rules):
    """What rules on one metric ask of it, such as Over 10%, without the metric's name."""
    said = []
    for rule in rules:
        words, metric = plain_rule(rule), data.words(COMPARISON.fullmatch(rule)[1])
        words = words.removeprefix(metric).strip()
        said.append(words[:1].upper() + words[1:])
    return ", ".join(said)


def _about(metric, parts):
    """The rules on this metric among the visitor's."""
    return [part for part in parts if (found := COMPARISON.fullmatch(part)) and scans.NAMES.get(found[1].lower()) == metric]


def _set_topic(metric, name):
    _, choices = _topics()[metric]
    picked = st.session_state[f"sc_set_{name}"]
    if picked == ANY or picked in choices:  # else it is the visitor's own amount, which stays
        _change_rules(drop=_about(metric, _parts()), add=choices.get(picked, ()))


def _draw_topics(topics, parts, table):
    """One choice for each figure. Beside each answer stands how many stocks would fit with it and all other rules."""
    for metric, (title, choices) in topics.items():
        own, name = _about(metric, parts), re.sub(r"\W+", "_", metric.lower())
        others = [part for part in parts if part not in own]
        counts = {words: len(_in_filters(scans.run_query(table, " AND ".join([*others, *rules]))[0], "custom")[0]) for words, rules in choices.items()}
        chosen = next((words for words, rules in choices.items() if set(rules) == set(own)), _amount(own)) if own else ANY
        st.session_state[f"sc_set_{name}"] = chosen  # the rules are kept as text, and each choice follows from it
        with st.container(key=f"sc_topic_{'on' if own else 'off'}_{name}"):
            st.selectbox(data.words(title), [ANY, *choices, *([chosen] if own and chosen not in choices else [])], key=f"sc_set_{name}", help=f"{data.words(metric)}: {data.words(scans.FIELDS[metric].about)}", on_change=_set_topic, args=(metric, name),
                         format_func=lambda words, counts=counts, chosen=chosen: f"{words} ({counts[words]:,})" if words in counts and words != chosen else words)


def _read_words(table, country, known):
    """Puts what a visitor wrote into rules and filters. Nothing changes where no part of it is understood."""
    state = st.session_state
    text = state.get("sc_words", "").strip()
    if not text or text == state.get("sc_words_read"):
        return
    state["sc_words_read"] = text
    read = plain_words.understand(text, country, known, table["industry"].dropna().unique(), LARGE[country][0])
    found = read.rules or read.sectors or read.industries or read.index
    if read.sectors and read.industries and not table["sector"].isin(read.sectors)[table["industry"].isin(read.industries)].any():  # tech companies or banks
        read = read._replace(sectors=[], unknown=[*read.unknown, *read.sectors])
    if found:
        state["scan_query"] = " AND ".join(read.rules)
        state["sc_sector_custom"], state["sc_industry_custom"], state["sc_index_custom"] = read.sectors, read.industries, read.index
    state["sc_words_said"] = _said(read, found)


def _said(read, found):
    """One line on what was left out of the visitor's words. None where everything became a rule."""
    quoted = lambda words: ", ".join(f"“{one}”" for one in words)
    lines = []
    if read.missing:
        lines.append(f"There are no figures here for {quoted(read.missing)}.")
    if unknown := [one for one in read.unknown if one != "or"]:
        lines.append(f"Left out, because this page doesn't know it: {quoted(unknown)}." if found else f"This page doesn't know {quoted(unknown)}. Try words such as profitable, little debt, growing sales or pays a dividend.")
    if "or" in read.unknown:
        lines.append("“Or” isn't possible here. A stock has to fit every rule.")
    return " ".join(lines) or None


def _in_filters(found, name):
    """The stocks that the filters on kind of company keep, and what those filters are."""
    keep, chosen = pd.Series(True, index=found.index), []
    for column, key in (("sector", f"sc_sector_{name}"), ("industry", f"sc_industry_{name}")):
        if picked := st.session_state.get(key):
            keep &= found[column].isin(picked)
            chosen += picked
    if picked := st.session_state.get(f"sc_index_{name}"):
        keep &= found["indexes"].fillna("").map(lambda text: picked in text.split("; "))
        chosen.append(picked)
    return found[keep], chosen


def _kinds(table):
    """The filters on kind of company as rules: (words, what a stock has, which stocks pass), for why_not_view."""
    out = []
    for column, name in (("sector", "Sector"), ("industry", "Industry")):
        if picked := st.session_state.get(f"sc_{column}_custom"):
            out.append((f"{name} is {' or '.join(picked)}", table[column].fillna("No figure"), table[column].isin(picked)))
    if picked := st.session_state.get("sc_index_custom"):
        listed = table["indexes"].fillna("")
        out.append((f"In the {picked}", listed.replace("", "In none of the indexes"), listed.map(lambda text: picked in text.split("; "))))
    return out


def _few(kinds):
    return ", ".join(kinds) if len(kinds) < 4 else f"{len(kinds)} Industries"


def _any_kind():
    for part, nothing in (("sector", []), ("industry", []), ("index", None)):
        st.session_state[f"sc_{part}_custom"] = nothing


def _start_over():
    st.session_state["scan_query"], st.session_state["sc_words"], st.session_state["sc_words_read"], st.session_state["sc_words_said"] = "", "", "", None
    _any_kind()


def start_columns():
    """What Professional shows of a visitor's own rules at first."""
    st.session_state.update(scan_columns=["Market Cap", "Forward P/E", "Return on Equity", "Revenue Growth"], scan_sort="Market Cap", scan_ascending=False, scan_ratio="")


def draw_builder(table, saved):
    _draw_head(OWN)
    state, known = st.session_state, data.metrics()
    if "scan_query" not in state:
        state["scan_query"] = scans.with_names(st.query_params.get("q", STARTER)[:scans.MAX_LENGTH])
        start_columns()
    query, answer, problem = state["scan_query"].strip(), None, None
    try:
        answer = scans.run_query(table, query) if query else (table, None, 0)
    except scans.QueryError as error:
        problem = error
    with st.container(key="sc_build"):
        with blocks.block("own"):
            _draw_rules(table, known)
        with st.container(key="sc_fits"):
            _draw_fitting(table, saved, answer, problem)


def _start_from(query):
    _start_over()
    st.session_state["scan_query"] = query


def _draw_starts(table, parts):
    """A few ideas, each with how many stocks fit it now. A press writes its rules, which can then be changed."""
    sizes = TOPIC_SIZES[country_choice.current().code]
    st.html('<p class="sc-label sc-starts-title">Or Start from an Idea</p>')
    with st.container(key="sc_starts", horizontal=True):
        for number, (name, text) in enumerate(STARTS.items()):
            query = text.format(**sizes)
            with st.container(key=f"sc_start_{'on' if set(parts) == set(scans.split_rules(query)) else 'off'}_{number}", width="content"):
                st.button(f"{name} ({len(scans.run_query(table, query)[0]):,})", key=f"sc_start_{number}", on_click=_start_from, args=(query,))


def _draw_rules(table, known):
    """What the stocks have to fit: a visitor's own words, one choice for each of the usual figures, and any other rule."""
    state, parts, topics = st.session_state, _parts(), _topics()
    others = [part for part in parts if not any(part in _about(metric, parts) for metric in topics)]
    _, kinds = _in_filters(table, "custom")
    with st.container(key="sc_own_head", horizontal=True, vertical_alignment="center"):
        blocks.heading("own_title", "Your Rules", ('<span class="sc-example">An example to start from.</span>' if set(parts) == set(scans.split_rules(STARTER)) else ""))
        if parts or kinds:
            st.button("Clear All", key="sc_clear", type="tertiary", on_click=_start_over)
    with st.container(key="sc_words_row", horizontal=True, vertical_alignment="bottom"):
        read = {"on_change": _read_words, "args": (table, country_choice.current().code, set(known))}
        st.text_input("Say It in Your Own Words", key="sc_words", placeholder="Cheap with a dividend", label_visibility="collapsed", max_chars=plain_words.LONGEST, **read)
        st.button("Find", key="sc_words_go", type="primary", on_click=read["on_change"], args=read["args"])
    if state.get("sc_words_said"):
        st.html(f'<p class="sc-unknown" role="status">{html.escape(state["sc_words_said"])}</p>')
    _draw_starts(table, parts)
    first = dict(list(topics.items())[:FIRST_TOPICS])
    with st.container(key="sc_topics"):
        _draw_topics(first, parts, table)
        st.html('<p class="sc-beside">In brackets: how many stocks would fit.</p>')
        # A phone keeps the choices behind this, so that the stocks are close. page.js leaves it open after a press
        st.html(f'<details class="sc-rest"{"" if parts else " open"}><summary>Change These Rules</summary></details>')
    if others or kinds:
        with st.container(horizontal=True, key="sc_rules"):
            if kinds:
                st.button(f"Only {_few(kinds)} ✕", key="sc_kinds", on_click=_any_kind, help="Press to see every kind of company")
            for number, part in enumerate(others):
                st.button(f"{plain_rule(part)} ✕".replace("$", "\\$"), key=f"sc_rule_{number}", on_click=_change_rules, kwargs={"drop": [part]}, help="Press to remove this rule")
    with st.expander("More Rules"):
        with st.container(key="sc_topics_more"):
            _draw_topics({metric: topic for metric, topic in topics.items() if metric not in first}, parts, table)
        query = state["scan_query"].strip()
        data.link_to("Screener", f"All {len(known)} Measures in Professional", view="pro", **({"q": query} if query else {}))


def _tightest(table, parts):
    """One line on the rule that leaves out the most stocks: (its words, how many would fit without it). None where no rule can go alone."""
    groups, metrics = [], dict.fromkeys(found[1] for part in parts if (found := COMPARISON.fullmatch(part)))
    for metric in metrics:
        groups.append([part for part in parts if (found := COMPARISON.fullmatch(part)) and found[1] == metric])
    if len(groups) < 2:
        return None
    left = {}
    for number, own in enumerate(groups):
        found, _, _ = scans.run_query(table, " AND ".join(part for part in parts if part not in own))
        left[number] = len(_in_filters(found, "custom")[0])
    most = max(left, key=left.get)
    return _as_chosen(", ".join(plain_rules(groups[most])), groups[most]), left[most]


def _draw_fitting(table, saved, answer, problem):
    state, parts = st.session_state, _parts()
    query = state["scan_query"].strip()
    if not query and not any(state.get(f"sc_{part}_custom") for part in ("sector", "industry", "index")):
        if "q" in st.query_params:
            del st.query_params["q"]
        with blocks.block("stocks", f"All {len(table):,} Stocks Fit"):
            _say("No rule is set yet.", "Choose one under Your Rules, or write what you want, and the stocks that fit appear here.")
        return
    try:
        if problem:
            raise problem
        found, _, unknown = answer
    except scans.QueryError as error:
        st.warning(str(error).replace("$", "\\$"), icon=":material/edit:")
        return
    if query:
        st.query_params["q"] = state["scan_query"]
    elif "q" in st.query_params:
        del st.query_params["q"]
    fit = len(_in_filters(found, "custom")[0])
    tightest = _tightest(table, parts)
    note = ""
    if tightest and tightest[1] > fit:
        note += f' <span class="sc-loosen">{tightest[1]:,} without your rule on {html.escape(tightest[0].partition(":")[0])}.</span>'
    if parts:  # a phone keeps the choices closed, so it says them here
        note += f' <span class="sc-now">{html.escape(". ".join(_as_chosen(words, rules) for words, rules in grouped_rules(parts)))}.</span>'
    with blocks.block("stocks"):
        with st.container(key="sc_fit_head", horizontal=True, vertical_alignment="top"):
            blocks.heading("stocks_title", f"{fit:,} {'Stock Fits' if fit == 1 else 'Stocks Fit'}", note)
            if query:  # only a kind of company isn't a rule to keep
                with st.popover("Save", icon=":material/bookmark:", key="sc_keep"):
                    _draw_save_named(saved, state["scan_query"])
        of_kind, kinds = _in_filters(table, "custom")
        sieve = _tests(table, query, (f"Only {_few(kinds)}", of_kind) if kinds else None)
        kept, used = _in_filters(found, "custom")[0], scans.metrics_in(query) if query else []
        pair = [name for name in used if name != "Market Cap"][:2]
        pair += [name for name in ("Revenue Growth", "Forward P/E") if name not in pair][:2 - len(pair)]
        if kept.empty:
            _say("No stocks match right now.", "Loosen a rule to see some.")
        else:
            _draw_board(table, kept, pair, "custom", sieve, unknown, used, [], {"q": query} if query else {})
        with st.container(key="sc_after"):
            why_not_view.draw(table, query, plain_rule, _kinds(table))
            if not kept.empty:
                _explain_board(kept, pair, used, unknown)


def _draw_save_named(saved, query):
    mine = next((item for item in saved if item.get("q") == scans.with_names(query)), None)
    if mine:
        st.markdown(f"Saved as **{mine['name']}**. It stands on top of Ready-Made Lists.".replace("$", "\\$"))
        st.button("Remove", on_click=_forget, args=(saved, mine), key="sc_forget")
    else:
        st.text_input("Name of the List", key="sc_save_name", placeholder="My List", max_chars=LONGEST_NAME)
        st.button("Save This List", type="primary", on_click=_save_named, args=(saved, query), width="stretch", key="sc_save_own")
        st.caption("It stays in this browser. To share it, copy this page's address, which holds your rules.")


# ---------------------------------------------------------------- stocks on the most lists


def _signs():
    """{what lists look for: their keys}, in the order of SIGNS and without the empty ones."""
    named = {group for groups in SIGNS.values() for group in groups or ()}
    fits = {sign: [key for key, scan in data.screens().items() if (scan.group in groups if groups else scan.group not in named)] for sign, groups in SIGNS.items()}
    return {sign: keys for sign, keys in fits.items() if keys}


def _choose_view(grid):
    """The same stocks as a list with the names of their lists, or as a grid with a column for each list."""
    with st.container(key="sc_as", horizontal=True):
        for name, params, is_open in (("List", {"view": "match"}, not grid), ("Grid", {"view": "match", "as": "grid"}, grid)):
            with st.container(key=f"sc_as_{'on' if is_open else 'off'}", width="content"):
                data.link_to("Screener", name, **params)


def draw_match(table, matches):
    _draw_head(MOST)
    grid = st.query_params.get("as") == "grid"
    signs, names = _signs(), {key: scan.name for key, scan in data.screens().items()}
    good = [key for sign, keys in signs.items() if sign != "Warnings" for key in keys]
    ranked = scans.best_matches(matches)
    ranked = ranked.assign(kinds=sum(matches.loc[ranked.index, keys].any(axis=1).astype(int) for sign, keys in signs.items() if sign != "Warnings"), size=table["marketCap"].reindex(ranked.index))
    top = ranked.sort_values(["scans", "kinds", "warnings", "size"], ascending=[False, False, True, False]).head(MOST_RANKED)
    rows = table.loc[top.index]
    with blocks.block("stocks"):
        with st.container(key="sc_most_head", horizontal=True, vertical_alignment="center"):
            least = int(top["scans"].iloc[min(ROWS, len(top)) - 1])
            blocks.heading("most_title", f"{int((ranked['scans'] >= least).sum()):,} of {len(table):,} Stocks Are on {least} or More Lists", "A high count isn't a recommendation.")
            _choose_view(grid)
            ticker = st.selectbox(
                "Look Up a Stock", sorted(table.index), index=None, key="match_ticker", placeholder="Check any stock",
                format_func=data.name_of(), label_visibility="collapsed",
            )
        if ticker:
            _draw_check(ticker, table.at[ticker, "company"], matches, signs)
        on = {sign: pd.Series({one: ", ".join(names[key] for key in keys if matches.at[one, key]) for one in top.index}, dtype=object) for sign, keys in signs.items()}
        values, _ = data.metric_columns(rows, ["Price", "1-Day Return"])
        shown = pd.DataFrame({"Ticker": rows["ticker"].to_numpy(), "Company": rows["company"].to_numpy(), "Lists": top["scans"].to_numpy(), **values, **{sign: texts.to_numpy() for sign, texts in on.items()}})  # for the download
        st.html(_grid_html(table, matches, rows, top, signs, names, good) if grid else _most_html(table, matches, rows, top, signs, names, good))
        with st.container(key="sc_most_foot", horizontal=True, vertical_alignment="center"):
            st.html(f'<p class="sc-note">Similar lists find the same stocks. At the same count, more kinds of lists come first. <span>Prices of {_day(data.load("prices").index.max())}.</span></p>')
            _download(shown, "scan-match", st)
        _offer_charts(rows, "match")


def _was(table, matches, top, good):
    """({ticker: good lists about a week ago} or None, that day in words)"""
    changes = [data.list_change(key, matches.index[matches[key]], table.index) for key in good]
    was = most_lists.counted(top["scans"].to_dict(), changes)
    return was, f"{changes[0].since:%b} {changes[0].since.day}" if was else ""


def _grid_html(table, matches, rows, top, signs, names, good):
    """A column for each list, and which lists find the same stocks."""
    was, since = _was(table, matches, top, good)
    notes, write = list_board.warnings(rows, *reversed(load_flags())), data._writer("Market Cap")
    sizes = scans.in_units(rows, "Market Cap")
    counts = {key: int(matches[key].sum()) for keys in signs.values() for key in keys}
    return most_lists.grid_html(
        [most_lists.Line(ticker, countries.short(ticker), tables.plain_name(rows.at[ticker, "company"]), int(top.at[ticker, "scans"]), was[ticker] if was else None, int(top.at[ticker, "kinds"]),
                         "n/a" if pd.isna(sizes[ticker]) else write(sizes[ticker]), notes[ticker], {key for keys in signs.values() for key in keys if matches.at[ticker, key]}) for ticker in top.index],
        {WARNING if sign == "Warnings" else sign: [(key, names[key], counts[key]) for key in keys] for sign, keys in signs.items()}, WARNING, since, most_lists.overlaps(matches[good], names))


def _most_html(table, matches, rows, top, signs, names, good):
    was, since = _was(table, matches, top, good)
    notes = list_board.warnings(rows, *reversed(load_flags()))
    charts, prices, moves = _charts(rows.index), scans.in_units(rows, "Price"), scans.in_units(rows, "1-Day Return")
    write, kinds = data._writer("Price"), {key: SAID_SHORT.get(sign, sign) if sign != "Other Signs" else OTHERS_SAID.get(data.screens()[key].group, "") for sign, keys in signs.items() for key in keys}
    on = lambda ticker, keys: [(key, names[key], kinds[key]) for key in keys if matches.at[ticker, key]]
    return most_lists.board_html([most_lists.Stock(
        ticker, countries.short(ticker), tables.plain_name(rows.at[ticker, "company"]), "n/a" if pd.isna(prices[ticker]) else write(prices[ticker]), None if pd.isna(moves[ticker]) else float(moves[ticker]),
        on(ticker, good), on(ticker, signs.get("Warnings", ())), was[ticker] if was else None, charts.get(ticker), notes[ticker],
    ) for ticker in top.index], since, ROWS)


def _draw_check(ticker, company, matches, signs):
    """Every list, by what it looks for, and whether this stock is on it."""
    screens, on = data.screens(), lambda key: ticker in matches.index and bool(matches.at[ticker, key])
    good = [key for sign, keys in signs.items() if sign != "Warnings" for key in keys]
    count, bad = sum(on(key) for key in good), sum(on(key) for key in signs.get("Warnings", ()))
    said = f"{html.escape(tables.plain_name(company))} Is on {count} of {len(good)} Lists" + (f" and on {bad} {'Warning' if bad == 1 else 'Warnings'}" if bad else "")
    columns = "".join(
        f'<div class="{"bad" if sign == "Warnings" else "good"}"><h4>{sign}</h4><ul>' + "".join(
            f'<li class="{"on" if on(key) else "off"}" title="{html.escape(data.words(screens[key].about), quote=True)}"><i aria-hidden="true">{("!" if sign == "Warnings" else "✓") if on(key) else "–"}</i>'
            f'<span><span class="sc-hear">{"On" if on(key) else "Not on"} </span>{html.escape(screens[key].name)}</span></li>' for key in keys) + "</ul></div>"
        for sign, keys in signs.items())
    st.html(f'<section class="sc-check"><h3>{said}</h3><div>{columns}</div></section>')


def draw_stock_scans(ticker, matches):
    """The lists one stock is on, for its own page: what speaks for it, and what to worry about."""
    screens = data.screens()
    keys = [key for key in screens if ticker in matches.index and matches.at[ticker, key]]
    good, bad = ([key for key in keys if screens[key].warning is warning] for warning in (False, True))
    left, right = st.columns(2, gap="large")
    for column, title, chosen, empty in (
        (left, "What Speaks for It", good, "It isn't on any of the positive lists right now."),
        (right, "What to Worry About", bad, "It isn't on any of the warning lists. That doesn't make it safe."),
    ):
        with column:
            st.markdown(f"**{title}**")
            if not chosen:
                st.caption(empty)
            for key in chosen:
                scan = screens[key]
                st.markdown(f"[{scan.name}](/screener?scan={key}): {scan.about}".replace("$", "\\$"))


# ---------------------------------------------------------------- the page


def draw_scans(colors):
    draw_style(colors)
    basket_view.draw_style(colors)
    address, saved = st.query_params, _saved()
    wide = address.get("view") == "pro"
    table, matches = in_scope(data.scan_table(), wide), in_scope(data.scan_matches(), wide)
    if wide:
        screener_pro.draw(table, matches, saved)
    elif "beat" in address:
        draw_beat(table)
    elif "q" in address or address.get("view") == "build":
        draw_builder(table, saved)
    elif address.get("view") == "match":
        draw_match(table, matches)
    else:
        draw_list(table, matches, saved, colors)


def draw_scans_method():
    owners = """- **Institutional Owners** are the ten largest per stock, from quarterly filings that arrive weeks late. They include
  index funds, which buy whatever is in their index.
""" if country_choice.current().filings else ""
    with st.expander("How the Ready-Made Screens Work"):
        st.markdown(data.words(
            f"""
{owners}- **Which stocks fit, and in which order, goes by the last closing prices.** On bullarrow.com the prices and today's changes that you
  see in a table move with the market while it is open.
- **Every screen is a list of rules** you can read and change. Nothing is hidden or adjusted by hand.
- **A missing number fails a rule,** because it can't be checked. That is why some large companies are absent
  from some screens.
- **Beating the Market** means a higher return than SPY between the same two closing prices, dividends included
  on both sides. Periods up to a year use daily prices. Longer ones start at the month-end nearest to 3, 5 or 10
  years ago and are averages per year, so a gap of 5 means 5 points a year.
- **How Often a Lead Repeats** is measured on back-to-back periods over the past ten years, counting a stock only when it has
  prices for both. The two shares are close to each other, so a past lead says little about the next period.
- **The stock list is today's.** Companies that failed, were bought or shrank are missing, which makes long periods
  look better than they were.
- **Volume Records and Gaps** use five years of daily trading. They describe the last trading day in the data, which
  is refreshed weekly for volume, so an opening gap can be days old by the time you read it.
- **Years Ahead of SPY** counts the last five stretches of 12 months, ending at the latest month-end.
- **Downside Capture** is the average move on days when SPY fell, divided by SPY's average move on those days, over
  the past year. Upside capture does the same for rising days.
- **Prices are daily closes adjusted for dividends,** so highs and lows can differ slightly from the
  intraday ones a broker shows.
- **Growth Over Several Years** uses twelve-month totals from SEC filings, as restated since. Acquisitions and
  spin-offs move them without the business itself changing.
- **The Piotroski Score** needs all nine tests, so companies that don't report a gross margin have none. It uses
  assets at the end of each year, where the original paper uses the start.
- **The Magic Formula Rank** adds each company's rank on operating income against company value to its rank on
  operating income against working capital plus plants and equipment.
- **Price to 10-Year Earnings** divides what the company is worth today by its average net income over the past ten years. Losses
  count too, inflation doesn't, and companies with less than ten years on file are left out. One very good or bad year weighs less than
  in the usual P/E, but a business in decline looks cheap by it.
- **ROCE** is operating income divided by equity plus debt.
- **How the screens were chosen.** There used to be 90, and most found the same stocks. These are the ones that differ most from
  each other, and a few that are well known. We also checked how the price screens did since 2013 (India: 2014). Stocks that had risen most stayed somewhat ahead of the
  average over the next year, and calm ones fell less. The check used today's companies and left out costs, so it looks better
  than real life. The screens on company figures showed no clear lead over the average stock.
            """
        ))


import screener_pro  # noqa: E402  last, as it uses this file. Not inside draw_scans(), or the browser wouldn't get it: engine.py packs what is loaded when the site is built
