// The Account page. build.py writes it as it is for a visitor who is signed out. For one who is signed in, the page is made here, as
// everything on it is theirs. sign_in.js answers at /sign-in, /sign-out and /account, and tables.js at /account/downloads.
//
// Everything that people typed, such as their names, is set as text and never as HTML.

const $ = (find, from = document) => from.querySelector(find);
const main = $("#page"), { root, base, countries, emails } = window.offherdSite;
const lists = window.offherdSite.lists ? import(window.offherdSite.lists) : null; // what the account keeps
const post = (path) => fetch(root + path, { method: "POST" }).catch(() => null);
const home = (country) => countries?.[country] ?? base; // where a country's pages are

const STYLE = `
.ac {display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; width: 100%;} .ac > section {min-width: 0;}
.ac .block-note {margin-bottom: .6rem;} .ac .block-title + ul {margin-top: .6rem;}
.ac ul {list-style: none; margin: 0; padding: 0;} .ac li {border-top: 1px solid var(--c-line);}
.ac-line {display: flex; align-items: center; justify-content: space-between; gap: .3rem 1rem; padding: .65rem 0; line-height: 1.45;} .ac-line > div {min-width: 0;} .ac-line b {display: block; font-weight: 600;} .ac-line small {display: block; color: var(--c-muted); font-size: var(--small); max-width: 48em;}
.ac .button {flex: none; font-size: var(--text); white-space: nowrap; min-height: 40px;} .ac .ac-small {border: 0; background: none; padding: 0 .1rem; min-height: 32px; text-decoration: underline; text-underline-offset: 3px;} .ac .bad {color: var(--p-cf2b2b, #cf2b2b);} .ac-ask {display: flex; gap: .5rem; flex: none;}
.ac-main {background: var(--c-accent); border-color: var(--c-accent); color: var(--c-surface);}
.ac-end {padding-top: .9rem; border-top: 1px solid var(--c-line); display: flex; align-items: center; justify-content: space-between; gap: .6rem 1rem; flex-wrap: wrap;} .ac-end small  {color: var(--c-muted); font-size: var(--small); line-height: 1.45;} .ac-end small {flex: 1 1 9rem;} .ac-end[hidden] {display: none;}
.ac-tell {margin: .4rem 0 1rem; line-height: 1.5; max-width: 46em;} .ac-tell:last-child {margin-bottom: 0;}
.ac-bar {display: grid; grid-auto-flow: column; gap: 4px; margin: .6rem 0 .5rem;} .ac-bar i {height: 8px; border-radius: 3px; background: var(--c-mark);} .ac-bar i.gone {background: var(--c-line);}
.ac .with > .logo {width: 26px; height: 26px; margin: 0 .6rem 0 0; vertical-align: 0;} .ac .with {display: flex; align-items: center;}
.ac summary {cursor: pointer; font-weight: 600; min-height: 44px; display: flex; align-items: center; justify-content: space-between; list-style: none;} .ac summary::-webkit-details-marker {display: none;} .ac summary small {display: block; font-weight: 400; color: var(--c-muted); font-size: var(--small); line-height: 1.45;} .ac details li:first-child {border-top: 0;} .ac summary {padding: .65rem 0; line-height: 1.45;} .ac summary .icon {font-size: 1.25rem; color: var(--c-muted); transition: transform .15s;} .ac details[open] summary .icon {transform: rotate(180deg);}
.ac details[open] {padding-bottom: 1rem;} .ac details p {margin: 0 0 .8rem; line-height: 1.5;} .ac details label {display: flex; gap: .6rem; align-items: center; min-height: 44px; margin-bottom: .4rem; cursor: pointer;} .ac details input {width: 20px; height: 20px; flex: none; accent-color: var(--c-accent);}
.ac-starts {display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: 1.4rem 3rem; padding: 1rem 0; border-top: 1px solid var(--c-line);} .ac-start {display: flex; flex-direction: column; align-items: flex-start; gap: .8rem; max-width: 34rem;} .ac-start p {margin: 0; line-height: 1.5;} .ac-start .button {margin-top: auto;}
.ac-stopped {margin: 0 0 1rem; padding: .8rem 1rem; border-radius: 12px; background: var(--c-panel); line-height: 1.5;}
.ac-top {display: flex; align-items: stretch; gap: 1.4rem; min-height: 54px; margin: -1.4rem 0 1.4rem; border-bottom: 1px solid var(--c-line); border-image: linear-gradient(var(--c-line), var(--c-line)) 0 0 1 0 / 0 0 1px 0 / 0 100vw;} .ac-top h1 {margin: 0; padding: 0; align-self: center; font-size: 1.2rem; font-weight: 650; letter-spacing: -.02em; line-height: 1.2;}
.ac-top nav {display: flex;} .ac-top a {display: flex; align-items: center; padding: 0 .8rem; font-weight: 600; font-size: var(--text); color: var(--c-muted); text-decoration: none; white-space: nowrap; border-bottom: 2px solid transparent;} .ac-top [aria-current] {color: var(--c-ink); border-color: var(--c-ink);}
.ac[hidden] {display: none;} .ac-two {grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);} .ac-even {grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);} .ac-two > :is(.ac-who, .ac-gone, .emails) {grid-column: 1 / -1;}
.ac > section[class*="st-key-block"] {border-radius: 18px; display: flex; flex-direction: column;}
.ac-who {display: flex; align-items: center; gap: 1.1rem; padding: .2rem 0 .6rem;} .ac-who > div {flex: 1 1 9rem; min-width: 0;} .ac-who h2 {margin: 0; padding: 0; font-size: 1.75rem; font-weight: 700; letter-spacing: -.025em; line-height: 1.2;}
.ac-face {flex: none; width: 64px; height: 64px; border-radius: 50%; display: grid; place-items: center; background: var(--c-accent); color: var(--c-surface); font-size: 1.75rem; font-weight: 600; line-height: 1;}
.ac-who h2, .ac-who p {overflow-wrap: anywhere;} .ac-who p {margin: .2rem 0 0; color: var(--c-muted); font-size: var(--text); line-height: 1.45;}
.ac-body {display: flex; flex-direction: column; flex: 1;} .ac-sums {display: flex; flex-wrap: wrap; gap: 1rem 3rem; margin-top: .9rem;} .ac-worth {font-variant-numeric: tabular-nums; min-height: 5.6rem;} .ac-worth a {color: inherit; text-decoration: none;} .ac-worth small {display: block; color: var(--c-muted); font-size: var(--small);} .ac-worth b {display: block; font-size: 2.875rem; font-weight: 700; letter-spacing: -.04em; line-height: 1.15; white-space: nowrap;} .ac-sums > :nth-child(2) b {color: var(--c-ink);} .ac-worth span {display: block; color: var(--c-muted); font-size: var(--text);} .ac-worth i {font-style: normal; font-weight: 600;} .ac-worth .up {color: var(--c-up);} .ac-worth .down {color: var(--p-cf2b2b, #cf2b2b);}
.st-key-block_tables .ac-worth {margin-top: .9rem;} .ac-worth + ul {margin-top: .8rem;} .ac-start h3 {margin: 0; padding: 0; font-size: var(--text); font-weight: 600;} .ac-two .ac-starts {border: 0; padding-bottom: 0;} .ac-two .ac-start {gap: .4rem;} .ac-start p {margin-bottom: .5rem;}
.ac-logos {display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 1.3rem 0 1.4rem;} .ac-logos .logo {width: 38px; height: 38px; margin: 0; border-radius: 10px; vertical-align: 0;} .ac-logos small {color: var(--c-muted); font-weight: 600;}
.ac-do {display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; margin-top: auto;} .ac-worth + .ac-do {padding-top: 1rem;} .ac-two .ac-line:last-child {padding-bottom: 0;} .ac-also {margin-left: auto; color: inherit; font-size: var(--text); text-underline-offset: 3px;}
.ac-tag {flex: none; border-radius: 6px; padding: .1rem .5rem; background: var(--c-panel); font-size: var(--small); font-weight: 600;}
.ac > section.ac-gone {padding-block: .5rem;} .ac-do p {margin: 0; flex-basis: 100%; line-height: 1.5;} .ac-body .ac-starts {flex: 1;}
@media (max-width: 900px) {.ac-two, .ac-even {grid-template-columns: minmax(0, 1fr);}}
@media (max-width: 640px) {.ac .button, .ac .ac-small {min-height: 44px;} .ac-top {flex-direction: column; gap: 0; margin-top: -.6rem;} .ac-top h1 {align-self: flex-start; padding: .7rem 0 .2rem;} .ac-top nav {height: 46px; margin-left: -.1rem;} .ac-top a {padding: 0 .1rem; margin-right: 1.4rem;} .ac-who {gap: .8rem; flex-wrap: wrap;} .ac-who h2 {font-size: 1.35rem;} .ac-face {width: 48px; height: 48px; font-size: 1.35rem;} .ac-worth b {font-size: 2.5rem;} .ac-logos {gap: 5px; flex-wrap: nowrap;} .ac-logos .logo {width: 36px; height: 36px;} .ac-top ~ .ac-two {margin-top: -.9rem;} .ac-do .button {flex: 1 1 auto; text-align: center;} .ac-also {margin: .2rem 0 0; flex-basis: 100%; min-height: 44px; display: flex; align-items: center;}
.ac-line > .button, .ac-line > .ac-ask {margin: .3rem 0;} .ac-line > .ac-small {margin: 0;} .ac-line {flex-wrap: wrap;} .ac-line > div:first-child {flex: 1 1 10rem;}}`;

