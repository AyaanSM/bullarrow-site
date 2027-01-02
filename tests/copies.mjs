// The nightly copies of accounts, with real stores and a stand-in for Auth0. test_copies.py runs it.
//     node copies.mjs ADDRESS CASE [FOLDER FOR PICTURES]

import { createRequire } from "node:module";

const [address, name, pictures] = process.argv.slice(2);
const json = (path, body) => fetch(address + path, body && { method: "POST", body: JSON.stringify(body) }).then((answer) => answer.json());
const start = (at, more = "") => json(`/test/night?at=${at}${more}`), night = async (at) => { await start(at); return start(at); }; // the accounts of the other cases need a second one
const copies = (day = "") => json("/test/copies").then((all) => all.filter((one) => one.startsWith(`people/${day}`)));
const copy = (key) => json(`/test/copy?key=${key}`);
const person = (who, way = "google-oauth2") => ({ sub: `${way}|${name}-${who}`, name: who, email: `${who}.${name}@example.com`, email_verified: true });
const boss = { sub: "google-oauth2|boss", name: "Boss", email: "boss@example.com", email_verified: true };

async function signedIn(who) {
    const jar = {}, call = async (path, body) => {
        const answer = await fetch(new URL(path, address), { redirect: "manual", headers: { cookie: Object.entries(jar).map((one) => one.join("=")).join("; "), ...(body && { origin: address }) }, ...(body && { method: "POST", body: JSON.stringify(body) }) });
        for (const one of answer.headers.getSetCookie()) { const [key, value] = one.split(";")[0].split(/=(.*)/s); if (value) jar[key] = value; else delete jar[key]; }
        return answer;
    };
    const asked = new URL((await call(`/sign-in/${who.sub.startsWith("auth0") ? "email" : "google"}`)).headers.get("location")).searchParams;
    await call(`/callback?code=${encodeURIComponent(btoa(JSON.stringify({ ...who, nonce: asked.get("nonce") })))}&state=${asked.get("state")}`);
    const lists = () => call("/account/lists").then((answer) => (answer.ok ? answer.json() : answer.status)).then((found) => (found.lists ? Object.fromEntries(Object.entries(found.lists).map(([list, { text }]) => [list, JSON.parse(text)])) : found));
    const revOf = async (list) => (await (await call("/account/lists")).json()).lists[list]?.rev ?? 0;
    return { jar, call, lists, save: async (list, value) => (await call("/account/lists", { name: list, rev: await revOf(list), text: JSON.stringify(value) })).status, code: async () => (await (await call("/account/lists")).json()).who };
}
const later = () => new Promise((done) => setTimeout(done, 1100));
const mine = async (one, all) => { const code = await one.code(); return all.filter((key) => key.includes(code)).sort(); };

