// The admins' tabs Overview, Visitors, Marketing and System (admin.js checks who asks), and the links in posts on social networks.
//
//   /go/instagram               every post on that network as a picture, for the one link that a profile there can have
//   /go/instagram/NAME          on to what the post is about. The page there tells visitors.js which post brought somebody
//   /go/picture/NAME            the picture of a post that is online
//
// The repository is public, so nothing about a post is in it. The owner's records and films are copied to the private storage every
// day, with a list of every file (backups.js). This reads that list: which days of each record are there, and marketing/library/posts.json,
// which says what each post is. What an admin decides about a post is in desk_store.js. admin/settings.json there says what the site costs and which jobs to watch.

import { newest } from "./newest.js";

const LISTS = "records/lists/", LIBRARY = "marketing/library/posts.json", SETTINGS = "admin/settings.json", ADDED = "marketing/added/";
const TYPES = { mp4: "video/mp4", mov: "video/quicktime", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp", gif: "image/gif", pdf: "application/pdf", txt: "text/plain; charset=utf-8" };
const MOST = 90 * 1024 * 1024; // bytes in one file. Cloudflare takes up to 100 MB in a request
const DAY = 864e5, HOUR = 36e5; // ms
export const COUNTS_SINCE = "2027-01-04"; // when opened pages and posts begin to count, as the Privacy page says. visitors.js has the same day

const quiet = (promise) => promise.catch((error) => { console.error(`Admin: ${error.message}`); return null; });
const storeOf = (env) => env.DESK.get(env.DESK.idFromName("all"));
const nowOf = (env) => (env.NOW ? Number(env.NOW) : Date.now());
const say = (what, status = 200) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const typeOf = (name) => TYPES[name.split(".").pop().toLowerCase()] ?? "application/octet-stream";
const inChicago = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago", year: "numeric", month: "2-digit", day: "2-digit" });
const dayOf = (time) => inChicago.format(time);
const plus = (day, days) => new Date(Date.parse(day) + days * DAY).toISOString().slice(0, 10);

// ---------------------------------------------------------------- the private storage

let newestList = {}; // a list never changes, and every picture of a post needs it

/** The newest list of copies: {at, problems, files: {name: its parts}}, or null. */
export async function copies(env) {
    if (!env.BACKUPS) return null;
    const found = await env.BACKUPS.list({ prefix: LISTS, startAfter: `${LISTS}${new Date(nowOf(env) - 40 * DAY).toISOString().slice(0, 10)}` }), last = found.objects.at(-1)?.key;
    if (!last) return null;
    if (newestList.last === last) return newestList.found;
    const list = await (await env.BACKUPS.get(last)).json(), [, day, hour, minute, second] = last.match(/(\d{4}-\d\d-\d\d)T(\d\d)(\d\d)(\d\d)Z\.json$/) ?? [];
    newestList = { last, found: { at: Date.parse(`${day}T${hour}:${minute}:${second}Z`), problems: list.problems ?? [], files: new Map(list.files.map((one) => [one.name, one.parts])) } };
    return newestList.found;
}

export async function text(env, parts) {
    const all = await Promise.all((parts ?? []).map(async (part) => (await env.BACKUPS.get(part))?.text() ?? ""));
    return all.join("");
}

/** {jobs: [{repo, file, name, how, hours}], costs: {day, without, items}}, or null. */
const settings = async (env, list) => JSON.parse(await text(env, list?.files.get(SETTINGS)) || "null");

// ---------------------------------------------------------------- the posts

const SLUG = /^[a-z0-9][a-z0-9-]{0,59}$/, NETWORK = /^[a-z0-9]{1,20}$/, LINK = /^\/(?![\/\\])[\w\/.-]*(#[\w-]*)?$/;

/** Every post with what was decided about it. from says where its files are: names in the list of copies, or keys of files that an admin added. */
async function posts(env, list) {
    const { posts: decided, numbers, networks } = await storeOf(env).all(), made = {};
    const library = list && await text(env, list.files.get(LIBRARY)).then((it) => (it ? JSON.parse(it) : []));
    for (const post of library || []) if (SLUG.test(post.slug)) made[post.slug] = post;
    for (const [slug, one] of Object.entries(decided)) if (one.added) made[slug] = { ready: true, ...one.added, slug };
    return { numbers, networks, posts: Object.values(made).map((post) => {
        const mine = decided[post.slug] ?? {}, version = String(post.version ?? 1), same = mine.version === version; // a yes counts for what was shown then
        const state = mine.posted ? "posted" : post.hold ? "hold" : same && mine.state ? mine.state : post.ready ? "waiting" : "draft";
        const pick = (name) => (mine[name] !== undefined ? mine[name] : post[name] ?? null);
        return { slug: post.slug, title: pick("title"), about: post.about ?? "", files: post.files ?? [], cover: post.cover ?? null, text: pick("text") ?? "", when: pick("when"), networks: pick("networks") ?? [], link: LINK.test(post.link ?? "") ? post.link : "/", checked: post.checked ?? "", hold: post.hold ?? "", version, state, posted: mine.posted ?? null, own: Boolean(mine.added) };
    }) };
}

const keysOf = (list, name) => (name.startsWith(ADDED) ? [name] : list?.files.get(name) ?? null);

/** A file of a post. Safari only plays a film if it can ask for a part of it. */
async function fileOf(request, env, list, name, headers) {
    const keys = keysOf(list, name);
    if (!keys) return null;
    const plain = { "content-type": typeOf(name), "x-content-type-options": "nosniff", "accept-ranges": "bytes", ...headers };
    if (keys.length > 1) { // larger than the pieces that copies are made of
        const { readable, writable } = new TransformStream();
        (async () => { for (const key of keys) await (await env.BACKUPS.get(key)).body.pipeTo(writable, { preventClose: true }); await writable.close(); })().catch((error) => writable.abort(error));
        return new Response(readable, { headers: { ...plain, "accept-ranges": "none" } });
    }
    const asked = request.headers.get("range")?.match(/^bytes=(\d*)-(\d*)$/);
    if (asked && (asked[1] || asked[2])) {
        const about = await env.BACKUPS.head(keys[0]);
        if (!about) return null;
        const from = asked[1] ? Number(asked[1]) : Math.max(about.size - Number(asked[2]), 0), to = asked[1] && asked[2] ? Math.min(Number(asked[2]), about.size - 1) : about.size - 1;
        if (from > to) return new Response(null, { status: 416, headers: { "content-range": `bytes */${about.size}` } });
        const part = await env.BACKUPS.get(keys[0], { range: { offset: from, length: to - from + 1 } });
        return new Response(part.body, { status: 206, headers: { ...plain, "content-range": `bytes ${from}-${to}/${about.size}`, "content-length": String(to - from + 1) } });
    }
    const file = await env.BACKUPS.get(keys[0]);
    return file && new Response(file.body, { headers: { ...plain, "content-length": String(file.size) } });
}

// ---------------------------------------------------------------- the records

// Which days each record has a folder for. due: every day, only days with trading, or only when there is something new
const RECORDS = [["estimate-record", "Estimates and Warnings", "daily"], ["option-record", "Unusual Options", "trading"], ["fact-record", "Company Facts", "daily"], ["results-record", "Company Results", "daily"], ["risk-record", "Risk Monitor", "new"], ["strategy-record", "Our Strategies", "new"]];
const CLOSED = ["2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"]; // days without trading in New York
const SHOWN = 18; // days
const isTrading = (day) => new Date(day).getUTCDay() % 6 !== 0 && !CLOSED.includes(day);

/** For each record its days: "saved", "missing", "none" (nothing was due) or "before" (it hadn't begun). Made from the list of copies, so a day counts only once its copy is safe. */
export function recordsOf(names, at) {
    const last = dayOf(at), days = Array.from({ length: SHOWN }, (_, n) => plus(last, n - SHOWN + 1));
    return { days, records: RECORDS.map(([folder, name, due]) => {
        const has = new Set(names.map((one) => one.match(new RegExp(`^${folder}/days/(\\d{4}-\\d\\d-\\d\\d)/manifest\\.json$`))?.[1]).filter(Boolean)), first = [...has].sort()[0];
        const state = (day) => {
            if (has.has(day)) return "saved";
            if (!first || day < first) return "before";
            return day === last || due === "new" || (due === "trading" && !isTrading(day)) ? "none" : "missing"; // today can still come
        };
        return { name, due, first: first ?? null, last: [...has].sort().at(-1) ?? null, days: days.map(state) };
    }) };
}

async function records(env, list) {
    if (!list) return null;
    const names = [...list.files.keys()], stamped = names.map((one) => one.match(/^estimate-record\/days\/([\d-]{10})\/manifest\.json\.ots$/)?.[1]).filter(Boolean).sort();
    const [tests, code] = await Promise.all(["records/tests/", "code/"].map((prefix) => env.BACKUPS.list({ prefix })));
    return {
        ...recordsOf(names, list.at), copied: list.at, files: names.length, problems: list.problems.length, stamped: [stamped[0] ?? null, stamped.at(-1) ?? null],
        tested: tests.objects.at(-1)?.key.match(/([\d-]{10})\.json$/)?.[1] ?? null, code: Math.max(0, ...code.objects.map((one) => one.uploaded.getTime())) || null,
    };
}

// ---------------------------------------------------------------- the jobs

const LOOK_EVERY = 2 * 60_000; // ms. GitHub allows 5,000 questions an hour, and the clock needs some too
const DONE = ["success", "failure", "timed_out", "startup_failure"]; // one that was stopped or left out says nothing about the job
let looked = { at: 0, found: null };

/** How one job went: {name, how, state, running, at, link, runs: [whether each of the last ones worked, the oldest first]}. state is "fine", "failed", "late" (it should have run since) or "unknown". */
export function jobOf({ name, how, hours }, runs, now) {
    const done = (runs ?? []).filter((run) => DONE.includes(run.conclusion)), [last] = done, at = last ? Date.parse(last.updated_at) : null;
    return { name, how, at, running: (runs ?? []).some((run) => run.status !== "completed"), link: last?.html_url ?? null, runs: done.slice(0, 6).map((run) => run.conclusion === "success").reverse(),
        state: !last ? "unknown" : last.conclusion !== "success" ? "failed" : hours && now - at > hours * HOUR ? "late" : "fine" };
}

async function jobs(env) {
    const asked = (await settings(env, await copies(env)))?.jobs, now = nowOf(env);
    if (!env.CLOCK_KEY || !asked) return null;
    if (Math.abs(now - looked.at) < LOOK_EVERY) return looked.found;
    const found = await Promise.all(asked.filter((one) => /^[\w.-]+\/[\w.-]+$/.test(one.repo) && /^[\w-]+\.yml$/.test(one.file)).map(async (one) => {
        const answer = await fetch(`https://api.github.com/repos/${one.repo}/actions/workflows/${one.file}/runs?branch=main&per_page=12`, { headers: { authorization: `Bearer ${env.CLOCK_KEY}`, accept: "application/vnd.github+json", "user-agent": "bullarrow-clock" }, signal: AbortSignal.timeout(15000) }).catch(() => null);
        return jobOf(one, answer?.ok ? (await answer.json()).workflow_runs : null, now);
    }));
    if (found.every((one) => one.state !== "unknown")) looked = { at: now, found };
    return found;
}

// ---------------------------------------------------------------- the visitors

const MOST_READ = 8;

/** The headline of a story from its page, as visitors.js counts it: "read.us.2026-12-30-fed-minutes". null if the page is gone. */
async function headlineOf(env, context, what) {
    const [, code, name] = what.match(/^read\.(us|in)\.([\w-]+)$/) ?? [], path = `stories/story-${name}`;
    if (!name) return null;
    const answer = await env.ASSETS.fetch(`https://site/${code === "us" ? "" : "in/"}${path}`), bundle = answer.status === 200 ? null : await newest(env, context, code), place = bundle?.files[`${path}.html`];
    const page = answer.status === 200 ? answer : place && new Response(new Blob([new Uint8Array(bundle.data, bundle.start + place[0], place[1])]).stream().pipeThrough(new DecompressionStream("gzip")));
    const title = page && (await page.text()).match(/<title>([^<]*)<\/title>/)?.[1].replace(/ \| BullArrow$/, "");
    return title?.replace(/&(amp|lt|gt|quot|#x27|#39);/g, (_, one) => ({ amp: "&", lt: "<", gt: ">", quot: '"' })[one] ?? "'") || null;
}

/** Every day's totals, and for the last so many days the pages and stories that were opened most. Today isn't in those. */
async function visits(env, context, url) {
    const now = nowOf(env), day = dayOf(now), back = Math.min(Math.max(Math.trunc(Number(url.searchParams.get("days")) || 7), 1), 3650), from = plus(day, -back).replaceAll("-", ""), to = day.replaceAll("-", "");
    const store = env.VISITORS.get(env.VISITORS.idFromName("all")), [days, opened, read] = await Promise.all([store.all(), store.most("at.%", from, to, MOST_READ), store.most("read.%", from, to, MOST_READ)]);
    return { now, days, opened, read: await Promise.all(read.map(async ([what, number]) => [what, number, await quiet(headlineOf(env, context, what))])), since: COUNTS_SINCE };
}

// ---------------------------------------------------------------- the overview

/** When the site should have been published last: weekdays at 22:45 UTC, with four hours to finish. */
export function shouldBe(now) {
    const at = new Date(now - 4 * HOUR);
    if (at.getUTCHours() * 60 + at.getUTCMinutes() < 22 * 60 + 45) at.setUTCDate(at.getUTCDate() - 1);
    while (at.getUTCDay() % 6 === 0) at.setUTCDate(at.getUTCDate() - 1);
    return at.setUTCHours(22, 45, 0, 0);
}

async function sizeOf(store) {
    let all = 0, cursor;
    for (let n = 0; store && n < 20; n += 1) {
        const found = await store.list({ cursor });
        all += found.objects.reduce((total, one) => total + one.size, 0);
        if (!found.truncated) return all;
        ({ cursor } = found);
    }
    return store ? all : null;
}

async function overview(env, context) {
    const now = nowOf(env), visitors = env.VISITORS.get(env.VISITORS.idFromName("all"));
    const about = env.BUILD ? JSON.parse(env.BUILD) : null; // cloudflare.yml writes it: {at, made, missing: [tickers]}
    const [list, days, us, india, storage, live, emails] = await Promise.all([
        quiet(copies(env)), quiet(visitors.all()), quiet(newest(env, context, "us")), quiet(newest(env, context, "in")),
        quiet(Promise.all([env.FILES, env.BACKUPS].filter(Boolean).map(sizeOf)).then((sizes) => sizes.reduce((one, other) => one + other, 0))),
        quiet(env.ASSETS.fetch("https://site/live.json").then((answer) => answer.json())), quiet(env.ALERTS.get(env.ALERTS.idFromName("all")).sent()),
    ]);
    const kept = list && recordsOf([...list.files.keys()], list.at);
    return {
        now, days, build: { at: about?.at ?? (live ? live.built * 1000 : null), missing: about?.missing ?? null, made: about?.made ?? null, late: live ? (about?.at ?? live.built * 1000) < shouldBe(now) : null },
        prices: { us: us?.taken ?? null, in: india?.taken ?? null }, storage, emails, costs: (await quiet(settings(env, list)))?.costs ?? null,
        records: kept && { at: list.at, late: now - list.at > 30 * HOUR, missing: kept.records.filter((one) => one.days.slice(-4).includes("missing")).map((one) => one.name), problems: list.problems.length, files: list.files.size, first: [kept.days[0], kept.records.map((one) => one.first).filter(Boolean).sort()[0] ?? ""].sort().at(-1) },
    };
}

// ---------------------------------------------------------------- what an admin asks for

const CAN = {
    approve: (post) => ({ state: "approved", version: post.version }),
    no: (post) => ({ state: "no", version: post.version }),
    wait: (post) => ({ state: "waiting", version: post.version, posted: null }),
    posted: (post, sent, today) => ({ posted: today }),
};
const isWhen = (it) => it === null || /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(it);
const isText = (it, most) => typeof it === "string" && it.length <= most;
const whole = (it) => it === null || (Number.isSafeInteger(it) && it >= 0);

/** What somebody typed about a post, or null if it can't be right. */
function changed(sent, networks) {
    const out = {}, known = networks.map((one) => one.id);
    if (sent.title !== undefined) { if (!isText(sent.title, 120) || !sent.title.trim()) return null; out.title = sent.title.trim(); }
    if (sent.text !== undefined) { if (!isText(sent.text, 5000)) return null; out.text = sent.text; }
    if (sent.when !== undefined) { if (!isWhen(sent.when)) return null; out.when = sent.when; }
    if (sent.networks !== undefined) { if (!Array.isArray(sent.networks) || sent.networks.some((one) => !known.includes(one))) return null; out.networks = sent.networks; }
    return out;
}

async function change(env, what, sent) {
    const store = storeOf(env), wrong = say({ error: "That can't be saved. Check what you typed." }, 400);
    if (what === "network") {
        const name = String(sent?.name ?? "").trim(), id = name.toLowerCase().replace(/[^a-z0-9]/g, "");
        if (!NETWORK.test(id) || name.length > 30 || id === "picture") return wrong;
        return await store.add(id, name) ? say({ done: true }) : say({ error: "This network is there already." }, 409);
    }
    const { posts: all, networks } = await posts(env, await copies(env));
    if (what === "add") {
        const about = changed({ title: sent?.title ?? "", text: sent?.text ?? "", when: sent?.when ?? null, networks: sent?.networks ?? [] }, networks), files = sent?.files;
        const isMine = async (key) => typeof key === "string" && key.startsWith(ADDED) && Boolean(await env.BACKUPS.head(key));
        if (!about || !Array.isArray(files) || !files.length || files.length > 10 || !(await Promise.all([...files, ...(sent.cover ? [sent.cover] : [])].map(isMine))).every(Boolean)) return wrong;
        const base = about.title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50) || "post";
        let slug = base;
        for (let n = 2; all.some((post) => post.slug === slug); n += 1) slug = `${base}-${n}`;
        const films = files.some((key) => typeOf(key).startsWith("video/"));
        await store.decide(slug, { added: { ...about, files, cover: sent.cover ?? files.find((key) => typeOf(key).startsWith("image/")) ?? null, about: films ? "Film" : files.length > 1 ? `${files.length} files` : typeOf(files[0]).startsWith("image/") ? "Picture" : "File" } });
        return say({ done: true, slug });
    }
    const post = all.find((one) => one.slug === sent?.slug);
    if (!post) return say({ error: "This post isn't there any more." }, 404);
    if (what === "numbers") {
        const { views, likes, comments, shares } = sent;
        if (!networks.some((one) => one.id === sent.network) || ![views, likes, comments, shares].every(whole)) return wrong;
        await store.count(post.slug, sent.network, { views, likes, comments, shares, at: nowOf(env) });
        return say({ done: true });
    }
    if (sent.do === "change") {
        const about = changed(sent, networks);
        if (!about) return wrong;
        await store.decide(post.slug, about);
    } else if (sent.do === "remove" && post.own) {
        await Promise.all([...post.files, post.cover].filter(Boolean).map((key) => env.BACKUPS.delete(key)));
        await store.remove(post.slug);
    } else if (Object.hasOwn(CAN, sent.do ?? "")) {
        if (post.hold && sent.do !== "wait") return say({ error: "This post is on hold." }, 409);
        await store.decide(post.slug, CAN[sent.do](post, sent, dayOf(nowOf(env))));
    } else return wrong;
    return say({ done: true });
}

async function upload(request, env, url) {
    const size = Number(request.headers.get("content-length") ?? NaN), name = (url.searchParams.get("name") ?? "").replace(/[^\w.-]+/g, "-").slice(-80);
    if (!Object.hasOwn(TYPES, name.split(".").pop().toLowerCase())) return say({ error: "This kind of file can't be added. Use a film (MP4), a picture, a PDF or a text file." }, 400);
    if (!(size > 0 && size <= MOST)) return say({ error: "A file can have up to 90 MB." }, 400);
    const key = `${ADDED}${crypto.randomUUID()}/${name}`;
    await env.BACKUPS.put(key, request.body);
    return say({ key });
}

/** The answer to an address behind /admin/ that has to do with these tabs, or null. admin.js has checked who asks and that a change comes from its own page. */
export async function desk(request, env, context, url, what) {
    if (!env.DESK) return null;
    if (request.method === "GET") {
        if (what === "overview") return say(await overview(env, context));
        if (what === "jobs") return say({ jobs: await jobs(env) });
        if (what === "visits") return say(await visits(env, context, url));
        if (what === "records") return say({ records: await records(env, await copies(env)) });
        if (what === "posts") {
            const [found, came] = await Promise.all([copies(env).then((list) => posts(env, list)), env.VISITORS.get(env.VISITORS.idFromName("all")).posts()]);
            return say({ ...found, posts: found.posts.map(({ files, cover, ...post }) => ({ ...post, files: files.map((name) => ({ name: name.split("/").pop(), type: typeOf(name) })), cover: Boolean(cover) })), came, now: nowOf(env) });
        }
        if (what === "file") {
            const list = await copies(env), post = (await posts(env, list)).posts.find((one) => one.slug === url.searchParams.get("slug")), n = url.searchParams.get("n");
            const name = post && (n === "cover" ? post.cover : post.files[Number(n)]);
            return name ? fileOf(request, env, list, name, { "cache-control": "private, max-age=600", "x-robots-tag": "noindex", "content-security-policy": "default-src 'none'; sandbox", ...(url.searchParams.has("save") && { "content-disposition": `attachment; filename="${name.split("/").pop().replace(/[^\w.-]/g, "-")}"` }) }) : null;
        }
        return null;
    }
    if (!env.BACKUPS) return ["post", "numbers", "network", "add", "file"].includes(what) ? say({ error: "The private storage isn't set up." }, 503) : null;
    if (what === "file" && request.method === "PUT") return upload(request, env, url);
    return request.method === "POST" && ["post", "numbers", "network", "add"].includes(what) ? change(env, what, await request.json().catch(() => null)) : null;
}

/** What was decided, for the agent that makes the posts. backups.js has checked its key. */
export const decisions = (env) => storeOf(env).all();

// ---------------------------------------------------------------- the links in posts

/** Whether a post has this name, so that nobody can make visitors.js count something else. */
export async function isPost(env, network, slug) {
    if (!env.DESK) return false;
    const { posts: all, networks } = await posts(env, await copies(env));
    return networks.some((one) => one.id === network) && all.some((post) => post.slug === slug);
}

const safe = (words) => String(words).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
const pageOf = (network, shown) => `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>BullArrow on ${safe(network.name)}</title><style>
*{box-sizing:border-box}body{margin:0;background:#fff;color:#111;font:400 16px/1.45 Inter,system-ui,sans-serif}main{max-width:720px;margin:0 auto;padding:24px 16px 56px}h1{font-size:26px;line-height:1.2;letter-spacing:-.02em;margin:0 0 4px}p{margin:0 0 20px;color:#555}
ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:20px 12px}a{color:#111;text-decoration:none;font-weight:600;display:block}img{display:block;width:100%;aspect-ratio:4/5;object-fit:cover;border:1px solid #dedede;border-radius:8px;margin-bottom:8px}a:hover span,.all{text-decoration:underline;text-underline-offset:3px}.all{margin-top:28px;padding:10px 0}
</style></head><body><main><h1>BullArrow</h1><p>Press a post to see where its figures come from.</p><ul>${shown.map((post) => `<li><a href="/go/${network.id}/${post.slug}">${post.cover ? `<img src="/go/picture/${post.slug}" alt="" loading="lazy">` : ""}<span>${safe(post.title)}</span></a></li>`).join("")}</ul><a class="all" href="/">Open BullArrow</a></main></body></html>`;

/** The answer to a link in a post, or null for any other address. */
export async function links(request, env, url) {
    const [, network, slug] = url.pathname.match(/^\/go\/([a-z0-9]{1,20})(?:\/([a-z0-9-]{1,60}))?\/?$/) ?? [];
    if (!network || !env.DESK || !["GET", "HEAD"].includes(request.method)) return null;
    const home = (to = "/") => new Response(null, { status: 302, headers: { location: to, "cache-control": "no-store", "x-robots-tag": "noindex" } });
    try {
        const list = await copies(env), { posts: all, networks } = await posts(env, list), post = all.find((one) => one.slug === slug);
        if (network === "picture") return post?.state === "posted" && post.cover ? await fileOf(request, env, list, post.cover, { "cache-control": "public, max-age=3600" }) : null;
        const here = networks.find((one) => one.id === network);
        if (!here) return null;
        if (slug) { const [path, part] = (post?.link ?? "/").split("#"); return home(post ? `${path}?from=${network}.${slug}${part ? `#${part}` : ""}` : "/"); }
        const shown = all.filter((one) => one.state === "posted" && one.networks.includes(network)).sort((one, other) => (one.posted < other.posted ? 1 : -1));
        return shown.length ? new Response(pageOf(here, shown), { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", "content-security-policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'" } }) : home();
    } catch (error) {
        console.error(`Links: ${error.message}`);
        return home(); // a visitor still gets to the site
    }
}