const make = (tag, about = {}, ...inside) => { const { data, ...rest } = about, one = Object.assign(document.createElement(tag), rest); Object.assign(one.dataset, data); one.append(...inside.filter((it) => it !== null && it !== undefined)); return one; };
const icon = (name) => { const one = make("span", { className: "icon", textContent: name }); one.setAttribute("aria-hidden", "true"); return one; };
const button = (text, press, about = {}) => make("button", { type: "button", ...about, className: `button ${about.className ?? ""}`, textContent: text, onclick: ({ currentTarget }) => press(currentTarget) });
const logo = (ticker) => make("img", { className: "logo", alt: "", src: `${root}/logos/${ticker.replace(/[^A-Za-z0-9.-]/g, "_")}.webp`, onerror: ({ target }) => target.remove() });
const block = (key, title, ...inside) => make("section", { className: `st-key-block_${key}` }, make("h2", { className: "block-title", textContent: title }), ...inside);
const note = (text) => make("p", { className: "block-note", textContent: text });
const line = (name, about, ...end) => make("li", { className: "ac-line" }, make("div", {}, make("b", { textContent: name }), make("small", { textContent: about })), ...end);
const many = (count, one, more = `${one}s`) => `${count.toLocaleString("en-US")} ${count === 1 ? one : more}`;
const short = (ticker) => ticker.replace(/\.(NS|BO)$/, "");

