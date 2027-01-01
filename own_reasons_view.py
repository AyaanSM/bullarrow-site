"""Are My Reasons Still True?, a view of the Portfolio page: why the visitor bought each stock, and whether the yearly reports still say so.

Only drawing and saving happen here. The rules are in own_reasons.py. The reasons are kept in the visitor's browser under SAVED, apart from
the purchases, as one company has one reason in every portfolio.
"""

import html
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import browser_store
import home_stories
import own_reasons as reasons
import portfolio_book as book
import tool_data as data

SAVED = "reasons"
OPEN, CHANGING, PICKED, REMOVED = "reason_open", "reason_changing", "reason_picked", "reason_removed"  # which company is open, whether its reason is being chosen, the one that is marked, and what was just removed
EXAMPLES = {"TSLA": "growth", "KO": "profit", "NVDA": "growth", "MSFT": "margin", "COST": "profit"}  # what the page shows with its example portfolio
TAGS = {reasons.TRUE: "yes", reasons.ONCE: "weak", reasons.WEAKER: "weak", reasons.NO: "no", reasons.NEVER: "own"}
CANT, OWN_WORDS = "Can't Check", "Not Checked"
BARS = {reasons.GROWTH: "Sales Growth Each Year", reasons.PROFIT: "Profit or Loss Each Year", reasons.MARGIN: "Operating Profit from Each $100 of Sales"}
LOST = {reasons.GROWTH: "fell below 10% growth", reasons.PROFIT: "had their first loss after five good years", reasons.MARGIN: "fell below $15 of each $100"}
STAYED = {reasons.GROWTH: "whose growth fell below 10% and was not back at 20% a year later", reasons.PROFIT: "that had a loss after five good years and no profit a year later", reasons.MARGIN: "that fell below $15 of each $100 and were not back at $20 a year later"}  # and the same a year on
BACK = {reasons.GROWTH: ("Grew 20% or more again", "Did not"), reasons.PROFIT: ("A profit again", "No profit yet"), reasons.MARGIN: ("$20 or more again", "Not back at $20")}
IN_LIST = {reasons.GROWTH: "Grows fast: 20%+", reasons.PROFIT: "Always makes a profit", reasons.MARGIN: "High margins: $20+"}
FELL = {reasons.GROWTH: ("Always grew 10% or more", "Grew under 10% at least once", "Under 10% growth"), reasons.PROFIT: ("Never had a loss", "Had a loss at least once", "A year of loss"),
        reasons.MARGIN: ("Always made $15 or more", "Fell below $15 at least once", "Under $15 of $100")}  # what it means that a reason stopped being true
GOOD_TO_KNOW = {
    reasons.GROWTH: "of 100 fast growers, {} grew by less than 10% in at least one of the next three years.",
    reasons.PROFIT: "of 100 companies with five good years, {} had a loss in at least one of the next three.",
    reasons.MARGIN: "of 100 companies with margins this high, {} fell below $15 in at least one of the next three years.",
}
_e = html.escape


