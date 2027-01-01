"""What the Watchlist adds to stock_changes.py: new reports, busy option days, the next results and the closes of the past
month. No Streamlit, no network and no file access. visitor_tools/watch.js then keeps what is newer than the last visit.

Limits: free option prices don't say whether somebody bought or sold, so a busy day says that something was unusual and not
which way anybody expects the share to go. Only days that option_activity.py kept are looked at.
"""

import pandas as pd

import option_activity as options
import stock_changes

BUSY = 10_000_000  # dollars of unusual contracts in one day that are worth a line
LATE = {"Annual Report Is Late": "Yearly report came late", "Quarterly Report Is Late": "Quarterly report came late"}
SOON = 14  # days until results that are mentioned


def reports(summary, flags, tickers, today):
    """New reports, and whether the warning checks found something in them. Those that raised a new warning have a line in stock_changes."""
    known = summary[summary.index.isin(tickers) & summary["status"].ne("unavailable")]
    filed = pd.to_datetime(known["filed"], errors="coerce")
    known = known[filed > today - pd.Timedelta(days=stock_changes.DAYS)]
    new = {(row.ticker, str(row.since)[:10]) for row in flags[flags["ticker"].isin(tickers)].itertuples()}
    rows = []
    for ticker, row in known.iterrows():
        day, count = str(row["filed"])[:10], int(row["flags"])
        if (ticker, day) in new:
            continue
        said = "no warning signs found" if not count else f"{count} earlier warning sign{'s' if count > 1 else ''} still there"
        rows.append({"day": pd.Timestamp(day), "ticker": ticker, "text": f"New report, {said}"})
    return pd.DataFrame(rows, columns=stock_changes.COLUMNS)


def came_late(lines, known):
    """The notice that a report is late, once the report came: that it was late, on the day when it came. known is {ticker: the day of its newest report}."""
    late = lines["text"].isin(LATE)
    came = pd.to_datetime(lines["ticker"].map(known), errors="coerce")
    there = late & (came > lines["day"])
    return lines.assign(text=lines["text"].where(~there, lines["text"].map(LATE)), day=lines["day"].where(~there, came))


def busy_options(sessions, tickers, money):
    """The day with the most money in unusual contracts for each stock. sessions are the days that option_activity.py keeps."""
    column, best = {name: at for at, name in enumerate(options.COLUMNS)}, {}
    wanted = set(tickers)
    for session in sessions:
        day = {}
        for row in session["rows"]:
            if row[column["ticker"]] in wanted:
                amount = row[column["volume"]] * row[column["price"]] * options.SHARES
                total, calls = day.get(row[column["ticker"]], (0, 0))
                day[row[column["ticker"]]] = (total + amount, calls + amount * (row[column["kind"]] == options.CALL))
        for ticker, (total, calls) in day.items():
            if total >= BUSY and total > best.get(ticker, (0,))[0]:
                best[ticker] = (total, calls / total, session["day"])
    return pd.DataFrame([
        {"day": pd.Timestamp(day), "ticker": ticker, "text": f"{money(total)} of unusual options traded in one day, {share:.0%} of it calls"} for ticker, (total, share, day) in best.items()
    ], columns=stock_changes.COLUMNS)


def merged(*tables):
    """All lines, newest first, without repeats."""
    whole = pd.concat([table for table in tables if len(table)] or [pd.DataFrame(columns=stock_changes.COLUMNS)], ignore_index=True)
    return whole.reindex(columns=[*stock_changes.COLUMNS, "url"]).drop_duplicates(["ticker", "text"]).sort_values("day", ascending=False, kind="stable").reset_index(drop=True)


def next_results(row):
    """When a company reports, if that is soon. row is its line of the scan table."""
    days = row["daysToResults"]
    if pd.isna(days) or not 0 <= days <= SOON:
        return ""
    day = pd.Timestamp(row["nextEarnings"])
    return f"Reports on {day:%B} {day.day}{', expected' if str(row['nextEarningsIsEstimate']) == 'True' else ''}"


def closes(prices, ticker):
    """[[day, close]] of the past month and the close before it."""
    if ticker not in prices:
        return []
    values = prices[ticker].dropna().tail(stock_changes.MONTH + 1)
    return [[f"{day:%Y-%m-%d}", round(float(value), 4)] for day, value in values.items()]


def below_high(prices, ticker):
    """What to say about a stock without news: how far it is below its highest close of the past year."""
    values = prices[ticker].dropna() if ticker in prices else ()
    if len(values) < 2:
        return ""
    gap = 1 - values.iloc[-1] / values.max()
    return f"{gap:.0%} below its highest close in a year." if gap >= 0.005 else "At its highest close in a year."
