import numpy as np
import pandas as pd

import long_record


def past(sales, first=None, profit=None, debt=None, bank=False):
    count = len(sales)
    return pd.DataFrame({
        "yearEnd": pd.to_datetime([f"{2010 + at}-12-31" for at in range(count)]), "bank": bank,
        "sales": sales, "salesFirst": first or sales,
        "netIncome": profit or [1e8] * count, "netIncomeFirst": profit or [1e8] * count, "debt": debt or [0.0] * count,
    })


def statements(table, **other):
    return pd.DataFrame({"periodEnd": table["yearEnd"], "revenue": table["sales"] / 1e6, "netIncome": table["netIncome"] / 1e6, "debt": table["debt"] / 1e6, **other})


GROWING = [1e9 * 1.1 ** at for at in range(11)]


def test_says_how_fast_sales_grew_and_how_often_they_fell():
    table = past(GROWING)
    page = long_record.page(table, statements(table))
    assert "<h3>Sales grew 10% a year since 2010.</h3>" in page and "Rose in each of 10 years." in page
    assert "It made a profit in every year since 2010." in page
    assert "It has no loans or bonds on its balance sheet since 2010." in page
    assert "No sales or profit figure here was changed" in page


def test_a_short_past_has_no_tab():
    table = past(GROWING[:7])
    assert long_record.page(table, statements(table)) == ""
    assert long_record.page(past([]), statements(past([]))) == ""


def test_later_changes_are_counted_and_the_first_figure_is_shown():
    table = past(GROWING, first=[*GROWING[:-1], GROWING[-1] * 0.93])
    page = long_record.page(table, statements(table))
    assert "1 of these figures was changed" in page and page.count("<small>first") == 1


def test_no_growth_is_shown_over_years_that_cannot_be_compared():
    table = past(GROWING, first=[value * 1.5 for value in GROWING])
    page = long_record.page(table, statements(table))
    assert "a year since" not in page and "measured fairly" in page


def test_a_figure_that_differs_from_the_other_tabs_is_left_out():
    table = past(GROWING)
    page = long_record.page(table, statements(table).assign(revenue=5.0))
    assert ">Sales: <b>" not in page and ">Net Profit: <b>" in page


def test_a_banks_debt_is_left_out_and_a_blank_stays_blank():
    debt = [1e9] * 10 + [np.nan]
    table = past(GROWING, debt=debt, bank=True)
    assert "Loans and Bonds" not in long_record.page(table, statements(table))
    table = past(GROWING, debt=debt)
    page = long_record.page(table, statements(table))
    assert "<b>$1.0B</b> in 2019" in page and "not clear from its reports" in page and "n/a" in page


def test_losses():
    table = past(GROWING, profit=[-1e8, *[1e8] * 10])
    page = long_record.page(table, statements(table))
    assert "It made a loss in 1 of 11 years." in page and "It was $100M, in 2010." in page and 'class="below told"' in page


def test_growth_starts_where_the_years_became_comparable():
    table = past(GROWING, first=[GROWING[0], GROWING[1] * 0.8, *GROWING[2:]])
    page = long_record.page(table, statements(table))
    assert "Sales grew 10% a year since 2011." in page and "Rose in each of 9 years." in page


def test_a_newer_year_comes_from_the_statements():
    table = past(GROWING)
    page = long_record.page(table[:-1], statements(table))
    assert "Rose in each of 10 years." in page and "Dec 2020" in page


def test_the_worst_year_is_named_and_stands_out():
    sales = [*GROWING[:5], GROWING[4] * 0.8, *GROWING[6:]]
    table = past(sales, debt=[1e9, 3e9, *[2e9] * 9])
    page = long_record.page(table, statements(table))
    assert "Fell in 1 of 10 years: 2015, by 20%." in page and "Loans and bonds were highest in 2011, at $3.0B." in page
    assert 'class=" told" title="Dec 2015' in page and 'class=" told" title="Dec 2011' in page


def test_a_long_record_also_tells_the_past_ten_years():
    slowed = [1e9 * 1.2 ** at for at in range(7)]
    slowed += [slowed[-1] * 1.03 ** at for at in range(1, 11)]
    assert long_record.sentence("sales", past(slowed)[["yearEnd", "sales"]].rename(columns={"sales": "value"})).startswith("Grew 9% a year since 2010, and 3% a year over the past ten. ")
    steady = [1e9 * 1.1 ** at for at in range(17)]
    assert "past ten" not in long_record.sentence("sales", past(steady)[["yearEnd", "sales"]].rename(columns={"sales": "value"}))
    falling = [*slowed[:7], *(slowed[6] * .95 ** at for at in range(1, 11))]
    assert "shrank 5% a year over the past ten" in long_record.sentence("sales", past(falling)[["yearEnd", "sales"]].rename(columns={"sales": "value"}))
