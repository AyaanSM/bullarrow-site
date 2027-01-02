// Unusual Options as a tool: the largest contracts of a day, what one of them needs, what it would be worth at any price and date, and how earlier ones are doing.
// The figures come from option_tool.py. The sums here are those of option_greeks.py, and tests/test_option_tool.py holds both together.

const STYLES = "/* trades.css */";
const TABS = [["overview", "Overview"], ["contracts", "Contracts"], ["stocks", "Stocks"], ["open-and-ended", "Open and Ended", "Open, Ended"]];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEK = 7, NINE = 9, CALL = "C";
const TIMES = [[0, 2, "Up to 2 days"], [3, 9, "3 to 9 days"], [10, 45, "10 to 45 days"], [46, 180, "46 to 180 days"], [181, Infinity, "Longer"]];
const STEPS = [4, 3, 2, 1]; // the most points for trades against open contracts, money, time left and distance
const FEWEST = 5; // contracts for the two cards that sum some up

// ---------------------------------------------------------------- sums and words, which the tests run without a page

const time = (day) => Date.parse(`${day}T12:00Z`), between = (from, to) => Math.round((time(to) - time(from)) / 864e5);
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]).replaceAll("'", "’");
const dated = (day, year = true) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8))}${year ? `, ${day.slice(0, 4)}` : ""}`;
const monthOf = (day) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${day.slice(0, 4)}`;
const whole = (value) => Math.round(value).toLocaleString("en-US");
const exact = (value) => `$${Math.abs(value) >= 1000 ? whole(value) : Number.isInteger(value) ? value : value.toFixed(2)}`;
const near = (value) => `$${value >= 200 ? whole(value) : Number.isInteger(value) ? value : value.toFixed(2)}`;
const money = (value) => (value >= 999_500_000 ? `$${(value / 1e9).toFixed(1)}B` : value >= 999_500 ? `$${(value / 1e6).toFixed(1)}M` : `$${Math.round(value / 1e3)}K`);
const signed = (value, digits = 0) => { const text = (Math.abs(value) * 100).toFixed(digits); return Number(text) === 0 ? "0%" : `${value > 0 ? "+" : "−"}${Number(text).toLocaleString("en-US", { maximumFractionDigits: digits })}%`; };
const fine = (value) => signed(value, Math.abs(value) < 0.0995 ? 1 : 0);
const owner = (name) => `${safe(name)}${name.endsWith("s") ? "’" : "’s"}`;
const kindOf = (one) => (one.calls ? "Call" : "Put"), named = (one) => `${exact(one.strike)} ${kindOf(one)}`;
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

/** The part of a bell curve below x. */
function below(x) {
    const t = 1 / (1 + 0.2316419 * Math.abs(x)), part = 0.3989422804 * Math.exp((-x * x) / 2) * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
    return x > 0 ? 1 - part : part;
}

/** What one contract is worth a share, by the Black-Scholes formula with the share's dividends. At its end that is what the share makes it worth. */
function worth(one, share, years, swing) {
    const side = one.calls ? 1 : -1;
    if (years <= 1e-9) return Math.max(0, side * (share - one.strike));
    const root = swing * Math.sqrt(years), first = (Math.log(share / one.strike) + (one.rate - one.payout + (swing * swing) / 2) * years) / root;
    return side * (share * Math.exp(-one.payout * years) * below(side * first) - one.strike * Math.exp(-one.rate * years) * below(side * (first - root)));
}

/** How the price moves with the share, with each day and with a point more of implied volatility. */
function moves(one) {
    const years = one.days / 365, step = one.share * 0.001, now = (share, left, swing) => worth(one, share, left, swing);
    return {
        delta: (now(one.share + step, years, one.swing) - now(one.share - step, years, one.swing)) / (2 * step), theta: now(one.share, years - 1 / 365, one.swing) - now(one.share, years, one.swing),
        vega: now(one.share, years, one.swing + 0.005) - now(one.share, years, one.swing - 0.005) };
}

/** The chance, going by the contract's own price, that the share ends where a buyer has the money back. */
function chance(one) {
    if (!one.swing) return null;
    const years = one.days / 365, far = (Math.log(one.share / one.even) + (one.rate - one.payout - (one.swing * one.swing) / 2) * years) / (one.swing * Math.sqrt(years));
    return below(one.calls ? far : -far);
}

/** One contract with everything the page works out of it. */
function read(row, fields, shares, day) {
    const one = Object.fromEntries(fields.map((field, at) => [field, row[at]])), about = shares[one.ticker], calls = one.kind === CALL, even = calls ? one.strike + one.price : Math.max(one.strike - one.price, 0);
    const link = one.linked && Object.fromEntries(["kind", "strike", "volume", "price", "open", "days", "before", "others"].map((field, at) => [field, one.linked[at]]));
    return { ...one, calls, even, name: about.n, fund: about.f, page: about.k, usual: about.h, results: about.r, chart: about.c, link, id: [one.ticker, one.kind, one.strike, one.ends].join("-"), money: one.volume * one.price * 100, days: between(day, one.ends), move: even / one.share - 1 };
}

/** What a pair of contracts can have been, the ways that fit the numbers. Each has legs: bought is 1 and sold is -1. Nothing if the two last prices can't fit together. */
function ways(one) {
    const other = { ...one.link, calls: one.link.kind === CALL }, sure = other.open !== null && other.open >= other.volume, size = Math.min(one.volume, other.volume) * 100, until = dated(one.ends, false), name = safe(one.name);
    const pay = (value) => exact(Math.round(Math.abs(value) * 100)), all = (value) => money(Math.abs(value) * size), legs = (own, its) => [[own, one.calls, one.strike, one.price], [its, other.calls, other.strike, other.price]];
    const both = one.price + other.price, found = [];
    if (one.calls === other.calls) {
        const [low, high] = [one.strike, other.strike].sort((a, b) => a - b), gap = one.price - other.price, dear = gap > 0, width = high - low, kinds = one.calls ? "calls" : "puts", up = one.calls;
        if (Math.abs(gap) < 0.01 || Math.abs(gap) >= width || (up ? dear !== one.strike < other.strike : dear !== one.strike > other.strike)) return [];
        if (sure) found.push({ title: "Moved an Old Trade", sum: all(gap), what: dear ? "added" : "taken out", legs: [legs(1, 0)[0]], text: `<b>An old trade, moved to a ${one.strike < other.strike ? "lower" : "higher"} price.</b> About ${whole(Number(other.open.toPrecision(2)))} ${kinds} at ${exact(other.strike)} existed before. Their owner could have sold them and bought the ${exact(one.strike)} ones: ${all(one.price)} for these, ${all(other.price)} for the old ones.` });
        const debit = { sum: all(gap), what: "paid", legs: dear ? legs(1, -1) : legs(-1, 1), text: `<b>A bet on a limited ${up ? "rise" : "fall"}.</b> Each pair cost about ${pay(gap)}. It can gain at most ${pay(width - Math.abs(gap))}, if ${name} ends ${up ? `above ${exact(high)}` : `below ${exact(low)}`} on ${until}. ${up ? `Below ${exact(low)}` : `Above ${exact(high)}`} all of it is lost.` };
        const credit = { sum: all(gap), what: "received", legs: dear ? legs(-1, 1) : legs(1, -1), text: `<b>A bet against a ${up ? "rise" : "fall"}.</b> Each pair brought in about ${pay(gap)}, kept if ${name} ends ${up ? `below ${exact(low)}` : `above ${exact(high)}`}. ${up ? `Above ${exact(high)}` : `Below ${exact(low)}`} it loses ${pay(width - Math.abs(gap))}.` };
        for (const way of [debit, credit]) found.push({ ...way, title: way.legs[0][0] > 0 ? `Bought ${exact(one.strike)}, Sold ${exact(other.strike)}` : `Sold ${exact(one.strike)}, Bought ${exact(other.strike)}` });
        found.push({ title: "Bought Both", sum: all(both), what: "paid", legs: legs(1, 1), text: `<b>A large bet on a strong ${up ? "rise" : "fall"}.</b> ${up ? `Above ${exact(high)}` : `Below ${exact(low)}`} both gain. ${up ? `Below ${exact(low)}` : `Above ${exact(high)}`} all of it is lost. The data can’t rule it out.` });
        return found;
    }
    const call = one.calls ? one : other, put = one.calls ? other : one, gap = call.price - put.price;
    if (put.strike > call.strike) return [];
    const own = one.calls ? 1 : -1, flat = Math.abs(gap) < 0.005, same = put.strike === call.strike, ends = same ? `ends at ${exact(call.strike)}` : `ends between ${exact(put.strike)} and ${exact(call.strike)}`;
    found.push({ title: "Bought Both", sum: all(both), what: "paid", legs: legs(1, 1), text: `<b>A bet on a big move, either way.</b> Each pair cost about ${pay(both)}. It gains if ${name} ends above ${near(call.strike + both)} or below ${near(Math.max(put.strike - both, 0))} on ${until}. All of it is lost if the share ${ends}.` });
    found.push({ title: "Sold Both", sum: all(both), what: "received", legs: legs(-1, -1), text: `<b>A bet on calm.</b> Each pair brought in about ${pay(both)}, kept if ${name} ${ends}. A big move costs more, and a rise without any limit.` });
    found.push({ title: "Bought the Call, Sold the Put", sum: flat ? "$0" : all(gap), what: gap >= 0 ? "paid" : "received", legs: legs(own, -own), text: `<b>A bet on a rise.</b> The put helped to pay for the call. Above ${exact(call.strike)} it gains like the share, below ${exact(put.strike)} it loses like the share.` });
    found.push({ title: "Bought the Put, Sold the Call", sum: flat ? "$0" : all(gap), what: gap <= 0 ? "paid" : "received", legs: legs(-own, own), text: `<b>Often insurance for shares somebody owns.</b> The put gains below ${exact(put.strike)}. In return, gains above ${exact(call.strike)} go to the buyer of the call.` });
    return found;
}

