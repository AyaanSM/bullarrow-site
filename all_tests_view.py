"""All Tests, the last tab of the Strategies page: every strategy that was ever tested, also the ones that failed.

First the five checks and how many passed each. Then one table, with a button for those that passed all, some or none. A press on a line
opens its chart, its figures and its checks. What professionals ask for, and the long notes, stand in tabs at the end. The figures come from backtest_view.load_results().
"""

import streamlit as st

import backtest_engine as backtest
import backtest_view as tests
import basket_view as page
import blocks
import members
import site_chart
import strategy_test
import tool_data as data
import visitor_tools
from basket_view import percent, write
from settings import PRESETS

BESIDE = {backtest.BENCHMARK: "S&P 500", tests.EVERYTHING: tests.EVERYTHING}  # the lines beside each strategy in its chart
ALL = len(strategy_test.CHECKS)
SHORT = dict(zip(strategy_test.CHECKS, (  # the checks in plain words, the same above the table and behind each line
    f"Ahead of the S&P 500 up to {strategy_test.SPLIT.year}",
    f"Ahead again since {strategy_test.SPLIT.year + 1}",
    "Still ahead after higher costs",
    "Still ahead when it trades later",
    "Also ahead from 2012 to 2017",
), strict=True))


def groups(metrics, names):
    """[(title, a few words, the names in it)], the best first. In each, those that passed more checks stand higher, then those with the higher return."""
    passed = {name: page._passed(metrics.loc[name]) for name in names}
    order = sorted(names, key=lambda name: (-passed[name], -metrics.at[name, "cagr"]))
    return [
        ("Passed All", "all", [name for name in order if passed[name] == ALL]),
        ("Passed Some", "some", [name for name in order if 0 < passed[name] < ALL]),
        ("Passed None", "none", [name for name in order if not passed[name]]),
    ]


def headline(metrics, names):
    """(what the tests found, whether luck could explain it)"""
    count = len(groups(metrics, names)[0][2])
    sure = (metrics.loc[names, "tStatVsSPY"] >= tests.LUCK_LIMIT).sum()
    return (f"We tested {len(names)} strategies. {f'Only {count}' if count else 'None'} passed every check.",
            f"{sure} had a lead too large for luck alone." if sure else "No lead was large enough to rule out luck.")


def _lead(row, market):
    points = round((row["cagr"] - market["cagr"]) * 100, 1)
    return f"{'+' if points > 0 else chr(0x2212) if points < 0 else ''}{abs(points):.1f}"


def _figures(row, market):
    split = strategy_test.SPLIT.year
    cells = lambda one: "".join(f"<td>{percent(one[key], digits)}</td>" for key, digits in (("cagr", 1), ("firstReturn", 1), ("secondReturn", 1), ("maxDrawdown", 0)))
    return (f'<table class="at-figures"><thead><tr><th>Return a Year</th><th>All</th><th>To {split}</th><th>Since {split + 1}</th><th>Worst Fall</th></tr></thead>'
            f'<tbody><tr><th scope="row">Strategy</th>{cells(row)}</tr><tr><th scope="row">S&amp;P 500</th>{cells(market)}</tr></tbody></table>')


def _checks(row, market):
    numbers = tests.check_numbers(row, market)
    lines = "".join(f'<li class="{"yes" if row[key] else "no"}"><b>{write(title)}</b><span>{"Yes" if row[key] else "No"}. {write(numbers[key])}</span></li>' for key, title in SHORT.items())
    return f'<ul class="at-checks">{lines}</ul>'


def _line(name, metrics, values):
    """A line of the list, and behind it everything about one strategy."""
    row, market = metrics.loc[name], metrics.loc[backtest.BENCHMARK]
    passed = page._passed(row)
    link = f'<a class="sg-open" href="strategies?pick={page.quote(name)}" target="_self">Open This Strategy</a>' if name in PRESETS else ""
    return (f'<details class="at-one"><summary><span class="at-name"><b>{write(tests.plain_name(name))}</b><small class="at-what">{write(tests.about_strategy(name))}</small><small class="at-count">{passed} of {ALL} checks</small></span><span class="at-return{" up" if row["cagr"] > market["cagr"] else ""}">{percent(row["cagr"], 1)}</span>'
            f'<span class="at-lead{" up" if row["cagr"] > market["cagr"] else ""}">{_lead(row, market)}</span><span class="at-fell">{percent(row["maxDrawdown"])}</span><span class="at-passed">{passed} of {ALL}</span></summary>'
            f'<div class="sg-top"><div><p class="at-about">{write(tests.about_strategy(name))}</p>{_figures(row, market)}{_checks(row, market)}{link}</div><div>{page._chart(name, values, 12, BESIDE, "All", later=True)}</div></div></details>')


