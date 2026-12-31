// What Company Watch knows about companies, in words, and its email. company_watch.js answers the page, and alerts_store.js sends the email.
//
// build_company_watch.py makes the file every trading evening. It is in the private storage and never among the site's files, as a list
// that names companies beside how many like them went bankrupt isn't public.

import { escaped, FROM, SITE } from "./alerts_mail.js";

const FILE = "records/company-watch/companies.json.gz", FRESH = 5 * 60_000; // ms that a copy of it is used
export const ROLES = { customer: "Customer", supplier: "Supplier", other: "Other" };
export const LEVELS = { broke: "Bankrupt", serious: "Serious", look: "Worth a Look", nothing: "No Warnings", unknown: "Not Checked" };
const GRAVE = ["broke", "serious"];

// short: in the list. said: the first sentence about it. like: "after ...", beside how many of 100 went bankrupt. ask: a question for the business
export const KINDS = {
    bankrupt: { short: "Reported a bankruptcy", said: "It reported a bankruptcy.", ask: "Which court has the case, and by what day do claims have to be there?" },
    debt: { short: "Debt trouble", said: "It missed a payment, or something else happened that lets lenders ask for their money early.", like: "a missed payment or broken loan terms", ask: "Did its lenders agree to wait, and until when?" },
    listing_price: { short: "May lose its stock listing", said: "Its stock exchange says that its share price, market value or equity is too low.", like: "a notice that it is too small for its exchange", ask: "What is its plan to meet the exchange’s rules, and by when?" },
    listing_late: { short: "Exchange warns: late report", said: "Its stock exchange says that a report is missing or late.", like: "an exchange’s notice about a late report", ask: "When will the missing report come, and why is it late?" },
    late: { short: "A report is late", said: "It told the SEC that a report won’t be ready on time.", like: "saying that a report is late", ask: "When will the missing report come, and why is it late?" },
    accounts: { short: "Past figures were wrong", said: "It says that figures it published before are wrong.", like: "saying that past figures are wrong", ask: "Which figures were wrong, and do they change how we saw this company?" },
    auditor_left: { short: "Its auditor left", said: "Its auditor resigned or won’t continue.", like: "an auditor that left", ask: "Why did the auditor leave, and who checks the accounts now?" },
    writedown: { short: "Cut the value of its assets", said: "It says that something it owns is worth much less than its accounts showed.", like: "a write-down", ask: "What lost its value, and is it the part we deal with?" },
    layoffs: { short: "Closing part of its business", said: "It decided to close, leave or shrink a part of its business, at a large cost.", like: "large costs to close or cut something", ask: "Does this touch the part of the company we deal with?" },
    cash: { short: "Its business lost cash", said: "Its business lost cash in its last fiscal year.", like: "that lost cash, or reported late or wrong", ask: "How long does its money last, and who would lend it more?" },
    auditor_changed: { short: "Replaced its auditor", said: "It chose another firm to check its accounts." },
};
export const ASK = { customer: "Check what it owes you, and think about asking for payment up front.", supplier: "Look for a second supplier before you need one.", other: "Think through what you would do if it stopped." };

let kept = null;

/** The newest file: {made, through, rates, before, companies}, or null if there is none. */
export async function known(env) {
    if (!env.BACKUPS) return null;
    if (kept && Date.now() - kept.at < FRESH) return kept.data;
    const file = await env.BACKUPS.get(FILE);
    if (!file) return null;
    if (kept?.etag !== file.etag) kept = { etag: file.etag, data: await new Response(file.body.pipeThrough(new DecompressionStream("gzip"))).json() };
    else await file.body.cancel();
    kept.at = Date.now();
    return kept.data;
}

/** {t, as, on} with what is known about the company. It can have left the market since it was put on the list. */
export const about = (data, one) => ({ ...one, ...(Object.hasOwn(data.companies, one.t) ? data.companies[one.t] : { n: one.t, l: "unknown", gone: true }) });

/** The notices of a company that count today, the newest of each kind, the one after which most companies went bankrupt first. */
export function counting(data, company) {
    const weight = ([, kind]) => (kind === "bankrupt" ? 1000 : data.rates[kind]?.[0] ?? 0);
    const kinds = new Set(), newest = ([, kind, , counts]) => counts && kind !== "auditor_changed" && !kinds.has(kind) && kinds.add(kind); // the list has the newest first
    return (company.e ?? []).filter(newest).sort((one, other) => weight(other) - weight(one));
}

const saidOf = (kind, words) => (kind === "debt" ? debtSaid(words)[0] : KINDS[kind].said);
const idOf = (ticker, [filed, kind]) => `${ticker}|${kind}|${filed}`;

/** The first sentence about a debt notice, more exact where the company's own words are clear, and whether it missed a payment: [said, missed]. */
export function debtSaid(words) {
    if (/(?:did not|elected not to|failed to) (?:make|pay|redeem|repay)/i.test(words ?? "")) return ["It didn’t make a payment that was due.", true];
    return [KINDS.debt.said, false];
}
/** The serious notices about the companies of a list: [{id, company, notice}]. */
export function grave(data, list) {
    return list.map((one) => about(data, one)).filter((company) => GRAVE.includes(company.l)).flatMap((company) => counting(data, company).filter(([, kind]) => !["layoffs", "writedown"].includes(kind)).map((notice) => ({ id: idOf(company.t, notice), company, notice })));
}

