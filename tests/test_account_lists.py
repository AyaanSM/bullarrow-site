"""Portfolios and watchlists in accounts on the fast site: several browsers and people, against Cloudflare's own local server.

Needs Node with Playwright, and wrangler at the path in WRANGLER, which the build machines don't have, so it is skipped there:

    npm install --prefix /tmp/w wrangler@4.177.0
    WRANGLER=/tmp/w/node_modules/.bin/wrangler python -m pytest tests/test_account_lists.py

BUILT_SITE can name a site built with --host cloudflare --accounts --stocks NKE,KO,AAPL, which saves most of the time.
"""

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portfolio_book

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODULES = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip() if shutil.which("npm") else ""
WRANGLER = os.environ.get("WRANGLER")
in_browsers = pytest.mark.skipif(not (WRANGLER and Path(MODULES, "playwright").exists()), reason="needs WRANGLER and Playwright")


def config():
    """wrangler.jsonc without its comments."""
    text = (ROOT / "fast_site/wrangler.jsonc").read_text(encoding="utf-8")
    return json.loads(re.sub(r"(^|\s)//[^\n]*$", "", re.sub(r'(?<=[\]}],) *// .*$', "", text, flags=re.M), flags=re.M))


def test_every_address_of_the_account_reaches_the_worker():
    asked = config()["assets"]["run_worker_first"]
    for address in re.findall(r'"(/account/\w+|/sign-out|/callback)"', (ROOT / "fast_site/sign_in.js").read_text(encoding="utf-8")):
        assert address in asked


