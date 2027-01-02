// The pages other than Home and the stocks. pages.py has run every common press ahead and saved what it shows, so a press
// only fetches a small file. Everything else, such as an own rule or a holding, is worked out by runner.js in this browser.
//
// What the page starts with is in window.offherdPage: {address, params, ways, personal}. ways maps a press to the file with its result,
// or to an address. personal names what a visitor's browser may hold that changes the page.

const page = window.offherdPage, site = window.offherdSite;
const $ = (find, from = document) => from.querySelector(find);
const all = (find, from = document) => [...from.querySelectorAll(find)];
const main = $("#page");
const PREFIX = "offherd:";
const FOR_THE_CHART = /^(chart|watched)/; // the chart keeps its own settings, and Python has no use for them
const READY_AFTER = 1500; // ms after the page has loaded, so that Python's download never competes with the page's own

let tools; // what site.js lends: drawChart, load, whenNear, failed, startTabs, startLists
let presses = []; // since the address was opened, for Python to repeat if it has not followed along
let ways = page.ways;
const where = {}; // start holds what the address asks for, if it has no file of its own
let quiet = false;
let shownAs = page.own; // the file with what is on the screen, if live.py draws it again during the day. "python" if the browser drew it
let turn = 0; // the newest press. An answer to an older one comes too late.
const early = page.tapped; // the page is on the screen before this file is here, and build.py notes a button that was pressed by then
delete page.tapped; // the browser's history can't hold a button
page.heard = true;

// ---------------------------------------------------------------- what the browser keeps for the pages

function kept() {
    const found = {};
    try {
        for (const name of Object.keys(localStorage)) if (name.startsWith(PREFIX) && !FOR_THE_CHART.test(name.slice(PREFIX.length))) found[name.slice(PREFIX.length)] = localStorage.getItem(name);
    } catch { /* a private window can refuse */ }
    return found;
}

// How much is in a list, to tell something added from something removed
const entries = (text) => { try { const list = JSON.parse(text ?? "[]"); return (list.lots ?? list).length ?? 0; } catch { return 0; } };

const lastTold = {}; // Python says it again with every press, when another tab may have changed the list since
function keep(told) {
    const fresh = Object.entries(told ?? {}).filter(([name, value]) => lastTold[name] !== value);
    Object.assign(lastTold, told);
    for (const [name, value] of fresh) if (/^(portfolio|watchlist)(-in)?$/.test(name) && entries(value) > entries(kept()[name])) tools.did(name.startsWith("watch") ? "watch" : "portfolio");
    try {
        for (const [name, value] of fresh) value === null ? localStorage.removeItem(PREFIX + name) : localStorage.setItem(PREFIX + name, value);
    } catch { /* then it holds for this page only */ }
    if (fresh.some(([name]) => /^(portfolio|watchlist|reasons$)/.test(name))) tools.keepLists();
}

// Whether this browser holds something that the page is about, such as a portfolio. The finished files don't know of it.
const isOwn = () => page.personal.some((name) => name in kept());

// ---------------------------------------------------------------- Python in the background

let worker = null, last = 0;
const waiting = new Map();
const made = new Map(); // files that Python made here, by the address that a page knows them by

function startPython() {
    if (worker) return;
    worker = new Worker(site.runner, { type: "module" });
    const mine = worker, failed = (reason) => {
        if (worker !== mine) return;
        stopPython();
        const asked = [...waiting.values()];
        waiting.clear();
        for (const { no } of asked) no(new Error(reason));
    };
    worker.onerror = (event) => failed(event.message || "Python didn't load"); // its file is gone, for example
    worker.onmessage = ({ data }) => {
        if (data.state === "failed") return failed(data.error);
        const asked = waiting.get(data.id);
        if (!asked) return;
        waiting.delete(data.id);
        data.error ? asked.no(new Error(data.error)) : asked.yes(JSON.parse(data.answer));
    };
    worker.postMessage({ settings: site.engine, address: page.address });
}

function stopPython() {
    worker?.terminate();
    worker = followed = null;
}

// A new version of the site takes the files of the older one away, and a page that has been open since then still asks for them.
// So it goes on with the new version's files. Python starts again and repeats every press, which keeps all that was typed.
async function renewed() {
    const text = await fetch(location.pathname, { cache: "no-store" }).then((answer) => (answer.ok ? answer.text() : ""), () => "");
    const found = text.match(/window\.offherdSite = (\{.*?\})<\/script>/);
    const now = found && JSON.parse(found[1]);
    if (!now || (now.engine === site.engine && now.runner === site.runner)) return false;
    Object.assign(site, now);
    stopPython();
    return true;
}

let followed = null; // {start, presses} that Python has seen, so that it only has to run what came after them
let asking = Promise.resolve();

// One question at a time. Whoever types quickly presses more while Python is at work, and then only the last one still needs an answer
async function ask(newest, prices = false, needed = () => true) {
    startPython();
    const before = asking;
    let finish;
    asking = new Promise((done) => { finish = done; });
    await before;
    try {
        if (!needed()) return null;
        // A file that is gone needs the new version of the site. One that was cut off needs another start, and Safari takes half a file
        // for a whole one, so the error doesn't tell. The same error twice is a real one
        for (let last = null, left = 3; ; left -= 1) {
            try {
                return await answerTo(newest, prices);
            } catch (error) {
                if (!(await renewed())) {
                    if (!left || error.message === last) throw error;
                    stopPython(); // the files that came are still in the browser, so this start is quicker
                }
                last = error.message;
            }
        }
    } finally {
        finish();
    }
}

async function answerTo(newest, prices) {
    startPython();
    const start = JSON.stringify(where.start ?? page.params), all = presses.map((one) => JSON.stringify(one)), seen = followed?.presses.length;
    const again = Boolean(newest && followed?.start === start && seen < all.length && followed.presses.every((one, at) => one === all[at]));
    const request = { address: page.address, params: where.start ?? page.params, presses: again ? presses.slice(seen) : [...presses], again, kept: kept(), signed_in: document.documentElement.dataset.account === "in", phone: innerWidth <= 640, prices };
    followed = null;
    const answer = await new Promise((yes, no) => {
        waiting.set(++last, { yes, no });
        worker.postMessage({ id: last, request });
    });
    followed = { start, presses: all };
    for (const [address, data] of Object.entries(answer.made ?? {})) {
        const kind = address.endsWith(".json") ? "application/json" : address.endsWith(".html") ? "text/html" : "application/octet-stream";
        if (!made.has(address)) made.set(address, URL.createObjectURL(new Blob([Uint8Array.from(atob(data), (letter) => letter.charCodeAt(0))], { type: kind })));
    }
    return answer;
}

