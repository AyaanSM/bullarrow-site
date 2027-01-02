"""The server's side of Share Dilution Risk, fast_site/dilution.js: what visitors and members get, and that no file leaves whole."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_what_the_server_answers():
    done = subprocess.run(["node", "tests/dilution_door.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "all good" in done.stdout, done.stdout + done.stderr


def test_nothing_goes_around_the_server():
    settings = re.sub(r"^\s*//.*$|(?<=[,{\[]) //.*$", "", (ROOT / "fast_site/wrangler.jsonc").read_text(), flags=re.M)
    assert '"/newshares/*"' in settings
    worker = (ROOT / "fast_site/worker.js").read_text()
    assert worker.index("await dilution(") < worker.index("await env.ASSETS.fetch(request)")


def test_python_and_the_server_agree_on_the_drawer():
    import dilution_view
    script = (ROOT / "fast_site/dilution.js").read_text()
    assert f"const DRAWERS = {dilution_view.DRAWERS};" in script and "* 31 + " in script and "% 65536" in script


def test_the_tool_has_no_rules_of_the_rating():
    tool = (ROOT / "visitor_tools/dilution.js").read_text()
    assert "list.json" not in tool and "year.json" not in tool and "forEach((c) => {\n        c.m0" not in tool


def test_no_raw_code_on_the_page():
    """A ${...} between straight quotes reaches the visitor as it is written. That happened in Alerts."""
    code = (ROOT / "visitor_tools" / "dilution.js").read_text()
    assert not re.findall(r"""'<[^'`\n]*\$\{""", code)


def test_nobody_is_called_out_of_cash():
    """Credit, securities and newer money are not all in our figures: 11 of 25 companies called depleted had more."""
    for name in ("visitor_tools/dilution.js", "fast_site/dilution_rows.js", "dilution_view.py"):
        assert "deplet" not in (ROOT / name).read_text().lower(), name
