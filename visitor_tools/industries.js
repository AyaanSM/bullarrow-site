// The tabs of the page Industry Sales beside its Overview: the visitor's own stocks, the months that no company has reported yet, the last quarters side by side, who has reported already, sales beside profit, every company beside its
// industry, and all quarters at once. industry_sales.py works out the numbers, and all of it is drawn here, so that a press takes no time.

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const VIEWS = [["overview", "Overview"], ["mine", "Your Stocks"], ["next", "Newest Months"], ["quarters", "Quarter by Quarter", "Quarters"], ["reported", "Just Reported", "Reported"], ["profit", "Sales and Profit", "Profit"], ["companies", "Winners and Losers", "Companies"], ["history", "15 Years"]];
const FIRST = "Chips and Electronics", ROWS = 12, DAYS = 30;
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const versus = (one, other) => `<span class="in-long">${one} against ${other}</span><span class="in-narrow">${one}</span>`; // on a phone the text above the table says what with
const middle = (values) => { const all = [...values].sort((a, b) => a - b), at = all.length >> 1; return all.length % 2 ? all[at] : (all[at - 1] + all[at]) / 2; };
const signed = (value, digits = 0) => { const text = Math.abs(value).toFixed(digits); return +text ? `${value < 0 ? "−" : "+"}${text}` : text; };
const percent = (value) => (value === null ? "–" : `${signed(value, Math.abs(value) < 0.95 ? 1 : 0)}%`);
const colored = (value) => `<span class="${value > 0 ? "in-up" : value < 0 ? "in-down" : ""}">${percent(value)}</span>`;
const apart = (one) => { const whole = (value) => Number(value.toFixed(Math.abs(value) < 0.95 ? 1 : 0)); return signed(whole(one.growth) - whole(one.industry.typical)); }; // of the figures as shown, so that a reader gets the same
const money = (millions) => (millions >= 999.5 ? `$${(millions / 1000).toFixed(1)}B` : `$${Math.round(millions)}M`);
const parts = (value) => `${value.toFixed(value < 1 ? 2 : 1)}%`;
const kept = (value) => (value === null ? "–" : value < 0 ? `−$${Math.abs(value).toFixed(1)}` : `$${value.toFixed(1)}`);
const ended = (company) => `<small>${[/-(03|06|09|12)-3[01]$/.test(company.end) ? "" : `quarter to ${day(company.end, false)}`, company.newer ? `newer, to ${day(company.newer.end, false)}: ${percent(company.newer.growth)}` : ""].filter(Boolean).join("<br>")}</small>`; // the end only where it isn't the calendar's
const day = (text, year = true) => `${MONTHS[+text.slice(5, 7) - 1].slice(0, 3)} ${+text.slice(8)}${year ? `, ${text.slice(0, 4)}` : ""}`;
const span = (quarter) => [MONTHS[(quarter[5] - 1) * 3], MONTHS[(quarter[5] - 1) * 3 + 2]];
const months = (quarter) => `${span(quarter).join(" to ")} ${quarter.slice(0, 4)}`;
const short = (quarter) => `${span(quarter).map((name) => name.slice(0, 3)).join("–")} ${quarter.slice(0, 4)}`;
const around = (quarter) => { const first = quarter[5] * 3 - 2; return `from mid-${MONTHS[first]} to mid-${MONTHS[(first + 3) % 12]}`; }; // the ends that count for a quarter, LATE in industry_sales.py
const yearBefore = (quarter) => `${quarter.slice(0, 4) - 1}${quarter.slice(4)}`;
const stock = (company) => `<a href="stock?stock=${encodeURIComponent(company.ticker)}" target="_self">${safe(company.name)}</a>`;
const block = (title, note, inside, extra = "") => `<section class="in-b ${extra}"><h2>${title}</h2>${note ? `<p class="in-note">${note}</p>` : ""}${inside}</section>`;
const table = (heads, rows, first = ROWS) => `<table data-first="${first}"><thead><tr>${heads.map((head) => `<th${head[1] ? ` class="${head[1]}"` : ""}>${head[0]}${head[2] ? `<small>${head[2]}</small>` : ""}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;

function prepared(sent) {
    const data = { ...sent };
    data.companies = sent.companies.map(([ticker, name, industry, sales, growth, margin, marginBefore, part, taken, last, end, before]) => ({ ticker, name, industry: sent.industries[industry], sales, growth, margin, marginBefore, part, taken, last, end, before: before ?? sales / (1 + growth / 100) }));
    data.early = (sent.early ?? []).map(([ticker, name, industry, end, filed, sales, growth, last]) => ({ ticker, name, industry: sent.industries[industry], end, filed, sales, growth, last }));
    data.fresh = sent.fresh.map(([ticker, name, industry, end, filed, sales, growth, last]) => ({ ticker, name, industry: sent.industries[industry], end, filed, sales, growth, last }));
    for (const one of data.fresh) { const own = data.companies.find((other) => other.ticker === one.ticker); if (own) { own.filed = one.filed; if (own.end < one.end) own.newer = one; } }
    data.named = data.industries.filter((one) => one.name !== "All Others");
    return data;
}

// ---------------------------------------------------------------- how new the numbers are, on every tab

function strip(data) {
    const all = data.companies.length, year = +data.next.slice(0, 4), late = new Date(Date.UTC(year, data.next[5] * 3, 47)).toISOString().slice(0, 10); // nine in ten report within 47 days
    return `<dl class="in-strip"><div><dt><span class="in-long">Newest full quarter</span><span class="in-narrow">Quarter</span></dt><dd>${short(data.quarter)}</dd></div><div><dt>Newest report</dt><dd>${day(data.until)}</dd></div><div><dt><span class="in-long">Next: ${short(data.next)}</span><span class="in-narrow">${short(data.next).split(" ")[0]}</span></dt><dd>${data.came.toLocaleString("en-US")} of ${all.toLocaleString("en-US")} reported<small><span class="in-long">most should by ${day(late)}</span><span class="in-narrow">most by ${day(late).split(",")[0]}</span></small></dd></div></dl>`;
}

// ---------------------------------------------------------------- the visitor's own stocks

function mine() {
    const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
    const [portfolio, watchlist] = ["portfolio", "watchlist"].map(kept);
    return [...new Set([...(Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(watchlist) ? watchlist : [])])];
}

// Which of the visitor's stocks reported since they last looked at them. kept: {seen: ms, now: {ticker: day of its newest report, or ""}, before: {seen, now} of the
// visit before}. A stock that wasn't in their lists then isn't news. PAUSE away makes the next look a new visit, as in tools.js
const PAUSE = 30 * 60e3;
function sinceVisit(kept, reports, now) {
    const old = kept?.now && typeof kept.now === "object" ? kept : null, before = !old ? null : now - old.seen > PAUSE ? { seen: old.seen, now: old.now } : old.before ?? null;
    return { news: Object.keys(reports).filter((ticker) => typeof before?.now?.[ticker] === "string" && reports[ticker] > before.now[ticker]), last: before?.seen ?? null, next: { seen: now, now: reports, before } };
}
// opened: the visitor sees the tab. Until then the news stay new, and only a first visit is noted
function visited(data, opened) {
    const place = "offherd:industry-visit", known = new Set(data.companies.map((one) => one.ticker)), filed = Object.fromEntries(data.fresh.map((one) => [one.ticker, one.filed]));
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(place)); } catch { /* storage is refused, so every visit is the first */ }
    const { news, last, next } = sinceVisit(kept, Object.fromEntries(mine().filter((ticker) => known.has(ticker) || filed[ticker]).map((ticker) => [ticker, filed[ticker] ?? ""])), Date.now());
    if (opened || !kept) try { localStorage.setItem(place, JSON.stringify(next)); } catch { /* the same */ }
    return { news: data.fresh.filter((one) => news.includes(one.ticker)).sort((a, b) => (a.filed < b.filed ? 1 : a.filed > b.filed ? -1 : b.sales - a.sales)), last, own: Object.keys(next.now).length };
}
const SHOWN = 4;
function news(data) {
    const { news: found, last, own } = visited(data, true);
    if (!own || !last) return "";
    const date = new Date(last), on = day(`${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`, false), when = Date.now() - last > DAYS * 864e5 ? `in the last ${DAYS} days` : `since you last looked, on ${on}`;
    if (!found.length) return `<p class="in-since">${own === 1 ? "Your stock hasn’t" : `None of your ${own} stocks has`} reported ${when}.</p>`;
    const line = (one) => `<li><button type="button" data-company="${safe(one.ticker)}">${safe(one.name)}</button><span>${colored(one.growth)}</span><small>${day(one.filed, false)}${one.last === null ? "" : `, before ${percent(one.last)}`}</small></li>`;
    return `<div class="in-since" role="status"><b>${found.length} of your stocks ${found.length === 1 ? "has" : "have"} reported ${when}</b><p>Sales against a year before, with the day of the report and the growth three months earlier.</p><ul>${found.slice(0, SHOWN).map(line).join("")}</ul>${found.length > SHOWN ? `<details><summary>${found.length - SHOWN} More</summary><ul>${found.slice(SHOWN).map(line).join("")}</ul></details>` : ""}</div>`;
}

