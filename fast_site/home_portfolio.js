// What the visitor's own portfolio is worth, for Home and for the top of Portfolio until Python is there. It never leaves the browser, so its sums are done here.
//
// The same sums and words as _worth in landing_view.py and measure_value in portfolio_engine.py. A change there has to be made here too.

const lead = (value) => (value >= 0 ? "+" : "\u2212");
const percent = (change) => `${lead(change)}${(Math.abs(change) * 100).toFixed(2)}%`;
const sum = (rows, of) => rows.reduce((total, row) => total + of(row), 0);

function money(country) {
    const [sign, words] = country === "in" ? ["₹", "en-IN"] : ["$", "en-US"];
    return (value, signed = false) => {
        const digits = Math.abs(value) >= 100_000 ? 0 : 2; // toFixed() rounds half a cent as Python does, and toLocaleString() by itself does not
        return (signed ? lead(value) : "") + sign + Number(Math.abs(value).toFixed(digits)).toLocaleString(words, { minimumFractionDigits: digits, maximumFractionDigits: digits });
    };
}

/** lots is what the browser keeps, and prices is {ticker: [price, change, name]}. Null if nothing has a price. */
export function measure(lots, prices) {
    const rows = lots.map((lot) => {
        const [price, change] = "price" in lot ? [lot.price, null] : prices[lot.ticker] ?? [];
        return { price, change: change ?? null, value: lot.shares * price };
    }).filter((row) => row.price > 0);
    if (!rows.length) return null;
    const known = rows.filter((row) => row.change !== null);
    const gain = sum(known, (row) => row.value - row.value / (1 + row.change)), before = sum(known, (row) => row.value) - gain;
    return { value: sum(rows, (row) => row.value), today: before > 0 ? { gain, change: gain / before } : null };
}

/** The same in words, as home_page/home.js shows them. */
export function worth(lots, prices, country) {
    const found = measure(lots, prices), dollars = money(country);
    if (!found) return {};
    const { value, today } = found;
    return { worth: dollars(value), ...(today && { today: `${dollars(today.gain, true)} (${percent(today.change)})`, way: today.change > 0 ? "up" : today.change < 0 ? "down" : "" }) };
}

/** The lots of the portfolio that Portfolio shows. The browser keeps all of them in one list, as clean_books in portfolio_book.py reads it. */
export function openLots(kept) {
    const lots = Array.isArray(kept?.lots) ? kept.lots : [], count = kept?.names?.length ?? 1, at = kept?.open;
    if (at === "all" && count > 1) return lots;
    const open = Number.isInteger(at) && at >= 0 && at < count ? at : 0;
    return lots.filter((lot) => (lot.in ?? 0) === open);
}

/** Writes the value and today's change into the page of the last visit, as draw_facts in portfolio_view.py does. */
export function updateFacts(page, lots, prices, country) {
    const place = (name) => page.querySelector(`[data-now-worth="${name}"]`), found = measure(lots, prices), dollars = money(country);
    if (!found || !place("value")) return;
    place("value").querySelector("b").textContent = dollars(found.value);
    place("value").dataset.fresh = "";
    if (!found.today || !place("today")) return;
    const { gain, change } = found.today, figure = place("today").querySelector("b");
    figure.textContent = dollars(gain, true);
    figure.className = Math.abs(change) < 0.00005 ? "" : change > 0 ? "pf-up" : "pf-down";
    place("today").querySelector("small").textContent = percent(change);
    place("today").dataset.fresh = "";
}

// ---------------------------------------------------------------- a list before Python is there, which takes a few seconds the first time

