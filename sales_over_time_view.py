"""What Drives Its Sales on US stock pages: sales by product, by business and by place over the years, and what each part added.
Words and drawing only. sales_over_time.py joins the years, build_sales_over_time.py collects them, docs/sales-over-time.md has sources and limits."""

import functools
import gzip
import html
import json
import re
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
import streamlit as st

import sales_split as split
import stock_case as case
import stock_lines

FILE = Path(__file__).resolve().parent / ".cache" / "sales-over-time" / "sales-over-time.json.gz"  # private: see build_sales_over_time.py
FILING = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{number}-index.htm"
LEAST_YEARS = 3
MOST_ROWS = 7
SAME_SALES = .98, 1.02  # the parts together against the sales on the page
AGAIN = .8  # of sales in products that are the businesses under the same name
OTHER_INCOME = .95  # of the sales on the page, if they hold income that no part brings, such as Chevron's share in other companies
EXACT = .0003  # up to which the parts and all sales differ by rounding only
STILL = .01  # sales that moved by less neither grew nor fell
BIG = .10  # of sales, from which a part is worth a headline
SHIFT = .10  # of sales, that a part has to win or lose to be the story
REST = .005
NEARLY = .9  # of sales, from which the other parts hardly matter
ALL = .99  # of sales, from which there is nothing to split
LEAST_NAMED = .05  # of sales, from which the line at the top of the page names a part
TINY = .002  # of all sales. From less, a yearly growth rate says nothing
VIEWS = {"products": "By Product", "businesses": "By Business", "places": "By Place"}


class View(NamedTuple):
    key: str
    ends: list  # days
    rows: pd.DataFrame  # one line for each part and one column for each day, the largest first and what is left over last
    head: str
    more: str
    limits: list


@functools.cache
def load():
    """{ticker: entry}. Empty without the file, as in a visitor's browser."""
    return json.loads(gzip.decompress(FILE.read_bytes()))["companies"] if FILE.exists() else {}


NAMES = {  # as they are written elsewhere. The SEC's file has them without spaces and signs
    "Wearables Home and Accessories": "Wearables, Home and Accessories", "Sams Club US": "Sam’s Club US", "US Canada": "US and Canada", "US Canada and Latin America": "US, Canada and Latin America", "Med Tech": "MedTech", "Datacenter": "Data Center", "Third Party Seller Services": "Third-Party Seller Services",
    "Defense Space and Security": "Defense, Space and Security", "Communications Media and Technology": "Communications, Media and Technology", "Other Europe Middle East Africa": "Other Europe, Middle East and Africa", "Service and Retailing Businesses": "Service and Retailing", "High Touch Solutions NA": "High-Touch Solutions North America", "Mc Lane Company": "McLane", "Pilot Travel Centers LLC": "Pilot Travel Centers",
    "Asia Pacific Japan and China": "Asia Pacific, Japan and China", "Europe Middle East and Africa": "Europe, Middle East and Africa", "Europe Middle East and North Africa": "Europe, Middle East and North Africa",
}
WITH_THE = {"US", "United States", "United Kingdom", "United Arab Emirates", "Netherlands", "Philippines", "Americas", "Middle East"}
PLACES = set("us usa united states america americas north south latin central europe european emea middle east eastern western africa asia asian pacific apac japan china greater mainland hong kong taiwan korea india canada mexico brazil australia new zealand singapore germany kingdom uk france international domestic foreign outside other countries rest of the world and including excluding all region regions markets head office".split())


def spoken(name):
    """A part's name for people."""
    name = split.said(re.sub(r"(?<=[a-z])(including|excluding)(?=[A-Z])", lambda found: found[1].title(), name)).replace("OE Ms", "OEMs").replace("Businessto ", "Business to ").replace("Saa SS oftware", "SaaS Software").replace("NG Ls", "NGLs").replace("EP roducts", "eProducts").replace("Software As AS ervice", "Software as a Service")
    name = re.sub(r"\bUs\b", "US", name)
    name = re.sub(r"(?<=[a-z]{4})income\b", " Income", name)  # Financingincome
    return NAMES.get(name, name)


def only_places(names):
    """Whether these businesses are regions."""
    return split.only_places(names) or all(set(re.findall(r"[a-z]+", spoken(name).lower())) <= PLACES for name in names)


