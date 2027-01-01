// The first four tabs of Private Loans: how the private market is doing. Drawn from the file that fetch_private_market.py makes.
// private_loans_view.py puts this file and private_loans.js together, so both share their short helpers. Red means that a value was cut.

const VIEWS = [["", "Right Now"], ["industries", "Industries"], ["moves", "Moves"], ["funds", "Your Funds"], ["equity", "Private Equity"], ["startups", "Startups"], ["compare", "Compare a Loan"]];
const SPAN = ["", "January to March", "April to June", "July to September", "October to December"];
const span = (day) => `${SPAN[Math.ceil(+day.slice(5, 7) / 3)]} ${day.slice(0, 4)}`;
const place = (day) => +day.slice(0, 4) + (+day.slice(5, 7) - 0.5) / 12; // a month as a number of years
const round = Math.round;
const times = (now, then) => now / then;
const trillions = (billions) => (billions >= 1000 ? `$${(billions / 1000).toFixed(2)} trillion` : `$${billions} billion`);
const tabs = (now) => `<nav class="pl-tabs" aria-label="Private Market">${VIEWS.map(([key, name]) => `<a href="private-loans${key && `?tab=${key}`}" target="_self" data-plain${key === now ? ' aria-current="page"' : ""}>${name}</a>`).join("")}</nav>`;
const go = (key, words) => `<a class="pl-go" href="private-loans?tab=${key}" target="_self" data-plain>${words} ›</a>`;
const neat = (name) => { const plain = name.replace(/,? (?:Inc|Corp|Co|Ltd|LLC|Holdings Corp|Holdings Inc)\.?$/i, ""); return plain === plain.toUpperCase() && plain.length > 5 ? plain.toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase()) : plain; };
const pairs = (table) => Object.entries(table).map(([day, value]) => [place(day), value, day]);
const at = (table, day) => table[day.slice(0, 7)] ?? null;

// Panels above each other with one time axis. Each: {title, tall, kind: "line" or "bars", top, foot, unit, lines: [{points: [[x, value, day]], look, name}]}
function panels(svg, tip, { from, to, marks = [], parts, ticks, say }) {
    const draw = () => {
        const wide = svg.clientWidth, narrow = wide < 420, left = parts.some((part) => part.grid) ? 34 : 2, right = wide < 560 ? (parts.some((part) => part.lines.some((line) => line.short)) ? 84 : 48) : 118, x = (value) => left + ((value - from) / (to - from)) * (wide - left - right);
        let y0 = 0, drawn = "";
        const all = parts.reduce((sum, part) => sum + part.tall + 30, 26);
        svg.style.height = `${all}px`;
        for (const [first, last, text] of marks) drawn += `<rect class="mark" x="${x(first)}" y="24" width="${x(last) - x(first)}" height="${all - 48}"/>${text ? `<text class="on" x="${Math.min(x(first) - 8, wide - right)}" y="44" text-anchor="end">${text}</text>` : ""}`;
        for (const part of parts) {
            const base = y0 + 24 + part.tall, foot = part.foot ?? 0, y = (value) => base - ((value - foot) / (part.top - foot)) * (part.tall - 8);
            drawn += `<text class="on" x="0" y="${y0 + 14}">${narrow && part.brief ? part.brief : part.title}</text>`;
            for (const line of part.grid ?? []) drawn += `<line x1="${left}" x2="${wide - right}" y1="${y(line)}" y2="${y(line)}"/><text x="0" y="${y(line) + 4}">${part.unit(line)}</text>`;
            drawn += `<line class="now" x1="${left}" x2="${wide - right}" y1="${base}" y2="${base}"/>`;
            const ends = [];
            for (const line of part.lines) {
                const seen = line.points.filter(([when, value]) => value !== null && when >= from - 0.01 && when <= to + 0.01);
                if (part.kind === "bars") { const room = Math.max(2, ((wide - left - right) / ((to - from) * (part.year ?? 4))) * 0.72); for (const [when, value] of seen) drawn += `<rect class="${line.look}${line.strong?.(value) ? " strong" : ""}" x="${x(when) - room / 2}" y="${y(value)}" width="${room}" height="${Math.max(0, base - y(value))}" rx="2"/>${value === line.peak ? `<text class="on" x="${x(when)}" y="${y(value) - 5}" text-anchor="middle">${part.unit(value)}</text>` : ""}`; } else {
                    const path = seen.map(([when, value], place) => `${place ? "L" : "M"}${x(when)} ${y(value)}`).join("");
                    drawn += `${line.fill ? `<path class="area ${line.look}" d="${path}L${x(seen.at(-1)[0])} ${base}L${x(seen[0][0])} ${base}Z"/>` : ""}<path class="${line.look}" d="${path}"/><circle class="${line.look}" cx="${x(seen.at(-1)[0])}" cy="${y(seen.at(-1)[1])}" r="4"/>`;
                }
                ends.push({ y: y(seen.at(-1)[1]) + 4, look: line.look, text: `${part.unit(seen.at(-1)[1])}${wide < 560 && line.short ? ` ${line.short}` : wide < 560 || !line.name ? "" : ` ${line.name}`}` });
                for (const [when, value, , words] of line.noted ?? []) drawn += `<circle class="${line.look}" cx="${x(when)}" cy="${y(value)}" r="${line.small ? 3.5 : 5}"/><text class="${line.small ? "on" : "big"} ${line.look}" x="${x(when) + (line.small ? (value < 1 ? (narrow ? 20 : 28) : 0) : 9)}" y="${y(value) + (line.small ? -8 : 5)}"${line.small ? ' text-anchor="middle"' : ""}>${words && !narrow ? words : part.unit(value)}</text>`;
            }
            ends.sort((a, b) => a.y - b.y).forEach((end, place) => { if (place && end.y - ends[place - 1].y < 17) end.y = ends[place - 1].y + 17; });
            const over = Math.max(0, ends.at(-1).y - base);
            for (const end of ends) drawn += `<text class="on ${end.look}" x="${wide - right + 9}" y="${end.y - over}">${end.text}</text>`;
            y0 += part.tall + 30;
        }
        for (const [when, text] of ticks) if (!narrow || ticks.length < 5 || ticks.indexOf(ticks.find((one) => one[0] === when)) % 2 === 0) drawn += `<text x="${x(when)}" y="${all - 6}" text-anchor="${x(when) < 20 ? "start" : "middle"}">${text}</text>`;
        svg.innerHTML = `${drawn}<line class="hair" y1="24" y2="${all - 24}" visibility="hidden"/>`;
        svg.onpointermove = svg.onpointerdown = (event) => {
            const asked = from + ((event.offsetX - left) / (wide - left - right)) * (to - from), points = parts[0].lines[0].points.filter(([, value]) => value !== null), near = points.reduce((best, one) => (Math.abs(one[0] - asked) < Math.abs(best[0] - asked) ? one : best)), hair = svg.querySelector(".hair");
            tip.innerHTML = say(near[2]); tip.hidden = false;
            hair.setAttribute("visibility", "visible"); hair.setAttribute("x1", x(near[0])); hair.setAttribute("x2", x(near[0]));
            tip.style.top = "30px"; tip.style.left = `${Math.max(0, x(near[0]) + (x(near[0]) > wide / 2 ? -tip.offsetWidth - 12 : 12))}px`;
        };
        svg.onpointerleave = () => { tip.hidden = true; svg.querySelector(".hair").setAttribute("visibility", "hidden"); };
    };
    new ResizeObserver(draw).observe(svg.parentElement);
}
const yearOf = (counts, end = counts.length) => counts.slice(end - 4, end).reduce((sum, one) => sum + one, 0);
const bestYear = (counts) => { const sums = counts.map((_, at_) => (at_ >= 3 ? yearOf(counts, at_ + 1) : 0)), top = Math.max(...sums); return [top, sums.indexOf(top)]; };
const frame = (name, label) => `<div class="pl-panels" data-chart="${name}"><svg role="img" aria-label="${label}"></svg><div class="pl-tip" hidden></div></div>`;
const years = (from, to, step = 1) => Array.from({ length: Math.floor((to - from) / step) + 1 }, (_, place) => [from + place * step, String(from + place * step)]);
const series = (market, name) => market.quarters.map((day, place_) => [place(day), market[name][place_], day]);
const fedPart = (market, from, to) => {
    const points = pairs(market.fed).filter(([when]) => when >= from && when <= Math.min(to, place(market.quarters.at(-1)) + 0.01)), top = points.reduce((best, one) => (one[1] > best[1] ? one : best)), low = points.reduce((best, one) => (one[1] < best[1] ? one : best));
    return { title: "The Fed's interest rate", tall: 74, top: 7, unit: percentOf, lines: [{ points, look: "ink", small: true, noted: [top, ...(low[1] < 1 ? [low] : [])] }] };
};
const fedAt = (market, day) => at(market.fed, day);
const whole = (value) => `${round(value)}`;
const percentOf = (value) => `${value.toFixed(1)}%`;

