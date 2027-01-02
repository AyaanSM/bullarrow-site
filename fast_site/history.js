// The page Company Financials: search a company, see everything we know of each of its years, read every line of its statements, then and now, and take
// all of it to Excel or Google Sheets. Only admins can open it so far, see history_files.js, which answers what this asks for. The tabs are in
// company_one.js, company_statements.js and history_start.js (Find Companies). workbook.js makes the Excel file, and data_page.js has what else the
// filings say and the view Connect a Program.
//
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

import { SHEETS, firstOf, headsOf, inMillions, isApart, isCut, nameOf, reportLink, withoutUnread, workbook } from "WORKBOOK";

const { root, base } = window.offherdSite, page = document.querySelector("#history");
const KNOWN = [320193, 1018724, 1045810, 1418091, 719739]; // numbers at the SEC of Apple, Amazon, Nvidia, Twitter and Silicon Valley Bank, for an empty search
const TABS = { key: "Key Figures", ...SHEETS, ratios: "Ratios", changed: "What Changed" };
const FEW = 5; // companies beside the search, the last that were opened

const STYLE = `
#history {--h-blue: color-mix(in srgb, #5b93dd 52%, var(--c-surface)); --h-on: #4f7fb8; --h-none: color-mix(in srgb, var(--c-edge) 60%, var(--c-surface)); --h-green: color-mix(in srgb, #0f9a63 46%, var(--c-surface)); --h-red: color-mix(in srgb, #e0483a 52%, var(--c-surface)); --h-sel: color-mix(in srgb, #5b93dd 11%, var(--c-surface)); --h-watch: color-mix(in srgb, #e0a100 18%, var(--c-surface));}
#history {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; width: 100%;} #history > * {min-width: 0;} #history [hidden] {display: none !important;}
.hi-bar {display: flex; flex-wrap: wrap; align-items: center; gap: 0 2rem; border-bottom: 1px solid var(--c-line);} .hi-bar h1 {margin: 0 !important; padding: .4rem 0 !important; font-size: 1.5rem !important;} .hi-bar > p {flex-basis: 100%; order: 3; margin: .2rem 0 .8rem !important;} .hi-ways {display: flex; gap: 1.6rem;} .hi-ways button {min-height: 48px; margin-bottom: -1px; padding: .2rem 0; font: inherit; font-size: 1rem; font-weight: 500; color: var(--c-muted); background: none; border: 0; border-bottom: 2px solid transparent; cursor: pointer; white-space: nowrap;} .hi-ways button:hover {color: var(--c-ink);} .hi-ways button[aria-selected=true] {font-weight: 600; color: var(--c-ink); border-color: var(--c-accent);}
.hi-top {display: flex; gap: .7rem; align-items: center;} .hi-find {position: relative; flex: 1 1 24rem; max-width: 44rem;} .hi-one .hi-find {flex: 0 0 20rem;} .hi-find input::-webkit-search-cancel-button {filter: grayscale(1);} .hi-find input {width: 100%; min-height: 48px; font: inherit; font-size: 1rem; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; padding: .5rem 1rem .5rem 2.9rem;} .hi-find input:focus {outline: 2px solid var(--c-accent); outline-offset: 1px;} .hi-find input::placeholder {color: var(--c-muted); opacity: 1;}
.hi-last {display: flex; gap: .5rem; flex: 1; min-width: 0; padding: 1px; overflow-x: auto; scrollbar-width: none;} .hi-last button {display: flex; flex: 1 1 0; align-items: center; gap: .6rem; min-width: 8.5rem; height: 50px; padding: 0 .7rem; font: inherit; text-align: left; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 12px; cursor: pointer;} .hi-last button:hover {border-color: var(--c-edge);} .hi-last button[aria-pressed=true] {background: var(--c-panel); border-color: var(--c-accent); box-shadow: 0 0 0 1px var(--c-accent);} .hi-last .hi-face {width: 28px; height: 28px;} .hi-last button > span:last-child {min-width: 0;} .hi-last :is(b, small) {display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.25;} .hi-last b {font-size: var(--text); font-weight: 600;} .hi-last small {font-size: 12px; color: var(--c-muted);}
@media (max-width: 800px) {.hi-one .hi-top {display: block;} .hi-one .hi-find {max-width: none;} .hi-last {margin-top: .6rem;} .hi-last button {flex: none; max-width: 11rem;} .hi-bar {gap: 0 1rem;} .hi-bar h1 {flex-basis: 100%; font-size: 1.2rem !important;} .hi-ways {gap: 1.3rem;}}
.hi-find > .icon {position: absolute; left: .9rem; top: 24px; transform: translateY(-50%); font-size: 1.35rem; color: var(--c-muted); pointer-events: none;}
.hi-found {position: absolute; z-index: 20; left: 0; right: 0; top: calc(100% + 6px); margin: 0; padding: 6px; list-style: none; background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; box-shadow: 0 8px 24px var(--c-shadow); max-height: 26rem; overflow: auto;}
.hi-found li {display: flex; align-items: center; gap: .7rem; min-height: 52px; padding: .35rem .6rem; border-radius: 8px; cursor: pointer; line-height: 1.35;} .hi-found li[aria-selected=true] {background: var(--c-panel);} .hi-found li.none {cursor: default; color: var(--c-muted);} .hi-found li > span:not(.hi-face) {min-width: 0; flex: 1;} .hi-found b {font-weight: 600; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found small {display: block; color: var(--c-muted); font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found em {font-style: normal; color: var(--c-muted); font-size: var(--small); white-space: nowrap; font-variant-numeric: tabular-nums;}
.hi-face {flex: none; width: 32px; height: 32px; border-radius: 8px; display: grid; place-items: center; overflow: hidden; background: var(--c-panel); color: var(--c-muted); font-weight: 600;} .hi-face img {width: 100%; height: 100%; margin: 0; border-radius: 0; object-fit: contain;}
.hi-pills + p {margin-top: .65rem !important;} .hi-pills {display: flex; gap: .5rem; overflow-x: auto; scrollbar-width: none; padding: 2px; margin: -2px;} .hi-pills::-webkit-scrollbar {display: none;}
.hi-pill {flex: none; font: inherit; font-size: var(--text); font-weight: 500; line-height: 1.4; min-height: 36px; padding: .3rem .85rem; border: 1px solid var(--c-line); border-radius: 20px; background: var(--c-surface); color: var(--c-muted); cursor: pointer; white-space: nowrap;} .hi-pill:hover {border-color: var(--c-edge); color: var(--c-ink);} .hi-pill[aria-pressed=true] {border-color: var(--c-accent); background: var(--c-panel); color: var(--c-ink); font-weight: 600;}
#history details summary {cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; min-height: 44px; font-weight: 600; font-size: var(--block-title);} #history details summary::-webkit-details-marker {display: none;} #history details summary .icon {color: var(--c-muted); transition: transform .15s;} #history details[open] summary .icon {transform: rotate(180deg);}
.hi-holds {margin: .4rem 0 0; display: grid; grid-template-columns: 18rem minmax(0, 1fr);} .hi-holds > * {margin: 0; padding: .6rem 0; border-top: 1px solid var(--c-line); line-height: 1.5; font-size: var(--text);} .hi-holds dt {font-weight: 600; padding-right: 1rem;} .hi-end {margin: 1rem 0 0; color: var(--c-muted); font-size: var(--text); line-height: 1.55; max-width: 60em;} .hi-source {margin: .9rem 0 0; color: var(--c-muted); font-size: var(--small); line-height: 1.5;}
.hi-wait {min-height: 24rem; display: grid; place-items: center; color: var(--c-muted);}`;