def _table(found):
    table = pd.DataFrame(found["parts"], index=[pd.Timestamp(str(end)) for end in found["ends"]], dtype=float).T
    if "NonUs" in table.index and (len(table) > 2 or not set(table.index) & {"US", "UnitedStates", "GeographicDistributionDomestic"}):  # what is left beside the countries that it names
        table = table.rename(index={"NonUs": "OtherCountries"})
    table.index = [spoken(name) for name in table.index]
    table = table.groupby(level=0, sort=False).sum()
    last = table.index.str.contains(split.LEFTOVER)
    table = table.iloc[np.lexsort((-table.iloc[:, -1].to_numpy(), last))]
    if len(table) > MOST_ROWS:
        rest = table.iloc[MOST_ROWS - 1:]
        table = pd.concat([table.iloc[:MOST_ROWS - 1], rest.sum().to_frame(f"{len(rest)} Smaller Ones").T])
    return table


def _leftover(name):
    return name.endswith(" Smaller Ones") or bool(split.LEFTOVER.search(name))


def percent(value):
    """A share in a sentence or a table."""
    return "under 1%" if 0 < value < .005 else f"{value:.0%}"


def the(name):
    if name == "Outside the US":
        return "sales outside the US"
    return f"the {name}" if name in WITH_THE or name.startswith(("Rest of", "US and ")) else name


def _first(text):
    return text[:1].upper() + text[1:] if not text.startswith("i") or not text[1:2].isupper() else text  # iPhone


def _fell_before(values):
    """How many years in a row it fell before the newest one."""
    steps, count = np.diff(values)[:-1], 0
    while count < len(steps) and steps[-1 - count] < 0:
        count += 1
    return count


def told(rows, place):
    """(headline, the figures behind it, what this can't prove). It says what happened, never why, and one year is never called a turn."""
    total = rows.sum()
    now, before = total.iloc[-1], total.iloc[-2]
    moved, share, first = now - before, rows.iloc[:, -1] / now, rows.iloc[:, 0] / total.iloc[0]
    added = rows.iloc[:, -1] - rows.iloc[:, -2]
    named = [name for name in rows.index if not _leftover(name)] or list(rows.index)
    call = the
    within = lambda name: "outside the US" if name == "Outside the US" else f"in {the(name)}"
    largest = share[named].idxmax()
    kind = "largest named part" if share.max() > share[largest] else "largest part"
    span, begin = rows.shape[1] - 1, rows.columns[0].year
    limits, more, used = [], [], set()
    shift = (share - first)[named]
    winner = shift.abs().idxmax()
    rate = (rows.iloc[:, -1] / rows.iloc[:, -2].where(rows.iloc[:, -2] > 0) - 1)[named]
    quick = rate[share[named] >= BIG].dropna()
    down = _fell_before(rows.loc[quick.idxmax()].to_numpy()) if len(quick) else 0
    most = added[named].idxmax() if moved > 0 else added[named].idxmin()
    part = added[most] / moved if moved else 0
    rest = abs(moved - added[most]) >= REST * before  # what everything else did is worth a word
    if share[largest] >= NEARLY and share.drop(largest).max() < SHIFT:
        head = f"Nearly all of its sales are {'outside the US' if largest == 'Outside the US' else f'in {call(largest)}'}: {percent(share[largest])}." if place else f"{_first(call(largest))} is nearly all of its business: {percent(share[largest])} of sales."
        if abs(moved) >= STILL * before:
            more.append(f"All sales {'grew' if moved > 0 else 'fell'} {abs(moved) / before:.0%} last year.")
        used.add(largest)
    elif abs(moved) >= STILL * before and part > 1 and rest and moved > 0:
        head = f"Without the growth {within(most)}, sales would have fallen last year."
        more.append(f"{_first(call(most))} added {money(added[most])}. Everything else together sold {money(added[most] - moved)} less.")
        used.add(most)
    elif abs(moved) >= STILL * before and part > 1 and rest:
        head = f"Without the fall {within(most)}, sales would have grown last year."
        more.append(f"{_first(call(most))} sold {money(-added[most])} less. Everything else together sold {money(moved - added[most])} more.")
        used.add(most)
    elif abs(moved) >= STILL * before and part >= .505:
        head = f"{_first(call(most))} brought {'nearly all' if part >= .95 else 'most'} of last year’s {'growth' if moved > 0 else 'fall in sales'}."
        more.append(f"It made up {min(part, 1):.0%} of the {'growth' if moved > 0 else 'fall'}, and {percent(share[most])} of all sales.")
        used.add(most)
    elif down >= 2 and rate[quick.idxmax()] >= .03:
        most = quick.idxmax()
        head = f"{_first(call(most))} grew fastest last year, after {_number(down)} years of falling sales."
        more.append(f"Sales {'there ' if place else ''}rose {rate[most]:.0%}. One strong year doesn’t prove a turn.")
        used.add(most)
    elif abs(shift[winner]) >= SHIFT:
        head = f"{_first(call(winner))} went from {percent(first[winner])} to {percent(share[winner])} of sales since {begin}."
        used |= {winner}
    elif len(named) > 1 and (added[named] < 0).all():
        head = "Sales fell in every place last year." if place else "Every part sold less last year."
    elif len(quick) and rate[quick.idxmax()] >= max(.1, 1.5 * moved / before) and moved > 0:
        most = quick.idxmax()
        head = f"{_first(call(most))} grew fastest last year, by {rate[most]:.0%}."
        more.append(f"It made up {min(added[most] / moved, 1):.0%} of the growth, and {percent(share[most])} of all sales.")
        used.add(most)
    else:
        head = f"{_first(call(largest))} is the {kind}, with {percent(share[largest])} of sales."
        used.add(largest)
    if winner not in used and abs(shift[winner]) >= SHIFT / 2:
        more.append(f"{_first(call(winner))} went from {percent(first[winner])} to {percent(share[winner])} of all sales since {begin}.")
        used.add(winner)
    if largest not in used:
        more.append(f"The {kind} is {call(largest)}, with {percent(share[largest])}.")
    values = rows.loc[largest].to_numpy()
    falls = int((np.diff(values) < 0).sum())
    where = "outside the US" if largest == "Outside the US" else f"{'in' if place else 'of'} {call(largest)}"
    if span >= 5 and falls >= span * .75:
        more.append(f"Sales {where} fell in {falls} of the last {span} years.")
    elif span >= 5 and falls >= span * .4:
        limits.append(f"Sales {where} swing. They fell in {falls} of the last {span} years, so one good or bad year says little.")
    return head, " ".join(more), limits


