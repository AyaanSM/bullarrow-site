"""The top of the Portfolio page: which portfolio is open, its buttons, the yearly return and the portfolio as one company.
Only drawing happens here. The math is in portfolio_return.py and portfolio_company.py, and the saving in portfolio_store.py."""

import html
from typing import NamedTuple

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import market_today
import portfolio_book as book
import portfolio_company as company
import portfolio_editor as editor
import portfolio_health as health
import portfolio_news_view as own_news
import portfolio_return as returns
import portfolio_store as store
import site_chart
import today_view
import tool_data as data

WINDOW = "portfolio_window"  # which window to open: NEW or CHANGE
NEW, CHANGE = "new", "change"
TIMES = "portfolio_list_used"  # how often something was picked in the list
MOST_NAMED = 5  # companies that are left out, by name
LEAST_POINTS = 5  # days, or there is nothing to see in a chart
PATH_HEIGHT = 270


def draw_styles(colors, down):
    st.html(f"""<style>
[class*="st-key-portfolio_books"] {{width: fit-content;}}
[class*="st-key-portfolio_books"] > div > button, [class*="st-key-portfolio_books"] [data-testid="stPopoverButton"] {{border: 0; background: none; padding: 0; min-height: 0; color: {colors['ink']}; gap: .3rem;}}
[class*="st-key-portfolio_books"] :is([data-testid="stPopoverButton"], [data-testid="stPopover"] > button) p {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.25; margin: 0; text-align: left;}}
[class*="st-key-portfolio_books"] [data-testid="stPopoverBody"] {{left: 0; right: auto;}}
.pf-for-readers {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); margin: 0; padding: 0; font-size: var(--text);}}
.stElementContainer:has(.pf-for-readers) {{position: absolute; width: 1px !important;}}
.st-key-portfolio_book_list {{gap: .15rem; width: 19rem; max-width: 78vw;}}
.st-key-portfolio_book_list button {{width: 100%; justify-content: flex-start; border: 0; background: none; padding: .55rem .8rem !important; border-radius: 9px; color: {colors['ink']}; min-height: 0;}}
.st-key-portfolio_book_list button > div {{justify-content: flex-start;}}
.st-key-portfolio_book_list button:hover {{background: {colors['panel']};}}
.st-key-portfolio_book_list :is([class*="st-key-portfolio_book_open"], [class*="st-key-portfolio_book_other"]) button :is(div, span:has(p)) {{width: 100%;}}
.st-key-portfolio_book_list button p {{border: 0; text-decoration: none !important; margin: 0; font-weight: 500; font-size: var(--text); font-variant-numeric: tabular-nums;}}
.st-key-portfolio_book_list :is([class*="st-key-portfolio_book_open"], [class*="st-key-portfolio_book_other"]) button p {{display: flex; justify-content: space-between; gap: 1rem; width: 100%;}}
.st-key-portfolio_book_list button p > span {{color: {colors['muted']} !important; font-weight: 400;}}
[class*="st-key-portfolio_book_open"] button {{background: {colors['tint']} !important; color: {colors['accent']};}}
.st-key-portfolio_book_list hr {{margin: .35rem 0; border: 0; border-top: 1px solid {colors['line']};}}
.st-key-portfolio_head {{flex-wrap: nowrap; gap: .6rem;}} .st-key-portfolio_head > :first-child {{flex: 1 1 auto; min-width: 0;}} .st-key-portfolio_head > * {{width: auto; flex: 0 0 auto;}}
.st-key-portfolio_more_list {{width: 15rem; max-width: 78vw; gap: .15rem;}}
.st-key-portfolio_more_list :is(button, a) {{width: 100%; justify-content: flex-start !important; border: 0 !important; background: none !important; padding: .55rem .8rem !important; border-radius: 9px; min-height: 2.75rem; color: {colors['ink']};}} .st-key-portfolio_more_list button > div {{justify-content: flex-start;}}
.st-key-portfolio_more_list :is(button, a):hover {{background: {colors['panel']} !important;}}
.st-key-portfolio_more [data-testid="stPopoverBody"] {{left: auto; right: 0; padding: .5rem;}} .st-key-portfolio_more_list :is(button, a) {{text-align: left;}}
.st-key-portfolio_top {{display: grid; grid-template-columns: 15rem minmax(0, 1fr); gap: 1rem 2.5rem; align-items: start;}} .st-key-portfolio_top > * {{width: 100%; max-width: none; min-width: 0;}}
@media (max-width: 900px) {{.st-key-portfolio_top {{grid-template-columns: minmax(0, 1fr);}}}}
.pf-ask {{margin: 0; max-width: 34em; color: {colors['muted']}; font-size: var(--text); line-height: 1.5;}} .pf-ask b {{display: block; color: {colors['ink']}; font-weight: 600;}}
.pf-big {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; margin: .3rem 0 .7rem;}}
.pf-return .pf-pair {{font-size: var(--table); grid-template-columns: minmax(4.8rem, max-content) minmax(0, 1fr) 3.8rem; margin: .35rem 0;}}
.pf-return .pf-pair u {{height: 12px;}}
.pf-return .pf-pair.pf-lost u {{background: {down};}}
.pf-return p.pf-text {{font-size: var(--text); line-height: 1.6; margin: .9rem 0;}} .pf-return p.pf-text b {{font-weight: 600;}}
.pf-new {{margin: .1rem 0 0; color: {colors['muted']}; font-size: var(--small); line-height: 1.45;}}
.pf-return p.pf-small {{color: {colors['muted']}; font-size: var(--small); line-height: 1.5; margin: 0;}}
.pf-lines {{width: 100%; border-collapse: collapse; font-size: var(--text); font-variant-numeric: tabular-nums; margin: .2rem 0 .9rem;}}
.pf-lines :is(td, th) {{border: 0; border-top: 1px solid {colors['line']}; padding: .62rem 0; text-align: right; white-space: nowrap; font-weight: 400;}}
.pf-lines :is(td, th):first-child {{text-align: left; white-space: normal;}} .pf-lines :is(td, th) + :is(td, th) {{padding-left: 1.1rem;}}
.pf-lines thead th {{border-top: 0; color: {colors['muted']}; font-weight: 500; font-size: var(--table);}}
.pf-lines td:nth-child(2) {{font-weight: 600;}}
table.pf-grid {{border: 1px solid {colors['line']}; border-radius: 10px; border-collapse: separate; border-spacing: 0; overflow: hidden; margin-top: .6rem;}}
.pf-grid :is(td, th):is(td, th) {{padding: .62rem .85rem; vertical-align: middle;}} .pf-grid :is(td, th) + :is(td, th) {{border-left: 1px solid {colors['line']}; width: 24%;}}
.pf-grid thead th {{background: {colors['stripe']}; color: {colors['ink']}; font-weight: 600;}}
.pf-steps {{list-style: none; counter-reset: step; margin: .2rem 0 .4rem; padding: 0; font-size: var(--text);}}
.pf-steps li {{counter-increment: step; display: grid; grid-template-columns: 2rem minmax(0, 1fr); border-top: 1px solid {colors['line']}; margin: 0; padding: .62rem 0;}}
.pf-steps li::before {{content: counter(step); color: {colors['muted']}; font-weight: 600;}}
@media (max-width: 640px) {{
  .st-key-portfolio_head {{gap: .45rem;}} .st-key-portfolio_head :is(.st-key-portfolio_edit, .st-key-portfolio_more) button {{padding: 0 .7rem !important;}} .st-key-portfolio_edit [data-testid="stIconMaterial"] {{display: none;}}
}}
@media (max-width: 380px) {{.st-key-portfolio_head {{gap: .3rem;}} .st-key-portfolio_head :is(.st-key-portfolio_edit, .st-key-portfolio_more) button {{padding: 0 .5rem !important;}} .st-key-portfolio_more [data-testid="stPopoverButton"] > :last-child:not(:first-child) {{display: none;}}}}
.pf-lines small {{display: block; color: {colors['muted']}; font-size: var(--small); line-height: 1.4;}}
</style>""")


