// Company Watch with a real store, a stand-in for Auth0 and invented companies. test_company_watch.py runs it.
//     node company_watch.mjs ADDRESS CASE [FOLDER FOR PICTURES]
// With DATA=companies.json.gz and LIST=HD:customer,... the pictures show real companies. Those stay out of this repository.

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { gzipSync } from "node:zlib";

const { chromium } = createRequire(import.meta.url)("playwright");
const [address, name, pictures] = process.argv.slice(2);
const browser = await chromium.launch();
const boss = { sub: "google-oauth2|boss", name: "Boss", email: "boss@example.com", email_verified: true }, second = { ...boss, sub: "google-oauth2|second", email: "second@example.com" };
const user = (who, more) => ({ sub: `google-oauth2|${name}-${who}`, name: who, email: `${who}.${name}@example.com`, email_verified: true, ...more });
const admin = (who = name) => ({ ...second, sub: `google-oauth2|second-${who}` }); // each case has its own list

const filing = (n) => `https://www.sec.gov/Archives/edgar/data/1/${n}/a.htm`;
const DATA = {
    made: "2027-01-07T23:00Z", through: "2027-01-07", before: { found: 53, bankrupt: 100, inThem: 90, cases: 1000 },
    rates: { debt: [30, 170], listing_late: [12, 450], late: [8, 2300], cash: [3, 6300], none: [.9, 27000] },
    companies: {
        STEL: { n: "Sample Steel Inc.", i: "Steel", l: "serious", e: [["2027-01-07", "late", filing(3), 1], ["2026-12-18", "debt", filing(1), 1, "It did not make a payment of <b>$40 million</b>."], ["2026-10-02", "debt", filing(2), 1], ["2020-02-03", "late", filing(4), 0]], c: ["2025-12-31", -31e6], r: filing(9) },
        FREI: { n: "Sample Freight Corp", i: "Trucks", l: "serious", e: [["2027-01-07", "listing_late", filing(5), 1, "It has until January 29, 2027."]], c: ["2025-12-31", 12e6], r: filing(9) },
        DOOR: { n: "Sample Doors & Windows", i: "Doors", l: "look", e: [], c: ["2025-12-31", -4.2e6], r: filing(9) },
        PAIN: { n: "The Sample Paint Company", i: "Paint", l: "nothing", e: [], c: ["2025-12-31", 210e6], r: filing(9) },
        FORE: { n: "Sample Foreign plc", i: "Paint", l: "unknown", e: [] },
        GONE: { n: "Sample Lumber", i: "Wood", l: "broke", e: [["2026-11-20", "bankrupt", filing(6), 1]], c: ["2025-12-31", -8e6], r: filing(9) },
    },
};
async function fill() {
    const data = process.env.DATA ? readFileSync(process.env.DATA) : gzipSync(JSON.stringify(DATA));
    await fetch(`${address}/backup/records/company-watch/companies.json.gz`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(data).digest("hex") }, body: data });
}

