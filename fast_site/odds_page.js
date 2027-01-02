// What odds.js sends at /admin/takeovers: how likely each open takeover is to fail, why, how sure that is, and how a test turned out. One file with its
// styles and its code. ONCE and FONT are filled in by admin.js, which puts it in the site's frame.
//
// Two chances stand side by side and are never mixed: how many past deals failed that were open as long, and what today's price says.
// What comes from past deals is private (odds.js). The open deals are in the site's file takeovers.json.
// Names of companies are set as text and never as HTML. No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Takeover Odds: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--muted:#555;--line:#e2e2e2;--thin:#eee;--edge:#b3b3b3;--soft:#f4f4f4;--up:#08804f;--down:#cf2b2b;--past:#e59a3c;--pastsoft:#fbe3c2;--price:#4a7fd6;--pricesoft:#d3e1fa;--lost:#f3b6b1;--done:#a9d9c0;--offer:#1d4ed8}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--thin:#24282b;--edge:#5b6166;--soft:#1c2023;--up:#3fc48a;--down:#f07b7b;--past:#e0a03c;--pastsoft:#4d3a1a;--price:#78a4ee;--pricesoft:#22385f;--lost:#6d2f2c;--done:#1f5a41;--offer:#8db4ff}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--page);color:var(--ink);font:400 15px/1.45 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
p,h1,h2,h3,dl,dd,dt,ul{margin:0}button,input{font:inherit;color:inherit}button{cursor:pointer;background:none;border:0;padding:0;text-align:left}a{color:inherit;text-underline-offset:3px}:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
h1,h2,h3{letter-spacing:-.02em;text-wrap:balance;line-height:1.18}small{font-size:13px;color:var(--muted)}p{text-wrap:pretty}
.head{display:flex;align-items:center;gap:14px;padding:0 24px;height:54px;border-bottom:1px solid var(--line)}.head h1{font-size:19px;font-weight:700;white-space:nowrap}.free{background:var(--soft);border-radius:6px;padding:4px 10px;font-size:13px;white-space:nowrap}
.tabs{display:flex;height:100%;margin-left:12px}.tabs button{padding:0 16px;color:var(--muted);font-weight:600;border-bottom:2px solid transparent}.tabs button[aria-selected=true]{color:var(--ink);border-color:var(--ink)}.day{margin-left:auto;color:var(--muted);font-size:13px;white-space:nowrap}
.mark{width:var(--s,40px);height:var(--s,40px);border-radius:24%;object-fit:contain;background:#fff;border:1px solid var(--line);flex:none;display:grid;place-items:center;font-weight:600;color:var(--muted)}span.mark{background:var(--soft)}
.wrap{max-width:1240px;margin:0 auto;padding:22px 20px 40px;display:grid;gap:22px}.first{display:grid;grid-template-columns:minmax(0,420px) minmax(0,1fr);gap:22px}.duo{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:22px}
.card{border:1px solid var(--line);border-radius:20px;padding:22px 24px;min-width:0;background:none}.card h2{font-size:22px;font-weight:700}.sub{margin-top:5px}
.case{display:flex;flex-direction:column;gap:16px}.pair{display:flex;align-items:center;gap:9px;--s:48px;color:var(--muted);font-size:14px}.case h2{font-size:29px;line-height:1.14;letter-spacing:-.03em}.case p{margin-top:8px}
.meters{display:grid;gap:15px}.top{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:14px;font-weight:600}.top b{font-size:25px;letter-spacing:-.02em;white-space:nowrap}b small{font-weight:400;letter-spacing:0}
.rail{position:relative;height:14px;border-radius:7px;background:var(--soft);margin:5px 0 4px}.rail i{position:absolute;top:0;bottom:0;border-radius:7px;min-width:8px;background:var(--pastsoft)}.rail u{position:absolute;top:-3px;width:4px;height:20px;border-radius:2px;margin-left:-2px;background:var(--past);box-shadow:0 0 0 2px var(--page)}.byprice i{background:var(--pricesoft)}.byprice u{background:var(--price)}
.twenty{display:flex;gap:3px;height:14px;margin:5px 0 4px}.twenty em{flex:1;border-radius:3px;background:var(--done)}.twenty .x{background:var(--lost)}
.facts{display:grid;grid-template-columns:auto 1fr;font-size:14px;border-bottom:1px solid var(--thin)}.facts dt,.facts dd{border-top:1px solid var(--thin);padding:7px 0;line-height:1.35}.facts dt{color:var(--muted);padding-right:14px}.facts dd{text-align:right;font-weight:600}
.two{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:auto}.two>div{background:var(--soft);border-radius:14px;padding:11px 14px;line-height:1.3}.two small{display:block}.two b{font-size:23px;letter-spacing:-.02em;display:block}
.button{display:inline-flex;align-items:center;justify-content:center;min-height:42px;padding:0 16px;border:1px solid var(--edge);border-radius:11px;font-weight:600;text-decoration:none;white-space:nowrap}.button.main{background:var(--ink);color:var(--page);border-color:var(--ink)}
.find{border:1px solid var(--edge);border-radius:11px;height:42px;padding:0 13px;width:190px;background:var(--page)}.find::placeholder{color:var(--muted);opacity:1}.over{display:flex;justify-content:space-between;gap:14px;align-items:start;margin-bottom:12px}
.wait{display:grid;grid-template-columns:106px 150px minmax(0,1fr);gap:14px;align-items:center;border-top:1px solid var(--thin);padding:12px 0}.when b{display:block;line-height:1.25}.share{display:grid;gap:4px}.share>b{font-size:27px;letter-spacing:-.03em;line-height:1}.share .rail{margin:2px 0 0}
.waits{display:flex;flex-direction:column}.waits .wait{flex:1 0 auto}.dots{display:flex;flex-wrap:wrap;gap:7px;--s:36px}.dot{position:relative;display:flex;align-items:center;gap:7px;font-size:13px;font-weight:600;border-radius:9px;padding-right:9px}.dot[aria-pressed=true]{box-shadow:0 0 0 2px var(--ink)}.dot.dim{opacity:.16}.dot.more::after{content:"";position:absolute;left:27px;top:-4px;width:13px;height:13px;border-radius:50%;border:2px solid var(--page);background:var(--price)}.many .dot:nth-child(n+6):not([aria-pressed=true]){display:none}.all{font-weight:600;font-size:13px;text-decoration:underline;text-underline-offset:3px;min-height:36px;padding:0 6px}
.key{display:flex;gap:7px 18px;flex-wrap:wrap;font-size:13px;color:var(--muted);border-top:1px solid var(--thin);padding-top:11px}.key i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.pairs{display:grid;margin-top:10px;--s:32px}.pairs>*{display:grid;grid-template-columns:32px minmax(0,1fr) 88px 96px;gap:12px;align-items:center;min-height:50px;border-bottom:1px solid var(--thin);width:100%;font-weight:600}.pairs>*:last-child{border:0}.pairs .names{min-height:30px;font-size:13px;font-weight:400;color:var(--muted);line-height:1.2}.pairs small{font-weight:400;display:block}.right{text-align:right}.pill{display:inline-block;border-radius:8px;padding:2px 9px;background:var(--pastsoft);white-space:nowrap}.pill.p{background:var(--pricesoft)}.pill.n{background:none}
.tested{display:flex;gap:18px;align-items:center;width:100%;padding:17px 24px}.tested b{font-size:18px}.tested u{margin-left:auto;font-weight:600;text-underline-offset:3px;white-space:nowrap}.end{font-size:13px;color:var(--muted);line-height:1.55;max-width:960px}
.desk{display:grid;grid-template-columns:372px minmax(0,1fr) 330px;height:calc(100vh - var(--bar, 0px) - 54px);min-height:700px}.desk>*{min-width:0;overflow:auto}.left{border-right:1px solid var(--line)}.pick{padding:14px 16px 10px;display:grid;gap:10px;top:0;position:sticky;background:var(--page);z-index:2;border-bottom:1px solid var(--line)}.pick .find{width:100%}
.pills{display:flex;gap:6px;flex-wrap:wrap}.pills button{border:1px solid var(--line);border-radius:9px;min-height:32px;padding:0 10px;font-size:13px;font-weight:500;white-space:nowrap}.pills [aria-pressed=true]{border-color:var(--ink);background:var(--soft);font-weight:600}
.sorts{display:grid;grid-template-columns:minmax(0,1fr) 62px 62px;gap:8px;font-size:12.5px;color:var(--muted);line-height:1.2;align-items:end}.sorts button{text-align:right;min-height:24px}.sorts [aria-pressed=true]{color:var(--ink);font-weight:600}.words{font-size:13px}.words summary{cursor:pointer;color:var(--muted);min-height:24px}.words p{margin-top:4px}
.it{display:grid;grid-template-columns:34px minmax(0,1fr) 62px 62px;gap:8px;align-items:center;width:100%;padding:7px 16px;min-height:54px;border-bottom:1px solid var(--thin);--s:34px;line-height:1.25}.it>span:nth-child(2){min-width:0}.it b,.it small{font-weight:600;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.it small{font-weight:400}.it[aria-current=true]{background:var(--soft);box-shadow:inset 3px 0 var(--ink)}.it .right{font-weight:600}.it .no{color:var(--muted);font-weight:400;font-size:13px}.bad{color:var(--down)}.cost{display:none!important}.none{padding:20px 16px}
.mid{padding:20px 28px 26px}.title{display:flex;align-items:center;gap:13px;--s:46px}.title h2{font-size:24px;font-weight:700}.title small{display:block;font-size:14px;margin-top:2px}.answer{font-size:19px;line-height:1.36;font-weight:600;letter-spacing:-.012em;margin:14px 0 18px}.mid .meters{grid-template-columns:1fr 1fr;gap:26px;border:solid var(--line);border-width:1px 0;padding:14px 0}.desk h3{font-size:15px;letter-spacing:-.01em;font-weight:700}
.why{display:grid;margin:6px 0 20px}.why div{display:grid;grid-template-columns:148px 1fr;gap:14px;border-bottom:1px solid var(--thin);padding:8px 0;font-size:14px}.why div:last-child{border:0}.why dt{color:var(--muted)}.why dd{font-weight:500}.mid h3.gap{margin-top:16px}
.what{background:var(--soft);border-radius:16px;padding:16px 18px;margin-top:18px}.what p{font-size:14px;margin:3px 0 8px}.what input{width:100%;accent-color:var(--ink);height:28px}.what div{display:flex;justify-content:space-between;align-items:baseline;gap:14px}.what b{white-space:nowrap;font-size:22px;letter-spacing:-.02em}
.chart{margin-top:18px}.chart svg{display:block;width:100%;height:auto}.chart text{font:12px Inter,sans-serif;fill:var(--muted)}.chart .line{stroke:var(--thin)}.chart .offer{fill:none;stroke:var(--offer);stroke-width:2.5}.chart .old{stroke:var(--edge);stroke-dasharray:3 4}.chart .u{fill:var(--up);stroke:var(--up)}.chart .d{fill:var(--down);stroke:var(--down)}.names2{display:flex;gap:16px;font-size:13px;color:var(--muted);margin:3px 0 6px}.names2 i{display:inline-block;width:16px;border-top:2.5px solid var(--offer);vertical-align:4px;margin-right:6px}.names2 .old i{border-top:2px dashed var(--edge)}
.proof{border-left:1px solid var(--line);padding:20px 20px 26px}.proof h3{margin:22px 0 5px}.proof h3:first-child{margin-top:0}.proof dl{display:grid;grid-template-columns:1fr auto;font-size:14px}.proof dt,.proof dd{padding:7px 0;border-bottom:1px solid var(--thin)}.proof dt{padding-right:10px}.proof dd{text-align:right;font-weight:600}.proof .sum{border:0;font-weight:700;font-size:15px}.proof p{font-size:14px;line-height:1.5}.proof .button{min-height:38px;margin-top:10px;font-size:14px}.back{display:none}
.table{border-collapse:collapse;width:100%;font-size:14px;margin-top:12px}.table th{font-weight:500;color:var(--muted);font-size:13px;line-height:1.25;vertical-align:bottom}.table th,.table td{padding:10px 12px;text-align:right;border-bottom:1px solid var(--thin)}.table th:first-child,.table td:first-child{text-align:left;padding-left:0;font-weight:600}.table td+td,.table th+th{border-left:1px solid var(--thin)}.table td b{font-size:17px}.big{font-size:54px;letter-spacing:-.045em;font-weight:700;line-height:1;margin:8px 0 4px}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}.chips>*{background:var(--soft);border-radius:8px;padding:5px 10px;font-size:13px}.chips .h{background:var(--pricesoft)}.card li{margin:7px 0;font-size:14px}.card ul{padding-left:18px;margin-top:8px}.suits{display:grid;grid-template-columns:repeat(5,1fr);gap:7px;margin:14px 0 12px}.suits a{border-radius:10px;padding:8px 9px;font-size:13px;font-weight:600;line-height:1.2;min-height:48px;text-decoration:none;background:var(--done);overflow-wrap:anywhere}.suits a.x{background:var(--lost)}.suits a span{display:block;font-weight:400}
@media(max-width:1180px){.desk{grid-template-columns:330px minmax(0,1fr);height:auto}.desk>*{overflow:visible}.left{grid-row:1/3}.pick{position:static}.proof{border:0;border-top:1px solid var(--line);padding:20px 28px}.first{grid-template-columns:minmax(0,360px) minmax(0,1fr)}}
@media(max-width:900px){body{font-size:16px}.head{height:auto;flex-wrap:wrap;padding:11px 16px 0;gap:8px 9px}.head h1{font-size:20px}.free{font-size:12px;padding:4px 7px}.day{display:none}.tabs{width:100%;margin:0;height:46px}.tabs button{flex:1;text-align:center;padding:0 4px;white-space:nowrap}
.wrap{padding:14px 12px 24px;gap:14px}.first,.duo{grid-template-columns:minmax(0,1fr);gap:14px}.case{order:2}.card{padding:16px;border-radius:18px}.case{gap:11px}.pair{--s:38px}.case h2{font-size:24px}.case p{font-size:15px;line-height:1.4}.meters{gap:10px}.top b{font-size:22px}.two b{font-size:20px}.two>div{padding:9px 12px}.button{min-height:44px}
.over{display:block}.find{width:100%;margin-top:10px;height:44px;font-size:16px}.pick .find{margin:0}.wait{grid-template-columns:1fr 1fr;gap:8px 14px;padding:11px 0}.wait .dots{grid-column:1/3}.dots{--s:44px;gap:8px}.many .dot:nth-child(n+4):not([aria-pressed=true]){display:none}.dot.more::after{left:35px}.all{min-height:44px}.tested{flex-wrap:wrap;gap:6px;padding:16px}.tested u{margin:0}.pairs>*{grid-template-columns:32px minmax(0,1fr) 46px 80px;gap:8px;min-height:54px}
.desk{display:block;min-height:0}.left{border:0}.pick{padding:12px}.pills{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 -12px;padding:0 12px}.pills button{min-height:44px;font-size:14px;padding:0 13px}.sorts button{min-height:44px}.it{padding:9px 12px;min-height:72px}.cost{display:block!important;color:var(--ink)}.desk:not(.open) .mid,.desk:not(.open) .proof,.desk.open .left{display:none}.mid{padding:6px 16px 18px}.proof{padding:16px}.back{display:flex;align-items:center;min-height:44px;font-weight:600}.title h2{font-size:22px}.answer{font-size:17px;margin:11px 0 14px}.mid .meters{grid-template-columns:minmax(0,1fr);gap:12px}.why div{grid-template-columns:112px 1fr;font-size:15px}.proof .button{min-height:44px}.what input{height:44px}
.table{font-size:13px}.table th,.table td{padding:9px 6px}.table th{font-size:12px}.big{font-size:46px}.suits{grid-template-columns:repeat(2,1fr)}}
</style><script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script></head><body><main>
<div class="head"><h1>Takeover Odds</h1><span class="free">Admins Only</span><div class="tabs" role="tablist" id="tabs"></div><span class="day" id="day"></span></div>
<p id="wait" class="wrap" role="status">One moment…</p>
<div id="picture" class="wrap" role="tabpanel" aria-labelledby="tab0" hidden></div><div id="deals" class="desk" role="tabpanel" aria-labelledby="tab1" hidden></div><div id="record" class="wrap" role="tabpanel" aria-labelledby="tab2" hidden></div>
</main>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
/** h("div.card", {…}, …): an element with its classes, its properties and what is inside. Text stays text. */
const h = (name, about, ...inside) => {
    const [tag, ...classes] = name.split("."), one = document.createElement(tag), plain = about?.constructor === Object ? about : null;
    one.className = classes.join(" ");
    for (const [key, value] of Object.entries(plain ?? {})) if (key === "css") one.style.cssText = value; else if (key in one) one[key] = value; else one.setAttribute(key, value);
    one.append(...[plain ? null : about, ...inside].flat(2).filter((part) => part !== null && part !== undefined && part !== false));
    return one;
};
const MONTH = 30.4, LEAST = 1.1, FEW = 7;
const number = (value) => value.toLocaleString("en-US"), dollars = (value) => "$" + value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dayOf = (text, short) => new Date(text + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", ...(!short && { year: "numeric" }), timeZone: "UTC" });
const plus = (text, days) => new Date(Date.parse(text + "T12:00:00Z") + days * 864e5).toISOString().slice(0, 10);
const signed = (part) => { const size = Math.round(Math.abs(part) * 100); return (size ? (part > 0 ? "+" : "−") : "") + size + "%"; };
const of100 = (part) => (Math.round(part * 100) < 1 ? "Near 0" : String(Math.round(part * 100)));
const large = (value) => (value === null ? "Not known" : value >= 1e9 ? "About $" + (value / 1e9).toFixed(value >= 1e10 ? 0 : 1) + " billion" : "About $" + Math.round(value / 1e6) + " million");
const sentence = (text) => (text ? text.replace(/[.]?$/, ".") : ""), capital = (text) => (/^[a-z]+[A-Z]|^onsemi/.test(text) ? text : text[0].toUpperCase() + text.slice(1));
const lasted = (days) => { const months = Math.floor(days / MONTH); return months < 1 ? days + (days === 1 ? " day" : " days") : months + (months === 1 ? " month" : " months"); };
const plain = (text) => text.toLowerCase().normalize("NFD").replace(/[^a-z0-9& ]/g, "");
/** Between which shares the true one lies in 95 of 100 cases (Wilson). */
const range = (failed, all) => { const p = failed / all, z = 1.96, d = 1 + z * z / all, m = p + z * z / (2 * all), s = z * Math.sqrt(p * (1 - p) / all + z * z / (4 * all * all)); return [(m - s) / d, (m + s) / d].map((one) => Math.round(one * 100)); };
async function ask(path) {
    const answer = await fetch(path).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); }
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok || !found) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}
const mark = (ticker, name) => {
    const letter = () => h("span.mark", { ariaHidden: "true" }, name.replace(/^its /, "")[0].toUpperCase());
    if (!ticker) return letter();
    const pic = h("img.mark", { src: "/logos/" + ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp", alt: "", loading: "lazy" });
    pic.addEventListener("error", () => pic.replaceWith(letter()), { once: true });
    return pic;
};
// Why today's price can't tell a chance: in the list, beside the bar, and why that is so
const BLANK = {
    shares: ["Shares", "the buyer pays at least partly in shares", "Both share prices move together, so the gap to the old price says little."],
    unknown: ["No old price", "old price not known", "Nobody can say which price the news of the sale hadn't moved yet."],
    near: ["Too near", "offer too near the old price", "A few cents would change the result too much."],
    above: ["Above offer", "price is above the offer", "Some investors may expect a better offer or an extra payment."],
    date: ["No date", "no closing date given", "Without a date, the pay for waiting can't be taken off."],
};

try {
    const [past, now] = await Promise.all([ask("/admin/takeovers/odds"), ask("/takeovers.json")]);
    const NAMES = ["First 3 Months", "3 to 6 Months", "6 to 9 Months", "9 to 12 Months", "Over a Year"], SINCE = ["at the signing", "after 3 months", "after 6 months", "after 9 months", "after a year"];
    const groups = past.waits.map(([month, failed, all], at) => ({ month, failed, all, of: Math.round(failed / all * 100), range: range(failed, all), name: NAMES[at], since: SINCE[at] }));
    const suits = { all: past.sued.length, failed: past.sued.filter((one) => one[3]).length };

    // ------------------------------------------------------------ what the price says
    /** What the Treasury paid that day for so many years, in percent a year. */
    function rate(years) {
        const all = now.rates, next = all.findIndex(([long]) => long >= years);
        if (next === 0) return all[0][1];
        if (next < 0) return all.at(-1)[1];
        const [[from, low], [to, high]] = [all[next - 1], all[next]];
        return low + (high - low) * (years - from) / (to - from);
    }
    const waiting = (price, years) => price * rate(years) / 100 * years;
    /** The chance if the share fell back to lands: what the gap leaves after the pay for waiting, as a part of what would be lost. */
    const chance = (one, lands, wait) => (lands >= one.price ? 1 : Math.min(Math.max((one.worth - one.price - wait) / (one.worth - lands), 0), 1));
    function read(one) {
        const why = one.shares ? "shares" : one.before === null ? "unknown" : one.worth < one.before * LEAST ? "near" : one.price > one.worth * 1.005 ? "above" : !one.closing || !now.rates.length ? "date" : null;
        if (why) return { why };
        const [soon, late] = one.closing.map((day) => Math.max((Date.parse(day) - Date.parse(now.day)) / 864e5, 1) / 365), years = (soon + late) / 2, wait = waiting(one.price, years);
        return { why, years, wait, rate: rate(years), fear: chance(one, one.before, wait), low: chance(one, one.before * past.lands.low, waiting(one.price, late)), high: chance(one, one.before * past.lands.high, waiting(one.price, soon)) };
    }
    const deals = now.offers.map((one) => {
        const at = groups.findLastIndex((group) => one.days >= group.month * MONTH), more = past.more[one.ticker] ?? {}, found = read(one), per = (part) => Math.round(part * 100), group = groups[at];
        return { ...one, ...found, at, group, name: one.company.replace(/^.*\((.+)\)$/, "$1"), note: more.note ?? one.note, court: more.court, sued: /sued/i.test(one.step), mood: found.why ? null : per(found.low) > group.of ? "more" : per(found.high) < group.of ? "calm" : "same", words: plain(one.company + " " + one.ticker + " " + one.buyer) };
    });
    const by = new Map(deals.map((one) => [one.ticker, one])), worried = deals.filter((one) => one.mood === "more").sort((a, b) => b.fear - a.fear), calm = deals.filter((one) => one.mood === "calm" && one.at).sort((a, b) => b.at - a.at || b.group.of - b.fear * 100 - a.group.of + a.fear * 100);
    const lead = worried[0] ?? deals.find((one) => one.sued) ?? deals[0];

    // ------------------------------------------------------------ parts that stand in more than one place
    const rail = (kind, from, at, to) => h("div.rail" + kind, h("i", { css: "left:" + from + "%;width:" + Math.max(to - from, 1) + "%" }), h("u", { css: "left:" + Math.max(at, 0.6) + "%" }));
    const twenty = () => h("div.twenty", { ariaHidden: "true" }, past.sued.map((_, at) => h("em" + (at < suits.failed ? ".x" : ""))));
    const meter = (name, big, small, bar, below) => h("div", h("div.top", h("span", name), h("b", big, h("small", small))), bar, h("small", below));
    const meters = (one) => h("div.meters",
        one.sued ? meter("Past Deals the US Sued Over", suits.failed + " ", "of " + suits.all + " failed", twenty(), "Too few cases for a chance")
            : meter(one.at ? "Past Deals Open This Long" : "All Past Deals, From the Signing", one.group.of + " ", "of 100 failed", rail("", one.group.range[0], one.group.of, one.group.range[1]), "Likely " + one.group.range.join(" to ") + ". " + one.group.failed + " of " + number(one.group.all) + " failed"),
        one.why ? meter("Today’s Share Price", "–", "", h("div.rail"), "Can’t be read: " + BLANK[one.why][1])
            : meter("Today’s Share Price", of100(one.fear) + " ", "of 100, rough", rail(".byprice", one.low * 100, one.fear * 100, one.high * 100), one.high < 0.005 ? "Price sits at the offer, after pay for waiting" : "Further below the offer means more doubt. Could be " + Math.round(one.low * 100) + " to " + Math.round(one.high * 100)));
    const headline = (one) => {
        if (one.sued) return "The US Sued. " + suits.failed + " of " + suits.all + " Such Deals Failed.";
        const first = "Past Deals: " + one.group.of + " of 100 Failed.";
        return one.why ? first : first + " Today’s Price Suggests " + (one.mood === "same" ? "About the Same." : one.fear < 0.005 ? "Less Than 1." : "About " + of100(one.fear) + ".");
    };
    const ends = (one) => {
        const known = one.before !== null && one.before < one.price;
        return h("div.two", h("div", h("small", "If It Finishes"), h("b", signed(one.worth / one.price - 1)), h("small", "to the offer, " + dollars(one.worth))),
            h("div", h("small", "If It Fails"), h("b", known ? signed(one.before * past.lands.low / one.price - 1) + " to " + signed(one.before * past.lands.high / one.price - 1) : "Unknown"), h("small", known ? "old price " + dollars(one.before) + ". Half of past failures landed this near it" : one.before === null ? "old price not known" : "old price was higher, " + dollars(one.before))));
    };
    const expected = (one) => (!one.expected ? "No date given" : capital(one.expected).replace(/^Open\b/, "No date now"));

    // ------------------------------------------------------------ Big Picture
    const box = h("div.card.case", { ariaLive: "polite" });
    function pick(one) {
        box.replaceChildren(h("div.pair", mark(one.ticker, one.name), "could be bought by", mark(one.logo, one.buyer)),
            h("div", h("h2", headline(one)), h("p", [capital(one.buyer) + " offered to buy " + one.name + " " + lasted(one.days) + " ago.", sentence(one.note), one.mood === "more" ? "The price sits well below the offer: investors see a danger that the waiting time can’t show." : one.mood === "calm" ? "Investors worry less than the waiting time alone suggests." : ""].filter(Boolean).join(" "))),
            meters(one), h("dl.facts", h("dt", "Expected to finish"), h("dd", expected(one)), h("dt", "Size"), h("dd", large(one.deal))), ends(one), h("button.button.main", { type: "button", onclick: () => go("deal=" + one.ticker) }, "See Why"));
        for (const dot of $("picture").querySelectorAll(".dot")) dot.setAttribute("aria-pressed", dot.dataset.of === one.ticker);
    }
    const brief = (name) => (name.length > 15 ? name.replace(/ (Instruments|Holdings?|Entertainment|Industries|Bancshares|Automotive|Warehouse|Health|Energy|Technologies|Communications|Interactive|Solutions|Group)$/, "") : name);
    const dot = (one) => h("button.dot" + (one.mood === "more" ? ".more" : ""), { type: "button", title: one.company + ", by " + one.buyer, "data-of": one.ticker, onclick: () => { pick(one); if (innerWidth < 901) box.scrollIntoView({ block: "start", behavior: "smooth" }); } }, mark(one.ticker, one.name), h("span", brief(one.name)));
    const row = (name, many, big, small, bar, some) => {
        const dots = h("div.dots", some.map(dot)), line = h("div.wait" + (some.length > FEW ? ".many" : ""), h("div.when", h("b", name), h("small", many + " open now")), h("div.share", h("b", big + " ", h("small", small)), bar), dots);
        if (some.length > FEW) { const all = h("button.all", { type: "button", onclick: () => { line.classList.remove("many"); all.remove(); } }, "Show All " + some.length); dots.append(all); }
        return line;
    };
    const SHADE = [25, 38, 55, 78, 100], sued = deals.filter((one) => one.sued), size = (one) => one.deal ?? 0;
    const rows = [...(sued.length ? [row("Sued by the US", sued.length, suits.failed, "of " + suits.all + " failed", twenty(), sued)] : []),
        ...groups.map((group, at) => { const own = deals.filter((one) => one.at === at && !one.sued).sort((a, b) => (at < 2 ? (b.mood === "more") - (a.mood === "more") : 0) || size(b) - size(a)); return row(group.name, own.length, group.of, "of 100 failed", h("div.rail", h("i", { css: "left:0;width:" + Math.min(group.of * 2, 100) + "%;background:color-mix(in srgb, var(--past) " + SHADE[at] + "%, var(--page))" })), own); }).reverse()];
    const seek = h("input.find", { type: "search", placeholder: "Find a company", ariaLabel: "Find a company", autocomplete: "off", oninput: () => {
        const asked = plain(seek.value.trim()), found = deals.filter((one) => one.words.includes(asked));
        for (const one of $("picture").querySelectorAll(".dot")) one.classList.toggle("dim", Boolean(asked) && !found.some((deal) => deal.ticker === one.dataset.of));
        if (asked) for (const more of $("picture").querySelectorAll(".all")) more.click();
        if (asked && found.length === 1) pick(found[0]);
    } });
    const versus = (title, about, names, list) => h("div.card", h("h2", title), h("p.sub", about), h("div.pairs", h("div.names", h("span"), h("span"), ...names.map((name) => h("span.right", name))), list.map(([one, below, left, right]) => h("button", { type: "button", onclick: () => go("deal=" + one.ticker) }, mark(one.ticker, one.name), h("span", one.name, h("small", below)), h("span.right", left), h("span.right", right)))));
    const soon = deals.filter((one) => one.at && one.at < groups.length - 1 && one.stage !== "closing").map((one) => [one, Math.ceil(groups[one.at + 1].month * MONTH) - one.days]).filter(([, left]) => left <= 45).sort((a, b) => b[0].at - a[0].at || a[1] - b[1]).slice(0, 6);
    const tests = past.test.map(([month, learned, from, failed, all], at) => ({ month, said: Math.round(learned / from * 100), was: Math.round(failed / all * 100), failed, all, range: range(failed, all), since: SINCE[at] })), [nine, year] = tests.slice(-2);
    $("picture").append(h("section.first", box, h("div.card.waits", h("div.over", h("div", h("h2", deals.length + " Open Deals. Long Waits Fail More Often."), h("p.sub", "Press a company. Of 100 past deals still open this long, so many failed:")), seek), rows, worried.length ? h("div.key", h("span", h("i", { css: "background:var(--price)" }), "The price shows more doubt than past deals")) : null)),
        h("section.duo", versus("Where Price and Past Disagree", "Chance of failing, of 100. The price can be read for " + deals.filter((one) => !one.why).length + " of " + deals.length + " deals.", ["Past Deals", "Price, Rough"], [...worried.slice(0, 4).map((one) => [one, "Price more worried"]), ...calm.slice(0, 4).map((one) => [one, "Price less worried"])].map(([one, below]) => [one, below, h("span.pill.n", String(one.group.of)), h("span.pill.p", of100(one.fear))])),
            soon.length ? versus("Soon in a Riskier Group", "Still open on that day, they join a group that failed more often.", ["Today", "From That Day"], soon.map(([one, left]) => [one, dayOf(plus(now.day, left)), h("span.pill.n", String(one.group.of)), h("span.pill", String(groups[one.at + 1].of))])) : null),
        h("button.card.tested", { type: "button", onclick: () => go("record") }, h("b", "Tested"), h("span", "After 9 months of waiting, we’d have said " + nine.said + " of 100 deals fail. " + nine.was + " did. After a year: " + year.said + " said, " + year.was + " failed."), h("u", "See Track Record")),
        h("p.end", "Closing prices of " + dayOf(now.day) + ". An estimate, not a promise, and it can be wrong. It counts " + number(past.total) + " signed US deals of " + past.years.join(" to ") + ". Deals dropped before papers went to owners are missing, so the true share that fails is higher. " + past.better + " deals that went to a better bidder count as neither. If a deal fails, nobody knows where the price lands. Share prices are from Yahoo and not licensed. Not investment advice."));
    pick(lead);

    // ------------------------------------------------------------ Open Deals
    const FILTERS = [["All", () => true], ["Price More Worried", (one) => one.mood === "more"], ["Price Less Worried", (one) => one.mood === "calm"], ["Open 9 Months or More", (one) => one.at > 2], ["Price Can’t Be Read", (one) => one.why]];
    const SORTS = [["Past Deals ↓", (a, b) => b.sued - a.sued || b.days - a.days], ["Price ↓", (a, b) => (b.why ? -1 : b.fear) - (a.why ? -1 : a.fear)]];
    const chosen = { filter: 0, sort: 0, deal: lead }, list = h("div"), mid = h("div.mid"), proof = h("div.proof");
    const search = h("input.find", { type: "search", placeholder: "Company, buyer or ticker", ariaLabel: "Find a deal", autocomplete: "off", oninput: () => draw() });
    const filters = h("div.pills", { role: "group", ariaLabel: "Show" }, FILTERS.map(([name, fits], at) => h("button", { type: "button", onclick: () => { chosen.filter = at; draw(); } }, name + " " + deals.filter(fits).length)));
    const sorts = SORTS.map(([name], at) => h("button", { type: "button", onclick: () => { chosen.sort = at; draw(); } }, name));
    $("deals").append(h("div.left", h("div.pick", search, filters, h("div.sorts", h("span", "Chance of failing, of 100"), sorts), h("details.words", h("summary", "What the Words Mean"), h("p", h("b", "Shares: "), "the buyer pays at least partly in shares. ", h("b", "Too near: "), "the offer is under 10% above the old price. ", h("b", "Above offer: "), "the price is higher than the offer. ", h("b", "No date: "), "no closing date given. In each case the price can’t tell a chance."))), list), mid, proof);
    function draw() {
        const asked = plain(search.value.trim()), found = deals.filter((one) => FILTERS[chosen.filter][1](one) && one.words.includes(asked)).sort(SORTS[chosen.sort][1]);
        [...filters.children].forEach((one, at) => one.setAttribute("aria-pressed", at === chosen.filter)); sorts.forEach((one, at) => one.setAttribute("aria-pressed", at === chosen.sort));
        list.replaceChildren(...found.map((one) => h("button.it", { type: "button", "aria-current": one === chosen.deal, "data-of": one.ticker, onclick: () => go("deal=" + one.ticker) }, mark(one.ticker, one.name), h("span", h("b", one.name), h("small", lasted(one.days) + ", by " + one.buyer), h("small.cost", dollars(one.price) + ", offer " + dollars(one.worth))),
            h("span.right" + (one.sued ? ".bad" : ""), one.sued ? "Sued" : String(one.group.of)), h("span.right" + (one.why ? ".no" : ""), one.why ? BLANK[one.why][0] : of100(one.fear)))));
        if (!found.length) list.append(h("p.none", "No open deal fits. We only list deals whose terms we read in an SEC filing."));
    }
    /** How many trading days lie in the days before the newest price: the weekdays without about nine holidays a year. */
    const trading = (days) => { let many = 0; for (let back = 0; back < days; back++) { const day = new Date(Date.parse(now.day) - back * 864e5).getUTCDay(); if (day && day < 6) many++; } return Math.round(many * 252 / 261); };
    async function chart(one, place) {
        const names = [one.ticker, ...(one.ratio !== null && one.pays ? [one.pays] : [])], found = await ask("/closes-of?names=" + encodeURIComponent(names.join(","))).catch(() => null);
        const closes = (ticker) => found?.[ticker]?.prices.slice(2) ?? [], all = closes(one.ticker), theirs = names[1] ? closes(names[1]) : null;
        const length = Math.min(all.length, trading(one.days) + 52), from = all.length - length, start = Math.max(all.length - 1 - trading(one.days), from);
        const points = all.slice(from).map((price, at) => [typeof price === "number" ? price : null, from + at < start ? null : theirs ? (typeof theirs[theirs.length - length + at] === "number" ? (one.cash ?? 0) + one.ratio * theirs[theirs.length - length + at] : null) : one.worth]);
        const prices = points.map((point) => point[0]).filter((price) => price !== null);
        if (prices.length < 20 || chosen.deal !== one) return;
        const wide = innerWidth > 900 ? 640 : 360, high = innerWidth > 900 ? 200 : 170, old = one.before, values = [...prices, ...points.map((point) => point[1]).filter((price) => price !== null), ...(old === null ? [] : [old])], least = Math.min(...values), most = Math.max(...values), room = (most - least) * 0.06 || 1, right = wide - 58, step = Math.max(1, Math.ceil(points.length / 46));
        const x = (at) => (at + 0.5) / points.length * right, y = (price) => 8 + (most + room - price) / (most - least + 2 * room) * (high - 32);
        const draw = (tag, about, text) => { const part = document.createElementNS("http://www.w3.org/2000/svg", tag); Object.entries(about).forEach(([key, value]) => part.setAttribute(key, value)); if (text) part.textContent = text; return part; };
        const svg = draw("svg", { viewBox: "0 0 " + wide + " " + high, role: "img", "aria-label": "Price of " + one.name + " with the offer as a line" });
        for (const part of [0, 0.5, 1]) { const price = least + (most - least) * part; svg.append(draw("path", { d: "M0 " + y(price) + "H" + right, class: "line" }), draw("text", { x: wide, y: y(price) + 4, "text-anchor": "end" }, most < 20 ? dollars(price) : "$" + Math.round(price))); }
        for (let at = 0; at < points.length; at += step) {
            const some = points.slice(Math.max(0, at - 1), at + step).map((point) => point[0]).filter((price) => price !== null);
            if (!some.length) continue;
            const first = some[0], last = some.at(-1), center = x(Math.min(at + (step - 1) / 2, points.length - 1)), width = Math.max(right / points.length * step * 0.6, 1.5), top = y(Math.max(first, last));
            svg.append(draw("path", { d: "M" + center + " " + y(Math.max(...some)) + "V" + y(Math.min(...some)), class: last >= first ? "u" : "d" }), draw("rect", { x: center - width / 2, y: top, width, height: Math.max(y(Math.min(first, last)) - top, 1.2), class: last >= first ? "u" : "d", "stroke-width": 0 }));
        }
        const line = points.map((point, at) => (point[1] === null ? null : x(at).toFixed(1) + " " + y(point[1]).toFixed(1))).filter(Boolean);
        if (line.length) svg.append(draw("path", { d: "M" + line.join("L"), class: "offer" }));
        if (old !== null) svg.append(draw("path", { d: "M0 " + y(old) + "H" + right, class: "old" }));
        svg.append(draw("text", { x: right, y: high - 4, "text-anchor": "end" }, dayOf(now.day)), ...(line.length && start > from ? [draw("text", { x: Math.min(x(start - from), right - 190), y: high - 4 }, "Signed " + dayOf(one.signed, true))] : []));
        place.append(h("h3", "Price and Offer"), h("div.names2", h("span", h("i"), "Offer"), old === null ? null : h("span.old", h("i"), "Before the first news")), svg);
    }
    function show(one) {
        chosen.deal = one;
        const why = [["Open For", lasted(one.days) + ", since " + dayOf(one.signed)], ["Price and Offer", dollars(one.price) + ", offer " + dollars(one.worth) + (one.shares ? " at that day’s prices" : " in cash")], ["Waiting For", one.step.replace(/^Regulator sued/, "The court").replace(/^Vote/, "Owners’ vote").replace("Both votes", "Votes of both companies") + (one.stepDay ? ", " + dayOf(one.stepDay) : "")], ["What We Know", sentence(one.note) || "Nothing unusual in the papers we read"], ...(one.extra ? [[/^or /i.test(one.extra) ? "Or Instead" : "On Top", capital(sentence(one.extra).replace(/^(or|and) /i, ""))]] : []), ...(one.court ? [["In Court", one.court]] : []), ["Expected to Finish", expected(one)], ["Size", large(one.deal)]];
        const place = h("div.chart"), parts = [];
        if (!one.why) {
            const lands = h("b"), says = h("b"), slide = h("input", { type: "range", min: (one.before * 0.5).toFixed(2), max: (one.worth * 0.97).toFixed(2), step: "0.01", ariaLabel: "Price if the deal fails" }), tell = () => { lands.textContent = dollars(Number(slide.value)); says.textContent = of100(chance(one, Number(slide.value), one.wait)) + " of 100"; };
            slide.value = one.before; slide.addEventListener("input", tell); tell();
            parts.push(h("div.what", h("h3", "What If It Lands Somewhere Else?"), h("p", "The price reading rests on one guess: where the share lands if the deal fails. Move it."), slide, h("div", h("span", "Lands at ", lands), h("span.right", "Chance of failing ", says))));
        }
        mid.replaceChildren(h("button.back", { type: "button", onclick: () => go("deals") }, "‹ All Open Deals"), h("div.title", mark(one.ticker, one.name), h("div", h("h2", one.name), h("small", one.ticker + ", could be bought by " + one.buyer))), h("p.answer", headline(one)), meters(one), h("h3.gap", "Why"), h("dl.why", why.map(([name, what]) => h("div", h("dt", name), h("dd", what)))), ends(one), ...parts, place);
        chart(one, place);
        const line = (name, value, sum = "") => [h("dt" + sum, name), h("dd" + sum, value)], months = Math.round((one.years ?? 0) * 12);
        proof.replaceChildren(h("h3", "Past Deals Like This"), h("dl", line(one.at ? "Still open " + one.group.since : "All signed deals", number(one.group.all)), line("Failed later", String(one.group.failed)), line("Failed, of 100", String(one.group.of), ".sum")), h("p", "With this many cases, the true figure is likely " + one.group.range.join(" to ") + ". It knows only how long the deal has waited" + (one.sued ? ", not that the US sued. So we show the " + suits.failed + " of " + suits.all + " instead." : ".")),
            h("h3", "How the Price Is Read"), ...(one.why ? [h("p", "Can’t be read: " + BLANK[one.why][1] + ". " + BLANK[one.why][2] + " We leave it blank.")]
                : [h("dl", line("Offer", dollars(one.worth)), line("Price now", "− " + dollars(one.price)), line("Pay for waiting, " + (months < 1 ? "under a month" : "about " + months + (months === 1 ? " month" : " months")) + " at " + one.rate.toFixed(2) + "% a year", "− " + dollars(one.wait)), line("Left for the risk", dollars(Math.max(one.worth - one.price - one.wait, 0))), line("Divided by offer less old price", dollars(one.worth - one.before)), line("Chance of failing", of100(one.fear) + " of 100", ".sum")),
                    h("p", "The range is a middle guess, not a limit. It uses " + past.lands.many + " past failures: half landed between " + Math.round((1 - past.lands.low) * 100) + "% below and " + Math.round((past.lands.high - 1) * 100) + "% above the old price. It also uses the earliest and latest closing date the company gives.")]),
            h("h3", "Check It Yourself"), h("p", "Old price" + (one.before === null ? " not known" : ": " + (one.about ? "about " : "") + dollars(one.before) + (one.beforeDay ? ", " + dayOf(one.beforeDay) : "")) + ". Terms read on " + dayOf(one.read) + "."), h("a.button", { href: one.url, target: "_blank", rel: "noopener" }, "Open the SEC Filing ↗"));
        mid.scrollTop = proof.scrollTop = 0;
    }

    // ------------------------------------------------------------ Track Record
    const kept = past.kept, chips = (names, kind = "") => h("div.chips", names.map((name) => h("span" + kind, name))), table = (heads, lines) => h("table.table", h("tr", heads.map((name) => h("th", name))), lines.map((line) => h("tr", line.map((cell) => h("td", cell)))));
    $("record").append(h("div.card", h("h2", "Waiting: Learned on " + past.years[0] + " to 2019, Tested on 2020 to " + past.years[1]), h("p.sub", "Of 100 deals still open this long, so many failed. What we’d have said comes only from the earlier deals. The five waiting times were chosen with all years known."),
        table(["Still Open", "We’d Have Said", "What Happened", "Likely Range", "Failed / Tested"], tests.map((one) => [capital(one.since), h("b", String(one.said)), h("b", String(one.was)), one.range.join(" to "), one.failed + " / " + one.all])),
        h("p.sub", h("b", "What this proves: "), "waiting tells groups of deals apart. ", h("b", "What it doesn’t: "), "which deal in a group will fail. Most deals open over a year still finished. The page itself uses all ten years together, so it says " + groups.at(-1).of + " after a year. " + past.better + " deals that went to a better bidder are left out of every count.")),
        h("section.duo", h("div.card", h("h2", "Price: Did It Warn Before Failures?"), h("div.big", past.warned.over.length + " of " + (past.warned.over.length + past.warned.missed.length)), h("p.sub", "failed cash deals where the price showed a chance above 50 of 100 a month before the end. This isn’t a hit rate, as false alarms can’t be counted: our price source drops a company once it is bought. Pay for waiting wasn’t taken off here."), chips(past.warned.over, ".h"), h("b", "Missed"), chips(past.warned.missed)),
            h("div.card", h("h2", "How Today’s Estimates Turn Out"), h("p.sub", (kept.since ? "Each day’s estimates are saved and never changed: " + number(kept.days) + (kept.days === 1 ? " day" : " days") + " since " + dayOf(kept.since) + "." : "Each day’s estimates will be saved and never changed.") + (kept.ended.length ? " These deals ended since:" : " No saved deal has ended yet.")),
                kept.ended.length ? table(["Deal", "Past Deals Said", "Price Said", "What Happened"], kept.ended.slice(0, 20).map(([name, how, day, waited, priced]) => [name, waited + " of 100", priced === null ? "–" : priced + " of 100", how + ", " + dayOf(day, true)])) : null,
                h("ul", h("li", h("b", "Deals dropped early. "), "Those that ended before papers went to owners are missing, so the true share that fails is higher."), h("li", h("b", "Where a price lands. "), "Of " + past.lands.many + " failures we could follow, " + past.lands.below + " ended below the old price a month later and " + past.lands.above + " above it, with dividends counted.")), h("a.button", { href: "/takeovers?new=1&view=past" }, "See Every Past Deal"))),
        h("div.card", h("h2", "When the US Sued: " + suits.failed + " of " + suits.all + " Failed"), h("p.sub", "Every case we found among our " + number(past.total) + " deals where the US itself sued to stop it, each checked against the announcement: press one to read it. Cases settled on the day of the suit don’t count. Under 30 cases we give no chance, only the count."),
            h("div.suits", past.sued.map(([name, buyer, when, failed, url]) => h("a" + (failed ? ".x" : ""), { href: url, target: "_blank", rel: "noopener" }, name, h("span", buyer + ", " + when)))), h("div.key", h("span", h("i", { css: "background:var(--lost)" }), "Failed"), h("span", h("i", { css: "background:var(--done)" }), "Finished"))));

    // ------------------------------------------------------------ the three tabs. The address says what is open, so Back works
    const TABS = [["Big Picture", "picture", ""], ["Open Deals", "deals", "deals"], ["Track Record", "record", "record"]];
    const tabs = TABS.map(([name, , to], at) => h("button", { type: "button", role: "tab", id: "tab" + at, "aria-controls": TABS[at][1], onclick: () => go(to), onkeydown: (event) => { const way = { ArrowRight: 1, ArrowLeft: 2 }[event.key]; if (way) { const next = (at + way) % 3; go(TABS[next][2]); tabs[next].focus(); } } }, name));
    $("tabs").append(...tabs);
    function go(to) { if (location.hash.slice(1) !== to) history.pushState(null, "", to ? "#" + to : location.pathname); turn(); }
    function turn() {
        const said = location.hash.slice(1), deal = by.get(said.startsWith("deal=") ? decodeURIComponent(said.slice(5)) : ""), at = deal || said === "deals" ? 1 : said === "record" ? 2 : 0, was = TABS.findIndex(([, name]) => !$(name).hidden);
        TABS.forEach(([, name], n) => { $(name).hidden = n !== at; tabs[n].setAttribute("aria-selected", n === at); tabs[n].tabIndex = n === at ? 0 : -1; });
        $("deals").classList.toggle("open", Boolean(deal));
        if (at === 1) { show(deal ?? chosen.deal); if (list.children.length && was === 1) for (const one of list.children) one.setAttribute("aria-current", one.dataset.of === chosen.deal.ticker); else { draw(); if (deal && innerWidth > 1180) list.querySelector("[aria-current=true]")?.scrollIntoView({ block: "center" }); } }
        if (at !== was || innerWidth < 901) scrollTo(0, 0);
    }
    addEventListener("popstate", turn);
    $("day").textContent = "Closing prices of " + dayOf(now.day);
    $("wait").hidden = true;
    turn();
} catch (error) { $("wait").hidden = false; $("wait").textContent = error.message; }
</script></body></html>`;
