"""The Watchlist page: a visitor's own stocks, kept in their browser, and what is new about them."""

import functools
import html
import json
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import browser_store
import company_map
import countries
import country_choice
import forensic_view
import live_marks as live
import market_board
import members
import my_stocks_view as mine
import move_reasons
import option_activity_view
import own_warnings_view
import portfolio_book as book
import portfolio_health
import portfolio_news
import pulse_view
import quick_look
import scan_library as library
import scans_view
import stock_changes
import strategy_update_view
import tool_data as data
import visitor_tools
import watch_changes as changes
import watch_lists
from home_stories import short_name
from today_view import with_live_prices

NAME = "watchlist"
MOST = 50
QUICK = 6  # of the largest companies, to start an empty list with one press
NEWS, RETURNS, OWN = "News", "Returns", "My Columns"
GROUPS, COLUMNS = "watchlists", "watch-columns"  # what the browser calls the named lists and the visitor's own columns
MOST_COLUMNS = 10
FIRST_COLUMNS = ("Price", "1-Day Return", "1-Year Return vs SPY", "Forward P/E", "Revenue Growth", "Days to Results")  # until the visitor chooses
VIEWS = mine.OVERVIEW, mine.CHANGES, mine.WAITING, mine.NUMBERS  # where the server says what changed
WINDOW, TIMES = "watch_window", "watch_list_used"  # which window to open, "new" or "change", and how often something was picked in the menu of lists
PERIODS = ("1-Month Return", "3-Month Return", "6-Month Return", "Return This Year", "1-Year Return", "3-Year Return", "5-Year Return", "10-Year Return")
SETS = {  # tabs with columns. Valuation has a place of its own, and the others are in the menu More
    "Valuation": ("Market Cap", "P/E", "Forward P/E", "EV to EBITDA", "Free Cash Flow Yield", "PEG", "Price to Sales"),
    "Growth": ("Revenue Growth", "Profit Growth", "Sales Speed-Up", "3-Year Sales Growth", "5-Year Sales Growth", "5-Year Profit Growth", "Forecast Change"),
    "Profitability": ("Gross Margin", "Operating Margin", "Net Margin", "Return on Equity", "ROCE", "Return on Assets"),
    "Risk": ("Volatility", "Beta", "Below 52-Week High", "5-Year Worst Fall", "Debt to Equity", "Current Ratio", "Red Flags"),
}
OTHERS = "Against SPY", "Technical", "Balance Sheet", "Cash Flow", "Ratios", "Owners"  # of library.COLUMN_SETS, in the menu More
FREE = 5  # for a visitor without an account, where the site asks for one. fast_site/site.js has both numbers too
TITLES = re.compile(r"\b(ceo|cfo|coo|cto|evp|svp)\b")  # as some insiders write theirs to the SEC


def clean(value, known):
    """A list of known tickers from whatever the browser or the address held."""
    if not isinstance(value, list):
        return []
    return [t for t in dict.fromkeys(v for v in value if isinstance(v, str)) if t in known][:MOST]


def saved_list(known):
    return clean(browser_store.read(country_choice.stored(NAME), []), known)


def named_lists(current):
    """The visitor's named lists and which one is open: ([(name, tickers)], name or "")."""
    return watch_lists.clean(browser_store.read(country_choice.stored(GROUPS), {}), current)


def _keep_lists(lists, opened=""):
    browser_store.write(country_choice.stored(GROUPS), watch_lists.to_save(lists, opened))


def _save_choice(current, lists, opened):
    """In a named list, a stock that is taken off stays on the Watchlist. A new one goes on both."""
    picked = st.session_state["watch_picks"]
    if opened:
        after = with_more(current, picked)
        _keep_lists(watch_lists.put(lists, opened, opened, [ticker for ticker in picked if ticker in after]), opened)
        if after != current:
            browser_store.write(country_choice.stored(NAME), after)
        return
    browser_store.write(country_choice.stored(NAME), picked)


def most(current):
    """How many stocks this visitor's list can hold. One that was longer before accounts existed stays, and only can't grow."""
    return max(FREE, len(current)) if members.is_outsider() else MOST


def with_more(current, tickers):
    return list(dict.fromkeys([*current, *tickers]))[:most(current)]


def _add(ticker, current):
    if ticker not in current:
        _toggle(ticker, current)


