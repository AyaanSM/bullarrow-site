"""What one investor did with one stock, for the charts on Top Investors: the price, the shares in every report and the company's profit in one
picture, with a sentence on what came of it. And how the stocks did that the investors here bought and sold the most, after everybody could know.

Pure logic: no Streamlit, no files. of() and crowd() give everything that visitor_tools/held.js draws.

- The reports name the quarter and not the day. So what shares were worth when they came or went is counted at the average price of that quarter,
  and the text says "about". Prices are those that were paid at the time, corrected for splits. Dividends aren't in them.
- A sentence says what happened, and never why. What an investor paid, bets against a stock and other holdings aren't in the reports.
"""

import pandas as pd

import smart_money as smart
import story_chart

SAME = .03  # shares that stay within this are called unchanged
MOST = .9  # the selling began after the last quarter with this part of the most shares
SOLD = .8  # with fewer than this part of the most shares left, the story is the selling
BACK = 1.1  # times as many shares as at the lowest: some were bought back
BUILT = 1.25  # times as many shares as at first
BEFORE = 1  # years of prices before the first report with the stock
WEEKLY = 3.2  # years up to which a candle is a week and not a month
PUBLIC = 45  # days after a quarter's end the reports on it are due, or on the next day that isn't a weekend or holiday
COPIED = 10  # stocks on each side of the comparison
DAY = pd.Timedelta(days=1)


def months(quarter):
    """July to September 2026."""
    end = pd.Timestamp(quarter)
    return f"{end - pd.offsets.MonthBegin(3):%B} to {end:%B %Y}"


def _at(quarter):
    return f"{pd.Timestamp(quarter):%B %Y}"


def _money(dollars):
    return story_chart.money(dollars / 1e6, 0 if dollars >= 9.95e9 else 1)


def _part(part):
    """A part of the shares in words where a plain fraction fits, and in percent elsewhere."""
    for words, size in (("about a quarter", 1 / 4), ("about a third", 1 / 3), ("about half", 1 / 2), ("about two thirds", 2 / 3), ("about three quarters", 3 / 4)):
        if abs(part - size) < .015:
            return words
    return f"{part:.0%}"


def _price(change):
    """What the price did since, as a sentence."""
    if abs(change) < .02:
        return "The price is about the same since."
    if change >= .95:
        return f"The price is now {story_chart._times(1 + change)} as high."
    return f"The price has {'risen' if change > 0 else 'fallen'} {abs(change):.0%} since."


def _sold_now(change):
    """What the shares that went would be worth, as a sentence."""
    if abs(change) < .02:
        return "They would be worth about the same today."
    if change >= .95:
        return f"They would be worth {story_chart._times(1 + change)} as much today."
    return f"They would be worth {abs(change):.0%} {'more' if change > 0 else 'less'} today."


def candles(bars, start):
    """[[day, open, high, low, close]] from a day on, one for each week or month."""
    part = bars[bars.index >= start]
    if part.empty:
        return []
    return story_chart._weeks(part, "W" if (part.index[-1] - part.index[0]).days <= WEEKLY * 365.25 else "M")


def business(periods, start, today):
    """(name of the figure, [[day, value in millions]]) from about a day on: quarters for a short chart and years for a long one, or None."""
    if periods is None or not len(periods):
        return None
    if (today - start).days <= WEEKLY * 365.25:
        rows = periods[periods["kind"].eq("quarter")].assign(end=lambda table: pd.to_datetime(table["periodEnd"])).sort_values("end")
        rows = rows[rows["end"] >= start]
        if len(rows) < 3 or (today - rows["end"].iloc[-1]).days > 200:
            return None
        bank = bool(rows["isBank"].iloc[-1])
        for key, name in (("operatingIncome", "Operating Profit"), ("netIncome", "Net Profit")):
            if not (key == "operatingIncome" and bank) and rows[key].notna().all():
                return f"{name} per Quarter", [[story_chart._number(end), round(float(value), 1)] for end, value in zip(rows["end"], rows[key])]
        return None
    found = story_chart._reports(periods, start, today)
    if not found or len(found[2]) < 3:
        return None
    name, key, rows = found
    return f"{name} per Year", [[story_chart._number(end), round(float(value), 1)] for end, value in zip(rows["end"], rows[key])]


