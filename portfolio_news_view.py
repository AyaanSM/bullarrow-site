"""What is new in a visitor's holdings and what they pay, for the Portfolio page, and the index they are compared with. Only
drawing happens here. The rules are in portfolio_news.py."""

import html
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import countries
import country_choice
import indian_markets
import portfolio_book as book
import portfolio_health as health
import portfolio_news as news
import pulse_view
import stock_changes
import tables
import today_view as today
import tool_data as data
from forensic_view import load_flags

PAYERS = 5  # rows of the dividends at first
EVENTS = 6  # shown at first
HEADLINES, NEWS_DAYS = 6, 14
INDEX = "portfolio_index"
# Funds stand for the indexes, because an index leaves out dividends and a visitor's holdings don't.
INDEXES = {
    "SPY": "S&P 500", "QQQ": "Nasdaq 100", "DIA": "Dow 30", "IWM": "Russell 2000, Small Companies", "IJH": "S&P 400, Mid-Size Companies", "VTI": "Whole US Market",
    "VT": "Whole World", "AGG": "US Bonds", "XLK": "Technology", "XLF": "Financials", "XLV": "Health Care", "XLE": "Energy", "XLI": "Industrials", "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples", "XLU": "Utilities", "XLC": "Communications", "XLB": "Materials", "XLRE": "Real Estate",
}
# Only two Indian funds have prices here, so the others are the indexes themselves.
INDIAN_INDEXES = {"NIFTYBEES.NS": "Nifty 50", "^BSESN": "Sensex", "^CRSLDX": "Nifty 500", "NIFTYMIDCAP150.NS": "Nifty Midcap 150", **{symbol: name.split(" (")[0] for symbol, name in indian_markets.SECTORS.items()}}


def draw_styles(colors, down):
    pulse_view.draw_styles(colors)
    today.draw_styles(colors)
    st.html(f"""<style>
    .pf-said, .pf-from {{font-size: var(--text); line-height: 1.6; margin: .2rem 0 0; max-width: 52em;}}
    .pf-said b, .pf-from b {{font-weight: 600; white-space: nowrap;}} :is(.pf-said, .pf-from) .pf-up {{color: {colors['up']};}} :is(.pf-said, .pf-from) .pf-down {{color: {down};}}
    .pf-events {{list-style: none; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.4;}}
    .pf-events li {{display: grid; grid-template-columns: 5.6rem minmax(0, 1fr) auto; gap: 0 .8rem; align-items: baseline; margin: 0 !important; padding: .5rem 0 !important; border-top: 1px solid {colors['line']};}}
    .pf-events li:first-child {{border-top: 0;}} .pf-events li.pf-same {{border-top-color: transparent; padding-top: 0 !important;}}
    .pf-events time, .pf-events small {{color: {colors['muted']}; font-size: var(--small); white-space: nowrap;}}
    .pf-events p {{color: {colors['muted']}; font-size: var(--table); margin: 0;}}
    .pf-events a {{color: {colors['ink']}; text-decoration: none;}} .pf-events a:is(:hover, :focus-visible) {{text-decoration: underline;}} .pf-events b {{font-weight: 600;}}
    @media (max-width: 640px) {{.pf-events li {{grid-template-columns: 4.9rem minmax(0, 1fr); column-gap: .5rem;}} .pf-end {{grid-column: 2; text-align: left;}}}}
    .pf-end {{display: flex; gap: .7rem; align-items: baseline; text-align: right; font-variant-numeric: tabular-nums;}} .pf-end a {{color: {colors['link']};}}
    .st-key-portfolio_period [role="radiogroup"] {{gap: .4rem;}}
    .st-key-portfolio_period button {{border: 1px solid {colors['edge']} !important; border-radius: 999px !important; margin: 0 !important; min-height: 2.4rem; padding: 0 .9rem !important; background: {colors['surface']};}}
    .st-key-portfolio_period button[aria-checked="true"] {{background: {colors['tint']} !important; border-color: {colors['accent']} !important;}}
    @media (max-width: 640px) {{.st-key-portfolio_period [role="radiogroup"] {{gap: .3rem;}} .st-key-portfolio_period button {{min-height: 2.75rem; padding: 0 .6rem !important;}}}}
    .st-key-portfolio_index_pick {{max-width: 20rem;}}
    </style>""")


# ---------------------------------------------------------------- what is new

def _yearly_rates(stocks, funds):
    """What one share of each stock and fund pays in a year."""
    rates = stocks.set_index("ticker")
    rates = rates["dividendYield"] * rates["price"]
    listed = data.load("fund_list")
    if country_choice.current() is countries.US and len(listed):
        listed = listed.set_index("ticker")
        rates = pd.concat([rates, (listed["yield"] * funds["price"].reindex(listed.index)).rename(None)])
    return rates[~rates.index.duplicated()]


def dividends(positions, stocks, quotes):
    return news.income(positions, _yearly_rates(stocks, quotes))


def _events_html(events, names):
    """One line for each event: its day, the company with what happens, and on the right the amount, the document or how soon it is."""
    out, last, now = "", None, pulse_view.this_day()
    for event in events.itertuples():
        days = (event.day - now).days
        end = f'<span class="{f"mp-{event.way}" if event.way else ""}">{html.escape(event.amount)}</span>' if event.amount else ""
        end += f'<a href="{html.escape(event.url, quote=True)}" target="_blank" rel="noopener noreferrer">Open</a>' if event.url else ""
        if days >= 0:
            end += f"<small>{'Today' if days == 0 else 'Tomorrow' if days == 1 else f'In {days} Days'}</small>"
        out += (
            f'<li{"" if event.day != last else " class=pf-same"}><time>{today.day_text(event.day) if event.day != last else ""}</time>'
            f'<div><a href="stock?stock={quote(event.ticker)}" target="_self"><b>{html.escape(countries.short(event.ticker))}</b> {html.escape(health.short_name(tables.plain_name(names.get(event.ticker, ""))))}</a>'
            f'{f"<p>{html.escape(event.text)}</p>" if event.text else ""}</div><span class="pf-end">{end}</span></li>'
        )
        last = event.day
    return f'<ul class="pf-events">{out}</ul>'


