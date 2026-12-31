"""What a visitor's browser gets of the prices: some companies at a time, and never something wrong in place of the rest."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def own():
    """The module with the real tool_data in place of the fast site's parts, which would replace Streamlit for every other test."""
    import types
    import tool_data
    import today_view
    real = {name: sys.modules.get(name) for name in ("page_writer", "writing", "own_prices")}
    saved = {}
    sys.modules["page_writer"] = types.SimpleNamespace(as_json=lambda value: json.dumps(value, separators=(",", ":")))
    sys.modules["writing"] = types.SimpleNamespace(save=lambda name, data: saved.update({name: data}), file_name=lambda ticker: ticker.replace("^", "_"), shard=len, Site=types.SimpleNamespace(base=""))
    sys.path.insert(0, str(ROOT / "fast_site"))
    import own_prices
    yield own_prices, saved
    sys.path.remove(str(ROOT / "fast_site"))
    for name, module in real.items():
        sys.modules.pop(name) if module is None else sys.modules.update({name: module})


DAYS = pd.date_range("2026-01-01", periods=5, name="date")
TABLE = pd.DataFrame({"OLD": [1.0, 2.0, 3.0, 4.0, 5.5], "NEW": [np.nan, np.nan, 7.0, np.nan, 8.25], "NONE": np.nan}, index=DAYS)


@pytest.fixture
def closes(own, monkeypatch):
    module, saved = own
    monkeypatch.setattr(module.tool_data, "load", lambda name: TABLE if name == "prices" else pd.DataFrame())
    saved.clear()
    heads, asked = module.save_closes(), []

    def fetch(address):
        asked.append(address)
        if "closes-of" in address:
            raise OSError("404")
        return saved[address.strip("/")].encode()
    return module.Closes("prices", *heads["prices"], module.Files(fetch)), asked


def test_a_browser_reads_the_same_closes(closes):
    table, asked = closes
    pd.testing.assert_series_equal(table["NEW"], TABLE["NEW"])
    assert asked == ["/closes/NEW.json"]
    pd.testing.assert_frame_equal(table[["NONE", "OLD", "NEW"]], TABLE[["NONE", "OLD", "NEW"]])
    assert asked.count("/closes/NEW.json") == 1
    assert "OLD" in table and "GONE" not in table and table.get("GONE") is None and len(table) == 5
    pd.testing.assert_frame_equal(table[[]], TABLE[[]])


@pytest.mark.parametrize("use", [lambda table: table.ffill(), lambda table: table.iloc[-1], lambda table: table[table.index > DAYS[1]], lambda table: table["GONE"], lambda table: pd.DataFrame(table).pct_change()])
def test_nothing_takes_a_part_for_the_whole(closes, use):
    with pytest.raises((AttributeError, TypeError, KeyError, ValueError)):
        use(closes[0])


def test_closes_of_another_day_are_refused(closes):
    table, _ = closes
    table.index = DAYS + pd.Timedelta(days=1)
    with pytest.raises(ValueError, match="end on 2026-01-05"):
        table["OLD"]


def test_one_answer_holds_several(own):
    module, _ = own
    asked = []

    def fetch(address):
        asked.append(address)
        return json.dumps({name: {"prices": ["2026-01-05", 3, 1.0, 2.0]} for name in ("A", "B")}).encode()
    found = module.Files(fetch).frame("prices", DAYS, ["A", "B"])
    assert asked == ["/closes-of?names=A,B"] and found["B"].tolist()[3:] == [1.0, 2.0] and found["B"][:3].isna().all()


def test_quotes_look_like_the_real_table(own):
    module, _ = own
    prices = {"NKE": [60.5, 0.01, "Nike"], "TINY": [1.0, None, "Tiny"]}
    quotes = module.Quotes(pd.Index(["NKE", "TINY"]), prices.get)
    real = quotes.of(["NKE", "TINY", "GONE"])
    assert list(real.index) == ["NKE", "TINY"] and real.at["NKE", "price"] == 60.5 and pd.isna(real.at["TINY", "change"])
    assert quotes["price"].get("NKE") == 60.5 and quotes["price"].to_dict().get("GONE", 0) == 0 and "GONE" not in quotes["price"]


def test_the_snapshot_comes_without_prices_and_says_so(own):
    module, _ = own
    import market_feed
    import market_today
    snapshot = market_feed.read_local()
    less = json.loads(json.dumps(module.without_stocks(snapshot)))
    assert not set(module.STOCKS) & less.keys() and len(json.dumps(less)) < len(json.dumps(snapshot)) / 2
    assert not {"price", "change"} & less["reports"][0].keys()
    here = module.Snapshot(less)
    assert market_today.session_date(here) == market_today.session_date(snapshot) and here.get("board") == snapshot["board"]
    with pytest.raises(KeyError):
        here["stocks"]
    with pytest.raises(KeyError):
        here.get("more", [])
    # The days on which companies report next are the same as from the whole snapshot
    now = pd.Timestamp(snapshot["taken"])
    due = [market_today.coming_results(module.today_view.reports_of(one)[0], now, 30) for one in (snapshot, here)]
    assert len(due[0]) and due[0]["ticker"].tolist() == due[1]["ticker"].tolist() and due[0]["day"].tolist() == due[1]["day"].tolist()
