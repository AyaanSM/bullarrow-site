"""The nightly copies of accounts: when they are made, who can get to them, and that a deleted account leaves them.

Most of it needs wrangler, as test_account_lists.py does, whose first lines say how to start it. BUILT_SITE can be an empty folder here.
"""

import datetime
import json
import re
import subprocess

import pytest
from test_account_lists import HERE, MODULES, ROOT, address, in_browsers, os  # noqa: F401

import privacy_view


def test_the_privacy_page_names_the_first_night_and_says_so_before():
    day = datetime.date.fromisoformat(re.search(r'COPIES_SINCE = "([\d-]+)"', (ROOT / "fast_site/copies.js").read_text(encoding="utf-8"))[1])
    assert privacy_view.COPIES_SINCE == f"{day:%B} {day.day}, {day.year}"
    assert datetime.datetime.strptime(privacy_view.UPDATED, "%B %d, %Y").date() < day


@in_browsers
@pytest.mark.parametrize("case, expected", [
    ("night", {"before": 0, "runs": [[False, 0, False], [True, 0, True], [True, 0, True]], "all": True, "kept": {"id": "google-oauth2|night-ann", "email": "ann.night@example.com", "text": '["KO"]', "ip": False}, "named": False, "byKey": [400, 400]}),
    ("deleted", {"was": [2, 2], "left": [200, 0, 3], "empty": {}, "again": '["AAPL"]', "old": [[], []]}),
    ("broughtBack", {
        "others": [404, 404, 404], "done": 200, "back": {"portfolio": {"lots": [{"ticker": "NKE", "shares": 10, "cost": None, "date": None}]}, "reasons": {"KO": "x"}, "watchlist": ["KO"]},
        "known": [{"day": "2027-04-06", "before": False}, {"day": "2027-04-06", "before": True}], "undone": 200, "watchlist": [], "log": [["bring-back", 1], ["bring-back", 1]], "about": ["2027-04-06", True, 0, False, False]}),
    ("lost", {"joined": {"done": True}, "nothing": {}, "back": True, "ann": {"watchlist": ["KO", "DIS"]}, "bob": {"watchlist": ["MSFT"]}, "cy": 401, "wrong": 400, "member": 404}),
    ("page", {"computer": ["Fine", 0, ["Night to Jun 6"]], "phone": ["Fine", 0, ["Night to Jun 6", "Before a copy was brought back, Jun 6"]], "watchlist": ["KO"], "wrong": []}),
])
def test_accounts_are_copied_every_night(address, case, expected):
    done = subprocess.run(["node", HERE / "copies.mjs", address, case, *filter(None, [os.environ.get("PICTURES")])], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == expected