def _add_typed(current, lists=(), opened=""):
    ticker, st.session_state["watch_add"] = st.session_state.get("watch_add"), None
    if not ticker:
        return
    _add(ticker, current)
    held = dict(lists).get(opened, [])
    if opened and ticker not in held and ticker in with_more(current, [ticker]):
        _keep_lists(watch_lists.put(lists, opened, opened, [*held, ticker]), opened)


def _save_shared(tickers, current):
    browser_store.write(country_choice.stored(NAME), with_more(current, tickers))
    st.query_params.clear()


def _toggle(ticker, current):
    after = [t for t in current if t != ticker] if ticker in current else with_more(current, [ticker])
    if after == current:
        st.toast(f"Your Watchlist is full. A free account holds {MOST} stocks." if members.is_outsider() else f"Your Watchlist is full. It holds {MOST} stocks.")
    browser_store.write(country_choice.stored(NAME), after)


def say_limit(current):
    """For a visitor without an account who has no room for more stocks. What else an account does stands below the list."""
    with st.container(key="watch_full"):
        st.caption(f"{'Your Watchlist is full.' if len(current) >= FREE else f'Your Watchlist holds {FREE} stocks.'} [A free account](/account) holds {MOST}.")


def watch_button(ticker, key="watch"):
    """Adds a stock to the visitor's list or takes it off. For the stock page."""
    current = saved_list(set(data.load("stocks")["ticker"]))
    watching = ticker in current
    st.button(
        "On Your Watchlist" if watching else "Add to Watchlist", key=f"{key}_{ticker}", on_click=_toggle, args=(ticker, current),
        icon=":material/bookmark_added:" if watching else ":material/bookmark_add:", type="secondary" if watching else "primary", help=None if browser_store.IN_ACCOUNTS else "Kept in this browser.",
        disabled=not browser_store.is_ready(country_choice.stored(NAME)),  # or a press in the first moment would save a list of one stock over theirs
    )


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>{company_map.styles(c)}.cm-own {{margin-top: .4rem;}}
    .wl, .wl-heads {{--cols: minmax(11rem, 15rem) 11.5rem 6.5rem minmax(0, 1fr);}}
    .wl {{list-style: none; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.45;}}
    .wl li, .wl-heads {{display: grid; grid-template-columns: var(--cols); gap: .2rem 1.6rem; align-items: center;}}
    .wl li {{margin: 0 !important; padding: .8rem 0 !important; border-top: 1px solid {c['line']};}}
    .wl-heads {{color: {c['muted']}; font-size: var(--small); font-weight: 500; margin-top: .8rem; padding-bottom: .4rem;}} .wl-heads span:nth-child(3) {{text-align: right;}}
    .wl [hidden] {{display: none !important;}}
    .wl-who {{display: grid; grid-template-columns: minmax(0, 1fr); align-items: center; column-gap: .7rem; color: {c['link']}; text-decoration: none; min-width: 0;}} .wl-who:has(> img) {{grid-template-columns: auto minmax(0, 1fr);}}
    .wl-who > img {{grid-row: span 2; width: 34px; height: 34px; margin: 0; border-radius: 8px;}} .wl-who:hover b {{text-decoration: underline;}}
    .wl-who b {{font-weight: 600;}} .wl-who span {{color: {c['muted']}; font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
    .wl-month {{display: grid; grid-template-columns: minmax(0, 1fr) 4.4rem; gap: .7rem; align-items: center;}}
    .wl-line {{height: 34px;}} .wl-line svg {{display: block; width: 100%; height: 34px;}} .wl-line path {{fill: none; stroke-width: 2; stroke-linejoin: round; vector-effect: non-scaling-stroke;}} .wl-line .from {{stroke: {c['edge']}; stroke-width: 1; stroke-dasharray: 3 3;}} .wl-line path.up {{stroke: {c['up']};}} .wl-line path.dn {{stroke: {down};}} .wl-words p small {{display: block; color: {c['muted']}; font-size: var(--small);}}
    .wl-move, .wl-now {{font-variant-numeric: tabular-nums;}} .wl-move.up, .wl-now .go-up {{color: {c['up']};}} .wl-move.dn, .wl-now .go-down {{color: {down};}}
    .wl-now {{text-align: right;}} .wl-now b {{display: block; font-weight: 600;}} .wl-now span {{display: block; font-size: var(--table);}}
    .wl-words p {{margin: 0;}} .wl-words time, .wl-soon, .wl-quiet, .wl-note {{color: {c['muted']};}} .wl-words time, .wl-soon {{font-size: var(--small); white-space: nowrap;}}
    .wl-note {{margin: .2rem 0 0; font-size: var(--text);}}
    .wl-more {{font: inherit; font-size: var(--table); font-weight: 500; color: {c['ink']}; background: none; border: 0; padding: .3rem 0; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}}
    .st-key-watch_head {{flex-wrap: nowrap; gap: .6rem;}} .st-key-watch_head > * {{width: auto; flex: 0 0 auto;}} .st-key-watch_head > :nth-last-child(2) {{flex: 1 1 auto; min-width: 0;}}
    .st-key-watch_add_box {{max-width: 34rem;}}
    .st-key-watch_full {{margin-top: .3rem;}} .wl-count b {{font-weight: 500;}} .wl-count {{margin: 0; color: {c['muted']}; font-size: var(--text); line-height: 1.4;}} @media (max-width: 640px) {{.wl-count span {{display: none;}}}} .st-key-watch_head .stHorizontalBlock, .st-key-watch_filter {{gap: .5rem;}}
    .st-key-block_intro:has(.st-key-watch_edit) {{background: none; border: 0; border-radius: 0; padding: .3rem 0 0;}}
    .st-key-watch_filter:not(:has(button)) {{display: none;}} :is(.st-key-watch_add_open, .st-key-watch_add_close) {{display: none;}}
    @media (max-width: 640px) {{:is(.st-key-watch_add_open, .st-key-watch_add_close) {{display: block;}} .st-key-block_intro:has(.st-key-watch_add_open) .st-key-watch_add_box {{display: none;}} .st-key-block_intro:has(.st-key-watch_add_open) {{gap: 0;}} [data-testid="stLayoutWrapper"]:has(> .st-key-watch_add_box):not(:has(~ *)) {{margin: 0;}} .st-key-watch_head .stHorizontalBlock {{gap: .4rem;}} .st-key-watch_head .stButton button {{min-height: 2.75rem; padding: 0 .9rem;}} .st-key-watch_head .stButton button [data-testid="stIconMaterial"], .st-key-watch_head .stButton button svg {{display: none;}}}}
    @media (min-width: 900px) {{.st-key-block_intro:not(:has(.st-key-watch_filter button)) .st-key-watch_add_box {{right: 5.7rem !important;}} .st-key-block_intro:has(.st-key-watch_edit) {{position: relative;}} .st-key-block_intro:has(.st-key-watch_edit) .st-key-watch_add_box {{position: absolute; top: .3rem; right: 11.7rem; width: 22rem;}} .st-key-block_intro:has(.st-key-watch_edit):has(.st-key-watch_add_box) {{gap: 0;}} .st-key-block_intro:has(.st-key-watch_edit):has(.st-key-watch_add_box) > [data-testid="stElementContainer"]:last-child:has([data-testid="stCaptionContainer"]) {{margin-top: .6rem;}}}}
    [class*="st-key-watch_lists"] {{width: fit-content; min-width: 0;}} [class*="st-key-watch_lists"] :is(.stPopover > button, [data-testid="stPopoverButton"]) {{border: 0; background: none; padding: 0; min-height: 0; color: {c['ink']}; gap: .3rem;}}
    [class*="st-key-watch_lists"] :is([data-testid="stPopoverButton"], [data-testid="stPopover"] > button) p {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.25; margin: 0; text-align: left;}} [class*="st-key-watch_lists"] [data-testid="stPopoverBody"] {{left: 0; right: auto;}}
    .wl-title {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); margin: 0; padding: 0; font-size: var(--text);}} .stElementContainer:has(.wl-title) {{position: absolute; width: 1px !important;}}
    .st-key-watch_menu {{gap: .15rem; width: 18rem; max-width: 78vw;}} .st-key-watch_menu button {{width: 100%; justify-content: flex-start; border: 0; background: none; padding: .55rem .8rem !important; border-radius: 9px; color: {c['ink']}; min-height: 2.75rem;}} .st-key-watch_menu button > div {{justify-content: flex-start;}} .st-key-watch_menu button:hover {{background: {c['panel']};}}
    .st-key-watch_menu [class*="st-key-watch_go"] button :is(div, span:has(p)) {{width: 100%;}} .st-key-watch_menu button p {{border: 0; text-decoration: none !important; margin: 0; font-weight: 500; font-size: var(--text);}} .st-key-watch_menu [class*="st-key-watch_go"] button p {{display: flex; justify-content: space-between; gap: 1rem; width: 100%;}} .st-key-watch_menu button p > span {{color: {c['muted']} !important; font-weight: 400;}}
    [class*="st-key-watch_go_open"] button {{background: {c['tint']} !important; color: {c['accent']};}} .st-key-watch_menu hr {{margin: .35rem 0; border: 0; border-top: 1px solid {c['line']};}}
    .st-key-watch_quick {{gap: .5rem; max-width: 56rem;}} .st-key-watch_quick button {{border-radius: 999px; min-height: 2.75rem;}}
    .st-key-watch_next {{gap: .4rem 1.6rem; border-top: 1px solid {c['line']}; padding-top: .6rem;}}
    @media (max-width: 640px) {{
      .wl, .wl-heads {{--cols: minmax(0, 1fr) 4.6rem 5.6rem;}} .wl li, .wl-heads {{column-gap: .7rem;}} .wl-heads span:nth-child(4) {{display: none;}}
      .wl-month {{grid-template-columns: minmax(0, 1fr); gap: 0;}} .wl-line, .wl-line svg {{height: 26px;}} .wl-move {{font-size: var(--small); text-align: center;}}
      .wl-words {{grid-column: 1 / -1; margin-top: .25rem;}}
      .wl-more {{padding: .6rem 0;}}
    }}
    </style>""")


@data.shared(max_entries=len(countries.COUNTRIES))
def _reasons(modified, code):
    """What else happened when a stock moved a lot in a day. Looked up for every company at once, as the browser doesn't get everybody's prices."""
    read, country = data.load("read_filings"), countries.named(code)
    told = pulse_view.joined(data.load("filings"), data.load("pulse_filings"), "filed") if country.filings else pd.DataFrame(columns=["ticker", "filed", "topic", "alsoAbout"])
    said = move_reasons.of_moves(data.load("prices"), data.load("stocks"), told, {*data.load("filings")["ticker"], *told["ticker"]} if country.filings else set(), data.load_bars(country.index)["close"], country.index_name, {(row.ticker, row.day): row.said for row in read.itertuples()})
    return pd.DataFrame([(*key, text) for key, text in said.items()], columns=["ticker", "day", "said"])


def reasons(news):
    """{(ticker, day, line): what stands under it}: what a filing says, or what else happened on the day of a big move."""
    moves = _reasons(tuple(data.modified(name) for name in ("prices", "stocks", "filings", "pulse_filings", "read_filings")), country_choice.current().code)
    moves, read = moves.set_index(["ticker", "day"])["said"].to_dict(), data.load("read_filings").set_index("url")["said"].to_dict()
    out = {}
    for line in news.itertuples():
        key = line.ticker, f"{line.day:%Y-%m-%d}"
        if said := read.get(line.url) or (moves.get(key) if stock_changes.is_move(line.text) else None):
            out[(*key, line.text)] = said
    return out


def news_of(tickers):
    """Every line about these stocks from the past month, newest first."""
    country, day = country_choice.current(), pulse_view.this_day()
    money = functools.partial(countries.money, country=country)
    summary, flags = forensic_view.load_flags()
    if flags is None:
        return changes.merged()
    tables = [stock_changes.lately(pulse_view.events(), flags, data.load("prices"), tickers, day, money, data.load("warnings"))]
    if country.filings:
        tables += [changes.reports(summary, flags, tickers, day), changes.busy_options(option_activity_view.saved_days(), tickers, money)]
        tables[0] = changes.came_late(tables[0], summary["filed"].to_dict())
    lines = changes.merged(*tables)
    return lines.assign(text=[TITLES.sub(lambda word: word[0].upper(), text) for text in lines["text"]]) if len(lines) else lines


def _now(ticker, row, country):
    """The newest price and today's change, which light up on bullarrow.com while the market is open."""
    if pd.isna(row["price"]):
        return '<div class="wl-now"></div>'
    change = row["return1d"]
    way = "flat" if pd.isna(change) or abs(change) < 0.00005 else "up" if change > 0 else "down"
    today = "" if pd.isna(change) else f'<span class="go-{way}"{live.move(ticker)}>{"" if way == "flat" else "+" if change > 0 else chr(0x2212)}{abs(change):.2%}</span>'
    return f'<div class="wl-now"><b{live.price(ticker)}>{html.escape(countries.exact(row["price"], country, 2))}</b>{today}</div>'


