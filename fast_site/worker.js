// The site's own code at Cloudflare. Nearly every request gets a file that build.py wrote, and those never come here.
//
// What changes during the day does: Home, the market pages and the prices. live.py draws them on GitHub about once a minute
// and puts them all into one release file for each country. This keeps the newest copy in memory and cuts out what is asked for.
// So does signing in, see sign_in.js, and pages with something that is only for people with an account.

import { admin, openReports } from "./admin.js";
import { alerts, sendAlerts } from "./alerts.js";
import { backups } from "./backups.js";
import { tick } from "./clock.js";
import { companyWatch } from "./company_watch.js";
import { copyPeople } from "./copies.js";
import { dataDoor } from "./data_door.js";
import { decisions, isPost, links } from "./desk.js";
import { dilution } from "./dilution.js";
import { ownChanges } from "./own_changes.js";
import { newAccounts } from "./new_accounts.js";
import { ownRisks } from "./own_risks.js";
import { feed, newest, pricesOf, quick } from "./newest.js";
import { beganSince, forgotten, mayOpen, signIn } from "./sign_in.js";
import { tables } from "./tables.js";
import { visitors } from "./visitors.js";

export { AdminLog } from "./admin_store.js";
export { Alerts } from "./alerts_store.js"; // Cloudflare looks for these here, see wrangler.jsonc
export { Desk } from "./desk_store.js";
export { Lists } from "./lists_store.js";
export { Visitors } from "./visitors_store.js";

const TYPES = { html: "text/html; charset=utf-8", json: "application/json", gz: "application/octet-stream", png: "image/png" };

// Each country's files count from its own folder
const countryOf = (path) => (/^\/in(\/|$)/.test(path) ? ["in", path.slice(3) || "/"] : ["us", path]);
const nameOf = (path) => (path === "/" ? "index.html" : /\.\w+$/.test(path) ? path.slice(1) : `${path.slice(1).replace(/\/$/, "")}.html`);

const ONLY_LIVE = /^(live|pieces\/live-)/; // the build has none of these, so without the bundle a press on Markets has to wait for Python
const HAS_STORIES = /^(index\.html|stories)/; // a story can come after the prices have stopped, and a copy of the Worker that just started doesn’t have it yet

async function fromLive(request, env, context, path) {
    const [code, rest] = countryOf(decodeURIComponent(path)), name = nameOf(rest);
    const bundle = await newest(env, context, code, ONLY_LIVE.test(name) || HAS_STORIES.test(name)).catch((error) => console.error(String(error)));
    const place = bundle?.files[name];
    if (!place) return null;
    const [at, length, mark] = place, tag = `"${mark}"`;
    const headers = { "content-type": TYPES[name.split(".").pop()] ?? "application/octet-stream", etag: tag, "cache-control": name.startsWith("live/assets/") ? "public, max-age=31536000, immutable" : "no-cache", vary: "accept-encoding", "strict-transport-security": "max-age=31536000" };
    if (request.headers.get("if-none-match")?.includes(tag)) return new Response(null, { status: 304, headers });
    const bytes = new Uint8Array(bundle.data, bundle.start + at, length);
    if (name.endsWith(".gz")) return new Response(bytes, { headers }); // page.js and runner.py unpack these themselves
    return new Response(bytes, { headers: { ...headers, "content-encoding": "gzip" }, encodeBody: "manual" });
}

// The page for an address that isn't here. A file of the next version can have the same name, so no browser may keep this answer
async function missing(env, url) {
    const grown = url.pathname.match(/^\/realistic-growth\/(?:company-([a-z0-9-]+)|.*)/); // its companies had files of their own until January 2027
    if (grown) return Response.redirect(`${url.origin}/realistic-growth${/^[a-z]+$/.test(grown[1] ?? "") ? `?company=${grown[1].toUpperCase()}` : ""}`, 301);
    const page = await env.ASSETS.fetch(new URL("/404", url));
    return new Response(page.body, { status: 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "strict-transport-security": "max-age=31536000" } });
}

