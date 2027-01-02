// Accounts at Cloudflare. Auth0 keeps them and shows the page where a visitor signs in, as on the Streamlit site (account.py).
//
//   /sign-in/google, /sign-in/email     on to Auth0. ?back=/portfolio is where the visitor goes afterwards
//   /callback                           back from Auth0
//   /account/me                         the visitor's own name and email address, and how they signed in
//   /account/lists                      their portfolios and watchlists. lists.js reads and saves them, and lists_store.js keeps them
//   /account/emails                     whether they get emails about their stocks. alerts.js answers
//   /account/password                   an email from Auth0 with a link to choose a new password, for who signs in with one
//   /sign-in/join, /account/join, /sign-in/separate, /account/separate      one account for Google and email, see join.js
//   /sign-out, /account/sign-out-everywhere, /account/delete          only from this site's own buttons
//
// admin.js, the page for the site's admins, uses what is exported below.
//
// Who is signed in is in a cookie that only this code can read or make. Only their lists are kept. The keys are secrets of the
// Worker: AUTH0_DOMAIN, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, and AUTH0_DELETE_CLIENT_ID and AUTH0_DELETE_CLIENT_SECRET of
// the application that looks after accounts. Without the first three there is no sign-in. ADMIN_EMAILS names the admins.

import { answerAbout, forgetAlerts, keepAlerts } from "./alerts.js";
import { forgetCopies } from "./copies.js";
import { aboutJoining, bothOf, homeOf, join, JOIN_FOR, mayJoin, refusal, separate } from "./join.js";

const WAYS = { google: "google-oauth2", email: "Username-Password-Authentication" };
const DAYS = 30; // signed in, as on the Streamlit site
const MINUTES = 15; // to finish signing in
const USER = "__Host-offherd", START = "__Host-offherd-start", JOIN = "__Host-offherd-join"; // a browser only takes these names from this exact site
const SEEN = "offherd_signed_in"; // tells the pages which word to show in the bar, and nothing else
const USED = "offherd_way", YEAR = 365 * 24 * 3600; // how this browser last signed in, as Google and email are two accounts even with one address. account.js marks that button
const WAIT = 15_000;
const LISTS = ["portfolio", "portfolio-in", "watchlist", "watchlist-in", "watchlists", "watchlists-in", "reasons"]; // what an account keeps, by the names that a browser has for them
const ADMIN_FOR = 24 * 3600; // seconds after signing in. Then an admin signs in again, so that a cookie that got away soon opens nothing
const MOST = 60_000; // letters in one of them. browser_store.py stops at 50,000

const bytes = (text) => new TextEncoder().encode(text);
const letters = (data) => btoa(String.fromCharCode(...new Uint8Array(data))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unletters = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (letter) => letter.charCodeAt(0));
const random = () => letters(crypto.getRandomValues(new Uint8Array(32)));
export const seconds = () => Math.floor(Date.now() / 1000);

// ---------------------------------------------------------------- cookies

// The key follows from Auth0's own secret, so a new secret there signs everybody out
const keyOf = async (env, use) => crypto.subtle.importKey("raw", await crypto.subtle.digest("SHA-256", bytes(`offherd ${use} ${env.AUTH0_CLIENT_SECRET}`)), "AES-GCM", false, ["encrypt", "decrypt"]);

async function sealed(env, use, value, age) {
    const start = crypto.getRandomValues(new Uint8Array(12));
    const data = await crypto.subtle.encrypt({ name: "AES-GCM", iv: start }, await keyOf(env, use), bytes(JSON.stringify({ ...value, until: seconds() + age })));
    return `${letters(start)}.${letters(data)}`;
}

async function opened(env, use, text) {
    try {
        const [start, data] = text.split(".").map(unletters);
        const value = JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: start }, await keyOf(env, use), data)));
        return value.until > seconds() ? value : null;
    } catch { // missing, too old for the key, or not ours
        return null;
    }
}

