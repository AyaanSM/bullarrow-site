"""Emails about a member's own stocks: what the news file says, what the email looks like, and who gets one when.

The last tests need wrangler and Playwright, as those of test_account_lists.py do, whose first lines say how to start them.
"""

import json
import re
import shutil
import subprocess

import pandas as pd
import pytest
from test_account_lists import HERE, MODULES, ROOT, address, config, in_browsers, os  # noqa: F401

import alert_news
import market_pulse
import privacy_view

TODAY = pd.Timestamp("2026-12-30")


def lines(warned=(), flags=(), filings=(), out=()):
    return alert_news.lines_of(
        pd.DataFrame(warned, columns=["ticker", "filed", "sign", "large", "url"]), pd.DataFrame(flags, columns=["ticker", "flag", "since", "detail"]),
        pd.DataFrame(filings, columns=["ticker", "filed", "form", "topic", "alsoAbout", "serious", "url"]), list(out),
        lambda ticker: {("Job Cuts or Closures", "u1"): "Of 376 cases, <b>4</b> went bankrupt &amp; so on.", ("Write-Down of Assets", "u1"): "Other."}, lambda one: "$1.11 a share, above the $1.10 expected." if one.get("actual") else "", TODAY)


def test_the_lines_of_a_company_start_with_the_most_important():
    found = lines(
        warned=[("F", "2026-12-29", "layoffs", 1, "u1"), ("F", "2026-12-01", "late", 1, "old"), ("GM", "2026-12-29", "bankrupt", 1, "u")],
        flags=[("F", "dilution", "2026-12-28", "The average share count grew 5% in a year."), ("F", "inventory", "2025-02-01", "Old.")],
        filings=[("F", "2026-12-29", "8-K", "Quarterly Results", "", False, "r"), ("F", "2026-12-28", "DEFM14A", "Merger Vote", "", False, "m"), ("F", "2026-12-28", "8-K", "Leadership Change", "", False, "l")])
    assert list(found) == ["F"]
    assert [(line[1], line[2], line[3]) for line in found["F"]] == [
        ("warning", "Dec 29, 2026", "Job Cuts or Closures"), ("flag", "Dec 28, 2026", "the average share count grew 5% in a year."), ("merger", "Dec 28, 2026", "asks its owners to vote on a merger"), ("results", "Dec 29, 2026", "")]
    assert found["F"][0][4] == "Of 376 cases, 4 went bankrupt & so on."


def test_a_profit_is_only_named_once_it_is_confirmed_and_results_come_once():
    time = int(pd.Timestamp("2026-12-29 16:06", tz="America/New_York").timestamp())
    filing = ("MRVL", "2026-12-29", "8-K", "Quarterly Results", "", False, "r")
    one = {"kind": "results", "ticker": "MRVL", "time": time, "link": "release"}
    waiting, known = (lines(filings=[filing], out=[one | more])["MRVL"] for more in ({}, {"actual": 1.11}))
    alone = lines(out=[one])["MRVL"]
    assert len(waiting) == len(known) == len(alone) == 1
    assert waiting[0][0] == known[0][0] == alone[0][0] == "MRVL|results|2026-12-29"  # so that nobody is told twice
    assert (waiting[0][3], known[0][3], known[0][2]) == ("", "$1.11 a share, above the $1.10 expected.", "Dec 29, 2026, 4:06 PM ET")


@pytest.mark.parametrize("text, merger", [
    ("offer to exchange up to $200 million aggregate principal amount of new 8.00% secured notes due june 2031 for existing notes" + " x" * 9000 + " merger agreement", False),
    ("form s-4 registration statement" + " x" * 1000 + ' the "agreement and plan of merger", dated october 25, 2026, of each share of common stock', True),
    ("to our shareholders: a definitive agreement to combine. securities issued in connection with the mergers and other transactions contemplated by the merger agreement", True),
    ("form s-4 registration statement of a company that sells shares", False),
])
def test_bonds_that_are_swapped_are_no_merger(text, merger):
    assert market_pulse.is_merger(text) is merger


def test_members_can_only_have_emails_once_the_privacy_page_says_so():
    open_to = re.search(r'OPEN_TO = "(\w+)"', (ROOT / "fast_site/alerts.js").read_text(encoding="utf-8"))[1]
    assert open_to in ("owner", "members") and (open_to == "members") == bool(privacy_view.EMAILS_SINCE)


def test_the_addresses_reach_the_worker_and_the_binding_can_be_added():
    asked = config()["assets"]["run_worker_first"]
    assert "/emails/*" in asked and "/account/emails" in asked
    steps = (ROOT / ".github/workflows/cloudflare.yml").read_text(encoding="utf-8")
    command = re.search(r"sed -i '(s\|\^  \"observability\":\|  \"send_email.*?)' fast_site", steps)[1]
    done = subprocess.run(["sed", command, ROOT / "fast_site/wrangler.jsonc"], capture_output=True, text=True, check=True).stdout
    assert '"send_email": [{ "name": "EMAIL"' in done and done.count('"observability"') == 1


