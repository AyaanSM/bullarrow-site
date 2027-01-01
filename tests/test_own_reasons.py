"""The rules of Are My Reasons Still True?, with made-up companies, and that what the page says of them is right."""

import pandas as pd
import pytest

import own_reasons as reasons
import own_reasons_view as view

TODAY = "2026-12-31"


def company(sales=None, operating=None, net=None, last=2025, **more):
    count = len(sales or operating or net)
    ends = pd.to_datetime([f"{last - count + 1 + at}-12-31" for at in range(count)])
    rows = pd.DataFrame({"end": ends, "sales": sales or [1000.0] * count, "operating": operating or [None] * count, "net": net or [None] * count, "cash": None, "bought": None, "url": None})
    return rows.assign(**more).astype(dict.fromkeys(reasons.NUMBERS, float))


@pytest.mark.parametrize("sales, state, now", [
    ([100, 130, 170, 210], reasons.TRUE, "Sales grew 24% in 2025"),
    ([100, 100, 130], reasons.ONCE, "Sales grew 30% in 2025"),
    ([100, 130, 170, 195.5], reasons.WEAKER, "Sales grew 15% in 2025, under 20%"),
    ([100, 130, 170, 180], reasons.NO, "Sales grew 5.9% in 2025"),
    ([100, 130, 170, 100], reasons.NO, "Sales fell 41% in 2025"),
    ([100, 105, 110, 115], reasons.NEVER, "Sales grew 4.5% in 2025"),
    ([100, 130, 170, 203.9], reasons.WEAKER, "Sales grew 19.9% in 2025, under 20%"),  # never called 20%
])
def test_growth(sales, state, now):
    check = reasons.check(company(sales=sales), reasons.GROWTH, TODAY)
    assert (check.state, check.now) == (state, now)


@pytest.mark.parametrize("net, state", [([1, 2, 3, 4, 5], reasons.TRUE), ([1, 2, 3, 4, 5, -1], reasons.NO), ([-1, 2, 3, 4, 5], reasons.NEVER), ([1, 2, 3, 4, 5, -1, 2], reasons.NO), ([1, 2, 3, 4], None)])
def test_profit(net, state):
    check = reasons.check(company(net=net), reasons.PROFIT, TODAY)
    assert (check and check.state) == state


@pytest.mark.parametrize("operating, state", [([200, 250], reasons.TRUE), ([100, 250], reasons.ONCE), ([250, 250, 199.1], reasons.WEAKER), ([250, 250, 149], reasons.NO), ([50, 60], reasons.NEVER), ([250, None], None)])
def test_margin(operating, state):
    check = reasons.check(company(operating=operating), reasons.MARGIN, TODAY)
    assert (check and check.state) == state


def test_a_company_that_is_late_or_skipped_a_year_is_not_checked():
    assert reasons.check(company(sales=[100, 130, 170], last=2024), reasons.GROWTH, TODAY) is None
    rows = company(sales=[100, 130, 170, 210])
    assert reasons.check(rows.drop(index=2), reasons.GROWTH, TODAY) is None


def test_which_counts_fit():
    followed = lambda why, **figures: (reasons.followed(reasons.check(company(**figures), why, TODAY), why) or [None])[0]
    assert followed(reasons.GROWTH, sales=[100, 130, 170, 210]) == "lasts"
    assert followed(reasons.GROWTH, sales=[100, 130, 170, 195]) == "weaker"
    assert followed(reasons.GROWTH, sales=[100, 130, 170, 180]) == "broke"
    assert followed(reasons.GROWTH, sales=[100, 130, 170, 180, 185]) == "broken"
    assert followed(reasons.GROWTH, sales=[100, 130, 170, 180, 185, 190]) is None  # nobody counted this
    assert followed(reasons.GROWTH, sales=[10, 13, 17, 18]) is None  # smaller than the companies that were counted
    assert followed(reasons.GROWTH, sales=[100, 105, 110]) is None


def test_a_loss_says_what_came_with_it():
    rows = company(net=[1000, 1000, 1000, 1000, 1000, -5000]).assign(cash=2000.0, bought=[20000.0] * 5 + [12000.0])
    said = reasons.check(rows, reasons.PROFIT, TODAY).said
    assert "Lost" not in said and "lost $8.0 billion of value" in said and "still brought in $2.0 billion of cash" in said


