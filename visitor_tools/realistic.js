// Is This Growth Realistic? as a tool: how fast a company has to grow to be worth its price, and how many five-year runs of companies its size were that fast.
// The figures come from growth_price.for_tool(). The sums here are those of stock_case.needed_growth and share_at, and tests/test_growth_new.py holds both together.

const STYLES = "/* realistic.css */";
const FIELDS = ["ticker", "name", "industry", "cap", "byProfit", "earns", "amount", "price", "base", "dividend", "usual", "past", "counted", "expected", "size", "kinds", "lately", "margin", "before", "ago", "adjusted"];
const YEARS = [3, 5, 10], WANTED = [0.06, 0.08, 0.1, 0.12, 0.15], USUAL = { years: 5, want: 0.1, pe: "large" }, MOST = 6, STEP = 100;
const TABS = [["big", "Big Picture"], ["companies", "Companies"], ["compare", "Compare"], ["mine", "My Stocks"], ["history", "Historical Analysis", "History"]];
const PICKS = ["AAPL", "NVDA", "TSLA", "MSFT", "LLY", "PLTR", "AMZN"];
const SIZES = [["s", "$10M to $100M", "$10 to 100 million"], ["m", "to $1B", "$100 million to 1 billion"], ["l", "to $10B", "$1 to 10 billion"], ["x", "to $50B", "$10 to 50 billion"], ["g", "Over $50B", "over $50 billion"]];
const KINDS = [["", "Any Growth Before"], ["<5", "Under 5% Before"], ["5-15", "5% to 15% Before"], ["15-30", "15% to 30% Before"], ["30+", "30% or More Before"]];
const WAS = { "<5": "under 5%", "5-15": "5% to 15%", "15-30": "15% to 30%", "30+": "30% or more" };
const ZONES = [[40, 101, "40 or More of 100"], [20, 40, "20 to 39 of 100"], [10, 20, "10 to 19 of 100"], [3, 10, "3 to 9 of 100"], [-1, 3, "Fewer Than 3 of 100"]];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const CISCO = ["https://www.sec.gov/Archives/edgar/data/0000858877/000109581100003692/f65797e10-k.txt", "https://www.sec.gov/Archives/edgar/data/858877/000119312505187168/dex131.htm"];

// ---------------------------------------------------------------- sums and words, which the tests run without a page

/** The growth a year that turns the price into wanted a year, dividends included, if buyers pay pe for each dollar of profit at the end. */
const needed = (one, pe, years = USUAL.years, want = USUAL.want) => (1 + want - one.dividend) * (one.price / (one.base * pe)) ** (1 / years) - 1;
/** How many of 100 grew at least this fast, between the whole percents that were counted. */
function reached(of, growth, low = -30) {
    const at = Math.min(Math.max(growth * 100 - low, 0), of.length - 1), under = Math.floor(at);
    return of[under] + (of[Math.min(under + 1, of.length - 1)] - of[under]) * (at - under);
}
const groupOf = (one, years = USUAL.years) => `${one.byProfit ? "profit" : "sales"}-${years}-${one.size}-${one.byProfit ? "" : one.kinds[YEARS.indexOf(years)]}`;
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]).replaceAll("'", "’");
const percent = (value, digits = 0) => { if (value === null || value === undefined) return "–"; const text = (Math.abs(value) * 100).toFixed(digits); return `${value < 0 && Number(text) ? "−" : ""}${Number(text).toLocaleString("en-US", { minimumFractionDigits: digits })}%`; };
const signed = (value) => (value >= 0.005 ? "+" : "") + percent(value);
const money = (millions) => { const [amount, unit] = millions >= 999_950 ? [millions / 1e6, "T"] : millions >= 999.5 ? [millions / 1e3, "B"] : [millions, "M"]; return `$${amount >= 100 && unit !== "T" ? amount.toFixed(0) : amount.toFixed(1).replace(/\.0$/, "")}${unit}`; };
const few = (value) => (value === 0 ? "0" : value < 0.95 ? "<1" : value.toFixed(0));
const times = (growth, years) => { const many = (1 + growth) ** years; return many >= 10 ? many.toFixed(0) : many.toFixed(1); };
const whose = (name) => `${safe(name)}${name.endsWith("s") ? "’" : "’s"}`;
const noun = (one) => (one.byProfit ? "profit" : "sales");
const big = (word) => word[0].toUpperCase() + word.slice(1);
const listed = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`);
const dayOf = (text, short = false) => `${short ? MONTHS[text.slice(5, 7) - 1].slice(0, 3) : MONTHS[text.slice(5, 7) - 1]} ${+text.slice(8)}, ${text.slice(0, 4)}`;

/** What the price asks for, in one line. */
function headline(one, growth, years) {
    if (growth > 0.01) return `${whose(one.name)} Price Counts on ${times(growth, years)} Times ${one.adjusted ? "This Year’s" : "Today’s"} ${big(noun(one))}`;
    return growth >= -0.01 ? `${whose(one.name)} Price Counts on the Same ${big(noun(one))} as Today` : `${whose(one.name)} Price Allows ${big(noun(one))} to Fall by ${percent(1 - (1 + growth) ** years)}`;
}

/** The sizes that were counted, in words. */
function like(one, group, years) {
    const kind = one.byProfit ? "" : one.kinds[YEARS.indexOf(years)], size = group.wide ? "over $10 billion" : SIZES.find(([key]) => key === one.size)[2];
    return `with ${size} in sales${one.byProfit ? " that kept 5% of it or more as profit" : ""}${kind ? ` whose sales had grown ${WAS[kind]} a year over three years` : ""}`;
}

/** 100 cases, the fastest first: the growth a year of each, -1 for further down than was counted, or null for a company that stopped reporting. */
function hundred(group, low = -30) {
    const gone = Math.round(group.gone), { of } = group;
    return Array.from({ length: 100 }, (_, place) => {
        const rank = place + 0.5;
        if (place >= 100 - gone) return null;
        if (rank > of[0]) return -1;
        let at = of.length - 1;
        while (at > 0 && of[at] < rank) at -= 1;
        return (low + at + (at === of.length - 1 ? 0 : (of[at] - rank) / Math.max(of[at] - of[at + 1], 1e-9))) / 100;
    });
}

/** The growth that this many of 100 reached or passed. */
function atRank(group, rank, low = -30) {
    if (group.of[0] < rank) return -0.45;
    let at = 0;
    while (at < group.of.length - 1 && group.of[at + 1] >= rank) at += 1;
    return (low + at) / 100;
}

// ---------------------------------------------------------------- the page

export default function ({ data, parentElement }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "growtool";
    root.innerHTML = `<style>${STYLES}</style><header class="top"><h1>Is This Growth Realistic?</h1><span class="free"><span class="lo">BullArrow </span>Pro · Free for Now</span><nav aria-label="Parts of Is This Growth Realistic?">${TABS.map(([key, name, short]) => `<button data-tab="${key}">${short ? `<span class="lo">${name}</span><span class="sh">${short}</span>` : name}</button>`).join("")}</nav><span class="until"></span></header><main id="w"><p class="empty">Loading the companies …</p></main>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.growtool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.growtool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.growtool) #page > :not(:has(.growtool)):not([data-part]) {display: none;} .block-container:has(.growtool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => tool(data, host, root).catch((error) => {
        console.error(error);
        root.querySelector("#w").innerHTML = '<p class="empty">The companies didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#w button").onclick = begin;
    });
    begin();
}

