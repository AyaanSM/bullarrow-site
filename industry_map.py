"""The numbers of the industry map on Prices: what the prices, the sales, the warnings and the insiders of each industry say.

No Streamlit, no network and no files. Prices and sales are those of the middle stock among the largest and most-traded ones, so
that neither a giant nor hundreds of tiny companies decide an industry. Warnings and insiders are counted over every company here,
because the few large ones of an industry are too few to count.
"""

import pandas as pd

import price_signals as signals
import research_engine as engine

DAYS = 90  # in which a purchase of an insider counts
LEAST_CHECKED = 10  # companies of an industry with checked reports. The page shows the count beside each share
LARGEST = 3  # companies named for each industry


def industries(table, core, summary, flags, trades, today):
    """One row for each industry with enough large stocks. table has every stock and core the largest ones, both by ticker."""
    groups = signals.group_strength(core[core["sector"].notna() & core["sector"].ne("Unknown")], "industry")
    everyone = table[table["industry"].isin(groups.index)]
    by = everyone.groupby("industry")
    out = pd.DataFrame({
        "sector": core.groupby("industry")["sector"].agg(lambda sectors: sectors.mode().iloc[0]), "stocks": groups["stocks"], "companies": by.size(),
        "week": groups["return1w"], "month": groups["return1m"], "quarter": groups["return3m"], "year": groups["return1y"], "sales": groups["revenueGrowth"],
    }).loc[groups.index]
    by_size = everyone.sort_values("marketCap", ascending=False).groupby("industry")
    out["largest"] = pd.Series({name: rows.index[:LARGEST].tolist() for name, rows in by_size})
    out["warned"], out["checked"] = 0, 0
    if summary is not None:
        has, _ = engine.warned(summary, flags)
        has = has[has.index.isin(table.index[table["sector"].ne(engine.UNCHECKED)])]
        found = has.groupby(table["industry"].reindex(has.index)).agg(["sum", "size"]).reindex(out.index, fill_value=0)
        out["warned"], out["checked"] = found["sum"], found["size"]
    out["bought"] = table["industry"].reindex(list(buyers(table, trades, today))).value_counts().reindex(out.index, fill_value=0)
    return out.astype(dict.fromkeys(("stocks", "companies", "warned", "checked", "bought"), int))


def buyers(table, trades, today):
    """The companies of which an insider bought shares in the past DAYS."""
    recent = engine.insider_companies(trades, table, today, DAYS)
    return set(recent.loc[recent["kind"].eq("Buy"), "ticker"])


def usual(table, summary, flags, trades, today):
    """The share of all checked companies with a warning, and of all companies with a purchase by an insider."""
    warned = None
    if summary is not None:
        has, _ = engine.warned(summary, flags)
        has = has[has.index.isin(table.index[table["sector"].ne(engine.UNCHECKED)])]
        warned = float(has.mean()) if len(has) else None
    return warned, len(buyers(table, trades, today)) / max(len(table), 1)


def new_warnings(table, summary, flags, today):
    """The companies whose warning is new in the past 30 days, largest first."""
    if summary is None or "since" not in flags:
        return []
    has, counted = engine.warned(summary, flags)
    new = counted.loc[pd.to_datetime(counted["since"], errors="coerce") >= pd.Timestamp(today) - pd.Timedelta(days=30), "ticker"].unique()
    known = table.index[table["sector"].ne(engine.UNCHECKED)].intersection(has.index)
    return table["marketCap"].reindex([ticker for ticker in new if ticker in known]).sort_values(ascending=False).index.tolist()


def percent(value):
    """The whole percentage that the page shows. Colors follow it too, so that a tile never disagrees with its own number."""
    size = int(abs(value) * 100 + .5)
    return -size if value < 0 else size


def shares(rows):
    """(share of companies with a warning, share with a purchase), where too few companies were checked for the first one: NaN."""
    return (rows["warned"] / rows["checked"].where(rows["checked"] >= LEAST_CHECKED)), rows["bought"] / rows["companies"]
