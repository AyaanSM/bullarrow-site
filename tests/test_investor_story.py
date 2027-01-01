"""The sentences and rows behind the charts on Top Investors."""

import pandas as pd
import pytest

import investor_story as story

QUARTERS = pd.date_range("2025-03-31", periods=7, freq="QE")
DAYS = pd.bdate_range("2024-01-01", "2026-12-30")


def prices(steps):
    """Daily prices that jump to a new level on each given day."""
    close = pd.Series(float("nan"), index=DAYS)
    for day, value in steps.items():
        close[day:] = value
    return pd.DataFrame({name: close for name in ("open", "high", "low", "close")})


def tell(shares, bars, first="2025-03-31", whole=False):
    return story.of("Acme Capital", "Widget", pd.Series(shares, index=QUARTERS), first, whole, bars, None)


def test_sold_counts_from_the_price_at_the_sale_and_not_from_before():
    # The price doubles as the quarter of the sale begins, and then falls by a tenth
    found = tell([1000] * 5 + [500, 500], prices({"2024-01-01": 100, "2026-04-01": 200, "2026-07-01": 180}))
    assert found["kind"] == "sold"
    assert found["head"] == "Acme Capital sold about half of its Widget shares. They would be worth 10% less today."
    assert "after March 2026" in found["means"] and "from April to June 2026" in found["means"]
    assert "less today" in found["means"] and "bought some back" not in found["head"]
    assert found["mark"][1] == -500


def test_sold_and_bought_back_says_so():
    found = tell([1e6] * 5 + [4e5, 6e5], prices({"2024-01-01": 100, "2026-07-01": 150, "2026-10-01": 100}))
    assert found["head"] == "Acme Capital sold 60% of its Widget shares, then bought some back. It is about $10 million worse off than without these trades."
    # 600K went for $60 million and 200K came for $30 million. Untouched, 400K more shares would be worth $40 million against $30 million in cash


def test_kept_bought_new_and_held():
    bars = prices({"2024-01-01": 100, "2026-12-01": 150})
    assert "has hardly touched its Widget shares since March 2025. The price has risen 50% since." in tell([1000, 1000, 1010, 1010, 1010, 1000, 1000], bars)["head"]
    assert "before 2026" in tell([1000] * 7, bars, whole=True)["head"]
    assert tell([1000, 1000, 1000, 1500, 2000, 3000, 3000], bars)["kind"] == "bought"
    mixed = tell([1e6, 3e6, 2e6, 3e6, 3e6, 3e6, 3e6], bars)
    assert mixed["means"] == "It has bought more for about $300 million since then and sold some for about $100 million. What it owns now is worth $450 million."
    fresh = tell([0] * 6 + [1000], bars, first="2026-09-30")
    assert fresh["kind"] == "new" and fresh["changed"] is None and "from July to September 2026" in fresh["head"]
    assert tell([1000, 1100, 1000, 1100, 1100, 1100, 1050], bars)["kind"] == "held"


def test_nothing_without_shares_or_prices():
    bars = prices({"2024-01-01": 100})
    assert tell([1000] * 6 + [0], bars) is None
    assert tell([1000] * 7, None) is None
    assert tell([1000] * 7, bars["2026-11-01":]) is None  # no price at the last report


def test_crowd_says_who_was_ahead():
    bars = prices({"2024-01-01": 100, "2026-12-01": 90})
    counts = pd.DataFrame({"bought": [5, 6, 7, 8], "sold": [2, 2, 2, 2]}, index=QUARTERS[-4:])
    found = story.crowd("Widget", counts, (20, 93), bars, None)
    assert found["head"] == "More top investors bought Widget than sold it in each of the last 4 quarters."
    assert "20 of 93 own it. The price fell 10%" in found["means"]
    counts.loc[counts.index[0], "bought"] = 1
    assert story.crowd("Widget", counts, (20, 93), bars, None)["head"] == "8 top investors bought Widget from July to September, and 2 sold it. The price has fallen 10% since."


def test_copied_starts_when_the_reports_are_public():
    # After the next reports are out, on November 14, nothing counts for this quarter
    names = [f"S{n}" for n in range(20)]
    who = [f"i{n}" for n in range(60)]
    quarter = "2026-06-30"
    rows = [{"investor": person, "quarter": quarter, "ticker": name, "sharesBefore": 100.0, "shares": 200.0 if n < 10 else 50.0, "amount": 10.0, "changed": 1.0 if n < 10 else -.5} for person in who for n, name in enumerate(names)]
    moves = pd.DataFrame(rows)
    quarters = pd.DataFrame({"investor": who, "quarter": quarter, "positions": 20, "new": 1})
    closes = pd.DataFrame({name: prices({"2024-01-01": 50, "2026-07-15": 100, "2026-10-01": 90 if n < 10 else 120, "2026-12-01": 500})["close"] for n, name in enumerate(names)})
    found = story.copied(moves, quarters, set(names), closes, prices({"2024-01-01": 100, "2026-10-01": 105})["close"])
    assert len(found) == 1
    assert (found[0]["bought"], found[0]["sold"], found[0]["market"]) == pytest.approx((-.1, .2, .05))
