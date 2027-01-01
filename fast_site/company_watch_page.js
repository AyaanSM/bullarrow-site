// What company_watch.js sends at /company-watch: one file with its styles and its code. ONCE becomes a word that is new each time, without
// which the browser runs nothing, and FONT the address of the site's font. The colors are those of look.py, light and dark.
// Names and what filings say are set as text and never as HTML. No backtick and no dollar sign with a brace can be in here, as the whole
// page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Company Watch: BullArrow</title>
<script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--ink:#111111;--muted:#555555;--line:#dedede;--edge:#b3b3b3;--surface:#ffffff;--panel:#f3f3f3;--tint:#f2f2f2;--accent:#111111;--on-accent:#ffffff;--mark:#444444;--bars:#d0d0d0;--brand:#0b6b4f;--tag-down:#cf2b2b;--on-tag:#ffffff;--watch:#855600;--watch-back:#ffe9ae;}
:root[data-look=dark]{color-scheme:dark;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--edge:#5b6166;--surface:#16181a;--panel:#212427;--tint:#2b2f33;--accent:#eceeee;--on-accent:#111111;--mark:#b4bbb8;--bars:#4a4e52;--brand:#4cc79b;--tag-down:#d03430;--on-tag:#ffffff;--watch:#e6b94f;--watch-back:#4a3a10;}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--surface);color:var(--ink);font:400 15px/1.5 Inter,system-ui,sans-serif}
a{color:inherit;text-underline-offset:3px}h1,h2,h3,p,ul{margin:0;padding:0}
.top{border-bottom:1px solid var(--line)}.top>div,main{max-width:1240px;margin:0 auto;padding:0 24px}.top>div{display:flex;align-items:center;gap:26px;height:56px}.top a{text-decoration:none}.top a:hover{text-decoration:underline}.top .home{display:flex}.top nav{display:flex;gap:24px}.menu{display:none}.top [aria-current]{font-weight:600}.top .end{margin-left:auto}
.logo{height:19px;display:block}.logo .word{fill:var(--ink)}.logo .arrow{fill:var(--brand)}
main{padding-top:24px;padding-bottom:64px}
h1{font-size:28px;line-height:1.2;letter-spacing:-.02em}h2{font-size:20px;line-height:1.3;letter-spacing:-.01em;overflow-wrap:anywhere}h3{font-size:15px;font-weight:600;margin-top:20px}h3+details{border-top:0;margin-top:2px;padding-top:6px}
.lead{margin-top:6px}.small{font-size:13px;color:var(--muted)}
.do{display:flex;gap:8px;margin-top:16px;flex-wrap:wrap}
.press{display:inline-block;text-decoration:none}button,.press{font:inherit;font-weight:500;color:var(--ink);background:var(--surface);border:1px solid var(--edge);border-radius:10px;padding:8px 16px;min-height:42px;cursor:pointer;white-space:nowrap}
button:hover{background:var(--panel)}button:disabled{opacity:.45;cursor:default}button.main{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.quiet{color:var(--muted);font-weight:400}button.plain{border:0;padding:0;min-height:0;background:none;text-decoration:underline;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.card{border:1px solid var(--line);border-radius:12px;padding:20px}
dialog{border:1px solid var(--line);border-radius:14px;padding:24px;width:min(620px,calc(100vw - 48px));max-height:calc(100vh - 64px);overflow:auto;background:var(--surface);color:var(--ink)}dialog::backdrop{background:rgba(0,0,0,.45)}#mail{display:flex;align-items:center;gap:12px;background:var(--panel);border-radius:10px;padding:0 5px 0 16px;min-height:42px}#mail b{font-weight:600}#mail small{display:none}#mail button{min-height:32px;padding:2px 12px;border-radius:8px}#mail .quiet{border:0}.panel .head{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:12px}.panel .head h2{font-size:18px}
input[type=search],textarea,select{font:inherit;color:inherit;background:var(--surface);border:1px solid var(--edge);border-radius:10px;padding:8px 12px;min-height:44px;width:100%}input::-webkit-search-cancel-button{display:none}textarea{min-height:176px;resize:vertical;display:block}
.pills{display:flex;gap:8px;flex-wrap:wrap}.pills button{border-color:var(--line);border-radius:20px;padding:5px 14px;min-height:36px}.pills button[aria-pressed=true]{border-color:var(--accent);background:var(--tint);color:var(--ink);font-weight:600}
.as{margin:6px 0 14px}.as button{flex:1;min-height:42px;border-radius:10px;border-color:var(--edge);color:var(--ink)}
.found{list-style:none;margin-top:4px}.found li{display:flex;align-items:center;gap:12px;border-top:1px solid var(--line);padding:9px 0}.found li:first-child{border-top:0}.found b{font-weight:600;overflow-wrap:anywhere}.found .grow{flex:1;min-width:0}.found small{display:block;font-size:13px;color:var(--muted);overflow-wrap:anywhere}.adds{display:flex;gap:8px}.found button{min-height:38px;padding:5px 14px}.found input{width:20px;height:20px;accent-color:var(--accent);flex:none;margin:0}.found select{width:auto;min-height:38px;padding:4px 8px}.found label{display:flex;align-items:center;gap:12px;flex:1;min-width:0;cursor:pointer}
.files{margin-top:12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}.files input{display:none}
#filter{margin-left:auto;align-items:center}
.two{display:grid;grid-template-columns:minmax(0,1fr) 460px;gap:24px;align-items:start;margin-top:16px}
.list{padding:0;overflow:hidden}.list ul{list-style:none}
.row{display:grid;grid-template-columns:40px minmax(0,1.1fr) minmax(0,1.2fr) 136px 8px;gap:0 14px;align-items:center;width:100%;text-align:left;border:0;border-radius:0;border-top:1px solid var(--line);padding:12px 18px;font-weight:400;white-space:normal;background:none;min-height:66px}li:first-child>.row{border-top:0}.row[aria-current=true]{background:var(--tint);box-shadow:inset 3px 0 var(--accent)}
.row::after{content:"›";font-size:20px;line-height:1;color:var(--muted);grid-column:-2}.row b{font-weight:600;display:block;line-height:1.35;overflow-wrap:anywhere}.row .what{line-height:1.35}.row small{font-size:13px;color:var(--muted);display:block}
.face{width:40px;height:40px;border-radius:8px;border:1px solid var(--line);background:#fff;object-fit:contain;display:block;flex:none}span.face{border:0;color:#fff;background:#4d5562;font-size:19px;line-height:40px;text-align:center}
.odds{text-align:right;font-size:14px}.row .odds b{display:inline;font-size:20px;line-height:1}.row .odds small{white-space:nowrap}.row.serious .odds b{color:var(--tag-down)}.group{display:flex;align-items:center;gap:12px;border-top:1px solid var(--line);padding:14px 18px 10px;line-height:1.35}.group:first-child{border-top:0}.group h2{font-size:15px;white-space:nowrap}.group .tag{margin-right:4px}.group+li>.row{border-top:0}.key{padding:12px 18px;border-top:1px solid var(--line)}.key:first-child{border-top:0}.pairs{display:grid;grid-template-columns:1fr 1fr;padding-bottom:8px}.pairs .row{border-top:0;grid-template-columns:40px minmax(0,1fr) 8px;padding:8px 18px}.pairs .what{display:none}.todo{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-top:20px}.todo h3{margin-top:0}.todo button{font-size:13px}.phone{display:none}.row.nothing,.row.unknown,.row.broke{min-height:56px}.group.example{background:var(--panel);padding:12px 18px;font-weight:600}small .new,.also .new{display:inline!important;font-size:13px;font-weight:600;color:var(--on-accent);background:var(--accent);border-radius:5px;padding:1px 6px;margin-right:6px}.row .also{display:block;margin-top:5px}.row small:has(.new){margin:3px 0}[data-look=dark] .row.serious .odds b{color:#ff7070}.tag{font-size:13px;font-weight:600;line-height:1.5;border-radius:6px;padding:3px 8px;text-align:center;white-space:nowrap;border:1px solid transparent}.tag.serious,.tag.broke{background:var(--tag-down);color:var(--on-tag)}.tag.look{background:var(--watch-back);color:var(--ink)}[data-look=dark] .tag.look{background:#e3b341;color:#111}.tag.nothing{background:var(--tint);color:var(--muted);font-weight:500}.tag.unknown{border-color:var(--line);color:var(--muted);font-weight:500}
.one{padding:24px}.long .one{position:sticky;top:16px;max-height:calc(100vh - 32px);overflow:auto}.from a,.more a,.said a,.cash a{white-space:nowrap}.from .press{padding:8px 16px!important}label.small{display:block;margin-bottom:4px}.who{display:flex;gap:14px;align-items:center}.who>div{flex:1;min-width:0}.who .tag{padding:4px 10px}
.said{margin-top:16px;font-size:16px}.said b,.more b{font-weight:600}.more{margin-top:12px}blockquote{margin:10px 0 0;padding-left:14px;border-left:3px solid var(--line);overflow-wrap:anywhere}blockquote+p,.from{margin-top:8px}
.bar{margin-top:10px}.bar b{font-weight:600;font-size:20px}.bar .split{height:10px;margin-top:4px}.split .bad{fill:var(--tag-down)}
.times{margin-top:6px}.times details{margin-top:0;padding:10px 0}.times details:first-child{border-top:0}.times p{margin-top:6px}
.ask{padding-left:18px;margin-top:6px}.ask b{font-weight:600}.ask li{margin-top:4px}
.but{border-top:1px solid var(--line);margin-top:20px;padding-top:14px}.but b{font-weight:600}
details{border-top:1px solid var(--line);margin-top:14px;padding-top:12px}summary{cursor:pointer;font-weight:600;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:12px}summary::-webkit-details-marker{display:none}summary::after{content:"+";font-weight:400;font-size:20px;line-height:1;color:var(--muted)}details[open]>summary::after{content:"–"}summary small{display:block;font-size:13px;font-weight:400;color:var(--muted)}details ul{list-style:none;margin-top:8px}details li{padding:5px 0}
.end{display:flex;gap:8px 20px;flex-wrap:wrap;align-items:center;justify-content:space-between}.end label{display:flex;gap:10px;align-items:center;flex:1 0 100%}.one .end{border-top:1px solid var(--line);margin-top:18px;padding-top:18px;row-gap:16px}.one .end select{width:auto;min-height:38px;padding:4px 10px}
.covers{margin:10px 2px 0}.under{margin-top:10px}.proof{margin-top:20px}.left #mail{margin-top:16px}.proof h3,.know h3{margin-top:0}.split{display:block;width:100%;height:18px;margin-top:10px}.split .in{fill:var(--mark)}.split .out{fill:var(--bars)}.sides{display:flex;justify-content:space-between;gap:16px;margin-top:6px}.sides b{font-weight:600}.sides div:last-child{text-align:right}.proof .small{margin-top:10px}
.know{margin-top:24px}.know details:first-child{border-top:0;margin-top:0;padding-top:0}.know p,.know dl{margin:8px 0 0}.know dt{font-weight:600;margin-top:8px}.know dd{margin:0}
.hint{background:var(--panel);border-radius:10px;padding:12px 16px;margin-top:20px}
#said{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--accent);color:var(--on-accent);border-radius:10px;padding:12px 18px;max-width:min(560px,92vw);z-index:3}
.back{display:none}
@media(max-width:980px){.two{grid-template-columns:minmax(0,1fr)}.two>.one{position:static;max-height:none;overflow:visible;order:-1}.row[aria-current=true]{background:none;box-shadow:none}
body:not(.open) .one{display:none}body.open .home-only{display:none!important}body.open .back{display:inline-flex;align-items:center;min-height:44px}body.open .two{margin-top:4px}body.open .left{display:none}}
@media(max-width:700px){body{font-size:16px}.top>div,main{padding-left:16px;padding-right:16px}.top nav{display:none}.menu{display:block;margin-left:auto!important;border:0;margin:0;padding:0;position:relative}.menu summary::after{content:none!important}.menu div{position:absolute;right:0;top:46px;z-index:2;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:6px 18px;display:grid;white-space:nowrap}.menu a{padding:11px 0}.top>div{height:52px;gap:18px}main{padding-top:18px}h1{font-size:26px}.do{gap:8px}.do button{flex:1 1 auto;padding:8px 6px;min-height:46px;font-size:15px}#mail{flex:1 0 100%;padding:4px 4px 4px 14px;min-height:0}#mail p{flex:1}#mail button{min-height:44px;flex:none!important;padding:4px 14px}.row .face{align-self:start}#filter{margin-left:0;flex:1 0 100%}#filter button{flex:1 1 auto;padding:5px 8px;font-size:14px}#filter [data-is=customer]{margin-left:0}
.one{margin-top:0}.row{grid-template-columns:40px minmax(0,1fr) auto;padding:13px 32px 13px 16px;gap:0 12px}.row .name{display:contents}.row .name b{grid-column:2;grid-row:1}.row .what{grid-column:2;grid-row:2}.row .what:empty{display:none}.row .name small{grid-column:2;grid-row:3}.phone{display:inline}.top .end{display:none}.group .small{margin-top:4px}#mail small{display:none}.told .name small{display:none!important}.group h2{display:flex;align-items:center;gap:6px}.row .face{grid-row:1/4}.row .odds{margin-top:5px;grid-column:2;grid-row:3;text-align:left;font-size:15px}.row .odds small{display:inline!important;font-size:15px;color:var(--ink)}.row .odds b{font-size:15px}.row .face{grid-row:1/5!important}.group{display:block;padding:14px 16px 6px}.group h2{font-size:16px}.group .small{display:block;margin-top:3px}
.card{padding:16px}.list{padding:0}.pills button,.found select,.found button,.one .end select{min-height:44px}.key{padding:12px 16px}.pairs{grid-template-columns:minmax(0,1fr);padding-bottom:0}.pairs .row{padding:11px 32px 11px 16px;border-top:1px solid var(--line)}.pairs li:first-child .row{border-top:0}#filter.few{display:none}summary{min-height:44px}details{padding-top:4px}details li a,.from a{display:inline-block;padding:4px 0}button.plain{min-height:44px}blockquote button.plain{min-height:0;padding:4px 0}.panel .head{margin-bottom:4px}dialog{width:100vw;max-width:none;height:100dvh;max-height:none;margin:0;border:0;border-radius:0;padding:16px}.row{position:relative}.row::after{content:"›";position:absolute;right:14px;top:calc(50% - 11px);font-size:20px;line-height:1;color:var(--muted)}.one .end{gap:12px}}
</style></head><body>
<header class="top"><div><a class="home" href="/"><svg class="logo" viewBox="-136 -11 1056 118" role="img" aria-label="BullArrow"><path class="arrow" d="M-78 -8L-28 104L-78 78ZM-86 -8V78L-136 104Z"/><path class="word" d="M14.2 102V86.2H40.3Q47.2 86.2 51.1 81.9Q55 77.7 55 71.8Q55 67.9 53.3 64.6Q51.6 61.3 48.3 59.4Q45 57.5 40.3 57.5H14.2V41.8H38.1Q44.1 41.8 47.7 38.8Q51.4 35.9 51.4 29.9Q51.4 23.8 47.7 20.8Q44.1 17.8 38.1 17.8H14.2V2H40.4Q50.4 2 57.1 5.6Q63.9 9.3 67.3 15.2Q70.7 21.1 70.7 28Q70.7 36.6 65.5 42.8Q60.3 48.9 50.4 51.9L51.2 45.7Q62.3 48.8 68.3 56Q74.4 63.2 74.4 73.3Q74.4 81.2 70.5 87.7Q66.6 94.2 59.1 98.1Q51.6 102 41 102ZM0 102V2H19.2V102ZM136.3 103.4Q124.5 103.4 115.3 98.2Q106.1 93 100.9 83.9Q95.6 74.8 95.6 63.3V2H114.9V63.9Q114.9 70.6 117.7 75.4Q120.5 80.2 125.4 82.9Q130.3 85.5 136.3 85.5Q142.4 85.5 147.1 82.9Q151.8 80.2 154.6 75.4Q157.3 70.6 157.3 64V2H176.8V63.5Q176.8 75 171.6 84Q166.3 93 157.3 98.2Q148.2 103.4 136.3 103.4ZM203 102V2H222.3V102ZM217.2 102V84.8H268.1V102ZM289.2 102V2H308.5V102ZM303.4 102V84.8H354.3V102ZM494.3 60.2V45.1H517.5Q524.6 45.1 528.5 41.5Q532.4 37.8 532.4 31.4Q532.4 25.6 528.5 21.7Q524.6 17.8 517.5 17.8H494.3V2H519.2Q528.9 2 536.2 5.8Q543.5 9.5 547.6 16.1Q551.6 22.6 551.6 31.2Q551.6 40 547.6 46.5Q543.5 52.9 536.1 56.6Q528.7 60.2 518.9 60.2ZM480.1 102V2H499.4V102ZM534.7 102 501.7 58.8 519.5 53.2 558.2 102ZM590.5 60.2V45.1H613.7Q620.8 45.1 624.7 41.5Q628.6 37.8 628.6 31.4Q628.6 25.6 624.7 21.7Q620.8 17.8 613.7 17.8H590.5V2H615.4Q625 2 632.4 5.8Q639.7 9.5 643.7 16.1Q647.8 22.6 647.8 31.2Q647.8 40 643.7 46.5Q639.7 52.9 632.3 56.6Q624.9 60.2 615.1 60.2ZM576.2 102V2H595.6V102ZM630.9 102 597.9 58.8 615.6 53.2 654.3 102ZM718.5 103.6Q707.5 103.6 698.1 99.6Q688.6 95.6 681.6 88.6Q674.5 81.5 670.6 72.1Q666.6 62.6 666.6 51.8Q666.6 41 670.5 31.7Q674.4 22.3 681.4 15.3Q688.5 8.3 697.9 4.3Q707.3 0.4 718.2 0.4Q729.3 0.4 738.7 4.3Q748.1 8.3 755.1 15.3Q762.2 22.3 766.1 31.7Q770.1 41.1 770.1 51.9Q770.1 62.7 766.1 72.1Q762.2 81.5 755.1 88.6Q748.1 95.6 738.8 99.6Q729.4 103.6 718.5 103.6ZM718.2 85.5Q727.9 85.5 735 81.2Q742.1 77 746.2 69.4Q750.2 61.9 750.2 51.8Q750.2 44.4 747.9 38.3Q745.7 32.2 741.4 27.7Q737.1 23.2 731.3 20.8Q725.5 18.4 718.2 18.4Q708.8 18.4 701.6 22.6Q694.5 26.8 690.4 34.3Q686.3 41.8 686.3 51.8Q686.3 59.3 688.7 65.6Q691 71.8 695.2 76.3Q699.4 80.7 705.3 83.1Q711.2 85.5 718.2 85.5ZM813.9 102 781.5 2H800.6L824.6 79H818.2L841.8 2H856.2L879.8 79H873.3L897.4 2H916.5L883.9 102H869.6L845.8 25.2H852.1L828.4 102ZM413.1 -4L464.2 102H443.2L413.1 39.6L383.0 102H362.0Z"/></svg></a><nav><a href="/markets">Markets</a><a href="/screener">Screener</a><a href="/portfolio">My Stocks</a><a href="/company-watch" aria-current="page">Company Watch</a></nav><a class="end" href="/account">Account</a><details class="menu"><summary>Menu</summary><div><a href="/markets">Markets</a><a href="/screener">Screener</a><a href="/portfolio">My Stocks</a><a href="/company-watch" aria-current="page">Company Watch</a><a href="/account">Account</a></div></details></div></header>
<main><a class="back" href="#">‹ All Companies</a>
<div class="home-only"><h1>Company Watch</h1><p class="lead" id="lead" role="status">One moment…</p>
<div class="do" id="do" hidden><button class="main" id="add">Add a Company</button><button id="upload">Add a List</button><div id="mail" hidden></div><div class="pills" id="filter" hidden></div></div>
</div>
<div class="two" id="two" hidden><div class="left"><div class="card list"><ul id="rows"></ul></div><p class="small covers" id="covers">Covers companies on the US stock market, not small private firms.</p>
<section class="card proof" id="proof"></section><section class="card know" id="know"></section></div><article class="card one" id="one"></article></div>
</main><dialog id="panel"></dialog><div id="said" role="status" hidden></div>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const one = Object.assign(document.createElement(tag), about); one.append(...inside.flat().filter((it) => it !== null && it !== undefined && it !== false)); return one; };
const button = (text, press, look = "") => el("button", { type: "button", textContent: text, className: look, onclick: press });
const out = (href, text) => el("a", { href, target: "_blank", rel: "noopener", textContent: text });
const day = (text) => (text ? new Date(text + "T12:00:00").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "In the past few months");
const many = (n, one, more) => n.toLocaleString("en-US") + " " + (n === 1 ? one : more ?? one + "s");
const money = (value) => { const size = Math.abs(value); return size >= 9.995e8 ? "$" + (size / 1e9).toFixed(1) + " billion" : size >= 9.995e5 ? "$" + (size / 1e6).toFixed(size < 9.995e6 ? 1 : 0) + " million" : "$" + Math.round(size / 1e3).toLocaleString("en-US") + ",000"; };
const svg = (name, shapes) => { const at = "http://www.w3.org/2000/svg", one = document.createElementNS(at, "svg"); one.setAttribute("class", name); one.setAttribute("aria-hidden", "true"); for (const [look, from, wide] of shapes) { const it = document.createElementNS(at, "rect"); it.setAttribute("class", look); it.setAttribute("x", from + "%"); it.setAttribute("width", wide + "%"); it.setAttribute("height", "100%"); one.append(it); } return one; };
let quiet;
function say(text) { $("said").textContent = text; $("said").hidden = false; ($("panel").open ? $("panel") : document.body).append($("said")); clearTimeout(quiet); quiet = setTimeout(() => { $("said").hidden = true; }, 6000); }

async function ask(path, body) {
    const answer = await fetch("/company-watch/" + path, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : {}).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); } // by way of Google and back here
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok && answer?.status !== 409) throw new Error(found?.error ?? "That didn’t work. Check your connection and try again.");
    return { ...found, taken: answer.status === 409 };
}

// ---------------------------------------------------------------- an example, for somebody without a list. Its companies don't exist

const EXAMPLE = [
    ["Sample Steel", "customer", "serious", [["2026-12-18", "debt", "", 1, "On December 18, 2026, Sample Steel did not make a scheduled payment of $40 million under its credit agreement.", "It didn’t make a payment that was due.", true]], ["2025-12-31", -31e6]],
    ["Sample Freight", "supplier", "serious", [["2026-12-08", "listing_late", "", 1, "The company has until January 29, 2027 to file its yearly report."]], ["2025-12-31", 12e6]],
    ["Sample Doors", "supplier", "look", [], ["2025-12-31", -4.2e6]],
    ["Sample Paints", "supplier", "nothing", [], ["2025-12-31", 210e6]],
    ["Sample Lumber", "customer", "nothing", [], ["2025-12-31", 88e6]],
].map(([n, as, l, now, c]) => ({ t: n, n, as, l, now: l === "look" ? [["", "cash", "", 1]] : now, c, e: [], example: true }));

// ---------------------------------------------------------------- the list

let data = null, names = null, shown = "all";
const ORDER = ["broke", "serious", "look", "unknown", "nothing"];
const listOf = () => (data.list.length ? data.list : EXAMPLE);
const sorted = (list) => [...list].sort((one, other) => ORDER.indexOf(one.l) - ORDER.indexOf(other.l) || (oddsOf(other) ?? 0) - (oddsOf(one) ?? 0) || one.n.localeCompare(other.n));
const nowOf = (company) => (company.now?.length || !(company.c?.[1] < 0) || company.l !== "look" ? company.now ?? [] : [["", "cash", company.r, 1]]);
const byDay = (all) => [...all].sort((one, other) => (other[0] || "9").localeCompare(one[0] || "9"));
const isNew = ([filed]) => filed && Date.parse(data.through) - Date.parse(filed) < 8 * 864e5;
const shortOf = ([, kind, , , , , missed]) => (missed ? "Missed a payment" : data.kinds[kind].short);
/** What a row says: the worst warning, which its number is about, its day, how many more there are, and what is new. */
function lineOf(company) {
    const [worst] = nowOf(company), newest = byDay(nowOf(company))[0];
    if (!worst) return [];
    const fresh = newest && isNew(newest) && newest !== worst ? newest : null, rest = company.now.length - (fresh ? 2 : 1), chip = () => el("b", { className: "new", textContent: "New" });
    return [shortOf(worst), el("small", {}, isNew(worst) ? chip() : "", worst[1] === "cash" ? "Year to " + day(company.c[0]) : day(worst[0]), rest > 0 ? " and " + rest + " more" : "", el("span", { className: "phone", textContent: " · " + data.roles[company.as] })),
        ...(fresh ? [el("span", { className: "also" }, chip(), shortOf(fresh) + ", " + day(fresh[0]).slice(0, -6))] : [])];
}
const inHundred = (kind) => { const rate = data.rates[kind]?.[0]; return rate === undefined ? null : Math.max(Math.round(rate), 1); };
/** How many of 100 companies like it went bankrupt within two years, after the worst of its warnings. null if that isn't known. */
const oddsOf = (company) => (["unknown", "broke"].includes(company.l) ? null : inHundred(nowOf(company)[0]?.[1] ?? "none"));
const COLORS = ["#4d5562", "#1d4ed8", "#7c4a1e", "#0b6b8f", "#b45309", "#444444", "#0b6b4f"];
function face(company) {
    const letter = () => { const it = el("span", { className: "face", textContent: company.n.replace(/^(Sample|The) /, "").charAt(0) }); it.setAttribute("aria-hidden", "true"); it.style.background = COLORS[(company.n.length + it.textContent.charCodeAt(0)) % COLORS.length]; return it; };
    if (company.example) return letter();
    const picture = el("img", { className: "face", src: "/logos/" + encodeURIComponent(company.t) + ".webp", alt: "", width: 40, height: 40, loading: "lazy" });
    picture.addEventListener("error", () => picture.replaceWith(letter()), { once: true });
    return picture;
}
const tag = (company) => el("span", { className: "tag " + company.l, textContent: data.levels[company.l] });
const openOne = () => { const asked = decodeURIComponent(location.hash.slice(1)); return listOf().find((one) => one.t === asked); };
const isWide = () => matchMedia("(min-width:981px)").matches;

function draw() {
    const mine = data.list, list = sorted(listOf()), grave = mine.filter((one) => ["broke", "serious"].includes(one.l)).length, looks = mine.filter((one) => one.l === "look").length, asked = openOne();
    const fresh = list.filter((one) => !one.example).flatMap((one) => one.now.filter(isNew).map((notice) => [one, notice])), chosen = asked ?? fresh.map(([one]) => one).find((one) => shown === "all" || one.as === shown) ?? list.find((one) => shown === "all" || one.as === shown) ?? list[0];
    document.body.classList.toggle("open", Boolean(asked));
    const age = (Date.now() - Date.parse(data.through + "T23:00:00Z")) / 864e5;
    $("lead").replaceChildren(...(mine.length
        ? [el("b", { textContent: grave ? (grave < mine.length ? grave + " of your " + mine.length + " companies" : ["Your company", "Both of your companies"][grave - 1] ?? "All " + grave + " of your companies") + (grave === 1 ? " has a serious warning" : " have a serious warning") + "." : looks ? "No serious warning. " + (looks === 1 ? "One company is" : looks + " companies are") + " worth a look." : mine.length === 1 ? "Your company has no warning." : "None of your " + mine.length + " companies has a warning." }), ...(fresh.length ? [" New this week: ", ...fresh.slice(0, 2).flatMap(([one, notice], n) => [n ? ", and " : "", el("a", { href: "#" + encodeURIComponent(one.t), textContent: one.n }), " (" + shortOf(notice).toLowerCase() + ")"]), fresh.length > 2 ? ", and " + (fresh.length - 2) + " more." : "."] : []), " SEC filings to " + day(data.through) + "." + (age > 5 ? " This is older than it should be." : "")]
        : ["Add the companies you sell to or buy from. When one tells the SEC about trouble, you see it here" + (data.emails === null ? "." : ", and by email if you want."), el("br"), el("b", { textContent: "Only companies on the US stock market are covered, not small private firms." })]));
    // Filters are only worth their place on a long list
    const groups = [["all", "All"], ["customer", "Customers"], ["supplier", "Suppliers"]].map(([id, text]) => [id, text, id === "all" ? mine.length : mine.filter((one) => one.as === id).length]).filter(([id, , n]) => n && (id === "all" || n < mine.length));
    if (!groups.some(([id]) => id === shown)) shown = "all";
    $("filter").hidden = mine.length < 8; $("filter").classList.toggle("few", mine.length < 15); // a phone shows a short list faster than its filters
    $("filter").replaceChildren(...groups.map(([id, text, n]) => { const one = button(text + " " + n, () => { shown = id; if (openOne()) history.replaceState(null, "", location.pathname); draw(); }); one.setAttribute("aria-pressed", String(id === shown)); one.dataset.is = id; return one; }));
    $("covers").hidden = !mine.length;
    $("two").classList.toggle("long", list.length > 12); // so that what is said about the last row is beside it
    const seen = list.filter((one) => shown === "all" || one.as === shown), calm = inHundred("none"), MEANING = { broke: "Reported its own bankruptcy", serious: "Debt, late reports, its auditor or its exchange", look: "Closures, write-downs or lost cash", nothing: "Not proof that one is safe: about " + calm + " of 100 like them went bankrupt within two years", unknown: "It doesn’t report to the SEC in a way that we can check" };
    $("rows").replaceChildren(...(mine.length ? [] : [el("li", { className: "group example", textContent: "An example with invented companies. Your own list replaces it." })]), ...(seen.some((one) => !["nothing", "unknown", "broke"].includes(one.l)) ? [el("li", { className: "key small", textContent: "The numbers: how many of 100 companies went bankrupt within two years of such a warning." })] : []), ...ORDER.flatMap((level) => {
        const some = seen.filter((one) => one.l === level);
        return some.length ? [el("li", { className: "group " + level }, el("h2", {}, tag(some[0]), " " + some.length), el("span", { className: "small", textContent: MEANING[level] })), ...rowsOf(level, some.map((company) => {
            const odds = oddsOf(company), row = el("button", { type: "button", className: "row " + level, onclick: () => { location.hash = encodeURIComponent(company.t); if (!isWide()) scrollTo(0, 0); } },
                face(company), el("span", { className: "name" }, el("b", { textContent: company.n }), el("small", { textContent: data.roles[company.as] })),
                el("span", { className: "what" }, lineOf(company)), ...(odds === null || level === "nothing" ? [] : [el("span", { className: "odds" }, el("b", { textContent: odds }), " of 100 ", el("small", { textContent: "like it went bankrupt" }))]));
            if (nowOf(company).length) row.classList.add("told");
            row.setAttribute("aria-current", String(company === chosen)); row.dataset.level = data.levels[level];
            return el("li", {}, row);
        }))] : [];
    }));
    detail(chosen);
    $("do").hidden = $("two").hidden = false;
    mails();
}

// ---------------------------------------------------------------- one company

/** Companies without a warning stand two beside each other on a computer, as there is little to say about them. */
const rowsOf = (level, rows) => (level === "nothing" ? [el("li", {}, el("ul", { className: "pairs" }, rows))] : rows);
/** A filing's own words. The end of a long sentence is one press away. */
function quote(words) {
    const box = el("blockquote"), whole = () => box.replaceChildren("“" + words + "”");
    if (words.length < 230) whole(); else box.append("“" + words.slice(0, words.lastIndexOf(" ", 170)) + "… ", button("Show All", whole, "plain"));
    return box;
}
function roleOf(name, as, chosen) {
    const one = el("select", { onchange: () => chosen(one.value) }, Object.entries(data.roles).map(([id, text]) => el("option", { value: id, textContent: text, selected: id === as })));
    one.setAttribute("aria-label", "What " + name + " is to you");
    return one;
}

/** One bar: value of 100, and what it is about. */
const bar = (value, look, about) => el("div", { className: "bar" }, el("p", {}, el("b", { textContent: value }), " of 100"), el("p", { className: "small", textContent: about }), svg("split", [["out", 0, 100], [look, 0, value]]));

function detail(company) {
    const now = nowOf(company), worst = now[0], all = [...now.filter(isNew), ...now.filter((one) => !isNew(one))], kind = worst && data.kinds[worst[1]], parts = [], odds = oddsOf(company);
    const lost = company.c && company.c[1] < 0, source = company.r ? [" ", out(company.r, "Read the Report")] : [];
    const told = ([filed, , url, , words, , , before]) => [words || before ? quote(words ?? before[4]) : null, el("p", { className: "from small" }, url || before ? "From its " : "Invented words", ...[before, [filed, "", url]].filter((one) => one?.[2]).flatMap((one, n) => [n ? " and " : "", out(one[2], day(one[0]).replace(/, \d+$/, "") + " Filing")]))];
    const said = (one) => one[5] ?? data.kinds[one[1]].said;
    if (worst?.[1] === "cash") {
        parts.push(el("p", { className: "said" }, el("b", { textContent: "Its business lost " + money(company.c[1]) + " of cash" }), " in the year to " + day(company.c[0]) + ". It gave no serious warning.", ...source));
    } else if (all.length === 1) {
        parts.push(el("p", { className: "said" }, el("b", { textContent: said(worst) }), " " + day(worst[0]) + "."));
    } else if (worst) {
        parts.push(el("p", { className: "said" }, el("b", { textContent: all.length + " warnings in the past 12 months." }), " The newest: " + shortOf(byDay(now)[0]).toLowerCase() + ", " + day(byDay(now)[0][0]) + "."));
    } else if (company.l === "unknown") {
        parts.push(el("p", { className: "said" }, el("b", { textContent: company.gone ? "This company isn’t on the US stock market any more." : "We can’t check this company." }), company.gone ? " It may have been bought or closed, so ask it directly." : " It is either foreign and reports to the SEC without notices of this kind, or has less than $50 million of assets. So we don’t know if it is in trouble."));
    } else parts.push(el("p", { className: "said" }, el("b", { textContent: "No warning" }), (company.s ? " in the past four months. We don’t have its older filings." : " in its filings with the SEC of the past 12 months, up to " + day(data.through) + ".")));
    if (worst) {
        const questions = [...new Set(all.slice(0, 2).map((one) => data.kinds[one[1]].ask))];
        parts.push(el("div", { className: "todo" }, el("h3", { textContent: "What You Could Do" }), button(questions.length > 1 ? "Copy Questions" : "Copy Question", async () => { try { await navigator.clipboard.writeText(questions.join("\n")); say("Copied. You can paste it into an email."); } catch { say("Copying didn’t work in this browser."); } }, "plain")), el("ul", { className: "ask" }, questions.map((text) => el("li", { textContent: "Ask: “" + text + "”" })), el("li", { textContent: data.ask[company.as] })));
    }
    if (all.length === 1 && worst[1] !== "cash" && (worst[4] || worst[2])) parts.push(el("h3", { textContent: "What the Company Said" }), ...told(worst));
    if (all.length > 1) parts.push(el("h3", { textContent: "The Warnings" }), el("div", { className: "times" }, all.map((one, n) => el("details", { open: n === 0 }, el("summary", {}, el("span", {}, shortOf(one), el("small", {}, isNew(one) ? el("b", { className: "new", textContent: "New" }) : "", one[7] ? (one[7][0].slice(0, 4) === one[0].slice(0, 4) ? day(one[7][0]).slice(0, -6) : day(one[7][0])) + " and " + day(one[0]) : day(one[0])))), (one[4] || one[7]) && (one[4] ?? one[7][4]).length < 230 ? null : el("p", { textContent: said(one) }), ...told(one)))));
    if (company.l === "broke") parts.push(el("p", { className: "but" }, el("b", { textContent: "What this doesn’t mean: " }), "a bankruptcy isn’t always the end. Many companies go on working while a court decides who gets paid."));
    if (odds !== null) {
        const calm = inHundred("none");
        parts.push(el("h3", { textContent: "How Many Like It Went Bankrupt" }), el("div", {}, worst ? bar(odds, company.l === "serious" ? "bad" : "in", (worst[1] === "cash" ? "" : "after ") + kind.like) : null, bar(calm, "in", "without a warning")));
        if (worst) parts.push(el("p", { className: "small from", textContent: "Within two years, " + (all.length > 1 ? "after the warning with the highest rate, " : "") + "from " + many(data.rates[worst[1]][1], "case") + " of 2017 to 2024. Most did not, so this is no forecast for " + company.n + ". A warning stays for 12 months, even if the company has solved it." }));
    }
    if (worst?.[1] !== "cash" && company.c) parts.push(el("h3", { textContent: "Cash Last Year" }), el("p", { className: "cash" }, "Its business " + (lost ? "paid out " : "took in ") + money(company.c[1]) + " more cash than it " + (lost ? "took in" : "paid out") + " in the year to " + day(company.c[0]) + "." + (worst && !lost ? " The warning still stands." : ""), ...source));
    if (company.e?.length) parts.push(el("details", {}, el("summary", { textContent: many(company.e.length, "Other Notice") }), el("ul", {}, company.e.slice(0, 20).map(([filed, sort, url]) => el("li", {}, (data.kinds[sort]?.short ?? sort) + ", ", url ? out(url, day(filed)) : day(filed))))));
    if (!company.example) {
        const role = roleOf(company.n, company.as, (as) => change(data.list.map((one) => (one.t === company.t ? { ...one, as } : one))));
        parts.push(el("div", { className: "end" }, el("label", {}, "Relationship", role), company.gone ? null : el("a", { href: "/stock/" + encodeURIComponent(company.t), textContent: "View Stock Page" }), button("Remove from List", () => remove(company), "plain quiet")));
    }
    $("one").replaceChildren(...[el("div", { className: "who" }, face(company), el("div", {}, el("h2", { textContent: company.n }), el("span", { className: "small", textContent: company.example ? "Example " + company.as : company.as === "other" ? "On your list" : "Your " + company.as })), tag(company)), ...parts].filter(Boolean));
    $("one").scrollTop = 0;
}

// ---------------------------------------------------------------- changing it

let busy = false;
async function change(list, done = "Saved.") {
    if (busy) return false;
    busy = true;
    try {
        const found = await ask("list", { rev: data.rev, list: list.map(({ t, as }) => ({ t, as })) });
        data = found; draw();
        say(found.taken ? "Your list was changed on another device, so this is the newer one. Please do it again." : done);
        return !found.taken;
    } catch (error) { say(error.message); return false; } finally { busy = false; }
}
async function remove(company) {
    const before = data.list, at = location.hash;
    if (at) history.replaceState(null, "", location.pathname);
    if (!await change(before.filter((one) => one.t !== company.t), "Removed " + company.n + ".")) { if (at) location.hash = at; draw(); return; }
    $("said").append(" ", button("Undo", () => { $("said").hidden = true; change([...data.list, company], "It is back."); }, "plain"));
}

const plain = (name) => { const low = name.toLowerCase().replace(/['’.]/g, "").replace(/[^a-z0-9& ]+/g, " ").replace(/&/g, " and "), short = low.replace(/\b(?:incorporated|inc|corporation|corp|company|companies|co|limited|ltd|plc|llc|lp|holdings?|group|the|class [abc]|n ?v|s ?a|a ?g|s ?e)\b/g, " ").replace(/\s+/g, " ").trim(); return short || low.replace(/\s+/g, " ").trim(); };
async function allNames() { names ??= (await ask("names")).names.map(([t, n]) => ({ t, n, p: plain(n) })); return names; } // the largest first
/** The companies that what somebody typed can mean, the best first. */
function matches(text, most = 6) {
    const typed = plain(text), ticker = text.trim().toUpperCase();
    if (!typed) return [];
    const points = (one) => (one.p === typed ? 0 : one.t === ticker ? 1 : one.p.startsWith(typed + " ") ? 2 : one.p.startsWith(typed) ? 3 : (" " + one.p).includes(" " + typed) ? 4 : 9);
    return names.map((one) => [points(one), one]).filter(([n]) => n < 9).sort(([one], [other]) => one - other).slice(0, most).map(([n, one]) => ({ ...one, sure: n === 0 || (n === 1 && text.trim() === ticker) }));
}

const shut = () => { document.body.append($("said")); $("panel").close(); };
function panel(title, ...inside) {
    $("panel").replaceChildren(el("section", { className: "panel" }, el("div", { className: "head" }, el("h2", { textContent: title }), button("Close", shut, "plain")), ...inside));
    $("panel").setAttribute("aria-label", title);
    if (!$("panel").open) $("panel").showModal();
}
function roles(title, first = "customer") {
    let value = first;
    const all = Object.entries(data.roles).map(([id, text]) => { const one = button(text, () => { value = id; all.forEach((it) => it.setAttribute("aria-pressed", String(it === one))); }); one.setAttribute("aria-pressed", String(id === first)); return one; });
    const box = el("div", {}, el("p", { className: "small", textContent: title }), el("div", { className: "pills as" }, all));
    return { box, value: () => value };
}
const PRIVATE = "Only companies on the US stock market can be watched. Most small businesses are private and don’t report to the SEC.";
const has = (ticker) => data.list.some((one) => one.t === ticker);

$("add").addEventListener("click", async () => {
    const field = el("input", { type: "search", id: "typed", autocomplete: "off" }), found = el("ul", { className: "found" }), note = el("p", { className: "from", hidden: true }), role = roles("This company is my");
    const label = el("label", { className: "small", htmlFor: "typed", textContent: "Company name" });
    const look = () => {
        const list = names ? matches(field.value, 5) : [];
        note.hidden = !names || !field.value.trim() || list.length > 0; note.textContent = "We found no company with this name. " + PRIVATE;
        found.replaceChildren(...list.map((one) => el("li", {}, face(one), el("span", { className: "grow" }, el("b", { textContent: one.n }), el("small", { textContent: one.t })), has(one.t) ? el("span", { className: "small", textContent: "On your list" }) : el("span", { className: "adds" }, [button("Add", async () => {
            const as = role.value();
            if (data.list.length >= data.most) return say("A list can have " + data.most + " companies.");
            if (await change([...data.list, { t: one.t, as }], "Added " + one.n + " as a " + as + ".")) { field.value = ""; look(); field.focus(); }
        })]))));
    };
    field.addEventListener("input", look);
    panel("Add a Company", role.box, label, field, el("p", { className: "small from", textContent: "Only companies on the US stock market." }), found, note);
    field.focus();
    try { await allNames(); look(); } catch (error) { say(error.message); }
});

/** The names in a pasted text or a CSV file: [{name, as}]. A first line with headings says which column has them. */
function read(text) {
    const cells = (line) => { const all = []; let now = "", quoted = false; for (const letter of line) { if (letter === '"') quoted = !quoted; else if (/[,;\t]/.test(letter) && !quoted) { all.push(now.trim()); now = ""; } else now += letter; } return [...all, now.trim()]; };
    const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter((line) => line.trim()), first = cells(lines[0] ?? "").map((cell) => cell.toLowerCase());
    const table = lines.some((line) => /[;\t]/.test(line)) || first.some((cell) => /^(company|company name|name|customer|customer name|supplier|vendor|vendor name|business)$/.test(cell));
    if (!table) return lines.flatMap((line) => { const all = cells(line); return all.length > 1 && !/^(inc|corp|co|ltd|llc|plc|lp)\.?$/i.test(all[1]) ? [{ name: all[0], rest: all.slice(1) }] : [{ name: all.join(" ") }]; }).map(({ name, rest = [] }) => ({ name, as: roleIn(rest) }));
    const at = first.findIndex((cell) => /^(company|company name|name|customer name|vendor name|customer|supplier|vendor|business)$/.test(cell)), head = at >= 0;
    const whole = head && /vendor|supplier/.test(first[at]) ? "supplier" : head && /customer/.test(first[at]) ? "customer" : null;
    return lines.slice(head ? 1 : 0).map((line) => { const all = cells(line), n = head ? at : 0; return { name: all[n] ?? "", as: roleIn(all.filter((_, it) => it !== n)) ?? whole }; }).filter((one) => one.name);
}
const roleIn = (all) => (all.some((cell) => /^(customer|client|buyer)s?$/i.test(cell)) ? "customer" : all.some((cell) => /^(supplier|vendor|carrier)s?$/i.test(cell)) ? "supplier" : null);

$("upload").addEventListener("click", () => {
    const text = el("textarea", { placeholder: "One company on each line, such as:\nHome Depot, customer\nSherwin-Williams, supplier" }), role = roles("If your list doesn’t say, they are"), result = el("div"), typing = el("div"), file = el("input", { type: "file", accept: ".csv,.txt,text/csv,text/plain" });
    text.setAttribute("aria-label", "Names of companies");
    const look = async () => {
        const typed = read(text.value);
        if (!typed.length) return say("Type or paste some names first.");
        try { await allNames(); } catch (error) { return say(error.message); }
        const seen = new Set(), rows = [], missing = [], there = [];
        for (const one of typed.slice(0, 1000)) {
            const [best] = matches(one.name, 1);
            if (!best) missing.push(one.name); else if (has(best.t)) there.push(best.n); else if (!seen.has(best.t)) { seen.add(best.t); rows.push({ ...best, typed: one.name, as: one.as ?? role.value(), box: el("input", { type: "checkbox", checked: best.sure }) }); }
        }
        const left = el("p", { className: "small from" }), go = button("", async () => {
            const chosen = rows.filter((one) => one.box.checked);
            if (data.list.length + chosen.length > data.most) return say("A list can have " + data.most + " companies.");
            if (await change([...data.list, ...chosen], "Added " + many(chosen.length, "company", "companies") + ".")) shut();
        }, "main");
        const count = () => { const n = rows.filter((one) => one.box.checked).length; go.textContent = "Add " + many(n, "Company", "Companies"); go.disabled = !n; left.textContent = rows.length > n ? many(rows.length - n, "match", "matches") + " not ticked, so left out." : ""; };
        rows.forEach((one) => one.box.addEventListener("change", count)); count();
        const unsure = rows.filter((one) => !one.sure);
        const item = (one) => el("li", {}, el("label", {}, one.box, face(one), el("span", { className: "grow" }, el("b", { textContent: one.n }), el("small", { textContent: one.sure ? one.t : "You wrote “" + one.typed + "”" }))), roleOf(one.n, one.as, (as) => { one.as = as; }));
        const sure = rows.filter((one) => one.sure);
        typing.hidden = true;
        const again = button("Edit Your List", () => { typing.hidden = false; result.replaceChildren(); text.focus(); });
        result.replaceChildren(...[
            sure.length ? [el("h3", { textContent: "Found" }), el("ul", { className: "found" }, sure.map(item))] : [],
            unsure.length ? [el("h3", { textContent: "Check These Matches" }), el("ul", { className: "found" }, unsure.map(item))] : [],
            missing.length ? [el("h3", { textContent: many(missing.length, "Name") + " We Can’t Watch" }), el("p", { textContent: missing.slice(0, 40).join(", ") + (missing.length > 40 ? " and " + (missing.length - 40) + " more" : "") + "." }), el("p", { className: "small", textContent: PRIVATE })] : [],
            there.length ? [el("p", { className: "small from", textContent: "On your list already: " + there.join(", ") + "." })] : [],
            [left, el("div", { className: "do" }, rows.length ? go : null, again)]].flat());
    };
    file.addEventListener("change", async () => { const one = file.files[0]; if (!one) return; if (one.size > 1e6 || /\.xlsx?$/i.test(one.name)) return say("Use a CSV file of up to 1 MB. In Excel: File, Save As, CSV."); text.value = await one.text(); file.value = ""; look(); });
    typing.append(text, el("div", { className: "files" }, button("Find Them", look, "main"), button("Choose a CSV File", () => file.click()), file), el("div", { className: "from" }, role.box), el("p", { className: "small", textContent: "Nothing is added before you say so. The file stays in your browser, and only the companies you add are saved." }));
    panel("Add a List", typing, result);
    text.focus();
});

/** The strip above the list, on a phone below it once emails are on: whether emails are on, and what can be done about it. */
function mails() {
    const low = matchMedia("(max-width:700px)").matches;
    if (low && data.emails) $("covers").after($("mail")); else $("filter").before($("mail"));
    $("mail").hidden = data.emails === null || !data.list.length;
    const words = { sent: "Sent. It has every serious warning on your list.", nothing: "Your list has no serious warning, so there is nothing to send.", off: "Emails are off." };
    const set = async (it, on) => { it.target.disabled = true; try { data.emails = (await ask("emails", { on })).emails; say(on ? "Emails are on." : "Emails are off."); } catch (error) { say(error.message); } mails(); };
    const now = async (it) => { it.target.disabled = true; try { const { said } = await ask("emails", { now: true }); say(words[said] ?? "It wasn’t sent: " + said); } catch (error) { say(error.message); } it.target.disabled = false; };
    $("mail").replaceChildren(el("p", {}, el("b", { textContent: data.emails ? "Emails are on" : "Get new warnings by email" }), el("small", { textContent: data.emails ? "To your account’s address, by 10 AM ET, only after a new serious warning" : "Next morning, only if there is one" })),
        ...(data.emails ? [button("Send One Now", now), button("Turn Off", (it) => set(it, false), "plain quiet")] : [button("Turn On", (it) => set(it, true))]));
}

function still() {
    const { found, bankrupt, inThem, cases } = data.before, share = Math.round(found / bankrupt * 100);
    $("proof").replaceChildren(el("h3", { textContent: "What We Catch and What We Miss" }), el("p", { textContent: "Of 100 companies that went bankrupt:" }), svg("split", [["in", 0, share], ["out", share, 100 - share]]),
        el("div", { className: "sides" }, el("div", {}, el("b", { textContent: share }), " gave a clear sign first"), el("div", {}, el("b", { textContent: 100 - share }), " did not")),
        el("p", { className: "small", textContent: "Clear signs: debt trouble, a stock exchange’s warning about its price or value, or losing cash while reporting late or wrong. From " + bankrupt + " bankruptcies, 2017 to 2024." }));
    const word = (text, ...meaning) => [el("dt", { textContent: text }), el("dd", {}, ...meaning)];
    $("know").replaceChildren(
        el("details", {}, el("summary", { textContent: "What These Words Mean" }), el("dl", {}, word("Serious", "In the past 12 months it told the SEC of debt trouble, a late or wrong report, an auditor that left, or a warning from its stock exchange."), word("34 of 100", "An example: how many of 100 companies went bankrupt within two years after a warning like the worst one of this company, counted from 2017 to 2024. It is no forecast for one company."), word("Worth a Look", "Large costs to close or cut something, a write-down of what it owns, or a business that lost cash in its last fiscal year."), word("No Warnings", "None of these in its filings. That is no promise that it is safe."), word("Not Checked", "We don’t have filings of this kind from it."))),
        el("details", {}, el("summary", { textContent: "How We Store Your List" }), el("p", { textContent: "The companies on your list, whether each is a customer or a supplier, and the day you added it. If emails are on, also your address and which warnings you know already. All of it is kept in your account at Cloudflare and goes when you remove it or delete your account. Other visitors can’t see your list, and the admin page doesn’t show it." })),
        el("details", {}, el("summary", { textContent: "What This Can’t Tell You" }), el("p", { textContent: PRIVATE + " It is not a credit rating and not advice. How often we see it coming comes from " + bankrupt + " bankruptcies in " + cases.toLocaleString("en-US") + " yearly looks at companies, 2017 to 2024, without banks. In " + Math.round(inThem / cases * 100) + " of 100 looks a company showed a clear sign, and most of those didn’t go bankrupt within two years. It reads only what companies tell the SEC, usually within four business days, by program and not by a person, so a notice can be missed or misread. It doesn’t know if a company pays its bills on time. Read the filing before you act on it." })));
}

matchMedia("(max-width:700px)").addEventListener("change", () => { if (data) mails(); });
addEventListener("hashchange", () => { if (data) draw(); });
try {
    data = await ask("list"); still(); draw();
    if (location.hash === "#emails") $("mail").scrollIntoView({ block: "center" });
} catch (error) { $("lead").textContent = error.message; }
</script></body></html>`;