// ---------------------------------------------------------------- small helpers

const make = (tag, about = {}, ...inside) => { const { aria, data, ...rest } = about, one = Object.assign(document.createElement(tag), rest); for (const [name, value] of Object.entries(aria ?? {})) one.setAttribute(name === "role" ? name : `aria-${name}`, value); Object.assign(one.dataset, data); one.append(...inside.filter((it) => it !== null && it !== undefined)); return one; };
const drawn = (tag, about = {}, ...inside) => { const one = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [name, value] of Object.entries(about)) one.setAttribute(name, value); one.append(...inside); return one; };
const icon = (name) => make("span", { className: "icon", textContent: name, aria: { hidden: "true" } });
const block = (...inside) => make("section", { className: "st-key-block_history" }, ...inside);
const day = (text) => new Date(`${text}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const many = (count, one, more = `${one}s`) => `${count.toLocaleString("en-US")} ${count === 1 ? one : more}`;
const flat = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[.,'’]/g, "").replace(/[^a-z0-9&]+/g, " ").trim();
const [NAME, TICKERS, WAS, ENDED, FROM, TO] = [1, 2, 3, 4, 5, 6]; // places in a row of the list

/** "US dollars", "euros" or "Japanese yen", as the browser knows them. */
function wordsOf(money) {
    try { return new Intl.NumberFormat("en-US", { style: "currency", currency: money, currencyDisplay: "name", maximumFractionDigits: 0 }).format(2).replace(/^2\s/, ""); } catch { return money; }
}
const signOf = (money) => { try { return new Intl.NumberFormat("en-US", { style: "currency", currency: money, maximumFractionDigits: 0 }).format(0).replace("0", ""); } catch { return `${money} `; } };

/** $122.1B, or €4.31 for a share. */
function short(value, unit, money) {
    if (value === null || value === undefined) return "not stated";
    const size = Math.abs(value), less = value < 0 ? "−" : "", sign = unit === "count" ? "" : signOf(money);
    if (unit === "each") return `${less}${sign}${size.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const [by, letter] = [[1e12, "T"], [1e9, "B"], [1e6, "M"], [1e3, "K"]].find(([least]) => size >= least * .9995) ?? [1, ""], part = size / by;
    return `${less}${sign}${part.toLocaleString("en-US", { minimumFractionDigits: letter && part < 99.95 ? 1 : 0, maximumFractionDigits: letter && part < 99.95 ? 1 : 0 })}${letter}`;
}

/** As in the companies' own reports: millions, and below zero in parentheses. */
function written(line, value, small) {
    if (value === null || value === undefined) return "–";
    const size = Math.abs(inMillions(line, value)), digits = line.u === "each" ? 2 : line.u === "count" && size < 1000 || small ? 1 : 0, text = size.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
    return value < 0 && /[1-9]/.test(text) ? `(${text})` : text;
}

function say(text, link) {
    document.querySelectorAll(".toast").forEach((old) => old.remove());
    const box = make("div", { className: "toast", aria: { role: "status" } }, make("span", { textContent: text }), link ?? null);
    document.body.append(box);
    setTimeout(() => box.remove(), 9000);
}

async function ask(path) {
    const answer = await fetch(`${root}/admin/history/${path}`).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); } // by way of Google and back here
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok || !found) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}

function face(name, ticker) {
    const one = make("span", { className: "hi-face", aria: { hidden: "true" } }), letter = name.replace(/^the /i, "")[0];
    if (!ticker) one.textContent = letter;
    else one.append(make("img", { alt: "", loading: "lazy", src: `${root}/logos/${ticker.replace(/[^A-Za-z0-9.-]/g, "_")}.webp`, onerror: () => { one.textContent = letter; } }));
    return one;
}

// ---------------------------------------------------------------- the search

let list = [], made = "";

/** The rows that fit best, the largest companies first among equals. */
export function search(rows, text, most = 8) {
    const asked = flat(text), found = [];
    if (!asked) return [];
    for (const [at, row] of rows.entries()) {
        const name = flat(row[NAME]), tickers = row[TICKERS].map((one) => one.toLowerCase()), typed = text.trim().toLowerCase();
        let rank = tickers.includes(typed) ? 0 : name === asked ? 1 : name.startsWith(asked) ? 2 : tickers.some((one) => one.startsWith(typed)) ? 3 : ` ${name}`.includes(` ${asked}`) ? 4 : 9, was = "";
        if (rank > 2) for (const old of row[WAS]) { const fits = flat(old); if (fits.startsWith(asked) && rank > 2) { rank = fits === asked ? 1.5 : 2.5; was = old; } else if (` ${fits}`.includes(` ${asked}`) && rank > 5) { rank = 5; was = old; } }
        if (rank < 9) found.push([rank, at, row, was]);
    }
    return found.sort((one, other) => one[0] - other[0] || one[1] - other[1]).slice(0, most).map(([, , row, was]) => ({ row, was }));
}

