"""The record of each tested strategy, for the Strategies page and others, and the parts of All Tests that professionals read (all_tests_view.py). Only drawing happens here.

fetch_backtest_data.py runs the tests and saves the results, because the prices behind them are too large for the app.
The math is in backtest_engine.py and the pass mark in strategy_test.py.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

import backtest_engine as backtest
import look
import strategy_test
import tables
import technical_engine as technical
import tool_data as data
import wording
from settings import ABOUT_TESTED, FEW, MANY, PRESETS, shown_name

DATA_DIR = Path(__file__).resolve().parent / "data"
VALUES_FILE = DATA_DIR / "strategy_values.csv.gz"
RESULTS_FILE = DATA_DIR / "strategy_results.csv"
HOLDINGS_FILE = DATA_DIR / "strategy_holdings.csv"
COVERAGE_FILE = DATA_DIR / "backtest_coverage.csv"
THEMED = "themes"
FILES = {  # by how many stocks each strategy owns. The baskets of ten hold only the strategies of the app
    MANY: (VALUES_FILE, RESULTS_FILE, HOLDINGS_FILE, DATA_DIR / "strategy_decade.csv.gz"),
    FEW: tuple(DATA_DIR / f"basket_{name}" for name in ("values.csv.gz", "results.csv", "holdings.csv", "decade.csv.gz")),
    THEMED: tuple(DATA_DIR / f"theme_{name}" for name in ("values.csv.gz", "results.csv", "holdings.csv", "decade.csv.gz")),
}
MARKETS_FILE = DATA_DIR / "market_returns.csv"

TOP_N = MANY
COST_BPS = strategy_test.COST_BPS
STARTING_AMOUNT = 10_000
LUCK_LIMIT = 2  # t-statistics inside +/-2 are what chance alone often produces
MARKET = "S&P 500"
STRATEGIES_TAB, COMPARE_TAB, THEMES_TAB, RESULTS_TAB = "Strategies", "Compare", "Themes", "All Tests"
LIST, THEMES_LIST = "list", "themes"  # in the address of the themes
EVERYTHING = "Equal-Weight S&P 500"


# The tests bought the class on the left. The site has a page only for the one on the right: the same company at nearly the same price.
OTHER_CLASS = {"GOOG": "GOOGL"}


@st.cache_data(show_spinner=False)
def _load(size, modified):
    values, results, picks, decade = FILES[size]
    holdings = {}
    for row in pd.read_csv(picks, keep_default_na=False, parse_dates=["date"]).itertuples():
        holdings.setdefault(wording.title(row.name), {})[row.date] = [OTHER_CLASS.get(ticker, ticker) for ticker in row.tickers.split()]
    daily = lambda path: pd.read_csv(path, index_col="date", parse_dates=["date"]).rename(columns=wording.title)
    return {
        "values": daily(values), "decade": daily(decade),
        "metrics": pd.read_csv(results, index_col="name").rename(index=wording.title), "holdings": holdings,
    }


def load_results(size=MANY):
    """values (daily, one column each), decade (the same over the last ten years, of those with a page), metrics (one row each) and holdings of every tested strategy and of SPY, with size stocks each,
    or of every theme for THEMED.

    Raises FileNotFoundError when the tests haven't been run.
    """
    return _load(size, tuple(path.stat().st_mtime_ns for path in FILES[size]))


@st.cache_data(show_spinner=False)
def _load_markets(modified):
    return pd.read_csv(MARKETS_FILE, index_col="name")


def load_markets():
    """What SPY and QQQ returned a year over the last years, to the last day of the tests."""
    return _load_markets(MARKETS_FILE.stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def load_coverage(modified):
    return pd.read_csv(COVERAGE_FILE, keep_default_na=False)


def plain_name(name):
    return MARKET if name == backtest.BENCHMARK else shown_name(name)


def years_ahead(values, name):
    """Return in each calendar year for a strategy and for SPY. The first and last years can be partial."""
    pair = values[[name, backtest.BENCHMARK]]
    closes = pd.concat([pair.iloc[[0]], pair.resample("YE").last()])
    yearly = closes.pct_change().iloc[1:]
    return yearly.set_axis(yearly.index.year)


def about_strategy(name):
    return (PRESETS[name]["about"] if name in PRESETS else ABOUT_TESTED[name]).rstrip(".") + "."


def draw_table(metrics):
    metrics = metrics.sort_values("cagr", ascending=False)
    spy = metrics.loc[backtest.BENCHMARK, "cagr"]
    checks = metrics[list(strategy_test.CHECKS)].sum(axis=1).astype(int)
    own = metrics.index.isin([backtest.BENCHMARK, EVERYTHING])
    split = strategy_test.SPLIT.year
    first, second = f"To End of {split}", f"Since {split + 1}"
    table = pd.DataFrame({
        "Strategy": [plain_name(name) for name in metrics.index],
        "Kind": metrics["kind"].to_numpy(),
        "Yearly Return": metrics["cagr"] * 100,
        "Against S&P 500": ((metrics["cagr"] - spy) * 100).where(metrics.index != backtest.BENCHMARK),
        first: metrics["firstReturn"] * 100,
        second: metrics["secondReturn"] * 100,
        "Worst Drop": metrics["maxDrawdown"] * 100,
        "Checks Passed": [None if skip else f"{'All ' if count == len(strategy_test.CHECKS) else ''}{count}" + (
            "" if count == len(strategy_test.CHECKS) else f" of {len(strategy_test.CHECKS)}") for count, skip in zip(checks, own)],
        "t-stat": metrics["tStatVsSPY"],
    })
    number = st.column_config.NumberColumn
    tables.draw(table, hide_index=True, placeholder="–", row_height=38, height=round(38 * 13.5), column_config={
        "Strategy": st.column_config.TextColumn(width=190),
        "Kind": st.column_config.TextColumn(width=110, help="Fundamental goes by company figures, technical by price alone, mixed by both"),
        "Yearly Return": number(format="%.1f%%", help="Average per year, dividends included"),
        "Against S&P 500": number(format="%+.1f pts", help="Yearly return minus the S&P 500's, in percentage points"),
        first: number(format="%.1f%%", help="Yearly return in the first period"),
        second: number(format="%.1f%%", help="Yearly return in the second period, kept aside to see whether a lead held up"),
        "Worst Drop": number(format="%.0f%%", help="The largest fall from a high point"),
        "t-stat": number(format="%.1f", help="Between -2 and 2, the gap to the S&P 500 could easily be luck"),
    })


def draw_limits(coverage, tried):
    first, last = coverage.iloc[0], coverage.iloc[-1]
    wide = [name for name, rules in PRESETS.items() if not rules["sp500"]]
    missing = sorted({
        name for names in coverage["missingCompanies"] for name in names.split("; ") if name
    })
    st.markdown(
        f"""
