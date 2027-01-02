"""The complete statements on a stock's page: that they add up, leave out what isn't known, and say it in plain words."""

import io
import json
import zipfile

import numpy as np
import pandas as pd
import pytest

import filed_history as history
import financials_view as view
import statement_sheets as sheets
from test_filed_history import packed, quarters_of, years_of

FLOWS = dict(costOfSales=60, selling=20, operatingIncome=15, interest=2, pretax=14, tax=3, netIncome=11, operatingCash=18, investingCash=-9, financingCash=-4, capitalSpending=6, dividends=3, depreciation=5)
STOCKS = dict(assets=200, equity=80, currentAssets=90, cash=30, receivables=25, inventory=15, property=70, currentLiabilities=50, payables=20)
WHOLE = {name: [value * 1e6] * 2 for name, value in {**FLOWS, **STOCKS}.items()}  # two years


def company(years=3, quarters=0, **changed):
    """A company with the same figures every year, and a quarter of them every quarter. changed holds other lists for its years."""
    of = lambda count, share: {**{name: [value * 1e6 * share] * count for name, value in FLOWS.items()}, **{name: [value * 1e6] * count for name, value in STOCKS.items()}}
    yearly = years_of(1, 2023, changed.pop("sales", [100e6] * years), **{**of(years, 1), **changed})
    ends = pd.date_range("2024-03-31", periods=quarters, freq="QE")
    quarterly = years_of(1, 2020, [25e6] * quarters, **of(quarters, .25)).assign(quarterEnd=ends, yearEnd=[pd.Timestamp(end.year, 12, 31) for end in ends], quarter=ends.quarter) if quarters else quarters_of(2, ["2026-03-31"], [30])
    return sheets.prepare(packed(yearly, quarterly))


def line(groups, label):
    return next(line for group in groups for line in group.lines if line.label == label)


def newest(groups, label):
    return line(groups, label).values[-1] / 1e6


def test_every_statement_adds_up():
    ready = company()
    _, income = sheets.sheet(ready, sheets.INCOME, history.YEAR, 3)
    assert newest(income, "Gross Profit") == 40
    assert newest(income, "Gross Profit") + newest(income, "SG&A") + newest(income, "Other Operating Expenses") == newest(income, "Operating Income")
    assert newest(income, "Operating Income") + newest(income, "Interest Expense") + newest(income, "Other Income and Expenses") == newest(income, "Pretax Income")
    assert newest(income, "Pretax Income") + newest(income, "Income Tax") + newest(income, "Minority Interest and Other") == newest(income, "Net Income")
    _, balance = sheets.sheet(ready, sheets.BALANCE, history.YEAR, 3)
    owned = ["Cash and Equivalents", "Accounts Receivable", "Inventory", "Other Current Assets", "Property and Equipment", "Other Long-Term Assets"]
    assert sum(newest(balance, name) for name in owned) == newest(balance, "Total Assets") == newest(balance, "Total Liabilities") + newest(balance, "Shareholders' Equity")
    _, cash = sheets.sheet(ready, sheets.CASH, history.YEAR, 3)
    assert newest(cash, "Net Income") + newest(cash, "Depreciation and Amortization") + newest(cash, "Working Capital and Other") == newest(cash, "Operating Cash Flow")
    assert newest(cash, "Capital Expenditures") + newest(cash, "Investments and Other") == newest(cash, "Investing Cash Flow")
    assert newest(cash, "Dividends Paid") + newest(cash, "Debt and Other") == newest(cash, "Financing Cash Flow")
    assert newest(cash, "Free Cash Flow") == 12


def test_what_is_left_is_blank_where_a_large_part_is_missing():
    _, cash = sheets.sheet(company(financingCash=[-40e6] * 3, dividends=[30e6, 30e6, np.nan]), sheets.CASH, history.YEAR, 3)
    left = line(cash, "Debt and Other").values
    assert left[:2] == [-10e6, -10e6] and np.isnan(left[2])


