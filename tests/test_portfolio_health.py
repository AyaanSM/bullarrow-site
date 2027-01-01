import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portfolio_engine as xray
import portfolio_health as health


def risk(share, bets):
    return {"share": pd.Series(share), "bets": bets}


def flag(ticker, severity="watch", detail="It grew.", since="2026-12-08", ended="2026-10-30"):
    return {"ticker": ticker, "severity": severity, "detail": detail, "since": since, "periodEnd": ended}


FLAGS = pd.DataFrame([flag("A"), flag("B", detail="Second."), flag("B", "high", "First.", "2026-09-08"), flag("I.NS", since=np.nan, ended="2026-03-31")])
SUMMARY = pd.DataFrame({"status": ["checked", "checked", "partial", "unavailable", "checked", "checked"]}, index=["A", "B", "C", "D", "E", "I.NS"])


def forecast(change, analysts=20, up=1, down=9):
    return {"forecastChange": change, "forecastAnalysts": analysts, "analystsRaising": up, "analystsCutting": down}


def filing(ticker, filed, form):
    return {"ticker": ticker, "filed": filed, "form": form}


@pytest.mark.parametrize("name, short", [
    ("Dell Technologies", "Dell"), ("Nike, Inc.", "Nike"), ("Alphabet Inc. (Class A)", "Alphabet"), ("Coca-Cola Company (The)", "Coca-Cola"), ("AT&T", "AT&T"),
    ("JPMorgan Chase & Co.", "JPMorgan Chase"), ("Tata Consultancy Services Limited", "Tata Consultancy Services"), ("Costco", "Costco"),
])
def test_short_names(name, short):
    assert health.short_name(name) == short


def test_variety():
    fact = health.variety(risk({"A": 0.5, "B": 0.3, "C": 0.2}, 2.04))
    assert fact.title == "3 holdings act like 2" and fact.dots == (2, 3)
    assert health.variety(risk({"A": 0.5, "B": 0.5}, 2.6)).dots == (2, 2)  # holdings that offset each other can count as more
    assert health.variety(risk({"A": 1.0}, 1.0)) is None
    many = health.variety(risk({str(at): 1 / 40 for at in range(40)}, 6.25))
    assert many.title == "40 holdings act like 6.2" and not many.dots and not many.bars


@pytest.mark.parametrize("share, warns, words", [(0.63, True, "only 25%"), (0.26, False, "about the same"), (0.15, False, "calmer")])
def test_largest_risk_next_to_its_money(share, warns, words):
    rest = (1 - share) / 9
    shares = {"A": share, **{str(at): rest for at in range(9)}}
    weights = pd.Series({"A": 0.25, **{str(at): 0.75 / 9 for at in range(9)}})
    fact = health.largest_risk(weights, risk(shares, 2), lambda ticker: "Dell")
    assert fact.title == f"Dell is {share:.0%} of your risk" and fact.warns is warns and words in fact.text


def test_largest_risk_counts_only_the_money_it_could_measure():
    fact = health.largest_risk(pd.Series({"A": 0.25, "B": 0.25, "NEW": 0.5}), risk({"A": 0.6, "B": 0.4}, 2), str)
    assert fact.bars[0] == ("Money", 0.5, False)


def test_the_most_crowded_sector_comes_before_the_largest():
    market = pd.Series({"Technology": 0.35, "Energy": 0.03})
    crowded = health.largest_sector(pd.Series({"Technology": 0.4, "Energy": 0.3, "Cash": 0.3}), market, "The S&P 500", "S&P 500")
    assert crowded.title == "30% is in energy" and crowded.text == "The S&P 500 has 3%."
    even = health.largest_sector(pd.Series({"Technology": 0.4, "Energy": 0.05, "Cash": 0.55}), market, "The S&P 500", "S&P 500")
    assert even.title == "40% is in technology"
    assert health.largest_sector(pd.Series({"Cash": 0.6, xray.OTHER: 0.4}), market, "", "") is None
    assert "next to nothing" in health.largest_sector(pd.Series({"Real Estate": 1.0}), market, "The S&P 500", "").text


def test_the_most_serious_comes_first_and_every_company_is_named():
    forecasts = pd.DataFrame([forecast(-0.37, 41, 0, 22), forecast(-0.04), forecast(-1.0)], index=["E", "C", "D"])
    filings = pd.DataFrame([filing("A", "2026-12-04", "NT 10-Q"), filing("A", "2026-12-09", "10-Q")])
    found = health.look(["A", "B", "C", "D", "E"], SUMMARY, FLAGS, forecasts, filings)
    assert [(finding.label, finding.tickers) for finding in found] == [
        ("2 Warning Signs", ("B",)), ("1 Warning Sign", ("A",)), ("Forecasts Cut", ("D",)), ("Forecasts Cut", ("E",)), ("Late Report", ("A",)), ("Nothing Found", ("C",)),
    ]
    assert found[0].text == "First. Second." and found[0].when == "Newest since December 8" and found[1].when == "Since December 8"
    assert "expect a loss" in found[2].text and "37% less profit" in found[3].text and "22 of 41 cut and none raised" in found[3].text
    assert found[4].text == "It told the SEC that its quarterly report would be late, then filed it on December 9."


def test_a_company_without_a_check_is_not_called_healthy():
    found = health.look(["C", "D", "X"], SUMMARY, FLAGS, None, None)
    assert [(finding.kind, finding.tickers) for finding in found] == [(health.CLEAR, ("C",)), (health.UNKNOWN, ("D", "X"))]
    assert [finding.kind for finding in health.look(["C"], None, None, None, None)] == [health.UNKNOWN]
    assert health.look([], SUMMARY, FLAGS, None, None) == []


def test_a_company_that_warned_the_sec_is_not_called_clear():
    notice = pd.DataFrame([filing("C", "2026-12-04", "NT 10-K")])
    assert not health.look(["C"], SUMMARY, FLAGS, None, notice, {"C": {"late"}})  # the top of the page says it
    assert [found.kind for found in health.look(["C"], SUMMARY, FLAGS, None, notice, {"C": {"debt"}})] == [health.REPORT]
    assert [found.tickers for found in health.look(["C", "E"], SUMMARY, FLAGS, None, None, {"C": {"debt"}})] == [("E",)]


def test_small_or_thin_cuts_say_nothing():
    forecasts = pd.DataFrame([forecast(-0.2, 3), forecast(-0.2, 9, 5, 4), forecast(np.nan)], index=["C", "E", "D"])
    assert {finding.kind for finding in health.look(["C", "D", "E"], SUMMARY, FLAGS, forecasts, None)} == {health.CLEAR, health.UNKNOWN}


def test_a_report_that_never_came_and_a_day_from_a_report():
    late = health.look(["C"], SUMMARY, FLAGS, None, pd.DataFrame([filing("C", "2026-11-30", "10-Q"), filing("C", "2026-12-04", "NT 10-K")]))[0]
    assert "yearly report would be late. It hasn't filed it since" in late.text and late.when == "December 4"
    assert health.look(["I.NS"], SUMMARY, FLAGS, None, None)[0].when == "Numbers to March 31"
