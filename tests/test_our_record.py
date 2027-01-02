"""How Our Estimates Did: what is kept, what is judged, and that a miss shows as plainly as a hit."""

import pandas as pd
import pytest

import coming
import our_record as record
import our_record_view as view

AT = int(pd.Timestamp("2027-01-08T13:30Z").timestamp())
OWN = pd.DataFrame([("JPM", "2026-12-31", 5.85, 4.72, "same", "2026-12-31"), ("DAL", "2026-12-31", 1.4, 1.85, "reported", "2026-12-31")], columns=["ticker", "quarterEnd", "eps", "epsAgo", "profitKind", "made"])


@pytest.fixture(autouse=True)
def saved(monkeypatch):
    table = pd.DataFrame([("Jobs added", "2026-12", 105., -5., 214., None, "2026-12-30", -6.), ("Inflation", "2026-12", 3.3, 3.1, 3.5, None, "2026-12-30", 3.7)], columns=["report", "month", "estimate", "low", "high", "actual", "made", "last"])
    monkeypatch.setattr(coming.estimates_view.data, "load", lambda name, country=None: table)


def _one(name, actual, kind="report", ticker="", time=AT):
    return {"id": f"{ticker or name} 2027", "kind": kind, "name": name, "ticker": ticker, "time": time, "link": "https://www.bls.gov/x", "actual": actual}


JOBS = "Jobs Report: Jobs Added"


def test_only_results_of_saved_estimates_are_kept_and_each_once():
    out = [_one(JOBS, 143.), _one("Consumer Sentiment", 57.), _one("JPMorgan Chase", 5.6, "results", "JPM"), _one("Delta Air Lines", 1.5, "results", "DAL")]
    kept = record.settled(out, OWN, pd.DataFrame(), AT + 3600)
    assert list(kept["name"]) == [JOBS, "JPMorgan Chase"] and list(kept["before"]) == [-6., 4.72]
    assert record.settled(out, OWN, kept, AT + 7200).empty
    assert len(record.all_of(out, OWN, kept, AT + 7200)) == 2


def test_a_figure_that_was_never_confirmed_is_kept_as_such():
    out = [_one(JOBS, None)]
    assert record.settled(out, OWN, pd.DataFrame(), AT + 3600).empty and len(record.all_of(out, OWN, pd.DataFrame(), AT + 3600)) == 1
    late = record.settled(out, OWN, pd.DataFrame(), AT + 5 * 86400)
    assert len(late) == 1 and late["actual"].isna().all() and record.judged(late).empty


@pytest.mark.parametrize("actual, off, inside, closer, said", [(143., -38., True, True, "38,000 Too Low"), (-40., 145., False, False, "145,000 Too High"), (105., 0., True, True, "Exactly Right")])
def test_a_miss_is_told_like_a_hit(actual, off, inside, closer, said):
    row = record.judged(record.all_of([_one(JOBS, actual)], OWN, pd.DataFrame(), AT + 9))
    one = next(row.itertuples())
    assert (one.off, one.inside, one.closer) == (off, inside, closer) and view.off_text(one) == said
    drawn = view.result_html(one)
    assert ("Inside Our Range" in drawn) == inside and ("Farther Off Than Last Month’s −6,000" in drawn) != closer and "Saved Dec 30" in drawn


def test_few_results_say_nothing_about_how_good_we_are():
    rows = record.judged(record.all_of([_one(JOBS, 143.)], OWN, pd.DataFrame(), AT + 9))
    assert "too early" in view.hero_html(rows, []) and "Simple Guess in 1 of 1 Result." in view.hero_html(rows, [])
    assert "No Result Is In Yet" in view.hero_html(rows.iloc[:0], [])


def test_past_tests_stand_apart_and_show_where_a_simple_guess_was_better():
    import our_tests_view as tests

    months = [("2019-12", 100., 90., 120., 130., 110.), ("2020-04", -85., -200., 0., -20500., 100.), ("2026-11", 122., 10., 233., -6., 90.)]
    table = pd.DataFrame([("Jobs added", *one, "2026-12-30") for one in months] + [("Economic growth", "2021Q4", 3., 1., 5., 9., 2., "2026-12-30"), ("Economic growth", "2026Q3", 2.4, -2.5, 7.2, 3.4, 3., "2026-12-30")], columns=["report", "month", "estimate", "low", "high", "actual", "plain", "made"])
    assert list(tests.of(table, "Jobs added")["left"]) == [False, True, False] and list(tests.of(table, "Economic growth")["left"]) == [True, False]
    drawn = tests.card(table)
    assert "2 Tests" in drawn and "79,000 Jobs" in drawn and "128,000 Jobs" in drawn and "Nov 2026" in drawn and "20.4 million" in drawn and "0 of 2" in drawn
    assert "Simple Guess Was Closer" in drawn and "never count in the results above" in drawn
    whole = tests.table_of("Jobs added", tests.of(table, "Jobs added"))
    assert list(whole["Our Estimate"]) == [122000, -85000, 100000] and list(whole["In the Averages"]) == ["Yes", "No", "Yes"]
    assert tests.card(table.iloc[:0]) == ""
    assert "2019" not in view.hero_html(record.judged(record.all_of([], OWN, pd.DataFrame(), AT)), [])
