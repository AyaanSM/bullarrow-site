"""What BullArrow Expects on the Calendar: when it shows, and that the misses it names are those of the saved estimates."""

import pandas as pd
import pytest

import economic_estimates_view as view
import reports_view

LAST = {"cpi": {"before": 3.7}, "jobs": {"before": -6.0}}


@pytest.fixture
def saved(monkeypatch):
    table = pd.DataFrame([("Inflation", "2020-04", 9, 8, 10, 1, "test"), ("Inflation", "2026-10", 3.0, 2.8, 3.2, 3.1, "test"), ("Inflation", "2026-11", 3.0, 2.8, 3.2, 3.5, "test"), ("Inflation", "2026-12", 3.3, 3.1, 3.5, None, "2026-12-30"),
                          ("Jobs added", "2026-11", 122, 10, 233, -6, "test"), ("Jobs added", "2026-12", 105, -5, 214, None, "2026-12-30")], columns=["report", "month", "estimate", "low", "high", "actual", "made"])
    monkeypatch.setattr(view.data, "load", lambda name: table)
    return table


def test_it_names_the_estimate_its_range_and_the_average_miss_without_the_break(saved):
    drawn = view.block({"cpi": "2027-01-13", "jobs": "2027-01-08"}, LAST)
    assert "Prices Up About 3.3% in a Year" in drawn and "3.1% to 3.5%" in drawn and "after 3.7% the month before" in drawn
    assert "<b>0.30 points</b> on average. 50 of 100" in drawn  # April 2020 isn't in it
    assert "About 105,000 Jobs Added" in drawn and "−5,000 to 214,000" in drawn and "after 6,000 lost the month before" in drawn
    assert drawn.count("ee-came ee-out") == 4  # April 2020, November in both, and the legend


def test_an_estimate_goes_once_its_report_is_out(saved):
    drawn = view.block({"cpi": "2027-01-13", "jobs": "2027-02-05"}, LAST)
    assert "Prices Up" in drawn and "Jobs Added" not in drawn
    assert view.block({"cpi": "2027-02-10", "jobs": "2027-02-05"}, LAST) == ""


def test_the_column_has_an_estimate_only_where_there_is_one(saved):
    expected = view.ahead({"cpi": "2027-01-13", "jobs": "2027-01-08"})
    drawn = reports_view.figures_html({"name": "Consumer Inflation (CPI)", "before": 3.7}, expected)
    assert "<b>3.3% in a Year</b></div>" in drawn and "<b>3.7% in a Year</b>" in drawn
    for name in ("Consumer Inflation Without Food and Energy", "Jobs Report: Unemployment Rate", "Retail Sales"):
        assert "No Estimate" in reports_view.figures_html({"name": name, "before": 1}, expected)


def test_the_saved_file_is_whole():
    table = pd.read_csv(view.data.PATHS["economic_estimates"] if hasattr(view.data, "PATHS") else "data/economic_estimates.csv")
    assert set(table["report"]) == {*view.KINDS, *view.OTHERS.values()} and not table.duplicated(["report", "month"]).any()
    assert (table["low"] <= table["estimate"]).all() and (table["estimate"] <= table["high"]).all()


def test_reports_without_a_model_use_their_tested_stand_in(monkeypatch):
    table = pd.DataFrame([("Core inflation", "2026-12", 3.0, None, "")], columns=["report", "month", "estimate", "actual", "made"])
    monkeypatch.setattr(view.data, "load", lambda name: table)
    events = [{"name": name, "time": time, "before": before} for name, time, before in (
        ("New Unemployment Claims", "2026-12-31T13:30:00Z", 181.0), (view.ORDERS, "2027-01-07T15:00:00Z", -1.6), ("Consumer Inflation Without Food and Energy", "2027-01-13T13:30:00Z", 2.9), ("Consumer Sentiment", "2027-01-08T15:00:00Z", 56.4))]
    assert view.ahead({}, events) == {"New Unemployment Claims": 181.0, view.ORDERS: -1.6, "Consumer Inflation Without Food and Energy": 3.0}
    first_count = [{"name": view.ORDERS, "time": "2027-01-27T13:30:00Z", "before": -1.6}, {"name": "Consumer Inflation Without Food and Energy", "time": "2027-02-10T13:30:00Z", "before": 3.0}]
    assert view.ahead({}, first_count) == {}


def test_the_company_column_shows_only_figures_that_count_the_same_way(monkeypatch):
    import results_week_view as week
    ours = pd.DataFrame([("BOTH", 100., 95., 1.0, .9), ("SALES", 100., 95., 1.0, .5), ("BOUGHT", 100., 95., 1.0, .9), ("OTHER", 100., 95., 1.0, .9), ("LATER", 100., 95., 1.0, .9), ("FILED", 100., 95., 1.0, .5)],
                        columns=["ticker", "sales", "salesAgo", "eps", "epsAgo"]).assign(quarterEnd="2026-12-26", profitKind=["same"] * 5 + ["reported"])
    theirs = pd.DataFrame([("BOTH", 104., 95., .91), ("SALES", 104., 95., .8), ("BOUGHT", 140., 95., .9), ("OTHER", 104., 120., .9), ("LATER", 104., 95., .9), ("FILED", 104., 95., .8)],
                          columns=["ticker", "soonSales", "soonSalesAgo", "soonEpsAgo"]).assign(soonEnd=["2026-12-31"] * 4 + ["2027-03-31", "2026-12-31"]).set_index("ticker")
    monkeypatch.setattr(week.data, "load", lambda name: ours)
    monkeypatch.setattr(week.country_choice, "current", lambda: week.countries.US)
    assert week.own_figures(ours[["ticker"]], theirs) == {"BOTH": (1.0, 100.0, False), "SALES": (None, 100.0, False), "FILED": (1.0, 100.0, True)}
    assert "No Estimate" in week.own_html(None, week.countries.US)
