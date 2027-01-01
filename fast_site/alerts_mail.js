// The email about a member's own stocks, as text and as a web page, and the small pages that its links open. alerts_store.js sends it.
//
// It names companies, never how many shares somebody has. Nothing in it tells us whether it was opened or a link was pressed.

export const SITE = "https://bullarrow.com";
export const FROM = { email: "news@bullarrow.com", name: "BullArrow" };
export const WARNINGS = ["warning", "flag", "merger"]; // what "Only warnings and mergers" has. alert_news.py names the kinds
const MOST = 12; // companies in one email. The others are on the page it leads to

const INK = "#111111", MUTED = "#555555", LINE = "#dedede", BLACK = "#111111", AMBER = "#ffe9ae"; // look.py
export const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
const page = (ticker) => `${SITE}/stock/${encodeURIComponent(ticker)}`;
const upper = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const LABELS = { flag: "New warning sign", merger: "Merger", results: "Results" };

/** One line of a company in words: [what kind, the rest]. A line is [id, kind, when, title, more, url]. */
function words([, kind, , title]) {
    if (kind === "warning") return ["Told the SEC", title];
    if (kind === "results" && !title) return ["Results are out", ""];
    return [LABELS[kind], title];
}

/** What the subject says about the first company. */
function first(name, [, kind, , title]) {
    if (kind === "warning") return `${name} told the SEC: ${title}`;
    if (kind === "flag") return `${name} has a new warning sign`;
    return kind === "merger" ? `${name}: merger papers filed` : `${name} reported results`;
}

/** The companies with the most important news first. found is [[ticker, name, lines]]. */
const ORDER = ["warning", "flag", "merger", "results"];
export const sorted = (found) => [...found].sort((one, other) => ORDER.indexOf(one[2][0][1]) - ORDER.indexOf(other[2][0][1]) || one[1].localeCompare(other[1]));

export function subjectOf(found) {
    const [[, name, lines], ...others] = found;
    return first(name, lines[0]) + (others.length === 0 ? "" : others.length === 1 ? `, and news from ${others[0][1]}` : `, and news from ${others.length} more`);
}

