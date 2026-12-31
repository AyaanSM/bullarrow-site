"""Two strategies side by side: strategies?pick=One&with=Other. basket_view.py has the pages of all of them and of each one.

Results and how many stocks they share are open to everybody, and the names are for people with an account, as on a strategy's own page.
"""

from collections import namedtuple
from itertools import groupby
from urllib.parse import quote

import pandas as pd
import streamlit as st

import backtest_engine as backtest
import backtest_view
import basket_view as baskets_page
import baskets
import blocks
import look
import market_board
import members
import small_candles
import visitor_tools
from basket_view import AMOUNT, ASKED, YEARS, percent, picture, write
from settings import MANY, PRESETS, STRATEGY_WORDS, shown_name

COLORS = ("#c2570c", "#2563c9")  # of the first and the second. Green says which figure is better
PASSED, FAILED = '<span class="yes">✓ Passed</span>', '<span class="no">✕ Failed</span>'
FALL = .12  # how far the S&P 500 must have fallen for a line of its own
FIRST = 5  # how many of the stocks that only one holds are named before the fold
Row = namedtuple("Row", "title values market better", defaults=(None,))  # market is None where it has no part in it. better is 0 or 1 for the one with the better figure as shown, None if they are level


def asked(address):
    """The other strategy an address names, or None."""
    other = address.get(baskets_page.WITH)
    return other if other in PRESETS and other != address.get("pick") else None


def better(values, low=False):
    first, second = values
    return None if first == second else int((second > first) != low)


def market_falls(values):
    """[(high day, low day)] of each time the S&P 500 fell by FALL or more, before it was back at its old high."""
    below, found = values / values.cummax() - 1, []
    for under, places in groupby(range(len(values)), key=lambda at: below.iloc[at] < 0):
        places = list(places)
        if under and below.iloc[places].min() <= -FALL:
            found.append((values.index[places[0] - 1], below.iloc[places].idxmin()))
    return found


def answer(names, grown, fell, years=YEARS[-1]):
    """What the two did over some years, in the figures of the page. fell are the worst falls as shares above zero."""
    names = [shown_name(name) for name in names]
    more, less = better(grown), better(fell, low=True)
    over = "Over the last year" if years == 1 else f"Over {years} years"
    if more is None:
        return f"{over}, both earned the same."
    earned = f"{over}, {names[more]} earned {'a little ' if max(grown) < min(grown) * 1.03 else ''}more"
    return f"{earned}. Both fell equally far." if less is None else f"{earned} and fell less." if less == more else f"{earned}, but fell further."


def against_market(names, grown, fell):
    """How the two did next to the S&P 500, which stands last in both lists."""
    names = [shown_name(name) for name in names]
    who = lambda each: ("neither", f"only {names[each.index(True)]}" if any(each) else "", "both")[sum(each)]
    ahead, further = [value > grown[2] for value in grown[:2]], [value > fell[2] for value in fell[:2]]
    text = f"{who(ahead)} beat the S&P 500, {'but' if any(ahead) and any(further) else 'and'} {who(further)} fell further."
    return text[0].upper() + text[1:]


def early(names, metrics):
    """Who failed the test on the years before. One can be ahead of the S&P 500 and fail it (backtest_view.early_years), so it doesn't say trailed."""
    failed = [shown_name(name) for name in names if not metrics.at[name, "earlyYears"]]
    return f"{'Both' if len(failed) == 2 else failed[0]} failed on 2012 to early 2017" if failed else ""


