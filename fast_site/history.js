// The page Company Financial History: search a company, see what it reported in each year and quarter, then and now, and take all of it to Excel or
// Google Sheets. Only admins can open it so far, see history_files.js, which answers what this asks for. workbook.js makes the Excel file, and
// data_page.js has what else the filings say and the view Connect a Program.
//
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

import { SHEETS, firstOf, headsOf, inMillions, isApart, isCut, nameOf, reportLink, withoutUnread, workbook } from "WORKBOOK";

const { root, base } = window.offherdSite, page = document.querySelector("#history");
const EXAMPLE = 1800, GONE = [[1418091, "Twitter"], [719739, "Silicon Valley Bank"], [886158, "Bed Bath & Beyond"], [718877, "Activision Blizzard"]]; // numbers at the SEC
const FIGURES = [["sales", "Revenue"], ["netIncome", "Net Income"], ["eps", "EPS"], ["operatingCash", "Operating Cash", "Operating Cash Flow"], ["debt", "Debt", "Total Debt"], ["shares", "Shares"]]; // with the name in the list of changes, where it is another one
const TABS = { key: "Key Figures", changed: "What Changed", ...SHEETS }, BRIEF = { key: "Summary", income: "Income", balance: "Balance", changed: "Changes" }; // the second for phones
const GREY = "Grey years include businesses that it no longer has. At each dashed line some of them drop out. No yellow mark: not restated by more than 1%. “?”: we can't read that year's own report.";
const HOLDS = [["Key Figures", "Growth, margins, cash and returns by year, as formulas you can change, with two charts"], ["Income Statement, Balance Sheet, Cash Flow", "Every year as it stands today, each with a link to its report"], ["First Reported", "The same years as each year's own report gave them. Yellow marks what changed later"],
    ["What Changed", "Each yearly figure that a later report changed, with the date and the report"], ["Quarters, Quarters First Reported", "The same for every quarter"], ["All Data", "Everything in one long table with the date each figure was filed, for pivot tables and tests of the past"]];

