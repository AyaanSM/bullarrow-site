// The search in the top bar. See search_box.py for what it does and what it is sent.

const MOST_RESULTS = 8;
const MOST_REMEMBERED = 8;
const FEW = 3;

// Capitals don't count, because the names of tools had fewer of them until December 2026
const same = (one, other) => one[0] === other[0] && String(one[1]).toLowerCase() === String(other[1]).toLowerCase();

// The logo of a company or the photo of an investor, which only bullarrow.com has. A file that is missing leaves no gap
function pictureOf([kind, key]) {
    const site = window.offherdSite;
    if (!site || !["stock", "investor"].includes(kind)) return null;
    const picture = document.createElement("img");
    picture.src = `${site.root}/logos/${kind === "stock" ? key.replace(/[^A-Za-z0-9.-]/g, "_") : `investors/${key}`}.webp`;
    picture.alt = "";
    picture.className = kind;
    picture.onerror = () => picture.remove();
    return picture;
}

function remembered(place) {
    try {
        const saved = JSON.parse(window.localStorage.getItem(place));
        return Array.isArray(saved) ? saved.filter(Array.isArray) : [];
    } catch (error) {
        return []; // private windows can refuse storage, and a visitor can edit what is stored
    }
}

function remember(place, list) {
    try {
        window.localStorage.setItem(place, JSON.stringify(list));
    } catch (error) {
        // The search still works, it just won't remember.
    }
}

// Without capitals and accents, so that Francois finds François
const plain = (text) => text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

const MARKETS = new Set(["commodity", "crypto", "currency", "index", "rate"]), WITH_TICKER = new Set(["stock", "fund", "etf"]);

