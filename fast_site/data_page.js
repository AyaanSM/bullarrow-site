// The parts of Company Financial History (history.js) that ask the data service: what else a company's filings say, below its statements, and the
// view Connect a Program, where admins try each question and see the answer as a person reads it and as a program gets it.
//
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

const { root } = window.offherdSite;

const STYLE = `
.da-in {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; width: 100%;} .da-in > * {min-width: 0;} .da-in [hidden] {display: none !important;}
.da-back {justify-self: start; font: inherit; font-size: var(--text); font-weight: 600; min-height: 44px; padding: 0; background: none; border: 0; color: var(--c-ink); cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}
.da-steps {margin: 1rem 0 0; padding: 0; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem 2rem;} .da-steps li {margin: 0; font-size: var(--text); line-height: 1.5; color: var(--c-muted);} .da-steps b {display: block; color: var(--c-ink); font-weight: 600; margin-bottom: .2rem;} .da-steps a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .da-steps .da-address {display: flex; gap: .5rem; align-items: center; margin-top: .5rem;} .da-steps code {flex: 0 1 auto; overflow-wrap: anywhere; color: var(--c-ink); font-size: var(--small); background: var(--c-panel); padding: .35rem .6rem; border-radius: 8px;} .da-steps .button {flex: none; min-height: 36px; padding: .2rem .8rem; font: inherit; font-size: var(--small); cursor: pointer;}
.da-try {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; margin-top: .4rem;} .da-try > h2 {margin: 0;} .da-more-of > .da-tabs.da-groups {margin: .7rem 0 .9rem;} .da-few {max-width: 40rem;} .da-two {align-items: start;} #history .da-pick > summary {font-size: 1rem; font-weight: 400;} #history .da-in details > summary {font-size: var(--text);} .da-two .da-list li {flex: none;}
.da-pills {display: flex; flex-wrap: wrap; gap: .5rem;}
.da-pill {flex: none; font: inherit; font-size: var(--text); font-weight: 500; line-height: 1.4; min-height: 36px; padding: .3rem .85rem; border: 1px solid var(--c-line); border-radius: 20px; background: var(--c-surface); color: var(--c-muted); cursor: pointer; white-space: nowrap;} .da-pill:hover {border-color: var(--c-edge); color: var(--c-ink);} .da-pill[aria-pressed=true] {border-color: var(--c-accent); background: var(--c-panel); color: var(--c-ink); font-weight: 600;}
.da-choose {display: grid; gap: .8rem;} .da-tabs.da-groups {margin: 0;} .da-state {display: inline-block; line-height: 1.4; vertical-align: middle; margin-left: .7rem; padding: .2rem .7rem; border-radius: 20px; background: var(--c-panel); color: var(--c-muted); font-size: var(--small); font-weight: 600; letter-spacing: 0;} .da-stack {display: grid; gap: 1rem; grid-template-rows: auto 1fr;} .da-two .da-table {flex: 1;} .da-list li b + span {margin-top: .1rem;} .da-list code {overflow-wrap: anywhere; color: var(--c-ink); font-size: var(--small); background: var(--c-panel); padding: .1rem .35rem; border-radius: 6px;}
.da-pick > div.da-rules {display: grid; grid-template-columns: 1fr; gap: .5rem; padding: 1rem; width: min(30rem, calc(100vw - 1.6rem)); box-sizing: border-box; overflow: visible; max-height: none;} .da-rule {display: grid; grid-template-columns: minmax(0, 1fr) 4rem 4.6rem; gap: .5rem;} .da-form .da-rule :is(select, input) {width: 100%; height: 44px; margin: 0;} .da-pick > summary > span:first-child {overflow: hidden; text-overflow: ellipsis;} .da-form .da-wide .da-pick > summary {overflow: hidden;}
.da-form {display: flex; flex-wrap: wrap; gap: .8rem 1rem; align-items: end; margin: 0;} .da-form label, .da-field {display: grid; gap: .3rem; font-size: var(--small); color: var(--c-muted); position: relative;} .da-form .da-wide {flex: 1 1 16rem;}  .da-form > * {min-width: 0;} .da-form input[type=date] {min-width: 0;}
.da-form :is(input, select), .da-pick > summary {box-sizing: border-box; width: 100%; min-height: 44px; font: inherit; font-size: 1rem; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; padding: .4rem .8rem;} .da-form :is(input, select):focus {outline: 2px solid var(--c-accent); outline-offset: 1px;}
.da-select {position: relative; display: block;} .da-select select {appearance: none; padding-right: 2rem;} .da-select .icon {position: absolute; right: .6rem; top: 50%; transform: translateY(-50%); pointer-events: none; color: var(--c-ink);} .da-form .button.plain {background: var(--c-surface); color: var(--c-ink); border-color: var(--c-edge);} .da-form .da-options {display: none;}
.da-done {grid-column: 1 / -1; position: sticky; bottom: -.7rem; display: flex; gap: .6rem; justify-content: flex-end; padding: .7rem 0; background: var(--c-surface); border-top: 1px solid var(--c-line);} .da-rules .da-done {bottom: 0; padding-bottom: 0;}
.da-day {white-space: nowrap;} .da-tag {display: inline-block; padding: .1rem .55rem; border-radius: 6px; background: var(--c-panel);} .da-tag.above {background: var(--c-tag-up); color: var(--c-on-tag);} .da-tag.below {background: var(--c-tag-down); color: var(--c-on-tag);} .da-more {display: flex; gap: 1rem; align-items: center; margin-top: .9rem; font-size: var(--text);} .da-more .button {min-height: 40px; font: inherit; cursor: pointer;}
.da-chart {margin: .8rem 0 1.4rem;} .da-chart figcaption {display: flex; gap: .3rem 1.2rem; flex-wrap: wrap; font-size: var(--small); color: var(--c-muted);} .da-chart figcaption b {color: var(--c-ink); font-weight: 600;} .da-chart figcaption i {display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: .4rem; vertical-align: -1px;} .da-chart i.n0 {background: var(--c-mark);} .da-chart i.n1 {background: var(--c-watch-mark);} .da-then i.n0 {background: var(--c-watch-mark);} .da-then i.n1 {background: var(--c-mark);} .da-chart i.pale, .da-bar.pale i {background: var(--c-herd);}
.da-bars.two > div > span {min-height: 2.5em; display: grid; align-content: end; line-height: 1.25; justify-items: center;} .da-bars > div > span b {font-weight: 600; color: var(--c-ink);}
.da-line {position: relative; height: 118px; margin-top: .6rem; border-bottom: 1px solid var(--c-edge);} .da-line svg {position: absolute; inset: 0; width: 100%; height: 100%;} .da-line path {fill: none; stroke: var(--c-mark); stroke-width: 2.5; vector-effect: non-scaling-stroke;} .da-line > span {position: absolute; transform: translate(-50%, 5px); padding-bottom: 14px; font-size: var(--small); color: var(--c-ink); font-variant-numeric: tabular-nums;} .da-line > span::after {content: ""; position: absolute; left: 50%; bottom: 0; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: var(--c-mark);} .da-under {display: flex; margin-top: .35rem;} .da-under small {flex: 1; text-align: center; color: var(--c-muted); font-size: var(--small); line-height: 1.3;}
.da-bars {display: flex; gap: .6rem; margin-top: .7rem;} .da-bars > div {flex: 1; min-width: 0; display: grid; gap: .3rem; align-content: start; justify-items: center; font-size: var(--small); color: var(--c-ink); font-variant-numeric: tabular-nums; white-space: nowrap;} .da-bars > div > div {display: flex; align-items: end; justify-content: center; gap: 3px; height: 92px; width: 100%; border-bottom: 1px solid var(--c-edge);} .da-bars > div > div i {flex: 0 1 26px; border-radius: 3px 3px 0 0;} .da-bars small {white-space: normal; text-align: center; color: var(--c-muted); font-size: var(--small);}
.da-form .button {min-height: 44px; padding: .4rem 1.4rem; font: inherit; font-weight: 600; background: var(--c-accent); border-color: var(--c-accent); color: var(--c-surface); cursor: pointer;}
.da-pick {position: relative; min-width: 13rem;} .da-pick > summary {list-style: none; cursor: pointer; display: flex; justify-content: space-between; align-items: center; gap: .6rem; white-space: nowrap;} .da-pick > summary::-webkit-details-marker {display: none;}
.da-pick > div {position: absolute; z-index: 30; top: calc(100% + 6px); left: 0; width: min(34rem, calc(100vw - 3rem)); display: grid; grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr)); gap: 0 1rem; max-height: 22rem; overflow: auto; padding: .7rem 1rem; background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; box-shadow: 0 8px 24px var(--c-shadow);}
.da-pick > div label {display: flex; align-items: center; gap: .6rem; min-height: 40px; font-size: var(--text); color: var(--c-ink); cursor: pointer;} .da-pick input {width: 18px; min-height: 18px; height: 18px; margin: 0; accent-color: var(--c-accent);}
.da-found {position: absolute; z-index: 30; left: 0; right: 0; top: calc(100% + 6px); margin: 0; padding: 6px; list-style: none; background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 12px; box-shadow: 0 8px 24px var(--c-shadow);} .da-found li {display: flex; justify-content: space-between; gap: 1rem; align-items: center; min-height: 44px; padding: .2rem .7rem; border-radius: 8px; cursor: pointer; font-size: var(--text); color: var(--c-ink);} .da-found li[aria-selected=true] {background: var(--c-panel);} .da-found small {color: var(--c-muted); font-size: var(--small); white-space: nowrap;}
.da-head {display: flex; align-items: center; gap: .8rem;} .da-face {flex: none; width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; overflow: hidden; background: var(--c-panel); color: var(--c-muted); font-weight: 600;} .da-face img {width: 100%; height: 100%; object-fit: contain; margin: 0;}
.da-says {margin: .5rem 0 0; font-size: var(--block-title); line-height: 1.45; max-width: 52em; text-wrap: pretty;} .da-says b {font-weight: 600;} .da-head .block-title {font-size: var(--text);} .da-means {margin: .9rem 0 0; font-size: var(--text); line-height: 1.5; color: var(--c-ink); max-width: 52em;} .da-swipe {display: none;}
.da-date {position: relative; display: block;} .da-date > span {display: none; position: absolute; left: .85rem; top: 50%; transform: translateY(-50%); pointer-events: none; color: var(--c-ink); font-size: 1rem;} .da-date.empty:not(:focus-within) > span {display: block;} .da-date.empty:not(:focus-within) input::-webkit-datetime-edit {opacity: 0;}
.da-tabs {display: flex; gap: 1.8rem; border-bottom: 1px solid var(--c-line); margin: 1.1rem 0 .4rem;} .da-tabs button {font: inherit; font-size: var(--text); font-weight: 500; color: var(--c-muted); background: none; border: 0; border-bottom: 2px solid transparent; margin-bottom: -1px; padding: .2rem 0 .7rem; min-height: 40px; cursor: pointer; white-space: nowrap;} .da-tabs button[aria-selected=true] {color: var(--c-ink); font-weight: 600; border-color: var(--c-accent);}
.da-table {overflow-x: auto; margin-top: .6rem; overscroll-behavior-x: contain;} .da-table table {border-collapse: separate; border-spacing: 0; width: 100%; font-size: var(--text); font-variant-numeric: tabular-nums;}
.da-table :is(th, td) {padding: .5rem .65rem; text-align: right; white-space: nowrap; border-top: 1px solid var(--c-line); border-left: 1px solid var(--c-line); font-weight: 400; line-height: 1.4; color: var(--c-ink);} .da-table thead th {border-top: 0; color: var(--c-muted); font-weight: 500; font-size: var(--small); vertical-align: bottom;} .da-table a {color: inherit; text-decoration: underline; text-decoration-color: var(--c-edge); text-underline-offset: 3px;} .da-years td a {text-decoration-color: var(--c-line);} .da-table a:hover {text-decoration-color: currentColor;} .da-source a {color: inherit; text-decoration: underline;}
.da-table :is(th, td):first-child {position: sticky; left: 0; z-index: 1; background: var(--c-surface); text-align: left; border-left: 0; padding-left: 0; white-space: normal; min-width: 11rem;} .da-bar {display: grid; grid-template-columns: minmax(4rem, 1fr) minmax(3.6rem, auto); align-items: center; gap: .8rem;} .da-bar > span { height: 6px; border-radius: 3px; background: var(--c-panel); overflow: hidden;} .da-bar i {display: block; height: 6px; border-radius: 2px; background: var(--c-mark, var(--c-muted));} .da-table .whole {white-space: nowrap;} .da-table .words {text-align: left; white-space: normal; min-width: 9rem;} .da-table .part th {color: var(--c-muted); font-weight: 600; font-size: var(--small); padding-top: 1rem;} .da-table .part td {border-left: 0;} .da-table .part th {white-space: nowrap; overflow: visible;} .da-table .then > * {font-weight: 600;} .da-table .then > * {vertical-align: top;} .da-table .total > *, .da-table td.top {font-weight: 600;} .da-table .da-range {white-space: normal; min-width: 5rem;} .da-table .today > * {border-top: 0; padding-top: .2rem; color: var(--c-muted);} .da-table td.moved {background: var(--c-watch-back); color: var(--c-ink);} .da-table td.none {color: var(--c-muted);} .da-table :is(th, td) small {display: block; color: var(--c-muted); font-size: var(--small);}
.da-table:not(.fits, .ended) {-webkit-mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 2.2rem), transparent);} .da-table thead th:not(:first-child) {white-space: normal; min-width: 4.4rem;}
.da-source {margin: .9rem 0 0; color: var(--c-muted); font-size: var(--small); line-height: 1.55; max-width: 62em;}
.da-asked {display: grid; gap: .7rem; padding: .8rem 1rem 1rem; border-bottom: 1px solid var(--c-line);} .da-asked code {overflow-wrap: anywhere; color: var(--c-ink); background: none; padding: 0;} .da-asked code {font: var(--small)/1.55 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; padding-top: .3rem;} .da-asked > div {display: flex; gap: .5rem; flex-wrap: wrap;} .da-asked .button {flex: none; min-height: 32px; padding: .2rem .8rem; font: inherit; font-size: var(--text); cursor: pointer;}
.da-raw i {font-style: normal; color: var(--c-muted);} .da-code {display: flex; flex-direction: column; min-height: 0; flex: 1 1 0; border-radius: 12px; background: var(--c-panel); overflow: hidden;} .da-raw {margin: 0; min-height: 15rem; -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 2rem), transparent); mask-image: linear-gradient(to bottom, #000 calc(100% - 2rem), transparent); flex: 1 1 0; overflow: auto; padding: 1rem; background: none; border: 0; color: var(--c-ink); font: var(--small)/1.55 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere;}
.da-wait {min-height: 16rem; display: grid; place-items: center; color: var(--c-muted); text-align: center;}
.da-two {display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem;} .da-two > section {min-width: 0;} .da-two section {display: flex; flex-direction: column;} .da-list {margin: .7rem 0 0; padding: 0; list-style: none; flex: 1; display: flex; flex-direction: column;} .da-list li {flex: 1 1 auto; padding: .6rem 0; border-top: 1px solid var(--c-line); font-size: var(--text); line-height: 1.5; margin: 0;} .da-list b {font-weight: 600;} .da-list a {color: var(--c-ink); text-decoration: underline;} .da-list .da-address {display: flex; align-items: center; gap: .6rem; margin-top: .3rem;} .da-list .button {min-height: 32px; padding: .15rem .7rem; font: inherit; font-size: var(--small); cursor: pointer;} .da-list span {color: var(--c-muted); display: block;}
.da-title {margin: 0; font-size: var(--small); font-weight: 600; color: var(--c-muted);}
@media (min-width: 1100px) {.da-tabs:not(.da-groups) {display: none;} .da-both {display: grid; grid-template-columns: minmax(0, 1.9fr) minmax(0, 1fr); gap: 1.8rem; margin-top: 1.3rem;} .da-view {display: flex; flex-direction: column; min-width: 0;} .da-view:last-child .da-title {margin-bottom: .6rem;}}
@media (min-width: 901px) {.da-form:not(.da-form-1) > .da-wide {max-width: 34rem;} .da-form-1 > .da-wide:not(.da-long) {flex: 0 1 25rem;} .da-two .da-table tbody :is(th, td) {padding-top: .72rem; padding-bottom: .72rem;}}
@media (max-width: 1099px) {.da-tabs:not(.da-groups) {border: 0; gap: .4rem; margin: 1rem 0 .8rem;} .da-tabs:not(.da-groups) button {min-height: 40px; padding: .3rem .8rem; margin: 0; border: 1px solid var(--c-line); border-radius: 20px; font-size: var(--small);} .da-tabs:not(.da-groups) button[aria-selected=true] {background: var(--c-panel); border-color: var(--c-accent);} .da-title {display: none;} .da-both[data-open=table] .da-view:last-child, .da-both[data-open=raw] .da-view:first-child {display: none;} .da-code {margin-top: .8rem; max-height: 32rem;}}
@media (max-width: 900px) {.da-two, .da-steps {grid-template-columns: minmax(0, 1fr);}}
@media (max-width: 640px) {.da-table :is(th, td) {border-left: 0;} .da-long .da-pick > summary {white-space: normal; line-height: 1.35;} .da-pills {gap: .3rem; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding: 2px;} .da-pills::-webkit-scrollbar {display: none;} .da-pill {min-height: 44px; padding: .5rem .5rem; font-size: var(--small);} .da-form {display: grid; grid-template-columns: minmax(0, 1fr) auto auto; gap: .7rem .5rem;} .da-form {grid-template-columns: minmax(0, 1fr) auto;} .da-form > :first-child {grid-column: 1; grid-row: 1;} .da-form .da-ask {grid-row: 1; grid-column: 2; padding: .4rem 1.2rem;} .da-form .da-options {display: flex; justify-content: space-between; align-items: center; gap: .5rem; grid-row: 2; grid-column: 1 / -1; padding: .3rem .7rem; font-size: var(--small); font-weight: 500; border-color: var(--c-line);} .da-form.open .da-options .icon {transform: rotate(180deg);} .da-form:not(.open) > :not(:first-child, .button) {display: none;} .da-form.open > :not(:first-child, .button) {grid-column: 1 / -1;} .da-form :is(input, select), .da-pick > summary {padding: .4rem .7rem;} .da-select select {padding-right: 1.7rem !important;} .da-select .icon {right: .35rem;} .da-pick {min-width: 0;}  .da-tabs.da-groups {justify-content: space-between; gap: .4rem;} .da-more-of > .da-tabs.da-groups {gap: 1.2rem; justify-content: flex-start; overflow-x: auto; overflow-y: hidden; scrollbar-width: none; margin-right: -1rem; padding-right: 2rem; -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 2.4rem), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 2.4rem), transparent);} .da-more-of > .da-tabs.da-groups button {flex: none; min-height: 44px;} .da-table :is(th, td) {padding: .55rem .45rem;} .da-table .wide {display: none;} .da-table:not(.da-years) :is(th, td) {padding: .55rem .25rem;} .da-table:not(.da-years) :is(th, td):first-child {padding-left: 0;} .da-table:not(.da-years) tr > :last-child {padding-right: 0;} .da-table :is(th, td):first-child {min-width: 5rem;} .da-table .da-range {min-width: 4.4rem !important;} .da-table:has(.da-range) .da-range span {display: inline-block;} .da-years {container-type: inline-size; -webkit-mask-image: none !important; mask-image: none !important;} .da-years :is(th, td) {padding: .55rem .3rem;} .da-years :is(th, td):first-child {min-width: 6.5rem; max-width: 6.5rem; padding-left: 0; hyphens: auto; overflow-wrap: anywhere;} .da-years :is(th, td):not(:first-child) {min-width: calc((100cqw - 6.5rem) / 3) !important; box-sizing: border-box;} .da-years .part th:first-child {max-width: 0;} .da-swipe:has(+ .da-years:not(.fits, .ended)) {display: block; margin: .6rem 0 -.3rem; font-size: var(--small); color: var(--c-muted); text-align: right;} .da-table thead th:not(:first-child) {min-width: 3rem;} .da-table:not(.da-few) .da-bar {display: block;} .da-table:not(.da-few) .da-bar > span {display: none;} .da-chart {margin-bottom: .9rem;} .da-bars {gap: .3rem;} .da-bars > div > div {height: 80px;} }`;

