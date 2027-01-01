"""A stock's complete statements on its page: income statement, balance sheet and cash flow, with the same lines in the same order for every company.

statement_sheets.py works them out from the company's own reports to the SEC. Every table is in the page from the start, so that Yearly,
Quarterly and As First Reported change without waiting: the styles below show one of them, and the script of company_page.py keeps the
choice the same in every tab. Used for US stocks with filed figures. The others keep the tables of statement_tables.py.
"""

import html

import numpy as np
import pandas as pd
import streamlit as st

import filed_history as history
import members
import money_names
import statement_sheets as statements
import table_files
import trend
from long_record import money
from statement_sheets import BALANCE, CASH, COUNT, EACH, INCOME, LAST, PERCENT

SHOWN = {history.YEAR: 10, history.QUARTER: 12}  # columns, without the last twelve months
PLAIN = {"Revenue and Expenses", "Profit", "Per Share"}  # groups of the income statement, which reads from top to bottom without titles
LONG = 1e11  # dollars, from which figures are so long that a year would be out of sight
RECORD = 8  # years, from which a highest or lowest margin says something
OUTGREW = .10  # a cost that grew by so many points more than sales is worth a sentence, if it is
LARGE = .05  # this part of sales
CLEAR = 0.10  # a smaller change of the yearly profit is no news
REPORT = "https://www.sec.gov/Archives/edgar/data/{}/{}/{}-index.htm"
ANCHORS = {"income-statement": INCOME, "balance-sheet": BALANCE, "cash-flow": CASH}


def month(end):
    """A period that ends in the first days of a month belongs to the month before."""
    return f"{end - pd.Timedelta(days=4 if end.month == 9 else 5):%b %Y}"


def written(value, unit, small=False):
    """Below zero stands in parentheses, as in the companies' own reports."""
    if not np.isfinite(value):
        return "n/a"
    size = abs(value)
    if unit == PERCENT:
        text = f"{size:,.0%}" if size >= .995 else f"{size:.1%}"
        return f"−{text}" if value < 0 and text != "0.0%" else text
    text = f"{size:,.2f}" if unit == EACH else f"{size / 1e6:,.{1 if small or unit == COUNT and size < 1e9 else 0}f}"
    return f"({text})" if value < 0 and text.strip("0.,") else text


def _same(one, other):
    return (not np.isfinite(one) and not np.isfinite(other)) or one == other


def table_html(rows, groups, kind, before=()):
    """before holds the same groups as first reported, on the same columns."""
    def head(row):
        name = month(row.end)
        if isinstance(row.report, str) and row.report:
            name = f'<a href="{REPORT.format(row.cik, row.report.replace("-", ""), row.report)}" target="_blank" rel="noopener" title="Open the report">{name}</a>'
        return f'<th scope="col"{" class=last" if row.kind == LAST else ""}>{"<small>12 mo<span>nths</span> to</small>" if row.kind == LAST else ""}{name}</th>'

    body, count = "", int(rows["kind"].eq(kind).sum())
    for at, group in enumerate(groups):
        body += "<tbody>" + ("" if group.title in PLAIN else f'<tr class="part"><th scope="rowgroup">{html.escape(group.title)}</th><td class="tl"></td>{"<td></td>" * len(rows)}<td class="tr"></td></tr>')
        for line, first in zip(group.lines, before[at].lines if before else group.lines):
            sizes = [abs(value) for value in line.values if np.isfinite(value)]
            small = max(sizes, default=0) < 1e8
            cells = ""
            for value, old, calc, kind_of in zip(line.values, first.values, line.calc or [False] * len(rows), rows["kind"]):
                now, then = written(value, line.unit, small), written(old, line.unit, small)
                names = [name for name, wanted in (("w", calc and now != "n/a"), ("none", now == "n/a"), ("ch", now != then), ("add", now != then and then == "n/a"), ("last", kind_of == LAST)) if wanted]
                cells += f'<td{f" class=\"{" ".join(names)}\"" if names else ""}>{now if now == then else f"<span title=\"First reported: {then}\">{now}</span><span title=\"Now: {now}\">{then}</span>"}</td>'
            names = " ".join(name for name, wanted in (("strong", line.strong), ("sub", line.under)) if wanted)
            about = f' title="{html.escape(line.about or line.plain)}"' if line.about or line.plain else ""
            plain = f"<small>{html.escape(line.plain)}</small>" if line.plain else ""
            picture = "" if line.under else trend.on_row(trend.bars([-value if line.cost else value for value in line.values]))
            about = f' title="{html.escape(line.label)}"' if line.under else about
            body += f'<tr{f" class=\"{names}\"" if names else ""}{picture}><th scope="row"{about}>{html.escape(line.under or line.label)}{plain}</th><td class="tl" aria-hidden="true"></td>{cells}<td class="tr" aria-hidden="true"></td></tr>'
        body += "</tbody>"
    years = count if kind == history.YEAR else max(round(count / 4), 1)
    over = lambda side: f'<th class="{side}" aria-hidden="true">{years} Year{"s" if years > 1 else ""}</th>'
    large = max((abs(value) for group in groups for line in group.lines if line.unit == statements.MONEY for value in line.values if np.isfinite(value)), default=0) >= LONG
    return f'<div class="co-table fs fs-{kind}{" fs-large" if large else ""}" tabindex="0"><table><thead><tr><th></th>{over("tl")}{"".join(map(head, rows.itertuples()))}{over("tr")}</tr></thead>{body}</table></div>'


