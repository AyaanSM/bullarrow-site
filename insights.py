"""One finding for each page under Insights: a line for the menu, and a title, a sentence and a small picture for the front page (insights_view.py).

Every figure comes from what the page itself shows, at the moment the site is made, so nothing here is typed by hand. A page without its
data, as the private ones in a copy of the repository, has no finding, and the menu then says what the page is for.
"""

import functools
import json
import logging
import math
from pathlib import Path
from typing import NamedTuple

import pandas as pd

import boss_years_view
import company_signs
import company_signs_view
import company_worries_view
import fund_odds
import growth_price
import growth_view
import home_stories
import new_shares
import new_shares_view
import takeovers
import takeovers_view
import tool_data as data

NEWEST = 50  # companies, as on Company Fears
NAMED = {"Truckers": "trucking companies", "Home Builders": "home builders", "Stores": "stores", "Restaurants": "restaurant companies", "Hospitals": "hospital companies", "Utilities": "utilities"}  # industries in a sentence
RECORD = Path(__file__).parent / "data" / "new_shares_model.json"


class Row(NamedTuple):
    name: str
    value: str  # as words
    size: float | None = None  # for a bar. Without one, the row is a line of a list
    tone: str = ""  # "down" for what is serious
    ticker: str = ""  # for its logo
    about: str = ""
    sure: float | None = None  # the low end of a range. From here to size the bar is paler


class Finding(NamedTuple):
    line: str  # for the menu, with ** around the figure
    title: str
    text: str
    rows: tuple
    note: str  # what the figures count, and of when
    tickers: tuple = ()  # logos beside the page's name
    most: float | None = None  # what a full bar stands for, if not the largest of the rows


def _whole(value):
    """Rounded as the pages' scripts do it: 18.5 is 19."""
    return str(math.floor(value + .5))


def fears():
    rows = company_worries_view.rows()
    newest = sorted((row for row in rows if row[11]), key=lambda row: -row[6])[:NEWEST]
    named = [row for row in newest if row[8]]
    told = [row for row in named if row[10]][:3]
    if len(newest) < NEWEST or len(told) < 3:
        return None
    return Finding(
        f"**{len(named)} of the {NEWEST}** largest companies warn of new risks", f"{len(named)} of the {NEWEST} Largest Companies Warn of New Risks", "What they added to their risks in the newest report, in our words.",
        tuple(Row(home_stories.short_name(row[1]), "", ticker=row[0], about=row[10][0]) for row in told), "New since the report of the year before")


def shares():
    record = json.loads(RECORD.read_text())["record"]
    level, middle = record["levels"][-1], record["money"]["middle"]
    many, tones = f"{100 * level['share']:.0f}", ("", "", "", "down")
    return Finding(
        f"**{many} of 100** we rated Very High risk had 25% more shares a year later", f"Where the Risk Was Very High, $1,000 Became ${middle[-1]:,}", f"The middle case after a year. {many} of 100 such companies had 25% more shares, so each old one owned a fifth less.",
        tuple(Row(name, f"${value:,}", value, tone) for name, value, tone in zip(new_shares.LEVELS, middle, tones)), f"What $1,000 became in a year, by our rating of the risk, {record['span']}")


def growth():
    ticker = growth_view.START
    final_pe, one, row = growth_price.start_of(ticker)
    if one is None:
        return None
    ask = growth_view.Ask(ticker, row, one, final_pe, growth_price.YEARS, growth_price.WANTED / 100)
    low, high = ask.range
    if low <= growth_price.HOLDS:
        return None
    known = [Row(name, growth_view.percent(value), max(value, 0)) for name, value in ((f"Past {one['counted']:.0f} years", one["past"]), ("Analysts expect", one["expected"])) if pd.notna(value)]
    owner = home_stories.possessive(ask.name)
    return Finding(
        f"For any company. {ask.name} needs **{ask.rate}** more {ask.noun} a year", f"{owner} Price Needs {ask.rate} More {ask.noun.title()} a Year", growth_view.verdict(ask),
        (Row("Needed for its price", ask.rate.replace(" to ", "–").replace("%–", "–"), high, sure=low), *known), f"Growth of {ask.noun} a year. The pale part is the range", (ticker,))


def bosses():
    found = boss_years_view.full()
    lost = boss_years_view.lost(found)
    large = sorted(found.items(), key=lambda pair: -pair[1]["cap"])[:boss_years_view.LARGE]
    worst = sorted((pair for pair in large if pair[1]["five"][0] < 100), key=lambda pair: -boss_years_view.promised(pair[1]))[:3]
    share, pay = _whole(100 * len(lost) / len(found)), sum(map(boss_years_view.promised, lost)) / 1000
    return Finding(
        f"At **{share} in 100** companies bosses were paid while holders lost money", f"{share} in 100 Companies Lost Money for Shareholders", f"Their bosses were promised ${pay:.0f} billion. The three large ones with the most pay:",
        tuple(Row(one["name"], f"${one['five'][0]:,.0f}", one["five"][0], ticker=ticker) for ticker, one in sorted(worst, key=lambda pair: pair[1]["five"][0])), "What $100 in shares became over five years. A full bar is $100", most=100)


