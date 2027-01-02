// Risk Monitor as a tool: Overview, Market, Economy, Companies and Your Stocks, each one page. The figures come from risk_tool_view.py.
// Only the sums of a visitor's own stocks are made here, because what somebody owns never leaves the browser. They follow portfolio_engine.sector_amounts() and docs/risk-monitor.md.

const STYLES = "/* risks.css */";
const TABS = [["", "Overview"], ["market", "Market"], ["economy", "Economy"], ["companies", "Companies"], ["yours", "Your Stocks"]];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const COUNTS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
const SP = "S&amp;P 500", MOST_ASKED = 60, ROWS = 14; // companies in one answer of worker.js, holdings before the button
const SINCE = { // what a light that is on says, before its day
    trend: [`The ${SP} fell below its average on`, ""], rough: ["Daily moves have been large since", ""], lenders: ["Companies have paid clearly more to borrow since", ""],
    curve: ["Short loans have cost more than long ones since", ""], late: ["More loans have been paid late since", ""], output: ["Factories have made less than a year before since", ""], jobs: ["Unemployment has been rising since", ""],
};
const COLUMNS = { curve: "Short Loans", late: "Late Loans", output: "Factories", jobs: "Jobs" };
const SECTORS = { "Communication Services": "Media and Telecom", "Consumer Staples": "Food and Household", "Information Technology": "Technology", "Consumer Discretionary": "Consumer Goods" };
const CRASHES = { 2008: "2008 Crisis", 2020: "2020 Pandemic", 2022: "2022 Rate Rise" };
const FUNDS = { VOO: "S&P 500 Fund", SPY: "S&P 500 Fund", IVV: "S&P 500 Fund", GLD: "Gold Fund", BND: "US Bond Fund" };
const LEAST = 0.4, MOST = 2; // times the S&P 500's fall, at the two ends of the gauge of one's own stocks

// ---------------------------------------------------------------- sums and words, which the tests run without a page

const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const count = (number) => COUNTS[number] ?? String(number), capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const monthOf = (day) => `${MONTHS[+day.slice(5, 7) - 1].slice(0, 3)} ${day.slice(0, 4)}`, dayOf = (day, year = true) => `${MONTHS[+day.slice(5, 7) - 1]} ${+day.slice(8)}${year ? `, ${day.slice(0, 4)}` : ""}`;
const whole = (share) => Math.round(share * 100), dollars = (value) => `$${Math.round(value).toLocaleString("en-US")}`;
const lead = (value, rounded) => (rounded === 0 ? "" : value < 0 ? "−" : "+"), fell = (change) => `${lead(change, whole(Math.abs(change)))}${whole(Math.abs(change))}%`;
const listed = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`);
const sum = (values) => values.reduce((total, value) => total + value, 0);

/** The month so many months after another, "2026-11" and 2 to "2027-01". */
function monthAfter(month, more) {
    const at = +month.slice(0, 4) * 12 + +month.slice(5, 7) - 1 + more;
    return `${Math.floor(at / 12)}-${String(at % 12 + 1).padStart(2, "0")}`;
}

/** How long it took from one day to another. */
function between(from, to) {
    const months = Math.round((Date.parse(to) - Date.parse(from)) / 2629800000);
    return months < 24 ? `${months} month${months === 1 ? "" : "s"}` : `${(months / 12).toFixed(1)} years`;
}

/** What an occasion of a light was: hit, under way, just over, too early, false or open. troubles are the falls or recessions as [first month, last month]. */
function kindOf([month, bad, any], troubles) {
    if (bad === null) return "open";
    if (bad) return "hit";
    if (troubles.some(([from, to]) => month >= from && month <= to)) return "under";
    if (troubles.some(([, to]) => month > to && month <= monthAfter(to, 2))) return "over";
    return any ? "early" : "false";
}

/** Where the needle of one's own stocks stands for its fall against the S&P 500's. As place_of() in risk_dials.py. */
function placeOf(ratio, lower, higher) {
    const step = (value, low, high) => Math.min(Math.max(Math.log(Math.max(value, 1e-9) / low) / Math.log(high / low), 0), 1);
    const found = ratio <= lower ? step(ratio, LEAST, lower) / 3 : ratio >= higher ? (2 + step(ratio, higher, MOST)) / 3 : (1 + step(ratio, lower, higher)) / 3;
    return Math.min(Math.max(found, 0.04), 0.96);
}

/** How closely the daily changes of two lists of closes went together, or null with fewer than 60 days of both. */
function together(one, other) {
    const long = Math.min(one.length, other.length), a = one.slice(-long), b = other.slice(-long), pairs = [];
    for (let at = 1; at < long; at += 1) if (a[at - 1] && a[at] && b[at - 1] && b[at]) pairs.push([a[at] / a[at - 1] - 1, b[at] / b[at - 1] - 1]);
    if (pairs.length < 60) return null;
    const middle = (which) => sum(pairs.map((pair) => pair[which])) / pairs.length, x = middle(0), y = middle(1);
    return sum(pairs.map((pair) => (pair[0] - x) * (pair[1] - y))) / Math.sqrt(sum(pairs.map((pair) => (pair[0] - x) ** 2)) * sum(pairs.map((pair) => (pair[1] - y) ** 2)));
}

/** The pairs that moved together most, as closest_pairs() in risk_tool.py. closes is {ticker: closes}. */
function closest(closes, most = 6) {
    const names = Object.keys(closes), found = [];
    names.forEach((one, at) => names.slice(at + 1).forEach((other) => { const close = together(closes[one], closes[other]); if (close !== null && !Number.isNaN(close)) found.push([one, other, Number(close.toFixed(2))]); }));
    return found.sort((a, b) => b[2] - a[2]).slice(0, most);
}

/** The lots of the portfolio that is open, as openLots() in fast_site/home_portfolio.js. */
function openLots(kept) {
    const lots = Array.isArray(kept?.lots) ? kept.lots : [], books = kept?.names?.length ?? 1, at = kept?.open;
    if (at === "all" && books > 1) return lots;
    const open = Number.isInteger(at) && at >= 0 && at < books ? at : 0;
    return lots.filter((lot) => (lot.in ?? 0) === open);
}

/** What holdings have in common and what they would have lost. own is {lots: [[ticker, shares, {price, name, kind} or nothing]], prices, stocks, funds}, crashes {name: [first day, last day, the S&P 500's change]}. */
function measure(own, crashes, warned) {
    const held = new Map();
    for (const [ticker, shares, described] of own.lots) {
        const price = described?.price ?? own.prices[ticker], key = described ? `${ticker} ${described.name}` : ticker;
        if (!(price * shares > 0)) continue;
        const one = held.get(key) ?? { ticker, value: 0, described, name: described?.name ?? FUNDS[ticker] ?? own.stocks[ticker]?.[0] ?? own.funds[ticker]?.[0].replace(/ \(.*\)$/, "") ?? ticker, stock: !described && ticker in own.stocks };
        one.value += price * shares;
        held.set(key, one);
    }
    const all = [...held.values()], total = sum(all.map((one) => one.value)), sectors = {};
    if (!total) return null;
    for (const one of all) {
        const inside = one.described ? {} : one.stock ? { [own.stocks[one.ticker][1] ?? ""]: 1 } : own.funds[one.ticker]?.[1] ?? {};
        for (const [name, share] of Object.entries(inside)) if (name) sectors[name] = (sectors[name] ?? 0) + one.value * share;
    }
    const sector = Object.entries(sectors).sort((a, b) => b[1] - a[1])[0], companies = all.filter((one) => one.stock).sort((a, b) => b.value - a.value);
    const counted = all.filter((one) => !one.described || one.described.kind === "Cash"), worth = sum(counted.map((one) => one.value));
    const crash = Object.fromEntries(Object.entries(crashes).map(([name, [, , market]], at) => {
        const rows = counted.map((one) => {
            const known = one.described ? 0 : (own.stocks[one.ticker] ?? own.funds[one.ticker])?.[2][at] ?? null;
            return { ...one, change: known ?? market, guessed: known === null, lost: one.value * (known ?? market) };
        }).sort((a, b) => a.lost - b.lost);
        return [name, { rows, change: worth ? sum(rows.map((row) => row.lost)) / worth : null }];
    }));
    const market = sum(Object.values(crashes).map(([, , change]) => change));
    return { total, worth, count: all.length, sector: sector ? [sector[0], sector[1] / total] : null, largest: companies[0] ? [companies[0], companies[0].value / total] : null, companies, warned: companies.filter((one) => warned.has(one.ticker)), crash, out: all.filter((one) => !counted.includes(one)), ratio: worth ? sum(Object.values(crash).map(({ change }) => change)) / market : null };
}

/** The title over the years of warned companies: [year, companies, warned]. */
function yearsTitle(years) {
    const shares = years.map(([, all, warned]) => whole(warned / all)), now = shares[shares.length - 1], most = Math.max(...shares), top = years[shares.indexOf(most)][0], last = years[years.length - 2]?.[0];
    if (now === most) return `The Most in ${capital(count(years.length))} Years`;
    if (now / most >= 0.4 && now / most <= 0.6) return `Half as Many as in ${top}`;
    const before = shares[shares.length - 2];
    return now < before ? `Fewer Than in ${last}` : now > before ? `More Than in ${last}` : `As Many as in ${last}`;
}

// ---------------------------------------------------------------- the page

export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".risktool")) return;
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "risktool";
    root.innerHTML = `<style>${STYLES}</style><header class="top"><h1>Risk Monitor</h1><nav class="tabs" aria-label="Parts of Risk Monitor">${TABS.map(([key, name]) => `<button data-tab="${key}">${name}</button>`).join("")}</nav></header><main><p class="empty">Loading the warning signs …</p></main>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.risktool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.risktool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.risktool) :is(#page, #page :has(.risktool)) > :not(:has(.risktool), [data-part], .risktool) {display: none;} .block-container:has(.risktool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => read(data.file).then((figures) => tool(data, figures, host, root)).catch((error) => {
        console.error(error);
        root.querySelector("main").innerHTML = '<p class="empty">The figures didn’t load. Check your connection. <button class="bt">Try Again</button></p>';
        root.querySelector("main button").onclick = begin;
    });
    begin();
}

