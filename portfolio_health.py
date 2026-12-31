"""The Health Check on the Portfolio page: three facts about the mix, and which holdings are worth a look. No Streamlit, no
network and no file access.

The figures are the ones of the Risk view (portfolio_engine.py), the red flags (forensic_checks.py), the forecasts
(forecast_changes.py) and the companies' own filings. This file only chooses which of them to show and says them in words.

Limits: it describes and never says what to buy or sell. A company without a check isn't called healthy. Late reports are
known for the USA only, and only those of the past month.
"""

import re
from typing import NamedTuple

import pandas as pd

import forensic_checks as forensic
import portfolio_engine as xray

MOST_DOTS = 30  # more holdings than this are not drawn
CLEARLY = 1.2  # a holding with this much more risk than money swings more than the rest
CUT, LEAST_ANALYSTS = -0.05, 5  # the same limits as the screen Forecasts Cut in scan_library.py
MOST_DETAILS = 2  # warning signs written out for one company
LATE = {"NT 10-K": ("yearly", ("10-K", "10-K/A")), "NT 10-Q": ("quarterly", ("10-Q", "10-Q/A"))}
ENDINGS = re.compile(r"[,\s]+(&|incorporated|inc|corporation|corp|company|co|limited|ltd|plc|holdings?|technologies|n\.v|s\.a)\.?$", re.I)

SAID = {"Information Technology": "technology"}  # sectors in fewer words

WARNING, FORECAST, REPORT, CLEAR, UNKNOWN = "warning", "forecast", "late", "clear", "unknown"


class Fact(NamedTuple):
    """One of the headlines. bars holds (label, share, whether it stands out), and dots how many of how many are filled."""

    title: str
    text: str
    bars: tuple = ()
    dots: tuple = ()
    warns: bool = False


class Finding(NamedTuple):
    kind: str
    tickers: tuple
    label: str
    text: str
    when: str = ""


def short_name(name):
    """A company's name as people say it: Dell for Dell Technologies, Nike for Nike, Inc."""
    name, before = re.sub(r"\s*\([^)]*\)", "", name).strip(), None
    while name != before:
        before, name = name, ENDINGS.sub("", name)
    return name


def day_text(day):
    day = pd.Timestamp(day)
    return f"{day:%B} {day.day}"


# ---------------------------------------------------------------- the mix

def variety(risk):
    """How many separate bets the holdings amount to."""
    held, bets = len(risk["share"]), risk["bets"]
    if held < 2:
        return None
    said = f"{bets:.1f}".removesuffix(".0")
    text = "Most of them move on their own." if bets >= 0.7 * held else "That is how much real variety you have."
    return Fact(f"{held} holdings act like {said}", text, dots=(min(max(round(bets), 1), held), held) if held <= MOST_DOTS else ())


def largest_risk(weights, risk, say):
    """The holding behind most of the ups and downs. say gives the name of a ticker."""
    if len(risk["share"]) < 2:
        return None
    top, share = risk["share"].idxmax(), float(risk["share"].max())
    money = weights.reindex(risk["share"].index)
    money = float(money[top] / money.sum())
    more = share >= CLEARLY * money
    if more:
        text = f"It is only {money:.0%} of your money."
    elif share * CLEARLY >= money:
        text = f"It is {money:.0%} of your money, about the same."
    else:
        text = f"It is {money:.0%} of your money, and calmer than the rest."
    return Fact(f"{say(top)} is {share:.0%} of your risk", text, bars=(("Money", money, False), ("Risk", share, True)), warns=more)


def largest_sector(shares, market, market_name, market_label):
    """The sector furthest above the market's share, or the largest one if none is far above. shares adds up to 1 with
    everything that isn't in a sector, such as cash."""
    inside = shares.drop([name for name in xray.OUTSIDE_SECTORS if name in shares.index])
    if inside.empty or inside.max() < 0.005:
        return None
    crowded = xray.crowded_sectors(inside, market)
    top = crowded.index[0] if len(crowded) else inside.idxmax()
    theirs = float(market.get(top, 0.0))
    said = f"{market_name} has {theirs:.0%}." if theirs >= 0.005 else f"{market_name} has next to nothing there."
    return Fact(f"{inside[top]:.0%} is in {SAID.get(top, top.lower())}", said, bars=(("You", float(inside[top]), True), (market_label, theirs, False)))