def draw_style(c):
    dark = c["surface"] != "#ffffff"
    st.html(f"""<style>
.st-key-rs_page .block-note {{margin-bottom: 0;}}
.st-key-rs_list, .st-key-rs_open, .st-key-rs_picked, .st-key-rs_choose {{gap: 0;}} .st-key-rs_choose [data-testid="stTextArea"] {{margin-top: .7rem;}}
.st-key-rs_page [class*="st-key-pickline_"] {{border: 0; border-top: 1px solid {c["line"]}; border-radius: 0; box-shadow: none; background: none; padding: .75rem .6rem; min-height: 44px;}}
.st-key-rs_page [class*="st-key-pickline_"]:hover {{background: {c["stripe"]};}}
.rs-tag {{display: inline-block; border-radius: 6px; padding: .1rem .55rem; font-size: var(--table); font-weight: 600; white-space: nowrap; background: {c["panel"]}; color: {c["muted"]};}}
.rs-tag.add {{background: none; box-shadow: inset 0 0 0 1px {c["edge"]}; color: {c["ink"]};}} .rs-tag.own {{background: none; padding: 0;}}
.rs-tag.yes {{background: {c["tag_up"]}; color: {c["on_tag"]};}} .rs-tag.no {{background: {c["tag_down"]}; color: {c["on_tag"]};}} .rs-tag.weak {{background: {c["watch_mark"]}; color: black;}}
.st-key-rs_list .pick .result {{display: contents;}} .st-key-rs_list .pick .rs-tag {{grid-area: 1 / 3 / 2 / 4; justify-self: end;}} .st-key-rs_list .pick .short {{grid-column: 2 / 4;}}
.st-key-rs_list .pick .result small {{grid-column: 2 / 4; margin: 0; color: {c["ink"]}; font-size: var(--table);}} .st-key-rs_list .pick.with-picture > :first-child {{grid-row: 1 / 4; align-self: start;}}
.st-key-rs_list .pick {{padding-right: 1.4rem; position: relative;}} .st-key-rs_list .pick:has(.add) {{padding-right: 0;}} .st-key-rs_list .pick:has(.add)::after {{display: none;}} .st-key-rs_list .pick::after {{content: ""; position: absolute; right: .3rem; top: .45rem; width: .45rem; height: .45rem; border: solid {c["soft"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(-45deg);}}
.st-key-rs_choose .pick {{padding-left: 2rem;}} .st-key-rs_choose .pick::before {{content: ""; position: absolute; left: .7rem; top: .85rem; width: 1.15rem; height: 1.15rem; box-sizing: border-box; border: 1.5px solid {c["edge"]}; border-radius: 50%;}}
.st-key-rs_choose [class*="st-key-pickline_open"] .pick::before {{border: .36rem solid {c["accent"]};}} .rs-rule {{color: {c["muted"]}; margin-top: .6rem !important; font-size: var(--table);}}
.rs-logo {{position: relative; display: flex !important; align-items: center; justify-content: center; flex: none; width: 38px; height: 38px; border-radius: 8px; background: {c["line"]}; color: {c["ink"]}; font-weight: 600;}} .rs-logo .logo {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; border-radius: 8px;}}
.rs-more {{margin: 1.3rem 0 .4rem; font-weight: 600; font-size: var(--text);}}
.rs-head {{display: grid; grid-template-columns: 38px minmax(0, 1fr) auto; gap: 0 .75rem; align-items: center;}} .rs-head .rs-logo {{grid-row: 1 / 3; align-self: start;}} .rs-head h2 {{margin: 0; padding: 0; font-size: var(--block-title); line-height: 1.3; font-weight: 600;}} .rs-head h2 a {{color: inherit; text-decoration: none;}} .rs-head h2 a:hover {{text-decoration: underline;}}
.rs-head small {{grid-column: 2 / 4; color: {c["muted"]}; font-size: var(--table);}} .rs-asks h2 {{grid-column: 2 / 4;}} .rs-text .rs-first {{font-weight: 600; font-size: var(--block-title); line-height: 1.4; margin-bottom: .5rem;}} .rs-rest {{margin-top: .9rem !important;}} 
.rs-fold {{border-top: 1px solid {c["line"]};}} .rs-not + .rs-fold {{margin-top: 1rem;}} .rs-fold p {{font-size: var(--table); color: {c["muted"]}; margin: 0 0 1rem !important;}} .rs-fold ul {{list-style: none; margin: .3rem 0 .9rem; padding: 0; display: grid; gap: .5rem;}} .rs-fold li {{display: grid; grid-template-columns: 9.6rem 1fr; gap: .2rem .7rem; margin: 0; align-items: start; font-size: var(--table);}} .rs-fold li .rs-tag {{justify-self: start;}} .rs-fold table {{margin-bottom: 1rem;}} .rs-fold summary {{display: flex; align-items: center; min-height: 44px; cursor: pointer; font-weight: 600; justify-content: space-between; list-style: none;}} .rs-fold summary::-webkit-details-marker {{display: none;}} .rs-fold summary::after {{content: ""; width: .45rem; height: .45rem; margin-right: .3rem; border: solid {c["soft"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} .rs-fold[open] summary::after {{transform: rotate(-135deg);}} .rs-numbers table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}}
.rs-numbers :is(th, td) {{padding: .4rem 0; border: 0; border-top: 1px solid {c["line"]}; text-align: right; font-weight: 400;}} .rs-numbers :is(th, td):first-child {{text-align: left;}} .rs-numbers :is(th, td) + :is(th, td) {{padding-left: .8rem;}} .rs-numbers thead th {{vertical-align: bottom;}} .rs-numbers thead th {{color: {c["muted"]};}}
.st-key-block_reasons .block-note :is(b, small, em) {{display: block; font-style: normal;}} .st-key-block_reasons .block-note b {{color: {c["ink"]}; font-weight: 600;}} .st-key-block_reasons .block-note small {{font-size: var(--table); margin-top: .15rem;}}
.st-key-block_reasons .block-note em {{width: fit-content; background: {c["panel"]}; border-radius: 6px; padding: .1rem .55rem; margin: .5rem 0; font-size: var(--table);}} .st-key-rs_start {{margin: .4rem 0 1rem;}} .st-key-rs_undo {{align-items: center; margin-bottom: .6rem;}} 
.rs-mini {{grid-area: 2 / 3 / 4 / 4; justify-self: end; align-self: start; margin-top: .45rem; width: 5rem; text-align: center;}} .rs-mini > span {{position: relative; display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 2px; height: 1.8rem;}} .rs-mini em {{display: block; font-style: normal; font-size: var(--small); color: {c["muted"]}; line-height: 1.4;}}
.st-key-rs_list .pick:has(.rs-mini) {{grid-template-rows: auto auto 1fr;}} .st-key-rs_list .pick:has(.rs-mini) :is(b, small, .short) {{align-self: start;}}
.rs-mini s {{position: absolute; left: 0; right: 0; height: 1px; background: {c["edge"]};}} .rs-mini i {{position: relative;}} .rs-mini u {{position: absolute; left: 0; right: 0; min-height: 3px; background: {c["tag_up"]};}} .rs-mini .weak u {{background: {c["watch_mark"]};}} .rs-mini .bad u {{background: {c["tag_down"]};}}
.st-key-rs_list .pick .short {{grid-row: 2;}} .st-key-rs_list .pick:has(.rs-mini) .short {{grid-column: 2 / 3;}} .st-key-rs_list .pick:has(.rs-mini) .short {{white-space: nowrap; min-width: 0;}} .st-key-rs_list .pick:has(.rs-mini) small {{grid-area: 3 / 2 / 4 / 3;}} .rs-last span small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .st-key-rs_page .rs-last i {{background: {c["line"]};}}
.st-key-rs_list .pick:has(.add) .rs-tag {{grid-row: 1 / 3; align-self: center;}} .st-key-rs_list .pick.with-picture:has(.add) > :first-child {{grid-row: 1 / 3;}} .rs-last .rs-fold {{margin-top: .9rem;}}
.st-key-rs_choose {{margin-top: .9rem;}} .rs-text {{font-size: var(--text); line-height: 1.5; margin: .9rem 0 0;}} .rs-text h3 {{font-size: var(--text); font-weight: 600; margin: 1.3rem 0 .3rem; padding: 0;}} .rs-text p {{margin: 0;}}
.rs-bars {{display: grid; grid-auto-columns: 1fr; grid-auto-flow: column; position: relative; height: 11rem; margin: 1.9rem 0; padding: 0; font-size: var(--table); font-variant-numeric: tabular-nums;}}
.rs-bars > div {{position: relative;}} .rs-bars i {{position: absolute; left: 18%; right: 18%; min-height: 2px; background: {c["tag_up"]};}} .rs-bars b, .rs-bars small {{position: absolute; left: -10%; right: -10%; text-align: center; font-weight: 600; line-height: 1.3;}}
.rs-bars small {{bottom: -1.7rem; font-weight: 400; font-size: var(--table); color: {c["muted"]};}} .rs-bars .weak i {{background: {c["watch_mark"]};}} .rs-bars .bad i {{background: {c["tag_down"]};}} .rs-bars .bad b {{color: {c["tag_down"] if not dark else "#ff8f8f"};}}
.rs-bars + h3 {{margin-top: 3.2rem;}} .rs-bars + .rs-from {{margin-top: 2.6rem !important;}}
.rs-bars u {{position: absolute; left: 0; right: 0; height: 0; border-top: 1px solid {c["edge"]};}} .rs-key {{display: flex; flex-wrap: wrap; gap: .1rem .8rem; margin-top: 2.3rem !important; font-size: var(--table); color: {c["muted"]};}} .rs-key i {{display: inline-block; width: .7rem; height: .7rem; margin-right: .4rem; background: {c["tag_up"]};}} .rs-key .weak i {{background: {c["watch_mark"]};}} .rs-key .bad i {{background: {c["tag_down"]};}}
.rs-steps {{list-style: none; margin: 0; padding: 0; font-size: var(--table);}} .rs-steps li {{display: grid; grid-template-columns: 1fr 1fr; gap: .8rem; margin: 0; padding: .45rem 0; border-top: 1px solid {c["line"]};}} .rs-steps span {{color: {c["muted"]};}} .rs-steps b {{font-weight: 600;}} .rs-first, .rs-text p {{text-wrap: pretty;}} .rs-under {{color: {c["muted"]}; font-size: var(--table);}}
.rs-split {{display: flex; margin: .55rem 0 0; height: 2rem; line-height: 2rem; font-size: var(--table);}} .rs-split b {{padding-left: .6rem; box-sizing: border-box; font-weight: 600;}}
.rs-means {{display: flex; flex-wrap: wrap; gap: .15rem 1.1rem; margin-top: .45rem !important; font-size: var(--table); color: {c["muted"]};}} .rs-means i {{display: inline-block; width: .7rem; height: .7rem; margin-right: .4rem; border: 1px solid {c["edge"]}; box-sizing: border-box;}}
.rs-split b, .rs-means span:nth-child(2) i {{background: {c["bars"]}; color: {c["ink"]};}} .rs-split b:nth-child(2) {{box-shadow: inset 0 0 0 1px {c["soft"]};}} .rs-split b:first-child, .rs-means span:first-child i {{background: {c["mark"]}; color: {c["surface"]};}} .rs-split b:nth-child(3), .rs-means span:nth-child(3) i {{background: {c["panel"]}; box-shadow: inset 0 0 0 1px {c["soft"]};}}
.rs-not {{margin-top: .7rem !important; font-size: var(--table); color: {c["muted"]};}} .st-key-rs_actions {{margin-top: 1rem;}} .rs-from {{margin-top: .7rem !important; color: {c["muted"]}; font-size: var(--table);}} .rs-from a {{color: inherit; text-decoration: underline;}}
.rs-last > div {{display: grid; grid-template-columns: minmax(0, 15rem) 1fr 4.6rem; gap: .8rem; align-items: center; margin-top: .6rem; font-size: var(--table);}} .rs-last i {{display: block; height: 1rem; background: {c["panel"]};}} .rs-last i u {{display: block; height: 100%; background: {c["mark"]};}} .rs-last b {{text-align: right;}}
.st-key-rs_choose [class*="st-key-pickline_open"] {{background: {c["tint"]}; border: 1px solid {c["accent"]}; border-radius: 10px;}}
.st-key-rs_choose .pick, .st-key-rs_choose .pick.with-picture {{grid-template-columns: minmax(0, 1fr);}} .st-key-rs_choose .pick .result {{grid-area: 3 / 1 / 4 / 2; text-align: left; font-size: var(--table); font-weight: 600; color: {c["muted"]};}}
.st-key-rs_choose [class*="st-key-pickline_"]:has(button:disabled) .pick {{opacity: .6;}}
.st-key-rs_save {{margin-top: 1rem;}} .st-key-rs_list [data-testid="stCaptionContainer"] {{margin-top: .7rem;}}
.st-key-rs_page .stButton button {{min-height: 44px;}} .st-key-rs_cancel {{align-items: center;}} .st-key-rs_back {{margin: -.7rem 0 .4rem;}} .st-key-rs_picked .stButton + *, .st-key-rs_picked [data-testid="stCaptionContainer"] {{margin-top: .6rem;}} .rs-tag.add {{padding: .35rem .6rem;}} .st-key-rs_save button:disabled {{background: {c["panel"]} !important; color: {c["muted"]} !important; border-color: {c["line"]} !important; opacity: 1 !important;}} .st-key-rs_often {{margin-top: 1.4rem; border-top: 1px solid {c["line"]};}}
@media (min-width: 1001px) {{
  .st-key-rs_sides {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 27rem); gap: 0 2rem; align-items: start;}} .st-key-rs_sides > * {{width: 100% !important;}} .st-key-rs_sides {{grid-template-rows: auto 1fr;}} .st-key-rs_sides > :is(.st-key-rs_picked, .st-key-rs_open, :has(> :is(.st-key-rs_picked, .st-key-rs_open))) {{grid-area: 1 / 2 / 3 / 3;}} .st-key-rs_sides > :is(.st-key-rs_often, :has(> .st-key-rs_often)) {{grid-area: 2 / 1 / 3 / 2;}}
  .st-key-rs_page [class*="st-key-pickline_open"] {{background: {c["tint"]};}} .st-key-rs_back {{display: none;}} [data-testid="stElementContainer"]:has(> .st-key-rs_back), [data-testid="stLayoutWrapper"]:has(> .st-key-rs_back) {{display: none;}}
  .st-key-rs_sides :is(.st-key-rs_picked, .st-key-rs_open) {{border: 1px solid {c["line"]}; border-radius: 14px; padding: 1.2rem; position: sticky; top: calc(var(--bar) + 1rem);}}
  .st-key-rs_list .pick::after {{top: calc(50% - .3rem);}} .st-key-rs_list .pick:has(.add) {{padding-right: 1.4rem;}} .st-key-block_reasons {{position: relative;}} .st-key-rs_start {{position: absolute; right: 1.4rem; top: 1rem; margin: 0; width: auto !important; z-index: 1;}} .st-key-rs_start .stButton, .st-key-rs_start button {{width: auto;}} .st-key-block_reasons .block-note {{margin-bottom: 1rem;}}
  .st-key-rs_list [class*="st-key-pickline_open"] {{box-shadow: inset 3px 0 0 {c["accent"]};}}
  .st-key-rs_list .pick.with-picture {{grid-template-columns: auto 1fr 8rem 8rem;}} .st-key-rs_list .pick .rs-tag {{grid-area: 1 / 4 / 4 / 5; justify-self: stretch; text-align: center; align-self: center;}} .st-key-rs_list .pick .rs-tag.own {{text-align: right;}} .st-key-rs_list .pick .short {{grid-column: 2 / 4;}}
  .rs-mini {{grid-area: 1 / 3 / 4 / 4; align-self: center; margin-top: 0; width: 8rem;}}
}}
@media (max-width: 1000px) {{
  .st-key-rs_page:has(.st-key-rs_picked) .st-key-rs_list, .st-key-rs_page:has(.st-key-rs_picked) [data-testid="stLayoutWrapper"]:has(> .st-key-rs_list), .st-key-block_reasons:has(.st-key-rs_picked) > [data-testid="stElementContainer"]:has(.block-head), .st-key-rs_open, [data-testid="stLayoutWrapper"]:has(> .st-key-rs_open), .st-key-rs_page:has(.st-key-rs_picked) .st-key-rs_often, .st-key-rs_page:has(.st-key-rs_picked) [data-testid="stLayoutWrapper"]:has(> .st-key-rs_often) {{display: none;}}
  .st-key-rs_cancel, [data-testid="stLayoutWrapper"]:has(> .st-key-rs_cancel) {{display: none;}}
  .st-key-rs_picked {{scroll-margin-top: calc(var(--bar) + 1rem);}}
}}
@media (max-width: 640px) {{
  .rs-fold li {{grid-template-columns: 1fr;}} .rs-fold ul {{gap: .8rem;}}
  .st-key-rs_page [class*="st-key-pickline_"] {{padding: .7rem 0;}} .st-key-rs_choose [class*="st-key-pickline_"] {{padding: .7rem .6rem;}}
  .rs-last > div {{grid-template-columns: minmax(0, 1fr) auto; gap: .25rem .8rem;}} .rs-last i {{grid-area: 2 / 1 / 3 / 3;}}
}}
</style>""")


