import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import look
import portfolio_try as trying
import portfolio_try_view as view

DAYS = pd.bdate_range("2026-01-05", periods=200)
FUNDS = pd.DataFrame({"name": [], "stockShare": [], "Energy": [], "Utilities": []})
SECTORS = {"A": "Energy", "B": "Utilities", "TWIN": "Energy", "CALM": "Utilities"}


def closes():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, .02, 200), rng.normal(0, .01, 200)
    moves = {"A": a, "B": b, "TWIN": 2 * a, "CALM": -.2 * a, "NEW": np.where(np.arange(200) < 150, np.nan, a)}
    return (1 + pd.DataFrame(moves, DAYS)).cumprod() * 100


def tried(ticker, share=.1, values=None):
    return trying.measure(pd.Series(values or {"A": 6000.0, "B": 4000.0}), ticker, share, closes(), SECTORS, FUNDS)


def test_the_money_comes_evenly_out_of_the_rest():
    weights = trying.with_added(pd.Series({"A": 60.0, "B": 40.0}), "TWIN", .2)
    assert weights.to_dict() == pytest.approx({"A": .48, "B": .32, "TWIN": .2})
    more = trying.with_added(pd.Series({"A": 60.0, "B": 40.0}), "A", .1)  # one that is held already gets larger
    assert more.to_dict() == pytest.approx({"A": .7, "B": .3})

    assert trying.with_added(pd.Series({"A": 95.0, "B": 5.0}), "A", .1) is None  # the rest is too small
    assert trying.with_added(pd.Series({"A": 90.0, "B": 10.0}), "A", .1).to_dict() == pytest.approx({"A": 1})


def test_a_wild_twin_adds_risk_and_a_mirror_takes_some_away():
    wild, calm = tried("TWIN"), tried("CALM")
    assert wild.then.swing > wild.now.swing > calm.then.swing
    assert wild.share == pytest.approx(.1) and wild.held == 0
    assert wild.then.sector == ("Energy", pytest.approx(.64)) and wild.now.fall < 0
    assert (wild.days["its"] < 0).sum() >= 7 and len(wild.days) == trying.WORST


def test_the_swing_is_that_of_the_daily_returns():
    daily = closes()[["A", "B"]].pct_change().dropna() @ [.6, .4]
    assert tried("TWIN").now.swing == pytest.approx(daily.std() * 252 ** .5)


def test_too_few_prices_give_nothing():
    assert tried("NEW") is None and tried("GONE") is None and tried("A", values={"NEW": 1.0}) is None


def test_the_distance_from_the_high():
    assert trying.below_high(pd.Series([.1, -.5, .2])).tolist() == pytest.approx([0, -.5, -.4])
    assert trying.below_high(pd.Series([-.1, .2])).min() == pytest.approx(-.1)  # a fall on the first day counts
    found = tried("TWIN")
    assert found.path["now"].min() == found.now.fall and found.path["then"].min() == found.then.fall


def test_the_words_state_facts_and_no_verdict():
    said = " ".join([*view.sentence(tried("TWIN"), "Twin"), *view.sentence(tried("CALM"), "Calm"), view.table_html(tried("TWIN"), "Twin"), view.path_html(tried("TWIN"), "Twin", look.LIGHT)])
    assert "into Twin would have made your portfolio bumpier" in said and "into Calm would have made your portfolio calmer" in said and "Twin fell harder on your 8 worst days" in said and "Calm gained on your 8 worst days" in said
    assert "Moving 10% of your money into A" in view.sentence(tried("A"), "A")[0] and "<td>60%</td><td>70%</td>" in view.table_html(tried("A"), "A")
    assert "every $10,000 would have lost $" in said and " more." in said and " less." in said
    assert not any(word in said.lower() for word in ("should", "better", "good", "buy", "sell"))