- **Some companies are missing.** Free price history disappears when a company is bought or fails. The
  test covers {first['used']} of {first['members']} index listings at the start and {last['used']} of
  {last['members']} at the end. The rest have no prices, have filings that couldn't be read, or are a second
  share class of a company already counted. Failed banks such as SVB and First Republic are among the missing, which
  flatters results. So are many buyouts at a premium, which can hurt them.
- **Trailing P/E replaces forward P/E, and PEG is left out,** because past analyst forecasts aren't free.
  Growth compares the last twelve months with the twelve before, not the latest quarter.
- **The test picks from the S&P 500 as it stood on each date.** The live list was chosen today, so testing it would
  only include companies that did well. The Strategies page keeps to the S&P 500 too, except for {', '.join(shown_name(name) for name in wide[:-1])}
  and {shown_name(wide[-1])}, which look at every stock.
- **The strategies were picked recently,** by people who know how these years turned out. Trying {tried} also gives luck
  {tried} chances, so one or two good-looking results would be expected even if none of them worked.
- **The period is short.** It starts in 2017, because before that too many companies are missing. It holds two sharp
  falls and one long rally led by a few very large companies. The years 2012 to 2017 are only used as an extra check, since a
  quarter to a third of the companies are missing there.
- **Real funds with the same ideas did about as well as the S&P 500.** Of five we compared with it since they opened, two finished
  ahead (MTUM slightly, SPMO clearly) and three behind (QUAL, SPHQ and COWZ). They charge fees and follow other rules than ours,
  but it shows how hard a lead is to keep.
- **Today's list uses fresher figures.** It takes the operating margin of the latest quarter from Yahoo Finance, where
  the test used twelve months from SEC filings, so the two can pick slightly different stocks.
- **Taxes are ignored,** and trading costs are assumed to be {COST_BPS / 100:.2f}% of each trade.
- **Filings can hold tagging errors.** A value that can't be read is left blank, which fails
  its filter or scores a neutral 50.
        """
    )
    with st.popover(f"Companies Without Price History ({len(missing)})"):
        st.write(", ".join(missing))


def after_missing(row):
    """The return in the years before the first test date, less the allowance for missing companies."""
    return row["earlyReturn"] - max(row["earlyAllowance"], 0)


def early_years(row, market):
    """The fifth check in numbers. It has two parts, so a strategy can be ahead of the S&P 500 and still fail."""
    text = f"{after_missing(row):.1%} a year against {market['earlyReturn']:.1%} from 2012 to early 2017, after taking off {max(row['earlyAllowance'], 0):.1%}"
    if not row["earlyYears"] and after_missing(row) > market["earlyReturn"]:
        text += ", but behind owning every stock in our data"
    return text


def check_numbers(row, market):
    """{each check: how the strategy did in it, in numbers}"""
    allowance = max(row["allowance"], 0)
    split = strategy_test.SPLIT.year
    return {
        "firstPeriod": f"{row['firstReturn']:.1%} a year against {market['firstReturn']:.1%}, up to the end of {split}",
        "secondPeriod": f"{row['secondReturn']:.1%} a year against {market['secondReturn']:.1%}, from {split + 1} to today",
        "afterAllowance": f"{row['costlyReturn'] - allowance:.1%} a year against {market['cagr']:.1%}, after taking off {allowance:.1%}",
        "otherMonths": f"The weaker of the two finished {abs(row['worstOtherGap']) * 100:.1f} points a year "
                       f"{'ahead' if row['worstOtherGap'] > 0 else 'behind'}",
        "earlyYears": early_years(row, market),
    }


NEW_TABS = {"Overview": None, "Results": "results", "Holdings": "holdings", "Checks": "checks"}  # the parts of visitor_tools/strategies.js and what its address calls them
IN_TOOL = False  # fast_site/build.py turns it on, where the Strategies page is that tool


def draw_tabs(current):
    """The pages that belong together, as underlined words."""
    c = look.colors(False)
    st.html(f"""<style>