// ---------------------------------------------------------------- small helpers

const make = (tag, about = {}, ...inside) => { const { aria, data, ...rest } = about, one = Object.assign(document.createElement(tag), rest); for (const [name, value] of Object.entries(aria ?? {})) one.setAttribute(name === "role" ? name : `aria-${name}`, value); Object.assign(one.dataset, data); one.append(...inside.filter((it) => it !== null && it !== undefined)); return one; };
const icon = (name) => make("span", { className: "icon", textContent: name, aria: { hidden: "true" } });
const block = (...inside) => make("section", { className: "st-key-block_data" }, ...inside);
const link = (href, text, about = {}) => (href ? make("a", { href, target: "_blank", rel: "noopener", textContent: text, ...about }) : text);
const day = (text) => (text ? new Date(`${text}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }).replaceAll(" ", "\u00a0") : "n/a"); // a date stays on one line
const nowrap = (text) => make("span", { className: "da-day", textContent: text });
const month = (text) => new Date(Date.parse(`${text}T12:00:00Z`) - 5 * 864e5).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" }); // a year that ends in the first days of a month belongs to the one before
const many = (count, one, more = `${one}s`) => `${count.toLocaleString("en-US")} ${count === 1 ? one : more}`;
const percent = (value, digits = 1) => (value === null || value === undefined ? "n/a" : `${value < 0 ? "−" : ""}${Math.abs(value * 100).toFixed(digits)}%`);
const exact = (value) => (Math.abs(value ?? 0) >= 1e9 ? `$${(value / 1e9).toFixed(2)}B` : short(value));
const signed = (value) => `${value > 0 ? "+" : ""}${percent(value)}`;
const signOf = (money) => { try { return new Intl.NumberFormat("en-US", { style: "currency", currency: money, maximumFractionDigits: 0 }).format(0).replace("0", ""); } catch { return `${money} `; } };

/** $122.1B, 1.5B shares or €4.31 for one share. */
function short(value, unit = "USD") {
    if (value === null || value === undefined) return "n/a";
    const less = value < 0 ? "−" : "", size = Math.abs(value), sign = unit === "shares" ? "" : signOf(unit.replace(" per share", ""));
    if (unit.endsWith("per share")) return `${less}${sign}${size.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const [by, letter] = [[1e12, "T"], [1e9, "B"], [1e6, "M"], [1e3, "K"]].find(([least]) => size >= least * .9995) ?? [1, ""], part = size / by, digits = letter && part < 99.95 ? 1 : 0;
    return `${less}${sign}${part.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}${letter}`;
}

const TOTALS = new Set(["Revenue", "Gross Profit", "Operating Income", "Net Income", "Total Assets", "Total Liabilities", "Shareholders' Equity", "Operating Cash Flow", "Free Cash Flow"]), PLAIN = { "SG&A": "Selling and Admin", "Stock-Based Compensation": "Stock-Based Pay" };
const NAMES = { eps: "Earnings per Share", ebitda: "EBITDA", stock_pay: "Stock-Based Pay", free_cash_flow: "Free Cash Flow", capital_spending: "Buildings and Equipment", cash_from_profit: "Cash From Each Dollar of Profit" };
const SMALL = new Set(["on", "to", "of", "and", "from", "a", "or", "for", "in"]);
const said = (name) => NAMES[name] ?? name.split("_").map((word, at) => (at && SMALL.has(word) ? word : word[0].toUpperCase() + word.slice(1))).join(" ");
const title = (text) => text.split(" ").map((word) => (SMALL.has(word) ? word : word[0].toUpperCase() + word.slice(1))).join(" ");
const isGrowth = (name) => /growth/.test(name), isShare = (name) => /margin|return_on|growth/.test(name), isTimes = (name) => /debt_to_equity|current_ratio|cash_from_profit/.test(name);
const written = (name, value, money) => (value === null || value === undefined ? "n/a" : isGrowth(name) ? signed(value) : isShare(name) ? percent(value) : isTimes(name) ? value.toFixed(2) : short(value, name === "eps" ? `${money} per share` : name === "shares" ? "shares" : money));

async function get(path) {
    const answer = await fetch(`${root}/admin/data/${path}`).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); } // by way of Google and back here
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok || !found) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}
const addressOf = (name, asked) => { const search = new URLSearchParams(Object.entries(asked).filter(([, value]) => value !== "" && value !== null && value !== undefined)); return `${name}${String(search) && "?"}${String(search).replaceAll("%2C", ",")}`; };

