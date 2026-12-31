"""Is This Growth Realistic?: the counts, the words around them and the page."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import growth_odds as odds
import growth_view

GROUPS = [(what, years, size) for what in (odds.SALES, odds.PROFIT) for years in odds.YEARS for size, *_ in odds.SIZES]


@pytest.mark.parametrize("what,years,size", GROUPS)
def test_counts_fit_together(what, years, size):
    whole = odds.group(what, years, size)
    for one in (whole, *whole["past"].values()):
        assert one["n"] >= 100 and one["firms"] >= 50
        assert one["did"] == sorted(one["did"], reverse=True) and one["did"][0] + one["gone"] <= one["n"]
        assert all(who <= did for who, did in zip(one["who"], one["did"]))
        assert sum(cases for _, _, cases in odds.speeds(one)) + one["gone"] == one["n"]
        for growth in (1, 15, odds.MOST):
            assert sum(odds.results(one, growth)) == one["n"]
            assert sum(odds.squares(odds.results(one, growth))) == 100 and min(odds.squares(odds.results(one, growth))) >= 0
    assert sum(part[2] for part in whole["then"]) == whole["n"]


def test_larger_companies_grow_fast_less_often():
    found = [odds.share(odds.group(odds.SALES, 5, size)["did"][15], odds.group(odds.SALES, 5, size)["n"]) for size, *_ in odds.SIZES]
    assert found == sorted(found, reverse=True)


def test_sizes_and_pasts_have_no_gaps():
    assert [odds.size_of(sales) for sales in (9e6, 1e7, 1e8, 1e9, 1e10, 5e10, 7e11, float("nan"))] == [None, "s", "m", "l", "x", "g", "g", None]
    assert [odds.past_of(growth) for growth in (-.2, .05, .15, .3, 9)] == ["<5", "5-15", "15-30", "30+", "30+"]


def test_something_that_happened_is_never_called_zero():
    assert [odds.in_100(value) for value in (0, .1, .96, 14.4)] == ["0", "Fewer than 1", "1", "14"]
    assert odds.word(2.8) == odds.word(3) == "Rare" and odds.word(2.4) == "Very Rare" and odds.word(55) == "Common"


def test_named_companies_belong_where_they_stand():
    for years in odds.YEARS:
        for size, *_ in odds.SIZES:
            for past in (None, *odds.group(odds.SALES, years, size)["past"]):
                did, fell = odds.named(years, size, past, 15)
                assert all(row[5] >= .15 for row in did) and all(row[5] < .15 for row in fell)
                for _, began, start, ended, end, growth in did + fell:
                    assert (end / start) ** (1 / years) - 1 == pytest.approx(growth, abs=1e-3)
                    assert abs((pd.Timestamp(ended) - pd.Timestamp(began)).days / 365.25 - years) < .3


def test_named_figures_are_those_of_the_long_record():
    record = pd.read_parquet("data/long_record.parquet")
    record["month"] = record["yearEnd"].dt.strftime("%Y-%m")
    known = {(row.ticker, row.month): {row.sales, row.salesFirst} for row in record.itertuples()}
    rows = [row for years in odds.YEARS for size, *_ in odds.SIZES for part in odds.named(years, size, None, 15) for row in part]
    pairs = [(sales, known[ticker, month]) for ticker, began, start, ended, end, _ in rows for month, sales in ((began, start), (ended, end)) if (ticker, month) in known]
    assert len(pairs) > 300 and sum(sales in figures for sales, figures in pairs) / len(pairs) > .97


def test_money():
    assert [growth_view.money(value) for value in (3.62e11, 7.1e9, 2e9, 1.234e12, 45e6)] == ["$362\u00a0billion", "$7.1\u00a0billion", "$2\u00a0billion", "$1.2\u00a0trillion", "$45\u00a0million"]


def open_page(**asked):
    app = AppTest.from_string("import growth_view, look\ngrowth_view.draw_page(look.LIGHT)", default_timeout=60)
    for key, value in asked.items():
        app.query_params[key] = value
    app.run()
    assert not app.exception
    return app, "\n".join(part.proto.body for part in app.get("html"))


def test_the_page_answers_what_the_address_asks():
    app, page = open_page(company="NVDA", growth="20", years="5")
    assert "20% a Year for 5 Years Is" in page and "in 100</b>" in page and "Who Did It" in page and "Who Didn’t" in page
    app.number_input[0].set_value(35).run()
    assert not app.exception and "35% a Year" in "\n".join(part.proto.body for part in app.get("html"))


@pytest.mark.parametrize("asked", [{"company": "NOSUCH", "growth": "abc", "years": "7"}, {"growth": "1e999"}, {"growth": "999", "years": "10"}, {"company": "HIMS", "growth": "60", "years": "3"}, {"company": "MSFT", "of": "profit"}])
def test_odd_addresses_still_get_an_answer(asked):
    assert "a Year for" in open_page(**asked)[1]


def test_a_company_with_little_profit_is_told_why():
    app, page = open_page(company="COST", of="profit")
    assert "gr-main\"" not in page and "Choose Sales" in app.info[0].value


def test_no_words_that_advise():
    page = open_page()[1].lower()
    assert not any(word in page for word in ("you should", "buy ", "sell "))