const file = (address) => made.get(address) ?? address;

// The text in a file that packed() in writing.py wrote. Some hosts unpack such files themselves
async function unpacked(address) {
    let answer = await fetch(file(address));
    if (!answer.ok) answer = await fetch(file(address), { cache: "reload" }); // the browser may keep an old answer that it's missing
    if (!answer.ok) throw new Error(`${address}: ${answer.status}`);
    const data = await answer.arrayBuffer(), [first, second] = new Uint8Array(data);
    return new Response(first === 0x1f && second === 0x8b ? new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip")) : data).text();
}

let updated = false; // whether a piece was gone, as after a new build
const piece = (name) => unpacked(`${site.base}/pieces/${name}.gz`).then(JSON.parse, (error) => { updated ||= / 404$/.test(error.message); return null; });

// What a button will show is fetched while the pointer or the finger is only on its way to press it. Prices change, so it's soon too old
const FRESH = 15000, ahead = new Map();
const wayOf = (name, sent) => ways[`${name} ${JSON.stringify(sent)}`];
const sentBy = (button) => (button.dataset.at === undefined ? null : Number(button.dataset.at));

function fetchAhead(way) {
    const found = ahead.get(way);
    if (found && Date.now() - found.at < FRESH) return found.shown;
    const shown = piece(way);
    ahead.set(way, { at: Date.now(), shown });
    shown.then((it) => { if (!it) ahead.delete(way); }); // so that the press itself tries again
    return shown;
}

for (const name of ["pointerover", "pointerdown", "focusin"]) main.addEventListener(name, ({ target }) => {
    const button = target.closest("button[data-id]"), way = button && !button.disabled && wayOf(button.dataset.id, sentBy(button));
    if (way && !/^(\/|http)/.test(way) && !isOwn() && self.DecompressionStream) fetchAhead(way);
}, { passive: true });

// ---------------------------------------------------------------- a press

const busy = (on) => { busy.on = on; clearTimeout(busy.timer); if (on) busy.timer = setTimeout(() => document.documentElement.toggleAttribute("data-busy", true), 120); else document.documentElement.removeAttribute("data-busy"); };

// A click needs its button to be there from the press of the mouse to its release. An answer to what was typed just before waits for that.
let released = Promise.resolve();
addEventListener("pointerdown", () => {
    released = new Promise((done) => {
        const end = () => setTimeout(done); // the click comes right after
        for (const name of ["pointerup", "pointercancel"]) addEventListener(name, end, { once: true, capture: true });
        setTimeout(done, 1000);
    });
}, true);

// What is being typed isn't sent yet, and an answer to something else would wipe it out. It waits until the box is left or its number is sent.
let editing = null, sayFree = [];
const free = () => { editing = null; setTimeout(() => { sayFree.splice(0).forEach((done) => done()); }); };
const type = (event) => {
    const { key } = event, target = event.target.matches('[data-part="offherd_ticker_picker"]') ? event.composedPath()[0] : event.target; // its box is inside the part
    if (key && key.length > 1 && !["Backspace", "Delete", "Unidentified"].includes(key)) return;
    if (target !== event.target ? target.matches("input") : target.matches("input[data-id]:not([type=checkbox], [type=radio], [type=range], [type=file]), textarea[data-id]")) editing = target;
};
for (const name of ["keydown", "input"]) main.addEventListener(name, type, true);
for (const name of ["change", "focusout"]) main.addEventListener(name, (event) => { if (event.type === "focusout" || !halfDate(event.target)) free(); }, true);
const typing = () => editing?.isConnected && editing.getRootNode().activeElement === editing;
main.addEventListener("input", ({ target }) => { if (target.type === "date") target.parentElement.classList.toggle("undated", !target.value); }, true);
const halfDate = (field) => field.type === "date" && field.value !== "" && field.value < "1000"; // the year is still being typed

let behind = false; // whether the press before this one, on something else, has no answer yet

async function press(name, sent = null) {
    behind = Boolean(busy.on) && (behind || presses.at(-1)?.[0] !== name); // the finished files don't know what that one changed, such as a name that was just typed
    const mine = ++turn, way = wayOf(name, sent), alone = !behind;
    if (way?.startsWith("/") || way?.startsWith("http")) { location.href = way; return; }
    if (page.address === "charts" && sent?.symbol) { location.href = `${site.base}/charts?symbol=${encodeURIComponent(sent.symbol)}`; return; }
    if (page.address === "screener") tools.did("screen");
    const pressed = [name, sent];
    presses.push(pressed);
    busy(true);
    try {
        const ready = way && alone && !isOwn() && self.DecompressionStream;
        const found = ready ? await fetchAhead(way) : null, shown = found ?? await ask(true, false, () => mine === turn); // a piece can be gone after a new build
        await released;
        while (typing()) await new Promise((done) => { sayFree.push(done); });
        if (mine !== turn || !shown) return;
        if (shown.go) { location.href = shown.go; return; }
        arrive(shown);
        put(shown);
        shownAs = found ? way : "python";
        remember(shown);
    } catch (error) {
        console.error(error);
        presses = presses.filter((one) => one !== pressed);
        if (mine === turn) say(updated ? "This page was just updated. Open it again to go on." : "That didn't load. Check your connection and try again.");
        return false;
    } finally {
        if (mine === turn) busy(false);
    }
}

// Only the presses from the first screen of an address are known ahead. A press can lead to another address, though, and that has its own.
function arrive(shown) {
    ways = shown.start?.ways ?? shown.ways ?? {};
    if (!shown.start) return;
    Object.assign(page, shown.start);
    presses = [];
    followed = null;
    delete where.start;
}

// Risk Monitor has the answers for all stocks in one file. Says whether the one asked for is on the screen now
async function answered(name, sent) {
    const slot = $("[data-answers]", main);
    if (!slot) return false;
    const mine = ++turn;
    busy(true);
    try {
        const ticker = sent.found?.[1];
        let answer = (await tools.load(slot.dataset.answers))[ticker];
        if (answer === 1) answer = await fetch(`${site.base}/risk/${ticker.replace(/[^A-Za-z0-9.-]/g, "_")}.html`).then((report) => (report.ok ? report.text() : "")); // as file_name() in writing.py
        if (!answer) return false;
        if (mine === turn) {
            slot.innerHTML = answer;
            presses.push([name, sent]);
        }
        return true;
    } catch (error) {
        console.error(error);
        return false; // Python can still tell
    } finally {
        if (mine === turn) busy(false);
    }
}

// The address follows what is on the screen, so that Back and a copied link both work
function remember(shown) {
    const link = shown.link.startsWith("/") ? shown.link : location.pathname + location.search;
    const entry = entryOf(shown.html, link);
    link === location.pathname + location.search ? history.replaceState(entry, "") : history.pushState(entry, "", link);
}

const entryOf = (html, link) => ({ presses: [...presses], ways, page: { ...page }, start: where.start, shownAs, shown: { html, link } });

addEventListener("popstate", ({ state }) => {
    if (state?.bosses && page.address === "boss-pay" && $(".by-tabs", main)) return; // visitor_tools/boss_years.js does the same
    if (state?.industries && page.address === "industry-sales" && $(".in, .sales", main)) return; // visitor_tools/industries.js goes back between its tabs itself, and to the same place
    if (state?.realistic && page.address === "realistic-growth" && $(".growtool", main)) return; // visitor_tools/realistic.js as well
    if (state?.trades && page.address === "options" && $(".optiontool", main)) return; // and visitor_tools/trades.js
    if (state?.dilution !== undefined && page.address === "share-dilution-risk" && $(".dr", main)) return; // and visitor_tools/dilution.js between its list and a company
    if (state?.strategies && page.address === "strategies" && $(".strategytool", main)) return; // and visitor_tools/strategies.js
    if (state?.risks && page.address === "what-happens-next" && $(".risktool", main)) return; // and visitor_tools/risks.js
    if (state?.investors && page.address === "top-investors" && $(".investortool", main)) return; // and visitor_tools/top_investors.js
    if (!state?.shown) return location.reload();
    turn += 1;
    Object.assign(page, state.page);
    [presses, ways, where.start, followed, shownAs] = [[...state.presses], state.ways, state.start, null, state.shownAs];
    put(state.shown);
});

// ---------------------------------------------------------------- new prices during the day

// Something that a new version of the page would take away from the visitor's hands
const inUse = () => busy.on || typing() || $("dialog[open], [data-testid=stPopoverButton][aria-expanded=true], .finder ul:not([hidden]), th[aria-sort]", main) || !getSelection().isCollapsed
    || document.activeElement?.matches("#page :is(input, textarea)") || all(charts, main).some((box) => $("dialog[open]", box.shadowRoot ?? box)) // a full screen would break if its chart moved
    || all(".stDataFrame", main).some((table) => table.scrollTop > 0);

// Whether the page can be drawn again with a list that came from the visitor's account. Not while they are adding or changing something
export const isFree = () => !inUse() && !$(".st-key-portfolio_save", main);

async function freshen() {
    if (inUse()) return;
    const mine = turn, live = shownAs?.startsWith("live-");
    if (!live && !(shownAs === "python" && page.personal.length)) return;
    const shown = live ? await piece(shownAs) : await ask(false, true);
    if (!shown) return; // the host has nothing newer than this page
    if (mine !== turn || inUse() || shown.go || shown.html === freshen.last) return;
    freshen.last = shown.html;
    if (live) arrive(shown);
    put(shown);
    history.replaceState(entryOf(shown.html, location.pathname + location.search), "");
}

function say(text, retry = false) {
    const box = document.createElement("div");
    box.className = "toast";
    box.setAttribute("role", "status");
    box.textContent = text;
    document.body.append(box);
    if (retry) {
        const button = Object.assign(document.createElement("button"), { type: "button", className: "button", textContent: "Try Again" });
        button.addEventListener("click", () => location.reload());
        box.append(button);
        return;
    }
    setTimeout(() => box.remove(), 5000);
}

// ---------------------------------------------------------------- putting it on the screen

const chartOf = (box) => $("script", box)?.textContent ?? box.chart;
const charts = '[data-part="offherd_chart"]';
const lasting = (chart) => chart && JSON.stringify(JSON.parse(chart), (name, value) => (name === "quotes" ? undefined : value)); // the list asks for newer prices by itself

function put(shown) {
    const next = document.createElement("template");
    next.innerHTML = shown.html;
    if (shown.styles) {
        const sheet = $("#more-styles") ?? document.head.appendChild(Object.assign(document.createElement("style"), { id: "more-styles" }));
        sheet.textContent = shown.styles;
    }
    // A chart that stays on the page keeps its zoom, and one that changes doesn't flicker
    const old = new Map(all(charts, main).map((box) => [box.dataset.id ?? box.closest("[class*=st-key-]")?.className, box]));
    const changed = [];
    for (const box of all(charts, next.content)) {
        const before = old.get(box.dataset.id ?? box.closest("[class*=st-key-]")?.className);
        if (!before?.shadowRoot) continue;
        const chart = chartOf(box);
        if (lasting(chart) !== lasting(before.chart)) changed.push([before, chart]);
        before.chart = chart;
        box.replaceWith(before);
    }
    // The pictures above a list only move when they are other ones, and not after each press on a tab below them
    const pictures = all(".lp", main).map((picture) => picture.innerHTML);
    for (const picture of all(".lp", next.content)) picture.classList.toggle("still", pictures.includes(picture.innerHTML));
    // The pictures that were read stay in their box, which would otherwise start empty and take back what it found
    const reader = '[data-part="offherd_picture_reader"]', reading = $(reader, main);
    if (reading) $(reader, next.content)?.replaceWith(reading);
    const open = all("details[open] > summary", main).map((title) => title.textContent);
    const names = (tabs) => $('[role="tablist"]', tabs).textContent;
    const picked = new Map(all('[data-testid="stTabs"][data-picked]', main).map((tabs) => [names(tabs), all('[role="tab"]', tabs).findIndex((tab) => tab.ariaSelected === "true")]));
    // What a visitor chose on the page itself, with no press that Python knows of: research_view.py's periods and sectors
    const chosen = all('input[name^="rs-"]:checked', main).map((choice) => [choice.name, choice.value]);
    const slid = all("[data-slides]", main).map((box) => box.scrollLeft);
    const popovers = () => all('[data-testid="stPopoverButton"]', main), opened = popovers().findIndex((button) => button.getAttribute("aria-expanded") === "true");
    const place = popovers()[opened]?.closest("[class*=st-key-]")?.className;
    const focused = document.activeElement?.closest("#page [data-id]"), at = document.activeElement?.dataset?.at;
    const typed = document.activeElement?.matches("#page input") ? document.activeElement.selectionStart : null;
    main.style.minHeight = `${main.offsetHeight}px`; // so that the page doesn't jump up while its lower part is replaced
    main.replaceChildren(next.content);
    main.toggleAttribute("data-old", Boolean(shown.old));
    all("details:not([open])", main).forEach((part) => { if ($("summary", part) && open.includes($("summary", part).textContent)) part.open = true; });
    for (const [name, value] of chosen) all(`input[name="${CSS.escape(name)}"]`, main).forEach((choice) => { if (choice.value === value) choice.checked = true; });
    all("[data-slides]", main).forEach((box, n) => { box.scrollLeft = slid[n] ?? 0; });
    requestAnimationFrame(() => requestAnimationFrame(() => { main.style.minHeight = ""; }));
    wire();
    for (const tabs of all('[data-testid="stTabs"]', main)) if (picked.has(names(tabs))) all('[role="tab"]', tabs)[picked.get(names(tabs))].click();
    if (opened >= 0 && popovers()[opened]?.closest("[class*=st-key-]")?.className === place) popovers()[opened].click();
    for (const [box, chart] of changed) draw(box, JSON.parse(chart));
    if (focused) {
        const again = $(`[data-id="${CSS.escape(focused.dataset.id)}"]${at === undefined ? "" : `[data-at="${at}"]`}`, main);
        const field = again?.matches("input, select, button, textarea") ? again : again && $("input", again);
        quiet = true; // a list to search in opens when a visitor turns to it, and not now
        field?.focus({ preventScroll: true });
        quiet = false;
        if (typed !== null && field?.type === "text") field.setSelectionRange(typed, typed);
    }
    keep(shown.told);
    (shown.messages ?? []).forEach(say);
}

function draw(box, chart) {
    box.chart ??= JSON.stringify(chart);
    if (chart.options.turn) { // one stock after the other from a list, which changes nothing else on the page
        const pick = (symbol) => draw(box, { ...chart, symbol, options: { ...chart.options, chosen: symbol, title: chart.options.labels?.[symbol] ?? null } });
        return tools.drawChart(box, chart, { pick }).catch(tools.failed(box));
    }
    const { alone } = chart.options;
    if (alone) { // a market of its own list, which changes nothing else either, and stays when the page is drawn again with newer prices
        const shown = alone[box.picked] ? { ...chart, symbol: box.picked, options: { ...chart.options, ...alone[box.picked], chosen: box.picked, title: chart.options.labels?.[box.picked] ?? null } } : chart;
        return tools.drawChart(box, shown, { pick: (symbol) => { box.picked = symbol; draw(box, chart); } }).catch(tools.failed(box));
    }
    const pick = box.dataset.id && (chart.options.search || chart.options.choices) ? (symbol) => press(box.dataset.id, { symbol }) : () => {};
    const compare = box.dataset.id && chart.options.choose && !box.closest(".st-key-story_box") ? (symbols) => press(box.dataset.id, { compare: symbols }) : null;
    // The chart behind a story only lends its prices and figures, so what is compared there changes nothing else on the page
    tools.drawChart(box, chart, { pick, compare }).catch(tools.failed(box));
}

const styleOf = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const resolved = (text) => text.replace(/var\((--[\w-]+)\)/g, (_, name) => styleOf(name));

async function figure(box) {
    const text = box.text ??= $("script", box).textContent;
    const plotly = await library();
    const { data, layout } = JSON.parse(resolved(text));
    data.forEach((line) => { if (line.type === "scattergl") line.type = "scatter"; });
    const plain = (from, more) => ({ ...more, ...from });
    const ink = styleOf("--c-ink"), muted = styleOf("--c-muted"), grid = styleOf("--c-line");
    const axis = { gridcolor: grid, zerolinecolor: grid, linecolor: grid, tickfont: { color: muted, size: 13 }, title: { font: { color: muted, size: 13 } }, automargin: true };
    const axes = Object.fromEntries(["xaxis", "yaxis"].map((name) => [name, { ...axis, ...layout[name], tickfont: { ...axis.tickfont, ...layout[name]?.tickfont }, title: plain(layout[name]?.title, axis.title) }]));
    delete layout.template;
    if (!box.place) {
        box.replaceChildren(box.place = document.createElement("div"));
        box.place.style.height = "100%";
    }
    plotly.react(box.place, data, {
        ...layout, ...axes, autosize: true, width: undefined, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: layout.plot_bgcolor ?? "rgba(0,0,0,0)", font: { family: "Inter, sans-serif", color: ink, size: 13, ...layout.font },
        margin: { t: 20, r: 0, b: 0, l: 0, pad: 0, ...layout.margin }, hoverlabel: { bgcolor: styleOf("--c-surface"), bordercolor: grid, font: { color: ink, family: "Inter, sans-serif", size: 13 }, ...layout.hoverlabel }, dragmode: false,
    }, { displayModeBar: false, responsive: true, scrollZoom: false });
}

let loading = null;
const library = () => loading ??= new Promise((yes, no) => {
    const tag = Object.assign(document.createElement("script"), { src: site.plotly, onload: () => yes(window.Plotly), onerror: () => { loading = null; no(new Error("plotly")); } });
    document.head.append(tag);
});

// Every part of the page that has code of its own. Runs again for each piece, and leaves alone what it has done before.
function wire() {
    tools.startTabs(main);
    if (innerWidth > 640) all(".fold > details", main).forEach((part) => { part.open = true; });
    for (const box of all(charts, main)) {
        if (box.wired) continue;
        box.wired = true;
        tools.whenNear(box, () => draw(box, JSON.parse(box.chart = chartOf(box))));
    }
    for (const box of all(".stPlotlyChart", main)) tools.whenNear(box, () => figure(box).catch(console.error));
    if ($('[data-part="offherd_market_rows"]', main)) tools.startLists(main, (symbol, part) => press(part.dataset.id, { pick: symbol }));
    for (const part of all('[data-part="offherd_pulse_rows"]', main)) part.onclick = (event) => { const row = event.target.closest("[data-key]"); if (row) press(part.dataset.id, { pick: row.dataset.key }); };
    for (const part of all('[data-part="offherd_ticker_picker"], [data-part="offherd_picture_reader"], [data-part="offherd_search"]', main)) startPart(part);
    for (const part of all('[data-part="offherd_worries"]', main)) import(site.code.worries).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_private_loans"]', main)) import(site.code.private_loans).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_industries"]', main)) import(site.code.industries).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_dilution"]', main)) import(site.code.dilution).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_boss_years"]', main)) import(site.code.boss_years).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_realistic"]', main)) import(site.code.realistic).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_trades"]', main)) import(site.code.trades).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part })).catch(() => part.closest(".block-container").classList.add("older"));
    for (const part of all('[data-part="offherd_strategies"]', main)) import(site.code.strategies).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_risks"]', main)) import(site.code.risks).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const part of all('[data-part="offherd_top_investors"]', main)) import(site.code.top_investors).then(({ default: run }) => run({ data: JSON.parse($("script", part).textContent), parentElement: part }));
    for (const window of all("dialog", main)) if (!window.open) window.showModal();
    for (const table of all(".stDataFrame", main)) startTable(table);
    for (const link of all('a[href*="/files/"]', main)) if (made.has(link.getAttribute("href"))) link.href = made.get(link.getAttribute("href"));
    for (const row of all(":is(.st-key-mk_views, .st-key-mk_parts, .st-key-mk_shows, .st-key-sc_periods, [class*=st-key-sc_columns]) [role=radiogroup]", main)) {
        const chosen = $("[aria-checked=true]", row);
        if (chosen) row.scrollLeft += chosen.getBoundingClientRect().left - row.getBoundingClientRect().left - (row.clientWidth - chosen.offsetWidth) / 2;
    }
    showPicked();
}

