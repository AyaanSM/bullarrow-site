// What fund_report.js sends at /admin/fund-reports: one file with its styles and its code. ONCE and FONT are filled in in admin.js.
// Names of funds and companies, and the words of a prospectus, are set as text and never as HTML.
// No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

import { COMPARE } from "./fund_compare.js";

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Fund Grades: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--on:#fff;--muted:#555;--line:#dedede;--edge:#b3b3b3;--bars:#bdbdbd;--soft:#ececec;--tint:#f2f2f2;--up:#08804f;--down:#cf2b2b;--watch:#96590a;--one:#257de0;--two:#f47230;--three:#00b894}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--on:#111;--muted:#b4b8bb;--line:#34383b;--edge:#5b6166;--bars:#6d7378;--soft:#2b2f33;--tint:#212427;--up:#4cc79b;--down:#f07b7b;--watch:#e0a94a;--one:#338ced;--two:#e76624;--three:#00a888}
*{box-sizing:border-box}[hidden]{display:none!important}html{background:var(--page);-webkit-text-size-adjust:100%}
body{margin:0;color:var(--ink);font:400 15px/1.5 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}main{max-width:1180px;margin:0 auto;padding:20px 20px 64px}p{margin:0}a{color:inherit;text-underline-offset:3px}button,input{font:inherit;color:inherit}
.top{align-items:baseline;display:flex;justify-content:space-between;gap:20px;font-size:13px}.top>a:first-child{font-size:18px;font-weight:700;text-decoration:none;letter-spacing:-.01em}
h1{font-size:32px;line-height:1.18;letter-spacing:-.022em;margin:4px 0 0;max-width:25em;text-wrap:balance}h2{font-size:19px;line-height:1.3;font-weight:600;letter-spacing:-.01em;margin:0;text-wrap:balance}
.small,small{font-size:13px;color:var(--muted)}.kick{color:var(--muted);margin-top:24px}.kick b{color:var(--ink);font-size:18px}.say{margin-top:8px}.note{font-size:13px;color:var(--muted);margin-top:12px}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.find{display:block;margin-top:18px;max-width:560px;position:relative}.find input{width:100%;min-height:46px;border:1px solid var(--edge);border-radius:12px;background:var(--page);padding:0 16px;font-size:16px}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}.pills button{border:1px solid var(--line);border-radius:20px;padding:6px 15px;min-height:36px;background:none;font-size:14px;font-weight:500;color:var(--muted);white-space:nowrap}.pills button:hover{border-color:var(--edge)}.pills button[aria-pressed=true]{border-color:var(--ink);background:var(--tint);color:var(--ink)}
ul{list-style:none;margin:14px 0 0;padding:0}li{border-top:1px solid var(--line);padding:11px 0;display:grid;align-items:center;gap:14px}li b{font-weight:600}li small{display:block}
.let{width:34px;height:34px;border:1px solid var(--edge);border-radius:8px;display:grid;place-items:center;font-weight:700}.let.on{background:var(--ink);color:var(--on);border-color:var(--ink)}
.hits li{padding:0}.hits .num{text-align:right}.hits .heads{display:grid;grid-template-columns:44px minmax(0,1fr) 52px 66px 62px 66px;gap:12px;border:0;padding:6px 0;font-size:13px;color:var(--muted);align-items:end}.hits .heads button{all:unset;cursor:pointer;text-align:right;padding:6px 0;min-height:28px}.hits .heads button:nth-child(-n+2){text-align:left}.hits .heads button[aria-pressed=true]{color:var(--ink);font-weight:600;text-decoration:underline;text-underline-offset:4px}.hits .heads button:focus-visible{outline:2px solid var(--ink)}.hits button{display:grid;grid-template-columns:44px minmax(0,1fr) 52px 66px 62px 66px;gap:12px;align-items:center;width:100%;text-align:left;background:none;border:0;padding:9px 0;min-height:52px}.hits button:hover b:last-child,.hits button:hover .nm{text-decoration:underline;text-underline-offset:3px}.hits .nm{font-weight:600}
.head{display:grid;grid-template-columns:auto minmax(0,1fr);gap:20px;align-items:center;margin-top:22px;max-width:880px}.head p{font-size:17px}.grade{width:104px;height:104px;border-radius:16px;background:var(--ink);color:var(--on);font-size:64px;font-weight:700;display:grid;place-items:center}
.grade.none{background:var(--tint);color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:24px}section{border:1px solid var(--line);border-radius:14px;padding:22px;min-width:0}.w12{grid-column:span 12}.w8{grid-column:span 8}.w4{grid-column:span 4}.w7{grid-column:span 7}.w6{grid-column:span 6}.w5{grid-column:span 5}.col{display:grid;gap:16px;align-content:stretch}
.tabs{display:flex;gap:28px;border-bottom:1px solid var(--line);margin-top:22px}.tabs button{background:none;border:0;border-bottom:3px solid transparent;padding:10px 2px;min-height:44px;font-weight:500;color:var(--muted);cursor:pointer}.tabs button[aria-selected=true]{color:var(--ink);border-color:var(--ink);font-weight:600}.tabs+.grid,.tabs~.grid{margin-top:16px}.signs li{grid-template-columns:minmax(0,1fr) 34% 30px}.n{text-align:right;font-weight:600}.rank{height:10px;background:var(--soft);border-radius:3px;overflow:hidden;display:block}.rank i{display:block;height:100%;background:var(--bars);border-radius:3px}.rank i.hi{background:var(--ink)}
.odds li{grid-template-columns:34px minmax(0,1fr);padding:7px 0;border:0}.stack{display:flex;gap:2px;height:34px}.stack i{font-style:normal;font-weight:600;font-size:14px;display:flex;align-items:center;padding-left:9px;min-width:0}.up{background:var(--up);color:var(--on)}.be{background:var(--bars)}.go{background:var(--soft)}.stack i:first-child{border-radius:6px 0 0 6px}.stack i:last-child{border-radius:0 6px 6px 0}
.key{display:flex;gap:4px 16px;flex-wrap:wrap;margin-top:12px;font-size:13px;color:var(--muted)}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
svg{display:block;width:100%;margin-top:14px;overflow:visible}svg .v{font:600 12px Inter,sans-serif;fill:var(--ink)}svg .y{font:400 12px Inter,sans-serif;fill:var(--muted)}
table{border-collapse:collapse;width:100%;margin-top:16px}td,th{border-top:1px solid var(--line);padding:9px 14px;text-align:right;font-weight:400}thead th{border:0;color:var(--muted);font-size:13px;vertical-align:bottom}td+td,th+td,th+th{border-left:1px solid var(--line)}th:first-child{text-align:left;padding-left:0}td small,th small{display:block}td:last-child{font-weight:600;padding-right:0}th:last-child{padding-right:0}
.own li{grid-template-columns:28px minmax(0,1fr) 34% 48px;padding:7px 0}.own img,.own em{width:28px;height:28px;border-radius:6px;object-fit:contain;background:#fff}.own em{background:var(--soft);font-style:normal;font-weight:600;display:grid;place-items:center;font-size:13px}.own b{font-weight:500}
.quote{margin-top:12px;padding-left:14px;border-left:2px solid var(--edge);overflow-wrap:anywhere}h3{font-size:15px;font-weight:600;margin:0}.sides{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:22px 36px;align-items:center;margin-top:26px}.sides>:only-child{grid-column:1/-1}.more{border:1px solid var(--line);border-radius:10px;background:none;padding:6px 14px;margin-top:10px;font-weight:500;min-height:44px;font-size:14px;cursor:pointer}.alert{border-left:3px solid var(--watch);padding:2px 0 2px 12px;margin-top:16px;max-width:880px}.alert b{color:var(--watch)}.alert.plain{border-color:var(--edge)}.alert.plain b{color:var(--ink)}details{margin-top:10px}summary{cursor:pointer;padding:8px 0;font-weight:500;font-size:14px}
.title{display:flex;justify-content:space-between;align-items:end;gap:24px}.title .more{white-space:nowrap;flex:none}.more.main{background:var(--ink);color:var(--on);border-color:var(--ink)}.more:disabled{opacity:.45}
.card .head{margin:0;gap:16px}.card .grade{width:64px;height:64px;font-size:38px;border-radius:12px}.card .say{margin:16px 0 8px}.stack.tall{height:46px}.stack.tall i{font-size:18px}p.w12.alert{margin:0;max-width:none}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0;padding:18px 0}.facts div{padding:2px 20px;border-left:1px solid var(--line);display:grid;align-content:start}.facts div:first-child{border:0}.facts span{font-size:13px;color:var(--muted)}.facts b{font-size:23px;letter-spacing:-.01em;line-height:1.35}
.hits li:not(.heads){display:grid;grid-template-columns:minmax(0,1fr) 36px;gap:14px}.hits .heads{padding-right:50px}.hits button.pick{display:grid;place-items:center;width:34px;min-height:34px;padding:0;border:1px solid var(--line);border-radius:50%;font-size:17px;grid-template-columns:none}.hits button.pick:hover{border-color:var(--ink)}.hits button.pick[aria-pressed=true]{background:var(--ink);color:var(--on)}.hits button.pick:disabled{opacity:.3}
.bar{position:sticky;bottom:12px;display:flex;justify-content:space-between;align-items:center;gap:12px;background:var(--page);border:1px solid var(--ink);border-radius:12px;padding:8px 8px 8px 16px;margin-top:14px;font-weight:500}.bar>span:last-child{display:flex;gap:8px}.bar .more{margin:0}
.dot{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;flex:none}.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px;align-items:stretch}.chip{display:flex;align-items:center;border:1px solid var(--line);border-radius:12px;padding:6px 6px 6px 14px;min-height:52px}.chip a{text-decoration:none;display:grid;line-height:1.3}.chip a:hover b{text-decoration:underline}.chip button{border:0;background:none;font-size:20px;color:var(--muted);width:40px;min-height:40px;cursor:pointer}.chips .find{margin:0;flex:1 1 260px;max-width:340px}.chips .find input{height:100%;min-height:52px}
.drop{position:absolute;z-index:3;left:0;right:0;top:100%;margin:4px 0 0;background:var(--page);border:1px solid var(--edge);border-radius:12px;overflow:hidden}.drop li{padding:0}.drop li:first-child{border:0}.drop button{width:100%;text-align:left;border:0;background:none;padding:10px 14px;min-height:44px;cursor:pointer}.drop button:hover{background:var(--tint)}
.side{table-layout:fixed;margin-top:8px}.side td{font-weight:400}.side td:last-child{font-weight:400}.side td.best{font-weight:700}.side small{font-weight:400}.side thead th{font-size:15px;color:var(--ink);font-weight:600}.side .part th{padding:20px 0 6px;font-weight:600;border:0;font-size:15px}.side tbody tr.part+tr>*{border-top:1px solid var(--edge)}.side tbody th[scope=row]{color:var(--muted)}.side .gone{font-size:0}.pairs li{grid-template-columns:minmax(0,1fr) 30% 52px;padding:9px 0}h3.gap{margin-top:18px}
.only{display:none}.two{display:flex;flex-wrap:wrap;gap:0 28px}.brand svg{display:block;height:26px;width:auto;margin:0}.top{align-items:center!important}.lead{font-size:17px;max-width:none}.side2{align-content:start}.side2>div{position:sticky;top:16px}.side td{vertical-align:top}.side td .let{margin-left:auto;margin-bottom:4px}.gA{background:var(--ink);color:var(--on);border-color:var(--ink)}.gB{background:var(--muted);color:var(--page);border-color:var(--muted)}.gC{background:var(--bars);border-color:var(--bars)}.gD{background:var(--soft);border-color:var(--soft)}.again,.tools{display:none}.other h1{font-size:20px}.link{background:none;border:0;padding:0;text-decoration:underline;text-underline-offset:3px;cursor:pointer;font-weight:500;min-height:28px}.facts em{font-style:normal;font-weight:500;color:var(--muted);display:block}.three b{font-size:28px}.three{padding:20px 0}.odd{margin-top:16px;font-size:17px;line-height:1.4;color:var(--muted)}.odd b{color:var(--ink);font-weight:600}.sum{display:flex;justify-content:space-between;gap:16px;border-top:2px solid var(--ink);padding-top:12px;font-weight:600}.sum small{display:block;font-weight:400}.span{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.span .pills{margin:0}.every{max-width:none;overflow-x:auto}.every td,.every th{white-space:nowrap}.every td:last-child{font-weight:400}.lines{display:grid;gap:8px;margin-top:14px}.line{display:grid;grid-template-columns:96px minmax(0,1fr);align-items:center;font-size:14px;color:var(--muted)}.line.own{color:var(--ink);font-weight:600}.line .stack{height:30px}.line.own .stack{height:42px}.short{font-size:17px;margin:0;max-width:62em}.flag{box-shadow:0 0 0 3px var(--page),0 0 0 6px var(--watch)}.amber{color:var(--watch)!important;font-weight:500}.card .head p{font-size:14px}.side td.best{background:var(--tint)}
.like{margin-top:14px}.like td:last-child{font-weight:400}.like tbody tr:first-child{font-weight:600}.both{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;align-content:start}.both li{display:block;padding:8px 0}.both ul{margin-top:8px}.both h2{font-size:17px}
.past{display:grid;grid-template-columns:repeat(auto-fill,minmax(66px,1fr));gap:12px 6px;margin-top:14px}.past div{display:grid;justify-items:center;gap:4px;text-align:center;font-size:13px;color:var(--muted)}.good{color:var(--up)}.bad{color:var(--down)}
@media(max-width:900px){.w8,.w4{grid-column:span 12}.w7,.w6,.w5{grid-column:span 12}}
@media(max-width:640px){.two.open{display:flex;gap:0 10px}.every{-webkit-mask-image:linear-gradient(90deg,#000 88%,transparent);mask-image:linear-gradient(90deg,#000 88%,transparent)}.every table{margin-right:36px}.side td .let{margin-left:0}.only{display:block}.only.inline{display:inline}.short{font-size:16px}.two{display:none}.title{display:block}.title .more{margin-top:12px}.facts{grid-template-columns:1fr 1fr;padding:6px 0}.three{grid-template-columns:1fr 1fr 1fr;order:-3}.three div{padding:10px 8px 10px 12px!important;border-top:0!important;border-left:1px solid var(--line)!important}.three div:first-child{border-left:0!important}.three b{font-size:20px}.three em{font-size:13px}.three small{font-size:12px}.facts div{padding:10px 16px;border-left:0;border-top:1px solid var(--line)}.facts div:nth-child(-n+2){border-top:0}.facts div:nth-child(even){border-left:1px solid var(--line)}.facts b{font-size:21px}.hits li:not(.heads){grid-template-columns:minmax(0,1fr) 44px;gap:8px}.hits .heads{padding-right:52px}.hits button.pick{width:44px;min-height:44px}.chip{flex:1 1 100%}.chip a{flex:1}.side,.side tbody{display:block}.side tr{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr))}.side tr>th:first-child{grid-column:1/-1;border:0;padding:10px 0 0;text-align:left;font-size:13px}.side thead tr>th:first-child{display:none}.side thead{display:block;position:sticky;top:0;background:var(--page);z-index:2;border-bottom:1px solid var(--line)}.side thead th{text-align:left;padding:12px 0;border:0}.side tbody td{border-left:3px solid var(--dot)!important;padding-left:8px!important;text-align:left;padding:2px 8px 10px 0;border:0}.side tbody tr{border-top:1px solid var(--line)}.side tbody tr.part{border:0}.side tbody tr.part+tr>*{border:0}.side .part th:first-child{padding:20px 0 6px;font-size:16px}body{font-size:16px}main{padding:16px 16px 48px}h1{font-size:24px}section{padding:18px 16px}.grid{gap:12px;margin-top:18px}.kick{margin-top:18px;font-size:15px}.head{gap:14px;align-items:start;margin-top:16px}.head p{font-size:16px}.grade{width:60px;height:60px;font-size:36px;border-radius:12px}.signs li{grid-template-columns:minmax(0,1fr) 26% 28px;gap:10px}.own li{grid-template-columns:28px minmax(0,1fr) 20% 48px;gap:10px}td,th{padding:9px 8px}.tabs{position:sticky;top:0;background:var(--page);z-index:2;gap:0;margin:16px -16px 0;padding:0 8px}.tabs button{flex:1}.tabs~.grid{margin-top:12px}.sides{grid-template-columns:minmax(0,1fr);margin-top:20px}.pills{gap:6px}.pills button{min-height:44px;padding:6px 13px}.past{grid-template-columns:repeat(5,minmax(0,1fr));gap:12px 2px}.top>span a{display:inline-block;padding:10px 4px}.hits .heads{display:none!important}.hits li.says{display:flex;justify-content:space-between;font-size:13px;color:var(--muted);padding:8px 52px 8px 0}.sameas{order:2}.tools{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:12px;font-size:14px}.tools .more{margin:0}.tools select{font:inherit;font-weight:600;min-height:44px;border:1px solid var(--line);border-radius:10px;background:var(--page);color:var(--ink);padding:0 8px;margin-left:4px}.chips{gap:8px}.chip{flex:1 1 0!important;min-width:0;padding:4px 0 4px 10px!important;min-height:44px!important}.chip a small{display:none}.chip button{width:36px}.chips .find{flex:1 1 100%;max-width:none}.hits li button{min-width:0}.hits li button>span{min-width:0}.line{grid-template-columns:88px minmax(0,1fr)}.other h1{display:none}.other .kick{margin-bottom:-6px}.w12.short{order:-4!important}.w12.alert{order:-2!important}.brand svg{height:19px}.title .more,.hits .heads button:last-child{display:none}.pills button{padding:6px 11px!important}.hits button{grid-template-columns:34px minmax(0,1fr);gap:10px}.hits li:not(.heads) button:not(.pick){grid-template-columns:34px minmax(0,1fr) 58px;gap:0 10px}.hits .num.wide{display:none}.card.first{order:-1}.side td.best{background:none}}
</style><script nonce="ONCE">if (/bullarrow_look=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script></head><body><main>
<nav class="top"><a href="/" class="brand"><svg aria-label="BullArrow" role="img" xmlns="http://www.w3.org/2000/svg" width="1056" height="118" viewBox="-136 -11 1056 118"><path fill="var(--up)" d="M-78 -8L-28 104L-78 78ZM-86 -8V78L-136 104Z"/><path fill="currentColor" d="M14.2 102V86.2H40.3Q47.2 86.2 51.1 81.9Q55 77.7 55 71.8Q55 67.9 53.3 64.6Q51.6 61.3 48.3 59.4Q45 57.5 40.3 57.5H14.2V41.8H38.1Q44.1 41.8 47.7 38.8Q51.4 35.9 51.4 29.9Q51.4 23.8 47.7 20.8Q44.1 17.8 38.1 17.8H14.2V2H40.4Q50.4 2 57.1 5.6Q63.9 9.3 67.3 15.2Q70.7 21.1 70.7 28Q70.7 36.6 65.5 42.8Q60.3 48.9 50.4 51.9L51.2 45.7Q62.3 48.8 68.3 56Q74.4 63.2 74.4 73.3Q74.4 81.2 70.5 87.7Q66.6 94.2 59.1 98.1Q51.6 102 41 102ZM0 102V2H19.2V102ZM136.3 103.4Q124.5 103.4 115.3 98.2Q106.1 93 100.9 83.9Q95.6 74.8 95.6 63.3V2H114.9V63.9Q114.9 70.6 117.7 75.4Q120.5 80.2 125.4 82.9Q130.3 85.5 136.3 85.5Q142.4 85.5 147.1 82.9Q151.8 80.2 154.6 75.4Q157.3 70.6 157.3 64V2H176.8V63.5Q176.8 75 171.6 84Q166.3 93 157.3 98.2Q148.2 103.4 136.3 103.4ZM203 102V2H222.3V102ZM217.2 102V84.8H268.1V102ZM289.2 102V2H308.5V102ZM303.4 102V84.8H354.3V102ZM494.3 60.2V45.1H517.5Q524.6 45.1 528.5 41.5Q532.4 37.8 532.4 31.4Q532.4 25.6 528.5 21.7Q524.6 17.8 517.5 17.8H494.3V2H519.2Q528.9 2 536.2 5.8Q543.5 9.5 547.6 16.1Q551.6 22.6 551.6 31.2Q551.6 40 547.6 46.5Q543.5 52.9 536.1 56.6Q528.7 60.2 518.9 60.2ZM480.1 102V2H499.4V102ZM534.7 102 501.7 58.8 519.5 53.2 558.2 102ZM590.5 60.2V45.1H613.7Q620.8 45.1 624.7 41.5Q628.6 37.8 628.6 31.4Q628.6 25.6 624.7 21.7Q620.8 17.8 613.7 17.8H590.5V2H615.4Q625 2 632.4 5.8Q639.7 9.5 643.7 16.1Q647.8 22.6 647.8 31.2Q647.8 40 643.7 46.5Q639.7 52.9 632.3 56.6Q624.9 60.2 615.1 60.2ZM576.2 102V2H595.6V102ZM630.9 102 597.9 58.8 615.6 53.2 654.3 102ZM718.5 103.6Q707.5 103.6 698.1 99.6Q688.6 95.6 681.6 88.6Q674.5 81.5 670.6 72.1Q666.6 62.6 666.6 51.8Q666.6 41 670.5 31.7Q674.4 22.3 681.4 15.3Q688.5 8.3 697.9 4.3Q707.3 0.4 718.2 0.4Q729.3 0.4 738.7 4.3Q748.1 8.3 755.1 15.3Q762.2 22.3 766.1 31.7Q770.1 41.1 770.1 51.9Q770.1 62.7 766.1 72.1Q762.2 81.5 755.1 88.6Q748.1 95.6 738.8 99.6Q729.4 103.6 718.5 103.6ZM718.2 85.5Q727.9 85.5 735 81.2Q742.1 77 746.2 69.4Q750.2 61.9 750.2 51.8Q750.2 44.4 747.9 38.3Q745.7 32.2 741.4 27.7Q737.1 23.2 731.3 20.8Q725.5 18.4 718.2 18.4Q708.8 18.4 701.6 22.6Q694.5 26.8 690.4 34.3Q686.3 41.8 686.3 51.8Q686.3 59.3 688.7 65.6Q691 71.8 695.2 76.3Q699.4 80.7 705.3 83.1Q711.2 85.5 718.2 85.5ZM813.9 102 781.5 2H800.6L824.6 79H818.2L841.8 2H856.2L879.8 79H873.3L897.4 2H916.5L883.9 102H869.6L845.8 25.2H852.1L828.4 102ZM413.1 -4L464.2 102H443.2L413.1 39.6L383.0 102H362.0Z"/></svg></a><span><a href="/admin/fund-reports" id="all" hidden>All Funds</a> &nbsp; <a href="/admin">Admin</a></span></nav>
<p id="wait" role="status" class="kick">One moment…</p><div id="shown" hidden></div>
</main>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const { data, css, ...rest } = about, one = Object.assign(document.createElement(tag), rest); for (const [name, value] of Object.entries(css ?? {})) one.style.setProperty(name, value); one.append(...inside.flat().filter((it) => it !== null && it !== undefined && it !== false)); return one; };
const svg = (tag, about = {}, text) => { const one = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [name, value] of Object.entries(about)) one.setAttribute(name, value); if (text !== undefined) one.textContent = text; return one; };
const percent = (share, digits = 1) => (share < 0 && Number((share * 100).toFixed(digits)) ? "−" : "") + (Math.abs(share) * 100).toFixed(digits) + "%";
const signed = (points, digits = 1) => { const text = Math.abs(points).toFixed(digits); return (Number(text) ? (points > 0 ? "+" : "−") : "") + text; };
const many = (count) => count.toLocaleString("en-US");
const dayOf = (text) => new Date(text + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
const narrow = matchMedia("(max-width:640px)");
const NUMBERS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];
const word = (count) => NUMBERS[count] ?? String(count);
const block = (wide, title, ...inside) => el("section", { className: wide }, el("h2", {}, title), ...inside);
const say = (text) => el("p", { className: "say" }, text), note = (text) => el("p", { className: "note" }, text);
const letter = (one) => el("b", { className: "let g" + one }, one);
async function ask(path) {
    const answer = await fetch(path).catch(() => null);
    if (answer?.status === 401) { location.reload(); return new Promise(() => {}); }
    return (await answer?.json().catch(() => null)) ?? { error: "The site didn't answer. Try again in a moment." };
}
const show = (...parts) => { $("wait").hidden = true; $("shown").replaceChildren(...parts.filter(Boolean)); $("shown").hidden = false; };
const failed = (text) => { $("wait").textContent = text; $("wait").hidden = false; $("shown").hidden = true; };

// ---- every fund, with a search
const MADE = "Five signs, with equal weight: a low fee, the return against the fund’s own index, how many years it was ahead, its worst year against the index, and how little it trades. Each fund is held against funds of its kind. The best fifth gets an A.";
const KIND = { "US large": "Large US", "US smaller": "Smaller US", foreign: "Foreign" }, MOST = 20;
function everyFund(all) {
    let most = narrow.matches ? 10 : MOST, cheap = "", kind = "", grade = "", order = "grade", odds = oddsBlock("", all, "all");
    const field = el("input", { type: "search", placeholder: "Name or ticker, such as FCNTX", autocomplete: "off", ariaLabel: "Search for a fund" }), hits = el("ul", { className: "hits" }), told = el("p", { className: "note", role: "status" });
    const sorter = (by, name) => el("button", { type: "button", ariaPressed: String(order === by), title: "Sort by " + name, onclick: () => { order = by; draw(); } }, name);
    const draw = () => {
        const words = field.value.toLowerCase().split(/\s+/).filter(Boolean), symbol = field.value.trim().toUpperCase();
        const fits = all.funds.filter(([, name, ticker, its, given, others, fee]) => (!kind || its === kind) && (!grade || given === grade) && (!cheap || fee < 0.005) && (words.every((one) => name.toLowerCase().includes(one)) || (symbol && ticker.startsWith(symbol)) || others.includes(symbol)));
        const exact = (one) => one[2] === symbol || one[5].includes(symbol);
        if (order !== "name") fits.sort((a, b) => order === "fee" ? a[6] - b[6] : order === "grade" ? (a[4] || "Z").localeCompare(b[4] || "Z") || a[6] - b[6] : (b[{ gap: 7, ten: 9, worst: 10 }[order]] ?? -9) - (a[{ gap: 7, ten: 9, worst: 10 }[order]] ?? -9));
        if (symbol) fits.sort((a, b) => exact(b) - exact(a) || (b[2].startsWith(symbol) - a[2].startsWith(symbol)));
        hits.replaceChildren(...(fits.length ? [el("li", { className: "heads" }, sorter("grade", "Grade"), sorter("name", "Name"), sorter("fee", "Fee"), sorter("gap", "Against Index"), sorter("ten", "Ten Years"), sorter("worst", "Worst Year"))] : []), ...fits.slice(0, most).map(([who, name, ticker, its, given, , fee, gap, family, ten, worst, leaves]) => el("li", {}, el("button", { type: "button", onclick: () => open(ticker || who) }, el("b", { className: "let g" + given }, given || "–"), el("span", {}, el("span", { className: "nm" }, name), el("small", {}, [ticker || family, narrow.matches ? "" : KIND[its]].filter(Boolean).join(", "), el("span", { className: "only inline" }, ", " + percent(fee, 2) + " fee")), leaves ? el("small", { className: "amber" }, "Change of manager") : null), el("span", { className: "num wide" }, percent(fee, 2)), el("span", { className: "num" }, narrow.matches && order === "ten" ? (ten == null ? "–" : percent(ten)) : narrow.matches && order === "worst" ? (worst == null ? "–" : percent(worst)) : gap == null ? "–" : signed(gap * 100)), el("span", { className: "num wide" }, ten == null ? "–" : percent(ten)), el("span", { className: "num wide" }, worst == null ? "–" : percent(worst))), pick(ticker || who, name))));
        if (narrow.matches && fits.length) hits.prepend(el("li", { className: "says" }, el("span", {}, "Fund"), el("span", {}, order === "ten" ? "Ten Years, a Year" : order === "worst" ? "Worst Year of Ten" : "Points a Year Against Index")));
        further.hidden = fits.length <= most;
        told.textContent = (fits.length ? "Press + to compare up to three. " : "") + (fits.length > most ? "The first " + most + " of " + many(fits.length) + " funds." : fits.length ? many(fits.length) + (fits.length === 1 ? " fund" : " funds") : "No fund fits. Bond and mixed funds have no grade yet.");
    };
    const filters = el("button", { type: "button", className: "more only", ariaExpanded: "false", onclick: () => { filters.ariaExpanded = String($("more").classList.toggle("open")); } }, "Filters");
    const by = el("select", { ariaLabel: "Sort by", onchange: () => { order = by.value; draw(); } }, [["grade", "Best Grade"], ["name", "Name"], ["fee", "Lowest Fee"], ["gap", "Against Index"], ["ten", "Ten-Year Return"], ["worst", "Mildest Worst Year"]].map(([value, name]) => el("option", { value }, name)));
    const further = el("button", { type: "button", className: "more", onclick: () => { most += 20; draw(); } }, "Show More");
    const bar = el("div", { className: "bar", hidden: true }), tellPicked = () => { bar.hidden = !picked.length; bar.replaceChildren(el("span", {}, picked.length === 1 ? picked[0] + " picked. Pick one more." : picked.join(", ") + " picked"), el("span", {}, el("button", { type: "button", className: "more", onclick: () => { picked = []; tellPicked(); draw(); } }, "Clear"), el("button", { type: "button", className: "more main", disabled: picked.length < 2, onclick: () => { const names = picked; picked = []; history.pushState(null, "", compareAddress(names)); scrollTo(0, 0); route(); } }, "Compare"))); };
    const pick = (who, name) => el("button", { type: "button", className: "pick", ariaPressed: String(picked.includes(who)), ariaLabel: "Compare " + name, title: "Compare", disabled: picked.length >= MOST_FUNDS && !picked.includes(who), onclick: () => { picked = picked.includes(who) ? picked.filter((one) => one !== who) : [...picked, who]; tellPicked(); draw(); } }, picked.includes(who) ? "✓" : "+");
    const pills = (label, choices, set) => {
        const box = el("div", { className: "pills", role: "group", ariaLabel: label }), buttons = choices.map(([value, name]) => el("button", { type: "button", ariaPressed: String(!value), onclick: (event) => { set(value); for (const one of buttons) one.ariaPressed = String(one === event.currentTarget); draw(); } }, name));
        box.append(...buttons);
        return box;
    };
    field.addEventListener("input", draw);
    draw();
    const left = el("section", { className: "w8" }, el("h2", {}, "Find a Fund"), el("label", { className: "find" }, field), pills("Kind of fund", [["", "All"], ...Object.entries(KIND)], (value) => { kind = value; const now = oddsBlock("", all, value || "all"); odds.replaceWith(now); odds = now; }), el("div", { className: "tools" }, el("label", {}, "Sort by ", by), filters), el("div", { className: "two", id: "more" }, pills("Grade", [["", "All"], ..."ABCDE".split("").map((one) => [one, one])], (value) => { grade = value; }), pills("Fee", [["", "Any Fee"], ["cheap", "Under 0.50%"]], (value) => { cheap = value; })), told, hits, further, el("p", { className: "note" }, "Against index: points a year over the last five years, after fees." + (narrow.matches ? "" : " Ten years: the average return a year. Worst year: the lowest of those ten.")), bar);
    tellPicked();
    document.title = "Fund Grades: BullArrow";
    $("all").hidden = true;
    show(el("p", { className: "kick" }, "Graded as of June " + all.year), el("h1", {}, "A Grade for " + many(all.funds.length) + " Stock Funds, Tested on the Past"), el("p", { className: "say lead" }, "Of 100 funds with an A, " + all.odds.all.A[0] + " kept up with their index over the next five years. Of 100 with an E, " + all.odds.all.E[0] + " did."), el("div", { className: "grid" }, left,
        el("div", { className: "w4 col side2" }, el("div", { className: "col", css: { "align-content": "start" } }, odds, block("", "What a Grade Is", say(MADE), note("Information, not advice to buy or sell. A grade speaks about groups of funds, never about one."))))));
}

const oddsRow = ([kept, behind, gone], tall) => el("span", { className: "stack" + (tall ? " tall" : "") }, el("i", { className: "up", css: { flex: kept + " 1 0" } }, String(kept)), el("i", { className: "be", css: { flex: behind + " 1 0" } }, String(behind)), el("i", { className: "go", css: { flex: gone + " 1 0" } }, String(gone)));
const groupName = (kind, names) => kind === "all" ? "funds" : kind === "index" ? "plain index funds" : names[kind] + ", without index funds,";
function oddsBlock(wide, { odds, grades, kinds: names }, kind, own) {
    const its = odds[kind], rows = Object.entries(its).map(([one, [kept, behind, gone]]) => el("li", {}, letter(one, one === own), oddsRow([kept, behind, gone])));
    return block(wide, "What Became of Funds With Each Grade", say("Of 100 " + (kind === "all" ? "funds, index funds included," : groupName(kind, names)) + " graded in 2018 to 2020, five years later. Most A funds fell behind or closed too."), el("ul", { className: "odds" }, rows),
        el("div", { className: "key" }, el("span", {}, el("i", { className: "up" }), "Kept Up"), el("span", {}, el("i", { className: "be" }), "Fell Behind"), el("span", {}, el("i", { className: "go" }), "Closed or Merged")), note("Kept up: at most 0.25 points a year behind the fund’s own index, after fees. Counted on " + many(grades[kind]) + " grades, worked out afterwards with what was known then. An A kept up " + (its.A[0] - its.E[0]) + " points more often than an E" + (kind === "all" ? ". The true difference most likely lies between 15 and 26 points." : kind === "index" ? ". Only 65 grades were C, D or E, so those are counted together." : kind === "US large" ? "." : ", while B, C and D were close to each other.")));
}

// ---- one fund
const grown = (years, at) => years.reduce((all, one) => all * (1 + one[at]), 1) ** (1 / years.length) - 1;
function spans(years) {
    const whole = years.filter((one) => one[1] !== null && one[2] !== null), out = [];
    let run = 0;
    while (run < whole.length && whole.at(-1 - run)[0] === whole.at(-1)[0] - run) run += 1; // years without a hole, back from the newest
    for (const long of [5, 10, 20, 25]) if (run >= long && (long !== 20 || run < 25)) { const part = whole.slice(-long); out.push([long, grown(part, 1), grown(part, 2)]); }
    if (!out.length && run >= 1) { const part = whole.slice(-run); out.push([run, grown(part, 1), grown(part, 2)]); }
    return { whole, out, last: whole.at(-1)?.[0] };
}
const LEVEL = 0.0025;
function headline(fund, record) {
    const [long, own, index] = record.out.findLast((one) => one[0] <= 10) ?? [], gap = own - index, fee = fund.signs[0][0];
    if (!long) return "Too Young for a Record of Its Own";
    const did = gap > LEVEL ? "It Beat Its Index" : gap >= -LEVEL ? "It Kept Pace With Its Index" : "It Fell Behind Its Index", time = long === 1 ? " Last Year" : " Over " + word(long) + " Years";
    if (fund.leaves) return did + time + ", With a Change of Manager";
    const good = gap >= -LEVEL;
    return did + time + (fee >= 0.7 ? (good ? " at a Low Fee" : " Despite a Low Fee") : fee < 0.3 ? (good ? " Despite a High Fee" : " at a High Fee") : "");
}
const SIGNS = [["Fee", (value) => percent(-value, 2) + " a year, its cheapest share class"], ["Return against its index", (value, year) => (Math.abs(value) < 0.0005 ? "Level" : Math.abs(value * 100).toFixed(1) + " points a year " + (value > 0 ? "ahead" : "behind") + " on average") + ", " + (year - 5) + " to " + (year - 1)], ["Years ahead of its index", (value) => Math.round(value * 100) + " of 100 years, in the last ten"], ["Trading", (value) => "Replaces about " + Math.round(-value * 100) + "% of its holdings a year"], ["Worst year against its index", (value) => value >= 0 ? "Never behind" : Math.abs(value * 100).toFixed(1) + " points behind"]];
function signsBlock(fund, record, cuts) {
    const rows = fund.signs.map(([rank, value], at) => ({ at, rank, value, name: SIGNS[at][0], words: value === null ? "Not known, counted as the middle" : SIGNS[at][1](value, fund.year) })).sort((a, b) => b.rank - a.rank);
    const counted = fund.years.filter((one) => one[0] >= fund.year - 10 && one[1] !== null && one[2] !== null), won = rows.find((one) => one.at === 2);
    const early = fund.years.find((one) => one[0] >= fund.year - 5 && one[1] !== null && one[2] !== null)?.[0], back = rows.find((one) => one.at === 1);
    if (early) back.words = back.words.replace((fund.year - 5) + " to", early + " to").replace(early + " to " + early, String(early));
    if (won.value !== null) won.words = Math.round(won.value * counted.length) + " of the last " + counted.length;
    if (!fund.grade) return block("w12", "What We Know So Far", el("ul", { className: "signs" }, rows.filter((one) => one.value !== null).map((one) => el("li", {}, el("div", {}, el("b", {}, one.name), el("small", {}, one.words)), el("span", { className: "rank" }, el("i", { css: { width: Math.round(one.rank * 100) + "%" } })), el("b", { className: "n" }, String(Math.max(1, Math.round(one.rank * 100))))))), note("Its place among 100 " + kinds[fund.kind] + ", where 100 is best."));
    const five = record.out.find((one) => one[0] === 5), gap = rows.find((one) => one.at === 1);
    if (five && gap.value !== null) { const points = (five[1] - five[2]) * 100; gap.words = (Math.abs(points) < 0.05 ? "Level" : Math.abs(points).toFixed(1) + " points a year " + (points > 0 ? "ahead" : "behind")) + ", " + (record.last - 4) + " to " + record.last; }
    const strong = rows.filter((one) => one.rank >= 0.7), weak = rows.filter((one) => one.rank <= 0.3), list = (some) => some.map((one) => ["Fee", "Return", "Years Ahead", "Trading", "Worst Year"][one.at]).join(some.length > 2 ? ", " : " and ");
    const title = strong.length === 5 ? "Strong on All Five Signs" : weak.length === 5 ? "Weak on All Five Signs" : strong.length ? "Strong: " + list(strong) : weak.length ? "Weak: " + list(weak) : "Near the Middle on Every Sign";
    return block("w7", title, say("Its place among 100 " + kinds[fund.kind] + ", where 100 is best."), el("ul", { className: "signs" }, rows.map((one) => el("li", {}, el("div", {}, el("b", {}, one.name), el("small", {}, one.words)), el("span", { className: "rank" }, el("i", { className: one.rank >= 0.7 ? "hi" : "", css: { width: Math.round(one.rank * 100) + "%" } })), el("b", { className: "n" }, String(Math.max(1, Math.round(one.rank * 100))))))), cuts ? sumUp(fund, cuts) : null);
}
function sumUp(fund, cuts) { // how the five places make the grade
    const place = "ABCDE".indexOf(fund.grade), whole = (value) => String(Math.round(value * 100)), its = fund.grade === "A" || fund.grade === "E" ? "An " : "A ";
    return el("div", { className: "sum" }, el("div", {}, "The five together", el("small", {}, place === 0 ? "An A starts at " + whole(cuts[0]) + " among these funds" : place === 4 ? "An E is anything below " + whole(cuts[3]) + " among these funds" : its + fund.grade + " runs from " + whole(cuts[place]) + " to " + whole(cuts[place - 1]) + " among these funds")), el("b", { className: "n" }, whole(fund.signs.reduce((all, one) => all + one[0], 0) / fund.signs.length)));
}
let kinds = {};
function yearsPart(whole) {
    if (!narrow.matches || whole.length < 14) return yearsChart(whole);
    const box = el("div", {}, yearsChart(whole.slice(-12))), more = el("button", { type: "button", className: "more", onclick: () => { box.replaceChildren(yearsChart(whole)); more.remove(); } }, "Show All " + whole.length + " Years");
    return el("div", {}, box, more);
}
function yearsChart(whole) {
    const small = narrow.matches, wide = small ? 326 : 1100, high = small ? 220 : 250, gaps = whole.map(([year, own, index]) => [year, (own - index) * 100]), most = Math.max(...gaps.map((one) => Math.abs(one[1])), 2), over = Math.max(...gaps.map((one) => one[1]), 0), under = Math.max(...gaps.map((one) => -one[1]), 0), scale = (high - 66) / Math.max(over + under, 2), middle = 20 + over * scale, step = Math.min(wide / gaps.length, small ? 60 : 110);
    const chart = svg("svg", { viewBox: "0 0 " + wide + " " + high, role: "img", "aria-label": "Points ahead of or behind the index: " + gaps.map(([year, gap]) => year + " " + signed(gap)).join(", ") });
    const loud = new Set(); // on a phone the largest ones, three on each side with room between them
    for (const side of [1, -1]) for (const [year, gap] of [...gaps].sort((a, b) => side * (b[1] - a[1]))) if (side * gap > 0.5 && [...loud].filter((one) => one.side === side).length < 3 && ![...loud].some((one) => one.side === side && Math.abs(one.year - year) < 3)) loud.add({ side, year });
    const named = new Set([...loud].map((one) => one.year));
    gaps.forEach(([year, gap], at) => {
        const x = at * step + step * 0.14, width = step * 0.72, tall = Math.abs(gap) * scale, up = gap > 0;
        chart.append(svg("rect", { x: x.toFixed(1), y: (up ? middle - tall : middle).toFixed(1), width: width.toFixed(1), height: Math.max(tall, 1).toFixed(1), rx: 2, fill: up ? "var(--up)" : "var(--down)" }));
        if (!small || gaps.length < 13 || named.has(year)) { chart.append(svg("text", { x: (x + width / 2).toFixed(1), y: (up ? middle - tall - 6 : middle + tall + 15).toFixed(1), "text-anchor": "middle", class: "v" }, signed(gap, small && gaps.length > 7 ? 0 : 1))); }
        if (!small || gaps.length < 8 || (gaps.length - 1 - at) % (gaps.length < 13 ? 3 : 6) === 0) chart.append(svg("text", { x: Math.min(Math.max(x + width / 2, 14), wide - 14).toFixed(1), y: high - 2, "text-anchor": "middle", class: "y" }, String(year)));
    });
    chart.append(svg("line", { x1: 0, x2: (step * gaps.length).toFixed(1), y1: middle, y2: middle, stroke: "var(--edge)" }));
    const told = el("p", { className: "note", role: "status" }, "Press a bar for both returns of its year.");
    whole.forEach(([year, own, index], at) => { const over = svg("rect", { x: (at * step).toFixed(1), y: 0, width: step.toFixed(1), height: high, fill: "transparent" }), tell = () => { told.textContent = year + ": the fund " + percent(own) + ", its index " + percent(index) + "."; }; over.addEventListener("pointerenter", tell); over.addEventListener("pointerdown", tell); chart.append(over); });
    return el("div", {}, chart, told);
}
function growthPart(fund, whole) { // ten years at first, more or fewer on request
    let run = 1;
    while (run < whole.length && whole.at(-1 - run)[0] === whole.at(-1)[0] - run) run += 1;
    if (run < 3) return null;
    const box = el("div", {}, growthChart(fund, whole, Math.min(run, 10))), title = el("h2", {}, "What $10,000 Became");
    if (run <= 5) return el("div", {}, title, box);
    const choices = [...new Set([5, Math.min(run, 10), run])], buttons = choices.map((long) => el("button", { type: "button", ariaPressed: String(long === Math.min(run, 10)), onclick: () => { box.replaceChildren(growthChart(fund, whole, long)); buttons.forEach((one, at) => { one.ariaPressed = String(choices[at] === long); }); } }, long + " Years"));
    return el("div", {}, el("div", { className: "span" }, title, el("div", { className: "pills", role: "group", ariaLabel: "Years shown" }, buttons)), box);
}
function growthChart(fund, whole, run) {
    const part = whole.slice(-run), start = part[0][0] - 1, lines = [2, 1].map((at) => part.reduce((all, one) => [...all, all.at(-1) * (1 + one[at])], [10000]));
    const small = narrow.matches, wide = small ? 326 : 640, high = small ? 220 : 290, right = 70, most = Math.max(...lines.flat()), x = (at) => at / run * (wide - right), y = (value) => 14 + (1 - value / most) * (high - 44);
    const chart = svg("svg", { viewBox: "0 0 " + wide + " " + high, role: "img", "aria-label": "$10,000 at the end of " + start + " became " + dollars(lines[1].at(-1)) + " in the fund and " + dollars(lines[0].at(-1)) + " in its index" });
    scale(chart, most, wide - right, y);
    for (let at = 0; at < run; at += 1) { // green where the fund lies above its index, red where below
        const [theirs, own] = lines, before = own[at] - theirs[at], after = own[at + 1] - theirs[at + 1], cut = before * after < 0 ? before / (before - after) : 1, mid = x(at + cut), level = y(own[at]) + (y(own[at + 1]) - y(own[at])) * cut;
        const part = (points, ahead) => chart.append(svg("polygon", { points: points.map((one) => one.map((it) => it.toFixed(1)).join(",")).join(" "), fill: ahead ? "var(--up)" : "var(--down)", opacity: 0.16 }));
        if (cut < 1) { part([[x(at), y(own[at])], [mid, level], [x(at), y(theirs[at])]], before > 0); part([[mid, level], [x(at + 1), y(own[at + 1])], [x(at + 1), y(theirs[at + 1])]], after > 0); } else part([[x(at), y(own[at])], [x(at + 1), y(own[at + 1])], [x(at + 1), y(theirs[at + 1])], [x(at), y(theirs[at])]], before + after > 0);
    }
    lines.forEach((line, at) => chart.append(svg("polyline", { points: line.map((value, step) => x(step).toFixed(1) + "," + y(value).toFixed(1)).join(" "), fill: "none", stroke: at ? "var(--ink)" : "var(--bars)", "stroke-width": 2.5, "stroke-linejoin": "round" })));
    const [low, top] = lines.map((line) => y(line.at(-1))), apart = Math.abs(low - top) < 16 ? (16 - Math.abs(low - top)) / 2 : 0;
    chart.append(svg("text", { x: wide - right + 6, y: (top + 4 + (top <= low ? -apart : apart)).toFixed(1), class: "v" }, dollars(lines[1].at(-1))), svg("text", { x: wide - right + 6, y: (low + 4 + (top <= low ? apart : -apart)).toFixed(1), class: "y" }, dollars(lines[0].at(-1))), svg("text", { x: 0, y: high - 2, class: "y" }, "End of " + start), svg("text", { x: wide - right, y: high - 2, "text-anchor": "end", class: "y" }, "End of " + part.at(-1)[0]));
    return el("div", {}, chart, el("div", { className: "key" }, el("span", {}, el("i", { css: { background: "var(--ink)" } }), "Fund"), el("span", {}, el("i", { className: "be" }), fund.index), el("span", {}, "Shaded: ahead or behind")));
}
function scale(chart, most, wide, y) { // lines at round sums, with their figures
    const step = [2000, 5000, 10000, 20000, 25000, 50000, 100000, 200000, 500000, 1000000].find((one) => most / one <= 4.5) ?? most;
    for (let at = 0; at <= most; at += step) { chart.append(svg("line", { x1: 0, x2: wide, y1: y(at).toFixed(1), y2: y(at).toFixed(1), stroke: "var(--line)" })); if (at) chart.append(svg("text", { x: 0, y: (y(at) + (at === 10000 ? 14 : -5)).toFixed(1), class: "y" }, "$" + many(at))); }
}
const dollars = (value) => "$" + many(Math.round(value / 100) * 100);
const became = (rate, long) => "$" + many(Math.round(10000 * (1 + rate) ** long / 100) * 100);
function recordBlock(fund, record) {
    const { whole, out } = record, ahead = whole.filter((one) => one[1] > one[2]).length;
    if (!whole.length) return block("w12", "No Yearly Returns Yet", say("The fund’s prospectus shows no full year that can be held against its index."));
    const level = whole.every((one) => Math.abs(one[1] - one[2]) <= LEVEL);
    return block("w12", level ? "Level With Its Index Every Year" : "Ahead of Its Index in " + ahead + " of " + whole.length + (whole.length === 1 ? " Year" : " Years"), say(level ? "Never more than 0.25 points from the " + fund.index + " in " + whole.length + (whole.length === 1 ? " year" : " years") + ", after fees." : "Points ahead of or behind the " + fund.index + " in each year, after fees."), level ? null : yearsPart(whole),
        el("div", { className: "sides" }, el("table", {}, el("thead", {}, el("tr", {}, ["Average a Year", "Fund", "Index", "Difference"].map((one) => el("th", { scope: "col" }, one)))), el("tbody", {}, out.map(([long, own, index], at) => el("tr", {}, el("th", { scope: "row" }, long + (long === 1 ? " year" : " years") + (at ? "" : " to " + record.last)), el("td", {}, percent(own), el("small", {}, became(own, long))), el("td", {}, percent(index), el("small", {}, became(index, long))), el("td", {}, signed((own - index) * 100))))))));
}
function everyYear(fund, record, middle) {
    const { whole } = record;
    if (whole.length < 2) return null;
    const fees = new Map(fund.fees), rows = whole.map(([year, own, index], at) => { const five = whole.slice(at - 4, at + 1), full = at >= 4 && five[0][0] === year - 4; return [year, own, index, own - index, middle?.[year] ?? null, full ? grown(five, 1) - grown(five, 2) : null, fees.get(year) ?? null]; }).reverse();
    const heads = ["Year", "Fund", "Index", "Difference", "Typical Fund", "Five-Year Lead", "Fee"], line = ([year, own, index, gap, mid, five, fee]) => el("tr", {}, el("th", { scope: "row" }, String(year)), [percent(own), percent(index), signed(gap * 100), mid === null ? "–" : percent(mid), five === null ? "–" : signed(five * 100), fee === null ? "–" : percent(fee, 2)].map((one) => el("td", {}, one)));
    const fives = rows.map((one) => one[5]).filter((one) => one !== null), body = el("tbody", {}, rows.slice(0, 10).map(line)), more = rows.length > 10 ? el("button", { type: "button", className: "more", onclick: () => { body.append(...rows.slice(10).map(line)); more.remove(); } }, "Show All " + rows.length + " Years") : null;
    const save = el("button", { type: "button", className: "more", onclick: () => { const text = [heads.join(","), ...rows.map((row) => row.map((one, at) => (one === null ? "" : at ? (one * 100).toFixed(2) : one)).join(","))].join("\n"), link = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: (fund.ticker || fund.who) + "-years.csv" }); link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 1000); } }, "Download as a Table");
    return block("w12", fives.length > 1 ? "Ahead Over " + fives.filter((one) => one > 0).length + " of " + fives.length + " Spans of Five Years" : "Every Year", say("Every calendar year after fees." + (narrow.matches ? " Swipe for more figures." : "") + " Five-year lead: points a year ahead of the index over the five years up to then."), el("div", { className: "sides every" }, el("table", {}, el("thead", {}, el("tr", {}, heads.map((one) => el("th", { scope: "col" }, one)))), body)), el("div", { className: "two open" }, more, save), note("Typical fund: half of today’s " + kinds[fund.kind] + " did better, half worse. Funds that closed are missing from it, so it looks a little better than it was. Fee of the cheapest share class, by the year of the prospectus."));
}
function pastBlock(fund) {
    if (!fund.past.some((one) => one[2] === "kept up" || one[2] === "behind")) return null; // nothing can be said yet
    const RESULT = { "kept up": ["Kept Up", "good"], behind: ["Behind", "bad"], early: ["Too Early", "early"], gone: ["No Figure", ""], "no figure": ["No Figure", ""] };
    const missing = []; for (let year = fund.past[0][0]; year < fund.past.at(-1)[0]; year += 1) if (!fund.past.some((one) => one[0] === year)) missing.push(year);
    const known = fund.past.filter((one) => one[2] === "kept up" || one[2] === "behind"), high = known.filter((one) => "AB".includes(one[1])), low = known.filter((one) => "DE".includes(one[1]));
    const kept = (some) => some.filter((one) => one[2] === "kept up").length;
    const text = [high.length ? "After its " + high.length + " grades of A or B it kept up " + kept(high) + (kept(high) === 1 ? " time." : " times.") : "", low.length ? "After its " + low.length + " grades of D or E it kept up " + kept(low) + (kept(low) === 1 ? " time." : " times.") : ""].filter(Boolean).join(" ").replace(/its 1 grades/g, "its one grade") || "Its known grades were all C.";
    return block("w12", "What Our Grade Would Have Said Each Year", say(text + " One fund proves little, and the five-year spans overlap."), el("div", { className: "past" }, fund.past.map(([year, given, result]) => el("div", {}, String(year), letter(given), el("span", { className: RESULT[result][1] }, RESULT[result][0])))), note("Worked out now, with only what had been filed by June 30 of each year. The result is that of the five full years after it." + (missing.length ? " The SEC’s data has too little on it for " + missing.join(", ") + "." : "")));
}
const tied = (text) => text.replace(/\b(Mr|Ms|Mrs|Dr|Jr|Sr|[A-Z])\. /g, "$1.\u00a0"); // so that a sentence doesn't end after a title
function leavingWords(fund) { // the sentence that says who leaves, without a table that stands before it
    const said = (fund.leaves && tied(fund.managers).split(/(?<=\.) /).find((one) => /retire|no longer|step down|cease|depart|leave/i.test(one))) || "";
    const short = said.length < 200 ? said : [...said.matchAll(/(?:Effective |[A-Z][^ ]+ (?:[A-Z]\.\u00a0)?[A-Z][^ ]+ (?:has announced|will |intends|expects|is expected))/g)].map((one) => said.slice(one.index)).find((one) => one.length < 260) ?? "";
    return short.replace(/^[*†‡ ]+/, "");
}
function leaverSince(fund) { // how much of the record was made under the one who leaves, if the table of managers says so
    const words = tied(fund.managers), named = leavingWords(fund).match(/\b((?!(?:It|He|She|They|This|Fund)\b)[A-Z][\wÀ-ž’'-]+),? (?:\w+ )?(?:has announced|will|intends|expects|is expected|no longer)/)?.[1], place = named ? words.indexOf(named) : -1;
    const year = place < 0 ? 0 : Number(words.slice(place + named.length, place + named.length + 160).match(/^(?:(?!Effective|will|announced).)*?\b((?:19|20)\d\d)\b/)?.[1] ?? 0), years = fund.years.filter((one) => one[0] >= year && one[1] !== null).length;
    if (!year || year >= fund.year || !years) return "";
    return named + " has been there since " + year + ": " + (years === fund.years.length ? "all " : "") + years + (years === fund.years.length ? "" : " of the " + fund.years.length) + " years shown here.";
}
function beside(fund, record) { // what counts most, with the cheapest fund on the same index beside it
    const like = fund.like, [long, own] = record.out.findLast((one) => one[0] <= 10) ?? [], mine = fund.taxes, theirs = like?.[4], ten = mine?.[0] === 10 && theirs?.[0] === 10;
    if (fund.plain || !like || !ten || long !== 10) return null;
    const other = like[1] || "Index fund", cell = (name, value, held, below) => el("div", {}, el("span", {}, name), el("b", {}, value), el("em", {}, other + " " + held), el("small", {}, below));
    return el("section", { className: "w12 facts three" }, cell("Return a Year", percent(own), percent(theirs[1]), "ten years"), cell("Left After Taxes", percent(mine[2]), percent(theirs[2]), "top federal rate"), cell("Fee a Year", percent(-fund.signs[0][1], 2), percent(like[2], Math.abs(like[2] * 1e4 - Math.round(like[2] * 1e4)) > 0.01 ? 3 : 2), "cheapest class"));
}
function inShort(fund, record) { // what a reader takes away, in up to five sentences
    if (beside(fund, record)) return "Choosing it over an index fund is a bet on its managers" + (fund.leaves ? ", and they are changing." : ".");
    const [long, own, index] = record.out.findLast((one) => one[0] <= 10) ?? [], fee = "$" + Math.round(-fund.signs[0][1] * 10000);
    return [long ? "Over " + (long === 1 ? "its one year" : "the last " + word(long).toLowerCase() + " years") + " it returned " + percent(own) + " a year after fees, and the " + fund.index + " " + percent(index) + "." : "It has no full year behind it yet.",
        fund.plain ? "It is an index fund, made to match that index and not to beat it." : "",
        "It costs " + fee + " a year on every $10,000" + (fund.like && !fund.plain ? ", against $" + Math.max(1, Math.round(fund.like[2] * 10000)) + " in the index fund " + (fund.like[1] || fund.like[0]) + "." : "."),
        fund.plain ? "" : "Choosing it over an index fund is a bet on its managers" + (fund.leaves ? ", and they are changing." : ".")].filter(Boolean).join(" ");
}
function told(fund) {
    const whole = tied(fund.managers);
    if (fund.leaves || whole.length < 420) return el("p", { className: "quote" }, whole);
    return el("div", {}, el("p", { className: "quote" }, whole.slice(0, 300).replace(/\s\S*$/, " …")), el("details", {}, el("summary", {}, "All It Says About the Managers"), el("p", { className: "quote" }, whole)));
}
function managersBlock(fund, wide) {
    return block(wide, fund.leaves ? "A Change of Manager" : "Who Runs It", fund.managers ? told(fund) : say("We couldn’t match a passage on the managers to this fund for certain, so we show none."), note((fund.managers ? "Word for word from the prospectus filed on " + dayOf(fund.filed) + "." : "The grade knows nothing about managers.")));
}
function feeBlock(fund, across) {
    const fees = fund.fees.slice(-16);
    if (!fees.length) return null;
    const [, now] = fees.at(-1), first = fees[0], change = (now - first[1]) * 100, small = narrow.matches, wide = small ? 326 : 520, step = Math.min(wide / fees.length, 80), most = Math.max(...fees.map((one) => one[1])), chart = svg("svg", { viewBox: "0 0 " + wide + " 140", role: "img", "aria-label": "Yearly fee in percent: " + fees.map(([year, fee]) => year + " " + (fee * 100).toFixed(2)).join(", ") });
    const lowest = fees.findIndex((one) => one[1] === Math.min(...fees.map((it) => it[1]))), told = new Set([lowest, 0, small || lowest === fees.length - 3 ? 0 : fees.length - 2, fees.length - 1, fees.findIndex((one) => one[1] === most)]);
    fees.forEach(([year, fee], at) => {
        const x = at * step + step * 0.1, tall = most ? fee / most * 90 : 0, middle = Math.min(Math.max(x + step * 0.4, 15), wide - 15);
        chart.append(svg("rect", { x: x.toFixed(1), y: (118 - tall).toFixed(1), width: (step * 0.8).toFixed(1), height: Math.max(tall, 1).toFixed(1), rx: 2, fill: at === fees.length - 1 ? "var(--ink)" : "var(--bars)" }));
        if (told.has(at) && (at === 0 || at >= fees.length - 2 || (at > 1 && at < fees.length - 3) || (at === lowest && at < fees.length - 1))) { chart.append(svg("text", { x: middle.toFixed(1), y: (112 - tall).toFixed(1), "text-anchor": "middle", class: "v" }, (fee * 100).toFixed(2)), svg("text", { x: middle.toFixed(1), y: 136, "text-anchor": "middle", class: "y" }, String(year))); }
    });
    const moved = fees.length < 2 ? "" : Math.abs(change) < 0.005 ? " It is the same as in " + first[0] + "." : " In " + first[0] + " it was $" + Math.round(first[1] * 10000) + ".";
    return block(across, "It Costs $" + Math.round(now * 10000) + " a Year on Every $10,000", say("That is its cheapest share class; others can cost more." + moved), fees.length > 2 ? chart : null, fees.length > 2 ? note("Yearly fee in percent, after waivers, from each year’s prospectus.") : null);
}
function companyRow([name, ticker], part, most) {
    const logo = el("em", {}, name[0]);
    if (ticker) { const image = el("img", { alt: "" }); image.addEventListener("load", () => logo.replaceWith(image), { once: true }); image.src = "/logos/" + ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp"; }
    return el("li", {}, logo, el("b", {}, name), el("span", { className: "rank" }, el("i", { css: { width: part / most * 100 + "%" } })), el("b", { className: "n" }, percent(part)));
}
function ownsBlock(owns) {
    const share = new Map(), market = new Map();
    for (const [held, to] of [[owns.fund.held, share], [owns.market.held, market]]) for (let at = 0; at < held.length; at += 2) to.set(held[at], held[at + 1]);
    const top = [...share].sort((a, b) => b[1] - a[1]).slice(0, 10), shown = narrow.matches ? 5 : 10, same = [...share].reduce((all, [who, part]) => all + Math.min(part, market.get(who) ?? 0), 0), ten = top.reduce((all, one) => all + one[1], 0), isMarket = same > 0.97, sectors = Object.entries(owns.fund.sectors ?? {}).sort((a, b) => b[1] - a[1]).slice(0, 3);
    const row = ([who, part]) => companyRow(owns.names[who], part, top[0][1]);
    const list = el("ul", { className: "own" }, top.slice(0, shown).map(row)), more = top.length > shown ? el("button", { type: "button", className: "more", onclick: () => { list.append(...top.slice(shown).map(row)); more.remove(); } }, "Show All Ten") : null;
    return block("w6", isMarket ? "It Is the S&P 500" : same >= 0.2 ? Math.round(same * 100) + "% Overlap With the S&P 500" : "It Has Little in Common With the S&P 500", say((isMarket ? "Its companies and their shares are those of an S&P 500 fund. " : same >= 0.2 ? "That part of the money sits just as in an S&P 500 fund, which costs very little. " : "Only " + Math.round(same * 100) + "% of the money sits as it does in an S&P 500 fund. ") + "It owns " + many(owns.fund.count) + " companies, and the ten largest hold " + Math.round(ten * 100) + "% of the money."), sectors.length ? note("Largest sectors: " + sectors.map(([name, part]) => name + " " + Math.round(part * 100) + "%").join(", ") + ".") : null, list, more, el("p", { className: "note" }, "On " + dayOf(owns.fund.day) + ", from its ", el("a", { href: owns.fund.link, rel: "noopener" }, "list of holdings at the SEC"), "."));
}
function speaks(fund, record) {
    const good = [], bad = [], watch = [], beats = record.out.filter((one) => one[1] - one[2] > LEVEL), trails = record.out.filter((one) => one[1] - one[2] < -LEVEL), over = (some) => some.map((one) => one[0]).join(", ").replace(/, (\d+)$/, " and $1") + (some.length === 1 && some[0][0] === 1 ? " year" : " years");
    if (beats.length) good.push("Ahead of its index over " + over(beats) + ", after fees.");
    if (trails.length) bad.push("Behind its index over " + over(trails) + ", after fees.");
    const falls = record.whole.filter((one) => one[2] <= -0.1).sort((a, b) => a[1] - a[2] - b[1] + b[2]), tell = (one) => "In " + one[0] + ", when the index lost " + percent(-one[2], 0) + ", it " + (one[1] < 0 ? "lost " + percent(-one[1], 0) : "gained " + percent(one[1], 0)) + ".";
    if (falls.length && falls.at(-1)[1] - falls.at(-1)[2] >= 0.01) good.push(tell(falls.at(-1)));
    if (falls.length && falls[0][1] - falls[0][2] <= -0.01) bad.push(tell(falls[0]));
    const [fee, , , trading] = fund.signs, place = (rank) => Math.round(rank * 100);
    if (fee[0] >= 0.7) good.push("Cheaper than " + place(fee[0]) + " of 100 funds of its kind.");
    if (fee[0] <= 0.3) bad.push("More expensive than " + (100 - place(fee[0])) + " of 100 funds of its kind.");
    if (trading[1] !== null && trading[0] <= 0.2) bad.push("It trades more than " + (100 - place(trading[0])) + " of 100 funds of its kind.");
    if (trading[1] !== null && trading[0] >= 0.8) good.push("It trades less than " + place(trading[0]) + " of 100 funds of its kind.");
    if (fund.plain) { bad.push("It can’t beat its index by design: it holds the index, less the fee."); watch.push("The fee: it is nearly all that can part the fund from its index."); }
    if (fund.leaves) { watch.push("The next lists of holdings: does the fund change without that manager?"); }
    const [before, now] = fund.fees.slice(-2).map((one) => one[1]), [was, is] = fund.past.slice(-2).map((one) => one[1]);
    const lately = fund.fees.slice(-6), low = lately.reduce((all, one) => (one[1] <= all[1] ? one : all), lately[0] ?? [0, 0]);
    if (now !== undefined && now - low[1] >= 0.001) bad.push("The fee: it was " + percent(low[1], 2) + " in " + low[0] + " and is " + percent(now, 2) + " now.");
    else if (now !== undefined && Math.abs(now - before) >= 0.0005) watch.push("The fee: it went from " + percent(before, 2) + " to " + percent(now, 2) + " within a year.");
    if (is && was && was !== is) watch.push("The grade: it was " + was + " a year ago and is " + is + " now.");
    if (record.whole.length && record.whole.length < 10) watch.push("Only " + word(record.whole.length).toLowerCase() + (record.whole.length === 1 ? " year" : " years") + " can be compared, too few to tell skill from luck.");
    const part = (title, items) => items.length ? el("div", {}, el("h2", {}, title), el("ul", {}, items.map((one) => el("li", {}, one)))) : null;
    const parts = [part("In Its Favor", good), part("Against It", bad), part("Worth Watching", watch)].filter(Boolean);
    return parts.length ? el("section", { className: "w5 both" }, parts) : null;
}
COMPARE_HERE
let shownNow = null, part = "Summary";
function inParts(parts) {
    const grids = parts.map(([name, blocks]) => el("div", { className: "grid", hidden: name !== part, id: "part-" + name, role: "tabpanel" }, blocks.filter(Boolean)));
    $("shown").classList.toggle("other", part !== "Summary");
    const tabs = parts.map(([name], at) => el("button", { type: "button", role: "tab", ariaSelected: String(name === part), onclick: () => { part = name; $("shown").classList.toggle("other", name !== "Summary"); tabs.forEach((one, other) => { one.ariaSelected = String(other === at); grids[other].hidden = other !== at; }); } }, name));
    return [el("div", { className: "tabs", role: "tablist", ariaLabel: "Parts of the report" }, tabs), ...grids];
}
function oneFund(found) {
    const { fund, owns } = found, group = fund.plain ? "index" : fund.kind, odds = found.odds[group], record = spans(fund.years), [kept] = odds[fund.grade] ?? [];
    kinds = found.kinds;
    const FIFTH = { A: "top fifth", B: "second-best fifth", C: "middle fifth", D: "second-lowest fifth", E: "lowest fifth" };
    document.title = fund.name + ": BullArrow";
    $("all").hidden = false;
    const letterOf = fund.grade, quote = leavingWords(fund), since = leaverSince(fund);
    const oddsLine = (name, row, own) => el("div", { className: "line" + (own ? " own" : "") }, el("span", {}, name), oddsRow(row));
    const group2 = fund.plain ? "plain index funds" : kinds[fund.kind], article = letterOf === "A" || letterOf === "E" ? "an " : "a ";
    const gradeBlock = letterOf ? el("section", { className: "w5 card first" }, el("div", { className: "head" }, el("div", { className: "grade" + (fund.leaves ? " flag" : ""), title: "Grade " + letterOf }, letterOf), el("div", {}, el("h2", {}, FIFTH[letterOf].replace(/\b[a-z]/g, (one) => one.toUpperCase()) + ("AB".includes(letterOf) ? ", Yet Only " : ": ") + odds[letterOf][0] + " of 100 Kept Up"), null, fund.leaves ? el("p", { className: "small amber" }, "Earned before the change of manager") : null)),
        el("p", { className: "odd" }, "That is how many " + group2 + " with " + article + letterOf + " kept up with their index over five years."), el("div", { className: "lines" }, oddsLine("With " + article + letterOf, odds[letterOf], true), oddsLine("All", found.any[group]), narrow.matches ? null : letterOf === "E" ? oddsLine("With an A", odds.A) : oddsLine(fund.plain ? "C to E" : "With an E", odds.E)),
        el("div", { className: "key" }, el("span", {}, el("i", { className: "up" }), "Kept Up"), el("span", {}, el("i", { className: "be" }), "Fell Behind"), el("span", {}, el("i", { className: "go" }), "Closed or Merged")),
        note((fund.plain ? "An index fund trails its index by about its fee, here " + percent(-fund.signs[0][1], 2) + " a year. " : odds[letterOf][0] >= found.any[group][0] + 2 ? "This grade raised the odds, but didn’t make keeping up likely. " : odds[letterOf][0] <= found.any[group][0] - 2 ? "This grade made keeping up less likely, but some did. " : "This grade hardly changed the odds. ") + "Kept up: at most 0.25 points a year behind, over five years." + (fund.plain ? "" : " Index funds are left out.")))
        : el("section", { className: "w5 card" }, el("div", { className: "head" }, el("div", { className: "grade none" }, "–"), el("div", {}, el("h2", {}, "No Grade Yet"))), el("p", { className: "say" }, "Its prospectus gives fewer than three yearly returns that can be held against its index, too few to grade it."));
    const chart = growthPart(fund, record.whole), own = record.whole.map((one) => one[1]), worst = own.length ? Math.min(...own) : null, five = record.out.find((one) => one[0] === 5);
    const besides = beside(fund, record), lately = own.slice(-10), low = Math.min(...lately), yearOf = (value) => record.whole.find((one) => one[1] === value)[0];
    const facts = [besides ? null : ["Fee a Year", percent(-fund.signs[0][1], 2), "$" + Math.round(-fund.signs[0][1] * 10000) + " on every $10,000"], five ? ["Against Its Index", signed((five[1] - five[2]) * 100) + " pts", "a year, last five years"] : null, worst !== null && own.length > 2 ? ["Worst Year", percent(low), "in " + yearOf(low) + (low > worst ? "; " + percent(worst) + " in " + yearOf(worst) : "")] : null, fund.low ? ["Worst Quarter", percent(fund.low), "of up to ten years"] : null, fund.taxes && !besides ? ["Lost to Taxes", (( fund.taxes[1] - fund.taxes[2]) * 100).toFixed(1) + " pts", "a year over " + fund.taxes[0] + " years, outside a retirement account"] : null, own.length > 4 ? ["Yearly Ups and Downs", "±" + (swing(own.slice(-10)) * 100).toFixed(0) + " pts", "most years fell this close to its average"] : null].filter(Boolean);
    const compare = (more) => el("button", { type: "button", className: "more main" + more, onclick: () => { history.pushState(null, "", compareAddress(alone)); scrollTo(0, 0); route(); } }, fund.like ? "Compare With an Index Fund" : "Compare");
    const alone = [fund.ticker || fund.who, fund.like?.[1]].filter(Boolean);
    show(el("div", { className: "title" }, el("div", {}, el("p", { className: "kick" }, el("b", {}, fund.name), (fund.ticker ? " (" + fund.ticker + "), " : fund.family ? " of " + fund.family + ", " : ", ") + kinds[fund.kind].replace("funds of ", "") + (record.last ? ". Returns to " + record.last : "")), el("h1", {}, headline(fund, record))), compare("")),
        ...inParts([["Summary", [
            el("p", { className: "short w12" }, inShort(fund, record)), besides,
            fund.leaves ? el("p", { className: "alert w12" }, el("b", {}, "Change of manager. "), (quote ? "“" + quote + "”" : "The prospectus names a manager who leaves.") + (since ? " " + since : "") + " ", el("button", { type: "button", className: "link", onclick: () => [...document.querySelectorAll(".tabs button")].find((one) => one.textContent === "Holdings").click() }, "Who runs it now")) : null,
            fund.narrow ? el("p", { className: "alert plain w12" }, el("b", {}, "A broader index. "), "It buys one " + (fund.narrow === "place" ? "part of the world" : "industry") + ", but its prospectus holds it against the " + fund.index + ". Part of any gap comes from that, not from the managers.") : null,
            chart ? el("section", { className: "w7" }, chart, compare(" only")) : block("w7", "Too Young to Show Its Growth", say("It takes three full years that can be held against its index.")), gradeBlock,
            el("section", { className: "w12 facts" }, facts.map(([name, value, below]) => el("div", {}, el("span", {}, name), el("b", {}, value), el("small", {}, below)))),
            signsBlock(fund, record, found.cuts), speaks(fund, record)]],
        ["Record", [recordBlock(fund, record), pastBlock(fund), everyYear(fund, record, found.middle)]], ["Holdings", [...(owns?.fund?.held?.length ? [el("div", { className: "w6 col" }, managersBlock(fund, ""), feeBlock(fund, "")), ownsBlock(owns)] : [managersBlock(fund, "w6"), feeBlock(fund, "w6")])]], ["Proof", [fund.grade ? oddsBlock("w7", found, group, fund.grade) : null, el("div", { className: (fund.grade ? "w5" : "w12") + " col" }, block("", "How the Grade Is Made", say(MADE)), block("", "What This Doesn’t Prove", say("A grade speaks about groups of funds, not about this one. The three years we tested overlap, so they are fewer than three separate tests. A new manager or a new fee can change a fund overnight. This is information, not advice to buy or sell."), el("p", { className: "note" }, "Graded as of June " + fund.year + ". " + (owns?.fund?.held?.length ? "" : "We don’t collect this fund’s list of holdings yet. ") + "Sources: the fund’s prospectuses at the SEC, the ", el("a", { href: fund.link, rel: "noopener" }, "newest of " + dayOf(fund.filed)), ". Returns are for whole calendar years, of the share class with the longest record. The return is ranked by the plain average of its yearly gaps" + ", which can differ from the yearly gap shown, as that one compounds. Put together on " + dayOf(found.made) + ".")))]]]));
}

let all = null;
async function route() {
    const asked = new URLSearchParams(location.search).get("fund"), side = new URLSearchParams(location.search).get("compare");
    $("wait").textContent = "One moment…"; $("wait").hidden = false; $("shown").hidden = true; shownNow = null;
    if (asked) {
        const found = await ask("/admin/fund-reports/of?fund=" + encodeURIComponent(asked));
        if (found.error) { $("all").hidden = false; return failed(found.error); }
        shownNow = found; oneFund(found);
    } else if (side !== null) {
        all ??= await ask("/admin/fund-reports/names");
        const names = [...new Set(side.split(",").filter(Boolean))].slice(0, MOST_FUNDS), found = (await Promise.all(names.map((one) => ask("/admin/fund-reports/of?fund=" + encodeURIComponent(one))))).filter((one) => !one.error);
        if (all.error) { const text = all.error; all = null; return failed(text); }
        shownNow = found; sideBySide(found);
    } else {
        all ??= await ask("/admin/fund-reports/names");
        if (all.error) { const text = all.error; all = null; return failed(text); }
        everyFund(all);
    }
}
function open(ticker) { history.pushState(null, "", ticker ? "?fund=" + encodeURIComponent(ticker) : location.pathname); scrollTo(0, 0); route(); }
$("all").addEventListener("click", (event) => { event.preventDefault(); part = "Summary"; open(""); });
addEventListener("popstate", route);
narrow.addEventListener("change", () => { if (Array.isArray(shownNow)) sideBySide(shownNow); else if (shownNow) oneFund(shownNow); });
route();
</script></body></html>`.replace("COMPARE_HERE", () => COMPARE);
