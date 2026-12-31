// What odds.js sends at /admin/takeovers: one file with its styles and its code. ONCE and FONT are filled in by admin.js.
// Names of companies are set as text and never as HTML. No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Takeover Odds: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--muted:#555;--line:#dedede;--edge:#b3b3b3;--soft:#ececec;--down:#cf2b2b;--fell:#f3cfcd;--mark:#333}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--edge:#5b6166;--soft:#2b2f33;--down:#f07b7b;--fell:#5a2a2b;--mark:#c9cdd0}
*{box-sizing:border-box}[hidden]{display:none!important}html{background:var(--page);-webkit-text-size-adjust:100%}
body{margin:0;color:var(--ink);font:400 15px/1.5 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1180px;margin:0 auto;padding:20px 20px 64px}p{margin:0}a{color:inherit;text-underline-offset:3px}button{font:inherit;color:inherit;cursor:pointer}
.top{align-items:baseline;display:flex;justify-content:space-between;gap:20px;font-size:13px}.top a:first-child{font-size:18px;font-weight:700;text-decoration:none;letter-spacing:-.01em}
h1{font-size:32px;line-height:1.18;letter-spacing:-.022em;margin:26px 0 0;text-wrap:balance;max-width:26em}h2{font-size:19px;line-height:1.3;font-weight:600;letter-spacing:-.01em;margin:0;text-wrap:balance}
.sub{color:var(--muted);margin-top:8px;max-width:74em;text-wrap:pretty}.note{color:var(--muted);font-size:14px;margin-top:4px;text-wrap:pretty}.small{color:var(--muted);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:20px}section{border:1px solid var(--line);border-radius:14px;padding:22px;min-width:0;grid-column:span 12}.w5{grid-column:span 5}.w7{grid-column:span 7}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.logo{display:grid;place-items:center;font-size:13px;font-weight:600;color:var(--muted);width:28px;height:28px;border-radius:7px;object-fit:contain;background:var(--soft);flex:none}.co{display:flex;gap:10px;align-items:center;min-width:0}.co>span:last-child{min-width:0}
.waits{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0 18px;margin-top:18px}.waits>div{display:grid;grid-template-rows:200px auto auto 1fr}.col{display:flex;flex-direction:column;justify-content:flex-end;border-bottom:1px solid var(--edge)}.col b{font-size:19px;line-height:1.3;color:var(--down)}.col b small{font-size:13px;font-weight:400;color:var(--muted)}.col i{display:block;background:var(--fell);border-top:2px solid var(--down);border-radius:4px 4px 0 0;margin-top:6px}
.waits>div:last-child .col i{background:var(--down)}.when{font-weight:600;margin-top:8px}.many{color:var(--muted);font-size:13px}.now{margin-top:12px;padding-top:10px;border-top:1px solid var(--line);font-size:14px;display:grid;gap:7px;align-content:start}.now p{color:var(--muted);font-size:13px}.now a{text-decoration:none;display:flex;gap:8px;align-items:center;min-width:0}.now a span:last-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.now .logo{width:22px;height:22px;border-radius:5px;font-size:11px}
.next span,.open span{display:block}.next{text-align:left;width:30%}#open .open,#open .cost,#open .gap{white-space:nowrap}@media(min-width:641px){#open .odds{width:17%}#open th:first-child{width:24%}}td.gap b{font-size:17px}#open td{vertical-align:top}#open+.note{margin-top:14px;max-width:78em}
.pills{display:flex;gap:8px;margin-top:14px}.pills button,.more{border:1px solid var(--line);border-radius:20px;padding:5px 14px;min-height:36px;background:none;font-size:14px;font-weight:500;color:var(--muted);white-space:nowrap}.pills button[aria-pressed=true]{border-color:var(--ink);background:var(--soft);color:var(--ink)}.more{border-radius:10px;color:var(--ink);margin-top:12px}
.sorts{display:flex;justify-content:space-between;align-items:end;gap:12px;flex-wrap:wrap}#find{font:inherit;font-size:14px;color:inherit;background:var(--page);border:1px solid var(--edge);border-radius:10px;padding:6px 12px;min-height:36px;width:230px}table{border-collapse:collapse;width:100%;margin-top:12px}th,td{padding:9px 12px;text-align:right;border-top:1px solid var(--line);font-weight:400;vertical-align:middle}thead th{border-top:0;color:var(--muted);font-size:13px;vertical-align:bottom;line-height:1.3}th:first-child,td:first-child{text-align:left;padding-left:0}th:last-child,td:last-child{padding-right:0}th:first-child{width:26%}th+th,td+td{border-left:1px solid var(--line)}
td b{font-weight:600}td .weak,.weak{color:var(--muted)}.name{font-weight:600;text-decoration:none;display:block}a.name:hover{text-decoration:underline}.by{color:var(--muted);font-size:13px;display:block}.short{display:none}.said{color:var(--muted);font-size:13px;display:block;line-height:1.4}.words{text-align:left!important}.w5{display:flex;flex-direction:column}.why{flex:1;display:grid;align-content:space-between}.bad{color:var(--down);font-weight:600}
.why{list-style:none;padding:0;margin:14px 0 0}.why li{padding:10px 0;border-top:1px solid var(--line)}.why .line{display:flex;justify-content:space-between;font-weight:600}.why .bar{display:block;height:10px;border-radius:0 4px 4px 0;background:var(--mark);margin:6px 0 4px}
details{margin-top:24px;border-top:1px solid var(--line);padding-top:12px}summary{cursor:pointer;font-weight:600;padding:8px 0}details p{color:var(--muted);font-size:14px;max-width:78em;margin-bottom:8px}
@media(max-width:900px){.w5,.w7{grid-column:span 12}}
@media(max-width:640px){#open thead{display:none}#open tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 12px;border-top:1px solid var(--line);padding:13px 0}#open tr[hidden]{display:none}#open td{border:0;padding:0;width:auto}#open .gap{grid-area:1/2}#open .next{grid-column:1/-1}#open .open{display:none}#open .cost{text-align:left}#open td.firm .logo{display:grid}.short{display:block;color:var(--muted);font-size:14px;grid-column:1/-1;margin-top:5px}th:first-child{width:auto}body{font-size:16px}main{padding:16px 16px 56px}h1{font-size:26px;margin-top:18px}h2{font-size:18px}section{padding:16px 14px}.grid{gap:12px;margin-top:16px}.sub{font-size:15px}.far{display:none}#find{width:100%;min-height:44px;font-size:16px}#open td.odds,#open td.cost{grid-column:1/-1;text-align:left;font-size:14px;line-height:1.4}#open .odds:before{content:"Chance of failing: ";color:var(--muted)}#open .cost:before{content:"Price "}#open .cost .by,#open .odds .by{display:inline;font-size:14px}#open .cost .by:before{content:", ";margin-left:-1px}#open .odds .by:before{content:". "}#open .said{display:inline;font-size:14px}#open .odds .by{white-space:nowrap}#open td.gap:after{content:"gap";display:block;text-align:right;font-size:13px;color:var(--muted)}#open tr{gap:5px 12px!important}#open td.next{font-size:15px;grid-row:4}#open .firm .co{align-items:flex-start}.waits{display:block;margin-top:10px}.waits>div{grid-template-rows:none;grid-template-columns:92px minmax(0,1fr);gap:0 12px;padding:13px 0;border-top:1px solid var(--line)}.waits .col{grid-column:2;grid-row:1/3;flex-direction:row;align-items:center;justify-content:flex-start;border:0;gap:8px}.waits .col i{order:-1;height:16px!important;width:var(--size);margin:0;border-radius:0 4px 4px 0;min-width:3px}.waits .col b{font-size:17px;white-space:nowrap}.when{margin:0;font-size:15px}.now{grid-column:1/-1;border:0;margin-top:8px;padding:0;display:flex;flex-wrap:wrap;gap:6px 14px}.now p{width:100%}.now a span:last-child{max-width:150px}.pills{gap:6px}.pills button{padding:5px 8px;font-size:13px}.pills{margin-right:0}td .logo{display:none}.waits .now{display:none}.waits>div{grid-template-columns:112px minmax(0,1fr)}.waits .col i{border-top:0}th,td{padding:9px 7px}.pills button,.more{min-height:44px}.pills{overflow-x:auto;margin-right:-14px;scrollbar-width:none}.name{line-height:1.3}td{font-size:15px}}
</style><script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script></head><body><main>
<nav class="top"><a href="/">BullArrow</a><a href="/admin">Admin</a></nav>
<h1 id="answer">Takeover Odds</h1><p class="sub" id="about"></p>
<p id="wait" class="sub" role="status">One moment…</p>
<div id="shown" hidden><div class="grid">
<section><h2>Of Those That Take Longer, More Fall Through</h2><p class="note" id="waitNote"></p><div class="waits" id="waits"></div></section>
<section><h2 id="says"></h2><p class="note" id="openNote"></p><div class="sorts"><div class="pills" id="order" role="group" aria-label="Sort by"></div><input id="find" type="search" placeholder="Find a company" aria-label="Find a company" autocomplete="off"></div><div id="open"></div></section>
<section class="w5"><h2 id="whyTitle"></h2><p class="note">Why the signed offers that failed fell through.</p><ul class="why" id="why"></ul></section>
<section class="w7"><h2 id="fellTitle"></h2><p class="note">The longest first. An underlined reason opens the company's own report at the SEC.</p><div id="fell"></div></section>
</div>
<details><summary>How This Was Counted, and What It Doesn't Prove</summary><div id="how"></div></details></div>
</main>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const one = Object.assign(document.createElement(tag), about); one.append(...inside.filter((part) => part !== null && part !== undefined)); return one; };
const MONTH = 30.4, LEAST = 1.1;
const number = (value) => value.toLocaleString("en-US");
const dollars = (value) => "$" + value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dayOf = (text) => new Date(text + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const and = (list) => (list.length < 3 ? list.join(" and ") : list.slice(0, -1).join(", ") + " and " + list.at(-1));
const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
const months = (days) => (days < MONTH ? "<1" : String(Math.floor(days / MONTH)));
const lasted = (days) => (days < MONTH ? days + (days === 1 ? " day" : " days") : months(days) + (days < 2 * MONTH ? " month" : " months"));
const CLEAR = 0.05; // so much more than the past before a doubt is called clear, as waiting alone costs a little
async function ask(path) {
    const answer = await fetch(path).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); }
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok || !found) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}

