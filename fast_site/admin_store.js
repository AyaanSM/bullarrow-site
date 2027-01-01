// What the site's admins did: when, who, what, and with which account. An entry has a short name for the account (codeOf in sign_in.js) and
// neither its address nor anything that was in it, so the log says nothing about a person whose account is gone.

import { DurableObject } from "cloudflare:workers";

const KEEP = 365 * 864e5, SOON = 30 * 864e5; // ms
const SAME_LOOK = 3600_000; // ms in which going through the list of accounts again is one entry
const SHOWN = 100;

export class AdminLog extends DurableObject {
    constructor(state, env) {
        super(state, env);
        this.sql = state.storage.sql;
        this.sql.exec("CREATE TABLE IF NOT EXISTS log (id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER, admin TEXT, what TEXT, account TEXT, done INTEGER)");
    }

    /** Written before anything is shown or changed. Gives the number of the entry. */
    async begin(admin, what, account = "") {
        const now = Date.now();
        if (what === "list") {
            const same = this.sql.exec("SELECT id FROM log WHERE admin = ? AND what = 'list' AND at > ?", admin, now - SAME_LOOK).toArray()[0];
            if (same) return same.id;
        }
        if (await this.ctx.storage.getAlarm() === null) await this.ctx.storage.setAlarm(now + SOON);
        return this.sql.exec("INSERT INTO log (at, admin, what, account, done) VALUES (?, ?, ?, ?, 0) RETURNING id", now, admin, what, account).one().id;
    }

    finish(id) { this.sql.exec("UPDATE log SET done = 1 WHERE id = ?", id); }

    /** The newest entries, of one account or of all. */
    all(account = null) {
        return this.sql.exec("SELECT at, admin, what, account, done FROM log WHERE ?1 IS NULL OR account = ?1 ORDER BY id DESC LIMIT ?2", account, SHOWN).toArray();
    }

    async alarm() {
        this.sql.exec("DELETE FROM log WHERE at < ?", Date.now() - KEEP);
        if (this.sql.exec("SELECT 1 FROM log LIMIT 1").toArray().length) await this.ctx.storage.setAlarm(Date.now() + SOON);
    }
}
