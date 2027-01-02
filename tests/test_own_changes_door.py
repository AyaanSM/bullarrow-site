"""The server's side of what changed at own stocks, fast_site/own_changes.js: only the stocks somebody asks for, and no file leaves whole."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_what_the_server_answers():
    done = subprocess.run(["node", "tests/own_changes_door.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "all good" in done.stdout, done.stdout + done.stderr


def test_nothing_goes_around_the_server():
    settings = re.sub(r"^\s*//.*$|(?<=[,{\[]) //.*$", "", (ROOT / "fast_site/wrangler.jsonc").read_text(), flags=re.M)
    assert '"/ownchanges/*"' in settings
    worker = (ROOT / "fast_site/worker.js").read_text()
    assert worker.index("await ownChanges(") < worker.index("await env.ASSETS.fetch(request)")


def test_python_and_the_server_agree():
    import dilution_view
    import watchlist_view
    script = (ROOT / "fast_site/own_changes.js").read_text()
    assert f"DRAWERS = {dilution_view.DRAWERS}," in script and "* 31 + " in script and "% 65536" in script
    assert f"const FREE = {watchlist_view.FREE};" in script


def test_what_people_own_is_never_sent():
    script = (ROOT / "visitor_tools/my_stocks.js").read_text()
    sent = re.findall(r"body: (.*?\))", script)
    assert sent == ["JSON.stringify({ names })"]


def test_the_older_pages_stay_without_the_server():
    import my_stocks_view
    assert my_stocks_view.IS_ON is False and not my_stocks_view.is_on()
