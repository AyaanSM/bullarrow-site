// What check_up.js sends at /admin/check-up: one file with its styles and its code. ONCE, FONT and MATH_HERE are filled in there and in admin.js.
// Names of funds and companies, and what a visitor typed, are set as text and never as HTML.
// No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Check-Up: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--muted:#555;--line:#dedede;--edge:#b3b3b3;--mark:#333;--bars:#bdbdbd;--soft:#ececec;--tint:#f2f2f2;--up:#08804f;--down:#cf2b2b;--watch:#96590a;--zone:rgba(207,43,43,.09);--on:#fff}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--edge:#5b6166;--mark:#e2e5e5;--bars:#6d7378;--soft:#2b2f33;--tint:#212427;--up:#4cc79b;--down:#f07b7b;--watch:#e0a94a;--zone:rgba(240,123,123,.13);--on:#111}
*{box-sizing:border-box}[hidden]{display:none!important}html{background:var(--page);-webkit-text-size-adjust:100%}
body{margin:0;color:var(--ink);font:400 15px/1.5 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1180px;margin:0 auto;padding:20px 20px 64px}p{margin:0}a{color:inherit;text-underline-offset:3px}
.top{align-items:baseline;display:flex;justify-content:space-between;gap:20px;font-size:13px}.top a:first-child{font-size:18px;font-weight:700;text-decoration:none;letter-spacing:-.01em}
h1{font-size:32px;line-height:1.18;letter-spacing:-.022em;margin:26px 0 0;text-wrap:balance;max-width:26em}h2{font-size:19px;line-height:1.3;font-weight:600;letter-spacing:-.01em;margin:0;text-wrap:balance}
.sub{color:var(--muted);margin-top:8px;max-width:74em;text-wrap:pretty}.note{color:var(--muted);font-size:14px;margin-top:4px;text-wrap:pretty}.small{color:var(--muted);font-size:13px}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}button{font:inherit;color:inherit;cursor:pointer}
.pills button{border:1px solid var(--line);border-radius:20px;padding:6px 15px;min-height:36px;background:none;font-size:14px;font-weight:500;color:var(--muted)}.pills button:hover{border-color:var(--edge)}.pills button[aria-pressed=true]{border-color:var(--ink);background:var(--tint);color:var(--ink)}
.typed{margin-top:14px;max-width:560px}.typed .one{display:grid;grid-template-columns:minmax(0,1fr) 150px 40px;gap:8px;margin-bottom:8px}input,select{font:inherit;color:inherit;background:var(--page);border:1px solid var(--edge);border-radius:10px;padding:8px 12px;min-height:44px;width:100%;min-width:0}.typed .gone,.typed .more{margin:0}.typed .gone{border:0;background:none;font-size:20px;color:var(--muted)}.typed .row{display:flex;align-items:center;gap:14px;margin-top:10px}
.typed .more{white-space:nowrap}.main{background:var(--ink);color:var(--on);border:0;border-radius:10px;padding:9px 18px;min-height:40px;font-weight:500;white-space:nowrap}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}