def draw_changes(table, tickers, own):
    """What is new, with one line for each stock: its price, how it moved and what was reported. visitor_tools/watch.js then keeps what is newer than the
    last visit. own is False for a list that somebody else shared, which has no last visit."""
    country, prices, news = country_choice.current(), data.load("prices"), news_of(tickers)
    names, rows, why = data.load("stocks").set_index("ticker")["company"], "", reasons(news)
    table, age = with_live_prices(table.loc[tickers])
    write = lambda text: html.escape(str(text), quote=True)
    for ticker in tickers:
        lines = "".join(f'<p data-day="{row.day:%Y-%m-%d}">{write(row.text)} <time>{row.day:%B} {row.day.day}</time>{f"<small>{write(said)}</small>" if (said := why.get((ticker, f"{row.day:%Y-%m-%d}", row.text))) else ""}</p>' for row in news[news["ticker"] == ticker].itertuples())
        soon = changes.next_results(table.loc[ticker])
        rows += (
            f'<li data-quiet="{"No news. " if country.filings else ""}{changes.below_high(prices, ticker)}" data-closes="{write(json.dumps(changes.closes(prices, ticker), separators=(",", ":")))}"><a class="wl-who" href="stock?stock={quote(ticker)}" target="_self"><b>{write(countries.short(ticker))}</b><span>{write(portfolio_health.short_name(names[ticker]))}</span></a>'
            f'<div class="wl-month"><div class="wl-line"></div><div class="wl-move"></div></div>{_now(ticker, table.loc[ticker], country)}<div class="wl-words">{lines}{f"<p class=wl-soon>{write(soon)}</p>" if soon else ""}</div></li>'
        )
    visit = country_choice.stored(NAME) if own else ""
    with st.container(key="watch_news"):
        st.html(f'<h2 class="block-title">The Past Month</h2><p class="wl-note"></p><div class="wl-heads" aria-hidden="true"><span>Stock</span><span class="wl-span">Past Month</span><span>Price Today</span><span>What\'s New</span></div><ul class="wl" data-visit="{visit}" data-over="{quick_look.CLOSED[country.code]}">{rows}</ul>')
        st.caption(age)
    visitor_tools.draw_watch_script()