def _number(count):
    return {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}.get(count, str(count))


def money(value):
    for size, name in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if abs(value) >= .9995 * size:
            number = value / size * (1 + 1e-9)
            return f"${number:,.0f} {name}" if abs(number) >= 99.95 else f"${number:,.1f} {name}"
    return f"${value:,.0f}"


def brief(value, sign=False):
    before = "−" if value < 0 else "+" if sign and value > 0 else ""
    for size, letter in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= .9995 * size:
            number = abs(value) / size * (1 + 1e-9)
            return f"{before}${number:,.0f}{letter}" if number >= 999.5 or letter in "MK" and number >= 9.95 else f"{before}${number:,.1f}{letter}"
    return f"{before}${abs(value):,.0f}"


def _checked(table, filed, least=SAME_SALES[0]):
    """The table without the years, and those before them, in which the parts add up to other sales than the financial statements have."""
    if filed is None or not len(filed):
        return table
    years = filed[filed["kind"].eq("year")]
    days = pd.to_datetime(years["end"])
    for at in range(table.shape[1] - 1, -1, -1):
        own = years[(days - table.columns[at]).dt.days.abs() <= 10]
        known = own[[name for name in ("sales", "salesFirst") if name in own]].to_numpy(dtype=float).ravel()  # as restated later, and as first reported
        known = known[np.isfinite(known) & (known > 0)]
        if len(known) and not any(least <= table.iloc[:, at].sum() / one <= SAME_SALES[1] for one in known):
            return table.iloc[:, at + 1:]
    return table


def _usable(found, sales, filed=None):
    """The table of one list, or None where it is too short, unreadable, or not the sales on the page."""
    if not found or len(found["ends"]) < LEAST_YEARS or not split.readable(found["parts"]):
        return None
    table = _table(found)
    least = SAME_SALES[0] if table.iloc[:, -1].sum() / sales >= SAME_SALES[0] else OTHER_INCOME
    table = _checked(table, filed, least)
    if table.shape[1] < LEAST_YEARS or len(table) < 2 or table.iloc[:, -1].max() > ALL * table.iloc[:, -1].sum() or not least <= table.iloc[:, -1].sum() / sales <= SAME_SALES[1]:
        return None
    return table