function face(company) {
    const one = make("span", { className: "da-face", aria: { hidden: "true" } }), letter = company.name.replace(/^the /i, "")[0];
    if (!company.ticker) one.textContent = letter;
    else one.append(make("img", { alt: "", src: `${root}/logos/${company.ticker.replace(/[^A-Za-z0-9.-]/g, "_")}.webp`, onerror: () => { one.textContent = letter; } }));
    return one;
}

/** A number with a bar under it, as long as its share of the largest. */
const barred = (text, share, how = "") => ({ node: make("span", { className: `da-bar ${how}` }, make("span", { aria: { hidden: "true" } }, make("i", { style: `width: ${Math.max(0, Math.min(1, share || 0)) * 100}%` })), text) });

const arrowed = (box) => make("span", { className: "da-select" }, box, icon("expand_more"));

/** A table: heads as words, rows as lists of cells. A cell is a text, a node, or {text, className}. Columns in wide only show on wide screens. years: one column for each year, three of them on a phone. */
function table(heads, rows, { wordy = [], wide = [], years = false } = {}) {
    const cell = (tag, value, at) => { const about = value !== null && typeof value === "object" && !(value instanceof Node) ? value : null, inside = about ? about.node ?? about.text : value; return make(tag, { className: [about?.className, wordy.includes(at) && "words", wide.includes(at) && "wide", inside === "n/a" && "none"].filter(Boolean).join(" "), ...(tag === "th" && { scope: "row" }), ...(about?.title && { title: about.title }) }, inside ?? ""); };
    const seen = ({ target }) => { target.classList.toggle("fits", target.scrollWidth <= target.clientWidth + 1); target.classList.toggle("ended", years ? target.scrollLeft < 4 : target.scrollLeft + target.clientWidth > target.scrollWidth - 12); };
    if (years) { const turned = ([first, ...rest]) => [first, ...rest.reverse()]; heads = turned(heads); rows = rows.map((row) => (row.cells ? { ...row, cells: turned(row.cells) } : turned(row))); } // the newest last, as in every table of the page
    const box = make("div", { className: `da-table${years ? " da-years" : ""}${heads.length < 3 ? " da-few" : ""}`, tabIndex: 0, aria: { role: "region", label: "Table" }, onscroll: seen }, make("table", {}, make("thead", {}, make("tr", {}, ...heads.map((head, at) => make("th", { scope: "col", className: [wordy.includes(at) && "words", wide.includes(at) && "wide"].filter(Boolean).join(" ") }, head)))),
        make("tbody", {}, ...rows.map((row) => make("tr", { className: row.className ?? "" }, ...(row.cells ?? row).map((value, at) => cell(at ? "td" : "th", value, at)))))));
    let isPlaced = !years;
    new ResizeObserver(() => { if (!isPlaced && box.clientWidth) { isPlaced = true; box.scrollLeft = box.scrollWidth; } seen({ target: box }); }).observe(box);
    return box;
}

// ---------------------------------------------------------------- what an answer looks like to a person

const bold = (text) => make("b", { textContent: text });
const under = (text, more) => make("span", {}, text, make("small", { textContent: more }));
const headsOf = (periods) => periods.map(({ ends, covers, report }) => link(report, covers ? "Past 12 Months" : month(ends), { title: covers ? `To ${day(ends)}, open the report` : "Open the report", ...(!covers && { className: "whole" }) }));

