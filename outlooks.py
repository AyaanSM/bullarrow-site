"""What a company changed in its own forecast from one results release to the next. Rules only; outlooks_view.py draws.

data/outlooks.csv holds one line for each forecast that somebody read in both releases (8-K, item 2.02, on the SEC's website):
ticker, period (the year it is about), item, basis (adjusted, organic ...), old and new as "$2.80 to $2.87", "4% to 5%", "about $92.0B" or
"at least $27.00", a note, the days of both filings with their numbers, and the day it was read. A script only proposes lines, because
companies word their forecasts very differently. Only forecasts for the same year and on the same basis stand side by side.

Usage:  python outlooks.py --to-read     lists the companies whose newer results nobody has read yet
"""

import functools
import re
import sys
from pathlib import Path
from typing import NamedTuple

import pandas as pd

FILE = Path(__file__).resolve().parent / "data" / "outlooks.csv"
OLDEST = 125  # days after which the next results should be out, so the lines are no longer the newest
HIGHER, LOWER, SAME, NARROWER, WIDER = "Higher", "Lower", "Same", "Narrower", "Wider"
RESULTS = "Quarterly Results"  # how data/filings.csv.gz calls such a release
NEUTRAL = "Spending"  # more of it is neither good nor bad


class Span(NamedTuple):
    low: float
    high: float  # infinite after "at least"

    @property
    def middle(self):
        return self.low if self.high == float("inf") else (self.low + self.high) / 2


class Line(NamedTuple):
    item: str
    basis: str
    old: str
    new: str
    was: Span
    now: Span
    turn: str
    good: bool | None  # None where a change is neither


class Page(NamedTuple):
    period: str
    before: pd.Timestamp
    filed: pd.Timestamp
    lines: list
    notes: list
    links: tuple  # the SEC's pages of the earlier and the newer release


def span(text):
    """The figures of a written range. Billions stay billions, since both sides of a line are written alike."""
    values = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", text)]
    if len(values) == 2 and " to " in text:
        return Span(*values)
    if len(values) == 1 and text.startswith(("about ", "at least ")):
        return Span(values[0], float("inf") if text.startswith("at least") else values[0])
    raise ValueError(f"not a range: {text}")


def turn(was, now):
    """How the newer forecast compares: by its middle, and by its width where the middle is the same."""
    if was == now:
        return SAME
    gap = now.middle - was.middle
    if abs(gap) > 1e-9:
        return HIGHER if gap > 0 else LOWER
    if now.high == float("inf"):
        return HIGHER  # "about 5%" became "at least 5%"
    return NARROWER if now.high - now.low < was.high - was.low else WIDER


@functools.cache
def load():
    return pd.read_csv(FILE, dtype=str, keep_default_na=False, parse_dates=["before", "filed"])


def of(ticker, today, results=None, table=None):
    """What the block shows, or None: nothing was read, it is too old, or newer results are out. results is the day of the newest release."""
    table = load() if table is None else table
    rows = table[table["ticker"].eq(ticker)]
    if not len(rows):
        return None
    first = rows.iloc[0]
    if (today - first["filed"]).days > OLDEST or (results is not None and pd.notna(results) and results > first["filed"] + pd.Timedelta(days=5)):
        return None
    lines = []
    for row in rows.itertuples():
        was, now = span(row.old), span(row.new)
        way = turn(was, now)
        lines.append(Line(row.item, row.basis, row.old, row.new, was, now, way, None if row.item.startswith(NEUTRAL) or way not in (HIGHER, LOWER) else way == HIGHER))
    link = lambda number: f"https://www.sec.gov/Archives/edgar/data/{first['cik']}/{number.replace('-', '')}/{number}-index.htm"
    return Page(first["period"], first["before"], first["filed"], lines, [note for note in rows["note"] if note], (link(first["beforeNumber"]), link(first["filedNumber"])))


def newest_results(filings, ticker):
    """The day of the newest results release that the site knows of, or None."""
    days = filings.loc[filings["ticker"].eq(ticker) & filings["topic"].eq(RESULTS), "filed"] if len(filings) else []
    return pd.to_datetime(days).max() if len(days) else None


def to_read(filings, table=None):
    """The newer results releases of the companies in the table, as (ticker, day, address)."""
    table = load() if table is None else table
    out = []
    for ticker, filed in table.groupby("ticker")["filed"].first().items():
        own = filings[filings["ticker"].eq(ticker) & filings["topic"].eq(RESULTS)]
        newer = own[pd.to_datetime(own["filed"]) > filed + pd.Timedelta(days=5)].sort_values("filed")
        out += [(ticker, str(newer.iloc[-1]["filed"])[:10], newer.iloc[-1]["url"])] if len(newer) else []
    return out


if __name__ == "__main__" and "--to-read" in sys.argv:
    for found in to_read(pd.read_csv(FILE.with_name("filings.csv.gz"))):
        print(*found)
