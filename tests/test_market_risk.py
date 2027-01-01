"""Risk Monitor: when a sign is on, what counts as trouble, and what its page says."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import market_risk as risk
import market_risk_view as view
import risk_dials as dials
import warning_odds as odds


def closes(values, start="2000-01-03"):
    return pd.Series(np.array(values, dtype=float), index=pd.bdate_range(start, periods=len(values)))


def table_of(on, bad, key="trend", outcome="fall"):
    days = pd.date_range("1990-01-31", periods=len(on), freq="ME")
    return pd.DataFrame({"day": days, key: pd.array(on, "Int64"), outcome: pd.array(bad, "Int64")})


def test_signs_switch_at_their_limits():
    assert risk.is_on("trend", -.001) and not risk.is_on("trend", 0)
    assert risk.is_on("rough", .01) and not risk.is_on("rough", .0099)
    assert risk.is_on("lenders", .5) and not risk.is_on("lenders", .49)
    assert risk.is_on("jobs", .5) and not risk.is_on("curve", 0)
    assert risk.is_on("late", None) is None  # unknown is neither on nor off


def test_a_fall_counts_from_a_record_to_its_low():
    found = risk.falls(closes([100, 90, 79, 95, 101, 100, 85, 102]))
    assert len(found) == 1
    high, low, depth, back = found[0]
    assert (high.day, low.day, back.day) == (3, 5, 7) and depth == pytest.approx(-.21)
    assert risk.falls(closes([100, 70, 90]))[0][3] is None  # not back yet
    assert not risk.falls(closes([100, 81, 101]))


def test_a_sign_is_clear_only_if_both_halves_say_so():
    good = ([1] * 10 + [0] * 10, [1] * 6 + [0] * 4 + [1] * 2 + [0] * 8)
    late = ([1] * 10 + [0] * 10, [1] * 2 + [0] * 8 + [1] * 2 + [0] * 8)
    assert risk.rate(table_of(good[0] * 2, good[1] * 2), "trend").warned
    rate = risk.rate(table_of(good[0] + late[0], good[1] + late[1]), "trend")
    assert not rate.warned and rate.on == 20 and rate.after == pytest.approx(.4)
    assert view.weak(rate) == "Since 1991, it came 20 times after it and 20 times when it was off."


def test_rare_numbers_of_signs_are_put_together():
    table = table_of([0] * 40 + [1] * 40, [0] * 60 + [1] * 20)
    table["rough"] = pd.array([0] * 75 + [1] * 5, "Int64")
    groups, _ = risk.together(table, ["trend", "rough"], "fall")
    assert list(groups) == [0, 1] and groups[1] == (40, .5)


def test_stretches_of_months():
    assert [(str(a), str(b)) for a, b in risk.runs(table_of([1, 1, 0, 1], [0] * 4), "trend")] == [("1990-01", "1990-02"), ("1990-04", "1990-04")]


def test_the_saved_months_are_whole():
    table, now = risk.read()
    months = table["day"].dt.to_period("M")
    assert months.iloc[0] == pd.Period(risk.FIRST, "M") and (months.astype("int64").diff().dropna() == 1).all()
    assert set(now["figures"]) == set(now["since"]) == set(risk.SIGNS)
    marked = {month + n for month in risk.recession_months() for n in range(-12, 0)}
    assert all(bool(row.recession) == (row.day.to_period("M") in marked) for row in table.dropna(subset="recession").itertuples())


def test_the_tiles_and_the_page_say_the_same():
    found = view.counted()
    for part in (risk.MARKET, risk.ECONOMY):
        number, share, _, _ = view.state(found, part)
        assert f"</em> {share * 100:.0f} times in 100" in view.tiles_html(found, part) and f"<b>{share * 100:.0f} in 100</b>" in view.bars_html(found, part)
        assert view.signs_html(found, part).count("<li class=rm-lit") == number
        shown = view.signs_html(found, part) + view.others_html(found, part)
        assert all(risk.SIGNS[key].name.replace("&", "&amp;") in shown for key in risk.signs_of(part))  # failed signs are shown too
    assert 'href="/what-happens-next?part=economy"' in view.tiles_html(found, risk.MARKET)


def test_higher_or_lower_than_usual():
    assert [view.usual(share, .1) for share in (.125, .12, .081, .08)] == ["Higher Than Usual", "About as Usual", "About as Usual", "Lower Than Usual"]
    found = view.counted()
    done = found[0].dropna(subset=[*found[3][risk.MARKET], "fall"])
    assert view.average(found, risk.MARKET) == pytest.approx(done["fall"].mean())


def test_without_the_months_the_other_parts_still_open():
    tiles = view.tiles_html(None, view.COMPANIES)
    assert "Your Stocks" in tiles and "Economy Risk" not in tiles


def test_a_year_counts_companies_once_it_is_over():
    alive = pd.DataFrame({"cik": [1, 2, 1, 2], "year": [2025, 2025, 2026, 2026]})
    events = pd.DataFrame({"cik": [1, 1, 2], "sign": ["debt", "listing_price", "late"], "filed": ["2025-03-01", "2025-05-01", "2026-01-05"]})
    assert odds.warned_by_year(events, alive).to_numpy().tolist() == [[2025, 2, 1]]


def test_home_says_the_same_as_the_page(monkeypatch):
    import home_today_view as home

    card, told = home.risk_html(), view.answers(view.counted())
    assert list(told) == [view.MARKET, view.ECONOMY, view.COMPANIES]
    for part, (answer, *_) in told.items():
        assert f'href="{view.address(part)}"' in card and f"{answer}</b>" in card
    monkeypatch.setattr(view, "counted", lambda: None)
    assert home.risk_html() == ""  # Home then keeps its lists


@pytest.mark.parametrize("held, whole", [(("NVDA", "JPM"), True), (("NVDA",), False)])
def test_the_full_check_opens_under_your_stocks(held, whole, monkeypatch):
    import portfolio_store as store
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(store, "restore", lambda stocks: None)
    monkeypatch.setattr(store, "is_ready", lambda: True)
    monkeypatch.setattr(store, "lots", lambda place=None: [{"ticker": ticker, "shares": 5.0, "cost": 60.0, "date": None} for ticker in held])

    def page():
        import look
        import market_risk_view
        import tool_data

        market_risk_view.draw_yours(look.colors(False), lambda: (tool_data.load("stocks"), tool_data.load("prices")), .75)

    app = AppTest.from_function(page, default_timeout=60).run()
    assert not app.exception, app.exception
    text = " ".join(part.proto.body for kind in ("html", "markdown") for part in app.get(kind))
    assert "See the Full Check" not in text and "Worth a Look" in text
    assert ("What Moves Together" in text) == whole


def test_a_needle_stands_in_the_zone_of_its_answer():
    zone = lambda share: int(dials.place_of(share, .14, .07, .5, view.LOWER, view.HIGHER) * 3)  # noqa: E731
    for share in (.02, .07, .11, .113, .14, .174, .176, .21, .5, .9):
        assert [dials.LOWER, dials.ABOUT, dials.HIGHER][zone(share)] == view.usual(share, .14), share
    places = [dials.place_of(share, .14, .07, .5, view.LOWER, view.HIGHER) for share in (.07, .1, .14, .2, .3, .5)]
    assert places == sorted(places) and places[0] == .04 and places[-1] == .96


def test_a_scale_passes_its_line_only_when_the_sign_is_on():
    for key in view.CALM:
        limit, step = view.LIMITS[key], (view.LIMITS[key] - view.CALM[key]) / 100
        assert risk.is_on(key, limit + step) and dials.way(limit + step, view.CALM[key], limit) > 1
        assert not risk.is_on(key, limit - step) and dials.way(limit - step, view.CALM[key], limit) < 1


def test_only_a_sign_that_is_close_is_amber():
    import look
    c = look.colors(False)
    amber = c["watch_mark"]
    css = dials.styles(c)
    assert f"i.rd-near {{background: {amber}" in css and f"i.rd-mid {{background: {amber}" not in css
    assert f".rd-gauge .rd-mid {{stroke: {amber}" not in css
    assert "rd-near" in dials.meter(.92, 0, 1) and "rd-mid" not in dials.meter(.92, 0, 1)