def test_the_last_twelve_months_stand_behind_the_years():
    ready = company(years=3, quarters=9)  # years to 2025, quarters to March 2026
    rows, income = sheets.sheet(ready, sheets.INCOME, history.YEAR, 2)
    assert rows["kind"].tolist() == [history.YEAR, history.YEAR, sheets.LAST] and rows["end"].iloc[-1] == pd.Timestamp("2026-03-31")
    assert newest(income, "Revenue") == 100 and line(income, "Revenue").calc[-1] and line(income, "Revenue Growth").values[-1] == pytest.approx(0)
    rows, balance = sheets.sheet(ready, sheets.BALANCE, history.YEAR, 2)
    assert newest(balance, "Total Assets") == 200 and not line(balance, "Total Assets").calc[-1]
    assert sheets.LAST not in sheets.sheet(company(years=3, quarters=8), sheets.INCOME, history.YEAR, 2)[0]["kind"].tolist()  # right after a year ended


def test_lines_without_a_figure_are_named_and_not_drawn():
    groups, missing = sheets.stated(sheets.sheet(company(), sheets.INCOME, history.YEAR, 3)[1])
    assert "Research and Development" in missing and "Revenue" not in missing
    assert all(line.label != "Research and Development" for group in groups for line in group.lines)


def test_as_first_reported_shows_both_figures():
    table = packed(years_of(1, 2023, [100e6, 90e6], [100e6, 110e6], netIncome=[5e6, 5e6]))
    ready = sheets.prepare(table)
    rows, groups = sheets.sheet(ready, sheets.INCOME, history.YEAR, 2)
    text = view.table_html(rows, groups, history.YEAR, view._beside(rows, groups, *sheets.sheet(ready, sheets.INCOME, history.YEAR, 2, first=True)))
    assert '<td class="ch"><span title="First reported: 110">90</span><span title="Now: 90">110</span></td>' in text and text.count("<span>100") == 0
    assert "https://www.sec.gov/Archives/edgar/data/1/000000000101000001/0000000001-01-000001-index.htm" in text


@pytest.mark.parametrize(("value", "unit", "words"), [
    (-5579e6, sheets.MONEY, "(5,579)"), (np.nan, sheets.MONEY, "n/a"), (-.043, sheets.PERCENT, "−4.3%"), (-.0001, sheets.PERCENT, "0.0%"), (1.26, sheets.PERCENT, "126%"), (-1.5, sheets.EACH, "(1.50)"), (-1, sheets.MONEY, "0"), (1481e6, sheets.COUNT, "1,481"),
])
def test_how_figures_are_written(value, unit, words):
    assert view.written(value, unit) == words


def test_the_sentence_on_top():
    says = lambda name, **changed: view.says(name, *sheets.sheet(company(**changed), name, history.YEAR, 3))
    assert says(sheets.INCOME) == "In the year to Dec 2025, sales stayed about the same at $100M. Of each $100 of sales, $11 was left as profit."
    assert says(sheets.INCOME, netIncome=[1e6, 1e6, -4e6]).endswith("It lost $4.0M after all costs and tax.")
    assert says(sheets.BALANCE) == "At the end of Dec 2025, it owned $200M and owed $120M. The $80.0M left belongs to shareholders."
    assert says(sheets.CASH, capitalSpending=[30e6] * 3).endswith("After $30.0M for buildings and equipment, it was $12.0M short.")


def test_each_table_is_an_excel_file_of_its_own_with_what_was_said_first():
    import io

    from openpyxl import load_workbook

    yearly = years_of(1, 2023, [100e6, 100e6], **WHOLE | dict(inventory=[6e6, 6e6], assets=[200e6, 200e6]))
    yearly["inventoryFirst"], yearly["assetsFirst"] = [6e6, np.nan], [200e6, 201e6]
    for name in ("inventory", "assets"):
        yearly[f"{name}State"] = history.database.TAKEN
    files = view.for_excel(sheets.prepare(packed(yearly)), "Some <Company>", "AAA")
    assert files["balance-sheet-year"][0] == "AAA-balance-sheet-years.xlsx"
    now, first = load_workbook(io.BytesIO(files["balance-sheet-year"][1]))
    row = lambda sheet, label: next([cell.value for cell in line] for line in sheet if line[0].value == label)
    assert row(now, "Inventory") == ["Inventory", 6, 6] and row(first, "Inventory") == ["Inventory", 6, None]
    assert row(now, "Total Assets")[1:] == [200, 200] and row(first, "Total Assets")[1:] == [200, 201]
    assert now["C4"].hyperlink.target.startswith("https://www.sec.gov/Archives/")


