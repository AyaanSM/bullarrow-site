// Opens the main pages of the finished site in a real browser and presses a button on each. One wrong word in a script once
// stopped every button of the site while every page still looked right, so cloudflare.yml runs this before it publishes.
//     node press_buttons.mjs FOLDER      a built site, or the address of one that is already online

import { createRequire } from "node:module";
import { readFile, stat } from "node:fs/promises";
import http from "node:http";
import path from "node:path";

import { dilution } from "../fast_site/dilution.js";
import { ownChanges } from "../fast_site/own_changes.js";

const { chromium } = createRequire(import.meta.url)("playwright");
const [where] = process.argv.slice(2);
const KINDS = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".css": "text/css", ".json": "application/json", ".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2" };

let address = where, server;
if (!/^https?:/.test(where)) {
    const files = { ASSETS: { fetch: async (url) => new Response(await readFile(path.join(where, new URL(url).pathname))) } };
    server = http.createServer(async (asked, answer) => { // as Cloudflare does: /charts is charts.html
        if (/^\/(newshares|ownchanges)\//.test(asked.url)) { // the parts that ask the server, here as somebody with an account
            const url = new URL(asked.url, address), parts = [];
            for await (const part of asked) parts.push(part);
            const found = await (asked.url.startsWith("/newshares/") ? dilution : ownChanges)(new Request(url, { method: asked.method, headers: { origin: url.origin }, body: asked.method === "POST" ? Buffer.concat(parts) : undefined }), files, url, async () => false, async () => false);
            answer.writeHead(found.status, { "Content-Type": "application/json" });
            return answer.end(await found.text());
        }
        const name = path.join(where, path.normalize(decodeURIComponent(new URL(asked.url, "http://site").pathname)));
        for (const file of [name, `${name.replace(/\/$/, "")}.html`, path.join(name, "index.html")]) {
            if (!(await stat(file).catch(() => null))?.isFile()) continue;
            answer.writeHead(200, { "Content-Type": KINDS[path.extname(file)] || "application/octet-stream" });
            return answer.end(await readFile(file));
        }
        answer.writeHead(404);
        return answer.end();
    });
    await new Promise((done) => server.listen(0, "127.0.0.1", done));
    address = `http://127.0.0.1:${server.address().port}`;
}

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
const words = (page) => page.locator("#page").innerText();
const changes = async (page, button) => { // after a press the page says something else
    const before = await words(page);
    await button.click();
    await page.waitForFunction((old) => document.querySelector("#page").innerText !== old, before);
};
const chart = async (page) => {
    await page.locator('[data-part="offherd_chart"] canvas').first().waitFor();
    await page.locator(".tool .story").filter({ hasText: /(rose|fell|hardly moved) .*\./ }).waitFor(); // what the chart shows, in a sentence
    await page.getByRole("button", { name: /^Compare: / }).filter({ visible: true }).first().click();
    await page.locator(".menu .found button").first().click();
    await page.locator(".tool .chips, .tool canvas").first().waitFor();
    const odd = (await page.locator(".tool").first().innerText()).match(/false|null|undefined|NaN/);
    if (odd) throw new Error(`The chart says ${odd[0]}`);
    await page.getByRole("button", { name: /^Compare: / }).filter({ visible: true }).first().click();
    await page.locator(".menu .chip").first().waitFor(); // the chosen one is on the chart
    await page.keyboard.press("Escape");
    for (const name of ["Dark Chart", "Light Chart"]) await page.getByRole("button", { name }).filter({ visible: true }).first().click(); // it turns, and names the way back
};
const ownList = async (page, views, names) => { // what changed at the companies of the example, and every tab
    await page.locator(".mc h2, .block-title").first().waitFor();
    if (!await page.locator(".mc-own").count()) return; // a site made without that file keeps the page it had
    await page.locator(".mc .cr").nth(1).click();
    for (const name of [...names, "Overview"]) {
        const tab = page.locator(`.st-key-${views} button`).filter({ hasText: new RegExp(`^${name}`) });
        await tab.click();
        await page.waitForFunction(([views, name]) => document.querySelector(`.st-key-${views} button[aria-checked="true"]`)?.innerText.startsWith(name), [views, name]);
        if (name === "Changes") await page.locator(".mc .ct tbody tr").first().waitFor();
        const odd = /undefined|NaN|Traceback|\[object/.exec(await words(page));
        if (odd) throw new Error(`${name} says ${odd[0]}`);
    }
};
const story = async (page) => { // the chart that tells the story: figures and another line are drawn on it, and no other screen opens
    const rows = page.locator(".sty-rows"), told = page.locator(".sty-drawn"), here = page.url();
    await rows.first().waitFor({ state: "attached" }); // the chart may still be on its way on a busy computer
    const folded = page.locator(".sty-tools summary"); // on Markets
    if (await folded.count()) await folded.first().click();
    for (const [name, words] of [["200-Day Average", /its average of the last 200 days/], [/^(P\/E|P\/E of the Index)$/, /P\/E/]]) {
        await rows.getByRole("button", { name, exact: true }).first().click();
        await told.filter({ hasText: words }).waitFor();
    }
    await rows.locator("input").fill("nasdaq 100");
    await rows.locator(".sty-found button").first().click();
    await told.filter({ hasText: /did better|about level/ }).waitFor();
    await page.locator('.sty-tabs [data-months="120"]').click();
    await told.filter({ hasText: /did better|about level/ }).waitFor();
    const odd = (await page.locator(".sty").first().evaluate((box) => box.innerText + box.querySelector(".sty-plot").innerHTML)).match(/\b(null|undefined|NaN)\b/);
    if (odd) throw new Error(`The story chart says ${odd[0]}`);
    if (await page.locator("dialog.over").count() || page.url() !== here) throw new Error("A press on the story chart leads away from it");
};
const wholeChart = async (page) => { // the square button opens the whole tool, which closes with its button and with Back, and the page is where it was
    const open = page.getByRole("button", { name: /^(Full Screen|Technical and Fundamental|All Chart Tools)/ }), over = page.locator("dialog.over"), place = () => page.evaluate(() => [Math.round(scrollY), location.href].join());
    await open.scrollIntoViewIfNeeded();
    const before = await place();
    for (const close of [() => over.getByRole("button", { name: "Close the Full Screen" }).click(), () => page.goBack()]) {
        await open.click();
        for (const name of [/^Indicators/, /^Compare/]) await over.getByRole("button", { name }).filter({ visible: true }).first().waitFor();
        await close();
        await over.waitFor({ state: "detached" });
        await page.waitForFunction(() => !location.hash);
        if (await place() !== before) throw new Error(`closes at ${await place()} instead of ${before}`);
    }
};
const shows = (symbol, path) => async (page) => { // the company of the link and no other
    await page.waitForFunction((wanted) => JSON.parse(document.querySelector('[data-part="offherd_chart"] script')?.textContent || "{}").symbol === wanted && !document.documentElement.hasAttribute("data-waiting"), symbol);
    if (!new URL(page.url()).pathname.startsWith(path)) throw new Error(`leads to ${page.url()}`);
};
const stories = async (page) => { // tabs, topics and earlier days answer at once, a press on a tile opens the story's own page at its top, Back leads to the same place, and the question about the visitor's own stock gets an answer
    const place = () => page.evaluate(() => scrollY), tab = page.locator('.views input[value="moves"]'), list = page.url(), words = (text) => text.replace(/\d+/g, "#"); // a story about today says how far a share has moved, and that changes between the two pages
    if (await tab.count()) { // India has no research, and so no tabs
        await page.locator(".covers .covered").first().waitFor();
        await tab.click({ force: true });
        await page.locator(".covers").waitFor({ state: "hidden" });
    }
    await page.locator('.topics input[value="Warnings"]').click({ force: true });
    if (await page.locator(".tile:not(.of-warnings):visible").count() || !await page.locator(".tile.of-warnings:visible").count()) throw new Error("Warnings shows something else");
    await page.locator('.topics input[value="All"]').click({ force: true });
    const more = page.locator(".days + .press input");
    if (await more.count()) await more.click({ force: true });
    const tile = page.locator(".tile").last();
    await tile.scrollIntoViewIfNeeded();
    const before = await place();
    await tile.click();
    await page.waitForURL(/\/stories\/story-/);
    await page.locator("article.full h1").waitFor();
    if (await place() > 0) throw new Error(`The story opens at ${await place()}`);
    await page.goBack();
    await page.waitForURL(list);
    await page.waitForFunction((y) => Math.abs(scrollY - y) < 5, before);
    await tile.waitFor(); // still in the same tab
    if (!await tab.count()) return;
    await page.locator('.views input[value="research"]').click({ force: true });
    const first = page.locator(".covers .covered").first(), title = await first.locator("h3").innerText();
    await first.click();
    await page.waitForURL(/\/stories\/story-/);
    const shown = await page.locator("article.full h1").innerText();
    if (words(shown).replace(/\.$/, "") !== words(title)) throw new Error(`"${title}" leads to "${shown}"`);
    const ask = page.locator("article.full form.mine");
    if (!await ask.count()) return; // not every story asks
    await ask.locator("input").fill("AAPL");
    await ask.locator("button").click();
    await ask.locator("li", { hasText: "AAPL" }).waitFor();
};
const CHECKS = {
    "/markets": async (page) => {
        await story(page);
        await page.locator(".rs-sectors tbody label").nth(1).click();
        if (await page.locator(".rs-panel").filter({ visible: true }).count() !== 1) throw new Error("A sector doesn't show its companies");
        await changes(page, page.locator(".st-key-view button").nth(1));
        await changes(page, page.locator('.mb-pick[data-symbol="^IXIC"]'));
    },
    "/screener": async (page) => {
        await changes(page, page.locator('[data-id="choose_fast-growers"]').first());
        const tab = async (name, its) => { await page.locator(".st-key-sc_tabs a", { hasText: name }).first().click(); await page.locator(its).first().waitFor(); };
        await tab("On the Most", ".ml li");
        await tab("Professional", ".pr-head");
        const rules = await page.locator(".pr-head").count();
        await page.locator('[data-id="pro_drop_0"]').first().click();
        await page.waitForFunction((before) => document.querySelectorAll(".pr-head").length === before - 1, rules);
        await page.locator('[data-id="pro_low_0"]').first().fill("12.5"); // a limit with a decimal
        await page.keyboard.press("Enter");
        await page.waitForURL(/12\.5/);
        const odd = /undefined|NaN|Traceback|\bnan\b/.exec(await page.locator("#page").innerText());
        if (odd) throw new Error(`Professional says ${odd[0]}`);
    },
    "/portfolio": (page) => ownList(page, "portfolio_view", ["Changes", "Holdings", "Gains", "Reasons", "Risks"]),
    "/watchlist": async (page) => {
        await page.locator(".st-key-watch_add input").click();
        await page.keyboard.type("NVDA", { delay: 30 });
        await page.locator("[role=listbox] [role=option]").first().waitFor();
    },
    "/charts": chart,
    "/stock/AAPL": async (page) => {
        await story(page);
        if (!await page.locator(".ov-news h2").count() || !await page.locator('.ov-news .ov-go[href="#reports"]').count()) throw new Error("The news of the first tab lost its title or its link"); // site.js puts newer ones there
        const tabs = page.locator(".co-nav a");
        for (const tab of [...(await tabs.all()).slice(1), tabs.first()]) { // each tab shows its own part and no other
            await tab.click();
            const shown = await page.evaluate(() => [...document.querySelectorAll('[class*="st-key-group_"]')].filter((part) => part.offsetHeight).map((part) => part.className.match(/group_([\w-]+)/)[1]).filter((name) => name !== "open" && name !== "top").join());
            if (`#${shown}` !== await tab.getAttribute("href")) throw new Error(`The tab ${await tab.innerText()} shows ${shown}`);
        }
        await page.locator('.ov-go[href="#key-numbers"]').filter({ visible: true }).first().click();
        await page.getByRole("button", { name: /Add a Number/ }).first().click();
        await page.locator('.st-key-block_key-numbers [data-testid="stPopoverBody"]').first().waitFor();
        await page.keyboard.press("Escape");
    },
    "/in/stock/TCS.NS": async (page) => { // no story in India yet, so the price chart itself
        await page.locator('[data-part="offherd_chart"] canvas').first().waitFor();
        await wholeChart(page);
    },
    "/top-investors": async (page) => { // visitor_tools/top_investors.js, or the older page where the private records are missing
        if (!(await page.locator('[data-part="offherd_top_investors"]').count())) return changes(page, page.locator(".ti-choose .ti-pills button").nth(2));
        const part = (find) => page.locator(`.investortool ${find}`), sound = async (where) => {
            const odd = /undefined|null|NaN|Infinity|didn’t load/.exec(await part("main").innerText());
            if (odd) throw new Error(`${where} says ${odd[0]}`);
        };
        await part('.ir[aria-pressed="true"]').waitFor();
        const name = await part(".as h2").innerText();
        await part('.ir[aria-pressed="false"]').first().click();
        if ((await part(".as h2").innerText()) === name) throw new Error("Another investor doesn't open beside the list");
        await part(".as [data-open]").click();
        await part(".ht tbody tr").nth(5).waitFor();
        const day = await part("#when").innerText();
        await part("#range").fill("3");
        if ((await part("#when").innerText()) === day) throw new Error("Another quarter changes nothing");
        await part('[data-list="bought"]').click();
        await part("[data-newest]").click();
        await part("[data-chart] svg").waitFor();
        await sound("Portfolios");
        for (const [tab, its] of [["track", "[data-dots] svg"], ["compare", ".bf .n"], ["crowded", "[data-owners] svg"]]) {
            await part(`.top [data-tab="${tab}"]`).click();
            await part(its).first().waitFor();
            await sound(tab);
        }
        await page.goBack();
        await part('.top [data-tab="compare"][aria-current]').waitFor();
    },
    "/stories": stories,
    "/in/stories": stories,
    "/what-happens-next": async (page) => { // visitor_tools/risks.js
        const part = (find) => page.locator(`.risktool ${find}`), said = (find) => part(find).first().innerText();
        const sound = async (name) => { const odd = /undefined|null|NaN|Infinity/.exec(await said("main")); if (odd) throw new Error(`${name} says ${odd[0]}`); };
        await part(".four svg").first().waitFor();
        await sound("Overview");
        const told = await said(".tell");
        await part("[data-bar]").nth(30).click();
        if ((await said(".tell")) === told) throw new Error("A bar of the ten years says nothing");
        await part("[data-go]").nth(1).click(); // a light of Overview opens its past
        await part("#past").waitFor();
        await sound("Market");
        const line = await part(".ln polyline").first().getAttribute("points");
        await part('[data-health="highs"]').click();
        if ((await part(".ln polyline").first().getAttribute("points")) === line) throw new Error("Market Health stays as it is");
        await part('.top [data-tab="economy"]').click();
        await part(".rc .ring").first().waitFor();
        await sound("Economy");
        await part('.top [data-tab="companies"]').click();
        await part(".ask input").fill("AAPL");
        await part(".find .k").click();
        await part(".ans :is(.wa, .cr) h3").filter({ hasText: "Apple" }).waitFor();
        await sound("Companies");
        await part('.top [data-tab="yours"]').click();
        const lost = await said(".chg b");
        await part('[data-crash="2022"]').click();
        if ((await said(".chg b")) === lost) throw new Error("Another crash changes nothing");
        await sound("Your Stocks");
        await page.goBack();
        await part('.top [data-tab="companies"][aria-current]').waitFor();
    },
    "/company-worries": async (page) => {
        if (!(await page.locator('[data-part="offherd_worries"]').count())) return;
        const its = page.locator(".fears"), tab = (name) => its.locator(`.top [data-tab="${name}"]`).click();
        await its.locator('[data-bubble="COVID-19"]').click(); // another fear in the large picture
        await its.locator(".hero h3", { hasText: "COVID-19" }).waitFor();
        await its.locator('[data-after="1"]').click();
        await its.locator('[data-after="1"][aria-pressed="true"]').waitFor();
        await its.locator(".hero .last").click(); // the companies behind it
        await its.locator(".mid h2", { hasText: "COVID-19" }).waitFor();
        await page.goBack();
        await its.locator(".hero").waitFor();
        await tab("fears");
        await its.locator(".proof .q.t mark").first().waitFor();
        await its.locator(".sc tbody tr", { hasText: "Tariffs" }).first().click();
        await its.locator(".mid h2", { hasText: "Tariffs" }).waitFor();
        for (const [part, sign] of [["gone", ".nm tr"], ["years", ".five .own"], ["new", ".nm tr"]]) { await its.locator(`.mid [data-part="${part}"]`).click(); await its.locator(sign).first().waitFor({ state: "attached" }); }
        await its.locator('.fil [data-set="sort"]').selectOption("points");
        await its.locator(".sc th", { hasText: "Points" }).waitFor();
        await its.locator('.mid [data-part="years"]').click();
        await its.locator('[data-pill="heat"][data-value="new"]').click();
        await its.locator('.hm [data-heat="tariffs"]').first().click(); // from a number to its companies
        await its.locator(".only .cnt", { hasText: "shown" }).waitFor();
        await its.locator('.only [data-set="sector"]').selectOption("");
        await its.locator(".nm tr").nth(2).click();
        await its.locator(".nm tr.me").waitFor();
        await page.goBack(); // one step back, not out of the page
        await its.locator(".mid h2", { hasText: "Tariffs" }).waitFor();
        await tab("companies");
        await its.locator('[data-ask="companies"]').fill("Apple Inc");
        await its.locator(".sc tbody tr", { hasText: "AAPL" }).click();
        for (const [part, sign] of [["re", ".proof ins"], ["industry", ".mid .ht"], ["years", ".mid .yb"], ["new", ".mid .w"]]) { await its.locator(`.mid [data-part="${part}"]`).click(); await its.locator(sign).first().waitFor({ state: "attached" }); }
        await page.reload({ waitUntil: "load" }); // the address of a company, as somebody would send it
        await its.locator(".mid h2", { hasText: "Apple" }).waitFor();
        await tab("table");
        await its.locator('[data-sort="new"]').click();
        await its.locator(".fullt tbody tr").nth(5).locator("td").nth(3).click();
        await its.locator(".mid .w").first().waitFor();
        await tab("news");
        if (await its.locator(".evt tr[data-news]").first().waitFor({ timeout: 8000 }).then(() => true, () => false)) { await its.locator(".evt tr[data-news]").nth(1).click(); await its.locator(".op .q.t").waitFor(); } // the list comes with the newest private files
        await tab("compare");
        await its.locator('[data-ask="compare"]').fill("micros");
        await its.locator('[data-add="MSFT"]').click();
        await its.locator(".cmp thead", { hasText: "Microsoft" }).waitFor();
        await tab("alerts");
        await its.locator('[data-ask="alerts"]').fill("AAPL");
        await its.locator('[data-add="AAPL"]').click();
        await its.locator(".narrow tr, .al", { hasText: "Apple" }).first().waitFor();
        await tab("scares");
        await its.locator(".crowd .half").waitFor({ state: "attached" });
        await its.locator('[data-toggle="each"]').click();
        await its.locator(".crowd .g").first().waitFor({ state: "attached" });
        await its.locator('[data-set="year"]').selectOption("2008");
        await its.locator(".sc tbody tr").first().click();
        await its.locator(".mid .six tbody tr").first().waitFor();
        await its.locator('[data-value="leaders"]').click();
        await its.locator(".sc tbody tr").first().click();
        await its.locator(".mid .six tbody tr").first().waitFor();
        for (const [asked, name] of [["view=topics", "fears"], ["view=fears", "fears"], ["word=AI+tools", "fears"], ["view=companies", "companies"], ["company=AAPL", "companies"], ["view=rankings", "table"], ["view=scares", "scares"], ["scare=2008-09-29", "scares"], ["new=1", "overview"]]) { // links on other pages and older ones
            await page.goto(`${page.url().split("?")[0]}?${asked}`, { waitUntil: "load" });
            await its.locator(`.top [data-tab="${name}"][aria-current]`).waitFor({ state: "attached" });
        }
    },
    "/takeovers": async (page) => {
        const part = (find) => page.locator(`.deals ${find}`), said = async (find) => part(find).first().innerText();
        await part(".case h2").waitFor();
        if (await page.locator(".to-main").isVisible()) throw new Error("The older page still shows below the new one");
        const first = await said(".case h2");
        await part('.dot[aria-pressed="false"]').first().click();
        if ((await said(".case h2")) === first) throw new Error("Another company doesn't open on Big Picture");
        await part(".case .bt").click();
        await part(".md .ans").waitFor();
        await page.goBack();
        await part(".bp").waitFor();
        await part('[data-tab="offers"]').click();
        await part(".it").first().waitFor();
        await part(".sr [data-go]").click();
        await part("tbody tr").first().waitFor();
        const odd = /undefined|null|NaN/.exec(await said("#app"));
        if (odd) throw new Error(`The table says ${odd[0]}`);
        if (!(await part('[data-tab="past"]').count())) return; // a copy without the list of past deals
        await part('[data-tab="past"]').click();
        await part('[data-value="failed"]').click();
        await part(".it").nth(1).click();
        await part(".md .tag.fail").waitFor();
        await page.goto(`${page.url().split("?")[0]}?old=1`, { waitUntil: "load" }); // the page before it
        await page.locator(".to-main").waitFor();
    },
    "/options": async (page) => { // visitor_tools/trades.js
        const part = (find) => page.locator(`.optiontool ${find}`), said = (find) => part(find).first().innerText();
        await part(".an h2").waitFor();
        await page.waitForFunction(() => document.documentElement.dataset.lookedAfter); // search_box/page.js counts the steps of Back from here on
        const first = await said(".an h2");
        await part('.tm button[aria-pressed="false"]').first().click();
        if ((await said(".an h2")) === first) throw new Error("Another contract doesn't open on the map");
        await part(".an .bt").click();
        await part(".tell").waitFor();
        const told = await said(".tell");
        await part("#grid").click({ position: { x: 400, y: 60 } });
        if ((await said(".tell")) === told) throw new Error("Another price and date change nothing");
        await page.goBack();
        await part(".an h2").waitFor();
        await part('.top [data-tab="stocks"]').click();
        await part('.top [data-tab="overview"]').click();
        await page.goBack();
        await part(".spl").first().waitFor(); // the stocks again
        for (const [name, its] of [["contracts", ".rw"], ["stocks", "circle[data-contract]"], ["open-and-ended", ".one strong"]]) {
            await part(`.top [data-tab="${name}"]`).click();
            await part(its).first().waitFor();
            const odd = /undefined|null|NaN|Infinity/.exec(await said("main"));
            if (odd) throw new Error(`${name} says ${odd[0]}`);
        }
        await page.locator(".optiontool .top a").click();
        await page.locator(".st-key-op_picks .list-title").first().waitFor(); // it has the same styles, and nothing may hide it
        await page.locator(".st-key-page_tabs a").first().click();
        await part(".top").waitFor();
    },
    "/strategies": async (page) => { // visitor_tools/strategies.js
        const part = (find) => page.locator(`.strategytool ${find}`), said = (find) => part(find).first().innerText();
        await part(".ch svg").waitFor();
        const chosen = '.rc[aria-pressed="true"]', first = await said(chosen);
        await part('.rc[aria-pressed="false"]').first().click();
        if ((await said(chosen)) === first) throw new Error("Another strategy doesn't open");
        const axis = await part(".ch").textContent();
        await part('[data-span="1Y"]').click();
        if ((await part(".ch").textContent()) === axis) throw new Error("Another span changes nothing in the chart");
        for (const [name, its] of [["results", ".g tbody tr"], ["holdings", ".st > *"], ["checks", ".g tbody tr"]]) {
            await part(`.top [data-tab="${name}"]`).click();
            await part(its).first().waitFor();
            const odd = /undefined|null|NaN|Infinity/.exec(await said("main"));
            if (odd) throw new Error(`${name} says ${odd[0]}`);
        }
        await page.goBack();
        await part('.top [data-tab="holdings"][aria-current]').waitFor();
    },
    "/realistic-growth": async (page) => { // visitor_tools/realistic.js
        const part = (find) => page.locator(`.growtool ${find}`), said = (find) => part(find).first().innerText();
        await part(".say h2").waitFor();
        const first = await said(".say h2"), odds = await said(".odds b");
        await part(".sw button").last().click();
        if ((await said(".odds b")) === odds) throw new Error("Another P/E changes nothing");
        await part('.pick button[aria-pressed="false"]').first().click();
        if ((await said(".say h2")) === first) throw new Error("Another company doesn't open on Big Picture");
        await part(".first > .bt").click();
        await part(".ctl").waitFor();
        const growth = await said(".tiles b");
        await part(".seg button").first().click();
        if ((await said(".tiles b")) === growth) throw new Error("Another return changes nothing");
        await page.goBack();
        await part(".say h2").waitFor();
        await page.waitForFunction(() => document.documentElement.dataset.lookedAfter); // search_box/page.js counts the steps of Back from here on
        for (const [name, its] of [["compare", ".tb tbody tr"], ["mine", ".tb tbody tr"], ["history", ".heat td"]]) {
            await part(`.top [data-tab="${name}"]`).click();
            await part(its).first().waitFor();
            const odd = /undefined|null|NaN|Infinity/.exec(await said(".in1"));
            if (odd) throw new Error(`${name} says ${odd[0]}`);
        }
        await page.goBack();
        await part(".key").first().waitFor(); // My Stocks, the step before
        await page.goBack();
        await part(".chips").first().waitFor();
    },
    "/boss-pay": async (page) => {
        const its = page.locator(".paytool"), tab = (name) => its.locator(`.top [data-tab="${name}"]`).click();
        await its.locator(".duel .big2").nth(1).waitFor();
        const first = await its.locator(".duel").textContent();
        await its.locator(".prs .dark").click(); // the next pair
        if (await its.locator(".duel").textContent() === first) throw new Error("Next Pair shows the same pair");
        await its.locator('[data-ask="find"]').fill("pfiz");
        await its.locator('[data-add="PFE"]').click();
        await its.locator(".mid h2", { hasText: "Pfizer" }).waitFor();
        await its.locator(".ev .gl").nth(2).waitFor({ state: "attached" }); // its three goals
        await page.reload({ waitUntil: "load" }); // the address of a company, as somebody would send it
        await its.locator(".mid h2", { hasText: "Pfizer" }).waitFor();
        await its.locator("[data-follow]").first().click();
        await tab("companies");
        await its.locator('[data-value="lost"]').click();
        await its.locator('[data-set="sort"]').selectOption("pay");
        await its.locator(".sc tbody tr").nth(1).click();
        await its.locator(".sc tr.me").nth(0).waitFor();
        await page.goBack(); // one step back, not out of the page
        await its.locator(".top [data-tab=companies][aria-current]").waitFor();
        await tab("goals");
        await its.locator('[data-pill="goals"][data-value="all"]').click();
        await its.locator(".page [data-whole]").click();
        if (await its.locator(".bgt tbody tr").count() < 50) throw new Error("Show All doesn't show all goals");
        await tab("compare");
        await its.locator('[data-ask="compare"]').fill("micros");
        await its.locator('[data-add="MSFT"]').click();
        await its.locator(".cmpb thead", { hasText: "Microsoft" }).waitFor();
        await its.locator('[data-drop="MSFT"]').click();
        await tab("mine");
        await its.locator(".bgt tbody tr", { hasText: "Pfizer" }).waitFor(); // followed above
    },
    "/private-loans": async (page) => {
        const its = page.locator(".privatetool"), tab = (name) => its.locator(`.top [data-tab="${name}"]`).click();
        await its.locator("#fan .hit[role=button]").first().click();
        await its.locator("#fan .hit.on").waitFor();
        const first = await its.locator(".h1").textContent();
        await its.locator("[data-next]").click();
        await its.locator(".h1").filter({ hasNotText: first }).waitFor();
        await its.locator("[data-play]").click();
        await its.locator(".tl button").first().click();
        await its.locator(".rw").first().waitFor();
        await its.locator('[data-pick="apart"]').click();
        await its.locator('[data-ask="loans"]').fill("petvet");
        await its.locator(".rw", { hasText: "PetVet" }).first().click();
        await its.locator(".hd h2", { hasText: "PetVet Care Centers" }).waitFor();
        await tab("funds");
        await its.locator('[data-funds="stock"]').click();
        await its.locator('[data-funds="mine"]').click();
        await its.locator('[data-follow="OBDC"]').click();
        await its.locator('[data-ask="funds"]').fill("blackstone private credit");
        await its.locator(".rw", { hasText: "Blackstone Private Credit Fund" }).first().click();
        await its.locator('.vw [data-view="money"]').click();
        await its.locator("#money .pf-ask input").fill("250000");
        await its.locator('#money .pf-ask [data-class="S"]').click();
        await its.locator("#money .pf-answer", { hasText: "$9,125 a year" }).waitFor();
        await tab("equity");
        await its.locator(".li").first().waitFor();
        await tab("history");
        await its.locator("[data-years]").click();
        for (const [asked, name] of [["tab=moves", "loans"], ["tab=startups", "equity"], ["loan=petvet-care-centers", "loans"], ["fund=arcc", "funds"], ["new=1", "big"]]) { // links that people kept
            await page.goto(`${page.url().split("?")[0]}?${asked}`, { waitUntil: "load" });
            await its.locator(`.top [data-tab="${name}"][aria-current]`).waitFor({ state: "attached" });
        }
    },
    "/share-dilution-risk": async (page) => {
        if (!(await page.locator('[data-part="offherd_dilution"]').count())) return; // built without the private ratings
        await page.locator(".dr .ov [data-zone]").first().waitFor();
        await page.locator(".dr [data-play]").click(); // the circle of all shares grows again
        await page.locator(".dr .ovd.run").waitFor();
        await page.locator('.dr .ovz[data-zone="3"]').click(); // the companies of one level
        await page.locator(".dr .list tr[data-t]").first().waitFor();
        await page.locator('.dr nav [data-v="ov"]').click();
        await page.locator(".dr #ovq").fill("Apple");
        await page.keyboard.press("Enter");
        await page.locator(".dr .hd p", { hasText: "AAPL" }).waitFor();
        await page.reload({ waitUntil: "load" }); // the address of a company, as somebody would send it
        await page.locator(".dr .hd p", { hasText: "AAPL" }).waitFor();
        if (page.viewportSize().width >= 900 && (await page.locator(".dr .rt").evaluate((column) => column.clientHeight > innerHeight))) throw new Error("the columns of a company don't scroll");
        if (page.viewportSize().width < 900) await page.locator(".dr [data-back]").click();
        await page.locator('.dr [data-g="2"]').click();
        await page.locator('.dr [data-g="2"][aria-pressed="true"]').waitFor();
        await page.locator('.dr .vws [data-v="cmp"]').click();
        await page.locator(".dr .cmp, .dr .alone .join").first().waitFor();
        if (await page.locator(".dr .alone").count()) return; // the site itself, without an account
        await page.locator(".dr #cq").fill("TSLA");
        await page.keyboard.press("Enter");
        await page.locator(".dr .cmp th", { hasText: "TSLA" }).waitFor();
        await page.locator('.dr nav [data-v="rec"]').click();
        await page.locator(".dr .rec svg.cal").waitFor();
    },
    "/insights": async (page) => {
        const cards = await page.locator("a.is-card").count();
        if (cards < 6) throw new Error(`only ${cards} findings`);
        await page.locator('.st-key-insights [data-testid="stPopoverButton"]').click();
        await page.locator(".st-key-insights_menu a", { hasText: "See All Insights" }).waitFor();
        await page.keyboard.press("Escape");
        await page.locator("a.is-card", { hasText: "Industry Sales" }).click();
        await page.waitForURL("**/industry-sales");
    },
    "/industry-sales": async (page) => {
        if (!(await page.locator('[data-part="offherd_industries"]').count())) return;
        const its = page.locator(".sales"), tab = (name) => its.locator(`.top [data-tab="${name}"]`).click(), title = its.locator(".mid h2, .page h2").first();
        const first = await its.locator(".hero h2").innerText();
        await its.locator(".ask").click();
        await its.locator(".hero h2").filter({ hasNotText: first }).waitFor();
        await its.locator("[data-play]").click(); // the map runs through the years
        await its.locator(".at h2", { hasText: "201" }).waitFor();
        await its.locator("[data-play]").click();
        await its.locator('[data-tile="Stores"]').click();
        await title.filter({ hasText: "Stores" }).waitFor();
        for (const [part, sign] of [["every", "[data-sort]"], ["share", ".sides"], ["profit", "table.ct"]]) { await its.locator(`.vw [data-go*="part=${part}"]`).click(); await its.locator(`.mid ${sign}`).first().waitFor(); }
        for (let back = 0; back < 4; back++) await page.goBack(); // to the map, not out of the page
        await its.locator(".tls").waitFor();
        await tab("industries"); // opens with an industry, its companies and the proof
        await its.locator(".list [data-row]").nth(1).click();
        await its.locator(".ev .whom").waitFor();
        await tab("big");
        await its.locator('[data-ask="find"]').pressSequentially("starbucks");
        await its.locator('[data-ask="industries"]').press("Enter");
        await its.locator('.ev a[href^="https://www.sec.gov/Archives/"]').first().waitFor();
        await page.reload({ waitUntil: "load" }); // the address of a company, as somebody would send it
        await title.filter({ hasText: "Restaurants" }).waitFor();
        await tab("mine");
        await its.locator('[data-ask="mine"]').fill("costco");
        await its.locator('[data-add="COST"]').click();
        await its.locator(".mt", { hasText: "Costco" }).waitFor();
        for (const [name, sign] of [["next", ".page table"], ["reported", ".rt"], ["profit", ".in-map circle"], ["compare", ".cmp"], ["history", ".hr"]]) { await tab(name); await its.locator(sign).first().waitFor(); }
        await its.locator('[data-value="table"]').click();
        await its.locator(".yt").waitFor();
        await its.locator(".spans button").first().click();
        await its.locator(".qt").waitFor();
        for (const [asked, name] of [["view=overview", "big"], ["view=companies&industry=Stores", "industries"], ["company=SBUX", "industries"], ["view=quarters", "history"], ["new=1", "big"]]) { // links on other pages and older ones
            await page.goto(`${page.url().split("?")[0]}?${asked}`, { waitUntil: "load" });
            await its.locator(`.top [data-tab="${name}"][aria-current]`).waitFor({ state: "attached" });
        }
    },
    "/in/markets": (page) => changes(page, page.locator(".st-key-view button").nth(1)),
    "/in/charts": chart,
    "/charts?symbol=NVDA": shows("NVDA", "/charts"),
    "/charts?stock=NVDA": shows("NVDA", "/charts"),
    "/markets?stock=NVDA": shows("NVDA", "/stock/NVDA"),
    "/in/charts?stock=TCS.NS": shows("TCS.NS", "/in/charts"),
};

// A value that a script forgot to leave out shows as a word. Charts keep theirs to themselves, so they are asked one by one
const strayWords = () => {
    const parts = [document.querySelector("#page"), ...[...document.querySelectorAll('[data-part="offherd_chart"]')].flatMap((box) => [...(box.shadowRoot?.children ?? [])])];
    return [...new Set(parts.flatMap((part) => part?.innerText?.match(/\b(null|undefined|NaN)\b/g) ?? []))];
};

async function check(place, press) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }), wrong = [];
    page.setDefaultTimeout(20000);
    page.on("pageerror", (error) => wrong.push(String(error).split("\n")[0]));
    await page.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));
    try {
        const answer = await page.goto(address + place, { waitUntil: "load" });
        if (!answer.ok()) throw new Error(`answers ${answer.status()}`);
        await press(page);
        const slips = await page.evaluate(strayWords);
        if (slips.length) throw new Error(`shows ${slips.join(", ")}`);
    } catch (error) {
        wrong.push(String(error).split("\n")[0]);
    }
    await page.close();
    console.log(wrong.length ? `::error::${place}: ${[...new Set(wrong)].join("; ")}` : `${place} works`);
    return wrong.length;
}

