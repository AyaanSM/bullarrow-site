"""One company's risk report on Risk Monitor: which of four groups it is in, what happened to the companies in it, and the
cash, debt and past warnings behind that. Only drawing happens here. company_risk.py has the rules and docs/company-risk.md the limits."""

import html
import json
import re
from pathlib import Path

import pandas as pd

import company_risk as risk
import warning_odds as odds

FILE = Path(__file__).resolve().parent / ".cache" / "company_risk.json"  # private: see build_company_risk.py
NEWEST, CHECKS = (Path(__file__).resolve().parent / "data" / name for name in ("warnings.csv", "warning_checks.csv"))
RED = "#cf2b2b"
LIKE_IT = {0: "without a serious warning or lost cash", 1: "that lost cash, or whose reports were late or wrong", 2: "that lost cash and whose reports were late or wrong", 3: "that broke debt terms or became too small for their exchange"}
MONEY_NAMES = {"debt": "Broke the terms of its debt", "listing_price": "Too small for its exchange", "layoffs": "Large job cuts or closures", "writedown": "Wrote down what it owns"}
ACCOUNT_NAMES = {"accounts": "Said past accounts were wrong", "auditor_left": "Auditor walked away", "auditor_changed": "Replaced its auditor", "late": "Report was late", "listing_late": "Exchange warned about a late report"}
FILING = "https://www.sec.gov/Archives/edgar/data/{}/{}/"


def load():
    """(what was counted for each group, how many companies that were, {ticker: record}, today), or None without the file.

    The file is made now and then. Warnings filed after that come from the list of the newest ones, which is made every trading evening.
    """
    if not FILE.exists():
        return None
    saved = json.loads(FILE.read_text())
    records = saved["companies"]
    for row in pd.read_csv(NEWEST, dtype=str).sort_values("filed").itertuples():
        if row.ticker in records and row.filed > saved["day"] and all([row.filed, row.sign] != event[:2] for event in records[row.ticker]["events"]):
            records[row.ticker]["events"].append([row.filed, row.sign, row.url])
    for row in pd.read_csv(CHECKS, dtype=str, keep_default_na=False).itertuples():  # it names a bankruptcy without its day
        if row.note == "bankruptcy" and row.ticker in records and all(event[2] != row.url for event in records[row.ticker]["events"]):
            records[row.ticker]["events"].append(["", risk.BANKRUPT, row.url])
    return {row[0]: risk.Group(*row) for row in saved["counted"]}, saved["companiesCounted"], records, f"{pd.Timestamp.today():%Y-%m-%d}"


def money(value):
    size = abs(value)
    for unit, name in ((1e9, "B"), (1e6, "M")):
        if size >= unit * .9995:
            return f"${size / unit:.{1 if size < unit * 99.95 else 0}f}{name}"
    return f"${size / 1e3:.0f}K" if size else "$0"


def day_of(day, year=True):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}" if year else f"{day:%b} {day.day}"


def linked(url, text):
    return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{text}</a>'


def filing(record, report, text):
    known = isinstance(report, str) and report  # a few figures came without the number of their report
    return linked(FILING.format(record["cik"], report.replace("-", "")), text) if known else text


def in_100(rate):
    return f"{rate * 100:.0f} in 100" if rate * 100 >= .95 else "Under 1 in 100"


