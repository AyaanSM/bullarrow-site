"""The one-page report of a US company with filed figures: up to 17 years on one sheet, with what they mean.

one_page_report.py puts the sheet into its button and draws the reports of all others. company_years.py works the figures out, and
visitor_tools/report.css has the look. Every sentence comes from fixed rules. It holds no rating, no target and nothing to buy or sell.
Where a figure is missing, its line is left out, and a concern is never left out to make room for something good.
"""

import html

import numpy as np
import pandas as pd

import answers
import basket_view
import case_view
import company_risk as risk
import company_risk_view
import company_words
import company_years as years
import countries
import fall_odds
import filed_history as history
import forensic_view
import home_stories
import stock_case as case
import stock_check
import stock_facts as facts
import statement_sheets as statements
import tool_data as data
from company_years import BANK, LANDLORD, NORMAL

NONE, UNKNOWN = "none", "–"
WIDE, TALL = 630, 93  # of the chart
QUARTERS = 4  # years of them
MOST_SOLD, MOST_KNOWN = 5, 3  # lines of what it sells and of Good to Know
KNOWN = 1 / 3  # of the years that a line has to have a figure for
FAR = 1.25  # times the usual P/E
UNUSUAL, UNUSUAL_YEARS = 1.8, 3  # times the middle profit of the years before
SAME_PROFIT = 0.1  # how far our own P/E may be from the one on the page
WARNED = {"debt": "It broke the terms of its debt", "listing_price": "It got too small for its exchange", "listing_late": "Its exchange warned it about a late report", "late": "A report was late",
          "accounts": "Its past accounts can't be relied on", "auditor_left": "Its auditor walked away"}
AFTER_INSIDERS = {"Selling": ("sold", 38), "Both": ("sold", 38), "Buying": ("bought", 37)}  # in 100 that beat the S&P 500 a year later, see docs/insider-years.md

TRADES = {"Oil & Gas E&P": "oil and gas production", "Oil & Gas Midstream": "oil and gas pipelines and storage", "Real Estate - Development": "real estate development", "Real Estate - Diversified": "real estate of several kinds",
          "Drug Manufacturers - Specialty & Generic": "specialty and generic drugs", "Drug Manufacturers - General": "drugs", "Shell Companies": "companies made to buy another business", "Specialty Business Services": "services for businesses"}

write = html.escape


# ---------------------------------------------------------------- figures in the table


def _cell(value, digits, before="", zero="0"):
    if not np.isfinite(value):
        return UNKNOWN
    text = f"{abs(value):,.{digits}f}"
    return zero if not value else f"{'−' if value < 0 and text.strip('0.,') else ''}{before}{text}"


def _short(value):
    """A price from before many shares were put together into one can run into millions."""
    for size, letter in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= size * (99.95 if letter == "K" else 1):
            return f"{'−' if value < 0 else ''}{abs(value) / size:,.0f}{letter}"
    return ""


def _share(value):
    return UNKNOWN if not np.isfinite(value) else f"{'−' if value <= -.005 else ''}{abs(value) * 100:,.0f}%" if abs(value) < 9.995 else ">999%" if value > 0 else UNKNOWN


def _each(value):
    return _short(value) or _cell(value, 0 if abs(value) >= 1000 else 1 if abs(value) >= 100 else 2)


def _price(value):
    return f"${short}" if (short := _short(value)) else _cell(value, 0 if value >= 10 else 2, "$")


def _pe(value, eps):
    return "loss" if eps <= 0 else UNKNOWN if not np.isfinite(value) else ">300" if value > years.HIGH_PE else f"{value:.0f}" if value >= 9.95 else f"{value:.1f}"


def _unit(values):
    """(the size that a line's amounts are divided by, its name)"""
    most = values.abs().max()
    return (1e9, "Billions") if most >= 9.9995e9 else (1e6, "Millions")


def _amounts(values, size, zero="0", like=None):
    """like has the figures of the same line, which all get two places after the point where they are small."""
    out, small = [], (values if like is None else like).abs().max() < 9.95 * size
    for value in values:
        part = value / size
        text = _cell(part, 2 if small else 0 if abs(part) >= 99.95 or size == 1e6 and abs(part) >= 9.95 else 1, zero=zero) if value or not np.isfinite(value) else zero
        out.append({"0.00": "<0.01", "0.0": "<0.1"}.get(text, text))
    return out


def _size_of(rows):
    """One unit for all amounts of a company: billions where its sales are above ten of them, or its assets above a hundred."""
    return _unit(pd.concat([rows["sales"], rows["netIncome"], rows["assets"] / 10]))


