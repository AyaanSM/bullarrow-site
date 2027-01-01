import pandas as pd
import pytest

import more_funds as more


@pytest.mark.parametrize("called, filer, name", [
    ("VANGUARD FTSE ALL-WORLD EX-US INDEX FUND", "VANGUARD INTERNATIONAL EQUITY INDEX FUNDS", "Vanguard FTSE All-World ex-US Index Fund"), ("U.S. Core Equity 1 Portfolio", "DFA INVESTMENT DIMENSIONS GROUP INC", "DFA U.S. Core Equity 1 Portfolio"),
    ("MidCap Fund (f/k/a MidCap Blend Fund)", "Principal Funds, Inc", "Principal MidCap Fund"), ("Semiconductors Portfolio", "FIDELITY SELECT PORTFOLIOS", "Fidelity Select Semiconductors Portfolio"),
    ("T. Rowe Price Value Fund, Inc.", "T. ROWE PRICE VALUE FUND, INC.", "T. Rowe Price Value Fund"), ("State Street(R) SPDR(R) Portfolio S&P 500(R) Growth ETF", "SPDR SERIES TRUST", "State Street SPDR Portfolio S&P 500 Growth ETF"),
])
def test_names(called, filer, name):
    assert more.name_of(called, filer) == name


def test_an_etf_that_is_a_class_of_a_fund_has_its_own_name():
    goal = "Vanguard FTSE Europe ETF, an exchange-traded share class of Vanguard European Stock Index Fund (the Fund), seeks to track an index."
    assert more.name_of("VANGUARD EUROPEAN STOCK INDEX FUND", "", goal, etf_class=True) == "Vanguard FTSE Europe ETF"
    assert more.name_of("VANGUARD ENERGY INDEX FUND", "", etf_class=True) == "Vanguard Energy ETF"


@pytest.mark.parametrize("goal, said", [
    ("The iShares MSCI EAFE ETF (the Fund ) seeks to track the investment results of an index composed of large- and mid-capitalization developed market equities, excluding the U.S. and Canada.", "that follows an index of large and mid-size developed market stocks, excluding the U.S. and Canada"),
    ("The Invesco S&amp;P MidCap Momentum ETF (the Fund) seeks to track the investment results (before fees and expenses) of the S&amp;P MidCap 400 Momentum Index (the Underlying Index).", "that follows the S&P MidCap 400 Momentum Index"),
    ("Fidelity Small Cap Value Fund seeks capital appreciation.", "whose managers aim for growth"),
    ("The investment objective of the U.S. Micro Cap Portfolio (the Portfolio) is to achieve long-term capital appreciation.", "whose managers aim for long-term growth"),
    ("Vanguard Growth and Income Fund (the Fund) seeks to provide a total return (capital appreciation plus dividend income) greater than the return of the S&amp;P 500 Index.", ""),
    ("The funds investment objectives are to provide you with current income while", ""),
])
def test_what_a_fund_does_in_plain_words(goal, said):
    assert more.about(goal) == said


def test_target_dates_and_funds_that_get_no_page():
    assert more.about("", "Fidelity Freedom 2045 Fund").startswith("for people who retire around 2045") and "2035" in more.about("", "American Funds 2035 Target Date Retirement Fund")
    assert more.resets_daily("ProShares UltraPro QQQ", "seeks daily investment results that correspond to three times (3x) the daily performance") and not more.resets_daily("Invesco BulletShares 2027 Corporate Bond ETF", "")
    assert not more.for_sale("Fidelity Series Growth Company Fund") and not more.for_sale("Vanguard Total International Bond II Index Fund") and more.for_sale("Vanguard Windsor II Fund")


def test_the_class_that_most_people_can_buy_stands_for_a_fund():
    assert more.by_class("Growth Fund", [("Class R-6", "RGAGX", .003), ("Class 529-A", "CGFAX", .007), ("Class A", "AGTHX", .006)])[0] == "AGTHX"
    assert more.by_class("Index Fund", [("Admiral Shares", "VFIAX", .0004), ("ETF Shares", "VOO", .0003)])[0] == "VOO"
    assert more.by_class("Institutional Index Fund", [("Institutional Plus Shares", "VIIIX", .0002), ("Institutional Shares", "VINIX", .0004)])[0] == "VINIX"
    symbols = pd.DataFrame({"symbol": ["VOO", "VFINX", "VFIAX", "VFFSX", "QCSTRX"], "seriesId": ["S1"] * 5})
    assert more.other_symbols(symbols, {"VOO": "S1", "VFIAX": "S1"}) == {"VFINX": "VFIAX", "VFFSX": "VFIAX"}


