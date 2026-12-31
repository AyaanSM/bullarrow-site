// How many people came on each day, and nothing about any of them: only a day, what was counted, and a number. visitors.js decides
// what counts. One store (a Durable Object) holds it for the whole site.

import { DurableObject } from "cloudflare:workers";

const MOST_PAGES = 9000; // different pages in a day, more than the site has

export class Visitors extends DurableObject {
    constructor(state, env) {
        super(state, env);
        state.storage.sql.exec("CREATE TABLE IF NOT EXISTS counts (day TEXT, what TEXT, number INTEGER, PRIMARY KEY (day, what))");
    }

    /** One more for each [day, what]. */
    add(counts) {
        for (const [day, what] of counts) if (!what.startsWith("at.") || this.#hasRoom(day, what)) this.ctx.storage.sql.exec("INSERT INTO counts VALUES (?, ?, 1) ON CONFLICT (day, what) DO UPDATE SET number = number + 1", day, what);
    }

    // Whoever sends made-up addresses can't fill the store
    #hasRoom(day, what) {
        const { sql } = this.ctx.storage;
        return sql.exec("SELECT 1 FROM counts WHERE day = ? AND what = ?", day, what).toArray().length > 0 || sql.exec("SELECT COUNT(*) AS number FROM counts WHERE day = ? AND what LIKE 'at.%'", day).one().number < MOST_PAGES;
    }

    /** What was counted most from one day to another, such as "at.%" for the pages: [[what, number]] */
    most(like, from, to, limit) {
        return this.ctx.storage.sql.exec("SELECT what, SUM(number) AS number FROM counts WHERE what LIKE ? AND day >= ? AND day < ? GROUP BY what ORDER BY number DESC, what LIMIT ?", like, from, to, limit).toArray().map((one) => [one.what, one.number]);
    }

    /** How many people each post brought, and how many of them opened an account: {"instagram.name": [people, accounts]} */
    posts() {
        const out = {};
        for (const [at, kind] of ["from.", "joined."].entries()) for (const [what, number] of this.most(`${kind}%`, "0", "9", 10_000)) (out[what.slice(kind.length)] ??= [0, 0])[at] = number;
        return out;
    }

    /** {day: {what: number}}, without how often each page was opened. */
    all() {
        const days = {};
        for (const { day, what, number } of this.ctx.storage.sql.exec("SELECT * FROM counts WHERE what NOT LIKE 'at.%'")) (days[day] ??= {})[what] = number;
        return days;
    }
}
