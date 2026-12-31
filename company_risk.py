"""What a company's own filings say about its risk: which of four groups it is in, and the facts beside that. No Streamlit, network or files.

The groups come from serious warnings to the SEC in the past 12 months, and from whether the business lost cash in its last fiscal year.
A warning about debt or from an exchange about size puts a company in the last group whatever its cash, as cash told nothing more then.
Counted for yearly reports of 2017 to 2024 (docs/company-risk.md). Debt that comes due is a fact on the page and moves no company.
"""

from typing import NamedTuple

import pandas as pd

SERIOUS = ("debt", "listing_price", "listing_late", "late", "accounts", "auditor_left")
HARDEST = ("debt", "listing_price")  # the two after which most companies went bankrupt
MONEY = ("debt", "listing_price", "layoffs", "writedown")  # what the warnings are about. The others are about the accounts
ACCOUNTS = ("accounts", "auditor_left", "auditor_changed", "listing_late", "late")
BANKRUPT = "bankrupt"
YEARS = 5  # of cash that are shown
OLD = 550  # days after which a yearly report is too old to say something about today
FEWEST_BANKRUPT = 10
LARGE = 5e9  # total assets. Counted apart as a check: large companies went bankrupt about as often once they had a sign


class Group(NamedTuple):
    number: int
    reports: int
    companies: int
    bankrupt: int
    low: float
    high: float

    @property
    def rate(self):
        return self.bankrupt / self.reports


def group(kinds, lost):
    """0 to 3: neither a serious warning nor lost cash, one of the two, both, or a warning about debt or size. kinds are the serious warnings of 12 months."""
    return 3 if set(kinds) & set(HARDEST) else bool(kinds) + bool(lost)


def signs_of(record, today):
    """(the kinds of serious warnings in the past 12 months, business lost cash), each None if it isn't known."""
    since = pd.Timestamp(today) - pd.DateOffset(years=1)
    warned = {sign for filed, sign, _ in record["events"] if sign in SERIOUS and pd.Timestamp(filed) > since} if record["checked"] else None
    years = record["cash"]
    lost = years[-1][1] < 0 if years and not record["lender"] and (pd.Timestamp(today) - pd.Timestamp(years[-1][0])).days <= OLD else None
    return warned, lost


def group_of(record, today):
    """The group a company is in, None if one of the two isn't known or it has been bankrupt since 2016: such companies weren't counted."""
    signs = signs_of(record, today)
    if signs[0] is None or signs[1] is None or any(sign == BANKRUPT for _, sign, _ in record["events"]):
        return None
    return group(*signs)


def due_soon(record, today):
    """(debt due within a year of the last yearly report, money at hand that day), None if the company doesn't give both or the report is old."""
    due = record["due"]
    if not due or (pd.Timestamp(today) - pd.Timestamp(due["end"])).days > OLD or due["years"][0] is None or due["cash"] is None:
        return None
    return due["years"][0], due["cash"]
