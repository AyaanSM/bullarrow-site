"""New Share Risk: share counts without splits, cash, and what was known on a day."""

import datetime
import json

import new_shares
import new_shares_view

DAY = datetime.date(2025, 6, 30)
date = datetime.date.fromisoformat


def company(extra=(), filings=()):
    """One with 10 million shares in 2024, a one-for-ten split backwards since, and 2 million now, so twice as many as before."""
    basic, cash = new_shares.AVERAGES[0], new_shares.CASH[0]
    figures = {
        new_shares.COVER: [(None, date("2024-05-01"), date("2024-05-10"), 10e6, "old"), (None, date("2025-05-01"), date("2025-05-10"), 2e6, "new")],
        basic: [(date("2024-01-01"), date("2024-03-31"), date("2024-05-10"), 9e6, "old"), (date("2024-01-01"), date("2024-03-31"), date("2025-05-10"), 9e5, "new"), (date("2025-01-01"), date("2025-03-31"), date("2025-05-10"), 18e5, "new")],
        "Assets": [(None, date("2025-03-31"), date("2025-05-10"), 20e6, "new")],
        cash: [(None, date("2025-03-31"), date("2025-05-10"), 6e6, "new")],
        new_shares.OPERATING[0]: [(date("2024-01-01"), date("2024-12-31"), date("2025-03-01"), -10e6, "year"), (date("2024-01-01"), date("2024-03-31"), date("2024-05-10"), -2e6, "old"), (date("2025-01-01"), date("2025-03-31"), date("2025-05-10"), -4e6, "new")],
    }
    for tag, row in extra:
        figures.setdefault(tag, []).append(row)
    return new_shares.Company(figures, list(filings))


def test_growth_leaves_splits_out():
    assert company().growth(DAY - new_shares.YEAR, DAY) == 2


def test_cash_lasts_as_long_as_the_last_four_quarters_say():
    look = company().look(DAY)
    assert look["operating"] == -12e6 and look["months"] == 6 and look["reverse"]


def test_nothing_filed_later_is_used():
    later = company(extra=[("Assets", (None, date("2025-06-30"), date("2025-08-01"), 1e9, "later"))], filings=[(date("2025-07-02"), "424B5", "", "n", "d"), (date("2025-06-01"), "S-3", "", "m", "d"), (date("2024-05-01"), "424B5", "", "k", "d")])
    look = later.look(DAY)
    assert look["assets"] == 20e6 and look["takedowns"] == 0 and look["shelf"] == 1
    assert [form for _, form, *_ in later.sales(DAY)] == ["S-3"]


def test_an_old_or_odd_count_is_no_count():
    assert company().look(date("2026-06-30")) is None
    assert company(extra=[(new_shares.COVER, (None, date("2025-06-01"), date("2025-06-10"), 2e9, "new"))]).cover(DAY) is None


def test_levels_and_weights():
    model = json.loads(new_shares_view.MODEL.read_text())
    assert model["weights"].keys() == new_shares.signs(company().look(DAY)).keys()
    assert 0 < new_shares.chance(company().look(DAY), model) < 1
    assert [new_shares.level(value, {"limits": [.08, .25, .5]}) for value in (.01, .08, .3, .9)] == [0, 1, 2, 3]
    assert new_shares.left_out("6770") and new_shares.left_out("") and not new_shares.left_out("2834")


def test_the_script_and_python_agree_on_the_drawer():
    script = (new_shares_view.ROOT / "visitor_tools/new_shares.js").read_text()
    assert f"DRAWERS = {new_shares_view.DRAWERS}" in script and "* 31 + letter.charCodeAt(0)) % 65536" in script


def test_a_reason_is_true_by_itself():
    model = json.loads(new_shares_view.MODEL.read_text())
    look = company(filings=[(date("2025-04-01"), "8-K", "3.02", "n", "d")]).look(DAY)
    named = new_shares.reasons(look, model)
    assert "private" in named and "reverse" in named and "notice" not in named and "plans" not in named
    assert all(name in new_shares.REASONS for name in named) and model["usual"].keys() == model["weights"].keys()


def test_a_sale_under_a_plan_is_not_counted_twice():
    assert new_shares_view.asked([["2025-06-01", "424B5", 50, ""], ["2025-05-01", "S-3", 200, ""], ["2025-04-01", "8-K", None, ""]]) == 200
    assert new_shares_view.asked([["2025-06-01", "424B5", 50, ""]]) == 50 and new_shares_view.asked([]) == 0
