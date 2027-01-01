import pandas as pd

import landing_view
import story_price

DAYS = pd.bdate_range("2026-09-01", "2026-12-30")


def bars():
    close = pd.Series([200.0 - at for at in range(len(DAYS))], index=DAYS)
    return pd.DataFrame({"open": close + 1, "high": close + 2, "low": close - 2, "close": close})


def drawing(*days, **more):
    closes = bars()["close"]
    sizes = [float(closes[pd.Timestamp(f"2026-{day}")]) for day in days]
    return {"type": "pair", "title": "It Fell", "unit": "Price of one share, in dollars", "means": "It <fell>.", "sizes": sizes, "texts": [f"${size:.0f}" for size in sizes],
            "events": [{"date": f"{pd.Timestamp(f'2026-{day}'):%b} {pd.Timestamp(f'2026-{day}').day}", "text": f"Event {at}"} for at, day in enumerate(days)]} | more


def test_the_price_stands_beside_its_events():
    drawn = story_price.picture(drawing("10-06", "11-05", "12-30"), bars(), "2026-12-30")
    assert drawn.count("<li>") == 3 and drawn.count("--from") == 3 and "It &lt;fell&gt;." in drawn
    assert '<b class="fell">−' in drawn and "Tags: change since Oct 6." in drawn


def test_news_after_the_close_or_on_a_weekend_has_the_next_price():
    sunday = drawing("10-06", "11-23", "12-30")
    sunday["events"][1]["date"] = "Nov 22"
    assert story_price.picture(sunday, bars(), "2026-12-30")


def test_other_stories_keep_their_bars():
    good = ("10-06", "11-05", "12-30")
    wrong = drawing(*good)
    wrong["sizes"][1] *= 1.1  # not our price
    assert story_price.picture(wrong, bars(), "2026-12-30") is None
    assert story_price.picture(drawing(*good, unit="Sales in billions of dollars"), bars(), "2026-12-30") is None
    assert story_price.picture(drawing(*good, events=None), bars(), "2026-12-30") is None
    assert story_price.picture(drawing(*good), pd.DataFrame(), "2026-12-30") is None


def test_dates_after_the_story_are_of_the_year_before():
    assert story_price._days([{"date": "Dec 1"}], [bars()["close"]["2026-12-01"]], bars()["close"], "2027-01-05") == [DAYS.get_loc("2026-12-01")]


def test_numbers_stand_apart():
    places = story_price._places([(.50, .5, False), (.52, .5, False), (.54, .5, False)], story_price.PHONE)
    heights = sorted(place * story_price.PHONE[1] for place in places)
    assert min(b - a for a, b in zip(heights, heights[1:])) >= story_price.MARK - 1


def test_a_story_without_events_has_no_price():
    class Story:
        ticker, drawing = "NVDA", {"type": "pair"}
    assert landing_view.priced_of({"day": "2026-12-30"}, Story) == ""