function yours(data) {
    const kept = mine(), own = kept.map((ticker) => data.companies.find((one) => one.ticker === ticker)).filter((one) => one && one.industry.name !== "All Others").map((one) => ({ ...one, gap: one.growth - one.industry.typical })).sort((a, b) => a.gap - b.gap);
    const links = 'your <a href="portfolio" target="_self">Portfolio</a> or <a href="watchlist" target="_self">Watchlist</a>';
    if (!own.length) return block(kept.length ? "None of Your Stocks Is in These Industries" : "Compare Your Stocks With Their Industries", kept.length ? `Banks, insurers, property, funds and companies outside these ${data.named.length} industries aren’t counted here. Add others to ${links}.` : `Add stocks to ${links}, and this tab shows which of them grow faster than their industry, and which have reported since you last looked.`, "");
    const behind = own.filter((one) => one.gap <= -1).length, now = short(data.quarter), was = short(yearBefore(data.quarter)), told = news(data);
    return `${told}${block(behind ? `${behind} of Your ${own.length} ${own.length === 1 ? "Stock" : "Stocks"} Grew Slower Than ${own.length === 1 ? "Its" : "Their"} Industry` : `None of Your ${own.length === 1 ? "Stocks" : `${own.length} Stocks`} Grew Slower Than Its Industry`, `Sales of ${months(data.quarter)} against a year before, beside the typical company of the industry. The largest gap first.`,
        table([["Your Stock"], ["Sales Growth", "", versus(now, was)], ["Its Industry", "", versus(now, was)], ["Difference", "", "in points"]], own.map((one) => `<tr><td><button type="button" data-company="${safe(one.ticker)}">${safe(one.name)}</button><small>${one.industry.name}</small>${one.filed ? `<small class="in-fresh">${one.newer ? `Newer report ${day(one.filed, false)}: ${percent(one.newer.growth)}` : `New report ${day(one.filed, false)}`}</small>` : ""}</td><td>${colored(one.growth)}</td><td class="in-soft">${percent(one.industry.typical)}</td><td>${apart(one)}</td></tr>`), 15) + `<p class="in-end">From your portfolio and watchlist, which only your browser knows. Banks, insurers, property, funds and companies outside these ${data.named.length} industries aren’t here.${told ? "" : " When you come back, you see here which of them have reported in between."}</p>`)}`;
}

// ---------------------------------------------------------------- what stands out, on the overview

function overview(data) {
    const now = (values) => values.at(-1), was = (values) => values.at(-5), rows = Object.entries(data.heat.rows).filter(([, values]) => now(values) !== null && was(values) !== null);
    const [name, values] = rows.sort(([, a], [, b]) => Math.abs(now(b) - was(b)) - Math.abs(now(a) - was(a)))[0];
    const squeezed = data.named.filter((one) => one.moved < 0 && one.moved !== null && one.typical > 0).sort((a, b) => a.moved - b.moved)[0];
    const taker = data.companies.filter((one) => one.industry.name !== "All Others" && one.industry.n >= 20).sort((a, b) => b.taken - a.taken)[0];
    const up = data.fresh.filter((one) => one.growth > 0).length;
    const cards = [
        [`${was(values)}% → ${now(values)}%`, now(values) > was(values) ? "The Biggest Rise" : "The Biggest Fall", `So many companies in ${name} sell more than a year before: ${was(values)}% in ${short(yearBefore(data.quarter))}, ${now(values)}% in ${short(data.quarter)}.`, `data-open="${safe(name)}"`],
        squeezed && [`−$${Math.abs(squeezed.moved).toFixed(1)}`, "The Biggest Squeeze", `${squeezed.name} sells ${squeezed.typical.toFixed(1)}% more, but the typical company keeps $${Math.abs(squeezed.moved).toFixed(1)} less of each $100 than a year before.`, 'data-to="profit"'],
        taker && [`${parts(taker.part - taker.taken)} → ${parts(taker.part)}`, "The Biggest Gain of Share", `${safe(taker.name)}’s share of all sales in ${taker.industry.name}, ${short(yearBefore(data.quarter))} and ${short(data.quarter)}.`, `data-company="${safe(taker.ticker)}"`],
        data.fresh.length >= 10 && [`${up} of ${data.fresh.length}`, `The Last ${DAYS} Days`, `companies that reported since ${day(data.since, false)} sold more than a year before.`, 'data-to="reported"'],
    ].filter(Boolean);
    return `<h2 class="in-over">What Stands Out</h2><div class="in-cards">${cards.map(([figure, title, text, to]) => `<button type="button" ${to}><span>${title}</span><b>${figure}</b><small>${text}</small></button>`).join("")}</div>`;
}

// ---------------------------------------------------------------- the quarter that companies haven't reported yet: official monthly sales, and who is early