const STYLE = `
#history {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; width: 100%;} #history > * {min-width: 0;} #history [hidden] {display: none !important;}
.hi-top {display: flex; gap: .8rem 1.6rem; align-items: center; flex-wrap: wrap;} .hi-find {position: relative; flex: 1 1 24rem; max-width: 34rem;} .hi-find input::-webkit-search-cancel-button {filter: grayscale(1);} .hi-find input {width: 100%; min-height: 48px; font: inherit; font-size: 1rem; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; padding: .5rem 1rem .5rem 2.9rem;} .hi-find input:focus {outline: 2px solid var(--c-accent); outline-offset: 1px;} .hi-find input::placeholder {color: var(--c-muted); opacity: 1;}
.hi-find > .icon {position: absolute; left: .9rem; top: 24px; transform: translateY(-50%); font-size: 1.35rem; color: var(--c-muted); pointer-events: none;}
.hi-found {position: absolute; z-index: 20; left: 0; right: 0; top: calc(100% + 6px); margin: 0; padding: 6px; list-style: none; background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; box-shadow: 0 8px 24px var(--c-shadow); max-height: 26rem; overflow: auto;}
.hi-found li {display: flex; align-items: center; gap: .7rem; min-height: 52px; padding: .35rem .6rem; border-radius: 8px; cursor: pointer; line-height: 1.35;} .hi-found li[aria-selected=true] {background: var(--c-panel);} .hi-found li.none {cursor: default; color: var(--c-muted);} .hi-found li > span:not(.hi-face) {min-width: 0; flex: 1;} .hi-found b {font-weight: 600; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found small {display: block; color: var(--c-muted); font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found em {font-style: normal; color: var(--c-muted); font-size: var(--small); white-space: nowrap; font-variant-numeric: tabular-nums;}
.hi-face {flex: none; width: 32px; height: 32px; border-radius: 8px; display: grid; place-items: center; overflow: hidden; background: var(--c-panel); color: var(--c-muted); font-weight: 600;} .hi-face img {width: 100%; height: 100%; margin: 0; border-radius: 0; object-fit: contain;}
.hi-gone {display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; font-size: var(--text); color: var(--c-muted);}
.hi-pills {display: flex; gap: .5rem; overflow-x: auto; scrollbar-width: none; padding: 2px; margin: -2px;} .hi-pills::-webkit-scrollbar {display: none;}
.hi-pill {flex: none; font: inherit; font-size: var(--text); font-weight: 500; line-height: 1.4; min-height: 36px; padding: .3rem .85rem; border: 1px solid var(--c-line); border-radius: 20px; background: var(--c-surface); color: var(--c-muted); cursor: pointer; white-space: nowrap;} .hi-pill:hover {border-color: var(--c-edge); color: var(--c-ink);} .hi-pill[aria-pressed=true] {border-color: var(--c-accent); background: var(--c-panel); color: var(--c-ink); font-weight: 600;}
.hi-head {display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: .2rem 1rem; align-items: center;} .hi-head .hi-face {width: 52px; height: 52px; border-radius: 12px; font-size: var(--number);} .hi-head h2 {font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; margin: 0; padding: 0; overflow-wrap: anywhere;} .hi-head p {margin: .2rem 0 0; color: var(--c-muted); font-size: var(--text); line-height: 1.45;}
.hi-take {display: flex; gap: .6rem;} .hi-take .button {min-height: 44px; padding: .4rem 1.1rem; font-weight: 500; font-size: var(--text); white-space: nowrap; cursor: pointer;} .hi-take .small {display: none;} .hi-take .hi-main {background: var(--c-accent); border-color: var(--c-accent); color: var(--c-surface); font-weight: 600;}
.hi-head {padding-bottom: 1.1rem; margin-bottom: 1.1rem; border-bottom: 1px solid var(--c-line);} .hi-over {margin-bottom: .9rem;} .hi-over .block-note {margin-top: .25rem;} .hi-over b {color: var(--c-ink); font-weight: 600;} .hi-both {display: grid; grid-template-columns: 17rem minmax(0, 1fr); gap: 1.2rem 2.2rem; align-items: stretch; margin-top: 1.2rem;}
.hi-told h3 {margin: 0 0 .7rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;} .hi-year {display: flex; align-items: center; justify-content: space-between; gap: .5rem; margin-bottom: .5rem;} .hi-told .hi-year h3 {margin: 0;} .hi-told .hi-year > span {flex: none; display: flex; gap: .3rem;} .hi-year button {width: 36px; height: 36px; display: grid; place-items: center; padding: 0; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 10px; cursor: pointer;} .hi-year button:disabled {opacity: .4; cursor: default;} .hi-told > div:not(.hi-year) {margin-bottom: .7rem;} .hi-told span {display: block; color: var(--c-muted); font-size: var(--small);} .hi-told b {display: block; font-size: 2.1rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.15; font-variant-numeric: tabular-nums;} .hi-told em {font-style: normal; font-size: var(--text); font-weight: 600; letter-spacing: 0; margin-left: .5rem; color: var(--c-muted);} .hi-told p {margin: 0; color: var(--c-muted); font-size: var(--text); line-height: 1.45;} .hi-told a {color: inherit; text-decoration: underline; text-underline-offset: 3px;}
.hi-all {margin: 1rem 0 0; padding-top: .9rem; border-top: 1px solid var(--c-line); font-size: var(--text); line-height: 1.5;} .hi-all span {color: var(--c-muted);} .hi-link {font: inherit; font-weight: 600; color: inherit; background: none; border: 0; padding: 0; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}
.hi-chart {display: block; width: 100%; touch-action: pan-y;} .hi-chart text {font-size: 13px; fill: var(--c-muted); font-variant-numeric: tabular-nums;} .hi-chart .grid {stroke: var(--c-line);} .hi-chart .zero {stroke: var(--c-edge);} .hi-chart .bar {fill: var(--c-mark);} .hi-chart .other {fill: var(--c-edge);} .hi-chart .break {stroke: var(--c-ink); stroke-dasharray: 3 4;} .hi-chart .less {opacity: .55;} .hi-chart .same {fill: var(--c-ink);} .hi-chart .on .bar {fill: var(--c-accent);} .hi-chart .first {stroke: var(--c-watch-mark); stroke-width: 3; stroke-linecap: round;} .hi-chart .on text {fill: var(--c-ink); font-weight: 600;}
.hi-told i {display: inline-block; width: 14px; height: 12px; border-radius: 3px; background: var(--c-mark); margin-right: .45rem; vertical-align: -1px;} .hi-told i.first {height: 3px; background: var(--c-watch-mark); vertical-align: 4px;}
.hi-tabs {display: flex; gap: 1.8rem; border-bottom: 1px solid var(--c-line); margin-bottom: .9rem;} .hi-tabs button {font: inherit; font-size: var(--text); font-weight: 500; color: var(--c-muted); background: none; border: 0; border-bottom: 2px solid transparent; margin-bottom: -1px; padding: .2rem 0 .7rem; min-height: 40px; cursor: pointer; white-space: nowrap;} .hi-tabs .small {display: none;} .hi-tabs button[aria-selected=true] {color: var(--c-ink); font-weight: 600; border-color: var(--c-accent);}
.hi-pills + .block-note {margin-top: .8rem;} .hi-ways {display: flex; gap: .5rem 1.6rem; flex-wrap: wrap;} .hi-table {position: relative; overflow-x: auto; margin-top: .9rem; overscroll-behavior-x: contain;} .hi-table table {border-collapse: separate; border-spacing: 0; width: 100%; font-size: var(--text); font-variant-numeric: tabular-nums;}
.hi-table :is(th, td) {padding: .5rem .75rem; text-align: right; white-space: nowrap; border-top: 1px solid var(--c-line); border-left: 1px solid var(--c-line); font-weight: 400; line-height: 1.4; color: var(--c-ink);} .hi-table thead th {border-top: 0; color: var(--c-muted); font-weight: 500; font-size: var(--small); vertical-align: bottom;} .hi-table thead :is(th:nth-child(n+2), a) {white-space: pre;} .hi-table thead a {color: inherit; text-decoration: underline; text-underline-offset: 3px;}
.hi-table :is(th, td):first-child {position: sticky; left: 0; z-index: 1; background: var(--c-surface); text-align: left; border-left: 0; padding-left: 0; white-space: normal; min-width: 13rem; max-width: 18rem;} .hi-table {scroll-snap-type: x proximity; scroll-padding-left: var(--names, 13rem);} .hi-table thead th:nth-child(n+2) {scroll-snap-align: start;} .hi-table .is-cut :is(th, td):first-child {box-shadow: 1px 0 0 var(--c-line);}
.hi-years {position: sticky; top: 56px; z-index: 5; overflow: hidden; background: var(--c-surface); border-bottom: 1px solid var(--c-line); margin-top: .9rem;} .hi-years:not([hidden]) + .hi-table {margin-top: 0;} .hi-years .hi-table {margin: 0; overflow: hidden; scroll-snap-type: none;} .hi-table .part > th:first-child {position: static; max-width: none;} .hi-table .part span {position: sticky; left: 0;} .hi-years:not([hidden]) + .hi-table thead {visibility: collapse;} .hi-years + .hi-table tbody tr:first-child > * {border-top: 0;}
.hi-how summary {min-height: 44px; display: flex; align-items: center; cursor: pointer; font-weight: 600; text-decoration: underline; text-underline-offset: 3px;}
.hi-back {display: flex; gap: .5rem; justify-content: flex-end; margin: .5rem 0 -.2rem;} .hi-back button:disabled {color: var(--c-muted); opacity: .6; cursor: default;} .hi-back button {min-height: 36px; font: inherit; font-size: var(--small); font-weight: 600; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 10px; padding: .2rem .8rem; cursor: pointer; white-space: nowrap;} .hi-table .small {display: none;} .hi-changed tr:not(.report) small {display: inline !important; margin-left: .5rem;} #history .block-note {max-width: 64em;} .hi-table .report > * {padding-top: 1.1rem; font-weight: 600; background: var(--c-surface);} .hi-table .report a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .hi-table .report small {font-weight: 400;} .hi-changed small a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .hi-table .strong > * {font-weight: 600;} .hi-table .part > * {color: var(--c-muted); font-weight: 600; font-size: var(--small); padding-top: 1rem; border-left: 0;} .hi-table .filed {white-space: pre; margin-top: .1rem;} .hi-table th small {display: block; color: var(--c-muted); font-size: var(--small); font-weight: 400;} .hi-table td.calc {font-style: italic;} .hi-table td.moved {background: var(--c-watch-back);} .hi-table tr > .break {border-left: 1px dashed var(--c-ink);} .hi-table td small {display: block; color: var(--c-ink); font-size: var(--small); font-weight: 400; font-style: normal;} .hi-table td.why {font-size: var(--small); white-space: normal;} .hi-table td.none {color: var(--c-muted);}
.hi-more {margin-top: .9rem;} .hi-more:has(> button) {display: inline-block; margin-right: .6rem;} .hi-more .button {min-height: 44px;} .hi-copy {margin-top: 1rem; min-height: 44px; padding: .4rem 1.1rem; font: inherit; font-size: var(--text); cursor: pointer;} .hi-notes .block-note {margin-top: .35rem;} .hi-notes b, .hi-more b {color: var(--c-ink);}
#history details summary {cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; min-height: 44px; font-weight: 600; font-size: var(--block-title);} #history details summary::-webkit-details-marker {display: none;} #history details summary .icon {color: var(--c-muted); transition: transform .15s;} #history details[open] summary .icon {transform: rotate(180deg);}
.hi-holds {margin: .4rem 0 0; display: grid; grid-template-columns: 18rem minmax(0, 1fr);} .hi-holds > * {margin: 0; padding: .6rem 0; border-top: 1px solid var(--c-line); line-height: 1.5; font-size: var(--text);} .hi-holds dt {font-weight: 600; padding-right: 1rem;} .hi-end {margin: 1rem 0 0; color: var(--c-muted); font-size: var(--text); line-height: 1.55; max-width: 60em;} .hi-source {margin: .9rem 0 0; color: var(--c-muted); font-size: var(--small); line-height: 1.5;}
.hi-wait {min-height: 24rem; display: grid; place-items: center; color: var(--c-muted);}
@media (max-width: 900px) {.hi-both {grid-template-columns: 1fr 1fr; gap: .2rem 1rem; margin-top: 1rem;} .hi-told {display: contents;} .hi-year, .hi-told p, .hi-picture {grid-column: 1 / -1; margin: 0;} .hi-told > div:not(.hi-year) {margin: .3rem 0;} .hi-told b {font-size: 1.75rem;} .hi-picture {order: 2; margin-top: .3rem;} .hi-told p {order: 3; margin-top: .5rem;} .hi-told .hi-how {order: 4; grid-column: 1 / -1;}}
@media (max-width: 640px) {.hi-year button, .hi-back button {min-width: 44px; height: 44px;} .hi-pill {min-height: 44px; padding: .5rem 1rem;} .hi-top {display: contents;} .hi-find {max-width: none;} .hi-gone {order: 9; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin-right: -.75rem; width: calc(100% + .75rem);} .hi-gone .hi-pill {padding: .5rem .8rem;} .hi-gone > span {flex: none;} .hi-gone {padding-right: 2rem; mask-image: linear-gradient(to right, #000 calc(100% - 2.4rem), transparent);} #history-lead {font-size: var(--small);} .hi-head {padding-bottom: .8rem; margin-bottom: .8rem;} .hi-head {grid-template-columns: auto minmax(0, 1fr);} .hi-head .hi-face {width: 44px; height: 44px;} .hi-head h2 {font-size: 1.3rem;} .hi-take {grid-column: 1 / -1; margin-top: .8rem; display: grid; grid-template-columns: minmax(0, .85fr) minmax(0, 1fr);} .hi-take .button {padding: .4rem .3rem; justify-content: center;} .hi-take .wide {display: none;} .hi-take .small {display: inline;}
    .hi-tabs {gap: .3rem; justify-content: space-between; overflow-x: auto; overflow-y: hidden; scrollbar-width: none;} .hi-tabs button {min-height: 44px; padding: .3rem 0; font-size: 13.5px;} .hi-tabs .wide {display: none;} .hi-tabs .small {display: inline;}
    .hi-ways {flex-wrap: nowrap; gap: .4rem; justify-content: space-between;} .hi-ways .hi-pills {overflow: visible; flex: none; gap: .4rem;} .hi-ways .hi-pill {padding: .5rem .6rem; font-size: var(--small);} .hi-table table {font-size: var(--small);} .hi-table :is(th, td) {padding: .55rem .25rem;} .hi-table :is(th, td):first-child {min-width: 6.5rem; max-width: 6.5rem; padding-right: .3rem;} .hi-table .wide {display: none;} .hi-table .small {display: inline;} .hi-table th small:not(.filed) {display: none;} .hi-table .filed {font-size: 11.5px;} .hi-table .has {border-bottom: 1px dotted var(--c-edge);} .hi-changed .report small {display: block !important;} .hi-changed tr:not(.report) small {display: block !important; margin: 0;} .hi-over + .hi-pills {margin-right: -1rem; padding-right: 2rem; mask-image: linear-gradient(to right, #000 calc(100% - 2.4rem), transparent);} .hi-holds {grid-template-columns: minmax(0, 1fr);} .hi-holds dd {border: 0; padding-top: 0; color: var(--c-muted);} .hi-holds dt {padding-bottom: .1rem;}}
@media (max-width: 385px) {.hi-ways .hi-pill {padding: .5rem .4rem; font-size: 12.5px;} .hi-ways, .hi-ways .hi-pills {gap: .3rem;} .hi-tabs button {font-size: 12.5px;}}`;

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
    const input = make("input", { type: "search", placeholder: "Company, ticker or former name", autocomplete: "off", spellcheck: false, aria: { role: "combobox", label: "Company, ticker or former name", expanded: "false", controls: "hi-found", autocomplete: "list" } });
    let rows = [], on = 0;
    const shut = () => { results.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
    const mark = (at) => { on = at; [...results.children].forEach((one, n) => one.setAttribute("aria-selected", n === at)); if (rows.length) { input.setAttribute("aria-activedescendant", `hi-${at}`); results.children[at].scrollIntoView({ block: "nearest" }); } };
    const pick = (at) => { if (!rows[at]) return; shut(); input.value = ""; input.blur(); open(rows[at].row[0], true); };
    const show = () => {
        rows = input.value.trim() ? search(list, input.value) : GONE.map(([number]) => ({ row: list.find((one) => one[0] === number), was: "" })).filter(({ row }) => row);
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

/** What later reports did to this company's past, in a sentence or two. */
export function says(company) {
    const count = company.changes.length;
    if (!count) return [`None of ${company.name}'s yearly figures moved by more than 1% after they were first reported.`, ""];
    return [`${many(count, "yearly figure")} moved by more than 1% after ${count === 1 ? "it was" : "they were"} first reported.`, "Testing an idea on the past?"];
}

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
    if (pretax !== null) return !tax.includes(null) && (tax[1] - tax[0]) / moved > .5 ? `Its income before taxes ${by(pretax)}. ${tax[1] > 0 ? `${moved > 0 ? "A" : "A smaller"} tax gain of ${write(tax[1])}` : `Taxes of ${write(tax[1])}, after ${tax[0] > 0 ? "a tax gain" : write(tax[0])} the year before,`} made most of the ${moved > 0 ? "rise" : "fall"}.` : `Its income before taxes ${by(pretax)}. The rest came after it, such as from a business that it sold.`;
    return run === null ? "" : `Its operating income ${by(run)}. The rest came from outside the business, such as interest, investments, taxes or a sale.`;
}

/** The place of the first year that counts the same businesses as today, going by sales that later reports cut by more than a tenth. As comparable_from() in filed_history.py. */
export function sameFrom(values, firsts) {
    const cut = values.map((now, at) => now !== null && firsts[at] !== null && firsts[at] - now > .1 * Math.abs(firsts[at])), last = cut.lastIndexOf(true);
    return last < 0 ? 0 : cut[last - 1] ? last - 1 : last; // a report gives the past only for the two years before its own
}

const state = { company: null, figure: "sales", tab: "key", table: "n", first: false };

function pills(choices, now, press, label) {
    const row = make("div", { className: "hi-pills", aria: { role: "group", label } });
    row.append(...choices.map(([key, name]) => make("button", { type: "button", className: "hi-pill", textContent: name, aria: { pressed: String(key === now) }, onclick: ({ currentTarget }) => { for (const one of row.children) one.setAttribute("aria-pressed", one === currentTarget); press(key); } })));
    return row;
}

/** Round numbers for the lines behind the bars. */
function steps(low, high) {
    const rough = (high - low) / 4 || 1, by = 10 ** Math.floor(Math.log10(rough)), step = [1, 2, 2.5, 5, 10].find((one) => one * by >= rough) * by, out = [];
    for (let at = Math.floor(low / step); at * step < high + step * .999; at += 1) out.push(at * step);
    return out;
}

function chart(company) {
    const there = FIGURES.filter(([key]) => lineOf(company.n, key)?.v.some((value) => value !== null));
    if (!there.length || company.n.heads.length < 2) return null;
    if (!there.some(([key]) => key === state.figure)) state.figure = there[0][0];
    const title = make("h2", { className: "block-title" }), about = make("p", { className: "block-note" }), told = make("div", { className: "hi-told", aria: { live: "polite" } }), svg = drawn("svg", { class: "hi-chart", role: "img" });
    const [count, advice] = says(company), all = make("p", { className: "hi-all" }, `${count} `, company.changes.length ? make("button", { type: "button", className: "hi-link", textContent: company.changes.length === 1 ? "See it" : "See them", onclick: () => { state.show("changed"); } }) : null, ...(advice ? [make("span", { textContent: ` ${advice} ` }), make("button", { type: "button", className: "hi-link", textContent: "Use the first figures", onclick: () => state.show("income", true) })] : []));
    const [head, take] = header(company), picture = make("div", { className: "hi-picture" }, svg), box = block(head, make("div", { className: "hi-over" }, title, about), pills(there.map(([one, name]) => [one, name]), state.figure, (figure) => { state.figure = figure; draw(); }, "Figure"), make("div", { className: "hi-both" }, told, picture), take, all);
    function draw() {
        const line = lineOf(company.n, state.figure), [, name, listed = name] = there.find(([one]) => one === state.figure), wide = picture.clientWidth || 800, high = wide < 500 ? 172 : 330, count = company.n.heads.length - company.n.last;
        const years = [...Array(count).keys()].filter((at) => line.v[at] !== null), values = line.v.slice(0, count), firsts = values.map((_, at) => firstOf(line, at)), all = [...values, ...firsts].filter((value) => value !== null);
        const same = state.figure === "sales" ? sameFrom(values, firsts) : 0, write = (value) => short(value, line.u, company.money), marks = steps(Math.min(0, ...all), Math.max(0, ...all)), [low, top] = [marks[0], marks.at(-1)];
        const left = 58, slot = (wide - left - (wide < 500 ? 10 : 0)) / count, head = same ? 26 : 10, y = (value) => head + (top - value) / (top - low) * (high - 30 - head), wideBar = Math.min(slot * .62, 34), changed = firsts.map((first, at) => first !== null && values[at] !== null && Math.abs(first - values[at]) > .01 * Math.abs(first));
        title.textContent = `${state.figure === "eps" ? "Earnings per Share" : name} by Year`;
        const [from, to] = [years.find((at) => at >= same), years.at(-1)], moved = values[to] - values[from];
        const largest = firsts.map((first, at) => (changed[at] && first > 0 && values[at] > 0 ? Math.abs(values[at] / first - 1) : 0)), most = largest.indexOf(Math.max(...largest)), story = largest[most] > .1 ? `${state.figure === "eps" ? "EPS" : name} for ${yearOf(company, most)} was first ${write(firsts[most])} and is now ${write(values[most])}${state.figure === "sales" && values[most] < firsts[most] ? ", as happens when a business is sold or split off" : ""}. ` : "";
        title.hidden = Boolean(story) && innerWidth <= 640;
        about.replaceChildren(...(story ? [make("b", { textContent: story })] : []), years.length > 1 && !(story && innerWidth <= 640) ? `${moved > 0 ? "Rose" : moved < 0 ? "Fell" : "Went"} from ${write(values[from])} in ${yearOf(company, from)} to ${write(values[to])} in ${yearOf(company, to)}.${line.u === "each" || line.u === "count" ? " Splits are taken into account." : ""}${same && innerWidth > 640 ? ` ${GREY}` : ""}` : "");
        const tell = (at) => {
            svg.querySelectorAll("g[data-at]").forEach((one) => one.classList.toggle("on", Number(one.dataset.at) === at));
            const by = company.changes.find(([one, place]) => one === listed && place === at), part = firsts[at] && values[at] !== null && firsts[at] * values[at] > 0 ? values[at] / firsts[at] - 1 : null, figure = (words, value, look) => make("div", {}, make("span", {}, make("i", { className: look }), words), make("b", { textContent: value === null && look && values[at] !== null ? "not known" : write(value) }));
            const size = part === null || Math.abs(part) > 10 ? "" : `${part > 0 ? "+" : "−"}${(Math.abs(part) * 100).toFixed(Math.abs(part) < .1 ? 1 : 0)}%`, isCut = state.figure === "sales" && part !== null && part < -.1, sold = isCut && by?.[4] ? dealsBefore(company, at, by[4]) : [], now = figure("As it stands now", values[at], "");
            if (changed[at] && size) now.lastChild.append(make("em", { textContent: size }));
            const place = years.indexOf(at), go = (words, sign, to) => make("button", { type: "button", disabled: years[to] === undefined, aria: { label: words }, onclick: () => { tell(years[to]); told.querySelector(`[aria-label="${words}"]`).focus(); } }, make("span", { textContent: sign, aria: { hidden: "true" }, style: "color: inherit; font-size: 1rem;" }));
            const why = ["netIncome", "eps"].includes(state.figure) ? swing(company, at) : "";
            told.replaceChildren(make("div", { className: "hi-year" }, make("h3", { textContent: `Year to ${company.n.heads[at]}` }), make("span", {}, go("The year before", "←", place < 0 ? -1 : place - 1), go("The year after", "→", place < 0 ? years.length : place + 1))), figure("As first reported", firsts[at], "first"), now,
                make("p", {}, ...(changed[at] ? by?.[4] ? ["Changed by the ", make("a", { href: reportLink(by[5]), target: "_blank", rel: "noopener", textContent: `report of ${day(by[4])}` }), "."] : ["Changed by a later report."] : [values[at] !== null && firsts[at] === null ? "We can't read that year's own report, so what it first said is missing. This figure is from a later one." : values[at] === null ? "Not stated, or not clear enough to read." : ["each", "count"].includes(line.u) ? "Counted in today's shares, after splits. For figures per share we don't follow corrections." : "Not changed since it was first reported."]),
                    ...(sold.length ? [" It reported completed deals on ", ...sold, "."] : isCut ? [" A cut like this mostly means that it sold or split off a business."] : []), why ? ` ${why}` : null)); if (same && innerWidth <= 640) told.append(make("details", { className: "hi-how" }, make("summary", { textContent: "How to Read the Chart" }), make("p", { textContent: GREY })));
        };
        svg.setAttribute("viewBox", `0 0 ${wide} ${high}`); svg.setAttribute("height", high); svg.setAttribute("aria-label", `${name} by year. ${about.textContent}`);
        const every = Math.ceil(44 / slot);
        svg.replaceChildren(...marks.map((value) => drawn("g", {}, drawn("line", { class: value === 0 ? "zero" : "grid", x1: left, x2: wide, y1: y(value), y2: y(value) }), Object.assign(drawn("text", { x: left - 8, y: y(value) + 4, "text-anchor": "end" }), { textContent: write(value).replace(/\.0(?=[A-Z]|$)/, "") }))),
            ...[...Array(count).keys()].map((at) => {
                const x = left + slot * (at + .5), one = drawn("g", { "data-at": at }, drawn("rect", { x: x - slot / 2, y: 0, width: slot, height: high, fill: "transparent" }));
                if (values[at] !== null) one.append(drawn("rect", { class: at < same ? "bar other" : "bar", x: x - wideBar / 2, width: wideBar, y: Math.min(y(values[at]), y(0)), height: Math.max(Math.abs(y(values[at]) - y(0)), 1), rx: 2 }));
                if (changed[at]) one.append(drawn("line", { class: "first", x1: x - wideBar / 2 - 1, x2: x + wideBar / 2 + 1, y1: y(firsts[at]), y2: y(firsts[at]) }));
                if (values[at] !== null && firsts[at] === null) one.append(Object.assign(drawn("text", { x, y: Math.min(y(values[at]), y(0)) - 6, "text-anchor": "middle" }), { textContent: "?" }));
                if ((count - 1 - at) % every === 0) one.append(Object.assign(drawn("text", { x, y: high - 8, "text-anchor": "middle" }), { textContent: slot * every < 48 && wide < 500 ? `’${yearOf(company, at).slice(2)}` : yearOf(company, at) }));
                one.addEventListener("pointerenter", () => tell(at)); one.addEventListener("click", () => tell(at));
                return one;
            }), ...(state.figure === "sales" ? [...Array(count).keys()].filter((at) => at > 0 && at !== same && isApart(line, at, at - 1, company.changes)).map((at) => drawn("line", { class: "break less", x1: left + slot * at, x2: left + slot * at, y1: head, y2: y(0) })) : []), ...(same ? [drawn("line", { class: "break", x1: left + slot * same, x2: left + slot * same, y1: 4, y2: y(0) }), ...(wide - left - slot * same > 95 ? [Object.assign(drawn("text", { class: "same", x: left + slot * same + 7, y: 16 }), { textContent: wide - left - slot * same > 115 ? "Without them →" : "Without them" })] : []), ...(slot * same > 175 ? [Object.assign(drawn("text", { x: left + slot * same - 7, y: 16, "text-anchor": "end" }), { textContent: slot * same > 235 ? "← With businesses it no longer has" : "← With businesses gone since" })] : [])] : []));
        const strongest = changed.map((is, at) => (is ? Math.abs(values[at] / firsts[at] - 1) : 0)), biggest = strongest.indexOf(Math.max(...strongest));
        tell(changed.some(Boolean) ? biggest : to);
    }
    new ResizeObserver(([{ contentRect }]) => { if (contentRect.width && Math.abs(contentRect.width - (picture.wide ?? 0)) > 1) { picture.wide = contentRect.width; draw(); } }).observe(picture);
    return box;
}

/** The rows of the open statement as [[words of the heading], ...], for the screen and for Google Sheets. */
/** Whether the statements show it below zero, as money that goes out. */
const isCost = (company, name, at) => Object.values(company.n.s).flat().flatMap(([, lines]) => lines).some((line) => line.l === name && line.v[at] < 0 && company.changes.some(([other, place, , now]) => other === name && place === at && now > 0));
const part = (now, first) => (first && first * now > 0 && Math.abs(now / first) < 11 ? `${now > first ? "+" : "−"}${Math.abs((now - first) / first * 100).toFixed(1)}%` : "n/a");

const changes = (company, body) => make("table", { className: "hi-changed" }, make("thead", {}, make("tr", {}, ...[`Millions of ${company.words}`, "First\nReported", "Now", "Change"].map((name) => make("th", { scope: "col", textContent: name })))), make("tbody", {}, ...body));
function changeRow(company, [name, at, first, now, when, report], isDated) {
    const less = isCost(company, name, at) ? -1 : 1, exact = (value) => written({ u: "" }, less * value, company.small);
    return make("tr", {}, make("th", { scope: "row" }, name, make("small", {}, yearOf(company, at), ...(isDated && when ? [", ", make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: `report of ${day(when)}` })] : []))), make("td", { textContent: exact(first) }), make("td", { textContent: exact(now) }), make("td", { textContent: part(now, first), style: first && Math.abs(now / first - 1) >= .1 ? "font-weight: 600;" : "" }));
}

