"""The map on Unusual Options (option_map.py)."""

import pandas as pd

import option_activity as activity
import option_map


def _table(money, type=activity.STOCK):
    return pd.DataFrame({
        "ticker": [f"T{at}" for at in range(len(money))], "company": [f"Company {at}" for at in range(len(money))], "type": type, "strike": 12.5,
        "kind": [activity.CALL if at % 2 else activity.PUT for at in range(len(money))], "money": [float(one) for one in money]})


def test_each_stock_has_one_tile_for_its_largest_contract():
    table = pd.concat([_table([5e6, 9e6, 7e6]), _table([8e6, 1e6])])
    assert option_map.largest(table)[["ticker", "money"]].values.tolist() == [["T1", 9e6], ["T0", 8e6], ["T2", 7e6]]


def test_a_call_and_a_put_are_never_green_or_red_and_say_what_they_are():
    drawn = option_map.map_html(_table([9e6, 8e6, 7e6, 6e6, 5e6]), {"T0"}, "Dec 29", str)
    assert "Where the Most Money Went, Dec 29" in drawn and drawn.count('aria-label="Company') == 5
    assert 'aria-label="Company 0, $12.50 Put, $9.0M"' in drawn and drawn.count("href=") == 1  # only T0 has a page
    assert "om-call" in drawn and "om-put" in drawn and "cm-up" not in drawn


def test_no_map_for_few_trades_and_no_tile_without_room():
    assert option_map.map_html(_table([9e6, 8e6]), set(), "Dec 29", str) == ""
    drawn = option_map.tiles_html(_table([100e6, 9e6, 9e6, 9e6, 1e4, 1e4]), set(), str)
    assert "Company 3" in drawn and "Company 4" not in drawn


def test_funds_have_their_ticker_instead_of_a_logo():
    assert "data-logo" in option_map.tiles_html(_table([1e6] * 5), set(), str)
    assert "data-logo" not in option_map.tiles_html(_table([1e6] * 5, activity.FUND), set(), str)