// What a picked line of a list opened comes to where it can be seen, as blocks.show_picked does on the Streamlit site
function showPicked() {
    const result = $(".st-key-picked, .st-key-rs_picked", main), line = result && $('[class*="st-key-pickline_open"]', main), now = line?.className ?? "";
    if (now === showPicked.last) return;
    showPicked.last = now;
    if (!line) return;
    if (!line.offsetParent) result.scrollIntoView(); // a phone shows either the list or what was opened
    else if (result.getBoundingClientRect().left <= line.getBoundingClientRect().right) line.scrollIntoView();
    else if (result.getBoundingClientRect().top < 0) result.scrollIntoView();
}

async function startPart(part) {
    if (part.wired) return;
    part.wired = true;
    const root = part.shadowRoot ?? part.attachShadow({ mode: "open" }), shape = $("template", part);
    if (!root.childElementCount && shape) root.append(shape.content.cloneNode(true)); // a browser only does this by itself for a whole page
    const data = JSON.parse($("script", part).textContent), field = $("input", root), go = $(".go:not([hidden])", root);
    const answers = data.stays && $("[data-answers]", main)?.dataset.answers;
    if (answers) field.addEventListener("focus", () => { tools.load(answers).catch(() => {}); }, { once: true }); // here by the time a stock is typed
    let asked = false; // someone was faster than the list of stocks. What they typed and pressed counts once it is here
    const early = (event) => { if (event.type === "click" || event.key === "Enter") { event.preventDefault(); asked = Boolean(field.value.trim()); } };
    if (go) { go.addEventListener("click", early); field.addEventListener("keydown", early); }
    if (typeof data.options === "string") data.options = await tools.load(file(data.options));
    const { default: run } = await import(site.code[part.dataset.part.replace("offherd_", "")]);
    const send = part.dataset.part === "offherd_search" && !data.stays ? (_, found) => tools.openFound(found) : async (name, value) => { free(); if (!(data.stays && await answered(part.dataset.id, { [name]: value }))) press(part.dataset.id, { [name]: value }); };
    run({ data, parentElement: root, setTriggerValue: send, setStateValue: send });
    if (!go) return;
    go.removeEventListener("click", early);
    field.removeEventListener("keydown", early);
    if (field.value && root.activeElement === field) field.dispatchEvent(new Event("input"));
    if (asked) go.click();
}

