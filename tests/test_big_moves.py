"""The numbers on a stock's chart: which days get one, what stands beside them, the words, and what the browser adds."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import big_moves as big
import tool_data
import chart_tool

ROOT = Path(__file__).resolve().parents[1]
DAYS = pd.bdate_range("2025-10-01", "2026-12-23")
FRIDAY, MONDAY, TUESDAY = pd.Timestamp("2026-11-06"), pd.Timestamp("2026-11-09"), pd.Timestamp("2026-11-10")
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="Node isn't installed")


def closes(**jumps):
    """A stock that moves 1% up and down, with a jump on the given days."""
    moves = pd.Series(np.where(np.arange(len(DAYS)) % 2, .01, -.01), index=DAYS)
    for day, move in jumps.items():
        moves[pd.Timestamp(day.strip("_").replace("_", "-"))] = move
    return (1 + moves).cumprod() * 100


def filing(accepted, items="2.02,9.01", form="8-K", about=None):
    """accepted is the SEC's time, which is UTC."""
    return {"form": form, "items": items, "about": about or accepted[:10], "accepted": f"{accepted}:00.000Z", "number": "0001-26-000001", "document": "a.htm"}


def told(*filings):
    return big.tidy(pd.DataFrame(list(filings)), 7)


def beside(move, *filings, industry=None, market=.001, before=MONDAY, day=TUESDAY):
    return big.explain(move, before, day, told(*filings) if filings else [], industry, market)


def test_a_day_is_big_only_for_a_stock_that_seldom_moves_so_much():
    calm = closes(_2026_11_10=.06, _2026_06_01=.045)
    wild = calm.pct_change().mul(4).fillna(0)
    wild["2026-11-10"], wild["2026-06-01"] = .06, .04
    old = closes(_2025_12_01=.2)
    found = big.found(pd.DataFrame({"CALM": calm, "WILD": (1 + wild).cumprod(), "OLD": old}))
    assert [(ticker, f"{day:%Y-%m-%d}") for ticker, day, _ in found] == [("CALM", "2026-11-10")]
    assert found[0][2] == pytest.approx(.06)


def test_a_new_listing_has_no_usual_day_yet():
    fresh = closes(_2026_11_10=.2)
    fresh[:"2026-10-20"] = np.nan
    assert big.found(pd.DataFrame({"NEW": fresh, "X": closes()})) == []


def test_only_filings_between_the_two_closes_count():
    evening, morning = filing("2026-11-09T21:05"), filing("2026-11-10T12:00")  # 4:05 PM the day before and 7 AM
    for one in (evening, morning):
        assert beside(-.1, one)["kind"] == big.RESULTS
    assert beside(-.1, filing("2026-11-09T20:30", "1.02"))["kind"] == big.NOTHING  # 3:30 PM the day before: that day's price knew it
    assert beside(-.1, filing("2026-11-10T21:30", "1.02", about="2026-11-10"))["kind"] == big.LATE
    assert beside(-.1, filing("2026-11-13T21:30", "1.02", about="2026-11-13"))["kind"] == big.NOTHING
    over_a_weekend = beside(-.1, filing("2026-11-07T15:00", "1.02"), before=FRIDAY, day=MONDAY)
    assert over_a_weekend["kind"] == big.FILING and over_a_weekend["filed"] == "2026-11-07T10:00"


def test_results_come_before_the_rest_and_name_what_else_was_told():
    said = beside(-.1, filing("2026-11-09T21:05", "2.02,5.02"), filing("2026-11-10T14:00", "1.05"), industry=-.09)
    assert said["kind"] == big.RESULTS and said["topics"] == ["Leadership Change", "Cyberattack"]
    assert said["url"].startswith("https://www.sec.gov/Archives/edgar/data/7/")


def test_monthly_figures_are_no_results():
    """The last one before the full report of the quarter is the one with the results."""
    early, late, full = filing("2026-11-09T21:05"), filing("2026-11-24T21:05"), filing("2026-11-25T21:05", "", "10-Q")
    assert beside(-.1, early, late, full)["kind"] == big.EARLY


