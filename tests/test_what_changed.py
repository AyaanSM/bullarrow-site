import pandas as pd
import pytest

import answers

TODAY = pd.Timestamp("2026-12-27")
ROW = pd.Series({"sector": "Technology", "country": "United States"})
ENDS = ["2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]
COLUMNS = pd.read_parquet("data/statements.parquet").columns


def quarters(sales, **more):
    table = pd.DataFrame({"kind": "quarter", "periodEnd": ENDS, "revenue": [float(one) for one in sales], **more})
    return table.reindex(columns=COLUMNS)


@pytest.mark.parametrize("then, now, words", [
    ((100, 100), (110, 120), "Sales grew faster."), ((100, 100), (120, 110), "Sales grew more slowly."), ((100, 100), (110, 111), "Sales grew at about the same pace."),
    ((100, 100), (110, 95), "Sales began to shrink."), ((100, 100), (90, 105), "Sales are growing again."), ((100, 100), (95, 90), "Sales shrank faster."),
    ((100, 100), (110, 100), "Sales stopped growing."), ((100, 100), (206, 203), "Sales grew at about the same pace."),
])
def test_growth_is_set_beside_the_quarter_before(then, now, words):
    assert answers.what_changed(ROW, quarters([*then, 100, 100, *now]), TODAY).short == words


def test_figures_are_the_reports_own():
    one = answers.what_changed(ROW, quarters([100, 100, 100, 100, 110, 120], netIncome=[1, 1, 1, 1, 10, -20], buybacks=[0, 0, 0, 0, 0, 30]), TODAY)
    assert "up 20% on a year before" in one.text and "up 10%" in one.text
    assert "<td>$120M</td><td>$110M</td>" in one.proof and "<td>-$20M</td><td>$10M</td>" in one.proof and "<td>$30M</td><td>none</td>" in one.proof


def test_old_or_missing_quarters_give_no_answer():
    assert answers.what_changed(ROW, quarters([100] * 6), pd.Timestamp("2027-06-01")) is None
    assert answers.what_changed(ROW, quarters([100] * 6).drop(index=0), TODAY) is None
    assert answers.what_changed(ROW, quarters([100] * 6).assign(periodEnd=[*ENDS[:4], "2026-03-01", ENDS[5]]), TODAY) is None


def test_only_news_after_the_report_before_is_told():
    reports = pd.DataFrame({"kind": "quarterly", "period": ["2026-06-30", "2026-09-30"], "filed": ["2026-08-01", "2026-11-01"], "url": "x"})
    filings = pd.DataFrame({"filed": ["2026-07-15", "2026-08-20", "2026-09-10", "2026-11-01"], "topic": ["New Debt", "Leadership Change", "Change of Auditor", "Quarterly Report"], "serious": [False, False, True, False], "url": "https://www.sec.gov/x"})
    assert [topic for _, topic, _ in answers.told_since(filings, reports, pd.Timestamp("2026-06-30"))] == ["Change of Auditor", "Leadership Change"]
    assert answers.told_since(filings, None, pd.Timestamp("2026-06-30")) == []
