// Counts the people who use the site, and shows the numbers to its owner.
//
//   /visit       site.js tells it, after the visitor's first tap, key or scroll on a page, and when they did something such as a search
//   /visitors    the numbers. Whoever opens it once with ?key= gets a cookie that opens it from then on, and that browser is never counted
//
// Nobody gets a name or a number. The visitor's own browser holds what is needed to tell a first visit from a later one, in a cookie
// that only goes to /visit, and only each day's totals are kept here (visitors_store.js). privacy_view.py says all this to visitors, so
// a change here may need one there.

const START = "20261229"; // the day in the privacy text. Nobody is counted before it
const MORE = "20270104"; // the same for which pages are opened and which posts bring people. COUNTS_SINCE in desk.js is this day
const KEY = "238be58f8572946d98d76f330e00126d29ea951db9bb12e7a5c6419589c8b279"; // SHA-256 of the owner's key, which is long and random, so nothing is lost by showing this
const VISITS = "bullarrow_visits", OWNER = "__Host-bullarrow-owner";
const AGE = 400 * 24 * 3600; // s, the longest that browsers allow
const SAME_VISIT = 4 * 60; // minutes. Whoever goes on past midnight hasn't come back
const WEEK = 7; // days in which somebody has to come back to count as returned
const PROGRAMS = /bot\b|crawl|spider|headless|lighthouse|preview|python|curl/i;
const ASK_FIRST = ["GB", "CH", "NO", "IS", "LI"]; // with the European Union: a site has to ask there before it counts with a cookie

// What a browser can say it did, with its letter in the cookie. "page" is for each page that somebody used
const DID = { search: "s", watch: "w", portfolio: "p", screen: "f" };
const STORY = /^read\.(?:us|in)\.[A-Za-z0-9-]{1,80}$/, MOST_AT_ONCE = 20; // a story that was opened. The cookie doesn't say which
const PLACE = /^at\.\/(?:in(?:\/|$))?(?:stock\/[A-Za-z0-9.&-]{1,20}|[a-z0-9-]{0,40}(?:\/[a-z0-9-]{1,60})?)$/; // a page that was used, by its address. The cookie doesn't say which
const POST = /^from\.([a-z0-9]{1,20}\.[a-z0-9-]{1,60})$/; // the post on a social network that brought them
const POST_DAYS = 7; // in which an account counts for the post, and the cookie has its name
const LOOKED = "l", REAL = "d", ACCOUNT = "a", RETURNED = "r";
const PAGES = 3; // pages in a day that count as looking around

const inChicago = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Chicago", year: "numeric", month: "2-digit", day: "2-digit" }); // the owner's own days
const dayOf = (now) => inChicago.format(now).replace(/\D/g, "");
const dateOf = (day) => Date.UTC(day.slice(0, 4), day.slice(4, 6) - 1, day.slice(6));
const daysBetween = (one, other) => Math.round((dateOf(other) - dateOf(one)) / 864e5);
const cookieOf = (request, name) => (request.headers.get("cookie") ?? "").split(/;\s*/).find((part) => part.startsWith(`${name}=`))?.slice(name.length + 1);

/** What one message from a browser changes: {cookie, counts, joined}. joined is [the post that brought them, when in ms] once somebody who came that way is signed in. text is the cookie so far, and counts has a [day, what] for each number that goes up. */
export function next(text, did, signedIn, now) {
    const today = dayOf(now), minute = Math.floor(now / 60_000), counts = [];
    let [, first, day, last, pages, flags, post, came] = text?.match(/^(\d{8})\.(\d{8})\.(\d{1,10})\.(\d)\.([a-z]{0,12})(?:\.([a-z0-9]{1,20}\.[a-z0-9-]{1,60})\.(\d{1,10}))?$/) ?? [], joined = null;
    const add = (what, on = day) => counts.push([on, what]);
    const once = (letter, what) => { if (!flags.includes(letter)) { flags += letter; add(what); } };
    if (!first || first > day || day > today || first < START) {
        [first, day, pages, flags] = [today, today, 0, ""];
        add("new");
    } else if (today > day && minute - last >= SAME_VISIT) {
        [day, pages, flags] = [today, 0, flags.includes(RETURNED) ? RETURNED : ""];
        add("back");
        if (!flags && daysBetween(first, today) <= WEEK) { flags = RETURNED; add("returned", first); }
    }
    if (did.includes("page")) pages = Math.min(Number(pages) + 1, PAGES);
    if (Number(pages) === PAGES) once(LOOKED, "looked");
    for (const [what, letter] of Object.entries(DID)) if (did.includes(what)) { once(letter, what); once(REAL, "real"); }
    if (signedIn) once(ACCOUNT, "account");
    for (const what of new Set(did)) if (STORY.test(what) || (today >= MORE && PLACE.test(what))) add(what, today);
    const newest = today >= MORE && did.map((what) => what.match(POST)?.[1]).find(Boolean);
    if (newest) { add(`from.${newest}`, today); if (!signedIn) [post, came] = [newest, minute]; }
    if (post && minute - came > POST_DAYS * 1440) post = null;
    if (post && signedIn) [joined, post] = [[post, came * 60_000], null];
    return { cookie: [first, day, minute, pages, flags, ...(post ? [post, came] : [])].join("."), counts, joined };
}

