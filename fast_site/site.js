// What the finished pages need in the browser. build.py writes everything else into the pages themselves.
//
// The search, the chart and the market lists are the same files that the Streamlit site uses. mount() gives them what
// Streamlit would: a place on the page, their data and a way to say what the visitor did.

const site = window.offherdSite;
const $ = (find, from = document) => from.querySelector(find);
const all = (find, from = document) => [...from.querySelectorAll(find)];
const fileName = (symbol) => symbol.replace(/[^A-Za-z0-9.-]/g, "_"); // as in build.py
const onPhone = () => innerWidth <= 640;

const loaded = new Map();
function load(address) { // each file once
    if (!loaded.has(address)) {
        const again = (answer) => (answer.ok ? answer : fetch(address, { cache: "reload" })); // the browser may keep an old answer that it's missing
        loaded.set(address, fetch(address).then(again).then((answer) => {
            if (!answer.ok) throw new Error(`${address}: ${answer.status}`);
            return answer.json();
        }).catch((error) => {
            loaded.delete(address); // so that the next try can work
            throw error;
        }));
    }
    return loaded.get(address);
}

const saved = {
    read(name, other) {
        try { return JSON.parse(localStorage.getItem(`offherd:${name}`)) ?? other; } catch { return other; }
    },
    write(name, value) {
        try { localStorage.setItem(`offherd:${name}`, JSON.stringify(value)); } catch { /* a private window can refuse, and then it holds for this page only */ }
        if (KEPT.test(name)) keepLists();
    },
};

// ---------------------------------------------------------------- a visitor's account

const KEPT = /^((portfolio|watchlists?)(-in)?|reasons)$/;
let drawn = null; // page.js, on a page that it draws
const MEMBER = document.cookie.includes("offherd_signed_in=1") || !site.locked; // or a site that asks nobody for an account
const account = site.lists && document.cookie.includes("offherd_signed_in=1") ? import(site.lists) : null;

// Whether a newer list can come onto the page, or the visitor is in the middle of something
const isFree = () => !justDrawn() && (drawn ? drawn.isFree() : !document.activeElement?.matches("input, textarea"));

// The page is drawn again with what another browser saved. Not over and over, whatever happens
const justDrawn = () => { try { return Date.now() - Number(sessionStorage.getItem("offherd-again") ?? 0) < 5000; } catch { return true; } };
function again(done) {
    if (!done?.came.length) return;
    sessionStorage.setItem("offherd-again", Date.now());
    location.reload();
}

const keepLists = () => account?.then(({ changed }) => changed(isFree)).then(again).catch(console.error);

// ---------------------------------------------------------------- how many people come

// visitors.js counts them, without knowing who they are. A program that only opens pages never taps, types or scrolls, and one that drives
// a browser says so. Whatever couldn't be sent before the next page opened goes along with that one's
const counts = site.follow && !/^\/admin(\/|$)/.test(location.pathname) && navigator.cookieEnabled && !navigator.webdriver;
const UNSAID = "offherd-unsaid";
let saying = Promise.resolve();
const unsaid = new Set((() => { try { return JSON.parse(sessionStorage.getItem(UNSAID)) ?? []; } catch { return []; } })());
// A link in a post on a social network ends in ?from=, see desk.js. It is told with the first use of the page, and leaves the address
const cameFrom = new URLSearchParams(location.search).get("from");
if (cameFrom) { const plain = new URL(location.href); plain.searchParams.delete("from"); history.replaceState(history.state, "", plain); }
const keepUnsaid = () => { try { sessionStorage.setItem(UNSAID, JSON.stringify([...unsaid])); } catch { /* then it holds for this page only */ } };

async function sayDone() {
    const now = [...unsaid];
    if (!now.length) return;
    const answer = await fetch(`${site.root}/visit`, { method: "POST", body: JSON.stringify(now), keepalive: true }).catch(() => null);
    if (!answer?.ok) return;
    now.forEach((what) => unsaid.delete(what));
    keepUnsaid();
}

// "page" once somebody uses a page, and then what they did: "search", "watch", "portfolio" or "screen"
function did(what) {
    if (!counts) return;
    unsaid.add(what);
    keepUnsaid();
    saying = saying.then(sayDone); // one after the other, as the answer to the first one says who has been here before
}

if (counts) {
    const SIGNS = ["pointerdown", "keydown", "wheel", "touchmove", "mousemove"], options = { capture: true, passive: true };
    const used = (event) => {
        if (!event.isTrusted || (event.type === "mousemove" && !event.movementX && !event.movementY)) return; // a script did it, or the page moved under a mouse that lay still
        SIGNS.forEach((name) => removeEventListener(name, used, options));
        did("page");
        did(`at.${location.pathname.replace(/\.html$/, "")}`);
        if (/^[a-z0-9]+\.[a-z0-9-]+$/.test(cameFrom ?? "")) did(`from.${cameFrom}`);
        const story = $("article.full[data-read]"); // the page of one story, so that we know how often each one is read
        if (story) did(`read.${story.dataset.read}`);
    };
    SIGNS.forEach((name) => addEventListener(name, used, options));
}

const stockLink = (ticker, built = true) => (built ? `${site.base}/stock/${ticker}` : `${site.live}/stock?stock=${encodeURIComponent(ticker)}`);
const openStock = (ticker, built, part) => { location.href = stockLink(ticker, built) + (part ? `#${part}` : ""); };

// ---------------------------------------------------------------- prices during the day

const SHARDS = 256; // as in live.py
const MOST_PRICES = 60; // companies in one request, as in worker.js
const EVERY = 60_000; // ms, as a new snapshot appears about once a minute
const country = document.documentElement.dataset.country;
const HOURS = { us: ["America/New_York", 9 * 60 + 25, 16 * 60 + 20], in: ["Asia/Kolkata", 9 * 60 + 10, 16 * 60 + 5] }[country];

function shardOf(ticker) {
    let number = 0;
    for (const letter of ticker) number = (number * 31 + letter.charCodeAt(0)) % 65521;
    return number % SHARDS;
}

// before is how many minutes ahead of the open count too
function trading(before = 0) {
    const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: HOURS[0], weekday: "short", hour: "numeric", minute: "numeric", hourCycle: "h23" }).formatToParts().map(({ type, value }) => [type, value]));
    const minute = Number(parts.hour) * 60 + Number(parts.minute);
    return !["Sat", "Sun"].includes(parts.weekday) && minute >= HOURS[1] - before && minute < HOURS[2];
}

// A file that changes during the day, or null on a host that has none
const newest = (name, base = site.base) => fetch(`${base}/${name}`, { cache: "no-cache" }).then((answer) => (answer.ok ? answer : null), () => null);
const newestQuotes = (ticker) => newest(`live/${shardOf(ticker)}.json`).then((answer) => answer?.json()).then((found) => found?.[ticker] ?? null);

/** The newest prices of some companies and funds, as {ticker: [price, today's change, name]}. Those without a price are left out. base is
 *  where another country's pages are, for account.js, which shows the lists of both. */
