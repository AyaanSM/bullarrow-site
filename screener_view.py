"""The Strategies page: the tested strategies of basket_view.py and, below one, its rules on today's figures.
A country without tests has a list of the strategies with the stocks that match. Changing the rules, the full list and the closer looks are each a tap away, so that newcomers aren't met by all of it.

Only drawing happens here; the filters, scores and correlations are in screener_engine.py.
"""

import html
from typing import NamedTuple

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import backtest_view
import basket_view
import blocks
import countries
import country_choice
import live_test
import live_test_page
import members
import scan_engine
import scans_view
import screener_engine as engine
import stock_view
import strategy_pair_view
import strategy_update_view
import tables
import tool_data
import wording
from forensic_view import draw_red_flags, flag_labels
from look import svg_image
from settings import (
    CORRELATION_LIMIT, CORRELATION_STOCKS, DE_OFF, DEFAULT_PRESET, FUNDAMENTAL, GROWTH_OFF, KINDS, PE_OFF, PRESETS, ROE_OFF, STRATEGY_WORDS, THEME_STOCKS, THEMES, shown_name,
)
from usage import count_event

PARAM = "pick"  # what an address calls the strategy it opens
FLAG_STOCKS = 20  # how many of the top stocks the Red flags view opens with
CONTROL_KEYS = [key for key in PRESETS[DEFAULT_PRESET] if key not in ("about", "kind", "rank_by", "shortlist")]
WEIGHTS = {"w_val": "Value", "w_qual": "Quality", "w_growth": "Growth", "w_risk": "Low Risk"}
VIEWS = ["Valuation", "Diversification", "Red Flags"]
COLUMNS = ("Forward P/E", "Return on Equity", "Operating Margin", "Revenue Growth")
PRICE_COLUMNS = ("6-Month Return", "1-Year Return", "Volatility", "Forward P/E")  # for the technical strategies
FEW_COLUMNS, FEW_PRICE_COLUMNS = ("Return on Equity", "Operating Margin", "Forward P/E"), ("6-Month Return", "1-Year Return")  # beside the stocks it buys
# What a strategy that goes by one figure ranks by: a short name, how to show it, and what it means.
FIGURES = {
    "fcfYield": ("Cash Yield", "%.1f%%", "Free cash flow over a year as a share of what the whole company is worth. Higher is better"),
    "revenueGrowth": ("Sales Growth", "%.0f%%", "Latest quarter against the same quarter a year earlier. Higher is better"),
    "halfTrend": ("Six-Month Trend", "%.0f%%", "How much the price rose over six months, leaving out the latest one, with dividends"),
    "yearTrend": ("Twelve-Month Trend", "%.0f%%", "How much the price rose over twelve months, leaving out the latest one, with dividends"),
    "smoothTrend": ("Smoothness", "%.1f", "The twelve-month trend divided by how much the price swings. Higher is a steadier climb"),
    "volatility": ("Volatility", "%.0f%%", "How much the price swings over a year. Lower is calmer"),
}
LISTED_TWINS = 3  # look-alikes named for each stock in the list


# ---------------------------------------------------------------- the visitor's choices
# They live in the session, so the Portfolio page and the stock pages use the same strategy.

def apply_preset():
    for key in CONTROL_KEYS:
        st.session_state[key] = PRESETS[st.session_state["preset"]][key]


def choose_preset():
    apply_preset()
    name = st.session_state["preset"].replace(" / ", " ").replace(" ", "-").lower()
    count_event(f"preset-{name}")


def start_with(preset):
    """Open a strategy as it comes, with no leftover sector or ticker choices."""
    st.session_state["sectors"] = st.session_state["tickers"] = []
    st.session_state["preset"] = preset
    choose_preset()


def choose(preset):
    """Open a strategy with a press on this page. It gets the strategy's own address, which the fast site has ready."""
    st.query_params[PARAM] = preset
    start_with(preset)


def open_from_address():
    """A link such as ?pick=Deep Value opens that strategy. Rules that a visitor changed since then stay as they are."""
    asked = st.query_params.get(PARAM)
    if asked is None and st.session_state.get("strategy_address"):  # the browser's Back button, as app.py clears this on other pages
        asked = DEFAULT_PRESET
    st.session_state["strategy_address"] = st.query_params.get(PARAM)
    if asked in PRESETS and st.session_state.get("preset") != asked:
        start_with(asked)


def reset_everything():
    asked = st.query_params.get(PARAM)
    st.session_state["preset"] = asked if asked in PRESETS else DEFAULT_PRESET
    st.session_state["sectors"] = []
    st.session_state["tickers"] = []
    apply_preset()


class Screen(NamedTuple):
    preset: str
    filters: dict
    weights: list
    universe: pd.DataFrame  # every stock, scored, best first
    ranked: pd.DataFrame  # those in the chosen sectors and tickers, in the strategy's own order
    passing: pd.DataFrame  # those that also pass every rule


