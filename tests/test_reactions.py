"""What stocks do on days when something else jumps, and after their own results."""

import json
import re

import numpy as np
import pandas as pd
import pytest

import results_moves as results
import what_moves as what

DAYS = pd.bdate_range("2021-12-27", "2026-12-24")
JUMPS = DAYS[10::20]


def closes(oil=.05, follows=.03, later=None, agrees=True):
    """Oil jumps every twentieth day. FOLLOW rises with it, until a year ago only if later says something else, and FLAT doesn't care."""
    rng = np.random.default_rng(1)
    moves = pd.DataFrame(rng.normal(0, .002, (len(DAYS), 14)), index=DAYS, columns=["SPY", "USO", "FOLLOW", "SMALL", *(f"FLAT{n}" for n in range(10))])
    moves.loc[JUMPS, "USO"] = oil
    moves["CL=F"] = moves["USO"] if agrees else 0.0
    moves.loc[JUMPS, ["FOLLOW", "SMALL"]] += follows
    if later is not None:
        moves.loc[JUMPS[JUMPS > DAYS[-1] - pd.DateOffset(years=1)], "FOLLOW"] = later
    return (1 + moves).cumprod() * 100


SIZES = pd.Series({"FOLLOW": 1e11, "SMALL": 1e9, **{f"FLAT{n}": 1e9 for n in range(10)}})


def test_a_stock_that_follows_oil_is_found_and_checked_on_the_past_year():
    found = what.measure(closes(), SIZES)
    assert list(found["events"]) == ["oil_up"]
    event = found["events"]["oil_up"]
    assert event["days"] == len(JUMPS) and event["last"] == f"{JUMPS[-1]:%Y-%m-%d}" and event["move"] == pytest.approx(.05)
    average, share, last = found["stocks"]["FOLLOW"][0]
    assert average == pytest.approx(.03, abs=.002) and share == 1 and last == pytest.approx(.03, abs=.01)
    assert "SMALL" in found["stocks"] and "SMALL" not in str(event["lists"])  # a visitor may own it, but it is too small for a list
    json.dumps(found)


def test_a_list_that_stopped_being_right_is_not_shown():
    prices = closes(later=-.03)[["SPY", "USO", "CL=F", "FOLLOW"]]
    assert what.measure(prices, SIZES)["events"] == {}


def test_a_fund_that_moves_alone_does_not_count():
    """Such as on the day of a payout that isn't recorded yet."""
    assert what.measure(closes(agrees=False), SIZES)["events"] == {}


def test_a_rate_moves_in_points_and_a_fall_counts_below_its_limit():
    prices = pd.DataFrame({"SPY": 100.0, "^TNX": [4.0, 4.12, 4.13, 4.0]}, index=DAYS[:4])
    moves = what.daily_moves(prices, ["^TNX"])
    assert list(what.happened(moves, what.EVENTS["rates_up"])) == [DAYS[1]] and list(what.happened(moves, what.EVENTS["rates_down"])) == [DAYS[3]]


def test_new_york_counts_for_the_next_day_in_india():
    """Monday's fall in New York is known on Tuesday morning, and Friday's on Monday."""
    abroad = pd.DataFrame({"SPY": [100.0, 98.0, 98.0, 90.0]}, index=pd.to_datetime(["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-24"]))
    days = pd.to_datetime(["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"])
    known = what.night_before(abroad, days)["SPY"]
    assert np.isnan(known.iloc[0]) and known.iloc[1:].tolist() == [100, 98, 98, 98, 90]
    moves = what.daily_moves(pd.DataFrame({"^NSEI": 100.0, "SPY": known}, index=days), market="^NSEI")
    assert list(what.happened(moves, what.INDIAN_EVENTS["us_down"])) == [pd.Timestamp("2026-12-22"), pd.Timestamp("2026-12-28")]


def test_india_is_measured_against_its_own_index():
    prices = closes().rename(columns={"SPY": "^NSEI", "USO": "GOLDBEES.NS"}).drop(columns="CL=F")
    assert what.measure(prices, SIZES, what.INDIA)["events"] == {}  # nobody is worth 20,000 crore
    assert "FOLLOW" in what.measure(prices, SIZES * 10, what.INDIA)["events"]["gold_up"]["lists"]["up"]["tickers"]


def filing(form, at, items="", about=None):
    return {"form": form, "items": items, "about": about or at[:10], "accepted": at}


def test_the_results_are_the_last_word_before_each_full_report():
    filings = pd.DataFrame([
        filing("8-K", "2026-04-01T12:00:00Z", "2.02,9.01"),  # an early warning
        filing("8-K", "2026-04-20T20:30:00Z", "2.02,9.01"), filing("10-Q", "2026-04-20T21:00:00Z"),
        filing("8-K", "2026-05-20T12:00:00Z", "5.02"),
        filing("10-Q", "2026-07-20T11:00:00Z"), filing("8-K", "2026-07-20T11:05:00Z", "2.02"),  # the full report went first
        filing("8-K", "2026-10-20T11:00:00Z", "2.02"),  # its full report isn't out yet
    ])
    assert [f"{time:%m-%d %H}" for time, _ in results.times(filings)] == ["04-20 20", "07-20 11", "10-20 11"]


def test_a_filing_that_came_late_or_twice_says_from_when_it_could_be():
    late = [filing("8-K", "2026-04-20T20:30:00Z", "2.02", about="2026-04-15"), filing("10-Q", "2026-04-28T21:00:00Z")]
    twice = [filing("8-K", "2026-07-20T12:00:00Z", "2.02"), filing("8-K", "2026-07-23T12:00:00Z", "2.02"), filing("10-Q", "2026-07-30T11:00:00Z")]
    next_morning = [filing("8-K", "2026-10-19T11:00:00Z", "2.02", about="2026-10-16"), filing("10-Q", "2026-10-30T11:00:00Z")]  # told on a Friday evening
    firsts = [first for _, first in results.times(pd.DataFrame(late + twice + next_morning))]
    assert firsts == [pd.Timestamp("2026-04-15"), pd.Timestamp("2026-07-20"), None]


