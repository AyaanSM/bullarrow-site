// The tab One Company of Company Financials: every year of a company with what happened in it, the facts of the year that is chosen, and a card for
// each other Insights page that knows something about it. history.js shows it and lends it the small helpers.
//
// notes: what company_notes.py found, {head, pay, fear, tiles}. The tab stands without them too.
// Names and figures come from reports to the SEC. They are set as text and never as HTML.

const YEARS = 10, YEARS_SMALL = 8;
const FIGURES = [["story", "Sales and Profit"], ["eps", "EPS"], ["operatingCash", "Operating Cash"], ["debt", "Debt"], ["shares", "Shares"]];
const LONG = { eps: "Earnings per Share", operatingCash: "Operating Cash Flow", debt: "Total Debt", shares: "Average Number of Shares" }, LISTED = { operatingCash: "Operating Cash Flow", debt: "Total Debt", sales: "Revenue", netIncome: "Net Income" };
const PAGES = ["Companies Being Bought", "Company Fears", "Share Dilution Risk", "Industry Sales", "What Bosses Are Paid For", "Fund Reports"];

const STYLE = `
.co-main {display: grid; grid-template-columns: minmax(0, 1fr) 20rem; gap: 1.4rem 2rem; align-items: start;} .co-main > * {min-width: 0;} .co-main h2 {margin: 0 0 .4rem; padding: 0; font-size: clamp(1.5rem, 2.6vw, 2.05rem); font-weight: 700; line-height: 1.14; letter-spacing: -.028em; text-wrap: balance; overflow-wrap: anywhere;} .co-main .hi-pills {margin: .9rem -2px .3rem;} .co-sub {margin: 0; font-size: 1rem; line-height: 1.5; color: var(--c-muted); max-width: 46em;} .co-sub b {font-weight: 600; color: var(--c-ink);}
.co-was {margin: 0 0 .3rem; font-size: var(--small); color: var(--c-muted);}
.co-up {color: var(--c-up); font-style: normal; font-weight: 600;} .co-down {color: var(--c-map-down); font-style: normal; font-weight: 600;}
.co-chart {display: block; width: 100%; touch-action: pan-y;} .co-chart text {font-size: 12.5px; fill: var(--c-muted); font-variant-numeric: tabular-nums;} .co-chart .n {font-size: 13px; font-weight: 600; fill: var(--c-ink); paint-order: stroke; stroke: var(--c-surface); stroke-width: 3px; stroke-linejoin: round;} .co-chart.tight .v {font-size: 11.5px;} .co-chart .base {stroke: var(--c-edge);} .co-chart .first {fill: none; stroke: var(--c-muted); stroke-dasharray: 3 3;} .co-chart .less {stroke: var(--c-ink); stroke-width: 2;} .co-chart .lit {fill: var(--h-sel);} .co-chart .hit {cursor: pointer;} .co-chart .dot {fill: var(--c-ink); stroke: var(--c-surface); stroke-width: 1.5; pointer-events: none;} .co-chart .dotted {fill: var(--c-surface); font-size: 12px; font-weight: 600; pointer-events: none;}
.co-key {display: flex; flex-wrap: wrap; gap: .25rem 1.1rem; margin: .6rem 0 0; font-size: var(--small); line-height: 1.5; color: var(--c-muted);} .co-key i {display: inline-block; width: 12px; height: 12px; margin-right: .4rem; border-radius: 3px; vertical-align: -1px; background: var(--h-none);} .co-key .first {background: none; border: 1px dashed var(--c-muted); box-sizing: border-box;}
.co-now {padding: 1.1rem; border-radius: 14px; background: var(--h-sel); font-variant-numeric: tabular-nums;} .co-now a {color: inherit; text-decoration: underline; text-underline-offset: 3px;} .co-now small {display: block; font-size: var(--small); line-height: 1.45; color: var(--c-muted);} .co-year {display: flex; align-items: center; justify-content: space-between; gap: .5rem;} .co-year h3 {margin: 0; padding: 0; font-size: 1.5rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.2;} .co-year > span {display: flex; gap: .4rem;} .co-year button {width: 44px; height: 44px; padding: 0; font: inherit; font-weight: 600; color: var(--c-ink); background: var(--c-surface); border: 1px solid var(--c-edge); border-radius: 10px; cursor: pointer;} .co-year button:disabled {opacity: .4; cursor: default;}
.co-fact {display: grid; grid-template-columns: 1fr auto; gap: .1rem .7rem; align-items: baseline; margin-top: .55rem; padding-top: .55rem; border-top: 1px solid color-mix(in srgb, var(--h-on) 24%, var(--c-surface)); font-size: var(--text);} .co-fact em {font-style: normal;} .co-fact b {font-size: 1.1rem; font-weight: 700; letter-spacing: -.01em; text-align: right;} .co-fact > small, .co-fact > a {grid-column: 1 / -1;}
.co-happened {margin-top: 1rem;} .co-happened h3 {margin: 0 0 .3rem; padding: 0; font-size: 1rem; font-weight: 600;} .co-happened ol {margin: 0; padding: 0; list-style: none;} .co-happened li {display: grid; grid-template-columns: 22px minmax(0, 1fr); gap: .6rem; margin: 0; padding: .55rem 0; border-top: 1px solid var(--c-line); line-height: 1.4; font-size: var(--text);} .co-happened i {display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--c-ink); color: var(--c-surface); font-size: 12px; font-style: normal; font-weight: 600;} .co-happened button {display: block; width: 100%; padding: 0; font: inherit; font-weight: 600; text-align: left; line-height: 1.4; color: var(--c-ink); background: none; border: 0; cursor: pointer;} .co-happened .on button, .co-happened button:hover {text-decoration: underline; text-underline-offset: 3px;} .co-happened small {display: block; font-size: var(--small); color: var(--c-muted);} .co-happened a {color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}
.co-title {margin: .6rem 0 0 !important; padding: 0; font-size: 1.4rem; font-weight: 700; letter-spacing: -.02em; line-height: 1.25;} .co-tiles {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem;} .co-tile {display: flex; flex-direction: column; min-width: 0;} .co-tile h3 {margin: 0; padding: 0; font-size: 1.05rem; font-weight: 600; line-height: 1.3; letter-spacing: -.01em;} .co-tile h3 button {display: none;} .co-big {display: flex; flex-wrap: wrap; align-items: baseline; gap: .1rem .6rem; margin: .5rem 0 .3rem; font-size: 2.2rem; font-weight: 700; letter-spacing: -.04em; line-height: 1.15;} .co-big small {font-size: var(--text); font-weight: 400; letter-spacing: 0; line-height: 1.4; color: var(--c-muted);} .co-tile p {margin: 0; font-size: var(--text); line-height: 1.5; color: var(--c-muted);}
.co-picture {margin-top: auto; padding-top: .8rem;} .co-bar {display: grid; grid-template-columns: 7.8rem minmax(0, 1fr) 3.4rem; gap: .6rem; align-items: center; min-height: 28px; font-size: var(--small); line-height: 1.25; font-variant-numeric: tabular-nums;} .co-bar i {display: block; height: 14px; border-radius: 0 4px 4px 0; background: var(--h-none);} .co-bar .own {background: var(--h-blue);} .co-bar .bad {background: var(--h-red);} .co-bar .good {background: var(--h-green);} .co-bar b {text-align: right; font-weight: 600;} .co-list {margin: 0; padding: 0; list-style: none;} .co-list li {margin: 0; padding: .5rem 0; border-top: 1px solid var(--c-line); font-size: var(--text); line-height: 1.4;}
.co-go {align-self: flex-start; display: inline-flex; align-items: center; min-height: 44px; margin: .4rem 0 -.6rem; font-size: var(--text); font-weight: 600; color: var(--c-ink); text-decoration: underline; text-underline-offset: 3px;} .co-none {margin: 0; padding: .9rem 1.1rem; border-radius: 14px; background: var(--c-panel); font-size: var(--text); line-height: 1.55; color: var(--c-muted);} .co-none b {color: var(--c-ink); font-weight: 600;} .co-none a {color: var(--c-ink); text-decoration: underline; text-underline-offset: 3px;} .co-price {display: inline-block; padding: 0 .5rem; border-radius: 6px; background: var(--h-watch); font-size: var(--small); color: var(--c-ink); white-space: nowrap;} .co-end {margin: 0; font-size: var(--small); line-height: 1.55; color: var(--c-muted);}
@media (max-width: 1050px) {.co-main {grid-template-columns: minmax(0, 1fr);} .co-tiles {grid-template-columns: repeat(2, minmax(0, 1fr));}}
@media (max-width: 640px) {.co-main h2 {font-size: 1.45rem;} .co-sub {font-size: var(--text);} .co-main .hi-pills {margin-right: -1rem;} #history .hi-pill {min-height: 44px;} .co-happened button {min-height: 30px;} .co-happened a {display: inline-block; padding: .35rem 0;} .co-tiles {grid-template-columns: minmax(0, 1fr); gap: .7rem;} .co-tile.shut :is(p, .co-picture, .co-go) {display: none;} .co-tile h3 {position: relative; padding-right: 2.4rem;} .co-tile h3 button {display: grid; place-items: center; position: absolute; right: -.6rem; top: -.7rem; width: 44px; height: 44px; padding: 0; font: inherit; font-size: 1.4rem; color: var(--c-muted); background: none; border: 0; cursor: pointer;} .co-big {font-size: 1.9rem;} .co-tile.shut .co-big {margin-bottom: 0;} .co-title {font-size: 1.2rem;}}`;
let isStyled = false;

