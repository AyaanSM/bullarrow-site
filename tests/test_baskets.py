"""Checks the baskets, the counts of large falls, and that the saved files say what the page says about them."""

import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import all_tests_view
import backtest_view
import basket_view
import baskets
import fall_odds
import members
import strategy_test
import theme_test
import visitor_tools
from settings import FEW, MANY, PRESETS, SHOWN, THEME_STOCKS, THEMES, shown_name

DAYS = [pd.Timestamp(day) for day in ("2026-03-31", "2026-06-30", "2026-09-30")]


def test_stocks_replaced_in_a_year():
    assert baskets.replaced(dict(zip(DAYS, [["A", "B"], ["A", "C"], ["D", "C"]]))) == 4  # one each quarter
    assert baskets.replaced(dict(zip(DAYS, [["A", "B"], ["B", "A"], ["A", "B"]]))) == 0
    assert baskets.replaced({DAYS[0]: ["A"]}) is None


def test_started_in_any_month():
    days = pd.date_range("2020-01-31", periods=37, freq="ME")
    values = pd.DataFrame({"X": np.linspace(1, 2, 37), "SPY": 1.0}, index=days)
    values.loc[days[-1], "X"] = 0.5
    found = baskets.started(values, "X", (1, 3))
    assert found.ahead == {1: pytest.approx(24 / 25), 3: 0}  # only the start a year before the crash ended behind
    assert found.worst == pytest.approx(0.5 / values["X"].iloc[24] - 1)
    assert found.counts == {1: (24, 25), 3: (0, 1)}
    assert found.worsts == {1: found.worst, 3: pytest.approx(-0.5)}


def test_the_largest_part():
    kinds = pd.Series({"A": "Energy", "B": "Energy", "C": "Utilities", "D": None})
    assert baskets.largest_part(kinds) == ("Energy", ["A", "B"])
    assert baskets.largest_part(pd.Series({"A": None})) is None


def test_the_strategy_that_shares_most_stocks():
    picks = {"X": {DAYS[0]: ["Q"], DAYS[1]: ["A", "B", "C"]}, "Y": {DAYS[1]: ["A", "D"]}, "Z": {DAYS[1]: ["B", "C", "D"]}}
    assert baskets.most_shared("X", picks) == (2, "Z")


def test_a_return_that_looks_the_same_is_not_ahead():
    markets = pd.DataFrame({f"last{years}": [.09, .0968] for years in strategy_test.LAST_YEARS}, index=["SPY", "QQQ"])
    cells = basket_view._cells(pd.Series({f"last{years}": .0971 for years in strategy_test.LAST_YEARS}), markets)
    assert cells.count("bk-one") == 4 and "bk-both" not in cells


def test_equal_parts():
    assert baskets.shares(10_000, 20, 250) == 2
    assert baskets.shares(10_000, 20, float("nan")) is None


def _walk(size=60, days=560):
    """Stocks that swing more and more, on trading days from 2020."""
    moves = np.random.default_rng(1).normal(0, 1, (days, size)) * np.linspace(.002, .05, size)
    return pd.DataFrame(np.exp(moves.cumsum(axis=0)), pd.bdate_range("2020-01-01", periods=days), [f"S{number}" for number in range(size)])


def test_falls_are_counted_on_the_days_after():
    prices = _walk()
    day = pd.Timestamp("2020-12-31")
    members = pd.DataFrame({"date": f"{day:%Y-%m-%d}", "ticker": prices.columns})
    counted = fall_odds.count(pd.concat([members, members.assign(date="2021-01-29"), members.assign(date="2021-12-31")]), prices, prices)
    assert counted["cases"].tolist() == [12] * 5 and set(counted["year"]) == {2020}  # no month between quarters, and none whose year isn't over
    year = prices.loc[day: day + pd.DateOffset(years=1)]
    assert counted["fell"].sum() == (year.min() / year.iloc[0] <= .7).sum()
    changed = prices.copy()
    changed.loc[day + pd.Timedelta(days=1):] = 1.0
    assert fall_odds.group(fall_odds.swings(changed.loc[:day])).equals(fall_odds.group(fall_odds.swings(prices.loc[:day])))
    assert fall_odds.group(fall_odds.swings(prices.iloc[:150])).empty  # too few days


def test_the_saved_falls_back_what_the_page_says():
    counted = pd.read_csv(backtest_view.DATA_DIR / "fall_odds.csv")
    rates = fall_odds.rates(counted)
    assert rates == sorted(rates) and len(rates) == len(fall_odds.GROUPS) and .05 < rates[0] < .10 and .25 < rates[-1] < .35
    right, years = fall_odds.years_in_order(counted)
    assert years >= 14 and right >= years - 2
    typical = counted.drop_duplicates("group")["typicalReturn"]
    assert typical.max() - typical.min() < .04  # "about the same", and otherwise the page would have to say so


