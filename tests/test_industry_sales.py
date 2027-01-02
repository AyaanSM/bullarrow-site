"""Industry Sales, the parts that follow the newest reports: who counts, which quarter is the page's own, and what is said about each company."""

import json
import re
import subprocess
from pathlib import Path

import pandas as pd
import pytest

import company_signs as signs
import company_signs_view as view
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
    assert longer["quarters"] == ["2026Q1", "2026Q2", "2026Q3"] and longer["all"]["n"] == [0, 0, 3] and longer["all"]["real"] == [0, 0, None]
    assert longer["industries"]["Chips"] == {"n": [0, 0, 2], "grew": [0, 0, 1], "middle": [0.0, 0.0, 20.0], "named": [["UP", 150.0, 100.0], ["DOWN", 90.0, 100.0]]}
    same = sales.longer(found | {"quarters": ["2026Q2", "2026Q3"]}, ROWS, INDUSTRIES)
    assert same["quarters"] == ["2026Q2", "2026Q3"] and same["all"]["n"] == [0, 3] and same["all"]["real"] == [0, 2]
    # Quarters before the last eight stay as they were counted from all companies
    old = found | {"quarters": [str(one) for one in pd.period_range("2024Q3", "2026Q2", freq="Q")], "prices": [3.0] * 8, "all": {"n": [7] * 8, "grew": [6] * 8, "middle": [5.0] * 8}, "others": {"n": [7] * 8, "grew": [6] * 8, "middle": [5.0] * 8}, "industries": {}}
    assert sales.longer(old, ROWS, INDUSTRIES)["all"]["n"] == [7] + [0] * 7 + [3]


def test_who_has_reported_the_next_quarter_is_listed(made):
    assert [(row[0], row[3], row[6], row[7]) for row in made["early"]] == [("UP", "2026-12-27", 80, 50)]


def test_every_company_has_a_known_industry():
    listed = pd.read_csv(ROOT / "data" / "company_industries.csv", keep_default_na=False)
    assert not listed["ticker"].duplicated().any() and set(listed["industry"]) == {*signs.table()["industries"], sales.OTHERS}


def test_every_tab_is_drawn(made):
    """The script is run on a small file, with just enough of a page around it."""
    many = [["T%02d" % at, "Company %d" % at, at % 2, 100 + at, at - 6.0, 10.0, 9.0 + at / 9, 5.0, at / 10 - .6, 2.0, "2026-10-25"] for at in range(24)]
    of = lambda name, moved: {"name": name, "n": 12, "grew": 6, "typical": 2.0, "known": 12, "wider": 5, "margin": 9.0, "moved": moved}
    sent = {"quarter": "2026Q3", "next": "2026Q4", "until": "2026-12-23", "since": "2026-11-23", "came": 3, "industries": [of("Chips", 1.5), of("Stores", -.5), of(sales.OTHERS, 0.0)], "companies": many, "fresh": [["T01", "Company 1", 0, "2026-10-31", "2026-12-02", 101.0, 4.0, 3.0]],
        "heat": {"quarters": ["2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"], "all": [50, 50, 60, 70, 80], "rows": {"Chips": [30, None, 5, 50, 95], "Stores": [50, 50, 50, 50, 50]}, "growth": {"All Companies": [1.0, 2.0, 3.0, 4.0, 5.5], "Chips": [1.0, None, -3.0, 4.0, 5.0], "Stores": [2.0, 2.0, 2.0, 2.0, -16.0]}}, "get": "", "early": [["T01", "Company 1", 0, "2026-11-30", "2026-12-12", 101.0, 4.0, 3.0]],
        "monthly": {"industries": [["Chips", "Chip factories", 3.0, [5.0, 6.0], 5.5, 0], ["Stores", "All stores", 4.0, [3.0], 3.0, 2]], "stores": [["Groceries", 1.0, [2.0, 2.4], 2.2]], "days": {"stores": "2026-12-16", "factories": "2026-12-23", "wholesale": "2026-12-09"}}}
    script = (ROOT / "visitor_tools" / "industries.js").read_text().replace("export default function", "function start") + f"""
globalThis.innerWidth = 1280;
globalThis.localStorage = {{ getItem: (name) => (name.endsWith("portfolio") ? '{{"lots":[{{"ticker":"T03"}}]}}' : null) }};
const data = prepared({json.dumps(sent)}), pages = {{ first: overview(data) + strip(data), own: yours(data), table: sheet(data), next: ahead(data), empty: ahead({{ ...data, early: [], monthly: {{ industries: [], stores: [], days: {{}} }} }}), quarters: quarters(data), reported: reported(data), profit: profit(data), companies: companies(data, {{ industry: "Stores" }}), mine: companies(data, {{ ticker: "T03" }}), history: history(data), none: reported({{ ...data, fresh: [] }}) }};
globalThis.innerWidth = 390;
pages.phone = profit(data);
console.log(JSON.stringify(Object.fromEntries(Object.entries(pages).map(([name, page]) => [name, page.html ?? page]))));"""
    done = subprocess.run(["node", "--input-type=module"], input=script, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-800:]
    pages = json.loads(done.stdout)
    assert "100% of the 1 Newest Reports" in pages["reported"] and "Nobody Reported" in pages["none"]
    assert "Stores: Selling More, Keeping Less" in pages["profit"] and "Company 3" in pages["mine"] and "newer, to Oct 31: +4%" in pages["companies"] + pages["mine"] and "1 of Your 1 Stock " in pages["own"] and "30% → 95%" in pages["first"] and "most should by Feb 16" in pages["first"]
    assert "Selling More, Keeping Less: 1" in pages["phone"] and "in-map" not in pages["phone"] and "in-map" in pages["profit"]
    assert "2026<small>Jul–Sep</small>" in pages["table"] and "2025<small>Jul–Sep</small>" in pages["table"] and "Oct–Dec" not in pages["table"] and ">95%<" in pages["table"]
    assert "As Many Industries Speed Up as Slow Down Since October" in pages["next"] and "+5.5%" in pages["next"] and "+2.5" in pages["next"] and "October only" not in pages["next"] and "Oct only" in pages["next"] and "1 Company Has Reported Oct–Dec 2026 Already" in pages["next"] and "corrects them" in pages["next"] and "Dec 16, 2026" in pages["next"]
    assert "No Official Monthly Sales Yet" in pages["empty"] and "corrects them" not in pages["empty"]
    assert "Chips" in pages["quarters"] and "+1.0" in pages["quarters"] and "−18.0" in pages["quarters"] and "1 Industries" not in pages["quarters"].replace("1 Industries Speed Up, 1 Slow Down", "")
    for name, page in pages.items():
        assert not re.search(r"undefined|NaN|null|[Yy]ou should|\bbuy\b", page), name