async function device(who, options = {}) {
    const context = await browser.newContext(options), page = await context.newPage(), wrong = [];
    page.setDefaultTimeout(15000);
    page.on("pageerror", (error) => wrong.push(error.message));
    page.on("console", (line) => { if (line.type() === "error" && !/\/logos\//.test(line.location().url)) wrong.push(line.text()); });
    const back = (location) => { const asked = new URL(location).searchParams; return `${asked.get("redirect_uri")}?code=${encodeURIComponent(Buffer.from(JSON.stringify({ ...who, nonce: asked.get("nonce") })).toString("base64"))}&state=${asked.get("state")}`; };
    const call = (path, body, headers = {}) => context.request.fetch(address + path, { maxRedirects: 0, ...(body && { method: "POST", data: body, headers: { origin: address, ...headers } }) });
    return { context, page, call, wrong, status: async (...asked) => (await call(...asked)).status(), json: async (...asked) => (await call(...asked)).json(), async signIn() {
        const start = await call("/sign-in/google?back=/company-watch"), end = await context.request.get(back(start.headers().location), { maxRedirects: 0 });
        if (end.status() !== 302) throw new Error(`signing in answered ${end.status()}`);
        return end.headers().location;
    } };
}
const list = (...all) => all.map((one) => { const [t, as = "customer"] = one.split(":"); return { t, as }; });
const alerts = (what, body = {}) => fetch(`${address}/test/alerts/${what}`, { method: "POST", body: JSON.stringify(body) }).then((answer) => answer.json());
const signedIn = async (who = admin(), options) => { const one = await device(who, options); await one.signIn(); return one; };
const levels = (page) => page.locator("#rows .row").evaluateAll((all) => all.map((one) => `${one.querySelector("b").textContent}: ${one.dataset.level}`));
const tooWide = (page) => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

const cases = {
    async nobodyElse() {
        const paths = ["/company-watch", "/company-watch/list", "/company-watch/names"], out = {}, stranger = await device(boss);
        const all = async (one) => [...await Promise.all(paths.map((path) => one.status(path))), await one.status("/company-watch/list", { rev: 0, list: [] }), await one.status("/company-watch/emails", { on: true })];
        out.signedOut = await all(stranger);
        out.to = (await stranger.call("/company-watch")).headers().location;
        for (const [what, who] of Object.entries({ member: user("ann"), password: { ...boss, sub: "auth0|boss" }, notVerified: { ...boss, email_verified: false } })) out[what] = [...new Set(await all(await signedIn(who)))];
        const one = await device(admin());
        out.back = (await one.signIn()).replace(address, "");
        out.admin = [await one.status("/company-watch"), await one.status("/company-watch/other"), await one.status("/company-watch/list", { rev: 0, list: [] }, { origin: "https://evil.test" })];
        return out;
    },

    async kept() {
        const one = await signedIn(), other = await signedIn(), path = "/company-watch/list", first = await one.json(path);
        const saved = await one.json(path, { rev: first.rev, list: list("STEL", "PAIN:supplier") }), late = await other.call(path, { rev: first.rev, list: list("DOOR") });
        const wrong = [];
        for (const bad of [list("NOPE"), list("STEL:friend"), [{ t: "STEL" }], "x", null, Array(301).fill({ t: "STEL", as: "other" }), list("constructor"), list("STEL:toString")]) wrong.push(await one.status(path, { rev: saved.rev, list: bad }));
        const steel = saved.list[0];
        const own = await one.json("/account/lists"), stranger = await (await signedIn(admin("stranger"))).json(path);
        return { first: first.list, saved: saved.list.map(({ t, as, l }) => [t, as, l]), day: steel.on === new Date().toISOString().slice(0, 10), now: steel.now.map((one) => one[1]), older: steel.e.map((one) => one[0]),
            late: [late.status(), (await late.json()).list.length], wrong, withTheOthers: JSON.stringify(own).includes("STEL"), stranger: stranger.list };
    },

    async page() {
        const one = await signedIn(admin(), { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }), { page } = one, out = {};
        await one.json("/company-watch/list", { rev: (await one.json("/company-watch/list")).rev, list: [] });
        await page.goto(`${address}/company-watch`);
        await page.locator("#rows .row").first().waitFor();
        out.example = [await page.locator("#rows .row").count(), await page.locator(".example").isVisible(), await page.locator("#mail").isVisible()];
        await page.click("#add");
        await page.locator("#panel .as button", { hasText: "Supplier" }).click();
        await page.fill("#panel input", "sample paint co.");
        await page.locator(".found button", { hasText: "Add" }).click();
        await page.locator("#said", { hasText: "Added" }).waitFor();
        await page.fill("#panel input", "Joe’s Garage");
        out.none = (await page.locator("#panel p", { hasText: "We found" }).textContent()).slice(0, 38);
        await page.locator("#panel button", { hasText: "Close" }).click();
        await page.click("#upload");
        await page.locator("#panel input[type=file]").setInputFiles({ name: "all.csv", mimeType: "text/csv", buffer: Buffer.from('\uFEFFCustomer Name,City\r\n"SAMPLE STEEL, INC.",Ohio\r\nSample Freight,Utah\r\nSample For,Kent\r\nJoe’s Garage,Rome\r\nSample Paint,Rome\r\n') });
        await page.locator("#panel .do .main").waitFor();
        out.read = await page.locator("#panel .found li").evaluateAll((all) => all.map((it) => [it.querySelector("b").textContent, it.querySelector("input").checked]));
        out.rest = await page.locator("#panel").evaluate((it) => [/1 Name We Can’t Watch.*Joe’s Garage/s.test(it.textContent), /already: The Sample Paint/.test(it.textContent)]);
        await page.locator("#panel .do .main").click();
        await page.locator("#said", { hasText: "Added 2" }).waitFor();
        out.list = await levels(page); out.lead = (await page.locator("#lead b").textContent());
        out.kept = (await one.json("/company-watch/list")).list.map(({ t, as }) => `${t}:${as}`);
        await page.locator("#rows .row").nth(1).click();
        await page.locator(".back").waitFor();
        out.open = [await page.locator("#one h2").textContent(), await page.locator("h1").isVisible(), await page.locator("#one blockquote").first().textContent()];
        out.small = await page.locator("main button:visible, main select:visible").evaluateAll((all) => all.filter((it) => it.getBoundingClientRect().height < 44).map((it) => it.textContent));
        await page.goBack(); await page.locator("h1").waitFor();
        out.back = await page.locator("h1").isVisible();
        await page.locator("#rows .row").nth(1).click();
        await page.locator("#one button", { hasText: "Remove" }).click();
        await page.locator("#said button").click();
        await page.locator("#said", { hasText: "It is back" }).waitFor();
        out.again = (await levels(page)).length;
        out.wide = [];
        for (const width of [360, 390, 768, 1024, 1280, 1500]) { await page.setViewportSize({ width, height: 844 }); out.wide.push(await tooWide(page)); }
        out.wrong = one.wrong;
        return out;
    },

    async emails() {
        const one = await signedIn(), path = "/company-watch/list", at = (time) => alerts("set", { at: time }), run = async () => (await alerts("runWatch")).map(({ to, subject, text, html }) => ({ to, subject, text, html }));
        const save = async (...all) => one.json(path, { rev: (await one.json(path)).rev, list: list(...all) });
        await save("STEL", "PAIN");
        const out = { off: (await one.json(path)).emails, asked: (await one.json("/company-watch/emails", { now: true })).said };
        await one.call("/company-watch/emails", { on: true });
        out.on = (await one.json(path)).emails;
        await at("2027-01-08T12:30:00Z");
        out.knownAlready = (await run()).length;
        await save("STEL", "PAIN", "FREI:supplier");
        out.sameDay = (await run()).length;
        await at("2027-01-09T11:30:00Z"); out.tooEarly = (await run()).length;
        await at("2027-01-09T12:30:00Z");
        await alerts("set", { fail: { "second@example.com": "E_DOWN" } });
        out.failed = await alerts("runWatch");
        await alerts("set", { fail: {} });
        const [mail, ...more] = await run();
        Object.assign(out, { to: mail.to, subject: mail.subject, more: more.length, says: [/29, 2027/.test(mail.text), /12 of 100/.test(mail.text), /Nothing new at your other 2 companies/.test(mail.text), /Steel/.test(mail.text)] });
        await at("2027-01-12T12:30:00Z"); out.twice = (await run()).length;
        out.now = (await one.json("/company-watch/emails", { now: true })).said;
        const [asked] = await alerts("outbox");
        out.asked = [asked.subject, asked.html.includes("&#60;b&#62;$40 million") && !asked.html.includes("<b>$40")];
        if (pictures) {
            const { page } = await device(boss, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
            await page.route("https://bullarrow.com/**", async (route) => route.fulfill({ response: await page.request.get(route.request().url().replace("https://bullarrow.com", address)) }));
            await page.setContent(asked.html); await page.waitForLoadState("networkidle");
            await page.screenshot({ path: `${pictures}/email.png`, fullPage: true });
        }
        // Whoever is no admin any more gets nothing, and nothing is kept about them
        await save("STEL", "PAIN", "GONE");
        await alerts("set", { at: "2027-01-13T12:30:00Z", admins: "boss@example.com" });
        out.noAdmin = [(await run()).length, (await alerts("watchers")).length];
        await alerts("set", { admins: undefined });
        return out;
    },

    async deleted() {
        const one = await signedIn(), path = "/company-watch/list";
        await one.json(path, { rev: 0, list: list("STEL") });
        await one.call("/company-watch/emails", { on: true });
        const mine = async () => (await alerts("watchers")).filter((it) => it.id === admin().sub).length, before = await mine();
        const done = await one.status("/account/delete", {});
        await new Promise((then) => setTimeout(then, 1100)); // a new account of the same person starts a moment later
        const again = await signedIn();
        return { before, done, after: await mine(), list: (await again.json(path)).list };
    },

    async pictures() {
        const one = await signedIn(admin("pictures")), path = "/company-watch/list", mine = (process.env.LIST ?? "STEL,FREI:supplier,DOOR:supplier,PAIN:supplier,FORE,GONE").split(",");
        const shot = async (file, { width, height = 844, dark, open, press, list: all = mine }) => {
            await one.json(path, { rev: (await one.json(path)).rev, list: list(...all) });
            const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(process.env.SCALE ?? 1), storageState: await one.context.storageState() }), page = await context.newPage();
            if (dark) await context.addCookies([{ name: "bullarrow_look", value: "dark", url: address }]);
            await page.goto(`${address}/company-watch${open ? `#${open}` : ""}`);
            await page.locator("#rows .row").first().waitFor({ state: "attached" });
            for (const step of press ?? []) await step(page);
            await page.evaluate(() => document.fonts.ready); await page.waitForLoadState("networkidle"); await page.waitForTimeout(150);
            await page.screenshot({ path: `${pictures}/${file}.png`, fullPage: !press });
            await context.close();
        };
        const first = mine[0].split(":")[0];
        await shot("phone", { width: 390 }); await shot("phone-company", { width: 390, open: process.env.OPEN ?? first }); await shot("phone-dark", { width: 390, dark: true, open: process.env.OPEN ?? first });
        await shot("computer", { width: 1280, height: 800 }); await shot("computer-wide", { width: 1500, height: 900 }); await shot("computer-dark", { width: 1280, height: 800, dark: true }); await shot("phone-list-dark", { width: 390, dark: true });
        await shot("computer-empty", { width: 1280, height: 800, list: [] }); await shot("phone-empty", { width: 390, list: [] });
        const typed = process.env.TYPED ?? "Sample Steel, customer\nSample For, supplier\nJoe’s Garage";
        await shot("computer-add-list", { width: 1280, height: 1000, list: mine.slice(1, 3), press: [(page) => page.click("#upload"), (page) => page.fill("#panel textarea", typed), (page) => page.locator("#panel .files button").first().click(), (page) => page.locator("#panel h3").first().waitFor()] });
        await shot("phone-add", { width: 390, press: [(page) => page.click("#add"), (page) => page.fill("#panel input", process.env.SEARCH ?? "Sample"), (page) => page.locator(".found li").first().waitFor()] });
        return "done";
    },
};

await fill();
console.log(JSON.stringify(await cases[name]()));
await browser.close();
