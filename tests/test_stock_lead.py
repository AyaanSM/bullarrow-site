"""Checks the sentence that opens a stock's page and the short answers of its parts. No network needed."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import stock_brief as brief
import stock_lead as lead
from statements import LATEST

MONEY = lambda value: f"${value / 1e9:.1f}B"


def twelve_months(profit, sales):
    return pd.DataFrame([{"kind": LATEST, "netIncome": profit, "revenue": sales}])


def pe(now, usual=np.nan, rivals=np.nan, key="pe"):
    return [brief.Compared(key, "P/E", False, now, usual, rivals, brief.LOWER)]


def said(periods=twelve_months(5000, 60000), compared=(), sure=True, asks=None, changes=(), answered=None, moat=None):
    return lead.one_thing("Costco", periods, list(compared), sure, asks, list(changes), answered, moat, MONEY)


def grew(change, name="Sales", now=2e9, before=1e9):
    return brief.Moved(name, now, before, change, "money", "a year ago", brief.HIGHER)


def test_the_strongest_fact_leads():
    assert said(twelve_months(-12032, 59892), pe(48, 49, 18))[:2] == ("Costco lost $12.0B over the last twelve months, on sales of $59.9B.", "financials")
    assert said(compared=pe(48, 49, 18))[:2] == ("Costco costs 48 times its yearly profit. The middle of its competitors costs 18.", "peers")
    assert said(compared=pe(48, 25, 40)).block == "peers"
    cash = SimpleNamespace(key="cash", short="About 5 months at the pace of the past year.")
    assert said(twelve_months(-100, 0), answered=cash)[:2] == ("Costco has cash for about 5 months at the pace of the past year.", "answers")
    asks = SimpleNamespace(needed=0.28, kept=np.nan, counted=5, past=0.13, measure="eps", wanted=0.1)
    assert "profit per share must grow 28% a year for five years. In the past five years it was 13%." in said(asks=asks).text
    asks.kept = 0.2
    assert "must grow 20% to 28% a year" in said(asks=asks).text and said(asks=asks).short == "Today's price counts on faster growth than in the past five years."
    assert said(changes=[grew(-0.2)]).text == "Costco's sales fell 20% in its latest quarter, to $2.0B."


def test_nothing_strong_means_no_sentence():
    asks = SimpleNamespace(needed=0.05, past=0.13, measure="eps", wanted=0.1)
    assert said() is None and said(pd.DataFrame()) is None
    assert said(twelve_months(-10, 60000), pe(20, 19, 18), asks=asks, changes=[grew(0.08)], moat=SimpleNamespace(passed=4, known=6)) is None
    assert said(compared=pe(48, 49, 18), sure=False) is None  # a P/E that can't be trusted
    assert said(compared=pe(900, 49, 18)) is None  # next to no profit
    assert said(compared=pe(20, 19, 147)) is None  # competitors with hardly any profit


CHECKED = (True, 6, [], [])


def asked(periods=twelve_months(20, 100), compared=(), sure=True, ahead=np.nan, moat=None, flags=CHECKED, changes=(), good=None, risky=None, **more):
    return {one.question: one for one in lead.six("Costco", periods, list(compared), sure, ahead, moat, flags, list(changes), good, risky, **more)}


def test_there_are_always_six_questions_with_an_answer():
    for found in (asked(), asked(pd.DataFrame()), asked(compared=pe(48, 49.4, 17.9), moat=SimpleNamespace(passed=5, known=6), changes=[grew(.2)])):
        assert len(found) == 6 and all(one.short for one in found.values())


def test_what_the_price_is_compared_with():
    price = lambda *args, **more: asked(compared=pe(*args), **more)["Is It Expensive?"]
    assert price(48, 49.4, 17.9)[1:3] == ("About as usual", "P/E 48.0. Its usual is 49.4, competitors 17.9.")
    assert price(48, 49.4, 17.9, others="similar companies").text.endswith("similar companies 17.9.")
    assert price(20, 40).short == "Cheaper than usual" and price(20, 40, ahead=30).short == "Cheaper than usual, if profit holds"
    assert price(48, 49.4, sure=False).short == "Can't be compared fairly" and asked()["Is It Expensive?"].short == "Not enough history"


def test_what_it_keeps_of_its_sales():
    assert lead.business(twelve_months(-20, 100)) == "Of every $100 it sells, it loses $20 after all costs."
    assert lead.business(twelve_months(8, 100), "₹") == "Of every ₹100 it sells, it keeps ₹8 after all costs."
    assert lead.business(pd.DataFrame()) == lead.business(twelve_months(5, 0)) == ""
    # A loss larger than its sales is known, so it must not read as if the reports couldn't be read
    assert lead.business(twelve_months(-154, 100)) == "For every $100 it sells, it loses $154."
    assert lead.business(twelve_months(-2767, 100)) == "It loses many times what it sells."
    assert "larger than its sales" in lead.business(twelve_months(150, 100))
    assert lead.business(twelve_months(-5, 0)) == "It made a loss over the last twelve months."
    found = asked(moat=SimpleNamespace(passed=5, known=6))
    assert found["Can Rivals Beat It?"][1:3] == ("Not easily: passes 5 of 6 moat checks", "Of every $100 it sells, it keeps $20 after all costs.")
    assert "Does It Make Money?" not in found and "Does It Make Money?" in asked()


def test_red_flags_are_never_said_to_be_absent_when_nothing_was_checked():
    flags = lambda *found: asked(flags=found)["Are There Red Flags?"]
    assert flags(True, 6, [], [])[1:3] == ("None found", "In the 6 checks that could run.")
    assert flags(True, 1, [], []).text == "In the one check that could run."
    assert flags(False, 0, [], []).short == "Not checked"
    assert flags(True, 6, ["Late report"], ["More shares"])[:5] == ("Are There Red Flags?", "1 serious and 1 to watch", "Late report, and more.", "flags", "serious")
    assert flags(True, 6, [], ["More shares"])[1:5] == ("1 to watch", "More shares.", "flags", "watch")


def test_what_changed_in_the_latest_quarter():
    changed = lambda *moves: asked(changes=moves)["What Changed Lately?"][1:3]
    assert changed(grew(.21), grew(-.18, "Net Profit")) == ("Sales up 21% on a year before", "Net profit down 18%. Latest quarter.")
    assert changed(grew(.21), grew(np.nan, "Net Profit", -1e9))[1] == "It made a loss, after a profit a year before. Latest quarter."
    assert changed(grew(.21), grew(np.nan, "Net Profit", 1e9, -1e9))[1] == "It made a profit, after a loss a year before. Latest quarter."
    assert changed()[0] == "No figures to compare yet"


def test_the_price_answer_leaves_out_what_the_sentence_above_it_said():
    said = lead.Lead("Test costs 38 times its yearly profit. The middle of its competitors costs 20.", "peers")
    assert lead.compared_with(said) == "rivals" and lead.compared_with(None) == ""
    assert lead.compared_with(said._replace(text="Test costs 38 times its yearly profit. In past years, 20 times was usual.")) == "past"
    line = brief.Compared("pe", "P/E", False, 38.04, 30.0, 20.0, brief.LOWER)
    whole, short, other = (lead._price([line], True, float("nan"), "competitors", told) for told in ("", "rivals", "past"))
    assert whole.text == "P/E 38.0. Its usual is 30.0, competitors 20.0." and whole.live == ("P/E", "38.0")
    assert short.text == "P/E 38.0. Its usual is 30.0." and other.text == "P/E 38.0. Competitors 20.0."


def test_a_cheap_price_of_a_company_that_loses_money_says_so():
    line = brief.Compared("ps", "Price to Sales", False, 1.8, 3.7, 1.6, brief.LOWER)
    assert lead._price([line], True, float("nan"), "competitors", loses=True).short == "Cheaper than usual, but it loses money"
    assert lead._price([line], True, float("nan"), "competitors").short == "Cheaper than usual"


def test_every_opening_sentence_can_be_drawn_with_its_end_found():
    import case_view

    sales = "Costco lost $12.0B over the last twelve months, on sales of $59.9B."
    assert case_view.first_sentence(sales) == (sales, "")  # ends with the letter of an amount
    assert case_view.first_sentence("Costco has cash for about 5 months. It is burning $1.2B a year.") == ("Costco has cash for about 5 months.", "It is burning $1.2B a year.")
    assert case_view.first_sentence("Costco has cash for less than a month") == ("Costco has cash for less than a month", "")
    for found in (said(twelve_months(-12032, 59892)), said(compared=pe(48, 49, 18)), said(changes=[grew(.4)])):
        assert "<b>Costco" in case_view.lead(found)
