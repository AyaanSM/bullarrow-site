"""The new page What Bosses Are Paid For, visitor_tools/pay.js, which boss_years.js starts at ?new=1."""

import json
import re
import subprocess

import pandas as pd
import pytest

import boss_pay as rules
import boss_pay_view
import boss_years_view as view

SCRIPT = (view.ROOT / "visitor_tools" / "pay.js").read_text()


def _run(code):
    source = SCRIPT.replace("export default ", "const page = ")
    return json.loads(subprocess.run(["node"], input=f"{source}\nconsole.log(JSON.stringify({code}));", capture_output=True, text=True, check=True).stdout)


@pytest.fixture(scope="module")
def rows():
    fields = json.loads(re.search(r"const FIELDS = (\[.*?\]);", SCRIPT)[1])
    return {row[0]: dict(zip(fields, row, strict=True)) for row in view.summary()}


def test_style_is_part_of_the_script():
    assert "/* pay.css */" not in view.script() and ".duel" in view.script() and "--bar-full" in view.script()


def test_older_page_hands_over_all_that_the_new_one_uses():
    given = re.search(r"tools: \{(.*?)\} \}\)", (view.ROOT / "visitor_tools" / "boss_years.js").read_text())[1]
    used = re.search(r"const \{([^}]*)\} = tools;", SCRIPT)[1]
    assert {name.split(":")[0].strip() for name in used.split(",")} == {name.strip() for name in given.split(",")}


def test_rows_hold_what_the_companies_hold(rows):
    companies = view.load()["companies"]
    assert len(rows) == len(companies)
    for ticker, row in rows.items():
        one = companies[ticker]
        assert row["pay"] == pytest.approx(view.promised(one), abs=0.01) and [row["became"], row["rivals"]] == (one["five"] or [None, None]), ticker
        assert (row["bosses"] == 1) or not row["boss"], ticker  # a name stands only beside pay that one boss got
    assert [rows[ticker]["bosses"] for ticker in ("PFE", "LLY", "NKE", "GE")] == [1, 1, 2, 1]


def test_pairs_show_what_the_page_says(rows):
    found = view.pairs()
    assert len(found) >= 3
    for lost, won, _ in found:
        assert abs(rows[lost]["pay"] / rows[won]["pay"] - 1) <= view.ALIKE and rows[lost]["became"] < 100 and rows[won]["became"] >= view.DOUBLED


def test_lines_end_at_what_100_dollars_became():
    lines = {ticker: one for ticker, one in view.load()["companies"].items() if one.get("line")}
    assert len(lines) > 1400
    for ticker, one in lines.items():
        assert len(one["line"]) == len(one["years"]) == 5 and one["line"][-1][0] == pytest.approx(one["five"][0], abs=0.03), ticker


def test_goals_become_bars_only_with_one_unit():
    goal = lambda last, target, result: json.dumps({"last": last, "target": target, "result": result})  # noqa: E731
    assert _run(f"three({goal('$18.0 billion', '$16.4 billion', '$19.3 billion')})") == [18, 16.4, 19.3]
    assert _run(f"three({goal('14.9%', '10%', '10%')})") == [14.9, 10, 10]
    assert _run(f"three({goal('$33.01', '12% above last year', '$38.90')})") is None
    assert _run(f"three({goal('$900 million', '$1.1 billion', '$1.2 billion')})") is None


@pytest.mark.parametrize("became, rivals, color, said", [
    (86, 187, "dn", "Shareholders lost, rivals gained."), (36, 48, "dn", "Shareholders lost, rivals lost less."), (80, 60, "dn", "Shareholders lost, rivals lost more."), (234, 280, "am", "Shareholders gained, rivals gained more."),
    (671, 154, "up", "Shareholders gained more than at rivals."), (142, None, "no", "Shareholders gained."), (120, 90, "up", "Shareholders gained, rivals lost."),
])
def test_color_and_sentence_fit_the_figures(became, rivals, color, said):
    gap = None if rivals is None else became - rivals
    one = json.dumps({"became": became, "rivals": rivals, "gap": gap, "less": gap is not None and gap < 0})
    assert _run(f"[tone({one}), inShort({one})]") == [color, said]


def test_goals_reach_the_page():
    found = rules.every(pd.Timestamp("2026-12-31"))
    read = boss_pay_view.as_figures(found)
    json.dumps(read, allow_nan=False)
    pfizer = read["companies"]["PFE"]
    assert pfizer["bonus"] == 150 and [goal[6] for goal in pfizer["goals"]] == ["Lower"] * 3 and "lower" in pfizer["is"]
    assert len(read["companies"]) == len(found)