function say(text) {
    document.querySelectorAll(".toast").forEach((old) => old.remove());
    const box = make("div", { className: "toast", textContent: text });
    box.setAttribute("role", "status");
    document.body.append(box);
    setTimeout(() => box.remove(), 8000);
}

// The button asks once more in its own place, so that nothing opens over the page
function sure(text, yes, press, about = {}) {
    const box = make("div", { className: "ac-ask" }), first = button(text, () => {
        const go = button(yes, () => { box.querySelectorAll("button").forEach((one) => { one.disabled = true; }); press(back); }, { className: about.className ?? "ac-main" });
        box.replaceChildren(go, button("Cancel", back));
        go.focus();
    }, about);
    const back = () => { box.replaceChildren(first); first.focus(); };
    box.append(first);
    return box;
}

// ---------------------------------------------------------------- signing in and out

// Back to the page that the visitor came from, unless that is this one
function back() {
    const from = document.referrer.startsWith(`${location.origin}${root}/`) ? new URL(document.referrer) : null;
    return from && !from.pathname.endsWith("/account") ? from.pathname + from.search : `${base}/`;
}

async function leave(path, failed) {
    if (path !== "/account/delete") await (await lists)?.leave();
    const answer = await post(path);
    if (!answer?.ok) { say(failed); return false; }
    if (path === "/account/delete") (await lists)?.forgetAccount();
    location.href = (await answer.json()).to; // by way of Auth0, which forgets the visitor too
    return true;
}

// ---------------------------------------------------------------- what the account keeps

async function pricesOf(country, tickers) {
    if (!tickers.length) return {};
    if (document.readyState !== "complete") await new Promise((done) => addEventListener("load", done, { once: true })); // site.js comes after this file
    return window.offherdSite.pricesNow(tickers, home(country));
}

const startOf = (title, text, press, page, first) => make("div", { className: "ac-start" }, make("h3", { textContent: title }), make("p", { textContent: text }), make("a", { className: `button ${first ? "ac-main" : ""}`, href: `${base}/${page}`, textContent: press }));

// What all portfolios of a country are worth together, in the words of Home. My Stocks shows each of them
async function showWorth(place, { openAt }, books) {
    const [{ worth }, known] = await Promise.all([import(window.offherdSite.homePortfolio), pricesOf(books[0].country, books.flatMap((one) => one.tickers))]);
    const { worth: value, today, way } = worth(books.flatMap((one) => one.lots), known, books[0].country);
    const india = books[0].country === "in" ? " in India" : "", what = books.length > 1 ? `Your ${books.length} portfolios${india}${books.length < 4 ? `: ${books.map((one) => one.title).join(books.length > 2 ? ", " : " and ")}` : ""}` : `Your portfolio${india}`;
    place.replaceChildren(make("a", { href: `${home(books[0].country)}/portfolio`, onclick: () => openAt(books[0].name, books.length > 1 ? "all" : books[0].open) },
        make("small", { textContent: what }), make("b", { textContent: value ?? many(new Set(books.flatMap((one) => one.tickers)).size, "stock") }), today ? make("span", {}, make("i", { className: way, textContent: today }), " last trading day") : null));
}