def test_a_visitor_sees_which_own_stocks_reported_since_the_last_visit():
    script = (ROOT / "visitor_tools" / "industries.js").read_text().replace("export default function", "function start") + """
const hour = 3600e3, seen = (kept, reports, at) => sinceVisit(kept, reports, at);
const first = seen(null, { A: "", B: "2026-12-01" }, 0), soon = seen(first.next, { A: "2026-12-02", B: "2026-12-01" }, hour / 4);
const later = seen(first.next, { A: "2026-12-02", B: "2026-12-01", C: "2026-12-02" }, hour), again = seen(later.next, { A: "2026-12-02", B: "", C: "2026-12-02" }, hour * 1.2), next = seen(later.next, { A: "2026-12-02", B: "", C: "2026-12-02" }, hour * 3);
console.log(JSON.stringify([first.news, first.last, soon.news, later.news, later.last, again.news, next.news, next.last, seen("broken", { A: "2026-12-02" }, 0).news]));"""
    done = subprocess.run(["node", "--input-type=module", "-"], input=script, capture_output=True, text=True, timeout=60)
    # Nothing on a first visit, half an hour counts as the same one, a stock added since isn't news, and a look again within a visit still shows it
    assert json.loads(done.stdout) == [[], None, [], ["A"], 0, ["A"], [], 3600000, []], done.stderr


def test_every_figure_of_the_new_page_leads_to_its_report():
    start = "https://www.sec.gov/Archives/edgar/data/"
    reports = pd.DataFrame([("UP", "quarterly", "2026-09-30", "2026-11-04", start + "1/up.htm"), ("UP", "annual", "2025-09-30", "2025-11-20", start + "1/year.htm"), ("UP", "release", "2026-12-27", "2027-01-31", start + "1/news.htm"), ("DOWN", "quarterly", "2026-09-30", "2026-11-04", "https://example.com/x")], columns=["ticker", "kind", "period", "filed", "url"])
    found = sales.evidence(ROWS, reports, {"UP", "DOWN"})
    assert set(found) == {"UP", "DOWN"} and [row[:2] for row in found["UP"]] == [["2025-09-30", 100], ["2025-12-27", 100], ["2026-09-30", 150], ["2026-12-27", 180]]
    assert found["UP"][0][2:] == ["1/year.htm", "year", "2025-11-20"] and found["UP"][2][2:] == ["1/up.htm", "quarter", "2026-11-04"]
    assert found["UP"][3][2:] == ["1/news.htm", "news", "2027-01-31"] and len(found["UP"][1]) == 2  # an announcement stands in until the report is filed, but only for its own quarter
    assert all(len(row) == 2 for row in found["DOWN"])  # other addresses are never linked
    companies = [[ticker, ticker, 0, 1, 1, 1, 1, 1, 1, 1, "2026-09-30", 1] for ticker in ("UP", "DOWN", "GONE")]
    assert sales.unproven(companies, found) == ["DOWN", "GONE"]  # so none of them can carry a finding that the page opens with


def test_the_new_page_has_its_styles_and_all_that_it_reads_with():
    script = view.script()
    assert "/* sales.css */" not in script and "--bar-full" in script
    given = re.search(r"^const TOOLS = \{(.*?)\};", (ROOT / "visitor_tools" / "industries.js").read_text(), re.M)[1]
    used = re.search(r"const \{([^}]*)\} = tools", script)[1]
    names = lambda text: {name.split(":")[0].strip() for name in text.split(",")}  # noqa: E731
    assert names(used) <= names(given)
    assert not re.search(r"(?i)\b(?:should (?:buy|sell)|buy now|sell now|safe (?:stock|investment))\b", script)