const exact = (value) => (value === null ? "–" : `${signed(value, 1)}%`), listed = (names) => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]);
const change = (value) => `<span class="${value >= 1 ? "in-up" : value <= -1 ? "in-down" : ""}">${signed(value, 1)}</span>`;
const CLOSENESS = ["Weak", "Partly", "Close"];
function ahead(data) {
    const { early, monthly } = data, now = short(data.quarter), then = short(data.next), quarterMonths = [0, 1, 2].map((at) => MONTHS[(data.next[5] - 1) * 3 + at]), late = new Date(Date.UTC(+data.next.slice(0, 4), data.next[5] * 3, 47)).toISOString().slice(0, 10);
    const line = (one, gap = +(one.at(-1) - one.at(-3)).toFixed(1)) => ({ before: one.at(-3), out: one.at(-2), sum: one.at(-1), gap });
    const rows = (monthly?.industries ?? []).map(([name, counted, ...rest]) => ({ name, counted, close: rest.at(-1), ...line(rest.slice(0, 3)) })).sort((a, b) => b.sum - a.sum), stores = (monthly?.stores ?? []).map(([name, ...rest]) => ({ name, ...line(rest) })).sort((a, b) => b.sum - a.sum);
    const most = Math.max(0, ...[...rows, ...stores].map((one) => one.out.length)), known = quarterMonths.slice(0, most), faster = rows.filter((one) => one.gap >= 1).length, slower = rows.filter((one) => one.gap <= -1).length;
    const heads = (first) => [[first], [now.split(" ")[0], "", "whole quarter"], ...known.map((month) => [month.slice(0, 3), "in-wide", data.next.slice(0, 4)]), [`Since ${quarterMonths[0].slice(0, 3)}`, "", "months that are out"], ["Change", "", "in points"]];
    const cells = (one) => `<td class="in-soft">${exact(one.before)}</td>${known.map((_, at) => `<td class="in-wide">${exact(one.out[at] ?? null)}</td>`).join("")}<td><b>${exact(one.sum)}</b><small class="in-narrow">${one.out.length === 1 ? `${known[0].slice(0, 3)} only` : `${one.out.length} months`}</small></td><td>${change(one.gap)}</td>`;
    const lead = `Only ${data.came} of ${data.companies.length.toLocaleString("en-US")} companies have reported ${months(data.next)}. Most will by ${day(late)}.`;
    const industry = (name) => rows.find((one) => one.name === name), facts = [["Stores", "stores, without car dealers and gas stations"], ["Restaurants", "restaurants and bars"], ["Machinery", "machinery factories"], ["Wholesale", "wholesalers"]].map(([name, text]) => [industry(name), text]).filter(([one]) => one).map(([one, text]) => [exact(one.sum), `${text}, ${one.out.length === 1 ? known[0] : `${known[0]} to ${known[one.out.length - 1]}`}. Before: ${exact(one.before)}`]);
    const until = (kind) => (monthly?.days?.[kind] ? day(monthly.days[kind]) : "");
    const title = faster > slower ? `${faster} of ${rows.length} Industries Have Sped Up Since ${quarterMonths[0]}` : slower > faster ? `${slower} of ${rows.length} Industries Have Slowed Since ${quarterMonths[0]}` : `As Many Industries Speed Up as Slow Down Since ${quarterMonths[0]}`;
    const up = early.filter((one) => one.growth > 0).length;
    const top = rows.length ? block(title, `${lead} But the US Census Bureau asks stores, factories and wholesalers every month what they sold. ${listed(known)} ${known.length > 1 ? "are" : "is"} out, against the same months a year before.`, `<div class="in-facts">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>`)
        : block(`${months(data.next)}: No Official Monthly Sales Yet`, `${lead} The US Census Bureau’s first figures for ${quarterMonths[0]} come in the middle of ${quarterMonths[1]}. This page adds them the same day.`, "");
    return `${top}
        ${rows.length ? block(`Official Monthly Sales, by Industry`, `Sales against a year before. <b>Change</b> is the difference to ${months(data.quarter)}: green is faster, red is slower. <b>Link</b> says how closely our listed companies’ growth has gone with these figures since 2011, without the pandemic.`, table([...heads("Industry"), ["Link", "in-wide", "to listed companies"]], rows.map((one) => `<tr><td><button type="button" data-open="${safe(one.name)}">${one.name}</button><small>${one.counted}</small>${one.close === null ? "" : `<small class="in-narrow">Link: ${CLOSENESS[one.close].toLowerCase()}</small>`}</td>${cells(one)}<td class="in-wide${one.close === 2 ? "" : " in-soft"}">${one.close === null ? "–" : CLOSENESS[one.close]}</td></tr>`), 99) + `<p class="in-end"><b>Before you rely on it:</b> these are surveys, and the Census Bureau corrects them in later months. They count all US businesses, private ones too, but not what American companies sell abroad. They are in dollars, so higher prices count as higher sales, as with oil and metals. ${data.named.length - rows.length} of our industries, such as software and hospitals, have no monthly figures.</p>`) : ""}
        ${stores.length ? block("Stores, by Kind", `Sales against a year before, ${listed(known)}.`, table(heads("Kind of Store"), stores.map((one) => `<tr><td>${one.name}</td>${cells(one)}</tr>`), 99)) : ""}
        ${early.length ? block(`${early.length === 1 ? "1 Company Has" : `${early.length} Companies Have`} Reported ${then} Already`, `Their quarters ended after mid-${MONTHS[data.next[5] * 3 - 2]}, so most of their days are in ${months(data.next)}. ${up} of ${early.length} sold more than a year before. New ones are added every night.`, table([["Company"], ["Quarter Ended"], ["Sales", "in-wide", "in that quarter"], ["Sales Growth", "", "against a year before"], ["Quarter Before", "", "its growth then"]], early.map((one) => `<tr><td>${stock(one)}<small>${safe(one.industry.name)}</small></td><td>${day(one.end, false)}</td><td class="in-wide">${money(one.sales)}</td><td>${colored(one.growth)}</td><td class="in-soft">${percent(one.last)}</td></tr>`), 15)) : ""}
        ${rows.length ? `<p class="in-note in-last">Source: US Census Bureau, monthly surveys of retail trade (${until("stores")}), manufacturers’ shipments (${until("factories")}) and wholesale trade (${until("wholesale")}), adjusted for the season and trading days. The growth is our calculation. The Census Bureau doesn’t endorse this page. Company figures: reports to the SEC.</p>` : ""}`;
}

// ---------------------------------------------------------------- the last quarters side by side

const SPAN = 8, HALF = 4, WORDS = ["", "", "Two", "Three", "Four", "Five", "Six", "Seven"];
const warmth = (value) => (!value ? "" : value >= 15 ? "g3" : value >= 7 ? "g2" : value > 0 ? "g1" : value > -5 ? "r1" : value > -15 ? "r2" : "r3");
function paced(data) {
    return Object.keys(data.heat.rows).map((name) => {
        const values = data.heat.growth[name].slice(-SPAN), step = (at) => (values.at(at) === null || values.at(at - 1) === null || values.at(at - 1) === undefined ? null : +(values.at(at) - values.at(at - 1)).toFixed(1));
        let run = 0; // quarters in a row that were faster (or slower) than the one before, by a point or more
        const way = Math.sign(step(-1) ?? 0);
        while (run < SPAN - 1 && step(-1 - run) !== null && step(-1 - run) * way >= 1) run += 1;
        return { name, values, moved: step(-1), run: run * way };
    }).filter((one) => one.moved !== null).sort((a, b) => b.moved - a.moved);
}
function quarters(data) {
    const rows = paced(data), heads = data.heat.quarters.slice(-SPAN), faster = rows.filter((one) => one.moved >= 1), slower = rows.filter((one) => one.moved <= -1), all = data.heat.growth["All Companies"].slice(-SPAN), old = (at) => (at < heads.length - HALF ? "in-old" : "in-new4");
    const longest = [...rows].sort((a, b) => Math.abs(b.run) - Math.abs(a.run) || Math.abs(b.moved) - Math.abs(a.moved))[0], many = Math.abs(longest.run);
    const title = many >= 3 ? `${longest.name}: ${longest.run > 0 ? "Faster" : "Slower"} ${WORDS[many]} Quarters in a Row` : `${faster.length} Industries Speed Up, ${slower.length} Slow Down`;
    const word = (one) => (Math.abs(one.run) >= 2 ? `${one.run > 0 ? "faster" : "slower"} ${WORDS[Math.abs(one.run)].toLowerCase()} quarters in a row` : one.moved >= 1 ? "faster" : one.moved <= -1 ? "slower" : "about the same");
    const row = (name, values, moved, text) => `<tr><td>${data.heat.rows[name] ? `<button type="button" data-open="${safe(name)}">${name}</button>` : name}<small>${text}</small><small class="in-narrow">${signed(moved, 1)} points</small></td>${values.map((value, at) => `<td class="${warmth(value)} ${old(at)}">${exact(value)}</td>`).join("")}<td class="in-wide">${change(moved)}</td></tr>`;
    const total = +(all.at(-1) - all.at(-2)).toFixed(1), facts = [[`${faster.length} of ${rows.length}`, `industries grew faster in ${short(data.quarter)} than in the quarter before`], [`${slower.length} of ${rows.length}`, "grew more slowly"], [`${exact(all.at(-2))} → ${exact(all.at(-1))}`, `the typical company of all, ${short(heads.at(-2)).split(" ")[0]} and ${short(heads.at(-1))}`]];
    return {
        html: `${block(title, `Each quarter’s typical sales growth against the same quarter a year before, so that a strong holiday season doesn’t look like speeding up.`, `<div class="in-facts">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>`)}
        ${block("The Last Eight Quarters, Side by Side", `The biggest change from ${short(heads.at(-2)).split(" ")[0]} to ${short(heads.at(-1))} first, in percentage points.`, `<div class="in-swap in-narrow">${[["", "Newest Four"], ["old", "Four Before"]].map(([part, text]) => `<button type="button" data-part="${part}" aria-pressed="${!part}">${text}</button>`).join("")}</div><div class="in-eight"><table class="in-grid"><thead><tr><th>Industry</th>${heads.map((quarter, at) => `<th class="${old(at)}">${short(quarter).split(" ")[0]}<small>${quarter.slice(0, 4)}</small></th>`).join("")}<th class="in-wide">Change<small>in points</small></th></tr></thead><tbody>${row("All Companies", all, total, "all industries together")}${rows.map((one) => row(one.name, one.values, one.moved, word(one))).join("")}</tbody></table></div><p class="in-end">Typical is the company in the middle. “Faster” and “slower” mean by one point or more. In small industries one company can move it by that much. This is what companies reported. It doesn’t say how the next quarter will be. Older quarters are in <button type="button" class="in-word" data-to="history">15 Years</button>.</p>`)}`,
        wire(box) {
            const eight = box.querySelector(".in-eight");
            for (const button of box.querySelectorAll("[data-part]")) button.onclick = () => { eight.classList.toggle("old", button.dataset.part === "old"); for (const other of box.querySelectorAll("[data-part]")) other.setAttribute("aria-pressed", String(other === button)); };
        },
    };
}