# ---------------------------------------------------------------- the portfolios

def _worth(place, stocks, quotes):
    """What a portfolio is worth, in short."""
    lots = store.lots(place)
    priced, _ = book.with_custom(lots, store.only(quotes, [lot["ticker"] for lot in lots]), {})
    value = sum(lot["shares"] * priced["price"].get(lot["ticker"], 0) for lot in lots)
    return countries.exact(value, country_choice.current(), 0).replace("$", "\\$")


def _plain(name):
    """A name as it stands, on a button that reads Markdown. clean_book_name lets few other marks through."""
    return name.replace("(", "\\(").replace(")", "\\)")


def _close_list():
    st.session_state[TIMES] = st.session_state.get(TIMES, 0) + 1
    st.rerun()


def _open_window(which):
    st.session_state[WINDOW] = which
    _close_list()


def draw_books(stocks, quotes):
    """The open portfolio's name, which opens the list of them all."""
    names, chosen = store.names(), store.chosen()
    title = store.ALL_NAME if chosen == book.ALL else names[chosen]
    st.html(f'<h1 class="pf-for-readers">{html.escape(title)}</h1>')
    # Another key each time, because only a new list is closed
    with st.popover(_plain(title), type="tertiary", key=f"portfolio_books_{st.session_state.get(TIMES, 0)}"), st.container(key="portfolio_book_list"):
        for place in [*range(len(names)), *([book.ALL] if len(names) > 1 else [])]:
            if place == book.ALL:
                st.html("<hr>")
            name = store.ALL_NAME if place == book.ALL else names[place]
            if st.button(f"{_plain(name)} :gray[{_worth(place, stocks, quotes)}]", type="tertiary", key=f"portfolio_book_{'open' if place == chosen else 'other'}_{place}", width="stretch"):
                store.choose(place)
                _close_list()
        st.html("<hr>")
        if len(names) < book.MOST_BOOKS and st.button("New Portfolio", icon=":material/add:", type="tertiary", key="portfolio_book_new", width="stretch"):
            _open_window(NEW)
        if chosen != book.ALL and st.button("Rename or Delete", icon=":material/edit:", type="tertiary", key="portfolio_book_change", width="stretch"):
            _open_window(CHANGE)


