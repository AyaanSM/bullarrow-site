"""Checks for the chart tool: its indicators against the same math in pandas, its bars, and what Python sends it.

The indicators run in the browser, so these tests run them with Node and are skipped where it isn't installed.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import chart_tool
import countries
import fetch_bars
import charts_view
import price_bars
import price_signals as signals
import site_chart
import small_candles

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="Node isn't installed")
OPENING = 13 * 3600 + 1800  # 9:30 in New York in summer, as seconds after midnight UTC


def in_browser(code, file="indicators.js", **values):
    """Runs JavaScript with one of the chart's files loaded and returns its answer."""
    script = f"""
import {{ readFileSync }} from "node:fs";
const tool = await import({json.dumps((ROOT / "chart_tool" / file).as_uri())});
const given = JSON.parse(readFileSync(0));
console.log(JSON.stringify((() => {{ {code} }})()));
"""
    done = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(values), capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def bars(count=300):
    random = np.random.default_rng(3)
    close = 100 + random.normal(0, 1.5, count).cumsum()
    start = np.r_[close[0], close[:-1]] + random.normal(0, 0.5, count)
    days = pd.bdate_range("2025-01-01", periods=count, name="date")
    return pd.DataFrame({
        "open": start, "high": np.maximum(start, close) + random.uniform(0, 1, count), "low": np.minimum(start, close) - random.uniform(0, 1, count),
        "close": close, "volume": random.integers(1000, 9000, count).astype(float),
    }, index=days)


def for_browser(table):
    stamps = [second * 1000 for second in chart_tool.seconds(table.index)]
    return [{"timestamp": stamp, **row} for stamp, row in zip(stamps, table.to_dict("records"))]


def indicator(name, table, settings):
    rows = in_browser("return tool.INDICATORS[given.name].calc(given.bars, given.settings);", name=name, bars=for_browser(table), settings=settings)
    return pd.DataFrame(rows, index=table.index)


def same(measured, expected, tolerance=1e-6):
    """Equal wherever either has a value."""
    np.testing.assert_allclose(measured.to_numpy(dtype=float), expected.to_numpy(dtype=float), rtol=tolerance, atol=1e-7)


def seeded(values, count, alpha):
    """An average with weight alpha for each new value, starting from a simple average."""
    known = values.dropna()
    first = known.iloc[:count].mean()
    rest = pd.concat([pd.Series([first], index=[known.index[count - 1]]), known.iloc[count:]])
    return rest.ewm(alpha=alpha, adjust=False).mean().reindex(values.index)


def true_range(table):
    before = table["close"].shift()
    return pd.concat([table["high"] - table["low"], (table["high"] - before).abs(), (table["low"] - before).abs()], axis=1).max(axis=1)


@needs_node
def test_averages_and_bands():
    table = bars()
    close = table["close"]
    same(indicator("SMA", table, [50])["sma"], close.rolling(50).mean())
    same(indicator("EMA", table, [20])["ema"], seeded(close, 20, 2 / 21))
    same(indicator("WMA", table, [20])["wma"], close.rolling(20).apply(lambda v: np.average(v, weights=np.arange(1, 21))))
    band = indicator("BOLLINGER", table, [20, 2])
    same(band["top"], close.rolling(20).mean() + 2 * close.rolling(20).std(ddof=0))
    same(band["bottom"], close.rolling(20).mean() - 2 * close.rolling(20).std(ddof=0))
    channel = indicator("DONCHIAN", table, [20])
    same(channel["top"], table["high"].rolling(20).max())
    same(channel["bottom"], table["low"].rolling(20).min())
    same(indicator("KELTNER", table, [20, 2, 10])["top"], seeded(close, 20, 2 / 21) + 2 * seeded(true_range(table), 10, 1 / 10))


