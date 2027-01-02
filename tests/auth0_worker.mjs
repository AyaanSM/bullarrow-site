// The site's own Worker with a stand-in for Auth0, for test_account_lists.py. The code that comes back from signing in holds what
// Auth0 would say about the person.

import site, { AdminLog, Alerts as Real, Desk, Lists as Kept, Visitors } from "../fast_site/worker.js";
import { copyPeople } from "../fast_site/copies.js";
import { join } from "../fast_site/join.js";

export { AdminLog, Desk, Visitors };
export class Lists extends Kept { later() { return this.alarm(); } lose() { return this.ctx.storage.deleteAll(); } } // an alarm can't be called from outside
// Emails stay here. test_alerts.py sets the time, the news and what the sending answers
export class Alerts extends Real {
    constructor(state, env) {
        const mine = { sent: [], at: Date.now(), news: {}, fail: {}, to: env.EMAILS_OPEN_TO };
        super(state, {
            LISTS: env.LISTS, POSTAL_ADDRESS: env.POSTAL_ADDRESS, BACKUPS: env.BACKUPS, get ADMIN_EMAILS() { return mine.admins ?? env.ADMIN_EMAILS; }, get EMAILS_OPEN_TO() { return mine.to; },
            ASSETS: { fetch: async () => (mine.news ? Response.json({ news: mine.news }) : new Response("", { status: 404 })) },
            EMAIL: { send: async (mail) => { if (mine.fail[mail.to]) throw Object.assign(new Error("no"), { code: mine.fail[mail.to] }); mine.sent.push(mail); } },
        });
        this.mine = mine;
    }
    now() { return this.mine.at; }
    set(what) { Object.assign(this.mine, what.at ? { ...what, at: Date.parse(what.at) } : what); }
    async run() { try { await this.morning(); } catch (error) { return error.message; } finally { this.last = this.mine.sent.splice(0); } return this.last; }
    async runWatch() { try { await this.watchMorning(); } catch (error) { return error.message; } return this.outbox(); } // for test_company_watch.py
    watchers() { return this.sql.exec("SELECT id, email FROM watchers").toArray(); }
    outbox() { return this.mine.sent.splice(0); }
    kept() { return this.sql.exec("SELECT * FROM members").toArray(); }
}
const real = globalThis.fetch;

