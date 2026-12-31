import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_database as database
import company_quarters as quarters

MONTHS = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
FILED = {1: "05-05", 2: "08-05", 3: "11-05"}
SALES, PROFIT, CASH, SPENT = "Revenues", "NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "PaymentsToAcquirePropertyPlantAndEquipment"


class Company:
    """Files reports like a real one: three months and the year to date in each quarter, only the year in the annual report."""

    def __init__(self):
        self.gaap = {}

    def add(self, tag, start, end, value, filed, form, unit="USD"):
        entry = {"end": end, "val": value, "filed": filed, "form": form, "accn": f"{form} {filed}"} | ({"start": start} if start else {})
        self.gaap.setdefault(tag, {"units": {unit: []}})["units"][unit].append(entry)

    def year(self, year, amounts, stated=(SALES, PROFIT), shown_later=True):
        """amounts: {tag: the four quarters in millions}. Lines that aren't in stated come only for the year to date."""
        for quarter in (1, 2, 3, 4):
            filed, form = (f"{year}-{FILED[quarter]}", "10-Q") if quarter < 4 else (f"{year + 1}-02-10", "10-K")
            for shown in (year, year - 1) if shown_later else (year,):
                for tag, values in amounts.items():
                    values = self.before.get(tag, values) if shown < year and hasattr(self, "before") else values
                    if shown < year and not hasattr(self, "before"):
                        continue
                    end = f"{shown}-{MONTHS[quarter]}"
                    self.add(tag, f"{shown}-01-01", end, sum(values[:quarter]) * 1e6, filed, form)
                    if tag in stated and 1 < quarter < 4:
                        start = pd.Timestamp(f"{shown}-{MONTHS[quarter - 1]}") + pd.Timedelta(days=1)
                        self.add(tag, f"{start:%Y-%m-%d}", end, values[quarter - 1] * 1e6, filed, form)
            for tag in ("Assets", database.BOTH_SIDES):
                self.add(tag, None, f"{year}-{MONTHS[quarter]}", 2000e6 + quarter * 1e6, filed, form)
        self.before = amounts
        return self

    def table(self):
        rows = quarters.quarterly_table({"facts": {"us-gaap": self.gaap}})
        return rows.assign(name=rows["yearEnd"].dt.year.astype(str) + "Q" + rows["quarter"].astype(str)).set_index("name")


USUAL = {SALES: [100, 110, 120, 150], PROFIT: [10, 11, 12, 20], CASH: [5, 30, 20, 45], SPENT: [4, 6, 5, 9]}


def test_every_quarter_stands_alone_and_says_where_it_comes_from():
    rows = Company().year(2020, USUAL).year(2021, USUAL).table()
    assert rows.loc["2021Q1":"2021Q4", "sales"].tolist() == [100e6, 110e6, 120e6, 150e6]
    assert rows.loc["2021Q1":"2021Q4", "operatingCash"].tolist() == [5e6, 30e6, 20e6, 45e6]
    assert rows.loc["2021Q1":"2021Q4", "salesState"].tolist() == [database.TAKEN] * 3 + [database.WORKED_OUT]
    assert rows.loc["2021Q2", "operatingCashState"] == database.WORKED_OUT
    assert rows["addsUp"].all()


def test_a_quarter_has_the_day_and_number_of_its_own_report():
    rows = Company().year(2020, USUAL).year(2021, USUAL).table()
    assert rows.loc["2020Q2", "firstFiled"] == pd.Timestamp("2020-08-05") and rows.loc["2020Q2", "report"] == "10-Q 2020-08-05"
    assert rows.loc["2020Q4", "firstFiled"] == pd.Timestamp("2021-02-10") and rows.loc["2020Q4", "netIncomeFirst"] == 20e6


def test_a_corrected_quarter_keeps_its_first_figure():
    company = Company().year(2020, USUAL)
    company.before = USUAL | {SALES: [90, 110, 120, 150]}
    rows = company.year(2021, USUAL).table()
    assert rows.loc["2020Q1", "sales"] == 90e6 and rows.loc["2020Q1", "salesFirst"] == 100e6


def test_a_fourth_quarter_is_not_made_from_two_different_companies():
    """The year is restated without a business that was sold, and its first nine months aren't."""
    company = Company().year(2020, USUAL)
    company.add(SALES, "2020-01-01", "2020-12-31", 300e6, "2022-02-10", "10-K")
    rows = company.table()
    assert rows.loc["2020Q4", "sales"] == 150e6 and rows.loc["2020Q4", "salesState"] == quarters.FIRST_VERSION


def test_a_line_for_a_part_of_the_spending_does_not_stand_for_a_quarter():
    amounts = USUAL | {"PaymentsToAcquireProductiveAssets": [8, 12, 10, 18]}
    company = Company().year(2020, amounts)
    # The nine months of the usual line are missing, so another one would be taken for the third quarter.
    for facts in company.gaap[SPENT]["units"].values():
        facts[:] = [one for one in facts if one["end"] != "2020-09-30"]
    rows = company.table()
    assert rows.loc["2020Q1":"2020Q2", "capitalSpending"].tolist() == [4e6, 6e6]
    assert rows.loc["2020Q3":"2020Q4", "capitalSpending"].isna().all()


def test_spending_that_shrinks_during_the_year_is_left_blank():
    rows = Company().year(2020, USUAL | {SPENT: [9, -3, 5, 9]}).table()
    assert np.isnan(rows.loc["2020Q2", "capitalSpending"]) and rows.loc["2020Q2", "capitalSpendingState"] == database.STOPPED


def test_a_missing_line_is_blank_and_not_zero():
    rows = Company().year(2020, USUAL).table()
    assert rows["dividends"].isna().all() and rows["dividendsState"].eq(database.NOT_FOUND).all()


def test_a_balance_sheet_that_does_not_balance_is_left_blank():
    company = Company().year(2020, USUAL)
    company.gaap["Assets"]["units"]["USD"][1]["val"] = 1500e6
    assert np.isnan(company.table().loc["2020Q2", "assets"])


@pytest.mark.parametrize("end, expected", [("2021-03-31", 1), ("2020-12-31", 4), ("2020-06-28", 2), ("2019-09-30", 3)])
def test_the_quarter_is_counted_from_the_fiscal_year(end, expected):
    assert quarters.place(pd.Timestamp(end).toordinal(), [pd.Timestamp("2020-12-31").toordinal()])[1] == expected


def test_quarters_of_sixteen_weeks_are_read():
    company, start = Company(), pd.Timestamp("2020-09-07")
    for weeks, filed, form, sales in ((12, "2020-12-20", "10-Q", 100), (24, "2021-03-15", "10-Q", 210), (36, "2021-06-08", "10-Q", 330), (52, "2021-10-10", "10-K", 500)):
        end = start + pd.Timedelta(weeks=weeks) - pd.Timedelta(days=1)
        for tag in (SALES, PROFIT):
            company.add(tag, f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}", sales * 1e6, filed, form)
    assert company.table()["sales"].tolist() == [100e6, 110e6, 120e6, 170e6]


def test_a_company_without_readable_figures_gives_an_empty_table():
    assert quarters.quarterly_table({"facts": {}}).empty
