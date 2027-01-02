// What admin.js sends at /admin: one file with its styles and its code. ONCE becomes a word that is new each time, without which the
// browser runs nothing, and FONT the address of the site's font. Everything that people typed, such as their names, is set as text
// and never as HTML. The other tabs ask desk.js.
// No backtick and no dollar sign with a brace can be in here, as the whole page is one text.

export const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Overview: BullArrow</title>
<style nonce="ONCE">
@font-face{font-family:Inter;font-weight:100 900;font-display:swap;src:url(FONT) format("woff2")}
:root{color-scheme:light;--page:#fff;--ink:#111;--muted:#595959;--line:#e2e2e2;--thin:#ececec;--edge:#b3b3b3;--soft:#f4f4f4;--rail:#ececec;--dim:#bdbdbd;--new:#111;--back:#a3c3ec;--good:#8fc7b0;--okbg:#dff1ea;--ok:#0b5a42;--ambg:#fbecc8;--am:#704708;--amber:#b7791f;--redbg:#fbdcd8;--red:#9c1f14;--fail:#cf2b2b}
:root[data-look=dark]{color-scheme:dark;--page:#0e0f10;--ink:#eceeee;--muted:#b4b8bb;--line:#34383b;--thin:#24282b;--edge:#5b6166;--soft:#1c2023;--rail:#2a2f33;--dim:#5b6166;--new:#eceeee;--back:#4f7cb8;--good:#3f8a6c;--okbg:#153d2e;--ok:#9fe0c3;--ambg:#46350f;--am:#f3cf86;--amber:#d99a3a;--redbg:#4d1f1b;--red:#f7aaa2;--fail:#e5635c}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--page);color:var(--ink);font:400 15px/1.45 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}
p,h1,h2,h3,dl,dd,dt,ul{margin:0;padding:0}h1,h2,h3{letter-spacing:-.02em;line-height:1.18;text-wrap:balance;font-weight:700;overflow-wrap:anywhere}h2{font-size:22px}h3{font-size:15px;letter-spacing:-.005em;font-weight:600}small{font-size:13px;line-height:1.35;color:var(--muted)}p,small{text-wrap:pretty}
button,input,select,textarea{font:inherit;color:inherit}button{cursor:pointer;background:none;border:0;padding:0;text-align:left}a{color:inherit;text-underline-offset:3px}:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.home{display:block;padding:14px 24px 0;font-weight:700;text-decoration:none}
.top{display:flex;align-items:center;gap:16px;padding:0 24px;height:56px;border-bottom:1px solid var(--line)}.top h1{font-size:20px;white-space:nowrap}
.tabs{display:flex;height:100%}.tabs a{display:flex;align-items:center;padding:2px 14px 0;color:var(--muted);font-weight:600;text-decoration:none;border-bottom:2px solid transparent;white-space:nowrap}.tabs a[aria-current]{color:var(--ink);border-color:var(--ink)}
.bp{max-width:1340px;margin:0 auto;padding:20px 24px 36px;display:grid;gap:18px;grid-template-columns:minmax(0,1fr)}.bp>*{min-width:0}
.c{border:1px solid var(--line);border-radius:18px;padding:22px 24px;min-width:0}.over{display:flex;justify-content:space-between;align-items:center;gap:10px 16px;flex-wrap:wrap;margin-bottom:14px}.over.bare{margin:0}.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.gap{margin-top:12px}.note{color:var(--muted)}.small{font-size:13px}
.lead{font-size:18px;line-height:1.4}.end{font-size:13px;color:var(--muted);line-height:1.5;padding:0 4px;max-width:900px}
.ic{flex:none;width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.bt{display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--edge);background:var(--page);border-radius:10px;min-height:42px;padding:0 15px;font-weight:600;font-size:14px;white-space:nowrap;text-decoration:none}.bt:hover{background:var(--soft)}.bt.main{background:var(--ink);color:var(--page);border-color:var(--ink)}.bt.bad{color:var(--red);border-color:var(--red)}.bt:disabled{opacity:.45;cursor:default}
.link{font-weight:600;text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--edge)}
.pills{display:flex;gap:7px;flex-wrap:wrap}.pills>*{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:9px;min-height:36px;padding:0 12px;font-size:14px;font-weight:500;white-space:nowrap;text-decoration:none}.pills [aria-current],.pills [aria-pressed=true]{border-color:var(--ink);background:var(--soft);font-weight:600}
.tag{display:inline-block;border-radius:6px;padding:1px 8px;font-weight:600;font-size:13px;line-height:1.5;white-space:nowrap;background:var(--rail)}.tag.g{background:var(--okbg);color:var(--ok)}.tag.a{background:var(--ambg);color:var(--am)}.tag.r{background:var(--redbg);color:var(--red)}
input,textarea,select{border:1px solid var(--edge);border-radius:10px;padding:8px 12px;min-height:42px;width:100%;background:var(--page)}textarea{min-height:150px;resize:vertical;display:block}input[type=checkbox]{width:20px;min-height:20px;height:20px;margin:0;accent-color:var(--ink);flex:none}input[type=file]{padding:6px}::file-selector-button{font:inherit;font-weight:600;font-size:14px;color:inherit;background:var(--page);border:1px solid var(--edge);border-radius:7px;padding:3px 12px;margin-right:12px;cursor:pointer}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);padding:8px 0}.kpi a{display:flex;flex-direction:column;border-left:1px solid var(--thin);padding:12px 24px;text-decoration:none}.kpi a:first-child{border:0}.kpi b{font-size:42px;line-height:1.05;letter-spacing:-.04em;min-height:44px}.kpi span{font-weight:600;margin-top:4px}.kpi a:hover span{text-decoration:underline;text-underline-offset:3px}.kpi .am,.am{color:var(--am)}.kpi .wait,.big.wait{color:var(--dim)}
.sg{display:grid;grid-template-columns:minmax(0,1.62fr) minmax(0,1fr);gap:18px}.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}.half{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px}.three>.c{display:flex;flex-direction:column}.three .bt{align-self:flex-start;margin-top:auto}.three h2{font-size:20px}
.due{display:flex;gap:10px 16px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:var(--ambg);color:var(--am);border-radius:14px;padding:12px 18px;font-weight:600}
.cv{display:block;position:relative;border-radius:12px;overflow:hidden;aspect-ratio:4/5;background:var(--rail);width:100%}.cv img{display:block;width:100%;height:100%;object-fit:cover}.cv .play{position:absolute;right:10px;bottom:10px;width:48px;height:48px;border-radius:50%;background:rgba(17,17,17,.84);display:grid;place-items:center}.cv .play svg{width:20px;height:20px;fill:#fff;margin-left:3px}button.cv{cursor:zoom-in}
.dec{display:grid;grid-template-columns:268px minmax(0,1fr);gap:28px}.dec .tx{display:flex;flex-direction:column;min-width:0}.dec h2{font-size:28px;margin-top:2px}.dec .say{margin-top:12px;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}.dec dl{margin-top:14px}.dec .row{margin-top:auto;padding-top:14px}
.fa{display:block}.fa>div{display:grid;grid-template-columns:130px minmax(0,1fr);gap:12px;padding:9px 0;border-top:1px solid var(--thin)}.fa dt{color:var(--muted)}.fa dd{font-weight:600;overflow-wrap:anywhere}.fa .plain dd{font-weight:400}
.que{display:flex;gap:8px;margin:20px -5px 0;padding:18px 5px 5px;border-top:1px solid var(--thin);overflow:hidden}.que button{flex:1 1 0;min-width:0;max-width:72px;border-radius:8px;overflow:hidden;aspect-ratio:4/5;opacity:.55;background:var(--rail)}.que [aria-pressed=true]{opacity:1;box-shadow:0 0 0 2px var(--page),0 0 0 4px var(--ink)}.que button:hover{opacity:1}.que img{display:block;width:100%;height:100%;object-fit:cover}
.run{display:flex;flex-direction:column}.run h2{margin-bottom:8px}.run>.ln{flex:1}.ln{display:grid;grid-template-columns:36px minmax(0,1fr) auto;gap:13px;align-items:center;width:100%;min-height:60px;border-top:1px solid var(--thin);padding:7px 0;text-decoration:none}h2+.ln{border-top:0}.ib{width:36px;height:36px;border-radius:10px;background:var(--soft);display:grid;place-items:center}.ln b{display:block;font-weight:600}.ln small{display:block;overflow-wrap:anywhere}a.ln:hover b{text-decoration:underline;text-underline-offset:3px}.run .fold{display:none}
.gr{display:grid;grid-template-columns:330px minmax(0,1fr);gap:40px}.gr>*{min-width:0}.gr h2{font-size:28px}.gr h2+p{margin-top:8px}.gr .fa{margin-top:18px}
.ms{display:grid;margin-top:16px}.ms button{display:grid;grid-template-columns:1fr auto;align-items:baseline;border-top:1px solid var(--thin);padding:9px 12px}.ms b{font-size:24px;letter-spacing:-.03em}.ms span{font-weight:500}.ms [aria-pressed=true]{background:var(--soft);box-shadow:inset 3px 0 var(--ink)}
.chart{display:block;width:100%;height:auto;overflow:visible}.chart text{font-size:13px;fill:var(--muted)}.chart .n{fill:var(--ink);font-weight:600;font-size:17px}.chart .base{stroke:var(--edge)}.chart .one{fill:var(--dim)}.chart .best,.chart .new{fill:var(--new)}.chart .old{fill:var(--back)}.chart .hit{fill:transparent}.chart g:hover .hit{fill:var(--soft)}.chart g .tip{opacity:0}.chart g:hover .tip{opacity:1}.chart.many g:hover~.n{opacity:0}
.key{display:flex;gap:6px 18px;flex-wrap:wrap;font-size:13px;color:var(--muted)}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}.key .new{background:var(--new)}.key .old{background:var(--back)}
.fn{display:grid;gap:13px;margin-top:16px}.fn>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px}.fn b{font-weight:600}.fn svg,.meter{grid-column:1/-1;display:block;width:100%;height:10px}.fn rect,.meter rect{fill:var(--muted)}.fn .all,.meter .all{fill:var(--rail)}
.big{font-size:42px;font-weight:700;letter-spacing:-.04em;line-height:1;margin:14px 0 6px}.big small{font-size:16px;letter-spacing:0;font-weight:500;margin-left:8px}
.av{width:34px;height:34px;border-radius:50%;background:var(--rail);display:grid;place-items:center;font-weight:600;font-size:13px;flex:none}.pe{display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:11px;align-items:center;min-height:52px;border-top:1px solid var(--thin);text-decoration:none}.pe:first-child{border-top:0}.pe b,.pe small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.pe b{font-weight:600}.pad{padding:8px 0 18px}a.pe:hover b{text-decoration:underline;text-underline-offset:3px}
.co>div{display:grid;grid-template-columns:150px minmax(0,1fr) auto;gap:4px 14px;align-items:center;min-height:48px;padding:6px 0;border-top:1px solid var(--thin)}.co>div:first-child{border-top:0}.co b{font-weight:600;text-align:right}.co .name{font-weight:500}.co .meter{max-width:360px;margin-top:6px}.three .co>div{grid-template-columns:minmax(0,1fr) auto}
.to a{display:flex;gap:12px;align-items:center;min-height:49px;border-top:1px solid var(--thin);text-decoration:none;font-weight:600}.to a:first-child{border-top:0}.to a:hover{text-decoration:underline;text-underline-offset:3px}
table{width:100%;border-collapse:collapse}th,td{padding:11px 12px;text-align:left;border-top:1px solid var(--thin);vertical-align:top}thead th{border-top:0;font-weight:500;color:var(--muted);font-size:13px;white-space:nowrap}th:first-child,td:first-child{padding-left:0}th:last-child,td:last-child{padding-right:0}td+td,th+th{border-left:1px solid var(--thin)}td b{font-weight:600}.right,.days th+th,.days td+td{text-align:right}.wide{overflow-x:auto}.wide td{white-space:nowrap}
.wk{display:grid;grid-template-columns:340px minmax(0,1fr);border:1px solid var(--line);border-radius:18px;overflow:hidden;min-height:640px}.wk>*{min-width:0}.ls{border-right:1px solid var(--line)}.fl{padding:16px;display:grid;gap:10px;border-bottom:1px solid var(--line)}.find{display:flex;gap:8px}.ls>p{padding:14px 16px}.ls .pages{padding:12px 16px}.pages{justify-content:space-between}
.rw{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:12px;align-items:center;width:100%;border-bottom:1px solid var(--thin);padding:9px 16px;min-height:60px;text-decoration:none}.rw:hover{background:var(--soft)}.rw[aria-current]{background:var(--soft);box-shadow:inset 3px 0 var(--ink)}.rw b{display:block;font-weight:600;line-height:1.3;overflow-wrap:anywhere}.rw small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.rw .cv{width:44px;border-radius:7px}.grp{padding:12px 16px 6px;color:var(--muted);font-size:13px;font-weight:500}
.md{padding:22px 28px 30px}.md h2{font-size:25px}.md h3{margin:24px 0 6px}.back{display:none}.hp{display:flex;gap:14px;align-items:center}.hp .av{width:52px;height:52px;font-size:18px}.hp>div{flex:1;min-width:0;overflow-wrap:anywhere}.none{display:grid;place-items:center;align-content:center;text-align:center;gap:8px;min-height:100%;padding:40px 20px}.none h2{font-size:24px}.none p{max-width:460px}
.tell{border-radius:12px;background:var(--soft);padding:13px 16px}.act{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.act button{border:1px solid var(--line);border-radius:12px;padding:14px;min-height:92px}.act button:hover{border-color:var(--ink)}.act button:disabled{opacity:.5}.act b,.act small{display:block}.act b{font-weight:600}.act .x b{color:var(--red)}.sure{display:flex;gap:8px;margin-top:10px}
.box{border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin-top:10px}.box h3{margin:0 0 8px}.box h4{font-size:14px;font-weight:600;margin:14px 0 4px;padding:0}.stocks{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}.stocks li{border:1px solid var(--line);border-radius:8px;padding:4px 10px;margin:0}.stocks .link{margin-left:8px;font-size:13px}.box .pages{margin-top:14px}.box td .link{font-size:13px}.box input{min-width:90px}
.pw{display:grid;grid-template-columns:290px minmax(0,1fr);gap:28px;margin-top:16px}.pw>*{min-width:0}.pw h3:first-child{margin-top:0}.said{white-space:pre-wrap;overflow-wrap:anywhere}.thumbs{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:8px}.thumbs .cv{border-radius:8px}.pw .fa>div{grid-template-columns:116px minmax(0,1fr)}.links{font-size:14px;letter-spacing:-.01em;display:flex;gap:2px 12px;align-items:center;flex-wrap:wrap}
.form{display:grid;gap:16px;max-width:640px}.form label>span{display:block;font-weight:600;margin-bottom:4px}.checks{display:flex;gap:8px 20px;flex-wrap:wrap}.checks label{display:flex;gap:8px;align-items:center;min-height:36px}.four{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.sh{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:22px 16px}.sh a{display:flex;flex-direction:column;align-items:flex-start;text-decoration:none}.sh b{margin:10px 0 2px;line-height:1.3;font-weight:600}.sh .tag{margin-top:6px}.sh a:hover b{text-decoration:underline;text-underline-offset:3px}
.post{display:flex;gap:12px;align-items:center}.post .cv{width:44px;flex:none;border-radius:7px}.post small,.post b{display:block}.results td{vertical-align:middle}.results .strong{font-weight:600}.figs{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.figs b{display:block;font-size:34px;line-height:1.15;letter-spacing:-.03em}.figs.few b{font-size:20px}.figs span{color:var(--muted);font-size:13px}
.cal .r{display:grid;grid-template-columns:200px minmax(0,1fr) 64px;gap:4px 18px;align-items:center;padding:5px 0}.cal .r>b{font-weight:600}.cal .ct{text-align:right}.dy{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px}.dy i,.key .s{background:var(--good)}.dy i{height:30px;border-radius:6px}.dy .none,.key .none{background:var(--rail);display:inline-block;min-height:0;padding:0}.dy .none{display:block}.dy .before,.key .before{background:none;border:1px dashed var(--dim)}.dy .missing,.key .missing{background:none;border:2px solid var(--amber)}.dy .later,.key .later{background:none;border:2px solid var(--dim)}.dy span{font-size:13px;color:var(--muted);white-space:nowrap;min-width:0}
.pf{display:grid;grid-template-columns:repeat(4,1fr);gap:0 26px}.pf .ib{width:38px;height:38px;background:var(--okbg);color:var(--ok);margin-bottom:12px}.pf .w .ib{background:var(--ambg);color:var(--am)}.pf b,.pf small{display:block}.pf b{font-size:17px;letter-spacing:-.01em}
.jb{display:grid;grid-template-columns:1fr 1fr;gap:0 44px}.jb>div{display:grid;grid-template-columns:14px minmax(0,1fr) auto 92px;gap:10px;align-items:center;min-height:54px;padding:6px 0;border-top:1px solid var(--thin)}.jb b{display:block;font-weight:600}.jb .when{text-align:right}.jb .when a{display:block}.dt{display:flex;gap:4px;justify-content:flex-end}.dt i,.key .ok,.key .f{width:12px;height:12px;border-radius:4px;background:var(--good)}.dt .f,.key .f{background:var(--fail)}.st{width:12px;height:12px;border-radius:50%;background:var(--good)}.st.a{background:var(--amber);border-radius:3px}.st.r{background:var(--fail);border-radius:3px}.st.u{background:var(--dim)}
details summary{cursor:pointer;font-size:19px;font-weight:700;letter-spacing:-.02em}details .wide{margin-top:12px}details details summary,.posts summary{font-size:15px;font-weight:600;letter-spacing:0;min-height:44px;display:flex;align-items:center;text-decoration:underline;text-underline-offset:3px}
#said{position:fixed;left:50%;bottom:calc(var(--bottom-bar, 0px) + 24px);transform:translateX(-50%);background:var(--ink);color:var(--page);border-radius:11px;padding:12px 18px;max-width:min(560px,92vw);width:max-content;z-index:1002}
.large{width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;border:0;padding:16px;background:var(--page);color:var(--ink);flex-direction:column;gap:12px}.large[open]{display:flex}.large .row b{flex:1;min-width:0}.large img,.large video{flex:1;min-height:0;min-width:0;max-width:100%;object-fit:contain}
.phone{display:none}
@media(max-width:1100px){.sg,.three,.half,.pw{grid-template-columns:minmax(0,1fr)}.sh{grid-template-columns:repeat(4,minmax(0,1fr))}.wk{grid-template-columns:320px minmax(0,1fr)}.gr{grid-template-columns:260px minmax(0,1fr);gap:24px}.pw .show{max-width:330px}.act{grid-template-columns:1fr}.act button{min-height:64px}.jb{grid-template-columns:minmax(0,1fr)}}
@media(max-width:800px){body{font-size:16px}.computer{display:none!important}.phone{display:revert}.home{padding:12px 16px 0}.top{flex-wrap:wrap;height:auto;padding:12px 16px 0;gap:4px}.top h1{font-size:22px;width:100%}.tabs{width:100%;height:44px;justify-content:space-between}.tabs a{padding:2px 0 0;font-size:14.5px;letter-spacing:-.015em}
.bp{padding:14px 12px 24px;gap:12px}.c{padding:18px 16px;border-radius:16px}.sg,.three,.half{gap:12px}.lead{font-size:17px;padding:2px 4px}.bt{min-height:46px}input,select{min-height:46px}.pills>*{min-height:44px}.pills{gap:6px}.pills.long{flex-wrap:nowrap;overflow-x:auto;margin:0 -16px;padding:0 16px;scrollbar-width:none}.link{min-height:44px;display:inline-flex;align-items:center}
.kpi{grid-template-columns:1fr 1fr;padding:0}.kpi a{padding:13px 16px}.kpi a:nth-child(3){border-left:0}.kpi a:nth-child(n+3){border-top:1px solid var(--thin)}.kpi b{font-size:32px;min-height:34px}
.gr{grid-template-columns:minmax(0,1fr);gap:18px}.gr h2,.dec h2{font-size:23px}.dec{display:block}.dec>.cv{float:left;width:104px;margin:0 14px 6px 0}.dec .cv .play,.rw .play{width:36px;height:36px;right:6px;bottom:6px}.dec .tx{display:block}.dec h2{font-size:21px}.dec .say{font-size:15px;-webkit-line-clamp:3;margin-top:8px}.dec dl{clear:both;padding-top:10px;margin:0}.dec dl div:nth-child(3){display:none}.dec .row .bt{flex:1;padding:0 8px}.que{overflow-x:auto;scrollbar-width:none;margin:14px -16px 0 -5px;padding:16px 16px 5px 5px}.que button{flex:0 0 46px}
.run:not(.all) .fine{display:none}.run:not(.all) .fold{display:grid;text-align:left}.fa>div{grid-template-columns:112px minmax(0,1fr)}.big{font-size:38px}
.wk{display:block;min-height:0;border-radius:16px}.ls{border:0}.wk .md{display:none}.open .ls{display:none}.open .md{display:block;padding:6px 16px 20px}.back{display:inline-flex;align-items:center;font-weight:600;min-height:44px;text-decoration:none}.hp{flex-wrap:wrap}.md h2{font-size:22px}.pw .show{max-width:300px}.sure{flex-direction:column}
.wk .wide td{white-space:normal;overflow-wrap:anywhere;padding:10px 8px 10px 0;border-left:0}.sh{grid-template-columns:1fr 1fr;gap:20px 12px}.four{grid-template-columns:1fr 1fr}.days th,.days td{padding:11px 5px;font-size:14px}.days th{font-size:12px}.figs b{font-size:27px}.figs{gap:10px}.posts>div{padding:14px 0;border-top:1px solid var(--thin)}
.cal .r{grid-template-columns:minmax(0,1fr) auto;padding:0}.cal .dy{grid-column:1/-1;grid-row:2;margin-bottom:10px;gap:3px}.dy i{height:22px;border-radius:5px}.cal .ct{font-size:14px}.pf{grid-template-columns:1fr}.pf>div{display:grid;grid-template-columns:38px minmax(0,1fr);gap:0 13px;padding:12px 0;border-top:1px solid var(--thin)}.pf .ib{grid-row:1/3;margin:0}
.jb>div{grid-template-columns:14px minmax(0,1fr) auto;gap:2px 10px;padding:9px 0}.jb .dt{grid-column:2/-1;justify-content:flex-start}.dt i{width:10px;height:10px}.co>div{grid-template-columns:minmax(0,1fr) auto}.co>div>small,.co .use{grid-column:1/-1;grid-row:2}.large .row b{flex:1 0 100%}}
</style></head><body><main><a href="/" class="home">BullArrow</a>
<header class="top"><h1>Admin</h1><nav class="tabs" aria-label="Admin" id="tabs"><a href="#overview">Overview</a><a href="#visitors">Visitors</a><a href="#accounts">Accounts</a><a href="#marketing">Marketing</a><a href="#system">System</a></nav></header>
<div class="bp" id="tab"></div>
<div class="bp" id="accounts-tab" hidden><p class="lead" id="some">Accounts</p>
<div class="wk" id="work"><div class="ls"><div class="fl"><form class="find" id="find"><input id="q" type="search" placeholder="Name or email" aria-label="Name or email" autocomplete="off"><button class="bt">Search</button></form><div class="pills long" id="filters" role="group" aria-label="Which accounts"></div></div>
<p id="state" class="note" role="status">One moment…</p><div id="people"></div>
<div class="row pages" id="pages" hidden><button class="bt" id="before">Newer</button><span class="note" id="where"></span><button class="bt" id="after">Older</button></div>
<p class="note small" id="limit" hidden>This list ends after 1,000 accounts. Search finds the others.</p></div><div class="md" id="one"></div></div>
<section class="c"><details id="log"><summary>What Admins Did</summary><div class="wide" id="entries"></div></details></section>
<p class="end">One person who uses both Google and a password has two accounts. New sign-ups and changes can take a few seconds to show here.</p></div>
<div id="said" role="status" hidden></div></main>
<script nonce="ONCE" type="module">
const $ = (id) => document.getElementById(id);
const el = (tag, about = {}, ...inside) => { const one = Object.assign(document.createElement(tag), about); one.append(...inside.filter((it) => it !== null)); return one; };
const button = (text, press, look = "") => { const one = el("button", { type: "button", textContent: text, className: look === "link" ? look : ("bt " + look).trim() }); one.addEventListener("click", () => press(one)); return one; };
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

// ---------------------------------------------------------------- pieces that the tabs share

const plain = (name, about, ...inside) => { const one = document.createElementNS("http://www.w3.org/2000/svg", name); for (const [key, value] of Object.entries(about)) one.setAttribute(key, value); one.append(...inside); return one; };
const press = (text, to, look = "bt") => el("a", { href: to, textContent: text, className: look });
const small = (textContent, className = "note") => el("p", { className, textContent });
const box = (className, ...inside) => el("div", { className }, ...inside);
const card = (...inside) => el("section", { className: "c" }, ...inside);
const over = (title, ...more) => box("over", el("h2", { textContent: title }), ...more);
const tag = (textContent, look = "") => el("span", { className: "tag " + look, textContent });
const facts = (rows) => el("dl", { className: "fa" }, ...rows.filter(Boolean).map(([name, value, look = ""]) => box(look, el("dt", { textContent: name }), el("dd", {}, value))));
/** A button with more than words in it. */
const pressed = (className, go, ...inside) => { const one = el("button", { type: "button", className }, ...inside); one.addEventListener("click", () => go(one)); return one; };
const pills = (label, all, className = "pills") => { const it = el("div", { className }, ...all); it.setAttribute("role", "group"); it.setAttribute("aria-label", label); return it; };
const ICONS = { web: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18", price: "M4 17l5-6 4 3 7-8M15 6h5v5", job: "M20 12a8 8 0 1 1-2.5-5.8M20 3v4h-4", record: "M5 6a7 3 0 1 0 14 0a7 3 0 1 0-14 0M5 6v12c0 4 14 4 14 0V6M5 12c0 4 14 4 14 0", key: "M4 15a4 4 0 1 0 8 0a4 4 0 1 0-8 0M11 12l8-8M16 7l3 3", stamp: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 7v5l3 2", copy: "M8 10a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-8a2 2 0 0 1-2-2zM4 16V6a2 2 0 0 1 2-2h10", back: "M4 12a8 8 0 1 0 2.5-5.8M4 3v4h4", code: "M8 7l-5 5 5 5M16 7l5 5-5 5", table: "M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM3 10h18M9 10v9", percent: "M6 18L18 6M5 7a2 2 0 1 0 4 0a2 2 0 1 0-4 0M15 17a2 2 0 1 0 4 0a2 2 0 1 0-4 0", fund: "M4 20V10M10 20V4M16 20v-7M21 20H3", check: "M5 12l5 5L20 7", eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM9 12a3 3 0 1 0 6 0a3 3 0 1 0-6 0" };
const icon = (name) => plain("svg", { class: "ic", viewBox: "0 0 24 24", "aria-hidden": "true" }, plain("path", { d: ICONS[name] }));
const dateOf = (day) => new Date(Date.UTC(day.slice(0, 4), day.slice(4, 6) - 1, day.slice(6, 8))); // "20270104"
const short = (date) => date.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const long = (date) => date.toLocaleDateString("en-US", { month: "long", day: "numeric", timeZone: "UTC" });
const dayOf = (when) => new Date(when).toLocaleDateString("en-CA", { timeZone: "America/Chicago" }).replaceAll("-", "");
const central = (when) => new Date(when).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/Chicago" });
const many = (count, one, more) => number(count) + " " + (count === 1 ? one : more);
const face = (one) => el("span", { className: "av", ariaHidden: "true", textContent: (one.name || one.email || "?").split(/[\s.@]+/).filter(Boolean).slice(0, 2).map((word) => [...word][0].toUpperCase()).join("") });
let drawn = 0; // a tab that answers after another was opened must not cover it
async function tab(draw) {
    const mine = ++drawn, it = $("tab");
    if (!it.childElementCount) it.replaceChildren(small("One moment…", "lead"));
    try { const inside = await draw(); if (mine === drawn) it.replaceChildren(...inside.filter(Boolean)); } catch (error) { if (mine === drawn) it.replaceChildren(small(error.message, "lead")); }
}
/** Bars with a name and a number each, the longest first. whole: what the full width stands for. */
const bars = (rows, whole = rows[0]?.[1]) => box("fn", ...rows.map(([name, count]) => el("div", {}, el("span", { textContent: name }), el("b", { textContent: number(count) }), meter(count / whole))));
const meter = (part) => plain("svg", { class: "meter", viewBox: "0 0 400 10", preserveAspectRatio: "none", "aria-hidden": "true" }, plain("rect", { class: "all", width: 400, height: 10, rx: 4 }), ...(part > 0 ? [plain("rect", { width: Math.min(Math.max(400 * part, 4), 400), height: 10, rx: part > .025 ? 4 : 1 })] : []));

/** A bar for each day: rows of [day, number] or [day, new people, those who came back]. */
function chart(rows, name, high = 260) {
    const phone = innerWidth < 801, width = phone ? 330 : 700, height = phone ? 210 : high, base = height - 30, most = Math.max(...rows.map(([, ...all]) => all.reduce((one, other) => one + other)), 4), each = width / rows.length, few = each > 30;
    const out = plain("svg", { class: "chart" + (few ? "" : " many"), viewBox: "0 0 " + width + " " + height, role: "img", "aria-label": name + " per day: " + rows.map(([day, ...all]) => short(dateOf(day)) + " " + all.join(" and ")).join(", ") });
    const wide = Math.min(each * (few ? .62 : .74), 120), tops = rows.map(([, ...all]) => all.reduce((one, other) => one + other)), best = tops.lastIndexOf(Math.max(...tops)), every = Math.ceil((phone ? 62 : 92) / each), labels = [];
    rows.forEach(([day, ...all], n) => {
        const x = n * each + (each - wide) / 2, mid = Math.min(Math.max(x + wide / 2, 22), width - 22), one = plain("g", {}, plain("title", {}, short(dateOf(day)) + ": " + (all.length > 1 ? all[0] + " new, " + all[1] + " came back" : number(tops[n])))), sign = (shown, look) => plain("text", { class: look, x: mid, y: base - tops[n] * (base - 30) / most - 9, "text-anchor": "middle" }, shown);
        one.append(plain("rect", { class: "hit", x: n * each, y: 0, width: each, height: base }));
        let low = base;
        all.forEach((count, at) => {
            const tall = count * (base - 30) / most, r = Math.min(4, tall / 2, wide / 2);
            if (!count) return;
            const top = low - tall, gap = at && low < base ? 2 : 0;
            one.append(plain("path", { class: all.length > 1 ? (at ? "old" : "new") : n === best ? "best" : "one", d: "M" + x + " " + (low - gap) + "V" + (top + r) + "q0 " + -r + " " + r + " " + -r + "h" + (wide - 2 * r) + "q" + r + " 0 " + r + " " + r + "V" + (low - gap) + "z" }));
            low = top;
        });
        if (few || n === best) labels.push(sign(number(tops[n]), "n")); else one.append(sign(number(tops[n]), "n tip"));
        out.append(one);
        if ((rows.length - 1 - n) % every === 0) labels.push(plain("text", { x: mid, y: height - 8, "text-anchor": "middle" }, dateOf(day).toLocaleDateString("en-US", { ...(each > 90 && { weekday: "short" }), month: "short", day: "numeric", timeZone: "UTC" })));
    });
    out.append(plain("line", { class: "base", x1: 0, x2: width, y1: base, y2: base }), ...labels);
    return out;
}

// ---------------------------------------------------------------- the list of accounts

let page = 0, latest = 0, only = "", listed = false;
const statusOf = (one) => (one.blocked ? tag("Blocked", "r") : one.admin ? tag("Admin") : one.verified ? tag("Active", "g") : tag("Not Confirmed", "a"));
const ONLY = [["", "All"], ["new", "New This Week"], ["unconfirmed", "Not Confirmed"], ["blocked", "Blocked"]];

async function list() {
    const mine = ++latest, q = $("q").value.trim();
    listed = true;
    $("state").hidden = false; $("state").textContent = "One moment…";
    $("filters").replaceChildren(...ONLY.map(([what, name]) => { const one = pressed("", () => { only = what; page = 0; list(); }, name); one.setAttribute("aria-pressed", what === only); return one; }));
    try {
        const found = await ask("accounts?" + new URLSearchParams({ page, q, only }));
        if (mine !== latest) return;
        if (!q && !only) total = found.total;
        $("people").replaceChildren(...found.accounts.map((one) => {
            const row = pressed("rw", () => { location.hash = encodeURIComponent(one.id); }, face(one), el("span", {}, el("b", { textContent: one.name || one.email || one.id }), one.name ? el("small", { textContent: one.email }) : null), one.verified && !one.blocked && !one.admin ? el("small", { textContent: short(new Date(one.joined)), title: "Joined" }) : statusOf(one));
            row.dataset.id = one.id;
            return row;
        }));
        mark();
        $("state").textContent = found.accounts.length ? (q || only ? many(found.total, "account fits", "accounts fit") : "") : q || only ? "No account fits this." : "Nobody has an account yet.";
        $("state").hidden = !$("state").textContent;
        $("pages").hidden = found.pages < 2;
        $("where").textContent = "Page " + (found.page + 1) + " of " + found.pages;
        $("before").disabled = !found.page; $("after").disabled = found.page + 1 >= found.pages;
        $("limit").hidden = found.total <= 1000;
    } catch (error) {
        if (mine !== latest) return;
        listed = false;
        $("people").replaceChildren(); $("pages").hidden = true; $("state").textContent = error.message;
    }
}
const mark = () => { for (const one of $("people").children) if (one.dataset.id === $("one").dataset.id) one.setAttribute("aria-current", "true"); else one.removeAttribute("aria-current"); };
let counted = null, total = null; // how many are new and so on: several tabs show it, and Auth0 is asked once
const counts = () => (counted ??= ask("counts").catch(() => (counted = null)));
async function tell() {
    const say = (found) => $("some").replaceChildren(el("b", { textContent: total === null ? "Accounts" : many(total, "account.", "accounts.") }), found ? " " + number(found.week) + " new in 7 days, " + number(found.month) + " signed in within 30 days, " + number(found.blocked) + " blocked." : "");
    say(null); say(await counts());
}
$("find").addEventListener("submit", (event) => { event.preventDefault(); page = 0; list(); });
$("q").addEventListener("search", () => { if (!$("q").value) { page = 0; list(); } });
$("before").addEventListener("click", () => { page -= 1; list(); });
$("after").addEventListener("click", () => { page += 1; list(); });

// ---------------------------------------------------------------- the log

const LISTS = { "portfolio": "Portfolios", "portfolio-in": "Portfolios (India)", "watchlist": "Watchlist", "watchlist-in": "Watchlist (India)", "watchlists": "Named Watchlists", "watchlists-in": "Named Watchlists (India)", "reasons": "Reasons" };
const DID = { "marketing post": "Changed a post", "marketing add": "Added a post", "marketing numbers": "Typed in a post's numbers", "marketing network": "Added a network", list: "Looked through the accounts", open: "Opened the account", block: "Blocked it", unblock: "Unblocked it", "sign-out": "Signed them out", delete: "Deleted it", "bring-back": "Brought back a copy", "lost lists": "Brought back lost lists" };
const didOf = (entry) => (DID[entry.what] ?? "Changed: " + (LISTS[entry.what.slice(5)] ?? entry.what)) + (entry.done ? "" : " (didn't finish)");
function table(names, rows) { return el("table", {}, el("thead", {}, el("tr", {}, ...names.map((name) => el("th", { scope: "col", textContent: name })))), el("tbody", {}, ...rows.map((row) => el("tr", {}, ...row.map((it) => el("td", {}, it)))))); }
$("log").addEventListener("toggle", async () => {
    if (!$("log").open) return;
    try {
        const { log } = await ask("log");
        $("entries").replaceChildren(log.length ? table(["When", "Admin", "What", "Account"], log.map((it) => [time(it.at), it.admin, didOf(it), it.account || "–"])) : el("p", { className: "note", textContent: "Nothing yet." }),
            el("p", { className: "note small gap", textContent: "The newest 100. An account is only a short code here, the same as on its own page, so that nothing about a deleted person stays. Entries go after about a year." }));
    } catch (error) { $("entries").textContent = error.message; }
});

// ---------------------------------------------------------------- one account

const FIRST_NAME = "My Portfolio";
const moneyIn = (name) => (value) => (value == null ? "–" : (name.endsWith("-in") ? "₹" : "$") + Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 }));

/** One of the lists, to read or to change. Changes stay on this page until they are saved. */
function listBox(one, name) {
    const kept = one.lists[name], money = moneyIn(name), place = box("box");
    let value = parsed(kept.text), changing = false;
    const again = () => draw();
    const removal = (items, item, what) => { const it = button("Remove", () => { items.splice(items.indexOf(item), 1); draw(); }, "link"); it.setAttribute("aria-label", "Remove " + what); return it; };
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
        if (Array.isArray(value?.lists)) return value.lists.flatMap((it) => [el("h4", { textContent: it.name }), stocks(it.stocks ?? [])]);
        if (!Array.isArray(value?.lots)) return [el("p", { className: "note", textContent: "Saved in a form this page can't show." })];
        return (value.names ?? [FIRST_NAME]).flatMap((book, at) => {
            const mine = (items) => (items ?? []).filter((item) => (item.in ?? 0) === at), sales = mine(value.sales), own = mine(value.lots);
            return [el("h4", { textContent: book }), own.length ? lots(own) : el("p", { className: "note", textContent: "No holdings." }), ...(sales.length ? [el("p", { className: "note", textContent: "Past sales" }), lots(sales, true)] : [])];
        });
    }
    async function save(text, done) {
        try { await ask("account", { id: one.id, do: "save", name, rev: kept.rev, text }); say(done); await open(one.id); } catch (error) { say(error.message); }
    }
    function draw() {
        const canChange = Array.isArray(value) || Array.isArray(value?.lots) || Array.isArray(value?.lists);
        const form = el("form", {}, el("h3", { textContent: LISTS[name] ?? name }), ...content(), el("div", { className: "row pages" }, ...(changing ? [el("div", { className: "row" }, el("button", { className: "bt main", textContent: "Save Changes" }), button("Cancel", () => { value = parsed(kept.text); changing = false; again(); })),
            button("Remove Everything Here", () => { if (confirm("Remove everything under " + LISTS[name] + "? This can't be undone.")) save(null, "Removed."); }, "bad")] : canChange ? [button("Change", () => { changing = true; again(); })] : [])));
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            if ((value.lots ?? []).some((lot) => !(lot.shares > 0) || (lot.cost !== null && lot.cost !== undefined && !(lot.cost > 0)))) return say("Shares and prices have to be above zero. Leave a price empty if it isn't known.");
            save(JSON.stringify(value), "Saved. Their browsers show it the next time they open a page.");
        });
        place.replaceChildren(form);
    }
    draw();
    return place;
}

