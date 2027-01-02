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
    assert ("Inside Our Range" in drawn) == inside and ("Farther Off" in drawn) != closer and "Saved Dec 30" in drawn


def test_few_results_say_nothing_about_how_good_we_are():
    rows = record.judged(record.all_of([_one(JOBS, 143.)], OWN, pd.DataFrame(), AT + 9))
    assert "too early" in view.hero_html(rows, []) and "1 of 1" in view.hero_html(rows, [])
    assert "No Result Is In Yet" in view.hero_html(rows.iloc[:0], [])