// ---------------------------------------------------------------- the newest reports

function reported(data) {
    const { fresh } = data, since = `from ${day(data.since, false)} to ${day(data.until)}`;
    if (!fresh.length) return block(`Nobody Reported in the Last ${DAYS} Days`, `Most companies report in the seven weeks after a quarter ends. The newest full quarter is ${months(data.quarter)}.`, "");
    const up = fresh.filter((one) => one.growth > 0).length, both = fresh.filter((one) => one.last !== null), upLast = both.filter((one) => one.last > 0).length, faster = both.filter((one) => one.growth > one.last).length;
    const share = Math.round((up / fresh.length) * 100), before = Math.round((upLast / Math.max(both.length, 1)) * 100);
    const say = Math.abs(share - before) < 3 ? "Three months earlier it was about the same." : share > before ? "That is more than three months earlier." : "That is fewer than three months earlier.";
    const calendar = new Date(Date.UTC(+data.quarter.slice(0, 4), data.quarter[5] * 3, 7)).toISOString().slice(0, 10), newerThan = fresh.filter((one) => one.end > calendar).length;
    const groups = data.named.map((industry) => ({ industry, own: fresh.filter((one) => one.industry === industry) })).filter(({ own }) => own.length >= 5).sort((a, b) => b.own.length - a.own.length);
    const facts = [[`${share}%`, "sold more than a year before"], [`${before}%`, "of the same companies did so three months earlier"], [percent(middle(fresh.map((one) => one.growth))), "typical sales growth in a year"], [`${faster} of ${both.length}`, "grew faster than three months earlier"]];
    const list = (own) => table([["Company"], ["Quarter Ended", "in-wide"], ["Reported"], ["Sales", "in-wide", "in that quarter"], ["Sales Growth", "", "against a year before"], ["Three Months Earlier", "", "growth in the quarter before"]], own.map((one) => `<tr><td>${stock(one)}<small>${safe(one.industry.name)}</small><small class="in-narrow">quarter to ${day(one.end, false)}</small></td><td class="in-wide">${day(one.end)}</td><td>${day(one.filed, false)}</td><td class="in-wide">${money(one.sales)}</td><td>${colored(one.growth)}</td><td class="in-soft">${percent(one.last)}</td></tr>`), 15);
    return {
        html: `${block(`${share}% of the ${fresh.length.toLocaleString("en-US")} Newest Reports Show Higher Sales`, `<b>What this is:</b> the companies that sent the SEC a quarterly report in the last ${DAYS} days, ${since}. ${newerThan} of them closed their quarter after ${MONTHS[data.quarter[5] * 3 - 1]}, so this is fresher than the Overview. Each is compared with the same months a year before. ${say}`,
            `<div class="in-facts">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>
            ${groups.length > 1 ? `<p class="in-end"><b>Not a fair sample of all companies.</b> The largest groups are ${groups[0].industry.name} (${groups[0].own.length}) and ${groups[1].industry.name} (${groups[1].own.length}). New reports are added every night.</p>` : ""}`)}
        ${groups.length > 1 ? block("Industries With Five or More New Reports", "How many of these companies sold more than a year before.", table([["Industry"], ["Quarter Before", "", "three months earlier"], ["Newest Quarter", "", `reported since ${day(data.since, false)}`], ["Typical Growth", "", "newest quarter, a year"]], groups.map(({ industry, own }) => { const known = own.filter((one) => one.last !== null); return `<tr><td><button type="button" data-open="${safe(industry.name)}">${industry.name}</button></td><td class="in-soft">${known.filter((one) => one.last > 0).length} of ${known.length}</td><td><b>${own.filter((one) => one.growth > 0).length} of ${own.length}</b></td><td>${colored(middle(own.map((one) => one.growth)))}</td></tr>`; }), 99)) : ""}
        ${block("Who Just Reported", "The newest report first. A press release can come some days earlier. “Three months earlier” is the company’s growth in its quarter before.", `<label class="in-pick">Industry <select><option value="">All ${fresh.length}</option>${data.industries.map((industry) => [industry, fresh.filter((one) => one.industry === industry).length]).filter(([, count]) => count).map(([industry, count]) => `<option value="${safe(industry.name)}">${industry.name} (${count})</option>`).join("")}</select></label><div data-list>${list(fresh)}</div>`)}`,
        wire(box) { const pick = box.querySelector("select"); pick.onchange = () => { box.querySelector("[data-list]").innerHTML = list(fresh.filter((one) => !pick.value || one.industry.name === pick.value)); fold(box); }; },
    };
}

// ---------------------------------------------------------------- sales beside profit

const CORNERS = [["Selling More, Keeping More", 1, 1], ["Selling More, Keeping Less", 1, -1], ["Selling Less, Keeping More", -1, 1], ["Selling Less, Keeping Less", -1, -1]];