async function pricesNow(tickers, base = site.base) {
    const asked = [...new Set(tickers)], shards = {}, found = {};
    const parts = Array.from({ length: Math.ceil(asked.length / MOST_PRICES) }, (_, at) => asked.slice(at * MOST_PRICES, (at + 1) * MOST_PRICES));
    const answers = await Promise.all(parts.map((names) => newest(`live/prices-of?names=${names.map(encodeURIComponent).join()}`, base).then((answer) => answer?.json()).catch(() => null)));
    if (answers.every(Boolean)) return Object.assign(found, ...answers);
    // A host without the Worker only has the files that hold a few companies each
    await Promise.all([...new Set(asked.map(shardOf))].map(async (number) => { shards[number] = await newest(`live/prices-${number}.json`, base).then((answer) => answer?.json()); }));
    return Object.fromEntries(asked.flatMap((ticker) => { const found = shards[shardOf(ticker)]?.[ticker]; return found ? [[ticker, found]] : []; }));
}
site.pricesNow = pricesNow;

// Calls look() about once a minute while the market is open and the page is on the screen, and when a visitor comes back to it
const watched = [];
let seen = Date.now();
function follow(look) {
    if (!watched.length) {
        const again = () => { seen = Date.now(); watched.forEach((one) => one().catch(console.error)); };
        setInterval(() => { if (!document.hidden && trading()) again(); }, EVERY);
        document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - seen > EVERY) again(); });
    }
    watched.push(look);
}

// Adds the day so far to a chart, as _follow_prices in site_chart.py does
async function quoteChart(symbols) {
    const [quote, ...others] = await Promise.all(symbols.map(newestQuotes));
    if (!quote?.bar) return;
    const bars = Object.fromEntries(others.flatMap((other, at) => (other?.bar ? [[symbols[at + 1], { time: other.bar.time, close: other.bar.close }]] : [])));
    const data = { symbol: symbols[0], bar: quote.bar, others: bars, text: quote.text };
    window.offherdQuotes = { ...window.offherdQuotes, [data.symbol]: data };
    dispatchEvent(new CustomEvent("offherd-quote", { detail: data }));
}

// ---------------------------------------------------------------- the search

const PAGES = { "Top Investors": "top-investors", "Unusual Options": "options", "New Listings": "listings", "How It Works": "methodology" };
const word = (text) => decodeURIComponent(text.replace(/\+/g, " ")).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
// The finished file of an address, as place() in writing.py names it, or the address itself for page.js to draw
function placeOf(link, places) {
    const [page, asked] = link.split("?");
    const file = asked ? [page, ...asked.split("&").map((part) => part.split("=").map(word).join("-"))].join("/") : page;
    return `${site.base}/${places.has(file) ? file : link}`;
}
const VIEWS = { "All Markets": "market", "Earnings Calendar": "markets?view=Calendar&part=Company+Results", "Economic Reports": "markets?view=Calendar&part=Economic+Reports", "How Our Estimates Did": "markets?view=Calendar&part=How+Our+Estimates+Did", "Dividends and Splits": "markets?view=Calendar&part=Dividends+and+Splits", "Biggest Gainers": "markets?view=Movers&movers=Gainers", "Biggest Losers": "markets?view=Movers&movers=Losers", "Market Health": site.base.endsWith("/in") ? "markets?view=Prices&part=Market+Health" : "what-happens-next?part=market&show=health", "Create Your Own": "screener?view=build", "On the Most Lists": "screener?view=match", "Option Strategies": "options?view=strategies", "Company Announcements": "markets?view=Movers&part=Market+Pulse&pulse=announcements", "Insider Trades": "markets?view=Movers&part=Market+Pulse&pulse=insiders" };

// Leads to what was picked in a search
async function openFound([kind, key, part]) {
    did("search");
    const data = await load(site.search);
    if (kind === "stock") return openStock(key, data.built.includes(key), part);
    const asked = encodeURIComponent(key);
    const places = { screen: `screener?scan=${asked}`, investor: `top-investors?investor=${asked}`, firm: `top-investors?firm=${asked}`, option: `options?strategy=${asked}`, fund: `funds?fund=${asked}`, compare: `compare?stocks=${asked}`, tool: VIEWS[key] ?? PAGES[key] ?? key.toLowerCase() };
    if (data.markets?.[key]) places[kind] ??= `market?of=${data.markets[key]}`;
    location.href = placeOf(places[kind] ?? `charts?symbol=${asked}`, // a fund without a page of its own
        new Set(data.places));
}

async function startSearch(part) {
    const place = part.shadowRoot;
    if (!place || place.started) return;
    place.started = true;
    const [data, { default: run }] = await Promise.all([load(site.search), import(site.code.search)]);
    // The one on Home has a button, and offers well-known stocks before anything was ever picked
    const own = part.dataset.id === "home_search" && {
        first: JSON.parse($(".search", place).dataset.first ?? "[]"), hint: $("input", place).placeholder, button: $(".go", place).textContent,
    };
    run({ data: { ...data, ...own, money: country === "us" ? "$" : "\u20b9", prices: site.follow ? pricesNow : null }, parentElement: place, setTriggerValue: (_, found) => openFound(found) });
    if (place.activeElement?.matches("input")) place.activeElement.dispatchEvent(new Event("focus")); // it was already in use
    if ($("input", place).value) $("input", place).dispatchEvent(new Event("input"));
}

// ---------------------------------------------------------------- the chart

// Whether the visitor has made the site dark, see page_look.py
const isDark = () => document.documentElement.dataset.look === "dark";

const pricesOf = (symbol) => load(`${site.base}/prices/${fileName(symbol)}.json`);

// The same with every older day in front. Each list holds its first value and then the steps between values.
const whole = new Map();
function allPricesOf(symbol) {
    if (!whole.has(symbol)) {
        whole.set(symbol, (async () => {
            const recent = await pricesOf(symbol);
            if (!recent.older) return recent;
            const older = await load(`${site.base}/prices/${fileName(symbol)}.older.json`);
            const daily = Object.fromEntries(Object.entries(older).map(([key, steps]) => {
                const [first, ...rest] = recent.daily[key];
                return [key, [...steps, first - steps.reduce((sum, step) => sum + step, 0), ...rest]];
            }));
            return { ...recent, daily };
        })().catch((error) => {
            whole.delete(symbol);
            throw error;
        }));
    }
    return whole.get(symbol);
}

const idle = () => new Promise((done) => (window.requestIdleCallback ? requestIdleCallback(done, { timeout: 1500 }) : setTimeout(done, 300)));