// Auth0's accounts, for test_admin.py: who signed in here, and those that /test/people puts there. allowed is what the keys may do
const people = new Map();
let asks = [], allowed = true;
function manage(url, { method, body }) {
    const id = decodeURIComponent(url.pathname.split("/")[4] ?? ""), at = Date.now();
    asks = [...asks.filter((time) => at - time < 1000), at];
    if (asks.length > 2) { asks.pop(); return new Response("{}", { status: 429 }); } // the free plan takes two a second
    if (!allowed) return new Response("{}", { status: 403 });
    if (id && !people.has(id)) return new Response("{}", { status: 404 });
    if (method === "PATCH") Object.assign(people.get(id), JSON.parse(body));
    if (id) return Response.json(people.get(id));
    const q = url.searchParams.get("q") ?? "", from = q.match(/(\w+):\[(\S+) TO \*\]/), words = [...q.matchAll(/\(email:\*?((?:\\.|[^*\\])+)\*/g)].map(([, word]) => word.replace(/\\/g, "").toLowerCase());
    const found = [...people.values()].filter((one) => (!from || one[from[1]] >= from[2]) && (!q.includes("blocked:true") || one.blocked) && (!q.includes("email_verified:false") || !one.email_verified) && words.every((word) => `${one.email} ${one.name}`.toLowerCase().includes(word))).sort((one, other) => (one.created_at < other.created_at ? 1 : -1) * (url.searchParams.get("sort") === "created_at:1" ? -1 : 1));
    const size = Number(url.searchParams.get("per_page")), start = Number(url.searchParams.get("page") ?? 0) * size;
    return Response.json({ total: found.length, users: found.slice(start, start + size) });
}
const runs = {}; // how the jobs at GitHub went, as test_admin.py says
const passwords = [], clock = Date.now;
let ahead = 0; // seconds that the time here is ahead
Date.now = () => clock() + ahead * 1000;
let deleted = [], now = null; // now is the time for visitors.js, which test_visitors.py moves on
globalThis.fetch = async (to, options) => {
    const url = new URL(to);
    if (url.hostname === "api.github.com") return Response.json({ workflow_runs: runs[url.pathname.match(/workflows\/([\w-]+)\.yml/)[1]] ?? [] });
    if (url.hostname !== "auth0.test") return real(to, options);
    if (url.pathname.startsWith("/api/v2/users") && options.method !== "DELETE") return manage(url, options);
    if (options.method === "DELETE") { people.delete(decodeURIComponent(url.pathname.split("/").pop())); deleted.push(decodeURIComponent(url.pathname.split("/").pop())); return new Response(null, { status: 204 }); }
    if (url.pathname === "/dbconnections/change_password") { passwords.push(JSON.parse(options.body)); return new Response("We've just sent you an email to reset your password."); }
    const { grant_type: kind, code, client_id: id } = JSON.parse(options.body);
    if (kind === "client_credentials") return Response.json({ access_token: "t" });
    const about = { iss: "https://auth0.test/", aud: id, exp: Date.now() / 1000 + 60, auth_time: Math.floor(Date.now() / 1000), ...JSON.parse(atob(code)) }, time = new Date().toISOString(), before = people.get(about.sub);
    people.set(about.sub, { user_id: about.sub, name: about.name, email: about.email, email_verified: about.email_verified === true, created_at: time, ...before, last_login: time, last_ip: "203.0.113.7", logins_count: (before?.logins_count ?? 0) + 1 });
    return Response.json({ id_token: `x.${btoa(JSON.stringify(about))}.x` });
};

export default {
    fetch(request, env, context) {
        const url = new URL(request.url);
        if (url.pathname === "/test/deleted") return Response.json(deleted);
        if (url.pathname === "/test/passwords") return Response.json(passwords);
        if (url.pathname === "/test/ahead") return Response.json(ahead = Number(url.searchParams.get("by")));
        if (url.pathname === "/test/month-later") return env.LISTS.get(env.LISTS.idFromName(url.searchParams.get("id"))).later().then(() => Response.json("done"));
        if (url.pathname === "/test/people") return request.json().then((sent) => { sent.people?.forEach((one) => people.set(one.user_id, one)); allowed = sent.allowed ?? true; return Response.json(people.size); });
        if (url.pathname === "/test/runs") return request.json().then((sent) => Response.json(Object.assign(runs, sent)));
        if (url.pathname === "/test/visits") return request.json().then((counts) => env.VISITORS.get(env.VISITORS.idFromName("all")).add(counts)).then(() => Response.json("done"));
        if (url.pathname.startsWith("/test/files/")) return env.FILES.put(url.pathname.slice("/test/files/".length), request.body).then(() => Response.json("done"));
        if (url.pathname === "/test/night") return copyPeople({ ...env, NOW: Date.parse(url.searchParams.get("at")), ...(url.searchParams.get("off") && { COPIES_SINCE: undefined }) }).then(() => Response.json("done"), (error) => Response.json(error.message)); // for test_copies.py, as all below
        if (url.pathname === "/test/copies") return (async () => { const all = []; for (let found; !found || found.truncated;) { found = await env.BACKUPS.list({ prefix: "people/", cursor: found?.cursor }); all.push(...found.objects.map((one) => one.key)); } return Response.json(all); })(); // a list has 1,000 at most
        if (url.pathname === "/test/copy") return env.BACKUPS.get(url.searchParams.get("key")).then((found) => found.text()).then((text) => new Response(text));
        if (url.pathname === "/test/old-copy") return env.BACKUPS.put(url.searchParams.get("key"), "{}").then(() => Response.json("done"));
        if (url.pathname === "/test/join") return request.json().then((both) => join(env, both)).then((found) => Response.json(found));
        if (url.pathname === "/test/lose") return env.LISTS.get(env.LISTS.idFromName(url.searchParams.get("id"))).lose().then(() => Response.json("done"));
        if (url.pathname === "/test/now") return Response.json(now = url.searchParams.get("at"));
        if (url.pathname.startsWith("/test/alerts/")) {
            const store = env.ALERTS.get(env.ALERTS.idFromName("all")), what = url.pathname.split("/").pop();
            return request.json().then((sent) => store[what](sent)).then((found) => Response.json(found ?? null));
        }
        const to = request.headers.get("test-open-to"); // who may have emails, for this one request
        if (to) env = { ...env, EMAILS_OPEN_TO: to };
        const joining = request.headers.get("test-join-to");
        if (joining) env = { ...env, JOIN_OPEN_TO: joining };
        return site.fetch(request, { ...env, CLOCK_KEY: "clock", ...(now && { NOW: now }) }, context);
    },
};
