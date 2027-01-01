"""The admins' page: who gets in, what it shows and changes, and what it writes down.

Most of it needs wrangler and Playwright, as test_account_lists.py does, whose first lines say how to start them.
"""

import datetime
import json
import re
import shutil
import subprocess
import sys

import pytest
from test_account_lists import HERE, MODULES, ROOT, address, in_browsers, os  # noqa: F401

import privacy_view

ADMIN = (ROOT / "fast_site/admin.js").read_text(encoding="utf-8")


def test_the_privacy_page_names_the_day_when_lists_can_be_opened_and_says_so_before():
    day = datetime.date.fromisoformat(re.search(r'LISTS_SINCE = "([\d-]+)"', ADMIN)[1])
    assert privacy_view.ADMINS_SINCE == f"{day:%B} {day.day}, {day.year}"
    assert datetime.datetime.strptime(privacy_view.UPDATED, "%B %d, %Y").date() < day


def test_no_address_of_an_admin_is_in_the_code():
    """The repository is public. They are in the secret ADMIN_EMAILS."""
    for name in ("admin.js", "admin_page.js", "admin_store.js", "sign_in.js", "wrangler.jsonc"):
        assert not re.search(r"[\w.]+@gmail\.com", (ROOT / "fast_site" / name).read_text(encoding="utf-8"))


def test_opened_pages_and_posts_count_from_the_day_that_the_privacy_page_names():
    day = datetime.date.fromisoformat(re.search(r'COUNTS_SINCE = "([\d-]+)"', (ROOT / "fast_site/desk.js").read_text(encoding="utf-8"))[1])
    assert privacy_view.PAGES_SINCE == f"{day:%B} {day.day}, {day.year}"
    assert f'MORE = "{day:%Y%m%d}"' in (ROOT / "fast_site/visitors.js").read_text(encoding="utf-8")
    assert datetime.datetime.strptime(privacy_view.UPDATED, "%B %d, %Y").date() < day


def test_the_overview_learns_which_stock_pages_are_missing(tmp_path):
    for folder, stocks, there in ((tmp_path, ["KO", "BRK-B", "NKE"], ["KO", "BRK-B"]), (tmp_path / "in", ["M&M.NS"], [])):
        (folder / "stock").mkdir(parents=True)
        (folder / "live.json").write_text(json.dumps({"built": 1_800_000_000, "stocks": stocks}))
        for name in there:
            (folder / "stock" / f"{name}.html").touch()
    done = subprocess.run([sys.executable, ROOT / "fast_site/left_out.py", tmp_path], capture_output=True, text=True, check=True)
    assert json.loads(done.stdout) == {"at": 1_800_000_000_000, "made": 2, "missing": ["M&M.NS", "NKE"]}


