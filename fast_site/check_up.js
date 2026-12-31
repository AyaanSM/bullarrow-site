// The check-up of funds and portfolios, only for the site's admins until its prices are licensed. admin.js checks who asks.
//
//   /admin/check-up             the page (check_up_page.js)
//   /admin/check-up/about       when the file was made, the typical fee, and what became of the funds of 2016
//   /admin/check-up/names       the name of every fund and stock by its ticker, for the suggestions
//   /admin/check-up/of?names=   what we know of up to 60 funds and stocks. The page counts by itself, and amounts never come here
//
// fund_check.py says how the file is made. It is in the private storage, as it holds every company of a thousand funds.

import { PAGE } from "./check_up_page.js";
import { MATH } from "./check_up_math.js";

const FILE = "records/fund-check/check-up.bin", AGAIN = 600_000; // ms between looks for a newer file
const MOST = 60, MARKET = "VOO", ONE_COMPANY = { GOOG: "GOOGL", FOX: "FOXA", NWS: "NWSA" };
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const kept = { looked: 0, mark: "", head: null, data: null, at: 0, funds: new Map() };

const unpacked = (bytes) => new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).json();

/** The newest file, or null. Its head stays in memory, and so does each fund that somebody asked for. */
async function file(env) {
    if (!env.BACKUPS) return null;
    if (Date.now() - kept.looked > AGAIN) {
        const found = await env.BACKUPS.get(FILE, kept.mark ? { onlyIf: { etagDoesNotMatch: kept.mark } } : {});
        if (found?.body) {
            const data = await found.arrayBuffer(), size = new DataView(data).getUint32(0, true);
            Object.assign(kept, { mark: found.etag, data, at: 4 + size, head: await unpacked(new Uint8Array(data, 4, size)), funds: new Map() });
        }
        if (kept.head) kept.looked = Date.now();
    }
    return kept.head;
}

async function fundOf(ticker) {
    if (!kept.funds.has(ticker)) {
        const [at, length] = kept.head.funds[ticker];
        kept.funds.set(ticker, unpacked(new Uint8Array(kept.data, kept.at + at, length)));
    }
    return kept.funds.get(ticker);
}

async function known(head, names) {
    const funds = {}, stocks = {}, renamed = {}, unknown = [], numbers = {}, cheap = {};
    for (const name of [...new Set([...names, MARKET])]) {
        const ticker = Object.hasOwn(head.funds, name) ? name : Object.hasOwn(head.symbols, name) ? head.symbols[name] : null;
        if (ticker) {
            funds[ticker] ??= await fundOf(ticker);
            if (ticker !== name) renamed[name] = ticker; // another share class of the same fund
        } else if (Object.hasOwn(head.stocks, name) || Object.hasOwn(head.stocks, ONE_COMPANY[name] ?? "")) stocks[name] = head.stocks[name] ?? head.stocks[ONE_COMPANY[name]];
        else unknown.push(name);
    }
    for (const fund of Object.values(funds)) {
        if (fund.like) cheap[fund.like[0]] = (await fundOf(fund.like[0])).fee;
        for (let at = 0; at < fund.held.length; at += 2) numbers[fund.held[at]] = head.companies[fund.held[at]];
    }
    return { funds, stocks, renamed, unknown, names: numbers, cheap };
}

/** What the first of these tickers that we know owns, with the S&P 500 fund beside it, or null. For the reports on funds. */
export async function ownedBy(env, tickers) {
    const head = await file(env), ticker = head && tickers.map((one) => (Object.hasOwn(head.funds, one) ? one : Object.hasOwn(head.symbols, one) ? head.symbols[one] : null)).find(Boolean);
    if (!ticker) return null;
    const { funds, names } = await known(head, [ticker]);
    return { ticker, fund: funds[ticker], market: funds[MARKET], names, typical: head.market.median };
}

export const checkUpPage = () => PAGE.replace("MATH_HERE", () => MATH);

/** The answer to an address of the check-up, or null for any other. */
export async function checkUp(env, url, what) {
    if (!["check-up/about", "check-up/names", "check-up/of"].includes(what)) return null;
    const head = await file(env);
    if (!head) return say({ error: "The file with the funds isn't in the private storage yet. Start the job Read what funds cost and own on GitHub once." }, 503);
    if (what === "check-up/about") return say({ made: head.made, market: head.market, past: head.past, count: Object.keys(head.funds).length });
    if (what === "check-up/names") return say(head.names);
    const names = (url.searchParams.get("names") ?? "").split(",").filter((name) => /^[\w.^=-]{1,15}$/.test(name));
    if (!names.length || names.length > MOST) return say({ error: "Up to 60 funds and stocks fit into one check-up." }, 400);
    return say(await known(head, names));
}
