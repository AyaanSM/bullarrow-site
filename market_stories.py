"""Stories about how strong or weak the whole market is behind its index, from the closing prices of a year.

Pure logic: no Streamlit, no network and no file access. Each compares two amounts that surprise when they stand side by side, such as
an index near its high and a usual company far below its own. A comparison that shows no contrast isn't told, and those that do take
turns, one each trading day. landing_view.py draws them with the other stories.
"""

import pandas as pd

import research_engine as engine
from home_stories import Story, day_name, short_name, turn

COMPANIES = 500  # the largest ones, so that the thousands of tiny ones don't decide
MONTH = 21  # trading days
FEWEST = 12  # companies in a sector, for its share to mean something
FAR = .30  # below the high of a year
LINK = ("markets?view=Big+Movers", "See What Is Moving")


def largest(stocks, prices):
    """The closes of the largest companies that have traded all year."""
    known = stocks[stocks.index.isin(prices.columns)].sort_values("marketCap", ascending=False).head(COMPANIES).index
    return prices[known].dropna(axis="columns", thresh=int(len(prices) * .95)).ffill()


def _pair(names, sizes, texts=None):
    return {"type": "pair", "names": names, "texts": texts or tuple(f"{size:.0%}" for size in sizes), "sizes": tuple(round(float(size), 4) for size in sizes)}


def below_high(closes, index, name):
    """How far the index and the usual company are below their highs."""
    own, usual = 1 - index.iloc[-1] / index.max(), float((1 - closes.iloc[-1] / closes.max()).median())
    if usual < own + .05:
        return None
    where = f"The {name} is at its highest close in a year" if own < .0005 else f"The {name} is {own:.1%} below its high" if own < .1 else f"The {name} is {own:.0%} below its high"
    return Story(
        "market", "Behind the Index", f"{where}. The typical large company is {usual:.0%} below its own.",
        f"The index counts the largest companies most. Half of the {len(closes.columns)} largest are even further from their high of the past year.",
        "", _pair((f"The {name}", "Typical Company"), (own, usual), (f"−{own:.1%}", f"−{usual:.0%}")), *LINK)


def month_split(closes, index, name):
    """An index that rose in a month while most companies fell, or the other way round."""
    moves, own = closes.iloc[-1] / closes.iloc[-1 - MONTH] - 1, index.iloc[-1] / index.iloc[-1 - MONTH] - 1
    up, down = int((moves > 0).sum()), int((moves < 0).sum())
    if abs(own) < .002 or (own > 0) == (up > down) or min(up, down) * 1.1 > max(up, down):
        return None
    return Story(
        "market", "Behind the Index", f"The {name} {'rose' if own > 0 else 'fell'} {abs(own):.1%} in a month, but most companies {'fell' if own > 0 else 'rose'}.",
        f"Of the {len(moves)} largest, {up} rose and {down} fell since {day_name(closes.index[-1 - MONTH])}. The index counts the largest companies most.", "", _pair(("Rose", "Fell"), (up, down), (f"{up}", f"{down}")), *LINK)


def sectors_apart(closes, sectors):
    """The sector where most companies rose in a month, and the one where fewest did."""
    rose = (closes.iloc[-1] > closes.iloc[-1 - MONTH]).groupby(sectors.reindex(closes.columns)).agg(["mean", "size"])
    rose = rose[rose["size"].ge(FEWEST) & rose.index.isin(PLAIN)].sort_values("mean")
    if len(rose) < 2 or rose["mean"].iloc[-1] - rose["mean"].iloc[0] < .3:
        return None
    weak, strong = rose.index[0], rose.index[-1]
    share = lambda one: f"{int(round(rose.at[one, 'mean'] * rose.at[one, 'size']))} of {rose.at[one, 'size']}"
    return Story(
        "market", "Strong and Weak", f"Over the past month, {share(strong)} {PLAIN[strong]} rose. Only {share(weak)} {PLAIN[weak]} did.",
        f"No sector was stronger or weaker since {day_name(closes.index[-1 - MONTH])}, counted among the {len(closes.columns)} largest companies.",
        "", _pair((SHORT[strong], SHORT[weak]), (rose.at[strong, "mean"], rose.at[weak, "mean"])), "markets", "See All Markets")


def far_below(closes):
    """How many large companies lost a large part of their price, beside those near their high."""
    below = 1 - closes.iloc[-1] / closes.max()
    near, far = int((below <= .05).sum()), int((below >= FAR).sum())
    if far < .15 * len(below):
        return None
    return Story(
        "market", "Far from the Top", f"{far} of the {len(below)} largest companies cost at least {FAR:.0%} less than at their high.",
        f"Only {near} are within 5% of theirs. Highs are the highest closing prices of the past year." if near < far else f"Another {near} are within 5% of theirs. Highs are the highest closing prices of the past year.",
        "", _pair(("Near the High", f"Down {FAR:.0%} or More"), (near, far), (f"{near}", f"{far}")), *LINK)


