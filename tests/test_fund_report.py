import pandas as pd
import pytest

import fetch_fund_reports as fetcher
import fund_report as report


def holdings(*rows):
    blank = {"title": "", "lei": "", "cusip": "", "isin": "", "kind": report.STOCKS}
    return pd.DataFrame([blank | row for row in rows])


XML = """<edgarSubmission xmlns="http://www.sec.gov/edgar/nport"><formData><genInfo><seriesName>Test Fund</seriesName><repPdDate>2026-09-30</repPdDate></genInfo><invstOrSecs>
<invstOrSec><name>NVIDIA Corp</name><lei>549300S4KLFTLO7GSQ80</lei><title>NVIDIA</title><cusip>67066G104</cusip><identifiers><isin value="US67066G1040"/></identifiers><balance>10</balance><valUSD>600</valUSD><pctVal>60.5</pctVal><assetCat>EC</assetCat><issuerCat>CORP</issuerCat></invstOrSec>
<invstOrSec><name>Taiwan Semiconductor</name><title>ADR</title><cusip>874039100</cusip><pctVal>9.5</pctVal><assetConditional desc="ADR" assetCat="OTHER"/><issuerCat>CORP</issuerCat></invstOrSec>
<invstOrSec><name>United States Treasury</name><title>Bill</title><pctVal>20</pctVal><assetCat>DBT</assetCat><issuerCat>UST</issuerCat></invstOrSec>
<invstOrSec><name>Cash Fund</name><title>Shares</title><pctVal>10</pctVal><assetCat>STIV</assetCat><issuerCat>RF</issuerCat></invstOrSec>
</invstOrSecs></formData></edgarSubmission>"""


def test_a_report_is_read_with_the_kind_of_each_holding():
    facts, rows = report.read_holdings(XML)
    assert facts == {"seriesName": "Test Fund", "repPdDate": "2026-09-30"}
    assert rows["weight"].tolist() == pytest.approx([.605, .095, .2, .1])
    assert rows["kind"].tolist() == ["Stocks", "Stocks", "US Government Bonds", "Other Funds and Cash"] and rows["isin"][0] == "US67066G1040"


def test_one_company_has_one_key_whatever_the_fund_calls_it():
    one = holdings({"name": "FERROVIAL SE", "cusip": "N3168P101", "weight": .1}, {"name": "Alphabet Inc", "cusip": "02079K305", "weight": .2}, {"name": "Alphabet Inc", "cusip": "02079K107", "weight": .1})
    other = holdings({"name": "Ferrovial SE", "cusip": "000000000", "isin": "NL0015001FS8", "weight": .3}, {"name": "ALPHABET INC CL C", "cusip": "N/A", "isin": "US02079K1079", "weight": .1}, {"name": "Alpha Corp", "cusip": "111111111", "weight": .2})
    one, other = report.name_companies([one, other])
    assert one["company"][0] == other["company"][0] and one["company"][1] == one["company"][2] == other["company"][1] != other["company"][2]
    assert report.weights(one).tolist() == pytest.approx([.3, .1])
    assert report.same(report.weights(one), report.weights(other)) == (pytest.approx(.2), 2)


def test_companies_of_the_same_name_stay_apart():
    one, other = "5493001A0000000000" + "11", "5493001B0000000000" + "22"
    tables = report.name_companies([holdings({"name": "First Bancorp", "lei": one, "weight": .1}, {"name": "First Bancorp Inc", "lei": other, "weight": .2}, {"name": "First Bancorp", "lei": one, "cusip": "318672706", "weight": .1}, {"name": "First Bancorp", "cusip": "318672706", "weight": .1})])
    assert report.weights(tables[0]).tolist() == pytest.approx([.3, .2])


def test_wrong_numbers_of_one_fund_join_nobody():
    nvidia, apple, other = "549300S4KLFTLO7GSQ80", "HWUPKR0MPOU8FGXBT394", "5493001A000000000011"
    right = {"name": "NVIDIA CORP", "cusip": "67066G104", "isin": "US67066G1040", "lei": nvidia, "weight": .1}, {"name": "Apple Inc", "cusip": "037833100", "isin": "US0378331005", "lei": apple, "weight": .2}
    wrong = {"name": "Apple Inc", "cusip": "037833100", "lei": nvidia, "weight": .3}, {"name": "NVIDIA CORP", "cusip": "037833100", "isin": "US67066G1040", "weight": .4}, {"name": "Apple", "weight": .05}
    stopgap = [{"name": f"Company {word}", "cusip": "123456789", "weight": .01} for word in ("One", "Two", "Three", "Four", "Five", "Six", "Seven")]
    tables = [holdings(*right), holdings(*right), holdings(*right), holdings(*wrong), holdings(*stopgap, {"name": "Lone", "lei": other, "weight": .1})]
    assert len({key for table in report.name_companies(tables) for key in table["company"]}) < 5, "as it was: chained into one"
    a, *_, b, c = report.name_companies(report.settle(tables))
    assert a["company"].nunique() == 2 and b["company"].tolist() == [a["company"][1], a["company"][0], a["company"][1]] and c["company"].nunique() == 8


