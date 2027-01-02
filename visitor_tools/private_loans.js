// The page Private Loans: its start, one loan (?loan=) and one fund (?fund=), drawn from the file that fetch_private_loans.py makes.
// Blue always means lower than the other managers and orange higher. Neither is good or bad, so they are never red or green.

const NEAR = 1, FAR = 5, HIGH = 95, FIRST = 6, ROWS = 10, FEWEST = 20;
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const COUNTS = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
const TRIED = ["petvet-care-centers", "medallia", "arcc", "obdc"];
const safe = (text) => String(text).replace(/[&<>"]/g, (letter) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[letter]);
const usd = (value) => `$${Math.round(value)}`;
const cents = (value) => `$${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const money = (millions) => (millions >= 999.5 ? `$${(millions / 1000).toFixed(1)}B` : `$${Math.round(millions) || "under 1"}M`);
const month = (day) => `${MONTHS[+day.slice(5, 7) - 1]} ${day.slice(0, 4)}`;
const short = (day) => `${MONTHS[+day.slice(5, 7) - 1].slice(0, 3)} ${day.slice(0, 4)}`;
const middle = (values) => { const all = [...values].sort((a, b) => a - b), at = all.length >> 1; return all.length % 2 ? all[at] : (all[at - 1] + all[at]) / 2; };
const plural = (count, one, many = `${one}s`) => `${count.toLocaleString("en-US")} ${count === 1 ? one : many}`;
const range = (values) => (Math.round(values[0]) === Math.round(values.at(-1)) ? usd(values[0]) : `${usd(values[0])} to ${usd(values.at(-1))}`);
const share = ([part, whole]) => Math.round((part / whole) * 100);
const dots = (red, calm) => `<div class="pl-dots${calm ? " calm" : ""}" aria-hidden="true">${Array.from({ length: 100 }, (_, at) => `<i${at < red ? ' class="r"' : ""}></i>`).join("")}</div>`;
// A difference per $100 lent, in the words and colors of the whole page. Rounded values are compared, so that no row shows $97, $98 and "$2"
const apart = (value, others) => {
    const gap = Math.round(value) - Math.round(others);
    return Math.abs(value - others) < NEAR || !gap ? '<span class="pl-tag no">Same</span>' : `<span class="pl-tag ${gap < 0 ? "lo" : "hi"}">${gap < 0 ? "−" : "+"}$${Math.abs(gap)}</span>`;
};
const back = '<a class="pl-back" href="private-loans?tab=compare" target="_self" data-plain>‹ All Private Loans</a>';

function prepared(data) {
    const last = data.quarters.length - 1;
    for (const loan of data.loans) {
        loan.lines = Object.entries(loan.v).map(([at, values]) => ({ name: data.managers[at], at: +at, v: [...Array(loan.from).fill(null), ...values] }));
        loan.now = loan.lines.filter((line) => line.v[last] !== null).sort((a, b) => b.v[last] - a.v[last]);
        loan.values = loan.now.map((line) => line.v[last]).reverse();
        const [top] = loan.now, others = middle(loan.now.slice(1).map((line) => line.v[last]));
        loan.high = top.v[last] >= HIGH && top.v[last] <= 101 && top.v[last] - others >= FAR;
        loan.funds = [];
    }
    for (const fund of data.funds) {
        for (const [at, value, others, par, count] of fund.rows) data.loans[at].funds.push({ fund, value, others, par, count });
        fund.name = fund.t ? `${fund.n} (${fund.t})` : fund.n;
        fund.low = fund.rows.filter((row) => row[1] - row[2] <= -NEAR).length;
        fund.up = fund.rows.filter((row) => row[1] - row[2] >= NEAR).length;
        fund.same = fund.rows.length - fund.low - fund.up;
        fund.part = fund.own ? fund.more / fund.own : null; // of what belongs to its owners
    }
    return data;
}

const report = (fund) => `https://www.sec.gov/Archives/edgar/data/${fund.report}/`;
const loanLink = (loan) => `<a href="private-loans?loan=${loan.id}" target="_self" data-plain>${safe(loan.n)}</a>`;
const fundLink = (fund, name = fund.n) => `<a href="private-loans?fund=${fund.id}" target="_self" data-plain>${safe(name)}</a>`;

const words = (data) => `<details><summary>What These Words Mean</summary><p><b>Value of $84.</b> For each $100 lent, the manager thinks that the loan is worth $84 today. These loans aren't traded on a market, so each manager makes an estimate every quarter.</p>
<p><b>Manager.</b> The firm that runs one or more funds. Its funds count once, by their middle value. <b>The others.</b> The middle value of the other managers that hold the same loan. <b>Same.</b> Less than $1 apart.</p></details>
<details><summary>How We Know It Is the Same Loan</summary><p>The company, the interest margin and the loan's rank if the company fails must be the same. Interest, cost and end date must be close where they are stated. We compared 45 loans with the funds' original reports, and the SEC's data matched. A few matches may still be wrong.</p>
<p>Left out: loans in other currencies, credit lines, loans that are paid out later, small loans whose value is lost in rounding, and values more than $30 apart, which were slips in every case that we read.</p></details>
<details><summary>What This Doesn't Prove</summary><p>A different value isn't a wrong value. Managers can know different things about a company, and none of them has to be right. We counted what followed after the fact, not by a rule that we wrote down before. Loans that were repaid, sold or changed within the year can't be followed.</p>
<p>We don't rank managers. Those that were early to cut a value in the first two years were not the early ones later.</p></details>
<p class="pl-src"><small>Source: the funds' own reports to the SEC, September 2022 to ${month(data.quarters.at(-1))}, matched and counted by BullArrow. Only funds that report as business development companies.</small></p>`;

// ---------------------------------------------------------------- the start

function strip(loan, low) {
    const place = (value) => Math.max(0, Math.min(100, ((value - low) / (101 - low)) * 100)), first = loan.values[0], top = loan.values.at(-1);
    return `<div class="pl-strip" role="img" aria-label="Values from ${usd(first)} to ${usd(top)}"><i style="left:${place(first)}%;width:${place(top) - place(first)}%"></i>${loan.values.map((value, at) => `<u class="${at === loan.values.length - 1 ? "hi" : ""}" style="left:${place(value)}%"></u>`).join("")}<span style="left:${place(first)}%">${usd(first)}</span><span class="pl-hi" style="left:${place(top)}%">${usd(top)}</span></div>`;
}

const mix = (fund) => `<div class="pl-mix" role="img" aria-label="${fund.low} lower, ${fund.same} the same, ${fund.up} higher"><i class="lo" style="flex:${fund.low}"></i><i class="no" style="flex:${fund.same}"></i><i class="hi" style="flex:${fund.up}"></i></div>`;
const perShare = (fund) => fund.share * fund.part;
const percent = (part) => `${Math.abs(part) < 0.00005 ? "" : part < 0 ? "−" : "+"}${Math.abs(part * 100).toFixed(2)}%`;
const signed = (value, digits = 2) => (Math.abs(value) < 0.5 / 10 ** digits ? `$${(0).toFixed(digits)}` : `${value < 0 ? "−" : "+"}$${Math.abs(value).toFixed(digits)}`);

function start(data) {
    const high = data.loans.filter((loan) => loan.high), listed = data.funds.filter((fund) => fund.t && fund.share && fund.rows.length >= 5).sort((a, b) => Math.abs(b.part) - Math.abs(a.part)), odds = share(data.cuts.far), usual = share(data.cuts.same), far = data.far.at(-1) * 100, before = data.far.at(-5) * 100;
    const near = Math.round(data.near * 100), small = listed.filter((fund) => Math.abs(fund.part) < .01).length, day = month(data.quarters.at(-1));
    const floor = Math.max(80, Math.min(...high.map((loan) => loan.values[0])) - 1);
    const axis = `<div class="pl-strip axis">${[80, 85, 90, 95, 100].filter((value) => value >= floor).map((value) => `<span${value % 10 ? ' class="pl-hide"' : ""} style="left:${((value - floor) / (101 - floor)) * 100}%">$${value}</span>`).join("")}</div>`;
    const parts = [["same", near, "within $1"], ["some", 100 - near - Math.round(far), "$1 to $5 apart"], ["most", Math.round(far), `$5 or more apart${Math.round(far) > Math.round(before) ? `, up from ${Math.round(before)} a year ago` : ""}`]];
    const example = high.length ? high.reduce((best, loan) => (loan.par > best.par ? loan : best)) : null;
    const tried = TRIED.map((id) => data.loans.find((loan) => loan.id === id) ?? data.funds.find((fund) => fund.id === id)).filter(Boolean);
    return `<div class="pl pl-start"><div class="pl-find"><input type="text" autocomplete="off" role="combobox" aria-expanded="false" aria-label="Search the loans and funds" placeholder="Search ${data.loans.length.toLocaleString("en-US")} loans and ${data.funds.length} funds"><div class="pl-hits" hidden></div></div>
<p class="pl-try">Try ${tried.map((one) => (one.rows ? fundLink(one) : loanLink(one))).join("")}</p>${fundCheckCard(data)}
<div class="pl-two pl-wide"><div class="pl-col"><section class="pl-b pl-lead1"><h2>Loans Valued Far Above Other Managers Were Cut About ${Math.round(odds / usual)} Times as Often</h2><p>$100 is full value. We followed loans that a manager valued at $95 or more, and counted how many it cut by $5 or more within a year.</p>
<div class="pl-odds"><div><p class="pl-big">${odds} in 100</p><p>were cut when other managers were $5 or more lower</p>${dots(odds)}<small>${data.cuts.far[0]} of ${data.cuts.far[1]} companies</small></div><div><p class="pl-big">${usual} in 100</p><p>were cut when other managers said about the same</p>${dots(usual)}<small>${data.cuts.same[0]} of ${data.cuts.same[1].toLocaleString("en-US")} companies</small></div></div>
<p class="pl-end"><b>A warning, not a rule.</b> ${100 - odds} in 100 were not cut, and ${data.cuts.far[1]} companies are few. Most of the difference came after September 2024.</p></section></div><div class="pl-col"><section class="pl-b"><h2>Usually Managers Agree</h2><p>From the lowest to the highest value of the same loan, per $100 lent, in ${day}.</p><div class="pl-bar" aria-hidden="true">${parts.map(([kind, count]) => `<i class="${kind}" style="flex:${count}"></i>`).join("")}</div><div class="pl-parts">${parts.map(([kind, count, text]) => `<div><i class="${kind}"></i><b>${count} in 100</b><span>${text}</span></div>`).join("")}</div></section></div></div>
<div class="pl-two pl-even"><section class="pl-b"><h2>Loans Where One Manager Is Far Higher Now</h2><p>${plural(high.length, "loan")} in ${day}, the largest first. Each dot is a manager.</p>${example ? "" : "<p>None this quarter.</p>"}
<div class="pl-table"><table class="pl-watch" data-first="${FIRST}"><thead><tr><th>Company</th><th style="width:54%">${axis}</th></tr></thead><tbody>${high.map((loan) => `<tr><td>${loanLink(loan)}<small>${money(loan.par)}, highest: ${safe(loan.now[0].name)}</small></td><td>${strip(loan, floor)}</td></tr>`).join("")}</tbody></table></div></section>
<section class="pl-b"><h2>Most Funds Would Barely Change</h2><p>Using other managers' values, ${small} of ${listed.length} listed funds would be worth less than 1% more or less. The largest change first.</p><p class="pl-key"><span><i class="lo"></i>Below other managers</span><span><i class="no"></i>Same</span><span><i class="hi"></i>Above</span></p>
<div class="pl-table"><table data-first="${FIRST}"><thead><tr><th>Fund</th><th class="pl-hide" style="width:30%;text-align:left">Its Loans</th><th>A Share Would Change By</th></tr></thead><tbody>${listed.map((fund) => `<tr><td>${fundLink(fund)}<small>${fund.t}, ${fund.rows.length} loans</small><div class="pl-only" style="margin-top:.4rem">${mix(fund)}<small>${fund.low} below, ${fund.up} above</small></div></td><td class="pl-hide">${mix(fund)}<small style="text-align:left;margin-top:.25rem">${fund.low} below, ${fund.up} above</small></td><td><b>${percent(fund.part)}</b><small>${cents(fund.share)} to ${cents(fund.share + perShare(fund))}</small></td></tr>`).join("")}</tbody></table></div><small style="margin-top:.6rem">The first amount is the value of a share that the fund reported for ${day}, the second is with other managers' values. Percentages are counted before rounding to cents.</small></section></div>
${words(data)}</div>`;
}

function search(data, root) {
    const field = root.querySelector(".pl-find input"), hits = root.querySelector(".pl-hits");
    const plain = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
    const all = [...data.funds.map((fund) => [plain(fund.name), `private-loans?fund=${fund.id}`, fund.name, `Fund, ${plural(fund.rows.length, "loan")}`]), ...data.loans.map((loan) => [plain(loan.n), `private-loans?loan=${loan.id}`, loan.n, `${loan.now.length} managers${data.loans.some((other) => other !== loan && other.n === loan.n) ? `, ${loan.sp / 100}% margin` : ""}`])];
    let on = 0;
    const show = () => {
        const asked = plain(field.value);
        hits.hidden = !asked;
        field.setAttribute("aria-expanded", String(!!asked));
        const found = all.filter(([name]) => name.includes(asked)).sort((a, b) => b[0].startsWith(asked) - a[0].startsWith(asked)).slice(0, 8);
        on = Math.min(on, Math.max(found.length - 1, 0));
        hits.innerHTML = found.map(([, link, name, about], at) => `<a class="${at === on ? "on" : ""}" href="${link}" target="_self" data-plain><b>${safe(name)}</b><small>${about}</small></a>`).join("") || `<p>No match. Only loans that at least two managers hold are here.</p>`;
    };
    field.addEventListener("input", () => { on = 0; show(); });
    field.addEventListener("focus", show);
    field.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") { on = Math.max(0, on + (event.key === "ArrowDown" ? 1 : -1)); show(); event.preventDefault(); }
        if (event.key === "Enter") hits.querySelector("a.on")?.click();
        if (event.key === "Escape") hits.hidden = true;
    });
    root.addEventListener("pointerdown", (event) => { if (!event.target.closest(".pl-find")) hits.hidden = true; });
}