const MOST_LOGOS = 8; // one row on a phone
async function showLists(box, tools, kept) {
    const all = tools.contents(kept), books = all.filter((one) => one.kind === "portfolio"), watched = all.filter((one) => one.kind === "watchlist"), file = tools.asFile(kept), body = $(".ac-body", box);
    if (!all.length) {
        body.replaceChildren(make("div", { className: "ac-starts" }, startOf("Add What You Own", "See its value each day and any warning signs.", "Add Your Stocks", "portfolio", true), startOf("Follow Companies You Like", "See up to 50 stocks on one page.", "Start a Watchlist", "watchlist")));
        return;
    }
    const stocks = [...new Set((books.length ? books : watched).flatMap((one) => one.tickers))], more = stocks.length > MOST_LOGOS ? stocks.length - MOST_LOGOS + 1 : 0, follows = new Set(watched.flatMap((one) => one.tickers)).size;
    const sums = ["us", "in"].map((country) => books.filter((one) => one.country === country)).filter((some) => some.length).map((some) => [make("div", { className: "ac-worth" }), some]);
    const marks = make("div", { className: "ac-logos" }, ...stocks.slice(0, stocks.length - more).map(logo), more > 0 ? make("small", { textContent: `+${more}` }) : null);
    marks.setAttribute("aria-hidden", "true");
    const save = file ? button("Download All Lists", () => {
        const link = make("a", { href: URL.createObjectURL(new Blob(["\ufeff", file], { type: "text/csv" })), download: `bullarrow-lists-${new Date().toLocaleDateString("en-CA")}.csv` });
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
    }, { data: { id: "copy" } }) : null;
    body.replaceChildren(make("div", { className: "ac-sums" }, ...sums.map(([place]) => place), books.length ? null : make("div", { className: "ac-worth" }, make("a", { href: `${home(watched[0].country)}/watchlist` }, make("small", { textContent: "Your watchlist" }), make("b", { textContent: many(follows, "stock") })))), marks,
        make("div", { className: "ac-do" }, make("a", { className: "button ac-main", href: `${home((books[0] ?? watched[0]).country)}/${books.length ? "portfolio" : "watchlist"}`, textContent: "Open My Stocks" }), save,
            books.length && follows ? make("a", { className: "ac-also", href: `${home(watched[0].country)}/watchlist`, textContent: `${many(follows, "stock")} on your watchlist` }) : books.length ? null : make("a", { className: "ac-also", href: `${base}/portfolio`, textContent: "Add What You Own" })));
    await Promise.all(sums.map(([place, some]) => showWorth(place, tools, some)));
}

function listsBlock() {
    const state = note("One moment."), box = block("lists", "My Stocks", make("div", { className: "ac-body" }, state));
    state.setAttribute("role", "status");
    lists?.then(async (tools) => {
        const found = await tools.sync();
        if (!found && !tools.signedIn()) return location.reload(); // signed out from another device
        if (!found) $("h2", box).after(note("We couldn't reach your account just now. This is what this browser has."));
        await showLists(box, tools, found?.lists);
    }).catch((error) => { console.error(error); state.textContent = "This didn't load. Open the page again in a moment."; });
    return box;
}

// ---------------------------------------------------------------- Excel tables

const NAMES = { "profit-loss": "Profit and Loss", quarters: "Quarterly Results" }; // the others are called as their addresses say
function tableRow(key, called) {
    const [, folder, ticker, table] = key.match(/^((?:\/in)?)\/([^/]+)\/(.+)$/) ?? [], [, name, every] = table?.match(/^(.+?)(?:-(year|quarter))?$/) ?? [];
    if (!ticker) return null;
    if (table.startsWith("share-dilution-risk")) { // the tool makes these files itself, so it is opened again
        const some = ticker.split("_"), one = some.length === 1;
        return make("li", { className: "ac-line" }, make("div", { className: "with" }, logo(some[0]), make("div", {}, make("b", { textContent: one ? called(ticker) : some.join(", ") }), make("small", { textContent: one ? "Share Dilution Risk" : "Share Dilution Risk, Compared" }))),
            make("a", { className: "button ac-small", href: `${root}/share-dilution-risk?company=${encodeURIComponent(some[0])}`, textContent: "Open" }));
    }
    const title = NAMES[name] ?? name.split("-").map((word) => word[0].toUpperCase() + word.slice(1)).join(" ");
    return make("li", { className: "ac-line" }, make("div", { className: "with" }, logo(ticker), make("div", {}, make("b", { textContent: called(ticker) }), make("small", { textContent: title + (every ? `, ${every === "year" ? "Yearly" : "Quarterly"}` : "") }))),
        make("button", { type: "button", className: "button ac-small", textContent: "Download Again", data: { of: ticker, table, from: root + folder } })); // site.js hears it
}

