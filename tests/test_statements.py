import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import company_history as history
import company_page
import filings_engine
import point_in_time as pit
import statement_tables as tables
import statements

TODAY = "2026-12-24"
QUARTER_ENDS = (("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"))
PRETAX = statements.FLOWS["pretax"][0]


def filed(*rows):
    facts = pd.DataFrame(rows, columns=["tag", "start", "end", "filed", "val"])
    for column in ("start", "end", "filed"):
        facts[column] = pd.to_datetime(facts[column])
    return facts


def year(tag, y, value, filed_on=None):
    return (tag, f"{y}-01-01", f"{y}-12-31", filed_on or f"{y + 1}-02-10", value)


def quarters(tag, y, values):
    return [(tag, f"{y}-{a}", f"{y}-{b}", f"{y}-{int(b[:2]) + 1:02d}-05", v) for (a, b), v in zip(QUARTER_ENDS, values)]


def nine_months(tag, y, value):
    return (tag, f"{y}-01-01", f"{y}-09-30", f"{y}-10-05", value)


def day(tag, date, value, filed_on):
    return (tag, None, date, filed_on, value)


def company(*more):
    """Two fiscal years with quarters, in millions."""
    rows = []
    for y, size in ((2024, 1.0), (2025, 1.1)):
        for tag, full, parts in (
            ("Revenues", 1000, (200, 240, 260)), ("OperatingIncomeLoss", 200, (40, 50, 50)), ("NetIncomeLoss", 120, (20, 30, 30)),
            ("DepreciationDepletionAndAmortization", 50, (10, 12, 13)), ("InterestExpense", 20, (5, 5, 5)), (PRETAX, 190, (38, 48, 48)),
            ("IncomeTaxExpenseBenefit", 70, (18, 18, 18)),
        ):
            rows += [year(tag, y, full * size * 1e6), nine_months(tag, y, sum(parts) * size * 1e6)]
            rows += quarters(tag, y, [part * size * 1e6 for part in parts])
        for tag, value in (("Assets", 2000), ("StockholdersEquity", 800), ("LongTermDebtNoncurrent", 500), ("PropertyPlantAndEquipmentNet", 600),
                           ("CashAndCashEquivalentsAtCarryingValue", 300)):
            rows.append(day(tag, f"{y}-12-31", value * size * 1e6, f"{y + 1}-02-10"))
    return filed(*rows, *more)


def values(table, label):
    return next(row.values for row in table.rows if row.label == label)


CONTRACTS = "RevenueFromContractWithCustomerExcludingAssessedTax"


def test_fourth_quarter_is_the_year_less_nine_months():
    periods = statements.build(company(), TODAY)
    quarter = tables.pick(periods, statements.QUARTER)
    assert quarter["periodEnd"].iloc[-1] == "2025-12-31"
    assert quarter["revenue"].tail(4).tolist() == pytest.approx([220, 264, 286, 330])
    assert quarter["revenue"].tail(4).sum() == pytest.approx(tables.pick(periods, statements.YEAR)["revenue"].iloc[-1])


def test_year_labeled_as_a_fourth_quarter_is_read_as_the_year():
    mislabeled = ("Revenues", "2025-10-01", "2025-12-31", "2026-02-10", 1100e6)
    quarter = tables.pick(statements.build(company(mislabeled), TODAY), statements.QUARTER)
    assert quarter["revenue"].iloc[-1] == pytest.approx(330)


OTHER, AIRCRAFT, WHOLE = "PaymentsToAcquireOtherProductiveAssets", "PaymentsForCapitalImprovements", "PaymentsToAcquireProductiveAssets"
CASH = "NetCashProvidedByUsedInOperatingActivities"


def spending(*more):
    """The spending on equipment of the last fiscal year and of the twelve months to September 2026, in millions."""
    cash = [year(CASH, 2025, 834e6), nine_months(CASH, 2025, 608e6), nine_months(CASH, 2026, 574e6)]
    periods = statements.build(company(*cash, nine_months("Revenues", 2025, 770e6), nine_months("Revenues", 2026, 800e6), *more), TODAY)
    assert periods.loc[periods["kind"].eq("ttm"), "operatingCash"].tolist() == [800]
    return [periods.loc[periods["kind"].eq(kind), "capitalSpending"].iloc[-1] for kind in ("year", "ttm")]


def test_a_part_of_the_spending_is_not_shown_as_the_total():
    # Delta's figures, a tenth of them: from the second quarter of 2026 on it no longer gives the total.
    part = [year(OTHER, 2025, 97.8e6), nine_months(OTHER, 2025, 68e6), nine_months(OTHER, 2026, 62.7e6)]
    whole = [year(WHOLE, 2025, 449.9e6), nine_months(WHOLE, 2025, 359.2e6)]
    last_year, lately = spending(*part, *whole)
    assert last_year == pytest.approx(449.9) and np.isnan(lately)


def test_a_line_that_was_the_total_before_still_is():
    part = [year(OTHER, 2025, 97.8e6), nine_months(OTHER, 2025, 68e6), nine_months(OTHER, 2026, 62.7e6)]
    assert spending(*part) == pytest.approx([97.8, 92.5])  # the only line there is
    assert spending(*part, nine_months(WHOLE, 2025, 68e6)) == pytest.approx([97.8, 92.5])


def test_one_of_several_large_parts_is_not_the_total():
    part = [year(OTHER, 2025, 97.8e6), nine_months(OTHER, 2025, 68e6), nine_months(OTHER, 2026, 62.7e6)]
    second = lambda tag, size: [year(tag, 2025, 97.8e6 * size), nine_months(tag, 2025, 68e6 * size), nine_months(tag, 2026, 62.7e6 * size)]  # noqa: E731
    assert np.isnan(spending(*part, *second(AIRCRAFT, 0.5))).all()
    assert np.isnan(spending(*part, *second(AIRCRAFT, 0.05))).all()  # the small line is read first, and the other is much larger
    assert spending(*part, *second("PaymentsToAcquireOtherPropertyPlantAndEquipment", 0.05)) == pytest.approx([97.8, 92.5])