function finder() {
    const results = make("ul", { className: "hi-found", id: "hi-found", hidden: true, aria: { role: "listbox", label: "Companies" } });
    const input = make("input", { type: "search", placeholder: innerWidth <= 640 ? "Company or ticker" : "Company, ticker or former name", autocomplete: "off", spellcheck: false, aria: { role: "combobox", label: "Company, ticker or former name", expanded: "false", controls: "hi-found", autocomplete: "list" } });
    let rows = [], on = 0;
    const shut = () => { results.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
    const mark = (at) => { on = at; [...results.children].forEach((one, n) => one.setAttribute("aria-selected", n === at)); if (rows.length) { input.setAttribute("aria-activedescendant", `hi-${at}`); results.children[at].scrollIntoView({ block: "nearest" }); } };
    const pick = (at) => { if (!rows[at]) return; shut(); input.value = ""; input.blur(); open(rows[at].row[0], true); };
    const show = () => {
        rows = input.value.trim() ? search(list, input.value) : KNOWN.map((number) => ({ row: list.find((one) => one[0] === number), was: "" })).filter(({ row }) => row);
        if (!rows.length && !input.value.trim()) return shut();
        results.replaceChildren(...rows.map(({ row, was }, at) => make("li", { id: `hi-${at}`, aria: { role: "option", selected: "false" }, onclick: () => pick(at), onmousemove: () => on !== at && mark(at) }, face(row[NAME], row[TICKERS][0]),
            make("span", {}, make("b", { textContent: row[NAME] }), make("small", { textContent: [row[TICKERS].join(", ") || "No longer on BullArrow's list", was && `was ${was}`].filter(Boolean).join(", ") })), make("em", { textContent: row[FROM] === row[TO] ? row[TO] : `${row[FROM]} to ${row[TO]}` }))));
        if (!rows.length) results.append(make("li", { className: "none", textContent: "No company fits. Try its ticker or a former name." }));
        results.hidden = false; input.setAttribute("aria-expanded", "true"); mark(0);
    };
    input.addEventListener("input", show); input.addEventListener("focus", show);
    input.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); if (rows.length && !results.hidden) mark((on + (event.key === "ArrowDown" ? 1 : rows.length - 1)) % rows.length); }
        else if (event.key === "Enter") { event.preventDefault(); if (!results.hidden) pick(on); } else if (event.key === "Escape") shut();
    });
    const box = make("div", { className: "hi-find" }, icon("search"), input, results);
    document.addEventListener("pointerdown", (event) => { if (!box.contains(event.target)) shut(); });
    return box;
}

// ---------------------------------------------------------------- one company

const lineOf = (table, figure) => { for (const groups of Object.values(table?.s ?? {})) for (const [, lines] of groups) for (const line of lines) if (line.f === figure) return line; return null; };
const yearOf = (company, at) => company.n.heads[at].slice(-4);

/** The links to its messages about a business that it bought or sold, from the end of the earliest year to the day of the report that changed the year. */
function dealsBefore(company, at, until) {
    const from = company.n.ends[at], there = (company.deals ?? []).filter(([when]) => when > from && when < until), links = there.slice(-3).map(([when, report]) => make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: day(when) }));
    return links.flatMap((link, place) => (place ? [place === links.length - 1 ? " and " : ", ", link] : [link]));
}

/** Why a year's profit leapt or fell by half although the business did not, from the lines between the two. Nothing where they don't say. */
export function swing(company, at) {
    const of = (figure, place) => lineOf(company.n, figure)?.v[place] ?? null, net = [of("netIncome", at - 1), of("netIncome", at)], days = (Date.parse(company.n.ends[at]) - Date.parse(company.n.ends[at - 1])) / 864e5;
    if (at < 1 || !(days > 340 && days < 390) || net.includes(null) || net[0] <= 0 || Math.abs(net[1] / net[0] - 1) < .5) return "";
    const write = (value) => short(Math.abs(value), "", company.money), moved = net[1] - net[0], grew = (figure) => { const [then, now] = [of(figure, at - 1), of(figure, at)]; return then > 0 && now > 0 && Math.abs(now / then - 1) < .25 ? now / then - 1 : null; }, by = (part) => (Math.abs(part) < .005 ? "stayed about the same" : `${part * moved > 0 ? "only " : ""}${part > 0 ? "rose" : "fell"} ${Math.round(Math.abs(part) * 100)}%`);
    const pretax = grew("pretax"), tax = [of("tax", at - 1), of("tax", at)], run = grew("operatingIncome");
    if (pretax !== null && pretax * moved < 0 && !tax.includes(null) && (tax[1] - tax[0]) * moved > 0) return `Its income before taxes ${by(pretax)}. Profit ${moved > 0 ? "rose" : "fell"} only because of taxes: ${tax[1] > 0 ? "a gain of " : ""}${write(tax[1])}, after ${tax[0] > 0 ? "a gain of " : ""}${write(tax[0])} the year before.`;
    if (pretax !== null) return !tax.includes(null) && (tax[1] - tax[0]) / moved > .5 ? `Its income before taxes ${by(pretax)}. ${tax[1] > 0 ? `${moved > 0 ? "A" : "A smaller"} tax gain of ${write(tax[1])}` : `Taxes of ${write(tax[1])}, after ${tax[0] > 0 ? "a tax gain" : write(tax[0])} the year before,`} made most of the ${moved > 0 ? "rise" : "fall"}.` : `Its income before taxes ${by(pretax)}. The rest came after it, such as from a business that it sold.`;
    return run === null ? "" : `Its operating income ${by(run)}. The rest came from outside the business, such as interest, investments, taxes or a sale.`;
}

/** The place of the first year that counts the same businesses as today, going by sales that later reports cut by more than a tenth. As comparable_from() in filed_history.py. */
export function sameFrom(values, firsts) {
    const cut = values.map((now, at) => now !== null && firsts[at] !== null && firsts[at] - now > .1 * Math.abs(firsts[at])), last = cut.lastIndexOf(true);
    return last < 0 ? 0 : cut[last - 1] ? last - 1 : last; // a report gives the past only for the two years before its own
}

const state = { figure: "story", tab: "key", table: "n", first: false, view: "amount" }; // what the two tabs show, kept from one company to the next

function pills(choices, now, press, label) {
    const row = make("div", { className: "hi-pills", aria: { role: "group", label } });
    row.append(...choices.map(([key, name]) => make("button", { type: "button", className: "hi-pill", textContent: name, aria: { pressed: String(key === now) }, onclick: ({ currentTarget }) => { for (const one of row.children) one.setAttribute("aria-pressed", one === currentTarget); press(key); } })));
    return row;
}

