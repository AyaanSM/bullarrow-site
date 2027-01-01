"""Whether the reason somebody bought a stock is still true, checked with the company's yearly reports. No Streamlit, no network and no file access.

Three reasons can be checked: a company grows fast, always makes a profit, or keeps much of its sales as profit. docs/own-reasons.md has the
rules and how often each reason stopped being true at other companies. A fourth is whatever the visitor writes down, which nobody can check.
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

import countries

GROWTH, PROFIT, MARGIN, OTHER = "growth", "profit", "margin", "other"
TRUE, ONCE, WEAKER, NO, NEVER = "Still True", "True for One Year", "Weaker", "No Longer True", "Not True"  # in the words that the page shows
MOST, MOST_LETTERS = 300, 160  # reasons that are kept, as many as a portfolio's purchases, and letters of one that somebody wrote
LEFT_OUT = "Financials", "Real Estate"
YEARS, SHOWN = 8, 6  # kept for each company, and drawn
PROFIT_YEARS = 5
OLD = 550  # days after the end of its newest year from which a company is late
LEAST_SALES = 100  # million dollars, as in the counts
NUMBERS = ["sales", "operating", "net", "cash", "bought"]


class Reason(NamedTuple):
    name: str
    asked: str  # as an answer to why somebody bought it
    rule: str
    fast: float = 0  # from here on it is true
    slow: float = 0  # and below this no longer
    key: tuple = ()  # what the colors of its bars mean, from good to bad
    steps: tuple = ()  # what each state means


REASONS = {
    GROWTH: Reason("Grows fast", "It grows fast", "Sales grew 20% or more, two years in a row", .2, .1, ("20% or more", "10% to 20%", "Under 10%"),
                   ((TRUE, "Sales grew 20% or more in each of the last two years"), (ONCE, "20% or more in the newest year only"), (WEAKER, "It was true, and the newest year is 10% to 20%"), (NO, "It was true, and the newest year is under 10%"))),
    PROFIT: Reason("Always makes a profit", "It always makes a profit", "A profit in each of the last five years", steps=(
        (TRUE, "A profit after all costs and taxes in each of the last five years"), (NO, "It was true, and one of the last five years had a loss"))),
    MARGIN: Reason("High profit margins", "It has high profit margins", "$20 or more of operating profit from each $100 of sales, two years in a row", .2, .15, ("$20 or more", "$15 to $20", "Under $15"),
                   ((TRUE, "$20 or more in each of the last two years"), (ONCE, "$20 or more in the newest year only"), (WEAKER, "It was true, and the newest year is $15 to $20"), (NO, "It was true, and the newest year is under $15"))),
}


class Lasts(NamedTuple):
    """How many company-years there were in which the reason was true, and of 100: no longer true within three years, still true, and without reports by then."""
    count: int
    broke: int
    held: int
    gone: int


class Followed(NamedTuple):
    """What came after a change at other companies: how many there were, and how many of 100 went back to true."""
    count: int
    back: int


# Counted from SEC filings on 2026-12-31. The years in which a reason was true are 2010 to 2022, and what followed runs to 2025
LASTS = {GROWTH: Lasts(3038, 60, 26, 14), PROFIT: Lasts(10148, 19, 72, 9), MARGIN: Lasts(2875, 23, 62, 15)}
JUST_BROKE = {GROWTH: Followed(662, 46), PROFIT: Followed(596, 84), MARGIN: Followed(233, 41)}  # true again within three years
STILL_BROKEN = {GROWTH: Followed(534, 33), PROFIT: Followed(270, 64), MARGIN: Followed(187, 26)}  # not true again a year later: within two more
GOT_WEAKER = {GROWTH: Followed(300, 27), MARGIN: Followed(169, 53)}  # true again within three years, before it was no longer true
BROKE_AFTER = {GROWTH: 66, MARGIN: 43}  # and how many of 100 were no longer true first


class Check(NamedTuple):
    state: str
    now: str  # the newest figure, in a few words
    said: str  # one or two sentences
    bars: list  # [(year, value or None)], the newest last
    since: int | None  # how many years ago the reason was last true. None if it wasn't in any year we have
    small: bool  # whether its sales were too small for the counts then
    end: pd.Timestamp  # of the newest year


# ---------------------------------------------------------------- what the visitor chose

def clean(saved):
    """{ticker: {"why", "said", "on"}}, without what this page didn't write. It comes from the visitor's own browser, which can hold anything."""
    found = {}
    for ticker, one in (saved.items() if isinstance(saved, dict) else ()):
        if not isinstance(ticker, str) or not 0 < len(ticker) <= 30 or not isinstance(one, dict) or one.get("why") not in (*REASONS, OTHER) or len(found) == MOST:
            continue
        said = " ".join(str(one.get("said") or "").split())[:MOST_LETTERS] if one["why"] == OTHER else ""
        if one["why"] == OTHER and not said:
            continue
        day = pd.to_datetime(one.get("on"), format="%Y-%m-%d", errors="coerce") if isinstance(one.get("on"), str) else pd.NaT
        found[ticker] = {"why": one["why"], **({"said": said} if said else {}), **({"on": f"{day:%Y-%m-%d}"} if pd.notna(day) else {})}
    return found


# ---------------------------------------------------------------- figures

def table(statements, sectors, reports):
    """The newest years of every company that can be checked, in millions of dollars. Banks, insurers and real estate count their sales in another way.
    reports has the addresses of yearly reports, and the newest year gets the one that it came from."""
    years = statements[statements["kind"].eq("year") & ~statements["isBank"].fillna(False).astype(bool) & ~statements["ticker"].map(sectors).isin(LEFT_OUT)]
    out = pd.DataFrame({
        "ticker": years["ticker"].astype(str), "end": pd.to_datetime(years["periodEnd"]), "sales": years["revenue"], "operating": years["operatingIncome"], "net": years["netIncome"],
        "cash": years["operatingCash"], "bought": years[["goodwill", "intangibles"]].sum(axis=1, min_count=1),
    })
    out = out.sort_values(["ticker", "end"]).groupby("ticker").tail(YEARS).reset_index(drop=True)
    links = reports.assign(end=pd.to_datetime(reports["period"], errors="coerce"), filed=pd.to_datetime(reports["filed"], errors="coerce") if "filed" in reports else pd.NaT).dropna(subset=["end"]).drop_duplicates(["ticker", "end"])[["ticker", "end", "url", "filed"]]
    out = out.merge(links, on=["ticker", "end"], how="left")
    newest = ~out.duplicated("ticker", keep="last")
    out["url"], out["filed"] = out["url"].where(newest), out["filed"].where(newest)
    return out.astype({"ticker": "category", **dict.fromkeys(NUMBERS, "float32")})


def with_shares(rows):
    """The same rows with growth and margin. Two reports count as a year apart only if they are."""
    rows = rows.sort_values("end").reset_index(drop=True).astype(dict.fromkeys(NUMBERS, float))
    before, apart = rows["sales"].shift(), rows["end"].diff().dt.days.between(350, 380)
    good = rows["sales"] > 0
    return rows.assign(follows=apart, growth=(rows["sales"] / before - 1).where(apart & (before > 0) & good), margin=(rows["operating"] / rows["sales"]).where(good))


def _year(end):
    """The year that a report is for. Some companies' years end in the first days of January."""
    return (end - pd.Timedelta(days=7)).year


