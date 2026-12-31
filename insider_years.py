"""The block Insider Trades on stock pages: how many of a company's bosses bought and sold each year, and what followed at all companies.

build_insider_years.py makes the private file. docs/insider-years.md has the rules and the limits."""

import functools
from pathlib import Path

import pandas as pd

FILE = Path(__file__).resolve().parent / ".cache" / "insider-years" / "years.parquet"
FIRST = 2006
# How many of 100 stocks beat the S&P 500 in the year after, October 2016 to September 2025, and how many did at other companies of the same size
AFTER = {"bought": (37, 37), "sold": (38, 38)}


@functools.cache
def load():
    """(the table, the day of the newest report in it), or None without the file, as in a visitor's browser."""
    if not FILE.exists():
        return None
    table = pd.read_parquet(FILE)
    return table.set_index("ticker").sort_index(kind="stable"), pd.Timestamp(table["until"].iloc[0])


def of(ticker):
    """[(year, bought, sold)] from the first year with a report to the newest one, or [] where there is none."""
    saved = load()
    if saved is None or ticker not in saved[0].index:
        return []
    rows = saved[0].loc[[ticker]]
    people = {(year, code): count for year, code, count in zip(rows["year"], rows["code"], rows["people"])}
    return [(year, people.get((year, "P"), 0), people.get((year, "S"), 0)) for year in range(int(rows["year"].min()), saved[1].year + 1)]


def until():
    """The month up to which the newest year is counted, such as September, or nothing where the year is whole."""
    day = load()[1]
    return "" if day.month == 12 else f"{day:%B}"


def headline(years, month=""):
    """What the bars say, in one sentence."""
    if not years:
        return ""
    now, bought, sold = years[-1]
    most = max(years, key=lambda one: (one[1], one[0]))
    person = lambda count: "1 insider" if count == 1 else f"{count} insiders"
    said = f"In {now}{f' until {month}' if month else ''}, {person(bought) if bought else 'no insider'} bought and {sold or 'none'} sold."
    if len(years) < 5 or most[1] < 3:
        return said
    return said + (f" No year since {years[0][0]} had more buyers." if most[0] == now else f" The most buyers since {years[0][0]} were {most[1]}, in {most[0]}.")


def draw(years):
    """The bars: buyers go up, sellers go down, on one scale."""
    if len(years) < 3:
        return ""
    top = max(max(bought, sold) for _, bought, sold in years)
    bars = "".join(
        f'<li title="{year}: {bought} bought, {sold} sold"><span class="iy-b">{f"<em>{bought}</em>" if bought else ""}<i style="--of:{bought / top:.3f}"></i></span>'
        f'<span class="iy-s"><i style="--of:{sold / top:.3f}"></i>{f"<em>{sold}</em>" if sold else ""}</span><b>{str(year)[2:]}</b></li>'
        for year, bought, sold in years)
    said = "; ".join(f"{year}: {bought} bought, {sold} sold" for year, bought, sold in years)
    return f'<div class="iy" role="img" aria-label="Insiders who bought and sold each year. {said}"><ul aria-hidden="true">{bars}</ul></div>'
