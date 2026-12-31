import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import takeovers
import takeovers_view as view
from takeovers import CHECK, FINISHED, OPEN, Filed

DAYS = pd.to_datetime(["2026-12-28", "2026-12-29", "2026-12-30"])
CLOSES = pd.DataFrame({"CASH": [9, 9.5, 10], "SHARE": [50, 50, 50], "BUYER": [20, 24, 25]}, index=DAYS, dtype=float)


def offers(*rows):
    base = dict.fromkeys(takeovers.COLUMNS) | {"company": "A Company", "buyer": "A Buyer", "step": "Vote", "stepDay": "2027-01-05", "signed": "2026-12-01", "status": OPEN, "url": "https://www.sec.gov/x", "read": "2026-12-30"}
    return pd.DataFrame([base | row for row in rows], columns=takeovers.COLUMNS)


def test_worth_and_gap():
    table = offers({"ticker": "CASH", "cash": 11.0, "before": 8.0}, {"ticker": "SHARE", "ratio": 2.0, "pays": "BUYER", "cash": 5.0, "before": 30.0})
    found = takeovers.measured(table, CLOSES, {"CASH": 1, "SHARE": 2}).set_index("ticker")
    assert list(found.index) == ["SHARE", "CASH"]  # the largest first
    assert found.at["CASH", "gap"] == pytest.approx(.10) and found.at["CASH", "back"] == pytest.approx(-.2)
    assert found.at["SHARE", "worth"] == 55
    assert pd.isna(found.at["SHARE", "back"])  # the old price says nothing where the buyer's shares moved too


def test_the_price_before_an_offer():
    table = offers({"ticker": "CASH", "cash": 11.0, "signed": "2026-12-30"}, {"ticker": "SHARE", "ratio": 2.0, "pays": "BUYER", "signed": "2026-12-30"}, {"ticker": "BUYER", "cash": 26.0, "signed": "2026-12-01"})
    cash, share, buyer = (takeovers.measured(table, CLOSES, {}).set_index("ticker", drop=False).loc[name] for name in ("CASH", "SHARE", "BUYER"))
    assert cash.before == 9.5 and cash.beforeDay == "2026-12-29" and cash.about  # our own close of the day before
    assert view.if_it_fails(cash) == "−5% if it fails" and view.if_it_fails(share) == "Unknown if it fails"
    assert pd.isna(buyer.before) and view.before_text(buyer) == "Not known"  # no price that far back
    dearer = cash.copy()
    dearer["before"], dearer["back"] = 12.0, float("nan")
    assert view.if_it_fails(dearer) == "Old price was higher"


def test_what_cannot_be_measured_is_left_out():
    table = offers({"ticker": "SHARE", "ratio": 2.0, "pays": "GONE"}, {"ticker": "GONE", "cash": 5.0}, {"ticker": "CASH", "cash": 11.0, "status": CHECK})
    assert takeovers.measured(table, CLOSES, {}).empty


def test_what_new_filings_mean():
    texts = {"loan": "terminated its credit agreement", "deal": "Amendment No. 1 to the Merger Agreement", "bid": "received an unsolicited proposal to acquire all shares for $28.00 in cash per share", "calm": "The company opened a factory."}
    said = lambda form, items, url: [(status) for status, _, _ in takeovers.what_happened([Filed("2026-12-30", form, frozenset(items), url)], texts.get)]
    assert said("8-K", ["1.02"], "loan") == [] and said("8-K", ["1.01"], "deal") == [CHECK]
    assert said("8-K", ["8.01"], "bid") == [CHECK] and said("DEFA14A", [], "bid") == [CHECK] and said("8-K", ["8.01"], "calm") == []
    assert said("8-K", ["5.07"], "calm") == [OPEN]
    assert said("25-NSE", [], "calm") == [FINISHED] == said("8-K", ["2.01", "5.01"], "calm")


def test_a_vote_that_is_over_says_so():
    row = next(offers({"ticker": "CASH", "cash": 11.0}).itertuples())
    assert view.step(row, "2027-01-04") == "Vote Jan 5" and view.step(row, "2027-01-06") == "Vote was due Jan 5"


def test_the_saved_offers_are_complete():
    table = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "takeovers.csv")
    assert list(table.columns) == takeovers.COLUMNS and not table["ticker"].duplicated().any()
    assert table["url"].str.startswith("https://www.sec.gov/").all() and table[["company", "buyer", "signed", "read"]].notna().all().all()
    assert (table["cash"].notna() | table["ratio"].notna()).all() and table["ratio"].notna().eq(table["pays"].notna()).all()
    assert table["status"].isin([OPEN, FINISHED, takeovers.ENDED, CHECK]).all()


