// Fund Reports for everybody, at /fund-reports: Big Picture, Funds, My Funds and Compare. The older page (fund_report_page.js) stays at /admin/fund-reports with the grades.
// It is made out of the page for visitors (fund_report_page.js and fund_compare.js), whose parts of a report it uses, with a beginning and a look of its own. It never holds a grade.
// No backtick and no dollar sign with a brace can be in its texts, as the whole page is one text. Names of funds and companies are set as text and never as HTML.

import { OPEN_PAGE } from "./fund_report_page.js";

const LOOK = String.raw`
:root{--t5:#9fc3ee;--t1:#dbe8f8;--t0:#eff2f6;--tx:#f4a259;--tag:#fbdcc0;--kept:#6fb993;--behind:#c9c9c9;--lost:#f6c9c6;--sun:#fbe9bd;--both:#c4daf5;--quiet:#f6f6f6;--f1:#111;--f2:#257de0;--f3:#9db7d9;--f4:#dfb04f;--f5:#00a07f;--f6:#b583d6;--f7:#8a8a8a;--f8:#e58a6b}
:root[data-look=dark]{--t5:#2f6099;--t1:#1d3855;--t0:#1d2226;--tx:#b3611f;--tag:#63391a;--kept:#4a9c74;--behind:#575e64;--lost:#6e3331;--sun:#574820;--both:#2f5279;--quiet:#1a1d20;--f1:#eceeee;--f2:#338ced;--f3:#5f7c9e;--f4:#c2933a;--f5:#00a888;--f6:#a273c6;--f7:#7d8388;--f8:#c9714f}
#new{font-size:14px;line-height:1.4}#new .top{position:sticky;top:var(--bar,0px);z-index:4;display:flex;align-items:center;justify-content:flex-start;gap:14px;min-height:54px;padding:0 24px;background:var(--page);border-bottom:1px solid var(--line)}#new .top h1{font-size:19px;white-space:nowrap;margin:0;letter-spacing:-.02em}
#new .top .free-now{margin:0;position:relative}#new .top .free-now summary{padding:4px 10px;line-height:1.5}#new .top nav{display:flex;align-self:stretch;margin-left:8px}#new .top nav a{display:flex;align-items:center;padding:0 14px;font-weight:600;font-size:15px;color:var(--muted);border-bottom:2px solid transparent;text-decoration:none;white-space:nowrap}#new .top nav a[aria-current]{color:var(--ink);border-color:var(--ink)}#new .asof{margin-left:auto;font-size:13px;color:var(--muted);white-space:nowrap}
#new .nb{white-space:nowrap}#new .bt{display:inline-flex;align-items:center;justify-content:center;min-height:36px;padding:0 13px;border:1px solid var(--edge);border-radius:9px;background:var(--page);font-weight:600;font-size:13.5px;white-space:nowrap;text-decoration:none;cursor:pointer}#new .bt:hover{border-color:var(--ink)}#new .bt.main{background:var(--ink);color:var(--on);border-color:var(--ink)}
#new .ln{background:none;border:0;padding:0;font-weight:600;text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--edge);cursor:pointer;min-height:28px;text-align:left}
#new .lg{width:28px;height:28px;border-radius:22%;object-fit:contain;flex:none;background:#fff}#new span.lg{display:grid;place-items:center;background:var(--ink);color:var(--on);font-weight:600;font-size:13px}
#new .fld{position:relative}#new .fld input,#new .fld textarea{width:100%;min-height:44px;border:1px solid var(--edge);border-radius:10px;background:var(--page);padding:0 14px;font-size:15px}#new .fld input::placeholder{color:var(--muted);opacity:1}#new .drop{max-height:320px;overflow-y:auto}#new .drop b{display:block}#new .drop p{padding:10px 14px}
#new h2{font-size:18px}#new h3{font-size:15px;letter-spacing:-.01em}#new .lit{font-size:13px;color:var(--muted);line-height:1.45}
#new .big{display:grid;gap:18px;padding:18px 24px 24px;max-width:1560px;margin:0 auto}#new .bx{display:block;border:1px solid var(--line);border-radius:16px;padding:18px;background:var(--page);min-width:0}#new .mn{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}#new .mn .ov{font-size:15px;color:var(--muted)}#new .mn h2{font-size:40px;font-weight:700;line-height:1.05;letter-spacing:-.035em}
#new .ch{display:flex;gap:8px}#new .ch>button{flex:1 1 0;min-width:0;display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:8px;align-items:center;text-align:left;border:1px solid var(--line);border-radius:11px;padding:7px 12px;background:var(--page);line-height:1.25;cursor:pointer}#new .ch>button:hover{border-color:var(--ink)}#new .ch b{font-size:15px}#new .ch small{grid-row:2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px}#new .ch em{grid-row:1/3;grid-column:2;font-style:normal;font-weight:700;font-size:14px;background:var(--tag);color:var(--ink);border-radius:7px;padding:3px 8px}#new .ch>[aria-pressed=true]{background:var(--ink);color:var(--on);border-color:var(--ink)}#new .ch>[aria-pressed=true] small{color:inherit;opacity:.8}#new .ch .fld{flex:1.25 1 0;min-width:0}#new .ch .fld input{height:100%;min-height:50px;border-radius:11px}
#new .wm{display:grid;grid-template-columns:minmax(0,1fr) 246px;gap:22px}#new .tm{position:relative;height:430px}#new .tl{position:absolute;border:0;border-radius:9px;padding:9px;display:flex;flex-direction:column;align-items:flex-start;overflow:hidden;background:var(--t1);text-align:left;line-height:1.2}#new button.tl{cursor:pointer}#new button.tl:hover{outline:2px solid var(--ink);outline-offset:-2px}#new .tl.t5{background:var(--t5)}#new .tl.x{background:var(--tx)}#new .tl.x.t5{box-shadow:inset 0 0 0 4px var(--t5)}#new .tl.o{background:var(--t0)}#new .tl .lg{width:var(--g);height:var(--g);font-size:calc(var(--g)*.5)}#new .tl .nm{font-weight:600;margin-top:5px;white-space:nowrap;font-size:var(--n)}#new .tl b{margin-top:auto;letter-spacing:-.03em;line-height:1;font-size:var(--s)}#new .tl.sm{align-items:center;justify-content:center;gap:4px;padding:3px}#new .tl.sm b{margin:0}
#new .mo{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0;overflow:hidden}#new .mo .lg{width:34px;height:34px}#new .tl.o b{font-size:24px}#new .tl.o .nm{font-size:14px;margin:0;white-space:normal}
#new .fa{display:grid;grid-auto-rows:1fr;gap:10px}#new .fa>div{display:grid;align-content:center;background:var(--quiet);border-radius:12px;padding:14px 16px}#new .fa b{font-size:32px;letter-spacing:-.04em;line-height:1.1}#new .fa span{font-size:13.5px;margin-top:4px}#new .fa .ad{background:color-mix(in srgb,var(--t1) 60%,var(--page));gap:10px}#new .fa .ad .bt{min-height:44px;font-size:15px}
#new .ft{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;font-size:13px}#new .ft>:last-child{margin-left:auto;color:var(--muted)}#new .k2{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;font-weight:600}#new .k2 span{display:flex;align-items:center;gap:6px}#new .k2 i{width:13px;height:13px;border-radius:4px;flex:none}
#new .r3{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}#new .b3{display:flex;flex-direction:column;align-items:stretch;padding:20px 22px;min-height:366px}#new .b3>.ln{margin-top:auto;padding-top:14px;align-self:flex-start;min-height:44px}#new .bn{font-size:46px;font-weight:700;letter-spacing:-.045em;line-height:1.1;margin-top:6px}#new .bn.rd{color:var(--down)}#new .cp{font-size:14.5px;margin:4px 0 14px}
#new .fb{margin-bottom:14px}#new .fb div{display:flex;align-items:baseline;justify-content:space-between;font-weight:600}#new .fb div b{font-weight:700;font-size:21px;letter-spacing:-.03em}#new .fb p{display:flex;gap:2px;height:20px;margin:5px 0 3px}#new .fb i{background:var(--t5);border-radius:5px}#new .fb em{background:var(--lost);border-radius:5px}
#new .pk{display:flex;gap:10px;align-items:center;margin:10px 0 6px}#new select{font:inherit;font-weight:600;min-height:38px;border:1px solid var(--edge);border-radius:9px;background:var(--page);color:var(--ink);padding:0 8px}#new .vn{margin:6px auto 0;max-width:330px}#new .vn .pc{font-size:33px;font-weight:700;letter-spacing:-.04em;fill:var(--ink)}#new .vn .tk{font-size:15px;font-weight:700;fill:var(--ink)}
#new .dt{display:grid;grid-template-columns:repeat(20,1fr);gap:6px;margin:2px 0 14px;max-width:420px}#new .dt i{aspect-ratio:1;border-radius:50%;background:var(--kept)}#new .dt .be{background:var(--behind)}#new .dt .go{background:none;border:1.5px solid var(--behind)}#new .kinds{margin:0 0 12px;gap:6px}
#new .how{font-size:13px;color:var(--muted);margin:0}#new .how summary{color:var(--ink);text-decoration:underline;text-underline-offset:3px;min-height:36px}#new .how p{max-width:80em;margin-bottom:8px}
#new .wk{display:grid;grid-template-columns:minmax(330px,400px) minmax(0,1fr) minmax(280px,340px);height:calc(100dvh - var(--bar,0px) - 55px);min-height:560px}#new .wk>*{min-width:0;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--line) transparent}#new .ls{border-right:1px solid var(--line);display:flex;flex-direction:column}#new .ev{border-left:1px solid var(--line);padding:18px 20px}#new .md{padding:18px 26px 30px}#new .fl{display:grid;gap:9px;padding:13px 16px 10px;border-bottom:1px solid var(--line)}#new .pills{margin:0;gap:6px}#new .pills button{min-height:32px;border-radius:9px;padding:0 10px;font-size:13px}#new .row b,#new .mf b,#new .pr b{font-weight:600}#new .row{display:flex;align-items:center;justify-content:space-between;gap:10px}
#new .sc{flex:1;min-height:0;overflow-y:auto;scrollbar-width:thin;position:relative}#new table.t{margin:0}#new .t th,#new .t td{padding:0 7px;height:48px;border:0;border-bottom:1px solid var(--line);white-space:nowrap;font-weight:400;font-size:14px;text-align:right}#new .t thead th{top:0;position:sticky;background:var(--page);font-size:12px;height:42px;line-height:1.2;z-index:1}#new .t thead button{all:unset;cursor:pointer;min-height:28px;display:inline-grid;align-items:center;text-align:right}#new .t thead button:focus-visible{outline:2px solid var(--ink)}#new .t thead [aria-pressed=true]{font-weight:600;color:var(--ink);text-decoration:underline;text-underline-offset:3px}#new .t :is(th,td):first-child{text-align:left;padding-left:16px;white-space:normal}#new .t :is(th,td):last-child{padding-right:16px}#new .t tbody tr{cursor:pointer}#new .t tbody tr:hover{background:var(--tint)}#new .t tr.me{background:var(--tint);box-shadow:inset 3px 0 var(--ink)}#new .t a{text-decoration:none;display:block}#new .t a b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-weight:600;line-height:1.25}#new .t a small{font-size:12px;line-height:1.2}
#new .hd{display:flex;align-items:center;gap:12px;flex-wrap:wrap}#new .hd h2{font-size:23px;line-height:1.2}#new .hd>div:first-child{flex:1 1 260px;min-width:0}#new .ac{display:flex;gap:7px;flex-wrap:wrap}#new .ans{font-size:18.5px;line-height:1.35;font-weight:600;letter-spacing:-.012em;margin:13px 0}
#new .kp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:solid var(--line);border-width:1px 0}#new .kp>div{padding:9px 8px 9px 0}#new .kp>div+div{padding-left:13px;border-left:1px solid var(--line)}#new .kp small{display:block;font-size:12px;line-height:1.3}#new .kp b{font-size:21px;letter-spacing:-.02em}
#new .md .tabs{margin-top:6px;gap:22px}#new .md .tabs button{padding:8px 0;border-width:0 0 2px;font-weight:600;font-size:14px}#new .md .grid{grid-template-columns:minmax(0,1fr);gap:22px;margin-top:16px}#new .md .grid>*,#new .md .col>*{grid-column:1/-1}#new .md section{border:0;border-radius:0;padding:0}#new .md .col{gap:22px}#new .md .grid>*+*,#new .md .col>*+*{border-top:1px solid var(--line);padding-top:20px}#new .md .facts{grid-template-columns:repeat(auto-fit,minmax(96px,1fr))}#new .md .facts div{padding:0 8px 0 12px}#new .md .facts div:first-child{padding-left:0}#new .md .facts b{font-size:20px}#new .md .ask h2{font-size:19px}#new .md section>svg .v,#new .md section>div>svg .v{font-size:13px}#new .md svg .y{font-size:12.5px}#new .two2c{display:grid;grid-template-columns:1.25fr 1fr;gap:28px}#new .own li,#new .fees li{padding:5px 0;min-height:38px}#new .md .two2c .own li{grid-template-columns:28px minmax(0,1fr) 25% 48px;gap:10px}#new .two2c .fees li{grid-template-columns:minmax(0,1fr) 34% 46px;gap:10px}#new .two2c ul{margin-top:6px}#new .two2c h3+p{margin-top:4px}
#new .ev h3{margin:16px 0 6px}#new .ev>:first-child h3,#new .ev>h3:first-child{margin-top:0}#new .q{border-left:3px solid var(--watch);padding:3px 0 3px 12px;font-size:13.5px;line-height:1.45;margin-top:8px;overflow-wrap:anywhere}#new .q.plain{border-color:var(--ink)}#new .ev .both{border:0;padding:0;gap:0;display:block}#new .ev .both h2{font-size:15px;margin:16px 0 4px}#new .ev .both ul{margin:0}#new .ev .both li{border:0;padding:2px 0;font-size:13.5px;line-height:1.42}#new .ev .alike{margin-top:4px}#new .ev .alike :is(th,td){padding:7px 6px;font-size:13.5px}#new .ev .alike :is(th,td):first-child{padding-left:0;white-space:normal}#new .ev .alike thead th{font-size:12px}#new .ev .alike small{font-size:12px;line-height:1.25}#new .bts{display:flex;gap:7px;flex-wrap:wrap}
#new .ow{display:grid;grid-template-columns:62px minmax(0,1fr) 104px 32px;gap:10px;align-items:center;padding:9px 8px 9px 16px;border-bottom:1px solid var(--line)}#new .sy{display:grid;place-items:center;min-height:28px;border-radius:7px;background:var(--tint);font-weight:700;font-size:13px;padding:0 4px;overflow:hidden}#new .ow b{display:block;font-weight:600;line-height:1.25}#new .ow input{width:100%;min-height:36px;border:1px solid var(--edge);border-radius:8px;background:var(--page);text-align:right;padding:0 10px;font-weight:600}#new .ow button{border:0;background:none;min-height:36px;font-size:19px;color:var(--muted);cursor:pointer}#new .ow button:hover{color:var(--ink)}
#new .tot{padding:14px 16px 18px}#new .tot .row{font-size:17px;font-weight:600}#new .tot .kp{grid-template-columns:1fr 1fr;margin:12px 0 8px}#new .ex{background:var(--sun);border-radius:6px;padding:2px 8px;font-size:13px;font-weight:600}#new .first{display:none}#new h2.say1{font-size:25px;line-height:1.2;font-weight:700;letter-spacing:-.025em}#new .mf{display:grid;grid-template-columns:28px minmax(76px,120px) minmax(0,1fr) 66px 48px;gap:11px;align-items:center;min-height:41px;border-bottom:1px solid var(--line);font-weight:600}#new .mf>:nth-child(2){overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#new .mf>:nth-child(n+4){text-align:right}#new .mf small{font-size:14px}#new .sg{display:flex;gap:1.5px;height:16px}#new .sg i{display:block;border-radius:2px}
#new .pr{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr) 44px;gap:10px;align-items:center;min-height:33px;border-bottom:1px solid var(--line);font-size:13.5px}#new .pr i{display:block;height:11px;border-radius:3px;background:var(--muted);min-width:2px}#new .pr>b{text-align:right}#new textarea{width:100%;min-height:120px;border:1px solid var(--edge);border-radius:10px;background:var(--page);color:inherit;font:inherit;padding:10px 12px}
#new .cmp{padding:18px 24px 30px;max-width:1560px;margin:0 auto}#new .cmp .kick{display:none}#new .cmp h1{font-size:27px;max-width:none}#new .cmp .lead{font-size:15px;color:var(--muted)}#new .cmp .chips{margin-top:12px}#new .cmp .grid{grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:18px 40px;margin-top:16px}#new .cmp .grid>section{grid-column:2;border:0;padding:0}#new .cmp .grid>.w12{grid-column:1;grid-row:1/4}#new .cmp .side{margin-top:0}#new .cmp .side :is(td,th){padding:6px 10px;font-size:14.5px}#new .cmp .side th:first-child{padding-left:0}#new .cmp .side .part th{padding-top:14px}#new .cmp .side small{font-size:12px;line-height:1.25}#new .cmp .w12>h2{display:none}#new .all{padding:4px 24px 30px;max-width:1560px;margin:0 auto}#new .back{display:inline-flex;align-items:center;min-height:44px;color:var(--muted);font-weight:600}
@media(max-width:1180px){#new .wk{grid-template-columns:330px minmax(0,1fr);grid-template-rows:auto 1fr;height:auto}#new .wk>*{overflow:visible}#new .ls{grid-row:1/3}#new .ls .sc{overflow:visible}#new .ev{border:0;border-top:1px solid var(--line);padding:18px 26px 30px}#new .t thead th{position:static}#new .ch>button{padding:7px 9px}#new .ch small{display:none}#new .wm{grid-template-columns:minmax(0,1fr)}#new .fa{grid-template-columns:1fr 1fr 1.3fr}#new .asof{display:none}#new .cmp .grid{grid-template-columns:minmax(0,1fr)}#new .cmp .grid>section{grid-column:1!important;grid-row:auto!important}}
@media(min-width:821px) and (max-width:1180px){#new .wk:not(.mine1) .ls{position:sticky;top:calc(var(--bar,0px) + 55px);height:calc(100dvh - var(--bar,0px) - 55px)}#new .ls .sc{overflow-y:auto}#new .t :is(th,td):nth-child(4){display:none}}
@media(max-width:820px){#new .wk{grid-template-columns:minmax(0,1fr)}#new .ls{grid-row:auto;border:0}#new .wk.one .ls{display:none}#new .wk.list :is(.md,.ev){display:none}#new .md{padding:4px 16px 20px}#new .ev{padding:16px}}
@media(max-width:640px){#new .top{flex-wrap:wrap;gap:0 10px;padding:8px 16px 0}#new .top .free-now summary{font-size:12px;padding:3px 7px;min-height:0}#new .top nav{flex:1 0 100%;margin:2px -4px 0;justify-content:space-between}#new .top nav a{padding:0 4px;min-height:44px;font-size:14.5px}
#new .big{padding:14px 14px 20px;gap:14px}#new .bx{padding:16px}#new .mn{border:0;padding:0;gap:11px}#new .mn .ov{font-size:13px}#new .mn h2{font-size:30px}#new .ch{overflow-x:auto;margin-right:-14px;padding-right:14px;gap:7px;scrollbar-width:none;flex-wrap:nowrap}#new .ch>button{flex:none;grid-template-columns:auto;justify-items:center;padding:6px 11px;min-height:50px}#new .ch em{grid-row:2;grid-column:1;font-size:12px;padding:1px 6px;margin-top:3px}#new .ch b{font-size:14.5px}#new .ch .fld{display:none}#new .only2 .fld{display:block}#new .tm{height:336px}#new .tl{padding:7px}#new .mo{margin:7px 0;gap:6px}#new .mo .lg{width:28px;height:28px}#new .fa{grid-template-columns:1fr 1fr;gap:7px}#new .fa>div{padding:9px 11px;align-content:start}#new .fa b{font-size:21px}#new .fa span{font-size:12px;line-height:1.3;margin-top:2px}#new .fa .ad{grid-column:1/-1}#new .fa .ad b{font-size:15px}#new .ft{font-size:12px}#new .ft>:last-child{margin:0}#new .b3{min-height:0}#new .bt,#new .ln,#new .ac .bt,#new .pills button,#new select,#new .ow input,#new .ow button{min-height:44px}
#new .fl .pills{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;gap:5px}#new .fl .pills button{padding:0 10px;flex:none}#new .md .tabs{position:static}#new .hd h2{font-size:21px}#new .ac .bt{flex:1}#new .ac{width:100%}#new .ans{font-size:17px}#new .kp b{font-size:18px}#new .kp>div+div{padding-left:8px}#new .kp small{font-size:11.5px}#new .two2c{grid-template-columns:minmax(0,1fr)}#new .t :is(th,td){padding:0 5px;height:54px}#new .t thead button{min-height:44px;align-content:center}#new .t :is(th,td):first-child{padding-left:16px}#new .mf{grid-template-columns:28px 84px minmax(0,1fr) 62px;gap:9px}#new .mf small{display:none}#new h2.say1{font-size:22px}#new .first{display:block}#new .md>.say1{display:none}#new .ow{padding-right:4px;grid-template-columns:60px minmax(0,1fr) 96px 40px;gap:8px}#new .cmp{padding:14px 16px 24px}#new .cmp h1{display:block;font-size:22px}#new .all{padding:0 16px 24px}#new .md .facts{grid-template-columns:1fr 1fr}#new .md .facts div{padding:10px 8px}#new .ev .bt{flex:1}#new .cmp .side thead{top:calc(var(--bar,0px) + 88px)}}
@media(max-width:380px){#new .top h1{font-size:17px}#new .top nav a{font-size:14px;padding:0 2px}#new .ch>button{padding:6px 9px}}
`;

