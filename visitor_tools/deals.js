// Companies Being Bought as a tool: Big Picture, Offers and Past Deals. The page before it, in takeovers_view.py, stays at ?old=1.
// visitor_tools/offers.js starts it. The figures come from deals_view.py, and what is chosen stands in the address.
const STYLES = "/* deals.css */"; // put in by deals_view.py
const TABS = [["big", "Big Picture"], ["offers", "Offers"], ["past", "Past Deals"]];
const FIELDS = ["name", "buyer", "kind", "start", "end", "days", "cash", "pays", "premium", "why", "note", "winner", "first", "last", "logo", "known"]; // a past deal, as build_past_takeovers.py writes it
const WIDE = 0.1, ABOVE = -0.03, SAME = 0.00055; // as in takeovers.py
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const KINDS = [["Finished", "near"], ["Better Offer Won", "over"], ["Failed", "fail"]], FAILED = 2;
const BIN = 30, BINS = 25, MORE = 60, NEXT = 8, TILES = 12, CANDLES = 46, IN_VIEW = 24;
const ORDERS = [["size", "Largest", () => 0], ["gap", "Widest Gap", (a, b) => b.gap - a.gap], ["date", "Next Date", (a, b) => (a.stepDay ?? "9").localeCompare(b.stepDay ?? "9")], ["name", "Name", (a, b) => a.name.localeCompare(b.name)]];
const FILTERS = [["all", "All", () => true], ["wide", "Far Below", (one) => kindOf(one) === "wide"], ["over", "Above", (one) => kindOf(one) === "over"], ["vote", "Owners Vote", (one) => one.stage === "vote"], ["regulators", "Need Approval", (one) => one.stage === "regulators"], ["closing", "Finishing", (one) => one.stage === "closing"], ["shares", "Paid in Shares", (one) => one.ratio]];
const PAST_ORDERS = [["new", "Newest", (a, b) => b.end.localeCompare(a.end)], ["long", "Took Longest", (a, b) => b.days - a.days], ["short", "Fastest", (a, b) => a.days - b.days], ["premium", "Most Above Old Price", (a, b) => (b.premium ?? -999) - (a.premium ?? -999)]];
const PAST_FILTERS = [["known", "Well Known", (one) => one.known], ["all", "All", () => true], ["done", "Finished", (one) => one.kind === 0], ["failed", "Failed", (one) => one.kind === FAILED], ["better", "Better Offer Won", (one) => one.kind === 1], ["year", "Open Over a Year", (one) => one.days >= 365]];
const REASONS = [["law", "Stopped by Regulators or Courts", 0], ["owners", "Stopped by Owners", 1], ["money", "Money or a Crisis", 2], ["other", "Other Reasons", 3]];
const SEC = "https://www.sec.gov/Archives/edgar/data/";