const cookieOf = (request, name) => (request.headers.get("cookie") ?? "").split(/;\s*/).find((part) => part.startsWith(`${name}=`))?.slice(name.length + 1);
const cookie = (name, value, age, hidden = true) => `${name}=${value}; Path=/; Max-Age=${age}; Secure; SameSite=Lax${hidden ? "; HttpOnly" : ""}`;
export const forgotten = () => [cookie(USER, "", 0), cookie(SEEN, "", 0, false)];

function answer(body, status = 200, { cookies = [], to = null } = {}) {
    const headers = new Headers({ "cache-control": "no-store", "referrer-policy": "no-referrer" });
    if (to) headers.set("location", to);
    if (body !== null) headers.set("content-type", "application/json");
    cookies.forEach((one) => headers.append("set-cookie", one));
    return new Response(body === null ? null : JSON.stringify(body), { status, headers });
}

// ---------------------------------------------------------------- signing in and out

// An address on this site, or Home. Browsers read // and /\ as the start of another site's address
const inside = (path) => (/^\/(?![\/\\])[^\s\\]*$/.test(path ?? "") ? path : "/");

// more.only is the one account that may come back, and more.join the account that the other one is for. Both ask for the password again,
// as Auth0 may still know somebody from before. It can't make Google ask, but passes the wish on
async function start(env, url, way, more) {
    const known = { state: random(), nonce: random(), proof: random(), back: inside(url.searchParams.get("back")), ...more, ...(more && { at: seconds() }) };
    const to = new URL(`https://${env.AUTH0_DOMAIN}/authorize`);
    to.search = new URLSearchParams({
        response_type: "code", client_id: env.AUTH0_CLIENT_ID, redirect_uri: `${url.origin}/callback`, scope: "openid profile email", connection: WAYS[way],
        state: known.state, nonce: known.nonce, code_challenge: letters(await crypto.subtle.digest("SHA-256", bytes(known.proof))), code_challenge_method: "S256", ...(more && { prompt: "login" }),
    });
    return answer(null, 302, { to: to.href, cookies: [cookie(START, await sealed(env, "start", known, MINUTES * 60), MINUTES * 60)] });
}

const post = (env, path, body) => fetch(`https://${env.AUTH0_DOMAIN}${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(WAIT) });

async function finish(env, request, url) {
    const known = await opened(env, "start", cookieOf(request, START) ?? ""), done = [cookie(START, "", 0)];
    const stopped = (why, join = "stopped") => {
        console.warn(`Sign-in stopped: ${why}`); // never with anything about the visitor
        return answer(null, 302, { to: known?.at ? `/account?join=${join}` : "/account?sign-in=stopped", cookies: done });
    };
    if (!known || url.searchParams.get("state") !== known.state) return stopped("it wasn't started here");
    if (!url.searchParams.get("code")) return stopped(url.searchParams.get("error") ?? "no code");
    const reply = await post(env, "/oauth/token", {
        grant_type: "authorization_code", client_id: env.AUTH0_CLIENT_ID, client_secret: env.AUTH0_CLIENT_SECRET, code: url.searchParams.get("code"), code_verifier: known.proof, redirect_uri: `${url.origin}/callback`,
    }).catch((error) => ({ ok: false, status: error.name }));
    if (!reply.ok) return stopped(`Auth0 answered ${reply.status}`);
    // The token comes straight from Auth0 over a safe connection, so its signature needs no check (OpenID Connect Core, 3.1.3.7)
    const { id_token: token } = await reply.json();
    const about = JSON.parse(new TextDecoder().decode(unletters(token.split(".")[1])));
    if (about.iss !== `https://${env.AUTH0_DOMAIN}/` || ![about.aud].flat().includes(env.AUTH0_CLIENT_ID) || about.nonce !== known.nonce || !(about.exp > seconds()) || !about.sub) return stopped("the answer was for something else");
    const user = { id: about.sub, name: String(about.name ?? "").slice(0, 200), email: String(about.email ?? "").slice(0, 300), verified: about.email_verified === true };
    if (known.at) { // Auth0 says when they really signed in. A minute for clocks that differ
        if (!(about.auth_time >= known.at - 60)) return stopped("it was an older sign-in");
        if (known.only && known.only !== user.id) return stopped("it was another account", "other");
        if (known.join) return toJoin(env, request, known, user, stopped, done);
        user.proved = true;
    }
    let home;
    try {
        home = await homeOf(env, user.id);
    } catch (error) {
        return stopped(`the store didn't answer: ${error.message}`); // or they would see an account without their lists
    }
    return answer(null, 302, { to: known.back, cookies: [...done, ...await cookiesOf(env, user, home), ...(wayOf(user.id) ? [cookie(USED, wayOf(user.id), YEAR, false)] : [])] });
}

