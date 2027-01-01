"""The days without trading on the New York Stock Exchange. No Streamlit, no network and no file access."""

import functools

from pandas.tseries.holiday import GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr, USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday, sunday_to_monday


@functools.lru_cache(maxsize=None)
def closed_days(year):
    """The weekdays without trading on the New York Stock Exchange, by its rules. Days of mourning aren't known ahead."""
    rules = [
        Holiday("New Year", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay, Holiday("Juneteenth", month=6, day=19, observance=nearest_workday),
        Holiday("Independence", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay, Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]
    return {day for rule in rules for day in rule.dates(f"{year}-01-01", f"{year}-12-31")}


def trades_on(day):
    """Whether New York trades on a day, as a timestamp without a time zone."""
    return day.weekday() < 5 and day.normalize() not in closed_days(day.year)
