// What admin.js sends at /admin: one file with its styles and its code. ONCE becomes a word that is new each time, without which the
// browser runs nothing, and FONT the address of the site's font. Everything that people typed, such as their names, is set as text
// and never as HTML. The other tabs ask desk.js.
// No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Overview: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:#fff;color:#111;font:400 15px/1.5 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1140px;margin:0 auto;padding:20px 20px 64px}
.top{align-items:baseline;display:flex;justify-content:space-between;gap:20px;font-size:13px}.top>a:first-child{font-size:18px;font-weight:700;text-decoration:none;letter-spacing:-.01em}a,.link{color:#111;text-decoration:underline;text-underline-offset:3px}
h1{font-size:28px;line-height:1.2;letter-spacing:-.02em;margin:24px 0 0;overflow-wrap:anywhere;text-wrap:balance}h2{font-size:18px;line-height:1.35;font-weight:600;margin:0 0 12px}h3{font-size:15px;font-weight:600;margin:20px 0 4px}
#foot{margin-top:16px}#back{margin-top:16px}p{margin:0}.note{color:#555;font-size:13px}.sub{color:#555;margin-top:4px}.gap{margin-top:12px}
.tabs{display:flex;gap:28px;border-bottom:1px solid #dedede;margin-top:16px}.tabs a{padding:10px 0;margin-bottom:-1px;min-height:44px;color:#555;font-weight:500;text-decoration:none;border-bottom:2px solid transparent}.tabs a[aria-current]{color:#111;font-weight:600;border-color:#111}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}.pills a{border:1px solid #dedede;border-radius:20px;padding:6px 14px;min-height:36px;color:#444;font-weight:500;text-decoration:none}.pills a[aria-current]{border-color:#111;background:#f0f0f0;color:#111;font-weight:600}
section{border:1px solid #dedede;border-radius:12px;padding:20px;margin-top:16px;min-width:0}.head{display:flex;justify-content:space-between;align-items:center;gap:8px 16px;flex-wrap:wrap;margin-bottom:12px}.head h2{margin:0}.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.find{display:flex;gap:8px;margin-bottom:12px}
input,textarea,select{font:inherit;color:inherit;border:1px solid #b3b3b3;border-radius:10px;padding:8px 12px;min-height:40px;width:100%;background:#fff}textarea{min-height:150px;resize:vertical;display:block}input[type=checkbox]{width:20px;min-height:20px;height:20px;margin:0;accent-color:#111;flex:none}input[type=file]{padding:6px}::file-selector-button{font:inherit;font-weight:500;color:#111;background:#fff;border:1px solid #b3b3b3;border-radius:7px;padding:3px 12px;margin-right:12px;cursor:pointer}
button,.press{font:inherit;font-weight:500;color:#111;background:#fff;border:1px solid #b3b3b3;border-radius:10px;padding:8px 16px;min-height:40px;cursor:pointer;white-space:nowrap;text-decoration:none;text-align:center;display:inline-block}
button:hover,.press:hover{background:#f3f3f3}button.main,.press.main{background:#111;border-color:#111;color:#fff}button.bad{color:#b42318;border-color:#b42318}button:disabled{opacity:.45;cursor:default}
button.link{border:0;padding:0;min-height:0;background:none;font-weight:500;white-space:normal;text-align:left;overflow-wrap:anywhere}
:focus-visible{outline:2px solid #111;outline-offset:2px}
.wide{overflow-x:auto}.wide td{white-space:nowrap}.wide+.note{margin-top:16px}table{border-collapse:collapse;width:100%}th,td{padding:10px 12px;text-align:left;border-top:1px solid #dedede;vertical-align:top}
thead th{border-top:0;font-size:13px;font-weight:500;color:#555;white-space:nowrap}th:first-child,td:first-child{padding-left:0}th:last-child,td:last-child{padding-right:0}td+td,th+th{border-left:1px solid #eee}
.right{text-align:right}
.who small{display:block;color:#555;font-size:13px;overflow-wrap:anywhere}
.mark{display:inline-block;font-size:13px;line-height:1.5;border:1px solid #b3b3b3;border-radius:6px;padding:0 6px;white-space:nowrap}.mark.bad{color:#b42318;border-color:#b42318}.mark.good{color:#0b6b4f;border-color:#0b6b4f}.mark.warn{color:#8a5a10;border-color:#b7791f}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.pages{justify-content:space-between;margin-top:12px}
dl{display:grid;grid-template-columns:200px 1fr;margin:0}dt,dd{margin:0;padding:8px 0;border-top:1px solid #dedede;overflow-wrap:anywhere}dt{color:#555;padding-right:12px}dt:first-of-type,dt:first-of-type+dd{border-top:0}
.do{display:grid;grid-template-columns:1fr auto;gap:12px 20px;align-items:center;padding:12px 0;border-top:1px solid #dedede}.do:first-of-type{border-top:0;padding-top:0}
.do form{grid-column:1/-1;display:flex;gap:8px}.stocks{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}.stocks li{border:1px solid #dedede;border-radius:8px;padding:4px 10px}
.stocks button{margin-left:8px}#said{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#111;color:#fff;border-radius:10px;padding:12px 18px;max-width:min(560px,92vw);z-index:2}
details summary{cursor:pointer;font-size:18px;font-weight:600}details .shelf{margin-top:16px}details .wide{margin-top:12px}
.need{display:grid;grid-template-columns:1fr auto;gap:4px 16px;align-items:center;padding:12px 0;border-top:1px solid #dedede}.need b{font-weight:600}.need .note{display:block}.sign{position:relative;padding-left:18px}.sign::before{content:"";position:absolute;left:0;top:.45em;width:9px;height:9px;border-radius:50%;background:#0b6b4f}.sign.warn::before{background:#b7791f;border-radius:2px}
.fine{display:flex;gap:6px 24px;flex-wrap:wrap;border-top:1px solid #dedede;padding-top:14px}
.big{display:grid;grid-template-columns:repeat(3,1fr)}.big button{border:0;border-radius:0;background:none;text-align:left;padding:4px 16px 12px 0;border-bottom:2px solid #eee;white-space:normal}.big button+button{padding-left:16px}.big button[aria-pressed=true]{border-color:#111}
.big b,.figs b{display:block;font-size:26px;line-height:1.25;letter-spacing:-.02em;font-weight:700}.big span,.figs span{color:#555;font-size:13px;font-weight:400;display:block}.figs{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:8px}.figs.small b{font-size:18px}.big .up{color:#0b6b4f}
.chart{display:block;width:100%;height:auto;margin-top:16px;overflow:visible}.chart text{font-size:13px;fill:#555}.chart .new{fill:#111}.chart .old{fill:#bdbdbd}.chart .line{stroke:#e8e8e8}.chart .base{stroke:#b3b3b3}
.rank{display:grid;grid-template-columns:minmax(0,1fr) 90px auto;gap:0 12px;align-items:center}.rank>*{padding:7px 0}.rank svg,.meter{display:block;width:100%;height:8px;padding:0}.rank rect{fill:#444}.rank b{text-align:right;font-weight:600}
.meter{max-width:320px;margin-top:4px}.meter .all{fill:#e4e4e4}.meter .used{fill:#444}
.cover{display:block;object-fit:cover;border:1px solid #dedede;border-radius:6px;background:#f3f3f3;width:64px;height:80px}
.plan{display:grid;grid-template-columns:110px 64px 1fr auto;gap:0 16px;padding:16px 0;border-top:1px solid #dedede;align-items:center}.head+.plan{border-top:0;padding-top:4px}.plan .when b{display:block;font-weight:600}.plan h3{margin:0}.plan .note{margin:0 0 4px}
.shelf{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:24px 16px}.item{display:flex;flex-direction:column;align-items:flex-start}.item .cover{width:100%;height:auto;aspect-ratio:4/5;border-radius:8px}.item h3{margin:10px 0 0}.item .row{margin-top:auto;padding-top:8px;flex-wrap:nowrap;width:100%}.item .row>*{flex:1;padding:8px 6px}.item .mark{margin-top:6px}
.look{display:grid;grid-template-columns:320px minmax(0,1fr);gap:24px}.look video,.look img{display:block;width:100%;border:1px solid #dedede;border-radius:8px;margin-bottom:12px;background:#f3f3f3}.look h3:first-child{margin-top:0}.look .look-at{display:block;width:100%;border:0;padding:0;background:none;cursor:zoom-in}.look .row+.note{margin-top:8px}.said{white-space:pre-wrap;overflow-wrap:anywhere}
.form{display:grid;gap:16px;max-width:640px}.form label>span{display:block;font-weight:600;margin-bottom:4px}.checks{display:flex;gap:8px 20px;flex-wrap:wrap}.checks label{display:flex;gap:8px;align-items:center;min-height:36px}.four{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.post{display:flex;gap:12px;align-items:center}.post .cover{width:44px;height:55px;flex:none}.post small{display:block;color:#555;font-size:13px}.results td{vertical-align:middle}.results .strong{font-weight:600}.results .net{padding-left:12px;border-left:1px solid #eee}
.cal{display:grid;grid-template-columns:250px 1fr;gap:10px 16px;align-items:center}.days{display:grid;grid-template-columns:repeat(18,1fr);gap:3px}.days i,.key i{background:#0b6b4f;border-radius:3px}.days i{height:22px}.days .none,.key .none{background:#e9e9e9}.days .missing,.key .missing{background:#fff;border:2px solid #b7791f}.days .before{background:none;border:1px dashed #cfcfcf}
.days span{white-space:nowrap;min-width:0}.key{display:flex;gap:6px 16px;flex-wrap:wrap;margin-top:14px}.key i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px}
.plan,.item{position:relative}.plan h3 a,.item h3 a{text-decoration:none}.whole::after{content:"";position:absolute;inset:0}.plan:hover h3 a,.item:hover h3 a{text-decoration:underline}.plan>.press,.item .row{position:relative;z-index:1}
.large{width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;border:0;padding:16px;background:#fff;color:#111;flex-direction:column;gap:12px}.large[open]{display:flex}.large .row b{flex:1;min-width:0}.large img,.large video{flex:1;min-height:0;min-width:0;max-width:100%;object-fit:contain}.large .row{flex-wrap:wrap}@media(max-width:600px){.large .row b{flex:1 0 100%}}
.phone{display:none}
@media(max-width:700px){body{font-size:16px}main{padding:16px 16px 64px}section{padding:16px}h1{font-size:26px;margin-top:20px}button,.press,input,select{min-height:44px}.press{padding:9px 14px}button.link{min-height:44px}.tabs{gap:0;justify-content:space-between}.pills a{min-height:44px;padding:9px 14px}.two{grid-template-columns:1fr;gap:0}
.computer{display:none!important}.phone{display:revert}.big button{padding-right:4px}.big button+button{padding-left:10px}
#people thead{display:none}#people tr{display:grid;grid-template-columns:1fr auto;border-top:1px solid #dedede;padding:8px 0}#people td{border:0;padding:2px 0}#people .who{grid-column:1/-1}#people td.late{font-size:13px;color:#555}#people td.late::before{content:attr(data-name) " "}
.plan{grid-template-columns:64px minmax(0,1fr) auto;gap:0 12px}.plan .cover{grid-column:1;grid-row:1/3}.plan .when{grid-column:2;grid-row:1;align-self:end}.plan .when{white-space:nowrap}.plan .when b{display:inline}.plan .text{grid-column:2;grid-row:2;align-self:start}.plan .press{grid-column:3;grid-row:1/3}
.shelf{grid-template-columns:1fr;gap:0}.item{display:grid;grid-template-columns:88px minmax(0,1fr);gap:0 12px;justify-items:start;padding:14px 0;border-top:1px solid #dedede}.item:first-child{border-top:0;padding-top:0}.item .cover{grid-column:1;grid-row:1/6}.item>:not(.cover){grid-column:2}.item h3{margin:0}
.look{grid-template-columns:1fr}.look video,.look img{max-width:280px}.four{grid-template-columns:1fr 1fr}.posts>div{padding:14px 0;border-top:1px solid #dedede}.posts details summary{font-size:15px;font-weight:500;text-decoration:underline;text-underline-offset:3px;min-height:44px;display:flex;align-items:center}.posts td,.posts th{padding:5px 0 5px 12px}.posts td+td,.posts th+th{border-left:0}
.cal{grid-template-columns:minmax(0,1fr);gap:4px}.days{margin-bottom:10px}.days i{height:18px}
dl{grid-template-columns:130px 1fr}.do{grid-template-columns:1fr}.do form{flex-direction:column}}
</style></head><body><main>
<nav class="top"><a href="/">BullArrow</a><span><a href="/admin/history">Company Financial History</a> &nbsp; <a href="/admin/takeovers">Takeover Odds</a> &nbsp; <a href="/admin/fund-reports">Fund Reports</a> &nbsp; <a href="/admin/check-up">Fund and Portfolio Check-Up</a> &nbsp; <a href="/company-watch">Company Watch</a> &nbsp; <a href="/account">Your Account</a></span></nav>
<nav class="tabs" aria-label="Admin" id="tabs"><a href="#overview">Overview</a><a href="#accounts">Accounts</a><a href="#marketing">Marketing</a><a href="#records">Records</a></nav>
<div id="tab" hidden></div>
<div id="all" hidden><h1 id="total">Accounts</h1><p class="sub" id="some"></p>
<section><form class="find" id="find"><input id="q" type="search" placeholder="Name or email" aria-label="Name or email" autocomplete="off"><button class="main">Search</button></form>
<p id="state" class="note" role="status">One moment…</p>
<table id="people" hidden><thead><tr><th scope="col">Person</th><th scope="col">Signs In With</th><th scope="col">Joined</th><th scope="col">Last Sign-In</th><th scope="col">Status</th></tr></thead><tbody></tbody></table>
<div class="row pages" id="pages" hidden><button id="before">Newer</button><span class="note" id="where"></span><button id="after">Older</button></div>
<p class="note" id="limit" hidden>This list ends after 1,000 accounts. Search finds the others.</p></section>
<section><details id="log"><summary>What Admins Did</summary><div class="wide" id="entries"></div></details></section>
<p class="note" id="foot">One person who uses both Google and a password has two accounts. New sign-ups and changes can take a few seconds to show in the list and the numbers.</p></div>
<div id="one" hidden></div>
</main><div id="said" role="status" hidden></div>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const one = Object.assign(document.createElement(tag), about); one.append(...inside.filter((it) => it !== null)); return one; };
const button = (text, press, look = "") => { const one = el("button", { type: "button", textContent: text, className: look }); one.addEventListener("click", () => press(one)); return one; };
const parsed = (text) => { try { return JSON.parse(text); } catch { return null; } };
const number = (value) => Number(value).toLocaleString("en-US", { maximumFractionDigits: 6 });
const day = (when) => (when ? new Date(when).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "Never");
const time = (when) => (when ? new Date(when).toLocaleString("en-US", { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short" }) : "Never");
const dayOnly = (text) => (text ? new Date(text + "T12:00:00").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "–");
let quiet;
function say(text) { $("said").textContent = text; $("said").hidden = false; clearTimeout(quiet); quiet = setTimeout(() => { $("said").hidden = true; }, 7000); }

async function ask(path, body) {
    const answer = await fetch("/admin/" + path, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : {}).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); } // by way of Google and back here
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok) throw new Error(found?.error ?? "That didn't work. Check your connection and try again.");
    return found;
}

// ---------------------------------------------------------------- the list

let page = 0, latest = 0;
const statusOf = (one) => el("span", { className: one.blocked ? "mark bad" : "mark", textContent: one.blocked ? "Blocked" : one.admin ? "Admin" : one.verified ? "Active" : "Email Not Confirmed" });

async function list() {
    const mine = ++latest, q = $("q").value.trim();
    $("state").hidden = false; $("state").textContent = "One moment…";
    try {
        const found = await ask("accounts?" + new URLSearchParams({ page, q }));
        if (mine !== latest) return;
        if (!q) $("total").textContent = number(found.total) + (found.total === 1 ? " Account" : " Accounts");
        $("people").tBodies[0].replaceChildren(...found.accounts.map((one) => {
            const cell = (name, text) => { const it = el("td", { className: "late", textContent: text }); it.dataset.name = name; return it; };
            return el("tr", {}, el("td", { className: "who" }, button(one.name || one.email || one.id, () => { location.hash = encodeURIComponent(one.id); }, "link"), one.name ? el("small", { textContent: one.email }) : null),
                cell("With", one.way), cell("Joined", day(one.joined)), cell("Last", day(one.last)), el("td", {}, statusOf(one)));
        }));
        $("people").hidden = !found.accounts.length;
        $("state").textContent = found.accounts.length ? (q ? number(found.total) + (found.total === 1 ? " account fits" : " accounts fit") : "") : q ? "No account fits this." : "Nobody has an account yet.";
        $("state").hidden = !$("state").textContent;
        $("pages").hidden = found.pages < 2;
        $("where").textContent = "Page " + (found.page + 1) + " of " + found.pages;
        $("before").disabled = !found.page; $("after").disabled = found.page + 1 >= found.pages;
        $("limit").hidden = found.total <= 1000;
    } catch (error) {
        if (mine !== latest) return;
        $("people").hidden = $("pages").hidden = true; $("state").textContent = error.message;
        if (!q) $("total").textContent = "Accounts";
    }
}
let counted = null; // how many are new and so on: two tabs show it, and Auth0 is asked once
const counts = () => (counted ??= ask("counts").catch(() => (counted = null)));
async function tell() {
    const found = await counts();
    $("some").textContent = found ? number(found.week) + " new since " + short(new Date(Date.now() - 7 * 864e5)) + ". " + number(found.month) + " signed in within 30 days. " + number(found.blocked) + " blocked." : "";
}
$("find").addEventListener("submit", (event) => { event.preventDefault(); page = 0; list(); });
$("q").addEventListener("search", () => { if (!$("q").value) { page = 0; list(); } });
$("before").addEventListener("click", () => { page -= 1; list(); });
$("after").addEventListener("click", () => { page += 1; list(); });

// ---------------------------------------------------------------- the log

const LISTS = { "portfolio": "Portfolios", "portfolio-in": "Portfolios (India)", "watchlist": "Watchlist", "watchlist-in": "Watchlist (India)", "watchlists": "Named Watchlists", "watchlists-in": "Named Watchlists (India)", "reasons": "Reasons" };
const DID = { "marketing post": "Changed a post", "marketing add": "Added a post", "marketing numbers": "Typed in a post's numbers", "marketing network": "Added a network", list: "Looked through the accounts", open: "Opened the account", block: "Blocked it", unblock: "Unblocked it", "sign-out": "Signed them out", delete: "Deleted it" };
const didOf = (entry) => (DID[entry.what] ?? "Changed: " + (LISTS[entry.what.slice(5)] ?? entry.what)) + (entry.done ? "" : " (didn't finish)");
function table(names, rows) { return el("table", {}, el("thead", {}, el("tr", {}, ...names.map((name) => el("th", { scope: "col", textContent: name })))), el("tbody", {}, ...rows.map((row) => el("tr", {}, ...row.map((it) => el("td", {}, it)))))); }
$("log").addEventListener("toggle", async () => {
    if (!$("log").open) return;
    try {
        const { log } = await ask("log");
        $("entries").replaceChildren(log.length ? table(["When", "Admin", "What", "Account"], log.map((it) => [time(it.at), it.admin, didOf(it), it.account || "–"])) : el("p", { className: "note", textContent: "Nothing yet." }),
            el("p", { className: "note", textContent: "The newest 100. An account is only a short code here, the same as on its own page, so that nothing about a deleted person stays. Entries go after about a year." }));
    } catch (error) { $("entries").textContent = error.message; }
});

// ---------------------------------------------------------------- one account

const FIRST_NAME = "My Portfolio";
const moneyIn = (name) => (value) => (value == null ? "–" : (name.endsWith("-in") ? "₹" : "$") + Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 }));

function facts(one) {
    const month = new Date().toISOString().slice(0, 7), had = one.downloads?.month === month ? one.downloads.had.length : 0;
    const rows = [["Email", one.email + (one.verified ? "" : " (not confirmed)")], ["Signs In With", one.both ? "Google and email, joined by the member" : one.way], ["Joined", time(one.joined)], ["Last Sign-In", time(one.last)], ["Sign-Ins", number(one.times)], ["Last IP Address", one.address || "–"],
        ["Emails About Stocks", one.emails?.on ? (one.emails.waiting ? "Waiting for them to confirm" : one.emails.kind === "all" ? "On" : "On, warnings only") : "Off"], ...(one.since ? [] : [["Excel Downloads This Month", number(had)]]), ["Code in the Log", one.code]];
    return el("section", {}, el("h2", { textContent: "Account" }), el("dl", {}, ...rows.flatMap(([name, value]) => [el("dt", { textContent: name }), el("dd", { textContent: value })])));
}

/** One of the lists, to read or to change. Changes stay on this page until they are saved. */
function listBox(one, name) {
    const kept = one.lists[name], money = moneyIn(name), box = el("section");
    let value = parsed(kept.text), changing = false;
    const again = () => draw();
    const removal = (items, item, what) => { const it = button("Remove", () => { items.splice(items.indexOf(item), 1); draw(); }); it.setAttribute("aria-label", "Remove " + what); return it; };
    const stocks = (items) => el("ul", { className: "stocks" }, ...items.map((ticker) => el("li", {}, String(ticker), changing ? removal(items, ticker, ticker) : null)));
    function field(item, key, type, needed) {
        const input = el("input", { type, value: item[key] ?? "", required: needed });
        if (type === "number") Object.assign(input, { min: 0, step: "any" });
        input.setAttribute("aria-label", { shares: "Shares", cost: "Price paid", date: "Bought on" }[key] + " of " + item.ticker);
        if (type === "date") input.max = new Date().toISOString().slice(0, 10);
        input.addEventListener("change", () => { item[key] = input.value === "" ? null : type === "number" ? Number(input.value) : input.value; });
        return input;
    }
    function lots(items, sold) {
        const head = sold ? ["Stock", "Shares", "Paid per Share", "Bought", "Sold For", "Sold"] : ["Stock", "Shares", "Paid per Share", "Bought"], row = (item) => {
            const edits = changing && !sold, right = (it) => el("td", { className: "right" }, it);
            return el("tr", {}, el("td", {}, item.name ? item.ticker + " (" + item.name + ")" : String(item.ticker)), right(edits ? field(item, "shares", "number", true) : number(item.shares)), right(edits ? field(item, "cost", "number") : money(item.cost)), el("td", {}, edits ? field(item, "date", "date") : dayOnly(item.date)),
                ...(sold ? [right(money(item.soldFor)), el("td", {}, dayOnly(item.soldOn))] : []), changing ? el("td", {}, removal(sold ? value.sales : value.lots, item, item.ticker)) : null);
        };
        return el("div", { className: "wide" }, el("table", {}, el("thead", {}, el("tr", {}, ...head.map((text) => el("th", { scope: "col", textContent: text, className: /Shares?$|For/.test(text) ? "right" : "" })), changing ? el("th") : null)), el("tbody", {}, ...items.map(row))));
    }
    function content() {
        if (Array.isArray(value)) return [value.length ? stocks(value) : el("p", { className: "note", textContent: "Empty." })];
        if (Array.isArray(value?.lists)) return value.lists.flatMap((it) => [el("h3", { textContent: it.name }), stocks(it.stocks ?? [])]);
        if (!Array.isArray(value?.lots)) return [el("p", { className: "note", textContent: "Saved in a form this page can't show." })];
        return (value.names ?? [FIRST_NAME]).flatMap((book, at) => {
            const mine = (items) => (items ?? []).filter((item) => (item.in ?? 0) === at), sales = mine(value.sales), own = mine(value.lots);
            return [el("h3", { textContent: book }), own.length ? lots(own) : el("p", { className: "note", textContent: "No holdings." }), ...(sales.length ? [el("p", { className: "note", textContent: "Past sales" }), lots(sales, true)] : [])];
        });
    }
    async function save(text, done) {
        try { await ask("account", { id: one.id, do: "save", name, rev: kept.rev, text }); say(done); await open(one.id); } catch (error) { say(error.message); }
    }
    function draw() {
        const canChange = Array.isArray(value) || Array.isArray(value?.lots) || Array.isArray(value?.lists);
        const form = el("form", {}, el("h2", { textContent: LISTS[name] ?? name }), ...content(), el("div", { className: "row pages" }, ...(changing ? [el("div", { className: "row" }, el("button", { className: "main", textContent: "Save Changes" }), button("Cancel", () => { value = parsed(kept.text); changing = false; again(); })),
            button("Remove Everything Here", () => { if (confirm("Remove everything under " + LISTS[name] + "? This can't be undone.")) save(null, "Removed."); }, "bad")] : canChange ? [button("Change", () => { changing = true; again(); })] : [])));
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            if ((value.lots ?? []).some((lot) => !(lot.shares > 0) || (lot.cost !== null && lot.cost !== undefined && !(lot.cost > 0)))) return say("Shares and prices have to be above zero. Leave a price empty if it isn't known.");
            save(JSON.stringify(value), "Saved. Their browsers show it the next time they open a page.");
        });
        box.replaceChildren(form);
    }
    draw();
    return box;
}

function actions(one) {
    const box = el("section", {}, el("h2", { textContent: "Control" }));
    const act = async (press, what, done, more = {}) => {
        press.disabled = true;
        try { await ask("account", { id: one.id, do: what, ...more }); say(done); return true; } catch (error) { say(error.message); return false; } finally { press.disabled = false; }
    };
    const row = (title, text, ...press) => el("div", { className: "do" }, el("div", {}, el("b", { textContent: title }), el("p", { className: "note", textContent: text })), ...press);
    box.append(row("Sign Out Everywhere", "Every device has to sign in again, from the next page it opens. Nothing is deleted.", button("Sign Out", async (it) => { if (await act(it, "sign-out", "Signed out everywhere.")) open(one.id); })));
    if (one.admin) { box.append(el("p", { className: "note", textContent: "This is an admin's account, so it can't be blocked or deleted here." })); return box; }
    box.append(one.blocked ? row("Unblock", "They can sign in again and find their lists as they were.", button("Unblock", async (it) => { if (await act(it, "unblock", "Unblocked.")) open(one.id); }))
        : row("Block", "They can't sign in any more, and are signed out from the next page they open. Their lists stay. You can undo this.", button("Block", async (it) => { if (await act(it, "block", "Blocked.")) open(one.id); }, "bad")));
    const typed = el("input", { type: "text", autocomplete: "off", placeholder: one.email || one.id }), sure = el("button", { className: "bad", textContent: "Delete for Good", disabled: true });
    typed.setAttribute("aria-label", "Type " + (one.email || one.id) + " to delete this account");
    typed.addEventListener("input", () => { sure.disabled = typed.value.trim().toLowerCase() !== (one.email || one.id).toLowerCase(); });
    const form = el("form", { hidden: true }, typed, sure);
    form.addEventListener("submit", async (event) => { event.preventDefault(); if (await act(sure, "delete", "The account is deleted.", { sure: typed.value })) { gone.add(one.id); counted = null; location.hash = "accounts"; } });
    box.append(row("Delete", "Removes the account and all its lists. This can't be undone. They could still make a new account, so block somebody who should stay out.", button("Delete…", (it) => { form.hidden = false; it.hidden = true; typed.focus(); }, "bad"), form));
    return box;
}

const gone = new Set();
let opened = 0;
async function open(id) {
    const mine = ++opened, back = button("All Accounts", () => { location.hash = "accounts"; });
    if ($("one").dataset.id !== id) $("one").replaceChildren(el("p", { className: "note", textContent: "One moment…" }));
    $("one").dataset.id = id;
    try {
        const one = await ask("account?" + new URLSearchParams({ id }));
        if (mine !== opened) return;
        const names = Object.keys(LISTS).filter((name) => { const it = parsed(one.lists?.[name]?.text ?? "null"); return it && (Array.isArray(it) ? it.length : (it.lots?.length || it.sales?.length || it.lists?.length || !(it.lots || it.lists))); });
        const lists = one.since ? [el("section", {}, el("h2", { textContent: "Portfolios and Watchlists" }), el("p", { className: "note", textContent: "These open on " + dayOnly(one.since) + ", because the Privacy page promises members to say so before it starts." }))]
            : names.length ? names.map((name) => listBox(one, name)) : [el("section", {}, el("h2", { textContent: "Portfolios and Watchlists" }), el("p", { className: "note", textContent: "Nothing saved." }))];
        const log = el("section", {}, el("h2", { textContent: "What Admins Did Here" }), el("div", { className: "wide" }, table(["When", "Admin", "What"], one.log.map((it) => [time(it.at), it.admin, didOf(it)]))));
        $("one").replaceChildren(el("div", { className: "row", id: "back" }, back), el("h1", {}, one.name || one.email || one.id, " ", statusOf(one)), facts(one), ...lists, actions(one), log);
    } catch (error) {
        if (mine === opened) $("one").replaceChildren(back, el("p", { textContent: error.message }));
    }
}

// ---------------------------------------------------------------- pieces that the other tabs share

const plain = (name, about, ...inside) => { const one = document.createElementNS("http://www.w3.org/2000/svg", name); for (const [key, value] of Object.entries(about)) one.setAttribute(key, value); one.append(...inside); return one; };
const block = (title, note, ...inside) => el("section", {}, el("div", { className: "head" }, el("h2", { textContent: title }), typeof note === "string" ? el("span", { className: "note", textContent: note }) : note ?? null), ...inside);
const press = (text, to, look = "press") => el("a", { href: to, textContent: text, className: look });
const small = (textContent, className = "note") => el("p", { className, textContent });
const dateOf = (day) => new Date(Date.UTC(day.slice(0, 4), day.slice(4, 6) - 1, day.slice(6, 8))); // "20270104"
const short = (date) => date.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const dayOf = (when) => new Date(when).toLocaleDateString("en-CA", { timeZone: "America/Chicago" }).replaceAll("-", "");
const central = (when) => new Date(when).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/Chicago" });
const many = (count, one, more) => number(count) + " " + (count === 1 ? one : more);
let drawn = 0; // a tab that answers after another was opened must not cover it
async function tab(draw) {
    const mine = ++drawn, box = $("tab");
    if (!box.childElementCount) box.replaceChildren(small("One moment…", "sub gap"));
    try { const inside = await draw(); if (mine === drawn) box.replaceChildren(...inside); } catch (error) { if (mine === drawn) box.replaceChildren(small(error.message, "sub gap")); }
}

// ---------------------------------------------------------------- Overview

const said = (text) => text.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
const PLACES = { "": "Home", "options": "Unusual Options", "portfolio": "Portfolio" };
/** What a page is called, from its address as visitors.js counts it: at./stock/AAPL, at./in/markets. */
function placeOf(what) {
    const path = what.slice(4), india = path === "in" || path.startsWith("in/"), [first, second] = (india ? path.slice(3) : path).split("/"), name = PLACES[first] ?? said(first);
    return (first === "stock" && second ? second.toUpperCase() : second ? said(second) + ", " + name : name) + (india ? " (India)" : "");
}
const rank = (rows) => el("div", { className: "rank" }, ...rows.flatMap(([name, count]) => [el("span", { textContent: name }), plain("svg", { viewBox: "0 0 90 8", preserveAspectRatio: "none", "aria-hidden": "true" }, plain("rect", { width: Math.max(90 * count / rows[0][1], 1), height: 8, rx: 2 })), el("b", { textContent: number(count) })]));
function chart(days, name) {
    const phone = innerWidth < 701, width = phone ? 326 : 1058, height = phone ? 170 : 210, right = phone ? 34 : 42, base = height - 24, most = Math.max(...days.map(([, count]) => count), 2);
    const ten = 10 ** Math.floor(Math.log10(most)), step = [ten / 2, ten, 2 * ten, 2.5 * ten, 5 * ten].find((one) => Number.isInteger(one) && one * 2 >= most), y = (count) => base - (base - 10) * count / (2 * step), each = (width - right) / days.length;
    const out = plain("svg", { class: "chart", viewBox: "0 0 " + width + " " + height, role: "img", "aria-label": name + " per day" });
    for (const line of [0, step, 2 * step]) out.append(plain("line", { x1: 0, x2: width - right, y1: y(line), y2: y(line), class: line ? "line" : "base" }), plain("text", { x: width, y: y(line) + 4, "text-anchor": "end" }, number(line)));
    days.forEach(([day, count], n) => {
        const wide = Math.min(each - 3, 40), x = n * each + (each - wide) / 2, high = base - y(count), r = Math.min(3, high);
        if (count) out.append(plain("path", { class: n >= days.length - 7 ? "new" : "old", d: "M" + x + " " + base + "v" + (r - high) + "q0 " + -r + " " + r + " " + -r + "h" + (wide - 2 * r) + "q" + r + " 0 " + r + " " + r + "v" + (high - r) + "z" }, plain("title", {}, short(dateOf(day)) + ": " + number(count))));
        if ((days.length - 1 - n) % 7 === 0) out.append(plain("text", { x: Math.min(Math.max(x + wide / 2, 20), width - right - 14), y: height - 4, "text-anchor": "middle" }, short(dateOf(day))));
    });
    return out;
}

/** What each service costs a month, what that includes, and how much of it is used where we can measure it. */
const COSTS = [
    ["Website", "$5.00", "10 million requests a month", () => null],
    ["File Storage", "$0.00", "10 GB", (it) => it.storage === null ? null : [it.storage / 1e9, 10, (it.storage / 1e9).toFixed(1) + " of 10 GB"]],
    ["Emails", "$0.00", "3,000 a month", (it) => it.emails === null ? null : [it.emails, 3000, number(it.emails) + " of 3,000 a month"]],
    ["Sign-In", "$0.00", "25,000 people a month", (it, month) => month === undefined ? null : [month, 25000, number(month) + " of 25,000 people a month"]],
];
function costs(it, month) {
    const near = COSTS.filter(([, , , used]) => { const found = used(it, month); return found && found[0] > .8 * found[1]; }).map(([name]) => name);
    const bar = (part) => plain("svg", { class: "meter", viewBox: "0 0 320 8", preserveAspectRatio: "none", "aria-hidden": "true" }, plain("rect", { class: "all", width: 320, height: 8, rx: 4 }), ...(part ? [plain("rect", { class: "used", width: Math.min(Math.max(320 * part, 3), 320), height: 8, rx: part > .025 ? 4 : 1 })] : []));
    return block("What It Costs", "A month", el("p", {}, el("b", { textContent: "$5.00 in all. " }), near.length ? "Close to its limit: " + near.join(", ") + "." : "Nothing measured here is close to its limit."),
        el("table", { className: "gap" }, el("thead", {}, el("tr", {}, ...["Service", "Cost", "Used So Far"].map((textContent, n) => el("th", { scope: "col", textContent, className: n === 1 ? "right" : "" })))), el("tbody", {}, ...COSTS.map(([name, cost, included, used]) => { const found = used(it, month); return el("tr", {}, el("td", { textContent: name }), el("td", { className: "right", textContent: cost }), el("td", {}, found ? found[2] : included + " included, use not measured here", found ? bar(found[0] / found[1]) : null)); }))),
        small("Prices as of December 31, 2026, without the web address and the tools we build with.", "note gap"));
}

const START = "20261229"; // the first day of the count in visitors.js
let measure = 0;
async function overview() {
    const [it, about] = await Promise.all([ask("overview"), counts()]), today = dayOf(it.now), last = dateOf(today).getTime() - 864e5, all = it.days ?? {};
    const at = (n) => new Date(last - n * 864e5).toISOString().slice(0, 10).replaceAll("-", ""), sum = (count, from, to) => { let out = 0; for (let n = from; n < to; n += 1) out += count(at(n)); return out; };
    const visitors = (day) => (all[day]?.new ?? 0) + (all[day]?.back ?? 0);
    const MEASURES = [["Visits", visitors, "One visit is one person on one day, however often they come that day. A phone and a computer count as two people. Visits from Europe aren't counted."],
        ["New Accounts", about && ((day) => about.days?.[day] ?? 0), "Accounts opened on each day, without those deleted since."],
        ["Came Back", (day) => all[day]?.back ?? 0, "Visits by people who had been here on an earlier day, with or without an account."]];

    const needs = [], good = [];
    const need = (title, note, go) => needs.push(el("div", { className: "need" }, el("div", { className: "sign warn" }, el("b", { textContent: title }), note ? el("span", { className: "note", textContent: note }) : null), go ?? null));
    const missing = it.build.missing ?? [];
    if (it.build.late) need("The site wasn't updated on time", "Its pages are from " + central(it.build.at) + " Central.", press("See Jobs", "https://github.com/AyaanSM/Automated-Investment-Screener/actions/workflows/cloudflare.yml"));
    else if (it.build.at) good.push("Pages updated " + central(it.build.at));
    if (missing.length) need(many(missing.length, "stock page is missing", "stock pages are missing"), "Left out by the last update, so visitors don't find " + missing.slice(0, 12).join(", ") + (missing.length > 12 ? " and more" : "") + ". The next update, on a weekday evening, tries again. If they stay missing, tell Claude.");
    const old = Object.entries(it.prices).filter(([, when]) => when && it.now - Date.parse(when) > 5 * 864e5).map(([code]) => (code === "in" ? "India" : "the US"));
    if (old.length) need("Prices are old in " + old.join(" and "), "The newest are more than five days old."); else if (it.prices.us) good.push("Prices updated " + central(it.prices.us));
    const kept = it.records, open = () => press("Open Records", "#records");
    if (!kept) need("The copies of our records can't be read", "That doesn't mean that anything is lost.", open());
    else if (kept.late) need("Our records weren't copied since " + central(kept.at), "", open());
    else if (kept.missing.length) need(many(kept.missing.length, "record misses a day", "records miss a day"), kept.missing.join(", "), open());
    else if (kept.problems) need("Some record files couldn't be copied", "", open()); else good.push("Records saved in the last 4 days");
    if (about) good.push("Sign-in works"); else need("Accounts can't be read right now", "The sign-in service didn't answer. Open this page again in a minute.");
    if (it.due.length) need(many(it.due.length, "post is due", "posts are due"), it.due.join(", "), press("Open Plan", "#marketing"));
    if (it.waiting) need(many(it.waiting, "post waits for your yes", "posts wait for your yes"), "", press("Open Plan", "#marketing"));
    needs.map((one) => one.querySelector(".press")).find(Boolean)?.classList.add("main");

    const whole = at(13) >= START, now = sum(visitors, 0, 7), past = sum(visitors, 7, 14);
    const trend = !now ? "No Visits in the Last 7 Days" : !whole || past < 20 ? "Too Early for a Trend" : now > past * 1.05 ? "More Visits Than the Week Before" : now < past * .95 ? "Fewer Visits Than the Week Before" : "About as Many Visits as the Week Before";
    const growth = el("div"), draw = () => {
        const [name, count, note] = MEASURES[measure];
        const top = el("div", { className: "big" }, ...MEASURES.map(([title, of], n) => {
            const before = of && (title === "New Accounts" || whole) ? sum(of, 7, 14) : 0, change = before >= 10 ? Math.round((sum(of, 0, 7) / before - 1) * 100) : null;
            const one = button("", () => { measure = n; draw(); });
            one.append(el("b", { textContent: of ? number(sum(of, 0, 7)) : "–" }), el("span", { textContent: title }), el("span", { className: change > 0 ? "up" : "", textContent: change === null ? (before ? number(before) + " in the 7 days before" : "No comparison yet") : change ? (change > 0 ? "Up " : "Down ") + Math.abs(change) + "%" : "No change" }));
            one.setAttribute("aria-pressed", n === measure);
            return one;
        }));
        growth.replaceChildren(top, ...(count ? [chart(Array.from({ length: 30 }, (_, n) => at(29 - n)).filter((day) => measure === 1 || day >= START).map((day) => [day, count(day)]), name), small(note + " Today isn't in it.", "note gap")] : [small("The sign-in service didn't answer. Open this page again in a minute.", "note gap")]));
    };
    draw();

    const read = new Map();
    for (let n = 0; n < 7; n += 1) for (const [what, count] of Object.entries(all[at(n)] ?? {})) if (what.startsWith("read.")) read.set(what, (read.get(what) ?? 0) + count);
    const stories = [...read].sort((one, other) => other[1] - one[1]).slice(0, 5).map(([what, count]) => [said(what.split(".").slice(2).join(".").replace(/^\d{4}-\d\d-\d\d-/, "")) + (what.startsWith("read.in.") ? " (India)" : ""), count]);
    const pages = (it.opened ?? []).slice(0, 5).map(([what, count]) => [placeOf(what), count]);
    return [el("h1", { textContent: trend }), small(new Date(it.now).toLocaleString("en-US", { weekday: "long", month: "long", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/Chicago" }) + " Central", "sub"),
        el("section", {}, el("h2", { textContent: needs.length ? "What Needs You" : "Nothing Needs You" }), ...needs, el("div", { className: "fine" }, ...good.map((textContent) => el("span", { className: "sign", textContent })))),
        block("Is BullArrow Growing?", short(new Date(last - 6 * 864e5)) + " to " + short(new Date(last)) + ", against the 7 days before", growth),
        el("div", { className: "two" }, block("Pages Opened Most", "Last 7 days", pages.length ? rank(pages) : small(it.since.replaceAll("-", "") > today ? "The count starts on " + dayOnly(it.since) + ", the day the Privacy page gives." : "Nothing counted yet.")), block("Stories Opened Most", "Last 7 days", stories.length ? rank(stories) : small("Nothing counted yet."))),
        costs(it, about?.month)];
}

// ---------------------------------------------------------------- Marketing

const STATES = { waiting: ["Waiting for You", "warn"], approved: ["Approved", "good"], posted: ["Posted", "good"], hold: ["On Hold", ""], draft: ["Draft", ""], no: ["Not Used", ""] };
const stateOf = (post) => el("span", { className: "mark " + STATES[post.state][1], textContent: STATES[post.state][0] });
const fileAt = (post, n, more = "") => "/admin/file?" + new URLSearchParams({ slug: post.slug, n }) + more;
const cover = (post) => (post.cover ? el("img", { className: "cover", src: fileAt(post, "cover"), alt: "", loading: "lazy" }) : el("span", { className: "cover" }));
const whenOf = (when) => { const at = new Date(when + ":00Z"); return [at.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" }), at.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "UTC" })]; };
const namesOf = (found, ids) => { const names = ids.map((id) => found.networks.find((one) => one.id === id)?.name ?? id); return names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names.at(-1) : names[0] ?? "No network chosen"; };
function pills(now) {
    const box = el("nav", { className: "pills", ariaLabel: "Marketing" }, ...[["Plan", "#marketing"], ["Library", "#marketing/library"], ["Results", "#marketing/results"]].map(([name, to]) => press(name, to, "")));
    for (const one of box.children) if (one.textContent === now) one.setAttribute("aria-current", "page");
    return box;
}
const planned = (found, post, name, date, look = "press") => el("div", { className: "plan" }, el("div", { className: "when" }, date ? el("b", { textContent: date[0] }) : null, date?.[1] || !date ? el("span", { className: "note", textContent: date ? " " + date[1] : "No date" }) : null), cover(post),
    el("div", { className: "text" }, el("h3", {}, press(post.title, "#marketing/post/" + post.slug, "whole")), small(post.about + ", for " + namesOf(found, post.networks)), post.state === "approved" ? stateOf(post) : null), press(name, name === "Results" ? "#marketing/results" : "#marketing/post/" + post.slug, look));
const inOrder = (one, other) => ((one.when ?? "9") + one.title < (other.when ?? "9") + other.title ? -1 : 1), waits = (post) => post.state === "waiting";

async function plan() {
    const found = await ask("posts"), next = found.posts.filter((post) => post.state === "approved" || post.state === "waiting").sort(inOrder);
    const waiting = next.filter(waits), done = found.posts.filter((post) => post.state === "posted").sort((one, other) => (one.posted < other.posted ? 1 : -1));
    return [el("h1", { textContent: waiting.length ? many(waiting.length, "Post Waits for Your Yes", "Posts Wait for Your Yes") : next.length ? many(next.length, "Post Is Ready", "Posts Are Ready") : "Nothing Is Planned" }), pills("Plan"),
        block("Next", press("Add a Post", "#marketing/add"), ...next.map((post) => planned(found, post, "Open", post.when && whenOf(post.when), post === waiting[0] ? "press main" : "press")),
            next.length ? null : small("Posts that are ready show up here."), small("Nothing is posted by itself. Open a post, download it, copy its text and post it, then mark it as posted. Times are Central.", "note gap")),
        ...(done.length ? [block("Posted", null, ...done.map((post) => planned(found, post, "Results", [dayOnly(post.posted), ""])))] : [])];
}

async function copy(text) { try { await navigator.clipboard.writeText(text); say("Copied."); } catch { say("Your browser didn't allow copying. Select the text instead."); } }
const linkOf = (id, slug) => "bullarrow.com/go/" + id + (id === "instagram" ? "" : "/" + slug);

async function library() {
    const found = await ask("posts"), order = Object.keys(STATES), shown = [...found.posts].sort((one, other) => order.indexOf(one.state) - order.indexOf(other.state) || (one.title < other.title ? -1 : 1));
    const item = (post) => el("div", { className: "item" }, cover(post), el("h3", {}, press(post.title, "#marketing/post/" + post.slug, "whole")), small(post.about), stateOf(post),
        post.hold ? small(post.hold, "note gap") : el("div", { className: "row" }, press("Open", "#marketing/post/" + post.slug), button("Copy Text", () => copy(post.text))));
    const shelf = (all) => el("div", { className: "shelf" }, ...all.map(item)), held = shown.filter((post) => post.hold || post.state === "no"), used = shown.filter((post) => !held.includes(post));
    return [el("h1", { textContent: many(shown.length, "Film or Picture Post", "Films and Picture Posts") }), pills("Library"), block("All Posts", press("Add a Post", "#marketing/add", "press main"), used.length ? shelf(used) : small("Nothing here yet.")),
        ...(held.length ? [el("section", {}, el("details", {}, el("summary", { textContent: "Set Aside (" + held.length + ")" }), shelf(held)))] : [])];
}

const labeled = (name, it) => el("label", {}, el("span", { textContent: name }), it);
function fields(found, post) {
    const title = el("input", { value: post.title ?? "", required: true, maxLength: 120 }), text = el("textarea", { value: post.text ?? "", maxLength: 5000 }), when = el("input", { type: "datetime-local", value: post.when ?? "" });
    const boxes = found.networks.map((one) => el("input", { type: "checkbox", value: one.id, checked: (post.networks ?? []).includes(one.id) }));
    return { shown: [labeled("Title", title), labeled("Text", text), labeled("Date and Time, Central", when), el("div", {}, el("b", { textContent: "Goes To" }), el("div", { className: "checks" }, ...boxes.map((box, n) => el("label", {}, box, found.networks[n].name))))],
        value: () => ({ title: title.value, text: text.value, when: when.value || null, networks: boxes.filter((box) => box.checked).map((box) => box.value) }) };
}

const formatOf = (post, file, n) => (/phone/.test(file.name) ? "for Phones" : /wide/.test(file.name) ? "Wide" : post.files.length > 1 ? String(n + 1) : "");
/** One file of a post over the whole window, with the others a press away. */
function large(post, start) {
    const seen = [...post.files.keys()].filter((n) => isSeen(post.files[n]));
    let at = seen.indexOf(start);
    const box = el("dialog", { className: "large" }), show = () => {
        const file = post.files[seen[at]], src = fileAt(post, seen[at]), name = post.title + (seen.length > 1 ? ", " + (at + 1) + " of " + seen.length : ""), go = (by) => () => { at += by; show(); }, before = button("Previous", go(-1)), next = button("Next", go(1));
        before.disabled = !at; next.disabled = at + 1 === seen.length;
        box.replaceChildren(el("div", { className: "row" }, el("b", { textContent: name }), ...(seen.length > 1 ? [before, next] : []), button("Close", () => box.close())),
            file.type.startsWith("video/") ? el("video", { src, controls: true, autoplay: true, playsInline: true }) : el("img", { src, alt: name }));
    };
    box.setAttribute("aria-label", post.title);
    box.addEventListener("keydown", (event) => { const by = { ArrowLeft: -1, ArrowRight: 1 }[event.key]; if (by && event.target.tagName !== "VIDEO" && seen[at + by] !== undefined) { at += by; show(); } });
    box.addEventListener("click", (event) => { if (event.target === box) box.close(); }); // beside the picture
    box.addEventListener("close", () => { box.replaceChildren(); box.remove(); }); // a film stops
    addEventListener("hashchange", () => box.close(), { once: true });
    show(); document.body.append(box); box.showModal();
}

const isSeen = (file) => /^(image|video)\//.test(file.type);
function filesOf(post) {
    const media = post.files.map((file, n) => {
        const src = fileAt(post, n), open = () => large(post, n);
        if (!isSeen(file)) return el("p", {}, press(file.name, src, ""));
        if (file.type.startsWith("image/")) { const one = button("", open, "look-at"); one.setAttribute("aria-label", "Open picture " + (n + 1) + " large"); one.append(el("img", { src, alt: "Picture " + (n + 1), loading: "lazy" })); return one; }
        return el("video", { src, controls: true, preload: "metadata", playsInline: true, ...(post.cover && { poster: fileAt(post, "cover") }) });
    });
    const saves = post.hold ? [] : post.files.map((file, n) => press(("Download " + formatOf(post, file, n)).trim(), fileAt(post, n, "&save")));
    return el("div", {}, ...media, small(post.about), el("div", { className: "row gap" }, post.files.some(isSeen) ? button("Open Large", () => large(post, post.files.findIndex(isSeen))) : null, ...saves));
}

async function onePost(slug, changing = false) {
    const found = await ask("posts"), post = found.posts.find((one) => one.slug === slug);
    if (!post) return [el("h1", { textContent: "This Post Isn't Here" }), pills("Plan")];
    // The next one that waits, in the order of the plan, so that all can be checked in a row
    const waiting = found.posts.filter((one) => waits(one) && one.slug !== slug).sort(inOrder), following = waiting.find((one) => inOrder(post, one) < 0) ?? waiting[0];
    const again = (edit) => tab(() => onePost(slug, edit));
    const act = async (it, what, done, more = {}) => { it.disabled = true; try { await ask("post", { slug, do: what, ...more }); say(done); if (what === "remove") location.hash = "marketing/library"; else await again(); } catch (error) { say(error.message); it.disabled = false; } };
    let right;
    if (changing) {
        const form = fields(found, post), save = el("button", { className: "main", textContent: "Save" });
        right = el("form", { className: "form" }, ...form.shown, el("div", { className: "row" }, save, button("Cancel", () => again())));
        right.addEventListener("submit", (event) => { event.preventDefault(); act(save, "change", "Saved.", form.value()); });
    } else {
        const part = (name, ...inside) => [el("h3", { textContent: name }), ...inside], main = { waiting: ["Approve", "approve", "Approved."], approved: ["Mark as Posted", "posted", "Marked as posted."] }[post.state];
        const back = { approved: "Not Approved After All", no: "Use It After All", posted: "Not Posted After All" }[post.state];
        right = el("div", {}, ...part("Text", post.text ? el("p", { className: "said", textContent: post.text }) : small("No text yet.")), ...(post.text ? [el("div", { className: "row gap" }, button("Copy Text", () => copy(post.text)))] : []), 
            el("div", { className: "row gap" }, main ? button(main[0], (it) => act(it, main[1], main[2]), "main") : null, button("Change", () => again(true)), post.state === "waiting" ? button("Not This One", (it) => act(it, "no", "Set aside. It stays in the library.")) : null, back ? button(back, (it) => act(it, "wait", "It waits for your yes again.")) : null,
                post.own ? button("Delete", (it) => { if (confirm("Delete this post and its files? This can't be undone.")) act(it, "remove", "Deleted."); }, "bad") : null),
            ...part("Goes To", el("p", { textContent: namesOf(found, post.networks) })),
            ...post.networks.flatMap((id) => part("Link for " + namesOf(found, [id]), el("div", { className: "row" }, el("span", { textContent: linkOf(id, slug) }), button("Copy Link", () => copy("https://" + linkOf(id, slug)))), small(id === "instagram" ? "For the profile there, since links in a post's text can't be pressed. It opens a page with every post's picture." : "Goes into the post. It counts who came through it, as a total only."))),
            ...(post.checked ? part("Figures Checked", el("p", { textContent: post.checked })) : []), ...(post.hold ? part("Why It's on Hold", el("p", { textContent: post.hold })) : []));
    }
    return [el("h1", { textContent: post.title }), pills("Plan"), block(post.state === "posted" ? "Posted " + dayOnly(post.posted) : post.when ? whenOf(post.when).join(", ") + " Central" : "No Date Yet", el("div", { className: "row" }, stateOf(post), following ? press("Next Waiting Post", "#marketing/post/" + following.slug) : null), el("div", { className: "look" }, filesOf(post), right))];
}

async function send(file, name) {
    const answer = await fetch("/admin/file?" + new URLSearchParams({ name }), { method: "PUT", body: file }).catch(() => null), found = await answer?.json().catch(() => null);
    if (!answer?.ok) throw new Error(found?.error ?? "The file couldn't be sent. Check your connection and try again.");
    return found.key;
}
/** A picture out of a film, for the lists. null if this browser can't play it. */
const still = (file) => new Promise((done) => {
    const film = el("video", { muted: true, playsInline: true, preload: "auto" }), end = (it) => { clearTimeout(stop); URL.revokeObjectURL(film.src); done(it); }, stop = setTimeout(() => end(null), 10000);
    film.addEventListener("error", () => end(null));
    film.addEventListener("loadeddata", () => { film.currentTime = Math.min(2, film.duration / 2 || 0); }, { once: true });
    film.addEventListener("seeked", () => { const high = Math.round(480 * film.videoHeight / film.videoWidth), it = el("canvas", { width: 480, height: high }); it.getContext("2d").drawImage(film, 0, 0, 480, high); it.toBlob(end, "image/jpeg", .85); }, { once: true });
    film.src = URL.createObjectURL(file); film.load();
});
async function add() {
    const found = await ask("posts"), form = fields(found, { networks: ["instagram", "x"] }), files = el("input", { type: "file", id: "files", multiple: true, required: true, accept: ".mp4,.mov,.jpg,.jpeg,.png,.webp,.gif,.pdf,.txt" }), save = el("button", { className: "main", textContent: "Add" }), state = small("");
    const it = el("form", { className: "form" }, labeled("Film or Pictures", files), ...form.shown, el("div", { className: "row" }, save, press("Cancel", "#marketing"), state));
    it.addEventListener("submit", async (event) => {
        event.preventDefault();
        const chosen = [...files.files], film = chosen.find((file) => file.type.startsWith("video/")), where = location.hash;
        if (chosen.length > 10 || chosen.some((file) => file.size > 90 * 1024 * 1024)) return say("Up to 10 files with 90 MB each.");
        save.disabled = true;
        try {
            const keys = [];
            for (const [n, file] of chosen.entries()) { state.textContent = "Sending file " + (n + 1) + " of " + chosen.length + "…"; keys.push(await send(file, file.name)); }
            const picture = film && !chosen.some((file) => file.type.startsWith("image/")) ? await still(film) : null;
            const { slug } = await ask("add", { ...form.value(), files: keys, ...(picture && { cover: await send(picture, "cover.jpg") }) });
            say("Added."); if (location.hash === where) location.hash = "marketing/post/" + slug;
        } catch (error) { say(error.message); state.textContent = ""; save.disabled = false; }
    });
    return [el("h1", { textContent: "Add a Post" }), pills("Plan"), el("section", {}, it)];
}

const NUMBERS = [["Views", "views"], ["Likes", "likes"], ["Comments", "comments"], ["Shares", "shares"]];
async function results(typing = "", chosen = "") {
    const found = await ask("posts"), again = (what, slug) => tab(() => results(what, slug)), posted = found.posts.filter((post) => post.state === "posted");
    const of = (post, id) => { const [came = 0, joined = 0] = found.came[id + "." + post.slug] ?? []; return { came, joined, ...found.numbers[post.slug]?.[id] }; };
    const all = (post, key) => post.networks.reduce((total, id) => total + (of(post, id)[key] ?? 0), 0), total = (key) => posted.reduce((sum, post) => sum + all(post, key), 0), known = (value) => (value == null ? "–" : number(value));
    const shown = [...posted].sort((one, other) => all(other, "came") - all(one, "came") || all(other, "views") - all(one, "views")), last = Math.max(0, ...posted.flatMap((post) => post.networks.map((id) => of(post, id).at ?? 0)));
    const out = [el("h1", { textContent: !posted.length ? "Results Start With the First Post" : all(shown[0], "came") ? shown[0].title + " Brought the Most People" : "Nobody Came Through a Post Yet" }), pills("Results")];
    if (typing === "numbers" && posted.length) {
        const post = el("select", {}, ...posted.map((one) => el("option", { value: one.slug, textContent: one.title, selected: one.slug === chosen }))), network = el("select"), inputs = NUMBERS.map(([, name]) => el("input", { type: "number", min: 0, step: 1, inputMode: "numeric", name }));
        const mine = () => posted.find((one) => one.slug === post.value), fill = () => { const now = network.value ? of(mine(), network.value) : {}; for (const it of inputs) it.value = now[it.name] ?? ""; };
        const choose = () => { network.replaceChildren(...found.networks.filter((it) => mine().networks.includes(it.id)).map((it) => el("option", { value: it.id, textContent: it.name }))); fill(); };
        post.addEventListener("change", choose); network.addEventListener("change", fill); choose();
        const form = el("form", { className: "form" }, labeled("Post", post), labeled("Network", network), el("div", { className: "four" }, ...inputs.map((it, n) => labeled(NUMBERS[n][0], it))), small("Leave a number empty if the network doesn't show it."), el("div", { className: "row" }, el("button", { className: "main", textContent: "Save" }), button("Done", () => again())));
        form.addEventListener("submit", async (event) => { event.preventDefault(); try { await ask("numbers", { slug: post.value, network: network.value, ...Object.fromEntries(inputs.map((it) => [it.name, it.value === "" ? null : Number(it.value)])) }); say("Saved."); Object.assign(found, await ask("posts")); } catch (error) { say(error.message); } });
        return [...out, block("Type In Numbers", "As the network shows them now", form)];
    }
    if (typing === "network") {
        const name = el("input", { required: true, maxLength: 30, placeholder: "Such as YouTube" }), form = el("form", { className: "form" }, labeled("Name of the Network", name), el("div", { className: "row" }, el("button", { className: "main", textContent: "Add" }), button("Cancel", () => again())));
        form.addEventListener("submit", async (event) => { event.preventDefault(); try { await ask("network", { name: name.value }); say("Added. You can choose it for every post now."); again(); } catch (error) { say(error.message); } });
        return [...out, block("Add a Network", null, form)];
    }
    const presses = el("div", { className: "row" }, button("Add a Network", () => again("network")), posted.length ? button("Type In Numbers", () => again("numbers"), "main") : null);
    if (!posted.length) return [...out, block("Results by Post", presses, small("Once a post is marked as posted, its views, likes, comments and shares stand here, with how many people it brought."))];
    const head = (post) => el("div", { className: "post" }, cover(post), el("span", {}, el("b", { textContent: post.title }), el("small", { textContent: dayOnly(post.posted) }))), right = (value, strong = "") => el("td", { className: "right " + strong, textContent: value });
    const wide = el("table", { className: "results computer" }, el("thead", {}, el("tr", {}, ...["Post", "Network", ...NUMBERS.map(([name]) => name), "Came to Us", "Opened an Account"].map((textContent, n) => el("th", { scope: "col", textContent, className: n > 1 ? "right" : "" })))),
        el("tbody", {}, ...shown.flatMap((post) => (post.networks.length ? post.networks : [""]).map((id, n) => { const it = of(post, id); return el("tr", {}, n ? null : el("td", { rowSpan: Math.max(post.networks.length, 1) }, head(post)), el("td", { className: "net", textContent: id ? namesOf(found, [id]) : "–" }), ...NUMBERS.map(([, key]) => right(known(it[key]))), right(number(it.came), "strong"), right(number(it.joined), "strong")); }))));
    const narrow = el("div", { className: "posts phone" }, ...shown.map((post) => { const open = post.networks.filter((id) => of(post, id).views == null); return el("div", {}, head(post), el("div", { className: "figs small" }, ...[["Came to Us", "came"], ["Accounts", "joined"], ["Views", "views"]].map(([name, key]) => el("p", {}, el("b", { textContent: number(all(post, key)) }), el("span", { textContent: name + (key === "views" && open.length ? ", without " + namesOf(found, open) : "") })))),
        el("details", {}, el("summary", { textContent: "By Network" }), table(["", ...post.networks.map((id) => namesOf(found, [id]))], [["Came to Us", "came"], ["Accounts", "joined"], ...NUMBERS].map(([name, key]) => [name, ...post.networks.map((id) => known(of(post, id)[key]))])))); }));
    for (const one of narrow.querySelectorAll("th+th,td+td")) one.classList.add("right");
    return [...out, block("All Posts Together", null, el("div", { className: "figs" }, ...[["Views", "views"], ["Came to Us", "came"], ["Opened an Account", "joined"]].map(([name, key]) => el("p", {}, el("b", { textContent: number(total(key)) }), el("span", { textContent: name }))))),
        block("Results by Post", presses, wide, narrow, small("Who came is counted through each post's link, as totals only, from January 4, 2027. An account counts if it was opened within 7 days of coming. " + (last ? "Views, likes, comments and shares are typed in by hand, last on " + central(last) + " Central." : "Views, likes, comments and shares are typed in by hand."), "note gap"))];
}

// ---------------------------------------------------------------- Records

async function records() {
    const { records: it } = await ask("records");
    if (!it) return [el("h1", { textContent: "The Records Can't Be Read" }), small("The private storage gave no list of copies. That doesn't mean that anything is lost.", "sub")];
    const title = (day) => short(new Date(day)), gone = it.records.flatMap((one) => one.days.flatMap((state, n) => (state === "missing" ? [one.name + ", " + title(it.days[n])] : []))), late = Date.now() - it.copied > 30 * 36e5;
    const WORDS = { saved: "saved", missing: "missing", none: "nothing due or nothing new", before: "the record hadn't begun" };
    const line = (good, name, note, when) => el("div", { className: "need" }, el("div", { className: good ? "sign" : "sign warn" }, name, el("span", { className: "note", textContent: note })), el("span", { className: "note", textContent: when }));
    return [el("h1", { textContent: late ? "No New Copy Since " + central(it.copied) : gone.length ? many(gone.length, "Day Is Missing", "Days Are Missing") : "Every Record Is Saved" }),
        small(gone.length ? gone.join("; ") + ". A missed day stays marked and is never filled in later." : "Nothing is missing in the last " + it.days.length + " days.", "sub"),
        block("Saved Each Day", title(it.days[0]) + " to " + title(it.days.at(-1)), el("div", { className: "cal" }, ...it.records.flatMap((one) => {
            const count = (state) => one.days.filter((it) => it === state).length, days = el("div", { className: "days" }, ...one.days.map((state, n) => el("i", { className: state, title: title(it.days[n]) + ": " + WORDS[state] })));
            days.setAttribute("role", "img"); days.setAttribute("aria-label", one.name + ": " + count("saved") + " saved, " + count("missing") + " missing");
            return [el("span", {}, one.name, el("span", { className: "note", textContent: !one.first ? " not begun yet" : one.first > it.days[0] ? " from " + title(one.first) : "" })), days];
        }), el("span", { className: "computer" }), el("div", { className: "days note", ariaHidden: "true" }, ...it.days.map((day, n) => el("span", { textContent: n % 6 === 0 ? title(day) : "" })))),
            el("p", { className: "key note" }, el("span", {}, el("i"), "Saved"), el("span", {}, el("i", { className: "missing" }), "Missing"), el("span", {}, el("i", { className: "none" }), "Nothing due or new")),
            small("A day counts once its copy is in our private storage. Unusual Options has only days with trading. Risk Monitor and Our Strategies are saved only when something is new.", "note gap")),
        block("Can We Prove It and Restore It?", null, line(it.stamped[1], "Dates can be proven", "A time stamp from outside, which we can't change, shows that a day of estimates existed then.", it.stamped[1] ? title(it.stamped[0]) + " to " + title(it.stamped[1]) : "None yet"),
            line(!late && !it.problems, "Second copy made", number(it.files) + " files, apart from the originals." + (it.problems ? " " + many(it.problems, "file", "files") + " couldn't be copied." : ""), central(it.copied)),
            line(it.tested && Date.now() - Date.parse(it.tested) < 35 * 864e5, "Restore tested", "Every file is brought back and compared, about once a month.", it.tested ? title(it.tested) : "Not yet"),
            line(it.code && Date.now() - it.code < 3 * 864e5, "Code copied", "The site's whole code with its history.", it.code ? central(it.code) : "Not yet"))];
}

// ---------------------------------------------------------------- which tab is open

const TITLES = { overview: "Overview", accounts: "Accounts", marketing: "Marketing", records: "Records" };
let where = null;
function show() {
    const from = where;
    where = (() => { try { return decodeURIComponent(location.hash.slice(1)); } catch { return ""; } })();
    const id = where.includes("|") && !gone.has(where) ? where : "", [first, second, third] = where.split("/"), name = where.includes("|") ? "accounts" : Object.hasOwn(TITLES, first) ? first : "overview";
    opened += 1; drawn += 1;
    document.title = TITLES[name] + ": BullArrow";
    for (const one of $("tabs").children) if (one.hash === "#" + name) one.setAttribute("aria-current", "page"); else one.removeAttribute("aria-current");
    if (from !== null) scrollTo(0, 0);
    $("one").hidden = !id; $("all").hidden = Boolean(id) || name !== "accounts"; $("tab").hidden = name === "accounts";
    $("tab").replaceChildren();
    if (!id) { $("one").replaceChildren(); delete $("one").dataset.id; }
    if (name === "accounts") return id ? open(id) : list().then(tell); // one after the other: Auth0 takes few requests at a time
    const PARTS = { library, results: () => results(), add, post: () => onePost(third) };
    return tab(name === "overview" ? overview : name === "records" ? records : Object.hasOwn(PARTS, second ?? "") ? PARTS[second] : plan);
}
addEventListener("hashchange", show);
show();
</script></body></html>`;
