// What Bosses Are Paid For, on both sites: the tabs of the page, and the picture of one company year by year, which stock pages have too.
// boss_years_view.py gives the figures. Everything is drawn here, and the visitor's own stocks are read from this browser and sent nowhere.

const TABS = [["one", "One Company", "Company"], ["big", "Big Picture", "Big Picture"], ["all", "All Companies", "All"], ["goals", "Bonus Goals", "Goals"], ["mine", "Your Stocks", "Yours"]];
const DRAWERS = 48, MANY = 25, START = "AAPL", TRY = ["AAPL", "NKE", "KO", "DIS", "AVGO"], NEAR = 20, BIG_PAY = 100;
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const money = (millions, digits = 1) => { const size = Math.abs(millions), sign = millions < 0 ? "−" : ""; return size === 0 ? "$0" : size >= 999500 ? `${sign}$${(size / 1e6).toFixed(digits)}T` : size >= 999.5 ? `${sign}$${(size / 1000).toFixed(size >= 99950 ? 0 : digits)}B` : size >= 99.5 ? `${sign}$${size.toFixed(0)}M` : size >= 0.95 ? `${sign}$${size.toFixed(digits)}M` : `${sign}$${Math.round(size * 1000)}K`; };
const dollars = (value) => `$${Math.round(value).toLocaleString("en-US")}`;
const percent = (value) => value >= 995 ? `${Math.round(value / 100 + 1).toLocaleString("en-US")} times` : `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(Math.abs(value) < 0.95 && value ? 1 : 0)}%`;
const sum = (values) => values.reduce((total, value) => total + value, 0);
const middle = (values) => { const all = [...values].sort((a, b) => a - b), at = all.length >> 1; return all.length % 2 ? all[at] : (all[at - 1] + all[at]) / 2; };
const owned = (name) => `${name}’${/s$/i.test(name) ? "" : "s"}`;
const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
const mine = () => { const lots = kept("portfolio")?.lots, list = kept("watchlist"); return [...new Set([...(Array.isArray(lots) ? lots.map((lot) => lot?.ticker) : []), ...(Array.isArray(list) ? list : [])])]; };
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const day = (text) => `${MONTHS[text.slice(5, 7) - 1]} ${+text.slice(8)}, ${text.slice(0, 4)}`;
const drawer = (ticker) => { let number = 0; for (const letter of ticker) number = (number * 31 + letter.codePointAt(0)) % 65536; return number % DRAWERS; };
const letterOf = (one) => `https://www.sec.gov/Archives/edgar/data/${one.cik}/${one.number.replaceAll("-", "")}/${one.document}`;
const yearOf = (end) => (+end.slice(5, 7) === 1 && +end.slice(8) < 15 ? end.slice(0, 4) - 1 : +end.slice(0, 4)); // a year that ends on January 2 is the year before

// ---------------------------------------------------------------- one company

function bars(values, write, kind = "", changed = []) {
    const most = Math.max(...values.map((value) => Math.abs(value ?? 0))) || 1;
    return `<div class="by-years">${values.map((value, at) => (value === null ? '<div class="by-bar"><span>–</span></div>' : `<div class="by-bar ${kind} ${changed.includes(at) ? "new" : ""}"><span class="${value < 0 ? "by-down" : ""}">${write(value)}</span><i class="${value < 0 ? "down" : ""}" style="height: ${Math.max(2, 3.5 * 16 * Math.abs(value) / most).toFixed(0)}px"></i></div>`)).join("")}</div>`;
}

// Years that rose stand on the line, years that fell hang from it
function swings(values, write = percent, rises = "up") {
    const up = Math.max(0, ...values.map((value) => value ?? 0)), down = Math.max(0, ...values.map((value) => -(value ?? 0))), all = up + down || 1, room = 68;
    return `<div class="by-years">${values.map((value) => {
        if (value === null) return '<div class="by-bar both"><span>–</span></div>';
        const tall = Math.max(2, room * Math.abs(value) / all), above = room * up / all, label = `<span class="${value < 0 ? "by-down" : rises ? "by-up" : ""}">${write(value)}</span>`;
        return value < 0 ? `<div class="by-bar both"><div style="height: ${(above + 20).toFixed(0)}px"></div><i class="down" style="height: ${tall.toFixed(0)}px"></i>${label}</div>` : `<div class="by-bar both"><div style="height: ${(above - tall).toFixed(0)}px"></div>${label}<i class="${rises}" style="height: ${tall.toFixed(0)}px"></i></div>`;
    }).join("")}</div>`;
}

