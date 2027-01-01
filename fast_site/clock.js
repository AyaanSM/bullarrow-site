// Cloudflare's timer (triggers in wrangler.jsonc) starts market-clock.yml at GitHub every ten minutes, and that starts whichever job is
// missing (market_jobs.py). GitHub has a timer of its own, but it made only 2 of about 130 starts in the 23 hours to 2026-12-29.
//
// CLOCK_KEY is a key that can only start and stop jobs, in the repository that published the site (REPOSITORY) and in that of the figures, if
// they have one of their own. Without it nothing happens.

const CLOCK = (repository = "AyaanSM/Automated-Investment-Screener") => `https://api.github.com/repos/${repository}/actions/workflows/market-clock.yml/dispatches`;

export async function tick(env) {
    if (!env.CLOCK_KEY) return;
    const answer = await fetch(CLOCK(env.REPOSITORY), {
        method: "POST",
        headers: { authorization: `Bearer ${env.CLOCK_KEY}`, accept: "application/vnd.github+json", "content-type": "application/json", "user-agent": "bullarrow-clock" },
        body: JSON.stringify({ ref: "main" }),
        signal: AbortSignal.timeout(20000),
    });
    if (!answer.ok) throw new Error(`GitHub didn't start the clock: ${answer.status}`);
}
