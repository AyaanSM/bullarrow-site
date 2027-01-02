// The admins' page with a real store and a stand-in for Auth0. test_admin.py runs it.
//     node admin.mjs ADDRESS CASE [FOLDER FOR PICTURES]

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { gzipSync } from "node:zlib";

const { chromium } = createRequire(import.meta.url)("playwright");
const [address, name, pictures] = process.argv.slice(2);
const browser = await chromium.launch();
const OPEN = Date.parse("2027-01-08T15:00:00Z"), at = (time) => fetch(`${address}/test/now?at=${time}`);
const set = (what) => fetch(`${address}/test/people`, { method: "POST", body: JSON.stringify(what) });
const boss = { sub: "google-oauth2|boss", name: "Boss", email: "boss@example.com", email_verified: true };
const user = (who, more) => ({ sub: `google-oauth2|${name}-${who}`, name: who, email: `${who}.${name}@example.com`, email_verified: true, ...more });

async function device(who, options = {}) {
    const context = await browser.newContext(options), page = await context.newPage();
    page.setDefaultTimeout(20000);
    await context.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));
    // Auth0's own page can't be shown here, so the way there leads right back
    const back = (location) => { const asked = new URL(location).searchParams; return `${asked.get("redirect_uri")}?code=${encodeURIComponent(Buffer.from(JSON.stringify({ ...who, nonce: asked.get("nonce") })).toString("base64"))}&state=${asked.get("state")}`; };
    await context.route("**/sign-in/*", async (route) => {
        const answer = await route.fetch({ maxRedirects: 0 });
        return route.fulfill({ response: answer, headers: { ...answer.headers(), location: back(answer.headers().location) } });
    });
    const call = (path, body, headers = {}) => context.request.fetch(address + path, { maxRedirects: 0, ...(body && { method: "POST", data: body, headers: { origin: address, ...headers } }) });
    const status = async (...asked) => (await call(...asked)).status();
    return { context, page, call, status, async signIn(to = "/account") {
        const start = await call(`/sign-in/google?back=${to}`), end = await context.request.get(back(start.headers().location), { maxRedirects: 0 });
        if (end.status() !== 302) throw new Error(`signing in answered ${end.status()}`);
    }, json: async (...asked) => (await call(...asked)).json() };
}
const COMPANY = { cik: 77, name: "Test Company", tickers: ["TST"], was: ["Old Name"], money: "USD", ended: "", joined: [], changes: [["Revenue", 0, 5e9, 3e9, "2024-02-20", "77/0000000077-24-000001"]],
    n: { ends: ["2022-12-31", "2023-12-31"], heads: ["Dec 2022", "Dec 2023"], last: 0, filed: ["2023-02-20", "2024-02-20"], reports: [null, null], s: { income: [["Profit", [{ l: "Revenue", f: "sales", v: [3e9, 4e9], o: { 0: 5e9 } }]]] } } };
const PATHS = ["/admin/accounts", "/admin/counts", "/admin/log", `/admin/account?id=${encodeURIComponent(boss.sub)}`];
PATHS.push("/admin/check-up/about", "/admin/check-up/of?names=VOO", "/admin/takeovers", "/admin/takeovers/odds", "/admin/takeovers/reading", "/admin/overview", "/admin/posts", "/admin/records", "/admin/jobs", "/admin/visits", "/admin/file?slug=first&n=0");
const everything = async (one) => [await one.status("/admin/post", { slug: "first", do: "approve" }), await one.status("/admin"), await one.status("/admin/check-up"), ...await Promise.all(PATHS.map((path) => one.status(path))), await one.status("/admin/account", { id: boss.sub, do: "sign-out" })];
const book = { lots: [{ ticker: "NKE", shares: 10, cost: 71.5, date: "2025-03-14" }, { ticker: "KO", shares: 25, cost: null, date: null }, { ticker: "AAPL", shares: 4, cost: 189.2, date: "2024-06-03", in: 1 }], sales: [{ ticker: "DIS", shares: 20, cost: 112.09, date: "2025-02-06", soldFor: 101.66, soldOn: "2026-03-09" }], names: ["My Portfolio", "Retirement"] };
const save = (one, list, value, rev = 0) => one.status("/account/lists", { name: list, rev, text: JSON.stringify(value) });

const DOT = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64");
/** What copy_records.py would have copied: some days of the records, and three posts. A name in the storage never changes, so each round has its own. */
async function fill(version = 1, round = 0) {
    const put = async (key, data) => { const answer = await fetch(`${address}/backup/${key}`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(data).digest("hex") }, body: data }); if (!answer.ok) throw new Error(`${key}: ${answer.status}`); return key; };
    const mark = name === "tabs" ? "t-" : "", id = `${name}-${round}`, day = (n) => new Date(OPEN - n * 864e5).toISOString().slice(0, 10), post = { ready: true, networks: ["instagram", "x"], text: "What it says.", link: "/stock/KO#debt", checked: "SEC filing" };
    const posts = [{ ...post, slug: `${mark}first`, title: "First", about: "Picture", files: ["marketing/first/card.txt", "marketing/first/card.png"], cover: "marketing/first/card.png", version, when: "2027-01-08T09:00" }, { ...post, slug: `${mark}second`, title: "Second", about: "Picture", files: ["marketing/first/card.png"] }, { ...post, slug: `${mark}held`, title: "Held", about: "Film", files: ["marketing/first/card.png"], hold: "Set aside." }];
    const files = [["marketing/library/posts.json", JSON.stringify(posts)], ["marketing/first/card.txt", "0123456"], ["marketing/first/card.png", DOT]];
    for (const n of [0, 1, 3, 4, 5]) files.push([`estimate-record/days/${day(n)}/manifest.json`, "{}"]);
    files.push([`estimate-record/days/${day(1)}/manifest.json.ots`, "x"]);
    files.push(["admin/settings.json", JSON.stringify({ jobs: [["good", "Prices", 100], ["bad", "Strategies", 100], ["late", "Fund Reports", 24]].map(([file, name, hours]) => ({ repo: "someone/site", file: `${file}.yml`, name, how: "Nightly", hours })), costs: { day: "2027-01-02", without: "the web address", items: [{ name: "Website", low: 5, high: 5, note: "Much included" }, { name: "Data Jobs", low: 12, high: 17, note: "Our estimate" }, { name: "Emails", low: 0, high: 0, note: "3,000 included", of: "emails", most: 3000 }] } })]);
    const list = [];
    for (const [n, [file, data]] of files.entries()) list.push({ name: file, sha256: "", parts: [await put(`records/files/${id}-${n}`, data)] });
    await put(`records/lists/${day(0)}T13${name === "tabs" ? 5 : 1}${round}00Z.json`, JSON.stringify({ saved: "", problems: [], files: list }));
}

