"""The score out of 10 that a page shows for an unusual option contract, with one digit after the point. No Streamlit, no network, no file access.

    add(table)      the rows of option_activity.measure() with two more columns, past and score

The whole points come from option_activity.py, whose steps stay as they are: our dated record of these trades depends on them. Ten or so
contracts a day have the same points though, so the digit says how far a contract went past the steps it reached. It never adds a point:
9.7 is a contract with 9 points, and it stands before one with 9.2. Like the points it only says how rare the trade was.
"""

import numpy as np
import pandas as pd

import option_activity as activity

# For each part its weight, where it begins and where nothing more counts. Between 1 in 200 and 1 in 11 contracts of
# December 2026 went beyond an end
PARTS = {"times": (.4, 1, 100), "money": (.3, activity.MIN_MONEY, 25_000_000), "days": (.2, 1, 365), "away": (.1, 0, .5)}
MOST_PAST = .9


def _way(values, start, steps, end, evenly=False):
    """How far each value is on its way from the last step it reached to the next one, from 0 to 1. By ratio, or evenly for one that begins at 0."""
    size = (lambda value: value) if evenly else np.log
    marks, way = [start, *steps, end], pd.Series(0.0, values.index)
    for low, high in zip(marks, marks[1:]):
        reached = values >= low
        way[reached] = ((size(values[reached].astype(float)) - size(low)) / (size(high) - size(low))).clip(0, 1)
    return way


def add(table):
    out = table["away"].where(table["kind"].eq(activity.CALL), -table["away"])
    ways = {
        "times": _way(table["times"].where(table["open"] > 0, np.inf), PARTS["times"][1], activity.TIMES_STEPS, PARTS["times"][2]),  # none open before is the rarest of all
        "money": _way(table["money"], PARTS["money"][1], activity.MONEY_STEPS, PARTS["money"][2]),
        "days": _way(table["days"], PARTS["days"][1], activity.DAYS_STEPS, PARTS["days"][2]),
        "away": _way(out, PARTS["away"][1], activity.AWAY_STEPS, PARTS["away"][2], evenly=True),
    }
    way = sum(PARTS[name][0] * ways[name] for name in PARTS)
    past = (np.floor(way * 10 + 1e-9) / 10).clip(upper=MOST_PAST).where(table["points"] < activity.MOST_POINTS, 0.0)
    return table.assign(past=past, score=(table["points"] + past).round(1))


def highest_first(table):
    """With more money first among equals."""
    return table.sort_values(["score", "money"], ascending=False, kind="stable")


def soonest_first(table, newest):
    """The next end date first, and the highest score first among equals. Contracts that ended by newest, the last finished day, come last."""
    return highest_first(table).sort_values("ends", key=lambda ends: ends.where(ends > newest, "9999" + ends), kind="stable")