def in_year(end):
    """2025 for a year that ends with the calendar's, and otherwise the month of its end, as companies number such years in different ways."""
    late = end - pd.Timedelta(days=7)
    return f"in {late.year}" if late.month == 12 else f"in the year to {late:%B %Y}"


def percent(share, *edges):
    """12%, or 9.6% where the size or an edge asks for it: 19.9% isn't 20%."""
    size = abs(share) * 100
    near = any((round(size) >= edge * 100) != (size >= edge * 100) for edge in edges)
    return f"{size:.1f}%" if size < 9.95 or near else f"{size:.0f}%"


def of_100(share, *edges):
    size = share * 100
    near = any((round(size) >= edge * 100) != (size >= edge * 100) for edge in edges)
    if near and all((round(size, 1) >= edge * 100) == (size >= edge * 100) for edge in edges):
        return f"${size:.1f}"
    return f"${size:.2f}" if size < 9.95 or near else f"${size:.0f}"


def _grew(share):
    if abs(share) < .0005:
        return "stayed the same"
    return f"{'grew' if share > 0 else 'fell'} {percent(share, .1, .2)}"


def _kept(share):
    return f"made {of_100(share, .15, .2)} from each $100 of sales" if share >= 0 else f"lost {of_100(-share)} on each $100 of sales"


