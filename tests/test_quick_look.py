"""The Watchlist's first view: what its rows and its quick look say."""

import pandas as pd

import countries
import quick_look

DAYS = pd.to_datetime(["2026-12-24", "2026-12-28"])


def test_a_year_and_a_month_start_on_the_same_day_as_in_the_tables():
    table, prices = quick_look.data.scan_table(), quick_look.data.load("prices")
    start = quick_look.starts(prices, countries.US)
    for column, name in (("return1m", "1M"), ("return3m", "3M"), ("return6m", "6M"), ("return1y", "1Y")):
        for ticker in ("AAPL", "KO", "WMT"):
            assert abs(prices[ticker].iloc[-1] / prices[ticker].loc[start[name]] - 1 - table.loc[ticker, column]) < 1e-4, (ticker, name)


def test_todays_price_comes_after_the_saved_closes():
    prices, monthly = pd.DataFrame({"KO": [70.0, 71.0]}, index=DAYS), pd.DataFrame({"KO": [50.0, 60.0]}, index=pd.to_datetime(["2020-01-31", "2026-01-31"]))
    closes, months = quick_look.series(prices, monthly, "KO", 72.0, pd.Timestamp("2026-12-29"))
    assert closes == [70.0, 71.0, 72.0]
    assert months == [60.0]  # the other is older than five years
    assert quick_look.series(prices, monthly, "KO", 72.0, DAYS[-1])[0] == [70.0, 71.0]  # no newer day
    assert quick_look.series(prices, monthly, "KO", 71.0, pd.Timestamp("2026-12-29"))[0] == [70.0, 71.0]  # the market has not opened yet
    assert quick_look.series(prices, monthly, "NEW", 5.0, DAYS[-1]) == ([], [])


def test_the_next_results_come_first():
    table = pd.DataFrame({"daysToResults": [30, 3, 90, None], "nextEarnings": ["2027-01-27", "2026-12-31", "2027-03-28", None], "nextEarningsIsEstimate": ["True", "False", "True", None],
                          "company": ["Tesla, Inc.", "Nike, Inc.", "Walmart Inc.", "Coinbase"]}, index=list("ABCD"))
    dated, undated = quick_look.coming(table, list("ABCD"))
    assert [(day.day, guess) for day, _, guess in dated] == [(31, False), (27, True), (28, True)] and undated == ["Coinbase"]
    assert quick_look.coming(table.assign(daysToResults=-1), ["A"]) == ([], ["Tesla"])  # it has passed, and the next one isn't known
    assert quick_look._named(["Nike"]) == "Nike" and quick_look._named(list("ABCDEFGH")) == "A, B, C, D, E, F and 2 more"


def test_the_summary_counts_and_names_the_index(monkeypatch):
    table = pd.DataFrame({"return1d": [0.01, -0.02, -0.01, 0.0], "company": ["Tesla, Inc.", "Nike, Inc.", "Walmart Inc.", "Coinbase"]}, index=list("ABCD"))
    monkeypatch.setattr(quick_look.today_view, "latest", lambda: None)
    assert quick_look.summary(table, list("ABCD")) == '<span>4 stocks, </span>1 up and 2 down today. Biggest move: Nike <b class="go-down" data-move="B">\u22122.00%</b>'
    assert quick_look.summary(table, ["D"]) == "1 stock"



def test_a_warning_says_more_than_a_busy_day():
    said = ["Warning: it may not survive", "New warning: profit without cash", "Reported its results", "Fell 12% in a day", "4 insiders sold $42.2M of shares in the past month", "New report, no warning signs found", "$20M of unusual options traded in one day, 60% of it calls"]
    assert [quick_look.weight(text) for text in said] == [5, 5, 4, 4, 2, 2, 1]


def test_a_figure_is_high_or_low_only_among_large_companies_of_its_sector(monkeypatch):
    tickers = [f"S{at}" for at in range(40)]
    table = pd.DataFrame({"trailingPE": range(1, 41), "dividendYield": [0.0] * 10 + [0.01] * 30, "sector": "Energy", "marketCap": 2e9}, index=tickers, dtype=object)
    table.loc["TINY"] = [900, 0.5, "Energy", 1e8]
    table.loc["ALONE"] = [900, 0.5, "Utilities", 2e9]
    table.loc["LOSS"] = [None, 0.0, "Energy", 2e9]
    monkeypatch.setattr(quick_look.data, "scan_table", lambda: table)
    found = quick_look.against_sector(["S0", "S3", "S4", "S20", "S36", "S39", "TINY", "ALONE", "LOSS"], ["Market Cap", "P/E", "Dividend Yield"])
    assert {ticker: word for ticker, (word, _) in found["P/E"].items()} == {"S0": "Low", "S3": "Low", "S4": "", "S20": "", "S36": "High", "S39": "High", "TINY": "High"}  # nothing about one without a figure or without others
    assert found["P/E"]["S0"][1] == "20.5"
    assert "Market Cap" not in found and found["Dividend Yield"]["S0"][0] == ""  # many pay none
