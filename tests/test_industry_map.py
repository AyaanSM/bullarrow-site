import re

import pandas as pd
import pytest

import industry_map as engine
import industry_map_view as view

TODAY = pd.Timestamp("2026-12-24")
SHOPS, CHIPS, BANKS = "Specialty Retail", "Semiconductors", "Banks - Regional"


def stocks():
    """Twelve companies of each of three industries, of which the first six are large."""
    rows = []
    for industry, sector, month in ((SHOPS, "Consumer Discretionary", -.171), (CHIPS, "Information Technology", .148), (BANKS, "Financials", .004)):
        rows += [{"ticker": f"{industry[:2]}{n}", "company": f"{industry[:2]}<{n}>", "industry": industry, "sector": sector, "marketCap": 1e9 * (n + 1), "strength": 50.0, "large": n < 6,
                  "return1w": 0.0, "return1m": month if n < 6 else 9.0, "return3m": .1, "return6m": .1, "return1y": .1, "overAverage200": .1,
                  "quarterSalesGrowth": .2, "quarterIncomeGrowth": .2, "forwardPE": 10.0} for n in range(12)]
    return pd.DataFrame(rows).set_index("ticker")


TABLE = stocks()
SUMMARY = pd.DataFrame({"status": "checked"}, index=TABLE.index)
FLAGS = pd.DataFrame({"ticker": ["Sp0", "Sp1", "Ba0", "Sp2"], "flag": ["cash_gap", "inventory", "cash_gap", "dilution"], "since": ["2026-12-20", "2026-01-01", "2026-12-20", "2026-12-20"]})
TRADES = pd.DataFrame({"ticker": ["Ba0", "Ba0", "Ba1", "Sp5", "Ba2"], "date": ["2026-12-20", "2026-12-01", "2026-12-20", "2026-12-20", "2026-08-01"], "kind": ["Buy", "Buy", "Sale", "Buy", "Buy"],
                       "insider": list("abcde"), "shares": [1, 2, 3, 4, 5], "price": 2.0, "value": 10.0})


def rows():
    out = engine.industries(TABLE, TABLE[TABLE["large"]], SUMMARY, FLAGS, TRADES, TODAY)
    out["warnings"], out["buying"] = engine.shares(out)
    return out


def test_prices_come_from_large_stocks_and_counts_from_all():
    found = rows()
    assert found.at[CHIPS, "month"] == pytest.approx(.148) and found.at[CHIPS, "stocks"] == 6
    assert found.at[BANKS, "companies"] == 12 and found.at[BANKS, "largest"] == ["Ba11", "Ba10", "Ba9"]


def test_banks_are_not_checked_and_a_purchase_counts_once_within_90_days():
    found = rows()
    assert found.at[BANKS, "checked"] == 0 and pd.isna(found.at[BANKS, "warnings"])
    assert found.at[BANKS, "bought"] == 1
    assert found.at[SHOPS, "warned"] == 2  # new shares are no warning
    assert engine.new_warnings(TABLE, SUMMARY, FLAGS, TODAY) == ["Sp0"]
    assert engine.new_warnings(TABLE[TABLE["sector"].eq("Financials")], SUMMARY.filter(like="Ba", axis=0), FLAGS, TODAY) == []


def test_few_checked_companies_have_no_share():
    counts = pd.DataFrame({"warned": [3, 3], "checked": [9, 10], "bought": [0, 1], "companies": [9, 10]})
    warned, bought = engine.shares(counts)
    assert pd.isna(warned[0]) and warned[1] == .3 and bought[1] == .1


@pytest.mark.parametrize("value, text, color", [(.096, "+10%", view.GREEN[2]), (.094, "+9%", view.GREEN[1]), (.024, "+2%", view.GRAY), (-.026, "−3%", view.RED[0]), (-.096, "−10%", view.RED[1]), (-.004, "0%", view.GRAY)])
def test_a_tile_has_the_color_of_its_own_number(value, text, color):
    month = view.VIEWS[1]
    assert view.shown(month, value) == text and month.steps.color(engine.percent(value)) == color


def test_every_view_has_a_color_and_a_name_for_each_step():
    for one in view.VIEWS:
        assert len(one.steps.colors) == len(one.steps.names) == len(one.steps.limits) + 1


def test_every_sector_has_its_place():
    for code, bands in view.BANDS.items():
        assert sorted(name for band in bands for name, _, _ in band) == sorted(set(view.data.load("stocks", view.countries.named(code))["sector"]) - {"Unknown"})


def test_the_map_names_everything_once_and_escapes_it():
    found = {"rows": rows(), "warned": .18, "bought": .17, "new": []}
    page = view.map_html(found, TABLE, TODAY)
    assert page.count('type="radio" name="rs-im-one"') == 3 and "Semiconductors Rose 15%. Specialty Retail Fell 17%." in page
    assert "Regional Banks" in page and "Not Checked" in page and "<11>" not in page and "nan%" not in page and ">nan" not in page
    assert not re.search(r"\d\.0 ", re.sub(r"<style>.*?</style>", "", page, flags=re.S))
