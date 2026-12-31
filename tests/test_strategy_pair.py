"""Two strategies side by side: the figures of the page, and what it says about them."""

import itertools
import re
from urllib.parse import quote

import pandas as pd
import pytest

import backtest_view
import basket_view
import members
import strategy_pair_view as pair
from settings import MANY, PRESETS
from test_baskets import _open

ONE, OTHER = "Six-Month Trend", "Fast Growers"


def test_the_better_figure_is_marked_and_a_tie_is_not():
    assert pair.better((3, 2)) == 0 and pair.better((3, 2), low=True) == 1 and pair.better((2, 2)) is None


def test_the_sentence_follows_the_figures_as_shown():
    assert pair.answer((ONE, OTHER), (61_000, 47_000), (38, 33)) == "Over 10 years, Six-Month Risers earned more, but fell further."
    assert pair.answer((ONE, OTHER), (47_000, 61_000), (38, 33)) == "Over 10 years, Fast Growers earned more and fell less."
    assert pair.answer((ONE, OTHER), (61_000, 60_900), (38, 38)) == "Over 10 years, Six-Month Risers earned a little more. Both fell equally far."
    assert pair.answer((ONE, OTHER), (10_900, 12_000), (9, 12), 1) == "Over the last year, Fast Growers earned more, but fell further."


def test_falls_of_the_market_run_from_its_high_to_its_low():
    days = pd.bdate_range("2026-01-01", periods=8)
    values = pd.Series([1, 1.1, 1.0, .9, 1.2, 1.15, 1.3, 1.1], days)
    assert pair.market_falls(values) == [(days[1], days[3]), (days[6], days[7])]  # the 4% in between has no line, and one that isn't over has


def test_it_says_who_failed_in_the_untouched_years():
    checks = lambda *passed: pd.DataFrame({"earlyYears": passed}, [ONE, OTHER])
    assert pair.early((ONE, OTHER), checks(False, False)) == "Both failed on 2012 to early 2017"
    assert pair.early((ONE, OTHER), checks(True, False)) == "Fast Growers failed on 2012 to early 2017"
    assert pair.early((ONE, OTHER), checks(True, True)) == ""


def test_it_says_how_both_did_next_to_the_market():
    assert pair.against_market((ONE, OTHER), (3, 2, 1), (38, 33, 34)) == "Both beat the S&P 500, but only Six-Month Risers fell further."
    assert pair.against_market((ONE, OTHER), (1, 1, 2), (30, 30, 30)) == "Neither beat the S&P 500, and neither fell further."


def test_names_at_the_ends_of_lines_do_not_cover_each_other():
    assert pair._apart([50, 48, 10], 6) == [54, 48, 10] and pair._apart([99, 98, 97], 6) == [100, 94, 88]


def test_every_pair_can_be_drawn_and_has_an_address():
    record = backtest_view.load_results()
    for names in itertools.permutations(PRESETS, 2):
        assert basket_view.pair_address(*names) in basket_view.addresses()
    for names in itertools.combinations(PRESETS, 2):
        groups = pair.rows(names, record)
        assert not re.search(r"\bnan\b", str(groups)), names


def test_the_page_names_what_both_hold_only_to_members(monkeypatch):
    record = backtest_view.load_results()
    held = [record["holdings"][name][max(record["holdings"][name])] for name in (ONE, OTHER)]
    both = len(set(held[0]) & set(held[1]))
    text = _open(**{"pick": ONE, basket_view.WITH: OTHER})
    assert f"<b>{both} of {MANY}</b>" in text and "Only in Fast Growers" in text and text.count('class="pr-pick"') == 2
    monkeypatch.setattr(members, "_shown", lambda: (False, True))
    text = _open(**{"pick": ONE, basket_view.WITH: OTHER})
    free = {quote(ticker) for one in held for ticker in one[:basket_view.NAMED]}
    assert f"See All {2 * MANY - both} Stocks" in text and "In Both</h3>" in text and set(re.findall(r"stock\?stock=([^\"&]+)", text)) == free


@pytest.mark.parametrize("other", [ONE, "Nothing"])
def test_an_address_that_names_no_second_one_shows_the_first(other):
    assert "Compare Two</h1>" not in _open(**{"pick": ONE, basket_view.WITH: other})
