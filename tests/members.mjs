// A visitor who meets the invitation to create an account and signs in, with real pages and a stand-in for Auth0. test_members.py runs it.
//     node members.mjs ADDRESS

import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright");
const address = process.argv[2], browser = await chromium.launch(), context = await browser.newContext(), page = await context.newPage(), errors = [];
page.setDefaultTimeout(20000);
page.on("pageerror", (error) => errors.push(String(error)));
await context.addInitScript(() => localStorage.setItem("offherd:terms", '"2026-12-27"'));
// Auth0's own page can't be shown here, so the way there leads right back
await context.route("**/sign-in/*", async (route) => {
    const answer = await route.fetch({ maxRedirects: 0 }), asked = new URL(answer.headers().location).searchParams;
    const code = Buffer.from(JSON.stringify({ sub: "google-oauth2|members", name: "ann", email: "ann@example.com", nonce: asked.get("nonce") })).toString("base64");
    return route.fulfill({ response: answer, headers: { ...answer.headers(), location: `${asked.get("redirect_uri")}?code=${encodeURIComponent(code)}&state=${asked.get("state")}` } });
});
await context.route("https://auth0.test/v2/logout*", (route) => route.fulfill({ status: 302, headers: { location: `${address}/` } }));

const seen = async () => [await page.locator('[class*="st-key-signed_in_part_"]:visible').count() > 0, await page.locator(".members:visible").count() > 0];
await page.goto(`${address}/portfolio`);
const invited = (await page.locator("h1").innerText()).trim();
await page.locator('[data-id="way_google"]').click();
await page.waitForURL(`${address}/portfolio`);
const opened = await page.getByRole("button", { name: "Add Ticker", exact: true }).waitFor().then(() => true), back = new URL(page.url()).pathname;
await page.goto(`${address}/stock/NKE`, { waitUntil: "load" });
const stock = await seen(), answers = await page.locator(".an:visible").first().evaluate((list) => {
    const block = list.closest('[class*="st-key-block_"]').getBoundingClientRect(), own = list.getBoundingClientRect();
    return own.top > block.top && own.bottom <= block.bottom; // or they lie over what comes next
});
await page.setViewportSize({ width: 390, height: 844 });
const tooWide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth); // members have one more button there
await page.goto(`${address}/account`);
await page.locator('[data-id="sign_out"]').click();
await page.waitForURL(`${address}/`);
await page.goto(`${address}/stock/NKE`, { waitUntil: "load" });
console.log(JSON.stringify({ invited, back, opened, stock, answers, tooWide, signedOut: await seen(), errors }));
await browser.close();
