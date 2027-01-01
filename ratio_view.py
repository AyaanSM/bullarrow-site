"""The Ratios tab of a US stock: eight ratios that most investors know beside what is usual for the company, and the others behind buttons.

company_ratios.py works the ratios out. Here they get their American names, a column with the middle of the ten years before, and a
sentence on the one that is furthest from its own past, with what it can't prove.
"""

import html

import numpy as np
import pandas as pd

import company_ratios
import trend
from statement_tables import DAYS, PERCENT, TIMES, Table

MAIN, TIED_UP = "Main Ratios", "Cash Tied Up"
NAMES = {"Debtor Days": "Days to Get Paid", "Inventory Days": "Days to Sell Inventory", "Days Payable": "Days to Pay Suppliers", "ROCE %": "Return on Capital", "ROE %": "Return on Equity", "Sales Growth %": "Revenue Growth", "Borrowings to Equity": "Debt to Equity"}
KNOWN = ("Revenue Growth", "EPS Growth", "Net Margin", "Free Cash Flow Margin", "Return on Equity", "Debt to Equity", "P/E", "Dividend Yield")
INSTEAD = ("Equity to Assets", "Loans to Deposits", "Return on Assets")  # for a bank or insurer, which has no free cash or debt to speak of
BEFORE, LEAST = 10, 5  # years that make up what is usual, and the fewest that can
SHOWN = 10  # years
STANDS_OUT = 2.5  # times the usual spread
EXTREME = .60  # a return on equity above this says more about the equity than about the business


def american(sheet, newest=None):
    """The table under the names that American readers know, with the main ones in front once more. newest fills in growth for the last twelve months."""
    def plain(row):
        name = NAMES.get(row.label, row.label.removesuffix(" %"))
        values = list(row.values)
        if newest and sheet.columns[-1] == "TTM" and not np.isfinite(values[-1]):
            values[-1] = newest.get(name, np.nan)
        return row._replace(label=name, values=values, group=TIED_UP if row.group == company_ratios.MAIN else row.group)

    rows = [plain(row) for row in sheet.rows]
    capital = [row._replace(group=company_ratios.EARNS) for row in rows if row.label == "Return on Capital"]
    rows = [row for row in rows if row.label != "Return on Capital"]
    at = next((at for at, row in enumerate(rows) if row.group == company_ratios.EARNS), len(rows))
    rows[at:at] = capital
    by_name = {row.label: row for row in rows}
    first = [by_name[name] for name in KNOWN if name in by_name]
    first += [by_name[name] for name in INSTEAD if name in by_name][:max(len(KNOWN) - len(first), 0)] if "Free Cash Flow Margin" not in by_name else []
    return Table(sheet.columns, [*(row._replace(group=MAIN) for row in first), *rows], sheet.notes)


def usual(values):
    """The middle of the ten years before the newest column, or NaN where fewer than five are known."""
    before = np.array(values[:-1], dtype=float)[-BEFORE:]
    before = before[np.isfinite(before)]
    return float(np.median(before)) if len(before) >= LEAST else np.nan


def _amount(value):
    """Out of each 100 dollars."""
    return f"${value * 100:,.0f}" if value >= .095 else f"${value * 100:,.2f}"


