// A report on every US stock fund for everybody, and its grade only for the site's admins. admin.js checks who asks.
//
//   /fund-reports                    the page for everybody (fund_new_page.js)
//   /admin/fund-reports              the older page with the grades (fund_report_page.js), for admins only
//   /fund-reports?compare=           up to three funds side by side (fund_compare.js), on both pages
//   /fund-reports/picture            what its first tab shows: six known funds, the company that newly came into many funds, two fees, how often funds keep up
//   /admin/fund-reports/names        every fund with its grade, fee and size, for the search
//   /admin/fund-reports/of?fund=     one fund's report, by ticker or by the SEC's number, with what it owns and the cheaper funds that own the same
//
// Visitors' page asks /fund-reports/names and /fund-reports/of. What they are sent holds neither the grade nor the places that it is made of, and no list is in
// its order. The page asks with new=1, which adds the funds that can't be graded ("more": SCHD, IVV, SPY ...). Without new=1 both
// answer as OPEN_PAGE needs it, the older page for visitors. It is kept as the way back.
//
// build_fund_grades.py and fetch_fund_holdings.py make the two files and say what is in them. docs/fund-grade.md has the rule and its test on the past.

import { NEW_PAGE } from "./fund_new_page.js";
import { OPEN_PAGE, PAGE } from "./fund_report_page.js";

const AGAIN = 600_000; // ms between looks for a newer file
const MARKET = "VOO", NAMED = 40, LARGE = 0.001; // a fund goes along with the names of all its companies, the two beside it with those of the first ones and of all with this share
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const empty = (name) => ({ name, looked: 0, mark: "", head: null, data: null, at: 0 });
const grades = empty("records/fund-check/grades.bin"), holdings = empty("records/fund-check/holdings.bin"), byTicker = new Map(), row = new Map(), moreByTicker = new Map(), moreRow = new Map();
const unpacked = (bytes) => new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).json();

/** The beginning of a file, or null before it was first made. Both files are packed in the same way. */
async function file(env, kept) {
    if (!env.BACKUPS) return null;
    if (Date.now() - kept.looked > AGAIN) {
        const found = await env.BACKUPS.get(kept.name, kept.mark ? { onlyIf: { etagDoesNotMatch: kept.mark } } : {});
        if (found?.body) {
            const data = await found.arrayBuffer(), size = new DataView(data).getUint32(0, true);
            Object.assign(kept, { mark: found.etag, data, head: await unpacked(new Uint8Array(data, 4, size)), at: 4 + size });
            if (kept === grades) {
                for (const [rows, tickers, all] of [[row, byTicker, kept.head.funds], [moreRow, moreByTicker, kept.head.more ?? []]]) {
                    rows.clear(); tickers.clear();
                    for (const one of all) { rows.set(one[0], one); for (const ticker of [one[2], ...one[5]]) if (ticker) tickers.set(ticker, one[0]); }
                }
            }
        }
        if (kept.head) kept.looked = Date.now();
    }
    return kept.head;
}

const partOf = (kept, who) => { const [at, length] = kept.head.places[who]; return unpacked(new Uint8Array(kept.data, kept.at + at, length)); };
const feeOf = (one) => one[12] ?? one[6], isNew = (url) => url.searchParams.get("new") === "1";
const rowOf = (who, more) => row.get(who) ?? (more ? moreRow.get(who) : undefined), called = (ticker, more) => byTicker.get(ticker) ?? (more ? moreByTicker.get(ticker) : undefined);
const middle = (values) => { const sorted = values.sort((a, b) => a - b); return sorted.length ? sorted[sorted.length >> 1] : null; };