/** What these legs earned or lost at the end, for one contract each. */
const result = (legs, share) => legs.reduce((sum, [side, calls, strike, price]) => sum + side * (Math.max(0, calls ? share - strike : strike - share) - price) * 100, 0);

/** Tiles as large as the money, as square as they can be. */
function tiles(its, wide, tall) {
    const out = [], sum = its.reduce((all, one) => all + one.money, 0);
    let room = { x: 0, y: 0, w: wide, h: tall }, rest = its.map((one) => [one, (one.money / sum) * wide * tall]);
    while (rest.length) {
        const side = Math.min(room.w, room.h);
        let row = [], best = Infinity;
        for (const next of rest) {
            const more = [...row, next], area = more.reduce((all, [, size]) => all + size, 0), worst = Math.max(...more.map(([, size]) => Math.max((side * side * size) / (area * area), (area * area) / (side * side * size))));
            if (worst > best) break;
            best = worst;
            row = more;
        }
        const area = row.reduce((all, [, size]) => all + size, 0), deep = area / side, across = room.w >= room.h;
        let at = 0;
        for (const [one, size] of row) { const long = size / deep; out.push(across ? [one, room.x, room.y + at, deep, long] : [one, room.x + at, room.y, long, deep]); at += long; }
        room = across ? { x: room.x + deep, y: room.y, w: room.w - deep, h: room.h } : { x: room.x, y: room.y + deep, w: room.w, h: room.h - deep };
        rest = rest.slice(row.length);
    }
    return out;
}

/** Whole numbers that still add up to 100. */
function hundred(parts) {
    const sum = parts.reduce((a, b) => a + b, 0) || 1, exactly = parts.map((part) => (part / sum) * 100), down = exactly.map(Math.floor);
    exactly.map((value, at) => [value % 1, at]).sort((a, b) => b[0] - a[0]).slice(0, 100 - down.reduce((a, b) => a + b, 0)).forEach(([, at]) => { down[at] += 1; });
    return down;
}

const most = (its) => its.slice().sort((a, b) => b.money - a.money), rarest = (its) => its.slice().sort((a, b) => b.score - a.score || b.money - a.money);
const onePer = (its) => { const seen = new Set(); return its.filter((one) => !seen.has(one.ticker) && seen.add(one.ticker)); };
const must = (one) => (Math.abs(one.move) < 0.005 ? `stay ${one.calls ? "above" : "below"} ${near(one.even)}` : `${one.move > 0 ? "rise" : "fall"} ${Math.abs(one.move * 100).toFixed(0)}%`);

/** One earlier trade: what a buyer of that day would be ahead or behind, and where the share has to go. */
function earlier(row, fields, shares, day, priced) {
    const one = Object.fromEntries(fields.map((field, at) => [field, row[at]])), calls = one.kind === CALL, ended = one.ends <= priced, now = ended ? one.worth : one.now, aim = calls ? one.strike + one.price : one.strike - one.price;
    const then = ended ? one.share_end : one.share_now;
    return { ...one, id: `${day}-${one.ticker}`, day, calls, ended, now, aim, name: shares[one.ticker][0], page: shares[one.ticker][1], result: now === null ? null : now / one.price - 1, moved: then === null ? null : then / one.share - 1, here: then, needs: ended || then === null ? null : aim / then - 1, left: between(priced, one.ends) };
}

// ---------------------------------------------------------------- the page

