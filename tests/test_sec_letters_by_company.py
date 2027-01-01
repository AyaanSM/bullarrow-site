import pandas as pd

import sec_letters as rules
import sec_letters_view as view

START = "United States\nJune 2, 2025\n\nRe: Any Corp\nForm 10-K for the year ended December 31, 2024\nFile No. 1\n\nDear Ann Other:\nWe have limited our review of your filing to the matters below.\n"
LETTER = START + """Critical Accounting Estimates, page 30
1. We note that you tested goodwill. Please tell us how you tested it, with the
Ann Other
Any Corp
June 2, 2025
Page 2
value of each unit.
Non-GAAP Financial Measures, page 40
2. Please show net income first.
We remind you that the company is responsible for its disclosures.
Sincerely,
Division of Corporation Finance"""


def test_questions_come_without_headings_and_page_tops():
    assert rules.questions(LETTER) == [("writedown", "We note that you tested goodwill. Please tell us how you tested it, with the value of each unit."), ("measures", "Please show net income first.")]


def test_a_question_without_a_number():
    assert rules.questions(START + "Please respond to this letter within ten business days.\nTaxes, page 9\nWe see a low income tax rate. Please explain why it is so low.\nSincerely,\nX") == [("taxes", "We see a low income tax rate. Please explain why it is so low.")]


def test_only_letters_about_reports_count():
    assert rules.kind(LETTER) == "asked"
    assert rules.kind(START + "We have completed our review of your filing.") == "done"
    assert rules.kind(LETTER.replace("Form 10-K for the year ended December 31, 2024", "Registration Statement on Form S-1")) is None


def test_a_long_question_keeps_what_the_sec_wants_to_know():
    text = "We note that " + "sales of your products grew " * 9 + "a lot. This matters. Please tell us why."
    assert rules.short(text).endswith("… Please tell us why.") and rules.short("Please tell us why.") == "Please tell us why."


def test_letters_far_apart_are_two_reviews():
    day = pd.Timestamp
    found = rules.reviews([(day("2020-01-01"), "asked"), (day("2020-03-01"), "done"), (day("2022-01-01"), "asked"), (day("2024-01-01"), "done")])
    assert found == [[(day("2022-01-01"), "asked")], [(day("2020-01-01"), "asked"), (day("2020-03-01"), "done")]]


def test_words_on_the_page():
    review = {"first": "2024-04-10", "last": "2024-04-10", "done": "", "letters": 1, "questions": 1, "topics": ["writedown"]}
    assert view.headline("GoPro", review) == "In 2024, the SEC asked GoPro one question on its reports, about whether assets had lost value."
    assert view.link("edgar/data/1500435/0000000000-24-003888.txt") == "https://www.sec.gov/Archives/edgar/data/1500435/000000000024003888/0000000000-24-003888-index.htm"
    assert [one[0] for one in view.in_order([("", "a"), ("taxes", "b"), ("taxes", "c"), ("cash", "d")])] == ["taxes", "cash", "", "taxes"]
