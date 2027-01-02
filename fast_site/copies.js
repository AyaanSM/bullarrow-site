// A copy of every account with its lists, once a day, so that a mistake in the site's own code can't lose them for good.
//
// Each night Auth0 names the accounts, a few at a time, and each one's store gives what it keeps. Both go into the private storage as
// people/DAY/CODE.json. The code (codeOf in sign_in.js) says nothing about whose it is. Passwords aren't in it: Auth0 never shows them.
//
// Copies go after KEEP days, and at once when somebody deletes their account. They don't open to the key of backups.js, which only reads
// records/. Only an admin can bring one back (admin.js), and that is in their log. privacy_view.py says all this to members.

import { codeOf, managed, seconds, storeOf } from "./sign_in.js";

export const COPIES_SINCE = "2027-01-04"; // the first copy. privacy_view.py names the same day, and is online before it
const FOLDER = "people/", KEEP = 30; // days
const HOURS = [8, 13]; // in UTC, the night in America. Starts after the first one go on where it stopped
const AT_ONCE = 200, TOGETHER = 20; // accounts in one start, and at the same time
const A_PAGE = 100, FIRST = 1000; // Auth0 gives no more than the first 1,000 of a list
const FIELDS = "user_id,name,email,email_verified,created_at";

const nowOf = (env) => (env.NOW ? Number(env.NOW) : Date.now());
const dayOf = (time) => new Date(time).toISOString().slice(0, 10);
const keysOf = (day, code) => [`${FOLDER}${day}/${code}.json`, `${FOLDER}${day}/${code}-before.json`]; // the second is from just before a copy was brought back
const runOf = (day) => `${FOLDER}${day}/_run.json`;
const read = async (env, key) => (await env.BACKUPS.get(key))?.json() ?? null;
const isDay = (day) => /^\d{4}-\d\d-\d\d$/.test(day ?? "");

async function daysOf(env) {
    const found = await env.BACKUPS.list({ prefix: FOLDER, delimiter: "/" }); // never more than about 30
    return found.delimitedPrefixes.map((one) => one.slice(FOLDER.length, -1)).filter(isDay).sort();
}

async function removeOld(env, now) {
    const first = dayOf(now - KEEP * 864e5);
    for (const day of await daysOf(env)) {
        if (day >= first) continue;
        for (let found; !found || found.truncated;) {
            found = await env.BACKUPS.list({ prefix: `${FOLDER}${day}/` });
            if (found.objects.length) await env.BACKUPS.delete(found.objects.map((one) => one.key));
        }
    }
}

// What is kept for one account. Somebody can delete it in the same moment: then its store says so, and the copy goes again
async function keep(env, key, about) {
    const store = storeOf(env, { id: about.id }), kept = await store.copy();
    if (!kept) return false;
    await env.BACKUPS.put(key, JSON.stringify({ ...about, kept }));
    if ((await store.copy())?.gone === kept.gone) return kept;
    await env.BACKUPS.delete(key);
    return false;
}

/** The night's copies, if it is time. A start that finds them all made does nothing. */
export async function copyPeople(env) {
    const now = nowOf(env), day = dayOf(now), hour = new Date(now).getUTCHours();
    if (!env.BACKUPS || !env.LISTS || !env.AUTH0_DELETE_CLIENT_ID) return;
    if (!(day >= (env.COPIES_SINCE ?? COPIES_SINCE)) || hour < HOURS[0] || hour > HOURS[1]) return;
    const run = await read(env, runOf(day)) ?? { from: "2020-01-01", page: 0, accounts: 0, lists: 0, failed: 0, done: false };
    if (run.done) return;
    await removeOld(env, now); // first, so that they also go when Auth0 doesn't answer
    for (let taken = 0; taken < AT_ONCE && !run.done; taken += A_PAGE) {
        const found = await managed(env, `users?${new URLSearchParams({ per_page: A_PAGE, page: run.page, sort: "created_at:1", fields: FIELDS, include_fields: "true", include_totals: "true", search_engine: "v3", q: `created_at:[${run.from} TO *]` })}`);
        if (!found.ok) throw new Error(`Copies: Auth0 answered ${found.status}`);
        const { users } = await found.json();
        for (let at = 0; at < users.length; at += TOGETHER) {
            const done = await Promise.allSettled(users.slice(at, at + TOGETHER).map(async (one) => {
                const [key] = keysOf(day, await codeOf(one.user_id));
                return keep(env, key, { id: one.user_id, name: one.name ?? "", email: one.email ?? "", verified: one.email_verified === true, joined: one.created_at });
            }));
            run.accounts += done.filter((one) => one.value).length;
            run.lists += done.filter((one) => one.value && Object.values(one.value.lists).some(({ text }) => text)).length;
            const failed = done.filter((one) => one.status === "rejected"); // one account must not stop the others
            run.failed += failed.length;
            if (failed.length) console.error(`Copies: ${failed.length} failed, such as ${failed[0].reason.message}`); // never with anything about a person
        }
        run.page += 1;
        if (users.length < A_PAGE) run.done = true;
        else if (run.page * A_PAGE >= FIRST) { // on from the day of the last one. Those of that day are copied twice, and counted so
            const from = users.at(-1).created_at.slice(0, 10);
            if (from === run.from) throw new Error("Copies: more than 1,000 accounts from one day");
            Object.assign(run, { from, page: 0 });
        }
        await env.BACKUPS.put(runOf(day), JSON.stringify({ ...run, at: now }));
    }
}

