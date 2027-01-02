// How many accounts were opened on a day, for the owner's daily note. It answers with that number and nothing else.
//
//   GET /new-accounts?day=2027-01-01     {"day": "2027-01-01", "new": 3}, for a day in Chicago. An account deleted since isn't in it
//
// It asks Auth0 only for the times at which accounts were opened, never for who opened them, so it has nothing more to give away.
// The key is its own and opens nothing else. Without it the address answers as if it didn't exist.

import { managed } from "./sign_in.js";

const KEY = "6120f7210b7395efe4caca590b11cf6f1f5f43396c0b5be3b51906eefaaaa48c"; // SHA-256 of the key, which is long and random, so nothing is lost by showing this
const A_PAGE = 100, FIRST = 1000; // Auth0 gives no more than the first 1,000 of a list
const inChicago = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago", year: "numeric", month: "2-digit", day: "2-digit" });

const hashOf = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
const say = (status, what) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const isDay = (text) => /^\d{4}-\d{2}-\d{2}$/.test(text) && !Number.isNaN(Date.parse(text)) && new Date(text).toISOString().startsWith(text);

async function openedOn(env, day) {
    const after = new Date(Date.parse(day) + 2 * 864e5).toISOString().slice(0, 10); // a day in Chicago ends on the next one in Auth0's time
    let number = 0;
    for (let page = 0, more = true; more; page += 1) {
        const query = new URLSearchParams({ include_totals: "true", per_page: A_PAGE, page, sort: "created_at:1", fields: "created_at", include_fields: "true", search_engine: "v3", q: `created_at:[${day} TO ${after}]` });
        const found = await managed(env, `users?${query}`);
        if (!found.ok) throw new Error(`Auth0 answered ${found.status}`);
        const { total, users } = await found.json();
        if (total > FIRST) throw new Error("more accounts than Auth0 lists"); // better no number than one that is too low
        number += users.filter((one) => inChicago.format(new Date(one.created_at)) === day).length;
        more = users.length > 0 && (page + 1) * A_PAGE < total;
    }
    return number;
}

/** The answer to /new-accounts, or null for any other address. */
export async function newAccounts(request, env, url) {
    if (url.pathname !== "/new-accounts") return null;
    const key = request.headers.get("authorization")?.match(/^Bearer (.+)$/)?.[1];
    if (request.method !== "GET" || !key || await hashOf(key) !== (env.NEW_ACCOUNTS_KEY ?? KEY)) return new Response("Not found", { status: 404, headers: { "cache-control": "no-store" } });
    const day = url.searchParams.get("day") ?? "";
    if (!isDay(day)) return say(400, { error: "It needs a day, such as 2027-01-01" });
    try {
        return say(200, { day, new: await openedOn(env, day) });
    } catch (error) {
        console.error(`New accounts: ${error.message}`);
        return say(502, { error: "The number can't be read right now" });
    }
}
