// Emails about a member's own stocks: one before the market opens, on days when one of them gave a warning, reported results or filed
// papers for a merger. Nobody gets any without having turned them on.
//
//   /account/emails                  whether they are on, and turning them on or off (sign_in.js has checked who asks)
//   /emails/stop?key=                the link in every email. Email programs with an Unsubscribe button of their own use it too
//   /emails/confirm?key=             the link that shows that an address belongs to whoever chose a password
//   /emails/example                  what such an email looks like
//
// OPEN_TO says who can have them. "owner" is for trying them: only a browser with the owner's cookie (visitors.js) sees the offer, and only
// who turned them on there gets any. "members" is everybody, and also needs POSTAL_ADDRESS, as the law asks for one in each email, and the
// day in EMAILS_SINCE in privacy_view.py. Without the binding EMAIL (cloudflare.yml adds it) nothing is offered or sent.

import { mailOf, pageWith, SITE } from "./alerts_mail.js";
import { isOwner } from "./visitors.js";

export const OPEN_TO = "owner";
export const openTo = (env) => env.EMAILS_OPEN_TO ?? OPEN_TO; // a test's own choice
const KINDS = ["all", "warnings"];
const storeOf = (env) => env.ALERTS.get(env.ALERTS.idFromName("all"));
const isReady = (env) => Boolean(env.EMAIL && env.ALERTS && (openTo(env) === "owner" || env.POSTAL_ADDRESS));
const isOpen = async (request, env) => isReady(env) && (openTo(env) === "members" || await isOwner(request, env));

/** [what to answer, status] for the page. asked is null to only look, {kind} to turn them on or change them, {off: true}, or {now: true} for one at once, which only the owner can have. */
export async function answerAbout(request, env, user, asked) {
    try {
        if (!await isOpen(request, env)) return [{ open: false }];
        const owner = openTo(env) === "owner", rest = { open: true, owner };
        if (!user) return [{ ...rest, signedIn: false }];
        const store = storeOf(env);
        if (asked?.off) await store.forget(user.id);
        else if (asked?.now && owner) return [{ ...rest, said: await store.sendNow(user.id) }];
        else if (KINDS.includes(asked?.kind)) await store.turnOn({ id: user.id, email: user.email, kind: asked.kind, since: user.since, owner, known: !user.id.startsWith("auth0|") });
        else if (asked !== null) return [{ error: "not a choice" }, 400];
        return [{ ...rest, signedIn: true, email: user.email, ...await store.about(user.id) }];
    } catch (error) {
        console.error(`Emails: ${error.message}`); // never with an address
        return [{ error: "try again" }, 503];
    }
}

/** For the admins' page: {on, kind, waiting}, or null where there are no emails. */
export const aboutEmails = async (env, id) => (env.ALERTS ? storeOf(env).about(id) : null);
/** After two accounts were joined (join.js): the emails of the one that was added go on in the other, unless that has its own. */
export const joinAlerts = async (env, from, to, since) => { if (env.ALERTS) await storeOf(env).join(from, to, since); };
/** After somebody signed out everywhere, which ends every sign-in from before. Their emails go on. */
export const keepAlerts = async (env, id, since) => { if (env.ALERTS) await storeOf(env).keep(id, since); };
export const forgetAlerts = async (env, id) => { if (env.ALERTS) await storeOf(env).forget(id); };

/** Sends this morning's emails, if it is time. */
export async function sendAlerts(env) {
    const done = await Promise.allSettled([isReady(env) && storeOf(env).morning(), env.EMAIL && env.ALERTS && storeOf(env).watchMorning()]); // the second is Company Watch
    for (const { reason } of done) if (reason) throw reason;
}

const shown = (text, status = 200) => new Response(text, { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "referrer-policy": "no-referrer", "strict-transport-security": "max-age=31536000" } });
const old = () => shown(pageWith("This Link No Longer Works", "You can turn emails on or off below your Watchlist or on the Account page."), 404);

/** The answer to a link in an email, or null for any other address. */
export async function alerts(request, env, url) {
    const what = url.pathname.match(/^\/emails\/(stop|confirm|example)$/)?.[1], key = url.searchParams.get("key") ?? "";
    if (!what || !env.ALERTS) return null;
    if (what === "example") {
        const found = await isOpen(request, env) ? await storeOf(env).example() : null;
        return found?.length ? shown(mailOf(found, { stop: `${SITE}/account#emails`, postal: env.POSTAL_ADDRESS, note: "An example. Yours only has the stocks on your lists.", example: true }).html) : old();
    }
    if (!/^[0-9a-f]{64}$/.test(key)) return old();
    const pressed = request.method === "POST"; // from any program, as the key is only in that person's own email
    if (what === "stop") {
        if (pressed) await storeOf(env).stop(key); // also when they had stopped already
        return pressed ? shown(pageWith("Emails Are Off", "You won't get any more. You can turn them on again on your Watchlist.")) : shown(pageWith("Stop Emails About Your Stocks?", "Your account and your lists stay as they are.", "Stop Emails"));
    }
    if (!pressed) return shown(pageWith("Turn On Emails About Your Stocks?", "One email before the market opens, only when a company you follow has news.", "Turn On Emails"));
    return await storeOf(env).confirm(key) ? shown(pageWith("Emails Are On", "You get one before the market opens when a company you follow has news.")) : old();
}
