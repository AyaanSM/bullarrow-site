"""The moving part of Home: the market row, the stories that come in during the day, and the headlines."""

import functools
import json
import subprocess
from pathlib import Path

import pandas as pd
import pytest

import countries
import day_stories
import fetch_india
import fetch_market
import home_stories
import home_today as home
import home_today_view as view
import landing_view
import market_stories
import story_record
import us_holidays

ROOT = Path(__file__).resolve().parents[1]
OPENED = pd.Timestamp("2026-12-29 09:30-05:00")
NOON = pd.Timestamp("2026-12-29 12:00-05:00")
DAYS = pd.bdate_range(end="2026-12-28", periods=240)
exact = functools.partial(countries.exact, country=countries.US)


@pytest.fixture(autouse=True)
def still_2026(monkeypatch):
    """The made-up days are in 2026, and a date of another year is shown with its year."""
    monkeypatch.setattr(countries, "this_year", lambda country: 2026)


def _stock(ticker, change, price=100.0, size=5e10, **more):
    return {"ticker": ticker, "company": f"{ticker} Inc.", "sector": "Energy", "price": price, "change": change, "volume": 1e6, "averageVolume": 1e6, "marketCap": size, "dayHigh": price, "dayLow": price,
            "yearHigh": 200, "yearLow": 10, "daysListed": 900, "time": NOON.timestamp(), "nextEarnings": None, "nextEarningsIsEstimate": False, **more}


def _snapshot(*stocks, at=NOON, index=-.004, **more):
    board = {symbol: {"price": 1000.0, "change": index, "points": round(1000 - 1000 / (1 + index), 2), "time": at.timestamp()} for symbol in fetch_market.HOME}
    return {"taken": at.isoformat(), "marketTime": at.isoformat(), "state": "REGULAR", "indexes": [{"symbol": "^GSPC", "name": "S&P 500", "price": 1000.0, "change": index, "line": [1004.0, 1002.0, 1000.0]}],
            "others": [], "sectors": [], "board": board, "stocks": [one | {"time": at.timestamp()} for one in stocks or [_stock("AAA", .01)]], "events": [], **more}


CLOSES = pd.DataFrame({"AAA": [100.0, 101.0] * 120, "BBB": [50.0, 50.5] * 120, "TOP": [150.0] * 100 + [120.0] * 140}, index=DAYS)


# ---------------------------------------------------------------- the market row

def test_the_row_has_the_indexes_with_their_day_so_far():
    rows = home.rows_of(_snapshot(), NOON)
    assert [row.name for row in rows] == ["S&P 500", "Nasdaq", "Dow 30"] and not any(row.note for row in rows)
    first = rows[0]
    assert first.line == [(0, 1004.0), (5, 1002.0), (10, 1000.0), (150, 1000.0)] and first.length == 390 and first.started == OPENED.timestamp()
    assert first.before == round(first.price - first.points, 2) and rows[1].line == []


def test_a_day_becomes_half_hour_candles_the_same_in_both_places():
    line = [[0, 10], [5, 12], [25, 11], [30, 9], [55, 13], [61.5, 13]]
    found = home.candles(line, home.candle_minutes(390))
    assert found == [(0, 10, 12, 10, 11), (30, 11, 13, 9, 13), (60, 13, 13, 13, 13)]
    code = f'const {{ candlesOf }} = await import("{(ROOT / "fast_site/prices.js").as_uri()}"); console.log(JSON.stringify(candlesOf({json.dumps(line)}, 30)));'
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert [tuple(one) for one in json.loads(done.stdout)] == found
    assert home.candle_minutes(15.5 * 60) == 60


def _early(now, age=0):
    future = {"price": 7470.0, "change": -.001, "points": -7.5, "time": now.timestamp() - 600, "line": [7480.0, 7475.0], "started": int((now - pd.Timedelta(hours=14)).timestamp())}
    return {"taken": (now - pd.Timedelta(minutes=age)).isoformat(), "futures": [{"symbol": symbol, "name": name, **future} for symbol, name in fetch_market.FUTURES.items()]}