# ---------------------------------------------------------------- what is kept

def load():
    return reasons.clean(browser_store.read(SAVED, {}))


def _open(ticker, changing=False):
    st.session_state.update({OPEN: ticker, CHANGING: changing})
    st.session_state.pop(REMOVED, None)
    st.session_state.pop(PICKED, None)
    st.session_state.pop("reason_said", None)


def _close():
    for name in (OPEN, CHANGING, PICKED):
        st.session_state.pop(name, None)


def _pick(why):
    st.session_state[PICKED] = why


def _save(ticker, why):
    said = st.session_state.get("reason_said", "") if why == reasons.OTHER else ""
    kept = {**load_saved(), ticker: {"why": why, "said": said, "on": f"{pd.Timestamp(data._today()):%Y-%m-%d}"}}
    if ticker in (kept := reasons.clean(kept)):
        browser_store.write(SAVED, kept)
        _open(ticker)


def _remove(ticker):
    kept = load_saved()
    gone = kept.pop(ticker, None)
    browser_store.write(SAVED, kept)
    _close()
    st.session_state[REMOVED] = ticker, gone


def _undo():
    ticker, one = st.session_state.pop(REMOVED)
    browser_store.write(SAVED, {**load_saved(), ticker: one})


def load_saved():
    """As load(), in a callback, where nothing may be drawn."""
    return reasons.clean(st.session_state.get(f"browser_{SAVED}", {}).get("value") or {})