UP_AND_DOWN = ("#08804f", "#cf2b2b")  # of a drawing that shows what rose and what fell. visitor_tools/tools.js reads them too
STILL = .0005  # an index that moved less than this barely moved


def _by_sector(table, sectors):
    """How a typical company of each sector moved, the weakest sector first."""
    by_sector = table["change"].groupby(sectors.reindex(table.index)).agg(["median", "size"])
    return by_sector[by_sector["size"].ge(FEWEST) & by_sector.index.isin(PLAIN)].sort_values("median")


def _named(sector):
    return " and ".join(SHORT[sector].rsplit(", ", 1))


def in_short(table, sectors, day):
    """The same day in one sentence, below the indexes on Home, where a bar already shows how many rose and fell."""
    if len(table) < 50:
        return ""
    by_sector, up, down = _by_sector(table, sectors), int((table["change"] > 0).sum()), int((table["change"] < 0).sum())
    if len(by_sector) > 1:
        return f"On {day:%A}, {_named(by_sector.index[-1])} did best and {_named(by_sector.index[0])} did worst."
    return f"On {day:%A}, {max(up, down)} of the {len(table)} largest companies {'rose' if up >= down else 'fell'}."


def _signed(change):
    return f"{'up' if change > 0 else 'down'} {abs(change):.1%}"


PULLERS = 3  # companies that the story of the day names


def pullers(everyone, index_move, at_home):
    """The tickers that moved an index most in the direction it went, or none where their moves don't add up to its own.
    everyone holds the change and marketCap of its companies, and only those in at_home are named."""
    if abs(index_move) < STILL:
        return []
    points = engine.contributions(everyone["change"], everyone["marketCap"], index_move)
    points = points[(points * index_move > 0) & points.index.isin(at_home)]
    return list(points.index[:PULLERS]) if len(points) >= PULLERS else []


def daily(index, table, sectors, day, is_open=False, told=(), led=()):
    """What the market did on a day that is over, or does right now. index is that of the snapshot, and table holds the large companies with their
    change. told are tickers and "sectors": what has a story of its own isn't said here once more. The line of the index stands above the stories already.
    led are the names of the companies that moved the index most, from pullers()."""
    if index.get("change") is None or len(table) < 50:
        return None
    move, count, up, down = index["change"], len(table), int((table["change"] > 0).sum()), int((table["change"] < 0).sum())
    index_up, most = move > 0, "rose" if up > down else "fell"
    if is_open:
        most, did = "are up" if up > down else "are down", f"The {index['name']} is {'little changed' if abs(move) < STILL else _signed(move)}"
    else:
        did = f"The {index['name']} barely moved" if abs(move) < STILL else f"The {index['name']} {'rose' if index_up else 'fell'} {abs(move):.1%}"
    clear = max(up, down) >= .55 * count
    turned = abs(move) < STILL or clear and (up > down) != index_up
    title = f"{did} {'today' if is_open else f'on {day:%A}'}{f', but most large companies {most}' if clear and turned else f', and most large companies {most} too' if clear else ''}."
    if led:
        way = ("lift" if index_up else "pull") + ("" if is_open else "ed")
        title = f"{', '.join(led[:-1])} and {led[-1]} {way} the {index['name']} {'up' if index_up else 'down'} most {'today' if is_open else f'on {day:%A}'}."
    by_sector = _by_sector(table, sectors)
    middle = float(table["change"].median())
    text = "" if not led else f"The index {'is' if is_open else 'ended the day'} {_signed(move)}. "
    text += f"{'We counted' if led else 'That counts'} the {count} largest companies. A typical one {'is' if is_open else 'was'} {'little changed' if abs(middle) < STILL else _signed(middle)}."
    if len(by_sector) > 1 and "sectors" not in told:
        weak, strong = by_sector.index[0], by_sector.index[-1]
        text += f" The best sector {'is' if is_open else 'was'} {_named(strong)}, with a typical company {_signed(by_sector['median'].iloc[-1])}, and the worst {'is' if is_open else 'was'} {_named(weak)}, {_signed(by_sector['median'].iloc[0])}."
    best, worst = table.loc[table["change"].idxmax()], table.loc[table["change"].idxmin()]
    if best["change"] > 0 > worst["change"] and not {best.name, worst.name} & set(told):
        rose, fell = ("is up", "is down") if is_open else ("rose", "fell")
        text += f" {short_name(best['company'])} {rose} most, {best['change']:.1%}, and {short_name(worst['company'])} {fell} most, {abs(worst['change']):.1%}."
    return Story("market", "The Market Today", title, text, "", _pair(("Up", "Down"), (up, down), (f"{up}", f"{down}")) | {"colors": UP_AND_DOWN}, "markets", "See All Markets")