def _lines(rows, kind, ahead, price):
    """[(its look, its name, the figures, the one for the coming year)], where a line without figures is a title."""
    size, unit = _size_of(rows)
    out = []

    def add(name, values, texts, strong=False, coming=""):
        values = values.astype(float)
        if len(values.dropna()) >= KNOWN * len(values) and values.tail(3).notna().any():
            out.append(("strong" if strong else "", name, texts, coming))

    def amounts(name, column, strong=False, coming="", zero="0"):
        values = rows[column]
        add(name, values, _amounts(values, size, zero), strong, coming)

    def shares(name, column, strong=False):
        add(name, rows[column], [_share(value) for value in rows[column]], strong)

    def each(name, column, strong=False, coming="", zero="0"):
        add(name, rows[column], [zero if value == 0 else _each(value) for value in rows[column]], strong, coming)

    out.append(("part", "For One Share", None, ""))
    add("Share Price, Year End", rows["price"], [_price(value) for value in rows["price"]], True)
    if kind == LANDLORD:
        add("Dividend Yield, Year End", rows["yield"], [NONE if value == 0 else f"{value:.1%}" if np.isfinite(value) else UNKNOWN for value in rows["yield"]])
    elif rows["eps"].notna().any():
        add("P/E, Year End", rows["pe"].fillna(0), [_pe(value, eps) if np.isfinite(eps) else UNKNOWN for value, eps in zip(rows["pe"], rows["eps"])], coming=ahead.get("pe", ""))
    each("Profit", "eps", True, ahead.get("eps", ""))
    each(*{NORMAL: ("Free Cash Flow", "freeCashShare"), LANDLORD: ("Cash From the Business", "cashShare")}.get(kind, ("Book Value", "book")))
    each("Dividends", "dividend", zero=NONE)
    counted = rows["counted"]
    size_of, called = (1e9, "Billions") if counted.min() >= 2e9 else (1e6, "Millions")
    if not counted.min() < 5e4:  # after many shares were put together into one, the old numbers are next to nothing
        add(f"Shares, {called}", counted, [_cell(value / size_of, 0 if value / size_of >= 99.95 else 1) for value in counted])
    if len(out) == 1:
        out = []
    out.append(("part", f"The Company, {unit} of Dollars", None, ""))
    amounts("Sales", "sales", True, ahead.get("sales", ""))
    shares(*(("Operating Margin", "operatingMargin") if kind == NORMAL and rows["operatingMargin"].notna().any() else ("Net Margin", "netMargin")))
    amounts("Net Profit", "netIncome", True)
    shares("Return on Equity", "onEquity")
    if kind == NORMAL:
        shares("Return on Capital", "onCapital")
        amounts("Spent on Equipment", "capitalSpending")
    if kind == BANK:
        amounts("Customer Deposits", "deposits")
    if kind != NORMAL:
        amounts("Total Assets", "assets")
        shares("Equity, Share of Assets", "cushion")
    if rows["given"].gt(0).any():
        amounts("Paid to Shareholders" if rows["buybacks"].notna().any() else "Dividends Paid", "given", zero=NONE)
    if kind == NORMAL:
        amounts("Cash and Investments", "liquid")
    amounts("Borrowings", "debt", zero=NONE)
    return out


def _table(rows, lines, coming):
    month = {(end - pd.Timedelta(days=5)).month for end in rows["end"]}
    first = f"Year to {(rows['end'].iloc[-1] - pd.Timedelta(days=5)):%B}" if len(month) == 1 else "Fiscal Year"
    head = f"<tr><th>{first}</th>" + "".join(f"<td>{years.named(end)}</td>" for end in rows["end"]) + f"<td class=ahead>{coming}</td></tr>"
    body = ""
    for look, name, texts, ahead in lines:
        if texts is None:
            body += f'<tr class="part"><th>{name}</th><td colspan="{len(rows) + 1}"></td></tr>'
        else:
            body += f"<tr{' class=strong' if look else ''}><th>{name}</th>" + "".join(f"<td{' class=loss' if text.startswith('−') or text == 'loss' else ''}>{text}</td>" for text in texts) + f"<td class=\"ahead{' loss' if ahead.startswith('−') else ''}\">{ahead}</td></tr>"
    return f'<div class="rp-swipe"><table class="rp-years"><thead>{head}</thead><tbody>{body}</tbody></table></div>'


def _drawn(rows, price, usual):
    """The chart over the table, with the same columns."""
    found = years.chart(rows, price.months, usual, len(rows) + 1, WIDE, TALL) if price is not None else None
    if found is None:
        return ""
    axis = "".join(f'<span style="top: {down:.1%}">{_price(value) if value >= 1e5 else f"${value:,.0f}" if value >= 1 else f"${value:.2g}"}</span>' for down, value in found.marks)
    every = max(round((len(rows) + 1) / 5), 1)
    when = "".join(f'<span style="left: {(at + .5) / (len(rows) + 1):.1%}">{years.named(end)}</span>' for at, end in enumerate(rows["end"]) if (len(rows) - 1 - at) % every == 0)
    line = f'<path class="line" d="{found.line}"/>' if found.line else ""
    legend = f'<span><i></i>What it would be at {usual:.0f} times profit, its usual since {_since(rows)}</span>' if found.line else ""
    return (f'<div class="rp-legend"><h2>{len(rows)} Years on One Page</h2><span><em></em><em></em>Share price, each month</span>{legend}</div>'
            f'<div class="rp-chart"><div class="rp-axis">{axis}</div><svg viewBox="0 0 {WIDE} {TALL}" preserveAspectRatio="none" role="img" aria-label="Its share price in each month"><path class="band" d="{found.bands}"/><path class="grid" d="{found.lines}"/>'
            f'{line}<path class="up" d="{found.rises}"/><path class="down" d="{found.falls}"/></svg><div class="rp-when">{when}</div></div>')


def _since(rows):
    return years.named(rows.loc[rows["pe"].notna(), "end"].iloc[0])


# ---------------------------------------------------------------- the question on top


def _dollars(value):
    return f"${value:.0f}" if value >= 9.95 else f"${value:.1f}"


def _times(now, before):
    """How far something moved, in words after "is" or "was"."""
    ratio = now / before
    return f"{ratio:.0f} times" if ratio >= 9.95 else f"{ratio:.1f} times" if ratio >= 2 else f"{case.percent(abs(ratio - 1))} {'above' if ratio >= 1 else 'below'}" if abs(ratio - 1) >= .005 else "about"


def _day(day, year=True):
    day = pd.Timestamp(day)
    return f"{day:%B} {day.day}, {day.year}" if year else f"{day:%B} {day.day}"


def _in_trouble(name, record, loaded):
    """For a company in the group with the most bankruptcies."""
    counted, _, _, today = loaded
    if record is None or risk.group_of(record, today) != 3:
        return None
    since = pd.Timestamp(today) - pd.DateOffset(years=1)
    filed, sign, _ = next(event for event in reversed(record["events"]) if event[1] in risk.HARDEST and pd.Timestamp(event[0]) > since)
    rate = round(counted[3].rate * 100)
    told = {"debt": "missed a payment or broke another term of its debt", "listing_price": "is too small for its stock exchange, by its share price, value or equity"}[sign]
    return (f"Can {name} get through this? It told the SEC that it {told}.",
            f"The filing is from {_day(filed)}. Of 100 US companies with a warning about their debt or their size on the exchange, {rate} went bankrupt within two years and {100 - rate} did not. A company can solve such a problem, and this page may not show it yet.")


