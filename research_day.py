"""What one day hid behind an index, and what a morning brings, for the Research tab of the Markets page. No Streamlit, no network and no files.

facts() finds everything that a day has to tell, the most surprising first, and choose() takes one of another kind than the days before
told, so that nobody reads the same headline two days in a row. While the market is open the same sentences speak of today.
"""

import numpy as np
import pandas as pd

import research_engine as engine

AGAINST = .04  # how far beyond half of the stocks have to go the other way than their index
RARE = 20  # trading days that a record has to be better than
LARGE_MOVE = .05
SHARE = .3  # of the index's move that comes from one company
STEPS = (-.03, -.02, -.01, 0, .01, .02, .03)
KEPT = 5  # days that choose() looks back
WAYS = {True: ("is up", "is down", "are up", "are down"), False: ("rose", "fell", "rose", "fell")}


def percent(value):
    return f"{abs(value):.1%}"


def groups(moves):
    """How many stocks moved how far: [(from, to, count)], from the worst to the best. A stock that didn't move counts among those that didn't rise."""
    edges = [-np.inf, *STEPS, np.inf]
    return [(low, high, int(((moves > low) & (moves <= high)).sum())) for low, high in zip(edges, edges[1:])]


def one_day(moves, index, other, since, until, sizes, with_points):
    """The same as research_engine.surface gives for longer periods, from the changes of a single day."""
    if len(moves) < engine.LEAST_STOCKS or index is None or other is None:
        return None
    return {
        "days": 1, "since": since, "until": until, "index": float(index), "other": float(other), "up": int((moves > 0).sum()), "total": len(moves), "line": [0.0, float(index)], "other_line": [0.0, float(other)],
        "points": engine.contributions(moves, sizes, index).head(5) if with_points else None, "sizes": engine.by_size(moves, sizes), "groups": groups(moves),
    }


def _since(past, value, highest=True):
    """The last day on which the number was as high (or as low), and how many days ago that is. None as the day if there was none."""
    as_far = past[past >= value] if highest else past[past <= value]
    return (as_far.index[-1], len(past) - past.index.get_loc(as_far.index[-1])) if len(as_far) else (None, len(past))


