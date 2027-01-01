"""The Long Term and Ratios tabs of a US stock, and the tiny charts beside the rows: what they say, and what they leave out."""

import numpy as np
import pandas as pd
import pytest

import filed_history as history
import long_view
import ratio_view
import statement_tables as tables
import trend
from test_filed_history import packed, years_of


def yearly(rates, start=100.0):
    """Revenue that grows by these rates, by the day each year ended."""
    values = start * np.cumprod([1, *(1 + rate for rate in rates)])
    return pd.Series(values, pd.date_range("2010-12-31", periods=len(values), freq="YE"))


def filed(sales, **more):
    return packed(years_of(1, 2025 - len(sales) + 1, sales, **more))


@pytest.mark.parametrize(("rates", "said"), [
    ([.13] * 10 + [.03] * 4 + [.15], "Yes. Growth slowed over the last 5 years, but it picked up last year."),  # a good year and slower growth are both told
    ([.13] * 10 + [.05] * 5, "Yes. Growth slowed over the last 5 years."),
    ([.13] * 10 + [.05] * 4 + [-.02], "Yes. Growth slowed over the last 5 years, and revenue fell last year."),
    ([.03] * 10 + [.2] * 4 + [.01], "Yes. Growth got faster over the last 5 years, but slowed last year."),
    ([.06] * 15, "Yes. Growth has been about the same over the last 5 years."),
    ([.06] * 10 + [-.03] * 4 + [.04], "Yes. Revenue grew over 15 years, but shrank over the last 5. It grew last year."),
    ([-.05] * 10 + [.06] * 4 + [-.05], "No. Revenue is lower than 15 years ago, though it grew over the last 5. It fell last year."),
    ([.3] * 6 + [.1], "Yes. Revenue grew over 7 years, but more slowly last year."),
])
def test_the_answer_covers_the_long_run_the_last_five_years_and_the_last_year(rates, said):
    assert long_view.sentence("Some", yearly(rates))[0] == f"Has Some really grown? {said}"


def test_the_figures_behind_the_answer():
    assert long_view.sentence("Some", yearly([.06] * 15))[1] == "Revenue grew 6% a year over 15 years, 6% a year over the last 5, and 6% in the last year."
    assert long_view.sentence("Some", yearly([.06] * 14 + [-.02]))[1].endswith("grew 4% a year over the last 5, and fell 2% in the last year.")
    assert long_view.sentence("Some", yearly([.1] * 3)) == ("", "")
    broken = yearly([.06] * 15)
    broken.iloc[-1] = np.nan
    assert long_view.sentence("Some", broken) == ("", "")


def test_growth_from_a_loss_or_from_almost_nothing_is_not_stated():
    profit = yearly([.1] * 15)
    assert long_view.rate("Net Income", profit, 5) == pytest.approx(.1)
    profit.iloc[-6] = -5
    assert np.isnan(long_view.rate("Net Income", profit, 5))
    profit.iloc[-6] = 1
    assert np.isnan(long_view.rate("Net Income", profit, 5))
    assert np.isnan(long_view.rate("Net Income", profit, 20))


def test_a_loss_is_the_worst_year_and_counts_as_a_fall():
    known = long_view.figures(filed([100e6] * 8, netIncome=[5e6, 6e6, -2e6, 3e6, 4e6, 5e6, 6e6, 7e6]), bank=False)
    _, _, worst, fell, _ = next(line for line in long_view.lines(known) if line[0] == "Net Income")
    assert worst == ("Loss", "2020") and fell == (1, 7)
    assert "a loss in 1 of the 8 years" in long_view.more(known)


def test_shares_that_jumped_and_businesses_that_were_sold_are_not_compared():
    known = long_view.figures(filed([100e6] * 8, netIncome=[5e6] * 8, shares=[1e6, 1e6, 1e6, 20e6, 20e6, 20e6, 20e6, 20e6]), bank=False)
    assert known["Shares"].isna().tolist() == [True] * 3 + [False] * 5
    sold = filed([200e6] * 6 + [80e6, 90e6], netIncome=[5e6] * 8)
    sold.loc[sold["end"].dt.year.eq(2024), "salesFirst"] = 180e6
    assert long_view.page("Some", sold, False) == "" and "can't be stated fairly" in long_view.page("Some", sold, False, "<table></table>")