def test_futures_stand_there_only_before_the_open_and_while_they_are_new():
    morning, before = pd.Timestamp("2026-12-29 08:00-05:00"), pd.Timestamp("2026-12-28 16:00-05:00")
    snapshot = _snapshot(at=before) | {"state": "POST"}
    rows = home.rows_of(snapshot | {"early": _early(morning)}, morning)
    assert [row.symbol for row in rows] == ["ES=F", "NQ=F", "YM=F"] and rows[0].note == "Futures"
    assert rows[0].line[-1][0] < rows[0].length == 15.5 * 60  # the line ends where the time is, and the drawing at the open
    for now, early in ((OPENED, _early(OPENED)), (morning, _early(morning, age=60)), (pd.Timestamp("2027-01-01 08:00-05:00"), _early(pd.Timestamp("2027-01-01 08:00-05:00")))):
        assert home.rows_of(snapshot | {"early": early}, now)[0].symbol == "^GSPC"
    said = view.status_html(snapshot | {"early": _early(morning)}, morning)
    assert f'data-opens="{int(OPENED.timestamp())}"' in said and "10 minutes late" in said


@pytest.mark.parametrize("now, opens", [
    ("2026-12-29 08:00-05:00", "2026-12-29 09:30-05:00"), ("2026-12-29 09:30-05:00", "2026-12-30 09:30-05:00"), ("2026-12-31 17:00-05:00", "2027-01-04 09:30-05:00"),
])
def test_the_next_open_skips_weekends_and_holidays(now, opens):
    assert home.next_open(pd.Timestamp(now), countries.US) == pd.Timestamp(opens)
    assert not us_holidays.trades_on(pd.Timestamp("2027-01-01 08:00"))


def test_a_change_can_be_renewed_in_two_parts():
    page = view.market_html(_snapshot(), NOON)
    assert page.count('data-tick="^GSPC"') == 1 and page.count('data-move="^GSPC"') == 2
    assert 'href="markets?part=US+Stocks#index=GSPC"' in page and set(view.OF_FUTURE) == set(fetch_market.FUTURES)
    assert '<span class="down" data-move="^GSPC">−0.40%</span>' in page and "data-open" in page and page.count("data-line") == 1


# ---------------------------------------------------------------- the stories of the day

def test_a_story_keeps_the_time_it_came_in_moves_on_with_the_price_and_goes_when_it_is_over():
    told = day_stories.find(_snapshot(_stock("AAA", -.08), _stock("BBB", .02)), CLOSES, [], NOON)
    assert [(one["kind"], one["ticker"]) for one in told] == [("move", "AAA")] and told[0]["added"].startswith("2026-12-29T12:00")
    later = NOON + pd.Timedelta(hours=2)
    again = day_stories.find(_snapshot(_stock("AAA", -.05), at=later), CLOSES, told, later)
    assert again[0]["added"] == told[0]["added"] and again[0]["change"] == -.05
    assert day_stories.find(_snapshot(_stock("AAA", -.02), at=later), CLOSES, told, later) == []
    assert day_stories.find(_snapshot(_stock("AAA", .07), at=later), CLOSES, told, later)[0]["change"] == .07  # another story, from the other side


def test_a_story_stays_for_some_days_as_it_was():
    told = day_stories.find(_snapshot(_stock("AAA", -.08)), CLOSES, [], NOON)
    tomorrow, week = NOON + pd.Timedelta(days=1), NOON + pd.Timedelta(days=7)
    assert day_stories.find(_snapshot(_stock("AAA", .01), at=tomorrow), CLOSES, told, tomorrow) == told
    assert day_stories.find(_snapshot(_stock("AAA", .01), at=week), CLOSES, told, week) == []


