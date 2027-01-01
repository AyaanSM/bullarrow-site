"""Picks the stories on Home that need closing prices, new every trading day. day_stories.py finds those of the day itself. No Streamlit, no network and no file access.

Every story is a Story. It names one company, says one thing that the saved data shows, and has one small drawing.
landing_view.py writes them as HTML, and home_page/home.js draws the same story as a picture to share.

The same day always gives the same stories. Things that change slowly, such as what investors reported for a quarter,
are lined up in a fixed order, and each trading day takes the next one. Nothing here says what a price will do.
"""

import re
from typing import NamedTuple
from urllib.parse import quote

import numpy as np
import pandas as pd

import forensic_checks as forensic
import smart_money as smart

WARNING_DAYS = 45  # a warning first raised within these days is new
WARNINGS = 10  # the largest companies with one take turns
INVESTOR_MOVES = 3  # of each investor take turns
SMALLEST_MOVE = 25e6  # dollars
LARGE_ENOUGH = 5e9  # dollars. What investors do with a smaller company interests few
WELL_KNOWN = 1e11  # dollars. Most people have heard of a company this large
FLAT = 0.03  # a smaller change in price is called little changed
POINTS = 64  # that a line is drawn with
CLEAR = 1.3  # the longer bar of a warning by the shorter one. With less, the drawing shows nothing
AGAIN = 20  # trading days. A high after this long a wait is worth telling
LEGAL = re.compile(r"[ ,]+(?:\(The\)|\(Class [A-Z]\)|& Co|& Company|Inc|Incorporated|Corp|Corporation|Limited|Ltd|plc|PLC|p\.l\.c|Co|Company|N\.V|S\.A|S\.p\.A|AG|SE|LLC|L\.P|PBC)\.?$")
MONEY = re.compile(r"[$₹][\d,.]*\d(?: lakh crore| crore| lakh|[KMBT])?")
PERCENT = re.compile(r"(\d+)%")


class Story(NamedTuple):
    kind: str  # investor, warning, option, move, market, high or written, by the news reporter. Then text has paragraphs with an empty line between them
    label: str
    title: str
    text: str
    ticker: str
    drawing: dict  # its "type" is line, pair, ruler, dots or points
    link: str = ""  # a page of this site, with a question mark for what to open there
    link_text: str = ""
    choices: tuple = ()  # only in kept stories from when Home had a quiz


class Pair(NamedTuple):
    """Two amounts to draw side by side: names, how each is written, and how long each bar is."""
    names: tuple
    texts: tuple
    sizes: tuple


KNOWN_AS = {"Advanced Micro Devices": "AMD", "Space Exploration Technologies": "SpaceX", "Rivian Automotive": "Rivian", "Lilly (Eli)": "Eli Lilly", "International Business Machines": "IBM", "Taiwan Semiconductor Manufacturing": "TSMC"}


def short_name(company):
    """Agilent for Agilent, Inc. Several endings can follow each other."""
    name = LEGAL.sub("", LEGAL.sub("", LEGAL.sub("", str(company))))
    return KNOWN_AS.get(name, name)


def turn(day):
    """Counts trading days, so that what takes turns moves on by one each day and not by three over a weekend."""
    return int(np.busday_count("2026-01-01", pd.Timestamp(day).date()))


def based_at_home(stocks, code):
    """Only companies of this country. Many foreign ones trade in the USA too, and Home there speaks of American ones."""
    return stocks[stocks["country"].eq("United States")] if code == "us" and "country" in stocks else stocks


def thinned(closes, most=POINTS):
    """Fewer points for a small line. The first and the last stay."""
    values = closes.dropna().to_numpy(dtype=float)
    return values[np.linspace(0, len(values) - 1, min(most, len(values))).round().astype(int)].round(4).tolist() if len(values) else []


def count_days(days, since):
    """How many of these trading days came after one."""
    return int((days > since).sum())


def day_name(day):
    return f"{pd.Timestamp(day):%B} {pd.Timestamp(day).day}"