/** What the fund owns, the S&P 500 fund and the index fund it is held against, and the cheaper funds that own much of the same. null where we have no list. */
async function ownsOf(env, fund, who, more) {
    const head = await file(env, holdings).catch(() => null);
    if (!head || !Object.hasOwn(head.places, who)) return null;
    const market = called(MARKET, more), like = fund.like?.[1] ? called(fund.like[1], more) : null, rival = like && Object.hasOwn(head.places, like) ? like : fund.kind === "US large" ? market : null;
    const [own, theirs, other] = await Promise.all([who, market, rival].map((one) => (one && Object.hasOwn(head.places, one) ? partOf(holdings, one) : null))), names = {};
    for (const it of [own, theirs, other]) for (let at = 0; at < (it?.held.length ?? 0); at += 2) if (it === own || at < NAMED * 2 || it.held[at + 1] >= LARGE) names[it.held[at]] = head.companies[it.held[at]];
    for (const at of [...(own.new ?? []), ...(own.gone ?? [])]) names[at] = head.companies[at];
    const about = (it, one) => it && { name: rowOf(one, more)[1], ticker: rowOf(one, more)[2], held: it.held, sectors: it.sectors, count: it.count };
    const { near: graded, nearAll, ...rest } = own, near = (more && nearAll) || graded;
    return { fund: { ...rest, name: rowOf(who, more)[1] }, market: about(theirs, market), rival: about(other, rival), names, near: await Promise.all(near.filter(([one]) => rowOf(one, more)).map(async ([one, share]) => { const it = rowOf(one, more), to = it[9] === null ? null : (await partOf(grades, one)).years.at(-1)?.[0] ?? null; return { who: one, name: it[1], ticker: it[2], fee: feeOf(it), gap: it[7], ten: it[9], share, size: head.sizes?.[one] ?? null, to }; })) };
}

export const fundReportPage = () => PAGE;
export const openReportPage = () => OPEN_PAGE;
export const newReportPage = () => NEW_PAGE;

const SIX = ["QQQ", "FCNTX", "ARKK", "VTI", "VOO", "SCHD"], TILES = 64, PAIR = ["SWPPX", "PEOPX"], LONG = 20, LEAST = 0.005; // the opening company is at least this share of one of the six
const pairs = (held) => Array.from({ length: held.length / 2 }, (_, at) => [held[at * 2], held[at * 2 + 1]]);
let drawn = { mark: "", answer: null };

/** What the first tab of the new page shows. Worked out from the two files, so it changes with them. A part whose figures are missing is null, and the page leaves it out. */
async function picture(env, head) {
    const lists = await file(env, holdings).catch(() => null);
    if (!lists) return { error: "The lists of holdings aren't there yet." };
    const mark = grades.mark + holdings.mark;
    if (drawn.mark === mark) return drawn.answer;
    const known = SIX.map((ticker) => [ticker, called(ticker, true)]).filter(([, who]) => who && Object.hasOwn(lists.places, who)), owned = await Promise.all(known.map(([, who]) => partOf(holdings, who)));
    const held = owned.map((one) => pairs(one.held).sort((a, b) => b[1] - a[1])), shares = held.map((one) => new Map(one));
    const fresh = (lists.newcomers ?? []).map(([who]) => who).find((who) => shares.some((one) => (one.get(who) ?? 0) >= LEAST)) ?? null;
    const shown = new Set([...held.flatMap((one) => one.slice(0, TILES).map(([who]) => who)), ...(fresh === null ? [] : [fresh])]);
    const same = {};
    for (let a = 0; a < known.length; a += 1) for (let b = a + 1; b < known.length; b += 1) {
        const both = held[a].filter(([who]) => shares[b].has(who)).map(([who, share]) => [who, Math.min(share, shares[b].get(who))]).sort((one, two) => two[1] - one[1]);
        same[`${known[a][0]} ${known[b][0]}`] = [both.reduce((all, one) => all + one[1], 0), both.slice(0, 4).map(([who]) => who)];
        for (const [who] of both.slice(0, 4)) shown.add(who);
    }
    const two = (await Promise.all(PAIR.map((ticker) => { const who = called(ticker, true); return who ? partOf(grades, who) : null; }))).filter(Boolean), last = Math.min(...two.map((one) => one.years.at(-1)?.[0] ?? 0));
    const costs = two.map((one) => { const years = one.years.filter(([year, own]) => year > last - LONG && year <= last && own !== null); return years.length === LONG ? { name: one.name, ticker: one.ticker, fee: one.cost ?? -one.signs[0][1], became: years.reduce((all, [, own]) => all * (1 + own), 10000) } : null; });
    const first = called(MARKET, true), market = first ? await partOf(grades, first) : null;
    drawn = { mark, answer: {
        made: head.made, any: head.any, fresh,
        funds: known.map(([ticker, who], at) => ({ ticker, name: rowOf(who, true)[1], fee: feeOf(rowOf(who, true)), day: owned[at].day, link: owned[at].link, count: owned[at].count, held: held[at].slice(0, TILES) })),
        names: Object.fromEntries([...shown].map((who) => [who, lists.companies[who]])), shares: Object.fromEntries([...shown].map((who) => [who, shares.map((one) => one.get(who) ?? 0)])), same,
        pair: costs.length === 2 && costs.every(Boolean) ? { first: last - LONG + 1, last, funds: costs } : null,
        market: market?.index === "S&P 500" ? market.years.filter((one) => one[2] !== null).map(([year, , index]) => [year, index]) : [],
    } };
    return drawn.answer;
}