const source = (market, more = "") => `<p class="pl-src"><small>Sources: funds' reports to the SEC up to ${month(market.quarters.at(-1))}, the Federal Reserve, the Bureau of Labor Statistics and Form D notices to the SEC, counted by BullArrow. The funds have until about April to report the next quarter.${more}</small></p>`;

// ---------------------------------------------------------------- right now

function rightNow(market) {
    const last = market.quarters.length - 1, { at: worst, typical, managers, most } = market.peak, day = market.quarters[worst], before = market.quarters[worst - 1], calm = market.cutSoft[last] < market.cutSoft[worst] / 2;
    const sizes = Object.entries(market.size), [sizeDay, size] = sizes.at(-1), grown = round((size / sizes.at(-5)[1] - 1) * 100), grownBefore = round((sizes.at(-5)[1] / sizes.at(-9)[1] - 1) * 100), first = sizes[0];
    const rounds = market.rounds, top = Math.max(...rounds.count), topAt = rounds.count.indexOf(top), now = rounds.count.at(-1), highest = Math.max(...market.rate);
    const facts = [[trillions(size), `of private loans in the US, up ${grown}% in a year after ${grownBefore}% the year before`], [`${market.rate[last].toFixed(1)}%`, `interest that a typical company pays, down from ${highest.toFixed(1)}% in ${month(market.quarters[market.rate.indexOf(highest)])}`], [`${round(market.stayed.now)} in 100`, `companies that borrowed a year ago now have a loan worth less than $90 per $100 lent, up from ${round(market.stayed.then)}`], [yearOf(rounds.count).toLocaleString("en-US"), `funding rounds of startups in 12 months, ${round((1 - yearOf(rounds.count) / bestYear(rounds.count)[0]) * 100)}% fewer than in the best 12 months, up to ${month(rounds.quarters[bestYear(rounds.count)[1]])}`]];
    const moved = (table) => `${at(table, before).toFixed(1)}% to ${at(table, day).toFixed(1)}%`;
    return `<section class="pl-b pl-hero"><div><h2>${calm ? "Software Loans Took a Hit in Early 2026. The Cuts Have Slowed, the Damage Is Still There." : "Loans to Software Companies Are Being Cut"}</h2><p>Every three months, fund managers say again what each private loan is worth. In ${span(day)} they cut it, typically by $${Math.abs(typical).toFixed(2)} per $100 lent, for <b class="pl-fell">${round(market.cutSoft[worst])} in 100</b> software companies, and for ${round(market.cutRest[worst])} in 100 others. The cuts fell to ${market.cutSoft.slice(worst + 1).map(round).join(", then ")} in 100, but ${round(market.weakSoft[last])} in 100 now have a loan worth less than $90 per $100 lent, up from ${round(market.weakSoft[last - 4])}.</p>
<p class="pl-key"><span><i class="worse"></i>Software</span><span><i class="same"></i>All others</span></p>${frame("wave", `Companies whose loan was cut, by quarter. Software reached ${round(market.cutSoft[worst])} in 100 in ${span(day)}`)}</div>
<aside><h3>Was It Interest Rates or the Economy?</h3><p>Neither moved much from ${month(before)} to ${month(day)}.</p><dl class="pl-steps even"><div><dt>The Fed's rate</dt><dd>${moved(market.fed)}</dd></div><div><dt>Unemployment</dt><dd>${moved(market.jobless)}</dd></div></dl>
<h3>What Was Likely Behind It?</h3><p>Fear that artificial intelligence takes over the work of software companies. Their stocks fell almost 30% from October 2025 to February 2026, says the <a href="https://www.bis.org/publ/qtrpdf/r_qt2603a.pdf" target="_blank" rel="noopener">Bank for International Settlements</a>.</p><h3>How Widespread Was It?</h3><p>${most} of ${managers} managers cut at least 30 in 100 of their software companies. In ${span(market.quarters[last])}, ${round(market.upSoft[last])} in 100 software companies had a loan raised again.</p><p class="pl-next">${go("funds", "Did your fund's loans move?")}${go("industries", "Which industries are weakest?")}${Object.keys(market.checks ?? {}).slice(0, 1).map((id) => `<a class="pl-go" href="private-loans?fund=${id}" target="_self" data-plain>Can people get their money out? ›</a>`).join("")}</p></aside></section>
<div class="pl-facts" style="--n:4">${facts.map(([figure, text]) => `<div><b>${figure}</b><span>${text}</span></div>`).join("")}</div>
${market.history ? longView(market.history) : ""}
<h2 class="pl-over">When Interest Rates Rose</h2>
<div class="pl-two"><section class="pl-b"><h2>Private Loans Kept Growing</h2><p>From ${trillions(first[1])} in 2012 to ${trillions(size)}. They grew when the Fed's rate was near zero, and when it was above 5%.</p>${frame("size", `Private loans in the US grew from ${trillions(first[1])} to ${trillions(size)}`)}</section>
<section class="pl-b"><h2>Fewer Startup Funding Rounds</h2><p>From ${top} rounds in ${span(rounds.quarters[topAt])} to ${now}. The Fed's rate is lower than in 2024, but the rounds haven't come back.</p>${frame("rounds", `Funding rounds fell from ${top} to ${now} a quarter`)}${go("startups", "Who raised the most")}</section></div>
<details><summary>What This Doesn't Prove</summary><p>Things that happen at the same time don't have to cause each other. Our long view holds only two recessions. Funds also changed: ${market.history ? `${market.history.funds[0]} of them are in it at the start and ${market.history.funds.at(-1)} at the end, and they` : "they"} now hold mostly loans that are repaid first. Counting only such loans, ${market.history ? `${round(market.history.first["2009-03-31"])} in 100 were weak in March 2009, ${round(market.history.first["2020-03-31"])} in March 2020 and ${round(market.history.first[market.history.quarters.at(-1)])}` : "few are weak"} now.</p><p>The values are the managers' own estimates, as these loans aren't traded on a market. The lists cover funds that report as business development companies, which hold about 30% of private loans in the US.</p></details>
<details><summary>How We Count</summary><p>We follow the same loan in the same fund from one quarter to the next: same company, same interest margin, same rank. A change of $1 or more per $100 lent counts as a cut or a raise. Each company counts once, by its middle change. ${market.companies[last].toLocaleString("en-US")} companies are in the newest lists, and the funds or their headings tell us the industry of ${round(market.known * 100)} in 100. The rest count among the others.</p><p>The long view counts each loan in each fund once, against what the fund paid for it, so its figures differ a little from the others here. We read the funds' reports before September 2022 ourselves, and use a list only if it adds up to a total that the fund states.</p><p>Startups: the first notices (Form D) of technology and health companies that aren't on the stock market, for shares of $1 million or more.</p></details>${source(market)}`;
}