// Pages with parts that only members see (members.py), and those that are only for members, which have an invitation from build.py. India's strategies weren't tested, so there is nothing to show without an account
const HAS_PARTS = /^\/(stock\/.|screener|top-investors|options|strategies|backtest)/, FOR_MEMBERS = { us: /^\/(portfolio)(\.html|\/|$)/, in: /^\/(strategies|portfolio)(\.html|\/|$)/ };

// What a visitor without an account gets of such a page, or null for any other page and for members
async function forVisitors(request, env, url) {
    const [code, rest] = countryOf(url.pathname), page = rest.match(FOR_MEMBERS[code])?.[1];
    if (!(page || HAS_PARTS.test(rest)) || await mayOpen(request, env)) return null;
    let found = await env.ASSETS.fetch(new Request(url)); // without what the browser says it has, or the answer could be that nothing changed
    if (found.status !== 200) return found.status === 404 ? missing(env, url) : found; // no such page, or its other address
    if (page) {
        const text = await found.text(), invitation = await env.ASSETS.fetch(new URL(`${code === "us" ? "" : `/${code}`}/invitation/${page}`, url));
        found = invitation.status === 200 && text.includes("<html") ? invitation : new Response(text, found); // an old address only leads on to another page
    } else found = new HTMLRewriter().on('[class*="st-key-signed_in_part_"]', { element: (part) => { part.remove(); } }).transform(found);
    const headers = new Headers(found.headers);
    headers.delete("etag");
    headers.set("cache-control", "no-store"); // the same address has another page once they sign in
    if (/offherd_signed_in=1/.test(request.headers.get("cookie"))) forgotten().forEach((one) => headers.append("set-cookie", one)); // or the page would say that they are signed in
    return new Response(found.body, { headers });
}

// The files with a company's prices, and with its figures over the years. Nobody looks at hundreds of charts in a minute, so somebody who asks for that many is copying
// them all. The number is far above what the largest portfolio needs, as many people can share one address
const HAS_PRICES = /^(\/in)?\/(prices|closes)\/./, HAS_FIGURES = /^(\/in)?\/filed\/./;
const tooMany = async (request, env, delta = 1) => env.PRICES && !(await env.PRICES.limit({ key: request.headers.get("cf-connecting-ip") ?? "", delta })).success;
const tooManyFigures = async (request, env) => env.FIGURES && !(await env.FIGURES.limit({ key: request.headers.get("cf-connecting-ip") ?? "" })).success; // a comparison needs six at most
const tooManyRatings = async (request, env) => env.RATINGS && !(await env.RATINGS.limit({ key: request.headers.get("cf-connecting-ip") ?? "" })).success; // every filter and every page of the list is one
const tooManyChanges = async (request, env) => env.CHANGES && !(await env.CHANGES.limit({ key: request.headers.get("cf-connecting-ip") ?? "" })).success; // for visitors without an account, whose lists are short
const slower = () => new Response("Too many figures at once. Try again in a minute.", { status: 429, headers: { "cache-control": "no-store", "retry-after": "60" } });

// A year of closes of the companies that a page in the browser asks for, in one answer instead of one for each. own_prices.py reads it
const MOST_CLOSES = 60;

async function closesOf(request, env, url) {
    const [, folder] = url.pathname.match(/^((?:\/in)?)\/closes-of$/) ?? [], names = (url.searchParams.get("names") ?? "").split(",").filter((name) => /^[\w.-]{1,24}$/.test(name));
    if (folder === undefined) return null;
    if (!names.length || names.length > MOST_CLOSES) return new Response("Ask for up to 60 companies", { status: 400 });
    if (await tooMany(request, env, names.length)) return slower();
    const found = await Promise.all(names.map(async (name) => {
        const answer = await env.ASSETS.fetch(new URL(`${folder}/closes/${name}.json`, url));
        return answer.status === 200 ? `${JSON.stringify(name)}:${await answer.text()}` : null;
    }));
    return new Response(`{${found.filter(Boolean).join(",")}}`, { headers: { "content-type": TYPES.json, "cache-control": "no-cache", "strict-transport-security": "max-age=31536000" } });
}

