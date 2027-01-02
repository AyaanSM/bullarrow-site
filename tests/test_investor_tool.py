"""The figures of Top Investors, with made-up reports."""

import pandas as pd

import investor_tool as tool

DAYS = ["2016-09-30", "2016-12-31", "2017-03-31", "2017-06-30"]
COLUMNS = ["id", "ticker", "name", "quarter", "shares", "value", "key"]


def reports(*rows):
    return pd.DataFrame([(one, one if one.isalpha() else "", one, DAYS[at], shares, shares * price, key) for key, one, at, shares, price in rows], columns=COLUMNS)


ONE = reports(("a", "AAA", 0, 100, 10e3), ("a", "AAA", 1, 150, 10e3), ("a", "AAA", 2, 150.01, 10e3), ("a", "AAA", 3, 60, 10e3), ("a", "BBB", 1, 10, 50e3), ("a", "BBB", 2, 10, 50e3), ("a", "123456789", 3, 5, 20e3))


def test_what_an_investor_did_in_each_quarter():
    own = tool.Portfolio(ONE, "2016-12-31")
    assert own.start == 1 and own.days == DAYS
    assert own.counts() == [[0, 0, 0], [2, 0, 0], [0, 0, 0], [1, 2, 1]]  # a change of a hundredth of a share is none
    part, amount = own.changes(3)
    assert part["BBB"] == -1 and amount["BBB"] == -500e3 and round(part["AAA"], 3) == -.6 and amount["123456789"] == 100e3


def test_the_file_of_an_investor():
    own = tool.Portfolio(ONE, "2016-12-31")
    names = {"AAA": ["Alpha", .1, 1], "BBB": ["Beta", None, 1], "123456789": ["Gone", None, 0]}
    file = own.file(names, [], {"AAA": "One sentence.", "ZZZ": "Of nobody."})
    assert file["held"] == [["AAA", 0, [100, 150, 150, 60], [1000, 1500, 1500, 600]], ["123456789", 3, [5], [100]], ["BBB", 1, [10, 10], [500, 500]]]
    assert file["total"] == [1000000, 2000000, 2000100, 700000] and file["count"] == [1, 2, 2, 2] and file["whole"] and file["heads"] == {"AAA": "One sentence."}
    some = own.file(names, [], {}, {"AAA"})
    assert [one[0] for one in some["held"]] == ["AAA"] and some["count"] == file["count"] and not some["whole"]


def test_companies_that_are_gone_get_a_plain_name():
    for name, said in {"Twenty First Centy Fox Inc (FOXA)": "Twenty First Century Fox", "iShares Inc (EWY)": "iShares South Korea", "iShares Tr (IWD)": "iShares IWD", "New Relic Inc (NEWR)": "New Relic", "Comcast Corp New (CMCSA)": "Comcast", "Spdr Ser Tr (XAR)": "SPDR XAR", "HP Inc (HPQ)": "HP Inc"}.items():
        assert tool.plain(name) == said


def test_how_much_of_two_portfolios_is_the_same():
    rows = reports(("a", "AAA", 3, 60, 1), ("a", "BBB", 3, 40, 1), ("b", "AAA", 3, 25, 1), ("b", "CCC", 3, 75, 1), ("c", "123456789", 3, 10, 1), ("a", "CCC", 2, 900, 1))
    assert tool.alike(rows, ["a", "b", "c"], DAYS[3]) == (["a", "b", "c"], [[250], [0, 0]], [[1], [0, 0]])


def test_how_many_owned_a_stock_in_each_quarter():
    rows = reports(("a", "AAA", 2, 1, 1), ("a", "AAA", 3, 1, 1), ("b", "AAA", 3, 1, 1), ("b", "BBB", 2, 1, 1))
    counted, owners = tool.owners_by_quarter(rows, DAYS[1:])
    assert counted == [0, 2, 2] and owners == {"AAA": [0, 1, 2], "BBB": [0, 1, 0]}


def test_large_buys_against_the_market():
    buys = pd.DataFrame({"id": ["AAA", "BBB", "CCC"], "quarter": DAYS[1:], "part": [.03, .02, .05], "moved": [.2, .1, None], "market": [.1, .1, None], "moved3": [None] * 3, "market3": [None] * 3}).astype({name: float for name in ("moved", "market", "moved3", "market3")})
    assert tool.beat(buys) == [2, 1] and tool.beat(buys, "3") == [0, 0]
    assert tool.buy_rows(buys)[0] == ["CCC", DAYS[3], .05, None, None, None, None]


def test_prices_of_another_company_are_not_drawn():
    bars = pd.DataFrame({"close": [10.0] * 200}, index=pd.bdate_range("2016-09-01", periods=200))
    assert tool.fits(bars, {"2016-12-31": 10.5, "2017-03-31": 9.9}) and not tool.fits(bars, {"2016-12-31": 30.0, "2017-03-31": 31.0}) and not tool.fits(bars, {})


def test_the_chart_of_a_stock():
    days = pd.bdate_range("2016-10-03", "2017-06-30")
    bars = pd.DataFrame({name: [float(at + 1) for at in range(len(days))] for name in ("open", "high", "low", "close")}, index=days)
    chart = tool.chart_file(bars, None, DAYS[1:])
    assert chart["c"][0][0] == "1610" and len(chart["c"]) == 9 and chart["l"] == len(days) and len(chart["a"]) == 3 and "p" not in chart
    assert abs(chart["a"][0] - bars["close"][:"2016-12-31"].mean()) < .01
