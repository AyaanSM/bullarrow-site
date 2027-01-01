"""Companies' figures over the years for a visitor's browser: those of the companies on the screen, and never a file with everybody's.

The builder saves filed/NKE.json, which has the rows that tool_data.filed_history gives of one company. The page is years_view.py.
"""

import functools
import json

import pandas as pd

import country_choice
import filed_history as history
import tool_data
import writing

DAYS = ("end", "yearEnd", "firstFiled")


def save():
    """Saves the file of each company. Gives (the companies, the day of the newest report), or None where the figures aren't here."""
    tickers = tool_data.filed_tickers()
    if not tickers:
        return None
    rows = pd.read_parquet(tool_data.FILED_FILE)
    for ticker, own in rows.groupby("ticker"):
        writing.save(f"filed/{writing.file_name(ticker)}.json", packed(own))
    return tickers, tool_data.filed_until()


def packed(rows):
    """By column, as a column that is blank throughout then takes no room."""
    rows = rows.drop(columns="ticker").dropna(axis=1, how="all")
    rows = rows.assign(**{name: rows[name].dt.strftime("%Y-%m-%d") for name in DAYS if name in rows})
    return json.dumps({name: [None if value != value else value for value in rows[name].astype(object)] for name in rows}, separators=(",", ":"), default=float)


def unpacked(content):
    found = pd.DataFrame(json.loads(content))
    return found.reindex(columns=[*found, *(name for name in history.COLUMNS if name not in found)]).assign(**{name: pd.to_datetime(found[name]) for name in DAYS if name in found})


def stand_in(there, about, fetch):
    """In the browser. there says whether the site has the figures, about() gives what save() gave, and fetch(address) a file's bytes."""
    @functools.lru_cache(maxsize=60)
    def rows(ticker):
        return unpacked(bytes(fetch(f"{writing.Site.base}/filed/{writing.file_name(ticker)}.json")))
    country_choice.has_filed = lambda: there
    tool_data.filed_tickers = lambda: about()[0] if there else []
    tool_data.filed_until = lambda: about()[1]
    tool_data.filed_history = lambda ticker: rows(ticker).copy()
