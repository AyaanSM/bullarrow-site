"""What Professional on the Screener works out about a set of rules: how many stocks each rule lets through, who misses by little, and how all stocks spread over its figure.

    tests = screen_desk.tests(table, groups)            one Test for each rule, with a lowest and a highest value of one figure together
    screen_desk.missed(table, tests)                   stocks that miss one rule by a tenth of its limit or less: {ticker: Test}
    screen_desk.unchecked(table, tests)                stocks that fit every rule but one, for which they have no figure: {ticker: Test}
    screen_desk.spread(table, test)                    how all stocks spread over a rule's figure, for a small chart

Pure rules, no page. scan_engine.py reads the rules themselves, so this can't answer differently than the list does.
"""

import re
from typing import NamedTuple

import pandas as pd

import scan_engine as scans

SIMPLE = re.compile(r"(.+?) (>=|<=|>|<|=) (-? ?[\d.]+)")
NEAR = 0.1  # of a limit
BARS = 28


class Test(NamedTuple):
    words: str
    rules: tuple  # as they are written
    metric: str | None  # the one figure it is about, or None where a rule compares several
    low: float | None
    high: float | None
    passes: pd.Series  # by ticker
    unknown: pd.Series  # without a figure for it
    without: int  # stocks that would fit if it were gone


def limits(rules):
    """(metric, lowest, highest) for rules on one figure, or (None, None, None)."""
    found = [SIMPLE.fullmatch(rule) for rule in rules]
    if any(one is None or one[1].lower() not in scans.NAMES for one in found) or len({one[1].lower() for one in found}) != 1:
        return None, None, None
    low = high = None
    for one in found:
        value = float(one[3].replace(" ", ""))
        if one[2] in (">", ">=", "="):
            low = value if low is None else max(low, value)
        if one[2] in ("<", "<=", "="):
            high = value if high is None else min(high, value)
    return scans.NAMES[found[0][1].lower()], low, high


def tests(table, groups):
    """groups are (words, rules) pairs, as scans_view.grouped_rules() gives them."""
    passes, unknown = [], []
    for _, rules in groups:
        text = " AND ".join(rules)
        holds, used, _ = scans.run_query(table, text)
        ok = pd.Series(table.index.isin(holds.index), index=table.index)
        passes.append(ok)
        unknown.append(table[[scans.FIELDS[name].column for name in used]].isna().any(axis=1) & ~ok)
    out = []
    for at, (words, rules) in enumerate(groups):
        others = pd.Series(True, index=table.index)
        for other, ok in enumerate(passes):
            if other != at:
                others &= ok
        out.append(Test(words, tuple(rules), *limits(rules), passes[at], unknown[at], int(others.sum())))
    return out


def _one_short(tests):
    """{ticker: the one test it doesn't pass}"""
    if not tests:
        return {}
    failed = pd.DataFrame({at: ~test.passes for at, test in enumerate(tests)})
    alone = failed[failed.sum(axis=1).eq(1)]
    return {ticker: tests[at] for ticker, at in alone.idxmax(axis=1).items()}


def by_size(table, found):
    order = table["marketCap"].sort_values(ascending=False, na_position="last").index
    return {ticker: found[ticker] for ticker in order if ticker in found}


def missed(table, tests):
    found = {}
    for ticker, test in _one_short(tests).items():
        if test.metric is None or test.unknown[ticker]:
            continue
        value = scans.in_units(table.loc[[ticker]], test.metric).iloc[0]
        if any(limit and abs(value - limit) <= NEAR * abs(limit) + 1e-9 for limit in (test.low, test.high)):
            found[ticker] = test
    return by_size(table, found)


def unchecked(table, tests):
    return by_size(table, {ticker: test for ticker, test in _one_short(tests).items() if test.unknown[ticker]})


class Spread(NamedTuple):
    start: float
    end: float
    counts: list
    inside: list  # whether the middle of each bar passes

    def place(self, value):
        """Where a value stands from left to right, from 0 to 1. What lies beyond an end stands at it."""
        return min(1.0, max(0.0, (value - self.start) / ((self.end - self.start) or 1)))


def spread(table, test):
    """None for a rule without a figure of its own. The ends leave out the wildest few, but never a limit."""
    if test.metric is None:
        return None
    values = scans.in_units(table, test.metric).dropna()
    if values.nunique() < 3:
        return None
    limits_ = [limit for limit in (test.low, test.high) if limit is not None]
    start, end = min([values.quantile(.03), *limits_]), max([values.quantile(.95), *limits_])
    room = (end - start) * .04
    start, end = start - room, end + room
    wide = (end - start) / BARS
    at = ((values.clip(start, end) - start) / wide).astype(int).clip(0, BARS - 1)
    counts = at.value_counts().reindex(range(BARS), fill_value=0).tolist()
    middle = [start + (bar + .5) * wide for bar in range(BARS)]
    return Spread(start, end, counts, [(test.low is None or one > test.low) and (test.high is None or one < test.high) for one in middle])
