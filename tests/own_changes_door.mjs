// What the server answers Portfolio and Watchlist about a person's own stocks, with made-up companies. test_own_changes_door.py runs it.

import { ownChanges } from "../fast_site/own_changes.js";

const number = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % 64;
const files = { "about.json": { made: "2027-01-02", since: "2026-10-02", examples: ["AAPL"] } };
for (const name of ["AAA", "AAPL", "BRK-B", "BB", "CC", "DD", "EE", "FF", "GG"]) (files[`${number(name)}.json`] ??= {})[name] = { s: "B", e: [name] };
const ASSETS = { fetch: async (url) => { const name = new URL(url).pathname.split("/").pop(); return /^\d+\.json$/.test(name) || files[name] ? Response.json(files[name] ?? {}) : new Response("", { status: 404 }); } };
const visitor = { ASSETS, AUTH0_DOMAIN: "a.test", AUTH0_CLIENT_ID: "a", AUTH0_CLIENT_SECRET: "b".repeat(40) }, someone = { ASSETS }; // without the keys of sign-in everybody counts as signed in
const site = "https://site.test";
const ask = async (env, question, more = {}) => {
    const url = new URL(more.path ?? "/ownchanges/ask", site);
    const answer = await ownChanges(new Request(url, { method: more.method ?? "POST", headers: { origin: more.origin ?? site }, body: more.method === "GET" ? undefined : JSON.stringify(question) }), env, url, async () => more.busy ?? false, async () => more.out ?? false);
    return answer && [answer.status, await answer.json()];
};
const check = (good, what) => { if (!good) { console.error(`WRONG: ${what}`); process.exitCode = 1; } };

for (const path of ["/ownchanges/12.json", "/ownchanges/about.json", "/ownchanges/", "/ownchanges"]) check((await ask(someone, null, { path, method: "GET" }))[0] === 404, path);
check(await ask(someone, null, { path: "/ownchangesx", method: "GET" }) === null, "another address");
check((await ask(someone, { names: ["AAA"] }, { origin: "https://else.test" }))[0] === 403, "another site's page");
check((await ask(someone, { names: ["AAA"] }, { busy: true }))[0] === 429, "too many questions");
check((await ask(someone, { names: "AAA" }))[0] === 400 && (await ask(someone, [1]))[0] === 400, "no question");
const few = (await ask(visitor, { names: ["AAPL", "AAA", "BB", "CC", "DD", "EE", "FF", "GG"] }))[1];
check(Object.keys(few.stocks).sort().join() === "AAA,AAPL,BB,CC,DD,EE" && few.more === 2, "five at once and the examples without an account");
check((await ask(visitor, { names: ["AAA"] }, { out: true }))[0] === 429, "too many without an account");
check((await ask(visitor, { names: ["AAPL"] }, { out: true }))[1].stocks.AAPL.e[0] === "AAPL", "the example is for everybody");
const [status, { stocks }] = await ask(someone, { names: ["AAA", "BRK-B", "ZZZ", "__proto__", "../x", 7] });
check(status === 200 && Object.keys(stocks).join() === "AAA,BRK-B", "only what was asked for and is known");
console.log(process.exitCode ? "failed" : "all good");