def _event_list(events, names, key, empty):
    """The nearest events, and a button for the rest."""
    if events.empty:
        st.caption(empty)
        return
    shown = events if st.session_state.get(key) else events.head(EVENTS)
    st.html(_events_html(shown, names))
    if len(shown) < len(events):
        st.button(f"Show {len(events) - len(shown)} More", key=f"{key}_more", on_click=lambda: st.session_state.update({key: True}))


def draw_headlines(tickers):
    """Headlines that name one of these companies."""
    if headlines := data.news_about(tickers, today.now(), HEADLINES, days=NEWS_DAYS):
        with blocks.block("pf_news", "In the News"):
            today.headline_items(headlines)
            today.credit_news()


def draw_news(positions, names):
    """What happened at the companies a visitor owns and what comes next."""
    tickers = [ticker for ticker in positions.index if ticker in set(data.load("stocks")["ticker"])]
    in_india = country_choice.current() is countries.INDIA
    found, day = pulse_view.events(news.AHEAD_DAYS), pulse_view.this_day()
    money = lambda value: countries.money(value, country_choice.current())
    events = news.past(found, tickers, day, money)
    flags = load_flags()[1]
    if flags is not None:
        moved = stock_changes.besides(flags, data.load("prices"), tickers, day).assign(way="", url="", topic="", amount="", size=0.0, button="Open")
        events = pd.concat([part for part in (events, moved) if len(part)] or [events]).sort_values("day", ascending=False, kind="stable", ignore_index=True)
    left, right = st.columns(2)
    with left, blocks.block("pf_past", "New in Your Holdings", "From the past month, newest first.", fill=True):
        _event_list(events, names, "portfolio_past", "Nothing new from your companies in the past month.")
        if in_india:
            st.caption("Company announcements aren't here, because India's stock exchanges charge for showing them.")
    with right, blocks.block("pf_coming", "Coming Up", "When your companies report their results" + ("." if in_india else " or pay a dividend."), fill=True):
        _event_list(news.coming(found, tickers, day), names, "portfolio_coming", "No date is known for your holdings yet.")
        st.caption("An expected day is a guess from past years.")
    if not in_india:
        draw_headlines(tickers)


def draw_dividends(paid, positions, names, dollars):
    with blocks.block("pf_dividends", "Your Yearly Dividends", fill=True):
        _draw_dividends(paid, positions, names, dollars)


def _draw_dividends(paid, positions, names, dollars):
    if paid.empty:
        st.caption("None of your holdings pays a dividend that we know of.")
        return
    total = paid["income"].sum()
    st.html(
        f'<p class="pf-said">About <b>{dollars(total)}</b> a year, or {dollars(total / 12)} a month on average. '
        f"That is {total / positions['value'].sum():.1%} of what your portfolio is worth, from {len(paid)} of your {len(positions)} holdings.</p>"
    )
    shown = pd.DataFrame({
        "Ticker": [countries.short(ticker) for ticker in paid.index], "Name": [health.short_name(names.get(ticker, "")) for ticker in paid.index],
        "A Year": paid["income"].to_numpy(), "Of the Price": paid["share"].to_numpy() * 100, "Of Your Cost": paid["onCost"].to_numpy() * 100,
    })
    if paid["onCost"].isna().all():
        shown = shown.drop(columns="Of Your Cost")
    number = st.column_config.NumberColumn
    whole = lambda value: dollars(round(value)).split(".")[0] if value >= 100 else dollars(value)
    tables.draw(
        shown.style.format({"A Year": whole}), hide_index=True, row_height=36, height=36 * (min(len(shown), 8) + 1) + 3, placeholder="", key="portfolio_dividends",
        under={"Ticker": "Name"}, first=PAYERS,
        column_config={
            "Ticker": st.column_config.TextColumn(width=countries.ticker_width(paid.index, 70)), "A Year": number(help="What your shares pay in a year at today's rate"),
            "Of the Price": number(format="%.1f%%", help="The yearly dividend divided by today's price"), "Of Your Cost": number(format="%.1f%%", help="The yearly dividend divided by what you paid"),
        },
    )
    st.caption("At today's rates and before tax. Companies can raise, cut or stop a dividend at any time.")


# ---------------------------------------------------------------- against an index

def _choices():
    return INDIAN_INDEXES if country_choice.current() is countries.INDIA else INDEXES


def chosen_index():
    """(ticker, name) of what the portfolio is compared with. The visitor's pick lasts as long as the visit."""
    choices = _choices()
    ticker = st.session_state.get(f"{country_choice.stored(INDEX)}_kept")
    ticker = ticker if ticker in choices else data.benchmark()
    return ticker, choices[ticker]


def index_with_dividends():
    """Whether the index that was picked has its dividends in its prices, as funds do."""
    return not (chosen_index()[0].startswith("^") or chosen_index()[0] == "NIFTYMIDCAP150.NS")


def draw_index_choice():
    key, kept = country_choice.stored(INDEX), f"{country_choice.stored(INDEX)}_kept"
    choices = _choices()
    st.session_state[key] = chosen_index()[0]
    with st.container(key="portfolio_index_pick"):
        # Kept apart from the box, which Streamlit forgets while another page is open
        st.selectbox("Compare With", list(choices), format_func=choices.get, key=key, on_change=lambda: st.session_state.update({kept: st.session_state[key]}))
