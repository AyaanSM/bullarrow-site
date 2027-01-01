"""The one-page report of a company with filed figures: what stands first, what is left out, and that it never advises."""

import html
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import company_risk as risk
import company_sheet as sheet
import filed_history as history
from test_company_years import ENDS, bars, filed

TODAY = pd.Timestamp("2026-06-30")
RATES = {group: type("Rate", (), {"rate": rate})() for group, rate in enumerate((.004, .03, .09, .19))}


def words(text):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)))


@pytest.fixture
def made(monkeypatch):
    """made(figures, row, record) gives the sheet of an invented company."""
    def make(figures=None, row=None, record=None, prices=30.0, paid=None, words_of="", flags=None):
        table = filed(**(figures or {}))
        for name, value in {"filed_history": lambda ticker: table, "filed_tickers": lambda: {"ACME"}, "load_bars": lambda ticker: bars(prices), "load_payouts": lambda ticker: paid, "load_splits": lambda ticker: pd.Series(dtype=float),
                            "estimates_of": lambda ticker: None, "about_company": lambda ticker: None, "own_words": lambda ticker: words_of, "past_owners": lambda ticker: (None, None)}.items():
            monkeypatch.setattr(sheet.data, name, value)
        monkeypatch.setattr(sheet.company_risk_view, "load", lambda: (RATES, None, {"ACME": record} if record else {}, "2026-06-30"))
        monkeypatch.setattr(sheet.forensic_view, "stock_flags", lambda ticker: flags or (None, pd.DataFrame()))
        monkeypatch.setattr(sheet.case_view, "counted", lambda: None)
        monkeypatch.setattr(sheet.case_view, "_of_stock", lambda path, ticker: None)
        monkeypatch.setattr(sheet.case_view, "answers_of", lambda *_: [])
        monkeypatch.setattr(sheet.case_view, "missing", lambda *_: "No sum can check that.")
        monkeypatch.setattr(sheet.basket_view, "odds", lambda: None)
        monkeypatch.setattr(sheet, "_forecast", lambda ticker: None)
        about = pd.Series({"company": "Acme Tools, Inc.", "sector": "Industrials", "industry": "Tools & Accessories", "exchange": "NYSE", "city": "Akron", "state": "OH", "price": 30.0, "marketCap": 3000.0, "trailingPE": 20.0, "trailingEps": 1.5, "employees": 90.0, **(row or {})}, name="ACME")
        periods = pd.DataFrame({"periodEnd": [], "periodType": [], "revenue": [], "netIncome": []})
        return sheet.body("ACME", about, periods, [], None, (30.0, 0, ""), TODAY, None)
    return make


def test_a_usual_company_starts_with_what_buyers_pay_for_its_profit(made):
    body, sources = made()
    said = words(body)
    assert "Is Acme Tools expensive? Buyers pay $20 for $1 of yearly profit, about the usual since 2020." in said and "doesn’t say what the price will do next" in said
    assert "Acme Tools is based in Akron, OH. Its industry is tools and accessories. It has 90 employees." in said
    assert "Return on Equity 30% 30%" in said and "SEC" in sources and "Wikipedia" not in sources
    assert not re.search(r"\bnan\b|\binf\b|\bNone\b(?! Dividend)", said)
    assert not re.search(r"\b(should|recommend|target price|undervalued|overvalued|strong buy|bargain)\b", said, re.I)


def test_a_loss_stands_first_and_has_no_price_for_profit(made):
    said = words(made({"netIncome": -50.0, "eps": -.5, "operatingIncome": -40.0}, {"trailingPE": np.nan, "trailingEps": -.5})[0])
    assert "Is Acme Tools making money? No. It lost $50 in the 12 months to December 2025. It lost money in each of its last 6 fiscal years." in said
    assert "Loss P/E" in said and "P/E, Year End loss loss" in said and "Buyers pay" not in said


def test_the_gravest_warning_comes_before_everything_else(made):
    event = ("2026-03-02", next(sign for sign in risk.HARDEST if sign == "debt"), "")
    record = {"events": [event], "years": [], "checked": True, "cash": [("2025-12-31", -5.0)], "lender": False, "due": None}
    said = words(made({"netIncome": -50.0, "eps": -.5}, record=record)[0])
    assert "Can Acme Tools get through this?" in said and "19 went bankrupt within two years and 81 did not" in said
    assert "It broke the terms of its debt, by its SEC filing of March 2, 2026." in said


def test_an_unusual_year_is_told(made):
    said = words(made({"netIncome": np.array([150.0] * 5 + [450.0]), "eps": np.array([1.5] * 5 + [4.5])}, {"trailingPE": 30 / 4.5})[0])
    assert "Is Acme Tools cheap?" in said and "3.0 times that of a usual year lately" in said and "whether this profit can last" in said


def test_a_blank_is_never_a_zero(made):
    said = words(made({"debt": np.array([np.nan, 3e8, 3e8, 3e8, 3e8, 0.0]), "inventory": np.nan})[0])
    assert "Borrowings – 300 300 300 300 none" in said and "A dash means that we have no figure." in said


def test_figures_for_one_share_are_left_out_where_the_reports_count_other_shares(made):
    said = words(made(row={"marketCap": 30000.0})[0])
    assert "Shares, Millions" not in said and "Profit per share" not in said and "Free Cash Flow" not in said and "Share Price, Year End" in said


def test_a_concern_is_never_left_out_for_something_good():
    found = [("bad", "1"), ("look", "2"), ("look", "3"), ("look", "4"), ("good", "5")]
    assert words(sheet._good_to_know(found)) == " Good to Know 1 2 3 4 "
    assert words(sheet._good_to_know(found[2:])) == " Good to Know 3 4 5 "


def test_the_words_of_a_company_are_called_its_own(made):
    said = words(made(words_of="We are a leading maker of hand tools for plumbers.")[0])
    assert "In its own words: We are a leading maker of hand tools for plumbers." in said and "is based in" not in said


def test_old_or_missing_reports_leave_the_older_report(made, monkeypatch):
    assert made({}) is not None
    monkeypatch.setattr(sheet.data, "filed_tickers", lambda: set())
    assert sheet.body("ACME", pd.Series(dtype=object), None, [], None, None, TODAY, None) is None


def test_all_looks_are_known_and_no_color_is_named(made):
    text = (ROOT / "company_sheet.py").read_text()
    known = set(re.findall(r"\.(rp-[a-z]+)", (ROOT / "visitor_tools" / "report.css").read_text()))
    assert set(re.findall(r"rp-[a-z]+", text)) <= known
    assert not re.search(r"#[0-9a-f]{3,8}\b|(fill|stroke)=", re.sub(r"&#\w+;", "", made()[0]))
    drawn = set(re.findall(r"<(\w+)", " ".join(re.findall(r"<svg.*?</svg>", made()[0])))) - {"svg"}
    assert drawn == {"path"}  # all that visitor_tools/report.js can put into a PDF


def test_a_long_rise_does_not_hide_a_recent_fall():
    ends = pd.date_range("2010-12-31", periods=16, freq="YE")
    rows = pd.DataFrame({"end": ends, "sales": [*np.linspace(100, 200, 11), 190, 180, 170, 160, 150], "eps": -1.0, "netIncome": [5.0] * 10 + [-3.0] * 5 + [2.0], "same": True, "away": 1.0})
    title, text = sheet._growing("Acme", rows)
    assert ", but shrank" in title and "over the last 5." in title
    assert "5 of its last 8 fiscal years, though not in the newest" in text
