// The newest of the files that live.py puts into a release on GitHub about once a minute, one for each country, for worker.js.
//
// Cloudflare runs many copies of the Worker, and each keeps its own file in memory. One that nobody asked for a while has old
// prices, so while the market is open it looks for newer ones before it answers. Otherwise one visitor saw 9:52 and the next 9:50.

const FILES = "https://github.com/AyaanSM/Automated-Investment-Screener/releases/download/market-data/";
const LOOK_EVERY = 20; // seconds between looks for a newer file. Meanwhile everybody gets the copy in memory
const LOOK_AGAIN = 5; // seconds after a look that found nothing to use, as the file is gone for a moment whenever a newer one replaces it
const TOO_OLD = 60; // seconds since the last good look, after which visitors wait for the next one while the market is open
const WAIT = 5; // seconds for GitHub to answer. After that a visitor gets the last copy, or what was built in the evening
const OPEN = { in: [3.75, 10.5], us: [10.5, 21.25] }; // hours in UTC with new prices, for New York in summer and in winter. There it starts with the futures, three hours before the open

const kept = {}; // by country: {next, looked, busy, bundle}
const built = {}; // by country: when its files on this site were made

// From the private storage at Cloudflare once the site has it, see market_files.py. GitHub's copy is for everybody
async function download(env, code) {
    const kept = await env.FILES?.get(`live_${code}.bin`);
    if (kept) return read(await kept.arrayBuffer());
    if (env.FILES && env.PUBLIC_FILES === "off") throw new Error(`live_${code}.bin isn't in the storage`);
    const answer = await fetch(`${env.LIVE_FILES ?? FILES}live_${code}.bin`, { signal: AbortSignal.timeout(WAIT * 1000), cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": LOOK_EVERY, "400-599": LOOK_AGAIN } } });
    if (!answer.ok) throw new Error(`live_${code}.bin: ${answer.status}`);
    return read(await answer.arrayBuffer());
}

function read(data) {
    const size = new DataView(data).getUint32(0, true);
    return { ...JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size))), data, start: 4 + size };
}

function isOpen(code, time = Date.now()) {
    const now = new Date(time), hour = now.getUTCHours() + now.getUTCMinutes() / 60;
    return now.getUTCDay() % 6 !== 0 && hour >= OPEN[code][0] && hour < OPEN[code][1];
}

// Whether prices can have moved since the files on this site were made. After an evening's build they can't, and then nobody waits for GitHub
const STEP = 900_000, LONG = 5 * 86_400_000; // ms

function movedSince(code, time) {
    if (!(Date.now() - time < LONG)) return true;
    for (let at = time; at < Date.now(); at += STEP) if (isOpen(code, at)) return true;
    return isOpen(code);
}

// The newest bundle, or null when there is none that fits the files of this site. needed says that the site has no file of its own to give instead
export async function newest(env, context, code, needed = false) {
    built[code] ??= await env.ASSETS.fetch(`https://site${code === "us" ? "" : `/${code}`}/live.json`).then((answer) => answer.json()).then((about) => about.built);
    const mine = kept[code] ??= { next: 0, looked: 0, busy: null, bundle: null }, fits = (bundle) => bundle?.built === built[code];
    if (Date.now() >= mine.next && !mine.busy) {
        mine.busy = download(env, code)
            .then((bundle) => {
                if (!(fits(mine.bundle) && (!fits(bundle) || bundle.taken < mine.bundle.taken))) mine.bundle = bundle; // another of Cloudflare's places can still have the one before
                if (fits(bundle)) mine.looked = Date.now();
                mine.next = Date.now() + (fits(bundle) ? LOOK_EVERY : LOOK_AGAIN) * 1000;
            }, (error) => {
                console.warn(String(error));
                mine.next = Date.now() + LOOK_AGAIN * 1000;
            })
            .finally(() => { mine.busy = null; });
        context.waitUntil(mine.busy);
    }
    if (fits(mine.bundle) ? isOpen(code) && Date.now() - mine.looked > TOO_OLD * 1000 : needed || movedSince(code, built[code] * 1000)) await mine.busy;
    return fits(mine.bundle) ? mine.bundle : null;
}

// ---------------------------------------------------------------- the newest prices of some companies

const SHARDS = 256; // as in writing.py

function shardOf(ticker) {
    let number = 0;
    for (const letter of ticker) number = (number * 31 + letter.charCodeAt(0)) % 65521;
    return number % SHARDS;
}

// One file out of a bundle, unpacked. The bundle keeps it, as many visitors ask for the same companies
function fileOf(bundle, name) {
    bundle.read ??= new Map();
    if (!bundle.read.has(name)) {
        const [at, length] = bundle.files[name] ?? [];
        bundle.read.set(name, at === undefined ? Promise.resolve({}) : new Response(new Blob([new Uint8Array(bundle.data, bundle.start + at, length)]).stream().pipeThrough(new DecompressionStream("gzip"))).json());
    }
    return bundle.read.get(name);
}