// ---------------------------------------------------------------- one loan

// The first time that two managers were $5 or more apart, and what came of it
function story(loan, quarters) {
    const last = quarters.length - 1, at = (quarter) => loan.lines.filter((line) => line.v[quarter] !== null).sort((a, b) => b.v[quarter] - a.v[quarter]);
    const first = quarters.findIndex((_, quarter) => { const now = at(quarter); return now.length > 1 && now[0].v[quarter] - now.at(-1).v[quarter] >= FAR - 0.05; });
    if (first < 0) return null;
    const now = at(first), high = now[0], low = now.at(-1);
    const closed = quarters.findIndex((_, quarter) => quarter > first && high.v[quarter] !== null && low.v[quarter] !== null && Math.abs(high.v[quarter] - low.v[quarter]) < NEAR);
    return { first, high, low, closed, last };
}

function told(loan, found, quarters) {
    const { first, high, low, closed, last } = found, steps = [[first, `${safe(low.name)} says <b class="pl-lo">${usd(low.v[first])}</b>, ${safe(high.name)} <b class="pl-hi">${usd(high.v[first])}</b>.`]];
    const change = (line, to) => { const gap = Math.round(line.v[to]) - Math.round(line.v[first]); return gap ? `${safe(line.name)} had ${gap < 0 ? "cut" : "raised"} its value by $${Math.abs(gap)}` : `${safe(line.name)} hadn't changed`; };
    let title = `${safe(low.name)} and ${safe(high.name)} Still Disagree`, lead = "They were the first to be $5 or more apart. How it ends isn't known yet.";
    if (closed > 0) {
        const one = Math.round(high.v[closed]) === Math.round(low.v[closed]) ? `both at <b>${usd(high.v[closed])}</b>` : `at <b>${usd(low.v[closed])}</b> and <b>${usd(high.v[closed])}</b>`;
        const down = high.v[first] - high.v[closed], up = low.v[closed] - low.v[first], gap = high.v[first] - low.v[first];
        title = down >= .6 * gap && up < .6 * gap ? `${safe(high.name)} Came Down to ${safe(low.name)}'s Value` : up >= .6 * gap && down < .6 * gap ? `${safe(low.name)} Came Up to ${safe(high.name)}'s Value` : `${safe(low.name)} and ${safe(high.name)} Met in Between`;
        lead = `They were the first to be $5 or more apart. It took ${(closed - first) * 3} months until they agreed.`;
        steps.push([closed, `They are ${one}. ${change(high, closed)}, ${change(low, closed)}.`]);
    } else if (high.v[last] === null || low.v[last] === null) {
        const gone = high.v[last] === null ? high : low;
        title = `How It Went On Between ${safe(low.name)} and ${safe(high.name)}`;
        lead = `We can't match ${safe(gone.name)}'s loan any more, so nobody can see how this gap ended.`;
    }
    if (last > Math.max(first, closed)) {
        const step = (line) => (line.v[last - 1] == null ? 0 : Math.round(line.v[last]) - Math.round(line.v[last - 1])), rose = [...loan.now].sort((a, b) => step(b) - step(a))[0];
        steps.push([last, `All ${loan.now.length} managers: <b>${range(loan.values)}</b>.${step(rose) >= 2 ? ` ${safe(rose.name)} raised its value by $${step(rose)} since ${short(quarters[last - 1])}.` : ""}`]);
    }
    return `<section class="pl-b"><h2>${title}</h2><p>${lead}</p><dl class="pl-steps">${steps.map(([quarter, text]) => `<div><dt>${short(quarters[quarter])}</dt><dd>${text}</dd></div>`).join("")}</dl></section>`;
}

