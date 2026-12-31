"""Opening a stock's page from anywhere: its address, and tables whose rows lead to it. The page itself is in company_page.py."""

import streamlit as st

import countries
import country_choice
import tables

PARAM = "stock"


# ---------------------------------------------------------------- moving between pages

def open_stock(ticker):
    """Ask for a stock's page. app.py goes there on the redraw that follows."""
    st.session_state["open_stock"] = ticker


def requested_stock():
    return st.query_params.get(PARAM, "").strip().upper()


def dollars(value):
    """A large amount in the visitor's currency: $1.2B, or ₹4,500 crore in India."""
    return countries.money(value, country_choice.current())


def draw_clickable(table, key, styled=None, **options):
    """A table with a Ticker column where clicking a ticker or a company's name opens that stock's page. styled is the same table with its own look."""
    def follow():
        row = tables.opened(st.session_state[key])
        if row is not None:
            open_stock(table["Ticker"].iloc[row])

    if styled is None:
        styled = table.assign(Ticker=table["Ticker"].map(countries.short))
    if countries.ticker_width(table["Ticker"]) > 70:
        options["column_config"] = {**options.get("column_config", {}), "Ticker": st.column_config.TextColumn(width=countries.ticker_width(table["Ticker"]))}
    tables.draw(styled, hide_index=True, key=key, on_select=follow, selection_mode="single-cell", **options)
