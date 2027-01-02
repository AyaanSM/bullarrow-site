// The page of the site's admins, and what it asks for. For anybody else none of these addresses exists.
//
//   /admin                      the page (admin_page.js)
//   /admin/accounts?page=&q=    how many accounts there are, and 50 of them
//   /admin/counts               how many are new, came lately or are blocked, and how many were opened on each day
//   /admin/account?id=          one of them with its lists
//   /admin/log                  what admins did
//   POST /admin/account         {id, do}: block, unblock, sign-out, delete (with the address typed again) or save (a list)
//   /admin/history              a company's whole past, not yet for everybody, see history_files.js
//   /admin/data/...             questions to the data service, before programs may ask, see data_admin.js
//   /admin/check-up             a check-up of funds and portfolios, see check_up.js
//   /admin/takeovers            takeovers with their odds, see odds.js
//   /admin/fund-reports         leads to /fund-reports, which everybody can open and where only admins see the grades, see fund_report.js. ?new=1 is its new page
//   /admin/pages                the pages for admins that stand under Insights in the site's menu, see startAdminPages in site.js
//   /admin/overview, /posts, /records, /file, and POST /admin/post, /add, /numbers, /network     the other tabs, see desk.js
//
// Admins are the Google accounts whose addresses are in the secret ADMIN_EMAILS. Every request is checked here again, and is in the
// log (admin_store.js) before it shows an account or changes anything: without the log neither works. Auth0 has the accounts, and its application
// Delete accounts needs read:users, update:users and delete:users. privacy_view.py says all this to members, so a change here may need one there.

import { framed } from "./admin_frame.js";
import { PAGE } from "./admin_page.js";
import { aboutEmails } from "./alerts.js";
import { checkUp, checkUpPage } from "./check_up.js";
import { desk } from "./desk.js";
import { fundReport, fundReportPage, newReportPage, openReport, openReportPage } from "./fund_report.js";
import { historyFiles } from "./history_files.js";
import { bothOf, homeOf } from "./join.js";
import { dataPage } from "./data_admin.js";
import { ODDS_PAGE, odds } from "./odds.js";
import { adminOf, codeOf, erase, fits, isAdmins, managed, storeOf } from "./sign_in.js";

export const LISTS_SINCE = "2027-01-07"; // when admins can open lists, as the Privacy page promises to say so before. The same day is there
const CHART = 38; // days of new accounts that the overview shows, with some to spare
const A_PAGE = 50, FIRST = 1000; // Auth0 gives no more than the first 1,000 of a list
const FIELDS = "user_id,name,email,email_verified,created_at,last_login,last_ip,logins_count,blocked";
const ID = /^[\w.-]{1,40}\|[^\s]{1,200}$/;
const logOf = (env) => env.ADMIN_LOG.get(env.ADMIN_LOG.idFromName("all"));
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const today = (env) => new Date(env.NOW ? Number(env.NOW) : Date.now()).toISOString().slice(0, 10);

class Refused extends Error { constructor(status) { super(`Auth0 answered ${status}`); this.status = status; } }

async function asked(env, path, options) {
    const found = await managed(env, path, options);
    if (!found.ok) throw new Refused(found.status);
    return found.json();
}

const shortOf = (env, one) => ({
    id: one.user_id, name: one.name === one.email ? "" : one.name ?? "", email: one.email ?? "", verified: one.email_verified === true, way: one.user_id.startsWith("auth0|") ? "Email and password" : one.user_id.startsWith("google-oauth2|") ? "Google" : "Other",
    joined: one.created_at, last: one.last_login ?? null, times: one.logins_count ?? 0, blocked: one.blocked === true, admin: isAdmins(env, { id: one.user_id, email: one.email }),
});

/** What somebody typed, as Auth0's search wants it: every word somewhere in the address or the name. */
export function searchOf(text) {
    const words = text.slice(0, 100).split(/\s+/).map((word) => word.replace(/[^\p{L}\p{N}@._+-]/gu, "")).filter(Boolean).slice(0, 5);
    return words.map((word) => {
        const safe = word.replace(/[^\p{L}\p{N}]/gu, "\\$&"), like = word.length < 3 ? `${safe}*` : `*${safe}*`; // it wants three letters for the middle of a word
        return `(email:${like} OR name:${like})`;
    }).join(" AND ");
}