const plain = (text) => String(text ?? "").replace(/[&<>"]/g, (one) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[one]);
const short = (ticker) => ticker.replace(/\.(NS|BO)$/, "");
const tone = (change) => (Math.abs(change) < 0.00005 ? "" : change > 0 ? "up" : "down");
const block = (key, inside) => `<div class="stVerticalBlock bordered st-key-block_${key}" data-testid="stVerticalBlock">${inside}</div>`;

const logo = (ticker) => `<img class="logo" src="${globalThis.offherdSite?.root ?? ""}/logos/${plain(ticker.replace(/[^A-Za-z0-9.-]/g, "_"))}.webp" alt="">`;

const line = (ticker, name, price, change, value, note, dollars) => `<li>${logo(ticker)}<div><b>${plain(short(ticker))}</b><small>${plain(name)}</small></div>
<div><b>${value === null ? dollars(price) : dollars(value)}</b><small>${change === null ? "" : `<span class="${tone(change)}">${percent(change)}</span>`}${plain(note)}</small></div></li>`;

/** The visitor's portfolio with today's prices: its value, today's change and one line for each holding. Null if nothing has a price. */
export function quickPortfolio(saved, lots, prices, country) {
    const found = measure(lots, prices), dollars = money(country), held = new Map();
    if (!found) return null;
    for (const lot of lots) {
        const [price, change, name] = "price" in lot ? [lot.price, null, lot.name] : prices[lot.ticker] ?? [];
        if (!(price > 0)) continue;
        const one = held.get(lot.ticker) ?? { price, change: change ?? null, name, shares: 0 };
        one.shares += lot.shares;
        held.set(lot.ticker, one);
    }
    const names = saved.names ?? [], title = saved.open === "all" && names.length > 1 ? "All Together" : names[saved.open ?? 0] ?? "My Portfolio";
    const fact = (label, value, more = "") => `<div><span>${label}</span>${value}${more}</div>`;
    const today = found.today && fact("Today", `<b class="${tone(found.today.change) && `pf-${tone(found.today.change)}`}">${dollars(found.today.gain, true)}</b>`, `<small>${percent(found.today.change)}</small>`);
    const rows = [...held].sort(([, one], [, other]) => other.shares * other.price - one.shares * one.price);
    const count = (shares) => `${shares.toLocaleString("en-US", { maximumFractionDigits: 4 })} ${shares === 1 ? "share" : "shares"}`;
    return block("worth", `<h1 class="page-title">${plain(title)}</h1><div class="pf-facts">${fact("Total Value", `<b>${dollars(found.value)}</b>`)}${today || ""}</div>`)
        + block("quick", `<h2 class="block-title">Your Holdings</h2><ul class="quick">${rows.map(([ticker, { price, change, name, shares }]) => line(ticker, name, price, change, price * shares, ` ${count(shares)}`, dollars)).join("")}</ul>`);
}

/** The stocks of the named list that is open, or the whole Watchlist, as clean() in watch_lists.py reads it. */
export function openList(watched, named) {
    const open = named?.open && Array.isArray(named.lists) ? named.lists.find((list) => list?.name === named.open) : null;
    return Array.isArray(open?.stocks) ? open.stocks.filter((ticker) => watched.includes(ticker)) : watched;
}

/** The same for a watchlist: each company with its price and today's change. */
export function quickWatchlist(tickers, prices, country, title) {
    const known = tickers.filter((ticker) => prices[ticker]?.[0] > 0), dollars = money(country);
    if (!known.length) return null;
    return `<h1 class="page-title">${plain(title || "Watchlist")}</h1>` + block("quick", `<ul class="quick">${known.map((ticker) => line(ticker, prices[ticker][2], prices[ticker][0], prices[ticker][1] ?? null, null, "", dollars)).join("")}</ul>`);
}

/** Writes today's prices into the tables of the page of the last visit. write is {priceText, moveText} of prices.js. */
export function updateRows(page, lots, prices, country, { priceText, moveText }) {
    const dollars = money(country);
    for (const box of page.querySelectorAll("[data-tick], [data-move]")) {
        const priced = box.dataset.tick !== undefined, [price, change] = prices[box.dataset.tick ?? box.dataset.move] ?? [];
        if (!(price > 0) || (!priced && typeof change !== "number")) continue;
        if (priced) box.textContent = priceText(box.textContent, price, country === "in" ? "en-IN" : "en-US") ?? box.textContent;
        else {
            const made = moveText(box.textContent, change, price - price / (1 + change), box.closest(".stDataFrame, .wl, .wo, .wl-count") ? "\u2212" : "-");
            if (!made) continue;
            const [text, way] = made, old = [...box.classList].find((name) => /(^|-)(up|down|flat)$/.test(name));
            box.textContent = text;
            if (old) box.classList.replace(old, old.replace(/(up|down|flat)$/, way));
        }
        box.closest("td")?.setAttribute("data-fresh", "");
    }
    for (const [ticker, [price]] of Object.entries(prices)) {
        const value = price * sum(lots.filter((lot) => lot.ticker === ticker), (lot) => lot.shares), box = page.querySelector(`[data-lit="Value ${CSS.escape(ticker)}"]`);
        if (!box || !(value > 0)) continue;
        box.textContent = value >= 999.5 ? dollars(value).split(".")[0] : dollars(value);
        box.closest("td")?.setAttribute("data-fresh", "");
    }
}
