import pytest

import new_chiefs

HEAD = "Departure of Directors or Certain Officers; Election of Directors; Appointment of Certain Officers; Compensatory Arrangements of Certain Officers. (b) "


@pytest.mark.parametrize("text", [  # in the ways that filings of November and December 2026 say it
    "On December 1, 2026, the Board of Directors of Nike, Inc. accepted the resignation of Jane Doe, as Nike’s President, Chief Executive Officer and member of the Board, effective immediately.",
    "On December 1, 2026, Jane D. Doe III notified the Board of Nike, Inc. (the “Company”) of her decision to resign as a member of the Board and as Chief Executive Officer and President of the Company.",
    "On December 2, 2026, Nike, Inc. announced that Jane Doe ceased serving as the Company’s President and Chief Executive Officer effective as of December 1, 2026.",
    "On December 2, 2026, the Board elected John Roe as President and Chief Operating Officer of Nike, effective January 1, 2027, and as President and Chief Executive Officer, effective as of February 10, 2027.",
    "On December 1, 2026, Nike, Inc. announced that John Roe will become the Chief Executive Officer and President of the Company, to succeed Jane Doe.",
    "On December 1, 2026, the Board appointed John Roe, who currently serves as President and Chief Operating Officer, as Chief Executive Officer & President.",
    "The Board has elected John D. Roe, age 56, as chief executive officer (CEO) effective March 1, 2027. Jane Doe, currently CEO, will retire from Nike on that day.",
    "On December 2, 2026, the Board appointed: •Jane Doe, the Company’s current Chairman and Chief Executive Officer, to the position of Executive Chairman (“Executive Chairman”), effective January 1, 2027; and •John Roe, the Company’s current President, to the positions of President and Chief Executive Officer of the Company.",
])
def test_a_change_of_the_companys_own_chief_is_found(text):
    assert new_chiefs.sentence(HEAD + text, "Nike", "2026-12-04")


@pytest.mark.parametrize("text", [
    "On December 1, 2026, Joan Poe, Executive Vice President, Special Advisor to the Chief Executive Officer, notified Nike, Inc. of her intention to retire.",
    "In connection with this appointment, Jane Doe will resign as Nike’s President, effective January 1, 2027, and will remain as Chief Executive Officer and Chair of the Board.",
    "On December 1, 2026, the Board elected Jane Doe, Chief Executive Officer of the Company, as Chairman of the Board effective upon Mr. Poe’s retirement.",
    "On December 1, 2026, the Board appointed Joan Poe, President and Chief Executive Officer of Small Tools Corporation, to serve as an independent director.",
    "On December 1, 2026, the Board appointed Joan Poe as Chief Financial Officer. She served as Chief Executive Officer of Small Tools before.",
    "On December 1, 2026, Jane Doe, Executive Vice President and Chief Executive Officer, Shoes, announced that she will retire.",
    "On December 1, 2026, Jane Doe, the CEO Americas of the Company, notified the Board that she will resign.",
    "He served as Vice Chairman of the Board until his retirement in 2023 and as President and Chief Executive Officer of the Company before.",
    "As previously announced, on December 1, 2026, the Board appointed John Roe to serve as President and Chief Executive Officer.",
    "On October 8, 2026, Nike, Inc. announced that the Board had elected John Roe as Chief Executive Officer.",
    "In connection with his appointment as Chief Executive Officer, on December 1, 2026, the Committee approved a grant of 310,000 shares to Mr. Roe.",
    "On December 1, 2026, the Board appointed Joan Poe to serve as Interim Chief Executive Officer during Ms. Doe’s absence.",
])
def test_what_only_names_a_chief_is_left_out(text):
    assert new_chiefs.sentence(HEAD + text, "Nike", "2026-12-04") is None


def test_the_sentence_stays_word_for_word():
    text = "On December 1, 2026, the Board (i) elected Jane D. Doe as Chair; and (ii) appointed John A. Roe as Chief Executive Officer of the Company."
    assert new_chiefs.sentence(HEAD + text + " More about it.", "Nike", "2026-12-04") == text