// ---------------------------------------------------------------- tables

const MORE_ROWS = 50, rowsShown = new Map(); // how many rows of a table a visitor asked for, as the page is replaced with new prices

function startTable(box) {
    if (box.wired) return;
    box.wired = true;
    const body = $("tbody", box), button = $("[data-more-rows]", box), total = Number(box.dataset.rows);
    const show = (count) => {
        [...body.children].forEach((row, at) => { row.hidden = at >= count; });
        button.hidden = count >= total;
        button.textContent = total - count > MORE_ROWS ? `Show ${MORE_ROWS} More of ${total.toLocaleString("en-US")}` : `Show All ${total.toLocaleString("en-US")}`;
    };
    const count = () => rowsShown.get(box.dataset.table) ?? Number(box.dataset.first);
    // A table that fits needs no scrolling of its own, and then its titles can stay in view while the page scrolls
    // On a phone the names of the holdings take the room that the last whole column leaves, so that no number is cut in half at the edge
    const lead = () => {
        box.style.removeProperty("--lead");
        if (box.dataset.table !== "portfolio_table" || !matchMedia("(max-width: 640px)").matches) return;
        const [first, ...rest] = [...box.querySelectorAll("thead th")].map((head) => head.getBoundingClientRect().width);
        let room = box.clientWidth - first;
        for (const wide of rest) { if (wide > room) { if (room > 0) box.style.setProperty("--lead", `${first + room}px`); return; } room -= wide; }
    };
    const fit = () => { lead(); box.classList.remove("fits"); box.classList.toggle("fits", $("table", box).offsetWidth <= box.clientWidth + 1); };
    if ($("table.two", box)) { fit(); new ResizeObserver(fit).observe(box.parentElement); }
    const rest = async () => {
        if (!box.dataset.more) return;
        const address = box.dataset.more;
        delete box.dataset.more;
        const text = await unpacked(address).catch(() => null);
        if (text === null) box.dataset.more = address; else body.insertAdjacentHTML("beforeend", text);
    };
    if (button) {
        show(count());
        if (count() > body.children.length) rest().then(() => show(count()));
        button.addEventListener("click", async () => { await rest(); rowsShown.set(box.dataset.table, Math.min(count() + MORE_ROWS, total)); show(count()); });
    } else box.addEventListener("scroll", () => { if (box.scrollTop + box.clientHeight * 3 > box.scrollHeight) rest(); }, { passive: true });
    $("thead", box).addEventListener("click", async (event) => {
        const head = event.target.closest("th");
        if (!head) return;
        await rest();
        const at = [...head.parentElement.children].indexOf(head), down = head.getAttribute("aria-sort") !== "descending";
        const value = (row) => { const cell = row.children[at]; const text = cell.dataset.v ?? cell.textContent.trim(); return text === "" || text === "n/a" ? null : text !== "" && !isNaN(text) ? Number(text) : text; };
        const rows = [...body.children].map((row) => [value(row), row]).sort(([a], [b]) => {
            if (a === null || b === null) return (a === null) - (b === null);
            const order = typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b));
            return down ? -order : order;
        });
        body.append(...rows.map(([, row]) => row));
        if (button) show(count());
        all("th", head.parentElement).forEach((one) => one.removeAttribute("aria-sort"));
        head.setAttribute("aria-sort", down ? "descending" : "ascending");
        if (!button) box.scrollTop = 0;
    });
}

