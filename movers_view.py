"""Big Movers, a tab of the Markets page: Today's Movers says how unusual each stock's move is for that stock, and News how the stock did
around each headline. The usual size of a stock's days comes from data/prices.csv, without the day itself. India has the first part only,
as nobody collects headlines about its stocks.
"""

import html

import pandas as pd
import streamlit as st

import company_news
import countries
import country_choice
import dashboard_view
import live_marks as live
import market_look as look
import market_today as market
import research_view as research
import today_view as today
import tool_data as data
import visitor_tools
import watchlist_view

VIEW, NEWS = "Today's Movers", "News"
UNUSUAL = "Most Unusual"
LISTS = [UNUSUAL, *market.LISTS]
FEWEST_DAYS = 120  # with a price, for a stock's usual day
LATELY = 20
LEAST_USUAL = .003  # so that a stock that hardly moves, such as one that is being bought, doesn't lead the list
SHORT, LONG = 10, 25
RARE = 3  # times the usual day, from which a move is called large
NEWS_ROWS, NEWS_DAYS, OWN_EACH = 12, 3, 2
FEW = 4  # unusual days in the news, from which they come first
LARGEST = 400  # companies whose headlines count here
LEAST_SIZE = {"us": 0, "in": 1000 * countries.CRORE}  # what a company must be worth. India's table has every company, and the tiny ones would fill the lists
SOURCE = None  # the address of the file with every stock's headlines. Only fast_site/build.py sets it


def usual_days(closes, session, tickers):
    """For each stock, the middle size of its daily moves over the past year, or over the past LATELY days if that is more, and its largest rise and fall. The session itself doesn't count."""
    past = closes.loc[closes.index < pd.Timestamp(session), [ticker for ticker in tickers if ticker in closes]]
    moves = past.pct_change(fill_method=None)
    enough = moves.count() >= FEWEST_DAYS
    # A company that joined the market through a shell hardly moved before, so its last weeks can count instead
    usual = moves.abs().median().combine(moves.tail(LATELY).abs().median(), max)
    return pd.DataFrame({"usual": usual, "best": moves.max(), "worst": moves.min()})[enough]


def with_usual(table, closes, session):
    """Adds how many times its usual day a stock's move of today is."""
    out = table.join(usual_days(closes, session, table.index))
    return out.assign(times=out["change"].abs() / out["usual"].where(out["usual"] >= LEAST_USUAL))


def ranked(table, name, rows=LONG):
    if name == UNUSUAL:
        return table.dropna(subset=["times"]).sort_values("times", ascending=False).head(rows)
    return market.movers(table, name, rows)


def day_word(session):
    return f"{pd.Timestamp(session):%A}"


def tags(row, name, note, day):
    said = []
    if day:
        if pd.notna(row.best) and row.change > row.best and row.change > 0:
            said.append(("g", "Best Day in a Year"))
        elif pd.notna(row.worst) and row.change < row.worst and row.change < 0:
            said.append(("r", "Worst Day in a Year"))
    if name == "Most Traded":
        said.append(("", f"{countries.money(row.dollars, country_choice.current())} Traded"))
    elif pd.notna(row.timesNormal) and (name == "Unusual Volume" or row.timesNormal >= 2):
        said.append(("", f"{row.timesNormal:.1f}x Normal Volume"))
    return said + [("a" if "Warning" in part else "g" if part == "Insiders Bought" else "", html.escape(part)) for part in note.split(", ") if part]


def row_html(row, name, note, day, item=None):
    about = f"{html.escape(countries.short(row.ticker))}, <span{live.figure(f'price {row.ticker}')}>{countries.exact(row.price, country_choice.current())}</span>"
    usual = (f'<b>{row.times:.1f}x Its Usual Day</b><span>Usually ±{row.usual:.1%}</span>' if pd.notna(row.times) else '<span>Too New for a Usual Day</span>' if pd.isna(row.usual) else f'<span>Usually ±{row.usual:.1%}</span>') if day else ""
    nothing = [("", "No Filing or News Found")] if country_choice.current().filings else []
    said = tags(row, name, note, day) or ([] if item else nothing)
    news = f'<div class="rw-headline"><a href="{html.escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(item["title"])}</a> {html.escape(item["publisher"])}, {countries.stamp(item["time"], country_choice.current())}</div>' if item else ""
    return f'<li><div class="rw-name"><b>{research.link(row.ticker, row.company)}</b><span>{about}</span></div>{look.move_html(row.change, mark=live.figure(f"move {row.ticker}"))}<div class="rw-part rw-times">{usual}</div>{look.tags_html(said)}{news}</li>'


