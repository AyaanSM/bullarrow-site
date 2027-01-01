// What an owner of a fund that isn't on the stock market wants to know: can I get my money out, what did it become, what does it cost?
// Drawn on the fund's page of Private Loans from data/private_fund_checks.json. private_loans.js, which stands before this file, has the small helpers.

const dollars = (value) => `$${Math.round(value).toLocaleString("en-US")}`;
const nearly = (value) => `${Math.round(value)}%`;
const part_of = (round) => round.part ?? round.paid / round.asked;
const spoken = (day) => `${MONTHS[+day.slice(5, 7) - 1]} ${+day.slice(8)}, ${day.slice(0, 4)}`;
const pfLine = (name, value, about = "", kind = "") => `<div${kind ? ` class="${kind}"` : ""}><span>${name}${about ? `<small>${about}</small>` : ""}</span><b>${value}</b></div>`;
const pfLink = (address, text) => `<a href="${address}" target="_blank" rel="noopener noreferrer">${text}</a>`;

// Asking for everything in each round that wasn't paid in full: what comes back each time, as parts of 1
function pfSteps(check) {
    let left = 1;
    return check.rounds.filter((round) => part_of(round) < 1).map((round) => { const got = left * part_of(round); left -= got; return { round, got, left }; });
}

// The worth of 1 dollar at the end of each month: in the fund, with its payouts kept as cash, and at the Fed's rate
function pfWorth(check, kind) {
    const first = check.values[0][1], fund = [1], cash = [1];
    let paid = 0;
    check.values.slice(1).forEach(([day, value], at) => {
        paid += check.payouts[kind][at];
        fund.push((value + paid) / first);
        cash.push(cash[at] * (1 + (check.cash[at] / 100) * (new Date(Date.UTC(+day.slice(0, 4), +day.slice(5, 7), 0)).getUTCDate() / 360)));
    });
    return { fund, cash, shares: check.values.at(-1)[1] / first, paid: paid / first };
}

function pfCosts(check, kind) {
    const { quarter } = check, a_year = (sum, of) => (sum / of) * 4, manager = a_year(quarter.manager, quarter.assets), other = a_year(quarter.other, quarter.assets), sellers = kind === "S" ? a_year(quarter.sellers, quarter.assetsS) : 0;
    return { manager, other, sellers, all: manager + other + sellers };
}

function pfPicture(check, worth, amount) {
    const all = [...worth.fund, ...worth.cash].map((value) => value * amount), low = Math.min(...all), high = Math.max(...all), wide = 560, tall = 190, foot = 26, x = (at) => (at / (worth.fund.length - 1)) * wide, y = (value) => 8 + ((high - value * amount) / (high - low || 1)) * (tall - foot - 16);
    const path = (values) => values.map((value, at) => `${at ? "L" : "M"}${x(at).toFixed(1)} ${y(value).toFixed(1)}`).join("");
    const day = (at) => short(check.values[at][0]);
    return `<div class="pf-chart"><svg class="pf-line" viewBox="0 0 ${wide} ${tall}" preserveAspectRatio="none" aria-hidden="true"><path class="base" d="M0 ${y(1)}H${wide}"/><path class="cash" d="${path(worth.cash)}"/><path class="fund" d="${path(worth.fund)}"/></svg><span class="pf-top">${dollars(high)}</span><span class="pf-low">${dollars(amount)}</span><div class="pf-days"><span>${day(0)}</span><span>${day(check.values.length - 1)}</span></div></div>`;
}