function actions(one) {
    const sure = box(""), all = box("act");
    const act = async (it, what, done, more = {}) => {
        it.disabled = true;
        try { await ask("account", { id: one.id, do: what, ...more }); say(done); return true; } catch (error) { say(error.message); return false; } finally { it.disabled = false; }
    };
    const choice = (title, text, go, look = "") => pressed(look, go, el("b", { textContent: title }), el("small", { textContent: text }));
    all.append(choice("Sign Out Everywhere", "Every device has to sign in again. Nothing is deleted.", async (it) => { if (confirm("Sign them out on every device?") && await act(it, "sign-out", "Signed out everywhere.")) open(one.id); }));
    if (!one.since) all.append(choice("Bring Back a Copy", "Their lists as they were on one of the last 30 nights.", async (it) => {
        it.disabled = true;
        try {
            const { copies } = await ask("copies?" + new URLSearchParams({ id: one.id }));
            if (!copies.length) return sure.replaceChildren(box("tell gap", "There is no copy of this account yet."));
            const pick = el("select", {}, ...copies.map((copy, n) => el("option", { value: n, textContent: (copy.before ? "Before a copy was brought back, " : "Night to ") + short(new Date(copy.day)) }))), go = el("button", { className: "bt main", textContent: "Bring It Back" }), form = el("form", { className: "sure" }, pick, go);
            pick.setAttribute("aria-label", "Which copy");
            form.addEventListener("submit", async (event) => { event.preventDefault(); const { day, before } = copies[pick.value]; if (await act(go, "bring-back", "Brought back. Their browsers show it the next time they open a page.", { day, before })) open(one.id); });
            sure.replaceChildren(box("tell gap", el("b", { textContent: "Which night? " }), "It replaces the lists they have now, and those are kept first, so you can undo it. Lists that the copy doesn't have stay.", form)); pick.focus();
        } catch (error) { say(error.message); } finally { it.disabled = false; }
    }));
    if (one.admin) return [all, small("This is an admin's account, so it can't be blocked or deleted here.", "note small gap")];
    all.append(one.blocked ? choice("Unblock", "They can sign in again and find their lists as they were.", async (it) => { if (await act(it, "unblock", "Unblocked.")) { listed = false; counted = null; list().then(tell); open(one.id); } })
        : choice("Block", "They can't sign in until you undo it. Their lists stay.", async (it) => { if (confirm("Block this account? You can undo it.") && await act(it, "block", "Blocked.")) { listed = false; counted = null; list().then(tell); open(one.id); } }, "x"));
    all.append(choice("Delete", "Everything they saved is gone for good.", () => {
        const typed = el("input", { type: "text", autocomplete: "off", placeholder: one.email || one.id }), last = el("button", { className: "bt bad", textContent: "Delete for Good", disabled: true });
        typed.setAttribute("aria-label", "Type " + (one.email || one.id) + " to delete this account");
        typed.addEventListener("input", () => { last.disabled = typed.value.trim().toLowerCase() !== (one.email || one.id).toLowerCase(); });
        const form = el("form", { className: "sure" }, typed, last);
        form.addEventListener("submit", async (event) => { event.preventDefault(); if (await act(last, "delete", "The account is deleted.", { sure: typed.value })) { gone.add(one.id); counted = null; listed = false; location.hash = "accounts"; } });
        sure.replaceChildren(box("tell gap", el("b", { textContent: "Type their address to delete the account. " }), "This can't be undone. They could still make a new one, so block somebody who should stay out.", form)); typed.focus();
    }, "x"));
    return [all, sure];
}