def styles(c):
    return f"""<style>
.cr {{line-height: 1.5; padding-top: .3rem;}} .cr p, .cr h3, .cr h4 {{margin: 0; padding: 0;}} .cr a {{color: {c["link"]}; text-decoration: underline;}}
.cr h3 {{font-size: var(--block-title); font-weight: 600; line-height: 1.35;}} .cr h4 {{font-size: var(--text); font-weight: 600; line-height: 1.4;}} .cr small, .cr .cr-calm {{color: {c["muted"]}; font-size: var(--small);}}
.cr ul {{margin: 0; padding: 0; list-style: none;}} .cr-cash {{border-top: 1px solid {c["line"]}; margin-top: .5rem !important; padding-top: .55rem !important;}} .cr-top li {{margin: 0; padding: .15rem 0;}} .cr-top a {{white-space: nowrap;}} .cr details ul {{padding-left: 1.2rem; list-style: disc;}} .cr-top {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 3.5rem; align-items: start; padding: .9rem 0 1.3rem;}}
.cr-top h3 a, .cr-top h3 {{color: {c["ink"]}; text-decoration: none;}} .cr-big {{font-size: var(--number); font-weight: 700; line-height: 1.25; margin: .2rem 0 .45rem !important;}} .cr-big.bad {{color: {RED};}}
.cr-like {{display: grid; gap: .45rem; margin-top: .5rem;}} .cr-like div {{display: grid; grid-template-columns: 14.4rem minmax(0, 1fr) 7.2rem; gap: .8rem; align-items: center; color: {c["muted"]};}} .cr-like div.own {{color: {c["ink"]}; font-weight: 600;}}
.cr-like b {{font-weight: inherit; text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap;}} .cr-like i {{display: block; height: 10px; border-radius: 3px; background: {c["muted"]}; opacity: .45;}} .cr-like .own i {{background: {RED}; opacity: 1;}} .cr-like .calm i {{background: {c["up"]};}}
.cr-parts {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0 3.5rem;}} .cr-parts > section {{border-top: 1px solid {c["line"]}; padding: 1rem 0 1.2rem;}}
.cr-bars {{display: flex; gap: .7rem; height: 8.6rem; margin-top: .8rem;}} .cr-bars > div {{flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; text-align: center; font-size: var(--small); font-variant-numeric: tabular-nums;}}
.cr-bars span {{flex: 1; position: relative; display: block;}} .cr-bars i {{position: absolute; left: 12%; right: 12%; border-radius: 3px;}} .cr-bars em {{position: absolute; left: -12%; right: -12%; font-style: normal; line-height: 1.2; white-space: nowrap;}}
.cr-bars small {{white-space: nowrap; border-top: 1px solid {c["line"]}; padding-top: .25rem; margin-bottom: .45rem;}} .cr-bars u {{position: absolute; left: -.35rem; right: -.35rem; border-top: 1px solid {c["line"]};}} .cr-bars .both small {{border-top: 0;}} .cr-bars .own {{border-right: 1px solid {c["line"]}; padding-right: .7rem;}}
.cr table {{width: 100%; border-collapse: collapse; margin-top: .5rem;}} .cr td {{padding: .45rem 0; border-top: 1px solid {c["line"]}; vertical-align: top;}} .cr tr:first-child td {{border-top: 0;}} .cr td + td {{text-align: right; white-space: nowrap; padding-left: 1rem; font-variant-numeric: tabular-nums;}}
.cr-past .cr-parts > section {{border-top: 0; padding: .6rem 0;}} .cr details {{border-top: 1px solid {c["line"]}; padding: .8rem 0 .2rem;}} .cr summary {{cursor: pointer; font-weight: 600; min-height: 1.6rem;}} .cr details li {{margin: .2rem 0;}}
.cr-list table {{width: 100%; border-collapse: collapse;}} .cr-list th {{font-size: var(--small); font-weight: 500; color: {c["muted"]}; text-align: left; padding: .3rem .8rem .5rem 0;}} .cr-list td {{border-top: 1px solid {c["line"]}; padding: .6rem .8rem .6rem 0;}} .cr-list a {{color: {c["link"]};}} .cr-list td:first-child a {{font-weight: 600; text-decoration: none;}}
.cr-list :is(th, td) + :is(th, td) {{border-left: 1px solid {c["line"]}; padding-left: .8rem;}} .cr-list :is(th, td):last-child {{text-align: right; padding-right: 0; font-variant-numeric: tabular-nums; white-space: nowrap;}} .cr-list td:nth-child(3) {{white-space: nowrap;}}
@media (max-width: 640px) {{.cr-list thead {{display: none;}} .cr-list tr {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 .8rem; border-top: 1px solid {c["line"]}; padding: .6rem 0;}} .cr-list td, .cr-list td + td {{border: 0; padding: 0;}} .cr-list td:nth-child(4) {{grid-area: 2 / 2; color: {c["muted"]};}} .cr-list td:nth-child(2) {{grid-area: 2 / 1; color: {c["muted"]};}} .cr-list td:nth-child(3) {{grid-area: 1 / 2; text-align: right;}} .cr-bars em {{letter-spacing: -.045em;}} .cr-bars {{gap: .45rem;}}}}
@media (max-width: 900px) {{.cr-top, .cr-parts {{grid-template-columns: minmax(0, 1fr);}} .cr-like div {{grid-template-columns: 9.6rem minmax(0, 1fr) 7.3rem; gap: .6rem; line-height: 1.3;}} .cr summary {{min-height: 2.75rem; line-height: 2.75rem;}} .cr td a {{display: inline-block;}}}}
@supports selector(::details-content) {{@media (min-width: 901px) {{.cr details.cr-figures {{border-top: 0; padding: 0;}} .cr-figures > summary {{display: none;}} .cr-figures::details-content {{content-visibility: visible; block-size: auto;}}}}}}
@media (max-width: 900px) {{.cr-figures .cr-parts > section:first-child {{border-top: 0;}}}}
</style>"""