def run_screen(stocks):
    """Score and filter every stock with the visitor's current choices."""
    state = st.session_state
    if "preset" not in state:
        reset_everything()
    for name in ("sectors", "tickers"):  # a visit that began at the option strategies has a preset and not these
        state.setdefault(name, [])
    filters = {
        "max_pe": None if state["max_pe"] == PE_OFF else state["max_pe"],
        "max_de": None if state["max_de"] == DE_OFF else state["max_de"],
        "min_roe": None if state["min_roe"] == ROE_OFF else state["min_roe"] / 100,
        "min_rev_growth": None if state["min_growth"] == GROWTH_OFF else state["min_growth"] / 100,
        "require_positive_fcf": state["fcf"],
        "sp500_only": state["sp500"] and country_choice.current() is countries.US, "core_only": not state["small"],
    }
    weights = [state[key] for key in WEIGHTS]
    ranked = universe = engine.compute_composite_score(stocks, *weights)
    rank_by, shortlist = PRESETS[state["preset"]]["rank_by"], PRESETS[state["preset"]]["shortlist"]
    if rank_by:
        ranked = engine.rank_by_figure(ranked, rank_by)
    if not state["small"]:
        ranked = ranked[engine.in_core(ranked)]
    if state["sectors"]:
        ranked = ranked[ranked["sector"].isin(state["sectors"])]
    if state["tickers"]:
        ranked = ranked[ranked["ticker"].isin(state["tickers"])]
    passing = engine.apply_hard_filters(ranked, **filters)
    if shortlist:
        figure, count = shortlist
        first = engine.rank_by_figure(passing, figure) if figure else engine.compute_composite_score(passing, *weights)
        passing = passing[passing["ticker"].isin(first["ticker"].head(count))]
    return Screen(state["preset"], filters, weights, universe, ranked, passing)


# ---------------------------------------------------------------- strategy and rules

def draw_style(c):
    blocks.draw_pick_style(c)
    st.html(f"""
<style>

/* On a computer the list of strategies stands beside the results */
.st-key-strategy_grid {{gap: .4rem;}}

/* Each rule shows its limit and opens to change it */
.st-key-rules {{gap: .5rem;}}
.st-key-rules button {{border-radius: 999px; min-height: 2.25rem; padding: .2rem .9rem;}}

.outcome p {{color: {c["muted"]}; font-size: var(--text); line-height: 1.55; margin: 0; max-width: 46em;}}
.outcome p b {{color: {c["ink"]}; font-weight: 500;}}

@media (max-width: 1000px) {{
  .st-key-strategy_split > * > [data-testid="stHorizontalBlock"] {{flex-wrap: wrap;}} /* too narrow for two */
  .st-key-strategy_split > * > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{min-width: 100%;}}
}}
</style>
""")


def load_record():
    """The tests of every strategy, or None if they haven't been run on the visitor's market."""
    if not country_choice.current().tested_strategies:
        return None
    try:
        return backtest_view.load_results()
    except FileNotFoundError:
        return None


def _draw_card(name):
    """One strategy to pick, in a few words."""
    number, chosen = list(PRESETS).index(name), st.session_state["preset"] == name
    blocks.pick_line(number, shown_name(name), STRATEGY_WORDS[name], "", chosen, choose, args=(name,), disabled=chosen, picture=basket_view.picture(name))


def draw_strategies():
    """Every strategy at once, for a country where they weren't tested. The USA has basket_view.py."""
    best = [next(name for name, rules in PRESETS.items() if rules["kind"] == kind) for kind in KINDS]
    chosen = st.session_state["preset"]
    with blocks.block("pick", f"{len(PRESETS)} Strategies to Choose From", "Pick one to see its stocks."):
        with st.container(key="strategy_grid"):
            for name in [*best, *(name for name in PRESETS if name not in best)]:
                _draw_card(name)
        st.markdown(f"**{shown_name(chosen)}:** {tool_data.words(PRESETS[chosen]['about'])}")


# ---------------------------------------------------------------- how it would have done

def rules_changed():
    preset = PRESETS[st.session_state["preset"]]
    return any(st.session_state[key] != preset[key] for key in CONTROL_KEYS)


# ---------------------------------------------------------------- the rules

def universe_label():
    sectors, tickers = st.session_state["sectors"], st.session_state["tickers"]
    if not sectors:
        label = "All Sectors"
    else:
        label = sectors[0] if len(sectors) == 1 else f"{len(sectors)} Sectors"
    if st.session_state["sp500"] and country_choice.current() is countries.US:
        label = "S&P 500 Only" if not sectors else f"S&P 500, {label}"
    elif st.session_state["small"]:
        label = "All Companies" if not sectors else f"All Companies, {label}"
    if tickers:
        label += f", {len(tickers)} {'ticker' if len(tickers) == 1 else 'tickers'}"
    return label