def possessive(name):
    return f"{name}’" if name.endswith("s") else f"{name}’s"


# ---------------------------------------------------------------- warnings

def pair_of(flag, detail):
    """The two amounts that a warning compares, read from its own words. None if they can't be read."""
    amounts, parts = MONEY.findall(detail), [int(number) for number in PERCENT.findall(detail)]
    if flag in ("receivables", "inventory"):
        if not parts:
            return None
        name = "Money Owed" if flag == "receivables" else "Unsold Goods"
        if " grew " not in detail.split(", while")[0]:  # it shrank or stayed the same while sales fell more, so the bars show what is left of 100
            lost = 0 if "stayed about the same" in detail else parts[0]
            return Pair(("Sales", name), (f"−{parts[-1]:,}%", f"−{lost:,}%" if lost else "Same"), (100 - parts[-1], 100 - lost))
        fell = "sales fell" in detail
        sales = 0 if "sales were flat" in detail else parts[1] if len(parts) > 1 else None
        if sales is None:
            return None
        return Pair(("Sales", name), (f"{'−' if fell else '+'}{sales:,}%", f"+{parts[0]:,}%"), (0 if fell else sales, parts[0]))
    if flag == "dilution" and parts:
        return Pair(("A Year Ago", "Now"), ("100 shares", f"{100 + parts[0]} shares"), (100, 100 + parts[0]))
    if flag in ("cash_gap", "negative_fcf") and len(amounts) > 1:
        used = flag == "negative_fcf" or "used" in detail
        if used:
            return Pair(("Profit", "Cash Used"), (amounts[0], amounts[1]), (_amount(amounts[0]), _amount(amounts[1])))
        return Pair(("Profit", "Cash from It"), (amounts[0], amounts[1]), (_amount(amounts[0]), _amount(amounts[1])))
    if flag == "other_income" and "came from outside" in detail and parts:
        return Pair(("All Profit", "From Outside"), (amounts[1], amounts[0]), (_amount(amounts[1]), _amount(amounts[0]))) if len(amounts) > 1 else None
    return None


SIZES = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12, "lakh crore": 1e12, "crore": 1e7, "lakh": 1e5}


def _amount(text):
    """The number that countries.money wrote."""
    number = float(re.search(r"[\d,.]*\d", text)[0].replace(",", ""))
    word = re.search(r"[A-Za-z ]+$", text)
    return number * SIZES.get(word[0].strip(), 1) if word else number


WARNING_TITLES = {
    "receivables": "{whose} customers owe it far more than a year ago.",
    "inventory": "{whose} unsold goods are growing faster than its sales.",
    "cash_gap": "{name} reports a profit, but much of it isn’t arriving as cash.",
    "negative_fcf": "{name} makes a profit, but spends more cash than it brings in.",
    "dilution": "Each share of {name} is now a smaller slice of the company.",
    "other_income": "Much of {whose} profit came from outside its business.",
}


def warning(flags, stocks, day, used=()):
    """A company whose reports just started to raise a question. Where nobody knows since when, as in India, the largest ones take turns."""
    known = flags[flags["ticker"].isin(stocks.index) & ~flags["ticker"].isin(used)].copy()
    since = pd.to_datetime(known["since"], errors="coerce")
    is_new = since.notna().any()
    if is_new:
        known = known[since > pd.Timestamp(day) - pd.Timedelta(days=WARNING_DAYS)]
    known["pair"] = [pair_of(flag, detail) for flag, detail in zip(known["flag"], known["detail"])]
    known = known[[pair is not None and max(pair.sizes) >= CLEAR * min(pair.sizes) for pair in known["pair"]]]
    if known.empty:
        return None
    order = known.assign(cap=known["ticker"].map(stocks["marketCap"])).sort_values(["cap", "flag"], ascending=[False, True]).drop_duplicates("ticker").head(WARNINGS)
    row = order.iloc[turn(day) % len(order)]
    name = short_name(stocks.at[row["ticker"], "company"])
    innocent = forensic.CHECKS[row["flag"]].innocent
    when = f" Its report of {day_name(row['since'])} was the first to show it." if is_new else f" From its report for the year to {pd.Timestamp(row['periodEnd']):%B %Y}."
    return Story(
        "warning", "New Warning" if is_new else "Warning Sign", WARNING_TITLES[row["flag"]].format(name=name, whose=possessive(name)),
        f"{row['detail']}{when} It can be harmless: {innocent[0].lower()}{innocent[1:]}", row["ticker"], {"type": "pair", **row["pair"]._asdict()},
        f"stock?stock={quote(row['ticker'])}", "Look Inside",
    )