// id is the account whose lists they see, and as is how they signed in, if that is the other one of two that were joined
async function cookiesOf(env, { as, ...user }, home) {
    const age = DAYS * 24 * 3600, own = as ?? user.id;
    return [cookie(USER, await sealed(env, "user", { ...user, id: home, ...(own !== home && { as: own }) }, age), age), cookie(SEEN, "1", age, false)];
}

// ---------------------------------------------------------------- one account for Google and email

const isProved = (user, within = JOIN_FOR) => user.proved === true && seconds() - signedInAt(user) < within;

// First once more in the way they are signed in, and then in the other. The first one leaves at least ten minutes for the second
async function startJoining(request, env, url, user) {
    if (!user || !await mayJoin(request, env, user) || (await bothOf(env, user.id)).length > 1) return answer(null, 302, { to: "/account" });
    const own = user.as ?? user.id, way = wayOf(own);
    if (!way) return answer(null, 302, { to: "/account" });
    if (!isProved(user, JOIN_FOR / 3)) return start(env, new URL("?back=/sign-in/join", url), way, { only: own });
    return start(env, url, way === "email" ? "google" : "email", { join: user.id });
}

// Back from the second sign-in. It doesn't sign them in to that account: it only shows that it is theirs. They still have to press Join
async function toJoin(env, request, known, other, stopped, done) {
    const user = await opened(env, "user", cookieOf(request, USER) ?? "");
    if (!user || user.id !== known.join || !isProved(user)) return stopped("it took too long", "late");
    const why = refusal(user, other);
    if (why) return stopped(`joining: ${why}`, why);
    const left = signedInAt(user) + JOIN_FOR - seconds();
    return answer(null, 302, { to: "/account?join=ready", cookies: [...done, cookie(JOIN, await sealed(env, "join", { main: user.id, added: other.id }, left), left)] });
}

async function startSeparating(env, url, user) {
    if (!user || isProved(user)) return answer(null, 302, { to: user ? "/account?join=separate" : "/account" });
    const own = user.as ?? user.id;
    return start(env, new URL("?back=/account%3Fjoin%3Dseparate", url), wayOf(own), { only: own });
}

async function joining(request, env, url, user) {
    const store = storeOf(env, user), ready = await opened(env, "join", cookieOf(request, JOIN) ?? "");
    try {
        if (!store || !await store.all(signedInAt(user))) return answer({ error: "signed out" }, 401); // from before another browser joined them or signed out. The cookies stay until lists.js has asked, as it takes the lists off
        if (request.method === "GET") return answer(await aboutJoining(request, env, user, ready));
        if (!isProved(user)) return answer({ error: "sign in again" }, 403);
        if (url.pathname === "/account/separate") {
            if (!await separate(env, user.id)) return answer({ error: "not joined" }, 409);
            return answer({ done: true }, 200, { cookies: await cookiesOf(env, user, user.as ?? user.id) });
        }
        if (ready?.main !== user.id || !await mayJoin(request, env, user)) return answer({ error: "sign in again" }, 403);
        const found = await join(env, ready);
        return found.done ? answer(found, 200, { cookies: [cookie(JOIN, "", 0), ...await cookiesOf(env, user, user.id)] }) : answer(found, 409);
    } catch (error) {
        console.error(`Joining: ${error.message}`);
        return answer({ error: "try again" }, 503);
    }
}

