"""When Does Its Debt Come Due on stock pages: what it has beside what it owes in each year, and what companies did about debt that came due.
Only drawing happens here. debt_due.py has the rules, docs/debt-due.md the sources, counts and limits."""

import functools
import gzip
import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import debt_due as rules
import home_stories
import stock_case as case
import stock_lines

FILE = Path(__file__).resolve().parent / ".cache" / "debt-due" / "debt-due.json.gz"  # private: see build_debt_due.py
TITLE = "When Does Its Debt Come Due?"
FILING = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{number}-index.htm"
FROM_BUSINESS = "From the Business, 12 Months"
OLD_REPORT = 230  # days after which the last twelve months are too long ago
NAMED = 3  # days of new loans that are named one by one


@functools.cache
def load():
    """{ticker: entry}. Empty without the file, as in a visitor's browser."""
    return json.loads(gzip.decompress(FILE.read_bytes()))["companies"] if FILE.exists() else {}


def of(ticker, row, today):
    """What the block shows, or None. Banks, insurers and other lenders are left out: borrowing is their trade."""
    return None if row["sector"] == case.brief.fundamentals.FINANCIALS else rules.page(load().get(ticker), today)


def money(value):
    """An amount in a sentence."""
    for size, name in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if abs(value) >= .9995 * size:
            number = value / size * (1 + 1e-9)  # so that 12.25 becomes 12.3
            return f"${number:,.0f} {name}" if abs(number) >= 99.95 else f"${number:,.1f} {name}"
    return f"${value:,.0f}" if value else "$0"


def brief(value):
    """An amount beside its bar."""
    sign, value = "−" if value < 0 else "", abs(value)
    for size, letter in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= .9995 * size:
            number = value / size * (1 + 1e-9)  # so that 12.25 becomes 12.3
            return f"{sign}${number:,.0f}{letter}" if number >= 99.95 else f"{sign}${number:,.1f}{letter}"
    return f"{sign}${value:,.0f}"


def day_name(day):
    return f"{day:%B} {day.day}, {day.year}"


def headline(page):
    held = f"It has {money(page.cash)} in cash{' and short-term investments' if page.invested else ''}."
    if page.soon is not None:
        until = f"by {page.day + pd.DateOffset(years=1):%B %Y}"
        return f"{money(page.soon)} comes due {until}. {held}" if page.soon else f"No loans or bonds come due {until}. {held}"
    if page.first:
        when = page.first.name if page.first.name.startswith("By") else page.first.name.lower()
        when = f"by {pd.Timestamp(when[3:]):%B %Y}" if when.startswith("By") else when
        return f"{money(page.first.amount)} comes due {when}. {held}" if page.first.amount else f"No loans or bonds come due {when}. {held}"
    return held


def business(periods, row, today):
    """(what was left of the last twelve months' cash, one sentence about it, is it worth a look), or (None, "", False)."""
    if not len(periods) or not case.same_money(row, periods):
        return None, "", False
    last = next((found.iloc[-1] for kind in (case.LATEST, case.YEAR) if len(found := case.tables.pick(periods, kind)) and pd.notna(found["operatingCash"].iloc[-1])), None)  # the same as cash_flow takes
    operating, free, dividends = case.cash_flow(periods)
    if last is None or pd.isna(free) or (today - pd.Timestamp(last["periodEnd"])).days > OLD_REPORT:
        return None, "", False
    span = f"in the 12 months to {pd.Timestamp(last['periodEnd']):%B %Y}"
    if operating < 0:
        return free, f"Its business used up {money(-free)} {span}.", True
    if free < 0:
        return free, f"Its business earned cash, but buildings and equipment cost {money(-free)} more than that {span}.", False
    given = max(np.nan_to_num(dividends), 0) + max(np.nan_to_num(last["buybacks"]) * 1e6, 0)
    return free, f"Its business left another {money(free)} {span}, after buildings and equipment.{f' Dividends and buybacks took {money(given)}.' if given else ''}", False