def _losing(name, rows, latest, ready, row):
    """For a company that lost money over the past twelve months."""
    if latest is None or not latest["netIncome"] < 0:
        return None
    span = f"the 12 months to {latest['end'] - pd.Timedelta(days=5):%B %Y}"
    made = rows["netIncome"].dropna().tail(10)
    lost = int((made < 0).sum())
    before = "This comes after profits in all of its last {} fiscal years.".format(len(made)) if not lost else f"It lost money in {'each' if lost == len(made) else lost} of its last {len(made)} fiscal years." if len(made) > 1 else ""
    cash = next((one for one in ready if one.key == "cash"), None)
    paced = cash is not None and "at the pace" in cash.short
    title = f"How long can {name} keep losing money?" if paced else f"Is {name} making money? No."
    then = f" Its cash lasts {cash.short[0].lower() + cash.short[1:]} {cash.text}" if paced else f" {cash.text}" if cash is not None and len(cash.text) < 200 else ""
    return f"{title} It lost {answers._money(latest['netIncome'])} in {span}.", f"{before}{then}"


def _expensive(name, rows, now, usual, latest):
    """What buyers pay for a dollar of its profit, against what they used to pay. After an unusual year that says little, so it is told."""
    if not np.isfinite(usual) or not now > 0:
        return None
    since, ratio = _since(rows), now / usual
    against = f"{'twice' if 1.95 <= ratio < 2.05 else f'{ratio:.1f} times'} the usual since {since}" if ratio >= FAR else f"about the usual since {since}" if ratio > 1 / FAR else f"less than the {_dollars(usual)} that was usual since {since}"
    known = rows[rows["pe"].le(years.HIGH_PE)]
    title = f"Is {name} {'cheap' if ratio <= 1 / FAR else 'expensive'}? Buyers pay {_dollars(now)} for $1 of yearly profit, {against}."
    text = f"At its past year ends they paid {_dollars(known['pe'].min())} to {_dollars(known['pe'].max())}."
    before = rows["netIncome"].iloc[-1 - UNUSUAL_YEARS - (latest["end"] <= rows["end"].iloc[-1]) + 1:].iloc[:UNUSUAL_YEARS].median()
    jump = latest["netIncome"] / before if before > 0 else np.nan
    if ratio <= 1 / FAR and (jump >= UNUSUAL or before <= 0) or ratio >= FAR and jump <= 1 / UNUSUAL:
        high = ratio <= 1 / FAR
        told = f"{jump:.1f} times" if jump >= 1 else _share(jump) + " of"
        return title, (f"{text} But its profit of the past 12 months, {answers._money(latest['netIncome'])}, is {told} that of a usual year lately. " if before > 0 else f"{text} But it mostly lost money in the {answers._count(UNUSUAL_YEARS)} years before. ") + (
            "A one-off gain makes a stock look cheap for a year, so check whether this profit can last." if high else "A weak year or a one-off cost makes a stock look expensive, so look at the years before too.")
    early = known[known["same"].fillna(True).astype(bool) & known["away"].eq(1)]
    early = early[(rows["end"].iloc[-1] - early["end"]).dt.days.between(1800, 3700)]
    if len(early) and rows["price"].iloc[-1] > 0:
        first, last = early.iloc[0], rows.iloc[-1]
        prices, profits = last["price"] / first["price"], last["eps"] / first["eps"]
        when = f"{first['end'] - pd.Timedelta(days=5):%B %Y}"
        text += f" From {when} to {last['end'] - pd.Timedelta(days=5):%B %Y} the share price {_moved(prices)} and profit per share {_moved(profits)}."
        text += " So the P/E rose only because profit fell more than the price." if prices / profits >= 1.15 and profits < 1 and prices < 1 else " So the P/E rose, which usually means that buyers count on more growth." if prices / profits >= 1.15 else " So the P/E fell, which usually means that buyers count on less growth or trust the profit less." if prices / profits <= 1 / 1.15 else " So the price followed the profit."
    return title, f"{text} It doesn’t say what the price will do next."


def _moved(ratio):
    return f"grew to {ratio:.0f} times" if ratio >= 9.95 else f"grew to {ratio:.1f} times" if ratio >= 2 else "hardly changed" if abs(ratio - 1) < .02 else f"{'rose' if ratio > 1 else 'fell'} {case.percent(abs(ratio - 1))}"


def _rent(name, rows, row):
    """A landlord is bought for its dividend."""
    rows = rows.assign(dividend=rows["dividend"] / rows["away"])
    paid = rows[rows["dividend"].gt(0)]
    if len(paid) < 6 or not rows["dividend"].iloc[-1] > 0:
        return None
    last, first = rows.iloc[-1], paid[(rows["end"].iloc[-1] - paid["end"]).dt.days <= 3700].iloc[0]
    span = years.named(last["end"]) - years.named(first["end"])
    cuts = int(years.cuts(rows.assign(away=1)).tail(span).sum())
    flat = int((rows["dividend"] <= 1.002 * rows["dividend"].shift()).tail(span).sum())
    ratio = last["dividend"] / first["dividend"]
    title = f"Does {name} pay more each year? {'No' if ratio <= 1.002 else 'Not every year' if cuts else 'Mostly' if flat else 'Yes'}. ${last['dividend']:.2f} a share in {years.named(last['end'])}, ${first['dividend']:.2f} in {years.named(first['end'])}."
    text = f"That is {_grew(ratio, span)}. " + (f"It cut its dividend in {answers._count(cuts)} of those years. " if cuts else "It never cut its dividend in that time. ")
    return title, text + f"At its year ends the dividend was {rows['yield'].min():.1%} to {rows['yield'].max():.1%} of the share price. A landlord’s profit counts wear on its buildings, so its P/E says little."


def _grew(ratio, span):
    rate = ratio ** (1 / span) - 1
    return "hardly a change" if abs(rate) < .005 else f"{case.percent(abs(rate))} {'more' if rate > 0 else 'less'} a year"


