"""What comes next and what just came out, as lines for Home: economic reports, company results and what is expected of them."""

from urllib.parse import quote

import pandas as pd

import countries
import home_stories
import market_today as market
import outcomes
import reports_view
import results_moves

LARGE = {"us": 50e9, "in": 1e5 * countries.CRORE}  # companies whose results many wait for
REPORTS = "markets?view=Calendar&part=Economic+Reports"
RESULTS = "markets?view=Calendar"
MOST_OUT = 3
PROFIT, SALES = "Profit a Share", "Sales"
LATEST = 80  # days after a quarter's end by which its results are out
LOOK_FOR = {  # where no number is expected
    "Fed Minutes": "Look for whether more of its members lean toward higher or lower interest rates.",
    "Federal Reserve Interest Rate Decision": "Look for whether interest rates change, and what the Fed says about the next months.",
}


def a_share(value, country):
    return f"{'−' if round(value, 2) < 0 else ''}{countries.exact(abs(value), country)}"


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


def ahead(snapshot, now, world, estimates):
    """The next economic report and the next large company, as {what, said, when, link}."""
    country, lines = market.country_of(snapshot), []
    now = pd.Timestamp(now)
    figures = {(row["name"], f"{pd.Timestamp(row['time']):%Y-%m-%d}"): row for row in world.to_dict("records") if row["country"] == reports_view.HOME} if country is countries.US else {}
    first = next((event for event in market.coming_events(snapshot, now) if pd.Timestamp(event["time"]) > now), None)
    if first:
        about = figures.get((first["name"], f"{pd.Timestamp(first['time']):%Y-%m-%d}"), {})
        expected, before = (reports_view.figure(first["name"], about.get(name)) for name in ("expected", "before"))
        said = LOOK_FOR.get(first["name"], "") or " ".join(filter(None, (expected and f"Expected {_in_text(expected)}.", before and f"Last time {_in_text(before)}.")))
        lines.append({"what": first["name"], "said": said, "when": countries.stamp(pd.Timestamp(first["time"]), country), "link": REPORTS})
    table = due(market.stock_table(snapshot), now, country)
    if len(table):
        row = table.iloc[0]
        said = "is expected to report" if row["nextEarningsIsEstimate"] else "reports its results"
        lines.append({"what": f"{home_stories.short_name(row['company'])} {said}", "said": expected_of(row["ticker"], row["day"], estimates, country), "when": day_of(row), "link": f"stock?stock={quote(row['ticker'])}", "ticker": row["ticker"]})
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


def _line(one, country, stories):
    is_report = one["kind"] == "report"
    if one["name"] in stories:
        return {"what": one["name"], "said": "What they say, in plain words.", "link": stories[one["name"]], "time": one["time"], "ticker": ""}
    if one.get("actual") is None:
        return {"what": one["name"] if is_report else f"{one['name']}’s results", "said": "Out now. Read the report.", "link": one["link"], "time": one["time"], "ticker": one["ticker"]}
    said = report_came(one) if is_report else came(one, country)
    return {"what": one["name"] if is_report else f"{one['name']}’s results", "said": said, "link": REPORTS if is_report else f"stock?stock={quote(one['ticker'])}", "time": one["time"], "ticker": one["ticker"]}


def just_out(kept, now, sizes, country=countries.US, stories={}):
    """(the lines about the past day: economic reports first, then the largest companies, how the others did in one sentence or "").
    stories has the address of our own page about a report, by its name."""
    kept = outcomes.newest(kept, now.timestamp())
    reports = [one for one in kept if one["kind"] == "report"]
    large = sorted((one for one in kept if one["kind"] == "results" and one.get("expected") is not None and sizes.get(one["ticker"], 0) >= LARGE[country.code]), key=lambda one: (one.get("actual") is None, -sizes[one["ticker"]]))
    reports.sort(key=lambda one: (one.get("actual") is None, -one["time"]))
    chosen = [*reports[:MOST_OUT - 1 if large else MOST_OUT], *large]
    chosen, rest = chosen[:MOST_OUT], ""
    if len(large) > sum(one["kind"] == "results" for one in chosen):
        known = [one for one in large if one.get("actual") is not None and one.get("expected") is not None]
        above = sum(round(one["actual"], 2) > round(one["expected"], 2) for one in known)
        rest = f"{len(large)} large companies reported in the past day" + (f". {above} of the {len(known)} confirmed so far did better than expected." if len(known) > 4 else ".")
    return [_line(one, country, stories) for one in chosen], rest
