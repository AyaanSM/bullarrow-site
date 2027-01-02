// Company Fears as a tool: the list, what is open and its proof side by side, and one below the other on phones. worries.js starts it
// and hands it what both need to read words. Everything that is typed stays in the browser.
const STYLES = "/* fears.css */"; // put in by company_worries_view.py
const TABS = [["overview", "Overview"], ["fears", "Current Fears"], ["companies", "Companies"], ["table", "Full Table"], ["news", "New Warnings"], ["compare", "Compare"], ["alerts", "Alerts"], ["scares", "Past Scares"]];
const VIEWS = { fears: "fears", topics: "fears", companies: "companies", rankings: "table", warnings: "news", compare: "compare", alerts: "alerts", scares: "scares", "ai-news": "scares", leaders: "scares" };
const WHY = { "artificial intelligence": "These two words: rivals, mistakes, new laws", "AI infrastructure": "Spending on data centers could slow", "data centers": "Power, costs and demand", cybersecurity: "Stolen data and stopped work", "export controls": "Limits on what may be sold abroad", "rare earths": "Metals that mostly come from China", "critical minerals": "Metals that are hard to replace", "prediction markets": "Bets on events as a new rival", "private credit": "Loans from funds instead of banks", copyright: "Lawsuits over the use of works", recession: "Customers buy less", layoffs: "Lost know-how and unrest among staff", immigration: "Fewer workers and visas", ransomware: "Hackers who lock data and ask for money", "GLP-1": "Weight-loss drugs change what people buy", Taiwan: "Chips come from there, and China claims it", Greenland: "Tension with Europe", "Red Sea": "Attacks on ships", "Supreme Court": "Rulings that change the law", "supply chain disruptions": "Parts come late or not at all", "short sellers": "Investors who bet on a falling share price", inflation: "Higher costs and careful customers", "interest rates": "Dearer loans", "supply chain": "Parts, suppliers and transport", "climate change": "Storms, rules and costs", China: "Rivals, rules and sales there", "Middle East": "War and dear oil", "labor shortages": "Too few workers", "bank failures": "Money that can't be reached", sanctions: "Countries nobody may trade with", "natural disasters": "Storms, fires and earthquakes", "going concern": "Doubt that it can stay in business", delisting: "Its shares could lose their place at the exchange", "material weakness": "Weak checks on its own books", "Silicon Valley Bank": "The bank that failed in March 2023" };
const SHORT = { "Information Technology": "Tech", "Communication Services": "Media", "Consumer Discretionary": "Shops and Cars", "Consumer Staples": "Food", "Health Care": "Health", Financials: "Finance", "Real Estate": "Property" };
const grouped = (all, by) => { const found = {}; for (const one of all) (found[by(one)] ??= []).push(one); return found; }; // Object.groupBy, which older phones lack
const MOST = 100, STEP = 40, NEAR = 5, FEW = 20, EACH = 3; // rows in a download, rows drawn at once, companies side by side, reports for a share that says something, and new warnings of one company before a press shows the rest
const AFTER = { "2023-03-10": "Silicon Valley Bank", "2026-03-30": "Iran", "2025-04-10": "tariffs", "2025-03-04": "tariffs", "2022-03-04": "Ukraine", "2020-02-25": "COVID-19", "2016-06-27": "Brexit" }; // what companies still name of a scare
const SIX = 6; // fears that a phone shows first
const PAIR = ["FCEL", "BE", "PLUG", "FLNC"]; // what Compare opens with, when the visitor hasn't chosen anybody

export default function ({ data, parentElement, tools }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "fears";
    const day = tools.day(data.until).replace(/, \d+$/, "");
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><h1>Company Fears <small></small></h1><span class="free">BullArrow Pro · Free for Now</span><nav aria-label="Parts of Company Fears">${TABS.map(([key, name]) => `<button data-tab="${key}">${name}</button>`).join("")}<button class="more" data-more aria-expanded="false">More</button></nav><span class="until">Yearly reports to ${day}</span></header><div class="menu" hidden></div><div class="back" hidden></div><main id="w"><p class="empty">Loading the companies …</p></main></div>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: `.block-container:has(.fears) {max-width: none; padding: var(--bar-full) 0 0;} .stVerticalBlock:has(> .stElementContainer [data-part="offherd_worries"]), .block-container:has(.fears) .stVerticalBlock {gap: 0 !important;} .block-container:has(.fears) :is(.tl-head, .tool-title) {display: none;} .block-container:has(.fears) .st-key-block_worries_rules {width: auto; margin: 1rem; padding-inline: 1rem;} .block-container:has(.fears) :is(.st-key-worries, .st-key-block_worries) {margin: 0; padding: 0; border: 0; border-radius: 0; box-shadow: none; background: none;} .block-container:has(.fears) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}` }));
    const begin = () => tool(data, host, root, tools).catch((error) => {
        console.error(error);
        root.querySelector("#w").innerHTML = '<p class="empty">The companies didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#w button").onclick = begin;
    });
    begin();
}