def _growing(name, rows):
    """For all others."""
    for span in years.spans(rows):
        sales = years.growth(rows, "sales", span)
        if np.isfinite(sales):
            one = rows["eps"].notna().any()
            profit = years.growth(rows, "eps" if one else "netIncome", span)
            did = f"Sales {case.said(sales)} over the last {span} years." if span > 1 else f"Sales {case.said(sales).replace(' a year', '')} in the last fiscal year."
            whole = "in the same time"
            lately = years.growth(rows, "sales", 5) if span > 5 else np.nan
            if np.isfinite(lately) and lately * sales < 0 and abs(lately) >= .005:  # the long run alone would hide it
                did, whole = f"{did[:-1]}, but {case.said(lately)} over the last 5.", f"over the {span} years"
            own = f"{'Profit per share' if one else 'Net profit'} {case.said(profit) if span > 1 else case.said(profit).replace(' a year', '')} {whole}." if np.isfinite(profit) else "Its profit swung too much for a yearly rate, so look at the years themselves."
            ends = rows["netIncome"].dropna().tail(8)
            if (lost := int(ends.lt(0).sum())) >= 2 and not np.isfinite(profit):
                many = f"each of its last {len(ends)} fiscal years" if lost == len(ends) else f"{lost} of its last {len(ends)} fiscal years{', though not in the newest' if ends.iloc[-1] >= 0 else ''}"
                own = f"It lost money in {many}, so its profit has no yearly rate."
            return f"Is {name} growing? {did}", f"{own} Buying other companies adds to sales, and past growth says little about what comes next."
    last = rows.iloc[-1]
    return f"What does {name} earn? {answers._money(last['netIncome'])} in its last fiscal year.", "Its earlier years can’t be compared with it, because a year is missing or a large part of the business changed hands." if np.isfinite(last["netIncome"]) else ""


# ---------------------------------------------------------------- the smaller parts


def _part(title, inside, note=""):
    return f"<div><h2>{title}</h2>{f'<p class=rp-soft>{note}</p>' if note else ''}{inside}</div>"


def _growth(rows, price, market, today):
    some, lines = years.spans(rows), []
    for name, column in (("Sales", "sales"), ("Net Profit", "netIncome"), ("Profit per Share", "eps")):
        lines.append((name, [years.growth(rows, column, span) for span in some]))
    if price is not None:
        lines += [("The Stock*", [years.returned(price.total, span) for span in some]), ("S&amp;P 500*", [years.returned(market, span) for span in some])]
    lines = [(name, values) for name, values in lines if np.isfinite(values).any()]
    if not any("*" not in name for name, _ in lines):
        return ""
    head = "".join(f"<td>{span} Year{'s' if span > 1 else ''}</td>" for span in some)
    body = "".join(f"<tr{' class=line' if name.startswith('The') else ''}><th>{name}</th>" + "".join(f"<td>{UNKNOWN if not np.isfinite(value) else f'{'−' if value <= -.0005 else ''}{abs(value):.1%}'}</td>" for value in values) + "</tr>" for name, values in lines)
    note = f'<p class="rp-soft rp-tiny">* With dividends, to {_day(price.total.index[-1])}.</p>' if any("*" in name for name, _ in lines) else ""
    return _part("Growth a Year", f'<table class="rp-small"><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>{note}')


def _quarters(ready, counts_all):
    rows = ready[history.QUARTER, False]
    rows = rows[rows["yearEnd"].notna() & rows["quarter"].between(1, 4) & rows["sales"].notna()].copy()
    if len(rows) < 3:
        return ""
    rows["year"] = [years.named(end) for end in rows["yearEnd"]]
    rows = rows.drop_duplicates(["year", "quarter"], keep="last")
    shown = sorted(rows["year"].unique())[-QUARTERS:]
    rows = rows[rows["year"].isin(shown)]
    months = {number: (part["end"].iloc[-1] - pd.Timedelta(days=5)).strftime("%b") for number, part in rows.groupby("quarter")}
    size, unit = _unit(rows["sales"] * 4)

    def table(column, how):
        out = "".join(f"<td>{months.get(number, '')}</td>" for number in range(1, 5))
        out = f'<table class="rp-small"><thead><tr><th></th>{out}</tr></thead><tbody>'
        for year in shown:
            own = rows[rows["year"].eq(year)].set_index("quarter")[column]
            out += f"<tr{' class=strong' if year == shown[-1] else ''}><th>{year}</th>" + "".join(f"<td>{how(own[number]) if number in own and np.isfinite(own[number]) else ''}</td>" for number in range(1, 5)) + "</tr>"
        return out + "</tbody></table>"
    tables = f"<div><p class=rp-soft>Sales, {unit.lower()}</p>{table('sales', lambda value: _cell(value / size, 1 if size == 1e9 or abs(value / size) < 9.95 else 0))}</div>"
    if counts_all and rows["eps"].notna().any():
        tables += f"<div><p class=rp-soft>Profit per share</p>{table('eps', _each)}</div>"
    else:
        own, called = _unit(rows["netIncome"] * 4)
        tables += f"<div><p class=rp-soft>Net profit, {called.lower()}</p>{table('netIncome', lambda value: _cell(value / own, 1 if own == 1e9 or abs(value / own) < 9.95 else 0))}</div>"
    return _part("Quarter by Quarter", f'<div class="rp-pair">{tables}</div>')


def _sold(row, periods, sold):
    if sold is None:
        return ""
    end, products, places = sold
    rows, title = (products, "What It Sells") if products is not None else (places, "Where It Sells")
    if len(rows) > MOST_SOLD:
        rest = rows.iloc[MOST_SOLD - 1:]
        rows = pd.concat([rows.iloc[:MOST_SOLD - 1], pd.DataFrame([{"said": "All Others", "value": rest["value"].sum(), "share": rest["share"].sum(), "before": rest["before"].sum(min_count=len(rest))}])], ignore_index=True)
    lines, longest = "", rows["share"].max()
    for one in rows.itertuples():
        change = one.value / one.before - 1 if one.before > 0 else np.nan
        moved = "" if not np.isfinite(change) or change > 9.995 else "Flat" if abs(change) < .005 else f"{'+' if change > 0 else '−'}{abs(change):.0%}"
        lines += f'<span>{write(one.said)}</span><i style="width: {max(one.share / longest, .01):.1%}"></i><b>{answers._share(one.share)}</b><em{" class=up" if moved.startswith("+") else ""}>{moved}</em>'
    return _part(title, f'<div class="rp-sold">{lines}</div>', f"Share of {years.named(end)} sales, yearly change")