/** What today's price says about failing, 0 to 1, or the reason why it can't be read. At the price before the offer it would be 1, at the offer 0. */
function feared(one) {
    if (one.shares) return "Paid in Shares";
    if (one.before === null) return "Old Price Unknown";
    if (one.worth < one.before * LEAST) return "Offer Near the Old Price";
    if (one.price > one.worth * 1.005) return "Above the Offer";
    return Math.min(Math.max((one.worth - one.price) / (one.worth - one.before), 0), 1);
}

const logoOf = (one) => { const pic = el("img", { className: "logo", src: "/logos/" + one.ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp", alt: "", loading: "lazy" }); pic.addEventListener("error", () => pic.replaceWith(el("span", { className: "logo", textContent: one.company[0], ariaHidden: "true" })), { once: true }); return pic; };
function table(heads, rows, few, words) {
    const body = el("tbody", {}, ...rows.map((row, at) => el("tr", { hidden: at >= few }, ...row))), box = [el("table", {}, el("thead", {}, el("tr", {}, ...heads.map(([text, name = ""]) => el("th", { scope: "col", textContent: text, className: name })))), body)];
    if (rows.length > few) { const more = el("button", { className: "more", textContent: words }); more.addEventListener("click", () => { for (const row of body.rows) row.hidden = false; more.remove(); }); box.push(more); }
    return box;
}

try {
    const [past, now] = await Promise.all([ask("/admin/takeovers/past"), ask("/takeovers.json")]);
    const waits = past.waits.map(([month, failed, all]) => ({ month, failed, all, of: Math.round(failed / all * 100) }));
    const bandOf = (days) => waits.findLastIndex((one) => days >= one.month * MONTH);
    const offers = now.offers.map((one) => ({ ...one, band: bandOf(one.days), fear: feared(one) })), last = waits.at(-1), old = offers.filter((one) => one.band === waits.length - 1).length;
    const read = offers.filter((one) => typeof one.fear === "number"), clear = (one) => typeof one.fear === "number" && one.fear - waits[one.band].failed / waits[one.band].all >= CLEAR, of100 = (part) => Math.round(part / past.total * 100);

    const far = (text) => el("td", { className: "far", textContent: text });
    const first3 = and(offers.filter((one) => one.band === waits.length - 1).map((one) => one.company));
    $("answer").textContent = "Most Takeovers Finish, but After a Year of Waiting, " + last.of + " of 100 Fail";
    $("about").textContent = of100(past.finished) + " of 100 signed takeovers finished, half of them within " + past.middle + " days. " + (old ? (WORDS[old] ?? old) + " open today " + (old === 1 ? "is" : "are") + " over a year old" + (old < 5 ? ": " + first3 : "") + "." : "None open today is over a year old.");

    // ------------------------------------------------------------ past failures by wait, with the offers that are there today
    $("waitNote").textContent = "Of the takeovers of " + past.years.join(" to ") + " still open after each wait, how many of 100 failed later. The last bar rests on " + last.all + ", so its true share may be " + Math.round(range(last)[0] * 100) + " to " + Math.round(range(last)[1] * 100) + ". Hard cases take longer: the wait itself doesn't make them fail.";
    $("waits").append(...waits.map((one, at) => {
        const open = offers.filter((o) => o.band === at), shown = open.slice(0, 3), bar = el("i"), name = !at ? "From the Start" : at === waits.length - 1 ? "After a Year" : "After " + one.month + " Months";
        bar.style.height = Math.round(one.of / last.of * 150) + "px"; bar.style.setProperty("--size", (one.of / last.of * 62).toFixed(1) + "%");
        return el("div", {}, el("div", { className: "col" }, el("b", {}, one.of + " ", el("small", { textContent: "of 100" })), bar), el("div", { className: "when", textContent: name }), el("div", { className: "many", textContent: one.failed + " of " + number(one.all) + " failed" }), el("div", { className: "short", textContent: open.length ? "Today: " + (open.length > 3 ? open.slice(0, 2).map((o) => o.company).join(", ") + " and " + (open.length - 2) + " more" : and(open.map((o) => o.company))) : "None today" }),
            el("div", { className: "now" }, el("p", { textContent: open.length + " open today" + (open.length > 3 ? ", the oldest:" : open.length ? ":" : "") }), ...shown.map((o) => el("a", { href: "/stock/" + o.ticker }, logoOf(o), el("span", { textContent: o.company })))));
    }));

    // ------------------------------------------------------------ all open offers
    const gapOf = (one) => one.worth / one.price - 1, widest = [...offers].sort((a, b) => gapOf(b) - gapOf(a))[0];
    $("says").textContent = "The Widest Gap Today: " + widest.buyer + " Offers " + Math.round(gapOf(widest) * 100) + "% More Than " + widest.company + "'s Price";
    $("openNote").textContent = "All " + offers.length + " open offers, at prices of " + dayOf(now.day) + ". A wide gap means investors fear that the offer fails, is cut or takes long. The chance of failing is a rough reading of a cash offer's price: the nearer to the price before the offer, the higher. Red is well above past failures after the same wait.";
    const cell = (name, ...inside) => el("td", { className: name }, ...inside), small = (text) => el("span", { className: "by", textContent: text }), ended = (text) => (text ? text.replace(/[.]?$/, ". ") : "");
    const row = (one) => {
        const gap = gapOf(one), step = one.step + (one.stepDay ? ", " + dayOf(one.stepDay).replace(", " + now.day.slice(0, 4), "") : ""), known = typeof one.fear === "number";
        return [cell("firm", el("span", { className: "co" }, logoOf(one), el("span", {}, el("a", { className: "name", href: "/stock/" + one.ticker, textContent: one.company }), small("by " + one.buyer + (innerWidth < 641 ? ", open " + lasted(one.days) : ""))))),
            cell("next", el("span", { textContent: step }), small(ended(one.note) + (one.expected ? "Expected to close: " + one.expected.replace(/^(By|First|From|Around|Early|Late|Middle|Second|Towards|Planned|Open|Spring)\b/, (word) => word.toLowerCase()).replace(/^open/, "no date") + "." : ""))),
            cell("open", el("span", { textContent: lasted(one.days) })),
            cell("cost", el("span", { textContent: dollars(one.price) }), small("Offer " + dollars(one.worth))),
            cell("gap", el("b", { textContent: (gap < 0 ? "−" : "+") + Math.abs(gap * 100).toFixed(1) + "%" })),
            cell("odds", known ? el("b", { className: clear(one) ? "bad" : "", textContent: Math.round(one.fear * 100) + " of 100" }) : el("span", { className: "said", textContent: one.fear }), small("Past: " + waits[one.band].of + " of 100"))];
    };
    const chance = (one) => (typeof one.fear === "number" ? one.fear : -1), ORDERS = [["Widest Gap", (a, b) => gapOf(b) - gapOf(a)], ["Longest Wait", (a, b) => b.days - a.days], ["Chance of Failing", (a, b) => chance(b) - chance(a)]];
    let by = 0;
    const sort = (at) => {
        by = at;
        const asked = $("find").value.trim().toLowerCase(), found = offers.filter((one) => (one.ticker + " " + one.company + " " + one.buyer).toLowerCase().includes(asked));
        [...$("order").children].forEach((one, n) => one.setAttribute("aria-pressed", n === at));
        $("open").replaceChildren(...table([["Company"], ["Next Step", "words"], ["Open For"], ["Price"], ["Gap"], ["Chance of Failing, by Price"]], found.sort(ORDERS[at][1]).map(row), innerWidth < 641 ? 5 : 8, "Show All " + found.length));
        if (!found.length) $("open").append(el("p", { className: "note", textContent: "No open offer by that name." }));
    };
    $("order").append(...ORDERS.map(([name], at) => { const one = el("button", { type: "button", textContent: name }); one.addEventListener("click", () => sort(at)); return one; }));
    $("find").addEventListener("input", () => sort(by));
    sort(0);

    // ------------------------------------------------------------ why they failed
    const [top] = past.why, FOR = ["Antitrust, national security, banking or energy offices, or a court", "Voted no, or too few agreed", "The buyer couldn't pay, or a crisis came", "Taxes, broken promises, or both sides gave up"];
    $("whyTitle").textContent = top[0] + " Stopped " + top[1] + " of the " + past.failed;
    $("why").append(...past.why.map(([name, many], at) => { const bar = el("span", { className: "bar" }); bar.style.width = many / top[1] * 100 + "%"; return el("li", {}, el("span", { className: "line" }, el("span", { textContent: name }), el("span", { textContent: many })), bar, el("span", { className: "small", textContent: FOR[at] })); }));
    $("fellTitle").textContent = "The " + past.failed + " That Failed";
    $("fell").append(...table([["Company"], ["Year", "far"], ["Months Open"], ["Stopped By"]], past.fails.map(([company, buyer, why, days, year, link]) => [el("td", {}, el("span", { className: "name", textContent: company }), el("span", { className: "by", textContent: "by " + buyer })), far(year), el("td", { textContent: months(days) }), el("td", {}, link ? el("a", { href: link, target: "_blank", rel: "noopener", textContent: past.why[why][0].split(" ")[0] }) : past.why[why][0].split(" ")[0])]), 5, "Show All " + past.failed));

    $("how").append(...[
        "Counted: " + number(past.total) + " takeovers of companies listed in the US that had a signed agreement and first sent papers to shareholders between " + past.years.join(" and ") + ". " + number(past.finished) + " finished, " + past.better + " lost to a better offer and " + past.failed + " failed. Each failure was read by hand in the companies' reports to the SEC, and 45 finished ones, drawn at random, were checked too.",
        "Few waited long: " + waits.slice(1).map((one) => one.failed + " of the " + number(one.all) + " still open after " + one.month + " months failed").join(", ") + ". With so few, the true share after a year could be about " + Math.round(range(last)[0] * 100) + " to " + Math.round(range(last)[1] * 100) + " of 100.",
        "Of the " + number(past.total) + ", " + number(waits[0].all) + " have a known day of signing and count in the waits. Left out: offers dropped before any paper went to shareholders, so the true share that fails is higher; blank-check companies; " + past.unwanted + " offers that the company never agreed to.",
        "The chance to fail is (offer − price) / (offer − price before the offer), only for offers in cash at least 10% above the old price. It is rough: it takes the price before the offer as the price after a failure, and money tied up for months costs interest, so a small gap is normal. The past doesn't say how one takeover ends, and nothing here says what to buy or sell.",
    ].map((textContent) => el("p", { textContent })));
    $("wait").hidden = true; $("shown").hidden = false;
} catch (error) { $("wait").textContent = error.message; }

/** Between which shares the true one lies in 95 of 100 cases (Wilson). */
function range({ failed, all }) { const p = failed / all, z = 1.96, d = 1 + z * z / all, m = p + z * z / (2 * all), s = z * Math.sqrt(p * (1 - p) / all + z * z / (4 * all * all)); return [(m - s) / d, (m + s) / d]; }
</script></body></html>`;