def test_income_statement_adds_up():
    table = tables.income_table(tables.pick(statements.build(company(), TODAY), statements.YEAR))
    sales, costs, operating = (np.array(values(table, name)) for name in ("Sales", "Expenses", "EBITDA"))
    other, interest, wear, pretax = (np.array(values(table, name)) for name in ("Other Income", "Interest", "Depreciation", "Profit Before Tax"))
    assert operating[0] == pytest.approx(250)
    assert sales - costs == pytest.approx(operating)
    assert operating + other - interest - wear == pytest.approx(pretax)
    parts = next(row for row in table.rows if row.label == "Sales").parts
    assert parts[0].values[1] == pytest.approx(0.1)


def test_balance_sheet_adds_up():
    table = tables.balance_table(statements.build(company(), TODAY))
    owed = sum(np.array(values(table, name)) for name in ("Equity", "Borrowings", "Other Liabilities"))
    owned = sum(np.array(values(table, name)) for name in ("Fixed Assets", "Other Assets"))
    assert owed == pytest.approx(values(table, "Total Liabilities"))
    assert owned == pytest.approx(values(table, "Total Assets"))


SHARES = "WeightedAverageNumberOfDilutedSharesOutstanding"


def test_shares_are_put_on_todays_split_basis():
    rows = [year(SHARES, y, n * 1e6) for y, n in ((2022, 100), (2023, 100), (2024, 100))]
    rows += [year(SHARES, y, 400e6, "2026-02-10") for y in (2023, 2024, 2025)]  # 4:1 split, two older years restated
    facts = filed(*rows)
    assert [ratio for _, ratio in statements.find_splits(facts)] == [4]
    income = [year("NetIncomeLoss", y, 800e6) for y in range(2022, 2026)]
    periods = tables.pick(statements.build(filed(*rows, *income), TODAY), statements.YEAR)
    assert periods["shares"].tolist() == [400] * 4
    assert periods["eps"].tolist() == [2] * 4


def test_two_splits_between_filings_are_not_counted_twice():
    facts = filed(
        year(SHARES, 2020, 100e6), year(SHARES, 2021, 100e6), year(SHARES, 2022, 100e6),
        year(SHARES, 2021, 200e6, "2023-02-10"), year(SHARES, 2022, 200e6, "2023-02-11"), year(SHARES, 2020, 400e6, "2024-02-10"),
        year(SHARES, 2021, 400e6, "2024-02-10"), year(SHARES, 2022, 400e6, "2024-02-10"),
    )
    assert np.prod([ratio for _, ratio in statements.find_splits(facts)]) == 4


def test_quarters_restated_after_the_annual_report_are_not_another_split():
    # Copart split 2:1 in November 2022 and in August 2023. The quarter of April 2023 was only restated in May 2024.
    facts = filed(
        *[(SHARES, f"{y}-08-01", f"{y + 1}-07-31", f"{y + 1}-09-27", 240e6) for y in (2020, 2021)],
        *[(SHARES, f"{y}-08-01", f"{y + 1}-07-31", "2023-09-28", 960e6) for y in (2020, 2021)],
        *[(SHARES, "2021-08-01", end, "2022-06-01", 240e6) for end in ("2021-10-31", "2022-01-31")],
        *[(SHARES, "2021-08-01", end, "2022-11-18", 480e6) for end in ("2021-10-31", "2022-01-31")],
        *[(SHARES, start, "2023-04-30", "2023-05-25", 480e6) for start in ("2022-08-01", "2023-02-01")],
        *[(SHARES, start, "2023-04-30", "2024-05-23", 960e6) for start in ("2022-08-01", "2023-02-01")],
    )
    assert [ratio for _, ratio in statements.find_splits(facts)] == [2, 2]


def test_split_after_the_annual_report_shows_in_restated_quarters():
    basic = "WeightedAverageNumberOfSharesOutstandingBasic"
    facts = filed(
        year(basic, 2025, 138e6), (basic, "2025-01-01", "2025-06-30", "2026-07-29", 674e6), (basic, "2025-01-01", "2025-09-30", "2026-10-28", 681e6),
    )
    assert [ratio for _, ratio in statements.find_splits(facts)] == [5]


def test_one_restated_count_is_not_a_split():
    assert statements.find_splits(filed(year(SHARES, 2024, 100e6), year(SHARES, 2024, 200e6, "2026-02-10"))) == []


def test_share_counts_in_the_wrong_units_are_scaled():
    counts = pd.Series([700.0, 710e6, 0.72e6])
    assert statements._right_units(counts, 700e6).tolist() == pytest.approx([700e6, 710e6, 720e6])


def test_growth_needs_positive_ends_and_enough_years():
    assert tables.compound(pd.Series([100.0, 0, 0, 133.1]), 3) == pytest.approx(0.1)
    assert np.isnan(tables.compound(pd.Series([-5.0, 0, 0, 133.1]), 3))
    assert np.isnan(tables.compound(pd.Series([100.0, 133.1]), 3))


def test_multiples_wait_until_results_are_out():
    periods = statements.build(company(year(SHARES, 2024, 10e6), year(SHARES, 2025, 10e6)), TODAY)
    closes = pd.Series(120.0, index=pd.to_datetime(["2025-12-31", "2026-01-31", "2026-02-28"]))
    earnings = tables.valuation_history(periods, closes)["pe"]
    assert earnings.iloc[2] == pytest.approx(120 / 13.2)
    assert earnings.iloc[1] > earnings.iloc[2]  # January still uses the lower profit known by then