def test_a_kept_story_that_faded_says_how_its_day_ended(monkeypatch):
    closes = pd.concat([CLOSES, pd.DataFrame({"AAA": [103.73], "BBB": [50.5], "TOP": [121.0]}, index=[pd.Timestamp("2026-12-29")])])
    monkeypatch.setattr(landing_view.tool_data, "load", lambda name: closes)
    monkeypatch.setattr(landing_view.country_choice, "current", lambda: countries.US)
    told = {"kind": "move", "ticker": "AAA", "company": "AAA Inc.", "day": "2026-12-29", "change": .05, "price": 106.05}
    kept = lambda one, **more: story_record.entry(day_stories.story_of(one, CLOSES, True, exact, countries.US), "us", 100, pd.Timestamp("2026-12-29"), "day", **{"settled": False} | more)
    move, high = kept(told), kept(told | {"kind": "high", "ticker": "TOP", "company": "Top Inc.", "price": 151.0})
    assert move["story"]["title"] == "AAA is up 5.0% today."
    later = _snapshot(at=pd.Timestamp("2026-12-30 12:00-05:00"))
    ended = {one["id"]: one for one in landing_view._left_behind(later, pd.Timestamp("2026-12-30 12:00-05:00"), [move, high, kept(told | {"ticker": "BBB"}, settled=True)], [])}
    assert list(ended) == [move["id"], high["id"]] and all(one["settled"] for one in ended.values())
    story = ended[move["id"]]["story"]
    assert (story["title"], story["text"], story["drawing"]["end"]) == ("AAA rose 2.7% on Tuesday.", "It had been up 5.0% earlier that day. The chart shows three months.", "$103.73")
    story = ended[high["id"]]["story"]
    assert story["title"].endswith("hadn’t cost this much in a year.") and story["text"].startswith("$151.00 at one point on Tuesday, above") and story["text"].endswith("It closed at $121.00.")
    merged, _ = story_record.joined([move, high], ended.values())
    assert merged["added"] == 100 and merged["first"]["title"] == "AAA is up 5.0% today."
    assert not landing_view._left_behind(_snapshot(), NOON, [move], [])  # its day still goes on
    assert not landing_view._left_behind(later, pd.Timestamp("2026-12-30 12:00-05:00"), [move], [move])  # the snapshot still tells it


def test_small_companies_and_quiet_days_have_no_story():
    assert day_stories.find(_snapshot(_stock("AAA", -.3, size=1e9), _stock("BBB", .03)), CLOSES, [], NOON) == []


def test_a_high_is_told_after_a_wait_and_only_while_it_lasts():
    told = day_stories.find(_snapshot(_stock("TOP", .02, price=151.0, size=2e11)), CLOSES, [], NOON)
    assert [one["kind"] for one in told] == ["high"]
    story = day_stories.story_of(told[0], CLOSES, True, exact, countries.US)
    assert story.title == "TOP hasn’t cost this much in a year." and "above the $150.00" in story.text
    assert day_stories.find(_snapshot(_stock("TOP", .01, price=149.0, size=2e11)), CLOSES, told, NOON) == []


def test_a_big_day_of_the_market_counts_its_stocks():
    told = day_stories.find(_snapshot(_stock("AAA", -.02), _stock("BBB", .01), index=-.021), CLOSES, [], NOON)
    story = day_stories.story_of(told[0], CLOSES, False, exact, countries.US)
    assert story.title == "The S&P 500 fell 2.1% on Tuesday." and story.text == "1 of 2 stocks were down with it."


def test_how_rare_a_move_is():
    past = pd.Series([100.0] * 100 + [90.0] + [90.0] * 60, index=pd.bdate_range("2026-01-01", periods=161))
    assert day_stories.rarity(-.12, past) == "No other day of the past year brought a larger fall."
    assert day_stories.rarity(-.08, past).startswith("Its largest one-day fall since May")
    assert day_stories.rarity(-.08, past.iloc[:110]) == "One other day of the past year brought a fall this large."


def test_prices_still_go_out_when_the_stories_fail(monkeypatch):
    monkeypatch.setattr(fetch_market.day_stories, "find", lambda *_: 1 / 0)
    assert fetch_market.with_stories({"taken": "x"}, ["kept"])["told"] == ["kept"]


ITEM = {"id": "1", "time": NOON.timestamp() - 600, "kind": "filing", "label": "CEO Change", "title": "BBB has a new chief executive", "source": "SEC filing", "link": "https://www.sec.gov/x", "tickers": ["BBB"], "weight": 3, "detail": ""}


