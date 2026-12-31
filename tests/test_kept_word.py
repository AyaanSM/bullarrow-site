import pandas as pd

import answers

TODAY = pd.Timestamp("2026-12-27")


def told(results, low=100e6, high=110e6):
    ends = pd.to_datetime([f"{2025 - at}-12-31" for at in range(len(results))][::-1])
    table = pd.DataFrame({"end": ends.astype(str), "low": low, "high": high, "result": [one * 1e6 for one in results], "link": "https://www.sec.gov/x"})
    return answers.kept_word(None, "Example", table, TODAY)


def test_years_above_and_within_count_as_kept():
    one = told([99, 105, 120, 110])
    assert one.short == "In three of four years."
    assert one.proof.count("below") == 2 and one.proof.count(">above<") == 1 and one.proof.count(">within<") == 2  # below names its color too


def test_a_single_number_counts_as_met_within_a_hundredth():
    assert told([99.5, 98, 100, 101.5], low=100e6, high=100e6).short == "In three of four years."


def test_few_or_old_forecasts_give_no_answer():
    assert told([105, 105, 105]) is None
    assert answers.kept_word(None, "Example", None, TODAY) is None


def test_missing_years_are_said():
    table = pd.DataFrame({"end": ["2020-12-31", "2021-12-31", "2024-12-31", "2025-12-31"], "low": 1e9, "high": 1.02e9, "result": 1.01e9, "link": "x"})
    one = answers.kept_word(None, "Example", table, TODAY)
    assert "left out" in one.source and "$1B to $1.02B" in one.proof


def test_round_forecasts_are_short():
    assert [answers._said(one) for one in (41.4e9, 41e9, 10e9, 2.55e9, 740e6)] == ["$41.4B", "$41B", "$10B", "$2.55B", "$740M"]
