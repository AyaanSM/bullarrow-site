"""The one-page reports: what they say, what they leave out, and that the parts of the browser's script fit together."""

import html
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import one_page_report as report
import portfolio_health as health
import settings
import visitor_tools
import what_next_view

TODAY = pd.Timestamp("2026-12-27")


def words(sheet):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sheet)))


def portfolio(names=None, **changes):
    table = pd.DataFrame({"value": [7531.0, 2469.0], "shares": [123.0, 45.0], "cost": [6111.0, 2222.0]}, index=["AAPL", "MYFUND"])
    parts = {
        "table": table, "names": names or {"AAPL": "Apple Inc.", "MYFUND": "My Fund"},
        "facts": [health.Fact("2 holdings act like 1.4", "That is how much real variety you have.", (), (1, 2))],
        "found": [health.Finding("warning", ("AAPL",), "1 Warning Sign", "Inventory grew 30%.", "")],
        "notes": ["Your custom holdings aren't in the risk figures."], "sectors": pd.Series({"Information Technology": .75, "Not Known": .2499, "Energy": .0001}), "coming": pd.DataFrame({"day": [TODAY], "ticker": ["AAPL"], "text": ["Expected results"]}),
        "paid": pd.DataFrame({"income": [87.65]}), "companies": [], "example": False, "today": TODAY, "prices_from": "Prices from 2:15 PM New York time, 3 minutes ago.", **changes,
    }
    return report.portfolio_sheet(**parts)


def test_a_portfolio_shows_shares_and_none_of_the_amounts():
    sheet = portfolio()
    said = words(sheet)
    assert "75.3%" in said and "24.7%" in said and "Dividends are 0.9% a year" in said
    for amount in ("7,531", "7531", "2,469", "2469", "10,000", "10000", "123", "6,111", "6111", "2222", "87.65", "$"):
        assert amount not in re.sub(r'd="[^"]*"', "", sheet)
    assert "The owner's custom holdings aren't in the risk figures." in said and "Energy" not in said and "0.0%" not in said
    assert "you" not in re.findall(r"\w+", said.split("Warnings: SEC")[0].lower())  # others read it


def test_a_time_that_soon_is_wrong_is_left_out():
    assert "Prices from 2:15 PM New York time." in words(portfolio())
    assert report._lasting("Prices from 9:31 AM New York time, just now. The next update is late.") == "Prices from 9:31 AM New York time. The next update is late."
    assert report._lasting("Closing prices from Thursday, December 24.") == "Closing prices from Thursday, December 24."


def test_a_name_typed_by_a_visitor_stays_text():
    sheet = portfolio({"AAPL": "Apple", "MYFUND": '<img src=x onerror="alert(1)">'})
    assert "<img" not in sheet and "&lt;img" in sheet


def test_only_the_known_square_code_is_kept():
    pytest.importorskip("segno")
    assert report.PORTFOLIO_CODE == report.square_code(visitor_tools.public("portfolio"))


def test_a_square_code_of_a_stock_can_be_read():
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    size, path = report.square_code("https://bullarrow.com/stock/BRK-B").split(" ", 1)
    picture = numpy.full(((int(size) + 8) * 8,) * 2, 255, numpy.uint8)
    for x, y, end, down in re.findall(r"M(\d+) (\d+)H(\d+)V(\d+)", path):
        picture[(int(y) + 4) * 8:(int(down) + 4) * 8, (int(x) + 4) * 8:(int(end) + 4) * 8] = 0
    assert cv2.QRCodeDetector().detectAndDecode(picture)[0] == "https://bullarrow.com/stock/BRK-B"


def periods(sales, profit):
    ends = [f"{2021 + at}-12-31" for at in range(len(sales))]
    return pd.DataFrame({"periodEnd": ends, "periodType": "year", "revenue": sales, "netIncome": profit})


def test_bars_have_a_figure_for_each_year_that_is_known(monkeypatch):
    monkeypatch.setattr(report.tables, "pick", lambda table, kind: table if kind == report.YEAR else table.iloc[:0])
    table = periods([1500.0, None, 2500.0], [-120.0, 40.0, -.4])
    said = words(report._bars("Sales", table, "revenue"))
    assert "Billions of dollars, years to December" in said and "1.5 2021" in said and "2.5 2023" in said and "2022" not in said
    loss = report._bars("Net Profit", table, "netIncome")
    assert "−120" in words(loss) and "−0 " not in words(loss) and loss.count('class="loss"') + loss.count("class=loss") == 2
    assert not report._bars("Sales", table.head(1), "revenue")


