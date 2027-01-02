"""The server's side of the risks on the Portfolio, fast_site/own_risks.js: only a person's own stocks, and no file leaves whole."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_what_the_server_answers():
    done = subprocess.run(["node", "tests/own_risks_door.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "all good" in done.stdout, done.stdout + done.stderr


def test_nothing_goes_around_the_server():
    settings = re.sub(r"^\s*//.*$|(?<=[,{\[]) //.*$", "", (ROOT / "fast_site/wrangler.jsonc").read_text(), flags=re.M)
    assert '"/ownrisks/*"' in settings
    worker = (ROOT / "fast_site/worker.js").read_text()
    assert worker.index("await ownRisks(") < worker.index("await env.ASSETS.fetch(request)")


def test_python_and_the_server_agree_on_the_drawer():
    import dilution_view
    script = (ROOT / "fast_site/own_risks.js").read_text()
    assert f"const DRAWERS = {dilution_view.DRAWERS};" in script and "* 31 + " in script and "% 65536" in script


def test_what_people_own_is_never_sent():
    sent = re.findall(r"body: (.*?\))", (ROOT / "visitor_tools/own_risks.js").read_text())
    assert sent == ["JSON.stringify({ names })"]


def test_the_older_list_stays_without_the_server():
    import own_risks_view
    assert own_risks_view.IS_ON is False and not own_risks_view.is_on()
