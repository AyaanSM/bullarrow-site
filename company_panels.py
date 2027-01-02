"""Parts of a stock's page that sum it up: the short summary, the key ratios in context, the analyst estimates, what
changed in the latest quarter, the growth cards and the shareholding pattern.

Only drawing happens here. The math is in stock_brief.py and stock_facts.py. company_page.py decides where each part goes.
Every table keeps its first column in view, because on a phone the others are swiped.
"""

import html

import numpy as np
import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import insider_years
import ownership_engine as ownership
import own_estimates
import statement_tables as tables
import fundamentals
import stock_brief as brief
import stock_facts as facts
import tool_data as data
import wording
from statements import YEAR
from stock_view import dollars

ON_PRICE = (*brief.PRICED, "dividendYield")  # the measures of stock_brief.COMPARED that move with the share price
RECENT_TRADES = 90  # days of insider trades that count as this quarter's
SPANS = (("10Y", "10 Years"), ("5Y", "5 Years"), ("3Y", "3 Years"))
OWNERS = {  # what a group of owners is called, and who is in it
    "institutions": ("Institutions", "Funds, banks, insurers and pensions"), "insiders": ("Insiders", "Managers, directors and large owners who must report their trades"),
    "public": ("Public", "Everyone else"),
}


def market():
    """The index a stock is held against, as people call it."""
    return country_choice.current().index_name


def exact(value, digits=2):
    """A price or another amount in full, in the visitor's currency."""
    return countries.exact(value, country_choice.current(), digits)


def count(value):
    """A number of shares in the words that amounts use: 1.2B or 88.7 crore."""
    return dollars(value).replace(country_choice.current().sign, "")


def written(value, form):
    """form.format(value), with the digits grouped the Indian way in India."""
    digits = {"{:,.0f}": 0, "{:,.1f}": 1, "{:,.2f}": 2}.get(form)
    country = country_choice.current()
    return form.format(value) if digits is None or country is countries.US else countries.grouped(value, digits, country)


def cell(text, kind=""):
    return f'<td class="{kind if text else "none"}">{text or "n/a"}</td>'


def moved(value):
    """A change in percent, green when it is up and red when it is down."""
    return cell("" if pd.isna(value) else f"{value * 100:+,.1f}%", "up" if value > 0 else "down" if value < 0 else "")


def numbers(head, body, bars="", kind="co-numbers"):
    """A small table. head holds the columns' titles as HTML, and body holds (name, cells, whether it belongs to the row above).

    kind is co-table for one with lines between its columns, like the large tables, and co-fits when a phone shows all of it."""
    head = f'<thead><tr><th></th>{"".join(f"<th scope='col'>{name}</th>" for name in head)}</tr></thead>' if head else ""
    rows = "".join(f'<tr{" class='sub'" if sub else ""}><th scope="row">{name}</th>{"".join(cells)}</tr>' for name, cells, sub in body)
    return f'<div class="{kind}"><table>{head}<tbody>{bars}{rows}</tbody></table></div>'