def _value(groups, label):
    return next((line.values[-1] for group in groups for line in group.lines if line.label == label), np.nan)


def _moved(groups, label):
    """rose 5% to, fell 3% to, or was."""
    grown = _value(groups, label)
    if not np.isfinite(grown):
        return "were"
    return "stayed about the same at" if abs(grown) < .005 else f"{'rose' if grown > 0 else 'fell'} {abs(grown):.0%} to"


def says(name, rows, groups):
    """What the newest column means, in a sentence or two. An empty text where its main figures are missing."""
    if not len(rows):
        return ""
    row = rows.iloc[-1]
    whole = f"In the { {history.QUARTER: 'three months', LAST: '12 months'}.get(row['kind'], 'year')} to {month(row['end'])}"
    if name == INCOME:
        sales, profit, margin = (_value(groups, label) for label in ("Revenue", "Net Income", "Net Margin"))
        if not np.isfinite(profit):
            return ""
        if not np.isfinite(sales) or sales <= 0:
            return f"{whole}, it {'made' if profit >= 0 else 'lost'} {money(abs(profit))} after all costs and tax."
        moved = _moved(groups, "Revenue Growth")
        kept = f"Of each $100 of sales, ${margin * 100:,.{0 if margin >= .095 else 2}f} was left as profit" if profit >= 0 else f"It lost {money(-profit)} after all costs and tax"
        return f"{whole}, sales {moved} {money(sales)}. {kept}."
    if name == BALANCE:
        assets, equity, owed = row["assets"], row["equity"], _value(groups, "Total Liabilities")
        if not np.isfinite(owed):
            return ""
        left = f"The {money(equity)} left belongs to shareholders" if equity >= 0 else f"It owes {money(-equity)} more than its books say it owns"
        return f"At the end of {month(row['end'])}, it owned {money(assets)} and owed {money(owed)}. {left}."
    cash, spent = row["operatingCash"], row["capitalSpending"]
    if not np.isfinite(cash):
        return ""
    came = f"{whole}, the business {'brought in' if cash >= 0 else 'used up'} {money(abs(cash))} of cash"
    if statements.is_bank(rows):
        return f"{came}. Customers' money runs through a bank's cash flow, so it says little about how well it does."
    if not np.isfinite(spent):
        return f"{came}."
    free = cash - spent
    return f"{came}. After {money(spent)} for buildings and equipment, {f'{money(free)} was left' if free >= 0 else f'it was {money(-free)} short'}."


