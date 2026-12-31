// The page New Share Risk. One small file lists every rated company, and what the page says about one of them comes when it is opened.
// Which stocks a visitor owns stays in the browser.

const NAMES = ["Low", "Some", "High", "Very High"], KINDS = ["low", "some", "high", "very"];
const wide = globalThis.innerWidth >= 640, FIRST = wide ? 12 : 8, MORE = 40, DRAWERS = 64, LATELY = 31; // days
const SEC = "https://www.sec.gov/Archives/edgar/data/";
const WHY = { losses: "Loses money", cash: "Cash runs low", debt: "Owes more than it owns", small: "Very small company", sold: "Sold many shares before", plans: "Filed plans to sell", private: "Private share sales", more: "Warrants and loans", reverse: "Reverse split", notice: "Listing notice" };
const askedOf = ({ sales }) => { const sum = (start) => sales.filter(([, form]) => form.startsWith(start)).reduce((all, [, , amount]) => all + (amount ?? 0), 0); return sum("S-") || sum("424B"); }; // a sale under a plan is part of the plan's sum
const LARGE = .25; // of its market value, filed to sell
// One reason of a row, with its number
const reason = ([, , level, worth, months, grown, filed, , names, count, end], name = names[0]) => {
    if (!level || !name) return "No strong sign";
    if (["plans", "private"].includes(name) && worth && filed >= worth * LARGE) return wide ? `Filed to sell ${dollars(filed)}, ${percent(filed / worth)} of its value` : `Filed to sell ${percent(filed / worth)} of its value`;
    if (name === "private" && count) return `Sold new shares privately ${count === 1 ? "once" : `${count} times`}`;
    if (name === "sold" && grown >= 1.1) return grown >= 10 ? `${Math.round(grown)}x the shares of a year ago` : `${percent(grown - 1)} more shares in a year`;
    if (["cash", "losses"].includes(name) && months !== null && months < 24) return until(end, months) === "About now" ? "Reported cash used up by now" : `Cash lasts to about ${until(end, months)}`;
    if (name === "plans" && filed) return `Filed to sell ${dollars(filed)}`;
    return WHY[name];
};
// Its one or two strongest reasons, each told once
const reasons = (one) => [...new Set([...one[8].map((name) => reason(one, name)), ...(one[5] >= 1.25 ? [reason(one, "sold")] : [])])].slice(0, 2);
const TABS = [["one", "Company"], ["list", "Highest Risk"], ["record", "Past Test"]];
const files = new Map();
const load = (address) => {
    if (!files.has(address)) files.set(address, fetch(address).then((answer) => { if (!answer.ok) throw new Error(`${address}: ${answer.status}`); return answer.json(); }).catch((error) => { files.delete(address); throw error; }));
    return files.get(address);
};
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const fileOf = (ticker) => ticker.replace(/[^A-Za-z0-9.-]/g, "_");
const drawer = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % DRAWERS; // the same as in new_shares_view.py
const short = (name) => name.replace(/ \((?:The|Class [A-Z])\)$/, "").replace(/,? (Inc|Corp|Corporation|Company|Co|Ltd|Limited|plc|PLC|N\.V|S\.A)\.?$/i, "");
const large = (value) => { const [size, unit] = [[1e12, "T"], [1e9, "B"], [1e6, "M"], [1e3, "K"]].find(([size]) => Math.abs(value) >= size * .9995) ?? [1, ""]; return `${(value / size).toFixed(Math.abs(value) < size * 99.95 && unit !== "K" && unit ? 1 : 0).replace(/\.0$/, "")}${unit}`; };
const dollars = (value) => `$${large(value)}`;
const at = (text) => new Date(`${text}T12:00:00Z`);
const day = (text) => at(text).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const month = (text) => at(text).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
const percent = (part) => { const value = part * 100; return `${value >= 1000 ? Math.round(value).toLocaleString("en-US") : value >= 10 || value === Math.round(value) ? Math.round(value) : value.toFixed(1)}%`; };
const slice = (part) => { const value = part >= .1 ? part.toFixed(2) : part.toPrecision(1); return `${Number(value)}%`; };
const until = (end, months) => (months !== null && at(end).getTime() + months * 30.44 * 864e5 < Date.now() + 10 * 864e5 ? "About now" : months === null ? "Makes cash" : months >= 120 ? "10+ years" : months >= 36 ? `${new Date(at(end).getTime() + months * 30.44 * 864e5).getUTCFullYear()}` : month(new Date(at(end).getTime() + months * 30.44 * 864e5).toISOString().slice(0, 10)));
const changeOf = (grown) => (grown === null ? "Not known" : grown >= 10 ? `${Math.round(grown).toLocaleString("en-US")}x as many` : Math.abs(grown - 1) < .005 ? "No change" : `${grown > 1 ? "+" : "−"}${percent(Math.abs(grown - 1))}`);