@needs_node
def test_indicators_below_the_price():
    table = bars()
    close, high, low = table["close"], table["high"], table["low"]
    same(indicator("ATR", table, [14])["atr"], seeded(true_range(table), 14, 1 / 14))
    moves = close.diff()
    up, down = seeded(moves.clip(lower=0), 14, 1 / 14), seeded(-moves.clip(upper=0), 14, 1 / 14)
    strength = indicator("RSI", table, [14])["rsi"]
    same(strength, 100 * up / (up + down))
    # The screens start their average differently, which stops mattering after enough bars
    assert strength.iloc[-1] == pytest.approx(signals.relative_strength_index(close.to_frame("A"))["A"], abs=0.01)

    trend = indicator("MACD", table, [12, 26, 9])
    macd = seeded(close, 12, 2 / 13) - seeded(close, 26, 2 / 27)
    same(trend["macd"], macd)
    same(trend["signal"], seeded(macd, 9, 0.2))
    same(trend["gap"], macd - seeded(macd, 9, 0.2))

    top, bottom = high.rolling(14).max(), low.rolling(14).min()
    k = (100 * (close - bottom) / (top - bottom)).rolling(3).mean()
    stochastic = indicator("STOCHASTIC", table, [14, 3, 3])
    same(stochastic["k"], k)
    same(stochastic["d"], k.rolling(3).mean())
    same(indicator("WILLIAMS", table, [14])["r"], -100 * (top - close) / (top - bottom))
    same(indicator("ROC", table, [12])["roc"], 100 * close.pct_change(12))

    middle = (high + low + close) / 3
    spread = middle.rolling(20).apply(lambda v: np.abs(v - v.mean()).mean())
    same(indicator("CCI", table, [20])["cci"], (middle - middle.rolling(20).mean()) / (0.015 * spread))
    flow, way = middle * table["volume"], middle.diff()
    gained, lost = (flow.where(way.isna() | (way > 0), 0).where(way.notna()).rolling(14).sum(), flow.where(way.isna() | (way < 0), 0).where(way.notna()).rolling(14).sum())
    same(indicator("MFI", table, [14])["mfi"], 100 * gained / (gained + lost))
    same(indicator("OBV", table, [])["obv"], (np.sign(moves).fillna(0) * table["volume"]).cumsum())

    lowest, highest = strength.rolling(14).min(), strength.rolling(14).max()
    fast = (100 * (strength - lowest) / (highest - lowest)).rolling(3).mean()
    quick = indicator("STOCHRSI", table, [14, 14, 3])
    same(quick["k"], fast)
    same(quick["d"], fast.rolling(3).mean())
    recent = indicator("AROON", table, [25])
    same(recent["up"], high.rolling(26).apply(lambda v: 4 * (25 - np.argmax(v[::-1])), raw=True))
    same(recent["down"], low.rolling(26).apply(lambda v: 4 * (25 - np.argmin(v[::-1])), raw=True))
    inside = (2 * close - high - low) / (high - low) * table["volume"]
    same(indicator("CMF", table, [20])["cmf"], inside.rolling(20).sum() / table["volume"].rolling(20).sum())

    rise, fall = high.diff(), -low.diff()
    size = seeded(true_range(table).where(moves.notna()), 14, 1 / 14)
    plus = 100 * seeded(rise.where((rise > fall) & (rise > 0), 0).where(moves.notna()), 14, 1 / 14) / size
    minus = 100 * seeded(fall.where((fall > rise) & (fall > 0), 0).where(moves.notna()), 14, 1 / 14) / size
    direction = indicator("ADX", table, [14])
    same(direction["up"], plus)
    same(direction["adx"], seeded(100 * (plus - minus).abs() / (plus + minus), 14, 1 / 14))


@needs_node
def test_trailing_stops_stay_on_their_side():
    table = bars()
    stop = indicator("SUPERTREND", table, [10, 3])
    rising = stop["up"].notna()
    assert not (rising & stop["down"].notna()).any()
    assert (stop["up"][rising] <= table["close"][rising] + 1e-9).all()
    falling = stop["down"].notna()
    assert falling.any() and (stop["down"][falling] >= table["close"][falling] - 1e-9).all()
    held = rising & rising.shift(fill_value=False)
    assert (stop["up"].diff()[held] >= -1e-9).all()  # it never gives ground while the trend lasts

    dots = indicator("PARABOLIC", table, [0.02, 0.2])["sar"].iloc[1:]
    outside = (dots <= table["low"].iloc[1:] + 1e-9) | (dots >= table["high"].iloc[1:] - 1e-9)
    assert outside.all()


@needs_node
def test_ichimoku_cloud_is_drawn_ahead():
    table = bars()
    cloud = indicator("ICHIMOKU", table, [9, 26, 52])
    middle = lambda count: (table["high"].rolling(count).max() + table["low"].rolling(count).min()) / 2
    same(cloud["base"], middle(26))
    same(cloud["spanA"], ((middle(9) + middle(26)) / 2).shift(25))
    same(cloud["spanB"], middle(52).shift(25))


def within_day(days=2):
    """Fifteen-minute bars from 9:30 to 16:00, New York time."""
    index = pd.DatetimeIndex([
        day + pd.Timedelta(minutes=570 + 15 * step) for day in pd.bdate_range("2026-07-01", periods=days) for step in range(26)
    ], name="date").tz_localize("America/New_York")
    return bars(len(index)).set_axis(index)


