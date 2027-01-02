"""Movers, a tab of the Markets page: how unusual each stock's move is for that stock, the chart and what we found beside the pressed one,
and below them what is new: warnings, insiders, mergers and headlines. Its second part, News, says how the stock did around each headline. The usual size of a stock's days comes from data/prices.csv, without the day itself. India has the first part only,
as nobody collects headlines about its stocks.
"""

import html
from urllib.parse import quote, urlencode

import pandas as pd
import streamlit as st

import chart_tool
import company_news
import countries
import country_choice
import dashboard_view
import live_marks as live
import look as plain
import market_board
import market_look as look
import market_today as market
import pulse_view
import pulse_week_view as week
import research_view as research
import small_candles
import today_view as today
import tool_data as data
import visitor_tools
import watchlist_view
import what_moves_view

VIEW, NEWS = "Movers", "News"
WARNINGS, INSIDERS, DEALS, HEADLINES, ELSE = "Warnings", "Insiders Buying", "Mergers and Stakes", "In the News", "Everything Else"  # what is new, below the list
UNUSUAL = "Most Unusual"
LISTS = [UNUSUAL, *market.LISTS]
FEWEST_DAYS = 120  # with a price, for a stock's usual day
LATELY = 20
PICTURE_DAYS, CANDLES = 126, 42  # of the chart beside the list, six months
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


def reason(said, item, told):
    """The short line under a name: what we found beside the move, the strongest first."""
    if told:
        event, one, _ = told
        return f"{event.said} {abs(one.move):.2f} points" if one.points else f"{event.said} {abs(one.move):.0%}"
    words = [text for _, text in said if "Normal Volume" not in text and "Traded" not in text]
    filed = next((text for text in words if text.startswith("Filed: ")), "")
    best = next((text for text in words if text.endswith("Day in a Year")), "")
    return filed or best or next(iter(words), "") or ("In the news" if item else "No filing or news" if country_choice.current().filings else "")


def told_html(told, change):
    """A link to What Moves What for a stock that usually goes this way on such a day."""
    event, one, share = told
    size = f"{abs(one.move):.2f} Points" if one.points else f"{abs(one.move):.1%}"
    way = "beat" if change > 0 else "trailed"
    return f'<li><a href="markets?view=What+Moves+What#event={one.key}" target="_self">{event.said} {size} That Day</a><small>On such days it {way} the {what_moves_view.place().index} {share:.0%} of the time</small></li>'


def picture_html(closes, name):
    values = closes.dropna().iloc[-PICTURE_DAYS:]
    if len(values) < 10:
        return '<p class="mv-none">No past prices yet.</p>'
    drawing = small_candles.stretched(values.tolist(), chart_tool.UP[False], chart_tool.DOWN[False], wide=600, tall=230, most=CANDLES)
    day = lambda when: f"{when:%b} {when.day}"
    return f'<div class="mv-chart">{plain.svg_image(drawing, f"{name}: price of the past six months")}</div><p class="mv-axis"><span>{day(values.index[0])}</span><span>{day(values.index[len(values) // 2])}</span><span>{day(values.index[-1])}</span></p>'


