"""What comes next and what just came out, as lines for Home: economic reports, company results and what is expected of them."""

from urllib.parse import quote

import pandas as pd

import countries
import economic_estimates_view as estimates_view
import home_stories
import market_today as market
import outcomes
import reports_view
import results_moves

LARGE = {"us": 50e9, "in": 1e5 * countries.CRORE}  # companies whose results many wait for
RECORD = "markets?view=Calendar&part=How+Our+Estimates+Did"  # our estimates beside their results
REPORTS = "markets?view=Calendar&part=Economic+Reports"
RESULTS = "markets?view=Calendar&part=Company+Results"
MOST_OUT = 3
PROFIT, SALES = "Profit a Share", "Sales"
NONE = pd.DataFrame()
LATEST = 80  # days after a quarter's end by which its results are out
SOON = 14  # days in which a report with an estimate of ours goes before the very next one
LOOK_FOR = {  # where no number is expected
    "Fed Minutes": "Look for whether more of its members lean toward higher or lower interest rates.",
    "Federal Reserve Interest Rate Decision": "Look for whether interest rates change, and what the Fed says about the next months.",
}


def a_share(value, country):
    return f"{'−' if round(value, 2) < 0 else ''}{countries.exact(abs(value), country)}"


def _jobs(value):
    return f"{estimates_view.number('Jobs added', abs(value))} {'lost' if value < 0 else 'added'}"


def range_of(name, low, high):
    """10,000 to 214,000, or 5,000 lost to 214,000 added where it goes both ways."""
    if "Jobs" in name:
        return f"{_jobs(low)} to {_jobs(high)}" if low < 0 < high else " to ".join(estimates_view.number("Jobs added", value) for value in (low, high))
    return " to ".join(_in_text(reports_view.figure(name, value)).split(" ")[0] for value in (low, high))


def size_of(name, off):
    """How far an estimate was off, in the report's own unit."""
    return estimates_view.number("Jobs added", abs(off)) if "Jobs" in name else f"{abs(off):g} point{'' if abs(off) == 1 else 's'}"


def our_report(name, time):
    """What we expect of an economic report that isn't out yet, in words, or ""."""
    ours = estimates_view.before(name, time)
    if ours is None:
        return ""
    return f"BullArrow estimate of {_made(ours)}: {_in_text(reports_view.figure(name, ours['estimate']))}, likely {range_of(name, ours['low'], ours['high'])}."


def range_figures(name, time):
    """The same as figures, for the picture on Home: {name: (value, in words)} with our estimate, its likely range and, where known, last month's figure."""
    ours = estimates_view.before(name, time)
    if ours is None or pd.isna(ours["low"]) or pd.isna(ours["high"]):
        return None
    write = lambda value: estimates_view.number(ours["report"], value, True) if "Jobs Added" in name else reports_view.figure(name, value).split(" ")[0]  # noqa: E731
    found = {"made": _made(ours), **{key: (float(ours[key]), write(ours[key])) for key in ("estimate", "low", "high")}}
    if pd.notna(ours.get("last")):
        found["last"] = float(ours["last"]), write(ours["last"])
    return found


def _made(ours):
    day = pd.Timestamp(ours["made"])
    return f"{day:%b} {day.day}"


def how_close(name, time, actual):
    """Our estimate beside what an economic report said, or "". A miss is told like a hit."""
    ours = estimates_view.before(name, time)
    if ours is None:
        return ""
    said = f"BullArrow estimate of {_made(ours)}: {_in_text(reports_view.figure(name, ours['estimate']))}"
    if actual is None:
        return f"{said}."
    off = round(ours["estimate"] - actual, 1)
    size = size_of(name, off)
    where = "inside" if ours["low"] <= actual <= ours["high"] else "outside"
    return f"{said}. That was {f'{size} too {'high' if off > 0 else 'low'}' if off else 'exactly right'}, {where} its likely range of {range_of(name, ours['low'], ours['high'])}."


