// The tab Statements of Company Financials: every line of a company's statements by year or quarter, as it stands now and as it was first reported,
// with the proof of the figure that is pressed, and the ways to take the data along. history.js shows it and lends it the small helpers.
//
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

const MOST = 9, COLUMN = 72, NAMES = 236, PHONE = 700;
const BRIEF = { key: "Key", income: "Income", balance: "Balance", cash: "Cash Flow", changed: "Changes" }; // for phones
const STRONG = /^(Gross Profit|Operating Income|Net Income|Total |Operating Cash Flow|Investing Cash Flow|Financing Cash Flow|Free Cash Flow|Revenue$|Pretax|EBITDA$|Diluted EPS)/;
const COSTS = /Cost|Research|SG&A|Interest|Tax|Expend|Paid|Buyback|Acquis|Expenses/; // below zero in a statement as money that goes out, and said without the sign
const HOLDS = [["Key Figures", "Growth, margins, cash and returns by year, as formulas you can change, with two charts"], ["Income Statement, Balance Sheet, Cash Flow", "Every year as it stands today, each with a link to its report"], ["First Reported", "The same years as each year's own report gave them. Yellow marks what changed later"],
    ["What Changed", "Each yearly figure that a later report changed, with the date and the report"], ["Quarters, Quarters First Reported", "The same for every quarter"], ["All Data", "Everything in one long table with the date each figure was filed, for pivot tables and tests of the past"]];