// Who went below $95 first, where that quarter is known because the value stood at $95 or more in the quarter before
function crossings(loan) {
    return loan.now.map((line) => ({ name: line.name, at: line.v.findIndex((value, quarter) => value !== null && value < HIGH && (line.v[quarter - 1] ?? 0) >= HIGH) })).filter((one) => one.at > 0 && loan.lines.find((line) => line.name === one.name).v.slice(0, one.at).every((value) => value === null || value >= HIGH)).sort((a, b) => a.at - b.at);
}

const listed = (names) => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]);
const crossedAt = (crossed, at) => listed(crossed.filter((one) => one.at === at).map((one) => safe(one.name)));

// The main finding about a loan in one sentence
function finding(data, loan) {
    const last = data.quarters.length - 1, crossed = crossings(loan), year = loan.now.filter((line) => line.v[last - 4] != null), cut = year.filter((line) => line.v[last] - line.v[last - 4] <= -NEAR);
    if (crossed.length > 1 && crossed.at(-1).at > crossed[0].at) return `${crossedAt(crossed, crossed[0].at)} went below $95 first, in ${month(data.quarters[crossed[0].at])}. ${crossedAt(crossed, crossed.at(-1).at)} did so last, ${(crossed.at(-1).at - crossed[0].at) * 3} months later.`;
    if (year.length > 1 && cut.length === year.length) return `All ${year.length} managers that we can follow for a year have cut their value.`;
    return "";
}