@needs_node
def test_vwap_starts_over_each_day():
    table = within_day()
    middle = (table["high"] + table["low"] + table["close"]) / 3
    day = table.index.date
    expected = (middle * table["volume"]).groupby(day).cumsum() / table["volume"].groupby(day).cumsum()
    same(indicator("VWAP", table, [])["vwap"], expected)
    daily = bars()
    month = daily.index.strftime("%Y-%m")
    middle = (daily["high"] + daily["low"] + daily["close"]) / 3
    same(indicator("VWAP", daily, [])["vwap"], (middle * daily["volume"]).groupby(month).cumsum() / daily["volume"].groupby(month).cumsum())


def grouped(table, period):
    return pd.DataFrame(in_browser("return tool.group(given.bars, given.period);", bars=for_browser(table), period=period))


@needs_node
@pytest.mark.parametrize("period, rule", [("W", "W-FRI"), ("M", "M")])
def test_daily_bars_join_into_weeks_and_months(period, rule):
    table = bars()
    expected = table.groupby(table.index.to_period(rule)).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    out = grouped(table, period)
    same(out[list(expected)], expected)
    first = pd.to_datetime(out["timestamp"], unit="ms", utc=True).dt.tz_convert("America/New_York").dt.date
    assert first.tolist() == table.index.to_series().groupby(table.index.to_period(rule)).first().dt.date.tolist()


@needs_node
def test_small_bars_join_into_hours_from_the_opening():
    table = within_day()
    out = grouped(table, "1h")
    assert len(out) == 14  # six whole hours and a half one, twice
    assert out["close"].iloc[0] == table["close"].iloc[3] and out["open"].iloc[1] == table["open"].iloc[4]
    assert out["close"].iloc[6] == table["close"].iloc[25] and out["volume"].iloc[6] == table["volume"].iloc[24:26].sum()
    # A stock that didn't trade in the first quarter hour keeps the same hours
    late = grouped(table.iloc[1:], "1h")
    assert late["close"].tolist() == out["close"].tolist()


@needs_node
def test_indian_half_hours_start_at_a_quarter_past_nine():
    first = pd.Timestamp("2026-12-24 09:15", tz="Asia/Kolkata")
    stamps = [int((first + pd.Timedelta(minutes=15 * i)).timestamp() * 1000) for i in range(1, 6)]  # the first quarter hour is missing
    closes = in_browser("return tool.group(given.bars, '30m', 15 * 60e3).map(bar => bar.close);", bars=[
        {"timestamp": stamp, "open": i, "high": i, "low": i, "close": i, "volume": 1} for i, stamp in enumerate(stamps, 1)
    ])
    assert closes == [1, 3, 5]


@needs_node
def test_a_compared_stock_uses_its_last_close_by_the_end_of_each_bar():
    closes = in_browser(
        "return tool.alignCloses(given.bars, given.other).map(v => v ?? null);",
        bars=[{"timestamp": stamp} for stamp in (10, 20, 30, 40)], other=[{"timestamp": 21, "close": 1}, {"timestamp": 29, "close": 2}, {"timestamp": 41, "close": 3}],
    )
    assert closes == [None, 2, 2, 3]


@needs_node
def test_every_indicator_copes_with_a_new_listing():
    for count in (1, 2, 5):
        lengths = in_browser(
            "return Object.values(tool.INDICATORS).map(spec => spec.calc(given.bars, spec.settings.map(s => s.value)).length);", bars=for_browser(bars(count)),
        )
        assert set(lengths) == {count}


def test_bars_are_packed_for_the_browser():
    table = bars(3)
    packed = chart_tool.pack(table)
    assert np.cumsum(packed["c"]).tolist() == (table["close"] * 10_000).round().astype(int).tolist() and set(packed) == set("tohlcv")
    assert pd.Timestamp(packed["t"][0], unit="s", tz="America/New_York") == pd.Timestamp("2025-01-01 09:30", tz="America/New_York")
    assert chart_tool.seconds(pd.DatetimeIndex(["2026-07-01"]))[0] % 86400 == OPENING
    assert chart_tool.seconds(pd.DatetimeIndex(["2026-07-01"]), countries.INDIA)[0] % 86400 == 3 * 3600 + 45 * 60  # 9:15 in India
    assert chart_tool.pack(pd.DataFrame()) is None


@needs_node
def test_the_browser_reads_the_bars_that_python_packed():
    table, source = bars(40).round(4), (ROOT / "chart_tool" / "chart.js").read_text()
    readers = "\n".join(re.search(rf"^function {name}\(.*?^}}", source, re.M | re.S)[0] for name in ("fromSteps", "unpack", "unpackCloses"))
    code = f"const PRICE_UNIT = {chart_tool.UNITS};\n{readers}\nreturn [unpack(given.packed), unpackCloses(given.packed), unpack(null)];"
    full, closes, nothing = in_browser(code, packed=chart_tool.pack(table))
    assert full == for_browser(table) and closes == [{"timestamp": bar["timestamp"], "close": bar["close"]} for bar in for_browser(table)] and nothing == []


