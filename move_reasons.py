"""Why a stock moved a lot in one day, as far as a filing, its industry or its market tells. No Streamlit, no network and no file access.

    of_moves(...)   {(ticker, "2026-12-17"): "Its industry, Semiconductors, rose 8% that day"} for the past month

What stands here happened on the same day. That doesn't prove that it was the reason, so every line only says what else happened.
READ has what a person or an agent read in a filing, with the filing's address. It comes before what the tables tell.
"""

import pandas as pd

import filings_engine as filings
import stock_changes

LARGE = 1e9  # market value of the companies that stand for an industry
FEWEST = 5  # of them, without the stock itself
MOVED = 0.03  # what an industry's middle stock has to move at least
PART = 0.3  # of the stock's own move
MARKET = 0.02  # what the whole market has to move at least
QUIET = {filings.OTHER, filings.INVESTORS}  # topics that say nothing without opening the filing
ROUTINE = {"Shareholder Vote", "Change to Company Rules"}
UNKNOWN = "Reason unknown"
NOTHING = "No news in its SEC filings that day"


def _went(change):
    return f"{'rose' if change > 0 else 'fell'} {abs(change):.0%}"


def _reported(ticker, day, before, filed):
    return any(filings.RESULTS in filed.get((ticker, when), ()) for when in (day, before))  # results mostly come after the close


def of_moves(prices, stocks, told, covered, market, market_name, read):
    """prices are the closes of every stock, stocks has ticker, industry and marketCap, told lists the filings up to its newest day, covered are the companies whose filings we follow,
    market has the closes of the index, and read is {(ticker, day): what a filing says}."""
    recent = prices.tail(stock_changes.MONTH + 1)
    changes = recent.pct_change(fill_method=None).iloc[1:]
    whole = market.reindex(recent.index).pct_change(fill_method=None)
    filed, newest = {}, told["filed"].astype(str).max() if len(told) else ""
    for row in told[told["filed"].astype(str) >= f"{recent.index[0]:%Y-%m-%d}"].itertuples():
        filed.setdefault((row.ticker, row.filed), []).extend([row.topic, *(str(row.alsoAbout).split("; ") if isinstance(row.alsoAbout, str) else [])])
    known = stocks[stocks["marketCap"].gt(LARGE) & stocks["industry"].notna()]
    peers = {name: [ticker for ticker in group if ticker in changes] for name, group in known.groupby("industry")["ticker"]}
    industry = stocks.set_index("ticker")["industry"].to_dict()
    out, days = {}, [f"{day:%Y-%m-%d}" for day in recent.index]
    big = changes.stack()
    for (when, ticker), moved in big[big.abs() >= stock_changes.BIG].items():
        day = f"{when:%Y-%m-%d}"
        before = days[days.index(day) - 1]
        topics, earlier = ([topic for topic in dict.fromkeys(filed.get((ticker, when_filed), ())) if topic not in ROUTINE] for when_filed in (day, before))
        others = [one for one in peers.get(industry.get(ticker), ()) if one != ticker]
        group = changes.loc[when, others].median() if len(others) >= FEWEST else 0
        index = whole.get(when, 0)
        same = lambda change, least: pd.notna(change) and change * moved > 0 and abs(change) >= least
        plain = [topic for topic in topics if topic not in QUIET]
        if (ticker, day) in read:
            said = read[ticker, day]
        elif _reported(ticker, day, before, filed):
            said = "It had just reported its results"
        elif same(group, max(MOVED, PART * abs(moved))):
            said = f"Its industry, {industry[ticker].replace(' - ', ', ')}, {_went(group)} that day"
        elif plain:
            said = f"It told the SEC that day: {plain[0]}"
        elif same(index, max(MARKET, PART * abs(moved))):
            said = f"The {market_name} {_went(index)} that day"
        elif topics:
            said = "It sent news to the SEC that day"
        elif earlier:  # many notices come after the close, so the next day is the first that can answer them
            plain = [topic for topic in earlier if topic not in QUIET]
            said = f"It told the SEC the day before: {plain[0]}" if plain else "It sent news to the SEC the day before"
        else:
            said = NOTHING if ticker in covered else UNKNOWN
            if said == NOTHING and day > newest:  # the day's filings aren't in the list yet
                continue
            if not covered:  # a country whose filings we don't follow. The same words under every move would help nobody
                continue
        out[ticker, day] = said
    return out
