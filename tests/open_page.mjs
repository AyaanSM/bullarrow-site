// What a visitor does on the Portfolio page of the fast site while it changes under them, in a real browser. test_open_page.py runs it.
//     node open_page.mjs ADDRESS CASE      ADDRESS is where the built site is served

import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright");
const [address, name] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage();
page.setDefaultTimeout(40000);
await page.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));

let published = false; // the site has a new version, whose files have other names, and the old names are gone
const NEW = "/new-version";
await page.route((url) => !url.pathname.startsWith("/python/"), async (route) => {
    const { pathname } = new URL(route.request().url());
    const kept = /^\/(assets|pieces)\//.test(pathname), renamed = pathname.startsWith(NEW);
    if (!published || (!kept && !renamed && pathname !== "/portfolio")) return route.continue();
    if (kept) return route.fulfill({ status: 404, body: "gone" });
    const answer = await route.fetch({ url: address + pathname.replace(NEW, "") });
    if (!/(\.json|portfolio)$/.test(pathname)) return route.fulfill({ response: answer });
    return route.fulfill({ response: answer, body: (await answer.text()).replaceAll('"/assets/', `"${NEW}/assets/`) });
});

const button = (words) => page.getByRole("button", { name: words, exact: true });
const rows = page.locator(".pe-name b"), save = page.locator(".st-key-portfolio_save button");
async function add(ticker, shares) {
    const before = await rows.count();
    await page.locator(".picker input").click();
    await page.keyboard.type(ticker, { delay: 30 });
    await page.locator("#matches [role=option]").first().click();
    await page.locator('input[data-id^="listed_shares"]').click();
    await page.keyboard.type(shares, { delay: 30 });
    await button("Add").click();
    await rows.nth(before).waitFor();
}
const open = async () => { await page.goto(`${address}/portfolio`, { waitUntil: "load" }); await button("Add Ticker").click(); await save.waitFor(); };
const saved = async () => { await page.waitForFunction(() => localStorage.getItem("offherd:portfolio")); return page.evaluate(() => JSON.parse(localStorage.getItem("offherd:portfolio")).lots.map(({ ticker, shares }) => [ticker, shares])); };