def test_a_pack_gives_each_file_back_without_the_time_it_was_made():
    import table_files
    from openpyxl import load_workbook

    make = lambda company: table_files.workbook(company, "Income", "in dollars", {"Now": (["2025"], [None], [("", [("Sales", "", [5], "0", False, None)])])})
    pack = table_files.pack({"a": ("A.xlsx", make("A")), "b": ("B.xlsx", make("B"))})
    size = int.from_bytes(pack[:4], "little")
    about, body = json.loads(pack[4:4 + size]), pack[4 + size:]
    books = {key: body[one["at"]:one["at"] + one["size"]] for key, one in about.items()}
    assert {key: (one["name"], load_workbook(io.BytesIO(books[key])).active["A1"].value) for key, one in about.items()} == {"a": ("A.xlsx", "A"), "b": ("B.xlsx", "B")}
    with zipfile.ZipFile(io.BytesIO(books["a"])) as parts:
        assert {part.date_time[0] for part in parts.infolist()} == {1980} and b"dcterms:created" not in parts.read("docProps/core.xml")


def test_first_reported_is_blank_on_the_page_where_the_first_report_had_no_figure():
    yearly = years_of(1, 2023, [100e6, 100e6], **WHOLE | dict(inventory=[6e6, 7e6]))
    yearly["inventoryFirst"], yearly["inventoryState"] = [6e6, np.nan], history.database.TAKEN
    ready = sheets.prepare(packed(yearly))
    rows, groups = sheets.sheet(ready, sheets.BALANCE, history.YEAR, 2)
    first = view._beside(rows, groups, *sheets.sheet(ready, sheets.BALANCE, history.YEAR, 2, first=True))
    assert line(groups, "Inventory").values == [6e6, 7e6]
    assert line(first, "Inventory").values[0] == 6e6 and np.isnan(line(first, "Inventory").values[1])


def test_operating_profit_is_only_worked_out_where_little_else_is_missing():
    unstated = dict(operatingIncome=[np.nan] * 3, selling=[20e6] * 3)
    near = line(sheets.sheet(company(**unstated, pretax=[18.5e6] * 3), sheets.INCOME, history.YEAR, 3)[1], "Operating Income")
    assert near.values == [20e6] * 3 and all(near.calc)
    far = line(sheets.sheet(company(**unstated, pretax=[5e6] * 3), sheets.INCOME, history.YEAR, 3)[1], "Operating Income")
    assert np.isnan(far.values).all()


def test_an_insurer_has_lines_of_its_own():
    ready = company(costOfSales=[np.nan] * 3, currentAssets=[np.nan] * 3, operatingIncome=[np.nan] * 3, debt=[30e6] * 3)
    _, groups = sheets.sheet(ready, sheets.INCOME, history.YEAR, 3)
    assert newest(groups, "Revenue") + newest(groups, "Interest Expense") + newest(groups, "Other Expenses") == newest(groups, "Pretax Income")
    _, groups = sheets.sheet(ready, sheets.BALANCE, history.YEAR, 3)
    assert newest(groups, "Total Debt") + newest(groups, "Other Liabilities") == newest(groups, "Total Liabilities")


