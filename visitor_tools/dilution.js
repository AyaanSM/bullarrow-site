// The page Share Dilution Risk: a list of every rated company with filters, one company with its evidence, a what-if, a comparison and our record.
//
// dilution_view.py makes the files: one line for each company in list.json, its details in one of the drawers. docs/new-shares.md says what the short
// names of the fields mean. All of it stands in a shadow root, so that its styles and those of the site stay apart.

const STYLES = "/* dilution.css */"; // put in by dilution_view.py
const DRAWERS = 64;
const files = new Map();
const load = (address) => {
    if (!files.has(address))
        files.set(
            address,
            fetch(address)
                .then((answer) => {
                    if (!answer.ok) throw new Error(`${address}: ${answer.status}`);
                    return answer.json();
                })
                .catch((error) => {
                    files.delete(address);
                    throw error;
                }),
        );
    return files.get(address);
};
const drawer = (ticker) => [...ticker].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 65536, 0) % DRAWERS; // the same as in dilution_view.py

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
        ["co", "Companies"],
        ["tab", "Full Table"],
        ["off", "Offerings"],
        ["cmp", 'Compare <span id="cn"></span>'],
        ["al", 'Alerts <span id="an"></span>'],
        ["rec", "Track Record"],
    ];
    const made = new Date(`${data.made}T12:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
    root.innerHTML = `<style>${STYLES}</style><div id="app"><header class="top"><slot name="title"></slot><nav aria-label="Parts of Share Dilution Risk">${tabs.map(([key, name]) => `<button data-v="${key}"${key === "tab" ? ' class="tabv"' : ""}>${name}</button>`).join("")}</nav><span class="d">SEC filings up to ${made} · For information only, not investment advice</span></header><main id="w"><p class="empty">Loading every rated company…</p></main></div><p class="days"></p><p class="sr" id="say" role="status"></p><div class="pop" role="status" hidden></div>`;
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
    const SITE = D.folder.split("/newshares/")[0];
    // What listens outside of the tool ends with it, as the site draws other pages without loading anew
    const on = (place, name, run) => {
        const listen = (event) => (host.isConnected ? run(event) : place.removeEventListener(name, listen));
        place.addEventListener(name, listen);
    };
    const C = await load(`${D.folder}/list.json`),
        by = Object.fromEntries(C.map((c) => [c.t, c])),
        $ = (s) => root.querySelector(s),
        app = $("#app"),
        NAMES = ["Low", "Some", "High", "Very High"],
        FIRST = +D.made.slice(0, 4) - 4,
        SEC = "https://www.sec.gov/Archives/edgar/data/",
        MADE = D.made,
        NEWEST = C.reduce((a, c) => [a, c.sl[0]?.[0] || "", c.si[0]?.[0] || ""].sort().at(-1), ""),
        // the SEC's number of a plan, the day it took effect and the day it was withdrawn
        gone = (c, path) => !!c.pf?.[path]?.[2];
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
        mon = (m) => (m == null ? "Makes cash" : m <= 0 ? "Est. depleted" : m < 0.95 ? "Under 1" : m >= 100 ? "100+" : m >= 10 ? Math.round(m) : m.toFixed(1));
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
            "Counted from today: cash and securities of its newest report, less what it would have used since, divided by what operations and equipment used a month in the last four quarters. “Est. depleted” is our estimate that the reported cash would be gone at that pace. The company may still have cash: it has most likely raised money or cut costs since. Money raised after the report is in it where a filing names the sum. “+” means that more came, but we couldn't tell how much. “Makes cash” means that operations bring cash in.",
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
        room: ["Left of its ATM plan", "ATM is short for at the market: a plan to sell new shares on the exchange in small lots, at the price of the day. This is what its newest report says is left of it."],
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
    const LV = (p) => D.limits.filter((x) => p >= x).length;
    if (NEWEST) $(".top .d").textContent = root.querySelector(".days").textContent = `Filings to ${when(NEWEST)} · Prices of ${when(D.priced)} · Calculated ${when(MADE)}`;
    C.forEach((c) => {
        c.m0 = c.m;
        c.cn = c.c;
        c.pr0 = c.p;
        c.l = c.lr = LV(c.p);
        if (c.wi) {
            const u = c.u > 0 ? c.u + c.k : 0;
            c.cn = Math.max(0, c.c + c.wi[0]);
            if (u) c.m = (c.cn / u) * 12;
            c.p = c.wi[2];
            c.l = LV(c.p);
        }
        c.mt = c.m;
        c.rd = c.sd.reduce((a, x) => a + (x[9] ? 0 : x[4]), 0);
        {
            // the cash flow statement counts more than the filings on single sales: also sales bit by bit
            const f = c.rs?.[0],
                named = f ? (f.shares || 0) + (f.warrants || 0) + (f.notes || 0) + (f.preferred || 0) : 0;
            c.rx = f?.all > named ? 1 : 0;
            c.rf = f ? Math.max(f.all || 0, named) : null;
            c.ra = f ? c.rf + Math.max(0, c.wi?.[0] || 0) : c.rd;
            c.rq = f?.shares > 0.08 * c.v && c.g && c.g < 1.02 && ((c.gb && c.g * c.gb < 1.05) || (c.u <= 0 && c.v > 1e9)) && !c.sp.length && !c.rd ? 1 : 0; // ONEOK names $9 billion from shares and has hardly more of them
            if (c.rq) c.ra = null;
        }
        c.gap = c.u <= 0 && c.k + c.u > 0 ? c.k + c.u : 0; // it earns cash, but builds for more
        c.wr = c.sd.filter((x) => x[6]);
        c.late = c.sd.filter((x) => !x[9] && (x[0] > c.end || (c.uq > 1e6 && ["notes", "preferred"].includes(x[8]) && days(x[0], c.end) <= 10)));
        c.nw = c.late.reduce((a, x) => a + (x[6] ? x[6][0] : 0) + (["notes", "preferred"].includes(x[8]) ? x[2] || 0 : 0), 0);
        c.aw = c.mo == null && !c.pm ? c.wr.reduce((a, x) => a + x[6][0], 0) : 0;
        c.bo = c.wi ? c.wi[3] : 0;
        if (c.m != null) c.m = Math.max(0, c.m - days(c.end, MADE) / 30.44);
        const s = c.sl.filter((x) => x[1][0] !== "8"),
            own = s.filter((x) => x[4] !== 1 && !gone(c, x[3])),
            sum = (p) => own.filter((x) => x[1].startsWith(p)).reduce((a, x) => a + (x[2] || 0), 0);
        c.fs = Math.max(sum("S-"), sum("424B"));
        c.pl = own[0]?.[0] || "";
        c.ls = c.sl[0]?.[0] || "";
        c.now = c.s * c.kk + (c.wi ? c.wi[1] : 0);
        if (c.wi && c.wi[1] && c.g) c.g *= 1 + c.wi[1] / (c.s * c.kk);
        if (c.wt && Object.values(c.wt).reduce((a, x) => a + x, 0) > 0.98 * Object.values(c.pm?.[0] || {}).reduce((a, x) => a + x, 0)) c.pm = [c.wt, c.mo == null ? 1 : 0];
        c.pw = c.pm ? Object.values(c.pm[0]).reduce((a, x) => a + x, 0) : 0;
        c.di = (c.di || 0) * c.kk;
        c.nw = Math.max(c.nw, c.wi?.[4] || 0);
        c.ml = c.mo == null && !c.pw && !c.nw && !c.aw && !c.di ? null : Math.max(c.mo || 0, c.pw) * c.kk + Math.max(c.nw, c.aw) + c.di;
        c.fv = c.v && (c.fs || c.at) ? (c.fs || c.at[0]) / c.v : null;
        const im = c.v && c.px ? c.v / c.px / c.now : 1;
        c.cnt = im > 1.01 && im < 4 ? c.v / c.px : c.now;
        if (c.wi && c.wi[1] && im < 0.99 && im > 0.2) {
            c.v = c.now * c.px;
            if (c.fs) c.fv = c.fs / c.v;
        }
        {
            // What is left of each plan: a sale belongs to the newest plan filed before it. An S-1 is one certain sale, so an old one has nothing left
            const plans = own.filter((x) => x[1][0] === "S").map((x) => ({ d: x[0], one: x[1].startsWith("S-1"), left: x[2] || 0, no: c.pf?.[x[3]]?.[0] }));
            c.sd.filter((x) => x[8] === "sale" && !x[9]).forEach((x) => {
                const no = c.pf?.[x[1]]?.[0],
                    q = plans.find((q) => no && q.no === no) || (no ? null : plans.find((q) => q.d <= x[0]));
                if (q) q.left -= x[4];
            });
            const pl = plans.filter((q) => !(q.one && days(q.d, MADE) > 120)).reduce((a, q) => a + Math.max(0, q.left), 0);
            c.sold1 = plans.length > 0 && !pl;
            c.lf = Math.max(c.at?.[0] || 0, c.bit);
            c.os = Math.max(pl, c.lf);
        }
        c.ad = c.ml == null ? null : c.ml / c.cnt;
        c.old = c.db && c.wi && c.wi[0] > 0.5 * c.c && (c.sd.some((x) => x[7]) ? c.sd.some((x) => x[7] && x[0] > (c.q0 || MADE)) : c.si[0]?.[0] > (c.q0 || MADE)) && !(c.m != null && c.m < 6) ? 1 : 0;
        if (c.db && c.la && !/20\d\d|^not /.test(c.la[0])) c.la = null;
        c.g2 = c.g && c.gb ? c.g * c.gb : null;
        c.dp = c.pb == null ? null : (Math.round(c.p * 100) - Math.round(c.pb * 100)) / 100;
        c.pv = c.f[4];
    });
    const rank = C.map((c) => c.p).sort((a, b) => a - b),
        INDS = [...new Set(C.map((c) => c.i))].sort();
    const SIDE = 6, // companies side by side
        LIST = "offherd:dilution-list";
    let mine = [];
    try {
        mine = JSON.parse(localStorage.getItem(LIST) || "[]");
    } catch {}
    const S = { m0: "", m1: "", v0: "", v1: "", v: "co", t: "INO", g: null, ind: "", cash: "", plan: "", val: "", more: "", q: "", s: "v", d: -1, mine: 0, n: 120, cmp: [], seg: 0, rf: "wrong", rq: "" };
    const END = (c) => {
        const s = c.la?.[0];
        if (!s || s.startsWith("not ")) return null;
        const y = s.match(/20[23]\d/);
        if (!y) {
            const n = /eighteen|18/.test(s) ? 18 : /twenty-four|24/.test(s) ? 24 : /twelve|12|year/.test(s) ? 12 : +(s.match(/\d+/) || [0])[0];
            return n ? Date.parse(c.end) + n * 30.44 * 864e5 : null;
        }
        const q = /first q/.test(s) ? 1 : /second q|mid/.test(s) ? 2 : /third q/.test(s) ? 3 : /fourth q|end|late/.test(s) ? 4 : 0,
            m = "January February March April May June July August September October November December".split(" ").findIndex((x) => s.includes(x)),
            into = /^(into|beyond|past|to)\b/.test(s);
        return Date.UTC(+y[0], m >= 0 ? m + 1 : q ? (into ? q * 3 - 2 : q * 3) : into ? 1 : 12, 1);
    };
    const says = (c) => {
        const e = END(c);
        return e && c.mt != null ? (e - Date.parse(c.end)) / 864e5 / 30.44 - c.mt : null;
    };
    const moved = (c) => c.wi && Math.abs(c.p - c.pr0) >= 0.01 && Math.round(c.p * 100) !== Math.round(c.pr0 * 100),
        stale = (c) => !!(c.un || (!(c.wi && c.wi[0]) && c.as > 0.05)),
        open = (c) => c.m != null && c.m <= 0 && stale(c);
    const SG = ["losses", "cash", "debt", "size", "growth", "sale plans", "private sales", "promised shares", "reverse split", "listing notice"],
        whyd = (c) => {
            if (!c.wy || c.dp == null || Math.abs(c.dp) < 0.02) return "";
            const s = Math.sign(c.dp),
                nw = (p) => c.sl.find((x) => x[4] !== 1 && (x[1][0] === "8") === p && days(x[0], MADE) <= 95),
                nm = (i) => {
                    const x = s > 0 && (i === 5 ? nw(false) : i === 6 ? nw(true) : null),
                        y = x && c.sd.find((z) => z[0] === x[0]);
                    return x ? `${y && y[4] ? usd(y[4]) + " " : ""}${i === 5 ? (y ? "sale" : "sale plan") : "private sale"} ${when(x[0])}` : SG[i];
                },
                a = c.wy
                    .map((v, i) => [v * s, i])
                    .filter((x) => x[0] > 0.03)
                    .sort((x, y) => y[0] - x[0])
                    .slice(0, 2)
                    .map((x) => nm(x[1]));
            return moved(c) && c.wi[0] > 0 && s < 0 ? "new money came in" : moved(c) && c.bo && s < 0 ? "bond sales no longer counted" : a.length ? "mostly " + a.join(" and ") : "many small changes";
        };
    const reason = (c) =>
        [
            c.db && !c.old ? "doubts it can go on" : "",
            c.uq > 1e6 ? `maybe ${usd(c.uq)} more than its report shows` : stale(c) ? "sold shares after its report" : "",
            open(c) ? "" : c.m != null && c.m <= 0 ? "cash est. depleted" : c.m != null && c.m < 6 ? `cash for ${String(mon(c.m)).toLowerCase()} mo` : "",
            c.sl[0] && days(c.sl[0][0], MADE) <= 90 ? `filed on new shares ${when(c.sl[0][0])}` : "",
            c.dp >= 0.05 ? `risk up ${Math.round(c.dp * 100)}` : "",
            c.g >= 1.25 ? `shares ${gr(c.g)}` : "",
        ]
            .filter(Boolean)
            .slice(0, 2)
            .join(", ")
            .replace(/^./, (x) => x.toUpperCase()) || "Nothing pressing";
    const logo = (c) => `<img class="lg" alt="" loading="lazy" src="${SITE}/logos/${c.t.replace(/[^A-Za-z0-9.-]/g, "_")}.webp">`,
        who = (c) =>
            `<span class="who">${logo(c)}<span><b title="${esc(c.n)}">${esc(c.n)}</b><small>${c.t}${c.mg ? ' <span class="new">Merged</span>' : c.si.length ? ' <span class="new">Newer</span>' : ""}</small>${(S.mine || S.more === "up" || S.more === "down") && S.v === "co" ? `<small class="re">${S.mine ? reason(c) : whyd(c).replace(/^mostly /, "") || "small changes"}</small>` : ""}</span></span>`,
        ch = (c) => `<span class="ch"><i class="l${c.l}"></i>${pct(c.p)}</span>${moved(c) ? `<small class="to">was ${pct(c.pr0)}</small>` : ""}`;
    const PLANS = { 30: "Sale Plan, 30 Days", 90: "Sale Plan, 90 Days", 365: "Sale Plan, 1 Year", o: "Plan Not Used Up", 0: "No Plan in 3 Years" },
        CASH = { 0.01: "Est. Depleted", 3: "Under 3 Months Left", 6: "Under 6 Months Left", 12: "Under 12 Months Left", 24: "Under 24 Months Left", own: "Own Range", x: "Not Known, Sold Since", 99: "Makes Cash", g: "Makes Cash, Builds for More" },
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
    const many = () => {
        const a = S.q
            .toUpperCase()
            .split(/[\s,;]+/)
            .filter(Boolean);
        return a.length > 1 && a.every((t) => by[t]) ? a : null;
    };
    const between = (x, a, b) => (a === "" || x >= +a) && (b === "" || x <= +b);
    const fits = (c, g = S.q || S.mine ? null : S.g) =>
        (g == null || c.l === g) &&
        (!S.mine || mine.includes(c.t)) &&
        (!S.ind || (S.ind[0] === "!" ? c.i !== S.ind.slice(1) : c.i === S.ind)) &&
        (!S.cash || (S.cash === "own" ? c.m != null && !open(c) && between(c.m, S.m0, S.m1) : S.cash === "99" ? c.m == null : S.cash === "g" ? c.gap > 0 : S.cash === "x" ? open(c) : c.m != null && c.m < +S.cash && !open(c))) &&
        (S.plan === "" || (S.plan === "0" ? !c.pl && !c.lf && !c.f[3] : S.plan === "o" ? c.os > 0 : c.pl && days(c.pl, MADE) <= +S.plan)) &&
        (!S.val || (c.v != null && S.val === "own" ? between(c.v / 1e6, S.v0, S.v1) : c.v != null && { a: c.v < 5e7, b: c.v >= 5e7 && c.v < 2.5e8, c: c.v >= 2.5e8 && c.v < 1e9, d: c.v >= 1e9, e: c.v >= 5e7 && c.v < 1e9, f: c.v >= 5e7 }[S.val])) &&
        (!S.more ||
            { up: c.dp >= 0.05, down: c.dp != null && c.dp <= -0.05, priv: c.pv > 0, big: c.fv > 0.5, grew: c.g >= 1.25, rev: c.rv, deal: c.si.length > 0, sold: c.sd[0] && days(c.sd[0][0], MADE) <= 90, doubt: c.db, room: c.lf }[
                S.more
            ]) &&
        (!S.q || (many() ? many().includes(c.t) : false) || (!many() && (c.t.startsWith(S.q.toUpperCase()) || (" " + c.n.toLowerCase()).includes(" " + S.q.toLowerCase()))));
    const COL = {
        urg: ["", (c) => (c.m == null ? 0 : open(c) ? 2 : c.m < 3 ? 3 : c.m < 6 ? 2 : c.m < 12 ? 1 : 0) + (c.db && !c.old ? 1.5 : 0) + (c.sl[0] && days(c.sl[0][0], MADE) <= 45 ? 0.5 : 0) + 2 * c.p],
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
                      ? '<span class="mu" title="Its reported cash would be gone, but it sold shares since">Not known</span>'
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
    const rows = () => {
        const k = COL[S.s][1],
            a = C.filter((c) => fits(c));
        const typed = S.q.trim().toUpperCase();
        return a.sort((x, y) => {
            if (typed && (x.t === typed) !== (y.t === typed)) return x.t === typed ? -1 : 1;
            const p = k(x),
                q = k(y);
            return p == null ? (q == null ? 0 : 1) : q == null ? -1 : typeof p === "string" ? S.d * -p.localeCompare(q) * -1 : S.d * (p - q);
        });
    };
    const table = (cols, a) =>
        `<table class="rows"><thead>${S.v === "tab" ? `<tr class="gp">${GROUPS.map(([name, keys]) => [name, cols.filter((k) => keys.includes(k)).length]).filter((x) => x[1]).map(([name, n]) => `<th colspan="${n}"><span>${name}</span></th>`).join("")}</tr>` : ""}<tr>${cols.map((k) => `<th class="c-${k}"${S.s === k ? ` aria-sort="${S.d < 0 ? "descending" : "ascending"}"` : ""}><button data-sort="${k}">${COL[k][0]}</button></th>`).join("")}</tr></thead><tbody>${a
            .slice(0, S.n)
            .map((c, i) => `<tr tabindex="${i ? -1 : 0}" data-t="${c.t}"${c.t === S.t ? ' class="me"' : ""}>${cols.map((k) => `<td class="c-${k}">${k === "n" && S.v === "tab" ? `<label class="tick"><input type="checkbox" data-tick="${c.t}"${S.cmp.includes(c.t) ? " checked" : ""} aria-label="Compare ${esc(c.n)}"></label>` : ""}${COL[k][2](c)}</td>`).join("")}</tr>`)
            .join("")}</tbody></table>${a.length ? "" : '<p class="empty">No company fits. Take a filter away.</p>'}`;
    // how many companies are left with each choice of a filter, with all other filters as they are
    const left = (k) => {
        const was = S[k],
            g = S.g;
        S[k] = "";
        const all = C.filter((c) => fits(c)).length;
        if (S.auto) S.g = null;
        const rest = C.filter((c) => fits(c));
        return {
            any: all,
            with: (v) => {
                S[k] = v;
                const n = rest.filter((c) => fits(c)).length;
                S[k] = was;
                return n;
            },
            done: () => {
                S[k] = was;
                S.g = g;
            },
        };
    };
    const opt = (k, name, o) => {
        const n = left(k),
            num = (x) => ` (${x.toLocaleString("en-US")})`,
            out = `<select data-f="${k}" aria-label="${name}"${S[k] !== "" ? ' class="on"' : ""}><option value="">${S.v === "tab" ? name + num(n.any) : name.replace(/^(Every|Any) /, "")}</option>${(Array.isArray(o) ? o.map((x) => [x, x]) : Object.entries(o)).map(([v, t]) => `<option value="${esc(v)}"${S[k] === v ? " selected" : ""}>${esc(t)}${v === "own" ? "" : num(n.with(v))}</option>`).join("")}</select>`;
        n.done();
        return out;
    };
    const filters = () =>
        `<div class="fil"><input id="q" type="search" placeholder="Company or ticker" value="${esc(S.q)}" aria-label="Company or ticker"><div class="pl gr">${[3, 2, 1, 0].map((g) => `<button data-g="${g}" aria-pressed="${S.g === g && !S.q && !S.mine}"><i class="dot l${g}"></i>${NAMES[g]} <small>${C.filter((c) => (fits(c) && true && c.l === g) || (S.g != null && !S.q && !S.mine && fits(c, g))).length.toLocaleString("en-US")}</small></button>`).join("")}</div><div class="g4${S.open ? "" : " shut"}">${opt("ind", "Every Industry", { "!Medicines": "All but Medicines", ...Object.fromEntries(INDS.map((x) => [x, x])) })}${opt("cash", "Any Runway", CASH)}${opt("plan", "Any Sale Plan", PLANS)}${opt("val", "Any Market Cap", VAL)}${opt("more", "More Signs", MORE)}<button class="bt" data-mine aria-pressed="${!!S.mine}">★ My List${mine.length ? ` ${mine.length}` : ""}</button></div>${S.val === "own" ? range("v", "Market cap, $ million") : ""}${S.cash === "own" ? range("m", "Cash runway, months") : ""}${kept.length ? `<div class="pl kept">${kept.map((k, i) => `<span><button data-view="${i}" aria-pressed="${JSON.stringify(k.f) === JSON.stringify(now())}">${esc(k.n)}</button><button data-unview="${i}" aria-label="Forget ${esc(k.n)}">✕</button></span>`).join("")}</div>` : ""}</div>`;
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
                S.g == null ? "" : NAMES[S.g],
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
                    p: Object.fromEntries(mine.filter((t) => by[t]).map((t) => [t, [by[t].p, by[t].sl[0]?.[0] || ""]])),
                }),
            );
        } catch {}
    };
    keep();
    const any = () => S.g != null || S.mine || S.ind || S.cash || S.plan !== "" || S.val || S.more || S.q;
    const count = (a) =>
        `<div class="cnt"><span><b>${a.length.toLocaleString("en-US")}</b> of ${C.length.toLocaleString("en-US")}${S.v === "tab" ? ` <small class="mu">“–”: its reports give no figure</small>` : ""}${S.g != null && !S.q && !S.mine ? `<span class="only">, only ${NAMES[S.g]}</span>` : ""}</span><span class="r">${(many() || (any() && !S.mine && a.length <= 100)) && a.length ? '<button class="lk" data-addall>Add All to My List</button>' : ""}${named() && !S.q && !S.mine && !kept.some((k) => k.n === named()) ? '<button class="lk" data-keepview>Save Search</button>' : ""}${any() ? '<button class="lk" data-reset>Show All</button>' : ""}<button class="lk phone" data-open>Filters</button></span></div>`;
    function side(keep) {
        const el = $(".list");
        if (!el) return;
        const top = keep ? el.querySelector(".sc").scrollTop : 0,
            f = root.activeElement?.id === "q",
            p = f && root.activeElement.selectionStart,
            a = rows();
        el.innerHTML =
            filters() +
            '<p class="what"><b>12M Risk</b>: our estimate of how likely the company is to add 25% or more new shares within 12 months. It is not the chance that the price falls.</p>' +
            count(a) +
            (S.mine ? note() : "") +
            `<div class="sc${S.more === "up" || S.more === "down" ? " ud" : ""}" data-more>${table(S.more === "up" || S.more === "down" ? ["n", "p", "dp", "m"] : ["n", "p", "v", "m"], a)}</div>`;
        el.querySelector(".sc").scrollTop = top;
        if (f) {
            $("#q").focus();
            $("#q").setSelectionRange(p, p);
        }
    }
    // ---- one company
    const full = async (c) => {
        if (!c.full) {
            Object.assign(c, (await load(`${D.folder}/${drawer(c.t)}.json`))[c.t]);
            if (c.h.length && c.h.at(-1)[0] < MADE) c.h.push([MADE, c.p, null]);
            if (c.wi && c.wi[1] && c.hs.length) c.hs = [...c.hs, [MADE, c.now]];
            c.full = 1;
        }
        return c;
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
            `${usd(c.cn)}${c.wi && c.wi[0] ? " with what came since" : ""}${c.mt == null ? "" : `, ${c.m <= 0 ? "estimated depleted at its pace" : String(mon(c.m)).toLowerCase() + " months left today"}`}`,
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
    const KINDS = (c) =>
        c.pm
            ? `: ${Object.entries(c.pm[0])
                  .sort((a, b) => b[1] - a[1])
                  .slice(0, 3)
                  .map(([k, v]) => `${big(v * c.kk)} ${{ awards: "stock awards", convertible: "from notes or preferred stock", notes: "from notes", preferred: "from preferred stock", others: "other" }[k] || k}`)
                  .join(", ")}`
            : "";
    const PL = (c) => {
        const d = c.os,
            n = d && c.px && c.l ? d / c.px : 0;
        return n > 0.05 * c.cnt && n < 50 * c.cnt ? `. Plans: about ${big(n)}` : "";
    };
    const sum = (c) => {
        if (!c.l) return "";
        const n = c.sd.length,
            a =
                c.u > 0
                    ? open(c)
                        ? `It uses ${usd(useOf(c))} a year, and by our estimate its reported cash would be depleted by now`
                        : c.m <= 0
                          ? `It uses ${usd(useOf(c))} a year, and by our estimate its reported cash is depleted`
                          : `It uses ${usd(useOf(c))} a year and has cash for ${c.m < 0.95 ? "less than a month" : `about ${mon(c.m)} months`}`
                    : c.gap ? `Its operations bring in ${usd(-c.u)} a year, but it spends ${usd(c.k)} on equipment. The other ${usd(c.gap)} must come from its cash, loans or new shares` : "Its operations bring in cash";
        const b = n ? `It sold shares or notes ${c.uq > 1e6 || c.un ? "at least " : ""}${n === 1 ? "once" : n === 2 ? "twice" : n + " times"} in a year${c.rd ? ` for ${usd(c.rd)}` : ""}` : c.ra > 0.05 * (c.v || 1e99) && !c.rx ? `It raised ${usd(c.ra)} in a year` : "",
            d = c.u > 0 && c.l < 2 && c.m != null && c.m < 6 && !open(c) ? `Its chance is still only ${pct(c.p)}, as companies with ${usd(c.a)} of assets mostly found money without 25% more shares: by loans, sales of parts or smaller sales of shares` : "",
            e = c.db && !c.old ? "Its own report doubts that it can go on" : c.fs && c.fv > 0.1 ? `It filed to sell up to ${usd(c.fs)}` : "";
        return `<p class="sum">${[a, b, e, d].filter(Boolean).join(". ")}.</p>`;
    };
    async function company() {
        const c = by[S.t];
        if (!c.full) {
            const slow = setTimeout(() => {
                $(".mid").innerHTML = `<p class="empty">Opening ${esc(c.n)}…</p>`;
                $(".rt").innerHTML = "";
            }, 250);
            try {
                await full(c);
            } catch {
                if (S.t === c.t && $(".mid")) failed($(".mid"));
                return;
            } finally {
                clearTimeout(slow);
            }
            if (S.t !== c.t || !$(".mid")) return;
        }
        const l = c.l,
            better = rank.filter((x) => x < c.p).length,
            av = D.usual,
            inl = mine.includes(c.t),
            sim = similar(c);
        const k = [
            [
                Q("months", "Cash Runway"),
                c.m == null ? "Makes cash" : open(c) ? "Not known" : `<span class="${c.m < 6 ? "up" : ""}">${c.m > 0 && c.m < 0.95 ? "&lt; 1 month" : mon(c.m) + (c.m <= 0 ? "" : " months")}</span>`,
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
        $(".mid").innerHTML =
            `<div class="hd">${logo(c)}<div><h2><a href="${SITE}/stock/${encodeURIComponent(c.t)}" title="Its stock page">${esc(c.n)}</a></h2><p>${c.t} · ${esc(c.i)} · ${usd(c.v)}${c.px ? ` · $${c.px.toLocaleString("en-US", { minimumFractionDigits: 2 })} on ${when(D.priced)}` : " · price unclear after its merger of shares"}</p></div><div class="ac"><button class="bt" data-star aria-pressed="${inl}">${inl ? "★ Listed" : "☆ Add"}</button><button class="bt" data-cmp aria-pressed="${S.cmp.includes(c.t)}">${S.cmp.includes(c.t) ? "✓ Compare" : "+ Compare"}</button><button class="bt" data-one title="With a free account, 5 a month" aria-label="Download ${c.t}">↓ Excel</button><button class="bt pr" data-print title="Print this company, or save it as a PDF">Print</button></div></div>
 <div class="ver"><span class="big ${c.mg ? "old" : `c${l}`}">${pct(c.p)}<small>${c.mg ? "Before Its Merger" : NAMES[l]}</small></span><span class="tx"><b>${Q("chance", "Estimated chance of 25%+ more shares within 12 months")}</b><span class="own1">${c.l ? "If you own it: after 25% more shares your part is 80% of what it was. That is not the same as losing money." : "New shares rarely come in large numbers at companies like this."}</span><span>${moved(c) ? `<em class="nw">${pct(c.pr0)} ${c.wi[0] || c.wi[1] || c.wi[4] ? "at its last report, before what came since" : c.bo ? `if its ${c.bo} sale${c.bo === 1 ? "" : "s"} of bonds counted like shares` : "before its merger of shares"}</em>` : ""}Average ${pct(av)}${c.dp == null ? "" : ` · 3 months ago ${pct(c.p - c.dp)}${Math.round(c.dp * 100) ? ` (now ${c.dp > 0 ? "+" : "−"}${Math.abs(Math.round(c.dp * 100))} points)` : ""}${whyd(c) ? ", " + whyd(c) : ""}`} · Riskier than ${Math.min(99, Math.round((better / C.length) * 100))}% of companies${c.l === 3 ? ((z) => ` · Very High was right in ${Math.round(z[4] * 100)} of 100 at companies of this size${z[5] < 100 ? `, but only ${z[5]} were rated so` : ""}`)(D.test.size[c.a < 5e7 ? 0 : c.a < 2.5e8 ? 1 : c.a < 1e9 ? 2 : 3]) : ""}</span></span></div>
 ${c.mg ? `<div class="warn mg"><b>It finished a merger on ${when(c.mg[0])}</b><span>Someone else controls the company now. Its figures and the ${pct(c.p)} on this page are those of the company before the merger, until its next quarterly report. <a target="_blank" rel="noopener" href="${link(c, c.mg[1])}">Read It ↗</a></span></div>` : ""}${sum(c)}${c.nt ? `<p class="sum">${esc(c.nt)}</p>` : ""}${
     NEW(c).length || c.sp.length || c.uq > 1e6
         ? `<div class="warn"><b>${Q("later", "Latest Financing and Filings")}</b>${c.sp.map((x) => `<span>${when(x[0])}: ${x[1] < 1 ? `${sig(1 / x[1])} shares merged into 1` : `1 share split into ${sig(x[1])}`}. Now about ${big(c.now)} shares.</span>`).join("")}${NEW(
               c,
           )
               .slice(0, 3)
               .map((x) => {
                   const d = c.d[x[1]];
                   return `<span>${when(x[0])}: ${d ? `<b>${esc(d)}</b>` : { agreement: "important agreement", "private sale": "private sale of shares", "terms of a sale": "terms of a public sale" }[x[2]] || x[2]}. <a target="_blank" rel="noopener" href="${link(c, x[1])}">Read It ↗</a></span>`;
               })
               .join(
                   "",
               )}${NEW(c).length > 3 ? `<span class="mu">and ${NEW(c).length - 3} more below</span>` : ""}${c.wi && (c.wi[0] || c.wi[1] || c.wi[4]) ? `<span class="with">All figures here count it: ${c.wi[0] ? `<b>${usd(Math.abs(c.wi[0]))}</b> ${c.wi[0] > 0 ? "more" : "less"} cash` : ""}${c.wi[0] && c.wi[1] ? " and " : ""}${c.wi[1] ? `<b>${big(c.wi[1])}</b> more shares` : ""}${c.wi[4] ? `${c.wi[0] || c.wi[1] ? " and " : ""}warrants for <b>${big(c.wi[4])}</b>` : ""}${c.u > 0 && c.wi[0] && mon(c.m) !== mon(Math.max(0, c.m0 - days(c.end, MADE) / 30.44)) ? `, cash for <b>${c.m < 0.95 ? "under a month" : `about ${mon(c.m)} months`}</b> instead of ${String(mon(Math.max(0, c.m0 - days(c.end, MADE) / 30.44))).toLowerCase()}` : ""}${moved(c) ? `, chance <b>${pct(c.p)}</b> instead of ${pct(c.pr0)}` : ", the chance stays the same"}.</span>` : ""}${c.uq > 1e6 ? `<span class="with">Not counted: about <b>${usd(c.uq)}</b> from a sale near or after the report, as its filing doesn't say clearly enough what arrived and when.</span>` : ""}</div>`
         : ""
 }
 <div class="kp">${k.map(([n, v, s, h]) => `<div><small>${n}</small>${h ? `<a target="_blank" rel="noopener" href="${h}" title="${h === src(c) ? `Open its newest report, for the period to ${dt(c.end, 1)}` : "Open the SEC filing"}"><b>${v}</b></a>` : `<b>${v}</b>`}<small>${s}</small></div>`).join("")}</div>
 <h3>Since ${FIRST} <small>Red dot: 25%+ more shares followed within a year. White: no. Grey: not known yet.</small></h3><div class="cht"></div>
 <div class="two"><div><h3>${Q("odds", "What Pushes the Chance")} <small>times the odds of a usual company</small></h3><div style="margin-top:6px">${signs(c)}</div>${c.pv >= 10 && c.a >= 2.5e8 ? '<p class="nt" style="color:var(--ink)">So many private sales count a lot here, also small ones. At companies this large we have too few past cases to know if that is right.</p>' : ""}<p class="nt">A usual company starts at ${(100 / (1 + Math.exp(-D.base))).toFixed(1)}%. These ten, multiplied, give ${pct(Math.min(0.99, 1 / (1 + Math.exp(-D.base - c.sg.reduce((a, x) => a + x, 0)))))}${c.p > 0.945 ? " or nearly so" : ""}. Corrected with what really happened to such ratings: ${pct(c.p)}.</p></div><div>${slice(c)}<h3 style="margin-top:18px">Most Alike, ${esc(c.i)} <small>size, cash and use</small></h3><table class="rows" style="margin-top:4px"><tbody>${sim
     .slice(0, 5)
     .map((x) => `<tr data-t="${x.t}"><td style="padding-left:0">${who(x)}</td><td style="padding-right:0">${ch(x)}</td></tr>`)
     .join("")}</tbody></table><button class="lk" data-simcmp style="margin-top:8px;min-height:32px">Compare With These</button></div></div>`;
        right(c);
        chart(c);
        $(".cht").onpointermove = hover;
        $(".cht").onpointerleave = () => {
            $(".cht .cur").innerHTML = "";
        };
        $(".bk b") && ($(".bk b").textContent = c.n);
    }
    const similar = (c) =>
        C.filter((x) => x.i === c.i && x !== c && x.v && c.v)
            .map((x) => [
                x,
                Math.abs(Math.log(x.v / c.v)) +
                    ((x.m0 == null) !== (c.m0 == null) ? 3 : 0) +
                    (x.m0 != null && c.m0 != null ? 0.35 * Math.abs(Math.log((x.m0 + 1) / (c.m0 + 1))) : 0) +
                    0.25 * Math.abs(Math.log(x.a / c.a)) +
                    (x.u > 0 && c.u > 0 ? 0.5 * Math.abs(Math.log(useOf(x) / useOf(c))) : 0),
            ])
            .sort((a, b) => a[1] - b[1])
            .slice(0, 7)
            .map((x) => x[0]);
    const rest = (c) => {
        if (c.av || !(c.g > 1.1)) return "";
        const b = c.now / c.g,
            up = c.now - b,
            nm = c.sd.reduce((a, x) => a + (x[9] || ["notes", "preferred"].includes(x[8]) ? 0 : x[2] || 0), 0) + (c.dr ? c.dr[0] * c.kk : 0);
        return up - nm > 0.1 * b
            ? `<p class="nt" style="color:var(--ink)">It has about <b>${big(up)}</b> more shares than a year ago. ${nm ? `These sales explain about ${big(Math.min(nm, up))}.` : "No filing of the past year names a sale for money."} The rest can be ${c.dr ? "" : "sales at the market, "}used warrants, notes turned into shares, deals or pay for staff.</p>`
            : "";
    };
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
        return `<section><h3>${Q("room", "Sold at the Market")} <small>by quarter</small></h3><table class="sal"><thead><tr><th>Quarter to</th><th>Shares</th><th>Avg. Price</th><th>Raised</th><th title="Of all shares there are today">Of Shares</th></tr></thead><tbody>${a
            .map((x) => `<tr><td><a target="_blank" rel="noopener" href="${link(c, x[4])}">${when(x[0])}</a>${x[3] && x[1] ? "<small>worked out</small>" : ""}</td><td>${x[1] ? big(x[1]) : "None"}</td><td>${cost(x[1], x[2])}</td><td>${x[1] ? usd(x[2]) : "–"}</td><td>${x[1] && c.cnt ? `+${((x[1] / c.cnt) * 100).toFixed(1)}%` : "–"}</td></tr>`)
            .join("")}${a.filter((x) => x[1]).length > 1 ? `<tr class="sumr"><td><b>Together</b></td><td><b>${big(sum[0])}</b></td><td><b>${cost(...sum)}</b></td><td><b>${usd(sum[1])}</b></td><td><b>+${((sum[0] / c.cnt) * 100).toFixed(1)}%</b></td></tr>` : ""}</tbody></table><p class="nt">Only quarters that its reports name are shown. Adjusted for splits. Raised is before or after costs, as each report says it.${a.some((x) => x[3] && x[1]) ? " “Worked out” is the difference between the sums of two reports." : ""}</p></section>`;
    };
    const quiet = (c) => {
        const x = c.sd.find((x) => x[10] && days(x[0], MADE) < x[10]);
        return x ? `<p class="nt" style="color:var(--ink)">With its sale of ${when(x[0])} it promised not to sell more for ${x[10]} days, so until about <b>${when(new Date(Date.parse(x[0]) + x[10] * 864e5).toISOString().slice(0, 10))}</b>. Such promises have exceptions, and the banks can lift them.</p>` : "";
    };
    // Today's cash line by line, so that anybody can add it up
    const bridge = (c, now) => {
        const came = c.wi ? c.wi[0] : 0,
            named = c.sd.filter((x) => x[7] && x[4]),
            lines = came && Math.abs(named.reduce((a, x) => a + x[4], 0) / came - 1) < 0.01 ? named.map((x) => [`Sale of ${when(x[0])}${x[5] ? ", net" : ", before costs"}`, x[4], link(c, x[1])]) : came ? [["Came in since, as filings say", came, null]] : [],
            used = (useOf(c) * days(c.end, MADE)) / 365,
            row = (name, sum, to, cls = "") => `<tr${cls}><td>${to ? `<a target="_blank" rel="noopener" href="${to}">${name}</a>` : name}</td><td>${sum}</td></tr>`;
        return `<table class="sal brg"><tbody>${row(`Reported cash, ${when(c.end)}`, usd(c.c), src(c))}${lines.map(([n, v, to]) => row(n, "+" + usd(v), to)).join("")}${row(`Used since, our estimate for ${Math.round(days(c.end, MADE))} days`, "−" + usd(used))}${row("<b>Left today, our estimate</b>", `<b${c.m <= 0 ? ' class="up"' : ""}>${c.m <= 0 ? "Est. depleted" : usd(now)}</b>`, null, ' class="sumr"')}</tbody></table>${c.uq > 1e6 ? `<p class="nt">Not counted: maybe ${usd(c.uq)} more from filings that don't say clearly what came in.</p>` : stale(c) ? '<p class="nt">It sold shares after this report without naming a clear sum, so there may be more.</p>' : c.m <= 0 ? '<p class="nt">It has most likely raised money or cut costs since its report.</p>' : ""}`;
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
                  .map((x) => `<div class="fl"><span>${when(x[0])}</span><span>${esc(c.d[x[3]] || "Gave shares as part of a deal")}</span><a target="_blank" rel="noopener" href="${link(c, x[3])}">Open ↗</a></div>`)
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
                      .map((x) => `${big(x[6][0])} at ${x[6][1].map((v) => "$" + (v < 1 ? v.toFixed(3) : v.toFixed(2))).join(", ")}${x[11] ? ` until about ${+x[0].slice(0, 4) + Math.round(x[11])}` : ""}`)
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
            `<section><h3>Cash Runway <small>at the pace of the last year</small></h3>${c.m == null ? `<p class="nt" style="font-size:13px">${c.gap ? `Its operations bring in cash, but its equipment costs <b>${usd(c.gap)}</b> a year more than that. Without loans or new shares its cash would pay for that for <b>${c.cn / c.gap < 0.08 ? "under a month" : `about ${mon((c.cn / c.gap) * 12)} months`}</b>.` : "Its operations bring in cash, so there is no end date."} Cash: <b>${usd(c.c)}</b> on ${when(c.end)}.</p>` : `<div class="run"><div class="t"></div><div class="f" style="width:${pos(c.m0)}%"></div>${mt > c.m0 ? `<div class="f nw2" style="left:${pos(c.m0)}%;width:${pos(mt) - pos(c.m0)}%"></div>` : ""}<u style="left:${pos(today)}%"></u><span style="left:${Math.min(pos(today), 85)}%;top:-6px;margin-left:-3px;color:var(--red);font-weight:600">Today</span><span style="left:0;top:27px">${c.mt > 100 ? "Cash for over eight years" : `<b>${c.m <= 0 ? "Estimated depleted since" : "Lasts to about"} ${my(runDate(c))}</b>${c.m <= 0 ? "" : ", if nothing new comes in"}`}</span></div>${bridge(c, now)}`}${c.lk > 0.05 * c.c && c.lk > 1e6 ? `<p class="nt">Not counted: <b>${usd(c.lk)}</b> of restricted cash, pledged or set aside for something.</p>` : ""}${c.la || c.db || c.at || (c.v && c.v < 75e6 && c.f[3]) ? `<dl class="own">${c.la ? `<div><dt>${Q("own", "The company says")}</dt><dd>${c.la[0].startsWith("not ") ? "Not enough " : enough(c)}<b>${esc(c.la[0].replace(/^not /, ""))}</b> <a target="_blank" rel="noopener" title="${esc(c.ql)}" href="${src(c)}">↗</a></dd></div>` : ""}${says(c) > 4 ? `<p class="nt">That is about ${Math.round(says(c))} months longer than our count. The company may count savings, loans or money from later sales that we can't see.</p>` : says(c) < -9 && /20\d\d/.test(c.la[0]) ? `<p class="nt">Our count is about ${Math.round(-says(c))} months longer. The company may plan to spend more.</p>` : ""}${c.db ? `<div><dt>${Q("doubt", "Going on for a year")}</dt><dd>${c.old ? `It had substantial doubt, before ${usd(c.wi[0])} came` : '<span class="up">It has substantial doubt</span>'} <a target="_blank" rel="noopener" href="${src(c)}">↗</a></dd></div>` : ""}${c.at ? `<div><dt>${Q("room", "Left of its ATM plan")}</dt><dd><b>${usd(c.at[0])}</b>${c.v ? `, ${pct(c.at[0] / c.v)} of its value` : ""}, on ${when(c.end)} <a target="_blank" rel="noopener" title="${esc(c.qa)}" href="${src(c)}">↗</a></dd></div>` : ""}${c.v && c.v < 75e6 && c.f[3] ? `<div><dt>${Q("third", "Limit on plan sales")}</dt><dd>At most about <b>${usd(c.v / 3)}</b> in a year</dd></div>` : ""}</dl>` : ""}</section>
 ${rights(c)}${sales(c)}${market(c)}${given(c)}<section class="wi"><h3>What If It Sells Shares? <small>your assumptions</small><button class="lk" data-again style="margin-left:auto">Reset</button></h3><label><span>It raises before costs, in $ million${use ? '<small class="mu" style="display:block">starts at one year of cash use</small>' : ""}</span><input class="sel" type="number" id="o1" min="0" step="any" aria-label="It raises, in million dollars" value="${Number((W.raise / 1e6).toPrecision(2))}"><input type="range" id="r1" aria-label="It raises" min="0" max="1000" value="${Math.round((W.raise / mx) * 1000)}"></label><label>Price below today's $${c.px?.toFixed(2) ?? "–"}<span class="num"><input class="sel" type="number" id="o2" min="0" max="90" step="1" value="10" aria-label="Percent below today's price">%</span><input type="range" id="r2" min="0" max="50" value="10"></label><label>Costs of the sale<span class="num"><input class="sel" type="number" id="o5" min="0" max="30" step="any" value="${W.cost}" aria-label="Costs in percent">%</span><input type="range" id="r5" min="0" max="15" value="${W.cost}"></label><label><span>${Q("warr", "Warrants")} with each new share</span><span class="num"><input class="sel" type="number" id="o4" min="0" max="10" step="any" value="${W.wr}" aria-label="Warrants with each new share"></span><input type="range" id="r4" min="0" max="4" step="0.05" value="${W.wr}"></label>${use ? `<label>Change in cash used<span class="num"><input class="sel" type="number" id="o3" min="-100" max="500" step="1" value="0" aria-label="Change in cash used, in percent">%</span><input type="range" id="r3" min="-75" max="100" step="5" value="0"></label>` : ""}<div class="res" id="res"></div><p class="nt">Plain arithmetic with your numbers, not our forecast.${c.v && c.px ? ` Counted on ${big(c.v / c.px)} shares, its value divided by its price.` : ""}${lw || lc ? " Costs and warrants start as in its last sale." : ""}</p></section>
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
    function wide() {
        const a = rows();
        $(".full").innerHTML = `<div style="display:flex;flex-direction:column;height:100%">${filters().replace('class="fil"', 'class="fil wd"')}${count(a).replace('<span class="r">', `<span class="r"><button class="lk" data-v="cmp" id="tk"${S.cmp.length ? "" : " hidden"}>Compare ${S.cmp.length} Selected</button><button class="lk" data-cols aria-expanded="${!!S.cols}">Columns ${shownCols().length} of ${WIDE.length}</button>`)}${columns()}<div class="sc edge" data-more>${table(shownCols(), a)}</div></div>`;
        edge();
    }
    // ---- every sale of new shares, and every plan that is still open
    const OFF = { kind: "", span: "365", size: "", lvl: "", q: "", mine: 0, s: "d", up: 0, n: 150 },
        SORTS = { pub: "Public Offering", priv: "Private Placement", note: "Convertible Notes", pref: "Convertible Preferred", atm: "At-the-Market Plan", shelf: "Shelf Registration", s1: "Registered Offering", res: "Holders' Resale" },
        SOLD = ["pub", "priv", "note", "pref"];
    let deals = null;
    const ledger = () => {
        if (deals) return deals;
        deals = [];
        C.forEach((c) => {
            const sold = new Set();
            c.sd.forEach((x) => {
                sold.add(x[1]);
                const kind = { sale: "pub", private: "priv", notes: "note", preferred: "pref" }[x[8]];
                deals.push({ c, d: x[0], path: x[1], k: kind, st: x[9] ? "Check Filing" : "Sold", sh: x[9] ? null : x[2], pr: x[3], m: x[4] || null, net: x[5], part: x[2] && !x[9] ? x[2] / (x[12] || Math.max(c.now - (x[2] < c.now ? x[2] : 0), 1)) : null, w: x[6], odd: x[9], since: x[3] && c.px && kind !== "note" && kind !== "pref" ? c.px / x[3] - 1 : null });
            });
            const atm = [];
            if (c.at && !c.sl.some((x) => x[5] === "bit by bit")) deals.push({ c, d: c.end, path: c.r, k: "atm", st: "In Effect", left: c.at[0], sh: null, pr: null, m: null, net: 0, part: null, w: null, since: null, plan: 1, old: 1 });
            c.sl.forEach((x) => {
                if (sold.has(x[3]) || x[1][0] === "8") return;
                const [no, live, off] = c.pf?.[x[3]] || [],
                    used = no ? c.sd.filter((y) => c.pf?.[y[1]]?.[0] === no && y[0] >= x[0] && y[8] === "sale").reduce((a, y) => a + (y[4] || 0), 0) : 0;
                const k = x[5] === "bit by bit" ? "atm" : x[4] === 1 ? "res" : x[1].startsWith("S-1") ? "s1" : x[1].startsWith("S-3") ? "shelf" : "";
                const again = k === "atm" && (() => {
                    const other = atm.find((y) => y === no || (!no && y === "?"));
                    atm.push(no || "?");
                    return other;
                })();
                if (k) deals.push({ c, d: x[0], path: x[3], k, again, st: again ? "Replaced by a Newer One" : off ? "Withdrawn" : x[1][0] === "S" && !live ? "Not in Effect Yet" : k === "res" ? "Registered" : "In Effect", live, off, used, left: off || again || k === "res" ? null : k === "atm" ? (c.lf ? Math.min(x[2] || c.lf, c.lf) : x[0] > c.end ? x[2] : null) : x[2] ? Math.max(0, x[2] - used) : null, sh: null, pr: null, m: k === "res" ? null : x[2], net: 0, part: null, w: null, since: null, plan: 1 });
            });
        });
        return deals;
    };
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
    const found = (without) => {
        const q = OFF.q.trim().toLowerCase(),
            only = by[q.toUpperCase()],
            on = (k) => k !== without;
        return ledger().filter(
            (x) =>
                (!OFF.warr || x.w) &&
                (!on("kind") || !OFF.kind || (OFF.kind === "sold" ? SOLD.includes(x.k) : OFF.kind === "open" ? x.plan && !x.off && !x.again : OFF.kind === "gone" ? x.off : x.k === OFF.kind)) &&
                (!on("span") || days(x.d, MADE) <= +OFF.span) &&
                (!on("size") || !OFF.size || (x.m || 0) >= +OFF.size) &&
                (!on("lvl") || OFF.lvl === "" || x.c.l === +OFF.lvl) &&
                (!OFF.mine || mine.includes(x.c.t)) &&
                (!only || x.c === only) &&
                (!q || x.c.t.toLowerCase().startsWith(q) || (" " + x.c.n.toLowerCase()).includes(" " + q)),
        );
    };
    // each choice says how many it would leave
    const choose = (k, name, options, test) => {
        const rest = found(k);
        return `<select data-o="${k}" aria-label="${name}"${OFF[k] !== "" && !(k === "span" && OFF[k] === "365") ? ' class="on"' : ""}>${options.map(([v, t]) => `<option value="${v}"${OFF[k] === v ? " selected" : ""}>${t} (${rest.filter((x) => test(x, v)).length.toLocaleString("en-US")})</option>`).join("")}</select>`;
    };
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
    function offerings(keep) {
        const a = found(),
            sold = a.filter((x) => !x.plan && !x.odd && x.m),
            [, key] = LED[OFF.s],
            row = keep && root.activeElement?.dataset.deal,
            at = keep && $(".off .sc") ? [$(".off .sc").scrollLeft, root.activeElement?.id === "oq" ? root.activeElement.selectionStart : -1, $(".off .sc").scrollTop] : null;
        a.sort((x, y) => {
            const p = key(x),
                q = key(y);
            return p == null ? (q == null ? 0 : 1) : q == null ? -1 : (p < q ? -1 : p > q ? 1 : x.d < y.d ? 1 : -1) * (OFF.up ? 1 : -1);
        });
        const months = [];
        for (let i = 11; i >= 0; i--) {
            const day = new Date(Date.UTC(+MADE.slice(0, 4), +MADE.slice(5, 7) - 1 - i, 15)).toISOString().slice(0, 7);
            months.push([day, sold.filter((x) => x.d.startsWith(day)).reduce((s, x) => s + x.m, 0)]);
        }
        const top = Math.max(1, ...months.map((x) => x[1]));
        $(".full").innerHTML = `<div class="off"><div class="fil wd"><input id="oq" type="search" placeholder="Company or ticker" value="${esc(OFF.q)}" aria-label="Company or ticker">${choose("kind", "Kind", [["", "Every Kind"], ["sold", "All Sold"], ["open", "All Open Plans"], ["gone", "Withdrawn Plans"], ...Object.entries(SORTS)], (x, v) => !v || (v === "sold" ? SOLD.includes(x.k) : v === "open" ? x.plan && !x.off && !x.again : v === "gone" ? x.off : x.k === v))}${choose("span", "Time", [["30", "30 Days"], ["90", "90 Days"], ["180", "6 Months"], ["365", "1 Year"]], (x, v) => days(x.d, MADE) <= +v)}${choose("size", "Size", [["", "Any Amount"], ["10000000", "Over $10M"], ["50000000", "Over $50M"], ["100000000", "Over $100M"], ["500000000", "Over $500M"]], (x, v) => (x.m || 0) >= +v)}${choose("lvl", "12M Risk", [["", "Any Risk"], ["3", "Very High"], ["2", "High"], ["1", "Some"], ["0", "Low"]], (x, v) => v === "" || x.c.l === +v)}<button class="bt" data-omine aria-pressed="${!!OFF.mine}">★ My List</button></div>
<div class="sumo"><div><small>Sales With an Amount</small><b>${sold.length.toLocaleString("en-US")}</b></div><div><small>Money Raised</small><b>${usd(sold.reduce((s, x) => s + x.m, 0))}</b></div><div><small>Companies</small><b>${new Set(a.map((x) => x.c.t)).size.toLocaleString("en-US")}</b></div><button data-warr aria-pressed="${!!OFF.warr}"><small>With Warrants</small><b>${sold.filter((x) => x.w).length.toLocaleString("en-US")}</b></button><div class="mb" role="img" aria-label="Money raised by month">${months.map(([m, v]) => `<span title="${new Date(m + "-15T12:00Z").toLocaleDateString("en-US", { month: "long", year: "numeric" })}: ${usd(v)}"><i style="height:${Math.round((v / top) * 34) + 1}px"></i>${new Date(m + "-15T12:00Z").toLocaleDateString("en-US", { month: "narrow" })}</span>`).join("")}</div></div>
<div class="cnt"><span><b>${a.length.toLocaleString("en-US")}</b> sales and plans</span><span class="r"><button class="lk" data-ocols aria-expanded="${!!OFF.cols}">Columns ${ledCols().length} of ${Object.keys(LED).length}</button></span></div><div class="cols"${OFF.cols ? "" : " hidden"}>${Object.entries(LED)
            .slice(2)
            .map(([k, v]) => `<label><input type="checkbox" data-ocol="${k}"${ledCols().some((x) => x[0] === k) ? " checked" : ""}>${v[0]}</label>`)
            .join("")}</div>
<div class="sc edge"><table class="rows"><thead><tr>${ledCols().map(([k, v]) => `<th class="o-${k}"${OFF.s === k ? ` aria-sort="${OFF.up ? "ascending" : "descending"}"` : ""}><button data-osort="${k}">${v[0]}</button></th>`).join("")}</tr></thead><tbody>${a
            .slice(0, OFF.n)
            .map((x, i) => `<tr tabindex="${i ? -1 : 0}" data-deal="${esc(x.path)}"${x.plan ? " data-plan" : ""}${OFF.at === x.path ? ' class="me" aria-expanded="true"' : ""}>${ledCols().map(([k, v]) => `<td class="o-${k}">${v[2](x)}</td>`).join("")}</tr>${OFF.at === x.path ? `<tr class="dl"><td colspan="${ledCols().length}">${x.c.full ? terms(x) : '<p class="empty">One moment.</p>'}</td></tr>` : ""}`)
            .join("")}</tbody></table>${a.length ? "" : '<p class="empty">Nothing fits. Take a filter away.</p>'}${a.length > OFF.n ? `<button class="lk more" data-omore>Show More of ${a.length.toLocaleString("en-US")}</button>` : ""}<p class="nt">Read by our program from SEC filings of the companies in this tool, so a sale whose terms it couldn't read for certain is missing. "Net" is after costs. New Shares compares a sale with today's other shares. Left of Plan is the plan less the sales that we know, so it can be less than shown. Sales without a filing of their own aren't here.</p></div></div>`;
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
        filed = (c) => {
            const u = new Set();
            return [...(c.mg ? [[c.mg[0], c.mg[1], "merger"]] : []), ...c.si.map((x) => [x[0], x[1], x[2]]), ...c.sl.map((x) => [x[0], x[3], ""])].filter((x) => days(x[0], MADE) <= FEED && !u.has(x[1]) && u.add(x[1]))
                .filter((x, i, all) => !(/^8-K/.test(c.sl.find((y) => y[3] === x[1])?.[1] || "") && all.some((y) => y !== x && c.sd.some((z) => z[1] === y[1]) && days(y[0], x[0]) >= 0 && days(y[0], x[0]) <= 7 && !c.sd.some((z) => z[1] === x[1])))); // the same sale told twice
        },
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
        if (before != null && before !== c.l) a.push(["Rating", `${NAMES[before]}, ${pct(c.pb)}`, `${NAMES[c.l]}, ${pct(c.p)}`, c.l > before, "in 3 months"]);
        else if (c.dp != null && Math.abs(c.dp) >= 0.1) a.push(["12M Risk", pct(c.pb), pct(c.p), c.dp > 0, "in 3 months"]);
        if (jump >= 1.1 && days(q[0], MADE) <= FEED) a.push(["Share count", big(o[1]), big(q[1]), true, `${gr(jump)}, report cover of ${when(q[0])}`]);
        if (c.m != null && c.m < 6 && (c.m0 == null || c.m0 >= 6)) a.push(["Cash runway", c.m0 == null ? "" : `${mon(Math.max(0, c.m0))} months at its report`, c.m <= 0 ? "Est. depleted" : c.m < 0.95 ? "Under a month" : `${mon(c.m)} months`, true, "today"]);
        return a;
    };
    // companies that came into a saved search since the last visit, {search: [tickers]}
    const fitting = (f) => {
            const was = FILTERS.map((k) => S[k]);
            FILTERS.forEach((k, i) => (S[k] = f[i]));
            const a = C.filter((c) => fits(c)).map((c) => c.t);
            FILTERS.forEach((k, i) => (S[k] = was[i]));
            return a;
        },
        came2 = kept.map((k) => {
            const now = fitting(k.f),
                old = k.made === MADE ? k.was : k.t;
            if (k.made !== MADE) Object.assign(k, { was: k.t || now, t: now, made: MADE });
            return now.filter((t) => old && !old.includes(t));
        });
    if (kept.length)
        try {
            localStorage.setItem(VIEWS, JSON.stringify(kept));
        } catch {}
    const searches = () =>
        kept.length
            ? `<section><h3>Saved Searches</h3><table><tbody>${kept
                  .map((k, i) => `<tr><td><button class="lk" data-view="${i}">${esc(k.n)}</button></td><td>${(came2[i] || []).length ? `<b>${came2[i].length} new</b>: ${came2[i].slice(0, 8).map((t) => `<button class="lk" data-go="${t}">${t}</button>`).join(", ")}` : '<span class="mu">Nobody new at the last update</span>'}</td></tr>`)
                  .join("")}</tbody></table></section>`
            : "";
    async function alerts() {
        const own = watched();
        if (!own.length) {
            $(".full").innerHTML = '<div class="alr"><h3>Alerts</h3><p class="nt">Here you see what your companies filed on new shares. Open a company and press Add, or paste tickers into the search of Companies.</p><button class="bt" data-v="co">Choose Companies</button>' + searches() + "</div>";
            return;
        }
        $(".full").innerHTML = '<p class="empty">One moment.</p>';
        try {
            await Promise.all(own.map((t) => full(by[t])));
        } catch {
            failed($(".full"));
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
        $(".full").innerHTML = `<div class="alr"><div class="alh"><h3>Alerts <small>what ${mine.length ? "My List" : "My Stocks"} filed on new shares in ${FEED} days</small></h3><p class="nt">${seen == null ? "From your next visit on, what is new is marked." : n ? `<b>${n} new</b> since you last looked.` : "Nothing new since you last looked."} ${own.length} ${own.length === 1 ? "company" : "companies"}, SEC filings up to ${when(NEWEST)}.</p></div>${searches()}${((w) => (w.length ? `<section><h3>What Changed in Their Figures</h3><table><thead><tr><th>Company</th><th>What</th><th>Before</th><th>Now</th><th>When</th></tr></thead><tbody>${w.map(([c, x]) => `<tr><td><button data-go="${c.t}">${who(c)}</button></td><td>${x[0]}</td><td>${x[1] || "–"}</td><td><b class="${x[3] ? "up" : "dn"}">${x[2]}</b></td><td class="mu">${x[4]}</td></tr>`).join("")}</tbody></table></section>` : ""))(own.flatMap((t) => turned(by[t]).map((x) => [by[t], x])))}<h3 style="margin-top:22px">What They Filed</h3>${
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
        const a = S.cmp.map((t) => by[t]);
        try {
            await Promise.all(a.map(full));
        } catch {
            failed($(".full"));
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
            return [
                `${NAMES[c.l]} risk${why !== "None" ? `. Strongest signs: ${why.toLowerCase()}` : ""}.`,
                c.m == null ? "It makes cash." : c.m <= 0 ? "Its cash is estimated depleted at last year's pace." : `Cash for ${c.m < 0.95 ? "under a month" : `${String(mon(c.m)).includes("+") ? "over 100" : `about ${mon(c.m)}`} months`}.`,
                last ? `Sold ${{ notes: "notes", preferred: "preferred stock" }[last[8]] || "shares"} for ${usd(last[4])} on ${when(last[0])}.` : c.dr ? `Sold shares for ${usd(c.dr[1])} at the market.` : "No sale with clear terms in a year.",
            ].join(" ");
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
            ["Rating", (c) => NAMES[c.l]],
            ["Change in 3 months", COL.dp[2], (c) => c.dp, 1],
            ["Cash"],
            ["Market cap", (c) => usd(c.v)],
            ["Cash runway, months", (c) => mon(c.m), (c) => c.m ?? 1e9, -1],
            ["Cash, with what came since", (c) => usd(c.cn)],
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
            ["Its own words on cash", (c) => (c.la ? (says(c) > 4 ? `<b>${Math.round(says(c))} months longer:</b> ` : "") + esc((c.la[0].startsWith("not ") ? "Not enough " : enough(c)) + c.la[0].replace(/^not /, "")) : "–")],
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
            `<div class="cmp" style="--n:${a.length}"><h3 style="margin-bottom:6px;flex-wrap:wrap">Compare <small>up to six. Bold: the highest risk of the row. Money raised and size aren't marked, as more isn't worse.</small><button class="bt" data-cmpcsv title="With a free account, 5 a month" style="margin-left:auto">↓ Excel</button><button class="bt" data-print>Print</button><input class="sel" id="cq" list="cl" placeholder="Add a company or ticker" style="width:230px"${a.length >= SIDE ? " disabled" : ""}><datalist id="cl">${C.slice(
                0,
                2443,
            )
                .map((c) => `<option value="${c.t}">${esc(c.n)}</option>`)
                .join("")}</datalist></h3>${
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
        if (D.year && !YEAR.length)
            try {
                YEAR = await load(`${D.folder}/year.json`);
            } catch {
                failed($(".full"));
                return;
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
            `<div class="rec"><div><section><h3>${Q("right", "How Often We Were Right")}</h3><p class="nt" style="margin:2px 0 6px">${t.cases.toLocaleString("en-US")} ratings of ${t.companies.toLocaleString("en-US")} companies, made for each June 30 and December 31 from June 2017 to December 2025. Right means at least 25% more shares in the report a year later, after stock splits. The rules learned from ratings up to June 2016 and saw only what was filed by each day. All were made in 2026, so none was published at the time. Small: where the true figure lies with 95% certainty.</p><table><thead><tr><th>Rating</th><th>Added 25%+</th><th>Only After the Rating</th><th>Ratings</th><th>No Result</th></tr></thead><tbody>${[3, 2, 1, 0].map((i) => `<tr><td><i class="dot ${G[i]}"></i> ${NAMES[i]}</td><td><b>${(r.levels[i].share * 100).toFixed(i ? 0 : 1)} of 100</b><small class="to">${t.levels[i].range.map((x) => (x * 100).toFixed(i ? 0 : 1)).join(" to ")}</small></td><td>${(t.after.shares[i] * 100).toFixed(i ? 0 : 1)}</td><td>${r.levels[i].cases.toLocaleString("en-US")}</td><td>${Math.round((t.levels[i].gone + t.levels[i].unclear) * 100)}%</td></tr>`).join("")}</tbody></table></section>
 <section><h3>Why Results Are Missing <small>of 100 ratings</small></h3><table><thead><tr><th>Reason</th>${[3, 2, 1, 0].map((i) => `<th>${NAMES[i]}</th>`).join("")}</tr></thead><tbody>${[
     ["Share counts can't be compared", "unclear"],
     ["Bought or merged", "bought"],
     ["Bankrupt", "bankrupt"],
     ["No later report for another reason", "other"],
 ]
     .map(([n, k]) => `<tr><td>${n}</td>${[3, 2, 1, 0].map((i) => `<td>${(t.missing[k][i] * 100).toFixed(1)}</td>`).join("")}</tr>`)
     .join("")}</tbody></table><p class="nt">These count neither as right nor as wrong. If every one of them had been wrong, Very High would be right in ${Math.round(r.levels[3].share * (1 - t.levels[3].gone - t.levels[3].unclear) * 100)} of 100.</p></section>
 <section><h3>What $1,000 Became in a Year <small>19,790 June ratings</small></h3><table style="margin-top:4px"><tbody>${[3, 2, 1, 0].map((i) => `<tr><td><i class="dot ${G[i]}"></i> ${NAMES[i]}</td><td style="width:55%">${out(i)}</td><td><b>$${m.middle[i].toLocaleString("en-US")}</b></td></tr>`).join("")}</tbody></table><p class="nt">Of 100 shares: red lost half or more, pink lost less, green gained, grey has no price. The dollars are the middle case of those with a price, without dividends, which makes Low look a little worse than it was. Companies that went bankrupt or were bought often have no price, so the real losses may be larger. Weak companies often fall anyway, so new shares aren't the only reason.</p></section>
 <section><h3>Year by Year <small>added 25%+, of 100</small></h3><table><thead><tr><th>Rated In</th>${[3, 2, 1, 0].map((i) => `<th>${NAMES[i]}</th>`).join("")}</tr></thead><tbody>${r.years.map((y) => `<tr><td>${y.year}</td>${[3, 2, 1, 0].map((i) => `<td>${i === 3 ? "<b>" : ""}${p0(y.shares[i])}</td>`).join("")}</tr>`).join("")}</tbody></table></section></div>
 <div><section><h3>${Q("cal", "What We Said and What Came")}</h3><p class="nt" style="margin:2px 0 8px">Each dot is a group of ratings with a similar chance, its line the 95% range. On the dashed line, what we said is what came.</p><svg viewBox="0 0 420 214" style="width:100%" class="cal" role="img" aria-label="Said and came">${bars}</svg><p class="nt"></p><details class="nt"><summary>The Numbers</summary><table><thead><tr><th>We Said</th><th>What Came</th><th>95% Range</th><th>Ratings</th></tr></thead><tbody>${B.map((b) => `<tr><td>${p0(b[0])} to ${p0(b[1])}%</td><td>${p0(b[5])}%</td><td>${b[6].map(p0).join(" to ")}%</td><td>${b[2].toLocaleString("en-US")}</td></tr>`).join("")}</tbody></table></details><p class="nt">Most dots lie above the line, so the first formula was too low in the middle. Every chance in this tool is corrected with these results. The same correction learned from 2017 to 2020 also fit 2022 to 2025 better.</p></section>
 <section><h3>By Size of the Company <small>of 100</small></h3><table><thead><tr><th>Assets</th><th>Ratings</th><th>Did It, %</th><th>Very High Right</th><th>${Q("auc", "Right Order")}</th></tr></thead><tbody>${t.size.map((s) => `<tr><td>${s[0]}</td><td>${s[1].toLocaleString("en-US")}</td><td>${p0(s[2])}</td><td>${p0(s[4])}<span class="mu">% of ${s[5].toLocaleString("en-US")}</span></td><td>${p0(s[3])}</td></tr>`).join("")}</tbody></table></section>
 <section><h3>By Industry <small>of 100</small></h3><table><thead><tr><th>Industry</th><th>Ratings</th><th>Did It, %</th><th>Very High Right</th><th>${Q("auc", "Right Order")}</th></tr></thead><tbody>${t.industry.map((s) => `<tr><td>${s[0]}</td><td>${s[1].toLocaleString("en-US")}</td><td>${p0(s[3])}</td><td>${s[5] < 30 ? '<span class="mu">too few</span>' : `${p0(s[4])}<span class="mu">% of ${s[5].toLocaleString("en-US")}</span>`}</td><td>${p0(s[6])}</td></tr>`).join("")}</tbody></table></section>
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
 <section><h3>Ratings Published Before the Result</h3><table><tbody><tr><td>First saved</td><td>December 31, 2026</td></tr><tr><td>Results so far</td><td>None yet</td></tr><tr><td>First results</td><td>From the end of 2027</td></tr></tbody></table><p class="nt">Each week's ratings are saved with their date and never changed. Their hits and misses will stand here, apart from the test.</p></section></div>
 ${
     D.year
         ? `<div><div class="fil"><h3>Check Every Rating of 2024 <small>${YEAR.length.toLocaleString("en-US")}</small></h3><input id="rq" placeholder="Company" type="search" value="${esc(S.rq)}"><div class="pl">${Object.entries(
               RF,
           )
               .map(([k, v]) => `<button data-rf="${k}" aria-pressed="${S.rf === k}">${v[0]} <small>${YEAR.filter(v[1]).length.toLocaleString("en-US")}</small></button>`)
               .join("")}</div></div><div class="sc yr" id="yr"></div></div>`
         : ""
 }</div>`;
        if (D.year) yr();
    }
    let YEAR = [];
    const did = (y) => y[5] === "25% more",
        RF = {
            wrong: ["Very High, Wrong", (y) => y[6] === "Very High" && y[5] === "Less"],
            ok: ["Very High, Right", (y) => y[6] === "Very High" && did(y)],
            miss: ["Low, but It Happened", (y) => y[6] === "Low" && did(y)],
            unk: ["No Result", (y) => !did(y) && y[5] !== "Less"],
            all: ["All", () => true],
        };
    function yr() {
        const a = YEAR.filter(RF[S.rf][1])
            .filter((y) => !S.rq || y[0].toLowerCase().includes(S.rq.toLowerCase()))
            .sort((x, y) => y[3] - x[3]);
        $("#yr").innerHTML = `<table><thead><tr><th>Company</th><th>Rated On</th><th>Chance</th><th>Shares a Year Later</th></tr></thead><tbody>${a
            .slice(0, 300)
            .map(
                (y) =>
                    `<tr><td><a target="_blank" rel="noopener" href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${y[1]}&type=10-" class="nm">${esc(y[0])}</a></td><td>${dt(y[2], 1)}</td><td>${pct(y[3])}</td><td>${did(y) || y[5] === "Less" ? (y[4] < 0.7 ? gr(y[4]) + ' <span class="mu" title="Most likely a merger of shares that we missed. We still count it as wrong">?</span>' : y[4] > 1.2 && y[4] < 1.3 ? "+" + ((y[4] - 1) * 100).toFixed(1) + "%" : gr(y[4])) : `<span class="mu">${y[5] === "No later report" ? "No report" : "Not comparable"}</span>`}</td></tr>`,
            )
            .join("")}</tbody></table>${a.length > 300 ? `<p class="nt" style="padding:0 14px 12px">The first 300 of ${a.length.toLocaleString("en-US")}. Search for a name to see others.</p>` : ""}`;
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
        ["Cash runway today, months", "Cash, less what was used since, divided by the use of the last four quarters with equipment. 0 means estimated depleted at that pace. Empty means that operations bring in cash."],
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
            "Estimated depleted around",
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
        root.querySelectorAll("nav [data-v]").forEach((b) => b.setAttribute("aria-selected", b.dataset.v === S.v));
        app.classList.toggle("one", S.v === "co" && !!S.phone);
        app.dataset.s = S.seg;
        const w = $("#w");
        if (S.v === "co") {
            if (!$(".work")) {
                w.innerHTML = `<div class="work"><div class="bk"><button data-back>← List</button><b></b></div><div class="seg">${["Overview", "Cash and Filings", "What If"].map((n, i) => `<button data-seg="${i}">${n}</button>`).join("")}</div><div class="list"></div><div class="mid"></div><div class="rt"></div></div>`;
            }
            side();
            company();
            seg();
        } else {
            w.innerHTML = '<div class="full" style="height:100%"></div>';
            ({ tab: wide, off: offerings, cmp: compare, al: alerts, rec: record })[S.v]();
        }
        $("#cn").textContent = S.cmp.length || "";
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
        try {
            localStorage.setItem(LAST_VIEW, JSON.stringify({ v: S.v, t: S.t, cmp: S.cmp, f: now(), auto: S.auto }));
        } catch {}
    };
    const address = (t) => {
        const u = place(),
            was = history.state || {};
        if (innerWidth < 900) {
            if (!was.dilution || was.dilution === "list") history.replaceState({ ...was, dilution: "list" }, "");
            (was.dilution && was.dilution !== "list" ? history.replaceState : history.pushState).call(history, { ...was, dilution: t }, "", u);
        } else history.replaceState({ ...was, dilution: t }, "", u);
    };
    const again = () => {
        keepView();
        $("#say").textContent = `${rows().length} of ${C.length} companies`;
        if (S.v === "tab") return wide();
        side();
        if (innerWidth >= 900) {
            const a = rows();
            if (a.length && !a.some((c) => c.t === S.t)) {
                S.t = a[0].t;
                side(1);
                company();
            }
        }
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
        const was = S.phone && S.v === "co",
            y = scrollY; // before the list goes, as the page gets shorter then
        S.t = t;
        S.phone = 1;
        opened = 1;
        S.seg = 0;
        if (S.v !== "co") {
            S.v = "co";
            draw();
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
            const x = ledger().find((y) => y.path === d.deal);
            OFF.at = OFF.at === d.deal ? null : d.deal;
            offerings(1);
            if (OFF.at && !x.c.full) full(x.c).then(() => S.v === "off" && OFF.at === d.deal && offerings(1), () => S.v === "off" && failed($(".off .dl td")));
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
            S.n = 120;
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
            S.g = d.g === "" ? null : S.g === +d.g ? null : +d.g;
            if (d.g === "") S.mine = 0;
            S.n = 120;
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
            mine = [...new Set([...mine, ...(many() || rows().map((c) => c.t))])];
            try {
                localStorage.setItem(LIST, JSON.stringify(mine));
            } catch {}
            keep();
            S.q = "";
            S.mine = 1;
            S.s = "urg";
            S.d = -1;
            again();
        } else if ("keepview" in d) {
            kept = [...kept, { n: named(), f: now(), o: [S.s, S.d], t: rows().map((c) => c.t), made: MADE }].slice(-6);
            store();
            again();
        } else if ("unview" in d) {
            kept.splice(+d.unview, 1);
            store();
            again();
        } else if ("view" in d) {
            FILTERS.forEach((k, i) => (S[k] = kept[+d.view].f[i]));
            if (kept[+d.view].o) [S.s, S.d] = kept[+d.view].o;
            Object.assign(S, { mine: 0, q: "", n: 120 });
            if (S.v !== "co" && S.v !== "tab") return root.querySelector('nav [data-v="tab"]').click();
            again();
        } else if ("reset" in d) {
            Object.assign(S, { g: null, ind: "", cash: "", plan: "", val: "", more: "", q: "", mine: 0 });
            again();
        } else if ("open" in d) {
            S.open = !S.open;
            side();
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
            $("#cn").textContent = S.cmp.length || "";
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
                ...similar(by[S.t])
                    .slice(0, 3)
                    .map((c) => c.t),
            ];
            S.v = "cmp";
            draw();
        } else if (d.rm) {
            S.cmp = S.cmp.filter((x) => x !== d.rm);
            keepView();
            compare();
            $("#cn").textContent = S.cmp.length || "";
        } else if (d.rf) {
            S.rf = d.rf;
            root.querySelectorAll("[data-rf]").forEach((x) => x.setAttribute("aria-pressed", x.dataset.rf === d.rf));
            yr();
        } else if ("back" in d) {
            if (opened) history.back();
            else toList();
        } else if ("ocols" in d) {
            OFF.cols = !OFF.cols;
            offerings(1);
        } else if ("print" in d) print();
        else if (d.seg) {
            S.seg = +d.seg;
            seg();
            $(".rt").scrollTop = 0;
            if (innerWidth < 900) top();
            if (S.seg === 0) chart(by[S.t]);
        }
    });
    root.addEventListener("input", (e) => {
        if (e.target.id === "oq") {
            OFF.q = e.target.value;
            return offerings(1);
        }
        const i = e.target;
        if (i.id === "q") {
            S.q = i.value.trim();
            S.n = 120;
            if (S.v === "tab") {
                const p = i.selectionStart;
                wide();
                $("#q").focus();
                $("#q").setSelectionRange(p, p);
            } else side();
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
            S.n = 120;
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
            yr();
        } else if (i.id === "cq") {
            const t = i.value.trim().toUpperCase();
            if (by[t] && !S.cmp.includes(t) && S.cmp.length < SIDE && e.inputType !== "insertText") {
                S.cmp.push(t);
                keepView();
                compare();
                $("#cn").textContent = S.cmp.length;
            }
        }
    });
    root.addEventListener("change", (e) => {
        const i = e.target;
        if (i.dataset.tick) {
            const t = i.dataset.tick;
            if (i.checked && S.cmp.length >= SIDE) root.querySelectorAll(`[data-tick="${CSS.escape(S.cmp.shift())}"]`).forEach((x) => (x.checked = false));
            S.cmp = i.checked ? [...S.cmp, t] : S.cmp.filter((x) => x !== t);
            $("#cn").textContent = S.cmp.length || "";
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
            offerings(1);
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
        S.n = 120;
        again();
    });
    on(document, "keydown", (e) => {
        const at = e.composedPath()[0];
        if (at.id === "cq" && e.key === "Enter") {
            const v = at.value.trim(),
                t = by[v.toUpperCase()] || C.find((c) => c.n.toLowerCase().startsWith(v.toLowerCase()));
            if (t && !S.cmp.includes(t.t) && S.cmp.length < SIDE) {
                S.cmp.push(t.t);
                keepView();
                compare();
                $("#cn").textContent = S.cmp.length;
            }
            return;
        }
        if (at.id === "q" && e.key === "Enter") {
            const a = rows();
            if (a[0]) pick((by[S.q.toUpperCase()] || a[0]).t);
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
            $("#q")?.focus();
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
    const grow = (b) => {
        const a = rows();
        if (S.n < a.length) {
            S.n += 120;
            const t = b.scrollTop;
            b.innerHTML = table(S.v === "tab" ? shownCols() : S.more === "up" || S.more === "down" ? ["n", "p", "dp", "m"] : ["n", "p", "v", "m"], a);
            b.scrollTop = t;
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
        if (t === "list") {
            if (S.v === "co") toList();
        } else if ((by[t] && t !== S.t) || !S.phone) {
            S.t = t;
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
    const wish = new URLSearchParams(location.search),
        asked = (wish.get("company") || location.hash.slice(1)).toUpperCase(),
        tab = wish.get("view");
    S.g = 3;
    S.auto = 1;
    let last = null;
    try {
        last = JSON.parse(localStorage.getItem(LAST_VIEW) || "null");
    } catch {}
    const known = { ind: (v) => INDS.includes(v) || v === "!Medicines", cash: (v) => v in CASH, plan: (v) => v in PLANS, val: (v) => v in VAL, more: (v) => v in MORE };
    const filter = (k, v) => {
        if (k === "g") S.g = /^[0-3]$/.test(v) ? +v : null;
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
    if (!by[S.t]) S.t = C.find((c) => c.l === 3)?.t || C[0].t;
    S.cmp = (wish.get("with")?.toUpperCase().split(".") || last?.cmp || []).filter((t) => by[t]).slice(0, SIDE);
    if (tabs.some(([key]) => key === tab)) S.v = tab;
    draw();
}
