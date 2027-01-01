"""The story of a US company's share over five years, for the chart on its page: did the business change, or only what people pay for it?

Pure logic: no Streamlit, no files. of() gives everything that visitor_tools/story.js draws, or None where the story can't be told.

- Prices are those that were paid at the time, without dividends, as the S&P 500 beside them has none either. The price files have dividends
  taken off, and paid_prices() puts them back.
- Profit is operating profit, as net profit can hold a one-time fee or gain. Banks, and companies without that line, have net profit. A company that
  lost money at both ends is told by its sales.
- One day of each year gets a mark: the one with the largest move among big_moves.cards(). Nobody picks, so the marks can't be chosen to fit a story.
- Nothing here names a cause. A mark says what was published around that day, or that no reason is known.
"""

import pandas as pd

YEARS = 5
DAILY = 256  # days with a candle each, for the last year and the last six months
FEWEST = 2 * 365  # days of prices, for a company that came to the market later
SAME = .05  # a smaller change is "almost the same"
SHIFT = .10  # what investors pay for a dollar of profit moved by more than this
OLD = 400  # days since the last report
NEAR = 200  # days between the start of the chart and the year that it is compared with
NEWER = 45  # days after the last year, from which the newest twelve months get a bar
CROWDED = 170  # with fewer days between them, the bar of the last year makes room for that of the newest twelve months
TINY = 20  # times as much says more about the start than about the end
MOST_PAID = 1000  # dollars for one of profit or sales. From there on there is hardly any to speak of
WORTH = .25  # how far shares times price may be from the company's value
NOTE = "Numbers mark the largest big day of each year, and the five largest in a shorter time. News on the same day doesn't prove that it was the cause. Dividends aren't in these prices."


def paid_prices(bars, payouts):
    """Daily bars as they were paid, in today's shares. Of a day before a dividend, the file has the price less that dividend."""
    share = pd.Series(1.0, index=bars.index)
    if payouts is not None and len(payouts):
        kept = 1.0
        for day, amount in payouts.sort_index(ascending=False).items():
            at = bars.index.searchsorted(day)
            if at == 0:
                break
            if at < len(bars):
                lower = float(bars["close"].iloc[at - 1]) / kept
                kept *= lower / (lower + float(amount))
                share.iloc[:at] = kept
    return bars[["open", "high", "low", "close"]].div(share, axis=0)


def _reports(periods, start, today):
    """(name of the figure, its key, rows of end and value) with the year nearest to the start first and the newest twelve months last, or None."""
    if periods is None or not len(periods):
        return None
    rows = periods[periods["kind"].isin(["year", "ttm"])].assign(end=lambda table: pd.to_datetime(table["periodEnd"])).sort_values("end")
    years, newest = rows[rows["kind"].eq("year")], rows[rows["kind"].eq("ttm")]
    if len(newest) and len(years) and (newest["end"].iloc[-1] - years["end"].iloc[-1]).days >= NEWER:
        crowded = len(years) > 2 and (newest["end"].iloc[-1] - years["end"].iloc[-1]).days < CROWDED
        years = pd.concat([years.iloc[:-1] if crowded else years, newest.iloc[-1:]])
    if len(years) < 2 or (today - years["end"].iloc[-1]).days > OLD:
        return None
    first = (years["end"] - start).abs().dt.days
    if first.min() > NEAR:
        return None
    years = years[years["end"] >= years.loc[first.idxmin(), "end"]]
    if len(years) < 2:
        return None
    bank = bool(years["isBank"].iloc[-1])
    for key, name in (("operatingIncome", "Operating Profit"), ("netIncome", "Net Profit")):
        if key == "operatingIncome" and bank or years[key].isna().any():
            continue
        if years[key].iloc[0] <= 0 and years[key].iloc[-1] <= 0:
            break
        return name, key, years
    if years["revenue"].isna().any() or years["revenue"].iloc[0] <= 0 or years["revenue"].iloc[-1] <= 0:
        return None
    return "Sales", "revenue", years


def _times(ratio):
    """2.5 times, or twice."""
    if abs(ratio - 2) < .05:
        return "twice"
    return f"{ratio:.0f} times" if ratio >= 9.95 or abs(ratio - round(ratio)) < .05 else f"{ratio:.1f} times"


def money(millions, digits=1):
    """$15.6 billion."""
    size = abs(millions)
    if size >= 999.5e3:
        return f"${size / 1e6:.{digits}f} trillion"
    return f"${size / 1000:.{digits}f} billion" if size >= 999.5 else f"${size:.0f} million" if size >= 9.5 else f"${size:.1f} million"


