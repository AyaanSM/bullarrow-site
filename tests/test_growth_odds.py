"""Is This Growth Realistic?: the counts, the words around them and the page."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import growth_odds as odds
import growth_price as price
import growth_view
import stock_case as case
import tool_data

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


@pytest.fixture(autouse=True, scope="module")
def few_companies():
    """All 2,700 would take most of a minute, and one page needs only a handful."""
    few = tool_data.scan_table().loc[["AAPL", "NVDA", "COST", "TSLA", "AMZN", "KO", "INTC", "HIMS", "MSFT", "JPM"]]
    whole = tool_data.scan_table()
    real, price._starts = price._starts, lambda files, today: (case.ordinary_pe(whole, "us"), pd.DataFrame.from_dict({ticker: one for ticker, row in few.iterrows() if row["sector"] not in odds.LEFT_OUT and (one := price._start(ticker, row, case.ordinary_pe(whole, "us"), case.ordinary_margin(whole, row["sector"], "us"), pd.Timestamp.now().normalize()))}, orient="index"))
    yield
    price._starts = real


def open_page(**asked):
    app = AppTest.from_string("import growth_view, look\ngrowth_view.draw_page(look.LIGHT)", default_timeout=60)
    for key, value in asked.items():
        app.query_params[key] = value
    app.run()
    assert not app.exception
    return app, "\n".join(part.proto.body for part in app.get("html"))


def test_the_page_starts_with_the_price():
    app, page = open_page()
    assert "Apple’s Price" in page and "in 100 did it" in page and "What 100 Companies Like It Did Next" in page
    app.number_input[1].set_value(60).run()  # a buyer who counts on a P/E of 60 in the end needs less growth
    assert not app.exception and app.query_params["pe"] == "60"


def test_the_page_answers_what_the_address_asks():
    app, page = open_page(company="NVDA", growth="20", years="5")
    assert "Growing 20% a Year for 5 Years" in page and "in 100 did it" in page and "Companies That Did It" in page
    app.number_input[0].set_value(35).run()
    assert not app.exception and "35% a Year" in "\n".join(part.proto.body for part in app.get("html"))


def test_an_address_holds_only_what_its_tab_shows():
    """The finished files are known by what they show: with more in the address, One Company once opened with another company's numbers."""
    asked = {"company": "NVDA", "with": "KO", "growth": "20", "years": "3"}
    left = {view: set(open_page(view=view, **asked)[0].query_params) for view in ("one", "two", "own", "past")}
    assert left == {"one": {"company", "growth", "years"}, "two": {"view", "company", "with"}, "own": {"view"}, "past": {"view"}}


@pytest.mark.parametrize("asked", [{"company": "NOSUCH", "growth": "abc", "years": "7"}, {"growth": "1e999"}, {"growth": "999", "years": "10"}, {"company": "HIMS", "growth": "60", "years": "3"}, {"company": "MSFT", "want": "nan", "pe": "-4"}, {"view": "nothing"}])
def test_odd_addresses_still_get_an_answer(asked):
    assert "in 100 did it" in open_page(**asked)[1]


@pytest.mark.parametrize("company,why", [("COST", "Why We Count Sales"), ("TSLA", "Why We Count Sales")])
def test_a_company_with_little_profit_is_told_why(company, why):
    assert why in open_page(company=company)[1]


@pytest.mark.parametrize("asked,words", [({"view": "two"}, "asks for more"), ({"view": "two", "company": "KO", "with": "KO"}, "Its Usual P/E"), ({"view": "own"}, "needs the rarest growth"), ({"view": "past"}, "Only Meta")])
def test_the_other_tabs(asked, words):
    assert words in open_page(**asked)[1]


@pytest.mark.parametrize("view", ["one", "two", "own", "past"])
def test_no_words_that_advise(view):
    page = open_page(view=view)[1].lower()
    assert not any(word in page for word in ("you should", "buy ", "sell ", "too expensive", "overpriced", "cheap"))


# ---------------------------------------------------------------- what a price needs


def test_the_paths_are_those_that_were_counted():
    for what, years, size in GROUPS:
        for past in (None, *(odds.group(what, years, size)["past"] if what == odds.SALES else ())):
            paths = price.lines(what, years, size, past)
            grew = [growth for growth, _ in paths if growth is not None]
            assert len(paths) == 100 and grew == sorted(grew, reverse=True) and all(len(path) == years or growth is None for growth, path in paths)
            for growth in (0, .05, .15, .3):  # every hundredth case, so what is drawn fits what is said
                assert abs(sum(one >= growth for one in grew) - price.reached(what, years, size, past, growth)) <= 2
            whole = price.shares(what, years, size, past)
            assert whole == sorted(whole, reverse=True)


def test_growth_that_a_price_needs_is_arithmetic():
    one = {"price": 100, "base": 2.5, "dividend": 0}  # a P/E of 40
    assert price.needed(one, 5, .1, 20) == pytest.approx(1.1 * 2 ** .2 - 1)
    many = price.years_at(one, .15, .1, 20)  # that many years at 15%, then the end P/E gives the wanted return
    assert 2.5 * 1.15 ** many * 20 == pytest.approx(100 * 1.1 ** many)
    assert price.years_at({**one, "base": 6}, .15, .1, 20) == 0 and price.years_at(one, .05, .1, 20) is None


def test_past_prices_are_whole_and_in_order():
    for years in odds.YEARS:
        whole = price.paths()["asked"][str(years)]
        assert sum(one["n"] for one in whole["groups"]) == whole["n"]
        done = [one["did"] / one["n"] for one in whole["groups"]]
        assert done == sorted(done, reverse=True)
        assert [price.past_prices(years, growth)[1] for growth in (-.2, .1, .4)] == [0, 1, 2]


def test_the_stock_page_gives_the_same_count():
    stocks, starts = tool_data.scan_table(), price.starts()[1]
    for ticker in ("AAPL", "COST", "KO", "TSLA"):
        row = stocks.loc[ticker]
        ask = growth_view.Ask(ticker, row, starts.loc[ticker], price.starts()[0], 5, .1)
        found = price.on_stock_page(case.asked(row, tool_data.load_periods(ticker), tool_data.estimates_of(ticker), price.starts()[0], case.ordinary_margin(stocks, row["sector"], "us"), .1, pd.Timestamp.now().normalize(), price.usual_pes().get(ticker, float("nan"))), row)
        assert case.share_at(found[0], found[1], ask.growth) == ask.of_100 and found[2] == ask.like


def test_todays_ten_follow_the_rule_of_the_past_ten():
    found = price.most_today(tool_data.scan_table())
    asked = [price.needed(one, price.YEARS, price.WANTED / 100, price.starts()[0]) for _, one in found.iterrows()]
    assert 0 < len(found) <= 10 and asked == sorted(asked, reverse=True)
    assert all(one["measure"] == "eps" and one["before"][-1] <= one["profit"] for _, one in found.iterrows())


def test_figures_that_round_to_zero_have_no_color():
    assert "gr-flat" in growth_view.signed(.004) and "gr-up" in growth_view.signed(.006) and "gr-down" in growth_view.signed(-.2)
    assert "gr-flat" in growth_view.signed(.08, .14) and "gr-up" in growth_view.signed(.2, .14)  # a gain below the market's isn't green