def row_html(row, number, name, note, day, item, told, closes, most):
    """One stock: its row with a button in it, and what opens beside or below."""
    country, short = country_choice.current(), html.escape(research.short_name(row.company))
    said = tags(row, name, note, day)
    way = look_way(row.change)
    price = f'<span{live.figure(f"price {row.ticker}")}>{countries.exact(row.price, country)}</span>'
    times = f'<span class="mv-times"><i style="--w: {min(row.times / most, 1):.2f}"></i><b>{row.times:.1f}x</b></span>' if day and pd.notna(row.times) else '<span class="mv-times"><small>Too new</small></span>' if day else '<span class="mv-times"></span>'
    found = told_html(told, row.change) if told else ""
    found += f'<li><a href="{html.escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(item["title"])}</a><small>{html.escape(item["publisher"])}, {countries.stamp(item["time"], country)}</small></li>' if item else ""
    found += "".join(f'<li><b>{text}</b></li>' for _, text in said)
    found = found or ("<li>No filing or news found.</li>" if country.filings else "<li>Nothing found.</li>")
    usual = f"Its usual day is {row.usual:.1%}, up or down." if pd.notna(row.usual) else "Too new for a usual day."
    detail = (
        f'<div class="mv-more"><div class="mv-top"><h3><span data-logo="{html.escape(row.ticker, quote=True)}"></span>{short} <small>{html.escape(countries.short(row.ticker))}</small></h3><p>{price} {look.move_html(row.change)}</p></div>'
        f'<p class="mv-note">Past six months. {usual}</p>{picture_html(closes, short)}<h4>What We Found Beside the Move</h4><p class="mv-note">It may not be the reason.</p><ul>{found}</ul>'
        f'<a class="mv-open" href="stock?stock={quote(row.ticker)}" target="_self">Open {short}</a></div>')
    return (
        f'<li class="mv-row"><label><input type="radio" name="rs-mover" value="{html.escape(row.ticker, quote=True)}"><span class="mv-logo" data-logo="{html.escape(row.ticker, quote=True)}"></span><span class="mv-name"><b>{short}</b><small>{reason(said, item, told)}</small></span>'
        f'<strong class="mv-{way}"{live.figure(f"move {row.ticker}")}>{research.percent(row.change, 1)}</strong>{times}</label><label class="mv-close" for="mv-none" aria-label="Close"></label>{detail}</li>')


def look_way(change):
    return "flat" if abs(change) < .0005 else "up" if change > 0 else "down"


