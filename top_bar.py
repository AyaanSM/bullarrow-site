"""The bar on every page: the logo, one search for everything, the main pages, and a menu with the rest.

To add a page, register it in PAGES in app.py and add a line to MENU here, or to ELSEWHERE if another page leads to it. The search picks it up by itself.

Wide windows have two rows: the logo and a wide search, and under them the main pages. Insights opens a list of our own research, each
page with one thing that it found, and More one of everything else, with a few words on what each is for. The second row goes while someone scrolls down. Where the
pages don't fit, look.py hides them and shows one Menu button with every page. The server can't know the width, so both are always sent.

Phones also get a bar at the bottom of the screen with Home and the four pages in ON_PHONES, which never slides away.
"""

import contextlib
from typing import NamedTuple

import streamlit as st

import account
import blocks
import countries
import country_choice
import investor_list
import look
import market_names
import members
import option_strategies
import page_look
import search_box
import stock_view
import tool_data
from settings import BRAND


class Item(NamedTuple):
    name: str
    icon: str
    page: str  # a name in app.py's PAGES
    params: dict = {}
    about: str = ""  # what it is for, in the More menu and under a name of the bar that someone points at


MAIN = [  # in the bar itself, in the owner's order: what happened, how risky it is and why come first
    Item("Markets", "monitoring", "Market", about="What stocks, rates and gold are doing"),
    Item("Risk Monitor", "warning", "What Happens Next", about="How risky the market, economy and companies look"),
    Item("Stories", "auto_stories", "Stories", about="What the news means, from our own research"),
    Item("Strategies", "tune", "Strategies", about="Rules for picking stocks, tested on the past"),
    Item("Screener", "explore", "Screener", about="Lists of stocks that pass clear checks"),
    Item("Top Investors", "account_balance", "Top Investors", about="What famous investors own and what they changed"),
    Item("Unusual Options", "bolt", "Options", about="Option trades far larger than usual"),
    Item("My Stocks", "pie_chart", "Portfolio", about="Prices, warnings and news for what you own"),  # always last. Portfolio and Watchlist, which are tabs of each other. See main_items
]
OPTION_STRATEGIES = Item("Option Strategies", "call_split", "Options", {"view": "strategies"}, about="How each one works and what it can lose")  # stands in for Unusual Options in a country without those
HOME = Item("Home", "home", "Home", about="Home: the market, our stories and your stocks")  # its icon alone, before the names
ON_PHONES = ("Markets", "Strategies", "Screener", "My Stocks")  # in the bar at the bottom of a phone, after Home