.strip{display:flex;gap:2px;margin-top:20px}.strip>span{min-width:0;height:80px;padding:10px;background:var(--soft);display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;font-size:13px;color:var(--muted);white-space:nowrap}.strip>.thin{padding:10px 1px;align-items:center}.strip .logo{width:26px;height:26px;background-color:#fff}.strip .none{background:var(--page)}.strip>span:first-child{border-radius:10px 0 0 10px}.strip>span:last-child{border-radius:0 10px 10px 0}.strip .big{background:var(--bars)}.strip .who{display:flex;align-items:center;gap:8px;color:#111;font-weight:500}:root[data-look=dark] .strip .who{color:#fff}.strip .big:first-child .who{color:var(--on)!important}.strip b{font-size:18px;font-weight:700;line-height:1.1;color:var(--ink)}.strip .thin b{font-size:13px}.strip .big b{color:#111}:root[data-look=dark] .strip .big b{color:#fff}.strip .big:first-child{background:var(--ink)}.strip .big:first-child b{color:var(--on)!important}.strip .else{background:none;border:1px solid var(--line)}
section{scroll-margin-top:72px;border:1px solid var(--line);border-radius:14px;padding:22px;min-width:0}.grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:8px}.w7{grid-column:span 7}.w5{grid-column:span 5}.w12{grid-column:span 12}.w6{grid-column:span 6}
.list{list-style:none;margin:14px 0 0;padding:0}.list li{border-top:1px solid var(--line)}
.head{display:grid;color:var(--muted);font-size:13px;margin-top:14px}.head>*{text-align:right}.head>:first-child{text-align:left}.head+.list{margin-top:4px}
.co>button,.co .still,.co-head{display:grid;grid-template-columns:28px minmax(0,1.25fr) minmax(0,1fr) 58px 62px;gap:0 12px;align-items:center;width:100%}.facts li{display:flex;justify-content:space-between;padding:9px 0}.facts+.note{margin-top:10px}.cost .phone b{font-weight:600}.co>button,.co .still{border:0;background:none;text-align:left;padding:7px 0;min-height:46px}
.logo{display:grid;place-items:center;font-size:13px;font-weight:600;color:var(--muted);width:28px;height:28px;border-radius:7px;object-fit:contain;background:var(--soft)}.co .name{font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.co .name small{display:block;font-weight:400;color:var(--muted);font-size:13px;overflow:hidden;text-overflow:ellipsis}
.co button .name>span:after{content:"";display:inline-block;width:6px;height:6px;border-right:1.5px solid var(--muted);border-bottom:1.5px solid var(--muted);transform:rotate(45deg);margin-left:8px;vertical-align:3px}.co button[aria-expanded=true] .name>span:after{transform:rotate(225deg);vertical-align:0}.co button:hover .name span{text-decoration:underline;text-underline-offset:3px}.bar{display:flex;gap:2px;height:12px}.bar{position:relative}.bar b{position:absolute;top:-3px;bottom:-3px;width:2px;margin-left:-2px;background:var(--ink);outline:1.5px solid var(--page)}.bar i{display:block;border-radius:0 3px 3px 0;min-width:2px}.bar i:not(:last-child){border-radius:0}.bar .own{background:var(--mark)}.bar .in{background:var(--bars)}
.num{text-align:right;font-weight:600}.num.weak{font-weight:400;color:var(--muted)}.split{padding:0 0 12px 40px;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px}.split span{color:var(--muted)}.split b{font-weight:600;color:var(--ink)}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px;color:var(--muted);margin-top:12px}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}.key .tick{width:2px;height:14px;border-radius:0;background:var(--ink);vertical-align:-2px}.key .own{background:var(--mark)}.key .in{background:var(--bars)}.key .up{background:var(--up)}.key .gone{background:var(--soft);border:1px solid var(--edge)}
.more{border:1px solid var(--line);border-radius:10px;background:none;padding:6px 14px;margin-top:10px;font-weight:500;min-height:36px;font-size:14px}.more:hover{border-color:var(--edge)}
.pl li{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 50px 58px;gap:0 12px;align-items:center;padding:9px 0;min-height:42px}.pl .bar i{background:var(--bars)}.pl.two li,.two.head{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 50px}.pl-head{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 50px 58px;gap:0 12px}
table{border-collapse:collapse;width:100%;margin-top:14px}th,td{padding:11px 14px;text-align:right;border-top:1px solid var(--line);vertical-align:top}thead th{border-top:0;font-size:13px;font-weight:400;color:var(--muted);padding-top:0;vertical-align:bottom}th:first-child,td:first-child{text-align:left;padding-left:0}td+td,th+th{border-left:1px solid var(--line)}th:last-child,td:last-child,td:nth-child(5){padding-right:0}td b{font-weight:600}td small{display:block;color:var(--muted);font-size:13px;line-height:1.45;max-width:46em}tfoot td{font-weight:600}
.was{border-top:1px solid var(--line);padding:13px 0}.key+.was{margin-top:12px}.was .line{display:flex;justify-content:space-between;gap:12px;align-items:baseline}.was b{font-weight:600}.stack{display:flex;gap:2px;margin:7px 0 6px}.stack span{height:30px;display:flex;align-items:center;padding-left:9px;font-size:13px;font-weight:500;white-space:nowrap;overflow:hidden}.stack span:first-child{border-radius:6px 0 0 6px}.stack span:last-child{border-radius:0 6px 6px 0}.stack .up{background:var(--up);color:var(--on)}.stack .be{background:var(--bars);color:#111}:root[data-look=dark] .stack .be{color:#fff}.stack .go{background:var(--soft);color:var(--ink)}
.tag{display:inline-block;background:var(--ink);color:var(--on);border-radius:6px;font-size:13px;font-weight:500;padding:0 7px;margin-left:6px}
.same{display:grid;gap:2px;margin-top:16px;font-size:14px}.same>*{min-height:40px;display:grid;place-items:center;border-radius:4px;min-width:0}.same button{border:0;padding:0;font-weight:500}.same button:hover,.same button[aria-pressed=true]{outline:2px solid var(--ink);outline-offset:-2px;box-shadow:none}.same button[aria-pressed=true]{outline-offset:1px}.both+.small,.same~.small{margin-top:10px}.both td,.both th{padding-top:8px;padding-bottom:8px}.same .n{font-weight:600;font-size:13px}.same .r{place-items:center start}.same .self{background:none;color:var(--muted)}
.pair button{border:0;background:none;width:100%;text-align:left;padding:8px 0;display:grid;grid-template-columns:minmax(0,1fr) 50px;gap:0 12px;align-items:center;min-height:44px}.pair button[aria-pressed=true]{font-weight:600;background:var(--tint);box-shadow:-8px 0 var(--tint),8px 0 var(--tint)}.pair .bar i{background:var(--mark)}.pair button>span:first-child:after{content:"";display:inline-block;width:6px;height:6px;border-right:1.5px solid var(--muted);border-bottom:1.5px solid var(--muted);transform:rotate(45deg);margin-left:8px;vertical-align:3px}
.chart{display:block;width:100%;height:auto;margin-top:8px;touch-action:pan-y;overflow:visible}.chart text{font-size:13px;fill:var(--muted)}.chart .g{stroke:var(--line)}.chart .m{stroke:var(--ink);stroke-width:2.25;fill:none;stroke-linejoin:round}.chart .o{stroke:var(--bars);stroke-width:2;fill:none;stroke-linejoin:round}.chart .z{fill:var(--zone)}.chart .c{stroke:var(--edge)}.chart .d{fill:var(--ink);stroke:var(--page);stroke-width:2}.chart .e{fill:var(--bars);stroke:var(--page);stroke-width:2}.chart .zt{fill:var(--down);font-weight:600}
.read{min-height:22px;margin-top:14px;font-size:14px;display:flex;flex-wrap:wrap;gap:0 16px}.read i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:4px;background:var(--ink)}.read .other i{background:var(--bars)}.read .other{color:var(--muted)}
.fall{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:32px;margin-top:4px}.fell li{display:grid;grid-template-columns:72px minmax(0,1fr) 54px;gap:0 10px;align-items:center;min-height:36px}.fell .bar i{background:var(--down)}.fell .bar .rose{background:var(--up)}.fell h3{font-size:14px;font-weight:600;margin:14px 0 0}.fell .list{margin-top:8px}
.from{margin-top:20px;color:var(--muted);font-size:13px;line-height:1.65}.from summary{cursor:pointer;color:var(--ink);font-weight:600;font-size:15px;padding:8px 0}.from p{margin-bottom:8px;max-width:78em}
#try .out:has(.mv){display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:0 36px;align-items:start}#try .out>.small{grid-column:1;margin-top:10px}#try .out>.mv{grid-column:2;grid-row:2/span 2;margin-top:14px}select{appearance:none;background-image:linear-gradient(45deg,transparent 50%,var(--muted) 50%),linear-gradient(-45deg,transparent 50%,var(--muted) 50%);background-position:right 19px center,right 14px center;background-size:5px 5px;background-repeat:no-repeat;padding-right:36px}.try{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) minmax(0,1fr) auto;gap:12px;align-items:end;margin-top:14px;max-width:none}.try label{font-size:13px;color:var(--muted);display:grid;gap:4px}.try input,.try select{font-size:15px;color:var(--ink)}.try .main{min-height:44px}.how{font-size:14px;color:var(--muted);margin-top:10px;max-width:62em}.how summary{cursor:pointer;color:var(--ink);font-weight:500;padding:6px 0}.phone{display:none}.parts{display:flex;margin-top:22px;border-bottom:1px solid var(--line)}.parts button{flex:1 1 0;min-width:0;display:flex;flex-direction:column;justify-content:flex-start;border:0;border-bottom:3px solid transparent;margin-bottom:-1px;background:none;text-align:left;padding:14px 16px 13px;border-radius:10px 10px 0 0}.parts button+button{border-left:1px solid var(--line)}.parts button:hover{background:var(--tint)}.parts button[aria-pressed=true]{border-bottom-color:var(--ink);background:var(--tint)}.parts button>*{display:block}.parts .what{font-size:14px;font-weight:500;color:var(--muted)}.parts [aria-pressed=true] .what{color:var(--ink);font-weight:600}.parts b{font-size:26px;line-height:1.2;letter-spacing:-.02em;font-weight:700}.parts .watch b,.say .watch{color:var(--watch)}.parts .good b,.say .good{color:var(--up)}.parts .rest{font-size:14px;line-height:1.4}.parts small{font-size:13px;color:var(--muted)}.parts em{display:block;font-style:normal;font-weight:600;color:var(--ink)}.parts .watch em{color:var(--watch)}.parts .good em{color:var(--up)}.say{display:none}.say:empty{display:none!important}.grid>section:not(.on){display:none!important}#past .each{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px;margin-top:6px}#past .was{border:0}#past.w7 .each{display:block}#past.w7 .was{border-top:1px solid var(--line)}#same.halves{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 36px;align-content:start}#same.halves>h2,#same.halves>.note{grid-column:1/-1}#same.halves>.detail{grid-column:2;grid-row:3/span 3}#same.halves>.small{grid-column:1}.mv{margin-top:22px}.mv h3{font-size:14px;font-weight:600;margin:0}.mv li{display:grid;grid-template-columns:28px minmax(0,1fr) minmax(0,1.4fr) 52px 52px;gap:0 12px;align-items:center;min-height:42px}.mv .bar i{background:var(--bars)}.mv .head{grid-template-columns:28px minmax(0,1fr) minmax(0,1.4fr) 52px 52px;gap:0 12px}.mv .head>:nth-child(2){text-align:left}.mv .head i{display:inline-block;width:2px;height:12px;background:var(--ink);margin-right:5px;vertical-align:-1px}.sum{font-weight:500;margin-top:16px}#try .out>.sum{grid-column:1/-1}.map{display:flex;gap:2px;height:160px;margin-top:16px;border-radius:10px;overflow:hidden;font-size:13px}.map>div{display:flex;flex-direction:column;gap:2px;min-width:0}.map span{min-height:0;min-width:0;background:var(--bars);color:#111;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-weight:600;line-height:1.1;overflow:hidden}:root[data-look=dark] .map span{color:#fff}.map .top{background:var(--ink);color:var(--on)!important}.map .rest{background:var(--soft);color:var(--ink)!important;font-weight:500}.map .rest b{font-size:18px}.map .low{flex-direction:row;gap:8px;font-weight:500;background:var(--page);border:1px solid var(--line);border-radius:0 0 10px 0;color:var(--muted)!important}.map span.who{background:none;color:inherit;font-weight:500;flex:none}.map .logo{width:24px;height:24px;background-color:#fff}.map .logo.tiny{width:18px;height:18px}#dated{margin-top:6px}#wait{margin-top:26px;color:var(--muted)}
@media(max-width:900px){.w7,.w5,.w6{grid-column:span 12}.fall{grid-template-columns:minmax(0,1fr);gap:8px}}
@media(max-width:640px){body{font-size:16px}main{padding:16px 16px 56px}h1{font-size:27px;margin-top:20px}h2{font-size:18px}section{padding:16px}.grid{gap:12px;margin-top:16px}.strip{display:flex;gap:2px;margin-top:20px}.strip>span{min-width:0;height:76px;padding:9px 10px;background:var(--soft);display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;font-size:13px;color:var(--muted);white-space:nowrap}.strip>span:first-child{border-radius:10px 0 0 10px;background:var(--ink);color:var(--on)}.strip>span:last-child{border-radius:0 10px 10px 0}.strip .big{background:var(--bars);color:#111}:root[data-look=dark] .strip .big{color:#fff}.strip .who{display:flex;align-items:center;gap:8px;color:#111;font-weight:500}:root[data-look=dark] .strip .who{color:#fff}.strip .big:first-child .who{color:var(--on)!important}.strip b{font-size:18px;font-weight:700;line-height:1.1;color:var(--ink)}.strip>span:first-child b,.strip .big b{color:inherit}.strip .else{background:none;border:1px solid var(--line)}
.pills{flex-wrap:nowrap;overflow-x:auto;margin:14px -16px 0;padding:0 16px 2px;scrollbar-width:none}.pills button{min-height:44px;white-space:nowrap}.more,.main{min-height:44px}
.co>button,.co .still,.co-head{grid-template-columns:28px minmax(0,1fr) 46px 60px;gap:0 8px}.co .bar{grid-column:2/-1;grid-row:2;height:6px;margin-top:5px}.co-head .b,.pl-head .b{display:none}.pl li,.pl-head,.pl.two li,.two.head{grid-template-columns:minmax(0,1fr) 50px 60px;gap:0 10px}.pl.two li,.two.head{grid-template-columns:minmax(0,1fr) 50px}.pl .bar{grid-column:1/-1;grid-row:2;height:5px;margin-top:4px}
.try{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.show,.from-it{grid-column:1/-1}#try .out:has(.mv){display:block}#try .out>.mv{margin-top:22px}.try input,.try select{font-size:16px}.typed .one{grid-template-columns:minmax(0,1fr) 116px 40px}.typed .row{flex-wrap:wrap}#hint{flex-basis:100%}.parts{position:sticky;top:0;z-index:2;background:var(--page);margin:14px -16px 0;padding:0 8px}.parts button{flex:1 1 auto;text-align:center;padding:8px 2px 7px;border-radius:0}.parts button+button{border-left:0}.parts .what{font-size:13px}.parts b{font-size:18px}.parts .rest,.parts small{display:none}.say{display:block;margin-top:12px;font-size:15px;line-height:1.4}.say b{font-weight:600}.say span{color:var(--muted);display:inline-block}#past .each{display:block}#past .was{border-top:1px solid var(--line)}#same.halves{display:block}.mv li{grid-template-columns:28px minmax(0,1fr) 50px 50px;padding:7px 0}.mv .head{grid-template-columns:28px minmax(0,1fr) 50px 50px}.mv .head .b{display:none}.mv .bar{grid-column:2/-1;grid-row:2;height:5px;margin-top:4px}.grid{margin-top:12px}#try thead{display:none}#try tr{display:grid;grid-template-columns:auto auto 1fr;gap:2px 8px;border-top:1px solid var(--line);padding:9px 0}#try td{border:0;padding:0;text-align:left}#try td:first-child{grid-column:1/-1;font-size:14px;color:var(--muted)}#try td:nth-child(3):before{content:"→ "}#try td:last-child{text-align:right}.wide{display:none}.phone{display:revert}.cost thead{display:none}.cost tr{display:grid;grid-template-columns:auto 1fr;border-top:1px solid var(--line);padding:11px 0;gap:0 12px}.cost td{border:0;padding:0}.cost td+td{border:0}.cost td.name{grid-column:1/-1;margin-bottom:4px}.cost tr{align-items:baseline}.cost td.name b{font-weight:600}.cost td.fig{display:none}.cost .phone{display:block}.split{padding-left:38px}.stack span{padding-left:7px}.pair .bar{grid-column:1/-1;grid-row:2;height:5px;margin-top:4px}}
</style><script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script></head><body><main>
<nav class="top"><a href="/">BullArrow</a><a href="/admin">Admin</a></nav>
<h1 id="answer">Fund and Portfolio Check-Up</h1><p class="sub" id="about">What you really own, what it costs, and how far it fell.</p><p class="small" id="dated"></p>
<div class="pills" id="whose" role="group" aria-label="What to check"></div>
<form class="typed" id="typed" hidden><div id="rows"></div><datalist id="found"></datalist><div class="row"><button class="main">Check</button><button class="more" type="button" id="add">Add a Row</button><span class="small" id="hint"></span></div></form>
<p id="wait" role="status">One moment…</p><div id="shown" hidden></div>
</main>
<script nonce="ONCE" type="module">
MATH_HERE
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const { data, css, ...rest } = about, one = Object.assign(document.createElement(tag), rest); for (const [name, value] of Object.entries(css ?? {})) one.style.setProperty(name, value); Object.assign(one.dataset, data); one.append(...inside.flat().filter((it) => it !== null && it !== undefined && it !== false)); return one; };
const svg = (tag, about = {}, text) => { const one = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [name, value] of Object.entries(about)) one.setAttribute(name, value); if (text !== undefined) one.textContent = text; return one; };
const money = (value) => "$" + Math.round(value).toLocaleString("en-US");
const about = (value) => money(value >= 1000 ? Math.round(value / 10) * 10 : value);
const percent = (share, digits = 0) => { const text = (Math.abs(share) * 100).toFixed(digits); return (share < 0 && Number(text) ? "−" : "") + text + "%"; };
const fine = (share) => (share > 0 && share < 0.0005 ? "<0.1%" : percent(share, share < 0.0995 ? 1 : 0));
const dayOf = (text) => new Date(text + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const count = (many, one, more = one + "s") => many.toLocaleString("en-US") + " " + (many === 1 ? one : more);
const and = (list) => (list.length < 3 ? list.join(" and ") : list.slice(0, -1).join(", ") + " and " + list.at(-1));
const fileName = (ticker) => ticker.replace(/[^A-Za-z0-9.-]/g, "_");
const regions = new Intl.DisplayNames("en", { type: "region" });
const NAMES = { HK: "Hong Kong", US: "United States", GB: "United Kingdom", CN: "China", MO: "Macau" };
const countryOf = (code) => { try { return NAMES[code] ?? (/^[A-Z]{2}$/.test(code) ? regions.of(code) : code); } catch { return code; } };
async function ask(path) {
    const answer = await fetch(path).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); }
    const found = await answer?.json().catch(() => null);
    if (!answer?.ok) throw new Error(found?.error ?? "That didn't load. Check your connection and try again.");
    return found;
}
const inParts = async (names, load) => { const out = {}; for (let at = 0; at < names.length; at += 60) Object.assign(out, await load(names.slice(at, at + 60).join(","))); return out; };