// Draws the newest years first, and again with all of them once the browser has nothing else to do
async function drawChart(box, chart, { pick, compare = null, compared = chart.compare } = {}) {
    const wanted = box.wanted = Symbol("the newest request");
    box.symbols = chart.values ? null : [chart.symbol, ...compared];
    box.again = () => drawChart(box, chart, { pick, compare, compared });
    const symbols = [chart.symbol, ...compared];
    const [shared, { default: run }, styles] = await Promise.all([load(site.shared), import(site.code.chart), box.shadowRoot ? null : fetch(site.chartStyles).then((answer) => answer.text())]);
    const draw = async (read, span) => {
        const [main, ...others] = await Promise.all([read(chart.symbol), ...compared.map((symbol) => read(symbol).catch(() => null))]);
        if (box.wanted !== wanted) return; // the visitor has picked something else since
        let root = box.shadowRoot;
        if (!root) {
            root = box.attachShadow({ mode: "open" });
            const sheet = document.createElement("style"), place = document.createElement("div");
            sheet.textContent = styles;
            root.append(sheet, place);
        }
        const closes = (bars) => bars && { t: bars.t, c: bars.c };
        const beside = {}, figures = {};
        compared.forEach((symbol, at) => {
            if (!others[at]) return;
            beside[symbol] = { daily: closes(others[at].daily), intraday: closes(others[at].intraday) };
            figures[symbol] = others[at].figures;
        });
        const { desk, choices } = chart.options, own = desk && !chart.options.turn && !chart.options.grow ? saved.read(forCountry("watchlist"), []) : [];
        const mine = Object.fromEntries((Array.isArray(own) ? own : []).filter((symbol) => symbol in shared.names).map((symbol) => [symbol, shared.names[symbol]]));
        const options = Object.keys(mine).length ? { ...chart.options, choices: { "My Watchlist": mine, ...choices }, companies: [...new Set([...chart.options.companies, ...Object.keys(mine)])] } : chart.options;
        const data = {
            symbol: chart.symbol, daily: main.daily, intraday: main.intraday, names: shared.names, funds: shared.funds, brand: shared.brand, compare: beside, options,
            colors: shared[(isDark() ? "dark" : "light") + (chart.options.given ? "Many" : "")], stamp: [...symbols, isDark(), span, JSON.stringify(chart)].join(),
        };
        if (desk || chart.options.grow) data.events = { results: main.told ?? [], paid: main.paid ?? [], moves: main.moves ?? [] };
        if (main.figures && !chart.options.given) data.figures = { ...figures, [chart.symbol]: main.figures, groups: shared.groups, measures: shared.measures };
        if (main.quote && !window.offherdQuotes?.[chart.symbol]) window.offherdQuotes = { ...window.offherdQuotes, [chart.symbol]: main.quote };
        box.dataset.ready = "";
        run({ data, parentElement: root.lastChild, setTriggerValue: (name, value) => {
            if (name === "symbol") pick(value);
            if (name !== "compare" || !Array.isArray(value)) return;
            if (compare) compare(value);
            else drawChart(box, chart, { pick, compared: value.filter((symbol) => symbol in shared.names).slice(0, 4) });
        } });
    };
    // Values that the page worked out itself, such as what a portfolio was worth, come with the page
    if (chart.values) return draw(async (symbol) => (symbol === chart.symbol ? { daily: chart.values.daily } : chart.values.compare[symbol]), "own");
    // Somebody who chose a long range on an earlier visit gets it at once
    if (/"range":"(3Y|5Y|10Y|20Y|All)"/.test(JSON.stringify(saved.read("chart", "")))) {
        await draw(allPricesOf, "all");
        if (site.follow) quoteChart(symbols).catch(console.error);
        return;
    }
    await draw(pricesOf, "recent");
    if (site.follow) quoteChart(symbols).catch(console.error);
    if (!(await Promise.all(symbols.map((symbol) => pricesOf(symbol).then((prices) => prices.older, () => false)))).some(Boolean)) return;
    await idle();
    if (box.wanted !== wanted) return;
    await draw(allPricesOf, "all").catch(console.error); // the newest years are on the screen already
    // The chart counts its bars from the oldest one, so it has to find the start of its range again
    const { chartTool: tool } = box.shadowRoot.lastChild;
    const settle = () => box.wanted === wanted && [tool, tool.big].forEach((one) => one?.layout.range && !one.moved && one.showRange(one.layout.range, false)); // big fills the screen
    settle();
    setTimeout(settle, 500); // the price scale only gives back room that it no longer needs after 0.4 seconds
}

// The list beside the chart on Charts asks for newer prices of what it shows. A stock's come with its change. A market only has its price,
// so its change is counted from the last close that came with the page
addEventListener("offherd-list-wanted", async ({ detail: { symbols, quotes } }) => {
    const found = await pricesNow(symbols).catch(() => ({}));
    const others = symbols.filter((symbol) => !found[symbol] && quotes[symbol]);
    const bars = site.follow ? await Promise.all(others.map((symbol) => newestQuotes(symbol).catch(() => null))) : [];
    const day = (seconds) => new Date(seconds * 1000).toISOString().slice(0, 10);
    const prices = Object.fromEntries(Object.entries(found).map(([symbol, [price, change]]) => [symbol, [price, change]]));
    others.forEach((symbol, at) => {
        const bar = bars[at]?.bar, [price, change, last] = quotes[symbol];
        if (bar && day(bar.time) >= last) prices[symbol] = [bar.close, bar.close / (day(bar.time) === last ? price / (1 + change) : price) - 1, day(bar.time)];
    });
    if (Object.keys(prices).length) dispatchEvent(new CustomEvent("offherd-list-prices", { detail: prices }));
});

const inNewColors = () => all('[data-part="offherd_chart"]').forEach((box) => box.again?.());
// What "BullArrow Pro · Free for Now" says closes at a press elsewhere, or with Escape (blocks.grow_mark)
const closeGrow = (but) => { for (const mark of document.querySelectorAll(".free-now[open]")) if (mark !== but) mark.open = false; };
document.addEventListener("click", ({ target }) => closeGrow(target.closest(".free-now")));
document.addEventListener("keydown", ({ key }) => { if (key === "Escape") closeGrow(); });
document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-look-switch]");
    if (!button) return;
    const { dataset } = document.documentElement;
    dataset.look = isDark() ? "light" : "dark";
    document.cookie = `bullarrow_look=${dataset.look}; path=/; max-age=31536000; samesite=lax`;
    inNewColors();
});

// Runs once the box is near the screen, so that a chart far down the page doesn't hold up what is on the screen
function whenNear(box, run) {
    const watch = new IntersectionObserver((seen) => {
        if (!seen.some((one) => one.isIntersecting)) return;
        watch.disconnect();
        run();
    }, { rootMargin: "1200px" });
    watch.observe(box);
}

const failed = (box) => (error) => {
    console.error(error);
    if (!box.shadowRoot) box.dataset.ready = "", box.textContent = "The chart didn't load. Check your connection and open the page again.";
};

// The lists of prices on the market pages, for page.js
async function startLists(from, pick) {
    const { default: run } = await import(site.code.market_rows);
    for (const part of all('[data-part="offherd_market_rows"]', from)) {
        const box = $(".mb-box", part);
        run({ data: { html: box.innerHTML, chart: box.dataset.chart, under: "under" in box.dataset }, parentElement: part, setTriggerValue: (_, symbol) => pick(symbol, part) });
    }
}

// ---------------------------------------------------------------- Home