async function accounts(env, url) {
    const at = Math.min(Math.max(Math.trunc(Number(url.searchParams.get("page")) || 0), 0), FIRST / A_PAGE - 1), search = searchOf(url.searchParams.get("q") ?? "");
    const query = new URLSearchParams({ include_totals: "true", per_page: A_PAGE, page: at, sort: "created_at:-1", fields: FIELDS, include_fields: "true", search_engine: "v3", ...(search && { q: search }) });
    const { total, users } = await asked(env, `users?${query}`);
    return { total, page: at, pages: Math.min(Math.ceil(total / A_PAGE), FIRST / A_PAGE), accounts: users.map((one) => shortOf(env, one)) };
}

async function counts(env) {
    const ago = (days) => new Date(Date.parse(today(env)) - days * 864e5).toISOString().slice(0, 10), out = {};
    // One after the other, as Auth0 takes two a second
    for (const [name, q] of [["week", `created_at:[${ago(7)} TO *]`], ["month", `last_login:[${ago(30)} TO *]`], ["blocked", "blocked:true"]]) {
        out[name] = (await asked(env, `users?${new URLSearchParams({ include_totals: "true", per_page: 1, fields: "user_id", include_fields: "true", search_engine: "v3", q })}`)).total;
    }
    // Each new account's day, for the chart. Only the times are asked for
    const days = {}, inChicago = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago" });
    for (let at = 0, more = true; more; at += 1) {
        const { total, users } = await asked(env, `users?${new URLSearchParams({ include_totals: "true", per_page: 100, page: at, sort: "created_at:-1", fields: "created_at", include_fields: "true", search_engine: "v3", q: `created_at:[${ago(CHART)} TO *]` })}`);
        for (const one of users) { const day = inChicago.format(new Date(one.created_at)).replaceAll("-", ""); days[day] = (days[day] ?? 0) + 1; }
        more = users.length > 0 && (at + 1) * 100 < Math.min(total, FIRST);
    }
    return { ...out, days };
}

const mayLook = (env, user, id) => today(env) >= LISTS_SINCE || user.id === id;

async function account(env, user, id) {
    const found = await asked(env, `users/${encodeURIComponent(id)}?${new URLSearchParams({ fields: FIELDS, include_fields: "true" })}`), code = await codeOf(id), [main, added] = await bothOf(env, id); // of two that were joined, the lists are in one
    const open = mayLook(env, user, main), kept = open ? await storeOf(env, { id: main }).look() : null;
    return { ...shortOf(env, found), address: found.last_ip ?? "", emails: await aboutEmails(env, main), code, both: Boolean(added), lists: kept?.lists ?? null, downloads: kept?.tables ?? null, since: open ? null : LISTS_SINCE };
}

const DO = {
    async block(env, { id }) { // Auth0 first, or they could sign in again in between
        for (const one of await bothOf(env, id)) {
            await asked(env, `users/${encodeURIComponent(one)}`, { method: "PATCH", body: { blocked: true } });
            await storeOf(env, { id: one }).block(true);
        }
    },
    async unblock(env, { id }) {
        for (const one of await bothOf(env, id)) {
            await asked(env, `users/${encodeURIComponent(one)}`, { method: "PATCH", body: { blocked: false } });
            await storeOf(env, { id: one }).block(false);
        }
    },
    "sign-out": async (env, { id }) => storeOf(env, { id: await homeOf(env, id) }).signOut(Math.floor(Date.now() / 1000)),
    delete: (env, { id }) => erase(env, id),
    save: async (env, { id, name, rev, text }) => storeOf(env, { id: await homeOf(env, id) }).put(name, rev, text),
};