# ---------------------------------------------------------------- investors

def count(shares):
    """13 million, or 640,000."""
    return f"{shares / 1e9:.1f} billion" if shares >= 9.995e8 else f"{shares / 1e6:.0f} million" if shares >= 9.95e6 else f"{shares / 1e6:.1f} million" if shares >= 9.995e5 else f"{shares:,.0f}"


def what_changed(before, now):
    """A change in the number of shares, as in "doubled its bet on {name}". None for a small one."""
    if not before > 0:
        return "started buying {name}"
    if not now > 0:
        return "sold all of its {name}"
    times = now / before
    if times >= 1.5:
        return "doubled its bet on {name}" if 1.9 <= times < 2.2 else "tripled its bet on {name}" if 2.8 <= times < 3.3 else f"now owns {times:.0f} times as much {{name}}" if times >= 3.3 else f"bought {times - 1:.0%} more {{name}}"
    return "sold nearly all of its {name}" if times <= 0.05 else "sold half of its {name}" if 0.47 <= times <= 0.53 else f"sold {1 - times:.0%} of its {{name}}" if times <= 0.6 else None


def firm_name(item):
    """The name people know, without saying that somebody who has left still decides. Their style says so."""
    return item.firm if not item.person or re.search(r"no longer|has run it|died", item.style) else f"{possessive(item.person)} firm"


def since_then(closes, start):
    """", and how the price went after that day, as a sentence and as a number."""
    earlier = closes[closes.index <= pd.Timestamp(start)].dropna()
    if earlier.empty:
        return None
    change = closes.dropna().iloc[-1] / earlier.iloc[-1] - 1
    return change, "The stock has hardly moved since." if abs(change) < FLAT else f"The stock has {'risen' if change > 0 else 'dropped'} {abs(change):.0%} since."


def investor(moves, people, famous, stocks, prices, day, exact, used=()):
    """What a well-known investor bought or sold in the newest quarter on file. people maps their keys to investor_list.Investor."""
    if moves.empty:
        return None
    quarter = moves["quarter"].max()
    last = moves[moves["quarter"].eq(quarter) & moves["investor"].isin(famous) & moves["ticker"].isin(stocks.index) & ~moves["ticker"].isin(used) & moves["ticker"].isin(prices.columns)]
    last = last.assign(did=[what_changed(before, now) for before, now in zip(last["sharesBefore"].fillna(0), last["shares"].fillna(0))])
    last = last[last["did"].notna() & (last["amount"].abs() >= SMALLEST_MOVE) & last["ticker"].map(stocks["marketCap"]).ge(LARGE_ENOUGH)]
    # The largest move of each investor in a company that everybody knows first, then everyone's second. So no name comes back until all the others had their day
    last = last.assign(size=last["amount"].abs(), place=last["investor"].map({key: at for at, key in enumerate(famous)}), known=last["ticker"].map(stocks["marketCap"]).ge(WELL_KNOWN)).sort_values(["known", "size"], ascending=False, kind="stable")
    last = last.assign(order=last.groupby("investor").cumcount())
    last = last[last["order"] < INVESTOR_MOVES].sort_values(["order", "place"])
    if last.empty:
        return None
    for at in range(len(last)):  # a company whose price isn't known for that long is passed over
        row = last.iloc[(turn(day) + at) % len(last)]
        closes = prices[row["ticker"]].dropna()
        after = since_then(closes, quarter)
        if after:
            break
    else:
        return None
    item, name = people[row["investor"]], short_name(stocks.at[row["ticker"], "company"])
    end = pd.Timestamp(quarter)
    months = f"between {end - pd.DateOffset(months=2):%B} and {end:%B}"
    before, now = row["sharesBefore"], row["shares"]
    said = f"It bought {count(now)} shares" if not before > 0 else f"It sold {count(before)} shares" if not now > 0 else f"It went from {count(before)} to {count(now)} shares"
    known_for = f" {item.firm} was made famous by {item.person}." if item.person and firm_name(item) == item.firm else f" The firm is {item.firm}." if item.person else ""
    return Story(
        "investor", "Top Investors", f"{firm_name(item)} {row['did'].format(name=name)}. {after[1]}",
        f"{said} {months}.{known_for} Its report doesn’t say on which days.", row["ticker"], _marked(closes, quarter, exact), f"top-investors?investor={row['investor']}", "See All Its Moves",
    )