def _grew(name, periods, since, today):
    """What the company earns compared with then, as a sentence, or nothing."""
    found = story_chart._reports(periods, since, today) if (today - since).days > 400 else None
    if not found:
        return ""
    figure, key, rows = found
    then = rows["end"].iloc[0]  # many companies' years don't end in December
    return " " + story_chart._business(name, key, float(rows[key].iloc[0]), float(rows[key].iloc[-1]), f"in {then:%Y}" if then.month == 12 else f"in the year to {then:%B %Y}", False)


def of(firm, name, shares, first, whole, bars, periods):
    """The story of one holding, or None without enough prices.

    shares: how many were in each report, by the quarter's last day, with every quarter in which the investor reported (0 without the stock).
    first is the quarter since which it has been in every report, and whole says that this is as far back as our records go. bars are daily prices."""
    shares = shares.astype(float).sort_index()
    quarters, first = shares.index, pd.Timestamp(first)
    if bars is None or not len(bars) or not shares.iloc[-1] > 0:
        return None
    today, closes = bars.index[-1], bars["close"]
    if (today - quarters[-1]).days > 200 or closes.index[0] > quarters[-1]:
        return None
    owned = shares[shares > 0].index[0]
    start = max(quarters[0], first - pd.DateOffset(years=BEFORE), closes.index[0])  # an earlier time with the stock would make the present one too small to see

    def price(day):
        return float(closes[:day].iloc[-1]) if closes.index[0] <= day else float(closes.iloc[0])

    def average(day):
        found = closes[(closes.index > day - pd.offsets.QuarterEnd(1)) & (closes.index <= day)]
        return float(found.mean()) if len(found) else price(day)

    last, changes = float(closes.iloc[-1]), shares.diff()
    run = shares[first:]
    now, most = run.iloc[-1], run.max()
    share_of = now / most

    def traded(since, way):
        """(worth then, worth now) of the shares that came (1) or went (-1) after a day."""
        rows = changes[changes.index > since]
        rows = (rows * way)[lambda part: part > 0]
        return sum(count * average(day) for day, count in rows.items()), float(rows.sum()) * last

    def kept(since):
        """How much more the shares that are gone since a day would be worth now than what came in for them, less what was paid for others."""
        went, came = traded(since, -1), traded(since, 1)
        return (run[since] - now) * last - (went[0] - came[0])

    if len(run) > 1 and share_of < SOLD:
        kind, since = "sold", run[run >= MOST * most].index[-1]
        low = run[since:].min()
        returned = now >= BACK * low
        gone = 1 - (low if returned else now) / run[since]
        then, worth = traded(since, -1)
        # From the price at which they went, not from the one before the selling began: a stock can double within the quarter
        more = kept(since)
        told = returned and abs(more) >= .05 * then  # then the sentence is what all of it came to, and not the price since the sale
        head = f"{firm} sold {_part(gone)} of its {name} shares{', then bought some back' if returned else ''}. "
        head += f"It is about {_money(abs(more))} {'worse' if more > 0 else 'better'} off than without these trades." if told else _sold_now(worth / then - 1)
        means = f"What it sold after {_at(since)} was worth about {_money(then)} at the time and would be worth {_money(worth)} today. The largest sale was from {months(changes[changes.index > since].idxmin())}."
        if told:
            paid, got = traded(since, 1)
            means += f" What it bought since then cost about {_money(paid)} and is worth {_money(got)} today."
        elif abs(more) >= .05 * then:
            means += f" With no trades since, it would have about {_money(abs(more))} {'more' if more > 0 else 'less'} today."
    elif len(run) == 1:
        kind, since = "new", run.index[0]
        head = f"{firm} bought {name} from {months(since)}. {_price(last / price(since) - 1)}"
        means = f"It wasn't in the report before. The shares were worth {_money(now * price(since))} at the end of the quarter."
    elif run.max() / run.min() - 1 <= SAME:
        kind, since = "kept", first
        head = f"{firm} has hardly touched its {name} shares since {f'before {first.year + 1}' if whole else _at(first)}. {_price(last / price(since) - 1)}"
        means = f"They were worth {_money(run.iloc[0] * price(since))} {'at the end of ' + str(first.year) if whole else 'then'} and are worth {_money(now * last)} now."
    elif now >= BUILT * run.iloc[0]:
        kind, since = "bought", first
        times = story_chart._times(now / run.iloc[0]) if now / run.iloc[0] >= 1.95 else ""
        head = f"{firm} has {f'{times} as many' if times else f'{now / run.iloc[0] - 1:.0%} more'} {name} shares {'as' if times else 'than'} in {_at(since)}. {_price(last / price(since) - 1)}"
        then, worth = traded(first, 1)
        went = traded(first, -1)[0]
        means = f"What it added since then was worth about {_money(then)} at the time and is worth {_money(worth)} today."
        if went > SAME * then:  # what it added isn't all there any more
            means = f"It has bought more for about {_money(then)} since then and sold some for about {_money(went)}. What it owns now is worth {_money(now * last)}."
    else:
        kind, since = "held", first
        head = f"{firm} has owned {name} since {f'before {first.year + 1}' if whole else _at(first)}. {_price(last / price(since) - 1)}"
        peak = run.idxmax()
        means = (f"It has {1 - share_of:.0%} fewer shares than in {_at(peak)}, when it had the most." if share_of < 1 - SAME else "It never had more shares than now.")
    means += _grew(name, periods, since, today)
    drawn = shares[shares.index >= start]
    moved = [0 if pd.isna(change) or not before else change / before for change, before in zip(changes[drawn.index], shares.shift()[drawn.index])]
    rows = [[story_chart._number(day), int(count), 1 if (change > smart.SAME or (count > 0 and day == owned and day != quarters[0])) else -1 if change < -smart.SAME else 0] for day, count, change in zip(drawn.index, drawn, moved)]
    # The largest step of what the sentence is about gets a mark
    steps = changes[(changes.index > since) if kind in ("sold", "bought") else (changes.index >= since)] * (-1 if kind == "sold" else 1)
    steps = steps[steps.index.isin(drawn.index)].dropna()
    mark = steps.idxmax() if len(steps) and kind in ("sold", "bought", "new") and steps.max() > smart.SAME * most else None
    figures = business(periods, start, today)
    return {
        "kind": kind, "turns": kind == "sold" and returned,  # sold and bought back: true, but not the plainest story to begin with
        "name": name, "firm": firm, "head": head, "means": means, "from": story_chart._number(start), "to": story_chart._number(today), "last": round(last, 2),
        "candles": candles(bars, start), "held": rows, "mark": [story_chart._number(mark), int(changes[mark])] if mark is not None else None,
        "peak": [story_chart._number(run.idxmax()), int(most)], "figure": figures[0] if figures else "", "bars": figures[1] if figures else [],
        "changed": float(changes.iloc[-1] / shares.iloc[-2]) if len(shares) > 1 and shares.iloc[-2] else None,  # in the last quarter. None for a new stock
        "now": int(now),
    }


