"""Share Dilution Risk: what filings say about sales, and how the sales of a company are put together."""

import datetime
import json
import subprocess
import sys

import pytest

import deal_terms
import dilution_view
import new_shares
import share_deals

SPLITLESS = []


def test_a_public_sale():
    one = deal_terms.terms("424B5", "PROSPECTUS SUPPLEMENT 71,428,572 Shares Common Stock We are offering 71,428,572 shares of our common stock. The public offering price of $1.05 per share. We estimate that the net proceeds from this offering will be approximately $69.9 million.")
    assert (one["kind"], one["shares"], one["price"], one["net"]) == ("sale", 71_428_572, 1.05, 69_900_000)
    assert deal_terms.say(one) == "Sold 71.4M shares at $1.05, about $69.9M after costs"


def test_a_plan_on_the_exchange_and_a_resale_bring_no_sum():
    bit = deal_terms.terms("424B5", "We have entered into a sales agreement. We may offer and sell shares of our common stock having an aggregate offering price of up to $100,000,000 from time to time through the agent in at the market offerings.")
    assert bit["kind"] == "bit by bit" and bit["gross"] == 1e8 and deal_terms.money(bit) is None
    holders = deal_terms.terms("424B3", "This prospectus relates to the resale by the selling stockholders of up to 5,462,751 shares of our common stock. We will not receive any proceeds from the sale.")
    assert holders["kind"] == "resale" and holders["shares"] == 5_462_751


def test_the_money_tells_how_many_shares_were_sold():  # Deep Fission, February 2026
    one = deal_terms.terms("8-K", "the Company agreed to issue and sell a minimum of 1,333,333 shares of Common Stock at a purchase price of $15.00 per share. At the Closing, the Company issued and sold 5,333,333 shares of Common Stock. The gross proceeds of the offering were $80.0 million.")
    assert one["shares"] == 5_333_333 and one["price"] == 15


def test_warrants_right_after_others_are_found():
    found = deal_terms.warrants("Pre-Funded Warrants to Purchase up to 2,000,000 Shares of Common Stock Warrants to Purchase up to 21,000,000 Shares of Common Stock with an exercise price of $1.25 per share")
    assert found == [21_000_000, [1.25]]


PAGE = "x" * 3000 + " SUBJECT TO COMPLETION PROSPECTUS "


def test_who_sells_in_a_plan():
    own = deal_terms.plan(PAGE + "We may offer and sell, from time to time, up to $300,000,000 of common stock, preferred stock and debt securities.")
    assert own == {"who": "company", "gross": 3e8, "shares": None} and share_deals.planned(own)[1:] == ["plan", 3e8]
    holders = deal_terms.plan(PAGE + "This prospectus relates to the resale by the selling stockholders of up to 20,855,091 shares of our common stock. We will not receive any proceeds from the sale by the selling stockholders.")
    assert holders == {"who": "holders", "gross": None, "shares": 20_855_091} and share_deals.planned(holders)[1:] == ["resale", 0]
    both = deal_terms.plan(PAGE + "We may offer and sell up to $50,000,000 of our common stock. The selling stockholders may offer up to 1,000,000 shares of common stock. We will not receive any proceeds from the sale by them.")
    assert both == {"who": "both", "gross": 5e7, "shares": 1e6}


def test_only_the_page_of_fees():
    assert deal_terms.plan("EX-FILING FEES Calculation of Filing Fee Tables Fees to be Paid 1 Equity Common Stock 457(a) 32,203,000 $ 27.46 $ 884,294,380.00 Total Offering Amounts: $ 884,294,380.00")["who"] == "holders"
    own = deal_terms.plan("EX-FILING FEES Calculation of Filing Fee Tables Unallocated 457(o) $ 250,000,000.00 Total Offering Amounts: $ 250,000,000.00")
    assert own == {"who": "company", "gross": 2.5e8, "shares": None}


