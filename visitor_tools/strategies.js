// The Strategies page as a tool: Overview, Results, Holdings and Checks. Compare and Themes are pages of their own, and so is every strategy.
// All figures come from strategy_tool.py. Only the lines of the chart are put on a new start here, when other years are chosen.

const STYLES = "/* strategies.css */";
const TABS = [["overview", "Overview"], ["results", "Results"], ["holdings", "Holdings"], ["checks", "Checks"]];
const SHOWS = [["return", "Return a Year"], ["year", "Year by Year"], ["often", "How Often It Won"]];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const COUNTS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const MARKET = "SPY", NASDAQ = "QQQ", DOW = "DIA", MARKETS = [MARKET, NASDAQ];
const AMOUNT = 10000, DEEPEST = 0.52, MOST_LINES = 3, DEEPER = 10; // dollars at the start, the fall that fills its bar, lines beside the candles, points more than the S&P 500 that are marked red
const ASKS = ["Ahead up to 2018", "Ahead Since 2019", "Ahead After Higher Costs", "Ahead 1 or 2 Months Later", "Ahead From 2012 to 2017"]; // in the order of strategy_test.CHECKS
const FAILED = ["behind the S&amp;P 500 up to 2018", "behind the S&amp;P 500 since 2019", "not ahead after higher costs", "not ahead when trading later", "not clearly ahead from 2012 to 2017"];
const HEADS = ["Up to<br>2018", "Since<br>2019", "Higher<br>Costs", "Trading<br>Later", "2012 to<br>2017"], BRIEF = ["To 2018", "Since 2019", "Costs", "Later", "2012 –17"];
const MONEY = [1000, 2000, 3000, 4000, 5000, 6000, 8000, 10000, 12000, 15000, 20000, 30000, 40000, 60000, 80000, 120000, 200000, 400000], DOUBLES = [1250, 2500, 5000, 10000, 20000, 40000, 80000, 160000, 320000];

// ---------------------------------------------------------------- sums and words, which the tests run without a page

const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]).replaceAll("'", "’");
const word = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); // as fast_site/writing.py names the files of addresses
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const dayOf = (day, year = false) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8))}${year ? `, ${day.slice(0, 4)}` : ""}`;
const monthOf = (day) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${day.slice(0, 4)}`;
const dollars = (value) => `$${Math.round(value).toLocaleString("en-US")}`;
const thousands = (value) => `$${Number((value / 1000).toFixed(1))}k`;
const signed = (value) => { const whole = Math.round(Math.abs(value) * 100); return `${whole ? (value > 0 ? "+" : "−") : ""}${whole}%`; };
const points = (value) => `${value < 0 ? "−" : ""}${(Math.abs(value) * 100).toFixed(1)}%`;
const whole = (fall) => Math.round(Math.abs(fall.share) * 100), lost = (fall) => `−${whole(fall)}%`;
const count = (number) => COUNTS[number] ?? String(number);
const passed = (one) => one.ok.filter(Boolean).length;
const ahead = (one, market) => one.years.filter((value, at) => value > market.years[at]).length;

/** How long it took from one day to another, in words. */
function between(from, to) {
    const days = (Date.parse(to) - Date.parse(from)) / 864e5, weeks = Math.round(days / 7), months = Math.round(days / 30.44);
    return days < 70 ? `${count(weeks)} week${weeks === 1 ? "" : "s"}` : `${count(months)} months`;
}

/** The first of them passed the most checks, and among equals it earned the most. */
const best = (names, each) => names.slice().sort((a, b) => passed(each[b]) - passed(each[a]) || each[b].end - each[a].end);

/** The candles of a line: [open, close, highest, lowest], each opening where the one before closed. */
function candles(values, most) {
    const size = Math.max(1, (values.length - 1) / most), out = [];
    let before = values[0];
    for (let at = 0; at < Math.round((values.length - 1) / size); at += 1) {
        const some = values.slice(Math.round(at * size), Math.round((at + 1) * size) + 1), close = some[some.length - 1];
        out.push([before, close, Math.max(before, ...some), Math.min(before, ...some)]);
        before = close;
    }
    return out;
}

// ---------------------------------------------------------------- the page

export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".strategytool")) return;
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" });
    host.className = "strategytool";
    root.innerHTML = `<style>${STYLES}</style><header class="top"><h1>Strategies</h1><nav aria-label="Parts of Strategies">${TABS.map(([key, name]) => `<button data-tab="${key}">${name}</button>`).join("")}<a href="${data.compare}">Compare</a><a href="${data.themes}">Themes</a></nav></header><main><p class="empty">Loading the results …</p></main>`;
    parentElement.append(host);
    document.head.append(Object.assign(document.createElement("style"), { textContent: ".block-container:has(.strategytool) {max-width: none; padding: var(--bar-full) 0 0;} .block-container:has(.strategytool) .stVerticalBlock {gap: 0 !important;} .block-container:has(.strategytool) :is(#page, #page :has(.strategytool)) > :not(:has(.strategytool), [data-part], .strategytool) {display: none;} .block-container:has(.strategytool) .st-key-footer {padding-inline: 1rem; padding-bottom: 2rem;}" }));
    const begin = () => fetch(data.file).then((answer) => { if (!answer.ok) throw new Error(`${data.file}: ${answer.status}`); return answer.json(); }).then((figures) => tool(data, figures, host, root)).catch((error) => {
        console.error(error);
        root.querySelector("main").innerHTML = '<p class="empty">The results didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("main button").onclick = begin;
    });
    begin();
}

