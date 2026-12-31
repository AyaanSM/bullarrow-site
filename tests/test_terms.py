"""Checks that the disclaimer reaches every page of both sites, and says what it has to."""

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import settings
import terms_view


def test_the_line_and_the_notice_say_the_main_things():
    for text in (terms_view.LINE, terms_view.NOTICE):
        assert "not investment advice" in text and "You can lose money" in text


def test_the_page_names_both_regulators_and_leaves_what_no_law_lets_us_exclude():
    text = " ".join(text for _, _, text in terms_view.SECTIONS)
    for words in ("(SEC)", "(SEBI)", "As far as the law allows", "fraud"):
        assert words in text


def test_the_notice_asks_again_after_a_new_version():
    dt.date.fromisoformat(terms_view.VERSION)
    assert f'data-version="{terms_view.VERSION}" hidden' in terms_view.notice_html()
    assert "notice.dataset.version" in (ROOT / "visitor_tools/agree.js").read_text()


def test_a_phone_gets_the_same_warnings_in_fewer_words():
    short = terms_view.NOTICE_ON_PHONES
    assert "not investment advice" in short.lower() and "You can lose money" in short and len(short) < len(terms_view.NOTICE) / 2
    assert terms_view.notice_html().count("data-agree") == 1 and short in terms_view.notice_html()


def test_every_page_has_the_line_and_the_notice():
    draw_page = (ROOT / "app.py").read_text().split("def draw_page(", 1)[1].split("\ndef ", 1)[0]
    assert "\n        terms_view.draw_line(PAGES)" in draw_page and "\n    terms_view.draw_notice(COLORS)" in draw_page
    assert terms_view.TITLE not in settings.ACCOUNT_PAGES


def test_twelve_data_is_named_once_its_prices_are_on(monkeypatch):
    for name in ("PRICES_FROM", "HISTORY_FROM"):
        monkeypatch.delenv(name, raising=False)
    assert terms_view.prices_line() == ""
    monkeypatch.setenv("HISTORY_FROM", "twelve")
    assert 'Data provided by <a href="https://twelvedata.com"' in terms_view.prices_line()
