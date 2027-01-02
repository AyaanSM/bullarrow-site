"""The industry map on the Markets page's Prices tab: a tile for every industry, colored by price, sales, warnings or insiders.

Every tile has the same size and its name in it, and a press on one opens all of its signals. India has no filings of insiders, so it has three signals. On a phone and a tablet the same tiles
stand in a ranked list instead. All of it works with styles and no Python, as on Research: the picked choices are radios, and every
tile brings the number, the rank and the color of each view along, so nothing is drawn twice.
"""

import html
from typing import NamedTuple

import pandas as pd
import streamlit as st

import countries
import country_choice
import forensic_view
import industry_map as engine
import research_engine as signals
import research_view as research
import tool_data as data

ENDS = 5  # industries at either end of the short list
NARROW = 1180  # pixels, below which the names would break inside the tiles, so the map is a list
BANDS = {"us": (  # the rows of the map, each with (sector, its title, tiles beside each other)
    (("Information Technology", "Technology", 3), ("Health Care", "Health Care", 3), ("Financials", "Financials", 3), ("Communication Services", "Media & Telecom", 1)),
    (("Industrials", "Industrials", 5), ("Consumer Discretionary", "Consumer Discretionary", 5)),
    (("Consumer Staples", "Consumer Staples", 2), ("Energy", "Energy", 2), ("Real Estate", "Real Estate", 3), ("Utilities", "Utilities", 2), ("Materials", "Materials", 1)),
), "in": (
    (("Industrials", "Industrials", 4), ("Consumer Discretionary", "Consumer Discretionary", 4), ("Energy", "Energy", 1), ("Utilities", "Utilities", 1)),
    (("Materials", "Materials", 4), ("Information Technology", "Technology", 3), ("Health Care", "Health Care", 3)),
    (("Financials", "Financials", 3), ("Consumer Staples", "Consumer Staples", 3), ("Communication Services", "Media & Telecom", 2), ("Real Estate", "Real Estate", 1)),
)}
NAMES = {
    "Utilities - Independent Power Producers": "Power Producers", "Utilities - Regulated Electric": "Electric Utilities", "Utilities - Regulated Gas": "Gas Utilities",
    "Oil & Gas E&P": "Oil & Gas Producers", "Oil & Gas Equipment & Services": "Oil & Gas Services", "Oil & Gas Refining & Marketing": "Oil Refining", "Oil & Gas Midstream": "Oil & Gas Pipelines",
    "Drug Manufacturers - Specialty & Generic": "Specialty & Generic Drugs", "Drug Manufacturers - General": "Large Drug Makers", "Medical Instruments & Supplies": "Medical Supplies",
    "Health Information Services": "Health Software", "Medical Care Facilities": "Hospitals & Clinics", "Healthcare Plans": "Health Insurance",
    "Banks - Regional": "Regional Banks", "Banks - Diversified": "Large Banks", "Insurance - Life": "Life Insurance", "Insurance - Property & Casualty": "Property Insurance",
    "Financial Data & Stock Exchanges": "Exchanges & Data", "Semiconductor Equipment & Materials": "Chip Equipment", "Software - Application": "Software: Apps", "Software - Infrastructure": "Software: Systems",
    "Scientific & Technical Instruments": "Technical Instruments", "Information Technology Services": "IT Services", "Internet Content & Information": "Internet Content",
    "Farm & Heavy Construction Machinery": "Heavy Machinery", "Specialty Industrial Machinery": "Industrial Machinery", "Electrical Equipment & Parts": "Electrical Equipment",
    "Integrated Freight & Logistics": "Freight & Logistics", "Building Products & Equipment": "Building Products", "Specialty Business Services": "Business Services",
    "Security & Protection Services": "Security Services", "Rental & Leasing Services": "Rental & Leasing", "Residential Construction": "Home Builders",
    "Household & Personal Products": "Household Products", "Beverages - Non-Alcoholic": "Soft Drinks",
    "REIT - Healthcare Facilities": "Health Care Property", "REIT - Residential": "Apartments", "REIT - Retail": "Shopping Centers", "REIT - Industrial": "Warehouses", "REIT - Specialty": "Specialty Property",
}  # shorter and plainer than Yahoo's, for a tile. Any other industry keeps its own name
INDIAN_NAMES = {
    "Banks - Regional": "Banks", "Beverages - Wineries & Distilleries": "Wine & Spirits", "Furnishings, Fixtures & Appliances": "Furniture & Appliances", "Education & Training Services": "Education",
    "Real Estate - Development": "Property Developers", "Real Estate - Diversified": "Diversified Property", "Utilities - Renewable": "Renewable Power", "Other Industrial Metals & Mining": "Other Metals & Mining",
    "Electronics & Computer Distribution": "Electronics Wholesale", "Business Equipment & Supplies": "Office Supplies", "Infrastructure Operations": "Roads, Ports & Airports",
}  # of industries that are too small in the USA for a tile, or that mean something else there
RED, AMBER = ("#f8d9d5", "#eda49c"), ("#fbf0d6", "#f6d98f", "#eeb84a")
GREEN, GRAY = ("#e6f3ec", "#cfe8dc", "#8accaf"), "#eceeed"
MEASURES = ("Price", "Sales Growth", "Warnings", "Insider Buying")


