"""The number of accounts that were opened on a day (new_accounts.js)."""

import shutil
import subprocess

import pytest
from test_account_lists import ROOT

DOOR = """
import { registerHooks } from "node:module"; // only Cloudflare has the module that the stores start from
registerHooks({ resolve: (name, about, next) => (name === "cloudflare:workers" ? { url: "data:text/javascript,export class DurableObject {}", shortCircuit: true } : next(name, about)) });
const { newAccounts } = await import("%s");
const check = (is, want, what) => { if (JSON.stringify(is) !== JSON.stringify(want)) { console.error(what, JSON.stringify(is), JSON.stringify(want)); process.exit(1); } };
const key = Buffer.from(await crypto.subtle.digest("SHA-256", new TextEncoder().encode("right"))).toString("hex");
const env = { NEW_ACCOUNTS_KEY: key, AUTH0_DOMAIN: "test.auth0.com", AUTH0_DELETE_CLIENT_ID: "id", AUTH0_DELETE_CLIENT_SECRET: "secret" };
let times = [], total = null, status = 200;
const asked = [];
globalThis.fetch = async (address) => {
    const url = new URL(address);
    if (url.pathname === "/oauth/token") return Response.json({ access_token: "pass", expires_in: 86400 });
    asked.push(url.searchParams);
    const at = Number(url.searchParams.get("page")) * 100;
    return Response.json({ total: total ?? times.length, users: times.slice(at, at + 100).map((created_at) => ({ created_at })) }, { status });
};
const ask = async (path, { key = "right", method = "GET" } = {}) => {
    const answer = await newAccounts(new Request(`https://bullarrow.com${path}`, { method, headers: key ? { authorization: `Bearer ${key}` } : {} }), env, new URL(path, "https://bullarrow.com"));
    return answer && [answer.status, await answer.text()];
};
check(await ask("/new-accounts-page"), null, "another page");
for (const other of [{ key: null }, { key: "wrong" }, { method: "POST" }]) check(await ask("/new-accounts?day=2027-01-01", other), [404, "Not found"], "closed");
for (const day of ["", "2027-02-30", "2027-1-1", "* TO *"]) check((await ask(`/new-accounts?day=${encodeURIComponent(day)}`))[0], 400, `not a day: ${day}`);
check(asked.length, 0, "Auth0 isn't asked for any of these");
check(await ask("/new-accounts?day=2027-01-01"), [200, '{"day":"2027-01-01","new":0}'], "nobody");
times = ["2027-01-01T05:59:59.999Z", "2027-01-01T06:00:00.000Z", "2027-01-02T05:59:59.999Z", "2027-01-02T06:00:00.000Z"];
check(await ask("/new-accounts?day=2027-01-01"), [200, '{"day":"2027-01-01","new":2}'], "from midnight to midnight in Chicago");
check([...new Set(asked.map((one) => one.get("fields") + one.get("include_fields")))], ["created_attrue"], "only times are asked for");
check(asked.at(-1).get("q"), "created_at:[2027-01-01 TO 2027-01-03]", "the days around it");
times = ["2027-07-02T04:59:00.000Z", "2027-07-02T05:00:00.000Z"];
check(await ask("/new-accounts?day=2027-07-01"), [200, '{"day":"2027-07-01","new":1}'], "summer time");
times = Array(250).fill("2027-01-01T18:00:00.000Z");
check(await ask("/new-accounts?day=2027-01-01"), [200, '{"day":"2027-01-01","new":250}'], "more than one page");
console.error = () => {};
total = 1001;
check((await ask("/new-accounts?day=2027-01-01"))[0], 502, "no number that is too low");
[total, status] = [null, 403];
check((await ask("/new-accounts?day=2027-01-01"))[0], 502, "Auth0 refuses");
process.stdout.write("done");
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_it_gives_one_number_and_only_for_the_key(tmp_path):
    script = tmp_path / "check.mjs"
    script.write_text(DOOR % (ROOT / "fast_site/new_accounts.js").as_uri(), encoding="utf-8")
    done = subprocess.run(["node", script], capture_output=True, text=True, timeout=30)
    assert (done.returncode, done.stdout) == (0, "done"), done.stderr