# ---------------------------------------------------------------- the parts

def _tag(state):
    return f'<span class="rs-tag {TAGS.get(state, "own")}">{_e(state)}</span>'


def _day(day, month="%B"):
    """January 5, 2026. The browser's Python can't leave out the zero of 05 by itself."""
    day = pd.Timestamp(day)
    return f"{day:{month}} {day.day}, {day.year}"


def _logo(ticker):
    return f'<span class="rs-logo" data-logo="{_e(ticker, quote=True)}">{_e(ticker[0])}</span>'


def _brief(check, why):
    """The newest figure for the list, which has little room: "Sales grew 65%". The years stand below its small chart, and a loss can be of an older one."""
    late = check.end - pd.Timedelta(days=7)
    if why == reasons.PROFIT:
        return re.sub(r" in the year to \w+ \d{4}", f" to {late:%b} {late.year}", check.now)
    return re.sub(r" in (\d{4}|the year to \w+ \d{4})", "", check.now).split(", under ")[0].replace(" from each $100", " profit per $100 of sales")


def _summary(states, others=0, example=False):
    """The answer of the page in one sentence. others is how many reasons nobody can check."""
    if not states:
        return "Write down why you bought a stock. With each new yearly report, we check whether it is still true."
    count, more = len(states), ""
    words = {reasons.NO: "no longer true", reasons.NEVER: "not true", reasons.WEAKER: "weaker", reasons.ONCE: "true for one year only", reasons.TRUE: "still true"}
    found = [(states.count(state), said) for state, said in words.items() if state in states]
    be = lambda number: "is" if number == 1 else "are"
    whose = f"these {count} reasons" if example else f"the {count} reasons we can check" if others else f"your {count} reasons"
    if count == 1:
        text = f"{'The one reason we can check' if others else 'Your reason'} is {found[0][1]}."
    elif len(found) == 1:
        text = f"All {whose.removeprefix('these ').removeprefix('the ')} are {found[0][1]}." if example or others else f"All {count} of your reasons are {found[0][1]}."
    else:
        first, *rest = found
        rest = [f"{number} {be(number)} {said}" for number, said in rest]
        text = f"{first[0]} of {whose} {be(first[0])} {first[1]}, " + (" and ".join([", ".join(rest[:-1]), rest[-1]]) if len(rest) > 1 else rest[0]) + "."
    return f"{'<small>Pick why you bought a stock. We check it with the company\'s yearly reports.</small><em>Example with made-up reasons</em>' if example else ''}<b>{text}</b>{more}"


