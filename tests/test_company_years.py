"""The figures behind a company's one-page report: which years, prices, dividends and growth it shows, and which it leaves blank."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import company_words as words
import company_years as years
import filed_history as history
import statement_sheets as statements

ENDS = pd.DatetimeIndex([f"{year}-12-31" for year in range(2020, 2026)])


def filed(ends=ENDS, **figures):
    count = len(ends)
    table = pd.DataFrame({"cik": 1, "kind": history.YEAR, "end": ends, "yearEnd": ends, "quarter": 0, "firstFiled": ends + pd.Timedelta(days=50), "report": "1", "how": "t" * len(history.FIGURES)})
    known = {"sales": 1000.0, "operatingIncome": 200.0, "netIncome": 150.0, "operatingCash": 180.0, "capitalSpending": 30.0, "assets": 2000.0, "equity": 500.0, "debt": 300.0, "eps": 1.5, "shares": 100.0, "cash": 90.0, "costOfSales": 500.0, "currentAssets": 800.0, **figures}
    for name in history.FIGURES:
        table[name] = known.get(name, np.nan)
        table[f"{name}First"] = np.nan
    return table if count else table


def rows_of(**figures):
    found = years.years_of(statements.prepare(filed(**figures)))
    return found[0]


def bars(prices, start="2019-01-01"):
    days = pd.bdate_range(start, "2026-06-30")
    close = pd.Series(prices, index=days, dtype=float)
    return pd.DataFrame({"open": close, "high": close, "low": close, "close": close, "volume": 1.0})


def test_returns_are_worked_out_and_a_loss_of_all_equity_leaves_them_blank():
    row = rows_of().iloc[-1]
    assert row["onEquity"] == pytest.approx(.30) and row["onCapital"] == pytest.approx(200 / 800) and row["freeCash"] == 150
    assert np.isnan(rows_of(equity=-10.0).iloc[-1]["onEquity"])


def test_a_missing_year_gets_a_blank_column():
    table = filed()
    found, _ = years.years_of(statements.prepare(table[table["end"].dt.year.ne(2022)].reset_index(drop=True)))
    assert [years.named(end) for end in found["end"]] == [2020, 2021, 2022, 2023, 2024, 2025] and np.isnan(found.loc[2, "sales"])


def test_a_year_is_called_by_the_month_that_it_really_ends_in():
    assert years.named(pd.Timestamp("2027-01-02")) == 2026 and years.named(pd.Timestamp("2026-09-26")) == 2026


def test_quoted_prices_have_the_dividends_back_in():
    adjusted = bars(100.0)
    adjusted.loc[adjusted.index < "2025-06-02", ["open", "high", "low", "close"]] = 98.0  # as if a dividend of 2 left 100
    paid = pd.Series([2.0], index=pd.DatetimeIndex(["2025-06-02"]))
    price = years.price_of(adjusted, paid)
    assert price.closes["2025-05-30"] == pytest.approx(100, abs=.05) and price.closes.iloc[-1] == 100


def test_a_thirteenth_payment_is_no_raise_and_no_cut():
    days = pd.DatetimeIndex([day for year in range(2020, 2026) for day in pd.date_range(f"{year}-01-31", periods=12, freq="ME")])
    days = days.where(days != pd.Timestamp("2024-12-31"), pd.Timestamp("2025-01-02"))  # the last one of 2024 came two days late
    each, middle = years.dividends_of(pd.Series(ENDS), pd.Series(.25, index=days), pd.Timestamp("2015-01-01"))
    assert each == pytest.approx([3.0] * 6) and middle == [.25] * 6


def test_a_special_dividend_is_followed_by_no_cut():
    rows = pd.DataFrame({"dividend": [1.0, 6.0, 1.04, .5], "payment": [.25, .25, .26, .125], "away": 1.0})
    assert list(years.cuts(rows)) == [False, False, False, True]


def test_a_business_given_away_is_no_split():
    splits = pd.Series([.125, 1.281, 1.253, 2.0, 1.05, 1.5, 3.0487805], index=pd.date_range("2021-01-01", periods=7, freq="YS"))
    assert list(history.given_away(splits)) == [1.281, 1.253, 3.0487805]


def test_prices_before_a_business_was_given_away_match_the_profit_of_then():
    splits = pd.Series([1.281], index=pd.DatetimeIndex(["2024-04-02"]))
    price = years.price_of(bars(40.0), None)
    rows = years.with_prices(rows_of(), price, None, True, splits)
    assert rows["price"].iloc[0] == pytest.approx(51.24) and rows["pe"].iloc[0] == pytest.approx(51.24 / 1.5) and rows["price"].iloc[-1] == 40


def test_a_split_that_no_later_report_states_is_made_up_for():
    table = filed(shares=np.array([10.0, 10, 100, 100, 100, 10])).assign(splitDone=[.1, .1, 1, 1, 1, 1])
    splits = pd.Series([.1], index=pd.DatetimeIndex(["2025-06-02"]))
    done = history.on_todays_shares(table, splits)
    assert list(done["shares"]) == pytest.approx([10] * 6) and done["eps"].iloc[2] == pytest.approx(15)  # the last report came after the split
    other = history.on_todays_shares(table.assign(shares=100.0), splits)["shares"]  # the newest year says that nothing changed
    assert other.iloc[2:5].isna().all() and other.iloc[5] == 100
    guessed = history.on_todays_shares(table.assign(splitDone=[np.nan, .1, 1, 1, 1, 1], shares=[100.0, 10, 100, 100, 100, 10]), splits)
    assert guessed["shares"].iloc[0] == pytest.approx(10) and guessed["eps"].iloc[0] == pytest.approx(15)  # its own report didn't say, the next year does
    assert history.on_todays_shares(table.drop(columns="splitDone"), splits)["shares"].equals(table["shares"])


def test_a_loss_has_no_usual_price_for_profit():
    price = years.price_of(bars(30.0), None)
    rows = years.with_prices(rows_of(), price, None, True)
    assert years.usual_pe(rows) == pytest.approx(20) and np.isnan(years.usual_pe(rows.assign(eps=[1.5] * 5 + [-1.0])))
    assert years.with_prices(rows_of(), price, None, False)["pe"].isna().all()  # the reports count other shares


def test_growth_needs_the_same_businesses_and_both_ends():
    rows = rows_of(sales=[100.0, 110, 121, 133.1, 146.41, 161.051])
    assert years.growth(rows, "sales", 5) == pytest.approx(.10) and np.isnan(years.growth(rows, "sales", 10))
    assert np.isnan(years.growth(rows.assign(same=[False] * 3 + [True] * 3), "sales", 5))


def test_the_chart_has_a_column_for_each_year_and_few_prices_beside_it():
    price = years.price_of(bars(np.geomspace(1, 1e7, len(pd.bdate_range("2019-01-01", "2026-06-30")))), None)
    chart = years.chart(years.with_prices(rows_of(), price, None, True), price.months, np.nan, 7, 630, 93)
    assert 2 <= len(chart.marks) <= 5 and chart.line == "" and chart.rises.startswith("M") and "nan" not in chart.rises


BUSINESS = ["Item 1. Business", "Overview", "Acme Tools, Inc. (“Acme,” “we” or the “Company”) was incorporated in Delaware in 1990. We design and sell hand tools for plumbers, electricians and carpenters across North America. " + "More. " * 40]


def test_the_company_says_itself_what_it_does():
    assert words.own_words(BUSINESS, "Acme Tools, Inc.") == "We design and sell hand tools for plumbers, electricians and carpenters across North America."
    what = "Acme Tools, Inc. (“Acme”), together with its subsidiaries, is a maker of hand tools for plumbers and electricians in North America."
    assert words.own_words([*BUSINESS, what], "Acme Tools, Inc.") == what.replace(" (“Acme”)", "")
    assert words.own_words(["Item 1. Business", "We are a smaller reporting company and are not required to provide this information here."], "Acme") == ""


REPORT = """<xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:g="http://fasb.org/us-gaap/2026">
<unit id="u"><measure>iso4217:USD</measure></unit>
<context id="a"><entity><identifier scheme="s">0000000007</identifier></entity><period><startDate>2025-09-28</startDate><endDate>2026-09-26</endDate></period></context>
<context id="b"><entity><identifier scheme="s">0000000007</identifier><segment><xbrldi:explicitMember dimension="srt:ProductOrServiceAxis">x:IPhoneMember</xbrldi:explicitMember></segment></entity><period><startDate>2025-09-28</startDate><endDate>2026-09-26</endDate></period></context>
<context id="q"><entity><identifier scheme="s">0000000007</identifier></entity><period><startDate>2026-06-28</startDate><endDate>2026-09-26</endDate></period></context>
<g:Revenues contextRef="a" unitRef="u" decimals="-6">100</g:Revenues><g:Revenues contextRef="b" unitRef="u" decimals="-6">60</g:Revenues><g:Revenues contextRef="q" unitRef="u" decimals="-6">30</g:Revenues></xbrl>"""


def test_sales_by_part_are_read_as_in_the_tables_of_the_sec():
    lines = words.sales_lines(REPORT.encode(), 7)
    assert lines[["segments", "end", "value"]].astype(object).where(lines[["segments", "end", "value"]].notna(), None).values.tolist() == [[None, 20260930, 100.0], ["ProductOrService=IPhone;", 20260930, 60.0]]
    assert not len(words.sales_lines(REPORT.encode(), 8))