def facts(day, moves, past, index_past, words, when, is_open, names, long_day):
    """[(kind, sentence)] about a day, the most surprising first.

    day is from one_day(), moves the changes of its stocks, past those of the days before with a row each, index_past the index's own.
    when is "today" or "on Tuesday", names writes a company and long_day a date."""
    up, down, all_up, all_down = WAYS[is_open]
    index, share, name, stocks = day["index"], day["up"] / day["total"], words["name"], words["stocks"]
    found, moved = [], abs(index) >= .0005
    said = f"The {name} {up if index > 0 else down} {percent(index)} {when}" if moved else f"The {name} {'is little changed' if is_open else 'barely moved'} {when}"
    if moved and engine.surprise(day) >= AGAINST:
        found.append(("against", f"{said}, but most {words['stock']} {all_down if index > 0 else all_up}."))
    points = day["points"]
    if moved and points is not None and len(points):
        first, left = points.iloc[0], index * 100 - points.iloc[0]
        if left * index < 0 and abs(left) >= .05:
            found.append(("one company", f"Without {names(points.index[0])}, the {name} would {'be' if is_open else 'have'} {('down' if index > 0 else 'up') if is_open else ('fallen' if index > 0 else 'risen')} {when}."))
    if len(past) >= 60:
        fell, before = float((moves < 0).mean()), (past < 0).sum(axis=1) / past.notna().sum(axis=1)
        rose, before_up = float((moves > 0).mean()), (past > 0).sum(axis=1) / past.notna().sum(axis=1)
        for part, series, verb in ((fell, before, all_down), (rose, before_up, all_up)):
            last, ago = _since(series, part)
            if part >= .6 and ago >= RARE:
                then = f"at the close of any day since {long_day(last)}" if last is not None else "at any close in a year"
                then = then if is_open else then.replace("at the close of any day", "on any day").replace("at any close", "on any day")
                found.append(("most in a while", f"More {stocks} {verb} {when} than {then}."))
        far, far_before = int((moves.abs() >= LARGE_MOVE).sum()), (past.abs() >= LARGE_MOVE).sum(axis=1)
        last, ago = _since(far_before, far)
        if far >= 10 and ago >= RARE:
            found.append(("big moves", f"{far} {stocks} {'have moved' if is_open else 'moved'} 5% or more {when}, the most since {long_day(last)}." if last is not None else f"{far} {stocks} {'have moved' if is_open else 'moved'} 5% or more {when}, the most in a year."))
        quiet, quiet_before = float(moves.abs().median()), past.abs().median(axis=1)
        last, ago = _since(quiet_before, quiet, highest=False)
        if not is_open and ago >= RARE:  # an open day can still get louder
            found.append(("quiet", f"{when[:1].upper()}{when[1:]}, {stocks} moved less than on any day {f'since {long_day(last)}' if last is not None else 'in a year'}."))
    by_size = {group: part for group, _, part, _ in day["sizes"]}
    top, rest = by_size.get("50 Largest"), by_size.get("Next 250")
    if top is not None and rest is not None and abs(top - rest) >= .2 and (top - .5) * (rest - .5) < 0:
        found.append(("size", f"Most of the 50 largest companies {all_up if top > rest else all_down} {when}, but most smaller ones {all_down if top > rest else all_up}."))
    if moved and points is not None and len(points) and abs(index) >= .002 and points.iloc[0] / (index * 100) >= SHARE:
        found.append(("one company", f"{names(points.index[0])} alone {'makes' if is_open else 'made'} up {points.iloc[0] / (index * 100):.0%} of the {name}’s {'rise' if index > 0 else 'fall'} {when}."))
    few = points[points * index > 0].head(3) if moved and points is not None and abs(index) >= .002 else ()
    if len(few) == 3 and .4 <= few.sum() / (index * 100) < 1:
        first, second, third = map(names, few.index)
        found.append(("three companies", f"{first}, {second} and {third} {'make' if is_open else 'made'} up {few.sum() / (index * 100):.0%} of the {name}’s {'rise' if index > 0 else 'fall'} {when}."))
    if moved and len(index_past):
        same = np.sign(index_past.to_numpy()[::-1]) == np.sign(index)
        streak = 1 + (len(same) if same.all() else int(np.argmin(same)))
        if streak >= 3:
            found.append(("streak", f"{said}, {'its' if is_open else 'the'} {words['count'](streak)} {'rise' if index > 0 else 'fall'} in a row."))
    gap = day["other"] - index
    if abs(gap) >= .002:
        found.append(("typical", f"{said}. A typical stock {'is doing' if is_open else 'did'} {'better' if gap > 0 else 'worse'}: {'up' if day['other'] > 0 else 'down'} {percent(day['other'])}."))
    part = max(share, 1 - share)
    found.append(("plain", f"{said}. {round(part * 100)}% of {words['all']} {all_up if share >= .5 else all_down}."))
    return found


def choose(found, before=()):
    """The first fact of another kind than those of the last two days, as (kind, sentence)."""
    return next((one for one in found if one[0] not in before[-2:]), next((one for one in found if one[0] not in before[-1:]), found[0]))


# ---------------------------------------------------------------- before the open

TELLING = ("Insider Buying", "Takeovers", "New Filing", "Large Stake", "New Warning Signs", "Splits and Bonus Shares", "Dividends")


def morning(rows, reports, results):
    """(what a morning brings, in one sentence, the label of the row that then says nothing more). rows are {label: text} of what is new,
    reports [(name, time)] that come today, and results the names of the companies that report, the largest first."""
    first = f"{reports[0][0]}{f' and {len(reports) - 1} more' if len(reports) > 1 else ''} at {reports[0][1]}" if reports else ""
    count = f"{len(results)} large {'company reports' if len(results) == 1 else 'companies report'}" if results else ""
    if first:
        return f"Today brings {first}{f', and {count}' if count else ''}.", "Economic Reports" if len(reports) == 1 else ""
    if count:
        return f"{count} today{', the largest is' if len(results) > 1 else ':'} {results[0]}.", "Results Today" if len(results) == 1 else ""
    label = next((one for one in TELLING if one in rows), "")
    return rows.get(label, ""), label
