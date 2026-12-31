"""The returns side of the Compare page: stocks and funds against a benchmark, and an index built from them."""

import html

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import indian_markets
import price_signals as signals
import tables
import tool_data as data
import tool_look
from portfolio_health import short_name
from compare_view import MOST, draw_picks, draw_style, draw_tabs

STARTS = {"us": {"AAPL": None, "MSFT": None, "GOOGL": None}, "in": {"TCS.NS": None, "TITAN.NS": None, "RELIANCE.NS": None}}
PERIODS = {"3M": 3, "6M": 6, "1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120, "20Y": 240}  # as on Charts, so that a phone shows them all
INDEX_NAME = "Your Picks"
EQUAL, SIZE, OWN = "Same Amount", "By Size", "My Own"
BENCHMARKS = {"us": {
    "SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq-100 (QQQ)", "DIA": "Dow 30 (DIA)", "IWM": "Small Companies (IWM)",
    "VTI": "Whole US Market (VTI)", "VT": "Whole World (VT)", "AGG": "US Bonds (AGG)", "GLD": "Gold (GLD)",
}, "in": {"NIFTYBEES.NS": "Nifty 50 (NIFTYBEES)", "GOLDBEES.NS": "Gold (GOLDBEES)"}}


def read_holdings(text, known):
    """{ticker: weight or None} from an address such as NVDA:40,AMD:60. Anything unusable is skipped."""
    out = {}
    for part in text.upper().split(","):
        ticker, _, weight = part.strip().partition(":")
        if ticker in known and ticker not in out:
            try:
                number = float(weight)
            except ValueError:
                number = None
            out[ticker] = number if number is not None and 0 < number <= 1000 else None
    return dict(list(out.items())[:MOST])


def write_holdings(tickers, weights=None):
    return ",".join(f"{t}:{weights[t]:g}" if weights else t for t in tickers)


def price_window(names, period, load=data.load_bars):
    """Daily closes of the names, dividends included, for the chosen stretch up to the last close."""
    closes = {name: load(name) for name in dict.fromkeys(names)}
    table = pd.DataFrame({name: bars["close"] for name, bars in closes.items() if len(bars)})
    return table[table.index >= table.index[-1] - pd.DateOffset(months=PERIODS[period])] if len(table) else table


def draw_lines(values, focus, benchmark, market, colors):
    """What 100 became: the main line first, then the benchmark under its plain name, then the rest."""
    order = dict.fromkeys([focus, benchmark, *values])
    tool_look.growth_chart(values[list(order)].rename(columns={benchmark: market}).rename(columns=countries.short), colors, "return_lines", country_choice.current().sign, height=340, amounts=False)


def difference(values, prices, benchmark, market, weights, main):
    """Where the lead over the market, or the lag, came from, in one or two sentences. With several picks it is the one that
    moved the result the most, held against the same picks without it. With one, it is the month in which it gained or lost
    the most against the market. Empty where the two are nearly level. values is what 100 became."""
    after = values.iloc[-1] / values.iloc[0] - 1
    gap = after[main] - after[benchmark]
    if abs(gap) < .005:
        return ""
    moved_by = lambda change: f"{change:+.1%}".replace("-", "\u2212")
    ahead = lambda points: "about level with" if abs(points) < .005 else f"{abs(points) * 100:,.1f} points {'ahead of' if points > 0 else 'behind'}"
    if len(weights) > 1:
        parts = (weights / weights.sum()) * (after[weights.index] - after[benchmark])
        most = parts.idxmax() if gap > 0 else parts.idxmin()
        rest = weights.drop(most)
        without = signals.build_index(prices[rest.index], rest)
        without = without.iloc[-1] / without.iloc[0] - 1
        others = countries.short(rest.index[0]) if len(rest) == 1 else "the others"
        return (f"{countries.short(most)} {'helped' if gap > 0 else 'hurt'} the most: it returned {moved_by(after[most])}. "
                f"Without it, {others} would have been {ahead(without - after[benchmark])} the {market}.")
    ends = values[[main, benchmark]].groupby(values.index.to_period("M")).last()
    if len(ends) < 5:  # in three months a month says little
        return ""
    moved = pd.concat([values[[main, benchmark]].iloc[:1].set_axis(["start"]), ends.set_axis(ends.index.astype(str))]).pct_change().iloc[1:]
    apart = moved[main] - moved[benchmark]
    when = apart.idxmax() if gap > 0 else apart.idxmin()
    return f"Its {'best' if gap > 0 else 'worst'} month against the {market} was {pd.Period(when):%B %Y}: {moved_by(moved.at[when, main])}, against {moved_by(moved.at[when, benchmark])}."


def own_weights(tickers):
    """The table where people type weights. Returns {ticker: percent}, or None while it can't be used."""
    saved = st.session_state["return_weights"]
    even = round(100 / len(tickers), 1)
    start = pd.DataFrame({"Holding": tickers, "Weight": [saved.get(t) or even for t in tickers]})
    # The key names the holdings, so adding one starts a fresh table instead of shifting old edits.
    edited = st.data_editor(
        start, hide_index=True, disabled=["Holding"], key="weights_" + "_".join(tickers), row_height=36, width=320,
        column_config={"Weight": st.column_config.NumberColumn(min_value=0.0, max_value=1000.0, format="%.1f%%", required=True)},
    )
    weights = {t: float(w) for t, w in zip(edited["Holding"], edited["Weight"]) if pd.notna(w) and w > 0}
    total = sum(weights.values())
    if not weights:
        st.info("Give at least one holding a weight above zero.")
        return None
    if abs(total - 100) > 0.5:
        st.caption(f"These add up to {total:.0f}%, so they're scaled to 100%.")
    return weights


def draw_years(names, benchmark, focus, weights):
    chosen = data.closes_of([*names, benchmark], "monthly", "fund_monthly")
    years = signals.yearly_table(chosen)
    if weights:
        held = [t for t in weights if t in years]
        share = pd.Series(weights)[held] / sum(weights[t] for t in held)
        years.insert(0, INDEX_NAME, (years[held] * share).sum(axis=1, skipna=False))
    years = years.iloc[::-1].dropna(how="all")
    current = chosen.index[-1]
    years.index = [f"{year} So Far" if year == current.year and current.month < 12 else str(year) for year in years.index]
    tables.draw(
        (years * 100).rename(columns=countries.short).rename_axis("Year").reset_index(), hide_index=True, row_height=36, placeholder="n/a",
        column_config={name: st.column_config.NumberColumn(format="%+.1f%%") for name in years.columns.map(countries.short)},
    )
    note = f"Through {current:%B %Y}, dividends included."
    if weights:
        note += f" {INDEX_NAME} goes back to its weights at the start of each year here, unlike in the chart, so the two differ a little."
    st.caption(note)


def draw_returns_page(colors):
    table, funds = data.scan_table(), data.load("fund_list")
    names = {**table["company"].to_dict(), **(dict(zip(funds["ticker"], funds["name"])) if len(funds) else indian_markets.FUNDS)}
    country, kept = country_choice.current(), country_choice.stored("kept_returns")
    benchmarks = BENCHMARKS[country.code]
    if st.session_state.get("return_benchmark", country.benchmark) not in benchmarks:  # picked in another country
        for key in ("return_picks", "return_benchmark"):
            st.session_state.pop(key, None)
    unknown = data.unknown_in("hold", names)  # before the address is written again
    if "return_picks" not in st.session_state:
        asked = read_holdings(st.query_params.get("hold", ""), names)
        chosen = asked if st.query_params.get("hold") else st.session_state.get(kept, STARTS[country.code])
        st.session_state["return_picks"] = [t for t in chosen if t in names]
        st.session_state["return_weights"] = {t: w for t, w in chosen.items() if w}
        if asked and any(asked.values()):
            st.session_state["return_method"] = OWN
        wanted = st.query_params.get("against", country.benchmark).upper()
        st.session_state["return_benchmark"] = wanted if wanted in benchmarks else country.benchmark
    st.session_state.setdefault("return_method", EQUAL)

    draw_style(colors)
    tool_look.head("Compare", "What stocks and funds returned, against the market.")
    draw_tabs("Returns", st.session_state["return_picks"])
    block = blocks.block("result")
    with block:
        data.say_unknown(unknown)
        tickers = draw_picks(
            "return_picks", sorted(names), lambda t: f"{countries.short(t)}, {names[t]}", "Stock or Fund",
            lambda: st.selectbox("Compare With", list(benchmarks), key="return_benchmark", format_func=lambda name: f"vs. {benchmarks[name].partition(' (')[0]}", label_visibility="collapsed"),
        )
        benchmark = st.session_state["return_benchmark"]
        with st.container(key="tl_pills_period"):
            period = st.segmented_control("Period", list(PERIODS), default="1Y", required=True, key="return_period", label_visibility="collapsed")
        if not tickers:
            st.info("Pick at least one stock or fund to start.")
            return
    prices = price_window([*tickers, benchmark], period)
    long_enough = [t for t in prices if prices[t].notna().sum() >= 0.9 * len(prices) and prices[t].iloc[:3].notna().any()]
    held = [t for t in tickers if t in long_enough]
    left_out = [t for t in tickers if t not in long_enough]
    if left_out:
        block.caption(f"Not trading for the whole period, so left out: {', '.join(map(countries.short, left_out))}.")
    if not held or benchmark not in long_enough:
        block.info("These don't have prices for the whole period. Pick a shorter one.")
        return
    values = signals.growth_of_100(prices[long_enough])
    with block:
        answer, own_index = st.container(), st.container()  # the index is chosen below the chart that shows it

    weights, method = None, st.session_state["return_method"]
    if len(tickers) > 1:
        with own_index, st.expander("Change the Amounts"):
            with st.container(key="tl_pills_method"):
                method = st.segmented_control("Weights", [EQUAL, SIZE, OWN], required=True, key="return_method", label_visibility="collapsed")
            if method == OWN:
                weights = own_weights(tickers)
            elif method == SIZE:
                sizes = table["marketCap"].reindex(tickers).dropna()
                weights = (sizes / sizes.sum() * 100).to_dict()
                if len(sizes) < len(tickers):
                    st.caption("Funds have no company size, so they're left out of the index.")
            else:
                weights = dict.fromkeys(tickers, 100 / len(tickers))
    st.session_state[kept] = {t: (weights or {}).get(t) if method == OWN else None for t in tickers}
    own = weights if method == OWN and weights and set(weights) == set(tickers) else None
    st.query_params["hold"] = write_holdings(tickers, own)
    st.query_params["against"] = benchmark
    usable = pd.Series({t: w for t, w in (weights or {}).items() if t in held}, dtype=float)
    if len(usable) > 1:
        values[INDEX_NAME] = signals.build_index(prices[long_enough].loc[values.index], usable)

    choices = [name for name in values if name != benchmark] or [benchmark]
    default = INDEX_NAME if INDEX_NAME in choices else choices[0]
    results = signals.performance(values)
    gap = results["return"] - results.at[benchmark, "return"]
    gap[benchmark] = float("nan")  # nothing is ahead of itself
    market = benchmarks[benchmark].partition(" (")[0]
    if default != benchmark:
        verb = "beat" if gap[default] > 0 else "trailed"
        how = {EQUAL: "In equal amounts", SIZE: "Weighed by company size", OWN: "With your weights"}[method]
        who = INDEX_NAME if default == INDEX_NAME else countries.short(default)
        months = PERIODS[period]
        span = f"{months} Months" if months < 12 else f"{months // 12} {'Year' if months == 12 else 'Years'}"
        answer.html(f'<h2 class="block-title">{html.escape(who)} {verb.title()} {"" if market in ("Gold", "US Bonds", "Small Companies") else "the "}{html.escape(market)}</h2>'
                   f'<p class="block-note">What {country.sign}100 became in {span.lower()}{f", {how[0].lower()}{how[1:]}" if default == INDEX_NAME else ""}: {abs(gap[default]) * 100:,.{0 if abs(gap[default]) >= 1 else 1}f} points {"ahead" if gap[default] > 0 else "behind"}. {html.escape(difference(values, prices[long_enough].loc[values.index], benchmark, market, usable, default))}</p><dl class="tl-two">'
                   + "".join(f"<div><dt>{html.escape(name)}</dt><dd{" class=ahead" if column == default and gap[default] > 0 else ""}>{country.sign}{values[column].iloc[-1]:,.0f}<small>{results.at[column, 'return'] * 100:+.1f}%</small></dd></div>" for name, column in ((who, default), (market, benchmark))) + "</dl>")
    with answer:
        draw_lines(values, default, benchmark, market, colors)

    with blocks.block("numbers", "The Numbers", f"Returns, how far each is ahead of or behind the {market}, and how rough the ride was."):
        number, against = st.column_config.NumberColumn, f"vs. {market}"
        shown = pd.DataFrame({
            "Name": [market if name == benchmark else countries.short(name) for name in results.index], "Return": results["return"] * 100, against: gap * 100,
            "Yearly Swings": results["volatility"] * 100, "Worst Fall": results["worstFall"] * 100,
            "Company": [countries.short(name) if name == benchmark else "Together" if name == INDEX_NAME else short_name(names.get(name, "")) for name in results.index],
        }).sort_values("Return", ascending=False)
        styled = shown.style.apply(lambda row: ["font-weight: 600; background-color: " + colors["tint"] if row["Name"] == INDEX_NAME else ""] * len(row), axis=1)
        styled = styled.map(lambda gap: "" if pd.isna(gap) or abs(gap) < .05 else f"color: {colors['up'] if gap > 0 else '#cf2b2b'}", subset=[against])
        tables.draw(styled, hide_index=True, under={"Name": "Company"}, row_height=36, placeholder="\u2013", column_config={
            "Return": number(format="%+.1f%%", help="Over the whole period, dividends included"),
            against: number(format="%+.1f%%", help=f"Percentage points ahead of or behind the {market}"),
            "Yearly Swings": number(format="%.1f%%", help="Volatility per year"),
            "Worst Fall": number(format="%.1f%%", help="Largest drop from a peak within the period"),
        })
        with st.expander("Show Each Year"):
            draw_years(tickers, benchmark, default, dict(usable) if len(usable) > 1 else None)
        note = "Your Picks are bought on the first day and never traded again. " if INDEX_NAME in values else ""
        if method == SIZE:
            note += "It uses today's company sizes, which favors past winners. "
        st.html(f'<p class="tl-note">{note}You picked these knowing how they did, so beating the market here proves little. To share your list, copy the page\'s address.</p>')
        blocks.words([
            ("Return", "How much the value rose or fell, with dividends"), ("Yearly Swings", blocks.explain("Volatility")),
            ("Worst Fall", "The largest drop from a high point"), (INDEX_NAME, "All of them held together, as if they were one fund"),
        ])