const START = String.raw`
let all = null, picture = null, shownFund = null, order = "size", filter = { kind: "", type: "", fee: "", who: "" }, words = "";
const KEY = "bullarrow_my_funds", reports = new Map(), box = $("shown"), cash = (value) => (value < 0 ? "−$" : "$") + many(Math.abs(Math.round(value)));
const CALLED = { "Space Exploration Technologies": "SpaceX", "Advanced Micro Devices": "AMD", "Taiwan Semiconductor Manufacturing Company": "TSMC", "Meta Platforms": "Meta", "Lilly (Eli)": "Eli Lilly", "Amazon.com": "Amazon", "Micron Technology": "Micron", "Palantir Technologies": "Palantir", "Cisco Systems": "Cisco", "Lam Research": "Lam Research", "Berkshire Hathaway": "Berkshire", "JPMorgan Chase": "JPMorgan" };
const firm = (name) => CALLED[name] ?? name.replace(/\s*\((?:The|Class \w)\)$/, "").replace(/(?:,? (?:Inc|Corp|Ltd|Co|plc|N\.V|S\.A)\.?|,? (?:Corporation|Company|Incorporated|Limited|Holdings|Holding N\.V\.|PLC|SE|AG))+$/, "").replace(/ &$/, "") ;
const SHORTER = { "Applied Materials": "Applied Mat.", "Palo Alto Networks": "Palo Alto", "Robinhood Markets": "Robinhood", "CRISPR Therapeutics": "CRISPR", "Circle Internet Group": "Circle", "Texas Instruments": "Texas Inst.", "Lam Research": "Lam", "UnitedHealth Group": "UnitedHealth" };
const tidy = (name) => name.replace(/&amp;/g, "&").replace(/\((?:R|SM|TM)\)/g, "").replace(/ CO of /, " Company of ").replace(/,? (?:Inc\.?|Series 1)$/i, "");
const brief = (name) => name.replace(/(?: Index)? (?:Fund|Trust)$/, "");
const SHORT = { QQQ: "Invesco QQQ", FCNTX: "Contrafund", ARKK: "ARK Innovation", VTI: "Total Market", VOO: "S&P 500", SCHD: "US Dividend" };
function logo([name, ticker]) {
    const plain = el("span", { className: "lg", ariaHidden: "true" }, name[0]);
    if (ticker) { const image = el("img", { alt: "", className: "lg", decoding: "async" }); image.addEventListener("load", () => plain.replaceWith(image), { once: true }); image.src = "/logos/" + ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp"; }
    return plain;
}
const button = (text, go, look = "bt") => el("button", { type: "button", className: look, onclick: go }, text);
const addressOf = (address) => (address ? "?" + address.slice(1) : location.pathname); // "&tab=funds" as an address
const goTo = (address, up = true) => { history.pushState(null, "", addressOf(address)); if (up) scrollTo(0, 0); route(); };
const linkTo = (address, text, look) => el("a", { href: addressOf(address), className: look ?? "", onclick: (event) => { if (event.metaKey || event.ctrlKey || event.shiftKey) return; event.preventDefault(); goTo(address); } }, text);
function open(ticker) { part = "Summary"; goTo(ticker ? "&fund=" + encodeURIComponent(ticker) : "&tab=funds"); }
async function pictured() { if (!picture || picture.error) { picture = await ask("/fund-reports/picture?new=1"); for (const one of Object.values(picture.names ?? {})) one[0] = firm(one[0]); } return picture; }
async function listedFunds() { if (!all || all.error) { all = await ask("/fund-reports/names?new=1"); for (const one of all.funds ?? []) one[1] = tidy(one[1]); } return all; }
const theIndex = () => (picture?.market?.length ? new Map(picture.market) : null);
/** One fund's report. A fund whose prospectus doesn't say clearly which index is its own stands beside the S&P 500 if it owns large US companies, and lent says so. */
function report(asked) {
    const name = asked.toUpperCase();
    if (!reports.has(name)) reports.set(name, Promise.all([ask("/fund-reports/of?new=1&fund=" + encodeURIComponent(name)), pictured()]).then(([found]) => {
        if (found.error) { reports.delete(name); return found; }
        for (const one of Object.values(found.owns?.names ?? {})) one[0] = firm(one[0]);
        for (const one of found.owns?.near ?? []) one.name = tidy(one.name);
        const { fund } = found, market = theIndex();
        fund.name = tidy(fund.name);
        if (!fund.index && fund.kind === "US large" && market) { fund.index = "S&P 500"; fund.lent = true; fund.years = fund.years.map(([year, own]) => [year, own, market.get(year) ?? null]); }
        return found;
    }));
    return reports.get(name);
}
const saySo = (fund, one) => { if (fund.lent && one) { const walk = document.createTreeWalker(one, 4); while (walk.nextNode()) walk.currentNode.data = walk.currentNode.data.replace(/Its Index/g, "the S&P 500").replace(/its index|its own index/g, "the S&P 500").replace(/The fund’s own index/g, "The S&P 500"); } return one; };
/** A field that finds a fund by name or ticker. */
function finder(placeholder, chosen, label = "Find a fund") {
    const field = el("input", { type: "search", placeholder, autocomplete: "off", ariaLabel: label }), hits = el("ul", { className: "drop", hidden: true });
    let fits = [];
    const take = (one) => { field.value = ""; hits.hidden = true; chosen(one[2] || one[0], one); };
    const look = async () => {
        const text = field.value.trim(), symbol = text.toUpperCase(), parts = text.toLowerCase().split(/\s+/).filter(Boolean);
        if (!parts.length) { hits.hidden = true; return; }
        const listed = await listedFunds();
        if (field.value.trim() !== text) return;
        fits = listed.error ? [] : found(listed.funds, parts, symbol).slice(0, 7);
        hits.replaceChildren(...(fits.length ? fits.map((one) => el("li", {}, button([el("b", {}, one[1]), el("small", {}, [one[2] || one[8], one[16] ? money(one[16]) : ""].filter(Boolean).join(", "))], () => take(one), ""))) : [el("li", {}, el("p", {}, listed.error ?? "No stock fund fits. Bond and mixed funds aren’t here yet."))]));
        hits.hidden = false;
    };
    field.addEventListener("focus", listedFunds, { once: true });
    field.addEventListener("input", look);
    field.addEventListener("keydown", (event) => { if (event.key === "Enter" && fits.length && !hits.hidden) { event.preventDefault(); take(fits[0]); } else if (event.key === "Escape") hits.hidden = true; });
    const whole = el("div", { className: "fld" }, field, hits);
    whole.addEventListener("focusout", (event) => { if (!whole.contains(event.relatedTarget)) setTimeout(() => { if (!whole.contains(document.activeElement)) hits.hidden = true; }, 150); });
    return whole;
}
const isIt = (one, symbol) => one[2] === symbol || one[5].includes(symbol), bySize = (a, b) => (b[16] ?? 0) - (a[16] ?? 0);
function found(funds, parts, symbol) { // the ticker first, then the largest. Without words: every fund
    const fits = funds.filter((one) => parts.every((word) => one[1].toLowerCase().includes(word)) || (symbol && (one[2].startsWith(symbol) || one[5].includes(symbol))));
    return symbol ? fits.sort((a, b) => isIt(b, symbol) - isIt(a, symbol) || b[2].startsWith(symbol) - a[2].startsWith(symbol) || forAll(b) - forAll(a) || bySize(a, b)) : fits;
}
function save(name, rows) { // a table that a spreadsheet opens
    const text = "\ufeff" + rows.map((row) => row.map((one) => { const it = String(one ?? ""); return /^[=+@]/.test(it) ? "'" + it : /[",\n]/.test(it) ? '"' + it.replace(/"/g, '""') + '"' : it; }).join(",")).join("\r\n"), link = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: name + ".csv" });
    link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
// ---- Big Picture
function squares(items, x, y, width, height) { // each tile as large as its share, and as square as it can be
    const sum = items.reduce((total, one) => total + one[1], 0), out = [], rest = items.map(([who, value]) => [who, value * width * height / sum]);
    const worst = (row, side) => { const area = row.reduce((total, one) => total + one[1], 0); return Math.max(...row.map(([, value]) => Math.max(side * side * value / area / area, area * area / (side * side * value)))); };
    while (rest.length) {
        const side = Math.min(width, height), row = [rest.shift()];
        while (rest.length && worst([...row, rest[0]], side) <= worst(row, side)) row.push(rest.shift());
        const area = row.reduce((total, one) => total + one[1], 0), thick = area / side;
        let along = width >= height ? y : x;
        for (const [who, value] of row) { const long = value / thick; out.push(width >= height ? [who, x, along, thick, long] : [who, along, y, long, thick]); along += long; }
        if (width >= height) { x += thick; width -= thick; } else { y += thick; height -= thick; }
    }
    return out;
}
function lens(part) { // how far apart two circles of radius 1 stand if they share this part of their area
    let low = 0, high = 2;
    for (let at = 0; at < 50; at += 1) { const middle = (low + high) / 2, area = 2 * Math.acos(middle / 2) - middle / 2 * Math.sqrt(4 - middle * middle); if (area / Math.PI > part) low = middle; else high = middle; }
    return low;
}
function bigPicture(now) {
    const six = now.funds, tickers = six.map((one) => one.ticker), tools = { fund: six[0], company: now.fresh, names: now.names };
    const over = el("p", { className: "ov" }), title = el("h2", { ariaLive: "polite" }), chips = el("div", { className: "ch", role: "group", ariaLabel: "Funds" }), map = el("div", { className: "tm" }), facts = el("div", { className: "fa" }), key = el("div", { className: "k2" }), source = el("span", {});
    const nameOf = (who) => tools.names[who] ?? now.names[who] ?? ["Another company", ""], partIn = (who) => tools.fund.held.find(([one]) => one === who)?.[1] ?? now.shares[who]?.[tickers.indexOf(tools.fund.ticker)] ?? 0;
    const draw = () => {
        const { fund, company } = tools, top = fund.held.slice(0, 5), five = top.reduce((total, one) => total + one[1], 0), mine = company === null ? 0 : partIn(company), its = company === null ? "" : nameOf(company)[0];
        over.textContent = (narrow.matches ? "A fund is a basket. Put" : "A fund is a basket of companies. Put"); over.textContent += " $10,000 into " + (fund.ticker || fund.name) + ", and";
        title.textContent = company === null ? cash(five * 1e4) + " of It Is in " + Math.min(5, fund.count) + " Companies." : Math.round(mine * 1e4) ? cash(mine * 1e4) + " of It Is " + its + "." : mine ? "Less Than $1 of It Is " + its + "." : "None of It Is " + its + ".";
        chips.querySelectorAll("button[aria-pressed]").forEach((one, at) => { one.ariaPressed = String(six[at] === fund); const tag = one.querySelector("em"), values = now.shares[company]; tag.hidden = !values; if (values) { tag.textContent = !values[at] ? "None" : values[at] * 1e4 < 1 ? "<$1" : cash(values[at] * 1e4); tag.title = its + " in $10,000 of " + six[at].ticker; } });
        facts.replaceChildren(el("div", {}, el("b", {}, cash(five * 1e4)), el("span", {}, "in the five largest of " + many(fund.count) + " companies")), el("div", {}, el("b", {}, fund.fee * 1e4 < 1 && fund.fee ? "Under $1" : cash(fund.fee * 1e4)), el("span", {}, "in fees each year")), el("div", { className: "ad" }, el("span", {}, "Own two or more? See what they hold together."), button("+ Add My Funds", () => goTo("&tab=mine"), "bt main")));
        key.replaceChildren(el("span", {}, el("i", { css: { background: "var(--t5)" } }), "Five Largest"), ...(company !== null && mine ? [el("span", {}, el("i", { css: { background: "var(--tx)" } }), its + (now.shares[company] ? ", in Each Fund" : ""))] : []));
        source.replaceChildren((narrow.matches ? "" : "Tile size: your dollars in that company. Press one to follow it. ") + (fund.ticker || fund.name) + "’s ", el("a", { href: fund.link, rel: "noopener" }, "list of " + dayOf(fund.day)), ", from the SEC.");
        tiles();
    };
    const tiles = () => {
        const wide = map.clientWidth, high = map.clientHeight, { fund, company } = tools;
        if (!wide) return;
        const across = wide > high * 1.5, most = across ? (wide < 700 ? 20 : 34) : 12, mine = company === null ? 0 : partIn(company), rows = fund.held.slice(0, most).map((one) => [...one]), top = new Set(rows.slice(0, 5).map(([who]) => who));
        if (!rows.length) { map.replaceChildren(el("p", { className: "lit" }, "This fund’s list names no single companies.")); return; }
        if (mine * 1e4 >= 1 && !rows.some(([who]) => who === company)) rows[rows.length - 1] = [company, mine];
        const sum = rows.reduce((total, one) => total + one[1], 0), whole = Math.max(1, sum), other = fund.count - rows.length, rest = other > 0 ? whole - sum : 0, side = rest ? Math.max(rest / whole, across ? 0.1 : 0.14) : 0, restWide = across ? wide * side : wide, restHigh = across ? high : high * side;
        const made = squares(rows, 0, 0, across ? wide - restWide : wide, rest && !across ? high - restHigh : high).map(([who, x, y, width, height]) => {
            const value = rows.find((one) => one[0] === who)[1] * 1e4, [name, ticker] = nameOf(who), small = width < 66 || height < 74, least = Math.min(width, height), fits = (text, size) => text.length * size * 0.57 < width - 18;
            let called = name, size = Math.max(11.5, Math.min(17, least * 0.12));
            if (!fits(called, size)) called = SHORTER[name] ?? called;
            if (!fits(called, size)) size = 11.5;
            if (!fits(called, size)) called = ticker || name;
            const look = { left: x + "px", top: y + "px", width: Math.max(width - 4, 1) + "px", height: Math.max(height - 4, 1) + "px", "--g": Math.max(18, Math.min(52, least * 0.3)) + "px", "--n": size + "px", "--s": Math.max(13, Math.min(34, least * 0.19)) + "px" }, tip = name + ": " + cash(value) + " of $10,000, " + percent(value / 1e4);
            return el("button", { type: "button", className: "tl" + (who === company ? " x" : "") + (top.has(who) ? " t5" : "") + (small ? " sm" : ""), css: look, title: tip, ariaLabel: tip, ariaPressed: String(who === company), onclick: () => { tools.company = who; draw(); } }, logo([name, ticker]), small ? (width > 50 && height > 58 && ticker ? el("span", { className: "nm", css: { "--n": "11px", "margin-top": "0" } }, ticker) : null) : el("span", { className: "nm" }, called), el("b", {}, cash(value)));
        });
        if (rest) {
            const room = Math.max(0, Math.floor((restWide - 14) / (across ? 42 : 34))) * Math.max(0, Math.floor((restHigh - (across ? 96 : 66)) / (across ? 42 : 34))), names = fund.held.filter(([who]) => !rows.some((one) => one[0] === who) && nameOf(who)[1]).slice(0, Math.min(room, 32));
            made.push(el("div", { className: "tl o", css: { left: (across ? wide - restWide : 0) + "px", top: (across ? 0 : high - restHigh) + "px", width: restWide - 4 + "px", height: restHigh - 4 + "px" } }, el("span", { className: "nm" }, many(other) + " More" + (restWide > 130 ? (other === 1 ? " Company" : " Companies") : "")), el("div", { className: "mo" }, names.map(([who]) => logo(nameOf(who)))), el("b", {}, cash(rest * 1e4))));
        }
        map.replaceChildren(...made);
    };
    const other = async (ticker) => {
        const found = await report(ticker);
        if (found.error || !found.owns?.fund?.held?.length) { title.textContent = found.error ? "That Didn’t Work." : "We Have No List for " + ticker + "."; over.textContent = found.error ?? "We found no report on what it owns at the SEC."; return; }
        const { fund, owns } = found;
        tools.names = owns.names;
        tools.fund = six.find((one) => one.ticker === fund.ticker) ?? { ticker: fund.ticker || "", name: fund.name, fee: costOf(fund), day: owns.fund.day, link: owns.fund.link, count: owns.fund.count, held: listOf(owns.fund.held).sort((a, b) => b[1] - a[1]) };
        draw();
    };
    const field = () => finder("Any Fund…", other, "Show any fund");
    chips.append(...six.map((one) => el("button", { type: "button", ariaPressed: "false", title: one.name, onclick: () => { tools.fund = one; tools.names = now.names; draw(); } }, el("b", {}, one.ticker), el("small", {}, SHORT[one.ticker] ?? one.name), el("em", {}))), field());
    const whole = el("div", { className: "big" }, el("section", { className: "bx mn" }, el("div", {}, over, title), chips, narrow.matches ? el("div", { className: "only2" }, finder("Any other fund, by name or ticker", other, "Show any fund")) : null, el("div", { className: "wm" }, map, facts), el("div", { className: "ft" }, key, source)),
        el("div", { className: "r3" }, now.pair ? twoFees(now.pair) : null, six.length > 1 ? overlap(now) : null, keepUp(now.any)), howWeCount(now));
    let last = 0;
    new ResizeObserver(() => { if (Math.abs(map.clientWidth - last) > 1) { last = map.clientWidth; tiles(); } }).observe(map);
    show(whole);
    draw();
}
function twoFees({ first, last, funds }) {
    const [cheap, dear] = [...funds].sort((a, b) => a.fee - b.fee), gap = cheap.became - dear.became, called = (one) => tidy(one.name).replace(/ Index Fund.*| Fund$/, "");
    const bar = (one, miss) => el("div", { className: "fb" }, el("div", {}, el("span", {}, called(one)), el("b", {}, cash(Math.round(one.became / 10) * 10))), el("p", {}, el("i", { css: { width: one.became / cheap.became * 100 + "%" } }), miss ? el("em", { css: { width: miss / cheap.became * 100 + "%" } }) : null), el("small", {}, cash(one.fee * 1e4) + " a year in fees on $10,000"));
    return gap <= 0 ? null : el("section", { className: "bx b3" }, el("h2", {}, "Same Companies, Higher Fee"), el("p", { className: "bn rd" }, "−" + cash(Math.round(cheap.became / 10) * 10 - Math.round(dear.became / 10) * 10)), el("p", { className: "cp" }, "An example we picked: both funds own the same 500 companies. $10,000 after 20 years, " + first + " to " + last + ":"), bar(cheap), bar(dear, gap), el("p", { className: "lit" }, "From both prospectuses at the SEC."), button("See Any Fund’s Cost", () => { part = "Cost"; goTo("&fund=" + dear.ticker); }, "ln"));
}
function overlap(now) {
    const tickers = now.funds.map((one) => one.ticker), pair = [tickers.includes("QQQ") ? "QQQ" : tickers[0], tickers.includes("VOO") ? "VOO" : tickers[1]], shown = el("div", {}), says = el("p", { className: "cp", role: "status", css: { "margin-bottom": "4px" } }), from = el("p", { className: "lit" });
    const draw = () => {
        const [a, b] = pair, [same, ids] = now.same[a + " " + b] ?? now.same[b + " " + a] ?? [1, []], apart = same > 0.995 ? 0 : same < 0.005 ? 2.06 : lens(same), r = 86, left = 165 - apart * r / 2, right = 165 + apart * r / 2, chart = svg("svg", { viewBox: "0 0 330 176", class: "vn", role: "img", "aria-label": a + " and " + b + " are " + percent(same, 0) + " the same" });
        const clip = svg("clipPath", { id: "vn" }); clip.append(svg("circle", { cx: left, cy: 88, r })); const defs = svg("defs"); defs.append(clip);
        chart.append(defs, svg("circle", { cx: left, cy: 88, r, fill: "var(--sun)" }), svg("circle", { cx: right, cy: 88, r, fill: "var(--soft)" }), svg("circle", { cx: right, cy: 88, r, fill: "var(--both)", "clip-path": "url(#vn)" }));
        const roomy = same > 0.35;
        if (same >= 0.12) chart.append(svg("text", { x: 165, y: roomy ? 80 : 99, "text-anchor": "middle", class: "pc", style: same < 0.25 ? "font-size:21px" : "" }, percent(same, 0)));
        if (roomy) ids.forEach((who, at) => { const ticker = now.names[who]?.[1]; if (ticker) { const back = svg("rect", { x: 165 - 29 + at % 2 * 32, y: 94 + (at >> 1) * 30, width: 26, height: 26, rx: 7, fill: "#fff" }), image = svg("image", { x: 165 - 29 + at % 2 * 32, y: 94 + (at >> 1) * 30, width: 26, height: 26, href: "/logos/" + ticker.replace(/[^A-Za-z0-9.-]/g, "_") + ".webp", style: "clip-path:inset(0 round 7px)" }); image.addEventListener("error", () => { image.remove(); back.remove(); }); chart.append(back, image); } });
        if (same < 0.8) chart.append(svg("text", { x: left - r + Math.min(apart * r, 2 * r) / 2, y: 93, "text-anchor": "middle", class: "tk" }, a), svg("text", { x: right + r - Math.min(apart * r, 2 * r) / 2, y: 93, "text-anchor": "middle", class: "tk" }, b));
        shown.replaceChildren(chart);
        from.textContent = "From their lists of " + [...new Set([a, b].map((one) => dayOf(now.funds.find((it) => it.ticker === one).day)))].join(" and ") + ".";
        says.replaceChildren("Of every $100 in " + a + ", " + b + " holds ", el("b", {}, (same && same < 0.005 ? "less than $1" : "$" + Math.round(same * 100)) + " just the same"), ".");
    };
    const pick = (at) => { const one = el("select", { ariaLabel: at ? "Second fund" : "First fund", onchange: () => { const other = pair[1 - at]; if (one.value === other) { pair[1 - at] = pair[at]; both[1 - at].value = pair[at]; } pair[at] = one.value; draw(); } }, tickers.map((name) => el("option", { value: name }, name))); one.value = pair[at]; return one; }, both = [pick(0), pick(1)];
    draw();
    return el("section", { className: "bx b3" }, el("h2", {}, "How Much Two Funds Overlap"), el("div", { className: "pk" }, both[0], "and", both[1]), shown, says, from, button("See What Both Own", () => goTo("&" + compareAddress(pair).slice(1)), "ln"));
}
function keepUp(any) {
    const KINDS = [["US large", "Large US", "Managed funds of large US companies"], ["US smaller", "Smaller US", "Managed funds of smaller US companies"], ["foreign", "Foreign", "Managed foreign and world funds"], ["index", "Index Funds", "Plain index funds of all kinds"]], number = el("p", { className: "bn" }), says = el("p", { className: "cp" }), dots = el("div", { className: "dt" }), key = el("div", { className: "k2" }), pills = el("div", { className: "pills kinds", role: "group", ariaLabel: "Kind of fund", hidden: true });
    const draw = (kind) => {
        const [kept, behind, gone] = any[kind];
        number.textContent = kept + " of 100";
        says.textContent = KINDS.find((one) => one[0] === kind)[2] + " that kept up with their index over five years, after fees:";
        dots.role = "img"; dots.ariaLabel = kept + " kept up, " + behind + " fell behind, " + gone + " closed";
        dots.replaceChildren(...Array.from({ length: 100 }, (_, at) => el("i", { className: at < kept ? "" : at < kept + behind ? "be" : "go" })));
        key.replaceChildren(...[["var(--kept)", kept + " Kept Up"], ["var(--behind)", behind + " Behind"], ["", gone + " Closed or Merged"]].map(([color, text]) => el("span", {}, el("i", { css: color ? { background: color } : { border: "1.5px solid var(--behind)" } }), text)));
        for (const [at, one] of [...pills.children].entries()) one.ariaPressed = String(KINDS[at][0] === kind);
    };
    pills.append(...KINDS.map(([kind, name]) => button(name, () => draw(kind), "")));
    draw("US large");
    const more = button("See Other Kinds", () => { pills.hidden = false; more.remove(); pills.children[1].click(); pills.children[1].focus(); }, "ln");
    return el("section", { className: "bx b3" }, el("h2", {}, "Can Managers Keep Up?"), number, says, pills, dots, key, el("p", { className: "cp", css: { margin: "12px 0 4px" } }, el("b", {}, any.index[0] + " of 100"), " plain index funds did."), el("p", { className: "lit" }, "Our count of funds from 2018 to 2020 on, from filings at the SEC."), more);
}
const howWeCount = (now) => el("details", { className: "how" }, el("summary", {}, "How We Count, and What This Doesn’t Prove"),
    el("p", {}, "What a fund owns is from its own list at the SEC. Funds publish it about two months late, so it may have changed since. $10,000 is shared out by the weights on that day. Two share classes of one company count as one."),
    el("p", {}, "Same: for each company the smaller of the two shares, added up. Two funds can own the same companies and still be less alike, if the amounts differ."),
    now.pair ? el("p", {}, "The two funds with different fees are an example we picked to show what a fee does. Their returns are from their prospectuses, for whole calendar years, after fees.") : null,
    el("p", {}, "Kept up: at most 0.25 points a year behind the fund’s own index over five years, after fees. Counted from the middle of 2018, 2019 and 2020. Those years overlap, so this is less than three separate tests. Funds that closed or merged count as not having kept up."),
    el("p", {}, "The company that opens this page is the one that most of the funds’ money went into between their last two lists. Past returns don’t tell what comes next. This is information, not advice to buy or sell. Put together on " + dayOf(now.made) + "."));
// ---- Funds
const ROWS = { fee: [["Fee on", "$10,000"], (a, b) => feeOf(a) - feeOf(b)], ten: [["Yearly Gain,", "Ten Years"], (a, b) => (b[9] ?? -9) - (a[9] ?? -9)], worst: [["Worst Year", "of Ten"], (a, b) => (b[10] ?? -9) - (a[10] ?? -9)] };
const feeCash = (fee) => fee && fee * 1e4 < 1 ? "<$1" : cash(fee * 1e4);
function fundList(listed, current) {
    let most = 40;
    const field = el("input", { type: "search", placeholder: "Fund name or ticker", autocomplete: "off", ariaLabel: "Search the funds", value: words }), body = el("tbody"), told = el("span", { className: "lit", role: "status" }), heads = el("tr"), further = button("Show More", () => { most += 60; draw(); });
    const draw = () => {
        const symbol = words.trim().toUpperCase(), parts = words.toLowerCase().split(/\s+/).filter(Boolean);
        const fits = found(listed.funds, parts, symbol).filter((one) => (!filter.kind || one[3] === filter.kind) && (!filter.type || (filter.type === "index") === Boolean(one[15])) && (!filter.fee || feeOf(one) < 0.005) && (filter.who || forAll(one) || (symbol && isIt(one, symbol))));
        if (!symbol || order !== "size") fits.sort(order === "size" ? bySize : ROWS[order][1]);
        told.textContent = (order === "size" ? (symbol ? "" : "Largest first, ") : { fee: "Lowest fee first, ", ten: "Highest gain first, ", worst: "Mildest first, " }[order]) + many(fits.length) + (filter.who ? " funds" : " you can buy") + ". Ten years: to each fund’s newest full year.";
        heads.replaceChildren(el("th", { scope: "col" }, el("button", { type: "button", ariaPressed: String(order === "size"), title: "Largest first", onclick: () => { order = "size"; draw(); } }, "Fund")), ...Object.entries(ROWS).map(([name, [[one, two]]]) => el("th", { scope: "col" }, el("button", { type: "button", ariaPressed: String(order === name), title: "Sort", onclick: () => { order = order === name ? "size" : name; draw(); } }, el("span", {}, one), el("span", {}, two)))));
        body.replaceChildren(...fits.slice(0, most).map((one) => el("tr", { className: [one[2], one[0]].includes(current) ? "me" : "", onclick: (event) => { if (!event.target.closest("a")) openHere(one[2] || one[0]); } }, el("td", {}, el("a", { href: "?fund=" + encodeURIComponent(one[2] || one[0]), onclick: (event) => { if (event.metaKey || event.ctrlKey || event.shiftKey) return; event.preventDefault(); openHere(one[2] || one[0]); } }, el("b", {}, brief(one[1])), el("small", {}, [one[2] || one[8], one[16] ? money(one[16]) : ""].filter(Boolean).join(", ")))), [feeCash(feeOf(one)), one[9] === null ? "–" : percent(one[9]), one[10] === null ? "–" : percent(one[10])].map((text) => el("td", {}, text)))), ...(fits.length ? [] : [el("tr", {}, el("td", { colSpan: 4 }, "No fund fits. Bond and mixed funds aren’t here yet."))]));
        further.hidden = fits.length <= most;
    };
    const openHere = (who) => { part = part === "Summary" || narrow.matches ? "Summary" : part; const at = $("list")?.scrollTop ?? 0; goTo("&fund=" + encodeURIComponent(who), innerWidth <= 820); keptAt = at; };
    const choose = (label, name, choices) => { const group = el("div", { className: "pills", role: "group", ariaLabel: label }); group.append(...choices.map(([value, text]) => el("button", { type: "button", ariaPressed: String(filter[name] === value), onclick: (event) => { filter[name] = value; for (const one of group.children) if (one !== more) one.ariaPressed = String(one === event.currentTarget); draw(); } }, text))); return group; };
    const more = el("button", { type: "button", ariaExpanded: "false", onclick: () => { rest.hidden = !rest.hidden; more.ariaExpanded = String(!rest.hidden); } }, "Filters");
    const kindsRow = choose("Kind of fund", "kind", [["", "All"], ...Object.entries(KIND)]), rest = el("div", { hidden: !(filter.type || filter.fee || filter.who), css: { display: "grid", gap: "7px" } }, choose("Index funds or managers", "type", [["", "Any Type"], ["index", "Index Funds"], ["managed", "Other Funds"]]), choose("Fee", "fee", [["", "Any Fee"], ["cheap", "Under $50 on $10,000"]]), choose("Who can buy them", "who", [["", "You Can Buy"], ["every", "All " + many(listed.funds.length)]]));
    kindsRow.append(more);
    field.addEventListener("input", () => { words = field.value; most = 40; draw(); });
    draw();
    return el("div", { className: "ls" }, el("div", { className: "fl" }, el("div", { className: "fld" }, field), kindsRow, rest, el("div", { className: "row" }, told, linkTo("&tab=table", "Full Table", "nb"))), el("div", { className: "sc", id: "list", tabIndex: -1 }, el("table", { className: "t" }, el("thead", {}, heads), body), el("div", { css: { padding: "12px 16px" } }, further)));
}
let keptAt = 0;
function answerOf(fund, whole) { // one sentence of figures, and none about what comes next
    const common = sharedYears([fund]), run = Math.min(common.years.length, 10), name = fund.ticker || fund.name;
    if (!run) return "We don’t have its yearly returns yet.";
    const became = (values) => cash(values.slice(-run).reduce((total, one) => total * (1 + one), 10000)), span = run === 1 ? "in " + common.years.at(-1) : "in " + word(run).toLowerCase() + " years", part = whole.slice(-run), full = part.length === run && part[0][0] === common.years.at(-run);
    return name + " turned $10,000 into " + became(common.of[0]) + " " + span + (full ? ". The " + fund.index + " made it " + became(part.map((one) => one[2])) + "." : ", after fees.");
}
function aFund(found_) {
    const { fund, owns } = found_, record = spans(fund.years), name = fund.ticker || fund.who, own = fund.years.filter((one) => one[1] !== null), ten = record.whole.slice(-10), low = own.length ? own.reduce((least, one) => (one[1] < least[1] ? one : least)) : null;
    kinds = found_.kinds;
    document.title = fund.name + ": BullArrow";
    const held = owns?.fund?.held?.length ? listOf(owns.fund.held).sort((a, b) => b[1] - a[1]) : [], same = held.length && owns.market && owns.market.name !== owns.fund.name ? inCommon(owns.fund.held, owns.market.held).reduce((total, one) => total + one[1], 0) : null;
    const facts = [["Fee on $10,000", feeCash(costOf(fund)), "a year"], ten.length ? [fund.lent ? "Beat the S&P 500" : "Beat Its Index", ten.filter((one) => one[1] > one[2]).length + " of " + ten.length, ten.length === 1 ? "year" : "years"] : ["Companies", owns ? many(owns.fund.count) : "–", "in the fund"], [own.length > 1 ? "Worst Year Since " + own[0][0] : "Worst Year", low ? percent(low[1]) : "–", low ? "in " + low[0] : "not in our data yet"], same === null ? ["Companies", owns ? many(owns.fund.count) : "–", "in the fund"] : ["Overlap With VOO", percent(same, 0), "of the money"]];
    const mine = button("", () => { addMine(name); tell(); }), tell = () => { const has = myFunds().some((one) => one[0] === name) && !isExample(); mine.textContent = has ? "✓ In My Funds" : "+ My Funds"; }; tell();
    const save_ = () => save(name + "-fund-report", [["Fund", fund.name], ["Ticker", fund.ticker], ["Yearly fee, %", (costOf(fund) * 100).toFixed(3)], ["Prospectus", fund.link], ["List of holdings", owns?.fund?.link ?? ""], [], ["Year", "Fund, %", (fund.index || "Index") + ", %"], ...fund.years.map(([year, a, b]) => [year, a === null ? "" : (a * 100).toFixed(2), b === null ? "" : (b * 100).toFixed(2)]), [], ["Company on " + (owns?.fund?.day ?? ""), "Ticker", "Share, %"], ...held.map(([who, share]) => [...(owns.names[who] ?? ["Another company", ""]), (share * 100).toFixed(3)])]);
    const chart = growthPart(fund, record.whole) ?? (own.length > 2 ? el("div", {}, el("h2", {}, "What $10,000 Became"), growthOfAll([fund], sharedYears([fund]))) : null);
    const biggest = held.length ? el("div", {}, el("h3", {}, "Largest Companies "), el("p", { className: "lit" }, percent(held.slice(0, 10).reduce((total, one) => total + one[1], 0), 0) + " in the largest ten"), el("ul", { className: "own" }, held.slice(0, 6).map(([who, share]) => companyRow(owns.names[who] ?? ["Another company", ""], share, held[0][1]))), toPart("Holdings", "See All Holdings", "ln")) : el("div", {}, el("h3", {}, "What It Owns"), el("p", { className: "lit" }, owns ? "It holds other things than single companies." : "We found no list of its holdings at the SEC. Trusts and very new funds file none, or not yet."));
    const changed = owns?.fund?.before && held.length ? el("div", {}, el("h3", {}, "What Changed Since " + dayOf(owns.fund.before).replace(/, \d+$/, "")), el("p", { css: { margin: "4px 0 16px" } }, el("b", {}, many(owns.fund.newCount)), owns.fund.newCount === 1 ? " company is new, " : " companies are new, ", el("b", {}, many(owns.fund.goneCount)), owns.fund.goneCount === 1 ? " is gone." : " are gone.")) : null;
    const lately = own.slice(-10).map((one) => one[1]), sector = Object.entries(owns?.fund?.sectors ?? {}).sort((a, b) => b[1] - a[1])[0], bumps = [lately.length > 4 ? ["Yearly Ups and Downs", "±" + (swing(lately) * 100).toFixed(0) + " pts", "most years fell this close to its average"] : null, fund.low ? ["Worst Quarter", percent(fund.low), "three months, in up to ten years"] : null, fund.taxes ? ["After Top Taxes", percent(fund.taxes[2]), "a year, over " + fund.taxes[0] + " years"] : null, sector ? ["Largest Sector", percent(sector[1], 0), sector[0]] : null].filter(Boolean);
    const summary = [chart ? el("section", {}, chart) : null, el("section", { className: "two2c" }, biggest, el("div", {}, changed, el("h3", {}, "Fee Beside Its Kind"), feeRows(costRows(fund, found_).rows), toPart("Cost", "What Fees Take", "ln"))), bumps.length ? el("section", { className: "facts" }, bumps.map(([what, value, below]) => el("div", {}, el("span", {}, what), el("b", {}, value), el("small", {}, below)))) : null];
    const middle = el("div", { className: "md" }, innerWidth <= 820 ? linkTo("&tab=funds", "← All Funds", "back") : null, el("div", { className: "hd" }, el("div", {}, el("h2", {}, fund.name), el("p", { className: "lit" }, [fund.ticker || fund.family, kinds[fund.kind].replace(/^funds of /, "").replace(/ funds$/, "").replace(/^./, (one) => one.toUpperCase()), fund.plain ? "index fund" : "", owns?.fund?.size ? money(owns.fund.size) : ""].filter(Boolean).join(", "))), el("div", { className: "ac" }, mine, button("+ Compare", () => goTo("&" + compareAddress([name, held.length && name !== "VOO" ? "VOO" : "VTI"]).slice(1))), button("↓ Table", save_))),
        el("p", { className: "ans" }, answerOf(fund, record.whole)), el("div", { className: "kp" }, facts.map(([what, value, below]) => el("div", {}, el("small", {}, what), el("b", {}, value), el("small", {}, below)))),
        ...inParts([["Summary", summary], ["Holdings", holdingsPart(fund, owns)], ["Cost", costPart(fund, found_)], ["Record", [record.whole.length ? recordBlock(fund, record) : ownYears(fund), everyYear(fund, record, found_.middle), managersBlock(fund, "w12")]]]));
    return el("div", { className: "wk one" }, fundList(all, name), saySo(fund, middle), saySo(fund, evidence(fund, owns, record, found_)));
}
function ownYears(fund) { // no index to hold them against
    const years = fund.years.filter((one) => one[1] !== null);
    return !years.length ? block("w12", "No Yearly Returns Yet", say("We couldn’t read a full calendar year from its filings.")) : block("w12", "Every Year, After Fees", say("Its prospectus doesn’t say clearly which index is its own, so these stand alone."), el("table", {}, el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Year"), el("th", { scope: "col" }, "Fund"))), el("tbody", {}, [...years].reverse().map((one) => el("tr", {}, el("th", { scope: "row" }, String(one[0])), el("td", {}, percent(one[1])))))));
}
function evidence(fund, owns, record, found_) {
    const quote = leavingWords(fund), since = leaverSince(fund), near = owns?.near ?? [], alerts = [
        fund.leaves ? [el("b", {}, "Change of manager. "), (quote ? "“" + quote + "”" : "The prospectus names a manager who leaves.") + (since ? " " + since : ""), " From the ", el("a", { href: fund.link, rel: "noopener" }, "prospectus of " + dayOf(fund.filed)), "."] : null,
        fund.lent && fund.years.length ? [el("b", {}, "Beside the S&P 500. "), "We couldn’t tell from its prospectus which index is its own. So we hold it against the S&P 500, which may not be what it aims at."] : null,
        fund.sold === false || fund.limits ? [el("b", {}, "Not for everybody. "), fund.limits ? "“" + fund.limits + "”" : fund.ticker ? "Its company offers it only inside certain accounts or other funds." : "It has no ticker: it is sold inside insurance contracts, pension plans or other funds."] : null,
        fund.narrow === "index" ? [el("b", {}, "Another index. "), "It follows an index of its own that our data doesn’t have, so here it is held against the " + fund.index + ". A gap comes from that and doesn’t show how well it follows its own."] : fund.narrow ? [el("b", {}, "A broader index. "), "It buys one " + (fund.narrow === "place" ? "part of the world" : "industry") + ", but is held against the " + fund.index + ". Part of any gap comes from that."] : null].filter(Boolean);
    const both = speaks(fund, record, owns), cheaper = near.filter((one, at) => !at || one.share >= 0.2).slice(0, 4);
    if (fund.lent && both) for (const one of both.querySelectorAll("li")) if (/isn’t built to beat|follows its index closely/.test(one.textContent)) one.remove();
    if (both) for (const one of both.querySelectorAll("div")) if (!one.querySelector("li")) one.remove();
    return el("aside", { className: "ev", ariaLabel: "What speaks for and against it" }, alerts.length ? el("div", {}, el("h3", {}, "Worth Knowing"), alerts.map((one, at) => el("p", { className: "q" + (at || !fund.leaves ? " plain" : "") }, ...one))) : null, both?.childElementCount ? both : null,
        el("h3", {}, cheaper.length ? (cheaper[0].share >= 0.5 ? "Cheaper Funds Much Like It" : cheaper[0].share >= 0.2 ? "Cheaper Funds Partly Like It" : "No Cheaper Fund Is Much Like It") : "Cheaper Funds Like It"), cheaper.length ? alikeRows(cheaper, fund) : el("p", { className: "lit" }, owns?.fund?.held?.length ? "We found none with a lower fee that owns much of the same." : "Without a list of its companies we can’t say."),
        el("h3", {}, "Check It Yourself"), el("div", { className: "bts" }, el("a", { className: "bt", href: fund.link, rel: "noopener" }, "Prospectus"), owns?.fund?.link ? el("a", { className: "bt", href: owns.fund.link, rel: "noopener" }, "List of " + dayOf(owns.fund.day).replace(/^(\w{3})\w* (\d+),.*/, "$1 $2")) : null),
        el("p", { className: "lit", css: { "margin-top": "10px" } }, "All figures are from the fund’s own filings at the SEC. Returns are for whole calendar years, after fees. Past returns don’t tell what comes next. This is information, not advice to buy or sell."));
}
// ---- My Funds
const EXAMPLE = [["VOO", 20000], ["QQQ", 15000], ["FCNTX", 10000], ["SCHD", 5000]], COLORS = ["--f1", "--f2", "--f3", "--f4", "--f5", "--f6", "--f7", "--f8"].map((one) => "var(" + one + ")"), MOST_MINE = 8;
let inMind = null; // where the browser keeps nothing
const kept = () => { try { const own = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(own) ? own.filter((one) => Array.isArray(one) && typeof one[0] === "string" && one[1] >= 0).slice(0, MOST_MINE) : inMind; } catch { return inMind; } };
const isExample = () => !kept()?.length, myFunds = () => (isExample() ? EXAMPLE : kept());
const keep = (list) => { inMind = list; try { if (list?.length) localStorage.setItem(KEY, JSON.stringify(list)); else localStorage.removeItem(KEY); } catch { /* kept until the page closes */ } };
function addMine(name, amount = 10000) { const own = isExample() ? [] : kept(); if (!own.some((one) => one[0] === name) && own.length < MOST_MINE) keep([...own, [name, amount]]); }
async function myPage() {
    const list = myFunds(), example = isExample(), answers = await Promise.all(list.map(([name]) => report(name)));
    if (new URLSearchParams(location.search).get("tab") !== "mine") return;
    const good = list.map(([name, amount], at) => ({ name, amount, color: COLORS[at], ...answers[at] })), missing = good.filter((one) => one.error), funds = good.filter((one) => !one.error), sum = funds.reduce((total, one) => total + one.amount, 0), listed = funds.filter((one) => one.owns?.fund?.held?.length);
    const again = (next) => { keep(next); myPage(); }, own = () => list.map((one) => [...one]);
    const fees = funds.reduce((total, one) => total + one.amount * costOf(one.fund), 0), lost = funds.reduce((total, one) => total + one.amount * (1.07 ** 20 - (1.07 * (1 - costOf(one.fund))) ** 20), 0);
    const paste = el("textarea", { ariaLabel: "Your funds, one a line", placeholder: "VOO 20000\nFCNTX 10000" }), pasted = el("p", { className: "lit", role: "status" }), area = el("div", { hidden: true, css: { display: "grid", gap: "8px", "margin-top": "10px" } }, el("p", { className: "lit" }, "One fund a line: its ticker, then the dollars you have in it."), paste, pasted, button("Use This List", async () => {
        const rows = paste.value.split(/\n/).map((line) => line.toUpperCase().match(/\b([A-Z]{2,5})\b[^\d]*([\d,]+(?:\.\d+)?)?/)).filter(Boolean).map((one) => [one[1], Number((one[2] ?? "10000").replace(/,/g, ""))]), seen = new Map(); for (const [name, amount] of rows) seen.set(name, (seen.get(name) ?? 0) + amount);
        const asked = [...seen].slice(0, MOST_MINE), known = await Promise.all(asked.map(([name]) => report(name))), fits = asked.filter((one, at) => !known[at].error), not = asked.filter((one, at) => known[at].error).map((one) => one[0]);
        if (!fits.length) { pasted.textContent = "We found no stock fund in this list."; return; }
        keep(fits); await myPage(); if (not.length || seen.size > MOST_MINE) $("mine-note").textContent = (not.length ? "Not added, as we have no report on " + not.join(", ") + ". " : "") + (seen.size > MOST_MINE ? "Only the first " + MOST_MINE + " funds are counted." : "");
    }, "bt main"));
    const note_ = el("p", { className: "lit", role: "status", id: "mine-note" });
    const rows = good.map((one, at) => { const input = el("input", { inputMode: "numeric", value: cash(one.amount), ariaLabel: "Dollars in " + one.name, onfocus: () => input.select(), onkeydown: (event) => { if (event.key === "Enter") input.blur(); }, onchange: () => { const value = Number(input.value.replace(/[^\d.]/g, "")), next = own(); next[at][1] = Number.isFinite(value) ? Math.min(value, 1e9) : 0; again(next); } }); return el("div", { className: "ow" }, el("span", { className: "sy" }, one.name.length > 5 ? "Fund" : one.name), el("div", {}, one.error ? el("b", {}, "No report") : linkTo("&fund=" + encodeURIComponent(one.name), el("b", {}, one.fund.name)), el("small", {}, one.error ? "It may be a bond fund" : cash(one.amount * costOf(one.fund)) + " a year in fees")), input, button("×", () => { const next = own(); next.splice(at, 1); again(next); }, "")); });
    rows.forEach((one, at) => { one.lastChild.ariaLabel = "Take out " + good[at].name; });
    const left = el("div", { className: "ls" }, el("div", { className: "fl" }, el("div", { className: "row" }, el("h2", { css: { "font-size": "20px" } }, "My Funds"), example ? el("span", { className: "ex" }, "Example") : null, el("span", { className: "lit", css: { "margin-left": "auto" } }, "Stays in your browser")), finder(list.length >= MOST_MINE && !example ? "Eight funds at most" : example ? "+ Add your first fund" : "+ Add a fund", (name) => { addMine(name); myPage(); }, "Add a fund"), note_), el("div", {}, rows), el("div", { className: "tot" }, el("div", { className: "row" }, "Together", el("b", {}, cash(sum))), el("div", { className: "kp" }, el("div", {}, el("small", {}, "Fees This Year"), el("b", {}, cash(fees))), el("div", {}, el("small", {}, "Lost to Fees in 20 Years"), el("b", {}, cash(Math.round(lost / 10) * 10)))), el("p", { className: "lit" }, "After 20 years you would have this much less because of the fees: the fees themselves and what that money would have earned at 7% a year. Arithmetic, not a forecast."), el("div", { className: "bts", css: { "margin-top": "12px" } }, button("Paste a List", () => { area.hidden = !area.hidden; if (!area.hidden) paste.focus(); }), button("↓ Table", () => save("my-funds", [["Company", "Ticker", "Dollars", ...listed.map((one) => "Through " + one.name)], ...companies.map(([who, one]) => [...one.name, one.sum.toFixed(2), ...one.parts.map((it) => it.toFixed(2))])])), example ? null : button("Clear All", () => again(null))), area));
    const added = new Map();
    listed.forEach((one, at) => { for (const [who, share] of listOf(one.owns.fund.held)) { const it = added.get(who) ?? { name: one.owns.names[who] ?? ["Another company", ""], sum: 0, parts: listed.map(() => 0) }; it.sum += share * one.amount; it.parts[at] += share * one.amount; added.set(who, it); } });
    const companies = [...added].sort((a, b) => b[1].sum - a[1].sum), ten = companies.slice(0, 10).reduce((total, one) => total + one[1].sum, 0), known = listed.reduce((total, one) => total + one.amount, 0), most = companies[0]?.[1].sum ?? 1, body = el("div", {});
    let shown = 10;
    const line = ([, one]) => el("div", { className: "mf" }, logo(one.name), el("span", { title: one.name[0] }, one.name[0]), el("span", { className: "sg", title: listed.map((it, at) => it.name + " " + cash(one.parts[at])).join(", ") }, one.parts.map((value, at) => (value > 0 ? el("i", { css: { width: value / most * 100 + "%", background: listed[at].color } }) : null))), el("b", {}, cash(one.sum)), el("small", {}, percent(one.sum / known)));
    const more = button("", () => { body.append(...companies.slice(shown, shown + 50).map(line)); shown += 50; tellMore(); }, "ln"), tellMore = () => { more.hidden = shown >= companies.length; more.textContent = "Show " + many(Math.min(50, companies.length - shown)) + " More of " + many(companies.length) + " Companies"; };
    body.append(...companies.slice(0, shown).map(line)); tellMore();
    const pairs = []; for (let a = 0; a < listed.length; a += 1) for (let b = a + 1; b < listed.length; b += 1) pairs.push([listed[a].name, listed[b].name, inCommon(listed[a].owns.fund.held, listed[b].owns.fund.held).reduce((total, one) => total + one[1], 0)]); pairs.sort((a, b) => b[2] - a[2]);
    const title = () => known && companies.length ? el("h2", { className: "say1" }, "Of " + (example ? "These " : "Your ") + cash(known) + ", " + cash(ten) + " Is in " + (companies.length > 10 ? "Just Ten" : word(companies.length)) + " Companies.") : el("h2", { className: "say1" }, sum ? "We Have No Lists for These Funds" : "Add a Fund and Its Amount"), apart = listed.map((one, at) => [one, companies.slice(0, 10).reduce((total, it) => total + it[1].parts[at], 0)]).filter(([one, part]) => one.amount && part < one.amount * 0.05).map(([one]) => one.name);
    left.firstChild.prepend(el("div", { className: "first" }, title()));
    const middle = el("div", { className: "md mine" }, title(), el("p", { className: "say" }, "A fund is a basket. These are the companies inside " + (example ? "these " : "your ") + (listed.length === 1 ? "fund." : word(listed.length).toLowerCase() + " funds, added up.") + (apart.length && listed.length > 1 ? " " + apart.join(" and ") + (apart.length > 1 ? " own" : " owns") + " mostly other companies, so " + (apart.length > 1 ? "they hardly show" : "it hardly shows") + " here." : "")), listed.length < funds.length ? el("p", { className: "lit" }, "Not counted, as the SEC has no list: " + funds.filter((one) => !listed.includes(one)).map((one) => one.name).join(", ") + ".") : null, el("div", { className: "k2", css: { margin: "12px 0 8px" } }, listed.map((one) => el("span", {}, el("i", { css: { background: one.color } }), one.name))), body, more);
    const surprises = [], fresh = picture?.fresh, its = fresh === null || fresh === undefined ? null : added.get(fresh);
    if (its && its.sum >= 1) { const through = listed.filter((one, at) => its.parts[at] >= 1).map((one) => one.name); surprises.push(["plain", (example ? "These hold about " : "You own about "), el("b", {}, cash(its.sum)), " of " + its.name[0] + ", through " + through.join(", ").replace(/, ([^,]+)$/, " and $1") + "."]); }
    if (funds.length > 1 && fees > 0) { const dear = funds.map((one) => [one, one.amount / sum, one.amount * costOf(one.fund) / fees]).sort((a, b) => b[2] - b[1] - a[2] + a[1])[0]; if (dear[2] > dear[1] + 0.15) surprises.push(["", dear[0].name + " is ", el("b", {}, percent(dear[1], 0)), " of the money and ", el("b", {}, percent(dear[2], 0)), " of the fees."]); }
    for (const one of funds.filter((it) => it.fund.leaves).slice(0, 2)) { const quote = leavingWords(one.fund); surprises.push(["", "The manager of " + one.name + " changes. ", quote ? "“" + quote + "”" : "Its prospectus names one who leaves.", " From the ", el("a", { href: one.fund.link, rel: "noopener" }, "prospectus of " + dayOf(one.fund.filed)), "."]); }
    if (pairs[0]?.[2] >= 0.8) surprises.push(["plain", pairs[0][0] + " and " + pairs[0][1] + " are nearly the same fund: ", el("b", {}, percent(pairs[0][2], 0)), " of the money sits alike."]);
    const days = new Map(); for (const one of listed) days.set(one.owns.fund.day, [...(days.get(one.owns.fund.day) ?? []), one.name]);
    const right = el("aside", { className: "ev", ariaLabel: "What the funds have in common" }, pairs.length ? el("div", {}, el("h3", {}, "How Alike " + (example ? "These" : "Your") + " Funds Are"), el("p", { className: "lit" }, "The same companies, in the same amounts."), pairs.slice(0, 10).map(([a, b, same]) => el("div", { className: "pr" }, el("span", {}, el("b", {}, a), " and ", el("b", {}, b)), el("i", { css: { width: same * 100 + "%" } }), el("b", {}, percent(same, 0)))), linkTo("&" + compareAddress(listed.slice(0, 3).map((one) => one.name)).slice(1), listed.length > 2 ? "Compare Three of Them" : "Compare Them", "back")) : null, surprises.length ? el("div", {}, el("h3", {}, "What You May Not Know"), surprises.map(([look, ...inside]) => el("p", { className: "q " + look }, ...inside))) : null, listed.length ? el("div", {}, el("h3", {}, "How Old the Lists Are"), el("p", { className: "lit" }, [...days].map(([day, names]) => names.join(", ") + ": " + dayOf(day)).join(". ") + ". Funds publish them about two months late."), el("div", { className: "bts", css: { "margin-top": "8px" } }, listed.map((one) => el("a", { className: "bt", href: one.owns.fund.link, rel: "noopener" }, one.name + " at the SEC")))) : null);
    if (missing.length) note_.textContent = "We have no report on " + missing.map((one) => one.name).join(", ") + ".";
    show(el("div", { className: "wk mine1" }, left, middle, right));
}
// ---- the page
const TABS = [["", "Big Picture"], ["&tab=funds", "Funds"], ["&tab=mine", "My Funds"], ["&tab=compare", "Compare"]];
const nav = el("nav", { ariaLabel: "Parts of Fund Reports" }), asOf = el("span", { className: "asof" }), free = head?.querySelector(".free-now");
document.querySelector("#new .top").append(el("h1", {}, "Fund Reports"), ...(free ? [free] : []), nav, asOf);
if (head) head.style.display = "none";
for (let one = $("new"); one && one !== document.body; one = one.parentElement) if (one.matches(".block-container")) Object.assign(one.style, { maxWidth: "none", padding: "var(--bar-full) 0 0" }); else if (one.matches(".stVerticalBlock")) one.style.gap = "0";
let turn = 0;
async function route() {
    const asked = new URLSearchParams(location.search), fund = asked.get("fund"), side = asked.get("compare"), tab = fund ? "funds" : side !== null ? "compare" : asked.get("tab") ?? "", mine = ++turn, late = () => mine !== turn, wrong = (text) => { failed(text); $("wait").append(" ", button("Try Again", route, "ln")); };
    nav.replaceChildren(...TABS.map(([address, name]) => { const one = linkTo(address, name), on = address === (tab ? "&tab=" + (tab === "table" ? "funds" : tab) : ""); if (on) one.setAttribute("aria-current", "page"); return one; }));
    document.title = "Fund Reports: BullArrow"; shownNow = null;
    if (!box.childElementCount) { $("wait").textContent = "One moment…"; $("wait").hidden = false; }
    const first = await pictured();
    if (late()) return;
    if (!first.error) asOf.textContent = "SEC filings read " + dayOf(first.made);
    if (!tab) return first.error ? wrong(first.error) : bigPicture(first);
    if (tab === "mine") return myPage();
    const listed = await listedFunds();
    if (late()) return;
    if (listed.error) return wrong(listed.error);
    if (tab === "table") { everyFund(listed); box.prepend(linkTo("&tab=funds", "← Funds", "back")); box.className = "all"; return; }
    if (tab === "compare") {
        const names = [...new Set((side ?? "FCNTX,VOO,QQQ").split(",").filter(Boolean))].slice(0, MOST_FUNDS), found = (await Promise.all(names.map(report))).filter((one) => !one.error);
        if (late()) return;
        sideBySide(found); box.className = "cmp"; shownNow = found;
        for (const one of box.querySelectorAll("table.side")) { const save_ = button("↓ Table", () => save("funds-compared", [...one.rows].map((row) => row.className === "part" ? [row.cells[0].firstChild.data] : [...row.cells].map((cell) => [...cell.querySelectorAll("small")].reduce((text, it) => text.replace(it.textContent, " " + it.textContent), cell.textContent).trim())))); one.after(save_); }
        return;
    }
    const found = await report(fund ?? "FCNTX");
    if (late()) return;
    const at = keptAt; keptAt = 0;
    if (found.error) show(el("div", { className: "wk one" }, fundList(listed, ""), el("div", { className: "md" }, innerWidth <= 820 ? linkTo("&tab=funds", "← All Funds", "back") : null, el("p", { className: "ans" }, found.error)), el("aside", { className: "ev" })));
    else { const whole = aFund(found); if (!fund) whole.className = "wk list"; show(whole); }
    if (at) $("list").scrollTop = at;
}
addEventListener("popstate", route);
narrow.addEventListener("change", route);
{ const was = show; show = (...parts) => { box.className = ""; was(...parts); }; }
route();
`;