# ---------------------------------------------------------------- the holdings

def _warnings(ticker, flags):
    flags = flags.sort_values("severity", key=lambda level: level.ne(forensic.HIGH), kind="stable")
    count, details = len(flags), list(flags["detail"][:MOST_DETAILS])
    if count > MOST_DETAILS:
        details.append(f"{count - MOST_DETAILS} more on its page.")
    since = pd.to_datetime(flags["since"]).max() if flags["since"].notna().any() else None
    ended = flags["periodEnd"].dropna()
    if since is not None:
        when = f"{'Newest since' if count > 1 else 'Since'} {day_text(since)}"
    else:
        when = f"Numbers to {day_text(ended.max())}" if len(ended) else ""
    return Finding(WARNING, (ticker,), f"{count} Warning Sign{'s' if count > 1 else ''}", " ".join(details), when)


def _forecast(ticker, row):
    analysts, cut, raised = (int(row[name]) for name in ("forecastAnalysts", "analystsCutting", "analystsRaising"))
    change = row["forecastChange"]
    text = "Analysts now expect a loss." if change <= -1 else f"Analysts expect {-change:.0%} less profit than three months ago."
    return Finding(FORECAST, (ticker,), "Forecasts Cut", f"{text} In the past month, {cut} of {analysts} cut and {raised or 'none'} raised.", "Past Three Months")


def _late(ticker, filings):
    """A company that said its report would be late, and whether the report came."""
    notices = filings[filings["form"].isin(LATE)].sort_values("filed")
    if notices.empty:
        return None
    notice = notices.iloc[-1]
    name, reports = LATE[notice["form"]]
    came = filings.loc[filings["form"].isin(reports) & (filings["filed"] >= notice["filed"]), "filed"]
    then = f", then filed it on {day_text(came.min())}" if len(came) else ". It hasn't filed it since, as far as our data goes"
    return Finding(REPORT, (ticker,), "Late Report", f"It told the SEC that its {name} report would be late{then}.", day_text(notice["filed"]))


def look(tickers, summary, flags, forecasts, filings, warned=None):
    """What is worth a look among these companies, the most serious first, and then those where nothing was found.

    summary (by ticker) and flags come from the red flags, forecasts is a row per ticker with the columns of
    forecast_changes.measure, and filings is the SEC's list of the past month. Each can be None or empty. warned is {ticker: the warnings of warning_odds.SIGNS that it gave the SEC}. Those
    stand at the top of the page, so they aren't said again here, but nobody is told that nothing was found at such a company.
    """
    given, flagged, changed, late, clear, unknown = warned or {}, [], [], [], [], []
    for ticker in tickers:
        checked = summary is not None and ticker in summary.index and summary.at[ticker, "status"] != "unavailable"
        its_flags = flags[flags["ticker"] == ticker] if checked else ()
        found = []
        if len(its_flags):
            found.append(_warnings(ticker, its_flags))
            flagged.append(((its_flags["severity"] == forensic.HIGH).sum(), len(its_flags), found[-1]))
        if forecasts is not None and ticker in forecasts.index:
            row = forecasts.loc[ticker]
            if row["forecastChange"] < CUT and row["forecastAnalysts"] >= LEAST_ANALYSTS and row["analystsCutting"] > row["analystsRaising"]:
                found.append(_forecast(ticker, row))
                changed.append((row["forecastChange"], found[-1]))
        if "late" not in given.get(ticker, ()) and filings is not None and len(filings) and (notice := _late(ticker, filings[filings["ticker"] == ticker])):
            found.append(notice)
            late.append(notice)
        if not found and ticker not in given:
            (clear if checked else unknown).append(ticker)
    out = [finding for *_, finding in sorted(flagged, key=lambda item: (-item[0], -item[1]))]
    out += [finding for _, finding in sorted(changed, key=lambda item: item[0])] + late
    if clear:
        some = "It raised" if len(clear) == 1 else "Both raised" if len(clear) == 2 else f"All {len(clear)} raised"
        out.append(Finding(CLEAR, tuple(clear), "Nothing Found", f"{some} none of the warning signs we could check in the latest reports."))
    if unknown:
        out.append(Finding(UNKNOWN, tuple(unknown), "Not Checked", f"We have too few recent figures from {'this company' if len(unknown) == 1 else 'these companies'} to look for warning signs."))
    return out