def rows(names, record):
    """[(title of a group, its rows)], every figure as it is shown."""
    metrics, decade, markets = record["metrics"], record["decade"], baskets_page._markets()
    each = lambda read: tuple(read(name) for name in names)
    ahead = {name: backtest_view.years_ahead(decade, name) for name in names}
    full = {name: years[years.index > decade.index[0].year] for name, years in ahead.items()}
    count = len(full[names[0]])
    won = each(lambda name: int((full[name][name] > full[name][backtest.BENCHMARK]).sum()))
    passed, trades = each(lambda name: baskets_page._passed(metrics.loc[name])), each(lambda name: baskets_page._trades(record["holdings"][name]))
    returned = []
    for years in reversed(YEARS):
        values = each(lambda name: round(metrics.at[name, f"last{years}"] * 100, 1))
        returned.append(Row("1 Year" if years == 1 else f"{years} Years", tuple(f"{value:.1f}%" for value in values), percent(markets.at[backtest.BENCHMARK, f"last{years}"], 1), better(values)))
    both_failed = sum(not any(metrics.at[name, check] for name in names) for check in ASKED)
    falls = []
    for high, low in market_falls(decade[backtest.BENCHMARK]):
        moved = lambda name: decade[name][low] / decade[name][high] - 1
        values = each(lambda name: round(moved(name) * 100))
        falls.append(Row(f"{high:%b} to {low:%b %Y}" if high.year == low.year else f"{high:%b %Y} to {low:%b %Y}", each(lambda name: percent(moved(name), sign=True)), percent(moved(backtest.BENCHMARK), sign=True), better(values)))
    return [
        ("Return a Year, by Period", returned),
        ("Years Ahead and Trades", [
            Row("Years Ahead of the S&amp;P 500", tuple(f"{value} of {count}" for value in won), None, better(won)),
            Row("Trades a Year<small>On average. Fewer cost less</small>", tuple(str(value) for value in trades), None, better(trades, low=True))]),
        (f"The {len(ASKED)} Checks{f', {both_failed} Failed by Both' if both_failed else ''}", [Row(write(words), each(lambda name: PASSED if metrics.at[name, check] else FAILED), None, better(each(lambda name: int(metrics.at[name, check])))) for check, words in ASKED.items()] + [Row("Checks Passed", tuple(f"{value} of {len(ASKED)}" for value in passed), None, better(passed))]),
        (f"Each Fall of the S&amp;P 500 by {FALL:.0%} or More", falls),
    ]


