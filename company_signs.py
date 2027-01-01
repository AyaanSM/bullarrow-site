"""Industry Sales: how many companies sold more than a year before, by quarter, for all and for 31 industries.

Pure logic apart from reading its one file, data/company_signs.json. docs/company-signs.md has the rules, the test and how the file is made.
"""

import json
from pathlib import Path

import streamlit as st

FILE = Path(__file__).parent / "data" / "company_signs.json"
LEAST = 10  # companies, under which a quarter shows nothing
STANDS_OUT = 5  # percentage points, from which a change over a year has a color


@st.cache_data(show_spinner=False)
def table():
    """The whole file. Cached, so that the fast site sends it along: a browser has no data files."""
    return json.loads(FILE.read_text())


MONTHS = {"1": ("January", "March"), "2": ("April", "June"), "3": ("July", "September"), "4": ("October", "December")}


def quarter(name):
    """2026Q3 as a table says it: Jul–Sep 2026."""
    first, last = MONTHS[name[-1]]
    return f"{first[:3]}–{last[:3]} {name[:4]}"


def months(name):
    """2026Q3 as a sentence says it: July to September 2026."""
    return " to ".join(MONTHS[name[-1]]) + f" {name[:4]}"


def ends(name):
    """When the quarters end that count for 2026Q3: from mid-August to mid-November. industry_sales.LATE."""
    first = "January February March April May June July August September October November December".split()
    at = 3 * int(name[-1]) - 2
    return f"from mid-{first[at]} to mid-{first[(at + 3) % 12]}"


def shares(found, key="grew"):
    """Of 100 companies in each quarter, or None for one with too few of them."""
    return [100 * some / count if count >= LEAST else None for some, count in zip(found[key], found["n"])]


def color(change):
    """The class of a change over a year that stands out."""
    return "up" if change >= STANDS_OUT else "down" if change <= -STANDS_OUT else ""


def meaning(now, before):
    """What a share of growing companies and the one a year before say together, in one sentence."""
    if now < 45:
        return "Most of the industry is shrinking, though less of it than a year earlier." if now - before >= STANDS_OUT else "Most of the industry is shrinking."
    if now < 55:
        return "About half grow and half shrink, so the industry says little about any one company."
    if before < 50 and now - before >= STANDS_OUT:
        return "A year earlier most companies were shrinking or standing still. Now most grow."
    if now - before <= -STANDS_OUT:
        return "Most companies still grow, but fewer than a year earlier."
    return "Growth is broad: most companies share in it." if now >= 75 else "Most companies grow, but a good part doesn't."


def by_share(found=None):
    """[(industry, its numbers)], from the most that grow to the fewest. Those with "up" are said to turn first and were tested."""
    return sorted((found or table())["industries"].items(), key=lambda pair: -shares(pair[1])[-1])
