"""The page of one market: what it counts from the closes, and that every market has a page that is found."""

import re

import numpy as np
import pandas as pd
import pytest

import countries
import market_facts as facts
import market_names as names
import funds_view
import market_page


def line(values, start="2010-01-01", freq="D"):
    return pd.Series(np.array(values, dtype=float), index=pd.date_range(start, periods=len(values), freq=freq))


def test_a_fall_lasts_from_a_record_until_that_record_is_reached_again():
    closes = line([100, 110, 60, 80, 110, 120, 90, 100])
    first, second = facts.deepest(closes)
    assert (round(first.depth, 4), first.high, first.low, first.back) == (round(60 / 110 - 1, 4), closes.index[1], closes.index[2], closes.index[4])
    assert (second.depth, second.high, second.back) == (-.25, closes.index[5], None)


def test_falls_agree_with_the_running_record_on_a_random_walk():
    closes = line(100 * np.exp(np.random.default_rng(3).normal(0, .02, 3000).cumsum()))
    assert facts.deepest(closes)[0].depth == pytest.approx(float((closes / closes.cummax() - 1).min()))


def test_every_day_counts_once_as_the_day_of_buying():
    closes = line(np.linspace(100, 300, 365 * 5))
    one, *_ = facts.held(closes)
    assert one.years == 1 and one.higher == 1 and one.latest == pytest.approx(closes.iloc[-1] / closes[closes.index[-1] - pd.DateOffset(years=1)] - 1)
    assert [each.years for each in facts.held(closes)] == [1]  # three years don't fit twice into five


def test_what_stands_before_a_long_gap_and_a_currency_slip_are_left_out():
    whole = pd.concat([line([1.0] * 10), line([2.0] * 10, "2011-01-01")])
    assert (facts.clean(whole) == 2).all()
    slipped = line([1.0, 1.01, 1.0, 1.4, 1.0, 1.01, 1.0])
    assert facts.clean(slipped, True).max() < 1.05 and facts.clean(slipped).max() == 1.4


def test_beside_the_stock_market_from_its_record_to_its_low():
    market, own = line([100, 120, 90, 125]), line([10, 10, 12, 11])
    found, = facts.beside(own, market)
    assert found.market == pytest.approx(-.25) and found.own == pytest.approx(.2)


@pytest.mark.parametrize("country", [countries.US, countries.INDIA])
def test_every_market_has_an_address_of_its_own(country):
    said = list(names.slugs(country).values())
    assert len(set(said)) == len(said) and all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", one) for one in said)
    assert names.slugs(countries.US)["BTC-USD"] == "bitcoin" and names.slugs(countries.US)["GC=F"] == "gold"


def test_every_currency_can_be_said_in_a_sentence():
    assert {symbol for symbol in names.WORLD if symbol.endswith("=X")} == set(market_page.MONEY)


def test_a_title_has_capitals_on_its_main_words():
    assert market_page.title("the British pound") == "The British Pound" and market_page.title("the 10-year rate") == "The 10-Year Rate"
    assert market_page.other_side("JPY=X") == " against the Japanese Yen" and market_page.other_side("GC=F") == ""


def test_the_story_says_how_dividends_are_counted_in_plain_words():
    days = pd.bdate_range("2018-01-01", "2026-06-30")
    bars = pd.DataFrame({name: np.linspace(50, 100, len(days)) for name in ("open", "high", "low", "close")}, index=days)
    found = facts.story("Gold", "gold", "Gold", "The price was", bars, bars, [], True, "$", 2)
    assert re.fullmatch(r"\$10,000 put into gold five years ago is \$[\d,]+ now\. In the S&P 500 it would be \$[\d,]+, without its dividends\.", found["means"])
    alone = facts.story("The euro", "the euro", "Euro", "The price was", bars, bars, [], False, "$", 4, alone=True)
    assert alone["market"] == [] and alone["unmarked"] and "S&P" not in alone["means"]


def test_indias_own_markets_stand_beside_indias_stocks():
    assert market_page.base_of("^CNXIT").name == market_page.base_of("GOLDBEES.NS").name == "Nifty 50"
    assert {market_page.base_of(symbol).name for symbol in ("BTC-USD", "^NSEI", "^N225", "NIFTYBEES.NS", "GLD")} == {"S&P 500"}


def test_two_currencies_are_not_both_dollars():
    days = pd.bdate_range("2020-01-01", "2026-12-30")
    bars = pd.DataFrame({name: range(100, 100 + len(days)) for name in ("open", "high", "low", "close")}, index=days, dtype=float)
    abroad = facts.story("The Nikkei 225", "the Nikkei 225", "Index", "The index stood at", bars, bars, [], False, "", 0, money="")
    assert "$" not in abroad["means"] and "each in its own currency" in abroad["means"]
    assert "₹10,000 put into" in facts.story("The Nifty IT", "the Nifty IT", "Index", "The index stood at", bars, bars, [], False, "", 0, money="₹")["means"]


