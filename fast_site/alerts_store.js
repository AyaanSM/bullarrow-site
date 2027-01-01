// Who gets emails about their stocks, and what was in the news before. One store (a Durable Object) for the whole site, as the lists of
// accounts are each in a store of their own that can't be counted through.
//
// Kept about a member: the id of the account, the email address, since when and which kind they want, and the time and day of the last look.
// Their stocks aren't copied: each morning they are read from the account's own store. privacy_view.py says all this to members.
//
// The emails of Company Watch (company_watch.js) go out in the same hours. Kept for them: the id of the account, its address, and
// which warnings were known already.
//
// own-news.json has the past days' news of every company (alert_news.py). A line that wasn't there before is new. Who turned emails on
// yesterday gets what is new since then, and a morning that failed is made up for by the next one.

import { DurableObject } from "cloudflare:workers";
import { openTo } from "./alerts.js";
import { askOf, FROM, mailOf, SITE, WARNINGS } from "./alerts_mail.js";
import { grave, known, mailAbout } from "./company_watch_data.js";
import { isAdminsAddress } from "./sign_in.js";

const HOUR = 7, LAST_HOUR = 9; // in New York. Starts between them finish what an earlier one didn't
const DAYS = ["Tue", "Wed", "Thu", "Fri", "Sat"]; // the mornings after a trading day
const AT_ONCE = 400; // members in one start. There are 18 starts in a morning
const REMEMBER = 40 * 864e5; // ms, for lines, which leave the file after 10 days
const TRIES = 3; // emails in a row that an address didn't take
const ASK_AGAIN = 10 * 60_000; // ms between two emails that ask whether an address is theirs
const REFUSED = ["E_RECIPIENT_SUPPRESSED"], FAILED = ["E_DELIVERY_FAILED", "E_VALIDATION_ERROR"]; // about one address. Everything else is about us

const inNewYork = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", weekday: "short", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" });
const clock = (now) => Object.fromEntries(inNewYork.formatToParts(now).map(({ type, value }) => [type, value]));
const newKey = () => [...crypto.getRandomValues(new Uint8Array(32))].map((byte) => byte.toString(16).padStart(2, "0")).join("");

/** The tickers in an account's lists, all portfolios and the Watchlist together. */
export function tickersIn(lists) {
    const read = (name) => { try { return JSON.parse(lists[name]?.text ?? "null"); } catch { return null; } };
    const lots = read("portfolio")?.lots, watched = read("watchlist");
    return [...new Set([...(Array.isArray(lots) ? lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(watched) ? watched : [])])].filter((ticker) => typeof ticker === "string");
}

export class Alerts extends DurableObject {
    constructor(state, env) {
        super(state, env);
        this.sql = state.storage.sql;
        this.sql.exec("CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, email TEXT, kind TEXT, since INTEGER, key TEXT, owner INTEGER, confirmed INTEGER, asked INTEGER, looked INTEGER, day TEXT, failed INTEGER)");
        this.sql.exec("CREATE TABLE IF NOT EXISTS lines (id TEXT PRIMARY KEY, seen INTEGER)");
        this.sql.exec("CREATE TABLE IF NOT EXISTS watchers (id TEXT PRIMARY KEY, email TEXT, told TEXT, day TEXT)");
    }

    now() { return Date.now(); } // a test has its own

    #member(id) { return this.sql.exec("SELECT * FROM members WHERE id = ?", id).toArray()[0]; }

    about(id) {
        const found = this.#member(id);
        return found ? { on: true, kind: found.kind, waiting: !found.confirmed } : { on: false };
    }

    /** since is when they signed in, in seconds: an account that was deleted after that has no lists. known: Google has checked the address. */
    async turnOn({ id, email, kind, since, owner, known }) {
        const before = this.#member(id), now = this.now();
        if (before) this.sql.exec("UPDATE members SET kind = ?, since = MAX(since, ?) WHERE id = ?", kind, since, id);
        else {
            if (!email) throw new Error("the account has no address");
            await this.#look(now); // what is there already is no news to them
            this.sql.exec("INSERT OR IGNORE INTO members VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, '', 0)", id, email, kind, since, newKey(), owner ? 1 : 0, known ? 1 : 0, now);
        }
        const member = this.#member(id);
        if (member.confirmed || now - member.asked < ASK_AGAIN) return;
        this.sql.exec("UPDATE members SET asked = ? WHERE id = ?", now, id);
        await this.env.EMAIL.send({ from: FROM, to: member.email, ...askOf(`${SITE}/emails/confirm?key=${member.key}`, this.env.POSTAL_ADDRESS) });
        this.#count();
    }