const GRADE = 4, LISTED = ["made", "year", "kinds", "sizes", "any"], TOLD = ["made", "kinds", "any", "middle", "typical", "owns"]; // what visitors get is named here, so that something new stays inside until it is added
const OF_A_FUND = ["who", "name", "ticker", "tickers", "kind", "index", "years", "fees", "cost", "classes", "sold", "limits", "like", "managers", "buying", "leaves", "narrow", "plain", "low", "taxes", "family", "filed", "link", "year"];
const some = (all, names) => Object.fromEntries(names.filter((name) => all[name] !== undefined).map((name) => [name, all[name]]));

/** The answer of fundReport without the grade. Of the five signs the place among other funds stays only for the fee, as the five places together are the grade. */
export async function openReport(env, url, what) {
    if (what === "fund-reports/picture") { const head = await file(env, grades), answer = head ? await picture(env, head) : { error: "missing" }; return answer.error ? say({ error: "The reports can't be read right now. Try again in a moment." }, 503) : say(answer); }
    const found = await fundReport(env, url, what);
    if (!found) return null;
    const all = await found.json();
    if (all.error) return say({ error: found.status === 404 ? all.error : "The reports can't be read right now. Try again in a moment." }, found.status);
    if (what === "fund-reports/names") return say({ ...some(all, LISTED), funds: all.funds.map((one) => one.with(GRADE, "")) });
    return say({ ...some(all, TOLD), fund: { ...some(all.fund, OF_A_FUND), signs: all.fund.signs.map(([place, value], at) => [at ? null : place, value]) } });
}

/** The answer to an address of the reports, or null for any other. */
export async function fundReport(env, url, what) {
    if (!["fund-reports/names", "fund-reports/of"].includes(what)) return null;
    const head = await file(env, grades);
    if (!head) return say({ error: "The file with the grades isn't in the private storage yet. Start the job Grade the stock funds on GitHub once." }, 503);
    if (what === "fund-reports/names") {
        const { sizes = {}, near: graded = {}, nearAll } = (await file(env, holdings).catch(() => null)) ?? {}, more = isNew(url), near = (more && nearAll) || graded, listed = more ? [...head.funds, ...(head.more ?? [])] : head.funds, tickers = new Map(listed.map((one) => [one[0], one[2] || one[1]]));
        return say({ made: head.made, year: head.year, kinds: head.kinds, sizes: head.sizes, odds: head.odds, any: head.any, grades: head.grades, funds: listed.map((one) => [...Array.from({ length: 16 }, (_, at) => one[at] ?? null), sizes[one[0]] ?? null, near[one[0]] && tickers.has(near[one[0]][0]) ? [tickers.get(near[one[0]][0]), near[one[0]][1]] : null]) });
    }
    const asked = (url.searchParams.get("fund") ?? "").toUpperCase(), more = isNew(url), who = rowOf(asked, more) ? asked : called(asked, more);
    if (!who) return say({ error: "We have no report on this fund. It may be a bond or mixed fund, too new, or closed." }, 404);
    const fund = await partOf(grades, who), alike = head.funds.filter((one) => one[3] === fund.kind && one[13] && !one[14] && one[12] !== null);
    return say({ made: head.made, kinds: head.kinds, odds: head.odds, any: head.any, grades: head.grades, cuts: head.cuts?.[fund.kind], middle: head.middle?.[fund.kind], typical: middle((fund.plain ? alike.filter((one) => one[15]) : alike).map((one) => one[12])), fund: { ...fund, who }, owns: await ownsOf(env, fund, who, more) });
}