def bars(columns, tall=100):
    """Columns over and under one line: [(label, value, color, css class)]. value None is written as unknown."""
    known = [value for _, value, _, _ in columns if value is not None]
    top, low = max([0, *known]), min([0, *known])
    span, room = (top - low) or 1, .16  # room for the figure over and under the columns
    part = (1 - room * (2 if top > 0 and low < 0 else 1)) * tall
    over = room * tall if top > 0 or low == 0 else 0
    zero = over + top / span * part
    drawn = ""
    for label, value, color, kind in columns:
        if value is None:
            inside = f'<em style="top: {zero - 16:.1f}%">n/a</em>'
        else:
            size = max(abs(value) / span * part, .8)
            place = f"top: {zero - size:.1f}%" if value >= 0 else f"top: {zero:.1f}%"
            text = f"bottom: {100 - zero + size:.1f}%" if value >= 0 else f"top: {zero + size:.1f}%"
            inside = f'<i style="{place}; height: {size:.1f}%; background: {color}"></i><em style="{text}; padding: 2px 0">{"-" if value < 0 else ""}{money(value)}</em>'
        line = f'<u style="top: {zero:.1f}%"></u>' if low < 0 else ""
        drawn += f'<div class="{kind}{" both" if low < 0 else ""}"><span>{line}{inside}</span><small>{label}</small></div>'
    return f'<div class="cr-bars">{drawn}</div>'


def like_it(counted, own, name):
    """Two bars: companies like this one, and beside them the safest group, or the riskiest for a company in the safest."""
    other = 0 if own else 3
    most = max(counted[own].rate, counted[other].rate)
    rows = [("own" if own else "own calm", f"Like {re.sub('<[^>]+>', '', name)}", counted[own]), ("", "Without a warning or lost cash" if own else "Broke debt terms or too small", counted[other])]
    return '<div class="cr-like">' + "".join(f'<div class="{kind}"><span>{text}</span><i style="width: {group.rate / most * 100:.0f}%"></i><b>{in_100(group.rate)}</b></div>' for kind, text, group in rows) + "</div>"


def like_this(group):
    ends = f"{group.rate * 100:.0f} went bankrupt within two years. {100 - round(group.rate * 100)} did not." if group.rate * 100 >= .95 else "fewer than 1 went bankrupt within two years."
    return f"Of 100 companies {LIKE_IT[group.number]}, {ends}"


def cash_html(record, c):
    if not record["cash"]:
        return "<h4>Cash From the Business</h4><p class='cr-calm'>We have no yearly figure that is surely its own.</p>"
    lost = sum(value < 0 for _, value in record["cash"])
    years = len(record["cash"])
    said = f"It lost cash in {'each' if lost == years else lost} of the last {years} fiscal years." if lost else f"It brought in cash in each of the last {years} fiscal years."
    source = filing(record, record["report"], f"yearly report for {day_of(record['cash'][-1][0])}")
    return f'<h4>Cash From the Business</h4><p>{said}</p>{bars([(day[:4], value, RED if value < 0 else c["up"], "") for day, value in record["cash"]])}<p class="cr-calm">Before spending on equipment. From its {source}.</p>'