def style(c):
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    st.html(f"""<style>
    .st-key-company .up {{color: {c["up"]};}}
    .st-key-company .down {{color: {down};}}

    /* The summary */
    .co-six {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 32px;}}
    .co-six a {{display: block; padding: 12px 0; border-top: 1px solid {c["rule"]}; text-decoration: none; color: {c["ink"]};}} .co-six a:nth-child(-n+3) {{border-top: 0;}}
    .co-six h3 {{font-size: var(--text); font-weight: 400; line-height: 22px; margin: 0; padding: 0; color: {c["muted"]};}}
    .co-six b {{display: block; font-size: var(--text); font-weight: 600; line-height: 22px; text-wrap: pretty;}} .co-six a:hover b {{text-decoration: underline; text-underline-offset: 3px;}}
    .co-six p {{font-size: var(--text); line-height: 22px; margin: 0; color: {c["muted"]};}}
    .co-six :is(.good, .watch, .serious) h3::before {{content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 8px; background: {c["up"]};}}
    .co-six .watch h3::before {{background: {c["watch_mark"]};}} .co-six .serious h3::before {{background: {down};}} .co-six .serious b {{color: {down};}}
    .co-points > div {{display: grid; grid-template-columns: 1fr 1fr; gap: 12px 32px;}}
    .co-points h3 {{font-size: var(--text); font-weight: 600; line-height: 22px; margin: 0 0 4px; padding: 0; color: {c["ink"]};}}
    .co-points ul {{list-style: none; margin: 0 !important; padding: 0 !important;}} .co-points li {{margin: 0; padding: 4px 0; font-size: var(--text); line-height: 22px; color: {c["muted"]};}}

    /* Key ratios in context, and the estimates */
    .co-now {{margin: 0 -24px 8px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 480px), 1fr));}} .co-now > .co-table {{margin: 0; min-width: 0;}}
    .st-key-company .co-now.co-now :is(th, td) {{padding-left: 10px; padding-right: 10px;}} .st-key-company .co-now.co-now :is(th, td):first-child {{padding-left: 24px;}}
    .co-now > .co-table + .co-table table {{border-left: 1px solid {c["edge"]};}} .co-now td:nth-child(2) {{font-weight: 600;}} .co-now th {{white-space: nowrap;}}
    .co-now td small {{display: inline-block; width: 48px; margin-left: 6px; text-align: left; font-size: var(--small); font-weight: 400; color: {c["muted"]};}}
    .co-now td small.up {{color: {c["up"]};}} .co-now td small.down {{color: {down};}} .co-now td.none:nth-child(n+3) {{padding-right: 62px;}}
    .co-est td.up {{color: {c["up"]};}}
    .co-est td.down {{color: {down};}}
    .co-est th[scope="row"] small {{margin-left: 6px; font-size: var(--small); font-weight: 400; color: {c["muted"]};}}
    .co-est :is(th, td):first-child {{min-width: 0; max-width: none; white-space: nowrap;}}
    .co-est.co-peers :is(th, td) {{padding: 6px 4px;}}
    .co-est.co-peers :is(th, td):first-child {{padding-left: 24px;}}
    .co-est.co-peers :is(th, td):last-child {{padding-right: 24px;}}
    .co-est.co-peers thead th {{padding-top: 0; padding-bottom: 4px;}}
    .co-est.co-peers thead tr.over th {{padding-top: 6px; padding-bottom: 0;}}
    .co-est thead tr.over th {{font-size: var(--text); font-weight: 600; color: {c["ink"]};}}
    .co-est thead small {{display: inline; margin-left: 8px; color: {c["muted"]};}}
    /* Two tables side by side, and one above the other where there is no room. */
    .co-pair {{display: flex; flex-wrap: wrap; row-gap: 14px; margin: 0 -24px 12px; overflow: hidden;}}
    .co-pair > .co-table {{flex: 1 1 505px; margin: 0;}}
    .co-pair > .co-table + .co-table table {{border-left-width: 1px;}}
    .co-apart {{font-size: var(--text); font-weight: 600; margin: 18px 0 10px; padding: 0; color: {c["ink"]};}}
    .co-est td:nth-child(2) {{font-weight: 500;}}
    .co-est td.none {{color: {c["muted"]};}}
    .co-main {{margin: 4px 0 18px;}}
    .co-main b span {{font-weight: 600;}}
    .co-close:has(+ .co-close) {{margin-bottom: 0;}}
    .co-close + .co-close table {{border-top-width: 0;}}
    .co-split {{display: flex; gap: 2px; height: 10px; margin: 14px 0 8px;}}
    .co-split i {{flex: var(--part) 0 0; min-width: 2px; background: {c["mark"]};}}
    .co-split i:first-child {{border-radius: 5px 0 0 5px;}}
    .co-split i:last-child {{border-radius: 0 5px 5px 0;}}
    .co-split i.b {{background: {c["soft"]};}}
    .co-split i.c {{background: {c["rule"]};}}
    .co-legend {{display: flex; flex-wrap: wrap; gap: 4px 20px; font-size: var(--table); line-height: 20px; color: {c["muted"]};}}
    .co-legend b {{font-weight: 500; color: {c["ink"]};}}
    .co-legend i {{display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; background: {c["mark"]};}}
    .co-legend .b i {{background: {c["soft"]};}}
    .co-legend .c i {{background: {c["rule"]};}}

    /* This quarter, and the growth table */
    .co-quarter {{display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 18px 28px;}}
    .co-quarter div {{font-size: var(--table); line-height: 20px; color: {c["muted"]};}}
    .co-quarter b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 28px; color: {c["ink"]}; font-variant-numeric: tabular-nums;}}
    .co-quarter small {{font-size: var(--small);}}
    .co-quarter span {{font-weight: 500;}}
    .co-grow table {{table-layout: fixed;}}
    .co-grow thead th {{white-space: normal;}}
    .co-grow td {{font-weight: 500;}}
    .co-grow td.none {{font-weight: 400; color: {c["soft"]};}}
    .co-more summary {{cursor: pointer; font-size: var(--text); font-weight: 500; line-height: 32px; color: {c["link"]};}}
    .co-more[open] summary {{margin-bottom: 12px;}}

    /* The shareholding pattern */
    .co-own > div {{display: none;}}
    .co-own:has(.o0:checked) > .p0, .co-own:has(.o1:checked) > .p1, .co-own:has(.o2:checked) > .p2 {{display: block;}}
    .co-own > .co-groups {{display: flex;}}
    .co-own th small {{display: block; font-size: var(--small); font-weight: 400; line-height: 18px; color: {c["muted"]};}}
    .co-own .co-table {{margin-top: 14px;}}
    .co-own .co-table :is(th, td) {{padding-top: 8px; padding-bottom: 8px;}}
    .co-own .co-table :is(th, td):first-child {{min-width: 240px; max-width: 420px;}}
    .co-own tbody.more tr.head th {{font-weight: 500; color: {c["ink"]}; padding-top: 12px;}}
    .co-own .co-split {{max-width: 720px;}}

    /* Insiders by year: buyers above the line, sellers below it */
    .co-own .iy-say {{margin: 16px 0 0; font-size: var(--block-title); font-weight: 600; line-height: 26px; color: {c["ink"]};}}
    .co-own .iy ul {{display: flex; gap: 3px; margin: 10px 0 0; padding: 0; list-style: none;}} .co-own .iy {{max-width: 720px;}}
    .co-own .iy li {{flex: 1 1 0; min-width: 0; margin: 0; padding: 0; display: grid; grid-template-rows: 84px 84px 22px; text-align: center; font-size: var(--small); line-height: 16px; color: {c["muted"]};}}
    .co-own .iy span {{display: flex; flex-direction: column; min-height: 0;}} .co-own .iy-b {{justify-content: flex-end; border-bottom: 1px solid {c["soft"]};}}
    .co-own .iy i {{flex: none; height: calc(var(--of) * 66px); margin: 0 12%;}} .co-own .iy-b i {{background: {c["mark"]}; border-radius: 3px 3px 0 0;}} .co-own .iy-s i {{background: {c["soft"]}; border-radius: 0 0 3px 3px;}}
    .co-own .iy em {{font-style: normal; color: {c["ink"]};}} .co-own .iy b {{font-weight: 400; line-height: 22px;}}
    @media (max-width: 640px) {{.co-own .iy li:nth-last-child(even) b {{visibility: hidden;}}}}
    .co-own .iy-key {{margin-top: 8px;}} .co-own .iy-means {{max-width: 720px; margin: 14px 0 20px; padding: 12px 16px; border-radius: 12px; background: {c["tint"]}; font-size: var(--text); line-height: 22px; color: {c["ink"]};}}
    .co-own .iy-title {{margin: 20px 0 0; font-size: var(--text); font-weight: 600; color: {c["ink"]};}}
    .co-own .co-swipe {{display: none;}}
    @media (max-width: 1000px) {{
      .co-six, .co-points > div {{grid-template-columns: minmax(0, 1fr);}} .co-six a {{padding: 9px 0;}} .co-six a:nth-child(-n+3):not(:first-child) {{border-top: 1px solid {c["rule"]};}}
    }}
    @media (max-width: 640px) {{
      /* These two tables fit a phone whole, so nothing is swiped. */
      .co-fits.co-table {{scroll-snap-type: none;}}
      .co-fits.co-table :is(th, td) {{min-width: 0; max-width: none; padding-left: 4px; padding-right: 6px;}}
      .co-fits.co-table :is(th, td):first-child {{padding-left: 16px; white-space: normal;}}
      .co-fits.co-table :is(th, td):last-child {{padding-right: 14px;}}
      .co-now {{margin: 0 -16px 8px;}} .st-key-company .co-now.co-now :is(th, td) {{padding-left: 4px; padding-right: 8px;}} .st-key-company .co-now.co-now :is(th, td):first-child {{padding-left: 16px;}}
      .co-now > .co-table + .co-table table {{border-left: 0; border-top: 0;}} .co-now.co-now th:first-child {{width: 118px;}} .co-now thead th {{white-space: normal;}}
      .co-now td small {{width: 45px; margin-left: 3px;}} .co-now td.none:nth-child(n+3) {{padding-right: 52px;}}
      .co-grow.co-table :is(th, td):first-child {{width: 84px; white-space: nowrap;}}
      .co-grow.co-table :is(th, td):last-child {{padding-right: 8px;}}
      .co-quarter {{grid-template-columns: 1fr 1fr; gap: 14px 16px;}}
      .co-own .co-swipe {{display: block;}}
      .co-pair {{margin-left: -16px; margin-right: -16px;}}
      .co-pair > .co-table {{flex-basis: 100%;}}
      .co-pair > .co-table + .co-table table {{border-left-width: 0;}}
      .co-est.co-fits.co-peers :is(th, td) {{padding-left: 2px; padding-right: 4px;}}
      .co-est.co-fits.co-peers :is(th, td):first-child {{padding-left: 16px; white-space: nowrap;}}
      .co-est.co-fits.co-peers thead tr:last-child th {{font-size: var(--small);}}
      .co-close:has(+ .co-close) {{margin-bottom: 14px;}}
      .co-close + .co-close table {{border-top-width: 1px;}}
      .co-est.co-fits.co-peers :is(th, td):last-child {{padding-right: 8px;}}
      .co-est tbody th small {{display: block; margin: 0 !important; line-height: 14px;}}
      .co-own .co-table {{--names: 146px;}}
      .co-own .co-table :is(th, td) {{padding-right: 6px; white-space: normal;}}
      .co-own .co-table :is(th, td):first-child {{min-width: var(--names); max-width: var(--names); padding-left: 16px;}}
      .co-own .co-table tbody.more th:first-child {{padding-left: 26px;}}
    }}
    @media (max-width: 389px) {{
      .co-now td small {{display: block; width: auto; margin: 0; line-height: 16px; text-align: right;}} .co-now td.none:nth-child(n+3) {{padding-right: 8px;}}
      .co-est.co-fits.co-peers :is(th, td) {{font-size: var(--small);}}
    }}
    @media (max-width: 350px) {{  /* the smallest phones */
    }}
    </style>""")


