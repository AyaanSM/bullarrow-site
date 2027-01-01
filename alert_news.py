"""What the email to a member can say about each US company: warnings, results and mergers of the past days. No Streamlit, no network and no file access.

fast_site/build.py saves it as own-news.json. It is about companies only and the same for everybody, so it can be public. alerts_store.js
compares it with a member's own stocks at Cloudflare, and knows from the id of a line whether that line was there before.

    {ticker: [company, [[id, kind, when, title, more, url], ...]]}
"""

import html
import re

import pandas as pd

import market_pulse as pulse
import warning_odds as odds

DAYS = 10  # a company's news stays in the file for so long, in case a morning or two are missed
WARNING, FLAG, MERGER, RESULTS = "warning", "flag", "merger", "results"  # the most important first, as in the email
KINDS = (WARNING, FLAG, MERGER, RESULTS)


def _when(day):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}"


def _moment(seconds):
    time = pd.Timestamp(seconds, unit="s", tz="America/New_York")
    return f"{_when(time.tz_localize(None))}, {time:%I:%M %p} ET".replace(", 0", ", ")


def _lower(text):
    return text[:1].lower() + text[1:]


def _recent(days, today):
    days = pd.to_datetime(days, errors="coerce")
    return days.gt(today - pd.Timedelta(days=DAYS)) & days.le(today + pd.Timedelta(days=1))


def lines_of(warned, flags, filings, out, after, result, today):
    """{ticker: its lines}. warned is warnings.csv, flags forensic_flags.csv, filings pulse_filings.csv.gz and out what came out of results
    (outcomes.py). after gives {(a warning, its address): what happened to others after the same one, as HTML}, and result a result in words, or ""."""
    found = {}
    add = lambda ticker, *line: found.setdefault(ticker, []).append(list(line))
    new = warned[_recent(warned["filed"], today) & warned["sign"].isin(odds.SIGNS)]
    for ticker, own in new.groupby("ticker"):
        told = after(ticker)
        for row in own.itertuples():
            add(ticker, f"{ticker}|{row.sign}|{row.filed}", WARNING, _when(row.filed), odds.SIGNS[row.sign].name, html.unescape(re.sub(r"<[^>]+>", "", told.get((odds.SIGNS[row.sign].name, row.url), ""))), row.url)
    for row in flags[_recent(flags["since"], today)].itertuples():
        add(row.ticker, f"{row.ticker}|{row.flag}|{row.since}", FLAG, _when(row.since), _lower(row.detail), "", "")
    events = pulse.from_filings(filings)
    for row in events["mergers"][_recent(events["mergers"]["day"], today)].itertuples():
        add(row.ticker, f"{row.ticker}|merger|{row.text}", MERGER, _when(row.day), _lower(row.text), "", row.url)  # a corrected copy of the same papers is no news
    known = {(one["ticker"], pd.Timestamp(one["time"], unit="s", tz="America/New_York").strftime("%Y-%m-%d")): one for one in out if one["kind"] == "results"}
    calls = events["calls"][_recent(events["calls"]["day"], today)]
    for row in calls.itertuples():
        day = f"{row.day:%Y-%m-%d}"
        one = known.pop((row.ticker, day), None)
        add(row.ticker, f"{row.ticker}|results|{day}", RESULTS, _moment(one["time"]) if one else _when(day), one and result(one) or "", "", one["link"] if one else row.url)
    for (ticker, day), one in known.items():  # those that the SEC's list doesn't have yet
        if _recent(pd.Series([day]), today)[0]:
            add(ticker, f"{ticker}|results|{day}", RESULTS, _moment(one["time"]), result(one) or "", "", one["link"])
    return {ticker: sorted(lines, key=lambda line: KINDS.index(line[1])) for ticker, lines in found.items()}
