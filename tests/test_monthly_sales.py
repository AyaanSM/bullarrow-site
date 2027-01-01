"""Official monthly sales: how the Census Bureau's files are read, what is refused, and what is said about a quarter that isn't over."""

from pathlib import Path

import pandas as pd
import pytest

import monthly_sales as monthly

ROOT = Path(__file__).resolve().parents[1]
FILE = """CATEGORIES
cat_idx,cat_code,cat_desc,cat_indent
1,722,"722: Food Services, Drinking Places",0
2,44000,"44000: Retail Trade",0


DATA TYPES
dt_idx,dt_code,dt_desc,dt_unit
1,SM,"Sales - Monthly",MLN$
2,MPCSM,"Sales - Monthly Percent Change",PCT


TIME PERIODS
per_idx,per_name
1,Dec-2009
2,Oct-2026
3,Nov-2026


NOTES
"NA = Not available."


DATA UPDATED ON
Wednesday, 16-Dec-26 07:30:39 EST


DATA
per_idx,cat_idx,dt_idx,et_idx,geo_idx,is_adj,val
1,1,1,0,1,1,900
2,1,1,0,1,1,1000
2,1,1,0,1,0,1111
2,1,2,0,1,1,0.5
2,1,0,1,1,1,0.9
2,2,1,0,1,1,5000
3,1,1,0,1,1,(S)
"""


def test_only_adjusted_sales_of_our_kinds_are_read():
    assert monthly.read(FILE.replace("\n", "\r\n")) == ({"722": {"2026-10": 1000.0}}, "2026-12-16")


def test_the_survey_that_was_renewed_last_counts():
    table, days = monthly.together({"M3": ({"33S": {"2026-10": 10, "2026-11": 12}}, "2027-01-05"), "M3ADV": ({"33S": {"2026-10": 9, "2026-11": 11}}, "2026-12-23")})
    assert table["33S"].tolist() == [10, 12] and days == {"factories": "2027-01-05"}


@pytest.fixture(scope="module")
def kept():
    return monthly.load(ROOT / "data" / "monthly_sales.csv")


def test_a_broken_file_is_refused(kept):
    table, _ = kept
    hole = table.copy()
    hole.loc["2020-05", "722"] = None
    assert monthly.problems(table, table) == [] and monthly.problems(table.drop(columns="722")) == ["722 is missing"]
    assert monthly.problems(hole) == ["722 has holes"] and "fewer months" in monthly.problems(table.iloc[:-1], table)[0] and "changed by 50%" in monthly.problems(table.assign(**{"722": table["722"] * 1.5}), table)[0]


def test_growth_needs_every_month():
    sales = pd.Series({"2025-10": 100, "2025-11": 100, "2026-10": 110})
    assert monthly.growth(sales, ["2026-10"]) == pytest.approx(10) and monthly.growth(sales, ["2026-10", "2026-11"]) is None and monthly.growth(sales, []) is None


def test_a_quarter_so_far(kept):
    """Restaurants of October and November 2026, against the Bureau's own words: retail and food services together were up 6.2 percent in November from a year before."""
    table, days = kept
    table = table[table.index <= "2026-11"]
    middles = {"quarters": ["2026Q3"], "industries": {name: {"middle": [1.0]} for name in monthly.INDUSTRIES}}
    told = monthly.so_far(table, days, "2026Q4", middles)
    rows = {row[0]: row for row in told["industries"]}
    assert len(rows) == len(monthly.INDUSTRIES) and len(rows["Restaurants"][3]) == 2 and len(rows["Wholesale"][3]) == 1 and rows["Stores"][5] is None
    everything = table[[*monthly.STORES.values(), "453", "722"]].sum(axis=1)
    assert monthly.growth(everything, ["2026-11"]) == pytest.approx(6.2, abs=0.1)
    assert monthly.so_far(table, days, "2027Q1", middles)["industries"] == []