def why(rows, groups):
    """What moved the profit: a whole year against the year before, or against two or three years before where that was a steady one."""
    now, last = rows.iloc[-1], len(rows) - 1
    for back, least in ((1, CLEAR), (2, 2 * CLEAR), (3, 2 * CLEAR)):
        if last - back < 0 or not np.isfinite(rows["netIncome"].iloc[last - back]):
            return ""
        then = rows.iloc[last - back]
        if abs((now["end"] - then["end"]).days / 365.25 - back) > .15:  # a year is missing. The end can fall on January 1 or December 31, so the calendar year says little
            return ""
        profit, before = now["netIncome"], then["netIncome"]
        if before and abs(profit - before) >= least * abs(before):
            break
    else:
        return ""
    if not all(np.isfinite(row[name]) for row in (now, then) for name in ("sales", "pretax", "netIncome")) or abs(profit - before) < least * abs(before):
        return ""
    when = "a year before" if back == 1 else f"{'two' if back == 2 else 'three'} years before"
    if profit > 0 and before > 0:
        moved = f"Profit is {profit / before:.1f} times what it was {when}" if profit >= 2 * before else f"Profit is {'up' if profit > before else 'down'} {abs(profit / before - 1):.0%} from {when}"
    elif profit > 0:
        moved = f"It had lost {money(-before)} {when}"
    elif before > 0:
        moved = f"It had made {money(before)} {when}"
    else:
        moved = f"The loss {'grew' if profit < before else 'shrank'} from {money(-before)} {when}"
    if (now["pretax"] - then["pretax"]) * (profit - before) <= 0 or abs(now["pretax"] - then["pretax"]) < abs(profit - before) / 2:
        saved = then["tax"] - now["tax"]
        if saved * (profit - before) > 0 and abs(saved) >= abs(profit - before) / 2:
            tax = lambda amount: f"{'tax of' if amount >= 0 else 'a tax gain of'} {money(abs(amount))}"
            return f"{moved}, mostly because of {tax(now['tax'])}, after {tax(then['tax'])}."
        return f"{moved}, mostly from items outside its normal sales and costs."
    sales, costs = now["sales"] - then["sales"], (now["sales"] - now["pretax"]) - (then["sales"] - then["pretax"])
    went = lambda change: f"{'rose' if change > 0 else 'fell'} {money(abs(change))}"
    if sales * costs <= 0:
        reason = f"sales {went(sales)} and costs {went(costs)}"
    else:
        reason = f"sales {went(sales)}, but costs {went(costs).replace(' ', ' only ', 1) if sales < 0 and abs(costs) < abs(sales) else went(costs)}" if (profit < before) == (sales > 0) or abs(costs) > abs(sales) or profit < before else f"sales {went(sales)}, and costs only {money(abs(costs))}"
    return f"{moved}: {reason}."


def beyond(name, rows, groups, years):
    """What the newest year's income statement says that its largest figures don't: a record margin, and a cost that outgrew sales. years holds every whole year."""
    if name != INCOME or not len(rows) or rows["kind"].iloc[-1] == history.QUARTER:
        return ""
    out, now = [], rows.iloc[-1]
    margins = (years["netIncome"] / years["sales"].where(years["sales"] > 0)).astype(float)
    margins.index = years["end"]
    past, margin = margins[margins.index < now["end"]].dropna(), _value(groups, "Net Margin")
    if len(past) >= RECORD - 1 and np.isfinite(margin):
        first = past.index[0].year
        if margin > 0 and margin > past.max():
            out.append(f"That is its highest profit margin since at least {first}.")
        elif margin < past.min():
            out.append(f"That is its {'lowest profit margin' if margin >= 0 else 'largest loss for its sales'} since at least {first}.")
    before = years[(now["end"] - years["end"]).dt.days.between(350, 380)]
    if now["kind"] == history.YEAR and len(before) and before["sales"].iloc[-1] > 0:
        then, sales = before.iloc[-1], now["sales"] / before["sales"].iloc[-1] - 1
        costs = {"research costs": "research", "selling and administration costs": "selling", "costs of making or buying its products": "costOfSales"}
        found = [(now[key] / then[key] - 1, words, now[key]) for words, key in costs.items() if then[key] > 0 and now[key] >= LARGE * now["sales"] and now[key] / then[key] - 1 >= sales + OUTGREW]
        if found:
            grown, words, spent = max(found)
            out.append(f"Its {words} {f'rose {grown:.0%}' if grown >= 0 else f'fell only {-grown:.0%}'} to {money(spent)}, while sales {'stayed about the same' if abs(sales) < .005 else f'{'rose' if sales > 0 else 'fell'} {abs(sales):.0%}'}.")
    return " ".join(out)