def test_the_library_keeps_its_license():
    notice = (ROOT / "chart_tool" / "LICENSE-klinecharts").read_text()
    assert "KLineChart" in notice and "TradingView" in notice and "Apache License" in notice


def test_a_price_on_its_average_is_called_level():
    facts = {"last": 10.0, "belowHigh": 0.1, "fullYear": True, "over50": 0.001, "over200": -0.1}
    assert "level with its 50-day average and 10% below its 200-day average" in charts_view.facts_line(facts, "A")


def test_every_chart_on_the_site_can_find_its_symbols():
    from streamlit.testing.v1 import AppTest

    def page():
        import pandas as pd
        import look
        import site_chart
        colors = look.colors(False)
        assert site_chart.stock("AAPL", colors, "one") and not site_chart.stock("NOT-A-STOCK", colors, "none")
        assert site_chart.compare(["SPY", "QQQ", "SPY"], colors, "several")
        site_chart.lines(pd.DataFrame({"Fund": [1.0, 2], "Market": [1.0, None]}, index=pd.to_datetime(["2026-01-02", "2026-01-05"])), colors, "values", unit="%", together=False, candles=True)
        assert len(set(site_chart.line_colors(13, colors))) == 13

    app = AppTest.from_function(page, default_timeout=60).run()
    assert not app.exception


def test_candles_from_closing_values_make_nothing_up():
    days = pd.bdate_range("2026-01-05", periods=10, name="date")  # two whole weeks
    closes = [100, 104, 98, 101, 103, 103, 99, 97, 102, 105]
    made = in_browser("return [tool.fromCloses(given.bars), tool.group(tool.fromCloses(given.bars), 'W')];",
                      bars=[{"timestamp": second * 1000, "close": close} for second, close in zip(chart_tool.seconds(days), closes)])
    daily, weekly = [[(bar["open"], bar["high"], bar["low"], bar["close"]) for bar in bars] for bars in made]
    assert daily[:3] == [(100, 100, 100, 100), (100, 104, 100, 104), (104, 104, 98, 98)]
    assert weekly == [(100, 104, 98, 103), (103, 105, 97, 105)]


def test_money_that_was_added_is_no_gain():
    days = pd.bdate_range("2026-01-05", periods=5, name="date")  # one week
    closes, flows = [100, 102, 153, 151, 131], [100, 0, 50, 0, -20]  # 50 more on Wednesday, and 20 taken out on Friday
    daily, weekly = in_browser("const made = tool.fromCloses(given.bars, given.flows); return [made, tool.group(made, 'W')];", flows=flows,
                               bars=[{"timestamp": second * 1000, "close": close} for second, close in zip(chart_tool.seconds(days), closes)])
    of = lambda bar: (bar["open"], bar["high"], bar["low"], bar["close"])
    assert [of(bar)[::3] for bar in daily] == [(100, 100), (100, 102), (152, 153), (153, 151), (131, 131)]
    assert [of(bar) for bar in weekly] == [(130, 133, 130, 131)]  # a gain of 1 in the week, and not of 31


def test_grouped_candles_join_and_keep_the_extremes():
    values = [10, 12, 9, 11, 14, 13, 15]
    found = small_candles.grouped(values, 3)
    assert found == [(0, 2, 10, 12, 9, 9), (2, 4, 9, 14, 9, 14), (4, 6, 14, 15, 13, 15)]
    assert [(a, b) for a, b, *_ in small_candles.grouped(values, 4)] == [(0, 2), (2, 4), (4, 6)] and len(small_candles.grouped(values, 40)) == 6
    drawn = small_candles.stretched(values, "#08804f", "#cf2b2b", most=3, faded=2)
    assert drawn.count("<rect") == 3 and drawn.count('fill="#cf2b2b"') == 1 and drawn.count("opacity") == 1
    assert "nan" not in small_candles.stretched([5, 5], "#08804f", "#cf2b2b")


def test_candles_in_the_browser_are_the_same():
    code = re.search(r"  const candles = \(values, most\) => \{.*?\n  \};\n", (ROOT / "visitor_tools/tools.js").read_text(), re.S)[0]
    values = [10, 12, 9, 11, 14, 13, 15, 8]
    found = in_browser(f"{code}\nreturn candles(given.values, 3);", values=values)
    assert [(one["from"], one["to"], one["open"], one["high"], one["low"], one["close"]) for one in found] == small_candles.grouped(values, 3)