// Lower is better: the ticker itself, how a ticker starts, how the name starts, a word in it, then anywhere.
// Among the largest companies the name counts as much as the ticker: "app" means Apple to more people than AppLovin.
function rank([kind, key, label, also], text, large) {
    const name = plain(label);
    if (MARKETS.has(kind)) { // "gold" is gold before it is Gold Fields, but "go" could be anything
        const names = [name, ...plain(also).split(", ")];
        if (names.includes(text)) return 0;
        const starts = names.filter((other) => other.startsWith(text));
        // "japan" means the country before it means Japanese yen
        if (starts.length) return text.length < 3 ? 2.5 : kind === "currency" && starts.every((other) => /\w/.test(other[text.length])) ? 1.5 : 1;
    } else if (WITH_TICKER.has(kind)) {
        const ticker = name.split(", ")[0];
        if (ticker === text) return large ? 0 : 0.5;
        if (name.startsWith(text, ticker.length + 2) || (also && plain(also).split(", ").some((other) => other.startsWith(text)))) return large && text.length > 2 ? 0 : 1;
        if (ticker.startsWith(text)) return 2;
    } else if (name.startsWith(text)) return 1;
    // Other names of a page or list: "IPO" means New Listings before it means a company with these letters
    if (["tool", "screen"].includes(kind) && also && plain(also).split(", ").some((other) => other === text || (text.length > 4 && other.startsWith(text)))) return 1;
    const at = name.indexOf(text);
    if (at < 0) return also && plain(also).includes(text) ? 5 : -1;
    return /[\s(&-]/.test(name[at - 1] ?? " ") ? 3 : 4;
}

// How many letters to add, drop, change or swap with a neighbor to turn one word into another
function lettersApart(one, other) {
    let before = [], last = [...Array(other.length + 1).keys()];
    for (let i = 1; i <= one.length; i++) {
        const row = [i];
        for (let j = 1; j <= other.length; j++) {
            const same = one[i - 1] === other[j - 1];
            row[j] = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (same ? 0 : 1));
            if (i > 1 && j > 1 && one[i - 1] === other[j - 2] && one[i - 2] === other[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
        }
        before = last;
        last = row;
    }
    return last[other.length];
}

const inWords = (text) => plain(text).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
const LARGE = 40;
const largest = new WeakMap(); // the first stocks of each list, which has the largest companies in front
function largestOf(options) {
    if (!largest.has(options)) largest.set(options, new Set(options.filter(([kind]) => kind === "stock").slice(0, LARGE)));
    return largest.get(options);
}
const optionWords = new WeakMap(); // kept, because every key press looks at thousands of names

// How far a misspelled search is from an option, or -1 if they have nothing to do with each other. Every word typed has
// to be close to some word of the option, in any order. A word can still be unfinished.
function distance(option, typed) {
    if (!optionWords.has(option)) optionWords.set(option, inWords(`${option[2]} ${option[3] ?? ""}`));
    let total = 0;
    for (const word of typed) {
        const most = word.length < 3 ? 0 : word.length < 4 ? (typed.length > 1 ? 1 : 0) : word.length < 5 ? 1 : word.length < 9 ? 2 : 3;
        let least = Infinity;
        for (const other of optionWords.get(option)) {
            const allowed = other[0] !== word[0] && word.length < 6 ? word.length - 4 : most; // a wrong first letter is rare in a short name
            if (Math.abs(other.length - word.length) <= allowed) {
                const whole = lettersApart(word, other);
                if (whole <= allowed) least = Math.min(least, whole);
            }
            if (other.length > word.length) {
                const start = lettersApart(word, other.slice(0, word.length));
                if (start <= allowed) least = Math.min(least, start + 0.5);
            }
        }
        if (least === Infinity) return -1;
        total += least;
    }
    return total;
}

// Prices of today beside the stocks that were found, where the page can ask for them: bullarrow.com gives that way along as data.prices
const PRICES_WAIT = 120, PRICES_KEEP = 60_000; // ms after the last key, and until a price is asked for again
const known = new Map(); // {ticker: [when it was asked for, its price or nothing]}

function priceOf(ticker, money) {
    const [price, change] = known.get(ticker)?.[1] ?? [];
    if (!(price > 0)) return null;
    const part = document.createElement("small");
    part.className = "price";
    part.textContent = `${money}${price.toLocaleString(money === "$" ? "en-US" : "en-IN", { minimumFractionDigits: 2, maximumFractionDigits: price < 1 ? 4 : 2 })}`;
    if (Number.isFinite(change)) {
        const today = document.createElement("em"), percent = Math.round(change * 1e4) / 100;
        today.textContent = `${percent < 0 ? "\u2212" : percent > 0 ? "+" : ""}${Math.abs(percent).toFixed(2)}%`;
        today.className = percent < 0 ? "down" : percent > 0 ? "up" : "";
        part.append(today);
    }
    return part;
}

// A name in parts, with the typed letters marked where a word of it starts with them
function marked(name, typed) {
    const text = plain(typed.trim()), whole = plain(name);
    const at = text && whole.length === name.length ? [...whole.matchAll(/[\p{L}\p{N}]+/gu)].find(({ index }) => whole.startsWith(text, index))?.index ?? -1 : -1;
    if (at < 0) return [name];
    const found = document.createElement("mark");
    found.textContent = name.slice(at, at + text.length);
    return [name.slice(0, at), found, name.slice(at + text.length)];
}

const best = (options, measure) => options
    .map((option) => [measure(option), option])
    .filter(([place]) => place >= 0)
    .sort((one, other) => one[0] - other[0]) // keeps the order of options that rank the same
    .slice(0, MOST_RESULTS)
    .map(([, option]) => option);

// Words after or before a company's name that ask for one part of its page: [what the result says, the part, the words]
const TOPICS = [
    ["Debt", "debt-due", "debt|debts|loans|bonds|borrowing|debt due"],
    ["Earnings and Forecasts", "estimates", "earnings|earnings date|next earnings|forecast|forecasts|estimate|estimates|eps|guidance|analysts|analyst|price target|target price|target|prediction|outlook"],
    ["Is the Price Fair?", "the-price", "overvalued|undervalued|valuation|fair value|expensive|cheap|worth|p/e|pe|pe ratio|p/e ratio|fair price"],
    ["Who Owns It", "investors", "owners|owner|ownership|investors|shareholders|holders|insiders|insider trading|who owns|who owns the most of"],
    ["News", "the-news", "news|latest news|headlines|why is|why did"],
    ["Financials", "financials", "financials|financial statements|revenue|sales|profit|profits|net income|income statement|margins|margin"],
    ["Balance Sheet", "balance-sheet", "balance sheet|assets|cash"],
    ["Cash Flow", "cash-flow", "cash flow|free cash flow"],
    ["Competitors", "peers", "competitors|competitor|peers|rivals"],
    ["Returns", "returns", "returns|return|performance"],
    ["Chart", "chart", "price history|history|graph"],
    ["Business", "the-business", "business|what does|business model"],
].map(([name, part, words]) => [name, part, words.split("|")]);
const FILLER = /^(is|are|of|the|for|in|s|did|do|does|what|who|how|when|much|a|its|has|have|go|up|down|falling|rising|dropping|today)$/;

// "Apple debt", "is Tesla overvalued" and "who owns Apple": the part that is asked for and what is left of the words, or nothing
function topicOf(text) {
    const words = text.replace(/['\u2019]s\b/g, "").replace(/[?!.,]+(?= |$)/g, "").split(/ +/).filter(Boolean);
    if (TOPICS.some(([, , asked]) => asked.includes(words.join(" ")))) return null; // "PE ratio" names no company
    let best = null;
    for (const [name, part, asked] of TOPICS) for (const phrase of asked) {
        const those = phrase.split(" ");
        for (let at = 0; at + those.length <= words.length; at++) {
            if (those.length < words.length && those.length > (best?.length ?? 0) && those.every((word, i) => word === words[at + i])) best = { name, part, length: those.length, rest: words.toSpliced(at, those.length) };
        }
    }
    if (!best) return null;
    while (best.rest.length > 1 && FILLER.test(best.rest[0])) best.rest.shift();
    while (best.rest.length > 1 && FILLER.test(best.rest.at(-1))) best.rest.pop();
    return { ...best, rest: best.rest.join(" ") };
}

// "Apple vs Microsoft" and "compare Apple and Microsoft": the names on both sides, or nothing
function sidesOf(text) {
    const compared = text.startsWith("compare "), sides = text.replace(/^compare /, "").split(compared ? / +(?:vs\.?|versus|and|with|to|or) +|, */ : / +(?:vs\.?|versus) +/);
    return sides.length > 1 && sides.every(Boolean) ? sides : null;
}

const SPARE = / +(prices?|stocks?|shares?|charts?|today|etfs?|funds?|futures|coin)$/; // "gold price", "apple stock"
const MUTUAL_FUND = /^[a-z]{4}x$/i;

// What matches the search, and whether that took guessing at the spelling
function find(options, typed, notYet = []) {
    const text = plain(typed.trim());
    if (!text) return { found: [], guessed: false };
    const large = largestOf(options), exact = best(options, (option) => rank(option, text, large.has(option)));
    const words = inWords(text);
    if (!exact.length && SPARE.test(text)) return find(options, text.replace(SPARE, ""), notYet);
    const stocks = options.filter(([kind]) => kind === "stock"), sides = exact.length ? null : sidesOf(text);
    if (sides) {
        const those = sides.slice(0, 5).map((side) => find(stocks, side)), firsts = those.map(({ found }) => found[0]).filter(Boolean);
        if (firsts.length === those.length && new Set(firsts).size === firsts.length) return {
            found: [["compare", firsts.map(([, key]) => key).join(","), `Compare ${firsts.map(([, , label]) => label.split(", ").slice(1).join(", ")).join(" and ")}`], ...firsts],
            guessed: those.some(({ guessed }) => guessed),
        };
    }
    const topic = exact.length ? null : topicOf(text);
    if (topic) { // only for a company that is there without guessing, or with a slip in its name
        const { found, guessed } = find(stocks, topic.rest, notYet);
        const [first] = found;
        if (first && (guessed || rank(first, topic.rest, true) < 4)) return { found: [[...first, topic], ...found.slice(0, 3)], guessed };
    }
    if (!exact.length && notYet.includes(text)) return { found: [], guessed: false };
    if (exact.length) { // Cohn is a stock, but it could also be meant for Steve Cohen
        const near = exact.length < FEW && !exact.some(([kind]) => kind === "investor")
            ? options.filter((option) => option[0] === "investor" && Math.abs(distance(option, words) - 0.75) < 0.5) : [];
        // "Aple" is the ticker of a small company, but far more people mean Apple
        const slips = text.length > 3 && words.length === 1 && !exact.some((option) => large.has(option) || rank(option, text, false) < 0.5)
            ? options.filter((option) => large.has(option) && lettersApart(text, inWords(option[2].split(", ")[1])[0] ?? "") === 1) : [];
        return { found: [...slips, ...exact, ...near].slice(0, MOST_RESULTS), guessed: false };
    }
    // Of two equally close names, the company itself before the investor of that name
    const far = (option) => { const apart = distance(option, words); return apart > 0 && option[0] === "investor" ? apart + 0.1 : apart; };
    return { found: words.length ? best(options, (option) => far(option)) : [], guessed: true };
}

function build(root) {
    const input = root.querySelector("input");
    const panel = root.querySelector(".panel");
    const head = root.querySelector(".head");
    const title = head.querySelector("span");
    const clear = head.querySelector("button");
    const list = root.querySelector("ul");
    const nothing = root.querySelector(".nothing");
    const box = { data: null, pick: null };
    const empty = root.querySelector(".empty");
    let asking = 0;
    let shown = [];
    let active = -1;

    const close = () => {
        panel.hidden = true;
        active = -1;
        input.setAttribute("aria-expanded", "false");
        input.removeAttribute("aria-activedescendant");
    };

    // Never lower than what the keyboard of a phone leaves free. A longer list scrolls by itself
    const fit = () => {
        const seen = window.visualViewport;
        if (!panel.hidden && seen) panel.style.maxHeight = `${Math.max(seen.offsetTop + seen.height - panel.getBoundingClientRect().top - 10, 150)}px`;
    };
    window.visualViewport?.addEventListener("resize", fit);
    window.visualViewport?.addEventListener("scroll", fit);
    window.addEventListener("scroll", fit, { passive: true });

    const mark = (index) => {
        active = index;
        [...list.children].forEach((row, at) => row.setAttribute("aria-selected", String(at === index)));
        if (index < 0) input.removeAttribute("aria-activedescendant");
        else input.setAttribute("aria-activedescendant", list.children[index].id);
    };

    // Puts the prices in once they are here, unless the list has changed since
    const askPrices = () => {
        clearTimeout(asking);
        const { prices, money } = box.data, those = shown;
        if (!prices) return;
        const stale = () => those.filter(([kind, key]) => kind === "stock" && !(Date.now() - (known.get(key)?.[0] ?? 0) < PRICES_KEEP)).map(([, key]) => key);
        if (stale().length) asking = setTimeout(async () => {
            const asked = stale(), found = await prices(asked).catch(() => null);
            if (!found) return;
            for (const ticker of asked) known.set(ticker, [Date.now(), found[ticker]]);
            if (shown !== those || panel.hidden) return;
            shown.forEach(([kind, key], at) => {
                const price = kind === "stock" && priceOf(key, money);
                if (price) list.children[at].querySelector("small").replaceWith(price);
            });
        }, PRICES_WAIT);
    };

    const show = () => {
        empty.hidden = input.value === "";
        const typing = input.value.trim() !== "";
        const { options, place, kinds, first, missing, noFund, notYet } = box.data, typed = input.value.trim();
        const unknown = noFund && MUTUAL_FUND.test(typed) ? noFund.replace("{typed}", () => typed.toUpperCase()) : "";
        const pick = (keys) => keys.map((key) => options.find((option) => same(option, key))).filter(Boolean);
        // A remembered stock or screen that has since left the app is passed over
        const past = typing ? [] : pick(remembered(place));
        const { found, guessed } = typing ? find(options, input.value, notYet) : { found: past.length ? past : pick(first), guessed: false };
        shown = found;
        if (!typing && !shown.length) return close(); // nothing to offer yet
        title.textContent = guessed ? `${unknown || "No exact match."} Did you mean:` : past.length ? "Recent Searches" : "Well Known";
        clear.hidden = !past.length;
        head.hidden = typing && !(guessed && shown.length);
        nothing.textContent = unknown || missing.replace("{typed}", () => typed);
        nothing.hidden = shown.length > 0;
        list.hidden = shown.length === 0;
        list.replaceChildren(...shown.map(([kind, , label, , topic], at) => {
            const row = document.createElement("li");
            row.id = `found-${at}`;
            row.setAttribute("role", "option");
            const name = document.createElement("span");
            const [ticker, ...rest] = label.split(", ");
            if (WITH_TICKER.has(kind) && rest.length) { // "AAPL, Apple Inc." shows the name first, as that is what most people read
                const company = document.createElement("b"), code = document.createElement("i");
                company.append(...marked(rest.join(", "), guessed ? "" : input.value));
                code.append(...marked(ticker, guessed ? "" : input.value));
                if (topic) company.append(` \u00b7 ${topic.name}`);
                name.append(company, code);
            } else name.append(...marked(label, guessed ? "" : input.value));
            const what = (kind === "stock" && priceOf(shown[at][1], box.data.money)) || document.createElement("small");
            if (!what.className) what.textContent = kinds[kind];
            const picture = pictureOf(shown[at]);
            row.append(...(picture ? [picture] : []), name, what);
            row.addEventListener("pointermove", () => active !== at && mark(at));
            row.addEventListener("click", () => choose(shown[at]));
            return row;
        }));
        panel.hidden = false;
        fit();
        panel.scrollTop = 0;
        input.setAttribute("aria-expanded", "true");
        mark(typing && shown.length ? 0 : -1);
        askPrices();
    };

    const choose = ([kind, key, , , topic]) => {
        const { place } = box.data;
        const past = remembered(place).filter((item) => !same(item, [kind, key]));
        if (kind !== "compare") remember(place, [[kind, key], ...past].slice(0, MOST_REMEMBERED));
        input.value = "";
        empty.hidden = true;
        close();
        input.blur();
        box.pick(topic ? [kind, key, topic.part] : [kind, key]);
    };

    const go = root.querySelector(".go");
    go.addEventListener("pointerdown", (event) => event.preventDefault()); // as in the panel
    go.addEventListener("click", (event) => {
        event.preventDefault();
        if (input.value.trim() && !box.data) return; // the list of names is still on its way
        if (input.value.trim() && panel.hidden) show();
        if (input.value.trim() && shown.length) choose(shown[Math.max(active, 0)]);
        else input.focus();
    });
    empty.addEventListener("pointerdown", (event) => event.preventDefault());
    empty.addEventListener("click", (event) => {
        event.preventDefault();
        input.value = "";
        input.focus();
        show();
    });
    // "/" goes to the search from anywhere on the page, unless somebody is typing
    window.addEventListener("keydown", function slash(event) {
        if (!root.isConnected) return window.removeEventListener("keydown", slash);
        if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented || !root.offsetParent) return;
        const [target] = event.composedPath();
        if (target.matches?.("input, textarea, select, [contenteditable]")) return;
        event.preventDefault();
        input.focus();
    });
    input.addEventListener("input", show);
    input.addEventListener("focus", show);
    input.addEventListener("click", () => panel.hidden && show());
    input.addEventListener("blur", close);
    // Pressing inside the panel must not take the focus, or it would close before the click arrives
    panel.addEventListener("pointerdown", (event) => event.preventDefault());
    panel.addEventListener("mousedown", (event) => event.preventDefault());
    clear.addEventListener("click", () => {
        remember(box.data.place, []);
        close();
    });
    input.addEventListener("keydown", (event) => {
        if (event.isComposing) return;
        if (event.key === "Escape") {
            if (panel.hidden && !input.value) input.blur();
            else if (panel.hidden) input.value = "", empty.hidden = true;
            close();
        } else if (event.key === "Enter") {
            if (active >= 0) choose(shown[active]);
        } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            if (panel.hidden) show();
            else if (shown.length) {
                const step = event.key === "ArrowDown" ? 1 : -1;
                mark(active < 0 && step < 0 ? shown.length - 1 : (active + step + shown.length) % shown.length);
            }
        }
    });
    return box;
}

const boxes = new WeakMap();

export default function ({ data, parentElement, setTriggerValue }) {
    const root = parentElement.querySelector(".search");
    if (!boxes.has(root)) boxes.set(root, build(root));
    const box = boxes.get(root);
    box.data = data;
    const input = root.querySelector("input");
    input.placeholder = data.hint;
    const go = root.querySelector(".go");
    go.hidden = !data.button;
    go.textContent = data.button ?? "";
    input.setAttribute("aria-label", data.hint);
    lookAfterPage();
    box.pick = (found) => setTriggerValue("found", found);
}