def draw_returns(rows):
    """Each stock's returns, and the market's in the last row, so that everybody sees at once who beat it. A press on a heading sorts it in."""
    country = country_choice.current()
    market = data.rows_of([country.benchmark])
    if country.benchmark not in rows.index and market[["return1y"]].notna().all(axis=None):
        rows = pd.concat([rows, market.assign(company="The Market")[[name for name in rows.columns if name in market]]])
    rows = rows.assign(company=[portfolio_health.short_name(name) if short_name(name) == ticker else short_name(name) for ticker, name in zip(rows["ticker"], rows["company"])])
    data.stock_table(rows, PERIODS, "own_watchlist_returns", rows=MOST + 1)
    closes = data.closes_of([country.benchmark])
    if len(closes):
        st.caption(f"Through the close on {portfolio_health.day_text(closes.index.max())}. 3, 5 and 10 years are averages per year.")
    blocks.metric_words(PERIODS, "What the Columns Mean")


def draw_own_columns(rows):
    """A table with the figures that the visitor chose. The choice stays in this browser and is the same for every list."""
    known, saved = data.metrics(), browser_store.read(COLUMNS, [])
    chosen = [name for name in dict.fromkeys(saved if isinstance(saved, list) else ()) if isinstance(name, str) and name in known][:MOST_COLUMNS] or [name for name in FIRST_COLUMNS if name in known]
    choosing = st.session_state.get("watch_choosing", False)
    if st.session_state.get("watch_columns") != chosen:
        st.session_state["watch_columns"] = chosen
    with st.container(horizontal=True, key="watch_choose"):
        st.button("Done" if choosing else "Choose Columns", icon=None if choosing else ":material/tune:", key="watch_choose_button", on_click=lambda: st.session_state.update(watch_choosing=not choosing))
    if choosing:
        st.multiselect("Columns", list(known), key="watch_columns", max_selections=MOST_COLUMNS, format_func=data.words, placeholder=f"Add a figure, up to {MOST_COLUMNS}", label_visibility="collapsed",
                       on_change=lambda: browser_store.write(COLUMNS, st.session_state["watch_columns"]))
    data.stock_table(rows, chosen, "own_watchlist_mine", rows=MOST)
    blocks.metric_words(chosen, "What the Columns Mean")


