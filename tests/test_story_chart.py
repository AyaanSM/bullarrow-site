"""The story of a stock's chart: its sentence, its marks, its bars, and where the browser puts the words."""

import json
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import big_moves as big
import story_chart as story
import story_view

ROOT = Path(__file__).resolve().parents[1]
DAYS = pd.bdate_range("2021-06-01", "2026-12-30")
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="Node isn't installed")
NO_PAYOUTS = pd.Series(dtype=float, index=pd.DatetimeIndex([]))


def prices(first, last, days=DAYS):
    """The same price until the last five years begin, then a straight way from first to last."""
    begin = days[-1] - pd.DateOffset(years=5)
    way = np.interp((days - days[0]).days, [(max(begin, days[0]) - days[0]).days, (days[-1] - days[0]).days], [first, last])
    return pd.DataFrame({"open": way, "high": way * 1.01, "low": way * .99, "close": way}, index=days)


def reports(values, key="operatingIncome", newest=None, bank=False, shares=100, **others):
    """Yearly reports 2021 to 2025, and the twelve months up to September 2026."""
    rows = [{"kind": "year", "periodEnd": f"{2021 + i}-12-31", key: value} for i, value in enumerate(values)]
    if newest is not None:
        rows.append({"kind": "ttm", "periodEnd": "2026-09-30", key: newest})
    table = pd.DataFrame(rows).assign(isBank=bank, shares=float(shares))
    for column in ("operatingIncome", "netIncome", "revenue"):
        if column not in table:
            table[column] = others.get(column, 50.0)
    return table


def told(periods, first=100, last=100, days=DAYS, value=None, payouts=NO_PAYOUTS, cards=()):
    return story.of("Acme", prices(first, last, days), payouts, prices(4000, 6000), periods, list(cards), value)


def card(day, move, found=True):
    return {"day": day, "move": move, "found": found, "short": "Company News", "title": "A title.", "text": "A text.", "url": "", "filed": "", "more": [], "note": ""}


@pytest.mark.parametrize("values, newest, last, head", [
    ([100, 110, 120, 200, 220], 250, 102, "Acme earns 2.5 times as much as five years ago. Its share price is almost the same."),
    ([100, 110, 120, 130, 140], 149, 160, "Acme earns 49% more than five years ago. Its share price rose 60%."),
    ([100, 110, 120, 130, 140], 200, 200, "Acme earns twice as much as five years ago. Its share price is twice as high."),
    ([100, 110, 120, 130, 90], 80, 20, "Acme earns 20% less than five years ago. Its share price fell 80%."),
    ([-100, 110, 120, 130, 90], 80, .5, "Acme lost money five years ago and makes a profit now. Its share price fell more than 99%."),
    ([100, 110, 120, 130, 90], -80, 100, "Acme made a profit five years ago and loses money now. Its share price is almost the same."),
    ([2, 110, 1200, 1300, 900], 2000, 100, "Acme earns $2.0 billion a year, after $2.0 million five years ago. Its share price is almost the same."),
])
def test_the_sentence_says_what_the_figures_say(values, newest, last, head):
    assert told(reports(values, newest=newest), last=last)["head"] == head


def test_without_a_profit_the_sales_tell_it():
    losing = reports([100, 110, 120, 130, 140], "revenue", 300, operatingIncome=-5, netIncome=-9)
    assert told(losing)["figure"] == "Sales" and told(losing)["head"].startswith("Acme still loses money. Its sales are 3 times as high as five years ago.")


def test_a_bank_has_net_profit():
    assert told(reports([10, 11, 12, 13, 14], "netIncome", 15, bank=True))["figure"] == "Net Profit"


def test_no_story_without_what_it_needs():
    whole = reports([100, 110, 120, 200, 220], newest=250)
    assert told(None) is None and told(whole.iloc[:0]) is None and told(whole, payouts=None) is None
    assert told(whole, days=DAYS[-300:]) is None  # one year on the market
    assert told(whole[whole["periodEnd"] < "2025-01-01"]) is None  # no report for two years
    assert told(whole[whole["periodEnd"] > "2024-01-01"]) is None  # nothing from the start of the chart


