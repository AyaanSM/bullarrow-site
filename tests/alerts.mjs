// People who turn on emails, against the site's own Worker with a stand-in for Auth0 and for the sending. test_alerts.py runs it.
//     node alerts.mjs ADDRESS CASE

const [address, name] = process.argv.slice(2);
const OWNER = "__Host-bullarrow-owner=test-key";
const test = (what, body = {}) => fetch(`${address}/test/alerts/${what}`, { method: "POST", body: JSON.stringify(body) }).then((answer) => answer.json());
const line = (id, kind, title = "Something", more = "") => [id, kind, "Dec 1, 2026", title, more, `https://www.sec.gov/${id}`];
const set = (what) => test("set", what);

async function person(who, { way = "google-oauth2", owner = false, to = owner ? "owner" : "members" } = {}) {
    const jar = owner ? [OWNER] : [], go = (path, options = {}) => fetch(address + path, { redirect: "manual", ...options, headers: { cookie: jar.join("; "), origin: address, "test-open-to": to, ...options.headers } });
    const keep = (answer) => answer.headers.getSetCookie().forEach((one) => { const pair = one.split(";")[0], at = jar.findIndex((kept) => kept.startsWith(`${pair.split("=")[0]}=`)); at < 0 ? jar.push(pair) : jar.splice(at, 1, pair); });
    const signIn = async () => {
        const started = await go("/sign-in/google"), asked = new URL(started.headers.get("location")).searchParams;
        keep(started);
        const code = Buffer.from(JSON.stringify({ sub: `${way}|${name}-${who}`, name: who, email: `${name}-${who}@example.com`, nonce: asked.get("nonce") })).toString("base64");
        keep(await go(`/callback?code=${encodeURIComponent(code)}&state=${asked.get("state")}`));
    };
    if (who) await signIn();
    const post = (path, body) => go(path, { method: "POST", body: JSON.stringify(body) }).then((answer) => answer.json());
    return {
        go, signIn, choose: (body) => post("/account/emails", body), look: () => go("/account/emails").then((answer) => answer.json()),
        owns: (list, text, rev = 0) => post("/account/lists", { name: list, rev, text: JSON.stringify(text) }), remove: () => go("/account/delete", { method: "POST" }).then((answer) => answer.status),
    };
}
const lots = (...tickers) => ({ lots: tickers.map((ticker) => ({ ticker, shares: 98765.5, cost: 43210.9, date: null })) });
const about = (mails) => mails.map((mail) => [mail.to.split("@")[0].split("-").pop(), mail.subject]).sort();
const morning = async (at) => { await set({ at }); const found = await test("run"); return Array.isArray(found) ? about(found) : found; };
const linkIn = (mail, what) => mail.text.match(new RegExp(`https://bullarrow.com(/emails/${what}\\?key=\\w+)`))[1];

const F = ["Ford", [line("F|old", "warning", "Job Cuts or Closures")]], news = (...more) => ({ F: ["Ford", [...F[1], ...more]] });
await set({ at: "2026-12-01T20:00:00Z", news: { F }, fail: {}, to: "members" });