def _market(metrics):
    row = metrics.loc[backtest.BENCHMARK]
    return f'<div class="at-row at-market"><span class="at-name"><b>S&amp;P 500</b></span><span class="at-return">{percent(row["cagr"], 1)}</span><span class="at-lead">–</span><span class="at-fell">{percent(row["maxDrawdown"])}</span><span class="at-passed">–</span></div>'


def _choices(name, options, label):
    """Buttons that show one part and hide the others. They are plain choices of a form, so they work without a script; page.js keeps the one
    that is chosen because of the name. options: [(key, words, count or None)], the first one is chosen."""
    buttons = "".join(f'<input type="radio" name="rs-{name}" value="{key}" id="{name}-{key}"{"" if at else " checked"}><label for="{name}-{key}">{words}{"" if count is None else f" <b>{count}</b>"}</label>' for at, (key, words, count) in enumerate(options))
    return f'<div class="at-pick at-pick-{name}" role="radiogroup" aria-label="{label}">{buttons}</div>'


def _list(metrics, values, found):
    """The table and its three buttons."""
    choices = _choices("tests", [(kind, title.replace("Passed ", "<span>Passed </span>"), len(names)) for title, kind, names in found], "Checks passed")
    rows = "".join(f'<div class="at-group at-{kind}">{"".join(_line(name, metrics, values) for name in names)}</div>' for _, kind, names in found)
    return (f'<div class="at-list" data-shared>{choices}'
            f'<div class="at-row at-heads"><span class="at-name">Strategy</span><span class="at-return">Return a Year</span><span class="at-lead">Points Ahead</span><span class="at-fell">Worst Fall</span><span class="at-passed">Checks Passed</span></div>'
            f'{_market(metrics)}{rows}{page._growth(values, BESIDE)}</div>')


def _five(metrics, names):
    """The five checks, and how many strategies passed each."""
    lines = ""
    for key, title in SHORT.items():
        passed = int(metrics.loc[names, key].sum())
        lines += f'<li><b>{write(title)}</b><span><strong>{passed}</strong> of {len(names)}<em> passed</em></span><i aria-hidden="true"><i style="width: {passed / len(names):.0%}"></i></i></li>'
    return f'<ol class="at-five">{lines}</ol>'


