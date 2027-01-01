"""What each stock did after its last quarterly results. No Streamlit, no network and no file access.

The time of each report is the time of the company's own SEC filing about it: an 8-K with item 2.02, "Results of Operations". One
filed after the close moves the stock the next trading day. One filed before or during trading moves it that day.

Some companies file days after they told the news (the filing names the day it is about), and some file a second time about the
same report. The day of such a filing counts only if clearly more shares were traded than on the days before it that could have been
the right one. Otherwise the report is left out: better no bar than a wrong one.

Limits: a company may still tell the news hours before it files on the same day. Companies from abroad file another form without
that item, so they have no past here.
"""

import pandas as pd

ITEM, FORM, REPORTS = "2.02", "8-K", ("10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT")
CLOSE = 16  # hour in New York
KEEP = 12  # reports
AGAIN = pd.Timedelta(days=7)  # two filings this close together may be about the same report
BUSIER = 1.25  # times the shares of the other days
FEWEST = 6  # from which "usual" means something
COLUMNS = ["ticker", "day", "move"]


def in_time(accepted, about):
    """Whether a filing came before the next trading day opened after the day that it is about."""
    next_open = pd.Timestamp(about) + pd.offsets.BDay(1) + pd.Timedelta(hours=9, minutes=30)
    return accepted.tz_convert("America/New_York").tz_localize(None) <= next_open


def times(filings):
    """[(time, None or the first day it could have been)] of each quarter's results. filings has form, items, about (the day of
    the news) and accepted (UTC time), in any order.

    Some companies file item 2.02 more than once a quarter, for an early warning or for monthly numbers. The last one before
    the full report of the quarter is the one with the results."""
    filings = filings.assign(accepted=pd.to_datetime(filings["accepted"], utc=True)).sort_values("accepted")
    told = filings.loc[filings["form"].eq(FORM) & filings["items"].fillna("").str.contains(ITEM, regex=False), "accepted"]
    full = filings.loc[filings["form"].isin([form for form in REPORTS if "/" not in form]), "accepted"]
    chosen, start = [], pd.Timestamp(0, tz="UTC")
    for end in full:
        # A company can file both on one evening, the full report a few minutes first
        until = end + pd.Timedelta(days=1)
        within = told[(told > start) & (told <= until)]
        if len(within):
            chosen.append(within.iloc[-1])
        start = until
    late = told[told > start]
    if len(late) and (not chosen or late.iloc[-1] - chosen[-1] > pd.Timedelta(days=60)):
        chosen.append(late.iloc[-1])  # the full report isn't out yet
    about = dict(zip(filings["accepted"], filings["about"]))
    found = []
    for time in chosen:
        near = told[(told - time).abs() <= AGAIN]
        sure = in_time(time, about[time]) and near.dt.tz_convert("America/New_York").dt.date.nunique() == 1
        found.append((time, None if sure else min(pd.Timestamp(about[other]) for other in near)))
    return found


def reactions(when, closes, volumes):
    """[(day, move)] of the last KEEP reports. when is from times(). closes and volumes have a number per trading day."""
    closes = closes.dropna()
    moves, days, found = closes.pct_change(fill_method=None), closes.index, []
    volumes = volumes.reindex(closes.index)
    for time, first in when:
        time = pd.Timestamp(time).tz_convert("America/New_York")
        day = pd.Timestamp(time.date())
        at = days.searchsorted(day)
        if at < len(days) and days[at] == day and time.hour >= CLOSE:
            at += 1
        if 0 < at < len(days) and days[at] - day <= pd.Timedelta(days=5) and pd.notna(moves.iloc[at]):
            others = volumes.iloc[days.searchsorted(first):at] if first is not None else volumes.iloc[:0]
            if len(others) and not volumes.iloc[at] >= BUSIER * others.max():
                continue
            found.append((days[at], float(moves.iloc[at])))
    return list(dict(found).items())[-KEEP:]


def usual(moves):
    """The middle size of the moves, either way, or None with too few of them."""
    return float(pd.Series(moves).abs().median()) if len(moves) >= FEWEST else None
