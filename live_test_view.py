"""The 2027 Live Test on the Strategies page and on the page of each strategy."""

import html
from urllib.parse import quote

import streamlit as st

import backtest_engine as backtest
import blocks
import live_test
import look

TITLE = f"{live_test.STARTS.year} Live Test"
RULES = "Pretend money, with dividends and trading costs, before taxes. Nobody buys anything."
FAIR = "No strategy is changed or removed during the year, not even one that loses."
ONE_YEAR = "One year proves little. Luck can explain a lead."
SHORT = "A few months prove little. Luck can explain a lead."


def _style(c):
    return f"""<style>
.lt {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 2.6rem; align-items: start; margin-top: .8rem;}} .lt-head {{margin: 0 0 .2rem !important; font-size: var(--number); font-weight: 700; line-height: 1.3;}} .lt p {{margin: 0;}}
.lt-list {{width: 100%; border-collapse: collapse; font-size: var(--text); font-variant-numeric: tabular-nums;}} .lt-list :is(th, td) {{padding: .42rem .5rem; border: 0; border-bottom: 1px solid {c["line"]}; text-align: right; font-weight: 400;}} .lt-list thead th {{color: {c["muted"]}; font-size: var(--small);}}
.lt-list :is(th, td):first-child {{padding-left: 0; text-align: left;}} .lt-list tbody th a {{color: {c["ink"]} !important; font-weight: 600; text-decoration: none;}} .lt-list td b {{font-weight: 600;}} .lt-list .market :is(th, td) {{background: {c["panel"]}; font-weight: 600;}} .lt-list .market th {{padding-left: .5rem;}} .lt-list .up {{color: {c["up"]};}} .lt-list .dn {{color: #cf2b2b;}}
.lt-chart {{position: relative; padding: 0 3.6rem 1.4rem 0;}} .lt-chart img {{display: block; width: 100%; height: 410px;}} .lt-chart span {{position: absolute; right: 0; transform: translateY(-50%); width: 3.3rem; font-size: var(--small); color: {c["muted"]};}} .lt-chart small {{position: absolute; bottom: 0; font-size: var(--small); color: {c["muted"]};}} .lt-chart small.end {{right: 3.6rem;}}
.lt-key {{display: flex; flex-wrap: wrap; gap: .2rem 1.1rem; font-size: var(--small); color: {c["muted"]}; margin-bottom: .6rem !important;}} .lt-key i {{display: inline-block; width: 1.1rem; height: 0; margin-right: .4rem; vertical-align: middle; border-top: 3px solid;}}
.lt-steps {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 2.4rem; margin: .6rem 0 .9rem;}} .lt-steps b {{display: block; font-weight: 600;}} .lt-steps small {{display: block; font-size: var(--small); color: {c["accent"]}; font-weight: 600;}} .lt-steps span {{color: {c["muted"]};}}
.lt-own {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.6fr); gap: 1.2rem 2.6rem; align-items: center;}} .lt-own .lt-chart img {{height: 200px;}}
.lt-line summary {{cursor: pointer; display: flex; justify-content: space-between; align-items: center; gap: 1rem; list-style: none;}} .lt-line summary::-webkit-details-marker {{display: none;}} .lt-line summary b {{font-weight: 600; margin-right: .6rem;}} .lt-line summary::after {{content: ""; flex: none; width: 8px; height: 8px; margin: -4px .4rem 0 0; border: solid {c["muted"]}; border-width: 0 1.6px 1.6px 0; transform: rotate(45deg);}} .lt-line[open] summary::after {{transform: rotate(225deg); margin-top: 6px;}}
@media (max-width: 800px) {{.lt, .lt-own {{grid-template-columns: minmax(0, 1fr);}} .lt-chart img {{height: 170px;}} .lt-own .lt-chart img {{height: 150px;}} .lt-steps {{grid-template-columns: minmax(0, 1fr); gap: .6rem;}} .lt-steps > div {{display: grid; grid-template-columns: 6.4rem minmax(0, 1fr); column-gap: .8rem;}} .lt-steps small {{grid-row: span 2;}} .lt-list th a {{display: inline-flex; min-height: 28px; align-items: center;}} .lt-list :is(th, td) {{padding-inline: .25rem;}} .lt-list thead th {{white-space: nowrap;}} .lt-list :is(th, td):last-child {{padding-right: 0;}}}}
</style>"""


def _day(day, year=False):
    return f"{day:%B} {day.day}{f', {day.year}' if year else ''}"


def address(name):
    return f"strategies?live={quote(name)}"


def _dollars(amount):
    return f"${amount:,.0f}"


def _against(value, market):
    """How far apart two are, in dollars, as both are shown."""
    apart = round(value) - round(market)
    return f'<td class="{"up" if apart > 0 else "dn" if apart < 0 else ""}">{"+" if apart > 0 else "−" if apart < 0 else ""}{_dollars(abs(apart))}</td>'