const STYLE = `
.cs-head {display: flex; justify-content: space-between; align-items: flex-start; gap: 1.5rem;} .cs-head h2 {margin: 0 0 .3rem; padding: 0; font-size: clamp(1.5rem, 2.6vw, 2.05rem); font-weight: 700; line-height: 1.14; letter-spacing: -.028em; overflow-wrap: anywhere;} .cs-head p {margin: 0; max-width: 46em; line-height: 1.5; color: var(--c-muted);} .cs-head .button {flex: none;} .cs-button {min-height: 44px; padding: .4rem 1.1rem; font: inherit; font-size: var(--text); font-weight: 600; cursor: pointer; white-space: nowrap;} .cs-button.main {background: var(--c-accent); border-color: var(--c-accent); color: var(--c-on-accent);}
.cs-tabs {display: flex; gap: 1.7rem; margin: 1rem 0 .9rem; border-bottom: 1px solid var(--c-line); overflow-x: auto; scrollbar-width: none;} .cs-tabs button {min-height: 44px; margin-bottom: -1px; padding: .3rem 0 .6rem; font: inherit; font-size: var(--text); font-weight: 500; color: var(--c-muted); background: none; border: 0; border-bottom: 2px solid transparent; cursor: pointer; white-space: nowrap;} .cs-tabs button[aria-selected=true] {font-weight: 600; color: var(--c-ink); border-color: var(--c-accent);}
.cs-ways {display: flex; flex-wrap: wrap; align-items: center; gap: .6rem 1.2rem; margin-bottom: .8rem;} .cs-move {display: flex; gap: .5rem; margin-left: auto;} .cs-move button {min-height: 36px; padding: .2rem .8rem; font: inherit; font-size: var(--small); font-weight: 600; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 10px; cursor: pointer; white-space: nowrap;} .cs-move button:disabled {opacity: .4; cursor: default;}
.cs-both {display: grid; grid-template-columns: minmax(0, 1fr) 16.5rem; gap: 1.1rem; align-items: start;} .cs-both.low {grid-template-columns: minmax(0, 1fr);} .cs-both > aside {position: sticky; top: 74px;} .cs-both.low > aside {position: static;}
.cs-table {width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums;} .cs-table :is(th, td) {height: 34px; padding: 0; border: 0; border-bottom: 1px solid var(--c-line); text-align: right; white-space: nowrap; color: var(--c-ink);} .cs-table tr > th:first-child {min-width: 9.5rem; padding-right: .5rem; font-weight: 400; line-height: 1.2; text-align: left; white-space: normal;} .cs-table th small {display: block; font-size: 11.5px; font-weight: 400; line-height: 1.25; color: var(--c-muted);} .cs-table thead th {height: 46px; padding: 0 6px 6px; font-size: 12px; font-weight: 600; line-height: 1.2; vertical-align: bottom; border-bottom-color: var(--c-edge); white-space: pre;} .cs-table thead th:is(:first-child, .line) {padding-left: 0; font-weight: 400; color: var(--c-muted);} .cs-table thead a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .cs-table .line {width: 72px; padding-right: 8px; text-align: left;} .cs-table .strong > * {font-weight: 600 !important;} .cs-table .part th {height: 38px; padding-bottom: 5px; font-size: 12.5px; font-weight: 600; vertical-align: bottom; color: var(--c-muted);}
.cs-table td button {display: block; box-sizing: border-box; width: 100%; min-height: 33px; padding: 5px 6px; font: inherit; font-size: inherit; line-height: 1.25; text-align: right; color: inherit; background: none; border: 0; cursor: pointer;} .cs-table td button:hover {background: var(--h-sel);} .cs-table td small {display: block; font-size: 11px; font-weight: 400; line-height: 1.2; color: var(--c-muted);} .cs-table .moved {background: var(--h-watch);} .cs-table .on {outline: 2px solid var(--h-on); outline-offset: -2px; border-radius: 3px;} .cs-table .calc button {font-style: italic;} .cs-table .word button {font-size: 12px; font-weight: 400; color: var(--c-muted);}
.cs-line {display: block;} .cs-line rect {fill: color-mix(in srgb, var(--h-on) 42%, var(--c-surface));} .cs-line .under {fill: var(--h-red);} .cs-line .on {fill: var(--h-on);}
.cs-proof {padding: 1rem 1.1rem; border-radius: 14px; background: var(--h-sel); font-variant-numeric: tabular-nums;} .cs-proof a {color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;} .cs-proof small {display: block; font-size: var(--small); line-height: 1.45; color: var(--c-muted);} .cs-value {display: flex; flex-wrap: wrap; align-items: baseline; gap: .1rem .6rem; margin: .1rem 0;} .cs-value b {font-size: 1.9rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.15;} .cs-value span {font-size: var(--small); color: var(--c-muted);} .cs-value span b {font-size: inherit; letter-spacing: 0; color: var(--c-ink);} .cs-ends {display: flex; justify-content: space-between; margin: .2rem 0 .7rem; font-size: var(--small); color: var(--c-muted);} .cs-proof .cs-line {margin-top: .8rem; width: 100%;} .cs-proof p {margin: 0; padding: .55rem 0; font-size: var(--small); line-height: 1.45; border-top: 1px solid color-mix(in srgb, var(--h-on) 24%, var(--c-surface));} .cs-proof p b {font-weight: 600;}
.cs-note {margin: .9rem 0 0; font-size: var(--small); line-height: 1.55; color: var(--c-muted);} .cs-note b {font-weight: 600; color: var(--c-ink);} .cs-two {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.2rem 2rem;} .cs-two h3 {margin: 0 0 .2rem; padding: 0; font-size: 1rem; font-weight: 600;} .cs-two p {margin: 0 0 .8rem; font-size: var(--text); line-height: 1.5; color: var(--c-muted);} .cs-two small {display: block; margin-top: .5rem; font-size: var(--small); color: var(--c-muted);} .cs-gaps {margin: .5rem 0 0; padding: 0; list-style: none; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 2rem;} .cs-gaps li {margin: 0; padding: .6rem 0; border-top: 1px solid var(--c-line); font-size: var(--text); line-height: 1.5; color: var(--c-muted);} .cs-gaps b {font-weight: 600; color: var(--c-ink);} .cs-take details > summary {font-size: var(--text) !important;} .cs-tag {display: inline-block; margin-left: .6rem; padding: .1rem .6rem; border-radius: 6px; background: var(--h-watch); font-size: var(--small); font-weight: 500; letter-spacing: 0; vertical-align: 2px;}
.cs-report {margin-top: 1.1rem;} .cs-report h3 {margin: 0 0 .2rem; padding: 0; font-size: 1rem; font-weight: 600;} .cs-report a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .cs-report p {margin: 0 0 .3rem; font-size: var(--small); line-height: 1.5; color: var(--c-muted);} .cs-changes {table-layout: fixed; max-width: 56rem;} .cs-changes :is(th, td) {height: 38px;} .cs-changes tr > th:first-child {width: 46%;} .cs-changes th small {display: inline;}
.cs-when {position: sticky; top: 56px; z-index: 3; display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; align-items: center; margin-top: .2rem; padding: 6px; border-radius: 12px; background: var(--h-sel); text-align: center;} .cs-when button {width: 44px; height: 44px; padding: 0; font: inherit; font-size: 1.05rem; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 10px;} .cs-when button:disabled {opacity: .4;} .cs-when b {display: block; font-size: 1.05rem; font-weight: 600; line-height: 1.3;} .cs-when small, .cs-row small {display: block; font-size: 12px; line-height: 1.25; color: var(--c-muted);} .cs-over, .cs-row {display: grid; grid-template-columns: minmax(0, 1fr) 70px 96px; gap: 10px;} .cs-over {padding: .8rem 0 .4rem; font-size: 12.5px; color: var(--c-muted); border-bottom: 1px solid var(--c-edge);} .cs-over :last-child {text-align: right;} .cs-part {margin: 0; padding: 1rem 0 .4rem; font-size: 13px; font-weight: 600; color: var(--c-muted);}
.cs-row {align-items: center; width: 100%; min-height: 50px; padding: 3px 0; font: inherit; font-size: 15px; line-height: 1.25; text-align: left; color: var(--c-ink); background: none; border: 0; border-top: 1px solid var(--c-line); font-variant-numeric: tabular-nums; cursor: pointer;} .cs-row.strong {font-weight: 600;} .cs-row > :last-child {padding: 4px 5px; text-align: right; border-radius: 5px;} .cs-row small {font-weight: 400;} .cs-row .moved {background: var(--h-watch);} .cs-row .calc {font-style: italic;} .cs-row .word {font-size: 13px; font-weight: 400; color: var(--c-muted);} .cs-row + .cs-proof {margin: .2rem 0 .7rem;}
@media (max-width: 800px) {.cs-two, .cs-gaps {grid-template-columns: minmax(0, 1fr);}} @media (max-width: 640px) {.cs-head {display: block;} .cs-head p {font-size: var(--text);} .cs-head .button {margin-top: .8rem;} .cs-tabs {gap: 1.25rem; margin-right: -1rem;} .cs-ways {gap: .5rem;} .cs-ways .hi-pills {max-width: 100%;} .cs-changes {font-size: 13px;} .cs-changes th small {display: block;}}`;
let isStyled = false;