.st-key-page_tabs {{gap: 0 1.6rem; border-bottom: 1px solid {c["line"]}; padding-bottom: 3px;}} /* the links are taller than their boxes */
.st-key-page_tabs a, .st-key-page_tabs [class*="st-key-page_tab_open"] a {{border: 0; border-bottom: 2px solid transparent; border-radius: 0; padding: .55rem 0; background: none;}} .st-key-page_tabs a p {{color: {c["muted"]} !important; font-weight: 500;}}
.st-key-page_tabs [class*="st-key-page_tab_open"] a {{border-color: {c["accent"]};}} .st-key-page_tabs [class*="st-key-page_tab_open"] a p {{color: {c["ink"]} !important;}}
@media (max-width: 640px) {{.st-key-page_tabs {{gap: 0 clamp(.5rem, 9vw - 1.45rem, 1.05rem);}}}}
</style>""")
    record = load_results()["metrics"].loc[list(PRESETS)]
    one = record["last10"].idxmax()  # Compare opens with the one that earned most and the one that fell least
    other = record["lastDrawdown"].abs().drop(one).idxmin()
    compare = ("Strategies", {"pick": one, "with": other})
    if IN_TOOL:
        st.html("<style>@media (max-width: 640px) {.st-key-page_tabs {justify-content: space-between !important; gap: 0 5px; flex-wrap: nowrap; margin-inline: -12px; width: calc(100% + 24px); overflow-x: auto; scrollbar-width: none;} .st-key-page_tabs > * {flex: none;} .st-key-page_tabs a {min-height: 44px;} .st-key-page_tabs :is(a, a p) {font-size: var(--small) !important; letter-spacing: -.035em;}}</style>")
        return data.page_tabs("Checks" if current == RESULTS_TAB else current, {**{name: ("Strategies", {"tab": tab} if tab else {}) for name, tab in NEW_TABS.items()}, COMPARE_TAB: compare, THEMES_TAB: ("Strategies", {LIST: THEMES_LIST})})
    data.page_tabs(current, {STRATEGIES_TAB: ("Strategies", {}), COMPARE_TAB: compare, THEMES_TAB: ("Strategies", {LIST: THEMES_LIST}), RESULTS_TAB: ("Backtest", {})})


def draw_expert_figures(row, market):
    """What a professional would ask about the same test."""
    st.markdown("**Risk Figures**")
    lines = [
        ("Turnover a Year", f"{row['turnover']:.0%}", "–"),
        ("Volatility", f"{row['volatility']:.1%}", f"{market['volatility']:.1%}"),
        ("Sharpe Ratio", f"{row['sharpe']:.2f}", f"{market['sharpe']:.2f}"),
        ("Three-Year Stretches Ahead", f"{row['windowsAhead']:.0%}", "–"),
        ("t-stat of the Lead", f"{row['tStatVsSPY']:.1f}", "–"),
    ]
    st.html('<table class="at-figures"><thead><tr><th>Figure</th><th>Strategy</th><th>S&amp;P 500</th></tr></thead><tbody>'
            + "".join(f'<tr><th scope="row">{name}</th><td>{own}</td><td>{other}</td></tr>' for name, own, other in lines) + "</tbody></table>")


def _draw_held(chosen, picks, values):
    date = st.selectbox(
        "Date", sorted(picks, reverse=True), format_func=lambda d: f"{d:%B %d, %Y}",
        key="backtest_date",
    )
    held = picks[date]
    st.write(", ".join(held) if held else "The strategy held Treasury bills.")
    if "funds" not in technical.RULES.get(chosen, {}) and 0 < len(held) * backtest.MAX_WEIGHT < 1:
        cash = 1 - len(held) * backtest.MAX_WEIGHT
        st.caption(f"With so few stocks passing, {cash:.0%} sat in Treasury bills.")
    st.download_button(
        "Download Daily Values (CSV)", values.round(5).to_csv().encode(), "backtest_daily_values.csv",
        "text/csv",
    )