function meaning(data, loan) {
    const last = data.quarters.length - 1, usual = share(data.cuts.same), odds = share(data.cuts.far), top = loan.now[0];
    if (loan.high) return `<section class="pl-b"><h2>How Often Such a High Value Is Cut</h2><p>${safe(top.name)} says ${usd(top.v[last])}, far above the others. In the past ${odds} in 100 such values were cut by $5 or more within a year. Where managers agreed it was ${usual} in 100.</p>${dots(odds)}<small>${data.cuts.far[0]} of ${data.cuts.far[1]} companies, so few that this is a hint, not a forecast.</small></section>`;
    const gap = loan.values.at(-1) - loan.values[0];
    const weighs = loan.funds.filter((one) => one.fund.all).map((one) => ({ ...one, part: (one.par * one.value) / one.fund.all })).sort((a, b) => b.part - a.part).slice(0, 4);
    const means = `<section class="pl-b"><h2>Where This Loan Weighs Most</h2><p>Its part of everything a fund holds. ${weighs.length ? `For the first one, a further cut of $10 would take about ${((weighs[0].part / weighs[0].value) * 10).toFixed(2)}% off that.` : ""}</p><dl class="pl-steps even">${weighs.map((one) => `<div><dt>${fundLink(one.fund, one.fund.name)}</dt><dd>${one.part < 0.095 ? one.part.toFixed(2) : one.part.toFixed(1)}%</dd></div>`).join("")}</dl><small>A later cut doesn't prove that the earlier value was wrong. Managers can know different things.</small></section>`;
    if (gap < NEAR && loan.values[0] >= HIGH) return `<section class="pl-b"><h2>How Often Is an Agreed Value Cut?</h2><p>In the past ${usual} in 100 values of $95 or more were cut by $5 or more within a year, although the others said the same.</p>${dots(usual)}<small>${data.cuts.same[0]} of ${data.cuts.same[1].toLocaleString("en-US")} companies. Agreeing doesn't make a loan safe.</small></section>${means}`;
    return means;
}
const line_now = (loan, name) => loan.now.some((line) => line.name === name);