const grew = (values, from) => { const [first, last] = [values[0], values.at(-1)]; return first > 0 && last !== null && last > 0 ? `${percent(100 * (last / first - 1))} since ${from}` : last !== null && first !== null && first <= 0 && last > 0 ? "from loss to profit" : last !== null && last <= 0 && first > 0 ? "from profit to loss" : ""; };

function cardOf(ticker, one, { site, index = null, named = true, goals = false }) {
    const column = (at) => one.years.map((year) => year[at] ?? null), years = column(0).map(yearOf), pay = column(1), total = sum(pay), count = years.length;
    const spelled = ["", "", "two", "three", "four", "five"][count], five = one.five, sales = column(4), profit = column(5), returns = column(3), name = safe(one.name);
    const rivals = five?.[1] ?? null, earned = profit.every((value) => value !== null) ? sum(profit) : null, worth = column(2).every((value) => value !== null) ? sum(column(2)) : null;
    const last = one.years.at(-1)[6], boss = one.goals ? one.boss : last.length ? last.join(" and ") : one.boss && !one.changed.length ? one.boss : "";
    const lead = !five ? "" : five[0] < 100 ? `Shareholders lost ${five[0] < 50 ? "more than half of their money" : "money"}` : five[0] < 110 ? "Shareholders gained little" : five[0] >= 1000 ? "Shareholders made more than ten times their money" : five[0] >= 300 ? "Shareholders more than tripled their money" : five[0] >= 200 ? "Shareholders more than doubled their money" : "Shareholders gained";
    const same = rivals && Math.round(rivals) === Math.round(five[0]), more = rivals > five?.[0], beside = !rivals ? "" : ` The rivals that ${name} names ${same ? "did the same" : five[0] < 100 ? (more ? (rivals < 100 ? "lost less" : "gained") : "lost more") : more ? "gained more" : rivals < 100 ? "lost money" : "gained less"}.`;
    const told = one.only ? `${one.only} ${lead}.${beside}` : five ? `${lead}.${beside}` : one.since ? `On the stock market since ${MONTHS[one.since.slice(5) - 1]} ${one.since.slice(0, 4)}, so there is no five-year figure yet.` : returns.every((value) => value === null) ? "What the letter says about the shares doesn’t fit our prices, so the share’s return is left out." : `The letter covers ${spelled} years, so there is no five-year figure.`;
    const per = earned > 0 && !one.only ? 100 * total / earned : null, cost = per === null ? null : per < 0.995 ? `${per < 0.095 ? (100 * per).toFixed(1) : Math.round(100 * per)}¢` : `$${per.toFixed(2)}`;
    const facts = [["Pay Promised", money(total), one.only ? "if all goals are met" : one.changed.length ? "to all its bosses" : `in ${count} years`], five ? ["$100 Became", dollars(five[0]), rivals ? `rivals ${dollars(rivals)}` : "in 5 years"] : null, cost ? ["Pay per $100", cost, "of net profit"] : earned === null || earned > 0 ? null : ["Net Loss", money(earned), `in ${count} years`]].filter(Boolean);
    const line = (title, note, drawn) => `<div class="by-line"><div><h3>${title}</h3>${note ? `<p><small>${note}</small></p>` : ""}</div>${drawn}</div>`;
    const month = +one.years.at(-1)[0].slice(5, 7), late = +one.years.at(-1)[0].slice(8) < 15 ? (month + 10) % 12 + 1 : month, ends = late === 12 ? "" : `Years to ${MONTHS[late - 1]}`;
    let near = "";
    if (index && sales.at(-1) > 0 && count === 5 && !one.only) {
        const others = index.filter((row) => row[0] !== ticker && row[3] === 5 && row[8] > 0).sort((a, b) => Math.abs(Math.log(a[8] / sales.at(-1))) - Math.abs(Math.log(b[8] / sales.at(-1)))).slice(0, NEAR), usual = middle(others.map((row) => row[4]));
        near = `<li>Of the ${NEAR} companies closest in sales, half promised their bosses more than ${money(usual)}, half less. ${name} promised ${total >= usual * 1.95 ? `${total < usual * 10 ? (total / usual).toFixed(1) : Math.round(total / usual).toLocaleString("en-US")} times that` : total > usual * 1.1 ? `${Math.round(100 * (total / usual - 1))}% more than that` : total < usual / 1.1 ? `${Math.round(100 * (1 - total / usual))}% less than that` : "about that"}.</li>`;
    }
    return `${named ? `<div class="by-who"><img class="logo" src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt=""><div><h2><a href="${site}/stock/${encodeURIComponent(ticker)}">${name}</a></h2><small>${safe(!boss ? ticker : one.goals ? boss : `${boss}, ${last.length > 1 ? "bosses" : "boss"} in ${years.at(-1)}`)}</small></div></div>` : ""}
        <dl class="by-facts">${facts.map(([word, value, small]) => `<div><dt>${word}</dt><dd>${value}${small ? `<small>${small}</small>` : ""}</dd></div>`).join("")}</dl>
        <p class="by-say">${told}</p>
        <div class="by-chart">
            <div class="by-line names"><small>${ends}</small><div class="by-years">${years.map((year, at) => `<span>${year}${one.changed.includes(at) ? "<em>New Boss</em>" : ""}</span>`).join("")}</div></div>
            ${line("Boss’s Pay", pay[0] > 0 ? grew(pay, years[0]) : "", bars(pay, money, "pay", one.changed))}
            ${returns.every((value) => value === null) ? "" : line("Share Return", five ? `${percent(five[0] - 100)} in all` : "with dividends", swings(returns))}
            ${sales.some((value) => value !== null) ? line("Sales", grew(sales, years[0]), bars(sales, money)) : ""}
            ${profit.some((value) => value !== null) ? line("Net Profit", grew(profit, years[0]), profit.some((value) => value < 0) ? swings(profit, money, "") : bars(profit, money)) : ""}
        </div>
        ${one.goals && goals ? `<div class="by-goals"><h3>What the Pay Depends On</h3>${one.goals}<button type="button" class="by-link" data-goals="${safe(ticker)}">See Its Goals</button></div>` : ""}
        <div class="by-more"><ul>${near}${worth === null || one.only ? "" : `<li>Counting how the bosses’ shares changed in value later, the pay comes to <b>${money(worth).replace("−", "−\u2060")}</b>${worth < 0 ? ", less than nothing, as old shares lost more than new ones were worth" : ""}.</li>`}<li>This shows what happened side by side. It doesn’t prove that the boss caused it.</li></ul>
        <details><summary>How We Count</summary><ul>${worth === null ? "" : `<li>Pay is what was promised, with shares at their price on that day. Shares tied to goals can end up worth more, or nothing. Counting how shares changed in value later follows the SEC’s rule.</li>`}${one.changed.length ? "<li>A year with a new boss counts the pay of everyone who led the company in it.</li>" : ""}${five && !rivals ? "<li>The letter starts its $100 in another year or names no rivals, so what $100 became may be worked out from our prices.</li>" : ""}</ul></details>
        <p><small>Pay from <a href="${letterOf(one)}" target="_blank" rel="noopener noreferrer">the letter to shareholders of ${day(one.filed)}</a>, sales and profit from its reports to the SEC, yearly share returns from our prices, so they can differ a little from the letter’s total.${one.goals ? " Bonuses may count sales and profit in their own way." : ""}</small></p></div>`;
}