# ratio: (the least change that matters, how the newest value is said, how another is said, what a rise can mean, what a fall can mean)
STORIES = {
    "Days to Sell Inventory": (5, "products now wait {} days to be sold", "{:.0f}", "That can mean slower sales, or inventory built up on purpose. This number can't tell which.", "That can mean faster sales, or too little in stock. This number can't tell which."),
    "Days to Get Paid": (6, "customers now take {} days to pay", "{:.0f}", "That can mean easier terms for customers, or many sales just before the year ended. This number can't tell which.", "That can mean stricter terms, or bills sold to a bank for cash. This number can't tell which."),
    "Gross Margin": (.04, "of each $100 of sales, {} is now left after the direct costs", _amount, "Higher prices, cheaper materials or a different mix of products can do that.", "Lower prices, dearer materials or a different mix of products can do that."),
    "Net Margin": (.04, "of each $100 of sales, {} is now left as profit", _amount, "One-time gains and tax count too, so a single year proves little.", "One-time costs and tax count too, so a single year proves little."),
    "Free Cash Flow Margin": (.05, "of each $100 of sales, {} is now left as free cash", _amount, "Spending less on buildings and equipment does that too, and it can't go on forever.", "Heavy spending on buildings and equipment does that too, and it can pay off later or not."),
    "Debt to Equity": (.3, "it now owes {} for each $1 of shareholders' money", "${:.2f}", "Buybacks and losses make this rise too, not only new loans.", "New shares and kept profits make this fall too, not only loans paid back."),
    "P/E": (5, "the price is now {} times a year's profit", "{:.0f}", "Buyers may expect more growth, or profit may be low for now. This number can't tell which.", "Buyers may expect less growth, or profit may be high for now. This number can't tell which."),
    "Dividend Yield": (.015, "a year's dividends are now {} of the price", "{:.1%}", "A lower share price does that as much as a higher dividend.", "A higher share price does that as much as a lower dividend."),
    "Loans to Deposits": (.08, "it now lends out {} of each $100 that customers deposit", _amount, "More lending can earn more, and it leaves less at hand.", "Less lending is safer, and it can earn less."),
}


BY_YEAR = {"Days to Sell Inventory": "products waited {} days to be sold", "Days to Get Paid": "customers took {} days to pay"}  # these swing with the seasons, so only the ends of fiscal years are compared
ODD = 365  # days, above which a company hardly sells anything yet


def _said(how, value):
    return how(value) if callable(how) else how.format(value)


def story(sheet, name, month=lambda end: f"{end:%b %Y}"):
    """(what stands out most, what it can and can't mean). Fixed rules: the distance from the usual value, measured in how far the ratio usually strays."""
    found = []
    enough = False
    latest = sheet.columns[-1] == "TTM"
    for row in sheet.rows:
        if latest and row.label in BY_YEAR:
            row = row._replace(values=row.values[:-1])
        middle, now = usual(row.values), row.values[-1]
        if row.group == MAIN or row.label not in STORIES or not np.isfinite([middle, now]).all() or row.unit == DAYS and now > ODD:
            continue
        enough = True
        least = STORIES[row.label][0]
        if row.label != "Debt to Equity" and row.unit == PERCENT and min(middle, now) <= 0 or abs(now - middle) < max(least, .15 * abs(middle) if row.unit != PERCENT else 0):
            continue
        before = np.array(row.values[:-1], dtype=float)[-BEFORE:]
        strays = 1.4826 * np.median(np.abs(before[np.isfinite(before)] - middle))
        found.append((abs(now - middle) / max(strays, least / 2), row, middle))
    found = [one for one in found if one[0] >= STANDS_OUT]
    if not found:
        return (f"No ratio of {name} is far from what is usual for it.", "Usual is the middle of its last 10 years. That can still be a good or a bad level.") if enough else ("", "")
    _, row, middle = max(found, key=lambda one: one[0])
    _, now_is, how, rise, fall = STORIES[row.label]
    values = np.array(row.values, dtype=float)
    now, before, up = values[-1], values[-2], values[-1] > middle
    whole = latest and row.label in BY_YEAR
    year = "a year before" if whole else "in its last fiscal year" if latest else "a year ago"
    now_is = f"in the year to {month(sheet.columns[-2])}, {BY_YEAR[row.label]}" if whole else now_is
    moved = np.isfinite(before) and (now > before) == up and abs(now - before) >= abs(now - middle) / 2 and before > 0
    than = f"{'up' if up else 'down'} from {_said(how, before)} {year}" if moved else f"against a usual {_said(how, middle)}"
    known = values[np.isfinite(values)]
    first = next(column for column, value in zip(sheet.columns, values) if np.isfinite(value))
    record = len(known) >= 8 and (now >= known.max() if up else now <= known.min())
    rank = f"It's the {'highest' if up else 'lowest'} since at least {pd.Timestamp(first).year}. " if record else ""
    return f"The biggest change: {now_is.format(_said(how, now))}, {than}.", rank + (rise if up else fall)


