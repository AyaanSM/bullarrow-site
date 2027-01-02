// The ratings behind Share Dilution Risk, worked out where nobody can copy them: at the server. dilution.js here answers the tool with what
// this gives, and visitor_tools/dilution.js only draws it. docs/new-shares.md says what the short names of the fields mean.

export const PAGE = 120; // companies in one answer
export const LED_PAGE = 300;

/** C is list.json, one line for each company, and D has the day of the ratings (made) and the limits of the levels. */
export function ratings(C, D) {
    const by = Object.fromEntries(C.map((c) => [c.t, c])),
        MADE = D.made,
        FEED = 120, // days
        SORTS = { pub: "Public Offering", priv: "Private Placement", note: "Convertible Notes", pref: "Convertible Preferred", atm: "At-the-Market Plan", shelf: "Shelf Registration", s1: "Registered Offering", res: "Holders' Resale" },
        SOLD = ["pub", "priv", "note", "pref"],
        NEWEST = C.reduce((a, c) => [a, c.sl[0]?.[0] || "", c.si[0]?.[0] || ""].sort().at(-1), ""),
        gone = (c, path) => !!c.pf?.[path]?.[2];

    const days = (a, b) => (Date.parse(b) - Date.parse(a)) / 864e5,
        sig = (x, n = 3) => Number(x.toPrecision(n)).toLocaleString("en-US");
    const big = (x, d = "") => {
            if (x == null) return "–";
            const a = Math.abs(x),
                s = x < 0 ? "−" : "";
            return s + d + (a >= 1e12 ? sig(a / 1e12) + "T" : a >= 9.995e8 ? sig(a / 1e9) + "B" : a >= 9.995e5 ? sig(a / 1e6) + "M" : a >= 1e3 ? sig(a / 1e3) + "K" : sig(a));
        },
        usd = (x) => big(x, "$");
    const gr = (g) => (g == null ? "–" : g >= 3 ? sig(g, 2) + "×" : (g >= 1 ? "+" : "−") + (Math.abs(g - 1) < 0.0995 || g < 0.005 ? (Math.abs(g - 1) * 100).toFixed(1) : Math.round(Math.abs(g - 1) * 100)) + "%");
    const dt = (d, y) => new Date(d + "T12:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC", ...(y ? { year: "numeric" } : {}) }),
        when = (d) => dt(d, days(d, MADE) > 360),
        mon = (m) => (m == null ? "Makes cash" : m <= 0 ? "Not known" : m < 0.95 ? "Under 1" : m >= 100 ? "100+" : m >= 10 ? Math.round(m) : m.toFixed(1));
    const JUST = 14, // days that a sale stands on Overview
        FRESH = 45, // days that a sale or a plan counts as new
        LEVELS = ["Low", "Some", "High", "Very High"];
    const LV = (p) => D.limits.filter((x) => p >= x).length;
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
    const inIndustry = (c, name) => (name[0] === "!" ? c.i !== name.slice(1) : c.i === name);
    let S = {}, OFF = {}, mine = []; // what is asked for now. Nothing waits in between, so two answers can't mix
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
        open = (c) => c.m != null && c.m <= 0; // its reported cash alone would be gone. Credit, securities and later money are not all in our figures, so nobody can say that a company has none left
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
            open(c) ? "" : c.m != null && c.m < 6 ? `cash for ${String(mon(c.m)).toLowerCase()} mo` : "",
            c.sl[0] && days(c.sl[0][0], MADE) <= 90 ? `filed on new shares ${when(c.sl[0][0])}` : "",
            c.dp >= 0.05 ? `risk up ${Math.round(c.dp * 100)}` : "",
            c.g >= 1.25 ? `shares ${gr(c.g)}` : "",
        ]
            .filter(Boolean)
            .slice(0, 2)
            .join(", ")
            .replace(/^./, (x) => x.toUpperCase()) || "Nothing pressing";
    const many = () => {
        const a = S.q
            .toUpperCase()
            .split(/[\s,;]+/)
            .filter(Boolean);
        return a.length > 1 && a.every((t) => by[t]) ? a : null;
    };
    const between = (x, a, b) => (a === "" || x >= +a) && (b === "" || x <= +b);
    const fits = (c, g = S.q || S.mine ? null : S.g) =>
        (g == null || String(g).includes(c.l)) &&
        (!S.mine || mine.includes(c.t)) &&
        (!S.ind || inIndustry(c, S.ind)) &&
        (!S.cash || (S.cash === "own" ? c.m != null && !open(c) && between(c.m, S.m0, S.m1) : S.cash === "99" ? c.m == null : S.cash === "g" ? c.gap > 0 : S.cash === "x" ? open(c) : c.m != null && c.m < +S.cash && !open(c))) &&
        (S.plan === "" || (S.plan === "0" ? !c.pl && !c.lf && !c.f[3] : S.plan === "o" ? c.os > 0 : c.pl && days(c.pl, MADE) <= +S.plan)) &&
        (!S.val || (c.v != null && S.val === "own" ? between(c.v / 1e6, S.v0, S.v1) : c.v != null && { a: c.v < 5e7, b: c.v >= 5e7 && c.v < 2.5e8, c: c.v >= 2.5e8 && c.v < 1e9, d: c.v >= 1e9, e: c.v >= 5e7 && c.v < 1e9, f: c.v >= 5e7 }[S.val])) &&
        (!S.more ||
            { up: c.dp >= 0.05, down: c.dp != null && c.dp <= -0.05, priv: c.pv > 0, big: c.fv > 0.5, grew: c.g >= 1.25, rev: c.rv, deal: c.si.length > 0, sold: c.sd[0] && days(c.sd[0][0], MADE) <= 90, doubt: c.db, room: c.lf }[
                S.more
            ]) &&
        (!S.q || (many() ? many().includes(c.t) : false) || (!many() && (c.t.startsWith(S.q.toUpperCase()) || (" " + c.n.toLowerCase()).includes(" " + S.q.toLowerCase()))));
    // what a column is sorted by
    const KEY = {
        urg: ["", (c) => (c.m == null || (c.pr > 0 && !c.l) ? 0 : open(c) ? 2 : c.m < 3 ? 3 : c.m < 6 ? 2 : c.m < 12 ? 1 : 0) + (c.db && !c.old ? 1.5 : 0) + (c.sl[0] && days(c.sl[0][0], MADE) <= 45 ? 0.5 : 0) + 2 * c.p],
        n: ["", (c) => c.n],
        p: ["", (c) => c.p],
        dp: ["", (c) => c.dp],
        wy: ["", (c) => whyd(c) || null],
        v: ["", (c) => c.v],
        m: ["", (c) => c.m ?? (c.u > 0 ? null : 1e9)],
        u: ["", (c) => (c.u > 0 ? c.u + c.k : null)],
        g: ["", (c) => c.g],
        g2: ["", (c) => c.g2],
        ra: ["", (c) => c.ra || null],
        fs: ["", (c) => c.fs || c.at?.[0] || null],
        fv: ["", (c) => c.fv || null],
        pl: ["", (c) => c.pl || null],
        pv: ["", (c) => c.pv],
        ad: ["", (c) => c.ad],
        i: ["", (c) => c.i],
    };
    const rows = () => {
        const k = KEY[S.s][1],
            a = C.filter((c) => fits(c));
        const typed = S.q.trim().toUpperCase();
        return a.sort((x, y) => {
            if (typed && (x.t === typed) !== (y.t === typed)) return x.t === typed ? -1 : 1;
            const p = k(x),
                q = k(y);
            return p == null ? (q == null ? 0 : 1) : q == null ? -1 : typeof p === "string" ? S.d * -p.localeCompare(q) * -1 : S.d * (p - q);
        });
    };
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
    const useOf = (c) => (c.u > 0 ? c.u + c.k : 0);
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
                (!on("ind") || !OFF.ind || inIndustry(x.c, OFF.ind)) &&
                (!OFF.mine || mine.includes(x.c.t)) &&
                (!only || x.c === only) &&
                (!q || x.c.t.toLowerCase().startsWith(q) || (" " + x.c.n.toLowerCase()).includes(" " + q)),
        );
    };
    const filed = (c) => {
            const u = new Set();
            return [...(c.mg ? [[c.mg[0], c.mg[1], "merger"]] : []), ...c.si.map((x) => [x[0], x[1], x[2]]), ...c.sl.map((x) => [x[0], x[3], ""])].filter((x) => days(x[0], MADE) <= FEED && !u.has(x[1]) && u.add(x[1]))
                .filter((x, i, all) => !(/^8-K/.test(c.sl.find((y) => y[3] === x[1])?.[1] || "") && all.some((y) => y !== x && c.sd.some((z) => z[1] === y[1]) && days(y[0], x[0]) >= 0 && days(y[0], x[0]) <= 7 && !c.sd.some((z) => z[1] === x[1])))); // the same sale told twice
        };

    // Why an owner should look at a company today, the strongest reason first. Empty when nothing calls for it. Visitors without an account get what the list shows them anyway
    const needs = (c, member) => {
        if (c.mg) return member && days(c.mg[0], MADE) <= 90 ? [`Finished a merger on ${when(c.mg[0])}`] : [];
        const sale = c.sd.find((x) => x[4] && !x[9] && days(x[0], MADE) <= FRESH),
            plan = c.sl.find((x) => x[1][0] !== "8" && x[4] !== 1 && days(x[0], MADE) <= FRESH),
            kind = sale && ({ notes: "notes that can turn into shares", preferred: "preferred stock" }[sale[8]] || "shares"),
            large = !plan && c.os > 0.5 * c.v && c.pl && days(c.pl, MADE) <= 120 ? c.pl : "",
            joined = (c.sp || []).find((x) => x[1] < 1 && days(x[0], MADE) <= FRESH),
            doubt = c.db && !c.old,
            rose = c.pb != null && c.l > LV(c.pb);
        if (!c.l && !(sale?.[4] > 0.05 * c.v) && !rose && !doubt) return []; // large companies file such plans as a habit
        const a = [
            member && sale && `Sold ${kind} for ${usd(sale[4])} on ${when(sale[0])}`,
            c.m == null || (c.pr > 0 && !c.l) ? "" : open(c) ? "Its reported cash alone would be gone by now, and what it has left isn't known" : c.m < 6 ? `Cash for ${c.m < 0.95 ? "less than a month" : `about ${mon(c.m)} months`}` : "",
            member && !sale && plan && `Filed on ${when(plan[0])} to sell ${plan[2] ? `up to ${usd(plan[2])}` : "new shares"}`,
            member && large && `Can sell up to ${usd(c.os)} of new shares, ${sig((c.os / c.v) * 100, 2)}% of its market value`,
            member && joined && `Merged ${sig(1 / joined[1])} shares into 1 on ${when(joined[0])}`,
            rose && `Risk up from ${LEVELS[LV(c.pb)]} to ${LEVELS[c.l]} in three months`,
        ].filter(Boolean);
        return [...a, doubt && "Its own report doubts that it can go on", member && c.dl && "It filed a notice about its place on the stock exchange in the last year"].filter(Boolean);
    };
    // what the tool gets of each company once these are worked out, so that it needs none of the rules above
    C.forEach((c) => Object.assign(c, { moved: !!moved(c), stale: stale(c), open: open(c), says: says(c), why: whyd(c), reason: reason(c), filed: filed(c) }));

    const CHOICES = {
        ind: ["!Medicines", ...INDS],
        cash: ["3", "6", "12", "24", "x", "99", "g"],
        plan: ["30", "90", "365", "o", "0"],
        val: ["a", "b", "c", "d", "e", "f"],
        more: ["up", "down", "priv", "big", "grew", "rev", "deal", "sold", "doubt", "room"],
    };
    const few = (x, n) => (x == null ? x : Number(x.toPrecision(n))),
        nearly = (p) => (p == null ? p : p < 0.01 ? 0.005 : Math.round(p * 100) / 100); // as exact as it is shown
    /** A company in the list: for everybody what stands there, and for members what the wide table shows too. */
    const light = (c, member) => {
        const one = { t: c.t, n: c.n, i: c.i, l: c.l, p: nearly(c.p), pr0: nearly(c.pr0), moved: c.moved, v: few(c.v, 3), m: c.m == null ? null : Math.round(c.m * 10) / 10, open: c.open, stale: c.stale, dp: c.dp, why: c.why, reason: c.reason, mg: c.mg ? 1 : null, si: c.si.length ? [[c.si[0][0]]] : [], sl: c.sl.length ? [[c.sl[0][0]]] : [] };
        if (c.m > 0 && c.m < 0.95) one.m = 0.5;
        if (c.says >= 6 && c.m < 6 && /20\d\d/.test(c.la[0])) Object.assign(one, { says: c.says, la: [c.la[0].match(/20\d\d/)[0]] });
        return member ? Object.assign(one, { cik: c.cik, p: c.p, pr0: c.pr0, u: c.u, k: c.k, g: c.g, g2: c.g2, ra: c.ra, rx: c.rx, rq: c.rq, fs: c.fs, at: c.at && [c.at[0]], end: c.end, fv: c.fv, pl: c.pl, pv: c.pv, ad: c.ad, filed: c.filed.map((x) => [x[0]]) }) : one;
    };
    const tidy = (asked) => ({ g: /^[0-3]{1,4}$/.test(asked.g ?? "") ? asked.g : null, // one level, or several as "32"
        auto: !!asked.auto, mine: !!asked.mine, s: Object.hasOwn(KEY, asked.s) ? asked.s : "v", d: asked.d === 1 ? 1 : -1, ...Object.fromEntries(["ind", "cash", "plan", "val", "more", "m0", "m1", "v0", "v1", "q"].map((k) => [k, String(asked[k] ?? "").slice(0, 400)])) });
    const tickers = (a, most) => (Array.isArray(a) ? a : []).slice(0, most).filter((t) => typeof t === "string" && Object.hasOwn(by, t));

    return {
        has: (t) => Object.hasOwn(by, t),
        about: () => ({ of: C.length, newest: NEWEST, inds: INDS, first: (C.find((c) => c.l === 3) || C[0]).t }),
        /** For Overview, the same for everybody: how many companies each level has with its largest ones, the largest of the highest level, and the largest sales of the last two weeks. */
        overview: () => {
            const zones = [0, 1, 2, 3].map((l) => C.filter((c) => c.l === l).sort((x, y) => (y.v || 0) - (x.v || 0))), told = new Set();
            const sold = ledger().filter((x) => SOLD.includes(x.k) && !x.odd && x.m && x.part && days(x.d, MADE) <= JUST).sort((x, y) => y.m - x.m).filter((x) => !told.has(x.c.t) && told.add(x.c.t)).slice(0, 4);
            return { zones: zones.map((all) => ({ n: all.length, top: all.slice(0, 3).map((c) => c.t) })), top: zones[3].slice(0, 6).sort((x, y) => y.p - x.p).map((c) => light(c, false)), sold: sold.map((x) => ({ t: x.c.t, n: x.c.n, d: x.d, m: few(x.m, 3), part: few(x.part, 3) })) };
        },
        /** The companies of a list, by ticker. */
        known: (a, member) => tickers(a, 500).map((t) => Object.assign(light(by[t], member), { needs: needs(by[t], member).slice(0, 3) })),
        /** One page of the list, and how many companies each choice of a filter would leave. */
        list(asked, member, from, most) {
            S = tidy(asked);
            mine = tickers(asked.list, 500);
            const a = rows(), all = many(), counts = {};
            const out = { from, total: a.length, rows: a.slice(from, Math.min(from + PAGE, most)).map((c) => light(c, member)), here: a.some((c) => c.t === asked.t), some: all || a.length <= 100 ? a.slice(0, 500).map((c) => c.t) : null, many: !!all };
            if (from) return out;
            for (const [k, values] of Object.entries(CHOICES)) {
                const n = left(k);
                counts[k] = [n.any, Object.fromEntries(values.map((v) => [v, n.with(v)]))];
                n.done();
            }
            counts.g = [0, 1, 2, 3].map((g) => C.filter((c) => (fits(c) && c.l === g) || (S.g != null && !S.q && !S.mine && fits(c, g))).length);
            return { ...out, counts };
        },
        /** One company with all its figures. */
        one: (t) => ({ ...by[t], better: rank.filter((x) => x < by[t].p).length, alike: similar(by[t]).map((c) => light(c, true)) }),
        /** Which companies fit each saved search. */
        searches: (a) => (Array.isArray(a) ? a : []).slice(0, 6).map((f) => {
            S = tidy({ ...f, q: "", mine: false });
            return C.filter((c) => fits(c)).map((c) => c.t);
        }),
        /** One page of the sales and plans, and what they add up to. */
        offerings(asked, n) {
            OFF = { ...Object.fromEntries(["kind", "ind", "span", "size", "lvl", "q"].map((k) => [k, String(asked[k] ?? "").slice(0, 100)])), mine: !!asked.mine, warr: !!asked.warr };
            mine = tickers(asked.list, 500);
            const KEYS = { d: (x) => x.d, n: (x) => x.c.n, k: (x) => SORTS[x.k], st: (x) => x.st, m: (x) => x.m, lf: (x) => x.left, sh: (x) => x.sh, pr: (x) => x.pr, pt: (x) => x.part, w: (x) => x.w?.[0], si: (x) => x.since, r: (x) => x.c.p, f: (x) => x.d };
            const a = found(), sold = a.filter((x) => !x.plan && !x.odd && x.m), key = Object.hasOwn(KEYS, asked.s) ? KEYS[asked.s] : KEYS.d;
            a.sort((x, y) => {
                const p = key(x), q = key(y);
                return p == null ? (q == null ? 0 : 1) : q == null ? -1 : (p < q ? -1 : p > q ? 1 : x.d < y.d ? 1 : -1) * (asked.up ? 1 : -1);
            });
            const months = [];
            for (let i = 11; i >= 0; i--) {
                const day = new Date(Date.UTC(+MADE.slice(0, 4), +MADE.slice(5, 7) - 1 - i, 15)).toISOString().slice(0, 7);
                months.push([day, sold.filter((x) => x.d.startsWith(day)).reduce((s, x) => s + x.m, 0)]);
            }
            const choices = {
                kind: [["", "sold", "open", "gone", ...Object.keys(SORTS)], (x, v) => !v || (v === "sold" ? SOLD.includes(x.k) : v === "open" ? x.plan && !x.off && !x.again : v === "gone" ? x.off : x.k === v)],
                ind: [["", "!Medicines", ...INDS], (x, v) => !v || inIndustry(x.c, v)],
                span: [["30", "90", "180", "365"], (x, v) => days(x.d, MADE) <= +v],
                size: [["", "10000000", "50000000", "100000000", "500000000"], (x, v) => (x.m || 0) >= +v],
                lvl: [["", "3", "2", "1", "0"], (x, v) => v === "" || x.c.l === +v],
            }, counts = {};
            for (const [k, [values, test]] of Object.entries(choices)) {
                const rest = found(k);
                counts[k] = Object.fromEntries(values.map((v) => [v, rest.filter((x) => test(x, v)).length]));
            }
            return { total: a.length, rows: a.slice(0, n).map((x) => ({ ...x, c: undefined, t: x.c.t })), companies: [...new Set(a.slice(0, n).map((x) => x.c))].map((c) => light(c, true)),
                sums: { sold: sold.length, money: sold.reduce((s, x) => s + x.m, 0), companies: new Set(a.map((x) => x.c.t)).size, warr: sold.filter((x) => x.w).length, months }, counts };
        },
    };
}