function loanPage(data, loan) {
    const held = (line) => loan.funds.filter((one) => one.fund.m === line.at).sort((a, b) => b.par - a.par);
    const last = data.quarters.length - 1, gap = loan.values.at(-1) - loan.values[0], count = loan.now.length, found = story(loan, data.quarters), same = data.loans.filter((other) => other !== loan && other.n === loan.n);
    const most = [...loan.now].map((line) => ({ line, par: held(line).reduce((sum, one) => sum + one.par, 0) })).sort((a, b) => b.par - a.par)[0], part = most.par / loan.par;
    const spread = Math.round(loan.values.at(-1)) - Math.round(loan.values[0]), apart = Math.round(data.far.at(-1) * 100), near = Math.round(data.near * 100);
    const typical = middle(data.loans.map((one) => middle(one.values))), now = middle(loan.values), under = data.loans.filter((one) => middle(one.values) < now - 0.05).length / data.loans.length;
    const facts = [[`${usd(now)} Middle Value`, `among these managers. A typical loan here stands at ${usd(typical)}${now < typical - 2 ? `, and ${under < 0.01 ? "fewer than 1" : `only ${Math.round(under * 100)}`} in 100 are lower` : ""}`], gap < NEAR ? ["Agreed", `less than $1 between the highest and the lowest value, as at ${near} in 100 loans`] : [`$${Math.max(1, spread)} Gap`, `between the lowest and the highest value. ${gap >= FAR ? `Only ${apart} in 100 loans are $5 or more apart` : `${near} in 100 loans are within $1`}`],
        [loan.rate ? `${loan.rate}%` : `${loan.sp / 100}%`, loan.rate ? `interest a year: the base rate and ${loan.sp / 100} points more` : "interest above the base rate"],
        [money(loan.par), `lent by these funds${part >= .5 && count > 2 ? `, ${Math.round(part * 100)}% of it by ${safe(most.line.name)}` : ""}${loan.end ? `. Due ${short(loan.end)}` : ""}`]];
    const quarters = [last - 8, last - 4, last - 1].filter((at) => at >= loan.from), cut = loan.now.some((line) => line.v[last] < HIGH);
    const since = (line) => { const at = line.v.findIndex((value) => value !== null && value < HIGH), first = line.v.findIndex((value) => value !== null); return at < 0 ? "–" : `${at === first ? "By " : ""}${short(data.quarters[at])}`; };
    const aside = (found ? told(loan, found, data.quarters) : "") + meaning(data, loan);
    const change = (line) => { const then = line.v[last - 4]; if (then == null) return '<span class="pl-tag no">–</span>'; const gap = Math.round(line.v[last]) - Math.round(then); return gap < 0 ? `<span class="pl-fell">−$${-gap}</span>` : gap > 0 ? `<span class="pl-rose">+$${gap}</span>` : "$0"; };
    const chart = `<section class="pl-b pl-fill"><h2>What Each Manager Said, Quarter by Quarter</h2><p>$100 means full value. A lower one means doubts about being paid back, or interest that is too low for the risk.<span class="pl-hide"> Press a name to follow it.</span></p><label class="pl-pick pl-only">Compare <select><option value="">Choose another manager</option>${loan.now.map((line) => `<option value="${line.at}">${safe(line.name)} ${usd(line.v[last])}</option>`).join("")}</select></label><p class="pl-key pl-only" data-key></p><div class="pl-chart"><svg role="img" aria-label="Value by manager and quarter. The same numbers stand in the table below."></svg><div class="pl-tip" hidden></div></div><small>The scale doesn't start at $0.</small></section>`;
    return `<div class="pl pl-one">${back}<h1>${safe(loan.n)}</h1><p class="pl-say">${loan.values.at(-1) < HIGH ? `All ${(COUNTS[count] ?? String(count)).toLowerCase()} managers value this loan well below what was lent: <b>${range(loan.values)}</b> for each $100.` : `${COUNTS[count] ?? count} managers value this loan at <b>${range(loan.values)}</b> for each $100 lent.`}</p><p class="pl-lead">Values of ${month(data.quarters.at(-1))}. ${loan.i ? `${loan.i}. ` : ""}${finding(data, loan)}</p>
<div class="pl-facts" style="--n:4">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>
${aside ? `<div class="pl-two pl-wide"><div class="pl-col">${chart}</div><div class="pl-col">${aside}</div></div>` : chart}
<section class="pl-b"><h2>All Managers</h2><p>The highest value first.</p><table><thead><tr><th>Manager and Its Funds</th>${quarters.map((at) => `<th class="pl-hide">${short(data.quarters[at])}</th>`).join("")}<th>${short(data.quarters[last])}</th><th>In a Year</th>${cut ? "<th>First Below $95</th>" : ""}<th class="pl-hide">Amount Lent</th></tr></thead><tbody>${loan.now.map((line) => { const funds = held(line), lent = money(funds.reduce((sum, one) => sum + one.par, 0)), more = (shown) => (funds.length > shown ? ` and ${funds.length - shown} more` : ""); return `<tr><td><b>${safe(line.name)}</b><small class="pl-hide">${funds.slice(0, 2).map((one) => fundLink(one.fund)).join(", ")}${more(2)}</small><small class="pl-only pl-names">${lent}, <button type="button" data-names aria-expanded="false">${plural(funds.length, "fund")}</button><span hidden>${funds.map((one) => `<br>${fundLink(one.fund)}`).join("")}</span></small></td>${quarters.map((at) => `<td class="pl-hide">${line.v[at] == null ? "–" : usd(line.v[at])}</td>`).join("")}<td><a href="${report(funds[0].fund)}" target="_blank" rel="noopener noreferrer"><b>${usd(line.v[last])}</b></a></td><td>${change(line)}</td>${cut ? `<td>${since(line)}</td>` : ""}<td class="pl-hide">${lent}<small>${Math.round((funds.reduce((sum, one) => sum + one.par, 0) / loan.par) * 100) || "Under 1"}%</small></td></tr>`; }).join("")}</tbody></table>
<p class="pl-src"><small>Rounded to $1. A dash or a dotted line: we couldn't match a value. "By": it was already below $95 when we first matched it. Each newest value links to the SEC report of the manager's largest fund.${same.length ? ` ${safe(loan.n)} has another loan here: ${same.map((other) => `<a href="private-loans?loan=${other.id}" target="_self" data-plain>${other.sp / 100}% margin</a>`).join(", ")}.` : ""}</small></p></section>
${words(data)}</div>`;
}