def test_what_investors_pay_and_what_it_leaves_open():
    means = told(reports([100, 110, 120, 200, 220], newest=250), value=10000)["means"]
    assert means == ("The business earns more, but investors pay less for each dollar of profit than before. At the end of 2021 they paid about $100 for each $1 of yearly "
                     "operating profit. Now they pay about $40. This doesn't say whether that is too little or too much.")
    assert told(reports([100, 110, 120, 200, 220], newest=250), value=30000)["means"] == ""  # shares that don't fit the company's value


def test_prices_are_those_that_were_paid():
    """A file that has a dividend of $5 taken off all earlier prices gives them back."""
    days = pd.bdate_range("2026-01-05", periods=4)
    paid = pd.Series([100., 100., 95., 95.], index=days)
    file = paid * [.95, .95, 1, 1]
    bars = pd.DataFrame({name: file for name in ("open", "high", "low", "close")})
    assert story.paid_prices(bars, pd.Series([5.], index=[days[2]]))["close"].round(6).tolist() == paid.tolist()
    assert story.paid_prices(bars, NO_PAYOUTS)["close"].tolist() == file.tolist()


def test_one_mark_a_year_and_it_is_the_largest():
    read = pd.DataFrame([{"ticker": "ACME", "day": "2024-05-01", "short": "New Factory", "text": "It opened a factory.", "url": "https://www.sec.gov/x"}, {"ticker": "*", "day": "2024-06-03", "short": "A Vote", "text": "", "url": "https://www.archives.gov/x"}])
    cards = [card("2021-08-02", .5), card("2023-03-01", .06), card("2023-05-01", -.2, False), card("2024-05-01", .07), card("2024-06-03", -.05)]
    whole = told(reports([100, 110, 120, 200, 220], newest=250), cards=big.by_hand(cards, read))
    assert [(one["day"], one["known"], one["short"]) for one in whole["marks"]] == [("2023-05-01", False, "Company News"), ("2024-05-01", True, "New Factory")]
    assert whole["marks"][1]["text"] == "It opened a factory." and whole["marks"][0]["text"] == "A title. A text."
    assert whole["days"][2]["short"] == "New Factory"  # the same words in the list of all days
    assert len(whole["days"]) == 4  # the day before the chart begins isn't there


def test_the_newest_twelve_months_get_a_bar_with_room_beside_it():
    bars = told(reports([100, 110, 120, 200, 220], newest=250))["bars"]
    assert [value for _, value, _ in bars] == [100, 110, 120, 200, 220, 250] and bars[-1][2]
    close = reports([100, 110, 120, 200, 220], newest=250)
    close.loc[close["kind"].eq("ttm"), "periodEnd"] = "2026-03-31"
    assert [value for _, value, _ in told(close)["bars"]] == [100, 110, 120, 200, 250]


def test_an_index_says_how_deep_it_fell_and_when_it_was_back():
    days = pd.bdate_range("2021-06-01", "2026-12-30")
    closes = pd.Series(100., index=days)
    closes["2021-11-19"] = 125  # the high is from before the chart
    closes["2022-10-12"], closes["2024-03-01":] = 75, 126
    bars = pd.DataFrame({name: closes for name in ("open", "high", "low", "close")})
    whole = story.of_index("S&P 500", bars, "Average Stock", prices(100, 110, days), [card("2022-10-12", -.25)], True)
    assert whole["head"] == "The S&P 500 rose 26% in five years. On the way it fell 40%."
    assert whole["means"] == ("With every company counted the same, it rose 10%. So the largest companies did better than the rest. The deepest fall went from November 19, 2021 "
                              "to October 12, 2022. It was back at its old high on March 1, 2024.")
    assert [value for _, value, _ in whole["bars"]] == [0, 0, .26, 0, 0] and whole["bars"][-1][2]
    assert story.of_index("Dow", bars["2024":], "S&P 500", prices(100, 110, days), []) is None


def test_a_day_of_the_whole_market_only_helps_where_nothing_is_known():
    vote = pd.DataFrame([{"ticker": "*", "day": "2024-11-06", "short": "A Vote", "text": "People voted.", "url": "https://www.archives.gov/x"}])
    known, unknown = big.by_hand([card("2024-11-06", .1), card("2024-11-06", .1, False)], vote)
    assert known["short"] == "Company News" and unknown["short"] == "A Vote" and unknown["found"] and unknown["link"] == "Read the Announcement" and big.NO_PROOF in unknown["note"]