def test_pros_and_cons_name_the_numbers():
    periods = statements.build(company(), TODAY)
    row = pd.Series({"sector": "Industrials", "dividendYield": 0.0, "priceToBook": 12.0})
    _, bad = tables.pros_and_cons(periods, row)
    assert "The stock trades at 12.0 times book value." in bad


def test_a_loss_over_the_last_twelve_months_comes_first():
    periods = statements.build(company(), TODAY)
    latest = {**periods[periods["kind"].eq(statements.YEAR)].iloc[-1].to_dict(), "kind": statements.LATEST}
    row = pd.Series({"sector": "Industrials", "dividendYield": 0.0, "priceToBook": 12.0}, name="X")
    said = lambda profit, year=1.0: tables.pros_and_cons(pd.concat([periods.assign(netIncome=periods["netIncome"] * year), pd.DataFrame([{**latest, "netIncome": profit}])], ignore_index=True), row)[1]
    assert said(-12032.0)[0] == "Lost $12.0B over the last twelve months, after a profit in its last fiscal year."
    assert said(-12032.0, -1)[0] == "Lost $12.0B over the last twelve months."
    assert said(50.0, -1)[0] == "Made a loss in its last fiscal year, but a profit over the last twelve months."


def test_table_html_escapes_names_and_keeps_every_period():
    table = tables.Table(["2025-12-31", "TTM"], [tables.Row("A <b>", [1.0, np.nan], parts=(tables.Row("Part", [1.0, 2.0]),))], [])
    page = company_page.table_html(table, [None, "https://www.sec.gov/x"])
    assert "A &lt;b&gt;" in page and "Dec 2025" in page and "TTM" in page
    assert page.count('type="checkbox"') == 1 and page.count("https://www.sec.gov/x") == 1


def test_reports_are_sorted_into_kinds():
    recent = {
        "filingDate": ["2026-11-01", "2026-10-20", "2026-10-19", "2026-02-01"], "reportDate": ["2026-09-30", "2026-10-20", "2026-10-19", "2025-12-31"],
        "form": ["10-Q", "8-K", "8-K", "10-K"], "items": ["", "2.02,9.01", "5.02", ""], "accessionNumber": ["1-1", "1-2", "1-3", "1-4"],
        "primaryDocument": ["q.htm", "r.htm", "n.htm", "k.htm"],
    }
    rows = filings_engine.tidy_reports("X", 7, {"filings": {"recent": recent}})
    assert [row["kind"] for row in rows] == ["quarterly", "release", "annual"]
    assert rows[0]["url"] == "https://www.sec.gov/Archives/edgar/data/7/11/q.htm"


def test_quarters_of_twelve_and_sixteen_weeks():
    """PepsiCo's year: 12, 12, 12 and 16 weeks, so its third quarter ends in early September."""
    rows = []
    for y, begins, ends in (
        (2024, "2023-12-31", ("2024-03-23", "2024-06-15", "2024-09-07", "2024-12-28")),
        (2025, "2024-12-29", ("2025-03-22", "2025-06-14", "2025-09-06", "2025-12-27")),
        (2026, "2025-12-28", ("2026-03-21", "2026-06-13", "2026-09-05")),
    ):
        for tag, parts in (("Revenues", (18, 22, 23, 28)), ("NetIncomeLoss", (2, 3, 3, 4))):
            start = begins
            for number, (end, value) in enumerate(zip(ends, parts), 1):
                out = str((pd.Timestamp(end) + pd.Timedelta(days=30)).date())
                rows.append((tag, begins, end, out, sum(parts[:number]) * 1e9))
                if number < 4:
                    rows.append((tag, start, end, out, value * 1e9))
                start = str((pd.Timestamp(end) + pd.Timedelta(days=1)).date())
    periods = statements.build(filed(*rows), TODAY)
    quarter = tables.pick(periods, statements.QUARTER)
    assert quarter["periodEnd"].tail(4).tolist() == ["2025-12-27", "2026-03-21", "2026-06-13", "2026-09-05"]
    assert len(quarter) == 11
    assert quarter["revenue"].tail(4).tolist() == pytest.approx([28000, 18000, 22000, 23000])
    assert tables.pick(periods, statements.LATEST)["revenue"].tolist() == pytest.approx([91000])


def test_free_cash_flow_uses_the_newest_twelve_months_with_both_parts():
    periods = pd.DataFrame({
        "ticker": ["A", "A", "A", "B"], "kind": ["year", "ttm", "quarter", "year"], "periodEnd": ["2025-12-31", "2026-09-30", "2026-09-30", "2025-12-31"],
        "operatingCash": [100.0, 120.0, 30.0, 50.0], "capitalSpending": [40.0, 45.0, 10.0, np.nan],
    })
    assert statements.free_cash_flow(periods).to_dict() == {"A": 75e6}


@pytest.mark.parametrize("end, month", [("2026-09-05", "Sep 2026"), ("2025-09-06", "Sep 2025"), ("2026-09-02", "Aug 2026"), ("2026-07-05", "Jun 2026"), ("2026-01-03", "Dec 2025")])
def test_the_month_a_period_belongs_to(end, month):
    assert company_page._month(end) == month


def test_the_quarter_note_says_when_a_newer_report_is_out():
    reports = pd.DataFrame({"kind": ["quarterly", "release"], "period": ["2026-09-30", "2026-12-20"]})
    assert "newest report" in company_page._quarter_note(pd.Timestamp("2026-09-30"), reports)
    assert "aren't here yet" in company_page._quarter_note(pd.Timestamp("2026-06-30"), reports)


EPS, CONTINUING = "EarningsPerShareDiluted", "IncomeLossFromContinuingOperationsPerDilutedShare"


def latest(facts, *quoted):
    return tables.pick(statements.build(facts, TODAY, *quoted), statements.YEAR).iloc[-1]


