// What an account keeps: a person's portfolios and watchlists. Each account has a small store of its own at Cloudflare (a Durable
// Object), so nobody's lists are ever in the same place as somebody else's. sign_in.js is the only one that can ask it, after it
// has checked who is signed in, and admin.js, after it has checked that an admin asks and written that down.
//
// A list is kept as the text that the browser had, with a number that goes up with every change. Whoever saves says which number
// they started from. If another browser saved something in between, nothing is written and they get the newer one to work with.

import { DurableObject } from "cloudflare:workers";

const REMEMBER = 31 * 24 * 3600 * 1000; // ms, a day longer than a browser stays signed in
const KEEP = 30 * 24 * 3600 * 1000; // ms that an account's own lists stay after it was joined to another one, see join.js

export class Lists extends DurableObject {
    /** {name: {rev, text}}, or null for somebody who is blocked, or signed in before the account was deleted or an admin signed them out. since is when they signed in, in seconds. */
    all(since) {
        if (this.#isGone(since)) return null;
        return Object.fromEntries([...this.ctx.storage.kv.list({ prefix: "list:" })].map(([name, list]) => [name.slice(5), list]));
    }

    /** {saved, rev, text}: what is kept now, and whether that is what was sent. */
    save(since, name, rev, text) {
        return this.#isGone(since) ? null : this.put(name, rev, text);
    }

    put(name, rev, text) {
        const now = this.ctx.storage.kv.get(`list:${name}`) ?? { rev: 0, text: null };
        if (now.rev !== rev) return { saved: false, ...now };
        const next = { rev: rev + 1, text };
        this.ctx.storage.kv.put(`list:${name}`, next);
        return { saved: true, ...next };
    }

    /** What Company Watch keeps: {rev, text}, or null as above. The browser never gets it with the other lists. See company_watch.js. */
    watched(since) { return this.#isGone(since) ? null : this.ctx.storage.kv.get("watch") ?? { rev: 0, text: null }; }

    /** The same for its emails, which go on when somebody signed out everywhere. */
    watchedByMail() { const { kv } = this.ctx.storage; return kv.get("blocked") === true || kv.get("gone") ? null : kv.get("watch") ?? { rev: 0, text: null }; }

    watch(since, rev, text) {
        const now = this.watched(since);
        if (!now || now.rev !== rev) return now && { saved: false, ...now };
        const next = { rev: rev + 1, text };
        this.ctx.storage.kv.put("watch", next);
        return { saved: true, ...next };
    }

    /** How many more tables this person may download in the month, after this one. Below zero if there was none left, and null as above. See tables.js. */
    take(since, month, table, most) {
        if (this.#isGone(since)) return null;
        const kept = this.ctx.storage.kv.get("tables"), had = kept?.month === month ? kept.had : [];
        if (had.includes(table)) return most - had.length;
        if (had.length >= most) return -1;
        this.ctx.storage.kv.put("tables", { month, had: [...had, table] });
        return most - had.length - 1;
    }

    /** How many more companies this person may open in the tool Share Dilution Risk today, after these. Only their number is kept, not which. Below zero and null as above. */
    opened(since, day, count, most, what = "ratings") {
        if (this.#isGone(since)) return null;
        const kept = this.ctx.storage.kv.get(what), had = kept?.day === day ? kept.had : 0;
        if (had + count > most) return -1;
        this.ctx.storage.kv.put(what, { day, had: had + count });
        return most - had - count;
    }

    /** {month, had}: the tables that this person downloaded in the month they last did, or null as above. */
    taken(since) {
        return this.#isGone(since) ? null : this.ctx.storage.kv.get("tables") ?? { month: "", had: [] };
    }

    /** Whether they pressed Sign Out Everywhere, or an admin did, after this browser signed in. */
    wasSignedOut(since) { return since <= (this.ctx.storage.kv.get("out") ?? 0); }

    /** For an admin: everything that is kept, also of somebody who is blocked. */
    look() {
        const lists = Object.fromEntries([...this.ctx.storage.kv.list({ prefix: "list:" })].map(([name, list]) => [name.slice(5), list]));
        return { lists, tables: this.ctx.storage.kv.get("tables") ?? null, watch: this.ctx.storage.kv.get("watch") ?? null };
    }

    /** For the nightly copy (copies.js): everything that would be missed if this store were lost, or null if the account was deleted. gone is there if the same person has a new one. */
    copy() {
        const { kv } = this.ctx.storage, kept = this.look();
        if (kv.get("gone") && !Object.keys(kept.lists).length && !kept.watch) return null;
        return { ...kept, ...Object.fromEntries(["out", "blocked", "home", "partner", "gone"].map((name) => [name, kv.get(name) ?? null])) };
    }

    /** Puts a copy back, as a change that every browser then takes over. A list that the copy doesn't have stays. lost: only into a store that has nothing, and then with who is blocked or joined. */
    async bringBack(copy, now, lost = false) {
        const { kv } = this.ctx.storage;
        if (!lost && this.home()) return false; // a joined account has its lists in the other one
        if (lost && [...kv.list({ limit: 1 })].length) return false;
        for (const [name, { rev, text }] of Object.entries(copy.lists)) kv.put(`list:${name}`, { rev: Math.max(rev, kv.get(`list:${name}`)?.rev ?? 0) + 1, text });
        if (copy.watch) kv.put("watch", { rev: Math.max(copy.watch.rev, kv.get("watch")?.rev ?? 0) + 1, text: copy.watch.text });
        if (!lost) return true;
        for (const name of ["out", "blocked", "home", "partner", "tables"]) if (copy[name]) kv.put(name, copy[name]);
        if (copy.home) await this.ctx.storage.setAlarm(Math.max(copy.home.since * 1000 + KEEP, now * 1000)); // its old lists go when they would have
        return true;
    }

    /** Whoever signed in up to now has to do it again. */
    signOut(now) { this.ctx.storage.kv.put("out", now); }

    /** Keeps somebody out who is still signed in. Auth0 keeps them from signing in again. */
    block(on) { on ? this.ctx.storage.kv.put("blocked", true) : this.ctx.storage.kv.delete("blocked"); }

    /** Removes everything. Another browser can still be signed in to the deleted account, and must not bring its lists back. */
    async forget(now) { // with "home" and "partner" too
        await this.ctx.storage.deleteAll();
        this.ctx.storage.kv.put("gone", now);
        await this.ctx.storage.setAlarm(Date.now() + REMEMBER);
    }

    alarm() {
        const home = this.ctx.storage.kv.get("home");
        this.ctx.storage.kv.delete("gone"); // and no list, as the same person may have a new account by now
        if (!home) return;
        this.#empty();
        this.ctx.storage.kv.put("home", { ...home, empty: true });
    }

    // Joining with another account, see join.js. now is in seconds, and the browser that asks gets a new cookie of that same second

    home() { return this.ctx.storage.kv.get("home") ?? null; }
    partner() { return this.ctx.storage.kv.get("partner") ?? null; }
    /** Whether the lists that this account had when it was joined are still here. */
    keepsOld() { return !this.home()?.empty; }

    /** This account's sign-in opens that one from now on. False if something changed since revs, {list: number}. */
    async goInto(id, now, revs) {
        if (!this.#mayJoin(revs)) return false;
        this.ctx.storage.kv.put("home", { id, since: now });
        this.signOut(now - 1);
        await this.ctx.storage.setAlarm(Date.now() + KEEP);
        return true;
    }

    /** That one's sign-in opens this account too, with these lists. False as above. */
    takeIn(id, now, revs, lists, tables, watch) {
        if (!this.#mayJoin(revs)) return false;
        for (const [name, text] of Object.entries(lists)) this.put(name, revs[name], text);
        if (tables) this.ctx.storage.kv.put("tables", tables);
        if (watch) this.ctx.storage.kv.put("watch", { rev: (this.ctx.storage.kv.get("watch")?.rev ?? 0) + 1, text: watch });
        this.ctx.storage.kv.put("partner", { id, since: now });
        this.signOut(now - 1);
        return true;
    }

    /** An account of its own again, with the lists it had, or with those of from (look() of the other one). */
    async comeBack(now, from = null) {
        if (from) {
            this.#empty();
            for (const [name, { text }] of Object.entries(from.lists)) this.ctx.storage.kv.put(`list:${name}`, { rev: 1, text });
            if (from.tables) this.ctx.storage.kv.put("tables", from.tables);
            if (from.watch) this.ctx.storage.kv.put("watch", { rev: 1, text: from.watch.text });
        }
        this.ctx.storage.kv.delete("home");
        this.signOut(now - 1);
        await this.ctx.storage.deleteAlarm();
    }

    letGo(now) {
        this.ctx.storage.kv.delete("partner");
        this.signOut(now - 1);
    }

    #empty() {
        for (const [name] of [...this.ctx.storage.kv.list({ prefix: "list:" })]) this.ctx.storage.kv.delete(name);
        this.ctx.storage.kv.delete("tables");
        this.ctx.storage.kv.delete("watch");
    }

    #mayJoin(revs) {
        const { kv } = this.ctx.storage;
        return kv.get("blocked") !== true && !this.home() && !this.partner() && Object.entries(revs).every(([name, rev]) => (kv.get(`list:${name}`)?.rev ?? 0) === rev);
    }

    #isGone(since) {
        const { kv } = this.ctx.storage;
        return kv.get("blocked") === true || Boolean(this.home()) || since <= Math.max(kv.get("gone") ?? 0, kv.get("out") ?? 0);
    }
}
