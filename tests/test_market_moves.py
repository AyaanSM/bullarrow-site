"""The numbers on the chart of a fund, an index, gold, oil or a cryptocurrency: which days get one, and what stands beside them."""

import numpy as np
import pandas as pd

import market_moves as moves
import tool_data

DAYS = pd.bdate_range("2025-06-02", "2026-06-30")
BIG = pd.Timestamp("2026-03-11")


def closes(jump=0., size=.002, days=DAYS, on=BIG):
    steps = pd.Series(np.where(np.arange(len(days)) % 2, size, -size), index=days)
    steps[on] = jump
    return 100 * (1 + steps).cumprod()


def one(symbol, jump, others, reports=None, fund=None):
    found = moves.cards(symbol, closes(jump), others, reports or {}, fund)
    assert [card["day"] for card in found] == ["2026-03-11"]
    return found[0]


def test_a_bond_fund_falls_beside_a_rising_rate():
    rate = closes(size=.0002) / 25
    rate[rate.index >= BIG] += .15
    card = one("TLT", -.02, {"^TNX": rate}, {"2026-03-11": ("cpi", "https://www.bls.gov/x")})
    assert card["title"] == "The 10-year interest rate rose that day." and "It rose 0.15 points." in card["text"] and card["found"]
    assert card["text"].endswith("The inflation report came out that day too.") and card["url"] and "Labor" in card["filed"]


def test_something_that_went_the_wrong_way_explains_nothing():
    card = one("XLK", -.05, {"^GSPC": closes(.03)}, {"2026-03-11": ("jobs", "x")}, moves.STOCKS)
    assert not card["found"] and "The S&P 500 rose 3.0%." in card["text"] and card["url"] is None  # reports are only named where the test found more of them


def test_the_whole_market_shows_its_sectors():
    others = {symbol: closes(-.04 if symbol != "XLU" else .01) for symbol in moves.SECTORS} | {"XLE": closes(-.09)}
    card = one("SPY", -.03, others)
    assert card["title"] == "10 of the 11 sectors of the market fell that day." and card["text"] == "Energy fell 9.0%, the most. Utilities rose 1.0%."


def test_a_report_alone_stands_in_the_title():
    card = one("GC=F", .04, {"DX-Y.NYB": closes(.0001), "^TNX": closes(size=.0002) / 25}, {"2026-03-11": ("fed", "https://www.federalreserve.gov/x")})
    assert card["title"] == "The Federal Reserve announced a decision that day." and card["found"]


def test_what_gets_no_numbers():
    assert moves.cards("NG=F", closes(.2), {}, {}) == [] and moves.cards("^N225", closes(.2), {}, {}) == []
    assert moves.cards("SGOV", closes(.001, .0001), {}, {}) == []
    negative = closes(.1)
    negative[BIG] = -37.
    assert moves.cards("CL=F", negative, {}, {}) == []


def test_reports_have_a_day_and_an_address():
    past, recent = pd.read_csv(tool_data.PAST_REPORTS_FILE), pd.read_csv(tool_data.SOURCES["report_days"])
    days = moves.report_days(past, recent, "2026-12-30")
    assert max(days) <= "2026-12-30" and min(days).startswith("2005") and {name for name, _ in days.values()} == set(moves.REPORTS)
    assert days["2024-09-18"] == ("fed", "https://www.federalreserve.gov/newsevents/pressreleases/monetary20240918a.htm")
    assert days["2024-09-11"] == ("cpi", "https://www.bls.gov/news.release/archives/cpi_09112024.htm")
    assert sum(url.endswith(".nr0.htm") for _, url in days.values()) == 2
    per_year = past.groupby(["report", past["date"].str[:4]]).size()
    assert per_year.drop("2021", level=1).between(8, 12).all()


def test_nothing_says_why():
    words = " ".join([moves.NOTE, moves.NO_PROOF, *moves.SAID.values(), *(text for text, _ in moves.REPORTS.values())])
    assert "because" not in words and "buy" not in words