function changed(text, from, to) { // the parts that the new page needs in another way. A text that is no longer there is a mistake, which the tests find
    if (!text.includes(from)) throw new Error(`The page for visitors no longer has: ${from.slice(0, 60)}`);
    return text.replaceAll(from, to);
}

/** The whole page. */
export const NEW_PAGE = [
    ["</style>", `${LOOK}</style>`],
    ['<nav class="top"><a href="/fund-reports" id="all" hidden>← All Funds</a></nav>', '<div id="new"><div class="top"></div>'],
    ['<div id="shown" hidden></div>', '<div id="shown" hidden></div></div><i id="all" hidden></i>'],
    ["const show = ", "let show = "],
    ["high = small ? 220 : 290, right = 70", "high = small ? 220 : 205, right = 70"],
    ["history.pushState(null, \"\", list.length ? compareAddress(list) : location.pathname)", "history.pushState(null, \"\", compareAddress(list))"],
    ['        ["What It Returned"],', '        ["Lost to Fees in 20 Years", funds.map((fund) => Math.round(1000 * (1.07 ** 20 - (1.07 * (1 - costOf(fund))) ** 20)) * 10), (value) => "$" + many(value), null, -1],\n        ["What It Returned"],'],
    ['        ["Holdings Replaced a Year"', '        ...(picture?.fresh === null || !picture?.names?.[picture.fresh] ? [] : [["In " + picture.names[picture.fresh][0] + ", of $10,000", owned.map((one) => (one?.fund?.held?.length ? (listOf(one.fund.held).find(([who]) => who === picture.fresh)?.[1] ?? 0) * 1e4 : null)), (value) => "$" + many(Math.round(value)), null, 0]]),\n        ["Holdings Replaced a Year"'],
    ["Bold is the lowest cost", "Lost to fees: what fees and their lost growth take from $10,000, at 7% a year. Arithmetic, not a forecast. Shaded is the lowest cost"],
].reduce((page, [from, to]) => changed(page, from, to), OPEN_PAGE).replace(/let all = null;\nasync function route\(\)[\s\S]*?\nroute\(\);\n/, () => START);