/** The dated events that go with the turns of a company's chart: [{at: place of the year or null, when, what, why, report}]. Each comes from a filing.
 *  named: {report: ["sold", "split off" or "bought", name]} from fetch_sold.py. Where nothing is known, nothing is said. */
export function events(company, named = {}, most = 5) {
    const { ends, last } = company.n, count = ends.length - last, sales = lineOf(company.n, "sales"), write = (value) => short(value, "", company.money), out = [], yearFor = (when) => { const at = ends.slice(0, count).findIndex((end) => end >= when); return at < 0 ? null : at; };
    const year = (at) => yearOf(company, at), grew = (at) => (sales && at > 0 && sales.v[at - 1] > 0 && sales.v[at] > 0 && !isApart(sales, at, at - 1, company.changes) ? sales.v[at] / sales.v[at - 1] - 1 : null);
    const cuts = company.changes.filter(([name, at, first, now, when]) => name === "Revenue" && when && first > 0 && now > 0 && now / first < .9 && at < count).sort((one, other) => other[1] - one[1]), seen = new Set(), told = new Set();
    for (const [, at, first, now, when, report] of cuts) {
        if (seen.has(report)) continue;
        seen.add(report);
        const left = (from, until) => (company.deals ?? []).filter(([day_, one], place, all) => day_ >= from && day_ < until && named[one] && named[one][0] !== "bought" && !told.has(one) && all.findIndex(([, other]) => named[other]?.[1] === named[one][1]) === place), soon = new Date(Date.parse(when) + 180 * 864e5).toISOString().slice(0, 10), before = left(ends[at], when), who = before.length ? before : left(when, soon) /* a report leaves out what is about to be sold too */, size = 1 - now / first, less = `${year(at)} sales: ${write(first)} as first reported, ${write(now)} without what was sold or split off.`;
        who.forEach(([, one]) => told.add(one));
        if (who.length) who.forEach(([day_, one], place) => { const [how, name] = named[one], isLast = place === who.length - 1; out.push({ at: yearFor(day_), when: day_, what: `${how === "sold" ? "Sold" : "Split off"} ${name}`, why: isLast ? less : "", report: one, weight: isLast ? 3 + size : 1 + size / 2 }); }); // which of them took how much isn't said
        else if (size > .1) out.push({ at, when, what: `${write(first - now)} left its ${year(at)} sales`, why: `First reported as ${write(first)}, now ${write(now)}. That happens when a business is sold or split off.`, report, weight: 1 + size, isReport: true });
    }
    for (const [when, report] of company.deals ?? []) {
        if (!named[report] || told.has(report) || when <= ends[0]) continue;
        const [how, name] = named[report], at = yearFor(when), next = at === null ? null : [at, at + 1].map((one) => (one < count ? grew(one) : null)), most_ = next && Math.max(...next.map((one) => one ?? 0)), when_ = next?.indexOf(most_);
        if (out.some((one) => one.what.endsWith(` ${name}`))) continue;
        out.push({ at, when, what: `${{ bought: "Bought", sold: "Sold", "split off": "Split off" }[how]} ${name}`, why: how === "bought" && most_ > .1 ? `Sales rose ${Math.round(most_ * 100)}% in ${year(at + when_)}.` : "", report, weight: how === "bought" ? Math.min(most_ ?? 0, 1) : .3 });
    }
    for (let at = 1; at < count; at += 1) {
        const why = swing(company, at), net = lineOf(company.n, "netIncome")?.v;
        if (why.includes("made most of") || why.includes("only because of taxes") && at < count - 1 /* the newest year says so beside the chart */) out.push({ at, when: ends[at], what: `Profit ${net[at] > net[at - 1] ? "leapt" : net[at] < 0 ? "turned into a loss" : "fell"}: ${write(net[at - 1])} to ${write(net[at])}`, why, on: "netIncome", report: company.n.reports[at], weight: .2 + Math.min(Math.abs(net[at] / net[at - 1] - 1), 3) / 5, isReport: true });
    }
    for (const one of out) if (one.why.startsWith("Sales rose") && out.find((other) => other.why === one.why && other.weight >= one.weight) !== one) one.why = ""; // said once is enough
    return out.sort((one, other) => other.weight - one.weight).slice(0, most).sort((one, other) => (one.at ?? count) - (other.at ?? count) || one.when.localeCompare(other.when)); // as the numbers stand on the chart
}

/** "+12%" against a year ago, or words where a percentage would mean nothing. [words, look] */
export function against(now, ago) {
    if (now === null || ago === null || now === undefined || ago === undefined) return ["", ""];
    if (now > 0 && ago > 0) { const part = now / ago - 1; return Math.abs(part) > 9.99 ? [`${Math.round(now / ago)} times`, "rose"] : [`${part < 0 ? "−" : "+"}${Math.abs(part * 100).toFixed(Math.abs(part) < .1 ? 1 : 0)}%`, part < 0 ? "fell" : "rose"]; }
    return now < 0 && ago >= 0 ? ["now a loss", "fell"] : now >= 0 && ago < 0 ? ["after a loss", "rose"] : [now < ago ? "loss grew" : "loss shrank", now < ago ? "fell" : "rose"];
}

/** {name: "Quarter to Nov 2026", sales: ["−11%", "fell"], profit: …} against the same quarter a year before, or null. */
export function newestQuarter(company) {
    const table = company.q, at = (table?.ends.length ?? 0) - 1, ago = at < 1 ? -1 : table.ends.findIndex((end) => { const days = (Date.parse(table.ends[at]) - Date.parse(end)) / 864e5; return days > 340 && days < 390; });
    if (ago < 0) return null;
    const [sales, profit] = ["sales", "netIncome"].map((figure) => { const line = lineOf(table, figure); return line ? against(line.v[at], line.v[ago]) : ["", ""]; });
    return sales[0] || profit[0] ? { name: `Quarter to ${table.heads[at]}`, sales, profit } : null;
}

/** "Costco Wholesale" for Costco Wholesale Corp. */
const known = ({ name }) => [1, 2].reduce((short_) => short_.replace(/,?\s+(inc|corp|corporation|co|company|ltd|plc|group|\([^)]*\))\.?$/i, ""), name);

