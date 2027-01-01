"""The app's shell: the top bar, the pages and how visitors move between them.

Reads saved files and never calls Yahoo Finance. market_live.py downloads each new market snapshot from GitHub.
Run with:  streamlit run app.py
"""

from pathlib import Path

import pandas as pd
import streamlit as st

import fresh_code

# Before the app's own imports, so a deploy never mixes old and new code, or new code and results cached by the old.
if fresh_code.forget_changed_modules():
    st.cache_data.clear()
    st.cache_resource.clear()
    # This very file may be the old one, kept in memory while another visitor has the app open. The new one runs in
    # its place. st.rerun would do that too, but this early it forgets which page was asked for and opens Home.
    fresh_code.forget_app()
    exec(compile(Path(__file__).read_text(encoding="utf-8"), __file__, "exec"))
    st.stop()

import account
import blocks
import boss_pay_view
import company_worries_view
import countries
import company_signs_view
import country_choice
import dilution_view
import fund_reports_view
import growth_view
import indian_market_view
import insights_view
import indian_markets
import market_names
import look
import memory
import moved_view
import options_view
import pulse_view
import screener_engine
import screener_view
import smart_money_view
import stock_view
import stories_view
import private_loans_view
import takeovers_view
import technical_engine
import terms_view
import tool_data
import warm_up
import what_next_view
import wording
from all_tests_view import draw_backtest
from calculators_view import draw_calculators
from charts_view import draw_charts
from company_page import draw_company_page
from compare_view import draw_compare
from funds_view import draw_funds
from landing_view import draw_landing
from listings_view import draw as draw_listings
from market_page import draw_page as draw_market_page
from markets_view import draw_markets
from methodology_view import draw_methodology
from options_view import draw_options
from portfolio_view import draw_portfolio
from privacy_view import draw_privacy
from returns_view import draw_returns_page
from scans_view import draw_scans, draw_stock_scans
from settings import BRAND, CORRELATION_LIMIT, TAGLINE
from smart_money_view import draw_smart_investors
import top_bar
from top_bar import draw_tabs, draw_top_bar
from usage import GOATCOUNTER_CODE, count_event, send_events
from watchlist_view import draw_watchlist, watch_button
from years_view import draw_years

memory.keep_low()
warm_up.start()

STALE_AFTER_DAYS = 14

# The logo from look.py in white and light green on a dark green tile, so that it shows on light and dark browser tabs.
TAB_ICON = Path(__file__).resolve().parent / "tab_icon.png"

st.set_page_config(page_title=f"{BRAND}: {TAGLINE.lower()}", page_icon=TAB_ICON, layout="wide")

COLORS = look.colors(False)  # never st.context.theme, which tells of the device and not of the site
CHART_COLORS = COLORS  # the name the tool pages know it by
st.html(look.style(COLORS))


# ---------------------------------------------------------------- data