def test_a_fall_that_began_before_the_prices_is_set_aside():
    closes = line([100, 60, 110, 70, 120])
    falls = facts.deepest(closes)
    assert [fall.high for fall in facts.under_way(falls, closes)] == [closes.index[0], closes.index[2]]  # both within the first month
    closes = line([100, *[60] * 40, 110, 70, 120])
    assert [fall.high for fall in facts.under_way(facts.deepest(closes), closes)] == [closes.index[0]]


def test_the_weeks_in_which_two_markets_went_together():
    days = pd.date_range("2015-01-02", periods=300, freq="W-FRI")
    rising, zigzag = pd.Series(np.arange(300.) + 10, days), pd.Series([10. + at % 2 for at in range(300)], days)
    assert facts.same_way(rising, rising) == 1 and facts.same_way(rising, rising, flip=-1) == 0
    assert facts.same_way(rising, zigzag) == .5
    assert facts.same_way(rising[:50], rising[:50]) is None


def test_the_yen_falls_when_a_dollar_buys_more_of_it():
    story = market_page.story_of("JPY=X")
    if story:
        gone = story["change"] / (1 + story["change"])
        assert story["turned"] == "the yen" and f"so the yen {'lost' if gone > 0 else 'gained'} {abs(gone):.0%} of its value" in story["head"]


def test_the_head_says_how_far_it_is_below_its_high():
    days = pd.bdate_range("2019-01-01", "2026-12-30")
    closes = np.concatenate([np.linspace(100, 300, len(days) - 100), np.linspace(300, 200, 100)])
    bars = pd.DataFrame({name: closes for name in ("open", "high", "low", "close")}, index=days)
    head = facts.story("Gold", "gold", "Gold", "The price was", bars, bars, [], True, "$", 2)["head"]
    assert "It is now 33% below its record of" in head and "On the way" not in head


def test_the_chart_marks_only_days_with_a_reason():
    days = [{"day": "2025-01-02", "move": -.1, "known": False, "short": "?"}, {"day": "2025-02-03", "move": .06, "known": True, "short": "Fed Decision"}, {"day": "2025-03-03", "move": .09, "known": True, "short": "All 11 Sectors Rose"}]
    assert [one["day"] for one in facts.known(days)] == ["2025-02-03"]


def test_the_two_share_classes_of_a_fund_name_each_other():
    row = pd.Series({"ticker": "VFIAX", "kind": "Mutual Fund"})
    assert "fund=VOO" in funds_view.twin_words(row, "VOO") and "once a day" in funds_view.twin_words(row, "VOO")


def test_a_title_counts_exactly_the_falls_in_its_table():
    for symbol in ("BTC-USD", "GC=F", "SI=F", "^NDX"):
        found = market_page.facts_of(symbol)
        if not found or not found["falls"]:
            continue
        heading, _, body = market_page.falls_block(symbol, found)
        if " Fell " in heading:
            count = re.search(r"(Once|Twice|\d+ Times) since", heading)[1]
            assert body.count("<tr>") - 1 == min({"Once": 1, "Twice": 2}.get(count) or int(count.split()[0]), 8), heading


def test_what_the_dollar_has_to_do_with_a_metal():
    said = market_page.about_dollar("The dollar fell that day. It fell 2.0%. The inflation report came out that day too.", "Gold")
    assert said == "The dollar fell 2.0% that day. Gold is priced in dollars, so a weaker dollar makes it cheaper for buyers abroad. The inflation report came out that day too."
    assert market_page.about_dollar("Something else.", "Gold") == "Something else."


def test_the_worth_of_all_coins_reads_the_same_in_python_and_in_the_browser():
    assert [market_page.worth(value) for value in (1.0235e12, 3.87e9, 45.2e9, 215e6)] == ["$1.02 trillion", "$3.87 billion", "$45.2 billion", "$215 million"]
    assert market_page.coins(21e6) == "21 million"


def test_a_currency_counts_the_day_of_an_event_from_the_next_close():
    days = pd.bdate_range("2022-01-03", "2026-12-30")
    closes = pd.Series([100 + .1 * (at % 2) for at in range(len(days))], days)
    closes["2022-12-21":] *= .96  # the Bank of Japan spoke on the 20th, and Yahoo's close of a day is the price when it begins
    found = market_page.data.currency_story_days("JPY=X", closes)
    assert [one["day"] for one in found] == ["2022-12-20"] and -.045 < found[0]["move"] < -.035


def test_a_rise_soon_after_a_fall_has_its_own_number():
    days = [{"day": "2026-03-06", "move": .12, "known": True, "short": "Hormuz Nearly Closed"}, {"day": "2026-04-08", "move": -.16, "known": True, "short": "Ceasefire"}, {"day": "2026-04-20", "move": .05, "known": True, "short": "Third"}]
    assert [one["day"] for one in facts.known(days)] == ["2026-03-06", "2026-04-08"]
