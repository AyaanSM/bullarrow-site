// Makes prices feel live: one that changes turns green or red for a moment, on every page. Only a number that is really another one does.
//
// live_marks.py marks the prices: data-tick="NKE" is its newest price, data-move="NKE" today's change, and data-lit="..." a number that
// something else on the page renews. This renews the first two by itself. The main markets come from live/now.json, which
// fetch_market.py makes about every 15 seconds, and so do the largest companies. The others have a new price once a minute. Pages that are drawn again every minute anyway, such as
// Markets, bring their own prices of companies, so that a holding's price and its value always belong together.

const MARKED = "[data-tick], [data-move], [data-lit], [data-now]";
const QUICK = 16_000, AGAIN = 3_000, MISSING = 60_000; // ms until the next look: from when new prices were made, after the same ones once more, and when there are none
const TRIES = 4; // looks that found the same prices, after which it waits as long as after new ones
const NIGHT = 30_000; // ms between looks at the markets that trade while New York doesn't. They have a new price once a minute
const NEW = 90_000; // ms for which a price counts as live
const NEAR = 15_000; // ms after which a company's price is asked for again, as the largest have new ones that often
const LONG_MINUS = ".mp-head, .mp-list, .cm, .mk, .dy, .ov, .wl, .wo, .wl-count, .ql, .stDataFrame"; // where a fall has a real minus sign, as Python writes it there
const LINES = ["^GSPC", "^IXIC", "^DJI"]; // the markets whose day is drawn as a line
const DRAWN_AGAIN = ["markets", "portfolio", "watchlist"];

const all = (find, from = document) => [...from.querySelectorAll(find)];
const quote = (name, symbol) => `[${name}="${CSS.escape(symbol)}"]`;

/** The number in a text such as "−1,234.50%", with how it is written, or null without one. */
export function numberIn(text) {
    const found = text.replace(/[▲▼]/g, "").match(/^([^\d]*)([\d,]*\d)(?:\.(\d+))?(.*)$/s);
    if (!found) return null;
    const [, before, whole, digits = "", after] = found;
    return { value: (/[-−]/.test(before) ? -1 : 1) * Number(`${whole.replaceAll(",", "")}.${digits || 0}`), sign: before.replace(/[-+−\s]/g, ""), digits: digits.length, after };
}

const fixed = (value, digits, words) => value.toLocaleString(words, { minimumFractionDigits: digits, maximumFractionDigits: digits });

/** A new price, written like the text that is there now. */
export function priceText(text, price, words = "en-US") {
    const now = numberIn(text);
    return now && now.sign + fixed(price, now.digits, words) + now.after;
}

/** What all coins are worth, as market_page.worth writes it. */
export const gapText = (change) => `${change < 0 ? "\u2212" : "+"}${(Math.abs(change) * 100).toFixed(Math.abs(change) >= .0995 ? 0 : 1)}%`; // as market_page.share()
export const worthText = (value) => { const [size, word] = value >= 1e12 ? [1e12, "trillion"] : value >= 1e9 ? [1e9, "billion"] : [1e6, "million"], many = value / size; return `$${many.toFixed(many >= 100 ? 0 : many >= 10 ? 1 : 2)} ${word}`; };

/** A new change of today, written like the text that is there now, and its direction. change is a part of one, and points is the change of the price itself. */
export function moveText(text, change, points, minus = "-") {
    const now = numberIn(text);
    if (!now) return null;
    const value = now.after.includes("%") ? change * 100 : points;
    if (typeof value !== "number" || !Number.isFinite(value)) return null;
    const size = Math.abs(value).toFixed(now.digits), way = Number(size) === 0 ? "flat" : value > 0 ? "up" : "down";
    return [{ flat: "", up: "+", down: minus }[way] + size + now.after, way];
}

/** The points of the day's line with those that came since the page was drawn. */
export const longer = (points, since) => [...points, ...since.filter(([minute]) => minute > points.at(-1)[0])];

// The points of a line as candles: [the minute it starts, open, high, low, close]. home_today.candles has the same
export function candlesOf(points, minutes) {
    const found = new Map(), end = points.at(-1)[0], out = [];
    for (const [minute, price] of points) {
        const place = Math.floor(Math.min(minute, end) / minutes);
        found.set(place, [...(found.get(place) ?? []), price]);
    }
    let before = points[0][1];
    for (const [place, prices] of [...found].sort(([one], [other]) => one - other)) {
        out.push([place * minutes, before, Math.max(before, ...prices), Math.min(before, ...prices), prices.at(-1)]);
        before = prices.at(-1);
    }
    return out;
}

