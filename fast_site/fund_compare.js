// The part of fund_report_page.js that holds up to three funds side by side, at /admin/fund-reports?compare=FCNTX,VOO. It goes into that page's code, so no backtick and no dollar sign with a brace.
// Three, as more lines than that can't be told apart by everybody.

export const COMPARE = String.raw`
const MOST_FUNDS = 3, LINES = ["var(--one)", "var(--two)", "var(--three)"], callOf = (fund) => fund.ticker || fund.name;
let picked = [];
const compareAddress = (names) => "?compare=" + names.map(encodeURIComponent).join(",");
function sharedYears(funds) { // the years that every fund has, back from the newest without a hole
    const kept = funds.map((fund) => new Map(fund.years.filter((one) => one[1] !== null).map((one) => [one[0], one[1]]))), last = Math.min(...kept.map((one) => Math.max(...one.keys(), 0))), out = [];
    for (let year = last; kept.every((one) => one.has(year)); year -= 1) out.unshift(year);
    return { years: out, of: kept.map((one) => out.map((year) => one.get(year))) };
}
const newest = (fund) => Math.max(0, ...fund.years.filter((one) => one[1] !== null).map((one) => one[0])), sameEnd = (funds) => new Set(funds.map(newest)).size === 1; // a prospectus of autumn ends a year before one of spring
const tenTo = (fund) => (newest(fund) ? newest(fund) - 9 + " to " + newest(fund) : "");
const swing = (values) => { const middle = values.reduce((all, one) => all + one, 0) / values.length; return Math.sqrt(values.reduce((all, one) => all + (one - middle) ** 2, 0) / (values.length - 1)); };
const averageYear = (values) => values.reduce((all, one) => all * (1 + one), 1) ** (1 / values.length) - 1;
const inCommon = (a, b) => { const other = new Map(); for (let at = 0; at < b.length; at += 2) other.set(b[at], b[at + 1]); const out = []; for (let at = 0; at < a.length; at += 2) if (other.has(a[at])) out.push([a[at], Math.min(a[at + 1], other.get(a[at]))]); return out.sort((one, two) => two[1] - one[1]); };
function growthOfAll(funds, common) {
    const { years, of } = common, small = narrow.matches, wide = small ? 326 : 640, high = small ? 230 : funds.length > 2 ? 400 : 310, right = 70, run = years.length, lines = of.map((values) => values.reduce((all, one) => [...all, all.at(-1) * (1 + one)], [10000]));
    const most = Math.max(...lines.flat()), x = (at) => at / run * (wide - right), y = (value) => 12 + (1 - value / most) * (high - 42);
    const chart = svg("svg", { viewBox: "0 0 " + wide + " " + high, role: "img", "aria-label": "$10,000 at the end of " + (years[0] - 1) + " became by the end of " + years.at(-1) + ": " + funds.map((fund, at) => callOf(fund) + " " + dollars(lines[at].at(-1))).join(", ") });
    scale(chart, most, wide - right, y);
    lines.forEach((line, at) => chart.append(svg("polyline", { points: line.map((value, step) => x(step).toFixed(1) + "," + y(value).toFixed(1)).join(" "), fill: "none", stroke: LINES[at], "stroke-width": 2.5, "stroke-linejoin": "round" }), svg("circle", { cx: x(run), cy: y(line.at(-1)), r: 4, fill: LINES[at] })));
    const ends = lines.map((line, at) => ({ at, top: y(line.at(-1)) })).sort((a, b) => a.top - b.top); // the figures at the ends, never on top of each other
    ends.forEach((one, place) => { if (place) one.top = Math.max(one.top, ends[place - 1].top + 17); });
    const over = Math.max(0, ends.at(-1).top - (high - 34)); ends.forEach((one) => chart.append(svg("text", { x: x(run) + 9, y: (one.top - over + 4).toFixed(1), class: "v" }, dollars(lines[one.at].at(-1)))));
    chart.append(svg("text", { x: 0, y: high - 2, class: "y" }, "End of " + (years[0] - 1)), svg("text", { x: x(run), y: high - 2, "text-anchor": "end", class: "y" }, "End of " + years.at(-1)));
    const told = el("p", { className: "note", role: "status" }, "Press on the chart for a year."), mark = svg("line", { y1: 0, y2: high - 26, stroke: "var(--edge)", visibility: "hidden" }), over2 = svg("rect", { x: 0, y: 0, width: wide - right + 10, height: high - 24, fill: "transparent" });
    const tell = (event) => { const box = chart.getBoundingClientRect(), step = Math.max(1, Math.min(run, Math.round((event.clientX - box.left) / box.width * wide / (wide - right) * run))); mark.setAttribute("x1", x(step)); mark.setAttribute("x2", x(step)); mark.setAttribute("visibility", "visible"); told.textContent = years[step - 1] + ": " + funds.map((fund, at) => callOf(fund) + " " + percent(of[at][step - 1]) + ", " + dollars(lines[at][step])).join("; "); };
    over2.addEventListener("pointermove", tell); over2.addEventListener("pointerdown", tell);
    chart.append(mark, over2);
    return el("div", {}, chart, told);
}
function sideTable(funds, owned, common, allOdds) {
    const { years, of } = common, long = years.length, name = (text, more) => el("span", {}, text, more ? el("small", {}, more) : null);
    // [what, [figure or null of each fund], how it is written, what stands below it, which is best: 1 the highest, -1 the lowest, 0 none]
    const rows = [
/*G*/        ["Our Grade"],
        ["Grade, and How Many Such Funds Kept Up", funds.map((fund) => fund.grade || null), letter, (at, value) => allOdds[funds[at].plain ? "index" : funds[at].kind][value][0] + " of 100" + (funds[at].plain ? " index funds" : ""), 0],
/*g*/        /*V["Who Runs It"],V*/
        ["Change of Manager", funds.map((fund) => fund.managers ? (fund.leaves ? "Yes" : "None named") : fund.plain ? "Not needed: an index decides" : null), (value) => value, null, 0],
        ["What It Costs"],
        ["Yearly Fee", funds.map(costOf), (value) => percent(value, 2), (at, value) => "$" + Math.round(value * 10000) + " on $10,000", -1],
        ["What It Returned"],
        long > 1 ? ["Average Year, " + years[0] + " to " + years.at(-1), of.map(averageYear), (value) => percent(value), null, 1] : null,
        ["Left After Taxes, Ten Years", funds.map((fund) => (fund.taxes?.[0] === 10 ? fund.taxes[2] : null)), (value) => percent(value), (at) => tenTo(funds[at]), sameEnd(funds) ? 1 : 0],
        ["Against Its Own Index, 5 Years", funds.map((fund) => { const five = spans(fund.years).out.find((one) => one[0] === 5); return five ? five[1] - five[2] : null; }), (value) => signed(value * 100) + " pts", (at) => funds[at].index + (sameEnd(funds) ? "" : ", to " + newest(funds[at])), 1],
        ["How It Fell"],
        long > 1 ? ["Worst Year Since " + years[0], of.map((values) => Math.min(...values)), (value) => percent(value), (at, value) => "in " + years[of[at].indexOf(value)], 1] : null,
        ["Worst Quarter of Ten Years", funds.map((fund) => fund.low ?? null), (value) => percent(value), null, 1],
        long > 4 ? ["Yearly Ups and Downs", of.map(swing), (value) => "±" + (value * 100).toFixed(0) + " pts", null, -1] : null,
        ["What It Owns"],
        ["Companies", owned.map((one) => one?.fund?.count ?? null), many, null, 0],
        ["Largest Ten Holdings", owned.map((one) => one?.fund?.held?.length ? one.fund.held.slice(0, 20).reduce((all, it, at) => all + (at % 2 ? it : 0), 0) : null), (value) => percent(value, 0), null, 0],
        ["Fund Size", owned.map((one) => one?.fund?.size || null), money, null, 0],
        ["Largest Sector", owned.map((one) => Object.entries(one?.fund?.sectors ?? {}).sort((a, b) => b[1] - a[1])[0] ?? null), (value) => percent(value[1], 0), (at, value) => value[0], 0],
        ["Overlap With the S&P 500", owned.map((one) => one?.fund?.held?.length ? !one.market ? null : one.fund.name === one.market.name ? 1 : inCommon(one.fund.held, one.market.held).reduce((all, it) => all + it[1], 0) : null), (value) => percent(value, 0), null, 0],
        ["Holdings Replaced a Year", funds.map((fund) => fund.signs[3][1] === null ? null : -fund.signs[3][1]), (value) => percent(value, 0), null, 0],
    ].filter(Boolean);
    const line = ([what, values, write, below, best]) => {
        if (!values) return el("tr", { className: "part" }, el("th", { colSpan: funds.length + 1, scope: "rowgroup" }, what, el("span", { className: "again" }, funds.map((fund, at) => el("span", {}, el("i", { className: "dot", css: { background: LINES[at] } }), callOf(fund))))));
        const known = values.filter((one) => one !== null), top = best && known.length > 1 ? (best > 0 ? Math.max(...known) : Math.min(...known)) : null;
        return el("tr", {}, el("th", { scope: "row" }, what), values.map((value, at) => el("td", { css: { "--dot": LINES[at] }, className: top !== null && value !== null && write(value) === write(top) && known.some((one) => write(one) !== write(top)) ? "best" : "" }, value === null ? el("small", {}, "Not known") : name(write(value), below?.(at, value)))));
    };
    return el("table", { className: "side", css: { "--n": funds.length } }, el("thead", {}, el("tr", {}, el("th", {}, el("span", { className: "gone" }, "Figure")), funds.map((fund, at) => el("th", { scope: "col" }, el("i", { className: "dot", css: { background: LINES[at] } }), callOf(fund))))), el("tbody", {}, rows.map(line)));
}
function sameBlock(funds, owned) {
    const pairs = [];
    for (let a = 0; a < funds.length; a += 1) for (let b = a + 1; b < funds.length; b += 1) if (owned[a]?.fund?.held?.length && owned[b]?.fund?.held?.length) { const both = inCommon(owned[a].fund.held, owned[b].fund.held); pairs.push({ a, b, both, sum: both.reduce((all, one) => all + one[1], 0) }); }
    if (!pairs.length) return block("w5", "What They Own in Common", say("We don’t have the lists of holdings of two of these funds yet."));
    const top = pairs.reduce((all, one) => one.sum > all.sum ? one : all), names = { ...owned[top.a].names, ...owned[top.b].names };
    return block("w5 sameas", Math.round(top.sum * 100) + "% Overlap Between " + callOf(funds[top.a]) + " and " + callOf(funds[top.b]), say(top.sum >= 0.5 ? "Owning both adds less variety than it seems: most of the money sits in the same companies." : top.sum >= 0.2 ? "Moving from one to the other would change only part of what you own." : "They own mostly different companies, so they can move apart."),
        pairs.length > 1 ? el("ul", { className: "pairs" }, pairs.map((one) => el("li", {}, el("span", {}, callOf(funds[one.a]) + " and " + callOf(funds[one.b])), el("span", { className: "rank" }, el("i", { className: "hi", css: { width: one.sum * 100 + "%" } })), el("b", { className: "n" }, percent(one.sum))))) : null,
        el("h3", { className: "gap" }, "Largest Holdings That " + callOf(funds[top.a]) + " and " + callOf(funds[top.b]) + " Share"), el("ul", { className: "own" }, top.both.slice(0, 5).map(([who, part]) => companyRow(names[who], part, top.both[0][1]))), note("The share of each company that both hold, from their lists at the SEC of " + dayOf(owned[top.a].fund.day) + (owned[top.a].fund.day === owned[top.b].fund.day ? "" : " and " + dayOf(owned[top.b].fund.day)) + "."));
}
function chooser(names) {
    const go = (list) => { history.pushState(null, "", list.length ? compareAddress(list) : location.pathname); route(); };
    const field = el("input", { type: "search", placeholder: names.length ? "Add a fund by name or ticker" : "Name or ticker, such as FCNTX", autocomplete: "off", ariaLabel: "Add a fund" }), hits = el("ul", { className: "drop", hidden: true });
    field.addEventListener("input", () => {
        const words = field.value.toLowerCase().split(/\s+/).filter(Boolean), symbol = field.value.trim().toUpperCase();
        const fits = !words.length ? [] : all.funds.filter((one) => words.every((word) => one[1].toLowerCase().includes(word)) || one[2].startsWith(symbol) || one[5].includes(symbol)).sort((a, b) => (b[2] === symbol) - (a[2] === symbol) || b[2].startsWith(symbol) - a[2].startsWith(symbol)).slice(0, 6);
        hits.hidden = !fits.length;
        hits.replaceChildren(...fits.map((one) => el("li", {}, el("button", { type: "button", onclick: () => go([...names, one[2] || one[0]]) }, el("b", {}, one[1]), el("small", {}, one[2] || one[8])))));
    });
    return { field: names.length < MOST_FUNDS ? el("div", { className: "find" }, field, hits) : null, drop: (at) => go(names.filter((one, other) => other !== at)) };
}
function sideBySide(found) {
    const funds = found.map((one) => one.fund), owned = found.map((one) => one.owns), names = funds.map((fund) => fund.ticker || fund.who), { field, drop } = chooser(names), common = sharedYears(funds), long = common.years.length;
    kinds = found[0]?.kinds ?? kinds;
    document.title = "Compare Funds: BullArrow"; $("all").hidden = false;
    const chips = el("div", { className: "chips" }, funds.map((fund, at) => el("span", { className: "chip" }, el("i", { className: "dot", css: { background: LINES[at] } }), el("a", { href: "?fund=" + encodeURIComponent(names[at]), onclick: (event) => { event.preventDefault(); open(names[at]); } }, el("b", {}, callOf(fund)), fund.ticker ? el("small", {}, fund.name) : null), el("button", { type: "button", ariaLabel: "Take out " + fund.name, onclick: () => drop(at) }, "×"))), field);
    if (funds.length < 2) return show(el("p", { className: "kick" }, "Compare up to three funds"), el("h1", {}, funds.length ? "Add a Fund to Hold Against " + callOf(funds[0]) : "Which Funds Do You Want to Compare?"), chips);
    const grown = common.of.map((values) => values.reduce((all, one) => all * (1 + one), 1)), fees = funds.map(costOf), most = grown.indexOf(Math.max(...grown)), least = fees.indexOf(Math.min(...fees)), time = " Over " + word(long) + (long === 1 ? " Year" : " Years");
    const [grewMost, costsLeast] = funds.length === 2 ? [" Grew More", " Costs Less"] : [" Grew Most", " Costs Least"];
    const title = !long ? callOf(funds[least]) + costsLeast : most === least ? callOf(funds[most]) + grewMost + " and" + costsLeast + time : callOf(funds[most]) + grewMost + time + ", " + callOf(funds[least]) + costsLeast;
    const other = most === least ? grown.indexOf(Math.min(...grown)) : least, points = (value) => Math.abs(value * 100).toFixed(1) + " points", shown = (value) => Math.round(value * 1000) / 1000, yearly = long ? shown(averageYear(common.of[most])) - shown(averageYear(common.of[other])) : 0, dearer = Math.round((fees[most] - fees[other]) * 10000), deeper = long ? shown(Math.min(...common.of[other])) - shown(Math.min(...common.of[most])) : 0;
    const trade = !long || other === most ? "" : callOf(funds[most]) + " earned " + points(yearly) + " more a year than " + callOf(funds[other]) + ". It costs " + (dearer ? "$" + Math.abs(dearer) + (dearer > 0 ? " more" : " less") + " a year on every $10,000" : "the same") + ", and its worst year was " + (Math.abs(deeper) < 0.0005 ? "as deep." : points(deeper) + (deeper > 0 ? " deeper." : " milder."));
    const left = [most, other].map((at) => (long === 10 && sameEnd([funds[most], funds[other]]) && common.years.at(-1) === newest(funds[most]) && funds[at].taxes?.[0] === 10 ? shown(funds[at].taxes[2]) : null)), after = left.includes(null) || other === most ? "" : " After the highest federal taxes, " + (left[0] > left[1] ? "it was ahead by " + points(left[0] - left[1]) + "." : left[0] < left[1] ? callOf(funds[other]) + " was ahead by " + points(left[1] - left[0]) + "." : "both returned the same.");
    show(el("p", { className: "kick" }, word(funds.length) + " funds side by side"), el("h1", {}, title), trade ? el("p", { className: "say lead" }, trade + after) : null, chips, el("div", { className: "grid" },
        long ? block("w7", "What $10,000 Became", say("Over the " + word(long).toLowerCase() + (long === 1 ? " year" : " years") + " that all of them have, after fees."), growthOfAll(funds, common)) : block("w7", "No Year in Common", say("These funds have no full calendar year that all of them can show.")), sameBlock(funds, owned),
        block("w12", "Figure by Figure", sideTable(funds, owned, common/*G*/, found[0].odds/*g*/), note("Bold is the lowest cost, the highest return or the mildest fall of its row. Past returns don’t tell which will do better from here, and this is information, not advice. The fee is that of the class most people can buy. After taxes: what the highest federal rate left of the average year, before selling; it doesn’t count inside a retirement account. Returns are for whole calendar years, from the prospectuses at the SEC."))));
}
`;
