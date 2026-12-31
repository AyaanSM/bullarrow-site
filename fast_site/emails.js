// The offer to get an email when one's own stocks have news: below the lists on Watchlist and Portfolio, and on the Account page.
// alerts.js says whether this browser gets to see it, and keeps what is chosen.

const root = window.offherdSite.root, at = `${root}/account/emails`;
const STYLE = `.emails {box-sizing: border-box; width: 100%; background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 14px; padding: 1.1rem 1.2rem 1.2rem; margin: 1rem 0; font-size: var(--text); line-height: 1.45; color: var(--c-ink); scroll-margin-top: 5rem;}
.emails h2 {font-size: var(--block-title); font-weight: 600; line-height: 1.3; margin: 0 0 .3rem; padding: 0;} .emails p {margin: 0; max-width: 46em;} .emails .small {color: var(--c-muted); font-size: var(--small); margin-top: .7rem;}
.emails .main {display: block; box-sizing: border-box; width: 100%; max-width: 22rem; min-height: 48px; margin-top: .9rem; padding: .7rem 1rem; border: 0; border-radius: 10px; background: var(--c-accent); color: #fff; font: inherit; font-weight: 500; text-align: center; text-decoration: none; cursor: pointer;}
.emails label {display: grid; grid-template-columns: 22px 1fr; gap: .1rem .7rem; padding: .75rem 0; border-top: 1px solid var(--c-line); cursor: pointer;} .emails label:first-of-type {margin-top: .9rem;}
.emails input {width: 20px; height: 20px; margin: .1rem 0 0; accent-color: var(--c-accent);} .emails label small {grid-column: 2; color: var(--c-muted); font-size: var(--small);}
.emails .links {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 1.5rem; border-top: 1px solid var(--c-line); padding-top: .3rem;}
.emails .links > * {min-height: 44px; display: flex; align-items: center; padding: 0; border: 0; background: none; color: var(--c-ink); font: inherit; font-weight: 500; text-decoration: underline; text-underline-offset: .2em; cursor: pointer;} .emails [disabled] {opacity: .6;}`;
const KINDS = [["all", "Warnings, mergers and results", "About 3 emails a month for 10 stocks"], ["warnings", "Only warnings and mergers", "A few emails a year for 10 stocks"]];
const SENT = { sent: "Sent. It has the past ten days of your stocks.", example: "Sent. Your stocks had no news in the past ten days, so it is an example." };

const make = (name, about = {}, ...inside) => { const one = Object.assign(document.createElement(name), about); one.append(...inside); return one; };

async function ask(body) {
    const answer = await fetch(at, body && { method: "POST", body: JSON.stringify(body) }).catch(() => null);
    return answer?.ok ? answer.json() : null;
}

// The page is drawn again and again (put() in page.js), which takes the box off. It always goes back in front of the page's last lines
function keepIn(page, box) {
    const place = () => {
        if (box.isConnected) return;
        page.querySelectorAll("#emails").forEach((copy) => copy.remove()); // from a page that was kept as text
        let end = page.querySelector(".st-key-footer");
        while (end && end.parentElement !== page) end = end.parentElement;
        page.insertBefore(box, end);
    };
    new MutationObserver(place).observe(page, { childList: true });
    place();
}

/** Shows the offer at the end of a page, or after one of its parts, if this visitor may have emails. */
export async function offer(page, after = null) {
    const first = await ask();
    if (!first?.open) return;
    const box = make("section", { className: "emails", id: "emails" }), words = make("p", { className: "small", role: "status" });
    let now = first;
    const send = async (body) => {
        box.querySelectorAll("button, input").forEach((one) => { one.disabled = true; });
        const found = await ask(body);
        if (found && !found.said) now = found;
        draw(!found ? "That didn't work. Check your connection and try again." : found.said ? SENT[found.said] ?? `It wasn't sent: ${found.said}` : "");
    };
    const press = (text, body, className = "") => make("button", { type: "button", className, textContent: text, onclick: () => send(body) });
    function draw(said = "") {
        const example = make("a", { href: `${root}/emails/example`, target: "_blank", textContent: "See an Example" });
        words.textContent = said;
        if (!now.on) {
            box.replaceChildren(
                make("h2", {}, "Get an Email When Your Stocks Have News"),
                make("p", {}, "One email before the market opens, only after a company you follow gave a warning, reported results or filed plans for a merger."),
                now.signedIn ? press("Turn On Emails", { kind: "all" }, "main") : make("a", { className: "main", href: `${root}/account`, textContent: "Sign In to Turn On Emails" }),
                make("p", { className: "small" }, "Nothing on quiet days. You can stop at any time. ", example), words);
        } else {
            const to = make("p", {}, now.waiting ? "We wrote to " : "They go to ", make("b", {}, now.email), now.waiting ? ". Press the button in that email to start." : ".");
            box.replaceChildren(
                make("h2", {}, now.waiting ? "One More Step" : "Emails Are On"), to,
                ...KINDS.map(([kind, name, often]) => make("label", {}, make("input", { type: "radio", name: "emails", checked: now.kind === kind, onchange: () => send({ kind }) }), make("span", {}, name), make("small", {}, often))),
                make("div", { className: "links" }, example, ...(now.owner && !now.waiting ? [press("Send Me One Now", { now: true })] : []), press("Stop Emails", { off: true })), words);
        }
        words.hidden = !said;
    }
    draw();
    document.head.append(make("style", { textContent: STYLE }));
    if (after) after.after(box); else keepIn(page, box);
    if (location.hash === "#emails") box.scrollIntoView();
}