@st.dialog("New Portfolio")
def _new_book():
    name = st.text_input("Name", key="portfolio_new_name", max_chars=book.MOST_BOOK_NAME, placeholder="Retirement")
    if st.button("Create", type="primary", key="portfolio_new_save", width="stretch"):
        if problem := store.add_book(name or ""):
            st.warning(problem, icon=":material/info:")
        else:
            st.rerun()


@st.dialog("Rename or Delete")
def _change_book():
    place = store.chosen()
    held = len({lot["ticker"] for lot in store.lots()})
    name = st.text_input("Name", value=store.names()[place], key="portfolio_change_name", max_chars=book.MOST_BOOK_NAME)
    if st.button("Save the Name", type="primary", key="portfolio_change_save", width="stretch"):
        if problem := store.rename_book(place, name or ""):
            st.warning(problem, icon=":material/info:")
        else:
            st.rerun()
    what = f"its {held} holding{'' if held == 1 else 's'} and past sales" if held else "everything in it"
    sure = st.checkbox(f"I want to delete this portfolio with {what}. It can't be brought back", key="portfolio_delete_sure")
    if st.button("Delete This Portfolio", icon=":material/delete:", key="portfolio_delete", disabled=not sure, width="stretch"):
        store.delete_book(place)
        st.rerun()


def open_windows():
    """Opens the window that was asked for. It can't be done from the part of the page that redraws by itself."""
    which = st.session_state.pop(WINDOW, None)
    if which == NEW:
        _new_book()
    elif which == CHANGE and store.chosen() != book.ALL:
        _change_book()