def products_say_nothing(table):
    return table.index[0] == "Sales and Other Operating"  # beside income from other companies, as at Exxon


def _apart(gap, sales):
    """What the newest report has in all sales or takes off them that none of the parts has, in one sentence."""
    if abs(gap) <= EXACT * sales:
        return []
    return [f"{_first(money(-gap))} of its total belongs to none of these parts." if gap < 0 else f"The company takes {money(gap)} off its total that belongs to none of these parts."]


def _keeps(view, table, entry):
    """The part that leaves far more of the profit than of the sales, in one sentence, if there is one."""
    profit, goods = entry.get("profit"), entry.get("goods")
    share = table.iloc[:, -1] / table.iloc[:, -1].sum()
    if profit and profit["of"] == view:
        left, of_all = {spoken(name): values[-1] for name, values in profit["parts"].items()}, "what is left after direct costs" if profit["kind"] == "GrossProfit" else "the profit of all parts together"
    elif goods and view == "products":
        left, of_all = {spoken(name): values[-1] for name, values in goods["left"].items()}, "what is left after direct costs"
        share = pd.Series({spoken(name): values[-1] for name, values in goods["sales"].items()})
        share = share / share.sum()
    else:
        return ""
    if len(left) < 2 or min(left.values()) <= 0 or not set(left) <= set(share.index):
        return ""
    best = max(left, key=lambda name: left[name] / sum(left.values()) - share[name])
    kept = left[best] / sum(left.values())
    return f"{_first(the(best))} {'are' if best in ('Services', 'Products') else 'is'} {percent(share[best])} of sales, but {percent(kept)} of {of_all}." if kept - share[best] >= SHIFT else ""


class Page(NamedTuple):
    views: list
    countries: pd.DataFrame  # beside a list of regions, or None
    goods: dict
    profit: dict
    number: str
    cik: int


def page(entry, row, periods, filed=None):
    """What the block shows for one stock, or None."""
    years = case.tables.pick(periods, case.YEAR) if len(periods) else ()
    if not entry or not len(years) or not case.same_money(row, periods):
        return None
    day = pd.Timestamp(str(next(found["ends"][-1] for name in VIEWS if (found := entry.get(name)))))
    own = years.tail(2)
    own = own[(pd.to_datetime(own["periodEnd"]) - day).dt.days.abs() <= 10]
    if own.empty or not own["revenue"].iloc[-1] > 0:
        return None
    sales = own["revenue"].iloc[-1] * 1e6
    lists = {name: entry.get(name) for name in VIEWS}
    tables = {name: _usable(found, sales, filed) for name, found in lists.items()}
    countries = None
    if tables["businesses"] is not None and only_places(lists["businesses"]["parts"]):  # its businesses are regions, as at Apple
        countries = tables["places"]
        tables["places"], tables["businesses"] = tables["businesses"] if len(set(lists["businesses"]["parts"]) - {"CorporateNonSegment"}) > 1 else tables["places"], None
        countries = None if tables["places"] is countries else countries
    if tables["products"] is not None and set(lists["products"]["parts"]) <= split.GENERAL and (tables["businesses"] is not None or len(tables["products"]) < 2):
        tables["products"] = None
    if tables["products"] is not None:  # a list that says only "Products" and what is left over
        table = tables["products"]
        if table.index[0] in ("Products", "Product") and (tables["businesses"] is not None or table.iloc[0, -1] >= .8 * table.iloc[:, -1].sum()):
            tables["products"] = None
    if tables["products"] is not None and tables["businesses"] is not None:  # a list that only cuts off a little, or names the businesses again
        products, businesses = tables["products"], tables["businesses"]
        again = products.iloc[:, -1][[name in businesses.index for name in products.index]].sum() / products.iloc[:, -1].sum()
        if again >= AGAIN or len(products) == 2 and len(businesses) > 3 and products.index[0] not in ("Products", "Product", "Services"):
            tables["products"] = None
    if tables["products"] is not None and products_say_nothing(tables["products"]):
        tables["products"] = None
    if tables["products"] is not None and tables["businesses"] is not None and len(tables["products"]) == len(tables["businesses"]) and np.allclose(sorted(tables["products"].iloc[:, -1]), sorted(tables["businesses"].iloc[:, -1]), rtol=.01):
        tables["products" if tables["businesses"].shape[1] >= tables["products"].shape[1] or entry.get("profit") else "businesses"] = None
    views = []
    for name, table in tables.items():
        if table is not None:
            head, more, limits = told(table, name == "places")
            limits += _apart(table.iloc[:, -1].sum() - sales, sales)
            views.append(View(name, list(table.columns), table, head, f"{more} {_keeps(name, table, entry)}".strip(), limits))
    if not views:
        return None
    return Page(views, countries, entry.get("goods"), entry.get("profit"), entry["number"], entry["cik"])