BY_QUARTER = '<label><input type="radio" name="fs-kind-{0}" class="fs-by-quarter">Quarterly</label>'
CHOICES = """<div class="fs-pick"><div class="co-groups" role="radiogroup" aria-label="Period">
<label><input type="radio" name="fs-kind-{0}" class="fs-by-year" checked>Yearly</label>{2}</div>
<div class="co-groups"><label title="Without what later reports corrected or restated"><input type="checkbox" class="fs-by-first"><span>As </span>First Reported</label></div>{1}</div>"""


def changed_estimate(ready, table, ticker):
    """One line where a company changed an estimate, such as how long its servers last, and says by how much that moved the year's profit.

    table is data/changed_estimates.csv. Each line was read by hand in the yearly report: the report's number and day, the end of its year,
    the effect on net income in millions of dollars (below zero: less profit, or a larger loss) and what was changed, in our words. It shows
    only while that report's year is the newest one on the page."""
    found, rows = table[table["ticker"].eq(ticker)], ready[history.YEAR, False]
    if not len(found) or not len(rows):
        return ""
    line, now = found.iloc[-1], rows.iloc[-1]
    if str(now["report"]) != line["report"] or abs((now["end"] - pd.Timestamp(line["end"])).days) > 7 or not np.isfinite(now["netIncome"]):
        return ""
    effect, profit = line["effect"] * 1e6, now["netIncome"]
    without, amount = profit - effect, _in_words(abs(effect))
    year = f"{now['end'].year} {{}}" if month(now["end"]).startswith("Dec") else f"{{}} in the Year to {month(now['end'])}"
    if profit > 0:
        title = f"{amount} of the {year.format('Profit')} Came From a Changed Estimate" if 0 < effect <= profit else f"A Changed Estimate {'Added' if effect > 0 else 'Took'} {amount} {'to' if effect > 0 else 'Off'} the {year.format('Profit')}"
    else:
        title = f"A Changed Estimate Made the {year.format('Loss')} {amount} {'Smaller' if effect > 0 else 'Larger'}"
    said = f"Without this, {'the loss' if without < 0 else 'profit'} would have been {money(abs(without))}{f' instead of {money(abs(profit))}' if (without < 0) == (profit < 0) else ''}"
    before = rows.iloc[-2] if len(rows) > 1 else None
    if before is not None and abs((now["end"] - before["end"]).days - 365) < 20 and before["netIncome"] > 0 and profit > 0 and without > 0:
        was, had = (round((value / before["netIncome"] - 1) * 100) for value in (profit, without))
        moved = lambda grown: f"{'up' if grown > 0 else 'down'} {abs(grown)}%"
        if was and had and was != had:
            said = f"Without this, profit would have been {money(without)}, {moved(had)} from the year before instead of {moved(was) if (was > 0) != (had > 0) else f'{abs(was)}%'}"
    link = REPORT.format(int(now["cik"]), line["report"].replace("-", ""), line["report"])
    return (f'<div class="fs-changed"><b>{title}</b><p>{html.escape(line["what"])} {said}.</p><p class="co-note">Companies may do this, and it is no sign of wrongdoing by itself. '
            f'The money already spent stays the same. From the notes in its <a href="{link}" target="_blank" rel="noopener">yearly report</a> of {pd.Timestamp(line["filed"]):%B %Y}.</p></div>')


def _in_words(amount):
    """$2.6 Billion, for a title."""
    size, word = (1e9, "Billion") if amount >= 1e9 else (1e6, "Million")
    number = f"{amount / size:,.1f}"
    return f"${number.removesuffix('.0')} {word}"


def draw_answer(ready, cards, changed="", currency=money_names.DOLLARS):
    """What a beginner needs, above the tables: a sentence, a line where a changed estimate moved the profit, and small bars over the years. Where prices rise fast, the change of the profit is left out."""
    rows, groups = statements.sheet({**ready, (history.QUARTER, False): ready[history.QUARTER, False].iloc[:0]}, INCOME, history.YEAR, 4)  # the last whole year, as in the bars
    newer = statements.last_twelve_months(ready) is not None  # the first tab then starts with a newer sentence, and with this one otherwise
    text = " ".join(filter(None, (says(INCOME, rows, groups) if newer else "", why(rows, groups) if currency not in money_names.FAST_PRICES else "")))
    text = money_names.in_money(text, currency)
    st.html((f'<p class="fs-says">{html.escape(text)}</p>' if text else "") + changed + cards)


