"""The Market Dashboard's lists of markets: world indexes, countries, sectors, kinds of stocks, bonds, currencies and commodities.

Each one is the same picture: a sentence with the best and the weakest, the list, and a chart that follows the pick. What
they hold is in SECTIONS here and in market_groups.py.
"""

import html
from typing import NamedTuple

import streamlit as st

import blocks
import countries
import country_choice
import indian_markets
import market_board
import market_explorer
import market_groups
import market_history
import site_chart
from market_explorer import Tab

CHART_HEIGHT = 380


class Section(NamedTuple):
    title: str
    about: str
    tabs: dict
    note: str = ""  # below the list


FUND_NOTE = "Measured with funds, payouts included. A fund of another country trades in US dollars, so a change in that country's money counts too."
SECTIONS = {
    "us": Section("US Stocks", "Indexes, sectors and kinds of stocks.", {
        "indexes": Tab("Indexes", ("us",), ("^GSPC", "^DJI", "^NDX", "^RUT"), wide=True),
        "sectors": Tab("Sectors", ("sectors",), ("XLK", "XLF", "XLV", "XLE")),
        "factors": Tab("Kinds of Stocks", ("factors", "styles"), ("SPY", "MTUM", "QUAL", "VLUE")),
    }, "Indexes leave out dividends. Sectors and kinds are measured with funds, payouts included. A kind that wins for a year often loses the next."),
    "in": Section("Indian Stocks", "Indexes, sectors, and gold and the dollar in rupees.", {
        "in_market": Tab("Indexes", ("in_indexes",), ("^NSEI", "^BSESN", "NIFTYMIDCAP150.NS", "^CRSLDX"), wide=True),
        "in_sectors": Tab("Sectors", ("in_sectors",), ("^NSEBANK", "^CNXIT", "^CNXPHARMA", "^CNXAUTO")),
        "in_money": Tab("Gold and the Dollar", ("in_others",), ("GOLDBEES.NS", "INR=X")),
    }, "Indexes and sectors are the exchanges' own numbers, without dividends. Gold is one share of a fund that holds gold in India."),
    "world": Section("World", "What an American earned by owning each country's stocks, in dollars, and below it the best-known index of each country in its own money.", {
        "ct_americas": Tab("Americas", ("ct_americas", "wi_americas"), ("SPY", "EWC", "EWZ", "EWW")),
        "ct_europe": Tab("Europe", ("ct_europe", "wi_europe"), ("EWU", "EWG", "EWQ", "EWI")),
        "ct_asia": Tab("Asia and Pacific", ("ct_asia", "wi_asia"), ("EWJ", "INDA", "MCHI", "EWY")),
        "ct_africa": Tab("Middle East and Africa", ("ct_africa", "wi_africa"), ("EIS", "KSA", "EZA")),
    }, f"{FUND_NOTE} Indexes leave out dividends, except Germany's DAX, Brazil's Ibovespa and New Zealand's NZX 50."),
    "bonds": Section("Company and Government Bonds", "What different loans returned, by how safe they are and how long they run.", {
        "cb_grade": Tab("By How Safe", ("cb_grade",), ("QLTA", "LQD", "HYG", "BKLN")),
        "cb_length": Tab("By How Long", ("cb_length",), ("VCSH", "VCIT", "VCLT", "SHYG")),
        "gb_length": Tab("US Government", ("gb_length",), ("SHY", "IEF", "TLT", "TIP")),
    }, "Measured with funds, interest included. A bond's price falls when interest rates rise, and most for long loans."),
    "money": Section("Currencies and Commodities", "What raw materials cost, from oil to coffee, and what the dollar is worth in other money.", {
        "cm_energy": Tab("Energy", ("cm_energy",), ("CL=F", "BZ=F", "NG=F", "RB=F")),
        "cm_metals": Tab("Metals", ("cm_metals",), ("GC=F", "SI=F", "PL=F", "HG=F")),
        "cm_farm": Tab("Farming", ("cm_farm",), ("ZC=F", "ZW=F", "KC=F", "SB=F")),
        "fx_per_dollar": Tab("One Dollar Buys", ("fx_per_dollar",), ("INR=X", "CNY=X", "CAD=X", "MXN=X")),
        "fx_dollars": Tab("Dollars for One", ("fx_dollars",), ("EURUSD=X", "GBPUSD=X", "AUDUSD=X", "NZDUSD=X")),
        "fx_other": Tab("Dollar Index and Crypto", ("fx_other",), ("DX-Y.NYB",)),
    }, "Raw materials show the nearest futures contract, and moving to the next one can cause a jump that nobody earned or lost. Under “One Dollar Buys”, a rise means that the dollar got stronger. Under “Dollars for One”, it means that the other money did."),
}


def draw_heading(title, about):
    st.html(f'<div class="ms-head"><h1 class="page-title">{html.escape(title)}</h1><p>{html.escape(about)}</p></div>')


def best_and_weakest(changes):
    """A sentence from {name: change over a month}, or an empty one if there is nothing to compare."""
    changes = {name: change for name, change in changes.items() if change is not None}
    if len(changes) < 3:
        return ""
    best, weakest = max(changes, key=changes.get), min(changes, key=changes.get)
    return f"Best in the past month: {best}, {changes[best]:+.1%}. Weakest: {weakest}, {changes[weakest]:+.1%}."


def summary(section):
    """The first list of each tab. A second one shows the same countries in another way."""
    names = {market.symbol: market.name for key, tab in section.tabs.items() if key not in ("indexes", "in_market", "in_money") for market in market_groups.markets(tab.groups[0])}
    return best_and_weakest({name: (market_history.changes(symbol) or {}).get("month") for symbol, name in names.items()})


def symbols_abroad():
    """Every market of the sections that India's page shows and that isn't Indian."""
    listed = {market.symbol for key in ("world", "bonds", "money") for tab in SECTIONS[key].tabs.values() for group in tab.groups for market in market_groups.markets(group)}
    return (listed | {symbol for pair in DRIVERS.values() for symbol in (pair.first, pair.second)}) - set(indian_markets.NAMES)


def draw_section(key, colors):
    section = SECTIONS[key]
    if key == "world" and country_choice.current() is not countries.US:
        section = section._replace(about=section.about.replace("What an American earned by owning each country's stocks, in dollars", "What each country's stocks earned, counted in US dollars"))
    with blocks.block(f"ms_{key}"):
        # Money has no best or weakest: a rise is good for one side and bad for the other
        draw_heading(section.title, f"{section.about} {summary(section) if key != 'money' else ''}".strip())
        market_explorer.draw(f"ms_{key}", colors, CHART_HEIGHT, section.tabs, periods=True)
        if section.note:
            st.caption(f"{section.note} 1 month, this year and 1 year run through the {'newest price for indexes and through the last close for the others' if key in ('us', 'in') else 'last close'}.")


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