def _odds(ticker, name, row, periods, moat, record, loaded):
    """What happened to other companies in the same place: [(how many of 100, what happened, to whom, what it can be held against)]"""
    out, counted = [], case_view.counted()
    like = answers.alike(row, periods, counted) if counted else None
    if like is not None:
        made, large = like.group.split("-")[2], {"small": "small", "middle": "mid-sized", "large": "large"}[like.group.split("-")[0]]
        better, worse = ("Made a profit five years later", "still lost money") if made == "loss" else ("Sold more five years later", "sold less")
        gone = f"{like.shares['bankrupt']} went bankrupt" if like.shares["bankrupt"] >= like.shares["bought"] or like.shares["bankrupt"] >= .05 * like.total else f"{like.shares['bought']} were bought"
        out.append((like.shares["better"], like.total, better, f"Of {like.companies:,} {large} companies with {'a similar loss' if made == 'loss' else 'similar profit'} and growth.", f"{like.shares['worse']} {worse}, {gone}."))
    if moat and moat.past:
        out.append((moat.past["strong"], 100, "Earned as much or more", f"Five years after passing {moat.past['said']} of our moat checks. {write(name)} passes {moat.passed}.", f"With {moat.past['against']}: {moat.past['other']}."))
    fell = basket_view.odds()
    if fell is not None and ticker in fell[1].index:
        rates, own = fell[0], int(fell[1][ticker])
        other = 0 if own == len(rates) - 1 else len(rates) - 1
        out.append((round(rates[own] * 100), 100, f"Fell {-fall_odds.FALL:.0%} or more within a year", f"Of S&amp;P 500 stocks that swing about as much as {write(name)}.", f"Of the {'calmest' if other == 0 else 'wildest'} group: {rates[other] * 100:.0f}."))
    if record is not None and (group := risk.group_of(record, loaded[3])) is not None:
        rate = loaded[0][group].rate * 100
        whom = {0: "Of companies without a serious warning that bring in cash.", 1: "Of companies that lost cash, or with a late or wrong report.", 2: "Of companies that lost cash and had a late or wrong report.",
                3: "Of companies with a warning about their debt or their exchange."}[group]
        other = f"With the gravest warnings: {loaded[0][3].rate * 100:.0f}." if group != 3 else "Without a warning or lost cash: under 1."
        out.append((round(rate) if rate >= .95 else "Under 1", 100, "Went bankrupt in two years", whom, other))
    if not out:
        return ""
    cells = "".join(f"<div><p class=rp-count><b>{many}</b> {'in 100' if total == 100 else f'of {total}'}</p><h3>{what}</h3><p>{whom}</p><p class=rp-soft>{other}</p></div>" for many, total, what, whom, other in out)
    return f'<section><h2>What Usually Happened to Companies Like This</h2><div class="rp-odds{' rp-only' if len(out) == 1 else ''}">{cells}</div></section>'


def _asks(asks, row, periods):
    title = "What Today’s Price Asks For"
    if asks is None:
        said = case_view.missing(row, periods)
        return _part(title, f"<p>{write(said)}</p>")
    eps, twice = asks.measure == "eps", pd.notna(asks.kept)
    low, high = sorted((asks.needed, asks.kept if twice else asks.needed))
    known = [("Past Years", asks.past), ("Analysts Expect", asks.expected)]
    most = max(high, *(rate for _, rate in known if pd.notna(rate)), .01)
    said = f"{'profit per share' if eps else 'sales'} {'has' if eps else 'have'} to grow this much a year:"
    if high <= .005:
        said = f"{'profit per share' if eps else 'sales'} {'needs' if eps else 'need'} no growth, only to hold up:"
    written = lambda rate: f"{'−' if rate < -.0005 else ''}{case.percent(abs(rate))}"
    first = f'<u><i class="need" style="width: {max(low, 0) / most:.1%}"></i><i class="more" style="width: {(max(high, 0) - max(low, 0)) / most:.1%}"></i></u>'
    lines = f"<span>Needed</span>{first}<b>{written(high) if case.percent(low) == case.percent(high) else f'{written(low)} to {written(high)}'}</b>"
    lines += "".join(f'<span>{name}</span><u><i style="width: {max(rate, 0) / most:.1%}"></i></u><b>{written(rate)}</b>' for name, rate in known if pd.notna(rate))
    if twice:
        ends = sorted(((asks.needed, asks.final_pe), (asks.kept, asks.usual)))
        note = f"{written(ends[0][0])} if the P/E ends at {ends[0][1]:.0f}, {written(ends[1][0])} if it ends at {ends[1][1]:.0f}."
    else:
        note = f"If the P/E ends at {asks.final_pe:.0f}{'' if eps else f' and it keeps {case.percent(asks.margin)} of sales as profit'}."
    found = case.how_many(case_view.history(), asks, facts.number(row, "totalRevenue"))
    if found and high > .005:
        many = [round(case.share_at(found[0], case_view.history()["from"], rate)) for rate in ((low, high) if case.percent(low) != case.percent(high) else (high,)) if rate > .005]
        note += f" Of 100 {'large ' if found[2] else ''}companies, {' and '.join(map(str, many))} did that."
    return _part(title, f'<p>For a buyer to earn {asks.wanted:.0%} a year for {["no", "one", "two", "three", "four", "five"][case.YEARS] if case.YEARS < 6 else case.YEARS} years, {said}</p><div class="rp-asked">{lines}</div><p class="rp-soft">{note}</p>')


