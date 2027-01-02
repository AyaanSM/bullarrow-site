// What the server answers the Portfolio about a person's own stocks, with made-up companies. test_own_risks_door.py runs it.

import { ownRisks } from "../fast_site/own_risks.js";

const number = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % 64;
const files = { "about.json": { made: "2027-01-02", examples: ["AAPL"] } };
for (const name of ["AAA", "AAPL", "BRK-B"]) (files[`${number(name)}.json`] ??= {})[name] = { s: ["n", name] };
const ASSETS = { fetch: async (url) => { const name = new URL(url).pathname.split("/").pop(); return /^\d+\.json$/.test(name) || files[name] ? Response.json(files[name] ?? {}) : new Response("", { status: 404 }); } };
const visitor = { ASSETS, AUTH0_DOMAIN: "a.test", AUTH0_CLIENT_ID: "a", AUTH0_CLIENT_SECRET: "b".repeat(40) }, someone = { ASSETS }; // without the keys of sign-in everybody counts as signed in
const site = "https://site.test";
const ask = async (env, question, more = {}) => {
    const url = new URL(more.path ?? "/ownrisks/ask", site);
    const answer = await ownRisks(new Request(url, { method: more.method ?? "POST", headers: { origin: more.origin ?? site }, body: more.method === "GET" ? undefined : JSON.stringify(question) }), env, url, async () => more.busy ?? false);
    return answer && [answer.status, await answer.json()];
};
const check = (good, what) => { if (!good) { console.error(`WRONG: ${what}`); process.exitCode = 1; } };

for (const path of ["/ownrisks/12.json", "/ownrisks/about.json", "/ownrisks/", "/ownrisks"]) check((await ask(someone, null, { path, method: "GET" }))[0] === 404, path);
check(await ask(someone, null, { path: "/ownrisksx", method: "GET" }) === null, "another address");
check((await ask(someone, { names: ["AAA"] }, { origin: "https://else.test" }))[0] === 403, "another site's page");
check((await ask(someone, { names: ["AAA"] }, { busy: true }))[0] === 429, "too many questions");
check((await ask(someone, { names: "AAA" }))[0] === 400 && (await ask(someone, [1]))[0] === 400, "no question");
check((await ask(visitor, { names: ["AAA"] }))[0] === 401 && (await ask(visitor, { names: ["AAPL", "AAA"] }))[0] === 401, "own stocks are for members");
check((await ask(visitor, { names: ["AAPL"] }))[1].stocks.AAPL.s[1] === "AAPL", "the example is for everybody");
const [status, { stocks }] = await ask(someone, { names: ["AAA", "BRK-B", "ZZZ", "__proto__", "../x", 7] });
check(status === 200 && Object.keys(stocks).join() === "AAA,BRK-B", "only what was asked for and is known");
console.log(process.exitCode ? "failed" : "all good");