// On phones "What Bosses Are Paid For" was once printed over the icon beside it. No name in the menu may touch another or reach past the edge
const crowded = () => {
    const menu = document.querySelector(".st-key-full_menu"), edge = menu.getBoundingClientRect().right;
    const box = (part) => { const range = document.createRange(); range.selectNodeContents(part); return range.getBoundingClientRect(); };
    const rows = [...menu.querySelectorAll("a, .menu-group")].filter((row) => row.offsetWidth).map((row) => {
        const name = row.querySelector("p") ?? row, boxes = [name, row.querySelector(".icon")].filter(Boolean).map(box);
        return { name: name.textContent.trim(), left: Math.min(...boxes.map((one) => one.left)), right: Math.max(...boxes.map((one) => one.right)), top: Math.min(...boxes.map((one) => one.top)), bottom: Math.max(...boxes.map((one) => one.bottom)) };
    });
    if (rows.length < 10) return [`only ${rows.length} names in the menu`];
    const touch = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
    return rows.flatMap((a, at) => [...(a.right > edge + 1 ? [`${a.name} reaches past the edge`] : []), ...rows.slice(at + 1).filter((b) => touch(a, b)).map((b) => `${a.name} lies over ${b.name}`)]);
};

async function phoneMenu(place) {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } }), wrong = [];
    page.setDefaultTimeout(20000);
    await page.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));
    try {
        await page.goto(address + place, { waitUntil: "load" });
        await page.locator('.st-key-all_pages [data-testid="stPopoverButton"]').click();
        await page.locator(".st-key-full_menu a").first().waitFor();
        await page.evaluate(() => document.fonts.ready);
        const insights = page.locator(".st-key-insights_row summary"); // its pages open in place. India has none
        if (await insights.count()) {
            await insights.click();
            await page.locator(".st-key-insights_row a", { hasText: "See All Insights" }).waitFor();
        }
        for (const width of [320, 360, 390, 430]) {
            await page.setViewportSize({ width, height: 844 });
            wrong.push(...(await page.evaluate(crowded)).map((one) => `${one} at ${width} px`));
        }
    } catch (error) {
        wrong.push(String(error).split("\n")[0]);
    }
    await page.close();
    console.log(wrong.length ? `::error::menu on phones, ${place}: ${wrong.join("; ")}` : `the menu on phones works, ${place}`);
    return wrong.length;
}

const results = await Promise.all([...Object.entries(CHECKS).map(([place, press]) => check(place, press)), phoneMenu("/"), phoneMenu("/in")]);
await browser.close();
server?.close();
process.exit(results.some(Boolean) ? 1 : 0);