def _written(value, unit, large=False):
    """large takes one decimal for a whole row of multiples, so that 9.2 stands beside 11.9."""
    if not np.isfinite(value):
        return "n/a"
    size = abs(value)
    text = (f"{size * 100:,.0f}%" if size >= .9995 else f"{size * 100:.1f}%") if unit == PERCENT else f"{size:,.0f}" if unit == DAYS else f"{size:,.1f}" if unit == TIMES and large else f"{size:,.2f}"
    return f"−{text}" if value < 0 and text.strip("0.%,") else text


def page(sheet, company, month, ended=None, button=""):
    """The tab as HTML. sheet comes from american(), month writes a column's name, ended is the day on which the last twelve months end."""
    groups = list(dict.fromkeys(row.group for row in sheet.rows))
    shown = slice(max(len(sheet.columns) - SHOWN - int(sheet.columns[-1] == "TTM"), 0), None)
    columns = sheet.columns[shown]
    middles = any(np.isfinite(usual(row.values)) for row in sheet.rows)
    heads = "".join(f'<th scope="col">{month(column) if column != "TTM" else f"<small>12 mo<span>nths</span> to</small>{month(ended)}" if ended is not None else "TTM"}</th>' for column in columns)
    years = sum(column != "TTM" for column in columns)
    body = ""
    for at, group in enumerate(groups):
        body += f'<tbody class="r{at}">' + (f'<tr class="part"><th scope="rowgroup">{html.escape(group)}</th><td class="tl"></td>{"<td></td>" * (len(columns) + int(middles))}<td class="tr"></td></tr>' if at else "")
        for row in (row for row in sheet.rows if row.group == group):
            values, middle = row.values[shown], usual(row.values)
            large = np.nanmax(np.abs([*values, middle, 0])) >= 10
            cells = "".join(f'<td{f" class=\"{kind}\"" if (kind := "none" if not np.isfinite(value) else "now" if place == len(values) - 1 else "") else ""}>{_written(value, row.unit, large)}</td>' for place, value in enumerate(values))
            cells += f'<td class="us{"" if np.isfinite(middle) else " none"}">{_written(middle, row.unit, large)}</td>' if middles else ""
            body += f'<tr{trend.on_row(trend.line(values))}><th scope="row" title="{html.escape(row.about)}">{html.escape(row.label)}<small>{html.escape(row.about)}</small></th><td class="tl" aria-hidden="true"></td>{cells}<td class="tr" aria-hidden="true"></td></tr>'
        body += "</tbody>"
    pick = "".join(f'<label><input type="radio" name="fs-ratio" class="p{"-all" if at == len(groups) else at}"{"" if at else " checked"}>{html.escape(name)}</label>' for at, name in enumerate([*groups, "Everything"]))
    said, means = story(sheet, company, month)
    equity = next((row.values[-1] for row in sheet.rows if row.label == "Return on Equity"), np.nan)
    notes = [f"Usual is the middle of the {BEFORE} years before, or of as many as there are." if middles else "It has too few years to say what is usual.",
             "Return on equity looks extreme because little of the shareholders' money is left in the company, for example after buybacks or losses." if equity >= EXTREME else "", "The days of the last 12 months use the newest quarter's balance sheet, so the season moves them." if columns[-1] == "TTM" and any(row.unit == DAYS for row in sheet.rows) else "", *sheet.notes]
    over = f'<th scope="col" class="us" title="The middle of the years before">Usual</th>' if middles else ""
    return (f'<div class="fs-ratios"><div class="fs-pick"><div class="co-groups" role="radiogroup" aria-label="Kind of ratio">{pick}</div>{button}</div>'
            + (f'<p class="fs-head">{html.escape(said)}</p><p class="fs-more">{html.escape(means)}</p>' if said else "")
            + f'<div class="co-table fs fs-ratio" tabindex="0"><table><thead><tr><th></th><th class="tl" aria-hidden="true">{years} Years</th>{heads}{over}<th class="tr" aria-hidden="true">{years} Years</th></tr></thead>{body}</table></div>'
            f'<p class="co-note">{html.escape(" ".join(filter(None, notes)))}</p></div>')
