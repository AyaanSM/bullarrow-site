// What the tool Share Dilution Risk asks for (visitor_tools/dilution.js). Its files are never given out whole: the server sends the rows on
// the screen, and one company's figures at a time to people with an account. dilution_rows.js works out the answers.
//
//   POST /newshares/ask      {what: "list", ...filters} and the other questions below, from this site's own page only
//
// build.py writes the files into /newshares, and nothing else answers for an address there.

import { LED_PAGE, PAGE, ratings } from "./dilution_rows.js";
import { mayOpen, member } from "./sign_in.js";

export const EXAMPLE = "INO"; // the one company that everybody can open, to see what the tool does
const SEEN = 240; // rows of one list that a visitor without an account can go through
const A_DAY = 300; // companies that one account can open in a day. Nobody reads that many, so it is somebody who copies them
const A_YEAR_PAGE = 100;
const DRAWERS = 64;
const MOST_BYTES = 40_000;
const HEADERS = { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000" };

const say = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: HEADERS });
const drawer = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % DRAWERS; // the same as in dilution_view.py

const kept = new Map(); // files of this version of the site, which never change

function file(env, url, name, make = (content) => content) {
    if (!kept.has(name)) kept.set(name, env.ASSETS.fetch(new URL(`/newshares/${name}`, url)).then(async (answer) => {
        if (answer.status !== 200) throw new Error(`${name}: ${answer.status}`);
        return make(await answer.json());
    }).catch((error) => {
        kept.delete(name);
        throw error;
    }));
    return kept.get(name);
}

const all = (env, url) => file(env, url, "about.json").then((about) => file(env, url, "list.json", (list) => ratings(list, about)));
const text = (value, most = 80) => String(value ?? "").slice(0, most);
const whole = (value) => (Number.isInteger(value) && value > 0 ? value : 0);

// Every rating of one year with its result, to check the test with
const RESULT = { wrong: (y) => y[6] === "Very High" && y[5] === "Less", ok: (y) => y[6] === "Very High" && y[5] === "25% more", miss: (y) => y[6] === "Low" && y[5] === "25% more", unk: (y) => y[5] !== "25% more" && y[5] !== "Less", all: () => true };

async function year(env, url, asked) {
    const rows = await file(env, url, "year.json"), name = text(asked.q).toLowerCase(), test = Object.hasOwn(RESULT, asked.kind) ? RESULT[asked.kind] : RESULT.all;
    const found = rows.filter((y) => test(y) && (!name || y[0].toLowerCase().includes(name))).sort((x, y) => y[3] - x[3]);
    return say({ of: rows.length, total: found.length, rows: found.slice(0, A_YEAR_PAGE), counts: Object.fromEntries(Object.entries(RESULT).map(([key, fits]) => [key, rows.filter(fits).length])) });
}

// Companies with all their figures, up to six for a comparison or more for a visitor's own list
async function companies(request, env, url, found, asked, signedIn) {
    const names = [...new Set(Array.isArray(asked.names) ? asked.names : [])].filter((name) => typeof name === "string" && found.has(name)).slice(0, 60);
    const counted = names.filter((name) => name !== EXAMPLE);
    if (counted.length) {
        if (!signedIn) return say({ error: "signed out" }, 401);
        const user = await member(request, env);
        if (user) {
            const left = await user.store.opened(user.since, new Date().toISOString().slice(0, 10), counted.length, A_DAY);
            if (left === null) return say({ error: "signed out" }, 401);
            if (left < 0) return say({ error: "no more today", most: A_DAY }, 429);
        }
    }
    return say({ companies: await Promise.all(names.map(async (name) => ({ ...found.one(name), ...(await file(env, url, `${drawer(name)}.json`))[name] }))) });
}

// What Big Picture shows: the industries, and a year of the one company that everybody can open
async function picture(env, url, found) {
    const counts = found.has(EXAMPLE) ? ((await file(env, url, `${drawer(EXAMPLE)}.json`).catch(() => null))?.[EXAMPLE]?.hs ?? []) : [], newest = counts.at(-1);
    const from = newest ? counts.findLastIndex(([day]) => (Date.parse(newest[0]) - Date.parse(day)) / 864e5 >= 330) : -1;
    return { industries: found.industries(), year: from < 0 ? [] : counts.slice(from), raised: from < 0 ? null : found.one(EXAMPLE).ra };
}

/** The answer to an address of the tool, or null for any other. tooMany says whether this address asked for too much in the last minute. */
export async function dilution(request, env, url, tooMany) {
    if (!/^\/newshares(\/|$)/.test(url.pathname)) return null;
    if (url.pathname !== "/newshares/ask") return say({ error: "not found" }, 404);
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return say({ error: "not allowed" }, 403);
    if (await tooMany(request, env)) return new Response(JSON.stringify({ error: "too many" }), { status: 429, headers: { ...HEADERS, "retry-after": "60" } });
    let asked;
    try {
        const body = await request.text();
        asked = body.length > MOST_BYTES ? null : JSON.parse(body);
    } catch {}
    if (!asked || typeof asked !== "object" || Array.isArray(asked)) return say({ error: "no question" }, 400);
    try {
        if (asked.what === "year") return await year(env, url, asked);
        const found = await all(env, url), signedIn = await mayOpen(request, env);
        if (asked.what === "start") return say({ ...found.about(), member: signedIn, example: EXAMPLE, known: found.known(asked.names, signedIn), picture: await picture(env, url, found) });
        if (asked.what === "list") {
            const most = signedIn ? Infinity : SEEN;
            return say({ member: signedIn, most: signedIn ? null : SEEN, page: PAGE, ...found.list(asked, signedIn, whole(asked.from), most) });
        }
        if (asked.what === "companies") return await companies(request, env, url, found, asked, signedIn);
        if (!signedIn) return say({ error: "signed out" }, 401);
        if (asked.what === "searches") return say({ found: found.searches(asked.searches) });
        if (asked.what === "offerings") return say(found.offerings(asked, Math.min(whole(asked.n) || LED_PAGE, 1200)));
    } catch (error) {
        console.error(`Share Dilution Risk: ${error.message}`);
        return say({ error: "try again" }, 503);
    }
    return say({ error: "no such question" }, 400);
}