class Steps(NamedTuple):
    """Colors for whole percentages. The first color is for everything below the first limit."""
    limits: tuple
    colors: tuple
    names: tuple

    def color(self, value):
        return self.colors[sum(value >= limit for limit in self.limits)]


def price_steps(small, large):
    return Steps((1 - large, 1 - small, small, large), (RED[1], RED[0], GRAY, GREEN[1], GREEN[2]),
                 (f"Fell {large}% or More", f"Fell {small} to {large - 1}%", "About Flat", f"Rose {small} to {large - 1}%", f"Rose {large}% or More"))


SHARES = ("Under 10%", "10 to 19%", "20 to 29%", "30% or More")


class View(NamedTuple):
    measure: str
    column: str
    steps: Steps
    about: str
    ends: tuple = ("Did Best", "Did Worst")
    period: str = ""
    span: str = ""


PRICE = "What the middle stock of each industry did {span}, through {day}."
VIEWS = (
    View("Price", "week", price_steps(1, 5), PRICE, period="1 Week", span="in the past week"),
    View("Price", "month", price_steps(3, 10), PRICE, period="1 Month", span="in the past month"),
    View("Price", "quarter", price_steps(5, 15), PRICE, period="3 Months", span="in the past three months"),
    View("Price", "year", price_steps(10, 30), PRICE, period="1 Year", span="in the past year"),
    View("Sales Growth", "sales", Steps((0, 6, 11, 20), (RED[0], GRAY, *GREEN), ("Shrinking", "0 to 5%", "6 to 10%", "11 to 19%", "20% or More")),
         "How much more the middle company of each industry sold in its newest quarter than in the same quarter a year before.", ("Growing Fastest", "Growing Least")),
    View("Warnings", "warnings", Steps((10, 20, 30), (GRAY, *AMBER), SHARES),
         "The share of checked companies with a warning in their own reports, such as profit that isn't turning into cash. All checked companies: {warned}.", ("Most Warnings", "Fewest Warnings")),
    View("Insider Buying", "buying", Steps((10, 20, 30), (GRAY, *GREEN), SHARES),
         "The share of companies where a director, an officer or a large owner bought shares in the past 90 days. All companies: {bought}.", ("Most Buying", "Least Buying")),
)
OPENS_WITH = "1 Month"


def views():
    """Those of the visitor's country. Insider Buying is the last one, so the others keep their numbers without it."""
    return VIEWS if country_choice.current().filings else tuple(view for view in VIEWS if view.measure != "Insider Buying")


@data.shared(max_entries=len(countries.COUNTRIES) + 1)
def _measured(modified, day, code):
    """The rows and what is said about all companies, as a table of one row, because shared() copies tables."""
    table, (summary, flags) = data.scan_table(), forensic_view.load_flags()
    trades = pd.concat([part for part in (data.load("pulse_trades"), data.load("trades")) if len(part)] or [data.load("trades")])
    rows = engine.industries(table, data.core_table(), summary, flags, trades, day)
    rows["warnings"], rows["buying"] = engine.shares(rows)
    warned, bought = engine.usual(table, summary, flags, trades, day)
    return pd.DataFrame({"found": [{"rows": rows, "warned": warned, "bought": bought, "new": engine.new_warnings(table, summary, flags, day)}]})


