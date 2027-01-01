"""Which stocks were on each ready-made list on past days, and who joined or left since. No Streamlit and no network.

save_lists.py writes the file after every update of the prices. Only the stocks of the lists are kept, not why they fit.
"""

from typing import NamedTuple

import pandas as pd

COLUMNS = ["day", "list", "tickers"]
DAYS_KEPT = 30
APART = 6  # days between two lists that are compared, at least, so that a week with a holiday still counts


class Change(NamedTuple):
    since: pd.Timestamp
    joined: list
    left: list


def add_day(history, day, matches):
    """The saved lists with this day's added. matches has a row for each stock and a column for each list."""
    day = f"{pd.Timestamp(day):%Y-%m-%d}"
    today = pd.DataFrame([(day, key, " ".join(matches.index[matches[key]])) for key in matches], columns=COLUMNS)
    out = pd.concat([history[history["day"] != day], today]) if len(history) else today
    kept = sorted(out["day"].unique())[-DAYS_KEPT:]
    return out[out["day"].isin(kept)].sort_values("day", kind="stable").reset_index(drop=True)


def change(history, key, now, known, day):
    """Who joined and left a list, against the newest saved one that is old enough. None without one.

    now are the tickers on it today, in the order to show, known every ticker that is looked at, and day that of the prices.
    """
    if history.empty:
        return None
    old = history[(history["list"] == key) & (history["day"] <= f"{pd.Timestamp(day) - pd.Timedelta(days=APART):%Y-%m-%d}")]
    if old.empty:
        return None
    row, now, known = old.loc[old["day"].idxmax()], list(now), set(known)
    before = str(row["tickers"]).split() if pd.notna(row["tickers"]) else []
    was, still = set(before), set(now)
    return Change(pd.Timestamp(row["day"]), [ticker for ticker in now if ticker not in was], [ticker for ticker in before if ticker in known and ticker not in still])
