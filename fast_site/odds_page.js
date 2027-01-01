// What odds.js sends at /admin/takeovers: one file with its styles and its code. ONCE and FONT are filled in by admin.js, which puts it in the site's frame.
// Names of companies are set as text and never as HTML. No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Takeover Odds: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--muted:#555;--line:#dedede;--edge:#b3b3b3;--soft:#efefef;--bar:#c4c4c4;--up:#08804f;--down:#cf2b2b;--mid:#b36b00}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--edge:#5b6166;--soft:#23272a;--bar:#53595e;--up:#3fc48a;--down:#f07b7b;--mid:#e0a03c}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--page);color:var(--ink);font:400 15px/1.45 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1180px;margin:0 auto;padding:12px 20px 64px}p,h1,h2,dl,dd,dt{margin:0}a{color:inherit;text-underline-offset:3px}button,select,input{font:inherit;color:inherit}button{cursor:pointer}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.tabs{display:flex;gap:26px;border-bottom:1px solid var(--line)}.tabs button{background:none;border:0;border-bottom:2px solid transparent;border-radius:0;padding:10px 0;min-height:44px;color:var(--muted);font-weight:600;margin-bottom:-1px}.tabs button[aria-selected=true]{color:var(--ink);border-color:var(--ink)}
h1{font-size:30px;line-height:1.18;letter-spacing:-.022em;font-weight:700;margin-top:22px;text-wrap:balance;max-width:28em}h2{font-size:18px;line-height:1.3;font-weight:600;letter-spacing:-.01em;text-wrap:balance}
.sub{color:var(--muted);margin-top:8px;max-width:70em;text-wrap:pretty}
.long{margin-top:24px}.cols{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin-top:10px}.cols button{background:none;border:0;border-radius:10px;padding:8px 4px 6px;display:grid;grid-template-rows:132px auto auto auto;text-align:center;min-width:0}.cols button:hover,.cols button[aria-pressed=true]{background:var(--soft)}
.stack{display:flex;flex-direction:column;justify-content:flex-end;gap:2px}.stack i{display:block;background:var(--bar);width:64%;margin:0 auto}.stack i{border-radius:4px 4px 0 0}.stack .lost{background:var(--down);opacity:.45}.cols button:last-child .lost{opacity:1}.stack b{font-size:17px;margin-bottom:4px}
.cols .when{border-top:1px solid var(--edge);margin:0 -10px;padding-top:7px;font-weight:600;font-size:14px;white-space:nowrap}.cols .part{font-size:14px;color:var(--muted)}.cols .today{color:var(--ink)}
.tools{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px;align-items:center}.pills{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none}.pills::-webkit-scrollbar{display:none}.pills button,.more{border:1px solid var(--line);border-radius:20px;padding:5px 14px;min-height:36px;background:none;font-size:14px;font-weight:500;color:var(--muted);white-space:nowrap}.pills button[aria-pressed=true]{border-color:var(--ink);background:var(--soft);color:var(--ink)}
.tools .rest{display:flex;gap:10px;margin-left:auto}.tools input{font-size:14px;background:var(--page);border:1px solid var(--edge);border-radius:10px;padding:6px 12px;min-height:38px;min-width:0;width:260px}
.note{color:var(--muted);font-size:14px;margin-top:3px}#whys{order:3;width:100%}.said{color:var(--muted);font-size:14px;margin-top:12px;display:flex;gap:12px;align-items:center;justify-content:space-between}.said p{display:flex;gap:12px;flex-wrap:wrap}.picks{display:flex;gap:16px}.picks select{background:var(--page);border:0;border-radius:6px;color:var(--ink);font-size:14px;font-weight:500;min-height:36px;padding:0 2px;cursor:pointer}.said button{background:none;border:0;padding:0;text-decoration:underline;text-underline-offset:3px;min-height:24px}
.heads,.row summary{display:grid;gap:0 20px;align-items:center}.past .heads,.past summary{grid-template-columns:minmax(0,1fr) 92px 92px 200px 116px 176px}.now .heads,.now summary{grid-template-columns:minmax(0,1fr) 80px 150px 156px 150px 62px 152px}.odd{display:grid;font-size:14px}.close{font-size:14px}
.heads{color:var(--muted);font-size:13px;line-height:1.3;padding:14px 26px 8px 0;align-items:end}.heads .n,.n{text-align:right}
.row{border-top:1px solid var(--line)}.row summary{list-style:none;cursor:pointer;padding:11px 26px 11px 0;position:relative;min-height:44px}.row summary::-webkit-details-marker{display:none}.row summary::after{content:"";position:absolute;right:5px;top:50%;width:7px;height:7px;border:solid var(--muted);border-width:0 1.5px 1.5px 0;transform:translateY(-70%) rotate(45deg)}.row[open] summary::after{transform:translateY(-30%) rotate(225deg)}
.co{min-width:0;display:flex;gap:10px;align-items:center}.co>span{min-width:0}.name{font-weight:600;display:block}.by{color:var(--muted);font-size:13.5px;display:block}.logo{display:grid;place-items:center;font-size:13px;font-weight:600;color:var(--muted);width:28px;height:28px;border-radius:7px;object-fit:contain;background:var(--soft);flex:none}
.time{display:grid;gap:5px;font-size:14px}.time i{display:block;height:5px;border-radius:3px;background:var(--bar);min-width:3px}.time .r2,.time .r3{background:var(--down)}.time .r1{background:var(--mid)}.time .cut{mask-image:linear-gradient(90deg,#000 80%,transparent)}.dates{display:none}
.end{font-weight:600;font-size:14px;display:flex;gap:7px;align-items:center;white-space:nowrap}.end::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--up);flex:none}.end.r1::before{background:var(--mid)}.end.r2::before{background:var(--down)}.end.r2{color:var(--down)}.big{font-weight:600}.bad{color:var(--down);font-weight:600}.weak{color:var(--muted);font-size:13.5px}
.story{padding:2px 26px 18px 0}.story>p{font-size:16px;margin-bottom:12px;text-wrap:pretty}.story dl{display:grid;grid-template-columns:210px minmax(0,1fr);gap:7px 20px;font-size:14px}.story dt{color:var(--muted)}.both{display:grid;grid-template-columns:minmax(0,1fr) 520px;gap:36px;align-items:start}.both dl{grid-template-columns:190px minmax(0,1fr)}figure{margin:0}figcaption{font-size:14px;font-weight:600}.price{display:block;width:100%;height:auto;font-size:13px;fill:var(--muted)}.price .line{fill:none;stroke:var(--ink);stroke-width:1.75;stroke-linejoin:round}.price .offer{stroke:var(--up);stroke-width:1.5;stroke-dasharray:5 4}.price .strong{fill:var(--up);font-weight:600;paint-order:stroke;stroke:var(--page);stroke-width:5px;stroke-linejoin:round}.price .grid{stroke:var(--line)}.price .mark{stroke:var(--edge)}.links{display:flex;gap:20px;flex-wrap:wrap;margin-top:12px;font-size:14px}
.more{border-radius:10px;color:var(--ink);margin-top:14px;min-height:40px}.none{color:var(--muted);padding:18px 0;border-top:1px solid var(--line)}
.how{margin-top:32px;border-top:1px solid var(--line);padding-top:12px}.how summary{cursor:pointer;font-weight:600;padding:8px 0}.how p{color:var(--muted);font-size:14px;max-width:74em;margin-bottom:8px}
@media(max-width:760px){body{font-size:16px}main{padding:4px 16px 56px}h1{font-size:25px;margin-top:16px}.sub{font-size:15px;margin-top:6px}.long{margin-top:18px}h2{font-size:17px}.cols{gap:2px;margin-top:4px}.cols button{grid-template-rows:96px auto auto auto;padding:6px 0}.cols .when{margin:0 -1px;font-size:13px;padding-top:5px}.cols .part{font-size:12.5px;letter-spacing:-.02em;white-space:nowrap}
.tools{margin-top:16px;gap:10px}.pills{width:100%}#whys{order:0;gap:6px}#whys button{padding:5px 11px}.now .pills button{padding:5px 11px}.pills button{min-height:44px;padding:5px 13px}.tools .rest{width:100%;margin:0}.tools input{width:100%;min-height:44px;font-size:16px}.picks{gap:6px;min-width:0}.picks select{min-height:44px;font-size:15px;min-width:0;max-width:128px}.many,.word{display:none}
.heads{display:none}.past summary,.now summary{grid-template-columns:minmax(0,1fr) auto;gap:3px 12px;padding:13px 0}.past summary,.now summary{padding-right:20px}.row summary::after{top:23px;right:3px}.day{display:none}.past .n{grid-area:3/2;align-self:start;font-size:14px;color:var(--muted)}.past .n.un{display:none}.time{grid-column:1/-1;gap:6px;color:var(--muted)}.dates{display:inline}.past .time{grid-column:1/-1;grid-row:3}.past .co{grid-area:1/1/3/2}.past summary>span:last-child{grid-area:1/2/3/3;align-self:start;padding-top:2px;text-align:right}.end{justify-content:flex-end}.now .cost{grid-area:3/1;text-align:left;font-size:14px;margin-top:3px}.now .co{grid-area:1/1/3/2}.now .gap{grid-area:1/2;font-size:17px}.now .time{grid-area:2/2;text-align:right;font-size:14px}.now .time i{display:none}.now .next{grid-area:4/1;font-size:14px;color:var(--muted)}.now .next .by{display:inline}.now .close{display:none}.now .odd{grid-area:3/2/5/3;align-self:start;margin-top:3px}.tools+#open{margin-top:12px}.short{display:inline!important}.wide{display:none}
.story{padding:0 0 16px}.both{display:block}.both>:last-child{margin-top:12px}.story dl{grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:8px 14px;font-size:15px}.links{gap:0 22px;margin-top:4px;font-size:15px}.links a{padding:10px 0}.said p{gap:10px;flex-wrap:nowrap;white-space:nowrap}.said .many{display:none}.said{margin-top:4px}.press{display:none}.more{width:100%;min-height:46px}}
.short{display:none}
</style><script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script></head><body><main>
<div class="tabs" role="tablist"><button type="button" role="tab" id="tabPast" aria-controls="past">Past Takeovers</button><button type="button" role="tab" id="tabNow" aria-controls="now">Open Today</button></div>
<h1 id="answer">Takeover Odds</h1><p class="sub" id="about"></p>
<p id="wait" class="sub" role="status">One moment…</p>
<div id="past" class="past" role="tabpanel" aria-labelledby="tabPast" hidden>
<div class="long"><h2 id="longTitle"></h2><p class="note" id="longNote"></p><div class="cols" id="cols" role="group" aria-label="Failed, by how long it had been open"></div></div>
<div class="tools"><div class="pills" id="ends" role="group" aria-label="How it ended"></div><div class="pills" id="whys" role="group" aria-label="Why it failed" hidden></div><div class="rest"><input id="find" type="search" placeholder="Company or buyer" aria-label="Find a company or a buyer" autocomplete="off"></div></div>
<div class="said"><p id="said" role="status"></p><div class="picks"><select id="year" aria-label="Year of signing"></select><select id="order" aria-label="Sort by"></select></div></div><div id="list"></div></div>
<div id="now" class="now" role="tabpanel" aria-labelledby="tabNow" hidden>
<div class="tools"><div class="pills" id="sorts" role="group" aria-label="Sort by"></div><div class="rest"><input id="findNow" type="search" placeholder="Company or buyer" aria-label="Find an open offer" autocomplete="off"></div></div>
<div id="open"></div></div>
<details class="how" id="howBox" hidden><summary>How This Was Counted, and What It Doesn't Prove</summary><div id="how"></div></details>
</main>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const one = Object.assign(document.createElement(tag), about); one.append(...inside.filter((part) => part !== null && part !== undefined)); return one; };
const MONTH = 30.4, LEAST = 1.1, STEP = 25, ENDS = ["Finished", "Better Offer", "Failed"], BRIEF = ["regulators or a court", "shareholders", "money or a crisis", "another reason"];
const number = (value) => value.toLocaleString("en-US");
const dollars = (value) => "$" + value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dayOf = (text, short) => new Date(text + "T12:00:00Z").toLocaleDateString("en-US", short ? { month: "short", year: "numeric", timeZone: "UTC" } : { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const lasted = (days) => { const months = Math.floor(days / MONTH); return days < MONTH ? days + (days === 1 ? " day" : " days") : months + (months === 1 ? " month" : " months"); };
const signed = (percent) => (percent < 0 ? "−" : "+") + Math.abs(percent).toLocaleString("en-US", { maximumFractionDigits: 0 }) + "%";
const CLEAR = 0.05; // so much more than the past before a doubt is called clear, as waiting alone costs a little
const plain = (text) => text.toLowerCase().normalize("NFD").replace(/[^a-z0-9& ]/g, "");
async function ask(path) {
    const answer = await fetch(path).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); }
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok || !found) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}