def of(ticker, row, periods, filed=None):
    """filed holds its rows of filed_history.py, to check the parts against."""
    return page(load().get(ticker), row, periods, filed)


def headline(found):
    return found.views[0].head


def sells(found):
    """What brings in its sales, in one sentence for the top of the page: the largest parts of the newest year, or nothing."""
    view = found.views[0]
    values = view.rows.iloc[:, -1]
    share = values / values.sum()
    share = share[[not _leftover(name) and part >= LEAST_NAMED for name, part in share.items()]].nlargest(3)
    if share.empty:
        return ""
    if view.key == "places":
        name = share.index[0]
        return f"{percent(share.iloc[0])} of its sales come from {'outside the US' if name == 'Outside the US' else the(name)}."
    named = [f"{name} ({percent(part)})" for name, part in share.items()]
    if len(named) == 1:
        return f"{_first(share.index[0])} brings in {percent(share.iloc[0])} of its sales."
    return f"What brings in its sales: {', '.join(named[:-1])} and {named[-1]}."


def short(found):
    rows = found.views[0].rows
    total = rows.iloc[:, -1].sum()
    change = lambda values: rate_cell(values.iloc[-1], values.iloc[-2], 1)
    return stock_lines.table(["", "Part of Sales", "Last Year"], [(name, [percent(values.iloc[-1] / total), change(values)]) for name, values in list(rows.iterrows())[:4]])


def rate_cell(now, before, years, total=0):
    """(growth a year, its class)."""
    if before <= 0 and now > 0:
        return "New", ""
    if before <= max(0, TINY * total) or now <= 0:
        return "n/a", ""
    value = (now / before) ** (1 / years) - 1
    if value > 9.995:
        return "n/a", ""
    text = f"{abs(value):.0%}"
    return ("0%", "") if text == "0%" else (f"{'−' if value < 0 else '+'}{text}", "down" if value < 0 else "")


def _bars(values, top=None):
    top, wide = top or max(max(values), 1), 100 / len(values)
    part = min(.86, .15 * len(values))  # three years are no wall
    drawn = [f"M{at * wide + wide * (1 - part) / 2:.2f} 40v-{max(value, 0) / top * 38:.1f}h{wide * part:.2f}V40z" for at, value in enumerate(values)]
    return f'<svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><path class="was" d="{"".join(drawn[:-1])}"/><path class="now" d="{drawn[-1]}"/></svg>'


def _cell(cell):
    return f'<td class="{cell[1]}">{cell[0]}</td>' if cell[1] else f"<td>{cell[0]}</td>"


def _main(view):
    rows, years = view.rows, view.rows.shape[1] - 1
    total, begin, end = rows.sum(), view.ends[0].year, view.ends[-1].year
    whole = total.iloc[-1]
    def line(name, values, own=""):
        cells = [(brief(values.iloc[-1]), ""), (percent(values.iloc[-1] / whole).replace("under ", "&lt;"), ""), rate_cell(values.iloc[-1], values.iloc[-2], 1), rate_cell(values.iloc[-1], values.iloc[0], years, total.iloc[0])]
        return f'<tr{own}><th scope="row">{html.escape(name)}</th><td class="so-bars">{_bars(values)}</td>{"".join(map(_cell, cells))}</tr>'
    body = "".join(line(name, values) for name, values in rows.iterrows())
    kind = {"products": "Product", "businesses": "Business", "places": "Place"}[view.key]
    return (f'<table class="so-main"><thead><tr><th>{kind}</th><th class="so-bars"><span>{begin}</span><span>Sales by Year</span><span>{end}</span></th><th>Sales {end}</th><th>Part of Sales</th><th>Last Year</th><th>A Year Since {begin}</th></tr></thead>'
            f'<tbody>{body}{line("All Sales", total, " class=so-all")}</tbody></table>')