const gone = new Set();
let opened = 0;
const nobody = () => $("one").replaceChildren(box("none", el("h2", { textContent: "Choose an Account" }), small("You see what it has saved and can sign it out, block it or delete it. Each time you open one, it goes into the log.")));
async function open(id) {
    const mine = ++opened, back = press("← All Accounts", "#accounts", "back");
    if ($("one").dataset.id !== id) $("one").replaceChildren(small("One moment…"));
    $("one").dataset.id = id; mark();
    try {
        const one = await ask("account?" + new URLSearchParams({ id }));
        if (mine !== opened) return;
        const names = Object.keys(LISTS).filter((name) => { const it = parsed(one.lists?.[name]?.text ?? "null"); return it && (Array.isArray(it) ? it.length : (it.lots?.length || it.sales?.length || it.lists?.length || !(it.lots || it.lists))); });
        const month = new Date().toISOString().slice(0, 7), had = one.downloads?.month === month ? one.downloads.had.length : 0, emails = one.emails?.on ? (one.emails.waiting ? "Waiting for them to confirm" : one.emails.kind === "all" ? "On" : "On, warnings only") : "Off";
        $("one").replaceChildren(back, box("hp", face(one), el("div", {}, el("h2", { textContent: one.name || one.email || one.id }), el("span", { className: "note", textContent: one.name ? one.email : "" })), statusOf(one)),
            el("h3", { textContent: "About the Account" }), facts([["Signs In With", one.both ? "Google and email, joined by the member" : one.way], ["Joined", time(one.joined)], ["Last Sign-In", time(one.last)], ["Sign-Ins", number(one.times)], ["Last IP Address", one.address || "–"], ["Stock Emails", emails], one.since ? null : ["Excel This Month", number(had)], ["Short Name in the Log", one.code]]),
            el("h3", { textContent: "Saved Stocks" }), ...(one.since ? [box("tell", el("b", { textContent: "Opens " + long(new Date(one.since)) + ". " }), "The Privacy page promises members to say so before it starts.")] : names.length ? names.map((name) => listBox(one, name)) : [small("Nothing saved.")]),
            el("h3", { textContent: "What You Can Do" }), ...actions(one),
            el("h3", { textContent: "What Admins Did Here" }), box("wide", table(["When", "What", "Admin"], one.log.map((it) => [time(it.at), didOf(it), it.admin]))));
    } catch (error) {
        if (mine === opened) $("one").replaceChildren(back, el("p", { textContent: error.message }));
    }
}