def draw_list(table, tickers, own=True, place=None, numbers=False):
    """The tabs over the list. Overview has the prices and a quick look at each stock, and News what happened lately. With numbers, other parts of the page have both."""
    fresh, age = with_live_prices(table.loc[tickers])
    visit = country_choice.stored(NAME) if own else ""

    def draw_overview(left):
        quick_look.draw(fresh, left, news := news_of(left), age, pulse_view.this_day(), visit=visit, why=reasons(news))

    with blocks.block("list"):
        scans_view.draw_own(fresh, "watchlist", None if numbers else draw_overview, data.load("prices"), {
            library.KEY_NUMBERS: lambda left: quick_look.draw(fresh, left, news_of(left), age, pulse_view.this_day(), numbers=True),
            **({} if numbers else {NEWS: lambda left: draw_changes(table, left, own)}), RETURNS: lambda left: draw_returns(fresh.loc[left]), "Valuation": SETS["Valuation"], OWN: lambda left: draw_own_columns(fresh.loc[left]),
            **{name: columns for name, columns in SETS.items() if name != "Valuation"}, **{name: library.COLUMN_SETS[name] for name in OTHERS},
        }, place)
        if len(tickers) > 1 and st.session_state.get("sc_last_columns_watchlist") != library.OVERVIEW:  # there they stand below the list
            with st.container(key="watch_next", horizontal=True):
                data.link_to("Returns", "Compare Returns", hold=",".join(tickers[:10]))
                data.link_to("Compare", "Compare Side by Side", stocks=",".join(tickers[:10]))


