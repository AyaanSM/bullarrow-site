// The page Company Financial History: search a company, see what it reported in each year and quarter, then and now, and take all of it to Excel or
// Google Sheets. Only admins can open it so far, see history_files.js, which answers what this asks for. workbook.js makes the Excel file, and
// data_page.js has what else the filings say and the view Connect a Program.
//
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

import { SHEETS, firstOf, headsOf, inMillions, isApart, isCut, nameOf, reportLink, withoutUnread, workbook } from "WORKBOOK";

const { root, base } = window.offherdSite, page = document.querySelector("#history");
const KNOWN = [320193, 1018724, 1045810, 1418091, 719739]; // numbers at the SEC of Apple, Amazon, Nvidia, Twitter and Silicon Valley Bank, for an empty search
const FIGURES = [["story", "Sales and Profit"], ["eps", "EPS"], ["operatingCash", "Operating Cash", "Operating Cash Flow"], ["debt", "Debt", "Total Debt"], ["shares", "Shares"]]; // with the name in the list of changes, where it is another one
const TABS = { key: "Key Figures", changed: "What Changed", ...SHEETS }, BRIEF = { key: "Summary", income: "Income", balance: "Balance", changed: "Changes" }; // the second for phones
const HOLDS = [["Key Figures", "Growth, margins, cash and returns by year, as formulas you can change, with two charts"], ["Income Statement, Balance Sheet, Cash Flow", "Every year as it stands today, each with a link to its report"], ["First Reported", "The same years as each year's own report gave them. Yellow marks what changed later"],
    ["What Changed", "Each yearly figure that a later report changed, with the date and the report"], ["Quarters, Quarters First Reported", "The same for every quarter"], ["All Data", "Everything in one long table with the date each figure was filed, for pivot tables and tests of the past"]];