def _bars(check, why):
    """The years as bars from one line, in the colors of the labels, and below them what the colors mean."""
    values, edge = [value for _, value in check.bars if value is not None], reasons.REASONS[why]
    top, low = max([*values, 0]), min([*values, 0])
    low -= .16 * (top - low) * (low < 0)  # room for a number below its bar
    size = top - low or 1
    place = lambda value: (value - low) / size * 100
    out, kinds = [], []
    for year, value in check.bars:
        if value is None:
            out.append(f'<div><small>{year}</small><b style="bottom: {place(0):.1f}%">–</b></div>')
            continue
        kinds.append(_kind(value, why))
        if why == reasons.GROWTH:
            text = f"{'−' if value < 0 else ''}{reasons.percent(value, .1, .2)}"
        elif why == reasons.MARGIN:
            text = f"{'−' if value < 0 else ''}{reasons.of_100(abs(value), .15, .2)}"
        else:
            text = _short(value)
        start, end = sorted((place(0), place(value)))
        out.append(f'<div class="{kinds[-1]}"><i style="bottom: {start:.1f}%; height: {end - start:.1f}%"></i><b style="{f'top: calc({100 - start:.1f}% + .1rem)' if value < 0 else f'bottom: calc({end:.1f}% + .15rem)'}">{text}</b><small>{year}</small></div>')
    key = "".join(f'<span class="{kind}"><i></i>{words}</span>' for kind, words in zip(("yes", "weak", "bad"), edge.key))
    return f'<div class="rs-bars">{"".join(out)}<u style="bottom: {place(0):.1f}%"></u></div>' + (f'<p class="rs-key">{key}</p>' if key else "")


def _kind(value, why):
    edge = reasons.REASONS[why]
    return "bad" if (value <= 0 if why == reasons.PROFIT else value < edge.slow) else "weak" if value < edge.fast else "yes"


def _short(millions):
    sign, size = "−" if millions < 0 else "", abs(millions)
    for step, letter in ((1e6, "T"), (1e3, "B")):
        if size >= .9995 * step:
            return f"{sign}${size / step:,.0f}{letter}" if size / step >= 99.95 else f"{sign}${size / step:,.1f}{letter}"
    return f"{sign}${size:,.0f}M" if size >= .5 else f"{sign}$0M"


def _split(parts):
    """100 companies as one bar, and below it what each part means. A part too thin for its number has it there."""
    parts = [(size, name) for size, name in parts if size]
    bar = "".join(f'<b style="width: {size}%">{size if size >= 10 else ""}</b>' for size, _ in parts)
    return f'<div class="rs-split">{bar}</div><p class="rs-means">' + "".join(f'<span><i></i>{_e(name)}{f": {size}" if size < 10 else ""}</span>' for size, name in parts) + "</p>"