def draw_changed(fresh, tickers, view, example=False):
    """What changed at these companies, in the browser: see my_stocks_view.py. fresh has the newest prices."""
    mine.draw_style()
    mine.draw_own("watchlist", mine.watchlist_rows(fresh, tickers), mine.soon_of(portfolio_news.coming(pulse_view.events(portfolio_news.AHEAD_DAYS), tickers, pulse_view.this_day())), example)
    for part in {mine.OVERVIEW: ("over", "cards"), mine.CHANGES: ("changes",), mine.WAITING: ("wait",)}[view]:
        mine.draw_part(part)
    if view == mine.CHANGES:
        draw_lines(tickers)
    mine.draw_script()


def draw_lines(tickers):
    """What no filing says, from the past month: large moves, new highs and lows, and busy options."""
    flags, country = forensic_view.load_flags()[1], country_choice.current()
    if flags is None:
        return
    news = changes.merged(stock_changes.besides(flags, data.load("prices"), tickers, pulse_view.this_day()), changes.busy_options(option_activity_view.saved_days(), tickers, functools.partial(countries.money, country=country)))
    if news.empty:
        return
    news = news if "url" in news else news.assign(url="")
    why, write, left = reasons(news), lambda text: html.escape(str(text), quote=True), {}
    for row in news.itertuples():
        left.setdefault(row.ticker, []).append(f'<p><b>{write(row.text)}</b> <time>{row.day:%b} {row.day.day}</time>{f"<small>{write(said)}</small>" if (said := why.get((row.ticker, f"{row.day:%Y-%m-%d}", row.text))) else ""}</p>')
    with blocks.block("ms_lines", "Price Moves and Options", "From the past month."):
        st.html(f'<ul class="ms-lines">{"".join(f"<li>{mine.who_html(ticker, mine.name_of(ticker))}<div>{chr(10).join(left[ticker][:3])}</div></li>" for ticker in tickers if ticker in left)}</ul>')


def _plain(name):
    """A list's name on a button, which reads Markdown. clean_book_name lets no other marks of it through."""
    return name.replace("(", "\\(").replace(")", "\\)")


def _used(window=None):
    """Closes the menu of lists, by drawing it as a new one."""
    st.session_state[TIMES] = st.session_state.get(TIMES, 0) + 1
    if window:
        st.session_state[WINDOW] = window


