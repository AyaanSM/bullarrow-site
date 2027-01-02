"""One stock's page: white blocks in one column, under a bar of links to them.

Six questions with short answers come first, then the chart and the key numbers. Then come the price, the business, its
financials, its returns, its peers, its people, and its news and reports. A computer shows every statement, and a phone one at a time. On a phone most of it shows its main figures until a press opens the rest, see stock_lines.py.

Only drawing happens here. The statements come from data/statements.parquet, and the math is in
statement_tables.py and stock_facts.py. The page has its own address (/stock?stock=AAPL), and a block
can be linked to, as in /stock?stock=AAPL#balance-sheet.
"""

import functools
import html
import io
import json
import re
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st

import answers
import blocks
import boss_pay
import boss_pay_view
import boss_years_view
import browser_store
import calls_view
import case_view
import company_news
import company_panels as panels
import company_ratios
import company_worries_view
import countries
import country_choice
import debt_due_view
import scan_engine as scans
import site_chart
import stock_brief as brief
import stock_case as case
import filed_figures
import filings_engine
import filed_history
import financials_view
import forensic_checks as forensic
import home_stories
import live_marks as live
import long_record
import long_view
import members
import money_names
import moat_checks
import one_page_report
import outlooks
import outlooks_view
import own_estimates
import ratio_view
import sales_over_time_view
import statement_tables as tables
import stock_facts as facts
import statement_sheets
import table_files
import stock_lead
import sec_letters_view
import stock_lines
import stock_overview as overview
import stock_view
import takeovers_view
import story_view
import tool_data as data
import what_next_view
import visitor_tools
import wording
from compare_view import closest_peers, same_business, show
from forensic_view import draw_stock_flags, stock_flags
from screener_engine import LISTED
from statements import LATEST, QUARTER, YEAR
from stock_view import dollars
from today_view import price_now, quote

# The tabs of the financials block, by the name an address can use, as in /stock?stock=AAPL#balance-sheet
FINANCIALS = {"long-term": "Long Term", "quarters": "Quarterly P&L", "profit-loss": "Yearly P&L", "balance-sheet": "Balance Sheet", "cash-flow": "Cash Flow", "ratios": "Ratios"}
COMPLETE = {**financials_view.ANCHORS, "ratios": "Ratios", "long-term": "Long Term"}  # the tabs of a company whose filed figures we have
SHEETS = {"quarters": "Quarters", "profit-loss": "Profit and Loss", "balance-sheet": "Balance Sheet", "cash-flow": "Cash Flow", "ratios": "Ratios"}  # what each shows
PLAIN_ROWS = {  # what a line in a statement means, where statement_tables.py has no note on it
    "Sales": "Everything customers paid or owe for the period",
    "Expenses": "The cost of making the products and running the company",
    "Interest": "Paid on borrowed money",
    "Depreciation": "Wear on buildings and equipment, counted as a cost each year",
    "Profit Before Tax": "What is left after every cost except tax",
    "Margin %": "Profit before tax as a share of revenue",
    "Tax %": "Share of the profit before tax that goes to tax",
    "Net Profit": "What is left for the owners after every cost and tax",
    "EPS in $": "Earnings per share: the net profit that belongs to one share",
    "Dividend Payout %": "Share of the net profit paid out to shareholders",
    "Equity": "What would belong to the owners if every debt were paid",
    "Other Liabilities": "Everything else the company owes, such as unpaid bills",
    "Total Assets": "Everything the company owns",
    "Fixed Assets": "Things kept for years, such as buildings, equipment and brands",
    "Other Assets": "Cash, stock to sell, money owed by customers and the rest",
    "Cash from Operating Activity": "Cash the business itself brought in",
    "Cash from Investing Activity": "Cash spent on or raised from equipment, companies and investments",
    "Cash from Financing Activity": "Cash raised from or returned to lenders and shareholders",
    "Spent on Buybacks": "Cash used to buy its own shares, so that fewer remain",
    "Paid as Dividends": "Cash paid out to shareholders",
}
QUIET_ROWS = {"Free Cash Flow", "CFO/OP %"}  # rows in gray, because they are worked out from the ones above
ON_PHONE = 3  # headlines that a phone shows before the rest
PEERS = 6  # in the peer table, and behind the competitors' figures above it
LOWEST_BOOK = 0.02  # anything lower is a mistake: Yahoo divides Berkshire's book value by its other kind of shares
ANNOUNCEMENT_DAYS = 90  # how far back the company's own filings can fill up a short list of news
CHART_HEIGHT = 440
ONE_TIME = "Much of the Profit Came from Outside the Business"  # the red flag of forensic_checks
BESIDE_CHART, LINE = 9, 31  # lines of key values that are as tall as the price chart, and the height of one
CHART_ROOM = CHART_HEIGHT + 60  # with its buttons
KEY_NUMBERS = {  # the parts of the key numbers in two columns, with names in figures(), or in BESIDE for those that only the comparison has
    "Size": ("Market Cap", "Enterprise Value", "Total Debt", "Cash and Investments"),
    "Valuation": ("P/E", "Forward P/E", "PEG", "P / Sales", "EV / Sales", "Forward EV / Sales", "EV / EBITDA", "P / Book", "Free Cash Flow Yield", "Dividend Yield"),
    "Quality and Debt": ("Operating Margin", "Net Margin", "ROE", "ROCE", "Borrowings to Equity", "Debt to Equity", "Book Value"),
    "Risk and Trading": ("Beta (5 Years)", "Volatility (1 Year)", "Short Interest", "Volume (10 Days)", "Year Low", "Year High", "Shares"),
}
BESIDE = {  # the key numbers that stand beside the stock's own past and similar companies, by their names in stock_brief.COMPARED
    "P/E": "pe", "P / Sales": "ps", "EV / EBITDA": "evEbitda", "P / Book": "pb", "Dividend Yield": "dividendYield", "Operating Margin": "operatingMargin", "Net Margin": "netMargin",
    "ROE": "roe", "ROCE": "roce", "Borrowings to Equity": "debtToEquity",
}
CALLED = {"Total Debt": "Debt, with Leases", "Debt to Equity": "Debt to Equity, with Leases"}  # Yahoo counts them in
MAY_LACK = ("ROCE", "Debt to Equity", "Book Value", "P / Sales", "Operating Margin", "Net Margin", "Borrowings to Equity", "PEG", "Free Cash Flow Yield", "Total Debt", "Cash and Investments", "Enterprise Value", "EV / Sales", "Forward EV / Sales", "EV / EBITDA", "P / Book")  # no line without a figure
SHOWN = (  # the names in scans.FIELDS of what is already among the key numbers
    "Price", "Market Cap", "P/E", "Forward P/E", "EV to EBITDA", "Price to Book", "Dividend Yield", "ROCE", "Return on Equity", "Debt to Equity", "Total Debt", "Cash",
    "Beta", "Volatility", "Short Interest", "PEG", "Free Cash Flow Yield",
)
RECORDS_BEGIN = 10  # stocks with the same first day. So many don't start trading on one day
MOST_EXTRA = 6  # ratios a visitor can add to the grid
INVESTED = 10_000  # the example amount under Historical returns
OWN_GROUPS = ("Most traded", LISTED)  # what tickers.csv says about a stock that is in no index


def _in_crores(table):
    """A statement in India's units. The files hold millions of rupees and of shares, and a crore is ten million."""
    def change(row):
        scale = 10 if row.unit in (tables.MONEY, tables.SHARES) else 1
        return row._replace(label=row.label.replace("in $", "in ₹").replace("millions", "crore"), values=[value / scale for value in row.values], parts=tuple(map(change, row.parts)))

    return table._replace(rows=[change(row) for row in table.rows])


# ---------------------------------------------------------------- data


def at_live_price(table, ticker):
    """The scan table with everything that depends on this stock's price moved to the newest quote."""
    if table.at[ticker, "priceToBook"] < LOWEST_BOOK:
        table = table.copy()
        if table.at[ticker, "priceToBook"] < 0:
            table.at[ticker, "debtToEquity"] = np.nan  # the owners have less than nothing, so nothing can be divided by it
        table.at[ticker, "priceToBook"] = np.nan
    now = quote(ticker)
    before = table.at[ticker, "price"]
    if not now or not before > 0:
        return table
    table, moved = table.copy(), now["price"] / before
    table.at[ticker, "price"] = now["price"]
    if not 1 / filed_figures.LEAP < moved < filed_figures.LEAP:  # shares were merged since, and the company is worth what it was (Werewolf Therapeutics, December 2026)
        table.loc[ticker, table.columns.intersection(filed_figures.OF_ONE_SHARE)] = np.nan
        return table
    for column in ("marketCap", "trailingPE", "forwardPE", "priceToBook", "priceToSales"):
        table.at[ticker, column] *= moved
    table.at[ticker, "enterpriseValue"] += table.at[ticker, "marketCap"] * (1 - 1 / moved)
    table.at[ticker, "dividendYield"] /= moved
    return table


# ---------------------------------------------------------------- styles and small pieces