// ---------------------------------------------------------------- rules and words, which the tests read too
const kindOf = (one) => (one.gap >= WIDE ? "wide" : one.gap <= ABOVE ? "over" : "near");
const safe = (text) => String(text ?? "").replace(/[&<>"']/g, (sign) => `&#${sign.charCodeAt(0)};`);
const curly = (text) => String(text ?? "").replace(/(\p{L})'/gu, "$1’");
const dollars = (value) => `$${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, short = (value) => (value >= 100 ? `$${Math.round(value).toLocaleString("en-US")}` : dollars(value));
const percent = (value, digits = 1) => { const size = Math.abs(value * 100).toFixed(digits); return `${+size === 0 ? "" : value > 0 ? "+" : "−"}${size}%`; };
const number = (value) => value.toLocaleString("en-US"), date = (text, year) => `${MONTHS[text.slice(5, 7) - 1]} ${+text.slice(8, 10)}${year ? `, ${text.slice(0, 4)}` : ""}`;
const first = (name) => (name === "onsemi" ? name : name[0].toUpperCase() + name.slice(1)), many = (name) => / and /.test(name), whose = (name) => `${name}${name.endsWith("s") ? "’" : "’s"}`;
const sentence = (text) => (text ? `${curly(text).replace(/\.$/, "")}. ` : "");
const loss = (one) => (one.before && !one.ratio && one.before < one.price ? one.before / one.price - 1 : null); // the way back to the price before the news. Shares move with the buyer's, so there nobody can say
const long = (days) => (days < 60 ? `${days} days` : days < 365 ? `${Math.round(days / 30.4)} months` : `${(days / 365).toFixed(1).replace(".0", "")} ${days / 365 < 1.05 ? "year" : "years"}`);
const opening = (all) => { const wide = all.filter((one) => kindOf(one) === "wide").sort((a, b) => b.gap - a.gap), over = all.filter((one) => kindOf(one) === "over").sort((a, b) => a.gap - b.gap); return wide[0] ?? over[0] ?? all[0]; }; // the offer that says the most
const meaning = (one) => ({
    wide: "Investors seem to doubt it.", near: "The price is close, so investors seem to expect it to happen.",
    over: /\b(propos|another offer|second offer|higher offer|better offer)/i.test(one.note) ? "Some investors seem to expect more." : one.extra ? "Some may be counting on the extra payment." : "Why the price is higher isn’t clear.",
})[kindOf(one)];
const offered = (one) => `${first(one.buyer)} ${one.ratio && !one.cash ? "pays" : many(one.buyer) ? "offer" : "offers"} ${short(one.worth)}.`;
const paid = ({ cash, pays }) => { // a past deal's price: dollars, shares of the buyer, [shares, "and" or "or"], or words
    if (Array.isArray(pays)) return `${dollars(cash)} ${pays[1] === "or" ? "or" : "and"} ${pays[0]} shares of the buyer`;
    if (typeof pays === "string") return pays;
    return cash && pays ? `${dollars(cash)} and ${pays} shares of the buyer` : cash ? `${dollars(cash)} in cash` : pays ? `${pays} shares of the buyer` : "";
};
const slug = (one) => `${one.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}-${one.start}`;
const oneIn = (failed, open) => `1 in ${Math.round(open / failed)}`;

export default function ({ place, mine }) {
    const host = document.createElement("div"), root = host.attachShadow({ mode: "open" }), page = place.closest("#page") ?? place.parentElement;
    host.className = "deals";
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><h1>Companies Being Bought</h1><span class="free">BullArrow Pro · Free for Now</span><nav aria-label="Parts of Companies Being Bought">${TABS.map(([key, name]) => `<button data-tab="${key}">${name}</button>`).join("")}</nav><span class="until"></span></header><main id="w"><p class="empty">Loading the offers …</p></main></div>`;
    page.prepend(host);
    const begin = () => tool(place.dataset, host, root, mine).catch((error) => {
        console.error(error);
        root.querySelector("#w").innerHTML = '<p class="empty">The offers didn’t load. Check your connection. <button class="link">Try Again</button></p>';
        root.querySelector("#w button").onclick = begin;
    });
    return begin();
}

async function tool(files, host, root, mine) {
    const $ = (what, from = root) => from.querySelector(what), all = (what, from = root) => [...from.querySelectorAll(what)];
    const site = files.file.split(/\/(?:live\/)?assets\//)[0], phone = () => innerWidth < 900, here = location.pathname, box = $("#w");
    const load = async (address) => { const answer = await fetch(address); if (!answer.ok) throw new Error(`${address}: ${answer.status}`); return answer.json(); };
    const on = (target, name, run, more) => { const listen = (event) => (host.isConnected ? run(event) : target.removeEventListener(name, listen, more)); target.addEventListener(name, listen, more); }; // ends with the page
    const { offers, ended, day, past: PAST } = await load(files.file), at = new Map(offers.map((one) => [one.ticker, one])), own = new Set(mine.filter((ticker) => at.has(ticker)));
    const today = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10), closed = date(day, true);
    if (!PAST) $('[data-tab="past"]').remove();
    let deals = null; // read once Past Deals opens
    const readPast = async () => {
        if (deals) return;
        const sent = await load(files.past), rows = sent.deals.map((row) => Object.fromEntries(FIELDS.map((field, place) => [field, row[place]]))), bins = Array.from({ length: BINS }, () => [0, 0]);
        for (const one of rows) { one.id = slug(one); bins[binOf(one)][one.kind === FAILED ? 1 : 0]++; }
        deals = { rows, why: sent.why, bins, of: new Map(rows.map((one) => [one.id, one])), usual: sent.usual, failed: rows.filter((one) => one.kind === FAILED) };
    };
    const binOf = (one) => Math.min(BINS - 1, Math.floor(one.days / BIN));

    // ---------------------------------------------------------------- what is open stands in the address
    const F = { offers: { ask: "", kind: "all", sort: "size" }, past: { ask: "", kind: "known", sort: "new", shown: MORE }, pick: opening(offers)?.ticker, whole: false };
    function place() {
        const asked = new URLSearchParams(location.search), offer = (asked.get("offer") ?? "").toUpperCase(), deal = PAST ? asked.get("deal") ?? "" : "", view = asked.get("view");
        return { offer: at.has(offer) ? offer : "", deal, full: view === "table", tab: deal || view === "past" && PAST ? "past" : at.has(offer) || view === "offers" || view === "table" ? "offers" : "big" };
    }
    const link = (wanted) => { const asked = new URLSearchParams(wanted).toString(); return asked ? `?${asked}` : ""; }, goes = (wanted) => `data-go="${safe(link(wanted))}"`;
    let S = place(), turn = 0;
    function go(address) {
        if (address !== location.search) {
            history.replaceState({ ...history.state, deals: true, at: scrollY }, "");
            history.pushState({ ...history.state, at: 0 }, "", here + address);
        }
        S = place();
        draw();
        if (phone()) scrollTo(0, 0);
    }
    on(window, "popstate", (event) => {
        if (!event.state?.deals || location.pathname !== here) return; // page.js draws the page that was there
        event.stopImmediatePropagation();
        S = place();
        draw().then(() => phone() && scrollTo(0, event.state.at ?? 0));
    }, true);

    // ---------------------------------------------------------------- small pieces
    const logo = (ticker, name) => `<i class="lg" data-letter="${safe(first(name.replace(/^(a|an|the) /i, ""))[0])}">${ticker ? `<img src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt="" loading="lazy">` : ""}</i>`;
    on(root, "error", ({ target }) => { if (target.matches?.(".lg img")) target.remove(); }, true); // the letter below it shows
    on(root, "load", ({ target }) => target.classList?.add("in-place"), true); // and until then too
    const yours = (one) => (own.has(one.ticker) ? '<u class="tag own">Yours</u> ' : "");
    const owned = (rows) => [...rows].sort((a, b) => own.has(b.ticker) - own.has(a.ticker));
    const hit = (one, asked) => !asked || `${one.name} ${one.ticker ?? ""} ${one.buyer}`.toLowerCase().includes(asked.trim().toLowerCase());
    const old = (one) => `${one.about ? "About " : ""}${dollars(one.before)}`;

    function candles(one, small) { // closing prices as candles, with what owners would get as a line from the agreement on
        const W = small ? 416 : phone() ? 360 : 640, H = small ? 215 : phone() ? 180 : 244, { prices, gets } = one, count = prices.length, each = Math.max(1, Math.ceil(count / CANDLES));
        const known = [...prices, ...gets.filter((value) => value !== null), ...(one.before ? [one.before] : [])], low = Math.min(...known), high = Math.max(...known), free = (high - low) * 0.06 || 1;
        const y = (value) => 10 + (high + free - value) / (high - low + 2 * free) * (H - (small ? 16 : 36)), wide = small ? W : W - 58, x = (spot) => (spot + 0.5) / count * wide;
        let drawn = small ? "" : [0, 0.5, 1].map((part) => { const value = low + (high - low) * part; return `<path class="grid" d="M0 ${y(value)}H${wide}"/><text x="${W}" y="${y(value) + 4}" text-anchor="end">${high < 20 ? dollars(value) : `$${Math.round(value)}`}</text>`; }).join("");
        for (let spot = 0; spot < count; spot += each) {
            const part = prices.slice(Math.max(0, spot - 1), spot + each), [from, to] = [part[0], part.at(-1)], middle = x(Math.min(spot + (each - 1) / 2, count - 1)), body = Math.max(wide / count * each * 0.6, 1.5), top = y(Math.max(from, to));
            drawn += `<g class="${to >= from ? "rose" : "fell"}"><path d="M${middle} ${y(Math.max(...part))}V${y(Math.min(...part))}"/><rect x="${middle - body / 2}" y="${top}" width="${body}" height="${Math.max(y(Math.min(from, to)) - top, 1.2)}"/></g>`;
        }
        const line = gets.map((value, spot) => (value === null ? null : [x(spot), y(value)])).filter(Boolean).filter((_, spot, every) => spot % each === 0 || spot === every.length - 1);
        if (line.length) drawn += `<path class="offer" d="M${line.map((spot) => spot.map((value) => value.toFixed(1)).join(" ")).join("L")}"/>`;
        if (one.before && !small) drawn += `<path class="old" d="M0 ${y(one.before)}H${wide}"/>`;
        return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Price of ${safe(one.name)} since ${date(one.from, true)}, with the offer as a line">${drawn}${small ? "" : `<text x="0" y="${H - 4}">${date(one.from, true)}</text><text x="${wide}" y="${H - 4}" text-anchor="end">${closed}</text>`}</svg>`;
    }

    // ---------------------------------------------------------------- Big Picture
    const near = offers.filter((one) => kindOf(one) === "near"), wide = offers.filter((one) => kindOf(one) === "wide").sort((a, b) => b.gap - a.gap), over = offers.filter((one) => kindOf(one) === "over").sort((a, b) => a.gap - b.gap);
    const shares = offers.filter((one) => one.ratio), moved = shares.filter((one) => one.then).map((one) => ({ ...one, moved: one.worth / one.then - 1 })).sort((a, b) => a.moved - b.moved), shrank = moved.filter((one) => one.moved < 0).length;
    function picked() {
        const one = at.get(F.pick), kind = kindOf(one), was = one.before && one.before >= one.price;
        return `<div class="pair">${logo(one.ticker, one.name)}<em>could be bought by</em>${logo(one.logo, one.buyer)}</div>
            <h2>${one.headline ? safe(curly(one.headline)) : safe(`${offered(one)} ${one.name} Costs ${short(one.price)}.`.replace(/ (pays|offers?) /, (word) => ` ${first(word.trim())} `))}</h2>
            <p>${one.headline ? safe(`${offered(one)} A share costs ${short(one.price)}. `) : ""}${meaning(one)}</p>
            <div class="mini"><div class="key k2"><span>Price since ${date(one.from, true)}</span><span><i></i>What owners would get</span></div>${candles(one, true)}</div>
            <div class="two"><div><small>If It Fails</small><b>${one.before ? old(one) : "Nobody knows"}</b><span>${!one.before ? "We know no price from before the news" : was ? "The price before the news was higher. Only a guide" : "The price before the news. Only a guide"}</span></div>
            <div><small>If It Goes Through</small><b>${dollars(one.worth)}</b><span>${one.ratio ? `${one.cash ? "Cash and" : "Paid in"} shares of the buyer, at today’s price` : "In cash, when it finishes"}</span></div></div>
            <button class="bt k" ${goes({ offer: one.ticker })}>See the Full Offer</button>`;
    }
    function zone(kind, rows, name, words) {
        if (!rows.length) return "";
        const dots = rows.map((one, spot) => `<button class="dot ${spot < 8 ? "L" : spot > 35 ? "S" : ""}" data-pick="${safe(one.ticker)}" aria-pressed="${one.ticker === F.pick}" aria-label="${safe(one.name)}${own.has(one.ticker) ? ", on your lists" : ""}" title="${safe(`${one.name}, by ${one.buyer}`)}">${logo(one.ticker, one.name)}<em>${safe(one.ticker)}${own.has(one.ticker) ? " ★" : ""}</em></button>`).join("");
        return `<div class="zone ${kind}${F.whole ? " whole" : ""}"><header><b>${rows.length}</b><span>${name}</span><small>${words}</small></header><div class="dots">${dots}</div>${kind === "near" && rows.length > IN_VIEW ? `<button class="bt all" data-whole>Show All ${rows.length}</button>` : ""}</div>`;
    }
    const nextWord = (one) => (/^both votes/i.test(one.step) ? "Both Vote" : /^vote/i.test(one.step) ? "Owners Vote" : /^closing/i.test(one.step) ? "Due to Finish" : /^last day/i.test(one.step) ? "Last Day" : /^hearing/i.test(one.step) ? "Hearing" : first(one.step));
    function big() {
        const next = offers.filter((one) => one.stepDay && one.stepDay >= today).sort((a, b) => a.stepDay.localeCompare(b.stepDay)).slice(0, NEXT), last = PAST?.waits.at(-1);
        const shownOwn = offers.filter((one) => own.has(one.ticker));
        const tiles = moved.length > TILES ? [...moved.slice(0, TILES - 2), ...moved.slice(-2)] : moved, left = shares.length - moved.length;
        return `<section class="hero"><div class="case ${kindOf(at.get(F.pick))}" aria-live="polite">${picked()}</div><div class="field">
            <div class="fh"><div><h2>${offers.length} Companies Have an Offer. Press One.</h2><small>${shownOwn.length ? `★ On your lists: ${shownOwn.map((one) => `<button class="link" data-pick="${safe(one.ticker)}">${safe(one.name)}</button>`).join(", ")}` : "Larger logo, larger company."}</small></div><input class="in" data-ask="find" placeholder="Is yours on the list?" aria-label="Find a company"></div>
            <div class="zones${wide.length && over.length ? "" : " less"}">${zone("wide", wide, "Far Below", "By 10% or more. Investors doubt")}${zone("near", near, "Price Close to the Offer", "Investors seem to expect it")}${zone("over", over, "Above", "By 3% or more. Price beats the offer")}</div></div></section>
        <section class="duo">${PAST ? `<div class="card wait"><div class="num">${oneIn(last[1], last[2])}</div><h2>Past Deals Open for a Year Later Failed</h2><p class="sub">The longer a deal had been open, the more often it failed in the end. That is the past, not a forecast.</p>
            <div class="bars">${PAST.waits.map(([months, failed, open]) => `<div><b>${Math.round(failed / open * 100)}%</b><i style="height: ${(failed / open * 360).toFixed(0)}px"></i><span>${months === 0 ? "Start" : months === 12 ? "1 year" : `${months} months`}<br>${failed} of ${number(open)}</span></div>`).join("")}</div>
            <p class="sm">${number(PAST.total)} deals of ${PAST.years.join(" to ")}. Each bar counts the deals still open then. Offers dropped early are missing, so the true share is higher.</p><button class="bt" data-year>See Past Deals</button></div>` : ""}
            <div class="card"><h2>What Happens Next</h2><div class="days">${next.map((one) => `<button ${goes({ offer: one.ticker })}><span class="dt">${date(one.stepDay)}</span>${logo(one.ticker, one.name)}<span>${safe(one.name)}</span><span class="tag">${safe(nextWord(one))}</span></button>`).join("") || '<p class="sub">No open offer has a day set right now.</p>'}</div></div></section>
        ${moved.length ? `<section class="card pay"><div><div class="num">${shrank} of ${moved.length}</div><h2>Offers Paid in Shares Shrank</h2><p>These buyers pay partly or only with their own shares. When those fall, so does the offer.${left ? ` ${left === 1 ? "One older offer isn’t" : `${first(["", "", "two", "three", "four", "five"][left] ?? String(left))} older offers aren’t`} counted.` : ""}</p><button class="bt" data-shares>See All ${shares.length} in a Table</button></div>
            <div class="tiles">${tiles.map((one, spot) => `<button class="tile ${one.moved > 0 ? "up" : one.moved < -0.25 ? "d3" : one.moved < -0.13 ? "d2" : "d1"}${spot > 5 && spot < TILES - 2 ? " xs" : ""}" ${goes({ offer: one.ticker })}>${logo(one.ticker, one.name)}<b>${percent(one.moved, 0)}</b><span>${safe(one.name)}</span><span>${short(one.then)} to ${short(one.worth)}</span></button>`).join("")}</div></section>` : ""}
        <p class="end">An offer isn’t a promise: governments can say no, owners can vote no, buyers can leave. If it fails, nobody knows where the price will land. “If it fails” shows the last price before the first news of an offer. Share offers are compared with the day before the agreement. ${offers.length} offers whose terms we read in SEC filings, so some are missing. Closing prices of ${closed}. BullArrow is for information and learning only. It is not investment advice.</p>`;
    }

    // ---------------------------------------------------------------- Offers
    const chosen = () => { const { ask, kind, sort } = F.offers; return owned(offers.filter((one) => (ask || FILTERS.find(([key]) => key === kind)?.[2](one)) && hit(one, ask)).sort(ORDERS.find(([key]) => key === sort)[2])); };
    const pills = (key, rows, now) => `<div class="pl">${rows.map(([name, words, count]) => `<button data-pill="${key}" data-value="${name}" aria-pressed="${name === now}">${words} ${number(count)}</button>`).join("")}</div>`;
    const sorts = (key, orders) => `<label>Sort by <select data-sort="${key}" aria-label="Sort by">${orders.map(([name, words]) => `<option value="${name}"${F[key].sort === name ? " selected" : ""}>${words}</option>`).join("")}</select></label>`;
    const field = (key, words) => `<input class="in" data-ask="${key}" value="${safe(F[key].ask)}" placeholder="${words}" aria-label="${words}">`;
    function offerBar() {
        return `${field("offers", "Company, buyer or ticker")}${pills("offers", [...FILTERS.map(([key, name, test]) => [key, name, offers.filter(test).length]).filter(([key, , count]) => key === "all" || count), ...(ended.length ? [["ended", "Ended", ended.length]] : [])], F.offers.ask ? "" : F.offers.kind)}
            <div class="sr">${F.offers.kind === "ended" && !F.offers.ask ? "<span>Of the last 45 days</span>" : sorts("offers", ORDERS)}${F.offers.kind === "ended" && !F.offers.ask ? "" : `<button class="link" ${goes(S.full ? { view: "offers" } : { view: "table" })}>${S.full ? "Back to List" : "Full Table"}</button>`}</div>`;
    }
    function offerRows() {
        if (F.offers.kind === "ended" && !F.offers.ask) return ended.map((one) => `<a class="it" href="${safe(one.url)}" target="_blank" rel="noopener">${logo(one.ticker, one.name)}<span><b>${safe(one.name)}</b><small>${one.done ? "Bought by" : "Not bought by"} ${safe(one.buyer)}</small></span><span class="r"><b class="${one.done ? "gn" : "rd"}">${one.done ? "Finished" : "Failed"}</b><small>${date(one.day)}</small></span></a>`).join("");
        return chosen().map((one) => {
            const kind = kindOf(one), tag = kind === "wide" ? '<u class="tag wide">Far below</u> ' : kind === "over" ? '<u class="tag over">Above</u> ' : "";
            return `<button class="it" ${goes({ offer: one.ticker })} aria-current="${one.ticker === shown()}">${logo(one.ticker, one.name)}<span><b>${safe(one.name)}</b><small>${yours(one)}${tag}${F.offers.sort === "date" && one.stepDay ? `${date(one.stepDay)}, ${safe(one.step.toLowerCase())}` : `by ${safe(one.buyer)}`}</small></span><span class="r"><span><em>Offer</em> <b>${dollars(one.worth)}</b></span><small>Price ${dollars(one.price)}</small></span></button>`;
        }).join("") || '<p class="empty">No open offer for this name. We only list offers whose terms we read in an SEC filing.</p>';
    }
    function offerTable() {
        const back = (one) => (!one.before ? "Unknown" : `<b>${old(one)}</b><small>${loss(one) !== null ? percent(loss(one), 0) : one.before >= one.price ? "was higher" : "only a guide"}</small>`);
        return `<table><thead><tr><th>Company</th><th>Offer per Share</th><th>Price, ${date(day)}</th><th>If It<br>Fails</th><th>If It Goes<br>Through</th><th>Since<br>Agreed</th><th class="tx">Waiting For</th><th class="tx">Expected Finish</th></tr></thead><tbody>${chosen().map((one) => `<tr><td><button ${goes({ offer: one.ticker })}>${safe(one.name)}</button><small>${yours(one)}by ${safe(one.buyer)}</small></td><td><b>${dollars(one.worth)}</b><small>${one.ratio ? `${one.ratio} ${safe(one.pays)}${one.cash ? ` + ${dollars(one.cash)}` : ""}` : "cash"}</small></td><td>${dollars(one.price)}</td><td>${back(one)}</td><td><span class="tag ${kindOf(one) === "near" ? "" : kindOf(one)}">${percent(one.gap)}</span></td><td>${one.then ? percent(one.worth / one.then - 1, 0) : "–"}</td><td class="tx">${safe(one.step)}${one.stepDay ? ` ${date(one.stepDay)}` : ""}</td><td class="tx">${safe(one.expected) || "No date given"}</td></tr>`).join("")}</tbody></table>
            <p class="sm">“If It Fails” is the last price before the first news. It is only a guide, most of all where shares are paid, as those move with the buyer’s. “Since Agreed” is how far an offer paid in shares has moved.</p>`;
    }
    const shown = () => S.offer || F.pick;
    function offer() {
        const one = at.get(shown()), less = one.worth - one.price, back = loss(one), now = one.stage === "vote" && !one.voted ? 1 : one.stage === "closing" ? 3 : 2, due = one.stepDay && one.stepDay < today;
        const when = one.stepDay ? `${due ? "Was due " : ""}${date(one.stepDay)}` : "", steps = [["Agreed", date(one.signed, true)], ["Owners Vote", one.voted || now > 1 ? "Done" : when || "No day yet"], ["Approval", now === 1 ? "Later" : now === 3 ? "Done" : /sued|court/i.test(one.step) ? "In court" : when || "Waiting"], ["Finish", now === 3 && when ? when : one.expected || "No date given"]];
        return [`<button class="back" data-back="offers">‹ All Offers</button><div class="hd">${logo(one.ticker, one.name)}<div><h2>${safe(one.name)}</h2><small>${yours(one)}${safe(one.ticker)}, could be bought by ${safe(one.buyer)}</small></div><a class="bt" href="${site}/stock/${encodeURIComponent(one.ticker)}">Open ${safe(one.ticker)}</a></div>
            <p class="ans">${Math.abs(less) < 0.005 ? "The price is the same as the offer." : `A share costs ${dollars(Math.abs(less))} ${less > 0 ? "less" : "more"} than the offer.`} ${safe(sentence(one.note))}</p>
            <div class="kp k3"><div><small>Price Now</small><b>${dollars(one.price)}</b><small>${closed}</small></div><div><small>If It Fails</small><b>${one.before ? dollars(one.before) : "Unknown"}</b><small>${!one.before ? "old price not known" : back !== null ? `${one.about ? "about " : ""}${percent(back, 0)}, a guide` : one.before >= one.price ? "old price, was higher" : "old price, only a guide"}</small></div><div><small>If It Goes Through</small><b>${dollars(one.worth)}</b><small>${one.ratio ? "at the buyer’s price today" : `${percent(one.gap)}, in cash`}</small></div></div>
            <div class="ch"><h3>Price and Offer</h3><div class="key"><span><i></i>What owners would get</span>${one.before ? '<span><i class="dash"></i>Before the offer</span>' : ""}</div>${candles(one)}</div>
            <div class="steps">${steps.map(([name, words], spot) => `<div class="${spot < now ? "ok" : spot === now ? "now" : ""}">${name}<small>${safe(words)}</small></div>`).join("")}</div>`,
        `<h3>How We Get ${dollars(one.worth)}</h3><dl>${one.cash ? `<dt>Cash</dt><dd>${dollars(one.cash)}</dd>` : ""}${one.ratio ? `<dt>${one.ratio} ${safe(one.pays)} shares at ${dollars(one.paysPrice)}</dt><dd>${dollars(one.ratio * one.paysPrice)}</dd>` : ""}<dt class="tot">One share gets</dt><dd class="tot">${dollars(one.worth)}</dd></dl>${one.extra ? `<p>${safe(curly(one.extra))}</p>` : ""}
            ${one.then ? `<h3>The Offer Moves</h3><dl><dt>Day before the agreement</dt><dd>${dollars(one.then)}</dd><dt>Now</dt><dd>${dollars(one.worth)}</dd><dt>Change</dt><dd class="${one.worth < one.then ? "rd" : "gn"}">${percent(one.worth / one.then - 1)}</dd></dl>` : ""}
            <h3>The Old Price</h3><p>${one.before ? `${old(one)}${one.beforeDay ? ` on ${date(one.beforeDay, true)}` : ""}. ${safe(sentence(one.beforeWhy))}${one.ratio ? "These shares also move with the buyer’s, so nobody can say what a failure would cost." : "Only a guide: nobody knows where the price lands if the offer fails."}` : safe(sentence(one.beforeWhy)) || "Our prices start after this agreement, so we leave it blank."}</p>
            <h3>Check It Yourself</h3><p>Terms read on ${date(one.read, true)}.</p><a class="bt" href="${safe(one.url)}" target="_blank" rel="noopener">Open the SEC Filing ↗</a> <a class="bt low" href="${site}/stock/${encodeURIComponent(one.ticker)}">Open ${safe(one.ticker)}</a>`];
    }

    // ---------------------------------------------------------------- Past Deals
    function pastRows() {
        const { ask, kind, sort } = F.past, test = PAST_FILTERS.find(([key]) => key === kind)?.[2] ?? ((one) => one.kind === FAILED && one.why === REASONS.find(([key]) => key === kind)[2]);
        return deals.rows.filter((one) => (ask.trim() ? hit({ ...one, ticker: "" }, ask) : test(one))).sort(PAST_ORDERS.find(([key]) => key === sort)[2]);
    }
    function pastBar() {
        const { kind, ask } = F.past, inside = kind === "failed" || REASONS.some(([key]) => key === kind);
        return `${field("past", `Search ${number(PAST.total)} past deals`)}${pills("past", PAST_FILTERS.map(([key, name, test]) => [key, name, deals.rows.filter(test).length]), ask ? "" : kind)}${inside && !ask ? pills("past", REASONS.map(([key, name, why]) => [key, name, deals.failed.filter((one) => one.why === why).length]), kind) : ""}
            <div class="sr">${sorts("past", PAST_ORDERS)}<span>${number(pastRows().length)} ${pastRows().length === 1 ? "deal" : "deals"}</span></div>`;
    }
    const open = () => deals.of.get(S.deal) ?? deals.rows.find((one) => one.name.startsWith("Albertsons")) ?? deals.rows[0];
    function pastList() {
        const rows = pastRows(), now = open();
        return rows.slice(0, F.past.shown).map((one) => `<button class="it" ${goes({ deal: one.id })} aria-current="${one === now}">${logo("", one.name)}<span><b>${safe(one.name)}</b><small>by ${safe(one.buyer)}</small></span><span class="r"><span class="tag ${KINDS[one.kind][1]}">${one.kind === 1 ? "Better offer" : KINDS[one.kind][0]}</span><small>${one.end.slice(0, 4)}, took ${long(one.days)}</small></span></button>`).join("")
            + (rows.length > F.past.shown ? `<button class="bt more" data-more>Show More of ${number(rows.length)}</button>` : "") || '<p class="empty">No past deal for this name. Offers dropped before papers reached the owners are missing.</p>';
    }
    function days(one) {
        const W = phone() ? 360 : 640, H = phone() ? 190 : 236, each = W / BINS, most = Math.max(...deals.bins.map(([done, failed]) => done + failed)), tall = (count) => count / most * (H - 58), its = binOf(one), middle = (its + 0.5) * each, side = middle > W * 0.75 ? "end" : middle < W * 0.2 ? "start" : "middle";
        const bars = deals.bins.map(([done, failed], spot) => { const low = tall(done), high = failed ? Math.max(tall(failed), 2) : 0, x = spot * each + 1.5, on = spot === its ? " on" : ""; return `<rect class="done${on}" x="${x}" y="${H - 24 - low}" width="${each - 3}" height="${low}" rx="2"/>${failed ? `<rect class="lost${on}" x="${x}" y="${H - 25 - low - high}" width="${each - 3}" height="${high}" rx="1.5"/>` : ""}`; }).join("");
        const top = H - 32 - tall(deals.bins[its][0] + deals.bins[its][1]), marks = [[0, "0"], [182, "6 months"], [365, "1 year"], ...(W > 500 ? [[547, "18 months"]] : []), [720, "2 years +"]];
        return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="How long past deals took. This one: ${number(one.days)} days">${bars}<path class="here" d="M${middle} ${top}V${Math.max(top - 16, 20)}"/><text class="here" x="${side === "end" ? middle + each / 2 : side === "start" ? middle - each / 2 : middle}" y="${Math.max(top - 22, 13)}" text-anchor="${side}">This one: ${number(one.days)} days</text>${marks.map(([days, words]) => `<text x="${Math.min(days / BIN * each, W)}" y="${H - 6}" text-anchor="${days === 0 ? "start" : days > 700 ? "end" : "middle"}">${words}</text>`).join("")}</svg>`;
    }
    function deal() {
        const one = open(), { kind } = one, { usual } = deals, [name, tone] = KINDS[kind], slower = deals.rows.filter((other) => other.days >= one.days).length, wait = [...PAST.waits].reverse().find(([months]) => one.days >= months * 30.4);
        const said = one.note ? curly(one.note) : kind === 0 ? `It took ${number(one.days)} days. ${one.days > usual * 1.15 ? "Longer than usual." : one.days < usual * 0.85 ? "Faster than usual." : "About as long as usual."}` : kind === 1 && one.winner ? `${one.winner} paid more.` : "";
        const alike = kind === FAILED && one.why !== null ? deals.failed.filter((other) => other.why === one.why).length : 0;
        return [`<button class="back" data-back="past">‹ All Past Deals</button><div class="hd">${logo("", one.name)}<div><h2>${safe(one.name)}</h2><small>${kind === 0 ? "was bought by" : "was to be bought by"} ${safe(one.buyer)}</small></div>${one.logo ? `<span class="bl">${logo(one.logo, one.buyer)}</span>` : ""}</div>
            <p class="ans"><span class="tag ${tone}">${name}</span> ${safe(said)}</p>
            <div class="kp"><div><small>Agreed</small><b>${date(one.start, true)}</b></div><div><small>${kind === 0 ? "Finished" : "Ended"}</small><b>${date(one.end, true)}</b></div><div><small>Took</small><b>${number(one.days)} days</b><small>usual: ${usual}</small></div><div><small>Above the Old Price</small><b>${one.premium === null ? "Not given" : `${one.premium < 0 ? "−" : "+"}${Math.abs(Math.round(one.premium))}%`}</b>${one.premium === null ? "" : "<small>in the paper to owners</small>"}</div></div>
            <div class="ch"><h3>How Long Deals Take</h3><div class="key"><span><i class="sq near"></i>Finished or a better offer won</span><span><i class="sq fail"></i>Failed</span></div>${days(one)}<p class="sm">${slower < 100 ? "Only " : ""}${number(slower)} of ${number(PAST.total)} deals took this long or longer. ${wait[0] ? `Of the ${number(wait[2])} still open after ${wait[0] === 12 ? "a year" : `${wait[0]} months`}, ${wait[1]} failed.` : `Of all of them, ${deals.failed.length} failed.`} Each bar is 30 days.</p></div>`,
        `${paid(one) ? `<h3>What Owners Were Offered</h3><p>${safe(paid(one))} for each share.</p>` : ""}${kind === 1 && one.winner ? `<h3>Who Won</h3><p>${safe(one.winner)}</p>` : ""}${alike ? `<h3>Why It Failed</h3><p>${safe(deals.why[one.why])}. ${alike} of the ${deals.failed.length} that failed ended this way.</p>` : ""}
            ${one.first || one.last ? `<h3>Check It Yourself</h3>${one.first ? `<a class="bt" href="${SEC}${safe(one.first)}" target="_blank" rel="noopener">The Paper to Owners ↗</a> ` : ""}${one.last ? `<a class="bt" href="${SEC}${safe(one.last)}" target="_blank" rel="noopener">How It Ended ↗</a>` : ""}` : ""}
            <h3>What Is Missing</h3><p>Offers dropped before papers reached the owners aren’t here, so more fail than this list shows. Blank-check companies are left out. Past deals don’t say what an open one will do.</p>`];
    }

    // ---------------------------------------------------------------- drawing
    function put(where, html) { // only what changed, so that a list keeps its place and a field its text
        if (!where || where.was === html) return;
        const held = root.activeElement, asks = held && where.contains(held) ? held.dataset.ask : null, caret = asks ? held.selectionStart : 0;
        where.was = html;
        where.innerHTML = html;
        if (asks) { const again = $(`[data-ask="${asks}"]`, where); again?.focus(); again?.setSelectionRange(caret, caret); }
    }
    function frame(kind, html) { if (box.dataset.kind !== kind) { box.dataset.kind = kind; box.innerHTML = html; } }
    const workspace = () => '<div class="work"><div class="ls"><div class="fl"></div><div class="rows"></div></div><section class="md"></section><aside class="ev"></aside><div class="tb"></div></div>';
    async function draw() {
        const now = ++turn;
        for (const button of all(".top [data-tab]")) button.toggleAttribute("aria-current", button.dataset.tab === S.tab);
        $(".until").textContent = S.tab === "past" ? `Deals agreed ${PAST.years.join(" to ")}, from SEC filings` : `Closing prices of ${closed}`;
        if (!offers.length && S.tab !== "past") { frame("none", '<p class="empty">No open offers right now.</p>'); return; }
        if (S.tab === "big") { frame("big", '<div class="page"><div class="bp"></div></div>'); put($(".bp"), big()); return; }
        if (S.tab === "past") {
            if (!deals) frame("loading", '<p class="empty">Loading the past deals …</p>');
            try { await readPast(); } catch (error) { console.error(error); if (now === turn) { frame("wrong", '<p class="empty">The past deals didn’t load. Check your connection. <button class="link" data-again>Try Again</button></p>'); } return; }
            if (now !== turn) return;
        }
        frame(S.tab, workspace());
        const work = $(".work"), past = S.tab === "past", before = work.dataset.shown, now2 = past ? open().id : shown();
        work.classList.toggle("open", Boolean(past ? S.deal : S.offer));
        work.classList.toggle("full", S.full && !(F.offers.kind === "ended" && !F.offers.ask));
        put($(".fl"), past ? pastBar() : offerBar());
        put($(".rows"), past ? pastList() : offerRows());
        put($(".tb"), S.full && !past ? offerTable() : "");
        const [middle, proof] = past ? deal() : offer();
        put($(".md"), middle);
        put($(".ev"), proof);
        if (before !== now2) {
            work.dataset.shown = now2;
            $(".md").scrollTop = $(".ev").scrollTop = 0;
            const row = $('.it[aria-current="true"]'), list = $(".ls");
            if (row && !phone() && (row.offsetTop < list.scrollTop + 150 || row.offsetTop > list.scrollTop + list.clientHeight - 60)) list.scrollTop = row.offsetTop - list.clientHeight / 2;
        }
    }

    // ---------------------------------------------------------------- pressing and typing
    function pick(ticker, still) {
        F.pick = ticker;
        const its = $(".case");
        its.className = `case ${kindOf(at.get(ticker))}`;
        its.innerHTML = picked();
        for (const dot of all(".dot")) dot.setAttribute("aria-pressed", dot.dataset.pick === ticker);
        $(".bp").was = null;
        if (phone() && !still) its.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    }
    on(root, "click", (event) => {
        const button = event.target.closest?.("button");
        if (!button) return;
        const its = button.dataset;
        if (its.pick) pick(its.pick);
        else if ("go" in its) go(its.go);
        else if (its.tab) go(link(its.tab === "big" ? {} : { view: its.tab }));
        else if (its.back) go(link({ view: its.back }));
        else if (its.pill) { const same = F[its.pill]; Object.assign(same, { kind: its.value, ask: "", ...(its.pill === "past" ? { shown: MORE } : {}) }); if (S.offer && phone()) go(link({ view: "offers" })); else draw(); }
        else if ("whole" in its) { F.whole = true; $(".zone.near").classList.add("whole"); $(".bp").was = null; }
        else if ("year" in its) { Object.assign(F.past, { kind: "year", ask: "", shown: MORE }); go(link({ view: "past" })); }
        else if ("shares" in its) { Object.assign(F.offers, { kind: "shares", ask: "" }); go(link({ view: "table" })); }
        else if ("more" in its) { F.past.shown += 200; draw(); }
        else if ("again" in its) { delete box.dataset.kind; draw(); }
    });
    on(root, "change", ({ target }) => { const key = target.dataset.sort; if (key) { F[key].sort = target.value; if (key === "past") F.past.shown = MORE; draw(); } });
    on(root, "input", ({ target }) => {
        const key = target.dataset.ask, asked = target.value.trim();
        if (key === "find") {
            const found = offers.filter((one) => hit(one, asked));
            for (const dot of all(".dot")) dot.classList.toggle("dim", Boolean(asked) && !found.some((one) => one.ticker === dot.dataset.pick));
            if (asked) { F.whole = true; $(".zone.near")?.classList.add("whole"); }
            if (asked && found.length === 1 && found[0].ticker !== F.pick) pick(found[0].ticker, true);
            target.setCustomValidity(asked && !found.length ? "No open offer for this name" : "");
            $(".fh small").textContent = !asked ? "Larger logo, larger company." : found.length === 0 ? "No open offer for this name." : found.length === 1 ? `Yes: ${found[0].name}, by ${found[0].buyer}.` : `${found.length} fit.`;
        } else if (key) { F[key].ask = target.value; if (key === "past") F.past.shown = MORE; else if (F.offers.kind === "ended") F.offers.kind = "all"; draw(); }
    });
    let narrow = phone();
    on(window, "resize", () => { if (phone() !== narrow) { narrow = phone(); const page = $(".bp"); if (page) page.was = null; draw(); } });
    history.replaceState({ ...history.state, deals: true }, "");
    await draw();
}