def test_promised_shares_in_the_notes():
    table = "securities were excluded as they would be antidilutive: September 30, 2026 2025 Stock options 2,817,662 2,463,458 Warrants 18,210,026 5,558,333 Restricted stock units 25,000 25,000 Total 21,052,688 8,046,791 Income taxes"
    assert deal_terms.promised(table, 62e6) == ({"options": 2_817_662, "warrants": 18_210_026, "awards": 25_000}, 2)
    thousands = "anti-dilutive securities (in thousands): Options 2,297 2,000 Warrants 7,100 7,000 Notes"
    assert deal_terms.promised(thousands, 31e6)[0] == {"options": 2_297_000, "warrants": 7_100_000}
    assert deal_terms.promised("Nothing of that kind.", 1e6) is None


def test_promised_shares_must_fit_the_data_of_the_report():
    table = ({"options": 100, "warrants": 900}, 1)
    assert share_deals.promises(table, 1000, 5000) == [table[0], 0] and share_deals.promises(table, None, 5000) == [table[0], 1]
    assert share_deals.promises(table, 400, 5000) is None and share_deals.promises(None, 400, 5000) is None


def test_the_count_on_the_first_page():
    assert deal_terms.cover("Yes ☐ No ☒ The number of shares outstanding of the issuer’s common stock as of November 10, 2026 was 591,442,459. INDEX") == ("November 10, 2026", 591_442_459)
    assert deal_terms.cover("As of June 30, 2026, there were 44,550,005 shares of Class A common stock and 4,166,667 shares of Class B common stock outstanding.") is None


def sale(**changes):
    return {"kind": "sale", "shares": 1e6, "price": 2.0, "gross": 2e6, "net": 1.9e6, "warrants": None} | changes


COMPANY = {"end": "2026-09-30", "cover": "2026-11-05", "cash": 5e6, "used": 8e6, "level": 3, "counts": [("2026-05-01", 9e6), ("2026-08-01", 9e6), ("2026-11-05", 10e6)]}
PRICES = [(f"2026-{month:02d}-28", 2.1) for month in range(5, 13)]


def test_two_filings_on_one_sale_are_one():
    filings = [("2026-10-05", "424B5", "a", sale()), ("2026-10-06", "sold", "b", sale(kind="private", net=None)), ("2026-11-20", "424B5", "c", sale(shares=3e6, gross=6e6, net=5.7e6))]
    found = share_deals.sales_of(filings, COMPANY, PRICES, SPLITLESS)
    assert [(one["day"], one["counted"], one["since_cover"]) for one in found] == [("2026-11-20", True, True), ("2026-10-05", True, False)]


def test_a_sale_that_the_count_does_not_show_is_not_counted():
    found = share_deals.sales_of([("2026-06-10", "424B5", "a", sale(shares=6e6, gross=12e6, net=11e6))], COMPANY, PRICES, SPLITLESS)
    assert found[0]["odd"] and not found[0]["counted"]


def test_a_price_from_before_a_merger_of_shares():
    found = share_deals.sales_of([("2026-10-05", "424B5", "a", sale(shares=1e7, price=.2))], COMPANY, PRICES, [("2026-10-20", .1)])
    assert found[0]["shares"] == 1e6 and found[0]["price"] == 2


def rated(**changes):
    look = {"assets": 2e7, "equity": 1e7, "profit": -9e6, "operating": -8e6, "cash": 5e6, "months": 7.5, "grown": 1.3, "grown2": 1.1, "more": 1e6, "shares": 1e7, "takedowns": 1, "resales": 0, "shelf": 1, "s1": 0, "private": 0, "reverse": False, "delist": 0}
    return look | changes


def test_more_cash_lowers_the_chance():
    model = json.loads(dilution_view.MODEL.read_text())
    look = rated()
    after = look | share_deals.with_cash(look, 2.5e7)
    assert after["months"] == pytest.approx(37.5) and after["assets"] == 4e7
    assert new_shares.true_chance(after, model) < new_shares.true_chance(look, model)
    assert dict(share_deals.what_if(None, look, model))["A year of cash comes in without new shares"] < new_shares.true_chance(look, model)