def _who(ticker, sides):
    """What insiders and big funds did, and whether that says anything."""
    found, own = [], next((side for side in sides if side.who == "Insiders"), None)
    if own is not None:
        did = {"Selling": "Insiders sold.", "Buying": "Insiders bought.", "Both": "Insiders bought and sold.", "Quiet": "Insiders did nothing."}[own.did]
        found.append(f"<b>{did}</b> {write(own.text)}")
    past, _ = data.past_owners(ticker)
    held = past.sort_values("quarter").dropna(subset=["institutions"]) if past is not None and len(past) else ()
    if len(held) >= 4 and held["institutions"].between(.001, 1).all():
        first, last = held.iloc[0], held.iloc[-1]
        change = last["institutions"] - first["institutions"]
        did = "hold more" if change >= .01 else "hold less" if change <= -.01 else "hold about as much"
        when = pd.Timestamp(first["quarter"])
        found.append(f"<b>Big funds {did}:</b> {last['institutions']:.0%} of the shares, {'up from' if change >= .01 else 'down from' if change <= -.01 else 'against'} {first['institutions']:.0%} in {when:%B %Y}.")
    else:
        owners = next((side for side in sides if side.who == "Largest Owners"), None)
        if owners is not None:
            found.append(f"<b>Big funds.</b> {write(owners.text)}")
    if own is not None and own.did in AFTER_INSIDERS:
        did, many = AFTER_INSIDERS[own.did]
        found.append(f"<b>Does it matter?</b> Little: after insiders {did}, {many} in 100 stocks beat the S&amp;P 500 in a year, the same as other stocks.")
    return _part("Who Is Buying and Selling", f'<div class="rp-who">{"".join(f"<p>{text}</p>" for text in found)}</div>') if found else ""


def _known(ticker, rows, kind, record, today, expected):
    """[(its look, the text)]: concerns first, the gravest at the top, and then what is good."""
    bad, good = [], []
    warned, checks = None, ""
    if record is not None:
        warned, _ = risk.signs_of(record, today)
        since = pd.Timestamp(today) - pd.DateOffset(years=1)
        for sign in [sign for sign in risk.SERIOUS if sign in (warned or ())]:
            filed = max(event[0] for event in record["events"] if event[1] == sign and pd.Timestamp(event[0]) > since)
            bad.append(("bad", f"<b>{WARNED[sign]},</b> by its SEC filing of {_day(filed)}."))
        if any(event[1] == risk.BANKRUPT for event in record["events"]):
            bad.insert(0, ("bad", "<b>It reported a bankruptcy</b> to the SEC since 2016."))
    summary, flags = forensic_view.stock_flags(ticker)
    ran = [one for one in str(summary["checksRun"]).split("; ") if one in stock_check.NAMES] if summary is not None and summary["status"] != "unavailable" else []
    raised = list(dict.fromkeys(flags["flag"])) if len(flags) else []
    if raised:
        titles = [str(flags.loc[flags["flag"].eq(flag), "title"].iloc[0]) for flag in raised]
        bad.append(("look", f"<b>{'The one check we can make' if len(ran) == 1 else f'{len(raised)} of {len(ran)} checks'} of its accounts warn{'s' if len(raised) == 1 else ''}:</b> {write('; '.join(titles[:2]))}{f', and {len(titles) - 2} more' if len(titles) > 2 else ''}."))
    if kind == NORMAL:
        soon = risk.due_soon(record, today) if record is not None else None
        if soon and soon[0]:
            debt = f"<b>{company_risk_view.money(soon[0])} of debt comes due</b> within a year of its last yearly report. It had {company_risk_view.money(soon[1])} at hand."
            (good if soon[1] >= soon[0] else bad).append(("good" if soon[1] >= soon[0] else "look", debt))
        last, before = rows.iloc[-1], rows.iloc[-2]
        stock, was = last["inventory"], before["inventory"]
        if stock > 0 and was > 0 and "inventory" not in raised and stock >= .02 * last["sales"] and stock / was - 1 >= .25 and stock / was - 1 >= last["sales"] / before["sales"] - 1 + .20:
            bad.append(("look", f"<b>Inventory rose from {company_risk_view.money(was)} to {company_risk_view.money(stock)}</b> in a year. It is {_share(stock / last['sales'])} of sales."))
    shares = rows["counted"]
    if len(rows) > 5 and np.isfinite([shares.iloc[-1], shares.iloc[-6]]).all() and rows["end"].iloc[-6] == rows["end"].iloc[-6]:
        change = shares.iloc[-1] / shares.iloc[-6] - 1
        if .1 <= change <= 4 and "dilution" not in raised:
            bad.append(("look", f"<b>{case.percent(change)} more shares</b> than five years ago, so each one owns less of the company."))
        elif change <= -.05:
            good.append(("good", f"<b>{case.percent(-change)} fewer shares</b> than five years ago, so each one owns more of the company."))
    paid = rows["dividend"]
    if len(rows) > 1 and years.cuts(rows).iloc[-1]:
        bad.append(("look", f"<b>Dividends fell</b> from ${paid.iloc[-2]:.2f} to ${paid.iloc[-1]:.2f} a share in its last fiscal year." if paid.iloc[-1] else f"<b>No dividend</b> in its last fiscal year, after ${paid.iloc[-2]:.2f} a share in the one before."))
    if expected is not None:
        up, down, total = (0 if pd.isna(expected.get(one)) else int(expected[one]) for one in ("thisRaised", "thisCut", "thisAnalysts"))
        if total >= 5 and down >= max(2 * up, .3 * total):
            bad.append(("look", f"<b>{down} of {total} analysts cut</b> their profit forecast for this year in the past month, {up} raised it."))
    clear = f"in {f'our {len(ran)} checks' if len(ran) > 1 else 'the one check we can make'} of its accounts" if ran and not raised else ""
    if clear or warned == set():
        filings = "in a year of SEC filings" if warned == set() else ""
        good.insert(0, ("good", f"<b>No {'serious ' if filings and not clear else ''}warning</b> {' or '.join(one for one in (clear, filings) if one)}."))
    rises = 0
    paid = paid / rows["away"]
    while rises + 2 <= len(rows) and paid.iloc[-1 - rises] > 1.002 * paid.iloc[-2 - rises] > 0:
        rises += 1
    if rises >= 5:
        good.append(("good", f"<b>Its dividend rose</b> in each of the last {rises} fiscal years."))
    ten = rows.tail(10)
    if kind == NORMAL and len(ten) >= 5 and ten[["netIncome", "freeCash"]].notna().all(axis=None) and ten["netIncome"].sum() > 0:
        profit, free = ten["netIncome"].sum(), ten["freeCash"].sum()
        text = f"In {answers._count(len(ten))} years, {company_risk_view.money(profit)} of profit and {'−' if free < 0 else ''}{company_risk_view.money(free)} of free cash flow."
        if free >= .8 * profit:
            good.append(("good", f"<b>Profit became cash.</b> {text}"))
        elif free < .5 * profit:
            bad.append(("look", f"<b>Little of its profit became cash.</b> {text}"))
    if not ran and warned is None:
        bad.append(("look", "<b>Not checked for warnings:</b> we have no recent figures that our checks can use."))
    return [*bad, *good]