def test_the_smaller_baskets_were_tested_with_ten():
    many, few = backtest_view.load_results(MANY), backtest_view.load_results(FEW)
    assert set(few["holdings"]) == set(PRESETS)
    for name in PRESETS:
        assert max(map(len, many["holdings"][name].values())) == MANY and max(map(len, few["holdings"][name].values())) == FEW
        assert few["holdings"][name].keys() == many["holdings"][name].keys()
        for day, picks in few["holdings"][name].items():
            assert picks == many["holdings"][name][day][:FEW], (name, day)  # the first ten of the twenty
    assert few["metrics"].at["SPY", "cagr"] == pytest.approx(many["metrics"].at["SPY", "cagr"])


def test_every_basket_has_a_name_a_picture_and_words():
    assert set(PRESETS) | set(THEMES) == set(basket_view.PICTURES)
    assert set(SHOWN) <= set(PRESETS) and not set(SHOWN.values()) & set(PRESETS)
    assert basket_view.ASKED.keys() == strategy_test.CHECKS.keys()


def _open(**address):
    def page():
        import look
        import screener_view
        import technical_engine
        import tool_data

        prices, listed = tool_data.load("prices"), tool_data.load("universe").drop_duplicates("ticker").set_index("ticker")["source"]
        stocks = tool_data.load("stocks")
        measured = technical_engine.measure(prices)[["halfTrend", "yearTrend"]].rename_axis("ticker").reset_index()
        screener_view.draw_screener(stocks.assign(indexes=stocks["ticker"].map(listed)).merge(measured, on="ticker", how="left"), prices, look.colors(False))

    app = AppTest.from_function(page, default_timeout=120)
    for name, value in address.items():
        app.query_params[name] = value
    app.run()
    assert not app.exception
    return " ".join(part.proto.body for part in app.get("html"))


def test_all_strategies_are_on_the_first_page_and_all_themes_on_the_second():
    text, themes = _open(), _open(list="themes")
    assert all(f"strategies?pick={quote(name)}" in text for name in PRESETS) and text.count('<div class="sg-top" data-pick=') == len(PRESETS) and text.count(" checked>") == 1
    assert all(f"strategies?theme={quote(name)}" in themes for name in THEMES) and basket_view.HINDSIGHT_BRIEF in themes
    assert not re.search(r"\bnan\b", text + themes)


@pytest.mark.parametrize("size", [MANY, FEW])
def test_a_basket_shows_what_it_holds_and_what_it_failed(size):
    text = _open(pick="Quality Leaders", **({} if size == MANY else {"size": str(size)}))
    record = backtest_view.load_results(size)
    picks = record["holdings"]["Quality Leaders"]
    assert re.findall(r'<li data-ticker="([^"]+)"', text) == picks[max(picks)] and f'data-basket="{size}"' in text
    passed = sum(bool(record["metrics"].at["Quality Leaders", check]) for check in strategy_test.CHECKS)
    assert (f"With {size} stocks it passed all 5 of our" if passed == 5 else f"With {size} stocks it passed {passed} of our 5 checks") in text and text.count("<b>Passed</b>") == passed and text.count("<b>Failed</b>") == 5 - passed
    assert not re.search(r"\bnan\b|None in 100", text)


@pytest.mark.parametrize("name", ["Chip Makers", "Everyday Brands"])
def test_a_theme_shows_what_it_holds_and_what_its_test_cannot_tell(name):
    text = _open(theme=name)
    record = backtest_view.load_results(backtest_view.THEMED)
    picks = record["holdings"][name]
    assert re.findall(r'<li data-ticker="([^"]+)"', text) == picks[max(picks)]
    assert basket_view.HINDSIGHT in html.unescape(text) and html.escape(THEMES[name]["risk"], quote=True) in text
    assert "of our checks" not in text and not re.search(r"\bnan\b", text)


def test_a_theme_holds_the_largest_of_its_kind():
    rows = pd.DataFrame({"ticker": list("ABCD"), "industry": ["Tobacco", "Software", "Tobacco", "Soft Drinks"], "marketCap": [1.0, 9, 3, 2]})
    assert theme_test.largest(rows, ("Tobacco", "Soft Drinks"), 2) == ["C", "D"]