/** What the tab shows, as a list of its blocks. */
export function statements(tools, company) {
    const { make, drawn, block, short, day, many, pills, go, lineOf, yearOf, firstOf, isApart, isCut, reportLink, signOf, shown, written, linesOf, state, tabs: names, excel, sheets, known, made, notesOf, dealsBefore, headsOf } = tools;
    if (!isStyled) document.head.append(make("style", { textContent: STYLE })); isStyled = true;
    const who = known(company), box = block(), body = make("div", {}), count = company.n.heads.length - company.n.last, isPart = (line) => ["part", "times", "days"].includes(line.u);
    if (!company.q) state.table = "n";
    const there = Object.entries(names).filter(([key]) => key === "changed" || (["key", "ratios"].includes(key) ? linesOf(company.n, key, company.q, company.changes).length : company.n.s[key]));
    if (!there.some(([key]) => key === state.tab)) state.tab = there[0][0];
    let end = null, chosen = null, isOpen = false, all = false, largest = false, wide = 0;

    const table = () => company[state.table], groups = () => linesOf(table(), state.tab, company.q, company.changes), newest = (at) => Boolean(table().last) && at === table().heads.length - 1, isTwelve = (at) => newest(at) && state.tab !== "balance";
    const moved = (line, at) => { const [now, first] = [line.v[at], firstOf(line, at)]; return !newest(at) && now !== null && first !== null && first !== undefined && (isPart(line) ? shown(line, now, company.small) !== shown(line, first, company.small) && Math.abs(now - first) >= .01 * Math.abs(first) : Math.abs(now - first) > .01 * Math.abs(first)); };
    const before = (at) => (newest(at) ? -1 : table().ends.findIndex((other, place) => { const days = (Date.parse(table().ends[at]) - Date.parse(other)) / 864e5; return !newest(place) && days > 340 && days < 390; }));
    const say = (line, value) => (value === null || value === undefined ? "–" : isPart(line) ? shown(line, value, company.small) + (line.u === "days" ? " days" : "") : short(value, line.u, company.money));
    const cut = (at) => { const sales = lineOf(table(), "sales"); return Boolean(sales) && isCut(sales, at); };

    /** The value against the year before as [words, look], or a word for why there is none. */
    function grew(line, at) {
        const now = line.v[at], then = before(at), ago = then < 0 ? null : line.v[then];
        if (now === null || ago === null) return ["", ""];
        if (line.f === "sales" && (state.table === "n" ? isApart(line, at, then, company.changes) : cut(at) && !cut(then))) return ["restated", ""];
        const first = firstOf(line, at);
        if (moved(line, at) && !moved(line, then) && first && Math.abs(now / first - 1) > .25) return ["regrouped", ""]; // the year before is counted in the old way
        if (now * ago <= 0 || now < 0 && ["netIncome", "eps", "operatingIncome"].includes(line.f)) return ["n/a", ""];
        const part = now / ago - 1;
        return part > 9.99 ? [`${Math.round(now / ago)} times`, "co-up"] : [`${part < 0 ? "−" : "+"}${Math.abs(part * 100).toFixed(Math.abs(part) < .1 ? 1 : 0)}%`, now < 0 ? "" : part < 0 ? "co-down" : "co-up"];
    }

    /** What a cell shows: [words, the small line below, looks]. */
    function cell(line, at) {
        const value = state.first ? firstOf(line, at) : line.v[at], isMoved = moved(line, at), looks = [line.c?.[at] === "1" || isTwelve(at) && !isPart(line) ? "calc" : ""];
        if (state.view === "part" && !isPart(line) && !["each", "count"].includes(line.u)) {
            const whole = state.tab === "balance" ? lineOf(table(), "assets") : lineOf(table(), "sales"), of = whole && (state.first ? firstOf(whole, at) : whole.v[at]);
            if (!state.first && state.tab !== "balance" && cut(at) && line.f !== "sales" && (state.tab === "cash" || /Net Income|Pretax|Tax|Minority|EBITDA|Depreciation/.test(line.l))) return ["mixed", "", ["word"]];
            return [value === null || !(of > 0) ? "–" : `${(value / of * 100).toFixed(1).replace("-", "−")}%`, "", []];
        }
        if (state.view === "growth" && !isPart(line)) { const [words, look] = grew(line, at); return [words || "–", "", [look, /^[a-z]/.test(words) ? "word" : ""]]; }
        if (value === null || value === undefined) { const why = (state.first ? line.whyFirst : line.why)?.[at]; return [why || "–", "", [why ? "word" : ""]]; }
        return [shown(line, value, company.small), isMoved ? `${state.first ? "now" : "was"} ${shown(line, state.first ? line.v[at] : firstOf(line, at), company.small)}` : "", [...looks, isMoved ? "moved" : ""]];
    }

    /** A line's whole past as small bars. Money that goes out points up too. */
    function past(line, width, high, on = -1) {
        const values = line.v.map((now, at) => (state.first ? firstOf(line, at) ?? null : now)), real = values.filter((value) => value !== null), sign = real.length && real.every((value) => value <= 0) ? -1 : 1, top = Math.max(0, ...real.map((value) => sign * value)), low = Math.min(0, ...real.map((value) => sign * value)), all_ = top - low || 1, slot = width / values.length;
        return drawn("svg", { class: "cs-line", viewBox: `0 0 ${width} ${high}`, width, height: high, preserveAspectRatio: "none", "aria-hidden": "true" }, ...values.flatMap((value, at) => (value === null ? [] : [drawn("rect", { class: at === on ? "on" : sign * value < 0 ? "under" : "", x: (slot * at).toFixed(1), width: Math.max(.8, slot - (slot > 5 ? 2 : .8)).toFixed(1), y: ((top - Math.max(sign * value, 0)) / all_ * high).toFixed(1), height: Math.max(1, Math.abs(value) / all_ * high).toFixed(1), rx: 1 })])));
    }

    /** Where the chosen figure comes from, and what became of it. */
    function proof() {
        const [group, place, at] = chosen, line = groups()[group]?.[1][place], t = table();
        if (!line) return make("div", { className: "cs-proof" });
        const value = line.v[at], first = firstOf(line, at), isMoved = moved(line, at), isOut = COSTS.test(line.l) && !isPart(line), tell = (one) => say(line, isOut && one < 0 ? -one : one), link = (report, words) => make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: words }), change = state.table === "n" ? company.changes.find(([name, there_]) => name === line.l && there_ === at) : null, [words] = grew(line, at);
        const isOurs = line.c?.[at] === "1" || isPart(line) || isTwelve(at), isEps = line.f === "eps", deals = change?.[4] ? dealsBefore(company, at, change[4]) : [], p = (head, ...rest) => make("p", {}, make("b", { textContent: head }), ...rest), nowWords = state.first && isMoved ? tell(first) : tell(value);
        return make("div", { className: "cs-proof", aria: { live: "polite" } }, make("small", { textContent: line.l }),
            make("div", { className: "cs-value" }, make("b", { textContent: value === null && !state.first ? "No Figure" : nowWords }), state.first && isMoved ? make("span", { textContent: `first reported, now ${tell(value)}` }) : isPart(line) || state.first || !words || words === "n/a" ? null : words === "regrouped" || words === "restated" ? make("span", { textContent: "The year before is counted in another way, so no growth is shown" }) : make("span", {}, make("b", { textContent: words }), " on the year before")),
            make("small", { textContent: `${isTwelve(at) ? "12 months to" : state.tab === "balance" ? "On" : state.table === "q" ? "Quarter to" : "Year to"} ${state.tab === "balance" ? day(t.ends[at]) : t.heads[at]}` }), past(line, 246, 70, at), make("div", { className: "cs-ends" }, make("span", { textContent: t.heads[0] }), make("span", { textContent: t.heads.at(-1) })),
            isMoved && !isPart(line) ? p("First reported: ", `${tell(first)}${t.filed[at] ? `, on ${day(t.filed[at])}` : ""}. `, t.reports[at] ? link(t.reports[at], "Report ↗") : "") : null,
            change?.[4] ? p("Changed: ", `by the report of ${day(change[4])}. `, link(change[5], "Report ↗")) : isMoved && !isPart(line) ? p("Changed: ", "in a later report. We didn’t keep which one.") : null,
            deals.length ? p("In between: ", "it closed a deal, as told on ", ...deals, ". That doesn’t prove it is the reason.") : null,
            !isMoved && value !== null && !isOurs && t.filed[at] ? p("Reported: ", `on ${day(t.filed[at])}${isEps ? ". We don’t keep later changes of EPS yet. " : ", and not changed by more than 1% since. "}`, t.reports[at] ? link(t.reports[at], "Report ↗") : "") : null,
            value === null ? make("p", { textContent: "Not stated, or not clear enough for us to show. A dash is never a zero." }) : p(isOurs ? "Worked out by us" : "Stated by the company", isPart(line) ? `: ${line.p ?? "from the lines of its statements"}.` : isTwelve(at) ? " from its newest quarters." : isOurs ? " from other lines of its reports." : " in its report."));
    }

    // ---- the table of a computer, and the list of a phone

    const heading = (at) => (isTwelve(at) ? `12 Mo. to\n${table().heads[at]}` : table().heads[at]), filled = (line, ats) => ats.some((at) => line.v[at] !== null), unit = () => (isPart(groups()[0]?.[1][0] ?? {}) || state.view !== "amount" ? "" : `${signOf(company.money).trim()} millions, except per share`);
    function start(ats) { // opens at the newest figure that a later report changed, if it is no older than six periods
        const t = table(), from = t.heads.length - 6, found = groups().flatMap(([, lines], group) => lines.flatMap((line, place) => (isPart(line) ? [] : line.v.flatMap((_, at) => (at >= from && moved(line, at) ? [[group, place, at]] : []))))).sort((one, other) => one[0] - other[0] || one[1] - other[1] || other[2] - one[2])[0];
        chosen = found ?? [0, Math.max(0, groups()[0]?.[1].findIndex((line) => filled(line, ats)) ?? 0), t.heads.length - 1];
    }

    function grid(columns) {
        const t = table(), total = t.heads.length, size = Math.min(columns, total); end = Math.max(size, Math.min(total, end ?? total));
        const ats = [...Array(size).keys()].map((at) => end - size + at); if (!chosen) start(ats);
        const draw = (line, group, place) => make("tr", { className: !isPart(line) && (line.s || STRONG.test(line.l)) ? "strong" : "" }, make("th", { scope: "row" }, line.l, line.p && !line.p.startsWith("“") ? make("small", { textContent: line.p }) : null), make("td", { className: "line" }, past(line, 62, 20)), ...ats.map((at) => {
            const [words, small, looks] = cell(line, at), isOn = chosen[0] === group && chosen[1] === place && chosen[2] === at;
            return make("td", { className: [...looks, isOn && "on"].filter(Boolean).join(" "), data: { at: `${group},${place},${at}` } }, make("button", { type: "button", aria: { pressed: String(isOn) }, onclick: () => { chosen = [group, place, at]; isOpen = true; body.querySelectorAll(".cs-table .on").forEach((one) => { one.classList.remove("on"); one.firstChild.setAttribute("aria-pressed", "false"); }); const own = body.querySelector(`[data-at="${group},${place},${at}"]`); own.classList.add("on"); own.firstChild.setAttribute("aria-pressed", "true"); aside.replaceChildren(proof()); } }, words, small ? make("small", { textContent: small }) : null));
        }));
        const some = groups(), aside = make("aside", {}, proof()), move = (words, by, isOff) => make("button", { type: "button", textContent: words, disabled: isOff, onclick: () => { end += by; show(); } });
        const sheet = make("table", { className: "cs-table" }, make("thead", {}, make("tr", {}, make("th", { textContent: unit().replace(", ", ",\n") }), make("th", { className: "line", textContent: state.table === "q" ? "All Quarters" : "All Years" }), ...ats.map((at) => make("th", { scope: "col" }, t.reports[at] ? make("a", { href: reportLink(t.reports[at]), target: "_blank", rel: "noopener", title: "Open the report", textContent: heading(at) }) : heading(at), state.first && t.filed[at] && !isTwelve(at) ? make("small", { textContent: `filed\n${day(t.filed[at])}` }) : null)))),
            make("tbody", {}, ...some.flatMap(([title, lines], group) => { const rows = lines.flatMap((line, place) => (filled(line, ats) ? [draw(line, group, place)] : [])); return rows.length ? [some.length > 1 ? make("tr", { className: "part" }, make("th", { scope: "rowgroup", colSpan: size + 2, textContent: title })) : null, ...rows].filter(Boolean) : []; })));
        ways.append(make("div", { className: "cs-move" }, move("← Earlier", -Math.max(1, Math.floor(size / 2)), end === size), move("Later →", Math.max(1, Math.floor(size / 2)), end === total)));
        return [make("div", { className: `cs-both${wide < 900 ? " low" : ""}` }, make("div", { style: "overflow-x: auto;" }, sheet), aside), note(ats)];
    }

    function list() {
        const t = table(), most = t.heads.length - (state.first && t.last && state.tab !== "balance" ? 1 : 0); end = Math.min(most, Math.max(1, end ?? most)); if (!chosen) start([...Array(t.heads.length).keys()].slice(-10));
        const at = end - 1, step = (words, sign, by, isOff) => make("button", { type: "button", textContent: sign, disabled: isOff, aria: { label: words }, onclick: () => { end += by; show(); body.querySelector(`[aria-label="${words}"]`)?.focus({ preventScroll: true }); } }), near = [...Array(t.heads.length).keys()].filter((one) => Math.abs(one - at) < 5), some = groups();
        const row = (line, group, place) => {
            const [words, small, looks] = cell(line, at), [growth, look] = state.view === "amount" && !isPart(line) && !state.first ? grew(line, at) : ["", ""], isOn = isOpen && chosen[0] === group && chosen[1] === place;
            const made_ = make("button", { type: "button", className: `cs-row${!isPart(line) && (line.s || STRONG.test(line.l)) ? " strong" : ""}`, aria: { expanded: String(isOn) }, onclick: () => { const isSame = isOpen && chosen[0] === group && chosen[1] === place; chosen = [group, place, at]; isOpen = !isSame; show(); } }, make("span", { textContent: line.l }), past(line, 70, 24, at), make("span", { className: looks.filter(Boolean).join(" ") }, words, small ? make("small", { textContent: small }) : /\d/.test(growth) ? make("small", { className: look, textContent: growth }) : null));
            if (isOn) chosen[2] = at;
            return [made_, isOn ? proof() : null];
        };
        return [make("div", { className: "cs-when" }, step("The period before", "←", -1, at < 1), make("span", {}, make("b", { textContent: `${isTwelve(at) ? "12 Months to " : ""}${t.heads[at]}` }), make("small", { textContent: newest(at) ? "Newest figures" : t.filed[at] ? `Filed ${day(t.filed[at])}` : "" })), step("The next period", "→", 1, at >= most - 1)),
            make("div", { className: "cs-over" }, make("span", { textContent: unit() ? `${signOf(company.money).trim()} millions` : "" }), make("span", { textContent: state.table === "q" ? "Quarters" : "Years" }), make("span", { textContent: state.view === "part" ? state.tab === "balance" ? "% of Assets" : "% of Sales" : state.view === "growth" ? "Growth" : state.first ? "First" : "Now" })),
            ...some.flatMap(([title, lines], group) => { const rows = lines.flatMap((line, place) => (filled(line, near) ? row(line, group, place) : [])); return rows.length ? [some.length > 1 ? make("h3", { className: "cs-part", textContent: title }) : null, ...rows] : []; }).filter(Boolean), note(near)];
    }

    function note(ats) {
        const gone = groups().flatMap(([, lines]) => lines.filter((line) => line.v.some((value) => value !== null) && !filled(line, ats)).map((line) => line.l)), isMixed = ats.some((at) => cut(at)) && (["key", "ratios"].includes(state.tab) || state.view === "part");
        return make("p", { className: "cs-note" }, `${wide < PHONE ? "Press a line" : "Press a figure"} for its history and its proof. `, make("i", { textContent: "Slanted" }), ": worked out by us. Parentheses: costs, money paid out and losses. Dash: not stated or not clear, never a zero. Yellow: changed by more than 1% later.", ...(isMixed ? [" “Mixed”: profit still counts businesses that sales no longer do."] : []), ...(state.tab === "key" ? [" “Loss”: this year or the year before."] : []), ...(state.view === "growth" ? [" “Restated” and “regrouped”: the year before is counted in another way."] : []), ...(gone.length ? [" ", make("b", { textContent: "No figure in these periods: " }), `${[...new Set(gone)].join(", ")}.`] : []));
    }

    // ---- what later reports changed

    const isCost = (name, at) => Object.values(company.n.s).flat().flatMap(([, lines]) => lines).some((line) => line.l === name && line.v[at] < 0 && company.changes.some(([other, place, , now]) => other === name && place === at && now > 0));
    function changeRow([name, at, first, now, when, report], isDated) {
        const less = isCost(name, at) ? -1 : 1, line = { u: name.includes("EPS") ? "each" : "" }, exact = (value) => written(line, less * value, company.small), gap = now - first;
        return make("tr", {}, make("th", { scope: "row" }, `${name} `, make("small", {}, yearOf(company, at), ...(isDated && when ? [", ", make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: `report of ${day(when)}` })] : []))), ...[exact(first), exact(now), first > 0 && now > 0 && now / first < 11 ? `${gap < 0 ? "−" : "+"}${Math.abs(gap / first * 100).toFixed(1)}%` : `${gap < 0 ? "−" : "+"}${short(Math.abs(gap), line.u, company.money)}`].map((words) => make("td", { textContent: words })));
    }
    const changeTable = (rows, isDated) => make("table", { className: "cs-table cs-changes" }, make("thead", {}, make("tr", {}, ...[`${signOf(company.money).trim()} millions`, "First", "Now", "Change"].map((textContent) => make("th", { scope: "col", textContent })))), make("tbody", {}, ...rows.map((row) => changeRow(row, isDated))));
    function changed() {
        const rows = company.changes, about = make("p", { className: "cs-note", style: "margin-top: 0;", textContent: rows.length ? "Yearly figures that a later report moved by more than 1%. Most follow the sale of a business or a new rule, so it’s no proof of a mistake. Where a figure is below zero, the change is in money." : "No yearly figure that we can compare moved by more than 1%." });
        if (!rows.length) return [about];
        const order = rows.length > 5 ? pills([[false, "By Report"], [true, "Largest First"]], largest, (key) => { largest = key; all = false; show(); }, "Order") : null, more = (isMore, reports) => (isMore ? make("button", { type: "button", className: "button cs-button", style: "margin-top: 1rem;", textContent: `Show All ${rows.length} Changes${reports > 1 ? ` in ${reports} Reports` : ""}`, onclick: () => { all = true; show(); } }) : null);
        if (largest) { const size = ([, , first, now]) => (first ? Math.abs(now / first - 1) : 0), sorted = rows.toSorted((one, other) => size(other) - size(one)); return [order, about, changeTable(all ? sorted : sorted.slice(0, 14), true), more(!all && rows.length > 14)].filter(Boolean); }
        const reports = new Map(); for (const row of rows) reports.set(row[5] ?? "", [...(reports.get(row[5] ?? "") ?? []), row]);
        const sorted = [...reports.values()].sort((one, other) => (other[0][4] ?? "").localeCompare(one[0][4] ?? "")), few = all ? sorted : sorted.slice(0, 3);
        return [order, about, ...few.map((its) => {
            const [, , , , when, report] = its[0], deals = when ? dealsBefore(company, Math.min(...its.map(([, at]) => at)), when) : [];
            return make("div", { className: "cs-report" }, make("h3", {}, when ? make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: `Report of ${day(when)} ↗` }) : "Worked Out From Several Reports"), make("p", {}, `${many(its.length, "figure")} changed.`, ...(deals.length ? [" It told of completed deals on ", ...deals, "."] : [])), changeTable(all ? its : its.slice(0, 7), false));
        }), more(!all && few.reduce((sum, its) => sum + Math.min(its.length, 7), 0) < rows.length, sorted.length)].filter(Boolean);
    }

    // ---- putting it together

    const ways = make("div", { className: "cs-ways" }), tabs = make("div", { className: "cs-tabs", aria: { role: "tablist", label: "Statement" } });
    function show() {
        if (!wide) return;
        const isPhone = wide < PHONE, isPlain = ["key", "ratios"].includes(state.tab), fresh = () => { chosen = null; isOpen = false; end = null; };
        if (isPlain) state.view = "amount";
        for (const one of tabs.children) one.setAttribute("aria-selected", String(one.dataset.key === state.tab));
        ways.hidden = state.tab === "changed";
        ways.replaceChildren(...(company.q ? [pills([["n", "Yearly"], ["q", "Quarterly"]], state.table, (key) => { state.table = key; fresh(); show(); }, "Period")] : []), pills([[false, isPhone ? "Now" : "As It Stands Now"], [true, "First Reported"]], state.first, (key) => { state.first = key; show(); }, "Which report"), ...(isPlain ? [] : [pills([["amount", "Amounts"], ["part", state.tab === "balance" ? "% of Assets" : "% of Sales"], ["growth", "Growth"]], state.view, (key) => { state.view = key; show(); }, "Shown as")]));
        body.replaceChildren(...(state.tab === "changed" ? changed() : !groups().length ? [make("p", { className: "cs-note", textContent: "Too little can be read for this table." })] : isPhone ? list() : []));
        if (state.tab === "changed" || isPhone || !groups().length) return;
        for (let columns = Math.max(3, Math.min(MOST, Math.floor((wide - NAMES - (wide < 900 ? 0 : 282)) / COLUMN))); columns > 2; columns -= 1) { // as many periods as fit, fewer where their figures are long
            ways.querySelector(".cs-move")?.remove(); body.replaceChildren(...grid(columns));
            const sheet = body.querySelector(".cs-table"); if (sheet.offsetWidth <= sheet.parentNode.clientWidth) break;
        }
    }
    tabs.append(...there.map(([key, name]) => make("button", { type: "button", data: { key }, aria: { role: "tab", selected: "false" }, textContent: innerWidth <= 640 ? BRIEF[key] ?? name : name, onclick: ({ currentTarget }) => { state.tab = key; state.view = "amount"; chosen = null; isOpen = false; if (key === "changed") all = false; show(); tabs.scrollTo({ left: currentTarget.offsetLeft - tabs.offsetLeft - 90, behavior: "smooth" }); } })));
    new ResizeObserver(([{ contentRect }]) => { if (contentRect.width && Math.abs(contentRect.width - wide) > 1) { wide = contentRect.width; show(); } }).observe(body);

    const changes = company.changes.length, kept = `${many(count, "year")}${company.q ? ` and ${many(company.q.heads.length, "quarter")}` : ""} from its own reports${company.money === "USD" ? "" : `, in ${company.words}`}. ${changes ? `${many(changes, "yearly figure")} changed after the first report.` : "No yearly figure moved by more than 1% later."}`;
    const take = Object.assign(block(make("h2", { className: "block-title" }, "Take the Data", make("span", { className: "cs-tag", textContent: "For Admins Only" })), make("div", { className: "cs-two", style: "margin-top: .8rem;" },
        make("div", {}, make("h3", { textContent: "Excel" }), make("p", { textContent: `One file with ${5 + Object.keys(company.n.s).length + (company.q ? 2 : 0)} sheets: key figures as formulas, the three statements, first reported, what changed${company.q ? ", quarters" : ""}, and all data in one table.` }), make("button", { type: "button", className: "button cs-button main", textContent: "Download to Excel", onclick: ({ currentTarget }) => excel(company, currentTarget) })),
        make("div", {}, make("h3", { textContent: "Google Sheets" }), make("p", { textContent: "Copies the table that is open with all its years, ready to paste. It doesn’t refresh by itself." }), make("button", { type: "button", className: "button cs-button", textContent: "Copy This Table", onclick: () => sheets(company) })),
        make("div", {}, make("h3", { textContent: "Programs and AI Tools" }), make("p", { textContent: `Questions such as: what was known about ${who} on June 30, 2023? Each answer names its report.` }), make("button", { type: "button", className: "button cs-button", textContent: "Connect a Program", onclick: () => go(`?company=${company.tickers[0] ?? company.id}&view=connect`) }))),
        make("details", { style: "margin-top: 1rem;" }, make("summary", {}, "What Is in the Excel File", tools.icon("expand_more")), make("dl", { className: "hi-holds" }, ...HOLDS.filter(([name]) => company.q || !name.startsWith("Quarters")).flatMap(([name, what]) => [make("dt", { textContent: name }), make("dd", { textContent: what })])))), { className: "st-key-block_history cs-take" });
    const gaps = block(make("h2", { className: "block-title", textContent: "What We Don’t Have" }), make("ul", { className: "cs-gaps" }, ...[["Before 2007.", "The SEC has no figures as data from then. Foreign companies often start in 2015 to 2017."], ["Share prices, P/E and analysts’ estimates.", "Our stock page has them for today."], ["The company’s own measures,", "such as hotel nights or adjusted profit."], ["Every line of the report.", "We bring each company to the same lines, so that two can be compared. The rest stands in the report."], ["Gaps of our own.", "Later changes of EPS, EPS of some fourth quarters, and total debt of some newest quarters."], ["Figures within seconds.", "A new report arrives with the next daily update."]].map(([head, words]) => make("li", {}, make("b", { textContent: head }), ` ${words}`))),
        make("p", { className: "cs-note", textContent: `Source: the company’s own reports to the SEC, read ${day(made)}. ${notesOf(company).join(" ")} The past doesn’t say what a stock will do.`.replaceAll("  ", " ") }));
    box.append(make("div", { className: "cs-head" }, make("div", {}, make("h2", { textContent: `${who}, Line by Line` }), make("p", { textContent: kept })), make("button", { type: "button", className: "button cs-button main", textContent: "Take the Data ↓", onclick: () => take.scrollIntoView({ behavior: "smooth", block: "center" }) })), tabs, ways, body);
    return [box, gaps, take];
}