def _good_to_know(found):
    shown = found[:max(MOST_KNOWN, min(sum(look != "good" for look, _ in found), MOST_KNOWN + 1))]
    return _part("Good to Know", '<div class="rp-know">' + "".join(f'<p class="{look}">{text}</p>' for look, text in shown) + "</div>") if shown else ""


def _does(ticker, name, row, sold):
    """What the company does, where it sells and how many people work there."""
    first = company_words.opening((data.about_company(ticker) or {}).get("text", ""))
    wikipedia = bool(first)
    if not first and (own := data.own_words(ticker)):
        first = f"In its own words: {own}"
    if not first:
        place = ", ".join(str(part) for part in (row.get("city"), row.get("state") if pd.notna(row.get("state")) else row.get("country")) if pd.notna(part))
        trade = str(row["industry"]) if pd.notna(row.get("industry")) else ""
        first = " ".join(part for part in (f"{name} is based in {place}." if place else "", f"Its industry is {_trade(trade)}." if trade and place else f"{name} works in {_trade(trade)}." if trade else "") if part)
    more = ""
    if sold is not None and sold[2] is not None and len(sold[2]) > 1:
        one, two = sold[2].iloc[0], sold[2].iloc[1]
        other = f" and {answers._share(two.share)} from {answers._the(two.said)}" if not two["last"] else ""
        more += f" In its fiscal year {years.named(sold[0])}, {answers._share(one.share)} of sales came from {answers._the(one.said)}{other}."
    if (people := facts.number(row, "employees")) > 0:
        more += f" It has {'about ' if people >= 1000 else ''}{people:,.0f} employees." if people >= 1.5 else ""
    return f'<p class="rp-does">{write((first + more).strip())}</p>' if first or more else "", wikipedia


def _trade(industry):
    """An industry's name inside a sentence: regional banks for Banks - Regional. Names in capitals stay."""
    if industry in TRADES:
        return TRADES[industry]
    first, _, more = industry.partition(" - ")
    words = f"{more} {first}" if more else first
    return " ".join(word if word.isupper() and len(word) > 1 else word.lower() for word in words.replace("&", "and").split())


# ---------------------------------------------------------------- the whole sheet


def _ahead(rows, expected, row, periods, price):
    """(the coming fiscal year's figures by analysts, a note about them)"""
    end = rows["end"].iloc[-1]
    if expected is None or not case.same_money(row, periods):
        return {}, ""
    for period in ("this", "next"):
        when = expected.get(f"{period}End")
        if pd.notna(when) and 330 <= (pd.Timestamp(when) - end).days <= 400:
            break
    else:
        return {}, ""
    sales, eps, low, high, many = (facts.number(expected, f"{period}{name}") for name in ("Sales", "Eps", "EpsLow", "EpsHigh", "Analysts"))
    out = {}
    if sales > 0:
        out["sales"] = _amounts([sales], _size_of(rows)[0], like=rows["sales"])[0]
    if np.isfinite(eps) and rows["eps"].notna().any():
        out["eps"] = _each(eps)
        if eps > 0 and price:
            out["pe"] = _pe(price / eps, eps)
    if not out:
        return {}, ""
    who = f"the average forecast of {many:.0f} analysts" if many >= 2 else "the forecast of one analyst" if many == 1 else "what analysts expect"
    span = f", from {'−' if low < 0 else ''}${abs(low):,.2f} to {'−' if high < 0 else ''}${abs(high):,.2f} of profit per share" if many >= 2 and high > low and "eps" in out else ""
    return out, f"* {years.named(end + pd.DateOffset(years=1))}: {who}{span}. They often leave out one-off costs{', and the P/E is that of today’s price' if 'pe' in out else ''}."


def _top(ticker, name, row, price, today, lost):
    about = " · ".join(write(str(part)) for part in (f"{'Nasdaq' if str(row.get('exchange')).startswith('Nasdaq') else row['exchange']}: {ticker}" if pd.notna(row.get("exchange")) else ticker, row["sector"]) if pd.notna(part))
    boxes = [(countries.exact(price[0], countries.US), "Price")] if price else []
    pe = facts.number(row, "trailingPE")
    boxes.append((f"{pe:,.0f}" if pe >= 100 else f"{pe:.1f}", "P/E") if pe > 0 else ("Loss", "P/E") if facts.number(row, "trailingEps") < 0 or lost else (UNKNOWN, "P/E"))
    if (size := facts.number(row, "marketCap")) > 0:
        boxes.append((countries.money(size, countries.US), "Market Cap"))
    paid = facts.number(row, "dividendYield")
    boxes.append((f"{paid:.2%}", "Dividend Yield") if paid > 0 else ("None", "Dividend"))
    when = pd.to_datetime(row.get("nextEarnings"))
    if pd.notna(when) and when >= today:
        boxes.append((f"{when:%b} {when.day}", f"Next Results{', Expected' if str(row.get('nextEarningsIsEstimate')).lower() == 'true' else ''}"))
    return f'<div class="rp-top"><div><h1>{write(name)}</h1><p class=rp-soft>{about}</p></div><div class="rp-key">{"".join(f"<div><b>{value}</b><span>{what}</span></div>" for value, what in boxes)}</div></div>'