def test_themes_are_kinds_of_company_that_exist():
    known = pd.read_csv(backtest_view.DATA_DIR / "sp500_companies.csv")["industry"]
    named = [industry for theme in THEMES.values() for industry in theme["industries"]]
    assert set(named) <= set(known) and len(named) == len(set(named))
    record = backtest_view.load_results(backtest_view.THEMED)
    assert set(record["holdings"]) == set(THEMES)
    assert all(5 <= len(picks) <= THEME_STOCKS for held in record["holdings"].values() for picks in held.values())


def test_last_years_end_on_the_newest_day():
    days = pd.bdate_range("2020-01-01", "2024-01-01")
    values = pd.DataFrame({"X": 1.1 ** ((days - days[0]).days / 365.25), "Y": 1.0}, days)
    found = strategy_test.last_years(values, (1, 3, 5))
    assert found.loc["X", "last1"] == pytest.approx(.1, abs=1e-3) and found.loc["X", "last3"] == pytest.approx(.1, abs=1e-3)
    assert found.loc["Y", "last3"] == 0 and found["last5"].isna().all()  # the values don't go back that far


def test_the_returns_of_the_page_fit_the_saved_values():
    markets = backtest_view.load_markets()
    for size in (MANY, FEW, backtest_view.THEMED):
        record = backtest_view.load_results(size)
        assert markets["until"].iloc[0] == f"{record['values'].index[-1]:%Y-%m-%d}"
        again = strategy_test.last_years(record["values"], (1, 3, 5))
        for column in again:
            assert (again[column] - record["metrics"][column].reindex(again.index)).abs().max() < .002  # trades fall on other days in the longer test
        assert record["metrics"].at["SPY", "last10"] == pytest.approx(markets.at["SPY", "last10"], abs=1e-4)


def test_the_finding_counts_what_the_table_shows():
    markets = pd.DataFrame({f"last{years}": [.10, .12] for years in strategy_test.LAST_YEARS}, index=["SPY", "QQQ"])
    metrics = pd.DataFrame({f"last{years}": [.125, .11, .09] for years in strategy_test.LAST_YEARS} | {"tStatVsSPY": [1.9, .5, -1]}, index=["Trend", "Quality Leaders", "Deep Value"])
    assert basket_view.finding(metrics, markets) == ("In our tests, 2 of 3 strategies beat the S&P 500 over 1, 3, 5 and 10 years.", "No lead was large enough to rule out luck.")
    assert basket_view.finding(metrics.assign(tStatVsSPY=[2.1, .5, -1]), markets)[1] == "Only the lead of One-Year Risers was too large for luck alone."
    assert "none of 1 strategies" in basket_view.finding(metrics.iloc[2:], markets)[0]


def test_the_rule_in_steps_follows_the_settings():
    steps = basket_view.rule_steps("Cash on the Rise", MANY)
    assert [title for title, _ in steps] == ["Start with the S&P 500", "Keep the 100 that make the most cash for their price", "Take the 20 that rose most over six months"]
    text = str(basket_view.rule_steps("Balanced GARP", FEW))
    assert "at most 25 times yearly profit" in text and "Take the 10 with the best scores" in text and "a low price 35%" in text
    for name in PRESETS:
        assert "None" not in str(basket_view.rule_steps(name, MANY)), name


def test_without_an_account_only_the_first_stocks_are_named(monkeypatch):
    """On a site that asks for accounts, the results, the rule and the dates are open, and the whole list is not."""
    monkeypatch.setattr(members, "_shown", lambda: (False, True))
    record = backtest_view.load_results()
    picks = record["holdings"]["Cash on the Rise"]
    text = _open(pick="Cash on the Rise")
    assert re.findall(r'<li data-ticker="([^"]+)"', text) == picks[max(picks)][:basket_view.NAMED]
    assert "When It Buys and Sells" in text and "The Rule, Step by Step" in text and "became" in text and "Create Your Free Account" in text and "data-copy" not in text


def test_the_small_table_for_phones_shows_falls_as_falls():
    values = backtest_view.load_results()["decade"]
    text = basket_view._grown("Cash on the Rise", values)
    falls = re.findall(r"<td data-end=[^>]+>\$[\d,]+</td><td[^>]*>([^<]+)</td>", text)
    assert falls == [f"\u2212{baskets.deepest_fall(values[one]).share:.0%}".replace("-", "") for one in ("Cash on the Rise", "SPY", "QQQ")]