def measured(day):
    return _measured(tuple(data.modified(name) for name in data.SOURCES), day, country_choice.current().code)["found"].iloc[0]


def short(name):
    own = INDIAN_NAMES if country_choice.current() is countries.INDIA else {}
    return own.get(name) or NAMES.get(name, name)


def signed(value):
    number = engine.percent(value)
    return f"{'−' if number < 0 else '+' if number else ''}{abs(number)}%"


def shown(view, value):
    return signed(value) if view.measure in MEASURES[:2] else f"{engine.percent(value)}%"


def moved(name, value):
    number = engine.percent(value)
    return f"{name} {'Rose' if number > 0 else 'Fell'} {abs(number)}%." if number else f"{name} Stayed Flat."


def title_of(view, ranked, rows):
    """What the view found, in one sentence. ranked are its values, best first."""
    first = rows.loc[ranked.index[0]]
    name = short(ranked.index[0])
    if view.measure == "Price":
        return f"{moved(name, ranked.iloc[0])} {moved(short(ranked.index[-1]), ranked.iloc[-1])}"
    if view.measure == "Sales Growth":
        return f"The Typical {name} Company Sold {abs(engine.percent(ranked.iloc[0]))}% {'More' if ranked.iloc[0] > 0 else 'Less'} Than a Year Ago."
    if view.measure == "Warnings":
        return f"{first['warned']} of {first['checked']} Companies in {name} Have a Warning."
    return f"Insiders Bought at {first['bought']} of {first['companies']} Companies in {name}."


def signals_html(row, found, table):
    """All four signals of one industry, and its largest companies."""
    box = lambda label, number, text: f"<div><span>{label}</span><b>{number}</b><small>{text}</small></div>"
    number = lambda value: "n/a" if pd.isna(value) else signed(value)
    if row["sector"] == signals.UNCHECKED or not row["checked"]:
        warned = box("Warnings", "Not Checked", "Our checks don't fit banks and insurers" if row["sector"] == signals.UNCHECKED else "No readable reports")
    else:
        warned = box("Warnings", f"{row['warned']} of {row['checked']}", f"checked companies, {engine.percent(found['warned'])}% is usual")
    names = ", ".join(research.link(ticker, table["company"][ticker]) for ticker in row["largest"])
    bought = box("Insider Buying", f"{row['bought']} of {row['companies']}", f"companies, {engine.percent(found['bought'])}% is usual") if country_choice.current().filings else ""
    return (
        f'<div class="im-four{"" if bought else " im-three"}">{box("Price", number(row["month"]), f"in a month, {number(row["quarter"])} in three")}{box("Sales Growth", number(row["sales"]), "against a year ago")}{warned}{bought}</div><p>Largest: {names}</p>'
    )


def _when(number):
    """The selector for the map while a view is picked."""
    view = VIEWS[number]
    picked = f':has([name="rs-im-measure"][value="{view.measure}"]:checked)'
    return f'.im{picked}' + (f':has([name="rs-im-period"][value="{view.period}"]:checked)' if view.period else "")


def _rules(rankings, count):
    """The styles that show the picked view and industry and hide the others."""
    out, narrow = "", ""
    for number, ranked in enumerate(rankings):
        when = _when(number)
        out += f"{when} .im-v{number} {{display: block;}} {when} .im-t {{order: calc(var(--o{number}) * 2); --c: var(--c{number});}}"
        out += f"{when} .im-d {{order: calc(var(--o{number}) * 2 + 1);}}"
        if ranked is None:
            continue
        short_list = f"{when}:not(:has(.im-all :checked))"
        narrow += f"{when} .im-t.im-x{number} {{display: none;}} {short_list} .im-t:not(.im-b{number}, .im-w{number}) {{display: none;}}"
        # The list of the worst starts with the worst. Its title stands between the two
        narrow += f"{short_list} .im-t.im-w{number} {{order: calc(4000 - var(--o{number}) * 2);}} {short_list} .im-d.im-w{number} {{order: calc(4001 - var(--o{number}) * 2);}}"
    out += "".join(f'.im:has([name="rs-im-one"][value="{at}"]:checked) .im-d{at} {{display: block;}}' for at in range(count))
    return f"{out} @media (max-width: {NARROW}px) {{{narrow}}}"