function goodbye(env, url) {
    const to = new URL(`https://${env.AUTH0_DOMAIN}/v2/logout`);
    to.search = new URLSearchParams({ client_id: env.AUTH0_CLIENT_ID, returnTo: `${url.origin}/` });
    return answer({ to: to.href }, 200, { cookies: forgotten() });
}

// Every browser that is signed in now finds out with its next page, and takes the lists off by itself (ended in lists.js)
async function goodbyeEverywhere(env, url, user) {
    try {
        await storeOf(env, user).signOut(seconds());
        await keepAlerts(env, user.id, seconds() + 1);
    } catch (error) {
        console.error(`Signing out everywhere failed: ${error.message}`);
        return answer({ error: "try again" }, 503);
    }
    return goodbye(env, url);
}

// Auth0 writes to the account's own address, and nobody can name another one. It answers the same whether or not there is such an account
async function newPassword(env, user) {
    if (wayOf(user.as ?? user.id) !== "email") return answer({ error: "no password" }, 400);
    const sent = await post(env, "/dbconnections/change_password", { client_id: env.AUTH0_CLIENT_ID, email: user.email, connection: WAYS.email }).catch((error) => ({ ok: false, status: error.name }));
    if (!sent.ok) console.error(`No link for a new password: ${sent.status}`);
    return sent.ok ? answer({ sent: true }) : answer({ error: "try again" }, 502);
}

// Auth0's answer about its accounts. The plan allows two requests a second, so one that came too early is asked again
let pass = null; // for up to a day, as Auth0 only gives out so many a month
export async function managed(env, path, { method = "GET", body } = {}) {
    const [id, secret] = [env.AUTH0_DELETE_CLIENT_ID, env.AUTH0_DELETE_CLIENT_SECRET];
    if (!id || !secret) throw new Error("no keys to look after accounts with");
    if (!(pass?.until > seconds())) {
        const allowed = await post(env, "/oauth/token", { grant_type: "client_credentials", client_id: id, client_secret: secret, audience: `https://${env.AUTH0_DOMAIN}/api/v2/` });
        if (!allowed.ok) throw new Error(`the token request answered ${allowed.status}`);
        const { access_token: token, expires_in: lasts = 0 } = await allowed.json();
        pass = { token, until: seconds() + lasts - 60 };
    }
    for (let tries = 1; ; tries += 1) {
        const found = await fetch(`https://${env.AUTH0_DOMAIN}/api/v2/${path}`, { method, headers: { authorization: `Bearer ${pass.token}`, ...(body && { "content-type": "application/json" }) }, ...(body && { body: JSON.stringify(body) }), signal: AbortSignal.timeout(WAIT) });
        if (found.status === 401 || found.status === 403) pass = null; // what it may do can have changed since
        if (found.status !== 429 || tries === 5) return found;
        await new Promise((done) => setTimeout(done, 1100));
    }
}

/** Deletes an account and everything kept for it, or throws. Of two that were joined, both. Doing it twice does no harm: Auth0 also answers 204 for an account that isn't there. */
export async function erase(env, id) {
    const all = (await bothOf(env, id)).reverse(); // the added one first, as the other knows of it until the end
    for (const one of all) {
        const done = await managed(env, `users/${encodeURIComponent(one)}`, { method: "DELETE" });
        if (done.status !== 204) throw new Error(`the delete request answered ${done.status}`);
    }
    await forgetCopies(env, all); // while both stores still know of each other, as whoever presses again after a fault needs that
    for (const one of all) { // only once the accounts are gone
        await forgetAlerts(env, one);
        await storeOf(env, { id: one })?.forget(seconds());
    }
    await forgetCopies(env, all).catch((error) => console.error(`Copies of a deleted account: ${error.message}`)); // one that the night made in between. copies.js looks for that too
}