def draw_rules(stocks):
    """Each control gets its value here as well as from the session. Otherwise it can show its lowest value, and a touch goes on from there."""
    state = st.session_state
    with st.container(horizontal=True, key="rules", vertical_alignment="center"):
        off = state["max_pe"] == PE_OFF
        with st.popover("Any P/E" if off else f"P/E Up to {state['max_pe']}", key="rule_pe"):
            st.slider("Highest Forward P/E", 5, PE_OFF, value=state["max_pe"], key="max_pe")
            st.caption(f"Price divided by next year's expected profit. Lower is cheaper. {PE_OFF} turns this off.")
        off = state["max_de"] == DE_OFF
        with st.popover("Any Debt" if off else f"Debt Up to {state['max_de']:.1f}x Equity", key="rule_de"):
            st.slider("Highest Debt to Equity", 0.0, DE_OFF, step=0.1, format="%.1fx", value=state["max_de"], key="max_de")
            st.caption(f"Borrowed money compared with what the owners have in the business. {DE_OFF:.0f}x turns this off.")
        off = state["min_roe"] == ROE_OFF
        with st.popover("Any Return on Equity" if off else f"Return on Equity {state['min_roe']}%+", key="rule_roe"):
            st.slider("Lowest Return on Equity", ROE_OFF, 50, format="%d%%", value=state["min_roe"], key="min_roe")
            st.caption(f"Yearly profit as a share of the owners' money. Higher is better. {ROE_OFF}% turns this off.")
        off = state["min_growth"] == GROWTH_OFF
        with st.popover("Any Growth" if off else f"Sales Growth {state['min_growth']}%+", key="rule_growth"):
            st.slider("Lowest Revenue Growth", GROWTH_OFF, 50, format="%d%%", value=state["min_growth"], key="min_growth")
            st.caption(f"Latest quarter against the same quarter a year earlier. {GROWTH_OFF}% turns this off.")
        with st.popover("Positive Cash Flow" if state["fcf"] else "Any Cash Flow", key="rule_fcf"):
            st.toggle("Positive Free Cash Flow Only", value=state["fcf"], key="fcf")
            st.caption("Cash left after running the business and paying for equipment.")
        with st.popover(universe_label(), key="rule_universe"):
            if country_choice.current() is countries.US:
                st.toggle("S&P 500 Companies Only", value=state["sp500"], key="sp500")
            small = int((~engine.in_core(stocks)).sum())
            if small and not state["sp500"]:
                st.toggle(f"Include {small:,} Smaller and Foreign Companies", value=state["small"], key="small", help="Most trade less and have more gaps in their figures. No strategy here was tested on them.")
            st.multiselect("Sectors", sorted(stocks["sector"].unique()), key="sectors", placeholder="All Sectors")
            st.multiselect(
                "Only These Tickers", sorted(stocks["ticker"]), key="tickers", placeholder="Search ticker or company",
                format_func=tool_data.name_of(),
            )
        rank_by = PRESETS[state["preset"]]["rank_by"]
        if rank_by:
            with st.popover(f"Ranked by {FIGURES[rank_by][0]}", key="rule_rank", icon=":material/sort:"):
                st.markdown(f"{FIGURES[rank_by][2]}.")
                shortlist = PRESETS[state["preset"]]["shortlist"]
                if shortlist:
                    st.markdown(f"Only the {shortlist[1]} stocks with the best {FIGURES[shortlist[0]][0].lower()} are ranked.")
                st.caption(f"This strategy goes by one figure. To mix several, pick a strategy with score weights, such as {shown_name('Balanced GARP')}.")
        else:
            with st.popover("Score Weights", key="rule_weights", icon=":material/tune:"):
                shares = engine.normalize_weights(*(state[key] for key in WEIGHTS))
                for (key, name), share in zip(WEIGHTS.items(), shares):
                    st.slider(f"{name}: {share:.0%} of the score", 0, 100, value=state[key], key=key)
                st.caption("How much each strength counts. The shares always add up to 100%.")
        if rules_changed() or state["sectors"] or state["tickers"]:
            st.button("Undo My Changes", on_click=undo_changes, type="tertiary")


def undo_changes():
    st.session_state["sectors"] = st.session_state["tickers"] = []
    apply_preset()


# ---------------------------------------------------------------- what the screen found

def pair_name(pair):
    return " and ".join(html.escape(countries.short(ticker)) for ticker in (pair.ticker_a, pair.ticker_b))


def draw_outcome(screen, pairs):
    """How many stocks fit, and whether the first ones are really different, right above the list."""
    count, compared = len(screen.passing), min(CORRELATION_STOCKS, len(screen.passing))
    text = f"<b>{count:,} of {len(screen.ranked):,} stocks</b> {'passes' if count == 1 else 'pass'} its rules, and these fit best."
    if compared > 1:
        text += (f" No two of the top {compared} move closely together." if pairs.empty
                 else f" <b>{pair_name(pairs.iloc[0])}</b> move so alike that owning both is close to one bet.")
    st.html(f'<div class="outcome"><p>{text}</p></div>')


def describe_overlap(compared, pairs):
    """The headline and detail of the Diversification view."""
    if pairs.empty:
        return [f"Your Top {compared}", "go their own way."], "No two of them rise and fall closely together."
    closest = pairs.iloc[0]
    count = len(pairs)
    return [f"{count} {'pair' if count == 1 else 'pairs'} in your top {compared}", f"{'moves' if count == 1 else 'move'} together."], (
        f"<b>{pair_name(closest)}</b> rise and fall together so often "
        "that owning both is close to making the same bet twice."
    )