def _added(view, back, title):
    added = (view.rows.iloc[:, -1] - view.rows.iloc[:, -1 - back]).sort_values(ascending=False)
    if added.sum() < 0:
        added = added[::-1]
    moved, longest = added.sum(), added.abs().max() or 1
    lines = "".join(f'<li><span>{html.escape(name)}</span><i><u{" class=down" if value < 0 else ""} style="width:{abs(value) / longest:.1%}"></u></i><b>{brief(value, True)}</b></li>' for name, value in added.items())
    before = view.rows.iloc[:, -1 - back].sum()
    said = f"Sales {'grew' if moved > 0 else 'fell'} by {money(abs(moved))}." if abs(moved) >= .0005 * before else "Sales stayed the same."
    return f"<section><h4>{title}</h4><p>{said} The change of each part:</p><ul>{lines}</ul></section>"


def _left(title, note, lines, ends, sales):
    """What is left of the sales of each part. lines is {name: profit by year}, sales {name: sales by year}."""
    now = {name: values[-1] for name, values in lines.items()}
    good = min(now.values()) > 0
    all_of, top = sum(now.values()), max(max(max(values) for values in lines.values()), 1)
    begin, end = ends[0].year, ends[-1].year
    began = {name: values[0] for name, values in lines.items()}
    shares = good and min(began.values()) > 0 and len(ends) >= LEAST_YEARS
    head = "".join(f"<th>{text}</th>" for text in ["", f"Left in {end}", "Of $100 of Sales", *(["Part of All"] if good else []), *([f"In {begin}"] if shares else [])])
    body = ""
    for name in sorted(now, key=now.get, reverse=True):
        kept = now[name] / sales[name] * 100 if sales[name] > 0 else np.nan
        cells = [(brief(now[name]), "down" if now[name] < 0 else ""), ("n/a" if not np.isfinite(kept) or abs(kept) > 999 else f"{'−' if kept < 0 else ''}${abs(kept):.0f}", "down" if kept < 0 else "")]
        cells += [(percent(now[name] / all_of), "")] if good else []
        cells += [(percent(began[name] / sum(began.values())), "")] if shares else []
        body += f'<tr><th scope="row">{html.escape(spoken(name))}</th>{"".join(map(_cell, cells))}</tr>'
    return f'<section class="so-wide"><h4>{title}</h4><p>{note}</p><table class="so-left"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>'


def _profit(found, view):
    """What each part leaves, where the company gives it for the parts of this view."""
    out, days = "", lambda ends: [pd.Timestamp(str(end)) for end in ends]
    profit, goods = found.profit, found.goods
    shown = {"businesses": view.key == "businesses" or view.key == "places" and found.countries is not None, "products": view.key == "products"}
    if profit and shown[profit["of"]] and len(profit["parts"]) <= MOST_ROWS:
        gross = profit["kind"] == "GrossProfit"
        sales = {name: view.rows[view.ends[-1]].get(spoken(name), np.nan) for name in profit["parts"]}
        if all(np.isfinite(list(sales.values()))):
            what = ("What Is Left After Direct Costs", "Before research, offices, advertising, interest and tax.") if gross else ("What Each Part Leaves as Profit", "Before head office costs, interest and tax, as the company counts it." if profit["kind"] == "OperatingIncomeLoss" else "Before tax, as the company counts it.")
            out += _left(*what, profit["parts"], days(profit["ends"]), sales)
    if goods and view.key == "products" and not out:
        out += _left("What Is Left After Direct Costs", "Before research, offices, advertising, interest and tax. The company gives it only for all products and all services together.", goods["left"], days(goods["ends"]), {name: values[-1] for name, values in goods["sales"].items()})
    return out


def _countries(table):
    if table is None:
        return ""
    now, was = table.iloc[:, -1] / table.iloc[:, -1].sum(), table.iloc[:, 0] / table.iloc[:, 0].sum()
    parts = "".join(f"<div><b>{percent(now[name])}</b><span>{html.escape(name)}. In {table.columns[0].year} it was {percent(was[name])}.</span></div>" for name in table.index[:4])
    return f'<section class="so-wide"><h4>Which Countries It Names</h4><div class="so-named">{parts}</div></section>'