// More than twenty years of weak loans. Counted by us from the funds' old reports, per $100 of cost, so never in one line with the figures per $100 lent
const pastAt = (past, day) => round(past.weak[past.quarters.indexOf(day)]);
function longView(past) {
    const high = past.weak.filter((_, at_) => past.fed[at_] > 5), last = past.quarters.at(-1);
    return `<section class="pl-b pl-hero pl-past"><div><h2>Recessions Hit Private Loans Harder Than High Interest Rates</h2><p>In March 2009, funds valued ${pastAt(past, "2009-03-31")} in 100 loans at less than $90 for each $100 they had paid. In March 2020 it was ${pastAt(past, "2020-03-31")}, and in ${month(last)} it was ${round(past.weak.at(-1))}. While the Fed's rate was above 5%, it was only ${round(Math.min(...high))} to ${round(Math.max(...high))}, after ${pastAt(past, "2022-09-30")} as it rose fast in 2022.</p><p class="pl-key"><span><i class="slump"></i>Recession in the US</span></p>${frame("past", `Weak private loans of 100, by quarter since ${past.quarters[0].slice(0, 4)}. The most were ${round(Math.max(...past.weak))} in March 2009`)}</div>
<aside><h3>What Became of the Loans of 2009?</h3><p>Of 100 loans, this many were worth $97 or more when we last saw them, within three years.</p><p class="pl-then"><span>Value in March 2009</span><span>$97 or more later</span></p>${past.later.map(([name, back]) => `<div class="pl-back2"><span>${name}</span><b>${round(back)}</b><i><u style="width:${back}%"></u></i></div>`).join("")}<p>The deeper the cut, the fewer came back. Of those cut by $10 to $20, fewer than half did.</p><p><small>${past.later.reduce((sum, one) => sum + one[2], 0)} holdings of ${past.laterFunds} funds. A loan that left the lists was repaid, sold or written off. We don't know which.</small></p></aside></section>`;
}

function drawPast(past, chart) {
    const line = (name) => past.quarters.map((day, at_) => [place(day), past[name][at_], day]), from = place(past.quarters[0]) - 0.1, to = place(past.quarters.at(-1)) + 0.05, noted = [["2009-03-31", "in March 2009"], ["2016-03-31", "after oil fell"], ["2020-03-31", "in March 2020"], ["2022-09-30", "in 2022"]].map(([day, words]) => [place(day), past.weak[past.quarters.indexOf(day)], day, `${pastAt(past, day)} ${words}`]);
    panels(...chart, { from, to, ticks: years(2006, 2026, 4), marks: [[2007.96, 2009.5], [2020.12, 2020.33]],
        parts: [{ title: "Loans valued below $90 per $100 paid, of 100", brief: "Valued below $90, of 100", tall: 210, top: 52, grid: [10, 20, 30, 40], unit: whole, lines: [{ points: line("weak"), look: "red", small: true, noted }] },
            { title: "The economy: the Fed's interest rate and unemployment", brief: "Fed's interest rate and unemployment", tall: 90, top: 12, unit: percentOf, lines: [{ points: line("fed"), look: "ink", name: "Fed's rate", short: "Fed" }, { points: line("jobless"), look: "dash", name: "Unemployed", short: "Jobless" }] }],
        say: (day) => { const at_ = past.quarters.indexOf(day); return `<b>${month(day)}</b><br>${round(past.weak[at_])} in 100 below $90<br>Fed's rate ${percentOf(past.fed[at_])}, unemployment ${percentOf(past.jobless[at_])}<br>${past.funds[at_]} funds`; } });
}

function drawNow(market, root) {
    const chart = (name) => { const box = root.querySelector(`[data-chart="${name}"]`); return [box.querySelector("svg"), box.querySelector(".pl-tip")]; };
    const { quarters } = market, worst = market.peak.at, from = place(quarters[1]) - 0.12, to = place(quarters.at(-1)) + 0.05, index = (day) => quarters.indexOf(day);
    const jobless = pairs(market.jobless);
    panels(...chart("wave"), { from, to, ticks: years(2023, 2026), marks: [[place(quarters[worst]) - 0.2, place(quarters[worst]) + 0.05, span(quarters[worst])]],
        parts: [{ title: "Companies whose loan was cut, of 100", tall: 210, top: 62, grid: [20, 40], unit: whole, lines: [{ points: series(market, "cutSoft"), look: "red", name: "Software", noted: [[place(quarters[worst]), market.cutSoft[worst]]] }, { points: series(market, "cutRest"), look: "gray", name: "All others" }] },
            { title: "Companies with a loan worth less than $90, of 100", brief: "Loan worth less than $90, of 100", tall: 90, top: 17, grid: [5, 10], unit: whole, lines: [{ points: series(market, "weakSoft"), look: "red", name: "Software" }, { points: series(market, "weakRest"), look: "gray", name: "All others" }] },
            { title: "The economy: the Fed's interest rate and unemployment", brief: "Fed's interest rate and unemployment", tall: 80, top: 6.5, unit: percentOf, lines: [{ points: pairs(market.fed), look: "ink", name: "Fed's rate", short: "Fed" }, { points: jobless, look: "dash", name: "Unemployed", short: "Jobless" }] }],
        say: (day) => `<b>${span(day)}</b><br>Software: ${round(market.cutSoft[index(day)])} in 100 cut<br>All others: ${round(market.cutRest[index(day)])} in 100 cut<br>Below $90: ${round(market.weakSoft[index(day)])} in 100 software, ${round(market.weakRest[index(day)])} others<br>Fed's rate ${percentOf(fedAt(market, day))}, unemployment ${at(market.jobless, day) ? percentOf(at(market.jobless, day)) : "not published"}` });
    if (market.history) drawPast(market.history, chart("past"));
    drawSize(market, chart("size"));
    drawRounds(market, chart("rounds"), 150);
}