def test_why_profit_moved():
    def why(**changed):
        ready = company(years=len(changed["netIncome"]), **changed)
        return view.why(*sheets.sheet(ready, sheets.INCOME, history.YEAR, 4))
    assert why(sales=[100e6, 90e6], pretax=[14e6, 8e6], netIncome=[11e6, 6e6]) == "Profit is down 45% from a year before: sales fell $10.0M, but costs fell only $4.0M."
    assert why(sales=[100e6, 120e6], pretax=[14e6, 28e6], netIncome=[11e6, 22e6]) == "Profit is 2.0 times what it was a year before: sales rose $20.0M, and costs only $6.0M."
    assert why(sales=[100e6, 105e6], pretax=[-14e6, 8e6], netIncome=[-11e6, 6e6]).startswith("It had lost $11.0M a year before: sales rose")
    assert why(sales=[100e6, 105e6], pretax=[14e6, 14.5e6], netIncome=[11e6, 5e6]).endswith("mostly from items outside its normal sales and costs.")
    assert why(sales=[100e6, 101e6], pretax=[14e6, 14e6], netIncome=[11e6, 11.2e6]) == ""
    assert why(sales=[100e6, 105e6], pretax=[14e6, 14.5e6], tax=[-1e6, 9.5e6], netIncome=[15e6, 5e6]).endswith("mostly because of tax of $9.5M, after a tax gain of $1.0M.")


def test_as_first_reported_leaves_out_what_the_first_report_did_not_have():
    yearly = years_of(1, 2023, [100e6, 100e6], inventory=[6e6, 6e6], assets=[200e6, 200e6])
    yearly["inventoryFirst"], yearly["assetsFirst"] = [6e6, np.nan], [200e6, 201e6]
    for name in ("inventory", "assets"):
        yearly[f"{name}State"] = history.database.TAKEN
    ready = sheets.prepare(packed(yearly))
    assert ready[history.YEAR, False]["inventory"].tolist() == [6e6, 6e6]
    first = ready[history.YEAR, True]
    assert first["inventory"][0] == 6e6 and np.isnan(first["inventory"][1]) and first["assets"][1] == 201e6


def test_a_saved_table_without_a_line_that_the_pages_show_counts_as_not_there(tmp_path, monkeypatch):
    """The night after a new line came into the code. Every stock's page would stop otherwise."""
    import tool_data
    whole = packed(years_of(1, 2023, [100e6, 110e6]))
    for name, table in {"whole": whole, "old": whole.drop(columns=["tax", "taxFirst"])}.items():
        table.to_parquet(tmp_path / f"{name}.parquet")
        monkeypatch.setattr(tool_data, "FILED_FILE", tmp_path / f"{name}.parquet")
        tool_data._filed_whole.clear()
        tool_data._filed_names.clear()
        assert tool_data.filed_tickers() == (["AAA"] if name == "whole" else [])


def test_the_long_chart_reads_the_same_table_as_the_statements(tmp_path, monkeypatch):
    """It once had a file of its own, which kept old mistakes after they were corrected everywhere else."""
    import tool_data
    packed(years_of(1, 2023, [100e6, 110e6], [90e6, 110e6], netIncome=[5e6, 6e6])).to_parquet(tmp_path / "filed.parquet")
    monkeypatch.setattr(tool_data, "FILED_FILE", tmp_path / "filed.parquet")
    monkeypatch.setattr(tool_data, "load_splits", lambda ticker: pd.Series(dtype=float))
    tool_data._filed_whole.clear()
    tool_data._filed_names.clear()
    rows = tool_data.long_record("AAA")
    assert rows["sales"].tolist() == [100e6, 110e6] and rows["salesFirst"].tolist() == [90e6, 110e6] and rows["netIncomeFirst"].tolist() == [5e6, 6e6] and not rows["bank"].any()


def test_growth_and_margin_stand_right_under_their_figure():
    rows, groups = sheets.sheet(company(sales=[80e6, 90e6, 100e6]), sheets.INCOME, history.YEAR, 3)
    labels = [line.label for group in groups for line in group.lines]
    assert labels[labels.index("Net Income"):][:3] == ["Net Income", "Net Income Growth", "Net Margin"] and labels[1] == "Revenue Growth"
    text = view.table_html(rows, groups, history.YEAR)
    assert '<th scope="row" title="Net Margin">Margin</th>' in text and 'aria-hidden="true">3 Years</th>' in text
    assert "--trend" in text and "Margins" not in text