def map_html(found, table, day):
    rows, shown_views, own = found["rows"], views(), country_choice.current()
    colors_of, places, texts, classes = ({name: [] for name in rows.index} for _ in range(4))
    rankings, heads, keys, ends = [], "", "", ""
    said = {"day": research.day_name(day), "bought": f"{engine.percent(found['bought'])}%", "warned": "n/a" if found["warned"] is None else f"{engine.percent(found['warned'])}%"}
    for number, view in enumerate(shown_views):
        ranked = rows[view.column].dropna().sort_values(ascending=False, kind="stable")
        few = min(ENDS, len(ranked) // 2)
        rankings.append(ranked if few else None)
        order = {name: at for at, name in enumerate([*ranked.index, *rows.index.difference(ranked.index)], 1)}
        for name, row in rows.iterrows():
            known = name in ranked.index
            places[name].append(f"--o{number}:{order[name]}")
            colors_of[name].append(f"--c{number}:{view.steps.color(engine.percent(ranked[name])) if known else '#f6f7f7'}")
            missing = "Not Checked" if row["sector"] == signals.UNCHECKED and view.measure == "Warnings" else "Too Few" if view.measure == "Warnings" else "n/a"
            texts[name].append(f'<b class="im-v im-v{number}{"" if known else " im-none"}">{shown(view, ranked[name]) if known else missing}</b>')
            if not known:
                classes[name].append(f"im-x{number}")
            elif order[name] <= few:
                classes[name].append(f"im-b{number}")
            elif order[name] > len(ranked) - few:
                classes[name].append(f"im-w{number}")
        if not few:
            heads += f'<div class="im-v im-v{number}"><p>Too few companies to compare.</p></div>'
            continue
        title = title_of(view, ranked, rows)
        about = view.about.format(span=view.span, **said)
        drawing = {"type": "bars", "rows": [(short(name), shown(view, value), round(value, 4)) for name, value in ranked.head(5).items()]}
        if view.measure == "Warnings":
            drawing["mark"] = round(found["warned"], 3)
        shared = research.share("warning" if view.measure == "Warnings" else "move", f"Industries: {view.measure}", title, drawing, about, part="US Stocks" if country_choice.current() is countries.US else "")
        heads += f'<div class="im-v im-v{number} im-head">{shared}<h2>{html.escape(title)}</h2><p>{html.escape(about)}</p></div>'
        keys += f'<p class="im-v im-v{number} im-key">' + "".join(f'<span><i style="background:{color}"></i>{name}</span>' for color, name in zip(view.steps.colors, view.steps.names)) + "</p>"
        ends += f'<h3 class="im-v im-v{number} im-end">{view.ends[0]}</h3><h3 class="im-v im-v{number} im-end im-last">{view.ends[1]}</h3>'
        if view.measure == "Warnings" and (new := found["new"]):
            named = research.joined(research.link(ticker, table["company"][ticker]) for ticker in new[:3])
            keys += f'<p class="im-v im-v{number} im-note">New in the past 30 days at {len(new)} {"company" if len(new) == 1 else "companies"}{", among them" if len(new) > 3 else ":"} {named}. A warning is a question to look into, not proof of a problem.</p>'

    at = {name: number for number, name in enumerate(rows.index)}
    def tile(name):
        row = rows.loc[name]
        subs = (
            f'<small class="im-v im-price im-sales">{row["stocks"]} Stocks</small><small class="im-v im-warned">{row["warned"]} of {row["checked"]} Companies</small>'
            f'<small class="im-v im-bought">{row["bought"]} of {row["companies"]} Companies</small>')
        return research.radio("im-one", str(at[name]), False, f'<span>{html.escape(short(name))}{subs}</span>{"".join(texts[name])}',
                              f' class="im-t {" ".join(classes[name])}" style="{";".join(places[name] + colors_of[name])}"')

    sectors = lambda band: "".join(
        f'<div class="im-sector" style="--n:{wide}"><h3>{html.escape(title)}</h3><div class="im-tiles">{"".join(tile(name) for name in names)}</div></div>'
        for sector, title, wide in band if len(names := rows.index[rows["sector"].eq(sector)]))
    details = "".join(
        f'<div class="im-d im-d{at[name]} {" ".join(classes[name])}" style="{";".join(places[name])}"><h3>{html.escape(short(name))}</h3>{signals_html(row, found, table)}</div>'
        for name, row in rows.iterrows())
    measures = "".join(research.radio("im-measure", name, name == MEASURES[0], name) for name in dict.fromkeys(view.measure for view in shown_views))
    periods = "".join(research.radio("im-period", view.period, view.period == OPENS_WITH, view.period) for view in shown_views if view.period)
    return (
        f'<style>{_rules(rankings, len(rows))}</style><section class="im">{heads}<div class="im-picks"><div class="im-chips" role="radiogroup" aria-label="Color By">{measures}</div>'
        f'<div class="im-periods" role="radiogroup" aria-label="Period">{periods}</div></div>'
        f'<div class="im-map" role="radiogroup" aria-label="Industry">{ends}{"".join(f"""<div class="im-band">{sectors(band)}</div>""" for band in BANDS[own.code])}'
        f'<div class="im-foot">{keys}<p class="im-hint">Pick an industry to see all {"four" if own.filings else "three"} signals and its largest companies.</p></div>{details}</div>'
        f'<label class="im-all"><input type="checkbox" name="rs-im-all" value="all"><span>Show Every Industry</span><span>Show Fewer</span></label></section>'
    )


def draw_styles(c):
    st.html(f"""<style>
    .im {{background: {c['surface']}; border: 1px solid {c['line']}; border-radius: 16px; padding: 1.1rem 1.2rem; color: {c['ink']}; line-height: 1.35; font-variant-numeric: tabular-nums; position: relative;}}
    .im :is(h2, h3, p) {{margin: 0 !important; padding: 0; letter-spacing: -.01em; color: {c['ink']};}} .im h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.25; text-wrap: balance;}} .im h3 {{font-size: var(--table); font-weight: 600;}}
    .im input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}} .im label {{cursor: pointer; position: relative;}} .im a {{color: inherit; text-decoration: underline; text-underline-offset: 3px;}}
    .im-v, .im-d, .im-end {{display: none;}} .im-head p {{color: {c['muted']}; font-size: var(--text);}} .im-head {{padding-right: 5.5rem;}} .im-head .share-it {{position: absolute; top: 1.1rem; right: 1.2rem;}}
    .im-picks {{display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .5rem 1rem; margin: .8rem 0 .3rem;}} .im-chips, .im-periods {{display: flex; gap: .4rem; font-size: var(--text);}}
    .im-chips label {{border: 1px solid {c['edge']}; border-radius: 99px; padding: .35rem .85rem; white-space: nowrap;}} .im-chips label:hover {{background: {c['panel']};}} .im-chips label:has(:checked) {{background: {c['tint']}; color: {c['accent']}; border-color: {c['accent']};}}
    .im-periods {{visibility: hidden; gap: .1rem;}} .im:has([value="Price"]:checked) .im-periods {{visibility: visible;}} .im-periods label {{padding: .35rem .7rem; border-radius: 8px; color: {c['muted']}; white-space: nowrap;}} .im-periods label:has(:checked) {{background: {c['tint']}; color: {c['accent']}; font-weight: 600;}}
    .im label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: 2px;}}
    .im-band {{display: flex; gap: 14px; margin-top: .7rem;}} .im-sector {{flex: var(--n) 1 calc((var(--n) - 1) * 3px); min-width: 0;}} .im-sector h3 {{white-space: nowrap; padding-bottom: 4px;}}
    .im-tiles {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); grid-auto-rows: minmax(3.9rem, auto); gap: 3px;}}
    .im-t {{display: flex; flex-direction: column; justify-content: space-between; background: var(--c); border-radius: 6px; padding: .4rem .4rem; font-size: var(--small); letter-spacing: -.01em; line-height: 1.2; min-width: 0; overflow-wrap: anywhere;}}
    .im-t b {{font-size: var(--table); font-weight: 600;}} .im-t .im-none {{font-size: var(--small); font-weight: 500; color: {c['muted']};}} .im-t small {{display: none !important;}}
    .im-t:hover {{box-shadow: inset 0 0 0 1px {c['muted']};}} .im-t:has(:checked) {{box-shadow: inset 0 0 0 2px {c['ink']};}}
    .im-foot {{margin-top: .8rem;}} .im .im-key span {{display: inline-block; margin-right: 1.1rem; font-size: var(--small); color: {c['muted']};}} .im-key i {{display: inline-block; width: .9rem; height: .9rem; border-radius: 4px; margin-right: .35rem; vertical-align: -2px;}}
    .im-foot :is(.im-note, .im-hint) {{font-size: var(--small); color: {c['muted']}; margin-top: .45rem !important;}} .im:has([name="rs-im-one"]:checked) .im-hint {{display: none;}} .im-all {{display: none;}}
    .im-d {{border-top: 1px solid {c['line']}; margin-top: .9rem; padding-top: .9rem;}} .im-d h3 {{font-size: var(--block-title);}} .im-d p {{font-size: var(--text); margin-top: .7rem !important;}}
    .im-four {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .6rem; margin-top: .7rem;}} .im-three {{grid-template-columns: repeat(3, minmax(0, 1fr));}} .im-four div {{background: {c['panel']}; border-radius: 10px; padding: .6rem .8rem;}} .im-four span {{display: block; font-size: var(--table); font-weight: 500;}} .im-four b {{display: block; font-size: var(--block-title); font-weight: 600;}} .im-four small {{font-size: var(--small); color: {c['muted']};}}
    @media (min-width: {NARROW + 1}px) {{.im .im-end {{display: none !important;}}}}
    @media (max-width: {NARROW}px) {{
      .im {{padding: 1rem;}} .im-head {{padding-right: 0;}} .im-head .share-it {{position: static; float: right; margin: 0 0 .3rem .6rem;}}
      .im-picks {{display: grid; grid-template-columns: minmax(0, 1fr); gap: .4rem;}} .im-chips {{overflow-x: auto; scrollbar-width: none;}} .im-chips label {{flex: none; padding: .65rem .85rem;}} .im-periods {{justify-content: space-between;}} .im-periods label {{padding: .5rem .7rem;}} .im:not(:has([value="Price"]:checked)) .im-periods {{display: none;}}
      .im-map {{display: flex; flex-direction: column;}} .im-band, .im-sector, .im-tiles {{display: contents;}} .im-sector h3 {{display: none;}}
      .im-end {{order: 0; font-size: var(--text) !important; padding: .8rem 0 .4rem !important;}} .im-last {{order: 2000;}} .im:has(.im-all :checked) .im-last {{display: none !important;}}
      .im-t {{flex-direction: row; align-items: center; gap: .8rem; background: none; border-top: 1px solid {c['line']}; border-radius: 0; padding: .55rem 0; font-size: var(--text); font-weight: 500;}} .im-t:hover, .im-t:has(:checked) {{box-shadow: none;}}
      .im-t b {{background: var(--c); border-radius: 8px; width: 5rem; padding: .35rem 0; text-align: center; flex: none;}} .im-t small {{font-size: var(--small); font-weight: 400; color: {c['muted']};}}
      .im:has([value="Price"]:checked) .im-price, .im:has([value="Sales Growth"]:checked) .im-sales, .im:has([value="Warnings"]:checked) .im-warned, .im:has([value="Insider Buying"]:checked) .im-bought {{display: block !important;}}
      .im-d {{border: 0; margin: 0; padding: 0 0 .9rem;}} .im-d h3 {{display: none;}} .im-four {{grid-template-columns: 1fr 1fr; gap: .5rem; margin-top: .2rem;}}
      .im-foot {{order: 5000;}} .im-key {{display: none !important;}}
      .im-all {{display: block; text-align: center; border: 1px solid {c['edge']}; border-radius: 12px; padding: .65rem; margin-top: .7rem; font-size: var(--text); font-weight: 500;}} .im-all span + span, .im-all:has(:checked) span {{display: none;}} .im-all:has(:checked) span + span {{display: inline;}}
    }}
    </style>""")


def draw(colors):
    """The map, or nothing where too few industries are known."""
    prices = data.load("prices")
    if not len(prices):
        return
    day = prices.index[-1]
    found = measured(day)
    if len(found["rows"]) < 2 * ENDS:
        return
    draw_styles(colors)
    st.html(map_html(found, data.scan_table(), day))