def hero_html(snapshot, table, now):
    top = ranked(table, UNUSUAL, 5)
    if top.empty:
        return ""
    first, state = top.iloc[0], market.freshness(snapshot, now)
    way = "Rose" if first["change"] > 0 else "Fell"
    title = f"{html.escape(research.short_name(first['company']))} {way} {research.size(first['change'])}, {first['times']:.0f} Times Its Usual Day."
    large = int((table["times"] >= RARE).sum())
    detail = f"<b>{state['label']}.</b> {html.escape(state['detail'])} {large if large else 'No'} of {int(table['times'].notna().sum()):,} {'large stocks' if country_choice.current() is countries.US else 'stocks'} moved at least {RARE} times as much as usual. {' '.join(market.summarize(snapshot, table, now)[:1])}"
    rows = [(research.short_name(row.company), research.percent(row.change, 1), round(row.change, 4)) for row in top.itertuples()]
    shared = research.share("move", f"Most Unusual, {pd.Timestamp(market.session_date(snapshot)):%B} {market.session_date(snapshot).day}", title, {"type": "bars", "rows": rows}, "The stocks that moved the most against their own usual day.", view="Big Movers")
    return look.hero("The Most Unusual Move", title, detail, shared)


NOTES = {
    UNUSUAL: "Ranked by how many times its usual day each stock moved.",
    "Most Traded": "The value of the shares that changed hands.",
    "Unusual Volume": "The day's trading against a normal full day over the past three months.",
    "Yearly Highs": "Stocks that reached their highest price in a year. The largest companies come first.",
    "Yearly Lows": "Stocks that reached their lowest price in a year. The largest companies come first.",
}


def listed(snapshot):
    """The stocks that can be on the lists, with their move of the day."""
    table = today.stocks_of(snapshot)
    return table[table["marketCap"].fillna(0) >= LEAST_SIZE[country_choice.current().code]]


def draw_movers(colors):
    snapshot = today.latest()
    if snapshot is None:
        dashboard_view.no_prices()
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    now, session = today.now(), market.session_date(snapshot)
    table = with_usual(listed(snapshot), data.load("prices"), session)
    with st.container(key="rw_page"):
        look.draw(hero_html(snapshot, table, now))
        with st.container(key="block_movers"):
            draw_list(snapshot, table, session, now)
        with st.expander("How This Page Works"):
            st.markdown(METHOD if country_choice.current() is countries.US else INDIAN_METHOD)
    visitor_tools.draw_script()
    today.watch_for_news(snapshot["taken"])


def draw_list(snapshot, table, session, now):
    with st.container(key="mk_shows"):  # the look of the third row of buttons
        name = st.segmented_control("List", LISTS, default=UNUSUAL, required=True, label_visibility="collapsed", key="movers", bind="query-params")
    period, through = "1 Day", session
    if name in ("Gainers", "Losers"):
        period = st.selectbox("Period", list(market.PERIODS), label_visibility="collapsed", key="mk_period")
        returns, through = market.past_returns(table, data.load("prices"), period, session)
        table = table.assign(change=returns)
    found = ranked(table, name)
    if found.empty:
        st.caption("Today's trading volume comes after the market closes." if name in ("Most Traded", "Unusual Volume") and table["volume"].isna().all() else "No stock in BullArrow is on this list right now.")
        return
    day = period == "1 Day"
    shown = found if st.session_state.get("mk_more", False) else found.head(SHORT)
    notes = research.notes_on(shown["ticker"], session)
    news = dict(data.news_about(shown["ticker"], now, len(shown), days=NEWS_DAYS)) if country_choice.current().filings else {}
    st.html(f'<div class="rw rw-only"><ul class="rw-list rw-moves">{"".join(row_html(row, name, notes[row.ticker], day, news.get(row.ticker)) for row in shown.itertuples())}</ul></div>')
    if len(found) > SHORT:
        st.toggle(f"Show {len(found)} Stocks", key="mk_more")
    note = NOTES.get(name, "")
    if not day:
        note = f"Return over {period.lower()}, dividends included, through {pd.Timestamp(through):%B} {through.day}."
        if through != session:
            note += " Newer closes haven't been added yet."
    late = market.delayed_note(shown, snapshot["taken"]) if market.is_open(snapshot, now) else ""
    st.caption(" ".join(part for part in (note, late, "What we know about a stock doesn't have to be the reason for its move.") if part))
    if news:
        today.credit_news()