async function tool(data, host, root, tools) {
    const { load, find, hits, around, redline, newest, gist, heading, wordsOf, places, safe, shortName, fileOf, clean, ownStocks, sinceVisit, download, lastYear, whole, SMALL } = tools;
    const $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)];
    const folder = data.folder, site = folder.split("/worries/")[0], SEC = "https://www.sec.gov/Archives/edgar/data/";
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const stored = (name, other) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)) ?? other; } catch { return other; } };
    const store = (name, value) => { try { localStorage.setItem(`offherd:${name}`, JSON.stringify(value)); } catch { /* a browser that saves nothing */ } };
    const phone = () => innerWidth < 900, number = (value) => value.toLocaleString("en-US");
    const date = (text, year) => new Date(`${text}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC", ...(year ? { year: "numeric" } : {}) });
    const when = (text) => date(text, text.slice(0, 4) !== data.until.slice(0, 4)), percent = (part, of) => (of ? Math.round(part / of * 100) : 0);
    const plural = (many, one, more) => `${number(many)} ${many === 1 ? one : more}`;

    // ---------------------------------------------------------------- what every part reads
    const [C, rows] = await Promise.all([load(`${folder}/companies.json`), load(`${folder}/named.json`)]);
    const at = new Map(C.map((one, place) => [one[0], place])), of = (ticker) => C[at.get(ticker)], name = (ticker) => shortName(of(ticker)?.[1] ?? ticker);
    const short = (industry) => SHORT[industry] ?? industry, sectors = Object.entries(grouped(C.keys(), (place) => C[place][7])).filter(([its]) => its && its !== "Unknown").sort(([one], [other]) => (short(one) < short(other) ? -1 : 1));
    const told = new Map([...data.lead, ...data.spread, ...data.faded].map((row) => [row[1], row[7]])), years = new Map((data.fears ?? []).map(([, word, shares]) => [word, shares]));
    const CALLED = { "GLP-1": "Weight-Loss Drugs (GLP-1)", "beautiful bill": "2025 Tax Law" };
    const title = (label) => label.replace(/(?:^| )(?!(?:of|the|and|in|to)\b)[a-z]/g, (letter) => letter.toUpperCase());
    const fear = (label, word, now, old, said) => { const before = new Set(old), after = new Set(now); return { label: CALLED[word] ?? title(label), word, now, old, has: after, had: before, started: now.filter((place) => !before.has(place)), still: now.filter((place) => before.has(place)), gone: old.filter((place) => !after.has(place)), why: told.get(word) || WHY[word] || "", said: said ?? word }; };
    const FEARS = rows.map(([label, word, now, old, said]) => fear(label, word, places(now), places(old), said)), byWord = new Map(FEARS.map((one) => [one.word.toLowerCase(), one]));
    const median = (values) => { const its = [...values].sort((one, other) => one - other); return its.length ? its[its.length >> 1] : 0; };
    const textsOf = (ticker) => load(`${folder}/texts/${fileOf(ticker)}.json`);
    const typical = data.typical;

    // ---------------------------------------------------------------- small pieces
    const logo = (ticker) => `<i class="lg" data-letter="${safe(ticker[0])}"><img src="${site}/logos/${fileOf(ticker)}.webp" alt="" loading="lazy"></i>`;
    on(root, "error", ({ target }) => target.tagName === "IMG" && target.replaceWith(target.parentElement.dataset.letter), true);
    const who = (ticker, small = ticker) => `<span class="who">${logo(ticker)}<span><b>${safe(name(ticker))}</b><small>${small}</small></span></span>`;
    const choice = (key, label, options, chosen) => `<label class="se${chosen ? " on" : ""}"><span>${chosen ? safe(String((options.find(([value]) => String(value) === String(chosen)) ?? [, label])[1]).replace(/ \([\d,]+\)$/, "")) : ["Order", "Reports Of"].includes(label) ? safe(options[0][1]).replace(/ \([\d,]+\)$/, "") : label}</span><select data-set="${key}" aria-label="${label}">${options.map(([value, words]) => `<option value="${safe(value)}"${String(value) === String(chosen ?? "") ? " selected" : ""}>${safe(words)}</option>`).join("")}</select></label>`;
    const pills = (key, options, chosen) => `<div class="pl" style="--n:${options.length}">${options.map(([value, words]) => `<button data-pill="${key}" data-value="${safe(value)}" aria-pressed="${value === chosen}">${words}</button>`).join("")}</div>`;
    const ask = (key, words, value = "") => `<input class="in" type="search" data-ask="${key}" placeholder="${words}" aria-label="${words}" value="${safe(value)}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60">`;
    const parts = (list, open) => `<div class="vw" role="group">${list.map(([key, words]) => `<button data-part="${key}" aria-pressed="${key === open}">${words}</button>`).join("")}</div>`;
    const bar = (words, share, beside = "") => `<div><span>${words}</span><i><em style="width:${Math.min(share, 100)}%"></em></i><b>${share}%</b>${beside ? `<small>${beside}</small>` : ""}</div>`;
    const columns = (list, thin) => { const most = Math.max(1, ...list.map(([, value]) => value ?? 0)); return `<div class="yb${thin ? " mo" : ""}">${list.map(([words, value, unit = ""], place) => `<span><b>${value == null ? "–" : number(value) + unit}</b><i class="${thin || place === list.length - 1 ? "k" : ""}" style="height:${value == null ? 0 : Math.max(2, Math.round(value / most * 56))}px"></i><small>${words}</small></span>`).join("")}</div>`; };
    const facts = (list) => `<dl>${list.map(([words, value, tone = ""]) => `<dt>${words}</dt><dd class="${tone}">${value}</dd>`).join("")}</dl>`;
    const tone = (value) => (value == null ? "mu" : Math.round(value) < 0 ? "rd" : Math.round(value) > 0 ? "gn" : ""), change = (value) => (value == null ? "Too Early" : whole(value));
    const inARow = (all) => (all.length > 1 ? `${all.slice(0, -1).join(", ")} and ${all.at(-1)}` : all[0] ?? "");
    const ALREADY = '<em class="tg hp">Already True</em>';
    const cut = (text, most) => (text.length <= most ? text : `${text.slice(0, text.lastIndexOf(" ", most)).replace(/[,;:]$/, "")} …`);
    // A text with some of its places marked. A long one shows its start, or what stands around the first mark, and the rest after a press
    const marked = (text, where) => { let out = "", last = 0; for (const [from, to] of where) if (from >= last) { out += `${safe(text.slice(last, from))}<mark>${safe(text.slice(from, to))}</mark>`; last = to; } return out + safe(text.slice(last)); };
    function passage(text, where = [], most = 520) {
        if (text.length <= most * 1.25) return `<p>${marked(text, where)}</p>`;
        let start = 0, end = text.lastIndexOf(" ", most);
        if (where.length && where[0][1] > most) { [start, end] = around(text, where[0]); end = Math.min(text.length, Math.max(end, where[0][1])); }
        const near = where.filter(([from, to]) => from >= start && to <= end).map(([from, to]) => [from - start, to - start]);
        return `<div class="long"><p>${start ? "… " : ""}${marked(text.slice(start, end), near)}${end < text.length ? " …" : ""}</p><p hidden>${marked(text, where)}</p><button class="link" data-whole>Show the Whole Paragraph</button></div>`;
    }
    const quoted = (now, words, day, body) => `<div class="q${now ? " t" : ""}"><small>${words}${day ? ` <em>${date(day, true)}</em>` : ""}</small>${body}</div>`;
    const reports = (row, old) => `<div class="bts"><a class="bt k" href="${SEC}${row[2]}" target="_blank" rel="noopener">Read the Report ↗</a>${old && row[4] ? `<a class="bt" href="${SEC}${row[4]}" target="_blank" rel="noopener">Year Before ↗</a>` : ""}`;
    const more = (shown, total) => (shown < total ? `<button class="bt wide" data-next>Show ${total - shown > STEP ? `${STEP} More of ${number(total - shown)}` : `the Last ${total - shown}`}</button>` : "");
    const limits = (text) => `<h3>What This Doesn’t Show</h3><p class="sm">${text}</p>`;

    // ---------------------------------------------------------------- the visitor's own
    let mine = stored("fears-list", []), words = stored("fears-words", []), beside = stored("fears-compare", []);
    for (const its of [mine, words, beside]) if (!Array.isArray(its)) its.length = 0;
    const list = () => new Set([...ownStocks(), ...mine].filter((ticker) => at.has(ticker)));
    const sent = Object.fromEntries([...list()].map((ticker) => [ticker, of(ticker)[3]])), visit = sinceVisit(stored("fears-visit", null), sent, Date.now());
    store("fears-visit", visit.next);
    const star = (ticker) => { const own = list().has(ticker), kept = ownStocks().has(ticker); return kept ? '<span class="bt on">★ In My Stocks</span>' : `<button class="bt${own ? " on" : ""}" data-star="${ticker}">${own ? "★ In My List" : "☆ My List"}</button>`; };

    // ---------------------------------------------------------------- addresses
    const link = (wanted) => `?${new URLSearchParams({ ...Object.fromEntries(Object.entries(wanted).filter(([, value]) => value !== undefined && value !== "" && value !== null)) })}`;
    function read() {
        const asked = new URLSearchParams(location.search), one = (key, most = 60) => asked.get(key)?.slice(0, most) ?? "", view = one("view");
        const state = { word: one("word"), company: one("company", 12).toUpperCase(), part: one("part"), who: one("who", 12).toUpperCase(), at: one("at"), scare: one("scare", 10), day: one("day", 10), with: one("with", 90), view };
        return { ...state, tab: state.company ? "companies" : state.word ? "fears" : state.scare || state.day ? "scares" : VIEWS[view] ?? "overview" };
    }
    let S = read(), turn = 0;
    const F = { fears: { kind: "up", ask: "", sort: "", sector: "", tied: false, heat: "now", shown: phone() ? SIX : 99 }, companies: { ask: "", topic: "", sector: "", age: "", sort: "3", own: false, shown: STEP }, table: { ask: "", topic: "", sector: "", age: "", sort: "3", down: true, own: false, shown: STEP }, news: { ask: "", topic: "", sector: "", month: "", already: false, own: false, shown: 25, open: "", whole: "", proven: false }, scares: { kind: "all", ask: "", market: "", year: "", years: phone() ? 6 : 99, each: false }, compare: { all: false } };
    let people = { key: "", shown: STEP }; // how many companies of a fear are drawn
    function go(address, stay) {
        if (address !== location.search) {
            history.replaceState({ ...history.state, worries: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", location.pathname + address);
        }
        const before = S;
        S = read();
        if (before.tab !== S.tab) $(".menu").hidden = true;
        draw();
        if (phone() && !stay) scrollTo(0, 0);
    }
    const here = location.pathname;
    on(window, "popstate", (event) => {
        if (!event.state?.worries || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        S = read();
        Promise.resolve(draw()).then(() => phone() && scrollTo(0, event.state.at ?? 0));
    }, true);
    const go_to = (wanted) => `data-go="${safe(link(wanted))}"`;

    // ---------------------------------------------------------------- drawing
    const box = $("#w");
    // Three columns. Each is only drawn again when it changes, so a list keeps its place. deep: 0 the list, 1 what is open, 2 its proof, which a phone shows one at a time
    function work(deep, { find: top, list: body, mid, proof, side }, kind = "") {
        if (!$(".work", box)) box.innerHTML = '<div class="work"><section class="list"><div class="fil"></div><div class="sc"></div></section><section class="mid"></section><section class="ev"><div class="proof"></div><div class="side"></div></section></div>';
        const own = $(".work", box);
        own.dataset.deep = deep;
        own.className = `work ${kind}`;
        for (const [where, html] of [[".fil", top], [".sc", body], [".mid", mid], [".proof", proof], [".side", side]]) put($(where, own), html);
    }
    function put(where, html) {
        if (html === undefined || where.was === html) return;
        const held = root.activeElement, focus = held && where.contains(held) ? held.dataset.ask : null, place = focus ? held.selectionStart : 0;
        where.was = html;
        where.innerHTML = html;
        if (focus) { const field = $(`[data-ask="${focus}"]`, where); field?.focus(); field?.setSelectionRange(place, place); }
    }
    const wide = (html) => { if (!$(".wide-part", box)) box.innerHTML = '<div class="wide-part"></div>'; put($(".wide-part", box), html); };
    function mark() { // what is open, in the lists
        const chosen = new Set([S.word && `w:${S.word.toLowerCase()}`, S.company && `c:${S.company}`, S.who && `p:${S.who}`, S.at && `a:${S.at}`, S.scare && `s:${S.scare}`, S.day && `d:${S.day}`, ...now.auto]);
        for (const row of all("[data-row]", box)) row.classList.toggle("me", chosen.has(row.dataset.row));
    }
    const now = { auto: [] }; // what a computer opens by itself
    let home = ""; // the tab from which a phone came to what is open
    async function draw() {
        const mine = ++turn;
        now.auto = [];
        for (const button of all(".top [data-tab]")) { button.toggleAttribute("aria-current", button.dataset.tab === S.tab); }
        $(".top nav").dataset.tab = S.tab;
        $(".top h1 small").textContent = ["overview", "fears", "companies"].includes(S.tab) ? "" : TABS.find(([key]) => key === S.tab)[1];
        $(".more").toggleAttribute("aria-current", !["overview", "fears", "companies"].includes(S.tab));
        const deep = S.company || S.word || S.scare || S.day, up = $(".back");
        if (!deep) home = S.tab;
        up.hidden = !deep;
        host.classList.toggle("deep", Boolean(deep));
        if (deep) {
            const proof = S.word ? S.who : S.company ? S.at : "";
            const back = proof ? [S.word ? { word: S.word, part: S.part } : { company: S.company, part: S.part }, S.word ? (byWord.get(S.word.toLowerCase())?.label ?? `“${S.word}”`) : name(S.company)] : home === "overview" ? [{}, "Overview"] : S.word ? [{ view: "fears" }, "Current Fears"] : S.company ? [{ view: "companies" }, "Companies"] : [{ view: F.scares.kind === "all" ? "scares" : F.scares.kind }, "Past Scares"];
            put(up, `<button ${go_to(back[0])}>← ${safe(back[1])}</button>`);
        }
        try { await { overview, fears, companies, table, news, compare, alerts, scares }[S.tab](() => mine === turn); } catch (error) {
            console.error(error);
            if (mine === turn) { box.innerHTML = '<p class="empty">This part didn’t load. Check your connection. <button class="link" data-again>Try Again</button></p>'; }
        }
        if (mine === turn) mark();
    }

    // ---------------------------------------------------------------- Overview
    const O = { word: data.lead[0][1], after: 5 }, NAMES = { "Artificial Intelligence": "AI", "Social and Green Goals": "ESG Goals", "Government Shutdown": "Shutdown", "Emergency-Law Tariffs": "Emergency Tariffs", "2025 Tax Law": "Tax Law", "Drug Price Limits": "Drug Prices" };
    const five5 = (one) => years.get(one.word) ?? (one.past && data.reports ? [...one.past, one.old.length, one.now.length].map((many, place) => many / data.reports[place] * 100) : null);
    // Circles side by side: each new one touches two others and stays as near to the middle as it can
    function pack(list, flat) {
        const put = [], gap = 3;
        for (const one of list) {
            if (!put.length) { put.push({ ...one, x: 0, y: 0 }); continue; }
            const spots = [];
            if (put.length === 1) spots.push([put[0].r + one.r + gap, 0]);
            for (const a of put) for (const b of put) {
                if (a === b) continue;
                const ra = a.r + one.r + gap, rb = b.r + one.r + gap, dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
                if (d > ra + rb) continue;
                const t = (ra * ra - rb * rb + d * d) / (2 * d), up = Math.sqrt(Math.max(0, ra * ra - t * t));
                spots.push([a.x + (dx * t - dy * up) / d, a.y + (dy * t + dx * up) / d]);
            }
            const best = spots.filter(([x, y]) => put.every((its) => Math.hypot(its.x - x, its.y - y) >= its.r + one.r + gap - .01)).sort(([ax, ay], [bx, by]) => ax * ax + ay * ay * flat - bx * bx - by * by * flat)[0];
            put.push({ ...one, x: best[0], y: best[1] });
        }
        return put;
    }
    function bubbles() {
        const net = (one) => one.now.length - one.old.length, its = [...FEARS].filter((one) => Math.abs(net(one)) >= 125).sort((one, other) => Math.abs(net(other)) - Math.abs(net(one))).slice(0, phone() ? 13 : 15);
        const wide = phone() ? Math.min(innerWidth - 32, 480) : Math.min(640, (Math.min(innerWidth, 1180) - 62) * 1.35 / 2.35), put = pack(its.map((one) => ({ one, net: net(one), r: Math.sqrt(Math.abs(net(one))) * (phone() ? 2.36 : 3.1) })), phone() ? .95 : 2.2);
        const left = Math.min(...put.map((its) => its.x - its.r)), right = Math.max(...put.map((its) => its.x + its.r)), top = Math.min(...put.map((its) => its.y - its.r)), low = Math.max(...put.map((its) => its.y + its.r)), scale = Math.min(1.15, wide / (right - left));
        return `<div class="bub" style="height:${Math.ceil((low - top) * scale)}px;--w:${Math.ceil((right - left) * scale)}px">${put.map(({ one, net: many, r, x, y }) => { const label = NAMES[one.label] ?? one.label, longest = Math.max(...label.split(" ").map((word) => word.length)), size = Math.max(10, Math.min(17, r * scale * 1.55 / longest / .58)); return `<button data-bubble="${safe(one.word)}" class="${many > 0 ? "u" : "d"}" aria-pressed="${one.word === O.word}" aria-label="${safe(one.label)}: ${many > 0 ? "+" : "−"}${number(Math.abs(many))} companies" style="left:${((x - r - left) * scale).toFixed(1)}px;top:${((y - r - top) * scale).toFixed(1)}px;width:${(2 * r * scale).toFixed(1)}px;height:${(2 * r * scale).toFixed(1)}px;font-size:${size.toFixed(1)}px"><b>${safe(label)}</b><span>${many > 0 ? "+" : "−"}${number(Math.abs(many))}</span></button>`; }).join("")}</div>`;
    }
    function rise(shares) { // the share of companies that name a fear, year by year
        const wide = phone() ? 326 : 440, high = phone() ? 150 : 170, most = Math.max(...shares), last = Number(data.years[1]), end = shares.length - 1, x = (place) => 18 + place * (wide - 36) / end, y = (share) => high - 24 - share / most * (high - 52), dots = shares.map((share, place) => `${x(place).toFixed(1)},${y(share).toFixed(1)}`).join(" "), up = shares.at(-1) >= shares.at(-2);
        return `<svg class="rise ${up ? "u" : "d"}" viewBox="0 0 ${wide} ${high}" role="img" aria-label="${shares.map((share, place) => `${Math.round(share)}% in ${last - end + place}`).join(", ")}"><polygon points="${x(0)},${high - 22} ${dots} ${x(end)},${high - 22}"/><polyline points="${dots}"/>${shares.map((share, place) => `<circle cx="${x(place)}" cy="${y(share)}" r="${place === end ? 5 : 3}"/><text class="${place === end ? "big" : ""}" x="${x(place) - (shares[place + 1] > share * 1.6 ? 7 : 0)}" y="${y(share) - 11}" text-anchor="middle">${share && share < 1 ? "<1" : Math.round(share)}%</text><text class="yr" x="${x(place)}" y="${high - 4}" text-anchor="middle">${last - end + place}</text>`).join("")}</svg>`;
    }
    async function overview(still) {
        const [one, past] = await Promise.all([fearOf(O.word), load(`${folder}/past.json`)]);
        if (!still()) return;
        const many = one.now.length - one.old.length, up = many > 0, shares = five5(one) ?? [one.old.length, one.now.length].map((many) => many / C.length * 100), group = up ? one.started : one.gone, first = [...group].sort((a, b) => a - b).slice(0, phone() ? 6 : 8);
        const hero = `<section class="card hero"><div class="hh"><h3>${safe(one.label)}</h3><em class="tg ${up ? "u" : "d"}">${up ? "+" : "−"}${number(Math.abs(many))} in a year</em></div><p class="huge">${number(one.now.length)} <small>companies name it</small></p><p class="nt">${safe(one.why)}</p><h4>Of 100 Companies</h4>${rise(shares)}<h4>${up ? "New to It" : "No Longer Name It"}</h4><div class="logos">${first.map((place) => `<button ${go_to({ word: one.word, part: up ? "new" : "gone", who: C[place][0] })} aria-label="${safe(name(C[place][0]))}">${logo(C[place][0])}<small>${safe(C[place][0])}</small></button>`).join("")}</div><button class="bt last" ${go_to({ word: one.word, part: up ? "new" : "gone" })}>${up ? `See the ${number(group.length)} New, ${number(one.gone.length)} Stopped` : `See the ${number(group.length)} That Stopped, ${number(one.started.length)} New`}</button></section>`;
        const theirs = [...list()], example = !theirs.length, own = (example ? ["AAPL", "AMZN", "MSFT", "GOOGL", "META"] : theirs).filter((ticker) => at.has(ticker)).map((ticker) => [ticker, FEARS.filter((its) => its.now.includes(at.get(ticker)) && !its.had.has(at.get(ticker)))]).sort(([, a], [, b]) => b.length - a.length);
        const some = own.filter(([, its]) => its.length), none = own.filter(([, its]) => !its.length);
        const stocks = `<section class="card"><div class="hh"><h3>New Fears in Your Stocks</h3>${example ? '<em class="tg hp">Example</em>' : ""}</div>${some.slice(0, 5).map(([ticker, its]) => `<div class="ow" ${go_to({ company: ticker })}>${logo(ticker)}<div><b>${safe(name(ticker))}</b><p>${its.slice(0, 3).map((each) => `<em class="tg u">${safe(NAMES[each.label] ?? each.label)}</em>`).join("")}${its.length > 3 ? `<em class="tg hp">+${its.length - 3}</em>` : ""}</p></div><button class="go" aria-label="Open ${safe(name(ticker))}">›</button></div>`).join("")}${none.length ? `<div class="no">${none.map(([ticker]) => logo(ticker)).join("")}<span>None of our ${FEARS.length} fears is new</span></div>` : ""}${example ? `<a class="bt dark" href="${site}/portfolio">Add My Stocks</a>` : ""}</section>`;
        const every = past.scares, known = every.filter((its) => its.parts[0].now[O.after] !== null), good = known.filter((its) => its.parts[0].now[O.after] >= 0), share = Math.round(good.length / known.length * 100), words = { 1: "3 Months", 3: "5 Months", 5: "1 Year" };
        const three = Object.keys(SCARE).map((day) => every.find((its) => its.day === day)).filter(Boolean), tiny = (path) => { const its = path.map(([, value]) => value), most = Math.max(...its, 0), least = Math.min(...its), y = (value) => (4 + (most - value) / (most - least) * 34).toFixed(1); return `<svg viewBox="0 0 100 42" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="100" y1="${y(0)}" y2="${y(0)}"/><polyline class="${its.at(-1) >= 0 ? "g" : "r"}" points="${its.map((value, place) => `${(place / (its.length - 1) * 100).toFixed(1)},${y(value)}`).join(" ")}"/></svg>`; };
        const scared = `<section class="card"><h3>Did Prices Come Back After a Scare?</h3><p class="nt">${known.length} sharp falls of the market or one industry since ${every.at(-1).day.slice(0, 4)}</p><div class="pl" style="--n:3">${[1, 3, 5].map((key) => `<button data-after="${key}" aria-pressed="${key === O.after}">${words[key]}</button>`).join("")}</div><div class="hun"><p class="huge">${share} <small>of 100 were above the price before the fall</small></p><div class="dots" aria-hidden="true">${Array.from({ length: 100 }, (_, place) => `<i class="${place < share ? "g" : ""}"></i>`).join("")}</div></div><div class="tri">${three.map((its) => `<button ${go_to({ scare: its.day })}><b>${safe(SCARE[its.day])}</b><small>${safe(its.parts[0].name)}, ${its.day.slice(0, 4)}</small>${tiny(its.parts[0].path)}<span>${its.parts[0].back === null ? "Not back yet" : its.parts[0].now[5] < 0 ? "Still lower after 1 year" : `Back after ${after(its.parts[0].back)}`}</span></button>`).join("")}</div><button class="bt last" ${go_to({ view: "scares" })}>See All ${every.length} Scares</button></section>`;
        wide(`<div class="ov"><section class="map"><h2>Fears Rising and Fading</h2><p class="nt">Dangers US companies name in their yearly reports. Bigger bubble, bigger change in a year. Press one.</p><p class="leg"><i class="u"></i>More name it<i class="d"></i>Fewer name it</p>${bubbles()}</section>${hero}${stocks}${scared}<p class="nt foot">The same ${number(C.length)} companies, this year’s report against last year’s, to ${date(data.until, true)}. Naming a fear doesn’t mean it will happen. Prices to ${date(data.priced, true)}. Not a forecast.</p></div>`);
    }
    const SCARE = { "2020-02-25": "COVID-19", "2022-03-04": "Ukraine War", "2025-03-04": "Tariffs" };

    // ---------------------------------------------------------------- Current Fears
    const KINDS = [["up", "Growing"], ["down", "Fading"], ["all", "All Fears"], ["own", "★ My List"]];
    let tied = null; // {word: {ticker: the sentence in which it names a tie of its own}}
    const tiesOf = async (one) => { if (!data.ties?.[one.word]) return {}; tied ??= load(`${folder}/ties.json`).catch(() => { tied = null; return {}; }); return (await tied)[one.word] ?? {}; };
    const TIE = '<em class="tg tr">Own Tie</em>';
    const points = (one) => { const much = (one.now.length - one.old.length) / C.length * 100; return `${much < 0 ? "−" : "+"}${Math.abs(much) < 10 ? Math.abs(much).toFixed(1) : Math.round(Math.abs(much))}`; }; // of 100 companies, how many more name it
    function fearRows(kind) {
        const own = new Set([...list()].map((ticker) => at.get(ticker)));
        if (kind === "down") return FEARS.filter((one) => one.old.length > one.now.length).sort((one, other) => other.old.length - other.now.length - one.old.length + one.now.length).map((one) => [one, one.now.length, one.old.length, `−${number(one.old.length - one.now.length)}`]);
        if (kind === "own") return FEARS.map((one) => [one, one.now.filter((place) => own.has(place)).length, one.old.filter((place) => own.has(place)).length, one.started.filter((place) => own.has(place)).length]).filter(([, many]) => many).sort(([, one, , fresh], [, other, , its]) => its - fresh || other - one).map(([one, many, old, fresh]) => [one, many, old, fresh ? `+${fresh}` : "–"]);
        const by = F.fears.sort, net = (one) => one.now.length - one.old.length;
        const row = (one) => [one, one.now.length, one.old.length, by === "net" ? `${net(one) < 0 ? "−" : "+"}${number(Math.abs(net(one)))}` : by === "points" ? points(one) : by === "share" ? `${percent(one.now.length, C.length)}%` : `+${number(one.started.length)}`];
        if (by && by !== "3") return FEARS.filter((one) => kind === "all" || net(one) > 0).sort((one, other) => (by === "share" ? other.now.length - one.now.length : net(other) - net(one))).map(row);
        return kind === "all" ? [...FEARS].sort((one, other) => other.now.length - one.now.length).map(row) : FEARS.filter((one) => one.now.length > one.old.length).sort((one, other) => other.started.length - one.started.length).map(row);
    }
    function bars(set) { // on phones: a bar for each fear instead of its numbers, and companies that just named it
        const net = (one) => one.now.length - one.old.length, own = set.kind === "own" ? new Set([...list()].map((ticker) => at.get(ticker))) : null, inside = (places) => (own ? places.filter((place) => own.has(place)) : places), all = own ? own.size : C.length;
        const rows = fearRows(set.kind).map(([one]) => one).sort((one, other) => (set.kind === "up" ? net(other) - net(one) : 0)), width = (many) => `${(many / all * 100).toFixed(2)}%`;
        const signed = (many) => (many ? `${many < 0 ? "−" : "+"}${number(Math.abs(many))}` : "Same");
        return `<p class="ans">${{ up: "Fears that spread most in a year", down: "Fears that faded most in a year", all: "The most common fears first", own: "What the companies in your list fear" }[set.kind]}</p><p class="leg"><i class="o"></i>${{ up: "Year before", down: "Now" }[set.kind] ?? "Already there"}${set.kind === "down" ? "" : '<i class="u"></i>Added'}${set.kind === "up" ? "" : '<i class="d"></i>Lost'}</p>${rows.slice(0, set.shown).map((one) => {
            const now = inside(one.now).length, old = inside(one.old).length, many = now - old, which = many < 0 ? "gone" : "new", few = inside(namers(one, which)).slice(0, 3);
            return `<button class="fr" data-row="w:${safe(one.word.toLowerCase())}" ${go_to({ word: one.word })} aria-label="${safe(one.label)}: ${number(now)} companies name it, ${number(old)} a year before"><span class="ft1"><b>${safe(one.label)}</b><em class="tg ${many < 0 ? "d" : many ? "u" : "hp"}">${signed(many)}</em></span><span class="br"><i class="o" style="width:${width(Math.min(now, old))}"></i>${many ? `<i class="${many < 0 ? "d" : "u"}" style="width:${width(Math.abs(many))}"></i>` : ""}</span><span class="by">${few.map((place) => logo(C[place][0])).join("")}<small>${few.length ? `${many < 0 ? "no longer name it" : "just named it"}` : "None of them is new to it"}</small></span></button>`;
        }).join("")}${set.shown < rows.length ? `<button class="bt wide" data-every>Show All ${rows.length}</button>` : ""}<details class="ex"><summary>How It Was Counted</summary><p>Once a year, companies must say what could hurt them. A full bar is ${own ? `all ${all} companies in your list` : `all ${number(all)} companies`}. Added: how many more name the fear than a year before. The logos are the largest companies that ${set.kind === "down" ? "no longer name it" : "didn’t name it a year before"}. A mention isn’t always a threat.</p></details>`;
    }
    async function fearOf(word) {
        const known = byWord.get(word.toLowerCase());
        if (known && known.past !== undefined) return known;
        const its = wordsOf(word);
        if (!its.some((one) => !SMALL.has(one))) return null;
        const found = await find(folder, its).catch((error) => { if (known) return null; throw error; });
        if (known) { known.past = found?.past ?? null; return known; }
        const one = { ...fear(`“${word}”`, word, found.now, found.old), label: `“${word}”`, past: found.past };
        byWord.set(word.toLowerCase(), one);
        return one;
    }
    const saidOf = (one) => data.said?.[wordsOf(one.word).join(" ")] ?? {};
    const passing = new Set(places(data.passing));
    const GROUPS = { new: "started", still: "still", gone: "gone" };
    function namers(one, part) {
        const said = part === "gone" ? {} : saidOf(one), lead = one.word === data.lead[0][1];
        return [...one[GROUPS[part]]].sort((a, b) => Boolean(said[C[b][0]]) - Boolean(said[C[a][0]]) || (lead ? passing.has(a) - passing.has(b) : 0) || a - b);
    }
    async function fears(still) {
        const word = S.word || (phone() ? "" : data.lead[0][1]), set = F.fears, rows = fearRows(set.kind);
        const top = phone() ? `<div class="one">${ask("fears", "Any word", set.ask)}${choice("show", "Show", KINDS, set.kind)}</div>` : `${ask("fears", "Any word, such as Iran or tariffs", set.ask)}${pills("fears", KINDS, set.kind)}${["up", "all"].includes(set.kind) ? choice("sort", "Order", [["", set.kind === "all" ? "Most Companies" : "Most Companies New to It"], ["net", "Net Change"], ["points", "Change in Percentage Points"], ["share", "Share of Companies"]], set.sort === "3" ? "" : set.sort) : ""}`;
        const last4 = { net: "Net", points: "Points", share: "Share" }[set.sort];
        const told = { net: " Net: newly naming it minus no longer naming it.", points: " Points: of 100 companies, how many more name it.", share: " Share: of 100 companies, how many name it." }[set.sort] ?? " New: it didn’t name it a year before.", intro = set.kind === "own" ? "How many companies in your list name it" : `Once a year, companies must say what could hurt them. This counts how many of the same ${number(C.length)} companies name each fear.${set.kind === "down" ? "" : told}`;
        const body = rows.length ? `<p class="cnt">${intro}</p><table><thead><tr><th>Fear</th><th>Now</th><th>Year Before</th><th>${set.kind === "down" ? "Change" : set.kind !== "own" && last4 || "New"}</th></tr></thead><tbody>${rows.slice(0, set.shown).map(([one, many, old, fresh]) => `<tr data-row="w:${safe(one.word.toLowerCase())}" ${go_to({ word: one.word })}><td><button class="tt">${safe(one.label)}</button><small>${safe(one.why)}</small></td><td class="n">${number(many)}</td><td class="mu">${number(old)}</td><td>${fresh}</td></tr>`).join("")}</tbody></table>${more(set.shown, rows.length)}`
            : `<p class="empty">${set.kind === "own" ? `Your list is empty. Open a company and press ☆ My List, or add stocks to <a href="${site}/portfolio">My Stocks</a>.` : "Nothing here."}</p>`;
        if (!word && rows.length) { work(0, { find: top, list: bars(set), mid: "", proof: "", side: "" }); return; }
        if (!word) { work(0, { find: top, list: `<p class="ans">${set.kind === "up" ? "These fears spread most in the past year" : set.kind === "down" ? "These fears are fading" : set.kind === "own" ? "What the companies in your list fear" : "What companies fear, the most common first"}</p>${body}`, mid: "", proof: "", side: "" }); return; }
        const first = $(".work", box) && $(".fil", box).was;
        if (!first) work(S.who ? 2 : S.word ? 1 : 0, { find: top, list: body, mid: '<p class="empty">Loading …</p>', proof: "", side: "" });
        const one = await fearOf(word), ties = one ? await tiesOf(one) : {};
        if (!still()) return;
        if (!one) { work(1, { find: top, list: body, mid: '<p class="empty">Type a word with a meaning of its own, such as Iran or tariffs.</p>', proof: "", side: "" }); return; }
        now.auto.push(`w:${one.word.toLowerCase()}`);
        const part = S.part || (one.started.length ? "new" : one.still.length ? "still" : one.gone.length ? "gone" : "years"), from = S.who && at.has(S.who) ? S.who : phone() || part === "years" ? "" : C[namers(one, part).find((place) => (!set.sector || C[place][7] === set.sector) && (!set.tied || !data.ties?.[one.word] || ties[C[place][0]]))]?.[0];
        if (from) now.auto.push(`p:${from}`);
        const only = sectors.find(([its]) => its === set.sector), inside = only && new Set(only[1]), its = namers(one, GROUPS[part] ? part : "new").filter((place) => (!inside || inside.has(place)) && (!set.tied || !data.ties?.[one.word] || ties[C[place][0]])), many = part === "gone" ? 0 : namers(one, GROUPS[part] ? part : "new").filter((place) => ties[C[place][0]] && (!inside || inside.has(place))).length, key = `${word}|${part}|${set.sector}|${set.tied}`;
        if (people.key !== key) people = { key, shown: phone() ? 15 : STEP };
        const counts = one.past ? [...one.past, one.old.length, one.now.length] : null, last = Number(data.years[1]), few = one.now.length + one.old.length === 0;
        const lead = few ? `No company names ${safe(one.label)}, now or a year before.` : one.now.length === one.old.length ? `${plural(one.now.length, "company names", "companies name")} ${safe(one.said)}, as many as a year before.` : `${plural(one.now.length, "company now names", "companies now name")} ${safe(one.said)}, against ${number(one.old.length)} a year before.`;
        const common = sectors.map(([sector, all]) => [short(sector), percent(all.filter((place) => one.has.has(place)).length, all.length), percent(all.filter((place) => one.had.has(place)).length, all.length)]).sort(([, a], [, b]) => b - a);
        const said = saidOf(one), follows = words.includes(one.word);
        const table = GROUPS[part] ? (its.length ? `<table class="nm"><tbody>${its.slice(0, people.shown).map((place) => { const [ticker, , , filed, , before, , sector] = C[place], line = part === "gone" ? "" : said[ticker], own = part === "gone" ? "" : ties[ticker]; return `<tr data-row="p:${ticker}" ${go_to({ word: one.word, part: S.part, who: ticker })}><td>${who(ticker)}</td><td class="l wr">${line ? safe(Array.isArray(line) ? line[1] : line) : own && set.tied ? safe(cut(own, 150)) : `<span class="mu">${safe(sector)}</span>`}${own ? ` ${TIE}` : ""}</td><td class="mu">${when(part === "gone" ? before : filed)}</td></tr>`; }).join("")}</tbody></table>${more(people.shown, its.length)}<p class="nt">${Object.keys(said).length && part !== "gone" ? "Companies with a short line of ours come first, written with the help of AI. Then the largest companies." : "The largest companies come first."} A mention isn’t always a threat.${many ? " Own Tie: it names its own site, sales, purchases or costs there. We miss many, so a company without the mark may have one too." : ""}</p>` : '<p class="empty">No companies here.</p>') : five(one, common);
        const months = new Map();
        for (const [place, company] of C.entries()) { const its = months.get(company[3].slice(0, 7)) ?? [0, 0]; its[0] += 1; its[1] += one.has.has(place); months.set(company[3].slice(0, 7), its); }
        const year = data.until.slice(0, 4), byMonth = Array.from({ length: 12 }, (_, place) => { const [all, its] = months.get(`${year}-${String(place + 1).padStart(2, "0")}`) ?? [0, 0]; return ["JFMAMJJASOND"[place], all >= FEW ? percent(its, all) : null]; });
        work(S.who ? 2 : S.word ? 1 : 0, {
            find: top, list: body,
            mid: few ? `<h2>${safe(one.label)}</h2><p class="ans">${lead}</p><p class="sm">Try another spelling or a shorter word. The search finds the word itself, not others with the same meaning.</p>` : `<div class="hd"><div><h2>${safe(one.label)}</h2><p>${safe(one.why || "From the yearly reports")}</p></div><div class="ac"><button class="bt${follows ? " on" : ""}" data-follow="${safe(one.word)}">${follows ? "✓ Following" : "+ Alert"}</button><button class="bt" data-file="fear">↓ Excel</button></div></div><p class="ans">${lead}</p><p class="sm">${number(one.started.length)} new, ${number(one.gone.length)} gone: ${one.now.length < one.old.length ? "−" : "+"}${number(Math.abs(one.now.length - one.old.length))} net. That is ${percent(one.now.length, C.length)}% of the same ${number(C.length)} companies, after ${percent(one.old.length, C.length)}%.</p>
<div class="two"><div><h3>Companies That Name It</h3><p class="nt">Of 100 companies each year</p>${columns((counts ?? [one.old.length, one.now.length]).map((many, place, all) => [last - all.length + 1 + place, percent(many, data.reports?.at(place - all.length) ?? C.length), "%"]))}</div><div><h3>Where It Is Most Common</h3><p class="nt">Share of each industry’s companies</p><div class="hz">${common.slice(0, 4).map(([words, share, before]) => bar(words, share, `was ${before}%`)).join("")}</div></div></div>
${parts([["new", `New ${number(one.started.length)}`], ["still", `Still There ${number(one.still.length)}`], ["gone", `Gone ${number(one.gone.length)}`], ["years", "Years and Industries"]], part)}${GROUPS[part] ? `<div class="only">${choice("sector", "All Industries", [["", "All Industries"], ...sectors.map(([its]) => [its, short(its)])], set.sector)}${only ? `<span class="cnt">${number(its.length)} of ${number(one[GROUPS[part]].length)} shown</span>` : ""}${many ? `<button class="se c${set.tied ? " on" : ""}" data-toggle="tied" aria-pressed="${set.tied}">Own Ties ${number(many)}</button>` : ""}</div>` : ""}${table}`,
            side: few ? "" : `<h3>When the Warnings Came</h3><p class="nt">Of 100 reports sent in each month of ${year}, how many name it</p>${columns(byMonth, true)}<p class="nt">Most companies report in February and March.${byMonth.some(([, value]) => value == null) ? ` A dash means under ${FEW} reports.` : ""}</p>${part === "years" ? grew() : ""}${limits("How badly a company would be hurt. Many companies naming a fear doesn’t make it likely.")}`,
            proof: from ? undefined : "",
        });
        if (from) await proofOfFear(one, from, part, still);
    }
    async function proofOfFear(one, ticker, part, still) {
        const row = of(ticker), slot = $(".proof", box), head = `<h3>Supporting Evidence <small>${safe(name(ticker))}</small></h3>`;
        const texts = await textsOf(ticker), its = wordsOf(one.word), own = part === "gone" ? "" : (await tiesOf(one))[ticker];
        if (!still()) return;
        const seen = (all) => all.map(([text, kind, old]) => [text, hits(text, its), kind, old]).filter(([, where]) => where.length).sort((a, b) => b[2] - a[2]), after = seen(texts.now), before = seen(texts.old.map((text) => [text, 0]));
        const place = at.get(ticker), had = one.had.has(place), has = one.has.has(place), line = has ? saidOf(one)[ticker] : "";
        let old = "", label = "Year Before";
        if (!had) { const near = after[0] ? lastYear(texts, after[0][0], after[0][1][0]) : ""; old = near ? `<p>${safe(near)}</p>` : `<p class="mu">It didn’t name ${safe(one.said)}, and no sentence came near.</p>`; label = near ? "Year Before, Nearest Words" : label; }
        else { const own = after[0]?.[2] === 1 && texts.old[after[0][3]], same = own && hits(own, its).length ? [own, hits(own, its)] : before[0] ?? after.find(([, , kind]) => !kind); old = same ? passage(same[0], same[1], 380) : `<p class="mu">It named ${safe(one.said)} there too.</p>`; }
        const fresh = after[0] ? passage(after[0][0], after[0][1]) : `<p class="mu">${has ? "The words stand apart from each other there." : `It no longer names ${safe(one.said)}.`}</p>`;
        put(slot, `${head}${line ? `<p class="say">${safe(Array.isArray(line) ? line[1] : line)}</p>` : ""}${quoted(false, label, row[5], old)}${quoted(true, "Now", row[3], fresh)}${own ? (after[0] && after[0][0].replace(/\s+/g, " ").includes(own.replace(/ …$/, "")) ? `<p class="own-tie">${TIE} This paragraph names a tie of its own.</p>` : `<div class="own-tie"><b>In Its Own Words</b> ${TIE}<p>“${safe(own)}”</p></div>`) : ""}${reports(row)}<button class="bt" ${go_to({ company: ticker })}>Open ${safe(cut(name(ticker), 18))}</button></div>${after.length > 1 ? `<p class="nt">${after.length} of its paragraphs name it. The newest text comes first.</p>` : ""}`);
    }
    const shareOf = (values) => values.map((value) => Math.round(value));
    function five(one, common) {
        const shares = years.get(one.word) ?? (one.past && data.reports ? [...one.past, one.old.length, one.now.length].map((many, place) => many / data.reports[place] * 100) : null), last = Number(data.years[1]);
        const wide = 620, high = phone() ? 340 : 250, x = (place) => 10 + place * (wide - 150) / 4, y = (share) => high - 24 - share / 100 * (high - 46), points = (all) => all.map((share, place) => `${x(place).toFixed(1)},${y(share).toFixed(1)}`).join(" ");
        const picture = shares ? `<h3>Share of Companies That Name It</h3><p class="nt">Grey lines are the other fears</p><svg class="five" viewBox="0 0 ${wide} ${high}" role="img" aria-label="${shareOf(shares).map((share, place) => `${share}% in ${last - 4 + place}`).join(", ")}">${[0, 50, 100].map((share) => `<line x1="0" x2="${wide - 138}" y1="${y(share)}" y2="${y(share)}"/><text x="${wide - 132}" y="${y(share) + 4}">${share}%</text>`).join("")}${[...years].filter(([word]) => word !== one.word).map(([, its]) => `<polyline class="ot" points="${points(its)}"/>`).join("")}<polyline class="own" points="${points(shares)}"/>${shares.map((share, place) => `<circle cx="${x(place)}" cy="${y(share)}" r="4"/><text class="big" x="${x(place)}" y="${y(share) - 11}" text-anchor="${place ? "middle" : "start"}">${Math.round(share)}%</text><text x="${x(place)}" y="${high - 4}" text-anchor="${place ? "middle" : "start"}">${last - 4 + place}</text>`).join("")}</svg>` : "";
        const list = [one, ...["Iran", "artificial intelligence", "tariffs", "China", "climate change", "Ukraine", "COVID-19"].map((word) => byWord.get(word.toLowerCase())).filter((its) => its && its !== one)].slice(0, 8);
        return `${picture}<h3>All Industries</h3><p class="nt">Share of each industry’s companies that name it, the highest first</p><div class="hz">${common.map(([words, share, before]) => bar(words, share, `was ${before}%`)).join("")}</div><h3>Which Industry Fears What</h3>${heatOf(list)}`;
    }
    const HEAT = [["now", "Share Now"], ["points", "Change"], ["new", "Newly Named"]];
    function heatOf(list) { // of each industry's companies, how many name a fear, or how that changed
        const kind = F.fears.heat, most = { now: 100, points: 40, new: 40 }[kind];
        const cell = (one, sector, all) => {
            const now = all.filter((place) => one.has.has(place)).length, old = all.filter((place) => one.had.has(place)).length, fresh = all.filter((place) => one.has.has(place) && !one.had.has(place)).length;
            const value = kind === "now" ? percent(now, all.length) : kind === "new" ? percent(fresh, all.length) : Math.round((now - old) / all.length * 100), words = kind === "new" ? `${number(fresh)} of ${number(all.length)} companies newly name it` : `${number(now)} of ${number(all.length)} companies name it, ${number(old)} a year before`;
            return `<td><button data-heat="${safe(one.word)}" data-sector="${safe(sector)}" title="${words}" aria-label="${safe(one.label)}, ${safe(short(sector))}: ${words}" style="--s:${Math.min(Math.abs(value) / most * 100, 100)}%" class="${value < 0 ? "less" : ""}">${kind === "points" && value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value)}</button></td>`;
        };
        return `${pills("heat", HEAT, kind)}<p class="nt">${{ now: "Of 100 companies in each industry, how many name it", points: "Of 100 companies in each industry, how many more name it than a year before. Grey: fewer", new: "Of 100 companies in each industry, how many name it now and didn’t a year before" }[kind]}. Press a number to see the companies</p><p class="key"><span>0</span><i></i><span>${most}${kind === "now" ? "" : " or more"}</span></p><div class="roll"><table class="hm"><thead><tr><th>Fear</th>${sectors.map(([sector]) => `<th>${short(sector).replace("Shops and Cars", "Shops")}</th>`).join("")}</tr></thead><tbody>${list.map((one) => `<tr><td><button class="link" ${go_to({ word: one.word, part: "years" })}>${safe(one.label)}</button></td>${sectors.map(([sector, all]) => cell(one, sector, all)).join("")}</tr>`).join("")}</tbody></table></div>`;
    }
    const grew = () => { const all = [...years].map(([word, shares]) => [byWord.get(word.toLowerCase())?.label ?? word, shares[0], shares.at(-1)]).sort((one, other) => other[2] - other[1] - one[2] + one[1]); return `<h3>Grew Most Since ${Number(data.years[1]) - 4}</h3>${facts(all.slice(0, 6).map(([words, first, last]) => [safe(words), `${Math.round(first)}% to <b>${Math.round(last)}%</b>`]))}<p class="nt">Counted in ${number(data.reports.reduce((sum, many) => sum + many, 0))} yearly reports of companies that still exist. Those that are gone are missing.</p>`; };

    // ---------------------------------------------------------------- Companies
    const subjects = Object.entries(C.flatMap((row) => row[9]).reduce((many, its) => ({ ...many, [its]: (many[its] ?? 0) + 1 }), {})).sort(([, one], [, other]) => other - one);
    const AGES = [["", "Any Date"], [30, "Last 30 Days"], [90, "Last 90 Days"], [183, "Last Half Year"]], since = (days) => new Date(Date.parse(data.until) - days * 864e5).toISOString().slice(0, 10);
    const sectorOptions = [["", "All Industries"], ...sectors.map(([sector]) => [sector, sector])], topicOptions = [["", "All Topics"], ...subjects.map(([its, many]) => [its, `${its} (${number(many)})`])];
    function chosen(set) {
        const text = set.ask.trim().toLowerCase(), own = set.own ? list() : null, first = set.age ? since(set.age) : "";
        const hit = (row) => !text || row[0].toLowerCase().startsWith(text) || row[1].toLowerCase().includes(text);
        return C.filter((row) => hit(row) && (!set.topic || row[9].includes(set.topic)) && (!set.sector || row[7] === set.sector) && (!first || row[3] >= first) && (!own || own.has(row[0])));
    }
    const SORTS = { 3: (row) => row[3], new: (row) => row[8], cap: (row) => row[6], re: (row) => row[11][0], gone: (row) => row[11][1], text: (row) => row[11][2], name: (row) => shortName(row[1]).toLowerCase() };
    const sorted = (rows, key, down = true) => rows.map((row, place) => [SORTS[key](row), place, row]).sort(([one, a], [other, b]) => (one === other ? a - b : (one < other ? 1 : -1) * (down ? 1 : -1))).map(([, , row]) => row);
    const ownButton = (set) => `<button class="se c${set.own ? " on" : ""}" data-toggle="own" aria-pressed="${set.own}">★ My List</button>`;
    async function companies(still) {
        const set = F.companies, rows = sorted(chosen(set), set.sort), open = S.company || (phone() ? "" : rows[0]?.[0] ?? "");
        const top = `${ask("companies", "Company or ticker", set.ask)}<div class="g3">${choice("sector", "Industry", sectorOptions, set.sector)}${choice("topic", "Topic", topicOptions, set.topic)}${choice("age", "Report Date", AGES, set.age)}</div><div class="g3">${choice("sort", "Order", [["3", "Newest Report First"], ["new", "Most New Warnings First"], ["cap", "Largest First"]], set.sort === "3" ? "" : set.sort)}${ownButton(set)}<span class="cnt">${plural(rows.length, "company", "companies")}</span></div>`;
        const body = rows.length ? `<table><thead><tr><th>Company</th><th>New</th><th>Rewritten</th><th>Report</th></tr></thead><tbody>${rows.slice(0, set.shown).map((row) => `<tr data-row="c:${row[0]}" ${go_to({ company: row[0] })}><td>${who(row[0], `${row[0]}${row[9][0] ? ` · ${safe(row[9][0])}` : ""}`)}</td><td class="n">${row[8]}</td><td>${row[11][0]}</td><td class="mu">${when(row[3])}</td></tr>`).join("")}</tbody></table>${more(set.shown, rows.length)}` : `<p class="empty">${set.own && !list().size ? `Your list is empty. Open a company and press ☆ My List, or add stocks to <a href="${site}/portfolio">My Stocks</a>.` : set.ask ? `No company with this name here. <button class="link" ${go_to({ word: set.ask.trim() })}>See Who Writes About “${safe(set.ask.trim())}”</button>` : "No company fits all of these."}</p>`;
        if (!open) { work(0, { find: top, list: body, mid: "", proof: "", side: "" }); return; }
        const row = of(open);
        if (!row) { work(1, { find: top, list: body, mid: `<h2>${safe(open)}</h2><p class="ans">We have no two yearly reports of this company to compare.</p><p class="sm">Foreign companies send other reports, and some are too new.</p>`, proof: "", side: "" }); return; }
        now.auto.push(`c:${open}`);
        if (!$(".work", box)) work(S.at ? 2 : S.company ? 1 : 0, { find: top, list: body, mid: '<p class="empty">Opening its report …</p>', proof: "", side: "" });
        const [texts, figures] = await Promise.all([textsOf(open), load(`${folder}/figures.json`).catch(() => ({}))]);
        if (!still()) return;
        const own = partsOf(row, texts), part = S.part || "new", tabs = [["new", row[8] > own.fresh.length ? "What’s New" : `What’s New ${own.fresh.length}`], ["re", `Rewritten ${row[11][0]}`], ["gone", `Removed ${row[11][1]}`], ["industry", "Industry"], ["years", "Five Years"], ...(texts.shares?.length > 1 ? [["shares", "Shares"]] : [])];
        const shown = { new: whatsNew, re: rewritten, gone: removed, industry, years: reportsOf, shares: prices }[part] ? part : "new", many = Object.keys(own.true).length, trueOnes = own.fresh.filter((its) => its.true).length;
        const topics = row[9].map((its) => (its === its.toUpperCase() ? its : its.toLowerCase())), lead = row[10]?.[0] || (row[8] ? `It added ${plural(row[8], "new warning", "new warnings")}${topics.length ? `, most about ${inARow(topics)}` : ""}.` : "It added no new warnings.");
        const inMid = `<div class="hd">${logo(open)}<div><h2>${safe(name(open))}</h2><p>${open} · ${safe(row[7])} · Report of ${date(row[3], true)}, compared with ${date(row[5], true)}</p></div><div class="ac">${star(open)}<button class="bt${beside.includes(open) ? " on" : ""}" data-beside="${open}">${beside.includes(open) ? "✓ Compare" : "+ Compare"}</button><button class="bt" data-file="company">↓ Excel</button></div></div><p class="ans">${safe(lead)}</p>${row[10]?.[1] ? `<p class="sm"><b>Since then:</b> ${safe(row[10][1])}</p>` : ""}