const forCountry = (name) => (country === "us" ? name : `${name}-${country}`); // as stored() in country_choice.py
const WATCHLIST = forCountry("watchlist");
const FREE = 5, MOST = 50; // stocks on a watchlist without an account and with one, as in watchlist_view.py
const tickersIn = (list) => (Array.isArray(list) ? list.filter((one) => typeof one === "string") : []);

// What changed in the visitor's own stocks, in place of the invitation to add some. home_page/home.js writes the list
async function showOwnChanges() {
    const block = $(".st-key-block_changes"), kept = saved.read(forCountry("portfolio"), {})?.lots, lots = Array.isArray(kept) ? kept : [], watched = tickersIn(saved.read(WATCHLIST, []));
    if (!lots.length && !watched.length) {
        if (MEMBER) $(".st-key-portfolio_open a", block).href = `${site.base}/portfolio`;
        return;
    }
    const [changes, prices, { worth }] = await Promise.all([load(`${site.base}/changes.json`), lots.length ? pricesNow(lots.map((lot) => lot.ticker)) : null, import(site.homePortfolio)]);
    const own = $(".own", block), button = $(".st-key-portfolio_open a", block), names = ownStocks();
    button.href = `${site.base}/${lots.length ? "portfolio" : "watchlist"}`;
    const told = own && await askOwn(names).catch(() => null);
    if (told) {
        const due = await load(`${site.base}/due.json`).catch(() => ({})), checked = told.more ? names.filter((name) => told.stocks[name]) : names;
        const list = checked.map((name) => ({ t: name, n: due[name]?.[0] ?? changes[name]?.[0] ?? name, s: told.stocks[name]?.s ?? "", e: told.stocks[name]?.e ?? [], off: !told.stocks[name] }));
        if (list.length) {
            own.dataset.own = JSON.stringify({ rows: list, mine: true, more: told.more, ...(prices ? worth(lots, prices, country) : {}) });
            $("p", button).textContent = "See All Changes";
            return;
        }
    }
    if (own) { // the server has no answer now, so the plain list takes its place
        $(".eg", block)?.remove();
        own.replaceWith(Object.assign(document.createElement("div"), { className: "changes" }));
    }
    const rows = [...new Set([...lots.map((lot) => lot.ticker), ...watched])].flatMap((ticker) => (changes[ticker]?.[1] ?? []).map(([day, text]) => [day, ticker, changes[ticker][0], stockLink(ticker), text]));
    rows.sort((one, other) => (one[0] < other[0]) - (one[0] > other[0]));
    $(".changes", block).dataset.changes = JSON.stringify({ rows, ...(prices ? worth(lots, prices, country) : {}) });
    $("p", button).textContent = "My Stocks";
    button.dataset.testid = "stBaseButton-tertiary";
}

// What changed at these companies, asked once an hour at most. My Stocks asks the same way (visitor_tools/my_stocks.js)
async function askOwn(names) {
    const key = [names.join(), new Date().toISOString().slice(0, 13)].join(" "), kept = "offherd:home-changes";
    try { const old = JSON.parse(sessionStorage.getItem(kept)); if (old?.key === key) return old.found; } catch { /* ask */ }
    const answer = await fetch("/ownchanges/ask", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ names }) });
    if (!answer.ok) throw new Error(answer.status);
    const found = await answer.json();
    try { sessionStorage.setItem(kept, JSON.stringify({ key, found })); } catch { /* asked again next time */ }
    return found;
}