def order_by_links(tickers, pairs):
    """Order the tickers so that linked ones sit next to each other."""
    links = {ticker: set() for ticker in tickers}
    for pair in pairs.itertuples():
        links[pair.ticker_a].add(pair.ticker_b)
        links[pair.ticker_b].add(pair.ticker_a)
    ordered = []

    def visit(ticker):
        if ticker not in ordered:
            ordered.append(ticker)
            for other in sorted(links[ticker], key=tickers.index):
                visit(other)

    for ticker in tickers:
        visit(ticker)
    return ordered


def herd_picture(scanned, passing, pairs, c):
    """Every scanned stock as a dot, with the top picks outside the herd and lines between look-alikes."""
    if len(passing) < 2 or len(scanned) < 50:
        return ""  # too few dots to say anything

    # A sunflower spiral packs the dots evenly. Sorting by ticker keeps each stock in one place.
    stocks = scanned.sort_values("ticker")
    index = np.arange(len(stocks))
    radius, angle = 108 * np.sqrt((index + 0.5) / max(len(stocks), 1)), index * 2.39996
    x, y = 122 + radius * np.cos(angle), 132 + radius * np.sin(angle)
    passes = stocks["ticker"].isin(passing["ticker"]).to_numpy()
    size = float(np.clip(108 / np.sqrt(max(len(stocks), 1)) * 1.15, 2.4, 9))

    def dots(chosen, color):
        # One path of zero-length round strokes is far lighter than a thousand circles.
        path = "".join(f"M{a:.0f} {b:.0f}h0" for a, b in zip(x[chosen], y[chosen]))
        return f'<path d="{path}" stroke="{color}" stroke-width="{size:.1f}" stroke-linecap="round"/>'

    top = order_by_links(passing["ticker"].head(CORRELATION_STOCKS).tolist(), pairs)
    turn = np.linspace(-np.pi / 2, 1.5 * np.pi, len(top), endpoint=False)
    spots = {t: (402 + 88 * np.cos(a), 132 + 88 * np.sin(a)) for t, a in zip(top, turn)}
    lines = "".join(
        '<line x1="{:.0f}" y1="{:.0f}" x2="{:.0f}" y2="{:.0f}"/>'.format(*spots[p.ticker_a], *spots[p.ticker_b])
        for p in pairs.itertuples()
    )
    names = ""
    for ticker, a in zip(top, turn):
        left, high = spots[ticker]
        names += f'<circle cx="{left:.0f}" cy="{high:.0f}" r="8" fill="{c["mark"]}"/>'
        anchor = "middle" if abs(np.cos(a)) < 0.2 else "start" if np.cos(a) > 0 else "end"
        names += (
            f'<text x="{left + 15 * np.cos(a):.0f}" y="{high + 19 * np.sin(a) + 4.5:.0f}" '
            f'text-anchor="{anchor}">{html.escape(countries.short(ticker))}</text>'
        )
    caption = f"Each dot is a stock, and dark ones pass. On the right: the top {len(top)}."
    if len(pairs):
        caption += " A line joins two that move together."
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 264" fill="none">'
        f'{dots(~passes, c["herd"])}{dots(passes, c["mark"])}'
        f'<g stroke="{c["mark"]}" stroke-width="2.5" stroke-opacity=".75">{lines}</g>'
        f'<g fill="{c["hero_text"]}" font-size="13" font-weight="600" font-family="system-ui, sans-serif">{names}</g></svg>'
    )
    alt = f"{len(passing)} of {len(scanned)} stocks pass, and {len(pairs)} pairs of the top {len(top)} move together"
    return f"<figure>{svg_image(svg, alt)}<figcaption>{caption}</figcaption></figure>"



def find_twins(tickers, prices, most=None):
    """For each ticker, name the others in the list that it is highly correlated with, the closest first.

    most limits how many are named. The rest are counted.
    """
    matrix = engine.compute_correlation_matrix(prices, tickers)
    twins = {ticker: [] for ticker in tickers}
    for pair in engine.flag_concentration_risk(matrix, CORRELATION_LIMIT).itertuples():
        twins[pair.ticker_a].append(pair.ticker_b)
        twins[pair.ticker_b].append(pair.ticker_a)
    def named(others):
        return ", ".join(map(countries.short, others[:most])) + (f" and {len(others) - most} more" if most and len(others) > most else "")

    return [named(twins[ticker]) for ticker in tickers]


def notice(title, body):
    st.html(f'<div class="notice"><b>{html.escape(title)}</b> {body}</div>')