def test_only_important_originals_become_stories():
    assert day_stories.is_story(ITEM, NOON)
    for other in ({"weight": 2}, {"kind": "headline"}, {"time": NOON.timestamp() - 5 * 86400}, {"time": NOON.timestamp() + 60}):
        assert not day_stories.is_story(ITEM | other, NOON)
    stocks = pd.DataFrame({"company": ["BBB Inc."]}, index=["BBB"])
    make = lambda item: day_stories.from_news(item, stocks, CLOSES, CLOSES["AAA"], "S&P 500", exact)
    story = make(ITEM)
    assert story.title == "BBB has a new chief executive." and story.link == "stock?stock=BBB" and story.text.startswith("SEC filing. BBB")
    assert make(ITEM | {"tickers": ["ZZZ"]}) is None
    fed = make(ITEM | {"tickers": [], "label": "Fed"})
    assert fed.link == ITEM["link"] and "The S&P 500" in fed.text


# ---------------------------------------------------------------- strong and weak

def _market(rises):
    """Closes of 60 companies in two sectors, where a share of each rose in the last month."""
    days = pd.bdate_range(end="2026-12-28", periods=250)
    columns, sectors = {}, {}
    for sector, share in rises.items():
        for number in range(30):
            ticker = f"{sector[:2]}{number}"
            columns[ticker], sectors[ticker] = [100.0] * 225 + [110.0 if number < share * 30 else 80.0] * 25, sector
    return pd.DataFrame(columns, index=days), pd.DataFrame({"sector": sectors, "marketCap": 1e10})


def test_strong_and_weak_sectors_are_counted():
    closes, stocks = _market({"Energy": .9, "Utilities": .2})
    closes.iloc[-25:-15] = 100.0
    story = market_stories.sectors_apart(closes, stocks["sector"])
    assert story.title == "Over the past month, 27 of 30 energy companies rose. Only 6 of 30 power and water companies did."
    closes, stocks = _market({"Energy": .5, "Utilities": .5})
    assert market_stories.sectors_apart(closes, stocks["sector"]) is None


def test_an_index_that_hides_the_rest():
    closes, _ = _market({"Energy": .2, "Utilities": .3})
    index = pd.Series(range(100, 350), index=closes.index, dtype=float)
    story = market_stories.below_high(closes, index, "S&P 500")
    assert story.title == "The S&P 500 is at its highest close in a year. The typical large company is 20% below its own."
    assert market_stories.below_high(closes, index.iloc[::-1].set_axis(index.index), "S&P 500") is None  # no contrast, no story


# ---------------------------------------------------------------- headlines

def test_headlines_escape_and_show_their_source():
    page = view.news_html([ITEM | {"title": "<b>x"}], countries.US)
    assert "&lt;b&gt;x" in page and "SEC filing, " in page and "Dec 29, 11:50 AM ET" in page and 'rel="noopener noreferrer"' in page
    assert view.news_html([], countries.US) == ""


def test_the_headlines_are_about_different_things():
    items = [{"title": title, "label": title[0], "time": 100 - at, "weight": 1, "kind": "headline"} for at, title in enumerate(("A1", "A2", "B1", "A3", "C1", "D1"))]
    titles = lambda found: [item["title"] for item in found]
    assert titles(view.few(items, 3)) == ["A1", "B1", "C1"] and titles(view.few(items, 5)) == ["A1", "A2", "B1", "C1", "D1"] and view.few([], 3) == []
    items[-1]["weight"] = 3
    assert titles(view.few(items, 2)) == ["A1", "D1"]  # what matters most stays, though it is older
    items[0]["kind"] = "filing"  # a routine one, such as a new auditor
    assert titles(view.few(items, 3)) == ["A2", "B1", "D1"] and "A1" in titles(view.few(items, 6))