def note(page, name):
    """What the reader has to know about the years, as [(bold, text)]."""
    def changed():
        _, was, now = page.before
        return f"Its debt {'fell' if now < was else 'grew'} from {money(was)} to {money(now)} by {day_name(page.day)}."

    if page.outdated:
        return [("Later years: not known.", f"Its last list is from {day_name(page.before[0])}. {changed()} So the list no longer fits, and we leave it out.")]
    if not page.years:
        return [("Later years: not known.", f"The data in {home_stories.possessive(name)} reports doesn't list its debt year by year. That doesn't mean nothing is due.")]
    out = []
    if (page.day - page.listed).days > 10:
        parts, loans = [], page.loans
        if loans:
            days = [f"{one:%B} {one.day}" for one in loans]
            told = f"on {', '.join(days[:-1]) + ' and ' if days[1:] else ''}{days[-1]}, {loans[-1].year}" if len(loans) <= NAMED else f"{len(loans)} times, last on {day_name(loans[-1])}"
            parts.append(f"Since then it told the SEC about new or changed loans {told}.")
        if page.before:
            parts.append(changed())
        out.append((f"The years come from its report of {day_name(page.listed)}.", " ".join([*parts, "Its next yearly report brings a new list."])))
    if page.counted is not None:
        less = f"counts only {money(page.counted)}" if page.counted else "counts nothing"
        out.append(("", f"Its balance sheet of {day_name(page.day)} {less} as due within a year. It may have paid some back, or plan to replace it with longer loans."))
    if page.missing and page.later is not None:
        out.append(("", f"The list leaves out {money(page.missing)} of its debt. Its data doesn't say when that comes due."))
    if page.on_top:
        out.append(("", f"Another {money(page.on_top)} of short-term loans is due within a year and isn't in the years above."))
    return out


def after(page):
    """What comes after the last year."""
    if not page.years:
        return ""
    last = page.last[3:] if page.last.startswith("In") else ""
    if page.later:
        return f"Another {money(page.later)} comes due after {last or 'that'}."
    if page.later is None:
        return f"What comes due after {last or 'that'} isn't in the data."
    return f"Nothing comes due after {last or 'that'}."


def short(page):
    """The short form on a phone: the years beside the cash."""
    rows = [("Cash and Investments" if page.invested else "Cash", [brief(page.cash)])]
    rows += [(f"Due {year.name[0].lower()}{year.name[1:]}", ["not given" if year.amount is None else brief(year.amount)]) for year in page.years]
    if not page.years and page.soon is not None:
        rows.append((f"Due by {page.day + pd.DateOffset(years=1):%b %Y}", [brief(page.soon)]))
    return stock_lines.table([], rows)


def _bars(rows, most, kind):
    out = ""
    for name, amount in rows:
        text = "not given" if amount is None else brief(amount)
        bar = f'<i style="width: calc((100% - 5.4rem) * {amount / most:.4f})"></i>' if amount and amount > 0 and most else ""
        out += f'<li><span>{html.escape(name)}</span><div>{bar}<b{" class=dd-down" if amount and amount < 0 else ""}>{text}</b></div></li>'
    return f'<ul class="{kind}">{out}</ul>'


def _split(words, again, own):
    paid = 100 - again
    return (f'<div class="dd-split"><p>{f"<b>{words}</b>" if own else words}</p><div role="img" aria-label="{again} of 100 borrowed again, {paid} paid it back"><i style="width: {again}%">{again} borrowed again</i>'
            f'<i style="width: {paid}%">{paid} paid</i></div></div>')


def _source(page):
    cik = page.cik
    link = lambda number, text: f'<a href="{FILING.format(cik=cik, folder=number.replace("-", ""), number=number)}" target="_blank" rel="noopener">{text}</a>' if number and cik else text
    newest, listed = page.numbers
    if page.years and newest != listed:
        text = f"From its reports to the SEC: {link(newest, day_name(page.day))}, and for the years {link(listed, day_name(page.listed))}."
    else:
        text = f"From its {link(newest, 'report to the SEC')} for {day_name(page.day)}."
    return f"{text} These are mostly loans and bonds. Rent isn't in them, and some short-term loans can be missing."