def _what_followed(check, why):
    """What happened at other companies, and how many there were."""
    kind, found = reasons.followed(check, why) or (None, None)
    if not kind:
        return "", None
    if kind == "lasts":
        return ("<h3>What Happened to Other Companies</h3><p>Of 100 US companies for which this was true, over the next three years:</p>"
                + _split([(found.held, FELL[why][0]), (found.broke, FELL[why][1]), (found.gone, "No reports")])), found.count
    if kind == "weaker":
        broke, high, low = reasons.BROKE_AFTER[why], *(("20%", "10%") if why == reasons.GROWTH else ("$20", "$15"))
        words, parts = f"slipped below {high} like this, within three years", [(found.back, f"Back at {high} or more"), (broke, f"Fell below {low} first"), (100 - found.back - broke, "Neither")]
    else:
        words = f"{LOST[why]}, within three more years" if kind == "broke" else f"{STAYED[why]}, within two more years"
        parts = [(found.back, BACK[why][0]), (100 - found.back, BACK[why][1])]
    return f"<h3>What Happened to Other Companies</h3><p>Of 100 US companies {'' if kind == 'broken' else 'that '}{words}:</p>" + _split(parts), found.count


def _cant(kind):
    return {"fund": "This is a fund, and our checks are for single companies.", "money": "We can't check banks, insurers and real estate companies, as their reports show sales and costs in another way.",
            None: "We have no yearly reports to the SEC that tell. Most foreign companies and very new ones are missing."}[kind]


def _numbers(check, rows, why):
    """The figures behind the bars, to check them with the reports."""
    rows = reasons.with_shares(rows).tail(reasons.SHOWN)
    money = lambda value: "–" if pd.isna(value) else f"{'−' if value < 0 else ''}{abs(value):,.0f}"
    change = lambda value: "–" if pd.isna(value) else f"{'+' if value > 0 else '−' if value < 0 else ''}{reasons.percent(value, .1, .2)}"
    kept = lambda value: "–" if pd.isna(value) else f"{'−' if value < 0 else ''}${abs(value) * 100:.2f}"
    names, cells = {
        reasons.GROWTH: (("Sales", "Change"), lambda row: (money(row.sales), change(row.growth))),
        reasons.PROFIT: (("Sales", "Profit"), lambda row: (money(row.sales), money(row.net))),
        reasons.MARGIN: (("Sales", "Operating Profit", "Per $100"), lambda row: (money(row.sales), money(row.operating), kept(row.margin))),
    }[why]
    ends = [end - pd.Timedelta(days=7) for end in rows["end"]]
    same = len({end.month for end in ends}) == 1  # then the head has the month
    lines = "".join(f"<tr><th scope=\"row\">{end.year if same else f'{end:%b} {end.year}'}</th>{''.join(f'<td>{cell}</td>' for cell in cells(row))}</tr>" for end, row in reversed(list(zip(ends, rows.itertuples()))))
    head = "Year" if same and ends[0].month == 12 else f"Year to {ends[0]:%b}" if same else "Year to"
    return f'<details class="rs-fold rs-numbers"><summary>See the Numbers</summary><p>Dollars in millions</p><table><thead><tr><th scope="col">{head}</th>{"".join(f"<th scope=col>{name}</th>" for name in names)}</tr></thead><tbody>{lines}</tbody></table></details>'


def _rules(why, count, check):
    """What each label means for this reason, and how other companies were counted, behind a line to open."""
    marks = {reasons.TRUE: "yes", reasons.ONCE: "weak", reasons.WEAKER: "weak", reasons.NO: "no"}
    lines = "".join(f'<li><span class="rs-tag {marks[state]}">{state}</span><span>{_e(rule)}</span></li>' for state, rule in reasons.REASONS[why].steps)
    ours = "" if why == reasons.PROFIT else f"<p>We chose {reasons.REASONS[why].key[0].split()[0]} as the line. It isn't an official standard.</p>"
    left = "" if check.state == reasons.TRUE else " Companies without reports for all these years are left out."
    others = f"<p>Other companies: {count:,} cases in SEC filings, starting in 2010 to 2022 and followed to 2025.{left}</p>" if count else ""
    return f'<details class="rs-fold"><summary>How We Decide</summary><ul>{lines}</ul>{ours}{others}</details>'


