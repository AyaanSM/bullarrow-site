"""A build of the fast site that runs past midnight keeps the day it started on. Its tables are known by that day in the browser."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = """
import sys
sys.path[:0] = ["fast_site", "."]
import build, pandas as pd, tool_data
days = iter(pd.to_datetime(["2026-12-30", "2026-12-31"]))
tool_data._today = lambda: next(days)
build.keep_the_day()
assert tool_data._today() == tool_data._today() == pd.Timestamp("2026-12-30")
print("kept")
"""


def test_a_build_past_midnight_keeps_its_day():
    done = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.stdout.strip().endswith("kept"), done.stderr[-2000:]