// "Does This Apply to Your Stocks?" under a finding, on Home and on Stories. landing_view.applies_html writes the form, and what the
// finding says of each company is in a file of its own: {"14 7": "WMT ..."}, where the numbers fill the gaps in data-says
const FIRST = 3; // of the visitor's stocks
const asked = new WeakSet(); // the forms that have their list
async function showOwn(form) {
    if (asked.has(form)) return;
    asked.add(form);
    const list = $("ul", form), everyone = () => load(form.dataset.of).then((groups) => new Map(Object.entries(groups).flatMap(([figures, tickers]) => tickers.split(" ").map((ticker) => [ticker, figures.split(" ")]))));
    const row = (ticker, figures) => {
        const line = document.createElement("li"), name = document.createElement(figures ? "a" : "b"), said = document.createElement("span");
        if (figures) name.href = stockLink(ticker);
        name.textContent = ticker;
        let at = 0;
        said.textContent = figures ? form.dataset.says.replace(/\{\}/g, () => figures[at++]) : form.dataset.without;
        line.append(name, said);
        return line;
    };
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const field = $("input", form), ticker = field.value.trim().toUpperCase().replace(".", "-");
        if (!ticker) return;
        try {
            const found = await everyone();
            all("li", list).filter((one) => one.firstChild.textContent === ticker).forEach((one) => one.remove());
            list.prepend(row(ticker, found.get(ticker)));
            field.value = "";
        } catch { list.textContent = "This didn’t load. Check your connection and try again."; }
    });
    const own = ownStocks();
    if (!own.length) return;
    const found = await everyone(), theirs = own.filter((ticker) => found.has(ticker));
    list.replaceChildren(...theirs.slice(0, FIRST).map((ticker) => row(ticker, found.get(ticker))));
}
// Only what can be seen: a story that is still closed asks for nothing
const ownStocks = () => {
    const lots = saved.read(forCountry("portfolio"), {})?.lots;
    return [...new Set([...tickersIn((Array.isArray(lots) ? lots : []).map((lot) => lot.ticker)), ...tickersIn(saved.read(WATCHLIST, []))])];
};
const aShare = (value) => `${value < 0 ? "−" : ""}${country === "in" ? "₹" : "$"}${Math.abs(value).toFixed(2)}`;
// A company's logo in front of a name, as writing.picture makes it. One that isn't there leaves nothing behind
const logoOf = (ticker) => Object.assign(new Image(), { className: "logo", alt: "", src: `${site.root}/logos/${ticker.replace(/[^A-Za-z0-9.-]/g, "_")}.webp`, onerror: (event) => event.target.remove() });
// The visitor's own stocks in Just Out and Coming Up on Home. due.json has every company's next results, made once a day by build_due
function lineOf(ticker, link, what, when, text) {
    const line = document.createElement("li"), leads = document.createElement("a"), parts = [["b", what], ["span", when], ["small", text]].filter(([, words]) => words).map(([tag, words]) => Object.assign(document.createElement(tag), { textContent: words }));
    line.dataset.ticker = ticker;
    leads.href = link;
    if (!link.startsWith(site.base || "/")) leads.target = "_blank", leads.rel = "noopener noreferrer";
    leads.append(...parts);
    leads.firstChild.prepend(logoOf(ticker));
    line.append(leads);
    return line;
}
const yours = (line) => { if (!$(".yours", line)) $("b", line).after(Object.assign(document.createElement("em"), { className: "yours", textContent: "Yours" })); };
let justOut = {}; // by ticker, from the last look at the feed
async function showOwnNext() {
    const list = $(".st-key-home_stories .next:not(.came) ul"), own = list ? ownStocks() : [];
    if (!own.length) return;
    const due = await load(`${site.base}/due.json`), ahead = own.filter((ticker) => due[ticker]?.[1] * 1000 > Date.now()).sort((one, other) => due[one][1] - due[other][1]);
    const place = (rows, ticker, make) => {
        const there = all("li", rows).find((line) => line.dataset.ticker === ticker);
        if (!there) rows.append(make());
        yours(there ?? rows.lastElementChild);
    };
    if (ahead.length) place(list, ahead[0], () => lineOf(ahead[0], stockLink(ahead[0]), ...((of) => [`${of[0]} reports its results`, of[2], of[3]])(due[ahead[0]])));
    const came = own.filter((ticker) => justOut[ticker] && /^https:/.test(justOut[ticker][2])).slice(0, FIRST);
    if (!came.length) return;
    let block = $(".st-key-home_stories .next.came");
    if (!block) {
        block = document.createElement("section");
        block.className = "next came";
        block.innerHTML = '<div class="top"><h2>Just Out</h2></div><div class="card"><ul></ul></div>';
        list.parentElement.before(block);
    }
    for (const ticker of came.reverse()) {
        const [actual, expected, link] = justOut[ticker], rows = $("ul", block), there = all("li", rows).find((line) => line.dataset.ticker === ticker);
        const where = expected == null ? "" : aShare(actual) === aShare(expected) ? ", as expected" : Math.abs(actual - expected) > Math.max(Math.abs(expected) / 2, 0.1) ? `. Expected ${aShare(expected)}` : `, ${actual > expected ? "above" : "below"} the ${aShare(expected)} expected`;
        const line = there ?? lineOf(ticker, actual == null ? link : stockLink(ticker), `${due[ticker]?.[0] ?? ticker}’s results`, "", actual == null ? "Out now. Read the report." : `${aShare(actual)} a share${where}.`);
        rows.prepend(line);
        yours(line);
        all("li", rows).slice(3).forEach((one) => { if (!$(".yours", one)) one.remove(); });
    }
}
const showOwnIn = (place) => all("form.mine", place).filter((form) => form.offsetParent).forEach((form) => showOwn(form).catch(console.error));
const toStory = () => { // until December 31, 2026, a link to one story named it after a #. Each has a page now, whose file writing.place() names the same way
    const [, name] = location.hash.match(/^#(20\d\d-\d\d-\d\d-.+)/) ?? [];
    if (name && /\/(stories(\/.*)?)?$/.test(location.pathname.slice(site.base.length) || "/")) location.replace(`${site.base}/stories/story-${decodeURIComponent(name).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/-$/, "")}`);
};
addEventListener("hashchange", toStory);
toStory();
document.addEventListener("submit", (event) => { if (event.target.matches?.("form.mine")) event.preventDefault(); }, true);

// The market and the news, taken out of Home as it is now. An open page then moves on by itself, also from the futures to the day's prices
const SOON = 60_000, LATER = 300_000; // ms between looks, from three hours before the open until the last prices, and at other times
const MOVING = ["home_market", "home_stories", "home_news", "home_map"].map((name) => `.st-key-${name} .now`);
const written = new Map(); // what each of them was before scripts wrote in it
async function freshenToday() {
    const answer = await newest(""), found = answer && new DOMParser().parseFromString(await answer.text(), "text/html");
    for (const part of found ? MOVING : []) {
        const shown = $(part), next = found.querySelector(part);
        if (!shown || !next || Number(next.dataset.made) <= Number(shown.dataset.made)) continue;
        // Somebody who is reading isn't disturbed. The next look comes soon
        if (shown.contains(document.activeElement) || shown.querySelector("details[open]")) continue;
        shown.dataset.made = next.dataset.made;
        if (written.get(part) !== next.innerHTML) shown.innerHTML = next.innerHTML, showOwnIn(shown), showOwnNext().catch(console.error);
        written.set(part, next.innerHTML);
    }
}

// The news reporter looks every minute, day and night, and its list comes by itself. home_today_view.news_html writes the same rows
const FEED = 60_000; // ms between looks
async function freshenNews() {
    const list = $(".st-key-home_news .latest ul"), found = (list || $(".st-key-home_stories .next")) && await newest("live/feed.json").then((answer) => answer?.json());
    if (!found?.items?.length) return;
    if (found.out) justOut = found.out, showOwnNext().catch(console.error);
    if (!list) return; // only what just came out is shown
    // The headline of each subject that matters most, and others only where those are too few, as home_today_view.few picks them
    const routine = (item) => item.kind === "filing" && item.weight < 3;
    const ranked = [...found.items].sort((one, other) => routine(one) - routine(other) || other.weight - one.weight || other.time - one.time);
    const first = ranked.filter((item, at) => !routine(item) && ranked.findIndex((one) => one.label === item.label) === at);
    const items = [...first, ...ranked.filter((item) => !first.includes(item))].slice(0, Number(list.dataset.most)).sort((one, other) => other.time - one.time);
    const links = all("li > a", list).map((link) => link.href), known = new Set(links);
    if (list.contains(document.activeElement) || Math.max(...items.map((item) => item.time)) < Math.max(...all("time", list).map((one) => Number(one.dataset.at)))) return; // the page itself is newer
    const rows = items.map(({ link, title, source, time, kind, tickers, about: company }) => {
        const row = document.createElement("li"), leads = document.createElement("a"), about = document.createElement("p"), when = document.createElement("time");
        Object.assign(leads, { href: link, target: "_blank", rel: "noopener noreferrer", textContent: title });
        const ticker = kind === "headline" ? company : tickers?.[0]; // as news_feed.logo_of
        if (ticker) leads.prepend(logoOf(ticker));
        when.dataset.at = time;
        when.textContent = new Date(time * 1000).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: HOURS[0] }) + (country === "in" ? " IST" : " ET");
        about.append(`${source}, `, when);
        row.append(leads, about);
        if (!known.has(leads.href)) row.className = "came";
        return row;
    }).filter((row) => /^https:/.test(row.firstChild.href));
    if (rows.some((row, at) => row.firstChild.href !== links[at])) list.replaceChildren(...rows);
}

function followToday() {
    let looked = Date.now();
    const look = () => { looked = Date.now(); freshenToday().catch(console.error); };
    setInterval(() => { if (!document.hidden && Date.now() - looked >= (trading(180) ? SOON : LATER) - 1000) look(); }, 20_000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - looked > SOON) look(); });
    const news = () => { if (!document.hidden) freshenNews().catch(console.error); };
    news();
    setInterval(news, FEED);
    // The first visitor in a while can get the page of the evening, while the newer one is on its way to Cloudflare's memory
    if (Date.now() / 1000 - Number($(MOVING[0])?.dataset.made) > 600) setTimeout(look, 4000);
}

function startHome() {
    if (!$(".st-key-landing")) return;
    if (site.follow) followToday();
    showOwnChanges().catch(console.error);
    showOwnNext().catch(console.error);
    if (site.follow) follow(showOwnChanges);
}

// ---------------------------------------------------------------- a stock's page

