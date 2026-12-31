// A grade and a report for every US stock fund, only for the site's admins. admin.js checks who asks.
//
//   /admin/fund-reports              the page (fund_report_page.js)
//   /admin/fund-reports?compare=   up to three funds side by side (fund_compare.js), the same page
//   /admin/fund-reports/names        every fund with its grade, for the search
//   /admin/fund-reports/of?fund=     one fund's report, by ticker or by the SEC's number, with what it owns where we know it
//
// build_fund_grades.py makes the file and says what is in it. docs/fund-grade.md has the rule and its test on the past.

import { ownedBy } from "./check_up.js";
import { PAGE } from "./fund_report_page.js";

const FILE = "records/fund-check/grades.bin", AGAIN = 600_000; // ms between looks for a newer file
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const kept = { looked: 0, mark: "", head: null, data: null, at: 0, byTicker: new Map() };
const unpacked = (bytes) => new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).json();

async function file(env) {
    if (!env.BACKUPS) return null;
    if (Date.now() - kept.looked > AGAIN) {
        const found = await env.BACKUPS.get(FILE, kept.mark ? { onlyIf: { etagDoesNotMatch: kept.mark } } : {});
        if (found?.body) {
            const data = await found.arrayBuffer(), size = new DataView(data).getUint32(0, true), head = await unpacked(new Uint8Array(data, 4, size));
            const byTicker = new Map(head.funds.flatMap(([who, , ticker, , , others]) => [ticker, ...others].filter(Boolean).map((one) => [one, who])));
            Object.assign(kept, { mark: found.etag, data, at: 4 + size, head, byTicker });
        }
        if (kept.head) kept.looked = Date.now();
    }
    return kept.head;
}

export const fundReportPage = () => PAGE;

/** The answer to an address of the reports, or null for any other. */
export async function fundReport(env, url, what) {
    if (!["fund-reports/names", "fund-reports/of"].includes(what)) return null;
    const head = await file(env);
    if (!head) return say({ error: "The file with the grades isn't in the private storage yet. Start the job Grade the stock funds on GitHub once." }, 503);
    if (what === "fund-reports/names") return say({ made: head.made, year: head.year, kinds: head.kinds, sizes: head.sizes, odds: head.odds, any: head.any, grades: head.grades, funds: head.funds });
    const asked = (url.searchParams.get("fund") ?? "").toUpperCase(), who = Object.hasOwn(head.places, asked) ? asked : kept.byTicker.get(asked);
    if (!who) return say({ error: "We have no report on this fund. It may be a bond or mixed fund, too new, or closed." }, 404);
    const [at, length] = head.places[who], fund = await unpacked(new Uint8Array(kept.data, kept.at + at, length));
    return say({ made: head.made, kinds: head.kinds, odds: head.odds, any: head.any, grades: head.grades, cuts: head.cuts?.[fund.kind], middle: head.middle?.[fund.kind], fund: { ...fund, who }, owns: await ownedBy(env, [fund.ticker, ...fund.tickers].filter(Boolean)) });
}