// ---------------------------------------------------------------- what visitors did

const START = "20261229"; // the first day of the count in visitors.js
/** The days before today, 0 being yesterday, and what was counted on them. */
function daysOf(it) {
    const last = dateOf(dayOf(it.now)).getTime() - 864e5, at = (n) => new Date(last - n * 864e5).toISOString().slice(0, 10).replaceAll("-", ""), all = it.days ?? {};
    const of = (day, what) => all[day]?.[what] ?? 0, sum = (count, from, to) => { let out = 0; for (let n = from; n < to; n += 1) out += count(at(n)); return out; };
    return { at, of, sum, visits: (day) => of(day, "new") + of(day, "back"), since: (most) => Array.from({ length: most }, (_, n) => at(most - 1 - n)).filter((day) => day >= START), whole: at(13) >= START };
}
/** One line on how the last 7 days went against the 7 before, and the best day. */
function trendOf(about) {
    const { visits, sum, whole, since } = about, now = sum(visits, 0, 7), past = sum(visits, 7, 14), days = since(60), best = days.reduce((one, day) => (visits(day) >= visits(one) ? day : one), days[0]), from = new Date(dateOf(START).getTime() + 14 * 864e5);
    if (!days.length || !days.some(visits)) return ["No Visits Yet", "The first ones show up here the day after."];
    if (!whole) return [(since(7).includes(best) ? dateOf(best).toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" }) : long(dateOf(best))) + " Was the Best Day So Far", "From " + long(from) + " you see here whether a week beat the one before."];
    const note = many(now, "visit", "visits") + " in the last 7 days, " + number(past) + " in the 7 before.";
    return [!now ? "No Visits in the Last 7 Days" : past < 20 ? "Too Few Visits for a Trend" : now > past * 1.05 ? "More Visits Than the Week Before" : now < past * .95 ? "Fewer Visits Than the Week Before" : "About as Many Visits as the Week Before", note];
}

// ---------------------------------------------------------------- Overview

let measure = 0, chosen = ""; // the post on the card
const PRIVATE = [["table", "Company Financials", "/admin/history"], ["percent", "Takeover Odds", "/admin/takeovers"], ["fund", "Fund Reports with Grades", "/admin/fund-reports"], ["check", "Fund and Portfolio Check-Up", "/admin/check-up"], ["eye", "Company Watch", "/company-watch"]];
const moneyOf = (one) => "$" + number(one.low) + (one.high > one.low ? " to $" + number(one.high) : "");
const totalOf = (costs) => moneyOf({ low: costs.items.reduce((sum, one) => sum + one.low, 0), high: costs.items.reduce((sum, one) => sum + one.high, 0) });
const watched = (jobs) => jobs.filter((one) => one.state !== "fine");
const jobsSay = (jobs) => { const bad = watched(jobs), fine = jobs.length - bad.length; return [fine + " of " + jobs.length + " fine", bad.length ? tag(bad.length + " to Watch", "a") : tag("Fine", "g")]; };

async function overview() {
    const [it, desk] = await Promise.all([ask("overview"), ask("posts")]), about = daysOf(it), { at, of, sum, visits, whole } = about, waiting = () => desk.posts.filter(waits).sort(inOrder);
    const tile = (name, note, to, count = null) => {
        const one = el("a", { href: to }, el("b"), el("span"), el("small"));
        one.set = (count, name, note, look = "") => { [one.children[0].textContent, one.children[1].textContent, one.children[2].textContent, one.children[2].className] = [count === null ? "–" : number(count), name, note, look]; one.children[0].className = count === null ? "wait" : ""; };
        one.set(count, name, note);
        return one;
    };
    const now = sum(visits, 0, whole ? 7 : 14), past = sum(visits, 7, 14), change = Math.round((now / past - 1) * 100);
    const posts = tile("", "", "#marketing"), came = tile(whole ? "Visits in 7 Days" : "Visits Since " + short(dateOf(START)).replace(" ", "\u00a0"), !whole || past < 20 ? "Too early to compare" : change ? (change > 0 ? "Up " : "Down ") + Math.abs(change) + "% on the week before" : "As many as the week before", "#visitors", now), people = tile("New Accounts", "One moment…", "#accounts"), work = tile("Jobs to Watch", "One moment…", "#system");

    const next = card();
    const decide = async (it, slug, what, done) => { for (const one of next.querySelectorAll("button")) one.disabled = true; try { await ask("post", { slug, do: what }); say(done); Object.assign(desk, await ask("posts")); } catch (error) { say(error.message); } chosen = ""; drawNext(); };
    function drawNext() {
        const all = waiting(), post = all.find((one) => one.slug === chosen) ?? all[0], when = all.find((one) => one.when)?.when;
        posts.set(all.length, all.length === 1 ? "Post to Decide" : "Posts to Decide", all.length ? (when ? "Next is planned for " + whenOf(when)[0] : "None has a date yet") : "All decided");
        if (!post) return next.replaceChildren(box("none", el("h2", { textContent: "No Post Waits for You" }), small("New ones show up here."), press("Open the Plan", "#marketing")));
        const go = "#marketing/post/" + post.slug;
        next.replaceChildren(box("dec", cover(post, () => large(post, Math.max(post.files.findIndex(isSeen), 0))), box("tx", el("small", { textContent: "Next to decide, " + (all.indexOf(post) + 1) + " of " + all.length }), el("h2", { textContent: post.title }), el("p", { className: "say", textContent: post.text.replace(/\s*\n+\s*/g, " ") }),
            facts([["Planned for", post.when ? whenOf(post.when).join(", ") : "No date yet"], ["Goes to", namesOf(desk, post.networks) + ", by you"], ["What it is", post.about]]),
            box("row", press("Open It", go, "bt main"), button("Approve", (it) => decide(it, post.slug, "approve", "Approved. Nothing is posted yet.")), button("Not This One", (it) => decide(it, post.slug, "no", "Set aside. It stays in the library."))))),
            ...(all.length > 1 ? [box("que", ...all.slice(0, 12).map((one) => { const it = pressed("", () => { chosen = one.slug; drawNext(); }, one.cover ? el("img", { src: fileAt(one, "cover"), alt: "", loading: "lazy" }) : ""); it.setAttribute("aria-label", one.title); it.setAttribute("aria-pressed", one === post); return it; }))] : []));
    }
    drawNext();
    const due = desk.posts.filter((post) => post.state === "approved" && post.when && post.when.slice(0, 10).replaceAll("-", "") <= dayOf(it.now)).sort(inOrder);

    const line = (sign, name, note, state, to) => { const good = state.classList.contains("g"); return el("a", { href: to, className: "ln" + (good ? " fine" : "") }, el("span", { className: "ib" }, icon(sign)), el("span", {}, el("b", { textContent: name }), el("small", { textContent: note })), state); };
    const fine = tag("Fine", "g"), ok = () => fine.cloneNode(true), missing = it.build.missing ?? [], kept = it.records, old = Object.entries(it.prices).filter(([, when]) => when && it.now - Date.parse(when) > 5 * 864e5).map(([code]) => (code === "in" ? "India" : "the US"));
    const rows = {
        web: line("web", "Website", it.build.late ? "Not published since " + central(it.build.at) : missing.length ? many(missing.length, "stock page is missing", "stock pages are missing") + ": " + missing.slice(0, 6).join(", ") + (missing.length > 6 ? " and more" : "") : it.build.at ? "Published " + central(it.build.at) : "Answers", it.build.late ? tag("Late", "a") : missing.length ? tag(missing.length + " Missing", "a") : ok(), "#system"),
        prices: line("price", "Prices", old.length ? "More than five days old in " + old.join(" and ") : it.prices.us ? "US " + central(it.prices.us) : "From the last time the site was published", old.length ? tag("Old", "a") : ok(), "#system"),
        jobs: line("job", "Data Jobs", "One moment…", tag("…"), "#system"),
        records: line("record", "Records", !kept ? "The list can't be read. Nothing has to be lost" : kept.missing.length ? kept.missing.join(", ") + (kept.missing.length === 1 ? " misses a day" : " miss a day") : "No day missing since " + short(new Date(kept.first)), !kept ? tag("Not Read", "a") : kept.missing.length ? tag(kept.missing.length + " to Check", "a") : ok(), "#system/records"),
        copy: line("copy", "Second Copy", !kept ? "The list can't be read" : kept.problems ? many(kept.problems, "file", "files") + " couldn't be copied" : number(kept.files) + " files, " + central(kept.at), !kept ? tag("Not Read", "a") : kept.late ? tag("Late", "a") : kept.problems ? tag("Check", "a") : ok(), "#system/records"),
        key: line("key", "Sign-In", "One moment…", tag("…"), "#accounts"),
    };
    const run = card(), drawRun = () => {
        const all = Object.values(rows), good = all.filter((one) => one.classList.contains("fine"));
        run.className = "c run" + (run.dataset.all ? " all" : "");
        run.replaceChildren(el("h2", { textContent: "Is Everything Running?" }), ...all, ...(good.length ? [pressed("ln fold", () => { run.dataset.all = "1"; drawRun(); }, el("span", { className: "ib" }, icon("check")), el("span", {}, el("b", { textContent: good.length === all.length ? "Everything Runs" : "Everything Else" }), el("small", { textContent: "Show each" })), tag(good.length + " Fine", "g"))] : []));
    };
    drawRun();
    ask("copies").then(({ copies }) => { // only if something is wrong. Otherwise it stands with the records
        const wrong = troubleOf(copies);
        if (wrong) { rows.lists = line("copy", "Copy of People's Lists", wrong, tag("Check", "a"), "#system/records"); drawRun(); }
    }).catch(() => {});

    let accounts = null;
    const grown = card(), drawGrown = () => {
        const MEASURES = [["Visits", visits], ["New People", (day) => of(day, "new")], ["Came Back", (day) => of(day, "back")], ...(accounts ? [["New Accounts", (day) => accounts.days?.[day] ?? 0]] : [])], [name, count] = MEASURES[measure] ?? MEASURES[0], days = about.since(14), [title, note] = trendOf(about);
        grown.replaceChildren(box("gr", el("div", {}, el("h2", { textContent: title }), small(note), box("ms", ...MEASURES.map(([name, count], n) => { const one = pressed("", () => { measure = n; drawGrown(); }, el("span", { textContent: name }), el("b", { textContent: number(days.reduce((sum, day) => sum + count(day), 0)) })); one.setAttribute("aria-pressed", n === measure); return one; }))), el("div", {}, days.length ? chart(days.map((day) => [day, count(day)]), name, 310) : null)));
    };
    drawGrown();

    const newest = box("pad", small("One moment…")), money = it.costs;
    const costs = money ? [el("p", { className: "big" }, totalOf(money), el("small", { textContent: "a month" })), box("co pad", ...money.items.filter((one) => one.high).map((one) => el("div", {}, el("span", { textContent: one.name }), el("b", { textContent: moneyOf(one) }))), el("div", {}, el("span", { textContent: "All Else" }), el("b", { textContent: "Free so far" })))] : [small("The list of costs can't be read right now.", "note pad")];

    // What takes longer comes after the rest: GitHub says how the jobs went, and Auth0 takes few questions at a time
    ask("jobs").then(({ jobs }) => {
        if (!jobs) throw new Error();
        const bad = watched(jobs), [note, state] = jobsSay(jobs), again = bad.length > 0 && bad.every((one) => one.running);
        work.set(bad.length, bad.length === 1 ? "Job to Watch" : "Jobs to Watch", !bad.length ? "All finished well" : again ? "Running again now" : bad.slice(0, 2).map((one) => one.name).join(", ") + (bad.length > 2 ? " and more" : ""), bad.length ? "am" : "");
        rows.jobs = line("job", "Data Jobs", note, state, "#system");
    }).catch(() => { work.set(null, "Jobs to Watch", "Can't be read right now"); rows.jobs = line("job", "Data Jobs", "How they went can't be read right now", tag("Not Read", "a"), "#system"); }).then(drawRun);
    ask("accounts?page=0").then((found) => {
        total = found.total;
        newest.replaceChildren(...(found.accounts.length ? found.accounts.slice(0, 4).map((one) => el("a", { className: "pe", href: "#" + encodeURIComponent(one.id) }, face(one), el("span", {}, el("b", { textContent: one.name || one.email || one.id }), el("small", { textContent: one.way })), el("small", { textContent: short(new Date(one.joined)) }))) : [small("Nobody has an account yet.")]));
        return counts();
    }).then((found) => {
        if (!found) throw new Error();
        accounts = found;
        people.set(found.week, found.week === 1 ? "New Account" : "New Accounts", "In 7 days, " + number(total) + " in all");
        rows.key = line("key", "Sign-In", "Answers", ok(), "#accounts");
        drawGrown();
    }).catch((error) => { if (newest.textContent === "One moment…") newest.replaceChildren(small(error.message)); people.set(null, "New Accounts", "Can't be read right now"); rows.key = line("key", "Sign-In", "Didn't answer. Open this page again in a minute", tag("No Answer", "a"), "#accounts"); }).then(drawRun);

    return [due.length ? box("due", many(due.length, "post is due: ", "posts are due: ") + due.map((post) => post.title).join(", "), press("Open It", "#marketing/post/" + due[0].slug)) : null,
        el("section", { className: "c kpi" }, posts, came, people, work), box("sg", next, run), grown,
        box("three", card(el("h2", { textContent: "Newest Accounts" }), newest, press("See All Accounts", "#accounts")), card(el("h2", { textContent: "What It Costs" }), ...costs, press("See Costs and Limits", "#system/costs")),
            card(el("h2", { textContent: "Your Private Pages" }), box("to gap", ...PRIVATE.map(([sign, name, to]) => el("a", { href: to }, icon(sign), name)))))];
}

// ---------------------------------------------------------------- Visitors

const said = (text) => text.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
const PLACES = { "": "Home", "options": "Unusual Options", "portfolio": "Portfolio" };
/** What a page is called, from its address as visitors.js counts it: at./stock/AAPL, at./in/markets. */
function placeOf(what) {
    const path = what.slice(4), india = path === "in" || path.startsWith("in/"), [first, second] = (india ? path.slice(3) : path).split("/"), name = PLACES[first] ?? said(first);
    return (first === "stock" && second ? second.toUpperCase() : second ? said(second) + ", " + name : name) + (india ? " (India)" : "");
}
const storyOf = ([what, count, title]) => [(title ?? said(what.split(".").slice(2).join(".").replace(/^\d{4}-\d\d-\d\d-/, ""))) + (what.startsWith("read.in.") ? " (India)" : ""), count];
const RANGES = [["7 Days", 7], ["30 Days", 30], ["All", 3650]];
let range = 1, every = false;

async function people() {
    const it = await ask("visits?days=" + RANGES[range][1]), about = daysOf(it), { of, visits } = about, days = about.since(RANGES[range][1]), sum = (what) => days.reduce((all, day) => all + of(day, what), 0), all = days.reduce((sum, day) => sum + visits(day), 0);
    const ranges = pills("Time", RANGES.map(([name], n) => { const one = pressed("", () => { range = n; tab(people); }, name); one.setAttribute("aria-pressed", n === range); return one; }));
    if (!days.length) return [card(box("none", el("h2", { textContent: "No Visits Yet" }), small("The count starts on " + long(dateOf(START)) + ".")))];
    const best = days.reduce((one, day) => (visits(day) >= visits(one) ? day : one)), [trend, note] = trendOf(about), shown = [...days].reverse(), wide = innerWidth > 800;
    return [card(box("gr", el("div", {}, el("h2", { textContent: many(all, "Visit", "Visits") + " in " + many(days.length, "Day", "Days") }), small("One person counts once a day."),
        facts([["Best Day", short(dateOf(best)) + ", " + number(visits(best))], ["Came Back", number(sum("back")) + " of " + number(all)], ["Back in a Week", number(sum("returned")) + " of " + number(sum("new")) + " new people"], ["Trend", about.whole ? trend : "From " + short(new Date(dateOf(START).getTime() + 14 * 864e5))]])),
        el("div", {}, box("over", ranges, box("key", el("span", {}, el("i", { className: "new" }), "New"), el("span", {}, el("i", { className: "old" }), "Came Back"))), chart(days.slice(-90).map((day) => [day, of(day, "new"), of(day, "back")]), "New people and people who came back")))),
        box("half", card(el("h2", { textContent: "Do They Look Around?" }), bars([["Visits", all], ["Opened 3 pages or more", sum("looked")], ["Searched, screened or added a stock", sum("real")], ["Signed in", sum("account")]].sort((one, other) => other[1] - one[1]), Math.max(all, 1))),
            card(el("h2", { textContent: "Stories Opened Most" }), it.read.length ? bars(it.read.slice(0, 5).map(storyOf)) : small("Nothing counted in this time.", "note gap"))),
        card(el("h2", { textContent: "Pages Opened Most" }), it.opened.length ? bars(it.opened.map(([what, count]) => [placeOf(what), count])) : small(it.since.replaceAll("-", "") >= dayOf(it.now) ? "The count starts on " + long(new Date(it.since)) + ", the day the Privacy page gives." : "Nothing counted in this time.", "note gap")),
        card(over("Day by Day"), box("wide", el("table", { className: "days" }, el("thead", {}, el("tr", {}, ...["Day", "Visits", "New", "Back", "3+ Pages", ...(wide ? ["Searched", "Screener", "Watchlist", "Portfolio"] : []), "Signed In"].map((textContent) => el("th", { scope: "col", textContent })))),
            el("tbody", {}, ...shown.slice(0, every ? undefined : 14).map((day) => el("tr", {}, el("td", {}, el("b", { textContent: dateOf(day).toLocaleDateString("en-US", { ...(wide && { weekday: "short" }), month: "short", day: "numeric", timeZone: "UTC" }) })), el("td", {}, el("b", { textContent: number(visits(day)) })), ...["new", "back", "looked", ...(wide ? ["search", "screen", "watch", "portfolio"] : []), "account"].map((what) => el("td", { textContent: number(of(day, what)) }))))))),
            shown.length > 14 && !every ? box("gap", button("Show All Days", () => { every = true; tab(people); })) : null),
        small("A phone and a computer count as two people, and so does a private window. Visits from Europe aren't counted, and today isn't in it. Days are Central. Only totals are kept, never who did what.", "end")];
}

// ---------------------------------------------------------------- Marketing

const STATES = { waiting: ["Waiting for You", "a"], approved: ["Approved", "g"], posted: ["Posted", "g"], hold: ["On Hold", ""], draft: ["Draft", ""], no: ["Not Used", ""] };
const stateOf = (post) => tag(...STATES[post.state]);
const fileAt = (post, n, more = "") => "/admin/file?" + new URLSearchParams({ slug: post.slug, n }) + more;
const isFilm = (post) => post.files.some((file) => file.type.startsWith("video/"));
/** The picture of a post. go: what a press on it does, or nothing if what it is in can be pressed. */
function cover(post, go = null) {
    const inside = [post.cover ? el("img", { src: fileAt(post, "cover"), alt: "", loading: "lazy" }) : "", ...(go && isFilm(post) ? [el("span", { className: "play" }, plain("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, plain("path", { d: "M6 4l14 8-14 8z" })))] : [])];
    if (!go || !post.files.some(isSeen)) return el("span", { className: "cv" }, ...inside);
    const one = pressed("cv", go, ...inside);
    one.setAttribute("aria-label", (isFilm(post) ? "Play " : "Open large: ") + post.title);
    return one;
}
const whenOf = (when) => { const at = new Date(when + ":00Z"); return [at.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" }), at.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "UTC" })]; };
const namesOf = (found, ids) => { const names = ids.map((id) => found.networks.find((one) => one.id === id)?.name ?? id); return names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names.at(-1) : names[0] ?? "No network chosen"; };
const inOrder = (one, other) => ((one.when ?? "9") + one.title < (other.when ?? "9") + other.title ? -1 : 1), waits = (post) => post.state === "waiting";
/** The row above every part of Marketing. */
function bar(now, ...more) {
    const all = pills("Marketing", [["Plan", "#marketing"], ["Library", "#marketing/library"], ["Results", "#marketing/results"]].map(([name, to]) => { const one = press(name, to, ""); if (name === now) one.setAttribute("aria-current", "page"); return one; }));
    return box("over bare", all, box("row", ...(more.length ? more : [press("Add a Post", "#marketing/add")])));
}

/** The plan as a list, with one post beside it. On a phone the list or the post. */
async function plan(slug = "", changing = false) {
    const found = await ask("posts"), posts = [...found.posts].sort(inOrder), open = posts.filter((post) => waits(post) || post.state === "approved"), done = posts.filter((post) => post.state === "posted").sort((one, other) => (one.posted < other.posted ? 1 : -1));
    const post = slug ? posts.find((one) => one.slug === slug) : open.find(waits) ?? open[0] ?? done[0];
    const row = (one) => { const it = el("a", { className: "rw", href: "#marketing/post/" + one.slug }, cover(one), el("span", {}, el("b", { textContent: one.title }), el("small", { textContent: one.when ? whenOf(one.when).join(", ") : one.about })), waits(one) ? "" : stateOf(one)); if (one === post) it.setAttribute("aria-current", "true"); return it; };
    const group = (name, all) => (all.length ? [el("div", { className: "grp", textContent: name }), ...all.map(row)] : []);
    const waiting = open.filter(waits).length, right = post ? onePost(found, post, open, changing) : [box("none", el("h2", { textContent: slug ? "This Post Isn't Here" : "Nothing Is Planned" }), small(slug ? "It may have been deleted." : "Posts that are ready show up here."))];
    return [bar("Plan"), small(waiting ? many(waiting, "post waits", "posts wait") + " for your yes." : open.length ? many(open.length, "post is", "posts are") + " ready to go out." : "Nothing waits for you.", "lead"),
        box("wk" + (slug ? " open" : ""), box("ls", ...group("Planned", open.filter((one) => one.when)), ...group("No Date Yet", open.filter((one) => !one.when)), ...group("Posted", done), ...(post && !open.includes(post) && !done.includes(post) ? group("From the Library", [post]) : [])), box("md", press("← All Posts", "#marketing", "back"), ...right)),
        small("Nothing is posted by itself. Approve it here, post it yourself, then mark it as posted. Times are Central.", "end")];
}

async function copy(text) { try { await navigator.clipboard.writeText(text); say("Copied."); } catch { say("Your browser didn't allow copying. Select the text instead."); } }
const linkOf = (id, slug) => "bullarrow.com/go/" + id + (id === "instagram" ? "" : "/" + slug);

function onePost(found, post, open, changing) {
    const { slug } = post, again = (edit) => tab(() => plan(slug, edit)), waiting = open.filter((one) => waits(one) && one !== post), following = waiting.find((one) => inOrder(post, one) < 0) ?? waiting[0]; // so that all can be checked in a row
    const act = async (it, what, done, more = {}) => { it.disabled = true; try { await ask("post", { slug, do: what, ...more }); say(done); if (what === "remove") location.hash = "marketing/library"; else await again(); } catch (error) { say(error.message); it.disabled = false; } };
    const seen = post.files.map((file, n) => [file, n]).filter(([file]) => isSeen(file)), start = seen[0]?.[1];
    const thumb = ([, n], at) => { const one = pressed("cv", () => large(post, n), el("img", { src: fileAt(post, n), alt: "", loading: "lazy" })); one.setAttribute("aria-label", "Open picture " + (at + 1) + " large"); return one; };
    const left = box("show", cover(post, () => large(post, start)), seen.length > 1 && !isFilm(post) ? box("thumbs", ...seen.map(thumb)) : null, ...post.files.flatMap((file, n) => (isSeen(file) ? [] : [el("p", { className: "gap" }, press(file.name, fileAt(post, n), ""))])));
    let right;
    if (changing) {
        const form = fields(found, post), save = el("button", { className: "bt main", textContent: "Save" });
        right = el("form", { className: "form" }, ...form.shown, box("row", save, button("Cancel", () => again())));
        right.addEventListener("submit", (event) => { event.preventDefault(); act(save, "change", "Saved.", form.value()); });
    } else {
        const main = { waiting: ["Approve", "approve", "Approved."], approved: ["Mark as Posted", "posted", "Marked as posted."] }[post.state], back = { approved: "Not Approved After All", no: "Use It After All", posted: "Not Posted After All" }[post.state];
        right = el("div", {}, box("row", main ? button(main[0], (it) => act(it, main[1], main[2]), "main") : null, waits(post) ? button("Not This One", (it) => act(it, "no", "Set aside. It stays in the library.")) : null, button("Change", () => again(true)), back ? button(back, (it) => act(it, "wait", "It waits for your yes again.")) : null,
            post.own ? button("Delete", (it) => { if (confirm("Delete this post and its files? This can't be undone.")) act(it, "remove", "Deleted."); }, "bad") : null),
            post.hold ? box("tell gap", el("b", { textContent: "On hold. " }), post.hold) : null,
            el("h3", { textContent: "Text" }), post.text ? el("p", { className: "said", textContent: post.text }) : small("No text yet."),
            box("row gap", post.text ? button("Copy Text", () => copy(post.text)) : null, ...(post.hold ? [] : post.files.map((file, n) => press(("Download " + formatOf(post, file, n)).trim(), fileAt(post, n, "&save"))))),
            el("h3", { textContent: "Plan" }), facts([post.posted ? ["Posted", dayOnly(post.posted)] : ["Planned for", post.when ? whenOf(post.when).join(", ") : "No date yet"], ["Goes to", namesOf(found, post.networks)], ["What it is", post.about],
                ...post.networks.map((id) => [namesOf(found, [id]) + " Link", box("links", linkOf(id, slug), button("Copy Link", () => copy("https://" + linkOf(id, slug)), "link"))]), post.checked ? ["Figures", post.checked, "plain"] : null]),
            post.networks.includes("instagram") ? small("Instagram's link goes in the profile there. It opens a page with every post's picture.", "note small gap") : null,
            following ? box("row gap", press("Next Waiting Post", "#marketing/post/" + following.slug)) : null);
    }
    return [box("over bare", el("h2", { textContent: post.title }), stateOf(post)), box("pw", left, right)];
}

let allHeld = false;
async function library() {
    const found = await ask("posts"), order = Object.keys(STATES), shown = [...found.posts].sort((one, other) => order.indexOf(one.state) - order.indexOf(other.state) || inOrder(one, other)), held = shown.filter((post) => post.hold || post.state === "no"), used = shown.filter((post) => !held.includes(post)), few = innerWidth > 800 ? 6 : 4;
    const shelf = (all) => box("sh", ...all.map((post) => el("a", { href: "#marketing/post/" + post.slug }, cover(post), el("b", { textContent: post.title }), el("small", { textContent: post.about }), stateOf(post))));
    return [bar("Library"), card(over(many(used.length, "Post You Can Use", "Posts You Can Use"), el("span", { className: "note", textContent: many(used.filter(waits).length, "waits", "wait") + " for your yes" })), used.length ? shelf(used) : small("Nothing here yet.")),
        held.length ? card(over(held.length + " Set Aside", held.length > few && !allHeld ? button("Show All", () => { allHeld = true; tab(library); }) : null), shelf(allHeld ? held : held.slice(0, few))) : null];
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
    const shown = el("dialog", { className: "large" }), show = () => {
        const file = post.files[seen[at]], src = fileAt(post, seen[at]), name = post.title + (seen.length > 1 ? ", " + (at + 1) + " of " + seen.length : ""), go = (by) => () => { at += by; show(); }, before = button("Previous", go(-1)), next = button("Next", go(1));
        before.disabled = !at; next.disabled = at + 1 === seen.length;
        shown.replaceChildren(el("div", { className: "row" }, el("b", { textContent: name }), ...(seen.length > 1 ? [before, next] : []), button("Close", () => shown.close())),
            file.type.startsWith("video/") ? el("video", { src, controls: true, autoplay: true, playsInline: true }) : el("img", { src, alt: name }));
    };
    shown.setAttribute("aria-label", post.title);
    shown.addEventListener("keydown", (event) => { const by = { ArrowLeft: -1, ArrowRight: 1 }[event.key]; if (by && event.target.tagName !== "VIDEO" && seen[at + by] !== undefined) { at += by; show(); } });
    shown.addEventListener("click", (event) => { if (event.target === shown) shown.close(); }); // beside the picture
    shown.addEventListener("close", () => { shown.replaceChildren(); shown.remove(); }); // a film stops
    addEventListener("hashchange", () => shown.close(), { once: true });
    show(); $("said").before(shown); shown.showModal();
}

const isSeen = (file) => /^(image|video)\//.test(file.type);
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
    const found = await ask("posts"), form = fields(found, { networks: ["instagram", "x"] }), files = el("input", { type: "file", id: "files", multiple: true, required: true, accept: ".mp4,.mov,.jpg,.jpeg,.png,.webp,.gif,.pdf,.txt" }), save = el("button", { className: "bt main", textContent: "Add" }), state = small("");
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
    return [bar("", press("Back to the Plan", "#marketing")), card(over("Add a Post"), it)];
}

const NUMBERS = [["Views", "views"], ["Likes", "likes"], ["Comments", "comments"], ["Shares", "shares"]];
async function results(typing = "", chosen = "") {
    const found = await ask("posts"), again = (what, slug) => tab(() => results(what, slug)), posted = found.posts.filter((post) => post.state === "posted");
    const of = (post, id) => { const [came = 0, joined = 0] = found.came[id + "." + post.slug] ?? []; return { came, joined, ...found.numbers[post.slug]?.[id] }; };
    const all = (post, key) => post.networks.reduce((total, id) => total + (of(post, id)[key] ?? 0), 0), total = (key) => posted.reduce((sum, post) => sum + all(post, key), 0), known = (value) => (value == null ? "–" : number(value));
    const shown = [...posted].sort((one, other) => all(other, "came") - all(one, "came") || all(other, "views") - all(one, "views")), last = Math.max(0, ...posted.flatMap((post) => post.networks.map((id) => of(post, id).at ?? 0)));
    const title = !posted.length ? "Results Start With the First Post" : all(shown[0], "came") ? shown[0].title + " Brought the Most People" : "Nobody Came Through a Post Yet", out = [bar("Results")];
    if (typing === "numbers" && posted.length) {
        const post = el("select", {}, ...posted.map((one) => el("option", { value: one.slug, textContent: one.title, selected: one.slug === chosen }))), network = el("select"), inputs = NUMBERS.map(([, name]) => el("input", { type: "number", min: 0, step: 1, inputMode: "numeric", name }));
        const mine = () => posted.find((one) => one.slug === post.value), fill = () => { const now = network.value ? of(mine(), network.value) : {}; for (const it of inputs) it.value = now[it.name] ?? ""; };
        const choose = () => { network.replaceChildren(...found.networks.filter((it) => mine().networks.includes(it.id)).map((it) => el("option", { value: it.id, textContent: it.name }))); fill(); };
        post.addEventListener("change", choose); network.addEventListener("change", fill); choose();
        const form = el("form", { className: "form" }, labeled("Post", post), labeled("Network", network), el("div", { className: "four" }, ...inputs.map((it, n) => labeled(NUMBERS[n][0], it))), small("Leave a number empty if the network doesn't show it."), el("div", { className: "row" }, el("button", { className: "bt main", textContent: "Save" }), button("Done", () => again())));
        form.addEventListener("submit", async (event) => { event.preventDefault(); try { await ask("numbers", { slug: post.value, network: network.value, ...Object.fromEntries(inputs.map((it) => [it.name, it.value === "" ? null : Number(it.value)])) }); say("Saved."); Object.assign(found, await ask("posts")); } catch (error) { say(error.message); } });
        return [...out, card(over("Type In Numbers", el("span", { className: "note", textContent: "As the network shows them now" })), form)];
    }
    if (typing === "network") {
        const name = el("input", { required: true, maxLength: 30, placeholder: "Such as YouTube" }), form = el("form", { className: "form" }, labeled("Name of the Network", name), el("div", { className: "row" }, el("button", { className: "bt main", textContent: "Add" }), button("Cancel", () => again())));
        form.addEventListener("submit", async (event) => { event.preventDefault(); try { await ask("network", { name: name.value }); say("Added. You can choose it for every post now."); again(); } catch (error) { say(error.message); } });
        return [...out, card(over("Add a Network"), form)];
    }
    const presses = el("div", { className: "row" }, button("Add a Network", () => again("network")), posted.length ? button("Type In Numbers", () => again("numbers"), "main") : null);
    if (!posted.length) return [...out, card(box("none", el("h2", { textContent: title }), small("Once a post is out, you see its views, likes, comments and shares here, and how many people it brought to BullArrow."), box("row", press("Open the Plan", "#marketing"), presses)))];
    const head = (post) => el("div", { className: "post" }, cover(post), el("span", {}, el("b", { textContent: post.title }), el("small", { textContent: dayOnly(post.posted) }))), right = (value, strong = "") => el("td", { className: "right " + strong, textContent: value });
    const wide = el("table", { className: "results computer" }, el("thead", {}, el("tr", {}, ...["Post", "Network", ...NUMBERS.map(([name]) => name), "Came to Us", "Opened an Account"].map((textContent, n) => el("th", { scope: "col", textContent, className: n > 1 ? "right" : "" })))),
        el("tbody", {}, ...shown.flatMap((post) => (post.networks.length ? post.networks : [""]).map((id, n) => { const it = of(post, id); return el("tr", {}, n ? null : el("td", { rowSpan: Math.max(post.networks.length, 1) }, head(post)), el("td", { className: "net", textContent: id ? namesOf(found, [id]) : "–" }), ...NUMBERS.map(([, key]) => right(known(it[key]))), right(number(it.came), "strong"), right(number(it.joined), "strong")); }))));
    const narrow = el("div", { className: "posts phone" }, ...shown.map((post) => { const open = post.networks.filter((id) => of(post, id).views == null); return el("div", {}, head(post), el("div", { className: "figs few" }, ...[["Came to Us", "came"], ["Accounts", "joined"], ["Views", "views"]].map(([name, key]) => el("p", {}, el("b", { textContent: number(all(post, key)) }), el("span", { textContent: name + (key === "views" && open.length ? ", without " + namesOf(found, open) : "") })))),
        el("details", {}, el("summary", { textContent: "By Network" }), table(["", ...post.networks.map((id) => namesOf(found, [id]))], [["Came to Us", "came"], ["Accounts", "joined"], ...NUMBERS].map(([name, key]) => [name, ...post.networks.map((id) => known(of(post, id)[key]))])))); }));
    for (const one of narrow.querySelectorAll("th+th,td+td")) one.classList.add("right");
    return [...out, card(over(title), el("div", { className: "figs" }, ...[["Views", "views"], ["Came to Us", "came"], ["Opened an Account", "joined"]].map(([name, key]) => el("p", {}, el("b", { textContent: number(total(key)) }), el("span", { textContent: name }))))),
        card(over("Results by Post", presses), wide, narrow, small("Who came is counted through each post's link, as totals only, from January 4, 2027. An account counts if it was opened within 7 days of coming. " + (last ? "Views, likes, comments and shares are typed in by hand, last on " + central(last) + " Central." : "Views, likes, comments and shares are typed in by hand."), "note small gap"))];
}

// ---------------------------------------------------------------- System

const parts = (now) => pills("System", [["Jobs", "#system"], ["Records", "#system/records"], ["Costs", "#system/costs"]].map(([name, to]) => { const one = press(name, to, ""); if (name === now) one.setAttribute("aria-current", "page"); return one; }));
const WORK = { fine: "", failed: "r", late: "a", unknown: "u" };

async function work() {
    const [{ jobs }, it] = await Promise.all([ask("jobs"), ask("overview")]), bad = jobs ? watched(jobs) : [], listOf = (all) => all.map((one) => one.name).join(", "), failed = bad.filter((one) => one.state === "failed"), late = bad.filter((one) => one.state === "late"), unknown = bad.filter((one) => one.state === "unknown");
    const row = (one) => {
        const last = one.runs.length, lights = box("dt", ...one.runs.map((good) => el("i", { className: good ? "" : "f" })));
        lights.setAttribute("role", "img"); lights.setAttribute("aria-label", "Last " + many(last, "time", "times") + ": " + one.runs.filter(Boolean).length + " worked");
        return el("div", {}, el("i", { className: "st " + WORK[one.state] }), el("span", {}, el("b", { textContent: one.name }), el("small", { textContent: one.how })), el("small", { className: "when" }, one.state === "failed" ? el("b", { className: "am", textContent: one.running ? "Running again now" : "Failed" }) : one.state === "late" ? el("b", { className: "am", textContent: "Late" }) : one.state === "unknown" ? "Not read" : one.running ? "Running now" : "", ...(one.at ? [(one.state !== "fine" || one.running ? " " : "") + central(one.at)] : []), one.state === "failed" && one.link ? press("See It at GitHub", one.link, "") : null), lights);
    };
    const missing = it.build.missing ?? [], got = (name, note, good, word) => el("div", {}, el("span", { className: "name", textContent: name }), el("small", { textContent: note }), good ? tag("Fine", "g") : tag(word, "a")), isOld = (when) => it.now - Date.parse(when) > 5 * 864e5;
    return [parts("Jobs"), jobs ? el("p", { className: "lead" }, el("b", { textContent: bad.length ? (jobs.length - bad.length) + " of " + jobs.length + " jobs are fine." : "All " + jobs.length + " jobs are fine." }), (failed.length ? " Failed the last time: " + listOf(failed) + "." : "") + (late.length ? " Should have run since: " + listOf(late) + "." : "") + (unknown.length ? " Couldn't be read: " + listOf(unknown) + "." : "")) : small("How the jobs went can't be read right now.", "lead"),
        jobs ? card(over("Jobs That Keep the Site Fresh", box("key", el("span", {}, el("i", { className: "ok" }), "Worked"), el("span", {}, el("i", { className: "f" }), "Failed"), el("span", { textContent: "Newest on the right" }))), box("jb", ...[...bad, ...jobs.filter((one) => !bad.includes(one))].map(row))) : null,
        card(el("h2", { textContent: "What Visitors Get" }), box("co gap", got("Pages", it.build.at ? "Published " + central(it.build.at) : "Not known", !it.build.late, "Late"), it.prices.us ? got("US Prices", central(it.prices.us), !isOld(it.prices.us), "Old") : null, it.prices.in ? got("India's Prices", central(it.prices.in), !isOld(it.prices.in), "Old") : null,
            got("Stock Pages", missing.length ? "Missing: " + missing.join(", ") + ". The next time the site is published, on a weekday evening, tries again." : it.build.made ? number(it.build.made) + " made, none missing" : "None missing", !missing.length, missing.length + " Missing"))),
        small("Times are Central. If something stays yellow for two days, tell Claude.", "end")];
}

/** What is wrong with the nightly copies of accounts (copies.js), or "". */
const troubleOf = (it) => (!it ? "" : it.fewer ? "Less than half as many accounts have lists as the night before" : it.late ? (it.at ? "Not finished since " + central(it.at) : "No copy yet") : it.failed ? many(it.failed, "account", "accounts") + " couldn't be copied" : "");
/** The copies of people's lists, and what to do if the storage of all accounts was lost. */
function peopleCard(it) {
    if (!it) return null;
    const wrong = troubleOf(it), day = el("input", { type: "date", required: true, max: it.day ?? "" }), go = el("button", { className: "bt", textContent: "Bring Back Lost Lists" }), form = el("form", { className: "sure" }, day, go);
    day.setAttribute("aria-label", "The night whose copy to use");
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!confirm("Give every account that has nothing saved its lists of that night? Accounts that have something stay as they are.")) return;
        go.disabled = true;
        try { let back = 0, after = null; do { const done = await ask("copies", { day: day.value, after }); back += done.back; ({ after } = done); } while (after); say(many(back, "account has", "accounts have") + " their lists again."); } catch (error) { say(error.message); } finally { go.disabled = false; }
    });
    return card(over("People's Accounts and Lists", wrong ? tag("Check", "a") : it.at ? tag("Fine", "g") : null), small(wrong ? wrong + "." : it.at ? many(it.accounts, "account", "accounts") + " copied " + central(it.at) + ". " + many(it.days, "night is", "nights are") + " kept, 30 at most." : "The first copy is made in the night to " + long(new Date(it.since)) + "."),
        it.at ? el("details", { className: "gap" }, el("summary", { textContent: "If Everybody's Lists Were Lost" }), small("Choose the last night when all was well. For one person, open their account instead."), form) : null);
}

async function records() {
    const [{ records: it }, people] = await Promise.all([ask("records"), ask("copies").then(({ copies }) => peopleCard(copies)).catch(() => null)]);
    if (!it) return [parts("Records"), el("p", { className: "lead" }, el("b", { textContent: "The records can't be read. " }), "The private storage gave no list of copies. That doesn't mean that anything is lost."), people];
    const begun = Math.max(0, Math.min(...it.records.map((one) => one.days.findIndex((state) => state !== "before")).filter((n) => n >= 0), it.days.length - 2)); // days before any record are left out
    it.days = it.days.slice(begun); for (const one of it.records) one.days = one.days.slice(begun);
    const title = (day) => short(new Date(day)), gone = it.records.flatMap((one) => one.days.flatMap((state, n) => (state === "missing" ? [one.name + ", " + title(it.days[n])] : []))), late = Date.now() - it.copied > 30 * 36e5;
    const WORDS = { saved: "saved", missing: "missing", none: "nothing due or nothing new", before: "the record hadn't begun", later: "comes later today" }, KEY = [["s", "Saved"], ["missing", "Missing"], ["none", "Nothing Due"], ["later", "Later Today"], ["before", "Not Begun"]];
    const proof = (sign, good, name, note) => el("div", { className: good ? "" : "w" }, el("span", { className: "ib" }, icon(sign)), el("b", { textContent: name }), el("small", { textContent: note }));
    return [parts("Records"), el("p", { className: "lead" }, el("b", { textContent: gone.length ? many(gone.length, "day is missing. ", "days are missing. ") : "Every record is saved. " }), gone.length ? gone.join("; ") + "." : "Nothing is missing from " + long(new Date(it.days[0])) + " to " + long(new Date(it.days.at(-2))) + ".", late ? el("b", { className: "am", textContent: " No new copy since " + central(it.copied) + "." }) : ""),
        card(over("Saved Each Day", box("key", ...KEY.map(([look, name]) => el("span", {}, el("i", { className: look }), name)))), box("cal", ...it.records.map((one) => {
            const count = (state) => one.days.filter((it) => it === state).length, last = it.days.length - 1, days = box("dy", ...one.days.map((was, n) => { const state = was === "none" && n === last && one.due === "daily" ? "later" : was; return el("i", { className: state, title: title(it.days[n]) + ": " + WORDS[state] }); }));
            days.setAttribute("role", "img"); days.setAttribute("aria-label", one.name + ": " + count("saved") + " saved, " + count("missing") + " missing");
            return box("r", el("b", { textContent: one.name }), days, el("b", { className: "ct", textContent: one.first ? many(count("saved"), "day", "days") : "None" }));
        }), box("r", el("span", { className: "computer" }), el("div", { className: "dy", ariaHidden: "true" }, ...it.days.map((day, n) => el("span", { textContent: n % Math.ceil(it.days.length / 3) === 0 ? title(day) : "" })))))),
        card(over("Can We Prove It and Restore It?"), box("pf", proof("stamp", it.stamped[1], "Dates Proven", it.stamped[1] ? "Stamped outside, " + title(it.stamped[0]) + " to " + title(it.stamped[1]) : "No stamp yet"),
            proof("copy", !late && !it.problems, "Second Copy Made", number(it.files) + " files, " + central(it.copied) + (it.problems ? ". " + many(it.problems, "file", "files") + " couldn't be copied" : "")),
            proof("back", it.tested && Date.now() - Date.parse(it.tested) < 35 * 864e5, "Restore Tested", it.tested ? "Every file compared, " + title(it.tested) : "Not yet"),
            proof("code", it.code && Date.now() - it.code < 3 * 864e5, "Code Copied", it.code ? "With its history, " + central(it.code) : "Not yet"))),
        people,
        small("A day counts once its copy is in our private storage. A missed day stays marked and is never filled in later. Risk Monitor and Our Strategies are saved only when something is new.", "end")];
}

async function costs() {
    const [it, about] = await Promise.all([ask("overview"), counts()]), { costs: all } = it, used = { storage: it.storage === null ? null : it.storage / 1e9, emails: it.emails, month: about?.month ?? null };
    if (!all) return [parts("Costs"), small("The list of costs can't be read right now.", "lead")];
    const near = all.items.filter((one) => one.of && used[one.of] > .8 * one.most).map((one) => one.name), show = (value) => value.toLocaleString("en-US", { maximumFractionDigits: 1 });
    const row = (one) => el("div", {}, el("span", { className: "name", textContent: one.name }), box("use", el("small", { textContent: one.note + (one.of && used[one.of] !== null ? ", " + show(used[one.of]) + " used" : "") }), one.of && used[one.of] !== null ? meter(used[one.of] / one.most) : null), el("b", { textContent: moneyOf(one) }));
    return [parts("Costs"), el("p", { className: "lead" }, el("b", { textContent: totalOf(all) + " a month. " }), near.length ? "Close to its limit: " + near.join(", ") + "." : "Nothing measured here is close to its limit."), card(box("co", ...all.items.map(row))), small("Costs as of " + dayOnly(all.day) + ", without " + all.without + ".", "end")];
}

// ---------------------------------------------------------------- which tab is open

const TITLES = { overview: "Overview", visitors: "Visitors", accounts: "Accounts", marketing: "Marketing", system: "System" };
let where = null, before = "";
function show() {
    const from = where;
    where = (() => { try { return decodeURIComponent(location.hash.slice(1)); } catch { return ""; } })();
    if (where === "records") where = "system/records"; // its address until January 2027
    const id = where.includes("|") && !gone.has(where) ? where : "", [first, second, third] = where.split("/"), name = where.includes("|") ? "accounts" : Object.hasOwn(TITLES, first) ? first : "overview", beside = name === "marketing" && [undefined, "post"].includes(second);
    opened += 1; drawn += 1;
    document.title = TITLES[name] + ": BullArrow";
    for (const one of $("tabs").children) if (one.hash === "#" + name) one.setAttribute("aria-current", "page"); else one.removeAttribute("aria-current");
    const now = name + (beside ? "" : "/" + (second ?? "")), stays = innerWidth > 800 && (name === "accounts" ? before.startsWith("accounts") : beside && before === now); // the list beside it stays where it is
    if (from !== null && !stays) scrollTo(0, 0);
    if (!(beside && before === now)) $("tab").replaceChildren();
    before = now;
    $("accounts-tab").hidden = name !== "accounts"; $("tab").hidden = name === "accounts";
    if (name === "accounts") {
        $("work").classList.toggle("open", Boolean(id));
        if (!id) { delete $("one").dataset.id; nobody(); mark(); }
        const ready = listed ? Promise.resolve() : list().then(tell); // one after the other: Auth0 takes few requests at a time
        return id ? open(id) : ready;
    }
    delete $("one").dataset.id; $("one").replaceChildren();
    const PARTS = { library, results: () => results(), add, post: () => plan(third) }, SYSTEM = { records, costs };
    return tab(name === "overview" ? overview : name === "visitors" ? people : name === "system" ? (Object.hasOwn(SYSTEM, second ?? "") ? SYSTEM[second] : work) : Object.hasOwn(PARTS, second ?? "") ? PARTS[second] : () => plan());
}
addEventListener("hashchange", show);
let narrow = innerWidth < 801;
addEventListener("resize", () => { if (narrow !== innerWidth < 801) { narrow = !narrow; show(); } });
show();
</script></body></html>`;