def _style(c):
    """The layout and spacing follow Screener.in's company page. Blocks, buttons, text and colors come from look.py."""
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    st.html(f"""<style>
    .block-container:has(.co-nav) {{max-width: 1360px; padding: calc(var(--bar-full) + 24px) 48px 3rem;}}
    .block-container:has(.co-nav) > [data-testid="stVerticalBlock"] {{gap: 0;}}
    .st-key-company {{gap: 16px;}}

    /* The tabs, under the name and the price */
    /* Streamlit wraps the bar in a box of its own height, so the box has to stick. */
    [data-testid="stLayoutWrapper"]:has(> .st-key-co_bar) {{position: sticky; top: var(--bar); z-index: 90;}}
    .st-key-co_bar {{min-height: 46px; gap: 0; background: {c["surface"]}; border-bottom: 1px solid {c["line"]};}}
    .st-key-co_bar > :has(.co-nav) {{min-width: 0; flex: 1 1 0;}}
    .co-nav {{display: flex; gap: 26px; overflow-x: auto; scrollbar-width: none; margin-bottom: -1px;}}
    .co-nav a {{flex: none; padding: 11px 0 9px; font-size: var(--text); font-weight: 500; line-height: 22px; white-space: nowrap; color: {c["muted"]}; text-decoration: none; border-bottom: 3px solid transparent;}}
    .co-nav a:hover {{color: {c["ink"]};}} .co-nav a:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
    .co-nav a[aria-current] {{color: {c["ink"]}; font-weight: 700; border-color: {c["accent"]};}}
    .st-key-company [class*="st-key-group_"] {{scroll-margin-top: calc(var(--bar) + 62px);}}
    .st-key-co_bar button {{min-height: 44px; height: 44px; padding: 0 0 0 12px;}}
    .st-key-co_bar button p {{font-size: var(--text);}}

    /* Blocks */
    .st-key-company [class*="st-key-block_"] {{padding: 18px 24px; gap: 10px;}}
    .st-key-company :is(.block-anchor, .block-head) {{scroll-margin-top: calc(var(--bar) + 72px);}}
    .st-key-company .block-title {{font-size: var(--block-title); line-height: 26px;}}
    .st-key-company .block-note {{font-size: var(--text); line-height: 22px; margin: 0; max-width: none;}}
    .co-note {{color: {c["muted"]}; font-size: var(--text); line-height: 23px; margin: 8px 0 0;}}
    .co-note.co-small {{font-size: var(--small); line-height: 20px;}}

    /* The top block */
    .st-key-block_top > [data-testid="stHorizontalBlock"]:first-child {{align-items: flex-start;}}
    .co-top {{display: flex; flex-wrap: wrap; align-items: center; gap: 4px 28px;}}
    .co-top h1 {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.25; margin: 0; padding: 0; color: {c["ink"]};}}
    .co-price b {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.25; margin-right: 8px;}}
    .co-price span {{display: inline-block; padding: 1px 10px; border-radius: 8px; font-size: var(--block-title); font-weight: 600; line-height: 1.5; vertical-align: 3px; color: {c["on_tag"]}; background: {c["tag_flat"]};}}
    .st-key-company .co-top .co-price span.up {{color: {c["on_tag"]}; background: {c["tag_up"]};}}
    .st-key-company .co-top .co-price span.down {{color: {c["on_tag"]}; background: {c["tag_down"]};}}
    .co-price small {{display: block; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
    .co-links {{display: flex; flex-wrap: wrap; gap: 4px 36px; font-size: var(--text); font-weight: 500; line-height: 28px; color: {c["muted"]};}}
    .co-lead {{display: block; margin: 14px 0 2px; padding: 12px 18px; border-left: 3px solid {c["accent"]}; border-radius: 0 12px 12px 0; background: {c["tint"]}; font-size: var(--block-title); font-weight: 600; line-height: 27px; text-wrap: pretty; color: {c["ink"]} !important; text-decoration: none !important;}}
    .co-lead small {{display: block; font-size: var(--small); font-weight: 500; line-height: 20px; color: {c["accent"]};}}
    .co-links.co-where {{gap: 0 12px; margin-top: 2px; font-size: var(--small); font-weight: 400; line-height: 22px;}}
    .co-what {{margin: 2px 0 0; font-size: var(--text); line-height: 24px; color: {c["ink"]}; text-wrap: pretty;}} .co-what small {{font-size: var(--small); color: {c["muted"]};}}
    .co-lead b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.25; letter-spacing: -.02em;}} .co-lead span {{display: block; margin-top: 6px; font-size: var(--text); font-weight: 400; line-height: 24px;}} .co-lead.serious {{border-left-color: {c["tag_down"]};}} .co-lead.serious small {{color: {c["tag_down"]};}}
    .co-links a, .co-doc a, .co-sub a {{color: {c["link"]}; text-decoration: none;}}
    .co-links a:hover, .co-doc a:hover, .co-sub a:hover {{text-decoration: underline;}}
    /* The watchlist's hidden link to the browser takes no room between the buttons */
    .st-key-stock_actions {{gap: 8px; flex-wrap: nowrap;}}
    .st-key-stock_actions > * > [class*="st-key-signed_in_part_"] {{width: auto; flex: none;}}  /* or it takes the whole row, and the next button leaves a phone's screen */
    .st-key-stock_actions > :has(.st-key-browser-store-watchlist) {{position: absolute;}}
    .st-key-stock_actions button {{min-height: 44px; padding: 10px 16px;}}
    .st-key-stock_actions button p {{white-space: nowrap;}}
    .co-keys {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 48px; align-items: start;}} .co-keys > div {{display: grid; gap: 14px; min-width: 0;}}
    .co-keys h3 {{font-size: var(--text); font-weight: 600; line-height: 22px; letter-spacing: 0; margin: 0; padding: 0; color: {c["ink"]};}}
    .co-keys header, .co-keys .three li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 12px; align-items: baseline;}} .co-keys .three :is(header, li) {{grid-template-columns: minmax(0, 1fr) 72px 92px 128px;}}
    .co-keys header {{align-items: end; padding-bottom: 5px; border-bottom: 1px solid {c["edge"]};}} .co-keys header span, .co-ratios i {{font-size: var(--small); font-style: normal; line-height: 18px; text-align: right; color: {c["muted"]};}}
    .co-ratios .three i, .co-keys .three :is(b, i) {{text-align: right; font-variant-numeric: tabular-nums;}} .co-keys .three i {{font-size: var(--table);}}
    .co-keys .adds {{grid-column: 1 / -1;}} .co-keys .adds ul {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0 36px;}}
    .co-ratios {{margin: 0 !important; padding: 0 !important; list-style: none;}}
    .co-ratios li {{display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin: 0; padding: 6px 0; min-width: 0; border-bottom: 1px solid {c["rule"]}; font-size: var(--table); line-height: 22px; color: {c["ink"]};}}
    .co-ratios b {{font-size: var(--table); font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; color: {c["ink"]};}}
    .co-ratios small {{margin-left: 4px; font-size: var(--small); color: {c["muted"]};}}
    .co-ratios b u {{font-weight: 400; text-decoration: none; color: {c["soft"]};}}
    .co-about p {{font-size: var(--text); line-height: 25px; margin: 0; color: {c["ink"]};}}
    .co-about p.co-credit {{font-size: var(--small); line-height: 20px; margin-top: 2px; color: {c["muted"]};}}
    .co-about :is(p, dd) a, .co-credit a {{color: {c["link"]}; text-decoration: none;}}
    .co-about :is(p, dd) a:hover, .co-credit a:hover {{text-decoration: underline;}}
    .co-about dl {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px 24px; margin: 14px 0 0 !important; padding: 12px 0 0; border-top: 1px solid {c["rule"]};}}
    .co-about dt {{font-size: var(--table); font-weight: 400; line-height: 20px; color: {c["muted"]};}}
    .co-about dd {{margin: 0; font-size: var(--table); font-weight: 500; line-height: 22px; color: {c["ink"]};}}

    /* The cards with key numbers */
    .co-returns h3 {{font-size: var(--block-title); font-weight: 600; line-height: 26px; margin: 0 0 4px; padding: 0; color: {c["ink"]};}}
    .co-returns h3 {{font-size: var(--text); line-height: 22px;}}
    .co-numbers {{overflow-x: auto; scrollbar-width: thin;}}
    .co-returns table {{width: 100%; border-collapse: collapse; margin: 0; font-variant-numeric: tabular-nums;}}
    .co-returns :is(th, td) {{padding: 7px 0 7px 12px; border: 0; border-top: 1px solid {c["rule"]}; font-size: var(--table); line-height: 20px; text-align: right; font-weight: 400; white-space: nowrap; color: {c["ink"]};}}
    .co-returns :is(th, td):first-child {{text-align: left; padding-left: 0; font-weight: 400; color: {c["muted"]};}}
    .co-returns thead th {{border-top: 0; vertical-align: bottom; font-weight: 500; padding-top: 4px; color: {c["muted"]};}}
    .co-returns thead small {{display: block; font-size: var(--small); line-height: 16px; font-weight: 400;}}
    .co-returns tr.sub th:first-child {{padding-left: 14px;}}
    .co-returns td.up {{color: {c["up"]};}}
    .co-returns td.down {{color: {down};}}
    .co-returns td.none {{font-weight: 400; color: {c["soft"]};}}
    .co-returns p {{font-size: var(--small); line-height: 20px; margin: 8px 0 4px; color: {c["muted"]};}}
    .co-returns {{display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px;}}
    .co-returns .key {{display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 8px; background: {c["mark"]};}}
    .co-returns .key.market {{background: {c["soft"]};}}
    /* Bars above a table's figures: --z is where zero lies, and --a and --b are the two ends of a bar, all from the top */
    .co-returns tr.bars > * {{border-top: 0; padding-top: 6px; padding-bottom: 6px;}}
    .co-returns tr.bars td > div {{position: relative; height: 72px;}}
    .co-returns tr.bars td > div::before {{content: ""; position: absolute; left: -12px; right: 0; top: var(--z); border-top: 1px solid {c["soft"]};}}
    .co-returns tr.bars i {{position: absolute; right: 18px; width: 14px; top: var(--a); bottom: calc(100% - var(--b)); min-height: 1px; background: {c["mark"]}; border-radius: 3px 3px 0 0;}}
    .co-returns tr.bars i.market {{right: 2px; background: {c["soft"]};}}
    .co-returns tr.bars i.below {{border-radius: 0 0 3px 3px;}}
    .co-tiles {{display: grid; grid-template-columns: 1.5fr 1fr 1fr 1fr 1.2fr; gap: 14px 24px; margin: 0 0 16px;}}
    .co-tiles div {{font-size: var(--table); line-height: 20px; color: {c["muted"]};}}
    .co-tiles b {{display: block; font-size: var(--block-title); line-height: 26px; font-weight: 600; color: {c["ink"]}; font-variant-numeric: tabular-nums;}}

    /* News */
    .co-news {{list-style: none; margin: 0 !important; padding: 0 !important;}}
    .co-news li {{display: flex; justify-content: space-between; align-items: baseline; gap: 24px; margin: 0; padding: 6px 0; border-top: 1px solid {c["rule"]};}}
    .co-news a {{font-size: var(--text); font-weight: 500; line-height: 23px; color: {c["ink"]}; text-decoration: none;}}
    .co-news a:hover {{text-decoration: underline;}}
    @media (min-width: 641px) {{ .co-older {{display: none;}} }}
    .co-news small {{flex: none; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}

    /* Tables reach the block's edges. Thin lines part all columns and rows, and darker ones part the names and the groups of columns. */
    .co-table {{overflow-x: auto; margin: 0 -24px 8px;}}
    .co-table table {{border-collapse: separate; border-spacing: 0; width: 100%; font-size: var(--table); font-variant-numeric: tabular-nums; margin: 0; border: solid {c["edge"]}; border-width: 1px 0;}}
    .co-table :is(th, td) {{padding: 6px; text-align: right; white-space: nowrap; border: solid {c["rule"]}; border-width: 0 0 1px 1px; font-size: var(--table); line-height: 20px; font-weight: 400; color: {c["ink"]}; background: {c["surface"]};}}
    @media (min-width: 641px) {{
      .st-key-block_financials .co-groups {{display: none !important;}}
      .st-key-block_financials .co-groups + .co-table tbody:is(.group, .g0, .g1, .g2, .g3, .g4, .g5) {{display: table-row-group !important;}}
    }}
    .co-table > table > :last-child > tr:last-child > * {{border-bottom: 0;}}
    .co-table thead th {{color: {c["muted"]}; font-weight: 500; vertical-align: bottom; background: {c["stripe2"]};}}
    .co-table thead small {{display: block; font-size: var(--small); font-weight: 400;}}
    .co-table :is(th, td):first-child {{position: sticky; left: 0; z-index: 1; text-align: left; padding-left: 24px; min-width: 152px; max-width: 200px; white-space: normal; border-left: 0;}}
    .co-table :is(th, td):first-child:not([colspan]) {{border-right: 1px solid {c["edge"]};}}
    .co-table :is(th, td):first-child + * {{border-left: 0;}}
    .co-table :is(th, td):last-child {{padding-right: 24px;}}
    .co-table td.q {{background: {c["stripe2"]};}}
    .co-table tr.strong > * {{font-weight: 500;}}
    .co-table tr.quiet > * {{color: {c["muted"]};}}
    .co-table tbody.more {{display: none;}}
    .co-table tbody:has(input:checked) + tbody.more {{display: table-row-group;}}
    .co-table tbody.more :is(th, td) {{color: {c["muted"]};}}
    .co-table tbody.more th:first-child {{padding-left: 36px;}}
    .co-table label {{cursor: pointer; display: block;}}
    .co-table label::after {{content: "+"; color: {c["accent"]}; margin-left: 4px;}}
    .co-table label:has(input:checked)::after {{content: "\\2212";}}
    .co-table input {{position: absolute; opacity: 0; width: 1px; height: 1px;}}
    .co-table label:has(input:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: 2px; border-radius: 4px;}}
    .co-table :is(th, td) a {{color: {c["link"]}; text-decoration: none;}}
    .co-table :is(th, td) a:hover {{text-decoration: underline;}}
    .co-groups {{position: relative; display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 12px;}} /* its hidden inputs would widen a phone's page */
    .co-groups label {{cursor: pointer; padding: 6px 14px; border: 1px solid {c["rule"]}; border-radius: 999px; font-size: var(--text); line-height: 20px; font-weight: 500; white-space: nowrap; color: {c["ink"]};}}
    .co-groups label:has(:checked) {{color: {c["accent"]}; border-color: {c["accent"]}; background: {c["stripe2"]};}}
    .co-groups label:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
    .co-groups input {{position: absolute; opacity: 0; width: 1px; height: 1px;}}
    .co-groups:not(:has(.all:checked)) + .co-table tbody:is(.group, .g0, .g1, .g2, .g3, .g4, .g5) {{display: none;}}
    {" ".join(f".co-groups:has(.g{i}:checked) + .co-table tbody.g{i}{',' if i < 5 else ''}" for i in range(6))} {{display: table-row-group !important;}}
    .co-table tbody.group > tr > * {{padding-top: 16px; font-weight: 500;}}
    .co-table tfoot :is(th, td) {{color: {c["muted"]}; font-size: var(--small); font-weight: 500; padding-top: 10px; padding-bottom: 10px;}}
    .co-table tr.own > * {{font-weight: 500; background: {c["stripe2"]};}}
    .co-peers thead tr.over th {{border-bottom: 0; padding-bottom: 0; text-align: left; font-size: var(--small); font-weight: 400;}}
    .co-peers .first:not(:nth-child(2)) {{border-left-color: {c["edge"]};}}
    .co-peers :is(th, td) {{padding-top: 8px; padding-bottom: 8px;}}
    .st-key-block_peers .co-peers :is(th, td):not(:first-child, :last-child) {{padding-left: 4px; padding-right: 7px;}}
    .co-peers td.none {{color: {c["soft"]};}}
    .co-groups + .co-table :is(th, td):first-child {{min-width: 184px;}}
    .co-table tr.quiet a {{color: {c["muted"]};}}
    [class*="st-key-co_peer_buttons"], :has(> [class*="st-key-co_peer_buttons"]) {{display: none;}}
    .st-key-company :is(:has(> [data-testid="stHtml"] > .block-anchor), :has(> [class*="st-key-browser-store"])) {{position: absolute; width: 1px;}}

    .co-docs {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;}}
    .co-doc {{border: 1px solid {c["rule"]}; border-radius: 8px; padding: 12px 0 12px 16px; min-width: 0;}}
    .co-doc h3 {{font-size: var(--text); font-weight: 600; line-height: 23px; margin: 0 0 8px; padding: 0; color: {c["ink"]};}}
    .co-doc ul {{list-style: none; margin: 0 !important; padding: 0 16px 0 0 !important; max-height: 300px; overflow-y: auto; scrollbar-width: thin;
      mask-image: linear-gradient(#000 calc(100% - 28px), transparent);}}
    .co-doc ul::after {{content: ""; display: block; height: 16px;}}  /* so the last line can scroll clear of the fade */
    .co-doc li {{margin: 0; padding: 5px 0; font-size: var(--table); line-height: 22px; color: {c["ink"]};}}
    .co-doc li.pair {{display: flex; justify-content: space-between; gap: 12px;}}
    .co-doc li.pair b {{font-weight: 500; white-space: nowrap; text-align: right;}}
    .co-doc small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 20px;}}
    @media (max-width: 1500px) {{ .st-key-co_bar button p {{display: none;}} }}
    @media (max-width: 1000px) {{
      .co-docs {{grid-template-columns: 1fr 1fr;}}
      .co-keys {{grid-template-columns: minmax(0, 1fr);}} .co-keys .adds ul {{grid-template-columns: repeat(2, minmax(0, 1fr));}}
      .co-about dl {{grid-template-columns: 1fr 1fr;}}
    }}
    @media (max-width: 640px) {{
      .block-container:has(.co-nav) {{padding: var(--bar-full) 0 2rem;}}
      .st-key-company {{gap: 10px;}}
      /* All nine tabs in two rows, each as tall as a thumb. They don't follow the page: two rows would hide too much of it */
      [data-testid="stLayoutWrapper"]:has(> .st-key-co_bar) {{position: static;}} .st-key-co_bar {{padding: 0 11px; border: 0;}}
      .co-nav {{flex-wrap: wrap; gap: 0 2px; border: 0;}} .co-nav a {{display: flex; align-items: center; min-height: 44px; padding: 5px 5px 3px; font-size: var(--small); letter-spacing: -.01em;}} .co-nav a:nth-child(n+6) {{padding-right: 14px;}}
      .st-key-company [class*="st-key-group_"] {{scroll-margin-top: calc(var(--bar) + 100px);}}
      .st-key-company [class*="st-key-block_"] {{padding: 14px 16px; border-radius: 0; border-width: 1px 0;}}
      /* Three whole columns fit beside the names, and a swipe stops where a column starts, so no figure or heading is cut. */
      .co-table {{--names: 113px; --column: calc((100vw - var(--names)) / 3); margin: 0 -16px 8px; scroll-snap-type: x mandatory; scroll-padding-left: var(--names);}}
      .co-peers {{--names: 126px;}}
      .co-groups + .co-table {{--names: 128px;}}
      .co-table :is(th, td):not([colspan]) {{min-width: var(--column); max-width: var(--column); padding-left: 4px; padding-right: 8px;}}
      .co-table :is(th, td):first-child {{padding-left: 16px; min-width: var(--names); max-width: var(--names);}}
      .co-groups + .co-table :is(th, td):first-child {{min-width: var(--names);}}
      .co-table thead th {{white-space: normal;}}
      .co-table thead tr:last-child th:not(:first-child) {{scroll-snap-align: start;}}
      .co-table tr.over span {{position: sticky; left: calc(var(--names) + 6px); display: inline-block; max-width: calc(var(--column) - 10px);}}
      .co-top {{flex-direction: column; align-items: flex-start;}}
      .co-links {{gap: 0 20px;}}
      .co-lead {{padding: 10px 14px;}}
      .co-news li {{display: block;}}
      .co-news small {{display: block;}}
      .co-news:has(+ .co-older > input:not(:checked)) > li:nth-child(n + 4), .co-rest:has(+ .co-older > input:not(:checked)) {{display: none;}}
      .co-older {{position: relative; display: inline-block; margin: 6px 0 2px; font-size: var(--text); line-height: 24px; font-weight: 500; color: {c["accent"]}; text-decoration: underline; text-underline-offset: 3px;}}
      .co-older > input {{position: absolute; inset: -6px 0; width: 100%; height: calc(100% + 12px); margin: 0; opacity: 0; cursor: pointer;}} .co-older:has(> input:checked) {{display: none;}}
      .co-older:has(> input:focus-visible) {{outline: 2px solid {c["accent"]};}}
      .co-keys .three :is(header, li) {{grid-template-columns: minmax(0, 1fr) 62px 58px 78px; gap: 0 6px;}} .co-keys .adds ul {{grid-template-columns: minmax(0, 1fr);}}
      .co-ratios li {{min-height: 36px;}}
      .co-tiles {{grid-template-columns: 1fr 1fr; gap: 10px 20px;}}
      .co-tiles div:first-child {{grid-column: 1 / -1;}}
      .co-groups {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin-right: -16px; padding-right: 16px;}}
      .co-about dl {{gap: 8px 16px;}}
      .co-returns :is(th, td) {{padding-left: 10px;}}
      .co-returns :is(th, td):first-child {{position: sticky; left: 0; z-index: 1; padding-right: 8px; background: {c["surface"]};}}
      .st-key-stock_actions {{justify-content: flex-start;}}
      /* The Watchlist button is an icon beside the name, so that the answer starts higher. Its words are still read out */
      .st-key-block_top > [data-testid="stHorizontalBlock"], .st-key-block_top [data-testid="stHorizontalBlock"]:has(> .stColumn) {{gap: 0;}} .co-lead {{margin-top: 10px;}}
      .st-key-block_top {{position: relative;}} .co-top h1 {{padding-right: 54px;}}
      .st-key-stock_actions > [class*="st-key-watch_"] {{position: absolute; top: 14px; right: 16px; width: 44px;}}
      .st-key-stock_actions > [class*="st-key-watch_"] :is(a, button) {{position: relative; width: 44px; min-width: 0; padding: 0; gap: 0; justify-content: center; overflow: hidden;}}
      .st-key-stock_actions > [class*="st-key-watch_"] :is(a, button) p {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);}}
      .st-key-stock_actions button {{padding: 8px 12px;}}
      /* These lists sit side by side and are swiped, so that they don't make the page longer */
      .co-docs {{display: flex; gap: 12px; overflow-x: auto; scroll-snap-type: x proximity; margin-right: -16px; padding-right: 16px;}}
      .co-doc {{flex: 0 0 78%; scroll-snap-align: start;}}
      .co-doc ul {{max-height: 214px;}}
      .st-key-company > [data-testid="stElementContainer"]:nth-last-child(-n+2) {{padding: 0 16px;}}
    }}
    </style>""")