def draw_style(c):
    st.html(f"""<style>
.at-five {{list-style: none; counter-reset: five; display: grid; grid-template-columns: repeat({ALL}, minmax(0, 1fr)); gap: 0 1.6rem; margin: .3rem 0 0 !important; padding: 0 !important;}} .at-five li {{counter-increment: five; display: flex; flex-direction: column; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.35;}}
.at-five li > b {{flex: 1; font-weight: 600;}} .at-five li > b::before {{content: counter(five) ". ";}} .at-five span {{margin: .5rem 0 .4rem; color: {c["muted"]}; font-size: var(--table);}} .at-five strong {{color: {c["ink"]}; font-weight: 700;}} .at-five li > i {{display: block; height: 6px; border-radius: 3px; background: {c["line"]};}} .at-five i i {{display: block; height: 100%; border-radius: 3px; background: {c["mark"]};}}
.at-pick {{display: flex; gap: .5rem; margin: 0 0 .6rem;}} .at-pick input {{position: absolute; width: 1px; height: 1px; margin: 0; opacity: 0;}} .at-pick label {{display: flex; align-items: center; justify-content: center; gap: .35rem; min-height: 40px; padding: 0 1rem; border: 1px solid #c9cfcc; border-radius: 999px; font-size: var(--text); white-space: nowrap; cursor: pointer;}} .at-pick label b {{color: {c["muted"]}; font-weight: 500;}}
.at-pick input:checked + label {{border-color: {c["accent"]}; background: {c["tint"]}; color: {c["accent"]};}} .at-pick input:checked + label b {{color: inherit;}} .at-pick input:focus-visible + label {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.at-group {{display: none;}} {", ".join(f".at-list:has(#tests-{kind}:checked) .at-{kind}" for kind in ("all", "some", "none"))} {{display: block;}} .at-count {{display: none !important;}}
.at-five em {{font-style: normal;}} .st-key-experts_charts .at-figures tbody tr > * {{font-weight: 400 !important;}} {", ".join(f".st-key-block_experts:not(:has({wanted}:checked)) :is(.st-key-experts_{key}, div:has(> .st-key-experts_{key}))" for key, wanted in (("figures", "#experts-figures"), ("charts", "#experts-charts"), ("held", "#experts-held"), ("limits", "#experts-limits"), ("one", ":is(#experts-charts, #experts-held)")))} {{display: none !important;}} /* the box around each too, or it leaves a gap */
.at-row, .at-one > summary {{display: grid; grid-template-columns: minmax(0, 1fr) 8rem 8rem 7rem 9rem 1.2rem; gap: 0 .8rem; align-items: center; padding: .55rem .8rem; border-bottom: 1px solid {c["line"]}; font-size: var(--text); font-variant-numeric: tabular-nums;}}
.at-row > :not(.at-name), .at-one > summary > :not(.at-name) {{text-align: right;}} .at-heads {{color: {c["muted"]}; font-size: var(--small);}} .at-market {{background: {page.GRAY}; font-weight: 600;}} .at-name b {{font-weight: 600;}} .at-name small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .at-row .at-return, .at-one .at-return {{font-weight: 600;}} :is(.at-lead, .at-return).up {{color: {c["up"]}; font-weight: 600;}}
.at-list summary {{list-style: none; cursor: pointer;}} .at-list summary::-webkit-details-marker {{display: none;}} .at-list summary::after {{content: ""; justify-self: end; width: 7px; height: 7px; margin: -4px .2rem 0 0; border: solid {c["muted"]}; border-width: 0 1.6px 1.6px 0; transform: rotate(45deg);}} .at-list details[open] > summary::after {{transform: rotate(225deg); margin-top: 4px;}} .at-list summary:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.at-one > summary:hover {{background: {page.GRAY};}} .at-one[open] {{border-bottom: 1px solid {c["line"]};}} .at-one[open] > summary {{border-bottom: 0;}}
.at-one > .sg-top {{margin: 0; padding: .3rem .8rem 1.4rem;}} .at-about {{margin: 0 0 .8rem !important;}} .at-figures {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .at-figures :is(th, td) {{border: 0; border-top: 1px solid {c["line"]}; padding: .4rem 0; text-align: right; font-weight: 400;}} .at-figures tr > :first-child {{text-align: left;}} .at-figures thead th {{border: 0; color: {c["muted"]}; font-size: var(--small);}} .at-figures tbody tr:first-child {{font-weight: 600;}} .at-figures tbody tr:first-child > * {{font-weight: 600;}}
.at-checks {{list-style: none; margin: 1rem 0 0 !important; padding: 0 !important;}} .at-checks li {{position: relative; margin: 0 0 .55rem !important; padding: 0 0 0 1.6rem !important; font-size: var(--table); line-height: 1.4;}} .at-checks b {{display: block; font-weight: 600;}} .at-checks span {{color: {c["muted"]};}} .at-checks li::before {{position: absolute; left: 0; font-weight: 700;}} .at-checks .yes::before {{content: "✓"; color: {c["up"]};}} .at-checks .no::before {{content: "×"; color: {c["muted"]};}}
@media (max-width: 640px) {{
  .at-row, .at-one > summary {{grid-template-columns: minmax(0, 1fr) 4.2rem 3.6rem 1rem; padding: .5rem 0; min-height: 48px;}} .at-what, .at-lead, .at-passed {{display: none !important;}} .at-count {{display: block !important;}} .at-market {{padding-inline: .7rem 0;}} .at-five {{display: block;}} .at-five li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 .8rem; align-items: center; min-height: 40px; border-bottom: 1px solid {c["line"]};}} .at-five li:last-child {{border: 0;}} .at-five li > b {{font-weight: 400;}} .at-five span {{margin: 0;}} .at-five em {{display: none;}} .at-five li {{font-size: var(--table);}} .at-five li > i {{display: none;}} .at-pick label {{flex: 1 1 auto; min-height: 44px; padding: 0 .5rem;}} .at-pick-tests span {{display: none;}} .at-pick-tests::before {{content: "Passed"; align-self: center; color: {c["muted"]}; font-size: var(--small);}} .at-pick-experts {{display: grid; grid-template-columns: 1fr 1fr;}} .st-key-experts_figures .stDataFrame {{max-height: 440px !important;}} /* half a line shows that there is more */ .at-figures tr > :not(:first-child) {{padding-left: .5rem;}} .at-figures thead th {{white-space: normal; line-height: 1.2; vertical-align: bottom;}} .at-heads {{line-height: 1.2;}} .at-heads {{min-height: 0;}} .at-one > .sg-top {{padding: .2rem 0 1.2rem;}} .at-one > .sg-top > div:last-child {{order: -1;}} .at-one .sg-open {{justify-content: center; margin-right: 0;}}
  .st-key-block_tests .block-note {{display: none;}}
}}
@media (min-width: 641px) {{
  .at-about {{display: none;}} /* it stands under the name there */
}}
</style>""")


