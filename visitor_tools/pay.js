// What Bosses Are Paid For as a tool: a picture to begin with, then the list, one company and its proof side by side. boss_years.js
// starts it. The figures come from boss_years_view.py and boss_pay_view.py. What is chosen stays in the browser.
const STYLES = "/* pay.css */"; // put in by boss_years_view.py, with the look of Company Fears below it
const TABS = [["big", "Big Picture"], ["companies", "Companies"], ["goals", "Bonus Goals", "Goals"], ["compare", "Compare"], ["mine", "My Stocks"]];
const FIELDS = ["ticker", "name", "sector", "count", "pay", "became", "rivals", "second", "sales", "firstSales", "profit", "bosses", "boss", "from", "to", "filed", "only"]; // as in summary() of boss_years_view.py
const OLDER = { one: "companies", all: "companies" }; // tabs of the page before January 2027, in links that people kept
const STEP = 40, LARGE = 500, LISTED = 5, LEAST = 5, GAINED = 300, NEAR = 20, HIGH = 100, MOST = 100, BESIDE = 8; // LEAST: millions. Below this the boss is paid by another company, or lives from shares held before
const KNOWN = ["WMT", "NKE", "SBUX", "INTC"], EXAMPLE = ["NKE", "SBUX", "INTC", "WMT", "KO", "CAT", "NVDA"], TOGETHER = ["PFE", "LLY", "MRK", "JNJ", "ABBV"], FIRST = "PFE", ONE_GOAL = "AAPL";
const NAMED = ["NKE", "NVDA", "INTC", "AAPL", "CHTR", "GE", "MSFT", "GOOGL", "META", "DELL", "SMCI", "WMT", "KO", "DIS", "PYPL", "W", "WDAY", "ADBE", "CVX", "TGT", "F", "NFLX", "COST", "MCD", "JPM", "MU", "SBUX", "ORLY", "T", "BA", "CMCSA", "UPS"]; // logos on the map, as far as there is room
const FILTERS = [["all", "All", () => true], ["lost", "Shareholders Lost", (one) => one.became !== null && one.became < 100], ["behind", "Behind Rivals", (one) => one.less], ["high", `Pay Over $${HIGH}M`, (one) => one.count === 5 && one.pay > HIGH], ["grew", "Lost, but Pay Grew", (one) => one.became !== null && one.became < 100 && one.second !== null && one.second > one.pay]];
const SORTS = [["sales", "Most Sales", (one) => -(one.sales ?? 0)], ["pay", "Most Pay", (one) => -one.pay], ["low", "Least Pay", (one) => one.pay], ["behind", "Furthest Behind Rivals", (one) => one.gap ?? Infinity], ["ahead", "Furthest Ahead", (one) => -(one.gap ?? -Infinity)], ["worst", "Largest Loss", (one) => one.became ?? Infinity], ["best", "Largest Gain", (one) => -(one.became ?? -Infinity)]];
const GOALS = [["all", "All"], ["lower", "Goal Below Last Year"], ["nothing", "Shares Paid 0%"], ["cut", "Bonus Cut"], ["none", "No Goals"]];
const TODAY = Math.floor(Date.now() / 864e5); // the first picture takes turns: another pair and another goal each day, all from the newest letters
const COUNT = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];

// ---------------------------------------------------------------- rules, which the tests read too
const tone = (one) => (one.became === null ? "" : one.became < 100 ? "dn" : one.gap === null ? "no" : one.less ? "am" : "up"); // gained more than the rivals, gained less, gained without rivals to compare with, or lost
// "$16.4 billion" as [16.4, "$ billion"], and nothing for what has no single number
const figure = (text) => { const found = /^(?:About |At most )?(\$?)([\d,]+(?:\.\d+)?)(%| (?:billion|million|times|a share))?$/.exec(text ?? ""); return found && [+found[2].replaceAll(",", ""), `${found[1]}${found[3] ?? ""}`]; };
const three = (goal) => { const its = [goal.last, goal.target, goal.result].map(figure); return its.every(Boolean) && new Set(its.map(([, unit]) => unit)).size === 1 ? its.map(([value]) => value) : null; };
const small = (text) => text.replace(/ billion/g, "B").replace(/ million/g, "M");
const goalOf = ([name, weight, target, result, last, paid, bar, quote]) => ({ name, weight, target, result, last, paid, bar, quote });
const lowered = (read) => read.goals.filter((goal) => goal.bar === "Lower");
const sum = (values) => values.reduce((total, value) => total + value, 0);
const times = (percent) => (percent >= 100 && percent % 10 === 0 && percent !== 100 ? (percent === 200 ? "twice" : `${percent / 100} times`) : "");
const gotOf = (bonus) => (bonus === null ? "" : times(bonus) ? `The boss got ${times(bonus)} the planned bonus.` : `The boss got ${+bonus.toFixed(1)}% of the planned bonus.`);
// What happened, in one sentence for a list
const inShort = (one) => (one.became === null ? "No five-year figure." : one.rivals === null ? (one.became < 100 ? "Shareholders lost." : "Shareholders gained.") : one.gap === 0 ? "Shareholders did as well as at rivals." : one.became < 100 ? (one.rivals < 100 ? (one.gap < 0 ? "Shareholders lost, rivals lost less." : "Shareholders lost, rivals lost more.") : "Shareholders lost, rivals gained.") : one.gap < 0 ? "Shareholders gained, rivals gained more." : one.rivals < 100 ? "Shareholders gained, rivals lost." : "Shareholders gained more than at rivals.");

export default function ({ data, parentElement, tools }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "paytool";
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><h1>What Bosses Are Paid For</h1><span class="free">BullArrow Pro · Free for Now</span><nav aria-label="Parts of What Bosses Are Paid For">${TABS.map(([key, name, short]) => `<button data-tab="${key}">${short ? `<span class="lo">${name}</span><span class="sh">${short}</span>` : name}</button>`).join("")}</nav><span class="until"></span></header><div class="back" hidden></div><main id="w"><p class="empty">Loading the companies …</p></main></div>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.paytool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.paytool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.paytool) :is(.tl-head, .tool-title, .st-key-by_big, .st-key-by_goals) {display: none;} .block-container:has(.paytool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => tool(data, host, root, tools).catch((error) => {
        console.error(error);
        root.querySelector("#w").innerHTML = '<p class="empty">The companies didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#w button").onclick = begin;
    });
    begin();
}