def _limits(found, view):
    out = list(view.limits)
    if view.key == "products":
        out.append("It shows money, not the number sold. So it can’t tell whether more was sold or prices went up.")
    if view.key == "places":
        out.append("Each company draws its own regions, so they can’t be compared with those of another company. Sales in other currencies also move with the dollar.")
    out.append("Buying or selling a business changes these figures too.")
    if view.ends[0].year > found.views[0].ends[-1].year - 14:
        out.append(f"Years before {view.ends[0].year} are left out, because the reports before were cut up differently or don’t have the figures as data.")
    return "".join(f"<li>{html.escape(text)}</li>" for text in out)


def _view(found, view, at):
    span = len(view.ends) - 1
    grown = _added(view, 1, "What Moved Sales Last Year") + (_added(view, span, f"What Moved Sales Since {view.ends[0].year}") if span > 1 else "")
    return (f'<div class="so-view v{at}"><p class="so-say">{html.escape(view.head)}</p><p class="so-sub">{html.escape(view.more)}</p>{_main(view)}'
            f'<div class="so-two co-rest">{grown}{_profit(found, view)}{_countries(found.countries) if view.key == "places" else ""}<section class="so-wide so-not"><h4>What This Doesn’t Show</h4><ul>{_limits(found, view)}</ul></section></div>{stock_lines.more("Show What Moved Sales")}</div>')