function pfDraw(check, amount, kind) {
    const steps = pfSteps(check), back_in = 1 - steps.at(-1).left, worth = pfWorth(check, kind), costs = pfCosts(check, kind), { quarter } = check, sum = worth.fund.at(-1), gain = (sum - 1) * 100, cash = worth.cash.at(-1), last = check.rounds.at(-1);
    const cover = (income, paid) => `${Math.round((income / paid) * 100)} cents`, below = Math.round((1 - quarter.worth / quarter.cost) * 100), payout = (at) => `${(check.payouts[kind].at(at) * 100).toFixed(kind === "S" ? 1 : 0)} cents`;
    const earned = quarter.income + quarter.interest + quarter.manager + quarter.sellers + quarter.other, of = (sum) => Math.round((sum / earned) * 100), three = [of(quarter.income), of(quarter.interest), of(quarter.manager)];
    const went = [["Investors", three[0], "you"], ["Banks and others it borrowed from", three[1], "banks"], ["The manager", three[2], "manager"], ["Other costs", 100 - three[0] - three[1] - three[2], "left"]];
    const { [kind]: rate, cash: cash_rate, from, to } = check.longRun, month_of = (round) => `${MONTHS[+round.closed.slice(5, 7) - 1]}`;
    return `<section class="pl-b"><h2>Can I Get My Money Out?</h2><p class="pf-answer">Yes, but in parts: lately about half each time, and about ${nearly(back_in * 100)} after asking three times.</p>
<div class="pf-out"><div><p class="pf-q">If you had asked for all ${dollars(amount)} three times in a row</p><div class="pf-stack" role="img" aria-label="${steps.map((step) => `${month_of(step.round)} ${dollars(step.got * amount)}`).join(", ")}, still in the fund ${dollars(steps.at(-1).left * amount)}">${steps.map((step) => `<i class="${step.round.estimate ? "est" : ""}" style="flex:${step.got}"><span>${month_of(step.round).slice(0, 3)}</span></i>`).join("")}<i class="left" style="flex:${steps.at(-1).left}">Left</i></div>
<div class="pf-rows">${steps.map((step) => pfLine(`${month_of(step.round)} round`, `${step.round.estimate ? "about " : ""}${dollars(step.got * amount)}`, `${Math.round(part_of(step.round) * 100)}% of ${step === steps[0] ? "what you asked for" : "the rest"}`)).join("")}${pfLine("Still in the fund", `about ${dollars(amount - steps.reduce((all, step) => all + Math.round(step.got * amount), 0))}`, "", "pf-sum")}</div></div>
<div><p class="pf-q">Paid out of each $100 that investors asked for</p>${check.rounds.map((round) => { const part = Math.round(part_of(round) * 100); return `<a class="pf-round" href="${round.report}" target="_blank" rel="noopener noreferrer"><span class="go">${short(round.closed)}</span><i><u class="${round.estimate ? "est" : ""}" style="width:${part}%"></u></i><b>${round.estimate ? "~" : ""}$${part}</b></a>`; }).join("")}
<p class="pf-say">The fund usually buys back up to ${check.limit}% of its shares every three months. In May and August investors asked for ${check.asked}%, in December for about ${check.askedLast}%.</p></div></div>
<small>The ${short(last.closed)} figure is the fund's estimate, and the final one is due in February. For all three rounds together the fund says "nearly 90%". Counted as if the value of a share stood still.</small></section>
<div class="pl-two pf-pair"><section class="pl-b"><h2>What Did ${dollars(amount)} Become?</h2><p class="pf-answer">${dollars(sum * amount)} in ${check.values.length - 1} months, ${gain < 0 ? "down" : "up"} ${Math.abs(gain).toFixed(1)}%. Since ${from.slice(-4)} it was ${rate}% a year.</p>${pfPicture(check, worth, amount)}
<div class="pf-rows">${pfLine('<i class="k fund"></i>In this fund', dollars(sum * amount), `Your shares fell ${((1 - worth.shares) * 100).toFixed(1)}% to ${dollars(worth.shares * amount)}, and you were paid ${dollars(worth.paid * amount)}`)}${pfLine('<i class="k cash"></i>In cash at the Fed’s rate', dollars(cash * amount), "Without this risk, and free to take out")}${pfLine("A longer time", `${rate}% a year`, `${from} to ${to}, by the fund’s own count, payouts reinvested${check.buying[kind] ? ", before a fee for buying" : ""}. Cash made ${cash_rate}% a year`)}</div></section>
<section class="pl-b"><h2>What Does It Cost?</h2><p class="pf-answer">${dollars(costs.all * amount)} a year, or ${(costs.all * 100).toFixed(1)}% of your money, before the interest that the fund pays.</p><div class="pf-rows">${pfLine("The manager", dollars(costs.manager * amount), "A fixed fee, and a share of the income")}${costs.sellers ? pfLine("Those who sell and look after your shares", dollars(costs.sellers * amount), "Only in Class S") : ""}${pfLine("Other costs and tax", dollars(costs.other * amount))}${check.buying[kind] ? pfLine("Buying", `up to ${check.buying[kind]}%`, "Taken by those who sell the shares. Not in the figures on this page") : ""}${pfLine("Leaving within a year of buying", `${check.early}%`, "Taken off the money you get back. Not in the figures on this page")}</div><p class="pf-q pf-went">Where each $100 went that its loans earned</p><div class="pf-stack pf-thin" role="img" aria-label="${went.map(([name, part]) => `${name} $${part}`).join(", ")}">${went.map(([, part, look]) => `<i class="${look}" style="flex:${part}"></i>`).join("")}</div><div class="pf-key">${went.map(([name, part, look]) => `<span><i class="${look}"></i>${name} <b>$${part}</b></span>`).join("")}</div><p class="pf-say">At the pace of July to September 2026. The results on this page are after all these yearly costs.</p></section></div>
<div class="pl-two pf-pair"><section class="pl-b"><h2>Does It Earn What It Pays Out?</h2><p class="pf-answer">Not fully, but the gap got smaller.</p><div class="pf-rows">${pfLine("July to September 2026", cover(quarter.income, quarter.paid), "Earned after costs, for each $1 paid out")}${pfLine("January to September 2026", cover(quarter.incomeYear, quarter.paidYear))}${pfLine("Payout for one share, each month", payout(-1), `It was ${payout(0)} until June 2026`)}</div><p class="pf-say">When a fund pays out more than it earns, a share loses value, unless the loans gain some.</p></section>
<section class="pl-b"><h2>How Are Its Loans Doing?</h2><p class="pf-answer">The fund values them ${below}% below what it paid.</p><div class="pf-rows">${pfLine("Loans in trouble, of all money lent", `${quarter.trouble}%`, `The fund no longer counts on their interest. It was ${quarter.troubleBefore}% in June`)}${pfLine("Borrowed for each $1 of investors", `${Math.round((quarter.debt / quarter.assets) * 100)} cents`, "Makes gains and losses larger")}${pfLine("Companies it lends to", check.companies)}</div><p class="pf-say">Loans and debt on ${spoken(quarter.end)}. Its Loans, above, compares their values with other managers'.</p></section></div>
<p class="pf-say"><b>What this doesn't prove.</b> Past rounds don't tell how much the next one will pay. The fund's board decides each time, and it may skip a round. Requests after a death, a disability or a divorce are paid first.</p>
<p class="pl-src"><small>Source: the fund's ${pfLink(quarter.report, "quarterly report")}, ${pfLink(last.report, "letter to investors")} and monthly reports to the SEC, its ${pfLink(check.longRun.report, "own returns")}, and the Federal Reserve's average rate. Press a round to see its report. Counted by BullArrow on ${spoken(check.checked)}. Payouts aren't reinvested, taxes are left out. For information only, not advice to buy, sell or hold.</small></p>`;
}