// ---------------------------------------------------------------- controls. One listener for all, as the page is replaced under them

const numbers = (box) => { const found = all("input", box).map((field) => Number(field.value)).sort((a, b) => a - b); return found.length > 1 ? found : found[0]; };

main.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button || button.disabled) return;
    if (button.matches("[data-close]")) return button.closest("dialog").close();
    if (button.matches("[data-drop]")) return pickIn(button.closest(".finder"), Number(button.dataset.drop), false);
    if (button.matches("[data-add], [data-remove]")) return editTable(button);
    if (!button.dataset.id) return;
    const sent = sentBy(button);
    if (sent === null) return press(button.dataset.id);
    const mark = (chosen) => all("button", chosen.parentElement).forEach((one) => one.setAttribute("aria-checked", one === chosen)), before = $("[aria-checked=true]", button.parentElement);
    if (button.closest("[role=radiogroup]") && button.getAttribute("aria-checked") !== "true") // shown at once, whatever the answer takes
        mark(button);
    press(button.dataset.id, sent).then((done) => { if (done === false && before?.isConnected) mark(before); }); // the list is still that of the one before
});

main.addEventListener("change", async ({ target }) => {
    const { id } = target.dataset;
    if (target.closest(".finder")) return;
    if (target.closest(".stDataEditor")) return editTable(target);
    if (target.closest(".range")) return press(target.closest(".range").dataset.id, numbers(target.closest(".range")));
    if (target.closest(".choices")) {
        const box = target.closest(".choices");
        return press(box.dataset.id, all("input", box).flatMap((field, at) => (field.checked ? [at] : [])));
    }
    if (!id) return;
    if (target.type === "file") {
        const chosen = target.files[0];
        if (chosen) press(id, { name: chosen.name, bytes: [...new Uint8Array(await chosen.arrayBuffer())] });
    } else if (target.type === "checkbox") press(id, target.checked);
    else if (target.type === "radio") press(id, Number(target.dataset.at));
    else if (target.type === "number") press(id, target.value === "" ? null : Number(target.value));
    else if (target.matches("select")) press(id, target.value === "" ? null : Number(target.value));
    else if (halfDate(target)) return;
    else press(id, target.value);
});