/** What later reports changed, one report after the other, the newest first, or the largest change first. */
function changedTable(company, all, largest) {
    if (largest) {
        const size = ([, , first, now]) => (first ? Math.abs(now / first - 1) : 0), rows = company.changes.toSorted((one, other) => size(other) - size(one));
        return [changes(company, rows.slice(0, all ? rows.length : 14).map((row) => changeRow(company, row, true))), !all && rows.length > 14];
    }
    const reports = new Map(), most = 14;
    for (const row of company.changes) { const key = row[5] ?? "", known = reports.get(key); if (known) known.push(row); else reports.set(key, [row]); }
    const body = [], sorted = [...reports.values()].sort((one, other) => (other[0][4] ?? "").localeCompare(one[0][4] ?? ""));
    let count = 0;
    for (const rows of sorted) {
        if (!all && count >= most) break;
        const [, , , , when, report] = rows[0], sold = when ? dealsBefore(company, Math.min(...rows.map(([, at]) => at)), when) : [], left = Math.min(...rows.filter(([name, , first]) => name === "Revenue" && first > 0).map(([, , first, now]) => now / first - 1));
        body.push(make("tr", { className: "report" }, make("th", { scope: "rowgroup", colSpan: 4 }, when ? make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: `Report of ${day(when)}` }) : "Worked out from several reports", make("small", {}, `${many(rows.length, "figure")} changed${left < -.1 ? `, revenue by up to −${Math.round(-left * 100)}%` : ""}.`, ...(sold.length ? [" It reported completed deals on ", ...sold, "."] : left < -.1 ? [" A cut like this mostly means that it sold or split off a business."] : [])))));
        for (const row of all || rows.length <= 20 ? rows : rows.slice(0, most)) { count += 1; body.push(changeRow(company, row)); }
    }
    return [changes(company, body), count < company.changes.length];
}