function profit(data, open) {
    const seen = data.named.filter((one) => one.moved !== null), squeezed = seen.filter((one) => one.typical > 0 && one.moved < 0).sort((a, b) => a.moved - b.moved), best = [...seen].sort((a, b) => b.moved - a.moved)[0];
    const both = seen.filter((one) => one.typical > 0 && one.moved > 0).length, missing = data.named.filter((one) => one.moved === null).map((one) => one.name);
    const title = squeezed.length ? `${squeezed[0].name}: Selling More, Keeping Less` : `${both} of ${seen.length} Industries Sell More and Keep More`;
    const say = `In ${both} of ${seen.length} industries the typical company sells more than a year before and also keeps more of each $100 as profit.${squeezed.length ? ` ${squeezed[0].name === best.name ? "" : `In ${squeezed[0].name} it keeps $${Math.abs(squeezed[0].moved).toFixed(1)} less of each $100, although it sells ${squeezed[0].typical.toFixed(1)}% more.`}` : ""} ${best.name} improved the most, by $${best.moved.toFixed(1)}.`;
    const rows = [...seen].sort((a, b) => b.moved - a.moved).map((one) => `<tr><td><button type="button" data-open="${safe(one.name)}">${one.name}</button></td><td>${colored(one.typical)}</td><td>${kept(one.margin)}</td><td><span class="${one.moved > 0 ? "in-up" : one.moved < 0 ? "in-down" : ""}">${signed(one.moved, 1)}</span></td><td class="in-wide">${one.wider} of ${one.known}</td></tr>`);
    // On a phone thirty dots lie on top of each other, so there the same is a list with bars
    if (innerWidth <= 640) {
        const most = Math.max(...seen.map((one) => Math.abs(one.moved))), kinds = [["Selling More, Keeping Less", (one) => one.typical > 0 && one.moved < 0], ["Selling Less", (one) => one.typical <= 0], ["Selling More, Keeping More", (one) => one.typical > 0 && one.moved > 0], ["Selling More, Keeping the Same", (one) => one.typical > 0 && !one.moved]];
        const line = (one) => `<button type="button" class="in-side" data-open="${safe(one.name)}"><span><b>${one.name}</b></span><b class="${one.moved > 0 ? "in-up" : one.moved < 0 ? "in-down" : ""}">${one.moved < 0 ? "−" : one.moved ? "+" : ""}$${Math.abs(one.moved).toFixed(1)}</b><i class="${one.moved < 0 ? "down" : "up"}" style="width:${Math.max(1, (Math.abs(one.moved) / most) * 100)}%"></i><small>keeps ${kept(one.margin)} of each $100, sales ${percent(one.typical)}</small></button>`;
        const lists = kinds.map(([name, fits]) => [name, seen.filter(fits).sort((a, b) => (name.endsWith("Less") ? a.moved - b.moved : b.moved - a.moved))]).filter(([, own]) => own.length);
        return `${block(title, `How much more or less of each $100 of sales the typical company keeps, ${short(data.quarter)} against ${short(yearBefore(data.quarter))}. ${both} of ${seen.length} industries sell more and keep more.`, "")}${lists.map(([name, own]) => block(`${name}: ${own.length}`, "", `<div class="in-lines">${own.map(line).join("")}</div>`)).join("")}<p class="in-note in-last">Profit here is operating profit: what is left after the costs of the business, before interest and taxes. Typical is the company in the middle.${missing.length ? ` Too few companies in ${missing.join(" and ")} state one.` : ""}</p>`;
    }
    return {
        html: `${block(title, `${months(data.quarter)} against ${months(yearBefore(data.quarter))}. ${say}`, `<div class="in-map"></div><p class="in-key">Each dot is an industry, larger for more companies. <b>Right:</b> its typical company sells more. <b>Up:</b> it keeps more of each $100 of sales than a year before. Press one to see its companies.</p>`)}
        ${block("What the Typical Company Keeps of Each $100 of Sales", "Operating profit: what is left after the costs of the business, before interest and taxes. The biggest improvement first.", table([["Industry"], ["Sales Growth", "", versus(short(data.quarter), short(yearBefore(data.quarter)))], ["Keeps of $100", "", short(data.quarter)], ["Change, $", "", `against ${short(yearBefore(data.quarter))}`], ["Companies That Keep More", "in-wide", `than in ${short(yearBefore(data.quarter))}`]], rows, 99) + `<p class="in-end">Typical is the company in the middle. ${data.named.reduce((sum, one) => sum + one.n - one.known, 0)} of ${data.named.reduce((sum, one) => sum + one.n, 0).toLocaleString("en-US")} companies don’t state an operating profit and aren’t counted here.${missing.length ? ` That leaves too few in ${missing.join(" and ")}.` : ""}</p>`)}`,
        wire(box) { map(box.querySelector(".in-map"), seen, open); },
    };
}

function map(box, all, open) {
    const wide = box.clientWidth, phone = wide < 560, high = phone ? 560 : 660, pad = { l: 8, r: 8, t: 34, b: 34 };
    const edge = (values, least) => { const low = Math.min(-least, ...values), top = Math.max(least, ...values), room = (top - low) * 0.09; return [low - room, top + room]; };
    const [x0, x1] = edge(all.map((one) => one.typical), phone ? 1.5 : 2), [y0, y1] = edge(all.map((one) => one.moved), 2);
    const x = (value) => pad.l + ((value - x0) / (x1 - x0)) * (wide - pad.l - pad.r), y = (value) => high - pad.b - ((value - y0) / (y1 - y0)) * (high - pad.t - pad.b);
    const dots = [...all].sort((a, b) => b.n - a.n).map((one) => ({ one, x: x(one.typical), y: y(one.moved), r: (phone ? 3 : 4) + Math.sqrt(one.n) * (phone ? 0.55 : 0.85) }));
    const size = phone ? 11.5 : 13, taken = dots.map((dot) => [dot.x - dot.r - 3, dot.y - dot.r - 2, dot.x + dot.r + 3, dot.y + dot.r + 2]);
    const free = (spot) => spot[0] > 2 && spot[2] < wide - 2 && spot[1] > pad.t && spot[3] < high - pad.b && !taken.some((other) => spot[0] < other[2] && spot[2] > other[0] && spot[1] < other[3] && spot[3] > other[1]);
    const corners = CORNERS.map(([text, right, up]) => { const cx = right > 0 ? wide - 6 : 6, cy = up > 0 ? 18 : high - pad.b - 8; return right < 0 && x(0) < text.length * size * 0.56 ? "" : `<text class="corner" x="${cx}" y="${cy}" text-anchor="${right > 0 ? "end" : "start"}">${text}</text>`; }).join("");
    taken.push([wide - 200, high - pad.b - 24, wide, high - pad.b], [x(0), pad.t, x(0) + 26, high - pad.b]);
    let marks = "";
    // The furthest from the middle of the crowd get their names first, as they are what the picture is about
    const [mx, my] = [middle(dots.map((dot) => dot.x)), middle(dots.map((dot) => dot.y))];
    for (const dot of [...dots].sort((a, b) => (Math.hypot(b.x - mx, b.y - my) + 6 * b.r) - (Math.hypot(a.x - mx, a.y - my) + 6 * a.r))) {
        const long = dot.one.name.length * size * 0.6, half = size * 0.62;
        const spots = [[dot.x + dot.r + 5, dot.y, "start", 0], [dot.x - dot.r - 5, dot.y, "end", -long], [dot.x, dot.y - dot.r - half - 3, "middle", -long / 2], [dot.x, dot.y + dot.r + half + 3, "middle", -long / 2], ...[-1, 1].flatMap((side) => [[dot.x + dot.r + 4, dot.y + side * (dot.r + half * 0.6), "start", 0], [dot.x - dot.r - 4, dot.y + side * (dot.r + half * 0.6), "end", -long]])];
        const spot = spots.find(([sx, sy, , off]) => free([sx + off, sy - half, sx + off + long, sy + half]));
        if (spot) { taken.push([spot[0] + spot[3], spot[1] - half, spot[0] + spot[3] + long, spot[1] + half]); marks += `<text class="name" x="${spot[0]}" y="${spot[1] + size * 0.35}" text-anchor="${spot[2]}">${dot.one.name}</text>`; }
    }
    const ticks = [-10, 0, 10, 20, 30].filter((value) => value > x0 && value < x1).map((value) => `<text x="${x(value)}" y="${high - 14}" text-anchor="middle">${value ? `${signed(value)}%` : "0% growth"}</text>`).join("") + [-6, -4, -2, 2, 4, 6, 8].filter((value) => y(value) > pad.t + 8 && y(value) < high - pad.b - 24 && !dots.some((dot) => Math.abs(dot.y - y(value)) < dot.r + 7 && dot.x - dot.r < x(0) + 28)).map((value) => `<text x="${x(0) + 5}" y="${y(value) + 4}">${value < 0 ? "−" : "+"}$${Math.abs(value)}</text>`).join("");
    box.innerHTML = `<svg width="${wide}" height="${high}" role="img" aria-label="Industries by sales growth and change of profit">
<rect class="good" x="${x(0)}" y="${pad.t - 22}" width="${wide - x(0)}" height="${y(0) - pad.t + 22}"/><rect class="poor" x="${x(0)}" y="${y(0)}" width="${wide - x(0)}" height="${high - pad.b - y(0)}"/>
<path d="M0 ${y(0)}H${wide}M${x(0)} ${pad.t - 22}V${high - pad.b}"/>${corners}${ticks}
${dots.map((dot, at) => `<circle data-at="${at}" tabindex="0" role="button" aria-label="${dot.one.name}: sales ${percent(dot.one.typical)}, keeps ${signed(dot.one.moved, 1)} dollars of each 100 more" class="${!dot.one.moved ? "flat" : dot.one.typical > 0 === dot.one.moved > 0 ? (dot.one.moved > 0 ? "up" : "down") : "mixed"}" cx="${dot.x}" cy="${dot.y}" r="${dot.r}"/>`).join("")}${marks}</svg><div class="in-tip" hidden></div>`;
    const tip = box.querySelector(".in-tip");
    const show = (circle) => {
        const { one, x: left, y: top, r } = dots[circle.dataset.at];
        tip.innerHTML = `<b>${one.name}</b><br>Typical sales growth ${percent(one.typical)}<br>Keeps ${kept(one.margin)} of $100, ${signed(one.moved, 1)} in a year`;
        tip.hidden = false;
        tip.style.left = `${Math.max(0, Math.min(wide - tip.offsetWidth, left - tip.offsetWidth / 2))}px`;
        tip.style.top = `${top - r - tip.offsetHeight - 8 < 0 ? top + r + 8 : top - r - tip.offsetHeight - 8}px`;
    };
    for (const circle of box.querySelectorAll("circle")) {
        circle.onpointerenter = circle.onfocus = () => show(circle);
        circle.onpointerleave = circle.onblur = () => { tip.hidden = true; };
        circle.onkeydown = (event) => { if (event.key === "Enter") open(dots[circle.dataset.at].one.name); };
    }
    // The nearest dot answers, as they lie close together and a finger is wide
    box.querySelector("svg").onclick = (event) => { const { left, top } = box.getBoundingClientRect(), far = (dot) => Math.hypot(dot.x - event.clientX + left, dot.y - event.clientY + top), dot = [...dots].sort((a, b) => far(a) - far(b))[0]; if (far(dot) < Math.max(22, dot.r)) open(dot.one.name); };
}