/** The chart in one sentence: from when to when, and by how much. */
export function headline(company) {
    const line = lineOf(company.n, "sales"), count = company.n.heads.length - company.n.last, values = line?.v.slice(0, count) ?? [], same = line ? sameFrom(values, values.map((_, at) => firstOf(line, at))) : 0, there = [...values.keys()].filter((at) => at >= same && values[at] > 0), who = known(company);
    if (there.length < 2) return "Year by Year";
    const [from, to] = [there[0], there.at(-1)], times = values[to] / values[from], write = (value) => short(value, "", company.money);
    const whose = `${who}${who.endsWith("s") ? "'" : "'s"}`;
    let run = 0;
    for (let at = to; at > from && values[at] > values[at - 1] && values[at - 1] > 0; at -= 1) run += 1;
    const net = lineOf(company.n, "netIncome")?.v, went = net?.[to - 1] > 0 && net[to] !== null ? net[to] / net[to - 1] - 1 : 0, but = values[to] > values[to - 1] && went < -.1 ? net[to] < 0 ? `, but it lost money in ${yearOf(company, to)}` : `, but profit fell ${Math.round(-went * 100)}% in ${yearOf(company, to)}${swing(company, to).includes("only because of taxes") ? " because of taxes" : ""}` : "";
    if (times >= 3) return `${who} sold ${times < 10 ? times.toFixed(1).replace(".0", "") : Math.round(times).toLocaleString("en-US")} times as much in ${yearOf(company, to)} as in ${yearOf(company, from)}${but}`;
    if (run >= 5) return `${whose} sales ${company.ended ? "" : "have "}${company.ended ? "rose" : "risen"} ${run} years in a row${but || `, to ${write(values[to])}`}`;
    return `${whose} sales ${company.ended ? "were" : "are"} ${Math.abs(times - 1) < .03 ? "about the same as" : `${times > 1 ? "up" : "down"} ${Math.round(Math.abs(times - 1) * 100)}% since`} in ${yearOf(company, from)}${but || `, at ${write(values[to])}`}`.replace("% since in ", "% since ");
}

/** Growth, margins and returns of every period, now and as first reported, as [[title, lines]]. The Excel file has the same as formulas. */
export function keyFigures(table, quarters, changes = null) {
    const count = table.heads.length, last = table.last ? count - 1 : count, at = (figure, first) => { const line = lineOf(table, figure); return line ? line.v.map((now, place) => (first ? firstOf(line, place) : now)) : Array(count).fill(null); };
    const before = table.ends.map((end, place) => (place >= last ? -1 : table.ends.findIndex((other, there) => { const days = (Date.parse(end) - Date.parse(other)) / 864e5; return there < last && days > 340 && days < 390; })));
    // The last twelve months against the four quarters that ended a year before them.
    const ago = table.last && quarters ? quarters.ends.findIndex((end) => { const days = (Date.parse(table.ends[last]) - Date.parse(end)) / 864e5; return days > 340 && days < 390; }) : -1;
    const isYear = ago > 2 && (Date.parse(quarters.ends[ago]) - Date.parse(quarters.ends[ago - 3])) / 864e5 < 290;
    const yearAgo = (figure, first) => { const line = isYear ? lineOf(quarters, figure) : null, four = line ? [0, 1, 2, 3].map((back) => (first ? firstOf(line, ago - back) : line.v[ago - back])) : [null]; return four.includes(null) ? null : four.reduce((sum, one) => sum + one, 0); };
    const before_ = (figure, first, place) => (place === last ? yearAgo(figure, first) : before[place] < 0 ? null : at(figure, first)[before[place]]), isBroken = (figure, first, place) => !first && figure === "sales" && lineOf(table, "sales") && place !== last && before[place] >= 0 && isApart(lineOf(table, "sales"), place, before[place], changes);
    const grew = (figure, first) => at(figure, first).map((now, place) => { const then = before_(figure, first, place); return !isBroken(figure, first, place) && then > 0 && now > 0 && now / then <= 11 ? now / then - 1 : null; });
    const why = (figure, first) => at(figure, first).map((now, place) => { const then = before_(figure, first, place); return isBroken(figure, first, place) ? "restated" : now === null || then === null ? "" : then <= 0 || now <= 0 ? "loss" : now / then > 11 ? "over 1,000%" : ""; }); // in place of a growth that would mean nothing
    const over = (one, two) => one.map((value, place) => (value !== null && two[place] !== null && two[place] > 0 ? value / two[place] : null));
    const cut = lineOf(table, "sales"), clean = (values, first) => (first || !cut ? values : values.map((value, place) => (isCut(cut, place) ? null : value))); // profit and cash still have the business that sales lost
    const all = (first) => {
        const sales = at("sales", first), profit = at("netIncome", first), cash = at("operatingCash", first), spent = at("capitalSpending", first), equity = at("equity", first), cost = at("costOfSales", first);
        const free = cash.map((value, place) => (value === null || spent[place] === null ? null : value - Math.abs(spent[place]))), whole = table.quarterly ? null : over(profit, equity);
        return [["sales", grew("sales", first)], ["netIncome", grew("netIncome", first)], ["eps", grew("eps", first)], ["gross", over(sales.map((value, place) => (value === null || cost[place] === null ? null : value - Math.abs(cost[place]))), sales)], ["operating", over(at("operatingIncome", first), sales)], ["net", clean(over(profit, sales), first)], ["free", clean(over(free, sales), first)], ["equity", whole], ["debt", over(at("debt", first), equity)]];
    };
    const names = { sales: ["Revenue Growth", "against the year before"], netIncome: ["Net Income Growth", "against the year before"], eps: ["EPS Growth", "against the year before"], gross: ["Gross Margin", "left after making what it sold"], operating: ["Operating Margin", "left after running the business"], net: ["Net Margin", "left after all costs"], free: ["Free Cash Flow Margin", "cash left after investments"], equity: ["Return on Equity", "profit on the owners' money"], debt: ["Debt to Equity", "debt against the owners' money"] };
    const now = all(false), then = new Map(all(true)), lines = Object.fromEntries(now.filter(([, values]) => values?.some((value) => value !== null)).map(([key, values]) => {
        const first = then.get(key), o = {};
        values.forEach((value, place) => { if ((value === null) !== (first[place] === null) || value !== null && Math.abs(value - first[place]) >= .001) o[place] = first[place]; });
        return [key, { l: names[key][0], p: names[key][1], u: key === "debt" ? "times" : "part", v: values, o, ...(["sales", "netIncome", "eps"].includes(key) && { why: why(key, false), whyFirst: why(key, true) }), ...(["net", "free"].includes(key) && cut && { why: values.map((_, place) => (isCut(cut, place) ? "mixed" : "")) }) }];
    }));
    for (const line of Object.values(lines)) line.p = line.why?.includes("loss") ? "“loss”: this year or the year before" : line.why?.slice(-10).includes("mixed") ? "“mixed”: still with the business that revenue lost" : line.p;
    const stated = (figure, name, words) => { const line = lineOf(table, figure); return line ? { ...line, l: name, p: words, s: true } : null; };
    return [["Growth", [stated("sales", "Revenue"), lines.sales, stated("netIncome", "Net Income"), lines.netIncome, stated("eps", "Diluted EPS"), lines.eps]], ["Margins", [lines.gross, lines.operating, lines.net, lines.free]], ["Returns and Debt", [lines.equity, lines.debt]]].map(([title, rows]) => [title, rows.filter(Boolean)]).filter(([, rows]) => rows.length);
}