/** {ticker: [price, today's change, name]}, as pricesNow() in site.js: the newest ones, or else those of the site's files, which hold a few companies each. */
async function pricesOf(names) {
    const newest = await inParts(names, (some) => ask("/live/prices-of?names=" + encodeURIComponent(some))).catch(() => null);
    if (newest) return newest;
    const shard = (name) => [...name].reduce((number, letter) => (number * 31 + letter.charCodeAt(0)) % 65521, 0) % 256;
    return Object.assign({}, ...await Promise.all([...new Set(names.map(shard))].map((number) => ask("/live/prices-" + number + ".json").catch(() => ({})))));
}

// ---------------------------------------------------------------- what to check

const EXAMPLE = [["VOO", 30000], ["FCNTX", 22000], ["QQQ", 14000], ["VXUS", 9000], ["BND", 9000], ["NVDA", 7000], ["AAPL", 5000], ["KO", 4000]].map(([ticker, value]) => ({ ticker, value }));
const saved = (() => { try { const found = JSON.parse(localStorage.getItem("offherd:portfolio")); return Array.isArray(found?.lots) && found.lots.length ? found : null; } catch { return null; } })();
const books = saved ? (saved.names ?? ["My Portfolio"]).map((name, at) => ({ name, lots: saved.lots.filter((lot) => (lot.in ?? 0) === at) })).filter((book) => book.lots.length) : [];
const choices = [...books, ...(books.length > 1 ? [{ name: "All Together", lots: saved.lots }] : []), { name: "Example", example: true }, { name: "Type Your Own", type: true }];
let open = 0, latest = 0;

$("whose").append(...choices.map((choice, at) => { const one = el("button", { type: "button", textContent: choice.name }); one.addEventListener("click", () => pick(at)); return one; }));
const kept = (() => { try { return sessionStorage.getItem("check-up") ?? ""; } catch { return ""; } })();
// Each fund or stock has a row. A list that is pasted into one fills as many as it has, and a name brings up what fits
const HINT = "Dollars, or percent for all. One fund alone works too, and a list can be pasted in.";
let named = null;
const words = () => [...$("rows").children].map((row) => [...row.querySelectorAll("input")].map((one) => one.value.trim()).filter(Boolean).join(" ")).filter(Boolean).join("\n");
const suggest = async (text) => {
    named ??= ask("/admin/check-up/names").catch(() => { named = null; return {}; });
    const asked = text.trim().toLowerCase(), all = asked ? Object.entries(await named) : [];
    const fits = [...all.filter(([ticker]) => ticker.toLowerCase().startsWith(asked)).sort((a, b) => a[0].length - b[0].length), ...all.filter(([ticker, name]) => !ticker.toLowerCase().startsWith(asked) && name.toLowerCase().includes(asked))];
    $("found").replaceChildren(...fits.slice(0, 8).map(([ticker, name]) => el("option", { value: ticker, label: ticker + " " + name })));
};
function finder(about) {
    const one = el("input", { autocomplete: "off", spellcheck: false, ...about });
    one.setAttribute("list", "found");
    one.addEventListener("input", () => suggest(one.value));
    one.addEventListener("focus", () => suggest(one.value));
    return one;
}
function addRow(ticker = "", amount = "") {
    const name = finder({ value: ticker, placeholder: "Fund or stock", ariaLabel: "Fund or stock" }), gone = el("button", { type: "button", className: "gone", ariaLabel: "Remove this row", textContent: "×" }), row = el("div", { className: "one" }, name, el("input", { value: amount, placeholder: "Amount", ariaLabel: "Amount in dollars or percent", inputMode: "decimal", autocomplete: "off" }), gone);
    gone.addEventListener("click", () => { row.remove(); if (!$("rows").children.length) addRow(); });
    name.addEventListener("paste", (event) => {
        const text = event.clipboardData.getData("text");
        if (!/\n|\d/.test(text)) return;
        event.preventDefault(); fill(text, row);
    });
    $("rows").append(row);
    return name;
}
function fill(text, instead) {
    instead?.remove();
    for (const part of text.replace(/(\d),(?=\d{3}(\D|$))/g, "$1").split(/[\n;,]+/)) { const [, ticker, amount] = part.trim().match(/^(\S+?)[\s:=]+(.*)$/) ?? [null, part.trim(), ""]; if (ticker) addRow(ticker, /^\d+$/.test(amount) ? Number(amount).toLocaleString("en-US") : amount); }
    if (!$("rows").children.length) addRow();
}
fill(kept);
$("hint").textContent = HINT;
$("whose").append(el("button", { type: "button", id: "change", hidden: true, textContent: "Edit" }));
$("change").addEventListener("click", () => { $("typed").hidden = false; $("change").hidden = true; });
$("add").addEventListener("click", () => addRow().focus());
$("typed").addEventListener("submit", (event) => { event.preventDefault(); try { sessionStorage.setItem("check-up", words()); } catch { /* it's only for the next visit */ } check(); });

function pick(at) {
    open = at;
    [...$("whose").children].slice(0, choices.length).forEach((one, n) => one.setAttribute("aria-pressed", n === at));
    $("typed").hidden = !choices[at].type; $("change").hidden = true;
    if (choices[at].type && !words()) { latest += 1; $("shown").hidden = $("wait").hidden = true; $("dated").textContent = ""; $("answer").textContent = "Check Any Funds and Stocks"; $("about").textContent = "What you hold, or what you are thinking about."; $("rows").querySelector("input").focus(); return; }
    check();
}

async function knownOf(names) {
    const known = { funds: {}, stocks: {}, renamed: {}, unknown: [], names: {}, cheap: {} };
    for (let at = 0; at === 0 || at < names.length; at += 60) { const part = await ask("/admin/check-up/of?names=" + encodeURIComponent(names.slice(at, at + 60).join(",") || "VOO")); for (const [name, value] of Object.entries(part)) if (name === "unknown") known.unknown.push(...value); else Object.assign(known[name], value); }
    for (const fund of Object.values(known.funds)) fund.countries = Object.fromEntries(Object.entries(fund.countries).map(([code, share]) => [countryOf(code), share]));
    return known;
}
async function closesOf(holdings, known) {
    const stocks = holdings.filter((one) => !one.own && known.stocks[one.ticker]).map((one) => fileName(one.ticker));
    return stocks.length ? inParts(stocks, (some) => ask("/closes-of?names=" + encodeURIComponent(some))).catch(() => ({})) : {};
}