# Opens the tab that is pressed or that a link leads to, and starts wide tables at their newest column. Without a script every tab is open.
_SCRIPT = """<script>
(() => {
  const nav = [...document.querySelectorAll('.co-nav')].pop();
  if (!nav) return;
  const links = [...nav.querySelectorAll('a')], root = document.documentElement, tabs = links.map(a => a.hash.slice(1));
  const old = MOVED;
  // On a phone most parts have a short form, so a link to one opens it.
  const unfold = line => { if (line && !line.checked) line.click(); };
  const pane = tab => document.querySelector('.st-key-group_' + tab);
  const tabOf = name => {
    if (tabs.includes(name)) return name;
    if (old[name]) return old[name];
    if (FINANCIALS[name]) return 'financials';
    const box = document.getElementById(name)?.closest('.st-key-company [class*="st-key-group_"]');
    return box && tabs.find(tab => box.classList.contains('st-key-group_' + tab));
  };
  const show = tab => {
    root.dataset.stockTab = tab;
    links.forEach((a, i) => tabs[i] === tab ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    const at = links[tabs.indexOf(tab)];
    if (nav.scrollWidth > nav.clientWidth) nav.scrollLeft = at.offsetLeft - nav.offsetLeft - 60;
    if (innerWidth <= 640) { // a part that is alone on its tab is open at once
      const lines = pane(tab)?.querySelectorAll('.co-line:not(.phone) > input') ?? [];
      if (lines.length === 1) unfold(lines[0]);
    }
    settle();
  };
  // Goes to the block named in the address once it is there, and stays with it while the blocks above still grow.
  const goThere = () => {
    const aim = window.offherdAim;
    if (!aim) return;
    // The search leads to a company's debt without knowing whether its due dates are known. The balance sheet has it too
    if (aim.id === 'debt-due' && !document.getElementById(aim.id) && document.readyState === 'complete' && Date.now() - aim.since > (window.offherdSite ? 0 : 3000))
      Object.assign(aim, {id: 'fs_tables', tab: FINANCIALS['balance-sheet']});
    const block = document.getElementById(aim.id) || document.querySelector('.st-key-' + aim.id);
    if (!block) return;
    const where = tabOf(aim.id) || 'financials';
    if (root.dataset.stockTab !== where) { root.dataset.stockTab = where; show(where); return; }
    if (aim.tab) {
      const parts = [...document.querySelectorAll('.st-key-block_financials [role="tab"]')], named = name => parts.find(part => part.textContent.trim() === name);
      const part = named(aim.tab) || (document.querySelector('.fs') && named('Income Statement'));
      if (!part && !document.querySelector('.co-none')) return; // without statements there are no tabs to wait for
      if (!part || part.getAttribute('aria-selected') === 'true') aim.tab = '';
      else part.click(); // again at the next look, as a tab can't be pressed before the page's scripts are there
    }
    if (!aim.until) unfold(block.querySelector(':scope.co-line > input'));
    aim.until ??= Date.now() + 3000;
    if (Date.now() > aim.until) window.offherdAim = null;
    else block.scrollIntoView();
  };
  // Opens what a name in the address stands for. Whether the page moves to the top of the tab depends on the place that the visitor has.
  const go = (name, move) => {
    const tab = name ? tabOf(name) : 'overview';
    if (tab && (tabs.includes(name) || old[name] || !name)) {
      window.offherdAim = null;
      show(tab);
      const box = pane(tab);
      if (move && box && (move === 'always' || box.getBoundingClientRect().top < 150)) box.scrollIntoView();
      return true;
    }
    if (!tab && !document.getElementById(name) && name !== 'debt-due') return false;
    if (tab) show(tab);
    window.offherdAim = {id: FINANCIALS[name] ? 'fs_tables' : name, tab: FINANCIALS[name], since: Date.now()};
    goThere();
    return true;
  };
  window.offherdPeer && document.removeEventListener('click', window.offherdPeer, true);
  window.offherdPeer = event => {
    // A company in the peer table opens through a hidden button, so that the app keeps the visitor's choices.
    const link = event.target.closest?.('a[data-peer]');
    const button = link && document.querySelector(`.st-key-peer_${link.dataset.peer} button`);
    if (button) { event.preventDefault(); button.click(); }
    const inside = event.target.closest?.('.st-key-company a[href^="#"]');
    if (!inside || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const name = inside.hash.slice(1);
    if (!go(name, inside.closest('.co-nav') ? 'above' : 'always')) return;
    event.preventDefault();
    if (location.hash.slice(1) !== name) history.pushState(history.state, '', inside.hash);
  };
  // A table in a part that was closed has no width until a press opens it.
  window.offherdOpened && document.removeEventListener('change', window.offherdOpened, true);
  window.offherdOpened = event => {
    if (event.target.matches?.('.co-line > input, .co-older > input')) settle();
    // Yearly, Quarterly and As First Reported are the same in every statement
    if (event.target.matches?.('.fs-pick input')) {
      document.querySelectorAll('.fs-pick .' + event.target.className).forEach(input => { input.checked = event.target.checked; });
      settle();
    }
  };
  window.offherdBack && window.removeEventListener('popstate', window.offherdBack);
  window.offherdBack = () => { if (document.querySelector('.co-nav')) go(location.hash.slice(1), ''); };
  window.addEventListener('popstate', window.offherdBack);
  document.addEventListener('change', window.offherdOpened, true);
  document.addEventListener('click', window.offherdPeer, true);
  const settle = () => {
    // A table in a closed tab has no width yet, so it is done when its tab opens.
    document.querySelectorAll(':is(.ov-scroll, .co-table:not(.co-est), .co-returns .all .co-numbers):not([data-set]):not(:has(tfoot))').forEach(box => {
      if (box.offsetWidth) { box.dataset.set = 1; box.scrollLeft = box.scrollWidth; }
    });
    goThere();
  };
  // A newly opened stock starts at the top of its overview, or at the part named in the address.
  const stock = document.querySelector('.co-top h1')?.textContent ?? '', name = location.hash.slice(1);
  if (window.offherdStock !== stock) {
    window.offherdStock = stock;
    const page = document.querySelector('[data-testid="stMain"]');
    if (name && !go(name, '')) window.offherdAim = {id: name, since: Date.now()}; // on a slow connection it can still come
    let looks = 0;
    const looking = window.offherdAim && setInterval(() => { if (!window.offherdAim || ++looks > 40) clearInterval(looking); else goThere(); }, 250);
    if (!name && page) page.scrollTo(0, 0);
    if (!window.offherdFree) ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(kind => window.addEventListener(kind, () => { window.offherdAim = null; }, {passive: true, capture: true}));
    window.offherdFree = true;
  }
  if (!tabs.includes(root.dataset.stockTab) || !name) show('overview');
  else show(root.dataset.stockTab);
  // Tables can arrive late on a slow connection, so the page is watched instead of timed.
  window.offherdWatch && window.offherdWatch.disconnect();
  window.offherdWatch = new MutationObserver(() => requestAnimationFrame(settle));
  window.offherdWatch.observe(document.querySelector('[data-testid="stMain"]') || document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['aria-selected', 'open']});
  settle();
})();
</script>"""


