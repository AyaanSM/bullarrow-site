"""Every estimate that BullArrow saved before an economic report or a company's results, beside the real figure. No Streamlit and no network.

data/estimate_results.csv keeps them for good: one row per result, which is never changed or taken away. A row without an actual figure is a
result that couldn't be read from the company's or office's own report. settled() gives the rows that are ready to be kept.
"""

import pandas as pd

import coming
import countries
import economic_estimates_view as estimates
import outcomes

COLUMNS = ["id", "kind", "name", "ticker", "released", "made", "estimate", "low", "high", "before", "actual", "source"]
WAIT = 4 * outcomes.DAY  # seconds after which a figure that isn't confirmed yet won't be
DIGITS = 2


def row_of(one, own):
    """What came out (outcomes.py), as a row with our estimate, or None where we had none that was saved on an earlier day."""
    time = pd.Timestamp(one["time"], unit="s", tz="UTC")
    if one["kind"] == "report":
        ours = estimates.before(one["name"], time)
        found = None if ours is None else {"estimate": ours["estimate"], "low": ours["low"], "high": ours["high"], "before": ours.get("last")}
    else:
        ours = coming.our_profit(one["ticker"], time.tz_convert(countries.US.zone), own)
        found = None if ours is None else {"estimate": ours["eps"], "low": None, "high": None, "before": ours["epsAgo"]}
    if found is None:
        return None
    return {"id": one["id"], "kind": one["kind"], "name": one["name"], "ticker": one["ticker"], "released": f"{time:%Y-%m-%dT%H:%MZ}", "made": ours["made"], **found, "actual": one.get("actual"), "source": one["link"]}


def settled(out, own, kept, now):
    """The new rows to keep: those whose figure is confirmed, or that waited too long. now is in seconds. A kept one never comes again."""
    known = set(kept["id"]) if len(kept) else set()
    rows = [row_of(one, own) for one in sorted(out, key=lambda one: one["time"]) if one["id"] not in known and (one.get("actual") is not None or now - one["time"] > WAIT)]
    return pd.DataFrame([row for row in rows if row], columns=COLUMNS)


def all_of(out, own, kept, now):
    """The kept rows and those of the past days that aren't kept yet, newest first. One that still waits for its figure is among them."""
    known = set(kept["id"]) if len(kept) else set()
    rows = [row for one in out if one["id"] not in known and one["time"] <= now and (row := row_of(one, own))]
    both = [table for table in (kept, pd.DataFrame(rows, columns=COLUMNS)) if len(table)]
    table = pd.concat([part.astype(object) for part in both]) if both else pd.DataFrame(columns=COLUMNS)
    for name in ("estimate", "low", "high", "before", "actual"):
        table[name] = pd.to_numeric(table[name])
    return table.sort_values("released", ascending=False, kind="stable").reset_index(drop=True)


def judged(rows):
    """The rows with a result: off (ours less the real one), inside (our range, None without one) and closer (than the figure before, None if unknown or equally far)."""
    rows = rows[rows["actual"].notna()].copy()
    rows["off"] = (rows["estimate"] - rows["actual"]).round(DIGITS)
    rows["inside"] = [None if pd.isna(row.low) else bool(row.low <= row.actual <= row.high) for row in rows.itertuples()]
    far = (rows["before"] - rows["actual"]).round(DIGITS).abs()
    rows["closer"] = [None if pd.isna(other) or other == abs(off) else bool(abs(off) < other) for off, other in zip(rows["off"], far)]
    return rows
