"""Why Isn't My Stock Here?: the answer has to agree with the list itself, for every list."""

import pytest

import scan_library
import scan_engine as scans
import scans_view
import tool_data as data
import why_not
import why_not_view


@pytest.fixture(scope="module")
def table():
    return data.scan_table()


def test_agrees_with_every_list(table):
    for key, scan in scan_library.SCANS.items():
        found = scans.run_query(table, scan.query)[0].index
        for ticker in [*found[:2], "NVDA", "JPM", "KO"]:
            rules = why_not.check(table, scan.query, ticker)
            assert all(rule.answer == why_not.PASSES for rule in rules) == (ticker in found), (key, ticker)
            assert rules[-1].left == len(found), key


def test_finds_a_stock_by_ticker_or_name(table):
    assert [why_not.find(table, typed) for typed in ("nvda", " Nvidia ", "brk.b", "costco", "ford", "zzzq", "")] == ["NVDA", "NVDA", "BRK-B", "COST", "F", None, None]


def test_a_missing_figure_is_not_a_miss(table):
    rules = why_not.check(table, "ROCE > 20 AND Market Cap > 1", "JPM")
    assert [rule.answer for rule in rules] == [why_not.UNKNOWN, why_not.PASSES] and rules[0].has == (("ROCE", None),)
    assert "isn&#x27;t on this list because 1 of 2 rules can&#x27;t be checked" in (said := why_not_view.result(table, "ROCE > 20 AND Market Cap > 1", "JPM", scans_view.plain_rule)) or "isn't on this list because 1 of 2 rules can't be checked" in said


def test_rounding_never_hides_a_miss():
    rule = why_not.Rule("Return on Equity > 15", why_not.MISSES, (("Return on Equity", 14.97),), 0)
    assert why_not.written(rule, "Return on Equity", 14.97, "{:.1f}%".format) == "14.97%"
    assert why_not.written(rule, "Return on Equity", 12.3, "{:.1f}%".format) == "12.3%"


def test_kinds_of_company_count_as_rules(table):
    others = [("Sector is Energy", table["sector"].fillna(""), table["sector"].eq("Energy"))]
    said = why_not_view.result(table, "Market Cap > 1", "nvda", scans_view.plain_rule, others)
    fits = ((table["marketCap"] > 1e9) & table["sector"].eq("Energy")).sum()
    assert "misses 1 of 2 rules" in said and "Technology" in said and f"<td>{fits:,}</td>" in said


def test_what_a_visitor_types_is_never_markup(table):
    assert "<b>" not in why_not_view.result(table, "Market Cap > 1", "<b>x", scans_view.plain_rule)
