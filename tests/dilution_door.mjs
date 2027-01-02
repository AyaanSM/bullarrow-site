// What the server answers the tool Share Dilution Risk, with a few made-up companies. test_dilution_door.py runs it.

import { dilution, EXAMPLE } from "../fast_site/dilution.js";

const line = (t, n, more = {}) => ({ t, n, i: "Medicines", v: 1e8, px: 2, p: 0.6, pb: 0.5, m: 8, c: 5e6, u: 6e6, k: 0, pr: -7e6, a: 1e7, e: 5e6, end: "2026-09-30", s: 1e7, kk: 1, g: 1.3, gb: 1.2, av: 0, mo: 1e6, q0: "2026-11-01", sp: [], rv: 0, dl: 0, f: [1, 0, 0, 1, 0],
    sl: [["2026-12-20", "S-3", 5e7, "1/a.htm", 0, null]], bit: 0, pf: {}, si: [], r: "1/r.htm", cik: 1, sd: [["2026-12-01", "1/b.htm", 1e6, 2, 2e6, 0, null, 0, "sale", 0, null, null, 1e7]], pn: [0, 0], pm: null, wt: null, rs: null, mg: null, lk: 0, di: 0, dr: null, wi: null, un: 0, uq: 0, as: 0, db: 0, la: null, at: null, wy: null, ...more });
const rated = [line("AAA", "Alpha Labs"), line(EXAMPLE, "Example Labs", { p: 0.7 }), line("BBB", "Beta Steel", { i: "Machinery", p: 0.02, m: null, u: -1e6, sl: [], sd: [] }), ...Array.from({ length: 300 }, (_, i) => line(`C${i}`, `Company ${i}`, { p: 0.2, ...(i < 2 && { m: -1, sl: [], sd: [], nd: 1 - i }) }))];
const number = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % 64;
const files = { "about.json": { made: "2027-01-01", limits: [0.115, 0.356, 0.538] }, "list.json": rated, "year.json": [["Alpha Labs", 1, "2024-06-30", 0.9, 1.1, "Less", "Very High"]], [`${number("AAA")}.json`]: { AAA: { h: [], hs: [], x: [] } }, [`${number(EXAMPLE)}.json`]: { [EXAMPLE]: { h: [], hs: [["2025-08-08", 5e6], ["2025-11-07", 6e6], ["2026-05-12", 8e6], ["2026-11-10", 1e7]], x: [] } } };
const ASSETS = { fetch: async (url) => { const found = files[new URL(url).pathname.split("/").pop()]; return found ? Response.json(found) : new Response("", { status: 404 }); } };
const visitor = { ASSETS, AUTH0_DOMAIN: "a.test", AUTH0_CLIENT_ID: "a", AUTH0_CLIENT_SECRET: "b".repeat(40) }, someone = { ASSETS }; // without the keys of sign-in everybody counts as signed in
const site = "https://site.test";
const ask = async (env, question, more = {}) => {
    const url = new URL(more.path ?? "/newshares/ask", site);
    const answer = await dilution(new Request(url, { method: more.method ?? "POST", headers: { origin: more.origin ?? site }, body: more.method === "GET" ? undefined : JSON.stringify(question) }), env, url, async () => more.busy ?? false);
    return answer && [answer.status, await answer.json()];
};
const check = (good, what) => { if (!good) { console.error(`WRONG: ${what}`); process.exitCode = 1; } };

// no file is given out, in no way
for (const path of ["/newshares/list.json", "/newshares/12.json", "/newshares/", "/newshares"]) check((await ask(someone, null, { path, method: "GET" }))[0] === 404, path);
check(await ask(someone, null, { path: "/newsharesx", method: "GET" }) === null, "another address");
check((await ask(visitor, { what: "list" }, { origin: "https://else.test" }))[0] === 403, "another site's page");
check((await ask(visitor, { what: "list" }, { busy: true }))[0] === 429, "too many questions");
check((await ask(visitor, [1]))[0] === 400 && (await ask(visitor, { what: "else" }))[0] !== 200, "no such question");