function drawSize(market, chart) {
    const size = pairs(market.size), from = size[0][0] - 0.1, to = size.at(-1)[0] + 0.05;
    panels(...chart, { from, to, ticks: years(2014, 2026, 4), parts: [{ title: "Private loans in the US", tall: 150, top: 1.75, grid: [0.5, 1], unit: (value) => `$${value.toFixed(value % 0.5 ? 2 : 1)}T`, lines: [{ points: size.map(([when, value, day]) => [when, value / 1000, day]), look: "blue", fill: true }] }, fedPart(market, from, to)],
        say: (day) => `<b>${month(day)}</b><br>${trillions(market.size[day])}<br>Fed's rate ${percentOf(fedAt(market, day))}` });
}

function drawRounds(market, chart, tall, large = false) {
    const rounds = market.rounds, line = (name) => rounds.quarters.map((day, at_) => [place(day), rounds[name][at_], day]), from = 2018.1, to = place(rounds.quarters.at(-1)) + 0.13, top = Math.max(...rounds.large), most = Math.max(...rounds.count);
    panels(...chart, { from, to, ticks: years(2018, 2026, 2), parts: [{ title: "Funding rounds a quarter", tall, top: 1000, kind: "bars", unit: whole, lines: [{ points: line("count"), look: "blue", strong: (value) => value === most, peak: most }] },
        ...(large ? [{ title: "Those of $100 million or more", tall: 100, top: 68, kind: "bars", unit: whole, lines: [{ points: line("large"), look: "blue", strong: (value) => value === top, peak: top }] }] : []), fedPart(market, from, to)],
        say: (day) => { const at_ = rounds.quarters.indexOf(day); return `<b>${span(day)}</b><br>${rounds.count[at_]} funding rounds<br>${rounds.large[at_]} of $100 million or more<br>Fed's rate ${percentOf(fedAt(market, day))}`; } });
}

// ---------------------------------------------------------------- industries

const SORTS = [["change", "Largest Rise"], ["weak", "Weakest Now"], ["money", "Most Money"]];

function industries(market) {
    const all = [...market.industries].sort((a, b) => b[2] - a[2]), worse = all.filter(([, , now, then]) => round(now) > round(then)).length, soft = all.find(([name]) => name === "Software"), last = market.weak.length - 1;
    return `<section class="pl-b pl-main"><h2>Weak Loans Rose in ${worse} of ${all.length} Industries Within a Year. ${all[0][0].replace(/\b(?!and\b)\w/g, (letter) => letter.toUpperCase())} Has the Most.</h2><p>Of 100 companies, how many have a loan worth less than $90 per $100 lent. We know the industry of ${round(market.known * 100)} in 100. Software, where the most money is, went from ${round(soft[3])} to ${round(soft[2])}. Press an industry to see its largest moves.</p>
<div class="pl-pills" role="group" aria-label="Order">${SORTS.map(([key, name], place_) => `<button type="button" data-sort="${key}" aria-pressed="${!place_}">${name}</button>`).join("")}</div><p class="pl-key"><span><i class="then"></i>${month(market.quarters.at(-5))}</span><span><i class="worse"></i>${month(market.quarters.at(-1))}, more</span><span><i class="better"></i>fewer</span><span><i class="same"></i>the same</span></p><div data-industries></div><p class="pl-end"><small>Each date counts the companies in the lists on that day, new ones included. An industry needs at least 60 companies to be here, and in one of 60 to 100, a few companies move the figure.</small></p></section>
<section class="pl-b pl-hidden"><h2>Why the Whole Market Looks Calmer Than It Is</h2><p>All companies together went only from ${round(market.weak[last - 4])} to ${round(market.weak[last])} in 100, as new loans start healthy and cover up the older ones. The same ${market.stayed.count.toLocaleString("en-US")} companies, followed for a year, went from ${round(market.stayed.then)} to ${round(market.stayed.now)}. That holds for those whose industry we know (${market.stayed.known.map(round).join(" to ")}) and for the others (${market.stayed.unknown.map(round).join(" to ")}).</p><div class="pl-tally"><div><b>${round(market.stayed.then)} to <span class="pl-fell">${round(market.stayed.now)}</span></b><span>of 100 companies that were here a year ago</span></div><div><b>${round(market.stayed.newWeak)}</b><span>of 100 among ${market.stayed.new.toLocaleString("en-US")} companies that are new</span></div><div><b>${round(market.weak[last - 4])} to ${round(market.weak[last])}</b><span>of 100, all together</span></div></div></section>
<details><summary>What This Doesn't Prove</summary><p>A low value means that a manager doubts that the loan will be paid back in full, or that its interest is too low for the risk. Many weak loans are paid back in the end. In a small industry, two or three companies can move the figure, so only those with at least 60 companies are here.</p><p>The industries come from the funds' own headings. All figures are rounded. Of the companies of a year ago, ${(market.companies.at(-5) - market.stayed.count).toLocaleString("en-US")} are no longer in the lists. Many of those loans were probably paid back, but the lists don't say.</p></details>${source(market)}`;
}

