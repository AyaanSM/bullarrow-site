// People who use the fast site in several browsers, with real pages, a real store and a stand-in for Auth0. test_account_lists.py runs it.
//     node account_lists.mjs ADDRESS CASE

import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { gzipSync } from "node:zlib";

const { chromium } = createRequire(import.meta.url)("playwright");
const [address, name] = process.argv.slice(2);
const browser = await chromium.launch();
const person = (who, way = "google") => ({ sub: `${way === "email" ? "auth0" : "google-oauth2"}|${name}-${who}`, name: who, email: `${who}@example.com` }); // each case has people of its own

async function device(kept = {}, options = {}) {
    const context = await browser.newContext(options), page = await context.newPage();
    page.setDefaultTimeout(20000);
    await context.addInitScript((lists) => {
        localStorage.setItem("offherd:terms", '"2026-12-27"');
        if (localStorage.getItem("test-begun")) return;
        localStorage.setItem("test-begun", "1");
        for (const [name, value] of Object.entries(lists)) localStorage.setItem(`offherd:${name}`, JSON.stringify(value));
    }, kept);
    let who = null;
    // Auth0's own page can't be shown here, so the way there leads right back, with what it would have found out about the person
    await context.route("**/sign-in/*", async (route) => {
        const answer = await route.fetch({ maxRedirects: 0 }), asked = new URL(answer.headers().location).searchParams;
        const code = Buffer.from(JSON.stringify({ ...who, nonce: asked.get("nonce") })).toString("base64");
        return route.fulfill({ response: answer, headers: { ...answer.headers(), location: `${asked.get("redirect_uri")}?code=${encodeURIComponent(code)}&state=${asked.get("state")}` } });
    });
    await context.route("https://auth0.test/v2/logout*", (route) => route.fulfill({ status: 302, headers: { location: new URL(route.request().url()).searchParams.get("returnTo") } }));
    const go = (path) => page.goto(address + path, { waitUntil: "load" });
    const saved = (list) => page.evaluate((key) => JSON.parse(localStorage.getItem(`offherd:${key}`)), list);
    const me = {
        page, context, go, saved,
        async signIn(as, from = "/portfolio", way = "google") {
            who = typeof as === "string" ? person(as, way) : as;
            await go(from);
            await page.evaluate(() => { location.href = "/account"; }); // as a link does, so that the way back is known
            await page.locator(`[data-id="way_${way}"]`).click();
            await page.waitForURL(address + from);
            await me.settled();
        },
        settled: () => page.waitForFunction(() => { const kept = JSON.parse(localStorage.getItem("offherd-account")); return kept && document.readyState === "complete"; }).then(() => page.waitForTimeout(700)),
        async signOut() { await go("/account"); await page.locator('[data-id="sign_out"]').click(); await page.waitForURL(`${address}/`); },
        // Both sign-ins of joining, as Auth0 answers them. Gives where they end: ready, or why not
        async join(first, second) {
            for (let to = "/sign-in/join"; ;) {
                const answer = await context.request.get(new URL(to, address).href, { maxRedirects: 0 }), at = new URL(answer.headers().location, address);
                if (at.hostname !== "auth0.test") { if (at.pathname === "/account") return at.searchParams.get("join") ?? at.pathname; to = at.href; continue; }
                if (at.searchParams.get("prompt") !== "login") throw new Error("a password must be asked for");
                const code = Buffer.from(JSON.stringify({ ...(at.searchParams.get("connection").startsWith("google") === first.sub.startsWith("google") ? first : second), nonce: at.searchParams.get("nonce") })).toString("base64");
                to = `${at.searchParams.get("redirect_uri")}?code=${encodeURIComponent(code)}&state=${at.searchParams.get("state")}`;
            }
        },
        about: () => page.evaluate(() => fetch("/account/join").then((answer) => answer.json())),
        press: (what, headers = {}) => context.request.post(`${address}/account/${what}`, { headers: { origin: address, ...headers } }).then((answer) => answer.status()),
        inAccount: () => page.evaluate(() => fetch("/account/lists").then((answer) => (answer.ok ? answer.json() : answer.status))).then((found) => found.lists ? Object.fromEntries(Object.entries(found.lists).map(([name, { text }]) => [name, JSON.parse(text)])) : found),
        shows: (text) => page.locator("#page").getByText(text).first().waitFor(),
        said: () => page.locator(".toast").allInnerTexts(),
    };
    return me;
}