/** Several companies: one column for each year or quarter in which most of them ended one. */
function compared(found) {
    const there = found.companies.filter((one) => one.values), place = (ends) => { const at = new Date(Date.parse(`${ends}T12:00:00Z`) - 15 * 864e5); return at.toISOString().slice(0, 7); };
    const isYears = state.asked.period !== "quarter", key = (one) => (isYears ? place(one.ends).slice(0, 4) : `${place(one.ends).slice(0, 4)} Q${Math.ceil(Number(place(one.ends).slice(5)) / 3)}`);
    const isLast = 2 * there.filter((one) => one.periods.some((period) => period.covers)).length > there.length, LAST = "Past 12 Months";
    const placed = (one, column) => one.periods.findIndex((period) => (period.covers ? column === LAST : key(period) === column));
    const years = [...new Set(there.flatMap((one) => one.periods.filter((period) => !period.covers).map(key)))].sort().reverse().filter((column) => 2 * there.filter((one) => one.periods.some((period) => !period.covers && key(period) === column)).length > there.length), columns = [...(isLast ? [LAST] : []), ...years], rows = [];
    for (const name of Object.keys(there[0]?.values ?? {})) {
        rows.push({ className: "part", cells: [said(name), ...columns.map(() => "")] });
        const top = columns.map((column) => Math.max(...there.map((one) => one.values[name][placed(one, column)] ?? -Infinity))), isAlike = isShare(name) || isTimes(name) || new Set(there.map((one) => one.currency)).size === 1; // amounts in different money can't be ranked
        for (const one of there) rows.push([firm(one.company.name), ...columns.map((column, n) => { const at = placed(one, column), value = one.values[name][at]; return at < 0 ? "n/a" : { node: link(one.periods[at].report, written(name, value, one.currency)), className: isAlike && there.length > 1 && value === top[n] ? "top" : "", title: `To ${day(one.periods[at].ends)}` }; })]);
    }
    const [column] = years, best = Object.keys(there[0]?.values ?? {}).slice(0, 3).map((figure) => { const [first] = there.map((one) => { const at = one.periods.findIndex((period) => !period.covers && key(period) === column); return { name: one.company.name, value: at < 0 ? null : one.values[figure][at], money: one.currency }; }).filter((one) => one.value !== null).sort((one, other) => other.value - one.value); return first && { figure, name: firm(first.name), text: written(figure, first.value, first.money) }; }).filter(Boolean);
    return { node: table([isYears ? "Year Ended In" : "Quarter Ended In", ...columns], rows, { years: true }), first: { column, best } };
}

/** The one sentence over a statement: its largest lines in the newest period. */
function headline({ statements, periods: [{ ends, covers }] }) {
    const lines = Object.values(statements).flat(), at = (...names) => names.map((name) => lines.find((line) => line.name === name && line.values[0] !== null)).find(Boolean), over = `${covers ? "In the 12 months" : `In the ${state.asked.period === "quarter" ? "quarter" : "year"}`} to ${day(ends)}, `;
    const [first, last] = [at("Revenue"), at("Net Income")];
    if (first && last) return [over, "revenue was ", bold(short(first.values[0], first.unit)), " and net income ", bold(short(last.values[0], last.unit)), "."];
    const [one] = lines.filter((line) => line.values[0] !== null);
    return one ? [`${ends && !covers ? over : `On ${day(ends)}, `}${one.name.toLowerCase()} was `, bold(short(one.values[0], one.unit)), "."] : [`Newest period: ${day(ends)}.`];
}

/** Bars side by side, newest on the right. groups: [{ label, values, how }], names: what the first and second bar of each group are. Nothing where a value is unknown or below zero. */
function bars(title_, groups, names, write) {
    const all = groups.flatMap(({ values }) => values);
    if (groups.length < 2 || all.some((value) => value === null || value === undefined || value < 0)) return null;
    const most = Math.max(...all), rows = groups.slice(0, 8).reverse(), differs = ({ values: [one, other] }) => other !== undefined && write(one) !== write(other), isTwo = rows.some(differs);
    return make("figure", { className: `da-chart${names.length > 1 ? " da-then" : ""}` }, make("figcaption", {}, make("b", { textContent: title_ }), ...(names.length > 1 ? names.map((name, at) => make("span", {}, make("i", { className: `n${at}` }), name)) : [])),
        make("div", { className: `da-bars${isTwo ? " two" : ""}`, aria: { hidden: "true" } }, ...rows.map((one) => make("div", {}, make("span", {}, write(one.values[0]), differs(one) ? make("b", { textContent: write(one.values[1]) }) : null), make("div", {}, ...one.values.map((value, at) => make("i", { className: one.how ?? `n${at}`, style: `height: ${Math.max(1, value / most * 100)}%` }))), make("small", { textContent: one.label })))));
}

/** A line through a few values. It doesn't start at zero, and says so. points: [[label, value]]. */
function line(title_, points, write) {
    const given = points.filter(([, value]) => value !== null && value !== undefined), values = given.map(([, value]) => value), low = Math.floor(Math.min(...values)), high = Math.max(...values), x = (at) => (at + .5) / given.length * 100, y = (value) => (value - low) / (high - low || 1) * 72 + 4;
    if (given.length < 3) return null;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    svg.setAttribute("viewBox", "0 0 100 100"); svg.setAttribute("preserveAspectRatio", "none"); path.setAttribute("d", given.map(([, value], at) => `${at ? "L" : "M"}${x(at)} ${100 - y(value)}`).join("")); svg.append(path);
    return make("figure", { className: "da-chart" }, make("figcaption", {}, make("b", { textContent: title_ }), make("span", { textContent: `From 3 months to 30 years, steps not to scale. The scale starts at ${low}%` })),
        make("div", { className: "da-line", aria: { hidden: "true" } }, svg, ...given.map(([, value], at) => make("span", { style: `left: ${x(at)}%; bottom: ${y(value)}%`, textContent: write(value) }))), make("div", { className: "da-under", aria: { hidden: "true" } }, ...given.map(([label]) => make("small", { textContent: label }))));
}
function chartOf({ periods, statements }) {
    const lines = Object.values(statements).flat(), row = ["Revenue", "Total Assets", "Operating Cash Flow"].map((name) => lines.find((one) => one.name === name)).find(Boolean);
    return row ? bars(row.name, periods.map(({ ends, covers }, at) => ({ label: covers ? `To ${month(ends)}` : month(ends), values: [row.values[at]], ...(covers && { how: "pale" }) })).filter((one) => one.values[0] !== null), [row.name], (value) => short(value, row.unit)) : null;
}

const SIGN = { ">": "over", "<": "under", ">=": "at least", "<=": "at most" }, ruleOf = (text) => { const [, name, sign, value] = text.trim().match(/^(\w+)\s*([<>]=?)\s*(.+)$/) ?? []; return name ? { name, sign, value } : null; };
const inWords = (rules) => String(rules).split(",").map(ruleOf).filter(Boolean).map(({ name, sign, value }) => `${said(name).toLowerCase()} ${SIGN[sign]} ${/[KMBT]$/i.test(value) ? "$" : ""}${value}`).join(", ").replace(/, ([^,]*)$/, " and $1");

const JOBS = { OFCR: "Officer", PROD: "Product", DSG: "Design", INN: "Innovation", SVP: "Senior Vice President", EVP: "Executive Vice President", VP: "Vice President", CFO: "Chief Financial Officer", CEO: "Chief Executive Officer", COO: "Chief Operating Officer" };
/** An investor's name without its legal form. */
const firm = (name) => name.replace(/,? (L\.?L\.?C\.?|L\.?L\.?P\.?|L\.? ?P\.?|Inc\.?|Corp\.?|Corporation|Ltd\.?|AG|SE)$/i, "");
/** The SEC has family names first. A comma says so, except where the family name may have two words, and for firms. */
const surname = (name) => { const [first, ...rest] = name.split(" "); return !rest.length || name.includes(",") || /^(van|von|de|del|della|der|di|da|la|le|st\.?|mc|el|al)$/i.test(first) || /\b(llc|l\.?p\.?|inc|trust|funds?|partners|capital|holdings?|ltd|corp|group|management|foundation|company|co|bank|s\.?a\.?|plc)\b\.?/i.test(name) ? name : `${first}, ${rest.join(" ")}`; };
/** What an insider is at the company, without the short forms of the SEC's reports. */
const job = (text) => { const whole = text.replace(/^(EVP|SVP|VP): (?=C|Chief)/, "").replace(/[A-Z]{2,}/g, (word) => JOBS[word] ?? word).replace(/,(?=\S)/g, ", ").replace(/(\w)&(\w)/g, "$1 & $2"); return whole === whole.toUpperCase() && whole.length > 5 ? whole.toLowerCase().replace(/\b[a-z]/g, (letter) => letter.toUpperCase()) : whole; };