/** Growth, margins and returns of every period, now and as first reported, as [[title, lines]]. The Excel file has the same as formulas. */
export function keyFigures(table, quarters, changes = null) {
    const count = table.heads.length, last = table.last ? count - 1 : count, at = (figure, first) => { const line = lineOf(table, figure); return line ? line.v.map((now, place) => (first ? firstOf(line, place) : now)) : Array(count).fill(null); };
    const before = table.ends.map((end, place) => (place >= last ? -1 : table.ends.findIndex((other, there) => { const days = (Date.parse(end) - Date.parse(other)) / 864e5; return there < last && days > 340 && days < 390; })));
    // The last twelve months against the four quarters that ended a year before them.
    const ago = table.last && quarters ? quarters.ends.findIndex((end) => { const days = (Date.parse(table.ends[last]) - Date.parse(end)) / 864e5; return days > 340 && days < 390; }) : -1;
    const isYear = ago > 2 && (Date.parse(quarters.ends[ago]) - Date.parse(quarters.ends[ago - 3])) / 864e5 < 290;
    const yearAgo = (figure, first) => { const line = isYear ? lineOf(quarters, figure) : null, four = line ? [0, 1, 2, 3].map((back) => (first ? firstOf(line, ago - back) : line.v[ago - back])) : [null]; return four.includes(null) ? null : four.reduce((sum, one) => sum + one, 0); };
    const before_ = (figure, first, place) => (place === last ? yearAgo(figure, first) : before[place] < 0 ? null : at(figure, first)[before[place]]), isBroken = (figure, first, place) => !first && figure === "sales" && place !== last && before[place] >= 0 && isApart(lineOf(table, "sales"), place, before[place], changes);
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
    for (const line of Object.values(lines)) line.p = line.why?.includes("loss") ? "“loss”: this year or the year before" : line.why?.includes("mixed") ? "“mixed”: still with the business that revenue lost" : line.p;
    const stated = (figure, name, words) => { const line = lineOf(table, figure); return line ? { ...line, l: name, p: words, s: true } : null; };
    return [["Growth", [stated("sales", "Revenue"), lines.sales, stated("netIncome", "Net Income"), lines.netIncome, stated("eps", "Diluted EPS"), lines.eps]], ["Margins", [lines.gross, lines.operating, lines.net, lines.free]], ["Returns and Debt", [lines.equity, lines.debt]]].map(([title, rows]) => [title, rows.filter(Boolean)]).filter(([, rows]) => rows.length);
}

