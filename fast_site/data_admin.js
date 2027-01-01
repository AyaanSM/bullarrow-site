// What Company Financial History (history.js, data_page.js) asks the data service. admin.js has checked who asks.
//
//   /admin/data                         the earlier address of the view Connect a Program, leads there
//   /admin/data/questions               every question with what it takes, and whether programs can ask yet
//   /admin/data/ask/figures?...         one answer, the same as a program gets (data_door.js)

import { askedBy } from "./data_door.js";
import { TOOLS, answer } from "./data_service.js";

const HEADERS = { "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000", "x-content-type-options": "nosniff" };
const say = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...HEADERS, "content-type": "application/json" } });

export async function dataPage(env, url) {
    const [, name] = url.pathname.match(/^\/admin\/data\/ask\/(\w+)$/) ?? [];
    if (url.pathname === "/admin/data") return new Response(null, { status: 302, headers: { ...HEADERS, location: `/admin/history?view=connect${url.search.replace("?", "&")}` } });
    if (url.pathname === "/admin/data/questions") return say({ open: (env.DATA_KEY ?? "").length >= 24, questions: Object.entries(TOOLS).map(([key, { description, inputSchema }]) => ({ name: key, description, takes: inputSchema })) });
    if (!name) return null;
    if (!env.FILES) return say({ error: "The files aren't set up yet." }, 503);
    const { status, body } = await answer(env, name, askedBy(name, url.searchParams));
    return say(body, status);
}
