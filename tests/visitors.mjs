// People who use the fast site on several days, with real pages and a real store. test_visitors.py runs it.
//     node visitors.mjs ADDRESS KEY

import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright");
const [address, key] = process.argv.slice(2);
const browser = await chromium.launch(), out = {};
const now = (text) => fetch(`${address}/test/now?at=${Date.parse(text)}`);

async function device({ program = false } = {}) {
    // Playwright's own name for itself has "Headless" in it, and it says that a program drives it
    const context = await browser.newContext(program ? {} : { userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36" });
    await context.addInitScript((program) => {
        localStorage.setItem("offherd:terms", '"2026-12-27"');
        if (!program) Object.defineProperty(Navigator.prototype, "webdriver", { get: () => false });
    }, program);
    const page = await context.newPage(), said = [];
    page.setDefaultTimeout(20000);
    page.on("response", (answer) => { if (answer.url() === `${address}/visit`) said.push(answer.status()); });
    const wait = () => page.waitForTimeout(600);
    return {
        page, context, said, wait,
        async use(path) { await page.goto(address + path, { waitUntil: "load" }); await page.mouse.move(200, 300); await page.mouse.move(210, 310); await page.mouse.wheel(0, 200); await wait(); },
        cookie: async () => (await context.cookies(`${address}/visit`)).find(({ name }) => name === "bullarrow_visits")?.value ?? null,
    };
}

const owner = await device();
const numbers = () => owner.page.evaluate(() => fetch("/visitors?as=json").then((answer) => (answer.ok ? answer.json() : answer.status)));
out.withoutKey = (await owner.page.goto(`${address}/visitors`)).status();
out.wrongKey = (await owner.page.goto(`${address}/visitors?key=wrong`)).status();
await owner.page.goto(`${address}/visitors?key=${key}`);
out.address = owner.page.url().replace(address, "");
out.before = await numbers();

const ann = await device(), bob = await device(), program = await device({ program: true });
await now("2026-12-28T18:00:00Z"); // the day before counting starts
await ann.use("/stock/KO");
out.early = [ann.said.length, await ann.cookie()];

await now("2026-12-29T18:00:00Z");
await owner.use("/stock/KO");
await program.use("/stock/KO");
out.owner = [owner.said, await owner.cookie()];
out.program = program.said;
await bob.page.goto(`${address}/stock/KO`, { waitUntil: "load" }); // it's only opened
await bob.wait();
out.onlyOpened = bob.said.length;
out.nobody = await numbers();

await ann.use("/stock/KO");
await ann.page.locator('[href="#watch"]').click(); // on, off and on again counts once
await ann.page.locator('[href="#watch"]').click();
await ann.page.locator('[href="#watch"]').click();
await ann.wait();
await bob.use("/stock/KO");
await bob.page.locator('.st-key-top_bar [data-part="offherd_search"] input').first().click();
await bob.page.keyboard.type("nike", { delay: 60 });
await bob.page.waitForTimeout(500);
await bob.page.keyboard.press("Enter");
await bob.page.waitForURL(/NKE/);
await bob.page.mouse.move(100, 200);
await bob.page.mouse.move(110, 210); // the first move on a page has no distance yet
await bob.wait();
await bob.use("/stock/AAPL");
out.firstDay = await numbers();

await now("2026-12-31T18:00:00Z");
await ann.use("/stock/KO");
await ann.use("/screener");
await ann.page.locator("#page button[data-id]:visible").first().click();
await ann.wait();
// Auth0's own page can't be shown here, so the way there leads right back, as in account_lists.mjs
await ann.context.route("**/sign-in/*", async (route) => {
    const answer = await route.fetch({ maxRedirects: 0 }), asked = new URL(answer.headers().location).searchParams;
    const code = Buffer.from(JSON.stringify({ sub: "google-oauth2|visitors-ann", name: "ann", email: "ann@example.com", nonce: asked.get("nonce") })).toString("base64");
    return route.fulfill({ response: answer, headers: { ...answer.headers(), location: `${asked.get("redirect_uri")}?code=${encodeURIComponent(code)}&state=${asked.get("state")}` } });
});
await ann.page.goto(`${address}/sign-in/google?back=%2Fportfolio`);
await ann.page.getByRole("button", { name: "Add Ticker", exact: true }).click();
await ann.page.locator(".picker input").click();
await ann.page.keyboard.type("KO", { delay: 30 });
await ann.page.locator("#matches [role=option]").first().click();
await ann.page.locator('input[data-id^="listed_shares"]').click();
await ann.page.keyboard.type("7", { delay: 30 });
await ann.page.getByRole("button", { name: "Add", exact: true }).click();
await ann.page.locator(".pe-name b").first().waitFor();
await ann.page.locator(".st-key-portfolio_save button").click();
await ann.page.getByRole("heading", { name: "My Portfolio" }).first().waitFor();
await ann.wait();
out.secondDay = await numbers();

await owner.page.goto(`${address}/visitors`);
out.text = await owner.page.locator("main").innerText();
for (const [name, size] of [["computer", { width: 1280, height: 900 }], ["phone", { width: 390, height: 844 }]]) {
    await owner.page.setViewportSize(size);
    out.wide = Math.max(out.wide ?? 0, await owner.page.evaluate(() => document.documentElement.scrollWidth - innerWidth));
    if (process.env.PICTURES) await owner.page.screenshot({ path: `${process.env.PICTURES}/${name}.png`, fullPage: true });
}

// The Account page takes the cookie away
await ann.page.goto(`${address}/account?view=security`, { waitUntil: "load" });
await ann.page.getByText("Only in This Browser").click();
await ann.page.locator('[data-id="browser_remove"]').click();
await ann.page.getByRole("button", { name: "Yes, Remove It" }).click();
out.removed = (await ann.context.cookies(`${address}/visit`)).filter(({ name }) => name === "bullarrow_visits").length;
console.log(JSON.stringify(out));
await browser.close();