def counts_all(ready, row):
    """Whether the reports count the same shares as the price, so that figures for one share can stand next to it."""
    price, size = facts.number(row, "price"), facts.number(row, "marketCap")
    known = pd.concat([ready[kind, False][["end", "shares"]] for kind in (history.YEAR, history.QUARTER)]).dropna().sort_values("end")
    return bool(len(known) and price > 0 and size > 0 and years.SAME_COUNT[0] <= known["shares"].iloc[-1] / (size / price) <= years.SAME_COUNT[1])


def body(ticker, row, periods, sides, asks, price, today, moat):
    """(the sheet without its frame, its sources), or None for a company whose filed figures are missing, few or old."""
    filed = data.filed_history(ticker) if ticker in data.filed_tickers() else ()
    if not len(filed):
        return None
    ready = statements.prepare(filed)
    found = years.years_of(ready, case.is_landlord(row))
    if found is None or (today - found[0]["end"].iloc[-1]).days > years.OLD:
        return None
    rows, kind = found
    bars, paid, all_shares = data.load_bars(ticker), data.load_payouts(ticker), counts_all(ready, row)
    then = years.price_of(bars, paid)
    rows = years.with_prices(rows, then, paid, all_shares, data.load_splits(ticker))
    latest = statements.last_twelve_months(ready)
    latest = latest.iloc[0] if latest is not None else rows.iloc[-1]
    name, expected = home_stories.short_name(row["company"]), data.estimates_of(ticker)
    loaded = company_risk_view.load()
    record = loaded[2].get(ticker) if loaded else None
    usual = np.nan if kind == LANDLORD else years.usual_pe(rows)
    pe, own = facts.number(row, "trailingPE"), facts.number(row, "price") / latest["eps"] if latest["eps"] > 0 else np.nan
    sure = pe > 0 and abs(own / pe - 1) <= SAME_PROFIT
    title, text = (
        loaded and _in_trouble(name, record, loaded)
        or _losing(name, rows, latest, case_view.answers_of(row, periods, today), row)
        or kind == LANDLORD and _rent(name, rows, row)
        or sure and _expensive(name, rows, pe, usual, latest)
        or _growing(name, rows)
    )
    sold = answers.sold(row, periods, case_view._of_stock(case_view.SALES_PARTS, ticker))
    ahead, note = _ahead(rows, expected, row, periods, price[0] if price else 0)
    coming = f"{years.named(rows['end'].iloc[-1] + pd.DateOffset(years=1))}{'*' if ahead else ''}"
    does, wikipedia = _does(ticker, name, row, sold)
    lines = _lines(rows, kind, ahead, price)
    meanings = ["<b>Return on equity:</b> net profit for each $100 of the shareholders’ money."] if rows["onEquity"].notna().any() else []
    if meanings and rows["onEquity"].max() > 1:
        meanings[0] = meanings[0][:-1] + ". Buybacks and past losses shrink that money, so it can pass 100%."
    if any(line[1] == "Return on Capital" for line in lines):
        meanings.append("<b>Return on capital:</b> operating profit for each $100 of that money and borrowings together.")
    if not rows["same"].fillna(True).all():
        first = rows[rows["same"].eq(True)]["end"].iloc[0]
        meanings.append(f"<b>Before {years.named(first)}</b> the figures include businesses that it has left since, or were counted another way.")
    if rows["away"].iloc[0] != 1 and then is not None:
        meanings.append("<b>Chart:</b> older prices are lower than in the table, as it gave its owners a business since.")
    if (rows["price"].max() if then is not None else 0) >= 1e4 and price and rows["price"].max() > 100 * price[0]:
        meanings.append("<b>High old prices:</b> it put many shares together into one, so past figures for one share are for many old ones.")
    if not any(line[3] for line in lines):
        coming, note = coming.rstrip("*"), ""
    table = _table(rows, lines, coming)
    swipe = f'<p class="rp-soft rp-phone">Swipe for the years back to {years.named(rows["end"].iloc[0])}.</p>' if len(rows) > 4 else ""
    market = data.load_bars("SPY")
    three = [part for part in (_growth(rows, then, market["close"] if len(market) else pd.Series(dtype=float), today), _quarters(ready, all_shares), _sold(row, periods, sold)) if part]
    last = [part for part in (_asks(asks, row, periods), _who(ticker, sides), _good_to_know(_known(ticker, rows, kind, record, loaded[3] if loaded else today, _forecast(ticker)))) if part]
    gap = "<i class=rp-gap></i>"  # room that a short sheet spreads over its parts
    out = (f'{_top(ticker, name, row, price, today, latest['netIncome'] < 0)}{gap}{does}{gap}<div class="rp-ask"><h2>{write(title)}</h2><p>{write(text)}</p></div>{gap}'
           f'<div>{_drawn(rows, then, usual) or f"<h2>{len(rows)} Years on One Page</h2>"}{table}{swipe}<p class="rp-soft rp-tiny">{" ".join([note, *meanings, "A dash means that we have no figure." if f">{UNKNOWN}<" in table else ""]).strip()}</p></div>{gap}'
           f'{f"<section class=rp-three>{"".join(three)}</section>{gap}" if three else ""}{_odds(ticker, name, row, periods, moat, record, loaded)}{gap}<section class="rp-last">{"".join(last)}</section>')
    newest = filed.sort_values(["end", "firstFiled"]).iloc[-1]
    sources = (f"<b>Sources:</b> {write(home_stories.possessive(name))} reports to the SEC, the newest for the {'year' if newest['kind'] == history.YEAR or newest['quarter'] == 4 else 'quarter'} to {_day(newest['end'])}, filed {_day(newest['firstFiled'])}. "
               f"Prices, dividends and forecasts: Yahoo Finance, {_day(today)}. Insiders and funds: SEC. {'First sentence: Wikipedia, CC BY-SA. ' if wikipedia else ''}Counts: BullArrow. Splits are taken out.")
    return out, sources


def _forecast(ticker):
    return case_view._lately()["forecasts"].get(ticker)