// ---------------------------------------------------------------- every company beside its industry

function companies(data, asked) {
    const mineList = mine(), found = data.companies.find((one) => one.ticker === asked.ticker), industry = found?.industry ?? data.industries.find((one) => one.name === asked.industry) ?? data.companies.find((one) => one.industry.name !== "All Others" && mineList.includes(one.ticker))?.industry ?? data.industries.find((one) => one.name === FIRST) ?? data.industries[0];
    const own = data.companies.filter((one) => one.industry === industry), mixed = industry.name === "All Others";
    const ranked = [...own].sort((a, b) => b.taken - a.taken), won = ranked.filter((one) => one.taken >= 0.1).slice(0, 5), lost = ranked.filter((one) => one.taken <= -0.1).slice(-5).reverse(), most = Math.max(...[...won, ...lost].map((one) => Math.abs(one.taken)));
    const line = (one) => `<div class="in-side"><span>${stock(one)}</span><b class="${one.taken > 0 ? "in-up" : "in-down"}">${one.taken < 0 ? "−" : "+"}$${Math.abs(+one.part.toFixed(1) - +(one.part - one.taken).toFixed(1)).toFixed(1)}</b><i class="${one.taken > 0 ? "up" : "down"}" style="width:${Math.max(2, (Math.abs(one.taken) / most) * 100)}%"></i><small>$${(one.part - one.taken).toFixed(1)} to $${one.part.toFixed(1)} of each $100</small></div>`;
    const place = found ? [...own].sort((a, b) => b.growth - a.growth).indexOf(found) + 1 : 0, gap = found ? found.growth - industry.typical : 0;
    const answer = found ? block(`${safe(found.name)} ${Math.abs(gap) < 1 ? "Grew Like" : gap > 0 ? "Grew Faster Than" : "Fell Behind"} the Typical ${mixed ? "Company" : "Company in Its Industry"}`, `Its sales in the quarter to ${day(found.end)} changed by ${percent(found.growth)} against the same months a year before. It was ${percent(industry.typical)} for the company in the middle${mixed ? " of those in no industry of ours" : ` of ${industry.name}`}.${found.newer ? ` It has a newer report, for the quarter to ${day(found.newer.end)}: ${percent(found.newer.growth)}.` : ""}`,
        `<div class="in-facts">${[[`${place} of ${own.length}`, "place by sales growth, 1 is the fastest"], [money(found.sales), `sales, quarter to ${day(found.end)}`], ...(found.margin === null ? [] : [[kept(found.margin), `kept of each $100 of sales, ${kept(found.marginBefore)} a year before`]]), ...(mixed ? [] : [[parts(found.part), `of the industry’s sales, ${parts(found.part - found.taken)} a year before`]])].map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>`, "in-mine") : "";
    const sides = mixed || !won.length || !lost.length ? "" : block(`${safe(won[0].name)} Gained the Most Share, ${safe(lost[0].name)} Lost the Most`, `Of every $100 sold by the ${own.length} listed companies in ${industry.name}: ${short(data.quarter)} against ${short(yearBefore(data.quarter))}.`,
        `<div class="in-sides"><div><h3>Gained Share</h3>${won.map(line).join("")}</div><div><h3>Lost Share</h3>${lost.map(line).join("")}</div></div><p class="in-end">A company can lose share and still grow. Buying another company counts as a gain.</p>`);
    const orders = { growth: (one) => one.growth, sales: (one) => one.sales, margin: (one) => one.margin ?? -1e9 };
    const list = (order) => table([["Company"], ["Sales", "in-wide", short(data.quarter)], ["Sales Growth", "", versus(short(data.quarter), short(yearBefore(data.quarter)))], ["Against Industry", "", "in points"], ["Keeps of $100", "", short(data.quarter)], ["Kept of $100", "in-wide", short(yearBefore(data.quarter))]], [...own].sort((a, b) => orders[order](b) - orders[order](a)).map((one) => `<tr${one === found ? ' class="on"' : ""}><td>${stock(one)}${ended(one)}</td><td class="in-wide">${money(one.sales)}</td><td>${colored(one.growth)}</td><td>${apart(one)}</td><td>${kept(one.margin)}</td><td class="in-wide in-soft">${kept(one.marginBefore)}</td></tr>`));
    return {
        html: `<div class="in-ask"><label class="in-pick">Industry <select>${data.industries.map((one) => `<option${one === industry ? " selected" : ""}>${one.name}</option>`).join("")}</select></label></div>${answer}${sides}
        ${block(`Every Listed Company in ${industry.name}`, `${months(data.quarter)} against ${months(yearBefore(data.quarter))}. The typical one grew ${percent(industry.typical)}. “Against Industry” is the difference to it. Companies with less than $25 million in sales a quarter aren’t in here.`, `<label class="in-pick">Sort by <select data-sort><option value="growth">Sales Growth</option><option value="sales">Sales</option><option value="margin">Keeps of $100</option></select></label><div data-list>${list("growth")}</div><p class="in-end">${months(data.quarter)} means quarters that ended ${around(data.quarter)}, as most of their days are in these months. Where one didn’t end with the calendar’s quarter, its last day is given. Growth can also come from buying another company, and a fall from selling a part.</p>`)}`,
        wire(box, go) {
            box.querySelector(".in-ask select").onchange = (event) => go("companies", { industry: event.target.value });
            box.querySelector("[data-sort]").onchange = (event) => { box.querySelector("[data-list]").innerHTML = list(event.target.value); fold(box); };
        },
    };
}

// ---------------------------------------------------------------- all quarters at once