def offers():
    listed, closes = data.load("takeovers"), data.load("prices")
    if listed.empty or closes.empty:
        return None
    found = takeovers.measured(listed, closes, data.scan_table()["marketCap"])
    watched, wide = [one for _, one in takeovers.to_watch(found)], int(found["gap"].ge(takeovers.WIDE).sum())
    if not watched:
        return None
    first, name = watched[0], lambda one: home_stories.short_name(one.company)
    doubted = first.gap >= takeovers.WIDE
    reason = f"{first.note}. " if doubted and pd.notna(first.note) and first.note else ""
    beside = lambda gap: "far below" if gap >= takeovers.WIDE else "above" if gap <= takeovers.ABOVE else "close to"
    far = f"{wide} {'trade' if wide != 1 else 'trades'} far below the price offered"
    return Finding(
        f"**{len(found)} offers** are open. {far}", f"Investors Doubt That {name(first)} Will Be Sold" if doubted else f"{len(found)} Companies Have an Open Offer", f"{reason}{len(found)} offers are open today, and {far}. If a sale fails, the price can fall.",
        tuple(Row(name(one), takeovers_view.percent(one.gap), ticker=one.ticker, about=f"Price {beside(one.gap)} the offer by {home_stories.short_name(one.buyer)}") for one in watched),
        f"Gain or loss if it goes through, from the price of {takeovers_view.day_text(closes.index[-1], True)}")


def private():
    market = data.private_market()
    if not market:
        return None
    weak, days = (market[name][-5:] for name in ("weakSoft", "quarters"))
    now, was = _whole(weak[-1]), _whole(weak[0])
    return Finding(
        f"**{now} in 100** software companies have a loan valued below \\$90 per \\$100", f"{now} in 100 Software Companies Have a Weak Private Loan",
        f"A year before it was {was}. Weak means that fund managers value the loan below $90 per $100 lent.",
        tuple(Row(company_signs.quarter(str(pd.Period(day, 'Q'))), _whole(value), int(_whole(value))) for day, value in zip(days, weak)), "Software companies with a weak private loan, of 100")


def industries():
    found = company_signs.table()
    change, name, values = max(company_signs_view.by_change(found), key=lambda row: abs(row[0]))
    now, was, quarters = _whole(values[-1]), _whole(values[-5]), found["quarters"]
    own = found["industries"][name]
    inside = NAMED.get(name, f"companies in {name}")
    way = "up" if change > 0 else "down"
    return Finding(
        f"**{now}%** of {inside} sell more, {way} from {was}% a year before", f"{now}% of {inside.title() if name in NAMED else f'Companies in {name}'} Sell More Than a Year Ago", f"That is {own['grew'][-1]} of {own['n'][-1]}. A year before it was {was}%. No other industry changed as much.",
        tuple(Row(company_signs.quarter(quarters[at]), f"{_whole(values[at])}%", int(_whole(values[at]))) for at in range(-5, 0)), "Companies that sold more than in the same quarter a year before", most=100)


def funds():
    """What became of managed funds. Counted over all of them: visitors see no grades, so nothing here may speak of those."""
    kept, behind, gone = fund_odds.ANY["US large"]
    return Finding(
        f"**{kept} of 100** managed US funds kept up with their index over five years", f"{kept} of 100 Managed Funds Kept Up With Their Index", "Managed funds try to beat the market. Here is what became of those that own large US companies.",
        (Row("Kept up", str(kept), kept), Row("Fell behind", str(behind), behind), Row("Closed or merged", str(gone), gone)), "Of 100 funds, after five years that began in 2018 to 2020", most=100)


FINDERS = {"Company Fears": fears, "New Share Risk": shares, "Realistic Growth": growth, "What Bosses Are Paid For": bosses, "Companies Being Bought": offers, "Private Loans": private, "Industry Sales": industries, "Fund Reports": funds}


@functools.lru_cache(maxsize=1)
def _all(_state):
    found = {}
    for page, find in FINDERS.items():
        try:
            one = find()
        except Exception:  # a page whose data changed its form must not take the menu of every page with it
            logging.exception("No finding for %s", page)
            continue
        if one and not any(isinstance(row.size, float) and math.isnan(row.size) for row in one.rows):
            found[page] = one
    return found


def everything():
    """{page: its finding}, by the names in app.py's PAGES."""
    return _all((str(pd.Timestamp.now().date()), *(data.modified(name) for name in ("prices", "takeovers", "stocks", "estimates"))))


def lead(found):
    """The page whose finding opens the front page: the offers, whose prices change every day."""
    return "Companies Being Bought" if "Companies Being Bought" in found else next(iter(found), None)
