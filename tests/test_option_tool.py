"""The new Unusual Options: its figures, and a script that works out the same as option_greeks.py."""

import json
import math
import re
import shutil
import subprocess

import pandas as pd
import pytest

import option_activity as activity
import option_greeks as greeks
import option_tool
import options_view

DAY = "2026-12-28"
NAMES, KNOWN = str, {"AAA"}


def session(**more):
    row = lambda symbol, kind, strike, ends, volume, price: [symbol, symbol[:3], kind, strike, ends, volume, 100, price, 0, None]
    return {
        "day": DAY, "rates": {.25: 4.0, 1: 4.0}, "shares": {"AAA": {"name": "The Acme", "type": "EQUITY", "price": 100.0, "change": 0}, "BBB": {"name": "Beta", "type": "ETF", "price": 50.0, "change": 0}},
        "rows": [row("AAA270115C00110000", "Call", 110.0, "2027-01-15", 6000, 2.0), row("AAA261230C00101000", "Call", 101.0, "2026-12-30", 5000, 1.5), row("BBB270319P00045000", "Put", 45.0, "2027-03-19", 3000, 1.0)], **more}


def closes():
    days = pd.bdate_range("2026-09-01", "2026-12-31")
    return {"AAA": pd.Series([100 + math.sin(at) for at in range(len(days))], days).where(days != pd.Timestamp(DAY), 100.0), "BBB": None}


def made(found=None):
    return json.loads(json.dumps(option_tool.day_file(found or session(), NAMES, KNOWN, closes(), {}, {"AAA": (pd.Timestamp("2027-01-10"), True)}), allow_nan=False))


def test_a_day_has_every_contract_with_what_it_needs():
    book = made(session(linked={"AAA270115C00110000": {"kind": "Call", "strike": 120.0, "volume": 6010, "price": 1.0, "open": 7000, "days": ["2026-12-24"], "before": [5], "others": [6]}}))
    rows = [dict(zip(book["fields"], row, strict=True)) for row in book["rows"]]
    assert [row["ticker"] for row in rows] == ["AAA", "AAA", "BBB"] and rows[0]["linked"] == ["C", 120.0, 6010, 1.0, 7000, ["2026-12-24"], [5], [6]] and rows[1]["linked"] is None
    assert book["shares"]["AAA"] == {"n": "Acme", "f": 0, "k": 1, "h": book["shares"]["AAA"]["h"], "c": 1, "r": ["2027-01-10", 1]} and book["shares"]["AAA"]["h"] > 0
    assert book["shares"]["BBB"]["f"] == 1 and book["shares"]["BBB"]["h"] is None and rows[0]["swing"] > 0


def test_a_split_since_hides_the_chart():
    split = session()
    split["shares"]["AAA"]["price"] = 200.0
    assert made(split)["shares"]["AAA"]["c"] == 0


def test_an_ended_contract_is_worth_what_the_share_made_it_worth():
    its = session(next={"AAA261230C00101000": [.2, "2026-12-29", .01], "AAA270115C00110000": [3.0, "2026-12-31", .02]})
    days = lambda found: option_tool.later_file([found], NAMES, KNOWN, closes())
    found = days(its)
    row = dict(zip(found["fields"], found["days"][DAY][0], strict=True))
    assert found["priced"] == "2026-12-31" and len(found["days"][DAY]) == 1  # one for each stock
    soon = session(next={"AAA261230C00101000": [.2, "2026-12-29", .01]})
    soon["rows"] = soon["rows"][1:2]
    row, share = dict(zip(option_tool.LATER, days(soon)["days"][DAY][0], strict=True)), closes()["AAA"][pd.Timestamp("2026-12-30")]
    assert row["worth"] == pytest.approx(max(share - 101, 0), abs=1e-3) and row["share_end"] == pytest.approx(share, abs=1e-3)
    assert not days(its | {"rebuilt": True})["days"] and not days(its | {"day": "2026-12-23"})["days"]


def test_script_holds_its_look():
    assert "trades.css" not in options_view.script() and "--c-surface" in options_view.script()