function tool(data, D, host, root) {
    const $ = (what, from = root) => from.querySelector(what), phone = () => innerWidth <= 800;
    const on = (place, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen, more)); place.addEventListener(name, listen, more); }; // ends with the page
    const kept = !data.locked || document.documentElement.dataset.account === "in" ? document.querySelector("[data-strategy-lists]")?.dataset.strategyLists : null;
    const member = kept ? JSON.parse(kept) : null; // worker.js sends the lists only to people with an account
    const E = D.each, OWN = D.own, SPY = E[MARKET], LAST = D.days.length - 1, TEN = OWN.length, ALL = D.tested.length, CHECKS = ASKS.length;
    const byMoney = OWN.slice().sort((a, b) => E[b].end - E[a].end), byChecks = best(OWN, E), ranked = [...OWN, ...MARKETS].sort((a, b) => E[b].end - E[a].end);
    const winners = D.years.map((_, at) => OWN.slice().sort((a, b) => E[b].years[at] - E[a].years[at])[0]), newest = D.years.length - 1;
    const going = D.days[LAST].slice(5) < "12-28" ? D.years[newest] : null; // a year that isn't over

    // ---------------------------------------------------------------- what is on the screen, which the address holds as well
    const fresh = () => ({ tab: "overview", pick: byChecks[0], show: "return", all: false, one: null, full: false });
    const S = { ...fresh(), span: "10Y", beside: [MARKET], year: newest };
    const named = (text) => OWN.find((name) => word(E[name].name) === text || word(name) === text);
    function address() {
        const asked = new URLSearchParams();
        if (S.tab !== "overview") asked.set("tab", S.tab);
        const of = S.tab === "checks" && S.one ? S.one : S.pick === byChecks[0] ? "" : E[S.pick].name;
        if (of) asked.set("of", word(of));
        if (S.tab === "results" && S.show !== "return") asked.set("show", S.show);
        if (S.tab === "checks" && S.all) asked.set("show", "all");
        return `${location.pathname}${asked.size ? `?${asked}` : ""}`;
    }
    function readAddress() {
        const asked = new URLSearchParams(location.search), tab = asked.get("tab"), of = asked.get("of"), show = asked.get("show");
        Object.assign(S, fresh(), { tab: TABS.some(([key]) => key === tab) ? tab : "overview", pick: named(of) ?? byChecks[0], show: SHOWS.some(([key]) => key === show) ? show : "return", all: show === "all" });
        S.one = S.tab === "checks" ? D.tested.find((one) => word(one.name) === of)?.name ?? null : null;
        if (S.one && !D.tested.find((one) => one.name === S.one).key) S.all = true;
        S.beside = S.beside.filter((one) => one !== S.pick);
    }
    const keep = () => history.replaceState({ ...history.state, strategies: true }, "", address());
    const change = (more) => { Object.assign(S, more); S.beside = S.beside.filter((one) => one !== S.pick); keep(); draw(); };
    const step = (more) => { // a step that Back undoes
        history.replaceState({ ...history.state, strategies: true, at: scrollY }, "");
        Object.assign(S, more);
        history.pushState({ ...history.state, at: 0 }, "", address());
        draw(0);
    };

    // ---------------------------------------------------------------- pieces
    const pressed = (is) => `aria-pressed="${Boolean(is)}"`, tone = (is) => (is ? "up" : "");
    const picture = (name) => `<span class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">${data.pictures[name]}</svg></span>`;
    const logo = (ticker) => `<i class="lg"><img src="/logos/${encodeURIComponent(ticker.replace(/[^A-Za-z0-9.-]/g, "_"))}.webp" alt="" loading="lazy"></i>`;
    const dots = (one) => `<span class="dots" role="img" aria-label="${passed(one)} of ${CHECKS} checks passed">${one.ok.map((is) => `<i${is ? "" : ' class="no"'}></i>`).join("")}</span>`;
    const pills = (choices, now, name) => `<div class="pl">${choices.map(([key, text]) => `<button data-${name}="${key}" ${pressed(key === now)}>${text}</button>`).join("")}</div>`;
    const open = (name, kind = "") => `<a class="bt ${kind}" href="${data.pages[name]}">Open This Strategy</a>`;
    const company = (ticker) => safe(member?.names[ticker] ?? D.names[ticker] ?? ticker);
    const perfect = () => OWN.filter((name) => passed(E[name]) === CHECKS), sure = () => OWN.filter((name) => E[name].sure && E[name].end > SPY.end);
    const end = () => `<p class="end">Tests on past prices through ${dayOf(D.days[LAST], true)}, with dividends and trading costs, before taxes. Not real trades. Information only, not advice to buy, sell or hold anything. BullArrow is not a registered investment adviser or broker. <a href="/methodology">How It Works</a> · <a href="/terms">Disclaimer and Terms</a></p>`;

    // ---------------------------------------------------------------- Overview
    function facts(name) {
        const one = E[name], fall = one.fall, bad = FAILED.filter((_, at) => !one.ok[at]), beat = one.end > SPY.end;
        const told = !bad.length ? "Passed them all." : bad.length === CHECKS ? "Failed them all." : bad.length === 1 ? `Failed one: ${bad[0]}.` : `Failed ${count(bad.length)}. <button class="link" data-checks="${name}">See which</button>`;
        const warning = !beat ? "<b>It trailed the S&amp;P 500.</b> A plain index fund did better." : one.sure ? "" : "<b>It could be luck.</b> Its lead is too small to rule that out.";
        return `<div class="q"><span>It buys</span><div><b>${safe(one.buys)}</b><p class="hl">${one.hold.map(logo).join("")}<small>+${one.count - one.hold.length} more</small></p></div></div>
            <div class="q"><span>${dollars(AMOUNT)}<br>became</span><div><b class="${tone(beat)}">${dollars(one.end)}</b><small>S&amp;P 500: ${dollars(SPY.end)}<br>Nasdaq-100: ${dollars(E[NASDAQ].end)}</small></div></div>
            <div class="q"><span>Worst fall</span><div><b class="down">${lost(fall)}</b><small>${monthOf(fall.top)} to ${monthOf(fall.low)}. S&amp;P 500: ${lost(SPY.fall)}</small></div></div>
            <div class="q"><span>Years ahead</span><div><b>${ahead(one, SPY)} of ${D.years.length}</b><p class="yb" aria-hidden="true">${one.years.map((value, at) => `<i class="${value > SPY.years[at] ? "won" : ""}" title="${D.years[at]}"></i>`).join("")}</p></div></div>
            <div class="q"><span>Our checks</span><div><b>${dots(one)} ${passed(one)} of ${CHECKS}</b><small>${told}</small></div></div>${warning ? `<p class="warn">${warning}</p>` : ""}`;
    }
    function race() {
        const top = E[ranked[0]].end;
        const rows = ranked.map((name) => {
            const one = E[name], market = MARKETS.includes(name), chosen = name === S.pick, kind = name === MARKET ? "market" : name === NASDAQ ? "nasdaq" : one.end > SPY.end ? "won" : "";
            const cells = `<span class="nm">${market ? `<i class="mk ${kind}"></i>` : ""}${safe(one.name)}</span><span class="b"><i class="${kind}" style="--part: ${one.end / top}"></i><b>${dollars(one.end)}</b></span><span class="f"><i style="width: ${Math.min(1, -one.fall.share / DEEPEST) * 100}%"></i><b>${lost(one.fall)}</b></span>`;
            return market ? `<div class="rc">${cells}</div>` : `<button class="rc" data-pick="${name}" ${pressed(chosen)}>${cells}</button>${chosen ? `<div class="inside">${facts(name)}${open(name, "dark")}</div>` : ""}`;
        }).join("");
        const all = perfect().length;
        return `<p class="lead"><b>A strategy is a fixed rule for picking stocks.</b> We tested ${ALL} on past prices and show ${count(TEN)} here. ${all ? `${capital(count(all))} of the ${count(TEN)}` : "None of them"} passed all ${count(CHECKS)} checks.</p>
            <div class="ov"><section class="card"><div class="hd0"><h2>What ${dollars(AMOUNT)} Became in ${D.periods[D.periods.length - 1]} Years</h2><p class="key"><span><i class="won"></i>Beat the S&amp;P 500</span><span><i class="not"></i>Did not</span></p></div><p class="rh"><span>Press one</span><span class="lo"></span><span class="sh">Became</span><span>Worst Fall</span></p>${rows}</section>
            <section class="card as"><div class="w">${picture(S.pick)}<h2>${safe(E[S.pick].name)}</h2></div>${facts(S.pick)}${open(S.pick, "dark")}</section></div>`;
    }
    function fell() {
        const one = E[S.pick], fall = one.fall, at = (day) => D.lines[S.pick][D.days.indexOf(day)], took = between(fall.top, fall.low).split(" ").map(capital).join(" ");
        const back = fall.back ? `Back at its old high ${between(fall.top, fall.back)} after the fall began.` : `<b>It isn’t back yet.</b> It ended the test at ${dollars(one.end)}.`;
        const deep = byMoney.slice().sort((a, b) => E[b].fall.share - E[a].fall.share);
        return `<section class="card way${S.full ? " full" : ""}"><div class="told"><h2>${safe(one.name)} Lost ${whole(fall)}% in ${took}${fall.top.slice(0, 4) === fall.low.slice(0, 4) ? ` of ${fall.top.slice(0, 4)}` : ""}.</h2>
            <p class="drop"><s>${dollars(at(fall.top))}</s><svg viewBox="0 0 30 16" role="img" aria-label="fell to"><path d="M1 8h26M20 2l7 6-7 6"/></svg><span class="down">${dollars(at(fall.low))}</span></p><small>${monthOf(fall.top)} to ${monthOf(fall.low)}</small><p>${back}</p>
            <div class="alls"><b>All ${capital(count(TEN))} Had a Deep Fall</b>${deep.map((name) => `<button data-pick="${name}" ${pressed(name === S.pick)} aria-label="${safe(E[name].name)} ${lost(E[name].fall)}" title="${safe(E[name].name)}"><i style="height: ${-E[name].fall.share / DEEPEST * 72}px"></i>${whole(E[name].fall)}</button>`).join("")}<small>Worst fall of each, in percent. Press one.</small></div></div>
            <div class="right">${legend()}<div class="ch" tabindex="0" role="img" aria-label="What ${dollars(AMOUNT)} became in ${safe(one.name)}"></div><p class="read" aria-live="polite"></p>
            <div class="foot"><div class="pl">${["1Y", "3Y", "5Y", "10Y", "Worst Fall"].map((span) => `<button data-span="${span}" ${pressed(S.span === span)}>${span}</button>`).join("")}</div><button class="bt fs" data-full>${S.full ? "Close" : "Full Screen"}</button></div></div></section>`;
    }
    function legend() {
        const others = [MARKET, NASDAQ, DOW, ...byMoney].filter((name) => name !== S.pick && !S.beside.includes(name)), pair = S.beside.filter((name) => OWN.includes(name));
        return `<div class="lgn"><span><i class="two"></i><b>${safe(E[S.pick].name)}</b></span>${S.beside.map((name, at) => `<span><i class="line l${at}"></i>${safe(E[name].name)}<button data-off="${name}" aria-label="Remove ${safe(E[name].name)}">×</button></span>`).join("")}
            ${S.beside.length < MOST_LINES ? `<select data-add aria-label="Add to the chart"><option value="">+ Compare With</option>${others.map((name) => `<option value="${name}">${safe(E[name].name)}</option>`).join("")}</select>` : ""}${pair.map((name) => `<a href="${data.pages[S.pick]}/with-${word(name)}">Full Comparison With ${safe(E[name].name)}</a>`).join("")}</div>`;
    }

    // ---------------------------------------------------------------- the chart
    let G = null;
    function range() {
        if (S.span === "Worst Fall") {
            const { top, low, back } = E[S.pick].fall, from = D.days.indexOf(top), to = back ? D.days.indexOf(back) : LAST, room = Math.max(15, Math.round((to - from) * 0.15));
            return [Math.max(0, from - room), Math.min(LAST, Math.max(to, D.days.indexOf(low)) + room)];
        }
        const years = Number(S.span.slice(0, -1)), newestDay = D.days[LAST], from = `${Number(newestDay.slice(0, 4)) - years}${newestDay.slice(4)}`;
        return [Math.max(0, D.days.findLastIndex((day) => day <= from)), LAST];
    }
    function chart() {
        const box = $(".ch");
        if (!box) return;
        const [from, to] = range(), wide = Math.max(240, box.clientWidth), tall = S.full ? Math.max(220, box.clientHeight) : phone() ? 240 : 330, w = wide - (phone() ? 46 : 54), h = tall - 26;
        const line = (name) => D.lines[name].slice(from, to + 1).map((value) => value / D.lines[name][from] * AMOUNT), own = line(S.pick), beside = S.beside.map(line), values = [own, ...beside].flat();
        const low = Math.log(Math.min(...values) * 0.97), high = Math.log(Math.max(...values) * 1.03), y = (value) => h - (Math.log(value) - low) / (high - low) * h, x = (at) => at / (to - from) * w, seen = (value) => Math.log(value) > low && Math.log(value) < high;
        const doubled = DOUBLES.filter(seen), some = MONEY.filter(seen), every = some.length > 6 ? 2 : 1, marks = doubled.length > 2 ? doubled : some.length > 1 ? some.filter((value, at) => at % every === Math.max(0, some.indexOf(AMOUNT)) % every) : [Math.min(...values), AMOUNT, Math.max(...values)].filter((value, at, all) => value === AMOUNT || Math.abs(y(value) - y(all[1])) > 22);
        const fall = E[S.pick].fall, top = D.days.indexOf(fall.top) - from, bottom = D.days.indexOf(fall.low) - from, left = x(Math.max(0, top)), number = (value) => value.toFixed(1);
        const band = bottom > 0 ? `<rect class="fell" x="${number(left)}" y="0" width="${number(Math.max(3, x(bottom) - left))}" height="${h}"/>` : "";
        const made = candles(own, w < 420 ? 52 : w > 1000 ? 156 : 104), each = w / made.length, body = Math.max(1.6, each * 0.62);
        const drawn = made.map(([first, last, highest, lowest], at) => { const middle = (at + 0.5) * each, up = last >= first; return `<g class="${up ? "rose" : "sank"}"><path d="M${number(middle)} ${number(y(highest))}V${number(y(lowest))}"/><rect x="${number(middle - body / 2)}" y="${number(y(Math.max(first, last)))}" width="${number(body)}" height="${number(Math.max(1, y(Math.min(first, last)) - y(Math.max(first, last))))}"/></g>`; }).join("");
        const lines = beside.map((found, which) => `<path class="l${which}" d="${found.map((value, at) => (at % Math.ceil(found.length / 500) && at !== found.length - 1 ? "" : `${at ? "L" : "M"}${number(x(at))} ${number(y(value))}`)).join("")}"/>`).join("");
        const days = D.days.slice(from, to + 1), years = [...new Set(days.map((day) => day.slice(0, 4)))], short = years.length <= 2, labels = [];
        const firsts = days.map((day, at) => [day.slice(0, short ? 7 : 4), at]).filter(([name], at, all) => at && all[at - 1][0] !== name), leave = Math.max(1, Math.ceil(firsts.length / Math.floor(w / (short ? 74 : 58))));
        firsts.forEach(([name, at], which) => { if (which % leave === 0 && x(at) < w - (short ? 52 : 30)) labels.push(`<text x="${number(x(at))}" y="${tall - 4}">${short ? `${MONTHS[Number(name.slice(5)) - 1].slice(0, 3)} ${name.slice(0, 4)}` : name}</text>`); });
        box.innerHTML = `<svg viewBox="0 0 ${wide} ${tall}" style="height: ${tall}px" aria-hidden="true">${band}${marks.map((value) => `<path class="rule" d="M0 ${number(y(value))}H${w}"/><text x="${w + 7}" y="${number(y(value) + 4)}">${thousands(value)}</text>`).join("")}${lines}${drawn}${labels.join("")}<path class="day" d=""/></svg>`;
        G = { from, to, w, h, wide, own, beside, days, at: null, usual: `${bottom > 0 ? "Pink: the worst fall. " : ""}${doubled.length > 2 ? "Each line is double the one below. " : ""}${phone() ? "Press" : "Move across"} the chart to see any day.` };
        $(".read").textContent = G.usual;
    }
    function read(at) { // one day of the chart, or none
        if (!G) return;
        G.at = at === null ? null : Math.max(0, Math.min(G.days.length - 1, at));
        $(".ch .day").setAttribute("d", G.at === null ? "" : `M${G.at / (G.to - G.from) * G.w} 0V${G.h}`);
        $(".read").innerHTML = G.at === null ? G.usual : `<b>${MONTHS[Number(G.days[G.at].slice(5, 7)) - 1].slice(0, 3)} ${Number(G.days[G.at].slice(8))}, ${G.days[G.at].slice(0, 4)}</b> ${[S.pick, ...S.beside].map((name, which) => `<span>${safe(E[name].name)} <b>${dollars((which ? G.beside[which - 1] : G.own)[G.at])}</b></span>`).join(" ")}`;
    }
    const readAt = (event) => { const box = $(".ch svg").getBoundingClientRect(); read(Math.round((event.clientX - box.left) / box.width * G.wide / G.w * (G.to - G.from))); };

    // ---------------------------------------------------------------- the three cards
    function live() {
        const L = D.live, starts = dayOf(data.starts);
        if (!L || L.days < 2) {
            return `<section class="card"><h2>Does It Work From Here?</h2><p class="big date">${starts}<small>the live test ${L ? "started" : "starts"}</small></p><p>${L ? "The first result comes after the next trading day." : "No hindsight this time."}</p>
                <svg class="soon" viewBox="0 0 330 104" role="img" aria-label="From ${dollars(AMOUNT)} on ${starts} to ${dayOf(data.ends, true)}"><path d="M8 66H322"/><circle cx="8" cy="66" r="7"/><text x="8" y="44" class="strong">${dollars(AMOUNT)}</text><text x="1" y="96">${starts.slice(0, 3)} ${Number(data.starts.slice(8))}</text><text x="165" y="44" text-anchor="middle">Not known yet</text><text x="329" y="96" text-anchor="end">${dayOf(data.ends, true).replace("ember", "")}</text></svg>
                <div class="lt"><p><span>Start</span><b>${dollars(AMOUNT)} of pretend money each</b></p><p><span>Who</span><b>All ${count(TEN)}, and the S&amp;P 500</b></p><p><span>Shown</span><b>Every trading day, losers too</b></p></div></section>`;
        }
        const now = Object.entries(L.worth).sort((a, b) => b[1] - a[1]), market = Math.round(L.worth[MARKET]), won = now.filter(([name, value]) => name !== MARKET && Math.round(value) > market).length, over = L.day >= data.ends;
        return `<section class="card"><h2>Does It Work From Here?</h2><p class="big long">${won} of ${now.length - 1}<small>${over ? "beat" : won === 1 ? "is ahead of" : "are ahead of"} the S&amp;P 500 since ${dayOf(L.from)}</small></p>
            <div class="ck5 worth">${now.map(([name, value]) => (name === MARKET ? `<p><span>S&amp;P 500</span><b>${dollars(value)}</b></p>` : `<a href="${data.live[name]}"><span>${safe(E[name].name)}</span><b>${dollars(value)}</b></a>`)).join("")}</div><small class="after">${dollars(AMOUNT)} of pretend money each, through ${dayOf(L.day, true)}. ${over ? "One year" : "A few months"} prove${over ? "s" : ""} little. Press one for its holdings and trades.</small></section>`;
    }
    function cards() {
        const won = winners[S.year], all = perfect().length, certain = sure();
        return `<div class="three"><section class="card"><h2>Few Pass Every Check</h2><p class="big">${all}<small>of ${TEN} passed all ${count(CHECKS)}</small></p><p class="key"><span><i class="passed"></i>Passed</span><span><i class="failed"></i>Failed</span></p><div class="ck5">${byChecks.map((name) => `<button data-checks="${name}"><span>${safe(E[name].name)}</span>${dots(E[name])}</button>`).join("")}</div><button class="bt" data-tab="checks">See the Checks</button></section>
            <section class="card"><h2>The Best One Keeps Changing</h2><p class="big">${new Set(winners).size}<small>different winners in ${D.years.length} years</small></p><div class="yrs">${winners.map((name, at) => `<button data-year="${at}" ${pressed(at === S.year)} aria-label="${D.years[at]}: ${safe(E[name].name)}">${picture(name)}${D.years[at]}</button>`).join("")}</div><p class="ye"><b>${D.years[S.year]}: ${safe(E[won].name)}</b><br>${signed(E[won].years[S.year])}, the S&amp;P 500 ${signed(SPY.years[S.year])}</p><button class="bt" data-show="year">See Every Year</button></section>${live()}</div>
            <section class="card know"><div><h3>Past Prices, Not Real Trades</h3><p>The next ${count(D.periods[D.periods.length - 1])} years can look different.</p></div><div>${certain.length ? `<h3>Most Leads Could Be Luck</h3><p>Only ${certain.map((name) => safe(E[name].name)).join(" and ")} had a lead too large for luck alone.</p>` : `<h3>No Lead Rules Out Luck</h3><p>That is true for all ${count(TEN)}.</p>`}</div><div><h3>Some Failed Companies Are Missing</h3><p>That can flatter older results.</p></div></section>`;
    }

    // ---------------------------------------------------------------- Results
    const rowName = (name) => `<th scope="row"><a href="${data.pages[name]}">${picture(name)}<span>${safe(E[name].name).replace("-", "\u2011")}</span></a></th>`;
    function results() {
        const turned = (all) => (phone() ? all.slice().reverse() : all), shownAs = (value) => Number((value * 100).toFixed(1)); // newest and longest first on a phone, where they are seen without a swipe
        let table, note;
        if (S.show === "return") {
            const at = turned(D.periods.map((_, which) => which)), deep = (one) => whole(one.fall) - whole(SPY.fall) >= DEEPER;
            const cell = (one, which) => { const beat = MARKETS.filter((name) => shownAs(one.ret[which]) > shownAs(E[name].ret[which])).length; return `<td><span class="tg ${beat === 2 ? "both" : beat ? "one" : ""}">${points(one.ret[which])}</span></td>`; };
            table = `<table class="g rt"><thead><tr><th scope="col">Return a Year</th>${at.map((which) => `<th scope="col">${D.periods[which]} Year${D.periods[which] === 1 ? "" : "s"}</th>`).join("")}<th scope="col">${dollars(AMOUNT)} Became</th><th scope="col">Worst Fall</th><th scope="col">Trades a Year</th><th scope="col">Checks</th></tr></thead><tbody>${MARKETS.map((name) => `<tr class="mkt"><th scope="row">${safe(E[name].name)}</th>${at.map((which) => `<td>${points(E[name].ret[which])}</td>`).join("")}<td>${dollars(E[name].end)}</td><td>${lost(E[name].fall)}</td><td>–</td><td>–</td></tr>`).join("")}${byMoney.map((name) => `<tr>${rowName(name)}${at.map((which) => cell(E[name], which)).join("")}<td><b>${dollars(E[name].end)}</b></td><td class="${deep(E[name]) ? "down strong" : ""}">${lost(E[name].fall)}</td><td>${E[name].trades}</td><td>${dots(E[name])}</td></tr>`).join("")}</tbody></table>`;
            note = `<p class="key"><span><i class="both"></i>Beat both indexes</span><span><i class="one"></i>Beat one</span><span><b class="down">Red</b> fell ${DEEPER}+ points more than the S&amp;P 500</span></p>`;
        } else if (S.show === "year") {
            const at = turned(D.years.map((_, which) => which)), most = D.years.map((_, which) => Math.max(...OWN.map((name) => E[name].years[which])));
            table = `<table class="g hm"><thead><tr><th scope="col">Return</th>${at.map((which) => `<th scope="col">${D.years[which]}</th>`).join("")}<th scope="col">Years Ahead</th></tr></thead><tbody><tr class="mkt"><th scope="row">S&amp;P 500</th>${at.map((which) => `<td><span>${signed(SPY.years[which])}</span></td>`).join("")}<td></td></tr>${byMoney.map((name) => `<tr>${rowName(name)}${at.map((which) => `<td><span class="${E[name].years[which] > SPY.years[which] ? "won" : "not"}${E[name].years[which] === most[which] ? " most" : ""}">${signed(E[name].years[which])}</span></td>`).join("")}<td><b>${ahead(E[name], SPY)} of ${D.years.length}</b></td></tr>`).join("")}</tbody></table>`;
            note = `<p class="key"><span><i class="ahead"></i>Ahead of the S&amp;P 500</span><span><i class="behind"></i>Not ahead</span><span><i class="most"></i>Best of the year</span>${going ? `<span>${going} ends on ${dayOf(D.days[LAST])}</span>` : ""}</p>`;
        } else {
            table = `<table class="g of"><thead><tr><th scope="col">Ahead of the S&amp;P 500 After</th>${D.held.map((years) => `<th scope="col">Any ${years} Year${years === 1 ? "" : "s"}</th>`).join("")}<th scope="col">Its Worst Year</th></tr></thead><tbody>${byMoney.map((name) => `<tr>${rowName(name)}${E[name].often.map(([won, all]) => `<td><span class="br"><i class="${won / all > 0.5 ? "won" : ""}" style="width: ${won / all * 100}%"></i></span><b>${Math.round(won / all * 100)}%</b></td>`).join("")}<td class="${E[name].worst < 0 ? "down" : ""}"><b>${signed(E[name].worst)}</b></td></tr>`).join("")}</tbody></table>`;
            note = '<p class="key"><span>A start at the end of every month. These periods overlap, so even 100% is no promise.</span></p>';
        }
        return `<div class="in1"><div class="hd0 flat">${pills(SHOWS, S.show, "show")}${note}</div><section class="card tight"><div class="sc" tabindex="0" role="region" aria-label="${SHOWS.find(([key]) => key === S.show)[1]}">${table}</div></section>${end()}</div>`;
    }

    // ---------------------------------------------------------------- Holdings
    function holdings() {
        const name = S.pick, one = E[name], [held, fresh, left] = member ? member.each[name] : [one.hold, one.new, null], rest = one.count - held.length, waiting = data.trades[0][0] <= D.picked;
        const stock = (ticker) => `<a href="/stock/${encodeURIComponent(ticker)}">${logo(ticker)}<span>${company(ticker)}${fresh.includes(ticker) ? "<em>New</em>" : ""}</span></a>`;
        return `<div class="in1"><div class="ho"><section class="card li">${byMoney.map((each) => `<button data-pick="${each}" ${pressed(each === name)}>${picture(each)}<b>${safe(E[each].name)}</b></button>`).join("")}</section><select class="psel" data-of aria-label="Strategy">${byMoney.map((each) => `<option value="${each}" ${each === name ? "selected" : ""}>${safe(E[each].name)}</option>`).join("")}</select>
            <section class="card"><div class="hd0 flat"><h2><span class="lo">${safe(one.name)}: </span>Its ${one.count} Stocks</h2><small>Picked on ${dayOf(D.picked)}, in equal parts</small></div><div class="st">${held.map(stock).join("")}${rest ? '<div class="lk" aria-hidden="true">···</div>'.repeat(4) : ""}</div>
            ${rest ? `<p class="join"><span><b>${rest} more stocks</b>, and what joined and left</span><a class="bt dark" href="/account">Create Your Free Account</a></p>` : ""}${held.length ? '<p class="m after">A higher place doesn’t make a better stock.</p>' : ""}
            <h3>When It Trades</h3><div class="tl">${data.trades.map(([, day], at) => `<div class="${at ? "" : "next"}"><b>${dayOf(day)}</b>${at || !waiting ? "New list" : "Sells and buys"}</div>`).join("")}</div>
            <div class="sts"><p><b>${one.joined} of ${one.count}</b><span>are new this quarter</span></p><p><b>${one.trades}</b><span>trades a year, on average</span></p><p><b>4 days</b><span>a year, nothing in between</span></p></div>
            ${left ? `<h3>${left.length} Left the List</h3><div class="lfl">${left.map((ticker) => `<a href="/stock/${encodeURIComponent(ticker)}" title="${company(ticker)}" aria-label="${company(ticker)}">${logo(ticker)}</a>`).join("")}</div>` : ""}
            <p class="m after">This is what the strategy does, the same for everyone. It is not advice for you.</p>${open(name)}</section></div>${end()}</div>`;
    }

    // ---------------------------------------------------------------- Checks
    function checks() {
        const its = (S.all ? D.tested : D.tested.filter((one) => one.key)).slice().sort((a, b) => passed(b) - passed(a) || b.cagr - a.cagr), now = its.find((one) => one.name === (S.one ?? E[S.pick].name)) ?? its[0];
        const full = its.filter((one) => passed(one) === CHECKS), mixed = full.filter((one) => one.mix).map((one) => `. ${safe(one.name)} is a mix of ${count(one.mix)} others`).join("");
        return `<div class="in1"><div class="hd0 flat">${pills([["", `These ${TEN}`], ["1", `All ${ALL} We Tested`]], S.all ? "1" : "", "all")}<p class="key"><span>Written down before each test. <b>Was it ahead of the S&amp;P 500?</b></span></p></div><div class="cx"><section class="card tight"><table class="g mx"><thead><tr><th scope="col">${full.length || "None"} of ${its.length} passed all ${count(CHECKS)}${mixed}</th>${HEADS.map((name, at) => `<th scope="col">${phone() ? BRIEF[at] : name}</th>`).join("")}${S.all ? '<th scope="col" class="lo">Return a Year</th>' : ""}<th scope="col"><span class="lo">Passed</span></th></tr></thead>
            <tbody>${its.map((one) => `<tr class="${one === now ? "on" : ""}"><th scope="row"><button data-one="${safe(one.name)}" ${pressed(one === now)}>${S.all ? "" : picture(one.key)}<span>${safe(one.name)}</span></button></th>${one.ok.map((is) => `<td class="${is ? "yes" : "no"}"><span role="img" aria-label="${is ? "Passed" : "Failed"}">${is ? "✓" : "✕"}</span></td>`).join("")}${S.all ? `<td class="ct lo">${points(one.cagr)}</td>` : ""}<td class="ct">${passed(one)}</td></tr>`).join("")}</tbody></table></section>
            <section class="card dt"><h2>${safe(now.name)}</h2><small>${safe(now.about)}</small><ul>${now.ok.map((is, at) => `<li class="${is ? "yes" : "no"}"><span role="img" aria-label="${is ? "Passed" : "Failed"}">${is ? "✓" : "✕"}</span><div><b>${ASKS[at]}</b><small>${safe(now.num[at].replace(/-(?=\d)/g, "−"))}</small></div></li>`).join("")}</ul>${now.key ? open(now.key) : ""}</section></div><a class="bt start" href="${data.professionals}">All Figures for Professionals</a>${end()}</div>`;
    }

    // ---------------------------------------------------------------- drawing and pressing
    function draw(to = null) {
        const before = scrollY, focused = root.activeElement, same = focused && [...focused.attributes].find(({ name }) => name.startsWith("data-")), again = same && `${focused.localName}[${same.name}="${CSS.escape(same.value)}"]`, rolled = $(".sc")?.scrollLeft;
        for (const tab of root.querySelectorAll("nav button")) { if (tab.dataset.tab === S.tab) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current"); }
        $("main").innerHTML = { overview: () => `<div class="in1">${race()}${fell()}${cards()}${end()}</div>`, results, holdings, checks }[S.tab]();
        document.documentElement.style.overflow = S.full ? "hidden" : "";
        chart();
        if (to !== null) scrollTo(0, to); else { scrollTo(0, before); if (rolled && $(".sc")) $(".sc").scrollLeft = rolled; if (again) $(again)?.focus({ preventScroll: true }); }
    }
    const press = {
        tab: (tab) => { if (tab !== S.tab) step({ tab, show: "return", all: false, one: null, full: false }); else scrollTo(0, 0); }, pick: (pick) => change({ pick, one: null }), checks: (pick) => step({ tab: "checks", pick, one: null, all: false, full: false }),
        show: (show) => (S.tab === "results" ? change({ show }) : step({ tab: "results", show })), all: (all) => change({ all: Boolean(all), one: null }), year: (year) => change({ year: Number(year) }), span: (span) => change({ span }), off: (name) => change({ beside: S.beside.filter((one) => one !== name) }),
        one: (one) => { const key = D.tested.find((each) => each.name === one).key; change({ one, pick: key ?? S.pick }); if (phone()) $(".dt").scrollIntoView({ block: "start", behavior: "smooth" }); }, full: () => change({ full: !S.full }),
    };
    on(root, "error", ({ target }) => { // a company without a logo shows its ticker
        const its = target.closest?.("i.lg");
        if (its) its.textContent = decodeURIComponent(target.src.split("/").pop().replace(".webp", "")).slice(0, 4);
    }, true);
    on(root, "click", ({ target }) => { const part = target.closest("button"); for (const [name, run] of Object.entries(press)) if (part && name in part.dataset) return run(part.dataset[name]); });
    on(root, "change", ({ target }) => { if ("add" in target.dataset && target.value) change({ beside: [...S.beside, target.value] }); else if ("of" in target.dataset) change({ pick: target.value }); });
    for (const name of ["pointermove", "pointerdown"]) on(root, name, (event) => { if (event.target.closest?.(".ch")) readAt(event); });
    on(root, "pointerout", (event) => { if (event.pointerType === "mouse" && event.target.closest?.(".ch") && !event.relatedTarget?.closest?.(".ch")) read(null); });
    on(root, "keydown", (event) => {
        const turn = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
        if (!turn || !event.target.classList?.contains("ch")) return;
        event.preventDefault();
        read((G.at ?? G.days.length - 1) + turn * Math.max(1, Math.round(G.days.length / 100)));
    });
    on(document, "keydown", ({ key }) => { if (key === "Escape" && S.full) change({ full: false }); });
    on(window, "popstate", ({ state }) => { if (!state?.strategies) return; readAddress(); draw(state.at ?? 0); });
    let wide = innerWidth, waits;
    on(window, "resize", () => { if (innerWidth === wide && !S.full) return; clearTimeout(waits); waits = setTimeout(() => { const other = innerWidth <= 800 !== wide <= 800; wide = innerWidth; if (other) draw(); else chart(); }, 120); });
    readAddress();
    history.replaceState({ ...history.state, strategies: true }, ""); // the address stays as it came until something is pressed
    draw(null);
}