def _business(name, key, start, end, ago, loses):
    """What became of the business, as one sentence."""
    if key != "revenue" and start <= 0:
        return f"{name} lost money {ago} and makes a profit now."
    if key != "revenue" and end <= 0:
        return f"{name} made a profit {ago} and loses money now."
    ratio = end / start
    if key == "revenue":
        went = "are almost the same" if abs(ratio - 1) < SAME else f"are {_times(ratio)} as high" if ratio >= 1.95 else f"{'rose' if ratio > 1 else 'fell'} {abs(ratio - 1):.0%}"
        return f"{f'{name} still loses money. Its' if loses else f'{name} hardly earns anything yet. Its'} sales {went}{f' as {ago}' if ratio >= 1.95 or abs(ratio - 1) < SAME else ''}."
    if ratio > TINY:
        return f"{name} earns {money(end)} a year, after {money(start)} {ago}."
    if abs(ratio - 1) < SAME:
        return f"{name} earns about as much as {ago}."
    return f"{name} earns {_times(ratio)} as much as {ago}." if ratio >= 1.95 else f"{name} earns {abs(ratio - 1):.0%} {'more' if ratio > 1 else 'less'} than {ago}."


def _price(change, since):
    if abs(change) < SAME:
        return f"Its share price is almost the same{since}."
    if change >= .95:
        return f"Its share price is {_times(1 + change)} as high{since}."
    if change < -.99:
        return f"Its share price fell more than 99%{since}."
    return f"Its share price {'rose' if change > 0 else 'fell'} {abs(change):.0%}{since}."


def _paid(value, amount):
    rate = value / amount
    return f"${rate:,.0f}" if rate >= 9.95 else f"${rate:.1f}0" if rate >= .95 else f"{rate * 100:.0f} cents"


def _meaning(key, name, years, first, last, value, whole):
    """(title, text) below the chart: whether the price followed the business. value is what all shares cost today, in millions, or None."""
    start, end = float(years[key].iloc[0]), float(years[key].iloc[-1])
    figure = {"operatingIncome": "operating profit", "netIncome": "profit", "revenue": "sales"}[key]
    if start <= 0 or end <= 0:
        went = "earned" if end > 0 else "lost"
        return f"In its newest 12 months the company {went} {money(end)}." if years["kind"].iloc[-1] == "ttm" else f"In its newest year the company {went} {money(end)}."
    shares = years["shares"].astype(float)
    if value is None or not shares.iloc[0] > 0 or not shares.iloc[-1] > 0 or abs(shares.iloc[-1] * last / value - 1) > WORTH:
        return ""
    before, now = shares.iloc[0] * first, value  # as the key numbers count it. A report's shares are the average of its year
    grew, rate = end / start - 1, (now / end) / (before / start) - 1
    loses = key == "revenue"
    business = ("Its sales grew" if loses else "The business earns more") if grew >= SAME else ("Its sales fell" if loses else "The business earns less") if grew <= -SAME else ("Its sales hardly changed" if loses else "The business earns about the same")
    dollar = f"each dollar of {'sales' if loses else 'profit'}"
    if max(before / start, now / end) > MOST_PAID:
        return ""
    if abs(rate) <= SHIFT:
        said = f"{business}, and investors pay about as much for {dollar} as before."
    else:
        joined = "and" if (rate > 0) == (grew > 0) and abs(grew) >= SAME else "but"
        said = f"{business}, {joined} investors pay {'more' if rate > 0 else 'less'} for {dollar} than before."
    then, today = _paid(before, start), _paid(now, end)
    return f"{said} {whole} they paid about {then} for each $1 of yearly {figure}. Now they pay about {today}. This doesn't say whether that is too little or too much.{' Net profit can hold gains and costs that come only once.' if key == 'netIncome' else ''}"


def _number(day):
    """Days since 1970, which is short to send."""
    return (pd.Timestamp(day).normalize() - pd.Timestamp("1970-01-01")).days


def _weeks(bars, rule):
    """Candles of whole weeks or months: [day, open, high, low, close]."""
    parts = bars.groupby(bars.index.to_period(rule))
    table = pd.DataFrame({"day": parts["close"].apply(lambda part: part.index[-1]), "open": parts["open"].first(), "high": parts["high"].max(), "low": parts["low"].min(), "close": parts["close"].last()})
    return [[_number(one.day), *(float(f"{value:.5g}") for value in (one.open, one.high, one.low, one.close))] for one in table.itertuples()]


def _shown(card):
    """What the page needs of a big day. The title of a day that was read by hand says the same as its few words."""
    text = card["text"] if card.get("read") else " ".join(part for part in (card["title"], card["text"]) if part)
    return {"day": card["day"], "move": card["move"], "known": card["found"], "short": card["short"], "text": text, "url": card["url"], "link": card.get("link", "Read the Filing")}


def marks(cards):
    """The day with the largest move of each calendar year."""
    best = {}
    for card in cards:
        year = card["day"][:4]
        if abs(card["move"]) > abs(best.get(year, {"move": 0})["move"]):
            best[year] = card
    return list(best.values())


def _lines(paid, index, first):
    """Both lines of the chart: candles of weeks and months, and the other line with a point a week, from the same start."""
    weeks = index.index.to_period("W")
    weekly, ends = index.groupby(weeks).last(), index.groupby(weeks).apply(lambda part: part.index[-1])
    return {"from": _number(paid.index[0]), "to": _number(paid.index[-1]), "day": _weeks(paid.iloc[-DAILY:], "D"), "week": _weeks(paid, "W"), "month": _weeks(paid, "M"),
            "marketDay": [[_number(day), float(f"{close / float(index.iloc[0]) * first:.5g}")] for day, close in index.iloc[-DAILY:].items()],
            "market": [[_number(day), float(f"{close / float(index.iloc[0]) * first:.5g}")] for day, close in zip(ends, weekly)]}