def test_small_candles_agree_with_the_closes():
    closes = np.r_[[50.0], bars(260)["close"]]
    prices = pd.DataFrame({"OLD": closes, "NEW": np.where(np.arange(261) < 203, np.nan, closes), "NONE": np.nan}, index=pd.bdate_range("2025-01-01", periods=261))
    first, high, low, last = small_candles.candles(prices)
    weeks = closes[1:].reshape(52, 5)
    before = closes[:-1:5]
    assert np.allclose(last[:, 0], weeks[:, -1]) and np.allclose(first[:, 0], before)
    assert np.allclose(high[:, 0], np.maximum(weeks.max(axis=1), before)) and np.allclose(low[:, 0], np.minimum(weeks.min(axis=1), before))
    assert np.isnan(last[:40, 1]).all() and first[40, 1] == closes[203] and first[41, 1] == closes[205]

    found = small_candles.pictures(prices, ["OLD", "NEW", "NONE", "UNKNOWN"], "#08804f", "#cf2b2b")
    assert list(found) == ["OLD", "NEW"]
    from urllib.parse import unquote
    from xml.etree import ElementTree
    drawing = ElementTree.fromstring(unquote(found["NEW"].split(",", 1)[1]))
    wicks = [group[0].get("d") for group in drawing]
    assert sum(d.count("M") for d in wicks) == 12 and "nan" not in found["NEW"]  # twelve weeks of prices
    assert small_candles.pictures(prices.head(3), ["OLD"], "#000", "#fff") == {}


def test_old_split_prices_keep_their_detail(tmp_path):
    table = pd.DataFrame({"ticker": "A", "date": pd.to_datetime(["1980-12-12", "1980-12-15", "2026-12-24"]), "open": [0.0981, 0.0934, 345.671], "high": [0.0985, 0.0934, 346.0],
                          "low": [0.0981, 0.0929, 340.0], "close": [0.0982, 0.093, 345.67], "volume": 10.0})
    price_bars.save(table, tmp_path / "bars.parquet")
    back = price_bars.read(tmp_path / "bars.parquet", "A")
    assert back["close"].tolist() == pytest.approx([0.0982, 0.093, 345.67]) and back["open"].iloc[-1] == pytest.approx(345.67)
    assert price_bars.last_day(tmp_path / "bars.parquet") == pd.Timestamp("2026-12-24")


def test_a_chart_offers_its_markets_to_pick_from():
    from streamlit.testing.v1 import AppTest

    import market_groups
    import site_chart

    choices = site_chart.market_choices("us", "sectors")
    assert list(choices) == ["Indexes", "Sectors"] and choices["Sectors"]["XLK"] == "Technology"
    assert set(site_chart.MENU_TITLES) <= set(market_groups.GROUPS)

    def page():
        import look
        import site_chart

        colors, choices = look.colors(False), site_chart.market_choices()
        assert site_chart.stock("XLK", colors, "one", change=print, choices=choices)
        assert site_chart.compare(["XLK", "XLE"], colors, "group", choices={"Sectors": {"sectors": "All Sectors"}}, chosen="sectors", pick=print)

    app = AppTest.from_function(page, default_timeout=60).run()
    assert not app.exception


@needs_node
def test_gains_count_from_the_close_before_the_range():
    code = "const bars = given.days.map(day => ({ timestamp: Date.parse(day + 'T14:30Z') })); return tool.startOfRange(bars, Date.parse(given.since), given.wide, given.days_only);"
    days = ["2025-12-23", "2025-12-24", "2025-12-26", "2025-12-29"]
    assert in_browser(code, days=days, since="2025-12-24T13:30Z", wide=False, days_only=False) == 1  # an hour off, as in summer
    assert in_browser(code, days=days, since="2025-12-25T14:30Z", wide=False, days_only=False) == 1
    assert in_browser(code, days=days, since="2025-12-29T00:00Z", wide=False, days_only=True) == 2
    weeks = ["2025-12-15", "2025-12-22", "2025-12-29"]
    assert in_browser(code, days=weeks, since="2025-12-24T14:30Z", wide=True, days_only=False) == 0
    assert in_browser(code, days=weeks, since="2025-12-26T14:30Z", wide=True, days_only=False) == 1
    assert in_browser(code, days=weeks, since="2020-01-01T14:30Z", wide=True, days_only=False) == 0


