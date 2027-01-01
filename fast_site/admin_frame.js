// Puts a page for admins inside the site's own frame, so that it has the same bar, menu, look button and foot as every other page.
//
// Such a page is one text with a style, a <main> and a script (odds_page.js, check_up_page.js, fund_report_page.js). build.py makes admin/frame.html with
// a mark where the page goes. The page's rules only count inside #admin-page, so neither side changes how the other looks.

const MARK = "<!--admin-page-->", OWN = "#admin-page";

function one(selector) { // one selector of the page, as it is written inside the frame
    const said = selector.trim(), look = said.match(/^:root(\[[^\]]+\])/);
    if (look) return `:root${look[1]} ${OWN}${said.slice(look[0].length)}`;
    return /^(:root|html|body|main)(?![\w-])/.test(said) ? said.replace(/^(:root|html|body|main)/, OWN) : `${OWN} ${said}`;
}

const apart = (selectors) => { // at commas, but not at those inside :is(...)
    const out = [""];
    let deep = 0;
    for (const letter of selectors) {
        deep += letter === "(" ? 1 : letter === ")" ? -1 : 0;
        if (letter === "," && !deep) out.push(""); else out[out.length - 1] += letter;
    }
    return out;
};

/** A page's rules, each for what is inside #admin-page alone. */
export function inside(css) {
    let out = "", at = 0;
    while (at < css.length) {
        const open = css.indexOf("{", at);
        if (open < 0) break;
        let end = open + 1;
        for (let deep = 1; deep && end < css.length; end += 1) deep += css[end] === "{" ? 1 : css[end] === "}" ? -1 : 0;
        const head = css.slice(at, open).trim(), body = css.slice(open + 1, end - 1);
        out += /^@(media|supports)/.test(head) ? `${head}{${inside(body)}}` : head.startsWith("@") ? `${head}{${body}}` : `${apart(head).map(one).join(",")}{${body}}`;
        at = end;
    }
    return out;
}

/** What the page says for a screen of its own, said for the frame: it has the width and the margins, and its bars cover the top and, on phones, the foot. */
const fitted = (css) => `${inside(css).replace(/position:sticky;top:0(?=[;}])/g, "position:sticky;top:var(--bar, 0px)").replace(/position:sticky;bottom:12px/g, "position:sticky;bottom:calc(var(--bottom-bar, 0px) + 12px)")}#admin-page#admin-page{max-width:none;margin:0;padding:0}`;

const between = (text, start, end) => { const from = text.indexOf(start), begin = text.indexOf(">", from) + 1; return text.slice(begin, text.indexOf(end, begin)); };
const kept = new Map(); // the frame changes only with the whole site, and so does this code

/** The whole file: the page in the frame, or null if one of them isn't as expected. named: with the page's own title instead of the frame's. Both still have ONCE and FONT to be filled in. */
export function framed(page, frame, named = true) {
    if (kept.has(page)) return kept.get(page);
    if (!frame?.includes(MARK) || !page.includes("<main>")) return null;
    const title = between(page, "<title", "</title>"), script = page.slice(page.lastIndexOf("<script"), page.lastIndexOf("</script>") + 9);
    const own = `<style>${fitted(between(page, "<style", "</style>"))}</style><div id="admin-page">${between(page, "<main", "</main>").replace(/<a href="\/"[^>]*>[\s\S]*?<\/a>/, "")}</div>`; // without its own logo
    const whole = (named ? frame.replace(/<title>[^<]*<\/title>/, () => `<title>${title}</title>`) : frame).replace(MARK, () => own).replace(/<(script|style)\b/g, '<$1 nonce="ONCE"').replace("</body>", () => `${script}</body>`);
    kept.set(page, whole);
    return whole;
}
