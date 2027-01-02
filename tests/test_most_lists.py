"""The board of stocks on the most lists: its counts, its blocks and what it says about a week ago."""

import pandas as pd
import pytest

import look
import most_lists
import scan_engine as scans
import scan_library as library
import scans_view
from list_history import Change

DAY = pd.Timestamp("2026-12-24")


def _stock(ticker="NKE", good=2, bad=0, was=None, change=1.2):
    return most_lists.Stock(ticker, ticker, "Nike", "$70.00", change, [(f"list-{at}", f"List {at}", "Growing") for at in range(good)], [("warn", "Forecasts Cut", "Warnings")] * bad, was, None)


def test_the_count_of_a_week_ago_takes_back_what_changed_since():
    changes = [Change(DAY, ["A"], []), Change(DAY, ["A"], ["B"]), Change(DAY, [], ["C"])]
    assert most_lists.counted({"A": 5, "B": 3}, changes) == {"A": 3, "B": 4}


def test_without_a_saved_day_for_every_list_nothing_is_compared():
    assert most_lists.counted({"A": 5}, [Change(DAY, ["A"], []), None]) is None and most_lists.counted({"A": 5}, []) is None
    assert "Was " not in most_lists.board_html([_stock()], "", 10)


@pytest.mark.parametrize("was, said", [(1, "Was 1 on Dec 24"), (4, "Was 4 on Dec 24"), (2, None)])
def test_a_change_is_said_in_words(was, said):
    page = most_lists.board_html([_stock(was=was)], "Dec 24", 10)
    assert said in page if said else "Was " not in page


def test_a_row_has_a_block_for_every_list_and_names_each():
    page = most_lists.board_html([_stock(good=5, bad=2)], "Dec 24", 10)
    assert page.count("<u></u>") == 5 and page.count("<s></s>") == 2
    assert all(f">List {at}</a>" in page for at in range(5)) and "Growing <b>5</b>" in page and page.count("<b>Growing</b>") == 1


def test_later_rows_wait_behind_a_press():
    page = most_lists.board_html([_stock(f"T{at}") for at in range(12)], "", 10)
    assert page.index("Show the Top 12") < page.index("stock=T10") and page.index("stock=T9") < page.index("Show the Top 12")
    assert "Show the Top" not in most_lists.board_html([_stock()], "", 10)


def test_how_rare_a_count_is():
    assert most_lists.rare(pd.Series([1, 2, 5, 5]), 1200, 5) == "Only 2 of 1,200 stocks are on 5 or more."
    assert most_lists.rare(pd.Series([1, 2, 5]), 1200, 5) == "Only 1 of 1,200 stocks is on 5 or more."


def test_names_are_written_safely():
    page = most_lists.board_html([_stock("A&B")._replace(company="<b>x</b>")], "", 10)
    assert "<b>x</b>" not in page and "stock=A%26B" in page


def test_every_idea_to_start_from_can_be_read_and_chosen_from_the_usual_figures():
    for sizes in scans_view.TOPIC_SIZES.values():
        for text in scans_view.STARTS.values():
            for rule in scans.split_rules(text.format(**sizes)):
                assert any(rule in scans.split_rules(choice.format(**sizes)) for _, choices in scans_view.TOPICS.values() for choice in choices), rule


def test_the_styles_can_be_written():
    assert ".ml " in most_lists.styles(look.colors(False)) and library.KINDS


def test_the_grid_marks_each_list_and_names_its_warnings():
    signs = {"Growing": [("fast", "Fast Growers", 151), ("up", "Forecasts Going Up", 149)], "Warning Signs": [("print", "Printing New Shares", 116)]}
    line = most_lists.Line("A&B", "A&B", "<b>x</b>", 2, 3, 1, "$4B", [("bad", "Customers Owe More"), ("minor", "Many New Shares")], {"fast", "up", "print"})
    page = most_lists.grid_html([line], signs, "Warning Signs", "Dec 24", [("Fast Growers", "Forecasts Going Up", 60, 149)])
    assert page.count('class="mg-yes"') == 2 and page.count('class="mg-no"') == 1 and "1 Serious" in page and "60 of 149" in page
    assert '<td class="mg-few mg-yes">2</td>' in page and '<td class="mg-few mg-no">1</td>' in page and "<b>x</b>" not in page


def test_lists_that_find_the_same_stocks_come_first():
    matches = pd.DataFrame({"a": [1, 1, 1, 0], "b": [1, 1, 0, 0], "c": [0, 0, 1, 1]}).astype(bool)
    assert most_lists.overlaps(matches, {"a": "A", "b": "B", "c": "C"}) == [("A", "B", 2, 2), ("A", "C", 1, 2), ("B", "C", 0, 2)]