function tablesBlock() {
    const box = block("tables", "Excel Downloads", note("One moment."));
    fetch(`${root}/account/downloads`).then((answer) => (answer.ok ? answer.json() : Promise.reject(answer.status))).then(async ({ most, month, had }) => {
        const [year, number] = month.split("-").map(Number), named = (at) => new Date(Date.UTC(year, at, 1)).toLocaleDateString("en-US", { month: "long", timeZone: "UTC" }), left = most - had.length;
        const bar = make("div", { className: "ac-bar" }, ...Array.from({ length: most }, (_, at) => make("i", { className: at < left ? "" : "gone" })));
        bar.setAttribute("aria-hidden", "true");
        const count = make("div", { className: "ac-worth" }, make("small", { textContent: `Left in ${named(number - 1)}` }), make("b", { textContent: `${left} of ${most}` }), bar, make("small", { textContent: `${most} more on ${named(number)} 1` }));
        const here = base === home("in") && base !== home("us") ? "in" : "us", first = (await lists)?.contents().find((one) => one.country === here && one.tickers.length)?.tickers[0] ?? (here === "us" ? "AAPL" : null);
        // Companies by their names, which come with the prices
        const asked = [...had.map((key) => key.split("/").at(-2)), ...(first ? [first] : [])], known = Object.assign({}, ...await Promise.all((asked.some((one) => /\.(NS|BO)$/.test(one)) ? ["us", "in"] : ["us"]).map((one) => pricesOf(one, asked).catch(() => ({})))));
        const called = (ticker) => known[ticker]?.[2]?.replace(/ \(The\)$/, "").replace(/,? (Inc\.?|Corp\.?|Corporation|Company|Co\.|Ltd\.?|Limited|plc)$/i, "") || short(ticker);
        const open = first ? make("a", { className: "button", href: `${base}/stock/${first}#financials`, textContent: `See ${called(first)}'s Financials` }) : null;
        $(".block-note", box).replaceWith(count, had.length ? make("ul", {}, ...had.map((key) => tableRow(key, called))) : make("div", { className: "ac-do" }, make("p", { textContent: "Open a company's Financials and press Download for Excel." }), open));
    }).catch(() => { $(".block-note", box).textContent = "We couldn't look just now. Open this page again in a moment."; });
    return box;
}

// ---------------------------------------------------------------- signing in and safety

function safetyBlock({ email, way }, joining) {
    const rows = [], both = joining.joined;
    rows.push(line(both ? "Google and Email" : way === "email" ? "Email and Password" : "Google", email, make("span", { className: "ac-tag", textContent: "In Use" })));
    if (way === "email") rows.push(line("Password", `We send a link to ${email}. Your old password works until you choose a new one.`, button("Change Password", async (pressed) => {
        pressed.disabled = true;
        const answer = await post("/account/password");
        if (answer?.ok) pressed.closest("li").replaceChildren(make("div", {}, make("b", { textContent: "Look in your inbox" }), make("small", { textContent: `A link for a new password is on its way to ${email}. If it isn't there in a few minutes, look in your spam folder.` })));
        else { pressed.disabled = false; say("The link couldn't be sent just now. Please try again in a few minutes."); }
    }, { data: { id: "password" } })));
    if (joining.open) rows.push(joinRow(way, both));
    rows.push(line("Sign Out on All Devices", "For a lost phone or a shared computer. It signs you out here too, and your lists stay in your account.", sure("Sign Out Everywhere", "Yes, Sign Out", async (again) => { if (!await leave("/account/sign-out-everywhere", "That didn't work. Check your connection and try again.")) again(); }, { data: { id: "sign_out_everywhere" } })));
    const agree = make("input", { type: "checkbox", data: { id: "delete_sure" } }), go = button("Delete My Account", async () => {
        go.disabled = true;
        if (!await leave("/account/delete", "Your account couldn't be deleted just now. Please try again in a few minutes.")) go.disabled = false;
    }, { className: "bad", disabled: true, data: { id: "delete_account" } });
    agree.addEventListener("change", () => { go.disabled = !agree.checked; });
    const gone = make("section", { className: "st-key-block_delete ac-gone" }, make("details", {}, make("summary", {}, make("span", {}, "Delete Your Account", make("small", { textContent: "Removes your name, email address and lists for good." })), icon("expand_more")),
        make("p", { textContent: (both ? "This deletes both ways to sign in, Google and email. " : "") + "This removes your name, email address, portfolios, reasons and watchlists from BullArrow for good. It can't be undone. If you may want your lists later, press Download All Lists on Overview first." }),
        make("label", {}, agree, "I want to delete my account"), go));
    return [block("safety", "Signing In", make("ul", {}, ...rows)), keptBlock(), gone];
}