const shown = (line, value, small) => (value === null || value === undefined ? "–" : line.u === "part" ? `${(value * 100).toFixed(1).replace("-", "−")}%` : line.u === "times" ? `${value.toFixed(2)}x` : written(line, value, small));
const linesOf = (table, tab, quarters, changes) => (tab === "key" ? table.key ??= keyFigures(table, quarters, table.quarterly ? null : changes) : table.s[tab] ?? []);

function statementTable(company) {
    const table = company[state.table], small = company.small, isThere = (line) => { const newest = line.v.slice(-10); return state.tab === "key" && !line.why ? 2 * newest.filter((value) => value !== null).length >= newest.length : line.v.some((value) => value !== null); }, groups = linesOf(table, state.tab, company.q, company.changes).filter(([, lines]) => lines.some(isThere));
    const sales = lineOf(table, "sales"), broken = table.heads.map((_, at) => at > 0 && !state.first && !table.quarterly && Boolean(sales) && isApart(sales, at, at - 1, company.changes));
    const head = headsOf(table, state.tab).map((name, at) => make("th", { scope: "col", className: broken[at] ? "break" : "" }, table.reports[at] ? make("a", { href: reportLink(table.reports[at]), target: "_blank", rel: "noopener", title: "Open the report", textContent: name.replace("12 Months to ", "12 Mo. to\n") }) : name, state.first && table.filed[at] && !(table.last && at === table.heads.length - 1) ? make("small", { className: "filed", textContent: `filed\n${innerWidth <= 640 ? day(table.filed[at]).replace(", 20", ", ’") : day(table.filed[at])}` }) : null));
    const body = groups.flatMap(([title, lines]) => [groups.length > 1 ? make("tr", { className: "part" }, make("th", { scope: "rowgroup", colSpan: table.heads.length + 1 }, make("span", { textContent: title }))) : null, ...lines.filter(isThere).map((line) => make("tr", { className: line.s ? "strong" : "" }, make("th", { scope: "row", ...(line.p && { onclick: () => { if (innerWidth <= 640) say(`${line.l}: ${line.p}.`); } }) }, make("span", { className: line.p ? "has" : "", textContent: line.l }), line.p ? make("small", { textContent: line.p }) : null), ...line.v.map((now, at) => {
        const first = firstOf(line, at), value = state.first ? first : now, later = shown(line, now, small), moved = state.first && later !== shown(line, first, small) && line.o && Object.hasOwn(line.o, at) && now !== null && first !== null && !(table.last && at === table.heads.length - 1), isLarge = moved && Math.abs(now - first) > .01 * Math.abs(first), text = value === null ? (state.first ? line.whyFirst : line.why)?.[at] || shown(line, value, small) : shown(line, value, small), isWhy = value === null && text !== "–";
        return make("td", { className: [broken[at] && "break", isLarge && "moved", line.c?.[at] === "1" && value !== null && "calc", (text === "–" || isWhy) && "none", isWhy && "why"].filter(Boolean).join(" "), ...(moved && { title: `Now: ${shown(line, now, small)}`, onclick: () => say(`${line.l}, ${table.heads[at]}: first ${shown(line, first, small)}, now ${shown(line, now, small)}.`) }) }, text, moved ? make("small", {}, make("span", { className: "wide", textContent: "now " }), make("span", { className: "small", textContent: "→ ", ariaLabel: "now " }), later) : null);
    })))]);
    return make("table", {}, make("thead", {}, make("tr", {}, make("th", {}, make("span", { className: "wide", textContent: `Millions of ${company.words}, except per share` }), make("span", { className: "small", textContent: `${signOf(company.money).trim()} millions, except per share` })), ...head)), make("tbody", {}, ...body.filter(Boolean)));
}