// What prices.js asks for while a page is open: the main markets of the last seconds, the latest news, and the newest price of up to 60 companies
async function pricesNow(env, context, url) {
    const [, folder, what] = url.pathname.match(/^((?:\/in)?)\/live\/(now\.json|night\.json|feed\.json|prices-of)$/) ?? [];
    if (what === undefined) return null;
    const headers = { "content-type": TYPES.json, "cache-control": "no-store", "strict-transport-security": "max-age=31536000" };
    if (what === "feed.json") return new Response(await feed(env, folder ? "in" : "us") ?? "{}", { headers });
    if (what === "now.json" || what === "night.json") {
        const found = folder ? null : await quick(env, what.replace(".json", "_us.json"));
        return found ? new Response(found, { headers }) : new Response("{}", { headers }); // not an error, as a site without the private storage has none
    }
    const names = (url.searchParams.get("names") ?? "").split(",").filter((name) => /^[\w.^=-]{1,24}$/.test(name));
    if (!names.length || names.length > MOST_CLOSES) return new Response("Ask for up to 60 companies", { status: 400 });
    const found = await pricesOf(env, context, folder ? "in" : "us", names).catch((error) => console.error(String(error)));
    return found ? new Response(JSON.stringify(found), { headers }) : null;
}

export default {
    async scheduled(event, env) {
        const done = await Promise.allSettled([tick(env), sendAlerts(env), copyPeople(env)]); // none waits for another or stops it
        for (const { reason } of done) if (reason) throw reason; // Cloudflare lists the start as failed then
    },
    async fetch(request, env, context) {
        const url = new URL(request.url), { pathname } = url;
        // One address for everybody, as a browser keeps portfolios apart for each. Not for a test on one's own computer
        if (url.hostname.startsWith("www.") || (url.protocol === "http:" && /\.[a-z]+$/.test(url.hostname))) {
            url.protocol = "https:";
            url.hostname = url.hostname.replace(/^www\./, "");
            return Response.redirect(url.href, 301);
        }
        const copied = await backups(request, env, url, decisions);
        if (copied) return copied;
        const opened = await newAccounts(request, env, url);
        if (opened) return opened;
        const account = await signIn(request, env, url);
        if (account) return account;
        const managing = await admin(request, env, context, url);
        if (managing) return managing;
        const reports = await openReports(request, env, url, tooManyFigures);
        if (reports) return reports === "slower" ? slower() : reports;
        const asked = await dataDoor(request, env, url);
        if (asked) return asked;
        const watching = await companyWatch(request, env, url);
        if (watching) return watching;
        const emails = await alerts(request, env, url);
        if (emails) return emails;
        const linked = await links(request, env, url);
        if (linked) return linked;
        const counted = await visitors(request, env, url, { isPost, beganSince });
        if (counted) return counted;
        const rated = await dilution(request, env, url, tooManyRatings);
        if (rated) return rated;
        const risks = await ownRisks(request, env, url, tooManyRatings);
        if (risks) return risks;
        const changed = await ownChanges(request, env, url, tooManyRatings, tooManyChanges);
        if (changed) return changed;
        const table = await tables(request, env, url);
        if (table) return table;
        if (request.method === "GET" || request.method === "HEAD") {
            const closes = await closesOf(request, env, url);
            if (closes) return closes;
            if (HAS_PRICES.test(pathname) && await tooMany(request, env)) return slower();
            if (HAS_FIGURES.test(pathname) && await tooManyFigures(request, env)) return slower();
            const now = await pricesNow(env, context, url);
            if (now) return now;
            const visited = await forVisitors(request, env, url);
            if (visited) return visited;
            const found = await fromLive(request, env, context, pathname);
            if (found) return found;
        }
        if (pathname.startsWith("/admin/")) return missing(env, url); // a page for admins is a file too, and admin() has given it to those
        const answer = await env.ASSETS.fetch(request);
        return answer.status === 404 ? missing(env, url) : answer;
    },
};