INSIGHTS = "Insights"  # our own research, which will be for paying members. It opens a list of its own in the bar, right after Home
FRONT = Item(INSIGHTS, "lightbulb", "Insights", about="What our own research found")  # its front page, see insights_view.py
GROWING = "Our deeper research. It will be part of Pro later, and we will tell you before that changes."  # a promise to visitors, see GROWS in blocks.py
QUESTIONS = {  # what the pages of Insights answer, in its menu and on its front page. A page that stands nowhere here joins the last one
    "Is a Company in Trouble?": ("Company Fears", "Share Dilution Risk"),
    "Is It Worth the Price?": ("Realistic Growth", "What Bosses Are Paid For"),
    "Where Is the Money Going?": ("Companies Being Bought", "Private Loans", "Industry Sales"),
}
MENU = {  # everything else, by group
    INSIGHTS: [
        Item("Company Fears", "description", "Company Fears", about="What companies warn the SEC about"),
        Item("Industry Sales", "factory", "Industry Sales", about="Which industries grow or shrink"),
        Item("Share Dilution Risk", "call_split", "Share Dilution Risk", about="Who may soon add many new shares"),
        Item("Companies Being Bought", "handshake", "Companies Being Bought", about="Open offers, and what holders get"),
        Item("Private Market", "assured_workload", "Private Loans", about="Loans, private equity and startups"),
        Item("Fund Reports", "grading", "Fund Reports", about="What a fund owns, costs and returned"),
        Item("What Bosses Are Paid For", "payments", "What Bosses Are Paid For", about="The goals behind their pay"),
        Item("Is This Growth Realistic?", "speed", "Realistic Growth", about="Can it grow as fast as its price needs?"),
    ],
    "Tools": [
        Item("Charts", "candlestick_chart", "Charts", about="Any stock's price, with room to draw"),
        Item("Compare", "compare_arrows", "Compare", about="Up to ten stocks side by side"),
        Item("Calculators", "calculate", "Calculators", about="Test what a price assumes"),
    ],
    "Read": [
        Item("How It Works", "menu_book", "How It Works", about="Where our figures come from and how we use them"),
    ],
}
# Pages that belong to another one, which links to them. They would repeat it in the menu, but the search finds them.
ELSEWHERE = [
    Item("Create Your Own", "edit_note", "Screener", {"view": "build"}),  # tabs of the Screener
    Item("On the Most Lists", "join_inner", "Screener", {"view": "match"}),
    Item("Returns", "show_chart", "Returns"),  # Compare
    Item("Over the Years", "timeline", "Over the Years"),  # Compare
    Item("Backtest", "history", "Backtest"),  # Strategies
    Item("Funds", "savings", "Funds"),  # One Market. Out of the menu since January 1, 2027, the owner's wish
    Item("New Listings", "rocket_launch", "New Listings"),  # Market Dashboard, Calendar
    Item("Company Announcements", "campaign", "Market", {"view": "Movers", "part": "Market Pulse", "pulse": "announcements"}),  # rows of Market Pulse
    Item("Insider Trades", "badge", "Market", {"view": "Movers", "part": "Market Pulse", "pulse": "insiders"}),
    Item("Earnings Calendar", "calendar_month", "Market", {"view": "Calendar", "part": "Company Results"}),  # parts of Markets
    Item("Economic Reports", "calendar_month", "Market", {"view": "Calendar", "part": "Economic Reports"}),
    Item("How Our Estimates Did", "fact_check", "Market", {"view": "Calendar", "part": "How Our Estimates Did"}),
    Item("Dividends and Splits", "calendar_month", "Market", {"view": "Calendar", "part": "Dividends and Splits"}),
    Item("Biggest Gainers", "swap_vert", "Market", {"view": "Movers", "movers": "Gainers"}),
    Item("Biggest Losers", "swap_vert", "Market", {"view": "Movers", "movers": "Losers"}),
    Item("Market Health", "monitor_heart", "Market", {"view": "Prices", "part": "Market Health"}),
    Item("All Markets", "public", "One Market"),
    Item("Portfolio", "pie_chart", "Portfolio"),  # My Stocks
    Item("Watchlist", "bookmark", "Watchlist"),  # My Stocks
    OPTION_STRATEGIES,  # the second tab of Unusual Options
]
PART_OF = {"Backtest": "Strategies", "Portfolio": "My Stocks", "Watchlist": "My Stocks"}  # which link of the bar is marked on a page that has none of its own
ITEMS = [*MAIN, FRONT, *(item for items in MENU.values() for item in items), *ELSEWHERE]


def _is_here(item):
    """Whether this country has the page."""
    return country_choice.has(item.page) and country_choice.has(item.name)


def main_items():
    """What the bar shows for this visitor. The Portfolio needs an account, so My Stocks starts with the Watchlist for whoever has none.
    fast_site/site.js leads those who are signed in to the Portfolio."""
    shown = [item for item in MAIN if _is_here(item)]
    if not country_choice.has("Unusual Options"):
        shown.insert(next((at for at, item in enumerate(shown) if item.name == "My Stocks"), len(shown)), OPTION_STRATEGIES)  # in its place
    return [item._replace(page="Watchlist") if item.name == "My Stocks" and members.has_outsiders() else item for item in shown]


def bottom_items():
    return [HOME, *(item for item in main_items() if item.name in ON_PHONES)]


def draw_tabs(current):
    """The two pages of My Stocks, above either of them."""
    if current in ("Portfolio", "Watchlist"):
        c = look.colors(False)
        st.html(f"""<style>
.st-key-page_tabs {{gap: 1.7rem; border-bottom: 1px solid {c["line"]}; margin-bottom: .2rem;}}
.st-key-page_tabs a, .st-key-page_tabs a:hover {{padding: .55rem 0 .65rem; border: 0; border-bottom: 3px solid transparent; border-radius: 0; background: none !important;}}
.st-key-page_tabs a p {{color: {c["muted"]} !important;}}
/* One width for both tabs and all their views, so that nothing jumps */
.block-container:has(.st-key-page_tab_open) {{max-width: 1280px !important;}}
.st-key-page_tab_open a {{border-bottom-color: {c["accent"]};}} .st-key-page_tab_open a p {{color: {c["accent"]} !important;}}
</style>""")
        tool_data.page_tabs(current, {"Portfolio": ("Portfolio", {}), "Watchlist": ("Watchlist", {})})