MAIL = """
import { mailOf } from "%s";
const line = (kind, title, more = "") => ["id", kind, "Dec 1, 2026", title, more, "https://www.sec.gov/a?b=1&c=2"];
const all = [["MRVL", "Marvell", [line("results", "$1.11 a share, above the $1.10 expected.")]], ["F", "Ford <Motor>", [line("warning", "Job Cuts or Closures", "Of 376 cases, 4 went bankrupt.")]], ["KO", "Coke", [line("results", "")]]];
const three = mailOf(all, { stop: "https://bullarrow.com/emails/stop?key=k" }), two = mailOf(all.slice(0, 2), { stop: "s" }), one = mailOf(all.slice(2), { stop: "s", postal: "PO Box 1" });
const sample = mailOf(all.slice(2), { stop: "s", example: true });
const many = mailOf(Array.from({ length: 15 }, (_, n) => [`A${n}`, `A${n}`, [line("results", "")]]), { stop: "s" });
console.log(JSON.stringify({ subjects: [three, two, one].map((mail) => mail.subject), html: three.html, text: three.text, one: one.html.includes("One of Your Stocks Had News") && one.text.includes("BullArrow, PO Box 1"), sample: [sample.subject, sample.html.includes("Example: News From One Company"), sample.html.includes("Your Stocks Had")], many: many.html.match(/3 more of your stocks/) !== null }));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_email_in_words(tmp_path):
    copy, script = tmp_path / "alerts_mail.mjs", tmp_path / "check.mjs"
    copy.write_text((ROOT / "fast_site/alerts_mail.js").read_text(encoding="utf-8"), encoding="utf-8")
    script.write_text(MAIL % copy.as_uri(), encoding="utf-8")
    done = subprocess.run(["node", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    found = json.loads(done.stdout)
    assert found["subjects"] == ["Ford <Motor> told the SEC: Job Cuts or Closures, and news from 2 more", "Ford <Motor> told the SEC: Job Cuts or Closures, and news from Marvell", "Coke reported results"]
    assert "Ford <Motor>" not in found["html"] and "b=1&#38;c=2" in found["html"] and "undefined" not in found["html"] + found["text"]
    assert found["html"].index("Ford") < found["html"].index("Coke") < found["html"].index("Marvell")
    assert "Results are out" in found["text"] and "- Results: $1.11 a share" in found["text"] and found["one"] and found["many"]
    assert found["sample"] == ["Example: Coke reported results", True, False]


@in_browsers
@pytest.mark.parametrize("case, expected", [
    ("mornings", {
        "on": {"open": True, "owner": False, "signedIn": True, "email": "mornings-ann@example.com", "on": True, "kind": "all", "waiting": False}, "nothingNew": [], "sameDay": [], "tooEarly": [], "thursday": [["ann", "Ford reported results"]],
        "private": False, "headers": ["List-Unsubscribe", "List-Unsubscribe-Post"], "postal": True, "again": [], "sunday": [], "monday": [], "tuesday": [["ann", "Coca-Cola told the SEC: Report Is Late"], ["bob", "Coca-Cola told the SEC: Report Is Late"]]}),
    ("problems", {
        "first": "Emails stopped after 0: E_DAILY_LIMIT_EXCEEDED", "second": [["ann", "Ford: merger papers filed"], ["cat", "Ford: merger papers filed"]], "third": [], "bob": False, "noFile": "the news file answered 404",
        "later": [["ann", "Ford has a new warning sign"], ["cat", "Ford has a new warning sign"]]}),
    ("links", {
        "on": [True, True], "subject": "Is this your email address?", "twice": 0, "before": [], "opened": 200, "still": True, "now": False, "mail": "Ford told the SEC: Report Is Late", "looked": True, "stopped": False, "wrong": 404}),
    ("owner", {
        "closed": [{"open": False}, {"open": False}], "sent": [["sam", "Ford told the SEC: Report Is Late"]], "said": "sent", "now": ["owner-sam@example.com"], "member": "not a choice", "out": {"open": True, "owner": True, "signedIn": False}, "example": [404, 200]}),
    ("deleted", {"elsewhere": 403, "wrong": "not a choice", "before": 1, "done": 200, "after": 0}),
])
def test_who_gets_an_email_and_when(address, case, expected):  # noqa: F811
    done = subprocess.run(["node", HERE / "alerts.mjs", address, case], capture_output=True, text=True, timeout=60, env={**os.environ, "NO_PROXY": "localhost"})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == expected
