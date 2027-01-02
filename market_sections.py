"""The Market Dashboard's lists of markets: world indexes, countries, sectors, kinds of stocks, bonds, currencies and commodities.

Each one is the same picture: a sentence with the best and the weakest, the list, and a chart that follows the pick. What
they hold is in SECTIONS here and in market_groups.py.
"""

import html
from typing import NamedTuple

import streamlit as st

import blocks
import indian_markets
import market_board
import market_explorer
import market_groups
import market_history
import site_chart
from market_explorer import Tab

CHART_HEIGHT = 380


class Section(NamedTuple):
    title: str  # of the sentence on top, where there is nothing better to say
    groups: tuple  # of market_groups.py, all in one table
    compared: tuple  # the first is what the chart opens with
    note: str = ""  # below the list
    ranked: tuple = ()  # the groups whose best and weakest the sentence on top names
    titles: dict = {}  # {a group: what it is called here}


FUND_NOTE = "Measured with funds, payouts included."
ABROAD = "A fund of another country trades in US dollars, so a change in that country's money counts too."
COUNTRY_GROUPS = {"ct_americas": "wi_americas", "ct_europe": "wi_europe", "ct_asia": "wi_asia", "ct_africa": "wi_africa"}
REGIONS = {"ct_americas": "Americas", "ct_europe": "Europe", "ct_asia": "Asia and Pacific", "ct_africa": "Middle East and Africa"}
SECTIONS = {
    "main": Section("The Main Markets", ("main_us", "main_world", "main_other"), ("^GSPC", "^IXIC", "^DJI", "^RUT"), f"Indexes leave out dividends. {ABROAD} Oil and gold show the nearest futures contract."),
    "in_main": Section("The Main Markets", ("main_in", "main_abroad", "main_rupees"), ("^NSEI", "^BSESN", "NIFTYMIDCAP150.NS", "^CRSLDX"), f"Indexes leave out dividends. Gold is one share of a fund that holds gold in India. {ABROAD}"),
    "us": Section("US Stocks", ("us", "factors", "styles"), ("^GSPC", "^DJI", "^NDX", "^RUT"), "Indexes leave out dividends. Kinds, sizes and styles are measured with funds, payouts included. A kind that wins for a year often loses the next.", ("factors",), {"us": "Indexes"}),
    "in": Section("Indian Stocks", ("in_indexes", "in_others"), ("^NSEI", "^BSESN", "NIFTYMIDCAP150.NS", "^CRSLDX"), "Indexes are the exchanges' own numbers, without dividends. Gold is one share of a fund that holds gold in India."),
    "sectors": Section("Sectors", ("sectors",), ("XLK", "XLF", "XLV", "XLE"), FUND_NOTE, ("sectors",)),
    "in_sectors": Section("Sectors", ("in_sectors",), ("^NSEBANK", "^CNXIT", "^CNXPHARMA", "^CNXAUTO"), "The exchanges' own numbers, without dividends. A company can be in more than one sector.", ("in_sectors",)),
    "world": Section("World", (*COUNTRY_GROUPS, *COUNTRY_GROUPS.values()), ("SPY", "EWU", "EWJ", "MCHI"), f"Funds: payouts included. {ABROAD} Indexes leave out dividends, except Germany's DAX, Brazil's Ibovespa and New Zealand's NZX 50.",
                     tuple(COUNTRY_GROUPS), {key: f"{name}: Funds, in Dollars" for key, name in REGIONS.items()} | {COUNTRY_GROUPS[key]: f"{name}: Best-Known Index, in Its Own Money" for key, name in REGIONS.items()}),
    "bonds": Section("Bonds", ("yields", "gb_length", "cb_length", "cb_grade"), ("^TNX",), "Rates are what the US government pays a year, and their changes are in points. Bonds are measured with funds, interest included. A bond's price falls when interest rates rise, and most for long loans.",
                     ("gb_length", "cb_length", "cb_grade"), {"yields": "US Interest Rates, Changes in Points", "gb_length": "Loans to the US Government, by Length", "cb_length": "Loans to Companies, by Length", "cb_grade": "Loans to Companies, by How Safe They Are"}),
    "currencies": Section("Currencies", ("dollar", "fx_dollars", "fx_per_dollar"), ("DX-Y.NYB",), "Under “One Dollar Buys”, a rise means that the dollar got stronger. Under “Dollars for One”, it means that the other money did."),
    "raw": Section("Gold, Oil and Crypto", ("cm_metals", "cm_energy", "cm_farm", "crypto"), ("GC=F", "CL=F", "HG=F"), "Raw materials show the nearest futures contract, and moving to the next one can cause a jump that nobody earned or lost.", ("cm_metals", "cm_energy", "cm_farm")),
}


