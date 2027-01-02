"""Checks the first tab of a stock's page: short answers, key values, growth, warnings and events. No network needed."""

import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import company_page
import long_record
import stock_case as case
import stock_overview as overview
from statements import LATEST, YEAR

ROOT = Path(__file__).resolve().parent.parent
TODAY = pd.Timestamp("2027-01-02")


def text(body):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()


def brief(value):
    return f"{'−' if value < 0 else ''}${abs(value) / 1e9:.1f}B"


def years(sales, profit, debt):
    return pd.DataFrame({"kind": YEAR, "periodEnd": [f"{2025 - len(sales) + 1 + at}-12-31" for at in range(len(sales))], "revenue": sales, "netIncome": profit, "debt": debt})


def test_every_tab_has_a_part_and_old_links_still_lead_somewhere():
    page = (ROOT / "company_page.py").read_text()
    for tab in overview.TABS:
        assert f'key="group_{tab}"' in page, tab
    assert set(overview.MOVED.values()) <= set(overview.TABS)
    assert "MOVED" not in company_page.script() and "FINANCIALS" not in company_page.script()


@pytest.mark.parametrize("said, short, below", [
    ("23 of 40 analysts cut their profit forecast for this year in the past month, and 8 raised it", "23 of 40 analysts cut their forecast", "Past month. 8 raised it"),
    ("Of every $100 it sells, it keeps $28 after all costs.", "Keeps $28 of every $100 sold", "as before"),
    ("Of every ₹100 it sells, it keeps ₹18 after all costs.", "Keeps ₹18 of every ₹100 sold", "as before"),
    ("Of every $100 it sells, it loses $46 after all costs.", "Loses $46 for every $100 sold", "as before"),
    ("Almost free of debt.", "Almost free of debt.", "as before"),
])
def test_an_answer_gets_shorter_and_keeps_its_figure(said, short, below):
    from stock_lead import Answer
    one = Answer("Question", said, "as before", "financials")
    got, = overview.shorter([one])
    assert (got.short, got.text) == (short, below)


def test_the_quarter_still_says_whether_it_made_money():
    from stock_lead import Answer
    got, = overview.shorter([Answer("What Changed Lately?", "Sales up 13% on a year before", "It made a profit in this quarter, and a loss over the year.", "the-financials")])
    assert (got.short, got.text) == ("Sales up 13%", "Latest quarter, on a year before. It made a profit in this quarter, and a loss over the year.")


def test_wikipedias_words_say_what_the_company_is():
    assert overview.what_it_is("Apple Inc. is an American multinational technology company headquartered in Cupertino.") == "American multinational technology company."
    assert overview.what_it_is("Founded in 1976 by three friends.") == ""


def test_a_loss_keeps_its_minus_for_a_company_with_few_years():
    body = text(overview.growing(pd.DataFrame(columns=["yearEnd"]), years([1000, 2000, 5400], [-900, -4000, -3600], [0, 4400, 4380]), long_record, years([1000, 2000, 5400], [-900, -4000, -3600], [0, 4400, 4380]), brief))
    assert "Net Profit Year to Dec 2025 −$3.6B Loss in 3 of 3 years" in body
    assert "$5.4B" in body and "The highest since 2023" in body  # its debt, as both years read $4.4B


def test_two_years_or_another_currency_tell_no_growth():
    few = years([1000, 2000], [1, 2], [0, 0])
    assert overview.growing(pd.DataFrame(columns=["yearEnd"]), few, long_record, few, brief) == ""
    more = years([1000, 2000, 3000], [1, 2, 3], [0, 0, 0])
    assert overview.growing(pd.DataFrame(columns=["yearEnd"]), more, long_record, more.head(0), brief) == ""


def test_a_debt_that_never_was_gets_no_bars():
    more = years([1000, 2000, 3000], [1, 2, 3], [0, 0, 0])
    assert "Loans" not in overview.growing(pd.DataFrame(columns=["yearEnd"]), more, long_record, more, brief)