// The number beside a slider follows the finger, and the page follows once it is let go
main.addEventListener("input", ({ target }) => {
    const box = target.closest(".range");
    if (box) {
        const write = (number) => box.dataset.format.replace(/%([+-]?)(,?)(?:\.(\d+))?([dfg%])/g, (_, sign, commas, digits, kind) => (kind === "%" ? "%"
            : (sign === "+" && number >= 0 ? "+" : "") + number.toLocaleString("en-US", { useGrouping: commas === ",", minimumFractionDigits: kind === "f" ? Number(digits ?? 6) : 0, maximumFractionDigits: kind === "d" ? 0 : Number(digits ?? 6) })));
        $("output", box.parentElement).textContent = [numbers(box)].flat().map(write).join(" – ");
    } else if (target.closest(".finder")) search(target.closest(".finder"));
});

// ---------------------------------------------------------------- a long list to search in

const picks = (box) => all("[data-drop]", box).map((tag) => Number(tag.dataset.drop));

function pickIn(box, at, add = true) {
    const single = box.dataset.most === "1", now = picks(box);
    if (single) return press(box.dataset.id, add ? at : null);
    press(box.dataset.id, add ? [...now.filter((one) => one !== at), at] : now.filter((one) => one !== at));
}

async function search(box) {
    const field = $("input", box), list = $("ul", box), names = await tools.load(file(box.dataset.names)), chosen = new Set(picks(box));
    const text = field.value.trim().toLowerCase();
    const score = (name) => { const low = name.toLowerCase(); return low === text || low.startsWith(`${text},`) || low.startsWith(`${text} `) ? 0 : low.startsWith(text) ? 1 : low.includes(` ${text}`) ? 2 : low.includes(text) ? 3 : 9; };
    const found = names.map((name, at) => [text ? score(name) : 0, at, name]).filter(([order, at]) => order < 9 && !chosen.has(at)).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 40);
    list.replaceChildren(...found.map(([, at, name], place) => Object.assign(document.createElement("li"), { textContent: name, id: `${box.dataset.id}-${place}` })));
    [...list.children].forEach((line, place) => { line.dataset.pick = found[place][1]; line.setAttribute("role", "option"); });
    if (!found.length) list.append(Object.assign(document.createElement("li"), { textContent: "Nothing matches", className: "none" }));
    list.hidden = false;
    field.setAttribute("aria-expanded", "true");
}

