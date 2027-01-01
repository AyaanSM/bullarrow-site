"""What the past of one market says, for its own page: gold, bitcoin, the euro, the Nikkei or the 10-year rate. No Streamlit and no file access.

    clean(closes, currency)             the part of its history that can be trusted
    deepest(closes, least)              its falls from a record, the deepest first
    held(closes)                        what buyers at any time got after 1, 3, 5 and 10 years
    beside(closes, market)              what it did while the stock market fell far
    story(...)                          what visitor_tools/story.js draws, the counterpart of story_chart.of_index()

Everything is counted from daily closes, so a professional can count it again. None of it says what comes next, and the page says so.
"""

import re
from typing import NamedTuple

import pandas as pd

import story_chart

LONGEST_GAP = 45  # days without a price. What is before a longer gap is left out
ODD = .05  # a currency's close that is this far from those around it, and back the next day, is a mistake in the prices
HELD = (1, 3, 5, 10)  # years
TIMES = 2  # a stretch has to fit this often into the history, or its results are one story told again and again
STOCKS_FELL = .15  # from here a fall of the stock market is one that people remember
LATE = 10  # days that a close may be older than the day it stands for
RECENT = 252 * 5  # trading days for "a usual day"
SAME = .005
MARKED, APART, OTHER_WAY = 5, 45, 25  # numbers on a chart, and the days between two of them, or between a rise and a fall, which are two stories
NO_REASON = re.compile(r"Sectors| Too$|^The Dollar (?:Fell|Rose)$")


def clean(closes, currency=False):
    """The closes after the last long gap, without the slips of a day that currency prices have."""
    closes = closes.dropna()
    closes = closes[closes > 0]
    if currency and len(closes) > 5:
        usual = closes.rolling(5, center=True, min_periods=3).median()
        closes = closes[(closes / usual - 1).abs() < ODD]
    gaps = closes.index.to_series().diff().dt.days
    late = gaps[gaps > LONGEST_GAP]
    return closes[late.index[-1]:] if len(late) else closes


class Fall(NamedTuple):
    depth: float  # below zero
    high: pd.Timestamp
    low: pd.Timestamp
    back: pd.Timestamp | None  # the first close at the old high or above it


def under_way(falls, closes):
    """Those that began before the prices do, so that nobody can say from here how deep they were."""
    return [fall for fall in falls if (fall.high - closes.index[0]).days <= 14]


def deepest(closes, least=.1):
    """Every fall from a record close of at least this much, the deepest first. One fall lasts until the record is reached again."""
    days, prices, found = closes.index, closes.to_numpy(), []
    high = low = 0

    def close(back):
        depth = float(prices[low] / prices[high] - 1)
        if depth <= -least:
            found.append(Fall(depth, days[high], days[low], back))

    for at in range(1, len(prices)):
        if prices[at] >= prices[high]:
            close(days[at])
            high = low = at
        elif prices[at] < prices[low]:
            low = at
    close(None)
    return sorted(found, key=lambda fall: fall.depth)


class Held(NamedTuple):
    years: int
    higher: float  # the share of all buying days after which the price was higher
    middle: float
    worst: float
    best: float
    latest: float  # for who bought this long ago today
    fits: int  # how often the stretch fits into the history without counting a day twice


def after_years(closes, years):
    """The change to each day from the same day some years before."""
    before = closes.reindex(closes.index - pd.DateOffset(years=years), method="ffill", tolerance=pd.Timedelta(days=LATE)).to_numpy()
    return pd.Series(closes.to_numpy() / before - 1, index=closes.index).dropna()