async function check() {
    const mine = ++latest, choice = choices[open], ours = () => mine === latest;
    $("wait").hidden = false; $("wait").textContent = "One moment…"; $("shown").style.opacity = ".45";
    try {
        about_ ??= await ask("/admin/check-up/about");
        let left = [], holdings, inPercent = false;
        if (choice.type) {
            const typed = readTyped(words());
            $("hint").textContent = typed.wrong.length ? "Left out: " + typed.wrong.slice(0, 3).join("; ") + ". Each needs a ticker and an amount." : HINT;
            holdings = typed.holdings; inPercent = words().includes("%");
            if (inPercent) { const all = sum(holdings.map((one) => one.value)); holdings = holdings.map((one) => ({ ...one, value: one.value / all * 10000 })); }
        } else if (choice.example) holdings = EXAMPLE.map((one) => ({ ...one }));
        else {
            const names = [...new Set(choice.lots.filter((lot) => !lot.name).map((lot) => lot.ticker))], found = await pricesOf(names);
            ({ holdings, left } = valued(choice.lots, Object.fromEntries(Object.entries(found).map(([ticker, one]) => [ticker, one[0]]))));
        }
        const names = [...new Set(holdings.filter((one) => !one.own).map((one) => one.ticker))];
        if (!holdings.length) throw new Error(left.length ? "None of these have a price here: " + left.join(", ") + "." : "Type at least one fund or stock with an amount.");
        const known = await knownOf(names);
        const together = new Map(); // two share classes of a fund are one
        for (const one of holdings) {
            if (!one.own && known.unknown.includes(one.ticker)) { left.push(one.ticker); continue; }
            const ticker = one.own ? one.ticker : known.renamed[one.ticker] ?? one.ticker, key = (one.own ? "own " : "") + ticker, before = together.get(key);
            if (before) before.value += one.value; else together.set(key, { ...one, ticker, asked: one.ticker });
        }
        holdings = [...together.values()];
        if (!holdings.length) throw new Error("We don't have figures for " + and(left) + ".");
        const closes = await closesOf(holdings, known);
        if (!ours()) return;
        draw({ choice, holdings, known, closes, left, inPercent });
        $("wait").hidden = true; $("shown").hidden = false;
        if (choice.type) { $("typed").hidden = true; $("change").hidden = false; }
    } catch (error) { if (ours()) { $("wait").textContent = error.message; $("shown").hidden = true; } } finally { if (ours()) $("shown").style.opacity = ""; }
}
let about_ = null;

// ---------------------------------------------------------------- the parts of the page

const block = (id, width, title, note, ...inside) => el("section", { id, className: width }, el("h2", { textContent: title }), note ? el("p", { className: "note" }, note) : null, ...inside.flat().filter(Boolean));
const bar = (...parts) => el("span", { className: "bar" }, ...parts.filter(([, share]) => share > 0).map(([name, share]) => el("i", { className: name, css: { width: (share * 100).toFixed(2) + "%" } })));
const marked = (one, at) => { if (at) one.append(el("b", { css: { left: (at * 100).toFixed(1) + "%" } })); return one; }; // a line where the S&P 500 is
const fold = (list, few, words) => {
    if (list.children.length <= few) return null;
    const rest = [...list.children].slice(few), press = el("button", { type: "button", className: "more", textContent: words });
    rest.forEach((one) => { one.hidden = true; });
    press.addEventListener("click", () => { rest.forEach((one) => { one.hidden = false; }); press.remove(); });
    return press;
};
const isPhone = () => matchMedia("(max-width: 640px)").matches;

function logoOf(one) {
    const letter = () => el("span", { className: "logo none", ariaHidden: "true", textContent: one.name.slice(0, 1).toUpperCase() });
    if (!one.ticker) return letter();
    const logo = el("img", { className: "logo", src: "/logos/" + encodeURIComponent(fileName(one.ticker)) + ".webp", alt: "" });
    logo.addEventListener("error", () => logo.replaceWith(letter()));
    return logo;
}

function ownBlock(companies, market, funds, known, single) {
    const business = single ? new Map(Object.values(known.names).map((one) => [one[1], one[2]])) : null; // one fund alone: the kind of business instead of where it sits
    const theirs = new Map(market.map((one) => [one.key, one.share])), shown = companies.slice(0, 25), most = Math.max(0.0001, ...shown.map((one) => Math.max(one.share, theirs.get(one.key) ?? 0)));
    const row = (one) => {
        const where = [...(one.direct ? [["Directly", one.direct]] : []), ...one.through], split = el("div", { className: "split", hidden: true }, ...where.map(([name, share]) => el("span", {}, name + " ", el("b", { textContent: fine(share) }))));
        const said = one.direct && one.through.length ? "Directly and in " + count(one.through.length, "fund") : one.direct ? "Directly" : one.through.length > 1 ? "In " + count(one.through.length, "fund") : "In " + one.through[0][0];
        const press = el(single ? "div" : "button", single ? { className: "still" } : { type: "button", ariaExpanded: "false" }, logoOf(one), el("span", { className: "name" }, el("span", { textContent: one.name }), el("small", { textContent: single ? business.get(one.ticker) ?? "" : said })), marked(bar(["own", one.direct / most], ["in", (one.share - one.direct) / most]), (theirs.get(one.key) ?? 0) / most), el("span", { className: "num", textContent: fine(one.share) }), el("span", { className: "num weak", textContent: theirs.has(one.key) ? fine(theirs.get(one.key)) : "–" }));
        if (!single) press.addEventListener("click", () => { split.hidden = !split.hidden; press.ariaExpanded = String(!split.hidden); });
        return el("li", { className: "co" }, press, split);
    };
    const list = el("ul", { className: "list" }, ...shown.map(row));
    return block("own", "w7", single ? "The Largest Companies in It" : "The Companies Behind Your Money", single ? "Next to their share of the S&P 500." : funds ? "Your own shares and those inside your funds, added up. Press a company to see which funds hold it." : "Next to their share of the S&P 500.",
        el("p", { className: "key" }, ...(companies.some((one) => one.direct) ? [el("span", {}, el("i", { className: "own" }), "Held directly")] : []), funds ? el("span", {}, el("i", { className: "in" }), single ? "In the fund" : "Inside your funds") : "", el("span", {}, el("i", { className: "tick" }), "S&P 500")),
        el("div", { className: "head co-head" }, el("span"), el("span", { textContent: "Company", css: { "text-align": "left" } }), el("span", { className: "b" }), el("span", { textContent: single ? "Fund" : "You" }), el("span", { textContent: "S&P 500" })), list, fold(list, isPhone() ? 8 : 10, "Show " + shown.length + " Companies"));
}

/** All the money as one strip: the largest companies, all others, and what isn't in stocks. */
function stripOf(companies, places) {
    if (!companies.length) return null;
    if (isPhone()) return mapOf(companies, places);
    const wide = Math.min(innerWidth - 40, 1140), least = 41 / wide, shown = companies.filter((one) => one.share >= least).slice(0, 8), rest = Math.max(places.inStocks - sum(shown.map((one) => one.share)), 0), other = 1 - places.inStocks;
    if (!shown.length) return null;
    const piece = (look, name, share, inside) => el("span", { className: look, title: name + ": " + fine(share), css: { flex: (share * 100).toFixed(2) + " 1 0" } }, inside, el("b", { textContent: fine(share) }));
    const word = (name, share, short) => el("span", { textContent: share * wide >= name.length * 6.4 + 20 ? name : short });
    return el("div", { className: "strip", role: "img", ariaLabel: "All of the money: " + shown.map((one) => one.name + " " + fine(one.share)).join(", ") }, ...shown.map((one) => piece(one.share * wide < 66 ? "big thin" : "big", one.name, one.share, el("span", { className: "who" }, logoOf(one), one.share * wide >= one.name.length * 7.5 + 58 ? one.name : null))), rest > 0.02 ? piece("", "All other companies", rest, word("All other companies", rest, "Others")) : null, other > 0.02 ? piece(other * wide < 64 ? "else thin" : "else", "Not in stocks", other, word("Not in stocks", other, "Else")) : null);
}

// On a phone: the same money as an area, the two largest companies first
function mapOf(companies, places) {
    const wide = innerWidth - 32, high = 160, cells = [], put = (list) => { const share = sum(list.map((one) => one.share)); if (list.length && share * wide >= 34) cells.push([share, list.filter((one) => one.share / share * high >= 38)]); };
    put(companies.slice(0, 2)); if (cells.length) put(companies.slice(2, 5));
    if (!cells.length) return null;
    const shown = cells.flatMap(([, list]) => list), rest = Math.max(places.inStocks - sum(shown.map((one) => one.share)), 0), other = 1 - places.inStocks, left = rest + other, grow = (share) => ({ flex: (share * 100).toFixed(2) + " 1 0" });
    return el("div", { className: "map", role: "img", ariaLabel: "All of the money: " + shown.map((one) => one.name + " " + fine(one.share)).join(", ") },
        ...cells.map(([, list], at) => el("div", { css: grow(sum(list.map((one) => one.share))) }, ...list.map((one, place) => { const logo = logoOf(one); if (one.share / sum(list.map((it) => it.share)) * high < 50) logo.classList.add("tiny"); return el("span", { className: at || place ? "" : "top", css: grow(one.share) }, logo, one.share / sum(list.map((it) => it.share)) * high >= 76 && sum(list.map((it) => it.share)) * wide >= one.name.length * 7.6 + 8 ? el("span", { className: "who", textContent: one.name }) : null, fine(one.share)); }))),
        left > 0.02 ? el("div", { css: grow(left) }, rest > 0.02 ? el("span", { className: "rest", css: grow(rest) }, "All other companies", el("b", { textContent: fine(rest) })) : null, other > 0.02 ? el("span", { className: "low", css: { flex: (other * 100).toFixed(2) + " 0 22px" } }, "Not in stocks", el("b", { textContent: fine(other) })) : null) : null);
}