function drawIndustries(market, root) {
    const most = Math.ceil(Math.max(...market.industries.flatMap(([, , now, then]) => [now, then])) / 5) * 5, order = { change: ([, , now, then]) => round(then) - round(now), weak: ([, , now]) => -now, money: ([, , , , par]) => -par };
    const draw = (key) => {
        root.querySelector("[data-industries]").innerHTML = `<div class="pl-dumb axis"><span></span><div>${Array.from({ length: most / 5 + 1 }, (_, step) => `<em style="left:${(step * 500) / most}%">${step * 5}</em>`).join("")}</div><span></span></div>${[...market.industries].sort((a, b) => order[key](a) - order[key](b)).map(([name, count, exact, before, par]) => {
            const now = round(exact), then = round(before), kind = now === then ? "same" : now > then ? "worse" : "better", spot = (value) => (value / most) * 100;
            return `<a class="pl-dumb" href="private-loans?tab=moves&industry=${encodeURIComponent(name)}" target="_self" data-plain><span><b>${name}</b><small>${count} companies, $${par.toFixed(1)}B lent</small></span><div>${now === then ? "" : `<i class="${kind}" style="left:${spot(Math.min(now, then))}%;width:${spot(Math.abs(now - then))}%"></i><u class="then" style="left:${spot(then)}%"></u>`}<u class="${kind}" style="left:${spot(now)}%"></u></div><span class="pl-num">${then} <span class="pl-to">to</span> <b>${now}</b> ›</span></a>`;
        }).join("")}`;
    };
    root.addEventListener("click", (event) => { const button = event.target.closest("[data-sort]"); if (!button) return; root.querySelectorAll("[data-sort]").forEach((one) => one.setAttribute("aria-pressed", String(one === button))); draw(button.dataset.sort); });
    draw("change");
}

// ---------------------------------------------------------------- the biggest moves

const MINE = "offherd:private-funds", EXAMPLE = "ARCC", POPULAR = ["ARCC", "OBDC", "BXSL", "MAIN"];
const called = (fund) => (fund[1] ? `${fund[0]} (${fund[1]})` : fund[0]);
const signedUsd = (gap) => `${gap < 0 ? "−" : "+"}$${Math.abs(gap)}`;
const spot = (value) => Math.max(0, Math.min(100, value));

// A company's loan as a row that opens: what each fund said then and now. shown: the value, the earlier one and the amount of all funds, or of one
// How far the funds' values lie apart. A fund with less than a tenth of the money doesn't count
const apartOf = (row) => { const large = row[6].filter((one) => one[3] >= row[4] / 10).map((one) => one[2]); return large.length ? Math.max(...large) - Math.min(...large) : 0; };
function moveRow(market, page, row) {
    const [name, kind, then, now, par, margin, held] = row, split = apartOf(row) >= 5;
    const [a, b, lent] = [then, now, par], lowest = Math.min(...held.map((one) => one[2])), apart_ = Math.max(...held.map((one) => one[2])) - lowest, gap = round(b) - round(a), look = gap < 0 ? "worse" : "better", address = page?.(name, margin), funds = held.map(([at_, from, to, amount]) => `<tr><td>${safe(called(market.funds[at_]))}</td><td>${usd(from)} <span class="pl-to">to</span> <b>${usd(to)}</b></td><td>${money(amount)}</td></tr>`);
    return `<details class="pl-move"><summary><span><b>${safe(name)}</b><small>${kind || "Industry unknown"}, ${money(lent)} lent${split ? ' <em class="pl-split">Funds disagree</em>' : ""}</small></span><span class="pl-slide" aria-hidden="true"><i class="${look}" style="left:${spot(Math.min(a, b))}%;width:${Math.abs(spot(b) - spot(a))}%"></i><u class="then" style="left:${spot(a)}%"></u><u class="${look}" style="left:${spot(b)}%"></u></span><span class="pl-num">${usd(a)} <span class="pl-to">to</span> <b>${usd(b)}</b></span><span class="pl-num ${gap < 0 ? "pl-fell" : "pl-rose"}">${signedUsd(gap)}</span></summary>
<div><table><thead><tr><th>Fund</th><th>Value per $100</th><th>Lent</th></tr></thead><tbody>${funds.join("")}</tbody></table><p>${apart_ >= 5 ? `The funds disagree: from ${usd(lowest)} to ${usd(lowest + apart_)} for this company. We match loans by company, interest margin and rank, so it can be another part of the loan. ` : ""}Funds don't give a reason in these lists.${address ? ` <a href="private-loans?loan=${address}" target="_self" data-plain>See this loan since 2022</a>` : ""}</p></div></details>`;
}
const moveHead = `<div class="pl-movehead"><span>Company</span><span class="pl-slide"><em style="left:0">$0</em><em style="left:50%">$50</em><em style="left:100%">$100</em></span><span class="pl-num">Per $100 Lent</span><span class="pl-num">Change</span></div>`;

// A long list shows its first rows
function shorten(box, first) {
    const rows = [...box.querySelectorAll(".pl-move")];
    if (rows.length <= first + 1) return;
    rows.slice(first).forEach((row) => { row.hidden = true; });
    const more = Object.assign(document.createElement("button"), { type: "button", className: "pl-more", textContent: `Show All ${rows.length}` });
    more.addEventListener("click", () => { rows.forEach((row) => { row.hidden = false; }); more.remove(); });
    box.append(more);
}

const fromTo = (market) => `${month(market.quarters.at(-2))} to ${month(market.quarters.at(-1))}`;
const limits = `<details class="pl-doubt"><summary>What This Doesn't Prove</summary><p>A cut isn't a loss yet. A manager may raise the value again, and a loan can still be paid back in full. We don't say that any value is right or wrong. Two managers can give the same loan different values.</p><p>Each company is here once, with its largest loan. Loans that changed size by more than half, and companies with less than $25 million of loans, are left out.</p></details>`;

function moves(market) {
    const kinds = [...new Set(market.moves.map((row) => row[1]).filter(Boolean))].sort();
    return `<section class="pl-b pl-main"><h2 data-head></h2><p data-lead></p><div class="pl-row"><div class="pl-pills" role="group" aria-label="Which loans"><button type="button" data-moves="down">Cut</button><button type="button" data-moves="up">Raised</button></div><span class="pl-picks"><label class="pl-pick">Show <select data-order><option value="change">Largest change</option><option value="money">Most dollars</option><option value="split">Funds disagree</option></select></label><label class="pl-pick">Industry <select data-kind-of><option value="">All</option>${kinds.map((kind) => `<option>${kind}</option>`).join("")}</select></label></span></div><div data-list></div></section>${limits}${source(market)}`;
}