/** Whole columns only, the years on top while the page moves down, and a way to the years on the left. */
function fitted(wide, years, table, place) {
    const names = table.querySelector("th").offsetWidth, room = wide.clientWidth - names, cells = [...table.tHead.rows[0].cells].slice(1), most = Math.max(...cells.map((one) => one.offsetWidth)), fit = Math.max(1, Math.floor(room / most));
    if (cells.length > fit) for (const one of cells) one.style.minWidth = one.style.maxWidth = one.style.width = `${room / fit}px`;
    const copy = make("table", { className: table.className, style: `width: ${table.offsetWidth}px; table-layout: fixed;` }, table.tHead.cloneNode(true)), holder = make("div", { className: "hi-table" }, copy), widths = [names, ...cells.map((one) => one.offsetWidth)];
    [...copy.tHead.rows[0].cells].forEach((one, at) => { one.style.width = one.style.minWidth = one.style.maxWidth = `${widths[at]}px`; });
    const ways = make("div", { className: "hi-back" }), to = (words, left) => make("button", { type: "button", textContent: words, onclick: () => wide.scrollBy({ left, behavior: "smooth" }) }), back = to("← Earlier", -room), on = to("Later →", room);
    if (cells.length > fit) { ways.append(back, on); years.parentNode.querySelector(".hi-back")?.remove(); years.before(ways); } else years.parentNode.querySelector(".hi-back")?.remove();
    const follow = () => { const note = document.querySelector(".hi-broken"), edge = wide.getBoundingClientRect(); if (note) note.hidden = ![...table.querySelectorAll("th.break")].some((one) => { const { left } = one.getBoundingClientRect(); return left >= edge.left + names - 4 && left < edge.right - 4; }); holder.scrollLeft = wide.scrollLeft; back.disabled = wide.scrollLeft < 4; on.disabled = wide.scrollLeft > wide.scrollWidth - wide.clientWidth - 4; };
    wide.style.setProperty("--names", `${names}px`); years.replaceChildren(holder); wide.onscroll = follow; wide.scrollLeft = Math.max(0, place - Math.floor((fit - 1) / 2)) * room / fit; follow();
}

