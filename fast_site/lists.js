// Keeps this browser's portfolios and watchlists the same as in the visitor's account, once they are signed in. sign_in.js answers
// at /account/lists. Without an account nothing here runs, and the lists stay in the browser.
//
// The pages go on reading and writing the browser's own copy (browser_store.py), so they work the same with an account or without.
// Beside it, "offherd-account" holds what each list was when the browser and the account last agreed. That tells who changed what:
//
//   only the account has changed     its list comes here
//   only this browser has changed    its list goes to the account
//   both have                        joined() puts the two together. Nothing that a visitor typed is dropped

const PREFIX = "offherd:", RECORD = "offherd-account", LEFT = "offherd-left:", SEEN = "offherd-seen:", SAY = "offherd-say";
export const NAMES = ["portfolio", "portfolio-in", "watchlist", "watchlist-in", "watchlists", "watchlists-in", "reasons"]; // watchlists are the named ones, see watch_lists.py. reasons says why a stock was bought, see own_reasons.py
const MOST = { books: 10, lots: 300, sales: 150, watched: 50, named: 10, reasons: 300, letters: 50_000 }; // as in portfolio_book.py, watchlist_view.py, watch_lists.py, own_reasons.py and browser_store.py
const FIRST_NAME = "My Portfolio", MOST_NAME = 30; // the same
const WAIT = 10_000;

const isWatchlist = (name) => /^watchlist(-in)?$/.test(name), areNamed = (name) => name.startsWith("watchlists"), areReasons = (name) => name === "reasons";
const parsed = (text) => { try { return JSON.parse(text); } catch { return null; } };

// ---------------------------------------------------------------- what is in a list

/** One text for what is the same list. null if there is nothing in it, and undefined for one that isn't in a form we know. */
export function plain(name, text) {
    const value = parsed(text ?? "null");
    if (value === null) return null;
    if (isWatchlist(name)) return Array.isArray(value) ? (value.length ? JSON.stringify(value) : null) : undefined;
    if (areNamed(name)) return Array.isArray(value.lists) ? (value.lists.length ? JSON.stringify({ lists: value.lists }) : null) : undefined; // without the open one, as below
    if (areReasons(name)) return typeof value === "object" && !Array.isArray(value) ? (Object.keys(value).length ? JSON.stringify(value) : null) : undefined;
    if (typeof value !== "object" || !Array.isArray(value.lots)) return Object.keys(value).length ? undefined : null; // one from before December 25, 2026
    const { open, ...rest } = value; // which portfolio is on the screen is each browser's own matter
    const empty = !rest.lots.length && !rest.sales?.length && (rest.names ?? [FIRST_NAME]).join() === FIRST_NAME;
    return empty ? null : JSON.stringify(rest);
}

const booksOf = (text) => {
    const { names = [FIRST_NAME], lots = [], sales = [] } = parsed(text) ?? { names: [] };
    const mine = (items, at) => items.filter((item) => (item.in ?? 0) === at).map(({ in: _, ...item }) => item);
    return new Map(names.map((name, at) => [name.toLowerCase(), { name, lots: mine(lots, at), sales: mine(sales, at) }]));
};
const content = (book) => (book ? JSON.stringify([book.lots, book.sales]) : "");
const isEmpty = (book) => !book || !(book.lots.length + book.sales.length);

function freeName(name, taken) {
    for (let number = 2; ; number += 1) {
        const next = `${name.slice(0, MOST_NAME - String(number).length - 1).trim()} ${number}`;
        if (!taken.has(next.toLowerCase())) return next;
    }
}

