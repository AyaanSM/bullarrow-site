import pandas as pd

import fetch_backtest_data as fetch
import point_in_time as pit


def _table(*rows):
    table = pd.DataFrame(rows, columns=pit.COLUMNS)
    return table.assign(**{name: pd.to_datetime(table[name]) for name in ("start", "end", "filed")})


OLD = ("NetIncomeLoss", "2026-01-01", "2026-03-31", "2026-05-01", 5.0)
NEW = ("NetIncomeLoss", "2026-07-01", "2026-09-30", "2026-10-30", 7.0)


def test_figures_of_a_late_report_are_there_for_a_run_that_cannot_open_it(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "LATE_FILE", tmp_path / "late.csv.gz")
    monkeypatch.setattr(fetch, "_found", {})
    fetch._late.cache_clear()
    try:
        assert len(fetch.with_late(1, _table(OLD), _table(OLD, NEW))) == 2  # a run that could open it
        assert fetch._found[1]["val"].tolist() == [7.0]
        fetch._found[1].to_csv(fetch.LATE_FILE, index=False)
        fetch._late.cache_clear()
        assert fetch.with_late(1, _table(OLD), _table(OLD))["val"].tolist() == [5.0, 7.0]  # one that couldn't
        fetch._found.clear()
        assert len(fetch.with_late(1, _table(OLD, NEW), _table(OLD, NEW))) == 2 and not fetch._found  # the SEC has it now
        assert len(fetch.with_late(2, _table(OLD), _table(OLD))) == 1
    finally:
        fetch._late.cache_clear()
