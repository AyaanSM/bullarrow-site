// Starts Python once while the site is built, loads pandas, and saves its memory, so that a visitor's browser can take it from there
// instead of starting by itself. That takes a few hundred milliseconds in place of several seconds. browser_python.py runs it:
//
//     node python_memory.mjs FOLDER MODULES     FOLDER has Pyodide and packages.zip. MODULES is what to load, with commas between
//
// It writes two files there. ready() in runner.js opens them, and has to do the reverse of what is done here:
//
//     memory.gz    Pyodide's own snapshot: all of Python's memory, with every module that was loaded
//     parts.gz     the length of the list, the list, and the compiled parts of numpy and pandas (.so) one after the other. The list has
//                  where each of them stood in memory, and which function had which number, as the memory refers to functions by number
//
// Pyodide's snapshots only cover Python itself, without parts like these. They stand at the same places when they are loaded again,
// because the loader of Emscripten can put a part where it was before (it does so for threads).

import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { gzipSync } from "node:zlib";

const [folder, modules] = process.argv.slice(2);

// The same input has to give the same files, or everybody would download them again after each publishing
Date.now = () => Date.UTC(2026, 0, 1);
performance.now = () => 0;
crypto.getRandomValues = (list) => list.fill(4);

const require = createRequire(import.meta.url);
Object.assign(globalThis, { require, __dirname: folder, __filename: `${folder}/pyodide.asm.js` });
const wasmMemory = new WebAssembly.Memory({ initial: 320, maximum: 65536 }); // as Pyodide makes it, but within reach
const make = new Function(`${readFileSync(`${folder}/pyodide.asm.js`, "utf8")}\nreturn _createPyodideModule;`)();
globalThis._createPyodideModule = (settings) => make(Object.assign(settings, { wasmMemory }));
const { loadPyodide } = await import(`${folder}/pyodide.mjs`);

const python = await loadPyodide({ indexURL: `${folder}/`, _makeSnapshot: true, env: { HOME: "/home/pyodide", PYTHONHASHSEED: "0" } }), module = python._module;
const first = module.LDSO.loadedLibsByName.__main__, { malloc, free } = first.exports;
python.unpackArchive(new Uint8Array(readFileSync(`${folder}/packages.zip`)), "zip", { extractDir: "/packages" });
python.runPython(`
import gc, importlib, sys, warnings
sys.path[:0] = ["/site/fast_site", "/site", "/packages"]
warnings.simplefilter("ignore")
for name in "${modules}".split(","):
    importlib.import_module(name)
import pandas
for zone in ("America/New_York", "Asia/Kolkata"):  # pandas keeps what it knows of these
    pandas.date_range("2026-01-01", periods=2, tz="UTC").tz_convert(zone).tz_localize(None).tz_localize(zone)
for name in [name for name in sys.modules if name.partition(".")[0] == "tzdata"]:  # its files aren't in the memory, see Rest in runner.js
    del sys.modules[name]
del name, zone
gc.collect()
`);

const handles = new Map(Object.entries(module.LDSO.loadedLibsByHandle).map(([handle, part]) => [part, Number(handle)]));
const parts = [], functions = new Map(), own = new Set();
const FIRST = 6649; // the functions before this one are Python's own, in its file
const name = (part, found) => {
    for (const [name, one] of Object.entries(found)) {
        const at = typeof one === "function" ? module.getFunctionAddress(one) : 0;
        if (at >= FIRST && !functions.has(at)) functions.set(at, [at, part, name]);
    }
};
name(-1, first.exports);
for (const [path, part] of Object.entries(module.LDSO.loadedLibsByName)) {
    if (part === first) continue;
    const handle = handles.get(part), word = (at) => module.HEAPU32[(handle + at) >> 2];
    name(parts.length, part.exports);
    for (let at = 0; at < word(24); at++) own.add(word(20) + at); // those come back with the part
    const file = module.FS.readFile(path), copied = word(28);
    if (copied && module.HEAPU8[copied + 1] === 0x61) module.HEAPU8.fill(0, copied, copied + word(32)); // the file that it was loaded from
    parts.push({ path, handle, global: part.global, size: file.length, file });
}
for (let at = FIRST; at < module.wasmTable.length; at++) {
    if (!own.has(at) && !functions.has(at) && at !== module._PyEM_CountArgsPtr) throw new Error(`Function ${at} has no name`);
}

// What Python gave back still holds what was in it, so it is wiped, or everybody would download it
const held = [];
wasmMemory.grow = () => { throw new Error("only what is there"); };
for (let size = 2 ** 26; size >= 64; size /= 2) {
    for (let at = malloc(size); at; at = malloc(size)) {
        module.HEAPU8.fill(0, at, at + size);
        held.push(at);
    }
}
held.forEach((at) => free(at));

const list = new TextEncoder().encode(JSON.stringify({
    parts: parts.map(({ file, ...part }) => part), functions: [...functions.values()].filter(([at]) => !own.has(at)), length: module.wasmTable.length,
    places: Object.fromEntries(Object.entries(module.GOT).map(([name, place]) => [name, place.value])), known: python.runPython("import os, json; json.dumps(sorted({name.partition('.')[0] for name in os.listdir('/packages') if not name.endswith('-info')}))"),
}));
writeFileSync(`${folder}/parts.gz`, gzipSync(Buffer.concat([new Uint8Array(new Uint32Array([list.length]).buffer), list, ...parts.map(({ file }) => file)]), { level: 9 }));
writeFileSync(`${folder}/memory.gz`, gzipSync(python.makeMemorySnapshot(), { level: 9 }));