def our_profit(ticker, day, own):
    """Our estimate of the profit per share that a company reports on a day, as a row, or None.

    Only where we count it as analysts do, as the result is set beside it, and only one that was saved on an earlier day."""
    rows = own[own["ticker"].eq(ticker) & own["profitKind"].eq("same")] if "made" in own else own[:0]
    if not len(rows):
        return None
    row, day = rows.iloc[0], pd.Timestamp(day).tz_localize(None).normalize()
    return row if pd.notna(row["eps"]) and _is_of(pd.Timestamp(row["quarterEnd"]), day) and pd.Timestamp(row["made"]) < day else None


def _is_of(quarter, day):
    """Whether results of this day are about the quarter that the estimates are for."""
    return quarter == quarter and pd.notna(quarter) and 0 <= (pd.Timestamp(day).tz_localize(None).normalize() - pd.Timestamp(quarter)).days <= LATEST


def expected_of(ticker, day, estimates, country):
    """What analysts expect of the results of a day, in words, or ""."""
    if ticker not in estimates.index:
        return ""
    row = estimates.loc[ticker]
    if not _is_of(row["soonEnd"], day) or pd.isna(row["soonEps"]):
        return ""
    ago = f", {a_share(row['soonEpsAgo'], country)} a year ago" if pd.notna(row["soonEpsAgo"]) else ""
    return f"Expected {a_share(row['soonEps'], country)} a share{ago}."


def our_results(ticker, day, own, country, actual=None):
    """Our estimate of the profit per share that a company reports on a day, beside the actual one once it is known, in words, or ""."""
    ours = our_profit(ticker, day, own)
    if ours is None:
        return ""
    off = None if actual is None else round(ours["eps"] - actual, 2)
    close = "" if off is None else f" That was {f'{a_share(abs(off), country)} too {'high' if off > 0 else 'low'}' if off else 'exactly right'}."
    return f"BullArrow estimate of {_made(ours)}: {a_share(ours['eps'], country)} a share.{close}"


def expected_figures(ticker, day, estimates, country):
    """What analysts expect of the results of a day, as [(what, figure, beside a year ago)] for profit per share and sales."""
    if ticker not in estimates.index or not _is_of(estimates.at[ticker, "soonEnd"], day):
        return []
    row, found = estimates.loc[ticker], []
    if pd.notna(row["soonEps"]):
        found.append((PROFIT, a_share(row["soonEps"], country), f"Was {a_share(row['soonEpsAgo'], country)}" if pd.notna(row["soonEpsAgo"]) else ""))
    if row["soonSales"] > 0:
        change = row["soonSales"] / row["soonSalesAgo"] - 1 if row["soonSalesAgo"] > 0 else None
        how = "" if change is None or abs(change) > 5 else "Unchanged" if round(change, 2) == 0 else f"{'Up' if change > 0 else 'Down'} {abs(change):.0%}"
        found.append((SALES, countries.money(row["soonSales"], country), how))
    return found


def moved(one, moves, changes, session):
    """(how the stock moved on the first trading day after its results, whether that day is the newest one), or (None, False).

    moves has the finished days: a table of ticker, day and move. changes are those of session, the newest trading day."""
    told = pd.Timestamp(one["time"], unit="s", tz="UTC").tz_convert(countries.US.zone)
    first = pd.Timestamp(told.date()) + pd.Timedelta(days=int(told.hour >= results_moves.CLOSE))
    while not countries.trades_on(first, countries.US):
        first += pd.Timedelta(days=1)
    session = pd.Timestamp(session)
    if session == first and pd.notna(changes.get(one["ticker"])):
        return float(changes[one["ticker"]]), True
    near = moves[moves["ticker"].eq(one["ticker"]) & pd.to_datetime(moves["day"]).between(first, first + pd.Timedelta(days=5))] if len(moves) else moves
    return (float(near["move"].iloc[0]), False) if len(near) else (None, False)