def test_only_a_much_deeper_fall_is_red():
    assert basket_view._much_deeper(-.44, -.34) and not basket_view._much_deeper(-.434, -.34)
    values = backtest_view.load_results()["decade"]
    assert "bk-dn" not in basket_view._grown("Cash on the Rise", values) + basket_view._money("Cash on the Rise", values)
    assert "bk-dn" in basket_view._grown("Cash Machines", values) and "bk-dn" in basket_view._money("Cash Machines", values)


def test_the_deepest_fall():
    days = pd.bdate_range("2024-01-01", periods=6)
    fell = baskets.deepest_fall(pd.Series([1, 2, 1.5, 1, 2, 3.0], days))
    assert fell == (-.5, days[1], days[3], days[4])
    assert baskets.deepest_fall(pd.Series([1, 2, 1.0], days[:3])).back is None


@pytest.mark.parametrize("on", [True, False])
def test_the_share_counts_can_be_switched_on_and_off(monkeypatch, on):
    monkeypatch.setattr(basket_view, "SHARE_COUNTS", on)
    text = _open(pick="Quality Leaders")
    assert ("data-amount type" in text) == on and ("data-price=" in text) == on and ("shares</small>" in text) == on
    assert re.search(r'data-cost="\d+\.\d\d"', text)  # for the copied list, also without shares


@pytest.mark.parametrize("size", [MANY, FEW, backtest_view.THEMED])
def test_the_chart_and_the_yearly_returns_cover_the_same_ten_years(size):
    record = backtest_view.load_results(size)
    decade, metrics = record["decade"], record["metrics"]
    assert set(decade) == {*(THEMES if size == backtest_view.THEMED else PRESETS), "SPY", "QQQ", "DIA"}
    assert decade.index[-1] == record["values"].index[-1] and abs((decade.index[-1] - decade.index[0]).days / 365.25 - 10) < .02
    assert (decade.iloc[0] == 1).all()  # the page shows them as what $10,000 became
    markets = backtest_view.load_markets()
    for name in decade.columns.drop("DIA"):  # only a line to compare with
        saved = (markets if name in markets.index else metrics).loc[name]
        assert (decade[name].iloc[-1] / decade[name].iloc[0]) ** .1 - 1 == pytest.approx(saved["last10"], abs=2e-5)
        assert (decade[name] / decade[name].cummax() - 1).min() == pytest.approx(saved["lastDrawdown"], abs=2e-5)


def test_the_chart_can_show_other_strategies_and_the_dow():
    text = _open()
    assert text.count('class="sg-add"') == len(PRESETS) and text.count('value="DIA">Dow Jones') == len(PRESETS)
    assert text.count("Full Comparison With") == len(PRESETS) * (len(PRESETS) - 1)
    data = json.loads(html.unescape(re.search(r'data-growth="([^"]+)"', text).group(1)))
    assert set(data["lines"]) == {*PRESETS, "SPY", "QQQ", "DIA"} == set(data["titles"]) and set(data["styles"]) >= {"SPY", "QQQ", "DIA"}
    decade = backtest_view.load_results()["decade"]
    for name in PRESETS:
        ended = f"${decade[name].iloc[-1] / decade[name].iloc[0] * 10_000:,.0f}"
        assert f'<td data-end="{name}">{ended}</td>' in text


def test_the_values_behind_the_chart_give_the_figures_of_the_page():
    """visitor_tools/growth.js adds up the steps and draws from them, also for fewer years."""
    decade = backtest_view.load_results()["decade"][["Trend", "SPY", "QQQ"]]
    data = json.loads(html.unescape(re.search(r'data-growth="([^"]+)"', basket_view._growth(decade)).group(1)))
    days = pd.to_datetime(np.cumsum(data["day"]), unit="D")
    assert list(days) == list(decade.index[np.cumsum(data["at"])]) and days[-1] == decade.index[-1]
    for name in decade:
        values = pd.Series(np.cumsum(data["lines"][name]), days)
        for years in basket_view.YEARS:
            own, start = decade[name].loc[days[data["from"][str(years)]]:], data["from"][str(years)]
            became, share, top, bottom, *_ = data["falls"][name][str(years)]
            assert became == round(own.iloc[-1] / own.iloc[0] * 10_000) == pytest.approx(values.iloc[-1] / values.iloc[start] * 10_000, abs=2)
            assert share == round(-baskets.deepest_fall(own).share * 100) == round((1 - values.iloc[bottom] / values.iloc[top]) * 100)
            assert baskets.deepest_fall(values.iloc[start:]).bottom == days[bottom]
    for name in ("Trend", "SPY"):
        assert backtest_view.load_results()["metrics"].at[name, "last1"] == pytest.approx(data["falls"][name]["1"][0] / 10_000 - 1, abs=1e-4)


