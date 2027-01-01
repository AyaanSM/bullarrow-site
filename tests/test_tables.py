import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tables

COLUMNS = ["Ticker", "Company", "Sector", "Market Cap", "Forward P/E"]


def test_a_phone_shows_numbers_beside_the_name():
    config = {"Company": st.column_config.TextColumn(width=190, help="The company"), "Market Cap": st.column_config.NumberColumn(width=90)}
    options = tables.for_phone(COLUMNS, {"column_config": config, "height": 579, "row_height": 36})
    assert options["column_order"] == ["Ticker", "Company", "Market Cap", "Forward P/E", "Sector"]
    assert options["column_config"]["Company"]["width"] < 190 and options["column_config"]["Company"]["help"] == "The company"
    assert options["column_config"]["Market Cap"]["width"] == 90
    assert options["height"] == tables.MOST_HEIGHT and options["row_height"] == 36


def test_the_page_keeps_its_own_options():
    config = {"Company": st.column_config.TextColumn(width=190)}
    tables.for_phone(COLUMNS, {"column_config": config, "height": 579})
    assert config["Company"]["width"] == 190  # a page may keep and reuse them


def test_short_tables_and_tables_about_sectors_stay_as_they_are():
    options = tables.for_phone(["Sector", "Stocks", "1 Month"], {"height": 200})
    assert options["column_order"] == ["Sector", "Stocks", "1 Month"] and options["height"] == 200


def test_an_index_that_names_the_rows_is_narrowed():
    options = tables.for_phone(["AAPL", "MSFT"], {}, index="Metric")
    assert options["column_config"]["Metric"]["width"] == tables.TITLES["Metric"]
    assert options["column_order"] == ["AAPL", "MSFT"]


def test_every_page_draws_its_tables_here():
    direct = [path.name for path in ROOT.glob("*.py") if "st.dataframe(" in path.read_text() and path.name != "tables.py"]
    assert not direct


def _picked(*cells):
    return SimpleNamespace(selection=SimpleNamespace(cells=list(cells)))


def test_only_a_ticker_or_a_name_opens_something():
    assert tables.opened(_picked((3, "Ticker"))) == 3
    assert tables.opened(_picked((0, "Company"))) == 0
    assert [tables.opened(_picked((3, column))) for column in ("Price", "Value", "Sector", "Past Year")] == [None] * 4
    assert tables.opened(_picked()) is None


def test_every_table_that_opens_something_asks_here_what_was_clicked():
    """A page that looks at the click itself would open a stock from any number again."""
    direct = [path.name for path in ROOT.glob("*.py") if "cells[0]" in path.read_text() and path.name != "tables.py"]
    assert not direct


def test_legal_forms_are_left_out_of_names():
    assert [tables.plain_name(name) for name in ("Asian Paints Limited", "NIKE, Inc.", "TITAN LIMITED", "Titan Company Limited", None)] == ["Asian Paints", "NIKE", "TITAN", "Titan Company", ""]


def test_the_fast_site_puts_the_name_below_the_ticker():
    script = """
import subprocess
import sys
sys.path[:0] = ["fast_site", "."]
import page_writer
page_writer.install()
import pandas as pd
import tables
page_writer.ROWS = lambda lines: "rest"
table = pd.DataFrame({"Ticker": ["BBB", "CIPLA"], "Company": ["Bee & Co", "CIPLA"], "Move": [12.5, float("nan")]})
tables.draw(table.style.format({"Move": lambda value: "n/a" if pd.isna(value) else f"+{value:.1f}%"}), hide_index=True, key="a", under={"Ticker": "Company"}, first=1, placeholder="n/a")
print(page_writer.PAGE.open[-1].html())
"""
    done = subprocess.run([sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-1500:]
    assert "<b>BBB</b><small>Bee &amp; Co</small>" in done.stdout and "Company" not in done.stdout
    assert 'data-v="12.5"' in done.stdout and "+12.5%" in done.stdout  # it sorts by the number, not by the text
    assert "data-more-rows" in done.stdout and "CIPLA" not in done.stdout  # the second row waits for the button