def _chart(values, strong, name_of):
    """Every column as a line: the strong one in black, the S&P 500 in gray and the others in light gray."""
    low, high = values.min().min(), values.max().max()
    low, high = low - (high - low) * .05, high + (high - low) * .05
    last, wide, tall = max(len(values) - 1, 1), 640, 330
    y = lambda value, box=tall: (high - value) / (high - low) * box
    line = lambda one, color, width: f'<polyline points="{" ".join(f"{at / last * wide:.1f},{y(value):.1f}" for at, value in enumerate(values[one]))}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
    c = look.LIGHT
    others = [one for one in values if one not in (strong, backtest.BENCHMARK)]
    drawn = f'<path d="M0 {y(live_test.AMOUNT):.1f}H{wide}" stroke="{c["line"]}" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>' + "".join(line(one, c["line"], 1.2) for one in others) + line(backtest.BENCHMARK, c["herd"], 2) + line(strong, c["accent"], 2.4)
    marks = {live_test.AMOUNT: "$10,000"}
    marks.update({value: _dollars(value) for value in (values[strong].iloc[-1], values[backtest.BENCHMARK].iloc[-1]) if all(abs(y(value, 100) - y(mark, 100)) > 7 for mark in marks)})
    key = f'<p class="lt-key"><span><i style="border-color: {c["accent"]}"></i>{html.escape(name_of(strong))}</span><span><i style="border-color: {c["herd"]}"></i>S&amp;P 500</span>{"<span><i style=border-color:#dedede></i>The others</span>" if others else ""}</p>'
    return (f'{key}<div class="lt-chart">'
            + look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" preserveAspectRatio="none">{drawn}</svg>', f"What $10,000 became in {name_of(strong)} and in the S&P 500")
            + "".join(f'<span style="top: calc({y(mark, 100):.1f}% - {y(mark, 100) / 100 * 1.4:.2f}rem)">{text}</span>' for mark, text in marks.items())
            + f'<small>{_day(values.index[0])}</small><small class="end">{_day(values.index[-1])}</small></div>')


def _steps():
    first, last = live_test.STARTS, live_test.ENDS
    steps = ((_day(first), f"Each starts with {_dollars(live_test.AMOUNT)}", "All ten strategies and the S&amp;P 500, at the closing price."), ("Every Trading Day", "The result shows here", "Each follows its own rule and trades four times a year."),
             (_day(last), "The final result", "Who beat the S&amp;P 500, and who didn't."))
    return f'<div class="lt-steps">{"".join(f"<div><small>{when}</small><b>{title}</b><span>{text}</span></div>" for when, title, text in steps)}</div>'


def draw_all(values, name_of):
    """All of them, the highest first, with the S&P 500 in its place."""
    st.html(_style(look.LIGHT))
    waiting = f"From {_day(live_test.STARTS)}, all ten and the S&amp;P 500 start with {_dollars(live_test.AMOUNT)} of pretend money each."
    if values is None or len(values) == 1:  # one line until there is a result
        started = "" if values is None else f"All ten and the S&amp;P 500 started at the close of {_day(values.index[-1])}. The first result comes after the next trading day."
        with blocks.block("live"):
            st.html(f'<details class="lt-line"><summary><span><b>{TITLE}</b>{started or waiting}</span></summary>{_steps()}<p class="bk-note small">{RULES} {FAIR}</p></details>')
        return
    places, market = live_test.places(values), values[backtest.BENCHMARK].iloc[-1]
    count, ahead, now = len(places) - 1, live_test.ahead(values), values.index[-1]
    rows = "".join(
        f'<tr class="market"><th scope="row">S&amp;P 500</th><td>{_dollars(value)}</td><td></td></tr>' if one == backtest.BENCHMARK else
        f'<tr><th scope="row"><a href="{address(one)}" target="_self">{html.escape(name_of(one))}</a></th><td><b>{_dollars(value)}</b></td>{_against(value, market)}</tr>' for one, value in places.items())
    best = next(one for one in places.index if one != backtest.BENCHMARK)
    with blocks.block("live", TITLE, f"Each started with {_dollars(live_test.AMOUNT)} of pretend money on {_day(values.index[0])}."):
        st.html(f'<p class="lt-head">{ahead or "None"} of {count} {"beat" if now >= live_test.ENDS else "is ahead of" if ahead == 1 else "are ahead of"} the S&amp;P 500</p><p class="bk-note">{ONE_YEAR if now >= live_test.ENDS else SHORT}</p>'
                f'<div class="lt"><table class="lt-list"><thead><tr><th>Strategy</th><th>Worth Now</th><th>vs S&amp;P 500</th></tr></thead><tbody>{rows}</tbody></table><div>{_chart(values, best, name_of)}</div></div>'
                f'<p><a class="sg-open" href="{address(best)}" target="_self">See Holdings and Trades</a></p><p class="bk-note small">Through {_day(now, year=True)}. {RULES} {FAIR}</p>')


def draw_one(name, values, name_of):
    """How one strategy does in it, beside the S&P 500."""
    st.html(_style(look.LIGHT))
    if values is None or name not in values or len(values) < 2:
        return
    now, market = values[name].iloc[-1], values[backtest.BENCHMARK].iloc[-1]
    apart = round(now) - round(market)
    words = f"{_dollars(abs(apart))} {'ahead of' if apart > 0 else 'behind'} the S&amp;P 500" if apart else "Level with the S&amp;P 500"
    strategies = [one for one in live_test.places(values).index if one != backtest.BENCHMARK]
    with blocks.block("live_own", TITLE, f"{_dollars(live_test.AMOUNT)} of pretend money since {_day(values.index[0])}."):
        st.html(f'<div class="lt-own"><div><p class="lt-head">{_dollars(now)}</p><p>{words}</p><p class="bk-note">Number {strategies.index(name) + 1} of {len(strategies)} strategies. {ONE_YEAR if values.index[-1] >= live_test.ENDS else SHORT}</p><p><a class="sg-open" href="{address(name)}" target="_self">See Holdings and Trades</a></p></div><div>{_chart(values[[name, backtest.BENCHMARK]], name, name_of)}</div></div>'
                f'<p class="bk-note small">Through {_day(values.index[-1], year=True)}. {RULES}</p>')
