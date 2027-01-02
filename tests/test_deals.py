import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import deals_view
import takeovers

DAYS = pd.to_datetime(["2026-12-28", "2026-12-29", "2026-12-30"])
CLOSES = pd.DataFrame({"CASH": [9, 9.5, 10], "SHARE": [50, 50, 50], "BUYER": [20, 24, 25]}, index=DAYS, dtype=float)


def made(*rows):
    base = dict.fromkeys(takeovers.COLUMNS) | {"company": "A Company", "buyer": "A Buyer", "step": "Vote", "signed": "2026-12-29", "status": takeovers.OPEN, "url": "https://www.sec.gov/x", "read": "2026-12-30"}
    table = pd.DataFrame([base | row for row in rows], columns=takeovers.COLUMNS)
    return deals_view.offers(takeovers.measured(table, CLOSES, {"CASH": 1, "SHARE": 2}), takeovers.over(table, DAYS[-1]), CLOSES)


def test_what_the_page_gets_of_an_offer():
    share, cash = made({"ticker": "CASH", "cash": 11.0, "company": "Maplebear (Instacart)", "note": "Holders said yes on December 1", "buyer": "A group led by its owner"}, {"ticker": "SHARE", "ratio": 2.0, "pays": "BUYER", "cash": 5.0, "headline": "The US Sued"})["offers"]
    assert cash["name"] == "Instacart" and cash["buyer"] == "a group led by its owner" and cash["voted"] and cash["note"] == "Owners said yes on December 1"
    assert cash["then"] is None and cash["gets"] == [None, 11, 11] and cash["before"] == 9 and cash["about"]
    assert share["worth"] == 55 and share["then"] == 45 and share["gets"] == [None, 53, 55] and share["paysPrice"] == 25 and share["headline"] == "The US Sued"


def test_it_can_be_sent_and_leaves_nothing_unclear():
    found = made({"ticker": "CASH", "cash": 11.0}, {"ticker": "GONE", "status": takeovers.FINISHED, "statusDay": "2026-12-20", "cash": 3.0})
    assert "NaN" not in json.dumps(found) and found["ended"][0]["done"] and found["day"] == "2026-12-30"


@pytest.mark.parametrize("words", ["chance", "odds"])
def test_nobody_gets_our_chances(words):
    assert words not in json.dumps(made({"ticker": "CASH", "cash": 11.0}))


def test_the_script_brings_its_styles():
    script = deals_view.script()
    assert "/* deals.css */" not in script and "--near1" in script
    fields = script.split("const FIELDS = [")[1].split("]")[0]
    assert fields.count('"') == 32  # as many as build_past_takeovers.py of the other repository writes


def test_the_older_page_stays_without_the_new_one():
    assert deals_view.NEXT is None and deals_view.addresses(None, None, None) is None
