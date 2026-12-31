import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portfolio_book as book

LOT = {"ticker": "AAPL", "shares": 10, "cost": 150, "date": "2024-01-02"}
SALE = {**LOT, "soldFor": 200, "soldOn": "2025-01-02"}


def test_a_portfolio_saved_before_opens_unchanged():
    books = book.clean_books({"lots": [LOT]})
    assert books["names"] == [book.FIRST_NAME] and books["open"] == 0 and book.inside(books, "lots", 0) == [LOT]
    assert book.to_save(books) == {"lots": [LOT]}  # and is saved as before
    for broken in (None, [], "x", {"lots": 5, "names": 3, "open": "all", "sales": {}}, {"names": [None, 7]}):
        assert book.clean_books(broken) == {"names": [book.FIRST_NAME], "open": 0, "lots": [], "sales": []}


def test_portfolios_stay_apart_and_add_up():
    books = book.clean_books({"names": ["A", "B"], "open": "all", "lots": [LOT, {**LOT, "ticker": "KO", "in": 1}, {**LOT, "ticker": "NKE", "in": 9}], "sales": [{**SALE, "in": 1}]})
    assert [lot["ticker"] for lot in book.inside(books, "lots", 1)] == ["KO"]
    assert [lot["ticker"] for lot in book.inside(books, "lots", 0)] == ["AAPL", "NKE"]  # an unknown number goes to the first
    assert len(book.inside(books, "lots", book.ALL)) == 3 and book.inside(books, "sales", 0) == []
    assert book.clean_books(json.loads(json.dumps(book.to_save(books)))) == books
    changed = book.put(books, 0, [], [])
    assert [lot["ticker"] for lot in changed["lots"]] == ["KO"] and len(changed["sales"]) == 1
    left = book.without(books, 0)
    assert left["names"] == ["B"] and book.inside(left, "lots", 0)[0]["ticker"] == "KO" and len(book.inside(left, "sales", 0)) == 1
    empty = book.without(left, 0)
    assert len(empty["names"]) == 1 and not empty["lots"] and not empty["sales"]


def test_two_portfolios_can_have_their_own_cash():
    cash = lambda price, place: {"ticker": "CASH", "shares": 1, "cost": None, "date": None, "price": price, "name": "Cash", "kind": "Cash", "in": place}
    books = book.clean_books({"names": ["A", "B"], "open": 0, "lots": [cash(1, 0), cash(2, 1)]})
    together = book.inside(books, "lots", book.ALL)
    assert len({lot["ticker"] for lot in together}) == 2 and [lot["price"] for lot in together] == [1, 2]


@pytest.mark.parametrize("written, name", [("  Kids'  fund ", "Kids' fund"), ("<b>*x*</b>", "bx/b"), ("[a](http://x)", "a(http//x)"), ("***", ""), ("退職", "退職"), ("x" * 99, "x" * book.MOST_BOOK_NAME)])
def test_names_hold_nothing_that_a_button_would_format(written, name):
    assert book.clean_book_name(written) == name


def test_a_sale_takes_its_shares_out_of_the_line():
    left, sale = book.sell(LOT, 4, 200, "2025-01-02")
    assert left == {**LOT, "shares": 6} and sale == {**SALE, "shares": 4}
    assert book.sell(LOT, 10, 200, "2025-01-02") == (None, SALE)


def test_a_downloaded_file_brings_the_sales_back():
    text = book.write_csv([LOT], {"AAPL": "Apple"}, {"AAPL": 210}, [SALE])
    found, problems, _ = book.read_csv(text if isinstance(text, bytes) else text.encode(), {"AAPL"})
    assert not problems and [lot for lot in found if not book.is_sale(lot)] == [LOT]
    assert book.clean_sales([lot for lot in found if book.is_sale(lot)]) == [SALE]


def test_sales_that_cannot_be_are_dropped():
    wrong = [{**SALE, "soldFor": 0}, {**SALE, "soldOn": None}, {**SALE, "shares": -1}, "x"]
    assert book.clean_sales([*wrong, SALE]) == [SALE]
    assert book.clean_sales([{**SALE, "soldOn": "2023-01-01"}])[0]["date"] is None  # sold before it was bought


def test_the_editor_moves_a_sale_and_saves_only_the_open_portfolio():
    from streamlit.testing.v1 import AppTest

    def page():
        import streamlit as st
        import portfolio_book as book
        import portfolio_editor as editor
        import portfolio_store as store
        if "portfolio_lots" not in st.session_state:
            lot = {"ticker": "AAPL", "shares": 10, "cost": 150, "date": "2024-01-02"}
            st.session_state["portfolio_lots"] = book.clean_books({"names": ["A", "B"], "open": 1, "lots": [lot, {**lot, "ticker": "KO", "in": 1}]})
            editor.start()
        editor._draw_lines({})
        editor._draw_sales({}, ())
        if st.button("Save", key="save"):
            editor._save(lambda: None)
    app = AppTest.from_function(page, default_timeout=30).run()
    app.button(key="portfolio_sold_1").click().run()
    import datetime
    app.number_input(key="portfolio_sell_shares_1").set_value(4)
    app.number_input(key="portfolio_sell_price_1").set_value(200)
    app.date_input(key="portfolio_sell_date_1").set_value(datetime.date(2025, 1, 2))
    app.button(key="portfolio_sell_1").click().run()
    assert app.number_input(key="portfolio_shares_1").value == 6
    app.button(key="save").click().run()
    assert not app.exception
    books = app.session_state["portfolio_lots"]
    assert [(lot["ticker"], lot["shares"], lot["in"]) for lot in books["lots"]] == [("AAPL", 10, 0), ("KO", 6, 1)]
    assert [(sale["ticker"], sale["shares"], sale["in"]) for sale in books["sales"]] == [("KO", 4, 1)]
