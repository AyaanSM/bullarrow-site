"""How many people come: visitors.js by itself, and with real pages on Cloudflare's own local server.

The last tests need wrangler and Playwright, as those of test_account_lists.py do, whose first lines say how to start them.
"""

import json
import re
import shutil
import subprocess

import pytest
from test_account_lists import HERE, MODULES, ROOT, address, config, in_browsers, os  # noqa: F401

COUNTED = """
import { next, pageOf } from "%s";
const check = (is, want, what) => { if (JSON.stringify(is) !== JSON.stringify(want)) { console.error(what, JSON.stringify(is), JSON.stringify(want)); process.exit(1); } };
const at = (text) => Date.parse(text);
let cookie, counts;
const say = (time, did, signedIn = false) => { ({ cookie, counts } = next(cookie, did, signedIn, at(time))); return counts.map((one) => one.join(" ")); };

check(say("2026-12-30T03:00:00Z", ["page"]), ["20261229 new"], "a first visit, on the day it is in Chicago");
check(say("2026-12-30T03:01:00Z", ["search"]), ["20261229 search", "20261229 real"], "something real");
check(say("2026-12-30T03:02:00Z", ["search", "page"]), [], "once a day");
check(say("2026-12-30T03:03:00Z", ["watch", "page"]), ["20261229 looked", "20261229 watch"], "a third page");
check(say("2026-12-30T06:30:00Z", ["page"]), [], "past midnight is still the same visit");
check(say("2026-12-30T18:00:00Z", ["page"], true), ["20261230 back", "20261229 returned", "20261230 account"], "the next day");
check(say("2026-12-30T23:30:00Z", ["page"], true), [], "twice on one day");
check(say("2027-01-02T18:00:00Z", ["search"]), ["20270102 back", "20270102 search", "20270102 real"], "returned counts once");
check(cookie.split(".").length, 5, "the cookie holds five things");

cookie = undefined;
say("2026-12-29T18:00:00Z", ["page"]);
check(say("2027-01-05T18:00:00Z", ["page"]), ["20270105 back", "20261229 returned"], "a week later");
cookie = undefined;
say("2026-12-29T18:00:00Z", ["page"]);
check(say("2027-01-06T18:00:00Z", ["page"]), ["20270106 back"], "eight days later is no longer within a week");
for (const wrong of ["x", "20270101.20270101.1.0.", "20261230.20261229.1.0.", "20261229.20261229.1.0.<b>"]) {
    cookie = wrong;
    check(say("2026-12-29T18:00:00Z", ["page"]), ["20261229 new"], `not our cookie: ${wrong}`);
}
cookie = undefined;
say("2026-12-29T18:00:00Z", ["page"]);
check(say("2026-12-29T18:01:00Z", ["read.us.2026-12-28-move"]), ["20261229 read.us.2026-12-28-move"], "a story that was opened");
check(cookie.includes("read") || cookie.includes("move"), false, "the cookie doesn't say which");
cookie = undefined;
check(say("2026-12-31T18:00:00Z", ["page", "at./stock/KO", "from.x.brand-film"]), ["20261231 new"], "pages and posts only count from the day in the privacy text");
check(say("2027-01-05T18:00:00Z", ["page", "at./in/stock/M&M.NS", "from.x.brand-film"]), ["20270105 back", "20261231 returned", "20270105 at./in/stock/M&M.NS", "20270105 from.x.brand-film"], "a page and a post");
check([cookie.includes("stock"), cookie.split(".").slice(5, 7)], [false, ["x", "brand-film"]], "the cookie has the post but not the page");
check(next(cookie, ["page"], true, at("2027-01-06T18:00:00Z")).joined, ["x.brand-film", at("2027-01-05T18:00:00Z")], "signed in within the week");
check(next(next(cookie, ["page"], true, at("2027-01-06T18:00:00Z")).cookie, ["page"], true, at("2027-01-06T19:00:00Z")).joined, null, "only once");
check(next(cookie, ["page"], true, at("2027-01-13T18:00:00Z")).joined, null, "after a week no more");
check(next(cookie, ["page"], false, at("2027-01-13T18:00:00Z")).cookie.includes("brand"), false, "and the name is gone");
const now = at("2026-12-31T18:00:00Z");
check(pageOf({}, now).includes("Nobody yet"), true, "an empty page");
check(pageOf({ 20261229: { new: 3, returned: 1 } }, now).includes("1 of 3 people"), true, "in words");
check(pageOf({ 20261229: { new: 3 }, 20261231: { back: 1 } }, now).match(/Today|Dec 29/g), ["Today", "Dec 29"], "the newest day first");
check(pageOf({ 20261229: { "read.us.a-b": 2 }, 20261230: { "read.us.a-b": 3 } }, now).match(/a b<\\/th><td>(\\d+)/)[1], "5", "stories by how often they were opened");
check(pageOf({ 20261229: { new: 3 } }, at("2027-02-15T18:00:00Z")).includes("Nobody yet"), true, "older than four weeks");
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_who_is_new_and_who_came_back(tmp_path):
    copy, script = tmp_path / "visitors.mjs", tmp_path / "check.mjs"
    copy.write_text((ROOT / "fast_site/visitors.js").read_text(encoding="utf-8"), encoding="utf-8")
    script.write_text(COUNTED % copy.as_uri(), encoding="utf-8")
    done = subprocess.run(["node", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_worker_gets_what_is_counted():
    assert {"/visit", "/visitors"} <= set(config()["assets"]["run_worker_first"])
    assert config()["exports"].keys() == {one["class_name"] for one in config()["durable_objects"]["bindings"]}
    known = set(re.findall(r"(\w+): \"\w\"", re.search(r"const DID = \{(.*?)\}", (ROOT / "fast_site/visitors.js").read_text(encoding="utf-8"))[1]))
    code = "".join((ROOT / "fast_site" / name).read_text(encoding="utf-8") for name in ("site.js", "page.js"))
    said = {name for call in re.findall(r"\bdid\((.*?)\);", code) for name in re.findall(r'"(\w+)"', call.split("? ")[-1])}
    assert said == known | {"page"}


@in_browsers
def test_people_on_several_days(address):
    done = subprocess.run(["node", HERE / "visitors.mjs", address, "test-key"], capture_output=True, text=True, timeout=200, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    found = json.loads(done.stdout)
    text = found.pop("text")
    assert "1 of 2 people" in text and "Today" in text
    first = {"new": 2, "real": 2, "watch": 1, "search": 1, "looked": 1}
    assert found == {
        "withoutKey": 404, "wrongKey": 404, "address": "/visitors", "before": {}, "early": [1, None], "owner": [[204], None], "program": [], "onlyOpened": 0, "nobody": {},
        "firstDay": {"20261229": first}, "secondDay": {"20261231": {"back": 1, "real": 1, "screen": 1, "portfolio": 1, "account": 1, "looked": 1}, "20261229": {**first, "returned": 1}}, "wide": 0, "removed": 0,
    }