def crowd(name, counts, of_all, bars, periods):
    """The same picture for one stock and all of the investors: how many bought and how many sold in each quarter. counts has a row per quarter,
    by its last day, with bought and sold. of_all is how many own it now, and how many were counted."""
    if bars is None or not len(bars) or counts.empty:
        return None
    today, closes = bars.index[-1], bars["close"]
    start = max(counts.index[0] - pd.offsets.QuarterEnd(1), closes.index[0])
    buying = int((counts["bought"] > counts["sold"]).sum())
    selling, many = int((counts["bought"] < counts["sold"]).sum()), len(counts)
    since = closes[closes.index <= start]
    change = float(closes.iloc[-1] / (since.iloc[-1] if len(since) else closes.iloc[0]) - 1)
    last = counts.iloc[-1]
    if buying == many or selling == many:
        head = f"More top investors {'bought' if buying else 'sold'} {name} than {'sold' if buying else 'bought'} it in each of the last {many} quarters."
    else:
        then = closes[:counts.index[-1]]
        head = f"{int(last['bought'])} top investors bought {name} from {pd.Timestamp(counts.index[-1]) - pd.offsets.MonthBegin(3):%B} to {counts.index[-1]:%B}, and {int(last['sold'])} sold it. {_price(float(closes.iloc[-1] / then.iloc[-1]) - 1) if len(then) else ''}".strip()
    figures = business(periods, start, today)
    went = "is about the same" if abs(change) < .02 else f"{'rose' if change > 0 else 'fell'} {abs(change):.0%}"
    return {
        "kind": "crowd", "name": name, "head": head, "means": f"{of_all[0]} of {of_all[1]} own it. The price {went} since the end of {_at(start)}.", "from": story_chart._number(start), "to": story_chart._number(today),
        "last": round(float(closes.iloc[-1]), 2), "candles": candles(bars, start), "crowd": [[story_chart._number(day), int(row["bought"]), int(row["sold"])] for day, row in counts.iterrows()],
        "figure": figures[0] if figures else "", "bars": figures[1] if figures else [],
    }