function chart(data, loan, root) {
    const svg = root.querySelector(".pl-chart svg"), tip = root.querySelector(".pl-tip"), last = data.quarters.length - 1, found = story(loan, data.quarters);
    const gap = loan.values.at(-1) - loan.values[0], pair = gap >= NEAR ? { hi: loan.now[0].at, lo: loan.now.at(-1).at } : {};
    if (found && line_now(loan, found.high.name) && line_now(loan, found.low.name)) Object.assign(pair, { hi: found.high.at, lo: found.low.at });
    let picked = null;
    const kind = (line) => (line.at === picked ? "on" : line.at === pair.hi ? "hi" : line.at === pair.lo ? "lo" : "");
    const draw = () => {
        const wide = svg.clientWidth, tall = svg.clientHeight, names = wide > 520, right = names ? 150 : 30, left = 42, top = 12, bottom = 30, from = loan.from, steps = Math.max(last - from, 1);
        const known = loan.lines.flatMap((line) => line.v).filter((value) => value !== null), low = Math.min(...known), high = Math.max(...known, 100), foot = low > 96 ? 94 : low - Math.max(1, (high - low) * 0.06), roof = high + (high - foot) * 0.03;
        const x = (quarter) => left + ((quarter - from) / steps) * (wide - left - right), y = (value) => top + ((roof - value) / (roof - foot)) * (tall - top - bottom);
        const step = roof - foot > 45 ? 20 : roof - foot > 22 ? 10 : roof - foot > 9 ? 5 : 2;
        let drawn = "";
        for (let value = 100; value >= foot; value -= step) drawn += `<line x1="${left}" x2="${wide - right}" y1="${y(value)}" y2="${y(value)}"/><text x="0" y="${y(value) + 4}">$${value}</text>`;
        const every = Math.max(1, Math.ceil(steps / (names ? 4 : 3))); // the same distance between all dates, counted from the newest
        for (let quarter = last; quarter >= from; quarter -= every) drawn += `<text x="${x(quarter)}" y="${tall - 6}" text-anchor="middle">${short(data.quarters[quarter])}</text>`;
        const order = [...loan.lines].sort((a, b) => ["", "lo", "hi", "on"].indexOf(kind(a)) - ["", "lo", "hi", "on"].indexOf(kind(b)));
        for (const line of order) {
            let path = "", gaps = "", before = null, marks = "";
            line.v.forEach((value, quarter) => {
                if (value === null) return;
                if (before !== null && quarter - before > 1) gaps += `M${x(before)} ${y(line.v[before])}L${x(quarter)} ${y(value)}`;
                path += `${before === null || quarter - before > 1 ? "M" : "L"}${x(quarter)} ${y(value)}`;
                before = quarter;
                if (kind(line) || (line.v[quarter - 1] ?? null) === null && (line.v[quarter + 1] ?? null) === null || quarter === last) marks += `<circle class="${kind(line)}" cx="${x(quarter)}" cy="${y(value)}" r="${kind(line) ? 5 : 4}"/>`;
            });
            drawn += `<path class="${kind(line)}" d="${path}"/><path class="gap ${kind(line)}" d="${gaps}"/>${marks}`;
        }
        const marked = names ? loan.now : [];
        if (marked.length) {
            const ends = marked.map((line) => ({ line, y: y(line.v[last]) })).sort((a, b) => a.y - b.y);
            for (let round = 0; round < 80; round += 1) for (let at = 1; at < ends.length; at += 1) { const near = 21 - (ends[at].y - ends[at - 1].y); if (near > 0) { ends[at].y += near / 2; ends[at - 1].y -= near / 2; } }
            const move = Math.min(0, tall - bottom - ends.at(-1).y) + Math.max(0, top - ends[0].y);
            for (const { line, y: at } of ends) drawn += `<path class="tie" d="M${x(last) + 7} ${y(line.v[last])}L${wide - right + (names ? 20 : 10)} ${at + move}"/><text data-line="${line.at}" class="${kind(line)}" x="${wide - right + (names ? 24 : 12)}" y="${at + move + 4}">${safe(line.name)} ${usd(line.v[last])}</text>`;
        }
        svg.innerHTML = `${drawn}<line class="now" y1="${top}" y2="${tall - bottom}" visibility="hidden"/>`;
        svg.onpointermove = svg.onpointerdown = (event) => {
            const quarter = Math.max(from, Math.min(last, Math.round(from + ((event.offsetX - left) / (wide - left - right)) * steps))), hair = svg.querySelector(".now");
            tip.innerHTML = `<b>${short(data.quarters[quarter])}</b>${loan.lines.filter((line) => line.v[quarter] !== null).sort((a, b) => b.v[quarter] - a.v[quarter]).map((line) => `<br>${kind(line) ? `<b class="${{ lo: "pl-lo", hi: "pl-hi" }[kind(line)] ?? ""}">${safe(line.name)} ${usd(line.v[quarter])}</b>` : `${safe(line.name)} ${usd(line.v[quarter])}`}`).join("")}`;
            tip.hidden = false;
            hair.setAttribute("visibility", "visible"); hair.setAttribute("x1", x(quarter)); hair.setAttribute("x2", x(quarter));
            tip.style.top = "4px"; tip.style.left = `${Math.max(0, x(quarter) + (quarter - from > steps / 2 ? -tip.offsetWidth - 12 : 12))}px`;
        };
        svg.onpointerleave = () => { tip.hidden = true; svg.querySelector(".now").setAttribute("visibility", "hidden"); };
        root.querySelector(".pl-pick select").value = picked ?? "";
        root.querySelector("[data-key]").innerHTML = [...order].reverse().filter((line) => kind(line) && line.v[last] !== null).map((line) => `<span><i class="${kind(line)}"></i>${safe(line.name)} ${usd(line.v[last])}</span>`).join("");
    };
    root.addEventListener("click", (event) => { const names = event.target.closest("[data-names]"); if (names) { const more = names.nextElementSibling; more.hidden = !more.hidden; names.setAttribute("aria-expanded", String(!more.hidden)); } const button = event.target.closest("[data-line]"); if (button) { picked = picked === +button.dataset.line ? null : +button.dataset.line; draw(); } });
    root.querySelector(".pl-pick select").addEventListener("change", (event) => { picked = event.target.value === "" ? null : +event.target.value; draw(); });
    new ResizeObserver(draw).observe(svg);
}

// ---------------------------------------------------------------- one fund

const STEPS = [["$5 or more", -99, -5, "lo"], ["$2 to $5", -5, -2, "lo"], ["$1 to $2", -2, -1, "lo"], ["Within $1", -1, 1, "no"], ["$1 to $2", 1, 2, "hi"], ["$2 to $5", 2, 5, "hi"], ["$5 or more", 5, 99, "hi"]];

