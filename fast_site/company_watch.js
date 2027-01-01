// Company Watch: a business lists the companies it sells to or buys from, and sees which of them told the SEC about trouble.
//
//   /company-watch                  the page (company_watch_page.js)
//   /company-watch/list             the list with what is known about each company. POST {rev, list} saves a new one
//   /company-watch/names            every company that can be put on it
//   POST /company-watch/emails      {on: true}, {on: false}, or {now: true} for one at once
//
// Only the site's admins can open it, and for anybody else none of these addresses exists. Before others can: a lawyer has to look at the
// wording, and privacy_view.py has to say what is kept. That is the tickers, whether each is a customer or a supplier, and the day it was
// added, in the account's own store (lists_store.js), and for the emails the address in alerts_store.js. Both go with the account.

import { PAGE } from "./company_watch_page.js";
import { about, ASK, counting, debtSaid, KINDS, known, LEVELS, ROLES } from "./company_watch_data.js";
import { adminOf, member } from "./sign_in.js";

export const MOST = 300; // companies on one list
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const alertsOf = (env) => env.ALERTS.get(env.ALERTS.idFromName("all"));
const today = () => new Date().toISOString().slice(0, 10);

/** The list as it is kept, from what a browser sent, or null if it can't be right. before is the list until now, whose days stay. */
export function listOf(sent, data, before) {
    if (!Array.isArray(sent) || sent.length > Math.max(MOST, before.length)) return null; // two joined accounts can have more
    const had = new Map(before.map((one) => [one.t, one.on])), list = new Map();
    for (const one of sent) {
        if (typeof one?.t !== "string" || !Object.hasOwn(ROLES, one.as ?? "") || !(had.has(one.t) || Object.hasOwn(data.companies, one.t))) return null;
        list.set(one.t, { t: one.t, as: one.as, on: had.get(one.t) ?? today() });
    }
    return [...list.values()];
}

const read = (kept) => JSON.parse(kept.text ?? "[]");

/** A list with what is known about each company, for the page. */
function shown(data, kept, emails) {
    const list = read(kept).map((one) => {
        const company = about(data, one);
        const now = counting(data, company);
        return { ...company, now: now.map((one) => { // [day, kind, url, 1, words, said, whether a payment was missed, an earlier notice of its kind that has words if this one has none]
            const [said, missed] = one[1] === "debt" ? debtSaid(one[4]) : [null, false];
            return [...one.slice(0, 4), one[4] ?? null, said, missed, one[4] ? null : company.e.find((it) => it[1] === one[1] && it[3] && it[4]) ?? null];
        }), e: (company.e ?? []).filter((one) => !now.includes(one)) };
    });
    return { rev: kept.rev, list, emails, through: data.through, made: data.made, rates: data.rates, before: data.before, many: Object.keys(data.companies).length, kinds: KINDS, ask: ASK, roles: ROLES, levels: LEVELS, most: MOST };
}

async function pageFor(env, url) {
    const font = await env.ASSETS.fetch(new URL("/live.json", url)).then((answer) => answer.json()).then((built) => built.assets.fonts.inter).catch(() => ""); // its name changes with its content
    const once = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16))));
    return new Response(PAGE.replaceAll("ONCE", once).replace("FONT", font), { headers: {
        "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex", "referrer-policy": "same-origin", "strict-transport-security": "max-age=31536000", "x-content-type-options": "nosniff",
        "content-security-policy": `default-src 'none'; script-src 'nonce-${once}'; style-src 'nonce-${once}'; connect-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`,
    } });
}

/** The answer to an address of Company Watch. null for every other address, and for everybody who isn't an admin. */
export async function companyWatch(request, env, url) {
    if (!/^\/company-watch(\/|$)/.test(url.pathname) || !env.ADMIN_EMAILS || !env.LISTS) return null;
    const who = await adminOf(request, env), what = url.pathname.slice("/company-watch/".length), reading = request.method === "GET";
    if (url.pathname === "/company-watch") {
        if (!reading) return null;
        if (who?.fresh) return pageFor(env, url);
        const isOut = !/(^|;\s*)offherd_signed_in=1/.test(request.headers.get("cookie") ?? "");
        return who || isOut ? new Response(null, { status: 302, headers: { location: "/sign-in/google?back=/company-watch", "cache-control": "no-store" } }) : null;
    }
    if (!who || !["list", "names", "emails"].includes(what)) return null;
    if (!who.fresh) return say({ error: "Sign in again." }, 401);
    if (!reading && (request.method !== "POST" || request.headers.get("origin") !== url.origin)) return say({ error: "not allowed" }, 403);
    try {
        const data = await known(env), { store, since } = await member(request, env), canMail = Boolean(env.EMAIL && env.ALERTS), { user } = who;
        if (!data) return say({ error: "The companies’ warnings aren’t there yet. They come every trading evening." }, 503);
        if (what === "names") return reading ? say({ names: Object.entries(data.companies).map(([ticker, one]) => [ticker, one.n]) }) : null;
        const kept = await store.watched(since);
        if (!kept) return say({ error: "Sign in again." }, 401);
        if (what === "emails") {
            const asked = reading ? null : await request.json().catch(() => null);
            if (!canMail || ![true, false].includes(asked?.on) && !asked?.now) return say({ error: "Emails aren’t set up." }, 400);
            if (asked.now) return say({ said: await alertsOf(env).sendWatch(user.id) });
            await (asked.on ? alertsOf(env).turnOnWatch({ id: user.id, email: user.email }) : alertsOf(env).forgetWatch(user.id));
            return say({ emails: asked.on });
        }
        const emails = canMail ? await alertsOf(env).watches(user.id) : null;
        if (reading) return say(shown(data, kept, emails));
        const sent = await request.json().catch(() => null), list = listOf(sent?.list, data, read(kept));
        if (!list || !Number.isSafeInteger(sent.rev)) return say({ error: "That list can’t be saved." }, 400);
        const done = await store.watch(since, sent.rev, JSON.stringify(list));
        if (!done) return say({ error: "Sign in again." }, 401);
        return say(shown(data, done, emails), done.saved ? 200 : 409);
    } catch (error) {
        console.error(`Company Watch: ${error.message}`); // never with what is on a list
        return say({ error: "That didn’t work. Try again in a moment." }, 503);
    }
}