ROW = pd.Series({"sector": "Technology", "country": "United States", "return1y": -0.5, "trailingEps": -1.0, "nextEarnings": "2027-02-01", "nextEarningsIsEstimate": True, "beta": 1.2})


def key_values(known, compared=()):
    return {name: figure for _, lines in overview.values(ROW, pd.DataFrame(), list(compared), known, TODAY, lambda value: f"${value:.2f}", brief) for name, figure, _ in lines}


def test_key_values_say_none_and_never_zero_for_what_is_small():
    line = SimpleNamespace(key="ps", now=0.03, percent=False)
    got = key_values({"Market Cap": "$1B", "Dividend Yield": "0.00%", "P / Book": "n/a"}, [line])
    assert got["Dividend a Year"] == "Not Paid" and got["Price to Sales"] == "0.03" and got["P/E"] == "n/a"
    assert got["Profit per Share"] == "−$1.00" and got["Next Results"] == "About Feb 1" and "Price to Book" not in got


def test_a_phone_gets_twelve_values_and_no_missing_one():
    groups = [("All", [(name, "n/a" if name == "P/E" else "1", "") for name in overview.FIRST_ON_PHONE])]
    body = overview.strip(groups)
    assert body.count("<div><span>") == 12 and "n/a" not in body


def flagged(*serious):
    return True, 6, list(serious), []


def wrong(row=ROW, flags=flagged(), moves=(), fears=None):
    return text(overview.wrong(row, pd.DataFrame(), flags, [], None, fears, moves, None, SimpleNamespace(sign="$"), TODAY))


def test_red_flags_come_first_and_none_is_not_the_same_as_not_checked():
    assert wrong(flags=(False, 0, [], [])).startswith("What Could Go Wrong? Red Flags Not Checked")
    assert "None Found In 6 checks" in wrong()
    assert "only 1 of 6 checks" in wrong(flags=(True, 1, [], []))
    assert wrong(flags=flagged("Profit <Up>")).startswith("What Could Go Wrong? Red Flag Profit &lt;Up&gt; High")


def test_the_worst_day_is_one_of_the_last_five_years():
    moves = [{"day": "2020-03-16", "move": -0.15}, {"day": "2025-04-04", "move": -0.07}]
    assert "−7% Apr 4, 2025" in wrong(moves=moves) and "15%" not in wrong(moves=moves)


def test_options_say_which_side_most_of_them_were():
    assert overview._event("$10.4M of unusual options traded in one day, 0% of it calls") == ("Unusual options: $10.4M", "100% puts")
    assert overview._event("$42.9M of unusual options traded in one day, 93% of it calls") == ("Unusual options: $42.9M", "93% calls")


def test_who_buys_shows_both_sides_in_their_own_words():
    body = text(overview.who([case.Side("Insiders", "Both", 0, "", 2e9, 1e9), case.Side("Analysts", "Cutting", -1, "", 8, 23), case.Side("Short Sellers", "Quiet", 0, "1.0% of its shares")], brief))
    assert "$2.0B bought $1.0B sold" in body and "8 raised 23 cut" in body and "1.0% of shares bet on a fall" in body


def test_the_needed_rate_never_hides_a_loss():
    asks = SimpleNamespace(measure="sales", final_pe=22, needed=0.14, usual=np.nan, kept=np.nan, past=0.48, expected=0.47, wanted=0.10, margin=0.11)
    body = text(overview.price(asks, [], pd.DataFrame(), "$", "competitors", True))
    assert "Only if it turns a profit:" in body and "A calculation, not a forecast." in body


def test_nothing_known_draws_nothing():
    assert overview.pair("", "") == "" and overview.headlines([]) == "" and overview.who([], brief) == "" and overview.six_years(None, None) == "" and overview.sells(None, "X") == ""


def test_a_browser_without_scripts_sees_every_tab():
    import look
    for dark in (False, True):
        assert "scripting: none" in overview.style(look.colors(dark))