def script():
    """_SCRIPT with the names it needs, as the finished pages of fast_site take it too."""
    return _SCRIPT.replace("FINANCIALS", json.dumps({**FINANCIALS, **COMPLETE})).replace("MOVED", json.dumps(overview.MOVED))


def _nav():
    links = "".join(f'<a href="#{key}" target="_self"{" aria-current=true" if key == "overview" else ""}>{html.escape(name)}</a>' for key, name in overview.TABS.items())
    st.html(f'<nav class="co-nav" aria-label="Parts of This Page">{links}</nav>{script()}', unsafe_allow_javascript=True)


def _month(column):
    if column == "TTM":
        return column
    # A period that ends in the first days of a month belongs to the month before. PepsiCo's third quarter really ends in
    # early September, on the 5th in 2026.
    end = pd.Timestamp(column)
    return f"{end - pd.Timedelta(days=4 if end.month == 9 else 5):%b %Y}"


def _figure(value, unit, small=False):
    """small shows a decimal, for rows where every figure is under 100."""
    if not np.isfinite(value):
        return ""
    if unit == tables.PERCENT:
        return f"{value * 100:,.0f}%" if abs(value) >= 0.095 else f"{value * 100:,.1f}%".replace("-0.0%", "0.0%")
    if unit == tables.PER_SHARE:
        return panels.written(value, "{:,.2f}")
    if unit == tables.TIMES:
        return f"{value:,.2f}" if abs(value) < 10 else f"{value:,.1f}"
    # Adding zero turns -0.0 into 0.0.
    return panels.written(round(value, 1) + 0.0, "{:,.1f}") if small and unit != tables.DAYS else panels.written(round(value) + 0.0, "{:,.0f}")


def table_html(table, links=None, seasons=False):
    """A statement with periods across and a + on rows that open.

    links holds an address for each column. seasons shades the quarters that match the newest one.
    Rows with groups are shown one group at a time, picked with buttons above the table.
    """
    groups = list(dict.fromkeys(row.group for row in table.rows if row.group))
    last = len(table.columns) - 1
    shade = [' class="q"' if seasons and (last - i) % 4 == 0 else "" for i in range(last + 1)]

    def line(row):
        about = f' title="{html.escape(row.about)}"' if row.about else ""
        name = html.escape(row.label)
        if row.parts:
            name = f'<label><input type="checkbox" aria-label="Show what is in {name}">{name}</label>'
        small = np.nanmax(np.abs(row.values)) < 100
        cells = "".join(f"<td{q}>{_figure(value, row.unit, small)}</td>" for value, q in zip(row.values, shade))
        kind = " ".join(name for name, wanted in (("strong", row.strong and row.label not in QUIET_ROWS), ("quiet", row.label in QUIET_ROWS)) if wanted)
        return f'<tr{f' class="{kind}"' if kind else ""}><th scope="row"{about}>{name}</th>{cells}</tr>'

    head = "".join(f'<th scope="col"{q}>{_month(column)}</th>' for column, q in zip(table.columns, shade))
    body = ""
    for i, row in enumerate(table.rows):
        kind = f' class="g{groups.index(row.group)}"' if groups else ""
        if groups and (not i or row.group != table.rows[i - 1].group):
            body += f'<tbody class="group"><tr><th scope="rowgroup">{html.escape(row.group)}</th>{"<td></td>" * len(table.columns)}</tr></tbody>'
        body += f"<tbody{kind}>{line(row)}</tbody>"
        if row.parts:
            body += f'<tbody class="more">{"".join(line(part) for part in row.parts)}</tbody>'
    if links and any(links):
        cells = "".join(f'<td{q}>{_link(url, "Open") if url else ""}</td>' for url, q in zip(links, shade))
        body += f'<tbody><tr class="quiet"><th scope="row">Filing</th>{cells}</tr></tbody>'
    pick = "".join(
        f'<label><input type="radio" name="co-group" class="{key}"{" checked" if key == "g0" else ""}>{html.escape(name)}</label>'
        for key, name in ((*((f"g{i}", name) for i, name in enumerate(groups)), ("all", "Everything")))
    ) if groups else ""
    pick = f'<div class="co-groups" role="radiogroup" aria-label="Kind of ratio">{pick}</div>' if pick else ""
    return f'{pick}<div class="co-table" tabindex="0"><table><thead><tr><th></th>{head}</tr></thead>{body}</table></div>'


def _link(url, text):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(text)}</a>'


def draw_table(table, links=None, seasons=False, empty="These figures can't be read from the company's filings."):
    """Gives its terms and their meanings, for one list under all statements."""
    if not table.rows:
        st.caption(empty)
        return []
    st.html(table_html(table, links, seasons))
    if table.notes:
        st.html(f'<p class="co-note">{html.escape(" ".join(table.notes))}</p>')
    lines = [line for row in table.rows for line in (row, *row.parts)]
    return [(line.label, line.about or PLAIN_ROWS.get(line.label.replace("₹", "$"), "")) for line in lines]


# ---------------------------------------------------------------- the top


def export(ticker, company, sheets):
    """Statements as an Excel workbook, with the rows behind each + included."""
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    formats = {tables.PERCENT: "0.0%", tables.PER_SHARE: "0.00", tables.DAYS: "0", tables.SHARES: "#,##0.0", tables.TIMES: "0.00", tables.MONEY: "#,##0"}
    file = io.BytesIO()
    with pd.ExcelWriter(file, engine="openpyxl") as writer:
        for name, table in sheets.items():
            if not table.rows:
                continue
            rows = [(row, level) for top in table.rows for row, level in ((top, 0), *((part, 1) for part in top.parts))]
            frame = pd.DataFrame([row.values for row, _ in rows], columns=[c if c == "TTM" else pd.Timestamp(c).date() for c in table.columns])
            frame.insert(0, f"{company} ({countries.short(ticker)}), {'$ millions' if country_choice.current() is countries.US else '₹ crore'}", [f"{'    ' * level}{row.label}" for row, level in rows])
            frame.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "B2"
            sheet.column_dimensions["A"].width = 44
            for column in range(2, len(table.columns) + 2):
                sheet.column_dimensions[get_column_letter(column)].width = 12
            for i, (row, _) in enumerate(rows, start=2):
                for cell in sheet[i]:
                    cell.font = Font(bold=row.strong)
                    if cell.column > 1:
                        cell.number_format = formats[row.unit]
    return file.getvalue()


def _place(row):
    city, state, country = (row.get(name) for name in ("city", "state", "country"))
    parts = [city, state if country == "United States" else country]
    return ", ".join(str(part) for part in parts if pd.notna(part))


def _industry(row):
    """Banks - Diversified as banks (diversified)."""
    if pd.isna(row.get("industry")):
        return ""
    name, _, kind = str(row["industry"]).lower().partition(" - ")
    return f"{name} ({kind})" if kind else name


def about(row):
    """A few sentences put together from plain facts, because no free source allows its descriptions to be copied."""
    industry = _industry(row)
    text = f"{row['company']} is in the {row['sector'].lower()} sector"
    text += f", in {industry}." if industry and industry != row["sector"].lower() else "."
    place, staff = _place(row), row.get("employees")
    facts = [f"is based in {place}" if place else "", f"has about {staff:,.0f} employees" if pd.notna(staff) else ""]
    facts = " and ".join(fact for fact in facts if fact)
    return f"{text} It {facts}." if facts else text


def company_facts(table, ticker, chief, today):
    """What to know about the company at a glance, as (name, HTML)."""
    row, out = table.loc[ticker], []

    def add(name, value):
        if value:
            out.append((name, value))

    add("Chief Executive", html.escape(chief))
    add("Headquarters", html.escape(_place(row)))
    add("Employees", f"{row['employees']:,.0f}" if pd.notna(row.get("employees")) else "")
    add("Sector", html.escape(row["sector"]))
    if pd.notna(row.get("industry")):
        peers = table[table["industry"].eq(row["industry"])]["marketCap"]
        rank = int((peers > row["marketCap"]).sum()) + 1
        if len(peers) > 2:
            add("Size in Its Industry", f"Largest of {len(peers)} here" if rank == 1 else f"Number {rank} of {len(peers)} here")
    if pd.notna(row.get("indexes")):
        names = [name.strip() for name in str(row["indexes"]).split(";")]
        add("Part Of", html.escape(", ".join(name for name in names if name not in OWN_GROUPS)))
    listed, coming = pd.to_datetime(row.get("listedSince")), pd.to_datetime(row.get("nextEarnings"))
    # Yahoo gives a few days, such as March 17, 1980, to hundreds of companies: the day its own records begin, not their first day
    own_day = (pd.to_datetime(table["listedSince"], errors="coerce") == listed).sum() < RECORDS_BEGIN
    add("Traded Since", f"{listed:%B %Y}" if pd.notna(listed) and own_day else "")
    if pd.notna(coming) and coming >= today:
        guess = str(row.get("nextEarningsIsEstimate")).lower() == "true"
        add("Next Results", f"{'Around ' if guess else ''}{coming:%B} {coming.day}, {coming.year}")
    return out


def draw_about(table, ticker, chief, today):
    row, known = table.loc[ticker], data.about_company(ticker)
    text = known["text"] if known else about(row)
    credit = (
        f'<p class="co-credit">Shortened from {_link(known["url"], f"the Wikipedia article on {known['title']}")}, '
        f'{_link("https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0")}.</p>'
    ) if known else ""
    lines = "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in company_facts(table, ticker, chief, today))
    st.html(f'<div class="co-about"><p>{html.escape(text)}</p>{credit}<dl>{lines}</dl></div>')


def _flags_of(ticker):
    """Its red flags for stock_lead.six: (whether they could be checked, how many checks ran, the serious ones' titles, the others')."""
    checked, found = stock_flags(ticker)
    if checked is None or checked["status"] == "unavailable":
        return False, 0, [], []
    high = found["severity"] == forensic.HIGH
    return True, len(checked["checksRun"].split("; ")), list(found.loc[high, "title"]), list(found.loc[~high, "title"])


def _six(ticker, row, periods, compared, ahead, moat, changes, points, lately, called, told=""):
    """stock_lead.six, with the first good and the first risky point and where each comes from."""
    good, risky = (
        (first[0], "sides" if first[0] in new else "the-financials") if first else None for (first, _), new in zip(points, lately)
    )
    return stock_lead.six(row["company"], periods, compared, case.sure_of_pe(row, periods), ahead, moat, _flags_of(ticker), changes, good, risky, called, country_choice.current().sign, told)


def figures(row, coming=np.nan):
    """{name in KEY_NUMBERS: how it is written}. coming is EV / Sales on what analysts expect, which needs more than the row."""
    price, capital, multiples = row["price"], facts.capital(row), facts.multiples(row)
    high, low = (max(row["yearHigh"], price), min(row["yearLow"], price)) if pd.notna(row.get("yearHigh")) else (np.nan, np.nan)
    book = price / row["priceToBook"] if row["priceToBook"] > 0 else np.nan
    sales = facts.over(capital["Enterprise Value"], facts.number(row, "totalRevenue"))

    def plain(value, form):
        return "n/a" if pd.isna(value) else form.format(value)

    def percent(value):
        return "n/a" if pd.isna(value) else f"{value * 100:,.1f}%"

    def times(value):
        return plain(value if value > 0 else np.nan, "{:,.1f}")

    return {
        **{name: panels.money(value) or "n/a" for name, value in capital.items()},
        "Debt to Equity": plain(row["debtToEquity"], "{:.2f}"), "Shares": panels.count(facts.all_shares(row)),
        "P/E": times(row["trailingPE"]), "Forward P/E": times(row["forwardPE"]), "PEG": plain(row["pegRatio"] if row["pegRatio"] > 0 else np.nan, "{:.2f}"), "EV / Sales": times(sales), "Forward EV / Sales": times(coming),
        "EV / EBITDA": times(multiples["evEbitda"]), "P / Book": times(row["priceToBook"]),
        "ROE": percent(row["returnOnEquity"]), "ROCE": percent(row["roce"]), "Book Value": panels.exact(book),
        "Beta (5 Years)": plain(row["beta"], "{:.2f}"), "Volatility (1 Year)": percent(row["volatility"]), "Short Interest": percent(row["shortShare"]),
        "Price": panels.exact(price), "Year High": panels.exact(high), "Year Low": panels.exact(low),
        "Dividend Yield": plain(row["dividendYield"] * 100, "{:.2f}%"), "Free Cash Flow Yield": percent(row["fcfYield"]), "Volume (10 Days)": panels.count(row["averageVolume10d"]),
    }