# ---------------------------------------------------------------- the checks

def _judge(values, reason, held):
    """The state of a reason that has two edges, from its value in each year."""
    now, before = values[-1], values[-2] if len(values) > 1 else np.nan
    if now >= reason.fast:
        return TRUE if before >= reason.fast else ONCE
    if not held:
        return NEVER
    return WEAKER if now >= reason.slow else NO


def check(rows, why, today):
    """A Check of one company's rows in table(), or None if its reports can't tell."""
    if why not in REASONS or rows is None or len(rows) < 2:
        return None
    rows, reason = with_shares(rows), REASONS[why]
    if (pd.Timestamp(today) - rows["end"].iloc[-1]).days > OLD:
        return None
    return _check_profit(rows) if why == PROFIT else _check_share(rows, why, reason)


def _bars(rows, values):
    return [(_year(end), None if pd.isna(value) else float(value)) for end, value in zip(rows["end"], values)][-SHOWN:]


def _check_share(rows, why, reason):
    values = rows[why].tolist()
    if pd.isna(values[-1]) or pd.isna(values[-2]):
        return None
    true = [at for at in range(1, len(values)) if rows["follows"].iloc[at] and values[at] >= reason.fast and values[at - 1] >= reason.fast]
    last, state = true[-1] if true else None, _judge(values, reason, bool(true))
    when, held = in_year(rows["end"].iloc[-1]), in_year(rows["end"].iloc[last]) if true else ""
    now, past = values[-1], values[-2]
    known = sum(pd.notna(value) for value in values)
    edges = ("20%", "10%") if why == GROWTH else ("$20", "$15")
    if why == GROWTH:
        words = f"Sales {_grew(now)} {when}"
        tell = _grew
        subject = "Sales"
        never = f"Sales didn't grow 20% or more two years in a row in any of the {known} years we checked."
    else:
        words = f"{of_100(now, .15, .2)} from each $100 {when}" if now >= 0 else f"An operating loss {when}"
        tell = _kept
        subject = "It"
        never = f"It didn't make $20 or more from each $100 two years in a row in any of the {known} years we checked."
    pronoun, under = ("they" if why == GROWTH else "it"), ""
    if state in (WEAKER, NO) and now >= 0:
        edge = edges[0] if state == WEAKER else edges[1]
        under = f", under {edge}"
    said = f"{subject} {tell(now)} {when}{under}. The year before, {pronoun} {tell(past).removesuffix(' from each $100 of sales')}."
    if state == ONCE:
        said += " This reason needs two years in a row."
    elif state == NEVER:
        said += f" {never}"
    elif state != TRUE and last < len(values) - 2:
        said += f" This reason was last true {held}."
    if state == WEAKER:
        words += f", under {edges[0]}"
    return Check(state, words, said, _bars(rows, values), len(values) - 1 - last if true else None, bool(true) and not rows["sales"].iloc[last] >= LEAST_SALES, rows["end"].iloc[-1])


def _check_profit(rows):
    net = rows["net"].tolist()
    recent, in_a_row = net[-PROFIT_YEARS:], rows["follows"].tolist()
    if len(recent) < PROFIT_YEARS or any(map(pd.isna, recent)) or not all(in_a_row[-PROFIT_YEARS + 1:]):
        return None
    good = lambda at: all(value > 0 for value in net[at - PROFIT_YEARS + 1:at + 1]) and all(in_a_row[at - PROFIT_YEARS + 2:at + 1])
    true = [at for at in range(PROFIT_YEARS - 1, len(net)) if good(at)]
    last = true[-1] if true else None
    losses, end, when = [at for at, value in enumerate(net) if value <= 0], rows["end"], in_year(rows["end"].iloc[-1])
    if last == len(net) - 1:
        state, words = TRUE, f"Profit in {PROFIT_YEARS} of {PROFIT_YEARS} years"
        said = f"It made a profit in each of the last five years, {_amount(net[-1])} {when}."
    else:
        worst = losses[-1]
        state = NO if true else NEVER
        lost = f"ost {_amount(-net[worst])} {in_year(end.iloc[worst])}" if net[worst] else f"ade no profit {in_year(end.iloc[worst])}"
        words = ("L" if net[worst] else "M") + lost
        said = f"It {'l' if net[worst] else 'm'}{lost}{f', and made {_amount(net[-1])} {when}' if worst != len(net) - 1 else ''}."
        if (years := sum(value <= 0 for value in recent)) > 1:
            said += f" It had {years} years with a loss in the last five."
        said += _about_loss(rows, worst)
    return Check(state, words, said, _bars(rows, net)[-PROFIT_YEARS:], len(net) - 1 - last if true else None, bool(true) and not rows["sales"].iloc[last] >= LEAST_SALES, end.iloc[-1])


