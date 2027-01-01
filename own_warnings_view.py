"""The alert on top of a visitor's own stocks: which of them gave a warning to the SEC in the past four months, and what usually followed.

fetch_warnings.py looks for new ones every trading evening, and visitor_tools/tools.js marks those that this browser hasn't shown before.
A company without a line here may not have been checked, so nothing is said about it.
"""

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import portfolio_health
import tool_data as data
import warning_odds as odds
import what_next_view

AMBER = {"light": ("#e0a100", "#ffe9ae"), "dark": ("#d9a520", "#4a3a10")}  # a bar and the back of a label, for what needs a look


def signs_of(tickers):
    """{ticker: the kinds of warning it gave}, for those that gave one."""
    given = data.load("warnings")
    return given[given["ticker"].isin(tickers)].groupby("ticker")["sign"].agg(set).to_dict()


def draw_style(c):
    bar, back = AMBER["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
.st-key-block_own_warnings {{border-top: 1px solid {back}; border-color: {back}; border-left: 4px solid {bar}; padding: .2rem 1.2rem;}}
.ow-line summary {{display: flex; align-items: center; gap: .3rem .8rem; min-height: 2.75rem; padding: .35rem 0; cursor: pointer; font-size: var(--text); line-height: 1.4; list-style: none;}} .ow-line summary::-webkit-details-marker {{display: none;}}
.ow-line summary b {{font-weight: 600;}} .ow-short {{display: none;}} .ow-line summary small {{display: block; color: {c['muted']}; font-size: var(--small);}} .ow-line summary u {{margin-left: auto; font-weight: 500; text-underline-offset: .2em; text-decoration-color: {c['edge']};}} .ow-line[open] summary {{border-bottom: 1px solid {c['line']};}}
.ow {{list-style: none; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.5;}}
.ow li {{margin: 0 !important; padding: .75rem 0 !important; border-top: 1px solid {c['line']};}}
.ow p {{margin: .2rem 0 0;}} .ow a {{color: {c['link']}; text-decoration: none;}} .ow a:hover {{text-decoration: underline;}}
.ow-top {{display: flex; flex-wrap: wrap; gap: .2rem .7rem; align-items: baseline;}}
.ow-sign {{border-radius: 6px; padding: 0 .5rem; font-weight: 500; background: {back};}}
.ow-new {{border-radius: 6px; padding: 0 .5rem; font-weight: 600; font-size: var(--small); background: {c['accent']}; color: {c['on_accent']};}}
.ow-top > a:last-child {{margin-left: auto; font-size: var(--small); text-decoration: underline; white-space: nowrap;}}
@media (max-width: 640px) {{.ow-top > a:last-child {{margin-left: 0; flex-basis: 100%;}}}}
.ow-note {{color: {c['muted']}; font-size: var(--small); margin: .4rem 0 0;}} .ow-note a {{color: {c['link']}; text-decoration: underline;}}
</style>""")


def _lines(tickers):
    """([(day filed, the line's HTML)], the companies that gave a warning, whether any of them is large), the newest first."""
    given = data.load("warnings")
    given = given[given["ticker"].isin(tickers)]  # the newest first
    names, write = data.load("stocks").set_index("ticker")["company"], lambda text: html.escape(str(text), quote=True)
    lines, warned, any_large = [], set(), False
    for ticker in dict.fromkeys(given["ticker"]):
        is_large, found = what_next_view.after_own(ticker)
        any_large |= is_large and bool(found)
        own = given[given["ticker"].eq(ticker)]
        for (name, day, after, url), (sign, filed) in zip(found, zip(own["sign"], own["filed"])):
            warned.add(ticker)
            lines.append((filed, (
                f'<li><div class="ow-top"><a href="stock?stock={quote(ticker)}" target="_self"><b>{write(countries.short(ticker))}</b> {write(portfolio_health.short_name(names.get(ticker, "")))}</a>'
                f'<span class="ow-new" data-warned="{write(f"{ticker}|{sign}|{filed}")}" data-filed="{write(filed)}" hidden>New</span><span class="ow-sign">{write(name)}</span>'
                f'<a href="{write(url)}" target="_blank" rel="noopener">Read the Filing, {day}</a></div><p>{after}</p></li>')))
    lines.sort(key=lambda line: line[0], reverse=True)
    return lines, list(dict.fromkeys(given["ticker"][given["ticker"].isin(warned)])), any_large


def _note(count, any_large):
    return (
        f'<p class="ow-note">It says what happened to others, not what {"this company" if count == 1 else "these companies"} will do. Not advice. {"Large means at least $5 billion of assets. " if any_large else ""}'
        '<a href="what-happens-next?part=companies" target="_self">Risk Monitor</a> shows how it was counted.</p>')


def draw(tickers, c, named=False):
    """The alert as one line that opens. It names the newest company, so nobody has to open it to know that a warning exists.
    named: the list above it already says which warning each company gave, so the line doesn't repeat one."""
    lines, warned, any_large = _lines(tickers)
    if not lines:
        return
    names, given = data.load("stocks").set_index("ticker")["company"], data.load("warnings")
    say = lambda ticker: html.escape(portfolio_health.short_name(names.get(ticker, countries.short(ticker))))
    newest = given[given["ticker"].isin(tickers)].sort_values("filed", ascending=False, kind="stable").iloc[0]
    what = f'<b>{say(newest.ticker)}</b> told the SEC: {html.escape(odds.SIGNS[newest.sign].name)}<span class="ow-day">, {portfolio_health.day_text(newest.filed)}</span><span class="ow-short">, {pd.Timestamp(newest.filed):%b} {pd.Timestamp(newest.filed).day}</span>' + (f" <small>and {len(lines) - 1} more</small>" if len(lines) > 1 else "")
    if named:
        first = [f"<b>{say(ticker)}</b>" for ticker in warned[:2]]
        others = f" and {len(warned) - 2} more" if len(warned) > 2 else ""
        what = f"{(', ' if others else ' and ').join(first)}{others} warned the SEC. What usually happened next?"
    fresh = f'<span class="ow-new" data-warned="{html.escape(f"{newest.ticker}|{newest.sign}|{newest.filed}", quote=True)}" data-filed="{html.escape(str(newest.filed), quote=True)}" hidden>New</span>'
    draw_style(c)
    with blocks.block("own_warnings"):
        st.html(
            f'<details class="ow-line"><summary><span>{what}</span>{fresh}<u>Details</u></summary>'
            f'<p class="ow-note">What the {"company" if len(warned) == 1 else "companies"} said in the past four months, and what happened to others after the same warning.</p>'
            f'<ul class="ow">{"".join(line for _, line in lines)}</ul>{_note(len(warned), any_large)}</details>')
