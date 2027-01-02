// Private Market as a tool: a big picture to begin with, then every loan, every fund, what startups and buyout funds raise, and 22 years.
// private_loans.js starts it. All sentences are worked out from the figures, so a new quarter brings new ones.
const STYLES = "/* private.css */"; // put in by private_loans_view.py
const TABS = [["big", "Big Picture"], ["loans", "Loans"], ["funds", "Funds"], ["equity", "Equity and Startups", "Equity"], ["history", "History"]];
const OLDER = { industries: "big", moves: "loans", compare: "loans", funds: "funds", equity: "equity", startups: "equity" }; // tabs of the page before January 2027, in links that people kept
const PICKS = [["all", "All"], ["apart", "$5+ Apart"], ["cut", "Cut $1+"], ["up", "Raised $1+"], ["weak", "Weak"], ["one", "No Second Value"]];
const WEAK = 90, GOOD = 98, NEAR = 1, TWO = 2, FAR = 5, HIGH = 95, MANY = 5, FINDS = 5, ODD = 15, STEP = 40, ROWS = 8, YEAR = 4;
const KEPT = "offherd:private-funds", POPULAR = ["ARCC", "OBDC", "BXSL", "MAIN"]; // the same list as on the page before
const DOES = { "Dun & Bradstreet": "rates how well other companies pay their bills", "PetVet Care Centers": "runs animal hospitals", Medallia: "makes software for customer surveys" };
const SPOKEN = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// ---------------------------------------------------------------- rules, which the tests read too
const quarterName = (day) => `${MONTH[+day.slice(5, 7) - 1]} ${day.slice(0, 4)}`;
const spoken = (count) => SPOKEN[count] ?? String(count);
const capital = (text) => text[0].toUpperCase() + text.slice(1);
const per = (value) => `$${value % 1 ? `${value.toFixed(1)}0` : value}`; // values are kept to 10 cents
const half = (values) => { const all = [...values].sort((a, b) => a - b), at = all.length >> 1; return all.length ? (all.length % 2 ? all[at] : (all[at - 1] + all[at]) / 2) : null; };
const tenth = (value) => Math.round(value * 10) / 10;
const part = ([some, all]) => Math.round((some / all) * 100);
// Where the true share lies, 19 times out of 20 (Wilson)
const range = ([some, all]) => { const z = 1.96, p = some / all, middle = (p + (z * z) / (2 * all)) / (1 + (z * z) / all), wide = (z * Math.sqrt((p * (1 - p)) / all + (z * z) / (4 * all * all))) / (1 + (z * z) / all); return [Math.round((middle - wide) * 100), Math.round((middle + wide) * 100)]; };
// One loan, ready to show: its lenders from the highest value to the lowest
function ready(loan, at, managers) {
    const last = (values) => values.at(-1), lines = Object.entries(loan.v).map(([who, values]) => ({ who: managers[who], m: +who, v: values })).filter((line) => last(line.v) !== null).sort((a, b) => last(b.v) - last(a.v) || a.who.localeCompare(b.who));
    const values = lines.map((line) => last(line.v)), moved = lines.filter((line) => line.v.at(-2) != null).map((line) => last(line.v) - line.v.at(-2));
    return { ...loan, at, name: loan.k ?? loan.n, legal: loan.k ? loan.n : loan.l ?? "", lines, high: values[0], low: values.at(-1), gap: tenth(values[0] - values.at(-1)), middle: tenth(half(values)), count: lines.length, change: moved.length ? tenth(half(moved)) : null, jump: Math.max(0, ...moved.map(Math.abs)), above: tenth(values[0] - half(values.slice(1))) };
}
// What the page opens with: the largest loans where at least five lenders are $5 or more apart. A jump within three months is held back, as it is often a slip
const findings = (loans) => loans.filter((loan) => loan.count >= MANY && loan.gap >= FAR && loan.jump <= ODD && loan.high <= 101).sort((a, b) => b.par - a.par).slice(0, FINDS);
const fits = { all: () => true, apart: (loan) => loan.gap >= FAR, cut: (loan) => loan.change !== null && loan.change <= -NEAR, up: (loan) => loan.change !== null && loan.change >= NEAR, weak: (loan) => loan.middle < WEAK };
// What followed after such a gap, in the groups of cuts() in private_loans.py
const followed = (loan) => (loan.high < HIGH ? "low" : loan.above >= FAR ? "far" : loan.above >= TWO ? "two" : loan.above < NEAR ? "same" : "between");
const went = (now, then) => (Math.round(now) === Math.round(then) ? "stayed at" : now > then ? "up from" : "down from");
const yearOf = (counts, end = counts.length) => counts.slice(end - YEAR, end).reduce((sum, one) => sum + one, 0);
const bestYear = (counts) => Math.max(...counts.map((_, at) => (at >= YEAR - 1 ? yearOf(counts, at + 1) : 0)));
const yearBefore = (counts) => Math.max(...counts.slice(0, -YEAR).map((_, at) => (at >= YEAR - 1 ? yearOf(counts, at + 1) : 0)));
const neat = (name) => name.replace(/,? (?:Inc|Corp|Co|Ltd|LLC)\.?$/i, "").replace(/,? Holdings$/, "");

export default function ({ data, parentElement, tools }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "privatetool";
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><h1>Private Market</h1><span class="free">BullArrow Pro · Free for Now</span><nav aria-label="Parts of Private Market">${TABS.map(([key, name, short]) => `<button data-tab="${key}">${short ? `<span class="lo">${name}</span><span class="sh">${short}</span>` : name}</button>`).join("")}</nav><span class="until"></span></header><main id="w"><p class="empty">Loading the loans …</p></main></div>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.privatetool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.privatetool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.privatetool) :is(.tl-head, .tool-title) {display: none;} .block-container:has(.privatetool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => tool(data, host, root, tools).catch((error) => {
        console.error(error);
        root.querySelector("#w").innerHTML = '<p class="empty">The loans didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#w button").onclick = begin;
    });
    begin();
}