def list_styles(c):
    mode = "light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"
    down = market_board.FALLING[mode]
    return f"""<style>
    .mv {{position: relative; padding-right: 46%; font-variant-numeric: tabular-nums; line-height: 1.35; min-height: 37rem;}} .mv :is(ul, li, p, h3, h4) {{margin: 0 !important; padding: 0; list-style: none;}} .mv ul {{padding: 0 !important;}}
    .mv input {{position: absolute; opacity: 0; width: 1px; height: 1px; pointer-events: none;}} .mv-none-set {{position: absolute;}}
    .mv-head, .mv-row > label:first-child {{display: grid; grid-template-columns: 2.2rem minmax(0, 1fr) 5rem 9.5rem; gap: .8rem; align-items: center;}} .mv-head {{color: {c["muted"]}; font-size: var(--small); padding: 0 .6rem .4rem;}} .mv-head span:nth-child(n+3) {{text-align: right;}}
    .mv-row {{border-top: 1px solid {c["line"]};}} .mv-row > label:first-child {{cursor: pointer; padding: .5rem .6rem; border-radius: 10px; min-height: 2.2rem;}} .mv-row > label:first-child:hover {{background: {c["tint"]};}} .mv-row > label:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
    .mv-logo {{line-height: 0;}} .mv-logo .logo {{width: 2.2rem; height: 2.2rem; margin: 0; border-radius: 9px;}} .mv-row > label:first-child:not(:has(.logo)) .mv-logo {{display: none;}} .mv-row > label:first-child:not(:has(.logo)) {{grid-template-columns: minmax(0, 1fr) 5rem 9.5rem;}}
    .mv-name b {{display: block; font-weight: 600;}} .mv-name small, .mv-more small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .mv-row strong {{font-weight: 600; text-align: right;}} .mv .mv-up {{color: {c["up"]};}} .mv .mv-down {{color: {down};}}
    .mv-times {{display: grid; grid-template-columns: minmax(0, 1fr) 3rem; gap: .5rem; align-items: center;}} .mv-times i {{display: block; height: .6rem; width: calc(var(--w) * 100%); border-radius: 3px; background: {c["mark"]}; justify-self: end;}} .mv-times b {{font-weight: 500; text-align: right;}}
    .mv-more {{display: none; position: absolute; top: 0; right: 0; bottom: 0; width: calc(46% - 1.6rem); overflow-y: auto; border-left: 1px solid {c["line"]}; padding-left: 1.5rem; box-sizing: border-box;}} .mv-row:has(:checked) .mv-more {{display: block;}} .mv-row:has(:checked) > label:first-child {{background: {c["tint"]};}} .mv-close {{display: none;}}
    .mv-top {{display: flex; justify-content: space-between; align-items: center; gap: .4rem 1rem; flex-wrap: wrap;}} .mv-top h3 {{font-size: var(--block-title); font-weight: 600; display: flex; align-items: center; gap: .5rem;}} .mv-top h3 small {{display: inline; font-weight: 400;}} .mv-top .logo {{width: 1.9rem; height: 1.9rem; margin: 0; border-radius: 8px;}} .mv-top h3 span:empty {{display: none;}} .mv-top p {{font-size: var(--block-title); font-weight: 600; display: flex; gap: .6rem; align-items: center;}}
    .mv .mv-note, .mv-axis, .mv-none {{color: {c["muted"]}; font-size: var(--small);}} .mv-chart {{height: 13rem; margin: .6rem 0 .2rem;}} .mv-chart img {{width: 100%; height: 100%; display: block;}} .mv-axis {{display: flex; justify-content: space-between;}}
    .mv h4 {{font-size: var(--text); font-weight: 600; margin-top: 1rem !important;}} .mv-more li {{border-top: 1px solid {c["line"]}; padding: .5rem 0 !important; font-size: var(--text);}} .mv-more ul {{margin-top: .5rem !important;}} .mv-more li b {{font-weight: 500;}} .mv-more li a {{color: {c["ink"]}; font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}
    .mv .mv-open, .mv-new .mv-open {{display: inline-block; margin-top: .6rem; color: {c["ink"]}; font-weight: 500; font-size: var(--text); border: 1px solid {c["edge"]}; border-radius: 99px; padding: .4rem .95rem; text-decoration: none;}} :is(.mv, .mv-new) .mv-open:hover {{background: {c["tint"]};}}
    @media (min-width: 901px) {{.mv:has([value=""]:checked) .mv-row:first-child .mv-more {{display: block;}} .mv:has([value=""]:checked) .mv-row:first-child > label:first-child {{background: {c["tint"]};}}}}
    @media (max-width: 900px) {{
      .mv {{padding-right: 0; min-height: 0;}} .mv-head {{display: none;}} .mv-row {{position: relative;}} .mv-row > label:first-child, .mv-row > label:first-child:not(:has(.logo)) {{grid-template-columns: 2.2rem minmax(0, 1fr) 4.2rem 3rem; gap: .6rem; padding: .55rem .2rem; min-height: 2.75rem;}} .mv-row > label:first-child:not(:has(.logo)) {{grid-template-columns: minmax(0, 1fr) 4.2rem 3rem;}}
      .mv-times {{grid-template-columns: 1fr;}} .mv-times i {{display: none;}} .mv-more {{position: static; width: auto; border: 1px solid {c["line"]}; border-radius: 12px; padding: .9rem; margin: .1rem 0 .8rem; overflow: visible;}} .mv-row:has(:checked) .mv-close {{display: block; position: absolute; z-index: 1; top: 0; left: 0; right: 0; height: 3.6rem; cursor: pointer;}}
    }}
    .mv-new {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 16px; padding: 1.1rem 1.2rem; line-height: 1.4; scroll-margin-top: 5rem;}} .mv-new :is(h2, h3, p) {{margin: 0 !important; padding: 0;}} .mv-new h2 {{font-size: var(--block-title); font-weight: 600;}} .mv-new h3 {{font-size: var(--text); font-weight: 600;}}
    .mv-new > div > p, .mv-about {{color: {c["muted"]}; font-size: var(--small);}} .mv-picks {{position: relative; display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; margin: .7rem 0 .9rem; padding: 2px;}} .mv-new input {{position: absolute; opacity: 0; width: 1px; height: 1px; pointer-events: none;}}
    .mv-picks label {{flex: none; display: inline-flex; align-items: center; min-height: 2.1rem; padding: 0 .9rem; border: 1px solid {c["line"]}; border-radius: 99px; font-weight: 500; font-size: var(--text); cursor: pointer;}} .mv-picks label:has(:checked) {{background: {c["tint"]}; border-color: {c["accent"]};}} .mv-picks label:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: 1px;}}
    .mv-part {{display: none;}} .mv-part .pw {{margin-top: .4rem !important;}} .mv-else {{list-style: none; margin: .6rem 0 0 !important; padding: 0 !important; columns: 2; column-gap: 2.4rem;}} .mv-else li {{break-inside: avoid; margin: 0; padding: 0;}} .mv-else a {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1rem; padding: .6rem 0; border-top: 1px solid {c["line"]}; color: {c["ink"]}; text-decoration: none;}} .mv-else a:hover b {{text-decoration: underline;}} .mv-else b {{font-weight: 600; display: block;}} .mv-else small {{color: {c["muted"]}; font-size: var(--small);}}
    @media (min-width: 901px) {{.mv-two .pw {{columns: 2; column-gap: 2.4rem;}} .mv-two .pw li {{break-inside: avoid;}}}} @media (max-width: 640px) {{.mv-else {{columns: 1;}} .mv-new {{padding: 1rem;}} .mv-picks {{margin-right: -1rem;}} .mv-picks label {{min-height: 2.75rem;}}}}
    </style>"""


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
    shared = research.share("move", f"Most Unusual, {pd.Timestamp(market.session_date(snapshot)):%B} {market.session_date(snapshot).day}", title, {"type": "bars", "rows": rows}, "The stocks that moved the most against their own usual day.", view="Movers")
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
    week.draw_styles(colors)
    st.html(list_styles(colors))
    now, session = today.now(), market.session_date(snapshot)
    table = with_usual(listed(snapshot), data.load("prices"), session)
    with st.container(key="rw_page"):
        look.draw(hero_html(snapshot, table, now))
        with st.container(key="block_movers"):
            draw_list(snapshot, table, session, now)
        if new := new_html(snapshot, session, now):
            st.html(new)
        if country_choice.current().filings:
            today.credit_news()
        with st.expander("How This Page Works"):
            st.markdown(METHOD if country_choice.current() is countries.US else INDIAN_METHOD)
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()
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
    big, closes = what_moves_view.big_today(snapshot) if day else {}, data.load("prices")
    most = max(shown["times"].max() if day and shown["times"].notna().any() else 1, 1)
    past = lambda ticker: closes[ticker] if ticker in closes else pd.Series(dtype=float)
    rows = "".join(row_html(row, number, name, notes[row.ticker], day, news.get(row.ticker), what_moves_view.told_by(row.ticker, row.change, big), past(row.ticker), most) for number, row in enumerate(shown.itertuples()))
    heads = f'<div class="mv-head"><span></span><span>Press a Stock for Its Chart</span><span>{"Day" if day else period}</span><span>{"Times Its Usual Day" if day else ""}</span></div>'
    st.html(f'<div class="mv"><input type="radio" name="rs-mover" value="" id="mv-none" checked aria-label="No Stock">{heads}<ul>{rows}</ul></div>')
    if len(found) > SHORT:
        st.toggle(f"Show {len(found)} Stocks", key="mk_more")
    note = NOTES.get(name, "")
    if not day:
        note = f"Return over {period.lower()}, dividends included, through {pd.Timestamp(through):%B} {through.day}."
        if through != session:
            note += " Newer closes haven't been added yet."
    late = market.delayed_note(shown, snapshot["taken"]) if market.is_open(snapshot, now) else ""
    st.caption(" ".join(part for part in (note, late) if part))


