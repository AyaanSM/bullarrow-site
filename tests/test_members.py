"""What visitors without an account see, on both sites: members.py, and worker.js on Cloudflare's own local server.

The last tests need wrangler and Playwright, as those of test_account_lists.py do, whose first lines say how to start them.
"""

import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import answers
import countries
import country_choice
import members
import settings
from test_account_lists import HERE, MODULES, address, config, in_browsers, os  # noqa: F401

PAGES = {"us": {"Portfolio": "portfolio"}, "in": {"Strategies": "strategies", "Portfolio": "portfolio"}}  # those that only members see at all
WITH_PARTS = {"company_page.py": "stock", "scans_view.py": "screener", "screener_pro.py": "screener", "smart_money_view.py": "top-investors", "top_investors_view.py": "top-investors", "option_activity_view.py": "options", "basket_view.py": "strategies", "live_test_page.py": "strategies", "strategy_pair_view.py": "strategies", "screener_view.py": "strategies", "all_tests_view.py": "backtest"}


def test_the_worker_knows_every_page_with_something_for_members(monkeypatch):
    first = config()["assets"]["run_worker_first"]
    code = (ROOT / "fast_site/worker.js").read_text(encoding="utf-8")
    parts, *whole = re.search(r"HAS_PARTS = /(.*?)/, FOR_MEMBERS = \{ us: /(.*?)/, in: /(.*?)/ \};", code).groups()
    for (country, pages), pattern in zip(PAGES.items(), whole):
        monkeypatch.setattr(country_choice, "current", lambda: countries.named(country))
        assert pages.keys() == members.whole_pages()
        assert {name for name in ("strategies", "portfolio", "stock", "backtest") if re.match(pattern.replace("\\/", "/"), f"/{name}")} == set(pages.values())
        for name in {*pages.values(), *WITH_PARTS.values()}:
            assert name == "backtest" and country == "in" or f"{'' if country == 'us' else '/in'}/{name}{'/' if name == 'stock' else ''}*" in first
    assert all(name in parts for name in WITH_PARTS.values())


def test_the_watchlist_is_open_to_everybody():
    assert "Watchlist" not in settings.ACCOUNT_PAGES
    assert not [path for path in config()["assets"]["run_worker_first"] if "watchlist" in path]


def test_who_counts_as_a_visitor_without_an_account(monkeypatch):
    import account
    monkeypatch.setattr(account, "asks_for_accounts", lambda: True)
    assert members.is_outsider()
    monkeypatch.setattr(account, "asks_for_accounts", lambda: False)
    assert not members.is_outsider()
    monkeypatch.setattr(members, "IN_FILES", True)  # bullarrow.com, where the browser says who is signed in
    assert members.is_outsider()
    monkeypatch.setattr(members, "SIGNED_IN", True)
    assert not members.is_outsider()


def test_a_browser_draws_only_the_parts_that_its_visitor_sees(monkeypatch):
    monkeypatch.setattr(members, "IN_FILES", True)
    assert members._shown() == (True, True) and members.has_outsiders()  # a file is the same for everybody
    monkeypatch.setattr(members, "ONE_VISITOR", True)
    assert members._shown() == (False, True) and members.has_outsiders()
    monkeypatch.setattr(members, "SIGNED_IN", True)
    assert members._shown() == (True, False) and members.has_outsiders()


def test_no_other_page_file_has_parts_for_members():
    """Another page would need its address in worker.js and wrangler.jsonc."""
    known = {*WITH_PARTS, "case_view.py", "forensic_view.py", "what_next_view.py", "table_files.py", "members.py"}  # the last ones only draw on a stock's page
    assert {path.name for path in ROOT.glob("*.py") if re.search(r"members\.(part|only|html_for)\(", path.read_text(encoding="utf-8"))} == known


def _answer(key, short="Yes."):
    return answers.Answer(key, f"{key}?", short, "", "", "")


def test_the_plain_answers_are_open_and_none_that_cannot_wait_is_kept_back():
    word, share, money = _answer("word"), _answer("share"), _answer("money")
    cash, quick = _answer("cash", "About 7 months at the pace of the past year."), _answer("share", "Yes, quickly.")
    assert answers.open_to_all([word, share, money]) == [money]
    assert answers.open_to_all([word, share]) == [word]
    changed = _answer("changed")
    assert answers.open_to_all([word, changed, share, money]) == [changed, money]
    assert answers.open_to_all([word, cash, money]) == [cash, money]
    assert answers.open_to_all([word, quick, money]) == [quick, money]
    assert answers.open_to_all([word, _answer("cash", "About 3 years at the pace of the past year."), money]) == [money]


def _open(site, path, **headers):
    """The page as a browser without an account gets it: (its text, its headers)."""
    ask = urllib.request.Request(site + path, headers=headers)
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=30) as answer:
        return answer.read().decode(), answer.headers


@in_browsers
def test_a_visitor_never_gets_what_is_for_members(address):  # noqa: F811
    for path, open_too in (("/stock/NKE", 'class="co-price'), ("/screener", "screener"), ("/portfolio", "Create a Free Account to Open Portfolio")):
        text, headers = _open(address, path)
        assert open_too in text and "Create" in text and "free" in text.lower()
        assert not re.search(r'<div[^>]*class="[^"]*st-key-signed_in_part_', text), path
        assert text.rstrip().endswith("</html>") and headers["cache-control"] == "no-store" and not headers["etag"]
    text, _ = _open(address, "/stock/NKE", **{"If-None-Match": "*", "Cookie": "__Host-offherd=made.up; offherd_signed_in=1"})
    assert "st-key-signed_out_part_" in text and not re.search(r'<div[^>]*st-key-signed_in_part_', text)


@in_browsers
def test_after_signing_in_the_visitor_is_back_with_all_of_it(address):  # noqa: F811
    done = subprocess.run(["node", HERE / "members.mjs", address], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == {
        "invited": "Create a Free Account to Open Portfolio", "back": "/portfolio", "opened": True, "stock": [True, False], "answers": True, "tooWide": 0, "signedOut": [False, True], "errors": []}