def draw_head(stocks, names, quotes, lots, sales, example, adds=False):
    """The name and the buttons. With adds, Add a Stock and the report stand beside the menu, and Edit is in it. Returns the place of the one-page report, which only the USA has."""
    together, reported = not example and store.chosen() == book.ALL, country_choice.current() is countries.US and len(lots) > 0
    report = None
    with st.container(key="portfolio_head", horizontal=True, vertical_alignment="center"):
        with st.container(key="portfolio_name"):
            if example:
                st.html('<h2 class="page-title">An Example Portfolio</h2>')
            else:
                draw_books(stocks, quotes)
        if example:
            return None
        if adds:
            return _draw_buttons(names, quotes, lots, sales, together, reported)
        if not together and st.button("Edit", icon=":material/edit:", key="portfolio_edit", help="Add, change or remove holdings"):
            editor.start(None)
            st.rerun()
        with st.popover("More", key="portfolio_more"), st.container(key="portfolio_more_list"):
            if reported:
                report = st.container()
            if not together and st.button("Import", key="portfolio_upload_page", width="stretch", help=editor.IMPORT_HELP):
                st.session_state["portfolio_open_upload"] = True
                st.rerun()
            st.download_button(
                "Download", book.write_csv(lots, names, quotes["price"].to_dict(), sales), "my-portfolio.csv", "text/csv", key="portfolio_download",
                on_click="ignore", width="stretch", help="Everything here as a CSV file. Import it on another device to open the same portfolio there.",
            )
    if together:
        st.caption("To change something, open one of your portfolios from the name above.")
    return report


def _draw_buttons(names, quotes, lots, sales, together, reported):
    """More, One-Page Report and Add a Stock. Returns the place of the report."""
    with st.popover("More", key="portfolio_more"), st.container(key="portfolio_more_list"):
        if not together and st.button("Edit Holdings", key="portfolio_edit", width="stretch"):
            editor.start(None)
            st.rerun()
        if not together and st.button("Import", key="portfolio_upload_page", width="stretch", help=editor.IMPORT_HELP):
            st.session_state["portfolio_open_upload"] = True
            st.rerun()
        st.download_button(
            "Download", book.write_csv(lots, names, quotes["price"].to_dict(), sales), "my-portfolio.csv", "text/csv", key="portfolio_download",
            on_click="ignore", width="stretch", help="Everything here as a CSV file. Import it on another device to open the same portfolio there.",
        )
        if together:
            st.caption("To change something, open one of your portfolios from its name.")
    report = st.container(key="portfolio_report_place", width="content") if reported else None
    if not together:
        st.button("Add a Stock", key="portfolio_add", on_click=editor.start)
    return report


# ---------------------------------------------------------------- the yearly return

def today_of(quotes, closes):
    """The day of the prices in quotes."""
    snapshot = today_view.latest()
    if snapshot is not None:
        return pd.Timestamp(market_today.session_date(snapshot)).tz_localize(None).normalize()
    return max((close.index[-1] for close in closes.values()), default=pd.Timestamp.now().normalize())


class Found(NamedTuple):
    """What the purchases earned. back is None without a purchase that has a cost and a date, and so is path, their value over time."""

    gains: returns.Gains | None
    back: returns.Return | None
    path: pd.DataFrame | None
    index_name: str


def market_until(symbol, quotes, day):
    """The closes of the index, with today's price at the end once the day has begun."""
    bars = data.load_bars(symbol)
    market = bars["close"] if len(bars) else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    now = quotes["price"].get(symbol)
    if len(market) and now and pd.notna(now) and day > market.index[-1]:
        market = pd.concat([market, pd.Series([float(now)], index=[day])])
    return market


def prices_of(quotes):
    return {ticker: float(price) for ticker, price in quotes["price"].dropna().items()}