def _marked(closes, start, exact):
    """A year's line with a mark at one day in the past."""
    at = int(closes.index.searchsorted(pd.Timestamp(start), side="right")) - 1
    values = thinned(closes)
    return {
        "type": "line", "values": values, "mark": round(at / max(len(closes) - 1, 1), 4), "marked": f"{exact(closes.iloc[at])} on {day_name(closes.index[at])}", "end": exact(closes.iloc[-1]),
    }


def indian_investor(table, people, stocks, prices, day, exact, used=()):
    """The same from news reports, which give the share of the company and not always the number of shares."""
    known = table[table["ticker"].isin(stocks.index) & table["ticker"].isin(prices.columns) & ~table["ticker"].isin(used) & table["stake"].notna() & table["quarter"].notna() & table["investor"].isin(people)]
    moved = known[known["action"].eq(smart.NEW) | (known["stakeBefore"] > 0) & ((known["stake"] / known["stakeBefore"] - 1).abs() >= 0.05)]
    if moved.empty:
        return None
    moved = moved.assign(cap=moved["ticker"].map(stocks["marketCap"])).sort_values(["cap", "investor"], ascending=False)
    moved = moved.assign(order=moved.groupby("investor").cumcount()).sort_values(["order", "cap"], ascending=[True, False])
    for at in range(len(moved)):
        row = moved.iloc[(turn(day) + at) % len(moved)]
        closes = prices[row["ticker"]].dropna()
        if after := since_then(closes, row["quarter"]):
            break
    else:
        return None
    item, name = people[row["investor"]], short_name(stocks.at[row["ticker"], "company"])
    before, end = row["stakeBefore"], pd.Timestamp(row["quarter"])
    did = f"showed up as an owner of {name}" if not before > 0 else f"bought more {name}" if row["stake"] > before else f"sold some {name}"
    said = f"The stake is {row['stake']:.2f}% of the company" + (f", after {before:.2f}% before" if before > 0 else "")
    return Story(
        "investor", "Top Investors", f"{item.name} {did}. {after[1]}", f"{said}, as news reports said about the end of {end:%B %Y}. Stakes under 1% stay unknown.", row["ticker"],
        _marked(closes, row["quarter"], exact), f"top-investors?investor={row['investor']}", "See All the Stakes",
    )


# ---------------------------------------------------------------- options and moves