const SHOW = {
    figures(found, today) {
        const missing = found.companies.filter((one) => one.missing), [one] = found.companies, out = {};
        if (!one.values && found.companies.length === 1) return { says: [one.missing] };
        if (found.companies.length > 1) {
            out.body = compared(found);
            const { column, best } = out.body.first;
            out.says = [...(best.length ? [`In ${column}, `, ...best.flatMap(({ figure, name, text }, at) => [at ? (at === best.length - 1 ? " and " : ", ") : "", bold(name), ` had the highest ${said(figure).toLowerCase()} (${text})`]), "."] : []), ...missing.map((each) => ` ${each.missing}`)];
            out.body = out.body.node; out.means = "Bold is the highest of these companies. Their years can end in different months.";
            return out;
        }
        const names = Object.keys(one.values), rows = [], then = today?.companies[0];
        const size = (value, first) => Math.abs(value / first - 1), differs = (name, value, first) => first !== null && value !== null && written(name, value, one.currency) !== written(name, first, one.currency) && size(value, first) > .01;
        let moved = null; // the figure that moved most
        for (const name of names) {
            const now = then && one.periods.map((period) => { const at = then.periods.findIndex((other) => other.ends === period.ends); return at < 0 ? null : then.values[name][at]; });
            const isAny = now?.some((value, at) => one.values[name][at] !== null && value !== null && differs(name, value, one.values[name][at]));
            rows.push({ className: then ? "then" : "", cells: [said(name), ...one.values[name].map((value) => written(name, value, one.currency))] });
            if (!isAny) continue;
            rows.push({ className: "today", cells: ["Today", ...now.map((value, at) => { const first = one.values[name][at], text = written(name, value, one.currency), isMoved = differs(name, value, first); if (isMoved && (!moved || size(value, first) > size(moved.value, moved.first))) moved = { name, at, first, value, now }; if (isMoved) rows.at(-1).cells[at + 1] = { text: written(name, first, one.currency), className: "moved" }; return text; })] });
        }
        if (moved) out.chart = bars(said(moved.name), one.periods.map(({ ends }, at) => ({ label: month(ends), values: [one.values[moved.name][at], moved.now[at]] })), [`On ${day(state.asked.as_of)}`, "Today"], (value) => written(moved.name, value, one.currency));
        out.body = table([then ? `On ${day(state.asked.as_of)}` : one.currency === "USD" ? "US Dollars" : one.currency, ...headsOf(one.periods)], rows, { years: true });
        out.company = one.company;
        const [newest] = one.periods;
        out.says = !then ? [`${said(names[0])} was `, bold(written(names[0], one.values[names[0]][0], one.currency)), ` in the ${newest.covers ? "12 months" : state.asked.period === "quarter" ? "quarter" : "year"} to ${day(newest.ends)}, by the report of ${day(newest.filed)}.`]
            : moved ? [`On ${day(state.asked.as_of)}, ${said(moved.name).toLowerCase()} for the ${state.asked.period === "quarter" ? "quarter" : "year"} to ${month(one.periods[moved.at].ends)} stood at `, bold(written(moved.name, moved.first, one.currency)), ". Today's ", bold(written(moved.name, moved.value, one.currency)), " wasn't known then."]
            : [`Nothing that ${one.company.name} had reported by ${day(state.asked.as_of)} for these years has moved by more than 1% since.`];
        return out;
    },
    statement(found) {
        const rows = Object.entries(found.statements).flatMap(([name, lines]) => [{ className: "part", cells: [name, ...found.periods.map(() => "")] }, ...lines.map((line) => ({ className: TOTALS.has(line.name) ? "total" : "", cells: [PLAIN[line.name] ?? line.name, ...line.values.map((value, at) => { const first = line.first_reported?.[found.periods[at].ends]; return { text: short(value, line.unit), className: first === undefined ? "" : "moved", ...(first !== undefined && { title: `First reported: ${short(first, line.unit)}` }) }; })] }))]);
        return { company: found.company, chart: chartOf(found), says: [...headline(found)], body: table([found.currency === "USD" ? "US Dollars" : found.currency, ...headsOf(found.periods)], rows, { years: true }) };
    },
    what_changed(found) {
        const largest = found.changes.filter((one) => one.change !== null && one.figure === "Revenue").sort((one, other) => Math.abs(other.change) - Math.abs(one.change))[0];
        return { company: found.company, says: found.changed_figures ? [bold(many(found.changed_figures, "yearly figure")), " moved by more than 1% after they were first reported.", ...(largest ? [` Revenue for the year to ${month(largest.year_ended)} went from ${short(largest.first_reported, found.currency)} to ${short(largest.now, found.currency)}.`] : [])] : ["No yearly figure moved by more than 1% after it was first reported."],
            means: "A change is no proof of a mistake. Companies also restate the past when they sell a business or a rule changes.",
            body: found.changes.length ? table(["Largest Change First", "First Reported", "Now", "Change", "Changed By the Report Of"], found.changes.flatMap((one, at) => [...(one.year_ended === found.changes[at - 1]?.year_ended ? [] : [{ className: "part", cells: [`Year to ${month(one.year_ended)}`, "", "", "", ""] }]), [PLAIN[one.figure] ?? one.figure, short(one.first_reported, found.currency), { node: link(one.report, short(one.now, found.currency)), title: "Open the report that changed it" }, signed(one.change), day(one.changed_by_report_of)]]), { wide: [4] }) : null };
    },
    sales_by_part(found) {
        const parts = [["by_product", "What It Sells"], ["by_business", "Business Segments"], ["by_place", "Where It Sells"]].filter(([key]) => found[key]), [first] = found[parts[0][0]];
        return { company: found.company, says: [`In the year to ${day(found.year_ended)}, `, bold(first.name), ` brought in ${percent(first.share, 0)} of ${short(found.total_revenue)}.`], body: table(["US Dollars", "Share of Revenue", "Revenue", "Growth", "Year Before"], parts.flatMap(([key, title]) => [{ className: "part", cells: [title, "", "", "", ""] }, ...found[key].map((one) => [one.name, barred(percent(one.share, 0), one.share), short(one.revenue), signed(one.growth), short(one.year_before)])]), { wide: [4] }) };
    },
    debt_due(found) {
        const due = found.due_by_year, sheet = found.newest_balance_sheet, next = due?.years[0], when = due && day(due.counted_from), rest = due?.total_debt_that_day ? due.total_debt_that_day - (due.later ?? 0) - due.years.reduce((sum, one) => sum + (one.amount ?? 0), 0) : 0, most = Math.max(1, rest, due?.later ?? 0, ...(due?.years ?? []).map((one) => one.amount ?? 0));
        const then = due?.years[1], isPast = next && next.year_ends <= new Date().toISOString().slice(0, 10) && then?.amount != null && next.amount !== null; // a year after the report its first year is over
        return { company: found.company, says: due?.later > .5 * due?.total_debt_that_day && next?.amount != null ? [bold(short(due.later)), ` of the ${short(due.total_debt_that_day)} it owed on ${when} comes due after ${day(due.years.at(-1).year_ends)}. In the year to ${day((isPast ? then : next).year_ends)} it is ${short((isPast ? then : next).amount)}.`] : isPast ? [bold(short(then.amount)), ` of the ${short(due.total_debt_that_day)} it owed on ${when} comes due in the year to ${day(then.year_ends)}, after ${short(next.amount)} in the year before.`] : next && next.amount !== null ? [bold(short(next.amount)), ` of the ${short(due.total_debt_that_day)} it owed on ${when} comes due by ${day(next.year_ends)}.`, sheet?.cash ? ` It had ${short(sheet.cash)} in cash on ${day(sheet.day)}.` : ""] : [`Debt due within a year on ${day(sheet?.day)}: `, bold(short(sheet?.debt_due_within_a_year)), "."],
            body: due ? table(["Due in the Year To", "Loans and Bonds"], [...due.years.map((one) => [day(one.year_ends), barred(short(one.amount), one.amount / most)]), ...(due.later === null ? [] : [["Later", barred(short(due.later), due.later / most)]]), ...(rest > 0.01 * due.total_debt_that_day ? [[due.later === null ? "Later or not stated" : "No year stated", barred(short(rest), rest / most, "pale")]] : []), { className: "total", cells: [`Total debt on ${when}`, { node: link(due.report, short(due.total_debt_that_day)) }] }]) : null };
    },
    insider_trades: (found) => ({ company: found.company, says: found.trades ? [`Insiders sold `, bold(found.sold_usd ? short(found.sold_usd) : "nothing"), ` and bought `, bold(found.bought_usd ? short(found.bought_usd) : "nothing"), ` in ${many(found.trades, "trade")} of the six months to ${day(found.covers.slice(-10))}.`] : [`No purchase or sale by insiders was found in the six months to ${day(found.covers.slice(-10))}.`],
        body: found.rows.length ? table(["Insider", "Trade", "Value", "Shares", "Price"], found.rows.map((one) => [under(surname(one.insider), job(one.position ?? "")), { node: under(one.kind === "buy" ? "Bought" : "Sold", day(one.date)) }, short(one.value_usd), one.shares.toLocaleString("en-US"), short(one.price, "USD per share")]), { wide: [3, 4] }) : null }),
    big_investors(found) {
        const [one] = found.shares_of, { quarters_ended: quarters, held_by_all_large_investors: all } = one, [first] = one.largest;
        return { company: found.company, says: [bold(firm(first.investor)), " held the most, ", bold(percent(first.share_of_the_company[0])), ` of the company, on ${day(quarters[0])}.`, ...(all[0] === null ? [] : [` All large investors together held ${percent(all[0], 0)}.`])],
            body: table(["Share of the Company", ...quarters.map(month)], [...one.largest.map((each) => [link(each.reports, firm(each.investor)), ...each.share_of_the_company.map((value) => percent(value))]), { className: "total", cells: ["All Large Investors", ...all.map((value) => percent(value))] }, ["Investors That Report", ...one.investors_that_report.map((value) => value?.toLocaleString("en-US") ?? "n/a")]], { years: true }) };
    },
    filings: (found) => ({ company: found.company, says: found.filings.length ? [`The newest of ${many(found.found, "filing")} is a `, bold(title(found.filings[0].kind)), ` from ${day(found.filings[0].filed)}.`] : ["No filing fits."], ...(found.up_to && { means: `Announcements are in up to ${day(found.up_to)}. Yearly and quarterly reports can be newer.` }), body: found.filings.length ? table(["Filing", "Filed"], found.filings.map((one) => [{ node: make("span", {}, link(one.link, title(one.kind)), /report/.test(one.kind) && one.about ? ` to ${month(one.about)}` : "", one.amended && !one.kind.endsWith("corrected") ? " (Amended)" : "", one.also_about ? make("small", { textContent: `Also: ${title(one.also_about.toLowerCase())}` }) : null) }, day(one.filed)])) : null }),
    own_forecasts(found) {
        const kept = found.yearly_sales_forecasts, change = found.newest_change?.[0], rows = kept?.rows.map((one) => [month(one.year_ended), one.came_out ? { node: make("span", { className: `da-tag ${one.came_out}`, textContent: title(one.came_out) }) } : "n/a", exact(one.result), one.low === one.high ? exact(one.low) : { node: make("span", {}, nowrap(exact(one.low)), " ", nowrap(`to ${exact(one.high)}`)), className: "da-range" }, link(one.report, day(one.said_on))]);
        return { company: found.company, says: [...(kept ? ["Sales came out ", bold(`above its own forecast in ${kept.above} of ${many(kept.years, "year")}`), `, inside in ${kept.inside} and below in ${kept.below}.`] : []), ...(change ? [` Newest change, ${day(change.changed_on)}: ${change.about.toLowerCase()} for ${change.for} from ${change.was} to ${change.is}.`] : [])], body: rows ? table(["Year Ended", "Outcome", "Result", "Its Forecast", "Forecast Given"], rows, { wide: [4] }) : null };
    },
    search_by_figures(found) {
        const names = Object.keys(found.companies[0] ?? {}).filter((key) => !["name", "ticker", "sec_number", "year_ended"].includes(key));
        const [first, second, third] = found.companies.map((one) => one.name), by = found.sorted_by.split(",")[0];
        return { says: [bold(many(found.fit, "company", "companies")), found.fit === 1 ? " fits" : " fit", ...(third ? [`. The highest ${said(by).toLowerCase()}: ${first}, ${second} and ${third}.`] : ["."])], means: `${found.looked_at.toLocaleString("en-US")} companies were looked at. ${found.left_out_as_a_figure_is_unknown.toLocaleString("en-US")} of them couldn't be judged, because a figure is unknown. This is a filter of past figures, not a list of stocks to buy.`, body: found.companies.length ? table(["Company and Year", ...names.map(said)], found.companies.map((one) => [under(one.name, `${one.ticker ? `${one.ticker} ` : ""}${month(one.year_ended)}`.replaceAll(" ", "\u00a0")), ...names.map((name) => (name === "years_of_history" ? one[name] : written(name.replace("_5_years", ""), one[name], "USD")))])) : null };
    },
    after_a_warning(found) {
        const [worst] = found.warnings, none = found.warnings.find((one) => one.warning.startsWith("none"));
        return { says: [`The most serious warning is that a company ${worst.warning}: `, bold(`${Math.round(worst.rate * 100)} of 100 such companies`), ` were bankrupt within two years. Without any warning it was ${(none.rate * 100).toFixed(1)} of 100.`], means: `Warnings of ${found.years}, companies with ${found.companies}. A rate describes past groups. It is not the chance that one company goes bankrupt.`, body: table(["Warning Given to the SEC", "Bankrupt per 100", "Likely Range"], found.warnings.map((one) => [under(one.warning[0].toUpperCase() + one.warning.slice(1), `${one.went_bankrupt.toLocaleString("en-US")} of ${one.cases.toLocaleString("en-US")} cases`), barred((one.rate * 100).toFixed(1), one.rate / worst.rate), one.too_few_to_rely_on ? "too few to say" : `${(one.likely_range[0] * 100).toFixed(1)} to ${(one.likely_range[1] * 100).toFixed(1)}`])) };
    },
    treasury_rates(found) {
        const lengths = ["3 months", "2 years", "10 years", "30 years"], at = found.columns.indexOf("10 years"), [newest] = found.rows;
        return { says: ["The ten-year rate of the US government was ", bold(`${newest[at].toFixed(2)}%`), ` on ${day(newest[0])}.`], chart: line(`Rate by Length of Loan, ${day(newest[0])}`, ["3 months", "1 year", "2 years", "5 years", "10 years", "20 years", "30 years"].map((one) => [one.replace(/ months?/, "M").replace(/ years?/, "Y"), newest[found.columns.indexOf(one)]]), (value) => `${value.toFixed(2)}%`), body: table(["Day", ...lengths.map(title)], found.rows.map((row) => [{ node: nowrap(day(row[0])) }, ...lengths.map((one) => row[found.columns.indexOf(one)]).map((value) => (value === null ? "n/a" : `${value.toFixed(2)}%`))]), { wide: [2] }) };
    },
    find_company: (found) => ({ says: [bold(many(found.found, "company", "companies")), " found, with former names and companies that are gone."], body: table(["Company", "Ticker", "SEC Number", "Years", "Before"], found.companies.map((one) => [one.name, one.ticker ?? "n/a", one.sec_number, one.years, one.former_names?.join(", ") ?? ""]), { wordy: [4] }) }),
};

