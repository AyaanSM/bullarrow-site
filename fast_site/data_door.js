// How programs reach the data service (data_service.js). Shut until the secret DATA_KEY is set: without it none of these addresses exists.
//
//   POST /data/mcp            for AI programs, by the Model Context Protocol. Both its version of 2026-07-28, where every request stands alone, and
//                             the ones before it, which begin with initialize. No sessions, no streams
//   GET  /data/ask/figures?companies=NKE,KO&names=revenue        the same questions for any other program. POST takes them as JSON
//   GET  /data/ask            all questions with what each takes
//
// Every request carries the key: Authorization: Bearer KEY. The page to try it (/admin/data) goes through admin.js instead and needs no key.
// The rules of the protocol: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http

import { TOOLS, answer } from "./data_service.js";

const NEWEST = "2026-07-28", OLDER = ["2025-11-25", "2025-06-18", "2025-03-26"], META = "io.modelcontextprotocol/";
const SHORTEST = 24; // letters of a key
const MOST_BYTES = 100_000, HOUR = 3600 * 1000;
const HEADERS = { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex", "strict-transport-security": "max-age=31536000", "x-content-type-options": "nosniff" };
const WHO = { name: "bullarrow-data", title: "BullArrow Data", version: "0.1.0" };
const HOW = "Figures of companies that report to the SEC, from their own reports. null always means unknown, never zero: say so instead of guessing. Every period has a link to its report: name it when you use a figure. "
    + "To judge what an investor could have known on a past day, use as_of. There are no share prices here, so no P/E or market value. Nothing here is advice to buy or sell.";

const say = (body, status = 200, more = {}) => new Response(body === null ? null : JSON.stringify(body), { status, headers: { ...HEADERS, ...more } });
const digest = async (text) => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));

/** Whether the request has the key. Takes as long for a wrong one as for a nearly right one. */
async function hasKey(request, env) {
    const [, given] = (request.headers.get("authorization") ?? "").match(/^Bearer\s+(\S{1,200})$/i) ?? [];
    if (!given) return false;
    const [one, other] = await Promise.all([digest(given), digest(env.DATA_KEY)]);
    return one.reduce((sum, byte, at) => sum | (byte ^ other[at]), 0) === 0;
}

async function sent(request) {
    const text = await request.text();
    if (text.length > MOST_BYTES) return undefined;
    try { const body = JSON.parse(text); return body && typeof body === "object" && !Array.isArray(body) ? body : undefined; } catch { return undefined; }
}

// ---------------------------------------------------------------- questions by address

const ofType = (kind, text) => (kind === "integer" ? Number(text) : kind === "boolean" ? text === "true" : kind === "array" ? text.split(",") : text);

/** What stands behind the ? of an address, with the types that a question wants. */
export function askedBy(name, search) {
    const known = Object.hasOwn(TOOLS, name) ? TOOLS[name].inputSchema.properties : {};
    return Object.fromEntries([...search].map(([key, text]) => [key, ofType(Object.hasOwn(known, key) ? known[key].type : "string", text)]));
}