/** What today's price says about failing, 0 to 1, or the reason why it can't be read. At the price before the offer it would be 1, at the offer 0. */
function feared(one) {
    if (one.shares) return "Paid in shares";
    if (one.before === null) return "Old price unknown";
    if (one.worth < one.before * LEAST) return "Near the old price";
    if (one.price > one.worth * 1.005) return "Above the offer";
    return Math.min(Math.max((one.worth - one.price) / (one.worth - one.before), 0), 1);
}

const logoOf = (one) => { const pic = el("img", { className: "logo", src: "/logos/" + one.ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp", alt: "", loading: "lazy" }); pic.addEventListener("error", () => pic.replaceWith(el("span", { className: "logo", textContent: one.company[0], ariaHidden: "true" })), { once: true }); return pic; };
const cell = (name, ...inside) => el("span", { className: name }, ...inside);
const heads = (names) => el("div", { className: "heads" }, ...names.map(([text, name = ""]) => el("span", { className: name, textContent: text })));
const facts = (list) => el("dl", {}, ...list.filter(([, what]) => what).flatMap(([name, what]) => [el("dt", { textContent: name }), el("dd", {}, what)]));
const sec = (path, words) => (path ? el("a", { href: "https://www.sec.gov/Archives/edgar/data/" + path, target: "_blank", rel: "noopener", textContent: words }) : null);
const pressed = (box, at) => [...box.children].forEach((one, n) => one.setAttribute("aria-pressed", n === at));
/** The price as a line, [[day, price]], with the offer, [price, word, from which day, [[day, price] of a change]], and what happened on which day. */
function picture(points, [level, word, since = points[0][0], changes = []], marks, name) {
    const wide = innerWidth < 761 ? Math.min(innerWidth - 24, 560) : 520, high = 190, top = 26, foot = 24, side = 4, scale = 46, last = points.at(-1);
    const all = [...points.map((one) => one[1]), ...(level ? [level] : [])], most = Math.max(...all), least = Math.min(...all) - (most - Math.min(...all)) * 0.06;
    const x = (day) => side + (day - points[0][0]) / (last[0] - points[0][0]) * (wide - side - scale), y = (price) => top + (most - price) / (most - least || 1) * (high - top - foot);
    const svg = (tag, about, text) => { const one = document.createElementNS("http://www.w3.org/2000/svg", tag); Object.entries(about).forEach(([key, value]) => one.setAttribute(key, value)); if (text) one.textContent = text; return one; };
    const box = svg("svg", { viewBox: "0 0 " + wide + " " + high, class: "price", role: "img", "aria-label": name });
    marks.forEach(([day, what]) => { const right = x(day) > wide / 2; box.append(...(day === last[0] ? [] : [svg("line", { x1: x(day), x2: x(day), y1: level ? top : top, y2: high - foot, class: "mark" })]), svg("text", { x: x(day), y: high - 6, "text-anchor": right ? "end" : "start" }, what)); });
    const step = [0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find((one) => (most - least) / one <= 4) ?? (most - least) / 3;
    for (let price = Math.ceil(least / step) * step; price <= most; price += step) box.append(svg("line", { x1: side, x2: wide - scale, y1: y(price), y2: y(price), class: "grid" }), svg("text", { x: wide, y: y(price) + 4, "text-anchor": "end" }, "$" + (step < 1 ? price.toFixed(2) : number(price))));
    const levels = level ? [[since, level], ...changes] : [];
    levels.forEach(([day, price], at) => box.append(svg("line", { x1: x(day), x2: x(levels[at + 1]?.[0] ?? last[0]), y1: y(price), y2: y(price), class: "offer" })));
    box.append(svg("path", { d: points.map(([day, price], at) => (at ? "L" : "M") + x(day).toFixed(1) + " " + y(price).toFixed(1)).join(""), class: "line" }));
    if (level) {
        const end = levels.at(-1)[1], near = (part) => Math.min(...part.map((one) => Math.abs(y(one[1]) - y(end) + 12))), third = Math.ceil(points.length * 0.35), left = since === points[0][0] && !changes.length && near(points.slice(0, third)) >= near(points.slice(-third));
        box.append(svg("text", { x: left ? side : wide - scale, y: y(end) - 7, "text-anchor": left ? "start" : "end", class: "strong" }, word + " " + dollars(end)));
        if (changes.length) box.append(svg("text", { x: x(changes[0][0]) + 6, y: y(level) + 5, class: "strong" }, dollars(level)));
    }
    return el("figure", {}, el("figcaption", { textContent: name }), box);
}
/** A row that opens. What is inside is only made when it opens. */
function opening(summary, story) {
    const row = el("details", { className: "row" }, el("summary", {}, ...summary));
    row.addEventListener("toggle", () => { if (row.open && row.children.length === 1) row.append(story()); });
    return row;
}
function length(days, longest, kind, more) { const bar = el("i", { className: "r" + kind }); bar.style.width = Math.max(Math.min(days / longest, 1) * 100, 1) + "%"; if (days > longest) bar.classList.add("cut"); return cell("time", el("span", {}, lasted(days), more), bar); }

try {
    const [past, now] = await Promise.all([ask("/admin/takeovers/past"), ask("/takeovers.json")]);
    const all = past.list.map(([company, buyer, kind, start, end, days, cash, shares, above, why, note, filed, winner, paper, report, after]) => ({ company, buyer, kind, start, end, days, cash, shares, above, why, note, filed, winner, paper, report, after, words: plain(company + " " + buyer + " " + (winner ?? "")) }));
    const of100 = (part) => Math.round(part / past.total * 100), waits = past.waits.map(([month, failed, many]) => ({ month, failed, all: many, of: Math.round(failed / many * 100) })), last = waits.at(-1);

    // ------------------------------------------------------------ past takeovers
    const WAITS = waits.map((one) => ({ ...one, from: one.month * MONTH, name: one.month === 0 ? "At Signing" : one.month === 12 ? "1 Year" : one.month + " Months" }));
    const longest = 800, tall = innerWidth < 761 ? 66 : 100;
    const chosen = { end: -1, why: -1, length: -1, shown: STEP };
    $("longTitle").textContent = "After a Year of Waiting, " + last.of + " of 100 Fail";
    const [low, high] = range(last).map((one) => Math.round(one * 100));
    $("longNote").textContent = "Of 100 still open then, how many failed. After a year the true share could be " + low + " to " + high;
    $("cols").append(...WAITS.map((one, at) => {
        const bar = el("i", { className: "lost" }), button = el("button", { type: "button", ariaLabel: one.name + ": " + one.failed + " of " + number(one.all) + " failed. Show those that took at least this long" }, el("span", { className: "stack" }, el("b", { textContent: one.of }), bar), el("span", { className: "when", textContent: one.name }), el("span", { className: "part", textContent: one.failed + " of " + number(one.all) }), el("span", { className: "part today" }));
        bar.style.height = one.of / last.of * tall + "px";
        button.addEventListener("click", () => { chosen.length = chosen.length === at ? -1 : at; draw(true); });
        return button;
    }));

    const known = new Map(past.known.map((name, at) => [name, at])), rank = (one) => known.get(one.company) ?? 1e6;
    const ORDERS = [["Best Known", (a, b) => rank(a) - rank(b) || (a.end < b.end ? 1 : -1)], ["Newest", (a, b) => (a.start < b.start ? 1 : -1)], ["Longest", (a, b) => b.days - a.days], ["Shortest", (a, b) => a.days - b.days], ["Highest Premium", (a, b) => (b.above ?? -1) - (a.above ?? -1)]];
    $("order").append(...ORDERS.map(([name], at) => el("option", { value: at, textContent: name })));
    $("year").append(el("option", { value: "", textContent: "All Years" }), ...[...new Set(all.map((one) => one.start.slice(0, 4)))].sort().reverse().map((year) => el("option", { value: year, textContent: year })));
    const pill = (text, press) => { const one = el("button", { type: "button", textContent: text }); one.addEventListener("click", press); return one; };
    $("ends").append(...["All", ...ENDS].map((name, at) => pill(name, () => { chosen.end = at - 1; chosen.why = -1; draw(true); })));
    [...$("ends").children].forEach((one, at) => { if (at) one.append(el("span", { className: "many", textContent: " " + number(all.filter((row) => row.kind === at - 1).length) })); });
    $("whys").append(...["Any Reason", "Regulators or Court", "Shareholders", "Money", "Other"].map((name, at) => pill(name + (at ? " " + all.filter((one) => one.why === at - 1).length : ""), () => { chosen.why = at - 1; draw(true); })));

    const paid = (one) => (typeof one.shares === "string" ? one.shares : one.shares === null ? (one.cash === null ? null : dollars(one.cash) + " in cash") : (() => {
        const [many, how] = Array.isArray(one.shares) ? one.shares : [one.shares, "and"], stock = many === 1 ? "one share of the buyer" : many + " shares of the buyer";
        return one.cash === null ? stock[0].toUpperCase() + stock.slice(1) : how ? dollars(one.cash) + " in cash " + how + " " + stock : "Cash and shares of the buyer";
    })());
    function story(one) {
        const then = one.after && { before: one.after[0], price: one.after[1], market: one.after[3], paid: one.after[4] }; // market and paid with the dividends of that time
        const about = [facts([
            ["Signed", dayOf(one.start)], [one.kind === 0 ? "Finished" : one.kind === 1 ? "Dropped for a Better Offer" : "Called Off", dayOf(one.end) + ", after " + number(one.days) + (one.days === 1 ? " day" : " days")],
            ["Offer for One Share", paid(one)], ["Premium Over the Price Before", one.above === null ? "Not stated plainly in the papers" : signed(one.above)],
            ["Share Price a Month Later", then ? dollars(then.price) + " (" + dollars(then.before) + " before the offer)" : null],
            [then?.paid ? "Change With " + dollars(then.paid) + " in Dividends" : "Change", then ? signed(((then.price + then.paid) / then.before - 1) * 100) + ", an S&P 500 fund " + signed(then.market) : null]]),
            el("div", { className: "links" }, sec(one.paper, "SEC Filing: Offer"), sec(one.report, "SEC Filing: End"))];
        const from = one.after?.[5]?.[0], at = (day) => Math.round((new Date(day) - new Date(from)) / 864e5);
        return el("div", { className: "story" }, one.note ? el("p", { textContent: one.note }) : null, ...(from ? [el("div", { className: "both" }, el("div", {}, ...about), picture(one.after[5][1], [one.shares === null ? one.cash : null, "Offer", undefined, one.after[5][2].map(([day, price]) => [at(day), price])], [[at(one.start), "Signed"], [at(one.end), "Called off"]], "What the Share Price Did"))] : about));
    }
    const pastRow = (one) => opening([cell("co", el("span", {}, cell("name", one.company), cell("by", "by " + one.buyer))), cell("day", dayOf(one.start, true)), cell("day", dayOf(one.end, true)),
        length(one.days, longest, one.kind, cell("dates", ", " + dayOf(one.start, true) + " to " + dayOf(one.end, true))), cell("n" + (one.above === null ? " un" : ""), one.above === null ? cell("weak", "–") : signed(one.above), el("span", { className: "short", textContent: " premium" })), el("span", {}, cell("end r" + one.kind, ENDS[one.kind]), one.kind ? cell("by for", one.kind === 1 ? "won by " + one.winner : BRIEF[one.why]) : null)], () => story(one));
    function draw(anew) {
        if (anew) chosen.shown = STEP;
        const asked = plain($("find").value.trim()), year = $("year").value, span = WAITS[chosen.length];
        const found = all.filter((one) => (chosen.end < 0 || one.kind === chosen.end) && (chosen.why < 0 || one.why === chosen.why) && (!span || one.days >= span.from) && (!year || one.start.startsWith(year)) && one.words.includes(asked)).sort(ORDERS[$("order").value][1]);
        pressed($("ends"), chosen.end + 1); pressed($("whys"), chosen.why + 1); pressed($("cols"), chosen.length); $("whys").hidden = chosen.end !== 2;
        const narrowed = found.length < all.length, wipe = el("button", { type: "button", textContent: "Clear" });
        wipe.addEventListener("click", () => { Object.assign(chosen, { end: -1, why: -1, length: -1 }); $("find").value = ""; $("year").value = ""; draw(true); });
        $("said").replaceChildren(...[el("span", { textContent: narrowed ? number(found.length) + " of " + number(all.length) + (span?.month ? ", " + span.name.toLowerCase() + " or longer" : "") : number(all.length) + " takeovers" }), narrowed ? null : el("span", { className: "press", textContent: "Press one for its story" }), narrowed ? wipe : null].filter(Boolean));
        $("list").replaceChildren(heads([["Company"], ["Signed"], ["Ended"], ["How Long It Took"], ["Premium Over the Price Before", "n"], ["How It Ended"]]), ...found.slice(0, chosen.shown).map(pastRow));
        if (!found.length) $("list").append(el("p", { className: "none", textContent: "No past takeover fits. Try the company's name at that time, or fewer filters." }));
        if (found.length > chosen.shown) { const more = el("button", { type: "button", className: "more", textContent: "Show " + Math.min(50, found.length - chosen.shown) + " More" }); more.addEventListener("click", () => { chosen.shown += 50; draw(); }); $("list").append(more); }
    }
    $("find").addEventListener("input", () => draw(true)); $("year").addEventListener("change", () => draw(true)); $("order").addEventListener("change", () => draw(true));
    draw(true);

    // ------------------------------------------------------------ offers that are open today
    /** How many trading days lie in the days before the newest price: the weekdays without about nine holidays a year. */
    const tradingDays = (days) => { let many = 0; for (let back = 0; back < days; back++) { const day = new Date(Date.parse(now.day) - back * 864e5).getUTCDay(); if (day && day < 6) many++; } return Math.round(many * 252 / 261); };
    const bandOf = (days) => waits.findLastIndex((one) => days >= one.month * MONTH);
    const offers = now.offers.map((one) => ({ ...one, band: bandOf(one.days), fear: feared(one) })), old = offers.filter((one) => one.band === waits.length - 1).length;
    [...$("cols").children].forEach((one, at) => { one.querySelector(".today").textContent = offers.filter((offer) => offer.band === at).length + (innerWidth < 761 ? " today" : " open today"); });
    const gapOf = (one) => one.worth / one.price - 1, chance = (one) => (typeof one.fear === "number" ? one.fear : -1), clear = (one) => chance(one) - waits[one.band].failed / waits[one.band].all >= CLEAR;
    const signedOne = (percent) => (percent < 0 ? "−" : "+") + Math.abs(percent).toFixed(1) + "%";
    const ended = (text) => (text ? text.replace(/[.]?$/, ". ") : "");
    const openRow = (one) => opening([cell("co", logoOf(one), el("span", {}, cell("name", one.company), cell("by", "by " + one.buyer))), cell("time", lasted(one.days)), cell("next", one.step, cell("by", one.stepDay ? (innerWidth < 761 ? ", " : "") + dayOf(one.stepDay) : null)), cell("close", one.expected ? (one.expected[0].toUpperCase() + one.expected.slice(1)).replace(/^Open\b/, "No date") : cell("weak", "Not said")), cell("n cost", dollars(one.price), cell("wide", " / "), cell("short", ", offer "), dollars(one.worth)),
        cell("n gap big", signedOne(gapOf(one) * 100)), cell("n odd", el("span", {}, "Past: ", waits[one.band].of + " of 100 failed"), /sued/i.test(one.step) ? cell("bad", "A regulator sued") : chance(one) < 0 ? null : cell(clear(one) ? "bad" : "big", "Market: " + Math.round(one.fear * 100) + " of 100"))],
        () => {
            const drawn = el("div"), box = el("div", { className: "story" }, el("p", { textContent: ended(one.step + (one.stepDay ? ", " + dayOf(one.stepDay) : "")) + ended(one.note) }), el("div", { className: "both" }, el("div", {}, facts([["Price Now", dollars(one.price) + ", " + dayOf(now.day)], ["Offer", dollars(one.worth) + (one.shares ? " at that day's prices, paid in shares" : " in cash")],
                ["Price Before the Offer", one.before === null ? null : dollars(one.before) + ". Today's is " + Math.abs((one.price / one.before - 1) * 100).toFixed(0) + "% " + (one.price < one.before ? "lower" : "higher")], ["Chance by Today's Price", chance(one) < 0 ? "Can't be read, " + ({ "Paid in shares": "as it is paid in shares", "Old price unknown": "as the price before isn't known", "Near the old price": "as the offer is less than 10% above the old price", "Above the offer": "as the price is above the offer" })[one.fear] : null]]), el("div", { className: "links" }, el("a", { href: "/stock/" + one.ticker, textContent: one.company + "'s Page" }))), drawn));
            // The site's own closes: the day of the last one, a number for the page's use, then a year of prices
            ask("/closes-of?names=" + encodeURIComponent(one.ticker)).then((found) => { const closes = found[one.ticker]?.prices.slice(2).filter((price) => typeof price === "number"); if (closes?.length > 20) drawn.append(picture(closes.map((price, day) => [day, price]), [one.worth, one.shares ? "Offer today" : "Offer", one.shares ? Math.round(closes.length * 0.86) : undefined], one.days < 330 ? [[closes.length - 1 - tradingDays(one.days), "Signed"], [closes.length - 1, dollars(one.price) + " now"]] : [[closes.length - 1, dollars(one.price) + " now"]], "The Share Price Over a Year")); }).catch(() => {});
            return box;
        });
    const SORTS = [["Widest Gap", (a, b) => gapOf(b) - gapOf(a)], ["Longest Wait", (a, b) => b.days - a.days], ["Most Doubt", (a, b) => chance(b) - chance(a)]];
    const widest = [...offers].sort(SORTS[0][1])[0];
    let by = 0;
    const sort = (at) => {
        by = at; pressed($("sorts"), at);
        const asked = plain($("findNow").value.trim()), found = offers.filter((one) => plain(one.ticker + " " + one.company + " " + one.buyer).includes(asked)).sort(SORTS[at][1]);
        $("open").replaceChildren(heads([["Company"], ["Open For"], ["Next Step"], ["Expected Close"], ["Price / Offer", "n"], ["Gap", "n"], ["Chance of Failing", "n"]]), ...found.map(openRow));
        if (!found.length) $("open").append(el("p", { className: "none", textContent: "No open offer by that name." }));
    };
    $("sorts").append(...SORTS.map(([name], at) => pill(name, () => sort(at))));
    $("findNow").addEventListener("input", () => sort(by));
    sort(0);

    // ------------------------------------------------------------ the two tabs
    const TABS = [["past", $("tabPast"), of100(past.finished) + " of 100 Takeovers Finish. Half Take Under " + Math.ceil(past.middle / MONTH) + " Months", number(past.total) + " from " + past.years.join(" to ") + ": " + past.better + " lost to a better offer, " + past.failed + " failed, " + all.filter((one) => one.why === 0).length + " of them over regulators or courts. Middle premium: " + past.above[0] + "%."],
        ["now", $("tabNow"), offers.length + " Offers Are Open. " + widest.company + " Has the Widest Gap, " + Math.round(gapOf(widest) * 100) + "%", (old ? "Open for over a year: " + offers.filter((one) => one.band === waits.length - 1).map((one) => one.company).join(", ").replace(/, ([^,]*)$/, " and $1") + ". In the past, " + last.of + " of 100 such offers failed. " : "") + "Prices of " + dayOf(now.day) + "."]];
    function turn(at, press) {
        TABS.forEach(([name, tab], n) => { $(name).hidden = n !== at; tab.setAttribute("aria-selected", n === at); tab.tabIndex = n === at ? 0 : -1; });
        $("answer").textContent = TABS[at][2]; $("about").textContent = TABS[at][3];
        if (press) { history.replaceState(null, "", at ? "#open" : location.pathname); TABS[at][1].focus(); }
    }
    TABS.forEach(([, tab], at) => { tab.addEventListener("click", () => turn(at, true)); tab.addEventListener("keydown", (event) => { if (event.key === "ArrowRight" || event.key === "ArrowLeft") turn(1 - at, true); }); });
    turn(location.hash === "#open" ? 1 : 0);

    $("how").append(...[
        "Counted: " + number(past.total) + " takeovers of companies listed in the US that had a signed agreement and first sent papers to shareholders between " + past.years.join(" and ") + ". Who bought whom, and every failure, was read by hand in the companies' reports to the SEC. An earlier count had 1,879: 148 of them turned out not to be sales of the company, such as a move to another state, and are taken out.",
        "The offer and how far it stood above the price before come from the company's paper to shareholders, read by a program and corrected by hand. They are left out where the paper doesn't say it plainly: the price before is known for " + number(past.aboveOf[0] + past.aboveOf[1]) + " of " + number(past.total) + ". Later raises or cuts are only named where we found them.",
        "Why one failed comes from the company's own report of the end, or, where that gives no reason, from announcements and news of that time. Share prices a month later are known for " + all.filter((one) => one.after).length + " of the " + past.failed + ", those whose shares still trade.",
        "The bars leave out the " + past.better + " that went to a better offer, and today's offers stand under the longest wait they have passed. Of the offers still open after " + waits.slice(1).map((one) => one.month + " months, " + one.failed + " of " + number(one.all)).join("; after ") + " failed later. With so few, the true share after a year could be about " + low + " to " + high + " of 100. Hard cases take longer: the wait itself doesn't make them fail.",
        "Left out: offers dropped before any paper went to shareholders, so the true share that fails is higher; blank-check companies; and " + past.unwanted + " offers that the company never agreed to.",
        "The chance by today's price is (offer − price) / (offer − price before the offer), only for offers in cash at least 10% above the old price. It is rough: money tied up for months costs interest, so a small gap is normal. The past doesn't say how one takeover ends, and nothing here says what to buy or sell.",
    ].map((textContent) => el("p", { textContent })));
    $("wait").hidden = true; $("howBox").hidden = false;
} catch (error) { $("past").hidden = $("now").hidden = true; $("wait").hidden = false; $("wait").textContent = error.message; }

/** Between which shares the true one lies in 95 of 100 cases (Wilson). */
function range({ failed, all }) { const p = failed / all, z = 1.96, d = 1 + z * z / all, m = p + z * z / (2 * all), s = z * Math.sqrt(p * (1 - p) / all + z * z / (4 * all * all)); return [(m - s) / d, (m + s) / d]; }
</script></body></html>`;
