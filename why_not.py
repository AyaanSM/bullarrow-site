"""Why a stock is on one of the Screener's lists or not: each rule, what the stock has, and how many stocks are left after it.

Pure rules, no page. scan_engine.py reads the rules themselves, so this can never answer differently than the list does.
"""

import re
from typing import NamedTuple

import pandas as pd

import countries
import scan_engine as scans

PASSES, MISSES, UNKNOWN = "passes", "misses", "unknown"
SIMPLE = re.compile(r"(.+?) (>=|<=|>|<|=) (-? ?[\d.]+)")


class Rule(NamedTuple):
    text: str      # as it is written in the list
    answer: str    # PASSES, MISSES or UNKNOWN, when the stock has no figure for it
    has: tuple     # (metric, its value or None) for each metric the rule uses
    left: int      # stocks that pass this rule and all rules before it


def find(table, typed):
    """The ticker a visitor means with a ticker or a company's name, or None. Of several names that fit, the largest company's."""
    typed = " ".join(typed.split()).lower()
    if not typed:
        return None
    plain = typed.replace(".", "-")
    for ticker in table.index:
        if plain in (ticker.lower(), countries.short(ticker).lower()):
            return ticker
    names = table["company"].fillna("").str.lower()
    by_size = table["marketCap"].sort_values(ascending=False, na_position="last").index
    for fits in (names.eq(typed), names.str.startswith(typed), names.str.contains(rf"\b{re.escape(typed)}", regex=True)):
        if fits.any():
            return next(ticker for ticker in by_size if fits[ticker])
    return None


def check(table, query, ticker):
    """Every rule of a list for one stock, in the list's own order."""
    out, left = [], table
    row = table.loc[[ticker]]
    for text in scans.split_rules(query) if query.strip() else []:
        left = scans.run_query(left, text)[0] if len(left) else left
        holds, names, unknown = scans.run_query(row, text)
        values = [(name, scans.in_units(row, name).iloc[0]) for name in names]
        out.append(Rule(
            text, PASSES if len(holds) else UNKNOWN if unknown else MISSES,
            tuple((name, None if pd.isna(value) else float(value)) for name, value in values), len(left),
        ))
    return out


def written(rule, name, value, write):
    """One value as the tables write it, with more digits where rounding would hide why a rule is missed: 19.96% for "over 20%"."""
    said, simple = write(value), SIMPLE.fullmatch(rule.text)
    if rule.answer == MISSES and simple and (limit := float(simple[3].replace(" ", ""))) != value and write(limit) == said:
        for digits in range(2, 7):
            closer = f"{value:.{digits}f}"
            if float(closer) != limit:
                return re.sub(r"[\d.,]+", closer.lstrip("-"), said, count=1) if len(re.findall(r"[\d.,]+", said)) == 1 and not said.endswith(("B", "M", "T", "cr")) else said
    return said