function joinedBooks(before, here, there) {
    const [base, mine, theirs] = [before, here, there].map(booksOf), out = new Map(), extra = [];
    for (const key of new Set([...theirs.keys(), ...mine.keys()])) {
        const [was, one, other] = [base, mine, theirs].map((books) => books.get(key));
        if (content(one) === content(other) || content(one) === content(was)) { if (other) out.set(key, other); }
        else if (content(other) === content(was)) { if (one) out.set(key, one); }
        else if (isEmpty(one) || isEmpty(other)) out.set(key, isEmpty(one) ? other ?? one : one);
        else { out.set(key, other); extra.push(one); }
    }
    const added = extra.map((book) => {
        const name = freeName(book.name, new Set([...out.keys(), ...mine.keys(), ...theirs.keys()]));
        out.set(name.toLowerCase(), { ...book, name });
        return name;
    });
    const books = [...out.values()], all = (kind) => books.flatMap((book, at) => book[kind].map((item) => (at ? { ...item, in: at } : item)));
    const [lots, sales] = [all("lots"), all("sales")];
    if (books.length > MOST.books || lots.length > MOST.lots || sales.length > MOST.sales) return null;
    const names = books.map((book) => book.name);
    return { value: { lots, ...(sales.length && { sales }), ...(names.join() !== FIRST_NAME && names.length && { names }) }, added };
}

function joinedWatchlists(before, here, there) {
    const [was, mine, theirs] = [before, here, there].map((text) => parsed(text) ?? []);
    const value = [...theirs.filter((ticker) => mine.includes(ticker) || !was.includes(ticker)), ...mine.filter((ticker) => !theirs.includes(ticker) && !was.includes(ticker))];
    return value.length > MOST.watched ? null : { value, added: [] };
}

// Lists of the same name become one, with what each browser added to it or took off
function joinedNamed(before, here, there) {
    const [was, mine, theirs] = [before, here, there].map((text) => new Map((parsed(text)?.lists ?? []).map((list) => [list.name.toLowerCase(), list]))), lists = [];
    for (const key of new Set([...theirs.keys(), ...mine.keys()])) {
        const [old, one, other] = [was, mine, theirs].map((all) => all.get(key)), text = (list) => JSON.stringify(list?.stocks);
        if (one && other) {
            const both = joinedWatchlists(text(old) ?? "[]", text(one), text(other));
            if (!both) return null;
            lists.push({ ...other, stocks: both.value });
        }
        else if (text(one ?? other) !== text(old)) lists.push(one ?? other); // new, or changed here and deleted there
    }
    return lists.length > MOST.named ? null : { value: { lists }, added: [] };
}

// One reason for each stock. If both browsers changed the same one, the newer stays
function joinedReasons(before, here, there) {
    const [was, mine, theirs] = [before, here, there].map((text) => parsed(text) ?? {}), value = {}, text = (one) => JSON.stringify(one);
    for (const ticker of new Set([...Object.keys(theirs), ...Object.keys(mine)])) {
        const [old, one, other] = [was[ticker], mine[ticker], theirs[ticker]];
        const now = text(one) === text(old) ? other : text(other) === text(old) ? one : one && other ? ((one.on ?? "") > (other.on ?? "") ? one : other) : one ?? other;
        if (now) value[ticker] = now;
    }
    return Object.keys(value).length > MOST.reasons ? null : { value, added: [] };
}

/** Two versions of a list that both came from "before". {text, added}: added names the portfolios that were kept twice, because both
 *  browsers changed them. null if there is no room for everything. */
export function joined(name, before, here, there) {
    const found = (isWatchlist(name) ? joinedWatchlists : areNamed(name) ? joinedNamed : areReasons(name) ? joinedReasons : joinedBooks)(before, here, there);
    const text = found && plain(name, JSON.stringify(found.value));
    return !found || (text?.length ?? 0) > MOST.letters ? null : { text, added: found.added };
}