// ---------------------------------------------------------------- the questions, as a person picks them

const COMPANY = "company", QUESTIONS = [
    { name: "figures", title: "Then and Now", group: "Figures", fields: ["companies", "names", "span", "as_of"], start: { companies: "GE", names: "revenue,net_income,operating_cash_flow,debt", period: "year", count: 5, as_of: "2023-06-01" } },
    { name: "figures", title: "Compare", long: "Side by Side", group: "Figures", key: "compare", fields: ["companies", "names", "span"], start: { companies: "NKE, AAPL, MSFT", names: "revenue_growth,operating_margin,return_on_equity", period: "year", count: 5 } },
    { name: "statement", title: "Statements", group: "Figures", fields: [COMPANY, "statement", "span", "as_of"], start: { company: "NKE", statement: "income", period: "year", count: 5 } },
    { name: "what_changed", title: "Restated", group: "Figures", fields: [COMPANY], start: { company: "GE", count: 15 } },
    { name: "sales_by_part", title: "Sales Split", group: "Business", fields: [COMPANY], start: { company: "AAPL" } },
    { name: "debt_due", title: "Debt Due", group: "Business", fields: [COMPANY], start: { company: "NKE" } },
    { name: "insider_trades", title: "Insiders", group: "Owners", fields: [COMPANY], start: { company: "NKE", count: 15 } },
    { name: "big_investors", title: "Big Investors", group: "Owners", fields: [COMPANY], start: { company: "NKE", count: 5 } },
    { name: "filings", title: "Filings", group: "Business", fields: [COMPANY], start: { company: "NKE", count: 15 } },
    { name: "own_forecasts", title: "Forecasts", group: "Business", fields: [COMPANY], start: { company: "A" } },
    { name: "search_by_figures", title: "Find Companies", long: "Companies That Fit", group: "Market", fields: ["rules"], start: { rules: "revenue > 10B,operating_margin >= 25%,revenue_growth >= 10%", count: 15 } },
    { name: "after_a_warning", title: "After a Warning", long: "What Happened After a Warning", group: "Market", fields: [], start: {} },
    { name: "treasury_rates", title: "Interest Rates", long: "What the US Government Pays to Borrow", group: "Market", fields: ["since"], start: { count: 12 } },
];
const SPANS = [["year", 5], ["year", 10], ["year", 20], ["quarter", 8], ["quarter", 20]];
const keyOf = (one) => one.key ?? one.name;
const state = { question: QUESTIONS[0], asked: { ...QUESTIONS[0].start }, tab: "table", turn: 0 };
const LABELS = { company: "Company or Ticker", companies: "Companies or Tickers", names: "Figures", span: "Time", as_of: "As Known On", since: "From", statement: "Statement", rules: "Filters" };

/** A box to type a company in, with what fits below it. With several, it helps with the last one. */
function companyBox(key) {
    const several = key === "companies", results = make("ul", { className: "da-found", id: "da-found", hidden: true, aria: { role: "listbox", label: "Companies" } });
    const input = make("input", { name: key, value: String(state.asked[key] ?? "").replace(/,\s*/g, ", "), autocomplete: "off", spellcheck: false, aria: { role: "combobox", expanded: "false", controls: "da-found", autocomplete: "list" } });
    let rows = [], on = 0, timer = 0, turn = 0;
    const shut = () => { results.hidden = true; input.setAttribute("aria-expanded", "false"); }, parts = () => (several ? input.value.split(",") : [input.value]);
    const mark = (at) => { on = at; [...results.children].forEach((one, n) => one.setAttribute("aria-selected", n === at)); };
    const pick = (at) => { const one = rows[at]; input.value = [...parts().slice(0, -1).map((text) => text.trim()), one.ticker ?? String(one.sec_number)].join(", "); shut(); };
    input.addEventListener("input", () => {
        clearTimeout(timer);
        const text = parts().at(-1).trim(), mine = turn += 1;
        if (!text) return shut();
        timer = setTimeout(async () => {
            const found = await get(`ask/${addressOf("find_company", { search: text, count: 6 })}`).catch(() => null);
            if (mine !== turn || !found || document.activeElement !== input) return;
            rows = found.companies;
            results.replaceChildren(...rows.map((one, at) => make("li", { aria: { role: "option", selected: "false" }, onmousemove: () => mark(at), onpointerdown: (event) => { event.preventDefault(); pick(at); } }, one.name, make("small", { textContent: one.ticker ?? "No longer listed" }))));
            results.hidden = !rows.length; input.setAttribute("aria-expanded", String(rows.length > 0)); if (rows.length) mark(0);
        }, 160);
    });
    input.addEventListener("keydown", (event) => { if (results.hidden) return; if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); mark((on + (event.key === "ArrowDown" ? 1 : rows.length - 1)) % rows.length); } else if (event.key === "Enter") { event.preventDefault(); pick(on); } else if (event.key === "Escape") shut(); });
    input.addEventListener("blur", shut);
    return make("div", { className: "da-field da-wide" }, make("label", {}, LABELS[several && keyOf(state.question) === "compare" ? "companies" : "company"], input), results);
}

function choices(key, options, now = state.asked[key]) {
    const box = make("select", { name: key }, ...options.map(([value, text]) => make("option", { value, textContent: text })));
    box.value = now; if (box.selectedIndex < 0) box.selectedIndex = 0;
    return make("label", {}, LABELS[key], arrowed(box));
}

/** The last line of an opened box: Clear, where that makes sense, and Done, which asks. */
const finished = (clear) => make("div", { className: "da-done" }, clear ? make("button", { type: "button", className: "button plain", textContent: "Clear", onclick: clear }) : null, make("button", { type: "submit", className: "button", textContent: "Done" }));

function figuresBox(all) {
    const chosen = new Set(String(state.asked.names).split(",")), now = make("span", {}), tell = () => { now.textContent = chosen.size === 1 ? said([...chosen][0]) : `${chosen.size} chosen`; };
    const hidden = make("input", { type: "hidden", name: "names", value: state.asked.names });
    tell();
    const box = make("details", { className: "da-pick" }, make("summary", {}, now, icon("expand_more")), make("div", {}, ...all.map((name) => make("label", {}, make("input", { type: "checkbox", checked: chosen.has(name), onchange: ({ target }) => { if (target.checked) chosen.add(name); else chosen.delete(name); hidden.value = [...chosen].join(","); tell(); } }), said(name))), finished(() => { chosen.clear(); box.querySelectorAll("input").forEach((one) => { one.checked = false; }); tell(); })));
    document.addEventListener("pointerdown", (event) => { if (!box.contains(event.target)) box.open = false; });
    return make("div", { className: "da-field" }, LABELS.names, box, hidden);
}

