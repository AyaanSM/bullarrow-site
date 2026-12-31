"""Prints when the site was built and which stock pages are missing in it, for the admins' overview (desk.js).

    python fast_site/left_out.py site

A page that stops with an error is left out, and the site is published without it. live.json names every stock that should have one.
"""

import json
import sys
from pathlib import Path

MOST = 100  # names. More would mean that something else is wrong, and Cloudflare takes only a few thousand letters


def left_out(site):
    missing, made, built = [], 0, 0
    for folder in (site, site / "in"):
        if (folder / "live.json").exists():
            about = json.loads((folder / "live.json").read_text(encoding="utf-8"))
            there = {page.stem for page in (folder / "stock").glob("*.html")}
            missing += [name for name in about["stocks"] if name not in there]
            made, built = made + len(there), max(built, about["built"])
    return {"at": built * 1000, "made": made, "missing": sorted(missing)[:MOST]}


if __name__ == "__main__":
    print(json.dumps(left_out(Path(sys.argv[1])), separators=(",", ":")))