def build_shortlist(top, prices):
    """Every metric with units in the headers, used for the table and the CSV download."""
    country = country_choice.current()
    size, unit = scan_engine.company_unit(country), "$B" if country is countries.US else "₹ crore"
    table = pd.DataFrame({
        "Rank": range(1, len(top) + 1),
        "Ticker": top["ticker"].map(countries.short).to_numpy(),
        "Company": top["company"].to_numpy(),
        "Sector": top["sector"].to_numpy(),
        "Score": top["compositeScore"].to_numpy(),
        "Value": top["valueScore"].to_numpy(),
        "Quality": top["qualityScore"].to_numpy(),
        "Growth": top["growthScore"].to_numpy(),
        "Low Risk": top["riskScore"].to_numpy(),
        "Forward P/E": top["forwardPE"].round(1).to_numpy(),
        "Trailing P/E": top["trailingPE"].round(1).to_numpy(),
        "PEG": top["pegRatio"].round(2).to_numpy(),
        "P/B": top["priceToBook"].round(1).to_numpy(),
        "Debt/Equity (x)": top["debtToEquity"].round(2).to_numpy(),
        "ROE (%)": (top["returnOnEquity"] * 100).round(1).to_numpy(),
        "Op. Margin (%)": (top["operatingMargins"] * 100).round(1).to_numpy(),
        "Rev. Growth (%)": (top["revenueGrowth"] * 100).round(1).to_numpy(),
        f"FCF ({unit})": (top["freeCashflow"] / size).round(2).to_numpy(),
        f"Market Cap ({unit})": (top["marketCap"] / size).round(1).to_numpy(),
        "Beta": top["beta"].round(2).to_numpy(),
        "Div. Yield (%)": (top["dividendYield"] * 100).round(2).to_numpy(),
        "Moves With": find_twins(top["ticker"].tolist(), prices),
    })
    flags = flag_labels(top["ticker"])
    if flags is not None:
        table["Red Flags"] = flags
    return table


AUDIT_PROMPT = """\
The attached CSV is a stock shortlist from a quantitative screener. The figures come from Yahoo \
Finance and may be late or wrong.

For each of the top 5 stocks, use its latest 10-K and 10-Q to:
1. Confirm revenue growth, return on equity, debt and free cash flow. Point out any figure that differs.
2. Compare net income with operating cash flow over the last three years.
3. Explain anything in the "Red Flags" column, then look for more: receivables or inventory growing faster than sales, unusual other income, \
share dilution, one-off gains, and changes of auditor or accounting policy.
4. Give the strongest argument against owning the stock.

Then look at the "Moves With" column and say which stocks amount to the same bet.
Cite the filing and section for every claim, and say so when you can't verify something."""



def label_positions(data, near_x, near_y):
    """Pick a side for each ticker label so that neighbors don't print over each other."""
    sides = ("top center", "middle right", "bottom center", "middle left")
    placed, positions = [], []
    for row in data.itertuples():
        neighbors = 0
        if row.label:
            neighbors = sum(
                abs(row.forwardPE - x) < near_x and abs(row.growth - y) < near_y for x, y in placed
            )
            placed.append((row.forwardPE, row.growth))
        positions.append(sides[neighbors % len(sides)])
    return positions


PASSES, FAILS = "Passes Your Filters", "Filtered Out"


def draw_scatter(ranked, passing, filters, c):
    """Plot the whole universe, with passing stocks in the accent color and the rest in gray."""
    data = ranked[
        (ranked["forwardPE"] > 0) & ranked["revenueGrowth"].notna() & (ranked["marketCap"] > 0)
    ].copy()
    data["passes"] = data["ticker"].isin(passing["ticker"])
    if not data["passes"].any():
        st.info("None of the passing stocks has both a forward P/E and revenue growth to plot.")
        return

    data["growth"] = data["revenueGrowth"] * 100
    data["cap"] = data["marketCap"].map(stock_view.dollars)
    data["name"] = data["ticker"].map(countries.short)
    data["status"] = np.where(data["passes"], PASSES, FAILS)

    # Fit the axes to the bulk of the passing stocks so a few extreme ones can't flatten the chart.
    shown = data[data["passes"]]
    usual = min(shown["forwardPE"].max(), shown["forwardPE"].quantile(0.95) * 1.5)
    x_end = max(usual, filters["max_pe"] or 0) * (1.35 if filters["max_pe"] else 1.1)
    y_start = min(shown["growth"].min(), 0) - 8
    y_end = max(min(shown["growth"].max(), shown["growth"].quantile(0.9) * 2), 20) * 1.18
    inside = data["forwardPE"].le(x_end) & data["growth"].between(y_start, y_end)
    filtered_outside = int((~inside & ~data["passes"]).sum())
    passing_outside = data[~inside & data["passes"]].sort_values("compositeScore", ascending=False)
    data = data[inside].sort_values("growth", ascending=False)

    top_tickers = set(passing["ticker"].head(CORRELATION_STOCKS))
    data["label"] = data["name"].where(data["ticker"].isin(top_tickers), "")
    data["side"] = label_positions(data, x_end * 0.07, (y_end - y_start) * 0.07)

    figure = px.scatter(
        data, x="forwardPE", y="growth", size="marketCap", color="status", text="label",
        color_discrete_map={PASSES: c["mark"], FAILS: c["faded"]}, category_orders={"status": [FAILS, PASSES]},
        size_max=44, height=560,
        custom_data=["name", "company", "sector", "cap", "compositeScore", "side"],
        labels={"forwardPE": "Forward P/E", "growth": "Revenue Growth (%)", "status": ""},
    )
    figure.update_traces(
        marker={"sizemin": 5, "opacity": 0.8, "line": {"width": 1.5, "color": c["surface"]}},
        hovertemplate=(
            "<b>%{customdata[0]}</b> %{customdata[1]}<br>%{customdata[2]}<br><br>Forward P/E %{x:.1f}<br>"
            "Revenue Growth %{y:.1f}%<br>Market Cap %{customdata[3]}<br>"
            "Score %{customdata[4]:.0f}<extra></extra>"
        ),
    )
    # With about a thousand filtered-out stocks, solid gray would bury the ones that pass.
    figure.update_traces(marker={"opacity": 0.35, "line": {"width": 0}}, selector={"name": FAILS})
    figure.for_each_trace(
        lambda trace: trace.update(textposition=[row[5] for row in trace.customdata])
    )

    if filters["max_pe"] is not None or filters["min_rev_growth"] is not None:
        figure.add_shape(
            type="rect", layer="below", x0=0, x1=filters["max_pe"] or x_end, y1=y_end,
            y0=y_start if filters["min_rev_growth"] is None else filters["min_rev_growth"] * 100,
            fillcolor=c["zone"], line_width=0,
            label={
                "text": "Inside your P/E and growth limits", "textposition": "top right",
                "font": {"color": c["muted"], "size": 13},
            },
        )
    figure.update_xaxes(range=[0, x_end], showgrid=False)
    figure.update_yaxes(range=[y_start, y_end], gridcolor=c["line"], zeroline=False)
    figure.update_layout(
        margin={"t": 40, "b": 10, "l": 10, "r": 10},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "itemsizing": "constant"},
    )
    blocks.draw_figure(figure)

    note = (
        "Higher and further left is better: faster growth at a lower price. Bubble size is market cap. "
        f"Labels mark the top {CORRELATION_STOCKS}."
    )
    if len(passing_outside):
        named = ", ".join(
            f"{stock.name} (P/E {stock.forwardPE:.1f}, growth {stock.growth:.0f}%)"
            for stock in passing_outside.head(5).itertuples()
        )
        more = len(passing_outside) - 5
        note += f" Passing but beyond the axes: {named}{f' and {more} more' if more > 0 else ''}."
    if filtered_outside:
        ending = "stock sits" if filtered_outside == 1 else "stocks sit"
        note += f" {filtered_outside} filtered-out {ending} beyond the axes."
    st.caption(note)