export default function start({ country, trading, newest, pricesNow, follow, page }) {
    const words = country === "in" ? "en-IN" : "en-US", address = page?.address?.replace(/^\//, "") ?? "";
    const seen = new Map(); // what each number was when it was last on the screen, also on another view of this page
    const quotes = new Map(); // symbol -> {price, change, points, at}
    const since = {}; // symbol -> its prices since the page was opened, as [time, price], for those with a line
    let quick = null, skew = 0; // the last of live/now.json, and how far this computer's clock is behind

    const now = () => Date.now() + skew;

    // ---------------------------------------------------------------- lighting up

    function keyOf(box) {
        const [name] = ["tick", "move", "lit", "now"].filter((one) => box.dataset[one] !== undefined);
        return `${name} ${box.dataset[name]}`;
    }

    function look(box, quiet = false) {
        const found = numberIn(box.textContent);
        if (!found) return;
        const key = [keyOf(box), found.digits, found.after.trim()].join("|"), before = seen.get(key);
        seen.set(key, found.value);
        if (quiet || before === undefined || before === found.value || (box.dataset.move !== undefined && box.dataset.alone === undefined)) return;
        box.classList.remove("lit-up", "lit-down");
        void box.offsetWidth; // starts the animation again
        box.classList.add(found.value > before ? "lit-up" : "lit-down");
    }

    document.addEventListener("animationend", ({ target, animationName }) => { if (animationName.startsWith("lit-")) target.classList.remove("lit-up", "lit-down"); });

    // ---------------------------------------------------------------- writing newer prices

    function write(box, found, quiet) {
        if (box.dataset.tick !== undefined) {
            const text = priceText(box.textContent, found.price, words);
            if (text && text !== box.textContent) box.textContent = text;
        } else {
            const made = moveText(box.textContent, found.change, found.points, box.closest(LONG_MINUS) ? "−" : "-");
            if (!made) return;
            const [text, way] = made, arrow = box.matches(".mb-move") && way !== "flat" ? `<i>${way === "up" ? "▲" : "▼"}</i>` : "";
            if (box.textContent !== (arrow ? (way === "up" ? "▲" : "▼") : "") + text) {
                box.textContent = text;
                const since = box.parentElement.querySelector(":scope > [data-since]"); // the page named the day of an older one
                if (since) since.textContent = found.since ?? (since.dataset.since || "since the last close");
                if (arrow) box.insertAdjacentHTML("afterbegin", arrow);
            }
            const old = [...box.classList].find((name) => /^([\w-]+-)?(up|down|flat)$/.test(name) && !name.startsWith("lit-"));
            if (old) box.classList.replace(old, old.replace(/(up|down|flat)$/, way));
            if (box.style.getPropertyValue("--strength")) box.style.setProperty("--strength", `${way === "flat" ? 5 : Math.round(8 + 30 * Math.min(Math.abs(found.change) / .015, 1))}%`);
        }
        const tile = box.dataset.move !== undefined && box.closest(".heat");
        if (tile) shade(tile, found.change);
        const cell = box.closest("td[data-v], td[data-value]"), value = box.dataset.tick !== undefined ? found.price : box.textContent.includes("%") ? found.change * (cell?.dataset.v === undefined ? 1 : 100) : null;
        if (cell && value !== null) cell.dataset[cell.dataset.v === undefined ? "value" : "v"] = value; // what the table is sorted by
        look(box, quiet);
    }

    // As company_map.heat
    function shade(tile, change) {
        const size = Math.abs(change), way = size < .00005 ? "flat" : change > 0 ? "up" : "down";
        tile.classList.remove("heat-up", "heat-down", "heat-flat");
        tile.classList.add(`heat-${way}`);
        tile.style.setProperty("--near", `${way === "flat" ? 0 : Math.min(1, .15 + 1.25 * size / .01) * 100}%`);
        tile.style.setProperty("--far", `${Math.max(0, Math.min(1, (size - .01) / .02)) * 100}%`);
    }

    const isNew = (found) => found && now() - found.at < NEW;

    function apply(symbol, found) {
        const quiet = !quotes.has(symbol); // the page can have been made hours ago, and then all of it would light up at once
        quotes.set(symbol, found);
        if (found.when) for (const box of all(quote("data-when", symbol))) say(box, found.when);
        for (const box of all(quote("data-gap", symbol))) { // how far it is from its highest close, or from the price a year ago
            const change = found.price / Number(box.dataset.before) - 1;
            box.textContent = gapText(change);
            if (box.className) box.className = change > 0 ? "up" : "down";
        }
        for (const box of all(quote("data-worth", symbol))) box.textContent = worthText(found.price * Number(box.dataset.supply));
        for (const box of all(`${quote("data-tick", symbol)}, ${quote("data-move", symbol)}`)) write(box, found, quiet);
    }

    // Whatever puts a number on the page, this sees it before it is on the screen. A page that is drawn again can bring a price from before the newest one
    function arrived(box) {
        const symbol = box.dataset.tick ?? box.dataset.move, found = symbol !== undefined && quotes.get(symbol);
        if (isNew(found)) write(box, found, false);
        else look(box);
    }

    new MutationObserver((changes) => {
        const boxes = new Set();
        for (const { target, addedNodes } of changes) {
            const own = target.closest?.(MARKED);
            if (own) boxes.add(own);
            for (const node of addedNodes) if (node.nodeType === 1) {
                if (node.matches(MARKED)) boxes.add(node);
                all(MARKED, node).forEach((box) => boxes.add(box));
                if (node.matches(".mw-line") || node.querySelector(".mw-line")) drawLines();
                if (node.matches(".mw-fresh") || node.querySelector(".mw-fresh")) tell();
            }
        }
        boxes.forEach((box) => box.isConnected && arrived(box));
    }).observe(document.body, { childList: true, subtree: true });

    // ---------------------------------------------------------------- Whole Market and Home: the lines, and how old the prices are

    const drawLines = () => all(".mw-line[data-line]").forEach(drawLine);

    function drawLine(box) {
        const { symbol = "^GSPC", points: made, before, opened, edge, tall, day, candles } = JSON.parse(box.dataset.line);
        const points = longer(made, (since[symbol] ?? []).map(([time, price]) => [Math.min((time - opened) / 60, day), price]));
        if (points.length === made.length) return;
        const prices = points.map(([, price]) => price), low = Math.min(...prices, before), high = Math.max(...prices, before);
        const at = (value) => (high <= low ? tall / 2 : edge + (high - value) / (high - low) * (tall - 2 * edge)), last = points.at(-1), way = last[1] < before ? "down" : "up";
        const usual = `<path d="M0 ${at(before)}H${day}" stroke="var(--c-edge, #b3b3b3)" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>`;
        if (candles) { // on Home
            const [minutes, up, down] = candles;
            const drawn = candlesOf(points, minutes).map(([start, first, top, bottom, close]) => {
                const color = close >= first ? up : down, middle = start + minutes / 2, body = minutes * .66;
                return `<path d="M${middle} ${at(top).toFixed(2)}V${at(bottom).toFixed(2)}" stroke="${color}" stroke-width="1.25" vector-effect="non-scaling-stroke"/><rect x="${middle - body / 2}" y="${Math.min(at(first), at(close)).toFixed(2)}" width="${body}" height="${Math.max(Math.abs(at(first) - at(close)), tall * .015).toFixed(2)}" fill="${color}"/>`;
            }).join("");
            box.firstElementChild.outerHTML = `<svg viewBox="0 0 ${day} ${tall}" preserveAspectRatio="none" aria-hidden="true">${usual}${drawn}</svg>`;
            return;
        }
        box.classList.remove("mw-up", "mw-down");
        box.classList.add(`mw-${way}`);
        const [, spot, label] = box.children;
        const drawing = `<svg viewBox="0 0 ${day} ${tall}" preserveAspectRatio="none" role="img" aria-label="The S&amp;P 500 since the open">${usual}
<path d="M${points.map(([minute, price]) => `${minute.toFixed(2)} ${at(price).toFixed(2)}`).join(" ")}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>`;
        box.firstElementChild.outerHTML = drawing;
        spot.style.left = `${last[0] / day * 100}%`;
        spot.style.top = `${at(last[1]) / tall * 100}%`;
        label.style.top = `${at(before) / tall * 100}%`;
        label.style.transform = `translateY(${at(before) < tall * .8 ? "15%" : "-115%"})`;
    }

    function tell() {
        const line = document.querySelector(".mw-fresh[data-open]");
        if (!line || !trading()) return;
        const age = now() - Math.max(Date.parse(line.dataset.taken), quick?.state === "REGULAR" ? Date.parse(quick.taken) : 0), live = age < NEW, seconds = Math.max(Math.round(age / 1000), 0);
        const [label, text] = [line.querySelector("b"), line.querySelector("span")];
        const says = live ? ["Live,", seconds < 3 ? "updated just now" : `updated ${seconds} seconds ago`] : ["Market Open.", `Updated ${Math.round(seconds / 60)} minutes ago`];
        if (label.textContent !== says[0]) label.textContent = says[0];
        if (text.textContent !== says[1]) text.textContent = says[1];
        line.classList.toggle("mw-on", live);
    }

    // ---------------------------------------------------------------- asking for them

    let same = 0;
    async function lookQuick() {
        const wanted = country === "us" && address !== "portfolio" && !document.hidden && trading() && document.querySelector("[data-tick], [data-move]");
        if (!wanted) return QUICK;
        const answer = await newest("live/now.json"), found = await answer?.json().catch(() => null);
        if (!found?.quotes) return MISSING;
        const sent = Date.parse(answer.headers.get("date"));
        if (Number.isFinite(sent) && Math.abs(sent - Date.now()) > 2000) skew = sent - Date.now();
        if (quick && found.taken <= quick.taken) return ++same < TRIES ? AGAIN : QUICK;
        const at = Date.parse(found.taken);
        if (now() - at > NEW) return MISSING; // the job that makes it has stopped, and what the page has is newer
        same = 0;
        quick = found;
        for (const [symbol, [price, change, points, when]] of Object.entries(found.quotes)) apply(symbol, { price, change, points, at, when });
        for (const symbol of LINES) {
            const [price, , , time] = found.quotes[symbol] ?? [], kept = since[symbol] ??= [];
            if (time && time !== kept.at(-1)?.[0]) kept.push([time, price]);
        }
        drawLines();
        tell();
        return Math.max(at + QUICK - now(), AGAIN); // right after the next ones are made
    }

    // The page of a market and the list of all: coins trade day and night, and most others while New York sleeps
    async function lookNight() {
        if (country !== "us" || address !== "market" || document.hidden) return;
        const wanted = new Set(all("[data-tick]").map((box) => box.dataset.tick).filter((symbol) => !isNew(quotes.get(symbol)) || quotes.get(symbol).night));
        if (!wanted.size) return;
        const found = await (await newest("live/night.json"))?.json().catch(() => null), at = Date.parse(found?.taken);
        if (!(now() - at < 5 * NEW)) return; // the job that makes it has stopped
        for (const [symbol, [price, change, points, when, before]] of Object.entries(found.quotes)) {
            if (!wanted.has(symbol) || when < quotes.get(symbol)?.when) continue;
            if (typeof change === "number") { apply(symbol, { price, change, points, at, when, night: true }); continue; }
            const { last, day } = document.querySelector(quote("data-of", symbol))?.dataset ?? {}; // the last close that the page knows
            if (!before) continue;
            const same = Math.abs(before / Number(last) - 1) < .0005; // else it is of another day, or of the contract that ended
            apply(symbol, { price, change: price / before - 1, points: price - before, at, when, night: true, since: same ? `since ${day}` : "since an earlier close of this contract" });
        }
    }

    const asked = new Map(); // company -> when its price was asked for
    async function lookNear() {
        if (DRAWN_AGAIN.includes(address) || document.hidden || !trading()) return;
        const near = new Set();
        for (const box of all("[data-tick]")) {
            const { top, bottom, height } = box.getBoundingClientRect(), symbol = box.dataset.tick;
            if (height && bottom > -innerHeight && top < 2 * innerHeight && !(isNew(quotes.get(symbol)) && quick?.quotes[symbol]) && !(Date.now() - asked.get(symbol) < NEAR - 1000)) near.add(symbol);
        }
        near.forEach((symbol) => asked.set(symbol, Date.now()));
        if (!near.size) return;
        const found = await pricesNow([...near]), at = now();
        for (const [symbol, [price, change, , when]] of Object.entries(found)) if (typeof price === "number" && !(when < quotes.get(symbol)?.when)) { // another of Cloudflare's places can be a little behind
            apply(symbol, { price, change, at, when });
        }
    }

    // When a company's price is from, on its own page. site.js leaves a price alone that this has just written
    function say(box, when) {
        const time = new Date(when * 1000).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" }), minutes = Math.floor((now() / 1000 - when) / 60);
        const text = `Price from ${time} New York time, ${minutes < 2 ? "just now" : `${minutes} minutes ago`}.`;
        if (minutes < 90 && box.textContent !== text) box.textContent = text;
        box.parentElement.dataset.written = Date.now();
        const price = box.parentElement.querySelector("b").textContent, figure = document.querySelector('[data-now="Price"]'); // the same price stands under Key Numbers
        if (figure && /^[$₹][\d,.]+$/.test(price)) figure.innerHTML = `<u>${price[0]}</u> ${price.slice(1)}`;
    }

    all(MARKED).forEach((box) => look(box));
    tell();
    setInterval(tell, 1000);
    let timer = 0;
    const round = () => lookQuick().catch(() => MISSING).then((wait) => { clearTimeout(timer); timer = setTimeout(round, wait); });
    round().then(lookNear).catch(console.error);
    follow(lookNear);
    const night = () => lookNight().catch(console.error);
    night();
    setInterval(night, NIGHT);
    setInterval(() => lookNear().catch(console.error), NEAR);
    let left = Date.now();
    document.addEventListener("visibilitychange", () => { if (document.hidden) left = Date.now(); else if (Date.now() - left > QUICK) { clearTimeout(timer); round(); } });
    let still = 0;
    addEventListener("scroll", () => { clearTimeout(still); still = setTimeout(() => lookNear().catch(console.error), 300); }, { passive: true, capture: true });
}
