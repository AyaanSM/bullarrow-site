"""The check-up of funds and portfolios: the private file, and how the page counts, held against the same sums made in Python."""

import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pytest

import build_fund_check
import fetch_fund_past
import fund_check
import fund_report

ROOT = Path(__file__).resolve().parents[1]
MATH = (ROOT / "fast_site/check_up_math.js").read_text(encoding="utf-8").split("String.raw`")[1].rsplit("`;", 1)[0]
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="needs Node")


@pytest.fixture(scope="module")
def packed():
    return fund_check.unpack(fund_check.pack(json.loads((ROOT / "data/fund_reports.json").read_text(encoding="utf-8")), *build_fund_check.tables()))


@pytest.fixture(scope="module")
def known(packed):
    """What the Worker answers for these names (check_up.js)."""
    head, funds = packed
    names = ["VOO", "FCNTX", "QQQ", "VXUS", "BND", "GLD"]
    return {"funds": {name: funds[name] for name in names}, "stocks": {name: head["stocks"][name] for name in ("NVDA", "AAPL", "KO")}, "renamed": {}, "unknown": [], "cheap": {"VOO": funds["VOO"]["fee"]},
            "names": {number: head["companies"][number] for name in names for number in funds[name]["held"][::2]}}


def run(code, *data):
    done = subprocess.run(["node", "--input-type=module", "-e", f"{MATH}\nconst data = JSON.parse(await new Response(process.stdin).text());\n{code}"], input=json.dumps(data), capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def test_the_page_can_hold_the_text():
    for name in ("check_up_page.js", "check_up_math.js"):
        inside = (ROOT / "fast_site" / name).read_text(encoding="utf-8").split("String.raw`")[1].rsplit("`;", 1)[0]
        assert "`" not in inside and "${" not in inside
    page = (ROOT / "fast_site/check_up_page.js").read_text(encoding="utf-8")
    assert not re.search(r"innerHTML|insertAdjacentHTML|document\.write|style=\"", page)  # names are text, and the page allows no styles in tags


def test_every_fund_comes_back_from_the_file(packed):
    head, funds = packed
    assert len(funds) == len(head["funds"]) > 1000 and head["funds"].keys() == funds.keys()
    for ticker, fund in funds.items():
        assert fund["fee"] is None or 0 <= fund["fee"] < .15, ticker
        assert all(share > 0 for share in fund["held"][1::2]) and len(head["companies"]) > max(fund["held"][::2], default=0), ticker
        assert not fund["like"] or fund["like"][0] in funds and funds[fund["like"][0]]["fee"] <= fund_check.CHEAP < fund["fee"], ticker
        assert "growth" not in fund or len(fund["growth"]) <= fund_check.MONTHS + 1 and fund["growth"][0] == 10_000, ticker
    assert head["symbols"]["RGAFX"] == "AGTHX" and head["stocks"]["LLY"][0] == "Eli Lilly"


def test_with_every_company_the_file_holds_all_of_them():
    result = json.loads((ROOT / "data/fund_reports.json").read_text(encoding="utf-8"))
    series = result["funds"]["VOO"]["series"]
    _, funds = fund_check.unpack(fund_check.pack(result, *build_fund_check.tables(), held={series: {5: .6, 7: .4}}))
    assert funds["VOO"]["held"] == [5, .6, 7, .4]


HOLDINGS = {"VOO": 30000, "FCNTX": 22000, "QQQ": 14000, "VXUS": 9000, "BND": 9000, "NVDA": 7000, "AAPL": 5000, "KO": 4000}


@needs_node
def test_the_companies_behind_a_portfolio(known):
    found = run("console.log(JSON.stringify(companiesOf(data[0], data[1])))", [{"ticker": ticker, "value": value} for ticker, value in HOLDINGS.items()], known)
    shares = defaultdict(float)
    for ticker, value in HOLDINGS.items():
        fund = known["funds"].get(ticker)
        for number, share in zip(fund["held"][::2], fund["held"][1::2]) if fund else [(None, 1)]:
            name = known["names"][number] if fund else [None, ticker]
            shares[{"GOOG": "GOOGL"}.get(name[1], name[1]) if len(name) > 1 else f"#{number}"] += value / 1000 * share  # percent, as all of it is 100,000
    assert {one["key"]: round(one["share"] * 100, 6) for one in found if one["ticker"] in ("NVDA", "AAPL", "GOOGL", "MSFT", "KO")} == {key: round(shares[key], 6) for key in ("NVDA", "AAPL", "GOOGL", "MSFT", "KO")}
    assert all(abs(one["share"] - one["direct"] - sum(part for _, part in one["through"])) < 1e-9 for one in found)
    assert [one["share"] for one in found] == sorted((one["share"] for one in found), reverse=True)


@needs_node
def test_costs_are_those_of_the_page_with_funds(known):
    found = run("console.log(JSON.stringify(costsOf(data[0], data[1])))", [{"ticker": ticker, "value": value} for ticker, value in HOLDINGS.items()] + [{"ticker": "GLD", "value": 1000}], known)
    for row in found["rows"]:
        assert row["long"] == pytest.approx(fund_report.cost(row["fee"], amount=row["value"])) and row["year"] == pytest.approx(row["fee"] * row["value"])
    contra = next(row for row in found["rows"] if row["ticker"] == "FCNTX")
    share, base = contra["like"]["share"], known["funds"]["VOO"]["fee"]
    assert share * base + (1 - share) * contra["like"]["rest"] == pytest.approx(contra["fee"])  # both parts together cost the fee
    assert found["fee"] == pytest.approx(sum(row["year"] for row in found["rows"]) / 85_000)
    # another share class of the same fund has a fee of its own
    known["funds"]["VOO"]["classes"]["VFIAX"] = .0004
    assert run("console.log(costsOf(data[0], data[1]).rows[0].fee)", [{"ticker": "VOO", "asked": "VFIAX", "value": 1}], known) == .0004


@needs_node
def test_funds_have_in_common_what_the_page_with_funds_says(known):
    found = run("console.log(JSON.stringify(overlapsOf(data[0], data[1])))", [{"ticker": ticker, "value": 1} for ticker in ("VOO", "QQQ", "FCNTX", "BND")], known)
    held = {ticker: pd.Series(fund["held"][1::2], fund["held"][::2]) for ticker, fund in known["funds"].items()}
    assert found["funds"] == ["VOO", "QQQ", "FCNTX"]  # not the one with bonds
    for one, other, share in found["pairs"]:
        assert share == pytest.approx(fund_report.same(held[one], held[other])[0])


@needs_node
def test_kinds_sectors_and_countries_add_up(known):
    known["funds"]["VXUS"]["countries"] = {"Japan": .6, "India": .3}
    found = run("console.log(JSON.stringify(placesOf(data[0], data[1])))", [{"ticker": "VXUS", "value": 50}, {"ticker": "BND", "value": 20}, {"ticker": "GLD", "value": 10}, {"ticker": "KO", "value": 10}, {"ticker": "Shed", "value": 10, "own": True, "kind": "Real Estate"}], known)
    kinds = dict(found["kinds"])
    assert sum(kinds.values()) == pytest.approx(1, abs=.003) and kinds["Gold"] == pytest.approx(.1) and kinds["Property"] == pytest.approx(.1)
    assert sum(share for _, share in found["countries"]) == pytest.approx(1)
    assert found["inStocks"] == kinds["Stocks"] and found["unknown"]["countries"] == pytest.approx(.1 * found["inStocks"] / found["inStocks"] * (found["inStocks"] - .1) / found["inStocks"], abs=.002)


@needs_node
def test_how_far_it_fell(known):
    """Against pandas: the shares are set back each month."""
    parts = {"VOO": .6, "BND": .4}
    found = run("""
        const months = Object.fromEntries(["VOO", "BND"].map((name) => [name, returnsOf(data[0].funds[name].through, data[0].funds[name].growth)]));
        console.log(JSON.stringify([pastOf([{ ticker: "VOO", value: 60 }, { ticker: "BND", value: 40 }], months, months.VOO), pastOf([{ ticker: "VOO", value: 60 }, { ticker: "NEW", value: 40 }], months, months.VOO), worstFall([1, 2, 1, 3, 2.9])]));""", known)
    returns = pd.DataFrame({ticker: pd.Series(known["funds"][ticker]["growth"]).pct_change().iloc[1:] for ticker in parts})
    line = pd.concat([pd.Series([1.0]), (1 + (returns * pd.Series(parts)).sum(axis=1)).cumprod()], ignore_index=True)
    fall = line / line.cummax() - 1
    assert found[0]["line"] == pytest.approx(list(line)) and found[0]["worst"]["share"] == pytest.approx(fall.min()) and found[0]["worst"]["to"] == fall.idxmin()
    assert found[1] == {"covered": .6, "left": ["NEW"], "line": None}  # too little of it has a past
    assert found[2] == {"share": -.5, "from": 1, "to": 2}


@needs_node
def test_what_somebody_typed():
    found = run("console.log(JSON.stringify([readTyped(data[0]), readTyped(data[1])]))", "voo 40,000\nFCNTX: $20,000.50\nbrk.b 5%\n\nhello", "VOO 1,000, NVDA 5000; VOO 1")
    assert found[0] == {"holdings": [{"ticker": "VOO", "value": 40000}, {"ticker": "FCNTX", "value": 20000.5}, {"ticker": "BRK-B", "value": 5}], "wrong": ["hello"]}
    assert found[1] == {"holdings": [{"ticker": "VOO", "value": 1001}, {"ticker": "NVDA", "value": 5000}], "wrong": []}


@needs_node
def test_saved_portfolios_are_valued_with_todays_prices():
    lots = [{"ticker": "KO", "shares": 2}, {"ticker": "KO", "shares": 1}, {"ticker": "OLD", "shares": 5}, {"ticker": "KO", "shares": 3, "name": "My Own", "price": 10, "kind": "Cash"}]
    assert run("console.log(JSON.stringify(valued(data[0], data[1])))", lots, {"KO": 70}) == {"holdings": [{"ticker": "KO", "value": 210}, {"ticker": "KO", "value": 30, "own": True, "name": "My Own", "kind": "Cash"}], "left": ["OLD"]}


@needs_node
def test_groups_of_the_past(known):
    costs = run("const costs = costsOf(data[0], data[1]); console.log(JSON.stringify(groupsOf(costs, data[1], data[2])))", [{"ticker": ticker, "value": 1} for ticker in ("VOO", "FCNTX", "BND")], known, fund_check.PAST)
    assert [group["mine"] for group in costs] == [["VOO"], ["FCNTX"], []]  # bond funds weren't counted
    assert [round(group["shares"]["ahead"] * 100) for group in costs] == [23, 20, 17] and all(sum(group["shares"].values()) == pytest.approx(1) for group in costs)


def test_index_does_not_read_as_ex():
    assert fetch_fund_past.family("MSCI ACWI Index") == "MSCI ACWI"
    assert fetch_fund_past.family("MSCI ACWI ex USA Index") == "MSCI ACWI ex USA"
