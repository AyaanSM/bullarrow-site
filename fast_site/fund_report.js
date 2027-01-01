// A report on every US stock fund for everybody, and its grade only for the site's admins. admin.js checks who asks.
//
//   /fund-reports                    the page (fund_report_page.js). /admin/fund-reports leads there
//   /fund-reports?compare=           up to three funds side by side (fund_compare.js), the same page
//   /admin/fund-reports/names        every fund with its grade, fee and size, for the search
//   /admin/fund-reports/of?fund=     one fund's report, by ticker or by the SEC's number, with what it owns and the cheaper funds that own the same
//
// Everybody can open /fund-reports, where admins get this page and visitors OPEN_PAGE, which asks /fund-reports/names and /fund-reports/of. What visitors
// are sent holds neither the grade nor the places that it is made of, and no list is in its order.
//
// build_fund_grades.py and fetch_fund_holdings.py make the two files and say what is in them. docs/fund-grade.md has the rule and its test on the past.

import { OPEN_PAGE, PAGE } from "./fund_report_page.js";

const AGAIN = 600_000; // ms between looks for a newer file
const MARKET = "VOO", NAMED = 40, LARGE = 0.001; // a fund goes along with the names of all its companies, the two beside it with those of the first ones and of all with this share
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const empty = (name) => ({ name, looked: 0, mark: "", head: null, data: null, at: 0 });
const grades = empty("records/fund-check/grades.bin"), holdings = empty("records/fund-check/holdings.bin"), byTicker = new Map(), row = new Map();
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
                byTicker.clear(); row.clear();
                for (const one of kept.head.funds) { row.set(one[0], one); for (const ticker of [one[2], ...one[5]]) if (ticker) byTicker.set(ticker, one[0]); }
            }
        }
        if (kept.head) kept.looked = Date.now();
    }
    return kept.head;
}

const partOf = (kept, who) => { const [at, length] = kept.head.places[who]; return unpacked(new Uint8Array(kept.data, kept.at + at, length)); };
const feeOf = (one) => one[12] ?? one[6];
const middle = (values) => { const sorted = values.sort((a, b) => a - b); return sorted.length ? sorted[sorted.length >> 1] : null; };

/** What the fund owns, the S&P 500 fund and the index fund it is held against, and the cheaper funds that own much of the same. null where we have no list. */
async function ownsOf(env, fund, who) {
    const head = await file(env, holdings).catch(() => null);
    if (!head || !Object.hasOwn(head.places, who)) return null;
    const market = byTicker.get(MARKET), like = fund.like?.[1] ? byTicker.get(fund.like[1]) : null, rival = like && Object.hasOwn(head.places, like) ? like : fund.kind === "US large" ? market : null;
    const [own, theirs, other] = await Promise.all([who, market, rival].map((one) => (one && Object.hasOwn(head.places, one) ? partOf(holdings, one) : null))), names = {};
    for (const it of [own, theirs, other]) for (let at = 0; at < (it?.held.length ?? 0); at += 2) if (it === own || at < NAMED * 2 || it.held[at + 1] >= LARGE) names[it.held[at]] = head.companies[it.held[at]];
    for (const at of [...(own.new ?? []), ...(own.gone ?? [])]) names[at] = head.companies[at];
    const about = (it, one) => it && { name: row.get(one)[1], ticker: row.get(one)[2], held: it.held, sectors: it.sectors, count: it.count };
    const { near, ...rest } = own;
    return { fund: { ...rest, name: row.get(who)[1] }, market: about(theirs, market), rival: about(other, rival), names, near: near.filter(([one]) => row.has(one)).map(([one, share]) => { const it = row.get(one); return { who: one, name: it[1], ticker: it[2], fee: feeOf(it), gap: it[7], ten: it[9], share, size: head.sizes?.[one] ?? null }; }) };
}

export const fundReportPage = () => PAGE;
export const openReportPage = () => OPEN_PAGE;

const GRADE = 4, LISTED = ["made", "year", "kinds", "sizes", "any"], TOLD = ["made", "kinds", "any", "middle", "typical", "owns"]; // what visitors get is named here, so that something new stays inside until it is added
const OF_A_FUND = ["who", "name", "ticker", "tickers", "kind", "index", "years", "fees", "cost", "classes", "sold", "limits", "like", "managers", "buying", "leaves", "narrow", "plain", "low", "taxes", "family", "filed", "link", "year"];
const some = (all, names) => Object.fromEntries(names.filter((name) => all[name] !== undefined).map((name) => [name, all[name]]));

/** The answer of fundReport without the grade. Of the five signs the place among other funds stays only for the fee, as the five places together are the grade. */
export async function openReport(env, url, what) {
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
        const { sizes = {}, near = {} } = (await file(env, holdings).catch(() => null)) ?? {}, tickers = new Map(head.funds.map((one) => [one[0], one[2] || one[1]]));
        return say({ made: head.made, year: head.year, kinds: head.kinds, sizes: head.sizes, odds: head.odds, any: head.any, grades: head.grades, funds: head.funds.map((one) => [...Array.from({ length: 16 }, (_, at) => one[at] ?? null), sizes[one[0]] ?? null, near[one[0]] && tickers.has(near[one[0]][0]) ? [tickers.get(near[one[0]][0]), near[one[0]][1]] : null]) });
    }
    const asked = (url.searchParams.get("fund") ?? "").toUpperCase(), who = Object.hasOwn(head.places, asked) ? asked : byTicker.get(asked);
    if (!who) return say({ error: "We have no report on this fund. It may be a bond or mixed fund, too new, or closed." }, 404);
    const fund = await partOf(grades, who), alike = head.funds.filter((one) => one[3] === fund.kind && one[13] && !one[14] && one[12] !== null);
    return say({ made: head.made, kinds: head.kinds, odds: head.odds, any: head.any, grades: head.grades, cuts: head.cuts?.[fund.kind], middle: head.middle?.[fund.kind], typical: middle((fund.plain ? alike.filter((one) => one[15]) : alike).map((one) => one[12])), fund: { ...fund, who }, owns: await ownsOf(env, fund, who) });
}