/** What there is too much of when joined() found no room for two accounts' lists, such as "63 stocks on your Watchlists, and 50 fit". */
export function overOf(name, one, other) {
    const where = name.endsWith("-in") ? " in India" : "", say = (count, what, most) => (count > most ? `${count} ${what}${where}, and ${most} fit` : null);
    const together = (texts) => new Set(texts.flatMap((text) => parsed(text) ?? [])).size;
    if (isWatchlist(name)) return say(together([one, other]), "stocks on your Watchlists", MOST.watched) ?? `your Watchlists${where}`;
    if (areReasons(name)) return say(new Set([one, other].flatMap((text) => Object.keys(parsed(text) ?? {}))).size, "reasons", MOST.reasons) ?? "your reasons";
    if (areNamed(name)) {
        const named = [one, other].flatMap((text) => parsed(text)?.lists ?? []), names = new Set(named.map((list) => list.name.toLowerCase()));
        const stocks = Math.max(0, ...[...names].map((key) => together(named.filter((list) => list.name.toLowerCase() === key).map((list) => JSON.stringify(list.stocks)))));
        return say(names.size, "named watchlists", MOST.named) ?? say(stocks, "stocks on watchlists of the same name", MOST.watched) ?? `your named watchlists${where}`;
    }
    const mine = booksOf(other), books = [...mine.values(), ...[...booksOf(one)].filter(([key, book]) => !isEmpty(book) && content(book) !== content(mine.get(key))).map(([, book]) => book)], count = (kind) => books.reduce((sum, book) => sum + book[kind].length, 0);
    return say(books.length, "portfolios", MOST.books) ?? say(count("lots"), "purchases", MOST.lots) ?? say(count("sales"), "sales", MOST.sales) ?? `your portfolios${where}`;
}

// ---------------------------------------------------------------- this browser

const read = (name) => { try { return localStorage.getItem(name); } catch { return null; } };
function write(name, value) {
    try { value === null ? localStorage.removeItem(name) : localStorage.setItem(name, value); } catch { /* a private window can refuse */ }
    return read(name) === value;
}
const recordOf = () => { const kept = parsed(read(RECORD)); return typeof kept?.who === "string" && kept.base ? kept : null; };

// The list as it is now, with the portfolio that is open here still open
function take(name, text) {
    if (text === null) return write(PREFIX + name, null);
    const value = parsed(text);
    if (areNamed(name)) {
        const open = parsed(read(PREFIX + name))?.open;
        if (value.lists.some((list) => list.name === open)) value.open = open;
    } else if (!isWatchlist(name) && !areReasons(name)) {
        const now = parsed(read(PREFIX + name)), open = now?.open === "all" && value.names?.length > 1 ? "all" : (value.names ?? []).indexOf(now?.names?.[now?.open]);
        if (value.names) value.open = open === -1 ? 0 : open;
    }
    return write(PREFIX + name, JSON.stringify(value));
}

// A page that was drawn from a list is kept for the next visit (page.js), with everything in it
function forgetDrawn() {
    try { Object.keys(localStorage).filter((name) => name.startsWith(SEEN)).forEach((name) => localStorage.removeItem(name)); } catch { /* then there is none */ }
}

// Another person, or the same one with another account. What is here belongs to the last one, and never goes into this account
function change(who) {
    const old = recordOf(), key = LEFT + who;
    if (old) {
        const rest = Object.fromEntries(NAMES.filter((name) => plain(name, read(PREFIX + name)) !== (old.base[name] ?? null)).map((name) => [name, { text: read(PREFIX + name), base: old.base[name] ?? null }]));
        if (Object.keys(rest).length) write(LEFT + old.who, JSON.stringify(rest)); // changes that never reached their account wait for them here
        NAMES.forEach((name) => write(PREFIX + name, null));
        forgetDrawn();
    }
    const record = { who, base: {} }, back = parsed(read(key)) ?? {};
    for (const [name, { text, base }] of Object.entries(back)) if (NAMES.includes(name) && read(PREFIX + name) === null) { write(PREFIX + name, text); record.base[name] = base; }
    write(key, null);
    return record;
}

function say(text) {
    const box = Object.assign(document.createElement("div"), { className: "toast", textContent: text });
    box.setAttribute("role", "status");
    document.body.append(box);
    setTimeout(() => box.remove(), 12000);
}

// ---------------------------------------------------------------- the account

export const signedIn = () => document.cookie.includes("offherd_signed_in=1");
const address = () => `${window.offherdSite.root}/account/lists`;
let told = false, busy = Promise.resolve();