/** What the tab shows, as a list of its blocks. */
export function one(tools, company, notes) {
    const { make, drawn, block, short, day, many, pills, go, lineOf, yearOf, firstOf, isApart, isCut, sameFrom, events, headline, swing, newestQuarter, reportLink, base, state, known, made, notesOf, signOf } = tools;
    if (!isStyled) document.head.append(make("style", { textContent: STYLE })); isStyled = true;
    const { n, q } = company, count = n.heads.length - n.last, isNow = (at) => at === count, who = known(company), write = (value, unit = "") => short(value, unit, company.money);
    const has = (key) => lineOf(n, key)?.v.some((value) => value !== null), figures = FIGURES.filter(([key]) => (key === "story" ? has("sales") || has("netIncome") : has(key)));
    if (!figures.length || count < 2) return [block(make("h2", { className: "block-title", textContent: company.name }), make("p", { className: "co-sub", textContent: "Too few years can be read to draw them. Statements has what there is." }))];
    if (!figures.some(([key]) => key === state.figure)) state.figure = figures[0][0];
    const pay = notes?.pay ?? {}, fear = notes?.fear ?? {}, happened = events(company, company.named).map((one) => ({ ...one, at: one.at ?? (n.last ? count : null) })), sales = lineOf(n, "sales"), sold = sales?.v.slice(0, count) ?? [], same = sales ? sameFrom(sold, sold.map((_, at) => firstOf(sales, at))) : 0;
    const sharesAt = (at) => (isNow(at) ? lineOf(q, "shares")?.v.at(-1) : lineOf(n, "shares")?.v[at]) ?? null, valueAt = (key, at) => (key === "shares" ? sharesAt(at) : lineOf(n, key)?.v[at] ?? null);
    const firstAt = (key, at) => { const line = lineOf(n, key); if (!line || isNow(at)) return null; const first = firstOf(line, at), now = line.v[at]; return first !== null && first !== undefined && now !== null && Math.abs(first - now) > .01 * Math.abs(first) ? first : null; };
    const grew = (key, at) => { if (isNow(at) || !at || ["sales", "netIncome"].includes(key) && sales && isApart(sales, at, at - 1, company.changes)) return null; const [then, now] = [valueAt(key, at - 1), valueAt(key, at)]; return then > 0 && now > 0 && now / then < 11 ? now / then - 1 : null; };
    const grown = (part) => `${part < 0 ? "−" : "+"}${Math.abs(part * 100).toFixed(Math.abs(part) < .1 ? 1 : 0)}%`;
    const isMixed = (key, at) => !isNow(at) && key === "netIncome" && sales && isCut(sales, at); // the profit still has businesses that the sales no longer have
    let chosen = null, isAll = false;

    // ---- the words above the chart

    const old = company.was?.slice(-2).join(" and "), was = [old && `${/^\d{6}/.test(old) ? "Now" : "Formerly"} ${old}`, company.money === "USD" ? "" : `In ${company.words}`, company.ended ? "No longer reports to the SEC" : ""].filter(Boolean).join(" · ");
    const title = make("h2", { textContent: notes?.head ?? headline(company) }), sub = make("p", { className: "co-sub" }), quarter = newestQuarter(company), lastFull = swing(company, count - 1);
    if (quarter && q.ends.at(-1) > n.ends[count - 1]) sub.append(make("b", { textContent: `${quarter.name}, against a year before: ` }), ...[["sales", quarter.sales], ["profit", quarter.profit]].filter(([, [words]]) => words).flatMap(([name, [words, look]], at) => [`${at ? ", " : ""}${/^[a-z]/.test(words) ? "" : `${name} `}`, make("em", { className: look === "rose" ? "co-up" : "co-down", textContent: words })]), ". ");
    if (lastFull) sub.append(`${yearOf(company, count - 1)}: ${lastFull} `);
    if (same && sold[same] && same >= count - YEARS) sub.append(`${yearOf(company, same)} is the first year without the businesses that left.`);
    sub.hidden = !sub.childNodes.length;

    // ---- the chart

    const picture = make("div", {}), svg = drawn("svg", { class: "co-chart", role: "img" }), key = make("p", { className: "co-key" }), panel = make("div", { className: "co-now", aria: { live: "polite" } }), list = make("ol", {});
    picture.append(svg, key);
    const shown = () => { const every = [...Array(count + (n.last ? 1 : 0)).keys()], most = picture.clientWidth < 560 ? YEARS_SMALL : YEARS, from = isAll ? every.findIndex((at) => figures.some(([one]) => (one === "story" ? valueAt("sales", at) ?? valueAt("netIncome", at) : valueAt(one, at)) !== null)) : Math.max(0, count - most); return every.slice(Math.max(0, from)); };
    const label = (at) => (isNow(at) ? "Now" : yearOf(company, at));

    function draw() {
        const isSmall = picture.clientWidth < 560, wide = picture.clientWidth || 900, left = isSmall ? 0 : 112, ats = shown(), slot = (wide - left - 2) / ats.length, bar = Math.min(slot * .7, 46), x = (place) => left + slot * place, middle = (place) => x(place) + slot / 2, isStory = state.figure === "story", isTight = slot < 56;
        const text = (words, at_x, y, look = "", anchor = "middle") => Object.assign(drawn("text", { x: at_x, y, class: look, "text-anchor": anchor }), { textContent: words }), parts = [];
        if (!ats.includes(chosen)) chosen = ats.findLast((at) => valueAt(isStory ? "sales" : state.figure, at) !== null) ?? ats.at(-1);
        const lines = (isStory ? [["sales", "Sales", isSmall ? 140 : 250], ["netIncome", "Profit", isSmall ? 64 : 84]] : [[state.figure, figures.find(([one]) => one === state.figure)[1], isSmall ? 190 : 300]]).filter(([one]) => has(one)), chosenAt = ats.indexOf(chosen);
        const brief = (value, unit) => { const words = write(value, unit); return (isTight || signOf(company.money).length > 1) && unit !== "each" ? words.replace(/^(−?)\D+(?=\d)/, "$1") : words; };
        let top = 0, hasFirst = false, hasNone = false;
        for (const [order, [one, name, high]] of lines.entries()) {
            const values = ats.map((at) => valueAt(one, at)), firsts = ats.map((at) => firstAt(one, at)), unit = lineOf(n, one).u, every = [...values, ...(isStory && order ? [] : firsts)].filter((value) => value !== null), most = Math.max(0, ...every), least = Math.min(0, ...every), start = top + 28 + (isSmall ? 12 : 0), y = (value) => start + (most - value) / (most - least || 1) * high, peak = values.indexOf(Math.max(...values.filter((value) => value !== null)));
            parts.push(isSmall ? text(chosen !== null && values[chosenAt] !== null ? `${name}: ${write(values[chosenAt], unit)}${isNow(chosen) ? " in the last 12 months" : ` in ${label(chosen)}`}` : name, 0, top + 13, "n", "start") : text(name, 0, order ? start + high / 2 + 4 : y(0) - 12, "n", "start"), drawn("line", { class: "base", x1: left, x2: wide, y1: y(0), y2: y(0) }));
            const few = new Set([0, peak, values.length - 1, chosenAt]);
            for (const near of [...few]) if (near !== chosenAt && few.has(near) && [...few].some((other) => other !== near && Math.abs(other - near) * slot < 42 && (other === chosenAt || other > near))) few.delete(near); // no two labels over each other
            values.forEach((value, place) => {
                if (value === null) return;
                const at = ats[place], first = isStory && order ? null : firsts[place], isGrey = isStory && (order ? isMixed(one, at) : at < same), isHigher = first !== null && first * value > 0 && Math.abs(first) > Math.abs(value);
                hasNone ||= isGrey; hasFirst ||= isHigher;
                if (isHigher) parts.push(drawn("rect", { class: "first", x: middle(place) - bar / 2 + .5, width: bar - 1, y: Math.min(y(first), y(value)), height: Math.abs(y(first) - y(value)), rx: 3 }));
                parts.push(drawn("rect", { x: middle(place) - bar / 2, width: bar, y: Math.min(y(value), y(0)), height: Math.max(1.5, Math.abs(y(value) - y(0))), rx: Math.min(3, bar / 4), fill: isGrey ? "var(--h-none)" : value < 0 ? "var(--h-red)" : isStory && order ? "var(--h-green)" : place === chosenAt ? "var(--h-on)" : "var(--h-blue)" }));
                if (!isHigher && first !== null && first * value > 0) parts.push(drawn("line", { class: "less", x1: middle(place) - bar / 2, x2: middle(place) + bar / 2, y1: y(first), y2: y(first) }));
                if (isSmall ? few.has(place) : slot > 34 || place === chosenAt) { const words = brief(value, unit), half = words.length * 3.6; parts.push(text(words, Math.min(Math.max(middle(place), left + half), wide - half), value < 0 ? y(value) + 15 : (isHigher && y(value) - y(first) < 18 ? y(first) : y(value)) - 6, order ? "v" : "n v")); }
            });
            const below = least < 0 ? 18 : 0;
            if (!order) { const every_ = Math.ceil(38 / slot); ats.forEach((at, place) => { if (place === chosenAt || (ats.length - 1 - place) % every_ === 0 && Math.abs(place - chosenAt) * slot > 30) parts.push(text(isSmall && !isNow(at) ? `’${label(at).slice(2)}` : label(at), Math.min(middle(place), wide - 13), start + high + below + 17, place === chosenAt ? "n" : "")); }); }
            if (isStory && !order) for (const [place, at] of ats.entries()) {
                const there = happened.flatMap((one_, number) => (one_.at === at ? [number + 1] : [])), isRow = there.length * 23 <= slot;
                there.forEach((number, nth) => { const at_x = middle(place) + (isRow ? (nth - (there.length - 1) / 2) * 23 : 0), at_y = y(0) - 14 - (isRow ? 0 : nth * 23); parts.push(drawn("circle", { class: "dot", cx: at_x, cy: at_y, r: 10 }), text(number, at_x, at_y + 4.3, "dotted")); });
            }
            top = start + high + below + (order ? 8 : 26);
        }
        const size = Math.max(...ats.map((at) => sharesAt(at) ?? 0)) >= 1e9 ? [1e9, "billions"] : [1e6, "millions"];
        const lanes = [["Shares", `${size[1]}, average`, isStory ? sharesAt : () => null, (value) => { const part = value / size[0]; return part >= 9999.5 ? Math.round(part).toLocaleString("en-US") : part.toFixed(part < 9.995 ? 2 : part < 99.95 ? 1 : 0); }, () => "color-mix(in srgb, var(--c-edge) 30%, var(--c-surface))"], ["New Warnings", "in its yearly report", (at) => (isNow(at) ? null : fear[n.ends[at]] ?? null), String, (part) => `color-mix(in srgb, #e0a100 ${Math.round(8 + 20 * part)}%, var(--c-surface))`], ["CEO Pay", "$ millions", (at) => (isNow(at) ? null : pay[n.ends[at]]?.[0] ?? null), (value) => (value < 9.95 ? value.toFixed(1) : Math.round(value).toLocaleString("en-US")), (part) => `color-mix(in srgb, #5b93dd ${Math.round(9 + 18 * part)}%, var(--c-surface))`]];
        for (const [name, about, find, words, color] of lanes) {
            const values = ats.map(find), start = values.findIndex((value) => value !== null), most = Math.max(...values.filter((value) => value !== null), 0), y = top + (isSmall ? 20 : 6);
            if (start < 0) continue;
            parts.push(text(name, 0, isSmall ? y - 6 : y + 12, "n", "start"), text(about, isSmall ? name.length * 7.6 + 8 : 0, isSmall ? y - 6 : y + 27, "", "start"));
            if (start * slot > 150) parts.push(text(`Our record starts in ${label(ats[start])}`, left + 4, y + 19, "", "start"));
            values.forEach((value, place) => { if (value === null) return; parts.push(drawn("rect", { x: x(place) + 1.5, width: slot - 3, y, height: 28, rx: 6, fill: color(most ? value / most : 0) })); if (slot > 31 || place === chosenAt) parts.push(text(words(value), Math.min(middle(place), wide - 4 * words(value).length), y + 19, "n v")); });
            top = y + 36;
        }
        svg.setAttribute("viewBox", `0 0 ${wide} ${top}`); svg.setAttribute("height", top); svg.classList.toggle("tight", isTight); svg.setAttribute("aria-label", `${lines.map(([, name]) => name).join(" and ")} of ${company.name} by year`);
        svg.replaceChildren(drawn("rect", { class: "lit", x: x(chosenAt) + 1, width: slot - 2, y: isSmall ? 18 : 0, height: top - (isSmall ? 18 : 0), rx: 9 }), ...parts, ...ats.map((at, place) => { const hit = drawn("rect", { class: "hit", "data-at": at, x: x(place), width: slot, y: 0, height: top, fill: "transparent" }); hit.addEventListener("click", () => tell(at)); return hit; }));
        const word = (look, words) => make("span", {}, make("i", { className: look }), words);
        key.replaceChildren(make("span", { textContent: isStory ? "Press a year for everything we know about it." : `${LONG[state.figure]}${["eps", "shares"].includes(state.figure) ? ", in today’s shares, after splits" : ""}. Press a year.` }), ...(hasNone ? [word("", "Counts businesses it no longer has")] : []), ...(hasFirst ? [word("first", "As first reported")] : []));
        describe();
    }

    // ---- the chosen year

    function describe() {
        const ats = shown(), place = ats.indexOf(chosen), at = chosen, to = (words, sign, next) => make("button", { type: "button", textContent: sign, disabled: ats[next] === undefined, aria: { label: words }, onclick: () => { tell(ats[next]); panel.querySelector(`[aria-label="${words}"]`).focus(); } });
        const fact = (name, words, ...about) => make("div", { className: "co-fact" }, make("span", { textContent: name }), make("b", { textContent: words }), ...about.filter(Boolean).map((one) => (typeof one === "string" ? make("small", { textContent: one }) : one)));
        const figure = (one, name, isPlain = false) => {
            const value = valueAt(one, at), first = firstAt(one, at), part = grew(one, at), by = first !== null && company.changes.find(([other, there]) => there === at && other === (LISTED[one] ?? name)), than = part === null ? null : make("small", {}, make("em", { className: isPlain ? "" : part < 0 ? "co-down" : "co-up", textContent: grown(part) }), " on the year before");
            if (value === null) return null;
            const isLoss = one === "netIncome" && value < 0;
            return fact(isLoss ? "Loss" : name, one === "shares" && value >= 1e9 ? `${(value / 1e9).toFixed(2)}B` : write(isLoss ? -value : value, lineOf(n, one)?.u), than, isMixed(one, at) ? "Still counts businesses that left, so don’t set it against sales." : null, first === null ? null : make("small", {}, `First reported as ${write(first, lineOf(n, one)?.u)}`, ...(by?.[4] ? [", changed by the ", make("a", { href: reportLink(by[5]), target: "_blank", rel: "noopener", textContent: `report of ${day(by[4])}` })] : []), "."));
        };
        const why = isNow(at) || at === count - 1 ? "" : swing(company, at), paid = isNow(at) ? null : pay[n.ends[at]], warned = isNow(at) ? undefined : fear[n.ends[at]], isStory = state.figure === "story", report = n.reports[at];
        panel.replaceChildren(...[make("div", { className: "co-year" }, make("h3", { textContent: isNow(at) ? "Last 12 Months" : label(at) }), make("span", {}, to("The year before", "←", place < 1 ? -1 : place - 1), to("The year after", "→", place + 1))), make("small", { textContent: `${isNow(at) ? "To" : "Year to"} ${n.heads[at]}` }),
            isStory || ["sales", "netIncome"].includes(state.figure) ? null : figure(state.figure, figures.find(([one]) => one === state.figure)[1], ["debt", "shares"].includes(state.figure)), figure("sales", "Sales"), figure("netIncome", "Profit"), why && !happened.some((one) => one.at === at && one.why === why) ? make("small", { style: "margin-top: .4rem;", textContent: why }) : null, state.figure === "shares" ? null : figure("shares", "Shares", true),
            warned === undefined ? null : fact("New Warnings", String(warned)), paid ? fact("CEO Pay", `$${paid[0].toLocaleString("en-US", { minimumFractionDigits: 1 })}M`, paid[1] > 1 ? `Promised to ${paid[1]} people who held the job that year` : "Promised for the year") : null,
            report ? make("div", { className: "co-fact" }, make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: "Read the Report at the SEC ↗" })) : null].filter(Boolean));
        [...list.children].forEach((one, number) => one.classList.toggle("on", happened[number].at === at));
    }
    function tell(at) { if (!shown().includes(at)) { isAll = true; years.setAttribute("aria-pressed", "true"); } chosen = at; draw(); }

    list.append(...happened.map(({ at, when, what, why, report, isReport }, number) => make("li", {}, make("i", { textContent: number + 1 }), make("div", {}, make("button", { type: "button", textContent: what, onclick: () => at !== null && tell(at) }), make("small", {}, `${day(when)}. ${why ? `${why} ` : ""}`, report ? make("a", { href: reportLink(report), target: "_blank", rel: "noopener", textContent: isReport ? "Report ↗" : "Filing ↗" }) : null)))));
    const choice = pills(figures, state.figure, (figure) => { state.figure = figure; draw(); }, "Figure"), most = count > YEARS_SMALL ? count : 0;
    const years = make("button", { type: "button", className: "hi-pill", textContent: `All ${count} Years`, aria: { pressed: "false" }, onclick: () => { isAll = !isAll; years.setAttribute("aria-pressed", String(isAll)); draw(); } });
    const side = make("div", {}, panel, happened.length ? make("div", { className: "co-happened" }, make("h3", { textContent: "What Happened" }), list) : null), main = block(make("div", { className: "co-main" }, make("div", {}, was ? make("p", { className: "co-was", textContent: was }) : null, title, sub, most ? make("div", { className: "hi-pills" }, ...choice.children, years) : choice, picture), side));
    let width = 0;
    new ResizeObserver(([{ contentRect }]) => { if (contentRect.width && Math.abs(contentRect.width - width) > 1) { width = contentRect.width; draw(); } }).observe(picture);

    // ---- what the other pages know

    const tiles = (notes?.tiles ?? []).map((one, at) => {
        const largest = Math.max(...(one.bars ?? []).map(([, value]) => Math.abs(value)), 0), heading = make("h3", {}, one.title), isStatements = one.of === "Statements";
        const card = Object.assign(block(heading, make("div", { className: "co-big" }, one.big, make("small", { textContent: one.small })), make("p", { textContent: one.text }), one.list ? make("ul", { className: "co-picture co-list" }, ...one.list.map((words) => make("li", { textContent: words }))) : one.bars ? make("div", { className: "co-picture" }, ...one.bars.map(([name, value, words, look]) => make("div", { className: "co-bar" }, make("span", { textContent: name }), make("i", { className: look, style: `width: ${Math.max(2, largest ? Math.abs(value) / largest * 100 : 0)}%` }), make("b", { textContent: words })))) : null,
            make("a", { className: "co-go", href: isStatements ? `?company=${company.tickers[0] ?? company.id}&tab=statements` : `${base}/${one.to}`, textContent: `Open ${one.of}`, ...(isStatements && { onclick: (event) => { event.preventDefault(); go(event.currentTarget.getAttribute("href")); } }) })), { className: `st-key-block_history co-tile${at > 1 ? " shut" : ""}` });
        heading.append(make("button", { type: "button", textContent: at > 1 ? "+" : "−", aria: { label: `More about: ${one.title}`, expanded: String(at < 2) }, onclick: ({ currentTarget }) => { const isShut = card.classList.toggle("shut"); currentTarget.textContent = isShut ? "+" : "−"; currentTarget.setAttribute("aria-expanded", String(!isShut)); } }));
        return card;
    });
    const ticker = company.tickers[0], missing = PAGES.filter((page) => !notes?.tiles?.some(({ of }) => of === page)), link = (to, name) => make("a", { href: `${base}/${to}`, textContent: name });
    const none = make("p", { className: "co-none" }, ...(ticker ? [make("b", { textContent: "Also about it: " }), link(`stock/${ticker}`, "its stock page"), " and ", link(`realistic-growth?company=${ticker}&tab=companies`, "Is This Growth Realistic?"), " ", make("span", { className: "co-price", textContent: "Uses Share Price" }), ". "] : []), ...(notes && missing.length ? [make("b", { textContent: ticker ? "Nothing to show: " : "We don’t have: " }), ticker ? `${missing.join(", ")}.` : "its warnings, its bosses’ pay and the funds that held it. We read those only for companies that are still listed."] : []));
    return [main, ...(tiles.length ? [make("h2", { className: "co-title", textContent: `What Our Other Insights Say About ${who}` }), make("div", { className: "co-tiles" }, ...tiles)] : []), ...(none.childNodes.length ? [none] : []),
        make("p", { className: "co-end", textContent: `Figures from the company’s reports to the SEC, read ${day(made)}.${n.last ? " “Now” means the last 12 months that it reported." : ""} ${notesOf(company).join(" ")} Events stand beside the figures because of their dates. That doesn’t prove that one caused the other. Not investment advice.`.replaceAll("  ", " ") })];
}