const read = (file, as = "json") => fetch(file).then((answer) => { if (!answer.ok) throw new Error(`${file}: ${answer.status}`); return answer[as](); });

function tool(data, D, host, root) {
    const $ = (what) => root.querySelector(what), phone = () => innerWidth <= 760;
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const PARTS = { market: D.market, economy: D.economy }, WARNED = new Set(D.own), companyUsual = sum(D.years.map(([, all, warned]) => warned / all)) / D.years.length;
    const TROUBLES = { market: D.falls.map(([high, low]) => [high.slice(0, 7), low.slice(0, 7)]), economy: D.recessions };
    const LIGHT = Object.fromEntries(Object.entries(PARTS).flatMap(([part, { lights, others }]) => [...lights, ...others].map((light) => [light.key, { ...light, part }])));
    const named = (key) => safe(LIGHT[key].name), sectorName = (name) => safe(SECTORS[name] ?? name), zone = (share, usual) => (share >= usual * D.higher ? 2 : share <= usual * D.lower ? 0 : 1);
    const TELL = ["Lower Than Usual", "About as Usual", "Higher Than Usual"], BARS = ["var(--g)", "var(--mid)", "var(--r)"];

    // ---------------------------------------------------------------- what is on the screen, which the address holds as well
    const fresh = () => ({ part: "", sign: null, pick: null, all: {}, warning: D.odds[0]?.[0] });
    const S = { ...fresh(), crash: "2008", sector: D.sectors[0]?.[0], health: "above200" };
    function address() {
        const asked = new URLSearchParams();
        if (S.part) asked.set("part", S.part);
        if (S.sign && S.sign !== first(S.part)) asked.set("sign", S.sign);
        return `${location.pathname}${asked.size ? `?${asked}` : ""}`;
    }
    function readAddress() {
        const asked = new URLSearchParams(location.search), part = (asked.get("part") ?? "").toLowerCase(), sign = asked.get("sign");
        Object.assign(S, fresh(), { part: TABS.some(([key]) => key === part) ? part : "" });
        if (S.part in PARTS) S.sign = LIGHT[sign]?.part === S.part ? sign : first(S.part);
    }
    const first = (part) => (PARTS[part] ? (PARTS[part].lights.find((light) => light.on) ?? PARTS[part].lights[0]).key : null);
    const change = (more) => { Object.assign(S, more); history.replaceState({ ...history.state, risks: true }, "", address()); draw(); };
    const step = (more) => { // a step that Back undoes
        history.replaceState({ ...history.state, risks: true, at: scrollY }, "");
        Object.assign(S, fresh(), more);
        if (S.part in PARTS) S.sign ??= first(S.part);
        history.pushState({ ...history.state, at: 0 }, "", address());
        draw(0);
    };

    // ---------------------------------------------------------------- a visitor's own stocks
    let known = null, mine = { ...D.example, example: true };
    const names = () => (known ??= read(data.known).catch((error) => { known = null; throw error; }));
    async function readOwn() {
        let lots = [];
        try { lots = openLots(JSON.parse(localStorage.getItem("offherd:portfolio"))).filter((lot) => lot?.ticker && lot.shares > 0); } catch { /* a browser that keeps nothing */ }
        if (!lots.length) return;
        mine = null;
        try {
            const all = await names(), stocks = [...new Set(lots.filter((lot) => !("price" in lot) && lot.ticker in all.stocks).map((lot) => lot.ticker))], file = (ticker) => ticker.replace(/[^A-Za-z0-9.-]/g, "_"), found = {};
            for (let at = 0; at < stocks.length; at += MOST_ASKED) Object.assign(found, await read(`/closes-of?names=${encodeURIComponent(stocks.slice(at, at + MOST_ASKED).map(file).join(","))}`));
            const closes = Object.fromEntries(stocks.filter((ticker) => found[file(ticker)]?.prices).map((ticker) => [ticker, found[file(ticker)].prices.slice(2)]));
            const prices = { ...all.last, ...Object.fromEntries(Object.entries(closes).map(([ticker, values]) => [ticker, values.findLast((value) => value > 0)])) };
            mine = { lots: lots.map((lot) => [lot.ticker, lot.shares, "price" in lot ? lot : undefined]), prices, stocks: all.stocks, funds: all.funds, pairs: closest(closes) };
        } catch (error) {
            console.error(error);
            mine = { failed: true };
        }
        if (host.isConnected && ["", "yours"].includes(S.part)) draw();
    }
    const own = () => (mine && !mine.failed ? measure(mine, D.crashes, WARNED) : null), example = () => Boolean(mine?.example);

    // ---------------------------------------------------------------- pieces
    const pressed = (is) => `aria-pressed="${Boolean(is)}" class="${is ? "on" : ""}"`;
    const logo = (ticker) => `<i class="lg"><img src="/logos/${encodeURIComponent(ticker.replace(/[^A-Za-z0-9.-]/g, "_"))}.webp" alt="" loading="lazy"></i>`;
    const company = (ticker, name) => `<span class="nm">${logo(ticker)}<a href="/stock/${encodeURIComponent(ticker)}">${safe(name)}</a></span>`;
    const arc = (from, to) => { const at = (part) => `${(100 - 80 * Math.cos(Math.PI * part)).toFixed(1)} ${(100 - 80 * Math.sin(Math.PI * part)).toFixed(1)}`; return `M${at(from)}A80 80 0 0 1 ${at(to)}`; };
    const needle = (place, seen) => `<g transform="rotate(${(place * 180 - 90).toFixed(1)} 100 100)" opacity="${seen}" fill="var(--ink)"><path d="M96.5 100L99.2 36h1.6L103.5 100z"/></g>`;
    const gauge = (place, before = null) => `<svg viewBox="8 8 184 104" aria-hidden="true">${["var(--G)", "var(--gray)", "var(--R)"].map((color, at) => `<path d="${arc(at / 3 + (at ? 0.012 : 0), (at + 1) / 3 - (at < 2 ? 0.012 : 0))}" fill="none" stroke="${color}" stroke-width="20" opacity="${place !== null && at === Math.min(2, Math.floor(place * 3 + 1e-9)) ? 1 : 0.25}"/>`).join("")}${before === null ? "" : needle(before, 0.28)}${place === null ? "" : needle(place, 1)}<circle cx="100" cy="100" r="8" fill="var(--ink)"/></svg>`;
    const fold = (lines) => `<details class="c fo"><summary>How It Was Counted</summary><ul>${lines.filter(Boolean).map((line) => `<li>${line}</li>`).join("")}</ul></details>`;
    const color = (light) => (light.on ? "var(--R)" : light.near ? "var(--A)" : "var(--G)"), state = (light) => `<b class="${light.on ? "Rr" : ""}">${light.on ? "On" : light.near ? "Close" : "Off"}</b>`;
    const meter = (light) => (light.way === null ? "" : `<span class="mt" aria-hidden="true"><i style="width: ${Math.min(Math.max(light.way * D.trip * 100, 2), 100).toFixed(1)}%; --c: ${color(light)}"></i><s></s></span>`);
    const dot = (light) => `<i class="dot" style="--c: ${color(light)}"></i>`, lit = (part) => `${part.on || "None"} of ${part.lights.length} Warning Lights ${part.on > 1 ? "Are" : "Is"} On`;
    const key = (rows) => `<div class="key">${rows.map(([style, text]) => `<span><i style="${style}"></i>${text}</span>`).join("")}</div>`;
    const many = (part) => TROUBLES[part].filter(([from]) => from >= String(PARTS[part].first)).length;
    const share = (part, number) => { const by = PARTS[part].by; return by[Math.min(number, Math.max(...Object.keys(by).map(Number)))]; };
    const PAST = "Describes the past. Not a forecast and not advice.";

    // ---------------------------------------------------------------- Overview
    function overview() {
        const raised = Object.entries(PARTS).filter(([, part]) => zone(part.share, part.usual) === 2).map(([name]) => name), worst = Object.entries(PARTS).filter(([, part]) => part.share >= 0.5).map(([name]) => name);
        const yearly = D.years[D.years.length - 1], now = yearly && yearly[2] / yearly[1];
        if (yearly && zone(now, companyUsual) === 2) raised.push("company");
        const title = raised.length ? `${capital(listed(raised))} Risk Is Higher Than Usual` : "No Risk Is Higher Than Usual", moved = (part) => (part.before === null ? 0 : Math.sign(part.share - part.before.share));
        const turned = Object.entries(PARTS).filter(([, part]) => moved(part)), what = { market: "big fall", economy: "recession" };
        const week = turned.length === 1 ? `${raised[0] === turned[0][0] && raised.length === 1 ? "It" : capital(turned[0][0])} ${moved(turned[0][1]) > 0 ? "rose" : "fell"} this week. ` : turned.length ? "Market and economy changed this week. " : "";
        const usually = worst.length ? `After most times like this, a ${listed(worst.map((name) => what[name]))} came within a year.` : raised.some((name) => name in what) ? `Still, most times like this no ${listed(raised.filter((name) => name in what).map((name) => what[name])).replace(" and ", " or ")} came within a year.` : "After most times like this, no big fall or recession came within a year.";
        const tile = (name, head, place, before, told, text, foot) => `<button data-tab="${name}"><span class="n">${head} ›</span>${gauge(place, before)}<b>${told}</b><p>${text}</p><span class="w">${foot}</span></button>`;
        const foot = (part) => (part.before === null ? `<b>${part.on} of ${part.lights.length}</b> lights on` : moved(part) ? `<span class="tag ${moved(part) > 0 ? "r" : ""}">${moved(part) > 0 ? "Up" : "Down"}</span> Pale needle: last week` : "<b>No change</b> this week");
        const wide = (name, head, text) => { const part = PARTS[name]; return tile(name, head, part.place, moved(part) ? part.before.place : null, TELL[zone(part.share, part.usual)], `${text} came within a year ${whole(part.share)} times in 100. Usually ${whole(part.usual)}.`, foot(part)); };
        const week0 = `<b>${D.week[0]}</b> warned this week, ${D.week[1]} the week before`;
        return `<div><h2 class="say">${title}</h2><p>${week}${usually}</p></div><div class="c four">${wide("market", "Market", "A 20% fall")}${wide("economy", "Economy", "A recession")}
            ${yearly ? tile("companies", "Companies", D.company, null, TELL[zone(now, companyUsual)], `${whole(now)} in 100 were warned by their exchange or lenders in ${yearly[0]}. Usually ${whole(companyUsual)}.`, week0) : tile("companies", "Companies", null, null, "Not Counted Yet", "", week0)}${ownTile(tile)}</div>
            ${signs()}${years()}<div class="c cant"><h3>Not Measured Here</h3><span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/></svg>Wars</span><span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 21h16M5 9h14M12 3L4 9M12 3l8 6M7 9v9M12 9v9M17 9v9"/></svg>Politics</span><span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2L5 14h6l-1 8 9-12h-6z"/></svg>Sudden shocks</span></div>
            ${fold([`Market and economy: months with as many lights on as today, against all months since ${PARTS.market.first} and ${PARTS.economy.first}. Companies: the newest year against the average since ${D.years[0]?.[0]}.`, "Higher means at least a quarter more often than usual, lower at least a fifth less often.", `Your Stocks: the average fall in 2008, 2020 and 2022 against the ${SP}.`, `Only ${count(many("market"))} big falls since ${PARTS.market.first} and ${count(many("economy"))} recessions since ${PARTS.economy.first}, so this is a rough guide.`])}
            <p class="end">Closes to ${dayOf(D.day)}${D.before ? `, compared with ${dayOf(D.before, D.before.slice(0, 4) !== D.day.slice(0, 4))}` : ""}. ${PAST}</p>`;
    }
    function ownTile(tile) {
        if (mine === null || mine.failed) return tile("yours", "Your Stocks", null, null, mine ? "Didn’t Load" : "Adding Up …", mine ? "Press to try again." : "", "Your portfolio");
        const found = own(), last = Object.keys(D.crashes).pop();
        if (!found || found.ratio === null) return tile("yours", "Your Stocks", null, null, "Not Known", "We have no past prices for what you own.", "Your portfolio");
        const at = found.crash[last].change, told = ["Falls Less", `Like the ${SP}`, "Falls More"][found.ratio <= D.lower ? 0 : found.ratio >= D.higher ? 2 : 1];
        return tile("yours", "Your Stocks", placeOf(found.ratio, D.lower, D.higher), null, told, `In ${last} ${example() ? "this portfolio" : "your stocks"} would have ${at < 0 ? "lost" : "gained"} ${whole(Math.abs(at))}%. The ${SP} lost ${whole(-D.crashes[last][2])}%.`, example() ? '<span class="tag ex">Example</span> Add your own' : "From your portfolio");
    }
    function signs() {
        const row = (light) => `<button class="sg" data-go="${LIGHT[light.key].part}|${light.key}">${dot(light)}<span>${safe(light.name)}</span>${state(light)}${meter(light)}</button>`, sorted = (part) => [...part.lights].sort((a, b) => b.on - a.on || b.way - a.way);
        const line = (part, ticker, name, text) => `<button class="sg co" data-tab="${part}"><span class="nm">${logo(ticker)}<span>${safe(name)}</span></span><small>${text}</small></button>`, found = own();
        const top = found?.sector, market = top && D.example.funds[D.benchmark]?.[1][top[0]];
        const stocks = !found ? `<p class="m">${mine?.failed ? "Your stocks didn’t load." : "Adding up your stocks …"}</p>` : `${found.warned.length ? line("yours", found.warned[0].ticker, found.warned[0].name, found.warned.length > 1 ? `Reported a Warning, and ${found.warned.length - 1} More` : "Reported a Warning") : found.companies.length ? '<button class="sg co" data-tab="yours"><span class="nm"><span>No Warning Reported</span></span><small class="flat">In the Past Four Months</small></button>' : ""}${found.largest ? line("yours", found.largest[0].ticker, found.largest[0].name, `Largest, ${whole(found.largest[1])}% of the Money`) : ""}${top ? `<button class="sg co" data-tab="yours"><span class="nm"><span>${whole(top[1])}% in ${sectorName(top[0])}</span></span>${market === undefined ? "" : `<small class="flat">The ${SP} Has ${whole(market)}%</small>`}</button>` : ""}`;
        const on = (part) => `<small>${part.on} of ${part.lights.length} on</small>`, round = (color) => `background: var(--${color}); border-radius: 50%`;
        return `<div class="c"><div class="hd"><div><h2>Warning Signs Now</h2><p>A light turns on when its bar passes the line. Press one for its past.</p></div>${key([[round("R"), "On"], [round("A"), "Close"], [round("G"), "Off"]])}</div><div class="s3"><div><h3>Market ${on(PARTS.market)}</h3>${sorted(PARTS.market).map(row).join("")}</div><div><h3>Economy ${on(PARTS.economy)}</h3>${sorted(PARTS.economy).map(row).join("")}</div>
            <div><h3>Companies <small>${D.week[0]} warned this week</small></h3>${D.largest.map(([ticker, name, sign]) => line("companies", ticker, name, safe(D.signs[sign]))).join("") || '<p class="m">None this week.</p>'}</div><div><h3>Your Stocks ${example() ? '<span class="tag ex">Example</span>' : ""}</h3>${stocks}</div></div></div>`;
    }
    function years() {
        const start = +D.day.slice(0, 4) - 9, months = Array.from({ length: 120 }, (_, at) => monthAfter(`${start}-01`, at)), place = (month) => (+month.slice(0, 4) - start) * 12 + +month.slice(5, 7) - 1;
        const bar = (key, label, height, zoned) => `<button data-bar="${key}" ${pressed(S.pick === key)} aria-label="${label}" style="--h: ${(height * 100).toFixed(1)}%; --c: ${BARS[zoned]}"><i></i></button>`, blank = "<span></span>";
        const monthly = (name) => { const part = PARTS[name], lights = new Map(D.hist[name]), most = Math.max(...Object.values(part.by)) * 1.1; return months.map((month) => (lights.has(month) ? bar(`${name}|${month}`, monthOf(month), share(name, lights.get(month)) / most, zone(share(name, lights.get(month)), part.usual)) : blank)).join(""); };
        const band = (name, label) => TROUBLES[name].map(([from, to], at) => [Math.max(0, place(from)), Math.min(119, place(to)), at]).filter(([from, to]) => to >= from && to >= 0).map(([from, to, at]) => `<span class="bd" style="left: ${(from / 1.2).toFixed(2)}%; width: ${((to - from + 1) / 1.2).toFixed(2)}%"><span>${label(at)}</span></span>`).join("");
        const each = new Map(D.years.map(([year, all, warned]) => [year, warned / all])), most = Math.max(...each.values()) * 1.1, ten = Array.from({ length: 10 }, (_, at) => start + at);
        let told = "Press any bar.";
        if (S.pick) {
            const [name, when] = S.pick.split("|");
            if (name === "companies") told = `<b>${when}:</b> ${whole(each.get(+when))} in 100 companies were warned.`;
            else { const lights = new Map(D.hist[name]).get(when); told = `<b>${monthOf(when)}:</b> ${lights ? `${lights} warning light${lights > 1 ? "s" : ""}` : "no warning light"} on. After months like that, ${name === "market" ? "a big fall" : "a recession"} came within a year ${whole(share(name, lights))} times in 100.`; }
        }
        return `<div class="c"><div class="hd"><div><h2>Ten Years of Risk</h2><p>A higher bar means trouble followed more often. Grey bands show when it came.</p></div>${key([["background: var(--r)", "Higher than usual"], ["background: var(--g)", "Lower"], ["background: var(--mid)", "About as usual"]])}</div>
            <div class="ty"><div class="lb"><b>Market</b><small>Each month</small></div><div class="ro">${band("market", (at) => `Fell ${whole(-D.falls[at][2])}%`)}${monthly("market")}</div><div class="gap"></div><div class="lb"><b>Economy</b><small>Each month</small></div><div class="ro">${band("economy", () => "Recession")}${monthly("economy")}</div><div class="gap"></div>
            <div class="lb"><b>Companies</b><small>Each year</small></div><div class="ro yearly">${ten.map((year) => (each.has(year) ? bar(`companies|${year}`, String(year), each.get(year) / most, zone(each.get(year), companyUsual)) : blank)).join("")}</div><div class="yr">${ten.map((year) => `<span>${year}</span>`).join("")}</div></div><p class="tell" aria-live="polite">${told}</p></div>`;
    }

    // ---------------------------------------------------------------- Market and Economy
    function lights(part) {
        const { lights: clear, others } = PARTS[part];
        return `<div class="c"><div class="li">${clear.map((light) => `<button data-sign="${light.key}" ${pressed(S.sign === light.key)}><span class="t">${dot(light)}<span>${safe(light.name)}</span>${state(light)}</span>${meter(light)}<small>${light.text}</small></button>`).join("")}</div>${others.length ? `<div class="fail">Tested, no clear sign:${others.map((light) => `<button data-sign="${light.key}" ${pressed(S.sign === light.key)}>${safe(light.name)} (${light.on ? "now on" : "off"})</button>`).join("")}</div>` : ""}</div>`;
    }
    function past(part) {
        const light = LIGHT[S.sign], economy = part === "economy", what = economy ? "recession" : "big fall", all = light.times, kind = (one) => kindOf(one, TROUBLES[part]), done = all.filter((one) => one[1] !== null);
        const hits = done.filter((one) => one[1]).length, wrong = done.filter((one) => ["under", "over", "early"].includes(kind(one))).length, at = all[S.pick] ? +S.pick : Math.max(0, all.findLastIndex((one) => one[1] !== null)), one = all[at];
        if (!one) return "";
        const told = { open: "A year hasn’t passed yet.", hit: economy ? "A recession came within a year." : "It fell another 20% within a year.", under: `Too late. A ${what} was under way${economy ? "" : ", and no further 20% came within a year"}.`, over: `Too late. A ${what} had just ended.`, early: `Too early. A ${what} came after more than a year.`, false: `No ${what} came.` }[kind(one)];
        const later = economy || one[3] === null ? "" : ` A year later the ${SP} was ${whole(Math.abs(one[3]))}% ${one[3] >= 0 ? "higher" : "lower"}.`;
        const tint = (each) => ({ open: "var(--mid)", hit: "var(--R)", false: "var(--mid2)" })[kind(each)] ?? "var(--r)", tone = (each) => ({ hit: "r", under: "q", over: "q", early: "q" })[kind(each)] ?? "";
        const bar = (each) => { const long = Math.max(1, Math.min(Math.abs(each[3] ?? 0) * 80, 50)).toFixed(1); return each[3] === null ? "top: 48%; height: 4%" : each[3] >= 0 ? `bottom: 50%; height: ${long}%` : `top: 50%; height: ${long}%`; };
        const picture = economy ? `<div class="tl">${all.map((each, which) => `<button data-time="${which}" aria-pressed="${which === at}" class="${tone(each)} ${which === at ? "on" : ""}"><b>${each[0].slice(0, 4)}</b><small>${monthOf(each[0]).slice(0, 3)}</small></button>`).join("")}</div>`
            : `<h3>The ${SP} One Year Later</h3><p class="m up">A red bar can point up: it fell 20%, then recovered.</p><div class="ep">${[40, 20, 0, -20, -40].map((value) => `<u class="${value ? "" : "z"}" style="top: ${50 - value * 0.8}%"><span>${value > 0 ? "+" : value ? "−" : ""}${Math.abs(value)}%</span></u>`).join("")}${all.map((each, which) => `<button data-time="${which}" ${pressed(which === at)} aria-label="${monthOf(each[0])}"><i style="--c: ${tint(each)}; ${bar(each)}"></i></button>`).join("")}</div><div class="xs"><span>${all[0][0].slice(0, 4)}</span>${all.length > 2 ? `<span>${all[Math.floor(all.length / 2)][0].slice(0, 4)}</span>` : ""}<span>${all[all.length - 1][0].slice(0, 4)}</span></div>`;
        return `<div class="c" id="past"><div class="hd"><div><h2>Every Time It Came On</h2><p>${named(S.sign)}${light.clear ? "" : ". No clear sign: trouble did not follow clearly more often in both halves of its record"}.</p></div>${key([["background: var(--R)", `${economy ? "Recession" : "Fell 20% more"} within a year`], [`background: var(--${economy ? "r2" : "r"})`, "Too early or too late"], [`background: var(--${economy ? "l2" : "mid2"})`, "False alarm"], ...(all.some((each) => each[1] === null) ? [["background: var(--mid); height: 5px; vertical-align: 3px", "Not known yet"]] : [])])}</div>
            <div class="sc"><div><div class="big">${hits}<small>of ${done.length} times ${economy ? "a recession followed" : `the ${SP} fell another 20%`} within a year</small></div><dl>${wrong ? `<div><dt>Too early or too late</dt><dd>${wrong}</dd></div>` : ""}<div><dt>False alarms</dt><dd>${done.length - hits - wrong}</dd></div>${economy ? "" : `<div><dt>${SP} higher a year later</dt><dd>${done.filter((each) => each[3] > 0).length} of ${done.length}</dd></div>`}</dl></div><div>${picture}<p class="tell" aria-live="polite"><b>${monthOf(one[0])}:</b> ${told}${later}</p></div></div></div>`;
    }
    const counted = (part) => { const light = LIGHT[S.sign], what = part === "market" ? "big fall" : "recession"; return [`Counted by month, a ${what} followed within a year in ${whole(light.after)} of 100 months with this light on, and in ${whole(light.without)} of 100 with it off. That is another count than the one above, since one occasion can last many months.`, `Too late: a ${what} was already under way or had just ended. Too early: it came after more than a year.`]; };
    const head = (part) => { const its = PARTS[part], newest = its.lights.filter((light) => light.on).sort((a, b) => (a.since < b.since ? 1 : -1))[0]; return `<div><h2 class="say">${lit(its)}</h2><p>${newest ? `${SINCE[newest.key]?.[0] ?? `${safe(newest.name)} since`} ${dayOf(newest.since, newest.since.slice(0, 4) !== D.day.slice(0, 4))}.` : `That was so in ${its.months} months since ${its.first}. A ${part === "market" ? "big fall" : "recession"} followed within a year ${whole(its.share)} times in 100.`}</p></div>`; };
    function market() {
        const falls = D.falls.toReversed(), known4 = falls.filter((fall) => fall[4] !== null), missed = known4.filter((fall) => !fall[4]).map((fall) => fall[0].slice(0, 4)).sort(), all = S.all.falls;
        const rows = falls.map(([high, , deep, back, intime], at) => `<div class="rw fa ${at > 4 && !all ? "more" : ""}"><b>${high.slice(0, 4)}</b><span class="lo"><i class="b" style="--c: var(--r); --w: ${(-deep * 130).toFixed(1)}%"></i><b>${whole(-deep)}%</b></span><span>${back ? between(high, back) : "Not yet"}</span><span class="cn">${intime === null ? "Not known" : intime ? "<b>Yes</b>" : '<b class="Rr">No</b>'}</span></div>`).join("");
        return `${head("market")}${lights("market")}${past("market")}<div class="c"><div class="hd"><div><h2>A Light Came On in Time in ${known4.length - missed.length} of ${known4.length} Big Falls</h2><p>In time: before the ${SP} was down 20%.${missed.length ? ` In ${listed(missed)} none did.` : ""}</p></div></div><div class="rw fa hr"><span>Year</span><span>How far it fell</span><span>Back at its high</span><span class="cn">Light in time</span></div>${rows}${all || falls.length < 6 ? "" : `<button class="bt ph" data-all="falls">Show All ${falls.length}</button>`}</div>${health()}
            ${fold([...counted("market"), `A big fall: the ${SP} closed at least 20% lower at some point in the next 12 months.`, "Each light is read on the last trading day of a month, since 1962. Companies’ borrowing costs start in 1985.", "A light counts only if trouble came at least 1.5 times as often with it on, in both halves of its record.", `Since ${PARTS.market.first} there were only ${count(many("market"))} big falls, so this is a rough guide.`])}<p class="end">${D.source.market} Without dividends. ${PAST}</p>`;
    }
    function health() {
        const B = D.breadth, last = B.days.length - 1, CHOICES = [["above200", "200-Day"], ["above50", "50-Day"], ["above20", "20-Day"], ["highs", "Highs and Lows"], ["up4", "4% Moves"], ["industries", "Industries"]], right = phone() ? 860 : 940;
        const line = (values, color, most) => `<polyline fill="none" stroke="${color}" stroke-width="2" vector-effect="non-scaling-stroke" points="${values.map((value, at) => `${(at / last * right).toFixed(1)},${(250 - value / most * 236).toFixed(1)}`).join(" ")}"/>`;
        const marks = [0, 1, 2, 3, 4].map((at) => { const day = B.days[Math.round(at / 4 * last)]; return `<span>${monthOf(day).slice(0, at === 4 ? 8 : 3)}</span>`; }).join("");
        const chart = (lines, most, write) => `<div class="ln"><svg viewBox="0 0 1000 250" preserveAspectRatio="none" aria-hidden="true">${[14, 132, 249].map((y) => `<path d="M0 ${y}H${right}" stroke="var(--l)" vector-effect="non-scaling-stroke"/>`).join("")}${lines}</svg>${[0, 0.5, 1].map((part) => `<span class="y" style="top: ${(250 - part * 236) / 2.5}%">${write(part * most)}</span>`).join("")}</div><div class="xs" style="margin-left: 0; padding-right: ${phone() ? 14 : 6}%">${marks}</div>`;
        let picture;
        if (S.health === "industries") {
            const deepest = Math.min(-0.01, D.industries[0][1]);
            picture = `<h3 class="in">${safe(D.industries[0][0])} Is Furthest Below Its High</h3>${D.industries.map(([name, value]) => `<div class="rw sb"><span>${safe(name)}</span><i class="b" style="--c: var(--r); --w: ${(value / deepest * 100).toFixed(1)}%"></i><span class="v">${whole(-value)}% below</span></div>`).join("")}`;
        } else if (["highs", "up4"].includes(S.health)) {
            const [up, down, good, bad] = S.health === "highs" ? [B.highs, B.lows, "New yearly highs", "New yearly lows"] : [B.up4, B.down4, "Up 4% or more", "Down 4% or more"], most = Math.ceil(Math.max(...up, ...down, 1) / 100) * 100, small = (text) => text.charAt(0).toLowerCase() + text.slice(1);
            picture = `<div class="hd"><h3>${S.health === "highs" ? `${up[last]} ${small(good)}, ${down[last]} ${small(bad)}` : `${up[last]} stocks ${small(good)}, ${down[last]} ${small(bad)}`}</h3>${key([["background: var(--G)", good], ["background: var(--R)", bad]])}</div>${chart(line(up, "var(--G)", most) + line(down, "var(--R)", most), most, (value) => Math.round(value))}`;
        } else {
            const values = B[S.health];
            picture = `<div class="hd"><h3>${whole(values[last])}% of Stocks Are Above Their ${S.health.slice(5)}-Day Average</h3><p>${whole(values[Math.max(0, last - 21)])}% a month ago</p></div>${chart(line(values, "var(--ink)", 1), 1, (value) => `${whole(value)}%`)}`;
        }
        return `<div class="c" id="health"><div class="hd"><h2>Market Health Today</h2><div class="pl">${CHOICES.map(([name, text]) => `<button data-health="${name}" ${pressed(S.health === name)}>${text}</button>`).join("")}</div></div>${picture}<p class="tell m">${S.health === "industries" ? "Against the highest close of the past year." : `The ${B.stocks.toLocaleString("en-US")} most-traded US stocks. Companies that failed or were bought are missing.`} Not part of the gauge: we haven’t tested it against big falls.</p></div>`;
    }
    function economy() {
        const keys = PARTS.economy.lights.map((light) => light.key), rows = D.before_recessions, curve = keys.indexOf("curve"), warned = rows.filter((row) => row[2][curve]).length;
        const ring = (is) => `<i class="dot ring" role="img" aria-label="${is ? "On" : "Off"}" style="${is ? "--c: var(--ink2)" : "background: none; border: 2px solid var(--e)"}"></i>`;
        return `${head("economy")}${lights("economy")}${past("economy")}<div class="c"><div class="hd"><div><h2>Which Lights Came On Before Each Recession</h2><p>In the year before.${curve < 0 ? "" : ` Short loans came on before ${warned === rows.length ? `all ${count(warned)}` : `${count(warned)} of ${count(rows.length)}`}, and also when none came.`}</p></div>${key([["background: var(--ink2); border-radius: 50%", "On"], ["border: 2px solid var(--e); border-radius: 50%", "Off"]])}</div>
            <div class="rw hr rc"><span>Recession</span>${keys.map((name) => `<span class="cn">${COLUMNS[name] ?? named(name)}</span>`).join("")}</div>${rows.map(([month, long, were]) => `<div class="rw rc"><span><b>${monthOf(month)}</b><br><small>${long} months</small></span>${were.map((is) => `<span class="cn">${is === null ? "<small>No data</small>" : ring(is)}</span>`).join("")}</div>`).join("")}</div>
            ${fold(["Recessions as dated by the National Bureau of Economic Research, which names them only months later. Late loans start in 1986.", ...counted("economy"), "Short loans were first tested as a market light. They fell just short of our rule there, and we moved them here after seeing that.", "A recession within a year: at least one of the next 12 months was in one, also if it had already begun.", "Today’s corrected figures are used. What was first published can differ.", `Only ${count(many("economy"))} recessions since ${PARTS.economy.first}, so this is a rough guide.`])}<p class="end">${D.source.economy} ${PAST}</p>`;
    }

    // ---------------------------------------------------------------- Companies
    function companies() {
        const Y = D.years.slice(-10), most = Math.max(...Y.map(([, all, warned]) => warned / all)), newest = Y[Y.length - 1]?.[0], time = D.months === 12 ? "12 Months" : `${capital(count(D.months))} Months`, shown = S.all.warned ? D.warned : D.warned.slice(0, 6);
        const row = ([ticker, name, sign, day, value, url]) => `<div class="rw wl">${company(ticker, name)}<span class="k2">${safe(D.signs[sign])}</span><a class="d2" href="${safe(url)}" target="_blank" rel="noopener">${MONTHS[+day.slice(5, 7) - 1].slice(0, 3)} ${+day.slice(8)}</a><span class="v">${safe(value)}</span></div>`;
        const [top, , ] = D.sectors, chosen = D.sectors.find(([name]) => name === S.sector) ?? top, inside = D.warned.filter((one) => one[6] === chosen?.[0]), each = ([, warned, all]) => warned / all;
        const sectors = top ? `<div class="two"><div class="c"><h2 class="in">${sectorName(top[0])} Has the Most Warnings</h2>${D.sectors.map((one) => `<button class="rw sb ${one === chosen ? "on" : ""}" aria-pressed="${one === chosen}" data-sector="${safe(one[0])}"><span>${sectorName(one[0])}</span><i class="b" style="--c: var(--${one === chosen ? "R" : "r"}); --w: ${(each(one) / (each(top) || 1) * 100).toFixed(1)}%"></i><span class="v">${(each(one) * 100).toFixed(one[1] && each(one) < 0.095 ? 1 : 0)} in 100</span></button>`).join("")}</div><div class="c" id="inside"><h2 class="in">${sectorName(chosen[0])}: ${chosen[1]} of ${chosen[2]}</h2>${inside.slice(0, 9).map((one) => `<div class="rw pair">${company(one[0], one[1])}<span class="v">${safe(one[4])}</span></div>`).join("") || "<p>None was warned.</p>"}${inside.length > 9 ? `<p class="m more2">and ${inside.length - 9} more</p>` : ""}</div></div>` : "";
        const word = D.signs[D.odds[0]?.[0]], now = D.odds.find(([sign]) => sign === S.warning) ?? D.odds[0], called = (sign) => (sign === "none" ? "No Warning" : safe(D.signs[sign]));
        const odds = now ? `<div class="c"><div class="hd"><div><h2>${now && D.odds[0][0] === "debt" ? "Broken Debt Terms Were the Worst Sign" : `The Worst Sign: ${safe(word)}`}</h2><p>How many went bankrupt within two years.</p></div></div>${D.odds.map(([sign, , , rate]) => `<button class="rw od ${sign === now[0] ? "on" : ""}" aria-pressed="${sign === now[0]}" data-warning="${sign}"><span>${called(sign)}</span><span class="tr"><i class="b" style="--c: var(--${sign === "none" ? "G" : sign === now[0] ? "R" : "r"}); --w: ${Math.max(rate / D.odds[0][3] * 85, 0.6).toFixed(1)}%"></i></span><span class="v">${rate < 0.0095 ? "Under 1" : whole(rate)} in 100</span></button>`).join("")}<p class="tell" aria-live="polite"><b>${called(now[0])}:</b> ${now[2].toLocaleString("en-US")} of ${now[1].toLocaleString("en-US")} cases ended in bankruptcy.${now[3] < 0.5 ? " Most companies came through." : ""}</p></div>` : "";
        const fears = D.fears ? `<div class="c cant apart"><div><h3>${D.fears[1].toLocaleString("en-US")} Companies Now Mention ${safe(D.fears[0])} in Their Risks</h3><small>${D.fears[2].toLocaleString("en-US")} a year before, of ${D.fears[3].toLocaleString("en-US")}</small></div><a class="bt" href="${D.fears[4]}">See Company Fears</a></div>` : "";
        return `<div><h2 class="say">${D.warned.length} Companies Were Warned in ${time}</h2><p>By their exchange or their lenders.${D.rate ? ` About ${whole(D.rate)} in 100 such companies went bankrupt within two years.` : ""}</p></div>
            <form class="c find"><div class="ask"><input placeholder="Is your stock on the list? AAPL" aria-label="Ticker or company" autocomplete="off" autocapitalize="characters" spellcheck="false" enterkeyhint="search"><div class="ideas" hidden></div></div><button class="bt k">Check</button><div class="ans" role="status"></div></form>
            <div class="two">${Y.length ? `<div class="c"><h2>${yearsTitle(Y)}</h2><p class="m yh">Warned, of 100 companies.</p><div class="yb">${Y.map(([year, all, warned]) => `<div class="${year === newest ? "now" : ""}"><b>${whole(warned / all)}</b><i style="--h: ${(warned / all / most * 76).toFixed(1)}%; --c: ${["var(--g)", "var(--mid2)", "var(--r)"][zone(warned / all, companyUsual)]}"></i><span>’${String(year).slice(2)}</span></div>`).join("")}</div>${key([["background: var(--r)", "Higher"], ["background: var(--mid2)", "About as usual"], ["background: var(--g)", "Lower"]])}</div>` : ""}
            <div class="c"><h2 class="in">The Largest Ones</h2><div class="rw wl hr"><span>Company</span><span>Warning</span><span>Filing</span><span class="v">Value</span></div>${shown.map(row).join("")}${S.all.warned || D.warned.length < 7 ? "" : `<button class="bt below" data-all="warned">Show All ${D.warned.length}</button>`}</div></div>${sectors}${odds}${fears}
            <p class="end">SEC filings. Too small for its exchange: the share price or the company’s value is too low for its stock market. Companies with at least $50 million of assets. The years also count those that have left the stock market since. By industry counts only companies on this site. What followed covers cases from 2017 to 2024. A warning doesn’t prove why a company failed. ${PAST}</p>`;
    }
    let asked = 0;
    async function answer(ticker, text = "") {
        const turn = ++asked, slot = $(".ans"), say = (inside) => { if (turn === asked && slot.isConnected) slot.innerHTML = inside; };
        $(".ideas").hidden = true;
        say('<p class="m">Looking …</p>');
        try {
            const { stocks } = await names(), wanted = text.trim(), found = ticker ?? (wanted.toUpperCase() in stocks ? wanted.toUpperCase() : ideas(stocks, wanted)[0]?.[0]);
            if (!found) return say(`<p><b>${safe(wanted)}:</b> not checked. We only check US companies with at least $50 million of assets.</p>`);
            let inside = data.answers ? (await read(data.answers))[found] : null;
            if (inside === 1) inside = await read(`/risk/${found.replace(/[^A-Za-z0-9.-]/g, "_")}.html`, "text");
            const one = D.warned.find(([its]) => its === found);
            say(inside ? `${data.styles ?? ""}${inside}` : one ? `<p><b class="Rr">${safe(one[1])}: warned.</b> ${safe(D.signs[one[2]])}, ${dayOf(one[3])}.</p>` : `<p><b>${safe(stocks[found][0])}:</b> no warning from its exchange or lenders. That doesn’t mean it is safe.</p>`);
        } catch (error) {
            console.error(error);
            say("<p>The answer didn’t load. Check your connection and press Check again.</p>");
        }
    }
    const ideas = (stocks, text) => {
        const wanted = text.trim().toUpperCase();
        if (!wanted) return [];
        const rank = ([ticker, [name]]) => (ticker === wanted ? 0 : name.toUpperCase().startsWith(wanted) ? (wanted.length > 2 ? 1 : 3) : ticker.startsWith(wanted) ? 2 : wanted.length > 2 && name.toUpperCase().includes(` ${wanted}`) ? 4 : 9);
        return Object.entries(stocks).map((one) => [one[0], one[1][0], rank(one)]).filter((one) => one[2] < 9).sort((a, b) => a[2] - b[2] || a[0].length - b[0].length).slice(0, 6);
    };
    async function suggest(text) {
        const { stocks } = await names(), box = $(".ideas");
        if (!box || $(".ask input").value !== text) return;
        const found = ideas(stocks, text);
        box.innerHTML = found.map(([ticker, name]) => `<button type="button" data-idea="${safe(ticker)}">${logo(ticker)}<b>${safe(ticker)}</b><span>${safe(name)}</span></button>`).join("");
        box.hidden = !found.length;
    }

    // ---------------------------------------------------------------- Your Stocks
    function yours() {
        const title = `The Risk in What You Own${example() ? ' <span class="tag ex">Example, Not Your Stocks</span>' : ""}`, found = own();
        if (!found) return `<div><h2 class="say">${title}</h2><p>${mine === null ? "Adding up your stocks …" : mine.failed ? "Your stocks didn’t load. Check your connection." : "We have no prices for what you own."}</p>${mine?.failed ? '<p class="below"><button class="bt" data-again>Try Again</button></p>' : ""}</div>`;
        const market = found.sector && D.example.funds[D.benchmark]?.[1][found.sector[0]], facts = [];
        if (found.sector) facts.push(`<small>${sectorName(found.sector[0])}</small><b>${whole(found.sector[1])}%</b>${market === undefined ? "" : `The ${SP} has ${whole(market)}%.`}`);
        if (found.largest) facts.push(`<small>Largest company</small><b>${whole(found.largest[1])}%</b>is ${safe(found.largest[0].name)}.`);
        if (found.companies.length) facts.push(`<small>Reported a warning</small><b>${found.warned.length} of ${found.companies.length}</b>${found.warned.length ? `${listed(found.warned.slice(0, 3).map((one) => safe(one.name)))}${found.warned.length > 3 ? ` and ${found.warned.length - 3} more` : ""}, in` : "In"} the past four months.`);
        const link = example() ? '<a href="/portfolio">Add Your Stocks</a>' : '<a href="/portfolio">See the Full Check on Portfolio</a>';
        return `<div><h2 class="say">${title}</h2><p>${found.count} holding${found.count === 1 ? "" : "s"} worth ${dollars(found.total)}. ${link}</p></div>${facts.length ? `<div class="c"><div class="three">${facts.map((fact) => `<div>${fact}</div>`).join("")}</div></div>` : ""}${found.worth ? again(found) : ""}${pairs()}
            ${fold([`Today’s holdings, with the price change each had from the ${SP}’s high to its low in that crash. Dividends are left out.`, `The gauge on Overview compares your average fall in the three crashes with the ${SP}’s. A quarter more is Falls More, a fifth less is Falls Less.`, "The next crash will hit other companies. Nvidia, Apple and others were different businesses then.", example() ? "" : "What you own stays in your browser."])}<p class="end">Past prices on today’s holdings, closes to ${dayOf(D.day)}. ${PAST}</p>`;
    }
    function again(found) {
        const [from, to, market] = D.crashes[S.crash], { rows, change: mineFell } = found.crash[S.crash], fall = D.falls.find(([high]) => high === from), most = Math.max(...rows.map((row) => Math.abs(row.lost)), 1), shown = S.all.rows ? rows : rows.slice(0, ROWS), guessed = [...new Set(rows.filter((row) => row.guessed).map((row) => safe(row.name)))];
        const biggest = Math.max(...Object.values(D.crashes).map(([, , one]) => -one), ...Object.values(found.crash).map(({ change: one }) => Math.abs(one))), wide = (one) => `${(Math.abs(one) / biggest * 97).toFixed(1)}%`;
        return `<div class="c"><div class="hd"><h2>If ${S.crash} Happened Again</h2></div><div class="sc if"><div><div class="chg"><s>${dollars(found.worth)} →</s><b class="${mineFell > 0 ? "up" : ""}">${dollars(found.worth * (1 + mineFell))}</b></div><p>${dayOf(from)} to ${dayOf(to)}</p><div class="cr">${Object.entries(D.crashes).map(([name, [, , one]]) => `<button data-crash="${name}" ${pressed(name === S.crash)}><strong>${CRASHES[name] ?? name}</strong><span class="vs"><span>${example() ? "Example" : "You"}</span><i style="--c: var(--${found.crash[name].change > 0 ? "g" : name === S.crash ? "R" : "r"}); --w: ${wide(found.crash[name].change)}"></i><b>${fell(found.crash[name].change)}</b><span>${SP}</span><i style="--c: var(--mid2); --w: ${wide(one)}"></i><b>${fell(one)}</b></span></button>`).join("")}</div>${fall?.[3] ? `<dl><div><dt>${SP} back at its high after</dt><dd>${between(from, fall[3])}</dd></div></dl>` : ""}</div>
            <div><div class="rw hb hr"><span>Holding</span><span>Dollars lost</span><span class="v">Change</span><span class="v">Dollars</span></div>${shown.map((row) => `<div class="rw hb">${row.described ? `<span class="nm"><span>${safe(row.name)}</span></span>` : row.stock ? company(row.ticker, `${row.name}${row.guessed ? " *" : ""}`) : `<span class="nm">${logo(row.ticker)}<span>${safe(row.name)}${row.guessed ? " *" : ""}</span></span>`}<i class="b" style="--c: var(--${row.lost < 0 ? "r" : "g"}); --w: ${(Math.abs(row.lost) / most * 100).toFixed(1)}%"></i><span class="v ${row.change > 0 ? "G" : ""}">${fell(row.change)}</span><span class="v">${lead(row.lost, Math.round(Math.abs(row.lost)))}${dollars(Math.abs(row.lost))}</span></div>`).join("")}${shown.length < rows.length ? `<button class="bt below" data-all="rows">Show All ${rows.length}</button>` : ""}</div></div>
            ${guessed.length ? `<p class="tell m">* ${listed(guessed.slice(0, 4))}${guessed.length > 4 ? ` and ${guessed.length - 4} more` : ""}: no price from then, so the ${SP}’s own fall is used.</p>` : ""}${found.out.length ? `<p class="tell m">Left out, because we have no past prices: ${listed(found.out.slice(0, 4).map((one) => safe(one.name)))}${found.out.length > 4 ? ` and ${found.out.length - 4} more` : ""}.</p>` : ""}</div>`;
    }
    function pairs() {
        const close = mine.pairs.filter((pair) => pair[2] > D.limit).length, name = (ticker) => safe(mine.stocks[ticker]?.[0] ?? ticker);
        if (!mine.pairs.length) return "";
        return `<div class="c"><div class="hd"><div><h2>${close ? `${close === mine.pairs.length && close > 1 ? "Many" : capital(count(close))} Pair${close > 1 ? "s Move" : " Moves"} Closely Together` : "No Two Move Closely Together"}</h2><p>The closest pairs of stocks in the past year. 0 is unrelated, 1 always together.</p></div></div>${mine.pairs.map(([one, other, value]) => `<div class="rw od"><span class="nm">${logo(one)}${logo(other)}<span>${name(one)} and ${name(other)}</span></span><span class="tr"><i class="b" style="--c: ${value > D.limit ? "var(--R)" : "var(--gray)"}; --w: ${Math.max(0, value * 100).toFixed(0)}%"></i></span><span class="v">${value.toFixed(2).replace("-", "−")}</span></div>`).join("")}<p class="tell">In a crash, most stocks fall together even if they didn’t before.</p></div>`;
    }

    // ---------------------------------------------------------------- drawing and pressing
    function draw(to = null) {
        const before = scrollY, focused = root.activeElement, same = focused && [...focused.attributes].find(({ name }) => name.startsWith("data-")), find = same && `${focused.localName}[${same.name}="${CSS.escape(same.value)}"]`;
        for (const tab of root.querySelectorAll("nav button")) { if (tab.dataset.tab === S.part) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current"); }
        const typed = to === null && S.part === "companies" ? [$(".ask input")?.value, $(".ans")?.innerHTML] : [];
        $("main").innerHTML = { "": overview, market, economy, companies, yours }[S.part]();
        if (typed[0]) { $(".ask input").value = typed[0]; $(".ans").innerHTML = typed[1]; }
        if (to !== null) scrollTo(0, to); else { scrollTo(0, before); if (find) $(find)?.focus({ preventScroll: true }); }
    }
    const press = {
        tab: (part) => { if (mine?.failed && part === "yours") readOwn(); if (part !== S.part) step({ part }); else scrollTo(0, 0); }, go: (where) => { const [part, sign] = where.split("|"); step({ part, sign }); }, bar: (pick) => change({ pick }), time: (pick) => change({ pick }), sign: (sign) => change({ sign, pick: null }),
        all: (name) => change({ all: { ...S.all, [name]: true } }), health: (health) => change({ health }), warning: (warning) => change({ warning }), crash: (crash) => change({ crash }), again: () => { readOwn(); draw(); }, idea: (ticker) => { $(".ask input").value = ticker; answer(ticker); },
        sector: (sector) => { change({ sector }); if (phone()) $("#inside").scrollIntoView({ block: "nearest", behavior: "smooth" }); },
    };
    on(root, "error", ({ target }) => { // a company without a logo shows its ticker
        const its = target.closest?.("i.lg");
        if (its) its.textContent = decodeURIComponent(target.src.split("/").pop().replace(".webp", "")).slice(0, 4);
    }, true);
    on(root, "click", ({ target }) => { const part = target.closest("button"); if (!target.closest(".ask") && $(".ideas")) $(".ideas").hidden = true; for (const [name, run] of Object.entries(press)) if (part && name in part.dataset) return run(part.dataset[name]); });
    on(root, "input", ({ target }) => { if (target.closest(".ask")) suggest(target.value).catch(console.error); });
    on(root, "focusin", ({ target }) => { if (target.closest(".ask")) names().catch(() => {}); });
    on(root, "submit", (event) => { event.preventDefault(); const text = $(".ask input").value; if (text.trim()) answer(null, text); });
    on(root, "keydown", ({ key: name }) => { if (name === "Escape" && $(".ideas")) $(".ideas").hidden = true; });
    on(window, "popstate", ({ state: kept }) => { if (!kept?.risks) return; readAddress(); draw(kept.at ?? 0); });
    let narrow = phone();
    on(window, "resize", () => { if (phone() !== narrow) { narrow = phone(); draw(); } });
    readAddress();
    history.replaceState({ ...history.state, risks: true }, ""); // the address stays as it came until something is pressed
    readOwn();
    draw();
    if (S.part === "market" && new URLSearchParams(location.search).get("show") === "health") $("#health").scrollIntoView(); // from Markets and the search, where it was a page until January 2027
}
