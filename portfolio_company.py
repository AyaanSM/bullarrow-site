"""A portfolio, or an index, as if it were one company: the visitor's part of every company's sales, profit and debt, added up.

    figures = company_figures(stocks, long_term)
    one = combine(values, figures)        values: what is owned of each company, in money

No Streamlit, no network and no file access. Someone who owns a thousandth of a company owns a thousandth of its sales and
profit. Adding up those parts, and not averaging ratios, is what keeps one tiny or loss-making company from deciding the P/E.

Limits: a company whose figures are missing, in another currency than its price, or that don't fit its own P/E is left
out and named. Funds are left out too, as only their ten largest companies are known. Debt leaves out banks, insurers and other
financial companies, whose debt is their business. One quarter against the same one a year ago can hold a one-time gain.
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

FINANCIAL = "Financials"
QUARTERS = (2, 8)  # a quarter's sales should be about a quarter of the year's. Outside this, the two count different things
FITS = 1.25  # how far the P/E from these figures may be from the published one
LEADS = 0.5  # one company with this share of the sales is worth a sentence


class One(NamedTuple):
    """Each figure can be None, if it can't be worked out or has no meaning. sales, profit and the rest are for one year."""

    companies: tuple
    sales: float
    profit: float
    pe: float | None
    sales_growth: float | None
    profit_growth: float | None
    debt_years: float | None  # how many years of profit the debt is
    leader: str | None  # the company with most of the sales
    leader_share: float


def company_figures(stocks, long_term):
    """One row per company with everything that combine needs. Only companies whose figures fit together are in it."""
    known = stocks.drop_duplicates("ticker").set_index("ticker")
    table = pd.DataFrame({
        "size": known["marketCap"], "sales": known["totalRevenue"], "profit": known["totalRevenue"] * known["profitMargins"],
        "debt": known["totalDebt"].where(known["sector"] != FINANCIAL),
    }).astype(float)
    pe = known["trailingPE"].astype(float)
    ours = table["size"] / table["profit"]
    fits = (ours / pe).between(1 / FITS, FITS) | pe.isna() & (table["profit"] <= 0)
    table = table[fits & (table["size"] > 0) & (table["sales"] > 0)]
    recent = long_term.drop_duplicates("ticker").set_index("ticker").reindex(table.index) if len(long_term) else pd.DataFrame(index=table.index)
    column = lambda name: recent[name].astype(float) if name in recent else pd.Series(np.nan, index=table.index)
    before = column("quarterSales") / (1 + column("quarterSalesGrowth"))
    quarters = pd.DataFrame({
        "quarter": column("quarterSales"), "quarterBefore": before.where(np.isfinite(before)),
        "quarterProfit": column("quarterIncome"), "quarterProfitBefore": column("quarterIncomeYearAgo"),
    })
    # Banks' filings, and a few with a wrong unit, have another kind of sales in the quarter than in the year
    return table.join(quarters.where((table["sales"] / quarters["quarter"]).between(*QUARTERS)))


def _growth(rows, now, before):
    rows = rows.dropna(subset=[now, before])
    earlier = rows[before].sum()
    return float(rows[now].sum() / earlier - 1) if len(rows) and earlier > 0 else None


def combine(values, figures):
    """A One, or None if no company in values has figures. values is a Series of money by ticker."""
    rows = figures.loc[figures.index.intersection(values.index)]
    if rows.empty:
        return None
    parts = values.reindex(rows.index) / rows["size"]
    rows = rows.drop(columns="size").mul(parts, axis=0)
    sales, profit = float(rows["sales"].sum()), float(rows["profit"].sum())
    owing = rows.dropna(subset="debt")
    earned = float(owing["profit"].sum())
    leader = rows["sales"].idxmax()
    share = float(rows.at[leader, "sales"] / sales)
    return One(
        tuple(rows.index), sales, profit, float(values.reindex(rows.index).sum()) / profit if profit > 0 else None,
        _growth(rows, "quarter", "quarterBefore"), _growth(rows, "quarterProfit", "quarterProfitBefore"),
        float(owing["debt"].sum()) / earned if len(owing) and earned > 0 else None, leader if len(rows) > 1 and share >= LEADS else None, share,
    )
