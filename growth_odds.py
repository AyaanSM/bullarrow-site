"""How often companies of one size grew as fast as somebody expects, counted in the yearly reports of US companies at the SEC.

data/growth_odds.json has only counts, and for sales the largest companies that did it. How they were made, and what they can't say: docs/growth-odds.md.
A case is one company from one year on: did its sales (or its profit) grow by at least that much a year until 3, 5 or 10 years later?
"""

import json
from pathlib import Path

import streamlit as st

FILE = Path(__file__).resolve().parent / "data" / "growth_odds.json"
SALES, PROFIT = "sales", "profit"
YEARS = (3, 5, 10)
SIZES = (("s", 1e7, 1e8, "$10 to 100 million"), ("m", 1e8, 1e9, "$100 million to 1 billion"), ("l", 1e9, 1e10, "$1 to 10 billion"), ("x", 1e10, 5e10, "$10 to 50 billion"), ("g", 5e10, float("inf"), "more than $50 billion"))
TOP = ("x", "g")  # past growth of these two is counted together, or the fast ones would be too few
LEAST, MOST = 1, 60  # percent a year that can be asked for
PASTS = (("<5", .05, "Under 5%"), ("5-15", .15, "5% to 15%"), ("15-30", .3, "15% to 30%"), ("30+", float("inf"), "30% or More"))
STEPS = (0, 5, 10, 15, 20, 30, 40)  # where the bars of all speeds begin
LEAST_MARGIN = .05  # of profit in sales. Less can grow without limit, so it isn't counted
WORDS = ((40, "Common"), (20, "Fairly Common"), (10, "Uncommon"), (3, "Rare"), (0, "Very Rare"))  # out of 100
LEFT_OUT = {"Financials", "Real Estate"}  # their sales mean something else


@st.cache_data  # so that fast_site sends it to a browser too, see engine.save_tables
def table():
    return json.loads(FILE.read_text())


def size_of(sales):
    """The key of the size, or None if the counts don't have a company this small or its sales aren't known."""
    return next((key for key, low, high, _ in SIZES if low <= sales < high), None)


def size_name(key):
    return next(name for other, _, _, name in SIZES if other == key)


def group_name(what, years, size):
    """The size as the counts of this question have it: where the largest are too few, they stand together with the next size."""
    return "more than $10 billion" if group(what, years, size).get("wide") else size_name(size)


def group(what, years, size):
    return table()["odds"][f"{what}-{years}-{size}"]


def share(count, cases):
    return 100 * count / cases


def in_100(value):
    """A share as people say it. Never a 0 for something that has happened."""
    return "0" if value == 0 else "Fewer than 1" if value < .95 else f"{value:.0f}"


def word(value):
    return next(name for least, name in WORDS if round(value) >= least)


def squares(counts):
    """100 squares for (did it, slower, gone). The first and the last are rounded as they are written elsewhere, and the largest group takes what is left."""
    did, _, gone = (round(share(count, sum(counts))) for count in counts)
    return did, 100 - did - gone, gone


def results(counted, growth):
    """(did it, still there but slower, no reports any more) in cases."""
    did = counted["did"][growth]
    return did, counted["n"] - did - counted["gone"], counted["gone"]


def speeds(counted):
    """[(from, up to, cases)] slowest first. The first are those that shrank, from None."""
    did = counted["did"]
    rows = [(None, 0, counted["n"] - counted["gone"] - did[0])]
    return rows + [(low, high, did[low] - (did[high] if high else 0)) for low, high in zip(STEPS, (*STEPS[1:], None))]


def past_of(growth):
    """The key of how fast a company has grown a year over three years."""
    return next(key for key, below, _ in PASTS if growth < below)


def pasts(counted, growth):
    """[(key, name, out of 100, cases, companies)] for each past growth with enough cases, slowest first."""
    return [(key, name, share(counted["past"][key]["did"][growth], counted["past"][key]["n"]), counted["past"][key]["n"], counted["past"][key]["firms"]) for key, _, name in PASTS if key in counted["past"]]


def named(years, size, past, growth):
    """(those that grew that fast, those that didn't), the largest first, of companies that still have a stock here:
    [ticker, month it began, sales, month it ended, sales, growth]. past is a key of PASTS, or None for all of the size."""
    key = f"{years}-{size}-{past or ''}"
    return [row for row in table()["did"][key] if row[5] >= growth / 100], [row for row in table()["fell"][key] if row[5] < growth / 100]