def draw_backtest(colors):
    try:
        results = tests.load_results()
        coverage = tests.load_coverage(tests.COVERAGE_FILE.stat().st_mtime_ns)
    except FileNotFoundError:
        st.info("**No backtest data yet.** Run `python fetch_backtest_data.py` to create it.")
        return

    values, metrics = results["values"], results["metrics"]
    names = sorted(results["holdings"], key=lambda name: -metrics.loc[name, "cagr"])
    found, (text, luck) = groups(metrics, names), headline(metrics, names)
    page.draw_style(colors)
    draw_style(colors)
    with blocks.block("intro"):
        st.html('<h1 class="page-title">Strategies</h1>')
        tests.draw_tabs(tests.RESULTS_TAB)
        st.html(f'<div class="sg-said"><p class="sg-answer">{write(text)}</p><p class="sg-quiet">Every result is here, also the failures. {write(luck)}</p></div>')
    with blocks.block("checks", "The Five Checks", f"How many of the {len(names)} strategies passed each. Written down before any test was run."):
        st.html(_five(metrics, names))
    with blocks.block("tests", "The Results", "Press a strategy for its chart, its figures and its checks. Those that passed the most stand first."):
        st.html(_list(metrics, values, found) + f'<p class="bk-note small">Tests on past prices from {values.index[0]:%B %Y} to {values.index[-1]:%B %Y}, with dividends and trading costs, before taxes. Not real trades. '
                "Some companies that failed or were bought are missing, which can flatter the results.</p>")
        visitor_tools.draw_growth_script()
    with blocks.block("experts", "For Professionals"):
        st.html('<span id="professionals" style="display: block; scroll-margin-top: 9rem;"></span>' + _choices("experts", [("figures", "All Figures", None), ("charts", "Charts and Risk", None), ("held", "Past Holdings", None), ("limits", "Limits", None)], "For professionals"))
        with st.container(key="experts_figures"):
            tests.draw_table(metrics)
            blocks.words([
                ("S&P 500", "About 500 of the largest US companies. Its results here are those of SPY, a fund that follows it"),
                ("Trend", "How much a stock rose over the past twelve months, leaving out the latest one"),
                ("Worst Drop", "The largest fall from a high point"),
                ("t-stat", "How sure the test can be that a gap wasn't luck. Between -2 and 2, it could easily be luck"),
                ("Equal-Weight S&P 500", "Owning the same amount of every stock in the index"),
            ])
        with st.container(key="experts_one"):  # one choice for both tabs
            chosen = st.selectbox("Strategy", names, key="backtest_preset", format_func=tests.plain_name)
        with st.container(key="experts_charts"):
            _draw_one(chosen, results, colors)
        with st.container(key="experts_held"):
            members.part("held", "See What It Held After Every Quarter", "The stocks of every strategy since 2017, and its daily values to download.", lambda: tests._draw_held(chosen, results["holdings"][chosen], values))
        with st.container(key="experts_limits"):
            st.markdown(f"Most strategies buy their top {tests.TOP_N} S&P 500 stocks in equal amounts and refresh them every quarter, using only prices and SEC filings that were already out.")
            tests.draw_limits(coverage, len(names))


def _draw_one(chosen, results, colors):
    values, metrics = results["values"], results["metrics"]
    shown = values[[chosen, *BESIDE]].rename(columns=tests.plain_name)
    st.markdown(f"**Growth of ${tests.STARTING_AMOUNT:,}**")
    site_chart.lines(shown * tests.STARTING_AMOUNT, colors, "backtest_growth", height=420, digits=0, candles=True)
    st.caption(site_chart.CANDLES_NOTE)
    st.markdown("**Drop from the Previous High**")
    site_chart.lines(backtest.drawdown(shown) * 100, colors, "backtest_falls", unit="%", together=False, height=300, candles=True)
    tests.draw_expert_figures(metrics.loc[chosen], metrics.loc[backtest.BENCHMARK])
    waits = " and ".join(str(days) for days in strategy_test.WAITS)
    st.caption(
        f"In the checks, trading later means one and two months later, or {waits} trading days for a strategy that trades every month. "
        "The allowance is there because companies that failed or were bought are missing from free price data. It is how much "
        "owning every stock in our data beat RSP, a real fund that owns the S&P 500 in equal amounts. "
        "Strategies that only own funds need none."
    )