async function change(env, user, sent) {
    if (!ID.test(sent?.id ?? "") || !Object.hasOwn(DO, sent.do ?? "")) return say({ error: "That isn't something this page can do." }, 400);
    if (sent.do === "save" && !fits(sent)) return say({ error: "That list can't be saved." }, 400);
    if (sent.do === "save" && !mayLook(env, user, await homeOf(env, sent.id))) return say({ error: "Lists can't be opened yet." }, 403);
    const found = await asked(env, `users/${encodeURIComponent(sent.id)}?fields=user_id,email&include_fields=true`);
    if (["block", "delete"].includes(sent.do) && (await bothOf(env, sent.id)).some((id) => isAdmins(env, { id, email: found.email }))) return say({ error: "An admin's account can't be blocked or deleted here." }, 403);
    if (sent.do === "delete" && String(sent.sure ?? "").trim().toLowerCase() !== (found.email || sent.id).toLowerCase()) return say({ error: "The address you typed isn't this account's." }, 400);
    const log = logOf(env), entry = await log.begin(user.email, sent.do === "save" ? `save ${sent.name}` : sent.do, await codeOf(sent.id));
    const done = await DO[sent.do](env, sent);
    if (done?.saved === false) return say({ error: "They changed this list in the meantime. Open the account again to see it." }, 409);
    await log.finish(entry);
    return say({ done: true });
}

const WHY = {
    403: "Auth0 doesn't allow this yet. In Auth0, open Applications > Delete accounts > APIs > Auth0 Management API and tick read:users, update:users and delete:users.",
    404: "This account doesn't exist any more.", 429: "Auth0 is busy. Try again in a few seconds.",
};