def test_home_says_what_comes_next(monkeypatch):
    row = {"company": "Big Bank Inc.", "ticker": "BB", "marketCap": 9e10, "nextEarnings": pd.Timestamp("2027-01-12T12:00Z").timestamp(), "nextEarningsIsEstimate": False}
    table = pd.DataFrame([row, row | {"company": "Guess Corp.", "ticker": "GG", "nextEarnings": pd.Timestamp("2027-01-05T12:00Z").timestamp(), "nextEarningsIsEstimate": True}, row | {"company": "Tiny Inc.", "ticker": "TT", "marketCap": 1e9, "nextEarnings": pd.Timestamp("2027-01-04T12:00Z").timestamp()}]).set_index("ticker", drop=False)
    monkeypatch.setattr(view.market, "stock_table", lambda snapshot: table)
    monkeypatch.setattr(view.news_feed, "out", lambda: [])
    snapshot = _snapshot() | {"events": [{"name": "Jobs Report", "time": "2027-01-08T13:30:00.000Z", "period": ""}]}
    page = view.next_html(snapshot, pd.Timestamp("2026-12-29T18:00Z"))
    assert "<b>Fed Minutes</b><span>Dec 30, 2:00 PM ET</span><small>Look for" in page and '<b data-logo="BB">Big Bank reports its results</b><span>Jan 12, before the open</span>' in page and "Guess" not in page and "Tiny" not in page and "Jobs" not in page
    assert "Jobs Report" in view.next_html(snapshot, pd.Timestamp("2027-01-07T18:00Z")) and view.next_html(None, NOON) == ""


@pytest.mark.parametrize("title, ticker, found", [
    ("A Hacker Stole Google’s Code. Five Sellers of Digital Locks Gained $51 Billion", "", "GOOGL"),  # the only company in its title
    ("Nike and Google Agree on a Price", "", ""), ("The Fed Raised Rates Again. The AI Boom Is Part of the Reason", "", ""),
    ("Google Pays Somebody", "NKE", "NKE"),
])
def test_a_written_story_has_the_logo_of_its_company(monkeypatch, title, ticker, found):
    stocks = pd.DataFrame({"ticker": ["AAPL", "GOOGL", "NKE"], "company": ["Apple Inc.", "Alphabet Inc.", "Nike, Inc."], "marketCap": [3e12, 2e12, 1e11]})
    monkeypatch.setattr(landing_view.tool_data, "load", lambda name, country=None: stocks)
    landing_view._finder.clear()
    story = market_stories.Story(kind="written", label="BullArrow Research", title=title, text="", link="", link_text="", drawing={}, ticker=ticker)
    assert landing_view.company_in(story) == found and landing_view.pictured(story) == (f' data-logo="{found}"' if found else "")
    landing_view._finder.clear()


def test_a_headline_about_one_company_has_its_logo():
    shown = lambda **more: view.news_html([ITEM | more], countries.US)
    assert '<a data-logo="META" href=' in shown(kind="headline", tickers=["META"], about="META") and '<a data-logo="KYMR" href=' in shown(kind="insider", tickers=["KYMR"])
    assert "data-logo" not in shown(kind="headline", tickers=["META"]) + shown(kind="headline", tickers=["META"], about="") + shown(kind="official", tickers=[])


def test_the_market_story_names_what_moved_the_index():
    everyone = pd.DataFrame({"change": [-.03, -.02, -.02, .01, .001], "marketCap": [3e12, 2e12, 1e12, 1e12, 1e11]}, index=["A", "ABROAD", "B", "C", "D"])
    was = everyone["marketCap"] / (1 + everyone["change"])
    index = float((everyone["marketCap"] - was).sum() / was.sum())
    assert market_stories.pullers(everyone, index, ["A", "ABROAD", "B", "C", "D"]) == ["A", "ABROAD", "B"] and market_stories.pullers(everyone, index, ["A", "B", "C"]) == []  # two are too few
    assert market_stories.pullers(everyone, .02, everyone.index) == [] and market_stories.pullers(everyone, 0, everyone.index) == []  # they don't add up to the index
    table = pd.DataFrame({"company": [f"C{n} Inc." for n in range(60)], "change": [-.01] * 60}, index=[f"C{n}" for n in range(60)])
    told = lambda is_open: market_stories.daily({"name": "S&P 500", "change": -.004}, table, pd.Series(["Energy"] * 60, index=table.index), pd.Timestamp("2026-12-29"), is_open, led=["Alphabet", "Nvidia", "Micron"])
    assert told(True).title == "Alphabet, Nvidia and Micron pull the S&P 500 down most today." and told(True).text.startswith("The index is down 0.4%. We counted the 60 largest companies.")
    assert told(False).title == "Alphabet, Nvidia and Micron pulled the S&P 500 down most on Tuesday." and told(False).text.startswith("The index ended the day down 0.4%.")