<div class="kp"><div><small>New Warnings</small><b>${row[8]}</b><small>${row[8] > own.fresh.length ? `On ${plural(own.fresh.length, "subject", "subjects")}. ` : ""}Typical US company: ${typical}</small></div>${texts.true ? `<div><small>Already True</small><b>${many ? trueOnes : "None Found"}</b><small>${many ? "It says so. May miss some" : "May miss some"}</small></div>` : ""}<div><small>Rewritten</small><b>${row[11][0]}</b><small>Old warnings, new words</small></div><div><small>Removed</small><b>${row[11][1]}</b><small>No longer there</small></div><div><small>New Text</small><b>${row[11][2]}%</b><small>Of all its warnings</small></div></div>${parts(tabs, shown)}`;
        const view = { new: whatsNew, re: rewritten, gone: removed, industry, years: reportsOf, shares: prices }[shown](row, texts, own);
        const first = S.at !== "" ? S.at : phone() ? "" : own.first ?? "";
        if (first !== "") now.auto.push(`a:${first}`);
        const its = figures[open]?.report === row[2] ? figures[open].fears : null;
        work(S.at !== "" ? 2 : S.company ? 1 : 0, { find: top, list: body, mid: inMid + view, proof: first === "" ? "" : proofOf(row, texts, own, String(first)), side: `${its ? money(its) : ""}${row[9].length ? `<h3>Others With New Warnings</h3>${facts(row[9].map((topic) => [`About ${safe(topic === topic.toUpperCase() ? topic : topic.toLowerCase())}`, `<button class="link" data-topic="${safe(topic)}">${plural(C.filter((each) => each[9].includes(topic)).length, "company", "companies")}</button>`]))}` : ""}${limits("That a warning will come true. Lawyers often add risks to protect a company from lawsuits.")}` });
    }
    const bare = (text) => text.toLowerCase().replace(/[^a-z0-9]/g, "");
    function partsOf(row, texts) { // what a company's file says, sorted once for all of its parts
        const fresh = [], lines = new Map(), seen = new Set(), marks = texts.true ?? {};
        texts.now.forEach(([text, kind, subject, line, rank, topic], place) => {
            if (kind !== 2 || seen.has(bare(text))) return;
            seen.add(bare(text));
            const its = { place, text: clean(text), subject, true: marks[place], rank: rank ?? 1e3 + place };
            const key = line ? `${topic}|${line}` : place;
            if (lines.has(key)) { const one = lines.get(key); one.all.push(place); one.true ||= Boolean(its.true); return; }
            const above = heading(clean(texts.now[place - 1]?.[1] === 0 ? texts.now[place - 1][0] : ""));
            const one = { place, all: [place], title: line ? topic : its.true?.[0] || subject || "Other", line: line || (its.true ? cut(its.true[1], 200) : above && above.length > 30 ? above : gist(its.text)).replace(/^(?:\((?:[ivx]+|[a-z]|\d+)\)\s*|[•▪·]\s*)+/, "").replace(/^(?=[a-z])/, "… "), ours: Boolean(line), true: Boolean(its.true), rank: its.rank };
            lines.set(key, one);
            fresh.push(one);
        });
        fresh.sort((one, other) => one.rank - other.rank);
        const again = [];
        seen.clear();
        texts.now.forEach(([text, kind, old, subject], place) => { if (kind === 1 && !seen.has(bare(text))) { seen.add(bare(text)); again.push({ place, old: typeof old === "number" ? texts.old[old] : null, text: clean(text), subject: typeof old === "number" ? subject : old }); } });
        return { fresh, again, gone: texts.gone ?? [], true: marks };
    }
    const wline = (row, key, head, line, flag = "") => `<div class="w" data-row="a:${key}" ${go_to({ company: row[0], part: S.part, at: key })}><button><b>${safe(head)}</b></button><span>${line}</span>${flag}</div>`;
    function whatsNew(row, texts, own) {
        own.first = own.fresh[0]?.place;
        if (!own.fresh.length) return '<p class="empty">No new warnings in this report. See what it rewrote.</p>';
        const ours = own.fresh.some((one) => one.ours);
        return `<div class="ws">${own.fresh.map((one) => wline(row, one.place, one.title, safe(one.line), one.true ? ALREADY : "")).join("")}</div><p class="nt">${row[8] > own.fresh.length ? `${row[8]} new paragraphs about ${own.fresh.length} subjects. ` : ""}${ours ? "Short lines are ours, written with the help of AI. " : "In the company’s own words. "}${texts.true ? "Already True: the company says that it has happened. Others may have happened too." : ""}</p>`;
    }
    function rewritten(row, texts, own) {
        own.first = own.again[0]?.place;
        return own.again.length ? `<div class="ws">${own.again.slice(0, people.re ?? 25).map((one) => wline(row, one.place, one.subject || "Other", safe(cut((one.old && newest(redline(one.old, one.text))[1]) || gist(one.text), 180)))).join("")}</div>${own.again.length > (people.re ?? 25) ? `<button class="bt wide" data-re>Show All ${own.again.length}</button>` : ""}<p class="nt">Each line shows the longest piece that is new. Press it to see what was taken out and put in.</p>` : '<p class="empty">It rewrote nothing.</p>';
    }
    function removed(row, texts, own) {
        own.first = own.gone.length ? `g${own.gone[0]}` : undefined;
        const place = at.get(row[0]), lost = FEARS.filter((one) => one.had.has(place) && !one.has.has(place));
        return `${own.gone.length ? `<div class="ws">${own.gone.map((old) => wline(row, `g${old}`, "Removed", safe(cut(gist(clean(texts.old[old])), 200)))).join("")}</div>` : '<p class="empty">Nothing was dropped.</p>'}${lost.length ? `<h3>No Longer Mentions</h3><div class="wd">${lost.map((one) => `<button ${go_to({ word: one.word, part: "gone", who: row[0] })}>${safe(one.label)}</button>`).join("")}</div>` : ""}<p class="nt">A warning that is gone doesn’t mean that the danger is.</p>`;
    }
    function industry(row) {
        own_first(row);
        const all = sectors.find(([sector]) => sector === row[7])?.[1] ?? [], place = at.get(row[0]), share = (one) => percent(all.filter((each) => one.has.has(each)).length, all.length), its = FEARS.filter((one) => one.has.has(place)).map((one) => [one, share(one)]), fresh = its.filter(([one]) => !one.had.has(place)).sort(([, a], [, b]) => a - b), rare = its.filter(([one]) => one.had.has(place)).sort(([, a], [, b]) => a - b).slice(0, 8), missing = FEARS.filter((one) => !one.has.has(place)).map((one) => [one, share(one)]).filter(([, many]) => many >= 50).sort(([, a], [, b]) => b - a).slice(0, 8);
        const names = (list) => `<div class="wd">${list.map(([one, many]) => `<button ${go_to({ word: one.word, who: row[0], part: one.had.has(place) ? one.has.has(place) ? "still" : "gone" : one.has.has(place) ? "new" : "" })}><b>${safe(one.label)}</b><em>${many}%</em></button>`).join("")}</div>`;
        return `<h3>Against ${plural(all.length, "Company", "Companies")} in ${safe(row[7])}</h3><table class="ht"><thead><tr><th></th><th>${safe(name(row[0]))}</th><th>Typical There</th></tr></thead><tbody>${[["New Warnings", 8], ["Rewritten", 0], ["Removed", 1], ["New Text", 2]].map(([words, key]) => { const value = (each) => (key === 8 ? each[8] : each[11][key]); return `<tr><td>${words}</td><td><b>${value(row)}${key === 2 ? "%" : ""}</b></td><td class="mu">${median(all.map((each) => value(C[each])))}${key === 2 ? "%" : ""}</td></tr>`; }).join("")}</tbody></table>${fresh.length ? `<h3>Fears It Names for the First Time in Two Reports</h3><p class="nt">Beside each, the share of the industry that names it</p>${names(fresh)}` : ""}${rare.length ? `<h3>Fears Few Others There Share</h3>${names(rare)}` : ""}${missing.length ? `<h3>Most Others Name These, It Doesn’t</h3>${names(missing)}` : ""}`;
    }
    const own_first = () => {};
    function reportsOf(row, texts) {
        const past = (texts.past ?? []).filter(([, , many]) => many !== null), since = Object.entries(texts.since ?? {});
        const list = past.map(([day, , many], place) => [day.slice(0, 4), place === past.length - 1 ? row[8] : many]), first = Number(data.years[1]) - 4, fresh = since.filter(([, [year, before]]) => !before).sort(([, [one]], [, [other]]) => other - one);
        return `${list.length ? `<h3>New Warnings in Each Report</h3><p class="nt">By the year in which the report came</p>${columns(list)}` : '<p class="empty">We have no older reports of this company.</p>'}${fresh.length ? `<h3>When It Began to Name Each Fear</h3>${facts(fresh.slice(0, 14).map(([label, [year]]) => [safe(title(label)), `Since ${year}`]))}` : ""}${since.length > fresh.length ? `<p class="nt">In ${first} or before: ${since.filter(([, [, before]]) => before).map(([label]) => safe(title(label))).join(", ")}.</p>` : ""}`;
    }
    const lines = (one, other, last) => { // two lines from 0%, with the company's or industry's name at the end
        const wide = 620, edge = phone() ? 78 : 52, high = phone() ? 300 : 210, dates = [...one, ...(other ?? [])].map(([day]) => Date.parse(day)), from = Math.min(...dates), to = Math.max(last ? Date.parse(last) : 0, ...one.map(([day]) => Date.parse(day))), values = [...one, ...(other ?? [])].map(([, value]) => value), low = Math.min(0, ...values), high_ = Math.max(0, ...values), room = (high_ - low) * .08 || 1, x = (day) => (Date.parse(day) - from) / (to - from || 1) * (wide - edge), y = (value) => 10 + (high_ + room - value) / (high_ - low + 2 * room) * (high - 40), step = [5, 10, 20, 25, 50, 100, 200].find((each) => (high_ - low) / each < 6) ?? 500;
        const path = (list) => list.filter(([day]) => Date.parse(day) <= to).map(([day, value]) => `${x(day).toFixed(1)},${y(value).toFixed(1)}`).join(" "), grid = [];
        for (let value = Math.ceil(low / step) * step; value <= high_ + room; value += step) grid.push(`<line${value ? "" : ' class="zero"'} x1="0" x2="${wide - edge}" y1="${y(value)}" y2="${y(value)}"/><text x="${wide - edge + 6}" y="${y(value) + 4}">${whole(value)}</text>`);
        return `<svg viewBox="0 0 ${wide} ${high}" role="img" aria-label="From 0% to ${whole(one.at(-1)[1])}">${grid.join("")}${other ? `<polyline class="ot2" points="${path(other)}"/>` : ""}<polyline class="ink" points="${path(one)}"/><text x="0" y="${high - 4}">${date(one[0][0], true)}</text><text x="${wide - edge}" y="${high - 4}" text-anchor="end">${date(one.at(-1)[0], true)}</text></svg>`;
    };
    function prices(row, texts) {
        const shares = texts.shares;
        return `<h3>Shares Since the Report</h3><p class="nt">Black: ${safe(name(row[0]))}. Grey: S&amp;P 500, 500 large US companies together</p>${lines(shares.map(([day, own]) => [day, own]), shares.map(([day, , other]) => [day, other]))}<table class="ht"><tbody><tr><td><b>${safe(name(row[0]))}</b></td><td class="${tone(row[11][3])}">${change(row[11][3])}</td></tr><tr><td><b>S&amp;P 500</b></td><td class="${tone(row[11][4])}">${change(row[11][4])}</td></tr></tbody></table><p class="nt">From the first close after ${date(row[3], true)} to ${date(data.priced, true)}, without dividends. We tested if companies with many new warnings did worse: they didn’t, so this is no signal.</p>`;
    }
    const money = (its) => `<h3>A Fear Beside Its Own Figures</h3>${its.map((one) => `<div class="mo-one"><b>${safe(one.fear)}</b><p class="nt">${safe(one.figure)}, in billions of dollars</p>${columns(one.values.map(([year, value]) => [year, value < 100 ? Math.round(value * 10) / 10 : Math.round(value)]))}<p class="sm">${safe(one.told)}</p></div>`).join("")}`;
    function proofOf(row, texts, own, key) {
        const head = (words) => `<h3>Supporting Evidence <small>${safe(words)}</small></h3>`, links = `${reports(row, true)}</div>`;
        if (key[0] === "g") { const old = texts.old[key.slice(1)]; return old ? `${head("Removed")}${quoted(false, "Year Before", row[5], passage(clean(old)))}${quoted(true, "Now", row[3], '<p class="mu">Nothing in the new report comes near it.</p>')}${links}` : ""; }
        const again = own.again.find((one) => one.place === Number(key));
        if (again) return `${head(again.subject || "Rewritten")}${again.old ? `<div class="q t"><small>What Changed <em>${date(row[5], true)} to ${date(row[3], true)}</em></small><p class="red">${redline(clean(again.old), again.text)}</p></div><p class="nt"><del>Crossed out</del> was taken out, <ins>marked</ins> was put in.</p>` : quoted(true, "Now", row[3], passage(again.text))}${links}`;
        const one = own.fresh.find((its) => its.all.includes(Number(key)));
        if (!one) return "";
        const text = clean(texts.now[one.place][0]), said = own.true[one.place]?.[1], spot = said ? text.replace(/\s+/g, " ").indexOf(said) : -1, core = gist(text), from = spot >= 0 ? spot : text.indexOf(core), size = spot >= 0 ? said.length : core.length, where = from >= 0 && size < text.length * .9 ? [[from, from + size]] : [], near = lastYear(texts, text, where[0] ?? [0, Math.min(text.length, 200)]);
        const others = one.all.slice(1).map((place) => `<details><summary>${safe(cut(clean(texts.now[place][0]), 70))}</summary>${passage(clean(texts.now[place][0]))}</details>`).join("");
        return `${head(one.title)}${one.ours ? `<p class="say">${safe(one.line)}</p><p class="nt">Our short version of all its paragraphs on this, written with the help of AI</p>` : ""}${quoted(false, near ? "Year Before, Nearest Words" : "Year Before", row[5], near ? `<p>${safe(near)}</p>` : '<p class="mu">No sentence like it stood in last year’s list.</p>')}${quoted(true, "Now", row[3], passage(spot >= 0 ? text.replace(/\s+/g, " ") : text, where))}${others ? `<div class="oth"><b>${plural(one.all.length - 1, "more paragraph", "more paragraphs")} on this</b>${others}</div>` : ""}${links}<h3>Why It Counts as New</h3><p class="sm">No single paragraph of the year before tells the same${one.true ? ". The company itself says that this has happened" : ""}.</p>`;
    }

    // ---------------------------------------------------------------- Full Table
    const named = ["going concern", "delisting", "material weakness"].map((word) => byWord.get(word)), yes = (one, place) => (!one ? "–" : one.has.has(place) ? (one.had.has(place) ? "Yes" : '<b class="nw">New</b>') : "–");
    const HEADS = [["name", "Company"], ["", "Industry"], ["3", "Report"], ["new", "New"], ["re", "Rewritten"], ["gone", "Removed"], ["text", "New Text"], ["", "New Warnings About"], ["", "Doubts It Survives"], ["", "May Lose Its Listing"], ["", "Weak Checks on Its Books"], ["", "Filing"]];
    function table() {
        const set = F.table, rows = sorted(chosen(set), set.sort, set.down);
        wide(`<div class="bar">${ask("table", "Company or ticker", set.ask)}${choice("sector", "Industry", sectorOptions, set.sector)}${choice("topic", "New Warnings About", topicOptions, set.topic)}${choice("age", "Report Date", AGES, set.age)}${ownButton(set)}<span class="cnt">${plural(rows.length, "company", "companies")}</span><button class="bt r" data-file="table">↓ Excel</button></div><div class="full">${rows.length ? `<table class="fullt"><thead><tr>${HEADS.map(([key, words]) => `<th class="${["Industry", "New Warnings About"].includes(words) ? "l" : ""}">${key ? `<button data-sort="${key}"${key === set.sort ? ` aria-sort="${set.down ? "descending" : "ascending"}"` : ""}>${words}${key === set.sort ? (set.down ? " ↓" : " ↑") : ""}</button>` : words}</th>`).join("")}</tr></thead><tbody>${rows.slice(0, set.shown).map((row) => { const place = at.get(row[0]); return `<tr ${go_to({ company: row[0] })}><td>${who(row[0], phone() ? `${row[0]} · ${when(row[3])}` : undefined)}</td><td class="l">${safe(short(row[7]))}</td><td>${when(row[3])}</td><td class="n">${row[8]}</td><td>${row[11][0]}</td><td>${row[11][1]}</td><td>${row[11][2]}%</td><td class="l">${safe(row[9].join(", "))}</td>${named.map((one) => `<td>${yes(one, place)}</td>`).join("")}<td><a href="${SEC}${row[2]}" target="_blank" rel="noopener">Read It ↗</a></td></tr>`; }).join("")}</tbody></table>${more(set.shown, rows.length)}` : '<p class="empty">No company fits all of these.</p>'}</div><p class="ft">Yes: its newest report names this risk, which doesn’t mean that it has happened. New: it didn’t name it a year before. A download has at most ${MOST} companies, in your order.</p>`);
    }

    // ---------------------------------------------------------------- New Warnings
    const PROVEN = `<h3>Did Earlier Warnings Come True?</h3><p class="sm">We took the reports of 2024 and 2025 and looked what happened within a year. Of six kinds of warnings, one passed our test, whose rule we wrote first.</p><div class="roll"><table class="ht"><thead><tr><th>New Warning</th><th>It Happened</th><th>Without the Warning</th><th class="l">What We Conclude</th></tr></thead><tbody><tr><td><b>It may not survive</b></td><td>7.6% <small>18 of 238 went bankrupt</small></td><td>0.4%</td><td class="l wr">A real difference. Still, 92 of 100 did not go bankrupt</td></tr><tr><td><b>It may lose its listing</b></td><td>28% <small>31 of 110 got a notice</small></td><td>2.7%</td><td class="l wr">Not proven: very small companies get more notices anyway</td></tr><tr><td><b>Debt, accounts, job cuts, write-downs</b></td><td colspan="2">Few cases or small differences</td><td class="l wr">Not proven</td></tr></tbody></table></div><p class="nt">Companies with at least $50 million of assets, also those that are gone. 32 of 50 bankruptcies came without such a new warning.</p>`;
    async function news(still) {
        const set = F.news, months = data.news;
        if (!months?.length) { wide('<p class="empty">This list is being made. Please come back tomorrow.</p>'); return; }
        const month = set.month || months[0][0];
        if (!$(".evt", box)) wide('<p class="empty">Loading the new warnings …</p>');
        const from = await load(`${folder}/news/${month}.json`), text = set.ask.trim().toLowerCase(), own = set.own ? list() : null;
        if (!still()) return;
        const rows = from.filter(([ticker, , subject, line, , kind]) => { const row = of(ticker); return row && (!text || ticker.toLowerCase() === text || row[1].toLowerCase().includes(text) || line.toLowerCase().includes(text)) && (!set.topic || subject === set.topic || kind === set.topic) && (!set.sector || row[7] === set.sector) && (!set.already || kind) && (!own || own.has(ticker)); });
        const topics = [...new Set(from.flatMap(([, , subject, , , kind]) => [subject, kind]).filter(Boolean))].sort(), monthName = (key) => new Date(`${key}-15T12:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
        const every = text || set.topic || set.already, at_ = new Map(), groups = [];
        for (const one of rows) { if (!at_.has(one[0])) { at_.set(one[0], groups.length); groups.push([]); } groups[at_.get(one[0])].push(one); }
        for (const one of groups) one.sort((a, b) => Boolean(b[5]) - Boolean(a[5]) || b[4] - a[4]);
        const drawn = groups.slice(0, set.shown);
        const proof = set.open ? await opened(set.open) : "";
        if (!still()) return;
        wide(`<div class="bar">${ask("news", "Company or any word", set.ask)}${choice("month", "Reports Of", months.map(([key, many]) => [key, `${monthName(key)} (${number(many)})`]), set.month)}${choice("topic", "Topic", [["", "All Topics"], ...topics.map((its) => [its, its])], set.topic)}${choice("sector", "Industry", sectorOptions, set.sector)}<button class="se c${set.already ? " on" : ""}" data-toggle="already" aria-pressed="${set.already}">Already True</button>${ownButton(set)}<span class="cnt">${plural(rows.length, "warning", "warnings")}</span><button class="link r" data-toggle="proven" aria-expanded="${set.proven}">Did Earlier Ones Come True?</button></div>${set.proven ? `<div class="proven">${PROVEN}</div>` : ""}<div class="full">${rows.length ? `<table class="evt"><thead><tr><th>Report</th><th>Company</th><th>Warns Of</th><th>What Is New</th><th></th></tr></thead><tbody>${drawn.map((its) => { const row = of(its[0][0]), all = every || set.whole === row[0] || its.length <= EACH + 1; return (all ? its : its.slice(0, EACH)).map(([ticker, place, subject, line, , kind], nth) => { const key = `${ticker}:${place}`; return `<tr data-news="${key}" class="${nth ? "" : "first"}${set.open === key ? " me" : ""}"><td class="mu">${nth ? "" : when(row[3])}</td><td>${nth ? "" : who(ticker, `${ticker} · ${safe(short(row[7]))}`)}</td><td><b>${safe(kind || subject || "Other")}</b></td><td class="wr"><button>${safe(line.replace(/^\([a-z]+\) /, ""))}</button></td><td>${kind ? ALREADY : ""}</td></tr>${set.open === key ? `<tr class="op"><td colspan="5">${proof}</td></tr>` : ""}`; }).join("") + (all ? "" : `<tr class="rest"><td></td><td></td><td></td><td colspan="2"><button class="link" data-whole-of="${row[0]}">${its.length - EACH} More From ${safe(name(row[0]))}</button></td></tr>`); }).join("")}</tbody></table>${more(set.shown, groups.length)}` : '<p class="empty">No new warning fits all of these.</p>'}</div><p class="ft">New: no single paragraph of the year before tells the same. Already True: the company itself says that it has happened. We miss some, so a line without the mark may be true too.</p>`);
    }
    async function opened(key) {
        const [ticker, place] = key.split(":"), row = of(ticker), texts = await textsOf(ticker), text = clean(texts.now[place]?.[0] ?? "").replace(/\s+/g, " "), said = texts.true?.[place]?.[1] ?? gist(text), from = text.indexOf(said), where = from >= 0 && said.length < text.length * .9 ? [[from, from + said.length]] : [], near = lastYear(texts, text, where[0] ?? [0, Math.min(200, text.length)]);
        return `<div class="opn">${quoted(false, near ? "Year Before, Nearest Words" : "Year Before", row[5], near ? `<p>${safe(near)}</p>` : '<p class="mu">No sentence like it stood in last year’s list.</p>')}${quoted(true, "Now", row[3], passage(text, where, 700))}<div>${facts([["New warnings in this report", row[8]], ["A typical company", typical]])}${reports(row)}<button class="bt" ${go_to({ company: ticker })}>Open ${safe(cut(name(ticker), 18))}</button></div></div></div>`;
    }

    // ---------------------------------------------------------------- Compare
    const chosenOnes = () => { const asked = S.with.toUpperCase().split(",").filter((ticker) => at.has(ticker)); return (asked.length ? asked : beside.length ? beside : PAIR).filter((ticker) => at.has(ticker)).slice(0, NEAR); };
    function compare() {
        const its = chosenOnes(), set = F.compare, sector = new Set(its.map((ticker) => of(ticker)[7])), all = sector.size === 1 ? sectors.find(([one]) => one === [...sector][0])?.[1] : null, group = all ?? [...C.keys()], label = all ? `Typical in ${[...sector][0]}` : "Typical US Company";
        const value = { new: (row) => row[8], re: (row) => row[11][0], gone: (row) => row[11][1], text: (row) => row[11][2] }, line = (words, key, unit = "") => `<tr><td>${words}</td>${its.map((ticker) => `<td><b>${value[key](of(ticker))}${unit}</b></td>`).join("")}<td class="mu">${median(group.map((place) => value[key](C[place])))}${unit}</td></tr>`;
        const sign = (one, ticker) => { const place = at.get(ticker), has = one.has.has(place), had = one.had.has(place); return has || had ? `<button ${go_to({ word: one.word, who: ticker, part: has && had ? "still" : has ? "new" : "gone" })}>${has ? (had ? "Yes" : '<b class="nw">New</b>') : '<span class="mu">Dropped</span>'}</button>` : '<span class="mu">–</span>'; };
        const weight = (one) => its.reduce((sum, ticker) => { const place = at.get(ticker), has = one.has.has(place), had = one.had.has(place); return sum + (has !== had ? 10 : 0) + (has ? 1 : 0); }, 0) + (its.every((ticker) => one.has.has(at.get(ticker)) && one.had.has(at.get(ticker))) ? -9 : 0);
        const fearsOf = FEARS.map((one) => [weight(one), one]).filter(([much, one]) => much || its.some((ticker) => one.has.has(at.get(ticker)))).sort(([one], [other]) => other - one).map(([, one]) => one), shown = set.all ? fearsOf : fearsOf.slice(0, 14);
        wide(`<div class="bar">${its.length < NEAR ? `<span class="add">${ask("compare", "Add a company")}<span class="sug" hidden></span></span>` : `<span class="cnt">${NEAR} companies at most</span>`}<button class="bt" data-alike>Similar Companies</button>${list().size ? '<button class="bt" data-ours>My List</button>' : ""}<span class="r"><button class="bt" data-copy>Copy Link</button> <button class="bt" data-file="compare">↓ Excel</button></span></div><div class="full"><table class="cmp"><thead><tr><th></th>${its.map((ticker) => `<th><span class="who">${logo(ticker)}<span><button class="link" ${go_to({ company: ticker })}>${safe(name(ticker))}</button><small>${ticker} · ${when(of(ticker)[3])}</small></span><button class="x" data-drop="${ticker}" aria-label="Take out ${safe(name(ticker))}">×</button></span></th>`).join("")}<th>${safe(label)}</th></tr></thead><tbody><tr class="gr"><td colspan="${its.length + 2}">What Changed in the Newest Report</td></tr>${line("New Warnings", "new")}${line("Rewritten", "re")}${line("Removed", "gone")}${line("New Text", "text", "%")}<tr><td>New Warnings Mostly About</td>${its.map((ticker) => `<td class="wr">${safe(of(ticker)[9].slice(0, 2).join(", ") || "–")}</td>`).join("")}<td></td></tr><tr class="gr"><td colspan="${its.length + 2}">Which Fears They Name</td></tr>${shown.map((one) => { const share = (key) => percent(group.filter((place) => one[key].has(place)).length, group.length); return `<tr><td><b>${one.word === "artificial intelligence" ? "The Words “Artificial Intelligence”" : safe(one.label)}</b></td>${its.map((ticker) => `<td>${sign(one, ticker)}</td>`).join("")}<td class="mu">${share("has")}%, was ${share("had")}%</td></tr>`; }).join("")}</tbody></table>${shown.length < fearsOf.length ? `<button class="bt wide" data-allfears>Show All ${fearsOf.length} Fears</button>` : ""}</div><p class="ft">New: in the newest report and not in the one before. Dropped: only in the one before. Press one to read the text. A fear counts by its words, so “artificial intelligence” leaves out “AI tools”. The last column is the share of ${all ? "the industry" : "all companies"} that names it.</p>`);
    }
    function alike(ticker) { const row = of(ticker), same = C.filter((each) => each[7] === row[7] && each !== row && each[6]); return [ticker, ...same.sort((one, other) => Math.abs(Math.log(one[6] / (row[6] || 1e9))) - Math.abs(Math.log(other[6] / (row[6] || 1e9)))).slice(0, NEAR - 1).map(([its]) => its)]; }
    const putBeside = (its) => { beside = [...new Set(its)].slice(0, NEAR); store("fears-compare", beside); go(link({ view: "compare", with: beside.join(",") }), true); };

    // ---------------------------------------------------------------- Alerts
    async function alerts(still) {
        const own = [...list()].sort((one, other) => (of(one)[3] < of(other)[3] ? 1 : -1)), news = new Set(visit.news), recent = own.filter((ticker) => news.has(ticker) || of(ticker)[3] >= since(45)), quiet = own.filter((ticker) => !recent.includes(ticker));
        const marks = new Map(await Promise.all(recent.slice(0, 12).map(async (ticker) => [ticker, await textsOf(ticker).then((texts) => partsOf(of(ticker), texts).fresh).catch(() => [])])));
        if (!still()) return;
        const card = (ticker) => { const row = of(ticker), fresh = [...(marks.get(ticker) ?? [])].sort((one, other) => other.true - one.true).slice(0, 3); return `<article class="al"><div class="hd">${logo(ticker)}<div><h3><button ${go_to({ company: ticker })}>${safe(name(ticker))}</button>${news.has(ticker) ? ' <em class="tg hp">New Since Your Last Visit</em>' : ""}</h3><p>Report of ${date(row[3], true)} · ${row[8] ? `${plural(row[8], "new warning", "new warnings")}, typical ${typical}` : "No new warnings"}</p></div><button class="bt" ${go_to({ company: ticker })}>Open</button></div>${fresh.map((one) => `<div class="w" ${go_to({ company: ticker, at: one.place })}><button><b>${safe(one.title)}</b></button><span>${safe(one.line)}</span>${one.true ? ALREADY : ""}</div>`).join("")}</article>`; };
        const follow = words.map((word) => byWord.get(word.toLowerCase()) ?? null).filter(Boolean), fresh = (one) => one.started.filter((place) => C[place][3] >= since(30)).sort((a, b) => (C[a][3] < C[b][3] ? 1 : -1));
        wide(`<div class="narrow"><h2>${own.length ? `${plural(own.length, "company", "companies")} in your list, ${recent.length ? `${recent.length} with a report in the past 45 days` : "none with a report in the past 45 days"}` : "Follow your companies and fears here"}</h2><p class="sm">${own.length ? "Your stocks from My Stocks are here by themselves. Add others below." : "Add a company, and its next yearly report shows up here with what it newly warns of."} The list stays in this browser. You see news when you open the page. We don’t send emails yet.</p><div class="bar"><span class="add">${ask("alerts", "Add a company")}<span class="sug" hidden></span></span></div>${recent.map(card).join("")}${follow.length ? `<h3>Fears You Follow</h3>${follow.map((one) => { const its = fresh(one); return `<article class="al"><div class="hd"><div><h3><button ${go_to({ word: one.word })}>${safe(one.label)}</button></h3><p>${plural(one.now.length, "company names", "companies name")} it, against ${number(one.old.length)} a year before</p></div><button class="bt" data-follow="${safe(one.word)}">Stop</button></div><p class="sm">${its.length ? `New in the past 30 days: ${its.slice(0, 6).map((place) => `<button class="link" ${go_to({ word: one.word, who: C[place][0] })}>${safe(name(C[place][0]))}</button>`).join(", ")}${its.length > 6 ? ` and ${its.length - 6} more` : ""}.` : "Nobody new in the past 30 days."}</p></article>`; }).join("")}` : `<h3>Fears You Follow</h3><p class="sm">Open a fear in <button class="link" ${go_to({})}>Current Fears</button> and press + Alert.</p>`}${quiet.length ? `<h3>No New Report Lately</h3><table class="nm"><tbody>${quiet.map((ticker) => `<tr ${go_to({ company: ticker })}><td>${who(ticker)}</td><td class="l">${plural(of(ticker)[8], "new warning", "new warnings")}</td><td class="mu">${date(of(ticker)[3], true)}</td></tr>`).join("")}</tbody></table>` : ""}</div>`);
    }

    // ---------------------------------------------------------------- Past Scares
    const after = (days) => (days === null ? "Not Yet" : days < 60 ? `${days} days` : days < 700 ? `${Math.round(days / 30.44)} months` : `${(days / 365.25).toFixed(1).replace(".0", "")} years`);
    const backAt = (rows, place) => { const its = rows.map((one) => one.parts[0].now[place]).filter((value) => value !== null); return percent(its.filter((value) => value >= 0).length, its.length); };
    async function scares(still) {
        const set = F.scares;
        if (S.view === "ai-news" || S.view === "leaders") set.kind = S.view; else if (S.scare || S.view === "scares") set.kind = "all";
        const [past, days] = await Promise.all([load(`${folder}/past.json`), load(`${folder}/scares.json`)]);
        if (!still()) return;
        if (S.day) set.kind = days.house.some((one) => one.day === S.day) && !days.days.some((one) => one.day === S.day) ? "leaders" : "ai-news";
        const every = past.scares, text = set.ask.trim().toLowerCase(), news = set.kind === "all" ? null : set.kind === "leaders" ? days.house : days.days;
        const markets = [...new Set(every.flatMap((one) => one.parts.map((its) => its.name)))].sort(), allYears = [...new Set(every.map((one) => one.day.slice(0, 4)))];
        const top = `${pills("scares", [["all", `All Scares <small>${every.length}</small>`], ["ai-news", "AI News"], ["leaders", "White House"]], set.kind)}${ask("scares", "Find a scare", set.ask)}${news ? "" : `<div class="g3 g2">${choice("market", "Market or Industry", [["", "All"], ...markets.map((its) => [its, its])], set.market)}${choice("year", "Year", [["", "All Years"], ...allYears.map((its) => [its, its])], set.year)}</div>`}`;
        const rows = news ? news.filter((one) => !text || one.title.toLowerCase().includes(text) || one.who.toLowerCase().includes(text) || one.shares.some((share) => share[7].toLowerCase().includes(text))) : every.filter((one) => (!text || one.title.toLowerCase().includes(text) || one.why.toLowerCase().includes(text)) && (!set.market || one.parts.some((its) => its.name === set.market)) && (!set.year || one.day.startsWith(set.year)));
        const body = !rows.length ? '<p class="empty">No scare fits this.</p>' : news ? `<table><thead><tr><th>Day</th><th>Worst Share</th></tr></thead><tbody>${rows.map((one) => { const worst = one.shares.toSorted((a, b) => a[2] - b[2])[0]; return `<tr data-row="d:${one.day}" ${go_to({ day: one.day })}><td><button class="tt">${safe(one.title)}</button><small>${safe(one.who)} · ${date(one.day, true)}</small></td><td><span class="rd">${whole(worst[2])}</span><small>${safe(shortName(worst[7]))}</small></td></tr>`; }).join("")}</tbody></table>` : `<table><thead><tr><th>Past Scare</th><th>First Drop</th><th>Back After</th></tr></thead><tbody>${rows.map((one) => { const its = one.parts.find((each) => each.name === set.market) ?? one.parts[0]; return `<tr data-row="s:${one.day}" ${go_to({ scare: one.day })}><td><button class="tt">${safe(one.title)}</button><small>${safe(its.name)} · ${date(one.day, true)}</small></td><td class="rd">${whole(its.now[0])}</td><td>${after(its.back)}</td></tr>`; }).join("")}</tbody></table>`;
        const one = S.scare ? every.find((its) => its.day === S.scare) : null, dayOf = S.day ? [...days.days, ...days.house].find((its) => its.day === S.day) : null;
        const [mid, side] = one ? oneScare(one, every) : dayOf ? oneDay(dayOf, days) : news ? newsDays(news, set.kind) : allScares(every, rows, past.usual);
        work(one || dayOf ? 1 : 0, { find: top, list: body, mid, proof: "", side }, one || dayOf ? "" : "together");
    }
    const waiting = (rows, days) => { // the share of scares whose old price wasn't back after so many days. A scare that is younger counts only as long as it is known
        let share = 1;
        const its = rows.map((one) => [one.parts[0].back ?? (Date.parse(data.priced) - Date.parse(one.day)) / 864e5, one.parts[0].back !== null]);
        for (const day of [...new Set(its.filter(([long, back]) => back && long <= days).map(([long]) => long))].sort((one, other) => one - other)) share *= 1 - its.filter(([long, back]) => back && long === day).length / its.filter(([long]) => long >= day).length;
        return share;
    };
    const backIn = (rows) => [...new Set(rows.map((one) => one.parts[0].back).filter((days) => days !== null))].sort((one, other) => one - other).find((days) => waiting(rows, days) <= .5) ?? null;
    const lowest = ([one, dots]) => Math.min(one.parts[0].now[0], ...(Date.parse(one.parts[0].low[1]) - Date.parse(one.parts[0].path[0][0]) <= 366 * 864e5 ? [one.parts[0].low[0]] : []), ...dots.map(([, value]) => value));
    function allScares(every, rows, usual) {
        const wide = 620, high = phone() ? 380 : 290, left = phone() ? 64 : 42, right = phone() ? 92 : 64, limit = F.scares.each ? 60 : 30, steps = F.scares.each ? [50, 25, 0, -25, -50] : [20, 10, 0, -10, -20], x = (days) => left + days / 365 * (wide - left - right), y = (value) => 10 + (limit - value) / (2 * limit) * (high - 40);
        const filtered = rows.length !== every.length && rows.length, used = filtered ? rows : every, path = (one) => { const its = one.parts[0].path, from = Date.parse(its[0][0]); return its.map(([day, value]) => [(Date.parse(day) - from) / 864e5, value]).filter(([days]) => days <= 366); };
        const all = used.map((one) => [one, path(one)]), middle = [];
        for (let days = 0; days <= 364; days += 14) { const its = all.filter(([, dots]) => dots.at(-1)[0] >= days - 4).map(([, dots]) => dots.reduce((near, dot) => (Math.abs(dot[0] - days) < Math.abs(near[0] - days) ? dot : near))[1]); if (its.length >= 8) { its.sort((one, other) => one - other); const part = (share) => its[Math.round((its.length - 1) * share)]; middle.push([days, median(its), part(.25), part(.75), its.length]); } }
        const each = F.scares.each || !middle.length;
        const draws = (dots) => dots.map(([days, value]) => `${x(Math.min(days, 365)).toFixed(0)},${y(value).toFixed(1)}`).join(" "), ends = middle.at(-1);
        const picture = `<svg class="crowd" viewBox="0 0 ${wide} ${high}" role="img" aria-label="${used.length} scares, each for one year from the price before it"><clipPath id="in"><rect x="${left}" y="6" width="${wide - left - right}" height="${high - 34}"/></clipPath>${steps.map((value) => `<line${value ? "" : ' class="zero"'} x1="${left}" x2="${wide - right}" y1="${y(value)}" y2="${y(value)}"/><text x="0" y="${y(value) + 4}">${whole(value)}</text>`).join("")}<g clip-path="url(#in)">${each ? "" : `<polygon class="half" points="${draws(middle.map(([days, , low]) => [days, low]))} ${draws(middle.map(([days, , , high_]) => [days, high_]).reverse())}"/>`}${!each ? "" : all.map(([one, dots]) => `<polyline class="${dots.at(-1)[1] >= 0 ? "g" : "r"}" points="${draws(dots)}" ${go_to({ scare: one.day })}><title>${safe(one.title)}</title></polyline>`).join("")}${middle.length ? `<polyline class="ink" points="${draws(middle)}"/>` : ""}</g>${ends ? `<text class="big" x="${wide - right + 6}" y="${y(ends[1]) + 4}">Typical</text><text x="${wide - right + 6}" y="${y(ends[1]) + (phone() ? 26 : 19)}">${whole(ends[1])}</text>` : ""}${[[0, "Price Before", "start"], [182, "6 Months", "middle"], [365, "1 Year", "end"]].map(([days, words, anchor]) => `<text x="${x(days)}" y="${high - 4}" text-anchor="${anchor}">${words}</text>`).join("")}</svg>`;
        const byYear = Object.entries(grouped(used, (one) => one.day.slice(0, 4))).sort(([one], [other]) => other - one), good = (one) => { const its = one.parts[0]; return its.now[5] !== null ? its.now[5] >= 0 : its.back !== null; }, year = data.until.slice(0, 4);
        return [`<h2>All Past Scares</h2><p class="sub">${used.length} sharp falls since ${used.at(-1).day.slice(0, 4)}, in the whole market or one industry</p><p class="ans">${filtered ? `${plural(used.length, "scare", "scares")} that you chose.` : `One year later, ${backAt(every, 5)} of 100 were above the price before the fall. After 3 months it was ${backAt(every, 1)} of 100.`}</p><h3>${each ? "Every Scare" : "The Typical Scare"} for a Year</h3><p class="nt">${each ? `Each line starts at the price before the fall. Green ended above it, red below.${middle.length ? " Black is the middle one." : ""} Lines beyond 60% leave the picture` : `Black: the middle of ${used.length} scares, from the price before the fall. Shaded: the middle half of them, so a quarter did better and a quarter worse`}</p>${picture}${middle.length ? `<button class="bt" data-toggle="each" aria-pressed="${each}">${each ? "Show the Typical Scare" : "Show Every Scare"}</button>` : ""}<h3>Year by Year</h3><p class="nt">A dot is a scare: green was above its old price one year later, red below${byYear.some(([, list]) => list.some((one) => one.parts[0].now[5] === null)) ? ". Where the year isn’t over, green has been back above it and grey not yet" : ""}</p><div class="yy">${byYear.slice(0, F.scares.years).map(([its, list]) => `<details${list.some((one) => one.day === S.scare) ? " open" : ""}><summary><b>${its}</b><span class="dots">${list.map((one) => `<i class="${good(one) ? "g" : one.parts[0].now[5] === null ? "yet" : ""}"></i>`).join("")}</span><span class="wr">${safe(list[0].title)}${list.length > 1 ? ` and ${list.length - 1} more` : ""}</span><small>${list.filter(good).length} of ${list.length} above${Number(its) >= Number(year) - 1 && list.some((one) => one.parts[0].now[5] === null) ? " so far" : " after a year"}</small></summary>${list.map((one) => `<button ${go_to({ scare: one.day })}>${safe(one.title)} <small>${safe(one.parts[0].name)} · ${date(one.day)}</small></button>`).join("")}</details>`).join("")}</div>${byYear.length > F.scares.years ? `<button class="bt wide" data-years>Show All ${byYear.length} Years</button>` : ""}`,
            `<h3>How Long It Took</h3>${facts([["Typical time until the old price was back", `<b>${backIn(used) === null ? "Not Known Yet" : after(backIn(used))}</b>`], ["Typical deepest fall within a year", `<b>${whole(median(all.map(lowest)))}</b>`], ["Deepest of all", `<b>${whole(Math.min(...all.map(lowest)))}</b>`]])}<p class="nt">Typical means the middle one. Scares that aren’t back yet count as still waiting.</p><table class="ht rec"><thead><tr><th>After</th><th>Back at Least Once</th><th>Above on That Day</th><th>Scares</th></tr></thead><tbody>${[["3 months", 1, 91], ["4 months", 2, 122], ["5 months", 3, 152], ["1 year", 5, 365]].map(([words, place, days]) => { const many = used.filter((one) => one.parts[0].now[place] !== null).length; return `<tr><td>${words}</td><td>${many ? `${Math.round((1 - waiting(used, days)) * 100)}%` : "–"}</td><td><b>${many ? `${backAt(used, place)}%` : "–"}</b></td><td class="mu">${many}</td></tr>`; }).join("")}</tbody></table><p class="nt">A price can come back and fall again, so the two columns differ. Both compare with the last price before the fall.</p><h3>If You Count From the Day of the Scare</h3><p class="sm">By that day prices had already fallen, so more were higher later. Here for the S&amp;P 500, 500 large US companies together.</p>${facts(usual.rose.flatMap(([months, scare, other]) => [[`Higher ${months === 12 ? "1 year" : `${months} months`} after a scare`, `<b>${scare}%</b>`], ["After any other day", `${other}%`]]))}<p class="nt">It rose less often after a scare than after other days. Yet the middle result after 3 months was higher: ${whole(usual.middle[0][1])} against ${whole(usual.middle[0][2])}.</p><h3>What Counts as a Scare</h3><p class="sm">The S&amp;P 500 fell 5%, or one industry 10%, within ten trading days. We wrote this rule before we counted.</p>${limits("What comes next. What happened after one fall can’t tell how another ends.")}`];
    }
    function oneScare(one, every) {
        const first = one.parts[0], year = one.day.slice(0, 4), heads = phone() ? ["Drop", "3 Mo.", "4 Mo.", "5 Mo.", "Dec 31", "1 Yr."] : ["First Drop", "3 Months", "4 Months", "5 Months", `End of ${year}`, "1 Year"], market = one.beside ?? (first.name === "S&P 500" ? null : one.parts.find((its) => its.name === "S&P 500")), row = (words, values) => `<tr><td><b>${words}</b></td>${values.map((value) => `<td class="${tone(value)}">${change(value)}</td>`).join("")}</tr>`;
        const place = every.indexOf(one), word = AFTER[one.day], its = word && byWord.get(word.toLowerCase()), hard = one.shares.slice(0, 5), back = (at) => hard.filter(([, , values]) => values[at] !== null && values[at] >= 0).length, known = (at) => hard.filter(([, , values]) => values[at] !== null).length;
        return [`<h2>${safe(one.title)}</h2><p class="sub">${date(one.day, true)} · ${one.parts.map((its) => safe(its.name)).join(" and ")}${one.source ? ` · <a href="${safe(one.source)}" target="_blank" rel="noopener">Read the News ↗</a>` : ""}</p><p class="ans">${one.why ? safe(one.why) : "We found no single reason that we can prove."} ${first.name === "S&P 500" ? "The market" : `Shares of ${safe(first.name.toLowerCase())}`} ${first.back === null ? (Number(year) < Number(data.until.slice(0, 4)) - 1 ? "never got back to the old price in the time we follow." : "aren’t back at the old price yet.") : `needed ${after(first.back)} to get back to the old price.`}</p><h3>${first.path.length > 45 ? "One Year of Prices" : "Prices So Far"}</h3><p class="nt">Black: ${safe(first.name)}.${market?.path ? " Grey: S&amp;P 500, 500 large US companies together" : ""}</p>${lines(first.path, market?.path)}<div class="roll"><table class="ht six"><thead><tr><th>Industry</th>${heads.map((words) => `<th>${words}</th>`).join("")}</tr></thead><tbody>${one.parts.map((its) => row(safe(its.name), its.now)).join("")}${one.beside ? row("S&amp;P 500", one.beside.now) : ""}</tbody></table></div>${hard.length ? `<h3>Hardest Hit</h3><div class="roll"><table class="ht six"><thead><tr><th>Company</th>${heads.map((words) => `<th>${words}</th>`).join("")}</tr></thead><tbody>${hard.map(([ticker, words, values]) => row(at.has(ticker) ? `<button class="link" ${go_to({ company: ticker })}>${safe(shortName(words))}</button>` : safe(shortName(words)), values)).join("")}</tbody></table></div>` : ""}<p class="nt">What happened once doesn’t show what comes next.</p>`,
            `<h3>How Far It Fell</h3>${facts([[`Lowest point of ${first.name === "S&P 500" ? "the market" : safe(first.name.toLowerCase())}`, whole(first.low[0]), "rd"], ["Reached on", date(first.low[1], true)], ["Back at the old price after", after(first.back)], ...(known(1) ? [["Hardest hit, back after 3 months", `${back(1)} of ${known(1)}`]] : []), ...(known(5) ? [["Hardest hit, back after 1 year", `${back(5)} of ${known(5)}`]] : [])])}${one.gone?.length ? `<h3>Companies That Didn’t Survive</h3>${one.gone.map(([words, what, source]) => `<p class="sm"><b>${safe(words)}</b><br>${safe(what)}. <a href="${safe(source)}" target="_blank" rel="noopener">Source ↗</a></p>`).join("")}` : ""}${its ? `<h3>Who Still Names It Today</h3><p class="sm"><b>${plural(its.now.length, "company names", "companies name")}</b> ${safe(its.said)} in their newest warnings, against ${number(its.old.length)} a year before.</p><p><button class="link" ${go_to({ word: its.word })}>See These Companies</button></p>` : ""}<h3>Other Scares</h3>${facts([["Before", every[place + 1]], ["After", every[place - 1]]].filter(([, other]) => other).map(([words, other]) => [words, `<button class="link" ${go_to({ scare: other.day })}>${safe(other.title)}</button>`]))}${limits("That the fear was wrong because prices came back. Only companies whose shares still trade are listed, so the worst cases can be missing.")}`];
    }
    const pathOf = (one, key) => { const own = key === "S&P 500" ? null : one.shares.find((share) => share[0] === key); return [own ? own[2] : one.market[0], ...one.months[key], own ? own[5] : one.market[3]]; };
    function oneDay(one, days) {
        const year = one.day.slice(0, 4), heads = phone() ? ["Day", "3 Mo.", "4 Mo.", "5 Mo.", "Dec 31", "Now"] : ["That Day", "3 Months", "4 Months", "5 Months", `End of ${year}`, "Now"], same = days.until.startsWith(year), keep = (values) => (same ? values.filter((_, place) => place !== 4) : values), row = (words, values) => `<tr><td>${words}</td>${keep(values).map((value) => `<td class="${tone(value)}">${change(value)}</td>`).join("")}</tr>`, before = one.shares.filter((share) => share[6]), ahead = one.shares.filter((share) => share[5] !== null && share[5] > one.market[3]).length;
        return [`<h2>${safe(one.title)}</h2><p class="sub">${safe(one.who)} · ${safe(one.on)}${one.source ? ` · <a href="${safe(one.source)}" target="_blank" rel="noopener">Read It ↗</a>` : ""}</p><p class="ans">${safe(one.said)}</p>${one.later ? `<h3>What Came of It</h3><p class="sm">${safe(one.later[0])} <a href="${safe(one.later[1])}" target="_blank" rel="noopener">Source ↗</a></p>` : ""}<h3>What the Shares Did</h3><p class="nt">Since the close before the fall</p><div class="roll"><table class="ht six"><thead><tr><th>Company</th>${keep(heads).map((words) => `<th>${words}</th>`).join("")}</tr></thead><tbody>${one.shares.map((share) => row(at.has(share[0]) ? `<button class="link" ${go_to({ company: share[0] })}>${safe(shortName(share[7]))}</button>` : `<b>${safe(shortName(share[7]))}</b>`, pathOf(one, share[0]))).join("")}${row("<b>S&amp;P 500</b>", pathOf(one, "S&P 500"))}</tbody></table></div><p class="nt">${ahead} of ${one.shares.length} ${one.shares.length === 1 ? "share is" : "shares are"} now ahead of the S&amp;P 500. Shares move for many reasons, and more so with time.</p>`,
            before.length ? `<h3>Had Already Warned of It</h3><p class="nt">What stood in their reports before that day</p>${before.slice(0, 5).map((share) => `<div class="q"><small>${safe(shortName(share[7]))} <em>${date(share[6][0], true)}</em></small><p>${safe(cut(share[6][2], 420))}</p><p><a href="${SEC}${share[6][1]}" target="_blank" rel="noopener">Read the Report ↗</a></p></div>`).join("")}` : limits("That the fear was right or wrong.")];
    }
    function newsDays(list, kind) {
        const values = (place) => list.flatMap((one) => { const market = pathOf(one, "S&P 500")[place]; return one.shares.map((share) => pathOf(one, share[0])[place]).filter((value) => value !== null && value !== undefined && market !== null).map((value) => value - market); }), ahead = (place) => { const its = values(place); return [percent(its.filter((value) => value > 0).length, its.length), its.length]; }, three = ahead(1), gap = median(values(5)), groups = Object.entries(grouped(list.flatMap((one) => one.shares.map((share) => [share[1], share[5] > one.market[3]])), ([group]) => group)).map(([group, its]) => [group, its.filter(([, good]) => good).length, its.length]).sort((one, other) => other[2] - one[2]), what = kind === "leaders" ? "news from the White House" : "news about AI", said = list.flatMap((one) => one.shares).filter((share) => share[6]).length;
        return [`<h2>${kind === "leaders" ? "Falls on White House News" : "Falls on AI News"}</h2><p class="sub">${list.length} days since ${new Date(`${list.at(-1).day}T12:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" })} on which ${what} made shares fall</p><p class="ans">3 months later, ${three[0]} of 100 of these shares had done better than the market. The typical share is now ${Math.abs(gap).toFixed(0)}% ${gap >= 0 ? "ahead of" : "behind"} it.</p><h3>How Many Shares Were Ahead of the Market</h3><p class="nt">Against the S&amp;P 500, 500 large US companies together, since the close before the fall</p><div class="hz">${[["3 months later", 1], ["4 months later", 2], ["5 months later", 3], ["Now", 5]].map(([words, place]) => { const [share, all] = ahead(place); return bar(words, share, `of ${all}`); }).join("")}</div><h3>Every Day</h3><div class="ws">${list.map((one) => `<div class="w" ${go_to({ day: one.day })}><button><b>${safe(one.title)}</b></button><span>${safe(cut(one.said, 150))}</span><small>${date(one.day, true)}</small></div>`).join("")}</div>`,
            `<h3>By Kind of Company</h3><p class="nt">How many are now ahead of the market</p>${facts(groups.slice(0, 10).map(([group, good, all]) => [safe(group), `${good} of ${all}`]))}<h3>They Had Warned Before</h3><p class="sm">In ${said} of ${list.flatMap((one) => one.shares).length} cases, the company’s own report already named this danger.</p><h3>Which Days Count</h3><p class="sm">News reports named it as the reason, and the shares they named did at least 5% worse than the S&amp;P 500 that day. Days on which shares hardly moved aren’t here, so this doesn’t show how often ${what} scares investors.</p>`];
    }

    // ---------------------------------------------------------------- downloads, at most MOST rows
    async function file(kind) {
        const report = (row) => `${SEC}${row[2]}`;
        if (kind === "fear") {
            const one = await fearOf(S.word || data.lead[0][1]), part = GROUPS[S.part] ? S.part : "new", ties = await tiesOf(one);
            return download([["Company", "Ticker", "Industry", "Report", "In Short", "Own Tie", "Filing"], ...namers(one, part).slice(0, MOST).map((place) => { const row = C[place], line = part === "gone" ? "" : saidOf(one)[row[0]]; return [row[1], row[0], row[7], row[3], Array.isArray(line) ? line[1] : line ?? "", part === "gone" ? "" : ties[row[0]] ?? "", report(row)]; })], `Fear ${one.label.replace(/[^\w ]/g, "")}`);
        }
        if (kind === "company") {
            const ticker = S.company || now.auto.find((its) => its.startsWith("c:")).slice(2), row = of(ticker), texts = await textsOf(ticker), own = partsOf(row, texts);
            return download([["What", "Subject", "In Short", "Already True", "Text"], ...own.fresh.map((one) => ["New", one.title, one.line, one.true ? "Yes" : "", clean(texts.now[one.place][0])]), ...own.again.map((one) => ["Rewritten", one.subject, "", "", one.text]), ...own.gone.map((place) => ["Removed", "", "", "", clean(texts.old[place])])].slice(0, MOST + 1), `${ticker} Warnings`);
        }
        if (kind === "compare") { const its = chosenOnes(); return download([["", ...its.map(name)], ["New Warnings", ...its.map((ticker) => of(ticker)[8])], ["Rewritten", ...its.map((ticker) => of(ticker)[11][0])], ["Removed", ...its.map((ticker) => of(ticker)[11][1])], ["New Text %", ...its.map((ticker) => of(ticker)[11][2])], ...FEARS.map((one) => [one.label, ...its.map((ticker) => { const place = at.get(ticker); return one.has.has(place) ? (one.had.has(place) ? "Yes" : "New") : one.had.has(place) ? "Dropped" : ""; })])], "Compare Fears"); }
        const set = F.table;
        return download([["Company", "Ticker", "Industry", "Report", "New", "Rewritten", "Removed", "New Text %", "New Warnings About", "Filing"], ...sorted(chosen(set), set.sort, set.down).slice(0, MOST).map((row) => [row[1], row[0], row[7], row[3], row[8], row[11][0], row[11][1], row[11][2], row[9].join(", "), report(row)])], "Company Fears");
    }

    // ---------------------------------------------------------------- presses and typing
    const setOf = () => F[S.tab] ?? {};
    on(root, "click", (event) => {
        const button = event.target.closest("button, a, [data-go], [data-news]");
        if (!event.target.closest(".menu, [data-more]")) $(".menu").hidden = true;
        $(".more").setAttribute("aria-expanded", String(!$(".menu").hidden));
        if (!button || button.tagName === "A") return;
        const its = button.dataset, own = button.closest("[data-go]");
        if (its.tab) { const view = { overview: "", fears: "fears", companies: "companies", table: "rankings", news: "warnings", compare: "compare", alerts: "alerts", scares: "scares" }[its.tab]; F.scares.kind = "all"; go(link({ view })); return; }
        if ("more" in its) { const menu = $(".menu"); menu.innerHTML = TABS.slice(3).map(([key, words]) => `<button data-tab="${key}"${key === S.tab ? " aria-current" : ""}>${words}</button>`).join(""); menu.hidden = !menu.hidden; button.setAttribute("aria-expanded", String(!menu.hidden)); return; }
        if ("every" in its) { F.fears.shown = 999; draw(); return; }
        if (its.bubble) { O.word = its.bubble; draw().then(() => { all("[data-bubble]", box).find((one) => one.dataset.bubble === O.word)?.focus({ preventScroll: true }); if (phone()) $(".hero", box).scrollIntoView({ block: "nearest", behavior: "smooth" }); }); return; }
        if (its.after) { O.after = Number(its.after); draw(); return; }
        if (its.pill) { if (its.pill === "heat") { F.fears.heat = its.value; draw(); } else if (its.pill === "fears") { F.fears.kind = its.value; draw(); } else { F.scares.kind = its.value; F.scares.ask = ""; go(link({ view: its.value === "all" ? "scares" : its.value }), true); } return; }
        if (its.heat) { F.fears.sector = its.sector; $(".mid", box).scrollTop = 0; const one = byWord.get(its.heat.toLowerCase()), inside = (key) => one?.[key].some((place) => C[place][7] === its.sector); go(link({ word: its.heat, part: F.fears.heat !== "now" && inside("started") ? "new" : inside("still") ? "still" : inside("started") ? "new" : "gone" })); return; }
        if (its.part) { const part = its.part; people.re = undefined; go(link(S.tab === "fears" ? { word: S.word || data.lead[0][1], part } : { company: S.company || now.auto.find((one) => one.startsWith("c:")).slice(2), part }), true); return; }
        if (its.wholeOf) { F.news.whole = its.wholeOf; draw(); return; }
        if (its.toggle) { const set = setOf(); set[its.toggle] = !set[its.toggle]; draw(); return; }
        if ("next" in its) { if (button.closest(".mid")) people.shown += STEP; else setOf().shown += STEP; draw(); return; }
        if ("years" in its) { F.scares.years = 99; draw(); return; }
        if ("re" in its) { people.re = 1e3; draw(); return; }
        if (its.sort) { const set = F.table; set.down = set.sort === its.sort ? !set.down : its.sort !== "name"; set.sort = its.sort; draw(); return; }
        if (its.star) { mine = mine.includes(its.star) ? mine.filter((one) => one !== its.star) : [...mine, its.star]; store("fears-list", mine); draw(); return; }
        if (its.follow) { words = words.includes(its.follow) ? words.filter((one) => one !== its.follow) : [...words, its.follow]; store("fears-words", words); draw(); return; }
        if (its.beside) { if (beside.includes(its.beside)) beside = beside.filter((one) => one !== its.beside); else beside = [...beside.slice(-(NEAR - 1)), its.beside]; store("fears-compare", beside); draw(); return; }
        if (its.drop) { putBeside(chosenOnes().filter((one) => one !== its.drop)); return; }
        if (its.add) { if (S.tab === "compare") putBeside([...chosenOnes(), its.add]); else { mine = [...new Set([...mine, its.add])]; store("fears-list", mine); draw(); } return; }
        if ("alike" in its) { putBeside(alike(chosenOnes()[0] ?? PAIR[0])); return; }
        if ("ours" in its) { putBeside([...list()]); return; }
        if ("allfears" in its) { F.compare.all = true; draw(); return; }
        if (its.topic) { Object.assign(F.companies, { topic: its.topic, shown: STEP }); go(link({ view: "companies" })); return; }
        if ("copy" in its) { navigator.clipboard?.writeText(location.origin + location.pathname + link({ view: "compare", with: chosenOnes().join(",") })).then(() => { button.textContent = "Copied"; setTimeout(() => { button.textContent = "Copy Link"; }, 1500); }).catch(() => {}); return; }
        if (its.file) { file(its.file).catch(console.error); return; }
        if ("whole" in its) { const [some, full] = all("p", button.parentElement); some.hidden = !some.hidden; full.hidden = !full.hidden; button.textContent = full.hidden ? "Show the Whole Paragraph" : "Show Less"; return; }
        if ("again" in its) { draw(); return; }
        if (own) { go(own.dataset.go, !phone()); return; }
        const line = button.closest("[data-news]");
        if (line) { F.news.open = F.news.open === line.dataset.news ? "" : line.dataset.news; draw(); }
    });
    on(root, "change", ({ target }) => { if (target.dataset.set === "show") { Object.assign(F.fears, { kind: target.value, shown: SIX }); draw(); } else if (target.dataset.set) { const set = setOf(); set[target.dataset.set] = target.value === "3" ? "3" : target.value; if (target.dataset.set === "sort" && !target.value) set.sort = "3"; set.shown = STEP; set.open = ""; draw(); } });
    const offers = (field) => { const text = field.value.trim().toLowerCase(), slot = field.nextElementSibling, its = text ? [...C.filter((row) => row[0].toLowerCase() === text), ...C.filter((row) => row[0].toLowerCase() !== text && (row[1].toLowerCase().startsWith(text) || row[0].toLowerCase().startsWith(text))), ...C.filter((row) => !row[1].toLowerCase().startsWith(text) && row[1].toLowerCase().includes(text))].filter((row, place, every) => every.indexOf(row) === place).slice(0, 6) : []; slot.hidden = !text; slot.innerHTML = its.length ? its.map((row) => `<button data-add="${row[0]}">${who(row[0])}</button>`).join("") : "<small>No company with this name.</small>"; };
    let waits = 0;
    on(root, "input", ({ target }) => {
        const key = target.dataset.ask;
        if (!key) return;
        if (key === "compare" || key === "alerts") { offers(target); return; }
        F[key].ask = target.value;
        if (key === "fears") return; // a word is looked up on Enter
        clearTimeout(waits);
        waits = setTimeout(() => { Object.assign(F[key], { shown: STEP, open: "" }); draw(); }, 200);
    });
    const look = (field) => {
        const key = field.dataset.ask, text = field.value.trim();
        if (key === "fears" && text) { const known = FEARS.find((one) => [one.label, one.word].some((its) => its.toLowerCase() === text.toLowerCase())), row = C.find((one) => one[0] === text); go(link(known ? { word: known.word } : row && text.length > 1 && text === text.toUpperCase() && !wordsOf(text).some((one) => ["ai"].includes(one)) ? { company: row[0] } : { word: text })); }
        if (key === "compare" || key === "alerts") $("[data-add]", field.parentElement)?.click();
        if (key === "companies") { const rows = sorted(chosen(F.companies), F.companies.sort); if (rows.length) go(link({ company: (rows.find((row) => row[0].toLowerCase() === text.toLowerCase()) ?? rows[0])[0] })); else if (text) go(link({ word: text })); }
    };
    on(root, "keydown", (event) => {
        if (event.key === "Enter" && event.target.dataset?.ask) { event.preventDefault(); look(event.target); event.target.blur(); }
        if (event.key === "Escape") { $(".menu").hidden = true; for (const slot of all(".sug")) slot.hidden = true; }
    });
    let narrow = phone();
    on(window, "resize", () => { if (phone() !== narrow) { narrow = phone(); F.fears.shown = narrow ? SIX : 99; draw(); } else if (S.tab === "overview" && !phone()) { clearTimeout(waits); waits = setTimeout(draw, 200); } });
    history.replaceState({ ...history.state, worries: true }, "");
    await draw();
}