function whereBlock(places, market, single, holdings, known) {
    const blindTo = (what) => holdings.filter((one) => { const fund = !one.own && known.funds[one.ticker]; return fund && fund.kinds.Stocks > 0.02 && sum(Object.values(fund[what] ?? {})) < 0.5; }).map((one) => one.asked);
    const box = block("where", places.sectors.length ? "w5" : "w12", "", null), title = box.querySelector("h2"), body = el("div"), TABS = { Sectors: "sectors", Countries: "countries", "Asset Types": "kinds" };
    const draw = (name) => {
        const unknown = places.unknown[TABS[name]] ?? 0, parts = places[TABS[name]].map(([one, share]) => [one, share * (1 - unknown)]), theirs = Object.fromEntries(market[TABS[name]].map(([one, share]) => [one, share * (1 - (market.unknown[TABS[name]] ?? 0))])), against = name === "Sectors", most = Math.max(parts[0]?.[1] ?? 1, ...(against ? Object.values(theirs) : [])), few = parts.slice(0, name === "Countries" ? 8 : 11), rest = 1 - unknown - sum(few.map(([, share]) => share));
        if (rest >= 0.005 && name === "Countries") few.push(["Other Countries", rest]);
        const blind = name === "Asset Types" ? [] : blindTo(TABS[name]);
        const lost = "Not Known" + (blind.length ? ": " + blind.slice(0, 2).join(", ") + (blind.length > 2 ? "…" : "") : "");
        theirs[lost] = market.unknown[TABS[name]] ?? 0;
        if (unknown >= 0.005) few.push([lost, unknown]);
        const gap = against && parts.length ? parts.map(([one, share]) => [one, share - (theirs[one] ?? 0)]).sort((a, b) => b[1] - a[1])[0] : null;
        // The largest sector is no news when the market holds even more of it: then the one furthest above the market leads
        const led = gap && gap[1] >= 0.02 && parts[0][1] <= (theirs[parts[0][0]] ?? 0), lead = led ? parts.find(([one]) => one === gap[0]) : parts[0];
        title.textContent = parts.length ? percent(lead[1]) + (name === "Asset Types" ? " Is in " : (single ? " of Its Stocks " : " of Your Stocks ") + (against ? "Are in " : "Are from ")) + (name === "Countries" ? parts[0][0].replace(/^(United|Netherlands|Philippines)/, "the $1") : lead[0]) + (led ? ", the S&P 500 Has " + fine(theirs[gap[0]] ?? 0) : "") : "Not Known";
        const note = led ? "Furthest above the market. The largest sector, " + parts[0][0] + ", is no larger than the market's." : against ? (gap && gap[1] >= 0.02 ? gap[0] + " is " + (unknown >= 0.005 ? "at least " : "") + percent(gap[1]).replace("%", " points") + " above the S&P 500, more than any other sector." + (unknown >= 0.005 && blind.length ? " " + and(blind.slice(0, 2)) + " shows no sectors, so it can be more." : "") : "No sector is far above the S&P 500.") : name === "Countries" ? "By where each company is based, not where it sells." : "What all of it is made of, inside funds too.";
        const line = (one, share) => el("li", {}, el("span", { textContent: one }), marked(bar(["", share / most]), against && (theirs[one] ?? 0) / most), el("span", { className: "num", textContent: fine(share) }), against ? el("span", { className: "num weak", textContent: fine(theirs[one] ?? 0) }) : null);
        const list = el("ul", { className: "list pl" + (against ? "" : " two") }, ...few.map(([one, share]) => line(one, share)));
        body.replaceChildren(...[el("p", { className: "note", textContent: note }), el("div", { className: "head pl-head" + (against ? "" : " two") }, el("span", { textContent: name === "Asset Types" ? "Type" : name === "Sectors" ? "Sector" : "Country" }), el("span", { className: "b" }), el("span", { textContent: single ? "Fund" : "You" }), against ? el("span", { textContent: "S&P 500" }) : null), list, fold(list, isPhone() ? 6 : 12, "Show All " + few.length)].filter(Boolean));
        [...pills.children].forEach((one) => one.setAttribute("aria-pressed", one.textContent === name));
    };
    const pills = el("div", { className: "pills", role: "group", ariaLabel: "Show by" }, ...Object.keys(TABS).filter((name) => places.sectors.length || name === "Asset Types").map((name) => { const one = el("button", { type: "button", textContent: name }); one.addEventListener("click", () => draw(name)); return one; }));
    pills.style.margin = "12px 0"; pills.style.padding = "0";
    box.append(pills, body);
    draw(places.sectors.length ? "Sectors" : "Asset Types");
    return box;
}

function costBlock(costs, market, inPercent) {
    const typical = market.median;
    if (!costs.rows.length) return null;
    const rows = costs.rows.map((row) => {
        const like = row.like && (row.like.rest ? percent(row.like.share) + " of it is the same as " + row.like.ticker + ", which costs " + percent(row.like.fee, 2) + ". So you pay about " + percent(row.like.rest, 1) + " a year for the part that differs." : row.like.share >= 0.9 ? percent(row.like.share) + " the same as " + row.like.ticker + ", which costs " + percent(row.like.fee, 2) + "." : null);
        return el("tr", {}, el("td", { className: "name" }, el("b", { textContent: row.asked }), " " + row.name, like ? el("small", { textContent: like }) : null), el("td", { className: "fig", textContent: money(row.value) }), el("td", { className: "fig", textContent: row.fee === null ? "Not known" : percent(row.fee, 2) }), el("td", { className: "fig" }, el("b", { textContent: row.year === null ? "–" : row.year < 10 ? "$" + row.year.toFixed(2) : money(row.year) })), el("td", { className: "fig", textContent: row.long === null ? "–" : about(row.long) }),
            el("td", { className: "phone small", css: { "text-align": "left" }, textContent: row.fee === null ? "Fee not known" : percent(row.fee, 2) + " on " + money(row.value) }), el("td", { className: "phone", css: { "text-align": "right" } }, el("b", { textContent: row.year === null ? "–" : row.year < 10 ? "$" + row.year.toFixed(2) : money(row.year) }), " a year", el("span", { className: "small", css: { display: "block" }, textContent: row.long === null ? "" : about(row.long) + " in 20 years" })));
    });
    const top = costs.rows[0], share = top.year / costs.year, part = top.value / costs.value, table = el("table", { className: "cost" }, el("thead", {}, el("tr", {}, ...["Fund", inPercent ? "Of $10,000" : "You Have", "Yearly Fee", "Cost a Year", "Cost in 20 Years"].map((text) => el("th", { scope: "col", textContent: text })))), el("tbody", {}, ...rows));
    if (costs.rows.length === 1) { // one fund: a short list beside what became of others
        const like = top.like && el("p", { className: "note" }, rows[0].querySelector("small")?.textContent ?? "");
        return block("cost", "w5", "This Fund Takes " + money(costs.year) + " a Year, About " + about(costs.long) + " in 20 Years", "No bill shows it. The 20 years count the growth lost as well, at 7% a year.",
            el("ul", { className: "list facts" }, ...[[inPercent ? "Counted for" : "You Have", money(top.value)], ["Yearly Fee", percent(top.fee, 2)], ["Typical US Fund", percent(typical, 2)], ["Cost a Year", money(top.year)], ["Cost in 20 Years", about(top.long)]].map(([name, value]) => el("li", {}, el("span", { textContent: name }), el("b", { textContent: value })))), like);
    }
    const body = table.tBodies[0], more = isPhone() ? fold(body, 6, "Show All " + rows.length + " Funds") : null;
    return block("cost", "w12", (costs.rows.length > 1 ? "Your Funds Take " : "This Fund Takes ") + money(costs.year) + " a Year, About " + about(costs.long) + " in 20 Years",
        (costs.rows.length > 1 && share >= part + 0.15 ? top.asked + " takes " + percent(share) + " of that with " + percent(part) + " of your fund money. " : "") + "No bill shows it. The 20 years count the growth lost as well, at 7% a year.", table, more);
}

function pastBlock(groups, past, wide) {
    const mine = groups.filter((group) => group.mine.length), all = sum(groups.map((group) => group.all));
    const line = (group) => el("div", { className: "was" }, el("div", { className: "line" }, el("span", {}, el("b", { textContent: group.name }), ...group.mine.slice(0, 4).map((name) => el("span", { className: "tag", textContent: name })), group.mine.length > 4 ? el("span", { className: "small", textContent: " and " + (group.mine.length - 4) + " more" }) : null)),
        el("div", { className: "stack", role: "img", ariaLabel: [["beat their index", "ahead"], ["fell behind", "behind"], ["are gone", "gone"]].map(([words, key]) => percent(group.shares[key]) + " " + words).join(", ") }, ...[["up", "ahead"], ["be", "behind"], ["go", "gone"]].map(([look, key]) => el("span", { className: look, css: { width: (group.shares[key] * 100).toFixed(1) + "%" }, textContent: Math.round(group.shares[key] * 100) }))),
        el("span", { className: "small", textContent: count(group.all, "fund") + ". Middle one of those left: −" + (Math.abs(group.gap) * 100).toFixed(1) + " points a year" }));
    return block("past", wide, "About One Fund in Five Beat Its Index",
        "What became of " + all.toLocaleString("en-US") + " stock funds, " + past.from + " to " + past.to + ". Cheaper ones beat it only a little more often, but trailed by less, and far fewer were merged or closed.",
        el("p", { className: "key" }, ...[["up", "Beat its index"], ["in", "Fell behind"], ["gone", "Merged or closed"]].map(([look, words]) => el("span", {}, el("i", { className: look }), words)), el("span", { textContent: "Per 100 funds" })), el("div", { className: "each" }, ...groups.map(line)),
        el("p", { className: "small", textContent: "Index funds are counted too and trail by about their fee. This doesn't say what your fund will do." + (mine.length ? "" : " None of your funds is in these groups.") }));
}