/** Up to four rules, each a figure, a sign and a number. */
function rulesBox() {
    const hidden = make("input", { type: "hidden", name: "rules", value: state.asked.rules }), now = make("span", {}), given = String(state.asked.rules).split(",").map(ruleOf).filter(Boolean);
    const rows = [0, 1, 2, 3].map((at) => {
        const { name = "", sign = ">=", value = "" } = given[at] ?? {}, one = (tag, label, more) => make(tag, { onchange: tell, oninput: tell, aria: { label: `${label} ${at + 1}` }, ...more });
        const figure = one("select", "Figure"), way = one("select", "Sign"), number = one("input", "Number", { value, placeholder: "20%", autocomplete: "off" });
        figure.append(make("option", { value: "", textContent: "No rule" }), ...ruleNames.map((key) => make("option", { value: key, textContent: key === "years_of_history" ? "Years of History" : said(key) })));
        way.append(...Object.entries(SIGN).reverse().map(([key, words]) => make("option", { value: key, textContent: { ">=": "≥", "<=": "≤" }[key] ?? key, ariaLabel: words })));
        figure.value = name; way.value = sign;
        return Object.assign(make("div", { className: "da-rule" }, arrowed(figure), arrowed(way), number), { rule: [figure, way, number] });
    });
    function tell() { const all = rows.map((row) => row.rule.map((one) => one.value.trim())).filter(([name, , value]) => name && value).map(([name, sign, value]) => `${name} ${sign} ${value.replaceAll(",", "")}`); hidden.value = all.join(","); const words = inWords(hidden.value); now.textContent = words ? words[0].toUpperCase() + words.slice(1) : "Choose a rule"; }
    tell();
    const box = make("details", { className: "da-pick" }, make("summary", {}, now, icon("expand_more")), make("div", { className: "da-rules" }, ...rows, finished()));
    document.addEventListener("pointerdown", (event) => { if (!box.contains(event.target)) box.open = false; });
    return make("div", { className: "da-field da-wide da-long" }, LABELS.rules, box, hidden);
}

/** A day, or what it means to give none. */
function dayBox(key, none, about = {}) {
    const input = make("input", { type: "date", name: key, value: state.asked[key] ?? "", ...about }), box = make("span", { className: "da-date" }, input, make("span", { textContent: none, aria: { hidden: "true" } })), tell = () => box.classList.toggle("empty", !input.value);
    input.addEventListener("input", tell); tell();
    return make("label", {}, LABELS[key], box);
}

/** The further choices in a few words, for phones, where the boxes themselves are folded. */
function setNow() {
    const { fields } = state.question, { names, period, count, as_of, since, statement } = state.asked, how = String(names).split(",").length;
    return [fields.includes("statement") && { income: "Income", balance: "Balance", cash: "Cash Flow", all: "All" }[statement || "income"], fields.includes("names") && `${how} ${how === 1 ? "Figure" : "Figures"}`, fields.includes("span") && `${count} ${period === "quarter" ? "Quarters" : "Years"}`, fields.includes("as_of") && (as_of ? `Known on ${day(as_of)}` : "Known Today"), fields.includes("since") && (since ? `From ${day(since)}` : "Earliest")].filter(Boolean).join(" · ");
}

function form(names) {
    const fields = {
        company: () => companyBox("company"), companies: () => companyBox("companies"), names: () => figuresBox(names), span: () => choices("span", SPANS.map(([period, count]) => [`${period} ${count}`, `${count} ${period === "year" ? "Years" : "Quarters"}`]), `${state.asked.period} ${state.asked.count}`),
        statement: () => choices("statement", [["income", "Income"], ["balance", "Balance"], ["cash", "Cash Flow"], ["all", "All"]]), rules: () => rulesBox(),
        as_of: () => dayBox("as_of", "Today", { min: "2009-01-01", max: new Date().toISOString().slice(0, 10) }), since: () => dayBox("since", "Earliest"),
    };
    if (!state.question.fields.length) return null;
    return make("form", { className: `da-form da-form-${state.question.fields.length}`, onsubmit: (event) => { event.preventDefault(); event.target.querySelectorAll("details").forEach((one) => { one.open = false; }); const { span, ...rest } = Object.fromEntries(new FormData(event.target)); state.asked = { ...state.asked, ...rest, ...(span && { period: span.split(" ")[0], count: Number(span.split(" ")[1]) }) }; ask(true); } }, ...state.question.fields.map((name) => fields[name]()), state.question.fields.length > 1 ? make("button", { type: "button", className: "button plain da-options", aria: { expanded: "false" }, onclick: ({ currentTarget }) => { currentTarget.setAttribute("aria-expanded", String(currentTarget.form.classList.toggle("open"))); } }, make("span", { textContent: setNow() }), icon("expand_more")) : null, make("button", { type: "submit", className: "button da-ask", textContent: "Ask" }));
}

// ---------------------------------------------------------------- asking

const groups = make("div", { className: "da-tabs da-groups", aria: { role: "tablist", label: "What to ask about" } });
const place = make("div", {}), choose = make("div", { className: "da-pills", aria: { role: "group", label: "Question" } }), fieldsAt = make("div", {});
let figureNames = [], ruleNames = [], isStyled = false;

/** The answer as text, its names darker than its values, which the eye looks for first. */
const colored = (raw) => raw.split(/("(?:[^"\\]|\\.)*"(?=:))/).map((part, at) => (at % 2 ? make("i", { textContent: part }) : part));

/** A button that copies a text and says so. */
const copier = (title_, text) => { const copy = make("button", { type: "button", className: "button", textContent: title_, onclick: async () => { const isDone = await navigator.clipboard.writeText(text).then(() => true, () => false); copy.textContent = isDone ? "Copied" : "Not Copied"; setTimeout(() => { copy.textContent = title_; }, 2000); } }); return copy; };

/** An answer as a person reads it: {says, company, read}. again asks once more for that many rows. */
function answered(name, found, today, again) {
    const { says, body, company, chart, means } = SHOW[name](found, today);
    const seenMoved = Boolean(body?.querySelector(".moved")), notes = [...(found.notes ?? []).filter((note) => !note.startsWith("null") && !/^kind:|worked_out_by_us|from_a_later_report|first_reported:|changed_later_undated:/.test(note)), ...(seenMoved ? ["Yellow: a later report moved it by more than 1%."] : []), ...(body?.textContent.includes("n/a") ? ["n/a means unknown, never zero."] : [])].filter((note) => !means?.includes(note) && !note.startsWith("Announcements after") && (!/is null|^null/.test(note) || body?.textContent.includes("n/a"))).join(" ").replace("changed_by_report_of is null", "The report is n/a").replaceAll("null", "n/a").replace(/(^|\. )n\/a where/, "$1n/a where");
    const total = found.fit ?? found.changed_figures ?? found.found ?? found.trades ?? 0, shown = found.shares_of ? 0 : (found.changes ?? found.filings ?? found.rows ?? found.companies ?? []).length, most = Math.min(200, total);
    const more = total > shown && shown ? make("div", { className: "da-more" }, make("span", { textContent: `Showing ${shown} of ${total.toLocaleString("en-US")}` }), shown < most ? make("button", { type: "button", className: "button", textContent: total > most ? `Show ${most}` : `Show All ${most}`, onclick: () => again(most) }) : null) : null;
    return { says, company, read: [chart, body?.classList.contains("da-years") ? make("p", { className: "da-swipe", textContent: state.asked.period === "quarter" || found.shares_of ? "Swipe for older quarters" : "Swipe for older years" }) : null, body, more, means ? make("p", { className: "da-means", textContent: means }) : null, make("p", { className: "da-source" }, `${notes} Source: `, link(found.filings?.startsWith ? found.filings : found.all_filings, found.source), found.files_made ? `, collected ${day(found.files_made)}.` : ".")] };
}

function show(found, today) {
    const { says, company, read } = answered(state.question.name, found, today, (count) => { state.asked = { ...state.asked, count }; ask(true); }), address = addressOf(state.question.name, state.asked), raw = JSON.stringify(found, null, 2);
    const views = {
        table: make("div", { className: "da-view" }, make("h3", { className: "da-title", textContent: "Answer" }), ...read),
        raw: make("div", { className: "da-view" }, make("h3", { className: "da-title", textContent: "What the Program Gets" }), make("div", { className: "da-code" }, make("div", { className: "da-asked" }, make("code", {}, make("b", { textContent: "GET " }), ...`/data/ask/${address.replaceAll("%3E", ">").replaceAll("%3C", "<").replaceAll("%3D", "=").replaceAll("%25", "%").replaceAll("+", " ")}`.split(/(?<=[?&,])/).flatMap((part) => [part, make("wbr")])), make("div", {}, copier("Copy Request", `https://bullarrow.com/data/ask/${address}`), copier("Copy Answer", raw))), make("pre", { className: "da-raw", tabIndex: 0 }, ...colored(raw)))),
    };
    const seen = make("div", { className: "da-both", id: "da-answer" }, views.table, views.raw), tabs = make("div", { className: "da-tabs", aria: { role: "tablist", label: "Answer" } }); // tabs only show where both don't fit beside each other
    const draw = () => { [...tabs.children].forEach((one) => one.setAttribute("aria-selected", String(one.dataset.tab === state.tab))); seen.dataset.open = state.tab; };
    tabs.append(...[["table", "Answer"], ["raw", "What the Program Gets"]].map(([key, title]) => make("button", { type: "button", textContent: title, data: { tab: key }, aria: { role: "tab", controls: "da-answer" }, onclick: () => { state.tab = key; draw(); } })));
    place.replaceChildren(block(make("div", { className: "da-head" }, company ? face(company) : null, make("h2", { className: "block-title", textContent: company ? `${company.name}${company.ticker ? ` (${company.ticker})` : ""}` : state.question.long ?? state.question.title })), make("p", { className: "da-says", aria: { live: "polite" } }, ...says), tabs, seen));
    draw();
}

