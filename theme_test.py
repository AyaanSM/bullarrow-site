"""The test of the themes: the largest companies of one kind in the S&P 500, picked again every quarter. The rules are in
docs/theme-test-rules.md. No Streamlit and no network."""

import pandas as pd

import backtest_engine as backtest
import strategy_test
from settings import THEME_STOCKS, THEMES


def largest(rows, industries, most=THEME_STOCKS):
    """The largest companies of these industries on one day, the largest first."""
    return rows[rows["industry"].isin(industries)].nlargest(most, "marketCap")["ticker"].tolist()


def run(snapshots, prices, coverage):
    """(values, holdings, results, decade) as strategy_test.run_tests gives them, without checks: the themes were chosen knowing how they did."""
    dates = pd.to_datetime(snapshots["date"])
    start, earliest = strategy_test.first_date(coverage), dates[dates.dt.month % 3 == 0].min()

    def since(day):
        rows = strategy_test.calendar(snapshots, day)
        by_date = {pd.Timestamp(date): part for date, part in rows.groupby("date")}
        chosen = {
            name: {"picks": {date: largest(part, theme["industries"]) for date, part in by_date.items()}, "max_weight": 1.0}
            for name, theme in THEMES.items()
        }
        return backtest.run_backtest(rows, prices, chosen, THEME_STOCKS, strategy_test.COST_BPS)

    main, long = since(start), since(earliest)
    results = main["metrics"].copy()
    for name in THEMES:
        results.loc[name, "longestBehind"] = strategy_test.longest_behind(long["values"][name], long["values"][backtest.BENCHMARK])
    recent = strategy_test.decade(long["values"])
    results = results.join(strategy_test.last_years(long["values"])).join(backtest.drawdown(recent).min().rename("lastDrawdown"))
    return main["values"], main["holdings"], results, recent