def draw_menu(current, lists, opened):
    """The name of the open list, which opens the menu of them all."""
    st.html(f'<h1 class="wl-title">{html.escape(opened or "Watchlist")}</h1>')
    with st.popover(_plain(opened) if opened else "Watchlist", type="tertiary", key=f"watch_lists_{st.session_state.get(TIMES, 0)}"), st.container(key="watch_menu"):
        for at, (name, held) in enumerate([("", current), *lists]):
            st.button(f"{_plain(name) if name else watch_lists.ALL} :gray[{len(held)}]", type="tertiary", key=f"watch_go_{'open' if name == opened else 'other'}_{at}", width="stretch", on_click=lambda name=name: (_keep_lists(lists, name), _used()))
        st.html("<hr>")
        if len(lists) < watch_lists.MOST:
            st.button("New List", icon=":material/add:", type="tertiary", key="watch_list_new", width="stretch", on_click=_used, args=("new",))
        if opened:
            st.button("Rename or Delete", icon=":material/edit:", type="tertiary", key="watch_list_change", width="stretch", on_click=_used, args=("change",))


@st.dialog("New List")
def _new_list(current, lists):
    name = st.text_input("Name", key="watch_new_name", max_chars=watch_lists.MOST_NAME, placeholder="Growth Stocks")
    stocks = st.multiselect("Stocks", current, key="watch_new_stocks", format_func=data.name_of(), placeholder="Choose from your Watchlist")
    if st.button("Create", type="primary", key="watch_new_save", width="stretch"):
        name = book.clean_book_name(name or "")
        if problem := watch_lists.wrong_name(name, dict(lists)):
            st.warning(problem, icon=":material/info:")
        else:
            _keep_lists(watch_lists.put(lists, "", name, stocks), name)
            st.rerun()


@st.dialog("Rename or Delete")
def _change_list(lists, opened):
    name = st.text_input("Name", value=opened, key="watch_change_name", max_chars=watch_lists.MOST_NAME)
    if st.button("Save the Name", type="primary", key="watch_change_save", width="stretch"):
        name = book.clean_book_name(name or "")
        if problem := watch_lists.wrong_name(name, [one for one, _ in lists if one != opened]):
            st.warning(problem, icon=":material/info:")
        else:
            _keep_lists(watch_lists.put(lists, opened, name, dict(lists)[opened]), name)
            st.rerun()
    if st.button("Delete This List", icon=":material/delete:", key="watch_delete", width="stretch"):
        _keep_lists(watch_lists.without(lists, opened))
        st.rerun()
    st.caption("Its stocks stay on your Watchlist.")


def _say_where_kept():
    if members.is_outsider():
        st.caption(f"The list stays in this browser. {browser_store.CAN_VANISH} [A free account](/account) shows it on all your devices.")
    else:
        browser_store.say_where("list", f"The list stays in this browser. {browser_store.CAN_VANISH}", "")


