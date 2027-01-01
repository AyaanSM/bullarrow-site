"""What stood beside the days on which a fund, an index, gold, oil or a cryptocurrency moved a lot, for the numbers on its chart. No Streamlit, no network and
no file access. The counterpart of big_moves.py, for things that send no filings.

    companions(symbol, fund)      what to look at beside it: the whole market, the 11 sectors, the 10-year rate, the dollar, gold or bitcoin
    cards(symbol, closes, ...)    the words that the chart shows for its big days

A day is big if the price moved at least TIMES as far as on a usual day of the 60 before. Something else stands beside it if it moved TWICE as far as usual for
itself, or as far as FAR says, the way that fits: a bond fund falls when the interest rate rises. That doesn't prove that it was the reason, and no sentence says so.

Tested on the big days from 2005 to December 30, 2026, against all other days: the S&P 500 stood beside 89% of those of the technology fund (5% of other days), the
10-year rate beside 96% of those of long US bonds (5%), bitcoin beside 79% of those of ether (5%). For gold (41%), bitcoin (28%) and oil (24%) mostly nothing did,
and the card says so. The inflation report, the jobs report and the Fed's decisions fall on 12% of all days. They are named only where big days had clearly more of
them: bonds 17% to 27%, the whole market 21%, real estate 24%, gold 20%. Natural gas and crops get no numbers, as nothing stood beside five out of six, and
gasoline and heating oil none, as their price leaps when a summer month follows a winter month.
"""

from typing import NamedTuple

import pandas as pd

import big_moves
import chart_symbols
import market_groups

TIMES, TWICE = 3, 2
LEAST = .005  # a fund of three-month loans hardly moves at all
SINCE = pd.Timestamp("2005-01-01")
LATER = {"PL=F": pd.Timestamp("2009-01-01"), "PA=F": pd.Timestamp("2009-01-01")}  # some older prices stood still for weeks and then leapt
WHOLE, STOCKS, HOMES, LOANS, GOLD, METAL, OIL, COIN, OTHER_COIN = "whole", "stocks", "real estate", "loans", "gold", "metal", "oil", "coin", "other coin"

MARKET, RATE, DOLLAR, GOLD_PRICE, NASDAQ, BITCOIN = "^GSPC", "^TNX", "DX-Y.NYB", "GC=F", "^NDX", "BTC-USD"
SECTORS = {
    "XLK": "Technology", "XLF": "Financials", "XLV": "Health Care", "XLE": "Energy", "XLI": "Industrials", "XLY": "Consumer Discretionary", "XLP": "Consumer Staples",
    "XLU": "Utilities", "XLC": "Communication", "XLB": "Materials", "XLRE": "Real Estate",
}
KINDS = {
    **dict.fromkeys(("^GSPC", "^DJI", "SPY", "VOO", "IVV", "SPYM", "VTI", "ITOT", "SCHB", "SCHX", "VV", "DIA", "VFIAX", "FXAIX", "SWPPX", "VTSAX"), WHOLE),
    **dict.fromkeys(("^IXIC", "^NDX", "^RUT"), STOCKS), **dict.fromkeys(("VNQ", "XLRE"), HOMES),
    **dict.fromkeys(("BND", "AGG", "TLT", "BNDX", "SGOV", "GOVT", "TIP", "MUB", "LQD", "QLTA", "LQDB", "VCSH", "VCIT", "VCLT", "BIL", "SHY", "IEI", "IEF"), LOANS),
    **dict.fromkeys(("GC=F", "GLD", "IAU"), GOLD), **dict.fromkeys(("SI=F", "PL=F", "PA=F", "HG=F", "SLV"), METAL),
    **dict.fromkeys(("HYG", "CWB", "ANGL", "EMB", "PFF", "SHYG", "BKLN"), STOCKS),  # loans that lose when companies are in trouble
    "CL=F": OIL, "BZ=F": OIL, "BTC-USD": COIN, "IBIT": COIN,
}
STOCK_FUNDS = {*SECTORS, *chart_symbols.STYLES, *chart_symbols.WORLD, *(market.symbol for name, group in market_groups.MORE.items() if name.startswith("ct_") or name == "factors" for market in group.markets)}


class Beside(NamedTuple):
    symbol: str
    way: int  # 1 if it usually moves the same way, -1 if the other way


