"""Checks past prices of Twelve Data without asking them for anything."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fetch_bars
import fetch_data
import share_mergers
import twelve_history as history

DAYS = pd.bdate_range("2026-01-05", periods=60)


def pay(plain, splits, paid):
    """Prices as they were paid, in today's shares, and with what was paid. splits and paid are {day number: value}, paid in the shares of its day."""
    plain = pd.Series(plain, index=DAYS[:len(plain)], dtype=float)
    shares = pd.Series(1.0, index=plain.index)
    for day, ratio in splits.items():
        shares.iloc[:day] *= ratio
    split = plain / shares
    whole = split.copy()
    for day, amount in paid.items():
        whole.iloc[:day] /= 1 + amount / shares.iloc[day] / split.iloc[day - 1]
    return {"none": plain, "splits": split, "all": whole}


@pytest.fixture
def twelve(monkeypatch):
    """Twelve Data with two stocks. AAA split four for one and paid a dollar before that and 50 cents after it."""
    for name, value in {"HISTORY_FROM": "twelve", "TWELVE_DATA_KEY": "key", "PRIVATE_FILES": "bucket", "PUBLIC_FILES": "off", "REPOSITORY_PRIVATE": "true", "TWELVE_CREDITS": "1597"}.items():
        monkeypatch.setenv(name, value)
    wave = 1 + np.sin(np.arange(60)) / 50
    stocks = {"AAA": pay(np.where(np.arange(60) < 30, 400, 100) * wave, {30: 4}, {10: 1.0, 40: 0.5}), "BRK-B": pay(500 * wave, {}, {})}
    asked = []

    def ask(tickers, interval, adjust, outputsize, start_date="1900-01-01", end_date="2100-01-01", **_):
        asked.append((tuple(tickers), interval, adjust, end_date))
        found = {}
        for ticker in tickers:
            if ticker in stocks:
                closes = stocks[ticker][adjust][start_date:end_date].iloc[-outputsize:].round(8)
                found[ticker] = [{"datetime": f"{day:%Y-%m-%d}", "open": str(value), "high": str(value), "low": str(value), "close": str(value), "volume": "1000"} for day, value in closes.items()]
        return found

    monkeypatch.setattr(history, "ask", ask)
    monkeypatch.setattr(history, "_known_splits", lambda: pd.DataFrame({"ticker": [], "date": pd.to_datetime([]), "ratio": []}))
    monkeypatch.setattr(history.yf, "download", lambda tickers, **_: asked.append(("yahoo", tuple(tickers))))
    history.asked, history.stocks = asked, stocks
    return history


def test_without_the_switch_yahoo_is_asked_as_before(monkeypatch):
    monkeypatch.delenv("HISTORY_FROM", raising=False)
    monkeypatch.setattr(history.yf, "download", lambda tickers, **options: (tickers, options))
    assert history.download(["AAA"], period="1y", auto_adjust=True) == (["AAA"], {"period": "1y", "auto_adjust": True, "group_by": "column"})


@pytest.mark.parametrize("name, value", [("TWELVE_DATA_KEY", ""), ("PRIVATE_FILES", ""), ("PUBLIC_FILES", ""), ("REPOSITORY_PRIVATE", "false")])
def test_it_refuses_to_run_where_anybody_could_download_the_prices(twelve, monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError):
        twelve.download(["AAA"], period="1y")


def test_splits_and_payments_are_worked_out_from_the_prices(twelve):
    table = twelve.download(["AAA", "BRK-B"], start="2026-01-01", interval="1d", auto_adjust=False, actions=True)
    splits, paid = table["Stock Splits"], table["Dividends"]
    assert splits["AAA"][splits["AAA"] > 0].to_dict() == {DAYS[30]: 4.0} and not splits["BRK-B"].any()
    assert paid["AAA"][paid["AAA"] > 0].round(4).to_dict() == {DAYS[10]: 0.25, DAYS[40]: 0.5} and not paid["BRK-B"].any()