def _draw_style(c):
    st.html(f"""<style>
.pr-now {{display: grid; grid-template-columns: minmax(0, 25rem) minmax(0, 1fr); grid-template-rows: auto auto 1fr; gap: 0 2.6rem; align-items: start;}} .pr-says {{grid-column: 1 / -1;}} .pr-grown {{grid-area: 2 / 2 / 4 / 3;}} .pr-tests {{grid-area: 3 / 1 / 4 / 2; border-top: 1px solid {c["line"]};}} .pr-says .sg-answer {{margin: 0 0 .4rem;}} .pr-luck .pr-span[data-years] {{color: {c["ink"]}; font-weight: 500;}} .pr-says .pr-luck {{margin: 0 0 1.4rem; color: {c["muted"]};}}
.pr-span {{display: none !important;}} {", ".join(f'.pr-now:has([value="{years}"]:checked) .pr-span[data-years="{years}"]' for years in YEARS)} {{display: block !important;}}
.pr-now .sg-pills {{display: grid; grid-template-columns: repeat({len(YEARS)}, 1fr); gap: .45rem; margin: 0 0 .6rem;}} .pr-now .sg-pills label {{position: relative; display: grid; place-items: center; min-height: 40px; box-sizing: border-box; white-space: nowrap; cursor: pointer; font-weight: 500; border: 1px solid {c["edge"]}; border-radius: 999px;}} .pr-now input {{position: absolute; inset: 0; margin: 0; opacity: 0; cursor: pointer;}}
.pr-now label:has(:checked) {{background: {c["tint"]}; border-color: {c["accent"]}; color: {c["accent"]};}} .pr-now label:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.pr-score > div {{display: grid; grid-template-columns: minmax(0, 1fr) 5.2rem 4.2rem; gap: .6rem; align-items: center; min-height: 72px; border-bottom: 1px solid {c["line"]}; font-variant-numeric: tabular-nums;}} .pr-score > div > :not(:first-child) {{text-align: right;}}
.pr-score > .head {{min-height: 0; padding: .5rem 0 .4rem; color: {c["muted"]}; font-size: var(--small); align-items: end; line-height: 1.3;}} .pr-score > div.pr-same {{grid-template-columns: minmax(0, 1fr) auto; min-height: 48px;}} .pr-score > div:last-child {{border: 0;}} .pr-same small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.35;}} .pr-score b {{font-size: var(--block-title); font-weight: 600;}} .pr-score b.better {{color: {c["up"]}; font-weight: 700;}}
.pr-score .market, .pr-score .market b {{color: {c["muted"]}; font-weight: 500;}} .pr-score .market {{min-height: 48px;}} .pr-score .market > :first-child {{display: flex; align-items: center; gap: .6rem; padding-left: .7rem;}} .pr-score .line {{flex: none; width: 1rem; height: 4px; border-radius: 2px;}}
.pr-pick {{position: relative;}} .pr-pick summary {{display: flex; gap: .6rem; align-items: center; min-height: 46px; box-sizing: border-box; border: 1px solid {c["edge"]}; border-radius: 12px; padding: .4rem .8rem .4rem 1.1rem; cursor: pointer; list-style: none; font-weight: 600; line-height: 1.25; position: relative; overflow: hidden;}} .pr-pick summary::before {{content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px; background: var(--color);}} .pr-pick summary small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.pr-pick summary::-webkit-details-marker {{display: none;}} .pr-pick summary::after {{content: ""; margin: -4px 1px 0 auto; flex: none; width: 7px; height: 7px; border: solid {c["muted"]}; border-width: 0 1.6px 1.6px 0; transform: rotate(45deg);}} .pr-pick [open] summary::after {{transform: rotate(225deg); margin-top: 4px;}}
.pr-pick :is(summary, a):focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}} .pr-pick summary:hover {{border-color: {c["accent"]};}}
.pr-list {{position: absolute; z-index: 5; left: 0; top: calc(100% + 4px); width: 19rem; max-width: calc(100vw - 4rem); max-height: 22rem; overflow-y: auto; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px; padding: .3rem;}}
.pr-list p {{display: flex; justify-content: space-between; margin: 0; padding: .4rem .5rem .3rem; color: {c["muted"]}; font-size: var(--small);}} .pr-list em {{font-style: normal; margin-left: auto; font-variant-numeric: tabular-nums;}} .pr-list a {{display: flex; gap: .7rem; align-items: center; min-height: 44px; padding: .15rem .5rem; border-radius: 8px; color: {c["ink"]}; text-decoration: none; box-sizing: border-box;}} .pr-list small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400; line-height: 1.35;}} .pr-list a:hover {{background: {baskets_page.GRAY};}} .pr-list a[aria-current] {{background: {c["tint"]}; color: {c["accent"]}; font-weight: 600;}} .pr-list .bk-pic {{width: 30px; height: 30px;}}
.pr-over {{margin: 0; font-weight: 600; min-height: 40px; display: flex; flex-wrap: wrap; align-items: center; gap: 0 .6rem;}} .pr-over small {{font-size: var(--small); font-weight: 400; color: {c["muted"]};}} .pr-line {{position: relative; margin: 1rem 0 1.7rem 2.6rem;}} .pr-line.named {{margin-right: 9.4rem;}} .pr-line img {{display: block; width: 100%; height: 318px;}} .pr-line :is(.up, .along, .ends) span {{position: absolute; font-size: var(--small); color: {c["muted"]}; white-space: nowrap; line-height: 1.2;}}
.pr-line .up span {{right: calc(100% + .45rem); transform: translateY(-50%);}} .pr-line .along span {{top: calc(100% + .35rem); transform: translateX(-50%);}} .pr-line .along .start {{left: 0; transform: none;}} .pr-line .along .end {{right: 0; transform: none;}} .pr-line .ends span {{left: calc(100% + .5rem); transform: translateY(-50%); font-weight: 600; color: {c["ink"]};}}
.st-key-block_more details {{border-top: 1px solid {c["line"]};}} .st-key-block_more summary {{cursor: pointer; font-weight: 500; padding: .8rem 0; color: {c["accent"]};}} .st-key-block_more .pr-table {{margin: 0 0 1rem;}}
.pr-table {{width: 100%; border-collapse: collapse; table-layout: fixed; border: 0;}}
.pr-table :is(td, th) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .55rem .8rem; text-align: right; font-weight: 400; font-variant-numeric: tabular-nums; color: {c["ink"]};}} .pr-table :is(td, th) + * {{border-left: 1px solid {c["line"]};}}
.pr-table tr > :first-child {{text-align: left; padding-left: .2rem; width: 34%;}} .pr-table tbody tr:last-child > * {{border-bottom: 0;}} .pr-table small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .pr-table thead th {{font-weight: 600; vertical-align: bottom;}}
.pr-table .yes {{color: {c["up"]}; font-weight: 500;}} .pr-table .no {{color: {market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]}; font-weight: 500;}} .pr-table .better {{font-weight: 700; color: {c["up"]};}} .pr-table td:nth-child(4) {{color: {c["muted"]};}}
.pr-on {{display: flex; flex-wrap: wrap; gap: .6rem; margin: 1.1rem 0 0;}} .pr-on a {{color: {c["accent"]}; font-weight: 500; padding: .55rem 1.1rem; border: 1px solid {c["accent"]}; border-radius: 999px; text-decoration: none; box-sizing: border-box; min-height: 44px;}}
.pr-names {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2.2rem; align-items: start;}} .pr-names h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .3rem; padding: 0;}}
.pr-names ul {{list-style: none; margin: 0 !important; padding: 0 !important;}} .pr-names li {{margin: 0 !important; padding: .55rem 0 !important; border-top: 1px solid {c["line"]}; font-size: var(--text);}} .pr-names summary {{cursor: pointer; color: {c["accent"]}; font-weight: 500; padding: .6rem 0; border-top: 1px solid {c["line"]};}} .pr-names [open] summary {{display: none;}}
@media (max-width: 640px) {{
  .pr-now {{display: flex; flex-direction: column; align-items: stretch;}} .pr-tests {{order: 1;}} .pr-says .pr-luck {{margin-bottom: .9rem; font-size: var(--small); line-height: 1.4;}} .pr-now .sg-pills label {{min-height: 44px;}}
  .pr-score > div {{grid-template-columns: minmax(0, 1fr) 4.4rem 2.9rem; gap: .5rem; min-height: 54px; padding: .4rem 0;}} .pr-score > :is(.market, .pr-same, .head) {{padding: 0;}} .pr-score > .head {{padding-bottom: .3rem;}} .pr-on {{display: grid;}} .pr-on a {{text-align: center;}} .pr-score b {{font-size: var(--text);}} .pr-pick summary {{padding: .35rem .45rem .35rem .7rem; gap: .2rem; font-size: var(--table);}} .pr-score > .market, .pr-score > div.pr-same {{min-height: 42px;}} .pr-score .market > :first-child {{padding-left: .6rem; gap: .5rem;}}
  .pr-over {{min-height: 0; margin-top: .7rem;}} .pr-line, .pr-line.named {{margin: 1rem 0 1.6rem 2.5rem;}} .pr-line .ends {{display: none;}} .pr-line img {{height: 215px;}}
  .pr-table {{font-size: var(--small);}} .pr-table tr > :first-child {{width: 25%;}} .pr-table.two, .pr-table.two :is(thead, tbody, th, td) {{display: block;}} .pr-table.two tr {{display: grid; grid-template-columns: 1fr 1fr; border-bottom: 1px solid {c["line"]};}} .pr-table.two tbody tr:last-child {{border: 0;}} .pr-table.two :is(td, th) {{border: 0; text-align: left; padding: .3rem .4rem .5rem;}} .pr-table.two tr > :first-child {{grid-column: 1 / -1; width: auto; padding: .5rem .4rem 0;}} .pr-table.two thead th:first-child {{display: none;}} .pr-table.two thead th {{padding-top: .5rem;}} .pr-table :is(td, th) {{padding: .5rem .35rem;}} .pr-names {{grid-template-columns: minmax(0, 1fr); gap: .8rem;}} .pr-names h3 {{margin: 0;}} .pr-names .both {{order: -1;}}
}}
</style>""")


