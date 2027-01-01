"""The two pictures on top of a list of the Screener."""

import re

import numpy as np
import pandas as pd

import list_picture
import look
import scan_engine as scans
import scans_view
import tool_data

C = look.LIGHT


def _table(changes):
    table = tool_data.scan_table().head(len(changes)).copy()
    table["return1d"] = np.array(changes) / 100
    return table


def test_each_step_counts_what_is_left_and_the_last_is_the_list():
    table = tool_data.scan_table()
    for key, scan in tool_data.screens().items():
        groups = scans_view.grouped_rules(scans.split_rules(scan.query))
        said = list_picture.steps(table, [rules for _, rules in groups], [name for name, _ in groups])
        left = [count for _, count in said]
        assert left == sorted(left, reverse=True) and left[-1] == len(scans.run_query(table, scan.query)[0]), key


def test_many_rules_share_the_last_line():
    table, names = tool_data.scan_table(), ["Revenue Growth", "Profit Growth", "Net Margin", "Return on Equity", "ROCE", "1-Year Return", "3-Month Return", "Volatility"]
    said = list_picture.steps(table, [[f"{name} > 1"] for name in names], names)
    assert len(said) == list_picture.MOST_RULES and said[-1][0] == "3 More Rules"
    assert said[-1][1] == len(scans.run_query(table, " AND ".join(f"{name} > 1" for name in names))[0])


def test_a_lowest_and_a_highest_value_are_one_step():
    groups = scans_view.grouped_rules(["PEG > 0.2", "Revenue Growth > 8", "PEG < 1.5"])
    assert groups == [("PEG between 0.2 and 1.5", ["PEG > 0.2", "PEG < 1.5"]), ("Revenue Growth over 8%", ["Revenue Growth > 8"])]


def test_every_stock_has_a_block_also_far_out():
    changes = [-20, -4, -1, 0, .1, 1, 4, 35, np.nan]
    found = list_picture.piles(change for change in changes if change == change)
    assert sum(found.values()) == 8 and found[-16] == 2 and found[16] == 2 and found[0] == 2
    page = list_picture.day_html(_table(changes), _table(changes), "December 30", C)
    assert "<b class=\"lp-up\">4 rose</b> and <b class=\"lp-down\">3 fell</b>." in page
    assert list_picture.drawing(changes[:-1], C).count("M") == 8


def test_a_drawing_fits_however_many_stocks_moved_alike():
    drawn = list_picture.drawing([.5] * 700, C)
    heights = [float(at) for at in re.findall(r"M[\d.]+ (-?[\d.]+)h", drawn)]
    assert len(heights) == 700 and min(heights) > 0
    assert all(re.fullmatch("#[0-9a-f]{6}", color) for color in re.findall('fill="(.*?)"', drawn))


def test_a_change_that_reads_zero_has_no_color():
    assert list_picture.mark(.04) == list_picture.mark(-.04) == '<b class="lp-flat">0.0%</b>'
    assert list_picture.mark(-.06) == '<b class="lp-down">−0.1%</b>' and list_picture.mark(1.24) == '<b class="lp-up">+1.2%</b>'
    assert list_picture.typical(_table([1, 2])) is None


def test_the_comparison_says_what_the_figures_show():
    assert list_picture.compared(-1.11, -1.13, 1200) == "the same as all 1,200 stocks"
    assert list_picture.compared(-.9, -1.1, 1200) == "better than the −1.1% of all 1,200 stocks"
    assert list_picture.compared(.2, .5, 1200) == "worse than the +0.5% of all 1,200 stocks"


def test_a_choice_of_sector_is_the_first_step():
    table = tool_data.scan_table()
    kind = table[table["sector"] == "Energy"]
    found = scans.run_query(kind, "Revenue Growth > 5")[0]
    page = list_picture.sieve(table, [["Revenue Growth > 5"]], ["Revenue Growth over 5%"], ("Only Energy", kind))
    said = re.findall(r"<li.*?<span>(.*?)</span>.*?<strong>(.*?)</strong>", page)
    assert said == [("All Stocks", f"{len(table):,}"), ("Only Energy", f"{len(kind):,}"), ("Revenue Growth over 5%", f"{len(found):,}")]


def test_it_never_names_a_stock():
    table = tool_data.scan_table()
    found = scans.run_query(table, "Revenue Growth > 20")[0]
    page = list_picture.sieve(table, [["Revenue Growth > 20"]], ["Revenue Growth over 20%"]) + list_picture.day_html(found, table, "December 30", C) + list_picture.strip_html(found, len(table), "December 30")
    assert not any(f">{company}<" in page for company in found["company"])