def option(contracts, before, stocks, day, exact, money, used=()):
    """The most unusual option contract of a day. contracts is from option_activity.one_per_stock, and before has the tickers of the day before's story."""
    known = contracts[contracts["ticker"].isin(stocks.index) & ~contracts["ticker"].isin([*used, *before]) & contracts["share"].gt(0)]
    out = known["away"].where(known["kind"].eq("Call"), -known["away"])
    known = known[out > 0.05]  # one that is already worth something says less
    if known.empty:
        return None
    row = known.iloc[0]
    name, call, ends = short_name(stocks.at[row["ticker"], "company"]), row["kind"] == "Call", pd.Timestamp(row["ends"])
    aim = "more than tripling" if row["away"] >= 2 else "more than doubling" if row["away"] >= 1 else f"{'rising above' if call else 'falling below'} {exact(row['strike'])}"
    open_before = "None were open the day before." if not row["open"] > 0 else f"At most {row['open']:,.0f} were open the day before." if row.get("at_most") else f"Only {row['open']:,.0f} were open the day before." if row["open"] < row["volume"] / 3 else f"{row['open']:,.0f} were open the day before."
    amount = money(row["money"]).replace("M", " million").replace("B", " billion")
    return Story(
        "option", "Unusual Options", f"{amount} changed hands on {name} {aim}.",
        f"{row['volume']:,.0f} contracts traded on {day_name(day)}. {open_before} Nobody can see who bought or why.", row["ticker"],
        {"type": "ruler", "now": exact(row["share"]), "aim": exact(row["strike"]), "part": round(float(min(row["share"], row["strike"]) / max(row["share"], row["strike"])), 4), "up": bool(call), "ends": f"by {day_name(ends)}, {ends.year}"},
        "options", "See All Unusual Options",
    )


def big_move(stocks, prices, exact, used=()):
    """The large company whose price moved most on the last day."""
    big = stocks[stocks["marketCap"] >= stocks["marketCap"].quantile(0.7)].index
    big = [ticker for ticker in big if ticker in prices.columns and ticker not in used]
    last = prices[big].iloc[-2:]
    change = (last.iloc[1] / last.iloc[0] - 1).dropna()
    if change.empty:
        return None
    ticker = change.abs().idxmax()
    value, closes, name = change[ticker], prices[ticker].dropna().iloc[-66:], short_name(stocks.at[ticker, "company"])
    day = prices.index[-1]
    return Story(
        "move", "Biggest Move", f"{name} {'jumped' if value > 0 else 'fell'} {abs(value):.1%} on {day:%A}.",
        f"No other large company moved more that day. It closed at {exact(closes.iloc[-1])}. The line shows three months.", ticker,
        {"type": "line", "values": thinned(closes), "end": exact(closes.iloc[-1])}, f"stock?stock={quote(ticker)}", "Look Inside",
    )


def at_high(stocks, prices, day, exact, used=()):
    """A large company that closed at its highest price in a year, best after a wait."""
    last = prices.dropna(axis="columns", thresh=int(len(prices) * 0.9))
    last = last[[ticker for ticker in last if ticker in stocks.index]]
    top = last.max()
    highs = last.columns[last.iloc[-1] >= top]
    if not len(highs):
        return None
    earlier = last[highs].iloc[:-1]
    waited = len(earlier) - 1 - earlier.reset_index(drop=True).idxmax()
    records = last.iloc[-1][highs] >= stocks["allTimeHigh"].reindex(highs) if "allTimeHigh" in stocks else pd.Series(False, index=highs)
    order = pd.DataFrame({"record": records, "cap": stocks["marketCap"].reindex(highs), "waited": waited >= AGAIN}).drop(index=[ticker for ticker in used if ticker in highs])
    order = order[order["cap"] >= stocks["marketCap"].quantile(0.7)] if len(order) else order
    if order.empty:
        return None
    order = order.sort_values(["record", "waited", "cap"], ascending=False)
    ticker = order.index[0]
    closes, name = last[ticker].dropna(), short_name(stocks.at[ticker, "company"])
    record = order["record"].iloc[0]
    change, others = closes.iloc[-1] / closes.iloc[0] - 1, len(highs) - 1
    rest = f" {others} other {'stock' if others == 1 else 'stocks'} also closed at a yearly high." if others else " No other stock closed at a yearly high."
    return Story(
        "high", "At a Record" if record else "At a Yearly High", f"{name} has never closed higher." if record else f"{name} hasn’t closed this high in a year.",
        f"{exact(closes.iloc[-1])}, {'up' if change >= 0 else 'down'} {abs(change):.0%} in a year.{rest}", ticker, {"type": "line", "values": thinned(closes), "end": exact(closes.iloc[-1])},
        f"stock?stock={quote(ticker)}", "Look Inside",
    )