def test_every_line_can_be_shown():
    """The list itself: known states, one line a company, an address at the SEC, days that are days, and a worth for each open offer."""
    listed = pd.read_csv("data/takeovers.csv")
    assert list(listed.columns) == takeovers.COLUMNS and listed["ticker"].is_unique
    assert set(listed["status"]) <= {takeovers.OPEN, takeovers.FINISHED, takeovers.ENDED, takeovers.CHECK}
    assert listed["url"].str.startswith("https://www.sec.gov/Archives/").all() and pd.to_datetime(listed["read"]).notna().all()
    is_open = listed[listed["status"].eq(takeovers.OPEN)]
    assert (is_open["cash"].notna() | is_open["ratio"].notna()).all() and is_open["ratio"].notna().eq(is_open["pays"].notna()).all()
    assert is_open["step"].notna().all()


def test_the_old_price_is_worked_out_from_the_premium():
    table = offers({"ticker": "CASH", "cash": 14.6, "premium": .46})
    one = takeovers.measured(table, pd.DataFrame({"CASH": [14.0]}, index=pd.to_datetime(["2026-12-30"])), {}).iloc[0]
    assert one.about and round(one.before, 2) == 10 and round(one.back, 2) == -.29


def test_what_an_offer_waits_for():
    kind = lambda step: takeovers.stage(next(offers({"ticker": "CASH", "cash": 11.0, "step": step}).itertuples()))
    assert [kind(step) for step in ("Vote", "Both votes", "Last day to hand in", "Vote and court")] == [takeovers.VOTE] * 4
    assert [kind(step) for step in ("Regulators", "Court", "Hearings in New Mexico")] == [takeovers.REGULATORS] * 3 and kind("Closing") == takeovers.CLOSING


def test_the_offer_line_starts_with_the_agreement_and_moves_with_the_buyer():
    days = pd.bdate_range("2026-10-01", "2026-12-30")
    closes = pd.DataFrame({"SHARE": 50.0, "BUYER": 20.0}, index=days)
    closes.loc["2026-12-15":, "BUYER"] = 30.0
    one = next(offers({"ticker": "SHARE", "ratio": 2.0, "pays": "BUYER", "cash": 5.0}).itertuples())
    prices, gets = takeovers.history(one, closes)
    assert gets[:"2026-11-30"].isna().all() and gets["2026-12-01"] == 45 and gets.iloc[-1] == 65 and len(prices) == len(gets)
    assert takeovers.history(one, closes.iloc[-3:]) is None and takeovers.history(one._replace(ticker="GONE"), closes) is None


def test_offers_to_watch_are_three_different_ones():
    table = pd.DataFrame({"ticker": ["BIG", "FAR", "OVER", "FARTHER"], "gap": [.01, .2, -.1, .5]})
    assert [(why, one.ticker) for why, one in takeovers.to_watch(table)] == [(takeovers.WIDEST, "FARTHER"), (takeovers.OVER, "OVER"), (takeovers.LARGEST, "BIG")]
    assert [one.ticker for _, one in takeovers.to_watch(table.iloc[1:2])] == ["FAR"]


def test_the_next_dates_leave_out_those_that_passed():
    table = offers({"ticker": "A", "stepDay": "2027-02-01"}, {"ticker": "B", "stepDay": "2026-12-30"}, {"ticker": "C", "stepDay": "2027-01-02"}, {"ticker": "D", "stepDay": None})
    assert takeovers.dates(table, "2026-12-30", 5)["ticker"].tolist() == ["C", "A"]


def test_every_buyer_ticker_is_that_buyers():
    listed, names = pd.read_csv("data/takeovers.csv"), pd.read_csv("data/stock_data.csv").set_index("ticker")["company"]
    for one in listed[listed["buyerTicker"].notna()].itertuples():
        assert names[one.buyerTicker].split()[0].lower()[:2] == one.buyer.split()[0].lower()[:2], one.ticker


def test_admins_get_only_what_the_public_page_shows():
    offers = pd.DataFrame([{"ticker": "AAA", "company": "A", "buyer": "B", "price": 9.0, "worth": 10.0, "before": float("nan"), "ratio": None, "signed": "2026-12-01", "step": None, "stepDay": None, "note": None, "expected": None},
                           {"ticker": "CCC", "company": "C", "buyer": "D", "price": 9.0, "worth": 10.004, "before": 5.0, "ratio": 0.5, "signed": "2026-10-01", "step": "Vote", "stepDay": "2027-01-12", "note": "N", "expected": "In May"}])
    found = takeovers.for_admins(offers, "2026-12-31")
    assert found == {"day": "2026-12-31", "offers": [
        {"ticker": "CCC", "company": "C", "buyer": "D", "days": 91, "price": 9.0, "worth": 10.0, "before": 5.0, "shares": True, "step": "Vote", "stepDay": "2027-01-12", "note": "N", "expected": "In May"},
        {"ticker": "AAA", "company": "A", "buyer": "B", "days": 30, "price": 9.0, "worth": 10.0, "before": None, "shares": False, "step": "", "stepDay": "", "note": "", "expected": ""}]}