function drawMoves(market, root, page) {
    const pick = root.querySelector("[data-kind-of]"), asked = new URLSearchParams(location.search).get("industry") ?? "";
    let way = "down";
    pick.value = [...pick.options].some((option) => option.value === asked) ? asked : "";
    const size = (row) => round(row[3]) - round(row[2]), order = root.querySelector("[data-order]"), dollars = (row) => (Math.abs(row[3] - row[2]) * row[4]) / 100, gapOf = apartOf;
    const draw = () => {
        const kind = pick.value, rows = market.moves.filter((row) => (!kind || row[1] === kind) && (order.value !== "split" || gapOf(row) >= 5)), down = rows.filter((row) => row[3] < row[2]), up = rows.filter((row) => row[3] > row[2]), shown = (way === "down" ? down : up).sort((a, b) => (order.value === "money" ? dollars(b) - dollars(a) : order.value === "split" ? gapOf(b) - gapOf(a) : 0) || Math.abs(size(b)) - Math.abs(size(a)) || b[4] - a[4]), soft = up.filter((row) => row[1] === "Software").length;
        root.querySelectorAll("[data-moves]").forEach((one) => { one.setAttribute("aria-pressed", String(one.dataset.moves === way)); one.textContent = one.dataset.moves === "down" ? `Cut (${down.length})` : `Raised (${up.length})`; });
        root.querySelector("[data-head]").textContent = kind ? `${kind}: ${down.length} Cut, ${up.length} Raised` : way === "down" ? `${plural(down.length, "Company", "Companies")} Had a Loan Cut by $3 or More${order.value === "split" ? ", and Funds Disagree" : ""}` : `${plural(up.length, "Company", "Companies")} Had a Loan Raised by $3 or More${order.value === "split" ? ", and Funds Disagree" : ""}`;
        root.querySelector("[data-lead]").textContent = `Values per $100 lent, ${fromTo(market)}. ${!kind && way === "up" && soft >= 10 ? `${soft} of them are software companies, which were cut the most in early 2026. ` : ""}The gray dot is the value before. Press a company to see what each fund said.`;
        const list = root.querySelector("[data-list]");
        list.innerHTML = shown.length ? moveHead + shown.map((row) => moveRow(market, page, row)).join("") : `<p class="pl-empty">No company in this industry had a loan ${way === "down" ? "cut" : "raised"} by $3 or more.</p>`;
        shorten(list, innerWidth <= 900 ? 8 : 12);
    };
    root.addEventListener("click", (event) => { const button = event.target.closest("[data-moves]"); if (button) { way = button.dataset.moves; draw(); } });
    pick.addEventListener("change", draw); order.addEventListener("change", draw);
    if (pick.value && !market.moves.some((row) => row[1] === pick.value && row[3] < row[2])) way = "up";
    draw();
}

// ---------------------------------------------------------------- the visitor's own funds

const yourFunds = (market) => `<div data-funds></div><span data-card></span>${limits}${source(market)}`;

function drawFunds(market, root, page) {
    const box = root.querySelector("[data-funds]"), keep = (names) => { try { localStorage.setItem(MINE, JSON.stringify(names)); } catch { /* a private window can refuse */ } }, id = (fund) => fund[1] || fund[0];
    let mine = [];
    try { mine = JSON.parse(localStorage.getItem(MINE)) ?? []; } catch { /* nothing kept */ }
    const percentage = (value) => `${value < 0 ? "−" : "+"}${Math.abs(value).toFixed(1)}%`;
    const middleOf = (values) => { const sorted = values.filter((one) => one !== null).sort((a, b) => a - b), half = sorted.length / 2; return sorted.length ? (sorted[Math.ceil(half) - 1] + sorted[Math.floor(half)]) / 2 : null; };
    const usualWeak = market.quarters.map((_, quarter) => middleOf(market.weakFunds.map((one) => one[quarter])));
    const weakPart = (at_) => {
        const own = market.weakFunds[at_], now = own.at(-1), then = own.at(-5);
        if (now === null || own.filter((one) => one !== null).length < 3) return "";
        return `<div class="pl-health"><h3>${then === null || round(now) === round(then) ? "Weak Loans: No Change in a Year" : now > then ? "More Weak Loans Than a Year Ago" : "Fewer Weak Loans Than a Year Ago"}</h3><p>${round(now)} in 100 of its ${market.heldNow[at_]} companies have a loan worth less than $90 per $100 lent${then === null ? "" : round(now) === round(then) ? ", the same as a year ago" : `, ${now > then ? "up" : "down"} from ${round(then)} a year ago`}. In the typical fund it is ${round(usualWeak.at(-1))}. The values are each manager's own.</p>${frame(`health-${at_}`, `Companies with a loan worth less than $90, of 100: ${round(now)} now`)}</div>`;
    };
    const drawHealth = () => root.querySelectorAll('[data-chart^="health-"]').forEach((one) => {
        const at_ = +one.dataset.chart.slice(7), own = market.weakFunds[at_], both = [...own, ...usualWeak].filter((value) => value !== null), top = Math.max(12, Math.ceil(Math.max(...both) / 5) * 5 + 2), step = top > 25 ? 10 : 5;
        const line = (values) => market.quarters.map((day, quarter) => [place(day), values[quarter], day]), name = market.funds[at_][1] || "This fund";
        panels(one.querySelector("svg"), one.querySelector(".pl-tip"), { from: place(market.quarters[0]) - 0.05, to: place(market.quarters.at(-1)) + 0.05, ticks: years(2023, 2026), parts: [{ title: "Companies with a loan worth less than $90, of 100", brief: "Loan worth less than $90, of 100", tall: 130, top, grid: Array.from({ length: Math.floor(top / step) }, (_, place_) => (place_ + 1) * step), unit: whole, lines: [{ points: line(own), look: "blue", name, short: name.length < 6 ? name : "Fund" }, { points: line(usualWeak), look: "gray", name: "Typical fund", short: "Typical" }] }],
            say: (day) => { const quarter = market.quarters.indexOf(day); return `<b>${month(day)}</b><br>${safe(name)}: ${own[quarter] === null ? "fewer than 20 companies" : `${round(own[quarter])} in 100`}<br>Typical fund: ${round(usualWeak[quarter])} in 100`; } });
    });
    const part = (at_, example) => {
        const fund = market.funds[at_], [, , count, effect, change, fell, rose, worth] = fund, usual = market.typicalFund;
        const amount = (value) => `${value < 0 ? "−" : "+"}$${Math.abs(value).toFixed(1)}M`, side = (rows, title) => `<div><h3>${title}</h3>${rows.length ? rows.map(([name, kind, margin, a, b, much]) => { const address = page(name, margin); return `<div class="pl-side"><span>${address ? `<a href="private-loans?loan=${address}" target="_self" data-plain>${safe(name)} ›</a>` : `<b>${safe(name)}</b>`}<small>${kind ? `${kind}, ` : ""}${usd(a)} to ${usd(b)} per $100</small></span><b class="${much < 0 ? "pl-fell" : "pl-rose"}">${amount(much)}</b></div>`; }).join("") : "<p>None.</p>"}</div>`, [lost, gained] = market.tops[at_];
        const [name_, , , , , most] = (effect > 0 ? gained : lost)[0] ?? [], single = Math.abs(most) > Math.abs(effect) && Math.abs(effect) >= 1 ? ` ${safe(name_)} alone ${effect > 0 ? "added" : "took"} ${money(Math.abs(most))}. Without it, the others together ${effect > 0 ? "lost" : "gained"} ${money(Math.abs(most - effect))}.` : "";
        const flat = Math.abs(change) < 0.05, title = single ? `${fund[0]}: One Loan Made the Difference` : flat ? `${fund[0]}'s Loans Hardly Changed` : `${fund[0]}'s Loans ${change < 0 ? "Lost" : "Gained"} ${Math.abs(change).toFixed(1)}% in Three Months`;
        return `<section class="pl-b"><div class="pl-row"><h2>${safe(title)}</h2>${example ? '<span class="pl-badge">An example, pick yours above</span>' : `<button type="button" class="pl-drop" data-less="${safe(id(fund))}" aria-label="Remove ${safe(fund[0])}">Remove</button>`}</div><p>${fund[1] ? `${fund[1]}, ` : ""}${fromTo(market)}. ${single ? `Its loans ${change < 0 ? "lost" : "gained"} ${Math.abs(change).toFixed(1)}%. ` : ""}${Math.abs(usual) < 0.05 ? "The typical fund here hardly changed" : `The typical fund here: ${percentage(usual)}`}.${single}</p>
<div class="pl-tally"><div><b>${count}</b><span>of its loans could be followed for three months</span></div><div><b class="${fell ? "pl-fell" : ""}">${fell}</b><span>cut by $1 or more</span></div><div><b class="${rose ? "pl-rose" : ""}">${rose}</b><span>raised by $1 or more</span></div><div><b>${effect < 0 ? "−" : "+"}$${Math.abs(effect).toFixed(1)}M</b><span>on loans worth ${money(worth)} before</span></div></div>
<div class="pl-two pl-sides2">${side(lost, "Lost the Most")}${side(gained, "Gained the Most")}</div>${weakPart(at_)}</section>`;
    };
    const draw = () => {
        const chosen = mine.map((name) => market.funds.findIndex((fund) => id(fund) === name)).filter((at_) => at_ >= 0), rest = market.funds.filter((_, at_) => !chosen.includes(at_)).sort((a, b) => !a[1] - !b[1] || a[0].localeCompare(b[0])), example = market.funds.findIndex((fund) => fund[1] === EXAMPLE);
        box.innerHTML = `<section class="pl-b pl-ask"><div><h2>Which Funds Do You Own?</h2><p>You can buy many of these lenders like a stock. Your choice stays on this device.</p></div><div class="pl-row">${POPULAR.map((ticker) => market.funds.find((fund) => fund[1] === ticker)).filter((fund) => fund && !mine.includes(fund[1])).map((fund) => `<button type="button" class="pl-quick" data-quick="${fund[1]}">${fund[1]}</button>`).join("")}<label class="pl-pick pl-add"><select data-more aria-label="Add a fund"><option value="">All ${market.funds.length} funds</option>${rest.map((fund) => `<option value="${safe(id(fund))}">${safe(called(fund))}</option>`).join("")}</select></label></div></section>${chosen.length ? chosen.map((at_) => part(at_)).join("") : part(example, true)}`;
        drawHealth();
        box.querySelector("[data-more]").addEventListener("change", (event) => { mine = [event.target.value, ...mine]; keep(mine); draw(); });
    };
    root.addEventListener("click", (event) => { const drop = event.target.closest("[data-less]"), quick = event.target.closest("[data-quick]"); if (quick) { mine = [quick.dataset.quick, ...mine]; keep(mine); draw(); } if (drop) { mine = mine.filter((name) => name !== drop.dataset.less); keep(mine); draw(); } });
    draw();
}