async function byAddress(request, env, url) {
    const name = url.pathname.slice("/data/ask".length).replace(/^\//, "");
    if (!name) return say({ about: HOW, questions: Object.entries(TOOLS).map(([key, { description, inputSchema }]) => ({ name: key, description, takes: inputSchema })) });
    if (!["GET", "POST"].includes(request.method)) return say({ error: "Ask with GET or POST." }, 405, { allow: "GET, POST" });
    const asked = request.method === "GET" ? askedBy(name, url.searchParams) : await sent(request);
    if (!asked) return say({ error: "Send the question as JSON, such as {\"company\": \"NKE\"}." }, 400);
    const { status, body } = await answer(env, name, asked);
    return say(body, status);
}

// ---------------------------------------------------------------- the Model Context Protocol

const unwrapped = (text) => { const [, inside] = text?.match(/^=\?base64\?(.*)\?=$/) ?? []; try { return inside === undefined ? text : new TextDecoder().decode(Uint8Array.from(atob(inside), (one) => one.charCodeAt(0))); } catch { return null; } };
const TOOL_LIST = Object.entries(TOOLS).map(([name, { description, inputSchema }]) => ({ name, title: name.replaceAll("_", " "), description, inputSchema, annotations: { readOnlyHint: true, openWorldHint: false } }));

async function called(env, { name, arguments: asked }) {
    if (!Object.hasOwn(TOOLS, name ?? "")) return { error: { code: -32602, message: `Unknown tool: ${String(name).slice(0, 40)}` } };
    const { status, body } = await answer(env, name, asked && typeof asked === "object" ? asked : {});
    return { result: { content: [{ type: "text", text: status === 200 ? JSON.stringify(body) : body.error }], ...(status === 200 && { structuredContent: body }), isError: status !== 200 } };
}

async function protocol(request, env) {
    if (request.method !== "POST") return say({ error: "This address takes POST only." }, 405, { allow: "POST" });
    const body = await sent(request);
    if (!body || body.jsonrpc !== "2.0" || typeof body.method !== "string") return say({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Not a JSON-RPC message" } }, 400);
    const { id, method, params = {} } = body, version = request.headers.get("mcp-protocol-version"), inside = params._meta?.[`${META}protocolVersion`];
    if (id === undefined) return new Response(null, { status: 202 }); // a notification, such as that the start is done
    const refuse = (code, message, status = 400, data = undefined) => say({ jsonrpc: "2.0", id, error: { code, message, ...(data && { data }) } }, status);
    const isNew = inside !== undefined || version === NEWEST;
    if (isNew) {
        if ((version ?? "") !== (inside ?? "")) return refuse(-32020, "Header mismatch: MCP-Protocol-Version and the version in _meta differ");
        if (version !== NEWEST) return refuse(-32022, `Unsupported protocol version: ${String(version).slice(0, 40)}`, 400, { supported: [NEWEST, ...OLDER], requested: version });
        if (request.headers.get("mcp-method") !== method) return refuse(-32020, "Header mismatch: Mcp-Method and the method differ");
        if (method === "tools/call" && unwrapped(request.headers.get("mcp-name")) !== params.name) return refuse(-32020, "Header mismatch: Mcp-Name and the tool's name differ");
    } else if (version && !OLDER.includes(version)) return refuse(-32022, `Unsupported protocol version: ${version.slice(0, 40)}`, 400, { supported: [NEWEST, ...OLDER], requested: version });
    const done = (result, more = {}) => say({ jsonrpc: "2.0", id, result: isNew ? { resultType: "complete", ...more, ...result, _meta: { [`${META}serverInfo`]: WHO } } : result });
    const capabilities = { tools: {} };
    if (method === "initialize" && !isNew) return done({ protocolVersion: OLDER.includes(params.protocolVersion) ? params.protocolVersion : OLDER[0], capabilities, serverInfo: WHO, instructions: HOW });
    if (method === "ping" && !isNew) return done({});
    if (method === "server/discover" && isNew) return done({ supportedVersions: [NEWEST, ...OLDER], capabilities, instructions: HOW }, { ttlMs: HOUR, cacheScope: "private" });
    if (method === "tools/list") return done({ tools: TOOL_LIST }, { ttlMs: HOUR, cacheScope: "private" });
    if (method === "tools/call") { const { result, error } = await called(env, params); return error ? refuse(error.code, error.message, isNew ? 400 : 200) : done(result); }
    return refuse(-32601, `Method not found: ${method.slice(0, 40)}`, isNew ? 404 : 200);
}

/** The answer to a program, or null for every other address, and for all of them without the secret. */
export async function dataDoor(request, env, url) {
    if (!/^\/data\/(mcp|ask(\/\w*)?)$/.test(url.pathname) || !env.FILES || (env.DATA_KEY ?? "").length < SHORTEST) return null;
    const origin = request.headers.get("origin");
    if (origin && origin !== url.origin) return say({ error: "Not from another website." }, 403);
    if (env.FIGURES && !(await env.FIGURES.limit({ key: `data ${request.headers.get("cf-connecting-ip") ?? ""}` })).success) return say({ error: "Too many questions at once. Try again in a minute." }, 429, { "retry-after": "60" });
    if (!await hasKey(request, env)) return say({ error: "This needs a key: Authorization: Bearer KEY." }, 401, { "www-authenticate": "Bearer" });
    return url.pathname === "/data/mcp" ? protocol(request, env) : byAddress(request, env, url);
}
