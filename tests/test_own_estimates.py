"""BullArrow's own estimates: which of them are shown, and what stands beside them."""

import re

import numpy as np
import pandas as pd
import pytest

import company_panels as panels
import own_estimates

TODAY = pd.Timestamp("2026-12-27")


def own(**changes):
    return pd.Series({
        "ticker": "X", "reportFiled": "2026-10-30", "quartersKnown": 3, "lastFullYearEnd": "2025-12-31", "lastSales": 1e9, "lastProfit": 1e8,
        "sales1Low": 1.0e9, "sales1Middle": 1.1e9, "sales1High": 1.2e9, "sales2Low": 1.0e9, "sales2Middle": 1.2e9, "sales2High": 1.4e9,
        "profit1Low": 8e7, "profit1Middle": 1.2e8, "profit1High": 1.5e8, "profit2Low": 5e7, "profit2Middle": 1.3e8, "profit2High": 2e8, **changes})


def periods(**changes):
    last = {"kind": "quarter", "periodEnd": pd.Timestamp("2026-09-30"), "revenue": 280.0, "netIncome": 30.0, "shares": 50.0, "eps": 0.6, **changes}
    return pd.DataFrame([{"kind": "year", "periodEnd": pd.Timestamp("2025-12-31"), "revenue": 1000.0, "netIncome": 100.0, "shares": 50.0, "eps": 2.0}, last])


def analysts(**changes):
    return pd.Series({"thisEnd": "2026-12-31", "lastSales": 1e9, "thisSales": 1.15e9, "nextSales": 1.5e9, "thisEps": 2.5, "nextEps": 2.8, "soonEnd": "2026-12-31", **changes})


def test_ours_beside_the_analysts():
    found = own_estimates.shown(own(), periods(), analysts(), TODAY)
    this, following = found.years
    assert (this.name, following.name) == ("FY 2026", "FY 2027") and found.per_share and not found.behind
    assert this.sales.middle == 1.1e9 and this.sales.analysts == 1.15e9
    assert this.profit.middle == pytest.approx(2.4) and this.profit.analysts == 2.5
    assert (this.sales.miss, this.profit.miss) == own_estimates.TEST[1, 3][:2] and following.sales.miss == own_estimates.TEST[2, 3][0]


def test_estimates_that_are_not_shown():
    def hidden(own_row=None, table=None, theirs=None, today=TODAY):
        return own_estimates.shown(own() if own_row is None else own_row, periods() if table is None else table, analysts() if theirs is None else theirs, today) is None

    assert own_estimates.shown(None, periods(), analysts(), TODAY) is None and hidden(table=pd.DataFrame())
    assert hidden(today=pd.Timestamp("2027-06-01"))  # too old
    assert hidden(own(lastSales=1.2e9))  # other sales than on the page
    assert hidden(own(lastFullYearEnd="2024-12-31"))  # a newer full year is out
    assert hidden(theirs=analysts(thisEnd="2027-12-31"))  # analysts have moved on, so the result is out
    assert hidden(theirs=analysts(thisSales=6e8))  # probably sold a business


def test_figures_that_cannot_be_compared():
    other = own_estimates.shown(own(), periods(), analysts(lastSales=2e9, thisSales=2.3e9), TODAY)
    assert np.isnan(other.years[0].sales.analysts)  # they count something else as sales
    whole = own_estimates.shown(own(), periods(eps=1.2), analysts(), TODAY)  # shares and profit per share don't fit together
    assert not whole.per_share and whole.years[0].profit.middle == 1.2e8 and np.isnan(whole.years[0].profit.analysts)
    loss = own_estimates.shown(own(profit1Low=-9e7, profit1Middle=-5e7, profit1High=1e7), periods(), analysts(), TODAY)
    assert np.isnan(loss.years[0].profit.miss)
    assert own_estimates.shown(own(profit1Middle=np.nan), periods(), analysts(), TODAY).years[0].profit is None
    assert own_estimates.shown(own(lastProfit=3e8), periods(), analysts(), TODAY).years[0].profit is None


def test_a_company_without_analysts():
    alone = own_estimates.shown(own(), periods(), None, TODAY)
    assert np.isnan(alone.years[0].sales.analysts) and alone.years[0].sales.middle == 1.1e9


def test_a_newer_quarter_is_out():
    assert own_estimates.shown(own(quartersKnown=2), periods(), analysts(), TODAY).behind


def test_the_table():
    this = own_estimates.shown(own(), periods(), analysts(), TODAY).years[0]
    text = re.sub("<[^>]+>", "|", panels._own_table("Sales", "$ billion", [(this.name, this.sales)], 1e9, "{:,.2f}"))
    assert [part for part in text.split("|") if part] == ["Sales", "$ billion", "Ours", "Our Range", "Analysts", "Usual Miss", "FY 2026", "1.10", "1.00 to 1.20", "1.15", "1.5%"]


def test_the_counts_of_the_comparison_add_up():
    record = own_estimates.AGAINST
    assert record["analystsCloser"] + record["oursCloser"] + record["even"] == 100