async function ask(options) {
    const answer = await fetch(address(), { cache: "no-store", signal: AbortSignal.timeout(WAIT), ...options });
    if (answer.status === 401) {
        delete document.documentElement.dataset.account; // the time is up, or the account was deleted elsewhere
        if ((await answer.clone().json().catch(() => null))?.everywhere) takeOff(); // this may be the phone that was lost
    }
    if (!answer.ok && answer.status !== 409) throw new Error(`lists: ${answer.status}`);
    return answer;
}

const send = async (name, rev, text) => {
    const body = JSON.stringify({ name, rev, text });
    const answer = await ask({ method: "POST", headers: { "content-type": "application/json" }, body, keepalive: new Blob([body]).size < 60_000 }); // goes on when the page is left
    return { saved: answer.ok, ...(await answer.json()) };
};

async function settle(free) {
    const { who, lists } = await (await ask()).json();
    let record = recordOf();
    if (record?.who !== who) record = change(who);
    const newer = [], came = [], added = [], full = [];
    for (const name of NAMES) {
        let { rev = 0, text = null } = lists[name] ?? {};
        for (let tries = 0; tries < 4; tries += 1) {
            const here = plain(name, read(PREFIX + name)), there = plain(name, text), before = record.base[name] ?? null;
            if (here === undefined || there === undefined) break;
            if (here === there) { record.base[name] = here; break; }
            if (here === before) { // the account's is newer
                newer.push([name, here, there]);
                break;
            }
            const both = there === before ? { text: here, added: [] } : joined(name, before, here, there);
            if (!both) { full.push(name); break; }
            const done = both.text === there ? { saved: true, rev } : await send(name, rev, both.text);
            ({ rev } = done);
            text = done.saved ? both.text : done.text;
            if (!done.saved) continue; // another browser was faster, so once more with what it saved
            added.push(...both.added);
            record.base[name] = here;
            if (both.text !== here) newer.push([name, here, both.text]);
            break;
        }
        write(RECORD, JSON.stringify(record));
        lists[name] = { rev, text };
    }
    // All at once and last, because the page is drawn again right after. Until then a visitor could still change the list that it shows
    if (newer.length && free()) for (const [name, here, text] of newer) if (plain(name, read(PREFIX + name)) === here && take(name, text)) { record.base[name] = text; came.push(name); }
    write(RECORD, JSON.stringify(record));
    if (came.length) forgetDrawn();
    if (added.length) try { sessionStorage.setItem(SAY, `This browser's portfolio was different from the one in your account, so we kept both. This one is now called ${added.join(" and ")}.`); } catch { /* it is there to see */ }
    if (full.length && !told) {
        told = true;
        say(`Your account and this browser together hold more than we can keep (${MOST.books} portfolios, ${MOST.lots} purchases or ${MOST.watched} stocks to watch). Nothing was changed. Remove some here, and the rest goes to your account.`);
    }
    return { came, lists };
}

/** Brings this browser and the account together. free() says whether the page can take a newer list just now.
 *  Gives {came, lists}: the names of the lists that are new here, and what the account holds. null if it couldn't be asked. */
export function sync(free = () => true) {
    if (!signedIn()) return Promise.resolve(null);
    const alone = () => settle(free).catch((error) => { console.warn(String(error)); return null; });
    const next = busy.then(() => (navigator.locks ? navigator.locks.request("offherd-lists", alone) : alone())); // two open tabs take turns
    busy = next.catch(() => null);
    return next;
}

/** After the visitor changed a list here. */
export async function changed(free) {
    const done = await sync(free);
    if (!done && signedIn() && !told) {
        told = true;
        say("This is kept in this browser, but it couldn't be saved to your account just now. We'll try again when you open the next page.");
    }
    return done;
}

/** What had to wait for the page to be opened again. */
export function sayLater() {
    try {
        const text = sessionStorage.getItem(SAY);
        sessionStorage.removeItem(SAY);
        if (text) say(text);
    } catch { /* a private window can refuse */ }
}

/** Before signing out: takes every list that is safe in the account off this browser, so that the next person here doesn't see it. */
export async function leave() {
    await sync();
    takeOff();
}

