// What the Portfolio asks about a person's own stocks (visitor_tools/own_risks.js). The whole list is never given out: the server sends the stocks
// that a signed-in person asks for, up to a number a day, and keeps only how many that were.
//
//   POST /ownrisks/ask      {names: [tickers]}, from this site's own page only. {made, stocks: {ticker: what is said of it}}
//
// build.py writes the files into /ownrisks, and nothing else answers for an address there.

import { mayOpen, member } from "./sign_in.js";

export const EXAMPLES = ["AAPL", "VOO"]; // build.py puts the stocks of the example portfolio into about.json, which everybody can see. These stand in until it is read
const MOST = 250; // stocks in one question, more than the largest portfolio needs
const A_DAY = 1000; // stocks that one account can ask for in a day. A page keeps its answer, so this is many visits of a large portfolio
const DRAWERS = 64;
const MOST_BYTES = 10_000;
const HEADERS = { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000" };

const say = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: HEADERS });
const drawer = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % DRAWERS; // the same as in dilution_view.py

const kept = new Map(); // files of this version of the site, which never change

function file(env, url, name) {
    if (!kept.has(name)) kept.set(name, env.ASSETS.fetch(new URL(`/ownrisks/${name}`, url)).then((answer) => {
        if (answer.status !== 200) throw new Error(`${name}: ${answer.status}`);
        return answer.json();
    }).catch((error) => {
        kept.delete(name);
        throw error;
    }));
    return kept.get(name);
}

/** The answer to an address of these risks, or null for any other. tooMany says whether this address asked for too much in the last minute. */
export async function ownRisks(request, env, url, tooMany) {
    if (!/^\/ownrisks(\/|$)/.test(url.pathname)) return null;
    if (url.pathname !== "/ownrisks/ask") return say({ error: "not found" }, 404);
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return say({ error: "not allowed" }, 403);
    if (await tooMany(request, env)) return new Response(JSON.stringify({ error: "too many" }), { status: 429, headers: { ...HEADERS, "retry-after": "60" } });
    let asked;
    try {
        const body = await request.text();
        asked = body.length > MOST_BYTES ? null : JSON.parse(body);
    } catch {}
    if (!Array.isArray(asked?.names)) return say({ error: "no question" }, 400);
    const names = [...new Set(asked.names)].filter((name) => typeof name === "string" && /^[\w.^-]{1,24}$/.test(name)).slice(0, MOST);
    try {
        const { made, examples = EXAMPLES } = await file(env, url, "about.json"), counted = names.filter((name) => !examples.includes(name));
        if (counted.length) {
            if (!await mayOpen(request, env)) return say({ error: "signed out" }, 401);
            const user = await member(request, env);
            if (user) {
                const left = await user.store.opened(user.since, new Date().toISOString().slice(0, 10), counted.length, A_DAY, "risks");
                if (left === null) return say({ error: "signed out" }, 401);
                if (left < 0) return say({ error: "no more today", most: A_DAY }, 429);
            }
        }
        const found = {};
        await Promise.all(names.map(async (name) => {
            const content = await file(env, url, `${drawer(name)}.json`);
            if (Object.hasOwn(content, name)) found[name] = content[name];
        }));
        return say({ made, stocks: found });
    } catch (error) {
        console.error(`Risks of own stocks: ${error.message}`);
        return say({ error: "try again" }, 503);
    }
}