/** Removes every copy of these accounts. */
export async function forgetCopies(env, ids) {
    if (!env.BACKUPS) return;
    const codes = await Promise.all(ids.map(codeOf)), keys = (await daysOf(env)).flatMap((day) => codes.flatMap((code) => keysOf(day, code)));
    for (let at = 0; at < keys.length; at += 1000) await env.BACKUPS.delete(keys.slice(at, at + 1000)); // it takes no more at once
}

/** For the admins' page: how many nights are kept, and the newest one that began: {day, at, accounts, lists: how many of them have any, failed, done}. fewer: less than half as many have lists as the night before, so some may be lost. */
export async function aboutCopies(env) {
    if (!env.BACKUPS) return null;
    const since = env.COPIES_SINCE ?? COPIES_SINCE, days = await daysOf(env), runs = await Promise.all(days.slice(-3).reverse().map(async (day) => ({ day, ...await read(env, runOf(day)) })));
    const [last, past] = runs.filter((run) => run.at);
    if (!last) return { since, days: 0, late: nowOf(env) > Date.parse(since) + 38 * 36e5 };
    const { day, at, accounts, lists, failed, done } = last, hours = (nowOf(env) - at) / 36e5;
    return { since, days: days.length, day, at, accounts, lists, failed, done, late: hours > 30 || (!done && hours > 1), fewer: Boolean(done && past?.done && past.lists > 3 && lists < past.lists / 2) };
}

/** The copies of one account, the newest first: [{day, before}]. before marks the one from just before another was brought back. */
export async function copiesOf(env, id) {
    if (!env.BACKUPS) return [];
    const code = await codeOf(id), all = (await daysOf(env)).reverse().flatMap((day) => keysOf(day, code).map((key, n) => ({ key, day, before: n === 1 })));
    const there = await Promise.all(all.map((one) => env.BACKUPS.head(one.key)));
    return all.filter((_, n) => there[n]).map(({ day, before }) => ({ day, before }));
}

/** Brings one account's lists back as they were that day. Those it has now are kept first, so that this can be undone. False if there is no such copy, or the account is gone. */
export async function bringBack(env, id, day, before = false) {
    if (!env.BACKUPS || !isDay(day)) return false;
    const code = await codeOf(id), copy = await read(env, keysOf(day, code)[before ? 1 : 0]);
    if (copy?.id !== id) return false;
    const store = storeOf(env, { id }), today = keysOf(dayOf(nowOf(env)), code)[1];
    if (!before && !await env.BACKUPS.head(today)) await keep(env, today, { ...copy, kept: undefined }); // the first of a day stays
    return store.bringBack(copy.kept, seconds());
}

/** After the whole storage was lost: gives every account that has nothing at all its lists of that day, some at a time. {after: where to go on, or null, back: how many got theirs}. */
export async function bringAllBack(env, day, after) {
    if (!env.BACKUPS || !isDay(day)) return null;
    const found = await env.BACKUPS.list({ prefix: `${FOLDER}${day}/`, limit: AT_ONCE, ...(after && { cursor: after }) }), keys = found.objects.map((one) => one.key).filter((key) => !/(_run|-before)\.json$/.test(key));
    let back = 0;
    for (let at = 0; at < keys.length; at += TOGETHER) {
        const done = await Promise.all(keys.slice(at, at + TOGETHER).map(async (key) => {
            const copy = await read(env, key);
            return copy ? storeOf(env, { id: copy.id }).bringBack(copy.kept, seconds(), true) : false;
        }));
        back += done.filter(Boolean).length;
    }
    return { back, after: found.truncated ? found.cursor : null };
}