def draw_correlation(passing, matrix, pairs, c):
    """Heatmap of the top stocks, with a warning that names the pairs moving together."""
    if len(matrix) < 2:
        st.info("Correlation needs at least two passing stocks with price history. Loosen a filter.")
        return

    if pairs.empty:
        notice("No hidden overlap.", f"Every pair in the top {len(matrix)} is at or below {CORRELATION_LIMIT}.")
    else:
        listed = ", ".join(
            f"<b>{pair_name(pair)}</b> ({pair.correlation:.2f})"
            for pair in pairs.itertuples()
        )
        notice(
            "Concentration risk.",
            f"These pairs are above {CORRELATION_LIMIT}, so owning both adds less diversification "
            f"than it seems: {listed}.",
        )

    # Every stock matches itself perfectly, so the diagonal is left blank.
    cells = matrix.mask(np.eye(len(matrix), dtype=bool)).rename(index=countries.short, columns=countries.short)
    figure = px.imshow(
        cells, zmin=0, zmax=1, aspect="auto", height=540,
        color_continuous_scale=[c["surface"], c["heat"]], labels={"color": "Correlation"},
    )
    # The numbers are drawn by the browser, which also picks a color that shows on each cell. As annotations, 90 of them
    # took longer than the rest of the page.
    figure.update_traces(
        xgap=2, ygap=2, hoverongaps=False, hovertemplate="%{y} and %{x}: %{z:.2f}<extra></extra>",
        texttemplate="%{z:.2f}", textfont={"size": 11 if tables.on_phone() else 13},
    )
    if tables.on_phone():  # every cell holds its number, so the scale gives its room to them
        figure.update_layout(coloraxis_showscale=False)
    figure.update_xaxes(title=None, side="top", showgrid=False, ticks="")
    figure.update_yaxes(title=None, showgrid=False, ticks="")
    figure.update_layout(margin={"t": 30, "b": 10, "l": 10, "r": 10}, plot_bgcolor="rgba(0,0,0,0)")
    blocks.draw_figure(figure)

    note = "Correlation of daily returns over one year. 1 means lockstep. Zero or below has no shading."
    missing = [t for t in passing["ticker"].head(CORRELATION_STOCKS) if t not in matrix.columns]
    if missing:
        note += " Too little price history to compare: " + ", ".join(map(countries.short, missing)) + "."
    st.caption(note)