def draw_watchlist(colors):
    scans_view.draw_style(colors)
    draw_style(colors)
    quick_look.draw_style(colors)
    strategy_update_view.draw_style(colors)
    intro = blocks.block("intro")
    table = data.scan_table()
    current = saved_list(set(table.index))
    lists, opened = named_lists(current)
    guest = bool(st.query_params.get("stocks"))  # with somebody else's list
    listed = dict(lists)[opened] if opened and not guest else current
    fresh, age = with_live_prices(table.loc[listed])
    with intro, st.container(key="watch_head", horizontal=True, vertical_alignment="center"):
        if current and not guest:
            draw_menu(current, lists, opened)
        else:
            st.html('<h1 class="page-title" style="margin: 0">Watchlist</h1>')
        buttons = st.container(horizontal=True, width="content")
        place = buttons.container(key="watch_filter", width="content")
    if listed and not guest:
        intro.html(f'<p class="wl-count">{quick_look.summary(fresh, listed)}<span>. {html.escape(age)}</span></p>')
        if not mine.is_on():
            intro.html(company_map.own_html(fresh.rename(columns={"return1d": "change"}), note="A larger tile is a larger company. The stronger the color, the larger today's move."))
    shared = clean(st.query_params.get("stocks", "").upper().split(","), set(table.index))
    if shared and shared != current:
        intro.markdown("**This is a shared list.** Your own list hasn't changed.")
        new, room = [ticker for ticker in shared if ticker not in current], most(current) - len(current)
        if room > 0:
            intro.button("Add These to My Watchlist" if len(new) <= room else f"Add the First {room} to My Watchlist" if room > 1 else "Add the First One to My Watchlist", type="primary", on_click=_save_shared, args=(shared, current))
        if len(new) > room and members.is_outsider():
            with intro:
                say_limit(current)
        draw_list(table, shared, own=False)
        own_warnings_view.draw(shared, colors, named=True)
        return
    if not all(browser_store.is_ready(country_choice.stored(name)) for name in (NAME, GROUPS)):
        return  # the browser answers within a moment, and the page runs again
    # The box follows the saved list, which the stock page can change too.
    if st.session_state.get("watch_picks") != listed:
        st.session_state["watch_picks"] = listed
    window = st.session_state.pop(WINDOW, None)
    if window == "new":
        _new_list(current, lists)
    elif window == "change" and opened:
        _change_list(lists, opened)
    editing = bool(current) and st.session_state.get("watch_editing", False)
    if current:
        adding = st.session_state.get("watch_adding", False)
        with buttons:
            if not editing:  # only phones show this one, as they lack the room for the box all the time
                st.button("Close" if adding else "Add", icon=":material/close:" if adding else ":material/add:", key="watch_add_close" if adding else "watch_add_open", on_click=lambda: st.session_state.update(watch_adding=not adding))
            st.button("Done" if editing else "Edit", icon=None if editing else ":material/edit:", key="watch_edit", on_click=lambda: st.session_state.update(watch_editing=not editing), help=None if editing else "Remove stocks or share the list")
    with intro:
        if editing:
            st.multiselect(
                "Your Stocks", sorted(table.index), select_all=False, key="watch_picks", max_selections=most(current), format_func=data.name_of(),
                placeholder="Add a ticker or company", on_change=_save_choice, args=(current, lists, opened), label_visibility="collapsed",
            )
            if opened:
                st.caption("A stock that you take off here stays under All Stocks.")
            st.markdown(
                f"**[My List on BullArrow]({visitor_tools.public(f'watchlist?stocks={",".join(listed)}')})** opens the same list on any device. "
                "Hold your finger on the link, or right-click it, to copy it and send it to yourself or a friend."
            )
        else:
            if not current:
                st.html('<p class="page-lead">Follow stocks and see their prices, key numbers and news in one place. Add one to start.</p>')
            with st.container(key="watch_add_box"):
                st.selectbox("Add a Stock", sorted(table.index), index=None, key="watch_add", format_func=data.name_of(), placeholder="Add a ticker or company", on_change=_add_typed, args=(current, lists, opened), label_visibility="collapsed")
            if not current:
                largest = list(table["marketCap"].nlargest(QUICK).index)
                names = data.load("stocks").set_index("ticker")["company"]
                with st.container(key="watch_quick", horizontal=True):
                    for ticker in largest:
                        st.button(short_name(names[ticker]), icon=":material/add:", key=f"watch_quick_{ticker}", on_click=_add, args=(ticker, current))
        if members.is_outsider() and len(current) >= FREE:
            say_limit(current)
        elif not current:
            browser_store.say_where("list", f"{f'You can follow up to {FREE} stocks without an account. ' if members.has_outsiders() else ''}The list stays in this browser. {browser_store.CAN_VANISH}", "The list is saved in your account.")
    if not current:
        fresh, age = with_live_prices(table.loc[largest])
        if mine.is_on():
            st.html(f'<h2 class="block-title">An Example: the {QUICK} Largest Companies</h2>')
            draw_changed(fresh, largest, mine.OVERVIEW, example=True)
            strategy_update_view.draw_followed()
            return
        with blocks.block("list", f"An Example: the {QUICK} Largest Companies"):
            quick_look.draw(fresh, largest, news := news_of(largest), age, pulse_view.this_day(), why=reasons(news))
        strategy_update_view.draw_followed()
        return
    if listed and mine.is_on():
        if st.session_state.get("watch_view") not in VIEWS:
            st.session_state["watch_view"] = st.session_state.get("watch_view_kept", mine.OVERVIEW)
        # Kept apart from the buttons, which Streamlit forgets while another page is open
        view = st.session_state["watch_view_kept"] = st.segmented_control("Show", VIEWS, required=True, key="watch_view", label_visibility="collapsed")
        if view == mine.NUMBERS:
            mine.draw_style()
            draw_list(table, listed, place=place, numbers=True)
        else:
            draw_changed(fresh, listed, view)
    elif listed:
        draw_list(table, listed, place=place)
        own_warnings_view.draw(listed, colors, named=True)
    else:
        with blocks.block("list"):
            st.markdown(f"**{_plain(opened)} has no stocks yet.** Add one above.")
    strategy_update_view.draw_followed()
    _say_where_kept()