def test_reported_earnings_per_share_win_over_profit_divided_by_shares():
    # AGNC earned money, but its preferred shareholders took more than that, so holders of common stock lost money.
    rows = [year(SHARES, y, 100e6) for y in (2024, 2025)]
    assert latest(company(*rows))["eps"] == pytest.approx(1.32)
    assert latest(company(*rows, year(EPS, 2024, 0.10), year(EPS, 2025, -0.17)))["eps"] == -0.17


def test_fourth_quarter_earnings_per_share_are_the_year_less_nine_months():
    rows = [year(EPS, 2025, 4.0), nine_months(EPS, 2025, 2.9), *quarters(EPS, 2025, [0.9, 1.0, 1.0])]
    found = tables.pick(statements.build(company(*rows), TODAY), statements.QUARTER)["eps"].tail(4)
    assert found.tolist() == pytest.approx([0.9, 1.0, 1.0, 1.1])


def test_earnings_per_share_filed_before_a_split_are_adjusted():
    rows = [year(SHARES, y, n * 1e6) for y, n in ((2022, 100), (2023, 100), (2024, 100))]
    rows += [year(SHARES, y, 400e6, "2026-02-10") for y in (2023, 2024, 2025)]
    rows += [year("NetIncomeLoss", y, 800e6) for y in range(2022, 2026)] + [year(EPS, 2022, 8.0), year(EPS, 2025, 2.0)]
    found = tables.pick(statements.build(filed(*rows), TODAY), statements.YEAR)["eps"]
    assert found.tolist() == [2] * 4


def test_earnings_per_share_in_the_wrong_units_are_not_used():
    rows = [year(SHARES, 2025, 100e6), year(EPS, 2025, 1320.0)]
    assert latest(company(*rows))["eps"] == pytest.approx(1.32)


def test_a_loss_filed_without_its_minus_sign_stays_a_loss():
    rows = [year(SHARES, 2025, 100e6), year(EPS, 2025, 1.0), year("NetIncomeLoss", 2025, -100e6), year("Revenues", 2025, 500e6)]
    assert latest(filed(*rows))["eps"] == pytest.approx(-1)


def test_new_shares_and_a_sold_business_are_not_a_split():
    # Kimberly-Clark: the quoted 5.00 is from the businesses it kept, and a merger nearly doubled the shares.
    rows = [year(SHARES, 2025, 13.3e6), year(EPS, 2025, 9.9), year(CONTINUING, 2025, 5.02)]
    assert latest(company(*rows), 5.0, 26.6e6)["eps"] == 9.9
    assert latest(company(*rows), 5.0, 26.6e6)["epsContinuing"] == 5.02


def test_quoted_sales_tell_the_total_from_a_part_of_it():
    part, total = "SalesRevenueNet", "Revenues"
    rows = [year(part, y, 700e6) for y in range(2022, 2026)] + [year(total, y, 1000e6) for y in (2024, 2025)]
    rows += [year("NetIncomeLoss", y, 100e6) for y in range(2022, 2026)]
    assert latest(filed(*rows))["revenue"] == 700
    assert latest(filed(*rows), np.nan, np.nan, 1001e6)["revenue"] == 1000
    assert latest(filed(*rows), np.nan, np.nan, 850e6)["revenue"] == 700  # neither fits, so nothing changes


def _yearly_sales(contracts, stated):
    rows = [year(CONTRACTS, y, v) for y, v in contracts.items()] + [year("Revenues", y, v) for y, v in stated.items()]
    rows += [year("NetIncomeLoss", y, 100e6) for y in range(2022, 2026)]
    return tables.pick(statements.build(filed(*rows), TODAY), statements.YEAR)["revenue"].tolist()


def test_the_stated_total_comes_before_the_sales_from_contracts():
    # Pfizer and MercadoLibre state a total with partners' sales or interest in it, for fewer years than the sales from contracts.
    # In the years before, they had nothing to add and stated only one figure.
    assert _yearly_sales({y: 700e6 for y in range(2022, 2026)}, {2024: 1000e6, 2025: 1100e6}) == [700, 700, 1000, 1100]


def test_a_total_below_its_own_part_or_missing_now_is_a_filing_mistake():
    contracts = {y: 700e6 for y in range(2022, 2026)}
    assert _yearly_sales(contracts, {2024: 1000e6, 2025: 600e6}) == [700] * 4
    assert _yearly_sales(contracts, {2023: 1000e6, 2024: 1000e6}) == [700] * 4


def _sums(costs, profit):
    return [year(tag, y, v) for tag, line in (("CostsAndExpenses", costs), ("OperatingIncomeLoss", profit)) for y, v in line.items()]


YEARS = range(2022, 2026)


def _sales_beside(contracts, stated, costs, quoted=np.nan):
    """The newest year's sales, with an operating profit of 100."""
    rows = [year(tag, y, v) for y in YEARS for tag, v in ((CONTRACTS, contracts), ("Revenues", stated), ("NetIncomeLoss", 100e6))]
    return latest(filed(*rows, *_sums({y: costs for y in YEARS}, {y: 100e6 for y in YEARS})), np.nan, np.nan, quoted)["revenue"]


def test_the_total_is_the_one_that_costs_and_profit_add_up_to():
    assert _sales_beside(900e6, 1000e6, 900e6) == 1000
    assert _sales_beside(900e6, 1000e6, 800e6) == 900  # Hasbro's total counts sales between its own parts
    assert _sales_beside(900e6, 1000e6, 900e6, quoted=900e6) == 1000  # Yahoo leaves the taxes out of Centene's premiums
    assert _sales_beside(900e6, 1000e6, 300e6, quoted=900e6) == 900  # nothing adds up, so the other source decides


