"""Is This Growth Realistic? on the finished site: its script works out the same as growth_price.py, for every company."""

import functools
import json
import re
import shutil
import subprocess

import pytest
from streamlit.testing.v1 import AppTest

import growth_odds as odds
import growth_price as price
import growth_view
import stock_case as case
import tool_data

CHOICES = [(5, 0.1), (3, 0.06), (10, 0.15)]


@pytest.fixture(scope="module")
def found():
    return json.loads(json.dumps(price.for_tool()))


def test_script_holds_its_look():
    assert "realistic.css" not in growth_view.script() and "--c-surface" in growth_view.script()


def test_every_row_has_every_field(found):
    fields = re.search(r"FIELDS = (\[.*?\]|\"[^\"]+\")", growth_view.script(), re.S)[1]
    names = re.findall(r"[a-z]\w*", fields, re.I)
    assert len(found["rows"]) > 500 and {len(row) for row in found["rows"]} == {len(names)}


def test_expected_profit_is_marked(found):
    """Where the sums start from what analysts expect, no profit of the last twelve months may be claimed."""
    table, last = price.starts()[1], -1
    marked = {row[0] for row in found["rows"] if row[last]}
    assert marked == set(table.index[table["adjusted"] & (table["measure"] == "eps")]) and "company.adjusted" in growth_view.script()


def test_groups_only_fall(found):
    for name, group in found["groups"].items():
        assert group["of"] == sorted(group["of"], reverse=True) and group["n"] >= 100 and group["firms"] >= 50, name


def test_ten_boldest_are_on_the_page(found):
    assert all(one["ticker"] in found["names"] for one in found["cases"])


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_script_works_out_the_same_as_python(found, tmp_path):
    whole = growth_view.script()
    (tmp_path / "sums.mjs").write_text(whole[:whole.index("export default")] + f"""
import {{ readFileSync }} from "node:fs";
const D = JSON.parse(readFileSync("{tmp_path}/found.json")), out = [];
for (const row of D.rows) {{
    const one = Object.fromEntries(FIELDS.map((field, at) => [field, row[at]]));
    out.push({json.dumps(CHOICES)}.map(([years, want]) => {{ const growth = needed(one, D.pe, years, want); return [growth, reached(D.groups[groupOf(one, years)].of, growth, D.low), groupOf(one, years)]; }}));
}}
console.log(JSON.stringify(out));
""")
    (tmp_path / "found.json").write_text(json.dumps(found))
    got = json.loads(subprocess.run(["node", tmp_path / "sums.mjs"], capture_output=True, text=True, check=True).stdout)
    final_pe, table = price.starts()
    stocks = tool_data.scan_table()
    shares, low = functools.cache(price.shares), -price.paths()["low"]
    past_of = functools.cache(lambda what, years, size, kind: price.past_of(what, years, size, {"<5": 0, "5-15": 0.1, "15-30": 0.2, "30+": 0.4}.get(kind)))
    for row, answers in zip(found["rows"], got, strict=True):
        one = table.loc[row[0]]
        for (years, want), (growth, share, name) in zip(CHOICES, answers):
            right = price.needed(one, years, want, final_pe)
            size = odds.size_of(one["sales"])
            past = past_of(one["what"], years, size, odds.past_of(stocks["revenueGrowth3y"][row[0]]) if stocks["revenueGrowth3y"].notna()[row[0]] else None)
            counts = shares(one["what"], years, size, past)
            assert name == f"{one['what']}-{years}-{size}-{past or ''}"
            assert growth == pytest.approx(right, abs=2e-3, rel=2e-3), (row[0], years)
            assert share == pytest.approx(case.share_at(counts, low, right), abs=0.3), (row[0], years)


def test_finished_page_answers_without_its_script(monkeypatch):
    """Search engines and browsers without scripts read one company's answer. No button may stand there, as nothing would hear it."""
    monkeypatch.setattr(growth_view, "SAVE", lambda found: "growth.json")
    monkeypatch.setattr(growth_view, "NEXT", lambda: "realistic.js")
    monkeypatch.setattr(price, "for_tool", dict)
    app = AppTest.from_string("import growth_view, look\ngrowth_view.draw_page(look.LIGHT)", default_timeout=90).run()
    words = "\n".join(part.proto.body for part in app.get("html"))
    assert not app.exception and "Apple’s Price" in words and not app.button and not app.get("button_group")