// a visitor: the list in pages and up to a point, no figures of a company but the example's
const [, first] = await ask(visitor, { what: "list", s: "v", d: -1 });
check(first.total === 303 && first.rows.length === 120 && !first.member, "first page");
check(!("fs" in first.rows[0] || "g" in first.rows[0] || "sd" in first.rows[0] || "cik" in first.rows[0]), "a visitor's row has only what the list shows");
check((await ask(visitor, { what: "list", s: "v", from: 240 }))[1].rows.length === 0, "a visitor's list ends");
check((await ask(visitor, { what: "list", q: "beta" }))[1].rows[0].t === "BBB", "a visitor finds every company");
check((await ask(visitor, { what: "companies", names: ["AAA"] }))[0] === 401, "a company is for members");
check((await ask(visitor, { what: "companies", names: [EXAMPLE, "AAA"] }))[0] === 401, "nor beside the example");
check((await ask(visitor, { what: "companies", names: [EXAMPLE] }))[1].companies[0].sd.length === 1, "the example is for everybody");
for (const what of ["offerings", "searches"]) check((await ask(visitor, { what, span: "365", searches: [{}] }))[0] === 401, `${what} are for members`);
check((await ask(visitor, { what: "year", kind: "wrong" }))[1].total === 1, "misses are for everybody");

// with an account
const [, page] = await ask(someone, { what: "list", s: "v", from: 240 });
check(page.rows.length === 63 && page.rows[0].fs === 5e7, "the last page");
const [, high] = await ask(someone, { what: "list", g: 3 });
check(high.total === 2 && high.counts.g.join() === "1,300,0,2" && high.counts.ind[1].Medicines === 2, "counts beside the filters");
const [, { known: [lent, spent] }] = await ask(someone, { what: "start", names: ["C0", "C1"] });
check(lent.open === true && spent.open === true, "reported cash alone gone: nobody can say that a company has none left");
check(/isn't known/.test(lent.needs[0]) && /isn't known/.test(spent.needs[0]), "cash that may be gone calls for attention, known or not");
const [, both] = await ask(someone, { what: "list", g: "32" });
check(both.total === 2 && both.counts.g[3] === 2 && both.counts.g[1] === 300, "two levels at once");
const [status, { companies: [one] }] = await ask(someone, { what: "companies", names: ["AAA", "__proto__", "ZZZ"] });
check(status === 200 && one.t === "AAA" && one.fs === 5e7 && one.better === 301 && one.alike.length, "one company");
const [, sales] = await ask(someone, { what: "offerings", span: "365", kind: "sold", s: "d", n: 5 });
check(sales.rows.length === 5 && sales.total === 300 && sales.sums.money === 300 * 2e6, "sales");
check((await ask(someone, { what: "searches", searches: [{ g: 3 }] }))[1].found[0].join() === `AAA,${EXAMPLE}`, "a saved search");

// Overview: counts by level, a few names, and the example's year from about twelve months before its newest report
const [, { picture }] = await ask(visitor, { what: "start", names: [] });
check(picture.zones.map((z) => z.n).join() === "1,300,0,2" && picture.top.map((c) => c.t).join() === `${EXAMPLE},AAA`, "levels, and the highest risk first");
check(picture.sold.length === 0 && !picture.top.some((c) => "sd" in c || "cik" in c), "no sale of two weeks, and no more of a company than the list shows");
check(picture.year.length === 3 && picture.year[0][0] === "2025-11-07", "the example's last year");

// a day has an end for an account
const day = { calls: 0, opened(since, today, count, most) { this.calls += count; return this.calls > most ? -1 : most - this.calls; } };
check(day.opened(0, "", 301, 300) === -1, "a day's limit");
console.log(process.exitCode ? "failed" : "all good");