async function remove(env, url, user) {
    try {
        await erase(env, user.id);
    } catch (error) {
        console.error(`An account could not be deleted: ${error.message}`);
        return answer({ error: "not deleted" }, 502); // the visitor presses again
    }
    return goodbye(env, url);
}

// ---------------------------------------------------------------- admins

export const wayOf = (id) => Object.keys(WAYS).find((way) => id.startsWith(way === "email" ? "auth0|" : `${WAYS[way]}|`));
/** Whether an account belongs to an admin. Only with Google, which vouches for the address: anybody can choose a password for an address
 *  that isn't theirs, and its owner might confirm it by mistake. */
export const isAdmins = (env, { id, email }) => wayOf(id) === "google" && isAdminsAddress(env, email);
export const isAdminsAddress = (env, email) => Boolean(email) && (env.ADMIN_EMAILS ?? "").toLowerCase().split(/[\s,;]+/).includes(email.toLowerCase());
/** Only for trying something out before everybody has it. It opens nothing of anybody else's. */
export const hasAdminsAddress = (env, user) => user.verified === true && isAdminsAddress(env, user.email);

/** {user, fresh} if an admin asks, or null. Without fresh they have to sign in again first. */
export async function adminOf(request, env) {
    if (!env.AUTH0_CLIENT_SECRET || !env.ADMIN_EMAILS) return null;
    const user = await opened(env, "user", cookieOf(request, USER) ?? "");
    if (!user || user.verified === false || !isAdmins(env, { id: user.as ?? user.id, email: user.email })) return null; // a password never opens it, not even of a joined account
    return { user, fresh: user.verified === true && seconds() - signedInAt(user) < ADMIN_FOR }; // a cookie from before December 31, 2026 doesn't say whether the address was verified
}

// ---------------------------------------------------------------- the lists

export const storeOf = (env, user) => env.LISTS?.get(env.LISTS.idFromName(user.id));
const signedInAt = (user) => user.until - DAYS * 24 * 3600;
const signedOut = (request, everywhere = false) => answer({ error: "signed out", ...(everywhere && { everywhere }) }, 401, { cookies: cookieOf(request, SEEN) ? forgotten() : [] });

/** A short name for an account that says nothing about whose it is. A browser tells two accounts apart by it, and the admins' log has it. */
export const codeOf = async (id) => letters(await crypto.subtle.digest("SHA-256", bytes(`offherd lists ${id}`))).slice(0, 16);

/** Whether a browser may save this as one of an account's lists. */
export const fits = (sent) => LISTS.includes(sent?.name) && Number.isSafeInteger(sent.rev) && sent.rev >= 0 && isList(sent.text);

function isList(text) {
    if (text === null) return true; // it was emptied
    if (typeof text !== "string" || text.length > MOST) return false;
    try { return typeof JSON.parse(text) === "object"; } catch { return false; }
}

async function lists(request, env, user) {
    const store = storeOf(env, user);
    if (!store) return answer({ error: "lists aren't set up" }, 503);
    try {
        if (request.method === "GET") {
            const found = await store.all(signedInAt(user));
            return found ? answer({ who: await codeOf(user.id), lists: found }) : signedOut(request, await store.wasSignedOut(signedInAt(user)));
        }
        const sent = await request.json().catch(() => null);
        if (!fits(sent)) return answer({ error: "not a list" }, 400);
        const done = await store.save(signedInAt(user), sent.name, sent.rev, sent.text);
        if (!done) return signedOut(request);
        return answer({ rev: done.rev, text: done.text }, done.saved ? 200 : 409);
    } catch (error) {
        console.error(`Lists: ${error.message}`); // never with what is in them
        return answer({ error: "try again" }, 503);
    }
}