// The two parts of the fund's page: the owner's money, and the comparison of the loans that private_loans.js draws
function fundCheck(check, root) {
    const page = root.querySelector(".pl-fund"), lead = [...page.children].filter((part) => !part.matches(".pl-back, h1")), loans = document.createElement("div"), money_part = document.createElement("div");
    const intro = `<p class="pl-say">You can't always sell. In March everybody who asked got all of their money. Since May it is about <b>half</b> each time.</p><p class="pl-lead">This fund, also called ${check.short}, lends to ${check.companies} companies. It isn't on the stock market, so only the fund buys your shares back.</p>`;
    loans.className = "pf-loans";
    loans.append(...lead);
    money_part.innerHTML = `${intro}<div class="pf-ask"><label>Your Amount<span>$<input inputmode="numeric" maxlength="11" value="10,000" aria-label="Your amount in dollars"></span></label><div role="group" aria-label="Share class"><small><b>Your Shares</b>As your statement says. Class S costs more a year</small><button type="button" data-class="I" aria-pressed="true">Class I</button><button type="button" data-class="S" aria-pressed="false">Class S</button></div></div><div data-check></div>`;
    const tabs = document.createElement("div");
    tabs.className = "pf-tabs";
    tabs.setAttribute("role", "group");
    tabs.innerHTML = '<button type="button" data-tab="money">Your Money</button><button type="button" data-tab="loans">Its Loans</button>';
    page.append(tabs, money_part, loans);
    const field = money_part.querySelector("input"), box = money_part.querySelector("[data-check]");
    let amount = 10000, kind = "I";
    const draw = () => { box.innerHTML = pfDraw(check, amount, kind); };
    const open = (name) => { money_part.hidden = name !== "money"; loans.hidden = name === "money"; tabs.querySelectorAll("button").forEach((one) => one.setAttribute("aria-pressed", String(one.dataset.tab === name))); };
    field.addEventListener("input", () => {
        const asked = +field.value.replace(/\D/g, "");
        field.value = asked ? asked.toLocaleString("en-US") : "";
        if (asked) { amount = asked; draw(); }
    });
    field.addEventListener("blur", () => { field.value = amount.toLocaleString("en-US"); });
    money_part.addEventListener("click", (event) => {
        const one = event.target.closest("[data-class]");
        if (!one) return;
        kind = one.dataset.class;
        money_part.querySelectorAll("[data-class]").forEach((other) => other.setAttribute("aria-pressed", String(other === one)));
        draw();
    });
    tabs.addEventListener("click", (event) => { const one = event.target.closest("[data-tab]"); if (one) open(one.dataset.tab); });
    draw();
    open(new URLSearchParams(location.search).get("view") === "loans" ? "loans" : "money");
}

// The way in from the start of Private Loans
const fundCheckCard = (data) => Object.entries(data.checks ?? {}).map(([id, check]) => { const fund = data.funds.find((one) => one.id === id); return fund ? `<a class="pl-b pf-card" href="private-loans?fund=${id}" target="_self" data-plain><b>Can You Get Your Money Out of a Private Fund?</b><span>Since May, ${safe(fund.n)} has paid about half of what people asked for each time. Count it with your own amount ›</span></a>` : ""; }).join("");
