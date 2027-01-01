"""The newest picks of a strategy, and those a visitor follows on the Watchlist.

Which ones they follow is kept in their browser, and visitor_tools/follow.js shows it. strategy_update.py has the math.
"""

import html
from urllib.parse import quote

import streamlit as st

import backtest_engine as backtest
import backtest_view
import blocks
import countries
import country_choice
import market_board
import portfolio_health
import strategy_update
import tool_data as data
import visitor_tools
from settings import PRESETS, shown_name

FIRST = 3  # added and dropped stocks that a row names


def _write(text):
    return html.escape(str(text), quote=True)


def _signed(change):
    text = f"{abs(change):.1%}"
    return text if text == "0.0%" else f"{'+' if change > 0 else chr(0x2212)}{text}"


def _change(change, tag="b"):
    return f'<{tag} class="">–</{tag}>' if change != change else f'<{tag} class="{"up" if change >= 0 else "dn"}">{_signed(change)}</{tag}>'


def _names():
    names = data.load("stocks").set_index("ticker")["company"]
    return lambda ticker: portfolio_health.short_name(names[ticker]) if ticker in names.index else ticker


def newest(record, name):
    """The newest picks of a strategy, or None if it wasn't tested."""
    picks = record["holdings"].get(name) if record else None
    if not picks:
        return None
    last = tuple((one, tuple((day, tuple(days[day])) for day in sorted(days)[-2:])) for one, days in record["holdings"].items())
    return _measured(data.modified("prices"), data.modified("funds"), country_choice.current().code, last)[name]


@st.cache_data(show_spinner=False)
def _measured(modified, funds_modified, code, last):
    """{strategy: its newest picks}, all at once, as a browser gets this as one file."""
    country = countries.named(code)
    prices, market = data.load("prices", country), data.load("funds", country)[backtest.BENCHMARK]
    return {name: strategy_update.last_update(dict(days), prices, market) for name, days in last}


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
.followed .up {{color: {c["up"]};}} .followed .dn {{color: {down};}}
.followed {{list-style: none; margin: 0 !important; padding: 0 !important;}}
.followed a {{color: {c["link"]}; text-decoration: none;}} .followed a:hover {{text-decoration: underline;}}
.su-follow {{position: absolute; top: 1.2rem; right: 1.5rem; text-align: right;}}
.su-follow button {{font: inherit; font-weight: 500; cursor: pointer; border: 1px solid {c["accent"]}; border-radius: .6rem; background: {c["accent"]}; color: {c["on_accent"]}; padding: .5rem 1rem;}}
.su-follow button[aria-pressed="true"] {{background: {c["tint"]}; color: {c["accent"]};}}
.su-follow p {{margin: .3rem 0 0; font-size: var(--small);}} .su-follow a {{color: {c["muted"]};}}
:is(.su-follow, .followed) [hidden], .followed[data-any="false"] {{display: none !important;}}
:is(.st-key-block_followed, [data-testid="stLayoutWrapper"]:has(> .st-key-block_followed)):has(.followed[data-any="false"]) {{display: none;}}
.followed li {{display: grid; grid-template-columns: 11rem 4.6rem minmax(0, 1fr); gap: .3rem 1.1rem; align-items: baseline; margin: 0 !important; padding: .75rem 0 !important; border-top: 1px solid {c["line"]};}}
.followed a {{font-weight: 600;}} .followed .move {{font-weight: 600; font-variant-numeric: tabular-nums;}}
.followed p {{margin: 0;}} .followed small {{color: {c["muted"]}; font-size: var(--small);}}
.followed .new {{color: {c["accent"]}; font-weight: 600; margin-right: .4rem;}}
@media (max-width: 1000px) {{.su-follow {{position: static; text-align: left; margin: .8rem 0 .4rem;}}}}
@media (max-width: 640px) {{
  .followed li {{grid-template-columns: minmax(0, 1fr) auto;}} .followed p {{grid-column: 1 / -1;}}
}}
</style>""")


def _listed(tickers, company):
    names = [company(ticker) for ticker in tickers]
    names = names if len(names) <= FIRST + 1 else [*names[:FIRST], f"{len(names) - FIRST} more"]
    return _write(f"{', '.join(names[:-1])} and {names[-1]}" if len(names) > 1 else names[0])


def draw_followed():
    """On the Watchlist: a row for every strategy, of which the browser shows the followed ones, and nothing at all without any."""
    if not country_choice.current().tested_strategies:
        return
    try:
        record = backtest_view.load_results()
    except FileNotFoundError:
        return
    company, rows, until = _names(), "", None
    for name in PRESETS:
        if (update := newest(record, name)) is None:
            continue
        until, known = update.until, update.change == update.change
        words = " ".join(f"{lead} {_listed(part.index, company)}." for lead, part in (("Added", update.added), ("Dropped", update.dropped)) if len(part)) or "Kept the same stocks."
        rows += (
            f'<li hidden data-name="{_write(name)}" data-day="{update.day:%Y-%m-%d}"><a href="strategies?pick={quote(name)}" target="_self">{_write(shown_name(name))}</a>{_change(update.change, "span").replace("class=" + chr(34), "class=" + chr(34) + "move ")}'
            f'<p><span class="new" hidden>New Picks</span>{words} <small>{update.day:%B} {update.day.day}.{f" The S&amp;P 500: {_signed(update.market)}" if known else ""}</small></p></li>')
    if rows:
        with blocks.block("followed", "Strategies You Follow", f"Each one's return since its last picks, through {until:%B} {until.day}, and what it changed then."):
            st.html(f'<ul class="followed" data-any="false">{rows}</ul>')
        visitor_tools.draw_follow_script()
