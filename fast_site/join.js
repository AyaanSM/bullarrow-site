// One account for Google and email. Auth0 keeps two, even with the same address. A member who has shown that both are theirs can join
// them: from then on both ways to sign in open one store of lists, the one of the account they pressed it in. Auth0 isn't told.
//
//   /sign-in/join, /sign-in/separate      sign in once more, for joining the other way too (sign_in.js)
//   /account/join                         GET: whether they are joined, or what would come from the other account. POST: join them
//   /account/separate                     POST: two accounts again
//
// The same address isn't proof, as anybody can choose a password for an address that isn't theirs and wait. So both sign-ins must be from
// the last minutes and in one browser, and both addresses confirmed. Every other browser is then signed out of both accounts.
//
// The account that was added keeps its own lists for 30 days (lists_store.js), so that separating brings them back as they were. Its store
// says where it went ("home"), and the other one who came ("partner"). Only if both say so are they joined: a stop halfway changes nothing.

import { joinAlerts } from "./alerts.js";
import { contents, joined, NAMES, overOf, plain } from "./lists.js";
import { hasAdminsAddress, seconds, storeOf, wayOf } from "./sign_in.js";
import { A_MONTH } from "./tables.js";
import { isOwner } from "./visitors.js";

export const JOIN_FOR = 15 * 60; // seconds from the first of the two sign-ins to pressing Join
const OPEN_TO = "admins"; // "admins" is for trying it: only who has an admin's address or the owner's cookie sees it. "members" is everybody

export const mayJoin = async (request, env, user) => Boolean(env.LISTS) && ((env.JOIN_OPEN_TO ?? OPEN_TO) === "members" || hasAdminsAddress(env, user) || await isOwner(request, env));

/** The account that somebody gets into with this sign-in: its own, or the one it was joined to. */
export async function homeOf(env, id) {
    const store = storeOf(env, { id }), home = await store?.home();
    if (!home) return id;
    if ((await storeOf(env, { id: home.id }).partner())?.id === id) return home.id;
    await store.comeBack(seconds()); // the other one never heard of it, or was deleted
    return id;
}

/** [the account with the lists, the sign-in that was added to it, if there is one]. id is either of them. */
export async function bothOf(env, id) {
    if (!env.LISTS) return [id];
    const main = await homeOf(env, id), partner = await storeOf(env, { id: main }).partner();
    return partner && (await storeOf(env, { id: partner.id }).home())?.id === main ? [main, partner.id] : [main];
}

const sameAddress = (one, other) => Boolean(one.email) && one.email.toLowerCase() === other.email?.toLowerCase();
/** Why these two can't be joined, or null. */
export function refusal(user, other) {
    if (wayOf(other.id) === wayOf(user.as ?? user.id)) return "same";
    if (!sameAddress(user, other)) return "address";
    return user.verified === true && other.verified === true ? null : "confirm";
}

const revsOf = (lists) => Object.fromEntries(NAMES.map((name) => [name, lists[name]?.rev ?? 0]));

// Both accounts' lists put together, or {over}: what there is too much of
async function together(env, main, added) {
    const [here, there] = await Promise.all([main, added].map((id) => storeOf(env, { id }).look())), lists = {};
    for (const name of NAMES) {
        const [mine, theirs] = [here, there].map((all) => plain(name, all.lists[name]?.text ?? null));
        if (theirs === null || theirs === mine) continue;
        const both = mine === undefined || theirs === undefined ? null : joined(name, null, theirs, mine);
        if (!both) return { over: overOf(name, theirs, mine) };
        lists[name] = both.text;
    }
    const watched = [here, there].map(({ watch }) => JSON.parse(watch?.text ?? "[]")), mine = new Set(watched[0].map((one) => one.t)); // Company Watch: what this account says of a company stays
    const month = new Date().toISOString().slice(0, 7), had = [...new Set([here, there].flatMap(({ tables }) => (tables?.month === month ? tables.had : [])))].slice(0, A_MONTH);
    return { lists, tables: had.length ? { month, had } : null, watch: watched[1].length ? JSON.stringify([...watched[0], ...watched[1].filter((one) => !mine.has(one.t))]) : null, revs: [revsOf(here.lists), revsOf(there.lists)], holds: there.lists };
}

/** What the Account page says about it. ready is what the cookie for joining holds, if there is one. */
export async function aboutJoining(request, env, user, ready) {
    if (!env.LISTS) return { open: false };
    const [main, added] = await bothOf(env, user.id), store = storeOf(env, { id: main });
    if (added) return { open: true, joined: { since: (await store.partner()).since, old: await storeOf(env, { id: added }).keepsOld(), here: (user.as ?? user.id) === added } };
    if (!await mayJoin(request, env, user)) return { open: false };
    if (ready?.main !== user.id) return { open: true };
    const { over, holds } = await together(env, main, ready.added);
    const found = over ? [] : contents(holds), stocks = new Set(found.filter((one) => one.kind === "watchlist").flatMap((one) => one.tickers));
    return { open: true, ready: over ? { over } : { portfolios: found.filter((one) => one.kind === "portfolio").length, watched: stocks.size } };
}

/** Joins them. {done: true}, {over}, or {error}. */
export async function join(env, { main, added }) {
    const now = seconds(), both = await together(env, main, added), [mine, theirs] = [main, added].map((id) => storeOf(env, { id }));
    if (both.over) return { over: both.over };
    if (!await theirs.goInto(main, now, both.revs[1])) return { error: "changed" };
    let taken = false;
    try {
        taken = await mine.takeIn(added, now, both.revs[0], both.lists, both.tables, both.watch);
    } finally {
        if (!taken) await theirs.comeBack(now);
    }
    if (!taken) return { error: "changed" }; // another browser saved something at that moment
    await joinAlerts(env, added, main, now).catch((error) => console.error(`Emails of a joined account: ${error.message}`));
    return { done: true };
}

/** Two accounts again. The added one gets its own lists back, or after 30 days a copy of what both have now. */
export async function separate(env, id) {
    const [main, added] = await bothOf(env, id), now = seconds();
    if (!added) return false;
    const [mine, theirs] = [main, added].map((one) => storeOf(env, { id: one }));
    await theirs.comeBack(now, await theirs.keepsOld() ? null : await mine.look());
    await mine.letGo(now);
    return true;
}