def test_a_filing_without_a_subject_comes_after_the_industry_and_the_market():
    vague = filing("2026-11-10T12:00", "7.01,9.01")
    assert beside(-.1, vague)["kind"] == big.NEWS
    assert beside(-.1, vague, industry=-.05)["kind"] == big.SECTOR
    assert beside(-.1, vague, industry=.05)["kind"] == big.NEWS  # the other way
    assert beside(-.2, industry=-.05)["kind"] == big.NOTHING  # too little beside such a move
    assert beside(-.06, market=-.03)["kind"] == big.WHOLE
    assert beside(-.1, filing("2026-11-10T12:00", "", "10-Q"))["kind"] == big.REPORT
    assert beside(-.1, filing("2026-11-10T12:00", "5.07"))["kind"] == big.NOTHING  # a routine vote


def shown(kind, move=-.1, periods=None, read=None, **more):
    row = {"ticker": "X", "day": "2026-11-10", "move": move, "kind": kind, "topics": "", "filed": "2026-11-09T16:05", "url": "u", "industry": .004, "peers": 14, "market": -.0102, "usual": .08, "results": 12, **more}
    return big.cards(pd.DataFrame([row]), DAYS, "Netflix", "Software - Application", "S&P 500", periods, read)[0]


def quarters(sales, profit, ago_sales=100, ago_profit=10, end="2026-09-30"):
    end = pd.Timestamp(end)
    rows = [{"periodEnd": f"{end - pd.DateOffset(years=1):%Y-%m-%d}", "revenue": ago_sales, "operatingIncome": ago_profit}, {"periodEnd": f"{end:%Y-%m-%d}", "revenue": sales, "operatingIncome": profit}]
    return pd.DataFrame(rows).assign(kind="quarter", isBank=False, netIncome=np.nan)


def test_the_words_for_results():
    card = shown(big.RESULTS, periods=quarters(116, 11.8), topics="Leadership Change")
    assert card["title"] == "Netflix had published its results the evening before."
    assert card["text"] == "Sales were up 16% on a year before, and operating profit was up 18%. The stock still fell. It also told the SEC: Leadership Change."
    assert card["filed"] == "Sent to the SEC on Nov 9, 4:05 PM ET"
    assert card["more"] == [["Is That Usual?", "On the trading days after its last 12 results, the stock moved 8% up or down in the middle case."]]
    assert "still" not in shown(big.RESULTS, move=.1, periods=quarters(116, 11.8))["text"]
    assert "The stock still rose." in shown(big.RESULTS, move=.1, periods=quarters(90, 5))["text"]
    assert shown(big.RESULTS, periods=quarters(116, -3))["text"] == "Sales were up 16% on a year before, and operating profit was below zero, after a gain a year before."


def test_figures_of_another_quarter_stay_out():
    assert shown(big.RESULTS, periods=quarters(116, 12, end="2026-06-30"))["text"] == ""  # the new quarter isn't in our figures yet
    assert shown(big.RESULTS, periods=pd.DataFrame())["text"] == ""
    assert shown(big.RESULTS, periods=quarters(5000, 12))["text"] == ""  # a merger or a start from nothing


def test_what_somebody_read_in_the_filing_comes_first():
    read = {"u": "Its deal to buy a rival ended"}
    assert shown(big.FILING, topics="Major Contract Ended", read=read)["title"] == "Its deal to buy a rival ended."
    assert shown(big.FILING, topics="Major Contract Ended; New Debt")["title"] == "Netflix told the SEC: Major Contract Ended."
    assert "Also in its filings: New Debt." == shown(big.FILING, topics="Major Contract Ended; New Debt")["text"]