async function tool(data, host, root, tools) {
    const { safe, moneyCheck } = tools, M = data.market, H = M.history, Q = M.quarters;
    const $ = (what, from = root) => from.querySelector(what), phone = () => innerWidth < 900, number = (value) => value.toLocaleString("en-US"), box = $("#w"), here = location.pathname;
    const site = data.file.replace(/\/(?:live\/)?assets\/.*$/, ""), load = (address) => fetch(address).then((answer) => (answer.ok ? answer.json() : Promise.reject(new Error(`${address}: ${answer.status}`))));
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const money = (millions) => (millions >= 999500 ? `$${(millions / 1e6).toFixed(2)}T` : millions >= 999.5 ? `$${(millions / 1000).toFixed(1)}B` : millions >= 9.95 ? `$${Math.round(millions)}M` : `$${millions.toFixed(1)}M`);
    const signed = (value, digits = 1) => (Math.abs(value) < 0.5 / 10 ** digits ? (0).toFixed(digits) : `${value < 0 ? "−" : "+"}${Math.abs(value).toFixed(digits)}`);
    const dollarsMoved = (value) => (value === null ? "new" : Math.abs(value) < 0.05 ? "same" : `${value < 0 ? "−" : "+"}$${Math.abs(value).toFixed(1)}0`);
    const big = (billions) => (billions >= 1000 ? `$${+(billions / 1000).toFixed(2)} trillion` : `$${billions} billion`);

    // ---------------------------------------------------------------- what every part reads
    const D = await load(data.file), L = D.loans.map((loan, at) => ready(loan, at, D.managers)), last = Q.at(-1), before = Q.at(-2);
    const named = new Map();
    for (const loan of L) named.set(loan.name, [...(named.get(loan.name) ?? []), loan]);
    const C = [...named.values()].map((all) => all.reduce((one, other) => (other.par > one.par ? other : one))).sort((a, b) => b.par - a.par), byId = new Map(L.map((loan) => [loan.id, loan]));
    const pairs = new Map(D.funds.map((fund) => [fund.n, fund])), slug = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""), shown = new Map(L.map((loan) => [loan.n, loan.name]));
    const F = M.funds.map(([name, ticker, loans, , change, cut, up, worth], at) => ({ name, ticker, loans, change, cut, up, worth, weak: M.weakFunds[at], held: M.heldNow[at], tops: M.tops[at] }));
    for (const fund of D.funds) if (!F.some((one) => one.name === fund.n)) F.push({ name: fund.n, ticker: fund.t, loans: 0, change: null, cut: 0, up: 0, worth: fund.worth, weak: Q.map(() => null), held: fund.rows.length, tops: [[], []] });
    for (const fund of F) { fund.pair = pairs.get(fund.name); fund.id = fund.pair?.id ?? (fund.ticker.toLowerCase() || slug(fund.name)); fund.other = fund.pair?.own && fund.pair.more !== null ? (fund.pair.more / fund.pair.own) * 100 : null; fund.now = fund.weak.at(-1); fund.key = fund.ticker || fund.name; }
    F.sort((a, b) => b.worth - a.worth);
    const typical = Q.map((_, at) => half(F.map((fund) => fund.weak[at]).filter((value) => value !== null))), listed = F.filter((fund) => fund.ticker), compared = listed.filter((fund) => fund.other !== null), holders = (loan) => D.funds.flatMap((fund) => fund.rows.filter((row) => row[0] === loan.at).map((row) => ({ fund, value: row[1], par: row[3] }))).sort((a, b) => b.par - a.par);
    const FOUND = findings(C), kinds = [...new Set(C.map((loan) => loan.i).filter(Boolean))].sort(), checks = Object.entries(data.checks ?? {}), checked = (fund) => data.checks?.[fund.id];
    let alone = null, asks = null; // companies without a second value: 4,700 rows, loaded when somebody looks for one
    const others = () => (asks ??= data.companies ? load(data.companies).then((found) => { alone = found.rows.map(([name, known, kind, value, change, par, fund, report, count, legal]) => ({ name: known || name, legal: known ? name : legal ?? "", i: kind, middle: value, change, par, fund, report, count, alone: true, id: slug(name) })); }).catch((error) => { asks = null; throw error; }) : Promise.resolve().then(() => { alone = []; }));
    $(".until").textContent = `Loan values of ${quarterName(last)}, the newest there are`;

    // ---------------------------------------------------------------- what the visitor chose, and where the page is
    const stored = () => { try { const its = JSON.parse(localStorage.getItem(KEPT)); return Array.isArray(its) ? its : []; } catch { return []; } };
    let mine = stored().filter((key) => F.some((fund) => fund.key === key)), timer = 0;
    const P = { at: 0, who: null, step: null, pick: "all", kind: "", ask: "", shown: STEP, funds: "all", fundAsk: "", fundShown: STEP, rows: ROWS, view: "" };
    function place() {
        const asked = new URLSearchParams(location.search), loan = asked.get("loan"), company = asked.get("company"), fund = asked.get("fund"), tab = asked.get("view") ?? OLDER[asked.get("tab")];
        return { loan, company, fund, tab: loan || company ? "loans" : fund ? "funds" : TABS.some(([key]) => key === tab) ? tab : "big", deep: !!(loan || company || fund) };
    }
    const link = (wanted) => `?${new URLSearchParams(wanted)}`, goes = (wanted) => `data-go="${safe(link(wanted))}"`;
    let S = place();
    function go(address, stay) {
        if ((address === "?" ? "" : address) !== location.search) { // "?" alone is Big Picture
            history.replaceState({ ...history.state, privatetool: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", here + (address === "?" ? "" : address));
        }
        S = place();
        P.who = null; P.rows = ROWS; P.view = "";
        draw();
        if (!stay) scrollTo(0, 0);
        if (!stay || phone()) for (const one of root.querySelectorAll(".mid, .ev, .page")) one.scrollTop = 0;
    }
    on(window, "popstate", (event) => {
        if (!event.state?.privatetool || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        S = place();
        P.who = null;
        draw();
        if (phone()) scrollTo(0, event.state.at ?? 0);
    }, true);

    // ---------------------------------------------------------------- small pieces
    const initials = (name) => { const words = name.replace(/[^A-Za-z0-9& ]/g, "").split(" ").filter(Boolean); return name.startsWith("Dun &") ? "D&B" : (words[0] ?? "?")[0] + (/^[A-Z]/.test(words[1] ?? "") ? words[1][0] : ""); };
    const tile = (name) => `<i class="lt c${[...name].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % 6}" aria-hidden="true">${safe(initials(name))}</i>`;
    const logo = (ticker, name) => (ticker ? `<i class="lt lg" data-letter="${safe(initials(name))}"><img src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt="" loading="lazy"></i>` : tile(name));
    on(root, "error", ({ target }) => target.tagName === "IMG" && target.parentElement?.dataset.letter && target.replaceWith(target.parentElement.dataset.letter), true);
    const shade = (value) => (value >= GOOD ? "g" : value >= WEAK ? "a" : "r"), worth = (value, exact) => `<span class="v ${shade(value)}">${exact ? per(value) : `$${Math.round(value)}`}</span>`;
    const stock = (ticker) => `<a class="tk" href="${site}/stock/${encodeURIComponent(ticker)}">${safe(ticker)}</a>`, report = (path) => `https://www.sec.gov/Archives/edgar/data/${path}/`;
    const outside = (address, words, kind = "bt") => `<a class="${kind}" href="${address}" target="_blank" rel="noopener noreferrer">${words} ↗</a>`;
    const dots = (red) => `<div class="dots" aria-hidden="true">${Array.from({ length: 100 }, (_, at) => `<i${at < red ? ' class="r"' : ""}></i>`).join("")}</div>`;
    const key = (...parts) => `<div class="key">${parts.map(([color, words]) => `<span>${color ? `<i class="${color}"></i>` : ""}${words}</span>`).join("")}</div>`;
    const more = (shown_, total, name) => (shown_ < total ? `<button class="bt wide" data-more="${name}">Show ${Math.min(STEP, total - shown_)} More of ${number(total - shown_)}</button>` : "");
    const area = (values, kind) => { const most = Math.max(...values), points = values.map((value, at) => `${((at * 300) / (values.length - 1)).toFixed(1)},${(46 - (value / most) * 43).toFixed(1)}`).join(" "); return `<svg class="mini ${kind}" viewBox="0 0 300 46" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,46 ${points} 300,46"/><polyline points="${points}"/></svg>`; };
    const columns = (values, kind) => { const most = Math.max(...values), wide = 300 / values.length; return `<svg class="mini ${kind}" viewBox="0 0 300 46" preserveAspectRatio="none" aria-hidden="true">${values.map((value, at) => `<rect x="${(at * wide).toFixed(1)}" y="${(46 - (value / most) * 46).toFixed(1)}" width="${(wide * .78).toFixed(1)}" height="${((value / most) * 46).toFixed(1)}"/>`).join("")}</svg>`; };
    // A line chart over quarters. Pointing at it says what was there: data-says names the sentence in SAYS
    const grid = (ticks, left, right, y, words = String) => ticks.map((tick) => `<line x1="${left}" x2="${right}" y1="${y(tick)}" y2="${y(tick)}"/><text x="0" y="${y(tick) + 4}">${words(tick)}</text>`).join("");
    const plot = (wide, tall, name, count, left, right, inside, label) => `<div class="plot"><svg viewBox="0 0 ${wide} ${tall}" role="img" aria-label="${safe(label)}" data-says="${name}" data-count="${count}" data-left="${left / wide}" data-right="${right / wide}">${inside}<line class="at" hidden y1="8" y2="${tall - 24}"/></svg><div class="tip" hidden></div></div>`;

    // One loan at each of its lenders, quarter by quarter. Press a line or a name to see it alone
    function fan(loan, { step = null, who = null, tall = 320, year = true } = {}) {
        const small = phone(), all = loan.lines, length = all[0].v.length, from = year ? Math.max(0, length - YEAR - 1) : 0, count = length - from, to = step ?? count - 1, wide = small ? 350 : 640;
        const points = all.flatMap((line) => line.v.slice(from).filter((value) => value !== null)), least = Math.min(...points), base = least < 80 ? 10 : 5, low = Math.floor((least - .01) / base) * base, high = Math.max(100.6, ...points), left = small ? 40 : 46, right = small ? 152 : 176, top = 14, foot = 28;
        tall = Math.max(tall, all.length * 20 + top + foot + 12);
        const x = (at) => left + (at * (wide - left - right)) / Math.max(1, count - 1), y = (value) => top + ((high - value) * (tall - top - foot)) / (high - low), tick = high - low > 25 ? 10 : high - low > 12 ? 5 : high - low > 8 ? 2.5 : 2, ticks = [];
        for (let at = 100; at >= low; at -= tick) ticks.push(at);
        let drawn = grid(ticks, left, wide - right, y, (value) => `$${value}`);
        const every = count > 9 ? Math.ceil(count / (small ? 3 : 5)) : small ? count - 1 : 1;
        for (let at = 0; at < count; at++) if (at === count - 1 || at === 0 || (at % every === 0 && count - 1 - at >= every * .8)) drawn += `<text x="${x(at)}" y="${tall - 4}" text-anchor="${at ? "middle" : "start"}"${at === to ? ' class="k"' : ""}>${quarterName(Q[Q.length - count + at])}</text>`;
        const now = all.map((line) => { const values = line.v.slice(from, from + to + 1); let at = values.length - 1; while (at >= 0 && values[at] === null) at--; return { ...line, values, at, value: at < 0 ? null : values[at] }; }).filter((line) => line.value !== null).sort((a, b) => b.value - a.value);
        for (const line of now) {
            const path = line.values.map((value, at) => (value === null ? null : `${x(at).toFixed(1)},${y(value).toFixed(1)}`)).filter(Boolean).join(" ");
            drawn += `<g class="hit ${shade(line.value)}${who === line.who ? " on" : who ? " dim" : now.length > YEAR && line !== now[0] && line !== now.at(-1) ? " calm" : ""}" data-who="${safe(line.who)}"><polyline class="ln" points="${path}"/><polyline class="wide" points="${path}"/><circle cx="${x(line.at)}" cy="${y(line.value)}" r="${who === line.who ? 8 : 6}"/></g>`;
        }
        const at = now.map((line) => y(line.value)); // names at the right, pushed apart
        for (let turn = 0; turn < 80; turn++) for (let one = 1; one < at.length; one++) { const miss = 19 - (at[one] - at[one - 1]); if (miss > 0) { at[one] += miss / 2; at[one - 1] -= miss / 2; } }
        const shift = Math.max(0, 10 - at[0]) - Math.max(0, at.at(-1) - (tall - foot - 2));
        now.forEach((line, one) => { const down = at[one] + shift; drawn += `<g class="hit${who && who !== line.who ? " dim" : ""}" data-who="${safe(line.who)}" role="button" tabindex="0" aria-label="${safe(line.who)}: ${per(line.value)}"><rect x="${x(to) + 22}" y="${down - 10}" width="${right - 16}" height="20"/><path d="M${x(line.at) + 9} ${y(line.value)}L${x(to) + 24} ${down}"/><text x="${x(to) + 29}" y="${down + 4}"><tspan class="k">${per(line.value)}</tspan><tspan dx="6">${safe(line.who)}</tspan></text></g>`; });
        return `<svg class="fan" viewBox="0 0 ${wide} ${tall}" role="group" aria-label="What each lender says $100 of this loan is worth, ${quarterName(Q[Q.length - count])} to ${quarterName(Q[Q.length - count + to])}">${drawn}</svg>`;
    }

    const colors = (loan) => { // only the colors that the chart shows
        const seen = new Set(loan.lines.map((line) => shade(line.v.findLast((value) => value !== null))));
        return key(...[["g", `$${GOOD} or more`], ["a", `$${WEAK} to $${GOOD}`], ["r", `Under $${WEAK}`]].filter(([color]) => seen.has(color)), ["", "The scale doesn’t start at zero"]);
    };

    // ---------------------------------------------------------------- Big Picture
    const weakNow = Math.round(M.weak.at(-1)), tall = () => (phone() ? 300 : 348);
    const whoHolds = (loan, who) => holders(loan).filter((one) => one.fund.t && D.managers[one.fund.m] === who);
    const listed_ = (words) => (words.length > 1 ? `${words.slice(0, -1).join(", ")} and ${words.at(-1)}` : words[0]);
    function aboutLender(loan, who) {
        if (!who) return `Press a lender. The highest and the lowest are <b>${per(loan.gap)}</b> apart for every $100 lent.`;
        const line = loan.lines.find((one) => one.who === who), now = line.v.at(-1), then = line.v.at(-2), own = whoHolds(loan, who);
        return `<b>${safe(who)}</b> says ${per(now)} for each $100 lent${then == null ? "" : then === now ? `, the same as in ${quarterName(before)}` : `, ${now > then ? "up" : "down"} from ${per(then)} in ${quarterName(before)}`}.${own.length ? ` It sits in ${listed_(own.map((one) => stock(one.fund.t)))}, which you can buy like a stock.` : ""}`;
    }
    function opening() {
        const loan = FOUND[P.at % FOUND.length], first = !(P.at % FOUND.length);
        if (!loan) return "";
        const exact = (value) => holders(loan).some((one) => one.value === value), who = exact(loan.high) && exact(loan.low) ? "Fund" : "Lender";
        return `<section class="c hero"><div class="a"><div class="w">${tile(loan.name)}<h2 class="h1">${first ? `Same Loan. One ${who} Says ${per(loan.low)}, Another Says ${per(loan.high)}.` : `${safe(loan.name)}: ${capital(spoken(loan.count))} Lenders, ${per(loan.gap)} Apart`}</h2></div>
<p><b>${safe(loan.name)}</b> ${DOES[loan.name] ? `${DOES[loan.name]}. It ` : ""}borrowed from private funds instead of a bank. Such a loan is hardly ever traded, so each fund decides itself what it is still worth.</p></div>
<div class="b"><div class="how"><div><b>You</b>buy shares of a fund</div><i>→</i><div><b>The Fund</b>lends $100</div><i>→</i><div><b>The Company</b>${loan.rate ? `pays ${loan.rate.toFixed(1)}% a year` : "pays interest"}</div></div>
<p><b>Why it matters:</b> what your fund’s shares are said to be worth is built on these values. Mostly lenders agree: ${Math.round(D.near * 100)} in 100 loans are within $1.</p>
<div class="bts"><button class="bt dark" ${goes({ loan: loan.id })}>See Each Lender</button>${FOUND.length > 1 ? '<button class="bt" data-next>Next Loan →</button>' : ""}</div></div>
<div class="f"><div class="ch"><b>What $100 of This Loan Is Worth</b><button class="bt" data-play>▶ Play the Year</button></div><div id="fan">${fan(loan, { who: P.who, tall: tall() })}</div>${colors(loan)}<p class="tell" id="tell" aria-live="polite">${aboutLender(loan, P.who)}</p></div></section>`;
    }
    function play(loan) {
        clearInterval(timer);
        P.who = null;
        let step = 0;
        const count = Math.min(YEAR + 1, loan.lines[0].v.length), go_ = () => {
            if (!host.isConnected || !$("#fan")) { clearInterval(timer); return; }
            const values = loan.lines.map((line) => line.v.slice(-count)[step]).filter((value) => value != null);
            $("#fan").innerHTML = fan(loan, { step, tall: tall() });
            $("#tell").innerHTML = `<b>${quarterName(Q[Q.length - count + step])}:</b> ${values.length ? `${spoken(values.length)} ${values.length === 1 ? "lender" : "lenders"}, ${values.length === 1 || Math.min(...values) === Math.max(...values) ? per(values[0]) : `from ${per(Math.min(...values))} to ${per(Math.max(...values))}`}` : "none of today’s lenders had it yet"}.`;
            if (++step >= count) clearInterval(timer);
        };
        go_();
        timer = setInterval(go_, 1000);
    }
    const paidOf = (round) => Math.round((round.part ?? round.paid / round.asked) * 100), shortDay = (day) => `${MONTH[+day.slice(5, 7) - 1]} ${day.slice(2, 4)}`;
    const roundsOf = (check) => `<div class="rd">${check.rounds.map((round) => `<div><div><i${round.estimate ? ' class="est"' : ""} style="height:${paidOf(round)}%"></i></div><b>${round.estimate ? "~" : ""}$${paidOf(round)}</b><small>${shortDay(round.closed)}</small></div>`).join("")}</div>${check.rounds.some((round) => round.estimate) ? `<small class="under">${shortDay(check.rounds.findLast((round) => round.estimate).closed)} is the fund’s own estimate.</small>` : ""}`;
    function moneyOut() {
        const [id, check] = checks[0] ?? [], fund = F.find((one) => one.id === id);
        if (!fund) return "";
        const round = check.rounds.findLast((one) => one.paid), paid = paidOf(round);
        return `<section class="c"><h2>Can You Get Your Money Out?</h2><div class="big">$${paid}<small>of every $100 asked for</small></div><p>That is what ${F[0] === fund ? "the largest of these funds, " : ""}${safe(fund.name)}${F[0] === fund ? "," : ""} paid back in ${tools.MONTHS[+round.closed.slice(5, 7) - 1]}. ${paid < 100 ? "People asked for more than it pays out in one round. " : ""}Funds on the stock market can be sold on any trading day, at the market’s price.</p><div class="pic">${roundsOf(check)}</div><button class="bt" ${goes({ fund: id })}>See This Fund</button></section>`;
    }
    function looksWeak() {
        const { then, now } = M.stayed, same = Math.round(then) === Math.round(now);
        return `<section class="c"><h2>How Many Loans Look Weak?</h2><div class="big">${weakNow}<small>in 100 companies</small></div><p>Weak means worth under $${WEAK} for each $100 lent. ${same ? `Among companies that were there a year ago, it stayed at ${Math.round(now)}.` : now > then ? `New loans hide the older ones: among companies that were there a year ago, it went from ${Math.round(then)} to ${Math.round(now)}.` : `Among companies that were there a year ago, it fell from ${Math.round(then)} to ${Math.round(now)}.`}</p><div class="pic">${longView(false)}<small class="under">The line is a separate, longer count: loans worth under $${WEAK} for each $100 that the funds paid for them.</small></div><button class="bt" data-tab="history">See ${Math.round(H.quarters.length / 4)} Years</button></section>`;
    }
    const heat = (value) => Math.round(Math.min(1, Math.max(0, (value - 1) / 13)) * 52 + 6);
    function industries() {
        const all = [...M.industries].sort((a, b) => b[2] - a[2]), rich = [...all].sort((a, b) => b[4] - a[4])[0], [top] = all, few = phone() && !P.every;
        return `<section class="c"><h2>Where Are the Weak Loans?</h2><p>Of 100 companies, how many have a weak loan now, and how many had one a year ago. ${safe(top[0])} has the most.${rich === top ? "" : ` ${safe(rich[0])} has the most money, and ${Math.round(rich[2]) === Math.round(rich[3]) ? `stayed at ${Math.round(rich[2])}` : `went from ${Math.round(rich[3])} to ${Math.round(rich[2])}`}.`} Funds name the industry of ${Math.round(M.known * 100)} in 100 companies.</p>
<div class="tl">${(few ? all.slice(0, 8) : all).map(([name, count, now, then, billions]) => `<button data-kind="${safe(name)}" style="--s:${heat(now)}%"><span>${safe(name)}<small>${number(count)} companies, $${billions}B</small></span><span><b>${Math.round(now)}</b><span>${Math.round(now) === Math.round(then) ? "same" : `was ${Math.round(then)}`}</span></span></button>`).join("")}</div>${few ? `<button class="bt" data-every>All ${all.length} Industries</button>` : ""}${key(["few", "Few weak loans"], ["many", "Many"], ["", "Press one to see its loans"])}</section>`;
    }
    function size() {
        const loans = Object.entries(M.size), [day, now] = loans.at(-1), ago = M.size[`${+day.slice(0, 4) - 1}${day.slice(4)}`], ends = Object.entries(M.equity.size).filter(([one]) => one.slice(5, 7) === "12"), [end, held] = ends.at(-1), counts = M.rounds.count, year = yearOf(counts), top = bestYear(counts), grew = (a, b) => Math.round((a / b - 1) * 100);
        const mark = (change, words) => `<span class="pill ${change < 0 ? "r" : "g"}">${change < 0 ? "−" : "+"}${Math.abs(change)}% ${words}</span>`;
        return `<section class="c rest"><h2>How Big Is It?</h2><div><div class="n"><span>Private loans</span>${ago ? mark(grew(now, ago), "in a year") : ""}</div><b>${big(now)}</b>${area(loans.map((one) => one[1]), "gn")}</div><div><div class="n"><span>Private equity: funds that buy whole companies</span>${mark(grew(held, ends.at(-2)[1]), `in ${end.slice(0, 4)}`)}</div><b>${big(held)}</b>${columns(ends.map((one) => one[1]), "gn")}</div><div><div class="n"><span>Startups raising money</span>${year >= top ? '<span class="pill g">its best year</span>' : mark(grew(year, top), "from its best")}</div><b>${number(year)} times</b><small> in 12 months</small>${columns(counts, "rd")}</div><button class="bt" data-tab="equity">See Who Raises Money</button></section>`;
    }
    const bigPicture = () => `${opening()}<div class="two">${moneyOut()}${looksWeak()}</div><div class="map">${industries()}${size()}</div><p class="end"><b>Loan values are of ${quarterName(last)}, the newest that most funds have reported.</b> Funds report every three months, and these findings are then counted again. A different value is not a wrong value, and a weak loan can still be paid back. Counted by BullArrow from the funds’ reports to the SEC and from the Federal Reserve. Not investment advice.</p>`;

    // ---------------------------------------------------------------- Loans
    const search = (name, words, value) => `<input class="in" type="search" data-ask="${name}" placeholder="${words}" aria-label="${words}" value="${safe(value)}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" maxlength="60">`;
    const hits = (one, text) => `${one.name} ${one.legal ?? ""} ${one.ticker ?? ""}`.toLowerCase().includes(text.trim().toLowerCase());
    function pool() {
        if (P.ask.trim()) return [...C, ...(alone ?? [])].filter((one) => hits(one, P.ask));
        const from = P.pick === "one" ? alone ?? [] : C.filter(fits[P.pick]);
        return P.kind ? from.filter((one) => one.i === P.kind) : from;
    }
    const countOf = Object.fromEntries(Object.entries(fits).map(([name, rule]) => [name, C.filter(rule).length]));
    const addressOf = (one) => (one.alone ? { company: one.id } : { loan: one.id });
    function loanList(rows, chosen) {
        const head = `<div class="fl">${search("loans", "Company, like New Relic", P.ask)}<div class="pl" role="group" aria-label="Which loans">${PICKS.filter(([name]) => name !== "one" || data.companies).map(([name, words]) => `<button data-pick="${name}" aria-pressed="${!P.ask && P.pick === name}">${words}${countOf[name] === undefined ? "" : ` <small>${number(countOf[name])}</small>`}</button>`).join("")}</div><label class="se"><select data-kinds aria-label="Industry"><option value="">All industries</option>${kinds.map((one) => `<option${one === P.kind ? " selected" : ""}>${safe(one)}</option>`).join("")}</select></label></div><div class="hdr"><span>Company</span><span>Worth per $100</span><span>In 3 Months</span><span>Lenders Apart</span></div>`;
        const list = rows.slice(0, P.shown).map((one) => `<button class="rw${one === chosen ? " on" : ""}" ${goes(addressOf(one))}><span><b>${safe(one.name)}</b><small>${one.i ? `${safe(one.i)}, ` : ""}${money(one.par)}</small></span><span>${worth(one.middle)}</span><span class="${one.change >= .5 ? "up" : one.change !== null && one.change <= -.5 ? "dn" : ""}">${dollarsMoved(one.change)}</span><span>${one.alone ? '<small>–</small>' : per(one.gap)}</span></button>`).join("");
        const waits = (P.ask.trim() || P.pick === "one") && !alone && data.companies ? '<p class="empty">Looking through the other companies …</p>' : "";
        return [head, `${list || (waits ? "" : `<p class="empty">${P.ask ? `No fund here lends to a company called “${safe(P.ask)}”. Funds often use the legal name of a parent company.` : "No company fits both choices."} <button class="link" data-clear>Show All</button></p>`)}${waits}${more(P.shown, rows.length, "loans")}<p class="note">${P.pick === "one" && !P.ask ? "Only one lender states these loans, or the terms differ, so there is no second value to hold beside it." : `Companies with a loan that at least two lenders state, so the values can be compared. The value is the middle one of its lenders. Each stands once, with its largest loan. “In 3 Months” is the middle of the lenders’ own changes.`}</p>`];
    }
    // What followed after such a gap. Counted in private_loans.py
    function afterGap(loan) {
        const { same, two, far } = D.cuts, kind = followed(loan), [low, high] = range(far), top = loan.lines[0];
        const own = { far: `That is the case here: ${safe(top.who)} is ${per(loan.above)} above the middle of the others.`, two: `Here ${safe(top.who)} is ${per(loan.above)} above the middle of the others. That is the middle group.`, same: "Here the highest value is close to the middle of the others.", between: `Here ${safe(top.who)} is ${per(loan.above)} above the middle of the others, which is between the last two groups.`, low: `Here no lender still says $${HIGH} or more, so this count doesn’t fit it.` }[kind];
        return `<h3>When One Lender Is Far Higher, a Cut Follows More Often</h3><div class="od"><b>${part(far)}</b><div>${dots(part(far))}<small>in 100 were cut after a gap of $${FAR} or more</small></div></div><div class="od"><b>${part(two)}</b><div>${dots(part(two))}<small>in 100 after a gap of $${TWO} to $${FAR}</small></div></div><div class="od"><b>${part(same)}</b><div>${dots(part(same))}<small>in 100 where lenders agreed</small></div></div><p>${own}</p><p><small>Counted: values of $${HIGH} or more that were cut by $${FAR} or more within a year: ${far[0]} of ${far[1]}, ${two[0]} of ${two[1]}, and ${same[0]} of ${number(same[1])}. With only ${far[1]} cases, the true figure may be ${low} to ${high} in 100. Most of the difference came after September 2024. It is no forecast for this loan.</small></p>`;
    }
    const counting = `<details><summary>How We Count</summary><p><b>Worth per $100:</b> what a lender says the loan is worth today, for each $100 lent. Funds of one manager count once, by their middle value.</p><p><b>Same loan:</b> the company, the interest margin and the place in line must match. We compared 45 loans with the funds’ original reports, and they matched. A few others may still be wrong.</p><p><b>Left out:</b> loans in other currencies, credit lines, loans paid out later, very small ones, and values more than $30 apart, which were slips in every case that we read.</p></details>`;
    const limit = "<h3>What This Doesn’t Show</h3><p>Whether the company still pays its interest. A lower value is the lender’s own opinion, not a loss yet. A different value is not a wrong value: lenders can know different things.</p>";
    function loanPart(loan) {
        const top = loan.lines[0], low = loan.lines.at(-1), kin = named.get(loan.name).filter((one) => one !== loan), own = holders(loan), proof = own.find((one) => one.fund.t) ?? own[0];
        const title = loan.gap >= FAR || loan.gap >= NEAR ? `We can compare ${spoken(loan.count)} lenders of this loan. ${safe(top.who)} says ${per(loan.high)}, ${safe(low.who)} says ${per(loan.low)}.` : `All ${spoken(loan.count)} lenders say about the same: ${per(loan.middle)} for each $100 lent.`;
        const middle = `<button class="back" ${goes({ view: "loans" })}>← All Loans</button><div class="hd">${tile(loan.name)}<div><h2>${safe(loan.name)}</h2><small>${loan.legal ? `Listed as ${safe(loan.legal)}. ` : ""}${loan.i ? safe(loan.i) : "Industry not stated by the funds"}</small></div><button class="bt" data-file>↓ Excel</button></div><p class="ans">${title}</p>
<dl class="kp"><div><dt>Middle value</dt><dd>${per(loan.middle)}</dd></div><div><dt>Interest a year</dt><dd>${loan.rate ? `${loan.rate.toFixed(1)}%` : "Not stated"}</dd></div><div><dt>Lent by these funds</dt><dd>${money(loan.par)}</dd></div><div><dt>To be paid back by</dt><dd>${loan.end ? quarterName(loan.end) : "Dates differ"}</dd></div></dl>
<div class="ch"><b>What Each Lender Says $100 Is Worth</b>${loan.lines[0].v.length > YEAR + 1 ? `<span class="tog" role="group" aria-label="Time"><button data-long="" aria-pressed="${!P.long}">1 Year</button><button data-long="1" aria-pressed="${!!P.long}">Since ${quarterName(Q[loan.from])}</button></span>` : ""}</div>${fan(loan, { who: P.who, tall: phone() ? 300 : 320, year: !P.long })}${colors(loan)}${P.who ? `<p class="tell">${aboutLender(loan, P.who)}</p>` : ""}
<table class="tb"><thead><tr><th>Lender</th><th>Worth</th><th>${quarterName(before).slice(0, 3)}</th><th>A Year Ago</th><th>Listed Funds</th></tr></thead><tbody>${loan.lines.map((line) => `<tr><td><b>${safe(line.who)}</b></td><td>${worth(line.v.at(-1), true)}</td><td>${line.v.at(-2) == null ? "–" : per(line.v.at(-2))}</td><td>${line.v.at(-1 - YEAR) == null ? "–" : per(line.v.at(-1 - YEAR))}</td><td>${own.filter((one) => one.fund.t && one.fund.m === line.m).map((one) => stock(one.fund.t)).join(" ") || "–"}</td></tr>`).join("")}</tbody></table>${kin.length ? `<h3>Other Loans of This Company</h3><div class="bts">${kin.map((one) => `<button class="bt" ${goes({ loan: one.id })}>${money(one.par)} at ${per(one.middle)}</button>`).join("")}</div>` : ""}`;
        const side = `${afterGap(loan)}${proof ? `<h3>Check One Value Yourself</h3><div class="sum"><div><span>${safe(proof.fund.n)} lent</span><span>$${proof.par.toFixed(1)}M</span></div><div><span>It says the loan is worth</span><span>about $${((proof.par * proof.value) / 100).toFixed(1)}M</span></div><div><span>Worth per $100</span><span>${per(proof.value)}</span></div></div><div class="bts">${outside(report(proof.fund.report), "Open Its Report")}</div><p><small>${loan.legal ? `Look for “${safe(loan.legal)}” in it. ` : ""}Small parts of the same loan can stand on their own lines.</small></p>` : ""}<h3>Why It Is the Same Loan</h3><p>Same company, ${(loan.sp / 100).toFixed(2)} points above the base rate, ${loan.rank === 1 ? "first in line to be paid back" : "the same place in line"}${loan.end ? ", same end date" : ""}.</p>${limit}${counting}`;
        return [middle, side];
    }
    function alonePart(one) {
        const middle = `<button class="back" ${goes({ view: "loans" })}>← All Loans</button><div class="hd">${tile(one.name)}<div><h2>${safe(one.name)}</h2><small>${one.legal ? `Listed as ${safe(one.legal)}. ` : ""}${one.i ? safe(one.i) : "Industry not stated by the funds"}</small></div></div><p class="ans">${one.count > 1 ? `${capital(spoken(one.count))} lenders state loans with different terms: in the middle ${per(one.middle)} for each $100 lent.` : `Its only lender here says ${per(one.middle)} for each $100 lent.`}</p>
<dl class="kp k3"><div><dt>Value</dt><dd>${per(one.middle)}</dd></div><div><dt>In 3 months</dt><dd>${one.change === null ? "New" : dollarsMoved(one.change)}</dd></div><div><dt>Lent by these funds</dt><dd>${money(one.par)}</dd></div></dl><p>${one.count > 1 ? "Because the terms differ, the values can’t be held side by side." : "No second lender states this loan, so there is nothing to hold beside this value."} ${one.middle < WEAK ? `It counts as weak, because it is under $${WEAK}.` : `It doesn’t count as weak, because it isn’t under $${WEAK}.`}</p>`;
        return [middle, `<h3>Check It Yourself</h3><p>${safe(one.fund)} ${one.count > 1 ? "lent the most" : "lent the money"}. Look for “${safe(one.legal || one.name)}” in its list of loans.</p><div class="bts">${outside(report(one.report), "Open Its Report")}</div>${limit}${counting}`];
    }
    const first = (rows) => (P.pick === "all" && !P.kind && !P.ask.trim() ? FOUND[0] ?? rows[0] : rows[0]); // without a choice, the loan that the page opens with
    function loansTab() {
        const rows = pool(), asked = S.company ? alone?.find((one) => one.id === S.company) : byId.get(S.loan);
        if ((S.company || P.pick === "one" || P.ask.trim()) && !alone) others().then(() => S.tab === "loans" && draw()).catch(() => {});
        const chosen = asked ?? (S.deep ? null : first(rows)), parts = !chosen ? [S.company && !alone ? '<p class="empty">Loading this company …</p>' : `<p class="empty">${S.deep ? "This loan isn’t in the newest lists any more. It may have been repaid, sold or changed." : "Choose a company."} <button class="link" ${goes({ view: "loans" })}>All Loans</button></p>`, ""] : chosen.alone ? alonePart(chosen) : loanPart(chosen);
        return [...loanList(rows, chosen), ...parts];
    }

    // ---------------------------------------------------------------- Funds
    const weakTag = (value) => (value === null ? "–" : `<span class="v ${value >= 12 ? "r" : value >= 6 ? "a" : "g"}">${Math.round(value)}</span>`), percent = (value) => `<span class="${value >= .05 ? "up" : value <= -.05 ? "dn" : ""}">${signed(value)}%</span>`;
    const FUNDS = { all: ["All", () => true], stock: ["On the Stock Market", (fund) => fund.ticker], other: ["With Others’ Values", (fund) => fund.ticker && fund.other !== null], mine: ["★ My Funds", (fund) => mine.includes(fund.key)] };
    function fundList(chosen) {
        const asked = P.fundAsk.trim(), rows = F.filter((fund) => (asked ? hits(fund, asked) : FUNDS[P.funds][1](fund))), other = P.funds === "other" && !asked;
        if (other) rows.sort((a, b) => Math.abs(b.other) - Math.abs(a.other));
        const head = `<div class="fl">${search("funds", "Fund or ticker, like ARCC", P.fundAsk)}<div class="pl" role="group" aria-label="Which funds">${Object.entries(FUNDS).map(([name, [words, rule]]) => `<button data-funds="${name}" aria-pressed="${!asked && P.funds === name}">${words} <small>${F.filter(rule).length}</small></button>`).join("")}</div></div><div class="hdr"><span>Fund</span><span>Loans We Follow</span><span>Weak of 100</span><span>${other ? "With Others’ Values" : "In 3 Months"}</span></div>`;
        const list = rows.slice(0, P.fundShown).map((fund) => `<button class="rw${fund === chosen ? " on" : ""}" ${goes({ fund: fund.id })}><span><b>${safe(fund.name)}</b><small>${fund.ticker || "Not on the stock market"}</small></span><span>${money(fund.worth)}</span><span>${weakTag(fund.now)}</span><span>${other ? percent(fund.other) : fund.change === null ? "–" : percent(fund.change)}</span></button>`).join("");
        const none = P.funds === "mine" && !asked ? `<div class="empty"><p><b>Keep your own funds here.</b> Press ☆ My Funds on any fund, or start with one of these. Your choice stays on this device.</p><div class="bts">${POPULAR.filter((ticker) => listed.some((fund) => fund.ticker === ticker)).map((ticker) => `<button class="bt" data-follow="${ticker}">☆ ${ticker}</button>`).join("")}</div></div>` : `<p class="empty">No fund of this name files a list of its loans with the SEC. <button class="link" data-clear>Show All</button></p>`;
        return [head, `${list || none}${more(P.fundShown, rows.length, "funds")}<p class="note">${other ? "How much a fund’s own assets would change if each of its loans stood at the middle value of the other lenders. Only loans that others hold too." : "Funds that list their loans at the SEC. “In 3 Months” is how the value of its own loans changed."}</p>`];
    }
    const sideOf = (rows, kind) => (rows.length ? rows.map(([name, , margin, a, b, much]) => { const loan = L.find((one) => one.n === name && one.sp === margin) ?? [...C, ...(alone ?? [])].find((one) => [one.n, one.name, one.legal].some((other) => other?.toLowerCase() === name.toLowerCase())); return `<div class="mv"><span>${loan ? `<button class="link" ${goes(addressOf(loan))}>${safe(loan.name)}</button>` : `<b>${safe(shown.get(name) ?? name)}</b>`}<small>${per(a)} to ${per(b)} per $100</small></span><span class="pill ${kind}">${much < 0 ? "−" : "+"}$${Math.abs(much).toFixed(1)}M</span></div>`; }).join("") : '<p class="m">None.</p>');
    function weakLine(fund) {
        const small = phone(), wide = small ? 340 : 600, tall_ = 150, values = fund.weak, top = Math.max(12, ...values.filter((value) => value !== null), ...typical) * 1.08, right = wide - 46, x = (at) => 28 + (at * (right - 28)) / (Q.length - 1), y = (value) => tall_ - 24 - (value * (tall_ - 38)) / top, tick = top > 30 ? 20 : top > 15 ? 10 : 5, ticks = [];
        for (let at = 0; at < top; at += tick) ticks.push(at);
        let path = "", open_ = false;
        values.forEach((value, at) => { if (value === null) { open_ = false; return; } path += `${open_ ? "L" : "M"}${x(at).toFixed(1)} ${y(value).toFixed(1)}`; open_ = true; });
        return plot(wide, tall_, "fund", Q.length, 28, right, `${grid(ticks, 28, right, y)}<polyline class="gray" points="${typical.map((value, at) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(" ")}"/><path class="red" d="${path}"/>${fund.now === null ? "" : `<circle class="red" cx="${right}" cy="${y(fund.now)}" r="5.5"/><text class="k" x="${right + 10}" y="${y(fund.now) + 4}">${Math.round(fund.now)}</text>`}${Q.map((day, at) => (day.slice(5, 7) === "12" && at < Q.length - 1 ? `<text x="${x(at + .5)}" y="${tall_ - 3}" text-anchor="middle">${+day.slice(0, 4) + 1}</text>` : "")).join("")}`, `Companies with a weak loan in ${fund.name}, of 100`);
    }
    function besides(fund) { // its loans beside the other lenders, the furthest apart first
        const rows = fund.pair.rows.map(([at, value, others_, par]) => ({ loan: L[at], value, others: others_, par, gap: tenth(value - others_) })).sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap) || b.par - a.par), low = rows.filter((one) => one.gap <= -NEAR).length, up = rows.filter((one) => one.gap >= NEAR).length;
        return `<h3>Loan by Loan</h3><p>${number(rows.length)} of its loans stand in other funds too. It values ${low} lower, ${up} higher and ${rows.length - low - up} about the same.</p><table class="tb"><thead><tr><th>Company</th><th>It Says</th><th>Others Say</th><th>Apart</th></tr></thead><tbody>${rows.slice(0, P.rows).map((one) => `<tr><td><button class="link" ${goes({ loan: one.loan.id })}>${safe(one.loan.name)}</button></td><td>${worth(one.value, true)}</td><td>${per(one.others)}</td><td>${Math.abs(one.gap) < .05 ? "same" : `${one.gap < 0 ? "−" : "+"}$${Math.abs(one.gap).toFixed(1)}0`}</td></tr>`).join("")}</tbody></table>${more(P.rows, rows.length, "rows")}`;
    }
    function fundPart(fund) {
        const check = checked(fund), pair = fund.pair, year = fund.weak.at(-1 - YEAR), now = fund.now, usual = Math.round(typical.at(-1)), follows = mine.includes(fund.key), share = fund.ticker && pair?.share && fund.other !== null ? (pair.share * fund.other) / 100 : null, price = data.prices?.[fund.ticker], view = check ? P.view || "loans" : "";
        const head = `<button class="back" ${goes({ view: "funds" })}>← All Funds</button><div class="hd">${logo(fund.ticker, fund.name)}<div><h2>${safe(fund.name)}</h2><small>${fund.ticker ? `${stock(fund.ticker)} You can buy it like a stock` : "Sold through advisers, not on the stock market"}</small></div><button class="bt${follows ? " dark" : ""}" data-follow="${safe(fund.key)}" aria-pressed="${follows}">${follows ? "★" : "☆"} My Funds</button></div>${check ? `<div class="vw" role="group" aria-label="Parts of this fund"><button data-view="loans" aria-pressed="${view === "loans"}">Its Loans</button><button data-view="money" aria-pressed="${view === "money"}">Your Money</button></div>` : ""}`;
        const loans = `<p class="ans">${now === null ? "It has too few loans to count weak ones." : `${Math.round(now)} in 100 of its companies have a weak loan${year === null ? "" : Math.round(year) === Math.round(now) ? ", the same as a year ago" : `, ${now > year ? "up" : "down"} from ${Math.round(year)} a year ago`}. In the typical fund it is ${usual}.`}</p>
<dl class="kp"><div><dt>Its loans, in 3 months</dt><dd>${fund.change === null ? "New here" : `${signed(fund.change)}%`}</dd></div><div><dt>Values it cut</dt><dd>${fund.cut} <small>of ${fund.loans}</small></dd></div><div><dt>Values it raised</dt><dd>${fund.up} <small>of ${fund.loans}</small></dd></div><div><dt>${share === null ? "Companies" : "With others’ values"}</dt><dd>${share === null ? fund.held : `${share < 0 ? "−" : "+"}$${Math.abs(share).toFixed(2)} <small>a share</small>`}</dd></div></dl>
${fund.change === null ? "" : `<div class="sd"><div><h3>Lost the Most</h3>${sideOf(fund.tops[0], "r")}</div><div><h3>Gained the Most</h3>${sideOf(fund.tops[1], "g")}</div></div>`}${now === null ? "" : `<h3>Companies With a Weak Loan, of 100</h3>${weakLine(fund)}${key(["r", fund.ticker || "This fund"], ["gray", "The typical fund"])}`}${pair ? besides(fund) : ""}`;
        const out = fund.ticker ? `<p>Yes, by selling the shares at the market’s price. It can be above or below what the fund says they are worth.</p>${price && pair?.share ? `<div class="sum"><div><span>Price, ${MONTH[+data.priceDay.slice(5, 7) - 1]} ${+data.priceDay.slice(8)}</span><span>$${price.toFixed(2)}</span></div><div><span>The fund’s own value, ${quarterName(last)}</span><span>$${pair.share.toFixed(2)}</span></div><div><span>The price is</span><span>${Math.abs((price / pair.share - 1) * 100).toFixed(0)}% ${price < pair.share ? "lower" : "higher"}</span></div></div>` : ""}` : check ? `<p>Only when the fund buys shares back, four times a year.${check.rounds.filter((round) => paidOf(round) < 100).length > 1 ? ` In the last ${spoken(check.rounds.filter((round) => paidOf(round) < 100).length)} rounds people asked for more than it paid.` : ""}</p>${roundsOf(check)}<p><small>Paid of each $100 asked for.</small></p><div class="bts"><button class="bt dark" data-view="money">Count It With My Amount</button></div>` : "<p>Only when the fund buys shares back, often up to a limit each quarter. We haven’t read this fund’s rounds yet.</p>";
        const near = compared.filter((one) => Math.abs(one.other) < 1).length;
        const side = `<h3>Can You Get Your Money Out?</h3>${out}<h3>If It Used Other Lenders’ Values</h3><p>${share === null ? `${fund.ticker ? "It doesn’t state what we need to count this." : "Its shares aren’t listed, so we don’t turn the difference into dollars a share."}` : `A share would be worth $${Math.abs(share).toFixed(2)} ${share < 0 ? "less" : "more"}, or ${Math.abs(fund.other).toFixed(1)}%. For ${near} of ${compared.length} listed funds it is under 1%.`} Only loans with two or more lenders count.</p>${pair ? `<h3>Check It Yourself</h3><div class="bts">${outside(report(pair.report), "List of Its Loans")}</div>` : ""}<h3>What This Doesn’t Show</h3><p>Dividends, and loans that stopped paying interest. The values are the fund’s own.</p>`;
        return [`${head}${view === "money" ? '<div id="money"></div>' : loans}`, side];
    }
    function fundsTab() {
        const chosen = F.find((fund) => fund.id === S.fund) ?? (S.deep ? null : mine.length ? F.find((fund) => fund.key === mine[0]) : F.find((fund) => fund.ticker === POPULAR[0]) ?? F[0]);
        return [...fundList(chosen), ...(chosen ? fundPart(chosen) : ['<p class="empty">This fund isn’t in the newest lists.</p>', ""])];
    }
    // The owner's money in a fund that isn't listed, with their own amount. It is drawn as on the page before, by private_fund_check.js, with that page's look
    function drawMoney() {
        const spot = $("#money"), fund = F.find((one) => one.id === S.fund);
        if (!spot || !fund || spot.shadowRoot) return;
        const inside = spot.attachShadow({ mode: "open" });
        inside.innerHTML = '<div class="pl"><div class="pl-fund" style="min-height:0"></div></div>';
        for (const style of document.querySelectorAll("style")) if (/\.pf-ask|\.pl-pills/.test(style.textContent)) inside.prepend(style.cloneNode(true));
        inside.append(Object.assign(document.createElement("style"), { textContent: ":host {display: block;} .pl {min-height: 0 !important;} .pf-tabs {display: none !important;}" }));
        moneyCheck(checked(fund), inside);
    }

    // ---------------------------------------------------------------- Equity and Startups
    function bars(values, days, tall_, kind, label) {
        const wide = phone() ? 330 : 600, most = Math.max(...values), each = (wide - 34) / values.length, high = (value) => (value / most) * (tall_ - 42), top = values.indexOf(most);
        return plot(wide, tall_, kind, values.length, each / 2, each * (values.length - .5), values.map((value, at) => `<rect class="${at === top || at === values.length - 1 ? "s" : ""}" x="${(at * each).toFixed(1)}" y="${(tall_ - 20 - high(value)).toFixed(1)}" width="${(each - 2).toFixed(1)}" height="${high(value).toFixed(1)}" rx="2"/>${at === top || at === values.length - 1 ? `<text class="k" x="${at * each + each / 2}" y="${tall_ - 26 - high(value)}" text-anchor="middle">${value}</text>` : ""}${days[at].slice(5, 7) === "03" && +days[at].slice(0, 4) % 2 === 0 ? `<text x="${at * each}" y="${tall_ - 3}">${days[at].slice(0, 4)}</text>` : ""}`).join(""), label);
    }
    function equityTab() {
        const e = M.equity, r = M.rounds, ends = Object.entries(e.size).filter(([day]) => day.slice(5, 7) === "12"), year = +ends.at(-1)[0].slice(0, 4), grew = (one) => Math.round((e.size[`${one}-12-31`] / e.size[`${one - 1}-12-31`] - 1) * 100), most = Math.max(...ends.map((one) => one[1])), owners = e.owners.slice(0, 7), rest = 100 - owners.reduce((sum, one) => sum + one[1], 0);
        const count = yearOf(r.count), best = bestYear(r.count), less = Math.round((1 - count / best) * 100), low = Math.min(...r.large.slice(r.large.indexOf(Math.max(...r.large)))), [first, second] = r.top, times = first[1] / second[1], raised = yearOf(e.count), ago = yearBefore(e.count);
        return `<div class="two"><section class="c"><h2>Private Equity Grew ${grew(year)}% in ${year}</h2><p>These funds buy companies, often whole ones, and try to sell them for more later. They held ${big(ends.at(-1)[1])} at the end of ${year}. Growth was ${grew(2021)}% in 2021 and only ${grew(2022)}% in 2022, when interest rates rose.</p><svg class="green" viewBox="0 0 600 210" role="img" aria-label="Held by private equity funds at the end of each year">${ends.map(([day, value], at) => { const wide = 600 / ends.length, high = (value / most) * 150, end = at === ends.length - 1; return `<rect class="${end ? "s" : ""}" x="${at * wide}" y="${180 - high}" width="${wide - 8}" height="${high}" rx="5"/><text x="${at * wide + wide / 2 - 4}" y="200" text-anchor="middle">${phone() && at % 2 ? "" : phone() ? `’${day.slice(2, 4)}` : day.slice(0, 4)}</text>${at % 4 === 0 || end ? `<text class="k" x="${at * wide + wide / 2 - 4}" y="${173 - high}" text-anchor="middle">${(value / 1000).toFixed(1)}</text>` : ""}`; }).join("")}</svg><small>Trillions of dollars at the end of each year. SEC, Form PF.</small>
<h3>Whose Money Is It?</h3><div class="ow">${owners.map((one, at) => `<i class="o${at}" style="flex:${one[1]}"></i>`).join("")}<i class="rest_" style="flex:${rest}"></i></div>${key(...owners.map((one, at) => [`o${at}`, `${safe(one[0])} ${one[1]}%`]), ["rest_", `All others, or not said ${rest}%`])}</section>
<section class="c"><h2>${less > 0 ? `Startups Raise Money ${less}% Less Often Than at Their Best` : "Startups Raise Money More Often Than Ever"}</h2><p>Young technology and health companies raised $1 million or more ${number(count)} times in 12 months. Rounds of $100 million or more are at ${r.large.at(-1)} a quarter, after ${low} at the lowest and ${Math.max(...r.large)} at the peak.</p><h3>Rounds a Quarter</h3>${bars(r.count, r.quarters, phone() ? 130 : 200, "rounds", "Startup rounds a quarter")}<h3>Only Those of $100 Million or More</h3>${bars(r.large, r.quarters, phone() ? 110 : 140, "larges", "Startup rounds of $100 million or more a quarter")}</section></div>
<div class="two"><section class="c"><h2>Largest Funds Raising Money</h2><p>${number(raised)} new funds reported their first $10 million or more in 12 months. In the best 12 months before these it was ${number(ago)}. The newest quarter brought ${e.count.at(-1)}, the one before it ${e.count.at(-2)}.</p><div class="lis">${e.top.slice(0, 8).map(([name, sold, , path, does, ticker]) => `<div class="li">${logo(ticker, name)}<span><a href="${report(path)}" target="_blank" rel="noopener noreferrer">${safe(name)}</a><small>${safe(does)}${ticker ? `, manager is ${stock(ticker)}` : ""}</small></span><b>${money(sold)}</b></div>`).join("")}</div><small>Promised so far, newest notice to the SEC since ${quarterName(e.quarters.at(-5))}. Each name opens it.</small></section>
<section class="c"><h2>Largest Startup Rounds, ${span(r.quarters.at(-1))}</h2><p>${safe(neat(first[0]))} ${times >= 2 ? "alone " : ""}raised ${big(first[1] / 1000)}${times >= 1.5 ? `, ${times.toFixed(1).replace(/\.0$/, "")} times as much as the next` : ""}.</p><div class="lis">${r.top.slice(0, 8).map(([name, sold, , path, does]) => `<div class="li">${tile(neat(name))}<span><a href="${report(path)}" target="_blank" rel="noopener noreferrer">${safe(neat(name))}</a><small>${safe(does)}</small></span><b>${money(sold)}</b></div>`).join("")}</div><small>First notices (Form D) to the SEC. A notice says what was sold by that day, so a whole round can be larger.</small></section></div><p class="end">No official source shows what these funds earn or what their companies are sold for. Some startups send no notice: we found none from OpenAI or Anthropic. An amount in a notice is the company’s own.</p>`;
    }
    const span = (day) => `${["January to March", "April to June", "July to September", "October to December"][Math.ceil(+day.slice(5, 7) / 3) - 1]} ${day.slice(0, 4)}`;

    // ---------------------------------------------------------------- History
    const spotOf = (day) => H.quarters.indexOf(day);
    function longView(full, upTo) {
        const small = phone(), wide = full ? (small ? 340 : 1280) : small ? 330 : 580, tall_ = full ? (small ? 240 : 300) : small ? 160 : 190, count = H.quarters.length, to = upTo ?? count - 1, left = full ? 30 : 4, right = wide - (full ? (small ? 34 : 120) : 14), top = Math.max(...H.weak) * (full ? 1.06 : 1.1), x = (at) => left + (at * (right - left)) / (count - 1), y = (value) => tall_ - 26 - (value * (tall_ - 56)) / top, line = (values) => values.slice(0, to + 1).map((value, at) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(" ");
        const marks = [["2009-03-31", "in March 2009"], ...(full ? [["2016-03-31", "after oil fell"]] : []), ["2020-03-31", "in March 2020"]].filter(([day]) => spotOf(day) >= 0 && spotOf(day) <= to);
        const inside = `${full ? [["2007-12-31", "2009-06-30"], ["2019-12-31", "2020-06-30"]].map(([a, b]) => `<rect class="slump" x="${x(spotOf(a))}" width="${x(spotOf(b)) - x(spotOf(a))}" y="14" height="${tall_ - 40}"/>`).join("") + grid([0, 10, 20, 30, 40], left, right, y) : ""}<polygon class="fill" points="${x(0)},${y(0)} ${line(H.weak)} ${x(to)},${y(0)}"/><polyline class="red" points="${line(H.weak)}"/>${full ? `<polyline class="fed" points="${line(H.fed)}"/>` : ""}${marks.map(([day, words]) => `<circle class="red" cx="${x(spotOf(day))}" cy="${y(H.weak[spotOf(day)])}" r="5"/><text class="k" x="${x(spotOf(day))}" y="${y(H.weak[spotOf(day)]) - 10}" text-anchor="middle">${Math.round(H.weak[spotOf(day)])}${small && full ? "" : ` ${full ? words : `in ${day.slice(0, 4)}`}`}</text>`).join("")}<circle class="ink" cx="${x(to)}" cy="${y(H.weak[to])}" r="6"/>${full ? `<text class="k" x="${x(to) + 10}" y="${y(H.weak[to]) - 4}">${Math.round(H.weak[to])}${small ? "" : " weak"}</text>${to === count - 1 && !small ? `<text x="${x(to) + 10}" y="${y(H.fed[to]) + 6}">${H.fed[to].toFixed(1)}% Fed’s rate</text>` : ""}` : to === count - 1 ? `<text class="k" x="${x(to)}" y="${y(H.weak[to]) - 11}" text-anchor="end">${Math.round(H.weak[to])} now</text>` : ""}${H.quarters.map((day, at) => (day.slice(5, 7) === "03" && +day.slice(0, 4) % (full && !small ? 4 : 6) === 2 ? `<text x="${x(at)}" y="${tall_ - 4}" text-anchor="middle">${day.slice(0, 4)}</text>` : "")).join("")}`;
        return plot(wide, tall_, "long", count, left, right, inside, `Loans worth less than $${WEAK} for each $100 paid, of 100, since 2004`);
    }
    function longPlay() {
        clearInterval(timer);
        let at = 0;
        timer = setInterval(() => {
            const spot = $("#long");
            if (!spot || !host.isConnected) { clearInterval(timer); return; }
            spot.innerHTML = longView(true, at);
            $("#when").textContent = quarterName(H.quarters[at]);
            if (++at >= H.quarters.length) clearInterval(timer);
        }, 70);
    }
    function cutChart() {
        const soft = M.cutSoft.slice(1), rest = M.cutRest.slice(1), small = phone(), wide = small ? 340 : 600, tall_ = 230, right = wide - (small ? 84 : 92), count = soft.length, top = Math.max(...soft, ...rest) * 1.08, x = (at) => 30 + (at * (right - 30)) / (count - 1), y = (value) => tall_ - 28 - (value * (tall_ - 50)) / top, points = (values) => values.map((value, at) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(" "), peak = M.peak.at - 1, ends = [soft.at(-1), rest.at(-1)], push = Math.abs(y(ends[0]) - y(ends[1])) < 18 ? (ends[0] < ends[1] ? 10 : -8) : 4;
        return plot(wide, tall_, "cuts", count, 30, right, `${grid([0, 20, 40, 60].filter((tick) => tick < top), 30, right, y)}<polyline class="gray" points="${points(rest)}"/><polyline class="red" points="${points(soft)}"/><circle class="red" cx="${x(peak)}" cy="${y(soft[peak])}" r="6"/><text class="k" x="${x(peak) - 10}" y="${y(soft[peak]) + 5}" text-anchor="end">${Math.round(soft[peak])} software</text><text x="${right + 8}" y="${y(ends[1]) + (push === 4 ? 4 : -push + 2)}">${Math.round(ends[1])} others</text><text class="k" x="${right + 8}" y="${y(ends[0]) + push}">${Math.round(ends[0])} software</text>${Q.slice(1).map((day, at) => (day.slice(5, 7) === "06" ? `<text x="${x(at)}" y="${tall_ - 4}" text-anchor="middle">${day.slice(0, 4)}</text>` : "")).join("")}`, "Companies whose loans were cut by $1 or more within three months, of 100");
    }
    function historyTab() {
        const at = M.peak.at, day = Q[at], rates = M.rate, top = Math.max(...rates), size_ = Object.entries(M.size);
        return `<section class="c"><div class="ch st"><div><h2>In Two Recessions, Far More Loans Turned Weak Than When Rates Rose</h2><p>Loans that funds valued below $${WEAK} for each $100 they paid, of 100.</p></div><button class="bt" data-years>▶ Play ${Math.round(H.quarters.length / 4)} Years</button></div><div id="long">${longView(true)}</div><div class="key"><span><i class="r"></i>Weak loans of 100</span><span><i class="blue"></i>The Fed’s interest rate, %</span><span><i class="slump"></i>Recession</span><b id="when">${quarterName(H.quarters.at(-1))}</b></div><div class="tg"><span>Typical interest a company pays: <b>${rates.at(-1).toFixed(1)}%</b>${top - rates.at(-1) >= .1 ? `, down from ${top.toFixed(1)}% in ${quarterName(Q[rates.indexOf(top)])}` : ""}</span><span>Private loans: <b>${big(size_[0][1])}</b> in ${size_[0][0].slice(0, 4)}, <b>${big(size_.at(-1)[1])}</b> now</span></div></section>
<div class="two"><section class="c"><h2>${span(day)}: Loans of ${Math.round(M.cutSoft[at])} in 100 Software Companies Were Cut</h2><p>A cut is $1 or more for each $100 within three months. Typically it was $${Math.abs(M.peak.typical).toFixed(1)}0. Of other companies it was ${Math.round(M.cutRest[at])} in 100.${day === "2026-03-31" ? " The likely reason is fear that AI takes over their work, says the Bank for International Settlements." : ""} In the newest quarter ${Math.round(M.cutSoft.at(-1))} in 100 were cut and ${Math.round(M.upSoft.at(-1))} raised.</p>${cutChart()}</section>
<section class="c"><h2>The Deeper the Cut in 2009, the Fewer Came Back</h2><p>Of 100 loans, how many were worth $97 or more when last seen, within three years.</p>${H.later.map(([name, back]) => `<div class="bk"><span>${safe(name)} in March 2009</span><b>${Math.round(back)}</b><div><i style="width:${back}%"></i></div></div>`).join("")}<small>${number(H.later.reduce((sum, one) => sum + one[2], 0))} loans of ${H.laterFunds} funds. A loan that left the lists was repaid, sold or written off. We don’t know which.</small></section></div><p class="end">Values from old reports that BullArrow read, and the SEC’s tables since 2022. In the long count a value is per $100 that the fund paid, elsewhere per $100 lent.</p>`;
    }
    const SAYS = {
        long: (at) => `<b>${quarterName(H.quarters[at])}</b>${Math.round(H.weak[at])} of 100 loans weak<br>The Fed’s rate ${H.fed[at].toFixed(1)}%`,
        cuts: (at) => `<b>${span(Q[at + 1])}</b>Software: ${Math.round(M.cutSoft[at + 1])} of 100 cut<br>Others: ${Math.round(M.cutRest[at + 1])}`,
        fund: (at) => { const fund = F.find((one) => one.id === S.fund) ?? fundNow; return `<b>${quarterName(Q[at])}</b>${safe(fund.ticker || "This fund")}: ${fund.weak[at] === null ? "not enough figures" : `${Math.round(fund.weak[at])} of 100`}<br>Typical fund: ${Math.round(typical[at])}`; },
        rounds: (at) => `<b>${span(M.rounds.quarters[at])}</b>${number(M.rounds.count[at])} rounds`, larges: (at) => `<b>${span(M.rounds.quarters[at])}</b>${M.rounds.large[at]} rounds of $100 million or more`,
    };
    let fundNow = F[0];

    // ---------------------------------------------------------------- drawing
    function put(where, html) { // only what changed, so that a list keeps its place and a field its text
        if (where.was === html) return;
        const held = root.activeElement, focus = held && where.contains(held) ? held.dataset.ask : null, caret = focus ? held.selectionStart : 0;
        where.was = html;
        where.innerHTML = html;
        if (focus) { const field = $(`[data-ask="${focus}"]`, where); field?.focus(); field?.setSelectionRange(caret, caret); }
    }
    function draw() {
        for (const button of root.querySelectorAll(".top [data-tab]")) { if (button.dataset.tab === S.tab) button.setAttribute("aria-current", "page"); else button.removeAttribute("aria-current"); }
        host.classList.toggle("deep", S.deep);
        const three = S.tab === "loans" || S.tab === "funds", kind = three ? "work" : "page";
        if (box.dataset.kind !== `${kind}-${S.tab}`) { box.dataset.kind = `${kind}-${S.tab}`; box.innerHTML = three ? '<div class="work"><div class="list"><div class="lh"></div><div class="sc"></div></div><div class="mid"></div><aside class="ev"></aside></div>' : '<div class="page"><div class="in1"></div></div>'; }
        if (three) {
            if (S.tab === "funds" && !alone) others().then(() => S.tab === "funds" && draw()).catch(() => {}); // so that every name here opens
            if (S.tab === "funds") fundNow = F.find((fund) => fund.id === S.fund) ?? (mine.length ? F.find((fund) => fund.key === mine[0]) : F.find((fund) => fund.ticker === POPULAR[0]) ?? F[0]);
            const parts = S.tab === "loans" ? loansTab() : fundsTab();
            [".lh", ".sc", ".mid", ".ev"].forEach((name, at) => put($(name, box), parts[at]));
            drawMoney();
        } else put($(".in1", box), { big: bigPicture, equity: equityTab, history: historyTab }[S.tab]());
        const loan = byId.get(S.loan), fund = F.find((one) => one.id === S.fund);
        document.title = loan ?? fund ? `${(loan ?? fund).name}: What Lenders Say It Is Worth | BullArrow` : "Private Market | BullArrow";
    }
    function file(loan) {
        const days = Q.slice(loan.from), rows = [["Lender", ...days], ...loan.lines.map((line) => [line.who, ...line.v.map((value) => value ?? "")])], head = [[loan.name, "Value per $100 lent, as each lender says", "BullArrow, from reports to the SEC"]];
        const text = `\ufeff${[...head, ...rows].map((row) => row.map((value) => `"${String(value).replace(/^([=+@-])/, "'$1").replace(/"/g, '""')}"`).join(",")).join("\r\n")}`; // a name that begins like a formula stays a name
        const its = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: `bullarrow-${loan.id}.csv` });
        its.click();
        setTimeout(() => URL.revokeObjectURL(its.href), 1000);
    }

    // ---------------------------------------------------------------- presses, typing and pointing
    const shownLoan = () => (S.tab === "loans" ? byId.get(S.loan) ?? first(pool()) : FOUND[P.at % FOUND.length]);
    function press(who) { clearInterval(timer); P.who = P.who === who ? null : who; draw(); if (S.tab === "big" && $("#fan")) { const loan = shownLoan(); $("#fan").innerHTML = fan(loan, { who: P.who, tall: tall() }); $("#tell").innerHTML = aboutLender(loan, P.who); } }
    on(root, "click", (event) => {
        const line = event.target.closest?.("[data-who]");
        if (line) { press(line.dataset.who); return; }
        const button = event.target.closest?.("button");
        if (!button) return;
        const its = button.dataset;
        if ("play" in its) { play(shownLoan()); return; }
        if ("years" in its) { longPlay(); return; }
        clearInterval(timer);
        if (its.go) { const deep = new URLSearchParams(its.go); go(its.go, !phone() && ((S.tab === "loans" && (deep.has("loan") || deep.has("company"))) || (S.tab === "funds" && deep.has("fund")))); return; }
        if (its.tab) { go(link(its.tab === "big" ? {} : { view: its.tab })); return; }
        if ("next" in its) { P.at++; P.who = null; draw(); if (phone()) host.scrollIntoView(); return; }
        if ("every" in its) { P.every = true; draw(); return; }
        if (its.kind) { Object.assign(P, { kind: its.kind, pick: "all", ask: "", shown: STEP }); go(link({ view: "loans" })); return; }
        if (its.pick) { Object.assign(P, { pick: its.pick, ask: "", shown: STEP }); choose("loans"); return; }
        if (its.funds) { Object.assign(P, { funds: its.funds, fundAsk: "", fundShown: STEP }); choose("funds"); return; }
        if ("clear" in its) { Object.assign(P, { pick: "all", kind: "", ask: "", shown: STEP, funds: "all", fundAsk: "", fundShown: STEP }); draw(); return; }
        if (its.more) { P[{ loans: "shown", funds: "fundShown", rows: "rows" }[its.more]] += STEP; draw(); return; }
        if (its.follow) { mine = mine.includes(its.follow) ? mine.filter((one) => one !== its.follow) : [its.follow, ...mine]; try { localStorage.setItem(KEPT, JSON.stringify(mine)); } catch { /* a browser that saves nothing */ } draw(); return; }
        if (its.view) { P.view = its.view; if (!S.fund) go(link({ fund: fundNow.id }), true); P.view = its.view; draw(); if (phone()) $(".vw", box)?.scrollIntoView(); else $(".mid", box).scrollTop = 0; return; }
        if ("long" in its) { P.long = its.long; draw(); return; }
        if ("file" in its) file(shownLoan());
    });
    const choose = (tab) => { if (S.deep && !phone()) go(link({ view: tab }), true); else draw(); $(".sc", box).scrollTop = 0; };
    on(root, "change", ({ target }) => { if ("kinds" in target.dataset) { Object.assign(P, { kind: target.value, ask: "", shown: STEP }); choose("loans"); } });
    let waits = 0;
    on(root, "input", ({ target }) => {
        const ask = target.dataset.ask;
        if (!ask) return;
        clearTimeout(waits);
        waits = setTimeout(() => { Object.assign(P, ask === "loans" ? { ask: target.value, kind: "", shown: STEP } : { fundAsk: target.value, fundShown: STEP }); choose(ask); }, 160);
    });
    on(root, "keydown", (event) => {
        const line = event.target.closest?.("[data-who]");
        if (line && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); const { who } = line.dataset; press(who); [...root.querySelectorAll('[role="button"][data-who]')].find((one) => one.dataset.who === who)?.focus(); return; }
        if (event.key === "Enter" && event.target.dataset?.ask) { event.preventDefault(); clearTimeout(waits); event.target.blur(); const first = event.target.dataset.ask === "loans" ? (P.ask = event.target.value, pool()[0]) : (P.fundAsk = event.target.value, F.find((fund) => hits(fund, P.fundAsk))); if (first) go(link(first.key ? { fund: first.id } : addressOf(first)), !phone()); }
    });
    const point = (event) => {
        const svg = event.target.closest?.("svg[data-says]");
        for (const tip of root.querySelectorAll(".tip:not([hidden])")) if (tip.previousElementSibling !== svg) { tip.hidden = true; $(".at", tip.previousElementSibling)?.setAttribute("hidden", ""); }
        if (!svg) return;
        const { says, count, left, right } = svg.dataset, edge = svg.getBoundingClientRect(), part_ = (event.clientX - edge.left) / edge.width, at = Math.max(0, Math.min(count - 1, Math.round(((part_ - left) / (right - left)) * (count - 1)))), x = +left + ((right - left) * at) / (count - 1), tip = svg.nextElementSibling, line = $(".at", svg);
        tip.innerHTML = SAYS[says](at);
        tip.hidden = false;
        tip.style.left = `${Math.max(0, Math.min(edge.width - tip.offsetWidth, x * edge.width - tip.offsetWidth / 2))}px`;
        line.removeAttribute("hidden");
        for (const end of ["x1", "x2"]) line.setAttribute(end, x * svg.viewBox.baseVal.width);
    };
    on(root, "pointermove", point);
    on(root, "pointerdown", point);
    on(host, "pointerleave", () => point({ target: host }));
    let narrow = phone();
    on(window, "resize", () => { if (phone() !== narrow) { narrow = phone(); clearInterval(timer); draw(); } });
    history.replaceState({ ...history.state, privatetool: true }, "");
    draw();
}