# ---------------------------------------------------------------- the jobs

def test_the_futures_begin_after_their_daily_pause():
    times = pd.DatetimeIndex([*pd.date_range("2026-12-28 21:00Z", periods=12, freq="5min"), *pd.date_range("2026-12-28 23:00Z", periods=5, freq="5min")])
    assert fetch_market.since_the_pause(pd.Series(range(17), index=times, dtype=float)).index[0] == pd.Timestamp("2026-12-28 23:00Z")


def test_before_the_open_the_last_prices_stay(monkeypatch):
    saved = []
    old = _snapshot() | {"told": ["story"], "events": ["old"]}
    monkeypatch.setattr(fetch_market.feed, "read_local", lambda *_: old)
    monkeypatch.setattr(fetch_market.feed, "read_remote", lambda *_: None)
    monkeypatch.setattr(fetch_market, "read_early", lambda: {"taken": "2026-12-30T12:00:00+00:00", "futures": []})
    monkeypatch.setattr(fetch_market, "fetch_events", lambda _: [])
    monkeypatch.setattr(fetch_market, "save_snapshot", saved.append)
    monkeypatch.setattr(fetch_market, "publish", lambda: None)
    fetch_market.publish_early()
    assert saved[0]["stocks"] == old["stocks"] and saved[0]["marketTime"] == old["marketTime"] and saved[0]["taken"] == "2026-12-30T12:00:00+00:00" and saved[0]["events"] == ["old"] and saved[0]["told"] == ["story"]


def test_both_places_agree_on_the_indexes_of_home():
    assert tuple(home.ROWS["us"]) == fetch_market.HOME and tuple(home.ROWS["in"]) == fetch_india.HOME


@pytest.mark.parametrize("added, by, until", [
    ("2026-12-28 09:40", "day", "2026-12-29 09:40"), ("2026-12-28 16:00", "close", "2026-12-29 20:00"),  # until the files of the next close are in
    ("2026-12-24 11:00", "day", "2026-12-28 11:00"), ("2026-12-26 12:00", "news", "2026-12-28 12:00"),  # Christmas and a weekend
])
def test_a_story_is_fresh_for_a_day(added, by, until):
    at = lambda text: pd.Timestamp(text, tz="America/New_York").timestamp()
    assert home.fresh_until(at(added), by, countries.US) == at(until)


def test_what_the_reporter_read_belongs_to_a_trading_day():
    at = lambda text: pd.Timestamp(text, tz="America/New_York").timestamp()
    for moment, day in (("2026-12-28 09:00", "2026-12-28"), ("2026-12-28 15:59", "2026-12-28"), ("2026-12-28 16:05", "2026-12-29"),
                        ("2026-12-24 20:00", "2026-12-28"), ("2026-12-26 12:00", "2026-12-28")):  # Christmas, then a weekend
        assert home.day_after(at(moment), countries.US) == pd.Timestamp(day), moment