// What the account holds and what only this browser does
function keptBlock() {
    const held = make("small", { textContent: "Your name and email address" }), mine = browserPart(true);
    lists?.then(async (tools) => {
        const all = tools.contents((await tools.sync())?.lists), books = all.filter((one) => one.kind === "portfolio").length, watched = all.length - books;
        held.textContent = ["Name, email address", books && many(books, "portfolio"), watched && many(watched, "watchlist")].filter(Boolean).join(", ");
    }).catch(() => {});
    return block("kept", "What We Keep", make("ul", {}, make("li", { className: "ac-line" }, make("div", {}, make("b", { textContent: "In Your Account" }), held)), mine, make("li", { className: "ac-line" }, make("a", { href: `${base}/privacy`, textContent: "Read the Privacy Page" }))));
}

// ---------------------------------------------------------------- one account for Google and email, see join.js

const dayOf = (time) => new Date(time * 1000).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
const wordOf = { google: "Google", email: "email" };

function joinRow(way, both) {
    const go = (to) => () => { location.href = `${root}/sign-in/${to}`; };
    if (both) return line("Google and Email Open This Account", `Joined on ${dayOf(both.since)}. Use either button to sign in.`, button("Separate", go("separate"), { data: { id: "separate" } }));
    const other = way === "email" ? "google" : "email";
    return line(`Also Use ${other === "google" ? "Google" : "Email"}`, "Google and email then open this same account.", button(`Add ${other === "google" ? "Google" : "Email"} Sign-In`, go("join"), { data: { id: "join" } }));
}

const STOPPED = {
    stopped: "Nothing was changed, because the last sign-in didn't finish. You can try again below, under Security and Privacy.",
    late: "Nothing was changed, because more than 15 minutes went by between the two sign-ins. Please start again below, under Security and Privacy.",
    other: "Nothing was changed. The first sign-in has to be the account you are using now.",
    same: "Nothing was changed. That was the same way to sign in twice.",
    address: "Nothing was changed. The two accounts have different email addresses, and only accounts with the same address can be joined.",
    confirm: "Nothing was changed, because one of the two accounts has an email address that isn't confirmed yet. Open the link in the email you got when you created it, then try again.",
};

// What to decide, or how it went, above everything else on the page
// It stays in the address, as the page is opened again by itself when newer lists come in
function joinBlock({ way }, { ready, joined: both }) {
    const asked = new URLSearchParams(location.search).get("join"), other = way === "email" ? "Google" : "email", done = () => { location.href = `${base}/account`; };
    if (!asked) return null;
    const act = (path, then) => async (pressed) => {
        pressed.disabled = true;
        const answer = await post(path), found = await answer?.json().catch(() => null);
        if (answer?.ok) { location.href = `${base}/account?join=${then}`; return; }
        pressed.disabled = false;
        say(answer?.status === 403 || answer?.status === 401 ? "Too much time went by. Please start again under Security and Privacy." : found?.over ? `Together you have ${found.over}. Nothing was changed.` : "That didn't work, and nothing was changed. Please try again in a moment.");
    };
    const box = (title, text, ...buttons) => {
        const one = block("join", title, make("p", { className: "ac-tell", textContent: text }), buttons.length ? make("div", { className: "ac-ask" }, ...buttons) : null);
        one.setAttribute("role", "status");
        return one;
    };
    if (asked === "joined" && both) return box("Google and Email Now Open the Same Account", "Use either button to sign in. Your lists are together below, and every other phone and computer has to sign in once more.");
    if (asked === "separated" && !both) return box("Google and Email Are Two Accounts Again", `You are in your ${wordOf[way] === "email" ? "email" : "Google"} account. The other button opens the other one.`);
    if (asked === "separate" && both) return box("Separate Google and Email?", both.old
        ? `The account you added gets back the lists it had on ${dayOf(both.since)}. The other one keeps everything that is here now. You stay in your ${wordOf[way] === "email" ? "email" : "Google"} account. Every other phone and computer is signed out.`
        : "Both accounts start with a copy of the lists that are here now. Every other phone and computer is signed out.",
    button("Separate Them", act("/account/separate", "separated"), { className: "ac-main", data: { id: "separate_yes" } }), button("Cancel", done));
    if (asked === "ready" && ready?.over) return box("There Is No Room to Join Them", `Together you have ${ready.over}. Nothing was changed. Remove some in one of the two accounts, then try again.`);
    if (asked === "ready" && ready) {
        const has = [ready.portfolios && many(ready.portfolios, "portfolio"), ready.watched && many(ready.watched, "watched stock")].filter(Boolean).join(" and ");
        return box("Join Your Google and Email Accounts?", `${has ? `Your ${other} account has ${has}. We add them to the lists here, and nothing you typed is lost.` : `Your ${other} account has no lists, so nothing here changes.`} After that, both buttons open this account. Every other phone and computer is signed out. You can separate them again at any time.`,
            button("Join Them", act("/account/join", "joined"), { className: "ac-main", data: { id: "join_yes" } }), button("Cancel", done));
    }
    return box("Your Accounts Weren't Joined", STOPPED[asked] ?? STOPPED.stopped);
}

