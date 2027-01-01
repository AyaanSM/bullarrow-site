"""How the US stock market moved on the days of the four economic reports that investors watch most. No Streamlit and no network.

data/report_days.csv holds the days: report, date, and seen, the last day on which a calendar still had it there. The past ones come from
the archives of the Bureau of Labor Statistics and the Federal Reserve, and the planned ones from their schedules. fetch_calendar.py
compares them with Yahoo's calendar every day, because a report can move, as many did when the government closed in 2025.
"""

import pandas as pd

HOME = "United States"
REPORTS = {  # the start of Yahoo's name, which is also what fetch_market.EVENTS calls them by
    "jobs": "non-farm payrolls", "cpi": "cpi yy, nsa", "ppi": "ppi final demand yy", "fed": "fomc decision fed funds",
}
COLUMNS = ["report", "date", "seen"]
KEEP = 24  # report days that are measured, about two years
SHOWN = 12
FEWEST = 12
SURE = 4  # days before a report on which a calendar must still have had it, or it may have moved. A weekend fits in


def key_of(name):
    """Which of the four a report is, by Yahoo's name for it, or None."""
    name = name.lower().strip()
    return next((key for key, start in REPORTS.items() if name.startswith(start)), None)


def update(saved, listed, today, until):
    """saved with today's look at a calendar. listed are its (report, date) from today to until. Where it has a report, planned days that it doesn't have go."""
    seen = {report for report, _ in listed}
    moved = saved["report"].isin(seen) & saved["date"].between(today, until)
    now = pd.DataFrame([(report, date, today) for report, date in dict.fromkeys(listed)], columns=COLUMNS)
    return pd.concat([saved[~moved], now]).sort_values(["report", "date"], ignore_index=True)[COLUMNS]


def reactions(days, closes):
    """{report: how the market did on its last days}. days is report_days.csv, and closes the index's daily closes.

    moves are (day, move), oldest first. usual is the middle size of the moves, normal that of every day since the first of them."""
    moves, found = closes.dropna().pct_change().dropna(), {}
    for report, rows in days.groupby("report"):
        when = pd.to_datetime(rows["date"])
        when = when[pd.to_datetime(rows["seen"]) >= when - pd.Timedelta(days=SURE)]
        own = moves.reindex(when.sort_values()).dropna().tail(KEEP)  # some come out on a day without trading
        if len(own) < FEWEST:
            continue
        found[report] = {
            "moves": list(own.items()), "usual": float(own.abs().median()), "rose": int((own > 0).sum()),
            "normal": float(moves[moves.index >= own.index[0]].abs().median()),
        }
    return found


def next_day(days, report, today):
    """The next planned day, as text, or None."""
    ahead = days.loc[days["report"].eq(report) & days["date"].ge(today), "date"]
    return min(ahead) if len(ahead) else None