@pytest.mark.parametrize("day", [1, 57, 58, 59])
def test_a_split_near_either_end_is_found(day):
    made = pay(np.where(np.arange(60) < day, 5.0, 50.0), {day: 0.1}, {})
    assert history.splits_of(made["none"], made["splits"]).to_dict() == {DAYS[day]: 0.1}


def test_a_split_that_they_miss_is_put_right(twelve, monkeypatch):
    price = np.where(np.arange(60) < 30, 1.0, 20.0) * (1 + np.sin(np.arange(60)) / 50)
    twelve.stocks["AAA"] = {adjust: pd.Series(price, index=DAYS) for adjust in ("none", "splits", "all")}
    monkeypatch.setattr(history, "_known_splits", lambda: pd.DataFrame({"ticker": ["AAA"], "date": [DAYS[30]], "ratio": [1 / 20]}))
    table, steps = share_mergers.mend(twelve.download(["AAA"], start="2026-01-01", interval="1d", auto_adjust=False, actions=True))
    assert steps["ratio"].tolist() == [1 / 20] and table["Close"]["AAA"].between(19, 21).all()


def test_the_files_get_the_same_from_both(twelve):
    closes = fetch_data.download_closes(["AAA", "BRK-B"], start="2026-01-01")
    split = twelve.stocks["AAA"]["splits"]
    assert np.allclose(closes["AAA"].iloc[[0, -1]], [split.iloc[0] * (1 - .25 / split.iloc[9]) * (1 - .5 / split.iloc[39]), split.iloc[-1]]) and list(closes) == ["AAA", "BRK-B"]
    assert np.allclose(fetch_data.download_closes(["AAA"], dividends=False, start="2026-01-01")["AAA"], twelve.stocks["AAA"]["splits"])
    bars = fetch_bars.fetch_batch(["AAA", "BRK-B"], fetch_bars.DAILY)
    assert len(bars) == 120 and fetch_bars.payouts_of(bars)["paid"].round(4).tolist() == [0.25, 0.5]


def test_older_bars_are_asked_for_until_none_are_left(twelve, monkeypatch):
    monkeypatch.setattr(history, "MOST", 25)
    assert len(twelve.bars(["AAA", "BRK-B"], "1d", "splits")["AAA"]) == 60
    assert [one[0] for one in twelve.asked] == [("AAA", "BRK-B")] * 3
    twelve.asked.clear()
    assert len(twelve.bars(["AAA"], "1d", "splits", DAYS[40])["AAA"]) == 20 and len(twelve.asked) == 1


def test_what_they_do_not_have_comes_from_yahoo(twelve, capsys):
    table = twelve.download(["AAA", "^GSPC", "BTC-USD", "GONE"], period="max", interval="1d", auto_adjust=True)
    assert set(table["Close"]) == {"AAA"} and ("yahoo", ("^GSPC", "BTC-USD", "GONE")) in twelve.asked
    assert "for GONE. Asking Yahoo" in capsys.readouterr().out


def test_no_more_credits_than_the_plan_has(monkeypatch):
    now = [0.0]
    budget = history.Budget(clock=lambda: now[0], wait=lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(budget, "room", lambda: 100)
    when = []
    for _ in range(12):
        budget.take(20)
        when.append(now[0])
    assert when[4] == 0 and 61 <= when[5] < 62 and 122 <= when[10] < 123


def test_payments_before_an_odd_split_are_not_trusted(twelve):
    wave = 100 * (1 + np.sin(np.arange(60)) / 50)
    twelve.stocks["AAA"] = pay(wave, {30: 0.125}, {10: 1.0})
    assert not len(twelve.ours(["AAA"], start="2026-01-01"))
    twelve.stocks["AAA"] = pay(wave, {30: 0.125}, {40: 1.0})  # paid only after it
    assert len(twelve.ours(["AAA"], start="2026-01-01"))


def test_months_with_payments_are_taken_from_the_days(twelve):
    months, days = (fetch_data.download_closes(["AAA"], interval, start="2026-01-01")["AAA"] for interval in ("1mo", "1d"))
    assert np.allclose(months, days.groupby(days.index.to_period("M")).last())