function tables(company) {
    const about = make("p", { className: "block-note" }), years = make("div", { className: "hi-years" }), wide = make("div", { className: "hi-table", tabIndex: 0, aria: { role: "region", label: "Figures" } }), ways = make("div", { className: "hi-ways" }), more = make("div", { className: "hi-more" }), notesAt = make("div", { className: "hi-notes" });
    const tabs = make("div", { className: "hi-tabs", aria: { role: "tablist", label: "Statement" } }), there = Object.entries(TABS).filter(([key]) => ["key", "changed"].includes(key) || company.n.s[key]);
    if (!there.some(([key]) => key === state.tab)) state.tab = there[0][0];
    if (!company.q) state.table = "n";
    let all = false, largest = false, fit = null, seen = 0;
    new ResizeObserver(([{ contentRect }]) => { if (contentRect.width && contentRect.width !== seen) { seen = contentRect.width; if (state.tab !== "changed") fit?.(); } }).observe(wide);
    const orders = pills([[false, "By Report"], [true, "Largest First"]], false, (key) => { largest = key; draw(); }, "Order");
    const draw = () => {
        const isChanged = state.tab === "changed"; orders.hidden = true;
        ways.hidden = isChanged; more.replaceChildren(); notesAt.replaceChildren(); years.replaceChildren(); years.parentNode?.querySelector(".hi-back")?.remove(); years.hidden = isChanged; wide.onscroll = null;
        if (isChanged) {
            const [table, isLonger] = changedTable(company, all, largest); orders.hidden = company.changes.length < 6;
            about.textContent = company.changes.length ? "Yearly figures that a later report moved by more than 1%. That's no proof of a mistake: many follow the sale of a business or a new rule." : "No yearly figure that we can compare moved by more than 1%.";
            wide.replaceChildren(...(company.changes.length ? [table] : [])); wide.scrollLeft = 0;
            if (isLonger) more.append(make("button", { type: "button", className: "button", textContent: `Show All ${company.changes.length}`, onclick: () => { all = true; draw(); } }));
        } else {
            const table = statementTable(company), moved = [...table.tBodies[0].rows].flatMap((row) => [...row.cells].flatMap((cell, at) => (cell.classList.contains("moved") ? [at - 1] : []))), most = moved.toSorted((one, other) => moved.filter((at) => at === other).length - moved.filter((at) => at === one).length || other - one)[0], heads = company[state.table].heads;
            about.textContent = state.first ? moved.length ? "What each year's own report said. Below it, today's figure where it was restated, yellow above 1%. Italics: calculated by us." + (["key", "income"].includes(state.tab) ? " Per share: in today's shares, after splits." : "") : "What each period's own report said, and when. Later reports left it as it was, give or take 1%." : state.tab === "key" ? "From the newest reports. Growth, margins, ratios and italics are calculated by us." : "From the newest reports. Press a date to open its report. Italics: calculated by us. Dash: not stated or not clear.";
            table.years = heads.map((head) => head.slice(-4)); let gone = 0;
            for (let isEmpty = true; isEmpty && table.tHead.rows[0].cells.length > 4;) { // the oldest years, where this statement has nothing
                isEmpty = [...table.tBodies[0].rows].every((row) => row.cells.length < 2 || row.cells[1].textContent === "–");
                if (isEmpty) { gone += 1; for (const row of [table.tHead.rows[0], ...table.tBodies[0].rows]) if (row.cells.length > 1) row.cells[1].remove(); else row.cells[0].colSpan -= 1; }
            }
            wide.replaceChildren(table);
            if (table.querySelector("th.break")) (innerWidth > 640 ? about : more).append(make("span", { className: "hi-broken block-note", textContent: " Dashed line: from here on restated without a business that was sold or split off." }));
            fit = () => fitted(wide, years, table, (state.first && moved.length ? most : heads.length - 1) - gone);
            if (wide.clientWidth) fit();
            const count = company.n.heads.length - company.n.last, notes = state.tab === "key" && state.table === "n" && !state.first ? [...Array(Math.min(count, 5)).keys()].map((back) => count - 1 - back).map((at) => [at, swing(company, at)]).filter(([, why]) => why).slice(0, 2) : [];
            (innerWidth > 640 ? notesAt : more).append(...notes.map(([at, why]) => make("p", { className: "block-note" }, make("b", { textContent: `${yearOf(company, at)}: net income ${lineOf(company.n, "netIncome").v[at] > lineOf(company.n, "netIncome").v[at - 1] ? "leapt" : "fell sharply"}. ` }), why)));
        }
    };
    tabs.append(...there.map(([key, name]) => make("button", { type: "button", aria: { role: "tab", label: name, selected: String(key === state.tab) }, onclick: ({ currentTarget }) => { for (const one of tabs.children) one.setAttribute("aria-selected", one === currentTarget); state.tab = key; draw(); } }, ...(BRIEF[key] ? [make("span", { className: "wide", textContent: name }), make("span", { className: "small", textContent: BRIEF[key] })] : [name]))));
    state.show = (key, first = state.first) => { if (first !== state.first) ways.querySelector(`.hi-pills:last-child .hi-pill:${first ? "last" : "first"}-child`).click();  [...tabs.children][there.findIndex(([one]) => one === key)].click(); tabs.scrollIntoView({ behavior: "smooth", block: "center" }); };
    ways.append(...(company.q ? [pills([["n", "Yearly"], ["q", "Quarterly"]], state.table, (key) => { state.table = key; draw(); }, "Period")] : []), pills([[false, "Latest"], [true, "First Reported"]], state.first, (key) => { state.first = key; draw(); }, "Which report"));
    draw();
    return block(tabs, ways, orders, about, notesAt, years, wide, more, make("button", { type: "button", className: "button hi-copy", textContent: "Copy This Table for Google Sheets", onclick: () => sheets(company) }));
}

// ---------------------------------------------------------------- taking it along

const notesOf = (company) => [
    company.joined?.length ? "This company got a new number at the SEC. The years before come from its earlier number, found by equal figures in both." : "",
    company.ifrs ? "It reports under international rules (IFRS), so its lines can mean something slightly different from those of a US company." : "", company.ended ? `It no longer reports to the SEC. Its last report is of ${day(company.lastReport ?? company.n.filed.at(-1))}.` : ""].filter(Boolean);

async function excel(company, button) {
    button.disabled = true;
    try {
        const file = await workbook(company, notesOf(company), made), link = make("a", { href: URL.createObjectURL(file), download: `${(company.tickers[0] ?? company.name).replace(/[^\w.-]+/g, " ").trim()} Financial History.xlsx` });
        link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        say("Saved. The same file opens in Google Sheets: File, then Import.");
    } catch { say("The file couldn't be made in this browser. Update it, or try another one."); }
    button.disabled = false;
}

