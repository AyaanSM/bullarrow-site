// Takes copies of the owner's private records into a storage of their own, and gives them back. Nobody but the owner has the key.
//
//   PUT /backup/records/...          keeps a file. A name that is taken never changes, and nothing can be removed here, so whoever
//                                    had the key still couldn't destroy a copy
//   GET /backup/records/...          gives it back
//   GET /backup/decisions            what the admins decided about posts, for the agent that makes them (desk.js)
//   GET /backup?start=records/&after=   the names and sizes of what is there
//
// Without the key every address answers as if it didn't exist.

const KEY = "ef6b8dc1496eb477b3429e896b491289b4bf0ee38bd40f8c49288bc95dada5f7"; // SHA-256 of the key, which is long and random, so nothing is lost by showing this
const FOLDER = "records/", MOST = 90 * 1024 * 1024; // bytes in one request. Cloudflare takes up to 100 MB

const hashOf = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
const say = (status, what) => new Response(JSON.stringify(what), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const hex = (buffer) => [...new Uint8Array(buffer ?? [])].map((byte) => byte.toString(16).padStart(2, "0")).join("");

async function keep(request, store, name) {
    const mark = request.headers.get("x-sha256") ?? "", size = Number(request.headers.get("content-length") ?? NaN);
    if (!/^[0-9a-f]{64}$/.test(mark) || !(size >= 0 && size <= MOST)) return say(400, { error: "It needs its SHA-256 and its size, up to 90 MB" });
    // The storage compares what arrives with the SHA-256 and refuses anything else
    const kept = await store.put(name, request.body ?? "", { onlyIf: new Headers({ "if-none-match": "*" }), sha256: mark });
    if (kept) return say(201, { size: kept.size });
    const before = await store.head(name);
    return hex(before?.checksums.sha256) === mark ? say(200, { size: before.size }) : say(409, { error: "Another file has this name" });
}

/** The answer to an address of the backup, or null for any other address. */
export async function backups(request, env, url, decisions) {
    if (!/^\/backup(\/|$)/.test(url.pathname)) return null;
    const key = request.headers.get("authorization")?.match(/^Bearer (.+)$/)?.[1];
    if (!key || !env.BACKUPS || await hashOf(key) !== (env.BACKUP_KEY ?? KEY)) return new Response("Not found", { status: 404, headers: { "cache-control": "no-store" } });
    try {
        if (url.pathname === "/backup" && request.method === "GET") {
            const start = url.searchParams.get("start") ?? FOLDER;
            if (!start.startsWith(FOLDER)) return say(400, { error: `Only what is in ${FOLDER}` });
            const found = await env.BACKUPS.list({ prefix: start, cursor: url.searchParams.get("after") || undefined });
            return say(200, { files: found.objects.map((one) => [one.key, one.size]), after: found.truncated ? found.cursor : null });
        }
        if (url.pathname === "/backup/decisions" && request.method === "GET" && env.DESK && decisions) return say(200, await decisions(env));
        const name = decodeURIComponent(url.pathname.slice("/backup/".length));
        if (!name.startsWith(FOLDER) || name.endsWith("/")) return say(400, { error: `Only what is in ${FOLDER}` });
        if (request.method === "PUT") return await keep(request, env.BACKUPS, name);
        if (request.method !== "GET") return say(405, { error: "Files are only kept and read here" });
        const file = await env.BACKUPS.get(name);
        return file ? new Response(file.body, { headers: { "content-type": "application/octet-stream", "content-length": String(file.size), "cache-control": "no-store" } }) : say(404, { error: "No such file" });
    } catch (error) {
        console.error(`Backup: ${error.message}`);
        return say(500, { error: "The storage refused it" }); // also when the content doesn't fit its SHA-256
    }
}