/** {subject, text, html}. stop is the address that ends the emails, and note a line above everything, such as why it came. example says that these aren't the reader's own stocks. */
export function mailOf(all, { stop, postal = "", note = "", example = false }) {
    const found = sorted(all), shown = found.slice(0, MOST), left = found.length - shown.length;
    const title = example ? `Example: News From ${found.length === 1 ? "One Company" : `${found.length} Companies`}` : `${found.length} of Your Stocks Had News`.replace(/^1 of Your Stocks/, "One of Your Stocks");
    const since = note ? "Times are Eastern." : "Since your last email. Times are Eastern.";
    const change = `${SITE}/account#emails`, small = "What happened to other companies doesn't tell what these will do. For information only, not investment advice.";
    const link = (to, text, style = `color:${INK};text-decoration:underline`) => `<a href="${escaped(to)}" style="${style}">${escaped(text)}</a>`;
    const item = (line) => {
        const [, kind, when, , more, url] = line, [label, rest] = words(line);
        const mark = kind === "warning" ? `<span style="background:${AMBER};border-radius:6px;padding:1px 8px;font-weight:600">${label}</span> ${escaped(rest)}` : `<b style="font-weight:600">${label}${rest ? ":" : ""}</b> ${escaped(rest)}`;
        return `<p style="margin:0 0 12px">${mark}<br><span style="color:${MUTED};font-size:13px">${escaped(when)}${url ? `. ${link(url, kind === "results" ? "Read the Report" : "Read the Filing", `color:${MUTED};text-decoration:underline`)}` : ""}</span></p>${more ? `<p style="margin:0 0 12px">${escaped(more)}</p>` : ""}`;
    };
    const company = ([ticker, name, lines]) => `<div style="border-top:1px solid ${LINE};padding:16px 0">
<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 10px"><tr><td style="padding-right:10px"><img src="${SITE}/logos/${encodeURIComponent(ticker)}.webp" width="34" height="34" alt="" style="display:block;border-radius:8px"></td><td style="font-size:17px;color:${INK}"><b style="font-weight:600">${escaped(name)}</b> <span style="color:${MUTED};font-size:14px">${escaped(ticker)}</span></td></tr></table>
${lines.map(item).join("\n")}
${link(page(ticker), `See ${name}`, `color:${BLACK};text-decoration:none;font-weight:600`)}</div>`;
    const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>${escaped(title)}</title></head>
<body style="margin:0;background:#ffffff"><div style="max-width:560px;margin:0 auto;padding:20px 18px 26px;font:16px/1.45 Inter,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:${INK}">
<img src="${SITE}/mail-logo.png" height="20" alt="BullArrow" style="display:block;height:20px;width:auto;margin:0 0 20px">
${note ? `<p style="margin:0 0 16px;padding:10px 14px;border-radius:10px;background:#eef3f0">${escaped(note)}</p>` : ""}
<h1 style="font-size:22px;line-height:1.25;margin:0 0 4px;font-weight:600">${title}</h1><p style="color:${MUTED};margin:0 0 18px;font-size:14px">${since}</p>
${shown.map(company).join("\n")}
${left ? `<p style="border-top:1px solid ${LINE};margin:0;padding:16px 0">${left} more of your stocks had news. You find it on your Watchlist and Portfolio.</p>` : ""}
<a href="${SITE}/watchlist" style="display:block;text-align:center;background:${BLACK};color:#ffffff;font-weight:600;text-decoration:none;border-radius:10px;padding:13px;margin:4px 0 20px">Open My Stocks</a>
<div style="color:${MUTED};font-size:13px;border-top:1px solid ${LINE};padding-top:14px"><p style="margin:0 0 8px">You turned on these emails at bullarrow.com. ${link(stop, "Stop Emails", `color:${MUTED}`)} or ${link(change, "Change What You Get", `color:${MUTED}`)}</p>
<p style="margin:0 0 8px">${small}</p><p style="margin:0">BullArrow${postal ? `, ${escaped(postal)}` : ""}</p></div>
</div></body></html>`;
    const text = [
        ...(note ? [note, ""] : []), title, since, "",
        ...shown.flatMap(([ticker, name, lines]) => [
            `${name} (${ticker})`,
            ...lines.flatMap((line) => { const [label, rest] = words(line); return [`- ${label}${rest ? `: ${upper(rest)}` : ""} (${line[2]})`, ...(line[4] ? [`  ${line[4]}`] : []), ...(line[5] ? [`  ${line[5]}`] : [])]; }),
            `  ${page(ticker)}`, "",
        ]),
        ...(left ? [`${left} more of your stocks had news.`, ""] : []),
        `Open My Stocks: ${SITE}/watchlist`, "", "You turned on these emails at bullarrow.com.", `Stop Emails: ${stop}`, `Change What You Get: ${change}`, "", small, `BullArrow${postal ? `, ${postal}` : ""}`,
    ].join("\n");
    return { subject: `${example ? "Example: " : ""}${subjectOf(found)}`, text, html };
}

/** The email that asks somebody with a password whether the address is theirs. */
export function askOf(address, postal = "") {
    const said = "Somebody asked BullArrow to write to this address when their stocks have news. If it was you, press the button. If not, do nothing, and you won't hear from us again.";
    return {
        subject: "Is this your email address?",
        text: `${said}\n\nYes, Turn On Emails: ${address}\n\nBullArrow${postal ? `, ${postal}` : ""}`,
        html: `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>BullArrow</title></head><body style="margin:0"><div style="max-width:560px;margin:0 auto;padding:20px 18px;font:16px/1.45 Arial,sans-serif;color:${INK}"><img src="${SITE}/mail-logo.png" height="20" alt="BullArrow" style="display:block;margin:0 0 20px"><p>${said}</p><a href="${escaped(address)}" style="display:block;text-align:center;background:${BLACK};color:#ffffff;font-weight:600;text-decoration:none;border-radius:10px;padding:13px">Yes, Turn On Emails</a><p style="color:${MUTED};font-size:13px">BullArrow${postal ? `, ${escaped(postal)}` : ""}</p></div></body></html>`,
    };
}

/** A small page with one sentence, and a button that sends the form. Programs that check emails open links, so opening one changes nothing. */
export const pageWith = (title, said, button = "") => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>${escaped(title)}: BullArrow</title>
<style>body{margin:0;padding:0 16px;background:#ffffff;font:16px/1.5 system-ui,Arial,sans-serif;color:${INK}}main{max-width:26rem;margin:12vh auto;padding:1.4rem;background:#fff;border:1px solid ${LINE};border-radius:16px}img,h1,p,form{margin:0 0 1rem}h1{font-size:1.4rem;line-height:1.25}button{width:100%;min-height:48px;border:0;border-radius:10px;background:${BLACK};color:#fff;font:inherit;font-weight:600;cursor:pointer}a{color:${INK};display:inline-block}</style></head>
<body><main><img src="/mail-logo.png" height="20" alt="BullArrow"><h1>${escaped(title)}</h1><p>${escaped(said)}</p>${button ? `<form method="post"><button>${escaped(button)}</button></form>` : ""}<a href="/watchlist">Open My Watchlist</a></main></body></html>`;
