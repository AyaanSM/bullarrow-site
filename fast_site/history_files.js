// What the page Company Financials (history.js) asks for. admin.js lets only admins in here, as this part is to be paid for later.
//
//   /admin/history                    the page
//   /admin/history/list               every company with its names and years, which the page searches
//   /admin/history/start              the lists of the start page and the newest reports, from company_lists.py
//   /admin/history/sold?of=1800,1551152   the names of businesses that these companies bought, sold or split off, from fetch_sold.py
//   /admin/history/company?id=40545   everything about one company, by its number at the SEC
//   /admin/history/notes?id=40545     what the other Insights pages know about it, from company_notes.py
//
// fetch_company_files.py makes the files. They are only in the private storage: company-history/now.json names the newest one. Its beginning says where
// each company is in it, so one company is one small read. There is no way to ask for more than one at a time.

const DRAWERS = 64; // files that company_notes.py spreads the companies over
const KEEP = 5 * 60 * 1000; // ms that a copy of the Worker trusts what it knows
const HEADERS = { "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000", "x-content-type-options": "nosniff" };
let kept = null;

const say = (error, status) => new Response(JSON.stringify({ error }), { status, headers: { ...HEADERS, "content-type": "application/json" } });

/** {file, places}: the name of the newest file, and three numbers for each company, in the order of its number at the SEC. */
export async function newest(env) {
    if (kept && Date.now() - kept.at < KEEP) return kept;
    const now = await env.FILES.get("company-history/now.json").then((found) => found?.json());
    if (!now) return null;
    if (kept?.file === now.file) return Object.assign(kept, { at: Date.now() });
    const head = await env.FILES.get(now.file, { range: { offset: 0, length: 4 + 12 * now.companies } }).then((found) => found?.arrayBuffer());
    if (!head) return null;
    return (kept = { at: Date.now(), file: now.file, places: new DataView(head), count: new DataView(head).getUint32(0, true) });
}

/** [where it begins, how long it is] or null. */
export function placeOf({ places, count }, number) {
    let low = 0, high = count - 1;
    while (low <= high) {
        const middle = (low + high) >> 1, at = 4 + 12 * middle, found = places.getUint32(at, true);
        if (found === number) return [places.getUint32(at + 4, true), places.getUint32(at + 8, true)];
        if (found < number) low = middle + 1; else high = middle - 1;
    }
    return null;
}

/** The answer to an address of the page, or null for any other. Whoever calls this has checked who asks. */
export async function historyFiles(env, url) {
    const what = url.pathname.match(/^\/admin\/history(?:\/(list|start|sold|notes|company))?$/);
    if (!what) return null;
    if (!what[1]) {
        const page = await env.ASSETS.fetch(new URL("/admin/history", url));
        return page.status === 200 ? new Response(page.body, { headers: { ...HEADERS, "content-type": "text/html; charset=utf-8" } }) : null;
    }
    if (!env.FILES) return say("The company files aren't set up yet.", 503);
    const json = (body) => new Response(body, { headers: { ...HEADERS, "content-type": "application/json" } });
    if (what[1] === "list" || what[1] === "start") {
        const found = await env.FILES.get(`company-history/${what[1]}.json`);
        return found ? json(found.body) : say("The company files aren't made yet.", 503);
    }
    if (what[1] === "sold") {
        const of = new Set((url.searchParams.get("of") ?? "").split(",").slice(0, 20)), found = await env.FILES.get("company-history/sold.json").then((one) => one?.json());
        return json(JSON.stringify(Object.fromEntries(Object.entries(found ?? {}).filter(([report]) => of.has(report.split("/")[0])))));
    }
    if (what[1] === "notes") {
        const number = Number(url.searchParams.get("id")), found = Number.isInteger(number) && number > 0 ? await env.FILES.get(`company-history/notes-${number % DRAWERS}.json`).then((one) => one?.json()) : null;
        return json(JSON.stringify(found?.companies[number] ?? null));
    }
    const now = await newest(env), place = now && placeOf(now, Number(url.searchParams.get("id")));
    if (!now) return say("The company files aren't made yet.", 503);
    if (!place) return say("There is no company with this number.", 404);
    const found = await env.FILES.get(now.file, { range: { offset: place[0], length: place[1] } });
    if (!found) { kept = null; return say("That didn't work. Try again.", 503); }
    return new Response(found.body, { headers: { ...HEADERS, "content-type": "application/json", "content-encoding": "gzip" }, encodeBody: "manual" });
}