# ---------------------------------------------------------------- news

def around(ticker, table, session):
    """(move, words after the company's name) for a headline: what the stock did on the last trading day."""
    row = table.loc[ticker]
    size = f", {row['times']:.1f} times its usual day" if pd.notna(row["times"]) and row["times"] >= 1.5 else ""
    when = f"{pd.Timestamp(session):%a, %b} {session.day}"
    return float(row["change"]), f"on {when}{size}"


def closing_time(snapshot):
    """When the prices are from, in seconds. While the market is open that is a moment ago."""
    return pd.Timestamp(snapshot["marketTime"]).timestamp()


def news_row(ticker, item, table, session, closed, now):
    move, words = around(ticker, table, session)
    newer = ", before this headline" if item["time"] > closed else ""
    return (
        f'<li>{look.move_html(move)}<div><a href="{html.escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(item["title"])}</a>'
        f'<span><b>{research.link(ticker, table.loc[ticker, "company"])}</b> {words}{newer}</span><span>{html.escape(item["publisher"])}, {countries.stamp(item["time"], country_choice.current())}</span></div></li>'
    )


def own_news(table, snapshot, now, tickers=None):
    """{ticker: its newest headlines and its day}. The fast site saves this for every stock."""
    news, since = data._news()["news"], now.timestamp() - 7 * 86400
    session, found = market.session_date(snapshot), {}
    for ticker in news if tickers is None else tickers:
        if ticker not in table.index or pd.isna(table.loc[ticker, "change"]):
            continue
        items = [item for item in company_news.top(news.get(ticker, []), OWN_EACH) if item["time"] >= since]
        if items:
            move, words = around(ticker, table, session)
            found[ticker] = {"name": research.short_name(table.loc[ticker, "company"]), "move": round(move, 5), "said": words, "news": [[item["title"], item["publisher"], item["link"], item["time"]] for item in items]}
    return found


def everyone():
    """For the fast site, or None without a snapshot."""
    snapshot = today.latest()
    if snapshot is None:
        return None
    table = with_usual(market.stock_table(snapshot), data.load("prices"), market.session_date(snapshot))
    return own_news(table, snapshot, today.now())


def own_html(table, snapshot, now):
    if SOURCE is None:
        own = own_news(table, snapshot, now, watchlist_view.saved_list(set(data.load("stocks")["ticker"])))
        inside = f' data-own="{look.packed(own)}"'
    else:
        inside = f' data-src="{SOURCE}"'
    return f'<section class="rw-card rw-mine" hidden data-list="{look.own_place()}"{inside}><h2>Your Watchlist in the News</h2><ul class="rw-list rw-news"></ul></section>'


def news_hero(unusual, table, now):
    """The most unusual day of a company in the news. A press release can be about another company with the same words in it, so it doesn't lead."""
    lead = next(((ticker, item) for ticker, item in unusual if table.loc[ticker, "times"] >= 2 and item["publisher"] != company_news.PRESS_RELEASES), None)
    if lead is None:
        return look.hero("News With a Reaction", "The Companies in the News Had an Ordinary Day.", "None of the largest companies with a news report in the past days moved at least twice as much as it usually does.")
    ticker, item = lead
    row = table.loc[ticker]
    title = f"{html.escape(research.short_name(row['company']))} {'Rose' if row['change'] > 0 else 'Fell'} {research.size(row['change'])}, {row['times']:.0f} Times Its Usual Day."
    detail = f'In the news: “{html.escape(item["title"])}” ({html.escape(item["publisher"])}, {countries.stamp(item["time"], country_choice.current())}). A headline doesn\'t have to be the reason for a move.'
    rows = [(research.short_name(table.loc[name, "company"]), research.percent(table.loc[name, "change"], 1), round(float(table.loc[name, "change"]), 4)) for name, _ in unusual[:5]]
    return look.hero("News With a Reaction", title, detail, research.share("move", "In the News", title, {"type": "bars", "rows": rows}, "Stocks in the news that had an unusual day.", view="Big Movers"))