def test_one_year_with_a_proof_of_its_own_is_corrected():
    known = pit.known_on(filed(*(year(CONTRACTS, y, 900e6) for y in YEARS), year("Revenues", 2023, 1000e6), *_sums({2023: 900e6}, {2023: 100e6})), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in YEARS]).tolist() == [900e6, 1000e6, 900e6, 900e6]


def test_the_sums_of_an_older_report_do_not_undo_a_restated_year():
    """Kohl's first stated 19,095 million for 2017, and 20,084 a year later under new rules. The gross profit beside the first one was never stated again."""
    rows = [year(CONTRACTS, y, 20084e6, "2026-02-10") for y in YEARS] + [year("SalesRevenueNet", 2022, 19095e6), year("CostOfGoodsSold", 2022, 12176e6), year("GrossProfit", 2022, 6919e6)]
    known = pit.known_on(filed(*rows), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in YEARS]).tolist() == [20084e6] * 4


def test_a_restated_year_does_not_set_the_older_total_aside():
    rows = [year("Revenues", y, v) for y, v in ((2020, 1256e6), (2021, 1355e6), (2022, 1431e6), (2023, 1537e6))]
    rows += [year(CONTRACTS, y, v, "2025-08-20") for y, v in ((2022, 1388e6), (2023, 1471e6))] + [year(CONTRACTS, y, v) for y, v in ((2024, 1553e6), (2025, 1697e6))]
    known = pit.known_on(filed(*rows, *_sums({2022: 1000e6, 2023: 1100e6}, {2022: 388e6, 2023: 371e6})), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in range(2020, 2026)]).tolist() == [1256e6, 1355e6, 1388e6, 1471e6, 1553e6, 1697e6]


def test_the_stated_total_also_comes_first_where_an_older_line_has_the_most_years():
    rows = [year("SalesRevenueNet", y, 880e6) for y in range(2009, 2018)] + [year(CONTRACTS, y, 900e6) for y in range(2018, 2026)] + [year("Revenues", y, 950e6) for y in YEARS]
    known = pit.known_on(filed(*rows), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in range(2009, 2026)]).tolist() == [880e6] * 9 + [900e6] * 4 + [950e6] * 4


def test_rent_beside_the_sales_is_added_where_the_total_is_missing():
    rows = [year(tag, y, v) for y in YEARS for tag, v in ((CONTRACTS, 900e6), ("OperatingLeaseLeaseIncome", 200e6))] + [year("Revenues", y, 1100e6) for y in (2024, 2025)]
    known = pit.known_on(filed(*rows), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in YEARS]).tolist() == [1100e6] * 4