def ratio_grid(row, extra, coming=np.nan, compared=(), years=0, called="competitors"):
    """The key numbers in four parts, then any that the visitor added. Each figure has one place. compared and years are stock_brief.compare, with what is
    usual for the stock and the middle of the others, which called names."""
    beside = {line.key: line for line in compared}
    known = {**{name: panels.ratio(beside[key].now, beside[key].percent) for name, key in BESIDE.items() if key in beside and pd.notna(beside[key].now)}, **figures(row, coming)}
    long = country_choice.current() is not countries.US  # lakh crore needs the room

    def line(name, three):
        figure, other = known[name], beside.get(BESIDE.get(name))
        label = re.sub(r" (\(.*\))$", lambda found: f" <small>{found[1][1:-1]}</small>", html.escape(CALLED.get(name, name)))
        rest = "".join(f"<i>{'' if other is None else 'n/a' if pd.isna(value) else panels.ratio(value, other.percent)}</i>" for value in ((other.usual, other.rivals) if other else (0, 0))) if three else ""
        return f'<li><span>{label}</span><b{f' data-now="{html.escape(name, quote=True)}"' if name in figures(row, coming) else ""}>{_with_units(figure)}</b>{rest}</li>'

    parts = []
    for title, names in KEY_NUMBERS.items():
        # Nobody publishes short sales for India
        names = [name for name in names if (known.get(name, "n/a") != "n/a" or name not in MAY_LACK) and (name != "Short Interest" or country_choice.current().filings)]
        three = bool(compared) and any(BESIDE.get(name) in beside for name in names)
        heads = f"<span>Now</span><span>Usual{f', {years} Years' if years else ''}</span><span>{wording.title(called)}</span>" if three else "<span>Now</span>"
        kind = " ".join(name for name, wanted in (("three", three), ("long", long and title == "Size")) if wanted)
        parts.append(f'<section class="{kind}"><header><h3>{title}</h3>{heads}</header><ul class="co-ratios">{"".join(line(name, three) for name in names)}</ul></section>')
    frame = row.to_frame().T
    added = "".join(f"<li><span>{html.escape(data.words(name))}</span><b>{_with_units(show(scans.in_units(frame, name).iloc[0], scans.FIELDS[name].unit))}</b></li>" for name in extra)
    st.html(f'<div class="co-keys"><div>{"".join(parts[:2])}</div><div>{"".join(parts[2:])}</div><section class="adds"{"" if added else " hidden"}><header><h3>Added by You</h3></header><ul class="co-ratios">{added}</ul></section></div>')


def figures_note(periods, check, american, years=0):
    """One line under the key numbers: where they come from, how new they are, and which of them nobody can check."""
    ends = pd.to_datetime(periods["periodEnd"]).dropna() if len(periods) else pd.Series(dtype="datetime64[ns]")
    if len(ends) and american:
        parts = ["Share price, forecasts, dividend, short interest, ROE and debt with leases: Yahoo Finance.", f"Sales, profit and cash flow: its reports to the SEC, the newest for the period to {ends.max():%B %-d, %Y}."]
    elif len(ends):
        parts = [f"From Yahoo Finance, which copies the company's accounts. The newest are for the period to {ends.max():%B %-d, %Y}."]
    else:
        parts = ["From Yahoo Finance. We can't read this company's reports, so its figures aren't checked against them."]
    if check:
        parts.append(f"Last checked {pd.Timestamp(check['day']):%B %-d, %Y}.")
    if years:
        parts.append("Usual: the middle of its own past years.")
    return " ".join(parts) + " n/a means that a figure is missing or can't be trusted."




def _with_units(value):
    """The figure in ink, and its currency sign, scale or percent sign in gray."""
    sign, figure, unit = re.fullmatch(r"([-+]?[$₹]?)(.*?)([BMT%x]| lakh crore| crore| lakh| cr)?", value).groups()
    return f"{f'<u>{sign}</u> ' if sign in ('$', '₹') else sign}{html.escape(figure)}{f' <u>{unit.strip()}</u>' if unit else ''}"


def _keep_ratios():
    browser_store.write("ratios", st.session_state["extra_ratios"])


def _short_sales(value):
    """An amount for the phone's table, with two decimals where one would hide a tenth of it, such as $0.96B next to $1.0B."""
    text = dollars(value)
    return panels.money(value) if re.fullmatch(r"\$\d\.\d[TBM]", text) else text


def _price_line(ticker):
    now = price_now(ticker)
    if now is None:
        return ""
    price, change, detail = now
    kind = ' class="up"' if change > 0 else ' class="down"' if change < 0 else ""
    return f'<div class="co-price"><b{live.price(ticker)}>{panels.exact(price)}</b><span{kind}{live.move(ticker)}>{change:+.2%}</span><small{live.when(ticker)}>{html.escape(detail)}</small></div>'


def _reports_at_sec(ticker):
    """Its yearly reports, or everything it filed where we have no statements, as foreign companies use other forms than the 10-K."""
    return f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={ticker}" + ("&type=10-K" if len(data.load_periods(ticker)) else "")


def no_statements(ticker, name):
    """What stands in place of the financial tables where none of them can be filled."""
    owns = html.escape(name) + ("'" if name.endswith("s") else "'s")
    if country_choice.current().filings:
        return (f"<p>We can't show {owns} financial statements here yet. Some foreign companies send the SEC their figures in a form that we can't read, and a new company may not have reported yet. "
                f"You can read its reports at {_link(_reports_at_sec(ticker), 'the SEC')}.</p>")
    return f"<p>We can't show {owns} financial statements yet, because Yahoo Finance has none that we can read.</p>"


def _where(ticker, row):
    """Its industry, its exchange and where to read more, in one line."""
    site, market = row.get("website"), row.get("exchange")
    if str(market).startswith("Nasdaq"):  # Yahoo names Nasdaq's tiers, as in NasdaqGS
        market = "Nasdaq"
    parts = [f"<span>{html.escape(f'{market}: {countries.short(ticker)}' if pd.notna(market) else countries.short(ticker))}</span>"]
    if pd.notna(row.get("industry")):
        parts.append(f"<span>{html.escape(str(row['industry']))}</span>")
    if isinstance(site, str) and site.startswith("http"):
        parts.append(_link(site, site.split("//")[-1].removeprefix("www.").strip("/")))
    if country_choice.current().filings:
        parts.append(_link(_reports_at_sec(ticker), "SEC Filings"))
    return f'<div class="co-links co-where">{"".join(parts)}</div>'


def draw_top(ticker, table, watch_button, report_button, what=""):
    """what is what the company is, in a phrase from Wikipedia."""
    row = table.loc[ticker]
    title, buttons = st.columns([1.6, 1])
    title.html(f'<div class="co-top"><h1 data-logo="{html.escape(ticker, quote=True)}">{html.escape(row["company"])}</h1>{_price_line(ticker)}</div>{_where(ticker, row)}{f'<p class="co-what">{html.escape(what)} <small>Wikipedia</small></p>' if what else ""}')
    with buttons.container(horizontal=True, horizontal_alignment="right", key="stock_actions"):
        report_button()
        watch_button(ticker)


def draw_answer(asked, points, first, counted=""):
    """asked is stock_lead.six and points is panels.points."""
    st.html(first + counted)
    # Links to the pros and cons, which had a block of their own until December 2026, lead here.
    st.html(f'<div id="analysis">{panels.six(asked, *points)}</div><p class="co-note co-small">Fixed rules, not an analyst.</p>')


def draw_key_numbers(table, ticker, periods, coming, compared=(), years=0, called="competitors"):
    """The key numbers, with what they mean underneath."""
    row = table.loc[ticker]
    names = [name for name in data.metrics() if name not in SHOWN]
    saved = browser_store.read("ratios", [])
    saved = [wording.title(name) for name in saved if isinstance(name, str)] if isinstance(saved, list) else []  # older ones have small letters
    saved = [name for name in saved if name in names][:MOST_EXTRA]
    if st.session_state.get("extra_ratios_from") != saved:
        st.session_state["extra_ratios"] = st.session_state["extra_ratios_from"] = saved
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.html('<h2 class="block-title">Key Numbers</h2>', width="content")
        with st.popover("Add a Number", icon=":material/add:", type="tertiary"):
            st.multiselect(
                "Numbers to Add", names, key="extra_ratios", max_selections=MOST_EXTRA, on_change=_keep_ratios,
                placeholder="Such as operating margin", format_func=data.words,
            )
    ratio_grid(row, saved, coming, compared, years, called)
    st.html(f'<p class="co-note co-small">{html.escape(figures_note(periods, data.last_check(), country_choice.current().filings, years))}</p>')
    blocks.words([
        ("P/E", blocks.explain("P/E")), ("Forward P/E", blocks.explain("Forward P/E")), ("Book Value", "What the company owns per share, after its debts"),
        ("Dividend Yield", blocks.explain("Dividend Yield")), ("ROCE", blocks.explain("ROCE")), ("ROE", blocks.explain("Return on Equity")),
        ("Cash and Investments", "Cash, and investments that end within a year. The balance sheet also lists those that run longer"), ("Beta", blocks.explain("Beta")), ("Volatility", blocks.explain("Volatility")), ("Volume", "Shares traded on an average day"),
        ("Short Interest", "Share of the tradable shares that is borrowed and sold by people who expect the price to fall"),
        *((data.words(name), data.words(blocks.explain(name))) for name in saved),
        ("EV", "Enterprise value: the market value plus debt, minus cash. It is what buying the whole company would cost"),
        ("EBITDA", "Profit before interest, tax and wear on equipment"), ("Debt to Equity", blocks.explain("Debt to Equity")), ("Borrowings to Equity", "Loans and bonds, without leases, against the shareholders' own money"),
        ("Operating Margin", blocks.explain("Operating Margin")), ("Net Margin", blocks.explain("Net Margin")),
        ("EPS", "Earnings per share: the profit that belongs to one share"),
        ("Forward", "For the next 12 months, worked out from what analysts expect for this fiscal year and the next. Analysts leave out one-off costs, so their earnings can differ from the reported ones"),
        ("n/a", "Not available. The figure is missing, or it would mean nothing, such as a P/E after a loss or company value for a bank"),
    ])


# ---------------------------------------------------------------- sections


def _bars(pairs):
    """A row of paired bars, the stock's and the market's, to stand above their figures in the same columns."""
    known = [value for pair in pairs for value in pair if pd.notna(value)]
    top, bottom = max([0, *known]), min([0, *known])
    if top == bottom:
        return ""

    def spot(value):
        return f"{(top - value) / (top - bottom):.1%}"

    def bar(value, kind):
        if pd.isna(value):
            return ""
        return f'<i class="{kind}{" below" if value < 0 else ""}" style="--a: {spot(max(value, 0))}; --b: {spot(min(value, 0))}"></i>'

    cells = "".join(f'<td><div style="--z: {spot(0)}">{bar(own, "")}{bar(market, "market")}</div></td>' for own, market in pairs)
    return f'<tr class="bars" aria-hidden="true"><th></th>{cells}</tr>'


def _closes_of(ticker):
    """Month-end prices without dividends. Empty for a new listing."""
    closes = data.load("monthly_closes")
    return closes[ticker] if ticker in closes else pd.Series(dtype=float, index=pd.DatetimeIndex([]))