def draw_sheet(anchor, ready, ticker, currency=money_names.DOLLARS, each=""):
    """One tab. ready comes from statement_sheets.prepare(). Gives its terms and their meanings. each is what to know about the figures for one share, where that differs."""
    said, quarterly = (lambda text: money_names.in_money(text, currency)), len(ready[history.QUARTER, False]) > 0
    name = ANCHORS[anchor]
    out, notes, meant = "", "", {}
    for kind, count in SHOWN.items():
        rows, groups = statements.sheet(ready, name, kind, count)
        if not len(rows):
            continue
        groups, missing = statements.stated(groups)
        then, firsts = statements.sheet(ready, name, kind, count, first=True)
        before = _beside(rows, groups, then, firsts)
        sentence = says(name, rows, groups)
        out += f'<p class="fs-head fs-{kind}">{html.escape(said(sentence))}</p>' if sentence else ""
        out += f'<p class="fs-more fs-{kind}">{html.escape(said(more))}</p>' if (more := beyond(name, rows, groups, ready[history.YEAR, False])) else ""
        out += table_html(rows, groups, kind, before)
        notes += f'<p class="co-note fs-{kind}">{html.escape("Not stated in its reports, or not readable: " + ", ".join(missing) + ".")}</p>' if missing else ""
        changed = any(not _same(now, old) for group, first in zip(groups, before) for line, was in zip(group.lines, first.lines) for now, old in zip(line.values, was.values))
        notes += f'<div class="fs-{kind}"><p class="co-note fs-first">{"Shaded figures were changed or added by a later report. These are what the company said first, or n/a where we didn't find the figure in its first report." if changed else "No later report changed any of these figures."}</p></div>'
        meant |= {line.label: line.about for group in groups for line in group.lines}
    st.html(f'<div class="fs-sheet">{CHOICES.format(anchor, "".join(table_files.button(ticker, f"{anchor}-{kind}", f"fs-{kind}") for kind in SHOWN), BY_QUARTER.format(anchor) if quarterly else "")}<p class="co-note">{said("In millions of dollars, except per share.")} Press a month to open its report<span class="fs-tap"> and a name to see what it means</span>.</p>{out}'
            f'<p class="co-note">Parentheses mark costs, money paid out and losses. Italic figures are worked out by us from what the company stated{", such as a fourth quarter from the year less nine months" if quarterly else ""}. A dotted line marks what a later report changed.{" Growth is left out where it starts from a loss." if name == INCOME else ""}{f" {html.escape(each)}" if each and name == INCOME else ""}</p>'
            f'{notes}</div>')
    return meant


def _beside(rows, groups, then, firsts):
    """The lines as first reported, in the order and on the columns of what is shown."""
    place = {end: at for at, end in enumerate(then["end"])}
    at = [place.get(end) for end in rows["end"]]
    lines = {(group.title, line.label): line for group in firsts for line in group.lines}

    def old(group, line):
        first = lines.get((group.title, line.label))
        values = [np.nan if first is None or i is None else first.values[i] for i in at]  # blank where the first report didn't have it
        return line._replace(values=values)

    return [group._replace(lines=[old(group, line) for line in group.lines]) for group in groups]


FORMATS = {statements.MONEY: "#,##0;(#,##0)", COUNT: "#,##0.0", EACH: "0.00;(0.00)", PERCENT: "0.0%"}


def for_excel(ready, company, ticker, currency=money_names.DOLLARS):
    """{id: (file name, workbook)}: each table as it is on screen, with what the company said first on a second sheet."""
    out = {}
    for kind, count in SHOWN.items():
        for anchor, name in ANCHORS.items():
            rows, groups = statements.sheet(ready, name, kind, count)
            if not len(rows):
                continue
            groups, _ = statements.stated(groups)
            before = _beside(rows, groups, *statements.sheet(ready, name, kind, count, first=True))
            heads = [f"{'12 months to ' if row.kind == LAST else ''}{month(row.end)}" for row in rows.itertuples()]
            links = [REPORT.format(row.cik, row.report.replace("-", ""), row.report) if isinstance(row.report, str) and row.report else None for row in rows.itertuples()]
            sheets = {title: (heads, links, [(group.title, [(line.label, line.plain, [value / (1e6 if line.unit in (statements.MONEY, COUNT) else 1) for value in line.values], FORMATS[line.unit], line.strong, line.calc) for line in group.lines]) for group in found])
                      for title, found in (("As It Stands Now", groups), ("First Reported", before))}
            out[f"{anchor}-{kind}"] = f"{ticker}-{anchor}-{'years' if kind == history.YEAR else 'quarters'}.xlsx", table_files.workbook(f"{company} ({ticker})", f"{name}, {'yearly' if kind == history.YEAR else 'quarterly'}", money_names.in_money("in millions of dollars and of shares, except per share", currency), sheets)
    return out