def test_what_a_browser_kept_can_be_anything():
    assert reasons.clean(["KO"]) == reasons.clean(None) == {}
    kept = {"KO": {"why": "profit", "on": "2026-01-05", "said": "x"}, "A": {"why": "hope"}, "B": {"why": "other", "said": "  "}, "C": {"why": "other", "said": " <b> I  like it"}, "D": {"why": "margin", "on": "soon"}, "E": 5, 7: {"why": "profit"}}
    assert reasons.clean(kept) == {"KO": {"why": "profit", "on": "2026-01-05"}, "C": {"why": "other", "said": "<b> I like it"}, "D": {"why": "margin"}}


def test_the_table_leaves_out_who_counts_sales_in_another_way():
    row = {"kind": "year", "isBank": False, "periodEnd": "2025-12-31", "revenue": 1.0, "operatingIncome": 1.0, "netIncome": 1.0, "operatingCash": 1.0, "goodwill": None, "intangibles": 2.0}
    rows = pd.DataFrame([{**row, "ticker": "A"}, {**row, "ticker": "BANK", "isBank": True}, {**row, "ticker": "LAND"}, {**row, "ticker": "A", "kind": "quarter"}])
    found = reasons.table(rows, {"A": "Energy", "LAND": "Real Estate"}, pd.DataFrame({"ticker": ["A"], "period": ["2025-12-31"], "url": ["https://www.sec.gov/a"]}))
    assert found[["ticker", "bought", "url"]].values.tolist() == [["A", 2.0, "https://www.sec.gov/a"]]


T, W, O, X, N = reasons.TRUE, reasons.WEAKER, reasons.ONCE, reasons.NO, reasons.NEVER


@pytest.mark.parametrize("states, others, said", [
    ([], 0, "Write down why"), ([X], 0, "Your reason is no longer true."), ([W], 2, "The one reason we can check is weaker."), ([T, X], 0, "1 of your 2 reasons is no longer true, 1 is still true."),
    ([X, W, T, X], 1, "2 of the 4 reasons we can check are no longer true, 1 is weaker and 1 is still true."), ([X, N, O, T], 0, "1 of your 4 reasons is no longer true, 1 is not true, 1 is true for one year only and 1 is still true."),
    ([T, T], 0, "All 2 of your reasons are still true."), ([T, T], 1, "All 2 reasons we can check are still true."),
])
def test_the_answer_of_the_page(states, others, said):
    assert said in view._summary(states, others)


def test_a_reason_that_was_not_true_when_it_was_saved():
    rows = company(sales=[100, 100, 130, 170, 180])
    assert [reasons.when_saved(rows, reasons.GROWTH, day) for day in ("2026-06-01", "2025-06-01", "2024-06-01", "2023-01-01", None)] == [X, T, O, None, None]


def test_the_parts_of_a_hundred_add_up():
    assert all(sum(lasts[1:]) == 100 for lasts in reasons.LASTS.values())
    assert all(reasons.GOT_WEAKER[why].back + reasons.BROKE_AFTER[why] <= 100 for why in reasons.GOT_WEAKER)
    assert "Neither: 4" in view._split([(53, "a"), (43, "b"), (4, "Neither")])


def grew(*shares):
    sales = [1000.0]
    for share in shares:
        sales.append(sales[-1] * (1 + share))
    return company(sales=sales)


def test_the_story_since_a_reason_was_saved():
    since = lambda rows, day, why=reasons.PROFIT: reasons.since_saved(rows, why, day)
    late = company(net=[-1, 2, 3, 4, 5, 6, -9])  # 2019 to 2025: true for the first time with the report for 2024
    first = "When you saved it", "Not true yet, because of a loss in 2019"
    assert since(late, "2024-06-01") == [first, ("Report for 2024", "True"), ("Report for 2025", "No longer true")]
    assert since(late, "2023-06-01") == []  # too few years by then to tell
    assert since(company(net=[1, 2, 3, 4, 5, 6]), "2025-06-01") == [("When you saved it", "True"), ("Report for 2025", "Still true")]
    assert since(company(net=[1, 2, 3, 4, 5, 6]), "2026-06-01") == [("When you saved it", "True"), ("Yearly reports since", "None yet")]
    assert since(grew(.3, .3, .15), "2025-06-01", reasons.GROWTH) == [("When you saved it", "True"), ("Report for 2025", "Weaker")]
    assert since(grew(.3, .3, .15, .3), "2025-06-01", reasons.GROWTH)[0] == ("When you saved it", "Weaker")


def test_a_reason_that_went_earlier_names_the_last_two_years():
    assert reasons.check(grew(.71, .51, .19, .009, -.029), reasons.GROWTH, TODAY).said == "Sales fell 2.9% in 2025. The year before, they grew 0.9%. This reason was last true in 2022."
    assert reasons.check(grew(.71, .51, .15), reasons.GROWTH, TODAY).said == "Sales grew 15% in 2025, under 20%. The year before, they grew 51%."