APART = .004  # between the strongest and the weakest sector of a day, for them to be worth telling
GIANTS = 8


def sectors_of_the_day(table, sectors, day, is_open):
    """How a typical company of each sector does today, or did on a day that is over."""
    by_sector = _by_sector(table, sectors)["median"]
    if len(by_sector) < 4 or by_sector.iloc[-1] - by_sector.iloc[0] < APART:
        return None
    weak, strong = by_sector.index[0], by_sector.index[-1]
    up, count = int((by_sector > 0).sum()), len(by_sector)
    title = f"{_named(strong)} {'is' if is_open else 'was'} the strongest sector {'today' if is_open else f'on {day:%A}'}, and {_named(weak)} {'is' if is_open else 'was'} the weakest."
    text = (
        f"A typical company in {_named(strong)} {'is' if is_open else 'was'} {_signed(by_sector.iloc[-1])}, and one in {_named(weak)} {'is' if is_open else 'was'} {_signed(by_sector.iloc[0])}. "
        f"In {up} of the {count} sectors, most large companies {'are up' if is_open else 'rose'}."
    )
    rows = [[SHORT[name], round(float(change) * 100, 2)] for name, change in by_sector.iloc[::-1].items()]
    return Story("market", "Sectors", title, text, "", {"type": "points", "title": "Change of a typical large company, in percent", "rows": rows, "colors": UP_AND_DOWN}, *LINK)


def giants_of_the_day(table, day, is_open, whose, money):
    """What the very largest companies do today, or did on a day that is over. whose is US or Indian, and money writes an amount."""
    top = table.assign(name=table["company"].map(short_name)).sort_values("marketCap", ascending=False).drop_duplicates("name").head(GIANTS)
    if len(top) < GIANTS:
        return None
    up, down = int((top["change"] > 0).sum()), int((top["change"] < 0).sum())
    way = (("are up", "are down") if is_open else ("rose", "fell"))[down > up]
    title = f"{max(up, down)} of the {GIANTS} largest {whose} companies {way} {'today' if is_open else f'on {day:%A}'}."
    gained = top["marketCap"] - top["marketCap"] / (1 + top["change"])
    total, most = gained.sum(), gained.abs().idxmax()
    text = (
        f"Together they {'are' if is_open else 'ended the day'} worth about {money(abs(total))} {'more' if total > 0 else 'less'} than at the close before. "
        f"{top.at[most, 'name']} alone {'has ' if is_open else ''}{'gained' if gained[most] > 0 else 'lost'} about {money(abs(gained[most]))}."
    )
    rows = [[row.name, round(float(row.change) * 100, 2)] for row in top[["name", "change"]].itertuples(index=False)]
    return Story("market", "The Largest Companies", title, text, "", {"type": "points", "title": "Change in percent, the largest company first", "rows": rows, "colors": UP_AND_DOWN}, *LINK)


PLAIN = {
    "Information Technology": "technology companies", "Financials": "banks and other financial companies", "Health Care": "health care companies", "Energy": "energy companies",
    "Industrials": "industrial companies", "Consumer Discretionary": "stores, carmakers and travel companies", "Consumer Staples": "makers of food and daily goods", "Utilities": "power and water companies",
    "Communication Services": "media and phone companies", "Materials": "makers of metals and chemicals", "Real Estate": "property companies",
}
SHORT = {
    "Information Technology": "Technology", "Financials": "Financials", "Health Care": "Health Care", "Energy": "Energy", "Industrials": "Industrials", "Consumer Discretionary": "Stores, Cars, Travel",
    "Consumer Staples": "Food, Daily Goods", "Utilities": "Utilities", "Communication Services": "Media and Phones", "Materials": "Materials", "Real Estate": "Real Estate",
}


def strength(stocks, prices, index, name, day):
    """The day's story of this kind, or None. index holds the daily closes of the fund that follows the index."""
    closes, index = largest(stocks, prices), index[index.index <= pd.Timestamp(day)].dropna()
    if len(closes) <= MONTH or len(index) <= MONTH or closes.empty:
        return None
    tellers = [lambda: below_high(closes, index, name), lambda: sectors_apart(closes, stocks["sector"]), lambda: month_split(closes, index, name), lambda: far_below(closes)]
    for step in range(len(tellers)):
        if story := tellers[(turn(day) + step) % len(tellers)]():
            return story
    return None
