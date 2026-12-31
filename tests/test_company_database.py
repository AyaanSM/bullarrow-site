import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_database as database

FLOWS = {"Revenues": 1000, "OperatingIncomeLoss": 200, "NetIncomeLoss": 120, "NetCashProvidedByUsedInOperatingActivities": 150,
         "PaymentsToAcquirePropertyPlantAndEquipment": 40}
SHEET = {"Assets": 2000, database.BOTH_SIDES: 2000, "StockholdersEquity": 800, "LongTermDebtNoncurrent": 500}


def company(years, changes=()):
    """companyfacts of a company with a report for each year, which also shows the year before. In millions.

    changes are (tag, the year it is for, the year of the report that says it, value) and replace what would be there.
    """
    changes, gaap = {change[:3]: change[3] for change in changes}, {}
    for report in years:
        source = {"filed": f"{report + 1}-02-10", "form": "10-K", "accn": f"report-{report}"}
        for year in (report - 1, report):
            for tag, value in (FLOWS | SHEET).items():
                value = changes.get((tag, year, report), value * 1e6)
                if value is None:
                    continue
                entry = {"end": f"{year}-12-31", "val": value, **source} | ({"start": f"{year}-01-01"} if tag in FLOWS else {})
                gaap.setdefault(tag, {"units": {"USD": []}})["units"]["USD"].append(entry)
    return {"facts": {"us-gaap": gaap}}


def table(*args):
    return database.yearly_table(company(*args)).assign(year=lambda rows: rows["yearEnd"].dt.year).set_index("year")


def test_every_year_has_its_figures_and_the_day_they_became_public():
    rows = table(range(2015, 2018))
    assert list(rows.index) == [2014, 2015, 2016, 2017]
    assert rows.loc[2016, ["sales", "netIncome", "assets", "debt"]].tolist() == [1000e6, 120e6, 2000e6, 500e6]
    assert rows.loc[2016, "firstFiled"] == pd.Timestamp("2017-02-10") and rows.loc[2016, "report"] == "report-2016"
    assert rows.loc[2016, "salesState"] == database.TAKEN


def test_a_year_known_only_from_a_later_report_has_no_first_figure():
    rows = table(range(2015, 2018))
    assert pd.isna(rows.loc[2014, "firstFiled"]) and pd.isna(rows.loc[2014, "salesFirst"]) and rows.loc[2014, "sales"] == 1000e6


def test_a_corrected_figure_is_kept_beside_the_first_one():
    rows = table(range(2015, 2018), [("NetIncomeLoss", 2016, 2017, 90e6)])
    assert rows.loc[2016, "netIncomeFirst"] == 120e6 and rows.loc[2016, "netIncome"] == 90e6
    assert database.changed(rows, "netIncome").tolist() == [False, False, True, False]


def test_years_before_a_gap_are_kept():
    rows = table([2011, 2012, 2016, 2017])
    assert list(rows.index) == [2010, 2011, 2012, 2015, 2016, 2017]


@pytest.mark.parametrize("wrong", [2000, 0])
def test_a_later_version_in_the_wrong_units_is_left_out(wrong):
    rows = table(range(2015, 2019), [("Assets", 2016, 2017, wrong)])
    assert rows.loc[2016, "assets"] == 2000e6


def test_a_balance_sheet_that_does_not_balance_is_left_blank():
    rows = table(range(2015, 2018), [("Assets", 2017, 2017, 1900e6)])
    assert np.isnan(rows.loc[2017, "assets"]) and np.isnan(rows.loc[2017, "assetsFirst"]) and rows.loc[2017, "assetsState"] == database.STOPPED


def test_assets_restated_without_the_other_side_are_kept():
    rows = table(range(2015, 2018), [("Assets", 2016, 2017, 1990e6), (database.BOTH_SIDES, 2016, 2017, None)])
    assert rows.loc[2016, "assets"] == 1990e6 and rows.loc[2016, "assetsFirst"] == 2000e6


def test_a_missing_figure_is_blank_and_says_so():
    rows = table([2016], [("OperatingIncomeLoss", year, 2016, None) for year in (2015, 2016)])
    assert np.isnan(rows.loc[2016, "operatingIncome"]) and rows.loc[2016, "operatingIncomeState"] == database.NOT_FOUND


def shares(value, eps, income=120e6):
    return database._right_shares({"shares": value, "eps": eps, "netIncome": income, "commonIncome": np.nan})