def _draw_company(ticker, name, one, check, rows, kind, example):
    why = one["why"]
    state = OWN_WORDS if why == reasons.OTHER else check.state if check else CANT
    about = one["said"] if why == reasons.OTHER else reasons.REASONS[why].name + (f": {reasons.REASONS[why].rule[0].lower()}{reasons.REASONS[why].rule[1:]}" if check else "")
    saved = f"Saved {_day(one['on'], '%b')}" if one.get("on") else ""
    link = f'<a href="stock?stock={quote(ticker)}" target="_self" data-plain>{_e(name)}</a>'
    st.html(f'<div class="rs-head">{_logo(ticker)}<h2>{link}</h2>{_tag(state)}<small>{_e(about)}</small></div>')
    if why == reasons.OTHER or not check:
        words = "We keep this reason for you, but we can't check it." if why == reasons.OTHER else _cant(kind)
        st.html(f'<div class="rs-text"><p>{words}{f" {saved}." if saved else ""}</p></div>')
    else:
        (followed, count), address, day = _what_followed(check, why), rows["url"].dropna(), rows["filed"].dropna()
        report = f'<a href="{_e(address.iloc[-1], quote=True)}" target="_blank" rel="noopener">newest yearly report to the SEC</a>' if len(address) else "newest yearly report to the SEC"
        first, _, rest = check.said.partition(". ")
        if why != reasons.PROFIT:  # the year before belongs to the answer
            before, _, rest = rest.partition(". ")
            first = f"{first}. {before}"
        first = first.removesuffix(".") + "."
        sell = '<p class="rs-rule">This is not a sign to sell. Is it still why you own it?</p>' if state in (reasons.NO, reasons.WEAKER) else ""
        steps = reasons.since_saved(rows, why, one.get("on"))
        story = f'<h3>Since You Saved It on {_day(one["on"], "%b")}</h3><ul class="rs-steps">{"".join(f"<li><span>{_e(name)}</span><b>{_e(said)}</b></li>" for name, said in steps)}</ul>' if steps else f'<p class="rs-rule">{saved}.</p>' if saved else ""
        late = check.end - pd.Timedelta(days=7)
        filed = f", filed {_day(day.iloc[-1], '%b')}" if len(day) else ""
        coming = day.max() + pd.Timedelta(days=365) if len(day) else pd.NaT
        source = f"From {_e(name)}'s {report}{filed}." + (f" The next should come around {coming:%B %Y}." if pd.notna(coming) and coming > pd.Timestamp(data._today()) else "")
        under = ("Before interest and taxes. " if why == reasons.MARGIN else "") + ("" if late.month == 12 else f"Each year ends in {late:%B}.")
        doubt = f'<p class="rs-not">This can\'t tell you what {_e(name)} or its shares will do. Counted in {count:,} cases since 2010{'' if state == reasons.TRUE else ', without companies that stopped reporting'}.</p>' if followed else ""
        small = f"<p class=\"rs-not\">Our counts of other companies start at $100 million of sales, so they don't fit {_e(name)}.</p>" if check.small else ""
        st.html(f'<div class="rs-text"><p class="rs-first">{_e(first)}</p>{f"<p>{_e(rest)}</p>" if rest else ""}{sell}<h3>{BARS[why]}</h3>{f"<p class=rs-under>{under}</p>" if under else ""}{_bars(check, why)}'
                f'<p class="rs-from">{source}</p>{story}{followed}{doubt}{small}{_rules(why, count, check)}{_numbers(check, rows, why)}</div>')
    if not example:
        with st.container(key="rs_actions", horizontal=True):
            st.button("Change My Reason", key="rs_change", on_click=_open, args=(ticker, True))
            st.button("Remove Reason", key="rs_remove", type="tertiary", on_click=_remove, args=(ticker,))


def _now(check, why):
    """What stands below a reason to pick: whether it is true at this company now."""
    if not check:
        return "Its reports don't tell"
    text = check.now[0].lower() + check.now[1:] if not check.now.startswith("$") else check.now
    return f'True now: {_e(text)}' if check.state == reasons.TRUE else f"{_e(check.state.capitalize())}: {_e(text)}"


