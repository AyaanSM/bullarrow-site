// The page Share Dilution Risk: a list of every rated company with filters, one company with its evidence, a what-if, a comparison and our record.
//
// The server sends the rows on the screen and one company's figures at a time (fast_site/dilution.js). What needs every company, such as filters,
// order and ratings, is worked out there and not here. All of it stands in a shadow root, so that its styles and those of the site stay apart.

const STYLES = "/* dilution.css */"; // put in by dilution_view.py

// One question to the server. 401 is somebody without an account, 429 too many questions
async function ask(folder, what, more = {}) {
    const answer = await fetch(`${folder}/ask`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ what, ...more }) });
    if (!answer.ok) throw Object.assign(new Error(`${what}: ${answer.status}`), { status: answer.status });
    return answer.json();
}

export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".dr")) return; // the page was only drawn again
    const host = Object.assign(document.createElement("div"), { className: "dr" }),
        root = host.attachShadow({ mode: "open" });
    const title = document.querySelector(".dr-head");
    if (title) {
        title.slot = "title";
        host.append(title);
    }
    const tabs = [
        ["ov", "Overview"],
        ["co", "Companies"], // with its two other views, Full Table and Compare
        ["off", "Offerings"],
        ["al", 'Alerts <span id="an"></span>'],
        ["rec", "Track Record"],
    ];
    const made = new Date(`${data.made}T12:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><slot name="title"></slot><nav aria-label="Parts of Share Dilution Risk">${tabs.map(([key, name]) => `<button data-v="${key}">${name}</button>`).join("")}</nav><span class="d">SEC filings up to ${made} · For information only, not investment advice</span></header><main id="w"><p class="empty">Loading every rated company…</p></main></div><p class="days"></p><p class="sr" id="say" role="status"></p><div class="pop" role="status" hidden></div>`;
    parentElement.append(host);
    const begin = () =>
        tool(data, host, root, tabs).catch((error) => {
            console.error(error);
            root.querySelector("#w").innerHTML = '<p class="empty">The companies didn\'t load. Check your connection. <button class="lk">Try Again</button></p>';
            root.querySelector("#w button").onclick = begin;
        });
    begin();
}

