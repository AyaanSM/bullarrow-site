"""Checks the numbers and the words of the Markets page's Research tab. No network needed."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import market_history
import research_engine as engine
import research_view as view

DAYS = pd.bdate_range("2026-06-01", periods=80)
TODAY = pd.Timestamp("2026-12-27")


def closes(end, count=1):
    """Stocks that go from 100 to their end over the last 63 trading days."""
    return pd.DataFrame({f"S{n}": np.r_[np.full(17, 100.0), np.linspace(100, end if np.isscalar(end) else end[n], 63)] for n in range(count)}, index=DAYS)


def stocks(count, **more):
    names = [f"S{n}" for n in range(count)]
    return pd.DataFrame({"company": names, "sector": "Energy", "industry": "Oil", "marketCap": 1e9, "return3m": .1, "quarterSalesGrowth": .1, "overAverage200": .1,
                         "forecastAnalysts": 5.0, "forecastChange": .1} | more, index=names)


def test_the_index_and_its_stocks_go_different_ways():
    prices = closes([110] * 45 + [90] * 15, 60)
    index = closes(95)["S0"]
    found = engine.surface(prices, index, 62)
    assert (found["up"], found["total"]) == (45, 60)
    assert found["index"] == pytest.approx(-.05) and found["other"] == pytest.approx(.1)
    assert len(found["line"]) == len(found["other_line"]) == 63 and found["line"][0] == 0
    assert engine.surprise(found) == pytest.approx(.25)
    assert engine.surprise(found | {"index": .05}) == 0


def test_a_missing_day_of_the_fund_is_filled_and_a_longer_gap_hides_the_part():
    prices, index = closes(110, 60), closes(95)["S0"].copy()
    index.iloc[-2:] = np.nan
    assert not np.isnan(engine.surface(prices, index, 5)["line"]).any()
    index.iloc[-20:] = np.nan
    assert engine.surface(prices, index, 5) is None
    assert engine.surface(prices.iloc[:, :10], closes(95)["S0"], 5) is None  # too few stocks


def test_points_add_up_to_the_index_or_are_not_shown():
    moves, sizes = pd.Series({"A": -.10, "B": .05}), pd.Series({"A": 90.0, "B": 105.0})  # both were worth 100
    points = engine.contributions(moves, sizes, -.025)
    assert points.round(6).to_dict() == {"A": -5, "B": 2.5} and points.index[0] == "A"
    assert engine.contributions(moves, sizes, .05).empty


def test_groups_by_size_take_every_stock_once():
    moves = pd.Series([.1] * 50 + [-.1] * 300, index=[f"S{n}" for n in range(350)])
    groups = engine.by_size(moves, pd.Series(range(350, 0, -1), index=moves.index, dtype=float))
    assert [(name, count, share) for name, count, share, _ in groups] == [("50 Largest", 50, 1), ("Next 200", 200, 0), ("Next 250", 100, 0)]


def test_new_shares_are_no_warning_and_unchecked_companies_do_not_count():
    table = stocks(40)
    summary = pd.DataFrame({"status": ["checked"] * 30 + ["unavailable"] * 10}, index=table.index)
    flags = pd.DataFrame({"ticker": ["S0", "S1", "S1", "S2"], "flag": ["cash_gap", "cash_gap", "inventory", "dilution"], "since": ["2026-12-20", "2026-01-01", "2026-01-01", "2026-12-20"]})
    row = engine.sector_warnings(table, summary, flags).loc["Energy"]
    assert (row["warned"], row["checked"]) == (2, 30)
    found = engine.warning_map(table, summary, flags, TODAY)
    assert found["recent"] == ["S0"] and found["usual"] == pytest.approx(2 / 30)
    assert engine.warning_map(table, summary, flags.drop(columns="since"), TODAY)["recent"] is None
    assert "Financials" not in engine.sector_warnings(table.assign(sector="Financials"), summary, flags).index
    assert engine.warning_map(table.head(10), summary.head(10), flags, TODAY) is None


def test_a_trade_reported_by_two_owners_counts_once():
    trades = pd.DataFrame({"ticker": ["S0", "S0", "S1", "S2"], "date": ["2026-12-20", "2026-12-20", "2026-12-20", "2026-09-01"], "kind": ["Buy", "Buy", "Sale", "Buy"],
                           "insider": ["Fund", "Its Boss", "C", "D"], "shares": 5, "price": 2.0, "value": 10.0})
    found = engine.insider_companies(trades, stocks(3), TODAY)
    assert found["ticker"].tolist() == ["S0", "S1"]


def test_net_dollars_of_the_newest_quarter():
    moves = pd.DataFrame({"investor": "x", "quarter": ["2026-09-30"] * 3 + ["2026-06-30"], "ticker": ["S0", "S0", "S1", "S0"], "shares": [10, 0, 5, 9], "sharesBefore": [5, 7, np.nan, 1], "amount": [100.0, 300, 50, 999]})
    found = engine.investor_moves(moves, stocks(2))
    assert found.groupby("ticker")["net"].sum().to_dict() == {"S0": -200, "S1": 50}


def test_option_money_covers_the_newest_five_days():
    session = lambda day: {"day": day, "rows": [["id", "S0", "Call", 1, "x", 10, 1, 2.0, 0, None], ["id", "SPY", "Put", 1, "x", 10, 1, 2.0, 0, None]]}
    money = engine.option_money([session(f"2026-12-{day}") for day in (23, 16, 17, 18, 21, 22)], stocks(1))
    assert money.to_dict() == {"S0": 5 * 2000}


def test_the_most_divided_sector_has_a_good_and_a_bad_sign():
    score = pd.DataFrame({"price": [.9, .4, -.2], "raised": [.8, -.6, -1], "warn": [np.nan, -.1, -.9]}, index=["Good", "Mixed", "Bad"])
    assert engine.most_divided(score) == "Mixed"
    assert engine.disagreement(score.loc["Mixed"]) == ("price", "raised")
    assert engine.disagreement(score.loc["Good"]) == ("price", "raised")


def test_sellers_and_options_are_no_bad_sign():
    rows = engine.sectors(stocks(6), stocks(6), trades=pd.DataFrame({"ticker": ["S0", "S1"], "kind": "Sale", "sector": "Energy"}), options=pd.Series({"S0": 9.0}))
    assert rows.loc["Energy", ["buying", "selling", "options"]].tolist() == [0, 2, 9]
    score = engine.scores(rows)
    assert score.at["Energy", "insiders"] == 0 and "options" not in score


def test_similar_weeks_start_a_month_apart():
    days = pd.bdate_range("2000-01-03", periods=3000)
    steps = np.full(3000, .0003)
    steps[::50] = .05  # one strong week each 50 days
    found = engine.weeks_like_this(pd.Series(100 * np.cumprod(1 + steps), index=days).iloc[:2953])
    assert found["kind"] == "strong" and 55 <= found["count"] <= 60 and sum(found["bins"]) == found["count"]
    assert found["share"] == 1
    flat = pd.Series(100.0, index=days)
    assert engine.weeks_like_this(flat)["kind"] == "quiet"
    assert engine.weeks_like_this(flat.iloc[:500]) is None


def test_moves_need_something_beside_them():
    table = pd.DataFrame({"company": list("ABCD"), "marketCap": [3e9, 3e9, 3e9, 1e9], "change": [.2, -.1, .3, .9], "timesNormal": [1.0, 3.0, 1.0, 9.0]}, index=list("ABCD"))
    found = engine.big_moves(table, filings={"A": {"topic": "Merger Paperwork"}})
    assert [(row["ticker"], row["times"]) for row in found] == [("A", None), ("B", 3.0)]


def test_how_rare_a_day_is():
    closes = pd.Series(np.cumprod(np.where(np.arange(2600) % 10 == 0, 1.02, .999)))
    assert engine.rarity(closes, .02) == pytest.approx(10, abs=.1)
    assert engine.rarity(closes, .03) == 0
    assert engine.rarity(closes, .0001) is None and engine.rarity(closes.head(100), .02) is None


def test_the_most_telling_event_of_a_row():
    import market_pulse as pulse
    trade = lambda ticker, kind, size, day="2026-12-23": {"day": pd.Timestamp(day), "ticker": ticker, "text": "Doe Jane, Director", "amount": f"{kind} ${size}M", "topic": kind, "size": size}
    trades = pd.DataFrame([trade("A", "Bought", 2), trade("B", "Sold", 9), trade("C", "Bought", 1), trade("D", "Bought", 7, "2026-12-01")])
    assert pulse.most_important("insiders", trades, TODAY, pulse.PAST, str) == ("A", "Doe Jane bought $2M of {name}")
    assert pulse.most_important("insiders", trades[trades["topic"].eq("Sold")], TODAY, pulse.PAST, str) is None
    news = pd.DataFrame([{"day": TODAY, "ticker": ticker, "text": "", "amount": "", "topic": topic, "size": size} for ticker, topic, size in (("A", "Other News", 9), ("B", "Leadership Change", 5), ("C", "Bankruptcy", 1))])
    assert pulse.most_important("announcements", news, TODAY, pulse.PAST, str) == ("C", "{name}: Bankruptcy")


import research_view as view  # noqa: E402

US, INDIA = view.INDEXES["us"], view.INDEXES["in"]


@pytest.mark.parametrize("words, index, up, title", [
    (US, -.037, 320, "The S&P 500 fell 4% in a month. Most of its stocks rose."), (US, .02, 400, "The S&P 500 rose 2% in a month. 8 in 10 of its stocks rose."),
    (INDIA, .08, 143, "The Nifty 50 rose 8% in a month. 7 in 10 Indian stocks fell."), (US, .0004, 251, "The S&P 500 barely moved in a month. About half of its stocks rose."),
    (US, .007, 251, "The S&P 500 rose 0.7% in a month. About half of its stocks rose."), (US, -.05, 5, "The S&P 500 fell 5% in a month. Nearly all of its stocks fell."),
])
def test_the_title_says_what_the_numbers_say(words, index, up, title):
    assert view.surface_title({"index": index, "up": up, "total": 500}, "in a month", words) == title


@pytest.mark.parametrize("value, text", [(.036, "+4%"), (-.036, "−4%"), (.001, "0%"), (-.004, "0%")])
def test_no_sign_before_zero(value, text):
    assert view.percent(value) == text


def test_names_are_escaped():
    assert view.link('A"B', "<b>Deere & Company") == '<a href="stock?stock=A%22B" target="_self">&lt;b&gt;Deere</a>'


def test_a_month_starts_on_the_same_day_as_on_every_other_page():
    days = pd.bdate_range("2026-06-01", "2026-12-28")
    found = engine.periods(days)
    assert found["Day"] == 1 and days[-1 - found["Month"]] == pd.Timestamp("2026-11-27") and days[-1 - found["3 Months"]] == pd.Timestamp("2026-09-28")
    assert set(engine.periods(days[-10:])) == {"Day", "Week"}
    assert market_history.measure(pd.Series(range(1, len(days) + 1), days, dtype=float), days[-1])["quarter"] == pytest.approx(len(days) / (len(days) - found["3 Months"]) - 1)


def test_the_index_itself_is_used_unless_its_last_day_is_missing(monkeypatch):
    days = pd.bdate_range("2026-12-21", "2026-12-28")
    fund, bars = pd.Series(1.0, days), pd.DataFrame({"close": 100.0}, index=days[:-1])
    monkeypatch.setattr(view.data, "load_bars", lambda _: bars)
    monkeypatch.setattr(view.today, "latest", lambda: None)
    assert view.index_closes("^NSEI", fund, days[-1]) is fund
    monkeypatch.setattr(view.today, "latest", lambda: {"board": {"^NSEI": {"price": 101.0}}})
    monkeypatch.setattr(view.market, "session_date", lambda _: days[-1].date())
    monkeypatch.setattr(view.market, "is_open", lambda *_: False)
    assert view.index_closes("^NSEI", fund, days[-1]).tolist()[-2:] == [100, 101]
    monkeypatch.setattr(view.market, "is_open", lambda *_: True)  # a price of the running day is none of the closes
    assert view.index_closes("^NSEI", fund, days[-1]) is fund


# ---------------------------------------------------------------- one day, and the morning after

import research_day  # noqa: E402


def _day(moves, index, other=None, sizes=None, past=None, index_past=(), is_open=False, day="2026-12-29"):
    moves = pd.Series(moves, index=[f"S{n}" for n in range(len(moves))])
    sizes = pd.Series(1e9 if sizes is None else sizes, index=moves.index)
    one = research_day.one_day(moves, index, moves.median() if other is None else other, DAYS[-2], DAYS[-1], sizes, True)
    past = pd.DataFrame(index=DAYS[:0], columns=moves.index, dtype=float) if past is None else past
    return one, research_day.facts(one, moves, past, pd.Series(index_past, dtype=float), US, "today" if is_open else "on Tuesday", is_open, lambda ticker: f"Company {ticker}", view.day_name)


def test_a_day_that_went_against_the_index_comes_first():
    one, found = _day([.01] * 60 + [-.01] * 40, -.004)
    assert found[0] == ("against", "The S&P 500 fell 0.4% on Tuesday, but most of its stocks rose.")
    assert _day([.01] * 60 + [-.01] * 40, -.004, is_open=True)[1][0][1] == "The S&P 500 is down 0.4% today, but most of its stocks are up."
    assert sum(count for *_, count in one["groups"]) == 100 and one["up"] == 60


def test_groups_count_every_stock_once():
    found = research_day.groups(pd.Series([-.5, -.03, -.0299, 0, .0001, .01, .0301]))
    assert [count for *_, count in found] == [2, 1, 0, 1, 2, 0, 0, 1]


def test_the_most_falling_stocks_in_a_while():
    past = pd.DataFrame(.01, index=DAYS, columns=[f"S{n}" for n in range(100)])
    past.iloc[10] = -.01
    said = dict(_day([-.01] * 80 + [.01] * 20, -.01, past=past)[1])["most in a while"]
    assert said == f"More S&P 500 stocks fell on Tuesday than on any day since {view.day_name(DAYS[10])}."
    past.iloc[-3] = -.01  # as bad a day last week, so nothing to tell
    assert "most in a while" not in dict(_day([-.01] * 80 + [.01] * 20, -.01, past=past)[1])


def test_one_company_can_turn_the_index():
    moves, sizes = [-.10] + [.001] * 99, [9e9] + [1e9] * 99  # it was worth 10 of about 109
    index = sum(size / (1 + move) * move for size, move in zip(sizes, moves)) / sum(size / (1 + move) for size, move in zip(sizes, moves))
    said = [text for kind, text in _day(moves, index, sizes=sizes)[1] if kind == "one company"]
    assert said[0] == "Without Company S0, the S&P 500 would have risen on Tuesday."


def test_a_headline_is_of_another_kind_than_the_two_days_before():
    found = [("a", "A"), ("b", "B"), ("c", "C")]
    assert research_day.choose(found) == ("a", "A") and research_day.choose(found, ["a"]) == ("b", "B") and research_day.choose(found, ["b", "a"]) == ("c", "C")
    assert research_day.choose(found[:2], ["b", "a"]) == ("b", "B") and research_day.choose(found[:1], ["a", "a"]) == ("a", "A")
    assert research_day.choose(found, ["a", "c", "c"]) == ("a", "A")


def test_a_streak_and_a_day_without_a_move():
    assert dict(_day([.01] * 60 + [.02] * 40, .01, index_past=[-.01, .01, .01])[1])["streak"] == "The S&P 500 rose 1.0% on Tuesday, the third rise in a row."
    assert _day([.01] * 52 + [-.01] * 48, .0001, other=0)[1] == [("plain", "The S&P 500 barely moved on Tuesday. 52% of its stocks rose.")]
    assert [view.ordinal(number) for number in (3, 11, 12, 21, 22, 23)] == ["third", "11th", "12th", "21st", "22nd", "23rd"]


def test_a_morning_opens_with_what_comes_today():
    rows = {"Futures": "Up.", "Takeovers": "A buys B.", "New Filing": "C: Bankruptcy."}
    assert research_day.morning(rows, [("Jobs", "8:30 AM"), ("Oil", "10:30 AM")], ["Nike", "Ford"]) == ("Today brings Jobs and 1 more at 8:30 AM, and 2 large companies report.", "")
    assert research_day.morning(rows, [], ["Nike"]) == ("1 large company reports today: Nike.", "Results Today")
    assert research_day.morning(rows, [], []) == ("A buys B.", "Takeovers") and research_day.morning({"Futures": "Up."}, [], []) == ("", "")