def _amount(millions):
    for size, name in ((1e6, "trillion"), (1e3, "billion"), (1, "million")):
        if millions >= .9995 * size:
            number = millions / size
            return f"${number:,.0f} {name}" if number >= 99.95 else f"${number:,.1f} {name}"
    return f"${millions * 1e6:,.0f}"


def _about_loss(rows, at):
    """What the same report says about a loss: whether the business itself brought in cash, and whether what it once bought lost value."""
    row, words = rows.iloc[at], ""
    lost = -row["net"]
    if lost > 0 and at and rows["follows"].iloc[at] and (fell := rows["bought"].iloc[at - 1] - row["bought"]) >= lost / 2:
        words += f" On paper, brands and businesses it had bought lost {_amount(fell)} of value, which costs no cash."
    if lost > 0 and row["cash"] > 0:
        words += f" The business still brought in {_amount(row['cash'])} of cash."
    return words


def when_saved(rows, why, day):
    """The state of a reason on the day it was saved, from the reports there were by then, or None. A yearly report comes about 75 days after the year."""
    if rows is None or not day:
        return None
    found = check(rows[rows["end"] + pd.Timedelta(days=75) <= pd.Timestamp(day)], why, day)
    return found.state if found else None


def since_saved(rows, why, day):
    """[(which report, what it said)] since the day a reason was saved: the day itself and each report after it. Empty if they can't tell."""
    then = when_saved(rows, why, day)
    if then is None:
        return []
    rows, day = with_shares(rows), pd.Timestamp(day)
    known = rows["end"] + pd.Timedelta(days=75) <= day
    losses = rows.loc[known & (rows["net"] <= 0), "end"] if why == PROFIT else ()
    steps = [("When you saved it", "True" if then == TRUE else "True for one year only" if then == ONCE else then.capitalize() if then in (WEAKER, NO) and why != PROFIT else f"Not true yet{f', because of a loss {in_year(losses.iloc[-1])}' if len(losses) else ''}")]
    held, last = then in (TRUE, WEAKER, NO), then
    for at in range(int(known.sum()), len(rows)):
        found = check(rows[:at + 1][["end", *NUMBERS]], why, rows["end"].iloc[at])
        if not found:
            continue
        true = found.state == TRUE
        said = found.state if true and last == TRUE else "True" if true else "True for one year only" if found.state == ONCE else found.state if held else "Not true yet"
        steps.append(("Report for " + in_year(rows["end"].iloc[at]).removeprefix("in "), said.capitalize()))
        held, last = held or true, found.state
    return steps if len(steps) > 1 else [*steps, ("Yearly reports since", "None yet")]


def followed(check, why):
    """(which counts fit this company now, the numbers), or None if we counted nothing like it."""
    if check.since is None or check.small:
        return None
    if check.state == TRUE:
        return "lasts", LASTS[why]
    if check.state == WEAKER and check.since == 1:
        return "weaker", GOT_WEAKER[why]
    if check.state != NO:
        return None
    edge = REASONS[why].slow
    late = [value for _, value in check.bars[-check.since:]] if check.since <= len(check.bars) else []
    if not late or any(value is None for value in late):
        return None
    broken = [value < edge if why != PROFIT else value <= 0 for value in late]
    first = broken.index(True)
    back = [value >= REASONS[why].fast if why != PROFIT else value > 0 for value in late]
    if first > 2 or any(back[first:]):  # the counts are of reasons that broke within three years
        return None
    return {len(late) - 1: ("broke", JUST_BROKE[why]), len(late) - 2: ("broken", STILL_BROKEN[why])}.get(first)


ORDER = NO, NEVER, WEAKER, ONCE, TRUE
