"""The main figures that a part of a stock's page shows on a phone, see stock_lines.py."""

import re

import numpy as np
import pandas as pd

import company_page
import company_panels as panels
import stock_brief as brief
import stock_lines as lines


def cells(table):
    return [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row) for row in re.findall(r"<tr.*?</tr>", table)]


def test_changes_have_a_color_unless_they_round_to_nothing():
    assert lines.change(0.1) == ("+10.0%", "up") and lines.change(-0.1) == ("-10.0%", "down")
    assert lines.change(0.0001) == lines.change(-0.0001) == "0.0%" and lines.change(np.nan) == ""


def test_owners_change_only_between_quarters_that_follow_each_other():
    groups = [{"key": "institutions", "shares": {"2026-06-30": 0.5, "2026-09-30": 0.52}}, {"key": "insiders", "shares": {"2026-09-30": 0.161}}]
    shown = cells(lines.owners(groups, {"institutions": "Institutions", "insiders": "Insiders"}))
    assert shown == [["", "Owns", "In a Quarter"], ["Institutions", "52.0%", "+2.00 points"], ["Insiders", "16.1%", ""]]
    assert cells(lines.owners(groups[1:], {"insiders": "Insiders"})) == [["", "Owns"], ["Insiders", "16.1%"]]


def test_competitors_without_a_figure_say_so():
    listed = pd.DataFrame({"company": ["A & B", "C"], "marketCap": [2, 1], "trailingPE": [-3, 12.34], "profitMargins": [0.1, np.nan], "returnOnEquity": [np.nan, 0.2]})
    assert cells(lines.peers("A", listed, str, str))[1:] == [["A &amp; B", "2", "n/a", "10%", "n/a"], ["C", "1", "12.3", "n/a", "20%"]]


def test_unknown_figures_show_nothing():
    assert lines.about(pd.Series({"employees": np.nan, "sector": "Energy"})) == "Energy."
    assert lines.past([], 0, None) == lines.expects(None) == lines.estimates(None, str, str) == lines.owners([], {}) == lines.sides([]) == ""


def test_about_says_what_the_company_does():
    row = pd.Series({"employees": np.nan, "sector": "Energy"})
    assert lines.about(row, "Intel Corporation is a company based in Santa Clara. It designs and sells chips. It is old.") == "It designs and sells chips. (Wikipedia)"
    assert lines.about(row, "Apple Inc. is based in Cupertino.") == "Apple Inc. is based in Cupertino. (Wikipedia)"
    assert lines.about(row, "It makes " + "x" * 300 + ".") == "Energy."


def test_the_past_stands_beside_the_competitors():
    compared = [brief.Compared("pe", "P/E", False, 48, 40, 25, brief.LOWER), brief.Compared("operatingMargin", "Operating Margin", True, .038, .034, .02, brief.HIGHER),
                brief.Compared("pb", "Price to Book", False, 12, float("nan"), 6, brief.LOWER)]
    shown = lines.past(compared, 5, panels.ratio)
    assert shown.count("<tr") == 3 and "Operating Margin" not in shown and "48.0" in shown and "25.0" in shown
    full = panels.against_table(compared, 5)
    assert "Usual, Past 5 Years" in full and full.count("pricier") == 3 and "3.4%" in full and "similar" in full
    assert full.count("<tr") == 2 + 2 * 2  # both sides end on one line
    assert panels.against_table([], 0) == ""


def test_each_key_number_has_one_place():
    names = [name for part in company_page.KEY_NUMBERS.values() for name in part]
    assert len(names) == len(set(names)) and set(company_page.MAY_LACK) <= set(names)