def draw(found, c):
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    pick = "".join(f'<label><input type="radio" name="so-view" class="s{at}"{"" if at else " checked"}>{VIEWS[view.key]}</label>' for at, view in enumerate(found.views))
    pick = f'<div class="so-pick" role="radiogroup" aria-label="How sales are split">{pick}</div>' if len(found.views) > 1 else ""
    shown = " ".join(f".so:has(.s{at}:checked) .v{at} {{display: block;}}" for at in range(len(VIEWS)))
    whole = "" if any("none of these parts" in line for view in found.views for line in view.limits) else " The parts of each year add up to all of its sales."
    link = f'<a href="{FILING.format(cik=found.cik, folder=found.number.replace("-", ""), number=found.number)}" target="_blank" rel="noopener">yearly report to the SEC</a>'
    day = found.views[0].ends[-1]
    st.html(f"""<style>
.so {{color: {c["ink"]}; font-size: var(--text); line-height: 1.5;}} .so :is(p, ul, h4) {{margin: 0; padding: 0;}} .so ul {{list-style: none;}}
.so .so-pick {{display: flex; gap: 8px; margin: 2px 0 14px;}} .so .so-pick label {{position: relative; display: flex; align-items: center; min-height: 42px; padding: 0 16px; border: 1px solid {c["line"]}; border-radius: 10px; font-weight: 500; color: {c["muted"]}; cursor: pointer;}}
.so .so-pick input {{position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer;}} .so .so-pick label:has(:checked) {{border-color: {c["accent"]}; background: {c["tint"]}; color: {c["ink"]};}} .so .so-pick label:has(:focus-visible) {{outline: 2px solid {c["accent"]};}}
.so .so-view {{display: {"none" if pick else "block"};}} {shown if pick else ""}
.so .so-say {{font-size: var(--block-title); font-weight: 600; line-height: 1.4; text-wrap: pretty;}} .so .so-sub {{margin: .25rem 0 1rem; color: {c["muted"]}; max-width: 62rem;}}
.so table {{width: 100%; border-collapse: separate; border-spacing: 0; margin: 0; font-size: var(--text); font-variant-numeric: tabular-nums;}}
.so :is(th, td) {{padding: 9px 14px; border: 0; border-top: 1px solid {c["line"]}; border-left: 1px solid {c["line"]}; text-align: right; font-weight: 600; background: none; color: {c["ink"]};}} .so tr > :first-child {{text-align: left; border-left: 0;}}
.so thead th {{border-top: 0; background: {c["tint"]}; font-size: var(--small); font-weight: 500; color: {c["muted"]}; white-space: nowrap;}}
.so .so-main {{border: 1px solid {c["line"]}; border-radius: 10px; overflow: hidden;}} .so .so-main th:first-child {{width: 20%;}} .so .so-all > * {{background: {c["tint"]};}}
.so td.so-bars {{width: 34%;}} .so svg {{display: block; width: 100%; height: 40px;}} .so .was {{fill: {c["herd"]};}} .so .now {{fill: {c["ink"]};}} .so th.so-bars span {{display: inline-block; width: 33%;}} .so th.so-bars span:first-child {{text-align: left;}} .so th.so-bars span:nth-child(2) {{text-align: center;}} .so th.so-bars span:last-child {{text-align: right;}}
.so .down {{color: {down};}} .so h4 {{font-size: var(--text); font-weight: 600; letter-spacing: 0; line-height: 1.5;}}
.so .so-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem 3rem; margin-top: 1.4rem;}} .so .so-wide {{grid-column: 1 / -1;}} .so section > p {{color: {c["muted"]}; margin-bottom: .35rem;}}
.so section li {{margin: 0; padding: 0;}} .so section:not(.so-not) li {{display: grid; grid-template-columns: 12rem minmax(0, 1fr) 5rem; gap: .8rem; align-items: center; min-height: 2.2rem; border-top: 1px solid {c["rule"]};}} .so li span {{line-height: 1.3;}} .so li i {{height: 14px;}}
.so li u {{display: block; height: 14px; min-width: 1px; background: {c["mark"]};}} .so li u.down {{background: {down};}} .so li b {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}}
.so .so-left th:first-child {{width: 34%;}} .so .so-named {{display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: 1rem 2rem; margin-top: .4rem;}} .so .so-named b {{display: block; font-size: var(--number); line-height: 1.3; font-weight: 600;}} .so .so-named span {{color: {c["muted"]};}}
.so .so-not li {{margin-top: .3rem; padding-left: 1rem; position: relative;}} .so .so-not li::before {{content: "•"; position: absolute; left: 0;}} .so .so-small {{margin-top: 1.1rem; font-size: var(--small); color: {c["muted"]};}} .so a {{color: {c["link"]}; text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 640px) {{
  .so .so-pick label {{flex: 1; justify-content: center; min-height: 44px; padding: 0 4px;}} .so .so-two {{grid-template-columns: minmax(0, 1fr);}} .so section:not(.so-not) li {{grid-template-columns: 7.6rem minmax(0, 1fr) 4.7rem; gap: .6rem;}}
  .so .so-main, .so .so-main tbody {{display: block;}} .so .so-main thead {{display: none;}} .so .so-main tr {{display: grid; grid-template-columns: 1.15fr 1.1fr .9fr 1.25fr; padding: 9px 12px; border-top: 1px solid {c["line"]};}} .so .so-main tr:first-child {{border-top: 0;}}
  .so .so-main tr > * {{padding: 0; border: 0; text-align: left;}} .so .so-main tr > :is(th, .so-bars) {{grid-column: 1 / -1; width: auto !important;}} .so td.so-bars svg {{height: 34px; margin: 4px 0 6px; border-bottom: 1px solid {c["line"]};}} .so .so-all {{background: {c["tint"]};}} .so .so-all .so-bars {{display: none;}}
  .so .so-main td:not(.so-bars)::before {{display: block; font-size: var(--small); line-height: 1.35; font-weight: 400; color: {c["muted"]}; white-space: nowrap;}}
  .so .so-main td:nth-child(3)::before {{content: "Sales {day.year}";}} .so .so-main td:nth-child(4)::before {{content: "Of All Sales";}} .so .so-main td:nth-child(5)::before {{content: "Last Year";}}
  .so .so-left :is(th, td) {{padding: 8px 7px;}} .so .so-left thead th {{white-space: normal; vertical-align: bottom;}} .so .so-left th:first-child {{width: 30%; padding-left: 0; background: none;}}
}}
{_since(found)}
</style><div class="so">{pick}{"".join(_view(found, view, at) for at, view in enumerate(found.views))}
<p class="so-small">From its {link} for the year to {day:%B} {day.day}, {day.year}, and the ones before. The names are its own.{whole} Each row of bars has its own height, so compare the shape and not the size.</p></div>""")


def _since(found):
    lines = " ".join(f'.so .v{at} .so-main td:nth-child(6)::before {{content: "A Year Since {view.ends[0].year}";}}' for at, view in enumerate(found.views))
    return f"@media (max-width: 640px) {{{lines}}}"
