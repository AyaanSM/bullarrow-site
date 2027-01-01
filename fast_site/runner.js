// Runs runner.py, the site's own Python, beside the page. page.js starts it when a visitor may need it and sends it
// what they do. Nothing leaves the browser: everything it loads is a file of the site.
//
// In:   {settings, address}      the address of the list that engine.py saved, and that of the page, once
//       {id, request}            what runner.py's use() takes
// Out:  {state: "ready"}         it can answer at once from now on
//       {id, answer} or {id, error}

let python = null;

// Until December 27, 2026 the site told browsers to keep the answer that a file is missing for a year. Those that did would never see
// the file again, so whatever is missing is asked for once more, past what the browser keeps
const once = async (address) => {
    let answer = await fetch(address);
    if (!answer.ok) answer = await fetch(address, { cache: "reload" });
    if (!answer.ok) throw Object.assign(new Error(`${address}: ${answer.status}`), { status: answer.status });
    return answer.arrayBuffer();
};

// A phone's connection drops for a moment now and then. One of about a hundred files that is cut off must not cost the whole page
const PAUSES = [500, 1500, 3000]; // ms before each new try
const passes = (status) => !status || status === 429 || status >= 500; // no answer at all, or one that can be better in a moment

async function found(address) {
    for (const pause of [...PAUSES, null]) {
        try {
            return await once(address);
        } catch (error) {
            if (pause === null || !passes(error.status)) throw error;
        }
        await new Promise((done) => { setTimeout(done, pause); });
    }
}

let needed = null; // what the page takes, on its way
const brought = new Map(); // address -> what bring() got

// What Python will ask for, all at once. One that fails is left to now(), which knows what to do then
const bring = (addresses) => Promise.all(addresses.map((address) => fetch(address, address.includes("/live/") ? { cache: "no-cache" } : {})
    .then(async (answer) => { if (answer.ok) brought.set(address, new Uint8Array(await answer.arrayBuffer())); }, () => null)));

// Python can't wait for a download, and a worker may: this holds up nothing on the screen
function now(address) {
    if (brought.has(address)) {
        const data = brought.get(address);
        brought.delete(address);
        return data;
    }
    const get = (from) => {
        const ask = new XMLHttpRequest();
        ask.open("GET", from, false);
        ask.responseType = "arraybuffer";
        try { ask.send(); } catch { return { status: 0 }; } // no connection
        return ask;
    };
    const patiently = (from) => {
        let ask = get(from);
        for (const pause of PAUSES) {
            if (!passes(ask.status)) break;
            for (const end = Date.now() + pause; Date.now() < end;); // nothing else can wait here, and only this worker stands still
            ask = get(from);
        }
        return ask;
    };
    let ask = patiently(address);
    if (ask.status === 404 && !address.includes("/live/")) ask = patiently(`${address}?again=${Date.now()}`);
    if (ask.status !== 200) throw new Error(`${address}: ${ask.status}`);
    return new Uint8Array(ask.response);
}