const look = { table: false, growth: false, every: false }; // how the visitor left the 15 years
function grid(data) {
    const { quarters, all, rows, growth } = data.heat, end = quarters.length - 1, spots = quarters.map((_, at) => end - at).filter((at) => look.every || (end - at) % 4 === 0);
    const tone = (value) => (value === null ? "" : look.growth ? warmth(value) : value >= 90 ? "g3" : value >= 75 ? "g2" : value >= 60 ? "g1" : value > 40 ? "" : value > 25 ? "r1" : value > 10 ? "r2" : "r3");
    const values = (name) => (look.growth ? growth[name] : rows[name] ?? all), say = (value) => (value === null ? "–" : look.growth ? `${signed(value, 1)}%` : `${value}%`);
    const names = Object.keys(rows).sort((a, b) => (values(b).at(-1) ?? -1e9) - (values(a).at(-1) ?? -1e9));
    return `<table class="in-grid"><thead><tr><th>Industry</th>${spots.map((at) => `<th>${short(quarters[at]).split(" ")[1]}<small>${short(quarters[at]).split(" ")[0]}</small></th>`).join("")}</tr></thead><tbody>${["All Companies", ...names].map((name) => `<tr><td>${rows[name] ? `<button type="button" data-open="${safe(name)}">${name}</button>` : name}</td>${spots.map((at) => `<td class="${tone(values(name)[at])}">${say(values(name)[at])}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function sheet(data) {
    const { quarters } = data.heat, now = short(quarters.at(-1)).split(" ")[0], option = (value, text, on) => `<option value="${value}"${on ? " selected" : ""}>${text}</option>`;
    return `<div class="in-picks"><label class="in-pick">Show <select data-look="growth">${option("", "Companies That Sold More, %", !look.growth)}${option("1", "Typical Sales Growth", look.growth)}</select></label><label class="in-pick">Quarters <select data-look="every">${option("", `${now} of Each Year`, !look.every)}${option("1", "Every Quarter", look.every)}</select></label></div>
        <div class="in-roll" tabindex="0" role="region" aria-label="Table of 15 years">${grid(data)}</div><p class="in-end">Each column is a quarter against the same quarter a year before, the newest first. ${look.growth ? "Typical is the growth of the company in the middle." : "The percentage counts companies, not how fast they grew."} A dash means too few companies.</p>`;
}

function history(data) {
    const { quarters, rows } = data.heat, every = innerWidth <= 640 ? 4 : 2;
    const tone = (value) => (value === null ? "none" : value >= 90 ? "u3" : value >= 75 ? "u2" : value >= 60 ? "u1" : value > 40 ? "flat" : value > 25 ? "d1" : value > 10 ? "d2" : "d3");
    const names = Object.keys(rows).sort((a, b) => rows[b].at(-1) - rows[a].at(-1)), years = quarters.map((quarter) => (quarter.endsWith("Q1") && quarter.slice(0, 4) % every === 0 ? quarter.slice(0, 4) : ""));
    const cells = (values) => values.map((value) => `<i class="${tone(value)}"></i>`).join("");
    const lowest = names.map((name) => { const values = rows[name], low = Math.min(...values.filter((value) => value !== null)); return { name, low, at: values.indexOf(low) }; }).filter((one) => !quarters[one.at].startsWith("2020")).sort((a, b) => a.low - b.low)[0];
    const say = (name, at) => { const value = (rows[name] ?? data.heat.all)[at]; return `<b>${name}, ${months(quarters[at])}:</b> ${value === null ? "too few companies" : `${value}% sold more than a year before`}${rows[name] ? `<button type="button" data-open="${safe(name)}">See Its Companies</button>` : ""}`; };
    const line = (name, values) => `<div data-row="${safe(name)}"${rows[name] ? "" : ' class="in-all"'}><b>${name}</b><div>${cells(values)}</div><em>${values.at(-1)}%</em></div>`;
    const swap = `<div class="in-swap">${[["picture", "Picture"], ["table", "Table"]].map(([as, text]) => `<button type="button" data-as="${as}" aria-pressed="${(as === "table") === look.table}">${text}</button>`).join("")}</div>`;
    return {
        html: `${block("When Whole Industries Shrank, and When They Came Back", look.table ? `${short(quarters[0])} to ${short(quarters.at(-1))}, for all companies and each industry. Green: most sold more than a year before. Red: most sold less.` : `Each box is a quarter, ${short(quarters[0])} to ${short(quarters.at(-1))}. Green: most companies sold more than a year before. Red: most sold less. Press a box to read it. Marked: the worst outside the pandemic.`,
            `${swap}${look.table ? `<div data-sheet>${sheet(data)}</div>` : `<p class="in-key in-tones"><span>Sold more:</span>${[["d3", "up to 10%"], ["d2", "to 25%"], ["d1", "to 40%"], ["flat", "about half"], ["u1", "from 60%"], ["u2", "from 75%"], ["u3", "from 90%"], ["none", "empty: too few"]].map(([kind, text]) => `<span><i class="${kind}"></i>${text}</span>`).join("")}</p><p class="in-read" aria-live="polite">${say(lowest.name, lowest.at)}</p><div class="in-heat" style="--n:${quarters.length}"><div class="in-years"><span></span><div>${years.map((year) => `<em>${year}</em>`).join("")}</div><em>${short(quarters.at(-1)).slice(0, 7)}</em></div>${line("All Companies", data.heat.all)}${names.map((name) => line(name, rows[name])).join("")}</div>`}`)}
        ${data.get ? block("Take the Numbers With You", `Every quarter since ${quarters[0].slice(0, 4)}: how many companies, how many sold more, and the typical growth. One industry per file, for Excel.`, `<label class="in-pick">Industry <select data-file>${["All Companies", ...Object.keys(rows)].map((name) => `<option>${name}</option>`).join("")}</select></label><div class="in-get"></div>`) : ""}`,
        wire(box, go) {
            for (const button of box.querySelectorAll("[data-as]")) button.onclick = () => { look.table = button.dataset.as === "table"; go("history", { again: true }); };
            box.addEventListener("change", ({ target }) => { if (target.dataset.look) { look[target.dataset.look] = !!target.value; box.querySelector("[data-sheet]").innerHTML = sheet(data); } });
            if (!look.table) drawn(box);
            const pick = box.querySelector("[data-file]");
            if (!pick) return;
            const put = () => { box.querySelector(".in-get").innerHTML = data.get.replaceAll("-NAME", `-${pick.value.toLowerCase().replace(/[^a-z]+/g, "-")}`); };
            pick.onchange = put;
            put();
        },
    };
    function drawn(box) {
        const read = box.querySelector(".in-read"), first = [...box.querySelectorAll("[data-row]")].find((row) => row.dataset.row === lowest.name);
        let on = null;
        const mark = (cell) => { on?.classList.remove("on"); on = cell; on.classList.add("on"); };
        mark(first.querySelector("div").children[lowest.at]);
        // Where in the row, not which box: on a phone a box is thinner than a finger
        box.querySelector(".in-heat").onpointermove = box.querySelector(".in-heat").onpointerdown = (event) => {
            const boxes = event.target.closest("[data-row] > div");
            if (!boxes) return;
            const { left, width } = boxes.getBoundingClientRect(), at = Math.max(0, Math.min(quarters.length - 1, Math.floor(((event.clientX - left) / width) * quarters.length)));
            mark(boxes.children[at]);
            read.innerHTML = say(boxes.parentElement.dataset.row, at);
        };
    }
}

// ---------------------------------------------------------------- the frame

function fold(box) {
    for (const one of box.querySelectorAll("table[data-first]:not([data-done])")) {
        const rows = [...one.tBodies[0].rows], first = +one.dataset.first;
        one.dataset.done = "";
        if (rows.length <= first + 2) continue;
        rows.slice(first).forEach((row) => { row.hidden = !row.classList.contains("on"); });
        const more = Object.assign(document.createElement("button"), { type: "button", className: "in-more", textContent: `Show All ${rows.length}` });
        more.onclick = () => { rows.forEach((row) => { row.hidden = false; }); more.remove(); };
        one.after(more);
    }
}

// What sales.js, the page itself since January 2, 2027, shares with this one. What is drawn below is the page before it, which only shows without sent.next or when sales.js doesn't load
const TOOLS = { prepared, mine, visited, map, middle, safe, MONTHS };

export default function ({ data: sent, parentElement: root }) {
    if (root.dataset.drawn) return;
    root.dataset.drawn = "1";
    if (sent.next) { import(sent.next).then(({ default: run }) => run({ data: sent, parentElement: root, tools: TOOLS })).catch((error) => { console.error(error); if (!root.querySelector(".sales")) older(sent, root); }); return; }
    older(sent, root);
}

function older(sent, root) {
    const box = root.appendChild(document.createElement("div"));
    box.className = "in";
    box.innerHTML = `<div class="in-tabs" role="tablist">${VIEWS.map(([key, name, brief]) => `<button type="button" role="tab" data-view="${key}" aria-label="${name}">${brief ? `<span class="in-long">${name}</span><span class="in-narrow">${brief}</span>` : name}${key === "reported" || key === "mine" ? `<u class="in-new" data-new="${key}" hidden></u>` : ""}</button>`).join("")}</div><div class="in-now"></div><div class="in-view" role="tabpanel"></div>`;
    const inside = box.querySelector(".in-view");
    let data = null;
    const draw = () => {
        const asked = new URLSearchParams(location.search), view = VIEWS.some(([key]) => key === asked.get("view")) ? asked.get("view") : asked.get("company") || asked.get("industry") ? "companies" : "overview";
        box.dataset.at = view;
        for (const tab of box.querySelectorAll("[data-view]")) { tab.setAttribute("aria-selected", String(tab.dataset.view === view)); if (tab.dataset.view === view) tab.parentElement.scrollLeft = tab.offsetLeft - tab.parentElement.offsetLeft - 40; }
        const first = document.querySelector(".st-key-signs");
        if (first) first.style.display = view === "overview" ? "" : "none";
        inside.replaceChildren();
        if (!data && view === "overview") return;
        if (!data) { inside.innerHTML = '<p class="in-note">Loading the numbers…</p>'; return; }
        const made = view === "overview" ? "" : view === "mine" ? yours(data) : view === "next" ? ahead(data) : view === "quarters" ? quarters(data) : view === "reported" ? reported(data) : view === "profit" ? profit(data, (name) => go("companies", { industry: name })) : view === "companies" ? companies(data, { industry: asked.get("industry"), ticker: asked.get("company")?.toUpperCase() }) : history(data);
        const part = inside.appendChild(document.createElement("div"));
        part.innerHTML = made.html ?? made;
        made.wire?.(part, go);
        const rest = document.querySelector(".st-key-signs .in-rest");
        if (rest && view === "overview") { rest.innerHTML = overview(data); rest.onclick = press; }
        mark(view);
        if (view === "overview") shorten();
        fold(part);
    };
    const mark = (view) => {
        const badge = box.querySelector('[data-new="mine"]'), count = view === "mine" ? 0 : visited(data).news.length;
        badge.textContent = count;
        badge.hidden = !count;
    };
    const go = (view, { industry, ticker, again } = {}) => {
        if (again) { draw(); return; }
        const address = new URL(location.href);
        for (const key of ["view", "industry", "company"]) address.searchParams.delete(key);
        if (view !== "overview") address.searchParams.set("view", view);
        if (ticker) address.searchParams.set("company", ticker); else if (industry) address.searchParams.set("industry", industry);
        if (address.href === location.href) return;
        window.history.replaceState({ ...window.history.state, industries: true, at: scrollY }, "");
        window.history.pushState({ ...window.history.state, at: 0 }, "", address);
        draw();
        if (box.getBoundingClientRect().top < 0) box.scrollIntoView();
    };
    const press = (event) => {
        const { view, open, company, to } = event.target.closest("[data-view], [data-open], [data-company], [data-to]")?.dataset ?? {};
        if (view ?? to) go(view ?? to);
        else if (open ?? company) go("companies", { industry: open, ticker: company });
    };
    box.addEventListener("click", press);
    // Back and Forward between the tabs of this page. The site's own answer would load the page again
    addEventListener("popstate", function back(event) {
        if (!box.isConnected) { removeEventListener("popstate", back, true); return; }
        if (!event.state?.industries || !location.pathname.endsWith("industry-sales")) return;
        event.stopImmediatePropagation();
        draw();
        const there = () => { if (box.isConnected) scrollTo(0, event.state.at ?? 0); };
        there();
        requestAnimationFrame(() => requestAnimationFrame(there)); // the browser puts back its own guess after this
    }, true);
    // On a phone the overview's long list starts with ten industries, in whichever order was chosen
    let whole = false;
    const shorten = () => {
        const list = document.querySelector(".st-key-signs .sg-rows");
        if (!list || innerWidth > 640 || whole) return;
        const rows = [...list.children].sort((a, b) => getComputedStyle(a).order - getComputedStyle(b).order), button = list.parentElement.querySelector(".in-more") ?? Object.assign(document.createElement("button"), { type: "button", className: "in-more", textContent: `Show All ${rows.length} Industries` });
        rows.forEach((row, at) => { row.style.display = at < ROWS - 2 ? "" : "none"; });
        list.after(button);
        button.onclick = () => { whole = true; button.remove(); rows.forEach((row) => { row.style.display = ""; }); };
        list.parentElement.onchange = shorten;
        const lesson = document.querySelector(".st-key-signs .sg-lesson");
        if (lesson && !lesson.dataset.seen) { lesson.dataset.seen = "1"; lesson.open = false; }
    };
    // The overview's own links to a tab, so that Back finds the page as it was left
    document.querySelector("main, #page")?.addEventListener("click", (event) => {
        const link = event.target.closest?.('.st-key-signs a[href^="industry-sales?"]');
        if (!link || !box.isConnected || !data || event.metaKey || event.ctrlKey) return;
        event.preventDefault();
        event.stopPropagation();
        const asked = new URLSearchParams(link.search);
        go(asked.get("view"), { industry: asked.get("industry") });
    }, true);
    const search = () => {
        const { companies: all } = data, now = box.querySelector(".in-now");
        now.innerHTML = `${strip(data)}<label class="in-pick in-find">Find a company <input type="text" list="in-names" placeholder="Name or symbol" autocomplete="off"></label><datalist id="in-names">${all.map((one) => `<option value="${safe(one.ticker)}">${safe(one.name)}</option>`).join("")}</datalist>`;
        const field = now.querySelector("input");
        field.onchange = () => {
            const typed = field.value.trim().toLowerCase(), found = typed && (all.find((one) => one.ticker.toLowerCase() === typed) ?? all.find((one) => one.name.toLowerCase().startsWith(typed)));
            if (found) { field.value = ""; go("companies", { ticker: found.ticker }); } else if (typed) { field.setCustomValidity("Not in this list. It holds listed companies with $25 million or more in sales a quarter, without banks, insurers and property."); field.reportValidity(); }
        };
        field.oninput = () => field.setCustomValidity("");
    };
    const ready = (found) => { data = prepared({ ...found, get: sent.get }); const tab = short(data.next).split(" ")[0], newest = box.querySelector('[data-view="next"]'); newest.innerHTML = `<span class="in-long">${tab} So Far</span><span class="in-narrow">${tab}</span>`; newest.setAttribute("aria-label", `${months(data.next)} So Far`); const count = box.querySelector('[data-new="reported"]'); count.textContent = data.fresh.length; count.hidden = !data.fresh.length; search(); draw(); };
    draw();
    if (!sent.file) return ready(sent);
    fetch(sent.file).then((answer) => { if (!answer.ok) throw new Error(answer.status); return answer.json(); }).then(ready).catch(() => { inside.innerHTML = '<p class="in-note">The numbers couldn’t be loaded. Please load the page again.</p>'; });
}