BESIDE = {
    WHOLE: (), STOCKS: (Beside(MARKET, 1),), HOMES: (Beside(MARKET, 1), Beside(RATE, -1)), LOANS: (Beside(RATE, -1),), GOLD: (Beside(DOLLAR, -1), Beside(RATE, -1)),
    METAL: (Beside(GOLD_PRICE, 1), Beside(DOLLAR, -1)), OIL: (Beside(MARKET, 1),), COIN: (Beside(NASDAQ, 1),), OTHER_COIN: (Beside(BITCOIN, 1),),
}
SAID = {  # what it is called, at the start of a sentence
    MARKET: "The S&P 500", RATE: "The 10-year interest rate", DOLLAR: "The dollar", GOLD_PRICE: "Gold", NASDAQ: "The Nasdaq 100", BITCOIN: "Bitcoin",
}
FAR = {MARKET: .03, RATE: .10, DOLLAR: .01, GOLD_PRICE: .03, NASDAQ: .035, BITCOIN: .08}  # far enough in any year, also when every day is wild
WITH_REPORTS = {WHOLE, HOMES, LOANS, GOLD}
REPORTS = {
    "cpi": ("The inflation report came out that day", "Bureau of Labor Statistics"), "jobs": ("The jobs report came out that day", "Bureau of Labor Statistics"),
    "fed": ("The Federal Reserve announced a decision that day", "Federal Reserve"),
}
NOTE = "Numbers mark days on which the price moved at least three times as far as on a usual day."
NO_PROOF = "What else moved that day doesn't prove a cause."


def kind_of(symbol, fund=None):
    """Which kind of thing it is, or None for one whose chart gets no numbers. fund is STOCKS or LOANS for a fund that KINDS doesn't name."""
    if symbol in KINDS:
        return KINDS[symbol]
    if symbol.endswith("-USD"):
        return OTHER_COIN
    return fund


def companions(symbol, fund=None):
    """The symbols whose prices cards() needs beside its own."""
    kind = kind_of(symbol, fund)
    return [] if kind is None else list(SECTORS) if kind == WHOLE else [one.symbol for one in BESIDE[kind]]


def address(report, date, newest):
    """Where a report is kept, by its day. The newest one stands at the address that every new one takes."""
    day = pd.Timestamp(date)
    if report == "fed":
        return f"https://www.federalreserve.gov/newsevents/pressreleases/monetary{day:%Y%m%d}a.htm"
    name = {"cpi": "cpi", "jobs": "empsit"}[report]
    return f"https://www.bls.gov/news.release/{name}.nr0.htm" if date == newest else f"https://www.bls.gov/news.release/archives/{name}_{day:%m%d%Y}.htm"


def report_days(past, recent, today):
    """{day: (report, address)} from data/past_reports.csv and data/report_days.csv. On a day with two, the Fed's decision goes first."""
    recent = recent[recent["report"].isin(REPORTS) & (recent["date"] <= today)]
    newest = recent.groupby("report")["date"].max()
    rows = [*past[["report", "date", "url"]].itertuples(index=False, name=None), *((report, date, address(report, date, newest[report])) for report, date in recent[["report", "date"]].itertuples(index=False, name=None))]
    order = list(REPORTS)
    return {date: (report, url) for report, date, url in sorted(rows, key=lambda row: order.index(row[0]))}


def moves_of(closes, points=False):
    """Each day's move as a share, or in points for an interest rate. What a fund paid out needs no care: large payouts are taken off the older prices already."""
    closes = closes.dropna()
    if points:
        return closes.diff()
    before = closes.shift(1)
    return (closes / before - 1).where((closes > 0) & (before > 0))  # oil cost less than nothing on April 20, 2020


def _times(moves):
    """How far each move was, counted in usual days of the 60 before."""
    return moves / moves.rolling(big_moves.USUAL, min_periods=big_moves.FEWEST_DAYS).std().shift(1)


def _went(change, points=False):
    if points:
        return "didn't move" if abs(change) < .005 else f"{'rose' if change > 0 else 'fell'} {abs(change):.2f} points"
    return big_moves._went(change)