async function ask(isNew) {
    const mine = state.turn += 1, { name } = state.question, path = addressOf(name, state.asked);
    if (isNew) history.pushState(null, "", `?${new URLSearchParams({ view: "connect", question: keyOf(state.question), ...Object.fromEntries(Object.entries(state.asked).filter(([, value]) => value !== "")) })}`);
    if (!place.childElementCount) place.replaceChildren(block(make("div", { className: "da-wait", textContent: "Asking" })));
    place.style.opacity = .55;
    try {
        const isThen = name === "figures" && state.asked.as_of, [found, today] = await Promise.all([get(`ask/${path}`), isThen ? get(`ask/${addressOf(name, { ...state.asked, as_of: "", count: state.asked.period === "quarter" ? 80 : 30 })}`) : null]);
        if (mine === state.turn) show(found, found.companies?.length === 1 ? today : null);
    } catch (error) { if (mine === state.turn) place.replaceChildren(block(make("div", { className: "da-wait", textContent: error.message }))); } finally { if (mine === state.turn) place.style.opacity = ""; }
}

function choice(one, asked, isNew) {
    state.question = one; state.asked = { ...one.start, ...asked };
    [...groups.children].forEach((tab) => tab.setAttribute("aria-selected", String(tab.textContent === one.group)));
    choose.replaceChildren(...QUESTIONS.filter((each) => each.group === one.group).map((each) => make("button", { type: "button", className: "da-pill", textContent: each.title, aria: { pressed: String(each === one) }, onclick: () => { choice(each, keep(each), true); choose.querySelector("[aria-pressed=true]")?.focus({ preventScroll: true }); } })));
    const on = choose.querySelector("[aria-pressed=true]"); choose.scrollLeft = on.offsetLeft + on.offsetWidth > choose.offsetLeft + choose.clientWidth - 24 ? choose.scrollWidth : 0;
    fieldsAt.replaceChildren(...[form(figureNames)].filter(Boolean)); fieldsAt.hidden = !one.fields.length; choose.hidden = choose.childElementCount < 2;
    return ask(isNew);
}
/** The company that somebody has typed stays when they ask something else about it. */
const typed = () => String(state.asked.company ?? state.asked.companies ?? "").split(",")[0], isOwn = () => typed() && typed() !== String(state.question.start.company ?? state.question.start.companies ?? "").split(",")[0];
let ownCompany = "";
function keep(next) { if (isOwn()) ownCompany = typed(); return ownCompany && next.fields.includes(COMPANY) ? { company: ownCompany } : ownCompany && next.fields.includes("companies") && next.key !== "compare" ? { companies: ownCompany } : {}; }

function fromAddress() {
    const { question, view, company, ...asked } = Object.fromEntries(new URLSearchParams(location.search)), one = QUESTIONS.find((each) => keyOf(each) === question) ?? QUESTIONS[0];
    return choice(one, question ? { ...Object.fromEntries(Object.keys(one.start).map((key) => [key, ""])), ...asked, ...(company && { company }) } : keep(one), false);
}

function whatIsIn(found) {
    const { companies, beside_the_statements: more, up_to: until } = found, count = (value) => value.toLocaleString("en-US");
    const rows = [["Statements, by year and quarter", count(companies.all), "Since 2007", day(until.statements)], ["Sales by product and place", count(more.sales_by_part), "Newest year", day(found.files_made.rest)], ["Debt due by year", count(more.debt_due), "Newest year", day(until.debt)], ["Trades of insiders", count(more.insider_trades), "Last 6 months", day(until.insiders)],
        ["Big investors", count(more.big_investors), "Last 8 quarters", day(until.owners)], ["Reports and announcements", count(more.filings), "Every kind, with links", day(until.events)], ["Companies' own forecasts", count(more.own_forecasts ?? 0), "And how they came out", day(found.files_made.rest)]];
    return block(make("h2", { className: "block-title", textContent: "What It Holds" }), make("p", { className: "block-note", textContent: `${count(companies.with_ten_years_or_more)} companies have ten years or more, ${companies.others_with_many_that_are_gone > 99 ? `and ${count(companies.others_with_many_that_are_gone)} aren't on BullArrow's list, many because they are gone` : "as first reported and as corrected since"}.` }), table(["Kind", "Companies"], rows.map(([kind, number, from, to]) => [under(kind, `${from}, to ${to}`), number])));
}

function howToConnect(isOpen) {
    const step = (title_, ...text) => make("li", {}, make("b", { textContent: title_ }), ...text), copied = (text) => make("span", { className: "da-address" }, make("code", { textContent: text }), copier("Copy", text));
    const steps = make("ol", { className: "da-steps" },
        isOpen ? step("1. Take your key", "It is the secret named DATA_KEY that you saved on GitHub.") : step("1. Make a key", "Save a secret named DATA_KEY, 24 letters or more, ", link("https://github.com/AyaanSM/Automated-Investment-Screener/settings/secrets/actions/new", "on GitHub"), ", then publish the site."),
        step("2. Give the program this address", "An AI tool takes it as an MCP server. Other programs copy a request below.", copied("https://bullarrow.com/data/mcp")),
        step("3. Send the key each time", "As a header of every request:", copied("Authorization: Bearer KEY")));
    return block(make("h2", { className: "block-title" }, "The Connection", make("span", { className: "da-state", textContent: isOpen ? "Open" : "Preview" })),
        ...(isOpen ? [steps] : [make("p", { className: "block-note", textContent: "Programs can't connect yet. Try every question below and see what a program would get." }), make("details", {}, make("summary", {}, "For Administrators: How to Open It", icon("expand_more")), steps)]));
}

function whatIsNot() {
    return block(make("h2", { className: "block-title", textContent: "What Is Missing" }), make("ul", { className: "da-list" }, ...[["Not here", "Share prices, P/E, market value, analysts' estimates, news, years before 2007 and companies that don't report to the SEC."], ["Why", "Prices and estimates belong to others and need a license first."], ["How fast", "A new report comes with the next daily update, not within seconds."]].map(([name, text]) => make("li", {}, make("b", { textContent: name }), make("span", { textContent: text })))));
}

// ---------------------------------------------------------------- what history.js shows

const style = () => { if (!isStyled) document.head.append(make("style", { textContent: STYLE })); isStyled = true; };

const TOPICS = [["sales_by_part", "Sales Split"], ["debt_due", "Debt Due"], ["big_investors", "Big Investors", { count: 10 }], ["insider_trades", "Insiders", { count: 10 }], ["own_forecasts", "Its Forecasts"], ["filings", "Filings", { count: 10 }]];

/** What else the filings of a company say, a tab for each answer that there is. Null where there is none. */
export async function moreOf(number) {
    style();
    const there = (await Promise.all(TOPICS.map(async ([name, title_, asked]) => ({ name, title_, found: await get(`ask/${addressOf(name, { company: number, ...asked })}`).catch(() => null) })))).filter(({ found }) => found);
    if (!there.some(({ found }) => found.trades !== 0)) return null; // that nobody traded says nothing of a company that is gone
    const tabs = make("div", { className: "da-tabs da-groups", aria: { role: "tablist", label: "What else its filings say" } }), body = make("div", {});
    const draw = ({ name, found }) => { const { says, read } = answered(name, found, null, async (count) => { body.style.opacity = .55; const more = await get(`ask/${addressOf(name, { company: number, count })}`).catch(() => found); body.style.opacity = ""; draw({ name, found: more }); }); body.replaceChildren(...[make("p", { className: "da-says" }, ...says), ...read].filter(Boolean)); };
    tabs.append(...there.map((one, at) => make("button", { type: "button", textContent: one.title_, aria: { role: "tab", selected: String(!at) }, onclick: ({ currentTarget }) => { for (const each of tabs.children) each.setAttribute("aria-selected", String(each === currentTarget)); tabs.scrollTo({ left: (currentTarget.previousElementSibling ?? currentTarget).offsetLeft - tabs.firstChild.offsetLeft, behavior: "smooth" }); draw(one); } })));
    draw(there[0]);
    return Object.assign(block(make("h2", { className: "block-title", textContent: "More From Its Filings" }), tabs, body), { className: "st-key-block_history da-more-of" });
}

/** The view Connect a Program: how to connect, every question to try, and what there is. company: whose page somebody comes from. */
export async function connect(company, back) {
    style();
    const at = make("div", { className: "da-in" }, back, make("div", { className: "da-wait", textContent: "One moment…" }));
    const load = async () => {
        const [{ open, questions }, holds] = await Promise.all([get("questions"), get("ask/coverage")]);
        figureNames = questions.find((one) => one.name === "figures").takes.properties.names.items.enum;
        ruleNames = questions.find((one) => one.name === "search_by_figures").takes.properties.sort.enum;
        state.question = QUESTIONS[0]; state.asked = {}; ownCompany = company;
        groups.replaceChildren(...[...new Set(QUESTIONS.map((one) => one.group))].map((group) => make("button", { type: "button", textContent: group, aria: { role: "tab" }, onclick: () => { const first = QUESTIONS.find((one) => one.group === group); choice(first, keep(first), true); } })));
        place.replaceChildren();
        at.replaceChildren(back, howToConnect(open), make("div", { className: "da-try" }, make("h2", { className: "block-title", textContent: "Try a Question" }), make("div", { className: "da-choose" }, groups, choose), fieldsAt, place), make("div", { className: "da-two" }, whatIsIn(holds), whatIsNot()));
        await fromAddress();
    };
    load().catch((error) => at.replaceChildren(back, block(make("div", { className: "da-wait", textContent: error.message }))));
    return at;
}