def units(table):
    """Where the figures are from."""
    newest = pd.to_datetime(table["firstFiled"]).max()
    return f"From its own reports to the SEC, the newest of {newest:%B} {newest.day}, {newest.year}."


def of_foreign(name, table, place):
    """(where the figures are from and in which money, what to know about its figures for one share) for a table of tool_data.foreign_history()."""
    money, newest = table["money"].iloc[0], pd.to_datetime(table["firstFiled"]).max()
    rules = "international accounting rules (IFRS)" if table["ifrs"].iloc[0] else "American accounting rules"
    based = f"{name} is based in {'the ' if place.startswith(('United', 'Netherlands')) else ''}{place} and" if isinstance(place, str) and place else name
    told = f"{based} reports to the SEC in {money_names.name(money)}, under {rules}. Nothing here is converted. Its newest report here is of {newest:%B} {newest.day}, {newest.year}."
    if money in money_names.FAST_PRICES:
        told += f" Prices in {money_names.FAST_PRICES[money]} rise very fast, and each report restates only the last years in the money of its own day. So older years can't be compared with newer ones."
    return told, "Figures per share are for one ordinary share. What trades in New York can stand for several of them or for a part of one, and its price is in US dollars, so the two can't be compared directly."


RATIO_GROUPS = " ".join(f".fs-ratios:has(.p{at}:checked) .r{at} {{display: table-row-group;}}" for at in range(8)) + " .fs-ratios:has(.p-all:checked) tbody:not(.r0) {display: table-row-group;}"