def test_days_read_by_hand_have_their_filing():
    days = pd.read_csv(ROOT / "data" / "story_days.csv", dtype=str)
    assert not days.duplicated(["ticker", "day"]).any() and not days.isna().any().any()
    assert days["url"].str.match(r"https://www\.(sec\.gov/(?:Archives|files/litigation/complaints)|apple\.com/newsroom|archives\.gov|bls\.gov/news\.release/archives|federalregister\.gov/documents|whitehouse\.gov/(?:presidential-actions|releases)|govinfo\.gov/content|nsa\.gov/Press-Room|eia\.gov/todayinenergy|boj\.or\.jp/en/mopo|gov\.uk/government|federalreserve\.gov/(?:monetarypolicy|newsevents/speech))/").all()  # only the source itself
    assert (days["short"].str.len() <= 26).all() and not days["text"].str.contains("—").any()


def test_the_page_escapes_what_it_shows(monkeypatch):
    seen = []
    monkeypatch.setattr(story_view.st, "html", lambda text, **_: seen.append(text))
    whole = told(reports([100, 110, 120, 200, 220], newest=250), cards=[card("2024-05-01", .07, False)])
    story_view.draw({**whole, "head": 'A "<b>" earns more.'}, False)
    page = "".join(seen)
    assert "<b>" not in page and "&lt;b&gt;" in page and "without a Known Reason" in page
    assert json.loads(unescape(re.search(r'data-story="([^"]*)"', page)[1]))["figure"] == "Operating Profit"


@needs_node
def test_a_marked_stretch_says_what_it_would_be_without_its_big_days():
    """Up from 100 to 200 in four weeks, back to 90, up to 120. The fall has one day of -50%, and 200 to 90 is -55%, so -10% is left without it."""
    weeks = [[7 * i, 0, 0, 0, close] for i, close in enumerate([110, 150, 180, 200, 90, 120], 1)]
    days = [{"day": "1970-02-02", "move": -.5}, {"day": "1970-01-10", "move": .2}]
    whole = {"from": 0, "to": 42, "first": 100, "week": weeks, "market": [[7 * i, 100 + i] for i in range(1, 7)], "days": days, "bars": [[1, 5, False], [40, 9, False]]}
    code = (ROOT / "visitor_tools" / "story.js").read_text()
    run = f"""
      globalThis.window = globalThis; globalThis.matchMedia = () => ({{ matches: false }}); globalThis.requestAnimationFrame = () => {{}};
      globalThis.MutationObserver = class {{ observe() {{}} disconnect() {{}} }}; globalThis.document = {{ body: null, querySelectorAll: () => [] }};
      {code}
      const story = {json.dumps(whole)}, {{ between, largest }} = window.offherdStory, fall = largest(story, -1), rise = largest(story, 1);
      console.log(JSON.stringify({{ fall, rise, down: between(story, ...fall), all: between(story, 0, 6) }}));"""
    out = json.loads(subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout)
    assert (out["fall"], out["rise"]) == ([4, 5], [0, 4])
    assert out["down"]["change"] == pytest.approx(-.55) and out["down"]["without"] == pytest.approx(-.1) and [one["day"] for one in out["down"]["days"]] == ["1970-02-02"]
    assert out["down"]["market"] == pytest.approx(105 / 104 - 1) and not out["down"]["bars"][1:]
    assert out["all"]["change"] == pytest.approx(.2) and len(out["all"]["days"]) == 2 and len(out["all"]["bars"]) == 2