def test_returns_of_reports_make_one_line_without_gaps():
    row = lambda day, filed, *three: {"CLASS_ID": "C1", "REPORT_DATE": day, "FILING_DATE": filed, **dict(zip(more._THREE, three))}
    months = more.by_month(pd.DataFrame([row("31-MAR-2026", "20-MAY-2026", "1", "2", "3"), row("30-JUN-2026", "20-AUG-2026", "4", "N/A", "6"), row("30-JUN-2026", "25-AUG-2026", "4", "5", "6")]))
    months = more.join(months, [["C1", "7", "8", "10", pd.Timestamp("2026-09-30")]] + [["C1", "0", "0", "1", pd.Timestamp("2025-12-31")]])
    grown = more.growth_of(months["C1"])
    assert grown["through"] == "2026-09" and len(grown["growth"]) == 13 and grown["growth"][:4] == [10_000, 10_000, 10_000, 10_100] and grown["growth"][-1] / grown["growth"][-2] == pytest.approx(1.1, abs=1e-3)
    del months["C1"][pd.Period("2026-02", "M")]
    assert more.growth_of(months["C1"]) == {} and more.growth_of(None) == {}


def test_returns_count_only_if_the_prospectus_agrees():
    months = dict.fromkeys(pd.period_range("2024-01", "2025-12", freq="M"), .01)  # 12.68% a year
    assert more.fits(months, [(2025, [.127], [])]) and more.fits(months, [(2025, [.0705], [])], .05) and more.fits(months, [(2025, [.0705], [])]) is False
    assert more.fits(months, [(2025, [], [.1])]) is None and more.fits(None, [(2025, [.1], [])]) is None and more.fits(months, [(2026, [.127], [.3])])
    five = dict.fromkeys(pd.period_range("2021-01", "2025-12", freq="M"), .01)
    assert more.fits(five, [(2025, [.127], [.127])]) and more.fits(five, [(2025, [.127], [.03])]) is False  # one wrong month long ago
    charged = {month: value - .05 for month, value in five.items()}  # takes its sales charge off every month
    sound = more.sound_of({"A": charged, "I": five, "ETF": five, "NEW": five}, {"I": [(2025, [.127], [])]}, {}, {key: ["A", "I", "ETF"] for key in ("A", "I", "ETF")})
    assert [sound(key) for key in ("A", "I", "ETF", "NEW", "GONE")] == [None, True, True, None, None]
    sold = [("Class A", "AAAAX", .01), ("Class I", "AAAIX", .007), ("C Shares", "AAACX", .018)]
    assert more.facts_of("Test Fund", "", "", sold, {"AAAAX": False, "AAAIX": True, "AAACX": True}.get)["ticker"] == "AAAIX"
    assert more.facts_of("Test Fund", "", "", sold, lambda ticker: False)["ticker"] == "AAAAX"


def test_a_fund_that_misses_something_is_left_out():
    whole = {"name": "A", "series": "S1", "fee": .001, "growth": [10_000, 10_100]}
    result = {"funds": {"SPY": {"series": "S0", "fee": .001, "twin": ["BBB", .95]}, "AAA": whole, "BBB": whole | {"series": "S2"}, "CCC": whole | {"series": "S3", "growth": [10_000, 30_000]}},
              "series": {"S0": {}, "S1": {"kinds": {"Stocks": 1}, "held": []}, "S3": {"kinds": {"Stocks": 1}, "held": []}}, "symbols": {"AAAX": "AAA", "BBBX": "BBB"}}
    more.leave_out(result, {"SPY": "S0"})
    assert list(result["funds"]) == ["SPY", "AAA"] and list(result["series"]) == ["S0", "S1"] and result["symbols"] == {"AAAX": "AAA"} and "twin" not in result["funds"]["SPY"]


def test_a_fund_says_what_it_owns_where_its_goal_says_little():
    import fund_words
    say = lambda name, about, kinds, countries=None: fund_words.lead("AAAAX", "Mutual fund", None, {"name": name, "about": about}, {"kinds": kinds, "countries": countries or {}})
    bonds = {"Bonds of Other Governments": .5, "Company Bonds": .3}
    assert say("World Bond Fund", "whose managers aim for income consistent with prudent management", bonds) == "AAAAX, a mutual fund whose managers pick bonds of other governments and company bonds for income"
    assert say("Short-Term Bond ETF", "", {"US Government Bonds": .7}) == "AAAAX, a mutual fund that owns US government bonds"  # it may follow an index
    assert say("Emerging Markets Index Fund", "", {"Stocks": .99}, {"CN": .4, "US": .01}).endswith("that follows an index of companies of emerging markets")
    assert say("Mid Cap Value Fund", "whose managers aim for growth", {"Stocks": .99}, {"US": .97}).endswith("whose managers pick mid-size US companies that look cheap")
    assert say("Plan 2020", "for people who retire around 2020, which moves from stocks to bonds as the year comes closer", {}).endswith("for people who retired around 2020, with fewer stocks and more bonds as they grow older")


def test_classes_that_few_can_buy_come_last():
    classes = [("Class W", "THCWX", 0.0), ("Investor C Shares", "THCCX", .018), ("Class R6", "THCRX", .001), ("Class A", "THCVX", .0045)]
    assert more.by_class("Index Fund", classes)[0] == "THCVX" and set(more.by_class("Index Fund", classes)[-2:]) == {"THCWX", "THCCX"}