def test_what_a_plan_lets_the_company_raise():
    assert dilution_view._asked(172e6, ["Holders may resell", "resale", 0]) is None
    assert dilution_view._asked(55e6, ["Both", "both", 50e6]) == 50e6
    assert dilution_view._asked(300e6, ["Plan", "plan", None]) == 300e6 and dilution_view._asked(None, None) is None


def test_the_count_that_the_data_lack():
    one = {"shares": 100, "grown": 2.0, "quarters": [("2026-08-11", 100)], "pro": {"grown": 2.0, "counts": [["2026-08-11", "2026-08-12", 100, None, "a"]]}, "deals": {"count": ["2026-11-10", 110, "2026-11-12", "b/b.htm"], "reports": ["a/a.htm"]}}
    found = dilution_view.with_count(one)
    assert found["shares"] == 110 and found["grown"] == 2.2 and found["quarters"][-1] == ["2026-11-10", 110] and found["deals"]["reports"][0] == "b/b.htm"


def test_filings_that_have_to_be_read():
    rows = [("2026-12-01", "8-K", "3.02"), ("2026-11-20", "S-3", ""), ("2026-11-19", "S-3/A", ""), ("2026-11-10", "10-Q", ""), ("2026-08-10", "10-Q", ""), ("2024-01-05", "424B5", "")]
    record = {"filings": {"recent": {name: [row[place] for row in rows] for place, name in enumerate(("filingDate", "form", "items"))} | {"accessionNumber": [str(place) for place in range(6)], "primaryDocument": ["d.htm"] * 6}}}
    assert share_deals.wanted(record, "2026-09-30", 3, datetime.date(2026, 12, 31)) == [("2026-12-01", "sold", "0/d.htm"), ("2026-11-20", "plan", "1/d.htm"), ("2026-11-10", "report", "3/d.htm")]


def test_an_industry_comes_from_the_sec_code_where_our_list_has_none():
    assert dilution_view.industry("Chemicals", "Chemicals", "2836") == "Chemicals"
    assert dilution_view.industry(None, "Other", "2836") == dilution_view.industry("Biotechnology", "Health", None) == "Medicines"
    assert dilution_view.industry(None, None, None) == "All Others"


NINE = "During the three and nine months ended September 30, 2026, the Company "


def test_what_was_sold_bit_by_bit():
    one = deal_terms.drip("During the nine months ended September 30, 2026, we sold 2,000,000 shares of common stock under our at-the-market program for net proceeds of $5.0 million.")
    assert one[:3] == [2_000_000, 5_000_000, 9] and one[4] == "2026-09-30"
    both = deal_terms.drip(NINE + "sold 0.1 million and 2.3 million shares of common stock pursuant to the Distribution Agreement for gross proceeds of $ 0.1 million and $ 5.7 million, respectively, before commissions.")
    assert both[:3] == [2_300_000, 5_700_000, 9]  # Annovis: the year so far, not the quarter


def test_shares_bought_back_are_not_sold():
    assert deal_terms.drip(NINE + "repurchased 0.6 million and 5.3 million shares of its common stock in the open market for $ 48 million and $ 403 million, respectively.") is None


def test_what_is_left_of_a_plan():
    assert deal_terms.room("We have an at-the-market program with an agent. As of September 30, 2026, $40.6 million of shares remained available for sale under the at-the-market program.")[0] == 40.6e6


def test_a_promise_not_to_sell_more():
    assert deal_terms.quiet("We have agreed, subject to certain exceptions, not to offer, issue or sell any shares of our common stock for a period of 90 days after the date of this prospectus supplement.") == 90
    assert deal_terms.quiet("The holders will not sell their shares for a period of 90 days.") is None