def test_a_line_that_is_known_to_be_no_total_is_not_read():
    facts = {"cik": 1060391, "facts": {"us-gaap": {tag: {"units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "filed": "2026-02-18", "val": value, "form": "10-K"}]}} for tag, value in (("Revenues", 19027e6), (CONTRACTS, 16591e6))}}}
    assert set(pit.tidy_facts(facts)["tag"]) == {CONTRACTS}
    assert set(pit.tidy_facts(facts | {"cik": 1})["tag"]) == {CONTRACTS, "Revenues"}


def test_a_stated_year_is_never_replaced_by_a_mislabeled_quarter():
    """Carpenter's report for 2023 gives 1,836 million for the last quarter, which was 758, beside the right year of 2,550."""
    nine, last, whole = (pit.Fact(*days, 400, val) for days, val in (((0, 273), 1792.1e6), ((274, 365), 1836.3e6), ((0, 365), 2550.3e6)))
    fixed = {CONTRACTS: statements.fix_fourth_quarters({CONTRACTS: [nine, last, whole]})[CONTRACTS]}
    assert fixed[CONTRACTS] == [nine, whole]
    assert statements.quarter(fixed[CONTRACTS], 365) == pytest.approx(758.2e6)


def test_a_restated_year_is_not_mixed_with_months_that_were_not_restated():
    """Crown Castle sold a business: 2023 was restated as a year only, and the fourth quarter had sales below zero."""
    def line(start, end, filed_on, val):
        return ("Revenues", start, end, filed_on, val)
    facts = filed(
        line("2023-01-01", "2023-09-30", "2023-11-01", 5300e6), line("2023-01-01", "2023-12-31", "2024-02-20", 7000e6),
        line("2023-01-01", "2023-12-31", "2026-02-20", 4700e6), line("2024-01-01", "2024-09-30", "2024-11-01", 3000e6),
    )
    known = pit.known_on(facts, "2027-01-01")
    end = pit.day("2023-12-31")
    assert statements.quarter(known["Revenues"], end) == -600e6
    assert statements.quarter(statements.first_versions(facts, known, end)["Revenues"], end) == 1700e6
    both = filed(*facts.itertuples(index=False, name=None), line("2023-01-01", "2023-09-30", "2024-11-01", 3500e6))
    known = pit.known_on(both, "2027-01-01")
    assert statements.quarter(statements.first_versions(both, known, end)["Revenues"], end) == 1200e6
    stated = filed(*facts.itertuples(index=False, name=None), line("2023-10-01", "2023-12-31", "2026-02-20", 1150e6))  # as in Callaway's report for 2025
    known = pit.known_on(stated, "2027-01-01")
    assert statements.quarter(statements.first_versions(stated, known, end)["Revenues"], end) == 1150e6


def test_a_fourth_quarter_takes_the_version_that_fits_the_quarters_beside_it():
    assert statements.fitting(1752, 5112, [5704, 5258, 5519]) == 5112  # Occidental 2025: the year was without the chemicals, the nine months with them
    assert statements.fitting(1674, -573, [1710, 1690, 1667]) == 1674  # Crown Castle 2023: the year was restated later
    assert statements.fitting(9758, 9000, [8925, 9322, 9900]) == 9758  # both fit: as first reported
    assert statements.fitting(2928, 6248, [5209, 5597, 5898]) == 6248  # Johnson Controls 2024: the nine months were restated after the year
    assert statements.fitting(31180, 28367, [28247, 27443, 29040]) == 28367  # Bank of America 2025, as its own report of the quarter says
    assert statements.fitting(145.1, 225.1, [134.1, 377.6, 206.0]) == 145.1  # Madison Square Garden 2025
    assert np.isnan(statements.fitting(206.7, 137.4, [118.2]))
    assert statements.fitting(4642, 3118, [3375]) == 4642  # Markel 2023: gains on its stocks
    assert statements.fitting(-50, -50, [300, 310, 290]) == -50  # nothing was restated, so an insurer's loss stays
    assert np.isnan(statements.fitting(-50, 2000, [300, 310, 290]))


def test_a_brokers_sales_are_what_is_left_after_the_interest_it_pays():
    rows = [year(tag, y, v) for y in YEARS for tag, v in (("Revenues", 1000e6), ("RevenuesNetOfInterestExpense", 800e6), ("InterestExpense", 200e6), (CONTRACTS, 600e6))]
    known = pit.known_on(filed(*rows), "2027-01-01")
    ends = [pit.day(f"{y}-12-31") for y in YEARS]
    assert history.revenue_series(known, ends).tolist() == [800e6] * 4
    # Where more than interest comes off, such as loans that went bad, the stated total stays.
    other = pit.known_on(filed(*(year(*row[:1], int(row[2][:4]), 50e6) if row[0] == "InterestExpense" else row for row in rows)), "2027-01-01")
    assert history.revenue_series(other, ends).tolist() == [1000e6] * 4


def test_a_total_set_aside_still_fills_a_year_that_has_no_other():
    rows = [year(CONTRACTS, y, v) for y, v in ((2023, 800e6), (2024, 900e6), (2025, 950e6))]
    rows += [year("Revenues", y, v) for y, v in ((2022, 700e6), (2023, 800e6), (2024, 1100e6), (2025, 1200e6))]
    known = pit.known_on(filed(*rows, *_sums({2024: 800e6, 2025: 850e6}, {2024: 100e6, 2025: 100e6})), "2027-01-01")
    assert history.revenue_series(known, [pit.day(f"{y}-12-31") for y in YEARS]).tolist() == [700e6, 800e6, 900e6, 950e6]


def test_a_quarter_comes_from_the_same_line_as_its_year():
    """General Electric's total counts its insurance. One quarter of 2023 came from the line without it."""
    quarter_of = lambda tag, value: (tag, "2025-07-01", "2025-09-30", "2025-11-01", value)  # noqa: E731
    known = pit.known_on(filed(year(CONTRACTS, 2025, 3400e6), year("Revenues", 2025, 3700e6), quarter_of(CONTRACTS, 846e6), quarter_of("Revenues", 930e6)), "2027-01-01")
    ends, years = [pit.day("2025-09-30")], [pit.day("2025-12-31")]
    assert statements.by_the_years_line([846e6], known, ends, years, [3700e6]).tolist() == [930e6]
    assert statements.by_the_years_line([846e6], known, ends, years, [3400e6]).tolist() == [846e6]
    assert statements.by_the_years_line([800e6], known, ends, years, [9000e6]).tolist() == [800e6]  # the year comes from no single line


def test_a_sum_below_zero_does_not_fill_a_year_without_sales():
    rows = [year("SalesRevenueNet", y, 900e6) for y in (2013, 2015, 2016, 2017)] + [year("Revenues", 2014, -116e6)]
    known = pit.known_on(filed(*rows), "2027-01-01")
    assert np.isnan(history.revenue_series(known, [pit.day(f"{y}-12-31") for y in range(2013, 2018)])[1])


def test_the_latest_twelve_months_come_from_the_same_line_as_the_years():
    """Chevron's years held its other income, and the twelve months after them didn't, because the price provider leaves it out."""
    rows = [year(tag, y, v) for y in YEARS for tag, v in ((CONTRACTS, 900e6), ("Revenues", 950e6))]
    rows += [(tag, start, end, on, v) for tag, size in ((CONTRACTS, 1), ("Revenues", 1.05)) for start, end, on, v in (
        ("2025-01-01", "2025-09-30", "2025-11-01", 675e6 * size), ("2026-01-01", "2026-09-30", "2026-11-01", 750e6 * size))]
    rows += [("NetIncomeLoss", start, end, on, 10e6) for _, start, end, on, _ in rows[:]]
    table = statements.build(filed(*rows), "2027-01-01", quoted_revenue=975e6)
    assert table.set_index("kind").loc["ttm", "revenue"] == pytest.approx(950 + 787.5 - 708.75)


def test_earnings_per_share_of_a_new_listing_are_profit_divided_by_shares():
    first = [(tag, "2026-01-01", "2026-09-30", "2026-11-01", v) for tag, v in (("NetIncomeLoss", -40e6), (EPS, -0.4))]
    count = [(SHARES, "2026-07-01", "2026-09-30", "2026-11-01", 100e6), year(SHARES, 2025, 10e6)]
    loss = [year("NetIncomeLoss", y, -100e6) for y in (2024, 2025)] + [nine_months("NetIncomeLoss", 2025, -90e6)]
    facts = filed(*first, *count, *loss, year(EPS, 2025, -10.0), nine_months(EPS, 2025, -12.0))
    found = tables.pick(statements.build(facts, TODAY), statements.LATEST)["eps"].iloc[-1]
    assert found == pytest.approx(-0.5)  # not -10 - 0.4 + 12


def test_twelve_months_across_a_sold_business_stay_blank():
    # Honeywell: nine months of 2025 were restated from 30.6 to 14.7 billion after it split, but the year was not.
    ytd = [("Revenues", "2026-01-01", "2026-09-30", "2026-10-22", 780e6), ("Revenues", "2025-01-01", "2025-09-30", "2026-10-22", 380e6)]
    third = [("Revenues", "2026-07-01", "2026-09-30", "2026-10-22", 130e6), ("NetIncomeLoss", "2026-01-01", "2026-09-30", "2026-10-22", 100e6)]
    third += [("Revenues", f"2026-{a}", f"2026-{b}", "2026-08-01", 325e6) for a, b in QUARTER_ENDS[:2]]
    periods = statements.build(company(*ytd, *third), TODAY)
    newest = tables.pick(periods, statements.LATEST).iloc[-1]
    assert np.isnan(newest["revenue"])
    assert newest["netIncome"] == pytest.approx(132 + 100 - 88)  # profit was not restated
    quarter = tables.pick(periods, statements.QUARTER).set_index("periodEnd")["revenue"]
    assert quarter["2025-12-31"] == pytest.approx(330)  # the year less the nine months as they were reported with it


def test_a_small_restatement_keeps_the_twelve_months():
    ytd = [("Revenues", "2026-01-01", "2026-09-30", "2026-10-22", 800e6), ("Revenues", "2025-01-01", "2025-09-30", "2026-10-22", 760e6)]
    newest = tables.pick(statements.build(company(*ytd), TODAY), statements.LATEST).iloc[-1]
    assert newest["revenue"] == pytest.approx(330 + 800)


def test_shares_of_one_class_or_before_a_break_give_no_profit_per_share():
    periods = pd.DataFrame({"kind": ["year"] * 4, "periodEnd": [738000 + 365 * n for n in range(4)], "shares": [4429e6, 4143e6, 368e6, 362e6]})
    assert statements._other_shares(periods, 340e6).tolist() == [True, True, False, False]  # Sirius XM
    assert statements._other_shares(periods, 3.4e9).all()  # Shift4: the reports count one class only
    assert not statements._other_shares(periods.assign(shares=[100e6, 110e6, 90e6, 300e6]), 290e6).any()
    assert not statements._other_shares(periods, np.nan).iloc[2:].any()


def test_a_last_quarter_above_the_nine_months_before_stays_a_quarter_if_the_two_make_the_year():
    fact = statements.pit.Fact
    fields = lambda start, end, value: fact(**{**dict.fromkeys(fact._fields), "start": start, "end": end, "val": value})
    nine, last, year = fields(0, 273, 107.0), fields(274, 365, 306.0), fields(0, 365, 413.0)
    assert statements.fix_fourth_quarters({"Revenues": [nine, last, year]})["Revenues"] == [nine, last, year]  # Tesla in 2012
    whole = fields(274, 365, 413.0)
    assert statements.fix_fourth_quarters({"Revenues": [nine, whole]})["Revenues"] == [nine, whole._replace(start=0)]


def moved_its_year():
    """The same company after its year moved from December to January: a January on its own, and then quarters that end in April and July."""
    rows = [("NetIncomeLoss", "2026-01-01", "2026-01-31", "2026-06-05", 5e6)]
    for start, end, sales, profit in (("2026-02-01", "2026-04-30", 300e6, 41e6), ("2026-05-01", "2026-07-31", 310e6, 43e6)):
        rows += [("Revenues", start, end, "2026-09-05", sales), ("NetIncomeLoss", start, end, "2026-09-05", profit), day("Assets", end, 2500e6, "2026-09-05")]
    return company(*rows)


def test_a_company_that_moved_its_fiscal_year_keeps_its_newest_quarters():
    table = statements.build(moved_its_year(), TODAY)
    quarter = table[table["kind"].eq("quarter")].set_index("periodEnd")
    assert list(quarter.index[-4:]) == ["2025-09-30", "2025-12-31", "2026-04-30", "2026-07-31"]
    assert list(quarter["revenue"].iloc[-2:]) == [300.0, 310.0] and quarter["assets"].iloc[-1] == 2500.0


def test_quarters_with_a_gap_are_not_added_up_to_twelve_months():
    table = statements.build(moved_its_year(), TODAY)
    assert not table["kind"].eq("ttm").any()
    ends = table.loc[table["kind"].eq("quarter"), "periodEnd"]
    assert list(statements.four_in_a_row(ends))[-3:] == [True, False, False]


def test_a_past_taken_over_from_another_company_is_not_joined_to_its_quarters():
    other = filed(("NetIncomeLoss", "2025-08-01", "2026-07-31", "2026-09-05", 90e6))
    table = statements.build(pd.concat([moved_its_year(), other], ignore_index=True), TODAY)
    assert table["periodEnd"].max() == "2025-12-31"


def test_a_part_of_the_amortization_is_not_shown_as_the_total():
    # Intel from 2015 to 2019: "DepreciationAndAmortization" held $200 million, beside $9,204 million of depreciation alone.
    def found(*rows):
        known, end = pit.known_on(filed(*rows), "2026-03-01"), pd.Timestamp("2025-12-31").toordinal()
        return statements.one_year(known, end)["depreciation"]

    alone, part = year("Depreciation", 2025, 9204e6), year("DepreciationAndAmortization", 2025, 200e6)
    sales = year("Revenues", 2025, 71965e6)
    assert found(sales, alone, part, year("AmortizationOfIntangibleAssets", 2025, 1622e6)) == 10826e6
    assert found(sales, alone, year("DepreciationDepletionAndAmortization", 2025, 457e6), year("DepreciationAndAmortization", 2025, 9900e6)) == 9900e6  # McDonald's
    assert found(alone, year("DepreciationAndAmortization", 2025, 9000e6)) == 9000e6  # only a little less: without a sold business
    assert found(year("Depreciation", 2025, 9204e12), part) == 200e6  # filed in the wrong units
    assert np.isnan(found(year("Revenues", 2025, 10e9), alone, part))  # most of the sales: all past years together, so neither is trusted


def test_a_sum_that_is_only_close_proves_nothing():
    # Bristow in 2023: costs and profit before tax came within 0.1% of one line of its sales, by chance.
    known = pit.known_on(filed(
        year("Revenues", 2025, 1297.429e6), year(history.CONTRACTS, 2025, 1263.855e6), year("CostsAndExpenses", 2025, 1244.955e6), year(history.PRETAX, 2025, 18.012e6),
    ), "2026-03-01")
    assert history.revenue_series(known, [pd.Timestamp("2025-12-31").toordinal()]) == [1297.429e6]


def test_both_parts_of_a_banks_total_come_from_the_same_version():
    def rows(tag, whole, nine, later):
        return [
            (tag, "2024-01-01", "2024-09-30", "2024-11-04", nine), (tag, "2024-01-01", "2024-12-31", "2025-02-27", whole),
            (tag, "2024-01-01", "2024-09-30", "2025-10-31", later),
        ]

    # Goldman Sachs moved $762 million from interest to other income in the nine months of 2024. Of the larger line that was too little to notice.
    facts = filed(*rows("InterestIncomeExpenseNet", 8056e6, 6473e6, 5711e6), *rows("NoninterestIncome", 45456e6, 33170e6, 33932e6))
    known, end = pit.known_on(facts, "2026-03-01"), pd.Timestamp("2024-12-31").toordinal()
    mended = statements.first_versions(facts, known, end)
    nine = [next(f.val for f in mended[tag] if 260 < f.end - f.start < 290) for tag in history.BANK_REVENUE]
    assert sum(nine) == 39643e6  # its sales of the nine months, in either version


def test_a_year_stated_again_after_its_nine_months_goes_with_them():
    # Agilon Health 2023: the annual report was without the business it had sold, and the nine months followed in November 2024.
    tag = "Revenues"
    rows = [(tag, "2023-01-01", "2023-09-30", "2023-11-02", 3500.9e6), (tag, "2023-01-01", "2023-12-31", "2024-02-27", 4316.4e6), (tag, "2023-01-01", "2023-09-30", "2024-11-07", 3260.3e6)]
    end = pd.Timestamp("2023-12-31").toordinal()

    def fourth(facts):
        return statements.quarter(statements.first_versions(facts, pit.known_on(facts, "2026-03-01"), end)[tag], end)

    assert fourth(filed(*rows, (tag, "2023-01-01", "2023-12-31", "2025-02-25", 4316.4e6))) == pytest.approx(1056.1e6)
    assert fourth(filed(*rows)) == pytest.approx(815.5e6)  # not known yet whether the year goes with them, so as first reported


def test_sales_that_stand_out_from_steady_quarters():
    assert statements.stands_out(1239, [2028, 2167, 2257])  # BrightSpring Health 2023, right 2,375
    assert not statements.stands_out(2375, [2028, 2167, 2257])
    assert not statements.stands_out(900, [134, 377, 206])  # a business with seasons
    assert not statements.stands_out(900, [300, 310])


def test_a_last_quarters_cost_below_zero_is_blank():
    rows = []
    for y in (2024, 2025):
        rows += [year("Revenues", y, 1000e6), nine_months("Revenues", y, 700e6), year("CostOfRevenue", y, 300e6), nine_months("CostOfRevenue", y, 500e6), year("NetIncomeLoss", y, 90e6)]
        rows += quarters("Revenues", y, [200e6, 240e6, 260e6]) + quarters("CostOfRevenue", y, [150e6, -20e6, 170e6])
    found = statements.build(filed(*rows), "2026-03-01")
    costs = found[found["kind"].eq(statements.QUARTER)].set_index("periodEnd")["costOfSales"]
    assert np.isnan(costs["2025-12-31"]) and costs["2025-06-30"] == -20  # the second is as the company states it


def test_a_part_larger_than_all_assets_is_left_out():
    sheet = dict.fromkeys((*statements.BALANCES, "paidIn", "debt", "revenue"), np.nan) | {"assets": 1145.0, "equity": 572.0, "currentAssets": 710.0, "cash": 159613.0}  # Interparfums, 2021
    found = statements._of_one_company(sheet)
    assert np.isnan(found["cash"]) and found["currentAssets"] == 710 and found["assets"] == 1145


def test_an_empty_shell_beside_the_cash_of_the_company_it_took_public_leaves_no_balance_sheet():
    shell = dict.fromkeys((*statements.BALANCES, "paidIn", "debt", "revenue"), np.nan) | {"assets": 0.005, "equity": -10.0, "currentAssets": 0.6, "cash": 0.3, "revenue": 3.0}
    found = statements._of_one_company(shell)
    assert np.isnan([found[name] for name in ("assets", "equity", "cash")]).all() and found["revenue"] == 3


def test_a_last_quarter_below_zero_that_no_report_states_is_blank():
    facts = company()
    facts.loc[facts["tag"].eq("Revenues") & facts["end"].eq("2025-12-31"), "val"] = 700e6  # without a business that the nine months still have
    table = statements.build(facts, TODAY).set_index(["kind", "periodEnd"])
    assert np.isnan(table.loc[("quarter", "2025-12-31"), "revenue"]) and table.loc[("year", "2025-12-31"), "revenue"] == 700


def test_a_banks_quarter_can_be_below_zero():
    facts = company()
    facts.loc[facts["tag"].eq("Revenues") & facts["end"].eq("2025-12-31"), "val"] = 700e6
    bank = facts[facts["tag"].eq("Revenues")].assign(tag="NoninterestIncome")
    table = statements.build(pd.concat([facts, bank]), TODAY).set_index(["kind", "periodEnd"])
    assert table.loc[("quarter", "2025-12-31"), "revenue"] < 0  # as Truist's second quarter of 2024