def _tiles(found, years, monthly, ticker):
    """What the returns come down to, in five figures. years holds full calendar years only."""
    out = []
    span = facts.longest(found)
    if span:
        count, own, market = span
        ago = "a year ago" if count == 1 else f"{count} years ago"
        out.append((f"{dollars(INVESTED)} put in {ago} is now", dollars(facts.grown(own, count, INVESTED)), f"{dollars(facts.grown(market, count, INVESTED))} in the {panels.market()}"))
    if len(years) > 1:
        ahead, best, worst = int((years["stock"] > years["market"]).sum()), years["stock"].idxmax(), years["stock"].idxmin()
        out += [
            (f"Beat the {panels.market()} in", f"{ahead} of {len(years)} years", "Full Calendar Years"),
            ("Best Year", f"{years.at[best, 'stock']:+.1%}", str(best)), ("Worst Year", f"{years.at[worst, 'stock']:+.1%}", str(worst)),
        ]
    fall = facts.deepest_fall(monthly[ticker]) if ticker in monthly else None
    if fall:
        share, high, low = fall
        out.append(("Deepest Fall", f"{share:+.1%}", f"{high:%b %Y} to {low:%b %Y}"))
    return "".join(f"<div>{html.escape(name)}<b>{value}</b>{html.escape(note)}</div>" for name, value, note in out)


def draw_returns(ticker, row, periods, today):
    """How fast the business and the share price grew, in one table. The comparison with the market opens below them."""
    spans, *_ = data.market_race()
    market = {key: span.market for key, span in spans.items()}
    monthly = data.load("monthly")
    found = facts.returns(row, data.price_only(ticker), _closes_of(ticker), market, today)
    panels.draw_growth(found, periods)

    own, other = f'<span class="key"></span>{html.escape(countries.short(ticker))}', f'<span class="key market"></span>{html.escape(panels.market())}'
    head = [f"{name}<small>{'a year' if name in ('3Y', '5Y', '10Y') else ''}</small>" for name in found]
    lines = [(name, [panels.moved(three[i]) for three in found.values()], sub) for i, name, sub in ((1, own, False), (0, "Without Dividends", True), (2, other, False))]
    out = f"<div><h3>Over Time</h3>{panels.numbers(head, lines, _bars([(with_paid, index) for _, with_paid, index in found.values()]))}</div>"
    years = facts.calendar_years(monthly, ticker, data.benchmark())
    years = years[years.index < today.year]
    tiles = _tiles(found, years, monthly, ticker)
    if len(years):
        shown = pd.concat([years, pd.DataFrame({"stock": [found["YTD"][1]], "market": [found["YTD"][2]]}, index=[today.year])])
        head = [f"{year}{'<small>so far</small>' if year == today.year else ''}" for year in shown.index]
        lines = [(name, [panels.moved(value) for value in shown[column]], False) for name, column in ((own, "stock"), (other, "market"))]
        out += f'<div class="all"><h3>Year by Year</h3>{panels.numbers(head, lines, _bars(list(zip(shown["stock"], shown["market"]))))}</div>'
    tiles = f'<div class="co-tiles">{tiles}</div>' if tiles else ""
    st.html(f'<details class="co-more"><summary>Compare with the {html.escape(panels.market())}, Year by Year</summary>{tiles}<div class="co-returns">{out}</div></details>')


def draw_price_chart(ticker, colors, taller=0):
    moves = data.moves_of(ticker)
    lately = bool(moves) and pd.Timestamp(moves[-1]["day"]) > pd.Timestamp(data._today()) - pd.Timedelta(days=360)
    with st.container(key="chart_with_moves" if moves else "chart_alone"):  # site.css keeps room for the words below the chart
        drawn = site_chart.stock(ticker, colors, "stock_chart", height=CHART_HEIGHT, taller=taller, store="stock", start={"indicators": [], **({"range": "1Y"} if lately else {})}, grow=True, moves=bool(moves))
    if not drawn:
        st.info("There isn't enough data for this chart. The company may be newly listed.")


@st.fragment
def draw_chart(ticker, colors, taller=0):
    """The story of the share, with the price chart and its tools on a second tab. Only the price chart where the story can't be told,
    with the height that the key values beside it ask for."""
    story = data.story_of(ticker)
    if story is None:
        return draw_price_chart(ticker, colors, taller)
    dark = site_chart._dark(colors)
    story_view.draw_style(colors, dark)
    with st.container(key="story_box"):
        story_view.draw(story, dark)
        draw_price_chart(ticker, colors)
    story_view.draw_script()


def headlines(ticker, now):
    """[(title, source, address, time)], the newest first. A company that is seldom in the news gets its own announcements as well."""
    seen = set()
    items = [(item["title"], f"{item['publisher']} · {countries.stamp(item['time'], country_choice.current())}", item["link"], item["time"]) for item in company_news.top(company_news.telling(data.news_of(ticker)))]
    if len(items) < company_news.SHOWN:
        filed = data.load("filings")
        filed = filed[filed["ticker"].eq(ticker) & filed["form"].str.startswith("8-K")] if len(filed) else filed
        for r in filed.itertuples():
            when = int(pd.Timestamp(r.filed).timestamp())
            if r.topic != filings_engine.OTHER and len(items) < company_news.SHOWN and now - when < ANNOUNCEMENT_DAYS * 86400 and (r.topic, when) not in seen:
                seen.add((r.topic, when))
                items.append((r.topic, f"Company Announcement · {pd.Timestamp(r.filed):%b} {pd.Timestamp(r.filed).day}", r.url, when))
    return sorted(items, key=lambda item: -item[3])


def draw_news(items):
    """items is headlines()."""
    if not items:
        st.html('<p class="co-note">No headlines in the past weeks.</p>')
        return
    lines = "".join(f"<li>{_link(url, title)}<small>{html.escape(source)}</small></li>" for title, source, url, _ in items)
    rest = len(items) - ON_PHONE  # a phone shows the first ones and opens the rest without a script, as stock_lines does
    more = stock_lines.more(f"Show {rest} More") if rest > 0 else ""
    st.html(f'<ul class="co-news">{lines}</ul>{more}')
    st.html(f'<p class="co-note co-small co-credit">Found through {_link("https://www.gdeltproject.org/", "the GDELT Project")} and picked by rules, so one can be off the mark.</p>')


def _trail(row):
    return " › ".join(html.escape(str(part)) for part in dict.fromkeys((row["sector"], row["industry"])) if pd.notna(part))


def draw_peers(ticker, table, rivals, compared=(), years=0, called="competitors"):
    """The stock on top, then its competitors by size. The columns stand in groups, from the price to the debt.

    Above it stands how the stock compares with its own past, from compared and years, which are stock_brief.compare. called is what the others are."""
    row = table.loc[ticker]
    industry = table.index[table["industry"].eq(row["industry"])] if pd.notna(row.get("industry")) else table.index[:0]
    group = industry.union(rivals).drop(ticker, errors="ignore")
    everyone = st.session_state.get("co_all_peers", False) and len(group) > PEERS
    others = table.loc[group if everyone else rivals].sort_values("marketCap", ascending=False)
    chosen = pd.concat([table.loc[[ticker]], others])
    country = country_choice.current()
    large, billion = ("$ billion", 1e9) if country is countries.US else ("₹ crore", countries.CRORE)
    # Foreign companies have no quarterly statements here, but Yahoo gives their latest quarter's growth.
    sales, profit = (chosen[own].combine_first(chosen[yahoo]) for own, yahoo in (("quarterSalesGrowth", "revenueGrowth"), ("quarterIncomeGrowth", "earningsGrowth")))
    above = {name: chosen[name].where(chosen[name] > 0) for name in ("trailingPE", "forwardPE", "evToEbitda")}  # a multiple of a loss means nothing
    groups = {
        "Size and Price": [(large, "Market Cap", chosen["marketCap"] / billion, "{:,.1f}" if country is countries.US else "{:,.0f}"), ("", "1 Year", chosen["return1y"] * 100, "{:+,.0f}%")],
        "Valuation": [("", "P/E", above["trailingPE"], "{:,.1f}"), ("next 12 months", "P/E", above["forwardPE"], "{:,.1f}"), ("", "P / Sales", chosen["priceToSales"], "{:,.1f}"), ("", "P / Book", chosen["priceToBook"].where(chosen["priceToBook"] > 0), "{:,.1f}"), ("", "EV / EBITDA", above["evToEbitda"], "{:,.1f}"), ("", "Dividend", chosen["dividendYield"] * 100, "{:.1f}%")],
        "Growth, Latest Quarter": [("", "Sales", sales * 100, "{:+,.0f}%"), ("", "Profit", profit * 100, "{:+,.0f}%")],
        "Profitability": [("", "Net Margin", chosen["profitMargins"] * 100, "{:,.0f}%"), ("", "ROE", chosen["returnOnEquity"] * 100, "{:,.0f}%"), ("", "ROCE", chosen["roce"] * 100, "{:,.0f}%")],
        "Debt": [("", "To Equity", chosen["debtToEquity"].where(~(chosen["priceToBook"] < 0)), "{:,.2f}")],  # Yahoo counts preferred shares in, so it has a figure where the shareholders' equity is below zero
    }
    # A column without a single figure, such as debt to equity among banks, is left out.
    groups = {name: kept for name, inside in groups.items() if (kept := [column for column in inside if pd.to_numeric(column[2]).notna().any()])}
    columns = [(*column, "first" if not i else "") for inside in groups.values() for i, column in enumerate(inside)]

    def cells(at, own=False):
        out = ""
        for unit, title, values, form, kind in columns:
            value = at(pd.to_numeric(values))
            text = "n/a" if pd.isna(value) else re.sub(r"^[+-](0(?:\.0+)?%?)$", r"\1", panels.written(value, form))
            out += f'<td class="{kind}{" none" if pd.isna(value) else ""}"{f' data-now="{title}"' if own and not unit and title in brief.LIVE.values() and pd.notna(value) else ""}>{text}</td>'
        return out

    over = "".join(f'<th scope="colgroup" colspan="{len(inside)}" class="first"><span>{name}</span></th>' for name, inside in groups.items())
    head = "".join(f'<th scope="col" class="{kind}"><small>{unit}</small>{name}</th>' for unit, name, _, _, kind in columns)
    body = ""
    for i, (other, line) in enumerate(chosen.iterrows()):
        name = html.escape(re.sub(r" (Limited|Ltd\.?)$", "", str(line["company"])))
        name = f'<span data-logo="{html.escape(ticker, quote=True)}">{name}</span>' if other == ticker else f'<a href="?stock={quote(other)}" data-peer="{i}" target="_self">{name}</a>'
        body += f'<tr class="{"own" if other == ticker else ""}"><th scope="row">{name}</th>{cells(lambda values, i=i: values.iloc[i], other == ticker)}</tr>'
    foot = f'<tr><th scope="row">Middle of the {len(others)} Others</th>{cells(lambda values: values.iloc[1:].median())}</tr>'
    st.html(panels.against_table(compared, years, called))
    st.html(f'<div class="co-table co-peers"><table><thead><tr class="over"><th></th>{over}</tr><tr><th>Company</th>{head}</tr></thead><tbody>{body}</tbody><tfoot>{foot}</tfoot></table></div>')
    with st.container(key="co_peer_buttons"):
        for i, other in enumerate(chosen.index):
            st.button(countries.short(other), key=f"peer_{i}", on_click=stock_view.open_stock, args=(other,))
    blocks.words([
        ("Market Cap", "What the whole company is worth"), ("1 Year", "The return over the past year, with dividends"), ("P/E", blocks.explain("P/E")),
        ("P/E Next 12 Months", blocks.explain("Forward P/E")), ("EV / EBITDA", blocks.explain("EV to EBITDA")), ("Growth, Latest Quarter", "The latest reported quarter against the same quarter a year before"),
        ("P / Sales", blocks.explain("Price to Sales")), ("P / Book", blocks.explain("Price to Book")), ("Net Margin", blocks.explain("Net Margin")), ("ROE", blocks.explain("Return on Equity")), ("ROCE", blocks.explain("ROCE")), ("Debt to Equity", blocks.explain("Debt to Equity")),
        ("Usual", "The middle value of the stock's own past years"), ("Middle", "Half of the other companies are above it and half below"), ("n/a", "Not available, or it would mean nothing, such as a P/E after a loss"),
    ])
    left, right = st.columns(2, vertical_alignment="center")
    if len(group) > PEERS:
        left.toggle(f"Show All {len(group)}", key="co_all_peers")
    with right.container(horizontal=True, horizontal_alignment="right"):
        data.link_to("Compare", "Detailed Comparison", ":material/compare_arrows:", stocks=",".join([ticker, *rivals]))


def reports_of(ticker):
    listed = data.load("reports")
    return listed[listed["ticker"].eq(ticker)] if len(listed) else pd.DataFrame(columns=["kind", "filed", "period", "url"])


def _quarter_note(end, reports):
    """Which quarter is shown, and whether a newer report is out whose figures aren't in the data yet."""
    if end is None:
        return ""
    ends = pd.to_datetime(reports.loc[reports["kind"].isin(["annual", "quarterly"]), "period"])
    if (ends > end + pd.Timedelta(days=45)).any():
        return f"The three months to {_month(end)}. A newer report is out, under Documents, and its figures aren't here yet."
    return f"The three months to {_month(end)}, from its newest {'report to the SEC' if country_choice.current().filings else 'report on Yahoo Finance'}."