def results_out(kept, now, sizes, least):
    """The companies that reported in the past two weeks, the newest day first and the largest first within it."""
    kept = [one for one in outcomes.newest(kept, now.timestamp(), outcomes.KEEP) if one["kind"] == "results" and sizes.get(one["ticker"], 0) >= least]
    newest = {}
    for one in sorted(kept, key=lambda one: one["time"]):
        newest[one["ticker"]] = one
    day = lambda one: pd.Timestamp(one["time"], unit="s", tz="UTC").tz_convert(countries.US.zone).date()
    return sorted(newest.values(), key=lambda one: (day(one), sizes[one["ticker"]]), reverse=True)


def report_came(one):
    """What came out of an economic report, beside what was expected, in words."""
    if one.get("actual") is None:
        return "Out now."
    write = lambda value: _in_text(reports_view.figure(one["name"], value)) or f"{value:g}"
    said = compared(one["actual"], one.get("expected"), write, True)
    if one.get("expected") is None and one.get("before") is not None:  # nobody told us what was expected, so the last figure gives it a meaning
        now, last = write(one["actual"]), write(one["before"]).split(" ")[0]
        said = f"{now}, the same as last time." if now == write(one["before"]) else f"{now}, {'up' if one['actual'] > one['before'] else 'down'} from {last} last time."
    return said[0].upper() + said[1:]


def came(one, country=countries.US):
    """What a company reported, beside what was expected, in words."""
    if one.get("actual") is None:
        return "The figures are out. We show them once the company’s own report confirms them."
    return compared(one["actual"], one.get("expected"), lambda value: f"{a_share(value, country)} a share")


def due(table, now, country, days=30, least=None):
    """The companies whose results come in the next days, without days that are only a guess where others are known."""
    found = market.coming_results(table, now, days, country)
    found = found[(found["when"] > now) & found["marketCap"].ge(LARGE[country.code] if least is None else least)]
    return found if country is countries.INDIA else found[~found["nextEarningsIsEstimate"].astype(bool)]


def day_of(row):
    session = {"Before the open": ", before the open", "After the close": ", after the close"}.get(row["session"], "")
    return f"{row['day']:%b} {row['day'].day}{session}"


def _next_report(events, now):
    """The next one that we have an estimate for, or the next one of all. The Fed's own days are never passed over."""
    events = [event for event in events if pd.Timestamp(event["time"]) > now]
    near = [event for event in events if pd.Timestamp(event["time"]) <= now + pd.Timedelta(days=SOON)]
    for event in near:
        if event["name"] in LOOK_FOR:
            return event
        alike = [one for one in near if one["time"] == event["time"] and estimates_view.before(one["name"], one["time"]) is not None]
        if alike:  # of those out at the same minute, the one that is watched most
            return min(alike, key=lambda one: one["name"] not in estimates_view.REPORTS.values())
    return events[0] if events else None


def ahead(snapshot, now, world, estimates, own=NONE):
    """The next economic report and the next large company, as {what, said, ours, when, link}. own has our estimates of companies' results."""
    country, lines = market.country_of(snapshot), []
    now = pd.Timestamp(now)
    figures = {(row["name"], f"{pd.Timestamp(row['time']):%Y-%m-%d}"): row for row in world.to_dict("records") if row["country"] == reports_view.HOME} if country is countries.US else {}
    first = _next_report(market.coming_events(snapshot, now), now)
    if first:
        about = figures.get((first["name"], f"{pd.Timestamp(first['time']):%Y-%m-%d}"), {})
        expected, before = (reports_view.figure(first["name"], about.get(name)) for name in ("expected", "before"))
        said = LOOK_FOR.get(first["name"], "") or " ".join(filter(None, (expected and f"Expected {_in_text(expected)}.", before and f"Last time {_in_text(before)}.")))
        lines.append({"what": first["name"], "said": said, "ours": our_report(first["name"], first["time"]) if country is countries.US else "", "range": range_figures(first["name"], first["time"]) if country is countries.US else None, "when": countries.stamp(pd.Timestamp(first["time"]), country), "link": REPORTS})
    table = due(market.stock_table(snapshot), now, country)
    if len(table):
        row = table.iloc[0]
        said = "is expected to report" if row["nextEarningsIsEstimate"] else "reports its results"
        lines.append({"what": f"{home_stories.short_name(row['company'])} {said}", "said": expected_of(row["ticker"], row["day"], estimates, country), "ours": our_results(row["ticker"], row["day"], own, country), "when": day_of(row), "link": f"stock?stock={quote(row['ticker'])}", "ticker": row["ticker"]})
    return lines