def _went(change):
    return f"{'rose' if change > 0 else 'fell'} {abs(change):.0%}" if abs(change) >= .005 else "hardly moved"


def _day(day):
    return f"{day:%B} {day.day}, {day.year}"


def _deepest(closes, since):
    """(change, day of the high, day of the low, day on which the old high was reached again or None) of the deepest fall since a day. The high can be from before."""
    below = (closes / closes.cummax() - 1)[since:]
    low = below.idxmin()
    high = closes[:low].idxmax()
    again = closes[low:][lambda later: later >= closes[high]]
    return float(below.min()), high, low, again.index[0] if len(again) else None


def of_index(name, bars, other, others, cards, whole=False):
    """The story of a stock index, or None. others are the daily bars of the gray line, which other names: the S&P 500, or with whole its companies counted the same."""
    if len(bars) < 2 or not len(others):
        return None
    begin = bars.index[-1] - pd.DateOffset(years=YEARS)
    if bars.index[0] > begin:
        return None
    paid = bars.loc[bars.index >= begin, ["open", "high", "low", "close"]]
    closes, index = paid["close"], others["close"][lambda line: (line.index >= paid.index[0]) & (line.index <= paid.index[-1])]
    if len(index) < 2:
        return None
    first, last = float(closes.iloc[0]), float(closes.iloc[-1])
    change, beside = last / first - 1, float(index.iloc[-1] / index.iloc[0]) - 1
    deep, high, low, again = _deepest(bars["close"].dropna(), paid.index[0])
    if whole:
        said = f"With every company counted the same, it {_went(beside)}."
        if abs(change - beside) >= .05:
            said += f" So the largest companies did {'better' if change > beside else 'worse'} than the rest."
    else:
        said = f"The S&P 500 {_went(beside)} in the same time."
    back = f"It was back at its old high on {_day(again)}." if again is not None else "It hasn't been back at its old high since."
    ends = bars["close"].groupby(bars.index.year).last()
    years = (ends / ends.shift(1) - 1)[lambda moves: moves.index > begin.year]
    moved = [_shown(card) for card in cards if pd.Timestamp(card["day"]) > begin]
    return {
        "name": f"The {name}", "short": name, "head": f"The {name} {_went(change)} in five years. On the way it fell {abs(deep):.0%}.", "means": f"{said} The deepest fall went from {_day(high)} to {_day(low)}. {back}",
        **_lines(paid, index, first), "first": round(first, 2), "last": round(last, 2), "change": round(change, 4), "marketChange": round(beside, 4), "other": other, "points": True,
        "figure": "Change in Each Year", "unit": "percent", "bars": [[_number(bars.index[bars.index.year == year][-1]), round(float(move), 4), bool(year == bars.index[-1].year)] for year, move in years.items()],
        "marks": marks(moved), "days": moved,
    }


def of(name, bars, payouts, market, periods, cards, value):
    """The story, or None. bars and market are daily, market without dividends. value is what all shares cost today, in millions of dollars."""
    if payouts is None or not len(bars) or not len(market):
        return None
    today, begin = bars.index[-1], bars.index[-1] - pd.DateOffset(years=YEARS)
    begin = begin if bars.index[0] <= begin + pd.Timedelta(days=10) else bars.index[0]
    if (today - begin).days < FEWEST:
        return None
    paid = paid_prices(bars, payouts)
    paid = paid[paid.index >= begin]
    first, last = float(paid["close"].iloc[0]), float(paid["close"].iloc[-1])
    index = market["close"][lambda closes: (closes.index >= paid.index[0]) & (closes.index <= today)]
    found = _reports(periods, begin, today)
    if found is None or not first > 0 or len(index) < 2:
        return None
    figure, key, years = found
    full = (today - begin).days > YEARS * 365 - 20
    ago = "five years ago" if full else f"in {years['end'].iloc[0].year}"
    change = last / first - 1
    start, end = float(years[key].iloc[0]), float(years[key].iloc[-1])
    whole = f"At the end of {begin.year}" if begin.month == 12 else f"In {begin:%B %Y}"
    moved = [_shown(card) for card in cards if pd.Timestamp(card["day"]) > begin]
    return {
        "name": name, "head": f"{_business(name, key, start, end, ago, bool(years['netIncome'].iloc[-1] <= 0))} {_price(change, '' if full else f' since {begin:%B %Y}')}",
        "means": _meaning(key, name, years, first, last, value, whole),
        **_lines(paid, index, first), "first": round(first, 4), "last": round(last, 4),
        "change": round(change, 4), "marketChange": round(float(index.iloc[-1] / index.iloc[0]) - 1, 4),
        "figure": figure, "bars": [[_number(one.end), round(float(getattr(one, key)), 3), one.kind == "ttm"] for one in years.itertuples()],
        "marks": marks(moved), "days": moved,
    }
