// One table of a company's figures at a time, as an Excel file, for somebody who is signed in. Each account has a few a month, so that
// the whole collection can't be carried off. table_files.py makes the packs that they come from.
//
//   POST /tables/NKE?table=income-statement-year      from this site's own button only
//
//   GET /account/downloads                            which ones this person had this month, for the Account page
//
// The same table again in the same month is free, as a download can fail. lists_store.js keeps the count beside the person's lists.

import { member } from "./sign_in.js";

export const A_MONTH = 5;
const OWN = ["share-dilution-risk", "share-dilution-risk-compare"]; // files that the page itself makes, see visitor_tools/dilution.js. Here they are only counted

const no = (error, status) => new Response(JSON.stringify({ error, most: A_MONTH }), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

async function downloads(request, env) {
    const user = await member(request, env), month = new Date().toISOString().slice(0, 7);
    if (!user) return no("signed out", 401);
    try {
        const kept = await user.store.taken(user.since);
        return kept ? new Response(JSON.stringify({ most: A_MONTH, month, had: kept.month === month ? kept.had : [] }), { headers: { "content-type": "application/json", "cache-control": "no-store" } }) : no("signed out", 401);
    } catch (error) {
        console.error(`Tables: ${error.message}`);
        return no("try again", 503);
    }
}

export async function tables(request, env, url) {
    if (url.pathname === "/account/downloads") return request.method === "GET" ? downloads(request, env) : no("not allowed", 405);
    const [, folder, name] = url.pathname.match(/^((?:\/in)?)\/tables\/([\w.-]{1,40})$/) ?? [];
    if (name === undefined) return null;
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return no("not allowed", 403); // nor is a pack ever given out whole
    const user = await member(request, env);
    if (!user) return no("signed out", 401);
    const own = OWN.find((one) => one === url.searchParams.get("table") && !folder);
    if (own) {
        try {
            const left = await user.store.take(user.since, new Date().toISOString().slice(0, 7), `/${name}/${own}`, A_MONTH);
            return left === null ? no("signed out", 401) : left < 0 ? no("no more this month", 429) : new Response(JSON.stringify({ left, most: A_MONTH }), { headers: { "content-type": "application/json", "cache-control": "no-store" } });
        } catch (error) {
            console.error(`Tables: ${error.message}`);
            return no("try again", 503);
        }
    }
    const found = await env.ASSETS.fetch(new URL(`${folder}/tables/${name}.bin`, url));
    if (found.status !== 200) return no("no such company", 404);
    const pack = await found.arrayBuffer(), length = new DataView(pack).getUint32(0, true), about = JSON.parse(new TextDecoder().decode(new Uint8Array(pack, 4, length)));
    const key = url.searchParams.get("table") ?? "", table = Object.hasOwn(about, key) ? about[key] : null;
    if (!table) return no("no such table", 404);
    let left;
    try {
        left = await user.store.take(user.since, new Date().toISOString().slice(0, 7), `${folder}/${name}/${key}`, A_MONTH);
    } catch (error) {
        console.error(`Tables: ${error.message}`);
        return no("try again", 503);
    }
    if (left === null) return no("signed out", 401);
    if (left < 0) return no("no more this month", 429);
    return new Response(pack.slice(4 + length + table.at, 4 + length + table.at + table.size), { headers: {
        "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="${table.name}"`, "cache-control": "no-store", "x-left": String(left), "x-most": String(A_MONTH),
    } });
}