def measure(lots, sales, quotes, closes):
    """All that the top of the page and Returns say about everything with a cost."""
    symbol, name = own_news.chosen_index()
    day = today_of(quotes, closes)
    market, prices = market_until(symbol, quotes, day), prices_of(quotes)
    # A company that is gone isn't in the files, which must not read as one that never paid
    payouts = {ticker: data.load_payouts(ticker) if ticker in prices else None for ticker in {purchase["ticker"] for purchase in [*lots, *sales] if not book.is_custom(purchase) and purchase["date"] and purchase["cost"]}}
    back = returns.measure(lots, sales, prices, payouts, market, day)
    path = None if back is None else returns.over_time(lots, sales, prices, closes, payouts, market, day)
    return Found(returns.gains(lots, sales, prices, payouts), back, path, name)


def _signed(rate):
    return f"{'+' if rate >= 0 else chr(0x2212)}{abs(rate):.1%}"


def _tone(value):
    return "pf-up" if value > 0 else "pf-down" if value < 0 else ""


def _span(days):
    months = round(days / 30.44)
    return f"{days} Days" if days < 60 else f"{months} Months"


def _bars_html(found, index_name):
    """Two bars from the same start. A loss is as long as it is large, in red."""
    both = [("You", found.rate, " pf-main"), (index_name, found.market_rate, "")]
    longest = max(abs(rate) for _, rate, _ in both) or 1
    return "".join(
        f'<div class="pf-pair{" pf-lost" if rate < 0 else tone}"><span>{html.escape(who)}</span><u style="width: {abs(rate) / longest:.1%}"></u><span>{f"{rate:.1%}".replace("-", chr(0x2212))}</span></div>'
        for who, rate, tone in both
    )


def _against(found, dollars, example=False):
    """The same money in the index, in a sentence."""
    who = "The example is" if example else "You are"
    back, name = found.back, html.escape(found.index_name)
    if back.market_value is None:
        return ""
    ahead, whole = back.value - back.market_value, lambda value: countries.exact(value, country_choice.current(), 0)
    end = f'<b class="{_tone(ahead)}">{whole(abs(ahead))} {"ahead" if ahead >= 0 else "behind"}</b> since {back.first:%B %Y}'
    if back.market_value < 0:
        return f"{who} {end}. The same money in the {name} would have run out before your last sale."
    return f"{who} {end}. The same money in the {name} on the same days would be worth {whole(back.market_value)}."


def _uncounted(back):
    return "" if back.counted == back.purchases else f"{back.counted} of your {back.purchases} purchases {'is' if back.counted == 1 else 'are'} counted. The others have no cost or date, or no prices."


def draw_over_time(found, lots, colors, dollars, editable, example=False, mix=""):
    """The value on every day since the first purchase, next to the same money in the index. mix is a sentence about the largest sector."""
    back, path, who = found.back, found.path, "Example" if example else "You"
    with st.container(key="portfolio_path"):
        mix = f'<p class="pf-against pf-mix">{mix}</p>' if mix else ""
        if back is None:
            if mix:
                st.html(mix)
            if not lots:
                return
            st.html(f'<p class="pf-ask"><b>See Your Money Against the {html.escape(found.index_name)}</b>{NO_RETURN}</p>')
            if editable and st.button("Add Dates and Costs", icon=":material/edit:", key="portfolio_add_dates_top"):
                editor.start(None)
                st.rerun()
            return
        if words := _against(found, dollars, example):
            st.html(f'<p class="pf-against">{words}{f"<small>{_uncounted(back)}</small>" if _uncounted(back) else ""}</p>{mix}')
        elif mix:
            st.html(mix)
        if path is not None and len(path) >= LEAST_POINTS:
            if path["paid"].min() < 0:  # sales brought back more than went in, and money below zero means nothing to a reader
                path = path.drop(columns="paid")
            # Months of buying look like a rise, so a longer time opens on its last year
            flows = path["flow"]
            path = path.drop(columns="flow")
            span = "1Y" if (path.index[-1] - path.index[0]).days > LONG else "All"
            site_chart.lines(path.rename(columns={"value": who, "index": found.index_name, "paid": "Money Put In"}), colors, "portfolio_path_chart", together=False, height=PATH_HEIGHT, digits=0, candles=True, simple=True, span=span, flows=flows)
            if flows.iloc[1:].any():
                st.html('<p class="pf-new">Candles show only what your holdings did. Money you add or take out moves the gray line.</p>')


