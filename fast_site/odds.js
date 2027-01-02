// Takeovers with their odds, only for the site's admins until prices are licensed. admin.js checks who asks.
//
//   /admin/takeovers            the page (odds_page.js)
//   /admin/takeovers/odds       what it knows from past deals
//   /admin/takeovers/reading    the code that reads today's price, which the page loads
//
// Both are private, so they aren't in the public code: they lie in the owner's records, which are copied to the private storage every day.
// Today's offers come from the site's own file takeovers.json, which build.py makes from what the page Companies Being Bought shows.

import { copies, text } from "./desk.js";
export { PAGE as ODDS_PAGE } from "./odds_page.js";

const FILES = { "takeovers/odds": ["scores/takeovers/odds.json", "application/json"], "takeovers/reading": ["scores/takeovers/reading.js", "text/javascript; charset=utf-8"] };
const say = (what, type, status = 200) => new Response(what, { status, headers: { "content-type": type, "cache-control": "no-store", "x-robots-tag": "noindex" } });

/** The answer to an address of this page, or null for any other. */
export async function odds(env, what) {
    if (!Object.hasOwn(FILES, what)) return null;
    const [file, type] = FILES[what], list = await copies(env), parts = list?.files.get(file), found = parts && await text(env, parts);
    return found ? say(found, type) : say(JSON.stringify({ error: "What we know from past deals isn't in the private storage yet. It comes with the next daily copy." }), "application/json", 503);
}