def test_the_second_sentence_names_a_record_margin_and_a_cost_that_outgrew_sales():
    ready = company(years=9, netIncome=[11e6] * 8 + [15e6], research=[10e6] * 8 + [14e6])
    says = view.beyond(sheets.INCOME, *sheets.sheet(ready, sheets.INCOME, history.YEAR, 9), ready[history.YEAR, False])
    assert says == "That is its highest profit margin since at least 2023. Its research costs rose 40% to $14.0M, while sales stayed about the same."
    calm = company(years=9)
    assert view.beyond(sheets.INCOME, *sheets.sheet(calm, sheets.INCOME, history.YEAR, 9), calm[history.YEAR, False]) == ""


def test_a_year_that_ends_on_january_1_stands_beside_one_that_ends_on_december_31():
    rows = pd.DataFrame({"end": pd.to_datetime(["2022-01-01", "2022-12-31"]), "sales": [100e6, 90e6], "pretax": [14e6, 8e6], "tax": [3e6, 2e6], "netIncome": [11e6, 6e6]})
    assert view.why(rows, []) == "Profit is down 45% from a year before: sales fell $10.0M, but costs fell only $4.0M."
    rows.loc[0, "end"] = pd.Timestamp("2020-12-31")
    assert view.why(rows, []) == ""  # a year is missing between them


def changed(profits, effect, end="2025-12-31", report="r-1-2", **line):
    """What the page says about a changed estimate, for a company with these yearly profits in millions."""
    last = pd.Timestamp(end)
    rows = pd.DataFrame({"cik": 1, "report": ["old"] * (len(profits) - 1) + ["r-1-2"], "end": [last - pd.DateOffset(years=back) for back in range(len(profits) - 1, -1, -1)], "netIncome": [value * 1e6 for value in profits]})
    table = pd.DataFrame([{"ticker": "A", "report": report, "filed": "2026-01-29", "end": end, "effect": effect, "what": "A & B last longer.", **line}])
    return view.changed_estimate({(history.YEAR, False): rows}, table, "A")


def test_a_changed_estimate_says_what_the_profit_would_have_been():
    said = changed([62360, 60458], 2590)
    assert "$2.6 Billion of the 2025 Profit Came From a Changed Estimate" in said and "profit would have been $57.9B, down 7% from the year before instead of 3%." in said
    assert "A &amp; B last longer." in said and "no sign of wrongdoing" in said and "January 2026" in said and "/r12/r-1-2-index.htm" in said
    said = changed([59248, 77670], -1000)
    assert "A Changed Estimate Took $1 Billion Off the 2025 Profit" in said and "$78.7B, up 33% from the year before instead of 31%." in said
    assert "$61 Million Larger" in changed([-664.1, -402.8], -61) and "the loss would have been $342M instead of $403M." in changed([-664.1, -402.8], -61)
    assert "Made the Loss in the Year to Jun 2026 $31.9 Million Smaller" in changed([-10, -35.8], 31.858, end="2026-06-28")
    assert "down 2% from the year before instead of up 3%" in changed([100, 103], 5)


def test_a_changed_estimate_is_left_out_once_a_newer_report_is_on_the_page():
    assert changed([1, 2], 1, report="other") == "" and changed([1, float("nan")], 1) == ""
    assert view.changed_estimate({(history.YEAR, False): pd.DataFrame()}, pd.DataFrame({"ticker": ["A"]}), "A") == ""


def test_every_changed_estimate_on_file_is_whole():
    table = pd.read_csv("data/changed_estimates.csv")
    assert table["ticker"].is_unique and table.notna().all(axis=None) and table["effect"].ne(0).all()
    assert table["report"].str.fullmatch(r"\d{10}-\d{2}-\d{6}").all() and (pd.to_datetime(table["filed"]) > pd.to_datetime(table["end"])).all()


def test_a_table_saved_before_a_line_came_into_the_code_can_still_be_read():
    old = pd.DataFrame({"how": ["tw", "tn"], "sales": [1.0, 2.0]})
    table = history.complete(old)
    assert set(history.COLUMNS) <= set(table) and table["liabilities"].isna().all() and table["how"].str.len().eq(len(history.FIGURES)).all()
    assert table["how"].str[0].tolist() == ["t", "t"]
    assert history.complete(table) is table