// ---------------------------------------------------------------- what only this browser keeps

const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
const size = (value) => (Array.isArray(value) ? value.length : value && typeof value === "object" ? Object.keys(value).length : 0);
const names = () => { try { return Object.keys(localStorage).filter((name) => name.startsWith("offherd:")).map((name) => name.slice(8)); } catch { return []; } };
const KEPT = [ // [what it is, the names in the browser, how many there are in words]
    ["Saved Screens", /^screens(-in)?$/, (found) => many(found.reduce((sum, name) => sum + size(kept(name)), 0), "list")],
    ["Strategies You Follow", /^strategies$/, () => many(size(kept("strategies")), "strategy", "strategies")],
    ["Your Own Views on Stocks", /^stock-views$/, () => many(size(kept("stock-views")), "company", "companies")],
    ["Recent Searches", /^searches(-in)?$/, (found) => many(found.reduce((sum, name) => sum + size(kept(name)), 0), "search", "searches")],
    ["Your List in Share Dilution Risk", /^dilution-list$/, () => many(size(kept("dilution-list")), "company", "companies")],
    ["Saved Searches in Share Dilution Risk", /^dilution-views$/, () => many(size(kept("dilution-views")), "search", "searches")],
    ["What You Wait For", /^waiting$/, () => many(size(kept("waiting")), "condition", "conditions")],
    ["Charts and Columns", /^(chart|stock-chart|look|ratios|watch-columns)$/, () => "Drawings, settings, columns"],
    ["Your Last Visits", /^(stocks-seen|warnings-seen|.+-visit)$/, () => "Used to show what is new"],
];

function forgetAll() {
    try { Object.keys(localStorage).filter((name) => name.startsWith("offherd")).forEach((name) => localStorage.removeItem(name)); } catch { /* then there was nothing */ }
    for (const cookie of ["offherd_look=; path=/", "bullarrow_look=; path=/", "offherd_country=; path=/", "offherd_way=; path=/", "bullarrow_visits=; path=/visit"]) document.cookie = `${cookie}; max-age=0`; // the last one: see visitors.js
}

// A row to open for a member, and a block of its own for a visitor. Null while there is nothing to look after
function browserPart(member) {
    const title = "Only in This Browser", inside = [make("ul"), make("div", { className: "ac-end" })], about = make("small");
    const box = member ? make("li", {}, make("details", {}, make("summary", {}, make("span", {}, title, about), icon("expand_more")), make("p", { textContent: "These don't follow you to other devices, and they stay when you sign out. Remove them on a shared computer." }), ...inside))
        : block("browser", title, note("Without an account, everything you enter stays in this browser. Remove it on a shared computer."), ...inside);
    const draw = () => {
        const here = names(), rows = [];
        const lists = here.filter((name) => /^((portfolio|watchlists?)(-in)?|reasons)$/.test(name) && size(kept(name)));
        if (!member && lists.length) rows.push(line("Portfolio and Watchlist", "Goes into your account when you sign in"));
        for (const [title, which, words] of KEPT) {
            const found = here.filter((name) => which.test(name));
            if (!found.some((name) => kept(name) !== null && (typeof kept(name) !== "object" || size(kept(name))))) continue;
            const one = line(title, words(found), button("Remove", () => {
                const was = found.map((name) => [name, localStorage.getItem(`offherd:${name}`)]);
                found.forEach((name) => localStorage.removeItem(`offherd:${name}`));
                const undo = button("Undo", () => { was.forEach(([name, text]) => localStorage.setItem(`offherd:${name}`, text)); draw(); }, { className: "ac-small" });
                one.replaceChildren(make("div", {}, make("b", { textContent: title }), make("small", { textContent: "Removed" })), undo);
                undo.focus();
            }, { className: "ac-small" }));
            $("button", one).setAttribute("aria-label", `Remove ${title}`);
            rows.push(one);
        }
        $("ul", box).replaceChildren(...rows);
        const titles = rows.map((row) => $("b", row).textContent), more = titles.length - 2;
        about.textContent = titles.length ? `Not on your other devices: ${titles.slice(0, 2).join(more > 0 ? ", " : " and ")}${more > 0 ? ` and ${more} more` : ""}` : "Nothing here";
        $(".ac-end", box).replaceChildren(make("small", { textContent: rows.length ? member ? "Your portfolios, reasons and watchlists stay safe in your account." : "This also removes your portfolio, reasons and watchlist here." : "Nothing here yet." }),
            ...(rows.length ? [sure("Remove Everything", "Yes, Remove It", () => { forgetAll(); draw(); say("Removed. This browser no longer keeps anything you entered."); }, { data: { id: "browser_remove" } })] : []));
    };
    draw();
    return $("ul", box).childElementCount ? box : null;
}