def test_the_script_of_the_chart_can_be_read_and_survives_streamlit(tmp_path):
    copy = tmp_path / "growth.js"
    copy.write_text(visitor_tools.GROWTH)
    assert not subprocess.run(["node", "--check", copy], capture_output=True).returncode and not re.search(r"<[/\w!]", visitor_tools.GROWTH)


def test_on_a_phone_each_strategy_is_one_line_with_everything_behind_a_press():
    row = basket_view._row("Trend", backtest_view.load_results(), basket_view._markets(), "words", "pick", "")
    assert row.count('class="sg-more"') == row.count('class="sg-go"') == 1 and row.count("strategies?pick=Trend") == 2
    assert re.findall('data-of="([^"]+)"', row) == ["1 Year", "3 Years", "5 Years", "10 Years", "Worst Fall", "Trades a Year"]


def test_the_trading_dates_and_the_quarter_are_open_from_the_start():
    assert "<input checked " in basket_view._fold("This Quarter So Far")


def test_a_press_on_themes_compares_them_and_this_year_is_counted_from_the_last_day_of_the_one_before():
    text = _open(list="themes")
    assert text.count('class="sg-add"') == len(THEMES) and text.count('class="sg-logos"') == len(THEMES) and "Full Comparison" not in text
    values = pd.DataFrame({"One": [1.0, 2.0, 3.0]}, index=pd.to_datetime(["2025-06-01", "2025-12-31", "2026-03-01"]))
    year, returns = basket_view._this_year(values)
    assert year == 2026 and returns["One"] == pytest.approx(.5)


def test_all_tests_shows_every_strategy_once_in_its_group():
    record = backtest_view.load_results()
    metrics, names = record["metrics"], list(record["holdings"])
    (_, _, every), (_, _, some), (_, _, none) = found = all_tests_view.groups(metrics, names)
    assert sorted(every + some + none) == sorted(names) and set(every) == set(metrics.index[metrics["passed"].astype(bool)])
    text = all_tests_view._list(metrics, record["values"], found)
    assert text.count('class="at-one"') == len(names) == text.count('class="at-checks"') and text.count("data-growth=") == 1
    assert all_tests_view._five(metrics, names).count("<li>") == all_tests_view.ALL and text.count(" checked>") == 1
    assert all_tests_view.headline(metrics, names)[0] == f"We tested {len(names)} strategies. Only {len(every)} passed every check."
    data = json.loads(html.unescape(re.search(r'data-growth="([^"]+)"', text).group(1)))
    assert set(data["lines"]) == set(record["values"]) and data["usual"] == ["SPY", backtest_view.EVERYTHING]


def test_the_top_ranks_all_by_what_the_money_became():
    record, stocks = backtest_view.load_results(MANY), basket_view._companies()
    metrics, decade = record["metrics"].loc[list(PRESETS)], record["decade"]
    text = basket_view._race(record, metrics, stocks)
    became = decade.iloc[-1] / decade.iloc[0] * basket_view.AMOUNT
    ranked = re.findall(r'data-rank="([^"]+)"', text)
    assert ranked == list(became[[*PRESETS, *basket_view.MARKETS]].sort_values(ascending=False).index)
    first = next(name for name in ranked if name not in basket_view.MARKETS)
    assert re.findall(r'value="(\d+)" checked', text) == [str(list(metrics.index).index(first))]
    said = " ".join(basket_view._best(decade, metrics.index))
    assert all(f"${became[one]:,.0f}" in said for one in (first, "SPY", "QQQ"))


def test_the_top_names_no_more_stocks_than_the_page_of_a_strategy():
    record, stocks = backtest_view.load_results(MANY), basket_view._companies()
    for name in PRESETS:
        picks = record["holdings"][name]
        text = basket_view._holding(name, picks, stocks, None)
        assert text.count("<li>") == basket_view.NAMED
        assert not any(f"stock={ticker}\"" in text for ticker in picks[max(picks)][basket_view.NAMED:])


def test_a_strategys_chart_says_in_which_year_it_got_ahead():
    days = pd.to_datetime(["2021-12-31", "2022-12-30", "2023-12-29", "2024-12-31", "2025-12-31"])
    values = pd.DataFrame({"X": [1, 1, 2, 1.8, 1.8], "SPY": [1, 1.1, 1.21, 1.331, 1.331]}, index=days)
    assert basket_view._when("X", values) == "Ahead of the S&P 500 in 1 of 4 years. Its best year against it was 2023: +100%, against +10%. Without that year, it would be behind."
    assert basket_view._when("X", values.iloc[:3]) == ""