def copied(moves, quarters, known, closes, market, most=COPIED):
    """What came of the stocks that the investors with up to smart.PICKY stocks bought and sold the most, from the day on which the reports were public
    until the next ones were. So no day counts twice, and the newest quarter runs until now.

    One row per quarter: the average change of the most bought and of the most sold stocks, each with the same money, and that of the market. The order is
    buyers minus sellers, and with the same number the larger amount of money. closes has a column per stock, with dividends, and market is a fund."""
    out = []
    quarters = quarters[quarters["positions"].le(smart.PICKY) & quarters["new"].notna()]
    for quarter in sorted(moves["quarter"].unique()):
        day = pd.Timestamp(quarter) + PUBLIC * DAY
        who = quarters.loc[quarters["quarter"].eq(quarter), "investor"]
        begins = closes.index[closes.index >= day]
        if day < closes.index[0] or not len(begins) or day >= closes.index[-1] or len(who) < 50:  # the first weeks, before most of them have reported, would say something about a few
            continue
        day, ends = begins[0], closes.index[closes.index >= pd.Timestamp(quarter) + pd.offsets.QuarterEnd(1) + PUBLIC * DAY]
        until = ends[0] if len(ends) else closes.index[-1]
        change = (closes.ffill(limit=5)[:until].iloc[-1] / closes[:day].iloc[-1] - 1).dropna()
        table = moves[moves["quarter"].eq(quarter) & moves["investor"].isin(who) & moves["ticker"].isin(known) & moves["ticker"].isin(change.index)]
        did = smart.action(table)
        each = pd.DataFrame({"ticker": table["ticker"], "bought": did.isin([smart.NEW, smart.ADDED]), "sold": did.isin([smart.TRIMMED, smart.SOLD]), "amount": table["amount"]}).groupby("ticker").sum()
        each["net"] = each["bought"].astype(int) - each["sold"].astype(int)
        top = each[each["net"] > 0].sort_values(["net", "amount"], ascending=False).head(most).index
        low = each[each["net"] < 0].assign(net=lambda part: -part["net"]).sort_values(["net", "amount"], ascending=False).head(most).index
        if len(top) == len(low) == most:
            out.append({"quarter": quarter, "day": closes[:day].index[-1], "until": closes[:until].index[-1], "bought": float(change[top].mean()), "sold": float(change[low].mean()), "market": float(market[:until].iloc[-1] / market[:day].iloc[-1] - 1),
                        "top": [(ticker, float(change[ticker])) for ticker in top], "low": [(ticker, float(change[ticker])) for ticker in low]})
    return out