// ---------------------------------------------------------------- startups

function startups(market) {
    const rounds = market.rounds, count = yearOf(rounds.count), day = rounds.quarters.at(-1);
    const calmYear = yearOf(rounds.count, rounds.quarters.findIndex((one) => one.startsWith("2019-12")) + 1), [top, topAt] = bestYear(rounds.count), low = Math.min(...rounds.large.slice(topAt)), back = (rounds.large.at(-1) - low) / (Math.max(...rounds.large) - low);
    return `<section class="pl-b pl-hero"><div><h2>Fewer Startup Funding Rounds. Very Large Rounds Are ${back >= 1 ? "at a Record" : back > .4 && back < .6 ? "Halfway Back" : "Recovering"}.</h2><p>In the last 12 months private technology and health companies raised money ${count.toLocaleString("en-US")} times, <b>${round((1 - count / top) * 100)}% less often</b> than in the best 12 months, up to ${month(rounds.quarters[topAt])}. It is also ${round((1 - count / calmYear) * 100)}% less often than in 2019, before that boom. Rounds of $100 million or more fell to ${low} a quarter in 2023 and are at ${rounds.large.at(-1)} now, against ${Math.max(...rounds.large)} at the peak.</p>${frame("startups", "Funding rounds a quarter, those of $100 million or more, and the Fed's rate")}</div>
<aside><h3>The Largest in ${span(day)}</h3><dl class="pl-top">${rounds.top.slice(0, 10).map(([name, sold, filed, report_, does]) => `<div><dt><a href="https://www.sec.gov/Archives/edgar/data/${report_}/" target="_blank" rel="noopener">${safe(neat(name))}</a>${does ? `<small>${does}</small>` : ""}</dt><dd><b>${money(sold)}</b></dd></div>`).join("")}</dl><small>Each name opens its notice at the SEC. A notice says what was sold by that day, so the whole round can be larger.</small></aside></section>
<details><summary>What Is Missing Here</summary><p>A company must tell the SEC within 15 days when it first sells shares privately. Some don't, or use another rule: we found no notice from OpenAI or Anthropic. So this shows the direction, not every sale.</p><p>We count sales and don't add up dollars, because a few notices hold invented or mistyped amounts. We read those of $100 million or more by hand, left out a few that can't be real, and left out those with fewer than three investors. Companies already on the stock market, funds and real estate aren't counted.</p></details>
<details><summary>What This Doesn't Prove</summary><p>Sales fell while the Fed raised its rate from near zero to above 5%. That fits, as money that earns 5% safely has less reason to go to a startup. But rates have come down since September 2024 and the number hasn't risen, so rates alone don't explain it.</p></details><p class="pl-src"><small>Sources: Form D notices to the SEC up to ${month(day)}, counted by BullArrow, and the Federal Reserve.</small></p>`;
}

// ---------------------------------------------------------------- private equity

const lowest12 = (counts) => Math.min(...counts.map((_, at_) => (at_ >= 3 ? yearOf(counts, at_ + 1) : Infinity)));