function fundPage(data, fund) {
    const gaps = fund.rows.map((row) => row[1] - row[2]), bars = STEPS.map(([, low, high, kind]) => gaps.filter((gap) => (kind === "lo" ? gap > low && gap <= high : kind === "hi" ? gap >= low && gap < high : gap > low && gap < high)).length), most = Math.max(...bars);
    const name = fund.t ? fund.n : "This fund", change = fund.part === null ? null : perShare(fund), up = fund.more >= 0, part = fund.part === null ? "" : `${Math.abs(fund.part * 100).toFixed(Math.abs(fund.part) < 0.0095 ? 2 : 1)}%`;
    const price = fund.share && data.prices?.[fund.t], off = price ? Math.round((price / fund.share - 1) * 100) : 0;
    const seen = fund.all ? Math.round((fund.worth / fund.all) * 100) : null;
    const known = data.funds.filter((one) => one.share && data.prices?.[one.t]).map((one) => data.prices[one.t] / one.share - 1), usual = Math.round(middle(known) * 100), side = (value) => (value ? `${Math.abs(value)}% ${value < 0 ? "below" : "above"}` : "the same as");
    const filed = `<a href="${report(fund)}" target="_blank" rel="noopener noreferrer">SEC report, ${short(data.quarters.at(-1))}</a>`, shares = fund.t && fund.share;
    const effect = shares ? [[cents(fund.share), `a share is the value that the fund reports. ${filed}`], [cents(fund.share + change), `a share with other managers' values, ${part} ${up ? "more" : "less"}`]]
        : [[part ? `${up ? "+" : "−"}${part}` : `${up ? "+" : "−"}${money(Math.abs(fund.more))}`, `with other managers' values: the fund would be worth ${money(Math.abs(fund.more))} ${up ? "more" : "less"}`]];
    const some = fund.rows.length >= 5 && fund.part !== null, where = seen ? `On the ${seen}% we can check` : "Where we can compare", verdict = !some ? "Too few shared loans to say how it values them." : `${where}, its loan values are ${Math.abs(fund.part) < .005 ? "close to" : `a little ${up ? "lower" : "higher"} than`} other managers'.`;
    const [others, own, neither, total] = fund.moved, bar = (text, count) => `<div><b>${count}</b><span>${text}</span><i style="width:${(count / total) * 100}%"></i></div>`;
    const past = total >= FEWEST ? `<p>${total} loans were $2 or more from other managers' value. A year later:</p><div class="pl-moved">${bar("Others moved to this fund's value", others)}${bar("This fund moved to theirs", own)}${bar("Neither, or both moved", neither)}</div><small>${total} loans are too few to say who is usually right. Counted when at least 60% of the gap closed.</small>` : `<p style="margin-top:.6rem;color:inherit">${total ? `We could follow only ${plural(total, "loan")} that differed by $2 or more` : "No loan that differed by $2 or more could be followed"} for a year. That is too few to say anything about what usually happens next, so we don't show a count.</p>`;
    const facts = [...effect, ...(price ? [[off ? `${Math.abs(off)}% ${off < 0 ? "Below" : "Above"}` : "No Gap", `the reported value: what a share cost on the stock market, ${cents(price)} on ${short(data.priceDay).replace(" ", ` ${+data.priceDay.slice(8)}, `)}. The middle of ${known.length} listed funds: ${usual ? side(usual) : "no difference"}`]] : []),
        [`${fund.same} of ${fund.rows.length}`, "shared loans have about the same value, within $1 per $100 lent"], ...(shares ? [] : [[seen ? `${seen}% Covered` : money(fund.worth), `${seen ? `${money(fund.worth)} of what it holds` : "of its loans"} can be compared. ${filed}`]])];
    const kinds = [["all", "All", fund.rows.length], ["lo", "Lower", fund.low], ["no", "Same", fund.same], ["hi", "Higher", fund.up]].filter(([, , count]) => count);
    return `<div class="pl pl-one pl-fund">${back}<h1>${safe(fund.name)}</h1><p class="pl-say">${verdict}</p><p class="pl-lead">This fund lends to companies and estimates what its loans are worth. That estimate decides the value it reports.${seen ? ` We can check ${plural(fund.rows.length, "loan")} worth ${money(fund.worth)}, ${seen}% of everything it holds. The rest we can't match with another manager's loan.` : ""}</p>
<div class="pl-facts" style="--n:${facts.length}">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>
${fund.rows.length < 5 ? "" : `<div class="pl-two pl-wide"><div class="pl-col"><section class="pl-b"><h2>How Far From Other Managers</h2><p>Number of loans, by the difference per $100 lent.</p>
<div class="pl-bars">${STEPS.map(([, , , kind], at) => `<div><b>${bars[at]}</b><i class="${kind}" style="height:${bars[at] && Math.max(3, Math.round((bars[at] / most) * 130))}px"></i></div>`).join("")}${STEPS.map(([text]) => `<span>${text}</span>`).join("")}</div><div class="pl-sides"><span class="pl-lo">Lower</span><span></span><span class="pl-hi">Higher</span></div></section></div><div class="pl-col pl-late"><section class="pl-b"><h2>What Followed Earlier Differences</h2>${past}</section></div></div>`}
<section class="pl-b"><h2>Every Loan We Can Compare</h2><p>${fund.part === null ? "The largest differences" : "The largest effect on the fund"} first. Values per $100 lent.${fund.t && fund.share && fund.own ? " The cents say how a share's reported value would change with the others' values." : ""}</p>${kinds.length > 2 ? `<div class="pl-pills pl-kinds" role="group" aria-label="Which loans">${kinds.map(([kind, text, count]) => `<button type="button" data-kind="${kind}" aria-pressed="${kind === "all"}">${text} ${count}</button>`).join("")}</div>` : ""}<div data-rows></div></section>
${words(data)}</div>`;
}

// Cents a share, for one loan at the others' value
const tiny = (dollars) => { const cent = dollars * 100; return Math.abs(cent) < 0.05 ? "0¢" : `${cent < 0 ? "−" : "+"}${Math.abs(cent).toFixed(1)}¢`; };