def _tone(value, better=brief.HIGHER):
    """The color of a change: green when it is good for owners, red when it is bad."""
    if pd.isna(value) or value == 0:
        return ""
    return "up" if (value > 0) == (better == brief.HIGHER) else "down"


def money(value):
    """An amount with two decimals, as analysts write it."""
    if pd.isna(value):
        return ""
    if country_choice.current() is not countries.US:
        return dollars(value)
    size, unit = next(((size, unit) for size, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M")) if abs(value) >= size), (1, ""))
    return f"{'-' if value < 0 else ''}${abs(value) / size:,.2f}{unit}"


# ---------------------------------------------------------------- the summary


def ratio(value, percent):
    return "" if pd.isna(value) else f"{value * 100:,.1f}%" if percent else f"{value:,.1f}" if abs(value) >= 10 else f"{value:,.2f}"


def _joined(first, others, lately):
    """A stock's points from its reports and what was done lately. Three show, and one of each kind at least."""
    lately = list(lately)
    keep = min(len(first), max(3 - len(lately), 1))
    seen = lately[:3 - keep]
    return [*first[:keep], *seen], [*first[keep:], *lately[len(seen):], *others]


def points(periods, row, lately=((), ()), told=False):
    """(good, risky), each as (the points that count most, the others). lately is what insiders, analysts and short sellers did for and against the
    stock. told leaves out a loss that the page has just named."""
    found = brief.highlights(periods, row)
    if told:
        found = found[0], tuple([point for point in some if not point.startswith("Lost ")] for some in found[1])
    return tuple(_joined(*points, new) for points, new in zip(found, lately))


def _live(name, figure):
    """A figure of the key numbers in another place, which the page renews together with them."""
    return f'<span data-now="{html.escape(name, quote=True)}">{figure}</span>'


def six(answers, good, risky):
    """The questions at the top, and behind a press every good and risky point, where there are more than the two that the answers name."""
    def text(one):
        said = html.escape(one.text)
        return said.replace(f" {one.live[1]}.", f" {_live(*one.live)}.", 1) if one.live else said

    cells = "".join(
        f'<a href="#{one.block}" target="_self"{f' class="{one.tone}"' if one.tone else ""}><h3>{html.escape(one.question)}</h3><b>{html.escape(one.short)}</b>{f"<p>{text(one)}</p>" if one.text else ""}</a>' for one in answers
    )
    lists = [(title, [*first, *others]) for title, (first, others) in (("What Looks Good", good), ("What to Watch", risky))]
    count = sum(len(some) for _, some in lists)
    lists = "".join(f'<section><h3>{title}</h3><ul>{"".join(f"<li>{html.escape(point)}</li>" for point in some)}</ul></section>' for title, some in lists if some)
    more = f'<details class="co-more co-points"><summary>{f"All {count}" if count > 2 else "Both"} Good and Risky Points</summary><div>{lists}</div></details>' if any(len([*first, *others]) > 1 for first, others in (good, risky)) else ""
    return f'<div class="co-six">{cells}</div>{more}'


# ---------------------------------------------------------------- the cards


def _against(line, other):
    """The figure to compare with, and beside it in a word how the stock stands against it."""
    if pd.isna(other):
        return cell("")
    side = brief.side(line.now, other, line.percent and line.key != "dividendYield")  # half a percent is a lot between two yields
    if pd.isna(line.now):
        word = ""
    elif line.key in brief.PRICED:
        word = {-1: "cheaper", 0: "similar", 1: "pricier"}[side]
    else:
        word = {-1: "lower", 0: "similar", 1: "higher"}[side]
    return f'<td>{ratio(other, line.percent)}<small class="{_tone(side, line.better)}">{word}</small></td>'


def against_table(compared, years, others="competitors"):
    """A measure on every line: the stock now, what is usual for it, and the middle of its competitors. Two tables, side by side on a computer. compared and years are stock_brief.compare with every measure."""
    if not compared:
        return ""
    owed = " Borrowings to Equity counts loans and bonds against the shareholders' own money. Debt to Equity, as Yahoo Finance counts it, adds leases and the share of minority owners." if any(line.key == "debtToEquity" for line in compared) else ""
    past = f"Usual, Past {years} Years" if years else "Usual, Past Years"
    tables = ""
    price, quality, title = [line for line in compared if line.key in ON_PRICE], [line for line in compared if line.key not in ON_PRICE], "Quality and Debt"
    if len(price) - len(quality) > 1 and price[-1].key == "dividendYield" and not owed:  # a bank, whose debt isn't compared
        quality, price, title = [*quality, price[-1]], price[:-1], "Quality and Dividend"
    halves = (("Price", price), (title, quality))
    longest, there = max(len(chosen) for _, chosen in halves), {line.key for line in compared}
    for title, chosen in halves:
        # A measure without a figure, such as the P/E after a loss, only has a line where the other side is longer, so that both end together
        missing = [key for key in brief.COMPARED if key not in there and (key in ON_PRICE) == (title == "Price")][:longest - len(chosen)]
        found = {line.key: [cell(_live(brief.LIVE[line.key], brief.today(line)) if line.key in brief.LIVE and pd.notna(line.now) else ratio(line.now, line.percent)), _against(line, line.usual), _against(line, line.rivals)] for line in chosen}
        order = [key for key in brief.COMPARED if key in found or key in missing]
        lines = [(html.escape(brief.SHORT.get(key, fundamentals.MEASURES[key].name)), found.get(key, [cell("")] * 3), False) for key in order] if chosen else []
        tables += numbers(["Now", past, wording.title(others)], lines, kind="co-table co-fits").replace("<th></th>", f"<th>{title}</th>", 1) if lines else ""
    return f'<div class="co-now">{tables}</div><p class="co-note">Usual is the middle of its own past years, month by month for whatever moves with the share price, and {wording.title(others)} is the middle of those below.{owed}</p>'


# ---------------------------------------------------------------- analyst estimates


def _filled(value, form):
    """A figure, or a pale n/a when there is none."""
    return cell("n/a", "none") if pd.isna(value) else cell(written(value, form))


def _changed(value, digits=1):
    """A change in green or red, as a cell. One too large to mean anything is left out."""
    if pd.isna(value) or abs(value) > brief.FARTHEST:
        return cell("n/a", "none")
    value = round(value * 100, digits)
    return cell(f"{value:+,.{digits}f}%" if value else "0%", _tone(value))


def _sales_unit(sales):
    """The unit that suits every sales figure in the table: its name, its size and the form of the figures."""
    if country_choice.current() is countries.INDIA:
        return "₹ crore", countries.CRORE, "{:,.0f}"
    largest = max((value for value in sales if pd.notna(value)), default=0)
    return ("$ billion", 1e9, "{:,.2f}") if largest >= 1e9 else ("$ million", 1e6, "{:,.1f}")


def _small_table(title, headings, lines):
    """A table of a few rows. Each line is a name, its cells and whether it is the one that counts."""
    head = "".join(f'<th scope="col">{name}</th>' for name in headings)
    body = "".join(f'<tr class="{"own" if main else ""}"><th scope="row">{name}</th>{"".join(cells)}</tr>' for name, cells, main in lines)
    return f'<div class="co-table co-peers co-fits co-est" tabindex="0"><table><thead><tr class="over"><th colspan="{len(headings) + 1}">{title}</th></tr><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _forecast_table(title, periods, columns):
    """One row per period. columns holds (heading, a value for each period, their form or None for a change)."""
    columns = [column for column in columns if any(pd.notna(value) for value in column[1])]  # one without a single figure is left out

    def line(i, period, quarter):
        cells = [_changed(values[i]) if form is None else _filled(values[i], form) for _, values, form in columns]
        if not period.forecast:  # a year that is over has no range and no analysts
            cells[1:] = [f'<td class="none" colspan="{len(columns) - 1}">Year is over</td>'] if len(columns) > 1 else []
        return f"{period.name}<small>quarter</small>" if quarter else period.name, cells, False

    return _small_table(title, [name for name, _, _ in columns], [line(i, *period) for i, period in enumerate(periods)])


def _forecast_tables(years, quarters):
    """What analysts expect for sales, and beside it for profit per share."""
    rows = [*((year, False) for year in years), *((quarter, True) for quarter in quarters)]
    periods, out = [period for period, _ in rows], ""
    if any(p.sales > 0 for p in periods):  # a drug company may have nothing to sell yet
        unit, size, form = _sales_unit([p.sales for p in periods])
        out += _forecast_table(f"Sales<small>{unit}</small>", rows, [
            ("Average", [p.sales / size for p in periods], form), ("Change", [p.sales_growth for p in periods], None),
            ("Lowest", [p.sales_range[0] / size for p in periods], form), ("Highest", [p.sales_range[1] / size for p in periods], form),
        ])
    if any(pd.notna(p.eps) for p in periods):
        form = "{:,.0f}" if any(abs(p.eps) >= 1000 for p in periods) else "{:,.2f}"  # so that a share worth a fortune fits a phone too
        out += _forecast_table(f"Profit per Share<small>{country_choice.current().sign}</small>", rows, [
            ("Average", [p.eps for p in periods], form), ("Change", [p.eps_growth for p in periods], None),
            ("Lowest", [p.eps_range[0] for p in periods], form), ("Highest", [p.eps_range[1] for p in periods], form),
            ("Analysts", [p.analysts if p.analysts > 0 else np.nan for p in periods], "{:,.0f}"),
        ])
    return out


def _target_prices(row, expected):
    """(lowest, average, highest) price that analysts see in a year, or None."""
    low, mean, high = (facts.number(expected, f"target{name}") for name in ("Low", "Mean", "High"))
    return (low, mean, high) if mean > 0 and high >= low > 0 and row["price"] > 0 else None


def _votes(expected):
    """How many analysts say Buy, Hold and Sell. A missing count is 0."""
    return {name: max(0, 0 if pd.isna(votes := facts.number(expected, field)) else votes) for name, field in (("Buy", "buys"), ("Hold", "holds"), ("Sell", "sells"))}


def _targets(row, expected):
    """Where analysts see the price in a year, and what they say to do. These are their views, passed on as they are."""
    price, out = row["price"], ""
    if prices := _target_prices(row, expected):
        low, mean, high = prices
        asked = facts.number(expected, "targetAnalysts")
        lines = [(name, [cell(exact(value)), _changed(value / price - 1)], name == "Average") for name, value in (("Highest", high), ("Average", mean), ("Lowest", low))]
        out += _small_table(f"Price Target<small>{f'{asked:.0f} analysts, p' if asked > 1 else 'P'}rice used {exact(price)}</small>", ["Price", "From Today"], lines)
    votes = _votes(expected)
    if total := sum(votes.values()):
        lines = [(name, [cell(f"{vote:.0f}"), cell(f"{vote / total:.0%}")], False) for name, vote in votes.items()]
        out += _small_table(f"Ratings<small>{total:.0f} analyst{'s' if total > 1 else ''}</small>", ["Analysts", "Share"], lines)
    return out


def _tile(name, value, note):
    return f"<div>{name}<b>{value}</b><small>{note}</small></div>"


def _whole_sales(value):
    """A year's sales in the table's own unit, so that both show the same figure."""
    if country_choice.current() is countries.INDIA:
        return f"{exact(value / countries.CRORE, 0)} crore"
    return dollars(value)


def _forecast_moved(change):
    """How the profit forecast moved in 90 days, as a value and a note."""
    if change <= -1:
        return '<span class="down">Now a loss</span>', "A profit was expected 90 days ago"
    if abs(change) < 0.005:
        return "About the same", "In the past 90 days"
    return f'<span class="{_tone(change)}">{"Raised" if change > 0 else "Cut"} {abs(change):.1%}</span>', "In the past 90 days"


def _main_estimates(row, expected, years):
    """What the tables below come down to: the usual rating, the average target, the year under way, and where forecasts are heading."""
    out, votes = [], _votes(expected)
    if total := sum(votes.values()):
        most = max(votes.values())
        named = [name for name, vote in votes.items() if vote == most]
        each = " each" if len(named) > 1 else ""
        out.append(_tile("Most Common Rating", " and ".join(named), f"{most:.0f} of {total:.0f} analyst{'s' if total > 1 else ''}{each}"))
    if prices := _target_prices(row, expected):
        change = round((prices[1] / row["price"] - 1) * 100, 1)
        if abs(change) <= brief.FARTHEST * 100:  # a target further away is out of date, so it doesn't lead the block
            out.append(_tile("Average Price Target", exact(prices[1]), f'<span class="{_tone(change)}">{change:+,.1f}%</span> from today' if change else "Same as today"))
    before = next((year.name for year in years if not year.forecast), None)
    ahead = next((year for year in years if year.forecast), None)
    if ahead:
        for name, value, growth, form in (("Sales", ahead.sales, ahead.sales_growth, _whole_sales), ("Profit per Share", ahead.eps, ahead.eps_growth, exact)):
            if pd.isna(value) or (name == "Sales" and value <= 0):
                continue
            known = before and pd.notna(growth) and abs(growth) <= brief.FARTHEST
            change = round(growth * 100, 1) if known else 0
            note = f'<span class="{_tone(change)}">{change:+,.1f}%</span> on {before}' if change else f"same as {before}" if known else ""
            out.append(_tile(name, form(value), f"{ahead.name}, {note}" if note else ahead.name))
        change = facts.number(row, "forecastChange")
        if pd.notna(change):
            out.append(_tile("Profit Forecast", *_forecast_moved(change)))
    return f'<div class="co-quarter co-main">{"".join(out)}</div>' if out else ""


def _own_table(title, unit, years, size, form):
    """Our figure for a year, the range around it, the analysts' average and how far off we usually are."""
    def line(name, figure):
        span = f"{written(figure.low / size, form)} to {written(figure.high / size, form)}"
        return name, [cell(written(figure.middle / size, form)), cell(span), _filled(figure.analysts / size, form), _filled(figure.miss * 100, "{:,.1f}%" if figure.miss < 0.1 else "{:,.0f}%")], False

    return _small_table(f"{title}<small>{unit}</small>", ["Ours", "Our Range", "Analysts", "Usual Miss"], [line(name, figure) for name, figure in years])


def draw_own_estimates(own):
    """BullArrow's own estimates beside the analysts' averages, and the record of both."""
    sales, profit = ([(year.name, figure) for year in own.years if (figure := getattr(year, name))] for name in ("sales", "profit"))
    out = ""
    if sales:
        unit, size, form = _sales_unit([value for _, figure in sales for value in (figure.high, figure.analysts)])
        out += _own_table("Sales", unit, sales, size, form)
    if profit:
        unit, size, form = ("$", 1, "{:,.2f}") if own.per_share else _sales_unit([figure.high for _, figure in profit])
        out += _own_table("Profit per Share" if own.per_share else "Net Profit", unit, profit, size, form)
    st.html(f'<div class="co-pair">{out}</div>')
    held = [round(figure.held * 100) for _, figure in (*sales, *profit)]
    often = f"{min(held)} to {max(held)}" if min(held) < max(held) else f"{held[0]}"
    record = own_estimates.AGAINST
    apart = [f"{name} for {year}" for name, lines in (("sales", sales), ("profit", profit)) for year, figure in lines if pd.notna(figure.analysts) and not figure.low <= figure.analysts <= figure.high]
    reason = f"Analysts' average is outside our range on {_listed(apart)}. They may know something that isn't in the reports yet{', and they leave out one-off costs' if any(name.startswith('profit') for name in apart) else ''}. " if apart else ""
    late = "The company has probably published a newer quarter since, which analysts know and ours don't yet. " if own.behind else ""
    st.html(
        f"<p class=\"co-note\"><b>Analysts have been closer more often than we have:</b> {record['analystsCloser']} times in 100 against {record['oursCloser']}, on {record['results']:,} quarterly profits of 2025 and 2026. "
        f"They typically missed by {record['analysts']:.0%}, and we missed by {record['ours']:.0%}.</p>"
        f'<p class="co-note">Ours come only from SEC reports, the last one filed on {own.filed:%b} {own.filed.day}, {own.filed.year}, without the company\'s guidance or the news. {late}{reason}</p>'
        f'<p class="co-note">In our test on 2020 to 2026, the range held the real figure {often} times in 100. An estimate, not advice. <a href="markets?view=Calendar&part=How+Our+Estimates+Did" target="_self">How Our Estimates Did</a></p>')
    blocks.words([
        ("Ours", "BullArrow's own estimate. A fixed method looks at how thousands of companies with similar figures went on, and gives the middle outcome"),
        ("Our Range", "Where we expect the real figure to end up about 8 times in 10"),
        ("Analysts", "The average of the analysts who follow the company. They leave out one-off costs from profit and we don't, so the two can differ"),
        ("Usual Miss", "In half of the cases our middle figure was off by less than this, when the same number of quarters was known. Tested on 2020 to 2026, with companies that no longer exist counted too. It says n/a where the profit is too small or a loss"),
    ])


def _listed(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def as_analysts_count(expected, periods):
    """Why last year's profit per share isn't the one in its report, or "" where both are about the same."""
    year = next((year for year in facts.estimates(expected) if not year.forecast), None)
    years = tables.pick(periods, YEAR) if len(periods) else periods
    if year is None or pd.isna(year.eps) or years.empty:
        return ""
    same = years.loc[[facts.fiscal_year(pd.Timestamp(end)) == year.name for end in years["periodEnd"]], "eps"].dropna()
    if same.empty or abs(year.eps - same.iloc[-1]) < max(0.05 * abs(year.eps), 0.015) or year.eps * same.iloc[-1] > 0 and not 0.25 < year.eps / same.iloc[-1] < 4:
        return ""  # further apart, one of them may count another number of shares
    return f"Analysts leave out one-off costs and gains, so {exact(year.eps)} for {year.name} is their count. Its report says {exact(same.iloc[-1])}."


def draw_estimates(row, expected, today, note=""):
    years, quarters = facts.estimates(expected), facts.coming_quarters(expected, today)
    if not years and not quarters:
        st.html('<p class="co-note">No analyst forecasts on record. Few or no analysts follow this company.</p>')
        return
    pairs = "".join(f'<div class="co-pair co-close">{tables}</div>' for tables in (_forecast_tables(years, quarters), _targets(row, expected)) if tables)
    st.html(_main_estimates(row, expected, years) + pairs + (f'<p class="co-note co-small">{html.escape(note)}</p>' if note else ""))
    blocks.words([
        ("Average", "The average of what analysts expect, and the reported figure for a year that is over. Forecasts are often too hopeful"), ("Change", "For a year it is against the year before, and for a quarter against the same quarter a year before"),
        ("Profit per Share", "The profit that belongs to one share, also called EPS. Analysts leave out one-off costs, so it can differ from the reported figure"),
        ("Lowest and Highest", "The most careful and the most hopeful analyst. Far apart means that they disagree"),
        ("Price Target", "Where analysts think the price will be in about a year"),
        ("Profit Forecast", "How much the average forecast for the next 12 months has moved in 90 days"),
    ])


# ---------------------------------------------------------------- the latest quarter


def draw_quarter(ticker, changes, today):
    """What moved in the latest quarter, a figure each."""
    out = []
    for line in changes:
        if line.kind == "percent":
            value, points = f"{line.now * 100:,.1f}%", round(line.change * 100, 1)
            change = "" if pd.isna(points) else f"{points:+,.1f} points" if points else "No change"
        else:
            value, change = dollars(line.now), f"{line.change:+.1%}" if pd.notna(line.change) else ""
        if change:
            note = f'<span class="{_tone(round(line.change, 3), line.better)}">{change}</span> on {line.ago}'
        else:
            note = f"{dollars(line.before)} {line.ago}" if pd.notna(line.before) else ""
        out.append(_tile(line.name, value, note))
    owners, trades = data.load("owners"), data.load("trades")
    counted = brief.large_owners(owners[owners["ticker"].eq(ticker)])
    if counted:
        added, cut, known = counted
        out.append(_tile("Large Owners", f"{added} bought, {cut} sold", f"Of the {known} largest institutions"))
    if country_choice.current().filings:
        since = f"{today - pd.Timedelta(days=RECENT_TRADES):%Y-%m-%d}"
        bought, sold = brief.insider_balance(trades[trades["ticker"].eq(ticker) & trades["date"].ge(since)])
        value = "No trades" if not bought and not sold else f"{dollars(bought)} bought" if not sold else f"{dollars(sold)} sold"
        note = f"{dollars(bought)} bought, past 3 months" if bought and sold else "By managers and directors, past 3 months"
        out.append(_tile("Insiders", value, note))
    missing = "No quarterly figures on record." if country_choice.current().filings else "Yahoo Finance has no recent quarterly figures for this company. Its yearly figures are under Financials."
    st.html(f'<div class="co-quarter">{"".join(out)}</div>' if out else f'<p class="co-note">{missing}</p>')


# ---------------------------------------------------------------- the growth table


def draw_growth(found, periods):
    """One table: how fast sales, profit and the share price grew each year, and the return on equity."""
    boxes = tables.growth_boxes(periods) if len(periods) else {}
    price = {"Latest" if span == "1Y" else span: own for span, (own, *_) in found.items()}
    columns = {
        "Sales Growth": dict(boxes.get("Sales Growth", [])), "Profit Growth": dict(boxes.get("Profit Growth", [])),
        "Share Price Growth": price, "Return on Equity": dict(boxes.get(tables.EQUITY_RETURN, [])),
    }

    def figure(rate):
        return cell("" if pd.isna(rate) else f"{rate * 100:,.0f}%".replace("-0%", "0%"))

    lines = [(name, [figure(rates.get(span, float("nan"))) for rates in columns.values()], False) for span, name in (*SPANS, ("Latest", "1 Year"))]
    st.html(numbers(columns, lines, kind="co-table co-fits co-grow") + '<p class="co-note">Growth is per year. Return on equity is the average of those years.</p>')
    years = len(tables.pick(periods, YEAR)) if len(periods) else 0
    if years <= 10:
        st.html(f'<p class="co-note">The reports we have go back {years} years, so longer periods say n/a.</p>' if years > 1 else '<p class="co-note">There are too few yearly reports to measure growth.</p>')


# ---------------------------------------------------------------- the shareholding pattern


def _pattern(row, groups):
    """The table of owners. A group opens to show its largest holders by name."""
    quarters = sorted(next(iter(groups))["shares"])
    names = {**OWNERS, "insiders": OWNERS["insiders"] if country_choice.current().filings else ("Promoters and Insiders", "Founders, parent companies and managers")}
    if not country_choice.current().filings:  # most Indian companies have a promoter with the largest part
        groups = sorted(groups, key=lambda group: ("insiders", "institutions", "public").index(group["key"]))
    known = any(pd.notna(one["change"]) for group in groups for one in group["people"])
    worth = row["marketCap"] * facts.listed_part(row)

    def share(value, digits=2):
        return "" if pd.isna(value) else "<0.01%".replace("<", "&lt;") if 0 < value < 0.0001 else f"{value * 100:.{digits}f}%"

    def line(name, note, values, change, value, kind=""):
        small = f"<small>{html.escape(note)}</small>" if note else ""
        cells = "".join(f"<td>{share(one)}</td>" for one in values)
        return f'<tr class="{kind}"><th scope="row">{name}{small}</th>{cells}{change}<td>{dollars(value * worth) if pd.notna(value) and value > 0 else ""}</td></tr>'

    def person(one):
        change = "<td></td>" if pd.isna(one["change"]) else f'<td class="{_tone(one["change"]) if abs(one["change"]) >= 0.0005 else ""}">{one["change"] * 100:+,.1f}%</td>'.replace(">-0.0%", ">0.0%").replace(">+0.0%", ">0.0%")
        values = [one["shares"].get(quarter, float("nan")) for quarter in quarters] if "shares" in one else [*[float("nan")] * (len(quarters) - 1), one["share"]]
        return line(html.escape(one["name"]), one["note"], values, change, one["share"])

    def heading(text):
        return f'<tr class="head"><th scope="row">{text}</th>{"<td></td>" * (len(quarters) + 2)}</tr>'

    body = ""
    for group in groups:
        name, note = names[group["key"]]
        values = [group["shares"][quarter] for quarter in quarters]
        points = (values[-1] - values[-2]) * 100 if len(values) > 1 and brief.next_to(*quarters[-2:]) else float("nan")
        change = "<td></td>" if pd.isna(points) else f'<td class="{_tone(points) if abs(points) >= 0.005 else ""}">{points:+.2f} points</td>'
        if group["count"] > 0:
            note = f"{group['count']:,.0f} funds, banks, insurers and pensions"
        inside = ""
        if group["people"]:
            if len([quarter for quarter in quarters if group.get("counts", {}).get(quarter, 0) > 0]) > 1:
                cells = "".join(f'<td>{group["counts"][quarter]:,.0f}</td>' if group["counts"].get(quarter, 0) > 0 else "<td></td>" for quarter in quarters)
                inside = f'<tr><th scope="row">Number of Institutions</th>{cells}<td></td><td></td></tr>'
            inside += (heading("Largest Institutions") if group["funds"] else "") + "".join(map(person, group["people"]))
        if group["funds"]:
            inside += heading("Largest Funds, Mostly Run by These Institutions") + "".join(map(person, group["funds"]))
        label = f'<label><input type="checkbox" aria-label="Show the names">{name}</label>' if inside else name
        body += f'<tbody>{line(label, note, values, change, values[-1])}</tbody>'
        body += f'<tbody class="more">{inside}</tbody>' if inside else ""
    head = "".join(f'<th scope="col">{pd.Timestamp(quarter):%b %Y}</th>' if quarter else '<th scope="col">Owns</th>' for quarter in quarters)
    changed = '<th scope="col">Change<small>in a quarter</small></th>' if known or len(quarters) > 1 else "<th></th>"
    table = f'<div class="co-table" tabindex="0"><table><thead><tr><th></th>{head}{changed}<th scope="col">Worth</th></tr></thead>{body}</table></div>'
    kinds = [(kind, names[group["key"]][0], group["shares"][quarters[-1]]) for kind, group in zip("abc", groups)]
    split = '<div class="co-split" aria-hidden="true">' + "".join(f'<i class="{kind}" style="--part: {part * 1000:.0f}"></i>' for kind, _, part in kinds if part > 0) + "</div>"
    legend = '<div class="co-legend">' + "".join(f'<span class="{kind}"><i></i>{name} <b>{part:.1%}</b></span>' for kind, name, part in kinds) + "</div>"
    hint = '<p class="co-note co-swipe">Swipe the table to the right for earlier quarters.</p>' if len(quarters) > 1 else ""  # on a phone only
    return split + legend + hint + table


def _trades(trades):
    rows = "".join(
        f'<tr><th scope="row">{html.escape(str(r.insider))}<small>{html.escape("" if pd.isna(r.position) else str(r.position))}</small></th>'
        f'<td class="{"up" if r.kind == ownership.BUY else "down"}">{"Bought" if r.kind == ownership.BUY else "Sold"}</td><td>{dollars(r.value)}</td>'
        f"<td>{pd.Timestamp(r.date):%b} {pd.Timestamp(r.date).day}, {pd.Timestamp(r.date).year}</td><td>{exact(r.price)}</td></tr>"
        for r in trades.itertuples()
    )
    head = "".join(f'<th scope="col">{name}</th>' for name in ("Trade", "Amount", "Date", "Price"))
    return f'<div class="co-table" tabindex="0"><table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _bosses(ticker):
    """How many officers and directors bought and sold each year, and what followed at all companies. Nothing without the private file."""
    years = insider_years.of(ticker)
    drawn = insider_years.draw(years)
    if not drawn:
        return ""
    (bought, usual), (sold, usual_sold) = insider_years.AFTER["bought"], insider_years.AFTER["sold"]
    return (
        f'<p class="iy-say">{insider_years.headline(years, insider_years.until())}</p>'
        '<div class="co-legend iy-key"><span><i></i>Officers and directors who bought</span><span class="b"><i></i>Who sold</span></div>' + drawn +
        f'<p class="iy-means"><b>Does it tell where a stock goes? Hardly.</b> In the year after insiders bought, {bought} in 100 stocks beat the S&amp;P 500. At other companies of the same '
        f"size it was {usual} in 100. After sales it was {sold}, against {usual_sold}. We counted all US companies with such reports from late 2016 to 2025.</p>"
        '<p class="iy-title">Trades of the Past Six Months</p>'
    )


def owner_names():
    return {**{key: name for key, (name, _) in OWNERS.items()}, **({} if country_choice.current().filings else {"insiders": "Promoters and Insiders"})}


def owner_groups(ticker, row):
    """stock_brief.owner_groups, from the saved files."""
    def of(name):
        table = data.load(name)
        return table[table["ticker"].eq(ticker)]

    past, named = data.past_owners(ticker)
    return brief.owner_groups(row, of("ownership"), of("owners"), of("holders"), india=not country_choice.current().filings, past=past, named=named)


def draw_owners(ticker, row, share_count):
    """Who owns the company, what its insiders traded, and how many shares there are. share_count is a finished table."""
    trades, filed = data.load("trades"), country_choice.current().filings
    trades = trades[trades["ticker"].eq(ticker)]
    groups = owner_groups(ticker, row)
    parts = [("Who Owns It", _pattern(row, groups) if groups else '<p class="co-note">Not on record.</p>')]
    if filed:
        parts.append((f"Insider Trades ({len(trades)})" if len(trades) else "Insider Trades", _bosses(ticker) + (_trades(trades) if len(trades) else '<p class="co-note">No trades in the past six months.</p>')))
    if share_count:
        parts.append(("Number of Shares", share_count))
    pick = "".join(f'<label><input type="radio" name="co-own" class="o{i}"{" checked" if i == 0 else ""}>{name}</label>' for i, (name, _) in enumerate(parts))
    st.html(f'<div class="co-own"><div class="co-groups" role="radiogroup" aria-label="What to show">{pick}</div>' + "".join(f'<div class="p{i}">{inside}</div>' for i, (_, inside) in enumerate(parts)) + "</div>")
    st.html('<p class="co-note">' + (
        "Institutions come from their reports to the SEC, due 45 days after a quarter ends. Earlier quarters aren't known for insiders, funds and the public. Insider trades are open-market buys and sales of the past six months. Shares lent to short sellers count twice, so the groups are rounded to fit 100%."
        if filed else "Names come from each owner's last filing, so some are missing and some are a year old. The split into foreign, Indian and government institutions isn't in our source.")
        + (" This company has more than one kind of share. The figures here are about the kind that trades under this ticker." if groups and facts.listed_part(row) < facts.ONE_KIND else "") + "</p>")