function equity(market) {
    const own = market.equity, days = Object.keys(own.size), ends = days.filter((day) => day.slice(5, 7) === "12"), grown = (year) => round((own.size[`${year}-12-31`] / own.size[`${year - 1}-12-31`] - 1) * 100), latest = +ends.at(-1).slice(0, 4);
    const count = yearOf(own.count), [top, topAt] = bestYear(own.count), low = lowest12(own.count), again = count >= top * 0.97;
    return `<section class="pl-b pl-hero"><div><h2>Private Equity Is Growing ${grown(latest) > grown(latest - 1) ? "Faster Again" : "More Slowly"}. It Slowed Sharply When Rates Rose.</h2><p>Private equity funds buy companies, often whole ones, and try to sell them for more later. They held <b>${trillions(own.size[ends.at(-1)])}</b> at the end of ${latest}. In 2021, with the Fed's rate near zero, they grew ${grown(2021)}%. In 2022, as it rose above 4%, only ${grown(2022)}%. In ${latest} it was ${grown(latest)}%.</p>${frame("equity", `Private equity funds held ${trillions(own.size[ends.at(-1)])} at the end of ${latest}, next to the Fed's interest rate`)}</div>
<aside><h3>Whose Money Is It?</h3><dl class="pl-steps even">${own.owners.slice(0, 5).map(([name, share]) => `<div><dt>${name}</dt><dd>${share}%</dd></div>`).join("")}<div><dt>All others, or not said</dt><dd>${100 - own.owners.slice(0, 5).reduce((sum, one) => sum + one[1], 0)}%</dd></div></dl><p><small>Large funds only. So a pension can depend on them, also for people who never bought one.</small></p>
<h3>Where Is the Debt?</h3><p>The funds themselves borrow little: ${own.debt}% of what they hold. The companies they buy often borrow much more, and part of that comes from the private loans on this page.</p><p class="pl-next">${go("industries", "Which industries have weak loans?")}</p></aside></section>
<div class="pl-two"><section class="pl-b"><h2>${again ? `New Funds Raise Money as Often as in the Boom${own.count.at(-1) < own.count.at(-2) * 0.85 ? ", but Fewer Lately" : ""}` : "How Often New Funds Raise Money"}</h2><p>${count.toLocaleString("en-US")} new funds reported their first $10 million or more in the last 12 months. The best 12 months before had ${(again && topAt === own.count.length - 1 ? Math.max(...own.count.map((_, at_) => (at_ >= 3 && at_ < own.count.length - 4 ? yearOf(own.count, at_ + 1) : 0))) : top).toLocaleString("en-US")}, the slowest ${low.toLocaleString("en-US")}. The last quarter had ${own.count.at(-1)}, after ${own.count.at(-2)}.</p>${frame("newfunds", "New private equity funds with $10 million or more, by quarter")}</section>
<section class="pl-b"><h2>The Largest Funds Raising Money</h2><dl class="pl-top wide">${own.top.slice(0, 8).map(([name, sold, filed, report_, does, ticker]) => `<div><dt><a href="https://www.sec.gov/Archives/edgar/data/${report_}/" target="_blank" rel="noopener">${safe(name)}</a><small>${does}${ticker ? `, <a href="stock?stock=${ticker}" target="_self" data-plain>${ticker}</a>` : ""}</small></dt><dd><b>${money(sold)}</b></dd></div>`).join("")}</dl><small class="pl-note">Money promised so far, by the newest notice to the SEC since ${month(own.quarters.at(-5))}. A ticker means that the manager itself is on the stock market.</small></section></div>
<details><summary>What Official Data Doesn't Show</summary><p>No official source says how many companies the funds have bought or sold, at what price, or what investors earned. Private firms sell those figures, so they aren't here.</p><p>The size is the managers' own estimate of what their holdings are worth. It grows with new money, with higher estimates, and when more funds have to report. Most funds report once a year, so we compare year ends.</p></details>
<details><summary>What This Doesn't Prove</summary><p>Growth slowed when interest rates rose, but stock prices fell in 2022 too. The figures can't tell the two apart. And ${latest === 2025 ? "2025 grew fast although the Fed's rate was still close to 4%, so a low rate isn't needed" : "other years grew at other rates"}.</p><p>We count a fund with several parts once if they report the same amount. The list of the largest is read by hand, and leaves out funds that anyone can join at any time.</p></details><p class="pl-src"><small>Sources: the SEC's statistics of private funds (Form PF) up to ${month(days.at(-1))}, Form D notices to the SEC up to ${month(own.quarters.at(-1))}, counted by BullArrow, and the Federal Reserve.</small></p>`;
}

function drawEquity(market, root) {
    const own = market.equity, chart = (name) => { const box = root.querySelector(`[data-chart="${name}"]`); return [box.querySelector("svg"), box.querySelector(".pl-tip")]; };
    const ends = Object.entries(own.size).filter(([day]) => day.slice(5, 7) === "12").map(([day, value]) => [+day.slice(0, 4) + 0.5, value / 1000, day]), from = ends[0][0] - 0.55, to = ends.at(-1)[0] + 0.55, year = (day) => +day.slice(0, 4);
    const change = (day) => { const before = own.size[`${year(day) - 1}-12-31`]; return before ? (own.size[day] / before - 1) * 100 : null; }, grew = ends.filter(([, , day]) => change(day) !== null).map(([when, , day]) => [when, change(day), day]), most = Math.max(...grew.map((one) => one[1]));
    const fed = fedPart(market, from, to); fed.title = "The Fed's interest rate";
    panels(...chart("equity"), { from, to, ticks: ends.filter((_, place_) => place_ % 2 === 0).map(([when, , day]) => [when, day.slice(0, 4)]), parts: [
        { title: "Held by private equity funds at the end of the year", brief: "Held at the end of the year", tall: 150, top: 10.5, year: 1, kind: "bars", unit: (value) => `$${value.toFixed(1)}T`, lines: [{ points: ends, look: "blue", strong: (value) => value === ends.at(-1)[1] }] },
        { title: "Growth in that year", tall: 90, top: most * 1.25, year: 1, kind: "bars", unit: (value) => `${round(value)}%`, lines: [{ points: grew, look: "blue", strong: (value) => value === most, peak: most }] }, fed],
        say: (day) => `<b>End of ${year(day)}</b><br>${trillions(own.size[day])}${change(day) === null ? "" : `, up ${round(change(day))}%`}<br>Fed's rate ${percentOf(fedAt(market, day))}` });
    const points = own.quarters.map((day, place_) => [place(day), own.count[place_], day]), high = Math.max(...own.count), start = 2018.1, end = points.at(-1)[0] + 0.13;
    panels(...chart("newfunds"), { from: start, to: end, ticks: years(2018, 2026, 2), parts: [{ title: "New funds with $10 million or more, by quarter", brief: "New funds of $10 million or more", tall: 150, top: high * 1.15, kind: "bars", unit: whole, lines: [{ points, look: "blue", strong: (value) => value === high, peak: high }] }, fedPart(market, start, end)],
        say: (day) => `<b>${span(day)}</b><br>${own.count[own.quarters.indexOf(day)]} new funds<br>Fed's rate ${percentOf(fedAt(market, day))}` });
}

const DRAWN = { "": [rightNow, drawNow], industries: [industries, drawIndustries], moves: [moves, drawMoves], funds: [yourFunds, drawFunds], equity: [equity, drawEquity], startups: [startups, (market, root) => { const box = root.querySelector('[data-chart="startups"]'); drawRounds(market, [box.querySelector("svg"), box.querySelector(".pl-tip")], 190, true); }] };