def held(closes):
    out = []
    whole = (closes.index[-1] - closes.index[0]).days / 365.25
    for years in HELD:
        if whole < TIMES * years:
            break
        change = after_years(closes, years)
        out.append(Held(years, float((change > 0).mean()), float(change.median()), float(change.min()), float(change.max()), float(change.iloc[-1]), int(whole // years)))
    return out


class Beside(NamedTuple):
    high: pd.Timestamp
    low: pd.Timestamp
    market: float
    own: float  # a share, or points for a rate


def _at(closes, day):
    found = closes[:day]
    return float(found.iloc[-1]) if len(found) and (day - found.index[-1]).days <= LATE else None


def beside(closes, market, points=False):
    """What it did between the high and the low of each far fall of the stock market since its prices begin, the newest first."""
    out = []
    for fall in deepest(market["1990":], STOCKS_FELL):
        first, last = _at(closes, fall.high), _at(closes, fall.low)
        if first and last:
            out.append(Beside(fall.high, fall.low, fall.depth, last - first if points else last / first - 1))
    return sorted(out, reverse=True)


def usual_day(closes):
    """The middle size of a day's move over about five years."""
    return float(closes.pct_change().abs().iloc[-RECENT:].median())


def same_way(closes, other, flip=1, weeks=260):
    """The share of the last weeks in which two markets both rose or both fell, or None with too few weeks. flip=-1 turns the first one round."""
    def moves(line):
        return line.dropna().resample("W-FRI").last().diff()

    both = pd.concat([moves(closes) * flip, moves(other)], axis=1).dropna().iloc[-weeks - 1:-1]  # the newest week isn't over
    both = both[(both != 0).all(axis=1)]
    return float((both.iloc[:, 0] * both.iloc[:, 1] > 0).mean()) if len(both) >= weeks * .75 else None


class Decade(NamedTuple):
    name: str
    low: float
    average: float
    high: float


def decades(closes):
    """The range of each ten years, the newest first, for what goes up and down around a level, such as an interest rate."""
    out = []
    for start, part in closes.groupby(closes.index.year // 10 * 10):
        if len(part) > 250:
            out.append(Decade(f"{start}s", float(part.min()), float(part.mean()), float(part.max())))
    return out[::-1]


def higher_than(closes, years=None):
    """The share of days on which it was lower than now."""
    part = closes if years is None else closes[closes.index > closes.index[-1] - pd.DateOffset(years=years)]
    return float((part < closes.iloc[-1]).mean())


def known(days):
    """The largest days with a known reason, five at most, and of days close together only the largest. That another market or the dollar moved too is no reason. The list below the chart has all days."""
    out = []
    for one in sorted((one for one in days if one["known"] and not NO_REASON.search(one["short"])), key=lambda one: -abs(one["move"])):
        if len(out) < MARKED and all(abs((pd.Timestamp(one["day"]) - pd.Timestamp(other["day"])).days) > (APART if one["move"] * other["move"] > 0 else OTHER_WAY) for other in out):
            out.append(one)
    return sorted(out, key=lambda one: one["day"])


def story(name, inside, label, stood, bars, market, cards, marked, sign, digits, after="", alone=False, meaning="", other="S&P 500", others="the S&P 500", counted="without its dividends", money="$", held=True, lowest_told=True):
    """The five years on the chart, or None if there aren't as many. name starts a sentence, inside stands in one, label is short enough for the end of a line,
    and stood is what its price was, such as "One ounce cost". market has the daily bars of the S&P 500. marked says whether big days are looked for at all. sign, digits and after are how a price is written. alone leaves the S&P 500 out,
    as nobody holds a currency instead of stocks. meaning is a sentence that goes before the others then.
    market can be something else than the S&P 500: other is its name at its line, others the one in a sentence, and counted says how dividends are counted.
    money is the sign both are paid in, or empty for something in another currency than the market. held=False is for what nobody can simply buy and keep, such as oil.
    lowest_told=False says how far it fell instead of what $10,000 was worth at its lowest, for a currency."""
    begin = bars.index[-1] - pd.DateOffset(years=story_chart.YEARS)
    if len(bars) < 2 or bars.index[0] > begin:
        return None
    paid = bars.loc[bars.index >= begin, ["open", "high", "low", "close"]]
    closes, index = paid["close"], market["close"][lambda line: (line.index >= paid.index[0]) & (line.index <= paid.index[-1])]
    if len(index) < 2:
        return None
    first, last = float(closes.iloc[0]), float(closes.iloc[-1])
    change, beside = last / first - 1, float(index.iloc[-1] / index.iloc[0]) - 1
    near = closes  # "on the way" is a fall from a high of these years, not from an older one that the chart doesn't show
    deep, high, low, again = story_chart._deepest(near, paid.index[0])
    ends = bars["close"].groupby(bars.index.year).last()
    years = (ends / ends.shift(1) - 1)[lambda moves: moves.index > begin.year]
    moved = [story_chart._shown({"short": card["title"].removesuffix(" that day."), **card}) for card in cards if pd.Timestamp(card["day"]) > begin]
    least, lowest = float(closes.min()) / first * 10_000, closes.idxmin()
    back = f"and the way back took until {story_chart._day(again)}." if again is not None else "and it hasn't recovered yet."
    below, top = last / float(near.max()) - 1, near.idxmax()  # where it stands now says more than the deepest fall, if it is still far down
    way = f" It is now {-below:.0%} below its {'record' if float(near.max()) >= float(bars["close"].max()) else 'five-year high'} of {top:%b %Y}." if below <= -.2 else f" On the way it fell {abs(deep):.0%}." if change > 0 else f" At its lowest it was {abs(deep):.0%} below its high."
    far = abs(deep) >= .1 and not (change < 0 and abs(deep) - abs(change) < .05)
    now, there = f"{money}{10_000 * (1 + change):,.0f}", f"{money}{10_000 * (1 + beside):,.0f}"
    low_point = f", and was {money}{least:,.0f} at its lowest in {lowest:%b %Y}" if least < 9_700 and lowest != closes.index[-1] else ""
    if not lowest_told:
        means = meaning or f"The deepest fall of {inside} in these years was {abs(deep):.0%}, from {story_chart._day(high)} to {story_chart._day(low)}, {back}".strip()
    elif alone:
        means = f"{meaning} {f'At its lowest, in {lowest:%b %Y}, it was worth {money}{least:,.0f}.' if low_point else ''}".strip()
    elif held:
        means = f"{money}10,000 put into {inside} five years ago is {now} now. In {others} it would be {there}, {counted}{'' if money else ' and each in its own currency'}."
    else:
        means = f"What cost {money}10,000 five years ago costs {now} now. {others[0].upper() + others[1:]} {story_chart._went(beside)}, {counted}."
    return {
        "name": name, "short": label, "inside": inside, "stood": stood, "sign": sign, "digits": digits, "after": after, "alone": alone, "unmarked": not marked, "tools": "All Chart Tools", "kind": "market",
        "head": f"{name} {story_chart._went(change)} in five years." + (way if far or below <= -.2 else ""), "way": way if far or below <= -.2 else "", "begin": story_chart._number(bars.index[0]),
        "means": means,
        **story_chart._lines(paid, index, first), **({"market": [], "marketDay": []} if alone else {}), "first": first, "last": last, "change": round(change, 4), "marketChange": round(beside, 4), "other": other, "others": others,
        "figure": f"Change in Each Calendar Year, {bars.index[-1].year} up to {bars.index[-1]:%b} {bars.index[-1].day}", "unit": "percent", "bars": [[story_chart._number(bars.index[bars.index.year == year][-1]), round(float(move), 4), bool(year == bars.index[-1].year)] for year, move in years.items()],
        "marks": known(moved), "sure": True, "days": moved,
    }


class Year(NamedTuple):
    year: int
    own: float
    market: float | None


def years(closes, market=None):
    """The change in every full year and in this one so far, the newest first, with that of the S&P 500."""
    def moves(line):
        ends = line.groupby(line.index.year).last()
        return (ends / ends.shift(1) - 1).dropna()

    own, other = moves(closes), moves(market) if market is not None else {}
    return [Year(int(year), float(move), float(other[year]) if year in other else None) for year, move in own.items()][::-1]