def debt_html(record, today, c):
    due = record["due"]
    title = "<h4>Debt That Comes Due</h4>"
    if not due or (pd.Timestamp(today) - pd.Timestamp(due["end"])).days > risk.OLD:
        return title + "<p class='cr-calm'>Its reports don't give this in a form we can read. That doesn't mean it has no debt.</p>"
    soon = risk.due_soon(record, today)
    parts = [value for value in (*due["years"], due["later"]) if value is not None]
    whole = "" if len(parts) < 6 or due["cash"] is None else f" In all {money(sum(parts))} comes due, against {money(due['cash'])} of cash and short-term investments."
    said = "" if soon is None else ("No long-term debt was" if not soon[0] else f"{money(soon[0])} was") + " due within a year." + (whole or f" It had {money(soon[1])} of cash and short-term investments.")
    columns = [("Cash", due["cash"], c["mark"], "own")] + [(f"{pd.Timestamp(due['end']).year + n}", value, "#6f7f8f", "") for n, value in enumerate(due["years"], 1)] + [("Later", due["later"], "#6f7f8f", "")]
    return f'{title}<p>{said}</p>{bars(columns)}<p class="cr-calm">From its {filing(record, due["report"], "report for " + day_of(due["end"]))}. Short loans and leases can be missing.{" n/a: not given." if None in [*due["years"], due["later"], due["cash"]] else ""}</p>'


def past_html(title, names, record, none):
    rows = ""
    for sign, name in names.items():
        own = [event for event in record["events"] if event[1] == sign]
        if own:
            rows += f'<tr><td>{name}</td><td>{f"{len(own)} times, last " if len(own) > 1 else ""}{linked(own[-1][2], day_of(own[-1][0]))}</td></tr>'
    return f"<h4>{title}</h4>" + (f"<table>{rows}</table>" if rows else f"<p>{none}</p>")


