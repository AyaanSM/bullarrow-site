"""The finished Risk Monitor: its figures, and the sums that visitor_tools/risks.js makes of a visitor's own stocks."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import market_risk as risk
import risk_dials as dials
import risk_tool as tool
import risk_tool_view


def table_of(on, bad, change=.1, key="trend"):
    days = pd.date_range("1990-01-31", periods=len(on), freq="ME")
    return pd.DataFrame({"day": days, key: pd.array(on, "Int64"), "fall": pd.array(bad, "Int64"), "change": change})


def test_each_occasion_says_what_came_after_it():
    table = table_of([0, 1, 1, 0, 1, 1], [0, 0, 1, 0, 1, None])
    table.loc[5, "change"] = np.nan
    assert tool.occasions(table, "trend") == [["1990-02", 0, 1, .1], ["1990-05", 1, 1, .1]]
    assert tool.occasions(table_of([0, 1], [0, None]), "trend")[0][1] is None


def test_in_time_is_before_the_index_was_down_a_fifth():
    table = table_of([0, 0, 1, 1], [0] * 4)
    assert tool.in_time(table, ["trend"], ("1990-02-10", "1990-05-01"), "1990-04-05")
    assert not tool.in_time(table, ["trend"], ("1990-02-10", "1990-05-01"), "1990-03-20")


def test_a_week_ago_needs_a_day_that_is_neither_too_new_nor_too_old():
    now = lambda *days: {"when": {"closes": "2027-01-15"}, "past": {day: ["trend"] for day in days}}  # noqa: E731
    assert tool.a_week_ago(now("2027-01-08", "2027-01-14")) == ["trend"]
    assert tool.a_week_ago(now("2027-01-14")) is None and tool.a_week_ago(now("2026-12-20")) is None and tool.a_week_ago({"when": {"closes": "2027-01-15"}}) is None


def test_the_week_counts_each_company_once_and_names_the_largest():
    warnings = pd.DataFrame({"ticker": ["A", "A", "B", "C", "D"], "filed": ["2026-12-30", "2026-12-31", "2026-12-26", "2026-12-20", "2026-12-31"], "sign": ["debt", "listing_price", "listing_late", "debt", "layoffs"]})
    assert tool.this_week(warnings, {"A": 1, "B": 5}, "2026-12-31") == (2, 1, [["B", "listing_late"], ["A", "debt"]])


def test_small_industries_are_left_out():
    stocks = pd.DataFrame({"ticker": [f"T{at}" for at in range(75)], "sector": ["Energy"] * 30 + ["Utilities"] * 40 + ["Materials"] * 5})
    assert tool.by_industry(["T1", "T70", "T40", "GONE"], stocks, set(stocks["ticker"])) == [["Energy", 1, 30], ["Utilities", 1, 40]]


def test_every_light_has_words_for_either_way():
    for sign in (1, -1):
        now = {"figures": {key: sign * .02 if key in ("trend", "rough", "runup", "output") else sign * .6 for key in risk.SIGNS}, "level": {"y1": 4.7, "y10": 5.1, "jobs": 4.0, "late": 1.4}}
        assert all(tool.light_text(key, now).endswith(".") for key in risk.SIGNS)


def test_known_file_looks_inside_funds_and_says_what_was_not_traded():
    stocks = pd.DataFrame({"ticker": ["A", "NEW"], "company": ["Alpha Inc.", "New Corp"], "sector": ["Energy", "Unknown"]})
    crashes = pd.DataFrame({"ticker": ["A", "F"], "2008": [-.5, np.nan], "2020": [-.3, -.2], "2022": [.1, -.1]})
    funds = pd.DataFrame({"name": ["Fund"], "stockShare": [.9], "Energy": [.25], "Utilities": [.25]}, index=["F"])
    found = tool.known_file(stocks, crashes, funds, str)
    assert found["stocks"] == {"A": ["Alpha Inc.", "Energy", [-.5, -.3, .1]], "NEW": ["New Corp", None, [None] * 3]}
    assert found["funds"] == {"F": ["Fund", {"Energy": .45, "Utilities": .45}, [None, -.2, -.1]]}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    if not shutil.which("node"):
        pytest.skip("needs Node")
    whole, file = risk_tool_view.script(), tmp_path_factory.mktemp("risks") / "sums.mjs"

    def run(code):
        file.write_text(whole[:whole.index("export default")] + f"\nconsole.log(JSON.stringify({code}));")
        return json.loads(subprocess.run(["node", file], capture_output=True, text=True, check=True).stdout)
    return run


def test_words_of_the_script(run):
    assert run('[monthAfter("2026-11", 2), monthAfter("2026-01", -1), between("2020-02-19", "2020-08-18"), between("2007-10-09", "2013-03-28"), listed(["a", "b", "c"]), fell(-.204)]') == ["2027-01", "2025-12", "6 months", "5.5 years", "a, b and c", "−20%"]
    assert run('[[0, 0], [1, 1], [0, 1], [null, 0]].map(([bad, any]) => kindOf(["1990-05", bad, any], []))') == ["false", "hit", "early", "open"]
    assert run('[kindOf(["1990-05", 0, 1], [["1990-04", "1990-06"]]), kindOf(["1990-08", 0, 0], [["1990-04", "1990-06"]]), kindOf(["1990-09", 0, 0], [["1990-04", "1990-06"]])]') == ["under", "over", "false"]
    assert run('[yearsTitle([[2023, 100, 10], [2024, 100, 7], [2025, 100, 5]]), yearsTitle([[2023, 100, 10], [2024, 100, 7], [2025, 100, 8]]), yearsTitle([[2024, 100, 7], [2025, 100, 9]])]') == ["Half as Many as in 2023", "More Than in 2024", "The Most in Two Years"]


def test_needle_stands_where_the_python_page_would_put_it(run):
    ratios = [.1, .5, .8, .858, 1, 1.25, 1.6, 3]
    assert run(f"{ratios}.map((ratio) => placeOf(ratio, .8, 1.25))") == pytest.approx([dials.place_of(ratio, 1, .4, 2, .8, 1.25) for ratio in ratios])


def test_pairs_are_those_of_python(run):
    rng = np.random.default_rng(3)
    prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, .01, (120, 3)) + rng.normal(0, .01, (120, 1)), axis=0), columns=list("ABC"))
    prices.loc[:20, "C"] = np.nan  # listed later
    closes = {name: prices[name].dropna().tolist() for name in prices}
    assert run(f"closest({json.dumps(closes)})") == tool.closest_pairs(prices, list("ABC"))


def test_own_stocks_add_up(run):
    own = {"lots": [["A", 10], ["A", 10], ["F", 5], ["NEW", 1], ["HOME", 1, {"price": 1000, "name": "House", "kind": "Real Estate"}], ["SAVED", 1, {"price": 500, "name": "Savings", "kind": "Cash"}]], "prices": {"A": 50, "F": 100, "NEW": 500},
           "stocks": {"A": ["Alpha", "Energy", [-.5, -.5, -.5]], "NEW": ["New", None, [None, None, None]]}, "funds": {"F": ["Fund", {"Energy": .5, "Utilities": .4}, [-.2, -.2, -.2]]}}
    found = run(f'measure({json.dumps(own)}, {{"2008": ["", "", -.4], "2020": ["", "", -.4], "2022": ["", "", -.4]}}, new Set(["A"]))')
    assert found["total"] == 3500 and found["count"] == 5 and found["worth"] == 2500
    assert found["sector"] == ["Energy", pytest.approx(1250 / 3500)] and found["largest"][0]["name"] == "Alpha" and found["largest"][1] == pytest.approx(1000 / 3500)
    assert [one["name"] for one in found["warned"]] == ["Alpha"] and [one["name"] for one in found["out"]] == ["House"]  # no past price, so it is named and not counted
    assert found["crash"]["2008"]["change"] == pytest.approx((-500 - 100 - 200 + 0) / 2500) and [row["name"] for row in found["crash"]["2008"]["rows"] if row["guessed"]] == ["New"]
    assert found["ratio"] == pytest.approx(.32 / .4)


def test_only_the_open_portfolio_counts(run):
    kept = {"lots": [{"ticker": "A"}, {"ticker": "B", "in": 1}], "names": ["One", "Two"], "open": 1}
    assert run(f"[openLots({json.dumps(kept)}), openLots({json.dumps(kept | {'open': 'all'})}).length, openLots(null)]") == [[{"ticker": "B", "in": 1}], 2, []]
