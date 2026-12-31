"""What a company changed in its own forecast: outlooks.py, its table and the block that shows it."""

import re

import pandas as pd
import pytest

import outlooks as rules
import outlooks_view as view

TODAY = pd.Timestamp("2026-12-31")
HEAD = ["ticker", "period", "item", "basis", "old", "new", "note", "before", "filed", "cik", "beforeNumber", "filedNumber", "read"]


def table(*lines):
    return pd.DataFrame([["AB", "2026", item, basis, old, new, note, pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-01"), "1", "0-26-1", "0-26-2", "2026-12-31"] for item, basis, old, new, note in lines], columns=HEAD)


@pytest.mark.parametrize("old, new, turn", [
    ("$2 to $4", "$2 to $4", "Same"), ("$2 to $4", "about $4", "Higher"), ("$2 to $4", "about $2", "Lower"), ("$2 to $4", "$2.50 to $3.50", "Narrower"), ("about $3", "$2 to $4", "Wider"),
    ("$19.50 to $20.00", "at least $20.50", "Higher"), ("about 5%", "at least 5%", "Higher"), ("at least 5%", "at least 5%", "Same"), ("at least $27.00", "at least $29.00", "Higher"), ("10% to 13%", "about 10%", "Lower")])
def test_turn(old, new, turn):
    assert rules.turn(rules.span(old), rules.span(new)) == turn


def test_a_text_that_is_no_range_is_refused():
    for text in ("$5", "5% growth", "low single digits", "1 to 2 to 3"):
        with pytest.raises(ValueError):
            rules.span(text)


def test_the_table_is_complete_and_sound():
    lines = rules.load()
    assert not lines.duplicated(["ticker", "item", "basis"]).any()
    for ticker, own in lines.groupby("ticker"):
        assert own[["period", "before", "filed", "cik", "beforeNumber", "filedNumber"]].drop_duplicates().shape[0] == 1, ticker  # one pair of releases
    for row in lines.itertuples():
        old, new = rules.span(row.old), rules.span(row.new)
        assert old.low <= old.high and new.low <= new.high, row
        unit = lambda text: "B" if "B" in text else "%" if "%" in text else "$"
        assert unit(row.old) == unit(row.new), row
        assert 50 <= (row.filed - row.before).days <= 125, row
        assert .5 < new.middle / old.middle < 2 if unit(row.old) != "%" and old.middle else True, row
        assert re.fullmatch(r"\d{10}-\d\d-\d{6}", row.filedNumber) and re.fullmatch(r"\d{10}-\d\d-\d{6}", row.beforeNumber)


def test_nothing_is_shown_once_newer_results_are_out_or_it_is_old():
    lines = table(("Sales", "", "$1B to $2B", "$2B to $3B", ""))
    assert rules.of("AB", TODAY, None, lines) and rules.of("AB", TODAY, pd.Timestamp("2026-11-02"), lines)
    assert rules.of("AB", TODAY, pd.Timestamp("2026-12-20"), lines) is None
    assert rules.of("AB", TODAY + pd.Timedelta(days=90), None, lines) is None
    assert rules.of("XY", TODAY, None, lines) is None


def test_newer_results_are_listed_to_be_read():
    filings = pd.DataFrame({"ticker": ["AB", "AB", "CD"], "topic": [rules.RESULTS] * 3, "filed": ["2026-11-01", "2027-01-20", "2027-01-20"], "url": ["a", "b", "c"]})
    lines = table(("Sales", "", "$1B to $2B", "$2B to $3B", ""))
    assert rules.to_read(filings, lines) == [("AB", "2027-01-20", "b")]
    assert rules.newest_results(filings, "AB") == pd.Timestamp("2027-01-20") and rules.newest_results(filings, "ZZ") is None


def test_the_sentence():
    said = lambda *lines: view.headline(rules.of("AB", TODAY, None, table(*lines)), "Acme")
    assert said(("Sales", "", "$1B to $2B", "$2B to $3B", ""), ("Operating margin", "", "5% to 6%", "about 5%", "")) == "Acme now expects higher sales but lower operating margin than in August."
    assert said(("Profit per share", "adjusted", "$1 to $2", "$2 to $3", ""), ("Profit per share", "reported", "$1 to $2", "about $1", "")) == "Acme now expects higher adjusted profit per share but lower reported profit per share than in August."
    assert said(("Profit per share", "adjusted", "$1 to $2", "$2 to $3", ""), ("Profit per share", "reported", "$1 to $2", "$2 to $3", "")) == "Acme now expects higher profit per share than in August."
    assert said(("AFFO per share", "", "$1 to $2", "$1 to $2", "It says so.")) == "Compared with August, Acme gives the same forecast for AFFO per share. It says so."


def test_more_spending_is_neither_good_nor_bad():
    page = rules.of("AB", TODAY, None, table(("Spending on buildings and equipment", "", "$1B to $2B", "$2B to $3B", ""), ("Sales", "", "$1B to $2B", "about $1B", "")))
    assert [line.good for line in page.lines] == [None, False]