JOINED = """
import { asFile, contents, joined, overOf, plain } from "%s";
const check = (is, want, what) => { if (JSON.stringify(is) !== JSON.stringify(want)) { console.error(what, JSON.stringify(is), JSON.stringify(want)); process.exit(1); } };
const lot = (ticker, shares, place) => ({ ticker, shares, ...(place && { in: place }) });
const text = (lots, names, sales) => JSON.stringify({ lots, ...(sales && { sales }), ...(names && { names }) });
const both = (before, here, there) => { const found = joined("portfolio", before, here, there); return found && [JSON.parse(found.text), found.added]; };

check(plain("portfolio", '{"lots": []}'), null, "an empty one is the same as none");
check(plain("portfolio", '{"lots": [{"ticker": "A", "shares": 10.0}], "names": ["X", "Y"], "open": 1}'), text([lot("A", 10)], ["X", "Y"]), "neither spaces nor the open one count");
check(plain("portfolio", '{"text": "AAPL 10"}'), undefined, "an old form is left alone");
check([plain("watchlist", "[]"), plain("watchlist", '{"a": 1}'), plain("watchlist", "x")], [null, undefined, null], "watchlists");

const a = text([lot("A", 1)]), b = text([lot("B", 2)]);
check(both(null, a, b), [{ lots: [lot("B", 2), lot("A", 1, 1)], names: ["My Portfolio", "My Portfolio 2"] }, ["My Portfolio 2"]], "both are kept");
check(both(null, a, a), [{ lots: [lot("A", 1)] }, []], "the same one is kept once");
const two = (one, other) => text([...one, ...other.map((it) => ({ ...it, in: 1 }))], ["Main", "Old"]);
check(both(two([lot("A", 1)], [lot("B", 1)]), two([lot("A", 2)], [lot("B", 1)]), two([lot("A", 1)], [lot("B", 3)])), [{ lots: [lot("A", 2), lot("B", 3, 1)], names: ["Main", "Old"] }, []], "each browser changed another one");
check(both(two([lot("A", 1)], [lot("B", 1)]), text([lot("A", 1)], ["Main"]), two([lot("A", 5)], [lot("B", 1)])), [{ lots: [lot("A", 5)], names: ["Main"] }, []], "one deleted here stays deleted");
check(both(two([lot("A", 1)], [lot("B", 1)]), text([lot("A", 1)], ["Main"]), two([lot("A", 1)], [lot("B", 9)])), [{ lots: [lot("A", 1), lot("B", 9, 1)], names: ["Main", "Old"] }, []], "but not if it was changed elsewhere");
check(both(a, null, text([lot("A", 1), lot("C", 1)])), [{ lots: [lot("A", 1), lot("C", 1)] }, []], "emptied here and added to there");
const many = (count, ticker) => text(Array.from({ length: count }, () => lot(ticker, 1)));
check(both(null, many(200, "A"), many(200, "B")), null, "no room for both");
check(both(null, text([lot("A", 1)], ["A portfolio with a long name ab"]), text([lot("B", 1)], ["A portfolio with a long name ab"]))[1], ["A portfolio with a long name 2"], "a name stays short");
const watched = (...lists) => JSON.parse(joined("watchlist", ...lists.map((list) => list && JSON.stringify(list))).text);
check(watched(["A", "B", "C"], ["A", "C", "D"], ["A", "B", "C", "E"]), ["A", "C", "E", "D"], "added and removed on both sides");
check(joined("watchlist", null, JSON.stringify(Array.from({ length: 30 }, (_, n) => `A${n}`)), JSON.stringify(Array.from({ length: 30 }, (_, n) => `B${n}`))), null, "too many to watch");
const named = (...lists) => joined("watchlists", ...lists.map((list) => list && JSON.stringify({ lists: Object.entries(list).map(([name, stocks]) => ({ name, stocks })), open: "x" }))).text;
check(named({ G: ["A", "B"], Old: ["A"], Gone: ["B"] }, { G: ["A"], Old: ["A"], New: ["C"], Gone: ["B", "C"] }, { G: ["A", "B", "D"], Mine: ["D"] }), JSON.stringify({ lists: [{ name: "G", stocks: ["A", "D"] }, { name: "Mine", stocks: ["D"] }, { name: "New", stocks: ["C"] }, { name: "Gone", stocks: ["B", "C"] }] }), "named lists");
check([plain("watchlists", '{"lists": [], "open": "G"}'), plain("watchlists", "[1]")], [null, undefined], "no named lists");
const all = { portfolio: { text: two([lot("A", 1), lot("A", 2)], [{ ticker: "B", shares: 1, name: '=x, "y" z' }]) }, "watchlist-in": { text: '["X.NS"]' }, "watchlists-in": { text: '{"lists":[{"name":"Banks","stocks":["X.NS","GONE.NS"]}]}' }, watchlist: { text: '{"odd":1}' } };
check(contents(all).map((one) => [one.name, one.title, one.tickers, one.open]), [["portfolio", "Main", ["A"], 0], ["portfolio", "Old", ["B"], 1], ["watchlists-in", "Watchlist", ["X.NS"], ""], ["watchlists-in", "Banks", ["X.NS"], "Banks"]], "what there is");
check(asFile(all).split("\\r\\n").slice(1), ["Main,A,,1,,,,,,", "Main,A,,2,,,,,,", `Old,B,"'=x, ""y"" z",1,,,,,,`, "Watchlist (India),X.NS,,,,,,,,", "Banks (India) (Watchlist),X.NS,,,,,,,,", "Banks (India) (Watchlist),GONE.NS,,,,,,,,"], "as a file");
const reason = (why, on, said = "") => ({ why, said, on }), reasons = (...lists) => JSON.parse(joined("reasons", ...lists.map((list) => list && JSON.stringify(list)))?.text ?? "null");
check([plain("reasons", "{}"), plain("reasons", "[1]"), plain("reasons", '{"KO": {"why": "profit"}}')], [null, undefined, '{"KO":{"why":"profit"}}'], "reasons");
check(reasons({ A: reason("growth", "2026-01-01"), B: reason("profit", "2026-01-01") }, { A: reason("growth", "2026-01-01"), C: reason("margin", "2026-02-01") }, { A: reason("margin", "2026-03-01"), B: reason("profit", "2026-01-01") }), { A: reason("margin", "2026-03-01"), C: reason("margin", "2026-02-01") }, "one removed here, one added here, one changed there");
check(reasons(null, { A: reason("growth", "2026-05-01") }, { A: reason("profit", "2026-04-01") }), { A: reason("growth", "2026-05-01") }, "the newer reason stays");
check(asFile({ reasons: { text: JSON.stringify({ KO: reason("profit", "2026-01-01"), X: reason("other", "2026-01-01", "I like it") }) } }).split("\\r\\n").slice(1), ["Reason,KO,Always makes a profit,,,,,,,", "Reason,X,I like it,,,,,,,"], "reasons as a file");
const names = (count, of) => JSON.stringify(Array.from({ length: count }, (_, n) => `${of}${n}`)), group = (count, of) => JSON.stringify({ lists: [{ name: "G", stocks: JSON.parse(names(count, of)) }] });
check(joined("watchlists", null, group(30, "A"), group(30, "B")), null, "a named list has room for 50 too");
check([overOf("watchlist-in", names(30, "A"), names(33, "B")), overOf("watchlists", group(30, "A"), group(30, "B")), overOf("portfolio", many(200, "A"), many(200, "B")), overOf("portfolio", a, a)],
    ["63 stocks on your Watchlists in India, and 50 fit", "60 stocks on watchlists of the same name, and 50 fit", "400 purchases, and 300 fit", "your portfolios"], "what there is too much of");
check([asFile({}), contents({})], [null, []], "nothing yet");
if (process.argv[2]) console.log(asFile({ portfolio: { text: JSON.stringify({ lots: [{ ticker: "NKE", shares: 10, cost: 71.5, date: "2025-03-04" }, { ticker: "GOLD-BAR", shares: 2, cost: null, date: null, name: "Bars", price: 100, kind: "Other" }], sales: [{ ticker: "KO", shares: 1, cost: 50, date: "2025-01-02", soldFor: 60, soldOn: "2026-01-02" }] }) } }));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_two_versions_of_a_list_are_joined_without_losing_anything(tmp_path):
    copy, script = tmp_path / "lists.mjs", tmp_path / "check.mjs"
    copy.write_text((ROOT / "fast_site/lists.js").read_text(encoding="utf-8"), encoding="utf-8")
    script.write_text(JOINED % copy.as_uri(), encoding="utf-8")
    done = subprocess.run(["node", script, "print"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    lots, problems, _ = portfolio_book.read_csv(done.stdout.encode(), {"NKE", "KO"})  # what the Account page gives can be uploaded again
    assert [(lot["ticker"], lot["shares"], lot["cost"], lot["date"]) for lot in lots] == [("NKE", 10, 71.5, "2025-03-04"), ("GOLD-BAR", 2, None, None), ("KO", 1, 50, "2025-01-02")] and not problems


def test_the_limits_are_those_of_the_pages():
    import portfolio_book as book
    import watch_lists
    import watchlist_view
    text = (ROOT / "fast_site/lists.js").read_text(encoding="utf-8")
    assert f"books: {book.MOST_BOOKS}, lots: {book.MOST_LOTS}, sales: {book.MOST_SALES}, watched: {watchlist_view.MOST}, named: {watch_lists.MOST}," in text
    assert f'FIRST_NAME = "{book.FIRST_NAME}", MOST_NAME = {book.MOST_BOOK_NAME}' in text


@pytest.fixture(scope="module")
def address(tmp_path_factory):
    folder = tmp_path_factory.mktemp("cloudflare")
    built = os.environ.get("BUILT_SITE") or folder / "site"
    if "BUILT_SITE" not in os.environ:
        subprocess.run([sys.executable, ROOT / "fast_site/build.py", "--out", built, "--stocks", "NKE,KO,AAPL", "--pages", "portfolio,watchlist,screener", "--host", "cloudflare", "--accounts"], check=True, capture_output=True)
    settings = config()
    del settings["routes"]
    settings |= {"main": str(HERE / "auth0_worker.mjs"), "vars": {"AUTH0_DOMAIN": "auth0.test", "AUTH0_CLIENT_ID": "id", "AUTH0_CLIENT_SECRET": "s", "AUTH0_DELETE_CLIENT_ID": "d", "AUTH0_DELETE_CLIENT_SECRET": "s", "LIVE_FILES": "http://127.0.0.1:9/", "EMAIL": "-", "JOIN_OPEN_TO": "members", "POSTAL_ADDRESS": "1 Test Street", "ADMIN_EMAILS": "Boss@example.com, second@example.com", "VISITORS_KEY": hashlib.sha256(b"test-key").hexdigest(), "BACKUP_KEY": hashlib.sha256(b"copy-key").hexdigest(), "COPIES_SINCE": "2027-02-01", "BUILD": json.dumps({"at": 1799443800000, "made": 3, "missing": ["ALTB"]})}}
    settings["r2_buckets"] = [{"binding": "BACKUPS", "bucket_name": "test-backups"}, {"binding": "FILES", "bucket_name": "test-files"}]
    settings["assets"]["directory"] = str(built)
    settings["assets"]["run_worker_first"].append("/test/*")
    (folder / "wrangler.json").write_text(json.dumps(settings))
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    with open(folder / "log.txt", "w") as log:
        server = subprocess.Popen([WRANGLER, "dev", "--config", folder / "wrangler.json", "--port", str(port), "--persist-to", folder / "kept"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, env={**os.environ, "WRANGLER_SEND_METRICS": "false"}, start_new_session=True)
    site = f"http://localhost:{port}"
    for _ in range(60):
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"{site}/test/deleted", timeout=2)
            break
        except OSError:
            time.sleep(.5)
    else:
        raise RuntimeError((folder / "log.txt").read_text()[-3000:])
    yield site
    os.killpg(server.pid, 15)


NKE, KO = ["NKE", 10], ["KO", 3]


@in_browsers
@pytest.mark.parametrize("case, expected", [
    ("anotherBrowser", {"portfolio": [NKE, ["KO", 5]], "watchlist": ["AAPL"], "named": {"lists": [{"name": "Growth", "stocks": ["AAPL"]}]}}),
    ("madeWhileSignedIn", {"seen": [["KO", 7]], "watchlist": ["NKE"]}),
    ("bothHadOne", {"names": ["My Portfolio", "My Portfolio 2"], "lots": [NKE, [*KO, 1]], "said": 1, "watchlist": ["AAPL", "KO", "NKE"], "alsoInTheFirst": [NKE, [*KO, 1]]}),
    ("twoPeople", {"after": [], "bob": {}, "ann": [NKE]}),
    ("nobodySignedOut", {"bob": [{}, None], "ann": [NKE, ["KO", 1]]}),
    ("deleted", {"atAuth0": True, "stale": 401, "out": True, "again": {}}),
    ("everywhere", {"left": [None, None, [{"name": "Mine"}], 0], "again": [NKE]}),
    ("password", {"signedOut": 401, "others": [0, 400], "wrong": [403, 403], "sent": [{"client_id": "id", "email": "eve@example.com", "connection": "Username-Password-Authentication"}]}),
    ("joined", {
        "asked": {"portfolios": 1, "watched": 1}, "names": ["My Portfolio", "My Portfolio 2"], "lots": [NKE, [*KO, 1]], "watchlist": ["AAPL", "KO"], "others": [401, 401], "byEmail": 2, "way": "email",
        "separated": [[KO], ["AAPL"]], "main": 2, "wrong": []}),
    ("joinedForLong", {"same": [NKE, [*KO, 1]], "again": [NKE, [*KO, 1]]}),
    ("joinedAndDeleted", {"both": [True, True], "left": [{}, {}]}),
    ("notJoined", {
        "address": "address", "confirm": "confirm", "confirmHere": "confirm", "old": "stopped", "oldHere": "stopped", "other": "other", "same": "same", "late": "late", "signedOut": "/account", "trying": [{"open": False}, {"open": True}],
        "press": [403, 403, 403, 403], "full": {"over": "63 stocks on your Watchlists, and 50 fit"}, "press_full": 409, "still": 33}),
    ("joinedAdmin", {"google": 200, "email": 404, "blocked": 403, "apart": 200, "watched": [[["STEL:customer"], True], [["STEL:customer"], False]]}),
    ("page", {"copy": "bullarrow-lists-DAY.csv", "again": "KO-ratios.xlsx", "left": ["Left in " + time.strftime("%B", time.gmtime()), "4 of 5", "5 more on " + time.strftime("%B 1", time.gmtime(time.time() + 86400 * (32 - time.gmtime().tm_mday)))], "view": "/account?view=security", "hidden": True, "open": "all", "now": True, "gone": None, "back": [{"name": "Mine"}], "kept": [], "cookies": [], "lots": [NKE, ["KO", 2, 1]], "wrong": []}),
    ("offline", {"account": {"watchlist": ["KO"]}}),
    ("guarded", {"signedOut": 401, "elsewhere": 403, "wrong": [400] * 5, "twice": [200, 409], "account": {"watchlist": ["KO"]}}),
    ("emails", {"others": 0, "seen": [1, True, True]}),
    ("downloads", {
        "others": ["/account", 0, 401], "first": ["NKE-income-statement-years.xlsx", "Downloaded. You can download 4 more tables this month."],
        "again": ["NKE-income-statement-years.xlsx", "Downloaded. You can download 4 more tables this month."], "quarters": ["NKE-income-statement-quarters.xlsx", "Downloaded. You can download 3 more tables this month."],
        "more": [[200, "2"], [200, "1"], [200, "0"], [429, None], [200, "0"]], "wrong": [404, 404, 404, 403, 403]}),
    ("ownFiles", {"seen": [[401, None], [200, 4], [200, 3], [200, 3], [200, 2], [200, 1], [200, 0], [429, None], [200, 0]], "rows": 1}),
    ("withoutAnAccount", {"asked": [], "kept": [NKE]}),
])
def test_lists_follow_the_account(address, case, expected):
    done = subprocess.run(["node", HERE / "account_lists.mjs", address, case], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == expected
