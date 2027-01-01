"""What happened lately to the stocks a visitor follows, as one line each. No Streamlit, no network and no file access.

It adds four things to the events of portfolio_news.py: warnings that a company gave the SEC, warnings that a new report raised,
large moves in one day, and new highs and lows. home_page/home.js then shows the newest since the visitor's last visit, and
My Stocks has all of it.
"""

import re

import pandas as pd

import forensic_checks as forensic
import portfolio_news as news
import warning_odds as odds

DAYS = 30
BIG = 0.1  # a move in one day
MONTH = 21  # trading days
MOST = 6  # lines for one stock, so that a busy one doesn't fill the list
COLUMNS = ["day", "ticker", "text"]
GAVE = "Warning: "  # starts the lines of what companies told the SEC. home.js puts those first


def is_move(text):
    return bool(re.match(r"(Rose|Fell) \d+% in a day", text))


def _warnings(flags, tickers, today):
    since = pd.to_datetime(flags["since"], errors="coerce")
    new = flags[flags["ticker"].isin(tickers) & (since > today - pd.Timedelta(days=DAYS))]
    return pd.DataFrame({"day": pd.to_datetime(new["since"]), "ticker": new["ticker"], "text": ["New warning: " + forensic.CHECKS[flag].title for flag in new["flag"]]})


def _given(warned, tickers, today):
    """The warnings of warnings.csv from the past month, with the address of each filing."""
    new = warned[warned["ticker"].isin(tickers) & (pd.to_datetime(warned["filed"]) > today - pd.Timedelta(days=DAYS))]
    return pd.DataFrame({"day": pd.to_datetime(new["filed"]), "ticker": new["ticker"], "text": [GAVE + odds.SIGNS[sign].name for sign in new["sign"]], "url": new["url"]})


def _prices(prices, tickers):
    """Large moves of the past month, and whether the last close is the highest or lowest of the year."""
    held = prices[[ticker for ticker in dict.fromkeys(tickers) if ticker in prices.columns]]
    if len(held) < 2 or held.empty:
        return pd.DataFrame(columns=COLUMNS)
    last, whole = held.iloc[-1], held.count() >= len(held) * 0.9
    changes = held.tail(MONTH + 1).pct_change(fill_method=None).iloc[1:]
    change = changes.iloc[-1]
    earlier = changes.iloc[:-1].stack()
    rows = [{"day": day, "ticker": ticker, "text": f"{'Rose' if moved > 0 else 'Fell'} {abs(moved):.0%} in a day"} for (day, ticker), moved in earlier[earlier.abs() >= BIG].items()]
    for ticker in held.columns[last.notna()]:
        moved = change[ticker]
        at = "highest" if whole[ticker] and last[ticker] >= held[ticker].max() else "lowest" if whole[ticker] and last[ticker] <= held[ticker].min() else ""
        if pd.notna(moved) and abs(moved) >= BIG:
            text = f"{'Rose' if moved > 0 else 'Fell'} {abs(moved):.0%} in a day" + (f", to its {at} close in a year" if at else "")
        elif at:
            text = f"Closed at its {at} price in a year"
        else:
            continue
        rows.append({"day": held.index[-1], "ticker": ticker, "text": text})
    return pd.DataFrame(rows, columns=COLUMNS)


def _line(text, amount):
    """An event and its amount in one sentence. Insiders' amounts come as "Sold $42.2M" after "4 insiders sold shares in the past month"."""
    did = re.match(r"(Bought|Sold) (.+)", amount)
    if did and f"{did[1].lower()} shares" in text:
        return text.replace(f"{did[1].lower()} shares", f"{did[1].lower()} {did[2]} of shares")
    return f"{text}: {amount}" if text and amount else text or amount


def besides(flags, prices, tickers, today):
    """What portfolio_news.past leaves out: warnings that a new report raised, large moves, and new highs and lows."""
    return pd.concat([_warnings(flags, tickers, today), _prices(prices, tickers)], ignore_index=True)


def lately(found, flags, prices, tickers, today, money, warned):
    """The past month of these stocks, newest first, with the address of what the company told the SEC. found is {row: its events} from pulse_view.events, and warned is warnings.csv."""
    given = _given(warned, tickers, today)
    past = news.past(found, tickers, today, money)
    past = past[~past["url"].isin(given["url"]) | past["text"].str.contains("; ")]  # the same filing, unless it also told of something else
    text = [_line(*pair) for pair in zip(past["text"], past["amount"])]
    out = pd.concat([given[[*COLUMNS, "url"]], besides(flags, prices, tickers, today), pd.DataFrame({"day": past["day"], "ticker": past["ticker"], "text": text, "url": past["url"]})], ignore_index=True)
    out = out[out["text"].ne("")].drop_duplicates(COLUMNS).sort_values("day", ascending=False, kind="stable")
    return out[out.groupby("ticker").cumcount() < MOST].reset_index(drop=True)
