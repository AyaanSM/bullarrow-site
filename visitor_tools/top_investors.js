// Top Investors of the USA as a tool: Overview, Portfolios, Track Record, Compare and Crowded Stocks.
// All figures come from investor_tool.py. Only parts, changes and amounts are worked out here, from the shares and the worth in each report.

const STYLES = "/* top_investors.css */";
const TABS = [["overview", "Overview"], ["portfolios", "Portfolios"], ["track", "Track Record"], ["compare", "Compare"], ["crowded", "Crowded Stocks"]];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const ORDERS = [["", "Popular First"], ["size", "Largest Portfolio"], ["right", "Most Often Right"]];
const DAY = 864e5, YEAR = 365.25 * DAY, QUARTER = 91 * DAY;
const SAME = 0.0005, FAR = 9, STRONG = 0.2; // a change in shares below SAME is none, above FAR it reads 10×+, and from STRONG on the map has the stronger color
const OPEN = { rows: 10, moves: 4, shared: 5 }; // what everybody sees of a longer list
const STEP = 300; // rows that a press adds
const PLAY = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1V11L11 6Z"/></svg>Play', PAUSE = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1H5V11H2ZM7 1H10V11H7Z"/></svg>Pause';

// ---------------------------------------------------------------- sums and words, which the tests run without a page

const safe = (text) => String(text ?? "").replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]).replaceAll("'", "’");
const inHundred = ([all, won]) => Math.round(won / all * 100);
const change = (value) => { const whole = Math.round(Math.abs(value) * 100); return `${whole ? (value > 0 ? "+" : "−") : ""}${whole.toLocaleString("en-US")}%`; };
const finer = (value) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value * 100).toFixed(1)}%`;
const part = (weight) => (weight < SAME ? "<0.1%" : `${(weight * 100).toFixed(1)}%`), rough = (weight) => `${(weight * 100).toFixed(weight < 0.0995 ? 1 : 0)}%`;
/** 1,234,567 as 1.2M. */
function short(value) {
    const size = Math.abs(value), [by, letter] = size >= 999.5e6 ? [1e9, "B"] : size >= 999.5e3 ? [1e6, "M"] : size >= 999.5 ? [1e3, "K"] : [1, ""];
    return `${(size / by).toFixed(size / by < 99.95 && by > 1 ? 1 : 0).replace(/\.0$/, "")}${letter}`;
}
const dollars = (value) => `$${short(value)}`, price = (value) => `$${value >= 1000 ? Math.round(value).toLocaleString("en-US") : value.toFixed(2)}`;
const quarterOf = (day) => `Q${Math.ceil(Number(day.slice(5, 7)) / 3)} ${day.slice(0, 4)}`;
const dayOf = (day) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8))}, ${day.slice(0, 4)}`, longDay = (day) => `${LONG[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8))}, ${day.slice(0, 4)}`;
const monthsOf = (day, names = MONTHS) => { const last = Number(day.slice(5, 7)); return `${names[last - 3]} to ${names[last - 1]} ${day.slice(0, 4)}`; };
const percent = (size) => (size < 0.01 ? "<1%" : `${Math.round(size * 100 - 1e-6).toLocaleString("en-US")}%`);

/** What was done with a stock: [green or red, words]. moved is the change in shares as a fraction, "n" for a new one, -1 for all sold, null for unknown. */
function did(moved) {
    if (moved === null || moved === undefined) return ["", "–"];
    if (moved === "n") return ["good", "New"];
    if (Math.abs(moved) <= SAME) return ["", "No change"];
    if (moved === -1) return ["bad", "Sold All"];
    return moved > 0 ? ["good", moved > FAR ? "10×+ More" : `${percent(moved)} More`] : ["bad", `${percent(-moved)} Less`];
}
const arrow = (moved) => (moved === "n" ? "New" : !moved || Math.abs(moved) <= SAME ? "" : moved > FAR ? "▲ 10×+" : `${moved > 0 ? "▲" : "▼"} ${percent(Math.abs(moved))}`);
const tint = (moved) => (moved === "n" ? "g2" : !moved || Math.abs(moved) <= SAME ? "" : moved > 0 ? (moved >= STRONG ? "g2" : "g1") : moved <= -STRONG ? "r2" : "r1");

/** Where each tile stands on a map of some size. Every tile gets x, y, w and h, and its area is its part of the whole. */
function laid(items, wide, high) {
    const total = items.reduce((sum, item) => sum + item.size, 0), rest = items.map((item) => ({ ...item, area: item.size / total * wide * high })), out = [];
    let x = 0, y = 0, w = wide, h = high;
    while (rest.length) {
        const side = Math.min(w, h);
        let count = 1, best = Infinity;
        for (let some = 1; some <= rest.length; some += 1) { // as many in a row as keep the tiles near to squares
            const thick = rest.slice(0, some).reduce((sum, item) => sum + item.area, 0) / side, worst = Math.max(...rest.slice(0, some).map((item) => Math.max(thick * thick / item.area, item.area / (thick * thick))));
            if (worst > best) break;
            best = worst;
            count = some;
        }
        const row = rest.splice(0, count), thick = row.reduce((sum, item) => sum + item.area, 0) / side;
        let along = 0;
        for (const item of row) {
            const length = item.area / thick;
            out.push(w >= h ? { ...item, x, y: y + along, w: thick, h: length } : { ...item, x: x + along, y, w: length, h: thick });
            along += length;
        }
        if (w >= h) { x += thick; w -= thick; } else { y += thick; h -= thick; }
    }
    return out;
}

/** An investor's file as holdings that can be asked about any report: {days, start, last, rows(at), of(id), ...}. */
function portfolio(file) {
    const held = file.held.map(([id, first, shares, worth]) => ({ id, first, shares, worth })), byId = new Map(held.map((one) => [one.id, one]));
    const sharesAt = (one, at) => one.shares[at - one.first] ?? 0, worthAt = (one, at) => (one.worth[at - one.first] ?? 0) * 1000;
    /** The change in shares in one report, and what that was worth at the price of its last day, or of the last day before if all was sold. */
    function moved(one, at) {
        if (!at) return [null, 0];
        const now = sharesAt(one, at), before = sharesAt(one, at - 1);
        if (!now && !before) return [null, 0];
        const fraction = before ? now / before - 1 : "n";
        if (fraction !== "n" && Math.abs(fraction) <= SAME) return [0, 0];
        return [fraction, (now - before) * (now ? worthAt(one, at) / now : worthAt(one, at - 1) / before)];
    }
    /** Everything in one report, the largest first, and below it what was sold completely. */
    function rows(at) {
        const out = [];
        for (const one of held) {
            const shares = sharesAt(one, at), [fraction, amount] = moved(one, at);
            if (shares || fraction === -1) out.push({ id: one.id, shares, worth: worthAt(one, at), weight: worthAt(one, at) / file.total[at], moved: fraction, amount });
        }
        return out.sort((a, b) => b.worth - a.worth || a.amount - b.amount);
    }
    return { ...file, held, byId, sharesAt, worthAt, moved, rows, last: file.days.length - 1 };
}

/** Every buy and sale of one stock: [{at, day, shares, moved, price}], with the quarter's average price where we have it. average is {day: price}. */
function trades(own, one, average) {
    const out = [];
    for (let at = 1; at <= own.last; at += 1) {
        const now = own.sharesAt(one, at), before = own.sharesAt(one, at - 1), fraction = before ? now / before - 1 : now ? "n" : 0;
        if (fraction !== "n" && Math.abs(fraction) <= SAME) continue;
        out.push({ at, day: own.days[at], shares: now - before, moved: fraction, price: average[own.days[at]] ?? (now ? own.worthAt(one, at) / now : own.worthAt(one, at - 1) / before) });
    }
    return out;
}

/** What two portfolios have in common: {both: [[id, part of a, part of b]], onlyA, onlyB, same}. Each is {id: [part, change]}. */
function shared(a, b) {
    const both = Object.keys(a).filter((id) => b[id]).map((id) => [id, a[id][0], b[id][0]]).sort((p, q) => Math.min(q[1], q[2]) - Math.min(p[1], p[2])), only = (x, y) => Object.keys(x).filter((id) => !y[id]).sort((p, q) => x[q][0] - x[p][0]);
    return { both, onlyA: only(a, b), onlyB: only(b, a), same: both.reduce((sum, [, p, q]) => sum + Math.min(p, q), 0) };
}

// ---------------------------------------------------------------- the page