def _gain_lines(gains, dollars):
    whole = lambda value: dollars(round(value), sign=True).split(".")[0]
    lines = [
        ("Gain on What You Own" if gains.owned >= 0 else "Loss on What You Own", gains.owned, bool(gains.owned)),
        (f"{'Gain' if gains.sold >= 0 else 'Loss'} on {gains.sales} Past Sale{'' if gains.sales == 1 else 's'}", gains.sold, gains.sales),
        ("Dividends Received", gains.dividends, gains.dividends > 0),
    ]
    rows = "".join(f'<tr><td>{name}</td><td class="{_tone(value)}">{whole(value)}</td></tr>' for name, value, shown in lines if shown)
    return f'<p class="pf-small">Where your total gain came from</p><table class="pf-lines"><tbody>{rows}</tbody></table>' if gains.sales or gains.dividends else ""


def _return_notes(found, index_name):  # found is a returns.Return
    notes = [f"Since {health.day_text(found.first)}, {found.first.year}."]
    if found.without_dividends:
        notes.append(f"The dividends of {_listed(found.without_dividends)} aren't known, so they are missing.")
    elif not own_news.index_with_dividends():
        notes.append(f"Your dividends are included. Those of the {index_name} aren't.")
    else:
        notes.append("Dividends are included on both sides.")
    notes.append("Before tax and fees.")
    notes += [_uncounted(found)] if _uncounted(found) else []
    return " ".join(notes)


LONG = 500  # days
NO_RETURN = "Enter what you paid and when, and you see here what your money earned in a year, next to the same money in an index."


def draw_no_return(lots, editable):
    """The place of the return while no purchase has a cost and a date: what is missing, and how to add it."""
    undated, unpriced = sum(not lot["date"] for lot in lots), sum(not lot["cost"] for lot in lots)
    missing = [f"{count:,} of {len(lots):,} {'has' if count == 1 else 'have'} no {what}" for count, what in ((undated, "purchase date"), (unpriced, "cost")) if count]
    with blocks.block("return", "Your True Yearly Return", "Counts when you put money in and when you took it out.", fill=True):
        steps = ("Open your holdings with the button below.", "Next to each stock, enter the day you bought it and what you paid for one share.", "Press Save Changes. Your return shows here once your first purchase is a month old.")
        st.html(
            f'<div class="pf-return"><p class="pf-text">{NO_RETURN}</p>'
            + (f'<p class="pf-text"><b>Of your purchases, {" and ".join(missing)}.</b></p>' if missing else "")
            + (f'<ol class="pf-steps">{"".join(f"<li>{step}</li>" for step in steps)}</ol>' if editable else "") + "</div>"
        )
        if editable and st.button("Add Dates and Costs", icon=":material/edit:", key="portfolio_add_dates", width="stretch"):
            editor.start(None)
            st.rerun()


def draw_return(measured, dollars):
    gains, found, index_name = measured.gains, measured.back, measured.index_name
    short = found.days < returns.YEAR
    title = "Your True Return So Far" if short else "Your True Yearly Return"
    with blocks.block("return", title, "Counts when you put money in and when you took it out.", fill=True):
        if found.rate is None:
            lead = "Come back once your first purchase is a month old. Before that, a yearly return says nothing." if found.days < returns.LEAST_DAYS else "These purchases and sales have no single yearly return. Check their dates and prices."
            st.html(f'<div class="pf-return"><p class="pf-text">{lead}</p>{_gain_lines(gains, dollars)}</div>')
            return
        when = f"in {_span(found.days)}" if short else "a Year"
        st.html(
            f'<div class="pf-return"><div class="pf-big {_tone(found.rate)}">{_signed(found.rate)} {when}</div>'
            + (_bars_html(found, index_name) if found.market_rate is not None else "") + _gain_lines(gains, dollars)
            + f'<p class="pf-small">{html.escape(_return_notes(found, index_name))}</p></div>'
        )