async function tool(D, host, root, tabs) {
    const SITE = D.folder.split("/newshares")[0];
    // What listens outside of the tool ends with it, as the site draws other pages without loading anew
    const on = (place, name, run) => {
        const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen));
        place.addEventListener(name, listen);
    };
    const wish = new URLSearchParams(location.search),
        asked = (wish.get("company") || location.hash.slice(1)).toUpperCase(),
        stored = (name) => {
            try {
                return JSON.parse(localStorage.getItem("offherd:" + name));
            } catch {
                return null;
            }
        },
        names = (a) => (Array.isArray(a) ? a.filter((t) => typeof t === "string") : []);
    const last = stored("dilution-view"),
        own = [...names((stored("portfolio")?.lots || []).map?.((x) => x?.ticker)), ...names(stored("watchlist"))];
    const START = await ask(D.folder, "start", { names: [...new Set([asked, last?.t, ...names(wish.get("with")?.toUpperCase().split(".") || last?.cmp), ...names(stored("dilution-list")), ...own, "INO"])].filter(Boolean).slice(0, 500) });
    const MEMBER = START.member,
        OF = START.of,
        by = {}, // every company that the server has told of, with all its figures once it was opened
        know = (c) => (by[c.t]?.full ? by[c.t] : (by[c.t] = Object.assign(by[c.t] || {}, c)));
    START.known.forEach(know);
    const $ = (s) => root.querySelector(s),
        app = $("#app"),
        NAMES = ["Low", "Some", "High", "Very High"],
        FIRST = +D.made.slice(0, 4) - 4,
        SEC = "https://www.sec.gov/Archives/edgar/data/",
        MADE = D.made,
        NEWEST = START.newest;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]),
        days = (a, b) => (Date.parse(b) - Date.parse(a)) / 864e5,
        sig = (x, n = 3) => Number(x.toPrecision(n)).toLocaleString("en-US");
    const big = (x, d = "") => {
            if (x == null) return "–";
            const a = Math.abs(x),
                s = x < 0 ? "−" : "";
            return s + d + (a >= 1e12 ? sig(a / 1e12) + "T" : a >= 9.995e8 ? sig(a / 1e9) + "B" : a >= 9.995e5 ? sig(a / 1e6) + "M" : a >= 1e3 ? sig(a / 1e3) + "K" : sig(a));
        },
        usd = (x) => big(x, "$");
    const pct = (x) => (x * 100 < 1 ? "under 1" : Math.round(x * 100)) + "%",
        gr = (g) => (g == null ? "–" : g >= 3 ? sig(g, 2) + "×" : (g >= 1 ? "+" : "−") + (Math.abs(g - 1) < 0.0995 || g < 0.005 ? (Math.abs(g - 1) * 100).toFixed(1) : Math.round(Math.abs(g - 1) * 100)) + "%");
    const dt = (d, y) => new Date(d + "T12:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC", ...(y ? { year: "numeric" } : {}) }),
        when = (d) => dt(d, days(d, MADE) > 360),
        mon = (m) => (m == null ? "Makes cash" : m <= 0 ? "Not known" : m < 0.95 ? "Under 1" : m >= 100 ? "100+" : m >= 10 ? Math.round(m) : m.toFixed(1));
    const TERMS = {
        z0: ["Losses", "How much cash its operations use and how large its loss is, against what it owns. Companies that lose money often pay for it with new shares."],
        z1: ["Cash", "For how long its cash lasts. Little cash means that it must find money soon."],
        z2: ["Debt", "What it owns less what it owes. A company that owes more than it owns finds it harder to borrow, so new shares are more likely."],
        z3: ["Size", "Small companies sell new shares far more often than large ones."],
        z4: ["Past Growth", "How many shares it added in the last two years. Companies that did it before tend to do it again."],
        z5: ["Sale Plans", "Papers it filed with the SEC so that it may sell new shares, and the sales it filed under them, in a year. The more there are, the more likely is another sale."],
        z6: [
            "Private Sales",
            "Shares given to chosen buyers, for money or as payment, without a public offer. Our rating counts each filing once, also a small one. We tested that: after 10 or more such filings in a year, 25% or more new shares followed in 80 of 99 cases (57 companies). Only four of these cases were at companies with over $250M of assets, and it followed in none of the four.",
        ],
        z7: ["Promised Shares", "Shares that staff, lenders or holders of warrants may still get, such as stock options."],
        z8: ["Reverse Split", "Several old shares were merged into one, mostly to lift a low price. Nobody loses a part by it, but companies that do this often sell new shares soon after."],
        z9: ["Listing Notice", "The stock exchange warned the company that it breaks a rule, often because its price is under $1. In bad cases the share has to leave the exchange."],
        form: ["Form numbers", "S-3, S-1, 424B and 8-K are names of papers that US companies file with the SEC, the stock market's authority. S-3 and S-1 ask to sell shares, 424B has the terms of a sale, 8-K is news."],
        dilution: ["Dilution", "A company sells or gives out new shares. Every older share is then a smaller part of it. The company usually gets money in return, so a smaller part is not a loss by itself."],
        chance: [
            "12-month risk",
            "Our estimate of how likely the company is to add at least 25% more shares within 12 months, splits taken out. It says nothing about the price. Worked out from " +
                D.signs +
                " figures of its SEC reports and corrected with what really happened after " +
                D.test.cases.toLocaleString("en-US") +
                " earlier ratings.",
        ],
        months: [
            "Cash runway",
            "Counted from today: cash and securities of its newest report, less what it would have used since, divided by what operations and equipment used a month in the last four quarters. “Not known” means that the reported cash alone would be gone by now at that pace. The company may have unused credit, securities, newer money or lower costs, so look at its filings. Unused credit and new loans are never in this figure. Money from new shares after the report is in it where a filing names the sum. “+” means that more came, but we couldn't tell how much. “Makes cash” means that operations bring cash in.",
        ],
        shares: [
            "Shares, 1 year",
            "How many more shares there are than a year ago, from the covers of its reports. Splits are taken out. “In its value” is the market value divided by the price: it can be higher, because shares were sold since or because it has other kinds of shares. The what-if and “Potential Shares” count on that one.",
        ],
        filed: ["Filed to sell", "The dollars it told the SEC in the past year that it may sell. Filing is permission, not a sale: it may sell all, some or none. Can include bonds and shares of existing holders."],
        more: [
            "Potential shares",
            "Shares that options, warrants and loans which can turn into shares may still add, as last reported, with the warrants of newer sales. “Plans” says how many shares its plans to sell would make at today's price. They are not in the percentage.",
        ],
        used: ["Cash burn", "What its operations and its equipment cost in cash in the last four quarters."],
        raised: [
            "Raised in a year",
            "Money from new shares, warrants, preferred stock and notes that can turn into shares in the year up to its newest report, from its cash flow statement, and what later filings name. “*”: the company gives its sales a name of its own. Then it is all money from financing, loans too, less what it paid back.",
        ],
        doubt: ["Doubts it can go on", "Its newest report says that there is substantial doubt that it can continue for a year. That is a fixed phrase of the accounting rules. Money raised after the report may have changed it."],
        room: ["At the market (ATM)", "A plan to sell new shares on the exchange in small lots, at the price of the day. What is left is the plan's amount less what the reports say was sold since it was filed, or what the newest report itself says."],
        third: [
            "Limit on plan sales",
            "A company whose shares held by outsiders are worth under $75M may sell at most a third of that value within a year under an S-3 plan. We take a third of its whole value today, so the real limit is somewhat lower. Other ways to sell, such as an S-1, have no such limit.",
        ],
        own: ["In its own words", "A sentence of its newest report on how long its cash lasts. Companies count it their own way, often with money raised after the quarter."],
        warr: ["Warrants", "Rights to buy new shares at a fixed price. Holders use them when the share costs more than that price. Then the company gets money and the number of shares grows."],
        private: ["Private sale", "Shares given to chosen buyers, for money or as payment, such as for a company it bought, without a public offer. Professionals call it a private placement or PIPE. Reported on form 8-K, item 3.02."],
        odds: ["How signs work", "Each bar says how many times a sign raises or lowers the odds against a usual company. 2.0× doubles the odds. All ten together, with the odds of a usual company, give the chance."],
        s3: ["S-3", "A plan that lets a company sell shares or other securities whenever it likes, for about three years. Professionals call it a shelf."],
        s1: ["S-1", "A registration of one certain sale of shares."],
        b424: ["424B", "The terms of a sale under a plan: how much, how and through whom."],
        hold: ["Holders may sell", "People who already have shares or warrants may sell them. The company gets no money and no new shares come from the sale itself. Filed to Sell leaves these out."],
        rts: ["What can still turn into shares", "Warrants and notes that their owners can turn into new shares, each with its price for one share and its last day. Red: the price is below today's, so using it already pays. “Paid”: the share was paid for in advance, next to nothing is still due."],
        slice: ["Part kept", "What someone who kept the same shares owns today of the company. New shares make each old one a smaller part."],
        right: ["Right", "A Very High rating was right when the company had at least 25% more shares a year later."],
        later: [
            "Filed after the report",
            "An agreement, a private sale or the terms of a public sale that it reported after its newest quarterly or yearly report. These can bring money and new shares. Where the filing names the sum, cash, chance, filters and the what-if count it. “+” behind the months of cash means that shares were sold since, but we couldn't tell the sum.",
        ],
        cal: ["Said and came", "We put all ratings with a similar chance together and count how many really added 25% or more."],
        auc: ["Put in the right order", "Take one company that added many shares and one that didn't. This is how often we rated the first one higher. 50 of 100 is guessing."],
    };
    const link = (c, p) => (/ex-?fil|filingfee|ex-?107|dex/i.test(p) ? `${SEC}${c.cik}/${p.split("/")[0]}/${p.slice(0, 10)}-${p.slice(10, 12)}-${p.slice(12, 18)}-index.htm` : `${SEC}${c.cik}/${p}`);
    const Q = (k, w) => `<button class="q" data-q="${k}">${w}</button>`;
    const SPAN = (i) => [`under ${pct(D.limits[0])}`, `${pct(D.limits[0])} to ${pct(D.limits[1])}`, `${pct(D.limits[1])} to ${pct(D.limits[2])}`, `${pct(D.limits[2])} or more`][i];
    const QUARTER = when(new Date(Date.parse(MADE) - 91 * 864e5).toISOString().slice(0, 10));
    // the chosen levels: none, one as its number, or several as "32", the highest first. All four are as good as none
    const levels = (a) => ((a = [...new Set(a)].sort().reverse().join("")), a.length % 4 ? (a.length > 1 ? a : +a) : null),
        lvls = () => [...String(S.g)].map((g) => NAMES[g]).join(" and ");
    const LV = (p) => D.limits.filter((x) => p >= x).length;
    if (NEWEST) $(".top .d").textContent = root.querySelector(".days").textContent = `Filings to ${when(NEWEST)} · Prices of ${when(D.priced)} · Calculated ${when(MADE)}`;
    const INDS = START.inds;
    const SIDE = 6, // companies side by side
        LIST = "offherd:dilution-list";
    let mine = [];
    try {
        mine = JSON.parse(localStorage.getItem(LIST) || "[]");
    } catch {}
    const S = { m0: "", m1: "", v0: "", v1: "", v: "ov", t: "INO", g: null, ind: "", cash: "", plan: "", val: "", more: "", q: "", s: "v", d: -1, mine: 0, cmp: [], seg: 0, rf: "wrong", rq: "" };
    // worked out by the server
    const says = (c) => c.says,
        moved = (c) => c.moved,
        stale = (c) => c.stale,
        open = (c) => c.open,
        whyd = (c) => c.why,
        reason = (c) => c.reason;
    const logo = (c) => `<img class="lg" alt="" loading="lazy" src="${SITE}/logos/${c.t.replace(/[^A-Za-z0-9.-]/g, "_")}.webp">`,
        who = (c) =>
            `<span class="who">${logo(c)}<span><b title="${esc(c.n)}">${esc(c.n)}</b><small>${c.t}${c.mg ? ' <span class="new">Merged</span>' : c.si.length ? ' <span class="new">Newer</span>' : ""}</small>${(S.mine || S.more === "up" || S.more === "down") && S.v === "co" ? `<small class="re">${S.mine ? reason(c) : whyd(c).replace(/^mostly /, "") || "small changes"}</small>` : ""}</span></span>`,
        ch = (c) => `<span class="ch"><i class="l${c.l}"></i>${pct(c.p)}</span>${moved(c) ? `<small class="to">was ${pct(c.pr0)}</small>` : ""}`;
    const PLANS = { 30: "Sale Plan, 30 Days", 90: "Sale Plan, 90 Days", 365: "Sale Plan, 1 Year", o: "Plan Not Used Up", 0: "No Plan in 3 Years" },
        CASH = { 3: "Under 3 Months Left", 6: "Under 6 Months Left", 12: "Under 12 Months Left", 24: "Under 24 Months Left", own: "Own Range", x: "Not Known", 99: "Makes Cash", g: "Makes Cash, Builds for More" },
        VAL = { a: "Under $50M", b: "$50M to $250M", c: "$250M to $1B", d: "Over $1B", e: "$50M to $1B", f: "Over $50M", own: "Own Range" },
        MORE = {
            up: "Risk Up 5+ Points in 3 Months",
            down: "Risk Down 5+ Points in 3 Months",
            priv: "Private Sale in a Year",
            big: "Filed to Sell Over Half Its Market Cap",
            grew: "Added 25%+ in a Year",
            rev: "Reverse Split in 2 Years",
            deal: "Newer Filing Than Its Figures",
            sold: "Sold Shares in 90 Days",
            doubt: "Doubts It Can Go On",
            room: "Open At-the-Market Plan",
        };
    // the three ways to look at companies, above each of them
    const views = () =>
            `<div class="vws" role="group" aria-label="Ways to look at companies">${[
                ["co", "List"],
                ["tab", "Full Table"],
                ["cmp", `Compare <span class="cn">${S.cmp.length || ""}</span>`],
            ]
                .map(([v, name]) => `<button data-v="${v}" aria-pressed="${S.v === v}">${name}</button>`)
                .join("")}</div>`,
        picks = () => root.querySelectorAll(".cn").forEach((x) => (x.textContent = S.cmp.length || ""));
    // the answer for the list as it is filtered and sorted now. What was there stays until the next one comes
    let A = { total: 0, rows: [], counts: {}, here: true, some: null, many: false },
        turn = 0;
    const question = () => ({ ...Object.fromEntries(["g", "auto", "ind", "cash", "plan", "val", "more", "m0", "m1", "v0", "v1", "q", "mine", "s", "d", "t"].map((k) => [k, S[k]])), list: S.mine ? mine : undefined });
    const fetchRows = async () => {
        const mark = ++turn,
            found = await ask(D.folder, "list", question());
        if (mark !== turn) return false; // somebody typed on
        A = { ...found, rows: found.rows.map(know) };
        return true;
    };
    const many = () => (A.many ? A.some : null);
    const COL = {
        urg: ["", (c) => (c.m == null || (c.pr > 0 && !c.l) ? 0 : open(c) ? 2 : c.m < 3 ? 3 : c.m < 6 ? 2 : c.m < 12 ? 1 : 0) + (c.db && !c.old ? 1.5 : 0) + (c.sl[0] && days(c.sl[0][0], MADE) <= 45 ? 0.5 : 0) + 2 * c.p],
        n: ["Company", (c) => c.n, who],
        p: ["12M Risk", (c) => c.p, ch, "chance"],
        dp: [
            "3M Change",
            (c) => c.dp,
            (c) => (c.dp == null ? "–" : Math.abs(c.dp) < 0.005 ? '<span class="mu">0</span>' : `<span class="${c.dp > 0 ? "up" : "dn"}">${c.dp > 0 ? "+" : "−"}${Math.round(Math.abs(c.dp) * 100)}</span>`),
        ],
        wy: ["Risk Drivers", (c) => whyd(c) || null, (c) => `<span class="mu">${whyd(c).replace(/^mostly /, "") || "–"}</span>`],
        v: ["Market Cap", (c) => c.v, (c) => usd(c.v)],
        m: [
            "Cash Runway",
            (c) => c.m ?? (c.u > 0 ? null : 1e9),
            (c) =>
                c.m == null
                    ? '<span class="mu">Makes cash</span>'
                    : open(c)
                      ? '<span class="mu" title="Its reported cash alone would be gone by now. It may have credit, securities or newer money: check its filings">Not known</span>'
                      : `<span class="${c.m < 6 ? "up" : ""}"${stale(c) ? ' title="It sold shares after this report, so it may have more"' : ""}>${mon(c.m)}${c.m <= 0 ? "" : "\u00a0mo"}${stale(c) ? "+" : ""}</span>${says(c) >= 6 && c.m < 6 && /20\d\d/.test(c.la[0]) ? `<small class="to">it says ${c.la[0].match(/20\d\d/)[0]}</small>` : ""}`,
            "months",
        ],
        u: ["Cash Burn, 1 Year", (c) => (c.u > 0 ? c.u + c.k : null), (c) => (c.u > 0 ? usd(c.u + c.k) : "None"), "used"],
        g: ["Shares, 1 Year", (c) => c.g, (c) => (c.g >= 1.25 ? `<span class="up">${gr(c.g)}</span>` : gr(c.g)), "shares"],
        g2: ["2 Years", (c) => c.g2, (c) => gr(c.g2)],
        ra: ["Raised, 1 Year", (c) => c.ra || null, (c) => (c.ra ? usd(c.ra) + (c.rx ? "*" : "") : c.rq ? '<span class="mu">Not clear</span>' : "–"), "raised"],
        fs: ["Filed to Sell", (c) => c.fs || c.at?.[0] || null, (c) => (c.fs ? usd(c.fs) : c.at ? `<span title="Left of an older plan, ${when(c.end)}">${usd(c.at[0])}</span>` : c.pl ? '<span class="mu">Not named</span>' : "None"), "filed"],
        fv: ["Of Market Cap", (c) => c.fv || null, (c) => (c.fv ? (c.fv >= 10 ? "10×+" : pct(c.fv)) : "–")],
        pl: ["Last Plan", (c) => c.pl || null, (c) => (c.pl ? when(c.pl) : "–")],
        pv: ["Private Sales", (c) => c.pv, (c) => c.pv || "–", "private"],
        ad: ["Potential Shares", (c) => c.ad, (c) => (!c.ad ? "–" : c.ad >= 10 ? "10×+" : "+" + pct(c.ad)), "more"],
        i: ["Industry", (c) => c.i, (c) => c.i],
    };
    const GROUPS = [
        ["", ["n"]],
        ["Risk", ["p", "dp", "wy"]],
        ["Company", ["v", "i"]],
        ["Cash", ["m", "u"]],
        ["Share Count", ["g", "g2"]],
        ["Money From Shares", ["ra", "fs", "fv", "pl", "pv"]],
        ["Still to Come", ["ad"]],
    ];
    const rows = () => A.rows;
    const table = (cols, a) =>
        `<table class="rows"><thead>${S.v === "tab" ? `<tr class="gp">${GROUPS.map(([name, keys]) => [name, cols.filter((k) => keys.includes(k)).length]).filter((x) => x[1]).map(([name, n]) => `<th colspan="${n}"><span>${name}</span></th>`).join("")}</tr>` : ""}<tr>${cols.map((k) => `<th class="c-${k}"${S.s === k ? ` aria-sort="${S.d < 0 ? "descending" : "ascending"}"` : ""}><button data-sort="${k}">${COL[k][0]}</button></th>`).join("")}</tr></thead><tbody>${a
            .map((c, i) => `<tr tabindex="${i ? -1 : 0}" data-t="${c.t}"${c.t === S.t && !(S.home && S.v === "co") ? ' class="me"' : ""}>${cols.map((k) => `<td class="c-${k}">${k === "n" && S.v === "tab" ? `<label class="tick"><input type="checkbox" data-tick="${c.t}"${S.cmp.includes(c.t) ? " checked" : ""} aria-label="Compare ${esc(c.n)}"></label>` : ""}${COL[k][2](c)}</td>`).join("")}</tr>`)
            .join("")}</tbody></table>${a.length ? "" : `<p class="empty">${S.q && !S.mine && !S.ind && !S.cash && S.plan === "" && !S.val && !S.more ? `We don't rate “${esc(S.q)}”. It may have several kinds of shares, be a bank, insurer, fund or real estate company, or file reports whose data lack what the rating needs.` : "No company fits. Take a filter away."}</p>`}`;
    // the server says how many companies are left with each choice of a filter, with all other filters as they are
    const opt = (k, name, o) => {
        const [any, left] = A.counts?.[k] || [0, {}],
            num = (x) => ` (${(x || 0).toLocaleString("en-US")})`;
        return `<select data-f="${k}" aria-label="${name}"${S[k] !== "" ? ' class="on"' : ""}><option value="">${S.v === "tab" ? name + num(any) : name.replace(/^(Every|Any) /, "")}</option>${Object.entries(o).map(([v, t]) => `<option value="${esc(v)}"${S[k] === v ? " selected" : ""}>${esc(t)}${v === "own" ? "" : num(left[v])}</option>`).join("")}</select>`;
    };
    const filters = () =>
        `<div class="fil"><input id="q" type="search" placeholder="Company or ticker" value="${esc(S.q)}" aria-label="Company or ticker"><div class="pl gr">${[3, 2, 1, 0].map((g) => `<button data-g="${g}" title="${SPAN(g)}" aria-pressed="${String(S.g ?? "").includes(g) && !S.q && !S.mine}"><i class="dot l${g}"></i>${NAMES[g]} <small>${(A.counts?.g?.[g] || 0).toLocaleString("en-US")}</small></button>`).join("")}</div><div class="g4${S.open ? "" : " shut"}">${opt("ind", "Every Industry", { "!Medicines": "All but Medicines", ...Object.fromEntries(INDS.map((x) => [x, x])) })}${opt("cash", "Any Runway", CASH)}${opt("plan", "Any Sale Plan", PLANS)}${opt("val", "Any Market Cap", VAL)}${opt("more", "More Signs", MORE)}<button class="bt" data-mine aria-pressed="${!!S.mine}">★ My List${mine.length ? ` ${mine.length}` : ""}</button></div>${S.val === "own" ? range("v", "Market cap, $ million") : ""}${S.cash === "own" ? range("m", "Cash runway, months") : ""}${kept.length ? `<div class="pl kept">${kept.map((k, i) => `<span><button data-view="${i}" aria-pressed="${JSON.stringify(k.f) === JSON.stringify(now())}">${esc(k.n)}</button><button data-unview="${i}" aria-label="Forget ${esc(k.n)}">✕</button></span>`).join("")}</div>` : ""}</div>`;
    const range = (k, name) =>
        `<div class="own2"><span>${name}</span><input class="sel" type="number" min="0" data-r="${k}0" value="${S[k + "0"]}" placeholder="from" aria-label="${name}, from"><span>to</span><input class="sel" type="number" min="0" data-r="${k}1" value="${S[k + "1"]}" placeholder="any" aria-label="${name}, to"></div>`;
    // Searches that the visitor keeps
    const VIEWS = "offherd:dilution-views",
        FILTERS = ["g", "ind", "cash", "plan", "val", "more", "m0", "m1", "v0", "v1"];
    let kept = [];
    try {
        kept = JSON.parse(localStorage.getItem(VIEWS) || "[]");
    } catch {}
    const now = () => FILTERS.map((k) => ((k[0] === "m" && k.length === 2 && S.cash !== "own") || (k[0] === "v" && k.length === 2 && S.val !== "own") ? "" : S[k])),
        named = () =>
            [
                S.g == null ? "" : lvls(),
                S.ind[0] === "!" ? "All but " + S.ind.slice(1) : S.ind,
                S.cash === "own" ? `${S.m0 || 0} to ${S.m1 || "any"} months` : CASH[S.cash],
                PLANS[S.plan],
                S.val === "own" ? `$${S.v0 || 0}M to ${S.v1 ? `$${S.v1}M` : "any"}` : VAL[S.val],
                MORE[S.more],
            ]
                .filter(Boolean)
                .join(", "),
        store = () => {
            try {
                localStorage.setItem(VIEWS, JSON.stringify(kept));
            } catch {}
        };
    const KEY = "offherd:dilution-visit",
        LAST = (() => {
            try {
                return JSON.parse(localStorage.getItem(KEY) || "null");
            } catch {
                return null;
            }
        })();
    const ours = () => {
        const k = (n) => {
                try {
                    return JSON.parse(localStorage.getItem("offherd:" + n));
                } catch {
                    return null;
                }
            },
            p = k("portfolio"),
            w = k("watchlist");
        return [...(Array.isArray(p?.lots) ? p.lots.map((x) => x?.ticker) : []), ...(Array.isArray(w) ? w : [])].filter((t) => by[t] && !mine.includes(t)).filter((t, i, a) => a.indexOf(t) === i);
    };
    const note = () => {
        const own = ours().length;
        if (!mine.length)
            return `<p class="nt" style="padding:8px 12px;margin:0">Your list is empty. Open a company and press Add, or paste tickers into the search.${own ? ` <button class="lk" data-ours>Add the ${own} from My Stocks</button>` : ""}</p>`;
        const o = LAST && LAST.made !== MADE ? LAST : LAST && LAST.was,
            x = !o
                ? []
                : mine
                      .filter((t) => by[t] && o.p[t])
                      .map((t) => {
                          const c = by[t],
                              [p, d] = o.p[t],
                              a = [];
                          if (Math.round(p * 100) !== Math.round(c.p * 100)) a.push(`${pct(p)} to ${pct(c.p)}`);
                          if ((c.sl[0]?.[0] || "") > d) a.push(`filing of ${when(c.sl[0][0])}`);
                          return a.length ? `<b>${t}</b> ${a.join(", ")}` : "";
                      })
                      .filter(Boolean);
        return `<p class="nt" style="padding:0 12px 8px;margin:0">${o ? `Most urgent first. Since your visit with figures of ${when(o.made)}: ${x.length ? x.join("; ") : "nothing changed"}.` : "Most urgent first. Changes will be named here at the next update."} <button class="lk" data-v="al">See Their Filings</button>${own ? ` <button class="lk" data-ours>Add ${own} from My Stocks</button>` : ""}</p>`;
    };
    const keep = () => {
        try {
            localStorage.setItem(
                KEY,
                JSON.stringify({
                    made: MADE,
                    was: LAST && LAST.made !== MADE ? { made: LAST.made, p: LAST.p } : LAST && LAST.was,
                    p: Object.fromEntries([...mine, ...ours()].filter((t) => by[t]).map((t) => [t, [by[t].p, by[t].sl[0]?.[0] || ""]])),
                }),
            );
        } catch {}
    };
    keep();
    const any = () => S.g != null || S.mine || S.ind || S.cash || S.plan !== "" || S.val || S.more || S.q;
    const count = (a) =>
        `<div class="cnt"><span><b>${A.total.toLocaleString("en-US")}</b> of ${OF.toLocaleString("en-US")}${S.v === "tab" ? ` <small class="mu">“–”: its reports give no figure</small>` : ""}${S.g != null && !S.q && !S.mine ? `<span class="only">, only ${lvls()}</span>` : ""}</span><span class="r">${(many() || (any() && !S.mine && A.some)) && a.length ? '<button class="lk" data-addall>Add All to My List</button>' : ""}${named() && !S.q && !S.mine && !kept.some((k) => k.n === named()) ? '<button class="lk" data-keepview>Save Search</button>' : ""}${any() ? '<button class="lk" data-reset>Show All</button>' : ""}<button class="lk phone" data-open>Filters</button></span></div>`;
    // the list with the newest answer. keep: as it stands, when nothing that the server works out has changed
    async function side(keep) {
        if (!keep)
            try {
                if (!(await fetchRows())) return;
            } catch (error) {
                return lost(error, $(".list"));
            }
        const el = $(".list");
        if (!el) return;
        const top = keep ? el.querySelector(".sc").scrollTop : 0,
            f = root.activeElement?.id === "q",
            typed = f && root.activeElement.value, // with the space at its end
            p = f && root.activeElement.selectionStart,
            a = rows();
        el.innerHTML =
            views() +
            (watched().length && !S.zoned ? `<div class="ophone">${owned()}<h3 class="oall">All Companies</h3></div>` : "") +
            filters() +
            '<p class="what"><b>12M Risk</b>: our estimated chance that a company adds 25% or more new shares within 12 months. Not the chance of a falling price.</p>' +
            count(a) +
            (S.mine ? note() : "") +
            `<div class="sc${S.more === "up" || S.more === "down" ? " ud" : ""}" data-more>${table(S.more === "up" || S.more === "down" ? ["n", "p", "dp", "m"] : ["n", "p", "v", "m"], a)}${end()}</div>`;
        el.querySelector(".sc").scrollTop = top;
        if (f) {
            $("#q").value = typed;
            $("#q").focus();
            $("#q").setSelectionRange(p, p);
        }
    }
    // ---- the reader's own companies, those that need a look first
    const owned = () => {
        const all = watched().map((t) => by[t]),
            worst = (c) => (c.needs?.length || 0) + 2 * c.p,
            hot = all.filter((c) => c.needs?.length).sort((x, y) => worst(y) - worst(x)),
            rest = all.filter((c) => !c.needs?.length).sort((x, y) => y.p - x.p),
            row = (c) => `<button class="ow" data-go="${c.t}"><span class="owt">${who(c)}</span><span class="owy">${c.needs?.length ? `<b>${esc(c.needs[0])}.</b>${c.needs.slice(1).map((x) => ` ${esc(x)}.`).join("")}` : `<span class="mu">${NAMES[c.l]} risk, none of the signs below</span>`}</span><span class="owp">${ch(c)}</span></button>`,
            gone = mine.length ? [] : [...new Set(own)].filter((t) => !by[t]),
            most = S.allown ? 99 : 5;
        return `<div class="own0"><h2>${hot.length ? `${hot.length === all.length && hot.length > 1 ? `All ${all.length} of` : `${hot.length} of`} your ${all.length === 1 ? "one company" : hot.length === all.length ? "companies" : `${all.length} companies`} ${hot.length === 1 ? "needs" : "need"} attention` : all.length === 1 ? "Your company needs no attention today" : `None of your ${all.length} companies needs attention today`}</h2><p class="nt">From ${mine.length ? "your list" : "My Stocks"}, filings up to ${when(NEWEST)}.${gone.length ? ` Not rated here: ${gone.slice(0, 8).map(esc).join(", ")}${gone.length > 8 ? ` and ${gone.length - 8} more` : ""}.` : ""}</p>${hot.slice(0, most).map(row).join("")}${hot.length > most ? `<button class="lk" data-allown>Show All ${hot.length}</button>` : ""}${
            rest.length ? `<details class="ors"${hot.length ? "" : " open"}><summary>${hot.length ? `The Other ${rest.length}` : "Your Companies"}</summary>${rest.map(row).join("")}</details>` : ""
        }<p class="nt">A company needs attention when it sold or filed to sell new shares in the last 45 days, has cash for less than 6 months, can still sell shares worth more than half of its market value, merged its shares, moved to a higher risk in three months, filed a notice about its stock exchange listing within a year, or doubts in its own report that it can go on. Percent: our estimated chance of 25% or more new shares within 12 months.</p></div>`;
    };
    // ---- Overview: where the reader's companies stand, what dilution does, the highest risk, the newest sales and how often we were right
    const short = (n) => n.replace(/(,? (Inc|Corp|Corporation|Ltd|Limited|Holdings?|Group|Company|PLC|N\.V)\.?)+$/i, "").replace(/ (Therapeutics|Pharmaceuticals?|Biotechnology|Biosciences|&) ?.*$/, ""),
        round = (n) => big(Number(n.toPrecision(2 + (String(Math.round(n)).length % 3 === 0)))),
        rate = (l) => Number((D.record.levels[l].share * 100).toFixed(l ? 0 : 1)); // as Track Record has it
    // what moved since the last visit, or else in three months
    const moves = (all) => {
        const o = LAST && LAST.made !== MADE ? LAST : LAST && LAST.was,
            told = (from) =>
                all
                    .map((c) => [c, from(c)])
                    .filter(([c, p]) => p != null && pct(p) !== pct(c.p))
                    .sort((x, y) => Math.abs(y[0].p - y[1]) - Math.abs(x[0].p - x[1])),
            since = o ? told((c) => o.p?.[c.t]?.[0]) : [],
            found = since.length ? since : told((c) => (moved(c) ? c.pr0 : null));
        return found.length
            ? `<p class="ovm"><b>${since.length ? "Since your last visit" : "In three months"}:</b> ${found
                  .slice(0, 2)
                  .map(([c, p]) => `${esc(short(c.n))} <span class="${c.p > p ? "w" : "u"}">${c.p > p ? "rose" : "fell"}</span> from ${pct(p)} to ${pct(c.p)}`)
                  .join(", ")}${found.length > 2 ? ` and ${found.length - 2} more` : ""}.</p>`
            : "";
    };
    const hill = (own, zones) => {
        const most = Math.max(1, ...zones.map((z) => z.n)),
            small = innerWidth < 900,
            tall = small ? 172 : 330;
        return `<div class="ovh">${zones
            .map((z, l) => {
                const h = Math.max(10, Math.round((tall * z.n) / most)),
                    inside = h > 150,
                    these = own ? own.filter((c) => c.l === l).sort((x, y) => (y.v || 0) - (x.v || 0)) : z.top.map((t) => ({ t, n: t })),
                    room = inside ? (small ? 6 : 12) : small ? 3 : 7,
                    logos = these.slice(0, these.length > room ? room - 1 : room).map((c) => `<button data-go="${esc(c.t)}" aria-label="${esc(c.n)}" title="${esc(c.n)}">${logo(c)}</button>`).join("") + (these.length > room ? `<button class="ovn" data-look aria-label="All your companies">+${these.length - room + 1}</button>` : "");
                return `<div class="z${l}">${inside ? "" : `<div class="ovo">${logos}</div>`}<div class="ovb" style="height:${h}px">${inside ? logos : ""}</div><button class="ovz" data-zone="${l}"><b>${NAMES[l]}</b><small>${z.n.toLocaleString("en-US")}</small></button></div>`;
            })
            .join("")}</div>`;
    };
    const disc = (Y) => {
        const c = by[START.example],
            n0 = Y[0]?.[1],
            n1 = Y.at(-1)?.[1];
        if (!c || Y.length < 2 || n1 / n0 < 1.1) return "";
        const r = 100 * Math.sqrt(n0 / n1),
            name = esc(short(c.n).split(" ")[0]),
            inside = r < 78; // whether the count of the new shares fits over the old ones
        return `<section class="ovd"><h3>What ${Q("dilution", "dilution")} does to you</h3><div class="ovf"><svg viewBox="0 0 200 200" role="img" aria-label="${name}: ${big(n0)} shares on ${dt(Y[0][0], 1)}, ${big(n1)} on ${dt(Y.at(-1)[0], 1)}"><circle class="new" cx="100" cy="100" r="100"/><circle class="old" cx="100" cy="${200 - r}" r="${r}"/><text class="u" x="100" y="${206 - r}">${round(n0)}</text>${inside ? `<text class="w" x="100" y="${(200 - 2 * r) / 2 + 7}">+${round(n1 - n0)}</text>` : ""}</svg>
<div><p class="ovx w" data-part>${Math.round((100 * n0) / n1)}%</p><p class="ovs">is what was left of an owner's slice of ${name} after a year of new shares.${START.picture.raised > 0 ? ` The company raised ${usd(START.picture.raised)}.` : ""}</p><button class="bt" data-play>▶ Play</button><small data-when></small></div></div></section>`;
    };
    function overview() {
        const P = START.picture,
            these = watched().map((t) => by[t]),
            high = these.filter((c) => c.l > 1).sort((x, y) => y.p - x.p),
            look = these.filter((c) => c.needs?.length).length,
            gone = mine.length ? [] : [...new Set(own)].filter((t) => !by[t]),
            n = these.length,
            very = P.zones[3].n,
            head = !n
                ? `${very.toLocaleString("en-US")} of ${OF.toLocaleString("en-US")} companies are at very high risk`
                : n === 1
                  ? `${esc(short(these[0].n))} is at ${NAMES[these[0].l].toLowerCase()} risk`
                  : high.length
                    ? `${high.length === n ? `All ${n} of` : `${high.length} of`} your ${high.length === n ? "" : `${n} `}companies ${high.length === 1 ? "is" : "are"} at high risk`
                    : these.every((c) => !c.l)
                      ? `All ${n} of your companies are at low risk`
                      : `None of your ${n} companies is at high risk`,
            names = high.length && n > 1 ? `${high.slice(0, 2).map((c) => `${esc(short(c.n))} ${pct(c.p)}`).join(", ")}${high.length > 2 ? ` and ${high.length - 2} more` : ""}. ` : "",
            lost = Math.round((D.test.levels[3].gone + D.test.levels[3].unclear) * 100);
        $(".full").innerHTML = `<div class="ov"><section class="ova"><h2>${head}</h2>${
            n
                ? `<p class="ovs">${names}${gone.length ? `Not rated: ${gone.slice(0, 4).map(esc).join(", ")}${gone.length > 4 ? ` and ${gone.length - 4} more` : ""}. ` : ""}${look ? `<button class="lk" data-look>${look === 1 ? "1 needs a look" : `${look} need a look`}</button>` : `<button class="lk" data-look>See Each One</button>`}</p>${moves(these)}`
                : `<p class="ovs"><a class="lk" href="${SITE}/watchlist">Add Your Stocks</a>, and you see where they stand.</p>`
        }${hill(n ? these : null, P.zones)}<p class="nt">Risk: our estimated ${Q("chance", "chance")} of 25% or more new shares in a year. Not the chance of a falling price.</p><label class="ovq"><svg width="17" height="17" viewBox="0 0 17 17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="7" cy="7" r="5"/><path d="M11 11l4.5 4.5"/></svg><input id="ovq" type="search" autocomplete="off" placeholder="Check ${n ? "another" : "a"} company" aria-label="Company or ticker"></label><div class="ovr" aria-live="polite"></div></section>
${disc(P.year)}
<section class="ove"><h3>Did it happen?<button class="lk" data-torec>Track Record</button></h3><div class="ovf"><div class="ovp" aria-hidden="true">${Array.from({ length: 100 }, (_, i) => `<i${i < rate(3) ? ' class="y"' : ""}></i>`).join("")}</div><div><p class="ovx">${rate(3)}<span> of 100</span></p><p class="ovs">rated Very High did add 25% or more. Of Low, ${rate(0)} of 100.</p></div></div><p class="nt">Past years, tested in 2026 and not published before. ${lost} of 100 Very High ratings have no result and aren't counted.</p></section>
<section class="ovc"><h3>Highest risk now<button class="lk" data-zone="3">All ${very.toLocaleString("en-US")}</button></h3><div class="ovt">${P.top.map((c) => `<button data-go="${c.t}"><span class="ovg" style="--p:${Math.round(c.p * 100)}">${logo(c)}</span><b class="w">${pct(c.p)}</b><small>${esc(short(c.n))}</small></button>`).join("")}</div><p class="nt">The ${P.top.length} largest companies rated Very High.</p></section>
${P.sold.length ? `<section class="ovw"><h3>New shares just sold<button class="lk" data-v="off">Offerings</button></h3><div class="ovt two">${P.sold.map((x) => `<button data-go="${x.t}"><span>${logo(x)}<b class="w">${x.part >= 10 ? `${Math.round(x.part + 1)}×` : `+${x.part < 0.01 ? "1" : Math.round(x.part * 100)}%`}</b></span><strong>${esc(short(x.n))}</strong><small>${usd(x.m)}, ${dt(x.d)}</small></button>`).join("")}</div><p class="nt">New shares against those there were before. The largest sales of two weeks.</p></section>` : ""}</div>`;
    }
    // names for what is typed into Overview
    async function search() {
        const q = $("#ovq").value.trim(),
            box = $(".ovr");
        if (!q) return void (box.innerHTML = "");
        const found = (await ask(D.folder, "list", { g: null, q, s: "v", d: -1 }).catch(() => ({ rows: [] }))).rows.map(know);
        if (!box.isConnected || $("#ovq").value.trim() !== q) return;
        found.sort((x, y) => (y.t === q.toUpperCase()) - (x.t === q.toUpperCase()));
        box.innerHTML = found.length ? found.slice(0, 5).map((c) => `<button data-go="${c.t}">${who(c)}${ch(c)}</button>`).join("") : '<p class="nt">No rated company found.</p>';
    }
    // the year again, one report after the other: the circle of all shares grows around the old ones
    const play = (b) => {
        const box = b.closest(".ovd"),
            Y = START.picture.year,
            n1 = Y.at(-1)[1],
            all = box.querySelector(".new"),
            mark = (box.dataset.run = String(Math.random())),
            show = ([day, n], last) => {
                all.style.transform = `scale(${Math.sqrt(n / n1)})`;
                box.querySelector("[data-part]").textContent = `${Math.round((100 * Y[0][1]) / n)}%`;
                box.querySelector("[data-when]").textContent = new Date(day + "T12:00Z").toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
                box.classList.toggle("run", !last);
            };
        Y.forEach((y, i) => setTimeout(() => box.dataset.run === mark && show(y, i === Y.length - 1), 850 * i));
    };
    // Blocks that can be closed. What a reader opens stays open at the next company
    const FOLDS = "offherd:dilution-open";
    let unfolded = {};
    try {
        unfolded = JSON.parse(localStorage.getItem(FOLDS) || "{}") || {};
    } catch {}
    const fold = (el, key, says = "", first = false) => {
        const h = el?.querySelector(":scope > h3");
        if (!h) return;
        el.dataset.key = key;
        h.insertAdjacentHTML("beforeend", `<span class="fsay">${says}</span><button class="lk fbt" data-fold="${key}"></button>`);
        folded(el, !(unfolded[key] ?? first));
    };
    const folded = (el, shut) => {
        el.classList.toggle("folded", shut);
        const b = el.querySelector(":scope > h3 > .fbt");
        b.textContent = shut ? "Show" : "Hide";
        b.setAttribute("aria-expanded", !shut);
    };
    // ---- one company
    const ready = (c) => {
            if (c.h.length && c.h.at(-1)[0] < MADE) c.h.push([MADE, c.p, null]);
            if (c.wi && c.wi[1] && c.hs.length) c.hs = [...c.hs, [MADE, c.now]];
            c.alike = c.alike.map(know);
            return Object.assign(by[c.t], c, { full: 1 });
        },
        fulls = async (a) => {
            const more = a.filter((c) => !c.full).map((c) => c.t);
            for (let i = 0; i < more.length; i += 60) (await ask(D.folder, "companies", { names: more.slice(i, i + 60) })).companies.forEach(ready);
            return a;
        },
        full = async (c) => (await fulls([c]))[0];
    const mayRead = (c) => MEMBER || c.full || c.t === START.example;
    // what stands where a part needs a free account. The way back leads to the same company or tab
    const join = (title, text) =>
        `<div class="join"><div><b>${title}</b><p>${text}</p></div><span><a class="go" href="${SITE}/account">Create Your Free Account</a><small>Free. No card needed. <a href="${SITE}/account">Sign In</a></small></span></div>`;
    const end = () => (!MEMBER && A.most && A.total > A.most && A.rows.length >= A.most ? join("More Companies", `You have seen ${A.most} of ${A.total.toLocaleString("en-US")}. Search finds every company, and a free account shows the whole list.`) : "");
    const lost = (error, b) => {
        if (!b) return;
        if (error.status === 429) b.innerHTML = '<p class="empty">You opened very many companies at once. Try again in a minute, or tomorrow if this stays. <button class="lk" data-retry>Try Again</button></p>';
        else if (error.status === 401) location.reload(); // signed out in another tab
        else failed(b);
    };
    const failed = (b) => {
        b.innerHTML = '<p class="empty">This didn\'t load. Check your connection and try again. <button class="lk" data-retry>Try Again</button></p>';
    };
    const src = (c) => (c.r ? `${SEC}${c.cik}/${c.r}` : `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${c.cik}&type=10-`);
    const useOf = (c) => (c.u > 0 ? c.u + c.k : 0),
        runDate = (c) => {
            const d = new Date(Date.parse(c.end) + c.mt * 30.44 * 864e5);
            return d;
        };
    const my = (d) => d.toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
    function signs(c) {
        const t = [
            c.u > 0
                ? `Operations used ${usd(c.u)}${c.pr < 0 ? `, loss ${usd(-c.pr)}` : `, profit ${usd(c.pr)}`}`
                : `${c.pr < 0 ? `Loss ${usd(-c.pr)}, ${-c.pr > 3 * Math.abs(c.u) ? "mostly without paying cash, as " : "though "}operations` : "Operations"} brought in ${usd(-c.u)}`,
            `${usd(c.cn)}${c.wi && c.wi[0] ? " with what came since" : ""}${c.mt == null ? "" : `, ${open(c) ? "how long it lasts isn't known" : (c.m < 0.95 ? "less than a month left today" : `${mon(c.m)} months left today`)}`}`,
            ((e) => (e >= 0 ? `Owns ${usd(e)} more than it owes` : `Owes ${usd(-e)} more than it owns`))(c.e + (c.wi ? c.wi[0] : 0)),
            `${usd(c.a + (c.wi ? c.wi[0] : 0))} of assets`,
            c.g == null ? "Counts can't be compared" : `${gr(c.g)} in a year${c.gb ? `, ${gr(c.gb)} the year before` : ""}`,
            `${c.f[3]} plan${c.f[3] === 1 ? "" : "s"} in 3 years, ${c.f[0] + c.f[1] + c.f[2] - c.bo} filing${c.f[0] + c.f[1] + c.f[2] - c.bo === 1 ? "" : "s"} on sales in a year, first versions too${c.bo ? `, ${c.bo} of bonds left out` : ""}`,
            c.pv ? `${c.pv} in a year${c.pv > 2 ? `, ${Math.min(c.pn[1], c.pv) || "none"} name${Math.min(c.pn[1], c.pv) === 1 ? "s" : ""} a sum` : ""}` : "None in a year",
            c.mo == null ? (c.ml ? `None in its data, though its notes name ${big(c.ml)}` : "No total in its report") : `${big(c.ml)} shares, ${pct(c.ad)} of today's`,
            c.rv ? "Yes, in two years" : "None in two years",
            c.dl ? "Yes, in a year" : "None in a year",
        ];
        const n = ["Losses", "Cash", "Debt", "Size", "Past Growth", "Sale Plans", "Private Sales", "Promised Shares", "Reverse Split", "Listing Notice"];
        return c.sg
            .map((p, i) => [p, n[i], t[i]])
            .sort((a, b) => b[0] - a[0])
            .map(([p, a, b]) => {
                const z = n.indexOf(a),
                    w = Math.min(Math.abs(p) / 2.2, 1) * 50;
                return `<div class="sg"><span><b>${Q("z" + z, a)}</b><small>${b}</small></span><span class="b"><i style="${p >= 0 ? "left:50%" : `right:50%`};width:${Math.max(w, 0.8)}%;background:${p >= 0 ? "var(--red)" : "var(--gr)"}"></i></span><em>${Math.exp(p) >= 10 ? Math.round(Math.exp(p)) : Math.exp(p) < 0.095 ? Math.exp(p).toFixed(2) : Math.exp(p).toFixed(1)}×</em></div>`;
            })
            .join("");
    }
    let plot = null;
    function chart(c) {
        const W = Math.max(300, $(".cht").clientWidth),
            P = 46,
            T0 = Date.parse(FIRST + "-01-01"),
            T1 = Date.parse(MADE),
            X = (d) => ((Date.parse(d) - T0) / (T1 - T0)) * (W - P),
            H = [74, 62, 62],
            G = 30;
        const h = c.h.filter((x) => Date.parse(x[0]) >= T0),
            q = c.hs.filter((x) => Date.parse(x[0]) >= T0),
            px = D.months.map((m, i) => [m < MADE ? m : MADE, c.x[i]]).filter((x) => x[1] != null && Date.parse(x[0]) >= T0);
        let y = 16,
            o = "";
        const tr = [];
        const strip = (name, a, f, hh, lo, hi, kind) => {
            const Y = (v) => y + hh - ((v - lo) / (hi - lo || 1)) * hh;
            o += `<text class="tt" x="0" y="${y - 5}">${name}</text>`;
            if (!a.length) {
                o += `<text x="0" y="${y + 20}">Nothing to show</text>`;
                y += hh + G;
                return;
            }
            if (kind === "c") {
                [
                    [0, 0.113, "--gr"],
                    [0.113, 0.353, "--am"],
                    [0.353, 0.53, "--or"],
                    [0.53, 1, "--red"],
                ].forEach(([l, u, k]) => {
                    const a = Math.min(u, hi);
                    if (a > l) o += `<rect x="0" width="${W - P}" y="${Y(a)}" height="${Y(l) - Y(a)}" fill="var(${k})" opacity=".12"/>`;
                });
            }
            if (kind === "b")
                a.forEach(([d, v], i) => {
                    const x = X(d),
                        n = i + 1 < a.length ? X(a[i + 1][0]) : W - P;
                    o += `<rect x="${x + 0.5}" width="${Math.max(n - x - 1.5, 1)}" y="${Y(v)}" height="${y + hh - Y(v)}" fill="var(--c-watch-mark)" opacity="${i && v / a[i - 1][1] >= 1.1 ? 1 : 0.5}"/>`;
                });
            else o += `<path fill="none" stroke="var(--ink)" stroke-width="1.8" d="${a.map(([d, v], i) => (i ? "L" : "M") + X(d).toFixed(1) + " " + Y(v).toFixed(1)).join("")}"/>`;
            if (kind === "c")
                a.forEach(([d, v, g]) => (o += `<circle cx="${X(d)}" cy="${Y(v)}" r="3.4" stroke="var(--ink)" stroke-width="1.3" fill="${g == null ? "var(--c-faded)" : g >= 1.25 ? "var(--red)" : "var(--surface)"}"/>`));
            o += `<line x1="0" x2="${W - P}" y1="${y + hh}" y2="${y + hh}" stroke="var(--c-faded)"/><text class="nv" x="${W - P + 7}" y="${Math.min(Y(a.at(-1)[1]) + 4, y + hh)}">${f(a.at(-1)[1])}</text>`;
            tr.push({ a, f, Y, y });
            y += hh + G;
        };
        strip("Chance", h, pct, H[0], 0, Math.max(0.6, ...h.map((x) => x[1])) * 1.06, "c");
        strip("Shares, Without Splits", q, big, H[1], 0, Math.max(...q.map((x) => x[1])), "b");
        strip("Price of One Share", px, (v) => "$" + sig(v), H[2], 0, Math.max(...px.map((x) => x[1])), "l");
        for (let z = FIRST; z <= +MADE.slice(0, 4); z++) o += `<text x="${X(z + "-01-01") + 2}" y="${y - 13}">${z}</text>`;
        $(".cht").innerHTML = `<svg height="${y - 8}" role="img" aria-label="Chance, shares and price since ${FIRST}">${o}<g class="cur"></g></svg>`;
        plot = { T0, T1, W, P, tr, X, y, c };
    }
    function hover(e) {
        if (!plot) return;
        const r = $(".cht").getBoundingClientRect(),
            x = Math.max(0, Math.min(e.clientX - r.left, plot.W - plot.P)),
            t = plot.T0 + (x / (plot.W - plot.P)) * (plot.T1 - plot.T0),
            iso = new Date(t).toISOString().slice(0, 10);
        let o = `<line x1="${x}" x2="${x}" y1="12" y2="${plot.y - G0}" stroke="var(--ink)" stroke-dasharray="2 3"/>`;
        plot.tr.forEach((s) => {
            const b = s.a.filter((z) => z[0] <= iso).pop() || s.a[0],
                lab = `${s.f(b[1])}, ${dt(b[0], 1)}${b.length > 2 ? (b[2] == null ? ", later not known yet" : `, a year later ${gr(b[2])} shares`) : ""}`;
            o += `<rect x="120" y="${s.y - 17}" width="${plot.W - 120}" height="15" fill="var(--surface)"/><text class="nv" x="${plot.W - plot.P}" y="${s.y - 5}" text-anchor="end">${lab}</text><circle cx="${plot.X(b[0])}" cy="${s.Y(b[1])}" r="4" fill="var(--ink)"/>`;
        });
        $(".cht .cur").innerHTML = o;
    }
    const G0 = 28;
    function slice(c) {
        const f = c.hs.find((x) => days(x[0], MADE) <= 1900) || c.hs[0],
            k = f[1] / c.hs.at(-1)[1];
        const i = D.months.findIndex((m) => m >= f[0]),
            p0 = c.x[i],
            pn = c.x.at(-1);
        if (c.hs.length < 3 || days(f[0], MADE) < 300) return `<h3>${Q("slice", "What Holders Kept")}</h3><p class="nt" style="font-size:13px">Its older share counts can't be compared with today's.</p>`;
        if (k >= 0.999)
            return `<h3>${Q("slice", "What Holders Kept")}</h3><p class="nt" style="font-size:13px">${k > 1.001 ? `There are fewer shares than on ${dt(f[0], 1)}, so the same shares are a ${Math.round((k - 1) * 100) || "slightly"}${Math.round((k - 1) * 100) ? "%" : ""} larger part of the company now.` : `There are as many shares as on ${dt(f[0], 1)}.`}</p>`;
        const a = (2.1 * Math.PI) / 3,
            pt = (t, r = 62) => [70 + r * Math.sin(t), 72 - r * Math.cos(t)].map((v) => v.toFixed(1)).join(" "),
            s = -a / 2,
            m = s + a * k,
            arc = (p, q) => `M70 72L${pt(p)}A62 62 0 0 1 ${pt(q)}Z`;
        const val = p0 && pn ? pn / p0 : null;
        return `<h3>${Q("slice", "What Holders Kept")} <small>since ${new Date(f[0] + "T12:00Z").toLocaleDateString("en-US", { month: "short", year: "numeric" })}</small></h3><div class="sl"><svg width="140" height="84" role="img" aria-label="${pct(k)} kept"><path d="${arc(s, m)}" fill="var(--c-watch-mark)"/><path d="${arc(m, a / 2)}" fill="color-mix(in srgb,var(--red) 12%,var(--surface))" stroke="var(--red)" stroke-dasharray="3 2"/></svg><dl><div><dt>Part of the company</dt><dd class="up">−${Math.round((1 - k) * 100)}%</dd></div>${val ? `<div><dt>Whole company's value</dt><dd>${gr(val / k)}</dd></div><div><dt>One share</dt><dd>${gr(val)}</dd></div>` : ""}</dl></div>`;
    }
    const FORM = (f, who) =>
        who === 1 ? [Q("hold", "Holders may sell"), f.startsWith("424") ? "424B" : f.slice(0, 3)] : f.startsWith("S-3") ? [Q("s3", "Plan to sell"), "S-3"] : f.startsWith("S-1") ? [Q("s1", "Sale registered"), "S-1"] : f.startsWith("424") ? [Q("b424", "Terms of a sale"), "424B"] : [Q("private", "Private sale"), "8-K"];
    const NEW = (c) => {
        const u = new Set();
        return [...c.si, ...c.sd.filter((x) => x[8] === "sale" && !x[9] && x[0] > (c.q0 || c.end)).map((x) => [x[0], x[1], "terms of a sale", x[4]]), ...c.sl.filter((x) => x[1][0] === "S" && x[0] > (c.q0 || c.end)).map((x) => [x[0], x[3], x[4] && c.d[x[3]] ? `<b>${esc(c.d[x[3]])}</b>` : x[2] ? `<b>Filed a plan to sell up to ${usd(x[2])}</b>` : "<b>Filed a plan to sell shares</b>"])]
            .map((x) => [x[0], x[1], x[2], c.sd.find((z) => z[1] === x[1])?.[4] || 0])
            .sort((a, b) => (a[0] === b[0] ? b[3] - a[3] : a[0] < b[0] ? 1 : -1))
            .map((x) => {
                const s = /^</.test(x[2]) ? null : x[2] === "agreement" && c.d[x[1]] ? null : c.sd.find((z) => z[8] === "sale" && z[1] === x[1]) || c.sd.find((z) => z[8] === "sale" && Math.abs(days(z[0], x[0])) <= 7);
                return s ? [s[0], s[1], "terms of a sale"] : x;
            })
            .filter((x) => !u.has(x[1]) && u.add(x[1]));
    };
    const CV = (c) => (c.cnt > c.now * 1.01 ? `, ${big(c.cnt)} in its value` : "");
    const PAST = (c, usual, better) => {
        const points = Math.round((c.dp || 0) * 100),
            size = c.l === 3 && D.test.size[c.a < 5e7 ? 0 : c.a < 2.5e8 ? 1 : c.a < 1e9 ? 2 : 3],
            cells = [
                moved(c) &&
                    (c.wi[0] || c.wi[1] || c.wi[4]
                        ? ["At Its Last Report", pct(c.pr0), "before what came since"]
                        : c.bo
                          ? ["If Bonds Counted", pct(c.pr0), `its ${c.bo === 1 ? "sale" : `${c.bo} sales`} of bonds added no shares`]
                          : ["Before the Merger of Shares", pct(c.pr0), "at its last report"]),
                c.dp != null && ["3 Months Ago", pct(c.p - c.dp), points ? `${points > 0 ? "+" : "−"}${Math.abs(points)} points since${whyd(c) ? ", " + whyd(c) : ""}` : "the same"],
                ["Average", pct(usual), `riskier than ${Math.min(99, Math.round((better / OF) * 100))}% of companies`],
                size && ["Very High Was Right", size[5] < 30 ? "Too few" : `${Math.round(size[4] * 100)} of 100`, size[5] < 100 ? `at this size, but only ${size[5]} cases` : "at companies of this size"],
            ].filter(Boolean);
        return `<dl class="past">${cells.map(([name, value, note]) => `<div><dt>${name}</dt><dd><b>${value}</b><small>${note}</small></dd></div>`).join("")}</dl>`;
    };
    const KINDS = (c) => {
        const [most] = c.pm ? Object.entries(c.pm[0]).sort((a, b) => b[1] - a[1]) : [];
        return most ? `, ${Object.keys(c.pm[0]).length > 1 ? `${big(most[1] * c.kk)} of them` : "all"} ${{ awards: "stock awards", convertible: "from notes or preferred stock", notes: "from notes", preferred: "from preferred stock", others: "other" }[most[0]] || most[0]}` : "";
    };
    const PL = (c) => {
        const d = c.os,
            n = d && c.px && c.l ? d / c.px : 0;
        return n > 0.05 * c.cnt && n < 50 * c.cnt ? `. Plans: about ${big(n)}` : "";
    };
    const sum = (c) => {
        if (!c.l) return "";
        const n = c.sd.filter((x) => x[4] && !x[9]).length,
            a =
                c.u > 0
                    ? open(c)
                        ? `It uses ${usd(useOf(c))} a year, and by our estimate the cash of its report alone would be gone by now. It may have unused credit, securities or newer money, so how long its cash lasts isn't known`
                        : `It uses ${usd(useOf(c))} a year and has cash for ${c.m < 0.95 ? "less than a month" : `about ${mon(c.m)} months`}`
                    : c.gap ? `Its operations bring in ${usd(-c.u)} a year, but it spends ${usd(c.k)} on equipment. The other ${usd(c.gap)} must come from its cash, loans or new shares` : "Its operations bring in cash";
        const b = n ? `It sold shares or notes ${c.uq > 1e6 || c.un ? "at least " : ""}${n === 1 ? "once" : n === 2 ? "twice" : n + " times"} in a year${c.rd ? ` for ${usd(c.rd)}` : ""}${more(c) ? `. Its cash flow statement and later filings together show ${usd(c.ra)}` : ""}` : c.ra > 0.05 * (c.v || 1e99) && !c.rx ? `It raised ${usd(c.ra)} in a year` : "",
            d = c.u > 0 && c.l < 2 && c.m != null && c.m < 6 && !open(c) ? `Its chance is still only ${pct(c.p)}, as companies with ${usd(c.a)} of assets mostly found money without 25% more shares: by loans, sales of parts or smaller sales of shares` : "",
            e = c.db && !c.old ? "Its own report doubts that it can go on" : c.fs && c.fv > 0.1 ? `It filed to sell up to ${usd(c.fs)}` : "";
        return `<p class="sum">${[a, b, e, d].filter(Boolean).join(". ")}.</p>`;
    };
    // what everybody sees of a company: its rating, and what a free account adds
    function shut(c) {
        const inl = mine.includes(c.t);
        $(".mid").innerHTML = `<div class="hd">${logo(c)}<div><h2><a href="${SITE}/stock/${encodeURIComponent(c.t)}" title="Its stock page">${esc(c.n)}</a></h2><p>${c.t} · ${esc(c.i)} · ${usd(c.v)}</p></div><div class="ac"><button class="bt" data-star aria-pressed="${inl}">${inl ? "★ Listed" : "☆ Add"}</button></div></div>
<div class="ver"><span class="big ${c.mg ? "old" : `c${c.l}`}">${pct(c.p)}<small>${c.mg ? "Before Its Merger" : NAMES[c.l]}</small></span><span class="tx"><b>${Q("chance", "Estimated chance of 25%+ more shares within 12 months")}</b><span class="own1">It is not the chance that the price falls. ${c.m == null ? "Its operations bring in cash." : open(c) ? "How long its cash lasts isn't known." : `Its reported cash lasts about ${c.m < 0.95 ? "a month or less" : `${mon(c.m)} months`}.`}</span></span></div>
${join(`Why ${esc(c.n)} Has This Rating`, "See its sales of new shares, warrants and notes, cash, what pushes the chance up or down, and every filing behind it.")}
<p class="nt">Want to look first? <button class="lk" data-go="${START.example}">Open ${esc(by[START.example].n)}</button>, our example with everything in it.</p>`;
        $(".rt").innerHTML = "";
        $(".bk b") && ($(".bk b").innerHTML = `${c.t}${c.mg ? "" : ` <i class="dot l${c.l}"></i>${pct(c.p)}`}`);
    }
    // the three figures that stay in view: cash, the newest sale and what can still come
    const first3 = (c, k) => {
        const x = c.sd.find((x) => x[4] && !x[9]);
        return [
            k[0],
            x ? ["Newest Sale", usd(x[4]), `${{ notes: "notes", preferred: "preferred stock" }[x[8]] || (x[2] ? `${big(x[2])} shares` : "shares")}${x[3] ? ` at $${x[3].toFixed(x[3] < 1 ? 3 : 2)}` : ""}, ${when(x[0])}`, link(c, x[1])] : c.dr ? ["Newest Sale", usd(c.dr[1]), "at the market, by its newest report", src(c)] : ["Newest Sale", "None", "with clear terms in a year", null],
            k[5],
        ];
    };
    const pushed = (c) => {
        const i = c.sg.indexOf(Math.max(...c.sg));
        return c.sg[i] > 0.1 ? `mostly ${["losses", "cash", "debt", "its size", "past growth", "sale plans", "private sales", "promised shares", "its reverse split", "a listing notice"][i]}` : "";
    };
    const right2 = (c) => {
        const n = (x, one, many) => (x ? `${x} ${x === 1 ? one : many}` : "none");
        const say = [
            [/^Cash Runway/, "cash", "", true],
            [/^What Can Still/, "rights", c.ml ? `${big(c.ml)} shares` : ""],
            [/^Raised in/, "raised", c.ra ? usd(c.ra) : "", true],
            [/^Sold at/, "market", ""],
            [/^New Shares Without/, "given", ""],
            [/^What If/, "what", "", innerWidth < 900],
            [/^What Would/, "would", "", innerWidth < 900],
            [/^Filings on/, "filings", ""],
        ];
        root.querySelectorAll(".rt > section").forEach((el) => {
            const h = el.querySelector(":scope > h3")?.textContent || "",
                x = say.find((x) => x[0].test(h));
            x ? fold(el, x[1], x[2], x[3]) : fold(el, h.slice(0, 12));
        });
    };
    // What each sale changed for somebody who owned 1% before it and bought none, and how long its money lasts at the pace of the last year
    const changed = (c) => {
        const a = c.sd.filter((x) => x[4] && !x[9]).slice(0, 5),
            month = useOf(c) / 12;
        if (!a.length) return '<p class="nt">No sale with clear terms in the last year.</p>';
        return `<table class="sal"><thead><tr><th>Sale</th><th>Raised</th><th>New Shares</th><th>1% Became</th><th>Cash It Bought</th></tr></thead><tbody>${a
            .map((x) => `<tr><td><a target="_blank" rel="noopener" href="${link(c, x[1])}">${when(x[0])}</a></td><td>${usd(x[4])}</td><td>${x[2] ? big(x[2]) : "Not named"}${x[2] && ["notes", "preferred"].includes(x[8]) ? "<small>if they turn into shares</small>" : ""}</td><td>${x[2] && x[12] ? `${(1 / (1 + x[2] / x[12])).toFixed(2)}%` : "–"}</td><td>${month > 0 ? (x[4] / month >= 60 ? "over 5 years" : `${mon(x[4] / month)} months`) : "It makes cash"}</td></tr>`)
            .join("")}</tbody></table><p class="nt">1% became: what somebody who owned 1% before the sale and bought nothing had after it, by the share count of its last report before the sale. Warrants sold along aren't in it. Cash it bought: the money divided by what it used a month in the last year.</p>`;
    };
    function report(c) {
        const { all, rest } = held(c),
            page = (n) => `<footer>BullArrow · bullarrow.com/share-dilution-risk · Calculated ${dt(MADE, 1)} · Page ${n} of 2</footer>`,
            x = c.sd.find((x) => x[4] && !x[9]),
            line = (a, b) => `<div><dt>${a}</dt><dd>${b}</dd></div>`,
            now = Math.max(0, c.cn - (useOf(c) * days(c.end, MADE)) / 365),
            atm = (c.am || []).filter((x) => days(x[0], MADE) <= 370).reduce((a, x) => a + (x[1] ? x[2] || 0 : 0), 0),
            need = (n) => ((lacks) => (lacks > 0 ? usd(lacks) + (open(c) ? ", if nothing came in" : "") : "None, cash is enough"))((useOf(c) * n) / 12 - now),
            last = [c.sl[0]?.[0], c.si[0]?.[0]].filter(Boolean).sort().at(-1),
            words = [c.la ? `The company itself says: ${c.la[0].startsWith("not ") ? "not enough " : enough(c).toLowerCase()}<b>${esc(c.la[0].replace(/^not /, ""))}</b>.` : "", c.db && !c.old ? "<b>Its own report doubts that it can go on.</b>" : "", c.lk > 0.05 * c.c && c.lk > 1e6 ? `Not counted: ${usd(c.lk)} of restricted cash, pledged or set aside for something.` : ""].filter(Boolean).join(" ");
        const files = [[c.end, `Newest report, for the period to ${dt(c.end, 1)}`, src(c)], ...c.sd.slice(0, 5).map((x) => [x[0], `Sale of ${when(x[0])}`, link(c, x[1])]), ...c.sl.slice(0, 6).map((x) => [x[0], `Filing ${x[1]} on new shares`, link(c, x[3])])].filter((x, i, a) => a.findIndex((y) => y[2] === x[2]) === i).slice(0, 7);
        $(".rep")?.remove();
        app.insertAdjacentHTML(
            "beforeend",
            `<div class="rep"><div class="rbar"><button class="lk" data-unreport>← Back to ${esc(c.n)}</button><button class="bt" data-print>Print or Save as PDF</button></div>
<article><header><b>BullArrow</b><span>Share Dilution Report</span></header>
<h1>${esc(c.n)} <small>${c.t} · ${esc(c.i)}</small></h1>
<div class="ver"><span class="big c${c.l}">${pct(c.p)}<small>${NAMES[c.l]}</small></span><span class="tx"><b>Estimated chance of 25% or more new shares within 12 months</b><span class="own1">All companies on average: ${pct(D.usual)}. It is not the chance that the price falls.</span></span></div>${sum(c)}
<div class="rtwo"><section><h3>Cash</h3>${c.u > 0 && c.m != null ? bridge(c, now) : `<p class="nt">Its operations bring in cash. It had ${usd(c.c)} on ${when(c.end)}.</p>`}${words ? `<p class="nt" style="color:var(--ink)">${words}</p>` : ""}</section>
<section><h3>At a Glance</h3><dl class="own">${line("Cash runway", c.m == null ? "Makes cash" : open(c) ? "Not known" : c.m < 0.95 ? "Under a month" : `${mon(c.m)} months`)}${line("Cash burn in a year", c.u > 0 ? usd(useOf(c)) : "None")}${line("Shares, 1 year", gr(c.g))}${line("Shares, 2 years", gr(c.g2))}${line("Raised in a year", c.ra ? usd(c.ra) : "–")}${line("Filed to sell in a year", c.fs ? usd(c.fs) : c.pl ? "Not named" : "None")}${c.os ? line("Can still sell on its plans", `${usd(c.os)}${c.v ? `, ${pct(c.os / c.v)} of its value` : ""}`) : ""}${atm > 0 ? line("Sold at the market, 1 year", usd(atm)) : ""}${useOf(c) && c.m != null ? line("Money needed, 6 months", need(6)) + line("Money needed, 12 months", need(12)) : ""}${last ? line("Newest filing on shares", when(last)) : ""}${line("Potential shares", c.ad ? `+${c.ad >= 10 ? "10×" : pct(c.ad)}` : "None named")}</dl></section></div>
<section><h3>What Each Sale Changed</h3>${changed(c)}${quiet(c)}</section>${page(1)}</article>
<article><section><h3>What Can Still Turn Into Shares</h3>${
                all.length || rest.length
                    ? `<table class="sal"><thead><tr><th>Warrant or Note</th><th>Shares</th><th>Price</th><th>Until</th></tr></thead><tbody>${all
                          .slice(0, 5)
                          .map((x) => `<tr><td>${esc(x[1] || KIND[x[0]])}</td><td>${big(x[2])}</td><td>${x[3] == null ? "–" : x[3] < 0.05 ? "Almost nothing" : dollars(x[3])}</td><td>${x[4] ? (x[4].length === 4 ? `about ${x[4]}` : my(new Date(x[4] + "T12:00Z"))) : "–"}</td></tr>`)
                          .join("")}${all.length > 5 ? `<tr><td>${all.length - 5} smaller</td><td>${big(all.slice(5).reduce((a, x) => a + x[2], 0))}</td><td>–</td><td>–</td></tr>` : ""}${rest.length > 2 ? `<tr><td>${rest.map(([k]) => KIND[k].split(" that ")[0]).join(", ").replace(/, (?=[A-Z])/g, ", ")}, without a price</td><td>${big(rest.reduce((a, x) => a + x[1], 0))}</td><td>–</td><td>–</td></tr>` : rest.map(([k, v]) => `<tr><td>${KIND[k]}, as one sum</td><td>${big(v)}</td><td>–</td><td>–</td></tr>`).join("")}</tbody></table>`
                    : '<p class="nt">Its reports name none.</p>'
            }</section>
<section><h3>What Pushes the Chance</h3><div class="rsg">${signs(c)}</div></section>
<section><h3>How Right These Ratings Were</h3><p class="nt">In our test, ${Math.round(D.record.levels[c.l].share * 100)} of 100 ratings of “${NAMES[c.l]}” from 2017 to 2025 were followed by 25% or more new shares within a year. ${Math.round((D.test.levels[c.l].gone + D.test.levels[c.l].unclear) * 100)}% of them have no result and aren't counted. The test was made in 2026, so none of these ratings was published at the time. Ratings saved before their result exist since December 31, 2026.</p></section>
<section><h3>Sources</h3><ol class="rsrc">${files.map((x) => `<li>${when(x[0])}: <a target="_blank" rel="noopener" href="${x[2]}">${esc(x[1])}</a><small>${x[2].replace(/^https:\/\/www\./, "")}</small></li>`).join("")}</ol></section>
<p class="nt">Estimates from filings with the SEC up to ${when(NEWEST)}. They can be late or wrong. For information only, not advice to buy, sell or hold anything.</p>${page(2)}</article></div>`,
        );
        app.classList.add("reporting");
        scrollTo(0, 0);
    }
    async function company() {
        app.classList.toggle("home", !!S.home);
        if (S.home) {
            app.classList.remove("shut");
            $(".mid").innerHTML = owned();
            $(".rt").innerHTML = "";
            return;
        }
        const c = by[S.t];
        app.classList.toggle("shut", !mayRead(c));
        if (!mayRead(c)) return shut(c);
        if (!c.full) {
            const slow = setTimeout(() => {
                $(".mid").innerHTML = `<p class="empty">Opening ${esc(c.n)}…</p>`;
                $(".rt").innerHTML = "";
            }, 250);
            try {
                await full(c);
            } catch (error) {
                if (S.t === c.t) lost(error, $(".mid"));
                return;
            } finally {
                clearTimeout(slow);
            }
            if (S.t !== c.t || !$(".mid")) return;
        }
        const l = c.l,
            better = c.better,
            av = D.usual,
            inl = mine.includes(c.t),
            sim = c.alike;
        const k = [
            [
                Q("months", "Cash Runway"),
                c.m == null ? "Makes cash" : open(c) ? "Not known" : `<span class="${c.m < 6 ? "up" : ""}">${c.m > 0 && c.m < 0.95 ? "&lt; 1 month" : mon(c.m) + (c.m <= 0 ? "" : c.m < 0.95 ? " month" : " months")}</span>`,
                c.wi && c.wi[0]
                    ? `${usd(c.c)} on ${when(c.end)}, ${usd(Math.abs(c.wi[0]))} ${c.wi[0] > 0 ? "since" : "paid since"}${c.uq > 1e6 ? `, maybe ${usd(c.uq)} more` : ""}`
                    : c.uq > 1e6
                      ? `${usd(c.c)} on ${when(c.end)}. <em class="up">Maybe ${usd(c.uq)} more</em>`
                      : stale(c)
                        ? `${usd(c.c)} on ${when(c.end)}. <em class="up">More may have come since</em>`
                        : `${usd(c.c)} on ${when(c.end)}`,
                src(c),
            ],
            [Q("used", "Cash Burn"), c.u > 0 ? usd(useOf(c)) : c.gap ? usd(c.gap) : "None", c.u > 0 ? (c.k ? `in a year, ${usd(c.k)} for equipment` : "in a year. No equipment named") : c.gap ? `in a year, ${usd(c.k)} for equipment less ${usd(-c.u)} that came in` : `Brought in ${usd(-c.u)}`, src(c)],
            [
                Q("shares", "Shares, 1Y"),
                gr(c.g),
                c.av
                    ? "by its average counts"
                    : c.sp.length
                      ? `${big(c.now)} after the split${CV(c)}`
                      : c.wi && c.wi[1]
                        ? `${big(c.s * c.kk)} in its report, ${big(c.wi[1])} since${CV(c)}`
                        : `${big(c.s)}${c.q[0] ? ` on ${when(c.q[0][0])}` : ""}${CV(c)}`,
                src(c),
            ],
            ["2 Years", gr(c.g2), c.gb ? `${gr(c.gb)} the year before` : "Not comparable", ((x) => (x ? `${SEC}${c.cik}/${x[2]}` : src(c)))(c.q.find((x) => x[2] && days(x[0], MADE) > 640)) ],
            [
                Q("filed", "Filed to Sell"),
                c.fs ? usd(c.fs) : c.at ? usd(c.at[0]) : c.pl ? '<span style="font-size:14px">Not named</span>' : "Nothing",
                c.fs && c.v
                    ? `${c.fv >= 10 ? "over 10×" : pct(c.fv)} of its value${c.os < c.fs * 0.9 ? (c.os ? `, ${usd(c.os)} of it not sold yet` : c.sold1 ? ", all of it sold" : "") : ""}`
                    : c.at
                      ? `left of a plan, ${when(c.end)}`
                      : "in a year",
                ((x) => (x ? link(c, x[3]) : null))(c.sl.filter((x) => x[1][0] !== "8").sort((a, b) => (b[2] || 0) - (a[2] || 0))[0]),
            ],
            [
                Q("more", "Potential Shares"),
                c.ad == null ? "–" : !c.ml ? "None" : "+" + (c.ad >= 10 ? "10×" : pct(c.ad)),
                !c.ml ? (c.ad == null ? "No total in its report" : "Its data name none") + PL(c) : `${c.pm?.[1] ? "At least " : ""}${big(c.ml)} shares${KINDS(c)}${c.nw || c.aw ? ", newer warrants too" : ""}${c.di > 0.02 * c.ml ? `, ${big(c.di)} ${c.di < c.ml ? "more " : ""}that its result per share already counts` : ""}${PL(c)}`,
                src(c),
            ],
        ];
        const tile = ([n, v, s, h]) => `<div><small>${n}</small>${h ? `<a target="_blank" rel="noopener" href="${h}" title="${h === src(c) ? `Open its newest report, for the period to ${dt(c.end, 1)}` : "Open the SEC filing"}"><b>${v}</b></a>` : `<b>${v}</b>`}<small>${s}</small></div>`;
        $(".mid").innerHTML =
            `${watched().length ? '<button class="lk toown" data-home>← Your Companies</button>' : ""}<div class="hd">${logo(c)}<div><h2><a href="${SITE}/stock/${encodeURIComponent(c.t)}" title="Its stock page">${esc(c.n)}</a></h2><p>${c.t} · ${esc(c.i)} · ${usd(c.v)}${c.px ? ` · $${c.px.toLocaleString("en-US", { minimumFractionDigits: 2 })} on ${when(D.priced)}` : " · price unclear after its merger of shares"}</p></div><div class="ac"><button class="bt" data-star aria-pressed="${inl}">${inl ? "★ Listed" : "☆ Add"}</button><button class="bt" data-cmp aria-pressed="${S.cmp.includes(c.t)}">${S.cmp.includes(c.t) ? "✓ Compare" : "+ Compare"}</button><button class="bt" data-one title="With a free account, 5 a month" aria-label="Download ${c.t}">↓ Excel</button><button class="bt" data-report title="Two pages to print or save as a PDF">Report</button></div></div>
 <div class="ver"><span class="big ${c.mg ? "old" : `c${l}`}">${pct(c.p)}<small>${c.mg ? "Before Its Merger" : NAMES[l]}</small></span><span class="tx"><b>${Q("chance", "Estimated chance of 25%+ more shares within 12 months")}</b><span class="own1">${c.l ? "After 25% more shares an owner's part is 80% of what it was. That is not the same as losing money." : "New shares rarely come in large numbers at companies like this."}</span></span></div>
 ${c.mg ? `<div class="warn mg"><b>It finished a merger on ${when(c.mg[0])}</b><span>Someone else controls the company now. Its figures and the ${pct(c.p)} on this page are those of the company before the merger, until its next quarterly report. <a target="_blank" rel="noopener" href="${link(c, c.mg[1])}">Read It ↗</a></span></div>` : ""}${sum(c)}${c.nt ? `<p class="sum">${esc(c.nt)}</p>` : ""}${
     NEW(c).length || c.sp.length || c.uq > 1e6
         ? `<div class="warn"><b>${Q("later", "Latest Financing and Filings")}</b>${c.sp.map((x) => `<span>${when(x[0])}: ${x[1] < 1 ? `${sig(1 / x[1])} shares merged into 1` : `1 share split into ${sig(x[1])}`}. Now about ${big(c.now)} shares.</span>`).join("")}${NEW(
               c,
           )
               .slice(0, 3)
               .map((x) => {
                   const d = c.d[x[1]];
                   return `<span>${when(x[0])}: ${d ? `<b>${esc(d)}</b>` : { agreement: "material agreement", "private sale": "private sale of shares", "terms of a sale": "terms of a public sale" }[x[2]] || x[2]}. <a target="_blank" rel="noopener" href="${link(c, x[1])}">Read It ↗</a></span>`;
               })
               .join(
                   "",
               )}${NEW(c).length > 3 ? `<span class="mu">and ${NEW(c).length - 3} more below</span>` : ""}${c.wi && (c.wi[0] || c.wi[1] || c.wi[4]) ? `<span class="with">All figures here count it: ${c.wi[0] ? `<b>${usd(Math.abs(c.wi[0]))}</b> ${c.wi[0] > 0 ? "more" : "less"} cash` : ""}${c.wi[0] && c.wi[1] ? " and " : ""}${c.wi[1] ? `<b>${big(c.wi[1])}</b> more shares` : ""}${c.wi[4] ? `${c.wi[0] || c.wi[1] ? " and " : ""}warrants for <b>${big(c.wi[4])}</b>` : ""}${c.u > 0 && c.wi[0] && mon(c.m) !== mon(Math.max(0, c.m0 - days(c.end, MADE) / 30.44)) ? `, cash for <b>${c.m < 0.95 ? "under a month" : `about ${mon(c.m)} months`}</b> instead of ${String(mon(Math.max(0, c.m0 - days(c.end, MADE) / 30.44))).toLowerCase()}` : ""}${moved(c) ? `, chance <b>${pct(c.p)}</b> instead of ${pct(c.pr0)}` : ", the chance stays the same"}.</span>` : ""}${c.uq > 1e6 ? `<span class="with">Not counted: about <b>${usd(c.uq)}</b> from a sale near or after the report, as its filing doesn't say clearly enough what arrived and when.</span>` : ""}</div>`
         : ""
 }
 <div class="kp three">${first3(c, k).map(tile).join("")}</div>
 <section class="fo"><h3>All Key Figures</h3>${PAST(c, av, better)}<div class="kp">${k.map(tile).join("")}</div></section>
 <section class="fo"><h3>Since ${FIRST}</h3><p class="nt">Red dot: 25%+ more shares followed within a year. White: no. Grey: not known yet.</p><div class="cht"></div></section>
 <section class="fo"><h3>${Q("odds", "What Pushes the Chance")}</h3><p class="nt">Times the odds of a usual company.</p><div style="margin-top:6px">${signs(c)}</div>${c.pv >= 10 && c.a >= 2.5e8 ? '<p class="nt" style="color:var(--ink)">So many private sales count a lot here, also small ones. At companies this large we have too few past cases to know if that is right.</p>' : ""}<p class="nt">A usual company starts at ${(100 / (1 + Math.exp(-D.base))).toFixed(1)}%. These ten, multiplied, give ${pct(Math.min(0.99, 1 / (1 + Math.exp(-D.base - c.sg.reduce((a, x) => a + x, 0)))))}${c.p > 0.945 ? " or nearly so" : ""}. Corrected with what really happened to such ratings: ${pct(c.p)}.</p></section>
 <section class="fo sli">${slice(c)}</section>
 <section class="fo"><h3>Most Alike</h3><p class="nt">In ${esc(c.i)}, by size, cash and use.</p><table class="rows" style="margin-top:4px"><tbody>${sim
     .slice(0, 5)
     .map((x) => `<tr data-t="${x.t}"><td style="padding-left:0">${who(x)}</td><td style="padding-right:0">${ch(x)}</td></tr>`)
     .join("")}</tbody></table><button class="lk" data-simcmp style="margin-top:8px;min-height:32px">Compare With These</button></section>`;
        {
            const [all, hist, push, kept3, like] = root.querySelectorAll(".mid .fo");
            fold(all, "figures", "past ratings, use of cash, share count");
            fold(hist, "history", "chance, shares and price", innerWidth >= 900);
            fold(push, "pushes", pushed(c));
            fold(kept3, "kept");
            fold(like, "alike", sim.slice(0, 3).map((x) => x.t).join(", "));
        }
        right(c);
        right2(c);
        chart(c);
        $(".cht").onpointermove = hover;
        $(".cht").onpointerleave = () => {
            $(".cht .cur").innerHTML = "";
        };
        $(".bk b") && ($(".bk b").innerHTML = `${c.t}${c.mg ? "" : ` <i class="dot l${c.l}"></i>${pct(c.p)}`}`);
    }
    const rest = (c) => {
        if (c.av || !(c.g > 1.1)) return "";
        const b = c.now / c.g,
            up = c.now - b,
            sold = (c.am || []).filter((x) => days(x[0], MADE) < 400).reduce((a, x) => a + (x[1] || 0), 0),
            nm = Math.max(sold, c.dr ? c.dr[0] * c.kk : 0) + c.sd.reduce((a, x) => a + (x[9] || ["notes", "preferred"].includes(x[8]) ? 0 : x[2] || 0), 0);
        return up - nm > 0.1 * b
            ? `<p class="nt" style="color:var(--ink)">It has about <b>${big(up)}</b> more shares than a year ago. ${nm ? `Sales with clear terms explain about ${big(Math.min(nm, up))}.` : "No filing of the past year names a sale for money with clear terms."} The rest can be ${c.dr || sold ? "" : "sales at the market, "}used warrants, notes turned into shares, deals or pay for staff.</p>`
            : "";
    };
    // its cash flow statement counts sales that no filing of their own names, such as those at the market, and covers other days
    const more = (c) => c.ra && c.rd && !c.rx && c.ra > 1.15 * c.rd;
    const WAYS = { shares: "shares", warrants: "warrants", notes: "notes that can turn into shares", preferred: "preferred stock" };
    const came = (c) => {
        // what the cash flow statement and the newest report say on money from new shares
        if (!c.rs) return "";
        const [f, n] = c.rs,
            from = n > 350 ? `in the year to ${when(c.end)}` : `from ${when(new Date(Date.parse(c.end) - n * 864e5).toISOString().slice(0, 10))} to ${when(c.end)}`,
            since = Math.max(0, c.wi?.[0] || 0);
        const a = Object.keys(WAYS).filter((k) => f[k]);
        return `<p class="nt" style="color:var(--ink)"><b>${usd(c.rf)}</b> ${c.rx ? `from all financing ${from}, loans too, less what it paid back. ${a.length ? "Only part of it has a usual name" : "Its sales have no usual name"} in the data of its report` : `${from}, by its cash flow statement: ${a.map((k) => `${WAYS[k]} ${usd(f[k])}`).join(", ")}`}.${since ? ` Since then <b>${usd(since)}</b>.` : ""}${c.rq ? " But its share count hardly rose. It can be a sale of shares in a part of the company, shares bought back, or a wrong entry, so we don't count it." : ""}</p>`;
    };
    // what was sold of the newest plan, where the report only names what is left of it: [dollars, the plan]
    const spentOf = (c) => {
        const plan = c.at && c.sl.find((x) => x[1][0] === "4" && x[5] === "bit by bit");
        return plan && plan[2] && plan[0] <= c.end && plan[2] - c.at[0] > 0.01 * plan[2] ? [plan[2] - c.at[0], plan[2]] : null;
    };
    const drip = (c) =>
        c.am?.some((x) => x[1]) // the table by quarter has it
            ? c.lf
                ? `<p class="nt" style="color:var(--ink)"><b>${Q("room", "At the market")}</b>: it can still sell about <b>${usd(c.lf)}</b>. What it sold stands below, by quarter.</p>`
                : ""
            : c.dr || c.lf
            ? `<p class="nt" style="color:var(--ink)"><b>${Q("room", "At the market")}</b>: ${c.dr ? `${big(c.dr[0] * c.kk)} shares for <b>${usd(c.dr[1])}</b> in ${c.dr[2] === 12 ? "the year" : `${{ 3: "three", 6: "six", 9: "nine" }[c.dr[2]]} months`} to ${when(c.end)}, about $${(c.dr[1] / c.dr[0] / c.kk).toFixed(2)} each${c.rs?.[0]?.shares > 1.3 * c.dr[1] ? ", under one of its plans" : ""}` : spentOf(c) ? `about <b>${usd(spentOf(c)[0])}</b> of its ${usd(spentOf(c)[1])} plan is used, by what its newest report says is left` : "no sale named in its newest report"}.${c.lf ? ` It can still sell about <b>${usd(c.lf)}</b>.` : ""}${c.dr ? ` <a target="_blank" rel="noopener" href="${src(c)}" title="${esc(c.qd || "")}">Report ↗</a>` : ""}</p>`
            : "";
    // what was sold at the market in each quarter that its reports tell of
    const market = (c) => {
        const a = (c.am || []).slice(0, 8);
        if (!a.some((x) => x[1])) return "";
        const sum = a.reduce((t, x) => [t[0] + x[1], t[1] + x[2]], [0, 0]),
            cost = (n, v) => (n ? "$" + (v / n < 1 ? (v / n).toFixed(3) : (v / n).toFixed(2)) : "–");
        // the newest report names no quarter of its own, only the business year so far: KYTX in September 2026
        const so = c.dr && a[0][0] < c.end ? [c.dr[0] * c.kk, c.dr[1]] : null,
            first = so ? `<tr><td><a target="_blank" rel="noopener" href="${src(c)}">${{ 3: "Three months", 6: "Six months", 9: "Nine months", 12: "Year" }[c.dr[2]]} to ${when(c.end)}</a><small>in all</small></td><td>${big(so[0])}</td><td>${cost(...so)}</td><td>${usd(so[1])}</td><td>${c.cnt ? `+${((so[0] / c.cnt) * 100).toFixed(1)}%` : "–"}</td></tr>` : "";
        return `<section><h3>${Q("room", "Sold at the Market")} <small>by quarter</small></h3><table class="sal"><thead><tr><th>Quarter to</th><th>Shares</th><th>Avg. Price</th><th>Raised</th><th title="Of all shares there are today">Of Shares</th></tr></thead><tbody>${first}${a
            .map((x) => `<tr><td><a target="_blank" rel="noopener" href="${link(c, x[4])}">${when(x[0])}</a>${x[3] && x[1] ? "<small>worked out</small>" : ""}</td><td>${x[1] ? big(x[1]) : "None"}</td><td>${cost(x[1], x[2])}</td><td>${x[1] ? usd(x[2]) : "–"}</td><td>${x[1] && c.cnt ? `+${((x[1] / c.cnt) * 100).toFixed(1)}%` : "–"}</td></tr>`)
            .join("")}${a.filter((x) => x[1]).length > 1 ? `<tr class="sumr"><td><b>${so ? "Quarters together" : "Together"}</b></td><td><b>${big(sum[0])}</b></td><td><b>${cost(...sum)}</b></td><td><b>${usd(sum[1])}</b></td><td><b>+${((sum[0] / c.cnt) * 100).toFixed(1)}%</b></td></tr>` : ""}</tbody></table><p class="nt">Only quarters that its reports name are shown. Adjusted for splits. Raised is before or after costs, as each report says it.${a.some((x) => x[3] && x[1]) ? " “Worked out” is the difference between the sums of two reports." : ""}</p></section>`;
    };
    const quiet = (c) => {
        const x = c.sd.find((x) => x[10] && days(x[0], MADE) < x[10]);
        return x ? `<p class="nt" style="color:var(--ink)">With its sale of ${when(x[0])} it promised not to sell more for ${x[10]} days, so until about <b>${when(new Date(Date.parse(x[0]) + x[10] * 864e5).toISOString().slice(0, 10))}</b>. Such promises have exceptions, and the banks can lift them.</p>` : "";
    };
    // What the runway leaves out
    const borrowed = (c) => {
        const sold = new Set(c.sd.map((x) => x[1])),
            a = (c.ln || []).filter((x) => !sold.has(x[1])).slice(0, 4);
        return `<p class="nt">Only cash is counted. Unused credit lines${a.length ? "" : " and loans since its report"} aren't in it, so a company that can borrow may last longer.${a.length ? ` <b style="color:var(--ink)">New or larger debt since its report</b>: ${a.map((x) => `<a target="_blank" rel="noopener" href="${link(c, x[1])}">${when(x[0])}</a>`).join(", ")}. That money isn't counted either.` : ""}</p>${c.pr > 0 && c.u > 0 && c.l < 2 && c.v > 1e8 ? `<p class="nt" style="color:var(--ink)">It made a <b>profit of ${usd(c.pr)}</b> in the same year, so losses didn't use up this cash. It often goes into goods in stock and bills that customers haven't paid yet, and such companies usually borrow before they sell shares.</p>` : ""}`;
    };
    // Today's cash line by line, so that anybody can add it up
    const bridge = (c, now) => {
        const came = c.wi ? c.wi[0] : 0,
            named = c.sd.filter((x) => x[7] && x[4]),
            lines = came && Math.abs(named.reduce((a, x) => a + x[4], 0) / came - 1) < 0.01 ? named.map((x) => [`Sale of ${when(x[0])}${x[5] ? ", net" : ", before costs"}`, x[4], link(c, x[1])]) : came ? [["Came in since, as filings say", came, null]] : [],
            used = (useOf(c) * days(c.end, MADE)) / 365,
            row = (name, sum, to, cls = "") => `<tr${cls}><td>${to ? `<a target="_blank" rel="noopener" href="${to}">${name}</a>` : name}</td><td>${sum}</td></tr>`;
        return `<table class="sal brg"><tbody>${row(`Reported cash, ${when(c.end)}`, usd(c.c), src(c))}${lines.map(([n, v, to]) => row(n, (v < 0 ? "−" : "+") + usd(Math.abs(v)), to)).join("")}${row(`Used since, our estimate for ${Math.round(days(c.end, MADE))} days`, "−" + usd(used))}${row("<b>Left today, our estimate</b>", `<b${c.m <= 0 && !open(c) ? ' class="up"' : ""}>${open(c) ? "Not known" : usd(now)}</b>`, null, ' class="sumr"')}</tbody></table>${c.uq > 1e6 ? `<p class="nt">Not counted: maybe ${usd(c.uq)} more from filings that don't say clearly what came in.</p>` : stale(c) ? '<p class="nt">It sold shares after this report without naming a clear sum, so there may be more.</p>' : c.m <= 0 ? '<p class="nt">Its reported cash alone would be gone by now. It may have unused credit, securities, newer money or lower costs: check its filings.</p>' : ""}${borrowed(c)}`;
    };
    // Each warrant and each note that can turn into shares, then what the report only has as one sum
    const KIND = { warrants: "Warrants", notes: "Notes that can turn into shares", preferred: "Preferred stock that can turn into shares", options: "Stock options of staff", awards: "Stock awards of staff", other: "Other", convertible: "Notes or preferred stock", unnamed: "Kind not named in its data", diluted: "Already in its diluted share count" };
    const enough = (c) => (/^(until|into|through)/.test(c.la[0]) && c.m != null && c.m < 12 ? "Enough only " : "Enough ");
    const held = (c) => {
        const [lines, tot, ok] = c.wl || [[], {}, 0],
            own = lines.map((x) => (x[0] === "warrants" && / Notes?\b/.test(x[1]) && !/warrant/i.test(x[1]) ? [x[0], `Warrants with the ${x[1]}`, ...x.slice(2)] : x)),
            late = c.late,
            newer = [
                ...late.filter((x) => x[6]).map((x) => ["warrants", `Sold with the shares of ${when(x[0])}`, x[6][0], x[6][1].length === 1 ? x[6][1][0] : null, x[11] ? `${+x[0].slice(0, 4) + Math.round(x[11])}` : null, x[0], null, x[1]]),
                ...late.filter((x) => ["notes", "preferred"].includes(x[8]) && x[2]).map((x) => [x[8], `${x[8] === "notes" ? "Notes" : "Preferred stock"} of ${when(x[0])}`, x[2], null, null, x[0], x[4], x[1]]),
            ].filter((x) => !own.some((y) => y[5] > c.end && y[0] === x[0] && Math.abs(y[2] / x[2] - 1) < 0.01)),
            all = [...own, ...newer].sort((a, b) => b[2] - a[2]),
            sum = (k) => own.filter((x) => x[0] === k && !(x[5] > c.end)).reduce((a, x) => a + x[2], 0),
            rest = Object.entries(tot)
                .map(([k, v]) => [k, v * c.kk - sum(k), sum(k)])
                .filter(([k, v, had]) => v > 0.002 * c.cnt && !(had && v < 0.05 * had))
                .sort((a, b) => b[1] - a[1]),
            kinds = Object.entries(c.pm?.[0] || {}).filter(([k, v]) => v && !tot[{ others: "other" }[k] || k] && !(k === "convertible" && (tot.notes || tot.preferred)) && !own.some((x) => x[0] === k || (k === "convertible" && ["notes", "preferred"].includes(x[0]))));
        const room = () => (c.ml || 0) - [...all.map((x) => x[2]), ...rest.map((x) => x[1])].reduce((a, x) => a + x, 0);
        const fresh = (c.wi?.[4] || 0) - [...newer, ...own.filter((x) => x[5] > c.end)].filter((x) => x[0] === "warrants").reduce((a, x) => a + x[2], 0);
        if (fresh > 0.05 * (c.wi?.[4] || 0)) rest.push(["warrants", fresh, 0, "from a filing after the report"]);
        if (c.di) rest.push(["diluted", c.di, 0, "options, awards or notes, by its result per share"]);
        kinds.forEach(([k, v]) => room() > 0.9 * v * c.kk && rest.push([{ others: "other" }[k] || k, v * c.kk, 0]));
        if (room() > 0.03 * c.ml) rest.push(["unnamed", room(), 0]); // the table adds up to the sum at the top
        return { all, rest, ok };
    };
    const rights = (c) => {
        const { all, rest, ok } = held(c);
        if (!all.length && !rest.length) return "";
        const inside = c.px ? all.filter((x) => x[3] != null && x[3] < c.px).reduce((a, x) => a + x[2], 0) : 0,
            year = (d) => (d ? (d.length === 4 ? `about ${d}` : my(new Date(d + "T12:00Z"))) : "–"),
            max = S.allw === c.t ? 99 : 8;
        return `<section class="rts"><h3>${Q("rts", "What Can Still Turn Into Shares")}</h3><table class="sal"><thead><tr><th>Warrant or Note</th><th>Shares</th><th>Price</th><th>Until</th></tr></thead><tbody>${all
            .slice(0, max)
            .map((x) => `<tr><td><a target="_blank" rel="noopener" href="${x[7] ? link(c, x[7]) : src(c)}">${esc(x[1] || (x[0] === "notes" ? "Notes" : "Warrants"))}</a>${x[6] ? `<small>${usd(x[6])} owed</small>` : x[5] < c.end ? `<small>as of ${when(x[5])}</small>` : ""}</td><td>${big(x[2])}</td><td${x[3] != null && c.px && x[3] < c.px ? ' class="up"' : ""}>${x[3] == null ? (/pre.?funded/i.test(x[1]) ? "Paid" : "–") : x[3] < 0.05 ? "Paid" : dollars(x[3])}</td><td>${year(x[4])}</td></tr>`)
            .join("")}${rest.map(([k, v, had, why]) => `<tr><td>${had ? (k === "notes" ? "Notes, at most this many more" : `Other ${KIND[k].toLowerCase()}`) : KIND[k]}<small>${had && k === "notes" ? "if the price of the change falls" : why || "only as one sum"}</small></td><td>${big(v)}</td><td>–</td><td>–</td></tr>`).join("")}</tbody></table>${all.length > max ? `<button class="lk" data-allw style="min-height:36px">Show all ${all.length}</button>` : ""}<p class="nt">${inside ? `<b>${big(inside)}</b> of these shares have a price below today's ${dollars(c.px)}, so using them already pays. ` : ""}${ok ? "The warrants add up to the total in its report." : all.length ? "From the data of its report. Some may be missing." : ""}</p></section>`;
    };
    // shares given for another company or as part of a deal: new shares without new cash
    const given = (c) => {
        const a = c.sl.filter((x) => x[5] === "payment");
        return a.length
            ? `<section><h3>New Shares Without Cash <small>for companies it bought and other deals</small></h3>${a
                  .slice(0, 4)
                  .map((x) => `<div class="fl"><span>${when(x[0])}</span><span>${esc(c.d[x[3]] || "Private share deal")}</span><a target="_blank" rel="noopener" href="${link(c, x[3])}">Open ↗</a></div>`)
                  .join("")}<p class="nt">They make each old share a smaller part, as a sale does, but the company got something else than money.</p></section>`
            : "";
    };
    const sales = (c) => {
        if (!c.sd.length) return rest(c) || came(c) || drip(c) ? `<section><h3>${Q("raised", "Raised in a Year")}</h3>${came(c)}${drip(c)}${rest(c)}</section>` : "";
        const d = (x) => (x[3] && c.px ? c.px / x[3] - 1 : null);
        return `<section><h3>${Q("raised", "Raised in a Year")}</h3>${came(c)}${drip(c)}${quiet(c)}<table class="sal"><thead><tr><th>Date</th><th>Shares</th><th>Price</th><th>Raised</th><th>Price Since</th></tr></thead><tbody>${c.sd
            .slice(0, 8)
            .map(
                (x) =>
                    `<tr><td><a target="_blank" rel="noopener" href="${link(c, x[1])}">${when(x[0])}</a></td><td>${x[2] ? big(x[2]) : "–"}${x[8] === "notes" || x[8] === "preferred" ? `<small title="They can turn into this many shares">if ${x[8]} turn</small>` : x[8] === "private" ? "<small>private</small>" : ""}</td><td>${x[3] ? "$" + (x[3] < 1 ? x[3].toFixed(3) : x[3].toFixed(2)) : "–"}</td><td>${x[4] ? usd(x[4]) : "not named"}${x[9] ? '<small title="Its share count or its cash did not rise as much. Check the filing">doesn\'t fit</small>' : ""}</td><td>${d(x) == null ? "–" : `<span class="${d(x) < 0 ? "up" : "dn"}">${gr(1 + d(x))}</span>`}</td></tr>`,
            )
            .join("")}</tbody></table>${rest(c)}${
            c.wr.length
                ? `<p class="nt" style="color:var(--ink)">${Q("warr", "Warrants")} from these sales: ${c.wr
                      .slice(0, 3)
                      .map((x) => `${big(x[6][0])} at ${x[6][1].map((v) => "$" + (v < 1 ? v.toFixed(3) : v.toFixed(2))).join(", ")}`)
                      .join("; ")}. ${
                      c.px
                          ? (() => {
                                const n = c.wr.filter((x) => Math.min(...x[6][1]) < c.px).length;
                                return n
                                    ? `At today's $${c.px.toFixed(2)} ${n === c.wr.length ? "holders gain by using them" : "holders gain by using some of them"}.`
                                    : `At today's $${c.px.toFixed(2)} nobody gains by using them.`;
                            })()
                          : ""
                  }</p>`
                : ""
        }<p class="nt">Adjusted for splits. “Raised” is after costs where the filing names them.${c.sd.some((x) => x[9]) ? " “Doesn't fit”: its share count or its cash did not rise as much later, so the sum above leaves it out. Open the filing." : ""}${c.sd.length > 8 ? ` ${c.sd.length - 8} older not shown.` : ""}</p></section>`;
    };
    let W = {};
    function right(c) {
        const use = useOf(c) || c.gap,
            now = use ? Math.max(0, c.cn - (use * days(c.end, MADE)) / 365) : c.cn,
            mt = c.mt,
            span = Math.max(24, Math.min(c.mt || 0, 48)),
            pos = (m) => Math.min((m / span) * 100, 100),
            today = days(c.end, MADE) / 30.44;
        const lw = c.sd.find((x) => x[2] && x[8] !== "notes"),
            lc = c.sd.find((x) => x[2] && x[3] && x[5]);
        W = {
            c,
            use,
            wr: lw && lw[6] ? Number(Math.min(4, lw[6][0] / lw[2]).toFixed(2)) : 0,
            cost: lc ? Math.round(Math.max(0, Math.min(0.15, 1 - lc[4] / (lc[2] * lc[3]))) * 100) : 6,
            raise: use ? use : (c.v || 1e8) * 0.1,
            disc: 10,
            cut: 0,
        };
        const mx = Math.max(W.raise * 2.5, (c.v || 0) * 0.3, 1e6);
        W.mx = mx;
        $(".rt").innerHTML =
            `<section><h3>Cash Runway <small>at the pace of the last year</small></h3>${c.m == null ? `<p class="nt" style="font-size:13px">${c.gap ? `Its operations bring in cash, but its equipment costs <b>${usd(c.gap)}</b> a year more than that. Without loans or new shares its cash would pay for that for <b>${c.cn / c.gap < 0.08 ? "under a month" : `about ${mon((c.cn / c.gap) * 12)} months`}</b>.` : "Its operations bring in cash, so there is no end date."} Cash: <b>${usd(c.c)}</b> on ${when(c.end)}.</p>` : `<div class="run"><div class="t"></div><div class="f" style="width:${pos(c.m0)}%"></div>${mt > c.m0 ? `<div class="f nw2" style="left:${pos(c.m0)}%;width:${pos(mt) - pos(c.m0)}%"></div>` : ""}<u style="left:${pos(today)}%"></u><span style="left:${Math.min(pos(today), 85)}%;top:-6px;margin-left:-3px;color:var(--red);font-weight:600">Today</span><span style="left:0;top:27px">${c.mt > 100 ? "Cash for over eight years" : `<b>${open(c) ? "Not known. Its reported cash alone: to" : "Lasts to about"} ${my(runDate(c))}</b>${c.m <= 0 ? "" : ", if nothing new comes in"}`}</span></div>${bridge(c, now)}`}${c.lk > 0.05 * c.c && c.lk > 1e6 ? `<p class="nt">Not counted: <b>${usd(c.lk)}</b> of restricted cash, pledged or set aside for something.</p>` : ""}${c.la || c.db || c.at || (c.v && c.v < 75e6 && c.f[3]) ? `<dl class="own">${c.la ? `<div><dt>${Q("own", "The company says")}</dt><dd>${c.la[0].startsWith("not ") ? "Not enough " : enough(c)}<b>${esc(c.la[0].replace(/^not /, ""))}</b> <a target="_blank" rel="noopener" title="${esc(c.ql)}" href="${src(c)}">↗</a></dd></div>` : ""}${says(c) > 4 ? `<p class="nt">That is about ${Math.round(says(c))} months longer than our count. The company may count savings, loans or money from later sales that we can't see.</p>` : says(c) < -9 && /20\d\d/.test(c.la[0]) ? `<p class="nt">Our count is about ${Math.round(-says(c))} months longer. The company may plan to spend more.</p>` : ""}${c.db ? `<div><dt>${Q("doubt", "Going on for a year")}</dt><dd>${c.old ? `It had substantial doubt, before ${usd(c.wi[0])} came` : '<span class="up">It has substantial doubt</span>'} <a target="_blank" rel="noopener" href="${src(c)}">↗</a></dd></div>` : ""}${c.at ? `<div><dt>${Q("room", "Left of its ATM plan")}</dt><dd><b>${usd(c.at[0])}</b>${c.v ? `, ${pct(c.at[0] / c.v)} of its value` : ""}, on ${when(c.end)} <a target="_blank" rel="noopener" title="${esc(c.qa)}" href="${src(c)}">↗</a></dd></div>` : ""}${c.v && c.v < 75e6 && c.f[3] ? `<div><dt>${Q("third", "Limit on plan sales")}</dt><dd>At most about <b>${usd(c.v / 3)}</b> in a year</dd></div>` : ""}</dl>` : ""}</section>
 ${rights(c)}${sales(c)}${market(c)}${given(c)}<section class="wi"><h3>What If It Sells Shares? <small>your assumptions</small><button class="lk" data-again style="margin-left:auto">Reset</button></h3><label><span>It raises before costs, in $ million${use ? '<small class="mu" style="display:block">starts at one year of cash use</small>' : ""}</span><input class="sel" type="number" id="o1" min="0" step="any" aria-label="It raises, in million dollars" value="${Number((W.raise / 1e6).toPrecision(2))}"><input type="range" id="r1" aria-label="It raises" min="0" max="1000" value="${Math.round((W.raise / mx) * 1000)}"></label><label>Price below today's $${c.px?.toFixed(2) ?? "–"}<span class="num"><input class="sel" type="number" id="o2" min="0" max="90" step="1" value="10" aria-label="Percent below today's price">%</span><input type="range" id="r2" min="0" max="50" value="10"></label><label>Costs of the sale<span class="num"><input class="sel" type="number" id="o5" min="0" max="30" step="any" value="${W.cost}" aria-label="Costs in percent">%</span><input type="range" id="r5" min="0" max="15" value="${W.cost}"></label><label><span>${Q("warr", "Warrants")} with each new share</span><span class="num"><input class="sel" type="number" id="o4" min="0" max="10" step="any" value="${W.wr}" aria-label="Warrants with each new share"></span><input type="range" id="r4" min="0" max="4" step="0.05" value="${W.wr}"></label>${use ? `<label>Change in cash used<span class="num"><input class="sel" type="number" id="o3" min="-100" max="500" step="1" value="0" aria-label="Change in cash used, in percent">%</span><input type="range" id="r3" min="-75" max="100" step="5" value="0"></label>` : ""}<div class="res" id="res"></div><dl class="own resn" id="resn"></dl><div id="fund"></div><p class="nt">Plain arithmetic with your numbers, not our forecast.${c.v && c.px ? ` Counted on ${big(c.v / c.px)} shares, its value divided by its price.` : ""}${lw || lc ? " Costs and warrants start as in its last sale." : ""}</p></section>
 <section class="wi"><h3>What Would Change the Chance <small>now ${pct(c.p)}</small></h3>${c.sc.map(([n, p]) => `<div class="sn"><span>${n}</span><b class="${p - c.p >= 0.005 ? "up" : c.p - p >= 0.005 ? "dn" : ""}">${pct(p)}</b></div>`).join("")}<p class="nt">The same estimate with other figures. It follows what went together in the past, so it is no promise.</p></section>
 <section><h3>${Q("form", "Filings on New Shares")} <small>${c.sl.length || "none"} in a year</small></h3>${
     c.sl
         .slice(0, S.allf === c.t ? 99 : 10)
         .map(([d, f, a, p, h]) => {
             const [w, x] = FORM(f, h);
             return `<div class="fl"><span>${when(d)}</span><span>${w} <span class="mu">${x}</span>${a ? `, up to <b>${usd(a)}</b>` : ""}</span><a target="_blank" rel="noopener" href="${link(c, p)}">Open ↗</a>${c.d[p] ? `<small class="say">${esc(c.d[p])}</small>` : ""}</div>`;
         })
         .join("") || '<p class="nt">No new plan to sell, no sale and no private sale in the past year.</p>'
 }${c.sl.length > 10 && S.allf !== c.t ? `<button class="lk" data-allf style="min-height:36px">Show all ${c.sl.length}</button>` : ""}</section>
 <section class="cnts"><h3>Every Share Count <small>from report covers</small></h3>${c.q.map(([d, n, p]) => `<div class="fl" style="grid-template-columns:96px minmax(0,1fr) auto"><span>${dt(d, 1)}</span><b>${n.toLocaleString("en-US")}</b>${p ? `<a target="_blank" rel="noopener" href="${SEC}${c.cik}/${p}">Report ↗</a>` : '<span class="mu">–</span>'}</div>`).join("")}<p class="nt">As printed, so counts from before a split are not adjusted here. The chart is.</p></section>`;
        what();
    }
    // what it would have to sell to have cash for some months from today, at three speeds of use
    const fund = (c, { price, cost, wr, left, use }) => {
        const had = c.v / c.px,
            cell = (months, speed) => {
                const lacks = (use * speed * months) / 12 - left;
                if (lacks <= 0) return "<td><b>None</b><small>cash is enough</small></td>";
                const raise = lacks / (1 - cost / 100),
                    more = raise / price / had;
                return `<td><b>${usd(raise)}</b><small class="${more >= 0.25 ? "up" : ""}">+${more >= 10 ? sig(more) + "×" : (more * 100).toFixed(more < 0.1 ? 1 : 0) + "%"} shares</small><small>1% is ${(1 / (1 + more)).toFixed(2)}%</small></td>`;
            };
        return `<h3 style="margin-top:18px">Money Needed From Today</h3><table class="sal fund"><thead><tr><th>Cash For</th><th>25% Less Use</th><th>Use as Now</th><th>25% More Use</th></tr></thead><tbody>${[3, 6, 12].map((m) => `<tr><td>${m} months</td>${[0.75, 1, 1.25].map((x) => cell(m, x)).join("")}</tr>`).join("")}</tbody></table><p class="nt">Starts from ${open(c) ? "its reported cash alone. It may have more" : `${left > 0 ? usd(left) : "no cash"} left today, our estimate`}. Uses your price, costs and cash use above and assumes that it only sells shares, without loans. 1% is what an owner of 1% would have after the sale${wr ? ", before its warrants are used" : ""}. Arithmetic, not a forecast.</p>`;
    };
    function what() {
        const { c, mx } = W;
        if (!$("#r1")) return;
        const nice = (x) => (x <= 0 ? 0 : Number(x.toPrecision(2))),
            raise = Math.max(0, +$("#o1").value || 0) * 1e6,
            field = (id, lo, hi) => Math.min(hi, Math.max(lo, +$(id)?.value || 0)),
            disc = field("#o2", 0, 90),
            cut = field("#o3", -100, 500),
            wr = field("#o4", 0, 10),
            cost = field("#o5", 0, 30),
            use = W.use * (1 + cut / 100);
        const price = c.px ? c.px * (1 - disc / 100) : null,
            add = price ? raise / price : null,
            tot = c.v && c.px ? add / (c.v / c.px) : null,
            left = Math.max(0, c.cn - (W.use * days(c.end, MADE)) / 365) + raise * (1 - cost / 100),
            mo = use ? (left / use) * 12 : null;
        $("#res").innerHTML =
            tot == null
                ? "<span>No market value, so this can't be worked out.</span>"
                : `<div><small>New shares</small><b class="${tot >= 0.25 ? "up" : ""}">+${tot >= 10 ? sig(tot) + "×" : (tot * 100).toFixed(tot < 0.1 ? 1 : 0) + "%"}</b><small>${big(add)} more</small></div><div><small>1% of the company becomes</small><b>${(1 / (1 + tot)).toFixed(2)}%</b><small>so each old share's part is ${Math.round((1 - 1 / (1 + tot)) * 100)}% smaller${wr ? `, ${(1 / (1 + tot * (1 + wr))).toFixed(2)}% if its new warrants are used` : ""}${c.ad ? `, ${(1 / (1 + tot * (1 + wr) + c.ad)).toFixed(2)}% if the ${big(c.ml)} promised shares come too` : ""}</small></div><div><small>Price per new share</small><b>$${price.toFixed(price < 1 ? 3 : 2)}</b><small>${usd(raise * (1 - cost / 100))} after costs</small></div>${((u) => (u[1] ? `<div><small>If its old warrants under that price are used</small><b>${usd(u[1])}</b><small>comes in for ${big(u[0])} more shares</small></div>` : ""))((c.wl?.[0] || []).filter((x) => x[0] === "warrants" && x[3] >= 0.05 && x[3] < price && !(x[4] && x[4] < MADE)).reduce((a, x) => [a[0] + x[2], a[1] + x[2] * x[3]], [0, 0]))}<div><small>Cash lasts</small><b>${mo == null ? "No end date" : left <= 0 ? "Already used up" : mo > 600 ? "Over 50 years" : my(new Date(Date.parse(MADE) + mo * 30.44 * 864e5))}</b><small>${mo != null && left > 0 && mo <= 600 ? `about ${Math.round(mo)} months from today` : ""}</small></div>`;
        $("#fund").innerHTML = use && price && c.v ? fund(c, { price, cost, wr, left: Math.max(0, c.cn - (W.use * days(c.end, MADE)) / 365), use }) : "";
        $("#resn").innerHTML = [...$("#res").children].filter((x) => x.children.length > 2 && x.children[2].textContent).map((x) => `<div><dt>${x.children[0].textContent}</dt><dd>${x.children[1].textContent}, ${x.children[2].textContent}</dd></div>`).join("");
    }
    // ---- whole table, compare, record
    const WIDE = ["n", "p", "dp", "wy", "v", "i", "m", "u", "g", "g2", "ra", "fs", "fv", "pl", "pv", "ad"];
    const edge = () => {
        // the last column fades while there is more to the right, so that nobody reads half a number
        const b = $(".edge");
        if (b) b.toggleAttribute("data-end", b.scrollLeft + b.clientWidth >= b.scrollWidth - 4);
    };
    root.addEventListener("scroll", edge, { capture: true, passive: true });
    addEventListener("scroll", () => $(".pop") && ($(".pop").hidden = true), { passive: true });
    addEventListener("resize", edge, { passive: true });
    // Columns that the visitor chose, in the order of WIDE
    const COLUMNS = "offherd:dilution-columns";
    let chosen = null;
    try {
        chosen = JSON.parse(localStorage.getItem(COLUMNS) || "null");
    } catch {}
    const FIRST_COLS = ["n", "p", "dp", "v", "i", "m", "u", "g", "ra", "fs", "ad"];
    const shownCols = () => WIDE.filter((k) => k === "n" || (Array.isArray(chosen) ? chosen : FIRST_COLS).includes(k));
    const columns = () =>
        `<div class="cols"${S.cols ? "" : " hidden"}>${WIDE.slice(1)
            .map((k) => `<label><input type="checkbox" data-col="${k}"${shownCols().includes(k) ? " checked" : ""}>${COL[k][0]}</label>`)
            .join("")}<button class="lk" data-allcols>Show All Columns</button></div>`;
    async function wide(keep) {
        if (!MEMBER) return void ($(".full").innerHTML = `${views()}<div class="alone">${join("Every Company in One Table", "Sort and filter all rated companies by risk, cash, cash burn, share count, money raised and potential shares.")}</div>`);
        if (!keep)
            try {
                if (!(await fetchRows())) return;
            } catch (error) {
                return lost(error, $(".full"));
            }
        if (S.v !== "tab") return;

        const a = rows();
        $(".full").innerHTML = `<div style="display:flex;flex-direction:column;height:100%">${views()}${filters().replace('class="fil"', 'class="fil wd"')}${count(a).replace('<span class="r">', `<span class="r"><button class="lk" data-v="cmp" id="tk"${S.cmp.length ? "" : " hidden"}>Compare ${S.cmp.length} Selected</button><button class="lk" data-cols aria-expanded="${!!S.cols}">Columns ${shownCols().length} of ${WIDE.length}</button>`)}${columns()}<div class="sc edge" data-more>${table(shownCols(), a)}</div></div>`;
        edge();
    }
    // ---- every sale of new shares, and every plan that is still open
    const OFF = { kind: "", ind: "", span: "365", size: "", lvl: "", q: "", mine: 0, s: "d", up: 0, n: 150 },
        SORTS = { pub: "Public Offering", priv: "Private Placement", note: "Convertible Notes", pref: "Convertible Preferred", atm: "At-the-Market Plan", shelf: "Shelf Registration", s1: "Registered Offering", res: "Holders' Resale" };
    let F = null, // the newest answer for the filters
        turn2 = 0;
    const dollars = (x) => "$" + (x < 1 ? x.toFixed(3) : x.toFixed(2)),
        LED = {
            d: ["Filed", (x) => x.d, (x) => when(x.d)],
            n: ["Company", (x) => x.c.n, (x) => `<button data-go="${x.c.t}">${who(x.c)}</button>`],
            k: ["Kind", (x) => SORTS[x.k], (x) => SORTS[x.k]],
            st: ["Status", (x) => x.st, (x) => `<span class="${x.odd ? "up" : x.plan ? "mu" : ""}"${x.odd ? ' title="Its share count or its cash did not rise as much"' : ""}>${x.st}</span>`],
            m: ["Amount", (x) => x.m, (x) => (x.m ? usd(x.m) + (x.net ? ' <small class="mu">net</small>' : "") : '<span class="mu">Not named</span>')],
            lf: ["Left of Plan", (x) => x.left, (x) => (x.left == null ? (x.plan && !x.off && !x.again && x.k !== "res" ? '<span class="mu">Not named</span>' : "–") : x.left ? `up to ${usd(x.left)}` : "None")],
            sh: ["Shares", (x) => x.sh, (x) => (x.sh ? big(x.sh) : "–")],
            pr: ["Price", (x) => x.pr, (x) => (x.pr ? dollars(x.pr) : "–")],
            pt: ["New Shares", (x) => x.part, (x) => (x.part ? `<span class="${x.part >= 0.25 ? "up" : ""}">${gr(1 + x.part)}</span>` : "–")],
            w: ["Warrants", (x) => x.w?.[0], (x) => (x.w ? `${big(x.w[0])}${x.w[1]?.length ? ` at ${x.w[1].slice(0, 2).map(dollars).join(", ")}` : ""}` : "–")],
            si: ["Price Since", (x) => x.since, (x) => (x.since == null ? "–" : `<span class="${x.since < 0 ? "up" : "dn"}">${gr(1 + x.since)}</span>`)],
            r: ["12M Risk", (x) => x.c.p, (x) => ch(x.c)],
            f: ["Filing", (x) => x.d, (x) => `<a href="${link(x.c, x.path)}" target="_blank" rel="noopener">Read It ↗</a>`],
        };
    const DEALCOLS = "offherd:dilution-offering-columns";
    let picked = null;
    try {
        picked = JSON.parse(localStorage.getItem(DEALCOLS) || "null");
    } catch {}
    const ledCols = () => Object.entries(LED).filter(([k]) => k === "d" || k === "n" || !Array.isArray(picked) || picked.includes(k));
    // each choice says how many it would leave
    const choose = (k, name, options) =>
        `<select data-o="${k}" aria-label="${name}"${OFF[k] !== "" && !(k === "span" && OFF[k] === "365") ? ' class="on"' : ""}>${options.map(([v, t]) => `<option value="${v}"${OFF[k] === v ? " selected" : ""}>${t} (${(F.counts[k][v] || 0).toLocaleString("en-US")})</option>`).join("")}</select>`;
    // one sale with its terms, and where it stands on the price
    const terms = (x) => {
        const c = x.c,
            row = (name, text) => (text ? `<div><dt>${name}</dt><dd>${text}</dd></div>` : ""),
            s = c.sd.find((y) => y[1] === x.path),
            gross = x.sh && x.pr ? x.sh * x.pr : null,
            cost = x.net && gross && gross > x.m ? gross - x.m : null,
            at = D.months.findIndex((m) => m >= x.d),
            before = at > 0 ? c.x[at - 1] : null,
            quiet = s && s[10] ? new Date(Date.parse(x.d) + s[10] * 864e5).toISOString().slice(0, 10) : null;
        const px = c.x.slice(-25),
            from = D.months.length - px.length,
            real = px.filter((v) => v != null),
            lo = Math.min(...real, x.pr ?? Infinity),
            hi = Math.max(...real, x.pr ?? 0),
            X = (i) => 6 + (i / Math.max(1, px.length - 1)) * 388,
            Y = (v) => 84 - ((v - lo) / (hi - lo || 1)) * 68,
            i = at < 0 ? px.length - 1 : at - from;
        let line = "",
            pen = "M";
        px.forEach((v, n) => {
            if (v == null) pen = "M";
            else {
                line += `${pen}${X(n).toFixed(1)} ${Y(v).toFixed(1)}`;
                pen = "L";
            }
        });
        return `<div class="dt"><dl class="own">${row("What the filing says", x.old ? "An older plan to sell at the market. Its newest report says what is left" : esc(c.d[x.path] || ""))}${row("New or resold", x.k === "res" ? "Resold by holders. No money for the company" : x.plan ? "New shares, if the company sells them" : "New shares, money for the company")}${row("In effect since", x.off ? "" : x.live ? when(x.live) : x.st === "Not in Effect Yet" ? "No filing says so yet" : "")}${row("Withdrawn", x.off ? `${when(x.off)}, so nothing more can be sold under it` : "")}${row("Sold under it so far", x.plan && x.used ? `${usd(x.used)} in the sales that we know` : "")}${row("Before costs", gross ? `${usd(gross)} (${big(x.sh)} × ${dollars(x.pr)})` : "")}${row("After costs", x.net ? usd(x.m) + (cost ? `, so costs of ${((cost / gross) * 100).toFixed(1)}%` : "") : "")}${row("Against the month before", before && x.pr ? `<span class="${x.pr < before ? "up" : "dn"}">${gr(x.pr / before)}</span> than the ${dollars(before)} at the end of ${my(new Date(D.months[at - 1] + "T12:00Z"))}` : "")}${row("Part of the company", x.part ? `${gr(1 + x.part)} shares. 1% of the company became ${(1 / (1 + x.part)).toFixed(2)}%` : "")}${row("Warrants with it", x.w ? `${big(x.w[0])} at ${x.w[1].map(dollars).join(", ")}${s[11] ? `, until about ${+x.d.slice(0, 4) + Math.round(s[11])}` : ""}` : "")}${row("No more sales until", quiet ? `about ${when(quiet)}, with exceptions` : "")}${row("In our cash today", x.plan ? "" : s && s[7] ? "Yes, it came after the newest report" : x.d <= c.end ? "Yes, in the reported cash" : "Not added, as its terms aren't clear enough")}</dl><div class="pc">${real.length > 2 ? `<small>Price without splits, two years</small><svg viewBox="0 0 400 100" role="img" aria-label="Price of ${c.t} over two years with the day of the sale"><path d="${line}" fill="none" stroke="var(--ink)" stroke-width="1.6"/>${i >= 0 ? `<line x1="${X(i)}" x2="${X(i)}" y1="8" y2="90" stroke="var(--mut)" stroke-dasharray="3 3"/><circle cx="${X(i)}" cy="${Y(x.pr ?? px[i] ?? lo)}" r="4.5" fill="var(--red)"/>` : ""}</svg><p class="nt" style="margin:0">${when(D.months[from])} to ${when(MADE)}. Red: ${x.pr ? `sold at ${dollars(x.pr)}` : `filed ${when(x.d)}`}${c.px ? `, now ${dollars(c.px)}` : ""}.</p>` : ""}<p><button class="bt" data-go="${c.t}">Open ${esc(c.n)}</button> <a class="bt" href="${link(c, x.path)}" target="_blank" rel="noopener">Read the Filing ↗</a></p></div></div>`;
    };
    async function offerings(keep) {
        if (!MEMBER) return void ($(".full").innerHTML = `<div class="alone">${join("Every Sale and Every Open Plan", "See who sold new shares, at which price and with which warrants, and who still may. With a link to each filing.")}</div>`);
        if (keep !== 2)
            try {
                const mark = ++turn2,
                    got = await ask(D.folder, "offerings", { ...OFF, at: undefined, cols: undefined, list: OFF.mine ? mine : undefined });
                if (mark !== turn2) return;
                got.companies.forEach(know);
                got.rows.forEach((x) => (x.c = by[x.t]));
                F = got;
            } catch (error) {
                return lost(error, $(".full"));
            }
        if (S.v !== "off") return;
        const a = F.rows,
            { sold, money, companies, warr, months } = F.sums,
            row = keep && root.activeElement?.dataset.deal,
            at = keep && $(".off .sc") ? [$(".off .sc").scrollLeft, root.activeElement?.id === "oq" ? root.activeElement.selectionStart : -1, $(".off .sc").scrollTop] : null;
        const top = Math.max(1, ...months.map((x) => x[1]));
        $(".full").innerHTML = `<div class="off"><div class="fil wd"><input id="oq" type="search" placeholder="Company or ticker" value="${esc(OFF.q)}" aria-label="Company or ticker">${choose("kind", "Kind", [["", "Every Kind"], ["sold", "All Sold"], ["open", "All Open Plans"], ["gone", "Withdrawn Plans"], ...Object.entries(SORTS)])}${choose("span", "Time", [["30", "30 Days"], ["90", "90 Days"], ["180", "6 Months"], ["365", "1 Year"]])}${choose("size", "Size", [["", "Any Amount"], ["10000000", "Over $10M"], ["50000000", "Over $50M"], ["100000000", "Over $100M"], ["500000000", "Over $500M"]])}${choose("ind", "Industry", [["", "Every Industry"], ["!Medicines", "All but Medicines"], ...INDS.map((x) => [x, x])])}${choose("lvl", "12M Risk", [["", "Any Risk"], ["3", "Very High"], ["2", "High"], ["1", "Some"], ["0", "Low"]])}<button class="bt" data-omine aria-pressed="${!!OFF.mine}">★ My List</button></div>
<div class="sumo"><div><small>Sales With an Amount</small><b>${sold.toLocaleString("en-US")}</b></div><div><small>Money Raised</small><b>${usd(money)}</b></div><div><small>Companies</small><b>${companies.toLocaleString("en-US")}</b></div><button data-warr aria-pressed="${!!OFF.warr}"><small>With Warrants</small><b>${warr.toLocaleString("en-US")}</b></button><div class="mb" role="img" aria-label="Money raised by month">${months.map(([m, v]) => `<span title="${new Date(m + "-15T12:00Z").toLocaleDateString("en-US", { month: "long", year: "numeric" })}: ${usd(v)}"><i style="height:${Math.round((v / top) * 34) + 1}px"></i>${new Date(m + "-15T12:00Z").toLocaleDateString("en-US", { month: "narrow" })}</span>`).join("")}</div></div>
<div class="cnt"><span><b>${F.total.toLocaleString("en-US")}</b> sales and plans</span><span class="r"><button class="lk" data-ocols aria-expanded="${!!OFF.cols}">Columns ${ledCols().length} of ${Object.keys(LED).length}</button></span></div><div class="cols"${OFF.cols ? "" : " hidden"}>${Object.entries(LED)
            .slice(2)
            .map(([k, v]) => `<label><input type="checkbox" data-ocol="${k}"${ledCols().some((x) => x[0] === k) ? " checked" : ""}>${v[0]}</label>`)
            .join("")}</div>
<div class="sc edge"><table class="rows"><thead><tr>${ledCols().map(([k, v]) => `<th class="o-${k}"${OFF.s === k ? ` aria-sort="${OFF.up ? "ascending" : "descending"}"` : ""}><button data-osort="${k}">${v[0]}</button></th>`).join("")}</tr></thead><tbody>${a
            .map((x, i) => `<tr tabindex="${i ? -1 : 0}" data-deal="${esc(x.path)}"${x.plan ? " data-plan" : ""}${OFF.at === x.path ? ' class="me" aria-expanded="true"' : ""}>${ledCols().map(([k, v]) => `<td class="o-${k}${["w", "pt", "si"].includes(k) && v[1](x) == null ? " no" : ""}">${v[2](x)}</td>`).join("")}</tr>${OFF.at === x.path ? `<tr class="dl"><td colspan="${ledCols().length}">${x.c.full ? terms(x) : '<p class="empty">One moment.</p>'}</td></tr>` : ""}`)
            .join("")}</tbody></table>${a.length ? "" : '<p class="empty">Nothing fits. Take a filter away.</p>'}${F.total > a.length ? `<button class="lk more" data-omore>Show More of ${F.total.toLocaleString("en-US")}</button>` : ""}<p class="nt">Read by our program from SEC filings of the companies in this tool, so a sale whose terms it couldn't read for certain is missing. In our check on January 2, 2027, 19 of 50 sales had a wrong description or none, so open the filing before you rely on one. "Net" is after costs. New Shares compares a sale with today's other shares. Left of Plan is the plan less the sales that we know, so it can be less than shown. Sales without a filing of their own aren't here.</p></div></div>`;
        if (at) {
            $(".off .sc").scrollLeft = at[0];
            $(".off .sc").scrollTop = at[2];
            if (at[1] >= 0) {
                $("#oq").focus();
                $("#oq").setSelectionRange(at[1], at[1]);
            }
        }
        if (row) $(`tr[data-deal="${CSS.escape(row)}"]`)?.focus({ preventScroll: true });
        edge();
    }
    // ---- what the companies of My List filed
    const SEEN = "offherd:dilution-seen",
        FEED = 120; // days
    let seen = null;
    try {
        seen = localStorage.getItem(SEEN);
    } catch {}
    const watched = () => (mine.length ? mine : ours()).filter((t) => by[t]),
        filed = (c) => c.filed || [], // what it filed on new shares lately, each sale once
        badge = () => {
            const n = seen == null ? 0 : watched().reduce((a, t) => a + filed(by[t]).filter((x) => x[0] > seen).length, 0);
            $("#an").textContent = n || "";
        };
    // what changed in the figures of a company, before and after: the chance, its level, its cash and its share count
    const turned = (c) => {
        const a = [],
            before = c.pb == null ? null : LV(c.pb),
            [q, o] = c.q || [],
            jump = q && o ? (q[1] * (c.sp || []).filter((x) => x[0] > o[0] && x[0] <= q[0]).reduce((n, x) => n / x[1], 1)) / o[1] : null;
        if (before != null && before !== c.l) a.push(["Rating", `${NAMES[before]}, ${pct(c.pb)}`, `${NAMES[c.l]}, ${pct(c.p)}`, c.l > before, `since ${QUARTER}`]);
        else if (c.dp != null && Math.abs(c.dp) >= 0.1) a.push(["12M Risk", pct(c.pb), pct(c.p), c.dp > 0, `since ${QUARTER}`]);
        if (jump >= 1.1 && days(q[0], MADE) <= FEED) a.push(["Share count", big(o[1]), big(q[1]), true, `${gr(jump)}, report cover of ${when(q[0])}`]);
        if (c.m != null && c.m < 6 && (c.m0 == null || c.m0 >= 6)) a.push(["Cash runway", c.m0 == null ? "" : `${mon(Math.max(0, c.m0))} months at its report`, open(c) ? "Not known" : c.m < 0.95 ? "Under a month" : `${mon(c.m)} months`, true, "today"]);
        return a;
    };
    // companies that came into a saved search since the last visit, {search: [tickers]}
    let came2 = [],
        looked = false;
    const newcomers = async () => {
        if (!MEMBER || !kept.length || looked) return;
        const { found } = await ask(D.folder, "searches", { searches: kept.map((k) => Object.fromEntries(FILTERS.map((f, i) => [f, k.f[i]]))) });
        looked = true;
        came2 = kept.map((k, i) => {
            const now = found[i],
                old = k.made === MADE ? k.was : k.t;
            if (k.made !== MADE) Object.assign(k, { was: k.t || now, t: now, made: MADE });
            else if (!k.t) Object.assign(k, { t: now, was: now });
            return now.filter((t) => old && !old.includes(t));
        });
        store();
    };
    const searches = () =>
        kept.length
            ? `<section><h3>Saved Searches</h3><table><tbody>${kept
                  .map((k, i) => `<tr><td><button class="lk" data-view="${i}">${esc(k.n)}</button></td><td>${(came2[i] || []).length ? `<b>${came2[i].length} new</b>: ${came2[i].slice(0, 8).map((t) => `<button class="lk" data-go="${t}">${t}</button>`).join(", ")}` : '<span class="mu">Nobody new at the last update</span>'}</td></tr>`)
                  .join("")}</tbody></table></section>`
            : "";
    async function alerts() {
        if (!MEMBER) return void ($(".full").innerHTML = `<div class="alone">${join("What Your Companies Filed", "See every filing on new shares of the companies on your list, and who came into your saved searches.")}</div>`);
        try {
            await newcomers();
        } catch (error) {
            return lost(error, $(".full"));
        }
        if (S.v !== "al") return;
        const own = watched();
        if (!own.length) {
            $(".full").innerHTML = '<div class="alr"><h3>Alerts</h3><p class="nt">Here you see what your companies filed on new shares. Open a company and press Add, or paste tickers into the search of Companies.</p><button class="bt" data-v="co">Choose Companies</button>' + searches() + "</div>";
            return;
        }
        $(".full").innerHTML = '<p class="empty">One moment.</p>';
        try {
            await fulls(own.map((t) => by[t]));
        } catch (error) {
            lost(error, $(".full"));
            return;
        }
        if (S.v !== "al") return;
        const a = own.flatMap((t) => filed(by[t]).map((x) => [by[t], ...x])).sort((x, y) => (x[1] < y[1] ? 1 : x[1] > y[1] ? -1 : x[0].n.localeCompare(y[0].n))),
            fresh = (x) => seen != null && x[1] > seen,
            n = a.filter(fresh).length,
            say = ([c, , path, kind]) => {
                const words = c.d[path],
                    sale = c.sl.find((x) => x[3] === path);
                return kind === "merger" ? `<b>Finished a merger</b>${words ? `. ${esc(words)}` : ""}` : words ? esc(words) : sale ? (sale[1].startsWith("8-K") ? "Reported a private sale of shares" : sale[4] === 1 ? "Holders may resell shares" : `Filed on a sale of shares${sale[2] ? `, up to ${usd(sale[2])}` : ""}`) : kind === "agreement" ? "Signed an agreement that it had to report" : `Reported ${kind}`;
            };
        $(".full").innerHTML = `<div class="alr"><div class="alh"><h3>Alerts <small>what ${mine.length ? "My List" : "My Stocks"} filed on new shares in ${FEED} days</small></h3><p class="nt">${seen == null ? "From your next visit on, what is new is marked." : n ? `<b>${n} new</b> since you last looked.` : "Nothing new since you last looked."} ${own.length} ${own.length === 1 ? "company" : "companies"}, SEC filings up to ${when(NEWEST)}.</p></div>${searches()}<section class="first"><h3>Needs Attention First <small>what got worse, then the higher risk</small></h3><table><thead><tr><th>Company</th><th>12M Risk</th><th>Cash Runway</th><th>What Changed</th></tr></thead><tbody>${own
            .map((t) => [by[t], turned(by[t])])
            .sort(([x, a], [y, b]) => b.some((z) => z[3]) - a.some((z) => z[3]) || y.p - x.p)
            .map(([c, w]) => `<tr><td><button data-go="${c.t}">${who(c)}</button></td><td>${ch(c)}</td><td class="${c.m != null && c.m < 6 ? "up" : ""}">${c.m == null ? "Makes cash" : open(c) ? "Not known" : `${mon(c.m)}${c.m < 0.95 ? " month" : " months"}`}</td><td>${w.length ? w.map((x) => `<div>${x[0]}: ${x[1] ? `${x[1]} → ` : ""}<b class="${x[3] ? "up" : "dn"}">${x[2]}</b> <span class="mu">${x[4]}</span></div>`).join("") : `<span class="mu">${c.needs?.length ? `${esc(c.needs[0])}. ` : ""}No large change</span>`}</td></tr>`)
            .join("")}</tbody></table></section><h3 style="margin-top:22px">What They Filed</h3>${
            a.length
                ? `<table><thead><tr><th>Filed</th><th>Company</th><th>What It Says</th><th>12M Risk</th><th>Filing</th></tr></thead><tbody>${a
                      .map((x) => `<tr${fresh(x) ? ' class="fr"' : ""}><td>${when(x[1])}${fresh(x) ? ' <span class="new">New</span>' : ""}</td><td><button data-go="${x[0].t}">${who(x[0])}</button></td><td>${say(x)}</td><td>${ch(x[0])}</td><td><a href="${link(x[0], x[2])}" target="_blank" rel="noopener">Read It ↗</a></td></tr>`)
                      .join("")}</tbody></table>`
                : `<p class="empty">None of them filed on new shares in the last ${FEED} days.</p>`
        }</div>`;
        try {
            localStorage.setItem(SEEN, NEWEST);
        } catch {}
        $("#an").textContent = "";
    }
    async function compare() {
        if (!MEMBER) return void ($(".full").innerHTML = `${views()}<div class="alone">${join("Up to Six Companies Side by Side", "Compare their risk over the years, cash, sales of new shares, warrants and notes.")}</div>`);
        const a = S.cmp.map((t) => by[t]);
        try {
            await fulls(a);
        } catch (error) {
            lost(error, $(".full"));
            return;
        }
        if (S.v !== "cmp" || a.some((c) => !S.cmp.includes(c.t))) return;
        const signsOf = (c) =>
                    c.sg
                        .map((p, i) => [p, i])
                        .sort((x, y) => y[0] - x[0])
                        .slice(0, 2)
                        .filter((x) => x[0] > 0.1)
                        .map((x) => ["Losses", "Cash", "Debt", "Size", "Past growth", "Sale plans", "Private sales", "Promised shares", "Reverse split", "Listing notice"][x[1]])
                        .join(", ") || "None";
        const short = (c) => {
            const last = c.sd.find((x) => x[4] && !x[9]),
                why = signsOf(c);
            return `<ul class="sh">${[
                `${NAMES[c.l]} risk, ${pct(c.p)}`,
                why !== "None" && `Signs: ${why.toLowerCase()}`,
                c.m == null ? "Makes cash" : open(c) ? "Cash runway not known" : `Cash for ${c.m < 0.95 ? "under a month" : `${String(mon(c.m)).includes("+") ? "over 100" : `about ${mon(c.m)}`} months`}`,
                last ? `Sold ${{ notes: "notes", preferred: "preferred stock" }[last[8]] || "shares"}: ${usd(last[4])}, ${when(last[0])}` : c.dr ? `Sold at the market: ${usd(c.dr[1])}` : "No sale with clear terms in a year",
            ]
                .filter(Boolean)
                .map((x) => `<li>${x}</li>`)
                .join("")}</ul>`;
        };
        const list = (c, kind) => {
            const { all, rest } = held(c),
                own = all.filter((x) => x[0] === kind);
            return (
                [
                    ...own.slice(0, 5).map((x) => `${big(x[2])}${x[3] != null ? ` at ${x[3] < 0.05 ? "almost nothing" : dollars(x[3])}` : ""}${x[4] ? ` until ${x[4].length === 4 ? `about ${x[4]}` : my(new Date(x[4] + "T12:00Z"))}` : ""}`),
                    ...(own.length > 5 ? [`and ${own.length - 5} smaller`] : []),
                    ...rest.filter((x) => x[0] === kind || (kind === "notes" && x[0] === "convertible")).map((x) => `${big(x[1])}${x[2] ? " more" : ""}, no price named`),
                ].join("<br>") || "None named"
            );
        };
        const R = [
            ["In short", short],
            ["Risk"],
            ["Risk within 12 months", (c) => ch(c), (c) => c.p, 1],
            ["Why it changed", (c) => whyd(c) || "–"],
            ["Rating", (c) => `${NAMES[c.l]}<small class="to">${SPAN(c.l)}</small>`],
            ["Change in 3 months", COL.dp[2], (c) => c.dp, 1],
            ["Cash"],
            ["Market cap", (c) => usd(c.v)],
            ["Cash runway, months", (c) => (open(c) ? "Not known" : mon(c.m)), (c) => c.m ?? 1e9, -1],
            ["Reported cash plus money since", (c) => usd(c.cn)],
            ["Left today, our estimate", (c) => (c.u > 0 && c.m != null ? (open(c) ? "Not known" : usd(c.cn - (useOf(c) * days(c.end, MADE)) / 365)) : "–")],
            ["Cash burn in a year", COL.u[2]],
            ["Share count"],
            ["Shares, 1 year", (c) => gr(c.g), (c) => c.g, 1],
            ["Shares, 2 years", (c) => gr(c.g2), (c) => c.g2, 1],
            ["Money from shares"],
            ["Raised in a year", COL.ra[2]],
            [
                "Last sale",
                (c) => {
                    const x = c.sd.find((x) => x[8] === "sale" || x[8] === "private");
                    return x ? `${when(x[0])}${x[3] ? `, $${x[3].toFixed(2)} a share` : ""}` : "–";
                },
            ],
            ["Left of its ATM plan", (c) => (c.lf ? usd(c.lf) : "–")],
            ["Filed to sell in a year", COL.fs[2]],
            ["Filed to sell, of market cap", COL.fv[2], (c) => c.fv, 1],
            ["Last sale plan", COL.pl[2]],
            ["Private sales in a year", COL.pv[2]],
            ["What can still turn into shares"],
            ["Potential shares", COL.ad[2], (c) => c.ad, 1],
            ["Warrants", (c) => list(c, "warrants")],
            ["Notes that can turn into shares", (c) => list(c, "notes")],
            ["In its own words"],
            ["Doubts it can go on", (c) => (c.db ? (c.old ? "Before new money came" : '<span class="up">Yes</span>') : "No")],
            ["Its own words on cash", (c) => (c.la ? (says(c) > 4 ? `<b>About ${Math.round(says(c))} months longer than our estimate.</b> ` : "") + esc((c.la[0].startsWith("not ") ? "Not enough " : enough(c)) + c.la[0].replace(/^not /, "")) : "–")],
            ["Behind the rating"],
            [
                "Strongest signs",
                signsOf,
            ],
            ["Newest filing since its report", (c) => (c.si.length ? when(c.si[0][0]) : "–")],
            ["Newest report", (c) => `<a target="_blank" rel="noopener" href="${src(c)}">${when(c.end)} ↗</a>`],
        ];
        const all = a.flatMap((c) => c.h.map((x) => Date.parse(x[0]))),
            from = Math.min(...all),
            wide = Math.max(1, Math.max(...all) - from);
        const line = (c) => {
            const h = c.h; // the same dates and the same height, 0 to 100%, for all
            return `<svg width="150" height="40" viewBox="0 0 150 40" role="img" aria-label="Chance over the years"><path d="${h.map((x, i) => (i ? "L" : "M") + (((Date.parse(x[0]) - from) / wide) * 146 + 2).toFixed(1) + " " + (38 - x[1] * 36).toFixed(1)).join("")}" fill="none" stroke="var(--ink)" stroke-width="1.7"/>${c.sd
                .filter((x) => x[4] && !x[9] && Date.parse(x[0]) >= from && Date.parse(x[0]) <= from + wide)
                .map((x) => `<circle cx="${(((Date.parse(x[0]) - from) / wide) * 146 + 2).toFixed(1)}" cy="37" r="2.4" fill="var(--red)"><title>Sale of ${when(x[0])}</title></circle>`)
                .join("")}</svg>`;
        };
        $(".full").innerHTML =
            views() +
            `<div class="cmp" style="--n:${a.length}"><h3 style="margin-bottom:6px;flex-wrap:wrap">Compare <small>up to six. Bold: the highest risk of the row. Money raised and size aren't marked, as more isn't worse.</small><button class="bt" data-cmpcsv title="With a free account, 5 a month" style="margin-left:auto">↓ Excel</button><button class="bt" data-print>Print</button><input class="sel" id="cq" list="cl" placeholder="Add a company or ticker" style="width:230px"${a.length >= SIDE ? " disabled" : ""}><datalist id="cl"></datalist></h3>${
                a.length
                    ? `<table><thead><tr><th></th>${a.map((c) => `<th><div style="display:flex;align-items:center"><button data-go="${c.t}">${who(c)}</button><button data-rm="${c.t}" aria-label="Remove ${esc(c.n)}" style="margin-left:auto;width:32px;height:32px;text-align:center">✕</button></div></th>`).join("")}</tr></thead><tbody><tr><td>Risk over the years<small class="to">0 to 100%. Red: a sale in the last year</small></td>${a.map((c) => `<td style="height:54px">${line(c)}</td>`).join("")}</tr>${R.map(
                          ([n, f, k, d]) => {
                              if (!f) return `<tr class="gr"><th colspan="${a.length + 1}">${n}</th></tr>`;
                              const v = k && a.length > 1 ? a.map(k).filter((x) => x != null) : [],
                                  w = v.length > 1 ? (d > 0 ? Math.max(...v) : Math.min(...v)) : null;
                              return `<tr><td>${n}</td>${a.map((c) => `<td${w != null && k(c) === w ? ' class="wr"' : ""}>${f(c)}</td>`).join("")}</tr>`;
                          },
                      ).join("")}</tbody></table>`
                    : '<p class="empty">Add a company to start.</p>'
            }</div>`;
    }
    async function record() {
        if (D.year && !YEAR)
            try {
                await askYear();
            } catch (error) {
                return lost(error, $(".full"));
            }
        if (S.v !== "rec") return;
        const r = D.record,
            t = D.test,
            m = r.money,
            G = ["l0", "l1", "l2", "l3"],
            miss = m.missing;
        const out = (i) => {
            const k = (100 - miss[i]) / 100,
                a = [m.halved[i] * k, (100 - m.halved[i] - m.gained[i]) * k, m.gained[i] * k].map(Math.round);
            a.push(100 - a[0] - a[1] - a[2]);
            return `<div class="out">${a.map((v, j) => `<i style="width:${v}%;background:${["var(--red)", "color-mix(in srgb,var(--red) 30%,var(--surface))", "color-mix(in srgb,var(--gr) 45%,var(--surface))", "var(--c-stripe2)"][j]};color:${j ? "var(--ink)" : "#fff"}">${v}</i>`).join("")}</div>`;
        };
        const p0 = (x) => Math.round(x * 100),
            B = t.bins;
        // the corrected chance isn't drawn here: it was learned from these same results
        const X = (v) => 36 + v * 368,
            Y = (v) => 178 - v * 168;
        const bars =
            [0, 0.25, 0.5, 0.75, 1]
                .map((v) => `<line x1="36" x2="404" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="29" y="${Y(v) + 4}" text-anchor="end">${v * 100}</text><text x="${X(v)}" y="192" text-anchor="middle">${v * 100}</text>`)
                .join("") +
            `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(1)}" y2="${Y(1)}" stroke="var(--mut)" stroke-dasharray="3 3"/>` +
            B.map((b) => `<g><title>We said ${p0(b[4])}%, ${p0(b[5])}% came (${b[6].map(p0).join(" to ")}%), ${b[2].toLocaleString("en-US")} ratings of ${b[3].toLocaleString("en-US")} companies</title><line x1="${X(b[4])}" x2="${X(b[4])}" y1="${Y(b[6][0])}" y2="${Y(b[6][1])}" stroke="var(--ink)" stroke-width="1.5"/><circle cx="${X(b[4])}" cy="${Y(b[5])}" r="4" fill="var(--ink)"/></g>`).join("") +
            `<text x="222" y="208" text-anchor="middle">What we said, %</text><text x="10" y="94" text-anchor="middle" transform="rotate(-90 10 94)">What came, %</text>`;
        $(".full").innerHTML =
            `<div class="rec"><div><section><h3>${Q("right", "How Often We Were Right")}</h3><p class="nt" style="margin:2px 0 6px">${t.cases.toLocaleString("en-US")} ratings of ${t.companies.toLocaleString("en-US")} companies, made for each June 30 and December 31 from June 2017 to December 2025. Right means at least 25% more shares in the report a year later, after stock splits. The rules learned from ratings up to June 2016 and saw only what was filed by each day. All were made in 2026, so none was published at the time. Small: where the true figure lies with 95% certainty.</p><table><thead><tr><th>Rating</th><th>Added 25%+</th><th>Only After the Rating</th><th>Ratings</th><th>No Result</th></tr></thead><tbody>${[3, 2, 1, 0].map((i) => `<tr><td><i class="dot ${G[i]}"></i> ${NAMES[i]}<small class="to">${SPAN(i)}</small></td><td><b>${(r.levels[i].share * 100).toFixed(i ? 0 : 1)} of 100</b><small class="to">${t.levels[i].range.map((x) => (x * 100).toFixed(i ? 0 : 1)).join(" to ")}</small></td><td>${(t.after.shares[i] * 100).toFixed(i ? 0 : 1)}</td><td>${r.levels[i].cases.toLocaleString("en-US")}</td><td>${Math.round((t.levels[i].gone + t.levels[i].unclear) * 100)}%</td></tr>`).join("")}</tbody></table></section>
 <section><h3>Why Results Are Missing <small>of 100 ratings</small></h3><table><thead><tr><th>Reason</th>${[3, 2, 1, 0].map((i) => `<th>${NAMES[i]}</th>`).join("")}</tr></thead><tbody>${[
     ["Share counts can't be compared", "unclear"],
     ["Bought or merged", "bought"],
     ["Bankrupt", "bankrupt"],
     ["No later report for another reason", "other"],
 ]
     .map(([n, k]) => `<tr><td>${n}</td>${[3, 2, 1, 0].map((i) => `<td>${(t.missing[k][i] * 100).toFixed(1)}</td>`).join("")}</tr>`)
     .join("")}</tbody></table><p class="nt">These count neither as right nor as wrong. If every one of them had been wrong, Very High would be right in ${Math.round(r.levels[3].share * (1 - t.levels[3].gone - t.levels[3].unclear) * 100)} of 100.</p></section>
 <section><h3>Year by Year <small>added 25%+, of 100</small></h3><table><thead><tr><th>Rated In</th>${[3, 2, 1, 0].map((i) => `<th>${NAMES[i]}</th>`).join("")}</tr></thead><tbody>${r.years.map((y) => `<tr><td>${y.year}</td>${[3, 2, 1, 0].map((i) => `<td>${i === 3 ? "<b>" : ""}${p0(y.shares[i])}</td>`).join("")}</tr>`).join("")}</tbody></table></section></div>
 <div><section><h3>${Q("cal", "What We Said and What Came")}</h3><p class="nt" style="margin:2px 0 8px">Each dot is a group of ratings with a similar chance, its line the 95% range. On the dashed line, what we said is what came.</p><svg viewBox="0 0 420 214" style="width:100%" class="cal" role="img" aria-label="Said and came">${bars}</svg><p class="nt"></p><details class="nt"><summary>The Numbers</summary><table><thead><tr><th>We Said</th><th>What Came</th><th>95% Range</th><th>Ratings</th></tr></thead><tbody>${B.map((b) => `<tr><td>${p0(b[0])} to ${p0(b[1])}%</td><td>${p0(b[5])}%</td><td>${b[6].map(p0).join(" to ")}%</td><td>${b[2].toLocaleString("en-US")}</td></tr>`).join("")}</tbody></table></details><p class="nt">Most dots lie above the line, so the first formula was too low in the middle. Every chance in this tool is corrected with these results. The same correction learned from 2017 to 2020 also fit 2022 to 2025 better.</p></section>
 <section><h3>By Size of the Company <small>of 100</small></h3><table><thead><tr><th>Assets</th><th>Ratings</th><th>Did It, %</th><th>Very High Right, %</th><th>${Q("auc", "Right Order")}</th></tr></thead><tbody>${t.size.map((s) => `<tr><td>${s[0]}</td><td>${s[1].toLocaleString("en-US")}</td><td>${p0(s[2])}</td><td>${s[5] < 30 ? `<span class="mu">too few, ${s[5]}</span>` : `${p0(s[4])}<span class="mu of"> of ${s[5].toLocaleString("en-US")}</span>`}</td><td>${p0(s[3])}</td></tr>`).join("")}</tbody></table></section>
 <section><h3>By Industry <small>of 100</small></h3><table><thead><tr><th>Industry</th><th>Ratings</th><th>Did It, %</th><th>Very High Right, %</th><th>${Q("auc", "Right Order")}</th></tr></thead><tbody>${t.industry.map((s) => `<tr><td>${s[0]}</td><td>${s[1].toLocaleString("en-US")}</td><td>${p0(s[3])}</td><td>${s[5] < 30 ? '<span class="mu">too few</span>' : `${p0(s[4])}<span class="mu of"> of ${s[5].toLocaleString("en-US")}</span>`}</td><td>${p0(s[6])}</td></tr>`).join("")}</tbody></table></section>
 <section><h3>Against Simple Rules</h3><table><thead><tr><th>Rule</th><th>${Q("auc", "Right Order, of 100")}</th></tr></thead><tbody>${[
     ["Our rating", t.auc.all],
     ["Size, past growth and cash used", t.simple.loss],
     ["Size and past growth", t.simple.growth],
     ["Size alone", t.simple.size],
 ]
     .map((x, i) => `<tr><td>${i ? x[0] : `<b>${x[0]}</b>`}</td><td>${i ? p0(x[1]) : `<b>${p0(x[1])}</b>`}</td></tr>`)
     .join(
         "",
     )}</tbody></table></section><section><h3>What It Can't Tell You</h3><p class="nt" style="font-size:13px">Whether to buy or sell. Why the shares are added: a takeover paid in shares counts like a sale for cash. How well our newest step works: we now count money and shares that came after a report and leave out sales of bonds. The test above is without that step. How good it will be from now on.</p></section>
 <section><h3>Our Last Check Against Filings</h3><table><tbody><tr><td>Checked</td><td>January 2, 2027</td></tr><tr><td>Figures that matched, of 300</td><td>293</td></tr><tr><td>Share sales described right, of 50</td><td>31</td></tr></tbody></table><p class="nt">The other figures and sales were wrong or had no description. We are repairing the causes, and a larger check follows. Before you rely on a figure, open its filing.</p></section><section><h3>Ratings Published Before the Result</h3><table><tbody><tr><td>First saved</td><td>December 31, 2026</td></tr><tr><td>Results so far</td><td>None yet</td></tr><tr><td>First results</td><td>From the end of 2027</td></tr></tbody></table><p class="nt">Each week's ratings are saved with their date and never changed. Their hits and misses will stand here, apart from the test.</p></section></div>
 ${
     D.year
         ? `<div><div class="fil"><h3>Check Every Rating of 2024 <small>${YEAR.of.toLocaleString("en-US")}</small></h3><input id="rq" placeholder="Company" type="search" value="${esc(S.rq)}"><div class="pl">${Object.entries(
               RF,
           )
               .map(([k, v]) => `<button data-rf="${k}" aria-pressed="${S.rf === k}">${v} <small>${YEAR.counts[k].toLocaleString("en-US")}</small></button>`)
               .join("")}</div></div><div class="sc yr" id="yr"></div></div>`
         : ""
 }</div>`;
        if (D.year) yr(1);
    }
    let YEAR = null,
        turn3 = 0;
    const did = (y) => y[5] === "25% more",
        RF = { wrong: "Very High, Wrong", ok: "Very High, Right", miss: "Low, but It Happened", unk: "No Result", all: "All" },
        askYear = async () => {
            const mark = ++turn3,
                got = await ask(D.folder, "year", { kind: S.rf, q: S.rq });
            if (mark === turn3) YEAR = got;
            return mark === turn3;
        };
    async function yr(keep) {
        try {
            if (!keep && !(await askYear())) return;
        } catch (error) {
            return lost(error, $("#yr"));
        }
        if (!$("#yr")) return;
        $("#yr").innerHTML = `<table><thead><tr><th>Company</th><th>Rated On</th><th>Chance</th><th>Shares a Year Later</th></tr></thead><tbody>${YEAR.rows
            .map(
                (y) =>
                    `<tr><td><a target="_blank" rel="noopener" href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${y[1]}&type=10-" class="nm">${esc(y[0])}</a></td><td>${dt(y[2], 1)}</td><td>${pct(y[3])}</td><td>${did(y) || y[5] === "Less" ? (y[4] < 0.7 ? gr(y[4]) + ' <span class="mu" title="Most likely a merger of shares that we missed. We still count it as wrong">?</span>' : y[4] > 1.2 && y[4] < 1.3 ? "+" + ((y[4] - 1) * 100).toFixed(1) + "%" : gr(y[4])) : `<span class="mu">${y[5] === "No later report" ? "No report" : "Not comparable"}</span>`}</td></tr>`,
            )
            .join("")}</tbody></table>${YEAR.total > YEAR.rows.length ? `<p class="nt" style="padding:0 14px 12px">The first ${YEAR.rows.length} of ${YEAR.total.toLocaleString("en-US")}. Search for a name to see others.</p>` : ""}`;
    }
    // ---- frame
    const save = (n, rows) => {
        const q = (v) => {
                v = String(v ?? "");
                if (/^[=+\-@]/.test(v) && isNaN(v)) v = "'" + v;
                return /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
            },
            a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([rows.map((r) => r.map(q).join(",")).join("\n")], { type: "text/csv" }));
        a.download = n;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 4e3);
    };
    const CRC = (() => {
        const t = new Uint32Array(256);
        for (let i = 0; i < 256; i++) {
            let c = i;
            for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
            t[i] = c >>> 0;
        }
        return (b) => {
            let c = ~0;
            for (const x of b) c = t[(c ^ x) & 255] ^ (c >>> 8);
            return ~c >>> 0;
        };
    })();
    function zip(files) {
        const e = new TextEncoder(),
            parts = [],
            cen = [];
        let at = 0;
        const h = (v, a) => {
            const d = new DataView(new ArrayBuffer(a.reduce((x, y) => x + y, 0)));
            let o = 0;
            v.forEach((n, i) => {
                a[i] === 4 ? d.setUint32(o, n, true) : d.setUint16(o, n, true);
                o += a[i];
            });
            return new Uint8Array(d.buffer);
        };
        for (const [n, t] of files) {
            const N = e.encode(n),
                b = e.encode(t),
                c = CRC(b),
                head = [20, 0, 0, 0, 0x5c21, c, b.length, b.length, N.length, 0],
                w = [2, 2, 2, 2, 2, 4, 4, 4, 2, 2];
            parts.push(h([0x04034b50, ...head], [4, ...w]), N, b);
            cen.push(h([0x02014b50, 20, ...head, 0, 0, 0, 0, at], [4, 2, ...w, 2, 2, 2, 4, 4]), N);
            at += 30 + N.length + b.length;
        }
        const size = cen.reduce((a, x) => a + x.length, 0);
        return new Blob([...parts, ...cen, h([0x06054b50, 0, 0, files.length, files.length, size, at, 0], [4, 2, 2, 2, 2, 4, 4, 2])], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
    }
    // The browser makes the file, and fast_site/tables.js counts it: a free account has a few a month. The full list isn't given out
    const tell = (text) => {
        const box = Object.assign(document.createElement("div"), { className: "toast", textContent: text });
        box.setAttribute("role", "status");
        document.querySelectorAll(".toast").forEach((old) => old.remove());
        document.body.append(box);
        setTimeout(() => box.remove(), 8e3);
    };
    async function counted(of, table, button) {
        button.disabled = true;
        try {
            const answer = await fetch(`${SITE}/tables/${of}?table=${table}`, { method: "POST" });
            if (answer.status === 401) {
                location.href = "/account";
                return false;
            }
            const { left, most } = await answer.json();
            if (answer.status === 429) {
                tell(`You have used your ${most} downloads of this month. Files that you already downloaded still work, and new ones start on the 1st.`);
                return false;
            }
            if (!answer.ok) throw new Error(`${answer.status}`);
            tell(`Downloaded. You can download ${left || "no"} more ${left === 1 ? "file" : "files"} this month.`);
            return true;
        } catch (error) {
            console.error(error);
            tell("That didn't download. Check your connection and try again. It isn't counted twice.");
            return false;
        } finally {
            button.disabled = false;
        }
    }
    function excel(name, sheets) {
        const X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            col = (i) => (i > 25 ? String.fromCharCode(64 + Math.floor(i / 26)) : "") + String.fromCharCode(65 + (i % 26)),
            cell = (v, i, y) => {
                const c = col(i) + (y + 1);
                if (v == null || v === "") return "";
                const f = v && v.f;
                if (y && /^\d{4}-\d\d-\d\d$/.test(v)) return `<c r="${c}" s="4"><v>${Date.parse(v) / 864e5 + 25569}</v></c>`;
                if (f) return `<c r="${c}" s="${v.s || 0}"><f>${esc(f)}</f></c>`;
                const num = typeof v === "number" || (/^-?\d+(\.\d+)?$/.test(v) && i > 2);
                return num ? `<c r="${c}" s="${y ? (Math.abs(v) >= 1e3 ? 2 : 0) : 1}"><v>${v}</v></c>` : `<c r="${c}" t="inlineStr" s="${y ? 0 : 1}"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
            };
        const sheet = (R, w) =>
            X +
            `<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>${w.map((x, i) => `<col min="${i + 1}" max="${i + 1}" width="${x}" customWidth="1"/>`).join("")}</cols><sheetData>${R.map(
                (r, y) =>
                    `<row r="${y + 1}">${r
                        .map((v, i) => {
                            const x = cell(v, i, y);
                            return y && /^(12-month risk|Risk at|Change in)/.test(R[0][i]) ? x.replace(/ s="\d"/, ' s="3"') : x;
                        })
                        .join("")}</row>`,
            ).join("")}</sheetData>${R.length > 1 ? `<autoFilter ref="A1:${col(R[0].length - 1)}${R.length}"/>` : ""}</worksheet>`;
        const b = zip([
            [
                "[Content_Types].xml",
                X +
                    `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>${sheets.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("")}</Types>`,
            ],
            [
                "_rels/.rels",
                X +
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
            ],
            [
                "xl/workbook.xml",
                X +
                    `<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>${sheets.map((x, i) => `<sheet name="${x[0]}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets><calcPr fullCalcOnLoad="1"/></workbook>`,
            ],
            [
                "xl/_rels/workbook.xml.rels",
                X +
                    `<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${sheets.map((_, i) => `<Relationship Id="rId${i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}<Relationship Id="rId99" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`,
            ],
            [
                "xl/styles.xml",
                X +
                    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="5"><xf/><xf fontId="1" applyFont="1"/><xf numFmtId="3" applyNumberFormat="1"/><xf numFmtId="9" applyNumberFormat="1"/><xf numFmtId="14" applyNumberFormat="1"/></cellXfs></styleSheet>',
            ],
            ...sheets.map((x, i) => [`xl/worksheets/sheet${i + 1}.xml`, sheet(x[1], x[2])]),
        ]);
        const a = document.createElement("a");
        a.href = URL.createObjectURL(b);
        a.download = name;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 4e3);
    }
    const NOTES = [
        ["Column", "What it is"],
        ["12-month risk", "Estimated chance, 0 to 1, of at least 25% more shares within a year. It counts money and shares that came after the newest report, where a filing names them."],
        ["Risk at its last report", "The same without what came after the report."],
        ["Change in 3 months", "In points of 100, divided by 100."],
        ["Cash runway today, months", "Cash, less what was used since, divided by the use of the last four quarters with equipment. Not known means that the reported cash alone would be gone by now at that pace. Empty means that operations bring in cash."],
        ["Shares today, without splits", "Count on the cover of the newest report, with splits and named sales since. Companies with several kinds of shares can have more."],
        ["Filed to sell in a year", "What filings allow, not what was sold."],
        ["Raised in a year", "Money from new shares, warrants, preferred stock and notes that can turn into shares in the year up to the newest report, from the cash flow statement, and what later filings name. Where its sales have no usual name there: all money from financing, loans too, less what was paid back."],
        ["Potential shares", "Options, warrants and notes that can turn into shares, as reported, with the warrants of newer sales."],
        ["Calculated on", MADE],
        ["Prices of", D.priced],
        ["Version of the estimate", "December 31, 2026. The chances were learned from ratings up to June 2016 and corrected with the results of 2017 to 2025."],
        ["Source", `SEC filings up to ${dt(NEWEST, 1)}. For information only, not investment advice.`],
    ];
    const SALES = ["Ticker", "Company", "Kind", "Date", "Shares", "Price", "Raised", "Warrants", "Warrant price, lowest", "Fits its share count", "Link"],
        sold = (a) => [
            SALES,
            ...a
                .flatMap((c) => c.sd.map((x) => [c, x]))
                .map(([c, x]) => [
                    c.t,
                    c.n,
                    { sale: "Public", private: "Private", notes: "Notes", preferred: "Preferred" }[x[8]],
                    x[0],
                    x[2],
                    x[3],
                    x[4],
                    x[6]?.[0],
                    x[6] ? Math.min(...x[6][1]) : "",
                    x[9] ? "No" : "Yes",
                    link(c, x[1]),
                ]),
        ];
    const book = (n, a) =>
        excel(n, [
            ["Companies", [HEAD, ...a.map(row)], HEAD.map((h, i) => (i === 1 ? 30 : i === HEAD.length - 1 ? 60 : Math.max(10, Math.min(24, h.length))))],
            ["Sales in a Year", sold(a), [9, 30, 9, 12, 14, 10, 14, 14, 14, 14, 70]],
            ["What the Columns Mean", NOTES, [32, 120]],
        ]);
    const HEAD = [
            "Ticker",
            "Company",
            "Industry",
            "Rating",
            "12-month risk",
            "Change in 3 months",
            "Why it changed",
            "Cash runway today, months",
            "Cash, with what came since",
            "Cash burn of operations",
            "Equipment",
            "Shares today, without splits",
            "Shares vs 1 year ago",
            "Shares vs 2 years ago",
            "Filed to sell in a year",
            "Last sale plan",
            "Private sales in a year",
            "Potential shares",
            "Reported cash alone lasts to about",
            "Newest report",
            "Newest filing since its report",
            "Risk at its last report",
            "Raised in a year",
            "Doubts it can go on",
            "Its own words on cash",
            "Left of its ATM plan",
            "Source",
        ],
        row = (c) => [
            c.t,
            c.n,
            c.i,
            NAMES[c.l],
            c.p,
            c.dp?.toFixed(3),
            whyd(c),
            open(c) ? "Not known" : c.m?.toFixed(1),
            c.cn,
            c.u,
            c.k,
            Math.round(c.now),
            c.g,
            c.g2?.toFixed(3),
            c.fs || "",
            c.pl,
            c.pv,
            c.ml == null ? "" : Math.round(c.ml),
            c.mt == null ? "" : runDate(c).toISOString().slice(0, 7),
            c.end,
            c.si[0]?.[0],
            c.pr0,
            c.ra || "",
            c.db ? "Yes" : "No",
            c.la?.[0] || "",
            c.lf || "",
            src(c),
        ];
    function draw() {
        root.querySelectorAll("nav [data-v]").forEach((b) => b.setAttribute("aria-selected", b.dataset.v === (S.v === "tab" || S.v === "cmp" ? "co" : S.v)));
        app.classList.toggle("one", S.v === "co" && !!S.phone);
        app.dataset.s = S.seg;
        const w = $("#w");
        if (S.v === "co") {
            if (!$(".work")) {
                w.innerHTML = `<div class="work"><div class="bk"><button data-back>← Back</button><b></b></div><div class="seg">${["Overview", "Cash and Filings", "What If"].map((n, i) => `<button data-seg="${i}">${n}</button>`).join("")}</div><div class="list"></div><div class="mid"></div><div class="rt"></div></div>`;
            }
            side();
            company();
            seg();
        } else {
            w.innerHTML = '<div class="full" style="height:100%"></div>';
            ({ ov: overview, tab: wide, off: offerings, cmp: compare, al: alerts, rec: record })[S.v]();
        }
        picks();
        badge();
        keepView();
    }
    const seg = () => {
        app.dataset.s = S.seg;
        root.querySelectorAll("[data-seg]").forEach((b) => b.setAttribute("aria-selected", +b.dataset.seg === S.seg));
    };
    // The address holds the company, tab, filters and comparison, so that it can be sent to others
    const LAST_VIEW = "offherd:dilution-view",
        USUAL = { g: 3, ind: "", cash: "", plan: "", val: "", more: "", m0: "", m1: "", v0: "", v1: "" };
    const place = () => {
        const q = new URLSearchParams();
        if (S.v === "co") q.set("company", S.t);
        else q.set("view", S.v);
        if (S.v === "cmp" && S.cmp.length) q.set("with", S.cmp.join("."));
        if (S.v === "co" || S.v === "tab") FILTERS.filter((k) => S[k] !== USUAL[k] && !(/^[mv]\d$/.test(k) && S[k[0] === "m" ? "cash" : "val"] !== "own")).forEach((k) => q.set(k, S[k] ?? "all"));
        return `${location.pathname}?${q}`;
    };
    const keepView = () => {
        if (innerWidth >= 900 || S.v !== "co") history.replaceState(history.state, "", place());
        else if (!S.phone) history.replaceState(history.state, "", `${location.pathname}?view=co`);
        try {
            localStorage.setItem(LAST_VIEW, JSON.stringify({ v: S.v, t: S.t, cmp: S.cmp, f: now(), auto: S.auto }));
        } catch {}
    };
    const address = (t) => {
        const u = place(),
            was = history.state || {};
        if (innerWidth < 900) {
            const inside = was.dilution && was.dilution !== "list" && !was.dilution.startsWith("v:"); // another company is open already
            if (!inside) history.replaceState({ ...was, dilution: "list" }, "");
            (inside ? history.replaceState : history.pushState).call(history, { ...was, dilution: t }, "", u);
        } else history.replaceState({ ...was, dilution: t }, "", u);
    };
    const again = async () => {
        keepView();
        if (S.v === "tab") await wide();
        else await side();
        $("#say").textContent = `${A.total} of ${OF} companies`;
        if (S.v === "co" && innerWidth >= 900 && A.rows.length && !A.here) {
            S.t = A.rows[0].t;
            A.here = true;
            side(1);
            company();
        }
    };
    // companies that the server hasn't told of yet, such as one of a saved search
    const learn = async (a) => {
        const more = a.filter((t) => !by[t]);
        if (more.length) (await ask(D.folder, "start", { names: more.slice(0, 500) })).known.forEach(know);
    };
    const add = (t) => {
            S.cmp.push(t);
            keepView();
            compare();
            picks();
        },
        // names for what is typed into Compare
        suggest = async (q) => {
            const found = (await ask(D.folder, "list", { g: null, q, s: "v", d: -1 }).catch(() => ({ rows: [] }))).rows.map(know);
            if ($("#cl")) $("#cl").innerHTML = found.slice(0, 12).map((c) => `<option value="${c.t}">${esc(c.n)}</option>`).join("");
            return found;
        };
    let opened = 0;
    const top = () => {
            const y = scrollY + host.getBoundingClientRect().top - parseFloat(getComputedStyle(host).getPropertyValue("--bar-full")) * 16;
            if (scrollY > y) scrollTo(0, y);
        },
        toList = () => {
            opened = 0;
            S.phone = 0;
            app.classList.remove("one");
            if (S.y != null && innerWidth < 900) {
                scrollTo(0, S.y);
                requestAnimationFrame(() => setTimeout(() => S.v === "co" && !S.phone && scrollTo(0, S.y))); // some browsers set their own place after this
            }
        };
    const pick = (t) => {
        if (!by[t]) return void learn([t]).then(() => by[t] && pick(t));
        const was = S.phone && S.v === "co",
            y = scrollY; // before the list goes, as the page gets shorter then
        S.t = t;
        S.home = 0;
        S.phone = 1;
        opened = 1;
        S.seg = 0;
        if (S.v !== "co") {
            if (innerWidth < 900) {
                // so that Back leads to the tab it was opened from
                history.replaceState({ ...history.state, dilution: `v:${S.v}` }, "");
                S.v = "co";
                history.pushState({ ...history.state, dilution: t }, "", place());
            }
            S.v = "co";
            draw();
            if (innerWidth < 900) top();
            return;
        }
        root.querySelectorAll(".list tr.me").forEach((x) => x.classList.remove("me"));
        $(`.list tr[data-t="${CSS.escape(t)}"]`)?.classList.add("me");
        address(t); // while the list stands, so that the browser notes its place
        app.classList.add("one");
        company();
        seg();
        $(".mid").scrollTop = 0;
        $(".rt").scrollTop = 0;
        if (innerWidth < 900) {
            if (!was) S.y = y;
            top();
        }
    };
    root.addEventListener("click", (e) => {
        if (e.target.closest(".tick")) return;
        const held = e.target.closest("button"),
            [, mark] = (held?.cloneNode(false).outerHTML.match(/ (data-[a-z0-9]+(?:="[^"]*")?)/) || []),
            twin = () => mark && !root.activeElement && root.querySelector(`button[${mark}]`)?.focus({ preventScroll: true });
        if (mark && held === root.activeElement) setTimeout(twin);
        const b = e.target.closest("button,tr[data-t],tr[data-deal],a");
        const pop = $(".pop");
        if (!b || b.dataset.q === undefined) pop.hidden = true;
        if (!b) return;
        const d = b.dataset;
        if (d.q) {
            const [n, x] = TERMS[d.q];
            pop.innerHTML = `<b>${n}.</b> ${x}`;
            pop.hidden = false;
            const r = b.getBoundingClientRect();
            pop.style.left = Math.max(8, Math.min(r.left, innerWidth - 312)) + "px";
            pop.style.top = (r.bottom + pop.offsetHeight + 10 > innerHeight ? r.top - pop.offsetHeight - 6 : r.bottom + 6) + "px";
            e.stopPropagation();
            return;
        }
        if ("retry" in d) {
            draw();
            return;
        }
        if ("ours" in d) {
            mine = [...new Set([...mine, ...ours()])];
            try {
                localStorage.setItem(LIST, JSON.stringify(mine));
            } catch {}
            keep();
            again();
            return;
        }
        if ("cols" in d) {
            S.cols = !S.cols;
            return wide();
        }
        if ("warr" in d) {
            OFF.warr = !OFF.warr;
            return offerings();
        }
        if (d.deal) {
            const x = F.rows.find((y) => y.path === d.deal);
            OFF.at = OFF.at === d.deal ? null : d.deal;
            offerings(2);
            if (OFF.at && !x.c.full) full(x.c).then(() => S.v === "off" && OFF.at === d.deal && offerings(2), () => S.v === "off" && failed($(".off .dl td")));
            return;
        }
        if (d.osort) {
            if (OFF.s === d.osort) OFF.up = !OFF.up;
            else Object.assign(OFF, { s: d.osort, up: ["n", "k", "st"].includes(d.osort) });
            return offerings(1);
        }
        if ("omine" in d) {
            OFF.mine = !OFF.mine;
            return offerings();
        }
        if ("omore" in d) {
            OFF.n += 300;
            return offerings(1);
        }
        if ("allcols" in d) {
            chosen = [...WIDE];
            try {
                localStorage.setItem(COLUMNS, JSON.stringify(chosen));
            } catch {}
            return wide();
        }
        if (d.t) pick(d.t);
        else if (d.go) pick(d.go);
        else if (d.v) {
            S.v = d.v;
            S.phone = 0;
            S.zoned = 0; // whether only the companies of one level were asked for, without one's own above them
            draw();
            if (innerWidth < 900) top();
        } else if (d.sort) {
            if (S.s === d.sort) S.d *= -1;
            else {
                S.s = d.sort;
                S.d = ["n", "m", "i"].includes(d.sort) ? 1 : -1;
            }
            again();
        } else if ("g" in d) {
            S.auto = 0;
            S.mine = 0;
            S.q = "";
            S.g = d.g === "" ? null : levels(String(S.g ?? "").includes(d.g) ? String(S.g).replace(d.g, "") : String(S.g ?? "") + d.g);
            if (d.g === "") S.mine = 0;
            again();
        } else if ("mine" in d) {
            S.mine = S.mine ? 0 : 1;
            S.q = "";
            if (S.mine) {
                S.s = "urg";
                S.d = -1;
            }
            again();
        } else if ("addall" in d) {
            const more = A.some || [];
            mine = [...new Set([...mine, ...more])];
            try {
                localStorage.setItem(LIST, JSON.stringify(mine));
            } catch {}
            learn(more).then(keep);
            S.q = "";
            S.mine = 1;
            S.s = "urg";
            S.d = -1;
            again();
        } else if ("keepview" in d) {
            kept = [...kept, { n: named(), f: now(), o: [S.s, S.d], made: MADE }].slice(-6);
            store();
            looked = false;
            again();
        } else if ("unview" in d) {
            kept.splice(+d.unview, 1);
            store();
            again();
        } else if ("view" in d) {
            FILTERS.forEach((k, i) => (S[k] = kept[+d.view].f[i]));
            if (kept[+d.view].o) [S.s, S.d] = kept[+d.view].o;
            Object.assign(S, { mine: 0, q: "" });
            if (S.v !== "co" && S.v !== "tab") return root.querySelector('nav [data-v="co"]').click();
            again();
        } else if ("reset" in d) {
            Object.assign(S, { g: null, ind: "", cash: "", plan: "", val: "", more: "", q: "", mine: 0 });
            again();
        } else if ("open" in d) {
            S.open = !S.open;
            side(1);
        } else if ("cmpcsv" in d) {
            const some = S.cmp.map((t) => by[t]);
            if (some.length) counted([...S.cmp].sort().join("_"), "share-dilution-risk-compare", b).then((yes) => yes && book("compare.xlsx", some));
        } else if ("one" in d) {
            const c = by[S.t];
            counted(c.t, "share-dilution-risk", b).then((yes) => yes && excel(c.t + ".xlsx", [
                ["Figures", [["Figure", "", "", "Value"], ...HEAD.map((h, i) => [h, "", "", row(c)[i]])], [34, 2, 2, 40]],
                ["Sales in a Year", sold([c]), [9, 24, 9, 12, 14, 10, 14, 14, 14, 14, 70]],
                ["Warrants and Notes", [["Kind", "Name", "Counted on", "Shares", "Price", "Until", "Dollars owed"], ...(c.wl ? [...c.wl[0].map((x) => [x[0] === "notes" ? "Note" : "Warrant", x[1], x[5], x[2], x[3], x[4], x[6]]), ...Object.entries(c.wl[1]).map(([k, v]) => ["Total in the report", k, c.end, Math.round(v * c.kk)])] : [])], [20, 50, 12, 16, 10, 12, 16]],
                ...(c.am?.length ? [["Sold at the Market", [["Quarter to", "Report", "Worked out from two reports", "Shares", "Average price", "Dollars"], ...c.am.map((x) => [x[0], link(c, x[4]), x[3] && x[1] ? "yes" : "", x[1], x[1] ? x[2] / x[1] : null, x[2]])], [12, 70, 26, 16, 14, 16]]] : []),
                ["Share Counts", [["On", "Report", "", "Shares"], ...c.q.map((x) => [x[0], x[2] ? SEC + c.cik + "/" + x[2] : "", "", x[1]])], [12, 70, 2, 16]],
                ["Risk", [["On", "", "", "12-month risk", "Shares a year later, times"], ...c.h.map((x) => [x[0], "", "", x[1], x[2]])], [12, 2, 2, 10, 26]],
                ["Filings", [["On", "Form", "Link", "Up to dollars", "What it says"], ...c.sl.map((x) => [x[0], x[1], link(c, x[3]), x[2], c.d[x[3]]])], [12, 10, 70, 16, 80]],
                ["What the Columns Mean", NOTES, [32, 120]],
            ]));
        } else if ("star" in d) {
            mine = mine.includes(S.t) ? mine.filter((x) => x !== S.t) : [...mine, S.t];
            try {
                localStorage.setItem(LIST, JSON.stringify(mine));
            } catch {}
            keep();
            company();
            side(1);
        } else if ("cmp" in d) {
            if (S.cmp.includes(S.t)) S.cmp = S.cmp.filter((x) => x !== S.t);
            else if (S.cmp.length < SIDE) S.cmp.push(S.t);
            else {
                S.cmp.shift();
                S.cmp.push(S.t);
            }
            picks();
            company();
        } else if ("again" in d) {
            const t = $(".rt").scrollTop;
            right(by[S.t]);
            $(".rt").scrollTop = t;
        } else if ("allw" in d) {
            S.allw = S.t;
            const t = $(".rt").scrollTop;
            right(by[S.t]);
            $(".rt").scrollTop = t;
        } else if ("allf" in d) {
            S.allf = S.t;
            const t = $(".rt").scrollTop;
            right(by[S.t]);
            $(".rt").scrollTop = t;
        } else if ("simcmp" in d) {
            S.cmp = [
                S.t,
                ...by[S.t].alike
                    .slice(0, 3)
                    .map((c) => c.t),
            ];
            S.v = "cmp";
            draw();
        } else if (d.rm) {
            S.cmp = S.cmp.filter((x) => x !== d.rm);
            keepView();
            compare();
            picks();
        } else if (d.rf) {
            S.rf = d.rf;
            root.querySelectorAll("[data-rf]").forEach((x) => x.setAttribute("aria-pressed", x.dataset.rf === d.rf));
            yr();
        } else if ("report" in d) report(by[S.t]);
        else if ("unreport" in d) {
            app.classList.remove("reporting");
            $(".rep").remove();
        } else if ("home" in d) {
            S.home = 1;
            company();
            side(1);
            $(".mid").scrollTop = 0;
            if (innerWidth < 900) opened ? history.back() : toList();
        } else if ("play" in d) play(b);
        else if (d.zone) {
            Object.assign(S, { v: "co", phone: 0, zoned: 1, g: +d.zone, auto: 0, ind: "", cash: "", plan: "", val: "", more: "", q: "", mine: 0 });
            draw();
            if (innerWidth < 900) scrollTo(0, 0);
        } else if ("look" in d) {
            Object.assign(S, { v: "co", phone: 0, zoned: 0, home: 1 });
            draw();
            if (innerWidth < 900) scrollTo(0, 0);
        } else if ("torec" in d) {
            S.v = "rec";
            draw();
            scrollTo(0, 0);
        } else if ("allown" in d) {
            S.allown = 1;
            if (S.home) company();
            side(1);
        } else if ("fold" in d) {
            const el = b.closest("[data-key]"),
                shut = !el.classList.contains("folded");
            folded(el, shut);
            unfolded[d.fold] = shut ? 0 : 1;
            try {
                localStorage.setItem(FOLDS, JSON.stringify(unfolded));
            } catch {}
            if (d.fold === "history" && !shut) chart(by[S.t]);
        } else if ("back" in d) {
            if (opened) history.back();
            else toList();
        } else if ("ocols" in d) {
            OFF.cols = !OFF.cols;
            offerings(2);
        } else if ("print" in d) print();
        else if (d.seg) {
            S.seg = +d.seg;
            seg();
            $(".rt").scrollTop = 0;
            if (innerWidth < 900) top();
            if (S.seg === 0) chart(by[S.t]);
        }
    });
    let pause = 0;
    root.addEventListener("input", (e) => {
        if (e.target.id === "oq") {
            OFF.q = e.target.value;
            clearTimeout(pause);
            pause = setTimeout(() => offerings(1), 200);
            return;
        }
        const i = e.target;
        if (i.id === "ovq") {
            clearTimeout(pause);
            pause = setTimeout(search, 200);
        } else if (i.id === "q") {
            S.q = i.value.trim();
            clearTimeout(pause);
            pause = setTimeout(async () => {
                if (S.v !== "tab") return side();
                const before = $("#q"),
                    [typed, p] = [before?.value, before?.selectionStart];
                await wide();
                if (!$("#q") || $("#q") === before) return;
                $("#q").value = typed;
                $("#q").focus();
                $("#q").setSelectionRange(p, p);
            }, 200);
        } else if (i.dataset.f) {
            S[i.dataset.f] = i.value;
            if (i.value && S.auto) {
                S.g = null;
                S.auto = 0;
            }
            if (i.dataset.f === "more" && (i.value === "up" || i.value === "down")) {
                S.s = "dp";
                S.d = i.value === "up" ? -1 : 1;
            }
            again();
        } else if (i.id === "r1") {
            $("#o1").value = Number((((i.value / 1000) * W.mx) / 1e6).toPrecision(2));
            what();
        } else if (i.id === "o1") {
            $("#r1").value = Math.min(1000, ((i.value * 1e6) / W.mx) * 1000);
            what();
        } else if (/^r[2-5]$/.test(i.id)) {
            $("#o" + i.id[1]).value = i.value;
            what();
        } else if (/^o[2-5]$/.test(i.id)) {
            $("#r" + i.id[1]).value = i.value;
            what();
        } else if (i.id === "rq") {
            S.rq = i.value;
            clearTimeout(pause);
            pause = setTimeout(yr, 200);
        } else if (i.id === "cq") {
            const t = i.value.trim().toUpperCase();
            if (by[t] && !S.cmp.includes(t) && S.cmp.length < SIDE && e.inputType !== "insertText") add(t);
            else suggest(i.value.trim());
        }
    });
    root.addEventListener("change", (e) => {
        const i = e.target;
        if (i.dataset.tick) {
            const t = i.dataset.tick;
            if (i.checked && S.cmp.length >= SIDE) root.querySelectorAll(`[data-tick="${CSS.escape(S.cmp.shift())}"]`).forEach((x) => (x.checked = false));
            S.cmp = i.checked ? [...S.cmp, t] : S.cmp.filter((x) => x !== t);
            picks();
            $("#tk").hidden = !S.cmp.length;
            $("#tk").textContent = `Compare ${S.cmp.length} Selected`;
            keepView();
            return;
        }
        if (i.dataset.ocol) {
            const now = ledCols().map((x) => x[0]);
            picked = i.checked ? [...now, i.dataset.ocol] : now.filter((k) => k !== i.dataset.ocol);
            try {
                localStorage.setItem(DEALCOLS, JSON.stringify(picked));
            } catch {}
            offerings(2);
            return;
        }
        if (i.dataset.col) {
            const k = i.dataset.col;
            chosen = i.checked ? [...shownCols(), k] : shownCols().filter((x) => x !== k);
            if (S.s === k && !i.checked) S.s = "p";
            try {
                localStorage.setItem(COLUMNS, JSON.stringify(chosen));
            } catch {}
            const at = $(".full .sc").scrollLeft;
            wide();
            $(".full .sc").scrollLeft = at;
            $(`[data-col="${k}"]`).focus();
            return;
        }
        if (i.dataset.o) {
            OFF[i.dataset.o] = i.value;
            OFF.n = 150;
            return offerings();
        }
        if (!i.dataset.r) return;
        S[i.dataset.r] = i.value;
        again();
    });
    on(document, "keydown", (e) => {
        const at = e.composedPath()[0];
        if (at.id === "cq" && e.key === "Enter") {
            const v = at.value.trim();
            if (v) suggest(v).then((a) => a[0] && add((a.find((c) => c.t === v.toUpperCase()) || a[0]).t));
            return;
        }
        if (at.id === "ovq" && e.key === "Enter") {
            clearTimeout(pause);
            search().then(() => $(".ovr [data-go]")?.click());
            return;
        }
        if (at.id === "q" && e.key === "Enter") {
            clearTimeout(pause);
            S.q = at.value.trim();
            fetchRows().then((ok) => ok && A.rows[0] && pick((A.rows.find((c) => c.t === S.q.toUpperCase()) || A.rows[0]).t));
            return;
        }
        if (e.key === "Escape") $(".pop").hidden = true;
        // a table is one stop for Tab: the arrows go through its rows and Enter opens one
        if (at.tagName === "TR" && root.contains(at)) {
            const next = e.key === "ArrowDown" ? "nextElementSibling" : e.key === "ArrowUp" ? "previousElementSibling" : "";
            if (next && (S.v !== "co" || innerWidth < 900)) {
                let row = at[next];
                while (row && row.tabIndex === -1 && !row.hasAttribute("tabindex")) row = row[next];
                if (row) {
                    e.preventDefault();
                    at.tabIndex = -1;
                    row.tabIndex = 0;
                    row.focus();
                }
                return;
            }
            if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                const deal = at.dataset.deal;
                at.click();
                if (deal) $(`tr[data-deal="${CSS.escape(deal)}"]`)?.focus();
                return;
            }
        }
        if (/INPUT|SELECT|TEXTAREA/.test(at.tagName) || e.metaKey || e.ctrlKey || e.altKey || (at !== document.body && !root.contains(at))) return;
        if (e.key === "/") {
            e.preventDefault();
            ($("#q") || $("#ovq"))?.focus();
        }
        if ((e.key === "ArrowDown" || e.key === "ArrowUp") && S.v === "co") {
            const a = rows(),
                i = a.findIndex((c) => c.t === S.t) + (e.key === "ArrowDown" ? 1 : -1);
            if (a[i]) {
                e.preventDefault();
                pick(a[i].t);
                app.classList.remove("one");
                $(`.list tr[data-t="${CSS.escape(a[i].t)}"]`)?.scrollIntoView({ block: "nearest" });
            }
        }
    });
    let growing = false;
    const grow = async (b) => {
        const most = Math.min(A.total, A.most || Infinity);
        if (growing || A.rows.length >= most) return;
        growing = true;
        const mark = turn;
        try {
            const more = await ask(D.folder, "list", { ...question(), from: A.rows.length });
            if (mark !== turn || !b.isConnected) return;
            A.rows.push(...more.rows.map(know));
            const t = b.scrollTop;
            b.innerHTML = table(S.v === "tab" ? shownCols() : S.more === "up" || S.more === "down" ? ["n", "p", "dp", "m"] : ["n", "p", "v", "m"], A.rows) + end();
            b.scrollTop = t;
        } catch (error) {
            console.error(error); // the next turn of the wheel asks again
        } finally {
            growing = false;
        }
    };
    root.addEventListener(
        "scroll",
        (e) => {
            const b = e.target;
            if (b.dataset && "more" in b.dataset && b.scrollTop + b.clientHeight > b.scrollHeight - 300) grow(b);
        },
        true,
    );
    on(window, "popstate", (e) => {
        const t = e.state?.dilution;
        if (t === undefined) return;
        if (t.startsWith("v:")) {
            S.v = t.slice(2);
            S.phone = opened = 0;
            draw();
        } else if (t === "list") {
            if (S.v === "co") toList();
        } else if ((by[t] && t !== S.t) || !S.phone || S.home) {
            S.t = t;
            S.home = 0;
            S.phone = 1;
            opened = 1;
            S.v = "co";
            draw();
        }
    });
    on(window, "resize", () => {
        if (S.v === "co" && $(".cht") && by[S.t].full) chart(by[S.t]);
    });
    on(window, "scroll", () => {
        if (innerWidth < 900 && S.v === "co" && !app.classList.contains("one") && host.getBoundingClientRect().bottom < innerHeight + 600) grow($(".list .sc"));
    });
    const tab = wish.get("view");
    S.g = 3;
    S.auto = 1;
    const known = { ind: (v) => INDS.includes(v) || v === "!Medicines", cash: (v) => v in CASH, plan: (v) => v in PLANS, val: (v) => v in VAL, more: (v) => v in MORE };
    const filter = (k, v) => {
        if (k === "g") S.g = /^[0-3]{1,4}$/.test(v) ? levels(String(v)) : null;
        else if (known[k] ? known[k](String(v)) : /^\d*\.?\d*$/.test(v)) S[k] = String(v);
    };
    const asks = FILTERS.filter((k) => wish.has(k));
    if (asks.length) {
        S.auto = 0;
        asks.forEach((k) => filter(k, wish.get(k)));
    } else if (last && !asked && !tab) {
        S.auto = last.auto;
        FILTERS.forEach((k, i) => last.f?.[i] !== "" && filter(k, last.f?.[i]));
    }
    if (by[asked]) {
        S.t = asked;
        S.phone = 1;
    } else if (asked && /^[A-Z][A-Z.-]{0,6}$/.test(asked)) S.q = asked; // a company we don't rate: the list says so
    else if (last && by[last.t] && !tab) S.t = last.t;
    if (!by[S.t] || (!asked && !mayRead(by[S.t]))) S.t = START.example;
    S.cmp = (wish.get("with")?.toUpperCase().split(".") || last?.cmp || []).filter((t) => by[t]).slice(0, SIDE);
    if ([...tabs.map(([key]) => key), "tab", "cmp"].includes(tab)) S.v = tab;
    else if (asked || asks.length) S.v = "co";
    S.home = by[asked] || !watched().length ? 0 : 1;
    draw();
}