def test_the_tab_escapes_names_and_needs_six_years():
    page = long_view.page("A <b>", filed([100e6 * 1.1 ** at for at in range(12)], netIncome=[5e6] * 12), False, "<table></table>")
    assert "A &lt;b&gt;" in page and "<th scope=\"col\">10 Years</th>" in page and "15 Years" not in page and "Show Every Year" in page
    assert long_view.page("Some", filed([100e6] * 4, netIncome=[5e6] * 4), False) == ""


def ratios(latest=False, **rows):
    count = len(next(iter(rows.values())))
    ends = list(pd.date_range("2015-12-31", periods=count, freq="YE"))
    units = {"Inventory Days": tables.DAYS, "Net Margin %": tables.PERCENT, "Borrowings to Equity": tables.TIMES}
    groups = {"Inventory Days": "Main Ratios", "Net Margin %": "How Well It Earns", "Borrowings to Equity": "Safety"}
    return tables.Table([*ends[:-1], "TTM"] if latest else ends, [tables.Row(name.replace("_", " "), list(values), units[name], group=groups[name], about="About it") for name, values in rows.items()], [])


def test_the_ratio_furthest_from_its_own_past_is_told_with_what_it_does_not_prove():
    sheet = ratio_view.american(ratios(**{"Inventory Days": [9, 10, 9, 8, 9, 10, 9, 9, 10, 9, 22], "Net Margin %": [.2] * 10 + [.21]}))
    said, means = ratio_view.story(sheet, "Some")
    assert said == "The biggest change: products now wait 22 days to be sold, up from 9 a year ago."
    assert means.startswith("It's the highest since at least 2015.") and "can't tell which" in means
    calm = ratio_view.american(ratios(**{"Net Margin %": [.2] * 10 + [.21]}))
    assert ratio_view.story(calm, "Some")[0] == "No ratio of Some is far from what is usual for it."


def test_the_season_is_no_change():
    """A shop has more in stock in autumn than at the end of its year, so the newest quarter isn't compared with ends of years."""
    sheet = ratio_view.american(ratios(latest=True, **{"Inventory Days": [90] * 10 + [150]}))
    assert ratio_view.story(sheet, "Some")[0].startswith("No ratio")
    sheet = ratio_view.american(ratios(latest=True, **{"Inventory Days": [90] * 9 + [140, 150]}))
    assert ratio_view.story(sheet, "Some")[0] == "The biggest change: in the year to Dec 2024, products waited 140 days to be sold, up from 90 a year before."


def test_american_names_main_ratios_first_and_what_is_usual():
    sheet = ratio_view.american(ratios(latest=True, **{"Inventory Days": [9] * 11, "Net Margin %": [.1, .2, .3] + [.2] * 7 + [np.nan], "Borrowings to Equity": [1] * 11}), {"Net Margin": .25})
    assert [(row.label, row.group) for row in sheet.rows] == [("Net Margin", "Main Ratios"), ("Debt to Equity", "Main Ratios"), ("Days to Sell Inventory", "Cash Tied Up"), ("Net Margin", "How Well It Earns"), ("Debt to Equity", "Safety")]
    assert sheet.rows[0].values[-1] == .25 and ratio_view.usual(sheet.rows[0].values) == .2
    assert np.isnan(ratio_view.usual([1, 2, 3, 4]))
    page = ratio_view.page(sheet, "Some", lambda end: f"{end:%b %Y}", pd.Timestamp("2025-09-30"))
    assert '<td class="now">25.0%</td><td class="us">20.0%</td>' in page and "Sep 2025" in page and page.count('type="radio"') == 5


def test_a_tiny_chart_starts_at_zero_and_marks_the_newest():
    picture = trend.bars([10, 20, -10])
    assert picture.count("path") == 2 and trend.NEWEST in picture and '"' not in picture
    assert trend.bars([1, 2]) == trend.bars([0, 0, 0]) == trend.bars([np.nan] * 4) == trend.line([1, np.nan, 2]) == ""
    assert "circle" in trend.line([3, 3, 3]) and "circle" not in trend.line([1, 2, 3, np.nan])
    assert trend.on_row("") == ""