function sameBlock(found, known, wide, all) {
    const { funds, pairs: list } = found, out = all.filter((name) => !funds.includes(name)), others = out.length;
    if (!list.length) return null;
    const most = list[0][2], half = list.filter(([, , share]) => share >= 0.5).length, title = most < 0.05 ? "Your Funds Have Little in Common" : list[0][0] + " and " + list[0][1] + " Are " + percent(most) + " the Same";
    const shown = funds.slice(0, 6), dark = (share) => share >= 0.5, of = new Map(list.flatMap(([a, b, share]) => [[a + " " + b, share], [b + " " + a, share]])), presses = [], detail = el("div", { className: "detail" });
    const pair = (a, b) => { // what two funds share, company by company
        const theirs = new Map(pairs(known.funds[b].held)), both = pairs(known.funds[a].held).filter(([id]) => theirs.has(id)).map(([id, share]) => [known.names[id][0], share, theirs.get(id)]).sort((one, other) => Math.min(other[1], other[2]) - Math.min(one[1], one[2]));
        presses.forEach(([one, x, y]) => { one.ariaPressed = String((x === a && y === b) || (x === b && y === a)); });
        detail.replaceChildren(both.length ? el("table", { className: "both" }, el("thead", {}, el("tr", {}, el("th", { scope: "col", textContent: "Largest They Share" }), el("th", { scope: "col", textContent: "In " + a }), el("th", { scope: "col", textContent: "In " + b }))), el("tbody", {}, ...both.slice(0, 5).map(([name, one, other]) => el("tr", {}, el("td", { textContent: name }), el("td", { textContent: fine(one) }), el("td", { textContent: fine(other) }))))) : el("p", { className: "note", textContent: a + " and " + b + " share no company that we know of." }));
    };
    const press = (one, a, b) => { presses.push([one, a, b]); one.addEventListener("click", () => pair(a, b)); return one; };
    const grid = el("div", { className: "same wide", css: { "grid-template-columns": "64px repeat(" + (shown.length - 1) + ", minmax(0, 1fr))" } }, el("span"), ...shown.slice(0, -1).map((name) => el("span", { className: "n", textContent: name })), ...shown.slice(1).flatMap((name, row) => [el("span", { className: "n r", textContent: name }), ...shown.slice(0, -1).map((next, column) => { const share = of.get(name + " " + next); return column > row ? el("span", { className: "self" }) : press(el("button", { type: "button", ariaLabel: name + " and " + next + ": " + percent(share), textContent: percent(share), css: { background: "color-mix(in srgb, var(--ink) " + Math.round(dark(share) ? 62 + share * 30 : 5 + share * 45) + "%, var(--page))", color: dark(share) ? "var(--on)" : "var(--ink)" } }), name, next); })]));
    const rows = el("ul", { className: "list pair phone" }, ...list.map(([a, b, share]) => el("li", {}, press(el("button", { type: "button" }, el("span", { textContent: a + " and " + b }), bar(["", share < 0.005 ? 0 : share]), el("span", { className: "num", textContent: percent(share) })), a, b)))), more = fold(rows, 6, "Show All " + list.length + " Pairs");
    more?.classList.add("phone");
    pair(list[0][0], list[0][1]);
    return block("same", list.length > 1 ? "w12 halves" : "w12", title, "The same companies in the same amounts. " + (half ? "At 50%, half of the second fund is already in the first." : most >= 0.05 ? "The higher the number, the less a second fund spreads your risk." : "Each one adds something of its own.") + (list.length > 1 ? " Press a pair to see what they share." : ""), list.length > 1 ? [grid, rows, more] : null, detail, others ? el("p", { className: "small", textContent: and(out.slice(0, 4)) + (others > 4 ? " and " + (others - 4) + " more" : "") + (others === 1 ? " isn't" : " aren't") + " mostly stocks, so left out." }) : null, funds.length > 6 ? el("p", { className: "small wide", textContent: "The first six of your stock funds." }) : null);
}

function fallBlock(past, total, inPercent) {
    if (!past?.line) return block("fall", "w12", "Too New to Say How Far It Fell", past ? "Only " + percent(past.covered) + " of your money is in holdings with five years of returns" + (past.left.length ? ". Missing: " + and(past.left.slice(0, 6)) : "") + "." : "None of this has five years of returns.");
    const { line, other, worst, start } = past, name = (at) => nameOfMonth(start + at), one = past.rows.length < 2, W = isPhone() ? 340 : one ? 1100 : 700, H = isPhone() ? 230 : 290, right = 8, left = 44, high = Math.max(...line, ...other), low = Math.min(...line, ...other), x = (at) => left + at / (line.length - 1) * (W - left - right), y = (value) => 12 + (high - value) / (high - low) * (H - 46);
    const picture = svg("svg", { viewBox: "0 0 " + W + " " + H, class: "chart", role: "img", tabindex: "0", "aria-label": "What $10,000 became. At its worst this mix fell " + percent(-worst.share) + " from " + name(worst.from) + " to " + name(worst.to) }), path = (values) => values.map((value, at) => (at ? "L" : "M") + x(at).toFixed(1) + " " + y(value).toFixed(1)).join("");
    const step = [0.1, 0.2, 0.5, 1, 2, 5].find((one) => (high - low) / one <= 8) ?? 2, words = (about, text) => svg("text", about, text);
    for (let value = Math.ceil(low / step) * step; value <= high; value += step) picture.append(svg("line", { class: "g", x1: left, x2: W - right, y1: y(value), y2: y(value) }), words({ x: left - 8, y: y(value) + 4, "text-anchor": "end" }, "$" + Number((value * 10).toFixed(1)) + "k"));
    if (worst.to > worst.from) picture.append(svg("rect", { class: "z", x: x(worst.from), width: x(worst.to) - x(worst.from), y: 4, height: H - 34 }));
    const ticks = isPhone() ? [0, 24, 48] : [0, 12, 24, 36, 48, 60];
    for (const at of ticks) if (at < line.length) picture.append(words({ x: x(at), y: H - 4, "text-anchor": at === 0 ? "start" : at === line.length - 1 ? "end" : "middle" }, name(at)));
    picture.append(svg("path", { class: "o", d: path(other) }), svg("path", { class: "m", d: path(line) }));
    const cross = svg("line", { class: "c", y1: 4, y2: H - 30 }), dots = [svg("circle", { class: "e", r: 5 }), svg("circle", { class: "d", r: 5 })], read = el("p", { className: "read", ariaLive: "polite" });
    picture.append(cross, ...dots);
    const point = (at) => {
        cross.setAttribute("x1", x(at)); cross.setAttribute("x2", x(at)); dots[0].setAttribute("cx", x(at)); dots[0].setAttribute("cy", y(other[at])); dots[1].setAttribute("cx", x(at)); dots[1].setAttribute("cy", y(line[at]));
        read.replaceChildren(el("span", { textContent: "$10,000 of " + name(0) + " by " + name(at) }), el("span", {}, el("i"), one ? past.rows[0].ticker + " " : "This mix ", el("b", { textContent: money(line[at] * 10000) })), el("span", { className: "other" }, el("i"), "S&P 500 " + money(other[at] * 10000)));
        picture.dataset.at = at;
    };
    const end = line.length - 1, move = (event) => { const box = picture.getBoundingClientRect(); point(Math.min(Math.max(Math.round(((event.clientX - box.left) / box.width * W - left) / (W - left - right) * end), 0), end)); };
    picture.addEventListener("pointermove", move); picture.addEventListener("pointerdown", move); picture.addEventListener("pointerleave", () => point(end));
    picture.addEventListener("keydown", (event) => { const go = { ArrowLeft: -1, ArrowRight: 1 }[event.key]; if (go) { event.preventDefault(); point(Math.min(Math.max(Number(picture.dataset.at) + go, 0), end)); } });
    point(end);
    const most = Math.max(...past.rows.map((row) => Math.abs(row.fell)), 0.01), list = el("ul", { className: "list" }, ...past.rows.map((row) => el("li", {}, el("span", { textContent: row.ticker }), bar([row.fell > 0 ? "rose" : "fell", Math.max(Math.abs(row.fell) / most, 0.005)]), el("span", { className: "num", textContent: (row.fell > 0 ? "+" : "") + percent(row.fell) }))));
    const missing = past.left.length ? " Left out, as five years of returns are missing: " + and(past.left.slice(0, 6)) + (past.left.length > 6 ? " and others" : "") + "." : "";
    const again = line.findIndex((value, at) => at > worst.to && value >= line[worst.from]), back = again > 0 ? "What you own was back by " + name(again) + ". " : "What you own isn't back yet. ";
    return block("fall", "w12", inPercent ? "The Worst Stretch: " + name(worst.from) + " to " + name(worst.to) : "The Worst Stretch Again Would Cost You " + about(-worst.share * total * past.covered), "From " + name(worst.from) + " to " + name(worst.to) + (inPercent ? "" : ", " + percent(-worst.share) + " of today's " + money(total * past.covered)) + ". " + "The S&P 500 " + (past.marketThen < 0 ? "fell " + percent(-past.marketThen) : "rose " + percent(past.marketThen)) + " over the same months. " + back + "The next fall can be deeper." + missing,
        el("div", { className: past.rows.length < 2 ? "" : "fall" }, el("div", {}, read, picture), past.rows.length < 2 ? null : el("div", { className: "fell" }, el("h3", { textContent: "What Each Did in Those Months" }), list, fold(list, 8, "Show All " + past.rows.length))),
        el("details", { className: "how" }, el("summary", { textContent: "How This Is Counted" }), el("p", { textContent: "From month end to month end, with dividends, so single days were lower. " + (one ? "" : "Today's holdings in today's amounts, set back to them each month. You may not have held them then, and some are here because they did well, which flatters the line.") })));
}