async function tool(data, host, root) {
    const answer = await fetch(data.file);
    if (!answer.ok) throw new Error(`${data.file}: ${answer.status}`);
    const D = await answer.json(), $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)];
    const C = D.rows.map((row) => Object.fromEntries(FIELDS.map((field, at) => [field, row[at]]))), at = new Map(C.map((one) => [one.ticker, one])), LARGE = D.pe, site = data.site ?? "";
    for (const one of C) {
        one.key = groupOf(one);
        one.pe = one.earns ? one.price / one.base : null;
        one.growth = needed(one, LARGE);
        one.did = reached(D.groups[one.key].of, one.growth, D.low);
    }
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
    const keep = (name, value) => { try { localStorage.setItem(`offherd:${name}`, JSON.stringify(value)); } catch { /* a browser that saves nothing */ } };
    const phone = () => innerWidth < 900;
    $(".until").textContent = `Prices of ${dayOf(D.day, true)}`;

    // ---------------------------------------------------------------- what is on the screen, which the address holds as well
    const fresh = () => ({ tab: "big", ticker: null, pe: USUAL.pe, years: USUAL.years, want: USUAL.want, own: null, with: null });
    const S = { ...fresh(), filter: "all", sort: "cap", find: "", shown: STEP, what: "sales", span: 5, kind: "" };
    let one = null; // whether a phone shows a company and not the list
    const last = () => { const ticker = kept("growth-company"); return at.has(ticker) ? ticker : at.has(PICKS[0]) ? PICKS[0] : C[0].ticker; };
    const number = (text, low, high) => (text !== null && text.trim() !== "" && Number(text) >= low && Number(text) <= high ? Number(text) : null);
    function read() {
        const asked = new URLSearchParams(location.search), ticker = asked.get("company")?.toUpperCase();
        const tab = asked.get("tab") ?? { one: "companies", two: "compare", own: "mine", past: "history" }[asked.get("view")] ?? (["growth", "want", "years"].some((key) => asked.has(key)) ? "companies" : "big"); // view is from links before January 2027
        Object.assign(S, fresh(), { tab: TABS.some(([key]) => key === tab) ? tab : "big", ticker: at.has(ticker) ? ticker : last() });
        one = S.tab === "companies" && at.has(ticker);
        const pe = asked.get("pe"), years = Number(asked.get("years")), want = number(asked.get("want"), 1, 30), own = number(asked.get("growth"), D.low, 60);
        if (pe === "usual" || pe === "now") S.pe = pe; else S.pe = number(pe, 3, 200) ?? USUAL.pe;
        if (YEARS.includes(years)) S.years = years;
        if (want !== null) S.want = want / 100;
        if (own !== null) S.own = own / 100;
        const beside = `${asked.get("view") === "two" && ticker ? `${ticker},` : ""}${asked.get("with") ?? ""}`.toUpperCase().split(",").filter((name) => at.has(name));
        S.with = beside.length ? [...new Set(beside)].slice(0, MOST) : ["AAPL", "NVDA", "MSFT", "TSLA"].filter((name) => at.has(name));
    }
    function address() {
        const asked = new URLSearchParams();
        if (S.tab !== "big") asked.set("tab", S.tab);
        if (S.tab === "big" || S.tab === "companies" && (one || !phone())) {
            asked.set("company", S.ticker);
            if (S.pe !== USUAL.pe) asked.set("pe", S.pe);
        }
        if (S.tab === "companies" && asked.has("company")) {
            if (S.years !== USUAL.years) asked.set("years", S.years);
            if (S.want !== USUAL.want) asked.set("want", Math.round(S.want * 100));
            if (S.own !== null) asked.set("growth", +(S.own * 100).toFixed(1));
        }
        if (S.tab === "compare") asked.set("with", S.with.join(","));
        return `${location.pathname}${asked.size ? `?${asked}` : ""}`;
    }
    const go = (change) => { // change is a step that Back undoes. Without one, only the address is renewed
        history.replaceState({ ...history.state, realistic: true, at: scrollY }, "");
        if (!change) return history.replaceState(history.state, "", address());
        change();
        history.pushState({ ...history.state, at: 0 }, "", address()); // after the change, as search_box/page.js takes a push of the same address for none
    };
    const choose = (ticker) => { Object.assign(S, { ticker, pe: USUAL.pe, own: null }); keep("growth-company", ticker); };

    // ---------------------------------------------------------------- small pieces
    const logo = (ticker, name = at.get(ticker)?.name ?? D.names[ticker] ?? ticker) => `<i class="lg" data-letter="${safe(name[0])}"><img src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt="" loading="lazy"></i>`;
    on(root, "error", ({ target }) => target.tagName === "IMG" && target.parentElement?.dataset.letter && target.replaceWith(target.parentElement.dataset.letter), true);
    const nameOf = (ticker) => safe(at.get(ticker)?.name ?? D.names[ticker] ?? ticker);
    const peOf = (company, which) => (which === "large" ? LARGE : which === "usual" ? company.usual : which === "now" ? company.pe : which);
    const finalPe = (company) => peOf(company, S.pe) ?? LARGE;
    const pressed = (yes) => `aria-pressed="${Boolean(yes)}"`;
    const choices = (key, options, chosen) => `<div class="seg" role="group">${options.map(([value, name]) => `<button data-set="${key}" data-value="${value}" ${pressed(String(value) === String(chosen))}>${name}</button>`).join("")}</div>`;
    const finder = (key, words) => `<div class="finder"><input class="in" type="search" data-find="${key}" placeholder="${words}" aria-label="${words}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60"><div class="sug" hidden></div></div>`;
    const found = (text) => { const asked = text.trim().toLowerCase().replaceAll("’", "'"); return asked ? C.filter((company) => company.ticker.toLowerCase().startsWith(asked) || company.name.toLowerCase().includes(asked)).sort((a, b) => (b.ticker.toLowerCase() === asked) - (a.ticker.toLowerCase() === asked) || b.name.toLowerCase().startsWith(asked) - a.name.toLowerCase().startsWith(asked) || b.cap - a.cap) : []; };
    const LEFT = "Banks, insurers, property companies, funds and very small companies aren’t counted here.";
    const didAt = (company, pe, years, want) => reached(D.groups[groupOf(company, years)].of, needed(company, pe, years, want), D.low);

    // ---------------------------------------------------------------- Big Picture
    /** 100 dots, each one in a hundred of the real cases, placed by how much was there five years later. */
    function swarm(box, company, growth) {
        const wide = box.clientWidth, small = wide < 560, r = small ? 4.3 : 7.2, step = 2 * r + (small ? 0.8 : 1.4), tall = small ? 168 : 268, across = small ? 4 : 5, badge = small ? 30 : 38;
        const left = across * step + (small ? 10 : 24), low = -0.3, high = 0.66, x = (value) => left + (Math.min(Math.max(value, low), high) - low) / (high - low) * (wide - left - r * 2), floor = tall - r;
        const cases = hundred(D.groups[company.key], D.low), dots = [], placed = [];
        [...cases.filter((value) => value === -1), ...cases.filter((value) => value === null)].forEach((value, n) => dots.push([r + (n % across) * step, floor - Math.floor(n / across) * step, value]));
        for (const value of cases.filter((value) => value !== null && value !== -1).sort((a, b) => a - b)) {
            const here = x(value), near = placed.filter(([other]) => Math.abs(other - here) < step);
            const up = [floor, ...near.map(([other, y]) => y - Math.sqrt(step * step - (other - here) ** 2))].sort((a, b) => b - a).find((y) => near.every(([other, its]) => (other - here) ** 2 + (its - y) ** 2 >= step * step - 0.01));
            placed.push([here, up]);
            dots.push([here, up, value]);
        }
        const line = x(growth), marks = [[0.5, "Half"], [1, "Same"], [2, "2×"], [3, "3×"], [5, "5×"], [10, "10×"]].map(([many, name]) => `<text x="${x(many ** 0.2 - 1)}" y="${tall + 19}" text-anchor="middle">${name}</text>`).join("");
        const need = Math.abs(growth) < 0.01 ? "needs the same" : `${growth < 0 ? "can fall to" : "needs"} ${times(growth, 5)}×`;
        box.innerHTML = `<svg viewBox="0 0 ${wide} ${tall + 26}" height="${tall + 26}" role="img" aria-label="${few(reached(D.groups[company.key].of, growth, D.low))} of 100 did it">
            <rect class="win" x="${line}" y="${badge / 2}" width="${Math.max(wide - line, 0)}" height="${tall - badge / 2}" rx="10"/>
            ${dots.map(([cx, cy, value]) => `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${value === null ? r - 0.8 : r}"${value === null ? ' class="gone"' : value !== -1 && value >= growth ? ' class="did"' : ""}/>`).join("")}
            <path class="floor" d="M0 ${tall + 2}H${wide}"/>${marks}<text x="0" y="${tall + 19}">Far less</text><path class="line" d="M${line} ${badge}V${tall + 2}"/></svg>
            <div class="badge" style="left: ${line - badge / 2}px; --s: ${badge}px">${logo(company.ticker)}<b class="${line > wide * 0.62 ? "before" : ""}">${need}</b></div>`;
    }

    function someDid(company, growth) {
        const did = reached(D.groups[company.key].of, growth, D.low);
        if (Math.abs(growth) <= 0.01) return `<div class="who"><b>${100 - Math.round(did)} of 100 made less ${noun(company)} five years later, or stopped reporting.</b></div>`;
        if (growth < 0) return "";
        const seen = new Set(), others = examples(company)[0].filter((row) => row[5] >= growth && row[0] !== company.ticker && !seen.has(row[0]) && seen.add(row[0])).slice(0, phone() ? 2 : 3);
        return others.length ? `<div class="who"><b>Some That Did</b>${others.map((row) => `<span>${logo(row[0])}<span>${nameOf(row[0])}<small>${(row[4] / row[2]).toFixed(1)}×, ${row[1]} to ${row[3]}</small></span></span>`).join("")}</div>` : "";
    }
    const examples = (company) => D.examples[company.key.replace("-5-", "-")] ?? [[], []];

    function bars(company, growth) {
        const rows = [["Price Counts On", growth, "me"], company.counted && company.past !== null ? [`Its Past ${company.counted} Years`, company.past, ""] : null, company.expected !== null ? ["Analysts, 2 Years", company.expected, ""] : null].filter(Boolean), most = Math.max(0.05, ...rows.map(([, value]) => Math.abs(value)));
        return `<div class="bars">${rows.map(([name, value, kind]) => `<div class="${kind}"><span>${name}</span><span><i class="${value < 0 ? "less" : ""}" style="width: ${Math.max(1.5, Math.abs(value) / most * 100)}%"></i></span><b>${percent(value)}</b></div>`).join("")}<small>Growth in ${noun(company)} a year${company.byProfit ? ". Past and analysts: for each share" : ""}.</small></div>`;
    }

    function why(company) { // what stands behind the 100
        const group = D.groups[company.key], growth = needed(company, finalPe(company)), firms = group.who && growth >= 0 ? group.who[Math.min(60, Math.round(growth * 100))] : null;
        return `The 10% a year includes dividends.${company.adjusted ? ` ${ONCE}` : ""}${company.byProfit ? " The number of shares is taken as unchanged." : ""}${company.byProfit ? "" : company.earns ? ` ${safe(company.name)} keeps less than 5% of its sales as profit, and so small a profit can grow by any rate. So sales are counted, as if it always kept the same share of them.` : ` ${safe(company.name)} makes little or no profit, so sales are counted, as if it kept ${percent(company.margin)} of them, like large companies in its field.`}
            A run is one company from one year on. Each dot is one in 100 of ${group.n.toLocaleString("en-US")} five-year runs at ${group.firms.toLocaleString("en-US")} companies ${like(company, group, 5)}, from 2009 on${firms ? `; ${firms.toLocaleString("en-US")} of them did it at least once` : ""}. Some rose from a weak year. History, not a forecast.`;
    }

    function opening() {
        const company = at.get(S.ticker), pe = finalPe(company), growth = needed(company, pe), did = reached(D.groups[company.key].of, growth, D.low);
        const choice = (key, under) => { const its = peOf(company, key); return its ? `<button data-set="pe" data-value="${key}" ${pressed(S.pe === key)}><b>$${its.toFixed(0)}</b><small>${under}</small><span>${few(didAt(company, its))} of 100</span></button>` : ""; };
        const other = [[company.usual, "at its usual"], [company.pe, "at today’s"]].filter(([its]) => its && S.pe === "large" && Math.round(its) !== LARGE).map(([its, words]) => `${few(didAt(company, its))} ${words} $${its.toFixed(0)}`);
        const picks = [...new Set([...(PICKS.includes(S.ticker) ? [] : [S.ticker]), ...PICKS])].filter((ticker) => at.has(ticker)).slice(0, 7);
        return `<section class="card first"><div class="pick">${picks.map((ticker) => `<button data-open="${ticker}" ${pressed(ticker === S.ticker)}>${logo(ticker)}<span><b>${nameOf(ticker).replace(" Technologies", "")}</b><small>${few(at.get(ticker).did)} of 100</small></span></button>`).join("")}${finder("open", "Any company")}</div>
            <div class="hero"><div class="say"><h2>${headline(company, growth, 5)}</h2><p class="if">So that a share bought today earns 10% a year, if buyers pay <b>$${pe.toFixed(0)}</b> for each $1 of profit in five years.</p>
                <div class="grow"><div>${money(company.amount)}<span>${company.adjusted ? "profit expected this year" : `${noun(company)} now`}</span></div><i></i><div>${money(company.amount * (1 + growth) ** 5)}<span>in five years${Math.abs(growth) < 0.01 ? "" : `, ${percent(growth)} a year`}</span></div></div>
                ${bars(company, growth)}
                <div class="sw"><p>${company.earns ? `Buyers now pay $${company.pe.toFixed(0)} for each $1 of profit. In five years?` : "In five years, buyers pay for each $1 of profit"}</p><div>${choice("large", "large companies")}${choice("usual", "its usual")}${choice("now", "same as now")}</div></div></div>
            <div class="pict"><div class="odds"><b>${did < 0.95 ? "Under 1" : did.toFixed(0)} of 100</b><span>five-year runs at companies its size ${growth > 0.01 ? "got there" : "did that or more"}</span></div>${other.length ? `<p class="alt">${other.join(", ")}</p>` : ""}<div class="swarm"></div>
                <div class="key"><span><i class="did"></i>Did it</span><span><i></i>Didn’t</span>${D.groups[company.key].gone >= 0.5 ? '<span><i class="gone"></i>Stopped reporting</span>' : ""}<span>Across: ${noun(company)} after five years</span></div>${someDid(company, growth)}</div></div>
            <p class="end">${why(company)}</p><button class="bt" data-row="${company.ticker}">Open ${safe(company.name)} in Full</button></section>`;
    }

    /** The one of the largest companies whose count changed most in a month, by its price alone. */
    function moved() {
        const rows = C.slice(0, 50).filter((company) => company.ago > 0).map((company) => [company, reached(D.groups[company.key].of, needed({ ...company, price: company.ago }, LARGE), D.low)]).sort((a, b) => Math.abs(b[0].did - b[1]) - Math.abs(a[0].did - a[1]));
        const [company, before] = rows[0] ?? [];
        if (!company || Math.abs(company.did - before) < 2) return "";
        return `<button class="moved" data-open="${company.ticker}" data-up>${logo(company.ticker)}<span><small>Changed Most Since ${dayOf(D.before, true)}</small><b>${nameOf(company.ticker)}: ${few(before)} then, ${few(company.did)} of 100 now</b><small>Its share ${company.price > company.ago ? "rose" : "fell"} ${percent(Math.abs(company.price / company.ago - 1))}, so its price counts on ${company.price > company.ago ? "more" : "less"}.</small></span></button>`;
    }

    function fifty() {
        const zones = ZONES.map(([low, high]) => C.slice(0, 50).filter((company) => Math.round(company.did) >= low && Math.round(company.did) < high));
        return `<section class="card"><h2>How Rare Is the Growth the 50 Largest Count On?</h2><p class="sub">${zones[4].length} of them count on growth seen in fewer than 3 of 100 runs at companies their size, ${zones[0].length} on growth seen in 40 or more. Press a logo.</p>
            <div class="zones" style="--cols: ${zones.map((its) => `minmax(0, ${Math.max(its.length, 7)}fr)`).join(" ")}">${ZONES.map(([, , name], n) => `<div class="z${n}"><header><b>${name}</b><span>${zones[n].length} ${zones[n].length === 1 ? "company" : "companies"}</span></header><div>${zones[n].map((company) => `<button data-open="${company.ticker}" data-up title="${safe(company.name)}: ${percent(company.growth)} a year" aria-label="${safe(company.name)}" ${pressed(company.ticker === S.ticker)}>${logo(company.ticker)}</button>`).join("")}</div></div>`).join("")}</div>${moved()}
            <p class="end">If buyers pay $${LARGE} for each $1 of profit in five years. Rare growth can still happen, and common growth can fail. Without banks, insurers and property companies.</p></section>`;
    }

    const delivered = D.cases.map((its) => ({ ...its, grew: its.profit[1] > 0 ? (its.profit[1] / its.profit[0]) ** 0.2 - 1 : null })).map((its) => ({ ...its, met: its.grew !== null && its.grew >= its.asked }));
    const metNames = () => listed(delivered.filter(({ met }) => met).map(({ ticker }) => nameOf(ticker)));
    function three() {
        const bold = D.asked.groups.at(-1), did = Math.round(100 * bold.did / bold.n), most = Math.max(bold.yes.ret, bold.no.ret, bold.spy), line = (name, value, kind) => `<div class="${kind}"><span>${name}</span><b>${signed(value)}</b><i style="width: ${100 * Math.max(value, 0) / most}%"></i></div>`;
        const top = Math.max(...delivered.map((its) => Math.max(its.asked, its.grew ?? 0))), doubled = (what) => SIZES.map(([size, name]) => [name, reached(D.groups[`${what}-5-${size}-`].of, 2 ** 0.2 - 1, D.low)]), sales = doubled("sales"), profit = doubled("profit").map(([, value]) => Math.round(value));
        return `<div class="tri"><section class="card"><h2>When a Price Counted on a Lot</h2><div class="huge">${did} of 100</div><p>delivered the growth. What the shares made a year:</p><div class="ret">${line(`The ${did} that delivered`, bold.yes.ret, "did")}${line("S&amp;P 500", bold.spy, "")}${line(`The ${100 - did} that didn’t`, bold.no.ret, "not")}</div><small>The middle share of each group over five years, with dividends. Prices from 2009 on that counted on 15% or more a year. Nobody knew beforehand which ${did} would. Shares that are gone are missing, so all look better than they were.</small></section>
            <section class="card"><h2>The Ten Boldest Prices</h2><div class="huge">${delivered.filter(({ met }) => met).length} of ${delivered.length}</div><p>grew as fast as its price counted on${metNames() ? `: ${metNames()}` : ""}.</p><div class="ten"><div><span></span><small>Growth a year</small><small>Grew / Needed</small></div>${delivered.map((its) => `<div>${logo(its.ticker)}<u title="${nameOf(its.ticker)}"><s style="width: ${its.asked / top * 100}%"></s><i class="${its.met ? "did" : "not"}" style="width: ${Math.max(0, its.grew ?? 0) / top * 100}%"></i></u><b>${its.grew === null ? "Loss" : percent(its.grew)} / ${percent(its.asked)}</b></div>`).join("")}</div><button class="link" data-tab="history" data-to="bold">See What Their Shares Did</button></section>
            <section class="card"><h2>Can a Giant Double Its Sales?</h2><div class="huge">${few(sales[4][1])} of 100</div><p>did in five years. Of the smallest companies, ${few(sales[0][1])}.</p><div class="siz">${sales.map(([name, value]) => `<div><b>${few(value)}</b><i style="height: ${value / sales[0][1] * 120}px"></i><small>${name}</small></div>`).join("")}</div><p>Doubling <b>profit</b> depends less on size: ${Math.min(...profit)} to ${Math.max(...profit)} of 100 did, small or giant.</p><button class="link" data-tab="history" data-to="speeds">See Every Speed and Size</button></section></div>`;
    }

    const ONCE = "The profit it reported has large one-time items, so this starts from what analysts expect for this fiscal year.";
    const limits = () => `<details class="card how"><summary>How We Count, and What It Can’t Say</summary><ul>
        <li>The growth a price counts on is arithmetic. It moves a lot with the return you want and the P/E at the end, so try others in Companies. The same sums stand on each stock’s page.</li>
        <li>“Large companies” pay $${LARGE} for each $1 of profit: the middle P/E of US companies worth over $10 billion, on ${dayOf(D.day)}.</li>
        <li>A run is one company from one year on, 2009 or later, with results up to 2025. One company has several runs, and they overlap, so they prove less than their number suggests.</li>
        <li>The sums start from profit per share over the last 12 months. Where the reported profit has large one-time items, they start from what analysts expect for this fiscal year, and the page says so.</li>
        <li>For sales, companies are also matched by how fast they had grown. For profit that made no difference, so only size counts.</li>
        <li>Companies that were bought, went bankrupt or left stay in the count, as not having done it.</li>
        <li>Growth from buying other companies counts, and so does inflation. Profit is the whole company’s; if it buys back shares, profit for each share grows faster.</li>
        <li>${LEFT} Foreign companies with other reports are left out too.</li>
        <li>None of this says what one company will do. A new product or a boom can make any company the exception.</li></ul>
        <h3>Where the Idea Comes From</h3><p>${data.credit}</p></details>`;
    const sources = (words = "") => `<p class="end">Source: yearly reports to the SEC, starts from 2009 on, results up to 2025. ${words}Prices of ${dayOf(D.day)}. Not investment advice.</p>`;

    // ---------------------------------------------------------------- Companies
    const FILTERS = { all: ["All", () => true], rare: ["Fewer Than 10 of 100", (company) => company.did < 9.5], common: ["40 or More", (company) => company.did >= 39.5], analysts: ["More Than Analysts Expect", (company) => company.expected !== null && company.growth > company.expected + 0.005], past: ["More Than Its Past", (company) => company.past !== null && company.counted >= 3 && company.growth > company.past + 0.005] };
    const ORDERS = { cap: ["Largest First", (a, b) => b.cap - a.cap], most: ["Counts On Most", (a, b) => b.growth - a.growth], least: ["Counts On Least", (a, b) => a.growth - b.growth] };
    function rows() {
        const its = (S.find.trim() ? found(S.find) : [...C]).filter(FILTERS[S.filter][1]);
        if (S.sort !== "cap" || !S.find.trim()) its.sort(ORDERS[S.sort][1]);
        return its.length ? `<div class="it head"><span></span><span>${its.length.toLocaleString("en-US")} ${its.length === 1 ? "company" : "companies"}</span><span>Counts On</span><span>Of 100</span></div>${its.slice(0, S.shown).map((company) => `<button class="it" data-row="${company.ticker}" ${pressed(company.ticker === S.ticker && !(phone() && !one))}>${logo(company.ticker)}<span><b>${safe(company.name)}</b><small>${company.ticker}${company.byProfit ? "" : ", sales"}</small></span><span>${percent(company.growth)}</span><span>${few(company.did)}</span></button>`).join("")}${its.length > S.shown ? `<button class="bt wide" data-next>Show ${Math.min(STEP, its.length - S.shown)} More of ${(its.length - S.shown).toLocaleString("en-US")}</button>` : ""}`
            : `<p class="empty">Nothing found. ${S.find.trim() ? LEFT : ""}</p>`;
    }

    /** The company's own years, and how far the middle of companies like it came from the same start. */
    function fan(company, growth, wide) {
        const group = D.groups[groupOf(company, S.years)], tall = 262, side = 64, before = company.before.slice(-5), n = before.length, x = (at) => at / (n + S.years) * (wide - side), still = 100 - group.gone, rank = (part) => atRank(group, still * part, D.low), end = (rate) => company.amount * (1 + rate) ** S.years;
        const top = Math.max(end(growth), end(rank(0.1)), company.amount * 1.3, ...before) * 1.08, y = (value) => tall - Math.max(0, value) / top * tall, points = (rate) => Array.from({ length: S.years + 1 }, (_, at) => `${x(n + at).toFixed(1)} ${y(company.amount * (1 + rate) ** at).toFixed(1)}`);
        const band = (up, down, kind) => `<path class="${kind}" d="M${points(up).join("L")}L${points(down).reverse().join("L")}Z"/>`, edge = Math.max(14, y(end(growth)));
        return `<svg viewBox="0 0 ${wide} ${tall + 24}" height="${tall + 24}" role="img" aria-label="${money(company.amount)} now, ${money(end(growth))} in ${S.years} years">${band(rank(0.1), rank(0.9), "wide")}${band(rank(0.25), rank(0.75), "mid")}<path class="floor" d="M0 ${tall}H${wide - side}"/><path class="today" d="M${x(n)} 0V${tall}"/>
            <path class="own" d="M${[...before.map((value, at) => `${x(at)} ${y(value)}`), `${x(n)} ${y(company.amount)}`].join("L")}"/><path class="own ahead" d="M${points(growth).join("L")}"/><circle class="here" cx="${x(n)}" cy="${y(company.amount)}" r="4.5"/>
            <text class="strong" x="${n ? x(n) - 8 : 8}" y="${y(company.amount) - 11}" text-anchor="${n ? "end" : "start"}">${money(company.amount)}</text><text class="strong" x="${wide - side + 6}" y="${edge + 4}">${money(end(growth))}</text><text x="${x(n)}" y="${tall + 19}" text-anchor="${n ? "middle" : "start"}">Now</text><text x="${wide - side}" y="${tall + 19}" text-anchor="end">In ${S.years} years</text></svg>
            <div class="key"><span><i class="ln"></i>${safe(company.name)}</span><span><i class="ln dash"></i>${S.own === null ? "Price counts on" : "Your growth"}</span><span><i class="mid"></i>Middle half</span><span><i class="wide"></i>80 of 100</span></div><small>Smooth lines to where companies like it ended${group.gone >= 0.5 ? `. ${group.gone.toFixed(0)} of 100 stopped reporting and aren’t in the bands` : ""}.</small>`;
    }

    function detail() {
        const company = at.get(S.ticker), pe = finalPe(company), own = S.own !== null, growth = own ? S.own : needed(company, pe, S.years, S.want), group = D.groups[groupOf(company, S.years)], did = reached(group.of, growth, D.low), many = (1 + growth) ** S.years, then = company.price * (1 + S.want - company.dividend) ** S.years;
        const beside = [company.counted && company.past !== null ? [company.past, `its past ${company.counted} years`] : null, company.expected !== null ? [company.expected, "what analysts expect"] : null].filter(Boolean), more = beside.filter(([value]) => growth > value + 0.005).map(([, name]) => name), less = beside.filter(([value]) => growth < value - 0.005).map(([, name]) => name), start = own ? "That is" : "It counts on";
        const verdict = more.length ? `${start} more than ${more.join(" and ")}${less.length ? `, and less than ${less.join(" and ")}` : ""}.` : less.length ? `${start} less than ${less.join(" and ")}.` : "";
        const line = (name, value, under = "") => `<tr><td>${name}${under ? `<small>${under}</small>` : ""}</td><td>${value}</td></tr>`, base = line("Profit per share now", `$${company.base.toFixed(2)}`, company.adjusted ? "What analysts expect for this fiscal year" : company.earns ? "Last 12 months, SEC filings" : `As if it kept ${percent(company.margin)} of its sales`), price = line("Price of a share", `$${company.price.toFixed(2)}`, `Close of ${dayOf(D.day, true)}`);
        const sum = own ? base + line(`After ${S.years} years of ${percent(growth, growth * 100 % 1 ? 1 : 0)}`, `$${(company.base * many).toFixed(2)}`) + line(`Times a P/E of ${pe.toFixed(0)}`, `$${(company.base * many * pe).toFixed(0)}`, "Price it would bring then") + price + line("<b>That is a year</b>", percent((company.base * many * pe / company.price) ** (1 / S.years) - 1 + company.dividend, 1), `With ${percent(company.dividend, 1)} of dividends. A sum, not a forecast`)
            : price + line(`Price in ${S.years} years`, `$${then.toFixed(0)}`, company.dividend < 0.0005 ? `${percent(S.want)} a year, no dividend` : `${percent(S.want)} a year, less ${percent(company.dividend, 1)} paid as dividends`) + line(`Divided by a P/E of ${pe.toFixed(0)}`, `$${(then / pe).toFixed(2)}`, "Profit per share it takes") + base + line("<b>Growth a year</b>", percent(growth, 1));
        const [yes, no] = examples(company), table = (name, its) => `<div><h3>${name}</h3>${its.length ? `<table class="ln">${its.slice(0, 4).map((row) => `<tr><td><span class="c">${logo(row[0])}<span>${nameOf(row[0])}<small>${row[1]} to ${row[3]}, ${money(row[2])} to ${money(row[4])}</small></span></span></td><td>${percent(row[5])}</td></tr>`).join("")}</table>` : "<p>None that still has a stock.</p>"}</div>`;
        const tile = (name, value, under) => `<div><small>${name}</small><b>${value}</b><small>${under}</small></div>`;
        return `<button class="back" data-back>‹ All Companies</button><div class="hd">${logo(company.ticker)}<div><h2>${own ? `${safe(company.name)} Growing ${percent(growth, growth * 100 % 1 ? 1 : 0)} a Year for ${S.years} Years` : headline(company, growth, S.years)}</h2><small><a href="${site}/stock/${encodeURIComponent(company.ticker)}">${company.ticker}</a>, ${safe(company.industry ?? "")}, worth ${company.cap >= 1e6 ? `$${(company.cap / 1e6).toFixed(1)} trillion` : company.cap >= 1e3 ? `$${(company.cap / 1e3).toFixed(company.cap < 1e4 ? 1 : 0)} billion` : `$${company.cap.toFixed(0)} million`}</small></div></div>
            <div class="tiles">${tile(own ? "Your Growth, a Year" : "Counts On, a Year", percent(growth, Math.abs(growth) < 0.0995 ? 1 : 0), `${noun(company)}, ${S.years} years`)}${tile("Did It", `${few(did)} of 100`, `runs at ${group.firms.toLocaleString("en-US")} companies`)}${tile(company.counted ? `Past ${company.counted} Years` : "Its Past", company.counted ? percent(company.past) : "–", company.counted ? "a year" : "not known")}${tile("Analysts Expect", percent(company.expected), company.expected === null ? "not known" : "a year, 2 years")}${tile("P/E Now", company.pe ? company.pe.toFixed(0) : "No profit", company.adjusted ? "on expected profit" : company.usual ? `its usual ${company.usual.toFixed(0)}` : "usual not known")}</div>
            ${verdict ? `<p class="verdict">${verdict}</p>` : ""}
            <div class="ctl"><div><span>Return a Year</span>${choices("want", WANTED.map((value) => [value, percent(value)]), own ? "" : S.want)}</div><div><span>Years</span>${choices("years", YEARS.map((value) => [value, value]), S.years)}</div><div><span>Price per $1 of Profit Then (P/E)</span><div class="seg" role="group"><button data-set="pe" data-value="large" ${pressed(S.pe === "large" || peOf(company, S.pe) === null)}>${LARGE} Large</button>${company.usual ? `<button data-set="pe" data-value="usual" ${pressed(S.pe === "usual")}>${company.usual.toFixed(0)} Usual</button>` : ""}${company.pe ? `<button data-set="pe" data-value="now" ${pressed(S.pe === "now")}>${company.pe.toFixed(0)} Now</button>` : ""}<input class="in" data-type="pe" inputmode="decimal" placeholder="Own" aria-label="Your own P/E, 3 to 200" value="${typeof S.pe === "number" ? S.pe : ""}"></div></div><div><label for="own">Or Your Own Growth, %</label><input class="in" id="own" data-type="own" inputmode="text" placeholder="15" aria-label="Your own growth in percent a year, ${D.low} to 60" value="${own ? +(S.own * 100).toFixed(1) : ""}"></div></div>
            <div class="two"><div class="fan"><h3>${big(noun(company))} So Far, and Where Companies Like It Ended</h3><div></div></div><div><h3>The Sum, Line by Line</h3><table class="ln sum">${sum}</table></div>${S.years === 5 ? table("Largest That Did It", yes.filter((row) => row[5] >= growth)) + table("Largest That Didn’t", no.filter((row) => row[5] < growth)) : ""}</div>
            <p class="end">Counted: ${group.n.toLocaleString("en-US")} runs of ${S.years} years from 2009 on, at ${group.firms.toLocaleString("en-US")} companies ${like(company, group, S.years)}. Companies that were bought or failed count as not having done it. ${company.adjusted ? `${ONCE} ` : ""}History, not a forecast of this company, and not investment advice.</p>`;
    }
    const companies = () => `<div class="work${one ? " one" : ""}"><div class="list"><div class="fil"><input class="in" type="search" data-list placeholder="Company or ticker" aria-label="Company or ticker" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60" value="${safe(S.find)}"><div class="pl" role="group">${Object.entries(FILTERS).map(([key, [name]]) => `<button data-set="filter" data-value="${key}" ${pressed(key === S.filter)}>${name}</button>`).join("")}</div><div class="sr"><span>At a P/E of ${LARGE} in five years</span><select data-pick="sort" aria-label="Order">${Object.entries(ORDERS).map(([key, [name]]) => `<option value="${key}"${key === S.sort ? " selected" : ""}>${name}</option>`).join("")}</select></div></div><div class="rows">${rows()}</div></div><section class="mid" aria-live="polite">${detail()}</section></div>`;

    // ---------------------------------------------------------------- Compare and My Stocks
    function track(company) {
        const place = (value) => (Math.min(Math.max(value, -0.3), 1) + 0.3) / 1.3 * 100;
        return `<div class="trk"><s style="left: ${place(0)}%"></s>${company.expected !== null ? `<u style="left: ${place(company.expected)}%"></u>` : ""}${company.counted && company.past !== null ? `<em style="left: ${place(company.past)}%"></em>` : ""}<i style="left: ${place(company.growth)}%"></i></div>`;
    }
    const KEY = '<div class="key marks"><span><i class="price"></i>Price counts on</span><span><i class="analysts"></i>Analysts expect</span><span><i class="past"></i>Its past</span><span>Thin line: 0%</span></div>';
    const basis = (company) => (company.byProfit ? (company.adjusted ? "profit, as expected this year" : "profit") : company.earns ? "sales, thin profit" : "sales, little profit");
    function table(its) { // on a phone each company stands on its own, as eight columns don't fit
        const atUsual = (company) => (company.usual ? [percent(needed(company, company.usual)), few(didAt(company, company.usual))] : ["–", "–"]), past = (company) => (company.counted ? percent(company.past) : "–"), whole = (value) => (value ? value.toFixed(0) : "–");
        if (phone()) return `${KEY}<div class="cards">${its.map((company) => `<button data-row="${company.ticker}"><header>${logo(company.ticker)}<span><b>${safe(company.name)}</b><small>Growth in ${basis(company)}</small></span><strong>${few(company.did)} <small>of 100</small></strong></header>${track(company)}<dl><div><dt>Counts On</dt><dd>${percent(company.growth)}</dd></div><div><dt>Analysts</dt><dd>${percent(company.expected)}</dd></div><div><dt>Its Past</dt><dd>${past(company)}</dd></div></dl>${company.usual ? `<p>At its usual P/E of ${whole(company.usual)}: ${atUsual(company)[0]}, ${atUsual(company)[1]} of 100</p>` : ""}</button>`).join("")}</div>`;
        return `${KEY}<table class="tb"><thead><tr><th>Company</th><th>Growth a Year, −30% to 100%</th><th>Counts<br>On</th><th>Of 100,<br>Did It</th><th>Analysts<br>Expect</th><th>Its<br>Past</th><th>P/E<br>Now</th><th>Usual<br>P/E</th><th>Counts On<br>at Usual P/E</th><th>Of 100,<br>Did It</th></tr></thead><tbody>${its.map((company) => `<tr><td><button class="c" data-row="${company.ticker}">${logo(company.ticker)}<span>${safe(company.name)}<small>${basis(company)}</small></span></button></td><td>${track(company)}</td><td><b>${percent(company.growth)}</b></td><td><b>${few(company.did)}</b></td><td>${percent(company.expected)}</td><td>${past(company)}</td><td>${whole(company.pe)}</td><td>${whole(company.usual)}</td>${atUsual(company).map((value) => `<td>${value}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
    }
    const byRarity = (its) => its.sort((a, b) => Math.round(a.did) - Math.round(b.did) || b.growth - a.growth);
    function compare() {
        const its = byRarity(S.with.map((ticker) => at.get(ticker))), first = its[0], end = its.at(-1), same = its.length > 1 && Math.round(first.did) === Math.round(end.did);
        return `<div class="in1"><section class="card"><h2>${its.length < 2 ? "Add a Company to Compare" : same ? "These Prices Count on Growth About as Rare" : `${whose(first.name)} Price Counts on the Rarest Growth, ${whose(end.name)} on the Most Common`}</h2><div class="chips">${S.with.map((ticker) => `<button data-drop="${ticker}" aria-label="Remove ${nameOf(ticker)}">${logo(ticker)}${nameOf(ticker)}<span aria-hidden="true">×</span></button>`).join("")}${S.with.length < MOST ? finder("add", "Add a company") : ""}</div>${table(its)}<p class="end">For 10% a year over five years, at a P/E of ${LARGE} then. A price that counts on more isn’t a worse one: the company may deliver. Analysts look two years ahead. Not investment advice.</p></section></div>`;
    }
    function owned() {
        const lots = kept("portfolio")?.lots, list = kept("watchlist");
        return [...new Set([...(Array.isArray(lots) ? lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(list) ? list : [])])].filter((ticker) => typeof ticker === "string");
    }
    function mine() {
        const saved = owned(), example = !saved.length, names = example ? data.example : saved, its = byRarity(names.map((ticker) => at.get(ticker)).filter(Boolean)), left = names.filter((ticker) => !at.has(ticker)), rare = its.filter((company) => company.did < 9.5), over = its.filter((company) => company.expected !== null && company.growth > company.expected + 0.005);
        const add = example ? `<a class="bt dark" href="${site}/portfolio">Add My Stocks</a>` : "", title = its.length ? `${rare.length || "None"} of ${its.length} Count${rare.length === 1 || !rare.length ? "s" : ""} on Growth Seen in Fewer Than 10 of 100 Runs` : "None of Your Stocks Can Be Counted Here";
        return `<div class="in1"><section class="card"><div class="fh"><div>${example ? "<small>Example, not your own stocks</small>" : "<small>From your portfolio and watchlist</small>"}<h2>${title}</h2>${its.length ? `<p class="sub">${over.length ? `${over.length} count${over.length === 1 ? "s" : ""} on more than analysts expect: ${listed(over.slice(0, 6).map((company) => safe(company.name)))}${over.length > 6 ? ` and ${over.length - 6} more` : ""}.` : "None counts on more than analysts expect."}</p>` : ""}</div>${add}</div>${its.length ? table(its) : ""}<p class="end">${left.length ? `Not counted: ${safe(left.join(", "))}. ` : ""}${LEFT}${its.length ? ` For 10% a year over five years, at a P/E of ${LARGE} then. It describes prices and doesn’t tell you what to do.` : ""}</p></section></div>`;
    }

    // ---------------------------------------------------------------- Historical Analysis
    function history_() {
        const speeds = phone() ? [0, 5, 10, 15, 20, 30] : [0, 5, 10, 15, 20, 25, 30, 40, 50], kind = S.what === "sales" ? S.kind : "", groups = D.asked.groups, beat = delivered.filter((its) => its.ret > its.spy).length, cisco = D.cisco, asked = 1.1 * (cisco.pe / LARGE) ** 0.2 - 1;
        const body = SIZES.filter(([size]) => !(kind && size === "x")).map(([size, name]) => {
            const group = D.groups[`${S.what}-${S.span}-${size}-${kind}`];
            return `<tr><th scope="row">${kind && size === "g" ? "Over $10B" : name}</th>${speeds.map((speed) => { if (!group) return "<td>–</td>"; const value = reached(group.of, speed / 100, D.low); return `<td style="--k: ${Math.round(Math.min(value / 60, 1) ** 0.7 * 62)}%">${few(value)}</td>`; }).join("")}<td class="wide-only">${group ? `${group.n.toLocaleString("en-US")} runs, ${group.firms.toLocaleString("en-US")} companies` : "Too few"}</td></tr>`;
        }).join("");
        const ranges = ["Under 5%", "5% to 15%", "15% or more"], whole = groups.every((its) => its.ret !== undefined);
        return `<div class="in1"><section class="card" id="speeds"><h2>Of 100 Runs, How Many Grew That Fast?</h2><div class="sets">${choices("what", [["sales", "Sales"], ["profit", "Profit"]], S.what)}${choices("span", YEARS.map((value) => [value, `${value} Years`]), S.span)}${S.what === "sales" ? `<select class="in" data-pick="kind" aria-label="Growth a year over the three years before">${KINDS.map(([key, name]) => `<option value="${key}"${key === S.kind ? " selected" : ""}>${name}</option>`).join("")}</select>` : ""}</div>
            <table class="heat"><thead><tr><th>Sales at the Start</th>${speeds.map((speed) => `<th>${speed ? `${speed}%+` : "Grew"}</th>`).join("")}<th class="wide-only"></th></tr></thead><tbody>${body}</tbody></table><p class="end">A run is one company from one year on. Growth of ${S.what} a year over ${S.span} years. Yearly reports of US companies to the SEC, starts from 2009, results up to 2025, size in dollars of 2025. ${S.what === "profit" ? "Only companies that kept 5% of sales or more as profit. " : ""}Companies that stopped reporting count as not having done it. Years with one long boom and few recessions.</p></section>
            <section class="card" id="bold"><h2>The Ten Boldest Prices, Fiscal Years 2009 to 2020</h2><p class="sub">${metNames() ? `Only ${metNames()} grew as fast as its price counted on.` : "None grew as fast as its price counted on."} ${beat} of the ${delivered.length} shares beat the S&amp;P 500.</p>
            <table class="tb fit"><thead><tr><th>Company, Start</th><th class="wide-only">P/E Then</th><th>Counted<br>On</th><th>Profit<br>Grew</th><th>Share<br>a Year</th><th>S&amp;P<br>500</th></tr></thead><tbody>${delivered.map((its) => `<tr><td><span class="c">${logo(its.ticker)}<span>${nameOf(its.ticker)}<small>${MONTHS[its.day.slice(5, 7) - 1].slice(0, 3)} ${its.day.slice(0, 4)}</small></span></span></td><td class="wide-only">${its.pe.toFixed(0)}</td><td>${percent(its.asked)}</td><td><b class="${its.met ? "up" : ""}">${its.grew === null ? "Loss" : percent(its.grew)}</b></td><td><b class="${its.ret < 0 ? "down" : its.ret > its.spy ? "up" : ""}">${signed(its.ret)}</b></td><td>${signed(its.spy)}</td></tr>`).join("")}</tbody></table><p class="end">By a rule, not picked: among the 50 most valuable companies of each year, the ten whose price counted on the most, each once. Left out: profit that had just fallen, and shares that are gone. Green share: beat the S&amp;P 500.</p></section>
            <section class="card"><h2>Did Prices That Counted on Less Do Better?</h2><p class="sub">${whole ? `No. The middle share made ${percent(groups[0].ret)} a year where the price counted on least, and ${listed(groups.slice(1).map((its) => percent(its.ret)))} elsewhere. The S&amp;P 500 made ${percent(groups[0].spy)}. ` : ""}Whether the growth came mattered far more.</p>
            <table class="tb fit"><thead><tr><th>Price<br>Counted On</th><th>Delivered,<br>of 100</th>${whole ? "<th>All<br>Shares</th>" : ""}<th>It<br>Did</th><th>It<br>Didn’t</th><th class="wide-only">S&amp;P 500</th><th class="wide-only">Runs</th></tr></thead><tbody>${groups.map((its, n) => `<tr><td>${ranges[n]}</td><td><b>${Math.round(100 * its.did / its.n)}</b></td>${whole ? `<td><b>${signed(its.ret)}</b></td>` : ""}<td>${signed(its.yes.ret)}</td><td>${signed(its.no.ret)}</td><td class="wide-only">${signed(its.spy)}</td><td class="wide-only">${its.n.toLocaleString("en-US")}, ${its.firms} companies</td></tr>`).join("")}</tbody></table><p class="end">The middle share a year over five years, with dividends, since 2009. Shares that are gone are missing, so all look better than they were.</p></section>
            <section class="card"><h2>Cisco, 2000: The Profit Doubled, the Share Lost ${percent(cisco.lost)}</h2><div class="tiles four"><div><small>P/E in October 2000</small><b>${cisco.pe.toFixed(0)}</b><small>$${cisco.price.toFixed(0)} a share</small></div><div><small>Price Counted On</small><b>${percent(asked)}</b><small>a year</small></div><div><small>Profit Grew</small><b>${percent(cisco.got)}</b><small>a year, ${money(cisco.profit[0] / 1e6)} to ${money(cisco.profit[1] / 1e6)}</small></div><div><small>Share, 5 Years</small><b class="down">${percent(cisco.ret)}</b><small>a year; S&amp;P 500 ${percent(cisco.spy)}</small></div></div><p class="end">Profit from Cisco’s <a href="${CISCO[0]}" target="_blank" rel="noopener">report for fiscal 2000</a> and <a href="${CISCO[1]}" target="_blank" rel="noopener">for 2005</a>. Counted on for 10% a year at a P/E of ${LARGE} at the end.</p></section>${limits()}${sources()}</div>`;
    }

    // ---------------------------------------------------------------- drawing and presses
    const draw = (to = 0) => {
        for (const button of all(".top [data-tab]")) button.toggleAttribute("aria-current", button.dataset.tab === S.tab);
        $("#w").innerHTML = S.tab === "big" ? `<div class="in1">${opening()}${fifty()}${three()}${limits()}${sources()}</div>` : S.tab === "companies" ? companies() : S.tab === "compare" ? compare() : S.tab === "mine" ? mine() : history_();
        pictures();
        if (to !== null) scrollTo(0, to);
    };
    const pictures = () => {
        const box = $(".swarm"), curve = $(".fan > div"), company = at.get(S.ticker);
        if (box) swarm(box, company, needed(company, finalPe(company)));
        if (curve?.clientWidth) curve.innerHTML = fan(company, S.own ?? needed(company, finalPe(company), S.years, S.want), Math.min(curve.clientWidth, 640));
    };
    const redraw = () => { // one company, without moving the list beside it
        if (S.tab !== "companies") return draw(null);
        const middle = $(".mid"), place = middle.scrollTop;
        middle.innerHTML = detail();
        middle.scrollTop = place;
        pictures();
    };
    const list = () => { $(".rows").innerHTML = rows(); };
    const open = (ticker, up) => { go(() => choose(ticker)); draw(up ? 0 : null); };

    function take(key, ticker) { // from a search field
        if (key === "open") return open(ticker);
        if (!S.with.includes(ticker)) S.with.push(ticker);
        go();
        draw(null);
    }
    on(root, "click", ({ target }) => {
        const button = target.closest("button"), its = button?.dataset;
        if (!target.closest(".finder")) for (const box of all(".sug")) box.hidden = true;
        if (!button) return;
        if (its.take) take(its.key, its.take);
        else if (its.tab) { go(() => { S.tab = its.tab; one = false; }); draw(); if (its.to) $(`#${its.to}`).scrollIntoView(); }
        else if (its.open) open(its.open, "up" in its);
        else if (its.row) {
            const inside = S.tab === "companies" && !phone();
            go(() => { S.tab = "companies"; one = true; choose(its.row); });
            if (inside) { for (const row of all(".rows [data-row]")) row.setAttribute("aria-pressed", row === button); $(".mid").innerHTML = detail(); $(".mid").scrollTop = 0; pictures(); } else draw();
        } else if (its.set) {
            const { set, value } = its;
            if (set === "filter") { S.filter = value; S.shown = STEP; for (const other of all("[data-set=filter]")) other.setAttribute("aria-pressed", other === button); return list(); }
            if (set === "what" || set === "span") { S[set] = set === "span" ? Number(value) : value; return draw(null); }
            if (set === "want") S.own = null;
            S[set] = set === "pe" ? value : Number(value);
            go();
            redraw();
            $(`[data-set="${set}"][data-value="${value}"]`)?.focus({ preventScroll: true });
        } else if ("next" in its) { S.shown += STEP; list(); }
        else if (its.drop) { S.with = S.with.filter((ticker) => ticker !== its.drop); if (!S.with.length) S.with = [last()]; go(); draw(null); }
        else if ("back" in its) { go(() => { one = false; }); draw(); }
    });
    let typing;
    const typed = (field) => {
        clearTimeout(typing);
        if (!field.isConnected || field.value === field.dataset.done) return;
        const { type } = field.dataset, text = field.value.replace("%", "").replace("−", "-"), focused = root.activeElement === field;
        if (type === "pe") S.pe = number(text, 3, 200) ?? USUAL.pe;
        else { const growth = number(text, D.low, 60); S.own = growth === null ? null : growth / 100; }
        go();
        redraw();
        const next = $(`[data-type="${type}"]`);
        next.replaceWith(field); // the same field stays, so that typing goes on
        field.dataset.done = field.value;
        if (focused) { field.focus({ preventScroll: true }); field.setSelectionRange(field.value.length, field.value.length); }
    };
    on(root, "input", ({ target }) => {
        if ("list" in target.dataset) { S.find = target.value; S.shown = STEP; list(); }
        if (target.dataset.type) { clearTimeout(typing); typing = setTimeout(() => typed(target), 600); } // a phone's number keys have no Enter
        if (!target.dataset.find) return;
        const box = target.nextElementSibling, key = target.dataset.find, its = found(target.value).slice(0, 7);
        box.hidden = !target.value.trim();
        box.innerHTML = its.length ? its.map((company) => `<button data-key="${key}" data-take="${company.ticker}">${logo(company.ticker)}<span><b>${safe(company.name)}</b><small>${company.ticker}</small></span><small>${few(company.did)} of 100</small></button>`).join("") : `<p>Nothing found. ${LEFT}</p>`;
    });
    on(root, "keydown", (event) => {
        if (event.key === "Escape") for (const box of all(".sug")) box.hidden = true;
        if (event.key !== "Enter") return;
        if (event.target.dataset?.find) { const first = found(event.target.value)[0]; if (first) take(event.target.dataset.find, first.ticker); } else if (event.target.matches?.("input")) event.target.blur();
    });
    on(root, "change", ({ target }) => {
        const { pick, type } = target.dataset;
        if (pick === "sort") { S.sort = target.value; S.shown = STEP; list(); }
        if (pick === "kind") { S.kind = target.value; draw(null); }
        if (type) { clearTimeout(typing); typing = setTimeout(() => typed(target), 300); } // after the press that ended it, which would miss its button otherwise
    });
    on(window, "popstate", ({ state }) => { if (!state?.realistic) return; read(); draw(state?.at ?? 0); });
    let wide = innerWidth, waits;
    on(window, "resize", () => { if (innerWidth === wide) return; clearTimeout(waits); waits = setTimeout(() => { const other = innerWidth < 900 !== wide < 900; wide = innerWidth; other ? draw(null) : pictures(); }, 120); });
    read();
    history.replaceState({ ...history.state, realistic: true }, ""); // the address stays as it came until something is pressed
    draw(null);
}