def _filing_links(columns, reports):
    """The report behind each quarter, matched by the date its period ended."""
    filed = reports[reports["kind"].isin(["annual", "quarterly"])].dropna(subset=["period"])
    ends = pd.to_datetime(filed["period"])
    links = []
    for column in columns:
        near = (ends - pd.Timestamp(column)).abs() <= pd.Timedelta(days=10)
        links.append(filed.loc[near, "url"].iloc[0] if near.any() else None)
    return links


def _announcements(ticker):
    listed = data.load("filings")
    return listed[listed["ticker"].eq(ticker) & listed["form"].str.startswith("8-K")] if len(listed) else listed


def _day(value):
    when = pd.Timestamp(value)
    return f"{when:%b} {when.day}, {when.year}"


def _fiscal_year(period):
    """A year that ends in the first days of January belongs to the year before."""
    return f"Fiscal Year {(pd.Timestamp(period) - pd.Timedelta(days=10)).year}"


def newest_documents(ticker, reports):
    """The newest announcement, yearly report and quarterly report, for the short form on a phone."""
    out = [("Announcement", r.topic, _day(r.filed)) for r in _announcements(ticker).sort_values("filed", ascending=False).head(1).itertuples()] if len(_announcements(ticker)) else []
    for kind, name, said in (("annual", "Annual Report", _fiscal_year), ("quarterly", "Quarterly Report", lambda period: f"Quarter to {_month(period)}")):
        out += [(name, said(r.period), _day(r.filed)) for r in reports[reports["kind"].eq(kind)].sort_values("filed", ascending=False).head(1).itertuples()]
    return out


def draw_documents(ticker, reports, colors):
    st.html(calls_view.style(colors))
    news, day = _announcements(ticker), _day

    def box(title, items):
        lines = "".join(f"<li>{_link(url, text)}<small>{html.escape(note)}</small></li>" for text, note, url in items)
        return f'<div class="co-doc"><h3>{title}</h3><ul>{lines or "<li><small>None on record.</small></li>"}</ul></div>'

    def of(kind):
        return reports[reports["kind"].eq(kind)].itertuples()

    boxes = [
        box("Announcements", [(r.topic, day(r.filed), r.url) for r in news.itertuples()]),
        box("Annual Reports", [(_fiscal_year(r.period), f"10-K, {day(r.filed)}", r.url) for r in of("annual")]),
        box("Quarterly Reports", [(f"Quarter to {_month(r.period)}", f"10-Q, {day(r.filed)}", r.url) for r in of("quarterly")]),
    ]
    st.html(f'<div class="co-papers"><div class="co-docs">{"".join(boxes)}</div>{calls_view.box(reports)}</div>')


# ---------------------------------------------------------------- the page


# Statements change once a day at most, but a page is drawn again after every click, and twice when it opens. The keys hold
# everything that the results depend on: the company, the files' dates and the figures that move with today's price.
def _files(*tickers):
    return country_choice.current().code, data.statements_version(tickers), data.modified("monthly_closes")


@st.cache_resource(show_spinner=False, max_entries=200)
def _ratios(ticker, files, sector, now, _periods, _closes):
    return company_ratios.ratio_table(_periods, _closes, sector, dict(now))


@st.cache_resource(show_spinner=False, max_entries=200)
def _compared(ticker, files, rows, _row, _periods, _closes, _rivals):
    return brief.compare(_row, _periods, _closes, _rivals, every=True)


def _beside_rivals(table, ticker, row, periods):
    """(its closest competitors, its ratios next to theirs and to its own past, how many years that past covers, the same ratios with those that it lacks)."""
    rivals = {other: (table.loc[other], data.load_periods(other)) for other in closest_peers(table, ticker, PEERS)}
    whole, years = _compared(
        ticker, _files(ticker, *rivals), tuple(tuple(map(str, line)) for line in (row, *(line for line, _ in rivals.values()))),
        row, periods, _closes_of(ticker), list(rivals.values()),
    )
    return rivals, brief.known(whole), years, whole


def _asked(table, row, periods, compared, expected, today):
    """What today's price asks for."""
    country = country_choice.current()
    return case.asked(row, periods, expected, case.ordinary_pe(table, country.code), case.ordinary_margin(table, row["sector"], country.code), case.WANTED[country.code], today, next((line.usual for line in compared if line.key == "pe"), np.nan))


def _questions(ticker, row, periods, compared, expected, asks, today):
    """The questions its figures raise."""
    country, (_, flags) = country_choice.current(), stock_flags(ticker)
    money, exact = (functools.partial(write, country=country) for write in (countries.money, countries.exact))
    return case.questions(row, periods, compared, expected, flags, asks, home_stories.short_name(row["company"]), money, exact, today, case_view.history(), case_view.counted() if country is countries.US else None)


def _called(table, ticker):
    """What the companies beside a stock are."""
    return "competitors" if same_business(table, ticker) else "similar companies"


def _lead(row, periods, compared, asks, changes, ready, moat, called):
    """The One Thing to Know, or None."""
    return stock_lead.one_thing(
        home_stories.short_name(row["company"]), periods, compared, case.sure_of_pe(row, periods), asks, () if row["sector"] == "Financials" else changes, answers.urgent(ready), moat, dollars, called,
    )


def lead_of(ticker):
    """The same for Home, below a story about the company. It takes the last close, not a price from during the day."""
    today = pd.Timestamp.now(tz=country_choice.current().zone).tz_localize(None).normalize()
    table = data.scan_table()
    row, periods = table.loc[ticker], data.load_periods(ticker)
    _, compared, *_ = _beside_rivals(table, ticker, row, periods)
    asks, (_, changes) = _asked(table, row, periods, compared, data.estimates_of(ticker), today), brief.latest_quarter(periods, row["sector"])
    return _lead(row, periods, compared, asks, changes, case_view.answers_of(row, periods, today), case_view.moat_of(ticker, periods, today), _called(table, ticker))