def draw_news(colors):
    snapshot = today.latest()
    if snapshot is None:
        dashboard_view.no_prices()
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    now, session, closed = today.now(), market.session_date(snapshot), closing_time(snapshot)
    table = with_usual(market.stock_table(snapshot), data.load("prices"), session).dropna(subset=["change"])
    biggest = table.nlargest(LARGEST, "marketCap").index
    newest = data.news_about(biggest, now, NEWS_ROWS, days=NEWS_DAYS)
    moved = table[(table["times"] >= 1.5) & table.index.isin(biggest)].sort_values("times", ascending=False).index
    # The newest headline of each stock that had an unusual day, in the order of how unusual it was
    by_ticker = dict(data.news_about(moved, now, NEWS_ROWS * 3, days=NEWS_DAYS + 1))
    unusual = [(ticker, by_ticker[ticker]) for ticker in moved if ticker in by_ticker][:NEWS_ROWS]
    draw = lambda pairs: look.Choice("".join(news_row(ticker, item, table, session, closed, now) for ticker, item in pairs))
    order = [("Unusual Days First", unusual), ("Newest First", newest)]
    choices = {name: draw(pairs) for name, pairs in (order if len(unusual) >= FEW else order[::-1]) if pairs}
    top = news_hero(unusual, table, now)
    with st.container(key="rw_page"):
        look.draw(top, own_html(table, snapshot, now), look.card("news", "Headlines, and How the Stock Moved", f"The number is the stock's move on {pd.Timestamp(session):%A, %B} {session.day}.", choices, "", "rw-news") if choices else "")
        today.credit_news()
        with st.expander("How This Page Works"):
            st.markdown(NEWS_METHOD)
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()
    today.watch_for_news(snapshot["taken"])


METHOD = f"""
- **A stock's usual day** is the middle size of its daily moves over the past year, up or down, or over the past month if that is more. A calm stock that moves 4% can be more unusual than a wild one that moves 10%. Stocks with fewer than {FEWEST_DAYS} days of prices have none.
- **Best and Worst Day in a Year** compare the move with every other day of the past year. Dividends are included in those days.
- **What we know** are SEC filings since the day before, insiders who bought in the past 30 days, unusual option trades of the past five finished days, shares sold short from 15%, warnings in a company's reports, and profit forecasts
  that changed by 10% or more in 90 days. None of it has to be the reason for the move.
- **The lists** cover the 1,200 largest and most-traded stocks in BullArrow. While the market is open, prices are one to two minutes old for most of them, and about 15 minutes for the rest.
"""
INDIAN_METHOD = f"""
- **A stock's usual day** is the middle size of its daily moves over the past year, up or down, or over the past month if that is more. A calm stock that moves 4% can be more unusual than a wild one that moves 10%. Stocks with fewer than {FEWEST_DAYS} days of prices have none.
- **Best and Worst Day in a Year** compare the move with every other day of the past year. Dividends are included in those days.
- **What we know** are warnings in a company's reports, and profit forecasts that changed by 10% or more in 90 days. None of it has to be the reason for the move. We have no filings, insider trades or headlines for Indian companies.
- **The lists** cover the Indian companies here that are worth {countries.money(LEAST_SIZE["in"], countries.INDIA)} or more, as smaller ones jump on very little trading. While the market is open, prices are usually one to two minutes old.
"""
NEWS_METHOD = f"""
- **The number beside a headline** is the stock's move on the last trading day, from one close to the next, or up to now while the market is open. Where the headline is newer than the last price, the line says that the move came before it.
- **Unusual Days First** has stocks that moved at least 1.5 times their usual day, the most unusual first. The usual day is the middle size of the stock's daily moves over the past year.
- **Headlines** are matched by company name, so now and then one is only loosely about the company. They cover the {LARGEST} largest companies, and those on your Watchlist. A headline doesn't have to be the reason for a move.
"""
