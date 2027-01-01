"""Checks the list of our own mistakes on How It Works. No network needed."""

import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import our_mistakes


def test_the_newest_mistake_comes_first_and_each_says_what_was_wrong_and_what_is_done_now():
    days = [datetime.date.fromisoformat(one.day) for one in our_mistakes.MISTAKES]
    assert days == sorted(days, reverse=True)
    assert all(one.title and one.wrong.endswith(".") and one.now.endswith(".") and set(one.countries) <= {"us", "in"} for one in our_mistakes.MISTAKES)
    assert our_mistakes.of("us") and our_mistakes.of("in")