function startCompany() {
    const nav = $(".co-nav");
    if (!nav) return;
    const ticker = decodeURIComponent(location.pathname.split("/").pop().replace(/\.html$/, "")).toUpperCase();
    const chart = $(".st-key-stock_chart [data-part]");
    if (chart) whenNear(chart, () => drawChart(chart, JSON.parse($("script", chart).textContent)).catch(failed(chart)));

    const freshen = async () => {
        const now = await newestQuotes(ticker), price = $(".co-price");
        if (!now?.price) return;
        if (!(Date.now() - price?.dataset.written < 2 * EVERY)) price ? price.outerHTML = now.price : $(".co-top").insertAdjacentHTML("beforeend", now.price);
        // A figure that the scan data lacks isn't sent, so what the page took from elsewhere stays
        all("[data-now]").forEach((figure) => {
            const newest = now.figures?.[figure.dataset.now];
            if (!newest) return;
            figure.innerHTML = newest;
            if (figure.closest(".ov-side, .ov-strip")) figure.textContent = figure.textContent.replace(/^([$₹]) /, "$1").replace(/ ([BMT%x])$/, "$1"); // the first tab writes $4.90T without gray parts
        });
    };
    if (site.follow) {
        freshen().catch(console.error);
        follow(freshen);
        if ($(".co-news")) newest(`live/news-${shardOf(ticker)}.json`).then((answer) => answer?.json()).then((found) => {
            const list = $(".st-key-block_news .co-news");
            if (list && found?.[ticker]?.includes("co-news")) {
                const next = document.createElement("template");
                next.innerHTML = found[ticker];
                const fresh = $(".co-news", next.content), first = $("ul.ov-news"); // the newest three on the first tab, whose card has the same class
                first?.replaceChildren(...[...fresh.children].slice(0, first.children.length).map((line) => line.cloneNode(true)));
                list.replaceWith(fresh);
            }
        }).catch(console.error);
    }

    // The watchlist stays in this browser
    const watch = $(`[href="#watch"]`);
    const list = () => { const kept = saved.read(WATCHLIST, []); return Array.isArray(kept) ? kept : []; };
    const label = () => {
        const on = list().includes(ticker);
        $("p", watch).textContent = on ? "On Your Watchlist" : "Add to Watchlist";
        $(".icon", watch).textContent = on ? "bookmark_added" : "bookmark_add";
        watch.dataset.testid = on ? "stBaseButton-secondary" : "stBaseButton-primary";
        watch.setAttribute("aria-pressed", on);
    };
    if (watch) {
        watch.setAttribute("role", "button");
        watch.addEventListener("click", (event) => {
            event.preventDefault();
            const now = list(), room = Math.max(MEMBER ? MOST : FREE, now.length);
            if (!now.includes(ticker) && now.length >= room) {
                const box = $(".watch-full") ?? Object.assign(document.createElement("p"), { className: "watch-full" });
                box.setAttribute("role", "status");
                box.innerHTML = MEMBER ? `Your Watchlist is full. It holds ${MOST} stocks.` : `Your Watchlist is full: ${now.length} stocks. <a href="${site.base}/account">A free account</a> holds ${MOST}.`;
                $(".st-key-stock_actions").after(box);
                return;
            }
            $(".watch-full")?.remove();
            if (!now.includes(ticker)) did("watch");
            saved.write(WATCHLIST, now.includes(ticker) ? now.filter((one) => one !== ticker) : [...now, ticker]);
            label();
        });
        label();
    }

    // Numbers that the visitor adds to the key numbers
    const grid = $(".co-keys .adds ul"), more = $("#more-numbers"), boxes = all(".choices input");
    if (grid && more) {
        const usual = grid.children.length, lines = [...more.content.children], most = Number($(".choices").dataset.most);
        const fill = () => {
            const wanted = boxes.filter((box) => box.checked);
            boxes.forEach((box) => { box.disabled = !box.checked && wanted.length >= most; });
            [...grid.children].slice(usual).forEach((line) => line.remove());
            grid.append(...wanted.map((box) => lines[boxes.indexOf(box)].cloneNode(true)));
            grid.parentElement.hidden = !wanted.length;
        };
        const read = saved.read("ratios", []), kept = Array.isArray(read) ? read.map((name) => String(name).toLowerCase()) : []; // older ones have small letters
        boxes.forEach((box) => { box.checked = kept.includes(box.value.toLowerCase()); });
        boxes.forEach((box) => box.addEventListener("change", () => { fill(); saved.write("ratios", boxes.filter((one) => one.checked).map((one) => one.value)); }));
        if (boxes.some((box) => box.checked)) fill();
    }

    // Every company of the industry in the table of peers
    const everyone = $(".st-key-co_all_peers input");
    if (everyone) {
        let few = null, many = null;
        everyone.checked = false; // a browser can remember it from an earlier visit
        everyone.addEventListener("change", async () => {
            few ??= $(".co-peers:not(.co-est)");
            if (!many && everyone.checked) {
                const place = document.createElement("div");
                place.innerHTML = await fetch(`${site.base}/peers/${fileName(ticker)}.html`).then((answer) => (answer.ok ? answer.text() : ""));
                many = place.firstElementChild;
            }
            if (many) (everyone.checked ? few : many).replaceWith(everyone.checked ? many : few);
        });
    }

    $(".st-key-co_bar .button")?.addEventListener("click", (event) => {
        if (!document.referrer.startsWith(location.origin + site.base) || history.length < 2) return;
        event.preventDefault();
        history.back();
    });
}

// ---------------------------------------------------------------- menus, tabs and the bar

// Under a name of the menu that a mouse rests on stands what is new on its page. Home has all of it, and the server keeps that page fresh
let homeAsked = 0, homeNow = null;
const homePage = () => {
    if ($(".st-key-landing")) return document;
    if (Date.now() - homeAsked > SOON) homeAsked = Date.now(), homeNow = newest("").then(async (answer) => answer && new DOMParser().parseFromString(await answer.text(), "text/html"));
    return homeNow;
};
const PEEKS = { // by icon, [[words, figure, its color]]
    monitoring: (home) => all(".st-key-home_market .mk section > a", home).slice(0, 3).map((row) => {
        const move = all("[data-move]", row).at(-1);
        return [$(".n", row).textContent, move?.textContent ?? "", move?.classList.contains("up") ? "up" : move?.classList.contains("down") ? "down" : ""];
    }),
    warning: (home) => all(".risk .card a", home).map((part) => [$("span", part)?.textContent, $("b", part)?.textContent]).filter((row) => row.every(Boolean)),
    auto_stories: (home) => [JSON.parse($(".st-key-home_stories [data-share]", home)?.dataset.share ?? "{}").title].filter(Boolean).map((title) => [title]),
};
const NOTES = { // when that was
    monitoring: (home) => $(".st-key-home_market .mw-fresh", home)?.textContent ?? "",
    warning: () => "A rough guide, not a forecast.",
    auto_stories: (home) => $(".st-key-home_stories .by time", home)?.textContent ?? "",
};
async function peek(hint) {
    const name = $("span", hint)?.textContent, home = name in PEEKS && await homePage(), rows = home ? PEEKS[name](home) : [];
    if (!rows.length) return;
    const list = document.createElement("ul");
    list.append(...rows.map(([words, figure, color]) => {
        const row = document.createElement("li"), name = document.createElement("i"), value = document.createElement("b");
        Object.assign(name, { textContent: words });
        Object.assign(value, { textContent: figure ?? "", className: color ?? "" });
        row.append(name, ...(figure ? [value] : []));
        return row;
    }));
    const note = document.createElement("small");
    note.textContent = NOTES[name](home);
    all("ul, small", hint).forEach((old) => old.remove());
    hint.append(list, note);
}
function startPeeks() {
    document.addEventListener("pointerover", ({ target, pointerType }) => {
        const name = pointerType === "mouse" && target.closest?.(".st-key-main_pages a"), hint = name && $(".hint", name.closest('[data-testid="stVerticalBlock"]'));
        if (hint && !hint.dataset.asked) {
            hint.dataset.asked = 1; // once for each time that the mouse comes to it
            name.addEventListener("pointerleave", () => delete hint.dataset.asked, { once: true });
            peek(hint).catch(console.error);
        }
    });
}