def other_names():
    """More words that find an investor, an option strategy, a market, a fund or a page, by (kind, key)."""
    funds = {}
    for symbol, ticker in tool_data.fund_symbols().items():
        funds.setdefault(("fund", ticker), []).append(symbol)
    for ticker, name in market_names.chart_funds({}).items():  # "Japan" finds EWJ, whose own name starts with iShares
        funds.setdefault(("fund", ticker), []).insert(0, name)
    return {**market_names.other_names(country_choice.current()), **{key: ", ".join(symbols) for key, symbols in funds.items()},
            **{("investor", key): words for key, words in investor_list.other_names().items()},
            **{("option", key): item.also for key, item in option_strategies.STRATEGIES.items()},
            ("tool", "Earnings Calendar"): "Calendar, Results Calendar, Company Results, Upcoming Earnings, Earnings This Week, Earnings Today", ("tool", "Economic Reports"): "Economic Calendar, Inflation, CPI, Jobs Report, Unemployment, GDP, Fed Meeting",
            ("tool", "How Our Estimates Did"): "BullArrow Estimates, Track Record, Our Misses, Forecast Accuracy", ("tool", "Dividends and Splits"): "Dividend Calendar, Stock Splits, Ex Dividend Date", ("tool", "New Listings"): "IPO, IPOs, IPO Calendar, New Companies", ("tool", "Biggest Gainers"): "Gainers, Top Gainers, Big Movers, Movers, Stocks Up Today", ("tool", "Biggest Losers"): "Losers, Top Losers, Stocks Down Today",
            ("tool", "Market Health"): "Fear and Greed, Market Mood, Market Breadth", ("tool", "Stories"): "News, Articles, Research", ("screen", "classic-value"): "Cheap Stocks, Undervalued Stocks, Value Stocks, PE Ratio, P/E Ratio, Low PE", ("screen", "covered-dividends"): "Dividend Stocks, Best Dividend Stocks", ("screen", "fast-growers"): "Growth Stocks",
            ("tool", "Portfolio"): "My Stocks, Holdings", ("tool", "Create Your Own"): "Build Your Own, Own Rules", ("tool", "Watchlist"): "My Stocks, Followed Stocks", ("tool", "Markets"): "Market Dashboard", ("tool", "Top Investors"): "Smart Investors, Smart Money", ("tool", "On the Most Lists"): "Scan Match", ("tool", "Risk Monitor"): "Warning Signs, What Happens Next, Bankruptcy, Recession, Market Crash", ("tool", "Company Fears"): "Company Worries, Risk Factors", ("tool", "Private Loans"): "Private Credit, BDC, Direct Lending, Business Development Companies, Loan Marks", ("tool", "Fund Reports"): "Mutual Funds, ETFs, Fund Fees, Expense Ratio, Fund Holdings, Cheaper Funds, Fund Grades", ("tool", "Share Dilution Risk"): "New Share Risk, New Shares, Dilution, Share Offerings, Warrants, Reverse Splits, Cash Runway", ("tool", "Companies Being Bought"): "Takeovers, Mergers, Acquisitions, Buyouts, Merger Arbitrage", ("tool", "Company Announcements"): "Results and Filings, SEC Filings", ("tool", "Insider Trades"): "Owners, Insider Buying"}