def draw_style(c):
    """Black, white and grey, so that nothing competes with the figures. A row is one line, and its meaning is in its title and below the table."""
    box = ".st-key-block_financials"
    grey, band = ("#f1f2f3", "#fafafa") if c["surface"] == "#ffffff" else (c["stripe2"], c["stripe"])
    st.html(f"""<style>
    .fs-pick {{display: flex; flex-wrap: wrap; gap: 8px 20px; align-items: center;}} .fs-pick .co-groups {{display: flex !important; margin: 0;}} .fs-pick .co-groups label {{padding: 11px 16px;}}
    .fs-says {{font-size: var(--text); line-height: 1.5; font-weight: 500; margin: 14px 0 16px; max-width: 60rem; text-wrap: pretty;}}
    .fs-changed {{border-left: 3px solid {c["ink"]}; padding: 1px 0 1px 14px; margin: 14px 0 18px; max-width: 60rem; font-size: var(--text); line-height: 1.5; text-wrap: pretty;}} .fs-changed p {{margin: 4px 0 0;}} .fs-changed .co-note {{font-size: var(--small);}} .fs-changed a {{color: inherit; text-decoration: underline;}}
    .fs-sheet:has(.fs-by-year:checked) .fs-quarter, .fs-sheet:has(.fs-by-quarter:checked) .fs-year, .fs-sheet:not(:has(.fs-by-first:checked)) .fs-first {{display: none;}}
    .fs td.ch span + span, .fs-sheet:has(.fs-by-first:checked) .fs td.ch span:first-child {{display: none;}}
    .fs-sheet:has(.fs-by-first:checked) .fs td.ch span + span {{display: inline;}} .fs-sheet:has(.fs-by-first:checked) .fs td.ch {{background: {grey};}}
    .fs td.ch span:first-child {{text-decoration: underline dotted; text-underline-offset: 3px;}} .tb-get .button {{min-height: 44px; padding: 0 16px; font-size: var(--text); font-weight: 500; text-decoration: none;}} .fs-pick .tb-get {{margin-left: auto;}}
    .fs td.add span:first-child {{text-decoration: none;}} .fs-pick + .co-note {{margin: 14px 0 12px;}}
    {"" if members.IN_FILES else ".co-table.fs {direction: rtl;} .fs table {direction: ltr;}"} /* the newest column is in sight first. bullarrow.com does it in site.js: on an iPhone the names slid away with this */
    .fs tr.part > * {{background: {c["surface"]}; font-weight: 600; padding-top: 14px; border-left-color: transparent;}} .fs tr.part th:first-child {{border-right-color: transparent;}}
    {box} .co-table thead th {{background: {grey}; color: {c["ink"]};}} {box} .co-groups label:has(:checked) {{color: {c["ink"]}; border-color: {c["soft"]}; background: {grey};}}
    .fs-dates {{position: sticky; top: calc(var(--bar) + 44px); z-index: 3; overflow: hidden; margin: 0 -24px;}} .fs-dates .co-table {{overflow: visible; margin: 0; width: max-content;}} .fs-dates table {{table-layout: fixed;}} /* site.js puts a copy of the dates in it, which stays on top */
    .fs-head {{font-size: var(--block-title); line-height: 1.45; font-weight: 600; margin: 16px 0 4px; max-width: 62rem; text-wrap: pretty;}} .fs-more {{font-size: var(--text); line-height: 1.5; margin: 0 0 14px; max-width: 62rem; color: {c["muted"]}; text-wrap: pretty;}} .fs-head:not(:has(+ .fs-more)) {{margin-bottom: 14px;}}
    :is(.fs, .lt) tbody .tl::after, .fs tbody .tr::after {{content: ""; display: block; width: 64px; height: 20px; margin: 0 auto; background: var(--trend) center / contain no-repeat;}} .fs tr:is(.sub, .part) > :is(.tl, .tr)::after {{display: none;}}
    :is(.fs, .lt) :is(.tl, .tr) {{width: 76px; min-width: 76px !important; max-width: 76px !important; padding-left: 5px !important; padding-right: 5px !important; text-align: center;}} :is(.fs, .lt) thead :is(.tl, .tr) {{font-size: var(--small); font-weight: 400; color: {c["muted"]};}} .fs .tr {{display: none;}}
    .fs tr.strong > * {{font-weight: 600; background: {band};}} .fs tr.sub > * {{color: {c["muted"]}; background: {band}; font-size: var(--small); line-height: 17px; padding-top: 0; padding-bottom: 3px;}} .fs tr:has(+ .sub) > * {{border-bottom-color: transparent; padding-bottom: 2px;}} .fs tr.sub:not(:has(+ .sub)) > * {{padding-bottom: 7px;}}
    .fs td.now {{font-weight: 600;}} .fs :is(td, th).us {{border-left: 1px solid {c["edge"]};}} .fs td.us {{background: {band};}}
    .fs-ratios tbody, .fs-ratios:not(:has(.p-all:checked)) .part {{display: none;}} {RATIO_GROUPS}
    .lt td {{vertical-align: middle; padding-right: 24px;}} .lt td.g {{font-weight: 600;}} .lt td small {{display: block; font-size: var(--small); line-height: 15px; color: {c["muted"]};}} .lt .none {{color: {c["soft"]};}} .lt tbody > tr > * {{padding-top: 8px; padding-bottom: 8px;}} .lt :is(th, td):first-child {{min-width: 180px;}} .lt thead th {{padding-right: 24px;}}
    .lt-all summary {{display: inline-flex; align-items: center; min-height: 44px; padding: 0 16px; margin-top: 14px; border: 1px solid {c["edge"]}; border-radius: 999px; font-size: var(--text); font-weight: 500; cursor: pointer; list-style: none;}} .lt-all summary::-webkit-details-marker {{display: none;}} .fs td.w {{font-style: italic;}} .fs td.none {{color: {c["soft"]}; font-weight: 400;}}
    .fs tbody tr:not(.part) > th {{padding-left: 24px;}} .fs tbody tr.sub > th {{padding-left: 36px;}} .fs .last {{border-left-color: {c["edge"]};}} .fs thead a {{color: {c["ink"]}; text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: 3px;}}
    .fs {{--names: 232px;}} .fs-ratio {{--names: 208px;}} .fs :is(th, td):first-child {{min-width: var(--names); max-width: var(--names);}} .fs tr.part > th {{white-space: nowrap !important;}} .fs :is(th, td):not(:first-child, :last-child) {{padding-left: 4px; padding-right: 5px;}} .fs thead :is(small, a) {{white-space: nowrap;}} .fs thead th {{font-size: var(--small);}} .fs tbody small {{display: none; font-size: var(--small); line-height: 17px; font-weight: 400; color: {c["muted"]};}}
    @media (min-width: 641px) {{
      .fs-tap, .fs thead small span {{display: none;}} .fs .tl {{position: sticky; left: var(--names); z-index: 1; border-right: 1px solid {c["edge"]};}} .fs .tl + * {{border-left: 0;}}
      .fs-ratios .fs-pick {{gap: 8px;}} .fs-ratios .co-groups {{gap: 6px;}} .fs-ratios .co-groups label {{padding: 11px 10px;}} .fs tbody th {{white-space: nowrap;}} .fs tbody tr:not(.part) > th {{padding-right: 2px;}}
    }}
    @media (max-width: 640px) {{
      /* The whole statement is in sight at once: one line a row, its meaning at a tap, and the dates stay on top (site.js copies them into .fs-dates) */
      .co-table.fs {{--names: 146px;}}
      .fs :is(th, td):first-child {{min-width: var(--names) !important; max-width: var(--names) !important; padding-left: 12px; padding-right: 2px;}} .fs tbody tr:not(.part) > th {{padding-left: 12px;}} .fs tbody tr.sub > th {{padding-left: 20px;}}
      .fs {{--column: calc((100vw - var(--names) - 76px) / 2) !important;}} .fs .tl {{display: none;}} .fs .tr {{display: table-cell;}}
      .fs tr.sub > * {{padding-top: 0 !important; padding-bottom: 2px !important; line-height: 17px !important;}} .fs tr.sub:not(:has(+ .sub)) > * {{padding-bottom: 7px !important;}} .fs tr:has(+ .sub) > * {{padding-bottom: 1px !important;}}
      .co-table.lt {{--names: 104px;}} .lt :is(.tl, .wide) {{display: none;}} .lt :is(th, td):not(:first-child) {{min-width: 0 !important; max-width: none !important; padding-left: 4px; padding-right: 6px;}} .lt :is(th, td):first-child {{min-width: var(--names); padding-left: 12px; padding-right: 2px;}} .lt th {{font-size: var(--small);}} .lt :is(th, td):last-child {{padding-right: 10px;}}
      .fs-ratios .fs-pick .co-groups {{position: relative; overflow-x: auto; flex: 0 1 auto !important; min-width: 0; margin: 0 -16px 0 0; max-width: calc(100vw - 16px);}}
      .fs :is(th, td):not([colspan]) {{padding-top: 7px; padding-bottom: 7px; line-height: 20px;}} .fs th {{font-size: var(--small);}} .fs tbody tr:not(.part) > th {{line-height: 17px;}} .fs :is(th, td):not(:first-child) {{padding-left: 2px; padding-right: 5px;}} .fs :is(th, td):last-child {{padding-right: 10px;}}
      .fs tr.part > * {{padding-top: 12px !important; padding-bottom: 4px !important;}} .fs thead small span {{display: none;}} .fs tbody tr.open small {{display: block;}} .fs tbody tr:not(.part) > th:has(small) {{cursor: pointer;}}
      .fs-dates {{margin: 0 -16px;}}
      .fs-pick {{gap: 8px;}} .fs-pick .tb-get {{margin-left: 0;}} .fs-pick .co-groups {{flex: none; width: auto; flex-wrap: nowrap;}} .fs-pick .co-groups label {{padding: 11px 10px;}} .fs-pick label > span {{display: none;}}
    }}
    @media (min-width: 641px) and (max-width: 1360px) {{:is(.fs-quarter, .fs-large) :is(td, thead th) {{font-size: var(--small);}}}} /* three years of quarters fit beside the names */
    @media (max-width: 380px) {{:is(.fs, .lt) td {{font-size: var(--small);}}}}
    @media (max-width: 340px) {{.co-table.fs {{--column: calc((100vw - var(--names)) / 2) !important;}} .fs .tr {{display: none;}}}}
    </style>""")
