"""When a company's debt comes due: the rules, without any drawing or fetching. docs/debt-due.md says where the figures come from and what was counted.

build_debt_due.py makes one entry for each company, in full dollars:
    list    what its last yearly report says is due in each of the next five years and later: {end, filed, number, due: [5], later}
    sheet   its newest balance sheet: {end, number, cash, invested, soon (debt due within a year), debt}. Each can be None, which means unknown
    cik     the SEC's number of the company
    credit  unused bank credit on the day of that balance sheet, where the company names it
    loans   the days since the list on which it told the SEC of a new or changed loan (form 8-K, item 2.03)
"""

from typing import NamedTuple

import pandas as pd

OLD_LIST, OLD_SHEET = 500, 230  # days after which a list of years and a balance sheet are too old to show
SOON_OVER = 20  # a year that ends within these days counts as over
LEAST_DEBT = 0.02  # of all it owns. Below it the question isn't worth a block
MATTERS = 0.05  # differences between two figures below this are discounts and costs of the loans
FELL, CHANGED = 0.70, 0.10  # with less than this part of the debt left, the list says little about today. A smaller change is only named
UNLIKE = 0.50  # a balance sheet that has less than this part of the list's next year due within a year doesn't tell the whole story
COVERED, TOO_MUCH = 0.90, 1.25  # the list against the debt of the balance sheet. Above the second the list holds something else, such as interest or rent
# Of 100 yearly reports filed from 2016 to 2024: how often new debt replaced at least part of what was due within a year. See docs/debt-due.md
AGAIN = {"short": 80, "enough": 63}
REPORTS, COMMON = 7319, "1 in 4"


class Year(NamedTuple):
    name: str
    amount: float  # None is unknown


class Page(NamedTuple):
    soon: float  # due within a year of `day`, or None
    day: pd.Timestamp  # the balance sheet's day, or the list's without one
    first: Year  # the first year of the list that isn't over, or None
    cash: float  # with short-term investments, or None
    invested: bool  # are there short-term investments in it?
    credit: float
    years: list
    later: float  # after the last year, or None
    listed: pd.Timestamp  # the list's day, or None without one
    last: str  # the name of the last year
    on_top: float  # short-term loans that the list leaves out
    missing: float  # debt of the balance sheet that the list doesn't cover, or 0
    loans: list
    counted: float  # what the balance sheet has as due within a year where that is far less than the list's next year, else None
    before: tuple  # (the list's day, its debt then, today's debt) where that changed clearly, or None
    outdated: bool  # most of the debt is gone since the list, so it isn't shown
    debt: float  # the newest, or None
    numbers: tuple  # the SEC's numbers of the balance sheet's report and the list's
    cik: int
    short: bool  # is more due within a year than it has? None if that is unknown or nothing is due, as the count is only of reports with debt due


def _known(value):
    return None if value is None or pd.isna(value) else float(value)


def year_name(end):
    """What a year that ends on this day is called. Fiscal years can end some days beside the end of a month."""
    near = end + pd.Timedelta(days=10)
    if near.month == 1:
        return f"In {near.year - 1}"
    return f"By {end:%b %Y}"


def years_of(listed, today):
    """[Year] that aren't over yet."""
    end = pd.Timestamp(listed["end"])
    ends = [end + pd.DateOffset(years=ahead) for ahead in range(1, 6)]
    return [Year(year_name(day), _known(amount)) for day, amount in zip(ends, listed["due"]) if (day - today).days > SOON_OVER]


def page(entry, today):
    """What the block shows, or None where too little is known or the debt is small."""
    if not entry:
        return None
    listed, sheet = entry.get("list"), entry.get("sheet")
    if listed and (today - pd.Timestamp(listed["end"])).days > OLD_LIST:
        listed = None
    if sheet and (today - pd.Timestamp(sheet["end"])).days > OLD_SHEET:
        sheet = None
    if not sheet:
        return None
    debt, assets = _known(sheet["debt"]), _known(sheet["assets"])
    cash, soon = _known(sheet["cash"]), _known(sheet["soon"])
    day, on_top, missing = pd.Timestamp(sheet["end"]), 0.0, 0.0
    if listed:
        total = sum(_known(amount) or 0 for amount in (*listed["due"], listed["later"]))
        same_day = abs((day - pd.Timestamp(listed["end"])).days) <= 10
        whole = _known(listed.get("debt"))
        if whole and total > TOO_MUCH * whole:
            listed = None
        elif same_day:
            first = _known(listed["due"][0])
            if soon is None or first is not None and abs(soon - first) <= MATTERS * max(soon, first):
                soon = first if first is not None else soon  # the list has the full amounts, before discounts
            elif first is not None and soon > first:
                on_top = soon - first
            elif first is not None and soon >= UNLIKE * first:
                soon = first
        if listed and whole and total < COVERED * whole:
            missing = whole - total - on_top
            missing = missing if missing > (1 - COVERED) * whole else 0.0
    if not (debt or soon or listed) or debt is not None and assets and debt < LEAST_DEBT * assets:
        return None
    before, outdated = None, False
    if listed and not same_day and _known(listed.get("debt")) and debt is not None and abs(debt - listed["debt"]) > CHANGED * listed["debt"]:
        before, outdated = (pd.Timestamp(listed["end"]), listed["debt"], debt), debt < FELL * listed["debt"]
    numbers = (sheet["number"], listed["number"] if listed else "")
    if outdated:
        listed, on_top, missing = None, 0.0, 0.0
    if soon is None and not listed or cash is None:
        return None
    years = years_of(listed, today) if listed else []
    invested = _known(sheet["invested"]) or 0.0
    held = cash + invested
    first = next((year for year in years if year.amount is not None), None)
    counted = None
    if first and soon is not None and soon < UNLIKE * first.amount:
        # Loans that will be replaced by longer ones may stand under later debt, as at McDonald's
        counted, soon = soon, None
    nearest = soon if soon is not None else first.amount if first else None
    return Page(soon, day, first, held, invested > 0, _known(entry.get("credit")), years, _known(listed["later"]) if listed else None, pd.Timestamp(listed["end"]) if listed else None,
                years[-1].name if years else "", on_top, missing, [pd.Timestamp(one) for one in entry.get("loans", [])] if listed else [], counted, before, outdated, debt, numbers, entry.get("cik"), nearest > held if nearest else None)
