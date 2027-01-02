"""The Strategies page: its figures, its lists for people with an account, and a few sums of its script."""

import json
import shutil
import subprocess

import pandas as pd
import pytest

import backtest_view
import basket_view
import strategy_test
import strategy_tool
from settings import PRESETS, STRATEGY_BUYS

PICKS = {pd.Timestamp("2026-09-30"): list("ABCDEF"), pd.Timestamp("2026-12-31"): list("GABHCD")}


def record():
    days = pd.bdate_range("2023-12-29", "2026-12-31")
    rise = lambda a_day, fall=1.0: pd.Series([(1 + a_day) ** at * (fall if 300 <= at < 400 else 1) for at in range(len(days))], days)
    row = {"cagr": .2, "tStatVsSPY": 1.0, "last1": .2, "last3": .2, "last5": .2, "last10": .2, **dict.fromkeys(strategy_test.CHECKS, True), next(iter(strategy_test.CHECKS)): False}
    return {"decade": pd.DataFrame({"One": rise(.001, .5), "SPY": rise(.0005), "QQQ": rise(.0006), "DIA": rise(.0002)}), "holdings": {"One": PICKS},
            "metrics": pd.DataFrame({"One": row, "SPY": row}).T}


def made(live=None):
    markets = pd.DataFrame({f"last{years}": {"SPY": .1, "QQQ": .1} for years in strategy_test.LAST_YEARS})
    found = strategy_tool.page_file(record(), markets, ["One"], {"One": "words"}, {"One": "it buys"}, str, str, lambda row, market: dict.fromkeys(strategy_test.CHECKS, "said"), len, str.lower, {}, 4, live)
    return json.loads(json.dumps(found, allow_nan=False))


def test_figures_of_a_strategy():
    found = made()
    one = found["each"]["One"]
    assert found["lines"]["One"][0] == strategy_tool.AMOUNT and one["end"] == found["lines"]["One"][-1] and len(found["days"]) == len(found["lines"]["SPY"])
    assert found["years"] == [2024, 2025, 2026] and len(one["years"]) == 3 and one["ok"] == [False, True, True, True, True]
    assert one["fall"]["share"] == pytest.approx(-.5, abs=.01) and one["fall"]["top"] < one["fall"]["low"] < one["fall"]["back"]
    assert all(won <= starts for won, starts in one["often"]) and not one["sure"] and found["live"] is None


def test_only_the_first_stocks_are_open_to_all():
    found, lists = made(), strategy_tool.lists(record(), ["One"], str.lower)
    one = found["each"]["One"]
    assert one["hold"] == list("GABH") and one["count"] == 6 and one["new"] == ["G", "H"] and one["joined"] == 2 and set(found["names"]) == set("GABH")
    assert lists["each"]["One"] == [list("GABHCD"), ["G", "H"], ["E", "F"]] and set(lists["names"]) == set("ABCDEFGH")


def test_live_test_shows_its_newest_day():
    values = pd.DataFrame({"One": [10000, 10100.126], "SPY": [10000, 9900]}, pd.to_datetime(["2027-01-04", "2027-01-05"]))
    assert made(values.iloc[:0])["live"] is None
    assert made(values)["live"] == {"from": "2027-01-04", "day": "2027-01-05", "days": 2, "worth": {"One": 10100.13, "SPY": 9900.0}}


def test_every_strategy_says_what_it_buys_and_every_tab_has_an_address():
    assert set(STRATEGY_BUYS) == set(PRESETS)
    script = basket_view.script()
    assert "strategies.css" not in script.split("\n\n")[1] and all(f'["{tab or "overview"}", "{name}"]' in script for name, tab in backtest_view.NEW_TABS.items())


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_sums_of_the_script(tmp_path):
    whole = basket_view.script()
    (tmp_path / "sums.mjs").write_text(whole[:whole.index("export default")] + """
const each = { a: { ok: [1, 1, 0], end: 900 }, b: { ok: [1, 1, 1], end: 500 }, c: { ok: [1, 1, 1], end: 700 } };
console.log(JSON.stringify([best(["a", "b", "c"], each), candles([1, 3, 2, 4, 1], 2), between("2020-02-12", "2020-03-23"), between("2020-02-12", "2020-10-12"), signed(-.184), signed(.001), word("Defensive / Low Beta")]));""")
    found = json.loads(subprocess.run(["node", tmp_path / "sums.mjs"], capture_output=True, text=True, check=True).stdout)
    assert found == [["c", "b", "a"], [[1, 2, 3, 1], [2, 1, 4, 1]], "six weeks", "eight months", "−18%", "0%", "defensive-low-beta"]
