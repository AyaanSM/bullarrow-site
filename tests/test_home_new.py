"""Home of the USA: the three findings of the day, the changes in own stocks, and our estimate as a picture."""

import re
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coming
import home_findings as view
import home_own_view
import home_today_view
import insights

ROOT = Path(__file__).resolve().parents[1]
PAGES = {name: type("Page", (), {"url_path": name.lower().replace(" ", "-")}) for name in (*insights.FINDERS, "Insights")}


def test_the_findings_take_turns_every_day():
    assert view.of_day(8, view.FIRST_DAY) == [0, 1, 2] and view.of_day(8, "2027-01-03") == [3, 4, 5] and view.of_day(8, "2027-01-04") == [6, 7, 0]
    assert view.of_day(8, "2027-01-01") == [5, 6, 7] and view.of_day(2, "2027-03-09") in ([0, 1], [1, 0]) and view.of_day(0, "2027-01-02") == []
    shown = [at for day in pd.date_range("2027-01-02", periods=8) for at in view.of_day(8, day)]
    assert all(shown.count(at) == 3 for at in range(8))


def test_every_finding_can_stand_on_home():
    assert set(view.ORDER) == set(insights.FINDERS)
    for name, one in insights.everything().items():
        if name != "Company Fears":  # its words are in a private file
            assert one.home and one.home.when and len(one.home.title) <= 80, name
        card = view.card_html(name, one.home, "x") if one.home else ""
        assert "nan" not in card.lower().replace("financ", "") and "<script" not in card, name


def test_only_three_of_them_show_and_all_are_there():
    made = view.cards(PAGES)
    page = view.section_html(made, view.FIRST_DAY, "insights")
    assert page.count('class="on') == 3 and page.count('class="on lead"') == 1 and page.count('target="_self" data-plain>') == len(made) >= 6


def test_the_live_job_shows_what_the_build_kept(monkeypatch):
    monkeypatch.setattr(view, "KEPT", ['<a href="kept">'])
    monkeypatch.setattr(insights, "everything", lambda: pytest.fail("has no data there"))
    assert view.cards(PAGES) == ['<a href="kept">']


def test_the_example_has_different_labels(monkeypatch):
    monkeypatch.setattr(home_own_view.my_stocks_view, "name_of", lambda ticker: ticker)
    change = [["2026-12-18", "Results", "Fell", "1", "2", "W", "", ""]]
    stocks = {name: {"s": label, "e": change} for name, label in {"A": "W", "B": "W", "C": "B", "D": "M", "E": "N", "F": "B"}.items()} | {"G": {"s": "B", "e": []}}
    found = home_own_view.example_of(stocks, ["G", "E", "A", "B", "C", "D", "F", "none"])
    assert [(one["t"], one["s"]) for one in found] == [("A", "W"), ("C", "B"), ("D", "M"), ("B", "W")]
    assert home_own_view.example_of(stocks, ["A", "B"]) is None


def test_our_estimate_is_a_picture_with_its_range():
    found = coming.range_figures("Jobs Report: Jobs Added", pd.Timestamp("2027-01-08T13:30Z"))
    assert [found[key][1] for key in ("estimate", "low", "high", "last")] == ["+105,000", "−5,000", "+214,000", "−6,000"]
    page = home_today_view.range_html(found)
    places = {name: float(re.search(rf'class="{name}" style="left: ([\d.]+)%', page)[1]) for name in ("likely", "dot", "last")}
    assert places["last"] <= places["likely"] < places["dot"] < 96 and "We expect +105,000" in page and "Likely −5,000 to +214,000" in page
    assert coming.range_figures("Fed Minutes", pd.Timestamp("2027-01-08T13:30Z")) is None
