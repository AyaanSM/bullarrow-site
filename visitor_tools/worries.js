// The page Company Fears. data-pro marks what a paid part can close one day (docs/company-worries.md); today all of it is open. The words of all companies lie in 512 files, so a search loads one or two small ones, and a company's own
// sentences come when somebody opens it. stem(), wordsOf() and drawer() do the same as in company_worries.py.

const SMALL = new Set("a an the and or of to in on at by for from with without as is are was were be been being it its this that these those we our us you your they their them he she his her which who whom what when where why how if not no nor any all some such other others may might could can cannot will would shall should must do does did has have had having than then there here also into over under up down out about after before between during including include well more most less least each both either neither only own same so too very because due while however therefore thus further among through against upon until per etc".split(" "));
const DRAWERS = 512, FIRST = 10, MORE = 40, SHOWN = 3, AROUND = 260, ROWS = 5, OWN = globalThis.innerWidth < 640 ? 3 : 5;
const LABELS = { 1: "Rewritten paragraph", 2: "New paragraph" };
const clean = (text) => text.replace(/^(?:[•●▪■·–-]\s*(?:\|\s*)?|o\s+(?=[A-Z]))/, "");
const heading = (text = "") => (text.split(/\s+/).length > 2 && text.split(/\s+/).length < 25 && /^[A-Z]/.test(text) && !/[;:,]$/.test(text) ? text : ""); // the short line above a paragraph
const ALIKE = .3; // share of two sentences' words that both have, for one to count as the other in new words
const opening = (text) => { const first = text.split(/(?<=[.;!?])\s+(?=[A-Z“"])/)[0]; return first.length <= TITLE ? first : `${first.slice(0, first.lastIndexOf(" ", TITLE)).replace(/[,;:]$/, "")} …`; };
// What a paragraph without a heading is about: its first whole sentence that speaks of harm, or its first words
const GIST = 220, bareText = (text) => text.toLowerCase().replace(/[^a-z0-9]/g, "");
const gist = (text) => text.split(/(?<=[.;!?])\s+(?=[A-Z“"])/).find((one) => /^[A-Z]/.test(one) && /[.!?]$/.test(one) && one.length <= GIST && RISKY.test(one) && !/^(?:These|This|Such|Those|It|They|If (?:this|any of these|we are unable to do so))\b/.test(one)) ?? opening(text);
const sentence = (text, [from, to]) => { // the one that has the word, or the piece around it
    const [start, end] = around(text, [from, to]), whole = text.slice(start, end).trim();
    if (whole.length <= GIST) return whole;
    const first = from - start > 60 ? text.indexOf(" ", from - 50) + 1 : start, last = Math.min(end, text.lastIndexOf(" ", first + 170));
    return `${first > start ? "… " : ""}${text.slice(first, Math.max(last, to))}${last < end ? " …" : ""}`;
};
const LARGE = 8, FEW = globalThis.innerWidth < 640 ? 5 : 6, LONG = 420, TITLE = 130; // companies on the first tab, new paragraphs of a company, letters of a sentence, and letters of a title, before the rest is asked for
// The three tabs, each with its address, its name and what can be typed there. Rankings has filters instead
const TABS = [["", "Companies", "Find a company"], ["topics", "Topics", "Try tariffs or AI"], ["rankings", "Rankings", ""], ["scares", "Scares", ""]];
const pathTo = (tab, name) => `<nav class="cw-path" aria-label="Where you are"><button data-tab="${tab}">${TABS.find(([which]) => which === tab)[1]}</button><i aria-hidden="true">›</i><span>${name}</span></nav>`;
const SEC = "https://www.sec.gov/Archives/edgar/data/";
const files = new Map();

function stem(word) {
    word = word.replace(/'s$/, "").replace(/'+$/, "");
    if (word.length > 4 && word.endsWith("ies")) return `${word.slice(0, -3)}y`;
    return word.length > 3 && word.endsWith("s") && !/(ss|us|is)$/.test(word) ? word.slice(0, -1) : word;
}
const plain = (text) => text.toLowerCase().replace(/[’‘]/g, "'").replace(/‑/g, "-");
const wordsOf = (text) => (plain(text).match(/[a-z0-9][a-z0-9&'-]*/g) ?? []).map(stem);
function drawer(term) {
    let number = 0;
    for (const letter of term.split(" ")[0]) number = (number * 31 + letter.charCodeAt(0)) % 2 ** 32;
    return number % DRAWERS;
}
const load = (address) => {
    if (!files.has(address)) files.set(address, fetch(address).then((answer) => { if (!answer.ok) throw new Error(`${address}: ${answer.status}`); return answer.json(); }).catch((error) => { files.delete(address); throw error; }));
    return files.get(address);
};
function places(text) {
    let last = -1;
    return text ? text.split(".").map((step) => (last += parseInt(step, 36))) : [];
}
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const count = (number, one, many) => `${number.toLocaleString("en-US")} ${number === 1 ? one : many}`;
const worth = (value) => { const [size, unit] = [[1e12, "T"], [1e9, "B"], [1e6, "M"]].find(([size]) => value >= size * .9995) ?? []; return size ? `$${(value / size).toFixed(value < size * 99.95 && unit !== "M" ? 1 : 0)}${unit}` : ""; };
const monthOf = (text) => new Date(`${text}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
const day = (text) => new Date(`${text}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

// What to look up for a search: pairs of neighbors where both words count, and single words otherwise
function termsOf(words) {
    const found = [], covered = new Set();
    words.forEach((word, place) => {
        if (place && !SMALL.has(word) && !SMALL.has(words[place - 1])) { found.push(`${words[place - 1]} ${word}`); covered.add(place).add(place - 1); }
    });
    words.forEach((word, place) => { if (!covered.has(place) && !SMALL.has(word)) found.push(word); });
    return found;
}

async function find(folder, words) {
    let both = null;
    for (const term of termsOf(words)) {
        const row = (await load(`${folder}/words/${drawer(term)}.json`))[term], sets = row ? [places(row[2]), places(row[3])] : [[], []];
        both = both ? both.map((list, year) => { const there = new Set(sets[year]); return list.filter((place) => there.has(place)); }) : sets;
    }
    const [now, old] = both, before = new Set(old), after = new Set(now), asked = termsOf(words), row = asked.length === 1 ? (await load(`${folder}/words/${drawer(asked[0])}.json`))[asked[0]] : null;
    return { now, old, past: row?.[4] ?? null, started: now.filter((place) => !before.has(place)), stopped: old.filter((place) => !after.has(place)) };
}

// Where the words stand in a text: [[start, end]]
function hits(text, words) {
    const all = [...plain(text).matchAll(/[a-z0-9][a-z0-9&'-]*/g)].map((match) => [stem(match[0]), match.index, match.index + match[0].length]), found = [];
    for (let place = 0; place + words.length <= all.length; place += 1) {
        if (words.every((word, step) => all[place + step][0] === word) || (words.length === 1 && all[place][0].split("-").some((piece) => stem(piece) === words[0]))) found.push([all[place][1], all[place + words.length - 1][2]]);
    }
    return found;
}

// The first mention with whole sentences around it, or what comes near that where sentences are long
function around(text, [from, to]) {
    const ends = [0, ...[...text.matchAll(/(?<!\bU\.S|\bInc|\bCorp|\bNo|\bv)[.;!?]["”)]?\s+(?=["“(]?[A-Z])/g)].map((match) => match.index + match[0].length), text.length];
    let start = Math.max(...ends.filter((end) => end <= from)), end = Math.min(...ends.filter((one) => one >= to));
    if (from - start > AROUND * 1.6) start = text.indexOf(" ", from - AROUND) + 1;
    if (end - to > AROUND * 1.6) end = text.lastIndexOf(" ", to + AROUND);
    for (const next of ends) if (next > end && next - start < AROUND * 1.6) end = next;
    return [start, end];
}
const RISKY = /\b(could|may|might|adverse|adversely|harm|harmed|reduce|reduced|decline|decrease|negatively|disrupt|disruption|loss|losses|impair)\b/i;

function quote([text], found, label) {
    const [start, end] = around(text, found[0]);
    let out = start ? "… " : "", at = start;
    for (const [from, to] of found) if (from >= at && to <= end) { out += `${safe(text.slice(at, from))}<mark>${safe(text.slice(from, to))}</mark>`; at = to; }
    return `<blockquote${label ? ' class="cw-new"' : ""}>${label ? `<small>${label}</small>` : ""}${out}${safe(text.slice(at, end))}${end < text.length ? " …" : ""}</blockquote>`;
}

// The stocks in the visitor's portfolio and watchlist, which are only in this browser
function ownStocks() {
    const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
    const [portfolio, watchlist] = ["portfolio", "watchlist"].map(kept);
    return new Set([...(Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(watchlist) ? watchlist : [])].filter((ticker) => typeof ticker === "string"));
}
// Which of the visitor's stocks sent a report since their last visit. kept: {seen: ms, now: {ticker: day of its report}, before: the same at the visit before}.
// A stock that wasn't in their lists then isn't news. PAUSE away makes the next look a new visit, as in tools.js
const PAUSE = 30 * 60e3;
function sinceVisit(kept, reports, now) {
    const old = kept?.now && typeof kept.now === "object" ? kept : null, before = !old ? null : now - old.seen > PAUSE ? old.now : old.before ?? null;
    return { news: Object.keys(reports).filter((ticker) => before?.[ticker] && reports[ticker] > before[ticker]), first: !before, next: { seen: now, now: reports, before } };
}
const fileOf = (ticker) => ticker.replace(/[^A-Za-z0-9.-]/g, "_");
const shortName = (name) => name.replace(/ \((?:The|Class [A-Z])\)$/, "").replace(/,? (Inc|Corp|Corporation|Company|Co|Ltd|Limited|plc|PLC|N\.V|S\.A)\.?$/i, "").replace(/ (?:&|and)$/, "");
const inTitle = (label) => label.replace(/ [a-z]/g, (letter) => letter.toUpperCase());
const FEWEST_IN_SECTOR = 50; // companies, for a share that says something

// What was taken out of a paragraph and what was put in, word by word: the longest row of words that both have stays
function redline(before, after) {
    const [one, two] = [before, after].map((text) => text.split(/\s+/)), wide = two.length + 1;
    if (one.length * two.length > 4e6) return `<del>${safe(before)}</del> <ins>${safe(after)}</ins>`;
    const long = new Uint16Array((one.length + 1) * wide), bare = (word) => word.toLowerCase().replace(/[^a-z0-9$%]/g, "") || word;
    const [first, second] = [one, two].map((list) => list.map(bare));
    for (let i = one.length - 1; i >= 0; i -= 1) for (let j = two.length - 1; j >= 0; j -= 1) long[i * wide + j] = first[i] === second[j] ? long[(i + 1) * wide + j + 1] + 1 : Math.max(long[(i + 1) * wide + j], long[i * wide + j + 1]);
    const parts = []; // [kind, words]: 0 stayed, 1 out, 2 in
    const put = (kind, word) => { if (parts.at(-1)?.[0] === kind) parts.at(-1)[1].push(word); else parts.push([kind, [word]]); };
    let i = 0, j = 0;
    while (i < one.length || j < two.length) {
        if (i < one.length && j < two.length && first[i] === second[j]) { put(0, two[j]); i += 1; j += 1; } else if (j >= two.length || (i < one.length && long[(i + 1) * wide + j] >= long[i * wide + j + 1])) { put(1, one[i]); i += 1; } else { put(2, two[j]); j += 1; }
    }
    // One or two words that stayed between two changes are easier to read as part of them
    const calm = parts.flatMap(([kind, words], at) => (kind === 0 && words.length < 3 && at && at < parts.length - 1 ? [[1, words], [2, words]] : [[kind, words]])), out = [];
    for (let at = 0; at < calm.length;) {
        if (!calm[at][0]) { out.push(safe(calm[at][1].join(" "))); at += 1; continue; }
        const gone = [], come = [];
        for (; at < calm.length && calm[at][0]; at += 1) (calm[at][0] === 1 ? gone : come).push(...calm[at][1]);
        if (gone.length) out.push(`<del>${safe(gone.join(" "))}</del>`);
        if (come.length) out.push(`<ins>${safe(come.join(" "))}</ins>`);
    }
    return out.join(" ");
}
// The longest piece that was put in, and how much of the paragraph is new, in percent
function newest(line) {
    const bits = [...line.matchAll(/<ins>(.*?)<\/ins>/gs)].map((match) => match[1].replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")), size = (text) => text.split(/\s+/).filter(Boolean).length;
    const whole = (text) => { const at = text.search(/[.;] [A-Z]/) + 1; return at && size(text.slice(at)) > 5 ? text.slice(at).trim() : text; }, longest = bits.map(whole).reduce((one, other) => (size(other) + 6 * /^[A-Z]/.test(other) > size(one) + 6 * /^[A-Z]/.test(one) ? other : one), ""), words = longest.split(" "), all = line.replace(/<del>.*?<\/del>/gs, "").replace(/<[^>]*>/g, "").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ").split(/(?<=[.;!?])\s+(?=[A-Z“"])/);
    const told = bits.toSorted((one, other) => size(other) - size(one)).filter((bit) => size(bit) > 3).map((bit) => all.find((one) => one.length <= GIST && /^[A-Z].*[.!?]$/.test(one) && !/\b(?:them|their|these|such|this|it)\b/i.test(one) && one.includes(whole(bit)))).find(Boolean); // the sentence with the longest new piece
    return [null, told ? told : size(longest) > 3 ? (words.length > 18 ? `${words.slice(0, 18).join(" ")} …` : longest) : "", bits.reduce((sum, text) => sum + size(text), 0) / Math.max(size(line.replace(/<del>.*?<\/del>/gs, "").replace(/<[^>]*>/g, "")), 1) * 100];
}
const FEW_FALLS = 4;
const BY_AI = { view: "scares", name: "AI News", title: "Days on Which AI Scared Investors", what: "news about AI", rule: "an AI company showed or said something", feared: "Had Already Named AI as a Danger to Their Business" };
const HOUSE = { view: "leaders", name: "White House", title: "Days on Which the White House Scared Investors", what: "news from the White House", rule: "the president or the government announced something", feared: "Had Already Written About This Kind of Risk" };
const signed = (value) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(Math.abs(value) < 99.95 ? 1 : 0)}%`;
const tone = (value) => (value > 0 ? "cw-up" : value < 0 ? "cw-down" : "");
// A list as a file that Excel opens. A name that begins like a formula stays a name
const asFile = (rows) => `\ufeff${rows.map((row) => row.map((value) => `"${String(value ?? "").replace(/^([=+@-])(?![\d.]+$)/, "'$1").replace(/"/g, '""')}"`).join(",")).join("\r\n")}`;
function download(rows, name) {
    const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([asFile(rows)], { type: "text/csv" })), download: `${name}.csv` });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
const LASTING = globalThis.innerWidth < 640 ? 5 : 8; // fears of the longer view
const IN_FILE = 100, PAGE = globalThis.innerWidth < 640 ? 10 : 25, FEW_REPORTS = 30; // companies in a file and in a step of the table, and reports of a month for a share that says something
const SIZES = [["Any Size", 0, Infinity], ["Over $100B", 1e11, Infinity], ["$10B to $100B", 1e10, 1e11], ["$2B to $10B", 2e9, 1e10], ["Under $2B", 1, 2e9]];

export default function ({ data, parentElement: root }) {
    if (root.querySelector(".cw")) return;
    const { folder, lead: [lead], spread, faded } = data, box = document.createElement("div"), site = folder.split("/worries/")[0], [before, year] = data.years;
    const number = (value) => value.toLocaleString("en-US");
    const logo = (ticker) => `<img class="logo" src="${site}/logos/${fileOf(ticker)}.webp" alt="" loading="lazy">`;
    const hideMissing = (part) => { for (const image of part.querySelectorAll("img.logo")) image.onerror = () => { image.style.visibility = "hidden"; }; }; // the names stay in one line
    const month = (text) => new Date(`${text}-15T12:00:00Z`).toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
    const bars = (now, old) => { const most = Math.max(now, old); return `<div class="cw-change"><span>${before}</span><i style="width:${old / most * 100}%"></i><b>${number(old)}</b><span>${year}</span><i style="width:${now / most * 100}%"></i><b>${number(now)}</b></div>`; };
    // The share of the reports of each year that name something, the oldest first. several is how many companies did in the years before the last two
    const several = (past, old, now) => [...past, old, now].map((many, at) => many / data.reports[at] * 100);
    const yearsOf = (all) => all.map((_, at) => year - all.length + 1 + at), percent = (value) => (value > 0 && value < 1 ? "&lt;1%" : `${Math.round(value)}%`);
    const years = (all, companies = null) => { const most = Math.max(...all); return `<div class="cw-years">${all.map((share, at) => `<span><b>${percent(share)}</b><i style="height:${Math.max(share / most * 100, 1)}%"></i><small>${yearsOf(all)[at]}</small>${companies ? `<small>${number(companies[at])}</small>` : ""}</span>`).join("")}</div>`; };
    const small = (all) => { return `<i class="cw-few" aria-hidden="true">${all.map((share) => `<u style="height:${Math.max(share, 4)}%"></u>`).join("")}</i>`; };
    // What companies have feared for years: the most common fears of today, each with its share in every year
    function lasting() {
        if (!data.fears) return "";
        const rise = ([, , all]) => all.at(-1) - all[0], list = data.fears.toSorted((one, other) => rise(other) - rise(one)), up = list[0], first = yearsOf(up[2])[0];
        return `<section class="cw-lasting"><h2>${percent(up[2].at(-1))} of companies now name ${safe(up[1])} in their risks, up from ${percent(up[2][0])} in ${first}</h2><p class="cw-calm">Share of each year's reports that name it, largest rise since ${first} first. Press one to see who does.</p><div class="cw-row cw-head"><b></b><span>${first} to ${year}</span><span>${first}</span><span>${year}</span></div>${list.map(([label, word, all], place) => `<button class="cw-row" data-word="${safe(word)}"${place >= LASTING ? " hidden" : ""}><b>${safe(label)}</b>${small(all)}<span>${percent(all[0])}</span><span>${percent(all.at(-1))}</span></button>`).join("")}${list.length > LASTING ? `<button class="cw-all" data-rest>Show ${list.length - LASTING} More</button>` : ""}<p class="cw-note">From ${number(data.reports.reduce((sum, one) => sum + one, 0))} yearly reports of companies that still send one. How often a fear is named isn't how likely it is.</p></section>`;
    }
    let turn = 0;
    // With shares, both numbers are the part of all companies in percent, as in the longer view
    const rows = (list, shares = false) => `<div class="cw-row cw-head"><b></b><span>${before}</span><span>${year}</span><span>Change</span></div>${list.map(([label, word, now, old, , , , why], place) => `<button class="cw-row" data-word="${safe(word)}"${place >= ROWS ? " hidden" : ""}><b>${safe(label)}${why ? `<small>${safe(why)}</small>` : ""}</b>${shares ? `<span>${percent(old / data.companies * 100)}</span><span>${percent(now / data.companies * 100)}</span><span>${now > old ? "+" : "−"}${(Math.abs(now - old) / data.companies * 100).toFixed(1)}</span>` : `<span>${number(old)}</span><span>${number(now)}</span><span>${now > old ? "+" : "−"}${number(Math.abs(now - old))}</span>`}</button>`).join("")}${list.length > ROWS ? `<button class="cw-all" data-rest>Show ${list.length - ROWS} More</button>` : ""}`;
    box.className = "cw";
    box.innerHTML = `<nav class="cw-tabs" aria-label="Company Fears">${TABS.map(([tab, name]) => `<button data-tab="${tab}">${name}</button>`).join("")}</nav><div class="cw-find"><form class="cw-ask" role="search"><input type="text" name="word" maxlength="60" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Search</button></form><div class="cw-sug" hidden></div></div><div class="cw-out" aria-live="polite"></div>`;
    root.append(box);
    const field = box.querySelector("input"), out = box.querySelector(".cw-out"), offers = box.querySelector(".cw-sug");
    const companiesOf = () => load(`${folder}/companies.json`);
    // Marks the tab that is open. A page behind it, of one company or topic, has a path in place of the search
    let tab = "";
    function stand(which, deep = false) {
        tab = which;
        for (const button of box.querySelectorAll(".cw-tabs button")) button.toggleAttribute("aria-current", button.dataset.tab === tab);
        const asks = TABS.find(([one]) => one === tab)[2];
        box.classList.toggle("cw-deep", deep || which === "scares"); // the line under the title is about reports
        box.querySelector(".cw-find").hidden = deep || !asks;
        field.placeholder = asks; field.setAttribute("aria-label", asks || "Search"); field.value = ""; offers.hidden = true;
    }

    const marked = (text, word) => { let out = "", at = 0; for (const [from, to] of hits(text, wordsOf(word))) { out += `${safe(text.slice(at, from))}<mark>${safe(text.slice(from, to))}</mark>`; at = to; } return out + safe(text.slice(at)); };

    // First tab: what each company is worried about, the visitor's own stocks before the largest ones
    async function start() {
        const mine = ++turn;
        stand("");
        out.innerHTML = '<section class="cw-own"></section><section class="cw-large"><p class="cw-calm">Opening …</p></section>';
        const [own, large] = out.children;
        let companies;
        try { companies = await companiesOf(); } catch (error) { console.error(error); if (mine === turn) large.innerHTML = '<p class="cw-then">The companies didn\'t load. Please try again.</p>'; return; }
        if (mine !== turn) return;
        const has = ownStocks().size > 0, all = companies.filter((one) => one[8]).sort((one, other) => other[6] - one[6]), sectors = [...new Set(all.map((one) => one[7]).filter(Boolean))].sort();
        let sector = "", many = LARGE;
        const calm = companies.filter((one) => one[11] && !one[8]).sort((one, other) => other[6] - one[6]).slice(0, 3).map((one) => shortName(one[1]).replace(" Platforms", "")), [label, word, now, old] = lead;
        large.innerHTML = `<div class="cw-first"><button class="cw-hook" data-word="${safe(word)}"><b>${number(now)} companies now mention ${safe(label)} in their risks, up from ${number(old)} a year before</b><span>See Who and Why</span>${bars(now, old)}</button>${data.quote ? `<div class="cw-who"><h3>${logo(data.quote[0])}${safe(shortName(data.quote[1]))} Writes</h3><blockquote>${marked(data.quote[2], word)}</blockquote></div>` : ""}</div><h2>${has ? "What Other Companies Worry About" : "What Is Each Company Worried About?"}</h2><p class="cw-then">Its new risks, largest company first. ${calm.join(", ").replace(/, ([^,]*)$/, " and $1")} added none.</p><div class="cw-tools">${choice("sector", "Industry", [["", "All Industries"], ...sectors.map((name) => [name, name])], "")}</div><div></div>`;
        const slot = large.lastElementChild;
        const show = () => { const those = all.filter((one) => !sector || one[7] === sector); slot.innerHTML = those.slice(0, many).map((one) => line(one, [])).join("") + (those.length > many ? `<button class="cw-all" data-next>Show ${Math.min(MORE, those.length - many)} More</button>` : "") + `<p class="cw-note">Short lines are ours, written with the help of AI. A list of risks says what could go wrong, not what will.</p>`; hideMissing(slot); };
        slot.onclick = ({ target }) => { if (target.closest("[data-next]")) { many += MORE; show(); } };
        large.querySelector("select").onchange = ({ target }) => { sector = target.value; many = LARGE; show(); };
        show();
        if (has) await mineFirst(own); else own.remove();
    }

    // Second tab: the topics that more companies name than a year before, and those that fewer do
    function topics() {
        turn += 1;
        stand("topics");
        const [label, word, now, old, , started] = lead, busiest = data.busiest.map(month).join(" and ");
        const top = data.fears ? "" : `<section class="cw-lead"><div><h2>${number(now)} companies now mention ${safe(label)} in their risks, up from ${number(old)} a year before</h2><p class="cw-then">These lists say what could go wrong, not what will.${data.passingNew ? ` About 1 in ${Math.round(started / data.passingNew)} of the new ones only name it among other countries.` : ""}</p>${bars(now, old)}<button class="cw-go" data-word="${safe(word)}">See the Companies</button></div>
            ${data.quote ? `<div class="cw-who"><h3>${logo(data.quote[0])}${safe(shortName(data.quote[1]))} Writes</h3><blockquote>${marked(data.quote[2], word)}</blockquote><button class="cw-rest" data-company="${safe(data.quote[0])}">See What Else It Added</button></div>` : ""}</section>`, more = data.fears ? [lead, ...spread].sort((one, other) => other[2] - other[3] - one[2] + one[3]) : spread;
        const two = `<section class="cw-two" data-side="0"><div class="cw-side">${["Mentioned More", "Mentioned Less"].map((name, side) => `<button data-side-of="${side}" aria-pressed="${!side}">${name}</button>`).join("")}</div><div><h2>Mentioned by More Companies</h2><p class="cw-calm">${data.fears ? "Share of companies, change in points." : `Besides ${safe(label)}, largest rise first.`} Press one to see who mentions it.</p>${rows(more, Boolean(data.fears))}</div><div><h2>Mentioned by Fewer Companies</h2><p class="cw-calm">Fewer than a year before, largest fall first. Press one to see who mentions it.</p>${rows(faded, Boolean(data.fears))}</div></section>`;
        const note = `<p class="cw-note">A mention isn't always a threat. Lawyers help to write these lists, partly to protect the company from being sued. From the yearly reports of ${number(data.companies)} US companies up to ${day(data.until)}${busiest ? `, most of them from ${busiest}` : ""}.</p>`;
        out.innerHTML = data.fears ? `<div class="cw-kinds cw-spans">${["Five Years", "Past Year"].map((name, at) => `<button data-span="${at}" aria-pressed="${!at}">${name}</button>`).join("")}</div><div></div>${note}` : `${top}${two}${note}`;
        if (data.fears) {
            const [pick, slot] = out.children, most = more[0], titles = { "beautiful bill": "the 2025 tax law", IEEPA: "emergency-law tariffs", Hormuz: "the Strait of Hormuz" }, show = (at) => { for (const each of pick.children) each.setAttribute("aria-pressed", Number(each.dataset.span) === at); slot.innerHTML = at ? `<h2 class="cw-most">${percent(most[2] / data.companies * 100)} of companies now name ${safe(titles[most[1]] ?? most[1])} in their risks, up from ${percent(most[3] / data.companies * 100)} a year before</h2>${two}` : lasting(); };
            pick.onclick = ({ target }) => { const button = target.closest("[data-span]"); if (button) show(Number(button.dataset.span)); };
            show(0);
        }
        hideMissing(out);
    }

    // What the shares did in the half year after long and short lists
    function shares() {
        const long = data.outcomes;
        if (long?.groups?.length > 2) {
            const [rows, everyone] = long.large?.length > 2 ? [long.large, long.groups] : [long.groups, null], name = ([low, high]) => (!high ? "None" : high > 999 ? `${low} or more` : `${low} to ${high}`), [none, most] = [rows[0], rows.at(-1)], apart = most[2] - none[2];
            const told = Math.abs(apart) < 5 ? "More New Risks Didn't Mean Worse Shares" : Math.abs(apart) < 10 ? `Shares Did Slightly ${apart > 0 ? "Worse" : "Better"} After Long Lists of New Risks` : `Shares Did ${apart > 0 ? "Worse" : "Better"} After Long Lists of New Risks`;
            return `<section class="cw-after"><details><summary><span><h2>${told}</h2><span class="cw-calm">${most[2]} of 100 did worse than the S&amp;P 500 in the year after ${name(most[0])} new paragraphs, and ${none[2]} after none, in ${number(rows.reduce((sum, one) => sum + one[1], 0))} reports. It doesn't show which shares will fall.</span></span></summary><p class="cw-calm">Of 100 reports${everyone ? " by companies worth $2 billion or more at the time" : ""}, after how many the share did worse than the S&amp;P 500 in the next 12 months, by the number of new paragraphs</p>${rows.map(([group, many, worse]) => `<p><span>${name(group)}</span><i style="--w:${worse}%"></i><b>${worse}</b><small>${number(many)} reports</small></p>`).join("")}<p class="cw-note">${everyone ? `With smaller companies it is ${everyone.at(-1)[2]} after the longest lists and ${everyone[0][2]} after none. ` : ""}${number(long.reports)} reports from ${long.years[0]} to ${long.years.at(-1)}, with dividends, and only companies that are still listed, so the worst cases are missing. In every group more than half did worse, as a few large companies lifted the S&amp;P 500. A new risk is a reason to read, not a signal to trade.</p></details></section>`;
        }
        const all = data.after ?? [];
        if (all.length < 3) return "";
        const [none, most] = [all[0][3], all.at(-1)[3]], apart = most - none, name = ([low, high]) => (!high ? "None" : high > 999 ? `${low} or more` : `${low} to ${high}`);
        const told = Math.abs(apart) < 5 ? "More New Risks Didn't Mean Worse Shares" : apart > 0 ? "Shares Did Worse After Long Lists of New Risks" : "Shares Did Better After Long Lists of New Risks";
        return `<section class="cw-after"><details><summary><span><h2>${told}</h2><span class="cw-calm">${most} of 100 did worse than the S&amp;P 500 after ${name(all.at(-1))} new paragraphs, and ${none} after none</span></span></summary><p class="cw-calm">Of 100 companies, how many did worse than the S&amp;P 500 in the half year after their report, by the number of new paragraphs</p>${all.map((row) => `<p><span>${name(row)}</span><i style="--w:${row[3]}%"></i><b>${row[3]}</b><small>${number(row[2])} companies</small></p>`).join("")}<p class="cw-note">In every group more than half did worse, as a few large companies lifted the S&amp;P 500. One year of reports, prices up to ${day(data.priced)}, and only companies that are still listed. Reports from the last half year aren't in it yet. A new risk is a reason to read, not a signal to trade.</p></details></section>`;
    }

    const lower = (list) => list.map((name) => name.replace(/\b[A-Z][a-z]+/g, (word) => word.toLowerCase()));
    // Topics that a company names now and didn't before, then the subjects of its new paragraphs
    const fresh = (topics, subjects) => { const parts = [["First mention of", topics.slice(0, 3)], [topics.length ? "more about" : "More about", lower(subjects)]].filter(([, names]) => names.length); return parts.map(([say, names]) => `${say} <b>${safe(names.join(", "))}</b>`).join(", "); };
    // The new paragraphs of a company, each with the heading above it or its first words. Those that speak of harm come first, pieces of a list last
    const addedIn = (texts) => texts.now.map(([text, kind, about, plainly, rank = 999, topic], at) => ({ text: clean(text), kind, about, plainly, rank, topic, title: heading(texts.now[at - 1]?.[0]) || gist(clean(text)) })).filter(({ kind, text }, at, all) => kind === 2 && all.findIndex((other) => other.kind === 2 && bareText(other.text) === bareText(text)) === at)
        .sort(({ text: one, rank, about: its }, { text: other, rank: next, about: others }) => rank - next || !its - !others || /^[a-z]/.test(one) - /^[a-z]/.test(other) || RISKY.test(other) - RISKY.test(one));

    // The visitor's own stocks: a report of the last 30 days first, then the ones with the most that is new
    const recent = (company) => Date.now() - new Date(company[3]) < 30 * 864e5;
    const line = (company, its, hidden = "", isNews = false) => `<button class="cw-mine" data-company="${safe(company[0])}"${hidden}${company[10]?.length || its.length || company[9]?.length || !company[8] ? "" : " data-bare"}>${logo(company[0])}<b>${safe(shortName(company[1]))}</b><span class="cw-new-ones">${company[10]?.length ? safe(company[10][0]) : !company[8] ? "It added no new paragraph to its list of risks." : fresh(its, company[9] ?? [])}</span><small>${company[8] ? `${number(company[8])} New, ` : ""}${isNews || recent(company) ? `<b class="cw-fresh">${isNews ? "New Report of" : "Reported"} ${day(company[3]).replace(/, .*/, "")}</b>` : `Report of ${monthOf(company[3])}`}</small></button>`;
    async function mineFirst(slot) {
        const list = ownStocks();
        try {
            const [companies, named] = await Promise.all([companiesOf(), load(`${folder}/named.json`)]);
            const added = named.map(([, , now, old, said]) => { const there = new Set(places(old)); return [said, new Set(places(now).filter((place) => !there.has(place)))]; });
            const found = companies.map((company, place) => [company, added.filter(([, which]) => which.has(place)).map(([label]) => label)]).filter(([company]) => list.has(company[0]));
            const place = "offherd:fears-visit", visit = sinceVisit((() => { try { return JSON.parse(localStorage.getItem(place)); } catch { return null; } })(), Object.fromEntries(found.map(([company]) => [company[0], company[3]])), Date.now()), news = new Set(visit.news);
            try { localStorage.setItem(place, JSON.stringify(visit.next)); } catch { /* a private window can refuse, and then every visit is the first */ }
            found.sort(([one, its], [other, others]) => news.has(other[0]) - news.has(one[0]) || recent(other) - recent(one) || other[8] - one[8] || others.length - its.length);
            const missing = list.size - found.length, shown = Math.max(OWN, news.size);
            const alert = !found.length ? "" : news.size ? `<p class="cw-alert" role="status">${count(news.size, "of your stocks has sent a new report", "of your stocks have sent a new report")} since your last visit.</p>` : `<p class="cw-calm">${visit.first ? "On your next visit, new reports from your stocks are marked here." : "None of your stocks has sent a new report since your last visit."}</p>`;
            slot.innerHTML = `<h2>What Your Stocks Worry About</h2>${alert}<p class="cw-calm">New since their report of the year before. A typical company adds ${data.typical} paragraphs.</p>${found.map(([company, its], place) => line(company, its, place >= shown && found.length > shown + 1 ? " hidden" : "", news.has(company[0]))).join("")}${found.length > shown + 1 ? `<button class="cw-all" data-rest>Show ${found.length - shown} More</button>` : ""}${missing ? `<p class="cw-calm" style="padding-top: .6rem">${count(missing, "of your stocks isn't", "of your stocks aren't")} here. Funds and foreign companies send other reports.</p>` : ""}`;
            hideMissing(slot);
            for (const row of slot.querySelectorAll("[data-bare]:not([hidden])")) textsOf(row.dataset.company).then((texts) => { const [one] = addedIn(texts); if (one) row.querySelector("span").insertAdjacentHTML("afterbegin", `<b>${safe(one.title.length > 80 ? `${one.title.slice(0, one.title.lastIndexOf(" ", 80)).replace(/[,;:]$/, "")} …` : one.title)}</b> `); }).catch(console.error);
        } catch (error) { console.error(error); slot.remove(); }
    }

    // Every page has an address of its own, so that Back goes one step and a copied link opens the same
    function go(address) {
        const asked = new URLSearchParams(address), which = asked.get("day"), about = asked.get("company")?.slice(0, 12).toUpperCase(), wanted = asked.get("word")?.slice(0, 60), view = asked.get("view");
        return about ? company(about) : wanted ? search(wanted) : view === "topics" ? topics() : view === "rankings" ? everybody() : which || view === "scares" || view === "leaders" ? scares(which, view === "leaders") : start();
    }
    function visit(address) {
        if (address !== location.search) {
            history.replaceState({ ...history.state, worries: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", location.pathname + address);
        }
        go(address);
        if (box.getBoundingClientRect().top < 0) box.scrollIntoView();
    }
    const here = location.pathname;
    addEventListener("popstate", function back(event) {
        if (!box.isConnected) { removeEventListener("popstate", back, true); return; }
        if (!event.state?.worries || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        const steps = turn + 1;
        Promise.resolve(go(location.search)).then(() => { if (turn === steps) scrollTo(0, event.state.at ?? 0); });
    }, true);

    const textsOf = (ticker) => load(`${folder}/texts/${fileOf(ticker)}.json`);

    // The paragraphs of a company with the words, the ones that are new and speak of harm first
    const paragraphs = async (ticker, words, isOld) => {
        const texts = await textsOf(ticker);
        return (isOld ? texts.old.map((text) => [text, 0]) : texts.now).map((one) => [one, hits(one[0], words)]).filter(([, where]) => where.length)
            .sort(([one], [other]) => other[1] - one[1] || RISKY.test(other[0]) - RISKY.test(one[0]));
    };

    // The sentence of the year before that comes nearest to one of this year, as the same worry can have stood there in other words
    function lastYear(texts, text, [from, to]) {
        const [start, end] = around(text, [from, to]), bag = (part) => new Set(wordsOf(part).filter((word) => !SMALL.has(word))), own = bag(text.slice(start, end));
        let best = "", most = ALIKE;
        for (const old of texts.old) for (const sentence of old.split(/(?<=[.;!?])\s+(?=[A-Z“"•])/)) {
            const its = bag(sentence);
            if (its.size < 6) continue;
            let both = 0;
            for (const word of its) both += own.has(word);
            const share = both / (its.size + own.size - both);
            if (share > most) { most = share; best = clean(sentence); }
        }
        return `<p class="cw-last"><b>A year before:</b> ${best ? `“${safe(best.length > LONG ? `${best.slice(0, best.lastIndexOf(" ", LONG))} …` : best)}”` : "no sentence like it."}</p>`;
    }

    // What it says, in one line beside its name
    async function hint(details, words, companies, isOld, plainly) {
        const line = !isOld && plainly[companies[details.dataset.place][0]];
        if (line) { const bit = details.querySelector(".cw-bit"); bit.textContent = line; bit.classList.add("cw-plain"); return true; }
        const found = await paragraphs(companies[details.dataset.place][0], words, isOld).catch(() => []);
        if (!found.length) return false;
        const [[[text], [[from, to]]]] = found, [start, end] = around(text, [from, to]), first = Math.max(start, from - (innerWidth < 900 ? 38 : 40)), at = first > start ? text.indexOf(" ", first) + 1 : start;
        details.querySelector(".cw-bit").innerHTML = `${at > start ? "… " : ""}${safe(text.slice(Math.min(at, from), from))}<mark>${safe(text.slice(from, to))}</mark>${safe(text.slice(to, end))}`;
        return RISKY.test(text);
    }

    async function open(details, words, companies, chosen, plainly) {
        const isOld = chosen === 2;
        const [ticker, , now, nowDay, old, oldDay] = companies[details.dataset.place], slot = details.querySelector(".cw-more");
        if (slot.firstChild && !slot.dataset.failed) return;
        delete slot.dataset.failed;
        slot.textContent = "Opening its report …";
        try {
            const found = await paragraphs(ticker, words, isOld);
            const last = chosen === 0 && found.length ? lastYear(await textsOf(ticker), found[0][0][0], found[0][1][0]) : "";
            slot.innerHTML = (!isOld && plainly[ticker] ? `<p class="cw-said">${safe(plainly[ticker])}</p>` : "") + found.slice(0, chosen === 0 ? 1 : SHOWN).map(([one, where]) => quote(one, where, LABELS[one[1]] ?? (chosen ? "" : "Added to an older paragraph"))).join("") + last + `<p class="cw-calm">${found.length ? `${count(found.length, "paragraph", "paragraphs")} in its report of ${day(isOld ? oldDay : nowDay)}. ` : "The words stand apart from each other there. "}<a href="${SEC}${isOld ? old : now}" target="_blank" rel="noopener">Read the Report at the SEC</a></p><button class="cw-go" data-company="${safe(ticker)}">See Everything ${safe(shortName(companies[details.dataset.place][1]))} Added</button>`;
        } catch (error) { console.error(error); slot.textContent = "Its report didn't load. Close and open it to try again."; slot.dataset.failed = 1; }
    }

    // The answer in one sentence. Numbers of times only where the year before had enough companies for one
    function finding(now, old, text) {
        const times = old >= 10 ? now / old : 0, who = now === 1 ? "1 company mentions" : `${number(now)} companies mention`;
        if (times >= 1.95) return `${times < 2.05 ? "Twice" : `${times >= 10 ? Math.round(times) : times.toFixed(1).replace(".0", "")} times`} as many companies now mention “${text}” in their list of risks`;
        return `${who} “${text}” in ${now === 1 ? "its" : "their"} list of risks, ${!old ? "and none did a year before" : now > old ? `up from ${number(old)} a year before` : now < old ? `down from ${number(old)} a year before` : "as many as a year before"}`;
    }

    async function search(text) {
        const words = wordsOf(text), mine = ++turn;
        if (!termsOf(words).length) return topics();
        stand("topics", true);
        const way = pathTo("topics", safe(text));
        out.innerHTML = '<p class="cw-calm" style="margin-top: 1.4rem">Searching …</p>';
        let found, companies;
        try { [found, companies] = await Promise.all([find(folder, words), companiesOf()]); } catch (error) { console.error(error); if (mine === turn) out.innerHTML = `${way}<p class="cw-then">The search didn't load. Please try again.</p>`; return; }
        if (mine !== turn) return;
        const { now, old, started, stopped } = found;
        const key = words.join(" "), plainly = data.said?.[key] ?? {}, only = new Set(key === wordsOf(lead[1]).join(" ") ? places(data.passing) : []);
        const last = (list) => [...list.filter((place) => !only.has(place)), ...list.filter((place) => only.has(place))]; // those that only name it in a list of countries
        const theirs = ownStocks(), kinds = [["New", last(started)], ["Still There", last(now.filter((place) => !started.includes(place)))], ["Gone", stopped], ...(now.some((place) => theirs.has(companies[place][0])) ? [["Yours", now.filter((place) => theirs.has(companies[place][0]))]] : [])];
        const itself = companies.find((company) => company[0] === text.toUpperCase() || shortName(company[1]).toLowerCase() === text.toLowerCase()) ?? (text.length > 3 ? companies.find((company) => company[1].toLowerCase().startsWith(`${text.toLowerCase()} `)) : null);
        const told = now.length + old.length > 0;
        out.innerHTML = `${way}${itself ? `<button class="cw-mine cw-itself" data-company="${safe(itself[0])}">${logo(itself[0])}<b>What ${safe(shortName(itself[1]))} Itself Added to Its Risks</b></button>` : ""}<div class="cw-top"><div><h2>${now.length ? finding(now.length, old.length, safe(text)) : `No company writes about “${safe(text)}” in its list of risks this year`}</h2><p class="cw-then">${told ? `Out of ${number(data.companies)} US companies. ${started.length ? `${number(started.length)} added it, ${number(stopped.length)} removed it.` : ""}` : "At most one company used it. Try fewer or other words."}</p>${told && now.length ? (found.past && data.reports ? `<p class="cw-calm cw-of-all">Share of each year's reports that mention it, and how many companies that is</p>${years(several(found.past, old.length, now.length), [...found.past, old.length, now.length])}` : bars(now.length, old.length)) : ""}</div>${sectors(now, old, companies)}</div>${told ? '<div class="cw-kinds"></div><div class="cw-list"></div>' : ""}${when(now, companies)}`;
        hideMissing(out);
        if (!told) return;
        const tabs = out.querySelector(".cw-kinds"), list = out.querySelector(".cw-list");
        let sector = "", order = 0;
        const ORDERS = [["Largest First", null], ["Newest Report First", (one, other) => other[3].localeCompare(one[3])], ["Shares Fell Most", (one, other) => (one[11]?.[3] ?? 1e9) - (other[11]?.[3] ?? 1e9)], ["Shares Rose Most", (one, other) => (other[11]?.[3] ?? -1e9) - (one[11]?.[3] ?? -1e9)]];
        const show = (chosen, many = FIRST) => {
            const those = kinds[chosen][1].filter((place) => !sector || companies[place][7] === sector), isOld = chosen === 2, by = ORDERS[order][1];
            const all = by ? those.toSorted((one, other) => by(companies[one], companies[other])) : those;
            tabs.innerHTML = kinds.map(([kind, each], place) => `<button data-kind="${place}" aria-pressed="${place === chosen}">${kind} ${each.length.toLocaleString("en-US")}</button>`).join("");
            list.innerHTML = `<div class="cw-tools">${choice("sector", "Industry", ["All Industries", ...new Set(kinds[chosen][1].map((place) => companies[place][7]).filter(Boolean).sort())].map((name, at) => [at ? name : "", name]), sector)}${choice("order", "Order", ORDERS.map(([name], at) => [at, name]), order)}</div>` + (all.length ? `<p class="cw-calm" style="padding: .3rem 0 .5rem">${["", "", "They wrote about it a year before, and not this year. ", ""][chosen]}Showing ${Math.min(many, all.length)} of ${all.length.toLocaleString("en-US")}, ${["largest first", "newest report first", "largest fall since the report first", "largest rise since the report first"][order]}.${only.size && !order && !sector && chosen === 0 && data.passingNew ? ` Those that only name it in a list of countries come last. Our words, written with the help of AI.` : ""}</p>` : `<p class="cw-calm" style="padding-top: .5rem">None.</p>`) + all.slice(0, many).map((place) => `<details data-place="${place}"><summary><b>${logo(companies[place][0])}${safe(companies[place][1])}</b><span class="cw-bit"></span><small class="cw-worth">${order > 1 && companies[place][11]?.length > 3 ? `<span class="${tone(companies[place][11][3])}">${signed(companies[place][11][3])}</span>` : order === 1 ? day(companies[place][isOld ? 5 : 3]).replace(/, .*/, "") : worth(companies[place][6])}</small><small class="cw-code">${safe(companies[place][0])}</small></summary><div class="cw-more"></div></details>`).join("")
                + (all.length > many ? `<button class="cw-all" data-next>Show ${Math.min(all.length - many, MORE)} More</button> ` : "") + (all.length ? '<button class="cw-all" data-file data-pro>Download</button>' : "");
            for (const details of list.querySelectorAll("details")) details.ontoggle = () => { if (details.open) open(details, words, companies, chosen, plainly); };
            const lines = [...list.querySelectorAll("details")], hints = lines.map((details) => hint(details, words, companies, isOld, plainly));
            // One stands open, so that everybody sees what is in there, unless a plain sentence says it: the first that speaks of harm, as some only name a product of theirs
            if (many === FIRST && !(all.length && !isOld && plainly[companies[all[0]][0]])) Promise.all(hints).then((risky) => { if (lines.length && lines[0].isConnected && !lines.some((details) => details.open)) lines[Math.max(risky.indexOf(true), 0)].open = true; });
            for (const pick of list.querySelectorAll(".cw-tools select")) pick.onchange = () => { if (pick.name === "sector") sector = pick.value; else order = Number(pick.value); show(chosen); list.querySelector(`select[name=${pick.name}]`).focus(); };
            const file = list.querySelector("[data-file]");
            if (file) file.onclick = () => download([["Company", "Ticker", "Industry", "Market Value", "Report", "Shares Since, %", "S&P 500 Since, %", "Report at the SEC"], ...all.slice(0, IN_FILE).map((place) => { const one = companies[place]; return [one[1], one[0], one[7], one[6], one[isOld ? 5 : 3], one[11]?.[3], one[11]?.[4], SEC + one[isOld ? 4 : 2]]; })], `${text} ${kinds[chosen][0]}`);
            hideMissing(list);
            const more = list.querySelector("[data-next]");
            if (more) more.onclick = () => show(chosen, many + MORE);
        };
        tabs.onclick = ({ target }) => { const button = target.closest("button"); if (button) { sector = ""; show(Number(button.dataset.kind)); } };
        show(started.length ? 0 : now.length ? 1 : 2);
    }

    const choice = (name, about, options, chosen) => `<select name="${name}" aria-label="${about}">${options.map(([value, label]) => `<option value="${safe(value)}"${String(value) === String(chosen) ? " selected" : ""}>${safe(label)}</option>`).join("")}</select>`;

    // The share of each month's reports that mention it, as a yearly count hides when something began
    function when(now, companies) {
        const all = new Map(), those = new Map(), add = (map, key) => map.set(key, (map.get(key) ?? 0) + 1);
        for (const company of companies) add(all, company[3].slice(0, 7));
        for (const place of now) add(those, companies[place][3].slice(0, 7));
        const months = [...all].filter(([, many]) => many >= FEW_REPORTS).map(([key, many]) => [key, (those.get(key) ?? 0) / many * 100, many]).sort(([one], [other]) => one.localeCompare(other));
        if (now.length < 40 || months.length < 5) return "";
        const without = [...all.keys()].filter((key) => key > months[0][0] && key < months.at(-1)[0] && !months.some(([one]) => one === key)).sort();
        const top = months.reduce((one, other) => (other[1] > one[1] ? other : one)), low = months.find(([key]) => key < top[0] && key.endsWith("-02")) ?? months[0], name = (key) => month(key), most = Math.max(top[1], 1), letters = (key) => `${name(key)[0]}<span class="cw-wide">${name(key).slice(1, 3)}</span>`; // one letter on phones
        const told = top[1] >= low[1] * 1.6 && top[0] !== low[0] ? `${Math.round(top[1])}% of the Reports in ${name(top[0])} Mention It, Against ${Math.round(low[1])}% in ${name(low[0])}` : "About as Common in Every Month's Reports";
        return `<section class="cw-when" data-pro><h3>${told}</h3><p class="cw-calm">Share of the yearly reports filed in each month. A company reports once a year, so most of the total still comes from February and March.${without.length ? ` ${without.map(name).join(" and ")} had too few reports.` : ""}</p><div style="--n:${months.length + without.length}">${[...months, ...without.map((key) => [key])].sort(([one], [other]) => one.localeCompare(other)).map(([key, share, many]) => !many ? `<span title="Too few reports"><b>n/a</b><i style="height: 0"></i><small>${letters(key)}</small></span>` : `<span title="${number(those.get(key) ?? 0)} of ${number(many)} reports"><b${key === top[0] || key === low[0] || key === months.at(-1)[0] ? "" : ' class="cw-wide"'}>${Math.round(share)}%</b><i style="height:${Math.max(share / most * 100, 1)}%"></i><small>${letters(key)}</small></span>`).join("")}</div></section>`;
    }

    // One table of companies, for all of them and for an industry
    const COLUMNS = [["New", 8], ["Rewritten", 0], ["Removed", 1], ["Text Changed", 2], ["Shares Since", 3], ["S&P 500", 4]];
    const titled = (name) => name.replace("&", "&amp;").replace("Text ", '<span class="cw-wide">Text </span>').replace(" Since", '<span class="cw-wide"> Since</span>'); // short on phones
    const cell = (one, at) => (at === 8 ? one[8] : one[11]?.[at]);
    function table(list, by, mine = "") {
        const show = (one, at) => { const value = cell(one, at); return value === undefined ? "n/a" : at === 2 ? `${value}%` : at > 2 && at < 8 ? signed(value) : number(value); };
        return `<div class="cw-table"><table><thead><tr><th>Company</th>${COLUMNS.map(([name, at]) => `<th class="cw-c${at}">${by === null ? titled(name) : `<button data-by="${at}" aria-pressed="${by === at}">${titled(name)}</button>`}</th>`).join("")}<th class="cw-c9">Report</th></tr></thead><tbody>${list.map((one) => `<tr data-company="${safe(one[0])}"${one[0] === mine ? ' class="cw-me"' : ""}><th scope="row"><button>${logo(one[0])}<span>${safe(innerWidth > 640 ? shortName(one[1]) : shortName(one[1]).replace("Pharmaceuticals", "Pharma"))}<small>${one[10]?.[2] ? safe(one[10][2].split(", ").slice(0, innerWidth > 900 ? 3 : 1).join(", ")) : one[9]?.length ? safe(one[9].slice(0, innerWidth > 900 ? 3 : 1).join(", ")) : mine ? "" : safe(one[7])}${innerWidth > 640 ? "" : `<br>Report of ${monthOf(one[3])}`}</small></span></button></th>${COLUMNS.map(([, at]) => `<td class="cw-c${at}${at === 3 ? ` ${tone(cell(one, at))}` : ""}">${show(one, at)}${at === 3 && cell(one, 4) !== undefined ? `<small class="cw-near">S&amp;P ${signed(cell(one, 4))}</small>` : ""}</td>`).join("")}<td class="cw-c9">${monthOf(one[3])}</td></tr>`).join("")}</tbody></table></div>`;
    }

    async function everybody() {
        const mine = ++turn;
        stand("rankings");
        out.innerHTML = '<p class="cw-calm">Opening …</p>';
        let companies;
        try { companies = await companiesOf(); } catch (error) { console.error(error); if (mine === turn) out.innerHTML = `<p class="cw-then">The list didn't load. Please try again.</p>`; return; }
        if (mine !== turn) return;
        const picked = { sector: "", size: 1, about: "" }, sorts = (at) => (one, other) => (cell(other, at) ?? -1e9) - (cell(one, at) ?? -1e9);
        const names = (at) => [...new Set(companies.flatMap((one) => one[at] || []))].filter(Boolean).sort();
        let by = 8, down = true, many = PAGE;
        out.innerHTML = `<h2>Which Companies Added the Most New Risks?</h2><p class="cw-then">Each yearly report against the one before. A typical company adds ${data.typical} new paragraphs.</p><div class="cw-tools">${choice("sector", "Industry", [["", "All Industries"], ...names(7).map((name) => [name, name])], "")}${choice("size", "Size", SIZES.map(([name], at) => [at, name]), 1)}${choice("about", "New risks about", [["", "Any Subject"], ...names(9).map((name) => [name, name])], "")}<button data-file data-pro>Download</button></div><div class="cw-all-of-them"></div>${shares()}`;
        const slot = out.querySelector(".cw-all-of-them");
        const fits = () => { const [, from, to] = SIZES[picked.size], list = companies.filter((one) => one[11] && one[6] >= from && one[6] < to && (!picked.sector || one[7] === picked.sector) && (!picked.about || one[9]?.includes(picked.about))).sort(sorts(by)); return down ? list : list.filter((one) => cell(one, by) !== undefined).reverse(); };
        const show = () => {
            const list = fits();
            slot.innerHTML = list.length ? `<p class="cw-calm">${number(list.length)} companies. Press a column to sort, or a company for its report.</p>${table(list.slice(0, many), by)}${list.length > many ? `<button class="cw-all">Show ${Math.min(PAGE * 2, list.length - many)} More</button>` : ""}${innerWidth > 640 ? "" : "<details><summary class=\"cw-calm\">What These Numbers Mean</summary>"}<p class="cw-note">New is the number of paragraphs that weren't there a year before, not how serious they are. Text changed is the part of all words in new and rewritten paragraphs, so a few long ones can make it large. Shares and S&amp;P 500 are the change since the first close after the report, up to ${day(data.priced ?? data.until)}, without dividends. A change in the shares has many reasons, and most have nothing to do with this list.</p>${innerWidth > 640 ? "" : "</details>"}` : '<p class="cw-then">No company fits. Choose fewer limits.</p>';
            hideMissing(slot);
        };
        slot.onclick = ({ target }) => { const head = target.closest("[data-by]"); if (head) { const at = Number(head.dataset.by); down = at === by ? !down : true; by = at; many = PAGE; show(); } else if (target.closest(".cw-all")) { many += PAGE * 2; show(); } };
        for (const pick of out.querySelectorAll(".cw-tools select")) pick.onchange = () => { picked[pick.name] = pick.name === "size" ? Number(pick.value) : pick.value; many = PAGE; show(); };
        out.querySelector("[data-file]").onclick = () => download([["Company", "Ticker", "Industry", "Market Value", ...COLUMNS.map(([name]) => name), "Main Subjects", "Report", "Report at the SEC"], ...fits().slice(0, IN_FILE).map((one) => [one[1], one[0], one[7], one[6], ...COLUMNS.map(([, at]) => cell(one, at)), (one[9] ?? []).join("; "), one[3], SEC + one[2]])], "Company Fears");
        show();
    }

    // Fourth tab: days on which news about AI made shares fall, and what came of them. With a day, its own page
    async function scares(chosen, leaders) {
        const mine = ++turn;
        stand("scares", Boolean(chosen));
        out.innerHTML = '<p class="cw-calm">Opening …</p>';
        let saved;
        try { saved = await load(`${folder}/scares.json`); } catch (error) { console.error(error); if (mine === turn) out.innerHTML = '<p class="cw-then">The days didn\'t load. Please try again.</p>'; return; }
        if (mine !== turn) return;
        if (chosen) leaders = saved.house.some((one) => one.day === chosen);
        const { until } = saved, days = leaders ? saved.house : saved.days, about = leaders ? HOUSE : BY_AI, ahead = (one, at = 5) => one.shares.filter((share) => share[at] !== null && share[at] > one.market[at - 2]).length, known = (at) => days.reduce((sum, one) => sum + one.shares.filter((share) => share[at] !== null).length, 0), all = known(2);
        const won = (at) => days.reduce((sum, one) => sum + ahead(one, at), 0), one = days.find(({ day: its }) => its === chosen);
        const byAi = `<p class="cw-note">Our words were written with the help of Claude, an AI by Anthropic. ${leaders ? "" : "Some of these falls followed news from Anthropic itself. "}Every figure comes from closing prices.</p>`;
        if (one) {
            const told = one.shares.filter((share) => share[6]), silent = one.shares.filter((share) => !share[6]).map((share) => shortName(share[7])), figure = (value) => (value === null ? "n/a" : signed(value));
            const many = ahead(one), row = (name, values, its = "") => `<tr${its ? ` data-company="${safe(its)}"` : ' class="cw-me"'}><th scope="row">${name}</th>${values.map((value) => `<td class="${tone(value)}">${figure(value)}</td>`).join("")}</tr>`;
            out.innerHTML = `${pathTo("scares", day(one.day)).replace('data-tab="scares"', `data-tab="${about.view}"`).replace(">Scares<", `>Scares: ${about.name}<`)}<h2 class="cw-name">${safe(one.title)}</h2><p class="cw-main">${safe(one.said)}</p><p class="cw-then">${one.source ? `Announced ${safe(one.on)}. <a href="${safe(one.source)}" target="_blank" rel="noopener" class="cw-out-link">${leaders && !/\.(gov|edu)\//.test(one.source) ? "Read the News" : "Read the Announcement"}</a>` : `In the news on ${safe(one.on)}.`}</p>${one.later ? `<h3>What Came of It</h3><p class="cw-then cw-later">${safe(one.later[0])} <a href="${safe(one.later[1])}" target="_blank" rel="noopener" class="cw-out-link">Source</a></p>` : ""}
                <h3>${many === one.shares.length ? (many === 1 ? "It Has Beaten" : many === 2 ? "Both Have Beaten" : `All ${many} Have Beaten`) : !many ? (one.shares.length === 1 ? "It Hasn't Beaten" : "None Has Beaten") : `${many} of ${one.shares.length} Have Beaten`} the S&amp;P 500 Since</h3><p class="cw-calm">Change since the close before ${day(one.day)}. Now is ${day(until)}</p>
                <div class="cw-table cw-scare"><table><thead><tr><th>Company</th><th>${innerWidth > 640 ? "That Day" : "Day"}</th><th>${innerWidth > 640 ? "After a Month" : "Month"}</th><th>${innerWidth > 640 ? "After 6 Months" : "6 Mo."}</th><th>Now</th></tr></thead><tbody>${one.shares.map((share) => row(`<button>${logo(share[0])}<span>${safe(shortName(share[7]))}</span></button>`, share.slice(2, 6), share[0])).join("")}${row("S&amp;P 500", one.market)}</tbody></table></div>
                ${told.length ? `<h3>${told.length} of ${one.shares.length} ${about.feared}</h3><p class="cw-calm">From the last yearly report before that day. Press one to read its words.</p>${told.map((share) => `<details class="cw-feared"><summary><b>${logo(share[0])}${safe(shortName(share[7]))}</b><small>Report of ${monthOf(share[6][0])}</small></summary><blockquote>${safe(share[6][2])}</blockquote><a href="${SEC}${share[6][1]}" target="_blank" rel="noopener">Read the Report at the SEC</a></details>`).join("")}` : ""}${silent.length ? `<p class="cw-note">We have nothing to show for ${safe(silent.length > 1 ? `${silent.slice(0, -1).join(", ")} and ${silent.at(-1)}` : silent[0])}. ${silent.length > 1 ? "Their last reports before that day have" : "Its last report before that day has"} no such sentence, or we don't have ${silent.length > 1 ? "them" : "it"}.</p>` : ""}
                <p class="cw-note">Shares move for many reasons, and more so with time. That a share rose or fell later doesn't show that the fear was wrong or right.</p>${byAi}`;
            hideMissing(out);
            return;
        }
        const groups = new Map();
        for (const each of days) for (const share of each.shares) { const its = groups.get(share[1]) ?? [0, 0]; its[1] += 1; its[0] += share[5] > each.market[3]; groups.set(share[1], its); }
        const small = [...groups].filter(([, [, many]]) => many < FEW_FALLS); // a share of three says nothing
        for (const [name] of small) groups.delete(name);
        const firms = (group) => new Set(days.flatMap((each) => each.shares.filter((share) => share[1] === group).map((share) => share[0])));
        const middle = (at) => { const all = days.flatMap((each) => each.shares.filter((share) => share[at] !== null).map((share) => share[at] - each.market[at - 2])).sort((one, other) => one - other), half = all.length / 2; return (all[Math.floor(half)] + all[Math.ceil(half) - 1]) / 2; }, apart = (at) => `${Math.abs(middle(at)).toFixed(1)} points`;
        const sorted = [...groups].sort(([, one], [, other]) => other[0] / other[1] - one[0] / one[1] || other[1] - one[1]), [best, worst] = [sorted[0], sorted.at(-1)];
        if (small.length) sorted.push(["All Others", small.reduce(([good, many], [, its]) => [good + its[0], many + its[1]], [0, 0])]);
        out.innerHTML = `<div class="cw-kinds cw-whose">${[BY_AI, HOUSE].map((one) => `<button data-tab="${one.view}" aria-pressed="${one === about}">${one.name}</button>`).join("")}</div><h2>${about.title}</h2><p class="cw-main">${all} falls on ${days.length} days since ${monthOf(days.at(-1).day)}. The typical share ${middle(5) >= 0 ? `is now ${apart(5)} ahead of` : `is still ${apart(5)} behind`} the S&amp;P 500.</p>
            <div class="cw-steps">${[["That Day", 2], ["1 Month", 3], ["6 Months", 4], ["Now", 5]].map(([name, at]) => `<div><small>${name}</small><b class="${tone(middle(at))}">${middle(at) > 0 ? "+" : "−"}${apart(at)}</b><small>${at === 2 ? "vs. the S&amp;P 500" : `${won(at)} of ${known(at)} ahead`}</small></div>`).join("")}</div>
            <section class="cw-days"><h3>What Happened Each Day</h3>${leaders ? "" : byAi}${days.map((each) => `<button class="cw-mine cw-day-row" data-day="${each.day}"><b>${safe(each.title)}</b><span class="cw-new-ones">${each.shares.slice(0, 3).map((share) => `${safe(shortName(share[7]))} <span class="cw-down">${signed(share[2])}</span>`).join(", ")}${each.shares.length > 3 ? ` and ${each.shares.length - 3} more` : ""}</span><small>${day(each.day)}</small></button>`).join("")}</section>
            <section class="cw-back"><h3>${best[0]} Beat the S&amp;P 500 ${best[1][0] === best[1][1] ? "Every Time" : `After ${best[1][0]} of ${best[1][1]} Falls`}, ${worst[0]} After ${worst[1][0]} of ${worst[1][1]}</h3><p class="cw-calm">Falls after which the share has beaten the S&amp;P 500 until ${day(until)}. ${firms(best[0]).size < best[1][1] ? `${best[0]} is ${best[1][1]} falls of ${firms(best[0]).size} companies, as some fell on several days.` : ""}${small.length ? ` All others: ${small.map(([name]) => name.toLowerCase()).join(", ").replace(/, ([^,]*)$/, " and $1")}.` : ""}</p>${sorted.map(([name, [good, many]]) => `<p><span>${safe(name)}</span><i><u style="width:${good / many * 100}%"></u></i><b>${good} of ${many}</b></p>`).join("")}</section>
            <p class="cw-note">Which days count: ${about.rule}, news reports named it as the reason that day, and shares they named closed at least 5 points worse than the S&amp;P 500. Days when shares hardly moved aren't here, so this doesn't show how often ${about.what} scares investors. ${known(4) < all ? `For ${count(all - known(4), "fall", "falls")} 6 months haven't passed yet. ` : ""}The typical share is the one in the middle of all falls. Every share is counted from the close before its fall. Prices without dividends.</p>${leaders ? byAi : ""}`;
    }

    // How long a company's list was in each year, and since when it names what it fears
    function long_run({ past, since }, short) {
        const most = Math.max(...past.map(([, words]) => words)), [first, last] = [past[0], past.at(-1)], change = Math.round((last[1] / first[1] - 1) * 100), groups = new Map();
        for (const [label, [from, whole]] of Object.entries(since)) { const key = whole ? 0 : from; groups.set(key, [...(groups.get(key) ?? []), label]); }
        const wordOf = (label) => (data.fears ?? []).find(([one]) => one === label)?.[1] ?? [lead, ...spread, ...faded].find(([one]) => one === label)?.[1] ?? label;
        return `<h3>${safe(short)}'s List Is ${Math.abs(change) < 5 ? "About as Long as" : `${Math.abs(change)}% ${change > 0 ? "Longer" : "Shorter"} Than`} in ${first[0].slice(0, 4)}</h3><p class="cw-calm">Words in its list of risks, by the year of the report, and how many paragraphs were new. A fear can also be added to an older paragraph.</p>
            <div class="cw-years cw-long">${past.map(([filed, words, added]) => `<span><b>${number(Math.round(words / 100) * 100)}</b><i style="height:${words / most * 100}%"></i><small>${filed.slice(0, 4)}</small><small>${added === null ? "&nbsp;" : `${number(added)} new`}</small></span>`).join("")}</div>
            <h3 class="cw-what">How Long It Has Named These Fears</h3><p class="cw-calm">In every report since then. Press one to see who else does.</p>${[...groups].sort(([one], [other]) => other - one).map(([from, labels]) => `<div class="cw-from"><b>${from === Number(last[0].slice(0, 4)) ? `New in ${from}` : from ? `Since ${from}` : `${first[0].slice(0, 4)} or Before`}</b><div class="cw-tags"><div>${labels.sort().map((label) => `<button data-word="${safe(wordOf(label))}">${safe(inTitle(label))}</button>`).join("")}</div></div></div>`).join("")}`;
    }

    // A share against the S&P 500 since the report, both from 0
    function since_then(line, short, filed) {
        const wide = innerWidth > 900 ? 1100 : 360, high = innerWidth > 900 ? 300 : 230, right = 62, last = line.at(-1), all = line.flatMap(([, one, other]) => [one, other]), low = Math.min(0, ...all), top = Math.max(0, ...all), gap = Math.max(top - low, 1);
        const x = (at) => at / (line.length - 1) * (wide - right), y = (value) => 10 + (top - value) / gap * (high - 36), path = (at) => line.map((row, place) => `${place ? "L" : "M"}${x(place).toFixed(1)} ${y(row[at]).toFixed(1)}`).join("");
        let [one, other] = [y(last[1]), y(last[2])]; // the two numbers at the end don't stand on each other
        if (Math.abs(one - other) < 17) { const middle = Math.min(Math.max((one + other) / 2, 18), high - 40), up = last[1] >= last[2] ? 1 : -1; one = middle - 8.5 * up; other = middle + 8.5 * up; }
        const step = [5, 10, 20, 25, 50, 100, 200, 500, 1000, 2000].find((size) => gap / size <= 4.5) ?? 5000, marks = []; for (let value = Math.ceil(low / step) * step; value <= top; value += step) if (value) marks.push(value);
        const labels = [0, Math.round((line.length - 1) / 2), line.length - 1], apart = last[1] - last[2], points = (value) => `${Math.abs(value).toFixed(Math.abs(value) < 99.95 ? 1 : 0)} points`;
        return `<h3>${safe(short)} Did ${Math.abs(apart) < 1 ? "About as Well as" : `${points(apart).replace("points", "Points")} ${apart > 0 ? "Better" : "Worse"} Than`} the S&amp;P 500</h3><p class="cw-calm">Change since the first close after the report of ${day(filed)}, week by week, without dividends</p>
            <svg class="cw-chart" viewBox="0 0 ${wide} ${high}" role="img" aria-label="${safe(short)} ${signed(last[1])}, S&amp;P 500 ${signed(last[2])}">${marks.map((value) => `<line class="cw-grid" x1="0" x2="${wide - right}" y1="${y(value)}" y2="${y(value)}"/><text class="cw-day" x="0" y="${y(value) - 4}">${value > 0 ? "+" : "−"}${Math.abs(value)}%</text>`).join("")}<line x1="0" x2="${wide - right}" y1="${y(0)}" y2="${y(0)}"/><path class="cw-sp" d="${path(2)}"/><path d="${path(1)}"/><text x="${wide - right + 6}" y="${other + 4}" class="cw-sp">${signed(last[2])}</text><text x="${wide - right + 6}" y="${one + 4}">${signed(last[1])}</text>${labels.map((at, place) => `<text class="cw-day" x="${x(at)}" y="${high - 4}" text-anchor="${["start", "middle", "end"][place]}">${day(line[at][0]).replace(/, .*/, "")}</text>`).join("")}</svg>
            <p class="cw-key"><span>${safe(short)}</span><span class="cw-sp">S&amp;P 500</span></p>`;
    }

    // Where it is most common: the share of each industry's companies that write about it
    function sectors(now, old, companies) {
        const all = new Map(), those = new Map(), earlier = new Map();
        for (const company of companies) if (company[7]) all.set(company[7], (all.get(company[7]) ?? 0) + 1);
        for (const place of now) those.set(companies[place][7], (those.get(companies[place][7]) ?? 0) + 1);
        for (const place of old) earlier.set(companies[place][7], (earlier.get(companies[place][7]) ?? 0) + 1);
        const percent = (share) => (share > 0 && share < .01 ? "<1" : Math.round(share * 100));
        const shares = [...those].filter(([name]) => all.get(name) >= FEWEST_IN_SECTOR).map(([name, many]) => [name, many / all.get(name)]).sort((one, other) => other[1] - one[1]).slice(0, 4);
        if (now.length < 20 || shares.length < 2) return "";
        return `<details class="cw-where"${globalThis.innerWidth > 900 ? " open" : ""}><summary>Where It Is Most Common</summary>${shares.map(([name, share]) => `<p><span>${safe(name)}</span><i style="--w:${share / shares[0][1] * 100}%"></i><b><span>${percent((earlier.get(name) ?? 0) / all.get(name))}% →</span> ${percent(share)}%</b></p>`).join("")}<small>Share of each sector's companies, ${before} → ${year}</small></details>`;
    }

    // What one company added to its list of risks
    async function company(ticker) {
        const now = ++turn;
        stand("", true);
        const way = (name) => pathTo("", safe(name));
        out.innerHTML = '<p class="cw-calm">Opening its report …</p>';
        let companies, named, texts;
        try {
            companies = await companiesOf();
            if (!companies.some((one) => one[0] === ticker)) { if (now === turn) out.innerHTML = `${way(ticker)}<p class="cw-then">We don't have two yearly reports of ${safe(ticker)} to compare.</p>`; return; }
            [named, texts] = await Promise.all([load(`${folder}/named.json`), load(`${folder}/texts/${fileOf(ticker)}.json`)]);
        } catch (error) { console.error(error); if (now === turn) out.innerHTML = `${way(ticker)}<p class="cw-then">Its report didn't load. Please try again.</p>`; return; }
        if (now !== turn) return;
        const place = companies.findIndex((one) => one[0] === ticker), [, name, link, filed, , filedBefore] = companies[place], many = companies[place][8], about = companies[place][9] ?? [], short = shortName(name);
        const has = (list) => places(list).includes(place), started = named.filter(([, , those, old]) => has(those) && !has(old)), stopped = named.filter(([, , those, old]) => !has(those) && has(old));
        const first = started.map(([label, word]) => [label, word, ...(texts.now.map(([text]) => [clean(text), hits(clean(text), wordsOf(word))]).filter(([, where]) => where.length).sort(([one], [other]) => RISKY.test(other) - RISKY.test(one))[0] ?? [])]).filter(([, , text]) => text);
        const [main, since] = companies[place][10] ?? [], every = addedIn(texts), told = every.some(({ plainly }) => plainly), rewritten = texts.now.filter(([, kind]) => kind === 1).length;
        const added = every, few = told ? FEW - 1 : FEW;
        const own = companies[place][11], peers = companies.filter((one) => one[7] && one[7] === companies[place][7]), industry = safe(companies[place][7]);
        const pills = (list) => list.map(([label, word]) => `<button data-word="${safe(word)}">${safe(inTitle(label))}</button>`).join("");
        const readable = ([text, , about, most]) => 4 * !!about + 2 * /^[A-Z].*[.!?]$/.test(most) + /^[A-Z]/.test(clean(text)); // what has a subject and a whole sentence stands first
        const changed = texts.now.filter(([text, kind], at) => kind === 1 && texts.now.findIndex(([other, its]) => its === 1 && bareText(other) === bareText(text)) === at).map(([text, , at, about]) => { const line = at === undefined || at === null ? "" : redline(clean(texts.old[at]), clean(text)); return [text, line, about, ...(line ? newest(line).slice(1) : ["", 0])]; }).sort((one, other) => readable(other) - readable(one) || other[4] - one[4]), gone = (texts.gone ?? []).map((at) => texts.old[at]);
        const above = own ? Math.round(peers.filter((one) => one[11] && one[11][2] < own[2]).length / peers.length * 100) : 0;
        const tile = (label, value, note, kind = "") => `<div><span>${label}</span><b class="${kind}">${value}</b><small>${note}</small></div>`;
        const tiles = own ? `<div class="cw-tiles">${tile("New Paragraphs", number(many), many >= data.typical * 3 ? `Far more than the usual ${data.typical}` : `A typical company adds ${data.typical}`)}${tile("Rewritten", number(changed.length), "Older risks in other words")}${tile("Text Changed", `${own[2]}%`, peers.length >= FEWEST_IN_SECTOR ? `${above >= 50 ? `Higher than ${above}%` : `Lower than ${Math.round(peers.filter((one) => one[11] && one[11][2] > own[2]).length / peers.length * 100)}%`} of its industry` : "Share of its words")}${own.length > 3 ? tile("Shares Since", signed(own[3]), `S&amp;P 500 ${signed(own[4])}, to ${day(data.priced).replace(/, .*/, "")}`) : ""}</div>` : "";
        const share = (list) => { const those = new Set(places(list)); return Math.round(companies.filter((one, at) => one[7] === companies[place][7] && those.has(at)).length / peers.length * 100); }, entry = (label) => named.find(([one]) => one === label); // what few others name says most about a company, so it stands first
        const mention = first.map((one) => [one, share(entry(one[0])[2])]).sort(([, one], [, other]) => one - other).map(([[label, word, text, where]], at) => { const all = entry(label); const line = data.said?.[wordsOf(word).join(" ")]?.[ticker];
            return `<details class="cw-one cw-topic"${at > 2 ? " hidden" : ""}><summary><span><b>${safe(inTitle(label))}</b><span>${line ? `${safe(line)} ` : ""}${peers.length >= FEWEST_IN_SECTOR ? `<em>${share(all[2])}% of its industry mentions it${share(all[3]) === share(all[2]) ? ", as many as" : `, ${share(all[3])}%`} a year before.</em>` : line ? "" : safe(sentence(text, where[0]))}</span></span></summary>${quote([text], where) + lastYear(texts, text, where[0])}<button class="cw-rest" data-word="${safe(word)}">See Others That Mention It</button></details>`; }).join("") + (first.length > 3 ? `<button class="cw-all" data-rest>Show ${first.length - 3} More</button>` : "");
        const more = (list, few) => (list.length > few ? `<button class="cw-all" data-rest>Show ${list.length - few} More</button>` : "");
        const views = [
            ["New", many, () => `${told ? `<p class="cw-calm"><span class="cw-near">A typical company adds ${data.typical} paragraphs. </span>Our words, written with the help of AI. Press one for the company's own.</p>` : many ? `<p class="cw-calm"><span class="cw-near">A typical company adds ${data.typical} paragraphs. </span>In its own words. Our short lines cover the largest companies so far.</p>` : ""}
                ${added.length ? `<div class="cw-list cw-added">${added.map(({ text, title, about, plainly, topic }, at) => `<details class="cw-one cw-topic"${at >= few ? " hidden" : ""}><summary><span><b>${safe((plainly ? topic : about) || "Other Risk")}</b><span>${safe(plainly || title)}</span></span></summary><blockquote>${plainly ? "<small>In its own words</small>" : ""}${safe(text)}</blockquote></details>`).join("")}${more(added, few)}</div>` : '<p class="cw-then">It added no new paragraph.</p>'}
                ${mention ? `<h3 class="cw-what">Words It Didn't Use Before</h3><div class="cw-list cw-added">${mention}</div>` : ""}${stopped.length ? `<div class="cw-tags"><h3>No Longer Mentions</h3><div>${pills(stopped)}</div></div>` : ""}`],
            ["Rewritten", changed.length, () => `<p class="cw-calm"><ins>Added words</ins><span class="cw-too"> and <del>removed words</del></span> against last year's report, all in the company's words.</p><button class="cw-swap" aria-pressed="${innerWidth > 900}">${innerWidth > 900 ? "Hide" : "Show"} Removed Words</button><div class="cw-list cw-added">${changed.map(([text, line, about, most, bits], place) => { return `<details class="cw-one cw-topic cw-line"${place >= few ? " hidden" : ""}${place ? "" : " open"}><summary><span><b>${safe(about || "Other Risk")}</b><span>${safe(/^[A-Z].*[.!?]$/.test(most) ? most : most ? `Now with “${most}”` : gist(clean(text)))} <em>${line ? `${Math.round(bits)}% new words` : "Put together from several old paragraphs"}</em></span></span></summary><p>${line || safe(clean(text))}</p></details>`; }).join("")}${more(changed, few)}</div>`],
            ["Removed", gone.length, () => `<p class="cw-calm">It stood in the report of ${day(filedBefore)} and isn't in the new one. A company can drop a risk because it passed, or because it says the same elsewhere.</p>${gone.map((text, place) => `<div class="cw-line"${place >= few ? " hidden" : ""}><p>${safe(clean(text))}</p></div>`).join("")}${more(gone, few)}`],
            ["Five Years", 0, () => long_run(texts, short)],
            ["Shares", 0, () => since_then(texts.shares, short, filed)],
            ["Industry", 0, () => { const near = peers.filter((one) => one[11]).slice(0, 8), list = near.includes(companies[place]) || !own ? near : [companies[place], ...near.slice(0, 7)]; return `<p class="cw-calm">The largest companies in ${industry}. Press one for its report.</p>${table(list, null, ticker)}`; }],
        ].filter(([name, many]) => (name === "Industry" ? own && peers.length > 2 : name === "Shares" ? texts.shares?.length > 3 : name === "Five Years" ? texts.past?.length > 2 : many || name === "New"));
        out.innerHTML = `${way(short)}<h2 class="cw-name">${logo(ticker)}<span>${safe(short)}</span></h2><p class="cw-main">${main ? safe(main) : started.length || (many && about.length) ? `${fresh(started.map(([label]) => label), many ? about : [])}.` : many ? `It added ${count(many, "new paragraph", "new paragraphs")} to its list of risks.` : "It added no new paragraph to its list of risks."}</p>${since ? `<p class="cw-since"><b>Since then:</b> ${safe(since)}</p>` : ""}
            <p class="cw-then">Report of ${day(filed)}, compared with ${day(filedBefore)}. <a href="${SEC}${link}" target="_blank" rel="noopener" class="cw-out-link">Read It at the SEC</a></p>${tiles}
            <div class="cw-kinds cw-company-parts">${views.map(([name, many], at) => `<button data-part="${at}"${at ? " data-pro" : ""} aria-pressed="${!at}">${name}${many ? ` ${number(many)}` : ""}</button>`).join("")}</div><div class="cw-view">${views[0][2]()}</div>
            <p class="cw-note">A new paragraph can be a new danger, or an old one told differently. It doesn't say that anything has happened.${own?.length > 3 ? " Many things move a share. The change since the report doesn't show that this list was the reason." : ""}</p><div class="cw-end"><a class="cw-go" href="${site}/stock/${encodeURIComponent(ticker)}">See ${safe(short)}'s Stock Page</a></div>`;
        const pick = out.querySelector(".cw-kinds"), view = out.querySelector(".cw-view");
        pick.onclick = ({ target }) => { const button = target.closest("[data-part]"); if (!button) return; for (const each of pick.children) each.setAttribute("aria-pressed", each === button); view.innerHTML = views[button.dataset.part][2](); hideMissing(view); };
        view.classList.toggle("cw-calmer", innerWidth <= 900); // on phones the removed words make a paragraph hard to read
        view.addEventListener("click", ({ target }) => { const swap = target.closest(".cw-swap"); if (swap) { const calmer = view.classList.toggle("cw-calmer"); swap.setAttribute("aria-pressed", !calmer); swap.textContent = `${calmer ? "Show" : "Hide"} Removed Words`; } });
        hideMissing(out);
    }

    // Companies that fit what is being typed. Enter opens the first one only if its name or ticker starts with the text, else it looks for the word
    async function offer() {
        const text = field.value.trim().toLowerCase();
        if (text.length < 2) { offers.hidden = true; return; }
        const companies = await companiesOf().catch(() => []);
        if (field.value.trim().toLowerCase() !== text || document.activeElement !== field) return;
        const fits = companies.map((one) => [one, one[0].toLowerCase() === text ? 0 : one[1].toLowerCase().startsWith(text) ? 1 : text.length > 2 && one[1].toLowerCase().includes(` ${text}`) ? 2 : 9]).filter(([, rank]) => rank < 9).sort((one, other) => one[1] - other[1]).slice(0, 4);
        offers.innerHTML = fits.map(([one, rank]) => `<button type="button" data-company="${safe(one[0])}"${rank < 2 ? " data-sure" : ""}>${logo(one[0])}<b>${safe(one[1])}</b><small>${safe(one[0])}</small></button>`).join("");
        offers.hidden = !fits.length;
        hideMissing(offers);
    }
    field.addEventListener("input", offer);
    field.addEventListener("blur", () => setTimeout(() => { offers.hidden = true; }, 200));

    box.querySelector("form").onsubmit = (event) => { event.preventDefault(); const text = field.value.trim(), known = tab ? null : offers.querySelector("[data-sure]"); field.blur(); if (text) visit(known && !offers.hidden ? `?company=${encodeURIComponent(known.dataset.company)}` : `?word=${encodeURIComponent(text)}`); };
    field.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); event.stopPropagation(); box.querySelector("form").requestSubmit(); } }); // page.js takes the cursor out of a box at Enter, before the form hears of it
    box.addEventListener("click", ({ target }) => {
        const word = target.closest("[data-word]")?.dataset.word, ticker = target.closest("[data-company]")?.dataset.company, day = target.closest("[data-day]")?.dataset.day, which = target.closest("[data-tab]")?.dataset.tab, rest = target.closest("[data-rest]");
        if (word || ticker || day || which !== undefined) visit(day ? `?day=${day}` : word ? `?word=${encodeURIComponent(word)}` : ticker ? `?company=${encodeURIComponent(ticker)}` : which ? `?view=${which}` : "");
        const side = target.closest("[data-side-of]");
        if (side) { side.closest("section").dataset.side = side.dataset.sideOf; for (const each of side.parentElement.children) each.setAttribute("aria-pressed", each === side); }
        if (rest) { for (const part of rest.parentElement.children) part.hidden = false; rest.remove(); }
    });
    go(location.search);
}