const ALONE = (once) => `default-src 'none'; script-src 'nonce-${once}'; style-src 'nonce-${once}'; connect-src 'self'; font-src 'self'; img-src 'self' blob:; media-src 'self' blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
const FRAMED = (once) => `default-src 'none'; script-src 'self' 'nonce-${once}'; style-src 'self' 'unsafe-inline'; connect-src 'self'; font-src 'self' data:; img-src 'self' data: blob:; manifest-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`; // the site's own code comes from files, and its rows have styles of their own

/** A page with what a browser needs to trust it. frame is the file with the site's own bar and menu that it stands in, see admin_frame.js. open: for everybody, so search engines may list it. */
async function pageFor(env, url, page, frame = "", open = false) {
    const font = await env.ASSETS.fetch(new URL("/live.json", url)).then((answer) => answer.json()).then((built) => built.assets.fonts.inter).catch(() => ""); // its name changes with its content
    const inFrame = frame ? await env.ASSETS.fetch(new URL(frame, url)).then((answer) => (answer.status === 200 ? answer.text() : null)).then((text) => framed(page, text, !open)).catch(() => null) : null;
    const once = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16))));
    return new Response((inFrame ?? page).replaceAll("ONCE", once).replace("FONT", font), { headers: {
        "content-type": "text/html; charset=utf-8", "cache-control": "no-store", ...(!open && { "x-robots-tag": "noindex" }), "referrer-policy": "same-origin", "strict-transport-security": "max-age=31536000", "x-content-type-options": "nosniff",
        "content-security-policy": (inFrame ? FRAMED : ALONE)(once),
    } });
}

const PAGES = { "/admin": () => PAGE, "/admin/takeovers": () => ODDS_PAGE, "/admin/check-up": checkUpPage, "/admin/fund-reports": null, "/admin/history": null, "/admin/data": null }; // the first of the last two is a file of the site, see history_files.js, and the other leads there

// Under Insights, after the pages for everybody, each with an icon of its own: make_icons.py puts these in the font. One that isn't among PAGES yet is left out
const LISTED = [["Company Financial History", "/admin/history", "table_view"], ["Takeover Odds", "/admin/takeovers", "percent"]];

/** The answer to an address of the admins' page. null for every other address, and for everybody who isn't an admin. */
export async function admin(request, env, context, url) {
    if (!/^\/admin(\/|$)/.test(url.pathname) || !env.ADMIN_EMAILS || !env.ADMIN_LOG) return null;
    const who = await adminOf(request, env), what = url.pathname.slice("/admin/".length), reading = request.method === "GET";
    if (Object.hasOwn(PAGES, url.pathname)) {
        if (!reading) return null;
        if (who?.fresh && what === "fund-reports") return Response.redirect(new URL(`/fund-reports${url.search}`, url).href, 302); // the page for everybody, where an admin sees the grade too
        if (who?.fresh) return what === "history" ? historyFiles(env, url) : what === "data" ? dataPage(env, url) : pageFor(env, url, PAGES[url.pathname](), url.pathname === "/admin" ? "" : "/admin/frame");
        const isOut = !/(^|;\s*)offherd_signed_in=1/.test(request.headers.get("cookie") ?? "");
        return who || isOut ? new Response(null, { status: 302, headers: { location: `/sign-in/google?back=${url.pathname}`, "cache-control": "no-store" } }) : null;
    }
    if (!who) return null;
    if (what === "pages" && reading) return say(LISTED.filter(([, link]) => Object.hasOwn(PAGES, link)).map(([name, link, icon]) => ({ name, link, icon })));
    if (!who.fresh) return say({ error: "Sign in again." }, 401);
    try {
        if (!reading) {
            if (request.headers.get("origin") !== url.origin) return say({ error: "not allowed" }, 403);
            if (what !== "account") {
                const entry = ["post", "add", "numbers", "network"].includes(what) ? await logOf(env).begin(who.user.email, `marketing ${what}`) : null, done = await desk(request, env, context, url, what);
                if (entry !== null && done?.ok) await logOf(env).finish(entry);
                if (done) return done;
            }
            if (request.method !== "POST" || what !== "account") return say({ error: "not allowed" }, 403);
            return await change(env, who.user, await request.json().catch(() => null));
        }
        if (what.startsWith("history/")) return await historyFiles(env, url);
        if (what.startsWith("data/")) return await dataPage(env, url);
        if (what === "log") return say({ log: await logOf(env).all() });
        const checked = (await odds(env, what)) ?? (await checkUp(env, url, what)) ?? (await fundReport(env, url, what));
        if (checked) return checked;
        const shown = await desk(request, env, context, url, what);
        if (shown) return shown;
        const id = url.searchParams.get("id") ?? "";
        if (!["accounts", "counts", "account"].includes(what) || (what === "account" && !ID.test(id))) return null;
        const entry = what === "counts" ? null : await logOf(env).begin(who.user.email, what === "account" ? "open" : "list", what === "account" ? await codeOf(id) : "");
        const found = what === "accounts" ? await accounts(env, url) : what === "counts" ? await counts(env) : await account(env, who.user, id);
        if (entry !== null) await logOf(env).finish(entry);
        return say(what === "account" ? { ...found, log: await logOf(env).all(found.code) } : found);
    } catch (error) {
        console.error(`Admin: ${error.message}`); // never with anything about a person
        return say({ error: WHY[error.status] ?? "That didn't work. Try again in a moment." }, error.status === 404 ? 404 : 502);
    }
}

const AGAIN = '<p class="note"><a href="/admin/fund-reports">Sign in again to see the grades</a></p>'; // for an admin who signed in more than a day ago

/** Fund Reports, for everybody: an admin gets the page with the grades, and visitors the one without. null for every other address. */
export async function openReports(request, env, url, tooMany) {
    if (!/^\/fund-reports(\/|$)/.test(url.pathname) || request.method !== "GET" || !env.BACKUPS) return null;
    if (url.pathname !== "/fund-reports") return (await tooMany(request, env)) ? "slower" : openReport(env, url, url.pathname.slice(1));
    if (url.searchParams.get("new") === "1") return pageFor(env, url, newReportPage(), "/fund-reports"); // until it takes the place of the page below. Not for search engines
    const who = await adminOf(request, env);
    return pageFor(env, url, who?.fresh ? fundReportPage() : who ? openReportPage().replace("<main>", () => `<main>${AGAIN}`) : openReportPage(), "/fund-reports", true);
}