def _draw_picker(ticker, name, saved, checks, kind):
    st.html(f'<div class="rs-head rs-asks">{_logo(ticker)}<h2>Why Did You Buy {_e(name)}?</h2><small>{"Pick your real reason, even if it isn't true now" if any(checks.values()) else "Write it in your own words"}</small></div>')
    before = saved.get(ticker, {})
    able = [why for why, check in checks.items() if check]
    chosen = st.session_state.get(PICKED) or before.get("why") or (None if able else reasons.OTHER)
    if not able:
        st.html(f'<div class="rs-text"><p>{_cant(kind)} We keep what you write for you.</p></div>')
    with st.container(key="rs_choose"):
        for why, reason in reasons.REASONS.items() if able else ():
            blocks.pick_line(f"why_{why}", reason.asked, reason.rule, _now(checks[why], why), chosen == why, _pick, args=(why,), disabled=not checks[why])
        if able:
            blocks.pick_line("why_other", "Something else", "Write it down. We keep it for you, but can't check it.", "", chosen == reasons.OTHER, _pick, args=(reasons.OTHER,))
        if chosen == reasons.OTHER:
            st.text_area("Your Reason", before.get("said", ""), key="reason_said", max_chars=reasons.MOST_LETTERS, height=90, placeholder="Why did you buy it?", label_visibility="collapsed" if able else "visible")
    if chosen in GOOD_TO_KNOW:
        st.html(f'<div class="rs-text"><p class="rs-not"><b>Good to know:</b> {GOOD_TO_KNOW[chosen].format(reasons.LASTS[chosen].broke)}</p></div>')
    if chosen in reasons.REASONS and checks[chosen].state != reasons.TRUE:
        st.html('<div class="rs-text"><p>You can still save it, and see here whether it becomes true.</p></div>')
    st.button("Save My Reason" if chosen else "Pick a Reason to Save", key="rs_save", type="primary", width="stretch", disabled=not chosen, on_click=_save, args=(ticker, chosen))
    with st.container(key="rs_cancel"):
        st.button("Cancel", key="rs_cancel_it", type="tertiary", on_click=_close)
    browser_store.say_where("reasons_pick", "Kept only in this browser. Clearing its data deletes it.", "Saved in your account.")


def _how_long():
    lines = "".join(f'<div><span>{reasons.REASONS[why].name}<small>{FELL[why][2]}, {lasts.count:,} cases</small></span><i><u style="width: {lasts.broke}%"></u></i><b>{lasts.broke} of 100</b></div>' for why, lasts in sorted(reasons.LASTS.items(), key=lambda one: -one[1].broke))
    gone = sorted(lasts.gone for lasts in reasons.LASTS.values())
    counted = f"SEC filings, starting in 2010 to 2022 and followed to 2025. A company counts once for each year in which its reason was true. Weaker years don't count. {gone[0]} to {gone[-1]} of 100 stopped reporting before the three years were up. Without banks, insurers and real estate."
    st.html(f'<div class="rs-last rs-text"><h3>How Often Does a Reason Stop Being True?</h3><p>Of 100 US companies where it was true, this many fell short within three years.</p>{lines}<details class="rs-fold"><summary>How We Counted</summary><p>{counted}</p></details></div>')


def _small_bars(check, why):
    """The same years as in the opened company, small."""
    values = [value for _, value in check.bars]
    known = [value for value in values if value is not None]
    top, low = max([*known, 0]), min([*known, 0])
    size = top - low or 1
    out = "".join("<i></i>" if value is None else f'<i class="{_kind(value, why)}"><u style="bottom: {(min(value, 0) - low) / size * 100:.0f}%; height: {abs(value) / size * 100:.0f}%"></u></i>' for value in values)
    return f'<span class="rs-mini" aria-hidden="true"><span>{out}<s style="bottom: {-low / size * 100:.0f}%"></s></span><em>{check.bars[0][0]}–{check.bars[-1][0]}</em></span>'


def draw(lots, names, stocks, example, colors, start=None):
    """The whole view. names has the names of all stocks and funds, and start opens the way to add some."""
    blocks.draw_pick_style(colors)
    draw_style(colors)
    saved = {ticker: {"why": why} for ticker, why in EXAMPLES.items()} if example else load()
    held = list(dict.fromkeys(lot["ticker"] for lot in lots if not book.is_custom(lot)))
    figures, sectors, today = data.yearly_figures(), stocks.set_index("ticker")["sector"].to_dict(), data._today()
    rows = {ticker: part for ticker, part in figures[figures["ticker"].isin(held)].groupby("ticker", observed=True)}
    name_of = lambda ticker: home_stories.short_name(names.get(ticker, ticker))
    kind_of = lambda ticker: "fund" if ticker not in sectors else "money" if sectors[ticker] in reasons.LEFT_OUT else None
    check_of = lambda ticker, why: reasons.check(rows.get(ticker), why, today)
    mine = {ticker: check_of(ticker, saved[ticker]["why"]) for ticker in held if ticker in saved}
    place = {state: at for at, state in enumerate(reasons.ORDER)}
    states = {ticker: check.state if check else None for ticker, check in mine.items()}
    order = sorted(mine, key=lambda ticker: place.get(states[ticker], 9))
    others = [] if example else sorted((ticker for ticker in held if ticker not in saved), key=lambda ticker: kind_of(ticker) == "fund")
    asked = st.session_state.get(OPEN)
    asked = asked if asked in held and (asked in mine or not example) else None
    shown = asked or next(iter([*order, *others]), None)
    removed = st.session_state.get(REMOVED)
    with blocks.block("reasons", "Are My Reasons Still True?", _summary([state for state in states.values() if state], sum(not state for state in states.values()), example)), st.container(key="rs_page"):
        with st.container(key="rs_sides"):
            with st.container(key="rs_list"):
                if example and start:
                    st.button("Add My Own Stocks", key="rs_start", type="primary", on_click=start)
                if removed and removed[1] and removed[0] not in saved:
                    with st.container(key="rs_undo", horizontal=True):
                        st.markdown(f"Reason for {html.escape(name_of(removed[0]))} removed.")
                        st.button("Undo", key="rs_undo_it", type="tertiary", on_click=_undo)
                for ticker in order:
                    one, check = saved[ticker], mine[ticker]
                    own = one["why"] == reasons.OTHER
                    state = OWN_WORDS if own else states[ticker] or CANT
                    blocks.pick_line(ticker, name_of(ticker), one["said"] if own else IN_LIST[one["why"]], _tag(state) + (f"<small>{_e(_brief(check, one["why"]))}</small>{_small_bars(check, one["why"])}" if check else ""), ticker == shown, _open, args=(ticker,), picture=_logo(ticker))
                if others:
                    st.html(f'<p class="rs-more">{"No Reason Yet" if order else "Your Stocks"}</p>')
                    for ticker in others:
                        blocks.pick_line(ticker, name_of(ticker), "Why did you buy it?", "" if ticker == asked else '<span class="rs-tag add">Add a Reason</span>', ticker == shown, _open, args=(ticker, True), picture=_logo(ticker))
                if start and not example:
                    st.button("Add a Stock", key="rs_more", icon=":material/add:", type="tertiary", on_click=start)
                st.caption(f"Checked {_day(today)} with each company's newest yearly report to the SEC, so some figures are up to a year old. A reason that is no longer true is not a sign to sell.")
            if shown:
                with st.container(key="rs_picked" if asked else "rs_open"):
                    if asked:
                        with st.container(key="rs_back"):
                            st.button("All My Reasons", key="rs_all", icon=":material/arrow_back:", type="tertiary", on_click=_close)
                    if shown in mine and not (asked and st.session_state.get(CHANGING)):
                        _draw_company(shown, name_of(shown), saved[shown], mine[shown], rows.get(shown), kind_of(shown), example)
                    else:
                        _draw_picker(shown, name_of(shown), saved, {why: check_of(shown, why) for why in reasons.REASONS}, kind_of(shown))
            with st.container(key="rs_often"):
                _how_long()
        blocks.show_picked(asked or "")
    if not example:
        browser_store.say_where("reasons", "Your reasons are kept in this browser.", "Your reasons are saved in your account.")