def test_no_card_claims_a_cause():
    for kind in (big.RESULTS, big.EARLY, big.FILING, big.LATE, big.SECTOR, big.WHOLE, big.REPORT, big.NEWS, big.NOTHING):
        filed = "" if kind in (big.SECTOR, big.WHOLE, big.NOTHING) else "2026-11-09T16:05"
        card = shown(kind, topics="Annual Report" if kind == big.REPORT else "New Debt" if filed else "", filed=filed, url="u" if filed else "")
        assert (card["short"] == "Reason Not Known") is (kind == big.NOTHING)
        words = json.dumps({**card, "short": ""})
        assert not re.search(r"because|due to|caused by|thanks to|reason", words, re.I), words
        assert card["found"] is (kind != big.NOTHING) and (big.NO_PROOF in card["note"]) is card["found"]
        assert bool(card["url"]) is bool(card["filed"]) is bool(filed)


def test_a_filing_stands_beside_the_move_of_its_industry():
    assert shown(big.FILING, move=.3, topics="Leadership Change", industry=.143)["text"] == "Its industry rose 14.3% that day too."
    assert shown(big.FILING, move=.3, topics="Leadership Change", industry=-.143)["text"] == ""


def test_nothing_found_is_said_with_the_market():
    card = shown(big.NOTHING, move=.06, filed="", url="")
    assert card["title"] == "We found no filing from Netflix that could explain this day."
    assert card["text"] == "The market gives no clear answer either: the S&P 500 fell 1.0% and the middle of 14 other companies in Software, Application rose 0.4%."
    assert "Rumors" in card["more"][0][1]


def test_a_day_without_a_price_gets_no_number():
    rows = pd.DataFrame([{"ticker": "X", "day": "2026-11-08", "move": .1}])  # a Sunday
    assert big.cards(rows, DAYS, "X", None, "S&P 500") == []


def in_browser(code, **values):
    script = f"import {{ readFileSync }} from 'node:fs'; const tool = await import({json.dumps((ROOT / 'chart_tool' / 'moves.js').as_uri())}); const given = JSON.parse(readFileSync(0)); console.log(JSON.stringify((() => {{ {code} }})()));"
    done = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(values), capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def daily(*closes, live=False):
    out = [{"timestamp": second * 1000, "close": close} for second, close in zip(chart_tool.seconds(pd.bdate_range("2026-11-09", periods=len(closes))), closes)]
    if live:
        out[-1]["live"] = True
    return out


def test_shares_made_into_one_are_no_big_move():
    """New Fortress Energy's price went from $1.14 to $57 over New Year 2026, as fifty shares became one and the older prices didn't know. Real news brings many more shares."""
    days = pd.bdate_range("2026-01-05", periods=80)
    closes = pd.DataFrame({name: [1 + .01 * (i % 2) for i in range(80)] for name in ("MERGED", "NEWS")}, index=days)
    volumes = pd.DataFrame(1e6, index=days, columns=list(closes))
    closes.iloc[70:] *= 50
    opens = closes.copy()
    volumes.loc[days[70], ["MERGED", "NEWS"]] = [2e4, 9e7]
    wrong = big.missed_splits(closes, opens, volumes)
    assert wrong["MERGED"].sum() == 1 and not wrong["NEWS"].any()
    assert {ticker for ticker, day, _ in big.found(closes, wrong)} == {"NEWS"}


@needs_node
@pytest.mark.parametrize("bars, after, left", [
    (daily(100, 120, 110, 101, 99), 3, 3), (daily(100, 120, 110, 100), None, 2), (daily(100, 80, 90, 100), 2, 2), (daily(100, 80, 99), None, 1), (daily(100, 80), None, 0), (daily(100, 80, 101, live=True), None, 0),
])
def test_whether_a_move_lasted(bars, after, left):
    found = in_browser("return tool.lasted(given.bars, '2026-11-10');", bars=bars)
    assert (found["before"], found["after"], found["left"]) == (100, after, left)


@needs_node
def test_a_day_that_the_chart_lacks_has_no_answer():
    assert in_browser("return tool.lasted(given.bars, '2026-10-01');", bars=daily(1, 2, 3)) is None