    confirm(key) { return this.sql.exec("UPDATE members SET confirmed = 1 WHERE key = ? RETURNING id", key).toArray().length > 0; }
    stop(key) { this.sql.exec("DELETE FROM members WHERE key = ?", key); }
    forget(id) { this.sql.exec("DELETE FROM members WHERE id = ?", id); this.forgetWatch(id); }
    keep(id, since) { this.sql.exec("UPDATE members SET since = MAX(since, ?) WHERE id = ?", since, id); }
    join(from, to, since) {
        if (this.#member(to)) this.sql.exec("DELETE FROM members WHERE id = ?", from);
        else this.sql.exec("UPDATE members SET id = ? WHERE id = ?", to, from);
        this.keep(to, since);
        if (this.#watcher(to)) this.forgetWatch(from);
        else this.sql.exec("UPDATE watchers SET id = ? WHERE id = ?", to, from);
    }

    /** Notes which lines are new, and gives {ticker: [company, lines]}. */
    async #look(now) {
        const answer = await this.env.ASSETS.fetch(new URL("/own-news.json", SITE));
        if (answer.status !== 200) throw new Error(`the news file answered ${answer.status}`);
        const { news } = await answer.json();
        for (const [, lines] of Object.values(news)) for (const [id] of lines) this.sql.exec("INSERT OR IGNORE INTO lines VALUES (?, ?)", id, now);
        this.sql.exec("DELETE FROM lines WHERE seen < ?", now - REMEMBER);
        return news;
    }

    /** What a member's stocks have in the news as [[ticker, company, lines]], or null if the account is gone. fresh(id) says whether a line counts. */
    async #newsOf(member, news, fresh) {
        const lists = await this.env.LISTS.get(this.env.LISTS.idFromName(member.id)).all(member.since);
        if (!lists) return null;
        return tickersIn(lists).filter((ticker) => Object.hasOwn(news, ticker)).map((ticker) => {
            const [name, lines] = news[ticker];
            return [ticker, name, lines.filter(([id, kind]) => (member.kind === "all" || WARNINGS.includes(kind)) && fresh(id))];
        }).filter(([, , lines]) => lines.length);
    }