def test_what_is_new_and_gone_leaves_out_the_very_small():
    now, before = report.name_companies([
        holdings({"name": "Stays", "weight": .5}, {"name": "Comes", "weight": .02}, {"name": "Tiny", "weight": .0001}),
        holdings({"name": "Stays", "weight": .5}, {"name": "Goes", "weight": .03}),
    ])
    found = report.summary(now, before)
    assert (found["new"], found["newCount"], found["gone"], found["goneCount"]) == (["name comes"], 2, ["name goes"], 1)
    assert report.summary(now)["new"] == []


def test_cost_over_the_years():
    assert report.cost(0) == 0 and round(report.cost(.0018)) == 1370
    money = 10_000.0  # the same one year at a time
    for _ in range(20):
        money *= 1.07 * (1 - .0067)
    assert report.cost(.0067) == pytest.approx(10_000 * 1.07 ** 20 - money)
    assert report.cost(0, .0575) == pytest.approx(.0575 * 10_000 * 1.07 ** 20)


def test_the_newest_fee_counts_after_its_waiver_and_keeps_the_charge_for_buying():
    row = lambda adsh, tag, value, one="C1": {"adsh": adsh, "tag": tag, "value": value, "class": one, "series": "S1"}
    numbers = pd.DataFrame([
        row("a", report.FEE, "0.009"), row("a", report.NET_FEE, "0.004"), row("a", report.CHARGES[0], "0.0575"),
        row("b", report.FEE, "0.008"), row("b", report.FEE, "0.003", "C2"), row("b", report.FEE, "", "C3"),
    ])
    fees = report.newest_fees(numbers, pd.DataFrame({"adsh": ["a", "b"], "cik": ["1", "1"], "filed": ["20260101", "20260601"]}))
    assert fees.loc["C1", ["fee", "charge", "adsh"]].tolist() == [.008, .0575, "b"] and list(fees.index) == ["C1", "C2"]
    assert report.all_funds(fees).to_dict() == {"S1": .003}


@pytest.mark.parametrize("name, tidy", [("NVIDIA CORP", "Nvidia"), ("Taiwan Semiconductor Manufacturing Co. Ltd.", "Taiwan Semiconductor Manufacturing"), ("ASML HOLDING NV", "ASML Holding"), ("AT&T INC", "AT&T"), ("Inc", "Inc")])
def test_names(name, tidy):
    assert report.tidy_name(name) == tidy


def test_the_file_for_the_pages():
    tables = report.name_companies([holdings({"name": "NVIDIA CORP", "cusip": "67066G104", "weight": .6}, {"name": "SAP SE", "weight": .4}), holdings({"name": "Nvidia Corp", "weight": .2}, {"name": "Bond", "kind": "Company Bonds", "weight": .8}), holdings({"name": "Nvidia Corp", "weight": 1.0})])
    names = report.best_names(tables, {"67066G104": "NVDA"}, {"NVDA": "Nvidia"})
    out = report.for_pages({"A": {"series": "S1", "fee": .001}}, {f"S{at}": ({"day": "2026-09-30"}, report.summary(table)) for at, table in enumerate(tables, 1)}, names)
    assert out["companies"] == [["Nvidia", "NVDA"], ["SAP", ""]] and out["compared"] == ["S1", "S3"] and out["series"]["S1"]["same"] == [1, .6], "a fund of bonds isn't compared"
    assert out["series"]["S1"]["held"] == [[0, .6], [1, .4]] and "large" not in out["series"]["S2"]
    assert report.problems(out | {"market": {"funds": 15_000, "median": .0066}}, 1) == []
    out["funds"]["A"]["fee"] = .5
    assert len(report.problems(out | {"market": {"funds": 10, "median": .0066}}, 1)) == 2


def test_only_recent_sets_of_fees_are_read():
    links = [f"https://www.sec.gov/files/x/{name}_rr1.zip" for name in ("2026-11", "2026q3", "2025q3", "2025q2", "2024q4")]
    assert [link[28:-8] for link in fetcher.recent_sets(links, pd.Timestamp("2026-12-30"))] == ["2026-11", "2026q3", "2025q3"]


def test_a_sister_fund_is_no_company():
    assert report.kind_of({"name": "Vanguard Real Estate II Index Fund", "assetCat": "EC", "issuerCat": "CORP"}) == report.FUNDS
    assert report.kind_of({"name": "Trust Financial Corp", "assetCat": "EC", "issuerCat": "CORP"}) == report.STOCKS