/** The open table for the clipboard: every row, exact figures in millions, as a table and as plain text. */
export function copied(company, { tab, table: which, first }) {
    const rows = [];
    if (tab === "changed") {
        rows.push([`${nameOf(company)}: What Changed`], ["Year", "Figure", "First Reported", "Now", "Changed By the Report Of"]);
        for (const [name, at, one, now, when] of company.changes) rows.push([company.n.heads[at], name, one, now, when ?? ""]);
    } else {
        const table = company[which];
        rows.push([`${nameOf(company)}: ${TABS[tab]}, ${first ? "as first reported" : "as it stands now"}, in millions of ${company.words}, except per share`], ["", ...headsOf(table, tab)], ["Filed with the SEC", ...table.filed.map((one) => one ?? "")]);
        for (const [title, lines] of linesOf(table, tab, company.q, company.changes)) { rows.push([title]); for (const line of lines) rows.push([line.l, ...line.v.map((now, at) => (line.u === "part" || line.u === "times" ? first ? firstOf(line, at) : now : inMillions(line, first ? firstOf(line, at) : now)) ?? "")]); }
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

function header(company) {
    const { heads, last, ends } = company.n, count = heads.length - last, gone = company.ended ? "No longer reports to the SEC" : "", former = company.was?.slice(-2).join(" and ");
    const meta = [company.tickers.join(", "), `${yearOf(company, 0)} to ${yearOf(company, count - 1)}${innerWidth <= 640 ? "" : company.q ? ", by year and quarter" : ", by year"}`, company.money === "USD" ? "" : `in ${company.words}`, gone].filter(Boolean).join(" · ");
    const take = make("div", { className: "hi-take" }), name = company.tickers.length ? make("a", { href: `${base}/stock/${company.tickers[0]}`, textContent: company.name, style: "color: inherit; text-decoration: none;" }) : company.name;
    take.append(make("button", { type: "button", className: "button hi-main", onclick: ({ currentTarget }) => excel(company, currentTarget) }, make("span", {}, "Download ", make("span", { className: "wide", textContent: "to " }), "Excel")), make("button", { type: "button", className: "button", onclick: () => { history.pushState(null, "", `?company=${company.tickers[0] ?? company.id}&view=connect`); route(); } }, "Connect a Program"));
    const small = innerWidth <= 640;
    return [make("div", { className: "hi-head" }, face(company.name, company.tickers[0]), make("div", {}, make("h2", {}, name), make("p", { textContent: meta }), former ? make("p", { textContent: `${/^\d{6}/.test(former) ? "Now" : "Formerly"} ${former}` }) : null), small ? null : take), small ? take : null];
}

function holds(company) {
    const fold = make("details", {}, make("summary", {}, "What Is in the Excel File", icon("expand_more")), make("dl", { className: "hi-holds" }, ...HOLDS.filter(([name]) => company.q || !name.startsWith("Quarters")).flatMap(([name, what]) => [make("dt", { textContent: name }), make("dd", { textContent: what })])),
        make("p", { className: "hi-end", textContent: `Most companies' figures start between 2007 and 2010, when the SEC began to collect them as data, and foreign ones often start in 2015 to 2017. A blank or a dash was not stated or couldn't be read clearly. It is never a zero. ${notesOf(company).join(" ")} The past doesn't say what a stock will do.` }));
    return block(fold, make("p", { className: "hi-source", textContent: `Source: the company's own reports to the SEC, read ${day(made)}.` }));
}

const place = page && make("div", { style: "display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem;" });
let latest = 0;

async function open(number, isNew = false) {
    const mine = ++latest, row = list.find((one) => one[0] === number);
    if (isNew) { history.pushState(null, "", `?company=${row?.[TICKERS][0] ?? number}`); state.figure = "sales"; }
    if (!place.children.length) place.replaceChildren(block(make("div", { className: "hi-wait", textContent: "One moment…" })));
    try {
        const company = await ask(`company?id=${number}`);
        if (mine !== latest) return;
        withoutUnread(company.n); withoutUnread(company.q);
        if (company.q) company.q.quarterly = true;
        const own = company.was?.find((name) => !/^\d{6}/.test(name));
        if (/^\d{6}/.test(company.name) && own) { company.was = [company.name]; company.name = own; } // a shell left by a bankruptcy, such as 20230930-DK-Butterfly-1
        company.words = wordsOf(company.money);
        company.small = Math.max(...((lineOf(company.n, "sales") ?? lineOf(company.n, "assets"))?.v ?? [0]).map((value) => Math.abs(value ?? 0))) < 1e9;
        company.id = number; state.company = company; document.title = `${company.name}: Company Financial History | BullArrow`;
        for (const one of page.querySelectorAll("[data-gone]")) one.setAttribute("aria-pressed", Number(one.dataset.gone) === number);
        const end = holds(company);
        place.replaceChildren(...[chart(company) ?? block(...header(company)), tables(company), end].filter(Boolean));
        import("DATA_PAGE").then(({ moreOf }) => moreOf(number)).then((more) => { if (more && mine === latest) end.before(more); }).catch(() => {}); // the rest stands without it
        if (isNew && page.getBoundingClientRect().top < 0) page.scrollIntoView();
    } catch (error) {
        if (mine === latest) place.replaceChildren(block(make("div", { className: "hi-wait" }, make("div", {}, make("p", { textContent: error.message }), make("button", { type: "button", className: "button", textContent: "Try Again", onclick: () => open(number) })))));
    }
}

const asked = () => { const text = new URLSearchParams(location.search).get("company")?.trim().toUpperCase(); return text && (list.find((row) => row[TICKERS].includes(text)) ?? list.find((row) => String(row[0]) === text))?.[0] || EXAMPLE; };

/** The view that the address names: a company's history, or how a program connects. */
async function route() {
    const isConnect = new URLSearchParams(location.search).get("view") === "connect", lead = document.querySelector("#history-lead"), number = isConnect && !new URLSearchParams(location.search).has("company") && state.company ? state.company.id : asked();
    page.querySelector(".hi-top").hidden = isConnect; page.querySelector("h1").textContent = isConnect ? "Connect a Program" : "Company Financial History"; lead.textContent = isConnect ? "Let an AI tool or your own program ask for these figures by itself." : lead.history;
    if (!isConnect) return open(number);
    const mine = ++latest, row = list.find((one) => one[0] === number), who = row[TICKERS][0] ?? String(number), { connect } = await import("DATA_PAGE");
    const seen = await connect(who, make("button", { type: "button", className: "da-back", textContent: `← Back to ${row[NAME]}`, onclick: () => { history.pushState(null, "", `?company=${who}`); route(); } }));
    if (mine === latest) { document.title = "Connect a Program | BullArrow"; place.replaceChildren(seen); if (page.getBoundingClientRect().top < 0) page.scrollIntoView(); }
}

if (page) {
    document.head.append(make("style", { textContent: STYLE }));
    page.append(place);
    try {
        ({ companies: list, made } = await ask("list"));
        const ended = list.filter((row) => row[ENDED]).length;
        const box = finder(), lead = document.querySelector("#history-lead"), count = (number) => number.toLocaleString("en-US");
        lead.history = lead.textContent = innerWidth <= 640 ? "What it first reported, and what it says now." : `See what a company first told investors and what it says about the same years now. Take it all to Excel or Google Sheets. ${count(list.length)} companies${ended > 100 ? `, ${count(ended)} of which no longer report to the SEC` : ""}.`;
        const gone = GONE.filter(([number]) => list.some((row) => row[0] === number));
        place.before(make("div", { className: "hi-top" }, box, ...(gone.length ? [make("div", { className: "hi-gone" }, make("span", { textContent: "No longer listed:" }), ...gone.map(([number, name]) => make("button", { type: "button", className: "hi-pill", textContent: name, data: { gone: number }, aria: { pressed: "false" }, onclick: () => open(number, true) })))] : [])));
        await route();
        window.addEventListener("popstate", route);
    } catch (error) { place.replaceChildren(block(make("div", { className: "hi-wait", textContent: error.message }))); }
}