    async #send(member, found, note, example = false) {
        const stop = `${SITE}/emails/stop?key=${member.key}`;
        await this.env.EMAIL.send({
            from: FROM, to: member.email, ...mailOf(found, { stop, postal: this.env.POSTAL_ADDRESS, note, example }),
            headers: { "List-Unsubscribe": `<${stop}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" },
        });
        this.#count();
    }

    /** How many emails went out this month, for the admins. */
    sent() { const kept = this.ctx.storage.kv.get("sent"); return kept?.month === new Date(this.now()).toISOString().slice(0, 7) ? kept.number : 0; }

    #count() { this.ctx.storage.kv.put("sent", { month: new Date(this.now()).toISOString().slice(0, 7), number: this.sent() + 1 }); }

    /** Runs every ten minutes. From 7:00 to 9:59 in New York it writes to everybody who wasn't looked at yet that morning. */
    async morning() {
        const now = this.now(), { weekday, year, month, day, hour } = clock(now), today = `${year}-${month}-${day}`;
        if (!DAYS.includes(weekday) || Number(hour) < HOUR || Number(hour) > LAST_HOUR || this.busy) return;
        const waiting = this.sql.exec("SELECT * FROM members WHERE confirmed = 1 AND day <> ? AND (owner = 1 OR ? = 'members') LIMIT ?", today, openTo(this.env), AT_ONCE).toArray();
        if (!waiting.length) return;
        this.busy = true; // or a slow start and the next one would both write to somebody
        try {
            const news = await this.#look(now), seen = new Map(this.sql.exec("SELECT id, seen FROM lines").toArray().map((line) => [line.id, line.seen]));
            let sent = 0;
            for (const member of waiting) {
                const found = await this.#newsOf(member, news, (id) => seen.get(id) > member.looked);
                if (!found) { this.forget(member.id); continue; }
                if (found.length && !this.#member(member.id)) continue; // they stopped a moment ago
                // Before it is sent, so that nobody ever gets the same email twice
                this.sql.exec("UPDATE members SET day = ?, looked = ? WHERE id = ?", today, now, member.id);
                if (!found.length) continue;
                try {
                    await this.#send(member, found);
                    this.sql.exec("UPDATE members SET failed = 0 WHERE id = ?", member.id);
                    sent += 1;
                } catch (error) {
                    if (REFUSED.includes(error.code) || (FAILED.includes(error.code) && member.failed + 1 >= TRIES)) { this.forget(member.id); continue; }
                    const theirs = FAILED.includes(error.code); // tomorrow again, with today's news too
                    this.sql.exec("UPDATE members SET day = ?, looked = ?, failed = failed + ? WHERE id = ?", theirs ? today : member.day, member.looked, theirs ? 1 : 0, member.id);
                    if (!theirs) throw new Error(`Emails stopped after ${sent}: ${error.code ?? error.message}`); // the next start goes on
                }
            }
            console.log(`Emails: ${sent} sent, ${waiting.length} looked at`);
        } finally {
            this.busy = false;
        }
    }

    /** For trying it: the past days' news of their own stocks at once, or an example. Gives "sent", "example" or what went wrong. */
    async sendNow(id) {
        const member = this.#member(id);
        if (!member?.confirmed) return "off";
        const news = await this.#look(this.now()), found = await this.#newsOf(member, news, () => true) ?? [], shown = found.length ? found : this.#exampleIn(news);
        if (!shown.length) return "no news";
        try {
            await this.#send(member, shown, found.length ? "You asked for this one. It has the past ten days." : "An example, as your stocks had no news in the past ten days.", !found.length);
            return found.length ? "sent" : "example";
        } catch (error) {
            console.error(`Emails: ${error.code ?? error.message}`);
            return error.code ?? "failed";
        }
    }

    // ------------------------------------------------------------ Company Watch

    #watcher(id) { return this.sql.exec("SELECT * FROM watchers WHERE id = ?", id).toArray()[0]; }

    watches(id) { return Boolean(this.#watcher(id)); }
    forgetWatch(id) { this.sql.exec("DELETE FROM watchers WHERE id = ?", id); }

    /** {list, found}: a watcher's companies and their serious warnings, or null if the account is gone. */
    async #graveOf(data, id) {
        const kept = await this.env.LISTS.get(this.env.LISTS.idFromName(id)).watchedByMail();
        if (!kept) return null;
        const list = JSON.parse(kept.text ?? "[]");
        return { list, found: grave(data, list) };
    }

    async turnOnWatch({ id, email }) {
        const data = await known(this.env), now = data && email && await this.#graveOf(data, id);
        if (!now) throw new Error("Company Watch can't send emails");
        // What the page shows them already is no news
        this.sql.exec("INSERT INTO watchers VALUES (?, ?, ?, '') ON CONFLICT (id) DO UPDATE SET email = excluded.email", id, email, JSON.stringify(now.found.map((one) => one.id)));
    }

    /** From 7:00 to 9:59 in New York, for whoever wasn't looked at yet that morning. Only an admin's own address ever gets one. */
    async watchMorning() {
        const { weekday, year, month, day, hour } = clock(this.now()), today = `${year}-${month}-${day}`;
        if (!DAYS.includes(weekday) || Number(hour) < HOUR || Number(hour) > LAST_HOUR) return;
        const waiting = this.sql.exec("SELECT * FROM watchers WHERE day <> ?", today).toArray(), data = waiting.length ? await known(this.env) : null;
        if (!data) return;
        for (const one of waiting) {
            const now = await this.#graveOf(data, one.id);
            if (!now || !isAdminsAddress(this.env, one.email)) { this.forgetWatch(one.id); continue; }
            // A warning from before the company was put on the list was on the page when that happened
            const told = JSON.parse(one.told), added = new Map(now.list.map((it) => [it.t, it.on])), news = now.found.filter(({ id, company, notice: [filed] }) => !told.includes(id) && (!filed || filed >= added.get(company.t)));
            // Before it is sent, so that nobody ever gets the same email twice
            this.sql.exec("UPDATE watchers SET day = ?, told = ? WHERE id = ?", today, JSON.stringify(now.found.map(({ id }) => id)), one.id);
            if (!news.length) continue;
            try {
                await this.env.EMAIL.send({ to: one.email, ...mailAbout(data, news, now.list.length) });
                this.#count();
            } catch (error) {
                this.sql.exec("UPDATE watchers SET day = ?, told = ? WHERE id = ?", one.day, one.told, one.id); // the next start tries again
                throw new Error(`An email of Company Watch wasn't sent: ${error.code ?? error.message}`);
            }
        }
    }

    /** For trying it: every serious warning on the list at once. Gives "sent", "nothing", "off" or what went wrong. */
    async sendWatch(id) {
        const one = this.#watcher(id), data = one && await known(this.env), now = data && await this.#graveOf(data, one.id);
        if (!now || !isAdminsAddress(this.env, one.email)) return "off";
        if (!now.found.length) return "nothing";
        try {
            await this.env.EMAIL.send({ to: one.email, ...mailAbout(data, now.found, now.list.length, "You asked for this one. It has every serious warning on your list, not only new ones.") });
            this.#count();
            return "sent";
        } catch (error) {
            console.error(`Company Watch: ${error.code ?? error.message}`);
            return error.code ?? "failed";
        }
    }

    async example() { return this.#exampleIn(await this.#look(this.now())); }

    /** One company with a warning and one with results, those with most to say. */
    #exampleIn(news) {
        const all = Object.entries(news).map(([ticker, [name, lines]]) => [ticker, name, lines]);
        const best = (kind, but) => all.filter(([ticker, , lines]) => ticker !== but && lines.some((line) => line[1] === kind)).sort((one, other) => says(other, kind) - says(one, kind))[0];
        const says = ([, , lines], kind) => lines.filter((line) => line[1] === kind).reduce((sum, line) => sum + line[3].length + line[4].length, 0);
        const warned = best("warning"), reported = best("results", warned?.[0]);
        return [warned, reported].filter(Boolean);
    }
}