const closeLists = (but) => all(".finder ul:not([hidden])", main).forEach((list) => { if (list.parentElement !== but) { list.hidden = true; $("input", list.parentElement).setAttribute("aria-expanded", "false"); } });
main.addEventListener("focusin", ({ target }) => { if (!quiet && target.matches(".finder input")) search(target.closest(".finder")).catch(console.error); });
document.addEventListener("pointerdown", ({ target }) => closeLists(target.closest?.(".finder")));
main.addEventListener("pointerdown", (event) => {
    const line = event.target.closest(".finder li[data-pick]");
    if (!line) return;
    event.preventDefault();
});
main.addEventListener("click", ({ target }) => {
    const line = target.closest(".finder li[data-pick]");
    if (line) { const box = line.closest(".finder"); closeLists(); $("input", box).value = ""; pickIn(box, Number(line.dataset.pick)); }
});
main.addEventListener("keydown", (event) => {
    const box = event.target.closest(".finder");
    if (!box) {
        if (event.key === "Enter" && event.target.matches("input[type=text], input[type=number]")) event.target.blur();
        return;
    }
    const lines = all("li[data-pick]", box), at = lines.findIndex((line) => line.ariaSelected === "true");
    const move = (to) => { event.preventDefault(); lines.forEach((line, place) => { line.ariaSelected = place === to; }); lines[to]?.scrollIntoView({ block: "nearest" }); event.target.setAttribute("aria-activedescendant", lines[to]?.id ?? ""); };
    if (event.key === "ArrowDown") move(Math.min(at + 1, lines.length - 1));
    else if (event.key === "ArrowUp") move(Math.max(at - 1, 0));
    else if (event.key === "Enter") (lines[at] ?? lines[0])?.click();
    else if (event.key === "Escape") closeLists();
    else if (event.key === "Backspace" && !event.target.value) $("[data-drop]:last-of-type", box)?.click();
});

// ---------------------------------------------------------------- a table to type in

function editTable(part) {
    const box = part.closest("[data-changes]"), changes = { edited_rows: {}, added_rows: [], deleted_rows: [], ...JSON.parse(box.dataset.changes) };
    if (part.matches("[data-add]")) changes.added_rows.push({});
    const shown = part.dataset.remove ?? part.dataset.row, usual = shown === undefined ? 0 : Number(shown);
    // Rows count as in the table that the page file gave, then the added ones
    const kept = all("tbody tr", box).length - changes.added_rows.length + (part.matches("[data-add]") ? 1 : 0);
    const added = usual - kept;
    let original = usual;
    for (const gone of [...changes.deleted_rows].sort((a, b) => a - b)) if (gone <= original) original += 1;
    if (part.matches("[data-remove]")) added >= 0 ? changes.added_rows.splice(added, 1) : changes.deleted_rows.push(original);
    if (part.matches("input")) {
        const value = part.type === "number" ? (part.value === "" ? null : Number(part.value)) : part.value;
        if (added >= 0) changes.added_rows[added][part.dataset.column] = value;
        else changes.edited_rows[original] = { ...changes.edited_rows[original], [part.dataset.column]: value };
    }
    press(box.dataset.id, changes);
}

// ---------------------------------------------------------------- the start

const LAST_SEEN = `offherd-seen:${page.address}`; // the visitor's own version of a page, to show at once on the next visit

const MOVED = { "smart-investors": "top-investors", "smart-money": "top-investors", "unusual-options": "options" }; // tabs of the Screener that became pages, as in app.py

// Somebody that only the search on Top Investors leads to: the page with a gap, and what goes in there (firms.py)
async function firm(key) {
    if (!/^\d+$/.test(key)) return null;
    const [whole, part] = await Promise.all([unpacked(`${site.base}/firms/page.gz`).then(JSON.parse), unpacked(`${site.base}/firms/${key}.gz`)]).catch(() => [null, null]);
    if (!whole) return null;
    ways = page.ways;
    return { html: whole.html.replace("<!--firm-->", () => part), styles: whole.styles, link: location.pathname + location.search };
}

// The chart of any stock: the page as it was built shows one of them, and only this much differs. facts comes from charts_view.py. Null for a
// symbol without prices, which Python then says
async function chartPage(symbol) {
    const { facts } = await tools.pricesOf(symbol).catch(() => ({})), next = main.cloneNode(true), box = $(`${charts} script`, next);
    if (!facts || !box) return null;
    const chart = JSON.parse(box.textContent), { labels } = chart.options, before = chart.symbol, short = (one) => labels?.[one] ?? one;
    Object.assign(chart.options, { chosen: symbol, title: short(symbol) });
    box.textContent = JSON.stringify({ ...chart, symbol }).replaceAll("</", "<\\/");
    $(".st-key-chart_facts p", next).innerHTML = facts;
    for (const link of all(".st-key-chart_links a", next)) {
        const words = $("p", link);
        link.setAttribute("href", link.getAttribute("href").replace(encodeURIComponent(before), () => encodeURIComponent(symbol)));
        words.textContent = words.textContent.replace(short(before), () => short(symbol));
    }
    ways = page.ways;
    return { html: next.innerHTML, link: location.pathname + location.search };
}

// The page of the last visit has old prices, and Python needs seconds for new ones. site.css marks what is still old as long as that takes.
// Prices don't need Python, so they come at once, also on a first visit, which gets a short list until the page is there
const OLD_PRICES = new Set(["portfolio", "watchlist"]);