# The files' modified times are part of the cache key, so refreshed data is picked up at once.
@tool_data.shared(max_entries=len(countries.COUNTRIES))
def load_stocks(modified, code):
    country = countries.named(code)
    stocks = tool_data.load("stocks", country)
    listed = tool_data.load("universe", country).drop_duplicates("ticker").set_index("ticker")["source"]
    # The technical strategies rank by these. A day on which few stocks have a price is a half-loaded one.
    prices = tool_data.load("prices", country)
    measured = technical_engine.measure(prices.dropna(thresh=prices.shape[1] // 2))
    figures = measured[[name for name in measured if name in screener_engine.FIGURES]].rename_axis("ticker").reset_index()
    return stocks.assign(indexes=stocks["ticker"].map(listed)).merge(figures, on="ticker", how="left")


def load_data():
    modified = tuple(tool_data.modified(name) for name in ("stocks", "universe", "prices"))
    try:
        if not (modified[0] and modified[2]):
            raise FileNotFoundError
        stocks, prices = load_stocks(modified, country_choice.current().code), tool_data.load("prices")
    except FileNotFoundError:
        st.info(
            "**No data yet.** Run `python fetch_data.py` once to create the `data/` folder, "
            "then refresh this page. If the app is deployed, commit `data/` to GitHub too.",
            icon=":material/download:",
        )
        st.stop()
    except (ValueError, KeyError) as error:
        st.error(f"The files in `data/` could not be read. Rerun `python fetch_data.py`. ({error})")
        st.stop()
    if stocks.empty or prices.empty:
        st.error("The files in `data/` are empty. Rerun `python fetch_data.py`.")
        st.stop()
    return stocks, prices


def warn_if_stale(prices):
    age = (pd.Timestamp.now().normalize() - prices.index.max()).days
    if age > STALE_AFTER_DAYS:
        st.warning(f"This data is {age} days old. Rerun `fetch_data.py` to refresh it.", icon=":material/schedule:")


# ---------------------------------------------------------------- the visitor's choices

# Streamlit forgets a control once the visitor is on a page without it, so the app keeps a copy.
KEPT_KEYS = (
    "preset", "sectors", "tickers",
    *screener_view.CONTROL_KEYS,
)


def restore_choices():
    for key, value in st.session_state.get("kept", {}).items():
        if key not in st.session_state:
            st.session_state[key] = wording.title(value) if key == "preset" else value  # a visit can begin before an update and go on after it


def keep_choices():
    kept = st.session_state.setdefault("kept", {})
    kept.update({key: st.session_state[key] for key in KEPT_KEYS if key in st.session_state})


# ---------------------------------------------------------------- pages

# Views that used to be tabs of Strategies and now have a page. Old links to them still work.
MOVED_TABS = {"Portfolio X-ray": "Portfolio", "Backtest": "Backtest", "Methodology": "How It Works"}
# Tabs of the Screener until December 27, 2026, by their ?kind=
MOVED_KINDS = {"smart-investors": "Top Investors", "smart-money": "Top Investors", "unusual-options": "Options"}


def open_view(name):
    """Go to a page or to a view of Strategies."""
    if name in PAGES:
        st.switch_page(PAGES[name])
    if name not in screener_view.VIEWS:
        st.switch_page(PAGES["Strategies"])
    # Streamlit remembers the last open view, which would otherwise win over the one asked for.
    st.session_state["tab"] = name
    st.switch_page(PAGES["Strategies"], query_params={"tab": name})


def landing_page():
    stocks, prices = load_data()
    draw_landing(stocks, prices, COLORS, PAGES, open_view)


def scans_page():
    # Strategies used to live at this address, and its views were named in it.
    tab = wording.title(st.query_params.get("tab", ""))
    if tab in MOVED_TABS:
        st.switch_page(PAGES[MOVED_TABS[tab]])
    if tab in screener_view.VIEWS or tab == "Shortlist":
        open_view(tab)
    params = st.query_params.to_dict()
    moved = MOVED_KINDS.get(params.pop("kind", None)) or ("Top Investors" if smart_money_view.PARAM in params else None)
    if moved:
        st.switch_page(PAGES[moved], query_params=params)
    draw_scans(CHART_COLORS)


def strategies_page():
    if st.query_params.get("kind") == "options":  # a tab here until December 27, 2026
        key = st.query_params.get(options_view.PARAM)
        st.switch_page(PAGES["Options"], query_params={options_view.PARAM: key} if key else {"view": options_view.STRATEGIES})
    stocks, prices = load_data()
    warn_if_stale(prices)
    screener_view.draw_screener(stocks, prices, COLORS)


def stock_page():
    stocks, prices = load_data()
    ticker = stock_view.requested_stock()
    if st.session_state.pop("name_stock", False):
        ticker = st.query_params[stock_view.PARAM] = st.session_state["last_stock"]
    # The browser's Back button can land on this page without a ticker. Writing the address again there
    # would undo every press of Back, so the same stock is shown and the address is left alone.
    ticker = ticker or st.session_state.get("last_stock", "")
    if ticker not in set(stocks["ticker"]):
        with blocks.block("intro"):
            tool_data.page_title(
                "Find a Stock", f"{ticker} isn't one of the {len(stocks):,} stocks covered here." if ticker
                else "Search for a ticker or company at the top of the page.",
            )
        return
    st.session_state["last_stock"] = ticker
    came_from, params = st.session_state.get("came_from", ("Screener", {}))

    def back():
        if st.button(f"Back to {came_from}", icon=":material/arrow_back:", type="tertiary"):
            st.switch_page(PAGES[came_from], query_params=params)

    draw_company_page(
        ticker, stocks, COLORS, came_back=back, watch_button=watch_button,
        draw_scans=lambda: draw_stock_scans(ticker, tool_data.scan_matches()),
    )


def portfolio_page():
    stocks, prices = load_data()
    draw_portfolio(stocks, prices, CORRELATION_LIMIT, COLORS, lambda: count_event("portfolio"))


def backtest_page():
    draw_backtest(COLORS)


def methodology_page():
    draw_methodology(bool(GOATCOUNTER_CODE), COLORS)


def markets_page():
    (draw_markets if country_choice.current() is countries.US else indian_market_view.draw_markets)(CHART_COLORS)


def market_page():
    draw_market_page(CHART_COLORS)


def compare_page():
    draw_compare(CHART_COLORS)


def returns_page():
    draw_returns_page(CHART_COLORS)


def years_page():
    draw_years(CHART_COLORS)


def charts_page():
    draw_charts(CHART_COLORS)


def listings_page():
    draw_listings(CHART_COLORS)


def funds_page():
    draw_funds(CHART_COLORS)


def watchlist_page():
    draw_watchlist(COLORS)


def old_owners_page():  # pages of their own until December 30, 2026
    st.switch_page(PAGES["Market"], query_params=pulse_view.address("insiders"))


def old_filings_page():
    st.switch_page(PAGES["Market"], query_params=pulse_view.address("announcements"))


def what_next_page():
    what_next_view.draw_page(COLORS, load_data, CORRELATION_LIMIT)


def worries_page():
    company_worries_view.draw_page(COLORS)


def private_loans_page():
    private_loans_view.draw_page(COLORS)


def dilution_page():
    dilution_view.draw_page(COLORS)


def boss_pay_page():
    boss_pay_view.draw_page(COLORS)


def takeovers_page():
    takeovers_view.draw_page(COLORS)


def insights_page():
    insights_view.draw_page(COLORS, top_bar.questions(), PAGES, top_bar.GROWING)


def fund_reports_page():
    fund_reports_view.draw_page(COLORS)


def industry_sales_page():
    company_signs_view.draw_page(COLORS)


def growth_page():
    growth_view.draw_page(COLORS)


def calculators_page():
    draw_calculators(CHART_COLORS)


def old_scans_page():
    scans_page()


def old_smart_money_page():
    st.switch_page(PAGES["Top Investors"], query_params=st.query_params.to_dict())


def old_smart_investors_page():  # their name until December 27, 2026
    st.switch_page(PAGES["Top Investors"], query_params=st.query_params.to_dict())


def top_investors_page():
    draw_smart_investors(COLORS)


def old_unusual_options_page():  # a page of its own until December 27, 2026
    st.switch_page(PAGES["Options"])


def options_page():
    draw_options(COLORS)


def account_page():
    account.draw_account()


def stories_page():
    stories_view.draw_stories(COLORS)


def privacy_page():
    draw_privacy()


def terms_page():
    terms_view.draw_terms(account.contact())


OLD_SCREENER, OLD_SMART_MONEY, OLD_SMART_INVESTORS, OLD_UNUSUAL_OPTIONS, OLD_OWNERS, OLD_FILINGS = OLD = ("Old Screener", "Old Smart Money", "Old Smart Investors", "Old Unusual Options", "Old Owners", "Old Filings")

# Every page, by the name the menu and the search show. The logo leads Home, and tables lead to a Stock.
PAGES = {
    "Home": st.Page(landing_page, title="Home", default=True),
    "Stock": st.Page(stock_page, title="Stock", url_path="stock"),
    "Market": st.Page(markets_page, title="Market Dashboard", url_path="markets"),
    "One Market": st.Page(market_page, title="All Markets", url_path="market"),
    "Screener": st.Page(scans_page, title="Screener", url_path="screener"),
    "Strategies": st.Page(strategies_page, title="Strategies", url_path="strategies"),
    "Top Investors": st.Page(top_investors_page, title="Top Investors", url_path="top-investors"),
    "Options": st.Page(options_page, title="Options", url_path="options"),
    "Portfolio": st.Page(portfolio_page, title="Portfolio", url_path="portfolio"),
    "New Listings": st.Page(listings_page, title="New Listings", url_path="listings"),
    "Funds": st.Page(funds_page, title="Funds", url_path="funds"),
    "Watchlist": st.Page(watchlist_page, title="Watchlist", url_path="watchlist"),
    "Charts": st.Page(charts_page, title="Charts", url_path="charts"),
    "Returns": st.Page(returns_page, title="Returns", url_path="returns"),
    "Over the Years": st.Page(years_page, title="Over the Years", url_path="over-the-years"),
    "Compare": st.Page(compare_page, title="Compare", url_path="compare"),
    "What Happens Next": st.Page(what_next_page, title="Risk Monitor", url_path="what-happens-next"),
    "Insights": st.Page(insights_page, title=insights_view.TITLE, url_path="insights"),
    "Company Fears": st.Page(worries_page, title="Company Fears", url_path="company-worries"),
    "Share Dilution Risk": st.Page(dilution_page, title="Share Dilution Risk", url_path="share-dilution-risk"),
    "What Bosses Are Paid For": st.Page(boss_pay_page, title=boss_pay_view.TITLE, url_path="boss-pay"),
    "Companies Being Bought": st.Page(takeovers_page, title="Companies Being Bought", url_path="takeovers"),
    "Private Loans": st.Page(private_loans_page, title="Private Loans", url_path="private-loans"),
    "Fund Reports": st.Page(fund_reports_page, title="Fund Reports", url_path="fund-reports"),
    "Calculators": st.Page(calculators_page, title="Calculators", url_path="calculators"),
    "Industry Sales": st.Page(industry_sales_page, title=company_signs_view.TITLE, url_path="industry-sales"),
    "Realistic Growth": st.Page(growth_page, title=growth_view.TITLE, url_path="realistic-growth"),
    "Backtest": st.Page(backtest_page, title="Backtest", url_path="backtest"),
    "Stories": st.Page(stories_page, title="Stories", url_path="stories"),
    "How It Works": st.Page(methodology_page, title="How It Works", url_path="methodology"),
    "Account": st.Page(account_page, title="Account", url_path="account"),
    "Privacy": st.Page(privacy_page, title="Privacy", url_path="privacy"),
    "Disclaimer and Terms": st.Page(terms_page, title=terms_view.TITLE, url_path=terms_view.PAGE),
    # Addresses that moved in December 2026. They lead to the same page, so that saved links keep working.
    OLD_SCREENER: st.Page(old_scans_page, title="Screener", url_path="scans"),
    OLD_SMART_MONEY: st.Page(old_smart_money_page, title="Top Investors", url_path="smart-money"),
    OLD_SMART_INVESTORS: st.Page(old_smart_investors_page, title="Top Investors", url_path="smart-investors"),
    OLD_UNUSUAL_OPTIONS: st.Page(old_unusual_options_page, title="Options", url_path="unusual-options"),
    OLD_OWNERS: st.Page(old_owners_page, title="Market Dashboard", url_path="owners"),
    OLD_FILINGS: st.Page(old_filings_page, title="Market Dashboard", url_path="filings"),
}


def page_name(page):
    return next(name for name, other in PAGES.items() if other is page)


def draw_us_only(name):
    with blocks.block("intro"):
        tool_data.page_title(name, f"This page covers US stocks only. There is no free source of the same data for {country_choice.current().name}.")
        st.button("Switch to the USA", type="primary", on_click=country_choice.pick, args=(countries.US.code,))


def draw_page(page):
    """The page, or an invitation to create an account if it needs one and the visitor has none."""
    name = page_name(page)
    draw_tabs(name)
    if not country_choice.has(name):
        draw_us_only(name)
    elif not account.needs_account(name):
        page.run()
    else:
        params = st.query_params.to_dict()
        if name == "Stock" and (ticker := stock_view.requested_stock() or st.session_state.get("last_stock")):
            params[stock_view.PARAM] = ticker
        account.draw_invitation(name, params)
    with st.container(key="footer"):
        terms_view.draw_line(PAGES)
    terms_view.draw_notice(COLORS)


def go_to_stock(page):
    """Open a stock that was clicked, searched for, or named in the address as ?stock=."""
    ticker = st.session_state.pop("open_stock", None)
    if page is PAGES["Stock"]:
        if ticker:
            st.query_params[stock_view.PARAM] = ticker
        return
    if page is PAGES["Charts"] and not ticker and stock_view.requested_stock():  # there it means the stock whose chart to show
        st.query_params["symbol"] = stock_view.requested_stock()
        del st.query_params[stock_view.PARAM]
        return
    ticker = ticker or stock_view.requested_stock()
    if not ticker:
        return
    if ticker in market_names.kinds(country_choice.current()):
        st.switch_page(PAGES["One Market"], query_params=market_names.address(ticker))
    funds = tool_data.load("fund_list")
    if len(funds) and ticker in set(funds["ticker"]) or ticker in indian_markets.NAMES:  # a fund has no filings to fill a stock page, so its chart opens
        st.session_state["chart_stock"] = st.session_state["chart_address"] = ticker
        st.switch_page(PAGES["Charts"])
    # Remembered so that the page's own Back button returns to the same page, view and scan.
    params = {key: value for key, value in st.query_params.items() if key != stock_view.PARAM}
    name = page_name(page)
    st.session_state["came_from"] = ("Screener" if name in OLD else name, params)
    # The stock page writes the ticker into its address itself. Passing it here would first add it to this
    # page's address, and the browser's Back button would then bounce straight forward again.
    st.session_state["last_stock"], st.session_state["name_stock"] = ticker, True
    st.switch_page(PAGES["Stock"])


restore_choices()
country_choice.resolve()
tool_data.keep_pages(PAGES)
send_events()
page = st.navigation(list(PAGES.values()), position="hidden")  # top_bar.py draws the menu
account.go_back_after_sign_in(PAGES, page)
if country_choice.just_picked() and page is PAGES["Stock"]:  # the stock belongs to the other country
    st.switch_page(PAGES["Screener"])
go_to_stock(page)
draw_top_bar(load_data()[0], PAGES, PAGES["Screener"] if page_name(page) in OLD else page)
moved_view.draw()
if page is not PAGES["Strategies"]:
    for name in ("view_first", "strategy_address"):  # so that the next link there decides again
        st.session_state.pop(name, None)
draw_page(page)
country_choice.remember()
keep_choices()