const hashOf = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
const isKey = async (env, text) => Boolean(text) && await hashOf(text) === (env.VISITORS_KEY ?? KEY);
/** Whether this is a browser of the site's owner, see /visitors. */
export const isOwner = (request, env) => isKey(env, cookieOf(request, OWNER));
const ownerCookie = (key) => `${OWNER}=${key}; Path=/; Max-Age=${AGE}; Secure; HttpOnly; SameSite=Lax`;
const nothing = (status = 204, headers = {}) => new Response(null, { status, headers: { "cache-control": "no-store", ...headers } });

async function count(request, env, url, { isPost, beganSince } = {}) {
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) return nothing(403);
    let did = await request.json().catch(() => null), { country, isEUCountry } = request.cf ?? {};
    if (!Array.isArray(did) || !did.length || did.length > MOST_AT_ONCE || did.some((what) => typeof what !== "string" || (what !== "page" && !Object.hasOwn(DID, what) && !STORY.test(what) && !what.startsWith("at.") && !POST.test(what)))) return nothing(400);
    const now = env.NOW ? Number(env.NOW) : Date.now(); // a test's own time
    if (dayOf(now) < START || isEUCountry === "1" || ASK_FIRST.includes(country) || PROGRAMS.test(request.headers.get("user-agent") ?? "bot")) return nothing();
    if (await isKey(env, cookieOf(request, OWNER))) return nothing();
    const post = did.map((what) => what.match(POST)?.[1]).find(Boolean);
    if (post && !(await isPost?.(env, ...post.split(".")).catch(() => false))) did = did.filter((what) => !POST.test(what));
    const { cookie, counts, joined } = next(cookieOf(request, VISITS), did, cookieOf(request, "offherd_signed_in") === "1", now);
    try {
        if (joined && await beganSince?.(request, env, joined[1]).catch(() => false)) counts.push([dayOf(now), `joined.${joined[0]}`]);
        if (counts.length) await storeOf(env).add(counts);
    } catch (error) {
        console.error(`Visitors: ${error.message}`);
        return nothing(503); // the browser says it again with the next page
    }
    return nothing(204, { "set-cookie": `${VISITS}=${cookie}; Path=/visit; Max-Age=${AGE}; Secure; SameSite=Lax` }); // account.js can remove it
}

const storeOf = (env) => env.VISITORS.get(env.VISITORS.idFromName("all"));

// ---------------------------------------------------------------- the owner's page

const COLUMNS = [["new", "First Visit"], ["back", "Came Back"], ["real", "Did Something Real"], ["search", "Searched"], ["watch", "Added to Watchlist"], ["portfolio", "Added to Portfolio"], ["screen", "Used Screener"], ["looked", `${PAGES} Pages or More`], ["account", "Signed In"]];
const SHOWN = 28; // days
const nameOf = (day) => new Intl.DateTimeFormat("en-US", { timeZone: "UTC", weekday: "short", month: "short", day: "numeric" }).format(dateOf(day));
const people = (number) => `${number.toLocaleString("en-US")} ${number === 1 ? "person" : "people"}`;

/** The stories that were opened most, or an empty text. */
function storiesOf(days) {
    const read = new Map();
    for (const [, counts] of days) for (const [what, number] of Object.entries(counts)) if (STORY.test(what)) read.set(what, (read.get(what) ?? 0) + number);
    const most = [...read].sort(([, one], [, other]) => other - one).slice(0, 20);
    return most.length ? `<section><h2>Stories Opened Most</h2><table><tbody>${most.map(([what, number]) => `<tr><th scope="row" style="white-space:normal">${what.slice(8).replaceAll("-", " ")}${what.startsWith("read.in") ? " (India)" : ""}</th><td>${number.toLocaleString("en-US")}</td></tr>`).join("")}</tbody></table><p class="note" style="margin-top:12px">How many times each one was opened in the last four weeks.</p></section>` : "";
}