def search_options(companies):
    """What the search finds: tools first, then investors, option strategies, ready-made screens, markets, stocks and funds. Maps each choice to its label.

    companies has the largest first, because the search shows equally good matches in this order."""
    tools = {("tool", item.name): item.name for item in ITEMS if item.name != "My Stocks" and _is_here(item)}
    screens = {("screen", key): scan.name for key, scan in tool_data.screens().items()}
    stocks = {("stock", ticker): f"{countries.short(ticker)}, {companies[ticker]}" for ticker in companies}
    investors = {("investor", key): label for key, label in investor_list.labels(country_choice.current().code).items()}
    options = {("option", key): item.name for key, item in option_strategies.STRATEGIES.items()}
    funds = {("fund", ticker): f"{ticker}, {name}" for ticker, name in tool_data.fund_names().items() if ticker not in companies}
    known = {**companies, **{ticker: "" for _, ticker in funds}}
    charts = {("etf", ticker): f"{ticker}, {name}" for ticker, name in market_names.chart_funds(known).items()} if funds else {}
    return {**tools, **investors, **options, **screens, **market_names.labels(country_choice.current()), **stocks, **charts, **funds}


# One copy for everyone: Streamlit keeps what the search was drawn with for as long as a visit lasts.
@st.cache_resource(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _shared_options(modified, code, _stocks):
    return search_options(_stocks.sort_values("marketCap", ascending=False).set_index("ticker")["company"].to_dict())


def shared_options(stocks):
    return _shared_options((tool_data.modified("stocks"), tool_data.modified("fund_list")), country_choice.current().code, stocks)


def well_known(labels):
    """What a search offers before anything was ever picked: the largest companies."""
    return [found for found in labels if found[0] == "stock"][:6]


def open_found(labels, key=search_box.KEY):
    """Go to what was picked in the search of the bar or of Home."""
    found = search_box.picked(labels, key)
    if not found:
        return
    kind, name = found
    if kind == "stock":
        stock_view.open_stock(name)
    else:
        st.session_state["open_found"] = found


def _go_to_found(pages):
    kind, name = st.session_state.pop("open_found", (None, None))
    if kind == "screen":
        st.switch_page(pages["Screener"], query_params={"scan": name})
    if kind == "investor":
        st.switch_page(pages["Top Investors"], query_params={"investor": name})
    if kind == "option":
        st.switch_page(pages["Options"], query_params={"strategy": name})
    if kind == "fund":
        st.switch_page(pages["Funds"], query_params={"fund": name})
    if kind in market_names.KINDS:
        st.switch_page(pages["One Market"], query_params=market_names.address(name))
    if kind == "etf":
        st.switch_page(pages["Charts"], query_params={"symbol": name})
    if kind == "compare":
        st.session_state.pop("compare", None)  # what was compared before
        st.switch_page(pages["Compare"], query_params={"stocks": name})
    if kind == "tool":
        item = next(item for item in ITEMS if item.name == name)
        if name == "Market Health" and country_choice.current() is countries.US:  # in India it is a part of Markets
            st.switch_page(pages["What Happens Next"], query_params={"part": "market"})
        st.switch_page(pages[item.page], query_params=item.params)


def questions():
    """{question: the pages of Insights that answer it}."""
    known = [page for named in QUESTIONS.values() for page in named]
    found = {question: [next(item for item in MENU[INSIGHTS] if item.page == page) for page in named] for question, named in QUESTIONS.items()}
    found[list(found)[-1]] += [item for item in MENU[INSIGHTS] if item.page not in known]
    return found


def _draw_links(groups, pages, here, about=False):
    """here is the name of the page that is open, which is marked. about adds what each page is for."""
    groups = {title: shown for title, items in groups.items() if (shown := [item for item in items if _is_here(item)])}
    for title, items in groups.items():
        with st.container():
            st.html(f'<div class="menu-group">{title}</div>')
            _draw_page_links(items, pages, here, about)


def _draw_page_links(items, pages, here, about=False, place=None):
    """place tells the same pages in another list apart, as a key may stand only once on a page."""
    for item in items:
        label = f"{item.name} :gray[{item.about}]" if about and item.about else item.name
        is_open = not item.params and PART_OF.get(here, here) in (item.name, item.page)
        with st.container(key=f"open_page_{place or ('more' if about else 'menu')}_{item.icon}") if is_open else contextlib.nullcontext():
            st.page_link(pages[item.page], label=label, icon=f":material/{item.icon}:", query_params=item.params or None)


@contextlib.contextmanager
def _list(name, key, menu, items, current, here):
    """A name in the bar that opens a list of these pages, which the caller draws. The keys change with the page, so a list closes once a page has been picked."""
    opens = lambda items: PART_OF.get(here, here) in {name for item in items for name in (item.name, item.page)}
    is_open = opens(items) and not opens(main_items())
    with st.container(key=key, width="content"), st.container(key=f"{'open_page' if is_open else 'page'}_{key}"), st.popover(name, type="tertiary", key=f"{key}_on_{current.url_path}"):
        with st.container(key=menu, horizontal=True):
            yield


def _draw_more(pages, current, here):
    groups = {title: items for title, items in MENU.items() if title != INSIGHTS}
    with _list("More", "more", "menu", [item for items in groups.values() for item in items], current, here):
        _draw_links(groups, pages, here, about=True)


def _draw_insights(pages, current, here):
    """The list of our own research: only the names of its pages. What they are for and what they found stands on its front page."""
    if not _is_here(FRONT):
        return
    with _list(INSIGHTS, "insights", "insights_menu", [FRONT, *MENU[INSIGHTS]], current, here):
        st.html(f'<div class="menu-brand"><i role="img" aria-label="{BRAND}"></i><b>{INSIGHTS}</b><span>{blocks.PRO_MARK}</span></div>')
        with st.container(key="insights_names"):
            _draw_page_links([item for items in questions().values() for item in items], pages, here, place="insights")
        with st.container(key="insights_foot", horizontal=True):
            st.page_link(pages[FRONT.page], label="See All Insights")


def _draw_insights_row(pages, here):
    """The same on a phone: one line that opens the names in place. It stands open on the pages themselves."""
    if not _is_here(FRONT):
        return
    items = [item for named in questions().values() for item in named]
    with st.container(key="insights_row"), st.expander(INSIGHTS, icon=f":material/{FRONT.icon}:", expanded=here in {FRONT.page, *(item.page for item in items)}):
        _draw_page_links(items, pages, here, place="phone")
        with st.container(key="insights_all"):
            st.page_link(pages[FRONT.page], label="See All Insights")


def _draw_bottom_bar(pages, here):
    """Stands before the top bar in the page, because what follows that one is replaced at every press on bullarrow.com."""
    with st.container(key="bottom_bar", horizontal=True):
        for item in bottom_items():
            with st.container(key=f"{'open_page' if PART_OF.get(here, here) in (item.name, item.page) else 'page'}_bottom_{item.icon}"):
                st.page_link(pages[item.page], label=item.name, icon=f":material/{item.icon}:")


def draw_top_bar(stocks, pages, current):
    here = next(name for name, page in pages.items() if page is current)
    _go_to_found(pages)
    labels = shared_options(stocks)
    _draw_bottom_bar(pages, here)
    with st.container(key="top_bar", horizontal=True, vertical_alignment="center"):
        with st.container(key="logo"):
            st.page_link(pages["Home"], label=BRAND)
        with st.container(key="search"):
            search_box.draw(labels, on_found=lambda: open_found(labels), also=other_names(), first=well_known(labels), hint="Stock, fund or investor" if tool_data.fund_names() else search_box.HINT)
        with st.container(key="main_pages", horizontal=True):
            for item in (HOME, *main_items()):
                with st.container(key="open_page" if PART_OF.get(here, here) in (item.name, item.page) else f"page_{item.page}", width="content"):
                    st.page_link(pages[item.page], label=item.name, icon=":material/home:" if item is HOME else None, query_params=item.params or None)
                    st.html(f'<div class="hint" aria-hidden="true"><span>{item.icon}</span><p>{item.about}</p></div>')  # shows while a mouse rests on the name
                if item is HOME:
                    _draw_insights(pages, current, here)
        _draw_more(pages, current, here)
        with st.container(key="country"), st.container(key=f"country_{country_choice.current().code}"):
            country_choice.draw()
        with st.container(key="all_pages"):
            with st.popover("Menu", type="tertiary", icon=":material/menu:", key=f"menu_on_{current.url_path}"):
                with st.container(key="full_menu"):
                    account.draw_in_menu(pages)
                    _draw_insights_row(pages, here)
                    _draw_links({"Main Pages": [HOME, *main_items()], **{title: items for title, items in MENU.items() if title != INSIGHTS}}, pages, here)
        page_look.draw_site_switch()
        account.draw_in_bar(pages)
