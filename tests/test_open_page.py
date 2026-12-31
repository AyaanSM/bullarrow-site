"""The Portfolio and Charts pages of the fast site in a real browser: what was typed survives a new version of the site, and no early tap is lost.

Needs Node with Playwright, which the build machines don't have, so it is skipped there.
"""

import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
MODULES = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip() if shutil.which("npm") else ""
needs_browser = pytest.mark.skipif(not (shutil.which("node") and Path(MODULES, "playwright").exists()), reason="Playwright isn't installed")


@pytest.fixture(scope="module")
def address(tmp_path_factory):
    folder = os.environ.get("BUILT_SITE") or tmp_path_factory.mktemp("site")
    if "BUILT_SITE" not in os.environ:
        subprocess.run([sys.executable, HERE.parent / "fast_site/build.py", "--out", folder, "--base", "", "--stocks", "NKE,KO,AAPL", "--pages", "portfolio,watchlist,charts", "--host", "cloudflare"], check=True, capture_output=True)

    class Host(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):  # as Cloudflare does: /portfolio is portfolio.html
            found = super().translate_path(path)
            return found + ".html" if Path(found + ".html").exists() else found

        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Host, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@needs_browser
@pytest.mark.parametrize("case, expected", [
    ("published", {"lots": [["NKE", 10], ["KO", 7.5]], "said": []}),
    ("publishedEarly", {"lots": [["KO", 3]], "said": []}),
    ("rememberedMissing", {"lots": [["KO", 6]], "said": []}),
    ("tappedEarly", {"opened": True}),
    ("typedEarly", {"lots": [["NKE", 4]]}),
    ("everyView", {"unpacked": 0, "failed": [], "said": []}),  # what Python loads is in its saved memory, see LOADED in browser_python.py
    ("withoutMemory", {"unpacked": 1, "failed": [], "said": []}),
    ("ownListAtOnce", {"watched": ["KO", "NKE"], "title": "Mine <b>", "owned": ["KO", "NKE"], "same": True, "left": 0, "listed": ["Drinks", 1], "price": True}),
    ("anyChart", {"symbol": ["KO"] * 3, "links": ["/stock/KO", "/returns?hold=KO"], "before": 0, "same": True, "after": True}),
    ("fetchedAhead", {"early": 1, "all": 1}),
    ("droppedFiles", {"dropped": True, "said": []}),
    ("noConnection", {"said": "Part of this page didn't load. Check your connection, then try again.", "after": 0}),
    ("namedParts", {"cash-flow": "Cash Flow", "debt-due": "Balance Sheet"}),
    ("lastVisit", {"figures": 2, "early": True, "marked": 1, "again": 1, "late": True}),
])
def test_an_open_page(address, case, expected):
    done = subprocess.run(["node", HERE / "open_page.mjs", address, case], capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_PATH": MODULES})
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == expected


@pytest.mark.skipif(not shutil.which("node"), reason="Node isn't installed")
def test_no_browser_keeps_the_answer_that_a_file_is_missing():
    script = """
import { registerHooks } from "node:module"; // only Cloudflare has the module that lists_store.js starts from
registerHooks({ resolve: (name, about, next) => (name === "cloudflare:workers" ? { url: "data:text/javascript,export class DurableObject {}", shortCircuit: true } : next(name, about)) });
const { default: site } = await import(process.argv[1]);
const ASSETS = { fetch: async (asked) => { const { pathname } = new URL(asked.url ?? asked); return pathname === "/404" ? new Response("not here") : new Response(null, { status: 404 }); } };
const answer = await site.fetch(new Request("https://bullarrow.com/assets/gone.12345678.gz"), { ASSETS, LIVE_FILES: "http://127.0.0.1:9/" }, { waitUntil() {} });
console.log(JSON.stringify([answer.status, answer.headers.get("cache-control"), await answer.text()]));"""
    done = subprocess.run(["node", "--input-type=module", "-e", script, (HERE.parent / "fast_site/worker.js").as_uri()], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == [404, "no-store", "not here"]
