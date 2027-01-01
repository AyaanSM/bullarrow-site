// The page New Share Risk. One small file lists every rated company, and what the page says about one of them comes when it is opened.
// Which stocks a visitor owns stays in the browser.

const NAMES = ["Low", "Some", "High", "Very High"], KINDS = ["low", "some", "high", "very"];
const wide = globalThis.innerWidth >= 640, FIRST = wide ? 12 : 8, MORE = 40, DRAWERS = 64, LATELY = 31; // days
const SEC = "https://www.sec.gov/Archives/edgar/data/";
const WHY = { losses: "Loses money", cash: "Cash runs low", debt: "Owes more than it owns", small: "Very small company", sold: "Sold many shares before", plans: "Filed plans to sell", private: "Private share sales", more: "Warrants and loans", reverse: "Reverse split", notice: "Listing notice" };
const askedOf = ({ sales }) => { const sum = (start) => sales.filter(([, form]) => form.startsWith(start)).reduce((all, [, , amount]) => all + (amount ?? 0), 0); return Math.max(sum("S-"), sum("424B")); }; // a sale under a plan is part of the plan's sum, unless its plan is from an earlier year
const LARGE = .25; // of its market value, filed to sell
// One reason of a row, with its number
const reason = ([, , level, worth, months, grown, filed, , names, count, end], name = names[0]) => {
    if (!level || !name) return "No strong sign";
    if (["plans", "private"].includes(name) && worth && filed >= worth * LARGE) return wide ? `Filed to sell ${dollars(filed)}, ${percent(filed / worth)} of its value` : `Filed to sell ${percent(filed / worth)} of its value`;
    if (name === "private" && count) return `${count} private share sale${count === 1 ? "" : "s"} in a year`;
    if (name === "sold" && grown >= 1.1) return grown >= 10 ? `${Math.round(grown)}x the shares, often a merger` : `${percent(grown - 1)} more shares in a year`;
    if (["cash", "losses"].includes(name) && months !== null && months < 24) return until(end, months) === "About now" ? "Reported cash used up by now" : `Cash lasts to about ${until(end, months)}`;
    if (name === "plans" && filed) return `Filed to sell ${dollars(filed)}`;
    return WHY[name];
};
// Its one or two strongest reasons, each told once
const reasons = (one) => [...new Set([...one[8].map((name) => reason(one, name)), ...(one[5] >= 1.25 ? [reason(one, "sold")] : [])])].slice(0, 2);
const TABS = [["list", "Highest Risk"], ["record", "Does It Work?"], ["one", "Company"]];
const VIEWS = { list: "", one: "?view=company", record: "?view=record" };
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
    const { folder, rates, money, made, lead, cards, followed, record } = data, site = folder.split("/newshares/")[0], box = document.createElement("div");
    const logo = (ticker) => `<img class="logo" src="${site}/logos/${fileOf(ticker)}.webp" alt="" loading="lazy">`;
    const hideMissing = (part) => { for (const image of part.querySelectorAll("img.logo")) image.onerror = () => { image.style.visibility = "hidden"; }; };
    const any = Math.round(rates.reduce((sum, one) => sum + one.share * one.cases, 0) / rates.reduce((sum, one) => sum + one.cases, 0) * 100); // of 100 companies with any rating
    const tag = (level) => `<b class="ns-tag ns-${KINDS[level]}">${NAMES[level]}</b>`;
    box.className = "ns";
    box.innerHTML = `<div class="ns-tabs" role="tablist">${TABS.map(([key, name]) => `<button role="tab" data-tab="${key}">${name}</button>`).join("")}</div><section class="ns-one"><div class="ns-find"><form class="ns-ask" role="search"><input type="text" name="stock" maxlength="60" aria-label="A US stock" placeholder="Check any US company" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Check</button></form><div class="ns-sug" hidden></div></div><p class="ns-fresh" hidden></p><div class="ns-own"></div><section class="ns-card" aria-live="polite"></section></section><section class="ns-list" hidden><form class="ns-find2" role="search"><input class="ns-search" type="text" maxlength="60" aria-label="Check any US company" placeholder="Check any US company" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"><button>Check</button></form><div class="ns-first"></div><div class="ns-found"></div></section><section class="ns-record" hidden>${record}</section>`;
    root.append(box);
    const [field, offers, fresh, own, card, list, search] = [".ns-ask input", ".ns-sug", ".ns-fresh", ".ns-own", ".ns-card", ".ns-found", ".ns-search"].map((name) => box.querySelector(name));
    // Which of the three parts is open stands in the address too
    function open(tab) {
        for (const [key] of TABS) box.querySelector(`.ns-${key}`).hidden = key !== tab;
        for (const button of box.querySelectorAll(".ns-tabs [data-tab]")) button.setAttribute("aria-selected", button.dataset.tab === tab);
    }
    const address = (words) => history.replaceState(history.state, "", `${location.pathname}${words}`);
    const all = () => load(`${folder}/index.json`); // [ticker, name, level, market value, months of cash, growth, what could be added, last filing, its day]

    // How much something changed since the start: +88%, or 26x from ten times on
    const moved = (value) => (value >= 10 ? `${Math.round(value).toLocaleString("en-US")}x` : Math.abs(value - 1) < .005 ? "0%" : value < .01 ? "−99%+" : `${value > 1 ? "+" : "−"}${percent(Math.abs(value - 1))}`);

    // The whole company against one share since the first count. The space between them is what new shares took, or what fewer shares gave
    const noChart = ({ history }) => `<p class="ns-calm">${history.length > 1 ? "We have no price for all of its years, so there is no chart." : `It has ${large(history.at(-1)[1])} shares. Its earlier counts can't be compared, so there is no chart.`}</p>`;
    function pastOf(company, told = false) {
        const { path } = company;
        const whole = path.company, one = path.share, last = one.length - 1, [c, p] = [whole[last], one[last]], more = c / p, top = Math.max(...whole, ...one, 2) * 1.04, high = Math.max(2, Math.floor(top * .97));
        const x = (place) => (place / last * 100).toFixed(2), y = (value) => (100 - value / top * 100).toFixed(2), line = (values) => values.map((value, place) => `${place ? "L" : "M"}${x(place)} ${y(value)}`).join("");
        const between = `${line(whole)}${one.map((value, place) => `L${x(last - place)} ${y(one[last - place])}`).join("")}Z`, lost = more > 1.03, won = more < .97;
        const said = lost ? `<b>${more >= 2 ? `${more >= 10 ? Math.round(more) : more.toFixed(1)}x as many shares` : `${percent(more - 1)} more shares`}</b> now split the company. That is the gap.` : won ? `<b>${percent(1 - more)} fewer shares</b> now split the company, so each is a larger part.` : "Its number of shares hardly changed, so both moved together.";
        const begin = at(path.from).getTime(), length = at(path.to).getTime() - begin;
        const years = Array.from({ length: at(path.to).getUTCFullYear() - at(path.from).getUTCFullYear() }, (_, place) => at(path.from).getUTCFullYear() + 1 + place).map((year) => [year, (Date.UTC(year, 0, 1) - begin) / length * 100]).filter(([, place]) => place > 32 && place < 72);
        return `<div class="ns-past">${told ? "" : `<p class="ns-since">Value since ${month(path.from)}</p>`}<div class="ns-pair"><div><small><i class="whole"></i>Whole Company</small>${told ? "" : `<b>${moved(c)}</b>`}</div><div class="${p < 1 ? "less" : "gain"}"><small><i></i>One Share</small>${told ? "" : `<b>${moved(p)}</b>`}</div></div>
            <div class="ns-chart ${p < 1 ? "less" : "gain"}" role="img" aria-label="Since ${month(path.from)} the whole company changed ${moved(c)} and one share ${moved(p)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="100" y1="${y(high)}" y2="${y(high)}"/><path class="gap${lost ? " lost" : won ? " won" : ""}" d="${between}"/><line x1="0" x2="100" y1="${y(1)}" y2="${y(1)}"/><path class="whole" d="${line(whole)}"/><path class="one" d="${line(one)}"/></svg><span class="start" style="top:${y(1)}%">Start</span><span class="start" style="top:${y(high)}%">+${(high - 1) * 100}%</span></div>
            <div class="ns-axis"><span>${month(path.from)}</span>${years.map(([year, place]) => `<span class="year" style="left:calc((100% - 3.2rem) * ${(place / 100).toFixed(3)})">${year}</span>`).join("")}<span>${month(path.to)}</span></div>${told ? "" : `<p class="ns-main">${said}</p>`}</div>`;
    }

    // What a holder of 1% kept: one bar for the share count of each year, and beside it what the same shares are of the whole today
    const part = (value) => `${value >= .1 ? value.toFixed(2) : value.toPrecision(1)}%`;
    function sliceOf({ history, note }, title = `1% of the Company in ${month(history[0][0])}`) {
        const now = history.at(-1)[1], kept = history[0][1] / now, most = Math.max(...history.map(([, count]) => count));
        if (history.length < 2) return "";
        const left = part(kept), next = part(kept / 1.25);
        return `<div class="ns-slice"><h3>${title} ${Math.abs(kept - 1) < .005 ? "Is Still 1%" : `Is ${left} Now`}</h3><p class="ns-calm">For someone who kept the same shares. The bars are how many shares there are.</p>
            <ol>${history.map(([when, count], place) => `<li${place === history.length - 1 ? ' aria-current="true"' : ""}><span>${month(when)}</span><span><i style="width:${Math.max(count / most * 72, .8)}%"></i>${large(count)}</span><b>${part(history[0][1] / count)}</b></li>`).join("")}</ol>
            ${note ? `<p class="ns-calm">${note}</p>` : ""}<p class="ns-main">With 25% more shares it would be <b>${next}</b>.</p><p class="ns-calm">The money raised can make up for that, but it doesn't have to.</p></div>`;
    }

    const WHAT = { "S-3": "Registered shares or other securities to sell when it likes", "S-1": "Registered a sale of shares", "424B5": "Set the terms of a sale or a plan to sell", "424B4": "Set the terms of a sale", "8-K": "Gave out shares privately, for money or as payment" };
    const whatOf = (form) => WHAT[form] ?? WHAT[Object.keys(WHAT).find((start) => form.startsWith(start))];

    // The facts behind the rating. The color of each comes from how many of 100 companies like that went on to add 25% or more, in the same test as the ratings
    function factsOf(company, line) {
        const worth = line[3];
        const { months, cash, used, grown, more, shares, sales, reverse, delist, history, average } = company, rows = [], add = more === null ? null : more / shares, privately = sales.filter(([, form]) => form.startsWith("8-K")).length, asked = askedOf(company), sign = data.signs;
        rows.push([months === null ? "Cash" : "Cash Lasts Until", until(company.end, months), months === null ? `Brought in ${dollars(-used)} in four quarters` : `${dollars(cash)} on ${day(company.end).split(",")[0]}, ${dollars(used)} used in four quarters`, sign.cash[months === null ? 0 : months >= 24 ? 1 : months >= 12 ? 2 : 3]]);
        rows.push([history.length > 1 && !average ? `Shares Since ${month(history.at(-2)[0])}` : "Shares in a Year", changeOf(grown), grown === null ? "Its counts can't be compared" : average ? "From its average share counts" : grown >= 3 ? "Often a merger, or loans turned into shares" : `From ${large(history.at(-2)?.[1] ?? shares / grown)} to ${large(history.at(-1)[1])}${line[12] ? `. ${line[12]}` : ""}`, grown === null ? null : sign.grown[grown >= 1.25 ? 2 : grown >= 1.1 ? 1 : 0]]);
        rows.push(["Filings on New Shares", sales.length ? `${sales.length} in a year` : "Nothing", sales.length ? `${[[privately, "private sale", "private sales"], [sales.length - privately, "plan or public sale", "plans or public sales"]].filter(([count]) => count).map(([count, one, many]) => `${count} ${count === 1 ? one : many}`).join(" and ")}${asked ? `, up to ${dollars(asked)}${worth ? ` or ${percent(asked / worth)} of its value` : ""}` : ""}` : "No plan to sell and no private sale in a year", sign.filed[privately > 2 ? 3 : privately ? 2 : sales.length ? 1 : 0]]);
        if (add !== null) rows.push(["Could Be Added", `+${percent(add)}`, `${large(more)} from warrants, options and loans`, sign.more[add >= .5 ? 2 : add >= .1 ? 1 : 0]]);
        if (reverse) rows.push(["Reverse Split", "Yes", "Merged many shares into one in two years", sign.reverse[0]]);
        if (delist) rows.push(["Listing Notice", "Yes", "Trouble with exchange rules, or a move to another", sign.notice[0]]);
        const kind = (rate) => (rate === null ? "" : `ns-${KINDS[rate >= .5 ? 3 : rate >= .25 ? 2 : rate >= .08 ? 1 : 0]}`);
        return `<h3>Why It Is Rated ${NAMES[company.level]}</h3><p class="ns-calm">The dot shows how risky each sign was on its own.</p><dl class="ns-facts">${rows.map(([name, value, text, rate]) => `<div><dt><i class="${kind(rate)}"></i>${name}</dt><dd><b>${value}</b><span>${text}</span></dd></div>`).join("")}</dl>`;
    }

    // An agreement after the newest report may have brought money, as the 350 million dollars that Biohaven got for a medicine. Its cash and its rating don't know of that
    const newerOf = ({ since, cik }) => (since?.length ? `<p class="ns-main">Newer than its cash and rating: an important agreement, reported on <a href="${SEC}${cik}/${since[0][1]}" target="_blank" rel="noopener">${day(since[0][0])}</a>. It may have brought money or cost some.</p>` : "");
    const inDays = (sales) => sales.reduce((days, [when, form, amount, link]) => {
        const same = days.at(-1);
        if (same?.when === when && same.form === form) { same.links.push(link); same.amount += amount ?? 0; } else days.push({ when, form, amount: amount ?? 0, links: [link] });
        return days;
    }, []);
    const filing = (cik) => ({ when, form, amount, links }) => `<li><span>${day(when)}</span><span>${whatOf(form)}${amount ? `, up to <b>${dollars(amount)}</b>` : ""}</span><span>${links.map((link, place) => `<a href="${SEC}${cik}/${link}" title="${safe(form)}" target="_blank" rel="noopener">${place ? place + 1 : "Read Filing"}</a>`).join(" ")}</span></li>`;
    const salesOf = ({ sales: every, cik }, sales = inDays(every)) => (sales.length ? `<div class="ns-sales"><h3>Its Newest Filings on New Shares</h3><ul>${sales.slice(0, 3).map(filing(cik)).join("")}</ul>${sales.length > 3 ? `<details><summary>${Math.min(sales.length, 12) - 3} More</summary><ul>${sales.slice(3, 12).map(filing(cik)).join("")}</ul></details>` : ""}</div>` : "");

    // The first tab opens with one real case, Company with the visitor's own stocks and what usually followed
    let owned = [], unrated = [];
    // One company large: the value of all of it and of one share, what lies between them, and below it how many shares there were
    function caseOf([ticker, name, level, path, history]) {
        const whole = path.company, one = path.share, last = one.length - 1, c = whole[last], p = one[last], more = c / p, called = safe(short(name)), top = Math.max(...whole, ...one, 1.2) * 1.04;
        const worth = (value) => (Math.abs(value - 1) < .005 ? "the Same" : `${value >= 10 ? `${Math.round(value)}x as Much` : `${percent(Math.abs(value - 1))} ${value > 1 ? "More" : "Less"}`}`);
        const times = more >= 2 ? `${more >= 10 ? Math.round(more) : more.toFixed(1)}x as many` : `${percent(more - 1)} more`;
        const title = c > 1 && p < 1 ? `${called} Is Worth ${worth(c)}.` : `${called} Has ${times.replace("as many", "as Many").replace("more", "More")} Shares.`;
        const x = (place) => (place / last * 100).toFixed(2), y = (value) => 100 - value / top * 100, line = (values) => values.map((value, place) => `${place ? "L" : "M"}${x(place)} ${y(value).toFixed(2)}`).join("");
        const between = `${line(whole)}${one.map((_, place) => `L${x(last - place)} ${y(one[last - place]).toFixed(2)}`).join("")}Z`;
        const begin = at(path.from).getTime(), length = at(path.to).getTime() - begin, most = Math.max(...history.map(([, count]) => count)), LOW = 30, TALL = 20, APART = wide ? 20 : 25; // of 100 of the height: the bars' part, the highest bar, and two words at the lines' ends
        const bars = history.map(([when, count]) => [Math.min(Math.max((at(when).getTime() - begin) / length * 100, wide ? 4 : 6), wide ? 96 : 94), count, when]);
        const ends = [y(c), y(p)], middle = (ends[0] + ends[1]) / 2, far = Math.max(Math.abs(ends[0] - ends[1]), APART), placed = (c >= p ? [middle - far / 2, middle + far / 2] : [middle + far / 2, middle - far / 2]).map((value) => Math.min(Math.max(value, APART / 2), 100) * (100 - LOW) / 100);
        return `<div class="ns-case"><h2>${title} <span class="${p < 1 ? "less" : "gain"}">One Share Is Worth ${worth(p)}.</span></h2>
            <div class="ns-hero ${p < 1 ? "less" : "gain"}" role="img" aria-label="Since ${month(path.from)} the whole company changed ${moved(c)}, one share ${moved(p)}, and there are ${times} shares"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="under" d="${line(one)}L100 100L0 100Z"/><path class="gap ${more > 1 ? "lost" : "won"}" d="${between}"/><line x1="0" x2="100" y1="${y(1)}" y2="${y(1)}"/><path class="whole" d="${line(whole)}"/><path class="one" d="${line(one)}"/></svg><span class="start" style="top:${(y(1) * (100 - LOW) / 100).toFixed(1)}%">${wide ? "Value in " : ""}${month(path.from)}</span>
            <span class="end" style="top:${placed[0]}%">${wide ? "Whole Company" : "Company"}<b>${moved(c)}</b></span><span class="end" style="top:${placed[1]}%">One Share<b>${moved(p)}</b></span>
            ${bars.map(([place, count], order) => `<span class="much${order && order < bars.length - 1 ? "" : " edge"}" style="left:${place}%;bottom:${count / most * TALL + .8}%">${large(count)}</span><i class="count" style="left:${place}%;height:${count / most * TALL}%"></i>`).join("")}</div>
            <div class="ns-when">${bars.map(([place, , when]) => `<span style="left:${place}%">${wide ? month(when) : when.slice(0, 4)}</span>`).join("")}</div>
            <div class="ns-told"><p class="ns-main"><i class="ns-key"></i><b>${times} shares</b> now split the company. ${history.length > 1 ? `1% of it in ${month(history[0][0])} is ${part(history[0][1] / history.at(-1)[1])} today.` : ""}</p><button class="ns-all" data-company="${safe(ticker)}">See Why It Is Rated ${NAMES[level]}</button></div></div>`;
    }
    const cardOf = ([ticker, name, , path, history], place) => {
        const p = path.share.at(-1), more = path.company.at(-1) / p, most = Math.max(...history.map(([, count]) => count));
        return `<button data-card="${place}" aria-pressed="${place === 0}"><span class="who">${logo(ticker)}<s>${safe(short(name))}</s></span><b class="${p < 1 ? "less" : "gain"}">${moved(p)}</b><small>${more >= 10 ? Math.round(more) : more.toFixed(1)}x shares<br>since ${path.from.slice(0, 4)}</small><span class="bars">${history.map(([, count]) => `<i style="height:${Math.max(count / most * 100, 3)}%"></i>`).join("")}</span></button>`;
    };
    function ownOf() {
        if (!owned.length) return "";
        const cut = owned.filter((one) => one[5] >= 1.05).sort((one, other) => other[5] - one[5])[0], risky = owned.filter((one) => one[2] > 1).length;
        const keeps = (one) => (one[4] === null ? "Makes cash" : `Cash until ${until(one[10], one[4])}`).replace("until About now", "used up by now").replace("until 10+", "for 10+");
        return `<section class="ns-yours"><h2>${cut ? `Your Slice of ${safe(short(cut[1]))} Shrank ${percent(1 - 1 / cut[5])} in a Year` : "Your Slices Kept Their Size in the Last Year"}</h2><p class="ns-lead">That is the past year. ${risky ? `In the next one, ${risky} of your ${owned.length} rated stocks ${risky === 1 ? "has" : "have"} a high risk of many new shares.` : `In the next one, none of your ${owned.length} rated stocks is likely to add 25% or more.`}${unrated.length ? ` Not rated: ${unrated.slice(0, 3).map(safe).join(", ")}${unrated.length > 3 ? ` and ${unrated.length - 3} more` : ""}. We leave out funds, banks and foreign companies.` : ""}</p>
            <div class="ns-yard"><div class="ns-yhead"><span>Your Stock</span><span>Shares, 1 Year</span><span>Your Slice</span><span>Its Cash</span><span>Risk of 25% More</span></div>${owned.slice(0, 8).map((one) => `<button data-company="${safe(one[0])}"><span class="ns-who">${logo(one[0])}<span><b>${safe(short(one[1]))}</b>${one[12] ? `<small>${one[12]}</small>` : ""}</span></span><span>${changeOf(one[5])}</span><span class="ns-kept">${one[5] === null ? "Not known" : Math.abs(one[5] - 1) < .005 ? "Same" : `${one[5] < 1 ? "+" : "−"}${percent(Math.abs(1 / one[5] - 1))}`}</span><span>${keeps(one)}</span>${tag(one[2])}</button>`).join("")}</div>${owned.length > 8 ? '<button class="ns-all" data-kind="mine">See All Your Stocks</button>' : ""}</section>`;
    }
    const followedOf = (names) => {
        const { many, few, fell, paid } = followed, row = ([ticker, c, p, more, since], place, some) => `<button data-company="${safe(ticker)}"${place && place === some.length - 1 ? " data-more" : ""}><span class="ns-who">${logo(ticker)}<span><b>${safe(short(names.get(ticker) ?? ticker))}</b><small>since ${month(since)}</small></span></span><span>${more >= 2 ? `${more.toFixed(1)}x` : `+${percent(more - 1)}`}</span><span>${moved(c)}</span><span class="${p < 1 ? "ns-red" : "ns-up"}">${moved(p)}</span></button>`;
        return `<section class="ns-after"><h2>After Many New Shares, ${many[1]} of 100 Stocks Are Up</h2><p class="ns-lead">That is since 2021, for ${many[0].toLocaleString("en-US")} companies that added 25% or more. Of the ${few[0].toLocaleString("en-US")} others, ${few[1]} of 100 are up. Weak companies also sell more shares, so the shares aren't the only cause.</p>
            <div class="ns-yard ns-cases"><div class="ns-yhead"><span>The Largest of Them</span><span>Shares</span><span>Company</span><span>One Share</span></div><h3>The Company Grew, One Share Fell</h3>${fell.map(row).join("")}<h3>New Shares That Paid Off</h3>${paid.map(row).join("")}</div>
            <p class="ns-calm">From the first share count since 2021, without dividends and with at least three years of prices. Only companies that still trade are in it, so it looks better than it was.</p></section>`;
    };
    async function start() {
        opened = "";
        if (!owned.length) return show(lead[0], false); // a visitor without any stock here sees one company whole
        card.innerHTML = `${ownOf()}<p class="ns-calm ns-foot">Sources: company reports and filings at the SEC up to ${day(made)}. Press a company to see its rating and the reasons.</p>`;
        hideMissing(card);
        mark();
    }
    // The cards: the visitor's own risky stocks that many new shares came to, then the largest of all
    let shown = [];
    async function first() {
        const top = box.querySelector(".ns-first"), risky = owned.filter((one) => one[2] > 1), own = [];
        for (const [ticker, name, level] of risky.slice(0, 3)) {
            const company = (await load(`${folder}/${drawer(ticker)}.json`))[ticker], path = company?.path;
            if (path && company.history.length > 1 && path.company.at(-1) / path.share.at(-1) >= 1.1) own.push([ticker, name, level, path, company.history]);
        }
        shown = [...own, ...cards.filter(([ticker]) => !own.some((one) => one[0] === ticker))].slice(0, cards.length);
        top.innerHTML = `${caseOf(shown[0])}<h3>Press a Company to See It Above</h3><p class="ns-calm">One share's change, and bars for how many shares there were. ${own.length ? "Yours first, then the" : "The"} largest rated Very High with at least 25% more shares, without likely mergers.</p><div class="ns-cards">${shown.map(cardOf).join("")}</div>${owned.length ? `<button class="ns-jump" data-tab="one">Your ${owned.length} rated ${owned.length === 1 ? "stock" : "stocks"}: ${risky.length ? `${risky.length} at high risk` : "none at high risk"}. <u>See Your Slices</u></button>` : ""}`;
        hideMissing(top);
    }
    function pick(place) {
        const top = box.querySelector(".ns-first");
        top.querySelector(".ns-case").outerHTML = caseOf(shown[place]);
        for (const button of top.querySelectorAll("[data-card]")) button.setAttribute("aria-pressed", Number(button.dataset.card) === place);
        const { top: above } = top.getBoundingClientRect();
        if (above < 0) top.scrollIntoView({ block: "start", behavior: "smooth" });
    }
    function go(tab) {
        open(tab);
        address(VIEWS[tab]);
        if (tab === "one") start();
        mark();
    }
    let opened = "", before = "one";
    const mark = () => { for (const button of box.querySelectorAll(".ns-own [data-company]")) button.toggleAttribute("aria-current", button.dataset.company === opened); };
    async function show(ticker, asked = true) {
        let line, company;
        try {
            line = (await all()).find((one) => one[0] === ticker);
            company = line && (await load(`${folder}/${drawer(ticker)}.json`))[ticker];
        } catch (error) { console.error(error); card.innerHTML = '<p class="ns-calm">This company didn\'t load. Please try again.</p>'; return; }
        if (asked) { if (box.querySelector(".ns-one").hidden) before = "list"; else if (!opened) before = "one"; open("one"); address(`?company=${encodeURIComponent(ticker)}`); field.value = ""; }
        if (!company) { card.innerHTML = `<button class="ns-back">← Back</button><h2>We have no rating for ${safe(ticker)}</h2><p class="ns-calm">We rate US companies that send yearly and quarterly reports to the SEC. Banks, insurers, real estate, funds and foreign companies are left out, and so are companies whose share count we can't read safely.</p>`; return; }
        const [, name, level] = line, called = short(name);
        card.innerHTML = `${asked || location.search.includes("company=") ? '<button class="ns-back">← Back</button>' : ""}<div class="ns-title"><h2 class="ns-name">${logo(ticker)}<span><a href="${site}/stock/${encodeURIComponent(ticker)}">${safe(called)}</a><small>${safe(ticker)}</small></span></h2><div class="ns-verdict"><small>Risk of 25% more shares in a year</small><ol>${NAMES.map((word, place) => `<li${place === level ? ` class="ns-${KINDS[level]}" aria-current="true"` : ""}>${word}</li>`).join("")}</ol><p><b>${Math.round(rates[level].share * 100)} of 100</b> rated ${NAMES[level]} had 25% more shares a year later. In the middle case $1,000 became <b>$${money.middle[level].toLocaleString("en-US")}</b>.</p></div></div><div class="ns-top${company.history.length < 2 ? " alone" : ""}">${company.path ? pastOf(company) : `<div class="ns-past">${factsOf(company, line)}${noChart(company)}</div>`}${sliceOf(company)}</div>
            ${newerOf(company)}${company.path ? factsOf(company, line) : ""}${salesOf(company)}<p class="ns-calm ns-foot">Money raised since its last report isn't in its cash. Sources: its report for ${day(company.end)}, <a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${company.cik}&type=10-&owner=exclude" target="_blank" rel="noopener">its filings at the SEC</a> up to ${day(made)}, and month-end prices with the newest.</p>`;
        hideMissing(card);
        opened = ticker;
        mark();
        if (asked) box.scrollIntoView({ block: "start", behavior: "smooth" });
    }

    const late = () => new Date(at(made) - LATELY * 864e5).toISOString().slice(0, 10);
    let chosen = "very", many = FIRST, sorted = 0;
    async function draw() {
        const rows = await all(), mine = ownStocks();
        const kinds = [["very", "Very High", (one) => one[2] === 3], ["high", "High", (one) => one[2] === 2], ["late", wide ? "New This Month" : "New", (one) => one[2] >= 2 && one[7] && one[7] >= late()], ["short", wide ? "Under 6 Months of Cash" : "Low Cash", (one) => one[2] >= 2 && one[4] !== null && one[4] < 6], ...(rows.some((one) => mine.has(one[0])) ? [["mine", "Your Stocks", (one) => mine.has(one[0])]] : [])];
        const typed = search.value.trim().toLowerCase(), fits = typed ? rows.filter((one) => one[0].toLowerCase().startsWith(typed) || one[1].toLowerCase().includes(typed)) : rows.filter(kinds.find(([key]) => key === chosen)[2]);
        if (typed) fits.sort((one, other) => (other[0].toLowerCase() === typed) - (one[0].toLowerCase() === typed));
        if (chosen === "late") fits.sort((one, other) => other[7].localeCompare(one[7]));
        if (chosen === "mine") fits.sort((one, other) => other[2] - one[2]);
        if (sorted) fits.sort((one, other) => (sorted === 4 || sorted === 11 ? (one[sorted] ?? 1e9) - (other[sorted] ?? 1e9) : (other[sorted] ?? 0) - (one[sorted] ?? 0)));
        box.querySelector(".ns-first").hidden = Boolean(typed); // what was found stands right below the field
        const title = typed ? (fits.length ? `${fits.length} Rated ${fits.length === 1 ? "Company Fits" : "Companies Fit"} “${safe(search.value.trim())}”` : `No Rated Company Fits “${safe(search.value.trim())}”`) : chosen === "mine" ? "Your Stocks, the Highest Risk First" : chosen === "very" ? `${fits.length} Companies Are Rated Very High` : chosen === "high" ? `${fits.length} Companies Are Rated High` : chosen === "late" ? `${fits.length} Risky Companies Filed on New Shares This Month` : `${fits.length} Risky Companies Have Cash for Under 6 Months`;
        list.innerHTML = `<h2>${title}</h2><p class="ns-lead">${typed ? (fits.length ? "With any rating." : "Banks, insurers, real estate, funds and foreign companies aren't rated.") : sorted ? `Sorted by ${{ 4: "cash, the shortest", 5: "new shares, the most", 11: "price, the largest fall" }[sorted]} first.` : chosen === "late" ? "The newest filing first." : chosen === "mine" ? "" : `Largest first. We rate ${rows.length.toLocaleString("en-US")} companies. Press one to see why.`}</p><div class="ns-pills" role="group" aria-label="Which companies">${kinds.map(([key, name]) => `<button data-kind="${key}" aria-pressed="${!typed && key === chosen}">${name}</button>`).join("")}</div>
            <div class="ns-row ns-head"${fits.length ? "" : " hidden"}><span>Company</span><span class="ns-by">Sort by</span><span class="ns-cause">Main Reasons</span>${[[5, "Shares, 1 Year"], [11, "Price, 1 Year"], [4, "Cash Until"]].map(([place, name]) => `<button data-sort="${place}"${place === sorted ? ' aria-pressed="true"' : ""}>${name}</button>`).join("")}<i></i></div>
            ${fits.slice(0, many).map((one) => `<button class="ns-row" data-company="${safe(one[0])}"><span class="ns-who">${logo(one[0])}<span><b><s>${safe(short(one[1]))}</s><u>${safe(one[0])}</u></b><small>${one[2] === 3 && chosen !== "mine" && !typed ? "" : tag(one[2])}<span>${safe(one[0])}</span>${one[3] ? `<span class="ns-worth">, ${dollars(one[3])}</span>` : ""}<em>${wide ? "" : reason(one).replace(/^.*x the shares, often/, "Often")}</em></small></span></span><span class="ns-cause"><i class="ns-${KINDS[one[2]]}"></i><span>${reason(one)}${one[2] && reasons(one)[1] ? `<small>${reasons(one)[1]}</small>` : ""}</span></span><span data-name="New shares" class="ns-grew"><span>${one[5] > 1.005 ? `<i style="width:${100 / Math.max(one[5], 2)}%"></i><i style="width:${Math.min(one[5] - 1, one[5] >= 2 ? 1 - 1 / one[5] : 1) * (one[5] >= 2 ? 100 : 50)}%"></i>` : ""}</span>${changeOf(one[5])}</span><span class="ns-one-year ${one[11] === null ? "" : one[11] < 1 ? "ns-red" : "ns-up"}" data-name="${one[11] === null ? "No price" : "One share"}">${one[11] === null ? (wide ? "Not known" : "No price") : moved(one[11])}</span><span data-name="Cash until"${one[4] !== null && one[4] < 12 ? ' class="ns-red"' : ""}>${until(one[10], one[4])}</span><i></i></button>`).join("")}
            ${fits.length > many ? `<button class="ns-all">Show ${Math.min(fits.length - many, MORE)} More</button> <span class="ns-calm">${many} of ${fits.length}</span>` : ""}`;
        hideMissing(list);
        mark();
    }

    // The visitor's own stocks as a line of words, the riskiest first
    async function mine() {
        const saved = ownStocks(), found = (await all()).filter((one) => saved.has(one[0])).sort((one, other) => other[2] - one[2] || other[3] - one[3]);
        const tries = (await all()).filter((one) => lead.includes(one[0])).sort((one, other) => lead.indexOf(one[0]) - lead.indexOf(other[0]));
        const news = found.filter((one) => one[7] && one[7] >= late()).sort((one, other) => other[7].localeCompare(one[7]));
        box.classList.toggle("ns-try", !found.length);
        fresh.hidden = !news.length;
        fresh.innerHTML = news.length ? `<b>New this month:</b> ${news.slice(0, 3).map((one) => `<button data-company="${safe(one[0])}">${safe(short(one[1]))}</button> filed on ${day(one[7]).split(",")[0]}`).join(", ")}${news.length > 3 ? ` and ${news.length - 3} more of your stocks` : ""}.` : "";
        own.hidden = Boolean(found.length);
        own.innerHTML = `<span>Try</span>${tries.map((one) => `<button data-company="${safe(one[0])}"><i class="ns-${KINDS[one[2]]}"></i>${safe(short(one[1]))}</button>`).join("")}`;
        owned = found;
        unrated = [...saved].filter((ticker) => !found.some((one) => one[0] === ticker));
    }

    const matches = async (text) => (await all()).map((one) => [one, one[0].toLowerCase() === text ? 0 : one[1].toLowerCase().startsWith(text) ? 1 : text.length > 2 && one[1].toLowerCase().includes(` ${text}`) ? 2 : 9]).filter(([, rank]) => rank < 9).sort((one, other) => one[1] - other[1]).slice(0, 5).map(([one]) => one);
    async function offer() {
        const text = field.value.trim().toLowerCase(), fits = text ? await matches(text).catch(() => []) : [];
        if (field.value.trim().toLowerCase() !== text || document.activeElement !== field) return;
        offers.innerHTML = fits.map((one) => `<button type="button" data-company="${safe(one[0])}">${logo(one[0])}<b>${safe(one[1])}</b><small>${safe(one[0])}</small></button>`).join("");
        offers.hidden = !fits.length;
        hideMissing(offers);
    }
    search.addEventListener("input", () => { many = FIRST; draw(); });
    search.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); event.stopPropagation(); box.querySelector(".ns-find2").requestSubmit(); } }); // before page.js takes the cursor out of the box
    box.querySelector(".ns-find2").onsubmit = async (event) => { // opens the one that fits best
        event.preventDefault();
        const text = search.value.trim();
        if (!text) { search.focus(); return; }
        const ticker = (await matches(text.toLowerCase()).catch(() => []))[0]?.[0] ?? text.toUpperCase();
        search.blur();
        search.value = "";
        draw();
        show(ticker);
    };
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
        else if (tab) go(tab);
        else if (target.closest("[data-card]")) pick(Number(target.closest("[data-card]").dataset.card));
        else if (target.closest(".ns-back")) go(before);
        else if (target.closest("[data-sort]")) { const place = Number(target.closest("[data-sort]").dataset.sort); sorted = sorted === place ? 0 : place; draw(); }
        else if (kind) { sorted = 0; search.value = ""; chosen = kind; many = FIRST; if (!box.querySelector(".ns-one").hidden) { go("list"); search.scrollIntoView({ block: "start" }); } draw(); }
        else if (target.closest(".nr-all")) { box.querySelector(".nr-largest").classList.add("every"); target.closest(".nr-all").remove(); }
        else if (target.closest(".ns-all")) { many += MORE; draw(); }
    });
    const words = new URLSearchParams(location.search), asked = words.get("company"), view = words.get("view");
    const wanted = asked || view === "company" ? "one" : view === "record" ? "record" : "list"; // ?view=list is the address this tab had before it came first
    open(wanted);
    const after = async () => {
        const place = box.querySelector(".ns-followed");
        place.innerHTML = followedOf(new Map((await all()).map((one) => [one[0], one[1]])));
        hideMissing(place);
    };
    mine().then(() => (Promise.all([after(), first(), asked ? show(asked.toUpperCase(), false) : start()]))).then(draw).then(mark).catch((error) => { console.error(error); card.innerHTML = "<p>The ratings didn't load. Please try again.</p>"; });
}