/** What is usually worked out from the three statements, now and as first reported, as [[title, lines]]. */
export function ratios(table) {
    const count = table.heads.length, year = !table.quarterly, days = year ? 365 : 91, all = Object.values(table.s).flat().flatMap(([, lines]) => lines), named = (name) => all.find((line) => line.l === name), sales = lineOf(table, "sales");
    const lines = { sales, net: lineOf(table, "netIncome"), income: lineOf(table, "operatingIncome"), cash: lineOf(table, "operatingCash"), spent: lineOf(table, "capitalSpending"), assets: lineOf(table, "assets"), equity: lineOf(table, "equity"), debt: lineOf(table, "debt"), money: lineOf(table, "cash"), safe: lineOf(table, "shortInvestments"), interest: lineOf(table, "interest"), soon: lineOf(table, "currentAssets"), due: lineOf(table, "currentLiabilities"), goods: lineOf(table, "inventory"), owed: lineOf(table, "receivables"), cost: lineOf(table, "costOfSales"), gross: named("Gross Profit"), ebitda: named("EBITDA") };
    const over = (one, two) => (one === null || two === null || two <= 0 ? null : one / two), size = (value) => (value === null ? null : Math.abs(value)), less = (one, two) => (one === null || two === null ? null : one - two), times = (one, by) => (one === null ? null : one * by);
    /** isMixed: of two businesses where a later report took a part out of the sales only. */
    const make_ = (l, p, u, work, isMixed = false) => {
        const at = (place, first) => { const of = (name) => (lines[name] ? (first ? firstOf(lines[name], place) : lines[name].v[place]) ?? null : null), value = work(of); return value === null || !Number.isFinite(value) ? null : value; }, mixed = (place) => isMixed && Boolean(sales) && isCut(sales, place), v = [...Array(count).keys()].map((place) => (mixed(place) ? null : at(place, false))), o = {};
        v.forEach((value, place) => { const first = at(place, true); if ((value === null) !== (first === null) || value !== null && Math.abs(value - first) >= .001) o[place] = first; });
        return { l, p, u, v, o, ...(isMixed && { why: v.map((_, place) => (mixed(place) ? "mixed" : "")) }) };
    };
    return [["Profitability", [make_("Gross Margin", "gross profit from $1 of sales", "part", (of) => over(of("gross"), of("sales"))), make_("Operating Margin", "operating income from $1 of sales", "part", (of) => over(of("income"), of("sales"))), make_("EBITDA Margin", "before interest, tax and wear", "part", (of) => over(of("ebitda"), of("sales")), true), make_("Net Margin", "profit from $1 of sales", "part", (of) => over(of("net"), of("sales")), true)]],
        ["Returns", year ? [make_("Return on Equity", "profit on the owners’ money", "part", (of) => over(of("net"), of("equity"))), make_("Return on Assets", "profit on all it owns", "part", (of) => over(of("net"), of("assets")))] : []],
        ["Cash", [make_("Free Cash Flow Margin", "cash left from $1 of sales", "part", (of) => over(less(of("cash"), size(of("spent"))), of("sales")), true), make_("Capital Expenditures to Sales", "spent on buildings and equipment", "part", (of) => over(size(of("spent")), of("sales")), true), make_("Operating Cash to Net Income", "cash behind each $1 of profit", "times", (of) => over(of("cash"), of("net")))]],
        ["Debt", [make_("Debt to Equity", "debt beside the owners’ money", "times", (of) => over(of("debt"), of("equity"))), ...(year ? [make_("Net Debt to EBITDA", "years of EBITDA to pay it back", "times", (of) => { const found = of("debt") === null || of("money") === null ? null : over(of("debt") - of("money") - (of("safe") ?? 0), of("ebitda")); return found !== null && Math.abs(found) < 30 ? found : null; }, true)] : []), make_("Interest Cover", "operating income for each $1 of interest", "times", (of) => over(of("income"), size(of("interest")))), make_("Current Ratio", "short-term assets for each $1 due soon", "times", (of) => over(of("soon"), of("due")))]],
        ["Efficiency", [...(year ? [make_("Asset Turnover", "sales from each $1 it owns", "times", (of) => over(of("sales"), of("assets")))] : []), make_("Days of Inventory", "how long goods lie there", "days", (of) => times(over(of("goods"), size(of("cost"))), days), true), make_("Days to Get Paid", "until customers pay", "days", (of) => times(over(of("owed"), of("sales")), days), true)]]]
        .map(([title, rows]) => [title, rows.filter((line) => line.v.filter((value) => value !== null).length > 2)]).filter(([, rows]) => rows.length);
}

const shown = (line, value, small) => (value === null || value === undefined ? "–" : line.u === "part" ? `${(value * 100).toFixed(1).replace("-", "−")}%` : line.u === "times" ? `${value.toFixed(2).replace("-", "−")}x` : line.u === "days" ? Math.round(value).toLocaleString("en-US") : written(line, value, small));
/** The rows of a statement as [[title, lines]], for the screen and for Google Sheets. */
const linesOf = (table, tab, quarters, changes) => (tab === "key" ? table.key ??= keyFigures(table, quarters, table.quarterly ? null : changes) : tab === "ratios" ? table.ratios ??= ratios(table) : table.s[tab] ?? []);