def _sectors(move, others, day):
    """How many of the 11 sectors went the same way, and which went furthest."""
    found = {name: others[symbol].get(day) for symbol, name in SECTORS.items() if symbol in others}
    found = {name: change for name, change in found.items() if pd.notna(change)}
    if len(found) < 9:
        return None
    way = 1 if move > 0 else -1
    same, order = [name for name, change in found.items() if change * way > 0], sorted(found, key=lambda name: -way * found[name])
    went = "rose" if move > 0 else "fell"
    title = f"All {len(found)} sectors of the market {went} that day." if len(same) == len(found) else f"{len(same)} of the {len(found)} sectors of the market {went} that day."
    return title, f"{order[0]} {_went(found[order[0]])}, the most. {order[-1]} {_went(found[order[-1]])}."


def _short(title, told, found):
    """The card in a few words, for the story chart."""
    if not found:
        return "Reason Not Known"
    if told:
        return {"cpi": "Inflation Report", "jobs": "Jobs Report", "fed": "Fed Decision"}[told[0]]
    return title.removesuffix(" that day.").replace("sectors of the market", "Sectors").replace("of the", "of").replace(" too", " Too").replace(" rose", " Rose").replace(" fell", " Fell").replace("The dollar", "The Dollar").replace("10-year interest rate", "10-Year Rate")


def cards(symbol, closes, others, reports, fund=None):
    """What the chart shows for each big day, oldest first, in the form of big_moves.cards(). others is {symbol: closes} of companions(), and reports comes from report_days()."""
    kind = kind_of(symbol, fund)
    moves = moves_of(closes)
    if kind is None or len(moves) < big_moves.USUAL:
        return []
    big = moves[(_times(moves).abs() >= TIMES) & (moves.abs() >= LEAST) & (moves.index >= LATER.get(symbol, SINCE))]
    kept = big_moves.biggest([(symbol, day, float(move)) for day, move in big.items()], moves.index[-1])
    changes = {other: moves_of(prices, other == RATE) for other, prices in others.items()}
    times = {one.symbol: _times(changes[one.symbol]) for one in BESIDE[kind] if one.symbol in changes}
    out = []
    for _, day, move in kept:
        title, text, more, way = None, "", [], 1 if move > 0 else -1
        told = reports.get(f"{day:%Y-%m-%d}") if kind in WITH_REPORTS else None
        beside = [one for one in BESIDE[kind] if one.symbol in times and pd.notna(times[one.symbol].get(day))]
        said = lambda one: f"{SAID[one.symbol]} {_went(changes[one.symbol][day], one.symbol == RATE)}."
        fits = [one for one in beside if changes[one.symbol][day] * one.way * way > 0 and (abs(times[one.symbol][day]) >= TWICE or abs(changes[one.symbol][day]) >= FAR[one.symbol])]
        if kind == WHOLE:
            title, text = _sectors(move, changes, day) or (None, "")
        elif fits:
            first = fits[0]
            title = f"{SAID[first.symbol]} {'rose' if changes[first.symbol][day] > 0 else 'fell'}{' too' if first.way > 0 else ''} that day."
            text = " ".join([said(first).replace(SAID[first.symbol], "It", 1), *(said(one) for one in beside if one != first)])
            if first.symbol == RATE:
                text += " Bonds that pay the old rate are worth less when new ones pay more." if changes[RATE][day] > 0 else " Bonds that pay the old rate are worth more when new ones pay less."
        found = title is not None
        if told and not found:
            title, text, found = f"{REPORTS[told[0]][0]}.", " ".join(said(one) for one in beside), True
        elif told:
            text = f"{text} {REPORTS[told[0]][0]} too.".strip()
        if not found:
            title = "We found nothing that could explain this day."
            text = f"{' '.join(said(one) for one in beside)} That doesn't explain it." if beside else "The US stock market was closed that day." if day.weekday() > 4 else ""
            more.append(["Where We Looked", f"In the moves of {'other markets and in official US reports' if kind in WITH_REPORTS else 'other markets'}. News reports aren't in there."])
        out.append({
            "day": f"{day:%Y-%m-%d}", "move": round(move, 5), "found": found, "title": title, "short": _short(title, told, found), "text": text, "url": told[1] if told else None, "more": more, "link": "Read the Report",
            "filed": f"From the {REPORTS[told[0]][1]}" if told else None, "note": f"{NOTE} {NO_PROOF}" if found else NOTE,
        })
    return out
