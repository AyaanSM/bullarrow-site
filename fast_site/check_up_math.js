// How the check-up of funds and portfolios counts. check_up_page.js puts this text into the page, so everything is worked out in the visitor's
// browser and what somebody owns is sent nowhere but for the names of the holdings. tests/test_fund_check.py runs it as well.
// No backtick and no dollar sign with a brace can be in here. The rules in words are in docs/fund-check-up.md.

export const MATH = String.raw`
const YEARS = 20, BACK = 0.07, MONTHS = 60; // as in fund_report.py and fund_check.py
const STOCKS = "Stocks", ONE_COMPANY = { GOOG: "GOOGL", "BRK-A": "BRK-B", FOX: "FOXA", NWS: "NWSA" };
const LEAST_KNOWN = 0.7; // of the money needs five years of returns before the page says how far it fell
const sum = (list) => list.reduce((one, other) => one + other, 0);
const pairs = (flat) => { const out = []; for (let at = 0; at < flat.length; at += 2) out.push([flat[at], flat[at + 1]]); return out; };

/** What of a typed line can be used: [{ticker, value}], and the words that can't. "VOO 40,000, NVDA 5000" or one on each line. */
function readTyped(text) {
    const found = new Map(), wrong = [];
    for (const part of text.replace(/(\d),(?=\d{3}(\D|$))/g, "$1").split(/[\n,;]+/)) {
        const words = part.trim();
        if (!words) continue;
        const [, name, amount] = words.match(/^([A-Za-z][A-Za-z0-9.\-]{0,9})\s*[:=]?\s*\$?\s*(\d+(?:\.\d+)?)\s*%?$/) ?? [];
        if (!name || !(Number(amount) > 0)) { wrong.push(words); continue; }
        const ticker = name.toUpperCase().replace(".", "-");
        found.set(ticker, (found.get(ticker) ?? 0) + Number(amount));
    }
    return { holdings: [...found].map(([ticker, value]) => ({ ticker, value })), wrong };
}

/** The holdings of a saved portfolio with what each is worth. prices has {ticker: price}. left are those without one. */
function valued(lots, prices) {
    const found = new Map(), left = new Set();
    for (const lot of lots) {
        const own = Boolean(lot.name), price = own ? lot.price : prices[lot.ticker], key = (own ? "own " : "") + lot.ticker;
        if (!(price > 0) || !(lot.shares > 0)) { left.add(lot.ticker); continue; }
        const one = found.get(key) ?? { ticker: lot.ticker, value: 0, ...(own && { own: true, name: lot.name, kind: lot.kind }) };
        one.value += lot.shares * price;
        found.set(key, one);
    }
    return { holdings: [...found.values()], left: [...left] };
}

const keyOf = (id, names) => { const ticker = names[id]?.[1]; return ticker ? ONE_COMPANY[ticker] ?? ticker : "#" + id; };

/** Every company behind the holdings: [{key, name, ticker, share, direct, through: [[fund, share], ...]}], the largest first. */
function companiesOf(holdings, known) {
    const total = sum(holdings.map((one) => one.value)), out = new Map();
    const add = (key, name, ticker, share, fund) => {
        const one = out.get(key) ?? { key, name, ticker, share: 0, direct: 0, through: [] };
        one.share += share;
        if (fund) one.through.push([fund, share]); else one.direct += share;
        out.set(key, one);
    };
    for (const one of holdings) {
        const share = one.value / total, fund = !one.own && known.funds[one.ticker], stock = !one.own && known.stocks[one.ticker];
        if (fund) {
            const inside = new Map(); // two kinds of shares of a company are one
            for (const [id, part] of pairs(fund.held)) { const key = keyOf(id, known.names); inside.set(key, [id, (inside.get(key)?.[1] ?? 0) + part]); }
            for (const [key, [id, part]] of inside) { const [name, ticker] = known.names[id]; add(key, name, ticker ? ONE_COMPANY[ticker] ?? ticker : "", share * part, one.ticker); }
        } else if (stock) add(ONE_COMPANY[one.ticker] ?? one.ticker, stock[0], ONE_COMPANY[one.ticker] ?? one.ticker, share);
    }
    for (const one of out.values()) one.through.sort((a, b) => b[1] - a[1]);
    return [...out.values()].sort((a, b) => b.share - a.share);
}

/** The shares of a list that add up to 1, without what is below zero. */
function whole(parts) {
    const kept = Object.entries(parts).filter(([, share]) => share > 0), all = sum(kept.map(([, share]) => share));
    return kept.map(([name, share]) => [name, share / all]);
}

/** Where the money is: kinds of all of it, and sectors and countries of the part in stocks. unknown is the part of the stocks that a list can't place. */
function placesOf(holdings, known) {
    const total = sum(holdings.map((one) => one.value)), kinds = {}, sectors = {}, countries = {}, stock = { all: 0, sectors: 0, countries: 0 };
    const add = (list, name, share) => { list[name] = (list[name] ?? 0) + share; };
    for (const one of holdings) {
        const share = one.value / total, fund = !one.own && known.funds[one.ticker], company = !one.own && known.stocks[one.ticker];
        if (fund) {
            const mix = whole(fund.kinds), inStocks = share * (mix.find(([name]) => name === STOCKS)?.[1] ?? 0);
            for (const [name, part] of mix) add(kinds, name, share * part);
            stock.all += inStocks;
            for (const [list, found, count] of [[sectors, fund.sectors, "sectors"], [countries, fund.countries, "countries"]]) {
                const all = sum(Object.values(found));
                if (all < 0.5) continue; // too little is known
                for (const [name, part] of Object.entries(found)) add(list, name, inStocks * part / Math.max(all, 1));
                stock[count] += inStocks * Math.min(all, 1);
            }
        } else if (company) {
            add(kinds, STOCKS, share);
            stock.all += share;
            if (company[1] && company[1] !== "Unknown") { add(sectors, company[1], share); stock.sectors += share; }
            if (company[2]) { add(countries, company[2], share); stock.countries += share; }
        } else add(kinds, { Cash: "Cash", Crypto: "Crypto", "Real Estate": "Property", Bond: "Bonds" }[one.kind] ?? "Your Own Entries", share);
    }
    const sorted = (list, by) => Object.entries(list).map(([name, share]) => [name, by ? share / by : share]).filter(([, share]) => share >= 0.0005).sort((a, b) => b[1] - a[1]);
    return { kinds: sorted(kinds), sectors: sorted(sectors, stock.sectors), countries: sorted(countries, stock.countries), inStocks: stock.all, unknown: { sectors: stock.all ? 1 - stock.sectors / stock.all : 0, countries: stock.all ? 1 - stock.countries / stock.all : 0 } };
}

/** What a yearly fee takes from an amount over 20 years, as cost() in fund_report.py. */
const taken = (amount, fee) => amount * (1 + BACK) ** YEARS * (1 - (1 - fee) ** YEARS);

/** What each fund costs, the dearest in dollars first, and all of them together. A fund that is mostly another, cheaper one also says what the rest costs. */
function costsOf(holdings, known) {
    const rows = holdings.filter((one) => !one.own && known.funds[one.ticker]).map(({ ticker, value, asked }) => {
        const fund = known.funds[ticker], fee = fund.classes?.[asked] ?? fund.fee, [other, first] = fund.like ?? [], share = known.funds[other] ? same(fund, known.funds[other]) : first, base = known.cheap?.[other];
        const rest = base !== undefined && share < 0.9 && fee > base * 3 && fee >= 0.002 ? (fee - share * base) / (1 - share) : null;
        return { ticker, asked: asked ?? ticker, name: fund.name, value, fee, year: fee === null ? null : value * fee, long: fee === null ? null : taken(value, fee), like: other && fee > base ? { ticker: other, share, fee: base, rest } : null };
    }).sort((a, b) => (b.year ?? 0) - (a.year ?? 0));
    const paid = rows.filter((row) => row.fee !== null), value = sum(paid.map((row) => row.value)), year = sum(paid.map((row) => row.year));
    return { rows, value, year, long: sum(paid.map((row) => row.long)), fee: value ? year / value : 0 };
}

/** The share that two funds have in common: over all companies the smaller of the two shares. As same() in fund_report.py. */
function same(one, other) {
    const theirs = new Map(pairs(other.held));
    return sum(pairs(one.held).map(([id, share]) => Math.min(share, theirs.get(id) ?? 0)));
}

function overlapsOf(holdings, known) {
    const own = holdings.filter((one) => !one.own && (known.funds[one.ticker]?.kinds[STOCKS] ?? 0) >= 0.5).map((one) => one.ticker), out = [];
    own.forEach((one, at) => own.slice(at + 1).forEach((other) => out.push([one, other, same(known.funds[one], known.funds[other])])));
    return { funds: own, pairs: out.sort((a, b) => b[2] - a[2]) };
}

// ---------------------------------------------------------------- the past

const monthOf = (text) => Number(text.slice(0, 4)) * 12 + Number(text.slice(5, 7)) - 1;
const nameOfMonth = (month) => new Date(Date.UTC(Math.floor(month / 12), month % 12, 15)).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });

/** {month: return} from the month of the last value and the values up to it. */
function returnsOf(last, values) {
    const out = new Map(), end = monthOf(last);
    for (let at = 1; at < values.length; at += 1) if (values[at] > 0 && values[at - 1] > 0) out.set(end - (values.length - 1 - at), values[at] / values[at - 1] - 1);
    return out;
}

/** The largest fall of a line from a high to a low after it: {share, from, to} with the places of both. */
function worstFall(line) {
    let high = 0, worst = { share: 0, from: 0, to: 0 };
    line.forEach((value, at) => {
        if (value > line[high]) high = at;
        if (value / line[high] - 1 < worst.share) worst = { share: value / line[high] - 1, from: high, to: at };
    });
    return worst;
}

const grown = (returns, months) => months.reduce((line, month) => [...line, line.at(-1) * (1 + returns.get(month))], [1]);

/** How today's holdings, in today's amounts, would have done over five years: the shares are set back to today's each month. months has the
 *  returns of each holding by ticker, and market those of the S&P 500. Holdings with a gap or a shorter past are left out and named. */
function pastOf(holdings, months, market) {
    const total = sum(holdings.map((one) => one.value)), cash = (one) => one.own && one.kind === "Cash";
    const known = holdings.filter((one) => !one.own && months[one.ticker]?.size), end = Math.min(...known.map((one) => Math.max(...months[one.ticker].keys())), Math.max(...market.keys()));
    if (!known.length) return null;
    const span = Array.from({ length: MONTHS }, (_, at) => end - MONTHS + 1 + at), fits = known.filter((one) => span.every((month) => months[one.ticker].has(month)));
    const used = [...fits, ...holdings.filter(cash)], covered = sum(used.map((one) => one.value)) / total;
    const left = holdings.filter((one) => !used.includes(one)).map((one) => one.ticker);
    if (covered < LEAST_KNOWN || !fits.length || !span.every((month) => market.has(month))) return { covered, left, line: null };
    const shares = used.map((one) => one.value / total / covered);
    const mixed = new Map(span.map((month) => [month, sum(used.map((one, at) => shares[at] * (cash(one) ? 0 : months[one.ticker].get(month))))]));
    const line = grown(mixed, span), other = grown(market, span), worst = worstFall(line), theirs = worstFall(other);
    const during = span.slice(worst.from, worst.to), over = (returns) => grown(returns, during).at(-1) - 1;
    return {
        covered, left, line, other, worst, theirs, start: span[0] - 1, months: span, marketThen: during.length ? over(market) : 0,
        rows: fits.map((one) => ({ ticker: one.ticker, share: one.value / total, fell: during.length ? over(months[one.ticker]) : 0 })).sort((a, b) => a.fell - b.fell),
    };
}

/** Which of the groups of the past each fund of stocks is in, by its fee. */
function groupsOf(costs, known, past) {
    const out = past.groups.map((group) => ({ ...group, mine: [] }));
    for (const row of costs.rows) if (row.fee !== null && (known.funds[row.ticker].kinds[STOCKS] ?? 0) >= 0.8) out.find((group) => row.fee < group.below)?.mine.push(row.asked);
    return out.map((group) => { const all = group.ahead + group.behind + group.gone; return { ...group, all, shares: { ahead: group.ahead / all, behind: group.behind / all, gone: group.gone / all } }; });
}
`;