// ---------------------------------------------------------------- taking it along

const notesOf = (company) => [
    company.joined?.length ? "This company got a new number at the SEC. The years before come from its earlier number, found by equal figures in both." : "",
    company.ifrs ? "It reports under international rules (IFRS), so its lines can mean something slightly different from those of a US company." : "", company.ended ? `It no longer reports to the SEC. Its last report is of ${day(company.lastReport ?? company.n.filed.at(-1))}.` : ""].filter(Boolean);

async function excel(company, button) {
    button.disabled = true;
    try {
        const file = await workbook(company, notesOf(company), made), link = make("a", { href: URL.createObjectURL(file), download: `${(company.tickers[0] ?? company.name).replace(/[^\w.-]+/g, " ").trim()} Financials.xlsx` });
        link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        say("Saved. The same file opens in Google Sheets: File, then Import.");
    } catch { say("The file couldn't be made in this browser. Update it, or try another one."); }
    button.disabled = false;
}

/** The open table for the clipboard: every row, exact figures in millions, as a table and as plain text. */
export function copied(company, { tab, table: which, first }) {
    const rows = [];
    if (tab === "changed") {
        rows.push([`${nameOf(company)}: What Changed, in ${company.words}`], ["Year", "Figure", "First Reported", "Now", "Changed By the Report Of"]);
        for (const [name, at, one, now, when] of company.changes) rows.push([company.n.heads[at], name, one, now, when ?? ""]);
    } else {
        const table = company[which];
        rows.push([`${nameOf(company)}: ${TABS[tab]}, ${first ? "as first reported" : "as it stands now"}, in millions of ${company.words}, except per share`], ["", ...headsOf(table, tab)], ["Filed with the SEC", ...table.filed.map((one) => one ?? "")]);
        for (const [title, lines] of linesOf(table, tab, company.q, company.changes)) { rows.push([title]); for (const line of lines) rows.push([line.l, ...line.v.map((now, at) => (["part", "times", "days"].includes(line.u) ? first ? firstOf(line, at) : now : inMillions(line, first ? firstOf(line, at) : now)) ?? "")]); }
    }
    return [...rows, ["Source: reports to the SEC, by way of BullArrow"]];
}

async function sheets(company) {
    const rows = copied(company, state), table = make("table", {}, ...rows.map((row) => make("tr", {}, ...row.map((cell) => make("td", { textContent: String(cell) }))))), text = rows.map((row) => row.join("\t")).join("\n");
    try {
        await navigator.clipboard.write([new ClipboardItem({ "text/plain": new Blob([text], { type: "text/plain" }), "text/html": new Blob([table.outerHTML], { type: "text/html" }) })]);
        say("Copied. Paste it into a sheet.", make("a", { className: "button", href: "https://sheets.new", target: "_blank", rel: "noopener", textContent: "Open a New Google Sheet" }));
    } catch { say("Your browser didn't allow copying. Download the Excel file instead: Google Sheets opens it too."); }
}

// ---------------------------------------------------------------- the three tabs

const place = page && make("div", { style: "display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem;" }), WAYS = [["one", "One Company"], ["statements", "Statements"], ["find", "Find Companies"]];
const tools = { make, drawn, icon, block, face, short, day, many, pills, ask, go: (address) => go(address), lineOf, yearOf, firstOf, isApart, isCut, sameFrom, events, headline, swing, newestQuarter, against, reportLink, signOf, shown, written, linesOf, headsOf, dealsBefore, excel, sheets, known, notesOf, state, tabs: TABS, base };
let latest = 0, kept = null;

/** The numbers of the companies that were opened last, the newest first. */
const recent = () => { try { const all = JSON.parse(localStorage.getItem("offherd:financials")); return Array.isArray(all) ? all.filter((number) => list.some((one) => one[0] === number)) : []; } catch { return []; } };
const addressOf = (number, tab) => `?company=${list.find((one) => one[0] === number)?.[TICKERS][0] ?? number}${tab === "statements" ? "&tab=statements" : ""}`;

/** The search, with the last companies beside it. They keep their places while one of them is open. */
function companies(number) {
    const before = recent(), all = [...before, ...KNOWN.filter((one) => !before.includes(one))].filter((one) => list.some((row) => row[0] === one)).slice(0, FEW), there = all.includes(number) ? all : [number, ...all].slice(0, FEW), chips = page.querySelector(".hi-last"), same = [...chips.children].map((one) => Number(one.dataset.id));
    try { localStorage.setItem("offherd:financials", JSON.stringify([number, ...before.filter((one) => one !== number)].slice(0, FEW))); } catch { /* a browser that saves nothing */ }
    if (!same.includes(number)) chips.replaceChildren(...there.toSorted((one, other) => (other === number) - (one === number)).map((one) => { const row = list.find((it) => it[0] === one), name = /^\d{6}/.test(row[NAME]) ? row[WAS].find((old) => !/^\d{6}/.test(old)) ?? row[NAME] : row[NAME]; return make("button", { type: "button", data: { id: one }, onclick: () => go(addressOf(one, new URLSearchParams(location.search).get("tab"))) }, face(name, row[TICKERS][0]), make("span", {}, make("b", { textContent: known({ name }) }), make("small", { textContent: row[ENDED] ? "Gone" : row[TICKERS][0] ?? "" }))); }));
    for (const one of chips.children) one.setAttribute("aria-pressed", String(Number(one.dataset.id) === number));
    if (!same.includes(number)) chips.scrollLeft = 0;
}