function countOf(holdings, known, closes) {
    const months = {}, voo = known.funds.VOO;
    for (const { ticker, own } of holdings) {
        const fund = !own && known.funds[ticker], year = closes[fileName(ticker)]?.monthly;
        if (fund?.growth) months[ticker] = returnsOf(fund.through, fund.growth); else if (!own && !fund && year) months[ticker] = returnsOf(year[0].slice(0, 7), year.slice(2).map((value) => value ?? 0));
    }
    return { total: sum(holdings.map((one) => one.value)), companies: companiesOf(holdings, known), costs: costsOf(holdings, known), found: overlapsOf(holdings, known), past: pastOf(holdings, months, returnsOf(voo.through, voo.growth)) };
}

/** What the same figures would be if some money sat elsewhere. The visitor picks both, and nothing is filled in, as that would be advice. */
function tryBlock(holdings, known, closes, inPercent) {
    const from = el("select", { ariaLabel: "From" }, ...holdings.map((one, at) => el("option", { value: String(at), textContent: (one.asked ?? one.ticker) + ", " + (inPercent ? percent(one.value / 10000) : money(one.value)) }))), amount = el("input", { inputMode: "decimal", autocomplete: "off", placeholder: inPercent ? "Percent" : "Dollars", ariaLabel: "How much" }), to = finder({ placeholder: "Fund or stock", ariaLabel: "To" }), said = el("p", { className: "small", role: "status" }), out = el("div", { className: "out" });
    const form = el("form", { className: "try" }, el("label", { className: "from-it" }, "From", from), el("label", {}, "Move", amount), el("label", {}, "To", to), el("button", { className: "main show", textContent: "Show the Change" }));
    const round = (value, unit) => (unit === "$" ? Math.round(value) : Number(value.toFixed(unit + 2)));
    const change = (by, unit, name) => { const size = Math.abs(by), text = unit === "$" ? money(size) : (size * 100).toFixed(unit) + (unit === 2 ? "%" : " pts"); return !Number.isFinite(by) ? "–" : !/[1-9]/.test(text) ? "Same" : /Fall/.test(name) ? text + (by < 0 ? " deeper" : " milder") : (by < 0 ? "−" : "+") + text; };
    const lines = (one) => { const ten = sum(one.companies.slice(0, 10).map((it) => it.share)), top = one.companies[0]; return [["Largest Company", top ? top.name + " " + percent(top.share, 1) : "None", top?.share ?? 0, 1], ["In Ten Companies", percent(ten, 1), ten, 1], ["Yearly Cost", inPercent ? percent(one.costs.year / one.total, 2) : money(one.costs.year), inPercent ? one.costs.year / one.total : one.costs.year, inPercent ? 2 : "$"], ["Worst Fall in Five Years", one.past?.line ? percent(one.past.worst.share, 1) : "Not known", one.past?.line ? one.past.worst.share : NaN, 1], ["$10,000 After Five Years", one.past?.line ? money(one.past.line.at(-1) * 10000) : "Not known", one.past?.line ? one.past.line.at(-1) * 10000 : NaN, "$"]]; };
    amount.addEventListener("blur", () => { const typed = Number(amount.value.replace(/[$,%\s]/g, "")); if (typed > 0) amount.value = inPercent || amount.value.includes("%") ? typed + "%" : money(typed); });
    const moves = (then) => { // the companies whose share changes most
        const now = new Map(today.companies.map((one) => [one.name, one])), later = new Map(then.companies.map((one) => [one.name, one])), all = [...new Set([...now.keys(), ...later.keys()])].map((name) => [later.get(name) ?? now.get(name), now.get(name)?.share ?? 0, later.get(name)?.share ?? 0]).filter(([, a, b]) => Math.abs(a - b) >= 0.0005).sort((a, b) => Math.abs(b[2] - b[1]) - Math.abs(a[2] - a[1])).slice(0, 6), most = Math.max(...all.flatMap(([, a, b]) => [a, b]));
        return all.length ? el("div", { className: "mv" }, el("h3", { textContent: "Companies Whose Share Changes Most" }), el("div", { className: "head" }, el("span"), el("span", { textContent: "Company" }), el("span", { className: "b" }), el("span", {}, el("i", { className: "tick" }), "Now"), el("span", { textContent: "After" })), el("ul", { className: "list" }, ...all.map(([one, a, b]) => el("li", {}, logoOf(one), el("span", { textContent: one.name }), marked(bar(["", b / most]), a / most), el("span", { className: "num weak", textContent: percent(a, 1) }), el("span", { className: "num", textContent: percent(b, 1) }))))) : null;
    };
    const told = (then, words) => { const ten = (one) => sum(one.companies.slice(0, 10).map((it) => it.share)), by = Math.round((ten(then) - ten(today)) * 1000) / 10, fee = Math.round(then.costs.year) - Math.round(today.costs.year), share = then.total ? then.costs.year / then.total - today.costs.year / today.total : 0; return words + (by ? (by < 0 ? "spreads" : "gathers") + " your money " + (by < 0 ? "wider, " : "more, ") + Math.abs(by).toFixed(1) + " points " + (by < 0 ? "less" : "more") + " in ten companies" : "leaves your ten largest companies as they are") + ", and costs " + (inPercent ? (Math.abs(share) < 0.00005 ? "the same" : percent(Math.abs(share), 2) + " " + (share < 0 ? "less" : "more") + " a year") : fee ? money(Math.abs(fee)) + " " + (fee < 0 ? "less" : "more") + " a year" : "the same") + "." + (today.past?.line && then.past?.line ? " In the past five years " + (Math.round(then.past.line.at(-1) * 10000) === Math.round(today.past.line.at(-1) * 10000) ? "it would have ended the same" : "$10,000 would have ended " + money(Math.abs(Math.round(then.past.line.at(-1) * 10000) - Math.round(today.past.line.at(-1) * 10000))) + (then.past.line.at(-1) < today.past.line.at(-1) ? " lower" : " higher")) + ", and the worst fall " + (Math.round(then.past.worst.share * 1000) === Math.round(today.past.worst.share * 1000) ? "been the same." : "been " + (Math.abs(Math.round(then.past.worst.share * 1000) - Math.round(today.past.worst.share * 1000)) / 10).toFixed(1) + " points " + (then.past.worst.share < today.past.worst.share ? "deeper." : "milder.")) : ""); };
    const show = (before, then, more, words) => out.replaceChildren(more ? el("p", { className: "sum", textContent: told(more, words) }) : "", el("table", { className: "both" }, el("thead", {}, el("tr", {}, ...["", "Now", "After", "Change"].map((text) => el("th", { scope: "col", textContent: text })))), el("tbody", {}, ...before.map(([name, value, number, unit], at) => el("tr", {}, el("td", { textContent: name }), el("td", { textContent: value }), el("td", { textContent: then ? then[at][1] : "–" }), el("td", {}, el("b", { textContent: then ? change(round(then[at][2], unit) - round(number, unit), unit, name) : "–" })))))), el("p", { className: "small", textContent: "Taxes and the cost of selling aren't counted. The past five years don't say which will do better." }), then ? moves(more) ?? "" : "");
    const today = countOf(holdings, known, closes), first = lines(today);
    show(first);
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const source = holdings[Number(from.value)], asked = to.value.trim().toUpperCase().replace(".", "-"), typed = Number(amount.value.replace(/[$,%\s]/g, "")), moved = Math.min(inPercent ? typed * 100 : amount.value.includes("%") ? source.value * typed / 100 : typed, source.value); // "50%" is half of that holding
        show(first);
        if (!(moved > 0) || !/^[A-Z][A-Z0-9-]{0,9}$/.test(asked)) { said.textContent = "Type an amount and the ticker of a fund or stock."; return; }
        said.textContent = "One moment…";
        try {
            const more = await knownOf([asked]);
            if (more.unknown.length) { said.textContent = "We don't have figures for " + asked + "."; return; }
            const ticker = more.renamed[asked] ?? asked, all = Object.fromEntries(Object.entries(known).map(([name, value]) => [name, Array.isArray(value) ? value : { ...value, ...more[name] }])), changed = holdings.map((one) => (one === source ? { ...one, value: one.value - moved } : { ...one })), there = changed.find((one) => !one.own && one.ticker === ticker);
            if (there) there.value += moved; else changed.push({ ticker, asked, value: moved });
            const after = changed.filter((one) => one.value > 0.005);
            const then = countOf(after, all, { ...closes, ...await closesOf([{ ticker }], all) });
            show(first, lines(then), then, "Moving " + (inPercent ? percent(moved / 10000, 1) : money(moved)) + " from " + (source.asked ?? source.ticker) + " to " + asked + " ");
            said.textContent = "";
        } catch (error) { said.textContent = error.message; }
    });
    return block("try", "w12", "What If You Moved Some Money?", "On paper only. See what it does to these figures.", form, said, out);
}

