"""The figures of Risk Monitor for the finished site, visitor_tools/risks.js. No Streamlit and no network.

    part_of(...) and the others make the pieces of what the five tabs show. risk_tool_view.py puts them together
    known_file(...)  the name, the sector and the change in three past crashes of every stock and fund, for the search box and for a visitor's own holdings

Everything about the market, the economy and companies is worked out here from the saved tables. Only the sums of a visitor's own holdings are made in the
browser, because those never leave it.
"""

import pandas as pd

import market_risk as risk
import warning_odds as odds

YEARS = 10  # calendar years in the chart of the past
WEEK = pd.Timedelta(days=7)
WARNED = ("debt", "listing_price", "listing_late")  # a warning by its lenders or its exchange
CRASHES = {"2008": ("2007-10-09", "2009-03-09"), "2020": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12")}  # the S&P 500's high and low
MONTH = 21  # trading days
LARGEST = 4  # companies warned this week that Overview names
FEWEST = 30  # companies in an industry, or its share says little
NONE = "none"


def _text(day):
    return f"{pd.Timestamp(day):%Y-%m-%d}"


def _month(period):
    return str(period)


def occasions(table, key):
    """Each time a sign came on: its first month, what came within a year of it, whether trouble came within a year of any of its months, and the S&P 500 a year later.

    None where the year isn't over."""
    outcome, by_month = risk.AFTER[risk.SIGNS[key].part], table.set_index(table["day"].dt.to_period("M"))
    found = []
    for first, last in risk.runs(table, key):
        row = by_month.loc[first]
        known = not pd.isna(row[outcome])
        found.append([_month(first), int(row[outcome]) if known else None, int(by_month.loc[first:last, outcome].fillna(0).max()), round(float(row["change"]), 4) if known else None])
    return found


def in_time(table, keys, fall, down):
    """Whether a light was on at the end of a month between the S&P 500's high and the day it was 20% below it."""
    days = table[table["day"].ge(pd.Timestamp(fall[0])) & table["day"].lt(pd.Timestamp(down))]
    return bool(days[list(keys)].fillna(0).to_numpy().any())


def past_months(table, keys, first):
    """[(month, number of lights on)] from a month on."""
    rows = table[table["day"].ge(first)]
    return [[_month(day.to_period("M")), int(number)] for day, number in zip(rows["day"], rows[list(keys)].fillna(0).sum(axis=1))]


def before_recessions(table, keys):
    """For each recession, newest first: its first month, how many months it took, and for each light whether it was on in the year before (None without a figure)."""
    months, found = table["day"].dt.to_period("M"), []
    for first, last in reversed(risk.RECESSIONS):
        begun = pd.Period(first, "M")
        year = table[months.between(begun - 12, begun - 1)]
        found.append([first, (pd.Period(last, "M") - begun).n + 1, [None if year[key].isna().all() else int(year[key].eq(1).any()) for key in keys]])
    return found


def a_week_ago(now):
    """The signs that were on a week before the newest close, or None as long as no such day was kept."""
    newest = pd.Timestamp(now["when"]["closes"])
    days = [day for day in now.get("past", {}) if pd.Timestamp(day) <= newest - WEEK]
    return now["past"][max(days)] if days and newest - pd.Timestamp(max(days)) <= 2 * WEEK else None


def part_of(found, part, keys, place, calm, limits, near):
    """One of the two parts that are read from lights. place(share) is where the gauge's needle stands for a share."""
    table, now, rates, _, together, on = found
    groups, first = together[part]
    share = lambda number: groups[min(number, max(groups))][1]  # noqa: E731
    average = sum(months * one for months, one in groups.values()) / sum(months for months, _ in groups.values())
    number, before = sum(on[key] for key in keys), a_week_ago(now)
    then = None if before is None else sum(key in before for key in keys)
    others = [key for key in risk.signs_of(part) if key not in keys]
    light = lambda key: {  # noqa: E731
        "key": key, "on": bool(on[key]), "near": bool(near(key)) if key in limits else False, "since": now["since"][key], "value": now["figures"][key],
        "way": round((now["figures"][key] - calm[key]) / (limits[key] - calm[key]), 4) if key in limits else None,
        "after": round(rates[key].after, 4), "without": round(rates[key].without, 4), "times": occasions(table, key)}
    return {
        "share": round(share(number), 4), "usual": round(average, 4), "on": number, "months": groups[min(number, max(groups))][0], "first": int(first), "place": round(place(share(number), average, [one for _, one in groups.values()]), 4),
        "before": None if then is None else {"on": then, "share": round(share(then), 4), "place": round(place(share(then), average, [one for _, one in groups.values()]), 4)},
        "by": {str(count): round(one, 4) for count, (_, one) in groups.items()}, "lights": [light(key) for key in keys], "others": [light(key) for key in others],
    }


def industries(closes, names):
    """How far each industry's fund is below its highest close of the past year, the furthest first."""
    prices = closes[[ticker for ticker in names if ticker in closes]].dropna(how="all").iloc[-252:].ffill()
    down = (prices.iloc[-1] / prices.max() - 1).sort_values()
    return [[names[ticker], round(float(value), 4)] for ticker, value in down.items() if value == value]


def this_week(warnings, size, newest):
    """(companies warned by their exchange or lenders in the week to the newest close, the same a week before, the largest of this week with their warning)"""
    filed, newest = pd.to_datetime(warnings["filed"]), pd.Timestamp(newest)
    given = warnings[warnings["sign"].isin(WARNED)]
    week = lambda weeks: given[filed[given.index].gt(newest - (weeks + 1) * WEEK) & filed[given.index].le(newest - weeks * WEEK)]  # noqa: E731
    now = week(0).drop_duplicates("ticker")
    order = sorted(now.itertuples(), key=lambda row: -(size.get(row.ticker) or 0) if size.get(row.ticker) == size.get(row.ticker) else 0)
    return len(now), week(1)["ticker"].nunique(), [[row.ticker, row.sign] for row in order[:LARGEST]]


def by_industry(warned, stocks, checked):
    """[sector, companies warned, companies checked] of each sector, the largest share first."""
    sector = stocks.set_index("ticker")["sector"]
    all_of, its = sector[sector.index.isin(checked)].value_counts(), sector[sector.index.isin(set(warned) & set(checked))].value_counts()
    return sorted(([name, int(its.get(name, 0)), int(count)] for name, count in all_of.items() if count >= FEWEST and name != "Unknown"), key=lambda row: -row[1] / row[2])


def what_followed(counted):
    """[sign, cases, those that ended in a bankruptcy, rate] of each warning that enough bankrupt companies gave, the worst first, and of no warning."""
    rows = counted[counted["group"].eq(odds.EVERY)]
    rows = rows[rows["sign"].eq(NONE) | rows["bankruptCompanies"].ge(odds.FEWEST_BANKRUPT)]
    found = [[row.sign, int(row.cases), int(row.bankrupt), round(float(row.rate), 5)] for row in rows.sort_values("rate", ascending=False).itertuples()]
    return [row for row in found if row[0] != NONE] + [row for row in found if row[0] == NONE]


def breadth(table):
    """A row for each day: the shares above the three averages, large moves up and down, yearly highs and lows."""
    return {"days": [_text(day) for day in table.index], "stocks": int(table["stocks"].iloc[-1]),
            **{name: [round(float(value), 4) for value in table[name]] for name in ("above20", "above50", "above200")}, **{name: [int(value) for value in table[name]] for name in ("up4", "down4", "highs", "lows")}}


def known_file(stocks, crashes, funds, short):
    """{"stocks": {ticker: [name, sector, changes in the three crashes]}, "funds": {ticker: [name, {sector: share}, changes]}}. short() is a company's name as people say it."""
    lost = crashes.set_index("ticker")[list(CRASHES)]
    of = lambda ticker: [None if value != value else round(float(value), 4) for value in lost.loc[ticker]] if ticker in lost.index else [None] * len(CRASHES)  # noqa: E731
    sectors = [name for name in funds.columns if name not in ("name", "stockShare")]
    inside = lambda row: {name: round(float(row[name]) / float(row[sectors].sum()) * float(row["stockShare"]), 4) for name in sectors if row[name] > 0} if row[sectors].fillna(0).sum() > 0 else {}  # noqa: E731
    return {"stocks": {row.ticker: [short(row.company), row.sector if isinstance(row.sector, str) and row.sector != "Unknown" else None, of(row.ticker)] for row in stocks.itertuples()},
            "funds": {ticker: [row["name"], inside(row), of(ticker)] for ticker, row in funds.iterrows()}}


def light_text(key, now):
    """Where a light stands today, in a few words."""
    value, level = now["figures"][key], now["level"]
    points = f"{'up' if value > 0 else 'down'} {abs(value):.2f} points"
    return {
        "trend": lambda: f"{abs(value):.1%} {'below' if value < 0 else 'above'} its 200-day average.", "rough": lambda: f"{value:.2%} a day. Turns on at 1%.",
        "lenders": lambda: f"Up {value:.2f} points. Turns on at 0.50." if value > 0 else "At its low of the past year.", "curve": lambda: f"1 year costs {level['y1']:.2f}%, 10 years {level['y10']:.2f}%.",
        "jobs": lambda: f"{level['jobs']:.1f}%, up {value:.1f} points. Turns on at 0.5." if value >= .05 else f"{level['jobs']:.1f}%, no higher than its low.", "output": lambda: f"{abs(value):.1%} {'more' if value >= 0 else 'less'} than a year ago.",
        "late": lambda: f"{level['late']:.2f}%, {points} in a year.", "runup": lambda: f"{'Up' if value > 0 else 'Down'} {abs(value):.0%} in three years.", "rates": lambda: f"{points.capitalize()} in a year.", "prices": lambda: f"{value:.1f}%.",
    }[key]()


def closest_pairs(prices, names, most=6):
    """[one, other, how closely they moved together in a year of daily closes] of the pairs that did most. visitor_tools/risks.js does the same for a visitor's own stocks."""
    moved = prices[[name for name in names if name in prices]].pct_change(fill_method=None).iloc[1:].corr(min_periods=60)
    pairs = [(one, other, round(float(moved.loc[one, other]), 2)) for at, one in enumerate(moved) for other in moved.columns[at + 1:] if moved.loc[one, other] == moved.loc[one, other]]
    return [list(pair) for pair in sorted(pairs, key=lambda pair: -pair[2])[:most]]