# ---------------------------------------------------------------- what is new

def pulse_link(key):
    return html.escape("markets?" + urlencode(pulse_view.address(key)), quote=True)


def headlines_html(snapshot, session, now):
    """The newest headlines of companies whose day was unusual, or the newest of all."""
    closed = closing_time(snapshot)
    table = with_usual(market.stock_table(snapshot), data.load("prices"), session).dropna(subset=["change"])
    biggest = table.nlargest(LARGEST, "marketCap").index
    moved = table[(table["times"] >= 1.5) & table.index.isin(biggest)].sort_values("times", ascending=False).index
    found = dict(data.news_about(moved, now, NEWS_ROWS, days=NEWS_DAYS + 1))
    pairs = [(ticker, found[ticker]) for ticker in moved if ticker in found]
    pairs = pairs if len(pairs) >= FEW else data.news_about(biggest, now, NEWS_ROWS, days=NEWS_DAYS)
    return "".join(news_row(ticker, item, table, session, closed, now) for ticker, item in pairs[:6])


def new_html(snapshot, session, now):
    """What companies and insiders did lately, as one card with a choice. India has its own list, as nobody collects the filings there."""
    day, found, names, country = pulse_view.this_day(), pulse_view.events(), pulse_view.names(), country_choice.current()
    texts = pulse_view.pills(found)
    named = lambda ticker: f'<span class="mv-logo" data-logo="{html.escape(ticker, quote=True)}"></span>{research.link(ticker, names.get(ticker, countries.short(ticker)))}'
    parts = []
    if country.filings:
        if lately := week.warned_lately(day):
            warned, counted, large, quiet = lately
            parts.append((WARNINGS, f'<h2>What Usually Follows Each Warning?</h2><p>{len(warned)} {"company" if len(warned) == 1 else "companies"} gave the SEC a warning in the past week. Of 100 companies that gave the same one, this many went bankrupt within two years. Without a warning: {week.next_view.in_100(quiet["rate"]).lower()}.</p>'
                          f'<div class="mv-two">{week.warnings_html(warned, counted, large, lambda ticker: research.link(ticker, names.get(ticker, countries.short(ticker))))}</div><a class="mv-open" href="what-happens-next" target="_self">See Every Warning</a>'))
        bought = pulse_view.pulse.largest_buys(found.get("insiders"), day)
        if len(bought):
            parts.append((INSIDERS, f'<h2>Where Insiders Bought the Most</h2><p>Directors, bosses and owners of more than 10%, in the past week. A purchase alone says little: a year later 37 in 100 such stocks beat the S&amp;P 500, about the same as at other companies of their size.</p>'
                          f'<div class="mv-two">{week.buyers_html(bought, named, data.scan_table()["return3m"])}</div><a class="mv-open" href="{pulse_link("insiders")}" target="_self">See All Insider Trades</a>'))
        deals = pulse_view.pulse.deals([found.get(key) for key in ("stakes", "mergers")], day)
        if len(deals):
            parts.append((DEALS, f'<h2>Mergers, Offers and Large Stakes</h2><p>The largest companies first. The day opens the filing.</p><div class="mv-two">{week.deals_html(deals, named)}</div>'
                          + "".join(f'<a class="mv-open" href="{pulse_link(key)}" target="_self">{words}</a> ' for key, words in (("mergers", "See All Takeovers and Mergers"), ("stakes", "See All Large Stakes")) if key in texts)))
        if lines := headlines_html(snapshot, session, now):
            parts.append((HEADLINES, f'<h2>Headlines, and How the Stock Moved</h2><p>The number is the stock\'s move on {pd.Timestamp(session):%A, %B} {session.day}. A headline doesn\'t have to be the reason.</p><ul class="rw-list rw-news">{lines}</ul><a class="mv-open" href="markets?view=Movers&amp;part=News" target="_self">See All News</a>'))
    if texts:
        said, rows = pulse_view.leads(found, texts), ""
        for key, text in texts.items():
            rows += f'<li><a href="{pulse_link(key)}" target="_self"><span><b>{html.escape(pulse_view.pulse.ROWS[key].title)}</b><small>{html.escape(said.get(key, ""))}</small></span><small>{html.escape(text)}</small></a></li>'
        parts.append((ELSE, f'<h2>{"Every Kind of News" if country.filings else "What Is New in Indian Stocks"}</h2><ul class="mv-else">{rows}</ul>'))
    if not parts:
        return ""
    picks = "".join(research.radio("new", name, not number, name) for number, (name, _) in enumerate(parts))
    shown = '.mv-part-0 {display: block;}' if len(parts) == 1 else "".join(f'.mv-new:has([name="rs-new"][value="{name}"]:checked) .mv-part-{number} {{display: block;}}' for number, (name, _) in enumerate(parts))
    picks = f'<div class="mv-picks" role="radiogroup" aria-label="What Is New">{picks}</div>' if len(parts) > 1 else ""
    return f'<style>{shown}</style><section class="mv-new" id="new">{picks}{"".join(f"""<div class="mv-part mv-part-{number}">{inside}</div>""" for number, (_, inside) in enumerate(parts))}</section>'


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
    return look.hero("News With a Reaction", title, detail, research.share("move", "In the News", title, {"type": "bars", "rows": rows}, "Stocks in the news that had an unusual day.", view="Movers"))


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