def draw_bought(passing, prices, preset):
    """The few stocks the strategy buys today, with only the figures that explain why."""
    table = tool_data.scan_table()
    bought = passing[passing["ticker"].isin(table.index)].head(backtest_view.TOP_N).set_index("ticker")
    text, number = st.column_config.TextColumn, st.column_config.NumberColumn
    lead = {"Rank": (pd.Series(range(1, len(bought) + 1), index=bought.index), number(width=60, help="1 fits the strategy best"))}
    rules, words = PRESETS[preset], []
    if rules["rank_by"]:
        name, pattern, meaning = FIGURES[rules["rank_by"]]
        lead[name] = (bought["rankedBy"] * (100 if "%%" in pattern else 1), number(format=pattern, width=130, help=meaning))
        words = [(name, meaning)]
    extra, flags = {}, flag_labels(bought.index.to_series())
    if flags is not None:
        extra["Red Flags"] = (pd.Series(list(flags), index=bought.index), text(width=105, help="Warning signs in the company's own reports"))
    extra["Moves With"] = (pd.Series([names or "None here" for names in find_twins(bought.index.tolist(), prices, 2)], index=bought.index), text(width=160, help="Stocks in this list that rise and fall on the same days"))
    columns = FEW_COLUMNS if rules["kind"] == FUNDAMENTAL else FEW_PRICE_COLUMNS
    tool_data.stock_table(table.loc[bought.index], columns, "strategy_bought", rows=len(bought), lead=lead, extra=extra)
    tool_data.explain(columns, "What the Columns Mean", [
        *words, ("Red Flags", "Warning signs in the company's own reports" + (" to the SEC" if country_choice.current().filings else "")),
        ("Moves With", "Stocks in this list that rise and fall on the same days, so owning both is close to one bet"),
    ])


def draw_list(passing, prices, preset):
    """Every passing stock with the Screener's filters and columns, best score first."""
    table = tool_data.scan_table()
    ranked = passing[passing["ticker"].isin(table.index)].set_index("ticker")
    place = pd.Series(range(1, len(ranked) + 1), index=ranked.index)
    text, number = st.column_config.TextColumn, st.column_config.NumberColumn
    lead = {
        "Rank": (place, number(width=60, help="Place by score. The strategy takes the top 20")),
        "Score": (ranked["compositeScore"], st.column_config.ProgressColumn(
            min_value=0, max_value=100, format="%.0f", width=120, color="primary", help="From 0 to 100. Higher is better",
        )),
    }
    rank_by, words = PRESETS[preset]["rank_by"], []
    score = "How the stock ranks on value, quality, growth and low risk, weighted as this strategy does, from 0 to 100"
    if rank_by:
        name, pattern, meaning = FIGURES[rank_by]
        shown = ranked["rankedBy"] * (100 if "%%" in pattern else 1)
        lead[name] = (shown, number(format=pattern, width=130, help=meaning))
        words, score = [(name, meaning)], f"How the stock's {name.lower()} ranks against the most-traded stocks, from 0 to 100. Higher is better"
    columns = COLUMNS if PRESETS[preset]["kind"] == FUNDAMENTAL else PRICE_COLUMNS
    twins = pd.Series(find_twins(ranked.index.tolist(), prices, LISTED_TWINS), index=ranked.index)
    extra = {"Moves With": (twins, text(
        width=190, help=f"Stocks in this list whose daily returns correlate above {CORRELATION_LIMIT}. "
                        "Holding several of them is closer to one large position than to a diversified portfolio.",
    ))}
    flags = flag_labels(ranked.index.to_series())
    if flags is not None:
        extra = {"Red Flags": (pd.Series(list(flags), index=ranked.index), text(
            width=150, help=tool_data.words("Accounting warning signs in the company's SEC filings. See Red flags below."),
        )), **extra}
    everyone = table if st.session_state["small"] else tool_data.core_table()
    scans_view.draw_found(
        everyone, table.loc[ranked.index], columns, "Score", False, "strategy", order=-place, lead=lead, extra=extra,
        words=[
            ("Score", score), *words,
            ("Red Flags", "Warning signs in the company's own reports" + (" to the SEC" if country_choice.current().filings else "")),
            ("Moves With", "Stocks in this list that rise and fall on the same days, so owning both is close to one bet"),
        ],
    )
    with st.popover("Check the Top 25 with AI", icon=":material/smart_toy:"):
        st.markdown("Download the top 25 with every figure, attach the file in Claude, Gemini or ChatGPT, then paste this prompt.")
        st.download_button(
            "Download the Top 25", build_shortlist(passing.head(25), prices).to_csv(index=False).encode("utf-8"),
            file_name="shortlist.csv", mime="text/csv", icon=":material/download:", on_click=count_event, args=("export-csv",),
        )
        st.code(AUDIT_PROMPT, language=None, wrap_lines=True)


def draw_empty_state():
    st.info(
        "**No stocks pass these rules.** Raise the P/E or debt limit, lower the return on equity or growth limit, "
        "or clear the sector and ticker boxes.",
        icon=":material/search:",
    )
    st.button("Reset Everything", on_click=reset_everything, type="primary")


def draw_closer(screen, prices, matrix, pairs, c, asked=False):
    """The list seen three other ways. asked says that the visitor came for one of them, so it is open."""
    passing = screen.passing
    with st.expander("Check Price, Overlap and Red Flags", expanded=asked):
        # Bound to the address, so that a link can open a view.
        valuation, diversification, flags = st.tabs(VIEWS, key="tab", bind="query-params")
        with valuation:
            draw_scatter(screen.ranked, passing, screen.filters, c)
        with diversification:
            compared = min(CORRELATION_STOCKS, len(passing))
            if len(matrix) > 1:
                finding, detail = describe_overlap(compared, pairs)
                lines = "".join(f"<span>{html.escape(line)}</span>" for line in finding)
                st.html(
                    f'<section class="hero"><div class="hero-text"><h2 class="finding">{lines}</h2><p>{detail}</p></div>'
                    f"{herd_picture(screen.ranked, passing, pairs, c)}</section>"
                )
            draw_correlation(passing, matrix, pairs, c)
        with flags:
            draw_red_flags(passing, FLAG_STOCKS)