def _chooser(names, place, metrics):
    """The name of one, which opens a list of the others. Every line is a link, so it works before the page's code has arrived."""
    kept = names[1 - place]
    link = lambda name: baskets_page.pair_address(*((name, kept) if place == 0 else (kept, name)))
    lines = "".join(f'<a href="{link(name)}" target="_self"{" aria-current=page" if name == names[place] else ""}>{picture(name)}<span>{write(shown_name(name))}<small>{write(STRATEGY_WORDS[name])}</small></span><em>{percent(metrics.at[name, f"last{YEARS[-1]}"], 1)}</em></a>' for name in PRESETS if name != kept)
    return f'<div class="pr-pick"><details name="pr-pick"><summary style="--color: {COLORS[place]}" aria-label="{write(shown_name(names[place]))}, choose another"><span>{write(shown_name(names[place]))}<small>{write(STRATEGY_WORDS[names[place]])}</small></span></summary><div class="pr-list"><p><span>Strategy</span><span>A Year, {YEARS[-1]} Years</span></p>{lines}</div></details></div>'


def _spans(texts, tag="div"):
    """One text for each span of years. The page's style shows that of the pressed button, so no code has to arrive first."""
    return "".join(f'<{tag} class="pr-span" data-years="{years}">{text}</{tag}>' for years, text in zip(YEARS, texts))