def test_shares_have_to_fit_profit_and_earnings_per_share():
    assert shares(60e6, 2.0) == 60e6 and shares(60e3, 2.0) == 60e6  # the second was filed in thousands
    assert np.isnan(shares(8e6, 2.0))  # one of several classes
    assert shares(60e6, 0.01) == 60e6 and np.isnan(shares(13_625, 0.01))


def test_a_part_of_the_spending_on_equipment_is_not_shown_as_the_whole():
    data = company([2016])
    gaap = data["facts"]["us-gaap"]
    gaap["PaymentsForConstructionInProcess"] = gaap.pop("PaymentsToAcquirePropertyPlantAndEquipment")
    rows = database.yearly_table(data)
    assert rows["capitalSpending"].isna().all() and rows["capitalSpendingState"].eq(database.STOPPED).all()


def test_operating_profit_that_is_a_sum_over_segments_or_the_net_profit_is_left_blank():
    row = {name: np.nan for name in (*database.MAIN, "statedShares")} | {"sales": 1000, "operatingIncome": 56, "pretax": -50, "netIncome": -40}
    assert "operatingIncome" in database.problems(row | {"allCosts": 1050})
    assert "operatingIncome" not in database.problems(row | {"allCosts": 944})
    assert "operatingIncome" in database.problems(row | {"operatingIncome": -40})


def test_no_figures_give_an_empty_table():
    assert database.yearly_table({"facts": {}}).empty


def record(*filings):
    forms, days, items = zip(*filings)
    return {"cik": "7", "name": "Gone Inc", "filings": {"recent": {"form": forms, "filingDate": days, "items": items}}}


@pytest.mark.parametrize("filings, ended", [
    ([("10-K", "2026-02-10", "")], ""),
    ([("15-12G", "2019-06-01", ""), ("8-K", "2019-05-30", "2.01,5.01"), ("10-K", "2019-02-10", "")], "bought or merged"),
    ([("DEFM14A", "2012-05-01", ""), ("8-K", "2020-03-01", "1.03,9.01"), ("10-K", "2020-02-10", "")], "bankruptcy"),
    ([("15-12G", "2019-06-01", ""), ("10-K", "2019-02-10", ""), ("DEFM14A", "2012-05-01", "")], "stopped reporting"),
    ([("10-K", "2019-02-10", "")], "unknown"),
])
def test_how_a_company_ended(filings, ended):
    assert database.life(record(*filings), "2026-12-27")["ended"] == ended


def years_with(**changes):
    row = {"cik": 1, "yearEnd": pd.Timestamp("2020-12-31"), "report": "A", "assets": 1000.0, "assetsFirst": 1000.0, "signsOfDebt": True, "debt": 1.0, "debtState": "x"}
    return pd.DataFrame([row | changes])


def sheet(number="A", debt=400.0, assets=1000.0, filed="2021-02-01", own=True, end="2020-12-31"):
    return {"cik": 1, "number": number, "end": pd.Timestamp(end), "own": own, "filed": pd.Timestamp(filed), "assets": assets, "debt": debt, "why": ""}


def test_debt_comes_from_the_balance_sheet_first_and_latest():
    row = database.with_debt(years_with(), pd.DataFrame([sheet("B", 450.0, filed="2022-02-01", own=False), sheet()])).iloc[0]
    assert (row["debtFirst"], row["debt"], row["debtState"]) == (400, 450, database.ADDED_UP)


@pytest.mark.parametrize("wrong", [sheet(assets=300.0), sheet(debt=0.0), sheet(debt=np.nan), sheet(end="2019-12-31"), sheet(debt=9000.0)])
def test_debt_stays_blank_when_the_balance_sheet_does_not_settle_it(wrong):
    row = database.with_debt(years_with(), pd.DataFrame([wrong])).iloc[0]
    assert np.isnan(row["debt"]) and np.isnan(row["debtFirst"]) and row["debtState"] == database.NOT_FOUND


def test_a_company_without_any_sign_of_loans_has_none():
    assert database.with_debt(years_with(signsOfDebt=False), pd.DataFrame([sheet(debt=0.0)])).iloc[0]["debt"] == 0


@pytest.mark.parametrize("code, lender", [("6022", True), ("6211", True), ("", True), (None, True), ("5331", False), ("6798", False), ("6331", False)])
def test_only_banks_lenders_and_brokers_count_as_banks(code, lender):
    assert database.lends(code) is lender