def draw(page, name, row, periods, today, c):
    left, about, watch = business(periods, row, today)
    has = [("Cash and Investments" if page.invested else "Cash", page.cash)] + ([(FROM_BUSINESS, left)] if left is not None else []) + ([("Unused Bank Credit", page.credit)] if page.credit else [])
    due = [(year.name, year.amount) for year in page.years] or ([(f"By {page.day + pd.DateOffset(years=1):%b %Y}", page.soon)] if page.soon is not None else [])
    most = max([amount for _, amount in has + due if amount] or [0])
    groups = [_split("More came due than it had in cash", rules.AGAIN["short"], page.short is True), _split("It had enough cash", rules.AGAIN["enough"], page.short is False)]
    notes = "".join(f"<p>{f'<b>{html.escape(bold)}</b> ' if bold else ''}{html.escape(text)}</p>" for bold, text in note(page, name))
    notes = f'<div class="dd-note">{notes}</div>' if notes else ""
    later = after(page)
    st.html(f"""<style>
.dd {{color: {c["ink"]}; font-size: var(--text); line-height: 1.5;}} .dd :is(p, ul, h4) {{margin: 0; padding: 0;}} .dd ul {{list-style: none;}}
.dd .dd-say {{font-size: var(--block-title); font-weight: 600; line-height: 1.4;}} .dd .dd-sub {{margin-top: .3rem; color: {c["muted"]};}}
.dd .dd-watch::before {{content: ""; display: inline-block; width: .6rem; height: .6rem; margin-right: .5rem; border-radius: 50%; background: {c["watch_mark"]};}}
.dd .dd-two {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 0 3rem; margin-top: 1.4rem;}}
.dd h4 {{padding-bottom: .4rem; border-bottom: 1px solid {c["line"]}; font-size: var(--text); font-weight: 600; letter-spacing: 0; line-height: 1.5;}} .dd ul + h4 {{margin-top: 1.2rem;}} .dd ul {{margin-top: .45rem;}}
.dd li {{display: grid; grid-template-columns: 14.6rem minmax(0, 1fr); gap: .7rem; align-items: center; min-height: 2.05rem; margin: 0; padding: 0;}} .dd li > span {{color: {c["muted"]}; line-height: 1.3;}}
.dd li > div {{display: flex; align-items: center; gap: .6rem;}} .dd li i {{flex: none; min-width: 2px; height: 1.05rem; border-radius: 0 4px 4px 0; background: {c["mark"]};}} .dd .dd-has i {{background: {c["bars"]};}}
.dd li b {{font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap;}} .dd .dd-down {{color: #cf2b2b;}} .dd .dd-later {{margin-top: .4rem; color: {c["muted"]};}}
.dd .dd-note {{margin-top: 1.2rem; padding: .8rem 1rem; border-radius: 12px; background: {c["tint"]};}} .dd .dd-note p + p {{margin-top: .5rem;}} .dd b {{font-weight: 600;}}
.dd .dd-first {{margin-top: .7rem;}} .dd .dd-split {{margin-top: .9rem;}} .dd .dd-split p {{margin-bottom: .3rem; color: {c["muted"]};}} .dd .dd-split b {{color: {c["ink"]};}} .dd .dd-split > div {{display: flex; gap: 2px; height: 1.9rem;}}
.dd .dd-split i {{display: flex; align-items: center; box-sizing: border-box; padding: 0 .6rem; overflow: hidden; font-size: var(--small); font-style: normal; font-weight: 600; white-space: nowrap; background: {c["bars"]}; color: {c["ink"]}; border-radius: 0 4px 4px 0;}}
.dd .dd-split i:first-child {{background: {c["mark"]}; color: {c["surface"]}; border-radius: 4px 0 0 4px;}} .dd .dd-means {{margin-top: 1rem;}} .dd .dd-small {{margin-top: 1rem; font-size: var(--small); color: {c["muted"]};}} .dd a {{color: {c["link"]}; text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 640px) {{.dd .dd-two {{grid-template-columns: minmax(0, 1fr); gap: 1.4rem;}} .dd li {{grid-template-columns: 8.2rem minmax(0, 1fr); gap: .6rem; min-height: 2.3rem; padding: .2rem 0;}}}}
</style><div class="dd"><p class="dd-say">{html.escape(headline(page))}</p>{f'<p class="dd-sub{" dd-watch" if watch else ""}">{html.escape(about)}</p>' if about else ""}
<div class="dd-two"><div><h4>Money It Has</h4>{_bars(has, most, "dd-has")}<h4>Debt That Comes Due</h4>{_bars(due, most, "dd-due")}{f'<p class="dd-later">{html.escape(later)}</p>' if later else ""}{notes}</div>
<div><h4>What Companies Usually Did</h4><p class="dd-first"><b>Most borrowed again, even those with enough cash.</b></p>
<div class="co-rest"><p>Of 100 yearly reports with debt due within a year:</p>{"".join(groups if page.short is not False else groups[::-1])}
<p class="dd-means">So the question is less “does it have the cash?” and more “will lenders lend again, and at what interest?” Having more due than cash is common: {rules.COMMON} reports showed it.</p>
<p class="dd-small">Borrowed again: a year later, total debt had not fallen by what was due, so new debt replaced at least part of it. Our count of {rules.REPORTS:,} yearly reports filed from 2016 to 2024, without banks
and other lenders. It is no forecast for {html.escape(name)}.</p></div>{stock_lines.more("Show the Count")}</div></div>
<p class="dd-small">{_source(page)}</p></div>""")
