"""The page of the 2027 Live Test: what one strategy's $10,000 are worth, its stocks, its trades and the rules. The full lists are for people with an account."""

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import backtest_engine as backtest
import baskets
import basket_view
import blocks
import chart_tool
import live_test
import live_test_view as short
import look
import members
import portfolio_health
import small_candles
import tool_data as data
from settings import PRESETS, shown_name

write = html.escape
FIRST = 5  # rows of a list that everybody sees


def _signed(amount, text):
    return f'<span class="{"up" if amount > 0 else "dn" if amount < 0 else ""}">{"+" if amount > 0 else "−" if amount < 0 else ""}{text}</span>'


def _money(amount):
    return _signed(round(amount), f"${abs(amount):,.0f}")


def _percent(share):
    return _signed(round(share, 3), f"{abs(share):.1%}")


def _chart(values, name, traded):
    both = values[[name, backtest.BENCHMARK]]
    low, high = both.min().min(), both.max().max()
    low, high = low - (high - low) * .08, high + (high - low) * .08
    wide, tall, last = 900, 300, len(both) - 1
    y = lambda value, box=tall: (high - value) / (high - low) * box
    line = " ".join(f"{at / last * wide:.1f},{y(value):.1f}" for at, value in enumerate(both[backtest.BENCHMARK]))
    c, step = look.LIGHT, next(size for size in (100, 200, 500, 1000, 2000) if (high - low) / size < 5)
    marks = range(int(-(-low // step) * step), int(high) + 1, step)
    drawn = small_candles.stretched(both[name].tolist(), chart_tool.UP[False], chart_tool.DOWN[False], wide, tall, 0, -(-last // 2), low=low, high=high,
        below="".join(f'<path d="M0 {y(mark):.1f}H{wide}" stroke="{c["line"]}" vector-effect="non-scaling-stroke"/>' for mark in marks),
        above=f'<polyline points="{line}" fill="none" stroke="{c["ink"]}" stroke-width="1.8" vector-effect="non-scaling-stroke"/>')
    now = both.iloc[-1]
    tags = f'<b style="top: {y(now[name], 100):.1f}%; background: {chart_tool.UP[False] if now[name] >= both[name].iloc[-3] else chart_tool.DOWN[False]}">${now[name]:,.0f}</b>'
    tags += "".join(f'<span style="top: {y(mark, 100):.1f}%">${mark:,}</span>' for mark in marks if abs(y(mark, 100) - y(now[name], 100)) > 7)
    trades = [day for day in traded if pd.Timestamp(day) in both.index[1:]]
    along = f"<small>{short._day(both.index[0])}</small>" + "".join(f'<small style="left: {both.index.get_loc(pd.Timestamp(day)) / last:.1%}; transform: translateX(-50%)">{short._day(pd.Timestamp(day))}: traded</small>' for day in trades) + f'<small class="end">{short._day(both.index[-1])}</small>'
    return (f'<p class="lt-key"><span><i class="candle"></i>{write(shown_name(name))}</span><span><i style="border-color: {c["ink"]}"></i>S&amp;P 500</span></p>'
            f'<div class="lp-chart"><div class="lp-plot">{look.svg_image(drawn, f"What $10,000 became in {shown_name(name)} and in the S&P 500")}{tags}</div><div class="lp-along">{along}</div></div>')


def _company(ticker, names):
    if ticker not in names.index:  # no page of its own, such as Alphabet's second share
        return f"<b>{write(ticker)}</b>"
    return f'<a href="stock?stock={quote(ticker)}" target="_self">{write(portfolio_health.short_name(names[ticker]))}</a><small>{write(ticker)}</small>'


def _trades(title, some, names):
    row = lambda one: f'<tr><td>{_company(one.ticker, names)}</td><td>${one.price:,.2f}</td><td>{f"${one.amount:,.0f}" if title == "Bought" else _money(one.gain)}</td></tr>'
    rows = [row(one) for one in some.itertuples()]
    table = lambda part, head="": f'<table class="lp">{head}<tbody>{"".join(part)}</tbody></table>'
    more = f'<details class="lp-more"><summary>See All {len(rows)}</summary>{table(rows[FIRST:])}</details>' if len(rows) > FIRST else ""
    return f'<div>{table(rows[:FIRST], f"<thead><tr><th>{title}</th><th>Price</th><th>{'Amount' if title == 'Bought' else 'Gain'}</th></tr></thead>")}{more}</div>'


def _names():
    return data.load("stocks").set_index("ticker")["company"]


def draw(name):
    """The page of one strategy. It exists once there are two closes."""
    values, names, c = live_test.load(), _names(), look.LIGHT
    trades, growth = live_test.book(name)
    st.html(short._style(c) + f"""<style>
.lp-pills {{display: flex; gap: .5rem; flex-wrap: wrap; margin: 1rem 0 0;}} .lp-pills a {{border: 1px solid {c["edge"]}; border-radius: 99px; padding: .4rem .95rem; color: {c["ink"]} !important; text-decoration: none; white-space: nowrap;}} .lp-pills a[aria-current] {{border-color: {c["accent"]}; background: {c["tint"]}; color: {c["accent"]} !important; font-weight: 600;}}
.lp-figures {{display: grid; grid-template-columns: repeat(5, auto); justify-content: space-between; gap: .8rem 2rem; margin: .4rem 0 1.2rem;}} .lp-figures small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .lp-figures b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.35; font-variant-numeric: tabular-nums;}} .lp-figures em {{font-style: normal; color: {c["muted"]}; font-size: var(--small);}}
.lp .up, .lp-figures .up {{color: {c["up"]};}} .lp .dn, .lp-figures .dn {{color: #cf2b2b;}} .lt-key i.candle {{width: .8rem; height: .8rem; border: 0; background: linear-gradient(90deg, {chart_tool.UP[False]} 45%, transparent 45% 55%, {chart_tool.DOWN[False]} 55%);}}
.lp-chart {{padding-right: 4rem;}} .lp-plot {{position: relative;}} .lp-plot img {{display: block; width: 100%; height: 300px;}} .lp-plot :is(span, b) {{position: absolute; left: calc(100% + .45rem); transform: translateY(-50%); font-size: var(--small); color: {c["muted"]}; white-space: nowrap;}} .lp-plot b {{color: #fff; padding: .05rem .35rem; border-radius: 4px; margin-left: -.3rem; font-weight: 600;}}
.lp-along {{position: relative; height: 1.5rem; margin-top: .35rem;}} .lp-along small {{position: absolute; left: 0; color: {c["muted"]}; font-size: var(--small);}} .lp-along .end {{left: auto; right: 0;}}
.lp {{width: 100%; border-collapse: collapse; font-size: var(--text); font-variant-numeric: tabular-nums;}} .lp :is(th, td) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .5rem .6rem; text-align: right; font-weight: 400; vertical-align: middle;}} .lp thead th {{color: {c["muted"]}; font-size: var(--small);}} .lp :is(th, td):first-child {{text-align: left; padding-left: 0;}} .lp :is(th, td):last-child {{padding-right: 0;}}
.lp a {{color: {c["ink"]} !important; font-weight: 600; text-decoration: none;}} .lp td:first-child small {{display: inline-block; margin-left: .5rem; color: {c["muted"]}; font-size: var(--small);}} .lp .kind {{font-weight: 600;}} .lp-day {{display: flex; justify-content: space-between; gap: 1rem; margin: 1.1rem 0 .2rem !important; font-weight: 600;}} .lp-day span {{color: {c["muted"]}; font-weight: 400;}} .lp i {{font-style: normal;}} .lp :is(th, td) {{white-space: nowrap;}} .lp td:first-child {{max-width: 0; width: 45%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .lp-two {{display: grid; grid-template-columns: 1fr 1fr; gap: 0 2.6rem; align-items: start;}} .lp-two > :only-child {{grid-column: 1 / -1;}} .lp-more summary {{cursor: pointer; padding: .7rem 0; color: {c["accent"]}; font-weight: 600;}}
@media (max-width: 800px) {{.lp-pills {{flex-wrap: nowrap; overflow-x: auto; margin-right: -1.1rem; scrollbar-width: none;}} .lp-pills [aria-current] {{order: -1;}} .lp-figures {{grid-template-columns: 1fr 1fr;}} .lp-figures > :first-child {{grid-column: 1 / -1;}} .lp .long {{display: none;}} .lp-two {{grid-template-columns: minmax(0, 1fr); gap: 1rem;}} .lp-day {{display: block;}} .lp-day span {{display: block;}} .lp :is(th, td) {{padding-inline: .3rem;}} .lp td:first-child small {{margin-left: .35rem;}} .lp-plot img {{height: 210px;}} .lp-chart {{padding-right: 3.5rem;}}}}
</style>""")
    now, market, day = values[name].iloc[-1], values[backtest.BENCHMARK].iloc[-1], values.index[-1]
    held, made = live_test.positions(trades, growth)
    place = [one for one in live_test.places(values).index if one != backtest.BENCHMARK].index(name) + 1
    fell, theirs = baskets.deepest_fall(values[name]).share, baskets.deepest_fall(values[backtest.BENCHMARK]).share
    with blocks.block("live_head"):
        pills = "".join(f'<a href="{short.address(one)}" target="_self"{" aria-current=page" if one == name else ""}>{write(shown_name(one))}</a>' for one in PRESETS)
        st.html(f'<a class="sg-back" href="strategies" target="_self">‹ All Strategies</a><h1 class="page-title">{short.TITLE}</h1><p class="page-lead">Every strategy started with $10,000 of pretend money on {short._day(values.index[0])}.</p><nav class="lp-pills" aria-label="Strategy">{pills}</nav>')
    with blocks.block("live_value", shown_name(name), f"Number {place} of {len(PRESETS)} so far, through {short._day(day, year=True)}."):
        st.html('<div class="lp-figures">' + "".join(f"<div><small>{title}</small><b>{text}</b><em>{more}</em></div>" for title, text, more in (
            ("Worth Now", f"${now:,.0f}", "From $10,000"), ("Since the Start", _percent(now / live_test.AMOUNT - 1), f"S&amp;P 500: {basket_view.percent(market / live_test.AMOUNT - 1, 1, sign=True)}"),
            ("Against the S&amp;P 500", _money(round(now) - round(market)), f"S&amp;P 500: ${market:,.0f}"), ("Biggest Fall So Far", f"−{abs(fell):.1%}", f"S&amp;P 500: −{abs(theirs):.1%}"),
            ("Trades So Far", f"{(made['kind'] != 'Even Out').sum()}", "Bought or sold"))) + f'</div>{_chart(values, name, sorted(set(trades["day"])))}<p class="bk-note small">{short.SHORT} {short.RULES}</p>')
    with blocks.block("live_holds", f"The {len(held)} Stocks It Holds", "Gains count from all it paid for a stock, with dividends."):
        row = lambda ticker, one: (
            f'<tr><td>{_company(ticker, names)}</td><td class="long">{short._day(pd.Timestamp(one.since))}</td><td class="long">${one.cost:,.0f}</td><td>${one.worth:,.0f}</td><td class="long">{_money(one.gain)}</td><td>{_percent(one.share)}</td></tr>')
        rows = {ticker: row(ticker, one) for ticker, one in held.iterrows()}
        table = lambda some: st.html(f'<table class="lp"><thead><tr><th>Company</th><th class="long">Bought</th><th class="long">Paid</th><th>Worth</th><th class="long">Gain</th><th>Gain<i class="long"> %</i></th></tr></thead><tbody>{"".join(some)}</tbody></table>')
        members.part("live_stocks", f"See All {len(held)} Stocks", "And every buy and sell of the year.", lambda: table(rows.values()), lambda: table([rows[ticker] for ticker in trades["ticker"][trades["day"] == trades["day"].max()] if ticker in rows][:FIRST]))  # in the order of its rule, as the highest gains alone would flatter it
    with blocks.block("live_trades", "Every Buy and Sell", "At the closing price of the day. Newest first."):
        text = said = ""
        for when, some in reversed(list(made.groupby("day"))):
            sold, bought, evened = (some[some["kind"] == kind] for kind in ("Sell", "Buy", "Even Out"))
            words = f"Sold {len(sold)}, bought {len(bought)}, evened out {len(evened)}" if len(sold) else f"Bought its first {len(bought)}"
            said += f'<p class="lp-day">{short._day(pd.Timestamp(when), year=True)}<span>{words}</span></p>'
            text += f'<p class="lp-day">{short._day(pd.Timestamp(when), year=True)}<span>{words}</span></p><div class="lp-two">{_trades("Sold", sold, names) if len(sold) else ""}{_trades("Bought", bought, names)}</div>'
        members.part("live_trades", "See Every Trade", "With its price, its amount and what it gained.", lambda: st.html(text), lambda: st.html(said), small=True)
    with blocks.block("live_rules", "The Rules of the Test"):
        rules = (("The same rule all year", "It was written before the start. Nothing is changed, and no strategy is removed, not even one that loses."), ("Four trading days", "January 4, April 1, July 1 and October 1, at the closing price, in equal parts."),
                 ("Costs and dividends count", "Each trade costs 0.10% of its amount. Dividends are added. Taxes are left out."), ("Never dated back", "A list only buys at a close that comes after it was saved."))
        st.html(f'<ol class="sg-steps two">{"".join(f"<li><b>{title}</b>{words}</li>" for title, words in rules)}</ol>')