export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".optiontool")) return;
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "optiontool";
    root.innerHTML = `<style>${STYLES}</style><header class="top"><h1>Unusual Options</h1><nav aria-label="Parts of Unusual Options">${TABS.map(([key, name, short]) => `<button data-tab="${key}">${short ? `<span class="lo">${name}</span><span class="sh">${short}</span>` : name}</button>`).join("")}<a href="${data.strategies}"><span class="lo">Option </span>Strategies</a></nav><select class="day" aria-label="Day of the trades"></select></header><main><p class="empty">Loading the trades …</p></main>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.optiontool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.optiontool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.optiontool) #page > :not(:has(.optiontool)):not([data-part]) {display: none;} .block-container:has(.optiontool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => tool(data, host, root).catch((error) => {
        console.error(error);
        root.querySelector("main").innerHTML = '<p class="empty">The trades didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("main button").onclick = begin;
    });
    begin();
}

async function tool(data, host, root) {
    const $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)], files = {};
    const load = (address) => (files[address] ??= fetch(address).then((answer) => { if (!answer.ok) throw new Error(`${address}: ${answer.status}`); return answer.json(); }).catch((error) => { delete files[address]; throw error; }));
    const member = !data.locked || document.documentElement.dataset.account === "in", phone = () => innerWidth <= 800;
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const DAYS = Object.keys(data.days), FIRST = DAYS[0];
    let D, X, after, charts = null, drawn = {};

    async function take(day) {
        const [book, later] = await Promise.all([load(data.days[day]), load(data.later)]);
        D = book;
        X = book.rows.map((row) => read(row, book.fields, book.shares, day));
        for (const one of X) if (!one.link && one.days > WEEK) one.beside = X.find((other) => other !== one && other.ticker === one.ticker && other.ends === one.ends && other.strike === one.strike && Math.abs(other.volume / one.volume - 1) < 0.06); // a call and a put at one strike
        after = Object.fromEntries(Object.entries(later.days).map(([name, rows]) => [name, rows.map((row) => earlier(row, later.fields, later.shares, name, later.priced))]));
        after.priced = later.priced;
    }

    // ---------------------------------------------------------------- what is on the screen, which the address holds as well
    const fresh = () => ({ tab: "overview", day: FIRST, open: null, stock: null });
    const S = { ...fresh(), pick: null, fund: 0, side: "", soon: false, find: "", sort: "score", up: false, shown: 40, show: "", least: 0, way: 0, swing: 0, mark: null, since: null, ended: false, one: null, whole: false };
    function address() {
        const asked = new URLSearchParams();
        if (S.tab !== "overview") asked.set("tab", S.tab);
        if (S.day !== FIRST) asked.set("day", S.day);
        if (S.tab === "contracts" && S.open) asked.set("contract", S.open);
        if (S.tab === "stocks" && S.stock) asked.set("of", S.stock);
        if (!asked.size && location.search) asked.set("tab", "overview"); // search_box/page.js doesn't count a step to the plain address at once
        return `${location.pathname}${asked.size ? `?${asked}` : ""}`;
    }
    function readAddress() {
        const asked = new URLSearchParams(location.search), tab = asked.get("tab");
        Object.assign(S, fresh(), { tab: TABS.some(([key]) => key === tab) ? tab : "overview", day: data.days[asked.get("day")] ? asked.get("day") : FIRST, open: asked.get("contract"), stock: asked.get("of"), mark: null });
    }
    const go = (change) => { // change is a step that Back undoes. Without one, only the address is renewed
        history.replaceState({ ...history.state, trades: true, at: scrollY }, "");
        if (!change) return history.replaceState(history.state, "", address());
        change();
        history.pushState({ ...history.state, at: 0 }, "", address()); // after the change, as search_box/page.js takes a push of the same address for none
    };

    // ---------------------------------------------------------------- pieces
    const logo = (one) => (one.fund ? `<i class="lg f">${safe(one.ticker)}</i>` : `<i class="lg"><img src="/logos/${encodeURIComponent(one.ticker.replace(/[^A-Za-z0-9.-]/g, "_"))}.webp" alt="" loading="lazy"></i>`);
    const tag = (one) => `<span class="tag ${one.kind}">${named(one)}</span>`, pressed = (is) => `aria-pressed="${is}"`, home = (one, words) => (one.page ? `<a href="/stock/${encodeURIComponent(one.ticker)}">${words}</a>` : words);
    const KEY = '<p class="key"><span><i class="C"></i><b>Call</b> gains if the share rises</span><span><i class="P"></i><b>Put</b> gains if it falls</span></p>';
    const SCORE = '<details class="how"><summary>How the Score Works</summary><p>Up to 4 points for how many traded against how many were open before, 3 for the money, 2 for the time left and 1 for the distance to the strike. The digit after the point says how far a contract went past these steps. We chose the steps ourselves. They don’t measure the chance of a profit.</p></details>';
    const kinds = () => `<button data-fund="0" ${pressed(!S.fund)}>Stocks</button><button data-fund="1" ${pressed(Boolean(S.fund))}>Funds</button>`;
    const filters = () => `<div class="pl">${kinds()}<i></i><button data-side="" ${pressed(!S.side)}>Both</button><button data-side="C" ${pressed(S.side === CALL)}>Calls</button><button data-side="P" ${pressed(S.side === "P")}>Puts</button><i></i><button data-soon ${pressed(S.soon)}>Ends Within a Week</button></div>`;
    const pool = () => X.filter((one) => one.fund === S.fund && (!S.side || one.kind === S.side) && (!S.soon || one.days <= WEEK));
    const before = (one) => (one.open ? `${D.most ? "At most " : ""}${D.most ? whole(one.open) : capital(whole(one.open))} existed before.` : "None existed before.");
    const times = (one) => (one.open ? `${one.volume / one.open >= 10 ? Math.floor(one.volume / one.open).toLocaleString("en-US") : (Math.floor((one.volume / one.open) * 10) / 10).toFixed(1)}×` : "new");
    const end = () => `<p class="end">${D.rebuilt ? "We put this day together later, so it has about 6 in 10 of the unusual contracts. " : ""}Trading of ${dated(D.day)}, shown since the next trading day opened. Money is an estimate: contracts times the day’s last price. Information only, not advice to buy, sell or trade anything. BullArrow is not a registered investment adviser or broker. <a href="/methodology">How It Works</a> · <a href="/terms">Disclaimer and Terms</a></p>`;
    const hint = (one) => (one.link ? `<p class="warn"><b>Probably part of a larger trade.</b> Almost the same number of ${exact(one.link.strike)} ${one.link.kind === CALL ? "calls" : "puts"} traded that day. So it may not be a plain bet on a ${one.calls ? "rise" : "fall"}.</p>`
        : one.beside ? `<p class="warn"><b>May belong to a ${one.calls ? "put" : "call"} beside it.</b> About as many ${named(one.beside)}s with the same end date traded that day. Together they can be a bet on a big move either way.</p>`
            : one.days <= WEEK ? `<p class="warn"><b>This one can lose everything in days.</b> It ends ${dated(one.ends)}.</p>` : "");

    // ---------------------------------------------------------------- Overview
    function ending(one) { // gain, lose a part or lose all, by share price on the last day
        const parts = [["gain", "Gain", `${one.calls ? "above" : "below"} ${near(one.even)}`], ["some", "Lose a Part", "in between"], ["lose", "Lose All", `${one.calls ? "below" : "above"} ${near(one.strike)}`]];
        return `<div class="zn">${(one.calls ? parts.reverse() : parts).map(([name, title, where]) => `<span class="${name}"><b>${title}</b>${where}</span>`).join("")}</div>`;
    }
    const answer = (one) => `<div class="w">${logo(one)}<div><h2>${safe(one.name)}</h2>${tag(one)} <small>ends ${dated(one.ends)}</small></div></div>
        <div class="q"><span>Which way?</span><div><b>Gains if the Share ${one.calls ? "Rises" : "Falls"}</b><small>For the buyer. The seller wants the opposite.</small></div></div>
        <div class="q"><span>How big?</span><div><b>About ${money(one.money)} in One Day</b><small>${whole(one.volume)} contracts traded. ${before(one)}</small></div></div>
        <div class="q"><span>What must happen?</span><div><b>The Share Must ${capital(must(one))}</b><small>From ${near(one.share)} to ${one.calls ? "above" : "below"} ${near(one.even)} by ${dated(one.ends)}, for a buyer to gain at the end.</small></div></div>
        <div class="q"><span>What can be lost?</span><div><b>All of It</b><small>One contract cost about ${exact(Math.round(one.price * 100))}. What a buyer has at the end, by share price:</small>${ending(one)}</div></div>${hint(one)}<button class="bt" data-contract="${one.id}">See Every Detail</button>`;
    function map() {
        const its = pool(), largest = onePer(most(its)).slice(0, phone() ? 8 : 15), one = its.find((each) => each.id === S.pick) ?? largest[0], [wide, tall] = phone() ? [332, 270] : [746, 474];
        const drawnTiles = tiles(largest, wide, tall).map(([each, x, y, w, h]) => {
            const place = `style="left: ${(x / wide) * 100}%; top: ${(y / tall) * 100}%; width: calc(${(w / wide) * 100}% - 5px); height: calc(${(h / tall) * 100}% - 5px)"`, label = `data-pick="${each.id}" ${pressed(each === one)} aria-label="${safe(each.name)}, ${named(each)}, ${money(each.money)}"`;
            if (w < 84 && phone()) return `<button class="${each.kind} tiny" ${place} ${label}>${logo(each)}${h >= 62 && w >= 46 ? `<span>${money(each.money)}</span>` : ""}</button>`;
            return `<button class="${each.kind}${w < 128 || h < 105 ? " small" : ""}${h < 74 ? " low" : ""}" ${place} ${label}>${logo(each)}<span>${w >= 80 && h >= 72 ? `<em>${safe(each.name.length * (w < 128 ? 7 : 7.8) > w - 18 ? each.ticker : each.name)}</em>` : ""}<b>${money(each.money)}</b>${w >= 130 && h >= 130 ? `<em class="what">${named(each)}</em>` : ""}</span></button>`;
        }).join("");
        return `<p class="lead"><b>An option is a bet on a share, with an end date.</b> Here, more contracts traded in one day than existed before. Who bought and who sold isn’t known.</p><div class="sg"><section class="card"><div class="hd0"><h2>The Largest Contract of Each ${S.fund ? "Fund" : "Stock"}</h2>${KEY}</div>${filters()}${largest.length ? `<div class="tm">${drawnTiles}</div>` : '<p class="empty">Nothing unusual with these choices.</p>'}</section><section class="card an">${one ? answer(one) : ""}</section></div>`;
    }
    /** The largest trade that is probably one half of another, with the larger half first. */
    function pair() {
        for (const one of most(X.filter((each) => !each.fund && each.link && each.money >= 1e6))) { const found = ways(one); if (found.length) return [one, found]; }
        return null;
    }
    function traded(one) { // contracts a day of both halves, before that day and on it
        const names = [...one.link.days, D.day], most = Math.max(one.volume, one.link.volume);
        if (!one.link.days.length) return "";
        return `<div class="sp"><h3>Contracts Traded a Day</h3>${[[one, one.link.before, one.volume], [{ ...one.link, calls: one.link.kind === CALL }, one.link.others, one.link.volume]].map(([each, before, last], row) => `<div class="bars"><b>${named(each)}</b>${[...before, last].map((count, at) => `<span><small>${whole(count)}</small><i class="${at === names.length - 1 ? each.kind : ""}" style="height: ${Math.max((count / most) * 96, 2)}px"></i>${row ? `<small>${dated(names[at], false)}</small>` : ""}</span>`).join("")}</div>`).join("")}</div>`;
    }
    function payoff(legs, one) {
        const [wide, tall] = phone() ? [330, 128] : [500, 128], strikes = legs.map(([, , strike]) => strike), cost = legs.reduce((sum, [, , , price]) => sum + price, 0), low = Math.min(...strikes), high = Math.max(...strikes), room = Math.max((high - low) * 1.4, cost * 1.7, one.share * 0.08);
        const from = Math.max(low - room, 0), to = high + room, points = [...new Set([from, ...strikes, to, ...Array.from({ length: 41 }, (_, at) => from + ((to - from) * at) / 40)])].sort((a, b) => a - b).map((share) => [share, result(legs, share)]);
        const values = points.map(([, value]) => value), least = Math.min(...values, 0), best = Math.max(...values, 0), pad = (best - least) * 0.16, x = (share) => ((share - from) / (to - from)) * wide, y = (value) => 6 + ((best + pad - value) / (best - least + 2 * pad)) * (tall - 34);
        const area = (side, name) => `<path class="${name}" d="M0 ${y(0)}${points.map(([share, value]) => `L${x(share)} ${y(side > 0 ? Math.max(0, value) : Math.min(0, value))}`).join("")}L${wide} ${y(0)}Z"/>`;
        const step = [0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find((size) => (to - from) / size <= (phone() ? 5 : 7)) ?? 2000, ticks = [];
        for (let share = Math.ceil(from / step) * step; share <= to; share += step) if (x(share) > 16 && x(share) < wide - 16) ticks.push(share);
        const top = points[values.indexOf(best)], bottom = points[values.indexOf(least)], sign = (point, text, name, over) => { const at = x(point[0]), side = at < wide / 3 ? "start" : at > (wide * 2) / 3 ? "end" : "middle"; return `<text class="${name}" x="${Math.min(Math.max(at, 4), wide - 4)}" y="${over ? Math.max(y(point[1]) - 5, 12) : Math.min(y(point[1]) + 16, tall - 22)}" text-anchor="${side}">${text}</text>`; };
        return `<div class="pay"><small>${legs.length > 1 ? "One pair" : `The ${named(one)} alone`} on ${dated(one.ends, false)}, if ${safe(one.name)} ends at</small><svg viewBox="0 0 ${wide} ${tall}" role="img" aria-label="Gain and loss by share price">${area(1, "gains")}${area(-1, "losses")}<line class="zero" x1="0" x2="${wide}" y1="${y(0)}" y2="${y(0)}"/><polyline points="${points.map(([share, value]) => `${x(share)},${y(value)}`).join(" ")}"/>${ticks.map((share) => `<text x="${x(share)}" y="${tall - 4}" text-anchor="middle">${exact(Number(share.toFixed(2)))}</text>`).join("")}${best > 0 ? sign(top, "Gains", "up", true) : ""}${least < 0 ? sign(bottom, "Loses", "down", false) : ""}</svg></div>`;
    }
    function hero() {
        const found = pair();
        if (!found) return "";
        const [one, its] = found, way = its[S.way] ?? its[0], first = most(X.filter((each) => !each.fund))[0] === one, quiet = one.link.days.length && Math.max(...one.link.before) * 10 < one.volume && Math.max(...one.link.others) * 10 < one.link.volume;
        return `<section class="card hero"><div><div class="w">${logo(one)}<h2>${first ? "The Largest Contract" : `${owner(one.name)} ${money(one.money)} Contract`} Is Probably Half of a Bigger Trade</h2></div><p>Almost as many ${one.link.kind === CALL ? "calls" : "puts"} traded at ${exact(one.link.strike)}, with the same end date.${quiet ? " On the days before, hardly any did." : ""}</p>${traded(one)}</div>
            <div><h3>What Could It Have Been? Press One.</h3><div class="pl wrap">${its.map((each, at) => `<button data-way="${at}" ${pressed(each === way)}>${each.title}</button>`).join("")}</div><p class="net"><small>About</small> ${way.sum} <small>${way.what}</small></p><p>${way.text}</p>${payoff(way.legs, one)}<p class="warn">Equal sizes make a link likely. They don’t prove it.</p><button class="bt dark" data-contract="${one.id}">Open This Contract</button></div></section>`;
    }
    const behind = (its) => [its.filter((one) => one.result < 0).length, its.filter((one) => one.result > 0).length];
    function cards() {
        const stocks = X.filter((one) => !one.fund), sums = TIMES.map(([from, to]) => stocks.filter((one) => one.days >= from && one.days <= to).reduce((sum, one) => sum + one.money, 0)), parts = hundred(sums), soon = stocks.filter((one) => one.days <= NINE).map((one) => one.ends).sort().at(-1);
        const long = stocks.filter((one) => one.days > WEEK && one.swing).map(chance).sort((a, b) => a - b), rare = onePer(rarest(stocks)).filter((one) => one.swing).slice(0, 5), days = Object.keys(after).filter((name) => name !== "priced").sort(), since = days.find((day) => after[day].some((one) => !one.ended));
        const open = since ? after[since].filter((one) => !one.ended) : [], [down, up] = behind(open);
        return `<div class="three">${soon && stocks.length >= FEWEST ? `<section class="card"><h2>${parts[0] + parts[1] >= 50 ? "Most of the Money Won’t Wait Long" : "How Long Can the Money Wait?"}</h2><p class="big">$${parts[0] + parts[1]}<small>of every $100</small></p><p>went into contracts that end by ${dated(soon)}.</p><div class="pic"><div class="stk">${parts.map((part, at) => `<i class="t${at}" style="flex: ${part}"></i>`).join("")}</div><p class="key rows">${TIMES.map(([, , name], at) => `<span><i class="t${at}"></i>${name} <b>$${parts[at]}</b></span>`).join("")}</p></div><button class="bt" data-go="long">See Those With Time Left</button></section>` : ""}
            ${long.length >= FEWEST ? `<section class="card"><h2>What Is the Chance to Break Even?</h2><p class="big">${Math.round(long[Math.floor(long.length / 2)] * 100)}<small>in 100</small></p><p>for the typical contract with over a week left, going by its price. Not our forecast.</p><div class="pic lst">${rare.map((one) => `<div>${logo(one)}<span><b>${safe(one.name)}</b><small>needs ${signed(one.move)}</small></span><span class="br"><i style="width: ${chance(one) * 100}%"></i></span><b>${Math.round(chance(one) * 100)}</b></div>`).join("")}</div><button class="bt" data-go="rare">See the Rarest</button></section>` : ""}
            ${open.length ? `<section class="card"><h2>How Are Earlier Trades Doing?</h2><p class="big"><span class="down">${down}</span><small>behind</small> <span class="up">${up}</span><small>ahead</small></p><p>Buyers of ${dated(since, false)}, at prices of ${dated(after.priced, false)}.</p><div class="pic"><div class="stk"><i class="lose" style="flex: ${down}"></i><i class="gain" style="flex: ${up}"></i></div><p><b>Too early to judge.</b> We have saved ${data.saved} of the ${data.needed} days we need.</p></div><button class="bt" data-tab="open-and-ended">See Each One</button></section>` : ""}</div>`;
    }
    const overview = () => `<div class="in1">${map()}${hero()}${cards()}<section class="card know"><div><h3>Who Traded Isn’t Known</h3><p>Every buyer has a seller who wants the opposite.</p></div><div><h3>A Buyer Can Lose Everything</h3><p>That happens if the share doesn’t move far enough in time.</p></div><div><h3>Do Such Trades Pay Off?</h3><p>Not known yet. We publish the result, good or bad, in late April 2027 at the earliest.</p></div></section>${end()}</div>`;

    // ---------------------------------------------------------------- Contracts
    const SORTS = { score: (one) => one.score + one.money / 1e12, money: (one) => one.money, move: (one) => Math.abs(one.move), times: (one) => (one.open ? one.volume / one.open : 1e6 + one.volume) };
    const SHOWS = { all: () => true, long: (one) => one.days > 45, kept: (one) => one.after === "kept", linked: (one) => one.link };
    const fits = (one, text) => !text || one.ticker.toLowerCase().startsWith(text) || one.name.toLowerCase().includes(text);
    function listed() {
        const text = S.find.trim().toLowerCase(), its = pool().filter((one) => fits(one, text) && one.money >= S.least && (SHOWS[S.show]?.(one) ?? true)), by = SORTS[S.sort];
        its.sort((a, b) => (by(b) - by(a)) * (S.up ? -1 : 1));
        return text || S.show ? its : onePer(its);
    }
    const line = (one, here) => `<button class="rw" data-contract="${one.id}" ${here ? 'aria-current="true"' : ""}><span class="n">${logo(one)}<span><b>${safe(one.name)}</b>${tag(one)} <small>${monthOf(one.ends)}${one.link ? " · linked" : ""}</small></span></span><span>${signed(one.move)}</span><span class="lo">${times(one)}</span><span>${money(one.money)}</span><b>${one.score.toFixed(1)}</b></button>`;
    function rows(its = listed(), here = null) {
        const head = (key, name) => `<button data-sort="${key}" ${pressed(S.sort === key)}>${name}${S.sort === key ? (S.up ? " ↑" : " ↓") : ""}</button>`;
        return `<div class="hr"><span>${whole(its.length)} ${its.length === 1 ? "contract" : "contracts"}</span>${head("move", "To Break Even")}<span class="lo">${head("times", "Traded to Open")}</span>${head("money", "Paid")}${head("score", "Score of 10")}</div>${its.slice(0, S.shown).map((one) => line(one, one === here)).join("")}${its.length ? "" : '<p class="empty">Nothing unusual with these choices.</p>'}${its.length > S.shown ? '<button class="more" data-more>Show More</button>' : ""}`;
    }
    const option = (value, name, now) => `<option value="${value}" ${String(now) === String(value) ? "selected" : ""}>${name}</option>`;
    const finder = () => `<input class="in" data-find type="search" placeholder="Company or ticker" value="${safe(S.find)}" aria-label="Company or ticker">`;
    function contracts() {
        const its = listed(), here = X.find((one) => one.id === S.open) ?? (phone() ? null : its[0]);
        drawn.one = here;
        return `<div class="wk ${here && S.open ? "open" : ""}"><div class="ls"><div class="fl">${finder()}${filters()}<select class="in" data-set="show" aria-label="Which contracts">${[["", `Top Score of Each ${S.fund ? "Fund" : "Stock"}`], ["all", `Every Contract (${whole(pool().length)})`], ["long", "More Than 45 Days Left"], ["kept", "Still Open the Next Morning"], ["linked", "Probably Part of a Larger Trade"]].map(([value, name]) => option(value, name, S.show)).join("")}</select><select class="in" data-set="least" aria-label="Size">${[[0, "Any Size"], [1e6, "$1M or More"], [5e6, "$5M or More"], [1e7, "$10M or More"]].map(([value, name]) => option(value, name, S.least)).join("")}</select></div><div class="rows">${rows(its, here)}</div></div>${here ? `<div class="md">${middle(here)}</div><div class="ev">${proof(here)}</div>` : ""}</div>`;
    }
    const marked = (one) => S.mark ?? { days: Math.max(1, Math.round(one.days / 2)), share: one.share };
    function weeks(one) { // five days to a candle, up to the day of the trades
        const closes = charts?.closes[one.ticker];
        if (!closes || !one.chart) return [];
        const last = charts.days.indexOf(D.day), past = charts.days.slice(0, last + 1).map((day, at) => [day, closes[at]]).filter(([, close]) => close !== null).slice(-130), found = [];
        for (let at = past.length % 5; at + 5 <= past.length; at += 5) { const its = past.slice(Math.max(at - 1, 0), at + 5).map(([, close]) => close); found.push({ day: past[at][0], open: its[0], high: Math.max(...its), low: Math.min(...its), close: its.at(-1) }); }
        return found.slice(phone() ? -13 : -26);
    }
    function grid(one) { // what a contract is worth at each share price and date: green more than it cost, red less
        const small = phone(), [wide, tall, left, right, top, foot, past] = small ? [350, 330, 40, 8, 24, 40, 90] : [640, 350, 48, 8, 24, 40, 200], candles = weeks(one), width = candles.length ? past : 0, start = left + width, swing = Math.max(one.swing + S.swing, 0.03);
        const span = Math.max(Math.abs(one.move) * 1.6, swing * Math.sqrt(one.days / 365) * 1.15, 0.04), low = Math.min(...candles.map((week) => week.low), one.share * Math.max(0.25, 1 - span * 0.8), one.calls ? Infinity : one.even * 0.93, one.share * 0.97), high = Math.max(...candles.map((week) => week.high * 1.02), one.share * (1 + span), one.calls ? one.even * 1.12 : 0);
        const y = (share) => top + ((high - share) / (high - low)) * (tall - top - foot), room = wide - right - start, across = small ? 16 : 28, down = small ? 20 : 24, cell = [room / across, (tall - top - foot) / down], parts = [];
        for (let column = 0; column < across; column++) for (let row = 0; row < down; row++) {
            const change = worth(one, high - ((row + 0.5) / down) * (high - low), (one.days * (1 - (column + 1) / across)) / 365, swing) / one.price - 1, much = change >= 0 ? 12 + 48 * Math.min(1, change / 2) : 9 + 43 * Math.min(1, -change);
            parts.push(`<rect x="${start + column * cell[0]}" y="${top + row * cell[1]}" width="${cell[0] + 0.3}" height="${cell[1] + 0.3}" style="fill: color-mix(in srgb, ${change >= 0 ? "#3fa078" : "#e0685a"} ${much.toFixed(0)}%, var(--back))"/>`);
        }
        const even = Array.from({ length: across + 1 }, (_, column) => { // the share price at which it is worth what it cost
            let [from, to] = [0.01, one.share * 12];
            for (let step = 0; step < 50; step++) { const middle = (from + to) / 2; if (worth(one, middle, (one.days * (1 - column / across)) / 365, swing) > one.price === one.calls) to = middle; else from = middle; }
            return `${start + column * cell[0]},${Math.max(top, Math.min(tall - foot, y(from)))}`;
        });
        const step = [0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find((size) => (high - low) / size <= 6) ?? 2000;
        for (let share = Math.ceil(low / step) * step; share <= high; share += step) parts.push(`<line class="rule" x1="${left}" x2="${start}" y1="${y(share)}" y2="${y(share)}"/><text x="0" y="${y(share) + 4}">$${Number(share.toFixed(1)).toLocaleString("en-US")}</text>`);
        const thick = width / candles.length;
        candles.forEach((week, at) => { const x = left + (at + 0.5) * thick, name = week.close >= week.open ? "rose" : "fell"; parts.push(`<g class="${name}"><line x1="${x}" x2="${x}" y1="${y(week.high)}" y2="${y(week.low)}"/><rect x="${x - thick * 0.3}" y="${Math.min(y(week.open), y(week.close))}" width="${thick * 0.6}" height="${Math.max(1.5, Math.abs(y(week.open) - y(week.close)))}"/></g>`); });
        const mark = marked(one), x = start + (mark.days / one.days) * room, level = y(mark.share);
        drawn.grid = { start, room, top, foot, low, high, wide, tall };
        return `<svg id="grid" tabindex="0" viewBox="0 0 ${wide} ${tall}" role="img" aria-label="What one contract is worth at each share price and date. The arrow keys move the point.">${parts.join("")}<polyline points="${even.join(" ")}"/><line class="zero dash" x1="${start}" x2="${start}" y1="${top - 6}" y2="${tall - foot}"/><text class="k" x="${start}" y="${tall - foot + 17}" text-anchor="${width ? "middle" : "start"}">${dated(D.day, false)}</text><text x="${start}" y="${tall - foot + 33}" text-anchor="${width ? "middle" : "start"}">${near(one.share)}</text><text class="k" x="${wide - right}" y="${tall - foot + 17}" text-anchor="end">${dated(one.ends, one.days > 300)}</text><text x="${wide - right}" y="${tall - foot + 33}" text-anchor="end">contract ends</text>${candles.length && !small ? `<text x="${left}" y="${tall - foot + 17}">${dated(candles[0].day, false)}</text>` : ""}<text class="k" x="${start + 10}" y="${top - 9}">${one.calls ? "Above" : "Below"} the black line a buyer gains</text><line class="cross" x1="${x}" x2="${x}" y1="${top}" y2="${tall - foot}"/><line class="cross" x1="${start}" x2="${wide - right}" y1="${level}" y2="${level}"/><circle class="dotted" cx="${x}" cy="${level}" r="8"/></svg>`;
    }
    function told(one) {
        const mark = marked(one), day = new Date(time(D.day) + mark.days * 864e5).toISOString().slice(0, 10), value = worth(one, mark.share, (one.days - mark.days) / 365, Math.max(one.swing + S.swing, 0.03)) * 100, gain = value - one.price * 100;
        return `<span>${S.mark ? `If the share is at <b>${near(mark.share)}</b> on <b>${dated(day)}</b>` : `If the share <b>doesn’t move</b> until <b>${dated(day)}</b>`}, one contract that cost ${exact(Math.round(one.price * 100))} is worth about <b>${exact(Math.round(value))}</b>.</span><b class="v ${gain >= 0 ? "up" : "down"}">${gain >= 0 ? "+" : "−"}$${whole(Math.abs(gain))} <small>(${signed(value / (one.price * 100) - 1)})</small></b>`;
    }
    const whatIf = (one) => `<div class="ch"><h3>What If? Press Any Price and Date.</h3><div class="pl">${[[-0.1, "Calmer"], [0, "As Priced"], [0.1, "Wilder"]].map(([value, name]) => `<button data-swing="${value}" ${pressed(S.swing === value)}>${name}</button>`).join("")}</div></div>${grid(one)}<div class="tell">${told(one)}</div>`;
    function middle(one) {
        const its = one.swing ? moves(one) : null, dollars = (value) => `${value >= 0 ? "+" : "−"}$${Math.abs(value).toFixed(Math.abs(value) >= 10 ? 0 : 2)}`, facts = (list) => `<dl class="kp">${list.map(([name, value, more]) => `<div><dt>${name}</dt><dd>${value}</dd>${more ? `<dd class="m">${more}</dd>` : ""}</div>`).join("")}</dl>`;
        return `<button class="back" data-back>‹ All Contracts</button><div class="hd">${logo(one)}<div><h2>${home(one, safe(one.name))}</h2>${tag(one)} <small class="at">ends ${dated(one.ends)}</small></div><p class="pr"><b>${money(one.money)}</b><small>paid on ${dated(D.day, false)}</small></p></div>
            <p class="ans">${safe(one.name)} must ${must(one)} by ${dated(one.ends)} for a buyer to break even.</p>${one.swing ? `<div class="wi">${whatIf(one)}</div>` : '<p class="warn">The day’s last price is too old to work out what this contract would be worth later.</p>'}
            <h3>The Contract</h3>${facts([["Strike", exact(one.strike)], ["Price a Share", exact(one.price)], ["Traded", whole(one.volume)], ["Open Before", one.open ? `${D.most ? "≤ " : ""}${whole(one.open)}` : "0"], ["Open After", one.later === null ? "Unclear" : whole(one.later)]])}
            ${its ? `<details class="how"><summary>What Moves Its Price</summary>${facts([["Implied Volatility", `${(one.swing * 100).toFixed(0)}%`, "yearly swing"], ["Delta", dollars(its.delta * 100), "if the share gains $1"], ["Theta", dollars(its.theta * 100), "each day"], ["Vega", dollars(its.vega * 100), "volatility up 1 point"]])}<small>For one contract of 100 shares. Our estimates.</small></details>` : ""}<p class="learn"><a href="${data.lessons[one.kind]}">How Buying a ${kindOf(one)} Works</a></p>`;
    }
    function proof(one) {
        const odds = chance(one), top = Math.max(one.swing ?? 0, one.usual ?? 0), due = one.results && one.results[0] > D.day && one.results[0] <= one.ends, points = [one.times_points, one.money_points, one.days_points, one.away_points], past = one.score - points.reduce((a, b) => a + b);
        const why = [one.open ? `Traded ${D.most ? "at least " : ""}${times(one).slice(0, -1)} times what was open` : "None open before", `${money(one.money)} paid`, `${whole(one.days)} ${one.days === 1 ? "day" : "days"} left`, `Strike ${Math.abs((one.strike / one.share - 1) * 100).toFixed(0)}% away`];
        return `<h3>What It May Mean</h3>${one.link || one.beside ? hint(one) : ""}<p class="may"><b>Bought?</b> ${one.calls ? "A bet on a rise, or a limit for a bet against the share." : "A bet on a fall, or insurance for shares somebody owns."}</p><p class="may"><b>Sold?</b> ${one.calls ? `Money now, in return for the gains above ${exact(one.strike)}.` : `Money now, for the promise to buy the share at ${exact(one.strike)}.`}</p>
            ${odds === null ? "" : `<h3>Chance in the Price: ${Math.round(odds * 100)} in 100</h3><p>That a buyer gets the money back at the end. Not our forecast.</p>`}
            ${one.swing && one.usual ? `<h3>${one.swing / one.usual < 0.93 ? "The Option Expects Calmer Days" : one.swing / one.usual > 1.07 ? "The Option Expects Wilder Days" : "The Option Expects Days Like the Last"}</h3><div class="cmp"><span>Option’s price</span><i class="own" style="width: ${(one.swing / top) * 100}%"></i><b>${(one.swing * 100).toFixed(0)}%</b><span>Last 60 days</span><i style="width: ${(one.usual / top) * 100}%"></i><b>${(one.usual * 100).toFixed(0)}%</b></div><small>Yearly swings of the share</small>` : ""}
            ${due ? `<h3>Before It Ends</h3><p>Company results ${one.results[1] ? "expected around" : "on"} ${dated(one.results[0])}.</p>` : ""}
            <h3>Why It Scores ${one.score.toFixed(1)}</h3><dl class="sum">${why.map((text, at) => `<div><dt>${text}</dt><dd>${points[at]} of ${STEPS[at]}</dd></div>`).join("")}${past > 0.05 ? `<div><dt>Extra for going well past these steps</dt><dd>+${past.toFixed(1)}</dd></div>` : ""}</dl>${SCORE}<p class="m">Information only, not advice to trade.</p>`;
    }

    // ---------------------------------------------------------------- Stocks
    function sums() {
        const by = new Map();
        for (const one of X) if (one.fund === S.fund) { const sum = by.get(one.ticker) ?? by.set(one.ticker, { ...one, C: 0, P: 0, count: 0 }).get(one.ticker); sum[one.kind] += one.money; sum.count += 1; }
        return [...by.values()].map((sum) => ({ ...sum, money: sum.C + sum.P })).sort((a, b) => b.money - a.money);
    }
    const stockRows = (its, here) => { const text = S.find.trim().toLowerCase(), found = its.filter((one) => fits(one, text)); return `<div class="hr"><span>${whole(found.length)} ${S.fund ? "funds" : "stocks"}</span><span>Calls</span><span>All Money</span></div>${found.slice(0, S.shown).map((one) => `<button class="rw" data-stock="${safe(one.ticker)}" ${one === here ? 'aria-current="true"' : ""}><span class="n">${logo(one)}<span><b>${safe(one.name)}</b><span class="spl"><i class="C" style="flex: ${one.C}"></i><i class="P" style="flex: ${one.P}"></i></span></span></span><span>${Math.round((one.C / one.money) * 100)}%</span><b>${money(one.money)}</b></button>`).join("")}${found.length > S.shown ? '<button class="more" data-more>Show More</button>' : ""}`; };
    function field(its) { // a circle for each contract: across its time left, up and down its strike
        const small = phone(), [wide, tall, left] = small ? [350, 330, 44] : [860, 400, 56], share = its[0].share, largest = its[0].money, size = small ? 24 : its.length > 25 ? 32 : 38, far = Math.min(its.reduce((top, one) => Math.max(top, Math.abs(one.strike / share - 1), one.link ? Math.abs(one.link.strike / share - 1) : 0), 0.05) * 1.25, 1.2);
        const y = (part) => 20 + ((far - part) / (2 * far)) * (tall - 58), x = (days) => left + size + 6 + (Math.log(Math.max(1, days)) / Math.log(900)) * (wide - left - size - 48), round = (value) => near(share < 20 ? Math.round(value * 10) / 10 : Math.round(value)), parts = [], step = [0.02, 0.05, 0.1, 0.2, 0.25, 0.5].find((each) => far / each <= 3) ?? 0.5;
        for (let part = -Math.floor(far / step) * step; part <= far + 1e-9; part += step) { const here = Math.abs(part) < 1e-9; parts.push(`<line class="${here ? "zero" : "rule"}" x1="${left}" x2="${wide}" y1="${y(part)}" y2="${y(part)}"/><text class="${here ? "k" : ""}" x="0" y="${y(part) + 4}">${here ? near(share) : round(share * (1 + part))}</text>`); }
        for (const [days, name, short] of [[1, "1 day"], [7, "1 week"], [30, "1 month"], [180, "6 months", "6 mo."], [730, "2 years", "2 yrs"]]) parts.push(`<line class="rule" x1="${x(days)}" x2="${x(days)}" y1="16" y2="${tall - 34}"/><text x="${x(days)}" y="${tall - 12}" text-anchor="middle">${small && short ? short : name}</text>`);
        for (const one of its.slice(0, 200)) { const part = one.strike / share - 1, wideness = Math.max(4, Math.sqrt(one.money / largest) * size); if (Math.abs(part) <= far) parts.push(`<circle class="${one.kind}" data-contract="${one.id}" cx="${x(one.days)}" cy="${y(part)}" r="${wideness}"><title>${named(one)}, ends ${dated(one.ends)}, ${money(one.money)}</title></circle>`); }
        const said = []; // amounts on the largest circles, where none lies over another
        for (const one of its.slice(0, 12)) { const part = one.strike / share - 1, at = [x(one.days), y(part)]; if (Math.sqrt(one.money / largest) * size > (small ? 19 : 22) && Math.abs(part) <= far && said.every(([across, up]) => Math.abs(across - at[0]) > 56 || Math.abs(up - at[1]) > 18)) { said.push(at); parts.push(`<text class="k in" x="${at[0]}" y="${at[1] + 4}" text-anchor="middle">${money(one.money)}</text>`); } }
        return `<svg viewBox="0 0 ${wide} ${tall}" role="img" aria-label="Contracts by strike and time left">${parts.join("")}</svg>`;
    }
    function stocks() {
        const its = sums();
        if (!its.length) return '<p class="empty">Nothing unusual with these choices.</p>';
        const here = its.find((one) => one.ticker === S.stock) ?? its[0], own = most(X.filter((one) => one.ticker === here.ticker)), calls = Math.round((here.C / here.money) * 100), early = own.filter((one) => one.days <= NINE), soon = Math.round((early.reduce((sum, one) => sum + one.money, 0) / here.money) * 100);
        drawn.stock = here;
        return `<div class="two ${S.stock && its.includes(here) ? "open" : ""}"><div class="ls"><div class="fl">${finder()}<div class="pl">${kinds()}</div></div><div class="rows">${stockRows(its, here)}</div></div>
            <div class="md"><button class="back" data-back>‹ All ${S.fund ? "Funds" : "Stocks"}</button><div class="hd">${logo(here)}<div><h2>${home(here, safe(here.name))}</h2><small>${here.count} unusual ${here.count === 1 ? "contract" : "contracts"} on ${dated(D.day, false)}</small></div><p class="pr"><b>${money(here.money)}</b><small>in all of them</small></p></div>
            <p class="ans">${calls === 100 ? "All the money was in calls." : calls === 0 ? "All the money was in puts." : `${calls}% of the money was in calls and ${100 - calls}% in puts.`}${early.length ? ` ${soon}% ends by ${dated(early.map((one) => one.ends).sort().at(-1), false)}.` : ""}</p><small>Owners also sell calls to earn money, so many calls don’t prove hope.</small>
            <div class="ch"><h3>Every Contract by Strike and Time Left</h3>${KEY}</div>${field(own)}<small>Circle: money paid. Black line: the share. Press a circle to open its contract.</small>
            <h3>The Largest</h3>${own.slice(0, 5).map((one) => `<button class="rw five" data-contract="${one.id}"><span>${tag(one)} <small>${dated(one.ends)}${one.link ? " · linked" : ""}</small></span><span>${signed(one.move)}</span><span>${money(one.money)}</span><b>${one.score.toFixed(1)}</b></button>`).join("")}${end()}</div></div>`;
    }

    // ---------------------------------------------------------------- Open and Ended
    const tone = (value) => (value > 0 ? "up" : value < 0 ? "down" : ""), reached = (one) => (one.calls ? one.needs <= 0 : one.needs >= 0), left = (one) => (one.ended ? `ended ${dated(one.ends, false)}` : one.left < 60 ? `${one.left} ${one.left === 1 ? "day" : "days"} left` : `${Math.round(one.left / 30.4)} months left`);
    const need = (one) => (one.ended ? (one.moved === null ? "" : `share ${fine(one.moved)}`) : one.needs === null ? "" : reached(one) ? "share is there" : `needs ${fine(one.needs)}`);
    function road(one) { // where the share is and where a buyer gains at the end
        if (one.ended || one.needs === null) return "";
        const [low, high] = [one.here, one.aim].sort((a, b) => a - b), room = (high - low) * 0.06 || 1, at = (share) => ((share - low + room) / (high - low + 2 * room)) * 100, label = (share, name) => `<span>${name}${near(Math.max(share, 0))}</span>`;
        return `<div class="tg"><small>${reached(one) ? "Would pay off at the end if the share stayed here" : `Gains at the end if the share ${one.needs > 0 ? "rises" : "falls"} ${fine(Math.abs(one.needs)).slice(1)} by ${one.left > 365 ? monthOf(one.ends) : dated(one.ends, false)}`}</small><div class="ln"><i style="left: ${at(low)}%; right: ${100 - at(high)}%"></i><u style="left: ${at(one.here)}%"></u><u class="aim" style="left: ${at(one.aim)}%"></u></div><div class="le">${one.here <= one.aim ? label(one.here, "Now ") + label(one.aim, "") : label(one.aim, "") + label(one.here, "Now ")}</div></div>`;
    }
    function past() {
        const days = Object.keys(after).filter((name) => name !== "priced").sort(), everyone = days.flatMap((day) => after[day]), over = everyone.filter((one) => one.ended), openDays = days.filter((day) => after[day].some((one) => !one.ended));
        if (!everyone.length) return `<div class="in1"><p class="empty">The first prices come with the next trading day.</p>${end()}</div>`;
        const ended = (S.ended && over.length > 0) || !openDays.length, since = openDays.includes(S.since) ? S.since : openDays[0], its = (ended ? over : after[since].filter((one) => !one.ended)).slice().sort((a, b) => b.score - a.score || b.money - a.money), known = its.filter((one) => one.result !== null), [down, up] = behind(known);
        const [wide, size] = phone() ? [330, 26] : [1216, 36], low = Math.min(-0.9, ...known.map((one) => one.result)), high = Math.max(0.9, ...known.map((one) => one.result)), bend = (value) => Math.sign(value) * Math.sqrt(Math.abs(value)), x = (value) => size / 2 + 4 + ((bend(value) - bend(low)) / (bend(high) - bend(low))) * (wide - size - 8), placed = [];
        for (const one of known.slice().sort((a, b) => Math.abs(a.result) - Math.abs(b.result))) { // each as near to the middle line as the others let it
            let y = 0;
            for (let step = 0; step < 90; step++) { y = ((step % 2 ? 1 : -1) * Math.ceil(step / 2) * size) / 4; if (placed.every((other) => Math.hypot(other.x - x(one.result), other.y - y) >= size + 3)) break; }
            placed.push({ one, x: x(one.result), y });
        }
        const half = Math.max(60, ...placed.map(({ y }) => Math.abs(y) + size / 2 + 10)), here = known.find((one) => one.id === S.one) ?? known[0], zero = (x(0) / wide) * 100, longest = Math.max(0.01, ...known.map((one) => Math.abs(one.result))), list = S.whole && member ? its : its.slice(0, 10), odd = here && here.result && here.moved !== null && (here.calls ? here.moved : -here.moved) * here.result < 0;
        return `<div class="in1"><section class="card"><div class="hd0"><div><h2>Ahead or Behind?</h2><small>A buyer of ${ended ? "that day, when the contract ended" : `${dated(since, false)}, at prices of ${dated(after.priced, false)}`}${its.length > down + up ? ` · ${its.length - down - up} unchanged or not traded since` : ""}</small></div><div class="pl wrap"><button data-ended="" ${pressed(!ended)} ${openDays.length ? "" : "disabled"}>Still Open</button><button data-ended="1" ${pressed(ended)} ${over.length ? "" : "disabled"}>Ended</button>${ended ? "" : `<i></i>${openDays.map((day) => `<button data-since="${day}" ${pressed(day === since)}>${dated(day, false)}</button>`).join("")}`}</div></div>
            <div class="ab"><b class="down">${down} Behind</b><b class="up">${up} Ahead</b></div><div class="fld" style="aspect-ratio: ${wide} / ${half * 2}"><i class="lose" style="left: 0; width: ${zero}%"></i><i class="gain" style="left: ${zero}%; right: 0"></i><u style="left: ${zero}%"></u>${placed.map(({ one, x: across, y }) => `<button data-one="${one.id}" class="dot ${one.kind}" ${pressed(one === here)} style="left: ${(across / wide) * 100}%; top: ${((half + y) / (half * 2)) * 100}%; width: ${(size / wide) * 100}%" aria-label="${safe(one.name)} ${fine(one.result)}">${logo(one)}</button>`).join("")}</div><div class="tk">${(phone() ? [-0.5, -0.1, 0.1, 0.5] : [-0.75, -0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5, 0.75]).map((value) => `<span style="left: ${(x(value) / wide) * 100}%">${signed(value)}</span>`).join("")}</div>
            ${here ? `<div class="one">${logo(here)}<div class="w1"><b>${home(here, safe(here.name))}</b><small>${tag(here)} ${left(here)}</small></div><strong class="${tone(here.result)}">${fine(here.result)}</strong><div class="f"><small>Contract</small><b>${exact(here.price)} → ${exact(here.now)}</b></div>${here.moved === null ? "" : `<div class="f"><small>Share</small><b>${fine(here.moved)}</b></div>`}${road(here)}${odd ? '<small class="odd">The share went the other way. Time left and expected swings also move the price.</small>' : ""}</div>` : ""}</section>
            <section class="card"><div class="hd0"><h2>${ended ? "All That Ended" : `All ${its.length}, by Score`}</h2>${KEY}</div>${list.map((one) => `<div class="lr">${logo(one)}<span class="w1"><b>${safe(one.name)}</b><small>${tag(one)}<span class="sh"> ${need(one) || left(one)}</span></small></span><span class="lo">${left(one)}<small>${need(one)}</small></span><span class="dv lo">${one.result ? `<i class="${one.result > 0 ? "gain" : "lose"}" style="${one.result > 0 ? "left" : "right"}: 50%; width: ${(Math.abs(one.result) / longest) * 50}%"></i>` : ""}</span><b class="${tone(one.result)}">${one.result === null ? "<small>no new price</small>" : fine(one.result)}</b></div>`).join("")}${its.length > list.length ? (member ? `<button class="more" data-whole>Show All ${its.length}</button>` : `<p class="join"><span><b>See All ${its.length}</b>, losers included.</span> <a class="bt dark" href="/account">Create Your Free Account</a></p>`) : ""}</section>
            <p class="end"><b>Too early to judge: ${data.saved} of ${data.needed} days saved.</b> Last traded prices can be hours old. Sellers have the opposite result. Information only, not advice to trade.</p></div>`;
    }

    // ---------------------------------------------------------------- drawing and presses
    const VIEWS = { overview, contracts, stocks, "open-and-ended": past };
    const keyOf = (part) => part && [...part.attributes].filter(({ name }) => name.startsWith("data-")).map(({ name, value }) => `[${name}="${CSS.escape(value)}"]`).join("");
    function draw(place = null) {
        const focused = keyOf(root.activeElement), list = $(".ls")?.scrollTop ?? 0, field = root.activeElement?.matches?.("[data-find]") ? root.activeElement.selectionStart : null;
        for (const button of all(".top [data-tab]")) button.toggleAttribute("aria-current", button.dataset.tab === S.tab);
        $("main").innerHTML = VIEWS[S.tab]();
        if ($(".ls")) $(".ls").scrollTop = list;
        if (focused) { const part = $(focused); part?.focus({ preventScroll: true }); if (field !== null) part?.setSelectionRange(field, field); }
        if (place !== null) scrollTo(0, place);
        if (S.tab === "contracts" && !charts) load(data.closes).then((found) => { charts = found; if (S.tab === "contracts" && drawn.one?.swing) $(".wi").innerHTML = whatIf(drawn.one); }).catch(console.error); // the what-if stands without the candles
    }
    const again = (one) => { $(".wi").innerHTML = whatIf(one); };
    const change = (what) => { Object.assign(S, what); draw(); };
    const step = (what, place = 0) => { go(() => Object.assign(S, what)); draw(place); };
    async function another(day) {
        $("main").inert = true;
        try { await take(day); } catch (error) { console.error(error); $(".day").value = S.day; return; } finally { $("main").inert = false; }
        go(() => Object.assign(S, { day, pick: null, open: null, way: 0, mark: null, shown: 40 }));
        draw();
    }
    const press = {
        tab: (tab) => step({ tab, open: null, stock: null, find: "", shown: 40, whole: false }), contract: (open) => step({ tab: "contracts", open, mark: null, swing: 0, fund: X.find((one) => one.id === open).fund, find: S.tab === "contracts" ? S.find : "" }, phone() ? 0 : S.tab === "contracts" ? scrollY : 0),
        fund: (fund) => change({ fund: Number(fund), pick: null, open: null, stock: null, shown: 40 }), side: (side) => change({ side, pick: null, open: null, shown: 40 }), soon: () => change({ soon: !S.soon, pick: null, open: null, shown: 40 }), way: (way) => change({ way: Number(way) }),
        pick: (pick) => { change({ pick }); if (phone()) $(".an").scrollIntoView({ block: "start", behavior: "smooth" }); },
        go: (where) => step({ tab: "contracts", show: where === "long" ? "long" : "", sort: where === "long" ? "money" : "score", up: false, open: null, find: "", fund: 0, side: "", soon: false }),
        sort: (sort) => change({ up: S.sort === sort && !S.up, sort }), more: () => change({ shown: S.shown + 60 }), swing: (value) => { S.swing = Number(value); again(drawn.one); },
        back: () => { if (S.tab === "contracts") step({ open: null }); else step({ stock: null }); }, stock: (stock) => step({ stock }, phone() ? 0 : scrollY), since: (since) => change({ since, one: null, whole: false }), ended: (ended) => change({ ended: Boolean(ended), one: null, whole: false }), one: (one) => change({ one }), whole: () => change({ whole: true }),
    };
    on(root, "error", ({ target }) => { // a company without a logo shows its ticker
        const its = target.closest?.("i.lg");
        if (its) { its.classList.add("f"); its.textContent = decodeURIComponent(target.src.split("/").pop().replace(".webp", "")); }
    }, true);
    on(root, "click", (event) => {
        if (event.target.closest("#grid")) {
            const box = $("#grid").getBoundingClientRect(), g = drawn.grid, one = drawn.one, x = ((event.clientX - box.left) / box.width) * g.wide, y = ((event.clientY - box.top) / box.height) * g.tall;
            S.mark = { days: Math.max(1, Math.min(one.days, Math.round(((x - g.start) / g.room) * one.days))), share: Math.max(g.low, Math.min(g.high, g.high - ((y - g.top) / (g.tall - g.top - g.foot)) * (g.high - g.low))) };
            return again(one);
        }
        const near = event.target.closest(".fld"); // logos are small on a phone, so the nearest one counts
        if (near && event.clientX) { const [found] = all(".dot", near).map((dot) => { const box = dot.getBoundingClientRect(); return [Math.hypot(event.clientX - box.left - box.width / 2, event.clientY - box.top - box.height / 2), dot]; }).sort((a, b) => a[0] - b[0]); return found && found[0] < 44 ? press.one(found[1].dataset.one) : null; }
        const part = event.target.closest("button, circle[data-contract]");
        for (const [name, run] of Object.entries(press)) if (part && name in part.dataset) return run(part.dataset[name]);
    });
    on(root, "keydown", (event) => {
        const turn = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
        if (event.target.id !== "grid" || !turn) return;
        event.preventDefault();
        const one = drawn.one, mark = marked(one), g = drawn.grid;
        S.mark = { days: Math.max(1, Math.min(one.days, mark.days + turn[0] * Math.max(1, Math.round(one.days / 28)))), share: Math.max(g.low, Math.min(g.high, mark.share + (turn[1] * (g.high - g.low)) / 24)) };
        again(one);
        $("#grid").focus();
    });
    on(root, "input", ({ target }) => { if (!("find" in target.dataset)) return; S.find = target.value; S.shown = 40; $(".rows").innerHTML = S.tab === "stocks" ? stockRows(sums(), null) : rows(listed(), drawn.one); });
    on(root, "change", ({ target }) => { if (target.matches(".day")) another(target.value); else if (target.dataset.set === "show") change({ show: target.value, open: null, shown: 40 }); else if (target.dataset.set === "least") change({ least: Number(target.value), open: null, shown: 40 }); });
    on(window, "popstate", async ({ state }) => { const day = S.day; readAddress(); if (S.day !== day) { await take(S.day); $(".day").value = S.day; } draw(state?.at ?? 0); });
    let small = phone();
    on(window, "resize", () => { if (phone() === small) return; small = phone(); draw(); });
    readAddress();
    $(".day").innerHTML = DAYS.map((day) => `<option value="${day}" ${day === S.day ? "selected" : ""}>${dated(day)}</option>`).join("");
    await take(S.day);
    const asked = X.find((one) => one.id === S.open) ?? (S.stock && X.find((one) => one.ticker === S.stock));
    if (asked) S.fund = asked.fund;
    go();
    draw();
}