const cases = {
    // Only at night and from the day that the Privacy page names, a few hundred at a time
    async night() {
        const ann = await signedIn(person("ann"));
        await ann.save("watchlist", ["KO"]);
        await json("/test/people", { people: Array.from({ length: 230 }, (_, n) => ({ user_id: `auth0|many-${n}`, name: `M${n}`, email: `m${n}@example.com`, email_verified: false, created_at: `2026-12-2${n % 10}T00:00:00.000Z`, last_ip: "203.0.113.9" })) });
        await start("2027-01-03T08:00:00Z", "&off=1"); await start("2027-02-05T02:00:00Z");
        const before = (await copies()).length, runs = [];
        for (let n = 0; n < 3; n += 1) { await start("2027-02-05T08:10:00Z"); const { done, failed, accounts } = await copy("people/2027-02-05/_run.json"); runs.push([done, failed, accounts > 200]); }
        const all = await copies("2027-02-05"), [key] = await mine(ann, all), kept = await copy(key);
        return { before, runs, all: all.length === new Set(all).size && all.length > 231, kept: { id: kept.id, email: kept.email, text: kept.kept.lists.watchlist.text, ip: JSON.stringify(kept).includes("203.0.113") },
            named: all.some((one) => /ann|example|google/.test(one)), byKey: await Promise.all([`/backup/${key}`, "/backup?start=people/"].map((path) => fetch(address + path, { headers: { authorization: "Bearer copy-key" } }).then((answer) => answer.status))) };
    },
    // An account that is deleted leaves every copy, also while a night's copies are being made, and a new one of the same person is copied again
    async deleted() {
        const ann = await signedIn(person("ann")), bob = await signedIn(person("bob"));
        await ann.save("watchlist", ["KO"]); await bob.save("watchlist", ["NKE"]);
        await json("/test/old-copy?key=people/2027-01-31/old.json"); await json("/test/old-copy?key=people/2027-02-01/old.json"); // 31 and 30 days
        await night("2027-03-02T08:00:00Z"); await night("2027-03-03T08:00:00Z");
        const annsCode = await ann.code(), bobs = async () => (await mine(bob, await copies())).length, anns = async () => (await copies()).filter((key) => key.includes(annsCode)).length, was = [await anns(), await bobs()];
        const [gone] = await Promise.all([ann.call("/account/delete", {}), night("2027-03-04T08:00:00Z")]);
        const left = [gone.status, await anns(), await bobs()];
        await later();
        const again = await signedIn(person("ann"));
        const empty = await again.lists();
        await again.save("watchlist", ["AAPL"]);
        await night("2027-03-05T08:00:00Z");
        const [key] = await mine(again, await copies("2027-03-05"));
        return { was, left, empty, again: (await copy(key)).kept.lists.watchlist.text, old: [await copies("2027-01-31"), await copies("2027-02-01")] };
    },
    // An admin brings a copy back, and takes that back. Nobody else can
    async broughtBack() {
        const ann = await signedIn(person("ann")), admin = await signedIn(boss), id = person("ann").sub, ask = (one, more) => one.call("/admin/account", { id, do: "bring-back", ...more }).then((answer) => answer.status);
        await json("/test/now?at=" + Date.parse("2027-04-06T15:00:00Z"));
        await ann.save("watchlist", ["KO"]); await ann.save("portfolio", { lots: [{ ticker: "NKE", shares: 10, cost: null, date: null }] });
        await night("2027-04-06T08:00:00Z");
        await ann.save("watchlist", []); await ann.save("reasons", { KO: "x" });
        const others = [await ask(ann, { day: "2027-04-06" }), await ask(admin, { day: "2027-04-05" }), await ask(admin, { day: "../x" })];
        const done = await ask(admin, { day: "2027-04-06" }), back = await ann.lists(), known = await (await admin.call(`/admin/copies?id=${encodeURIComponent(id)}`)).json();
        const undone = await ask(admin, { day: "2027-04-06", before: true }), { watchlist } = await ann.lists();
        const { log } = await (await admin.call("/admin/log")).json(), { copies: about } = await (await admin.call("/admin/copies")).json();
        await json("/test/now");
        return { others, done, back, known: known.copies, undone, watchlist, log: log.slice(0, 2).map((one) => [one.what, one.done]), about: [about.day, about.done, about.failed, about.late, about.fewer] };
    },
    // Every store was lost: each account gets its lists, who is blocked stays out, and joined accounts stay joined. What somebody saved since then stays
    async lost() {
        const [ann, bob, cy] = [person("ann"), person("bob"), person("cy")], byMail = { ...person("ann", "auth0") }, admin = await signedIn(boss), people = await Promise.all([ann, bob, cy, byMail].map(signedIn));
        await people[0].save("watchlist", ["KO"]); await people[1].save("watchlist", ["NKE"]); await people[2].save("watchlist", ["AAPL"]); await people[3].save("watchlist", ["DIS"]);
        const joined = await json("/test/join", { main: ann.sub, added: byMail.sub });
        await admin.call("/admin/account", { id: cy.sub, do: "block" });
        await night("2027-05-06T08:00:00Z");
        for (const one of [ann, bob, cy, byMail]) await json(`/test/lose?id=${encodeURIComponent(one.sub)}`);
        await later();
        const bobs = await signedIn(bob), nothing = await bobs.lists();
        await bobs.save("watchlist", ["MSFT"]);
        let back = 0, after = null;
        do { const done = await (await admin.call("/admin/copies", { day: "2027-05-06", after })).json(); back += done.back; ({ after } = done); } while (after);
        const wrong = (await admin.call("/admin/copies", { day: "x" })).status, member = (await bobs.call("/admin/copies", { day: "2027-05-06" })).status;
        return { joined, nothing, back: back >= 3, ann: await (await signedIn(byMail)).lists(), bob: await bobs.lists(), cy: await (await signedIn(cy)).lists(), wrong, member };
    },
    // What an admin sees
    async page() {
        const { chromium } = createRequire(import.meta.url)("playwright"), browser = await chromium.launch(), ann = await signedIn(person("ann")), admin = await signedIn(boss), wrong = [], out = {};
        await ann.save("watchlist", ["KO"]);
        await json("/test/now?at=" + Date.parse("2027-06-06T15:00:00Z"));
        await night("2027-06-06T08:00:00Z"); await ann.save("watchlist", ["NKE"]);
        for (const [look, options] of [["computer", { viewport: { width: 1280, height: 900 } }], ["phone", { viewport: { width: 390, height: 800 } }]]) {
            const context = await browser.newContext(options), page = await context.newPage(), shot = (what) => pictures && page.screenshot({ path: `${pictures}/${look}-${what}.png`, fullPage: true });
            page.setDefaultTimeout(15000); page.on("pageerror", (error) => wrong.push(error.message));
            await context.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));
            await context.addCookies(Object.entries(admin.jar).map(([key, value]) => (key.startsWith("__Host-") ? { name: key, value, url: address.replace("http:", "https:"), secure: true } : { name: key, value, url: address })));
            await page.goto(`${address}/admin#system/records`);
            const people = page.locator("section", { hasText: "People's Accounts and Lists" });
            await people.getByText("If Everybody's Lists Were Lost").click();
            out[look] = [await people.locator(".tag, .over > *").last().innerText(), await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)];
            await shot("records");
            await page.goto(`${address}/404`); await later(); await page.goto(`${address}/admin#${person("ann").sub}`); // the stand-in takes two questions a second
            await page.getByText("Bring Back a Copy").click();
            await page.getByLabel("Which copy").waitFor();
            out[look].push(await page.getByLabel("Which copy").locator("option").allInnerTexts());
            await shot("account");
            await page.getByRole("button", { name: "Bring It Back" }).click();
            await page.getByText("Brought back. Their browsers").waitFor();
        }
        await browser.close(); await json("/test/now");
        return { ...out, watchlist: (await ann.lists()).watchlist, wrong };
    },
};
console.log(JSON.stringify(await cases[name]()));
