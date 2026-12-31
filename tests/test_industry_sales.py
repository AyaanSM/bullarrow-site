"""Industry Sales, the parts that follow the newest reports: who counts, which quarter is the page's own, and what is said about each company."""

import json
import re
import subprocess
from pathlib import Path

import pandas as pd
import pytest

import company_signs as signs
import industry_sales as sales

ROOT = Path(__file__).resolve().parents[1]


def quarter(ticker, end, sold, profit=None, filed=None, kind="quarter"):
    return {"ticker": ticker, "kind": kind, "end": end, "firstFiled": filed or f"{pd.Timestamp(end) + pd.Timedelta(days=35):%Y-%m-%d}", "sales": sold * 1e6, "operatingIncome": None if profit is None else profit * 1e6}


def two(ticker, sold, before, end="2026-09-30", profit=None, profit_before=None, **more):
    """A quarter and the same one a year before."""
    return [quarter(ticker, f"{pd.Timestamp(end) - pd.DateOffset(years=1):%Y-%m-%d}", before, profit_before), quarter(ticker, end, sold, profit, **more)]


ROWS = pd.DataFrame([
    *two("UP", 150, 100, profit=30, profit_before=10), *two("DOWN", 90, 100, profit=9, profit_before=20), *two("SMALL", 60, 20), *two("BANK", 200, 100),
    *two("OTHER", 110, 100), *two("UP", 180, 100, end="2026-12-27"), quarter("UP", "2026-12-31", 999, kind="year"),
])
INDUSTRIES = {"UP": "Chips", "DOWN": "Chips", "SMALL": "Chips", "OTHER": sales.OTHERS}


@pytest.fixture(scope="module")
def made():
    return sales.put_together(ROWS, INDUSTRIES, {"UP": "Up Inc"})


def test_banks_and_small_companies_are_left_out(made):
    assert {row[0] for row in made["companies"]} == {"UP", "DOWN", "OTHER"}


def test_growth_margin_and_part_of_the_industry(made):
    up = next(row for row in made["companies"] if row[0] == "UP")
    assert up[1] == "Up Inc" and up[3:9] == [150, 50, 20, 10, 62.5, 12.5]  # 150 of 240 now, 100 of 200 then
    assert sum(row[8] for row in made["companies"] if row[2] == 0) == pytest.approx(0)


def test_the_newest_reports_of_thirty_days_are_shown_with_their_own_quarter(made):
    assert (made["quarter"], made["next"], made["came"], made["since"], made["until"]) == ("2026Q3", "2026Q4", 1, "2027-01-01", "2027-01-31")
    assert [row[0] for row in made["fresh"]] == ["UP"] and made["fresh"][0][3:] == ["2026-12-27", "2027-01-31", 180, 80, 50]


def test_a_quarter_counts_for_the_months_it_is_mostly_in():
    found = sales.growth_table(pd.DataFrame([*two("UP", 2, 1), *two("A", 60, 50, end="2026-10-31"), *two("B", 60, 50, end="2026-11-30")]), {"A": "x", "B": "x", "UP": "x"})
    assert dict(zip(found["ticker"], found["quarter"].astype(str))) == {"A": "2026Q3", "B": "2026Q4"}


def test_few_companies_have_no_typical_margin(made):
    assert made["industries"][0]["known"] == 2 and made["industries"][0]["margin"] is None


def test_the_newest_quarter_is_counted_from_the_listed_and_a_new_one_comes_in():
    held = {"n": [2, 9], "grew": [1, 9], "middle": [3.0, 9.0]}
    found = {"quarters": ["2026Q1", "2026Q2"], "prices": [3.0, 3.0], "all": held | {"real": [1, 9]}, "others": held, "industries": {"Chips": held | {"named": []}}}
    longer = sales.longer(found, ROWS, INDUSTRIES)
    assert longer["quarters"] == ["2026Q1", "2026Q2", "2026Q3"] and longer["all"]["n"] == [2, 0, 3] and longer["all"]["real"] == [1, 0, None]
    assert longer["industries"]["Chips"] == {"n": [2, 0, 2], "grew": [1, 0, 1], "middle": [3.0, 0.0, 20.0], "named": [["UP", 150.0, 100.0], ["DOWN", 90.0, 100.0]]}
    same = sales.longer(found | {"quarters": ["2026Q2", "2026Q3"]}, ROWS, INDUSTRIES)
    assert same["quarters"] == ["2026Q2", "2026Q3"] and same["all"]["n"] == [2, 3] and same["all"]["real"] == [1, 2]


def test_every_company_has_a_known_industry():
    listed = pd.read_csv(ROOT / "data" / "company_industries.csv", keep_default_na=False)
    assert not listed["ticker"].duplicated().any() and set(listed["industry"]) == {*signs.table()["industries"], sales.OTHERS}


def test_every_tab_is_drawn(made):
    """The script is run on a small file, with just enough of a page around it."""
    many = [["T%02d" % at, "Company %d" % at, at % 2, 100 + at, at - 6.0, 10.0, 9.0 + at / 9, 5.0, at / 10 - .6, 2.0, "2026-10-25"] for at in range(24)]
    of = lambda name, moved: {"name": name, "n": 12, "grew": 6, "typical": 2.0, "known": 12, "wider": 5, "margin": 9.0, "moved": moved}
    sent = {"quarter": "2026Q3", "next": "2026Q4", "until": "2026-12-23", "since": "2026-11-23", "came": 3, "industries": [of("Chips", 1.5), of("Stores", -.5), of(sales.OTHERS, 0.0)], "companies": many, "fresh": [["T01", "Company 1", 0, "2026-10-31", "2026-12-02", 101.0, 4.0, 3.0]],
        "heat": {"quarters": ["2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"], "all": [50, 50, 60, 70, 80], "rows": {"Chips": [30, None, 5, 50, 95], "Stores": [50, 50, 50, 50, 50]}}, "get": ""}
    script = (ROOT / "visitor_tools" / "industries.js").read_text().replace("export default function", "function start") + f"""
globalThis.innerWidth = 1280;
globalThis.localStorage = {{ getItem: (name) => (name.endsWith("portfolio") ? '{{"lots":[{{"ticker":"T03"}}]}}' : null) }};
const data = prepared({json.dumps(sent)}), pages = {{ first: overview(data) + strip(data), reported: reported(data), profit: profit(data), companies: companies(data, {{ industry: "Stores" }}), mine: companies(data, {{ ticker: "T03" }}), history: history(data), none: reported({{ ...data, fresh: [] }}) }};
globalThis.innerWidth = 390;
pages.phone = profit(data);
console.log(JSON.stringify(Object.fromEntries(Object.entries(pages).map(([name, page]) => [name, page.html ?? page]))));"""
    done = subprocess.run(["node", "--input-type=module"], input=script, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-800:]
    pages = json.loads(done.stdout)
    assert "100% of the 1 Newest Reports" in pages["reported"] and "Nobody Reported" in pages["none"]
    assert "Stores: Selling More, Keeping Less" in pages["profit"] and "Company 3" in pages["mine"] and "newer, to Oct 31: +4%" in pages["companies"] + pages["mine"] and "1 of Your 1 Stock " in pages["first"] and "30% → 95%" in pages["first"] and "most should by Feb 16" in pages["first"]
    assert "Selling More, Keeping Less: 1" in pages["phone"] and "in-map" not in pages["phone"] and "in-map" in pages["profit"]
    for name, page in pages.items():
        assert not re.search(r"undefined|NaN|null|[Yy]ou should|\bbuy\b", page), name
