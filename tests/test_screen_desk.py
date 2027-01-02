"""The figures of Professional on the Screener, and the list of stocks on its first two tabs."""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import list_board
import look
import scan_engine as scans
import screen_desk as desk
import tool_data

GROUPS = [("PEG between 0.2 and 1.5", ["PEG > 0.2", "PEG < 1.5"]), ("Return on Equity over 15%", ["Return on Equity > 15"]), ("Forward P/E under 30", ["Forward P/E < 30"])]
WHOLE = " AND ".join(rule for _, rules in GROUPS for rule in rules)


@pytest.fixture(scope="module")
def table():
    return tool_data.scan_table()


def test_limits_of_one_figure_are_read_together():
    assert desk.limits(["PEG > 0.2", "PEG < 1.5"]) == ("PEG", .2, 1.5)
    assert desk.limits(["Revenue Growth > 8", "Revenue Growth > 12"]) == ("Revenue Growth", 12, None)
    assert desk.limits(["PEG > 0.2", "Forward P/E < 30"]) == desk.limits(["Cash / Market Cap > 0.2"]) == (None, None, None)


def test_each_rule_says_what_it_costs(table):
    tests = desk.tests(table, GROUPS)
    fit = scans.run_query(table, WHOLE)[0]
    together = tests[0].passes & tests[1].passes & tests[2].passes
    assert set(table.index[together]) == set(fit.index)  # the same answer as the list's
    for at, test in enumerate(tests):
        rest = " AND ".join(rule for other, (_, rules) in enumerate(GROUPS) if other != at for rule in rules)
        assert test.without == len(scans.run_query(table, rest)[0]) >= len(fit)
        assert not (test.passes & test.unknown).any()


def test_who_just_missed_and_who_cannot_be_checked(table):
    tests = desk.tests(table, GROUPS)
    missed, unchecked = desk.missed(table, tests), desk.unchecked(table, tests)
    assert missed and unchecked and not set(missed) & set(unchecked)
    for ticker, test in missed.items():
        value = scans.in_units(table.loc[[ticker]], test.metric).iloc[0]
        assert not test.passes[ticker] and min(abs(value - limit) / abs(limit) for limit in (test.low, test.high) if limit) <= .1 + 1e-6
        assert all(other.passes[ticker] for other in tests if other is not test)
    for ticker, test in unchecked.items():
        assert np.isnan(scans.in_units(table.loc[[ticker]], test.metric).iloc[0])
    sizes = table.loc[list(missed), "marketCap"].tolist()
    assert sizes == sorted(sizes, reverse=True)


def test_the_small_chart_counts_every_stock_with_a_figure(table):
    for test in desk.tests(table, GROUPS):
        spread = desk.spread(table, test)
        assert sum(spread.counts) == scans.in_units(table, test.metric).notna().sum()
        assert any(spread.inside) and not all(spread.inside)
        assert all(spread.start < limit < spread.end for limit in (test.low, test.high) if limit is not None)


def _stocks(moved):
    return pd.DataFrame({"return6m": moved}, index=["A", "B", "C", "D"])


def test_every_stock_says_what_to_look_out_for():
    flags = pd.DataFrame({"ticker": ["A", "A"], "flag": ["dilution", "receivables"], "title": ["x", "y"], "severity": ["watch", "high"]})
    summary = pd.DataFrame({"status": ["checked", "checked", "partial"]}, index=["A", "B", "C"])
    said = list_board.warnings(_stocks([-.22, .1, -.149, np.nan]), flags, summary)
    assert said["A"] == [("fell", "−22% in 6 Months"), ("bad", "Customers Owe More"), ("minor", "Many New Shares")]
    assert said["B"] == [("none", "No Red Flag Found")] and said["C"] == [("none", "No Red Flag Found, Partly Checked")]
    assert said["D"] == [("none", "Not Checked")]  # never taken for a stock without a flag
    assert list_board.is_serious(said["A"]) and not list_board.is_serious(said["B"])


def _row(ticker="A", notes=()):
    return list_board.Row(ticker, ticker, "<i>Firm</i>", ("+10%", "$12"), list(notes), "$5.00", -1.0, None)


def test_the_list_folds_what_is_long_and_hides_only_when_asked():
    heads = (("Sales Growth", "+10.3%"), ("Price for $1 of Profit", ""))
    page = list_board.board_html([_row(f"T{at}", [("bad", "Many New Shares")] if at == 11 else []) for at in range(12)], heads, 10)
    assert "Show All 12" in page and "Hide 1 With a Serious Red Flag" in page and page.count("lb-serious") == 1 and "checked" not in page
    assert "<i>Firm" not in page and "Typical Stock: +10.3%" in page
    assert "Show All" not in list_board.board_html([_row()], heads, 10) and "Hide " not in list_board.board_html([_row()], heads, 10)


def test_the_styles_of_both_work_in_light_and_dark():
    for dark in (False, True):
        styles = list_board.styles(look.colors(dark))
        assert styles.count("{") == styles.count("}") and "{{" not in styles and not re.search(r"<\w", styles)


def test_a_phone_gets_each_part_as_a_line_with_its_number():
    import screener_pro
    page = screener_pro._folds("<section><h3>Just Missed: <b>28</b></h3><p>x</p></section><section class=a><h3>Sectors on This List</h3></section>", {"Sectors": "Energy 3"})
    assert "<summary><span>Just Missed</span><b>28</b></summary></details><h3>Just Missed: <b>28</b></h3><p>x</p>" in page  # a computer still gets its title
    assert "<section class=a><details" in page and "<span>Sectors</span><b>Energy 3</b>" in page


def test_no_heading_takes_the_id_of_its_block():
    """A block without a title already writes an anchor with its key, so a heading in it needs a name of its own."""
    code = (Path(__file__).resolve().parents[1] / "screener_pro.py").read_text()
    blocks, headings = (set(re.findall(rf'blocks\.{kind}\("(\w+)"', code)) for kind in ("block", "heading"))
    assert blocks and headings and not blocks & headings
