"""Sentences that visitors may write on Create Your Own, and the rules they become."""

import pytest

import plain_words
import scan_engine as scans

INDUSTRIES = ["Banks - Regional", "Biotechnology", "Oil & Gas E&P", "Software - Application", "Software - Infrastructure"]


def read(text, country="us", known=None):
    return plain_words.understand(text, country, known or set(scans.FIELDS), INDUSTRIES, 10 if country == "us" else 50_000)


@pytest.mark.parametrize("text, rules", [
    ("profitable companies with little debt whose sales are growing", ["Net Margin > 0", "Debt to Equity < 0.5", "Revenue Growth > 10"]),
    ("Large companies with no debt and growing profits", ["Market Cap > 10", "Total Debt = 0", "Profit Growth > 10"]),
    ("not profitable, but growing sales and profits", ["Net Margin < 0", "Revenue Growth > 10", "Profit Growth > 10"]),
    ("dividend yield over 3% and p/e below 15", ["Dividend Yield > 3", "P/E < 15"]),
    ("companies worth more than $10 billion with sales growing over 20%", ["Market Cap > 10", "Revenue Growth > 20"]),
    ("market cap between 500 million and 2 billion", ["Market Cap >= 0.5", "Market Cap <= 2"]),
    ("profits growing 12.5% a year", ["Profit Growth >= 12.5"]),
    ("stocks under $20 near their 52-week high", ["Price < 20", "Below 52-Week High < 5"]),
    ("more cash than debt, and buying back shares", ["Cash > Total Debt", "1-Year Share Change < 0"]),
    ("cheap stocks", ["Forward P/E > 0", "Forward P/E < 20"]), ("not too expensive", ["Forward P/E > 0", "Forward P/E < 20"]),
    ("no red flags", ["Red Flags = 0"]), ("sales growing for 5 years", ["5-Year Sales Growth > 10"]),
])
def test_known_words_become_rules(text, rules):
    found = read(text)
    assert found.rules == rules and not found.unknown and not found.missing


def test_every_rule_can_be_read_by_the_screener():
    for _, rules in plain_words.MEANINGS:
        text = rules.format(large=10, small=2, low=2, high=10)
        assert " AND ".join(scans.split_rules(text)) == scans.with_names(text)
        assert all(token in scans.FIELDS for kind, token in scans._tokens(text) if kind == "field")
    assert set(plain_words.NAMES.values()) <= set(scans.FIELDS) and set(plain_words.SPANS.values()) <= set(scans.FIELDS)


def test_a_fall_is_a_negative_return():
    assert [part.replace(" ", "") for part in read("down more than 20% this year").rules] == ["ReturnThisYear<-20"]
    assert read("up over 20% in the past year").rules == ["1-Year Return > 20"]


def test_kinds_of_companies_become_filters():
    found = read("cheap tech stocks in the S&P 500")
    assert (found.sectors, found.index, found.unknown) == (["Information Technology"], "S&P 500", [])
    assert read("banks or software companies") == ([], [], ["Banks - Regional", "Software - Application", "Software - Infrastructure"], None, [], [])


@pytest.mark.parametrize("text, unknown", [
    ("profitable companies with strong brands", ["strong brands"]), ("I want safe stocks", ["safe"]), ("not cheap stocks", ["not cheap"]),
    ("companies that don't pay a dividend", ["don't pay a dividend"]), ("profitable or cheap", ["or"]), ("stocks like Nvidia", ["nvidia"]),
    ("revenue over 1", ["revenue over 1"]), ("price over 3%", ["price over 3%"]), ("", []),
])
def test_what_it_does_not_know_comes_back_in_the_same_words(text, unknown):
    assert read(text).unknown == unknown


def test_each_country_counts_in_its_own_money():
    assert read("indian companies worth over 5,000 crore", "in").rules == ["Market Cap > 5000"]
    assert read("market cap over 2 lakh crore", "in").rules == ["Market Cap > 200000"]
    assert read("market cap over $5 billion", "in").unknown == ["market cap over $5 billion"]


def test_a_figure_that_a_country_lacks_is_named():
    found = read("insiders are buying and profitable", "in", set(scans.FIELDS) - {"Insider Buyers"})
    assert (found.missing, found.rules) == (["insiders are buying"], ["Net Margin > 0"])


def test_long_and_odd_texts_do_no_harm():
    for text in ("a" * 5000, "(" * 200, "growing " * 100, "\0\1\0", "more than 5 " * 40, "<script>alert(1)</script>", "$$$ %%% ..,,"):
        read(text)