def _in_text(figure):
    """195,000 People, as it stands within a sentence."""
    return " ".join(word if word.isupper() else word.lower() for word in figure.split(" "))


def compared(actual, expected, write, is_report=False):
    """An actual figure beside the expected one, in words."""
    if expected is None:
        return f"{write(actual)}."
    if abs(actual - expected) > max(abs(expected) / 2, .1) and not is_report:  # perhaps one of them counts a one-time cost and the other doesn't
        return f"{write(actual)}. Expected {write(expected).split(' ')[0]}."
    short = write(expected).split(" ")[0].rstrip(",")
    where = "as expected" if write(actual) == write(expected) else f"{'above' if actual > expected else 'below'} the {short} expected"
    return f"{write(actual)}, {where}."


def _ours(one, country, own):
    """Our estimate beside what came out, or ""."""
    time = pd.Timestamp(one["time"], unit="s", tz="UTC")
    return how_close(one["name"], time, one.get("actual")) if one["kind"] == "report" else our_results(one["ticker"], time.tz_convert(countries.US.zone), own, country, one.get("actual"))


def _line(one, country, stories, own=NONE):
    is_report = one["kind"] == "report"
    if one["name"] in stories:
        return {"what": one["name"], "said": "What they say, in plain words.", "link": stories[one["name"]], "time": one["time"], "ticker": ""}
    if one.get("actual") is None:
        return {"what": one["name"] if is_report else f"{one['name']}’s results", "said": "Out now. Read the report.", "ours": _ours(one, country, own), "link": one["link"], "time": one["time"], "ticker": one["ticker"]}
    said = report_came(one) if is_report else came(one, country)
    return {"what": one["name"] if is_report else f"{one['name']}’s results", "said": said, "ours": (ours := _ours(one, country, own)), "link": (RECORD if ours else REPORTS) if is_report else f"stock?stock={quote(one['ticker'])}", "time": one["time"], "ticker": one["ticker"]}


def just_out(kept, now, sizes, country=countries.US, stories={}, own=NONE):
    """(the lines about the past day: economic reports first, then the largest companies, how the others did in one sentence or "").
    stories has the address of our own page about a report, by its name, and own our estimates of companies' results."""
    kept = outcomes.newest(kept, now.timestamp())
    reports = [one for one in kept if one["kind"] == "report"]
    large = sorted((one for one in kept if one["kind"] == "results" and one.get("expected") is not None and sizes.get(one["ticker"], 0) >= LARGE[country.code]), key=lambda one: (one.get("actual") is None, -sizes[one["ticker"]]))
    with_ours = {one["id"] for one in reports if estimates_view.before(one["name"], pd.Timestamp(one["time"], unit="s", tz="UTC")) is not None}
    reports.sort(key=lambda one: (one["id"] not in with_ours, one["name"] not in estimates_view.REPORTS.values(), one.get("actual") is None, -one["time"]))
    chosen = [*reports[:MOST_OUT - 1 if large else MOST_OUT], *large]
    chosen, rest = chosen[:MOST_OUT], ""
    if len(large) > sum(one["kind"] == "results" for one in chosen):
        known = [one for one in large if one.get("actual") is not None and one.get("expected") is not None]
        above = sum(round(one["actual"], 2) > round(one["expected"], 2) for one in known)
        rest = f"{len(large)} large companies reported in the past day" + (f". {above} of the {len(known)} confirmed so far did better than expected." if len(known) > 4 else ".")
    return [_line(one, country, stories, own) for one in chosen], rest