def draw_heading(title, about):
    st.html(f'<div class="ms-head"><h1 class="page-title">{html.escape(title)}</h1><p>{html.escape(about)}</p></div>')


def best_and_weakest(changes):
    """A sentence from {name: change over a month}, or an empty one if there is nothing to compare."""
    changes = {name: change for name, change in changes.items() if change is not None}
    if len(changes) < 3:
        return ""
    best, weakest = max(changes, key=changes.get), min(changes, key=changes.get)
    return f"Best in a Month: {best}, {changes[best]:+.1%}. Weakest: {weakest}, {changes[weakest]:+.1%}.".replace("-", "−")


def summary(section):
    return best_and_weakest({market.name: (market_history.changes(market.symbol) or {}).get("month") for group in section.ranked for market in market_groups.markets(group)})


def symbols_abroad():
    """Every market of the sections that India's page shows and that isn't Indian."""
    listed = {market.symbol for key in ("in_main", "world", "bonds", "currencies", "raw") for group in SECTIONS[key].groups for market in market_groups.markets(group)}
    return (listed | {symbol for pair in DRIVERS.values() for symbol in (pair.first, pair.second)}) - set(indian_markets.NAMES)


def draw_section(key, colors, title="", about=""):
    """title is a sentence about the day where the page has one, and else the best and the weakest."""
    section = SECTIONS[key]
    said = summary(section)
    with blocks.block(f"ms_{key}"):
        draw_heading(title or said or section.title, about or "Press a row for its chart. Each list is as of its newest prices.")
        market_explorer.draw(f"ms_{key}", colors, CHART_HEIGHT, {key: Tab(section.title, section.groups, section.compared, section.titles)}, periods=True)
        if section.note:
            st.caption(f"{section.note} From 1 month on, changes run through the last close. “From Its High” compares it with the highest price of a year.")


# ---------------------------------------------------------------- what drives bonds

class Pair(NamedTuple):
    name: str
    about: str
    first: str
    second: str


# Two funds whose loans run about equally long, or are equally safe, so that the difference shows one thing
DRIVERS = {
    "length": Pair("Lending for Longer", "Government loans over 20 years against 1 to 3 years. Wins when interest rates fall", "TLT", "SHY"),
    "credit": Pair("Lending to Strong Companies", "Against government loans of about the same length. Wins when lenders are calm", "LQD", "IEF"),
    "risk": Pair("Lending to Risky Companies", "Against government loans of about the same length. Wins when the economy does well", "HYG", "IEI"),
    "inflation": Pair("Protection Against Inflation", "Against normal government loans. Wins when prices rise faster than expected", "TIP", "IEF"),
    "world": Pair("Lending to Growing Countries", "Against the US government. Wins when the world is calm", "EMB", "IEF"),
}


def driver_changes(pair):
    """How far the first fund was ahead of the second, by period, or None where one is missing."""
    first, second = market_history.changes(pair.first) or {}, market_history.changes(pair.second) or {}
    return {
        period: None if first.get(period) is None or second.get(period) is None else first[period] - second[period]
        for period in ("month", "year_to_date", "year")
    }


def draw_drivers(colors):
    heads = [market_board.Head("1 Month"), market_board.Head("This Year", extra=True), market_board.Head("1 Year")]
    with blocks.block("ms_drivers"):
        draw_heading("What Drives Bonds", "Did taking a certain risk pay off? Each line compares two funds. Professionals call these fixed income factors.")
        st.html(f"<style>{market_board.styles(colors)}</style>")
        chosen = st.session_state.get("driver", "length")
        left, right = st.columns([1.15, 1.2], gap="medium")
        with left:
            rows = []
            for key, pair in DRIVERS.items():
                past = driver_changes(pair)
                rows.append(market_board.Row(key, pair.name, "", "", tuple(market_board.percent_cell(past[period]) for period in past)))
            market_board.draw_rows("drivers", heads, rows, {chosen: colors["accent"]}, lambda key: st.session_state.update(driver=key), ".st-key-chart_drivers")
            pair = DRIVERS[chosen]
            st.markdown(f"**{pair.name}.** {pair.about}.")
        with right, st.container(key="chart_drivers"):
            lead = (market_history.against(pair.first, pair.second) - 1) * 100
            if len(lead):
                site_chart.lines(lead.to_frame(f"{pair.name}, Ahead by"), colors, f"driver_{chosen}", unit="%", together=False, height=CHART_HEIGHT, digits=1, candles=True)
        st.caption(
            "The numbers are the return of the first fund minus that of the second, interest included. The loans in two funds never match "
            "exactly, so a small part of each difference comes from something else."
        )