// ---------------------------------------------------------------- the email

const INK = "#111111", MUTED = "#555555", LINE = "#dedede", RED = "#cf2b2b"; // look.py
const dayOf = (day) => (day ? new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }) : "In the past few months");
const NOTHING_CERTAIN = "What happened to other companies doesn’t tell what this one will do. It is not a credit rating and not advice.";

/** {from, subject, text, html} about some of the notices that grave() gave. many is how long the list is, and note a line above everything. */
export function mailAbout(data, found, many, note = "") {
    const page = `${SITE}/company-watch`, names = [...new Set(found.map(({ company }) => company.n))], others = many - names.length;
    const subject = `${names[0]}: ${KINDS[found[0].notice[1]].short.toLowerCase().replace(": ", " of a ")}${names.length === 1 ? "" : names.length === 2 ? `, and a warning from ${names[1]}` : `, and warnings from ${names.length - 1} more`}`;
    const rate = (kind) => (KINDS[kind].like && data.rates[kind] ? `${Math.round(data.rates[kind][0])} of 100 companies went bankrupt within two years after ${KINDS[kind].like}. Without a warning it was about ${Math.max(Math.round(data.rates.none[0]), 1)} of 100.` : "");
    const rest = others > 0 ? `Nothing new at your other ${others === 1 ? "company" : `${others} companies`}.` : "";
    const link = (to, text, style) => `<a href="${escaped(to)}" style="${style}">${escaped(text)}</a>`;
    const block = ({ company, notice: [filed, kind, url, , words] }) => `<div style="border-top:1px solid ${LINE};padding:16px 0">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin:0 0 12px"><tr><td width="50"><img src="${SITE}/logos/${encodeURIComponent(company.t)}.webp" width="40" height="40" alt="" style="display:block;border-radius:8px"></td><td><b style="font-weight:600;font-size:17px">${escaped(company.n)}</b><br><span style="color:${MUTED};font-size:14px">${company.as === "other" ? "On your list" : `Your ${company.as}`}</span></td><td align="right"><span style="background:${RED};color:#ffffff;border-radius:6px;padding:3px 10px;font-weight:600;font-size:14px;white-space:nowrap">${LEVELS[company.l]}</span></td></tr></table>
<p style="margin:0 0 12px"><b style="font-weight:600">${escaped(saidOf(kind, words))}</b> ${escaped(dayOf(filed))}.</p>
${words ? `<p style="margin:0 0 12px">In its own words: “${escaped(words)}”</p>` : ""}${rate(kind) ? `<p style="margin:0 0 12px">${escaped(rate(kind))}</p>` : ""}${url ? link(url, "Read the Filing", `color:${INK};text-decoration:underline`) : ""}</div>`;
    const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>${escaped(subject)}</title></head>
<body style="margin:0;background:#ffffff"><div style="max-width:560px;margin:0 auto;padding:20px 18px 26px;font:16px/1.5 Inter,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:${INK}">
<img src="${SITE}/mail-logo.png" height="20" alt="BullArrow" style="display:block;height:20px;width:auto;margin:0 0 20px">
${note ? `<p style="margin:0 0 16px;padding:10px 14px;border-radius:10px;background:#f2f2f2">${escaped(note)}</p>` : ""}
<h1 style="font-size:22px;line-height:1.25;margin:0 0 16px;font-weight:600">${names.length === 1 ? "A Company on Your List Gave a Serious Warning" : `${names.length} Companies on Your List Gave a Serious Warning`}</h1>
${found.map(block).join("\n")}
<a href="${page}" style="display:block;text-align:center;background:${INK};color:#ffffff;font-weight:600;text-decoration:none;border-radius:10px;padding:13px;margin:4px 0 20px">Open Company Watch</a>
<div style="color:${MUTED};font-size:13px;border-top:1px solid ${LINE};padding-top:14px"><p style="margin:0 0 8px">${rest ? `${rest} ` : ""}${NOTHING_CERTAIN}</p><p style="margin:0">From filings with the SEC. ${link(`${page}#emails`, "Turn Off These Emails", `color:${MUTED}`)}</p></div>
</div></body></html>`;
    const text = [
        ...(note ? [note, ""] : []),
        ...found.flatMap(({ company, notice: [filed, kind, url, , words] }) => [`${company.n} (${LEVELS[company.l]})`, `${saidOf(kind, words)} ${dayOf(filed)}.`, ...(words ? [`In its own words: "${words}"`] : []), ...(rate(kind) ? [rate(kind)] : []), ...(url ? [url] : []), ""]),
        `Open Company Watch: ${page}`, "", `${rest ? `${rest} ` : ""}${NOTHING_CERTAIN}`, `Turn off these emails: ${page}#emails`,
    ].join("\n");
    return { from: FROM, subject, text, html };
}