const cases = {
    async namedParts() { // the search leads to one part of a company's page
        const found = {};
        for (const part of ["cash-flow", "debt-due"]) { // without known dates its debt is in the balance sheet
            await page.goto("about:blank");
            await page.goto(`${address}/stock/KO#${part}`, { waitUntil: "load" });
            await page.waitForFunction(() => !window.offherdAim);
            found[part] = await page.locator('.st-key-block_financials [role="tab"][aria-selected="true"]').textContent();
        }
        return found;
    },
    async rememberedMissing() { // the browser keeps the answer that the files are missing from an earlier visit
        await page.route(/\/assets\/kept\./, (route) => (/\?again=/.test(route.request().url()) ? route.fallback() : route.fulfill({ status: 404, body: "gone" })));
        await open();
        await add("KO", "6");
        await save.click();
        return { lots: await saved(), said: await page.locator(".toast").allInnerTexts() };
    },
    async lastVisit() { // the page of the last visit has old prices. The value is new before Python is there, and the rest is marked until it is
        const worth = page.locator('[data-now-worth="value"] b'), old = page.locator("#page[data-old]");
        await page.addInitScript(() => localStorage.getItem("offherd:portfolio") || localStorage.setItem("offherd:portfolio", JSON.stringify({ names: ["Mine", "Other"], open: 1, lots: [{ ticker: "KO", shares: 1000, cost: 50, date: null }, { ticker: "NKE", shares: 3, cost: 50, date: null, in: 1 }, { ticker: "KO", shares: 2, cost: 40, date: null, in: 1 }] })));
        await page.goto(`${address}/portfolio`);
        await worth.waitFor();
        const right = await page.locator(".pf-facts > [data-now-worth]").allInnerTexts();
        await page.evaluate(() => { document.querySelectorAll("[data-now-worth] :is(b, small)").forEach((figure) => { figure.textContent = "old"; figure.className = ""; }); });
        let release;
        const held = new Promise((done) => { release = done; });
        await page.route("/python/**", async (route) => { await held; await route.continue(); });
        await page.reload();
        await page.locator('[data-now-worth="value"][data-fresh]').waitFor();
        const early = await page.locator(".pf-facts > [data-now-worth]").allInnerTexts(), marked = await old.count();
        await page.goto("about:blank"); // left before Python was there, so this version isn't kept
        await page.goto(`${address}/portfolio`);
        await page.locator('[data-now-worth="value"][data-fresh]').waitFor();
        const leftOut = await page.locator('[data-now-worth="today"][data-fresh]').count();
        release();
        await old.waitFor({ state: "detached" });
        const late = await page.locator(".pf-facts > [data-now-worth]").allInnerTexts();
        return { figures: right.length, early: early.join() === right.join(), marked, again: leftOut, late: late.join() === right.join() };
    },
    async droppedFiles() { // the connection drops while Python and the tables are on their way
        const dropped = new Set();
        await page.addInitScript(() => localStorage.setItem("offherd:portfolio", '{"lots":[{"ticker":"KO","shares":2,"cost":50,"date":null}]}'));
        await page.route(/packages\.zip|memory\.gz|parts\.gz|stdlib|asm|kept\.|code\.|closes/, (route) => { const url = route.request().url(); if (dropped.has(url)) return route.fallback(); dropped.add(url); return route.abort("connectionreset"); });
        await page.goto(`${address}/portfolio`);
        await page.locator(".pf-facts").waitFor();
        return { dropped: dropped.size > 5, said: await page.locator(".toast").allInnerTexts() };
    },
    async noConnection() { // and it stays away until the visitor tries again
        let gone = true;
        await page.addInitScript(() => localStorage.setItem("offherd:portfolio", '{"lots":[{"ticker":"KO","shares":2,"cost":50,"date":null}]}'));
        await page.route(/\/python\//, (route) => (gone ? route.abort("internetdisconnected") : route.fallback()));
        await page.goto(`${address}/portfolio`);
        const said = await page.locator(".toast").evaluate((box) => box.firstChild.textContent);
        gone = false;
        await button("Try Again").click();
        await page.locator(".pf-facts").waitFor();
        return { said, after: await page.locator(".toast").count() };
    },
    async published() { // between the last purchase and Create Portfolio
        await open();
        await add("NKE", "10");
        await add("KO", "7.5");
        published = true;
        await save.click();
        const lots = await saved();
        await page.getByRole("heading", { name: "My Portfolio" }).first().waitFor();
        return { lots, said: await page.locator(".toast").allInnerTexts() };
    },
    async publishedEarly() { // before the first tap
        await page.goto(`${address}/portfolio`, { waitUntil: "load" });
        published = true;
        await button("Add Ticker").click();
        await save.waitFor();
        await add("KO", "3");
        await save.click();
        return { lots: await saved(), said: await page.locator(".toast").allInnerTexts() };
    },
    async tappedEarly() { // before the page's own script is there
        await page.route(/\/assets\/page\./, async (route) => { await new Promise((done) => setTimeout(done, 1500)); route.fallback(); });
        await page.goto(`${address}/portfolio`, { waitUntil: "commit" });
        await button("Add Ticker").click();
        await save.waitFor({ timeout: 10000 });
        return { opened: true };
    },
    async typedEarly() { // before the list of tickers is there
        await page.route(/\/assets\/list\./, async (route) => { await new Promise((done) => setTimeout(done, 1500)); route.fallback(); });
        await open();
        await add("NKE", "4");
        await save.click();
        return { lots: await saved() };
    },
    async ownListAtOnce() { // with today's prices, before Python is there, and the same figures as in the page that comes after
        let release;
        const held = new Promise((done) => { release = done; });
        await page.route("/python/**", async (route) => { await held; await route.continue(); });
        await page.addInitScript(() => {
            localStorage.setItem("offherd:watchlist", '["KO", "NKE"]');
            localStorage.setItem("offherd:portfolio", JSON.stringify({ names: ["Mine <b>", "Other"], open: 0, lots: [{ ticker: "NKE", shares: 3, cost: 50, date: null }, { ticker: "NKE", shares: 1, cost: 40, date: null }, { ticker: "KO", shares: 2, cost: 50, date: null }, { ticker: "KO", shares: 9, cost: 50, date: null, in: 1 }] }));
        });
        const names = () => page.locator(".quick li > div:first-of-type b").allInnerTexts(), facts = () => page.locator(".pf-facts > div").evaluateAll((all) => all.slice(0, 2).map((one) => one.innerText));
        await page.goto(`${address}/watchlist`);
        await page.locator(".quick li").first().waitFor();
        const watched = await names(), price = await page.locator(".quick li > div:last-child b").first().innerText();
        await page.goto(`${address}/portfolio`);
        await page.locator(".quick li").first().waitFor();
        const title = await page.locator("#page h1").innerText(), owned = await names(), quick = await facts();
        release();
        await page.locator(".st-key-block_holdings").waitFor();
        const same = (await facts()).join() === quick.join(), left = await page.locator(".quick, #page[data-old]").count();
        await page.evaluate(() => localStorage.setItem("offherd:watchlists", '{"lists": [{"name": "Drinks", "stocks": ["KO", "GONE"]}], "open": "Drinks"}'));
        await page.goto(`${address}/watchlist`);
        await page.locator('.wo-list [data-tick="KO"]').first().waitFor();
        const listed = [await page.locator("#page h1").first().innerText(), await page.locator(".wo-list li").count()];
        return { watched, title, owned, same, left, listed, price: price === await page.locator('[data-tick="KO"]').first().innerText() };
    },
    async anyChart() { // drawn from the page as it was built, with no Python
        let python = 0;
        page.on("request", (sent) => { python += /^\/python\//.test(new URL(sent.url()).pathname); });
        await page.goto(`${address}/charts?symbol=KO`, { waitUntil: "load" });
        const drawn = () => page.evaluate(() => {
            const chart = JSON.parse(document.querySelector('[data-part="offherd_chart"] script').textContent);
            return { symbol: [chart.symbol, chart.options.title, chart.options.chosen], page: document.querySelector("#page").innerText.replace(/^[\s\S]*?(?=\n.*(highest close|newly listed))/, ""), links: [...document.querySelectorAll(".st-key-chart_links a")].map((link) => link.getAttribute("href")) };
        });
        const there = () => page.waitForFunction(() => document.querySelector('[data-part="offherd_chart"]')?.shadowRoot?.querySelector("canvas") && !document.documentElement.hasAttribute("data-waiting"));
        await there();
        const quick = await drawn(), before = python;
        await page.goto(`${address}/charts?symbol=KO&asked=python`, { waitUntil: "load" }); // a word that no file answers
        await there();
        return { symbol: quick.symbol, links: quick.links, before, same: JSON.stringify(quick) === JSON.stringify(await drawn()), after: python > 0 };
    },
    async fetchedAhead() { // what a button shows comes while the pointer is on its way, and once
        const pieces = [];
        page.on("request", (sent) => { if (/\/pieces\//.test(sent.url())) pieces.push(sent.url()); });
        await page.goto(`${address}/portfolio`, { waitUntil: "load" });
        await page.waitForFunction(() => window.offherdPage.heard);
        await button("Add Ticker").hover();
        await page.waitForTimeout(500);
        const early = pieces.length;
        await button("Add Ticker").click();
        await save.waitFor();
        return { early, all: pieces.length };
    },
    async withoutMemory() { // Python then starts step by step
        await page.route(/\/python\/.*\/memory\.gz/, (route) => route.fulfill({ status: 404, body: "gone" }));
        return cases.everyView();
    },
    async everyView() { // of a visitor's own holdings, which the builder never draws, so nothing else notices a part that Python lacks there
        const failed = [], unpacked = [];
        page.on("request", (sent) => { if (/packages\.zip$/.test(sent.url())) unpacked.push(1); });
        page.on("console", (said) => said.type() === "error" && /Error: /.test(said.text()) && failed.push(said.text().trim().split("\n").findLast((line) => /Error/.test(line))));
        await page.addInitScript(() => localStorage.setItem("offherd:portfolio", JSON.stringify({ lots: [{ ticker: "NKE", shares: 3, cost: 70, date: "2025-01-06" }, { ticker: "KO", shares: 5, cost: 60, date: "2025-01-06" }] })));
        await page.addInitScript(() => localStorage.setItem("offherd:portfolio-visit", JSON.stringify({ seen: Date.now() - 20 * 864e5 })));
        await page.goto(`${address}/portfolio`, { waitUntil: "load" });
        await page.waitForFunction(() => !document.querySelector(".quick, #page[data-old]") && document.querySelector(".st-key-block_company") && !document.documentElement.hasAttribute("data-waiting"));
        const view = (words) => page.locator(":is(.st-key-portfolio_view, .st-key-portfolio_period) button").filter({ hasText: words });
        const chart = page.locator(".st-key-portfolio_path .canvas"), date = page.locator(".st-key-portfolio_path .keys .when");
        await chart.locator("canvas").first().waitFor();
        const newest = await date.innerText();
        await page.locator(".sv.on").waitFor();
        const since = await page.locator(".sv").innerText();
        if (!/^Since Your Last Visit/.test(since) || !/[+\u2212]\$[\d,]+/.test(since) || /(false|null|undefined|NaN)/.test(since)) failed.push(`What changed since the last visit says ${since}`);
        await chart.click({ position: { x: 90, y: 60 } });
        if (await date.innerText() === newest) failed.push("A press on the portfolio's chart doesn't read its day");
        await page.locator(".st-key-portfolio_path .footer button").first().click();
        if (await date.innerText() !== newest) failed.push("Another time range keeps the day that was read");
        await view("Gains").click();
        await page.locator(".st-key-block_effects .js-plotly-plot").first().waitFor();
        for (const period of ["1 Month", "5 Years", "Since I Bought"]) {
            const before = await page.locator(".st-key-block_effects .pf-said").innerText();
            await view(period).click();
            await page.waitForFunction((words) => document.querySelector(".st-key-block_effects .pf-said")?.innerText !== words, before);
        }
        for (const words of await page.locator(".tool").allInnerTexts()) if (/(false|null|undefined|NaN)/.test(words)) failed.push(`A chart says ${words.match(/(false|null|undefined|NaN)/)[0]}`);
        await view(/^Risk$/).click();
        await page.locator(".st-key-block_risk .js-plotly-plot").first().waitFor();
        await view("News").click();
        await page.locator(".st-key-block_pf_coming").waitFor();
        if (await page.locator(".sv.on").count()) failed.push("What changed since the last visit stands above the same news");
        await view("Reasons").click();
        await page.locator(".st-key-choose_KO button").click({ force: true });
        await page.locator(".st-key-choose_why_profit button").click({ force: true });
        await page.locator(".st-key-rs_save button").click();
        await page.locator(".st-key-rs_picked .rs-bars").waitFor();
        if (JSON.parse(await page.evaluate(() => localStorage.getItem("offherd:reasons")))?.KO?.why !== "profit") failed.push("The reason why a stock was bought isn't saved");
        return { unpacked: unpacked.length, failed, said: await page.locator(".toast").allInnerTexts() };
    },
};
console.log(JSON.stringify(await cases[name]()));
await page.unrouteAll({ behavior: "ignoreErrors" }); // files can still be on their way
await browser.close();