def _draw_now(names, record, shared, count):
    """Which of the two earned more, which fell further and how many stocks they share, with one chart."""
    decade, everyone = record["decade"], [*names, backtest.BENCHMARK]
    daily = []
    for years in YEARS:
        start = max(decade.index.searchsorted(decade.index[-1] - pd.DateOffset(years=years), side="right") - 1, 0)  # as strategy_test.last_years counts them
        values = decade[everyone].iloc[start:]
        daily.append(values / values.iloc[0] * AMOUNT)
    grown = [[round(one[name].iloc[-1]) for name in everyone] for one in daily]
    fell = [[round(-baskets.deepest_fall(one[name]).share * 100) for name in everyone] for one in daily]
    buttons = "".join(f'<label><input type="radio" name="pr-years" value="{years}"{" checked" if years == YEARS[-1] else ""}>{years} Year{"" if years == 1 else "s"}</label>' for years in YEARS)

    def cells(at):
        figure = lambda text, best: f'<b class="better">{text}</b>' if best == at else f"<b>{text}</b>"
        return (f'<div>{_spans([figure(f"${some[at]:,}", better(some[:2])) for some in grown])}</div>'
                f'<div>{_spans([figure(f"{"−" if some[at] else ""}{some[at]}%", better(some[:2], low=True)) for some in fell])}</div>')

    failed, passed = early(names, record["metrics"]), [baskets_page._passed(record["metrics"].loc[name]) for name in names]
    score = (f'<div class="head"><span>Green: Better of the Two</span><span>${AMOUNT:,} Became</span><span>Worst Fall</span></div>'
             + "".join(f"<div>{_chooser(names, at, record["metrics"])}{cells(at)}</div>" for at in (0, 1))
             + f'<div class="market"><span><i class="line" style="background: {baskets_page.NASDAQ_LINE}"></i>S&amp;P 500</span>{cells(2)}</div>'
             + f'<div class="pr-same"><span>Stocks They Share Today</span><b>{shared} of {count}</b></div>'
             )
    tests = (f'<div class="pr-same"><span>Checks Passed{f"<small>{write(failed)}</small>" if failed else ""}</span><b>{passed[0]} and {passed[1]} of {len(ASKED)}</b></div>')
    says = _spans([write(answer(names, one[:2], two[:2], years)) for one, two, years in zip(grown, fell, YEARS)], "span")
    market = _spans([write(against_market(names, one, two)) for one, two in zip(grown, fell)], "span")
    return (f'<div class="pr-now"><div class="pr-says"><p class="sg-answer">{says}</p><p class="pr-luck">{market} A test on past prices, not real trades.</p></div>'
            f'<div><div class="sg-pills" role="group" aria-label="Years to compare">{buttons}</div><div class="pr-score">{score}</div></div><div class="pr-score pr-tests">{tests}</div>'
            f'<div class="pr-grown"><p class="pr-over">${AMOUNT:,} Over Time </p><p class="sg-read" data-read aria-live="polite">{baskets_page.READ}</p>{_spans([_chart(names, one, years) for one, years in zip(daily, YEARS)])}</div>{baskets_page._growth(decade[everyone])}</div>')


