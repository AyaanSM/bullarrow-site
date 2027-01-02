// Takeovers with their odds, only for the site's admins until prices are licensed. admin.js checks who asks.
//
//   /admin/takeovers            the page (odds_page.js)
//   /admin/takeovers/odds       what it knows from past deals: how many failed after which wait, how a test of that turned out, and the cases in court
//
// The count is private, so it isn't in the public code: it lies in the owner's records, which are copied to the private storage every day.
// Today's offers come from the site's own file takeovers.json, which build.py makes from what the page Companies Being Bought shows.

import { copies, text } from "./desk.js";
export { PAGE as ODDS_PAGE } from "./odds_page.js";

const FILE = "scores/takeovers/odds.json";
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });

/** The answer to an address of this page, or null for any other. */
export async function odds(env, what) {
    if (what !== "takeovers/odds") return null;
    const list = await copies(env), parts = list?.files.get(FILE), found = parts && await text(env, parts);
    return found ? say(JSON.parse(found)) : say({ error: "What we know from past deals isn't in the private storage yet. It comes with the next daily copy." }, 503);
}