const STYLE = `
#history {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; width: 100%;} #history > * {min-width: 0;} #history [hidden] {display: none !important;}
.hi-top {display: flex; gap: .8rem 1.6rem; align-items: center; flex-wrap: wrap;} .hi-home {font: inherit; font-size: var(--text); font-weight: 600; min-height: 44px; padding: 0; background: none; border: 0; color: var(--c-ink); cursor: pointer; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;} #history:not(.hi-one) .hi-find {max-width: 44rem;} #history:not(.hi-one) .hi-find input {min-height: 56px; font-size: 1.1rem;} #history:not(.hi-one) .hi-find > .icon {top: 28px;} .hi-says {font-size: 1.35rem !important; letter-spacing: -.015em; line-height: 1.3; text-wrap: balance;} .hi-over + .hi-pills {margin-top: .7rem;} .hi-told p + p {margin-top: .5rem;} .hi-told .hi-sign {display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: var(--c-ink); color: var(--c-surface); font-size: 12px; letter-spacing: 0; margin-right: .45rem;} .hi-told b.long {font-size: 1.45rem;} .hi-told em {white-space: nowrap;} .hi-told small {display: block; color: var(--c-muted); font-size: var(--small); line-height: 1.45;} .hi-find {position: relative; flex: 1 1 24rem; max-width: 34rem;} .hi-find input::-webkit-search-cancel-button {filter: grayscale(1);} .hi-find input {width: 100%; min-height: 48px; font: inherit; font-size: 1rem; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; padding: .5rem 1rem .5rem 2.9rem;} .hi-find input:focus {outline: 2px solid var(--c-accent); outline-offset: 1px;} .hi-find input::placeholder {color: var(--c-muted); opacity: 1;}
.hi-find > .icon {position: absolute; left: .9rem; top: 24px; transform: translateY(-50%); font-size: 1.35rem; color: var(--c-muted); pointer-events: none;}
.hi-found {position: absolute; z-index: 20; left: 0; right: 0; top: calc(100% + 6px); margin: 0; padding: 6px; list-style: none; background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; box-shadow: 0 8px 24px var(--c-shadow); max-height: 26rem; overflow: auto;}
.hi-found li {display: flex; align-items: center; gap: .7rem; min-height: 52px; padding: .35rem .6rem; border-radius: 8px; cursor: pointer; line-height: 1.35;} .hi-found li[aria-selected=true] {background: var(--c-panel);} .hi-found li.none {cursor: default; color: var(--c-muted);} .hi-found li > span:not(.hi-face) {min-width: 0; flex: 1;} .hi-found b {font-weight: 600; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found small {display: block; color: var(--c-muted); font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;} .hi-found em {font-style: normal; color: var(--c-muted); font-size: var(--small); white-space: nowrap; font-variant-numeric: tabular-nums;}
.hi-face {flex: none; width: 32px; height: 32px; border-radius: 8px; display: grid; place-items: center; overflow: hidden; background: var(--c-panel); color: var(--c-muted); font-weight: 600;} .hi-face img {width: 100%; height: 100%; margin: 0; border-radius: 0; object-fit: contain;}
.hi-pills {display: flex; gap: .5rem; overflow-x: auto; scrollbar-width: none; padding: 2px; margin: -2px;} .hi-pills::-webkit-scrollbar {display: none;}
.hi-pill {flex: none; font: inherit; font-size: var(--text); font-weight: 500; line-height: 1.4; min-height: 36px; padding: .3rem .85rem; border: 1px solid var(--c-line); border-radius: 20px; background: var(--c-surface); color: var(--c-muted); cursor: pointer; white-space: nowrap;} .hi-pill:hover {border-color: var(--c-edge); color: var(--c-ink);} .hi-pill[aria-pressed=true] {border-color: var(--c-accent); background: var(--c-panel); color: var(--c-ink); font-weight: 600;}
.hi-head {display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: .2rem 1rem; align-items: center;} .hi-head .hi-face {width: 52px; height: 52px; border-radius: 12px; font-size: var(--number);} .hi-head h2 {font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; margin: 0; padding: 0; overflow-wrap: anywhere;} .hi-head p {margin: .2rem 0 0; color: var(--c-muted); font-size: var(--text); line-height: 1.45;}
.hi-take {display: flex; gap: .6rem;} .hi-take .button {min-height: 44px; padding: .4rem 1.1rem; font-weight: 500; font-size: var(--text); white-space: nowrap; cursor: pointer;} .hi-take .small {display: none;} .hi-take .hi-main {background: var(--c-accent); border-color: var(--c-accent); color: var(--c-surface); font-weight: 600;}
.hi-head {padding-bottom: 1.1rem; margin-bottom: 1.1rem; border-bottom: 1px solid var(--c-line);} .hi-over {margin-bottom: .9rem;} .hi-over .block-note {margin-top: .25rem;} .hi-over b {color: var(--c-ink); font-weight: 600;} .hi-both {display: grid; grid-template-columns: 21rem minmax(0, 1fr); gap: 1.2rem 2.2rem; align-items: stretch; margin-top: 1.2rem;}
.hi-told h3 {margin: 0 0 .7rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;} .hi-year {display: flex; align-items: center; justify-content: space-between; gap: .5rem; margin-bottom: .5rem;} .hi-told .hi-year h3 {margin: 0;} .hi-told .hi-year > span {flex: none; display: flex; gap: .3rem;} .hi-year button {width: 36px; height: 36px; display: grid; place-items: center; padding: 0; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 10px; cursor: pointer;} .hi-year button:disabled {opacity: .4; cursor: default;} .hi-told > div:not(.hi-year) {margin-bottom: .7rem;} .hi-told span {display: block; color: var(--c-muted); font-size: var(--small);} .hi-told b {display: block; font-size: 2.1rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.15; font-variant-numeric: tabular-nums;} .hi-told em {font-style: normal; font-size: var(--text); font-weight: 600; letter-spacing: 0; margin-left: .5rem; color: var(--c-muted);} .hi-told p {margin: 0; color: var(--c-muted); font-size: var(--text); line-height: 1.45;} .hi-told a {color: inherit; text-decoration: underline; text-underline-offset: 3px;}
.hi-all {margin: 1rem 0 0; padding-top: .9rem; border-top: 1px solid var(--c-line); font-size: var(--text); line-height: 1.5;} .hi-all span {color: var(--c-muted);} .hi-link {font: inherit; font-weight: 600; color: inherit; background: none; border: 0; padding: 0; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}
.hi-chart {display: block; width: 100%; touch-action: pan-y;} .hi-chart text {font-size: 13px; fill: var(--c-muted); font-variant-numeric: tabular-nums;} .hi-chart .grid {stroke: var(--c-line);} .hi-chart .zero {stroke: var(--c-edge);} .hi-chart .name {font-weight: 600; fill: var(--c-ink); font-size: 14px;}
.hi-chart .bar {fill: var(--c-mark);} .hi-chart .up {fill: var(--c-up);} .hi-chart .down {fill: var(--c-map-down);} .hi-chart .flat {fill: var(--c-edge);} .hi-chart .first {fill: none; stroke: var(--c-muted); stroke-width: 1.2; stroke-dasharray: 3 3;} .hi-chart .base {fill: var(--c-mark);} .hi-key i.base {background: var(--c-mark);} .hi-chart .less {stroke: var(--c-ink); stroke-width: 2; fill: none;} .hi-chart .on .hit {fill: var(--c-line); fill-opacity: .4;} .hi-chart .on text {fill: var(--c-ink); font-weight: 600;} .hi-chart g[data-at] {cursor: pointer;}
.hi-chart .dot circle {fill: var(--c-ink);} .hi-chart .dot text {fill: var(--c-surface); font-weight: 700; font-size: 12px;} .hi-chart .dot {cursor: pointer;}
@media (prefers-reduced-motion: no-preference) {.hi-chart.grows .grow {animation: hi-grow .5s cubic-bezier(.2, .8, .3, 1) backwards; transform-box: fill-box; transform-origin: bottom;} .hi-chart.grows .grow.under {transform-origin: top;} @keyframes hi-grow {from {transform: scaleY(0);}}}
.hi-key {display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; margin: .7rem 0 0; font-size: var(--small); color: var(--c-muted); line-height: 1.5;} .hi-key i {display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: .4rem; vertical-align: -1px; background: var(--c-up);} .hi-key i.down {background: var(--c-map-down);} .hi-key i.first {background: none; border: 1.5px dashed var(--c-muted); box-sizing: border-box;} .hi-key i.flat {background: var(--c-edge);} .hi-told .rose {color: var(--c-up);} .hi-told .fell {color: var(--c-map-down);}
.hi-both {grid-template-rows: auto 1fr;} .hi-picture {grid-column: 2; grid-row: 1 / span 2;} @media (min-width: 901px) {.hi-picture {position: sticky; top: 74px; align-self: start;}} .hi-chart .split {stroke: var(--c-muted); stroke-dasharray: 3 3;} .hi-over em {font-style: normal; font-weight: 600;} .hi-over em.rose {color: var(--c-up);} .hi-over em.fell {color: var(--c-map-down);} .hi-moved {grid-column: 1; padding-top: .9rem; border-top: 1px solid var(--c-line);} .hi-moved h3 {margin: 0 0 .5rem; padding: 0; font-size: var(--block-title); font-weight: 600;} .hi-moved ol {list-style: none; margin: 0; padding: 0;} .hi-moved li {display: grid; grid-template-columns: 26px minmax(0, 1fr); gap: .7rem; margin: 0; padding: .55rem 0; font-size: var(--text); line-height: 1.5; color: var(--c-muted);} .hi-moved li > span:first-child {width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; background: var(--c-ink); color: var(--c-surface); font-weight: 700; font-size: var(--small);} .hi-moved b {color: var(--c-ink); font-weight: 600;} .hi-moved a {color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}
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
@media (max-width: 640px) {.hi-since {display: none;}} @media (max-width: 900px) {.hi-both {grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .2rem 1rem; margin-top: 1rem;} .hi-told {display: contents;} .hi-year, .hi-told p, .hi-picture {grid-column: 1 / -1; margin: 0;} .hi-told > div:not(.hi-year) {margin: .3rem 0;} .hi-told b {font-size: 1.75rem;} .hi-picture {order: 2; margin-top: .3rem; grid-row: auto;} .hi-moved {order: 5; grid-column: 1 / -1; margin-top: .8rem;} .hi-told p {order: 1; margin-top: .1rem;} .hi-told .hi-how {order: 4; grid-column: 1 / -1;}}
@media (max-width: 640px) {.hi-one > div:has(> h1) {position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);} .hi-one .hi-top {flex-wrap: nowrap; gap: .7rem;} .hi-one .hi-find {display: none;} .hi-one .hi-top {margin: -.6rem 0;} .hi-one .hi-over + .hi-pills {margin-top: .5rem;} .hi-one .hi-both {margin-top: .5rem;} .hi-one .hi-year {margin-bottom: -.4rem;} .hi-says {font-size: 1.2rem !important;} .hi-told em {margin-left: .1rem;} .hi-year button, .hi-back button {min-width: 44px; height: 44px;} .hi-pill {min-height: 44px; padding: .5rem 1rem;} .hi-find {max-width: none;} #history-lead {font-size: var(--small);} .hi-head {padding-bottom: .8rem; margin-bottom: .8rem;} .hi-head {grid-template-columns: auto minmax(0, 1fr);} .hi-head .hi-face {width: 44px; height: 44px;} .hi-head h2 {font-size: 1.3rem;} .hi-take {grid-column: 1 / -1; margin-top: .8rem; display: grid; grid-template-columns: minmax(0, .85fr) minmax(0, 1fr);} .hi-take .button {padding: .4rem .3rem; justify-content: center;} .hi-take .wide {display: none;} .hi-take .small {display: inline;}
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
    if (pretax !== null && pretax * moved < 0 && !tax.includes(null) && (tax[1] - tax[0]) * moved > 0) return `Its income before taxes ${by(pretax)}. Profit ${moved > 0 ? "rose" : "fell"} only because of taxes: ${tax[1] > 0 ? "a gain of " : ""}${write(tax[1])}, after ${tax[0] > 0 ? "a gain of " : ""}${write(tax[0])} the year before.`;
    if (pretax !== null) return !tax.includes(null) && (tax[1] - tax[0]) / moved > .5 ? `Its income before taxes ${by(pretax)}. ${tax[1] > 0 ? `${moved > 0 ? "A" : "A smaller"} tax gain of ${write(tax[1])}` : `Taxes of ${write(tax[1])}, after ${tax[0] > 0 ? "a tax gain" : write(tax[0])} the year before,`} made most of the ${moved > 0 ? "rise" : "fall"}.` : `Its income before taxes ${by(pretax)}. The rest came after it, such as from a business that it sold.`;
    return run === null ? "" : `Its operating income ${by(run)}. The rest came from outside the business, such as interest, investments, taxes or a sale.`;
}

/** The place of the first year that counts the same businesses as today, going by sales that later reports cut by more than a tenth. As comparable_from() in filed_history.py. */
export function sameFrom(values, firsts) {
    const cut = values.map((now, at) => now !== null && firsts[at] !== null && firsts[at] - now > .1 * Math.abs(firsts[at])), last = cut.lastIndexOf(true);
    return last < 0 ? 0 : cut[last - 1] ? last - 1 : last; // a report gives the past only for the two years before its own
}

const state = { company: null, figure: "story", tab: "key", table: "n", first: false };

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

/** The chart in one sentence: from when to when, and by how much. */
export function headline(company) {
    const line = lineOf(company.n, "sales"), count = company.n.heads.length - company.n.last, values = line?.v.slice(0, count) ?? [], same = line ? sameFrom(values, values.map((_, at) => firstOf(line, at))) : 0, there = [...values.keys()].filter((at) => at >= same && values[at] > 0), who = company.name.replace(/,?\s+(inc|corp|corporation|co|company|ltd|plc|group)\.?$/i, "").replace(/,?\s+(inc|corp|corporation|co|company|ltd|plc|group)\.?$/i, "");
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

/** Bars of every year, with the events that explain the turns. The first choice shows sales over profit, the others one figure. */
function chart(company) {
    const has = (key) => lineOf(company.n, key)?.v.some((value) => value !== null), there = FIGURES.filter(([key]) => (key === "story" ? has("sales") || has("netIncome") : has(key)));
    if (!there.length || company.n.heads.length < 2) return null;
    if (!there.some(([key]) => key === state.figure)) state.figure = there[0][0];
    const title = make("h2", { className: "block-title hi-says" }), about = make("p", { className: "block-note" }), told = make("div", { className: "hi-told", aria: { live: "polite" } }), svg = drawn("svg", { class: "hi-chart grows", role: "img" }), key = make("p", { className: "hi-key" }), moved = make("div", { className: "hi-moved" }), happened = events(company, company.named);
    const [count_, advice] = says(company), all = make("p", { className: "hi-all" }, `${count_} `, company.changes.length ? make("button", { type: "button", className: "hi-link", textContent: company.changes.length === 1 ? "See it" : "See them", onclick: () => { state.show("changed"); } }) : null, ...(advice ? [make("span", { textContent: ` ${advice} ` }), make("button", { type: "button", className: "hi-link", textContent: "Use the first figures", onclick: () => state.show("income", true) })] : []));
    const [head, take] = header(company), picture = make("div", { className: "hi-picture" }, svg, key, all), box = block(head, make("div", { className: "hi-over" }, title, about), pills(there.map(([one, name]) => [one, name]), state.figure, (figure) => { state.figure = figure; svg.classList.add("grows"); draw(); }, "Figure"), make("div", { className: "hi-both" }, told, picture, moved), take);
    let chosen = null;
    if (happened.length) moved.append(make("h3", { textContent: "What Moved It" }), make("ol", {}, ...happened.map(({ at, when, what, why, report, isReport }, place) => make("li", {}, make("span", { textContent: place + 1 }), make("span", {}, make("b", { textContent: what }), `. ${why ? `${why} ` : ""}`, make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: isReport && at !== null && when === company.n.ends[at] ? `Report for ${yearOf(company, at)}` : `${isReport ? "Report of " : ""}${day(when)}` }))))));
    function draw() {
        const isStory = state.figure === "story", panels = (isStory ? [["sales", "Sales", "Revenue"], ["netIncome", "Profit", "Net Income"]] : there.filter(([one]) => one === state.figure).map(([one, name, listed]) => [one, name, listed])).filter(([one]) => has(one)), wide = picture.clientWidth || 800, isSmall = wide < 500, count = company.n.heads.length - company.n.last, left = Math.max(isSmall ? 46 : 58, 7 * signOf(company.money).length + (isSmall ? 39 : 46)) + (panels.some(([one]) => lineOf(company.n, one).v.some((value) => value < 0)) ? 8 : 0), slot = (wide - left - 4) / count, bar = Math.min(slot * .66, 40);
        const lines = panels.map(([one, name, listed = name]) => { const line = lineOf(company.n, one), values = line.v.slice(0, count), firsts = values.map((_, at) => firstOf(line, at)); return { one, name, listed, line, values, firsts, changed: firsts.map((first, at) => first !== null && values[at] !== null && Math.abs(first - values[at]) > .01 * Math.abs(first)) }; });
        const sales = lineOf(company.n, "sales"), sold = sales?.v.slice(0, count), same = isStory && sold ? sameFrom(sold, sold.map((_, at) => firstOf(sales, at))) : 0, years = [...Array(count).keys()].filter((at) => lines.some(({ values }) => values[at] !== null)), main = lines[0], [from, to] = [years.find((at) => at >= same && main.values[at] !== null) ?? years[0], years.findLast((at) => main.values[at] !== null) ?? years.at(-1)], write = ({ line }, value) => short(value, line.u, company.money);
        const apart = (at) => (!at || isStory && sales && isApart(sales, at, at - 1, company.changes)), part = ({ values }, at) => (!apart(at) && values[at - 1] > 0 && values[at] > 0 ? values[at] / values[at - 1] - 1 : null);
        title.textContent = isStory ? headline(company) : `${{ eps: "Earnings per Share" }[state.figure] ?? main.listed} by Year`;
        const went = main.values[to] - main.values[from], unit = ["each", "count"].includes(main.line.u);
        const quarter = isStory && newestQuarter(company);
        if (quarter && company.q.ends.at(-1) > company.n.ends[count - 1]) about.replaceChildren(make("b", { textContent: `${quarter.name}, against a year before: ` }), ...[["sales", quarter.sales], ["profit", quarter.profit]].filter(([, [words]]) => words).flatMap(([name, [words, look]], n) => [`${n ? ", " : ""}${name} `, make("em", { className: look, textContent: words })]), ".", ...(company.n.last && lineOf(company.n, "sales")?.v.at(-1) ? [make("span", { className: "hi-since", textContent: ` Sales of the last 12 months: ${short(lineOf(company.n, "sales").v.at(-1), "", company.money)}.` })] : []), ...(happened.some(({ what }) => what.startsWith("Bought ")) && main.values[to] > main.values[from] ? [make("span", { className: "hi-since", textContent: " Part of the growth came with companies it bought." })] : []), ...(same && from === same ? [make("span", { className: "hi-since", textContent: ` ${yearOf(company, from)} is the first year without the businesses that left.` })] : []));
        else about.textContent = isStory ? same && from === same ? `${yearOf(company, from)} is the first year without the businesses that left.` : "" : years.length > 1 ? `${went > 0 ? "Rose" : went < 0 ? "Fell" : "Went"} from ${write(main, main.values[from])} in ${yearOf(company, from)} to ${write(main, main.values[to])} in ${yearOf(company, to)}.${unit ? " In today's shares, after splits." : ""}` : "";
        about.hidden = !about.textContent; moved.hidden = !isStory || !happened.length;
        const tell = (at) => {
            chosen = at; svg.querySelectorAll("g[data-at]").forEach((one) => one.classList.toggle("on", Number(one.dataset.at) === at));
            const place = years.indexOf(at), go = (words, sign, to_) => make("button", { type: "button", disabled: years[to_] === undefined, aria: { label: words }, onclick: () => { tell(years[to_]); told.querySelector(`[aria-label="${words}"]`).focus(); } }, make("span", { textContent: sign, aria: { hidden: "true" }, style: "color: inherit; font-size: 1rem;" })), why = ["netIncome", "eps"].some((one) => panels.some(([key_]) => key_ === one)) ? swing(company, at) : "";
            const figure = (one) => {
                const now = one.values[at], first = one.firsts[at], than = part(one, at), size = than === null || Math.abs(than) > 10 ? "" : `${than >= 0 ? "+" : "−"}${(Math.abs(than) * 100).toFixed(Math.abs(than) < .1 ? 1 : 0)}%`, by = one.changed[at] && company.changes.find(([name, there_]) => name === one.listed && there_ === at);
                return make("div", {}, make("span", { textContent: one.name }), make("b", { textContent: write(one, now) }, size ? make("em", { className: isStory || state.figure === "eps" || state.figure === "operatingCash" ? than >= 0 ? "rose" : "fell" : "", textContent: size, title: "Against the year before" }) : null),
                    one.changed[at] ? make("small", {}, `First reported as ${write(one, first)}`, ...(by?.[4] ? [". Changed by the ", make("a", { href: reportLink(by[5]), target: "_blank", rel: "noopener", textContent: `report of ${day(by[4])}` })] : [])) : now !== null && first === null ? make("small", { textContent: "From a later report. That year's own can't be read" }) : null);
            };
            const facts = lines.map(figure); for (const [n, one] of lines.entries()) { const em = facts[n].querySelector("em"); if (em) facts[n].querySelector("b").append(" ", em);  }
            if (innerWidth <= 640 && facts.some((one) => one.querySelector("b").textContent.length > 11)) for (const one of facts) one.querySelector("b").classList.add("long");
            told.replaceChildren(make("div", { className: "hi-year" }, make("h3", { textContent: `Year to ${company.n.heads[at]}` }), make("span", {}, go("The year before", "←", place < 0 ? -1 : place - 1), go("The year after", "→", place < 0 ? years.length : place + 1))), ...facts, ...(isStory && happened.some((one) => one.at === at) ? happened.flatMap((one, n) => (one.at === at ? [make("p", {}, make("b", { className: "hi-sign", textContent: n + 1 }), `${one.what}.`)] : [])) : [make("p", { textContent: why || "Percentages are against the year before. Press another year to see it." })]));
        };
        const heights = isStory && lines.length > 1 ? (isSmall ? [124, 74] : [212, 112]) : [isSmall ? 190 : 330], dots = isStory && happened.some(({ at }) => at !== null) ? 26 : 0, parts = [], groups = [...Array(count).keys()].map((at) => drawn("g", { "data-at": at }));
        let top_ = 0;
        const high = heights.reduce((sum, one) => sum + one + 34, 0) + dots + 26 + (heights.length - 1) * 8;
        groups.forEach((one, at) => { one.append(drawn("rect", { class: "hit", x: left + slot * at, y: 0, width: slot, height: high, rx: 6, fill: "transparent" })); one.addEventListener("pointerenter", ({ pointerType }) => pointerType === "mouse" && tell(at)); one.addEventListener("click", () => tell(at)); });
        const tops = lines.map(() => Array(count).fill(null));
        lines.forEach((one, n) => {
            const shownFirst = one.firsts.map((first, at) => (one.changed[at] ? first : null)), every = [...one.values, ...shownFirst].filter((value) => value !== null), rough = steps(Math.min(0, ...every), Math.max(0, ...every)), marks = n && rough.length > 3 ? rough.filter((value) => value === 0 || value === rough[0] || value === rough.at(-1)) : rough, [low, top] = [rough[0], rough.at(-1)], start = top_ + 34 + (n ? 0 : dots), y = (value) => start + (top - value) / (top - low || 1) * heights[n];
            parts.push(...marks.map((value) => drawn("g", {}, drawn("line", { class: value === 0 ? "zero" : "grid", x1: left, x2: wide, y1: y(value), y2: y(value) }), Object.assign(drawn("text", { x: left - 6, y: y(value) + 4, "text-anchor": "end" }), { textContent: write(one, value).replace(/\.0(?=[A-Z]|$)/, "") }))));
            if (lines.length > 1) parts.push(Object.assign(drawn("text", { class: "name", x: 0, y: top_ + 15 }), { textContent: one.listed === one.name ? one.name : `${one.name} (${one.listed.toLowerCase()})` }));
            one.values.forEach((value, at) => {
                const x = left + slot * (at + .5), first = shownFirst[at];
                if (value !== null) {
                    const than = part(one, at), look = !isStory ? "bar" : at < same || one.one === "netIncome" && sales && isCut(sales, at) ? "flat" : one.one === "sales" && at === from ? "base" : value < 0 ? "down" : one.one === "netIncome" ? "bar" : than === null ? "flat" : than >= 0 ? "up" : "down", rect = drawn("rect", { class: `grow ${look}${value < 0 ? " under" : ""}`, x: x - bar / 2, width: bar, y: Math.min(y(value), y(0)), height: Math.max(Math.abs(y(value) - y(0)), 1), rx: Math.min(3, bar / 4) });
                    rect.style.animationDelay = `${at * 25}ms`; groups[at].append(rect);
                    tops[n][at] = Math.min(y(value), y(0));
                }
                if (first !== null && value !== null && first * value > 0 && Math.abs(first) > Math.abs(value)) { groups[at].append(drawn("rect", { class: "first", x: x - bar / 2 + .6, width: bar - 1.2, y: Math.min(y(first), y(value)), height: Math.abs(y(first) - y(value)), rx: 2 })); tops[n][at] = Math.min(tops[n][at], y(first)); }
                else if (first !== null) groups[at].append(drawn("line", { class: "less", x1: x - bar / 2, x2: x + bar / 2, y1: y(first), y2: y(first) }));
            });
            top_ += heights[n] + 42 + (n ? 0 : dots);
        });
        const every = Math.ceil(44 / slot);
        groups.forEach((one, at) => { if ((count - 1 - at) % every === 0) one.append(Object.assign(drawn("text", { x: left + slot * (at + .5), y: high - 8, "text-anchor": "middle" }), { textContent: isSmall ? `’${yearOf(company, at).slice(2)}` : yearOf(company, at) })); });
        const at_ = new Map();
        if (isStory) for (const [place, { at, on }] of happened.entries()) if (at !== null) { const n = on ? Math.max(0, lines.findIndex(({ one }) => one === on)) : 0, key_ = `${n} ${at}`; at_.set(key_, [...(at_.get(key_) ?? []), place + 1]); }
        const signs = [...at_].map(([key_, places]) => { const [n, at] = key_.split(" ").map(Number), x = left + slot * (at + .5), y = (tops[n][at] ?? 40) - 13, words = places.join("·"), w = Math.max(20, words.length * 8 + 8), sign = drawn("g", { class: "dot" }, drawn("rect", { x: x - w / 2, y: y - 10, width: w, height: 20, rx: 10, fill: "var(--c-ink)" }), Object.assign(drawn("text", { x, y: y + 4.2, "text-anchor": "middle" }), { textContent: words })); sign.addEventListener("click", () => tell(at)); return sign; });
        svg.setAttribute("viewBox", `0 0 ${wide} ${high}`); svg.setAttribute("height", high); svg.setAttribute("aria-label", `${lines.map(({ name }) => name).join(" and ")} by year. ${title.textContent}.`);
        const split = isStory ? happened.reduce((best, one) => (one.at !== null && /^(Split off|Sold) /.test(one.what) && one.weight > Math.max(best?.weight ?? 3.1, 3.1) && one.what.length < 34 ? one : best), null) : null, flags = [];
        if (split) { // the largest one is named on the chart itself
            const x = left + slot * (split.at + .5), words = split.what.replace(/^(Split off|Sold) (.*)$/, (_, how, name) => `${name} ${how.toLowerCase()}`), w = words.length * 7, isRight = x + w > wide, at_y = tops[0][split.at] - 24, near = isRight ? [x - w, x] : [x, x + w];
            if (at_y > 44 && !tops[0].some((y, at) => at !== split.at && y !== null && y < 44 && left + slot * (at + 1) > near[0] && left + slot * at < near[1])) flags.push(drawn("line", { class: "split", x1: x, x2: x, y1: 26, y2: at_y }), Object.assign(drawn("text", { class: "name", x: x + (isRight ? -6 : 6), y: 38, "text-anchor": isRight ? "end" : "start" }), { textContent: words }));
        }
        svg.replaceChildren(...parts, ...groups, ...flags, ...signs);
        const word = (look, text) => make("span", {}, make("i", { className: look }), text), isAny = lines.some(({ changed, firsts, values }) => changed.some((is, at) => is && Math.abs(firsts[at]) > Math.abs(values[at])));
        key.replaceChildren(...(isStory ? [word("", "Sales rose"), word("down", lines.some(({ values }) => values.some((value) => value < 0)) ? "Sales fell, or a loss" : "Sales fell")] : []), ...(isAny ? [word("first", isStory && same ? "Dashed: since split off or sold" : "Dashed: first reported, later lowered")] : []), ...(isStory && lines.length > 1 ? [word("base", "First comparable year, and profit")] : []), ...(isStory && same ? [word("flat", "Grey: no fair comparison with today")] : []));
        tell(chosen !== null && years.includes(chosen) ? chosen : to);
    }
    new ResizeObserver(([{ contentRect }]) => { if (contentRect.width && Math.abs(contentRect.width - (picture.wide ?? 0)) > 1) { if (picture.wide) svg.classList.remove("grows"); picture.wide = contentRect.width; draw(); } }).observe(picture);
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
    for (const line of Object.values(lines)) line.p = line.why?.includes("loss") ? "“loss”: this year or the year before" : line.why?.slice(-10).includes("mixed") ? "“mixed”: still with the business that revenue lost" : line.p;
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
            const count = company.n.heads.length - company.n.last, notes = state.tab === "key" && state.table === "n" && !state.first ? [...Array(Math.min(count, 5)).keys()].map((back) => count - 1 - back).map((at) => [at, swing(company, at)]).filter(([at, why]) => why && at < count - 1 && !(company.told ??= events(company, company.named)).some((one) => one.at === at && one.why === why)).slice(0, 2) : [];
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
    const meta = [company.tickers.join(", "), `${yearOf(company, 0)} to ${last ? heads.at(-1).replace(/^12 Months to /, "") : yearOf(company, count - 1)}${innerWidth <= 640 ? "" : company.q ? ", by year and quarter" : ", by year"}`, company.money === "USD" ? "" : `in ${company.words}`, gone].filter(Boolean).join(" · ");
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
    if (isNew) { history.pushState(null, "", `?company=${row?.[TICKERS][0] ?? number}`); state.figure = "story"; }
    if (!place.children.length) place.replaceChildren(block(make("div", { className: "hi-wait", textContent: "One moment…" })));
    try {
        const company = await ask(`company?id=${number}`);
        if (mine !== latest) return;
        company.named = company.deals?.length ? await ask(`sold?of=${[...new Set(company.deals.map(([, report]) => report.split("/")[0]))]}`).catch(() => ({})) : {}; // without them the chart links to the messages
        if (mine !== latest) return;
        withoutUnread(company.n); withoutUnread(company.q);
        if (company.q) company.q.quarterly = true;
        const own = company.was?.find((name) => !/^\d{6}/.test(name));
        if (/^\d{6}/.test(company.name) && own) { company.was = [company.name]; company.name = own; } // a shell left by a bankruptcy, such as 20230930-DK-Butterfly-1
        company.words = wordsOf(company.money);
        company.small = Math.max(...((lineOf(company.n, "sales") ?? lineOf(company.n, "assets"))?.v ?? [0]).map((value) => Math.abs(value ?? 0))) < 1e9;
        company.id = number; state.company = company; document.title = `${company.name}: Company Financial History | BullArrow`;
        const end = holds(company);
        place.replaceChildren(...[chart(company) ?? block(...header(company)), tables(company), end].filter(Boolean));
        import("DATA_PAGE").then(({ moreOf }) => moreOf(number)).then((more) => { if (more && mine === latest) end.before(more); }).catch(() => {}); // the rest stands without it
        if (isNew && page.getBoundingClientRect().top < 0) page.scrollIntoView();
    } catch (error) {
        if (mine === latest) place.replaceChildren(block(make("div", { className: "hi-wait" }, make("div", {}, make("p", { textContent: error.message }), make("button", { type: "button", className: "button", textContent: "Try Again", onclick: () => open(number) })))));
    }
}

/** The number of the company that the address names, or null. */
const asked = () => { const text = new URLSearchParams(location.search).get("company")?.trim().toUpperCase(); return text ? (list.find((row) => row[TICKERS].includes(text)) ?? list.find((row) => String(row[0]) === text))?.[0] ?? null : null; };
const go = (address) => { history.pushState(null, "", address || location.pathname); route(); if (page.getBoundingClientRect().top < 0) page.scrollIntoView(); };

/** What the address names: a company's history, how a program connects, or the start page with its tabs. */
async function route() {
    const way = new URLSearchParams(location.search), view = way.get("view"), isConnect = view === "connect", number = asked() ?? (isConnect ? KNOWN[0] : null), lead = document.querySelector("#history-lead"), top = page.querySelector(".hi-top");
    top.hidden = isConnect; page.classList.toggle("hi-one", number !== null && !isConnect); top.querySelector(".hi-home").hidden = number === null; lead.hidden = number !== null && !isConnect;
    page.querySelector("h1").textContent = isConnect ? "Connect a Program" : "Company Financial History"; lead.textContent = isConnect ? "Let an AI tool or your own program ask for these figures by itself." : lead.history;
    if (number !== null && !isConnect) return open(number);
    const mine = ++latest;
    if (isConnect) {
        const row = list.find((one) => one[0] === number), who = row[TICKERS][0] ?? String(number), { connect } = await import("DATA_PAGE"), isFrom = way.has("company");
        const seen = await connect(who, make("button", { type: "button", className: "da-back", textContent: `← ${isFrom ? `Back to ${row[NAME]}` : "All Companies"}`, onclick: () => go(isFrom ? `?company=${who}` : "") }));
        if (mine === latest) { document.title = "Connect a Program | BullArrow"; place.replaceChildren(seen); if (page.getBoundingClientRect().top < 0) page.scrollIntoView(); }
        return;
    }
    document.title = "Company Financial History | BullArrow";
    const { start } = await import("HISTORY_START"), seen = start({ make, drawn, icon, block, face, short, day, many, pills, ask, open, go, lineOf, sameFrom, firstOf, isApart, reportLink, list, base, against, newestQuarter }, view);
    if (mine === latest) place.replaceChildren(...seen);
}

if (page) {
    document.head.append(make("style", { textContent: STYLE }));
    page.append(place);
    try {
        ({ companies: list, made } = await ask("list"));
        const ended = list.filter((row) => row[ENDED]).length, lead = document.querySelector("#history-lead"), count = (number) => number.toLocaleString("en-US");
        lead.history = innerWidth <= 640 ? `How ${count(list.length)} companies did, year by year.` : `See how any company did, year by year, and what it changed later. ${count(list.length)} companies${ended > 100 ? `, ${count(ended)} of them gone from the market` : ""}, from their own reports to the SEC.`;
        place.before(make("div", { className: "hi-top" }, make("button", { type: "button", className: "hi-home", textContent: "← All Companies", onclick: () => go("") }), finder()));
        await route();
        window.addEventListener("popstate", route);
    } catch (error) { place.replaceChildren(block(make("div", { className: "hi-wait", textContent: error.message }))); }
}