export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".investortool")) return;
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "investortool";
    root.innerHTML = `<style>${STYLES}</style><header class="top"><h1>Top Investors</h1><nav aria-label="Parts of Top Investors">${TABS.map(([key, name]) => `<button data-tab="${key}">${name}</button>`).join("")}</nav></header><main><p class="empty">Loading the portfolios …</p></main><div class="tip" hidden></div>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.investortool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.investortool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.investortool) :is(#page, #page :has(.investortool)) > :not(:has(.investortool), [data-part], .investortool, .st-key-block_yours, :has(> .st-key-block_yours)) {display: none;} .block-container:has(.investortool):not([data-part-of=overview]) .st-key-block_yours {display: none !important;} .block-container:has(.investortool) .st-key-block_yours {box-sizing: border-box; width: calc(100% - 3rem); max-width: calc(1360px - 3rem); margin: 0 auto 1.5rem;} .block-container:has(.investortool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;} @media (max-width: 800px) {.block-container:has(.investortool) .st-key-block_yours {width: calc(100% - 1.5rem);}}" }));
    const loads = {}, load = (address) => (loads[address] ??= fetch(address).then((answer) => { if (!answer.ok) throw new Error(`${address}: ${answer.status}`); return answer.json(); }).catch((error) => { delete loads[address]; throw error; }));
    const begin = () => load(data.main).then((figures) => tool(data, figures, host, root, load)).catch((error) => {
        console.error(error);
        root.querySelector("main").innerHTML = '<p class="empty">The portfolios didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("main button").onclick = begin;
    });
    begin();
}

function tool(data, D, host, root, load) {
    const $ = (what, from = root) => from.querySelector(what), phone = () => innerWidth <= 800;
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const kept = !data.locked || document.documentElement.dataset.account === "in" ? document.querySelector("[data-investor-files]")?.dataset.investorFiles : null;
    const member = kept ? JSON.parse(kept) : null; // worker.js sends these addresses only to people with an account
    const P = D.people, KEYS = Object.keys(P), NEW = D.quarter, END = D.days.length - 1, COUNTED = D.counted[END], crowds = D.crowded.map(([id, name, since, page, owners, bought, sold]) => ({ id, name, since, page, owners, bought, sold }));
    const rate = (key, years = 1) => P[key].beat[years === 1 ? 0 : 1], ranked = (years = 1) => KEYS.filter((key) => rate(key, years)[0] >= D.rated).sort((a, b) => rate(b, years)[1] / rate(b, years)[0] - rate(a, years)[1] / rate(a, years)[0] || rate(b, years)[0] - rate(a, years)[0]);
    const RANKED = ranked(), FIRST = RANKED.find((key) => D.famous.includes(key)) ?? D.famous[0], since = dayOf(NEW).replace(/, \d+$/, ""), COMPARED = D.alike.order.slice().sort((a, b) => P[a].name.localeCompare(P[b].name));
    const BASE = location.pathname.replace(/\/top-investors.*$/, "/top-investors");
    const files = {}; // {investor: portfolio()} of those that were loaded
    let stocks = D.stocks, every = null, firms = null; // crowds of single stocks, those of all stocks for members, and the other firms

    // ---------------------------------------------------------------- what is on the screen, which the address holds as well
    const fresh = () => ({ stock: null, quarter: null, years: 1, all: false, rows: 0, list: "all", more: false, tall: false, buys: false, lock: false });
    const S = { tab: "overview", who: FIRST, other: null, ...fresh(), kind: "popular", order: "", find: "", span: "All", inside: null };
    function address() {
        const asked = new URLSearchParams();
        if (S.tab === "portfolios" && !S.stock && !S.quarter) return `${BASE}/investor-${S.who}`; // the finished file of each investor
        if (S.tab !== "overview") asked.set("tab", S.tab);
        if (["portfolios", "track", "compare"].includes(S.tab)) asked.set("investor", S.who);
        if (S.tab === "compare" && S.other) asked.set("with", S.other);
        if (["portfolios", "crowded"].includes(S.tab) && S.stock) asked.set("of", S.stock);
        if (S.tab === "portfolios" && S.quarter) asked.set("quarter", S.quarter);
        if (S.tab === "track" && S.years === 3) asked.set("after", "3");
        return `${BASE}${asked.size ? `?${asked}` : ""}`;
    }
    function readAddress() {
        const asked = new URLSearchParams(location.search), tab = asked.get("tab"), who = location.pathname.match(/\/investor-([a-z0-9-]+)$/)?.[1] ?? asked.get("investor"), other = asked.get("with"), list = asked.get("list");
        Object.assign(S, fresh(), { tab: TABS.some(([key]) => key === tab) ? tab : list === "together" || list === "owners" || /\/list-(together|owners)$/.test(location.pathname) ? "crowded" : P[who] ? "portfolios" : "overview", stock: asked.get("of"), quarter: asked.get("quarter"), years: asked.get("after") === "3" ? 3 : 1 });
        if (P[who]) S.who = who;
        S.other = P[other] ? other : null;
    }
    const mark = { investors: true }, keep = () => history.replaceState({ ...history.state, ...mark }, "", address());
    const alter = (more) => { Object.assign(S, more); keep(); draw(); };
    const step = (more) => { // a step that Back undoes
        history.replaceState({ ...history.state, ...mark, at: scrollY }, "");
        Object.assign(S, fresh(), more);
        history.pushState({ ...history.state, at: 0 }, "", address());
        draw(0);
    };

    // ---------------------------------------------------------------- pieces
    const pressed = (is) => `aria-pressed="${Boolean(is)}"`, sign = (value) => (value > 0 ? "up" : value < 0 ? "down" : "");
    const letters = (name) => safe(String(name).replace(/[^\p{L}\p{N} ]/gu, "").slice(0, 2));
    const logo = (id, name, page, more = "") => `<i class="lg ${more}" data-letters="${letters(name)}">${page ? `<img src="/logos/${encodeURIComponent(id.replace(/[^A-Za-z0-9.-]/g, "_"))}.webp" alt="" loading="lazy">` : letters(name)}</i>`;
    const face = (key, more = "") => `<img class="fc ${more}" src="/logos/investors/${key}.webp" alt="" loading="lazy">`;
    const pills = (choices, now, name) => `<div class="pl">${choices.map(([key, text]) => `<button data-${name}="${key}" ${pressed(String(key) === String(now))}>${text}</button>`).join("")}</div>`;
    const bar = ([all, won]) => `<span class="tk"><i class="${won / all > 0.5 ? "won" : ""}" style="width: ${inHundred([all, won])}%"></i><u></u></span>`;
    const firm = (key) => (P[key].old ? `Last report: ${monthsOf(P[key].old).replace(/^.* to /, "")}` : safe(P[key].firm));
    const join = (title, text) => `<div class="join"><span><b>${title}</b><small>${text}</small></span><span><a class="bt dark" href="/account">Create Your Free Account</a><small>Opening an account is free. No card needed.</small></span></div>`;
    const choose = (keys, now, name, label, more = "") => `<select class="${more}" data-set="${name}" aria-label="${label}">${keys.map((key) => `<option value="${key}" ${key === now ? "selected" : ""}>${safe(P[key].name)}</option>`).join("")}</select>`;
    const credit = (...keys) => keys.map((key) => D.credits[key]).filter(Boolean).map((text) => `${safe(text).replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')} `).join("");
    const end = (first = "") => `<p class="end">${first} From the reports that investors with $100 million or more in US stocks send to the SEC, newest for ${longDay(NEW)}. Next ones by ${longDay(D.due)}. Prices through ${longDay(D.day)}. Information only, not advice to buy, sell or hold anything. <a href="/methodology">How It Works</a> · <a href="/terms">Disclaimer and Terms</a></p>`;
    const real = "Large buys are measured without dividends, and the other changes with them. This is not their real return, as we can’t see what they paid or when they sold.";
    const nameIn = (own, id) => own.names[id]?.[0] ?? id, logoIn = (own, id, more) => logo(id, nameIn(own, id), own.names[id]?.[2], more);
    const wait = '<p class="empty">Loading …</p>';

    /** The portfolio of an investor, or null while it loads. The page is drawn again when it is there. */
    function held(key) {
        if (files[key]) return files[key];
        load(member?.whole[key] ?? data.open[key]).then((file) => { files[key] = portfolio(file); if (host.isConnected && [S.who, S.other].includes(key)) draw(); }).catch(failed);
        return null;
    }
    function failed(error) {
        console.error(error);
        if (host.isConnected) for (const place of root.querySelectorAll(".empty")) place.innerHTML = 'This didn’t load. Check your connection. <button class="link" data-again>Try Again</button>';
    }

    /** Draws a map into a box, moving the tiles that are there already. items are [{id, name, page, weight, moved}]. */
    function paintMap(box, items, high, least, chosen) {
        const total = items.reduce((sum, item) => sum + item.weight, 0), shown = items.filter((item, at) => at < 4 || item.weight / total >= least), there = new Map([...box.children].map((tile) => [tile.dataset.stock, tile]));
        box.style.height = `${high}px`;
        for (const item of laid(shown.map((one) => ({ ...one, size: one.weight })), box.clientWidth + 3, high + 3)) {
            const tile = there.get(item.id) ?? box.appendChild(Object.assign(document.createElement("button"), { type: "button" })), { w, h } = item, moved = arrow(item.moved), big = w > 74 && h > 84;
            there.delete(item.id);
            tile.dataset.stock = item.id;
            tile.className = `${tint(item.moved)} ${item.id === chosen ? "on" : ""}`;
            tile.style.cssText = `left:${item.x.toFixed(1)}px;top:${item.y.toFixed(1)}px;width:${Math.max(1, w - 3).toFixed(1)}px;height:${Math.max(1, h - 3).toFixed(1)}px`;
            tile.dataset.tip = `${item.name}|${part(item.weight)} of the portfolio${moved ? `, ${moved.replace("▲", "bought").replace("▼", "sold").replace("New", "new")}` : ""}`;
            tile.setAttribute("aria-label", `${item.name}, ${part(item.weight)}`);
            const inside = `${w > 34 && h > 34 ? logo(item.id, item.name, item.page) : ""}${big ? `<b>${safe(item.name)}</b>` : ""}${w > 42 && h > 60 ? `<span>${rough(item.weight)}</span>` : ""}${big && moved && h > 100 ? `<small>${moved}</small>` : ""}`;
            if (tile.inside !== inside) { tile.innerHTML = inside; tile.inside = inside; }
        }
        for (const tile of there.values()) tile.remove();
        return [shown.length, shown.reduce((sum, item) => sum + item.weight, 0)];
    }

    // ---------------------------------------------------------------- Overview
    const trade = (one, label) => (one ? `<span class="mv" data-label="${label}">${logo(one[0], one[1], one[4])}<span><b>${safe(one[1])}</b><small><em class="${label === "Bought" ? "up" : "down"}">${label === "Bought" ? "+" : "−"}${dollars(one[2])}</em><s>, ${one[3]}</s></small></span></span>` : `<span class="mv none" data-label="${label}">None</span>`);
    function result(key) {
        const [all, won] = rate(key);
        return !all ? '<span class="rb"><small>No large buys</small></span>' : all < D.rated ? `<span class="rb"><span>${won} of ${all}</span><small>Too few to rate</small></span>` : `<span class="rb"><b>${won} of ${all}</b>${bar([all, won])}</span>`;
    }
    function panel(key) {
        const one = P[key], [all, won] = rate(key);
        return `<div class="w">${face(key, "xl")}<div><h2>${safe(one.name)}</h2><small>${firm(key)}</small></div></div>
            <div class="q"><span>Portfolio</span><div><b>${dollars(one.value)}</b><small>${one.count.toLocaleString("en-US")} holdings</small></div></div>
            <div class="tmh"><b>What They Own</b><p class="key"><span><i class="g1"></i>Bought</span><span><i class="r1"></i>Sold</span></p></div><div class="tmp" data-small="${key}"></div>
            <div class="q"><span>Large new buys</span><div>${all >= D.rated ? `<b>${won} of ${all} beat the S&amp;P 500</b><small>${inHundred([all, won])} in 100 after a year. All investors: ${inHundred(D.rates.all[0])}.</small>` : all ? `<b>${won} of ${all} beat the S&amp;P 500</b><small>Too few to judge.</small>` : "<b>None yet</b><small>No new buy made up 2% of the portfolio.</small>"}</div></div>
            <div class="q"><span>Stocks since ${since}</span><div>${one.since === null ? "<b>Not known</b><small>We lack some of the prices.</small>" : `<b class="${sign(one.since)}">${finer(one.since)}</b><small>S&amp;P 500: ${finer(D.market)}</small>`}</div></div>
            <div class="bts"><button class="bt dark" data-open="${key}">See Full Portfolio</button>${all ? `<button class="bt" data-record="${key}">Track Record</button>` : ""}</div>`;
    }
    function listed() {
        const word = S.find.trim().toLowerCase(), right = new Map(RANKED.map((key, at) => [key, at]));
        const some = word ? KEYS.filter((key) => `${P[key].name} ${P[key].firm} ${P[key].short}`.toLowerCase().includes(word)) : S.kind === "popular" ? D.famous.slice() : KEYS.filter((key) => P[key].kinds.includes(S.kind));
        return S.order === "size" ? some.sort((a, b) => P[b].value - P[a].value) : S.order === "right" ? some.sort((a, b) => (right.get(a) ?? 999) - (right.get(b) ?? 999)) : some;
    }
    function people() {
        const all = listed(), most = phone() ? 8 : 12, shown = S.all || S.find ? all : all.slice(0, most), others = S.find.trim().length > 1 ? found(S.find) : [];
        return `<div class="ih"><span>Press one</span><span>Largest Buy<br>${monthsOf(NEW)}</span><span>Largest Sale<br>${monthsOf(NEW)}</span><span>Portfolio</span><span>Large Buys That Beat the S&amp;P 500</span></div>
            ${shown.map((key) => { const now = phone() ? key === S.inside : key === S.who; return `<button class="ir" data-who="${key}" ${pressed(now)}><span class="nm">${face(key)}<span><b>${safe(P[key].name)}</b><small>${firm(key)}<span class="sh">, ${dollars(P[key].value)}</span></small></span></span>${trade(P[key].buy, "Bought")}${trade(P[key].sell, "Sold")}<span class="pf">${dollars(P[key].value)}</span>${result(key)}</button>${now && phone() ? `<div class="inside">${panel(key)}</div>` : ""}`; }).join("")}
            ${S.find && !all.length && !others.length ? `<p class="hint">${firms || !data.firms ? "Nobody by this name." : "Searching the other firms …"}</p>` : ""}${others.length ? `<div class="of"><b>Other Firms That Report to the SEC</b>${others.map(([key, name, city]) => `<a href="${BASE}?firm=${encodeURIComponent(key)}"><b>${safe(name)}</b><small>${safe(city)}</small></a>`).join("")}</div>` : ""}
            ${S.find ? "" : `<p class="hint">Line on the bars: half of the buys.</p>${all.length > most ? `<button class="bt wide" data-all>${S.all ? "Show Fewer" : `Show All ${all.length}`}</button>` : ""}`}`;
    }
    function found(text) { // among the other firms, those that start with it first
        if (!firms) return [];
        const words = text.trim().toLowerCase().split(/\s+/), starts = (name) => name.toLowerCase().startsWith(words[0]);
        return firms.filter(([, name]) => words.every((word) => name.toLowerCase().includes(word))).sort((a, b) => starts(b[1]) - starts(a[1])).slice(0, 8);
    }
    function overview() {
        const apart = crowds.slice().sort((a, b) => b.bought - b.sold - a.bought + a.sold), most = Math.max(...crowds.map((one) => Math.max(one.bought, one.sold))), moves = [...apart.slice(0, 3), ...apart.slice(-3)], above = RANKED.filter((key) => rate(key)[1] / rate(key)[0] > 0.5).length;
        const copied = D.copied, paid = copied.filter((row) => row.bought > row.market).length, better = copied.filter((row) => row.sold > row.bought).length;
        const person = (key) => `<button data-record="${key}">${face(key, "s")}<b>${safe(P[key].name)}</b>${bar(rate(key))}<b>${inHundred(rate(key))}</b></button>`;
        return `<div class="in1"><p class="lead"><b>Only ${inHundred(D.rates.ours[0])} in 100 large buys by top investors beat the S&amp;P 500 a year later.</b> For any stock that investors own, it is ${inHundred(D.rates.any[0])}.</p>
            <div class="ov"><section class="card"><div class="hd0"><h2>What Top Investors Bought and Sold</h2><select data-set="order" aria-label="Order">${ORDERS.map(([key, name]) => `<option value="${key}" ${key === S.order ? "selected" : ""}>${name}</option>`).join("")}</select><input type="search" data-find="people" value="${safe(S.find)}" placeholder="Find an investor or firm" aria-label="Find an investor or firm" autocomplete="off"></div>
            ${pills([["popular", "Popular"], ["all", `All ${KEYS.length}`], ...D.kinds], S.find ? "" : S.kind, "kind")}<div class="people">${people()}</div></section><section class="card as">${panel(S.who)}</section></div>
            <div class="three"><section class="card"><h2>Who Was Right Most Often?</h2><p class="big">${above} of ${RANKED.length}<small>had more than half right</small></p><div class="wr">${RANKED.slice(0, 3).map(person).join("")}<small>The lowest two</small>${RANKED.slice(-2).map(person).join("")}</div><button class="bt" data-tab="track">See the Track Record</button></section>
            <section class="card"><h2>What Most of Them Did</h2><div class="dvg"><p><span></span><span>Sold</span><span>Bought</span></p>${moves.map((one) => `<button data-crowd="${one.id}"><span>${logo(one.id, one.name, one.page)}<b>${safe(one.name)}</b></span>${sides(one, most)}</button>`).join("")}</div><button class="bt" data-tab="crowded">See Crowded Stocks</button></section>
            ${copied.length ? `<section class="card"><h2>Did Copying Them Pay?</h2><p class="big">${paid} of ${copied.length}<small>quarters beat the S&amp;P 500</small></p><table class="cp"><thead><tr><th scope="col">Copied From</th><th scope="col">They Bought</th><th scope="col">They Sold</th><th scope="col">S&amp;P</th></tr></thead><tbody>${copied.map((row) => `<tr><th scope="row">${dayOf(row.day)}</th><td class="${sign(row.bought)}">${finer(row.bought)}</td><td class="${sign(row.sold)}">${finer(row.sold)}</td><td>${finer(row.market)}</td></tr>`).join("")}</tbody></table><p>The ${D.most} stocks that most of them bought or sold, until today. ${better === copied.length ? "What they sold did better each time. " : ""}${copied.length < 12 ? `Only ${copied.length} quarters, so it proves little.` : ""}</p></section>` : ""}</div>
            <section class="card know"><div><h3>Up to 45 Days Late</h3><p>They may have traded since.</p></div><div><h3>Only Part of the Picture</h3><p>Cash and bets against stocks are missing.</p></div><div><h3>Picked Because They Are Famous</h3><p>That makes their past look better.</p></div></section>${end(credit(S.who) + real)}</div>`;
    }
    const sides = (one, most) => `<i class="l"><em>${one.sold}</em><u style="width: ${one.sold / most * 100}%"></u></i><i class="r"><u style="width: ${one.bought / most * 100}%"></u><em>${one.bought}</em></i>`;
    function smallMaps() {
        for (const box of root.querySelectorAll("[data-small]")) if (box.clientWidth) paintMap(box, P[box.dataset.small].tiles.map(([id, name, weight, moved]) => ({ id, name, weight, moved, page: /^[A-Z]/.test(id) })), phone() ? 250 : 470, phone() ? 0.024 : 0.014, null);
    }

    // ---------------------------------------------------------------- Portfolios
    let playing = 0, charts = {};
    const atNow = (own) => { const at = own.days.indexOf(S.quarter); return at < own.start ? own.last : at; };
    const isNewest = (own, at) => at === own.last && own.days[at] === NEW;
    function chartOf(id) { // undefined while it loads, null where there is none
        if (id in charts) return charts[id];
        const file = D.charts.find(([first, last]) => first <= id && id <= last);
        if (!file) return (charts[id] = null);
        load(file[2]).then((all) => { charts[id] = all[id] ?? null; if (host.isConnected) draw(); }).catch(failed);
        return undefined;
    }
    /** The stock below the holdings: the one in the address, or the largest that has prices of ours. */
    const picked = (own) => (own.byId.has(S.stock) ? S.stock : own.open.find((id) => D.charts.some(([first, last]) => first <= id && id <= last) && own.names[id]?.[2]) ?? own.open[0]);
    const stop = () => { clearInterval(playing); playing = 0; if ($("[data-play]")) $("[data-play]").innerHTML = PLAY; };
    function play(own) {
        if (playing) { stop(); return keep(); }
        if (atNow(own) === own.last) S.quarter = own.days[own.start];
        S.rows = 0;
        paint(own);
        $("[data-play]").innerHTML = PAUSE;
        playing = setInterval(() => {
            if (!host.isConnected || S.tab !== "portfolios") return stop();
            const at = atNow(own) + 1;
            S.quarter = at >= own.last ? null : own.days[at];
            paint(own);
            if (at >= own.last) { stop(); keep(); }
        }, matchMedia("(prefers-reduced-motion: reduce)").matches ? 900 : 550);
    }
    function portfolios() {
        const key = S.who, one = P[key], own = held(key), [all, won] = rate(key), row = D.famous.includes(key) ? D.famous : [key, ...D.famous];
        const faces = `<div class="fcs">${row.map((each) => `<button data-open="${each}" ${pressed(each === key)}>${face(each, "l")}<span>${safe(P[each].name)}</span></button>`).join("")}</div>`;
        if (!own) return `<div class="in1">${faces}<section class="card">${wait}</section></div>`;
        const years = own.days.slice(own.start).map((day, at) => [day, at]).filter(([day]) => day.slice(5, 7) === "03" && (!phone() || Number(day.slice(0, 4)) % 2 === 0)), width = Math.max(1, own.last - own.start);
        return `<div class="in1">${faces}<section class="card"><div class="ph0"><div>${choose(KEYS.slice().sort((a, b) => P[a].name.localeCompare(P[b].name)), key, "who", "Investor", "named")}<small>${firm(key)}</small></div><div class="st4"><div><b id="worth"></b><span>portfolio</span></div><div><b id="ten"></b><span>in the ten largest</span></div><div><b class="${sign(one.since)}">${one.since === null ? "n/a" : finer(one.since)}</b><span>stocks since ${since}</span></div>${all ? `<button data-record="${key}"><b>${won} of ${all}</b><span>large buys beat the S&amp;P 500</span></button>` : "<div><b>None</b><span>large new buys</span></div>"}</div></div>
            <div class="tmh"><h3><span id="title"></span> <small id="when"></small></h3><p class="key"><span><i class="g1"></i>Bought</span><span><i class="r1"></i>Sold that quarter, stronger from 20%</span><span><i class="g0"></i>No change</span></p></div><div class="tmp" id="map"></div>
            ${own.last > own.start ? `<div class="sl"><button class="bt" data-play>${PLAY}</button><div><input type="range" id="range" min="${own.start}" max="${own.last}" value="${atNow(own)}" aria-label="Quarter"><div class="yr">${years.map(([day, at]) => `<span style="left: ${at / width * 100}%">${day.slice(0, 4)}</span>`).join("")}</div></div><button class="bt" data-newest id="newest" hidden>Back to Newest</button></div>` : ""}<p class="m" id="said"></p></section>
            <section class="card"><div class="hd0 flat"><h2><span id="list"></span> <small id="then"></small></h2><div id="lists"></div></div><div id="rows"></div></section>${oneStock(own)}${end(`${credit(key)}Our records start in December 2016. The reports show the shares on the last day of each quarter, not the day or price of a trade. Marks stand at the quarter’s average price. Corrected for splits. Amounts in All Holdings use the price at the quarter’s end. The portfolio leaves out options, bonds, cash and most foreign stocks.`)}</div>`;
    }
    /** What changes with the quarter: the map, the figures above it and the list of holdings. */
    function paint(own) {
        const at = atNow(own), day = own.days[at], newest = isNewest(own, at), rows = own.rows(at), now = rows.filter((row) => row.shares), chosen = picked(own), count = own.count[at], [bought, sold, gone] = own.did[at], view = (id) => ({ name: nameIn(own, id), page: own.names[id]?.[2] });
        const [shown, sum] = paintMap($("#map"), now.slice(0, 24).map((row) => ({ id: row.id, ...view(row.id), weight: row.weight, moved: row.moved })), phone() ? 360 : 350, phone() ? 0.02 : 0.0055, chosen);
        $("#title").textContent = newest ? "What They Own" : "What They Owned";
        $("#when").textContent = `On ${dayOf(day)}`;
        $("#said").textContent = count > shown ? `The ${shown} largest of ${count.toLocaleString("en-US")} holdings, ${sum > 0.99 ? "over 99" : Math.round(sum * 100)}% of the money.` : `${count} holding${count === 1 ? "" : "s"}.`;
        $("#worth").textContent = dollars(own.total[at]);
        $("#ten").textContent = `${Math.round(now.slice(0, 10).reduce((total, row) => total + row.weight, 0) * 100)}%`;
        if ($("#range")) {
            $("#range").value = at;
            $("#range").setAttribute("aria-valuetext", longDay(day));
            $("#range").style.setProperty("--part", `${(at - own.start) / (own.last - own.start) * 100}%`);
            $("#newest").hidden = at === own.last;
        }
        const list = S.list === "bought" ? rows.filter((row) => row.amount > 0) : S.list === "sold" ? rows.filter((row) => row.amount < 0) : rows, sorted = S.list === "all" ? list : list.slice().sort((a, b) => Math.abs(b.amount) - Math.abs(a.amount));
        const whole = S.list === "bought" ? bought : S.list === "sold" ? sold : count + gone, few = phone() ? 10 : 12, most = own.whole ? (S.rows || few) : S.list === "all" ? OPEN.rows : OPEN.moves, cut = (own.whole || S.list !== "all" ? sorted : sorted.filter((row) => row.shares)).slice(0, most), widest = now[0]?.weight ?? 1;
        $("#list").textContent = S.list === "bought" ? "What They Bought" : S.list === "sold" ? "What They Sold" : newest ? "All Holdings" : "All Holdings Then";
        $("#then").textContent = S.list === "all" ? `On ${dayOf(day)}` : monthsOf(day);
        $("#lists").innerHTML = pills([["all", `All ${count.toLocaleString("en-US")}`], ["bought", `Bought ${bought.toLocaleString("en-US")}`], ["sold", `Sold ${sold.toLocaleString("en-US")}`]], S.list, "list");
        let parted = false;
        const body = cut.map((row) => {
            const [kind, text] = did(row.moved), then = newest ? own.names[row.id]?.[1] : null, name = nameIn(own, row.id), line = S.list === "all" && !row.shares && !parted;
            parted ||= line;
            return `${line ? `<tr class="sep"><td colspan="7">Sold All, ${monthsOf(day)}</td></tr>` : ""}<tr data-stock="${safe(row.id)}" class="${row.id === chosen ? "on" : ""}"><th scope="row"><button>${logoIn(own, row.id)}<span><b>${safe(name)}</b><small class="sh">${text}</small></span></button></th><td><span class="wb"><i><u style="width: ${row.weight / widest * 100}%"></u></i>${row.shares ? part(row.weight) : "0%"}</span></td><td>${row.shares ? dollars(row.worth) : "$0"}</td><td class="lo">${row.shares ? short(row.shares) : "0"}</td><td class="lo">${kind ? `<span class="tag ${kind}">${text}</span>` : `<span class="m">${text}</span>`}</td><td class="${sign(row.amount)}">${row.amount ? `${row.amount > 0 ? "+" : "−"}${dollars(row.amount)}` : "–"}</td>${newest ? `<td class="lo">${then === null || then === undefined || !row.shares ? "–" : change(then)}</td>` : ""}</tr>`;
        }).join("");
        const more = !own.whole ? (whole > cut.length ? join(`See All ${whole.toLocaleString("en-US")}`, `Every holding, buy and sale of ${safe(P[S.who].name)}, in every quarter since December 2016.`) : "") : sorted.length > few ? `<p class="more">${S.rows < sorted.length ? `<button class="bt" data-rows="${Math.max(STEP, S.rows + STEP)}">${!S.rows && sorted.length <= STEP ? (S.list === "all" && gone ? `Show All ${count}, and ${gone} Sold Completely` : `Show All ${whole}`) : `Show ${Math.min(STEP, sorted.length - S.rows)} ${S.rows ? "More" : `of ${sorted.length.toLocaleString("en-US")}`}`}</button>` : ""}${S.rows ? '<button class="bt" data-rows="0">Show Fewer</button>' : ""}</p>` : "";
        $("#rows").innerHTML = `${cut.length ? `<table class="g ht"><thead><tr><th scope="col">Stock</th><th scope="col">Part of Portfolio</th><th scope="col">Amount</th><th scope="col" class="lo">Shares</th><th scope="col" class="lo">What They Did</th><th scope="col">Bought or Sold</th>${newest ? `<th scope="col" class="lo">Price Since ${since}</th>` : ""}</tr></thead><tbody>${body}</tbody></table>` : `<p class="m">${at ? "None that quarter." : "Our first report, so there is nothing to compare it with."}</p>`}${more}`;
    }
    function oneStock(own) {
        const id = picked(own), one = own.byId.get(id), name = nameIn(own, id), locked = !own.whole && !own.open.includes(id), title = (text) => `<div class="w hh">${logoIn(own, id, "xl")}<div>${text}</div>${stockList(own, id)}</div>`;
        if (locked) return `<section class="card" id="one">${title(`<h2>${safe(name)}</h2>`)}${join(`See Every Buy and Sale of ${safe(name)}`, "With the share price, back to December 2016.")}</section>`;
        const chart = chartOf(id);
        if (chart === undefined) return `<section class="card" id="one">${title(`<h2>${safe(name)}</h2>`)}${wait}</section>`;
        const average = {};
        if (chart) D.days.forEach((day, at) => { if (chart.a[at]) average[day] = chart.a[at]; });
        const moves = trades(own, one, average).reverse(), sum = (way) => moves.filter((move) => move.shares * way > 0).reduce((total, move) => total + Math.abs(move.shares * move.price), 0), few = S.more ? moves : moves.slice(0, 6), gone = !own.sharesAt(one, own.last);
        const triangle = (up) => `<svg viewBox="0 0 12 12" aria-hidden="true"><path class="${up ? "up" : "down"}" d="${up ? "M0 11H12L6 1Z" : "M0 1H12L6 11Z"}"/></svg>`;
        return `<section class="card" id="one">${title(`<h2>${safe(own.heads[id] ?? said(own, one, name))}</h2>${chart ? "" : "<small>We have no complete price record for it, so only the shares are shown.</small>"}`)}
            <div class="hd0 flat">${chart ? `<p class="key"><span>${triangle(true)}Bought</span><span>${triangle(false)}Sold</span><span>Larger: more money</span></p>${pills([["3Y", "3Y"], ["5Y", "5Y"], ["All", "All"]], S.span, "span")}` : ""}</div><div class="ch" data-chart="${safe(id)}"></div></section>
            <section class="card"><div class="hd0 flat"><h2>Every Buy and Sale of ${safe(name)}</h2><div class="sts"><p><b>${dollars(sum(1))}</b><span>bought in all</span></p><p><b>${dollars(sum(-1))}</b><span>sold in all</span></p></div></div>
            ${few.length ? `<table class="g hv"><thead><tr><th scope="col">Quarter</th><th scope="col">What They Did</th><th scope="col" class="lo">Shares</th><th scope="col" class="lo">${chart ? "Average Price Then" : "Price at Quarter’s End"}</th><th scope="col">About How Much</th>${chart ? '<th scope="col">Price Since</th>' : ""}</tr></thead><tbody>${few.map((move) => { const after = chart ? chart.l / move.price - 1 : 0, [kind, text] = did(move.moved); return `<tr><th scope="row">${quarterOf(move.day)}</th><td><span class="tag ${kind}">${text}</span></td><td class="lo">${move.shares > 0 ? "+" : "−"}${short(move.shares)}</td><td class="lo">${price(move.price)}</td><td>${dollars(move.shares * move.price)}</td>${chart ? `<td class="${move.shares > 0 ? sign(after) : ""}">${change(after)}</td>` : ""}</tr>`; }).join("")}</tbody></table>` : '<p class="m">None since December 2016.</p>'}${moves.length > 6 ? `<p class="more"><button class="bt" data-more>${S.more ? "Show Fewer" : `Show All ${moves.length}`}</button></p>` : ""}${gone ? '<p class="m">What they did with the money isn’t known.</p>' : ""}</section>`;
    }
    /** The sentence for a smaller holding, which has none in the file. */
    function said(own, one, name) {
        const who = P[S.who].short;
        let first = own.last;
        if (own.sharesAt(one, own.last)) {
            while (first > 0 && own.sharesAt(one, first - 1)) first -= 1;
            return first <= own.start ? `${who} has owned ${name} since before ${Number(own.days[own.start].slice(0, 4)) + (own.days[own.start].slice(5, 7) === "12" ? 1 : 0)}.` : `${who} has owned ${name} since ${monthsOf(own.days[first], LONG)}.`;
        }
        while (first > 0 && !own.sharesAt(one, first)) first -= 1;
        return `${who} sold its last ${name} shares from ${monthsOf(own.days[first + 1], LONG)}.`;
    }
    function stockList(own, id) {
        const option = (one) => `<option value="${safe(one.id)}" ${one.id === id ? "selected" : ""}>${safe(nameIn(own, one.id))}</option>`, now = own.held.filter((one) => own.sharesAt(one, own.last)), gone = own.held.filter((one) => !own.sharesAt(one, own.last));
        const open = (list) => (own.whole ? list : list.filter((one) => own.open.includes(one.id))), largest = (one) => Math.max(...one.worth), sold = open(gone).sort((a, b) => largest(b) - largest(a)).slice(0, STEP).sort((a, b) => nameIn(own, a.id).localeCompare(nameIn(own, b.id))), some = open(now).slice(0, STEP);
        const missing = ![...some, ...sold].some((one) => one.id === id) ? option(own.byId.get(id)) : "";
        return `<select data-set="stock" aria-label="Another stock">${missing}<optgroup label="Owns Now">${some.map(option).join("")}</optgroup>${sold.length ? `<optgroup label="Sold All">${sold.map(option).join("")}</optgroup>` : ""}</select>`;
    }

    // ---------------------------------------------------------------- charts
    const monthStart = (text) => Date.UTC(2000 + Number(text.slice(0, 2)), Number(text.slice(2)) - 1, 1);
    const last = () => Date.parse(D.day);
    const svg = (box, high, label, inside) => { box.innerHTML = `<svg viewBox="0 0 ${box.clientWidth} ${high}" style="height: ${high}px" role="img" aria-label="${safe(label)}">${inside.join("")}</svg>`; };
    /** The candles of a share from a day on: [what to draw, where a price stands]. */
    function candles(chart, from, wide, high, x) {
        const shown = chart.c.map(([month, ...prices]) => [monthStart(month) + 15 * DAY, ...prices]).filter(([day]) => day >= from), top = Math.max(...shown.map((one) => one[2])), lowest = Math.min(...shown.map((one) => one[3])), low = lowest < top * 0.4 ? 0 : lowest - (top - lowest) * 0.1;
        const y = (value) => 24 + (top - value) / (top - low) * (high - 34), raw = (top - low) / 3, ten = 10 ** Math.floor(Math.log10(raw)), grid = [1, 2, 2.5, 5, 10].map((one) => one * ten).find((one) => one >= raw), out = [];
        for (let value = Math.ceil(low / grid) * grid; value <= top; value += grid) if (value > 0) out.push(`<path class="grid" d="M0 ${y(value)}H${wide - 58}"/>${Math.abs(y(value) - y(chart.l)) > 15 ? `<text x="${wide - 50}" y="${y(value) + 4}">$${Number(value.toFixed(2)).toLocaleString("en-US")}</text>` : ""}`);
        const thick = Math.max(1.6, Math.min(8, (wide - 58) / shown.length * 0.62));
        for (const [day, open, highest, least, close] of shown) out.push(`<g class="${close >= open ? "up" : "down"}"><path d="M${x(day).toFixed(1)} ${y(highest).toFixed(1)}V${y(least).toFixed(1)}"/><rect x="${(x(day) - thick / 2).toFixed(1)}" y="${y(Math.max(open, close)).toFixed(1)}" width="${thick.toFixed(1)}" height="${Math.max(1, Math.abs(y(open) - y(close))).toFixed(1)}"/></g>`);
        out.push(`<text class="k" x="${wide - 50}" y="${y(chart.l) + 4}">${price(chart.l)}</text><text class="k" x="0" y="12">Share Price</text>`);
        return [out, y];
    }
    function yearMarks(x, from, to, y) {
        const out = [];
        for (let year = new Date(from).getUTCFullYear(); year <= new Date(to).getUTCFullYear(); year += 1) { const at = x(Date.UTC(year, 6, 1)); if (at > 14 && at < x(to) && (!phone() || to - from < 6 * YEAR || year % 2 === 0)) out.push(`<text x="${at}" y="${y}" text-anchor="middle">${year}</text>`); }
        return out;
    }
    function stockChart(box, own) {
        const id = box.dataset.chart, one = own.byId.get(id), chart = chartOf(id), wide = box.clientWidth, high = chart ? (phone() ? 220 : 290) : -14, to = last(), days = own.days, first = Math.max(0, one.first - 4), starts = chart ? monthStart(chart.c[0][0]) : 0;
        const from = S.span === "All" || !chart ? Math.max(Date.parse(days[own.start]) - QUARTER, Math.min(Math.max(starts, Date.parse(days[first]) - QUARTER), to - YEAR)) : to - Number(S.span[0]) * YEAR, x = (day) => 6 + (day - from) / (to - from) * (wide - 76);
        const [out, y] = chart ? candles(chart, from, wide, high, x) : [[], null];
        if (chart) {
            const average = Object.fromEntries(D.days.map((day, at) => [day, chart.a[at]])), moves = trades(own, one, average).filter((move) => Date.parse(move.day) - QUARTER / 2 > from), most = Math.max(...moves.map((move) => Math.abs(move.shares * move.price)), 1);
            for (const move of moves) {
                const at = x(Date.parse(move.day) - QUARTER / 2), up = move.shares > 0, size = (phone() ? 3 : 4) + (phone() ? 4 : 8) * Math.sqrt(Math.abs(move.shares * move.price) / most), level = Math.min(high - 8, Math.max(20, y(move.price) + (up ? size + 12 : -size - 12)));
                out.push(`<path class="mark ${up ? "up" : "down"}" d="M${at - size} ${level + (up ? size * 0.8 : -size * 0.8)}H${at + size}L${at} ${level + (up ? -size * 0.9 : size * 0.9)}Z" data-tip="${up ? "Bought" : "Sold"} ${short(move.shares)} shares|${quarterOf(move.day)}, about ${dollars(move.shares * move.price)}"/>`);
            }
        }
        const top = high + 34, tall = phone() ? 64 : 76, seen = days.map((day, at) => [day, at]).filter(([day, at]) => at >= own.start && Date.parse(day) - QUARTER > from - 20 * DAY), largest = Math.max(...seen.map(([, at]) => own.sharesAt(one, at)), 1);
        out.push(`<text class="k" x="0" y="${top - 12}">Shares They Owned</text>`);
        for (const [day, at] of seen) {
            const left = x(Date.parse(day) - QUARTER), width = Math.max(1, x(Date.parse(day)) - left - 1.5), now = own.sharesAt(one, at), before = at ? own.sharesAt(one, at - 1) : now, size = now / largest * tall, grew = before ? now / before - 1 : at ? 1 : 0;
            if (now) out.push(`<rect class="${Math.abs(grew) <= SAME ? "same" : grew > 0 ? "up" : "down"}" x="${left}" y="${top + tall - size}" width="${width}" height="${size}" data-tip="${quarterOf(day)}|${short(now)} shares"/>`);
            else if (before) out.push(`<text class="k down" x="${left + width / 2}" y="${top + tall - 4}" text-anchor="middle">0</text>`);
        }
        const now = own.sharesAt(one, own.last);
        out.push(`<path class="base" d="M0 ${top + tall}H${wide - 58}"/><text class="k" x="${wide - 50}" y="${top + tall - Math.max(2, now / largest * tall) + 6}">${short(now)}</text>`);
        let bottom = top + tall;
        const earned = (chart?.p?.[1] ?? []).map(([day, value]) => [day * DAY, value]).filter(([day]) => day - 200 * DAY > from);
        if (earned.length > 1) {
            const start = bottom + 40, size = 44, peak = Math.max(...earned.map(([, value]) => value), 1);
            out.push(`<text class="k" x="0" y="${start - 20}">${chart.p[0].replace(" per ", " a ")}</text>`);
            earned.forEach(([day, value], at) => {
                const left = Math.max(0, x(day - 330 * DAY)), width = Math.max(2, x(day - 20 * DAY) - left), bar = Math.max(1, Math.max(0, value) / peak * size);
                out.push(`<rect class="earned" x="${left}" y="${start + size - bar}" width="${width}" height="${bar}"/>`);
                if (!phone() || earned.length < 4 || !at || at === earned.length - 1) out.push(`<text class="${value < 0 ? "down" : ""}" x="${left < 20 ? 0 : left + width / 2}" y="${start + size - bar - 4}" text-anchor="${left < 20 ? "start" : "middle"}">${value < 0 ? "−" : ""}${dollars(value * 1e6)}</text>`);
            });
            bottom = start + size;
        }
        svg(box, bottom + 24, `The share price of ${nameIn(own, id)} with every buy and sale, and the shares they owned`, [...yearMarks(x, from, to, bottom + 20), ...out]);
    }

    // ---------------------------------------------------------------- Track Record
    const outcome = (row) => (S.years === 1 ? [row[3], row[4]] : [row[5], row[6]]), gap = (row) => outcome(row)[0] - outcome(row)[1], done = (row) => outcome(row)[0] !== null && outcome(row)[1] !== null;
    const withBuys = () => (rate(S.who)[0] ? S.who : FIRST);
    function track() {
        const key = withBuys(), own = held(key), order = ranked(S.years), above = order.filter((each) => rate(each, S.years)[1] / rate(each, S.years)[0] > 0.5).length, shown = S.tall ? order : order.slice(0, 13), at = S.years === 1 ? 0 : 1, [all, won] = rate(key, S.years), years = S.years === 1 ? "one year" : "three years";
        const names = [...new Set([key, ...KEYS.filter((each) => rate(each)[0])])].sort((a, b) => P[a].name.localeCompare(P[b].name));
        let right = wait;
        if (own) {
            const rows = own.buys.filter(done).sort((a, b) => gap(b) - gap(a)), open = own.buys.length - rows.length, half = Math.min(3, Math.floor(rows.length / 2) || rows.length);
            const line = (row) => `<div>${logoIn(own, row[0])}<span><b>${safe(nameIn(own, row[0]))}</b><small>${quarterOf(row[1])}</small></span><b class="${sign(gap(row))}">${change(outcome(row)[0])}</b><small>S&amp;P ${change(outcome(row)[1])}</small></div>`;
            const cell = (value, market) => `<td class="${value === null ? "" : value > market ? "up" : "down"}">${value === null ? "Not yet" : change(value)}</td><td>${market === null ? "" : change(market)}</td>`;
            right = `${rows.length ? `<p class="key"><span><i class="beat"></i>Beat the S&amp;P 500</span><span><i class="behind"></i>Did not</span><span>Points ahead or behind, by when they bought</span></p><div class="ch" data-dots></div>
                ${rows.length > 1 ? `<div class="bw"><div><h3>Best Against the S&amp;P 500</h3>${rows.slice(0, half).map(line).join("")}</div><div><h3>Worst Against the S&amp;P 500</h3>${rows.slice(-half).reverse().map(line).join("")}</div></div>` : ""}` : `<p class="m">None of ${safe(P[key].name)}’s large buys has a result after ${years} yet.</p>`}
                <p class="more"><button class="bt" data-buys>${S.buys ? "Hide the List" : `Show All ${own.buys.length} Buys`}</button></p>${S.buys ? `<div class="sc" tabindex="0" role="region" aria-label="All large buys"><table class="g"><thead><tr><th scope="col">Stock</th><th scope="col">Bought</th><th scope="col">Part of Portfolio</th><th scope="col">1 Year Later</th><th scope="col">S&amp;P 500</th><th scope="col">3 Years Later</th><th scope="col">S&amp;P 500</th></tr></thead><tbody>${own.buys.map((row) => `<tr><th scope="row">${safe(nameIn(own, row[0]))}</th><td>${quarterOf(row[1])}</td><td>${part(row[2])}</td>${cell(row[3], row[4])}${cell(row[5], row[6])}</tr>`).join("")}</tbody></table></div>` : ""}${open ? `<p class="m">${open} of these buys ${open === 1 ? "has" : "have"} no result after ${years} yet.</p>` : ""}`;
        }
        const compared = [["Our investors", D.rates.ours], ["All investors", D.rates.all], ["Any stock they own", D.rates.any]];
        return `<div class="in1"><section class="card ans"><div><h2>${above} of ${order.length} investors beat the S&amp;P 500 with more than half of their large buys.</h2><p>Results ${years} after everyone could know. A large buy is a new stock of 2% or more of the portfolio. Small gaps can be luck.</p></div>${pills([[1, "After 1 Year"], [3, "After 3 Years"]], S.years, "years")}</section>
            <div class="sd"><section class="card li"><p class="rkh"><span>Out of 100 large buys</span><span>Beat S&amp;P 500</span></p>${shown.map((each) => `<button class="rk" data-who="${each}" ${pressed(each === key)}>${face(each, "s")}<span><b>${safe(P[each].name)}</b>${bar(rate(each, S.years))}</span><b>${inHundred(rate(each, S.years))}</b></button>`).join("")}${order.length > 13 ? `<button class="bt wide" data-tall>${S.tall ? "Show Fewer" : `Show All ${order.length}`}</button>` : ""}<div class="bars">${compared.map(([name, found]) => `<div><span>${name}</span><i><u style="width: ${inHundred(found[at])}%"></u></i><b>${inHundred(found[at])}</b></div>`).join("")}</div></section>
            <section class="card"><div class="hd0 flat"><div class="w">${face(key, "xl")}<div>${choose(names, key, "who", "Investor", "named")}<small>${firm(key)}</small></div></div><p class="score"><b>${won} of ${all}</b><small>beat the S&amp;P 500</small></p></div>${right}</section></div>
            ${end(`${credit(key)}A large buy is a stock that wasn’t in the report before and made up 2% or more of the new one. Measured from the end of the next quarter. Rated from ${D.rated} buys on, without dividends. Companies that are gone count with their last price. This is not their real return, as we can’t see what they paid or when they sold. Our records start in December 2016.`)}</div>`;
    }
    function dots(box, own) {
        const rows = own.buys.filter(done).sort((a, b) => a[1].localeCompare(b[1])), wide = box.clientWidth, high = phone() ? 290 : 380, left = phone() ? 46 : 60, top = 16, bottom = 30, most = 1.5, least = -1, y = (value) => top + (most - Math.max(least, Math.min(most, value))) / (most - least) * (high - top - bottom);
        const start = Date.parse(D.days[0]) - QUARTER, to = last() - S.years * YEAR, x = (day) => left + 14 + (Date.parse(day) - start) / (to - start) * (wide - left - 30), out = [], seen = {};
        for (const value of [1.5, 1, 0.5, 0, -0.5, -1]) out.push(`<path class="${value ? "grid" : "zero"}" d="M${left} ${y(value)}H${wide}"/><text class="${value ? "" : "k"}" x="${left - 8}" y="${y(value) + 4}" text-anchor="end">${value ? `${value > 0 ? "+" : "−"}${Math.abs(value * 100)}${value === most ? "+" : ""}` : "0"}</text>`);
        for (let year = Number(D.days[0].slice(0, 4)) + 1; year <= new Date(to).getUTCFullYear(); year += phone() ? 2 : 1) if (x(`${year}-07-01`) < wide - 10) out.push(`<text x="${x(`${year}-07-01`)}" y="${high - 6}" text-anchor="middle">${year}</text>`);
        const points = rows.map((row) => { // those of the same quarter stand beside each other
            const level = y(gap(row)), near = (seen[row[1]] ??= []);
            let at = x(row[1]), tries = 0;
            while (near.some(([p, q]) => Math.hypot(p - at, q - level) < 11) && tries < 8) { tries += 1; at = x(row[1]) + (tries % 2 ? 1 : -1) * Math.ceil(tries / 2) * 7; }
            near.push([at, level]);
            return [row, at, level];
        });
        for (const [row, at, level] of points) out.push(`<circle class="${gap(row) > 0 ? "up" : "down"}" cx="${at.toFixed(1)}" cy="${level.toFixed(1)}" r="${phone() ? 5 : 6.5}" data-tip="${safe(nameIn(own, row[0]))}, bought ${quarterOf(row[1])}|${change(outcome(row)[0])}, S&amp;P 500 ${change(outcome(row)[1])}"/>`);
        const sorted = points.slice().sort((a, b) => gap(b[0]) - gap(a[0])), named = [];
        for (const [row, at, level] of (phone() ? [sorted[0], sorted.at(-1)] : [sorted[0], sorted[1], sorted.at(-1)]).filter((one, place, list) => one && list.indexOf(one) === place)) {
            if (named.some(([p, q]) => Math.abs(q - level) < 16 && Math.abs(p - at) < 130)) continue;
            named.push([at, level]);
            out.push(`<text class="k near" x="${at + (at > wide - 150 ? -11 : 11)}" y="${level + 4}" text-anchor="${at > wide - 150 ? "end" : "start"}">${safe(nameIn(own, row[0]))}</text>`);
        }
        svg(box, high, `Each large new buy of ${P[withBuys()].name} against the S&P 500`, out);
    }

    // ---------------------------------------------------------------- Compare
    const isTicker = (id) => /^[A-Z][A-Z0-9.-]{0,6}$/.test(id);
    const weights = (own) => Object.fromEntries(own.rows(own.last).filter((row) => row.shares && isTicker(row.id)).map((row) => [row.id, [row.weight, row.moved]]));
    function pair(a, b) { // [part of the money in the same stocks, stocks that both own]
        const p = D.alike.order.indexOf(a), q = D.alike.order.indexOf(b), high = Math.max(p, q), low = Math.min(p, q);
        return [D.alike.same[high - 1][low] / 1000, D.alike.both[high - 1][low]];
    }
    const near = (key) => D.alike.order.filter((each) => each !== key && P[each].count <= D.crowd.picky).sort((a, b) => pair(key, b)[0] - pair(key, a)[0]).slice(0, 4).filter((each) => pair(key, each)[0] > 0.005);
    function compare() {
        const a = D.alike.order.includes(S.who) ? S.who : FIRST, b = D.alike.order.includes(S.other) && S.other !== a ? S.other : near(a)[0] ?? D.alike.order.find((key) => key !== a);
        Object.assign(S, { who: a, other: b });
        const [same, number] = pair(a, b), A = held(a), B = held(b), close = near(a), head = `<section class="card vs"><div class="v1">${face(a, "xxl")}${choose(COMPARED.filter((key) => key !== b), a, "who", "First investor")}</div><div class="mid"><p class="big">${Math.round(same * 100)}%</p><b>of the Money Is in the Same Stocks</b><small>${number.toLocaleString("en-US")} stock${number === 1 ? "" : "s"} in both. The smaller part of each counts.</small></div><div class="v1">${face(b, "xxl")}${choose(COMPARED.filter((key) => key !== a), b, "other", "Second investor")}</div></section>${close.length ? `<div class="cl"><span>Most like ${safe(P[a].name)}:</span>${pills(close.map((key) => [key, `${safe(P[key].name)} ${Math.round(pair(a, key)[0] * 100)}%`]), b, "with")}</div>` : ""}`;
        const side = (key, own) => { const top = own?.rows(own.last)[0], [all, won] = rate(key), one = P[key], move = (trade, up) => (trade ? `${logo(trade[0], trade[1], trade[4])}<span>${safe(trade[1])}<small class="${up ? "up" : "down"}">${up ? "+" : "−"}${dollars(trade[2])}</small></span>` : "None"); return [`<span>${dollars(one.value)}<small>${one.count.toLocaleString("en-US")} holdings</small></span>`, top ? `${logoIn(own, top.id)}<span>${safe(nameIn(own, top.id))}<small>${part(top.weight)}</small></span>` : "…", all ? `<span>${won} of ${all}<small>${all >= D.rated ? `${inHundred([all, won])} in 100` : "too few to judge"}</small></span>` : "None yet", move(one.buy, true), move(one.sell, false), one.since === null ? "n/a" : `<span class="${sign(one.since)}">${finer(one.since)}</span>`]; };
        const left = side(a, A), right = side(b, B), beside = `<section class="card"><h2>Side by Side</h2><table class="ss"><thead><tr><td>${safe(P[a].name)}</td><td>${safe(P[b].name)}</td></tr></thead><tbody>${["Portfolio", "Largest holding", "Large buys that beat the S&amp;P 500", "Largest buy", "Largest sale", `Stocks since ${since}`].map((name, at) => `<tr><th colspan="2">${name}</th></tr><tr><td><div>${left[at]}</div></td><td><div>${right[at]}</div></td></tr>`).join("")}</tbody></table></section>`;
        const foot = end(`${credit(a, b)}${real}`);
        if (!A || !B) return `<div class="in1">${head}<div class="cx2"><section class="card"><h2>Stocks They Both Own</h2>${wait}</section>${beside}</div>${foot}</div>`;
        const whole = A.whole && B.whole, x = weights(A), y = weights(B), found = shared(x, y), few = phone() ? 8 : 12, rows = found.both.slice(0, whole ? (S.more ? STEP : few) : OPEN.shared), widest = Math.max(...rows.flatMap(([, p, q]) => [p, q]), 0.01), name = (id) => A.names[id]?.[0] ?? nameIn(B, id), badge = (id) => logo(id, name(id), (A.names[id] ?? B.names[id])?.[2]);
        const way = (moved) => (moved === "n" || moved > SAME ? '<em class="up">▲</em>' : moved < -SAME ? '<em class="down">▼</em>' : ""), lastName = (key) => safe(P[key].name.split(" ").at(-1));
        const grew = (moved) => (moved === "n" ? 1 : moved ?? 0), against = found.both.filter(([id]) => grew(x[id][1]) * grew(y[id][1]) < 0 && Math.min(Math.abs(grew(x[id][1])), Math.abs(grew(y[id][1]))) > 0.05).slice(0, 4);
        const only = (key, ids, its) => `<section class="card"><h2>Only ${safe(P[key].name)}</h2>${ids.slice(0, 5).map((id) => `<p class="op">${badge(id)}<b>${safe(name(id))}</b><strong>${part(its[id][0])}</strong></p>`).join("") || '<p class="m">Nothing that the other lacks.</p>'}</section>`;
        return `<div class="in1">${head}<div class="cx2"><section class="card"><div class="hd0 flat"><h2>Stocks They Both Own</h2><p class="key"><span class="up">▲ Bought</span><span class="down">▼ Sold</span><span>last quarter</span></p></div><div class="bf bh"><b>${safe(P[a].name)}</b><span>Part of portfolio</span><b>${safe(P[b].name)}</b></div>${rows.map(([id, p, q]) => `<div class="bf"><span class="l">${way(x[id][1])}<b>${part(p)}</b><i style="width: ${p / widest * 70}%"></i></span><span class="n">${badge(id)}<b>${safe(name(id))}</b></span><span class="r"><i style="width: ${q / widest * 70}%"></i><b>${part(q)}</b>${way(y[id][1])}</span></div>`).join("") || `<p class="m">${number ? "Only smaller holdings are in both." : "No stock is in both."}</p>`}
            ${whole ? (found.both.length > few ? `<p class="more"><button class="bt" data-more>${S.more ? "Show Fewer" : found.both.length > STEP ? `Show ${STEP} of ${found.both.length.toLocaleString("en-US")}` : `Show All ${found.both.length}`}</button></p>` : "") : number > rows.length ? join(`See All ${number.toLocaleString("en-US")} They Share`, "And where they moved in opposite directions, and what only one of them owns.") : ""}</section>${beside}</div>
            ${whole ? `<div class="three"><section class="card"><h2>Opposite Moves</h2>${against.map(([id]) => `<p class="op">${badge(id)}<b>${safe(name(id))}</b><span>${way(x[id][1])} ${lastName(a)}</span><span>${way(y[id][1])} ${lastName(b)}</span></p>`).join("") || '<p class="m">None of 5% or more last quarter.</p>'}</section>${only(a, found.onlyA, x)}${only(b, found.onlyB, y)}</div>` : ""}${foot}</div>`;
    }

    // ---------------------------------------------------------------- Crowded Stocks
    function crowdOf(id) {
        const line = crowds.find((one) => one.id === id), full = every?.[id];
        return full ? { id, name: full[0], since: full[1], page: full[2], ...full[3] } : line ? { ...line, ...(stocks[id] ?? {}), locked: !stocks[id] } : null;
    }
    function everyStock() { // for members, all stocks that one of them owns
        if (!member || every) return;
        load(member.stocks).then((found) => { every = found; if (host.isConnected && S.tab === "crowded") draw(); }).catch(failed);
    }
    function crowded() {
        everyStock();
        const asked = S.stock && crowdOf(S.stock), one = asked || crowdOf(crowds[0].id), shown = S.tall ? crowds : crowds.slice(0, 12), most = Math.max(...crowds.map((each) => Math.max(each.bought, each.sold))), [all, left] = [D.rates.crowd[0] ? D.rates.crowd : [1, 0], D.rates.left], waits = S.stock && !asked && member && !every;
        const row = (each) => `<button class="cr" data-crowd="${each.id}" ${pressed(each.id === one.id)}>${logo(each.id, each.name, each.page)}<span><b>${safe(each.name)}</b></span><b>${each.owners}</b>${sides(each, most)}</button>`;
        const who = (key, text, kind = "") => `<button class="pp" data-open="${key}">${face(key, "s")}<b>${safe(P[key].name)}</b><span class="${kind}">${text}</span></button>`;
        let card = wait;
        if (one.locked) card = `<div class="w hh">${logo(one.id, one.name, one.page, "xl")}<h2>${one.owners} of ${COUNTED} own ${safe(one.name)}.</h2></div>${join(`See Who Owns ${safe(one.name)}`, "And who bought or sold any other stock.")}`;
        else if (!waits) {
            const now = one.n ? one.n[0] : one.owners, before = one.h.at(-5), own = one.w, buyers = own.filter((each) => each[2] > 0).sort((p, q) => q[2] - p[2]).slice(0, 3), sellers = own.filter((each) => each[2] < 0).sort((p, q) => p[2] - q[2]).slice(0, 3), holders = own.filter((each) => each[1] > 0).slice(0, 3);
            const list = (title, rows) => `<div><h3>${title}</h3>${rows || '<p class="m">None last quarter.</p>'}</div>`;
            card = `<div class="w hh">${logo(one.id, one.name, one.page, "xl")}<h2>${now} of ${COUNTED} own ${safe(one.name)}. ${before === undefined ? "" : `A year ago it was ${before} of ${D.counted[END - 4]}.`}</h2>${one.since === null ? "" : `<p class="ps"><b class="${sign(one.since)}">${change(one.since)}</b><small>since ${since}</small></p>`}</div><div class="ch" data-owners="${safe(one.id)}"></div><div class="t3">${list("Largest Bets", holders.map(([place, weight]) => who(KEYS[place], part(weight))).join(""))}${list("Largest Buyers", buyers.map(([place, , amount]) => who(KEYS[place], `+${dollars(amount)}`, "up")).join(""))}${list("Largest Sellers", sellers.map(([place, , amount]) => who(KEYS[place], `−${dollars(amount)}`, "down")).join(""))}</div>`;
        }
        const bars = [["Many had sold all", left, "dark"], ["Any crowded stock", all, ""]];
        return `<div class="in1"><div class="sd"><section class="card li"><div class="look"><input type="search" data-find="stock" placeholder="Look up any stock" aria-label="Look up any stock" autocomplete="off"><div class="sg" hidden></div></div><p class="ch3"><span>Owned by, of ${COUNTED}</span><span>Sold</span><span>Bought</span></p>${shown.map(row).join("")}<button class="bt wide" data-tall>${S.tall ? "Show Fewer" : `Show ${crowds.length}`}</button></section><section class="card" id="crowd">${card}</section></div>
            <section class="card lf"><div><h2>When Many Sell All at Once</h2><p class="big">${inHundred(left)}<small>in 100 then beat the S&amp;P 500</small></p><div class="bars">${bars.map(([name, found, kind]) => `<div><span>${name}</span><i><u class="${kind}" style="width: ${inHundred(found)}%"></u></i><b>${inHundred(found)}</b></div>`).join("")}</div><p><b>A weak sign.</b> ${left[0]} cases since 2017, and a gap this small can be chance.</p></div>
            <div><h3>The Newest Ones</h3><div class="nl">${D.left.map(([id, name, quarter, owners, gone]) => `<div>${logo(id, name, isTicker(id))}<span><b>${safe(name)}</b><small>${quarterOf(quarter)}</small></span><span class="pip" aria-hidden="true">${Array.from({ length: owners }, (_, at) => `<i class="${at < gone ? "out" : ""}"></i>`).join("")}</span><b>${gone} of ${owners} sold all</b></div>`).join("")}</div></div></section>
            ${end(`Counted: the ${COUNTED} of our ${KEYS.length} investors who own up to ${D.crowd.picky} stocks. In earlier quarters it was ${Math.min(...D.counted)} to ${Math.max(...D.counted)}. Crowded: ${D.crowd.owners} or more owned it. Many: a quarter or more of them sold all of it in the same three months. Counted from the end of the next quarter.`)}</div>`;
    }
    function ownersChart(box) {
        const one = crowdOf(box.dataset.owners), chart = chartOf(one.id);
        if (chart === undefined) { box.innerHTML = wait; return; }
        if (!one.h?.length) { box.innerHTML = '<p class="m">We have no record of earlier quarters.</p>'; return; }
        const wide = box.clientWidth, high = chart ? (phone() ? 200 : 250) : -22, to = last(), from = Math.max(Date.parse(D.days[0]) - QUARTER, chart ? monthStart(chart.c[0][0]) : 0), x = (day) => 6 + (day - from) / (to - from) * (wide - 76), [out] = chart ? candles(chart, from, wide, high, x) : [[]], top = high + 44, tall = phone() ? 84 : 104, most = Math.max(...one.h, 1), peak = one.h.indexOf(most);
        out.push(`<text class="k" x="0" y="${top - 22}">How Many of Them Owned It</text>`);
        D.days.forEach((day, at) => {
            const time = Date.parse(day), left = x(time - QUARTER), width = Math.max(1, x(time) - left - 1.5), size = one.h[at] / most * tall;
            if (time - 60 * DAY < from) return;
            out.push(`<rect class="${at === END ? "now" : "same"}" x="${left}" y="${top + tall - size}" width="${width}" height="${size}" data-tip="${quarterOf(day)}|${one.h[at]} of ${D.counted[at]} owned it"/>`);
            if (at === peak && at < END - 2) out.push(`<text x="${left + width / 2}" y="${top + tall - size - 5}" text-anchor="middle">${most}</text>`);
        });
        out.push(`<text class="k" x="${wide - 50}" y="${Math.min(top + tall - 2, top + tall - one.h.at(-1) / most * tall + 10)}">${one.h.at(-1)}</text>`);
        svg(box, top + tall + 24, `The share price of ${one.name} and how many of them owned it`, [...yearMarks(x, from, to, top + tall + 20), ...out]);
    }
    function suggest(text) {
        const box = $(".sg"), word = text.trim().toLowerCase();
        box.hidden = !word;
        if (!word) return;
        if (!member) { box.innerHTML = '<a href="/account"><b>Create Your Free Account</b><small>to look up any stock. No card needed.</small></a>'; return; }
        const some = Object.entries(every ?? {}).filter(([id, [name]]) => id.toLowerCase().startsWith(word) || name.toLowerCase().includes(word)).sort(([a, p], [b, q]) => (b.toLowerCase() === word) - (a.toLowerCase() === word) || q[3].n[0] - p[3].n[0]).slice(0, 7);
        box.innerHTML = some.map(([id, [name, , page, found]]) => `<button data-crowd="${id}">${logo(id, name, page)}<b>${safe(name)}</b><small>${found.n[0]} ${found.n[0] === 1 ? "owns" : "own"} it</small></button>`).join("") || `<p class="m">${every ? "None of them reported owning it." : "Loading …"}</p>`;
    }

    // ---------------------------------------------------------------- drawing and pressing
    function pictures() { // what needs to know how wide its place is
        smallMaps();
        const own = files[S.tab === "track" ? withBuys() : S.who];
        if (S.tab === "portfolios" && own) { paint(own); if ($("[data-chart]")) stockChart($("[data-chart]"), own); }
        if (S.tab === "track" && own && $("[data-dots]")) dots($("[data-dots]"), own);
        if ($("[data-owners]")) ownersChart($("[data-owners]"));
    }
    function draw(to = null) {
        const before = scrollY, focused = root.activeElement, same = focused && [...focused.attributes].find(({ name }) => name.startsWith("data-")), again = same && `${focused.localName}[${same.name}="${CSS.escape(same.value)}"]`, rolled = [".fcs", ".ov .pl"].map((what) => $(what)?.scrollLeft);
        for (const tab of root.querySelectorAll("nav button")) { if (tab.dataset.tab === S.tab) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current"); }
        host.closest(".block-container")?.setAttribute("data-part-of", S.tab);
        $("main").innerHTML = { overview, portfolios, track, compare, crowded }[S.tab]();
        $(".tip").hidden = true;
        pictures();
        [".fcs", ".ov .pl"].forEach((what, at) => { if (rolled[at] && $(what)) $(what).scrollLeft = rolled[at]; });
        if (to !== null) { scrollTo(0, to); const face = $('.fcs [aria-pressed="true"]'); if (face) $(".fcs").scrollLeft = face.offsetLeft - $(".fcs").clientWidth / 2 + face.offsetWidth / 2; } else { scrollTo(0, before); if (again) $(again)?.focus({ preventScroll: true }); }
    }
    const redraw = (what, text) => { $(what).innerHTML = text; smallMaps(); };
    const press = {
        again: () => draw(), play: () => play(files[S.who]), newest: () => { stop(); S.quarter = null; S.rows = 0; keep(); paint(files[S.who]); },
        tab: (tab) => { if (tab !== S.tab) step({ tab }); else scrollTo(0, 0); }, open: (who) => { if (S.tab !== "portfolios") step({ tab: "portfolios", who }); else if (who !== S.who) step({ who }); }, record: (who) => step({ tab: "track", who }),
        who: (who) => { if (S.tab === "track") alter({ who, buys: false }); else if (phone()) alter({ who, inside: S.inside === who ? null : who }); else alter({ who }); }, with: (other) => alter({ other, more: false }),
        kind: (kind) => alter({ kind, find: "", all: false }), all: () => alter({ all: !S.all }), years: (years) => alter({ years: Number(years) }), tall: () => alter({ tall: !S.tall }), buys: () => alter({ buys: !S.buys }), more: () => alter({ more: !S.more }), span: (span) => alter({ span }),
        list: (list) => { Object.assign(S, { list, rows: 0 }); paint(files[S.who]); }, rows: (rows) => { S.rows = Number(rows); paint(files[S.who]); },
        crowd: (stock) => { if (S.tab !== "crowded") step({ tab: "crowded", stock }); else { alter({ stock }); comeTo("#crowd"); } },
        stock: (stock) => { if (S.tab !== "portfolios") return; stop(); alter({ stock, more: false }); comeTo("#one"); },
    };
    const comeTo = (what) => { const top = $(what)?.getBoundingClientRect().top; if (top > innerHeight * 0.45 || top < 0) $(what).scrollIntoView({ behavior: "smooth", block: "start" }); };
    on(root, "error", ({ target }) => { const its = target.closest?.("i.lg"); if (its) its.textContent = its.dataset.letters; }, true); // a company without a logo shows its first letters
    on(root, "click", ({ target }) => {
        const small = target.closest("[data-small]"), its = target.closest("button, tr[data-stock]"), place = its?.localName === "button" && !its.attributes.length ? its.closest("[data-stock]") : its;
        if (small) return press.open(small.dataset.small);
        for (const [name, run] of Object.entries(press)) if (place && name in place.dataset) return run(place.dataset[name]);
    });
    on(root, "change", ({ target }) => {
        const name = target.dataset.set;
        if (!name) return;
        stop();
        if (S.tab === "portfolios" && name === "who") press.open(target.value); else alter({ [name]: target.value, more: false, buys: false });
    });
    on(root, "input", ({ target }) => {
        if (target.id === "range") { const own = files[S.who], at = Number(target.value); stop(); Object.assign(S, { quarter: at === own.last ? null : own.days[at], rows: 0 }); paint(own); }
        if (target.dataset.find === "stock") suggest(target.value);
        if (target.dataset.find === "people") { S.find = target.value; redraw(".people", people()); }
    });
    on(root, "change", ({ target }) => { if (target.id === "range") keep(); });
    on(root, "focusin", ({ target }) => { if (target.dataset?.find === "people" && data.firms && !firms) load(data.firms).then((found) => { firms = found; if (S.find && $(".people")) redraw(".people", people()); }).catch(console.error); });
    const tip = $(".tip");
    for (const name of ["pointermove", "pointerdown"]) on(root, name, ({ target, clientX, clientY }) => {
        const its = target.closest?.("[data-tip]");
        tip.hidden = !its;
        if (!its) return;
        const [first, second] = its.dataset.tip.split("|");
        tip.innerHTML = `<b>${safe(first)}</b><br>${safe(second)}`;
        tip.style.left = `${Math.min(innerWidth - tip.offsetWidth - 8, Math.max(8, clientX + 12))}px`;
        tip.style.top = `${clientY - tip.offsetHeight - 12 < 8 ? clientY + 18 : clientY - tip.offsetHeight - 12}px`;
    });
    on(root, "pointerout", ({ relatedTarget }) => { if (!relatedTarget) tip.hidden = true; });
    on(window, "scroll", () => { tip.hidden = true; }, { passive: true });
    on(window, "popstate", ({ state }) => { if (!state?.investors) return; stop(); readAddress(); draw(state.at ?? 0); });
    let wide = innerWidth, waits;
    on(window, "resize", () => { if (innerWidth === wide) return; clearTimeout(waits); waits = setTimeout(() => { wide = innerWidth; draw(); }, 120); });
    readAddress();
    history.replaceState({ ...history.state, ...mark }, ""); // the address stays as it came until something is pressed
    draw(null);
}