def test_a_day_that_is_not_sure_counts_only_if_it_was_the_busiest():
    days = pd.to_datetime(["2026-04-14", "2026-04-15", "2026-04-16", "2026-04-17"])
    prices, when = pd.Series([100.0, 101, 102, 91.8], index=days), [(pd.Timestamp("2026-04-17T11:00:00Z"), days[1])]
    assert results.reactions(when, prices, pd.Series([9, 1, 2, 5], index=days)) == [(days[3], pytest.approx(-.1))]
    assert results.reactions(when, prices, pd.Series([1, 1, 5, 5], index=days)) == []


def test_a_report_after_the_close_moves_the_next_day():
    prices = pd.Series([100, 110, 99, 99], index=pd.to_datetime(["2026-04-20", "2026-04-21", "2026-04-22", "2026-04-23"]), dtype=float)
    volumes = prices * 0 + 1
    after = results.reactions([(pd.Timestamp("2026-04-20T20:30:00Z"), None)], prices, volumes)
    before = results.reactions([(pd.Timestamp("2026-04-22T11:00:00Z"), None)], prices, volumes)
    assert after == [(pd.Timestamp("2026-04-21"), pytest.approx(.1))] and before == [(pd.Timestamp("2026-04-22"), pytest.approx(-.1))]
    assert results.reactions([(pd.Timestamp("2026-05-20T11:00:00Z"), None)], prices, volumes) == []  # no price yet
    assert results.usual([.01, -.02, .03]) is None and results.usual([.01, -.02, .03, -.04, .05, .06]) == pytest.approx(.035)


def test_every_title_says_what_happened():
    import what_moves_view as view

    name = lambda ticker: ticker
    event, rows = what.EVENTS["bitcoin_up"], lambda *last: [{"ticker": f"S{n}", "average": .05, "share": .8, "last": value} for n, value in enumerate(last)]
    about = {"move": .067, "market": -.004, "lists": {"up": {"tickers": ["S0"]}}}
    title, detail = view.story(event, about, rows(.06, -.02, .003, -.06, -.04, .004), name)
    assert title == "Bitcoin Jumped 6.7%. Three Stocks That Usually Beat the Market Fell This Time."
    assert "S3, S4 and S1 beat the S&P 500 on 80% of such days. This time they fell 2.0% to 6.0%" in detail
    assert view.story(event, about, rows(.06, .02, .01), name)[0].endswith("All Three Stocks That Usually Beat the Market Did So Again.")
    assert view.story(event, about, rows(.06, .02, .01, .02, -.02), name)[0].endswith("Four of Five Stocks That Usually Beat the Market Did So Again.")
    lagging = about | {"lists": {"up": {"tickers": []}, "down": {"tickers": ["S0"]}}}
    assert view.story(event, lagging, rows(-.06, -.02, -.01), name)[0].endswith("All Three Stocks That Usually Trail the Market Did So Again.")


def test_the_saved_numbers_make_a_page():
    from streamlit.testing.v1 import AppTest

    def draw_page():
        import look
        import markets_view

        markets_view.draw_markets(look.colors(False))

    for view, sign in (("What Moves What", "wm-event-0"), ("Calendar", "rw")):
        page = AppTest.from_function(draw_page, default_timeout=60)
        page.session_state["view"] = view
        page.run()
        assert not page.exception
        body = "".join(part.proto.body for part in page.get("html"))
        assert sign in body or view == "Calendar" and page.get("html")
        assert "nan" not in re.sub(r"<style>.*?</style>", "", body, flags=re.S).lower().replace("finan", "").replace("rnan", "")


def test_what_moves_today_and_how_near_it_is_to_a_big_move():
    board = {"CL=F": {"change": .03, "time": 100}, "GC=F": {"change": -.05, "time": 100}, "^TNX": {"change": .01, "points": .05, "time": 100}, "BTC-USD": {"change": .2, "time": 1}}
    oil, rate, gold = what.moving(board, what.EVENTS, 50)  # the price of bitcoin is from another day
    assert (oil.name, oil.key, round(oil.part, 2)) == ("Oil", "oil_up", .75) and (rate.points, rate.move, round(rate.part, 2)) == (True, .05, .5)
    assert (gold.key, gold.part) == ("", 0)  # a fall of gold has no list
    assert {event.symbol for event in [*what.EVENTS.values(), *what.INDIAN_EVENTS.values()]} <= {*what.NOW}


def test_the_page_says_that_there_was_no_big_move():
    import what_moves_view as view
    day, oil = pd.Timestamp("2026-12-29"), what.Moving("Oil", .03, False, "oil_up", .75)
    assert "<h1>No Big Move Today. Oil Comes Closest: Up 3.0%.</h1>" in view.today_html([oil], what.EVENTS, True, day) and "big from 4%" in view.today_html([oil], what.EVENTS, True, day)
    assert "<h1>Oil Was Up 5.0% on Tuesday. That Was a Big Move.</h1>" in view.today_html([oil._replace(move=.05, part=1.25)], what.EVENTS, False, day)
    assert "<h1>No Big Move Today. China Stocks Come Closest" in view.today_html([oil._replace(name="China Stocks")], what.EVENTS, True, day) and not view.today_html([], what.EVENTS, True, day)
