// Industry Sales as a tool: the industries, what is open and its proof side by side, and one below the other on phones. It stands at ?new=1 until it takes the place
// of the older page in industries.js, which starts it and hands it what both share. Everything that is typed or chosen stays in the browser.
const STYLES = "/* sales.css */"; // put in by company_signs_view.py
const SEC = "https://www.sec.gov/Archives/edgar/data/", ALL = "All Companies", REST = "All Others";
const MOST = 100, STEP = 40, NEAR = 10, SPAN = 8; // rows in a download, rows drawn at once, columns in Compare, quarters side by side
const EXAMPLE = ["NKE", "SBUX", "INTC", "WMT", "KO", "CAT", "NVDA"], PAIR = ["Chips and Electronics", "Computers and Networks", "Software, Internet", "Electrical Equipment", "Construction"];
const NUMBERS = ["", "", "Two", "Three", "Four", "Five", "Six", "Seven"], CLOSENESS = ["Weak", "Partly", "Close"];
const SIZES = [["", "Any Size"], ["1000", "$1B or More"], ["250", "$250M or More"], ["-250", "Under $250M"]], PACES = [["", "Faster or Slower"], ["1", "Growing Faster"], ["-1", "Growing Slower"]];

export default function ({ data, parentElement, tools }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "sales";
    root.innerHTML = `<style>${STYLES}</style><div id="app"><p class="empty">Loading the industries …</p></div>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: `.block-container:has(.sales) {max-width: none; padding: var(--bar-full) 0 0;} .stVerticalBlock:has(> .stElementContainer [data-part="offherd_industries"]), .block-container:has(.sales) .stVerticalBlock {gap: 0 !important;} .block-container:has(.sales) :is(.tl-head, .tool-title, .page-lead, .st-key-signs) {display: none !important;} .block-container:has(.sales) .st-key-industry_tabs {margin: 0; padding: 0;} .block-container:has(.sales) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}` }));
    const begin = () => tool(data, host, root, tools).catch((error) => {
        console.error(error);
        root.querySelector("#app").innerHTML = '<p class="empty">The industries didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#app button").onclick = begin;
    });
    begin();
}

async function read(address) {
    const answer = await fetch(address);
    if (!answer.ok) throw new Error(`${address}: ${answer.status}`);
    return answer.json();
}

async function tool(sent, host, root, tools) {
    const { prepared, mine, visited, map, middle, safe, MONTHS } = tools, $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)];
    const D = prepared(sent.file ? await read(sent.file) : sent), site = (sent.file ?? "").split("/assets/")[0], H = D.heat;
    let P = null; // the quarters and reports behind each company. They come after the page is drawn
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const stored = (name, other) => { try { const its = JSON.parse(localStorage.getItem(`offherd:${name}`)); return Array.isArray(its) ? its : other; } catch { return other; } };
    const store = (name, value) => { try { localStorage.setItem(`offherd:${name}`, JSON.stringify(value)); } catch { /* a browser that saves nothing */ } };
    const phone = () => innerWidth < 900;

    // ---------------------------------------------------------------- words and numbers
    const whole = (value, digits = 1) => +value.toFixed(digits), number = (value) => value.toLocaleString("en-US");
    const signed = (value, digits = 1) => { const its = whole(value, digits), text = Math.abs(its).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits }); return its ? `${its < 0 ? "−" : "+"}${text}` : text; };
    const percent = (value, digits) => (value === null || value === undefined ? "–" : `${signed(value, digits)}%`), tone = (value, least = 0) => (value > least || (least && value >= least) ? "gn" : value < -least || (least && value <= -least) ? "rd" : "");
    const colored = (value, digits) => `<span class="${tone(value)}">${percent(value, digits)}</span>`, points = (value) => `<span class="${tone(whole(value), 1)}">${signed(value)}</span>`;
    const money = (millions) => (Math.abs(millions) >= 999500 ? `$${(millions / 1e6).toFixed(2)}T` : Math.abs(millions) >= 999.5 ? `$${(millions / 1000).toFixed(1)}B` : `$${Math.round(millions)}M`), added = (millions) => `${millions < 0 ? "−" : "+"}${money(Math.abs(millions))}`;
    const exact = (millions) => `$${Math.round(millions).toLocaleString("en-US")}M`, kept = (value) => (value === null || value === undefined ? "–" : `${value < 0 ? "−" : ""}$${Math.abs(value).toFixed(1)}`);
    const date = (text, year) => `${MONTHS[+text.slice(5, 7) - 1].slice(0, 3)} ${+text.slice(8, 10)}${year ? `, ${text.slice(0, 4)}` : ""}`, monthOf = (text) => `${MONTHS[+text.slice(5, 7) - 1].slice(0, 3)} ${text.slice(2, 4)}`;
    const part = (quarter) => [0, 2].map((at) => MONTHS[(quarter[5] - 1) * 3 + at].slice(0, 3)).join("–"), term = (quarter) => `${part(quarter)} ${quarter.slice(0, 4)}`, yearBefore = (quarter) => `${quarter.slice(0, 4) - 1}${quarter.slice(4)}`;
    const NOW = term(D.quarter), WAS = term(yearBefore(D.quarter)), NEXT = part(D.next), due = new Date(Date.UTC(+D.next.slice(0, 4), D.next[5] * 3, 47)).toISOString().slice(0, 10); // nine in ten report within 47 days
    const few = (many, one, more) => `${number(many)} ${many === 1 ? one : more}`, listed = (names) => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0] ?? "");

    // ---------------------------------------------------------------- what is worked out from the reported sales
    const C = D.companies, by = new Map(C.map((one) => [one.ticker, one])), named = D.named, industryOf = new Map(D.industries.map((one) => [one.name, one]));
    for (const one of C) one.added = one.sales - one.before;
    const groups = new Map();
    function group(name) { // an industry's companies, the largest part of its growth first, and what they sell together
        if (groups.has(name)) return groups.get(name);
        const own = C.filter((one) => name === ALL || one.industry.name === name).sort((a, b) => b.added - a.added), sum = (list, key) => list.reduce((total, one) => total + one[key], 0), now = sum(own, "sales"), was = sum(own, "before"), two = own.slice(0, 2), rest = own.slice(2), more = now - was;
        const its = { own, now, was, more, total: 100 * (now / was - 1), two, without: rest.length ? 100 * (sum(rest, "sales") / sum(rest, "before") - 1) : null, one: more > 0 ? 100 * two[0].added / more : null, both: more > 0 ? 100 * sum(two, "added") / more : null, n: own.length, grew: own.filter((one) => one.growth > 0).length, typical: name === ALL ? H.growth[ALL].at(-1) : industryOf.get(name).typical };
        groups.set(name, its);
        return its;
    }
    const shares = (name) => (name === ALL ? H.all : H.rows[name]) ?? [], share = (name, at = -1) => shares(name).at(at) ?? null, typicals = (name) => H.growth[name] ?? [];
    const step = (name) => { const [before, last] = typicals(name).slice(-2); return before == null || last == null ? null : whole(last - before); };
    const two = (name) => { const { both } = group(name); return both === null ? "–" : both > 100 ? ">100%" : `${Math.round(both)}%`; };
    const gap = (one) => whole(whole(one.growth) - whole(one.industry.typical)), isIn = (one) => one.industry.name !== REST;
    function pace(name) { // quarters in a row that were faster or slower than the one before, by a point or more
        const values = typicals(name).slice(-SPAN), steps = values.slice(1).map((value, at) => (value === null || values[at] === null ? null : whole(value - values[at]))), way = steps.at(-1) >= 1 ? 1 : steps.at(-1) <= -1 ? -1 : 0;
        let run = 0;
        while (way && run < steps.length && steps.at(-1 - run) !== null && steps.at(-1 - run) * way >= 1) run += 1;
        return run * way;
    }
    const paceWord = (name) => { const run = pace(name), now = typicals(name).at(-1); return !run ? "about the same" : now < 0 ? (run > 0 ? "shrinking more slowly" : "shrinking faster") : `${run > 0 ? "faster" : "slower"}${Math.abs(run) > 1 ? ` ${NUMBERS[Math.abs(run)].toLowerCase()} quarters in a row` : ""}`; };
    const monthly = new Map((D.monthly?.industries ?? []).map(([name, counted, before, out, sum, close]) => [name, { name, counted, before, out, sum, close, gap: whole(sum - before) }]));
    const called = (one) => one.name.replace(/ (?:Technologies|Technology|Corporation|Holdings|Group)$/, "");

    // ---------------------------------------------------------------- small pieces
    const fileOf = (ticker) => ticker.replace(/[^A-Za-z0-9.-]/g, "_");
    const logo = (ticker) => `<i class="lg" data-letter="${safe(ticker[0])}"><img src="${site}/logos/${fileOf(ticker)}.webp" alt="" loading="lazy"></i>`;
    on(root, "error", ({ target }) => target.tagName === "IMG" && target.replaceWith(target.parentElement.dataset.letter), true);
    const who = (one, small = one.ticker) => `<span class="who">${logo(one.ticker)}<span><b>${safe(one.name)}</b><small>${small}</small></span></span>`;
    const pills = (key, options, chosen) => `<div class="pl" style="--n:${options.length}">${options.map(([value, words]) => `<button data-pill="${key}" data-value="${safe(value)}" aria-pressed="${value === chosen}">${words}</button>`).join("")}</div>`;
    const choice = (key, label, options, chosen) => `<label class="se${chosen ? " on" : ""}"><span>${safe((options.find(([value]) => value === chosen) ?? options[0])[1])}</span><select data-set="${key}" aria-label="${label}">${options.map(([value, words]) => `<option value="${safe(value)}"${value === chosen ? " selected" : ""}>${safe(words)}</option>`).join("")}</select></label>`;
    const ask = (key, words, value = "") => `<input class="in" type="search" data-ask="${key}" placeholder="${words}" aria-label="${words}" value="${safe(value)}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60">`;
    const facts = (list, kind = "") => `<dl class="${kind}">${list.map(([words, value, small]) => `<dt>${words}${small ? `<small>${small}</small>` : ""}</dt><dd>${value}</dd>`).join("")}</dl>`;
    const keys = (list) => `<div class="kp">${list.map(([words, value, small]) => `<div><small>${words}</small><b>${value}</b><small>${small}</small></div>`).join("")}</div>`;
    const head = (title, small, buttons = "") => `<div class="hd"><div><h2>${title}</h2><p>${small}</p></div>${buttons ? `<div class="ac">${buttons}</div>` : ""}</div>`;
    const excel = (kind) => `<button class="bt" data-file="${kind}" title="A table for Excel, at most ${MOST} rows">↓ Excel</button>`;
    const more = (shown, total) => (shown < total ? `<button class="bt wide" data-next>Show ${total - shown > STEP ? `${STEP} More of ${number(total - shown)}` : `the Last ${total - shown}`}</button>` : "");
    const columns = (list, say) => { const known = list.filter(([, value]) => value != null).map(([, value]) => Math.abs(value)), most = Math.max(1e-9, ...known), tall = (value) => (value == null ? 0 : Math.max(2, Math.round(Math.abs(value) / most * 46))), deep = Math.max(0, ...list.map(([, value]) => (value < 0 ? tall(value) : 0))); return `<div class="yb">${list.map(([words, value], at) => `<span><b>${value == null ? "–" : say(value)}</b><i class="${value < 0 ? "dn" : at === list.length - 1 ? "k" : ""}" style="height:${tall(value)}px;margin-bottom:${value < 0 ? deep - tall(value) : deep}px"></i><small>${words}</small></span>`).join("")}</div>`; };
    const report = (row, words, kind = "") => (row?.[3] === "news" ? `<a class="${kind}" href="${SEC}${safe(row[2])}" target="_blank" rel="noopener">${words === "Report ↗" ? "News ↗" : "Read the Announcement ↗"}</a>` : (row?.[2] ? `<a class="${kind}" href="${SEC}${safe(row[2])}" target="_blank" rel="noopener">${words}</a>` : ""));
    const proofOf = (ticker, end) => { const rows = P?.[ticker] ?? [], at = rows.findIndex((row) => row[0] === end), before = rows.find((row) => Math.abs(Date.parse(row[0]) - Date.parse(end) + 365 * 864e5) < 25 * 864e5); return { rows: rows.slice(0, at + 1), now: rows[at], before }; };
    const sortable = (key, words, set, cls = "") => `<th class="${cls}"${key === set.sort ? ` aria-sort="${set.down ? "descending" : "ascending"}"` : ""}><button data-sort="${key}">${words}${key === set.sort ? (set.down ? " ↓" : " ↑") : ""}</button></th>`;

    // ---------------------------------------------------------------- the visitor's own
    let extra = stored("sales-list", []), follows = stored("sales-industries", []), beside = stored("sales-compare", []), alike = stored("sales-compare-companies", []);
    const ownList = () => [...new Set([...mine(), ...extra])].filter((ticker) => by.has(ticker) && isIn(by.get(ticker)));
    const since = visited(D, false);

    // ---------------------------------------------------------------- addresses
    const TABS = [["big", "Big Picture"], ["industries", "Industries"], ["mine", "My Stocks"], ["next", `${NEXT} So Far`, NEXT], ["reported", "Just Reported", "Reported"], ["profit", "Sales and Profit", "Profit"], ["compare", "Compare"], ["history", "History"]], PARTS = ["who", "every", "share", "profit"];
    const isNew = new URLSearchParams(location.search).has("new");
    const link = (wanted) => { const its = new URLSearchParams({ ...(isNew ? { new: 1 } : {}), ...Object.fromEntries(Object.entries(wanted).filter(([, value]) => value)) }).toString(); return its ? `?${its}` : location.pathname; };
    function state() {
        const asked = new URLSearchParams(location.search), ticker = (asked.get("company") ?? "").toUpperCase(), company = by.has(ticker) ? ticker : "", view = asked.get("view"), industry = industryOf.has(asked.get("industry")) ? asked.get("industry") : company ? by.get(company).industry.name : "";
        return { tab: company || industry ? "industries" : TABS.some(([key]) => key === view) || view === "quarters" ? view : "big", industry, company, part: PARTS.includes(asked.get("part")) ? asked.get("part") : "who", with: (asked.get("with") ?? "").slice(0, 400) };
    }
    let S = state();
    const F = { industries: { sort: "fast", ask: "", find: 0, at: null }, every: { sort: "growth", down: true, shown: 25 }, reported: { industry: "", size: "", pace: "", own: false, shown: phone() ? 15 : STEP }, next: { kind: "industries" }, quarters: { sort: "change", old: false }, compare: { kind: "industries" }, history: { as: "picture", show: "share", every: false, file: ALL }, profit: {} };
    let listAt = 0; // where a phone left the map or the list
    function go(address, stay) {
        const leaves = phone() && S.tab === "industries" && !S.industry;
        if (leaves) listAt = scrollY;
        if (address !== location.pathname + location.search && address !== location.search) {
            history.replaceState({ ...history.state, industries: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", address.startsWith("?") ? location.pathname + address : address);
        }
        S = state();
        draw();
        if (phone() && !stay) scrollTo(0, S.tab === "industries" && !S.industry && !leaves ? listAt : 0);
    }
    const here = location.pathname;
    on(window, "popstate", (event) => {
        if (!event.state?.industries || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        S = state();
        draw();
        const there = () => phone() && scrollTo(0, event.state.at ?? 0);
        there();
        requestAnimationFrame(() => requestAnimationFrame(there));
    }, true);
    const to = (wanted) => `data-go="${safe(link(wanted))}"`, toIndustry = (name) => to({ industry: name }), toCompany = (ticker, its = S.part) => to({ company: ticker, part: its === "who" ? "" : its });

    // ---------------------------------------------------------------- the frame
    $("#app").innerHTML = `<header class="top"><h1>Industry Sales</h1><span class="free">BullArrow Pro · Free for Now</span><nav aria-label="Parts of Industry Sales">${TABS.map(([key, words, brief]) => `<button data-tab="${key}" aria-label="${words}">${brief ? `<span class="long">${words}</span><span class="brief">${brief}</span>` : words}${key === "mine" && since.news.length ? `<i class="ct">${since.news.length}</i>` : ""}${key === "reported" && D.fresh.length ? `<i class="ct">${D.fresh.length}</i>` : ""}</button>`).join("")}</nav><span class="until">Reports to ${date(D.until)}</span></header><div class="back" hidden></div><main id="w"></main>`;
    const box = $("#w");
    // Three columns. Each is only drawn again when it changes, so a list keeps its place. deep: 0 the list, 1 an industry, 2 a company's proof, which a phone shows one at a time
    function work(deep, top, list, mid, side) {
        if (!$(".work", box)) box.innerHTML = '<div class="work"><section class="list"><div class="fil"></div><div class="sc"></div></section><section class="mid"></section><section class="ev"></section></div>';
        const own = $(".work", box);
        own.dataset.deep = deep;
        own.classList.toggle("open", !deep);
        
        for (const [where, html] of [[".fil", top], [".sc", list], [".mid", mid], [".ev", side]]) put($(where, own), html);
    }
    function put(where, html) {
        if (where.was === html) return;
        const held = root.activeElement, focus = held && where.contains(held) ? held.dataset.ask : null, place = focus ? held.selectionStart : 0;
        where.was = html;
        where.innerHTML = html;
        if (focus) { const field = $(`[data-ask="${focus}"]`, where); field?.focus(); field?.setSelectionRange(place, place); }
    }
    const wide = (html) => { if (!$(".page", box)) box.innerHTML = '<div class="page"></div>'; put($(".page", box), html); };
    function draw() {
        stop();
        if (S.tab === "industries" && S.industry) store("sales-last", [S.industry]);
        else if (S.tab === "industries" && !phone()) { const [last] = stored("sales-last", []); S.industry = industryOf.has(last) ? last : LEADS; }
        for (const button of all(".top [data-tab]")) button.toggleAttribute("aria-current", button.dataset.tab === (S.tab === "quarters" ? "history" : S.tab));
        const deep = S.company ? 2 : S.industry ? 1 : 0, up = $(".back");
        up.hidden = !deep;
        host.classList.toggle("deep", deep > 0);
        if (deep) put(up, `<button ${deep === 2 ? to({ industry: S.industry, part: S.part === "who" ? "" : S.part }) : to({ view: "industries" })}>← ${deep === 2 ? safe(S.industry) : "Industries"}</button>`);
        ({ big, industries, mine: own, next, reported, quarters, profit, compare, history: years })[S.tab]();
        for (const row of all("[data-row]", box)) row.classList.toggle("me", row.dataset.row === `i:${S.industry || ALL}` || row.dataset.row === `c:${shownCompany}`);
    }
    let shownCompany = ""; // whose proof stands on the right

    // ---------------------------------------------------------------- Industries
    const ORDERS = { fast: ["Fastest", (name) => typicals(name).at(-1)], most: ["Most Companies", (name) => share(name) + typicals(name).at(-1) / 1e4], up: ["Speeding Up", (name) => step(name)], down: ["Shrinking", (name) => -share(name)] };
    function industryRows() {
        const set = F.industries, text = set.ask.trim().toLowerCase(), order = ORDERS[set.sort][1], sorted = named.map((one) => one.name).sort((a, b) => order(b) - order(a) || (a < b ? -1 : 1));
        if (text) return sorted.filter((name) => name.toLowerCase().includes(text));
        return [...sorted.filter((name) => follows.includes(name)), ...sorted.filter((name) => !follows.includes(name))];
    }
    const found = (text, among = C) => { const its = text.trim().toLowerCase(); return its ? [...new Set([...among.filter((one) => one.ticker.toLowerCase() === its), ...among.filter((one) => one.name.toLowerCase().startsWith(its) || one.ticker.toLowerCase().startsWith(its)), ...among.filter((one) => its.length > 2 && one.name.toLowerCase().includes(its))])] : []; };
    const spark = (name) => { const values = typicals(name), known = values.filter((value) => value !== null), last = values.length - 1, low = Math.min(0, ...known), high = Math.max(0, ...known), y = (value) => (25 - 22 * (value - low) / (high - low || 1)).toFixed(1), points = values.map((value, at) => (value === null ? null : `${(at * 84 / last).toFixed(1)},${y(value)}`)).filter(Boolean); return points.length > 1 ? `<svg class="sk" viewBox="0 0 90 28" aria-hidden="true"><line x1="0" x2="84" y1="${y(0)}" y2="${y(0)}"/><polyline points="${points.join(" ")}"/><circle cx="84" cy="${points.at(-1).split(",")[1]}" r="2.5"/></svg>` : ""; };
    function industries() {
        const set = F.industries, rows = industryRows(), companies = found(set.ask).slice(0, 8), open = S.industry, text = set.ask.trim(), yours = new Set(ownList().map((ticker) => by.get(ticker).industry.name));
        const line = (name) => { const its = group(name); return `<tr data-row="i:${safe(name)}" ${toIndustry(name)}><td><button class="tt">${follows.includes(name) ? "★ " : ""}${safe(name)}</button><small>${number(its.grew)} of ${number(its.n)} sold more${yours.has(name) ? ' <em class="yr">Yours</em>' : ""}</small></td><td>${spark(name)}</td><td>${colored(its.typical)}</td></tr>`; };
        const table = rows.length || !text ? `<table><thead><tr><th>Industry</th><th colspan="2">Growth of a Typical Company<br>Since 2011, and Now</th></tr></thead><tbody>${rows.map(line).join("")}${text ? "" : line(REST)}</tbody></table>` : "";
        const people = companies.length ? `<table class="ppl"><thead><tr><th>Company</th><th>Growth</th></tr></thead><tbody>${companies.map((one) => `<tr data-row="c:${one.ticker}" ${toCompany(one.ticker, "who")}><td>${who(one, `${one.ticker} · ${safe(one.industry.name)}`)}</td><td>${colored(one.growth)}</td></tr>`).join("")}</tbody></table>` : "";
        const top = `${ask("industries", "Industry, company or ticker", set.ask)}${pills("industries", Object.entries(ORDERS).map(([key, [words]]) => [key, words]), set.sort)}`;
        const opened = !open ? "" : S.company || (phone() ? "" : first(open));
        shownCompany = opened;
        work(S.company ? 2 : S.industry ? 1 : 0, top, `${table}${people}${text && !rows.length && !companies.length ? '<p class="empty">Nothing with this name. The page holds listed US companies with $25 million or more in sales a quarter, without banks, insurers and property.</p>' : ""}`, open ? industry(open) : "", opened ? evidence(by.get(opened)) : "");
    }
    const big = () => wide(`<div class="pad bg">${opening()}<div class="both"><section>${everyone()}</section><section>${reading()}</section></div></div>`);
    const jump = (name) => share(name) - share(name, -5), best = (list, by) => list.toSorted((a, b) => by(b) - by(a))[0]?.name;
    const LEADS = best(named.filter((one) => one.n >= 20 && (group(one.name).both ?? 0) >= 50 && group(one.name).both <= 95), (one) => group(one.name).more) ?? named[0].name, RISEN = best(named.filter((one) => share(one.name, -5) !== null), (one) => jump(one.name)), LESS = best(named.filter((one) => one.moved < 0 && one.typical > 0), (one) => -one.moved); // what the list opens with, and two industries with a headline of their own
    const headline = (name) => (name === RISEN ? `${share(name)}% of these companies sold more, up from ${share(name, -5)}% a year before. No other industry improved as much.` : name === LESS ? `A typical company sells more, but keeps $${Math.abs(industryOf.get(name).moved).toFixed(2)} less of every $100 than a year before.` : answer(name));
    const split = (name) => { const { n, two: [a, b], more, both } = group(name), rest = more - a.added - b.added, piece = (value, kind, words, pic) => `<button class="${kind}" style="flex-grow:${(100 * value / more).toFixed(1)}" ${pic ? toCompany(pic, "who") : to({ industry: name, part: "every" })}>${pic ? logo(pic) : ""}<span>${words}</span><b>${added(value)}</b></button>`; return more > 0 && both <= 92 && b.added > 0 && rest > 0 ? `<p class="nt cap">Who sold the extra ${billions(more)}:</p><div class="pcs">${piece(a.added, "p1", safe(called(a)), a.ticker)}${piece(b.added, "p2", safe(called(b)), b.ticker)}${piece(rest, "p3", `Other ${n - 2}`)}</div>` : ""; };
    const speeds = (name) => { const its = group(name), list = [[`All ${its.n} together`, its.total, ""], [`Without ${its.two.map((one) => safe(called(one))).join(" and ")}`, its.without, ""], ["A typical company, the one in the middle", its.typical, "k"]], most = Math.max(...list.map(([, value]) => Math.abs(value ?? 0)), 1); return `<div class="sps">${list.map(([words, value, kind]) => `<div><span>${words}</span><p><i class="${value < 0 ? "dn" : kind}" style="width:${Math.max(1, 76 * Math.abs(value ?? 0) / most).toFixed(1)}%"></i><b>${percent(value)}</b></p></div>`).join("")}</div>`; };
    const majority = named.filter((one) => one.grew / one.n > .5), minority = named.filter((one) => one.grew / one.n <= .5);
    const allAnswer = () => (minority.length ? `In ${majority.length} of ${named.length} industries, most companies sold more than a year before. ${minority.length > 4 ? `Not in the other ${minority.length}.` : `Not in ${listed(minority.map((one) => one.name))}.`}` : `In all ${named.length} industries, most companies sold more than a year before.`);
    const first = (name) => { const { own } = group(name); return S.part === "profit" ? own.find((one) => one.margin !== null)?.ticker ?? own[0].ticker : S.part === "every" ? everySorted(own)[0].ticker : S.part === "share" ? own.toSorted((a, b) => b.taken - a.taken)[0].ticker : biggest(name)[0].ticker; };
    const biggest = (name) => group(name).own.toSorted((a, b) => Math.abs(b.added) - Math.abs(a.added));

    function line15(values, every) { // one line from nobody to everybody, with the one recession in these years in gray
        const w = every ? 620 : 300, h = every ? 130 : 112, left = 4, right = 44, top = 12, bottom = 20, last = values.length - 1, x = (at) => left + at * (w - left - right) / last, y = (value) => top + (100 - value) * (h - top - bottom) / 100, known = values.map((value, at) => [value, at]).filter(([value]) => value !== null);
        if (known.length < 2) return '<p class="nt">Too few companies in most of these years.</p>';
        const low = known.reduce((one, other) => (other[0] < one[0] ? other : one)), [end] = known.at(-1), from = H.quarters.indexOf("2020Q1"), step = every ? 2 : 4;
        return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Companies that sold more than a year before, ${term(H.quarters[0])} to ${NOW}: lowest ${low[0]}% in ${term(H.quarters[low[1]])}, now ${end}%"><rect class="bad" x="${x(from) - 3}" y="${top}" width="${x(from + 1) - x(from) + 6}" height="${h - top - bottom}"/><line class="half" x1="${left}" x2="${w - right}" y1="${y(50)}" y2="${y(50)}"/><line x1="${left}" x2="${w - right}" y1="${y(0)}" y2="${y(0)}"/>${Math.abs(end - 50) > 12 ? `<text x="${w - right + 8}" y="${y(50) + 4}">50%</text>` : ""}<polyline points="${known.map(([value, at]) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(" ")}"/><circle cx="${x(known.at(-1)[1])}" cy="${y(end)}" r="4"/><text class="k" x="${w - right + 8}" y="${y(end) + 4}">${end}%</text><circle cx="${x(low[1])}" cy="${y(low[0])}" r="3.5"/><text class="k" x="${x(low[1]) + 8}" y="${y(low[0]) + 5}">${low[0]}%</text>${H.quarters.map((quarter, at) => (quarter.endsWith("Q1") && quarter.slice(0, 4) % step === 0 ? `<text x="${x(at)}" y="${h - 4}" text-anchor="middle">${quarter.slice(0, 4)}</text>` : "")).join("")}</svg>`;
    }
    const half = named.filter((one) => (group(one.name).both ?? 0) >= 50), carried = half.filter((one) => one.n >= 20 && group(one.name).both <= 95).sort((a, b) => group(b.name).more - group(a.name).more);
    const heat = (value) => (value === null || value === undefined ? "tn" : value >= 15 ? "t4" : value >= 8 ? "t3" : value >= 4 ? "t2" : value >= 0 ? "t1" : value > -8 ? "t0" : "t9");
    // The findings that the page opens with, worked out from the newest data each time it is published. Each has a picture, and the button to the next one asks what that one answers.
    // A figure that looks odd never becomes one: without both reports, from next to nothing a year before, or more than six times as much
    const unsure = new Set(D.unsure ?? []), sure = (one) => one.before >= 100 && one.growth < 500 && !unsure.has(one.ticker);
    const billions = (millions) => money(millions).replace("T", " trillion").replace("B", " billion").replace("M", " million");
    const findings = (() => {
        const found = [], bar = (words, value, width, kind) => `<div class="fb"><span>${words}</span><p><i class="${kind}" style="width:${Math.max(1, width).toFixed(1)}%"></i><b>${value}</b></p></div>`;
        const [first, ...others] = carried.filter((one) => group(one.name).two.every(sure)), others4 = others.slice(0, 4).sort((a, b) => group(b.name).both - group(a.name).both), known = named.filter((one) => one.n >= 15 && share(one.name, -5) !== null), risen = known.toSorted((a, b) => jump(b.name) - jump(a.name))[0], squeezed = named.filter((one) => one.known >= 15 && one.moved !== null && one.moved < 0 && one.typical > 0).sort((a, b) => a.moved - b.moved)[0];
        if (first) {
            const { name, n } = first, { two: [a, b], more, total, without, both } = group(name), piece = (value, kind, words, pic) => `<button class="${kind}" style="flex-grow:${(100 * value / more).toFixed(1)}" ${pic ? toCompany(pic, "who") : toIndustry(name)}>${pic ? logo(pic) : ""}<span>${words}</span><b>${added(value)}</b></button>`;
            found.push({ ask: "Who Carries a Whole Industry?", title: `${safe(called(a))} and ${safe(called(b))} brought ${Math.round(both)}% of the extra sales in ${name}.`, text: `All ${n} companies together sold ${billions(more)} more than a year before. These two alone: ${billions(a.added + b.added)}.`, button: [`See All ${n} Companies`, toIndustry(name)],
                picture: `<p class="nt"><span class="brief">Industry Sales · ${NOW}: </span><span class="long">How much more they sold, ${NOW} compared with a year before</span><span class="brief">more sold than a year before</span></p><div class="pcs">${piece(a.added, "p1", safe(called(a)), a.ticker)}${piece(b.added, "p2", safe(called(b)), b.ticker)}${piece(more - a.added - b.added, "p3", `Other ${n - 2}`)}</div><div class="nums"><p><b>${percent(total)}</b><span>Whole industry</span></p><p><b>${percent(without)}</b><span>Without these two</span></p><p><b>${percent(group(name).typical)}</b><span>A typical company</span></p></div>` });
        }
        if (risen && jump(risen.name) > 0) found.push({ ask: "Which Industry Improved Most?", title: `${risen.name}: from ${share(risen.name, -5)}% of companies growing to ${share(risen.name)}%.`, text: `No other of the ${named.length} industries improved as much in one year.`, button: [`Open ${risen.name}`, toIndustry(risen.name)],
            picture: `<p class="nt">Companies that sold more than a year before</p>${bar(WAS, `${share(risen.name, -5)}%`, share(risen.name, -5), "old")}${bar(NOW, `${share(risen.name)}%`, share(risen.name), "")}` });
        if (squeezed) found.push({ ask: "Who Sells More but Keeps Less?", title: `${squeezed.name} sells more, but keeps $${Math.abs(squeezed.moved).toFixed(2)} less of every $100 than a year ago.`, text: "Higher costs can take away what more sales bring. This is a typical company, the one in the middle.", button: ["See Sales and Profit", to({ view: "profit" })],
            picture: `<p class="nt">${squeezed.known} companies, compared with a year before. Profit before interest and tax</p>${bar("Keep less or the same", squeezed.known - squeezed.wider, 88 * (squeezed.known - squeezed.wider) / squeezed.known, "bad")}${bar("Keep more", squeezed.wider, 88 * squeezed.wider / squeezed.known, "")}` });
        if (others4.length > 2) found.push({ ask: "Where Else Do Two Dominate?", title: `In ${half.length} of ${named.length} industries, just two companies brought half of the extra sales or more.`, text: "So an industry’s total says little about its other companies.", button: ["Compare Industries", to({ view: "compare" })],
            picture: `<p class="nt">Part of the extra sales from two companies, ${others4.length} of the ${half.length} industries</p>${others4.map(({ name }) => { const { two: pair, both } = group(name); return `<button class="duo" ${toIndustry(name)}><span>${pair.map((one) => logo(one.ticker)).join("")}</span><span><b>${name}</b><small>${pair.map((one) => safe(called(one))).join(" and ")}</small></span><p><i style="width:${both.toFixed(1)}%"></i></p><b>${Math.round(both)}%</b></button>`; }).join("")}` });
        const early = D.early.length, upper = D.early.filter((one) => one.growth > 0).length, width = (many) => 88 * many / early;
        if (early >= 5) found.splice(early < 30 ? found.length : 1, 0, { ask: `What Do the First ${NEXT} Reports Say?`, when: `<b class="nw">Partial</b> ${term(D.next)} · ${number(early)} of ${number(C.length)} companies have reported`, title: `${number(upper)} of the first ${number(early)} companies to report ${NEXT} sold more than a year before.`, text: `Too early to speak of whole industries. Most companies report by ${date(due, true)}.`, button: [`See Who Has Reported`, to({ view: "next" })],
            picture: `<p class="nt">Companies that have reported, compared with a year before</p>${bar("Sold more", number(upper), width(upper), "")}${bar("Sold less or the same", number(early - upper), width(early - upper), "bad")}` });
        return found;
    })();
    let played = 0; // the clock while the map runs through the years
    const atNow = () => F.industries.at ?? H.quarters.length - 1, whenText = (at) => { const quarter = H.quarters[at]; return `<b>${term(quarter)}</b>${H.all[at] === null ? "" : ` ${H.all[at]}% of companies sold more`}${quarter >= "2020Q2" && quarter <= "2021Q1" ? " · pandemic" : ""}`; };
    const mapTitle = (at) => { if (at === H.quarters.length - 1) return allAnswer(); const known = named.filter((one) => share(one.name, at) !== null); return `${term(H.quarters[at])}: in ${known.filter((one) => share(one.name, at) > 50).length} of ${known.length} industries, most companies sold more than a year before.`; };
    function opening() { // what the page opens with: a finding as one picture, then all industries
        const size = (name) => group(name).own.reduce((one, other) => (other.sales > one.sales ? other : one)), at = atNow(), its = findings[F.industries.find % findings.length], after = findings[F.industries.find + 1], own = ownList();
        const tile = (name) => { const value = typicals(name)[at] ?? null, one = size(name), held = own.filter((ticker) => by.get(ticker).industry.name === name); return `<button class="tl ${heat(value)}" data-tile="${safe(name)}" ${toIndustry(name)}><span>${safe(name)}</span><b>${percent(value)}</b><i title="${safe(one.name)}">${logo(one.ticker)}</i>${held.length ? `<em title="On your list: ${held.join(", ")}">Yours</em>` : ""}</button>`; };
        const map = `<div class="hd at"><div><h2>${mapTitle(at)}</h2><p>Each number: how much more a typical company<span class="long">, the one in the middle,</span> sells than a year before.<span class="long"> One huge company can’t change it.</span> Press one to see its companies.</p></div><div class="finds">${ask("find", "Industry, company or ticker")}</div></div>
            <div class="run"><button class="bt" data-play>▶ Play 15 Years</button><input type="range" min="0" max="${H.quarters.length - 1}" value="${at}" data-when aria-label="Quarter shown on the map"><span>${whenText(at)}</span><button class="link soon" ${to({ view: "next" })}>New soon: ${NEXT} reports, ${number(D.came)} of ${number(C.length)} are in</button></div><div class="tls">${[...named.map((one) => one.name).sort((a, b) => typicals(b).at(-1) - typicals(a).at(-1))].map(tile).join("")}<div class="tl mark"><span>Less sold <u>More</u></span><p><i class="t9"></i><i class="t0"></i><i class="t1"></i><i class="t2"></i><i class="t3"></i><i class="t4"></i></p></div></div>`;
        return `${its ? `<section class="hero"><div><h2>${its.title}</h2><small class="when">${its.when ?? `${NOW} against ${WAS} · reports to ${date(D.until)}`}</small><p>${its.text}</p><div class="bts"><button class="bt" ${its.button[1]}>${its.button[0]}</button></div></div><div class="pic">${its.picture}</div><footer><small>${F.industries.find + 1} of ${findings.length}</small><span>${findings.map((_, which) => `<button data-find="${which}" aria-label="Finding ${which + 1} of ${findings.length}"${which === F.industries.find ? ' aria-current="true"' : ""}></button>`).join("")}</span>${after ? `<button class="bt ask" data-find="${F.industries.find + 1}">${after.ask} →</button>` : `${own.length ? `<button class="bt ask" ${to({ view: "mine" })}>How Do Your Own Stocks Compare? →</button>` : '<button class="bt ask" data-seek>Try a Company You Know →</button>'}`}</footer></section>` : ""}${map}`;
    }
    function paint(at) { // the map at another quarter, without drawing the page again
        F.industries.at = at;
        for (const one of all("[data-tile]", box)) { const value = typicals(one.dataset.tile)[at] ?? null; one.className = `tl ${heat(value)}`; $("b", one).textContent = percent(value); }
        const row = $(".run", box);
        if (row) { $(".at h2", box).textContent = mapTitle(at); $("span", row).innerHTML = whenText(at); $("input", row).value = at; }
    }
    function stop() { clearInterval(played); played = 0; const button = $("[data-play]", box); if (button) button.textContent = "▶ Play 15 Years"; }
    function play() {
        if (played) { stop(); return; }
        const last = H.quarters.length - 1;
        let at = atNow() === last ? 0 : atNow();
        paint(at);
        $("[data-play]", box).textContent = "❚❚ Pause";
        played = setInterval(() => { if (!host.isConnected || !$("[data-play]", box) || at >= last) { stop(); return; } paint(at += 1); }, 240);
    }
    function everyone() { // all companies in one, below the opening
        const its = group(ALL), steps = named.map((one) => step(one.name));
        return `${head("All Companies Together", `${number(its.n)} US companies, without banks, insurers and property`, excel("industries"))}
            ${keys([["Sold More", `${share(ALL)}%`, `${number(its.grew)} of ${number(its.n)}`], ["A Year Before", `${share(ALL, -5)}%`, WAS], ["Typical Sales Growth", percent(its.typical), "Company in the middle"], ["Speeding Up / Slowing", `${steps.filter((value) => value >= 1).length} / ${steps.filter((value) => value !== null && value <= -1).length}`, `Of ${named.length} industries`]])}
            ${D.real ? `<p class="nt">Prices rose ${D.real[0].toFixed(1)}% in that year. ${D.real[1]}% of the companies grew faster than that.</p>` : ""}
            <h3>Companies That Sold More Than a Year Before <small>Each quarter since ${H.quarters[0].slice(0, 4)} · gray: recession</small></h3>${line15(H.all, true)}`;
    }
    function reading() {
        const top = [...named].sort((a, b) => ORDERS.most[1](b.name) - ORDERS.most[1](a.name))[0], its = group(top.name), rows = [...monthly.values()].filter((one) => ["Stores", "Restaurants", "Machinery", "Food and Drinks", "Wholesale"].includes(one.name));
        const tested = D.tested, pair = (some, of) => `${Math.round(100 * some / of)}% <small>${some} of ${of}</small>`;
        return `<h3>How to Read It <small>${top.name}</small></h3><p class="sm"><b>${share(top.name)}% sold more:</b> ${its.grew === its.n ? `all ${its.n}` : `${its.grew} of ${its.n}`} companies had higher sales than a year before. It counts companies, not how fast they grew.</p><p class="sm"><b>${percent(its.typical)} typical growth:</b> line them up by growth, and the one in the middle sold ${Math.abs(its.typical).toFixed(1)}% ${its.typical < 0 ? "less" : "more"}.</p>${its.both === null ? "" : `<p class="sm"><b>${two(top.name)} from the top two:</b> the two companies that added most, ${safe(its.two[0].name)} and ${safe(its.two[1].name)}, brought that part of all extra sales. In a small group two always bring more.</p>`}
            <h3>How New It Is</h3>${facts([["Newest full quarter", `<b>${NOW}</b>`], ["Newest report", `<b>${date(D.until, true)}</b>`], [term(D.next), `<b>${number(D.came)} of ${number(C.length)} reported</b>`], ["Most should report by", date(due, true)]])}
            ${rows.length ? `<h3>Official Figures, for Context</h3><table class="ht"><thead><tr><th>Industry</th><th>Ours</th><th>Official</th><th>Moved<br>Together</th></tr></thead><tbody>${rows.map((one) => `<tr ${toIndustry(one.name)}><td><button>${one.name}</button></td><td>${percent(industryOf.get(one.name).typical)}</td><td>${percent(one.before)}</td><td class="mu">${CLOSENESS[one.close] ?? "–"}</td></tr>`).join("")}</tbody></table><p class="nt">Official: US Census Bureau, all US businesses, also private ones. Ours: the typical listed company, with its sales abroad. Moved together: since 2011, not that both are equal now.</p>` : ""}
            <h3>What This Doesn’t Show</h3><p class="sm">How the next quarter will be. Higher prices and bought companies also count as growth, and most private companies are missing.</p>
            ${tested ? `<details><summary>Do Some Industries Warn Us Early?</summary><p class="sm"><b>Not reliably.</b> We used eight industries that are said to turn first to forecast how many other companies would grow half a year later, since 2011. Only chips and electronics did better than assuming no change, and only just: off by 7.5 points on average against 7.7. That can be luck.</p><table class="ht"><thead><tr><th>Others Picked Up</th><th>After It Rose</th><th>After It Fell</th></tr></thead><tbody><tr><td>After any quarter</td><td colspan="2">${pair(...tested.rest)}</td></tr>${tested.rows.map(([name, ...its]) => `<tr><td>${name}</td><td>${pair(its[0], its[1])}</td><td>${pair(its[2], its[3])}</td></tr>`).join("")}</tbody></table></details>` : ""}
            <p class="nt src">Source: quarterly and yearly reports to the SEC. ${NOW} means quarters that have most of their days in these months. For a few stores, such as Macy’s, sales are without other income, such as from credit cards.</p>`;
    }

    // ---------------------------------------------------------------- one industry
    function answer(name) {
        const its = group(name), many = its.grew / its.n, [a, b] = its.two.map((one) => safe(called(one)));
        const most = many > .5 ? "Most companies sold more" : many === .5 ? "Half of the companies sold more" : "Most companies sold less";
        if (name === REST) return `${most} than a year before. These companies fit none of our ${named.length} industries.`;
        if (its.more <= 0) return `${most} than a year before, and all of them together sold ${Math.abs(its.total).toFixed(1)}% less.`;
        if (its.both > 100) return `${most}${many > .5 ? "" : " than a year before"}, ${many > .5 ? "but" : "and"} without ${a} and ${b}, sales together would have fallen.`;
        if (its.both >= 50) return `${most}${many > .5 ? ", but" : ", and"} ${a} and ${b} alone brought ${Math.round(its.both)}% of the extra sales.`;
        return `${most}${many > .5 ? ", and" : ", but"} the growth is spread: the two that added most, ${a} and ${b}, brought ${Math.round(its.both)}% of it.`;
    }
    function industry(name) {
        const its = group(name), known = shares(name).length, values = typicals(name).slice(-SPAN), was = share(name, -5), starred = follows.includes(name), near = beside.includes(name);
        return `${head(safe(name), `${NOW}: <b>${its.grew} of ${its.n}</b> companies sold more`, `${name === REST ? "" : `<button class="bt${starred ? " on" : ""}" data-star="${safe(name)}" title="Followed industries stand first in the list">${starred ? "★ Followed" : "☆ Follow"}</button><button class="bt${near ? " on" : ""}" data-beside="${safe(name)}">${near ? "✓ In Compare" : "+ Compare"}</button>`}${excel("industry")}`)}
            <div class="box"><p class="ans">${headline(name)}</p><p class="brief ty">A typical company, the one in the middle: <b>${percent(its.typical)}</b></p>${split(name)}</div>
            <div class="two"><div><h3>How Much Sales Grew <small>${NOW}</small></h3>${speeds(name)}</div>${known ? `<div><h3>A Typical Company <small>Each quarter</small></h3>${columns(values.map((value, at) => { const quarter = H.quarters.slice(-SPAN)[at]; return [`${MONTHS[quarter[5] * 3 - 1].slice(0, 3)} ${quarter.slice(2, 4)}`, value]; }), (value) => percent(value, 0))}</div>` : ""}</div>
            <div class="vw" role="group">${[["who", "Who Brought the Growth"], ["every", `All ${its.n} Companies`], ["share", "Share Won and Lost"], ["profit", "Profit"]].filter(([key]) => name !== REST || key !== "share").map(([key, words]) => `<button ${to({ industry: name, part: key === "who" ? "" : key })} data-stay aria-pressed="${key === S.part}">${words}</button>`).join("")}</div>
            ${{ who: brought, every, share: taken, profit: keeps }[S.part](name, its)}
            ${known ? `<h3>Companies That Sold More, Since ${H.quarters[0].slice(0, 4)} <small>${share(name)}% now${was === null ? "" : `, ${was}% a year before`}</small></h3>${line15(shares(name), true)}` : ""}`;
    }
    const row = (one, cells, small) => `<tr data-row="c:${one.ticker}" ${toCompany(one.ticker)}><td>${who(one, small ?? endOf(one))}</td>${cells}</tr>`;
    const endOf = (one) => (/-(03|06|09|12)-3[01]$/.test(one.end) ? one.ticker : `${one.ticker} · to ${date(one.end)}`);
    function bar(value, most) { return `<span class="br"><i class="${value < 0 ? "dn" : ""}" style="width:${Math.max(1, Math.round(46 * Math.abs(value) / most))}px"></i><b>${added(value)}</b></span>`; }
    function brought(name) {
        const rows = biggest(name), most = Math.abs(rows[0].added), shown = rows.slice(0, 10);
        return `<table class="ct"><thead><tr><th>Company</th><th class="sl">Sales</th><th>Growth</th>${name === REST ? "" : '<th class="sl">Its Part of Each<br>$100 Sold</th>'}<th>Extra Sales<br>in a Year</th></tr></thead><tbody>${shown.map((one) => row(one, `<td class="sl">${money(one.sales)}</td><td>${colored(one.growth)}</td>${name === REST ? "" : `<td class="sl mu">$${(one.part - one.taken).toFixed(1)} → <b>$${one.part.toFixed(1)}</b></td>`}<td>${bar(one.added, most)}</td>`, phone() ? money(one.sales) : undefined)).join("")}</tbody></table><p class="nt">Largest change first. Growth can come from buying another company, a fall from selling a part.</p>`;
    }
    const EVERY = { name: (one) => one.name.toLowerCase(), sales: (one) => one.sales, growth: (one) => one.growth, last: (one) => one.last, margin: (one) => one.margin };
    const sorted = (rows, by, down) => [...rows].sort((a, b) => { const [one, other] = [by(a), by(b)]; return one === null || one === undefined ? 1 : other === null || other === undefined ? -1 : (one < other ? -1 : one > other ? 1 : 0) * (down ? -1 : 1); });
    const everySorted = (rows) => sorted(rows, EVERY[F.every.sort], F.every.down);
    function every(name, its) {
        const set = F.every, rows = everySorted(its.own);
        return `<table class="ct"><thead><tr>${sortable("name", "Company", set)}${sortable("sales", "Sales", set)}${sortable("growth", "Growth", set)}<th class="sl">Than a<br>Typical One</th>${sortable("last", "Quarter<br>Before", set, "sl")}${sortable("margin", "Keeps<br>of $100", set, "sl")}</tr></thead><tbody>${rows.slice(0, set.shown).map((one) => row(one, `<td>${money(one.sales)}</td><td>${colored(one.growth)}</td><td class="sl">${signed(gap(one))} pts</td><td class="sl mu">${percent(one.last)}</td><td class="sl">${kept(one.margin)}</td>`)).join("")}</tbody></table>${more(set.shown, rows.length)}<p class="nt">Companies with less than $25 million in sales in the quarter a year before aren’t in here. Where a quarter didn’t end with the calendar’s, its last day is given. Quarter Before: growth in the quarter before, also against a year before. Keeps: operating profit of each $100 of sales.</p>`;
    }
    function taken(name, its) {
        const rows = its.own.toSorted((a, b) => b.taken - a.taken), won = rows.filter((one) => one.taken >= .1).slice(0, 7), lost = rows.filter((one) => one.taken <= -.1).slice(-7).reverse(), most = Math.max(...[...won, ...lost].map((one) => Math.abs(one.taken)), .1);
        const line = (one) => row(one, `<td class="mu">$${(one.part - one.taken).toFixed(1)} → <b>$${one.part.toFixed(1)}</b></td><td><span class="br"><i class="${one.taken < 0 ? "dn" : "up"}" style="width:${Math.max(1, Math.round(40 * Math.abs(one.taken) / most))}px"></i><b>${one.taken < 0 ? "−" : "+"}$${Math.abs(whole(one.part) - whole(one.part - one.taken)).toFixed(1)}</b></span></td>`, one.ticker);
        const side = (title, list) => `<div><h3>${title}</h3>${list.length ? `<table class="ct"><tbody>${list.map(line).join("")}</tbody></table>` : '<p class="nt">Nobody by $0.1 or more.</p>'}</div>`;
        return `<p class="nt">Of every $100 sold by these ${its.n} listed companies, a year before and now.</p><div class="sides">${side("Won Share", won)}${side("Lost Share", lost)}</div><p class="nt">A company can lose share and still grow. Buying another company counts as a gain.</p>`;
    }
    function keeps(name, its) {
        const one = industryOf.get(name), rows = its.own.filter((each) => each.margin !== null).sort((a, b) => b.sales - a.sales);
        return `<p class="say">${one.margin === null ? "Too few companies here state an operating profit for a typical one." : `The typical company keeps ${kept(one.margin)} of each $100 it sells, ${Math.abs(one.moved).toFixed(1) === "0.0" ? "as much as" : `$${Math.abs(one.moved).toFixed(1)} ${one.moved < 0 ? "less" : "more"} than`} a year before. ${one.wider} of ${one.known} keep more.`}</p><table class="ct"><thead><tr><th>Company</th><th class="sl">Sales</th><th class="sl">Growth</th><th>Kept of $100<br>a Year Before</th><th>Keeps of<br>$100 Now</th><th>Change<br>in $</th></tr></thead><tbody>${rows.slice(0, F.every.shown).map((each) => row(each, `<td class="sl">${money(each.sales)}</td><td class="sl">${colored(each.growth)}</td><td class="mu">${kept(each.marginBefore)}</td><td><b>${kept(each.margin)}</b></td><td>${points(whole(each.margin) - whole(each.marginBefore))}</td>`)).join("")}</tbody></table>${more(F.every.shown, rows.length)}<p class="nt">Largest first. Operating profit, before interest and tax. It can include one-time gains or costs, such as the sale of a brand.</p>`;
    }
    function official(name) {
        const its = monthly.get(name);
        if (!its) return `<h3>Official Figures</h3><p class="sm">The US Census Bureau has no monthly sales for this industry.</p>`;
        return `<h3>Official Figures, for Context <small>Census Bureau</small></h3>${facts([[`${its.counted}, ${part(D.quarter)}`, `<b>${percent(its.before)}</b>`], ["Our typical listed company", `<b>${percent(industryOf.get(name).typical)}</b>`], ["Moved together since 2011", `<b>${CLOSENESS[its.close] ?? "–"}</b>`], [`Official since ${MONTHS[(D.next[5] - 1) * 3]}`, `<b>${percent(its.sum)}</b>`]])}<p class="nt">Not the same thing: the Census Bureau counts sales in the US, also of private businesses. Many of our companies also sell abroad.</p>`;
    }
    const KINDS = { news: "Announcement", quarter: "Quarterly report", year: "Yearly report" };
    function evidence(one) {
        const { now, before, rows } = proofOf(one.ticker, one.end), its = group(one.industry.name), place = its.own.toSorted((a, b) => b.growth - a.growth).indexOf(one) + 1, past = rows.slice(-SPAN), line = (its, end, sales) => [`Quarter to ${date(end, true)}`, `<b>${exact(sales)}</b>`, its?.[4] ? `${KINDS[its[3]]} of ${date(its[4], true)}` : ""];
        const fast = one.growth, brings = its.more > 0 && one.added > 0 && isIn(one) ? 100 * one.added / its.more : 0, sales = now?.[1] ?? one.sales, old = before?.[1] ?? one.before, scale = Math.max(...past.map((row) => row[1])) >= 1e4 ? ["$ billions", 1e3, 0] : Math.max(...past.map((row) => row[1])) >= 1e3 ? ["$ billions", 1e3, 1] : ["$ millions", 1, 0];
        const say = `Its sales ${fast >= 95 && fast <= 110 ? "doubled" : fast > 0 ? `rose ${fast.toFixed(1)}%` : fast < 0 ? `fell ${Math.abs(fast).toFixed(1)}%` : "were the same"} in a year${brings >= 5 ? `. It brought ${Math.round(brings)}% of all extra sales in its industry` : isIn(one) ? `, against ${percent(one.industry.typical)} for the typical company of its industry` : ""}.`;
        return `<div class="whom">${logo(one.ticker)}<div><h2>${safe(one.name)}</h2><p>${one.ticker}<span class="long"> · proof from its reports</span><span class="brief"> · quarter to ${date(one.end, true)}</span></p></div></div><h3 class="ev-h">Supporting Evidence <small>${safe(one.name)}</small></h3><p class="ans">${say}</p>
            ${facts([line(now, now?.[0] ?? one.end, sales), before ? line(before, before[0], old) : ["The same quarter a year before", `<b>${exact(old)}</b>`], ["Difference", `<b>${sales < old ? "−" : "+"}${exact(Math.abs(Math.round(sales) - Math.round(old)))}</b>`], ["Growth", `<b>${colored(one.growth)}</b>`]], "big")}
            <div class="bts">${report(now, "Read the Report ↗", "bt k")}${report(before, "Year Before ↗", "bt")}<a class="bt" href="stock?stock=${encodeURIComponent(one.ticker)}">Stock Page</a><button class="bt${alike.includes(one.ticker) ? " on" : ""}" data-alike="${one.ticker}">${alike.includes(one.ticker) ? "✓ In Compare" : "+ Compare"}</button></div>
            ${!P ? '<p class="nt">Loading its reports …</p>' : now?.[3] === "year" || before?.[3] === "year" ? '<p class="nt">A yearly report gives the year. The quarter is the year less the first nine months.</p>' : now ? "" : '<p class="nt">We have no link to this report.</p>'}
            ${one.newer ? `<p class="new"><b class="nw">New</b> Quarter to ${date(one.newer.end)}, reported ${date(one.newer.filed)}: sales ${colored(one.newer.growth)} against a year before. ${report(P?.[one.ticker]?.find((row) => row[0] === one.newer.end), "Read It ↗")}</p>` : ""}
            ${past.length > 2 ? `<h3>Its Sales, Quarter by Quarter <small>${scale[0]}</small></h3>${columns(past.map((row) => [monthOf(row[0]), row[1] / scale[1]]), (value) => value.toLocaleString("en-US", { maximumFractionDigits: scale[2], minimumFractionDigits: scale[2] }))}` : ""}
            <h3>Beside ${isIn(one) ? "Its Industry" : "the Others"}</h3>${facts([["Place by sales growth", `<b>${place} of ${its.n}</b>`], ["A typical company grew", `<b>${percent(one.industry.typical)}</b>`], ...(isIn(one) ? [["Part of the industry’s sales", `${(one.part - one.taken).toFixed(1)}% → <b>${one.part.toFixed(1)}%</b>`]] : []), ...(one.margin === null ? [] : [["Keeps of each $100 of sales", `${kept(one.marginBefore)} → <b>${kept(one.margin)}</b>`]])])}
            ${isIn(one) && monthly.has(one.industry.name) ? `<details class="oc"><summary>Official Sales in the US, for Context</summary>${official(one.industry.name)}</details>` : ""}`;
    }

    // ---------------------------------------------------------------- My Stocks
    let told = null; // what was new when this tab was opened
    function own() {
        const kept = ownList(), example = !kept.length, rows = (example ? EXAMPLE : kept).map((ticker) => by.get(ticker)).filter(Boolean).sort((a, b) => gap(a) - gap(b)), behind = rows.filter((one) => gap(one) <= -1).length, outside = mine().length - mine().filter((ticker) => by.has(ticker) && isIn(by.get(ticker))).length;
        told ??= visited(D, true).news;
        all('[data-tab="mine"] .ct').forEach((badge) => badge.remove());
        const news = told.length ? told : rows.filter((one) => one.newer).map((one) => one.newer).sort((a, b) => (a.filed < b.filed ? 1 : -1)).slice(0, 2);
        const says = (one) => { const its = gap(one); return one.growth < 0 && one.industry.typical > 0 ? "Its industry grew, it sold less." : its <= -1 ? "It grew more slowly than its industry." : its < 1 ? "It grew like its industry." : one.growth < 0 ? "It fell less than its industry." : "It grew faster than its industry."; };
        const most = 30, line = (one) => { const its = gap(one), newest = one.newer ?? null; return `<tr ${toCompany(one.ticker, "who")}><td>${who(one, safe(one.industry.name))}</td><td class="l sl">${says(one)}</td><td>${colored(one.growth)}</td><td>${percent(one.industry.typical)}</td><td><b>${signed(its)}</b></td><td class="sl"><span class="gb"><i class="${its < 0 ? "dn" : "up"}" style="width:${Math.max(1, Math.min(50, 50 * Math.abs(its) / most))}%"></i>${Math.abs(its) > most ? `<u class="${its < 0 ? "left" : ""}">${its < 0 ? "◂" : "▸"}</u>` : ""}</span></td><td class="sl">${(one.part - one.taken).toFixed(1)}% → <b>${one.part.toFixed(1)}%</b></td><td class="l sl">${newest ? `<b class="nw">New</b> ${date(newest.filed)}: ${colored(newest.growth)}` : P?.[one.ticker] ? date(proofOf(one.ticker, one.end).now?.[4] ?? one.end) : "–"}</td>${extra.length ? `<td class="xx">${extra.includes(one.ticker) && !mine().includes(one.ticker) ? `<button class="x" data-drop="${one.ticker}" aria-label="Take out ${safe(one.name)}">×</button>` : ""}</td>` : ""}</tr>`; };
        const names = [...new Set([...rows.map((one) => one.industry.name), ...follows])].filter((name) => industryOf.has(name)), counted = names.filter((name) => monthly.has(name));
        wide(`<div class="pad">${head(`${behind || "None"} of ${few(rows.length, "Stock", "Stocks")} Grew Slower Than ${rows.length === 1 ? "Its" : "Their"} Industry`, `${example ? '<b class="nw">Example</b> ' : ""}${NOW} against ${WAS}${example ? " · add your own stocks, and they stand here instead" : ""}`, `<span class="add">${ask("mine", "Add a stock")}<span class="sug" hidden></span></span>${excel("mine")}`)}
            ${news.map((one) => `<div class="news"><b class="nw">New</b>${logo(one.ticker)}<p><b>${safe(one.name)} reported on ${date(one.filed)}</b><span>Its sales in the quarter to ${date(one.end)} ${one.growth < 0 ? "fell" : "rose"} ${Math.abs(one.growth).toFixed(1)}% against a year before.${one.last === null ? "" : ` In the quarter before they ${one.last < 0 ? "fell" : "rose"} ${Math.abs(one.last).toFixed(1)}%.`}</span></p>${report(P?.[one.ticker]?.find((row) => row[0] === one.end), "Read the Report ↗", "bt")}</div>`).join("")}
            <table class="mt"><thead><tr><th>Stock</th><th class="l sl">What It Means</th><th>Its Sales<br>Growth</th><th>Typical in<br>Its Industry</th><th>Difference<br>in Points</th><th class="sl">Slower &nbsp;|&nbsp; Faster</th><th class="sl">Its Part of the<br>Industry’s Sales</th><th class="l sl">Newest Report</th>${extra.length ? "<th></th>" : ""}</tr></thead><tbody>${rows.map(line).join("")}</tbody></table>
            <p class="nt">${example ? "" : `From your Portfolio, your Watchlist and what you add here. Only your browser knows them. ${outside > 0 ? `${few(outside, "stock isn’t", "stocks aren’t")} here: banks, insurers, property, funds and companies outside these ${named.length} industries.` : ""} `}Press a stock to see its reports.</p>
            <div class="tri"><div><h3>${example ? "These" : "Your"} Industries Now</h3><table class="ht"><thead><tr><th>Industry</th><th>Sold More</th><th>Year Before</th><th>Since Last Quarter</th></tr></thead><tbody>${names.map((name) => `<tr ${toIndustry(name)}><td><button>${follows.includes(name) ? "★ " : ""}${name}</button></td><td><b>${share(name)}%</b></td><td class="mu">${share(name, -5) ?? "–"}%</td><td>${step(name) >= 1 ? "faster" : step(name) <= -1 ? "slower" : "about the same"}</td></tr>`).join("")}</tbody></table></div>
            ${counted.length ? `<div><h3>Official Sales Since ${MONTHS[(D.next[5] - 1) * 3]} <small>US Census Bureau</small></h3><table class="ht"><thead><tr><th>Industry</th><th>${part(D.quarter)}</th><th>Since ${NEXT.slice(0, 3)}</th><th>Change in Points</th></tr></thead><tbody>${counted.map((name) => { const its = monthly.get(name); return `<tr><td>${name}</td><td>${percent(its.before)}</td><td><b>${percent(its.sum)}</b></td><td>${signed(its.gap)}</td></tr>`; }).join("")}</tbody></table></div>` : ""}
            <div><h3>What to Look At</h3><p class="sm">A stock behind its industry may have lost customers to others, sold a part of itself, or work in a slower corner of it. Its report helps to tell which.</p><p class="sm">A stock that grows slower than its industry isn’t a bad one by that alone.</p></div></div></div>`);
    }

    // ---------------------------------------------------------------- the quarter that is under way
    function next() {
        const set = F.next, rows = [...monthly.values()].sort((a, b) => b.gap - a.gap), stores = (D.monthly?.stores ?? []).map(([name, before, out, sum]) => ({ name, before, out, sum, gap: whole(sum - before) })).sort((a, b) => b.gap - a.gap), starts = (D.next[5] - 1) * 3, months = [0, 1, 2].slice(0, Math.max(1, ...rows.map((one) => one.out.length))).map((at) => MONTHS[starts + at].slice(0, 3));
        const faster = rows.filter((one) => one.gap >= 1).length, slower = rows.filter((one) => one.gap <= -1).length, shown = set.kind === "stores" ? stores : rows, upper = D.early.filter((one) => one.growth > 0).length, days = D.monthly?.days ?? {};
        const line = (one) => `<tr ${one.counted ? toIndustry(one.name) : ""}><td>${one.counted ? `<button class="tt">${one.name}</button>` : `<b class="tt">${one.name}</b>`}<small>${one.counted ?? ""}<span class="brief">${one.counted ? " · " : ""}${one.out.length === 1 ? `${months[0]} only` : `${months[0]} to ${months[one.out.length - 1]}`}</span></small></td><td>${percent(one.before)}</td>${months.map((_, at) => `<td class="sl mu">${one.out[at] == null ? "<small>not out yet</small>" : percent(one.out[at])}</td>`).join("")}<td><b>${percent(one.sum)}</b></td><td>${points(one.gap)}</td>${set.kind === "stores" ? "" : `<td class="sl">${CLOSENESS[one.close] ?? "–"}</td>`}</tr>`;
        const title = !rows.length ? `No Official Figures for ${NEXT} Yet` : faster >= slower ? `Early Official Figures: ${faster} of ${rows.length} Industries Faster` : `Early Official Figures: ${slower} of ${rows.length} Industries Slower`;
        wide(`<div class="pad sp"><section>${head(title, `Official monthly sales, US Census Bureau · against the same months a year before`, rows.length ? excel("next") : "")}
            ${rows.length ? `${pills("next", [["industries", `${rows.length} Industries`], ["stores", `${stores.length} Kinds of Stores`]], set.kind)}<table class="ot"><thead><tr><th>${set.kind === "stores" ? "Kind of Store" : "Industry"}</th><th>${part(D.quarter)}</th>${months.map((month) => `<th class="sl">${month}</th>`).join("")}<th>Since<br>${months[0]}</th><th>Change<br>in Points ↓</th>${set.kind === "stores" ? "" : '<th class="sl">Moved With Our<br>Companies</th>'}</tr></thead><tbody>${shown.map(line).join("")}</tbody></table>` : `<p class="sm">The first figures for ${MONTHS[starts]} come in the middle of ${MONTHS[starts + 1]}. This page adds them the same day.</p>`}</section>
            <section>${D.early.length ? `<h3>${few(D.early.length, "Company Has", "Companies Have")} Reported ${NEXT} <small>${upper} sold more than a year before</small></h3><p class="nt">Of ${number(C.length)}. Most report by ${date(due, true)}.</p><table class="et"><thead><tr><th>Company</th><th>Quarter<br>Ended</th><th class="sl">Sales</th><th>Growth</th><th class="sl">Quarter<br>Before</th><th>Proof</th></tr></thead><tbody>${D.early.map((one) => `<tr ${by.has(one.ticker) ? toCompany(one.ticker, "who") : ""}><td>${who(one, safe(one.industry.name))}</td><td>${date(one.end)}</td><td class="sl">${money(one.sales)}</td><td>${colored(one.growth)}</td><td class="sl mu">${percent(one.last)}</td><td>${report(P?.[one.ticker]?.find((row) => row[0] === one.end), "Report ↗") || "–"}</td></tr>`).join("")}</tbody></table>` : `<h3>Nobody Has Reported ${NEXT} Yet</h3><p class="nt">Most report by ${date(due, true)}.</p>`}
            ${rows.length ? `<h3>Before You Rely on It</h3><p class="sm">These are surveys, corrected in later months. They count all US businesses, private ones too, but not what American companies sell abroad. Higher prices count as higher sales, as with oil and metals. ${named.length - rows.length} of our industries, such as software, have no monthly figures. The last column says how closely our companies’ growth has moved with these figures since 2011, without the pandemic.</p><p class="nt">Data out on: ${[["stores", "stores"], ["factories", "factories"], ["wholesale", "wholesalers"]].filter(([key]) => days[key]).map(([key, words]) => `${words} ${date(days[key])}`).join(", ")}. Adjusted for the season and trading days. Growth is our calculation. The Census Bureau doesn’t endorse this page.</p>` : ""}</section></div>`);
    }

    // ---------------------------------------------------------------- the newest reports
    const freshRows = () => { const set = F.reported, own = new Set(ownList()); return D.fresh.filter((one) => (!set.industry || one.industry.name === set.industry) && (!set.size || (+set.size > 0 ? one.sales >= +set.size : one.sales < -set.size)) && (!set.pace || (one.last !== null && whole(one.growth - one.last) * set.pace >= 1)) && (!set.own || own.has(one.ticker))); };
    function reported() {
        const set = F.reported, all = D.fresh, rows = freshRows(), up = all.filter((one) => one.growth > 0).length, both = all.filter((one) => one.last !== null), share = Math.round(100 * up / Math.max(all.length, 1)), faster = both.filter((one) => one.growth > one.last).length;
        const kinds = D.industries.map((industry) => ({ name: industry.name, own: all.filter((one) => one.industry === industry) })).filter(({ own }) => own.length), groups = kinds.filter(({ name, own }) => own.length >= 5 && name !== REST).sort((a, b) => b.own.length - a.own.length);
        if (!all.length) { wide(`<div class="pad">${head("Nobody Reported in the Last 30 Days", `Most companies report in the seven weeks after a quarter ends. The newest full quarter is ${NOW}.`)}</div>`); return; }
        const change = (one) => { const its = one.last === null ? null : whole(one.growth - one.last); return its === null ? "–" : its >= 1 ? `<b class="gn">▲</b> ${one.growth < 0 ? "shrinking more slowly" : one.last < 0 ? "growing again" : "faster"}` : its <= -1 ? `<b class="rd">▼</b> ${one.growth >= 0 ? "slower" : one.last < 0 ? "shrinking faster" : "now shrinking"}` : "about the same"; };
        wide(`<div class="pad sp s2"><section>${head(`${share}% of the ${number(all.length)} Newest Reports Show Higher Sales`, `Reports to the SEC from ${date(D.since)} to ${date(D.until, true)} · each against the same months a year before · new ones every night`, excel("reported"))}
            <div class="bar">${choice("industry", "Industry", [["", "All Industries"], ...kinds.map(({ name, own }) => [name, `${name} (${own.length})`])], set.industry)}${choice("size", "Size", SIZES, set.size)}${choice("pace", "Pace", PACES, set.pace)}<button class="se c${set.own ? " on" : ""}" data-own aria-pressed="${set.own}">★ My Stocks</button></div>
            ${rows.length ? `<table class="rt"><thead><tr><th>Company</th><th>Reported ↓</th><th class="sl">Quarter<br>Ended</th><th class="sl">Sales</th><th>Growth</th><th class="sl">Three Months<br>Earlier</th><th class="l sl">Its Pace</th><th>Proof</th></tr></thead><tbody>${rows.slice(0, set.shown).map((one) => `<tr ${by.has(one.ticker) ? toCompany(one.ticker, "who") : ""}><td>${who(one, safe(one.industry.name))}</td><td>${date(one.filed)}</td><td class="sl">${date(one.end)}</td><td class="sl">${money(one.sales)}</td><td>${colored(one.growth)}</td><td class="sl mu">${percent(one.last)}</td><td class="l sl">${change(one)}</td><td>${report(P?.[one.ticker]?.find((row) => row[0] === one.end), "Report ↗") || "–"}</td></tr>`).join("")}</tbody></table>${more(set.shown, rows.length)}` : `<p class="empty">${set.own ? "None of your stocks has reported in these 30 days." : "No report fits all of these."}</p>`}</section>
            <section>${keys([["Sold More", `${share}%`, `${up} of ${all.length} companies`], ["Grew Faster Than Before", `${faster} of ${both.length}`, "Than three months earlier"], ["Typical Growth", percent(middle(all.map((one) => one.growth))), "Company in the middle"]])}
            ${groups.length > 1 ? `<h3>By Industry <small>Five or more new reports</small></h3><table class="ht"><thead><tr><th>Industry</th><th>Sold More</th><th>Three Months<br>Earlier</th><th>Typical<br>Growth</th></tr></thead><tbody>${groups.map(({ name, own }) => { const known = own.filter((one) => one.last !== null); return `<tr ${toIndustry(name)}><td><button>${name}</button></td><td><b>${own.filter((one) => one.growth > 0).length} of ${own.length}</b></td><td class="mu">${known.filter((one) => one.last > 0).length} of ${known.length}</td><td>${colored(middle(own.map((one) => one.growth)))}</td></tr>`; }).join("")}</tbody></table><p class="nt"><b>Not a fair sample of all companies.</b> The largest groups are ${groups[0].name} (${groups[0].own.length}) and ${groups[1].name} (${groups[1].own.length}).</p>` : ""}</section></div>`);
    }

    // ---------------------------------------------------------------- the last eight quarters side by side
    const warm = (value) => (!value ? "" : value >= 15 ? "g3" : value >= 7 ? "g2" : value > 0 ? "g1" : value > -5 ? "r1" : value > -15 ? "r2" : "r3");
    function quarterRows() {
        const by = { change: (name) => -(step(name) ?? -99), growth: (name) => -typicals(name).at(-1), name: (name) => name }[F.quarters.sort];
        return named.map((one) => one.name).filter((name) => step(name) !== null).sort((a, b) => (by(a) < by(b) ? -1 : 1));
    }
    const spans = () => `<div class="pl spans" style="--n:2">${[["quarters", "Last 2 Years"], ["history", "Since 2011"]].map(([view, words]) => `<button ${to({ view })} data-stay aria-pressed="${S.tab === view}">${words}</button>`).join("")}</div>`;
    function quarters() {
        const set = F.quarters, last = H.quarters.slice(-SPAN), rows = quarterRows(), lead = [...rows].sort((a, b) => Math.abs(pace(b)) - Math.abs(pace(a)) || Math.abs(step(b)) - Math.abs(step(a)))[0], run = pace(lead), up = rows.filter((name) => step(name) >= 1).length, down = rows.filter((name) => step(name) <= -1).length;
        const line = (name, words) => `<tr${name === ALL ? ' class="sum"' : ` ${toIndustry(name)}`}><td>${name === ALL ? name : `<button class="tt">${name}</button>`}<small class="brief">${words}</small></td><td class="l mu sl">${words}</td>${typicals(name).slice(-SPAN).map((value, at) => `<td class="${warm(value)} ${at < SPAN / 2 ? "older" : "newer"}">${percent(value)}</td>`).join("")}<td class="sl">${points(step(name))}</td></tr>`;
        wide(`<div class="pad">${head(Math.abs(run) >= 3 ? `${lead}: ${run > 0 ? "Faster" : "Slower"} ${NUMBERS[Math.abs(run)]} Quarters in a Row` : `${up} Industries Speed Up, ${down} Slow Down`, `Typical sales growth, each quarter against the same quarter a year before · ${up} industries sped up in ${NOW}, ${down} slowed`, `${spans()}${excel("quarters")}`)}
            <div class="bar">${pills("quarters", [["change", "Biggest Change First"], ["growth", "Fastest First"], ["name", "A to Z"]], set.sort)}<span class="brief">${pills("old", [["", "Newest Four"], ["1", "Four Before"]], set.old ? "1" : "")}</span></div>
            <table class="qt${set.old ? " old" : ""}"><thead><tr><th>Industry</th><th class="l sl">Pace</th>${last.map((quarter, at) => `<th class="${at < SPAN / 2 ? "older" : "newer"}">${part(quarter)}<br>${quarter.slice(0, 4)}</th>`).join("")}<th class="sl">Change<br>in Points</th></tr></thead><tbody>${line(ALL, "all industries together")}${rows.map((name) => line(name, paceWord(name))).join("")}</tbody></table><p class="nt">Typical is the company in the middle. “Faster” and “slower” mean by one point or more against the quarter before. In small industries one company can move it by that much. This is what companies reported. It doesn’t say how the next quarter will be.</p></div>`);
    }

    // ---------------------------------------------------------------- sales beside profit
    function profit() {
        const seen = named.filter((one) => one.moved !== null), good = seen.filter((one) => one.typical > 0 && one.moved > 0).length, squeezed = seen.filter((one) => one.typical > 0 && one.moved < 0).sort((a, b) => a.moved - b.moved)[0], missing = named.filter((one) => one.moved === null).map((one) => one.name);
        const line = (one) => `<tr ${to({ industry: one.name, part: "profit" })}><td><button>${one.name}</button></td><td>${colored(one.typical)}</td><td><b>${kept(one.margin)}</b></td><td>${points(one.moved)}</td><td class="mu sl">${one.wider} of ${one.known}</td></tr>`, sides = [["Keeping Less", seen.filter((one) => one.moved < 0).sort((a, b) => a.moved - b.moved)], ["Keeping More or the Same", seen.filter((one) => one.moved >= 0).sort((a, b) => b.moved - a.moved)]];
        wide(`<div class="pad sp s3"><section>${head(squeezed ? `${squeezed.name}: Selling More, Keeping Less` : `${good} of ${seen.length} Industries Sell More and Keep More`, `<span class="long">Right: the typical company sells more than a year before. Up: it keeps more of each $100 it sells. </span>${NOW} against ${WAS}.`)}<div class="in-map"></div></section>
            <section><p class="ans">In ${good} of ${seen.length} industries the typical company sells more and keeps more.${squeezed ? ` ${squeezed.name} keeps $${Math.abs(squeezed.moved).toFixed(1)} less of each $100.` : ""}</p>${sides.map(([title, rows]) => `<h3>${title} <small>${few(rows.length, "industry", "industries")}</small></h3><table class="ht"><thead><tr><th>Industry</th><th>Sales<br>Growth</th><th>Keeps of<br>$100</th><th>Change<br>in $</th><th class="sl">Companies<br>Keeping More</th></tr></thead><tbody>${rows.map(line).join("")}</tbody></table>`).join("")}<div class="bts">${excel("profit")}</div><p class="nt">Keeps: operating profit, before interest and tax. It can include one-time gains, such as the sale of a brand.${missing.length ? ` Too few companies in ${listed(missing)} state one.` : ""}</p></section></div>`);
        const place = $(".in-map", box);
        if (place && !phone() && !place.firstChild) map(place, seen, (name) => go(link({ industry: name, part: "profit" })));
    }

    // ---------------------------------------------------------------- Compare
    const shared = () => S.with.split("|").filter(Boolean);
    const chosen = (kind = F.compare.kind) => { const sent = shared(), fits = (one) => (kind === "industries" ? industryOf.has(one) && one !== REST : by.has(one)), its = sent.some(fits) ? sent : kind === "industries" ? beside : alike, known = its.filter(fits).slice(0, NEAR); return known.length ? known : kind === "industries" ? PAIR.filter(fits).slice(0, phone() ? 2 : 5) : EXAMPLE.filter(fits).slice(0, phone() ? 2 : 5); };
    function setBeside(list) {
        const its = [...new Set(list)].slice(-NEAR);
        if (F.compare.kind === "industries") store("sales-compare", beside = its); else store("sales-compare-companies", alike = its);
        if (S.with) go(link({ view: "compare" }), true); else draw();
    }
    function compareRows() { // [title of a group] or [what it is, a value for each column as text, and as shown if that differs]
        const its = chosen(), rows = [];
        const add = (words, value, shown) => rows.push([words, its.map(value), shown ? its.map(shown) : null]);
        if (F.compare.kind === "industries") {
            rows.push([`How Many Grow, ${NOW}`]);
            add("Sold more than a year before", (name) => `${share(name)}%`, (name) => `<b>${share(name)}%</b>`);
            add("The same a year before", (name) => (share(name, -5) === null ? "–" : `${share(name, -5)}%`));
            add("Companies counted", (name) => group(name).n);
            rows.push(["How Fast"]);
            add("Typical growth, the company in the middle", (name) => percent(group(name).typical), (name) => `<b>${percent(group(name).typical)}</b>`);
            add("All sales together", (name) => percent(group(name).total));
            add("Together without the two that brought most", (name) => percent(group(name).without));
            add("Sales of the quarter", (name) => money(group(name).now));
            rows.push(["Who Brought the Extra Sales"]);
            const maker = (at) => [(name) => { const { two: top, more } = group(name); return `${top[at].name}${more > 0 ? ` ${(100 * top[at].added / more).toFixed(0)}%` : ` ${added(top[at].added)}`}`; }, (name) => { const { two: top, more } = group(name); return `<span class="who">${logo(top[at].ticker)}<b title="${safe(top[at].name)}">${safe(called(top[at]))}</b><em>${more > 0 ? `${(100 * top[at].added / more).toFixed(0)}%` : added(top[at].added)}</em></span>`; }];
            add("First", ...maker(0));
            add("Second", ...maker(1));
            add("Both together", two, (name) => `<b>${two(name)}</b>`);
            rows.push(["Is It Speeding Up?"]);
            H.quarters.slice(-4).forEach((quarter, at) => add(term(quarter), (name) => percent(typicals(name).at(at - 4))));
            rows.push(["What Is Left"]);
            add("Keeps of each $100, typical company", (name) => kept(industryOf.get(name).margin), (name) => `<b>${kept(industryOf.get(name).margin)}</b>`);
            add("Change in a year, in $", (name) => (industryOf.get(name).moved === null ? "–" : signed(industryOf.get(name).moved)), (name) => (industryOf.get(name).moved === null ? "–" : points(industryOf.get(name).moved)));
        } else {
            const of = (run) => (ticker) => run(by.get(ticker));
            rows.push(["Its Sales"]);
            add("Industry", of((one) => one.industry.name));
            add("Quarter ended", of((one) => date(one.end, true)));
            add("Sales", of((one) => money(one.sales)), of((one) => `<b>${money(one.sales)}</b>`));
            add("A year before", of((one) => money(one.before)));
            add("Growth", of((one) => percent(one.growth)), of((one) => colored(one.growth)));
            add("Growth in the quarter before", of((one) => percent(one.last)));
            rows.push(["Beside Its Industry"]);
            add("Typical growth of the industry", of((one) => percent(one.industry.typical)));
            add("Difference in points", of((one) => signed(gap(one))), of((one) => `<b>${signed(gap(one))}</b>`));
            add("Place by growth", of((one) => `${group(one.industry.name).own.toSorted((a, b) => b.growth - a.growth).indexOf(one) + 1} of ${group(one.industry.name).n}`));
            add("Part of the industry’s sales", of((one) => `${one.part.toFixed(1)}%`));
            add("The same a year before", of((one) => `${(one.part - one.taken).toFixed(1)}%`));
            rows.push(["What Is Left"]);
            add("Keeps of each $100", of((one) => kept(one.margin)), of((one) => `<b>${kept(one.margin)}</b>`));
            add("A year before", of((one) => kept(one.marginBefore)));
            rows.push(["Proof"]);
            add("Report", of((one) => { const { now } = proofOf(one.ticker, one.end); return now?.[2] ? SEC + now[2] : "–"; }), of((one) => report(proofOf(one.ticker, one.end).now, "Report ↗") || "–"));
        }
        return rows;
    }
    function compare() {
        if (shared().length) F.compare.kind = industryOf.has(shared()[0]) ? "industries" : "companies";
        const set = F.compare, its = chosen(), rows = compareRows(), isIndustry = set.kind === "industries";
        const best = (values) => { const known = values.map((value) => (/^[+−$]*[\d,.]+%?$/.test(String(value)) ? parseFloat(String(value).replace("−", "-").replace(/[+$,%]/g, "")) : null)), top = Math.max(...known.filter((value) => value !== null)); return known.length > 1 && known.every((value) => value !== null) && known.filter((value) => value === top).length === 1 ? known.indexOf(top) : -1; };
        wide(`<div class="bar edge">${pills("compare", [["industries", "Industries"], ["companies", "Companies"]], set.kind)}<span class="add">${ask("compare", isIndustry ? `Add an industry, up to ${NEAR}` : `Add a company, up to ${NEAR}`)}<span class="sug" hidden></span></span><span class="nt">${isIndustry ? `Same quarter and same rule for all: ${NOW} against ${WAS}` : `Each company’s own quarter, counted as ${NOW}`}</span><span class="ac r"><button class="bt" data-copy>Copy Link</button>${excel("compare")}</span></div>
            <div class="full"><table class="cmp" style="--many:${its.length}"><thead><tr><th></th>${its.map((one) => `<th><span>${isIndustry ? `<button class="link" ${toIndustry(one)}>${safe(one)}</button>` : `<button class="link" ${toCompany(one, "who")}>${safe(by.get(one).name)}</button>`}${its.length > 1 ? `<button class="x" data-away="${safe(one)}" aria-label="Take out ${safe(one)}">×</button>` : ""}</span></th>`).join("")}</tr></thead><tbody>${rows.map(([words, values, shown]) => (values ? `<tr><td>${words}</td>${(shown ?? values.map(safe)).map((value, at) => `<td${best(values) === at ? ' class="best"' : ""}>${value}</td>`).join("")}</tr>` : `<tr class="gr"><td colspan="${its.length + 1}">${words}</td></tr>`)).join("")}</tbody></table></div><p class="nt edge">Shaded: the highest in its row. Parts are rounded, so they can miss a sum by one point.</p>`);
    }

    // ---------------------------------------------------------------- fifteen years
    const shade = (value) => (value === null ? "no" : value >= 90 ? "u3" : value >= 75 ? "u2" : value >= 60 ? "u1" : value > 40 ? "fl" : value > 25 ? "d1" : value > 10 ? "d2" : "d3");
    const yearNames = () => named.map((one) => one.name).sort((a, b) => share(b) - share(a));
    let pointed = null; // [industry, quarter] that the visitor points at
    function years() {
        const set = F.history, names = yearNames(), lows = names.map((name) => { const known = shares(name).map((value, at) => [value, at]).filter(([value, at]) => value !== null && !H.quarters[at].startsWith("2020")); return [name, ...known.reduce((one, other) => (other[0] < one[0] ? other : one))]; }).sort((a, b) => a[1] - b[1])[0];
        const table = set.as === "table", last = H.quarters.length - 1, spots = H.quarters.map((_, at) => last - at).filter((at) => set.every || (last - at) % 4 === 0), typical = set.show === "typical", say = (value) => (value === null || value === undefined ? "–" : typical ? percent(value) : `${value}%`), of = (name) => (typical ? typicals(name) : shares(name));
        const line = (name) => `<div class="hr" data-line="${safe(name)}"><b>${name === ALL ? name : `<button ${toIndustry(name)}>${name}</button>`}</b><p>${shares(name).map((value) => `<i class="${shade(value)}"></i>`).join("")}</p><em>${share(name)}%</em></div>`;
        wide(`<div class="pad">${head("When Whole Industries Shrank, and When They Came Back", table ? `${term(H.quarters[0])} to ${NOW}, each quarter against the same one a year before` : `Each box is a quarter, ${term(H.quarters[0])} to ${NOW}. Green: most companies sold more than a year before. Red: most sold less.`, spans() + pills("history", [["picture", "Picture"], ["table", "Table"]], set.as))}
            ${table ? `<div class="bar">${choice("show", "Show", [["share", "Companies That Sold More, %"], ["typical", "Typical Sales Growth"]], set.show)}${choice("every", "Quarters", [["", `${part(D.quarter)} of Each Year`], ["1", "Every Quarter"]], set.every ? "1" : "")}</div><div class="full rolls" tabindex="0" role="region" aria-label="Table of 15 years"><table class="yt"><thead><tr><th>Industry</th>${spots.map((at) => `<th>${part(H.quarters[at])}<br>${H.quarters[at].slice(0, 4)}</th>`).join("")}</tr></thead><tbody>${[ALL, ...names].map((name) => `<tr${name === ALL ? ' class="sum"' : ` ${toIndustry(name)}`}><td>${name}</td>${spots.map((at) => { const value = of(name)[at] ?? null; return `<td class="${typical ? warm(value) : value === null ? "" : `s-${shade(value)}`}">${say(value)}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div><p class="nt">A dash means too few companies.</p>`
                : `<div class="key"><span>Sold more:</span>${[["d3", "up to 10%"], ["d2", "to 25%"], ["d1", "to 40%"], ["fl", "about half"], ["u1", "from 60%"], ["u2", "from 75%"], ["u3", "from 90%"], ["no", "empty: too few companies"]].map(([kind, words]) => `<span><i class="${kind}"></i>${words}</span>`).join("")}</div><p class="told" aria-live="polite"></p><div class="heat"><div class="ys">${H.quarters.map((quarter, at) => (quarter.endsWith("Q1") && quarter.slice(0, 4) % (phone() ? 4 : 2) === 0 ? `<em style="left:${100 * at / H.quarters.length}%">${quarter.slice(0, 4)}</em>` : "")).join("")}</div>${[ALL, ...names].map(line).join("")}</div>`}
            ${sent.get ? `<div class="take"><h3>Take the Numbers With You</h3><p class="nt">Every quarter since ${H.quarters[0].slice(0, 4)}: how many companies, how many sold more, and the typical growth. One industry a file, for Excel.</p><div class="bar">${choice("file", "Industry", [ALL, ...Object.keys(H.rows)].map((name) => [name, name]), set.file)}<slot name="get"></slot></div></div>` : ""}</div>`);
        if (sent.get) { // the button is the site's own and counts downloads, so it lives outside this page's shadow
            let slot = $('[slot="get"]', host);
            if (!slot) { slot = Object.assign(document.createElement("div"), { slot: "get" }); host.append(slot); }
            slot.innerHTML = sent.get.replaceAll("-NAME", `-${set.file.toLowerCase().replace(/[^a-z]+/g, "-")}`);
        }
        if (!table) point(...(pointed ?? [lows[0], lows[2]]), !pointed);
    }
    function point(name, at, worst) {
        const line = all("[data-line]", box).find((one) => one.dataset.line === name), value = shares(name)[at] ?? null;
        $(".heat .on", box)?.classList.remove("on");
        $("p", line).children[at].classList.add("on");
        $(".told", box).innerHTML = `<b>${name}, ${term(H.quarters[at])}:</b> ${value === null ? "too few companies" : `${value}% sold more than a year before${worst ? ", the worst outside the pandemic" : ""}`}`;
    }

    // ---------------------------------------------------------------- downloads, at most MOST rows
    function download(rows, name) {
        const cell = (value) => { const text = String(value ?? "").replace(/−/g, "-"), safeText = typeof value !== "number" && /^[=+@\t\r-]/.test(text) && !/^[+-][\d,.]+%?$/.test(text) ? `'${text}` : text; return /[",\n]/.test(safeText) ? `"${safeText.replace(/"/g, '""')}"` : safeText; };
        const made = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([`\ufeff${[...rows, [], [`Source: reports to the SEC, put in order by BullArrow. ${NOW} against ${WAS}. Not investment advice.`]].map((row) => row.map(cell).join(",")).join("\r\n")}`], { type: "text/csv" })), download: `${name}.csv` });
        made.click();
        setTimeout(() => URL.revokeObjectURL(made.href), 1000);
    }
    const address = (ticker, end) => { const { now } = proofOf(ticker, end); return now?.[2] ? SEC + now[2] : ""; };
    const FILES = {
        industries: () => [[["Industry", "Companies", "Sold More", "Sold More %", "A Year Before %", "Typical Growth %", "All Sales Together %", "Without the Top Two %", "From Top Two %", "First", "Second", "Sales $M"], ...[ALL, ...industryRows()].map((name) => { const its = group(name); return [name, its.n, its.grew, share(name), share(name, -5), its.typical, whole(its.total), whole(its.without), its.both === null ? "" : whole(its.both), its.two[0].name, its.two[1].name, Math.round(its.now)]; })], "Industry Sales"],
        industry: () => [[["Company", "Ticker", "Quarter Ended", "Sales $M", "A Year Before $M", "Growth %", "Against Industry, Points", "Part of Industry %", "A Year Before %", "Extra Sales $M", "Keeps of $100", "A Year Before", "Report"], ...(S.part === "every" ? everySorted(group(S.industry).own) : biggest(S.industry)).slice(0, MOST).map((one) => [one.name, one.ticker, one.end, one.sales, whole(one.before), one.growth, gap(one), one.part, whole(one.part - one.taken, 2), whole(one.added), one.margin, one.marginBefore, address(one.ticker, one.end)])], `Industry Sales ${S.industry}`],
        mine: () => [[["Company", "Ticker", "Industry", "Quarter Ended", "Growth %", "Typical in Industry %", "Difference, Points", "Report"], ...(ownList().length ? ownList() : EXAMPLE).map((ticker) => by.get(ticker)).filter(Boolean).slice(0, MOST).map((one) => [one.name, one.ticker, one.industry.name, one.end, one.growth, one.industry.typical, gap(one), address(one.ticker, one.end)])], "My Stocks and Their Industries"],
        next: () => [[["Industry", "What Is Counted", `${part(D.quarter)} %`, `Since ${NEXT.slice(0, 3)} %`, "Change, Points", "Months Out", "Moved With Our Companies"], ...[...monthly.values()].sort((a, b) => b.gap - a.gap).map((one) => [one.name, one.counted, one.before, one.sum, one.gap, one.out.length, CLOSENESS[one.close] ?? ""]), ["Source of this table: US Census Bureau. Growth is our calculation."]], `Official Sales ${term(D.next)}`],
        reported: () => [[["Company", "Ticker", "Industry", "Reported", "Quarter Ended", "Sales $M", "Growth %", "Three Months Earlier %", "Report"], ...freshRows().slice(0, MOST).map((one) => [one.name, one.ticker, one.industry.name, one.filed, one.end, one.sales, one.growth, one.last, address(one.ticker, one.end)])], "Just Reported"],
        quarters: () => [[["Industry", "Pace", ...H.quarters.slice(-SPAN).map(term), "Change, Points"], ...[ALL, ...quarterRows()].map((name) => [name, name === ALL ? "" : paceWord(name), ...typicals(name).slice(-SPAN), step(name)])], "Typical Growth by Quarter"],
        profit: () => [[["Industry", "Typical Sales Growth %", "Keeps of $100", "Change in $", "Keeping More", "Companies With a Profit Line"], ...named.filter((one) => one.moved !== null).sort((a, b) => a.moved - b.moved).map((one) => [one.name, one.typical, one.margin, one.moved, one.wider, one.known])], "Sales and Profit"],
        compare: () => [[["", ...chosen().map((one) => (by.has(one) && F.compare.kind === "companies" ? by.get(one).name : one))], ...compareRows().map(([words, values]) => [words, ...(values ?? [])])], "Compare"],
    };

    // ---------------------------------------------------------------- presses and typing
    const keep = (name, list, value) => { const its = list.includes(value) ? list.filter((one) => one !== value) : [...list, value].slice(-50); store(name, its); return its; };
    on(root, "click", (event) => {
        const target = event.target.closest("button, a, [data-go], [data-pill]");
        if (!event.target.closest(".add")) for (const slot of all(".sug")) slot.hidden = true;
        if (!target || target.tagName === "A") return;
        const its = target.dataset;
        if (its.tab) { S.with = ""; go(link({ view: its.tab === "big" ? "" : its.tab })); return; }
        if (its.pill) {
            if (its.pill === "old") F.quarters.old = Boolean(its.value); else if (its.pill === "history") F.history.as = its.value; else if (["next", "compare"].includes(its.pill)) F[its.pill].kind = its.value; else F[its.pill].sort = its.value;
            if (its.pill === "compare" && S.with) { S.with = ""; go(link({ view: "compare" }), true); return; }
            draw();
            return;
        }
        if (its.sort) { const set = F.every; set.down = set.sort === its.sort ? !set.down : its.sort !== "name"; set.sort = its.sort; draw(); return; }
        if (its.find) { F.industries.find = +its.find; draw(); return; }
        if ("seek" in its) { if (phone()) go(link({ view: "industries" })); const field = $(phone() ? '[data-ask="industries"]' : '[data-ask="find"]', box); field.scrollIntoView({ block: "center" }); field.focus(); return; }
        if ("play" in its) { play(); return; }
        if (its.star) { follows = keep("sales-industries", follows, its.star); draw(); return; }
        if (its.beside) { beside = keep("sales-compare", beside, its.beside).slice(-NEAR); draw(); return; }
        if (its.alike) { alike = keep("sales-compare-companies", alike, its.alike).slice(-NEAR); draw(); return; }
        if (its.away) { setBeside(chosen().filter((one) => one !== its.away)); return; }
        if (its.drop) { extra = keep("sales-list", extra, its.drop); draw(); return; }
        if (its.add) { if (S.tab === "compare") setBeside([...chosen(), its.add]); else { if (!extra.includes(its.add)) extra = keep("sales-list", extra, its.add); draw(); } return; }
        if ("own" in its) { F.reported.own = !F.reported.own; F.reported.shown = STEP; draw(); return; }
        if ("next" in its) { (S.tab === "reported" ? F.reported : F.every).shown += STEP; draw(); return; }
        if ("copy" in its) { navigator.clipboard?.writeText(location.origin + location.pathname + link({ view: "compare", with: chosen().join("|") })).then(() => { target.textContent = "Copied"; setTimeout(() => { target.textContent = "Copy Link"; }, 1500); }).catch(() => {}); return; }
        if (its.file) { download(...FILES[its.file]()); return; }
        const way = target.closest("[data-go]");
        if (way) { if (way.dataset.go.includes("industry=") && !way.hasAttribute("data-stay") && !way.closest(".mid")) F.every.shown = 25; go(way.dataset.go, "stay" in way.dataset || !phone()); }
    });
    on(root, "change", ({ target }) => {
        const key = target.dataset.set;
        if (!key) return;
        const set = F[S.tab];
        set[key] = key === "every" ? Boolean(target.value) : target.value;
        if (S.tab === "reported") set.shown = STEP;
        draw();
    });
    const offers = (field) => {
        const text = field.value.trim().toLowerCase(), slot = field.nextElementSibling, isIndustry = S.tab === "compare" && F.compare.kind === "industries", its = isIndustry ? named.map((one) => one.name).filter((name) => name.toLowerCase().includes(text)) : found(text, S.tab === "mine" ? C.filter(isIn) : C).slice(0, 6);
        slot.hidden = !text && !isIndustry;
        slot.innerHTML = its.length ? its.map((one) => (isIndustry ? `<button data-add="${safe(one)}">${safe(one)}</button>` : `<button data-add="${one.ticker}">${who(one)}</button>`)).join("") : `<small>${isIndustry ? "No industry with this name." : `Nobody with this name here. Banks, insurers, property and companies with under $25 million in sales a quarter are left out.`}</small>`;
    };
    on(root, "input", ({ target }) => {
        if ("when" in target.dataset) { stop(); paint(+target.value); return; }
        const key = target.dataset.ask;
        if (key === "industries" || key === "find") {
            F.industries.ask = target.value;
            if (key === "industries") { draw(); return; }
            target.value = ""; // what is typed on the first tab goes on in the list
            go(link({ view: "industries" }), true);
            const field = $('[data-ask="industries"]', box);
            field.focus();
            field.setSelectionRange(field.value.length, field.value.length);
        } else if (key) offers(target);
    });
    on(root, "focusin", ({ target }) => { if (target.dataset.ask === "compare") offers(target); });
    on(root, "keydown", (event) => {
        const key = event.target.dataset?.ask;
        if (event.key === "Enter" && key) {
            event.preventDefault();
            if (key === "industries") $(".sc tbody tr[data-go]", box)?.click(); else $("[data-add]", event.target.parentElement)?.click();
        }
        if (event.key === "Escape") for (const slot of all(".sug")) slot.hidden = true;
    });
    for (const name of ["pointermove", "pointerdown"]) on(root, name, (event) => { // where in the row, not which box: on a phone a box is thinner than a finger
        const boxes = event.target.closest?.(".hr > p");
        if (!boxes) return;
        const { left, width } = boxes.getBoundingClientRect(), at = Math.max(0, Math.min(H.quarters.length - 1, Math.floor((event.clientX - left) / width * H.quarters.length)));
        pointed = [boxes.parentElement.dataset.line, at];
        point(...pointed);
    });
    let narrow = phone(), width = innerWidth;
    on(window, "resize", () => { if (phone() !== narrow || (S.tab === "profit" && innerWidth !== width)) { narrow = phone(); width = innerWidth; for (const part of all(".page, .mid, .ev, .sc", box)) part.was = null; draw(); } });
    history.replaceState({ ...history.state, industries: true }, "");
    draw();
    if (sent.proof) read(sent.proof).then((its) => { P = its; draw(); }).catch((error) => { console.error(error); P = {}; draw(); }); else { P = {}; draw(); }
}