// ---------------------------------------------------------------- the page

export default function older({ data, parentElement }) {
    if (parentElement.querySelector(".paytool")) return;
    if (data.next && parentElement.dataset.older === undefined) { // pay.js is the page. This older one stands in if it doesn't load
        import(data.next).then(({ default: run }) => run({ data, parentElement, tools: { safe, money, dollars, mine, yearOf, letterOf, middle, drawer, MONTHS } })).catch((error) => {
            console.error(error);
            parentElement.dataset.older = "";
            parentElement.closest(".block-container")?.classList.add("older");
            older({ data, parentElement });
        });
        return;
    }
    const site = data.site ?? data.file?.split("/bosspay/")[0] ?? "", box = Object.assign(document.createElement("div"), { className: "by" });
    parentElement.querySelector(".by")?.remove();
    parentElement.append(box);
    const hideMissing = (part) => { for (const image of part.querySelectorAll("img.logo")) image.onerror = () => { image.style.visibility = "hidden"; }; };
    if (data.one) { box.innerHTML = cardOf(data.ticker, data.one, { site, named: false }); return; }

    const main = document, drawers = {};
    const get = async (name) => (data.files ? data.files[name] : drawers[name] ??= fetch(`${data.file}/${name}`).then((answer) => (answer.ok ? answer.json() : Promise.reject(new Error(`${name}: ${answer.status}`)))));
    const logo = (ticker) => `<img class="logo" src="${site}/logos/${encodeURIComponent(ticker)}.webp" alt="" loading="lazy">`;
    box.innerHTML = `<div class="by-tabs" role="tablist">${TABS.map(([key, name, short]) => `<button type="button" role="tab" data-tab="${key}" aria-label="${name}"><span class="by-long">${name}</span><span class="by-short">${short}</span></button>`).join("")}</div>
        <div data-part="one"><div class="by-find"><input type="search" placeholder="Find any company" aria-label="Find a company" autocomplete="off"><div class="by-sug" hidden></div><div class="by-chips"></div></div><section class="by-b by-card" aria-live="polite"></section></div>
        <div data-part="all" hidden></div><div data-part="mine" hidden></div>`;
    const part = (name) => box.querySelector(`[data-part="${name}"]`), field = box.querySelector("input"), offers = box.querySelector(".by-sug"), card = box.querySelector(".by-card");
    let index = [], tab = "one", company = START, chosen = "all", sector = "", sorted = null, many = MANY;

    let sought = "";
    const FILTERS = [["all", "All", () => true], ["lost", "Shareholders Lost", (row) => row[5] !== null && row[5] < 100], ["behind", "Behind Rivals", (row) => row[6] !== null && row[5] < row[6]], ["high", "Pay Over $100M", (row) => row[3] === 5 && row[4] >= BIG_PAY], ["high-lost", "Both High Pay and Losses", (row) => row[3] === 5 && row[4] >= BIG_PAY && row[5] !== null && row[5] < 100]];
    const COLUMNS = [[4, "Pay"], [5, "$100 Became"], [6, "Its Rivals"], [9, "Gap"]];
    const tableOf = (rows) => `<table><thead><tr><th>Company</th>${COLUMNS.map(([at, name]) => `<th${at === 9 ? ' class="by-wide"' : ""}><button type="button" data-sort="${at}" aria-pressed="${sorted?.[0] === at}">${name}${sorted?.[0] === at ? (sorted[1] > 0 ? " ↓" : " ↑") : ""}</button></th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr data-company="${safe(row[0])}"><td><button type="button" data-company="${safe(row[0])}">${logo(row[0])}<span>${safe(row[1])}${row[3] < 5 ? `<small> (${row[3]} years)</small>` : ""}</span></button></td><td>${money(row[4])}${row[0] === "TSLA" ? "<small> if goals are met</small>" : ""}</td><td>${row[5] === null ? "–" : `<span class="by-tag ${row[5] < 100 ? "down" : "up"}">${dollars(row[5])}</span>`}</td><td>${row[6] === null ? "–" : dollars(row[6])}</td><td class="by-wide">${row[9] === null ? "–" : `${row[9] < 0 ? "−" : "+"}${dollars(Math.abs(row[9]))}`}</td></tr>`).join("")}</tbody></table>`;
    const inOrder = (rows) => (sorted ? [...rows].sort((a, b) => (a[sorted[0]] === null) - (b[sorted[0]] === null) || sorted[1] * (b[sorted[0]] - a[sorted[0]])) : rows);

    function drawAll() {
        const text = sought.trim().toLowerCase(), within = index.filter((row) => (!sector || row[2] === sector) && (!text || row[0].toLowerCase().startsWith(text) || row[1].toLowerCase().includes(text))), fits = inOrder(within.filter(FILTERS.find(([key]) => key === chosen)[2])), sectors = [...new Set(index.map((row) => row[2]).filter(Boolean))].sort();
        part("all").innerHTML = `<section class="by-b"><h2>${index.length.toLocaleString("en-US")} Companies</h2><p class="by-note">Pay promised over five years beside what $100 in the shares became. Press a company for its years, or a heading to sort. “Its rivals” are the companies it compares itself with.</p>
            <input type="search" class="by-seek" placeholder="Find in this list" aria-label="Find in this list" value="${safe(sought)}">
            <div class="by-pills">${FILTERS.map(([key, name, test]) => `<button type="button" data-filter="${key}" aria-pressed="${key === chosen}">${name}<i>${within.filter(test).length.toLocaleString("en-US")}</i></button>`).join("")}<select aria-label="Sector"><option value="">All Sectors</option>${sectors.map((name) => `<option${name === sector ? " selected" : ""}>${safe(name)}</option>`).join("")}</select></div>
            ${fits.length ? tableOf(fits.slice(0, many)) : `<p>No company fits. <button type="button" class="by-clear">Clear Filters</button></p>`}${fits.length > many ? `<button type="button" class="by-next">Show More</button>` : ""}</section>`;
        part("all").querySelector("select").onchange = (event) => { sector = event.target.value; many = MANY; drawAll(); };
        part("all").querySelector(".by-seek").oninput = ({ target }) => { sought = target.value; many = MANY; drawAll(); const field = part("all").querySelector(".by-seek"); field.focus(); field.setSelectionRange(sought.length, sought.length); };
        hideMissing(part("all"));
    }

    function drawMine() {
        const own = mine(), rows = inOrder(index.filter((row) => own.includes(row[0]))), five = rows.filter((row) => row[5] !== null), down = five.filter((row) => row[5] < 100).length;
        part("mine").innerHTML = `<section class="by-b">${rows.length ? `<h2>The Bosses of Your ${rows.length === 1 ? "Stock" : `${rows.length} Stocks`}</h2>${five.length ? `<p class="by-note">Shareholders lost money at ${down || "none"} of the ${five.length} with five years.</p>` : ""}${tableOf(rows)}${own.length > rows.length ? `<p class="by-note">We have no pay table for ${safe(own.filter((ticker) => !rows.some((row) => row[0] === ticker)).slice(0, 12).join(", "))}. Funds have none, and foreign and very young companies often don’t file one.</p>` : ""}` : "<h2>None of Your Stocks Yet</h2><p class=\"by-note\">Stocks of your portfolio and watchlist appear here. They stay in this browser.</p>" + `<a class="by-link" href="${site}/portfolio">Add Your Stocks</a>`}</section>`;
        hideMissing(part("mine"));
    }

    // Each company and tab is a step that the browser's Back returns from
    const address = () => {
        const link = `${location.pathname}${tab === "one" ? (company === START ? "" : `?company=${encodeURIComponent(company)}`) : `?view=${tab}`}`;
        if (link === location.pathname + location.search) return;
        history.replaceState({ ...history.state, bosses: true, at: scrollY }, "");
        history.pushState({ ...history.state, bosses: true, at: 0 }, "", link);
    };
    addEventListener("popstate", function back(event) {
        if (!box.isConnected) { removeEventListener("popstate", back, true); return; }
        if (!event.state?.bosses || !location.pathname.endsWith("boss-pay")) return;
        event.stopImmediatePropagation();
        const words = new URLSearchParams(location.search), view = words.get("view") ?? "one", there = () => { if (box.isConnected) scrollTo(0, event.state.at ?? 0); };
        open(view, false);
        (view === "one" ? show(words.get("company") ?? START, false) : Promise.resolve()).then(() => requestAnimationFrame(() => requestAnimationFrame(there)));
    }, true);
    function open(name, write = true) {
        tab = name;
        for (const button of box.querySelectorAll("[data-tab]")) button.setAttribute("aria-selected", button.dataset.tab === name);
        for (const key of ["one", "all", "mine"]) part(key).hidden = key !== name;
        for (const [key, find] of [["big", ".st-key-by_big"], ["goals", ".st-key-by_goals"]]) main.querySelector(find)?.classList.toggle("by-off", key !== name);
        if (name === "all") drawAll();
        if (name === "mine") drawMine();
        if (write) address();
    }

    async function show(ticker, write = true) {
        const one = (await get(`${drawer(ticker)}.json`))[ticker];
        if (!one) { card.innerHTML = `<h2>No Pay Table for ${safe(ticker)}</h2><p class="by-note">Funds have none, foreign and very young companies often don’t file one, and a few can’t be read by our program.</p>`; return; }
        company = ticker;
        card.innerHTML = cardOf(ticker, one, { site, index, goals: index.find((row) => row[0] === ticker)?.[7] });
        hideMissing(card);
        if (write) address();
    }
    const matches = (text) => index.map((row, at) => [row, row[0].toLowerCase() === text ? 0 : row[1].toLowerCase().startsWith(text) ? 1 : row[1].toLowerCase().includes(` ${text}`) ? 2 : 9, at]).filter(([, rank]) => rank < 9).sort((a, b) => a[1] - b[1] || a[2] - b[2]).slice(0, 6).map(([row]) => row);
    field.addEventListener("input", () => {
        const text = field.value.trim().toLowerCase(), fits = text ? matches(text) : [];
        offers.innerHTML = fits.length ? fits.map((row) => `<button type="button" data-company="${safe(row[0])}">${logo(row[0])}<b>${safe(row[1])}</b><small>${safe(row[0])}</small></button>`).join("") : `<p class="by-note">No company of this name has a pay table.</p>`;
        offers.hidden = !text;
        hideMissing(offers);
    });
    field.addEventListener("blur", () => setTimeout(() => { offers.hidden = true; }, 200));
    field.addEventListener("keydown", (event) => { if (event.key !== "Enter") return; event.preventDefault(); event.stopPropagation(); const first = matches(field.value.trim().toLowerCase())[0]; if (first) { field.value = ""; field.blur(); show(first[0]); } });
    const press = ({ target }) => {
        const near = (find) => target.closest?.(find);
        const ticker = near("[data-company]")?.dataset.company;
        if (ticker) { offers.hidden = true; field.value = ""; open("one", false); show(ticker).then(() => box.scrollIntoView({ block: "start" })); }
        else if (near("[data-tab]")) open(near("[data-tab]").dataset.tab);
        else if (near("[data-goals]")) { open("goals"); const row = main.querySelector(`.bp-item[data-ticker="${near("[data-goals]").dataset.goals}"]`); if (row) { row.classList.remove("bp-later"); row.open = true; row.scrollIntoView({ block: "start" }); } }
        else if (near("[data-filter]")) { chosen = near("[data-filter]").dataset.filter; many = MANY; drawAll(); }
        else if (near("[data-sort]")) { const at = +near("[data-sort]").dataset.sort; sorted = sorted?.[0] !== at ? [at, 1] : sorted[1] > 0 ? [at, -1] : null; tab === "mine" ? drawMine() : drawAll(); }
        else if (near(".by-clear")) { [chosen, sector, sought, many] = ["all", "", "", MANY]; drawAll(); }
        else if (near(".by-next")) { many += 50; drawAll(); }
    };
    box.addEventListener("click", press);
    box.querySelector(".by-tabs").addEventListener("keydown", (event) => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key], all = [...box.querySelectorAll("[data-tab]")];
        if (step) { const next = all[(all.indexOf(event.target.closest("[data-tab]")) + step + all.length) % all.length]; next.focus(); next.click(); }
    });
    main.querySelector(".st-key-by_big")?.addEventListener("click", press);
    const words = new URLSearchParams(location.search), asked = words.get("company")?.toUpperCase(), view = words.get("view");
    open(!asked && TABS.some(([key]) => key === view) ? view : "one", false);
    get("index.json").then((rows) => {
        index = rows.map((row) => [...row, row[6] === null ? null : Math.round(row[5]) - Math.round(row[6])]);
        const own = mine().filter((ticker) => rows.some((row) => row[0] === ticker)).slice(0, 6), shown = own.length ? own : TRY;
        box.querySelector(".by-chips").innerHTML = `<span>${own.length ? "Yours" : "Try"}</span>${shown.map((ticker) => `<button type="button" data-company="${safe(ticker)}">${safe(rows.find((row) => row[0] === ticker)?.[1] ?? ticker)}</button>`).join("")}`;
        if (tab !== "one") open(tab, false);
        return show(asked ?? own[0] ?? START, false);
    }).catch((error) => { console.error(error); card.innerHTML = "<p>The figures didn’t load. Please try again.</p>"; });
}
