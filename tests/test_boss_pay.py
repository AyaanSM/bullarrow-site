"""What bosses are paid for: boss_pay.py, its two tables, the page and the block on stock pages."""

import re

import pandas as pd
import pytest

import boss_pay as rules
import boss_pay_view as view

TODAY = "2026-12-31"
FOUND = rules.every(TODAY)


def pay(ticker):
    return next(one for one in FOUND if one.ticker == ticker)


def test_every_plan_adds_up():
    companies, goals = rules.load()
    assert companies["ticker"].is_unique and set(goals["ticker"]) <= set(companies["ticker"])
    assert set(goals["kind"]) <= set(rules.KINDS) and set(goals["bar"]) <= {"", rules.LOWER, rules.SAME, rules.HIGHER} and set(goals["plan"]) == {rules.BONUS, rules.SHARES}
    assert goals.groupby(["ticker", "plan"])["weight"].sum().between(99.8, 100.2).all()
    assert goals["quote"].str.len().gt(3).all() and goals.loc[goals["bar"].ne(""), "barQuote"].str.len().gt(3).all()


def test_a_bonus_has_what_it_paid():
    for one in FOUND:
        assert bool(one.goals) == (one.bonus == one.bonus) or one.ticker in ("XOM", "BLK", "V"), one.ticker  # the first two plan no amount, Visa's board pays part of a plan without weighing goals
        assert (one.formula != one.formula or one.bonus == one.bonus), one.ticker
        assert re.fullmatch(r"https://www\.sec\.gov/Archives/edgar/data/\d+/\d{18}/[\w.-]+", one.link) and one.note.endswith(".")


def test_facts_of_a_company():
    apple, nike, boeing = pay("AAPL"), pay("NKE"), pay("BA")
    assert [goal.goal for goal in apple.lowered] == ["Operating profit"] and not apple.cut and apple.newBoss == "John Ternus"
    assert nike.cut and nike.nothing and nike.lowered
    assert boeing.nothing and not boeing.lowered


def test_an_old_letter_goes_away():
    filed = pay("AAPL").filed
    assert rules.of("AAPL", filed + pd.Timedelta(days=rules.OLDEST)) and rules.of("AAPL", filed + pd.Timedelta(days=rules.OLDEST + 1)) is None
    assert rules.of("NOBODY", TODAY) is None


def test_average_counts_each_company_the_same():
    companies, goals = rules.load()
    two = goals[goals["ticker"].isin(["AAPL", "AMZN"])]
    found = rules.every(TODAY, (companies[companies["ticker"].isin(["AAPL", "AMZN"])], two))
    assert rules.average(found, rules.SHARES) == ([("Staying", 62.5), ("Share Price", 37.5)], 2)


def test_money():
    assert [view.money(value) for value in (389488, 2069861, 821090355, 158359000000)] == ["$389,488", "$2.1 million", "$821 million", "$158 billion"]


@pytest.mark.parametrize("ticker, said", [("NKE", "goal for operating profit, 50% of the 2026 bonus, was set below"), ("PLD", "goals for money raised from outside investors and profit growth of the same buildings, 18%"), ("SBUX", "goal for operating profit, part of"), ("BRK-B", "no goals at all"), ("AMZN", "staying in the job"), ("TSLA", "no yearly bonus"), ("BA", "paid nothing"), ("GE", "operating profit and on cash flow"), ("NVDA", "depended only on sales, and paid 200%"), ("JPM", "decides the boss’s bonus freely"), ("META", "no goals at all")])
def test_headline(ticker, said):
    assert said in view.headline(pay(ticker), "The Company")


def test_table():
    drawn = view.table_html(FOUND, {one.ticker: f"<{one.ticker}>" for one in FOUND})
    assert drawn.count("<details") == drawn.count("</details>") == len(FOUND) and "<AAPL>" not in drawn and "&lt;AAPL&gt;" in drawn
    assert not re.search(r"\bnan\b", drawn.lower())
    assert view.main_html(FOUND).count("<b>") == 3


def test_a_row_names_two_goals_and_every_lowered_one():
    materials = pay("AMAT")
    assert len(materials.goals) > 10 and f"and {len(materials.goals) - 2} more" in view._hangs_on(materials)
    for one in FOUND:
        assert view._hangs_on(one).count(view.BELOW) == len(one.lowered), one.ticker


def test_shares_in_whole_percent():
    assert [view._shares(text) for text in ("178.44% and 25.3%", "57.4", "0")] == ["178% and 25%", "57%", "0%"]


def test_no_word_that_needs_explaining():
    companies, goals = rules.load()
    for text in [*goals["goal"], *companies["note"]]:
        assert not re.search(r"EBITDA|\b(?:PSU|RSU|TSR|ROIC|ROE|NEO|CEO|EPS)s?\b", text), text