def draw_matches(stocks, prices, screen, matrix, pairs, c, checked):
    """The stocks that match the rules on today's figures, for a country without tests."""
    passing, bought = screen.passing, min(backtest_view.TOP_N, len(screen.passing))
    title = f"The {bought} {'Stock That Matches' if bought == 1 else 'Stocks That Match'} Its Rules Today" if bought else "The Stocks That Match Its Rules Today"
    with blocks.block("stocks", title, "A place to start your own research, not advice to buy. Click a ticker or a name to open that stock's page." if bought else ""):
        if bought:
            draw_outcome(screen, pairs)
            draw_bought(passing, prices, screen.preset)
        else:
            draw_empty_state()
        draw_more(stocks, prices, screen, matrix, pairs, c, checked)


def draw_more(stocks, prices, screen, matrix, pairs, c, checked):
    """The rules, every stock that passes and the closer looks, each closed. checked says that the closer looks are on the page already."""
    found = not screen.passing.empty
    with st.expander("Change the Rules", expanded=not found):
        st.markdown("Click a rule to change it. The stocks above follow.")
        draw_rules(stocks)
    if found:
        with st.expander("See Every Stock That Passes"):
            draw_list(screen.passing, prices, screen.preset)
        if not checked:
            draw_closer(screen, prices, matrix, pairs, c)


def draw_today(stocks, prices, screen, matrix, pairs, c, checked):
    """Below a strategy: the same rules on today's figures, which a visitor can change."""
    passing = screen.passing
    with blocks.block("stocks", "The Same Rules on Today's Figures", "The strategy keeps its stocks until the next quarter ends. Between, prices and reports move, so others can match its rules. This isn't the list above."):
        if passing.empty:
            draw_empty_state()
        else:
            with st.expander("The Stocks That Match Its Rules Today", expanded=rules_changed()):
                draw_outcome(screen, pairs)
                draw_bought(passing, prices, screen.preset)
        draw_more(stocks, prices, screen, matrix, pairs, c, checked)
        draw_dates(stocks, prices)


def draw_dates(stocks, prices):
    st.caption(f"Prices through {prices.index.max():%B %d, %Y}. Ranks compare each stock with the {int(engine.in_core(stocks).sum()):,} in the big indexes or among the most traded.")


def draw_screener(stocks, prices, c):
    tool_data.renew_address("tab")
    draw_style(c)
    scans_view.draw_style(c)
    open_from_address()
    screen, record, country = run_screen(stocks), load_record(), country_choice.current()
    passing, asked = screen.passing, st.query_params.get(PARAM)
    # A link that names a view of the list came for that view, so it is open and shown before the rest.
    if "view_first" not in st.session_state:
        st.session_state["view_first"] = wording.title(st.query_params.get("tab", "")) in VIEWS
    first = st.session_state["view_first"] and not passing.empty
    with st.container(key="screener"):
        if record:
            basket_view.draw_style(c)
            strategy_update_view.draw_style(c)
            if (live := st.query_params.get("live")) in PRESETS and live_test.has_page():
                return live_test_page.draw(live)
            theme = st.query_params.get(basket_view.THEME)
            if theme in THEMES:
                themed = backtest_view.load_results(backtest_view.THEMED)
                return basket_view.draw_one(theme, THEME_STOCKS, themed, THEMES[theme])
            if asked not in PRESETS and not first:
                return basket_view.draw_themes() if st.query_params.get(basket_view.LIST) == basket_view.THEMES_LIST else basket_view.draw_all(record)
        matrix = engine.compute_correlation_matrix(prices, passing["ticker"].head(CORRELATION_STOCKS).tolist())
        pairs = engine.flag_concentration_risk(matrix, CORRELATION_LIMIT)
        if not record:
            with blocks.block("intro"):
                tool_data.page_title("Strategies", f"A strategy is a set of rules for picking stocks. Pick one to see the stocks that match its rules today. We tested these rules on US stocks only, so they have no track record for {country.name}.")
        if first:
            with blocks.block("closer", f"A Closer Look at {shown_name(screen.preset)}"):
                draw_closer(screen, prices, matrix, pairs, c, asked=True)
        if record:
            if other := strategy_pair_view.asked(st.query_params):
                return strategy_pair_view.draw_pair((screen.preset, other), backtest_view.load_results(), c)
            size = basket_view.asked_size()
            basket_view.draw_one(screen.preset, size, backtest_view.load_results(size))
            members.only("today", lambda: draw_today(stocks, prices, screen, matrix, pairs, c, first))
            return
        # With no results to show, the stocks stand beside the list
        with st.container(key="strategy_split"):
            left, right = st.columns([3, 5])
            with left:
                draw_strategies()
            with right:
                draw_matches(stocks, prices, screen, matrix, pairs, c, first)
        draw_dates(stocks, prices)