@needs_node
def test_a_shorter_time_has_its_own_sentence_and_marks():
    """Twelve months out of five years: from 200 to 150 with a day of -50%, so without it the price would have risen."""
    whole = {"name": "Acme", "from": 18990, "to": 20816, "last": 150, "first": 100, "day": [[day, 0, 0, 0, 200 if day < 20600 else 150] for day in range(20452, 20817)], "week": [], "month": [],
             "marketDay": [[day, 100 + (day - 20452) / 10] for day in range(20452, 20817)], "market": [], "bars": [[20454, 5, False]],
             "days": [{"day": "2022-04-20", "move": -.3}, {"day": "2026-05-26", "move": -.5}]}
    code = (ROOT / "visitor_tools" / "story.js").read_text()
    run = f"""
      globalThis.window = globalThis; globalThis.matchMedia = () => ({{ matches: false }}); globalThis.requestAnimationFrame = () => {{}};
      globalThis.MutationObserver = class {{ observe() {{}} disconnect() {{}} }}; globalThis.document = {{ body: null, querySelectorAll: () => [] }};
      {code}
      const {{ week, day, month, market, beside, ...rest }} = window.offherdStory.lately({json.dumps(whole)}, 12);
      console.log(JSON.stringify(rest));"""
    out = json.loads(subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout)
    assert out["head"] == "Acme fell 25% in one year. The S&P 500 rose 36%." and [one["day"] for one in out["marks"]] == ["2026-05-26"] and out["bars"] == []
    assert out["means"] == "One big day was part of it. Without it, the price would have risen 50%."


@needs_node
def test_the_browser_puts_dividends_back_as_the_page_does():
    """Averages are worked out in the browser, on the prices that the candles show."""
    days = pd.bdate_range("2026-01-01", periods=60)
    bars = pd.DataFrame({name: [50 + i / 3 for i in range(60)] for name in ("open", "high", "low", "close")}, index=days)
    paid = pd.Series({days[20]: 1.5, days[45]: .8})
    sent = [{"timestamp": int(day.timestamp() * 1000) + 52_200_000, **row} for day, row in zip(days, bars.to_dict("records"))]
    code = (ROOT / "visitor_tools" / "story.js").read_text()
    run = f"""
      globalThis.window = globalThis; globalThis.matchMedia = () => ({{ matches: false }}); globalThis.requestAnimationFrame = () => {{}};
      globalThis.MutationObserver = class {{ observe() {{}} disconnect() {{}} }}; globalThis.document = {{ body: null, querySelectorAll: () => [] }};
      {code}
      const {{ asPaid, shares, apart }} = window.offherdStory;
      console.log(JSON.stringify([asPaid({json.dumps(sent)}, {json.dumps([[f"{day:%Y-%m-%d}", amount] for day, amount in paid.items()])}).map((bar) => bar.close), shares(-.42, .25).map((one) => Math.round(one * 100)), apart([{{ at: 100 }}, {{ at: 102 }}, {{ at: 290 }}], 20, 300).map((one) => one.at)]));"""
    closes, shares, places = json.loads(subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout)
    assert closes == pytest.approx(story.paid_prices(bars, paid)["close"].tolist())
    assert shares == [-40, -20, 0, 20] and places == [100, 138, 290]


@needs_node
def test_words_never_cover_each_other():
    """Marks close together: each gets a place, the words of one never lie on another, and on phones the circles stay apart."""
    code = (ROOT / "visitor_tools" / "story.js").read_text()
    run = """
      globalThis.window = globalThis; globalThis.matchMedia = () => ({ matches: false }); globalThis.requestAnimationFrame = () => {};
      globalThis.MutationObserver = class { observe() {} disconnect() {} }; globalThis.document = { body: null, querySelectorAll: () => [] };
      """ + code + """
      const marks = [100, 190, 230, 250, 700].map((x) => ({ x, high: 200, low: 260, wide: 150 }));
      const walls = Array.from({ length: 80 }, (_, i) => [i * 10, 200, i * 10 + 10, 260]);
      const { arrange, stack, steps } = window.offherdStory;
      console.log(JSON.stringify({ wide: arrange(marks, walls, 800, 8, 380), phone: stack(marks, 8, 312), steps: steps(0, 140) }));"""
    out = json.loads(subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout)
    boxes = []
    for x, spot in zip([100, 190, 230, 250, 700], out["wide"]):
        more = 158 if "left" in spot else 2
        boxes.append((x - 11 - more, spot["y"] - 20, x + 13, spot["y"] + 24) if spot.get("left") else (x - 13, spot["y"] - 20, x + 11 + more, spot["y"] + 24))
    assert not [1 for i, a in enumerate(boxes) for b in boxes[:i] if a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]]
    phone = list(zip([100, 190, 230, 250, 700], (spot["y"] for spot in out["phone"])))
    assert all(abs(a[0] - b[0]) >= 26 or abs(a[1] - b[1]) >= 26 for i, a in enumerate(phone) for b in phone[:i])
    assert out["steps"] == [50, 100]