def draw_company_page(ticker, stocks, colors, came_back, watch_button, draw_scans):
    """The functions passed in draw parts that other files own."""
    _style(colors)
    panels.style(colors)
    case_view.style(colors)
    stock_lines.style(colors)
    one_page_report.draw_style(colors)
    today = pd.Timestamp.now(tz=country_choice.current().zone).tz_localize(None).normalize()
    table = at_live_price(data.scan_table(), ticker)
    row, periods, reports, expected = table.loc[ticker], data.load_periods(ticker), reports_of(ticker), data.estimates_of(ticker)
    has = len(periods) > 0
    quarters, years = (tables.pick(periods, QUARTER), tables.pick(periods, YEAR)) if has else (periods, periods)
    with_ttm = pd.concat([years, tables.pick(periods, LATEST)], ignore_index=True) if has else periods
    none = tables.Table([], [], [])
    sheets = {
        "Quarters": tables.income_table(quarters) if len(quarters) else none,
        "Profit and Loss": tables.income_table(with_ttm) if has else none,
        "Balance Sheet": tables.balance_table(periods) if has else none,
        "Cash Flow": tables.cash_table(years, row["sector"]) if has else none,
        "Ratios": _ratios(ticker, _files(ticker), row["sector"], tuple({**facts.multiples(row), "roe": row["returnOnEquity"]}.items()), periods, _closes_of(ticker)) if has else none,
    }
    country = country_choice.current()
    if country is countries.INDIA:
        sheets = {name: _in_crores(sheet) for name, sheet in sheets.items()}

    # Where the scan data has no ROCE, the newest year in the ratio table stands in.
    if pd.isna(row["roce"]) and has:
        found = next((line for line in sheets["Ratios"].rows if line.label == "ROCE %"), None)
        if found:
            table = table.copy()
            table.at[ticker, "roce"] = found.values[-1]
            row = table.loc[ticker]

    # The same companies stand in the peer table and behind the competitors' figures above it.
    rivals, compared, past_years, whole = _beside_rivals(table, ticker, row, periods)

    units = ("In millions of dollars, from SEC filings." if country is countries.US else "In crores of rupees, from the company's reports through Yahoo Finance.") + (" TTM is the latest twelve months." if "TTM" in sheets["Profit and Loss"].columns else "")

    ready = case_view.answers_of(row, periods, today)
    ready.sort(key=lambda one: one.key != "money")  # what it lives on comes first
    drives = sales_over_time_view.of(ticker, row, periods, data.filed_history(ticker) if ticker in data.filed_tickers() else None) if country is countries.US else None
    if drives:  # the same question over many years
        ready = [one for one in ready if one.key != "money"]
    quarter_told = any(one.key == "changed" for one in ready)  # its answer stands in for the block about the quarter
    asks = _asked(table, row, periods, compared, expected, today)
    found = _questions(ticker, row, periods, compared, expected, asks, today)
    moat = case_view.moat_of(ticker, periods, today)
    sides = case_view.sides_of(ticker, row)
    end, changes = brief.latest_quarter(periods, row["sector"])
    called = _called(table, ticker)
    flagged = _flags_of(ticker)
    lead = _lead(row, periods, compared, asks, changes, ready, moat, called)
    if lead and lead.block == "peers" and ONE_TIME in (*flagged[2], *flagged[3]):  # its P/E rests on a gain that won't come back
        lead = None
    points = panels.points(periods, row, case_view.points_of(sides), bool(lead) and lead.block == "financials")
    asked = _six(ticker, row, periods, compared, facts.valuation(row, expected, today)["P/E"][1], moat, changes, points, case_view.points_of(sides), called, stock_lead.compared_with(lead, called))
    foreign = data.foreign_history(ticker) if country is countries.US and not has else ()  # in its own currency, so only for its statements and two of the answers
    read = foreign if len(foreign) or has or country is not countries.US or ticker not in data.filed_tickers() else data.filed_history(ticker)
    if len(read):
        own, kept = foreign["money"].iloc[0] if len(foreign) else money_names.DOLLARS, read[read["kind"].eq(statement_sheets.history.YEAR)].sort_values("end")["netIncome"]
        if lead and lead.block == "peers" and len(kept) and not kept.iloc[-1] > 0:  # Yahoo's P/E beside a loss in its own report
            lead = None
        asked = stock_lead.abroad(asked, read[read["kind"].eq(statement_sheets.history.YEAR)].sort_values("end"), money_names.sign(own), money_names.name(own), own not in money_names.FAST_PRICES)
    filed = foreign if len(foreign) or country is not countries.US or ticker not in data.filed_tickers() else filed_history.with_newest_debt(data.filed_history(ticker), periods)
    prepared = statement_sheets.prepare(filed) if len(filed) else None
    falls = data.moves_of(ticker) or ()
    due, fears = (debt_due_view.of(ticker, row, today), company_worries_view.of(ticker)) if country is countries.US else (None, None)
    latest = headlines(ticker, int(pd.Timestamp.now(tz="UTC").timestamp())) if country.filings else []
    short_name, exact, brief_money = home_stories.short_name(row["company"]), panels.exact, functools.partial(answers._brief, country=country)
    future = facts.valuation(row, expected, today)["EV / Sales"][1]
    values = overview.values(row, periods, whole, figures(row, future), today, exact, brief_money)
    taller = LINE * max(0, sum(len(lines) for _, lines in values) - BESIDE_CHART) if data.story_of(ticker) is None else 0
    overview_style = overview.style(colors, taller)
    alone = len(sides) == 1 and not latest  # as in India, where only the analysts are known: beside the news instead of in a row of its own
    with st.container(key="company"):
        st.html(overview_style)
        visitor_tools.draw_report_script()  # before the button, which does nothing without it
        with st.container(key="group_open"), blocks.block("top"):
            draw_top(
                ticker, table, watch_button,
                lambda: members.only("report", lambda: one_page_report.draw_stock_button(ticker, row, periods, found, sides, asks, price_now(ticker), today, case_view.history(), moat)),
                overview.what_it_is((data.about_company(ticker) or {}).get("text", "")),
            )
        with st.container(key="co_bar", horizontal=True, vertical_alignment="center"):
            _nav()
            came_back()
        if country is countries.US:
            takeovers_view.draw_strip(ticker, colors)
        with st.container(key="ov_alerts"):
            st.html(overview.alerts(flagged, ready, [*points[1][0], *points[1][1]], periods))
        with st.container(key="group_overview"):
            with blocks.block("quick-answer"):
                draw_answer(overview.shorter(asked), points, case_view.lead(lead), overview.counted_from(ready, periods))
            with blocks.block("ov-strip"):
                st.html(overview.strip(values))
            with st.container(key="ov_chart"):
                wide, narrow = st.columns([3, 1])
            with wide:
                chart = blocks.block("chart")
            narrow.html(overview.side(values))
            st.html(overview.page(
                overview.growing(data.long_record(ticker), years, long_record, years.assign(debt=np.nan) if row["sector"] == "Financials" and has else years if case.same_money(row, periods) else years.head(0), brief_money),
                overview.pair(overview.sells(drives, short_name), overview.price(asks, whole, expected, country.sign, called, overview.loses(periods))),
                overview.wrong(row, periods, flagged, ready, due, fears, falls, case_view.counted() if country is countries.US else None, country, today),
                *([] if alone else [overview.who(sides, brief_money)]),
                overview.pair(overview.who(sides, brief_money) if alone else "", overview.fresh(case_view.dates_ahead(ticker, row, expected, today), case_view.news_of(ticker)), overview.headlines(latest)),
            ))
        with st.container(key="group_key-numbers"):
            with blocks.block("key-numbers"):
                draw_key_numbers(table, ticker, periods, future, whole, past_years, called)
            six = overview.six_years(prepared, expected) if prepared and not len(foreign) else ""
            if six:
                with blocks.block("six-years"):
                    st.html(six)
        with chart:  # it stands on the first tab, but is drawn after the key numbers, which ask the browser for the last thing that this waits for
            # The page is drawn again as soon as the browser has said what it keeps. The chart is by far the largest part,
            # so it waits for that moment instead of being sent twice.
            if all(browser_store.is_ready(name) for name in ("ratios", country_choice.stored("watchlist"))):
                draw_chart(ticker, colors, taller)
                if data.story_of(ticker) is not None:
                    st.html('<label class="ov-tools"><input type="checkbox">Chart Tools</label>')
            else:
                st.container(height=CHART_ROOM, border=False)
        with st.container(key="group_financials"):
            if not quarter_told:
                with blocks.block("quarter", "What Changed This Quarter", _quarter_note(end, reports)):
                    panels.draw_quarter(ticker, changes, today)
            past = long_record.page(data.long_record(ticker), years)
            cards, *every_year = long_record.parts(data.long_record(ticker), years)
            money, rise, abroad, each = foreign["money"].iloc[0] if len(foreign) else money_names.DOLLARS, True, "", ""
            if len(foreign):
                cards, every_year = "", ()  # those are in dollars, which some of these companies state beside their own currency
                rise = money not in money_names.FAST_PRICES
                abroad, each = financials_view.of_foreign(home_stories.short_name(row["company"]), foreign, row.get("country"))
            if len(filed):
                financials_view.draw_style(colors)
            nothing = not (len(filed) or past or any(sheet.rows for sheet in sheets.values()))
            with blocks.block("financials", "Financial Statements" if len(filed) else "Results Year by Year", "" if nothing else abroad or financials_view.units(filed) if len(filed) else units.replace("In millions", "Tables are in millions") if past else units, grows="history" if len(filed) else ""):
                american = grown = None
                if len(filed):
                    name = home_stories.short_name(row["company"])
                    newest, lines = statement_sheets.sheet(prepared, statement_sheets.INCOME, statement_sheets.history.YEAR, 4)
                    ended = pd.to_datetime(periods["periodEnd"])[periods["kind"].eq(LATEST)].max() if has else pd.NaT
                    recent = {line.label: line.values[-1] for group in lines for line in group.lines} if len(newest) and pd.notna(ended) and abs((newest["end"].iloc[-1] - ended).days) <= 10 else None
                    american = ratio_view.american(sheets["Ratios"], recent)
                    grown = long_view.page(name, filed, statement_sheets.is_bank(newest) if len(newest) else False, "".join(every_year)) if rise else ""
                    grown = money_names.in_money(grown, money)
                    financials_view.draw_answer(prepared, long_record.style(colors) + cards if cards else "", financials_view.changed_estimate(prepared, data.load("changed_estimates"), ticker), money)
                if table_files.KEEP:
                    short = countries.short(ticker)
                    old = {name: sheets[sheet] if not american or name != "ratios" else american._replace(rows=[line for line in american.rows if line.group != ratio_view.MAIN]) for name, sheet in SHEETS.items() if sheets[sheet].rows and not (len(filed) and name != "ratios")}
                    table_files.KEEP(ticker, {**(financials_view.for_excel(prepared, row["company"], short, money) if len(filed) else {}), **{name: (f"{short}-{name}.xlsx", export(ticker, row["company"], {SHEETS[name]: sheet})) for name, sheet in old.items()}})
                if nothing:
                    st.html(f'<div class="co-none">{no_statements(ticker, home_stories.short_name(row["company"]))}</div>')
                else:
                    tables_box = st.container(key="fs_tables")
                    shown = {name: title for name, title in (COMPLETE if len(filed) else FINANCIALS).items() if ((grown if len(filed) else past) or name != "long-term") and not (len(filed) and name == "ratios" and not american.rows)}
                    filled = next((title for name, title in shown.items() if len(filed) or name == "long-term" or sheets[SHEETS[name]].rows), None)  # never open on an empty table
                    tabs = dict(zip(shown, tables_box.tabs(list(shown.values()), default=filled)))
                    meant = {}
                    for name, tab in tabs.items():
                        with tab:
                            if name == "long-term":
                                st.html(long_record.style(colors) + (grown or past))
                            elif len(filed) and name in financials_view.ANCHORS:
                                meant |= financials_view.draw_sheet(name, prepared, ticker, money, each)
                            elif american and american.rows:
                                st.html(ratio_view.page(american, home_stories.short_name(row["company"]), _month, ended if pd.notna(ended) else None, table_files.button(ticker, name)))
                                meant |= {line.label: line.about for line in american.rows}
                            else:
                                sheet, links = sheets[SHEETS[name]], name == "quarters"
                                if sheet.rows and (get := table_files.button(ticker, name)):
                                    st.html(get)
                                meant |= dict(draw_table(sheet, _filing_links(sheet.columns, reports) if links else None, seasons=links))
                    with tables_box:
                        blocks.words(list(meant.items()))
            if due:
                with stock_lines.block("debt-due", debt_due_view.TITLE, line=debt_due_view.headline(due), short=debt_due_view.short(due)):
                    debt_due_view.draw(due, home_stories.short_name(row["company"]), row, periods, today, colors)
        with st.container(key="group_valuation"):
            with stock_lines.block("expects", "What Today's Price Expects", "How fast the business has to grow to be worth what a share costs.", short=stock_lines.expects(asks)):
                case_view.draw_expects(ticker, row, asks, periods)
            counted = panels.as_analysts_count(expected, periods)
            own = own_estimates.shown(data.own_estimates_of(ticker), periods, expected, today)
            with stock_lines.block("estimates", "Our Estimates and Analysts'" if own else "Analyst Estimates", short=stock_lines.estimates(expected, _short_sales, panels.exact, counted)):
                if own:
                    members.part("estimates", f"What Do We Expect {home_stories.short_name(row['company'])} to Earn?",
                                 "Our own estimates of its sales and profit beside the analysts', with how often each was right.", lambda: panels.draw_own_estimates(own))
                    st.html('<h3 class="co-apart">What Analysts Expect</h3>')
                panels.draw_estimates(row, expected, today, counted)
            changed = outlooks.of(ticker, today, outlooks.newest_results(data.load("filings"), ticker)) if country is countries.US else None
            if changed:
                name = home_stories.short_name(row["company"])
                with stock_lines.block("outlook", outlooks_view.title(name), line=outlooks_view.headline(changed, name)):
                    outlooks_view.draw(changed, name, colors)
            with blocks.block("returns", "Historical Returns"):
                draw_returns(ticker, row, periods, today)
        with st.container(key="group_business"):
            with stock_lines.block("about", "About", line=stock_lines.about(row, (data.about_company(ticker) or {}).get("text", ""))):
                draw_about(table, ticker, str(expected["chief"]) if expected is not None and pd.notna(expected["chief"]) else "", today)
            if drives:
                with stock_lines.block("sales-parts", f"What Drives {home_stories.possessive(home_stories.short_name(row['company']))} Sales?", line=sales_over_time_view.headline(drives), short=sales_over_time_view.short(drives)):
                    sales_over_time_view.draw(drives, colors)
            if moat:
                kinds = case_view.moat_types_of(ticker)
                with stock_lines.block("moat", "Does It Have a Moat?", "A moat is what keeps rivals from taking its profit. " + ("Here is what could protect it, and whether that shows in its figures." if kinds and kinds["types"] else "It can't be seen, but it leaves marks in the figures. We check six."), line=moat_checks.summary(moat), short=stock_lines.moat(moat, case_view.kinds_of(kinds))):
                    case_view.draw_moat(moat, kinds, colors)
        with st.container(key="group_peers"):
            with stock_lines.block("peers", "Peer Comparison", f"{'The companies closest to it in business and size.' if called == 'competitors' else 'Few companies of its industry are close to its size, so these are large ones of its sector. They are not all its competitors.'} {_trail(row)}", short=stock_lines.past(whole, past_years, panels.ratio, called) + stock_lines.peers(ticker, table.loc[[ticker, *sorted(rivals, key=lambda other: -table.at[other, "marketCap"])]], home_stories.short_name, dollars)):
                draw_peers(ticker, table, list(rivals), whole, past_years, called)
                with st.expander("Ready-Made Screens It Is In"):
                    draw_scans()
        owned = panels.owner_groups(ticker, row)
        with st.container(key="group_owners"):
            case_view.draw_sides(sides)
            paid = boss_pay.of(ticker, today) if country is countries.US else None
            years = country is countries.US and boss_years_view.has(ticker)
            if paid or years:
                name = home_stories.short_name(row["company"])
                with stock_lines.block("boss-pay", boss_pay_view.title(name), line=boss_years_view.headline(ticker, name) if years else boss_pay_view.headline(paid, name)):
                    if years:
                        boss_years_view.draw_company(ticker, colors, paid.boss if paid else "")
                    if paid:
                        boss_pay_view.draw(paid, name, colors)
                    else:
                        st.html('<div class="by"><p><a href="boss-pay" target="_self">See Other Companies’ Bosses</a></p></div>')
            with stock_lines.block("investors", "Shareholding Pattern", "Who owns the company. Press + to see the names.", short=stock_lines.owners(owned, panels.owner_names())):
                shares = tables.share_table(periods) if has else none
                panels.draw_owners(ticker, row, table_html(_in_crores(shares) if country is countries.INDIA else shares) if shares.rows else "")
        with st.container(key="group_risks"):
            with blocks.block("flags", "Red Flags in the Filings" if country.filings else "Red Flags in the Accounts",
                              "Warning signs in its reports to the SEC." if country.filings else "Warning signs in its yearly reports."):
                if country.filings:
                    what_next_view.draw_on_stock(ticker, colors)
                draw_stock_flags(ticker)
            if ready:
                with blocks.block("answers", f"{answers.NUMBERS[len(ready)].title()} Answers About {home_stories.short_name(row['company'])}", f"Worked out by us from its {'official filings' if country.filings else 'published results'}."):
                    case_view.draw_answers(ticker, row, ready, colors)
            elif found:
                with blocks.block("questions", "Questions to Ask First", "What stands out most in its figures, picked by fixed rules. A question is a reason to look, not to buy or sell."):
                    case_view.draw_questions(ticker, row, found)
            if fears:
                name, added = home_stories.short_name(row["company"]), fears
                with stock_lines.block("new-fears", "What It Newly Fears", line=company_worries_view.headline(name, added)):
                    company_worries_view.draw_on_stock(ticker, name, colors)
            if country.filings and sec_letters_view.of(ticker):
                name = home_stories.short_name(row["company"])
                with stock_lines.block("sec-letters", "What the SEC Asked", "The SEC checks companies' reports and sends its questions as a letter. Letters and answers become public weeks after a review ends.", line=sec_letters_view.headline(name, sec_letters_view.of(ticker)[0]), short=""):
                    sec_letters_view.draw(ticker, name, colors)
        with st.container(key="group_reports"):
            with stock_lines.block("new", "What's New and What's Next", short=stock_lines.news(case_view.news_of(ticker)), phone_title=True):
                case_view.draw_new(ticker, row, expected, today)
            if country.filings:  # no news is collected for India
                with blocks.block("news", "Latest News"):
                    draw_news(latest)
            if country.filings:
                with stock_lines.block("documents", "Documents", "The company's own reports, on the SEC's website.", short=stock_lines.documents(newest_documents(ticker, reports))):
                    draw_documents(ticker, reports, colors)
        st.caption(
            f"Prices and ratios come from Yahoo Finance{' and statements from SEC filings' if country.filings else ', and so do the statements'}. Either can be late or wrong, "
            "so check the filings before acting. This is a starting point for research, not advice."
        )
        case_view.draw_script()