// Prices that fetch_market.py sends straight here, so that they don't wait for live.py to draw its pages, and go on while the site is
// being published: every company once a minute, and the largest every 15 seconds. Only the private storage has them
const STRAIGHT = { "prices_us.json": 60, "largest_us.json": 15 }; // seconds from one to the next
const STRAIGHT_AGAIN = 5; // seconds between looks for one that should be there
const STOPPED = 600_000; // ms after which the job must have stopped, and the bundle counts
const straight = {}; // by file: {next, busy, taken, prices}

async function straightPrices(env, name) {
    const mine = straight[name] ??= { next: 0, busy: null, taken: 0, prices: {} };
    if (Date.now() >= mine.next) {
        mine.busy ??= env.FILES.get(name).then(async (file) => {
            const found = file && await file.json(), taken = found ? Date.parse(found.taken) : 0;
            if (taken > mine.taken) Object.assign(mine, { taken, prices: found.prices });
            mine.next = Math.max(mine.taken + STRAIGHT[name] * 1000, Date.now() + STRAIGHT_AGAIN * 1000);
        }).catch((error) => { console.warn(String(error)); mine.next = Date.now() + STRAIGHT_AGAIN * 1000; }).finally(() => { mine.busy = null; });
        await mine.busy;
    }
    return mine;
}

/** {ticker: [price, today's change, name, when it was traded]} of the companies that have one, or null when there are no newer prices than the site's own files. */
export async function pricesOf(env, context, code, tickers) {
    const files = env.FILES && code === "us" && isOpen(code) ? await Promise.all(Object.keys(STRAIGHT).map((name) => straightPrices(env, name))) : [];
    const newer = files.filter(({ taken }) => Date.now() - taken < STOPPED).sort((one, other) => other.taken - one.taken);
    const bundle = await newest(env, context, code);
    if (!bundle && !newer.length) return null;
    const drawn = bundle ? Date.parse(bundle.taken) : 0;
    const found = await Promise.all(tickers.map(async (ticker) => {
        const name = `live/prices-${shardOf(ticker)}.json`, now = newer.find(({ taken, prices }) => taken >= drawn && Object.hasOwn(prices, ticker));
        const old = bundle ? (await fileOf(bundle, name))[ticker] : (await ownFile(env, name))[ticker];
        const [price, change, when] = now?.prices[ticker] ?? [];
        return [ticker, now ? [price, change, old?.[2] ?? null, when] : old];
    }));
    return Object.fromEntries(found.filter(([, price]) => price));
}

const own = new Map(); // the site's own files, for the names while no bundle fits it
function ownFile(env, name) {
    if (!own.has(name)) own.set(name, env.ASSETS.fetch(`https://site/${name}`).then((answer) => (answer.ok ? answer.json() : {})).catch(() => ({})));
    return own.get(name);
}

// ---------------------------------------------------------------- the main markets of the last seconds

const NEWS_EVERY = 30; // seconds between looks for newer items of the reporter
const latest = {}; // by country: {next, busy, text}

/** The newest news and filings as text, or null when there are none. fetch_feed.py puts them into the private storage every minute, day and night. */
export async function feed(env, code) {
    if (!env.FILES) return null;
    const mine = latest[code] ??= { next: 0, busy: null, text: null };
    if (Date.now() >= mine.next) {
        mine.busy ??= env.FILES.get(`feed_${code}.json`).then(async (file) => {
            if (file) mine.text = await file.text();
        }).catch((error) => console.warn(String(error))).finally(() => { mine.next = Date.now() + NEWS_EVERY * 1000; mine.busy = null; });
        await mine.busy;
    }
    return mine.text;
}

// fetch_market.py puts the main markets into the private storage about every 15 seconds while New York trades, and fetch_feed.py puts whatever trades
// at any hour, such as coins, there once a minute
const QUICK = { "now_us.json": 15, "night_us.json": 60 }; // seconds from one to the next
const QUICK_AGAIN = 2, NIGHT_AGAIN = 10; // seconds between looks for one that should be there
const main = {}; // by file: {next, busy, text, taken}

/** The file as text, or null when there is none. */
export async function quick(env, name = "now_us.json") {
    if (!env.FILES) return null;
    const mine = main[name] ??= { next: 0, busy: null, text: null, taken: 0 }, again = QUICK[name] > 15 ? NIGHT_AGAIN : QUICK_AGAIN;
    if (Date.now() >= mine.next) {
        mine.busy ??= env.FILES.get(name).then(async (file) => {
            const text = file && await file.text(), taken = text ? Date.parse(JSON.parse(text).taken) : 0;
            if (taken >= mine.taken && text) [mine.text, mine.taken] = [text, taken];
            mine.next = Math.max(mine.taken + QUICK[name] * 1000, Date.now() + again * 1000);
        }).catch((error) => { console.warn(String(error)); mine.next = Date.now() + again * 1000; }).finally(() => { mine.busy = null; });
        await mine.busy;
    }
    return mine.text;
}