async function catchUp(isLate) {
    if (!OLD_PRICES.has(page.address)) return;
    const { country } = document.documentElement.dataset, mine = (name) => JSON.parse(kept()[country === "us" ? name : `${name}-${country}`] ?? "null"), saved = mine(page.address);
    const [own, writing] = await Promise.all([import(site.homePortfolio), import(site.prices)]);
    const lots = page.address === "portfolio" ? own.openLots(saved) : [], tickers = page.address === "portfolio" ? lots.filter((lot) => !("price" in lot)).map((lot) => lot.ticker) : own.openList(saved ?? [], mine("watchlists"));
    const prices = await tools.pricesNow(tickers);
    if (isLate()) return;
    if (main.hasAttribute("data-old")) {
        if (lots.length) own.updateFacts(main, lots, prices, country);
        own.updateRows(main, lots, prices, country, writing);
        if (page.address === "watchlist" && Object.keys(prices).length) main.dataset.old = "updated"; // the rest there comes from the last close
        return;
    }
    const html = page.address === "portfolio" ? own.quickPortfolio(saved, lots, prices, country) : own.quickWatchlist(tickers, prices, country, mine("watchlists")?.open);
    if (!html) return;
    put({ html: ($(".st-key-page_tabs", main)?.outerHTML ?? "") + html, old: true });
    main.dataset.old = "quick";
    document.documentElement.removeAttribute("data-waiting");
}

async function open(lent) {
    tools = lent;
    const asked = Object.fromEntries(new URLSearchParams(location.search));
    const other = Object.keys(asked).length > 0 && !["company-worries", "share-dilution-risk", "private-loans", "industry-sales", "boss-pay", "takeovers", "realistic-growth", "what-happens-next"].includes(page.address) && !(page.address === "options" && !asked.view && !asked.strategy) && !(page.address === "strategies" && ("of" in asked || "tab" in asked)) && !(page.address === "top-investors" && "tab" in asked); // an address that has no file of its own. These read theirs themselves
    if (page.address === "screener" && (MOVED[asked.kind] || asked.investor)) {
        const { kind, ...rest } = asked;
        return location.replace(`${site.base}/${MOVED[kind] ?? "top-investors"}${Object.keys(rest).length ? `?${new URLSearchParams(rest)}` : ""}`);
    }
    if (page.address === "strategies" && asked.kind === "options") { // a tab there until December 27, 2026
        return location.replace(`${site.base}/options${asked.strategy ? `/strategy-${asked.strategy}` : "/view-strategies"}`);
    }
    if (asked.stock) { // an old or handmade link to a stock. Without this the page would show whichever company it starts with
        const { stock, ...rest } = asked;
        return location.replace(page.address === "charts" ? `${site.base}/charts?${new URLSearchParams({ ...rest, symbol: stock })}` : `${site.base}/stock/${encodeURIComponent(stock.toUpperCase())}`);
    }
    if (other) where.start = asked;
    const mine = isOwn();
    if (mine && !other) {
        const before = (() => { try { return localStorage.getItem(LAST_SEEN); } catch { return null; } })();
        if (before) put({ html: before, old: OLD_PRICES.has(page.address) });
        catchUp(() => shownAs === "python" || turn > 0).catch(console.error);
    }
    if (!mine && !other) wire();
    if (!other && !mine) history.replaceState(entryOf(main.innerHTML, location.pathname + location.search), "");
    if (other || mine) {
        busy(true);
        try {
            const symbol = page.address === "charts" && Object.keys(asked).join() === "symbol" ? asked.symbol.toUpperCase() : null;
            const ready = asked.firm ? await firm(asked.firm) : symbol ? await chartPage(symbol) : null;
            if (asked.firm && !ready) { location.replace(`${site.base}/top-investors`); return; }
            const shown = ready ?? await ask(false);
            if (shown.go) { location.replace(shown.go); return; }
            if (turn === 0) { if (!ready) ways = {}; shownAs = ready ? "ready" : "python"; put(shown); history.replaceState(entryOf(shown.html, location.pathname + location.search), ""); }
        } catch (error) {
            console.error(error);
            wire();
            const what = main.dataset.old === "" ? "The latest prices didn't load" : "Part of this page didn't load";
            if (main.hasAttribute("data-old")) main.setAttribute("data-old", "failed"); // it stays marked, but nothing newer is on its way
            say(`${what}. Check your connection, then try again.`, true);
        }
        busy(false);
    }
    document.documentElement.removeAttribute("data-waiting");
    if (early?.isConnected && turn === 0) early.click();
    if (site.follow) tools.follow(freshen);
    const closed = () => { // a menu that was left open would cover the page at the next visit
        const copy = main.cloneNode(true);
        for (const button of all('[data-testid="stPopoverButton"][aria-expanded="true"]', copy)) { button.setAttribute("aria-expanded", "false"); $('[data-testid="stPopoverBody"]', button.parentElement).hidden = true; }
        $("#emails", copy)?.remove(); // emails.js puts it back
        return copy.innerHTML;
    };
    const store = () => { try { if (isOwn() && !other && !main.hasAttribute("data-old")) localStorage.setItem(LAST_SEEN, closed() + ($("#more-styles") ? `<style>${$("#more-styles").textContent}</style>` : "")); } catch { /* it's only for speed */ } };
    if (page.personal.length) {
        addEventListener("pagehide", store);
        document.addEventListener("visibilitychange", () => { if (document.hidden) store(); }); // an iPhone closes a page in the background without a word
    }
    // Python takes seconds to come, so it comes before somebody needs it: by itself on a computer, and on a phone, where 18 MB
    // are more, on a page made for typing or at the first touch of a control. A page with ready answers only needs it if they don't come
    if ($("[data-answers]", main)) return;
    const start = () => startPython();
    main.addEventListener("pointerdown", ({ target }) => { if (target.closest("[data-id]")) start(); }, { once: true });
    main.addEventListener("focusin", ({ target }) => { if (target.closest("[data-id]")) start(); }, { once: true });
    if (page.address !== "charts" && !navigator.connection?.saveData && (matchMedia("(pointer: fine)").matches || $("[data-id]:is(input, textarea, .finder, .range)", main))) setTimeout(start, READY_AFTER);
}

export default open;