// ---------------------------------------------------------------- the page

function showMember(user, joining) {
    const { name, email, way, admin } = user, called = name && name !== email ? name : "", from = { google: "Signed in with Google", email: "Signed in with email and password" }[way];
    const face = make("span", { className: "ac-face", textContent: [...(called || email || "?")][0].toUpperCase() });
    face.setAttribute("aria-hidden", "true");
    const asked = new URLSearchParams(location.search), views = { overview: "Overview", security: "Security and Privacy" }, tabs = make("nav", {}), parts = {};
    tabs.setAttribute("aria-label", "Parts of this page");
    const show = (view) => {
        for (const [key, part] of Object.entries(parts)) part.hidden = key !== view;
        for (const tab of tabs.children) if (tab.dataset.view === view) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current");
    };
    const addressOf = (view) => `${base}/account${view === "overview" ? "" : `?view=${view}`}`;
    tabs.append(...Object.entries(views).map(([view, title]) => make("a", { href: addressOf(view), textContent: title, data: { view }, onclick: (event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey) return;
        event.preventDefault();
        history.replaceState(history.state, "", addressOf(view));
        show(view);
    } })));
    const head = make("header", { className: "ac-top" }, make("h1", { textContent: "Account" }), tabs);
    const who = make("section", { className: "ac-who" }, face, make("div", {}, make("h2", { className: called.length > 18 ? "long" : "", textContent: called || email }), called ? make("p", { textContent: email }) : null, from ? make("p", { textContent: from }) : null,
        admin && make("p", {}, make("a", { href: `${root}/admin`, textContent: "Look After All Accounts" }))), // the page itself checks this again, see admin.js
    button("Sign Out", async (pressed) => { pressed.disabled = true; if (!await leave("/sign-out", "That didn't work. Check your connection and try again.")) pressed.disabled = false; }, { data: { id: "sign_out" } }));
    parts.overview = make("div", { className: "ac ac-two" }, who, listsBlock(), tablesBlock());
    parts.security = make("div", { className: "ac ac-two ac-even" }, ...safetyBlock(user, joining));
    let foot = $(".st-key-footer", main); // stays, as it says that nothing here is advice
    while (foot && foot.parentElement !== main) foot = foot.parentElement;
    const told = joinBlock(user, joining);
    main.replaceChildren(head, ...(told ? [make("div", { className: "ac" }, told)] : []), ...Object.values(parts), ...(foot ? [foot] : []));
    show(asked.get("view") === "security" || (told && asked.get("join") !== "joined") ? "security" : "overview");
    if (emails && root === base) import(emails).then(({ offer }) => offer(parts.overview));
}

function showVisitor() {
    const used = document.cookie.match(/offherd_way=(\w+)/)?.[1];
    if (used) $(`[data-id="way_${used}"]`, main)?.setAttribute("data-used", "");
    if (new URLSearchParams(location.search).get("sign-in") === "stopped") {
        const told = make("p", { className: "ac-stopped", textContent: "You aren't signed in yet, because the last step didn't finish. Press a button to try again. Nothing you saved was lost." });
        told.setAttribute("role", "alert");
        $(".st-key-ways", main)?.before(told);
    }
    const old = $(".st-key-block_browser", main);
    const mine = browserPart(false);
    if (mine) old?.replaceWith(make("div", { className: "ac" }, mine)); else old?.remove();
}

main.addEventListener("click", ({ target }) => {
    const id = target.closest("[data-id]")?.dataset.id;
    if (id?.startsWith("way_")) location.href = `${root}/sign-in/${id.slice(4)}?back=${encodeURIComponent(back())}`;
});

document.head.append(make("style", { textContent: STYLE }));
const answer = document.cookie.includes("offherd_signed_in=1") ? await fetch(`${root}/account/me`).catch(() => null) : null;
if (answer?.ok) {
    const joining = await fetch(`${root}/account/join`).then((found) => (found.ok ? found.json() : {})).catch(() => ({}));
    showMember(await answer.json(), joining);
} else showVisitor();
document.documentElement.removeAttribute("data-waiting");
