"""The map of the largest companies on Home and Markets."""

import json
import re
from html import unescape

import pandas as pd
import pytest

import company_map
import countries
import price_bars
import tool_data

DAY = pd.Timestamp("2026-12-30")
NOW = pd.Timestamp("2026-12-31 02:00", tz="UTC")


def _table(count=20, change=-.01):
    rows = pd.DataFrame({"ticker": [f"T{number}" for number in range(count)], "company": [f"Smith & Wesson {number}" for number in range(count)], "price": 99.0, "change": change, "marketCap": [1e12 / (number + 1) for number in range(count)]})
    return rows.set_index("ticker", drop=False)


def _stocks(table):
    return pd.DataFrame({"ticker": table.index, "country": ["Netherlands" if ticker == "T1" else "United States" for ticker in table.index]})


def test_a_change_gets_its_color_and_none_stays_gray():
    assert company_map.heat(0) == ("heat heat-flat", "--near: 0%; --far: 0%")
    assert company_map.heat(.02) == ("heat heat-up", "--near: 100%; --far: 0%")
    assert company_map.heat(-.05) == ("heat heat-down", "--near: 100%; --far: 100%")
    assert company_map.heat(.08, 8) == company_map.heat(.01)


def test_the_map_has_the_largest_companies_of_the_country_as_large_as_they_are():
    table = _table()
    rows = company_map.largest(table, _stocks(table), "us", 12)
    assert list(rows.index[:2]) == ["T0", "T2"] and len(rows) == 12
    page = company_map.map_html(rows, company_map.SMALL)
    assert page.count("<a ") == 12 and 'href="stock?stock=T0"' in page and "Smith &amp; Wesson 0" in page and "−1.0%" in page
    area = lambda tile, w, h: float(re.search(rf"--{w}: ([\d.]+)%", tile)[1]) * float(re.search(rf"--{h}: ([\d.]+)%", tile)[1])
    first, second = re.findall(r"<a .*?</a>", page)[:2]
    for sides in ("wh", "WH"):
        assert area(first, *sides) / area(second, *sides) == pytest.approx(3, rel=.01)


@pytest.mark.parametrize("session, same, button", [(DAY.date(), True, "Play the Day"), (DAY.date() + pd.Timedelta(days=1), False, "Play Wednesday")])
def test_play_the_day_goes_from_the_open_to_the_close(tmp_path, monkeypatch, session, same, button):
    times = pd.DatetimeIndex([moment for day in ("2026-12-29", "2026-12-30") for moment in pd.date_range(f"{day} 09:30", f"{day} 15:45", freq="15min", tz="America/New_York")])
    table = _table()
    bars = pd.concat([pd.DataFrame({"ticker": ticker, "date": times, "close": [100.0] * 26 + [100 - number / 25 for number in range(26)], "volume": 1.0}) for ticker in sorted(["^GSPC", *table.index])], ignore_index=True)
    bars = bars[~(bars["ticker"].eq("T0") & bars["date"].eq(times[30]))]  # nobody traded it for 15 minutes
    for name in ("open", "high", "low"):
        bars[name] = bars["close"]
    path = tmp_path / "bars.parquet"
    price_bars.save(bars, path)
    monkeypatch.setattr(tool_data, "_file", lambda local: str(path))
    rows = company_map.largest(table, _stocks(table), "us", 12)
    day = company_map.day_of(rows, countries.US, session)
    assert day["day"] == DAY.date() and day["same"] is same and len(day["times"]) == len(day["steps"]) == 26
    assert day["times"][0] == "9:45 AM" and day["times"][-1] == "4:00 PM"
    assert day["steps"][-1] == [-100] * 12 and day["steps"][4][0] == day["steps"][3][0] and day["before"] == 100
    ended = company_map.day_of(rows, countries.US, session, (101.0, .02), True)  # the official close isn't the last 15-minute price
    assert (ended["index"][-1], ended["before"]) == ((101, 99.02) if same else (99, 100))
    page = company_map.play_html(day, "S&P 500", "#0f0", "#f00")
    assert button in page and "S&amp;P 500" in page and "−1.00%" in page
    assert json.loads(unescape(re.search(r'data-day="([^"]*)"', page)[1]))["index"][-1] == 99
    whole = company_map.market_html(table, _stocks(table), countries.US, session, NOW, "#0f0", "#f00")
    assert whole.count("cm-then") == whole.count("<a ") == 19


def test_without_prices_of_the_day_the_map_is_there_and_nothing_plays(monkeypatch):
    monkeypatch.setattr(tool_data, "_file", lambda local: None)
    table = _table()
    page = company_map.market_html(table, _stocks(table), countries.US, DAY.date(), NOW, "#0f0", "#f00")
    assert "Largest US Companies<span class=\"cm-day\"> Today" in page and "cm-play" not in page and "Play the Day" not in page
    assert company_map.home_html(table.iloc[:5], _stocks(table), countries.US, DAY.date(), NOW) == ""


def test_own_stocks_have_a_map_from_two_on():
    rows = pd.DataFrame({"company": ["A Inc.", "B Inc.", "C"], "marketCap": [1000.0, 500.0, 1.0], "change": [.01, -.02, 0.0], "linked": [True, True, False]}, index=["AAA", "BBB", "MINE"])
    drawn = company_map.own_html(rows, "Today", "Helped", "Note")
    assert drawn.count("<a class") == 3 and drawn.count("href=") == 2
    assert company_map.own_html(rows.head(1)) == ""
