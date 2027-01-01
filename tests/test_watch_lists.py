"""A visitor's named watchlists."""

import watch_lists

WATCHED = ["NKE", "KO", "AAPL"]


def test_only_what_makes_sense_is_read():
    held = {"lists": [{"name": "Growth", "stocks": ["NKE", "NKE", "GONE", 3]}, {"name": "growth", "stocks": ["KO"]}, {"name": "<b>", "stocks": "x"}, {"name": "All Stocks", "stocks": []}, 7, {"stocks": []}], "open": "Growth"}
    lists, opened = watch_lists.clean(held, WATCHED)
    assert lists[0] == ("Growth", ["NKE"]) and opened == "Growth"
    assert all("<" not in name for name, _ in lists) and not {"growth", "All Stocks"} & set(dict(lists))
    for wrong in (None, [], "x", {"lists": 5}, {"lists": [], "open": "Gone"}, {"open": ["x"]}):
        assert watch_lists.clean(wrong, WATCHED) == ([], "")


def test_lists_are_added_changed_and_deleted():
    lists = watch_lists.put([], "", "Growth", ["NKE"])
    lists = watch_lists.put(lists, "", "Income", ["KO"])
    lists = watch_lists.put(lists, "Growth", "Fast Growth", ["NKE", "AAPL"])
    assert lists == [("Fast Growth", ["NKE", "AAPL"]), ("Income", ["KO"])]
    assert watch_lists.clean(watch_lists.to_save(lists, "Income"), WATCHED) == (lists, "Income")
    assert watch_lists.clean(watch_lists.to_save(lists), ["KO"])[0] == [("Fast Growth", []), ("Income", ["KO"])]  # what leaves the Watchlist leaves them too
    assert watch_lists.without(lists, "Income") == lists[:1]


def test_a_name_is_used_once():
    assert watch_lists.wrong_name("", []) and watch_lists.wrong_name("income", ["Income"]) and watch_lists.wrong_name("all stocks", [])
    assert watch_lists.wrong_name("Income", ["Growth"]) is None
