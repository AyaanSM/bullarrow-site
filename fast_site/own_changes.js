// What Portfolio and Watchlist ask about a visitor's own stocks (visitor_tools/my_stocks.js). The whole list is never given out: the server sends the
// stocks that somebody asks for, up to a number a day with an account and a few at once without one, and keeps only how many that were.
//
//   POST /ownchanges/ask      {names: [tickers]}, from this site's own page only. {made, since, stocks: {ticker: what changed}, more: how many need an account}
//
// build.py writes the files into /ownchanges, and nothing else answers for an address there.

import { mayOpen, member } from "./sign_in.js";

const FREE = 5; // stocks on a Watchlist without an account, as in watchlist_view.py
const MOST = 250, A_DAY = 1500, DRAWERS = 64, MOST_BYTES = 10_000; // a page asks again each hour, which is more often than own_risks.js
const HEADERS = { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000" };

const say = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: HEADERS });
const busy = () => new Response(JSON.stringify({ error: "too many" }), { status: 429, headers: { ...HEADERS, "retry-after": "60" } });
const drawer = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % DRAWERS; // the same as in dilution_view.py

const kept = new Map(); // files of this version of the site, which never change

function file(env, url, name) {
    if (!kept.has(name)) kept.set(name, env.ASSETS.fetch(new URL(`/ownchanges/${name}`, url)).then((answer) => {
        if (answer.status !== 200) throw new Error(`${name}: ${answer.status}`);
        return answer.json();
    }).catch((error) => {
        kept.delete(name);
        throw error;
    }));
    return kept.get(name);
}

/** The answer to an address of these changes, or null for any other. tooMany says whether this address asked for too much in the last minute, and tooManyOut the same for visitors without an account. */
export async function ownChanges(request, env, url, tooMany, tooManyOut) {
    if (!/^\/ownchanges(\/|$)/.test(url.pathname)) return null;
    if (url.pathname !== "/ownchanges/ask") return say({ error: "not found" }, 404);
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return say({ error: "not allowed" }, 403);
    if (await tooMany(request, env)) return busy();
    let asked;
    try {
        const body = await request.text();
        asked = body.length > MOST_BYTES ? null : JSON.parse(body);
    } catch {}
    if (!Array.isArray(asked?.names)) return say({ error: "no question" }, 400);
    let names = [...new Set(asked.names)].filter((name) => typeof name === "string" && /^[\w.^-]{1,24}$/.test(name)).slice(0, MOST), more = 0;
    try {
        const { made, since, examples } = await file(env, url, "about.json"), counted = names.filter((name) => !examples.includes(name));
        if (counted.length) {
            if (!await mayOpen(request, env)) {
                if (await tooManyOut(request, env)) return busy();
                const left = counted.slice(FREE);
                more = left.length;
                names = names.filter((name) => !left.includes(name));
            } else {
                const user = await member(request, env);
                if (user) {
                    const left = await user.store.opened(user.since, new Date().toISOString().slice(0, 10), counted.length, A_DAY, "changes");
                    if (left === null) return say({ error: "signed out" }, 401);
                    if (left < 0) return say({ error: "no more today", most: A_DAY }, 429);
                }
            }
        }
        const found = {};
        await Promise.all(names.map(async (name) => {
            const content = await file(env, url, `${drawer(name)}.json`);
            if (Object.hasOwn(content, name)) found[name] = content[name];
        }));
        return say({ made, since, stocks: found, more });
    } catch (error) {
        console.error(`What changed at own stocks: ${error.message}`);
        return say({ error: "try again" }, 503);
    }
}