// One part at a time. Each tab carries its own main figure, so the row of tabs is also the summary
const PARTS = [["Companies", ["own", "where"]], ["Cost", ["cost", "past"]], ["Overlap", ["same"]], ["Falls", ["fall"]], ["What If", ["try"]]];
const LOOKS = ["good", "", "watch"];
let part = "Companies", figures = {};
function showPart(name) {
    const there = PARTS.filter(([, ids]) => ids.some((id) => $(id)));
    part = there.some(([one]) => one === name) ? name : there[0][0];
    const tabs = $("shown").querySelector(".parts"), again = tabs.contains(document.activeElement), [, , level, word, text] = figures[part] ?? [];
    tabs.replaceChildren(...there.map(([one]) => {
        const [value, means, look, verdict, next] = figures[one] ?? ["–", "Not known", 1, "", ""], press = el("button", { type: "button", className: LOOKS[look], ariaPressed: String(one === part) }, el("span", { className: "what", textContent: one }), el("b", { textContent: value }), el("span", { className: "rest", textContent: means }), el("small", {}, verdict ? el("em", { textContent: verdict }) : null, next));
        press.addEventListener("click", () => { showPart(one); if (tabs.getBoundingClientRect().top < 1) scrollTo(0, $("shown").querySelector(".say").offsetTop - tabs.offsetHeight - 12); });
        return press;
    }));
    if (again) tabs.querySelector("[aria-pressed=true]").focus();
    $("shown").querySelector(".say").replaceChildren(...(figures[part] && part !== "What If" ? [part === "Overlap" ? "" : figures[part][1].replace(/^is /, "").replace(/^./, (one) => one.toUpperCase()) + ". ", word ? el("b", { className: LOOKS[level], textContent: word + ". " }) : "", el("span", { textContent: text ? text + "." : "" })] : []));
    for (const [one, ids] of there) for (const id of ids) $(id)?.classList.toggle("on", one === part);
}

function draw({ choice, holdings, known, closes, left, inPercent }) {
    const VOO = [{ ticker: "VOO", value: 1 }], market = companiesOf(VOO, known), { total, companies, costs, found, past } = countOf(holdings, known, closes), places = placesOf(holdings, known);
    const groups = groupsOf(costs, known, about_.past);
    const funds = costs.rows.length, stocks = holdings.filter((one) => !one.own && known.stocks[one.ticker]).length, others = holdings.length - funds - stocks, top = companies[0], ten = sum(companies.slice(0, 10).map((one) => one.share));
    const parts = [funds && count(funds, "fund"), stocks && count(stocks, "stock"), others && count(others, "other holding")].filter(Boolean), single = holdings.length === 1 && funds === 1;
    const like = single ? costs.rows[0].like : null, twin = like && like.share >= 0.3 && like.fee > 0 && costs.rows[0].fee >= like.fee * 1.95 ? like : null, times = twin ? Math.round(costs.rows[0].fee / twin.fee) : 0;
    $("answer").textContent = !companies.length ? single ? holdings[0].asked + " Has No Stocks Inside" : "None of This Is in Stocks" : top.share >= 0.08 && !single && (top.through.length || companies.length <= 10) ? percent(top.share) + " of Your Money Is " + (top.through.length ? "Really " : "") + "in " + top.name : single ? (twin?.ticker === "VOO" && past?.line ? holdings[0].asked + " Costs " + times + " Times as Much as VOO, and Did " + (past.line.at(-1) > past.other.at(-1) ? "Better" : "Worse") + " Over Five Years" : twin ? holdings[0].asked + " Is " + percent(twin.share) + " the Same as " + twin.ticker + " and Costs " + times + " Times as Much" : holdings[0].asked + " Has " + percent(ten) + " in Ten Companies") : "Your Money Is in " + companies.length.toLocaleString("en-US") + " Companies, and " + percent(ten) + " of It in Ten";
    const theirTop = market.find((one) => one.name === top?.name)?.share, many = top?.through.length, holds = (many === 1 ? top?.through[0][0] + " holds" : count(many ?? 0, "fund") + " of yours hold");
    $("about").textContent = (choice.example ? "An example: " : "") + (single ? known.funds[holdings[0].ticker].name + (twin ? ", " + percent(twin.share) + " the same as " + twin.ticker : "") + "." + (past?.line ? " $10,000 of five years ago became " + money(past.line.at(-1) * 10000) + " after its fees, against " + money(past.other.at(-1) * 10000) + " in the S&P 500." : "") : and(parts) + (inPercent ? "" : ", " + money(total)) + "." + (companies.length && top.share >= 0.08 && many ? (top.direct ? " You hold " + percent(top.direct) + " directly, and " + holds + " the rest." : " You own none yourself, " + holds + " it.") : "") + (companies.length && top.share >= 0.08 && theirTop ? " The S&P 500 has " + percent(theirTop, 1) + " in it." : "")) + (left.length ? " Not counted, as we have no figures for them: " + and(left) + "." : "");
    // [number, name, 2 to look at, 1 much the same, 0 good, what it means, next to what]
    figures = { "What If": ["Try It", "move money on paper", 1, "", ""] };
    if (companies.length > 10) { const theirs = sum(market.slice(0, 10).map((one) => one.share)), more = ten / theirs; figures["Companies"] = [percent(ten), "is in ten companies", more > 1.2 ? 2 : more < 0.8 ? 0 : 1, more > 1.2 ? "Narrower" : more < 0.8 ? "Broader" : "Near the market", "S&P 500: " + percent(theirs)]; }
    if (costs.value && twin && times >= 2) figures["Cost"] = [percent(costs.fee, 2), "yearly fee", 2, times + " times as much", twin.ticker + ": " + percent(twin.fee, 2) + ", typical: " + percent(about_.market.median, 2)];
    else if (costs.value) { const more = costs.fee / about_.market.median; figures["Cost"] = [percent(costs.fee, 2), funds > 1 ? "yearly fee of your funds" : "yearly fee", more > 1.2 ? 2 : more < 0.8 ? 0 : 1, more > 1.2 ? "Dearer" : more < 0.8 ? "Cheaper" : "Near typical", "Typical fund: " + percent(about_.market.median, 2)]; }
    if (found.pairs.length) { const [a, b, most] = found.pairs[0]; figures["Overlap"] = [percent(most), "of " + a + " and " + b + " is the same", most >= 0.5 ? 2 : most >= 0.25 ? 1 : 0, most >= 0.5 ? "Repeats itself" : most >= 0.25 ? "Overlaps" : "Little overlap", "Highest of " + count(found.pairs.length, "pair")]; }
    if (past?.line) { const more = past.worst.share / past.theirs.share, points = Math.round(-past.worst.share * 100) - Math.round(-past.theirs.share * 100); figures["Falls"] = [percent(past.worst.share), "at worst in five years", more > 1.2 ? 2 : more < 0.8 ? 0 : 1, points ? count(Math.abs(points), "point") + (points > 0 ? " deeper" : " milder") : "As the market", "S&P 500: " + percent(past.theirs.share)]; }
    if (!figures.Companies) figures.Companies = companies.length ? [percent(top.share), "is in " + top.name, 1, "", count(companies.length, "company", "companies") + " in all"] : ["0%", "is in stocks", 1, "", ""];
    const same = sameBlock(found, known, !funds, costs.rows.map((row) => row.ticker)), sourced = costs.rows.map((row) => known.funds[row.ticker]).filter((fund) => fund.link), days = sourced.map((fund) => fund.day).sort(), when = days[0] === days.at(-1) ? dayOf(days[0] ?? "2026-01-01") : (days[0].slice(0, 4) === days.at(-1).slice(0, 4) ? dayOf(days[0]).replace(/, \d+$/, "") : dayOf(days[0])) + " to " + dayOf(days.at(-1));
    $("dated").replaceChildren(...(days.length ? ["Holdings of " + when + ". "] : []), el("a", { href: "#from", textContent: "Sources" }));
    $("dated").querySelector("a").addEventListener("click", () => { $("from").open = true; });
    const link = (address, text) => (/^https:\/\/www\.sec\.gov\//.test(address ?? "") ? el("a", { href: address, target: "_blank", rel: "noopener", textContent: text }) : text);
    $("shown").replaceChildren(stripOf(companies, places) ?? "", el("div", { className: "parts", role: "group", ariaLabel: "Part of the check-up" }), el("p", { className: "say" }), el("div", { className: "grid" }, ...[companies.length ? ownBlock(companies, market, funds, known, single) : null, whereBlock(places, placesOf(VOO, known), single, holdings, known), costBlock(costs, about_.market, inPercent), funds ? pastBlock(groups, about_.past, funds === 1 ? "w7" : "w12") : null, same, fallBlock(past, total, inPercent), tryBlock(holdings, known, closes, inPercent)].filter(Boolean)),
        el("details", { className: "from", id: "from" }, el("summary", { textContent: "Where This Comes From" }),
            sourced.length ? el("p", {}, "What funds own, from their reports to the SEC" + (days[0] === days.at(-1) ? " of " + dayOf(days[0]) : ", between " + dayOf(days[0]) + " and " + dayOf(days.at(-1))) + ": ", ...costs.rows.filter((row) => known.funds[row.ticker].link).flatMap((row, at) => [at ? ", " : "", link(known.funds[row.ticker].link, row.asked)]), ". Funds show this once a quarter, about two months later, so they can own something else today.") : null,
            funds ? el("p", {}, "Fees, from each fund's prospectus at the SEC: ", ...costs.rows.flatMap((row, at) => [at ? ", " : "", link(known.funds[row.ticker].feeLink, row.asked)]), ". A sales charge isn't in them. The typical fee is the middle of " + about_.market.funds.toLocaleString("en-US") + " US funds at their cheapest share class.") : null,
            funds ? el("p", { textContent: "What became of funds: every stock fund, also of foreign stocks, with a prospectus in the SEC's data for " + about_.past.from + " that named a stock index, against that index over the ten years to the end of " + about_.past.to + ", at its best share class. " + sum(groups.map((group) => group.unknown)) + " more have no ten-year figure and aren't counted. Bond and mixed funds are left out." }) : null,
            el("p", { textContent: "Prices and monthly returns: Yahoo Finance, and the funds' own reports to the SEC. The fall is measured from month to month, so within a month it was deeper. “Near the market” and “near typical” mean within a fifth of that figure. Sectors: Yahoo Finance. The S&P 500 is shown by the fund VOO. This describes what you hold. It isn't advice to buy or sell anything." })));
    showPart(part);
}
pick(0);
</script></body></html>`;