def report_html(ticker, name, loaded, c):
    """The whole report. name may hold HTML."""
    counted, companies, records, today = loaded
    record = records[ticker]
    own, (kinds, lost) = risk.group_of(record, today), risk.signs_of(record, today)
    warned = None if kinds is None else bool(kinds)
    serious = [event for event in record["events"] if event[1] in risk.SERIOUS and pd.Timestamp(event[0]) > pd.Timestamp(today) - pd.DateOffset(years=1)]
    last = {sign: (filed, url) for filed, sign, url in serious}
    head = f'<div class="cr-big{" bad" if last else ""}">{f"{len(last)} Serious Warning{"s" if len(last) > 1 else ""}" if last else "No Serious Warning" if warned is False else "Not Fully Checked"}</div>'
    broke = [event for event in record["events"] if event[1] == risk.BANKRUPT]
    if own is None:
        why = f"It reported a bankruptcy {'on ' + linked(broke[-1][2], day_of(broke[-1][0])) if broke[-1][0] else linked(broke[-1][2], 'lately')}, so it can't be compared with companies that never did." if broke else \
              "Banks and other lenders borrow and lend for a living, so their cash and debt can't be read like those of other companies. Their warnings can." if record["lender"] else "We have no recent yearly report that is surely its own, for example because it came to the stock market through a cash shell." if warned is not None else "We don't have its warnings since 2016, so we can't compare it."
        like = f"<div><h4>Not Compared With Others</h4><p>{why}</p></div>"
    else:
        group = counted[own]
        like = f"<div><h4>What Happened to Companies Like It</h4><p>{like_this(group)}</p>{like_it(counted, own, name)}</div>"
    facts = [f"{odds.SIGNS[sign].name}, {linked(url, day_of(filed))}" for sign, (filed, url) in sorted(last.items(), key=lambda one: one[1], reverse=True)] or ["None in its SEC filings of the past 12 months"]
    cash = "" if lost is None else f'<p class="cr-cash">{"Lost" if lost else "Brought in"} {money(record["cash"][-1][1])} of cash in the year to {day_of(record["cash"][-1][0])}</p>'
    top = f'<div><h3>{name}</h3>{head}<ul>{"".join(f"<li>{fact}</li>" for fact in facts)}</ul>{cash}</div>{like}'
    since = "" if record["checked"] else "<p class='cr-calm'>For this company we have only the past four months.</p>"
    figures = "" if record["lender"] else f'<details class="cr-figures"><summary>Cash and Debt, Year by Year</summary><div class="cr-parts"><section>{cash_html(record, c)}</section><section>{debt_html(record, today, c)}</section></div></details>'
    past = (f"<section>{past_html('About Money', MONEY_NAMES, record, 'None that we found.')}{since}</section>"
            f"<section>{past_html('About Its Accounts', ACCOUNT_NAMES, record, 'None that we found.')}{since}</section>")
    warnings = sum(event[1] != risk.BANKRUPT for event in record["events"])
    before = f'<details class="cr-past"><summary>{f"All {warnings}" if last else f"{warnings} Older or Minor"} Warnings Since 2016</summary><div class="cr-parts">{past}</div></details>' if warnings > 1 else f'<div class="cr-parts">{past}</div>' if warnings else ""
    how = (f"<details><summary>How It Was Counted</summary><ul><li>{sum(group.reports for group in counted.values()):,} cases from {companies:,} US companies with at least $50 million of assets, 2017 to 2024. Banks and other lenders are left out.</li>"
           f"<li>In the highest group {counted[3].bankrupt:,} of {counted[3].reports:,} cases ended in bankruptcy. The two years start on the day of the warning, or on January 1 for companies without one.</li>"
           "<li>Too small means that the share price or value is too low for the exchange. Companies with that warning and those that broke debt terms are one group, so its rate lies between the two that this page gives for them.</li>"
           "<li>Late or wrong reports means a late report, past accounts that can't be relied on, or an auditor that walked away.</li>"
           "<li>Of the four groups we counted, " + "; ".join(f"companies {LIKE_IT[number]}: {in_100(group.rate)}" for number, group in sorted(counted.items())) + ".</li>"
           "<li>A company stays in its group for 12 months after a warning, even if it has solved the problem since. One that was bought or closed counts as not bankrupt.</li>"
           "<li>We first counted warnings and lost cash as two equal signs. The results showed that an exchange or debt warning weighs far more, so we changed the groups after seeing them. Debt that comes due moves no company to another group.</li></ul></details>")
    return f'<div class="cr" data-ticker="{html.escape(ticker, quote=True)}"><div class="cr-top">{top}</div>{figures}{before}{how}<p class="cr-calm">What happened to other companies, not what this one will do. Not advice.</p></div>'


def both_html(loaded, stocks, linked_name, first, last):
    """The companies in the highest group today, the largest first: a table of rows first to last."""
    _, _, records, today = loaded
    rows, size = "", stocks.set_index("ticker")["marketCap"]
    for ticker in both(loaded, stocks)[first:last]:
        record = records[ticker]
        filed, sign, url = next(event for event in reversed(record["events"]) if event[1] in risk.HARDEST)
        rows += f'<tr><td>{linked_name(ticker)}</td><td>{html.escape(odds.SIGNS[sign].name)}</td><td>{linked(url, day_of(filed))}</td><td>{money(size[ticker]) if size[ticker] == size[ticker] else "n/a"}</td></tr>'
    return f'<div class="cr-list"><table><thead><tr><th>Company</th><th>Warning</th><th>Filed</th><th>Market Value</th></tr></thead><tbody>{rows}</tbody></table></div>'


def both(loaded, stocks):
    _, _, records, today = loaded
    size = stocks.set_index("ticker")["marketCap"]
    return sorted((ticker for ticker, record in records.items() if ticker in size.index and risk.group_of(record, today) == 3), key=lambda ticker: -(size[ticker] if size[ticker] == size[ticker] else 0))