def ran(tmp_path, code, given):
    whole = options_view.script()
    (tmp_path / "given.json").write_text(json.dumps(given))
    (tmp_path / "sums.mjs").write_text(whole[:whole.index("export default")] + f'\nimport {{ readFileSync }} from "node:fs";\nconst G = JSON.parse(readFileSync("{tmp_path}/given.json"));\n{code}')
    return json.loads(subprocess.run(["node", tmp_path / "sums.mjs"], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_script_works_out_the_same_as_python(tmp_path):
    cases = [(kind, share, strike, days, swing) for kind in ("Call", "Put") for share, strike in ((100, 110), (100, 95), (20, 30)) for days in (2, 40, 700) for swing in (.3, 1.1)]
    given = [{"calls": kind == "Call", "share": share, "strike": strike, "days": days, "swing": swing, "rate": .04, "payout": .01} for kind, share, strike, days, swing in cases]
    for (kind, share, strike, days, swing), (worth, its) in zip(cases, ran(tmp_path, "console.log(JSON.stringify(G.map((one) => [worth(one, one.share, one.days / 365, one.swing), moves(one)])));", given), strict=True):
        price = greeks.value(kind, share, strike, days / 365, .04, .01, swing)
        assert worth == pytest.approx(price, abs=1e-4)
        if price > .05 and days > 2:
            own = greeks.estimate(kind, share, strike, days, price, .04, .01)
            assert its["delta"] == pytest.approx(own.delta, abs=2e-3) and its["vega"] == pytest.approx(own.vega, abs=2e-3) and its["theta"] == pytest.approx(own.theta, rel=.1, abs=2e-3)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_what_a_pair_can_have_been(tmp_path):
    """The words, the sums and the picture of each reading say the same."""
    def pair(kind, strike, price, other, its, paid, opened=10):
        return {"calls": kind == "C", "strike": strike, "price": price, "volume": 1000, "share": 100, "ends": "2027-02-19", "name": "Acme", "link": {"kind": other, "strike": its, "volume": 1000, "price": paid, "open": opened}}
    given = [pair("C", 310, 6.93, "C", 320, 4.8, 48389), pair("P", 90, 2.0, "P", 100, 5.0), pair("C", 110, 3.0, "P", 90, 2.5), pair("C", 110, 3.0, "C", 120, 3.5)]
    code = "console.log(JSON.stringify(G.map((one) => ways(one).map((way) => ({ ...way, at: [0, one.strike, one.link.strike, 1000].map((share) => Math.round(result(way.legs, share))) })))));"
    spread, puts, both, odd = ran(tmp_path, code, given)
    assert [way["title"] for way in spread] == ["Moved an Old Trade", "Bought $310, Sold $320", "Sold $310, Bought $320", "Bought Both"]
    assert [way["at"] for way in spread[1:3]] == [[-213, -213, 787, 787], [213, 213, -787, -787]] and "$787" in spread[1]["text"] and "$787" in spread[2]["text"] and spread[1]["sum"] == "$213K"
    assert [way["title"] for way in puts] == ["Sold $90, Bought $100", "Bought $90, Sold $100", "Bought Both"] and puts[0]["at"] == [700, 700, -300, -300] and "$700" in puts[0]["text"] and puts[0]["what"] == "paid"
    assert len(both) == 4 and both[0]["at"][1:3] == [-550, -550] and both[1]["at"][1:3] == [550, 550] and odd == []  # a higher strike can't cost more
    assert not any(re.search("NaN|undefined", json.dumps(way)) for way in spread + puts + both)


def test_points_add_up_to_the_most():
    assert sum(map(int, re.search(r"STEPS = \[(.*?)\]", options_view.script())[1].split(","))) == activity.MOST_POINTS


def test_the_finished_page_has_a_list_without_its_script():
    """Search engines and browsers without scripts read it."""
    words = options_view.list_html(DAY, made())
    assert "Options of Dec 28, 2026" in words and '<a href="/stock/AAA">Acme</a></th><td>$110 Call</td><td>Jan 15, 2027</td><td>6,000</td>' in words
    assert words.count("<tr><th>") == 2 and "Beta" not in words  # one of each stock, and no funds