def test_the_day_of_the_market_is_a_story():
    table = pd.DataFrame({"company": [f"C{n} Inc." for n in range(60)], "change": [.01] * 40 + [-.02] * 20}, index=[f"C{n}" for n in range(60)])
    sectors = pd.Series(["Energy"] * 30 + ["Utilities"] * 30, index=table.index)
    index = {"name": "S&P 500", "change": -.0016, "price": 7418.97, "line": list(range(7400, 7440))}
    day = pd.Timestamp("2026-12-28")
    story = market_stories.daily(index, table, sectors, day)
    assert story.title == "The S&P 500 fell 0.2% on Monday, but most large companies rose." and story.drawing["texts"] == ("40", "20")
    assert story.text.startswith("That counts the 60 largest companies. A typical one was up 1.0%. The best sector was Energy, with a typical company up 1.0%, and the worst was Utilities, down 2.0%. C0 rose most, 1.0%, and C40 fell most, 2.0%.")
    assert market_stories.daily(index | {"change": .012}, table, sectors, day).title == "The S&P 500 rose 1.2% on Monday, and most large companies rose too."
    assert market_stories.daily(index | {"change": .0001}, table, sectors, day).title == "The S&P 500 barely moved on Monday, but most large companies rose."
    assert market_stories.daily(index | {"change": None}, table, sectors, day) is None
    now = market_stories.daily(index | {"change": -.004}, table.assign(change=-table["change"]), sectors, day, is_open=True, told={"sectors", "C0"})
    assert now.title == "The S&P 500 is down 0.4% today, and most large companies are down too."
    assert now.text == "That counts the 60 largest companies. A typical one is down 1.0%."  # the rest has stories of its own
    assert market_stories.in_short(table, sectors, day) == "On Monday, Energy did best and Utilities did worst."
    assert market_stories.in_short(table.head(10), sectors, day) == ""


def test_the_sectors_and_the_largest_companies_of_a_day():
    day, names = pd.Timestamp("2026-12-29"), ["Energy", "Utilities", "Financials", "Materials"]
    table = pd.DataFrame({"company": [f"C{n} Inc." for n in range(60)], "marketCap": [1e12 - n * 1e10 for n in range(60)]}, index=[f"C{n}" for n in range(60)])
    sectors = pd.Series([names[n % 4] for n in range(60)], index=table.index)
    table["change"] = sectors.map(dict(zip(names, (.01, -.02, -.005, -.001))))
    live = market_stories.sectors_of_the_day(table, sectors, day, True)
    assert live.title == "Energy is the strongest sector today, and Utilities is the weakest." and live.drawing["rows"][0] == ["Energy", 1.0] and "In 1 of the 4 sectors" in live.text
    assert market_stories.sectors_of_the_day(table, sectors, day, False).title == "Energy was the strongest sector on Tuesday, and Utilities was the weakest."
    assert market_stories.sectors_of_the_day(table.assign(change=.01), sectors, day, True) is None  # nothing to tell
    money = lambda value: f"${value / 1e9:.1f}B"
    giants = market_stories.giants_of_the_day(table, day, True, "US", money)
    assert giants.title == "6 of the 8 largest US companies are down today." and giants.text.endswith("C1 alone has lost about $20.2B.") and len(giants.drawing["rows"]) == 8
    twice = pd.concat([table, table.head(1).rename(index={"C0": "C0B"})])  # another class of the same company's shares
    assert market_stories.giants_of_the_day(twice, day, False, "US", money).title == "6 of the 8 largest US companies fell on Tuesday."


def test_the_american_home_speaks_of_american_companies():
    stocks = pd.DataFrame({"ticker": ["AAPL", "ASML", "X"], "country": ["United States", "Netherlands", None]})
    assert list(home_stories.based_at_home(stocks, "us")["ticker"]) == ["AAPL"]
    assert len(home_stories.based_at_home(stocks, "in")) == 3 and len(home_stories.based_at_home(stocks[["ticker"]], "us")) == 3


def test_bars_that_say_neither_good_nor_bad_are_not_green():
    drawn = lambda colors, kind="written": story_record.story_of({"story": {"kind": kind, "label": "", "title": "", "text": "", "ticker": "", "drawing": {"type": "pair", "colors": colors}}}).drawing["colors"]
    assert drawn(["#a5cdbb", "#0b6b4f"]) == ["#c8c8c8", "#444444"] and drawn(["#0b6b4f", "#b93430"]) == drawn(["#0b6b4f", "#b93430"], "market") == list(market_stories.UP_AND_DOWN)