# ---------------------------------------------------------------- as one company

def _change(value):
    return "n/a" if value is None else f"{'+' if value >= 0 else chr(0x2212)}{abs(value):.0%}"


def _listed(tickers):
    """AAPL, KO and 3 more"""
    said = [countries.short(ticker) for ticker in tickers[:MOST_NAMED]] + ([f"{len(tickers) - MOST_NAMED} more"] if len(tickers) > MOST_NAMED else [])
    return " and ".join(filter(None, [", ".join(said[:-1]), said[-1]]))


def _most(share):
    """A share of what isn't everything, so never 100%."""
    return f"{min(share, .99):.0%}" if share >= .01 else "under 1%"


def draw_company(table, lots, names, stocks, dollars):
    """The holdings as one company, next to the country's main index as one company."""
    custom = {lot["ticker"] for lot in lots if book.is_custom(lot)}
    known = set(stocks["ticker"])
    owned = table.loc[[ticker for ticker in table.index if ticker in known and ticker not in custom], "value"]
    if owned.empty:
        return False
    mine = company.combine(owned, data.company_figures())
    if mine is None:
        return False
    index_name, index = data.index_as_one()
    count, whole = len(mine.companies), lambda value: dollars(round(value)).split(".")[0]
    earns = f"earns {whole(mine.profit)}" if mine.profit >= 0 else f"loses {whole(-mine.profit)}"
    counted = float(table.loc[list(mine.companies), "value"].sum() / table["value"].sum())
    part = "" if count == len(table) else f"Counts {count} of your {len(table)} holdings, {_most(counted)} of your money. "
    note = f"{part}Your part of {'this company' if count == 1 else f'these {count} companies'} sells {whole(mine.sales)} and {earns} a year."
    sign = country_choice.current().sign
    rows = [
        ("P/E", f"What you pay for {sign}1 of yearly profit", *("No profit" if one.pe is None else f"{one.pe:.1f}" for one in (mine, index))),
        ("Profit Margin", f"What is left of {sign}100 of sales", f"{mine.profit / mine.sales:.0%}", f"{index.profit / index.sales:.0%}"),
        ("Sales Growth", "Newest quarter against a year earlier", _change(mine.sales_growth), _change(index.sales_growth)),
        ("Profit Growth", "Newest quarter against a year earlier", _change(mine.profit_growth), _change(index.profit_growth)),
        ("Debt", "Years of profit needed to repay it, without banks", *("n/a" if one.debt_years is None else f"{one.debt_years:.1f}" for one in (mine, index))),
    ]
    body = "".join(f"<tr><td>{name}<small>{about}</small></td><td>{yours}</td><td>{theirs}</td></tr>" for name, about, yours, theirs in rows)
    say = lambda ticker: health.short_name(names.get(ticker) or ticker)
    leader = f'<p class="pf-text">{html.escape(say(mine.leader))} makes {mine.leader_share:.0%} of these sales, so it moves the figures most.</p>' if mine.leader else ""
    out = [ticker for ticker in owned.index if ticker not in mine.companies]
    funds = [ticker for ticker in table.index if ticker not in known and ticker not in custom]
    notes = [f"Funds aren't counted, so {_listed(funds)} {'is' if len(funds) == 1 else 'are'} left out."] if funds else []
    notes += [f"We have no figures we trust for {_listed(out)}."] if out else []
    notes += ["Custom holdings aren't in it."] if custom else []
    left_out = f'<p class="pf-small">{html.escape(" ".join(notes))}</p>' if notes else ""  # above the figures, as they mean little to somebody who thinks everything is in them
    with blocks.block("company", "Your Portfolio as One Company", html.escape(note), fill=True):
        st.html(
            f'<div class="pf-return">{left_out}<table class="pf-lines pf-grid"><thead><tr><th>Measure</th><th>You</th><th>{html.escape(index_name)}</th></tr></thead><tbody>{body}</tbody></table>{leader}</div>'
        )
    return True