@needs_node
def test_a_page_and_a_visitor_can_set_the_chart_type(tmp_path):
    joined = tmp_path / "chart.mjs"
    joined.write_text("const KLine = {};\n" + "\n".join((ROOT / "chart_tool" / name).read_text() for name in ("indicators.js", "figures.js", "chart.js")))
    code = """
const { cleanLayout } = await import(process.argv[1]);
const page = start => cleanLayout(start, undefined, false);
const types = [cleanLayout(null, page({})), cleanLayout(null, page({ type: 'line' })), cleanLayout({ type: 'line' }, page({})),
  cleanLayout({ type: 'candles' }, page({ type: 'line' })), cleanLayout({ type: 'area', picked: true }, page({ type: 'line' }))].map(layout => layout.type);
console.log(JSON.stringify(types));
"""
    done = subprocess.run(["node", "--input-type=module", "-e", code, joined.as_uri()], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    # Candles, unless the page compares lines or the visitor picked a type. A type saved without a pick doesn't count.
    assert json.loads(done.stdout) == ["candles", "line", "candles", "line", "area"]


@needs_node
def test_compared_gains_count_from_the_close_that_the_sums_use(tmp_path):
    """A month's bar ends weeks after the first day on file, so a gain over all years once missed the first weeks."""
    joined = tmp_path / "chart.mjs"
    joined.write_text("const KLine = {};\n" + "\n".join((ROOT / "chart_tool" / name).read_text() for name in ("indicators.js", "figures.js", "chart.js")))
    code = """
const { ChartTool } = await import(process.argv[1]);
const day = (date, close) => ({ timestamp: Date.parse(`${date}T14:30Z`), close });
const daily = [day('2026-01-05', 10), day('2026-01-30', 20), day('2026-02-02', 25), day('2026-02-27', 30), day('2026-03-02', 40), day('2026-03-31', 60)];
const tool = Object.assign(Object.create(ChartTool.prototype), {
  options: { rebase: true }, daily, intraday: [], moved: false, rangeStart: 0, layout: { period: 'M', range: 'All', compare: ['OLD', 'NEW'] },
  bars: [day('2026-01-05', 20), day('2026-02-02', 30), day('2026-03-02', 60)], chart: { getVisibleRange: () => ({ realFrom: 0.4 }) },
  others: { OLD: { daily: [day('2025-06-02', 1), day('2026-01-05', 4), day('2026-01-30', 5), day('2026-03-31', 8)] }, NEW: { daily: [day('2026-02-10', 50), day('2026-03-31', 75)] } } });
const gains = () => [tool.closeAt(2) / tool.baseClose().close - 1, ...['OLD', 'NEW'].map(ticker => { const { closes, start, begins } = tool.compareLine(ticker, 'daily'); return [closes[2] / start - 1, begins && new Date(begins).toISOString().slice(0, 10)]; })];
const all = gains();
tool.moved = true; // February is the first bar on show then
console.log(JSON.stringify([all, gains()]));
"""
    done = subprocess.run(["node", "--input-type=module", "-e", code, joined.as_uri()], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    everything, moved = json.loads(done.stdout)
    assert everything == [pytest.approx(5), [pytest.approx(1), None], [pytest.approx(0.5), "2026-02-10"]]  # a stock with a shorter past says since when
    assert moved == [pytest.approx(60 / 25 - 1), [pytest.approx(8 / 5 - 1), None], [pytest.approx(0.5), "2026-02-10"]]


def test_a_phone_starts_with_candles_wide_enough_to_see():
    """Six months of daily candles look like thin lines there. A visitor who picks them still gets them."""
    code = (ROOT / "chart_tool/chart.js").read_text()
    assert "=== '6M' && !this.layout.ranged) this.layout.range = '3M'" in code
    assert "this.layout.ranged = true; this.showRange(key)" in code and "if (saved.ranged === true) layout.ranged = true" in code


def test_a_broken_day_is_left_out():
    days = pd.bdate_range("2025-07-21", periods=5)
    broken, crash, split = [98.0, 99, 0.99, 100, 101], [98.0, 99, 0.9, 0.8, 0.9], [0.05, 0.05, 0.05, 3, 3]
    bars = pd.concat([pd.DataFrame({"ticker": name, "date": days, "close": closes}) for name, closes in (("A", broken), ("B", crash), ("C", split))])
    left = fetch_bars.drop_broken_days(bars.sort_values("date", ignore_index=True))
    assert left["ticker"].value_counts().to_dict() == {"A": 4, "B": 5, "C": 5}
    assert days[2] not in set(left.loc[left["ticker"] == "A", "date"])


def priced(*rows):
    """Bars from (day, high, low, close)."""
    return [{"timestamp": int(pd.Timestamp(f"{day}T14:30Z").timestamp() * 1000), "high": high, "low": low, "close": close} for day, high, low, close in rows]


@needs_node
def test_what_happened_in_the_time_on_show():
    code = "const out = tool.happened(given.bars, 0, given.bars.length - 1, given.after); return out && [out.change, out.high.high, out.low.low, out.fall, out.top && out.top.high, out.bottom && out.bottom.low];"
    week = priced(("2026-01-05", 104, 99, 100), ("2026-01-06", 110, 101, 108), ("2026-01-07", 109, 88, 90), ("2026-01-08", 130, 89, 120))
    assert in_browser(code, "desk.js", bars=week, after=False) == [pytest.approx(0.2), 130, 88, pytest.approx(88 / 110 - 1), 110, 88]  # the last day's low may have come before its high
    assert in_browser(code, "desk.js", bars=priced(("2026-01-05", 300, 1, 100), ("2026-01-06", 110, 101, 108)), after=True)[:4] == [pytest.approx(0.08), 110, 101, 0]  # only the close of the day before counts
    assert in_browser(code, "desk.js", bars=week[:1], after=False) is None


@needs_node
def test_marks_stand_on_the_bar_of_their_day():
    code = "return tool.placesOf(given.bars, given.days).map(([at, day]) => [at, day]);"
    weeks = priced(("2026-01-05", 1, 1, 1), ("2026-01-12", 1, 1, 1), ("2026-01-20", 1, 1, 1))
    assert in_browser(code, "desk.js", bars=weeks, days=[["2025-12-30"], ["2026-01-05"], ["2026-01-16"], ["2026-01-22"], ["2026-06-01"]]) == [[0, "2026-01-05"], [1, "2026-01-16"], [2, "2026-01-22"]]
    code = "return [tool.around(given.bars, '2026-01-12'), tool.around(given.bars, '2026-01-20'), tool.around(given.bars, '2026-01-13')];"
    days = priced(("2026-01-05", 1, 1, 100), ("2026-01-12", 1, 1, 90), ("2026-01-20", 1, 1, 99))
    assert in_browser(code, "desk.js", bars=days) == [{"day": pytest.approx(-0.1), "next": pytest.approx(0.1)}, {"day": pytest.approx(0.1), "next": None}, None]


@needs_node
def test_dates_below_a_chart_start_where_a_month_or_a_year_does():
    code = "return Object.fromEntries(tool.startsOf(given.bars, given.within, given.zone).map(({ unit, at }, i) => [`${i} ${unit}`, at]));"
    starts = in_browser(code, bars=priced(*((day, 1, 1, 1) for day in ("2025-12-30", "2025-12-31", "2026-01-02", "2026-01-05", "2026-02-02", "2026-04-01"))), within=False, zone="America/New_York")
    assert starts["0 day"] == [1, 2, 3, 4, 5] and starts["1 week"] == [3, 4, 5] and starts["2 month"] == [2, 4, 5] and starts["3 month"] == [2, 5] and starts["4 year"] == [2]
    small = [{"timestamp": int(pd.Timestamp(when).timestamp() * 1000)} for when in ("2026-01-05T20:45Z", "2026-01-06T14:30Z", "2026-01-06T14:45Z", "2026-01-06T15:00Z")]
    starts = in_browser(code, bars=small, within=True, zone="America/New_York")
    assert starts["0 hour"] == [1, 3] and starts["1 day"] == [1]


def test_next_results_are_only_told_while_they_are_ahead():
    today = pd.Timestamp("2026-12-29")
    assert charts_view.next_results({"nextEarnings": "2027-01-28", "nextEarningsIsEstimate": "True"}, today) == " Its next results are expected around January 28."
    assert charts_view.next_results({"nextEarnings": "2026-12-29", "nextEarningsIsEstimate": "False"}, today) == " Its next results are due on December 29."
    assert charts_view.next_results({"nextEarnings": "2026-12-28"}, today) == charts_view.next_results({"nextEarnings": None}, today) == ""


def test_the_sentence_below_the_chart_is_the_same_in_the_browser():
    """desk.js writes it again with today's price, so both have to say the same about the same prices."""
    lists = [[100 + 0.1 * i for i in range(300)], [200 - 0.2 * i for i in range(300)], [50 + (i * 7 % 13) for i in range(260)], [10 + i for i in range(30)], [80] * 250]
    said = in_browser("return given.lists.map(tool.standing);", file="desk.js", lists=lists)
    for closes, words in zip(lists, said):
        assert charts_view.facts_line(charts_view.charts.describe(pd.Series(closes, dtype=float)), "It") == f"**It** is {words}."


def test_a_stock_page_starts_with_the_simple_chart():
    """Its square button opens the whole tool, which takes the settings of the Charts page, so the simple one keeps its own."""
    page, code = (ROOT / "company_page.py").read_text(), (ROOT / "chart_tool/chart.js").read_text()
    assert 'store="stock", start={"indicators": [], **({"range": "1Y"} if lately else {})}, grow=True' in page and chart_tool.OPTIONS["grow"] is False
    assert "grow: false, desk: true, opened: () => this.box.close(), store: null" in code


def test_markets_start_with_the_simple_chart_and_its_list():
    """The name with its list and the price stand on top, and the tools wait in the full screen."""
    screen, explorer = (ROOT / "market_screen.py").read_text(), (ROOT / "market_explorer.py").read_text()
    assert "desk=True, grow=True, moves=True, alone=True" in screen and "desk=True, grow=True" in explorer
    assert "this.options.quotes && !this.options.grow" in (ROOT / "chart_tool/chart.js").read_text(), "no list beside a simple chart"


def test_a_list_that_changes_only_its_chart_says_how_to_write_every_price(monkeypatch):
    drawn = {}
    monkeypatch.setattr(site_chart, "_draw", lambda symbol, colors, key, compared, options, *_, **__: drawn.update(options) or True)
    choices = {"Indexes": {"^GSPC": "S&P 500"}, "Money": {"EURUSD=X": "Euro", "GC=F": "Gold"}}
    assert site_chart.stock("^GSPC", {}, "one", change=print, choices=choices, search=False, desk=True, grow=True, alone=True, quotes={})
    assert drawn["alone"] == {"^GSPC": {"sign": "", "digits": 2}, "EURUSD=X": {"sign": "$", "digits": 4}, "GC=F": {"sign": "$", "digits": 2}}
    assert drawn["grow"] and drawn["desk"] and drawn["sign"] == ""


def test_the_list_has_the_same_prices_as_the_tables_on_markets(monkeypatch):
    past = {"price": 100.0, "day": .01, "until": pd.Timestamp("2026-12-28")}
    monkeypatch.setattr(site_chart.market_history, "changes", lambda symbol: past if symbol != "NONE" else None)
    monkeypatch.setattr(site_chart, "latest", lambda: {"board": {"^GSPC": {"price": 110.0, "change": .1}}, "marketTime": "2026-12-29T21:00:00+00:00", "taken": "2026-12-29T21:00:00+00:00"})
    assert site_chart.market_prices(["^GSPC", "XLK", "NONE"]) == {"^GSPC": [110.0, .1, "2026-12-29"], "XLK": [100.0, .01, "2026-12-28"]}
    monkeypatch.setattr(site_chart, "latest", lambda: None)
    assert site_chart.market_prices(["^GSPC"]) == {"^GSPC": [100.0, .01, "2026-12-28"]}


def test_the_page_isnt_drawn_again_under_an_open_full_screen():
    """New prices come every minute while a market is open, and a dialog that is moved stops covering the page."""
    code = (ROOT / "fast_site/page.js").read_text()
    waits = code[code.index("const inUse"):code.index("async function freshen")]
    assert '$("dialog[open]", box.shadowRoot ?? box)' in waits


def test_a_row_of_the_watchlist_does_not_style_the_color_of_a_figure():
    """P/E had a large block of color where a thin line belongs, because both are called "line"."""
    css = (Path(chart_tool.__file__).parent / "chart_tool" / "chart.css").read_text(encoding="utf-8")
    assert ".figure i.line {" in css and ".tool .line:not(i) {" in css and ".tool .line {" not in css


def test_the_charts_page_opens_with_what_its_chart_shows():
    cases = [
        ["AAPL", "Apple Inc.", 0.2133, -0.1294, "in six months", True], ["NFLX", "Netflix", -0.34, -0.45, "in one year", False], ["NFLX", "Netflix", -0.34, -0.342, "in one year", False],
        ["KO", "Coca-Cola Company (The)", 1.4, -0.36, "in ten years", True], ["GC=F", "Gold", 0.004, -0.02, "in five days", False], ["JPY=X", "Japanese Yen", 0.1, -0.02, "in one year", False],
    ]
    said = in_browser("return given.cases.map(([symbol, name, change, fall, when, paid]) => tool.headline(symbol, tool.spoken(name), { change, fall }, when, paid));", file="desk.js", cases=cases)
    assert said == [
        "Apple rose 21% in six months, with dividends. On the way it fell 13%.", "Netflix fell 34% in one year. Its deepest fall was 45%.", "Netflix fell 34% in one year.", "Coca-Cola rose 140% in ten years, with dividends. On the way it fell 36%.", "Gold hardly moved in five days.", "",
    ]