function ownStocks() {
    const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
    const [portfolio, watchlist] = ["portfolio", "watchlist"].map(kept);
    return new Set([...(Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(watchlist) ? watchlist : [])].filter((ticker) => typeof ticker === "string"));
}

export default function ({ data, parentElement: root }) {
    if (root.querySelector(".ns")) return;
    const { folder, rates, made, lead, record } = data, site = folder.split("/newshares/")[0], box = document.createElement("div");
    const logo = (ticker) => `<img class="logo" src="${site}/logos/${fileOf(ticker)}.webp" alt="" loading="lazy">`;
    const hideMissing = (part) => { for (const image of part.querySelectorAll("img.logo")) image.onerror = () => { image.style.visibility = "hidden"; }; };
    const any = Math.round(rates.reduce((sum, one) => sum + one.share * one.cases, 0) / rates.reduce((sum, one) => sum + one.cases, 0) * 100); // of 100 companies with any rating
    const tag = (level) => `<b class="ns-tag ns-${KINDS[level]}">${NAMES[level]}</b>`;
    box.className = "ns";
    box.innerHTML = `<div class="ns-tabs" role="tablist">${TABS.map(([key, name]) => `<button role="tab" data-tab="${key}">${name}</button>`).join("")}</div><section class="ns-one"><div class="ns-find"><form class="ns-ask" role="search"><input type="text" name="stock" maxlength="60" aria-label="A US stock" placeholder="Check a company" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Check</button></form><div class="ns-sug" hidden></div></div><p class="ns-fresh" hidden></p><div class="ns-own"></div><section class="ns-card" aria-live="polite"></section></section><section class="ns-list" hidden></section><section class="ns-record" hidden>${record}</section>`;
    if (!wide) box.querySelector(".nr-years details").open = false;
    root.append(box);
    const [field, offers, fresh, own, card, list] = ["input", ".ns-sug", ".ns-fresh", ".ns-own", ".ns-card", ".ns-list"].map((name) => box.querySelector(name));
    // Which of the three parts is open stands in the address too
    function open(tab) {
        for (const [key] of TABS) box.querySelector(`.ns-${key}`).hidden = key !== tab;
        for (const button of box.querySelectorAll("[data-tab]")) button.setAttribute("aria-selected", button.dataset.tab === tab);
    }
    const address = (words) => history.replaceState(history.state, "", `${location.pathname}${words}`);
    const all = () => load(`${folder}/index.json`); // [ticker, name, level, market value, months of cash, growth, what could be added, last filing, its day]

    // A hundred dots, as many of them red as companies with this rating went on to sell a lot
    const dots = (hit, level) => `<div class="ns-meter" aria-hidden="true"><i class="ns-${KINDS[level]}" style="width:${hit}%"></i></div><div class="ns-dots" role="img" aria-label="${hit} of 100 dots are marked">${Array.from({ length: 100 }, (_, place) => `<i${place < hit ? ` class="${level > 1 ? "on" : "few"}"` : ""}></i>`).join("")}</div>`;

    function pastOf(company) {
        const history = company.history, [[, before]] = history, now = history.at(-1)[1];
        if (history.length < 2) return `<div class="ns-past"><h3>Its Share Count</h3><p class="ns-calm">${large(now)} shares on ${day(history[0][0])}. Its earlier counts can't be compared.</p></div>`;
        const part = before / now, years = history.length - 1, kind = part < .985 ? "less" : part > 1.015 ? "gain" : "", slices = history.map(([, count]) => before / count), tallest = Math.max(...slices);
        const said = `A 1% slice of the company ${years === 1 ? "a year" : `${years} years`} ago ${kind === "less" ? "has shrunk to" : kind === "gain" ? "has grown to" : "is still about"} <b class="${kind}">${kind ? slice(part) : "1%"}</b>`;
        const column = (value, kind, below) => `<span class="${kind}"><u><s style="height:${100 / tallest}%"></s><i style="height:${Math.max(value / tallest * 100, 1.5)}%"></i><b>${slice(value)}</b></u><small>${below}</small></span>`;
        return `<div class="ns-past"><p class="ns-main">${said}.</p><div class="ns-bars">${history.map(([when, count], place) => column(slices[place], place === years ? `now ${kind}` : "", `${wide ? month(when) : month(when).replace(" 20", " ’")}<br>${large(count)}`)).join("")}</div><p class="ns-calm">${kind === "gain" ? "" : `25% more shares would make it ${slice(part / 1.25)}. `}This is about the number of shares, not their price.</p></div>`;
    }

    // Why, in one sentence with the numbers: what the rating rests on most
    function verdict(company, level, worth) {
        const { months, grown, more, shares, sales, why, end, history, used } = company, privately = sales.filter(([, form]) => form.startsWith("8-K")).length;
        const added = grown === null ? "" : grown >= 3 ? `it has ${grown.toFixed(grown < 10 ? 1 : 0)} times the shares of a year ago` : grown >= 1.1 ? `it has ${percent(grown - 1)} more shares${history.length > 1 && !company.average ? ` since ${month(history.at(-2)[0])}` : " in a year"}` : "";
        const cash = months !== null && months < 24 ? (until(end, months) === "About now" ? "its cash would be used up about now" : `its cash lasts until about ${until(end, months)}`) : "";
        const parts = { losses: cash || "it loses money", cash, debt: "it owes more than it owns", small: "it is very small", sold: added || "it sold many shares in the past two years", plans: askedOf(company) >= LARGE * worth ? `it filed to sell up to ${dollars(askedOf(company))}, ${percent(askedOf(company) / worth)} of its market value` : "it filed plans to sell more", private: privately ? `it reported private share sales ${privately === 1 ? "once" : `${privately} times`} in a year` : "", more: `${percent((more ?? 0) / shares)} more could come from warrants and loans`, reverse: "it had a reverse split", notice: "it reported on trouble or a change with its stock exchange listing" };
        const said = level ? [...new Set([...(grown >= 1.25 && !why.slice(0, 2).includes("sold") ? [why[0], "sold", ...why.slice(1)] : why).filter((name, _, all) => name !== "plans" || privately || all.length < 3 || askedOf(company) >= LARGE * worth).map((name) => parts[name]).filter(Boolean)])].slice(0, 3) : [used <= 0 ? "it makes cash" : cash || `its cash lasts until about ${until(end, months)}`, grown === null ? "" : grown < .995 ? "it has fewer shares than a year ago" : grown < 1.05 ? "it added few shares" : added, sales.length ? "" : "it filed no plan to sell any in the past year"].filter(Boolean);
        return said.length ? said.map((one) => `${one.replace(/^./, (letter) => letter.toUpperCase())}.`).join(" ") : "";
    }

    const WHAT = { "S-3": "Registered shares or other securities to sell when it likes", "S-1": "Registered a sale of shares", "424B5": "Set the terms of a sale or a plan to sell", "424B4": "Set the terms of a sale", "8-K": "Gave out shares privately, for money or as payment" };
    const whatOf = (form) => WHAT[form] ?? WHAT[Object.keys(WHAT).find((start) => form.startsWith(start))];

    // Every fact with how many of 100 companies like that went on to add 25% or more, from the same test as the ratings
    function factsOf(company, worth) {
        const { months, cash, used, grown, more, shares, sales, reverse, delist, history, average } = company, rows = [], add = more === null ? null : more / shares, privately = sales.filter(([, form]) => form.startsWith("8-K")).length, asked = askedOf(company), sign = data.signs;
        rows.push([months === null ? "Cash" : "Cash Lasts Until", until(company.end, months), months === null ? `Brought in ${dollars(-used)} in four quarters` : `${dollars(cash)} on ${day(company.end).split(",")[0]}, ${dollars(used)} used in four quarters`, sign.cash[months === null ? 0 : months >= 24 ? 1 : months >= 12 ? 2 : 3]]);
        rows.push([history.length > 1 && !average ? `Shares Since ${month(history.at(-2)[0])}` : "Shares in a Year", changeOf(grown), grown === null ? "Its counts can't be compared" : average ? "From its average share counts" : grown >= 3 ? "Often a merger, or loans turned into shares" : `From ${large(history.at(-2)?.[1] ?? shares / grown)} to ${large(history.at(-1)[1])}`, grown === null ? null : sign.grown[grown >= 1.25 ? 2 : grown >= 1.1 ? 1 : 0]]);
        rows.push(["Filings on New Shares", sales.length ? `${sales.length} in a year` : "Nothing", sales.length ? `${[[privately, "private sale", "private sales"], [sales.length - privately, "plan or public sale", "plans or public sales"]].filter(([count]) => count).map(([count, one, many]) => `${count} ${count === 1 ? one : many}`).join(" and ")}${asked ? `, up to ${dollars(asked)}${worth ? ` or ${percent(asked / worth)} of its value` : ""}` : ""}` : "No plan to sell and no private sale in a year", sign.filed[privately > 2 ? 3 : privately ? 2 : sales.length ? 1 : 0]]);
        if (add !== null) rows.push(["Could Be Added", `+${percent(add)}`, `${large(more)} from warrants, options and loans`, sign.more[add >= .5 ? 2 : add >= .1 ? 1 : 0]]);
        if (reverse) rows.push(["Reverse Split", "Yes", "Merged many shares into one in two years", sign.reverse[0]]);
        if (delist) rows.push(["Listing Notice", "Yes", "Trouble with exchange rules, or a move to another", sign.notice[0]]);
        const kind = (rate) => (rate === null ? "calm" : rate >= .45 ? "bad" : rate >= .2 ? "watch" : rate < .06 ? "good" : "calm");
        return `<h3>Why This Rating</h3><p class="ns-main">${verdict(company, company.level, worth)}</p><p class="ns-calm ns-how">Of 100 companies with each sign, how many had 25% more shares a year later.</p><dl class="ns-facts"><div class="ns-any"><dt>Sign</dt><dd><b></b><span></span><em>25% more a year later</em></dd></div>${rows.map(([name, value, text, rate]) => `<div><dt><i class="${kind(rate)}"></i>${name}</dt><dd><b>${value}</b><span>${text}</span><em>${rate === null ? "" : `<b>${Math.round(rate * 100)}</b> of 100`}</em></dd></div>`).join("")}<div class="ns-sum"><dt><i class="ns-${KINDS[company.level]}"></i>This Mix of Signs</dt><dd><b>${NAMES[company.level]}</b><span>Companies with this rating</span><em><b>${Math.round(rates[company.level].share * 100)}</b> of 100</em></dd></div></dl>`;
    }

    const salesOf = ({ sales, cik }) => (sales.length ? `<details class="ns-sales"><summary>Its Filings on New Shares (${sales.length})</summary><ul>${sales.slice(0, 8).map(([when, form, amount, link]) => `<li><span>${day(when)}</span><span>${whatOf(form)}${amount ? `, up to <b>${dollars(amount)}</b>` : ""}</span><a href="${SEC}${cik}/${link}" target="_blank" rel="noopener">${safe(form)} at the SEC</a></li>`).join("")}</ul><p class="ns-calm">${sales.length > 8 ? `These are the newest 8, the others are at the SEC. ` : ""}Some of these can be for bonds, or for shares that others sell. The filing says which.</p></details>` : "");

    let opened = "";
    const mark = () => { for (const button of box.querySelectorAll(".ns-own [data-company]")) button.toggleAttribute("aria-current", button.dataset.company === opened); };
    async function show(ticker, asked = true) {
        let line, company;
        try {
            line = (await all()).find((one) => one[0] === ticker);
            company = line && (await load(`${folder}/${drawer(ticker)}.json`))[ticker];
        } catch (error) { console.error(error); card.innerHTML = '<p class="ns-calm">This company didn\'t load. Please try again.</p>'; return; }
        if (asked) { open("one"); address(`?company=${encodeURIComponent(ticker)}`); field.value = ""; }
        if (!company) { card.innerHTML = `<h2>We have no rating for ${safe(ticker)}</h2><p class="ns-calm">We rate US companies that send yearly and quarterly reports to the SEC. Banks, insurers, real estate, funds and foreign companies are left out, and so are companies whose share count we can't read safely.</p>`; return; }
        const [, name, level] = line, rate = rates[level], called = short(name), hit = Math.round(rate.share * 100);
        card.innerHTML = `<div class="ns-top"><div class="ns-say"><h2 class="ns-name">${logo(ticker)}<span><a href="${site}/stock/${encodeURIComponent(ticker)}">${safe(called)}</a><small>${safe(ticker)}</small></span></h2><p class="ns-of">Chance of 25% more shares within a year</p><ol class="ns-scale" aria-label="Chance of 25% more shares within a year">${NAMES.map((one, place) => `<li${place === level ? ` class="ns-${KINDS[place]}" aria-current="true"` : ""}>${one}</li>`).join("")}</ol><p class="ns-main">It happened to <b>${hit} of 100</b> with this rating, and to ${any} of 100 overall.</p>${dots(hit, level)}</div>${pastOf(company)}</div>
            ${factsOf(company, line[3])}${salesOf(company)}<p class="ns-calm ns-foot">Odds from our test on ${data.span}, for companies that we could still check a year later. They say nothing about the share price. Counts are adjusted for splits, and money raised since its last report isn't in its cash. Sources: its report for ${day(company.end)} and <a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${company.cik}&type=10-&owner=exclude" target="_blank" rel="noopener">its filings at the SEC</a> up to ${day(made)}.</p>`;
        hideMissing(card);
        opened = ticker;
        mark();
        if (asked) box.scrollIntoView({ block: "start", behavior: "smooth" });
    }

    const late = () => new Date(at(made) - LATELY * 864e5).toISOString().slice(0, 10);
    let chosen = "very", many = FIRST, sorted = 0;
    async function draw() {
        const rows = await all(), mine = ownStocks();
        const kinds = [["very", "Very High", (one) => one[2] === 3], ["high", "High", (one) => one[2] === 2], ["late", "New This Month", (one) => one[2] >= 2 && one[7] && one[7] >= late()], ["short", "Under 6 Months of Cash", (one) => one[2] >= 2 && one[4] !== null && one[4] < 6], ...(rows.some((one) => mine.has(one[0])) ? [["mine", "Your Stocks", (one) => mine.has(one[0])]] : [])];
        const fits = rows.filter(kinds.find(([key]) => key === chosen)[2]);
        if (chosen === "late") fits.sort((one, other) => other[7].localeCompare(one[7]));
        if (chosen === "mine") fits.sort((one, other) => other[2] - one[2]);
        if (sorted) fits.sort((one, other) => (sorted === 4 ? (one[4] ?? 1e9) - (other[4] ?? 1e9) : sorted === 7 ? (other[7] ?? "").localeCompare(one[7] ?? "") : (other[sorted] ?? 0) - (one[sorted] ?? 0)));
        list.innerHTML = `<h2>${chosen === "mine" ? "Your Stocks" : chosen === "very" ? `${fits.length} Companies Are Rated Very High` : chosen === "late" ? `${fits.length} Risky Companies Filed on New Shares This Month` : `${fits.length} Companies`}</h2><p class="ns-calm">${chosen === "mine" ? "Highest risk first" : sorted ? `Sorted by ${{ 4: "cash, the shortest", 5: "new shares, the most", 6: "dollars filed to sell, the most", 7: "last filing, the newest" }[sorted]} first` : chosen === "late" ? "Newest first" : "Largest first"}. <span class="ns-more"> Filed to sell: in dollars, and against its market value.</span><span class="ns-less"> On the right: new shares in a year.</span></p><div class="ns-pills" role="group" aria-label="Which companies">${kinds.map(([key, name]) => `<button data-kind="${key}" aria-pressed="${key === chosen}">${name}</button>`).join("")}</div>
            <div class="ns-row ns-head"><span>Company</span><span class="ns-cause">Main Reasons</span>${[[4, "Cash Until"], [5, "Shares in a Year"], [6, "Filed to Sell"], [7, "Last Filing"]].map(([place, name]) => `<button data-sort="${place}"${place === sorted ? ' aria-pressed="true"' : ""}>${name}</button>`).join("")}<i></i></div>
            ${fits.slice(0, many).map((one) => `<button class="ns-row" data-company="${safe(one[0])}"><span class="ns-who">${logo(one[0])}<span><b>${safe(short(one[1]))} <u>${safe(one[0])}</u></b><small>${one[2] === 3 && chosen !== "mine" ? "" : tag(one[2])}<span>${safe(one[0])}</span>${one[3] ? `<span class="ns-worth">, ${dollars(one[3])}</span>` : ""}<em>${wide ? "" : reason(one)}</em></small></span></span><span class="ns-cause"><i class="ns-${KINDS[one[2]]}"></i><span>${reason(one)}${one[2] && reasons(one)[1] ? `<small>${reasons(one)[1]}</small>` : ""}</span></span><span class="${one[4] !== null && one[4] < 12 ? "ns-red" : ""}" data-name="Cash until">${until(one[10], one[4])}</span><span class="${one[5] >= 1.25 ? "ns-red" : ""}" data-name="Shares in a year">${changeOf(one[5])}</span><span class="${one[3] && one[6] >= one[3] * LARGE ? "ns-red" : ""}" data-name="Filed to sell">${one[6] ? `${dollars(one[6])}${one[3] ? `, ${percent(one[6] / one[3])}` : ""}` : "Not stated"}</span><span data-name="Last filing">${one[7] ? day(one[7]).replace(`, ${made.slice(0, 4)}`, "") : "None"}</span><i></i></button>`).join("")}
            ${fits.length > many ? `<button class="ns-all">Show ${Math.min(fits.length - many, MORE)} More</button> <span class="ns-calm">${many} of ${fits.length}</span>` : ""}`;
        hideMissing(list);
        mark();
    }

    // The visitor's own stocks as a line of words, the riskiest first
    async function mine() {
        const saved = ownStocks(), found = (await all()).filter((one) => saved.has(one[0])).sort((one, other) => other[2] - one[2] || other[3] - one[3]);
        const show = found.length ? found.slice(0, 6) : (await all()).filter((one) => lead.includes(one[0])).sort((one, other) => lead.indexOf(one[0]) - lead.indexOf(other[0]));
        const news = found.filter((one) => one[7] && one[7] >= late()).sort((one, other) => other[7].localeCompare(one[7]));
        box.classList.toggle("ns-try", !found.length);
        fresh.hidden = !news.length;
        fresh.innerHTML = news.length ? `<b>New this month:</b> ${news.slice(0, 3).map((one) => `<button data-company="${safe(one[0])}">${safe(short(one[1]))}</button> filed on ${day(one[7]).split(",")[0]}`).join(", ")}${news.length > 3 ? ` and ${news.length - 3} more of your stocks` : ""}.` : "";
        own.innerHTML = `<span>${found.length ? "Yours" : "Try"}</span>${show.map((one) => `<button data-company="${safe(one[0])}"><i class="ns-${KINDS[one[2]]}"></i>${safe(short(one[1]))}</button>`).join("")}`;
        return found[0]?.[0];
    }

    const matches = async (text) => (await all()).map((one) => [one, one[0].toLowerCase() === text ? 0 : one[1].toLowerCase().startsWith(text) ? 1 : text.length > 2 && one[1].toLowerCase().includes(` ${text}`) ? 2 : 9]).filter(([, rank]) => rank < 9).sort((one, other) => one[1] - other[1]).slice(0, 5).map(([one]) => one);
    async function offer() {
        const text = field.value.trim().toLowerCase(), fits = text ? await matches(text).catch(() => []) : [];
        if (field.value.trim().toLowerCase() !== text || document.activeElement !== field) return;
        offers.innerHTML = fits.map((one) => `<button type="button" data-company="${safe(one[0])}">${logo(one[0])}<b>${safe(one[1])}</b><small>${safe(one[0])}</small></button>`).join("");
        offers.hidden = !fits.length;
        hideMissing(offers);
    }
    field.addEventListener("input", offer);
    field.addEventListener("blur", () => setTimeout(() => { offers.hidden = true; }, 200));
    field.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); event.stopPropagation(); box.querySelector("form").requestSubmit(); } }); // before page.js takes the cursor out of the box
    box.querySelector("form").onsubmit = async (event) => {
        event.preventDefault();
        const text = field.value.trim();
        field.blur();
        offers.hidden = true;
        if (text) show((await matches(text.toLowerCase()).catch(() => []))[0]?.[0] ?? text.toUpperCase());
    };
    box.addEventListener("click", ({ target }) => {
        const ticker = target.closest("[data-company]")?.dataset.company, kind = target.closest("[data-kind]")?.dataset.kind, tab = target.closest("[data-tab]")?.dataset.tab;
        if (ticker) { offers.hidden = true; show(ticker); }
        else if (tab) { open(tab); address(tab === "one" ? "" : `?view=${tab}`); }
        else if (target.closest("[data-sort]")) { const place = Number(target.closest("[data-sort]").dataset.sort); sorted = sorted === place ? 0 : place; draw(); }
        else if (kind) { sorted = 0; chosen = kind; many = FIRST; draw(); }
        else if (target.closest(".ns-all")) { many += MORE; draw(); }
    });
    const words = new URLSearchParams(location.search), asked = words.get("company"), view = words.get("view");
    open(!asked && TABS.some(([key]) => key === view) ? view : "one");
    mine().then((first) => show(asked?.toUpperCase() ?? first ?? lead[0], false)).then(draw).then(mark).catch((error) => { console.error(error); card.innerHTML = "<p>The ratings didn't load. Please try again.</p>"; });
}