def test_only_the_newest_plan_on_the_exchange_counts():
    said = {path: ["Plan to sell shares bit by bit, up to $100M"] for path in ("new", "old")}
    sales = [["2026-11-01", "424B5", 1e8, "new", 0], ["2026-05-01", "424B5", 1e8, "old", 0], ["2026-04-01", "S-3", 3e8, "shelf", 0]]
    assert [each[2] for each in dilution_view._newest_program(sales, said)] == [1e8, None, 3e8]


def test_a_filing_from_before_a_merger_of_shares_says_so():
    one = {"sales": [["2026-08-01", "8-K", None, "deal"]], "deals": {"after": []}}
    words = dilution_view._before_split("Sold 10.0M shares at $0.14", "deal", one, [["2026-10-05", 1 / 80]])
    assert words == "Sold 10.0M shares at $0.14 (as of that day, before 80 shares were merged into 1 on October 5)"
    assert dilution_view._before_split("Sold 10.0M shares at $0.14", "deal", one, [["2026-07-05", 1 / 80]]) == "Sold 10.0M shares at $0.14"


def test_the_page_opens_where_there_are_no_processes():  # the visitor's browser reads dilution_view.py with all other pages
    script = "import sys; sys.modules['_multiprocessing'] = None; sys.modules['multiprocessing'] = None; import dilution_view; assert 'share_deals' not in sys.modules"
    done = subprocess.run([sys.executable, "-c", script], cwd=dilution_view.ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-1000:]


def test_the_filing_behind_its_page_of_fees():  # GameStop, December 10, 2026: a plan for $15.1 billion, read as a sale from its page of fees
    files = [("0001193125-26-493254-index.html", 0), ("d76227d424b5.htm", 390935), ("d76227dexfilingfees.htm", 19027), ("d76227dex51.htm", 400000), ("R2.htm", 19629), ("g76227g01g01.jpg", 36643)]
    assert share_deals.itself(files) == "d76227d424b5.htm"
    assert share_deals.itself([("ex107.htm", 9), ("forms-3.htm", 5), ("ex5-1.htm", 90)]) == "forms-3.htm" and share_deals.itself(files[2:3]) is None
    assert all(share_deals.FEES.search(name) for name in ("dp243049_exfilingfees.htm", "tm1_ex-filingfees.htm", "ny20_ex107.htm", "bivi-424b5ex107.htm", "jobyexfilingfee12926.htm", "vktx-exfiling_fees.htm", "biohavenfilingfees.htm"))
    assert not any(share_deals.FEES.search(name) for name in ("d141720d424b5.htm", "ino-20260930.htm", "tm2615250d3_s1.htm", "ex10.htm"))


def test_two_series_of_warrants_add_up():
    """Inovio, April 2, 2026: 12.5 million shares with a series A and a series B warrant each."""
    text = "12,500,000 Shares of Common Stock Series A Warrants to Purchase up to 12,500,000 Shares of Common Stock Series B Warrants to Purchase up to 12,500,000 Shares of Common Stock. Each warrant has an exercise price of $1.40 per share."
    assert deal_terms.warrants(text) == [25_000_000, [1.4]]


def test_a_doubt_after_evaluating():
    """Ocugen, September 30, 2026."""
    assert deal_terms.doubt("After evaluating these conditions and management's plans, the Company has concluded that there is substantial doubt about the Company's ability to continue as a going concern within one year.")
    assert not deal_terms.doubt("Management evaluates whether there is substantial doubt about the Company's ability to continue as a going concern.")


def test_a_loan_with_a_few_shares_on_top_is_no_sale():  # Genelux, December 2026: $6.25 million and 937,500 shares at $1.72
    terms = {"kind": "private", "shares": 937_500, "price": None, "gross": 6_250_000, "net": None, "warrants": None}
    about = {"end": "2026-09-30", "cover": "2026-11-05", "cash": 10e6, "used": 30e6, "level": 3, "counts": []}
    (sale,) = share_deals.sales_of([("2026-12-28", "sold", "a", terms)], about, [("2026-11-30", 2.0), ("2026-12-31", 1.72)], [])
    assert sale["odd"] and sale["shares"] is None and not sale["counted"]