def _apart(places, gap):
    """Heights from the top in percent, moved so that no two names cover each other."""
    order, moved = sorted(range(len(places)), key=lambda at: places[at]), list(places)
    for above, below in zip(order, order[1:]):
        moved[below] = max(moved[below], moved[above] + gap)
    over = max(max(moved) - 100, 0)
    return [place - over for place in moved]


def _chart(names, daily, years):
    lines = [(name, shown_name(name), color) for name, color in zip(names, COLORS)] + [(backtest.BENCHMARK, "S&P 500", baskets_page.NASDAQ_LINE)]
    wide, tall, last = 640, 250, len(daily) - 1
    low, high = daily.min().min() * .94, daily.max().max() * 1.06
    step = next(size for size in (1_000, 2_000, 5_000, 10_000, 20_000, 50_000, 100_000, 200_000, 500_000) if (high - low) / size < 4.5)
    marks = [AMOUNT, *(mark for mark in range(step, int(high) + 1, step) if mark >= low and abs(mark - AMOUNT) > (high - low) / 14)]
    y = lambda value, box=tall: small_candles.place(value, low, high, box, 0)
    drawn = "".join(f'<path d="M0 {y(mark):.1f}H{wide}" stroke="{look.LIGHT["line"]}" vector-effect="non-scaling-stroke"/>' for mark in marks)
    for name, _, color in reversed(lines):
        points = " ".join(f"{at / last * wide:.1f},{y(value):.1f}" for at, value in baskets_page._some(daily[name], max(len(daily) // 250, 1)))
        drawn += f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{1.6 if name == backtest.BENCHMARK else 2.2}" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" preserveAspectRatio="none">{drawn}</svg>'
    title = f"${AMOUNT:,} in {lines[0][1]}, {lines[1][1]} and the S&P 500 since {daily.index[0]:%B %Y}"
    beside = "".join(f'<span style="top: {y(mark, 100):.1f}%">${mark // 1000}k</span>' for mark in marks)
    along = "".join(f'<span class="{kind}"{f" style=left:{at / last:.1%}" if not kind else ""}>{daily.index[at]:%b %Y}</span>' for at, kind in ((0, "start"), (round(last / 2), ""), (last, "end")))
    ends = "".join(f'<span style="top: {place:.1f}%">{write(said)}</span>' for (_, said, _), place in zip(lines, _apart([y(daily[name].iloc[-1], 100) for name, _, _ in lines], 6)))
    return f'<div class="pr-line named" {baskets_page._reader([[name, color, 2] for name, _, color in lines], low, high, years=years)}>{look.svg_image(svg, title)}<div class="up">{beside}</div><div class="along">{along}</div><div class="ends">{ends}</div></div>'


def _draw_more(names, groups):
    heads = "".join(f'<th scope="col" style="box-shadow: inset 0 3px {color}">{write(shown_name(name))}</th>' for name, color in zip(names, COLORS))
    cells = lambda row: "".join(f'<td{" class=better" if row.better == at else ""}>{value}</td>' for at, value in enumerate(row.values))
    lines = lambda some: "".join(f'<tr><th scope="row">{row.title}</th>{cells(row)}{"" if row.market is None else f"<td>{row.market}</td>"}</tr>' for row in some)
    table = lambda some: f'<table class="pr-table{" two" if some[0].market is None else ""}"><thead><tr><th></th>{heads}{"" if some[0].market is None else "<th scope=col>S&amp;P 500</th>"}</tr></thead><tbody>{lines(some)}</tbody></table>'
    with blocks.block("more", "More to Compare"):
        st.html("".join(f"<details{'' if at else ' open'}><summary>{title}</summary>{table(some)}</details>" for at, (title, some) in enumerate(groups) if some))


def _draw_shared(names, record, lists, both):
    stocks = baskets_page._companies()
    alone = [[ticker for ticker in one if ticker not in both] for one in lists]

    def lines(tickers, first):
        items = [f"<li>{name}</li>" for name in baskets_page._names_of(tickers, stocks)]
        rest = f'<details><summary>{len(items) - first} More</summary><ul>{"".join(items[first:])}</ul></details>' if len(items) > first else ""
        return f'<ul>{"".join(items[:first]) or "<li>None</li>"}</ul>{rest}'

    def everything():
        st.html(f'<div class="pr-names"><div><h3>Only in {write(shown_name(names[0]))}</h3>{lines(alone[0], FIRST)}</div><div class="both"><h3>In Both</h3>{lines(both, MANY)}</div>'
                f'<div><h3>Only in {write(shown_name(names[1]))}</h3>{lines(alone[1], FIRST)}</div></div>')

    def first():
        free = {ticker for one in lists for ticker in one[:baskets_page.NAMED]}  # those that each strategy's own page names to everybody

        def some(tickers):
            named = baskets_page._names_of([ticker for ticker in tickers if ticker in free], stocks)
            rest = len(tickers) - len(named)
            return (", ".join(named) + (f" and {rest} more" if rest else "") if named else f"{rest} stock{'' if rest == 1 else 's'}") if tickers else "None"

        parts = ((f"Only in {write(shown_name(names[0]))}", alone[0], ""), ("In Both", both, "both"), (f"Only in {write(shown_name(names[1]))}", alone[1], ""))
        st.html('<div class="pr-names">' + "".join(f'<div class="{kind}"><h3>{title}</h3>{some(tickers)}</div>' for title, tickers, kind in parts) + "</div>")

    with blocks.block("shared", "The Stocks They Hold"):
        members.part("shared", f"See All {len(both) + len(alone[0]) + len(alone[1])} Stocks", "Those in both, and those that only one of them holds.", everything, first)
        st.html('<p class="pr-on">' + "".join(f'<a href="strategies?pick={quote(name)}" target="_self">See {write(shown_name(name))} in Full</a>' for name in names) + "</p>")


def draw_pair(names, record, c):
    _draw_style(c)
    day = max(record["holdings"][names[0]])
    lists = [record["holdings"][name][day] for name in names]
    both = [ticker for ticker in lists[0] if ticker in lists[1]]
    with blocks.block("pair"):
        st.html('<h1 class="page-title">Compare Two Strategies</h1>')
        backtest_view.draw_tabs(backtest_view.COMPARE_TAB)
        st.html(_draw_now(names, record, len(both), len(lists[0])))
        visitor_tools.draw_growth_script()
    _draw_shared(names, record, lists, both)
    _draw_more(names, rows(names, record))
    st.html(f'<p class="bk-note small">Prices through {baskets_page._until()}, with dividends and trading costs, before taxes. Past results can be luck. This is not advice for you.</p>')