const book = (...lots) => ({ lots: lots.map(([ticker, shares]) => ({ ticker, shares, cost: null, date: null })) });
const tickers = (found) => (found?.lots ?? []).map((lot) => [lot.ticker, lot.shares, ...(lot.in ? [lot.in] : [])]);

// Somebody with a Google and an email account of one address, which are both confirmed
const twice = (who) => [person(who), { ...person(who, "email"), email: `${who.toUpperCase()}@example.com` }].map((one) => ({ ...one, email_verified: true }));
const later = () => new Promise((done) => setTimeout(done, 1100));

const cases = {
    // Google and email with lists of their own become one account, and two again
    async joined() {
        const [google, email] = twice("ann"), one = await device({ portfolio: book(["NKE", 10]), watchlist: ["AAPL", "KO"] }), other = await device({ portfolio: book(["KO", 3]), watchlist: ["AAPL"] }), second = await device(), wrong = [];
        one.page.on("pageerror", (error) => wrong.push(error.message));
        await one.signIn(google);
        await second.signIn(google);
        await other.signIn(email, "/portfolio", "email");
        await later();
        await one.go("/account?view=security");
        await one.page.locator('[data-id="join"]').waitFor();
        await one.go(`/account?join=${await one.join(google, email)}`);
        await one.shows("Your email account has 1 portfolio and 1 watched stock.");
        const { ready: asked } = await one.about();
        await one.page.locator('[data-id="join_yes"]').click();
        await one.shows("Google and Email Now Open the Same Account");
        await one.page.getByText("Your 2 portfolios").first().waitFor();
        const { names, lots } = await one.saved("portfolio"), watchlist = await one.saved("watchlist"), others = [await second.inAccount(), await other.inAccount()];
        await other.go("/portfolio"); // takes the lists off, as after Sign Out Everywhere
        await later();
        await other.signIn(email, "/portfolio", "email");
        const byEmail = tickers(await other.saved("portfolio")).length, { way } = await other.page.evaluate(() => fetch("/account/me").then((answer) => answer.json()));
        await later();
        await one.go(`/account?join=separate`);
        await one.page.locator('[data-id="separate_yes"]').click();
        await one.shows("Google and Email Are Two Accounts Again");
        await other.go("/portfolio");
        await later();
        await other.signIn(email, "/portfolio", "email");
        return { asked, names, lots: tickers({ lots }), watchlist: watchlist.sort(), others, byEmail, way, separated: [tickers(await other.saved("portfolio")), await other.saved("watchlist")], main: tickers((await one.inAccount()).portfolio).length, wrong };
    },
    // After 30 days the old lists are gone, so both have what is there now
    async joinedForLong() {
        const [google, email] = twice("bea"), one = await device({ portfolio: book(["NKE", 10]) }), other = await device({ portfolio: book(["KO", 3]) });
        await one.signIn(google);
        await other.signIn(email, "/portfolio", "email");
        await one.join(google, email);
        await one.press("join");
        await one.page.evaluate((id) => fetch(`/test/month-later?id=${encodeURIComponent(id)}`), email.sub);
        const same = tickers((await one.inAccount()).portfolio);
        await one.press("separate");
        await other.go("/portfolio");
        await later();
        await other.signIn(email, "/portfolio", "email");
        return { same, again: tickers((await other.inAccount()).portfolio) };
    },
    async joinedAndDeleted() {
        const [google, email] = twice("cal"), one = await device({ portfolio: book(["NKE", 10]) }), other = await device({ watchlist: ["KO"] });
        await one.signIn(google);
        await other.signIn(email, "/portfolio", "email");
        await one.join(google, email);
        await one.press("join");
        await one.press("delete");
        const gone = await one.page.evaluate(() => fetch("/test/deleted").then((answer) => answer.json())), left = [];
        await later();
        for (const [who, way] of [[google, "google"], [email, "email"]]) { const fresh = await device(); await fresh.signIn(who, "/portfolio", way); left.push(await fresh.inAccount()); }
        return { both: [google, email].map(({ sub }) => gone.includes(sub)), left };
    },
    // Everything that must not join anything
    async notJoined() {
        const [google, email] = twice("dan"), one = await device({ watchlist: Array.from({ length: 33 }, (_, n) => `A${n}`) }), none = await device(), ends = {}, ahead = (by) => one.page.evaluate((by) => fetch(`/test/ahead?by=${by}`), by);
        await none.go("/account");
        ends.signedOut = await none.join(google, email);
        await one.signIn({ ...google, email_verified: false }, "/watchlist");
        ends.confirmHere = await one.join({ ...google, email_verified: false }, email);
        ends.address = await one.join(google, { ...email, email: "eve@example.com" });
        ends.confirm = await one.join(google, { ...email, email_verified: false });
        ends.old = await one.join(google, { ...email, auth_time: 1 });
        const press = [await one.press("join")];
        await one.context.clearCookies();
        await one.signIn(google, "/watchlist"); // an ordinary sign-in asks for no password, so it proves nothing
        press.push(await one.press("join"), await one.press("separate"));
        ends.oldHere = await one.join({ ...google, auth_time: 1 }, email);
        ends.other = await one.join(person("eve"), email);
        ends.same = await one.join(google, google);
        ends.fine = await one.join(google, email);
        await ahead(16 * 60);
        press.push(await one.press("join"));
        await ahead(0);
        await one.context.clearCookies();
        await one.signIn(google, "/watchlist");
        ends.late = await (async () => { // the second sign-in took too long
            const first = await one.context.request.get(`${address}/sign-in/join`, { maxRedirects: 0 }), back = (at, who) => `${address}/callback?state=${at.searchParams.get("state")}&code=${encodeURIComponent(Buffer.from(JSON.stringify({ ...who, nonce: at.searchParams.get("nonce") })).toString("base64"))}`;
            await one.context.request.get(back(new URL(first.headers().location), google), { maxRedirects: 0 });
            await ahead(4 * 60);
            const second = await one.context.request.get(`${address}/sign-in/join`, { maxRedirects: 0 });
            await ahead(15.5 * 60);
            const end = await one.context.request.get(back(new URL(second.headers().location), email), { maxRedirects: 0 });
            await ahead(0);
            return new URL(end.headers().location, address).searchParams.get("join");
        })();
        const other = await device({ watchlist: Array.from({ length: 30 }, (_, n) => `B${n}`) });
        await other.signIn(email, "/watchlist", "email");
        await one.join(google, email);
        const { ready: full } = await one.about(), press_full = await one.press("join");
        const seen = (me) => me.context.request.get(`${address}/account/join`, { headers: { "test-join-to": "admins" } }).then((answer) => answer.json()), tries = await device(); // while it is only for trying
        await tries.signIn({ sub: "auth0|tries", name: "Second", email: "second@example.com", email_verified: true }, "/portfolio", "email");
        ends.trying = [await seen(one), await seen(tries)];
        delete ends.fine;
        return { ...ends, press, full, press_full, still: (await one.inAccount()).watchlist.length };
    },
    // An admin's Google account that was joined with a password: only Google opens the admins' page
    async joinedAdmin() {
        const [google, email] = [["google-oauth2|boss-join", "Boss"], ["auth0|boss-join", "Boss"]].map(([sub, name]) => ({ sub, name, email: "boss@example.com", email_verified: true })), one = await device(), other = await device();
        // What Company Watch keeps goes along, with its emails, and comes back when they are two again
        const watch = async (me, what = "list", data) => (await me.context.request[data ? "post" : "get"](`${address}/company-watch/${what}`, data && { headers: { origin: address }, data })).json(), seen = async (me) => { const { list, emails } = await watch(me); return [list.map(({ t, as }) => `${t}:${as}`), emails]; };
        const before = await device(), after = await device(), file = gzipSync(JSON.stringify({ through: "2027-01-07", rates: { none: [1, 1000] }, before: {}, companies: { STEL: { n: "Sample Steel Inc.", l: "nothing", e: [] } } }));
        await before.context.request.put(`${address}/backup/records/company-watch/companies.json.gz`, { headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(file).digest("hex") }, data: file });
        await before.signIn(google);
        await watch(before, "list", { rev: 0, list: [{ t: "STEL", as: "customer" }] });
        await watch(before, "emails", { on: true });
        await one.signIn(email, "/portfolio", "email");
        await one.join(email, google);
        await one.press("join");
        const admin = (me) => me.context.request.get(`${address}/admin/accounts`).then((answer) => answer.status());
        await other.signIn(google);
        const blocked = await other.context.request.post(`${address}/admin/account`, { headers: { origin: address }, data: { id: email.sub, do: "block" } }).then((answer) => answer.status());
        const out = { google: await admin(other), email: await admin(one), blocked, watched: [await seen(other)] };
        out.apart = await one.press("separate");
        await after.signIn(google);
        out.watched.push(await seen(after));
        return out;
    },
    // One table at a time, five a month, and the same one again for free
    async downloads() {
        const me = await device({}, { acceptDownloads: true }), { page } = me, ask = (table, options = {}) => page.evaluate(([to, how]) => fetch(to, how).then(async (answer) => [answer.status, answer.headers.get("x-left")]), [`/tables/${table}`, { method: "POST", ...options }]);
        const open = () => me.go("/stock/NKE");
        await open();
        const others = [await page.locator("a.button:visible", { hasText: "Download for Excel" }).first().getAttribute("href"), await page.locator("button[data-table]").count(), (await ask("NKE?table=balance-sheet-year"))[0]];
        await me.signIn("ann", "/stock/KO");
        await open();
        const press = async (find) => { const [file] = await Promise.all([page.waitForEvent("download"), page.locator("button[data-table]:visible").first().click()]); await page.locator(".toast").last().waitFor(); return [file.suggestedFilename(), (await me.said()).at(-1)]; };
        const first = await press(), again = await press();
        await page.locator(".fs-pick:visible label", { hasText: "Quarterly" }).click();
        const quarters = await press();
        const more = [];
        for (const table of ["NKE?table=ratios", "KO?table=cash-flow-year", "KO?table=balance-sheet-year", "KO?table=income-statement-year", "KO?table=cash-flow-year"]) more.push(await ask(table));
        await page.getByRole("tab", { name: "Cash Flow" }).click();
        await page.locator("button[data-table]:visible").first().click();
        await page.getByText("You have used your 5 downloads").waitFor();
        const wrong = [(await ask("KO?table=constructor"))[0], (await ask("XYZ?table=ratios"))[0], (await ask("KO.bin?table=ratios"))[0], (await ask("KO", { method: "GET" }))[0], (await ask("KO.bin", { method: "GET" }))[0]];
        return { others, first, again, quarters, more, wrong };
    },
    // Share Dilution Risk makes its files itself and only has them counted, with the same five a month
    async ownFiles() {
        const me = await device(), { page } = me, take = (name) => page.evaluate((to) => fetch(to, { method: "POST" }).then(async (answer) => [answer.status, (await answer.json()).left ?? null]), `/tables/${name}`), seen = [];
        await me.go("/stock/KO");
        seen.push(await take("ONDS?table=share-dilution-risk"));
        await me.signIn("ben", "/stock/KO");
        for (const name of ["ONDS?table=share-dilution-risk", "INO_ONDS?table=share-dilution-risk-compare", "ONDS?table=share-dilution-risk", "A?table=share-dilution-risk", "B?table=share-dilution-risk", "C?table=share-dilution-risk", "D?table=share-dilution-risk", "ONDS?table=share-dilution-risk"]) seen.push(await take(name));
        await me.go("/account");
        const open = page.locator('a[href*="share-dilution-risk?company=ONDS"]');
        await open.first().waitFor();
        return { seen, rows: await open.count() };
    },
    // Emails about one's own stocks: only the owner sees the offer for now, and it stays while the page is drawn again
    async emails() {
        const me = await device({ watchlist: ["AAPL"] }), box = me.page.locator("#emails");
        await me.signIn("ann", "/watchlist");
        await me.shows("Apple");
        const others = await box.count();
        await me.context.addCookies([{ name: "__Host-bullarrow-owner", value: "test-key", url: address.replace("http:", "https:"), secure: true }]);
        await me.go("/watchlist");
        await box.getByRole("button", { name: "Turn On Emails" }).click();
        await box.getByText("ann@example.com").waitFor();
        await me.page.waitForFunction(() => !document.querySelector("#page").hasAttribute("data-old"));
        await box.getByText("Only warnings and mergers").click();
        await me.page.waitForTimeout(500);
        await me.go("/watchlist"); // the page as it was kept, then drawn again
        await box.getByText("ann@example.com").waitFor();
        await me.page.waitForFunction(() => !document.querySelector("#page").hasAttribute("data-old"));
        const seen = [await box.count(), await box.locator("input").nth(1).isChecked(), await box.evaluate((one) => one.nextElementSibling.querySelector(".st-key-footer, .terms-line") !== null)];
        await me.go("/account#emails");
        await box.getByRole("button", { name: "Stop Emails" }).click();
        await box.getByRole("button", { name: "Turn On Emails" }).waitFor();
        return { others, seen };
    },
    // What the owner saw: a portfolio made in Edge isn't there in Chrome
    async anotherBrowser() {
        const edge = await device({ portfolio: book(["NKE", 10], ["KO", 5]), watchlist: ["AAPL"], watchlists: { lists: [{ name: "Growth", stocks: ["AAPL"] }], open: "Growth" } }), chrome = await device();
        await edge.signIn("ann");
        await chrome.signIn("ann");
        await chrome.shows("Nike");
        await chrome.go("/watchlist");
        await chrome.shows("Apple");
        return { portfolio: tickers(await chrome.saved("portfolio")), watchlist: await chrome.saved("watchlist"), named: await chrome.saved("watchlists") };
    },
    // Made by hand while signed in, then changed on a stock's page elsewhere, with the first browser still open
    async madeWhileSignedIn() {
        const one = await device(), two = await device();
        await one.signIn("ann");
        await one.page.getByRole("button", { name: "Add Ticker", exact: true }).click();
        await one.page.locator(".picker input").click();
        await one.page.keyboard.type("KO", { delay: 30 });
        await one.page.locator("#matches [role=option]").first().click();
        await one.page.locator('input[data-id^="listed_shares"]').click();
        await one.page.keyboard.type("7", { delay: 30 });
        await one.page.getByRole("button", { name: "Add", exact: true }).click();
        await one.page.locator(".pe-name b").first().waitFor();
        await one.page.locator(".st-key-portfolio_save button").click();
        await one.page.getByRole("heading", { name: "My Portfolio" }).first().waitFor();
        await one.page.waitForTimeout(500);
        await two.signIn("ann");
        const seen = tickers(await two.saved("portfolio"));
        await one.go("/watchlist");
        await two.go("/stock/NKE");
        await two.page.locator('[href="#watch"]').click();
        await two.page.waitForTimeout(700);
        await one.page.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); // the visitor turns to it again
        await one.shows("Nike");
        return { seen, watchlist: await one.saved("watchlist") };
    },
    // Both browsers have a portfolio before the first sign-in. None is lost
    async bothHadOne() {
        const one = await device({ portfolio: book(["NKE", 10]), watchlist: ["AAPL", "KO"] }), two = await device({ portfolio: book(["KO", 3]), watchlist: ["KO", "NKE"] });
        await one.signIn("ann");
        await two.signIn("ann", "/");
        await two.page.locator(".toast").waitFor();
        const { names, lots } = await two.saved("portfolio"), said = await two.said();
        await one.go("/portfolio");
        await one.settled();
        return { names, lots: tickers({ lots }), said: said.length, watchlist: await two.saved("watchlist"), alsoInTheFirst: tickers(await one.saved("portfolio")) };
    },
    // Two people share a computer
    async twoPeople() {
        const shared = await device({ portfolio: book(["NKE", 10]) });
        await shared.signIn("ann");
        await shared.signOut();
        const after = await shared.page.evaluate(() => Object.keys(localStorage).filter((name) => /portfolio|watchlist|seen|account/.test(name) && !/^offherd:warnings/.test(name)));
        await shared.signIn("bob");
        const bob = await shared.inAccount();
        await shared.signOut();
        await shared.signIn("ann");
        return { after, bob, ann: tickers(await shared.saved("portfolio")) };
    },
    // Ann's time as signed in ran out, and Bob signs in without her signing out. Her last change was never saved
    async nobodySignedOut() {
        const shared = await device({ portfolio: book(["NKE", 10]) });
        await shared.signIn("ann");
        await shared.context.clearCookies();
        await shared.page.evaluate((next) => localStorage.setItem("offherd:portfolio", JSON.stringify(next)), book(["NKE", 10], ["KO", 1]));
        await shared.signIn("bob");
        const bob = [await shared.inAccount(), await shared.saved("portfolio")];
        await shared.signOut();
        await shared.signIn("ann");
        return { bob, ann: tickers((await shared.inAccount()).portfolio) };
    },
    async deleted() {
        const one = await device({ portfolio: book(["NKE", 10]) }), two = await device();
        await one.signIn("ann");
        await two.signIn("ann");
        await one.go("/account?view=security");
        await one.page.getByText("Delete Your Account").click();
        await one.page.locator('[data-id="delete_sure"]').check();
        await one.page.locator('[data-id="delete_account"]').click();
        await one.page.waitForURL(`${address}/`);
        await two.go("/portfolio"); // still thinks that it is signed in
        await two.page.waitForTimeout(700);
        const atAuth0 = await two.page.evaluate(() => fetch("/test/deleted").then((answer) => answer.json()));
        const stale = await two.inAccount(), out = !(await two.context.cookies()).some((one) => one.name.startsWith("offherd_signed"));
        await two.page.evaluate(() => localStorage.clear());
        await new Promise((done) => setTimeout(done, 1100)); // a new account of the same person starts a moment later
        await two.signIn("ann");
        return { atAuth0: atAuth0.includes(person("ann").sub), stale, out, again: await two.inAccount() };
    },
    // Pressed on one device after another was lost. The lists leave both browsers and stay in the account
    async everywhere() {
        const one = await device({ portfolio: book(["NKE", 10]) }), lost = await device({ screens: [{ name: "Mine" }] });
        await one.signIn("ann");
        await lost.signIn("ann");
        await one.go("/account?view=security");
        await one.page.locator('[data-id="sign_out_everywhere"]').click();
        await one.page.getByRole("button", { name: "Cancel" }).click();
        await one.page.locator('[data-id="sign_out_everywhere"]').click();
        await one.page.getByRole("button", { name: "Yes, Sign Out" }).click();
        await one.page.waitForURL(`${address}/`);
        await lost.go("/account"); // still thinks that it is signed in
        await lost.page.locator('[data-id="way_google"][data-used]').waitFor();
        const left = [await one.saved("portfolio"), await lost.saved("portfolio"), await lost.saved("screens"), (await lost.context.cookies()).filter(({ name }) => /signed_in|__Host-offherd$/.test(name)).length];
        await new Promise((done) => setTimeout(done, 1100));
        await one.signIn("ann");
        return { left, again: tickers(await one.saved("portfolio")) };
    },
    // Only an account with a password of its own gets the button, and the email only goes to its own address
    async password() {
        const google = await device(), me = await device(), ask = (one, options) => one.page.evaluate((how) => fetch("/account/password", how).then((answer) => answer.status), options);
        await me.go("/account");
        const signedOut = await ask(me, { method: "POST" });
        await google.signIn("ann");
        await google.go("/account?view=security");
        await google.page.locator('[data-id="sign_out_everywhere"]').waitFor();
        const others = [await google.page.locator('[data-id="password"]').count(), await ask(google, { method: "POST" })];
        await me.signIn("eve", "/watchlist", "email");
        await me.go("/account?view=security");
        const wrong = [await ask(me, { method: "GET" }), (await me.context.request.post(`${address}/account/password`, { headers: { origin: "https://evil.test" } })).status()];
        await me.page.locator('[data-id="password"]').click();
        await me.shows("Look in your inbox");
        return { signedOut, others, wrong, sent: await me.page.evaluate(() => fetch("/test/passwords").then((answer) => answer.json())) };
    },
    // The rest of the Account page, button by button
    async page() {
        const me = await device({ portfolio: { ...book(["NKE", 10], ["KO", 2]), names: ["Main", "Old"], lots: [{ ticker: "NKE", shares: 10, cost: null, date: null }, { ticker: "KO", shares: 2, cost: null, date: null, in: 1 }] }, watchlist: ["AAPL"], screens: [{ name: "Mine" }], searches: ["NKE", "KO"] }, { acceptDownloads: true }), { page } = me, wrong = [];
        page.on("pageerror", (error) => wrong.push(error.message));
        await me.signIn("ann", "/stock/KO");
        await page.evaluate(() => fetch("/tables/KO?table=ratios", { method: "POST" }).then((answer) => answer.blob()));
        await me.go("/account");
        const file = async (press) => { const [got] = await Promise.all([page.waitForEvent("download"), press.click()]); return got.suggestedFilename(); };
        const copy = (await file(page.locator('[data-id="copy"]'))).replace(/\d{4}-\d\d-\d\d/, "DAY"), again = await file(page.getByRole("button", { name: "Download Again" }));
        const left = await page.locator(".st-key-block_tables .ac-worth").innerText();
        const now = await page.locator(".st-key-block_lists .ac-worth").innerText();
        await page.getByRole("link", { name: "Security and Privacy" }).click();
        const view = page.url().replace(address, ""), hidden = await page.locator(".st-key-block_lists").isHidden();
        await page.getByText("Only in This Browser").click();
        await page.getByRole("button", { name: "Remove Saved Screens" }).click();
        const gone = await me.saved("screens");
        await page.getByRole("button", { name: "Undo" }).click();
        const back = await me.saved("screens");
        await page.locator('[data-id="browser_remove"]').click();
        await page.getByRole("button", { name: "Yes, Remove It" }).click();
        await page.locator(".toast", { hasText: "Removed" }).waitFor();
        const kept = await page.evaluate(() => Object.keys(localStorage).filter((one) => one.startsWith("offherd"))), cookies = (await me.context.cookies()).map(({ name }) => name).filter((one) => /way|look|country|visits/.test(one));
        await me.go("/account");
        await page.getByRole("link", { name: /^Your 2 portfolios/ }).click();
        await page.waitForURL(`${address}/portfolio`);
        const open = (await me.saved("portfolio")).open;
        return { copy, again, left: left.split("\n"), view, hidden, open, now: /^Your 2 portfolios: Main and Old\n\$[\d,.]+\n[+\u2212]\$[\d.]+ \([+\u2212][\d.]+%\) last trading day$/.test(now), gone, back, kept, cookies, lots: tickers((await me.inAccount()).portfolio), wrong };
    },
    // The connection to the account fails: the page works as before, and the change goes there later
    async offline() {
        const one = await device();
        await one.signIn("ann");
        await one.context.route("**/account/lists", (route) => route.abort());
        await one.go("/stock/KO");
        await one.page.locator('[href="#watch"]').click();
        await one.page.locator(".toast").waitFor();
        await one.context.unroute("**/account/lists");
        await one.go("/watchlist");
        await one.settled();
        return { account: await one.inAccount() };
    },
    // What the store takes, and from whom
    async guarded() {
        const one = await device(), send = (body, headers) => one.context.request.post(`${address}/account/lists`, { data: body, headers: { origin: address, ...headers } }).then((answer) => answer.status());
        const list = { name: "watchlist", rev: 0, text: '["KO"]' }, signedOut = await send(list);
        await one.signIn("ann");
        const elsewhere = await send(list, { origin: "https://evil.test" });
        const wrong = await Promise.all([{ ...list, name: "gone" }, { ...list, rev: -1 }, { ...list, text: "x" }, { ...list, text: JSON.stringify(["A".repeat(70_000)]) }, null].map((body) => send(body)));
        return { signedOut, elsewhere, wrong, twice: [await send(list), await send({ ...list, text: "[]" })], account: await one.inAccount() };
    },
    // Without an account nothing is asked or sent
    async withoutAnAccount() {
        const one = await device({ portfolio: book(["NKE", 10]) }), asked = [];
        one.page.on("request", (request) => { if (request.url().includes("/account")) asked.push(request.url()); });
        await one.go("/portfolio");
        await one.shows("Create a Free Account to Open Portfolio");
        return { asked, kept: tickers(await one.saved("portfolio")) };
    },
};
if (cases[name]) console.log(JSON.stringify(await cases[name]()));
await browser.close();