def test_nothing_is_said_where_nothing_could_be_checked(monkeypatch):
    monkeypatch.setattr(report.forensic_view, "stock_flags", lambda ticker: (None, pd.DataFrame()))
    said = words(report._warnings("NEW", pd.Series(dtype=object), None))
    assert "Not checked" in said and "None of" not in said
    monkeypatch.setattr(what_next_view, "after_own", lambda ticker: (False, []))
    assert report._what_next(["NEW"]) == ""


def test_what_followed_is_no_forecast(monkeypatch):
    monkeypatch.setattr(what_next_view, "after_own", lambda ticker: (True, [("Job Cuts or Closures", "Oct 1, 2026", "4 went bankrupt.", "")]))
    said = words(report._what_next(["NKE"], {}))
    assert "NKE: Job Cuts" in said and "not what these will do" in said and "bullarrow.com/what-happens-next" in said and "$5 billion" in said


def test_yahoo_figures_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(settings, "REPORT_MARKET_DATA", False)
    said = words(portfolio(found=[health.Finding("forecast", ("AAPL",), "Forecasts Cut", "Analysts expect less.", "")]))
    assert "Yahoo" not in said and "Analysts" not in said and "Dividends" not in said
    assert report._expects(None, None, None) == ""
    sides = [SimpleNamespace(who=who, did="Quiet", way=0, text="") for who in ("Insiders", "Analysts", "Short Sellers")]
    assert "Insiders" in report._sides(sides) and "Analysts" not in report._sides(sides) and "Short" not in report._sides(sides)


def test_the_report_says_that_it_is_no_advice():
    assert "Information, not investment advice." in words(portfolio()) and "not a registered investment adviser" in words(portfolio())


def test_the_script_is_whole():
    assert "REPORT_CSS" not in visitor_tools.REPORT and "LOGO_PATHS" not in visitor_tools.REPORT and "</script" not in visitor_tools.REPORT
    used = set(re.findall(r"rp-[a-z]+", (ROOT / "one_page_report.py").read_text())) - {"rp-open"}
    known = set(re.findall(r"\.(rp-[a-z]+)", (ROOT / "visitor_tools" / "report.css").read_text()))
    assert used <= known


def test_every_weight_of_the_pdf_has_its_letters():
    fonts = json.loads((ROOT / "static" / "report" / "inter.json").read_text())
    assert set(fonts) == {"400", "500", "600", "700"}
    for font in fonts.values():
        assert len(font["widths"]) == 224 and font["widths"][ord("0") - 32] > 0 and font["file"]


def test_a_sheet_names_no_colors(monkeypatch):
    """The fast site swaps every color of a page for one that also has a dark form, and paper stays white."""
    closes = pd.Series([1.0 + at % 7 for at in range(100)])
    assert not re.search(r"#[0-9a-f]{3,8}\b|(fill|stroke)=", report._line(closes) + re.sub(r"&#\w+;", "", portfolio()))


# ---------------------------------------------------------------- India


@pytest.fixture
def in_india(monkeypatch):
    monkeypatch.setattr(report.country_choice, "current", lambda: report.countries.INDIA)


def test_an_indian_report_is_in_crores_and_names_no_american_source(monkeypatch, in_india):
    monkeypatch.setattr(report.tables, "pick", lambda table, kind: table if kind == report.YEAR else table.iloc[:0])
    monkeypatch.setattr(report.forensic_view, "stock_flags", lambda ticker: (pd.Series({"status": "ok", "checksRun": "cash_gap", "periodEnd": "2026-03-31"}), pd.DataFrame({"flag": []})))
    monkeypatch.setattr(report.data, "load", lambda name: {})
    row = pd.Series({"company": "Titan Company", "sector": "Consumer Discretionary", "exchange": "NSE", "yearLow": 2900.0, "yearHigh": 4100.0, "return1y": .1})
    sheet = report.stock_sheet("TITAN.NS", row, periods([2167300.0, 2553240.0], [32000.0, -4000.0]), [], [], None, (123456.0, .01, "Closing prices from Thursday, December 24."), TODAY, None)
    said = words(sheet)
    assert "NSE: TITAN " in said and "₹1,23,456.00" in said and "Crores of rupees" in said and "2,55,324" in said and "−400" in said
    assert "yearly reports through March 31, 2026" in said and "SEBI" in said
    assert not re.search(r"\$|\bSEC\b|dollars|\.NS\b(?!/)", said.split("Newest figures")[0]) and "bullarrow.com/in/stock/TITAN.NS" in sheet


def test_the_pdf_has_the_rupee_sign():
    fonts = json.loads((ROOT / "static" / "report" / "inter.json").read_text())
    assert fonts["400"]["widths"][164 - 32] == 542 and "'₹' ? 164" in visitor_tools.REPORT