NODE = """
import { registerHooks } from "node:module"; // only Cloudflare has the module that the stores start from
registerHooks({ resolve: (name, about, next) => (name === "cloudflare:workers" ? { url: "data:text/javascript,export class DurableObject {}", shortCircuit: true } : next(name, about)) });
"""
RECORDS = NODE + """
const { recordsOf, shouldBe } = await import("%s");
const names = [["estimate-record", ["12-30", "01-01", "01-02", "01-03"]], ["option-record", ["12-30", "12-31"]], ["risk-record", ["12-31"]]].flatMap(([name, days]) => days.map((day) => `${name}/days/${day > "06" ? 2026 : 2027}-${day}/manifest.json`));
const found = recordsOf([...names, "estimate-record/days/2026-12-31/facts.csv"], Date.parse("2027-01-05T03:00:00Z")), of = (name) => found.records.find((one) => one.name === name).days.slice(-7).map((one) => one[0]).join("");
console.log(JSON.stringify([found.days.slice(-1)[0], of("Estimates and Warnings"), of("Unusual Options"), of("Risk Monitor"), of("Company Facts"),
    ...["2027-01-05T23:00", "2027-01-06T03:00", "2027-01-04T10:00", "2027-01-03T12:00"].map((time) => new Date(shouldBe(Date.parse(`${time}Z`))).toISOString().slice(0, 16))]));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_a_day_is_missing_only_if_something_was_due():
    done = subprocess.run(["node", "--input-type=module", "-e", RECORDS % (ROOT / "fast_site/desk.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    # Thursday saved nothing of the estimates. January 1 and the weekend had no trading, and today, still Monday in Chicago, can come
    assert json.loads(done.stdout) == ["2027-01-04", "bsmsssn", "bssnnnn", "bbsnnnn", "bbbbbbb", "2027-01-04T22:45", "2027-01-05T22:45", "2027-01-01T22:45", "2027-01-01T22:45"]


SEARCH = NODE + """
const { searchOf } = await import("%s");
console.log(JSON.stringify([searchOf("ann"), searchOf("  Jo  Li@x.com "), searchOf('") OR email:*'), searchOf("  ")]));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_a_search_is_only_ever_words():
    done = subprocess.run(["node", "--input-type=module", "-e", SEARCH % (ROOT / "fast_site/admin.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == [
        "(email:*ann* OR name:*ann*)", r"(email:Jo* OR name:Jo*) AND (email:*Li\@x\.com* OR name:*Li\@x\.com*)", "(email:OR* OR name:OR*) AND (email:*email* OR name:*email*)", ""]


@in_browsers
@pytest.mark.parametrize("case, expected", [
    ("nobodyElse", {
        **dict.fromkeys(("member", "password", "notVerified", "notSaid", "almost", "without"), "404"),
        "signedOut": "302 /sign-in/google?back=/admin 404 404 404 404 404 404 302 404 404 404 404 404", "admin": [200, True, 200], "elsewhere": [403, 403], "headers": ["no-store", "noindex", True]}),
    ("control", {
        "saved": [200, 200], "seen": [1, "ann.control@example.com", "Google", 3, '["KO"]', "203.0.113.7", None], "changed": [200, 409, 400], "theirs": {"rev": 2, "text": '["KO","NKE"]'},
        "signOut": [200, 401], "again": 200, "block": [200, 401, 401, 401, 1], "unblock": [200, None, 200, '["KO","NKE"]'], "admins": [403, 403], "wrong": [400] * 5, "deleted": [200, 401, 404, 404],
        "log": ["open", "save watchlist", "save watchlist?", "sign-out", "block", "unblock", "delete", "open?"], "private": True}),
    ("notYet", {"lists": None, "since": "2027-01-07", "own": None, "save": 403, "block": 200}),
    ("noRights", [502, True, 200]),
    ("history", {"signedOut": [302, *[404] * 5], "member": [404] * 6, "nothingYet": [503] * 3, "admin": [200, 404, 200, 200, 200, 200, 404, 404, 404], "named": {"77/1": ["sold", "Soap"]},
        "start": ["Test Company Has Sold More Every Year", 1, 0], "latest": "Test Company TST. Quarter to Dec 2026 Sales $3.0B +50% was $2.0B, first reported $2.5B Profit −$100M now a loss was $200M Loses 3.3% of sales Changed 1 older figure 2025 sales: $9.0B, now $8.0B",
        "none": "Your stocks will show up here", "own": ["T Test Company TST Sales rose to $4.0B in 2023", "Not here, as they don't report to the SEC as a company: SPY."], "at": "?company=TST", "title": "Test Company", "file": "TST Financial History.xlsx", "wrong": []}),
    ("data", {"signedOut": [302, 404, 404, 404], "member": [404] * 4, "admin": [302, 404, 200, 200], "programs": [404, 404], "says": "Insiders sold nothing and bought $50 in 1 trade of the six months to Dec\u00a023,\u00a02026.",
        "at": "/admin/history?view=connect&question=insider_trades&company=TST", "code": 1, "below": [["Insiders"], "Insiders sold nothing and bought $50 in 1 trade of the six months to Dec\u00a023,\u00a02026.", 0], "wrong": []}),
    ("page", {
        "at": "/admin", "total": True, "rows": 50, "blocked": True, "wide": [0, 0, 0], "title": "Accounts: BullArrow",
        "lots": {"lots": [{"ticker": "NKE", "shares": 12.5, "cost": 71.5, "date": "2025-03-14"}, {"ticker": "AAPL", "shares": 4, "cost": 189.2, "date": "2024-06-03", "in": 1}],
                 "sales": [{"ticker": "DIS", "shares": 20, "cost": 112.09, "date": "2025-02-06", "soldFor": 101.66, "soldOn": "2026-03-09"}], "names": ["My Portfolio", "Retirement"]},
        "emptied": None, "careful": True, "wrong": []}),
    ("posts", {
        "states": {"first": "waiting", "second": "waiting", "held": "hold"}, "private": [404, "/"], "decided": [200, 409, 404, 400, 400, 200], "approved": "approved", "newer": "waiting", "posted": [200, 200],
        "public": [200, True, False, "/stock/KO?from=x.first#debt", "/", 404], "part": [206, "234", "bytes 2-4/7"], "file": ['attachment; filename="card.txt"', 404, 404], "link": ["/stock/KO#debt", ["at./stock/KO", "from.x.first"]], "visit": [204, 204, 204],
        "wrong": [400, 409, 200, 400], "results": [{"x.first": [1, 1]}, 1200, ["Instagram", "X", "YouTube"]], "opened": [["at./stock/KO", 1]], "agent": ["approved", 404],
        "log": ["marketing network", "marketing numbers", "marketing post"]}),
    ("insights", {
        **{menu: [200, many, [["Company Financial History", "/admin/history"], ["Takeover Odds", "/admin/takeovers"]], 0] for menu, many in (("admin", 11), ("phone", 17))}, "member": [404, 9, [], 0], "signedOut": 404,
        "circle": ["Z", ["Your Account", "My Stocks", "Sign Out"]], "left": 0}),
    ("odds", {
        "signedOut": [302, "/sign-in/google?back=/admin/takeovers"], "noFile": 503,
        "past": ["94 of 100 Takeovers Finish. Half Take Under 4 Months", ["Gone", "Newer", "Lost", "Done <b>Co</b>"],
                 ["5At Signing10 of 2003 open today", "93 Months9 of 1001 open today", "166 Months8 of 500 open today", "209 Months6 of 300 open today", "501 Year5 of 101 open today"], "4 takeoversPress one for its story"],
        # With the dividend of $1, the share is worth 13 instead of 16 dollars. The offer fell from $20 to $19 on the way
        "story": ["A court blocked it.", ["Jan 1, 2022", "Mar 1, 2023, after 424 days", "$20.00 in cash", "+25%", "$12.00 ($16.00 before the offer)", "−19%, an S&P 500 fund +10%"],
                  ["https://www.sec.gov/Archives/edgar/data/1/2/offer.htm", "https://www.sec.gov/Archives/edgar/data/1/2/end.htm"], ["Offer $19.00", "$20.00"]],
        "long": [["Gone", "Lost"], "2 of 4, 3 months or longerClear"], "none": 1, "sorted": ["Newer", "Gone", "Done <b>Co</b>", "Lost"], "winner": ["Lost"],
        "now": ["5 Offers Are Open. Old <b>Co</b> Has the Widest Gap, 43%", "Open for over a year: Old <b>Co</b>. In the past, 50 of 100 such offers failed. Prices of Jan 7, 2027.",
                [["Old <b>Co</b>", "13 months", "+42.9%", "Past: 50 of 100 failed"], ["Cash Co", "20 days", "+42.9%", "Past: 5 of 100 failedMarket: 60 of 100"], ["Small", "20 days", "+42.9%", "Past: 5 of 100 failed"],
                 ["Near", "3 months", "+0.5%", "Past: 9 of 100 failedMarket: 1 of 100"], ["Over", "20 days", "−4.8%", "Past: 5 of 100 failed"]]],
        "next": ["Vote, Feb 3, 2027. Why so far. ", ["$14.00, Jan 7, 2027", "$20.00 at that day's prices, paid in shares", "$10.00. Today's is 40% higher", "Can't be read, as it is paid in shares"]],
        "found": ["Near"], "oldest": "Old <b>Co</b>", "stays": False,
        "wide": 0, "errors": []}),
    ("frame", {
        "computer": [[path, True, False, [0, []]] for path in ("takeovers", "check-up", "fund-reports", "history")] + [True],
        "phone": [[path, True, True, [0, []]] for path in ("takeovers", "check-up", "fund-reports", "history")] + [True], "alone": [404, 404], "errors": []}),
    ("tabs", {"wrong": [], "closed": 0, "wide": [0] * 8, "needs": ["1 stock page is missing", "1 record misses a day", "2 posts wait for your yes"], "missing": ["Jan 6: missing"]}),
])
def test_only_admins_look_after_accounts(address, case, expected):
    done = subprocess.run(["node", HERE / "admin.mjs", address, case, *filter(None, [os.environ.get("PICTURES")])], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == expected


@in_browsers
def test_the_check_up_of_funds_is_only_for_admins(address, tmp_path):
    import build_fund_check
    build_fund_check.save(json.loads((ROOT / "data/fund_reports.json").read_text(encoding="utf-8")), path=tmp_path / "check-up.bin")
    done = subprocess.run(["node", HERE / "admin.mjs", address, "checkUp", tmp_path / "check-up.bin"], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    found = json.loads(done.stdout)
    assert found.pop("known") == [["AGTHX", "QQQ", "VOO"], ["KO"], ["ZZZZ", "constructor"], {"RGAFX": "AGTHX"}]
    assert re.fullmatch(r"\d+% of Your Money Is Really in \w+", found.pop("example"))
    assert found == {"signedOut": [302, "/sign-in/google?back=/admin/check-up"], "noFile": 503, "wrong": [400, 400, 404], "typed": [6, True], "tabs": ["own where", "cost past", "same", "fall", "try"], "tried": [5, 6, ["Yearly Cost", "$74", "$40", "−$34"]], "saved": ["My Portfolio", "Retirement", "All Together", "Example", "Type Your Own"], "errors": []}


@in_browsers
def test_everybody_reads_the_reports_on_funds_and_only_admins_the_grades(address, tmp_path):
    import build_fund_grades
    from test_fund_grades import sample, sample_holdings
    head, funds = sample()
    (tmp_path / "grades.bin").write_bytes(build_fund_grades.pack(head, funds))
    (tmp_path / "holdings.bin").write_bytes(build_fund_grades.pack(*sample_holdings(funds)))
    done = subprocess.run(["node", HERE / "admin.mjs", address, "fundReports", tmp_path / "grades.bin"], capture_output=True, text=True, timeout=150, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == {
        "signedOut": [302, "/sign-in/google?back=/admin/fund-reports"], "other": 404, "noFile": 503, "found": ["Fidelity Contrafund", "A", 25, True, "VOO", [["VOO", True]]], "wrong": [404, 404, 404], "all": 3, "every": 4, "withE": ["Test Young and Dear Small Company Health Care Fund With a Long Name"],
        "report": ["Fidelity Contrafund", "A", ["Is it good?", "What does it own?", "What does it cost?", "Is there a cheaper one much like it?"], 21, "?fund=FCNTX", 7, 5, 3, 5], "compared": ["FCNTX Grew More Over Ten Years, VOO Costs Less", "?compare=FCNTX,VOO", 2, "Add a Fund to Hold Against FCNTX"], "young": [0, "Not for everybody. “Shares are available only to certain other funds.”", ["We Have No List of Its Holdings"]], "errors": [],
        "open": [404, 404, [200, ""], "Fund reports: fees, holdings and returns of 2,700 US stock funds", ["Is Your Fund Worth Its Fee?"], True, 0, ["Fidelity Contrafund"], ["How has it done?", "What does it own?", "What does it cost?", "Is there a cheaper one much like it?"],
                 ["Summary", "Holdings", "Cost", "Record"], True, [], ["", "", "", ""], [True, False, False, False, False], "/fund-reports?fund=FCNTX"]}


def test_the_rules_of_an_admin_page_stay_inside_it():
    code = f'import {{ inside }} from "{(ROOT / "fast_site/admin_frame.js").as_uri()}"; console.log(inside(":root{{a:b}}:root[data-look=dark]{{a:c}}*{{x:y}}body{{q:r}}main>p,h1:is(.a,.b){{z:1}}@media(max-width:9px){{.a,li{{b:c}}}}@font-face{{f:g}}"))'
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
    own = "#admin-page"
    assert done.stdout.strip() == f"{own}{{a:b}}:root[data-look=dark] {own}{{a:c}}{own} *{{x:y}}{own}{{q:r}}{own}>p,{own} h1:is(.a,.b){{z:1}}@media(max-width:9px){{{own} .a,{own} li{{b:c}}}}@font-face{{f:g}}"