function takeOff() {
    const record = recordOf();
    if (!record) return;
    const safe = NAMES.filter((name) => plain(name, read(PREFIX + name)) === (record.base[name] ?? null));
    safe.forEach((name) => { write(PREFIX + name, null); delete record.base[name]; });
    forgetDrawn();
    write(RECORD, safe.length === NAMES.length ? null : JSON.stringify(record));
}

/** After the account was deleted: what is in this browser belongs to no account any more. */
export const forgetAccount = () => { write(RECORD, null); };

/** What there is of each kind, for the Account page: [{name, kind, country, title, tickers, open}], and lots for a portfolio. open is what openAt() takes.
 *  kept is what the account holds, or without it what this browser does. */
export function contents(kept = Object.fromEntries(NAMES.map((name) => [name, { text: read(PREFIX + name) }]))) {
    const found = [];
    for (const [end, country] of [["", "us"], ["-in", "in"]]) {
        const text = (name) => plain(name + end, kept[name + end]?.text) ?? "null"; // undefined, a form we don't know, counts as nothing
        const books = text("portfolio") === "null" ? [] : [...booksOf(text("portfolio")).values()];
        books.forEach((book, at) => found.push({ name: `portfolio${end}`, kind: "portfolio", country, title: book.name, tickers: [...new Set(book.lots.map((lot) => lot.ticker))], lots: book.lots, open: at }));
        const watched = parsed(text("watchlist")) ?? [];
        if (watched.length) found.push({ name: `watchlists${end}`, kind: "watchlist", country, title: "Watchlist", tickers: watched, open: "" });
        for (const list of parsed(text("watchlists"))?.lists ?? []) found.push({ name: `watchlists${end}`, kind: "named", country, title: list.name, tickers: list.stocks.filter((ticker) => watched.includes(ticker)), open: list.name });
    }
    return found;
}

/** Which portfolio or named list its page shows next. Each browser's own matter, so the account isn't told. */
export function openAt(name, open) {
    const value = parsed(read(PREFIX + name));
    if (!value || Array.isArray(value)) return;
    if (open === "") delete value.open; else value.open = open;
    write(PREFIX + name, JSON.stringify(value));
    forgetDrawn();
}

const HEADER = ["List", "Ticker", "Name", "Quantity", "Cost per Share", "Purchase Date", "Last Price", "Type", "Sale Price", "Sale Date"]; // the first is ours, the others are CSV_HEADER in portfolio_book.py, which can read this file
const REASONS = { growth: "Grows fast", profit: "Always makes a profit", margin: "High profit margins" }; // as in own_reasons.py
const cell = (value) => {
    const text = String(value ?? ""), safe = typeof value === "string" && /^[=+\-@\t\r]/.test(text) ? `'${text}` : text; // a spreadsheet would run it as a formula
    return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
};

/** Everything that the account holds, as one CSV file. null if it holds nothing. */
export function asFile(kept) {
    const lines = [];
    for (const end of ["", "-in"]) {
        const text = (name) => plain(name + end, kept[name + end]?.text) ?? "null", where = end ? " (India)" : "";
        if (text("portfolio") !== "null") for (const book of booksOf(text("portfolio")).values()) for (const lot of [...book.lots, ...book.sales]) lines.push([book.name + where, lot.ticker, lot.name, lot.shares, lot.cost, lot.date, lot.price, lot.kind, lot.soldFor, lot.soldOn]);
        for (const ticker of parsed(text("watchlist")) ?? []) lines.push([`Watchlist${where}`, ticker]);
        for (const list of parsed(text("watchlists"))?.lists ?? []) for (const ticker of list.stocks) lines.push([`${list.name}${where} (Watchlist)`, ticker]);
    }
    for (const [ticker, { why, said }] of Object.entries(parsed(plain("reasons", kept.reasons?.text) ?? "null") ?? {})) lines.push(["Reason", ticker, REASONS[why] ?? said]);
    return lines.length ? [HEADER, ...lines].map((line) => HEADER.map((_, at) => cell(line[at])).join(",")).join("\r\n") : null;
}