@needs_node
def test_numbers_keep_clear_of_each_other_the_words_and_the_edges():
    places = in_browser("""const mark = (x, high, low, way) => ({ x, tips: { [-1]: high, 1: low }, way });
      return tool.spread([mark(60, 60, 150, -1), mark(60, 60, 150, -1), mark(80, 70, 200, 1), mark(82, 70, 200, 1), mark(-5, 60, 90, 1), mark(298, 100, 240, 1)], [[0, 0, 165, 30]], 24, 300, 350);""")
    assert places[4] is None
    kept = [place for place in places if place]
    assert len(kept) == 5
    for i, one in enumerate(kept):
        assert 14 <= one["x"] <= 286 and 14 <= one["y"] <= 336
        assert one["y"] - 12 > 30 or one["x"] - 12 > 165
        assert all(abs(one["x"] - other["x"]) >= 24 or abs(one["y"] - other["y"]) >= 24 for other in kept[i + 1:])


@needs_node
def test_a_heap_of_numbers_goes_beside_the_candle():
    """GoPro had three big days in one week of September 2026, on a candle that leaves no room above or below."""
    places = in_browser("""const one = { x: 150, tips: { [-1]: 20, 1: 300 }, way: -1 };
      return tool.spread([one, one, one, one], [[0, 0, 165, 30]], 24, 300, 340);""")
    assert all(places) and len({(place["x"], place["y"]) for place in places}) == 4


def test_the_card_never_writes_an_empty_part():
    """replaceChildren writes a missing part as the word null."""
    code = (ROOT / "chart_tool" / "moves.js").read_text()
    assert "].filter(Boolean))" in code.split("card.replaceChildren(...[")[1]


def test_the_biggest_of_every_stretch_of_years_are_kept():
    last = pd.Timestamp("2026-12-30")
    days = pd.bdate_range(end=last, periods=2600, freq="B")
    big_ones = [("X", day, .05 + .0001 * (i % 700)) for i, day in enumerate(days) if i % 5 == 0]
    kept = big.biggest(big_ones, last)
    assert kept == sorted(kept, key=lambda one: one[1]) and len(kept) < 80
    for years in (1, 3, 5, 9):
        within = [one for one in big_ones if one[1] > last - years * big.YEAR]
        size = sorted((one[2] for one in within), reverse=True)[:big.KEPT]
        assert sorted((one[2] for one in kept if one[1] > last - years * big.YEAR), reverse=True)[:big.KEPT] == size


def test_older_days_come_from_their_own_file(tmp_path, monkeypatch):
    """The past year's days are in the daily file, the biggest ones since 2005 in one that hardly changes."""
    past = pd.read_parquet(tool_data.PAST_MOVES_FILE) if tool_data.PAST_MOVES_FILE.exists() else None
    assert past is not None and list(past.columns) == big.COLUMNS
    recent = pd.read_csv(tool_data.SOURCES["big_moves"])
    assert past["day"].min() >= "2005-01-01" and past["day"].max() < recent["day"].min()
    assert past.groupby("ticker").size().max() < 100


def test_the_numbers_are_the_same_many_on_both_sides():
    assert f"const KEPT = {big.KEPT};" in (ROOT / "chart_tool" / "moves.js").read_text()


def test_a_leap_without_a_crowd_gets_no_number():
    """Shares that were merged look like a rise of many times, but no more money changes hands than on any other day."""
    days = pd.bdate_range("2026-01-01", periods=60)
    price, traded = pd.Series(np.where(np.arange(60) % 2, 10., 10.1), index=days), pd.Series(1e5, index=days)
    closes, volumes = pd.DataFrame({name: price for name in "ABCD"}), pd.DataFrame({name: traded for name in "ABCD"})
    closes.loc[days[50]:, ["A", "B", "C"]] *= 5
    volumes.loc[days[50], "A"] *= 100  # real news
    volumes.loc[days[50], "B"] /= 5  # merged
    closes.loc[days[50]:, "D"] *= 1.2
    volumes["D"] = 100.  # a few thousand dollars a day
    assert big.doubtful(closes, volumes).loc[days[50]].to_dict() == {"A": False, "B": True, "C": True, "D": True}
    assert {one[0] for one in big.found(closes, doubted=big.doubtful(closes, volumes))} == {"A"}