const unzipped = async (address) => new Response(new Blob([await found(address)]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();

// Python as python_memory.mjs left it, with pandas loaded, which takes a tenth of the time of starting it. The parts of numpy and pandas
// go back to where they were, then the memory that refers to them. Whatever doesn't fit is an error, and then begin() starts Python itself
async function ready(folder, { loadPyodide }, core) {
    const [memory, [list, parts], , make] = await Promise.all([unzipped(`${folder}memory.gz`), unzipped(`${folder}parts.gz`).then(async (data) => {
        const size = new DataView(data).getUint32(0, true), list = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size)));
        let at = 4 + size;
        return [list, await Promise.all(list.parts.map(({ size }) => WebAssembly.compile(new Uint8Array(data, (at += size) - size, size))))];
    }), found(`${folder}python_stdlib.zip`), import(`${folder}pyodide.asm.js`).then(() => self._createPyodideModule), core]);
    const start = new Uint32Array(memory, 4, 1)[0]; // of Python's own memory, after what Pyodide notes
    self._createPyodideModule = async (settings) => {
        const module = await make(settings), first = module.LDSO.loadedLibsByName.__main__, exports = [], count = module._PyEM_CountArgsPtr, counts = module.wasmTable.get(count);
        module.wasmTable.grow(list.length - module.wasmTable.length);
        for (const [name, value] of Object.entries(list.places)) module.GOTHandler.get(module.GOT, name).value = value;
        list.parts.forEach(({ path, handle, global }, at) => {
            module.HEAPU8.set(new Uint8Array(memory, start + handle, 36), handle); // says where the part was, so that it goes there again
            exports[at] = module.loadWebAssemblyModule(parts[at], { global, nodelete: true, loadAsync: false }, path, {}, handle);
            module.newDSO(path, handle, exports[at]).global = global;
            if (global) module.mergeLibSymbols(exports[at], path);
        });
        for (const [at, part, name] of list.functions) {
            const one = part < 0 ? first.exports[name] : exports[part][name];
            if (!one || module.getFunctionAddress(one) === at) continue;
            try { module.setWasmTableEntry(at, one); } catch { module.setWasmTableEntry(at, module.convertJsFunctionToWasm(one, one.sig)); }
        }
        if (module.wasmTable.get(count) !== counts) { // Safari numbers Python's own functions in another way, and this one's place was taken
            module._PyEM_CountArgsPtr = module.wasmTable.grow(1);
            module.setWasmTableEntry(module._PyEM_CountArgsPtr, counts);
        }
        module.updateTableMap(0, module.wasmTable.length);
        const { restoreSnapshot } = module.API;
        module.API.restoreSnapshot = (data) => { // Python calls its functions in another way where a browser lacks something, as on an iPhone
            const about = restoreSnapshot(data);
            module.HEAP32[(module.__PyRuntime + module.HEAP32[module.__PyEM_EMSCRIPTEN_COUNT_ARGS_OFFSET >> 2]) >> 2] = module._PyEM_CountArgsPtr;
            return about;
        };
        return module;
    };
    try {
        const started = await loadPyodide({ indexURL: folder, _loadSnapshot: new Uint8Array(memory) });
        started.globals.set("unpack_rest", () => started.unpackArchive(now(`${folder}packages.zip`).buffer, "zip", { extractDir: "/packages" }));
        started.globals.set("known", list.known);
        started.runPython(REST);
        return started;
    } finally {
        self._createPyodideModule = make;
    }
}

// What of pandas and the others wasn't loaded when the memory was saved is in packages.zip, which comes once something asks for it
const REST = `
import importlib, json, sys
from importlib.machinery import PathFinder

class Rest:
    names = frozenset(json.loads(known))

    def find_spec(self, name, path=None, target=None):
        if name.partition(".")[0] not in self.names or self not in sys.meta_path:
            return None
        sys.meta_path.remove(self)
        unpack_rest()
        importlib.invalidate_caches()
        return PathFinder.find_spec(name, path)

sys.meta_path.append(Rest())
`;

async function usual(folder, { loadPyodide }, core) {
    const packages = found(`${folder}packages.zip`);
    await core;
    const started = await loadPyodide({ indexURL: folder });
    started.unpackArchive(await packages, "zip", { extractDir: "/packages" });
    started.runPython(`import sys; sys.path[:0] = ["/site/fast_site", "/site", "/packages"]`);
    return started;
}

async function begin(address, page) {
    const text = new TextDecoder().decode(await found(address));
    const settings = JSON.parse(text), folder = new URL(settings.python.folder, location.origin).href;
    needed = bring(settings.needed?.[page] ?? []);
    const code = found(settings.code), core = found(`${folder}pyodide.asm.wasm`); // Pyodide waits forever if this one is cut off, so the browser has all of it before Pyodide asks
    const pyodide = await import(`${folder}pyodide.mjs`);
    const started = await (settings.python.memory ? ready(folder, pyodide, core) : Promise.reject(new Error("Python's memory wasn't saved"))).catch((error) => {
        console.warn(String(error));
        return usual(folder, pyodide, core);
    });
    started.unpackArchive(await code, "zip", { extractDir: "/site" });
    started.globals.set("settings", text);
    started.globals.set("fetch_now", now);
    started.globals.set("unpack_plotly", () => started.unpackArchive(now(settings.python.plotly).buffer, "zip", { extractDir: "/packages" }));
    started.runPython(`
import importlib
importlib.invalidate_caches()
import runner
runner.begin(settings, lambda address: fetch_now(address).to_py(), unpack_plotly)
`);
    return started.pyimport("runner");
}

let turn = Promise.resolve(); // one after another, as a press goes on from what the one before it left

self.onmessage = (message) => { turn = turn.then(() => take(message)); };

async function take({ data }) {
    if (data.settings) {
        python = begin(data.settings, data.address);
        python.then(() => self.postMessage({ state: "ready" }), (error) => self.postMessage({ state: "failed", error: String(error) }));
        return;
    }
    try {
        const ready = await python, request = JSON.stringify(data.request);
        await Promise.all([needed, bring(JSON.parse(ready.needs(request)))]);
        self.postMessage({ id: data.id, answer: ready.use(request) });
    } catch (error) {
        self.postMessage({ id: data.id, error: String(error) });
    }
}