function startMenus() {
    const buttons = () => all('[data-testid="stPopoverButton"]'); // page.js can put new ones in the page
    const set = (button, open) => {
        const box = button.nextElementSibling;
        button.setAttribute("aria-expanded", open);
        box.hidden = !open;
        if (!open || button.closest(".st-key-top_bar")) return;
        box.style.right = ""; // it ends level with its button, which on a phone can push its start off the screen
        const over = 8 - box.getBoundingClientRect().left;
        if (over > 0) box.style.right = `${-over}px`;
    };
    const close = (but) => buttons().forEach((button) => button !== but && set(button, false));
    document.addEventListener("click", ({ target }) => {
        const button = target.closest('[data-testid="stPopoverButton"]');
        if (!button) return;
        close(button);
        const open = button.getAttribute("aria-expanded") !== "true";
        set(button, open);
        document.documentElement.toggleAttribute("data-menu", open && onPhone() && !!button.closest(".st-key-top_bar"));
    });
    document.addEventListener("pointerdown", (event) => event.target.closest(".stPopover") || close());
    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        buttons().find((button) => button.getAttribute("aria-expanded") === "true")?.focus();
        close();
    });
    addEventListener("pageshow", () => close()); // Back can bring a page as it was left, with its menu open
}

/** Admins also find their own pages at the end of Insights. The server names these, and to nobody else. It is asked once, when the menu first opens. */
function startAdminPages() {
    if (!document.cookie.includes("offherd_signed_in=1") || !$(".st-key-insights")) return;
    let asked = false;
    document.addEventListener("click", async ({ target }) => {
        if (asked || !target.closest(':is(.st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"]')) return;
        asked = true;
        const pages = await fetch("/admin/pages").then((answer) => (answer.ok ? answer.json() : [])).catch(() => []);
        if (!pages.length) return;
        const line = document.createElement("div"), last = $(".st-key-full_menu > :last-child");
        line.className = "admins";
        line.append("Only Admins", ...pages.map(({ name, link }) => Object.assign(document.createElement("a"), { href: link, textContent: name })));
        $(".st-key-insights_foot")?.append(line);
        // On a phone they are one more group of its menu
        const phone = last.cloneNode(true), title = $(".menu-group", phone), row = $("a", phone).closest('[data-testid="stElementContainer"]');
        title.textContent = "Only Admins See These";
        title.closest('[data-testid="stVerticalBlock"]').replaceChildren(title.closest('[data-testid="stElementContainer"]'), ...pages.map(({ name, link, icon }) => {
            const made = row.cloneNode(true), to = $("a", made);
            to.href = link;
            to.removeAttribute("aria-current");
            $("p", made).textContent = name;
            $(".icon", made).textContent = icon;
            return made;
        }));
        last.after(phone);
    });
}

/** The circle at the right end of the bar, for whoever is signed in: their page and the way out. */
function startAccountMenu() {
    const link = $(".st-key-account a");
    if (!document.cookie.includes("offherd_signed_in=1")) return sessionStorage.removeItem("offherd-letter");
    if (!link || !account) return;
    const made = (kind, settings, ...inside) => { const one = Object.assign(document.createElement(kind), settings); one.append(...inside); return one; };
    const sign = (name) => made("span", { className: "icon", textContent: name, ariaHidden: "true" });
    const button = made("button", { type: "button", className: "me-button", ariaLabel: "Your account" }), box = made("div", { hidden: true });
    const show = (letter) => button.replaceChildren(letter ? made("b", { textContent: letter }) : sign("person"));
    const out = made("button", { type: "button" }, sign("arrow_back"), "Sign Out");
    button.dataset.testid = "stPopoverButton";
    button.setAttribute("aria-expanded", "false");
    box.dataset.testid = "stPopoverBody";
    box.append(made("div", { className: "me-list" }, made("a", { href: link.href }, sign("person"), "Your Account"), out));
    out.addEventListener("click", async () => {
        out.disabled = true;
        await (await account).leave().catch(console.error); // takes what is safe in the account off this browser
        const answer = await fetch(`${site.root}/sign-out`, { method: "POST" }).catch(() => null);
        sessionStorage.removeItem("offherd-letter");
        location.href = answer?.ok ? (await answer.json()).to : link.href; // the account page says what went wrong
    });
    show(sessionStorage.getItem("offherd-letter"));
    const menu = made("div", { className: "stPopover" }, button, box);
    menu.dataset.testid = "stPopover";
    link.replaceWith(menu);
    if (!sessionStorage.getItem("offherd-letter")) fetch(`${site.root}/account/me`).then((answer) => (answer.ok ? answer.json() : null)).then((me) => {
        const letter = [...(me?.name || me?.email || "").trim()][0]?.toUpperCase();
        if (letter) { sessionStorage.setItem("offherd-letter", letter); show(letter); }
    }).catch(console.error);
}

function startTabs(from = document) {
    for (const box of all('[data-testid="stTabs"]', from)) {
        const tabs = all('[role="tab"]', box), panels = all('[role="tabpanel"]', box);
        const open = (at) => tabs.forEach((tab, i) => {
            tab.setAttribute("aria-selected", i === at);
            tab.tabIndex = i === at ? 0 : -1;
            panels[i].hidden = i !== at;
        });
        tabs.forEach((tab, at) => {
            tab.addEventListener("click", () => { open(at); box.dataset.picked = ""; });
            tab.addEventListener("keydown", (event) => {
                const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
                if (!step) return;
                const next = (at + step + tabs.length) % tabs.length;
                open(next);
                tabs[next].focus();
            });
        });
    }
}

// Tells the styles in look.py when someone is scrolling down, so that a phone can show more of the page
function followScroll() {
    let last = scrollY;
    addEventListener("scroll", () => {
        if (scrollY > 80 && Math.abs(scrollY - last) < 8) return; // a finger is never quite still
        document.documentElement.toggleAttribute("data-scrolled", scrollY > 80 && scrollY > last);
        last = scrollY;
    }, { passive: true });
}