/** Whether a visitor is signed in, for a page that needs an account. Without the keys nobody can be, so then every page is open. */
export async function mayOpen(request, env) {
    if (!env.AUTH0_DOMAIN || !env.AUTH0_CLIENT_ID || !env.AUTH0_CLIENT_SECRET) return true;
    return Boolean(await opened(env, "user", cookieOf(request, USER) ?? ""));
}

/** The store of who is signed in, and since when, or null. For what a person can only do with an account of their own. */
export async function member(request, env) {
    if (!env.AUTH0_CLIENT_SECRET) return null;
    const user = await opened(env, "user", cookieOf(request, USER) ?? ""), store = user && storeOf(env, user);
    return store ? { store, since: signedInAt(user) } : null;
}

/** Whether the account of whoever asks was opened after this time (ms). For counting which posts bring accounts, see visitors.js. */
export async function beganSince(request, env, time) {
    if (!env.AUTH0_CLIENT_SECRET) return false;
    const user = await opened(env, "user", cookieOf(request, USER) ?? "");
    if (!user) return false;
    const found = await managed(env, `users/${encodeURIComponent(user.id)}?fields=created_at&include_fields=true`);
    return found.ok && Date.parse((await found.json()).created_at) >= time;
}

/** The answer to an address of sign-in, or null for any other. */
export async function signIn(request, env, url) {
    const way = url.pathname.match(/^\/sign-in\/(\w+)$/)?.[1], known = ["/callback", "/account/me", "/account/lists", "/account/emails", "/account/password", "/sign-out", "/account/sign-out-everywhere", "/account/join", "/account/separate", "/account/delete"].includes(url.pathname);
    if (!known && !Object.hasOwn(WAYS, way ?? "") && !["join", "separate"].includes(way)) return null;
    if (!env.AUTH0_DOMAIN || !env.AUTH0_CLIENT_ID || !env.AUTH0_CLIENT_SECRET) return answer({ error: "sign-in isn't set up" }, 503);
    const reading = request.method === "GET";
    if (reading && way === "join") return startJoining(request, env, url, await opened(env, "user", cookieOf(request, USER) ?? ""));
    if (reading && way === "separate") return startSeparating(env, url, await opened(env, "user", cookieOf(request, USER) ?? ""));
    if (way) return reading ? start(env, url, way) : answer({ error: "not allowed" }, 405);
    if (url.pathname === "/callback") return reading ? finish(env, request, url) : answer({ error: "not allowed" }, 405);
    const user = await opened(env, "user", cookieOf(request, USER) ?? "");
    if (url.pathname === "/account/me") return user ? answer({ name: user.name, email: user.email, way: wayOf(user.as ?? user.id), ...(await adminOf(request, env) && { admin: true }) }) : signedOut(request);
    if (url.pathname === "/account/lists" && reading) return user ? lists(request, env, user) : signedOut(request);
    if (url.pathname === "/account/emails" && reading) return answer(...await answerAbout(request, env, user, null)); // also for who is signed out, as they see the offer
    if (url.pathname === "/account/join" && reading) return user ? joining(request, env, url, user) : signedOut(request);
    // Another site can send a visitor's browser here, but not with this site's own address
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return answer({ error: "not allowed" }, 403);
    if (url.pathname === "/account/lists") return user ? lists(request, env, user) : signedOut(request);
    if (url.pathname === "/account/emails") return user ? answer(...await answerAbout(request, env, { ...user, since: signedInAt(user) }, await request.json().catch(() => null))) : signedOut(request);
    if (url.pathname === "/sign-out") return goodbye(env, url);
    if (!user) return answer({ error: "signed out" }, 401);
    if (["/account/join", "/account/separate"].includes(url.pathname)) return joining(request, env, url, user);
    if (url.pathname === "/account/password") return newPassword(env, user);
    if (url.pathname === "/account/sign-out-everywhere") return goodbyeEverywhere(env, url, user);
    return remove(env, url, user);
}