/** Everything about a company, ready for the tabs. The last one is kept, so that going from tab to tab asks for nothing. */
async function read(number) {
    if (kept?.id === number) return kept;
    const [company, notes] = await Promise.all([ask(`company?id=${number}`), ask(`notes?id=${number}`).catch(() => null)]); // the page stands without the notes
    company.named = company.deals?.length ? await ask(`sold?of=${[...new Set(company.deals.map(([, report]) => report.split("/")[0]))]}`).catch(() => ({})) : {}; // without them the chart links to the messages
    withoutUnread(company.n); withoutUnread(company.q);
    if (company.q) {
        company.q.quarterly = true;
        const eps = lineOf(company.q, "eps"); // that of a fourth quarter is the year's less three quarters', which is not what it earned for a share
        if (eps) { eps.v = eps.v.map((value, at) => (eps.c?.[at] === "1" ? null : value)); eps.o = Object.fromEntries(Object.entries(eps.o ?? {}).filter(([at]) => eps.v[at] !== null || eps.c?.[at] !== "1")); }
    }
    const own = company.was?.find((name) => !/^\d{6}/.test(name));
    if (/^\d{6}/.test(company.name) && own) { company.was = [company.name]; company.name = own; } // a shell left by a bankruptcy, such as 20230930-DK-Butterfly-1
    company.words = wordsOf(company.money);
    company.small = Math.max(...((lineOf(company.n, "sales") ?? lineOf(company.n, "assets"))?.v ?? [0]).map((value) => Math.abs(value ?? 0))) < 1e9;
    return (kept = Object.assign(company, { id: number, notes }));
}

/** Shows a company. isNew: it was chosen in a list or in the search, and the address doesn't name it yet. */
async function open(number, isNew = false) {
    const mine = ++latest;
    if (isNew) { const tab = new URLSearchParams(location.search).get("tab"); state.figure = "story"; history.pushState(null, "", addressOf(number, tab)); return route(); }
    const tab = new URLSearchParams(location.search).get("tab") === "statements" ? "statements" : "one";
    if (kept?.id !== number) { if (place.children.length) place.style.opacity = .5; else place.replaceChildren(block(make("div", { className: "hi-wait", textContent: "One moment…" }))); }
    try {
        const [company, { one, statements }] = await Promise.all([read(number), tab === "one" ? import("COMPANY_ONE") : import("COMPANY_STATEMENTS")]);
        if (mine !== latest) return;
        document.title = `${company.name}: Company Financials | BullArrow`;
        const seen = one ? one({ ...tools, made }, company, company.notes) : statements({ ...tools, made }, company);
        place.replaceChildren(...seen);
        if (statements) import("DATA_PAGE").then(({ moreOf }) => moreOf(number)).then((more) => { if (more && mine === latest) seen[0].after(more); }).catch(() => {}); // the rest stands without it
    } catch (error) {
        if (mine === latest) place.replaceChildren(block(make("div", { className: "hi-wait" }, make("div", {}, make("p", { textContent: error.message }), make("button", { type: "button", className: "button", textContent: "Try Again", onclick: () => open(number) })))));
    } finally { if (mine === latest) place.style.opacity = ""; }
}

/** The number of the company that the address names, or null. */
const asked = () => { const text = new URLSearchParams(location.search).get("company")?.trim().toUpperCase(); return text ? (list.find((row) => row[TICKERS].includes(text)) ?? list.find((row) => String(row[0]) === text))?.[0] ?? null : null; };
const go = (address) => { history.pushState(null, "", address || location.pathname); route(); if (page.getBoundingClientRect().top < 0) page.scrollIntoView(); };

/** What the address names: a company in one of its two tabs, how a program connects, or the lists of Find Companies. */
async function route() {
    const way = new URLSearchParams(location.search), view = way.get("view"), isConnect = view === "connect", number = asked() ?? (isConnect ? KNOWN[0] : null), isOne = number !== null && !isConnect, lead = document.querySelector("#history-lead"), now = isOne ? way.get("tab") === "statements" ? "statements" : "one" : "find";
    page.querySelector(".hi-top").hidden = page.querySelector(".hi-ways").hidden = isConnect; page.classList.toggle("hi-one", isOne); lead.hidden = isOne; page.querySelector(".hi-last").hidden = !isOne;
    for (const one of page.querySelectorAll(".hi-ways button")) one.setAttribute("aria-selected", String(one.dataset.tab === now));
    page.querySelector("h1").textContent = isConnect ? "Connect a Program" : "Company Financials"; lead.textContent = isConnect ? "Let an AI tool or your own program ask for these figures by itself." : lead.history;
    if (isOne) { companies(number); return open(number); }
    const mine = ++latest; place.style.opacity = "";
    if (isConnect) {
        const row = list.find((one) => one[0] === number), who = row[TICKERS][0] ?? String(number), { connect } = await import("DATA_PAGE"), isFrom = way.has("company");
        const seen = await connect(who, make("button", { type: "button", className: "da-back", textContent: `← ${isFrom ? `Back to ${row[NAME]}` : "Find Companies"}`, onclick: () => go(isFrom ? addressOf(number, "statements") : "") }));
        if (mine === latest) { document.title = "Connect a Program | BullArrow"; place.replaceChildren(seen); if (page.getBoundingClientRect().top < 0) page.scrollIntoView(); }
        return;
    }
    document.title = "Company Financials | BullArrow";
    const { start } = await import("HISTORY_START"), seen = start({ ...tools, open, list }, view);
    if (mine === latest) place.replaceChildren(...seen);
}

if (page) {
    document.head.append(make("style", { textContent: STYLE }));
    page.append(place);
    try {
        ({ companies: list, made } = await ask("list"));
        const ended = list.filter((row) => row[ENDED]).length, lead = document.querySelector("#history-lead"), count = (number) => number.toLocaleString("en-US");
        lead.history = innerWidth <= 640 ? `How ${count(list.length)} companies did, year by year.` : `See how any company did, year by year, and what it changed later. ${count(list.length)} companies${ended > 100 ? `, ${count(ended)} of them gone from the market` : ""}, from their own reports to the SEC.`;
        const to = (tab) => { const number = asked() ?? recent()[0] ?? KNOWN.find((one) => list.some((row) => row[0] === one)) ?? list[0][0]; go(tab === "find" ? "" : addressOf(number, tab)); };
        page.firstElementChild.classList.add("hi-bar");
        page.querySelector("h1").after(make("div", { className: "hi-ways", aria: { role: "tablist", label: "Company Financials" } }, ...WAYS.map(([tab, name]) => make("button", { type: "button", textContent: name, data: { tab }, aria: { role: "tab", selected: "false" }, onclick: () => to(tab) }))));
        place.before(make("div", { className: "hi-top" }, finder(), make("div", { className: "hi-last", aria: { role: "group", label: "Companies you opened last" } })));
        await route();
        window.addEventListener("popstate", route);
    } catch (error) { place.replaceChildren(block(make("div", { className: "hi-wait", textContent: error.message }))); }
}