function startCountry() {
    const pick = $(".st-key-country select");
    pick?.addEventListener("change", () => {
        document.cookie = `offherd_country=${pick.value}; path=/; max-age=31536000; samesite=lax`; // Home opens in the country of the last pick
        location.href = pick.value in site.countries ? `${site.countries[pick.value]}/` : `${site.live}/?country=${pick.value}`;
    });
    addEventListener("pageshow", () => { if (pick) pick.value = country; });
}

if (site.follow) import(site.prices).then(({ default: start }) => start({ country, trading, newest, pricesNow, follow, page: window.offherdPage })).catch(console.error);
if (site.follow) follow(() => Promise.all(all('[data-part="offherd_chart"]').filter((box) => box.symbols).map((box) => quoteChart(box.symbols))));
// Back can bring a page as it was before signing in or out, which has other parts
addEventListener("pageshow", (event) => { if (event.persisted && site.lists && document.cookie.includes("offherd_signed_in=1") !== (document.documentElement.dataset.account === "in")) location.reload(); });
startMenus();
if (site.follow) startPeeks();
startAdminPages();
startAccountMenu();
startTabs();
followScroll();
startCountry();
// A page about a visitor's own list waits for the account's, which takes a moment, and is then drawn from it. Any other page doesn't wait
const theirs = window.offherdPage?.personal.some((name) => KEPT.test(name));
let waited = !theirs, elsewhere = false; // whether the page has been drawn, and whether another tab has changed a list since
const first = account?.then((lists) => lists.sync(() => !waited || isFree()).then((done) => { waited && done?.came.length ? again(done) : lists.sayLater(); })).catch(console.error);
const inTime = theirs && first ? Promise.race([first, new Promise((done) => setTimeout(done, 4000))]).then(() => { waited = true; }) : Promise.resolve();
if (account) {
    const look = () => account.then(({ sync }) => sync(isFree)).then((done) => { elsewhere && isFree() ? again({ came: ["list"] }) : again(done); }).catch(console.error);
    addEventListener("storage", ({ key }) => { if (theirs && KEPT.test(key?.replace("offherd:", ""))) elsewhere = true; });
    document.addEventListener("visibilitychange", () => { if (!document.hidden) look(); });
    addEventListener("pageshow", (event) => { if (event.persisted) look(); });
}
if (MEMBER) for (const link of document.querySelectorAll(":is(.st-key-top_bar, .st-key-bottom_bar) a")) if (link.textContent.trim().endsWith("My Stocks")) link.href = `${site.base}/portfolio`;
if (document.cookie.includes("offherd_signed_in=1")) { const label = $(".st-key-account_in_menu a p"); if (label) label.textContent = "Your Account"; }
if (window.offherdPage) Promise.all([import(site.page), inTime]).then(([page]) => { drawn = page; return page.default({ drawChart, load, whenNear, failed, startTabs, startLists, follow, openFound, keepLists, did, pricesNow, pricesOf }); }).catch(console.error);
else {
    startHome();
    startCompany();
}
showOwnIn(document);
// The list of 5,000 names is only needed once somebody turns to the search, or when the browser has nothing else to do
for (const search of [$('.st-key-top_bar [data-part="offherd_search"]'), $('[data-id="home_search"]')].filter(Boolean)) {
    const start = () => startSearch(search).catch(console.error);
    search.addEventListener("focusin", start, { once: true });
    search.addEventListener("pointerenter", start, { once: true });
    addEventListener("load", () => setTimeout(start, 2500), { once: true });
}

// The complete statements start at their newest column, the last one. A table only has a width once it is opened
if ($(".co-table.fs")) {
    const watch = new ResizeObserver((sizes) => sizes.forEach(({ target }) => {
        if (!target.clientWidth) return;
        target.scrollLeft = target.scrollWidth;
        watch.unobserve(target);
        keepDates(target);
    }));
    document.querySelectorAll(".co-table.fs").forEach((table) => watch.observe(table));
    // A copy of the dates stays on top while the page scrolls. It lies over the real ones, which a screen reader reads
    const keepDates = (table) => {
        const box = Object.assign(document.createElement("div"), { className: `fs-dates ${[...table.classList].find((name) => /^fs-(year|quarter|ratio)$/.test(name))}` });
        const head = $("thead", table), copy = table.cloneNode();
        copy.append($("table", table).cloneNode());
        copy.firstChild.append(head.cloneNode(true));
        copy.removeAttribute("tabindex");
        copy.querySelectorAll("a").forEach((link) => { link.tabIndex = -1; });
        box.setAttribute("aria-hidden", "true");
        box.append(copy);
        table.before(box);
        const real = head.querySelectorAll("th"), copies = copy.querySelectorAll("th");
        const follow = () => { box.scrollLeft = table.scrollLeft; };
        const fit = () => {
            if (!table.clientWidth) return;
            copies.forEach((cell, at) => { cell.style.cssText = `width: ${real[at].getBoundingClientRect().width}px; min-width: 0 !important; max-width: none !important; box-sizing: border-box;`; });
            copy.firstChild.style.width = `${$("table", table).getBoundingClientRect().width}px`;
            box.style.marginBottom = `-${box.offsetHeight}px`;
            follow();
        };
        table.addEventListener("scroll", follow, { passive: true });
        new ResizeObserver(fit).observe(table); // also once Yearly or Quarterly brings it back
    };
    document.addEventListener("click", ({ target }) => { if (innerWidth <= 640) target.closest(".fs tbody tr:not(.part) > th")?.parentNode.classList.toggle("open"); });
}

// One table as an Excel file, for who is signed in. tables.js counts them
document.addEventListener("click", async ({ target }) => {
    const button = target.closest?.("button[data-table]");
    if (!button) return;
    const { of, table } = button.dataset;
    const say = (text) => {
        const box = Object.assign(document.createElement("div"), { className: "toast", textContent: text });
        box.setAttribute("role", "status");
        document.querySelectorAll(".toast").forEach((old) => old.remove());
        document.body.append(box);
        setTimeout(() => box.remove(), 8000);
    };
    button.disabled = true;
    try {
        const answer = await fetch(`${button.dataset.from ?? site.base}/tables/${of.replace(/[^A-Za-z0-9.-]/g, "_")}?table=${encodeURIComponent(table)}`, { method: "POST" }); // as file_name() in writing.py
        if (answer.status === 401) return void (location.href = "/account");
        if (answer.status === 429) return say(`You have used your ${(await answer.json()).most} downloads of this month. Tables that you already downloaded still work, and new ones start on the 1st.`);
        if (!answer.ok) throw new Error(`${answer.status}`);
        const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await answer.blob()), download: answer.headers.get("content-disposition").match(/filename="(.+)"/)[1] });
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
        const left = Number(answer.headers.get("x-left"));
        say(`Downloaded. You can download ${left || "no"} more ${left === 1 ? "table" : "tables"} this month.`);
    } catch (error) {
        console.error(error);
        say("That didn't download. Check your connection and try again. It isn't counted twice.");
    } finally {
        button.disabled = false;
    }
});