const cases = {
    // From turning on to a morning with news, a quiet one and a weekend
    async mornings() {
        const ann = await person("ann"), bob = await person("bob");
        await ann.owns("portfolio", lots("F", "KO"));
        await bob.owns("watchlist", ["F"]);
        const on = await ann.choose({ kind: "all" });
        await bob.choose({ kind: "warnings" });
        const nothingNew = await morning("2026-12-02T12:00:00Z");
        await set({ news: news(line("F|r", "results", "$1.11 a share, above the $1.10 expected.")) });
        const sameDay = await morning("2026-12-02T12:10:00Z"), tooEarly = await morning("2026-12-03T11:50:00Z");
        await set({ at: "2026-12-03T12:00:00Z" });
        const mails = await test("run"), again = await morning("2026-12-03T12:10:00Z");
        await set({ news: { ...news(line("F|r", "results")), KO: ["Coca-Cola", [line("KO|w", "warning", "Report Is Late")]] } });
        await bob.owns("watchlist", ["F", "KO"], 1);
        const sunday = await morning("2026-12-06T12:00:00Z"), monday = await morning("2026-12-07T12:00:00Z"), tuesday = await morning("2026-12-08T12:00:00Z");
        const [mail] = mails;
        return { on, nothingNew, sameDay, tooEarly, thursday: about(mails), private: /98,?765|43,?210|shares/.test(mail.html + mail.text), headers: Object.keys(mail.headers), postal: mail.html.includes("1 Test Street"), again, sunday, monday, tuesday };
    },
    // Problems with sending: ours go on at the next start, an address that is gone comes off
    async problems() {
        const [ann, bob, cat] = [await person("ann"), await person("bob"), await person("cat")];
        for (const one of [ann, bob, cat]) { await one.owns("watchlist", ["F"]); await one.choose({ kind: "all" }); }
        await set({ news: news(line("F|m", "merger", "filed the plan for a merger")), fail: { "problems-ann@example.com": "E_DAILY_LIMIT_EXCEEDED", "problems-bob@example.com": "E_RECIPIENT_SUPPRESSED" } });
        const first = await morning("2026-12-02T12:00:00Z");
        await set({ fail: { "problems-bob@example.com": "E_RECIPIENT_SUPPRESSED" } });
        const second = await morning("2026-12-02T12:10:00Z"), third = await morning("2026-12-02T12:20:00Z");
        await set({ news: null });
        const noFile = await morning("2026-12-03T12:00:00Z");
        await set({ news: news(line("F|m", "merger"), line("F|n", "flag", "inventory grew 40% in a year.")) });
        return { first, second, third, bob: (await bob.look()).on, noFile, later: await morning("2026-12-04T12:00:00Z") };
    },
    // An address is asked first where nobody has checked it, and every email can stop them
    async links() {
        const ann = await person("ann", { way: "auth0" });
        await ann.owns("watchlist", ["F"]);
        const on = await ann.choose({ kind: "all" }), [asked] = await test("outbox");
        await ann.choose({ kind: "warnings" });
        const twice = (await test("outbox")).length;
        await set({ news: news(line("F|w", "warning", "Report Is Late")) });
        const before = await morning("2026-12-02T12:00:00Z"), stranger = await person(null), confirm = linkIn(asked, "confirm");
        const opened = await stranger.go(confirm), still = (await ann.look()).waiting;
        await stranger.go(confirm, { method: "POST" });
        const now = (await ann.look()).waiting;
        await set({ at: "2026-12-02T12:10:00Z" });
        const [mail] = await test("run"), stop = linkIn(mail, "stop");
        await stranger.go(stop);
        const looked = (await ann.look()).on;
        await stranger.go(stop, { method: "POST", body: "List-Unsubscribe=One-Click", headers: { origin: "https://mail.example" } });
        return { on: [on.on, on.waiting], subject: asked.subject, twice, before, opened: opened.status, still, now, mail: mail.subject, looked, stopped: (await ann.look()).on, wrong: (await stranger.go("/emails/stop?key=x")).status };
    },
    // Only the owner's own browser, and only what was turned on there, while they are being tried
    async owner() {
        const ann = await person("ann", { to: "owner" }), sam = await person("sam", { owner: true }), member = await person("mem"), out = await person(null, { owner: true });
        for (const one of [sam, member]) await one.owns("watchlist", ["F"]);
        const closed = [await ann.look(), await ann.choose({ kind: "all" })];
        await member.choose({ kind: "all" });
        await sam.choose({ kind: "all" });
        await set({ to: "owner", news: news(line("F|w", "warning", "Report Is Late")) });
        const sent = await morning("2026-12-02T12:00:00Z"), said = await sam.choose({ now: true }), now = await test("outbox");
        return { closed, sent, said: said.said, now: now.map((mail) => mail.to), member: (await member.choose({ now: true })).error, out: await out.look(), example: [(await ann.go("/emails/example")).status, (await sam.go("/emails/example")).status] };
    },
    // Deleting the account also ends the emails, and another site can't turn them on
    async deleted() {
        const ann = await person("ann");
        await ann.owns("watchlist", ["F"]);
        await ann.choose({ kind: "all" });
        const elsewhere = (await ann.go("/account/emails", { method: "POST", body: '{"kind":"all"}', headers: { origin: "https://other.example" } })).status, wrong = (await ann.choose({ kind: "x" })).error;
        const before = (await test("kept")).length;
        return { elsewhere, wrong, before, done: await ann.remove(), after: (await test("kept")).length };
    },
};
console.log(JSON.stringify(await cases[name]()));
for (const { key } of await test("kept")) await test("stop", key); // the next case has the store for itself