async function tool(data, host, root, tools) {
    const { safe, money, dollars, mine: owned, yearOf, letterOf, middle, drawer, MONTHS } = tools;
    const $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)];
    const site = data.file.split("/bosspay/")[0], phone = () => innerWidth < 900, number = (value) => value.toLocaleString("en-US");
    const files = {}, load = (name) => (files[name] ??= fetch(`${data.file}/${name}`).then((answer) => (answer.ok ? answer.json() : Promise.reject(new Error(`${name}: ${answer.status}`)))).catch((error) => { delete files[name]; throw error; }));
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const stored = (name) => { try { const its = JSON.parse(localStorage.getItem(`offherd:${name}`)); return Array.isArray(its) ? its : []; } catch { return []; } };
    const store = (name, value) => { try { localStorage.setItem(`offherd:${name}`, JSON.stringify(value)); } catch { /* a browser that saves nothing */ } };
    const date = (text) => `${MONTHS[text.slice(5, 7) - 1].slice(0, 3)} ${+text.slice(8)}, ${text.slice(0, 4)}`;

    // ---------------------------------------------------------------- what every part reads
    const [rows, written] = await Promise.all([load("list.json"), load("read.json")]), READ = JSON.parse(JSON.stringify(written).replace(/(\p{L})'(?=\p{L}|\s)/gu, "$1’"));
    const C = rows.map((row) => { const one = Object.fromEntries(FIELDS.map((field, at) => [field, row[at]])); one.gap = one.became === null || one.rivals === null ? null : Math.round(one.became) - Math.round(one.rivals); one.less = one.gap !== null && one.became < one.rivals; return one; }); // less: than the rivals, also by less than a dollar
    const at = new Map(C.map((one) => [one.ticker, one])), of = (ticker) => at.get(ticker), read = new Map(Object.entries(READ.companies).map(([ticker, one]) => [ticker, { ...one, goals: one.goals.map(goalOf), held: one.held.map(goalOf) }]));
    for (const one of C) if (one.boss && read.has(one.ticker)) one.boss = read.get(one.ticker).boss; // as people write it
    const five = C.filter((one) => one.became !== null), lost = five.filter((one) => one.became < 100), against = five.filter((one) => one.rivals !== null), behind = against.filter((one) => one.less), large = five.slice(0, LARGE);
    const known = [...read].filter(([, one]) => one.goals.some((goal) => goal.bar)), low = known.filter(([, one]) => lowered(one).length), planned = [...read.values()].filter((one) => one.bonus !== null), whole = planned.filter((one) => one.bonus >= 100);
    const sectors = [...new Set(C.map((one) => one.sector).filter(Boolean))].sort(), newest = C.reduce((last, one) => (one.filed > last ? one.filed : last), "");
    $(".until").textContent = `Company letters to ${MONTHS[newest.slice(5, 7) - 1].slice(0, 3)} ${newest.slice(0, 4)}`;

    // ---------------------------------------------------------------- small pieces
    const logo = (ticker) => `<i class="lg" data-letter="${safe(ticker[0])}"><img src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt="" loading="lazy"></i>`;
    on(root, "error", ({ target }) => target.tagName === "IMG" && target.parentElement?.dataset.letter && target.replaceWith(target.parentElement.dataset.letter), true);
    const name = (ticker) => of(ticker)?.name ?? ticker, who = (ticker, under = ticker) => `<span class="who">${logo(ticker)}<span><b>${safe(name(ticker))}</b><small>${under}</small></span></span>`;
    const tag = (one) => (one.became === null ? '<span class="mu">–</span>' : `<span class="tag ${tone(one)}">${dollars(one.became)}</span>`), atRivals = (one) => (one.rivals === null ? '<span class="mu">–</span>' : dollars(one.rivals));
    const payOf = (one) => `${money(one.pay)}${one.only ? '<small class="mu"> if all goals are met</small>' : ""}`;
    const KEY = '<div class="ky"><span><i class="up"></i>Ahead of rivals</span><span><i class="am"></i>Gained, but less than rivals</span><span><i class="dn"></i>Lost money</span></div>';
    const ask = (key, words, value = "") => `<input class="in" type="search" data-ask="${key}" placeholder="${words}" aria-label="${words}" value="${safe(value)}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60">`;
    const finder = (key, words) => `<div class="add">${ask(key, words)}<div class="sug" hidden></div></div>`;
    const pills = (key, options, chosen) => `<div class="pl" role="group">${options.map(([value, words, many]) => `<button data-pill="${key}" data-value="${value}" aria-pressed="${value === chosen}">${words} <small>${number(many)}</small></button>`).join("")}</div>`;
    const choice = (key, label, options, chosen) => `<label class="se${chosen ? " on" : ""}"><span>${safe(options.find(([value]) => value === chosen)?.[1] ?? label)}</span><select data-set="${key}" aria-label="${label}">${options.map(([value, words]) => `<option value="${safe(value)}"${value === chosen ? " selected" : ""}>${safe(words)}</option>`).join("")}</select></label>`;
    const more = (shown, total) => (shown < total ? `<button class="bt wide" data-next>Show ${Math.min(STEP, total - shown)} More of ${number(total - shown)}</button>` : "");
    const steps = (goal, year, high = 92) => { const its = three(goal), most = Math.max(...its), last = Number.parseInt(year, 10) - 1; return `<div class="stp">${[[last, goal.last, ""], [`Goal ${last + 1}`, goal.target, "gw"], [`Result ${last + 1}`, goal.result, "k"]].map(([words, text, kind], place) => `<span><b>${safe(small(text))}</b><i class="${kind}" style="height:${Math.max(2, high * its[place] / most).toFixed(0)}px"></i><small>${words}</small></span>`).join("")}</div>`; };
    const spelled = (one) => COUNT[one.count], led = (one) => (one.boss ? safe(one.boss) : one.bosses > 1 ? `${one.bosses} bosses` : "");
    const LIMITS = '<div class="lim"><h2>What This Doesn’t Show</h2><p><b>Promised isn’t paid.</b> Most of it is shares, which can rise, fall or never come. <b>Side by side isn’t cause.</b> Good or bad luck, and the market, move shares too. <b>Some are missing:</b> companies that failed or were bought, and letters without five clean years.</p></div>';
    const WORDS = '<p><b>Promised:</b> what the company’s letter says the boss’s pay was worth when it was set. Most of it is shares, so the real money can be more or less.</p><p><b>Rivals:</b> the companies that it compares itself with in its letter. Often an index of its industry.</p>';
    const PLAN = '<p><b>Planned bonus:</b> what the boss gets for just reaching every goal. 100% is the full plan, 200% is double.</p>';

    // ---------------------------------------------------------------- what the visitor chose, and where the page is
    let followed = stored("bosses-list"), beside = stored("bosses-compare");
    const ours = () => [...new Set([...owned(), ...followed])].filter((ticker) => at.has(ticker));
    const F = { companies: { ask: "", kind: "all", sector: "", sort: "sales", shown: STEP }, goals: { ask: "", kind: "lower", sort: "", whole: false }, pair: TODAY % READ.pairs.length };
    function place() {
        const asked = new URLSearchParams(location.search), company = (asked.get("company") ?? "").slice(0, 12).toUpperCase(), view = asked.get("view");
        return { company, tab: company ? "companies" : TABS.some(([key]) => key === view) ? view : OLDER[view] ?? "big", with: (asked.get("with") ?? "").toUpperCase().split(",").filter((ticker) => at.has(ticker)) };
    }
    const link = (wanted) => `?${new URLSearchParams(wanted)}`, // "?" alone is Big Picture
        goes = (wanted) => `data-go="${safe(link(wanted))}"`, company = (ticker) => goes({ company: ticker });
    let S = place(), turn = 0;
    const here = location.pathname, box = $("#w");
    function go(address, stay) {
        if ((address === "?" ? "" : address) !== location.search) {
            history.replaceState({ ...history.state, pay: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", here + (address === "?" ? "" : address));
        }
        S = place();
        draw();
        if (phone() && !stay) scrollTo(0, 0);
    }
    on(window, "popstate", (event) => {
        if (!event.state?.pay || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        S = place();
        Promise.resolve(draw()).then(() => phone() && scrollTo(0, event.state.at ?? 0));
    }, true);

    // ---------------------------------------------------------------- drawing
    function put(where, html) { // only what changed, so that a list keeps its place and a field its text
        if (where.was === html) return;
        const held = root.activeElement, focus = held && where.contains(held) ? held.dataset.ask : null, caret = focus ? held.selectionStart : 0;
        where.was = html;
        where.innerHTML = html;
        if (focus) { const field = $(`[data-ask="${focus}"]`, where); field?.focus(); field?.setSelectionRange(caret, caret); }
    }
    function wide(html, kind) {
        let page = $(".page", box);
        if (page?.dataset.kind !== kind) { box.innerHTML = `<div class="page" data-kind="${kind}"></div>`; page = $(".page", box); }
        put(page, `<div class="in1">${html}</div>`);
    }
    async function draw() {
        const mine = ++turn;
        for (const button of all(".top [data-tab]")) button.toggleAttribute("aria-current", button.dataset.tab === S.tab);
        const up = $(".back");
        up.hidden = !S.company;
        host.classList.toggle("deep", Boolean(S.company));
        put(up, `<button ${goes({ view: "companies" })}>← Companies</button>`);
        try { await { big, companies, goals, compare, mine: stocks }[S.tab](() => mine === turn); } catch (error) {
            console.error(error);
            if (mine === turn) box.innerHTML = '<p class="empty">This part didn’t load. Check your connection. <button class="link" data-again>Try Again</button></p>';
        }
    }

    // ---------------------------------------------------------------- Big Picture
    function duel() {
        const [loser, winner, words] = READ.pairs[F.pair], pair = [of(loser), of(winner)], most = pair[1].became, pays = Math.max(...pair.map((one) => one.pay)), both = pair.every((one) => one.boss), floor = Math.floor(Math.min(...pair.map((one) => one.pay)) / 5) * 5;
        const row = (one) => `<div class="dw"><button ${company(one.ticker)} class="dwb">${logo(one.ticker)}<span><b>${safe(one.name)}</b><small>${one.boss ? `${safe(one.boss)}<span class="lo">, the whole time</span>` : `${one.bosses} bosses`}</small></span></button></div>
            <div class="due"><b class="big1">${money(one.pay)}</b><small class="sh">promised in 5 years</small><div class="track"><i style="width:${(one.pay / pays * 100).toFixed(1)}%"></i></div></div>
            <div class="got ${one.became < 100 ? "lost" : ""}"><div class="say1 sh">Your $100 became</div><div class="num1"><b class="big2">${dollars(one.became)}</b><span>${one.became < 100 ? `lost $${100 - Math.round(one.became)}` : `${one.became >= 1000 ? Math.floor(one.became / 100) : (Math.round(one.became / 10) / 10)} times the money`}</span></div><div class="track"><i style="width:${(one.became / most * 100).toFixed(1)}%"></i><em style="left:${(10000 / most).toFixed(1)}%"></em></div></div>`;
        return `<h1 class="h1" style="padding:0">${both ? "Two Bosses, Almost the Same Pay." : "Two Companies, Almost the Same Pay for Their Bosses."} Look What Shareholders Got.</h1>
            <p class="lead">${safe(words)} Over five years, each promised ${both ? "its boss" : "its bosses"} more than $${floor} million. Say you had put $100 into the shares of each at the start.</p>
            <div class="duel"><div class="dh">Five Years</div><div class="dh">Promised to the Boss${both ? "" : "es"}</div><div class="dh">Your $100 Became <small>(dashed line: the $100 you put in)</small></div>${pair.map(row).join("")}</div>
            <p class="nt sh">Dashed line: the $100 you put in. Promised: mostly shares, which can rise or fall.</p>`;
    }
    const table = (list, most) => `<table><thead><tr><th>Company</th><th>Promised in 5 Years</th><th>$100 Became</th></tr></thead><tbody>${list.map((one) => `<tr ${company(one.ticker)}><td>${who(one.ticker)}</td><td><span class="pbx"><i style="width:${Math.max(2, one.pay / most * 100).toFixed(1)}%"></i></span><span class="pv">${money(one.pay)}</span></td><td>${tag(one)}</td></tr>`).join("")}</tbody></table>`;
    const hundred = (share) => `<div class="dg" aria-hidden="true">${Array.from({ length: 100 }, (_, place) => `<i${place < share ? ' class="x1"' : ""}></i>`).join("")}</div>`;
    function map() {
        const W = 780, H = 520, [X0, X1, Y0, Y1] = [10, 600, 15, 1800].map(Math.log), within = (value, from, to) => Math.log(Math.min(Math.max(value, from), to));
        const x = (pay) => 46 + (within(pay, 10, 600) - X0) / (X1 - X0) * (W - 62), y = (became) => 10 + (Y1 - within(became, 15, 1800)) / (Y1 - Y0) * (H - 44), line = y(100), there = large.filter((one) => one.pay >= 10 && one.pay <= 600 && !one.only);
        const pair = READ.pairs[F.pair].slice(0, 2), put_ = [], shown = new Set();
        let logos = "";
        for (const ticker of [...pair, ...NAMED]) {
            const one = of(ticker);
            if (!one || !there.includes(one) || shown.has(ticker)) continue;
            const [a, b, half] = [x(one.pay), y(one.became), pair.includes(ticker) ? 19 : 14];
            if (put_.some(([p, q]) => Math.abs(a - p) < 27 && Math.abs(b - q) < 27)) continue;
            put_.push([a, b]);
            shown.add(ticker);
            logos = `<g ${company(ticker)}><title>${safe(one.name)}: ${money(one.pay)} promised, $100 became ${dollars(one.became)}</title><rect x="${(a - half - 1).toFixed(1)}" y="${(b - half - 1).toFixed(1)}" width="${2 * half + 2}" height="${2 * half + 2}" rx="7"${half > 14 ? ' style="stroke:#111;stroke-width:2"' : ""}/><image href="${site}/logos/${encodeURIComponent(ticker)}.webp" x="${(a - half + 1).toFixed(1)}" y="${(b - half + 1).toFixed(1)}" width="${2 * half - 2}" height="${2 * half - 2}"/></g>${logos}`;
        }
        return `<div class="map"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="The ${LARGE} companies with the most sales by what they promised their boss and what $100 in their shares became"><rect class="gz" x="46" y="10" width="${W - 62}" height="${line - 10}"/><rect class="rz" x="46" y="${line}" width="${W - 62}" height="${H - 34 - line}"/>
            ${[25, 50, 200, 400, 800, 1600].map((value) => `<text x="40" y="${y(value) + 4}" text-anchor="end">${dollars(value)}</text>`).join("")}${[10, 25, 50, 100, 200, 400].map((value) => `<text x="${x(value)}" y="${H - 12}" text-anchor="middle">$${value}M</text>`).join("")}
            <line class="hundred" x1="46" x2="${W - 16}" y1="${line}" y2="${line}"/><text class="k" x="40" y="${line + 4}" text-anchor="end">$100</text>${there.filter((one) => !shown.has(one.ticker)).map((one) => `<circle ${company(one.ticker)} cx="${x(one.pay).toFixed(1)}" cy="${y(one.became).toFixed(1)}" r="3.6"><title>${safe(one.name)}: ${money(one.pay)} promised, $100 became ${dollars(one.became)}</title></circle>`).join("")}${logos}
            ${[["Less Pay, Shareholders Gained", 56, 30, "start"], ["More Pay, Shareholders Gained", W - 26, 30, "end"], ["Less Pay, Shareholders Lost", 56, H - 46, "start"], ["More Pay, Shareholders Lost", W - 26, H - 46, "end"]].map(([words, a, b, side]) => `<text class="k" x="${a}" y="${b}" text-anchor="${side}">${words}</text>`).join("")}</svg></div>`;
    }
    function big() {
        const own = ours().slice(0, 4), test = READ.test, tested = sum(test.map(([many]) => many)), apart = Math.max(...test.map(([, value]) => Math.abs(value - 100)));
        const worst = large.filter((one) => one.became < 100).sort((one, other) => other.pay - one.pay).slice(0, LISTED), best = large.filter((one) => one.became >= GAINED && one.pay >= LEAST).sort((one, other) => one.pay - other.pay).slice(0, LISTED), most = worst[0].pay;
        const goal = low.filter(([, one]) => one.bonus !== null).map(([ticker, one]) => [ticker, one, lowered(one).filter(three).sort((a, b) => (b.name === "Profit") - (a.name === "Profit"))[0]]).filter(([, , one]) => one).find((_, place, every) => place === TODAY % every.length);
        const share = [lost.length / five.length, behind.length / against.length].map((value) => Math.round(value * 100));
        const bar = (value) => `<i style="height:${(38 * Math.abs(value - 100) / apart).toFixed(0)}px"></i>`;
        wide(`<div class="open"><section>${duel()}
            <p class="mean"><b>High pay alone tells you little.</b> Across ${number(tested)} companies, bosses paid more for their company’s size did not bring shareholders better results.</p>
            <div class="prs"><button class="bt dark" data-pair="${(F.pair + 1) % READ.pairs.length}">Next Pair →</button>${READ.pairs.map(([one, other], place) => `<button class="pr" data-pair="${place}" aria-pressed="${place === F.pair}" aria-label="${safe(name(one))} and ${safe(name(other))}">${logo(one)}${logo(other)}</button>`).join("")}<button class="bt two1" ${goes({ view: "compare", with: READ.pairs[F.pair].slice(0, 2).join(",") })}>Compare Any Two</button></div>
            <p class="nt">We picked these pairs to show the gap: pay within 10%, one lost, one at least doubled. Dividends are counted. From the letters of ${READ.pairs[F.pair].slice(0, 2).map((ticker) => date(of(ticker).filed)).join(" and ")}. None of this proves that a boss caused the result.</p></section>
            <aside class="side1"><h2>What About Your Company?</h2><p class="nt">${number(C.length)} US companies, each from its own letter to shareholders. ${number(five.length)} of them have all five years.</p>${finder("find", "Find any company")}<div class="four">${(own.length ? own : KNOWN).map((ticker) => `<button ${company(ticker)}>${logo(ticker)}${safe(name(ticker))}</button>`).join("")}</div>
            <div class="wds"><h2>Three Words to Know</h2>${WORDS}${PLAN}</div></aside></div>
            <div class="three"><section><h2>Many Shareholders Did Badly</h2><div class="hun"><div><b>${share[0]} of 100</b><p>companies lost their shareholders money in five years. Their bosses were promised $${(sum(lost.map((one) => one.pay)) / 1000).toFixed(0)} billion.</p>${hundred(share[0])}</div><div><b>${share[1]} of 100</b><p>did worse than the rivals they name themselves.</p>${hundred(share[1])}</div></div><p class="nt" style="margin-top:12px">${number(lost.length)} of ${number(five.length)} and ${number(behind.length)} of ${number(against.length)} companies with five full years. <button class="link" data-filter="lost">See Who Lost</button></p></section>
            ${goal ? `<section><h2>A Goal Can Be Set Below Last Year</h2><p>${safe(name(goal[0]))}’s goal for ${safe(goal[2].name[0].toLowerCase() + goal[2].name.slice(1))} was lower than its result of the year before. ${goal[1].goals.length > 1 ? `It was one of ${COUNT[goal[1].goals.length] ?? goal[1].goals.length} goals. ` : ""}${gotOf(goal[1].bonus)}</p>${steps(goal[2], goal[1].year)}<p class="nt" style="margin-top:8px">There can be good reasons, and most companies name one. ${low.length} of ${known.length} large companies had such a goal. <button class="link" ${goes({ view: "goals" })}>See Them</button></p></section>` : ""}
            <section><h2>Does Higher Pay Bring Better Results?</h2><p>No pattern. We sorted ${number(tested)} companies by the boss’s pay for the company’s size, then looked at the next four years.</p><div class="tst">${test.map(([, value]) => `<div class="u">${value >= 100 ? `<b>$${value.toFixed(0)}</b>${bar(value)}` : ""}</div>`).join("")}${test.map(([, value]) => `<div>${value < 100 ? `${bar(value)}<b>$${value.toFixed(0)}</b>` : ""}</div>`).join("")}${["Lowest", "Low", "Middle", "High", "Highest"].map((words) => `<span>${words}</span>`).join("")}</div><p class="nt" style="margin-top:8px">From lowest to highest pay. The line is $100, the middle company of the same sector. Bars show how far each group’s middle company ended from it. Companies that failed or were bought are missing.</p></section></div>
            <div class="half"><section class="maps"><h2>Find a Company on the Map</h2><p class="nt">Right: more pay promised in five years. Up: shareholders gained more. Above the dashed line they made money, below it they lost. The ${LARGE} with the most sales. Press one to open it.</p>${map()}</section><section><h3>High Pay, Shareholders Lost</h3>${table(worst, most)}<h3>Low Pay, Large Gains</h3>${table(best, most)}<p class="nt">Among the ${LARGE} with the most sales. Pay counts every boss of the five years. A boss who already owns many shares can earn far more from those.</p></section></div>${LIMITS}`, "big");
    }

    // ---------------------------------------------------------------- Companies
    function chosen() {
        const set = F.companies, text = set.ask.trim().toLowerCase(), within = C.filter((one) => (!set.sector || one.sector === set.sector) && (!text || one.ticker.toLowerCase().startsWith(text) || one.name.toLowerCase().includes(text) || one.boss.toLowerCase().includes(text)));
        const key = SORTS.find(([its]) => its === set.sort)[2], kept = within.filter(FILTERS.find(([its]) => its === set.kind)[2]), exact = (one) => one.ticker.toLowerCase() === text;
        return { within, rows: [...kept].sort((one, other) => exact(other) - exact(one) || (key(one) > key(other)) - (key(one) < key(other))) };
    }
    async function companies(still) {
        const set = F.companies, { within, rows: its } = chosen();
        if (!$(".work", box)) box.innerHTML = '<div class="work"><section class="list"><div class="fil"></div><div class="sc"></div></section><section class="mid" aria-live="polite"></section><section class="ev"><div class="side"></div></section></div>';
        const own = $(".work", box), ticker = S.company || (phone() ? "" : its[0]?.ticker ?? "");
        own.dataset.deep = S.company ? 1 : 0;
        put($(".fil", own), `${ask("companies", "Company, ticker or boss", set.ask)}${pills("companies", FILTERS.map(([key, words, test]) => [key, words, within.filter(test).length]), set.kind)}<div class="g3">${choice("sector", "All Sectors", [["", "All Sectors"], ...sectors.map((sector) => [sector, sector])], set.sector)}${choice("sort", "Most Sales", SORTS, set.sort).replace(" on", set.sort === "sales" ? "" : " on")}<button class="se c" data-file="companies">↓ Excel</button></div>`);
        const words = set.kind === "grew" ? "<p>Shareholders lost, yet the SEC’s second count of the pay is above what was promised. That count follows how the shares moved, and includes shares of earlier years.</p>" : "<details><summary>What These Words Mean</summary><p>Promised: what the letter says the pay was worth when it was set. At most companies it is mostly shares. Rivals: the companies it compares itself with. No color: no rivals to compare.</p></details>";
        put($(".sc", own), its.length ? `<div class="cnt">${words}${KEY}</div><table><thead><tr><th>Company</th><th>Promised<br>in 5 Years</th><th>$100<br>Became</th><th>At Its<br>Rivals</th></tr></thead><tbody>${its.slice(0, set.shown).map((one) => `<tr data-row="${safe(one.ticker)}" ${company(one.ticker)}><td>${who(one.ticker, `${safe(one.ticker)}${one.count < 5 ? `, ${one.count} years` : ""}`)}</td><td>${one.only ? `${money(one.pay)}<small>if goals are met</small>` : money(one.pay)}</td><td>${tag(one)}</td><td>${atRivals(one)}</td></tr>`).join("")}</tbody></table>${more(set.shown, its.length)}` : '<p class="empty">No company fits. <button class="link" data-clear>Clear Filters</button></p>');
        for (const row of all("[data-row]", own)) row.classList.toggle("me", row.dataset.row === ticker);
        if (!ticker) return;
        const one = of(ticker);
        if (!one) { put($(".mid", own), `<h2>No Pay Table for ${safe(ticker)}</h2><p class="sm gap">Funds have none, foreign and very young companies often don’t file one, and a few can’t be read by our program.</p>`); put($(".side", own), ""); return; }
        const full = (await load(`${drawer(ticker)}.json`))[ticker];
        if (!still()) return;
        const fresh = own.dataset.open !== ticker;
        own.dataset.open = ticker;
        put($(".mid", own), card(one, full));
        put($(".side", own), proof(one, full));
        if (fresh) { $(".mid", own).scrollTop = 0; $(".ev", own).scrollTop = 0; }
    }
    // What $100 was worth at the end of each year, as the letter gives it. Without that, the three figures alone
    function worth(one, full) {
        if (one.became === null) return "";
        const kind = tone(one), W = phone() ? 358 : 600, H = phone() ? 190 : 200;
        if (!full.line) { const most = Math.max(100, one.became, one.rivals ?? 0), bar = (words, value, its) => `<div class="tr"><span>${words}</span><i class="${its}" style="width:${(value / most * 100).toFixed(1)}%"></i><em>${dollars(value)}</em></div>`; return `<h3 class="gap">What $100 Became <small>Five years, with dividends</small></h3>${bar("Put in", 100, "")}${bar("Shares", one.became, "k")}${one.rivals === null ? "" : bar("Rivals", one.rivals, "")}`; }
        const points = [[100, 100], ...full.line], rivals = points.every(([, value]) => value !== null), all_ = points.flat().filter((value) => value !== null), [least, top] = [Math.min(...all_), Math.max(...all_)], room = Math.max(top - least, 20), low_ = least - room * 0.12, high = top + room * 0.08, right = phone() ? 92 : 118, x = (place) => 18 + place * (W - 18 - right) / 5, y = (value) => 18 + (high - value) / (high - low_) * (H - 46), line = (side) => points.map((point, place) => `${x(place).toFixed(1)},${y(point[side]).toFixed(1)}`).join(" ");
        let [a, b] = [y(one.became), rivals ? y(one.rivals) : 0];
        if (rivals && Math.abs(a - b) < 17) { const mid = (a + b) / 2, up = one.became >= one.rivals ? -1 : 1; [a, b] = [mid + up * 8.5, mid - up * 8.5]; } // so that the two words don't cover each other
        const years = full.years.map((year) => yearOf(year[0]));
        return `<h3 class="gap">What $100 in ${safe(one.name)} Was Worth <small>With dividends, from its own letter</small></h3><svg class="ln" viewBox="0 0 ${W} ${H}" role="img" aria-label="$100 became ${dollars(one.became)}${rivals ? `, at rivals ${dollars(one.rivals)}` : ""}"><line class="hundred" x1="18" x2="${W - right}" y1="${y(100)}" y2="${y(100)}"/>${rivals ? `<polyline class="ri" points="${line(1)}"/>` : ""}<polyline class="us ${kind}" points="${line(0)}"/>
            ${points.map(([value], place) => `<circle class="${kind}" cx="${x(place)}" cy="${y(value)}" r="4"/><text x="${x(place)}" y="${H - 6}" text-anchor="middle">${place ? years[place - 1] : "Start"}</text>${place < 5 ? `<text class="k" x="${x(place)}" y="${y(value) + (value < (points[Math.max(place - 1, 0)][0] + points[place + 1][0]) / 2 || !place && points[1][0] > value ? 19 : -10)}" text-anchor="middle">${dollars(value)}</text>` : ""}`).join("")}
            <text class="k" x="${W - right + 10}" y="${a + 5}" style="fill:var(--c-${{ dn: "tag-down", am: "watch", up: "tag-up", no: "ink" }[kind]})">${dollars(one.became)} ${one.name.length > (phone() ? 8 : 11) ? "here" : safe(one.name)}</text>${rivals ? `<text class="k" x="${W - right + 10}" y="${b + 5}" style="fill:var(--m)">${dollars(one.rivals)} rivals</text>` : ""}</svg>`;
    }
    function yearly(values, labels, write, changed = []) {
        const most = Math.max(...values.map((value) => Math.abs(value ?? 0))) || 1;
        const boss = changed.length ? `<p class="nt"><span class="new">New boss:</span> ${changed.map((place) => labels[place]).join(", ")}. Such a year counts the pay of everyone who led.</p>` : "";
        if (values.some((value) => value < 0)) { // losses hang from the line
            const [over, under] = [Math.max(0, ...values), -Math.min(0, ...values)], tall = (value) => Math.max(2, 50 * Math.abs(value) / (over + under)), room = (size) => (size ? tall(size) + 17 : 0).toFixed(0);
            return `<div class="yb zero">${values.map((value, place) => `<span><u style="height:${room(over)}px">${value >= 0 && value !== null ? `<b>${write(value)}</b><i class="${place === values.length - 1 ? "k" : ""}" style="height:${tall(value).toFixed(0)}px"></i>` : ""}</u><u class="un" style="height:${room(under)}px">${value < 0 ? `<i class="neg" style="height:${tall(value).toFixed(0)}px"></i><b>${write(value)}</b>` : ""}</u><small>${labels[place]}</small></span>`).join("")}</div>${boss}`;
        }
        return `<div class="yb">${values.map((value, place) => `<span><b>${value === null ? "–" : write(value)}</b><i class="${value < 0 ? "neg" : place === values.length - 1 ? "k" : ""}" style="height:${value === null ? 0 : Math.max(2, 46 * Math.abs(value) / most).toFixed(0)}px"></i><small>${labels[place]}</small></span>`).join("")}</div>${boss}`;
    }
    function card(one, full) {
        const years = full.years.map((year) => yearOf(year[0])), column = (place) => full.years.map((year) => year[place] ?? null), its = read.get(one.ticker), last = column(6).at(-1) ?? [], now = its?.boss ?? last.join(" and ");
        const boss = one.boss ? `Boss: ${safe(one.boss)}, all ${spelled(one)} years` : one.bosses > 1 ? `${one.bosses} bosses in ${spelled(one)} years${now ? `, ${last.length > 1 && !its ? "the last" : "last"} ${safe(now)}` : ""}` : safe(now);
        const to = one.bosses > 1 ? "bosses" : "boss", compared = one.rivals === null ? "" : `, at its rivals ${dollars(one.rivals)}`;
        const said = one.only ? `${safe(full.only)} $100 in the shares became ${dollars(one.became)}${compared}.` : `${safe(one.name)} promised its ${to} ${money(one.pay)} in ${spelled(one)} years.${one.became === null ? "" : ` $100 in its shares became ${dollars(one.became)}${compared}.`}`;
        const per = one.profit > 0 && !one.only ? 100 * one.pay / one.profit : null, cost = per === null ? null : per < 0.995 ? `${per < 0.095 ? (100 * per).toFixed(1) : Math.round(100 * per)}¢` : `$${per.toFixed(2)}`;
        const facts = [[`Promised in ${one.count} Years`, money(one.pay), one.only ? "If all goals are met" : "As its letters count it"], ...(one.second === null || one.only ? [] : [["After Shares Moved", money(one.second), "The SEC’s second count"]]), one.became === null ? ["$100 Became", "–", full.since ? `On the market since ${full.since.slice(0, 4)}` : "No figure that fits"] : ["$100 Became", `<span class="${{ dn: "rd", up: "gn", am: "amt", no: "" }[tone(one)]}">${dollars(one.became)}</span>`, one.rivals === null ? "With dividends" : `Rivals ${dollars(one.rivals)}`], cost ? ["Pay per $100 of Profit", cost, "Net profit, all years"] : one.profit !== null && one.profit <= 0 ? ["Net Loss", money(one.profit), "All years together"] : null].filter(Boolean);
        const sales = column(4), profit = column(5), is = (list) => list.some((value) => value !== null), follows = followed.includes(one.ticker), has = owned().includes(one.ticker);
        const near = one.count === 5 && one.sales > 0 && !one.only ? C.filter((other) => other !== one && other.count === 5 && other.sales > 0 && !other.only).sort((a, b) => Math.abs(Math.log(a.sales / one.sales)) - Math.abs(Math.log(b.sales / one.sales))).slice(0, NEAR) : [];
        return `<div class="hd">${logo(one.ticker)}<div><h2>${safe(one.name)}</h2><p>${boss}</p></div><div class="ac">${has ? "" : `<button class="bt" data-follow="${safe(one.ticker)}" aria-pressed="${follows}">${follows ? "★ Following" : "☆ Follow"}</button>`}<button class="bt" data-beside="${safe(one.ticker)}">+ Compare</button><a class="bt" href="${site}/stock/${encodeURIComponent(one.ticker)}">Stock</a></div></div>
            <p class="ans">${said}</p><div class="kp">${facts.map(([words, value, under]) => `<div><small>${words}</small><b>${value}</b><small>${under}</small></div>`).join("")}</div>${one.second === null || one.only ? "" : '<p class="nt">After shares moved: the same pay with its shares counted at their later prices, as the SEC asks. It includes shares of earlier years.</p>'}${worth(one, full)}
            <div class="yr"><div><h3>Boss’s Pay</h3>${yearly(column(1), years, (value) => money(value, 0), full.changed)}</div>${is(sales) ? `<div><h3>Sales</h3>${yearly(sales, years, (value) => money(value, Math.abs(value) < 9995 ? 1 : 0))}</div>` : ""}${is(profit) ? `<div><h3>Net Profit</h3>${yearly(profit, years, (value) => money(value, Math.abs(value) < 9995 ? 1 : 0))}</div>` : ""}</div>${near.length === NEAR ? strip(one, near) : ""}`;
    }
    // The pay beside that of the companies closest in sales. Those beyond the line's end are named
    function strip(one, near) {
        const usual = middle(near.map((other) => other.pay)), pays = [...near.map((other) => other.pay), one.pay].sort((a, b) => a - b), end = Math.max(one.pay, pays[Math.floor(pays.length * 0.9)]) * 1.08, W = phone() ? 358 : 600, x = (value) => 20 + value / end * (W - 50), off = near.filter((other) => other.pay > end);
        return `<h3 class="gap">Pay Beside the ${NEAR} Companies Closest in Sales</h3><svg class="dotline" viewBox="0 0 ${W} 58" role="img" aria-label="${safe(one.name)} ${money(one.pay)}, the middle of the ${NEAR} ${money(usual)}"><line x1="20" x2="${W - 30}" y1="26" y2="26"/>${near.filter((other) => other.pay <= end).map((other) => `<circle cx="${x(other.pay).toFixed(1)}" cy="26" r="6"><title>${safe(other.name)}: ${money(other.pay)}</title></circle>`).join("")}<circle class="me1" cx="${x(one.pay).toFixed(1)}" cy="26" r="8"/><text class="big" x="${Math.min(Math.max(x(one.pay), 8 + 4 * Math.min(one.name.length, 18)), W - 8 - 4 * Math.min(one.name.length, 18)).toFixed(1)}" y="12" text-anchor="middle">${safe(one.name.slice(0, 18))}</text>${[0, 0.5, 1].map((part) => `<text x="${x(end * part / 1.08).toFixed(1)}" y="53" text-anchor="middle">${part ? money(end * part / 1.08, 0) : "$0"}</text>`).join("")}</svg>
            <p class="nt">Each dot is a company. Half of the ${NEAR} promised more than ${money(usual)}, half less.${off.length ? ` Beyond the line: ${off.map((other) => `${safe(other.name)}, ${money(other.pay)}`).join("; ")}.` : ""}</p>`;
    }
    function goalBox(goal, year) {
        const its = three(goal), last = Number.parseInt(year, 10) - 1, most = its && Math.max(...its), texts = [[String(last), goal.last, ""], [`Goal ${last + 1}`, goal.target, "gw"], ["Result", goal.result, "k"]].filter(([, text]) => text), mark = goal.bar === "Lower" ? `<span class="low">${goal.target.startsWith("Above for") ? "Partly " : ""}Below Last Year</span>` : "";
        return `<div class="gl"><div class="hl"><span><b>${safe(goal.name)}</b> <span class="mu">${+(+goal.weight).toFixed(1)}% of the bonus</span></span>${mark}</div>${its ? texts.map(([words, text, kind], place) => `<div class="tr"><span>${words}</span><i class="${kind}" style="width:${(its[place] / most * 100).toFixed(1)}%"></i><em>${safe(small(text))}</em></div>`).join("") : texts.map(([words, text]) => `<div class="sm"><span class="mu">${words}:</span> ${safe(text)}</div>`).join("")}</div>`;
    }
    const counts = (one, full) => `<details><summary>How We Count</summary><p class="sm">Pay is what was promised, with shares at their price on that day. Shares tied to goals can end up worth more, or nothing.${one.second === null ? "" : " The second count follows the SEC’s rule: how the bosses’ shares changed in value later, those of earlier years included."}</p>${full.changed.length ? "<p class=\"sm\">A year with a new boss counts the pay of everyone who led the company in it.</p>" : ""}${one.became !== null && one.rivals === null ? '<p class="sm">The letter starts its $100 in another year or names no rivals, so what $100 became may be worked out from our prices.</p>' : ""}<p class="sm">Sales and net profit are from the company’s reports to the SEC. This shows what happened side by side. It doesn’t prove that the boss caused it.</p></details>`;
    function proof(one, full) {
        const its = read.get(one.ticker), letter = `<div class="bts"><a class="bt k" href="${its?.link ?? letterOf(full)}" target="_blank" rel="noopener">Read the Letter ↗</a>${its?.news ? `<a class="bt" href="${safe(its.news)}" target="_blank" rel="noopener">Later Report ↗</a>` : ""}</div><p class="nt">Letter to shareholders of ${date(full.filed)}, at the SEC. The next one is due around ${next(one)}.</p>`;
        if (!its) return `<h3>What the Bonus Depends On</h3><p class="sm">We have read the bonus goals of ${read.size} companies so far, and ${safe(one.name)} isn’t one of them yet. Its letter names them.</p>${letter}${counts(one, full)}`;
        const under = lowered(its), weight = sum(under.map((goal) => goal.weight)), quote = (under[0] ?? [...its.goals].sort((a, b) => b.weight - a.weight)[0] ?? its.held[0])?.quote;
        const head = under.length ? `${under.length === its.goals.length ? (under.length === 1 ? "The goal was" : `All ${COUNT[under.length] ?? under.length} goals were`) : under.length === 1 ? "One goal was" : `${under.length} of ${its.goals.length} goals were`} set below last year${under.length === its.goals.length ? "" : `, ${+weight.toFixed(1)}% of the bonus`}. ` : its.free ? "The board decides the bonus freely, not by a formula. " : its.goals.length ? "" : `No yearly bonus with goals. ${its.none ? `${safe(its.none)}. ` : ""}`;
        const cut = its.formula !== null && its.bonus !== null && its.bonus < its.formula ? ` It was cut from ${+its.formula.toFixed(1)}%.` : "";
        return `<h3>What the Bonus Depended On</h3><p class="sm">${head}${gotOf(its.bonus)}${cut}${its.bonus === null || its.bonus === 100 ? "" : " 100% is the plan."}</p>${its.goals.map((goal) => goalBox(goal, its.year)).join("")}${its.goals.length && one.ticker ? '<p class="nt">For bonuses, companies count sales and profit their own way, so these can differ from the figures of the company beside them.</p>' : ""}
            ${its.held.length ? `<h3>What the Shares Depend On</h3>${its.held.map((goal) => `<div class="av"><span>${safe(goal.name)}</span><i style="width:${goal.weight}%"></i><b>${+(+goal.weight).toFixed(0)}%</b></div>`).join("")}` : ""}
            ${its.newBoss ? `<p class="sm gap"><b>${safe(its.newBoss)}</b> has been the boss since ${date(its.newSince)}. What stands here is about ${safe(its.boss)}.</p>` : ""}${its.note ? `<h3>Good to Know</h3><p class="sm">${safe(its.note)}</p>` : ""}
            <h3>Proof</h3>${quote ? `<div class="q t"><small>${safe(one.name)}’s Letter <em>${date(its.filed)}</em>${under[0] ? `<br>The words or table row for ${safe(under[0].name[0].toLowerCase() + under[0].name.slice(1))}` : ""}</small><p>“${safe(quote)}”</p></div>` : ""}${letter}${counts(one, full)}`;
    }
    const next = (one) => { const [year, month] = [+one.filed.slice(0, 4) + 1, one.filed.slice(5, 7) - 1]; return `${MONTHS[month]} ${year}`; };

    // ---------------------------------------------------------------- Bonus Goals
    const weightOf = (one) => sum(lowered(one).map((goal) => goal.weight));
    const shares = (one) => (!one.shares ? '<span class="mu">–</span>' : /^[\d.]+$/.test(one.shares) ? `${Math.round(one.shares)}%` : safe(one.shares.replace(/\d+\.\d+/g, (found) => Math.round(found)).replaceAll(" and ", ", ")));
    function readRows() {
        const set = F.goals, text = set.ask.trim().toLowerCase(), its = [...read].filter(([ticker, one]) => (set.kind === "all" || one.is.includes(set.kind)) && at.has(ticker) && (!text || ticker.toLowerCase() === text || name(ticker).toLowerCase().includes(text) || one.boss.toLowerCase().includes(text)));
        const by = set.sort || (set.kind === "lower" ? "part" : "pay"), key = { part: ([, one]) => -weightOf(one), pay: ([, one]) => -(one.total ?? 0), bonus: ([, one]) => -(one.bonus ?? -1), least: ([, one]) => one.bonus ?? Infinity }[by];
        return { by, its: its.sort((one, other) => key(one) - key(other)) };
    }
    const onWhat = (one) => { const its = lowered(one); if (its.length) return `<b>${its.map((goal) => safe(goal.name)).join(", ")}</b><small>${+weightOf(one).toFixed(1)}% of the bonus, ${its.some((goal) => goal.target.startsWith("Above for")) ? "partly " : ""}below last year</small>`; if (one.goals.length) return `${[...one.goals].sort((a, b) => b.weight - a.weight).slice(0, 2).map((goal) => `${+goal.weight.toFixed(0)}% ${safe(goal.name)}`).join(", ")}${one.goals.length > 2 ? ` and ${one.goals.length - 2} more` : ""}`; return one.free ? "The board decides freely" : safe(one.none || "No bonus goals"); };
    function goals() {
        const set = F.goals, { by, its } = readRows(), most = phone() ? 12 : 14, shown = set.whole ? its : its.slice(0, most), example = read.get(ONE_GOAL), goal = example && lowered(example).find(three);
        const staying = Object.fromEntries(READ.held[0]).Staying ?? 0;
        wide(`<div class="bg"><section><div class="hd1"><div><h1 class="h2" style="padding:0">${low.length} of ${known.length} Large Companies Set a Bonus Goal Below Last Year’s Result</h1><p class="lead" style="margin:6px 0 0">Like a student who scored 90 last year and is told that 80 is enough now. There can be good reasons: press a company for its own.</p></div><div class="ac lo"><button class="bt" data-file="goals">↓ Excel</button></div></div>
            <div class="row1">${ask("goals", "Find a company", set.ask)}${pills("goals", GOALS.map(([key, words]) => [key, words, [...read.values()].filter((one) => key === "all" || one.is.includes(key)).length]), set.kind)}${choice("order", "Order", [["part", "Largest Part First"], ["pay", "Highest Pay"], ["bonus", "Highest Bonus"], ["least", "Lowest Bonus"]], by).replace(" on", "")}</div>
            <p class="nt"><b>Bonus paid:</b> 100% is the planned bonus, for just reaching every goal. 200% is double. ${KEY}</p>
            ${its.length ? `<table class="bgt"><thead><tr><th>Company<span class="lo">, Boss, Pay That Year</span></th><th class="l hide">What the Bonus Depended On</th><th>Bonus Paid<span class="lo"><br>(line: 100%, the plan)</span></th><th class="hide">Last Shares<br>Paid</th><th>$100 in<br>5 Years</th></tr></thead><tbody>${shown.map(([ticker, one]) => `<tr ${company(ticker)}><td>${who(ticker, `<span class="lo">${safe(one.boss)}, ${one.toEarn ? "up to " : ""}${money(one.total / 1e6)}</span><span class="sh">${lowered(one).length ? `Lower goal: ${lowered(one).map((each) => safe(each.name)).join(", ")}` : safe(one.boss)}</span>`)}</td><td class="l hide">${onWhat(one)}</td><td>${one.bonus === null ? '<span class="mu">No set size</span>' : `<span class="pbar"><i style="width:${Math.min(100, one.bonus / 2).toFixed(0)}%"></i></span><b class="pn">${Math.round(one.bonus)}%</b>`}</td><td class="hide">${shares(one)}</td><td>${tag(of(ticker))}</td></tr>`).join("")}</tbody></table>${its.length > shown.length ? `<button class="bt wide" style="width:100%;margin:12px 0 0" data-whole>Show All ${its.length}</button>` : ""}` : '<p class="empty">No company that we read fits.</p>'}
            <p class="nt" style="margin-top:12px">Goals use each company’s own count of profit. The last shares may belong to an earlier boss. ${known.length} of the ${read.size} letters we read give both the goal and last year’s result.</p></section>
            <aside>${goal ? `<h3>See One: ${safe(name(ONE_GOAL))}, ${safe(example.year)}</h3><p class="sm">The goal for ${safe(goal.name.toLowerCase())} was below the year before. ${gotOf(example.bonus)}</p>${steps(goal, example.year, 84)}<button class="link" ${company(ONE_GOAL)}>Its Reason and Letter</button>` : ""}
            <h3>${Math.round(100 * whole.length / planned.length)}% Paid the Full Bonus or More</h3><p class="sm">${whole.length} of ${planned.length} companies with a planned bonus.</p>
            <h3>What Bonuses Depend On</h3><p class="nt">Average of ${READ.bonus[1]} companies, each counted the same</p>${READ.bonus[0].filter(([, value]) => value >= 1).map(([words, value]) => `<div class="av"><span>${words}</span><i style="width:${(value * 1.5).toFixed(0)}%"></i><b>${Math.round(value)}%</b></div>`).join("")}
            <h3>Shares for Just Staying</h3><p class="sm">On average ${Math.round(staying)}% of a boss’s yearly shares have no goal. They only need time in the job.</p><p class="nt">The first 20 companies were picked, the others are the largest. They don’t stand for all.</p></aside></div>`, "goals");
    }

    // ---------------------------------------------------------------- Compare
    const together = () => { const its = S.with.length ? S.with : beside.filter((ticker) => at.has(ticker)); return [...new Set(its.length ? its : TOGETHER.slice(0, phone() ? 3 : 5).filter((ticker) => at.has(ticker)))].slice(0, BESIDE); };
    const putBeside = (its) => { beside = [...new Set(its)].slice(0, BESIDE); store("bosses-compare", beside); go(link({ view: "compare" }), true); if (S.tab === "compare") draw(); };
    const alike = (ticker) => { const one = of(ticker), size = (other) => Math.abs(Math.log((other.sales || 1) / (one.sales || 1))); return [ticker, ...C.filter((other) => other !== one && other.sector === one.sector && other.became !== null).sort((a, b) => size(a) - size(b)).slice(0, phone() ? 2 : 4).map((other) => other.ticker)]; };
    const LINES = [
        ["Five Years"], ["Promised to the boss", (one, its, top) => `${payOf(one)}<i class="hb" style="width:${(100 * one.pay / top.pay).toFixed(0)}%"></i>`, "bv"], ["$100 in the shares became", (one, its, top) => (one.became === null ? "–" : `${dollars(one.became)}<i class="hb ${tone(one)}" style="width:${(100 * one.became / top.became).toFixed(0)}%"></i>`), "bv"], ["$100 at the rivals it names", atRivals],
        ["Pay after the shares moved, the SEC’s second count", (one) => (one.second === null || one.only ? "–" : money(one.second))], ["Pay for each $100 of net profit", (one) => { const per = one.profit > 0 && !one.only ? 100 * one.pay / one.profit : null; return per === null ? '<span class="mu">–</span>' : per < 0.995 ? `${Math.round(per * 100) || (per * 100).toFixed(1)}¢` : `$${per.toFixed(2)}`; }],
        ["Sales, last year against the first", (one) => { const grew = one.firstSales > 0 && one.sales !== null ? 100 * (one.sales / one.firstSales - 1) : null; return grew === null ? "–" : `${grew < -0.5 ? "−" : grew >= 0.5 ? "+" : ""}${number(Math.abs(Math.round(grew)))}%`; }], ["Bosses in these years", (one) => one.bosses],
        ["Last Year’s Bonus"], ["Paid, 100% is the full plan", (one, its) => (!its ? '<span class="mu">Not read yet</span>' : its.bonus === null ? '<span class="mu">No set size</span>' : `<b>${Math.round(its.bonus)}%</b>`)], ["Goals set below last year’s result", (one, its) => { const said = its?.goals.filter((goal) => goal.bar).length; return !its ? '<span class="mu">Not read yet</span>' : said ? `<span class="${lowered(its).length ? "low" : ""}">${lowered(its).length} of ${said}</span>` : '<span class="mu">Not said</span>'; }],
        ["Letter to shareholders", (one) => `<button class="link" ${company(one.ticker)}>${date(one.filed).replace(/, \d+$/, "")}</button>`],
    ];
    function compare() {
        const its = together().map(of), paid = its.filter((one) => !one.only).map((one) => one.pay), got = its.map((one) => one.became).filter((value) => value !== null), top = { pay: Math.max(...its.map((one) => one.pay)), became: Math.max(...got, 1) }, between = (values, write) => { const [low_, high] = [Math.min(...values), Math.max(...values)].map(write); return low_ === high ? low_ : `${low_} to ${high}`; };
        const head = its.length < 2 ? "Add a Company to Compare" : `${COUNT[its.length][0].toUpperCase()}${COUNT[its.length].slice(1)} Companies: ${paid.length ? `${between(paid, (value) => money(value))} of Pay` : "Pay"}${got.length > 1 ? `, and $100 Became ${between(got, dollars)}` : ""}`;
        wide(`<div class="hd1"><div><h1 class="h2" style="padding:0">${head}</h1><p class="nt">Up to ${BESIDE} companies by the same rules. Your choice stays in this browser. ${KEY}</p></div><div class="ac"><button class="bt" data-copy>Copy Link</button><button class="bt" data-file="compare">↓ Excel</button></div></div>
            <div class="row1">${its.length < BESIDE ? finder("compare", "Add a company") : ""}<button class="bt" data-alike>Similar Companies</button>${ours().length > 1 ? '<button class="bt" data-ours>My Stocks</button>' : ""}</div>
            <div class="cmpw"><table class="cmpb"><thead><tr><th></th>${its.map((one) => `<th><button ${company(one.ticker)}>${who(one.ticker, led(one))}</button> <button class="x" data-drop="${safe(one.ticker)}" aria-label="Take out ${safe(one.name)}">×</button></th>`).join("")}</tr></thead><tbody>${LINES.map(([words, cell, kind = ""]) => (cell ? `<tr class="${kind}"><td>${words}</td>${its.map((one) => `<td>${cell(one, read.get(one.ticker), top)}</td>`).join("")}</tr>` : `<tr class="gr"><td colspan="${its.length + 1}">${words}</td></tr>`)).join("")}</tbody></table></div>
            <p class="nt" style="margin-top:14px">Years end in different months, and companies name different rivals. Side by side isn’t proof that a boss caused the result.</p>`, "compare");
    }

    // ---------------------------------------------------------------- My Stocks
    function stocks() {
        const own = ours(), example = !own.length, its = (example ? EXAMPLE.filter((ticker) => at.has(ticker)) : own).map(of).sort((one, other) => (one.gap ?? Infinity) - (other.gap ?? Infinity)), full = its.filter((one) => one.became !== null), down = full.filter((one) => one.became < 100), rivals = full.filter((one) => one.less);
        const due = (one) => `${+one.filed.slice(0, 4) + 1}${one.filed.slice(4)}`, soon = [...its].sort((one, other) => (due(one) < due(other) ? -1 : 1))[0], news = its.filter((one) => read.get(one.ticker)?.now), unknown = example ? [] : [...new Set(owned())].filter((ticker) => !at.has(ticker));
        const against_ = (one) => { const each = read.get(one.ticker); if (!each) return '<span class="mu">Not read yet</span>'; const under = weightOf(each); return under ? `<span class="low">${under >= 99 ? "All Below" : `${+under.toFixed(1)}% of It Below`}</span>` : each.goals.some((goal) => goal.bar) ? '<span class="mu">Not below</span>' : '<span class="mu">Not said</span>'; };
        const bonus = (one) => { const each = read.get(one.ticker); return !each ? '<span class="mu">Not read yet</span>' : each.bonus === null ? '<span class="mu">No set size</span>' : `${Math.round(each.bonus)}%`; };
        const head = (example ? "Example: " : "") + (!full.length ? `The Bosses of Your ${its.length === 1 ? "Stock" : "Stocks"}` : down.length ? `At ${down.length} of ${full.length} ${full.length === 1 ? "Company" : "Companies"}, Shareholders Lost Money. Their Bosses Were Promised ${money(sum(down.map((one) => one.pay)))}` : `Shareholders Made Money at ${full.length === 1 ? "Your Company" : `All ${full.length} Companies`}`);
        wide(`<div class="hd1"><div><h1 class="h2" style="padding:0">${head}</h1><p class="nt" style="margin-top:8px">${example ? 'These aren’t your stocks. Add a company, or fill your portfolio or watchlist, and your own stocks stand here. They stay in this browser. ' : ""}${full.length ? `${rivals.length || "None"} of ${full.length} did worse than the rivals they name. Furthest behind its rivals comes first.` : ""} ${KEY}</p></div><div class="ac lo"><button class="bt" data-file="mine">↓ Excel</button></div></div>
            <div class="row1">${finder("mine", "Add a company")}<a class="bt" href="${site}/portfolio">My Portfolio</a></div>
            <table class="bgt"><thead><tr><th>Company</th><th class="l hide">In Short</th><th>Promised<br>in 5 Years</th><th>$100<br>Became</th><th>At Its<br>Rivals</th><th class="hide">Last Bonus,<br>100% Is the Plan</th><th class="hide">Bonus Goals<br>Against Last Year</th><th class="hide">Next Letter<br>Around</th>${followed.length ? '<th class="hide"></th>' : ""}</tr></thead><tbody>${its.map((one) => `<tr ${company(one.ticker)}><td>${who(one.ticker, led(one) || safe(one.ticker))}</td><td class="l hide">${inShort(one)}</td><td>${one.only ? `${money(one.pay)}<br><small class="mu">if goals are met</small>` : money(one.pay)}</td><td>${tag(one)}</td><td>${atRivals(one)}</td><td class="hide">${bonus(one)}</td><td class="hide">${against_(one)}</td><td class="hide">${next(one).replace(/^(\w{3})\w*/, "$1")}</td>${followed.length ? `<td class="hide">${followed.includes(one.ticker) ? `<button class="x" data-follow="${safe(one.ticker)}" aria-label="Stop following ${safe(one.name)}">×</button>` : ""}</td>` : ""}</tr>`).join("")}</tbody></table>
            ${unknown.length ? `<p class="nt" style="margin-top:10px">No pay table for ${safe(unknown.slice(0, 12).join(", "))}. Funds have none, and foreign and very young companies often don’t file one.</p>` : ""}
            <div class="twos"><section><h3>Coming Next: ${safe(soon.name)}, Around ${next(soon)}</h3><p class="sm">New letters come once a year, about when the last one came. They show new pay, new goals and what was paid. Shareholders then vote on the pay, but the vote doesn’t bind the company.</p></section>${news.length ? `<section><h3>Good to Know: ${safe(news[0].name)}</h3>${news.slice(0, 3).map((one) => { const each = read.get(one.ticker); return `<p class="sm">${news.length > 1 ? `<b>${safe(one.name)}:</b> ` : ""}${safe(each.now)}.${each.news ? ` <a href="${safe(each.news)}" target="_blank" rel="noopener">Report of ${date(each.newsFiled)} ↗</a>` : ""}</p>`; }).join("")}</section>` : ""}</div>`, "mine");
    }

    // ---------------------------------------------------------------- files, presses and typing
    function file(kind) {
        const line = (one) => [one.name, one.ticker, one.sector, one.count, one.pay, one.became, one.rivals, one.second, one.sales, one.profit, one.bosses, one.only ? "Only if all goals are met" : "", one.to, one.filed], heads = ["Company", "Ticker", "Sector", "Years", "Pay Promised ($M)", "$100 Became", "$100 at Rivals", "Pay, SEC’s Second Count ($M)", "Sales of the Last Year ($M)", "Net Profit, All Years ($M)", "Bosses", "Note", "Last Year Ends", "Letter of"];
        const lines = kind === "goals" ? [["Company", "Ticker", "Boss", "Year", "Pay ($M)", "Bonus Paid %", "Goal", "Part of the Bonus %", "Last Year", "Goal Set", "Result", "Against Last Year", "Letter"], ...readRows().its.slice(0, MOST).flatMap(([ticker, one]) => (one.goals.length ? one.goals : [{}]).map((goal) => [name(ticker), ticker, one.boss, one.year, one.total === null ? "" : (one.total / 1e6).toFixed(1), one.bonus, goal.name, goal.weight, goal.last, goal.target, goal.result, goal.bar, one.link]))] : [heads, ...(kind === "compare" ? together().map(of) : kind === "mine" ? (ours().length ? ours() : EXAMPLE).filter((ticker) => at.has(ticker)).map(of) : chosen().rows.slice(0, MOST)).map(line)];
        const text = `\ufeff${lines.map((row) => row.map((value) => `"${String(value ?? "").replace(/^([=+@-])(?![\d.]+$)/, "'$1").replace(/"/g, '""')}"`).join(",")).join("\r\n")}`; // a name that begins like a formula stays a name
        const its = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: `bullarrow-boss-pay-${kind}.csv` });
        its.click();
        setTimeout(() => URL.revokeObjectURL(its.href), 1000);
    }
    const matches = (text) => { const its = text.trim().toLowerCase(), rank = (one) => (one.ticker.toLowerCase() === its ? 0 : one.name.toLowerCase().startsWith(its) ? 1 : one.ticker.toLowerCase().startsWith(its) ? 2 : one.name.toLowerCase().includes(` ${its}`) ? 3 : one.boss.toLowerCase().includes(its) ? 4 : 9); return its ? C.map((one) => [rank(one), one]).filter(([place]) => place < 9).sort((one, other) => one[0] - other[0]).slice(0, 6).map(([, one]) => one) : []; };
    function add(key, ticker) {
        if (key === "find") go(link({ company: ticker }));
        else if (key === "compare") putBeside([...together(), ticker]);
        else { followed = [...new Set([...followed, ticker])]; store("bosses-list", followed); draw(); }
    }
    on(root, "click", (event) => {
        const button = event.target.closest?.("button, [data-go]");
        if (!button) { for (const slot of all(".sug")) slot.hidden = true; return; }
        const its = button.dataset;
        if (its.go) { go(its.go, !phone() && S.tab === "companies"); return; }
        if (its.tab) { go(link(its.tab === "big" ? {} : { view: its.tab })); return; }
        if (its.pair) { F.pair = +its.pair; draw(); return; }
        if (its.filter) { Object.assign(F.companies, { ask: "", kind: its.filter, sector: "", sort: "pay", shown: STEP }); go(link({ view: "companies" })); return; }
        if (its.pill) { Object.assign(F[its.pill], { kind: its.value, shown: STEP, whole: false }); if (its.pill === "companies" && S.company && !phone()) go(link({ view: "companies" }), true); else draw(); return; }
        if ("next" in its) { F.companies.shown += STEP; draw(); return; }
        if ("whole" in its) { F.goals.whole = true; draw(); return; }
        if ("clear" in its) { Object.assign(F.companies, { ask: "", kind: "all", sector: "", shown: STEP }); draw(); return; }
        if (its.follow) { followed = followed.includes(its.follow) ? followed.filter((ticker) => ticker !== its.follow) : [...followed, its.follow]; store("bosses-list", followed); draw(); return; }
        if (its.beside) { putBeside([...(beside.length ? beside.filter((ticker) => at.has(ticker)).slice(-(BESIDE - 1)) : alike(its.beside)), its.beside]); return; }
        if (its.drop) { putBeside(together().filter((ticker) => ticker !== its.drop)); return; }
        if ("alike" in its) { putBeside(alike(together()[0] ?? FIRST)); return; }
        if ("ours" in its) { putBeside(ours()); return; }
        if (its.add) { add(its.to, its.add); return; }
        if ("copy" in its) { navigator.clipboard?.writeText(location.origin + here + link({ view: "compare", with: together().join(",") })).then(() => { button.textContent = "Copied"; setTimeout(() => { button.textContent = "Copy Link"; }, 1500); }).catch(() => {}); return; }
        if (its.file) { file(its.file); return; }
        if ("again" in its) draw();
    });
    on(root, "change", ({ target }) => {
        const key = target.dataset.set;
        if (key === "order") { F.goals.sort = target.value; draw(); }
        else if (key) { Object.assign(F.companies, { [key]: target.value, shown: STEP }); if (S.company && !phone()) go(link({ view: "companies" }), true); else draw(); }
    });
    let waits = 0;
    on(root, "input", ({ target }) => {
        const key = target.dataset.ask, slot = target.nextElementSibling;
        if (!key) return;
        if (slot?.classList.contains("sug")) { const found = matches(target.value); slot.hidden = !target.value.trim(); slot.innerHTML = found.length ? found.map((one) => `<button data-add="${safe(one.ticker)}" data-to="${key}">${who(one.ticker)}</button>`).join("") : "<small>No company of this name has a pay table.</small>"; return; }
        F[key].ask = target.value;
        clearTimeout(waits);
        waits = setTimeout(() => { if (key === "goals") { F.goals.kind = F.goals.ask.trim() ? "all" : "lower"; draw(); return; } F.companies.shown = STEP; if (S.company && !phone()) go(link({ view: "companies" }), true); else draw(); }, 180);
    });
    on(root, "keydown", (event) => {
        const key = event.target.dataset?.ask;
        if (event.key === "Escape") for (const slot of all(".sug")) slot.hidden = true;
        if (event.key !== "Enter" || !key) return;
        event.preventDefault();
        if (key === "companies") { const first = chosen().rows[0]; event.target.blur(); if (first) go(link({ company: first.ticker })); } else if (key !== "goals") { const first = matches(event.target.value)[0]; if (first) add(key, first.ticker); } else event.target.blur();
    });
    let narrow = phone();
    on(window, "resize", () => { if (phone() !== narrow) { narrow = phone(); draw(); } });
    history.replaceState({ ...history.state, pay: true }, "");
    await draw();
}