/** The numbers of the last four weeks in words and a table. */
export function pageOf(days, now) {
    const today = dayOf(now), shown = Object.entries(days).filter(([day]) => daysBetween(day, today) < SHOWN).sort(([one], [other]) => other - one); // the newest first
    const sum = (what, rows = shown) => rows.reduce((total, [, counts]) => total + (counts[what] ?? 0), 0);
    const cell = (number) => `<td>${number ? number.toLocaleString("en-US") : '<span class="none">0</span>'}</td>`;
    const early = shown.filter(([day]) => daysBetween(day, today) >= WEEK), late = shown.length - early.length;
    const came = !sum("new") ? `<p class="main">Nobody yet</p><p>${today < START ? `Counting starts on ${nameOf(START)}.` : "The first person who uses the site shows up here at once."}</p>`
        : `<p class="main">${sum("returned")} of ${people(sum("new"))}</p><p>who first came in the last four weeks used the site again on another day within a week.${late ? " Some of them came less than a week ago, so this can still go up." : ""}</p>`;
    const rows = shown.map(([day, counts]) => `<tr><th scope="row">${day === today ? "Today" : nameOf(day)}</th>${COLUMNS.map(([what]) => cell(counts[what] ?? 0)).join("")}</tr>`).join("");
    return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Visitors | BullArrow</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6fa;color:#101828;font:400 15px/1.55 Inter,system-ui,sans-serif}main{max-width:1100px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:28px;line-height:1.15;letter-spacing:-.02em;margin:0 0 6px}h2{font-size:18px;font-weight:600;margin:0 0 10px}p{margin:0;max-width:46em}.lead,.note,li{color:#526079}section{background:#fff;border:1px solid #e3e8f0;border-radius:14px;padding:20px;margin-top:16px}
.main{font-size:28px;font-weight:700;letter-spacing:-.02em}.wide{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{padding:9px 10px;text-align:right;border-top:1px solid #e3e8f0}
thead th{border:0;vertical-align:bottom;font-size:13px;font-weight:500;color:#526079;min-width:76px}th:first-child{text-align:left;white-space:nowrap;font-weight:500;position:sticky;left:0;background:#fff}td:nth-child(4){font-weight:600}@media(max-width:640px){th,td{padding:9px 6px}thead th{min-width:54px}}.none{color:#98a2b3}ul{margin:0;padding-left:18px}li{margin:4px 0;max-width:46em}a{color:#1d4ed8}
</style></head><body><main><h1>Visitors</h1><p class="lead">People who tapped, typed or scrolled on bullarrow.com. This browser is marked as yours and isn't counted.</p>
<section><h2>Do They Come Back?</h2>${came}</section>
${rows ? `<section><h2>Day by Day</h2><div class="wide"><table><thead><tr><th scope="col">Day</th>${COLUMNS.map(([, name]) => `<th scope="col">${name}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div><p class="note" style="margin-top:12px">Everyone is counted once a day in each column. Something real is a search that led to a page, something added to a watchlist or portfolio, or a choice made in the Screener. Days are in US Central time.</p></section>` : ""}
${storiesOf(shown)}
<section><h2>What These Numbers Can't Tell</h2><ul><li>One person with a phone and a computer counts as two, and so does one who uses two browsers.</li><li>Someone in a private window, or who cleared their cookies, looks new every time.</li><li>Visitors from the European Union, the United Kingdom, Switzerland, Norway, Iceland and Liechtenstein are left out, as their rules ask for permission first.</li><li>Open your private link once on each phone, computer and browser that you use, or you are counted there.</li></ul></section></main></body></html>`;
}

async function show(request, env, url) {
    const given = url.searchParams.get("key");
    if (given !== null) return await isKey(env, given) ? nothing(302, { location: "/visitors", "set-cookie": ownerCookie(given), "referrer-policy": "no-referrer" }) : null;
    const key = cookieOf(request, OWNER);
    if (!await isKey(env, key)) return null;
    const days = await storeOf(env).all(), headers = { "cache-control": "no-store", "x-robots-tag": "noindex" };
    if (url.searchParams.get("as") === "json") return Response.json(days, { headers });
    return new Response(pageOf(days, env.NOW ? Number(env.NOW) : Date.now()), { headers: { ...headers, "content-type": "text/html; charset=utf-8", "set-cookie": ownerCookie(key) } });
}

/** The answer to /visit, or to /visitors for the owner. null for everything else, so /visitors looks like any page that isn't there. */
export async function visitors(request, env, url, about) {
    if (url.pathname === "/visit") return count(request, env, url, about);
    return url.pathname === "/visitors" && request.method === "GET" ? show(request, env, url) : null;
}