function fundRows(data, fund, root) {
    const effect = fund.t && fund.share && fund.own ? fund.share / fund.own : 0;
    const draw = (kind) => {
        const rows = fund.rows.filter(([, value, others]) => kind === "all" || (kind === "no" ? Math.abs(value - others) < NEAR : kind === "lo" ? value - others <= -NEAR : value - others >= NEAR)).sort((a, b) => Math.abs(b[1] - b[2]) * b[3] - Math.abs(a[1] - a[2]) * a[3]);
        root.querySelector("[data-rows]").innerHTML = `<table data-first="${ROWS}"><thead><tr><th>Company</th><th>This Fund</th><th><span class="pl-hide">Other Managers</span><span class="pl-only">Others</span></th><th>Difference</th>${effect ? '<th class="pl-hide">A Share Would Change By</th>' : ""}<th class="pl-hide">Lent by the Fund</th><th class="pl-hide">How Many Others</th></tr></thead><tbody>${rows.map(([at, value, others, par, count]) => { const loan = data.loans[at], twin = fund.rows.some((row) => row[0] !== at && data.loans[row[0]].n === loan.n) ? `${loan.sp / 100}% margin` : ""; return `<tr><td>${loanLink(loan)}<small><span class="pl-hide">${[loan.i, twin].filter(Boolean).join(", ") || `${loan.sp / 100}% interest margin`}</span><span class="pl-only">${money(par)}, ${plural(count, "other")}${twin && `<br>${twin}`}</span></small></td><td>${usd(value)}</td><td>${usd(others)}</td><td>${apart(value, others)}${effect ? `<small class="pl-only">${tiny(((others - value) / 100) * par * effect)}/share</small>` : ""}</td>${effect ? `<td class="pl-hide">${tiny(((others - value) / 100) * par * effect)}</td>` : ""}<td class="pl-hide">${money(par)}</td><td class="pl-hide">${count}</td></tr>`; }).join("")}</tbody></table>`;
        fold(root);
    };
    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-kind]");
        if (!button) return;
        for (const other of root.querySelectorAll("[data-kind]")) other.setAttribute("aria-pressed", String(other === button));
        draw(button.dataset.kind);
    });
    draw("all");
}

// A long table shows its first rows, and the rest at a press
function fold(root) {
    for (const table of root.querySelectorAll("table[data-first]:not([data-done])")) {
        const rows = [...table.tBodies[0].rows], first = Math.min(+table.dataset.first, innerWidth <= 900 ? 5 : 99);
        table.dataset.done = "";
        if (rows.length <= first + 1) continue;
        rows.slice(first).forEach((row) => { row.hidden = true; });
        const more = Object.assign(document.createElement("button"), { type: "button", className: "pl-more", textContent: `Show All ${rows.length}` });
        more.addEventListener("click", () => { rows.forEach((row) => { row.hidden = false; }); more.closest(".pl-even")?.classList.remove("pl-even"); more.remove(); });
        (table.closest(".pl-table") ?? table).after(more);
    }
}

// On a phone the open tab can lie beyond the edge
function reach(root) {
    const bar = root.querySelector(".pl-tabs"), open = bar?.querySelector("[aria-current]");
    if (open) bar.scrollLeft = open.offsetLeft - bar.offsetLeft - 60;
}

export default function ({ data: sent, parentElement: root }) {
    if (root.dataset.drawn) return;
    root.dataset.drawn = "1";
    if (!sent.next) { older(sent, root); return; }
    import(sent.next).then(({ default: run }) => run({ data: sent, parentElement: root, tools: { safe, MONTHS, moneyCheck: fundCheck } })).catch((error) => { // private.js is the page. The older one stands in if it doesn't load
        console.error(error);
        root.querySelector(".privatetool")?.remove();
        root.closest(".block-container")?.classList.add("older");
        older(sent, root);
    });
}

// The page before January 2027
function older(sent, root) {
    const box = root.appendChild(document.createElement("div"));
    const asked = new URLSearchParams(location.search), one = asked.get("loan") || asked.get("fund"), tab = VIEWS.some(([key]) => key === asked.get("tab")) ? asked.get("tab") : "", market = sent.market;
    const draw = (data) => {
        const loan = data.loans.find((row) => row.id === asked.get("loan")), fund = data.funds.find((row) => row.id === asked.get("fund"));
        box.innerHTML = loan ? loanPage(data, loan) : fund ? fundPage(data, fund) : (market ? tabs("compare") : "") + start(data);
        reach(box);
        if (loan) chart(data, loan, box); else if (fund) { fundRows(data, fund, box); if (data.checks?.[fund.id]) fundCheck(data.checks[fund.id], box); } else search(data, box);
        if (loan ?? fund) document.title = `${(loan ?? fund).name ?? loan.n}: What Managers Say It Is Worth | BullArrow`;
        fold(box);
    };
    const whole_ = () => (sent.file ? fetch(sent.file).then((answer) => { if (!answer.ok) throw new Error(answer.status); return answer.json(); }) : Promise.resolve(structuredClone(sent)));
    if (market && !one && tab !== "compare") { // the market's figures come with the page. Only the links to single loans wait for the large file
        const [write, finish] = DRAWN[tab], show = (page, card = "") => { const inside = box.appendChild(document.createElement("div")); inside.className = "pl pl-market"; inside.innerHTML = write({ ...market, checks: sent.checks }); inside.querySelector("[data-card]")?.insertAdjacentHTML("beforebegin", card); finish(market, inside, page); };
        box.innerHTML = tabs(tab);
        reach(box);
        if (tab !== "moves" && tab !== "funds") return show();
        return whole_().catch(() => ({ loans: [] })).then((data) => { const known = new Map(data.loans.map((row) => [`${row.n}|${row.sp}`, row.id])); show((name, margin) => known.get(`${name}|${margin}`), tab === "funds" ? fundCheckCard({ funds: data.funds ?? [], checks: sent.checks }) : ""); });
    }
    box.innerHTML = '<div class="pl"><p class="pl-note">Loading the loans…</p></div>';
    whole_().then((data) => draw(prepared({ ...data, prices: sent.prices, priceDay: sent.priceDay, checks: sent.checks })))
        .catch(() => { box.innerHTML = '<div class="pl"><p>The loans couldn\'t be loaded. Please load the page again.</p></div>'; });
}