const cases = {
    async history() {
        const paths = ["/admin/history", "/admin/history.html", "/admin/history/list", "/admin/history/company?id=77", "/admin/history/start", "/admin/history/sold?of=77", "/admin/history/notes?id=77"], member = await device(user("ann")), one = await device(boss, { acceptDownloads: true }), out = {};
        const text = gzipSync(JSON.stringify(COMPANY)), head = Buffer.alloc(16);
        [1, 77, 16, text.length].forEach((value, at) => head.writeUInt32LE(value, 4 * at));
        const put = (file, body) => fetch(`${address}/test/files/company-history/${file}`, { method: "PUT", body });
        out.signedOut = await Promise.all(paths.map((path) => one.status(path)));
        await member.signIn(); await one.signIn();
        out.member = await Promise.all(paths.map((path) => member.status(path)));
        out.nothingYet = [await one.status("/admin/history/list"), await one.status("/admin/history/company?id=77"), await one.status("/admin/history/start")];
        const row = { id: 77, name: "Test Company", t: "TST", say: "Up 10 years in a row", title: "Test Company Has Sold More Every Year", what: "sales", from: 2022, v: [1000, 2000], old: 0 };
        await put("start.json", JSON.stringify({ made: "2027-01-03", lists: { streaks: [row] }, stories: [row], latest: [{ id: 77, name: "Test Company", t: "TST", money: "USD", period: "Quarter to Dec 2026", filed: "2027-01-02", report: "77/1", sales: [3e9, 2e9, 2.5e9], profit: [-1e8, 2e8, 2e8], changed: 1, first: ["Revenue", "2025", 9e9, 8e9] }] }));
        await put("notes-13.json", JSON.stringify({ made: "2027-01-03", companies: { 77: { head: "Test Sold More.", fear: { "2023-12-31": 3 }, tiles: [{ title: "Which Funds Hold It?", big: "2", small: "of 9 funds", text: "They have it.", of: "Fund Reports", to: "fund-reports?fund=VOO" }] } } }));
        await put("sold.json", JSON.stringify({ "77/1": ["sold", "Soap"], "8/1": ["sold", "Other"] }));
        await put("files-1.bin", Buffer.concat([head, text]));
        await put("list.json", JSON.stringify({ made: "2027-01-03", companies: [[77, "Test Company", ["TST"], ["Old Name"], "", "2022", "2023", 2, 1, "USD", 5]] }));
        await put("now.json", JSON.stringify({ made: "2027-01-03", file: "company-history/files-1.bin", companies: 1 }));
        out.admin = [...await Promise.all(paths.map((path) => one.status(path))), await one.status("/admin/history/company?id=78"), await one.status("/admin/history/company?id=77%27"), await one.status("/admin/history/other")];
        const { page } = one, wrong = [];
        page.on("pageerror", (error) => wrong.push(error.message));
        out.named = await one.json("/admin/history/sold?of=77");
        await page.goto(`${address}/admin/history`);
        out.start = [await page.locator(".hs-story h2").innerText(), await page.locator(".hs-row").count(), await page.locator(".co-main").count()];
        await page.getByRole("button", { name: "Latest Results" }).click();
        out.latest = (await page.locator(".hs-in").innerText()).replaceAll(/\s+/g, " ");
        await page.getByRole("button", { name: "My Stocks" }).first().click();
        out.none = await page.locator(".hs-none h2").innerText();
        await page.evaluate(() => localStorage.setItem("offherd:watchlist", '["TST","SPY"]')); await page.reload();
        await page.locator(".hs-row svg").waitFor();
        out.own = await page.locator(".hs-rows, .hi-source").allInnerTexts().then((all) => all.map((one) => one.replaceAll(/\s+/g, " ")));
        await page.locator(".hs-row").click();
        out.title = await page.locator(".co-main h2").innerText();
        out.at = new URL(page.url()).search;
        out.tile = await page.locator(`a[href$="/fund-reports?fund=VOO"]`).count();
        out.without = [await one.json("/admin/history/notes?id=78"), await one.json("/admin/history/notes?id=x")];
        await page.getByRole("tab", { name: "Statements", exact: true }).click();
        await page.locator(".cs-table").first().waitFor();
        out.statements = [new URL(page.url()).search, await page.locator(".cs-head h2").innerText()];
        const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: /Excel/ }).first().click()]);
        out.file = file.suggestedFilename(); out.wrong = wrong;
        if (pictures) await page.screenshot({ path: `${pictures}/history.png`, fullPage: true });
        return out;
    },
    async data() {
        const paths = ["/admin/data", "/admin/data.html", "/admin/data/questions", "/admin/data/ask/find_company?search=test"], member = await device(user("ann")), one = await device(boss), out = {};
        const text = gzipSync(JSON.stringify({ insiders: [["2026-12-01", "Doe Jane", "Director", "Buy", 10, 5, 50]] })), head = Buffer.alloc(16);
        [1, 77, 16, text.length].forEach((value, at) => head.writeUInt32LE(value, 4 * at));
        const put = (file, body) => fetch(`${address}/test/files/${file}`, { method: "PUT", body }), company = gzipSync(JSON.stringify(COMPANY)), start = Buffer.from(head);
        start.writeUInt32LE(company.length, 12);
        out.signedOut = await Promise.all(paths.map((path) => one.status(path)));
        await member.signIn(); await one.signIn();
        out.member = await Promise.all(paths.map((path) => member.status(path)));
        await put("company-history/files-1.bin", Buffer.concat([start, company]));
        await put("company-history/list.json", JSON.stringify({ made: "2027-01-03", columns: ["cik", "name", "tickers", "was", "ended", "first", "last", "years", "changed", "money", "worth"], companies: [[77, "Test Company", ["TST"], ["Old Name"], "", "2022", "2023", 2, 1, "USD", 5]] }));
        await put("company-history/now.json", JSON.stringify({ made: "2027-01-03", file: "company-history/files-1.bin", companies: 1 }));
        await put("data-service/extra-1.bin", Buffer.concat([head, text]));
        await put("data-service/shared-1.json", JSON.stringify({ ages: { insiders: "2026-12-23" } }));
        await put("data-service/now.json", JSON.stringify({ made: "2027-01-03", file: "data-service/extra-1.bin", shared: "data-service/shared-1.json", companies: 1, counts: { owners: 0, insiders: 1, parts: 0, debt: 0, reports: 0, events: 0, forecasts: 0 } }));
        out.admin = await Promise.all(paths.map((path) => one.status(path)));
        out.programs = [await one.status("/data/ask"), await one.status("/data/mcp")]; // no key is set, so nobody gets in, admins neither
        const { page } = one, wrong = [];
        page.on("pageerror", (error) => wrong.push(error.message));
        await page.goto(`${address}/admin/data?question=insider_trades&company=TST`);
        out.says = await page.locator(".da-says").innerText();
        out.at = new URL(page.url()).pathname + new URL(page.url()).search;
        await page.getByText("How to Open It").click();
        await page.getByText("1. Make a key").waitFor(); // no key is set
        out.code = await page.locator(".da-raw").count();
        await page.getByRole("button", { name: "Back to Test Company" }).click();
        await page.locator(".da-more-of").waitFor(); // the same answer below the statements, without the code
        out.below = [await page.locator(".da-more-of [role=tab]").allInnerTexts(), await page.locator(".da-more-of .da-says").innerText(), await page.locator(".da-raw").count()];
        out.wrong = wrong;
        return out;
    },
    async nobodyElse() {
        const out = {};
        for (const [what, who] of Object.entries({
            member: user("ann"), password: { ...boss, sub: "auth0|boss" }, notVerified: { ...boss, email_verified: false }, notSaid: { ...boss, email_verified: undefined }, almost: user("x", { email: "boss@example.com.evil.test" }), without: user("y", { email: "" }),
        })) {
            const one = await device(who);
            await one.signIn();
            out[what] = [...new Set(await everything(one))].join();
            if ((await one.json("/account/me")).admin) out[what] += " but told they are";
        }
        const out_ = await device(boss), start = await out_.call("/admin");
        out.signedOut = [start.status(), start.headers().location, ...await Promise.all(PATHS.map((path) => out_.status(path)))].join(" ");
        await out_.signIn();
        out.admin = [await out_.status("/admin"), (await out_.json("/account/me")).admin, await out_.status("/admin/log")];
        out.elsewhere = [await out_.status("/admin/account", { id: user("ann").sub, do: "block" }, { origin: "https://evil.test" }), await out_.status("/admin/accounts", { id: "x" })];
        const headers = (await out_.call("/admin")).headers();
        out.headers = [headers["cache-control"], headers["x-robots-tag"], /frame-ancestors 'none'/.test(headers["content-security-policy"])];
        return out;
    },
    // Admins find their own pages under Insights, on a computer and in a phone's menu. Other members see what everybody sees
    async insights() {
        const out = {}, look = async (who, options, menu, list) => {
            const one = await device(who, options), { page } = one;
            await one.signIn();
            await page.goto(`${address}/account`);
            const asked = page.waitForResponse("**/admin/pages");
            await page.click(`.st-key-${menu} [data-testid="stPopoverButton"]`);
            const status = (await asked).status();
            await page.waitForTimeout(300);
            const links = await page.$$eval(`.st-key-${list} a`, (all) => all.filter((one) => one.offsetHeight).map((one) => [(one.querySelector("p") ?? one).textContent.trim(), one.getAttribute("href")]));
            if (pictures) await page.screenshot({ path: `${pictures}/insights-${menu}-${status}.png` });
            return [status, links.length, links.filter(([, link]) => link.startsWith("/admin")), await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)];
        };
        out.admin = await look(boss, {}, "insights", "insights_menu");
        out.phone = await look(boss, { viewport: { width: 390, height: 844 } }, "all_pages", "full_menu");
        out.member = await look(user("ann.menu"), {}, "insights", "insights_menu");
        out.signedOut = await (await device(boss)).status("/admin/pages");
        // The circle in the bar: the first letter of the name, and the way to the account and out
        const one = await device(user("zoe.circle")), { page } = one;
        await one.signIn();
        await page.goto(`${address}/`);
        await page.waitForSelector(".me-button b");
        await page.click(".me-button");
        out.circle = [await page.innerText(".me-button"), await page.$$eval(".me-list > *", (all) => all.filter((it) => it.offsetHeight).map((it) => it.lastChild.textContent))];
        await page.click(".me-list button");
        await page.waitForFunction(() => !document.cookie.includes("offherd_signed_in=1"), null, { timeout: 9000 });
        out.left = (await page.context().cookies()).filter(({ name }) => name === "offherd_signed_in").length;
        return out;
    },
    // Takeover Odds, which only admins open. The figures are made up, the real count is private
    async frame() { // every page for admins under Insights has the site's own menu, and no name is there twice
        const out = { errors: [] };
        for (const [name, width] of [["computer", 1280], ["phone", 390]]) {
            const one = await device(boss, { viewport: { width, height: 844 } }), { page } = one;
            page.on("pageerror", (error) => out.errors.push(String(error)));
            page.on("console", (said) => { if (/Content Security/.test(said.text())) out.errors.push(said.text()); });
            await one.signIn();
            out[name] = [];
            for (const path of ["takeovers", "check-up", "fund-reports", "history"]) {
                await page.goto(`${address}/admin/${path}`);
                await page.waitForTimeout(500);
                out[name].push([path, await page.locator(".st-key-top_bar").isVisible(), await page.locator(".st-key-bottom_bar").isVisible(), await page.evaluate(() => { const ids = [...document.querySelectorAll("#page [id]")].map((it) => it.id); return [document.documentElement.scrollWidth - innerWidth, ids.filter((id) => document.querySelectorAll("#" + CSS.escape(id)).length > 1)]; })]);
            }
            const look = () => page.evaluate(() => document.documentElement.dataset.look ?? "light");
            const before = await look();
            await page.locator(".look-button").first().click();
            out[name].push(before !== await look());
        }
        out.alone = [await (await device(boss)).status("/admin/frame"), await (async () => { const admin = await device(boss); await admin.signIn(); return admin.status("/admin/frame"); })()];
        return out;
    },
    async odds() {
        const admin = await device(boss), { page } = admin, wrong = [], out = {}, signedOut = await (await device(boss)).call("/admin/takeovers");
        out.signedOut = [signedOut.status(), signedOut.headers().location];
        await admin.signIn("/admin/takeovers");
        out.noFile = [await admin.status("/admin/takeovers/odds"), await admin.status("/admin/takeovers/reading")];
        const past = { made: "2026-12-31", years: [2015, 2024], total: 202, better: 2, waits: [[0, 10, 200], [3, 9, 100], [6, 8, 50], [9, 6, 30], [12, 5, 10]], test: [[0, 5, 100, 5, 100], [3, 4, 50, 5, 50], [6, 4, 25, 4, 25], [9, 3, 15, 3, 15], [12, 3, 5, 2, 5]], sued: [["Gone", "Somebody", 2022, 1, "https://www.justice.gov/x"], ["Done <b>Co</b>", "Buyer", 2020, 0, "https://www.ftc.gov/y"]],
            more: { KO: { court: "Trial in June." } }, lands: { low: 0.8, high: 1.1, many: 30, below: 17, above: 13 }, warned: { over: ["Gone"], missed: ["Other"] }, kept: { since: "2026-12-31", days: 3, ended: [["Was Open", "Finished", "2027-01-06", 5, 12]] } };
        const put = async (key, data) => (await fetch(`${address}/backup/${key}`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(data).digest("hex") }, body: data })).ok && key;
        const part = await put("records/files/odds-0", JSON.stringify(past)), code = await put("records/files/odds-1", readFileSync(new URL("../takeover_reading.js", import.meta.url)));
        await put("records/lists/2027-01-08T134000Z.json", JSON.stringify({ saved: "", problems: [], files: [{ name: "scores/takeovers/odds.json", sha256: "", parts: [part] }, { name: "scores/takeovers/reading.js", sha256: "", parts: [code] }] }));
        const offer = { ticker: "AAPL", company: "Cash Co", buyer: "Buyer", logo: "", signed: "2026-12-18", days: 20, price: 14, worth: 20, before: 10, beforeDay: "2026-12-01", about: true, shares: false, cash: 20, ratio: null, pays: "", extra: "", deal: 2e9, step: "Vote", stepDay: "2027-02-03", stage: "vote", note: "Why so far", expected: "Around January 7, 2028", closing: ["2028-01-07", "2028-01-07"], url: "https://www.sec.gov/Archives/x.htm", read: "2026-12-31" };
        const offers = [{ ...offer, ticker: "OLD", company: "Old <b>Co</b>", days: 400, shares: true }, { ...offer, ticker: "KO", company: "Long Name (Sued Co)", days: 300, step: "Regulator sued", shares: true }, { ...offer, ticker: "NEAR", company: "Near", days: 100, price: 19.9 }, offer, { ...offer, ticker: "LOW", company: "Small", before: 19 }, { ...offer, ticker: "TOP", company: "Over", price: 21 }, { ...offer, ticker: "DAY", company: "No Day", closing: null, expected: "" }, { ...offer, ticker: "NO", company: "No Old", before: null }];
        await page.route("**/takeovers.json", (route) => route.fulfill({ json: { day: "2027-01-07", rates: [[0.5, 4], [1, 5]], offers, over: [] } }));
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (one) => { if (/Content Security/.test(one.text())) wrong.push(one.text()); });
        const wide = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth), text = (place) => page.locator(place).allInnerTexts();
        await page.goto(`${address}/admin/takeovers`);
        await page.locator(".case h2").waitFor();
        out.groups = await page.locator("#picture .wait").evaluateAll((all) => all.map((one) => [one.querySelector(".when b").textContent, one.querySelector(".share b").textContent, [...one.querySelectorAll(".dot > span:last-child")].map((dot) => dot.textContent)]));
        out.lead = [...await text(".case h2"), ...await text(".case .meters small:last-child")];
        await page.locator("#picture .find").fill("near");
        out.found = await text(".case h2");
        await page.getByRole("tab", { name: "Open Deals" }).click();
        out.list = await page.locator(".it").evaluateAll((all) => all.map((one) => [one.querySelector("b").textContent, ...[...one.querySelectorAll(".right")].map((part) => part.textContent)]));
        await page.locator(".it", { hasText: "Cash Co" }).click();
        out.sum = await text(".proof dd");
        await page.locator(".what input").fill("14");
        out.lands = await text(".what b");
        await page.locator(".it", { hasText: "Sued Co" }).click();
        out.sued = [...await text(".answer"), (await text(".why dd")).includes("Trial in June.")];
        await page.goBack();
        out.back = await text(".title h2");
        await page.reload();
        await page.locator(".title h2").waitFor();
        out.stays = await text(".title h2");
        await page.getByRole("tab", { name: "Track Record" }).click();
        out.record = [await text("#record .card:first-child tr:last-child td"), await text("#record .duo .table td"), await text(".suits a")];
        out.wide = await wide();
        await page.setViewportSize({ width: 360, height: 780 });
        await page.goto(`${address}/admin/takeovers#deals`);
        await page.reload();
        await page.locator(".it").first().waitFor();
        out.phone = [await page.locator(".mid").isVisible(), await text(".it .cost >> nth=3"), await wide()];
        await page.locator(".it", { hasText: "Cash Co" }).click();
        out.phone.push(await page.locator(".left").isVisible(), await wide());
        out.errors = wrong;
        return out;
    },
    // The check-up of funds, which is only for admins until its prices are licensed. The file is made by test_admin.py
    async fundReports() {
        const admin = await device(boss), { page } = admin, wrong = [], out = {}, signedOut = await (await device(boss)).call("/admin/fund-reports"), file = readFileSync(pictures);
        out.signedOut = [signedOut.status(), signedOut.headers().location];
        out.other = await (await device(boss)).status("/admin/fund-reports/names");
        await admin.signIn("/admin/fund-reports");
        out.noFile = await admin.status("/admin/fund-reports/names");
        await fetch(`${address}/backup/records/fund-check/grades.bin`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(file).digest("hex") }, body: file });
        const holdings = readFileSync(pictures.replace("grades.bin", "holdings.bin")); // what the funds own
        await fetch(`${address}/backup/records/fund-check/holdings.bin`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(holdings).digest("hex") }, body: holdings });
        const found = await admin.json("/admin/fund-reports/of?fund=fcnkx");
        out.found = [found.fund.name, found.fund.grade, found.fund.years.length, found.owns.fund.count > 100, found.owns.rival.ticker, found.owns.near.map((one) => [one.ticker, one.share > 0.3])];
        out.wrong = [await admin.status("/admin/fund-reports/of?fund=ZZZZ"), await admin.status("/admin/fund-reports/of?fund=constructor"), await admin.status("/admin/fund-reports/other")];
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (one) => { if (/Content Security/.test(one.text())) wrong.push(one.text()); });
        await page.goto(`${address}/admin/fund-reports`);
        await page.locator(".hits .nm").first().waitFor(); // the headings come first
        out.all = await page.locator(".hits .nm").count(); // without the one that not everybody can buy
        await page.getByRole("button", { name: /^All 4$/ }).click();
        out.every = await page.locator(".hits .nm").count();
        await page.getByRole("button", { name: "E", exact: true }).click();
        out.withE = await page.locator(".hits .nm").allTextContents();
        await page.getByRole("group", { name: "Grade" }).getByRole("button", { name: "Any Grade" }).click();
        await page.locator(".find input").fill("fcntx");
        await page.locator(".hits .nm").first().click();
        await page.locator(".grade").waitFor();
        out.report = [await page.locator("h1:visible").textContent(), await page.locator(".grade").textContent(), await page.locator("#part-Summary .q").allTextContents(), await page.locator("#part-Holdings .wideown li").count(), new URL(page.url()).search];
        for (const name of ["Holdings", "Cost", "Record", "Grade"]) { await page.getByRole("tab", { name }).click(); out.report.push(await page.locator("section:visible").count()); }
        await page.goto(`${address}/admin/fund-reports`);
        await page.getByRole("button", { name: "Compare Fidelity Contrafund" }).click();
        await page.getByRole("button", { name: "Compare Test Index Fund" }).click();
        await page.getByRole("button", { name: "Compare", exact: true }).click();
        await page.locator("table.side").waitFor();
        out.compared = [await page.locator("h1:visible").textContent(), new URL(page.url()).search, await page.locator(".chip").count()];
        await page.getByRole("button", { name: "Take out Test Index Fund" }).click();
        await page.locator("table.side").waitFor({ state: "detached" });
        out.compared.push(await page.locator("h1:visible").textContent());
        await page.goto(`${address}/admin/fund-reports?fund=NEWWX`);
        await page.locator(".tabs").waitFor();
        out.young = [await page.locator(".grade").count(), await page.locator(".alert").first().textContent()];
        await page.getByRole("tab", { name: "Holdings" }).click();
        out.young.push(await page.locator("section:visible h2").allTextContents());
        // What visitors get: another page without the grade, in the words, the code and the figures. An admin gets the same one there
        const visitor = await device(boss), said = [], theirs = visitor.page;
        out.open = [await visitor.status("/fund-reports/of?fund=ZZZZ"), await visitor.status("/fund-reports/other"), await theirs.goto(`${address}/fund-reports`).then((answer) => [answer.status(), answer.headers()["x-robots-tag"] ?? ""])];
        theirs.on("pageerror", (error) => wrong.push(String(error)));
        theirs.on("console", (one) => { if (/Content Security/.test(one.text())) wrong.push(one.text()); });
        theirs.on("response", async (one) => { if (one.url().includes("/fund-reports")) said.push(await one.text().catch(() => "")); });
        for (const [asked, shown] of [["", ".tl"], ["?tab=funds", ".ls tbody a"], ["?fund=FCNTX", ".ans"], ["?tab=mine", ".say1:visible"], ["?compare=FCNTX,VOO", "table.side"], ["?tab=table", ".hits .nm"]]) { await theirs.goto(`${address}/fund-reports${asked}`); await theirs.locator(shown).first().waitFor(); }
        out.open.push(await theirs.title(), await theirs.getByRole("group", { name: "Grade" }).count());
        const names = await visitor.json("/fund-reports/names"), one = await visitor.json("/fund-reports/of?fund=FCNTX");
        out.open.push(said.length > 9, said.flatMap((text) => text.match(/.{0,40}(?:grade|"odds"|"past"|"cuts").{0,20}/gi) ?? []), names.funds.map((fund) => fund[4]), one.fund.signs.map(([place]) => place !== null));
        await page.goto(`${address}/fund-reports`);
        await page.locator(".tl").first().waitFor();
        out.open.push(/grade/i.test(await page.content()));
        await page.goto(`${address}/admin/fund-reports?fund=FCNTX`); // the grades have the older page for themselves
        await page.locator(".grade").waitFor();
        out.open.push(new URL(page.url()).pathname + new URL(page.url()).search);
        out.errors = wrong;
        return out;
    },
    async newFundReports() { // the page for everybody, with the files that the test before this one has put there
        const visitor = await device(boss), { page } = visitor, wrong = [], out = {}, file = readFileSync(pictures), lists = readFileSync(pictures.replace("grades.bin", "holdings.bin"));
        for (const [name, body] of [["grades", file], ["holdings", lists]]) await fetch(`${address}/backup/records/fund-check/${name}.bin`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(body).digest("hex") }, body });
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (one) => { if (/Content Security/.test(one.text())) wrong.push(one.text()); });
        const answer = await page.goto(`${address}/fund-reports`);
        out.opened = [answer.status(), answer.headers()["x-robots-tag"] ?? "", /grade/i.test((await answer.text()).split("admin-page").slice(1).join())];
        const title = page.locator(".mn h2"), own = page.locator(".ow"), fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
        await page.locator(".tl").first().waitFor();
        out.first = [await title.textContent(), await page.locator(".ch > button").count(), await fits()];
        await page.locator(".ch > button").nth(1).click();
        out.other = await title.textContent();
        await page.getByRole("link", { name: "Funds", exact: true }).click();
        await page.locator(".ls input").fill("fcntx");
        await page.locator(".ls tbody a").first().click();
        await page.locator(".ans").waitFor();
        out.fund = await page.locator(".ans").textContent();
        out.parts = [];
        for (const tab of await page.getByRole("tab").all()) { await tab.click(); out.parts.push(await tab.textContent(), await page.locator("[role=tabpanel]:visible section").count() > 0); }
        await page.getByRole("button", { name: "+ My Funds" }).click();
        await page.getByRole("link", { name: "My Funds" }).click();
        await own.first().waitFor();
        out.mine = [await own.count(), await page.locator(".say1:visible").textContent(), await page.locator(".ex").count()];
        await page.goto(`${address}/fund-reports?compare=FCNTX,VOO`);
        await page.locator("table.side").waitFor();
        out.compared = [await page.locator(".cmp h1").textContent(), await fits()];
        out.old = [await visitor.status("/fund-reports/of?fund=SCHD"), await visitor.status("/fund-reports/of?fund=SCHD&new=1")]; // the funds without a grade only for a page that asks for them
        out.errors = wrong;
        return out;
    },
    async checkUp() {
        const admin = await device(boss), { page } = admin, wrong = [], out = {}, signedOut = await (await device(boss)).call("/admin/check-up"), file = readFileSync(pictures);
        out.signedOut = [signedOut.status(), signedOut.headers().location];
        await admin.signIn("/admin/check-up");
        out.noFile = await admin.status("/admin/check-up/about");
        await fetch(`${address}/backup/records/fund-check/check-up.bin`, { method: "PUT", headers: { authorization: "Bearer copy-key", "x-sha256": createHash("sha256").update(file).digest("hex") }, body: file });
        const known = await admin.json("/admin/check-up/of?names=QQQ,KO,RGAFX,ZZZZ,constructor");
        out.known = [Object.keys(known.funds).sort(), Object.keys(known.stocks), known.unknown, known.renamed];
        out.wrong = [await admin.status("/admin/check-up/of?names="), await admin.status(`/admin/check-up/of?names=${Array(61).fill("KO")}`), await admin.status("/admin/check-up/other")];
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (one) => { if (/Content Security/.test(one.text())) wrong.push(one.text()); });
        await page.goto(`${address}/admin/check-up`);
        await page.locator("#own").waitFor();
        out.tabs = [];
        for (const tab of await page.locator(".parts button").all()) { await tab.click(); out.tabs.push(await page.locator("section:visible").evaluateAll((all) => all.map((one) => one.id).join(" "))); }
        out.example = await page.locator("h1").textContent();
        await page.getByRole("button", { name: "Type Your Own" }).click();
        await page.locator("#rows input").first().fill("FCNTX");
        await page.locator("#rows input").nth(1).fill("10,000");
        await page.getByRole("button", { name: "Add a Row" }).click();
        await page.locator("#rows input").nth(2).fill("hello");
        await page.getByRole("button", { name: "Check", exact: true }).click();
        await page.waitForFunction(() => /FCNTX/.test(document.querySelector("h1").textContent) && document.querySelector("#change:not([hidden])"));
        out.typed = [await page.locator("section").count(), (await page.locator("#hint").textContent()).includes("hello")];
        await page.locator(".parts button", { hasText: "What If" }).click();
        await page.locator("#try input").nth(0).fill("50%");
        await page.locator("#try input").nth(1).fill("vxus");
        await page.getByRole("button", { name: "Show the Change" }).click();
        await page.waitForFunction(() => document.querySelector("#try tbody tr td:last-child").textContent !== "–");
        out.tried = [await page.locator("#try tbody tr").count(), await page.locator("#try .mv li").count(), await page.locator("#try tbody tr").nth(2).locator("td").allTextContents()];
        await page.evaluate((text) => localStorage.setItem("offherd:portfolio", text), JSON.stringify(book));
        await page.reload();
        await page.locator("#shown section:visible").first().waitFor();
        out.saved = await page.locator("#whose button:not([hidden])").allTextContents();
        out.errors = wrong;
        return out;
    },
    async control() {
        await at(OPEN);
        const ann = await device(user("ann")), admin = await device(boss), id = user("ann").sub, act = async (what, more = {}) => { const answer = await admin.call("/admin/account", { id, do: what, ...more }); return answer.status(); };
        await ann.signIn(); await admin.signIn();
        const out = { saved: [await save(ann, "portfolio", book), await save(ann, "watchlist", ["KO"])] };
        const seen = await admin.json(`/admin/account?id=${encodeURIComponent(id)}`);
        out.seen = [seen.log[0].done, seen.email, seen.way, JSON.parse(seen.lists.portfolio.text).lots.length, seen.lists.watchlist.text, seen.address, seen.since];
        out.changed = [await act("save", { name: "watchlist", rev: 1, text: '["KO","NKE"]' }), await act("save", { name: "watchlist", rev: 1, text: "[]" }), await act("save", { name: "gone", rev: 1, text: "[]" })];
        out.theirs = (await ann.json("/account/lists")).lists.watchlist;
        out.signOut = [await act("sign-out"), await ann.status("/account/lists")];
        await new Promise((done) => setTimeout(done, 1100));
        await ann.signIn();
        out.again = await ann.status("/account/lists");
        out.block = [await act("block"), await ann.status("/account/lists"), await save(ann, "watchlist", [], 2), await ann.status("/tables/KO?table=ratios", {}), (await admin.json("/admin/counts")).blocked];
        out.unblock = [await act("unblock"), await ann.signIn(), await ann.status("/account/lists"), (await ann.json("/account/lists")).lists.watchlist.text];
        out.admins = [(await admin.call("/admin/account", { id: boss.sub, do: "block" })).status(), (await admin.call("/admin/account", { id: boss.sub, do: "delete", sure: boss.email })).status()];
        out.wrong = [await act("delete"), await act("delete", { sure: "other@example.com" }), await act("constructor"), await act("save", { name: "watchlist", rev: 2, text: "x" }), (await admin.call("/admin/account", { id: "../x", do: "block" })).status()];
        out.deleted = [await act("delete", { sure: user("ann").email.toUpperCase() }), await ann.status("/account/lists"), await admin.status(`/admin/account?id=${encodeURIComponent(id)}`), await act("block")];
        const { log } = await admin.json("/admin/log"), mine = log.filter((entry) => entry.account === seen.code);
        out.log = mine.reverse().map(({ what, done }) => `${what}${done ? "" : "?"}`);
        out.private = !JSON.stringify(log).includes(user("ann").email) && !JSON.stringify(log).includes(id) && log.every((entry) => entry.admin === boss.email);
        return out;
    },
    // Before the day in the Privacy page nobody's lists can be opened, only the admin's own
    async notYet() {
        const ann = await device(user("ann")), admin = await device(boss), id = user("ann").sub;
        await ann.signIn(); await admin.signIn();
        await save(ann, "watchlist", ["KO"]);
        await at(Date.parse("2027-01-06T23:59:00Z"));
        const one = await admin.json(`/admin/account?id=${encodeURIComponent(id)}`), own = await admin.json(`/admin/account?id=${encodeURIComponent(boss.sub)}`);
        return { lists: one.lists, since: one.since, own: own.since, save: await admin.status("/admin/account", { id, do: "save", name: "watchlist", rev: 1, text: null }), block: await admin.status("/admin/account", { id, do: "sign-out" }) };
    },
    async noRights() {
        const admin = await device(boss);
        await admin.signIn();
        await set({ allowed: false });
        const answer = await admin.call("/admin/accounts"), said = (await answer.json()).error;
        await set({});
        return [answer.status(), said.includes("read:users"), await admin.status("/admin/accounts")];
    },
    // What an admin sees and presses, with names that try to be code
    async page() {
        await at(OPEN);
        const day = (back) => new Date(OPEN - back * 864e5).toISOString(), first = ["Maya", "Daniel", "Priya", "Tom", "Elena", "Jonas", "Aisha", "Lucas", "Grace", "Omar"], last = ["Brooks", "Rao", "Keller", "Santos", "Lind", "Osei"];
        await set({ people: Array.from({ length: 57 }, (_, n) => { const who = `${first[n % 10]} ${last[n % 6]}`, email = `${who.toLowerCase().replace(" ", ".")}${n}@example.com`; return { user_id: n % 3 ? `google-oauth2|made-${n}` : `auth0|made-${n}`, name: n % 7 ? who : email, email, email_verified: n % 9 !== 3, created_at: day(n * 1.7 + 1), last_login: day(n % 40), logins_count: 1 + n % 12, blocked: n === 5 }; }) });
        const ann = await device(user("ann", { name: "<img src=x onerror=document.title='bad'>" })), phone = Boolean(process.env.PHONE);
        await ann.signIn();
        const admin = await device(boss, phone ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }), { page } = admin, wrong = [], shot = async (what) => { if (pictures) await page.screenshot({ path: `${pictures}/${what}.png`, fullPage: true }); };
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (line) => { if (line.type() === "error" && !line.location().url.includes("/live/")) wrong.push(line.text()); });
        page.on("dialog", (dialog) => dialog.accept());
        const wide = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        await admin.signIn("/admin");
        await page.goto(`${address}/admin#accounts`);
        const row = (text) => page.locator("#people button", { hasText: text }), fits = (text) => page.locator("#state", { hasText: text }).waitFor();
        await row("Boss").first().waitFor();
        await page.getByText("signed in within 30 days").waitFor();
        const out = { at: new URL(page.url()).pathname, total: parseInt(await page.locator("#some b").textContent(), 10) >= 59, rows: await page.locator("#people button").count(), blocked: /[1-9]\d* blocked/.test(await page.locator("#some").textContent()) };
        await shot("list");
        out.wide = [await wide()];
        await page.locator("#after").click();
        await page.getByText("Page 2 of 2").waitFor();
        out.only = [];
        for (const name of ["Blocked", "Not Confirmed", "New This Week", "All"]) { // each asks again, from the first page
            await page.locator("#filters").getByRole("button", { name, exact: true }).click();
            if (name === "All") await page.getByText("Page 1 of 2").waitFor(); else await fits("fit");
            out.only.push(await page.locator("#people .tag").evaluateAll((tags) => [...new Set(tags.map((one) => one.textContent))].sort().join()));
        }
        await page.locator("#q").fill(user("ann").email);
        await page.getByRole("button", { name: "Search", exact: true }).click();
        await fits("1 account fits");
        out.title = await page.title();
        await save(ann, "portfolio", book); await save(ann, "watchlist", ["KO", "AAPL"]); await save(ann, "watchlists", { lists: [{ name: "Growth", stocks: ["NKE"] }] });
        await set({ people: [{ user_id: user("ann").sub, name: "Ann Example", email: user("ann").email, email_verified: true, created_at: day(9), last_login: day(1), last_ip: "203.0.113.7", logins_count: 6 }] });
        await row(user("ann").email).click();
        await page.getByRole("heading", { name: "Retirement" }).waitFor();
        out.beside = await page.locator("#people").isVisible() !== phone;
        await shot("account");
        out.wide.push(await wide());
        const box = page.locator(".box", { has: page.getByRole("heading", { name: "Portfolios", exact: true }) }), lists = async () => (await ann.json("/account/lists")).lists;
        await box.getByRole("button", { name: "Change" }).click();
        await box.getByLabel("Shares of NKE").fill("12.5");
        await box.getByLabel("Remove KO").click();
        await shot("change");
        await box.getByRole("button", { name: "Save Changes" }).click();
        await page.getByText("Saved. Their browsers").waitFor();
        out.lots = JSON.parse((await lists()).portfolio.text);
        const named = page.locator(".box", { has: page.getByRole("heading", { name: "Watchlist", exact: true }) });
        await named.getByRole("button", { name: "Change" }).click();
        await named.getByRole("button", { name: "Remove Everything Here" }).click();
        await page.getByText("Removed.").waitFor();
        out.emptied = (await lists()).watchlist.text;
        await page.locator(".act").getByRole("button", { name: /^Block/ }).click();
        await page.locator(".act").getByRole("button", { name: /^Unblock/ }).waitFor();
        await page.locator(".act").getByRole("button", { name: /^Delete/ }).click();
        const sure = page.getByRole("button", { name: "Delete for Good" });
        out.careful = await sure.isDisabled();
        await page.getByPlaceholder(user("ann").email).fill(user("ann").email);
        await shot("delete");
        await sure.click();
        await page.getByText("The account is deleted.").waitFor();
        await fits("No account fits this.");
        await page.locator("#log summary").click();
        await page.locator("#entries").getByText("Deleted it").first().waitFor();
        await page.locator("#q").fill(""); await page.getByRole("button", { name: "Search", exact: true }).click(); await row("Boss").first().waitFor();
        await shot("log");
        out.wide.push(await wide());
        await page.goto(`${address}/account`);
        await page.getByRole("link", { name: "Look After All Accounts" }).click();
        await page.locator("#tabs").getByRole("link", { name: "Accounts" }).click();
        await row("Boss").first().waitFor();
        return { ...out, wrong };
    },
    // Posts from the private storage: what an admin decides, what a visitor then sees, and what is counted
    async posts() {
        await at(OPEN); await fill();
        const admin = await device(boss), out = {}, KEY = { authorization: "Bearer copy-key" };
        await admin.signIn();
        const all = async () => Object.fromEntries((await admin.json("/admin/posts")).posts.map((post) => [post.slug, post.state])), act = (slug, what, more) => admin.status("/admin/post", { slug, do: what, ...more });
        out.states = await all();
        out.private = [await admin.status("/go/picture/first"), (await admin.call("/go/instagram")).headers().location];
        out.decided = [await act("first", "approve"), await act("held", "approve"), await act("gone", "approve"), await act("first", "constructor"), await act("first", "change", { networks: ["myspace"] }), await act("first", "change", { title: "New <b>Title</b>" })];
        out.approved = (await all()).first;
        await fill(2, 1);
        out.newer = (await all()).first; // a yes counts only for what was shown
        out.posted = [await act("first", "approve"), await act("first", "posted")];
        const grid = await (await admin.call("/go/instagram")).text();
        out.public = [await admin.status("/go/picture/first"), grid.includes("New &#60;b&#62;Title"), grid.includes("Second"), (await admin.call("/go/x/first")).headers().location, (await admin.call("/go/x/nothing")).headers().location, await admin.status("/go/myspace")];
        const part = await admin.context.request.fetch(`${address}/admin/file?slug=first&n=0`, { headers: { range: "bytes=2-4" } });
        out.part = [part.status(), await part.text(), part.headers()["content-range"]];
        out.file = [(await admin.call("/admin/file?slug=first&n=0&save")).headers()["content-disposition"], await admin.status("/admin/file?slug=first&n=9"), await admin.status("/admin/file?slug=first&n=constructor")];
        // The link leads to the page, which tells once where somebody came from and drops it from its address
        const { page } = await device(user("eve")), told = [];
        await page.addInitScript(() => Object.defineProperty(navigator, "webdriver", { get: () => false }));
        await page.route("**/visit", (route) => { told.push(...route.request().postDataJSON()); return route.fulfill({ status: 204 }); });
        await page.goto(`${address}/go/x/first`);
        await page.waitForFunction(() => !location.search);
        await page.mouse.move(200, 200); await page.mouse.move(260, 240); await page.mouse.click(5, 5);
        for (let n = 0; n < 40 && !told.length; n += 1) await page.waitForTimeout(250);
        out.link = [page.url().slice(address.length), told.filter((what) => what !== "page").sort()];
        // Somebody comes by a post, looks at a page and opens an account
        const ann = await device(user("ann")), visit = (one, what) => one.call("/visit", what, { "user-agent": "Mozilla/5.0 (Macintosh)" }).then((answer) => answer.status());
        out.visit = [await visit(ann, ["page", "at./stock/KO", "from.x.first"]), await visit(ann, ["page", "at./<script>"]), await visit(await device(user("bob")), ["page", "from.x.nothing"])];
        await set({ people: [{ user_id: user("ann").sub, name: "Ann", email: user("ann").email, email_verified: true, created_at: new Date(OPEN + 6e4).toISOString() }] });
        await ann.signIn(); await visit(ann, ["page"]); await visit(ann, ["page"]);
        await admin.status("/admin/numbers", { slug: "first", network: "x", views: 1200, likes: 8, comments: null, shares: 0 });
        out.wrong = [await admin.status("/admin/numbers", { slug: "first", network: "x", views: -1, likes: 0, comments: 0, shares: 0 }), await admin.status("/admin/network", { name: "X" }), await admin.status("/admin/network", { name: "YouTube" }), await admin.status("/admin/network", { name: "" })];
        const { came, numbers, networks } = await admin.json("/admin/posts");
        out.results = [came, numbers.first.x.views, networks.map((one) => one.name)];
        await at(OPEN + 864e5);
        out.opened = (await admin.json("/admin/visits")).opened;
        out.agent = [(await (await admin.context.request.fetch(`${address}/backup/decisions`, { headers: KEY })).json()).posts.first.state, await admin.status("/backup/decisions")];
        const { log } = await admin.json("/admin/log");
        out.log = [...new Set(log.map((entry) => entry.what))].filter((what) => what.startsWith("marketing")).sort();
        return out;
    },
    // The other three tabs as an admin presses them
    async tabs() {
        await at(OPEN); await fill();
        const run = (conclusion, hours, status = "completed") => ({ status, conclusion, updated_at: new Date(OPEN - hours * 36e5).toISOString(), html_url: "https://github.com/someone/site/actions/runs/1" });
        await fetch(`${address}/test/runs`, { method: "POST", body: JSON.stringify({ good: [run("cancelled", 1), run("success", 5), run("failure", 29)], bad: [run(null, 0, "in_progress"), run("failure", 3), run("success", 27)], late: [run("success", 50)] }) });
        await fetch(`${address}/test/visits`, { method: "POST", body: JSON.stringify([["20261230", "new"], ["20261230", "new"], ["20270105", "new"], ["20270106", "back"], ["20270106", "looked"], ["20270106", "at./stock/KO"], ["20270106", "read.us.2026-12-30-not-a-story"]]) });
        const phone = Boolean(process.env.PHONE), admin = await device(boss, phone ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }), { page } = admin, wrong = [], wide = [], out = { wrong, wide };
        page.on("pageerror", (error) => wrong.push(String(error)));
        page.on("console", (line) => { if (line.type() === "error" && !line.location().url.includes("/live/")) wrong.push(line.text()); });
        page.on("dialog", (dialog) => dialog.accept());
        const seen = async (what) => { wide.push(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)); if (pictures) await page.screenshot({ path: `${pictures}/${what}.png`, fullPage: true }); }, title = (text) => page.getByRole("heading", { level: 2, name: text }).waitFor(), part = (name) => page.locator("#tab .pills").getByRole("link", { name }).click(), open = (name) => page.locator("#tabs").getByRole("link", { name }).click();
        await admin.signIn("/admin");
        await page.goto(`${address}/admin`);
        await page.locator(".kpi small", { hasText: "In 7 days" }).waitFor();
        await page.locator(".kpi small", { hasText: "Strategies, Fund Reports" }).waitFor();
        out.numbers = [await page.locator(".kpi b").first().textContent(), await page.locator(".kpi b").nth(3).textContent()];
        out.running = await page.locator(".run .ln:not(.fold)").evaluateAll((all) => all.map((one) => `${one.querySelector("b").textContent}: ${one.lastChild.textContent}`));
        await seen("overview");
        await page.locator(".ms").getByRole("button", { name: "New Accounts" }).click();
        await page.locator('svg[aria-label^="New Accounts per day"]').waitFor();
        await page.locator(".dec button.cv").click(); // the picture of the next post, large
        await page.waitForFunction(() => document.querySelector("dialog img")?.naturalWidth === 1);
        await page.keyboard.press("Escape");
        await page.locator("dialog").waitFor({ state: "detached", timeout: 5000 });
        await page.locator(".dec").getByRole("button", { name: "Not This One" }).click();
        await page.locator(".dec h2", { hasText: "Second" }).waitFor();
        out.decided = await page.locator(".kpi b").first().textContent();
        await open("Visitors");
        await title("4 Visits in"); await seen("visitors");
        out.visitors = [await page.locator(".fn", { hasText: "KO" }).count(), await page.locator(".fn", { hasText: "Not A Story" }).count()];
        await page.locator("#tab .pills").getByRole("button", { name: "7 Days" }).click();
        await title("2 Visits in 7 Days");
        await open("Marketing");
        await page.locator("#tab .ls").waitFor(); await seen("plan");
        await part("Library");
        await title("1 Post You Can Use"); await seen("library");
        await page.locator(".sh a", { hasText: "First" }).click();
        await title("First");
        await page.getByRole("button", { name: "Use It After All" }).click();
        await page.getByRole("button", { name: "Approve", exact: true }).waitFor(); await seen("post");
        await page.getByRole("link", { name: "Next Waiting Post" }).click();
        await title("Second");
        await page.getByRole("link", { name: "Next Waiting Post" }).click();
        await title("First");
        await page.locator(".md button.cv").first().click();
        await page.waitForFunction(() => document.querySelector("dialog img")?.naturalWidth === 1); await seen("large");
        await page.keyboard.press("Escape");
        await page.locator("dialog").waitFor({ state: "detached", timeout: 5000 });
        out.closed = await page.locator("dialog").count();
        await page.getByRole("button", { name: "Change" }).click();
        await page.getByLabel("Title").fill("First, Changed");
        await page.getByRole("button", { name: "Save" }).click();
        await title("First, Changed");
        await page.getByRole("button", { name: "Approve", exact: true }).click();
        await open("Overview");
        await page.locator(".due", { hasText: "1 post is due: First, Changed" }).getByRole("link", { name: "Open It" }).click();
        await page.getByRole("button", { name: "Mark as Posted" }).click();
        await page.locator(".md dd", { hasText: "Jan 8, 2027" }).first().waitFor();
        await part("Results");
        await page.getByRole("button", { name: "Type In Numbers" }).click();
        await page.locator("form select").nth(1).selectOption("x");
        await page.getByLabel("Views").fill("1234");
        await page.getByRole("button", { name: "Save" }).click();
        await page.getByText("Saved.", { exact: true }).waitFor();
        await page.getByRole("button", { name: "Done" }).click();
        await page.locator(".figs").first().getByText("1,234").waitFor(); await seen("results");
        await part("Plan");
        await page.getByRole("link", { name: "Add a Post" }).click();
        await page.locator("#files").setInputFiles({ name: "Card one.png", mimeType: "image/png", buffer: DOT });
        await page.getByLabel("Title").fill("Our Own <i>Card</i>");
        await seen("add");
        await page.getByRole("button", { name: "Add", exact: true }).click();
        await title("Our Own <i>Card</i>");
        await page.waitForFunction(() => document.querySelector(".show img")?.naturalWidth === 1);
        await page.getByRole("button", { name: "Delete" }).click();
        await title("2 Posts You Can Use");
        await open("System");
        await page.locator(".jb").waitFor(); await seen("jobs");
        out.jobs = await page.locator(".jb > div").evaluateAll((all) => all.map((one) => [one.querySelector("b").textContent, one.querySelector(".when b")?.textContent ?? "", [...one.querySelectorAll(".dt i")].map((light) => light.className || "ok").join(" ")]));
        await part("Costs");
        await page.getByText("$17 to $22 a month.").waitFor(); await seen("costs");
        await page.goto(`${address}/admin#records`); // where the records were before
        await page.getByText("1 day is missing.").waitFor(); await seen("records");
        out.missing = await page.locator(".dy .missing").evaluateAll((all) => all.map((one) => one.title));
        await part("Jobs"); await page.locator(".jb").waitFor();
        await page.goBack(); await page.locator(".cal").waitFor();
        return out;
    },
};
console.log(JSON.stringify(await cases[name]()));
await browser.close();
