"""The Calendar's table of the companies that reported lately."""

import pandas as pd

import results_week_view as view


def test_each_order_sorts_by_its_own_figure():
    table = pd.DataFrame({"daysSinceResults": [5, 1, 61, 9], "marketCap": 1.0, "revenueGrowth": [.1, .2, .9, None], "returnSinceResults": [.3, .1, .9, .2]}, index=list("ABCD"))
    found = {order: view.past_table(table, order) for order in view.ORDERS}
    assert found["Newest"][0].index.tolist() == ["B", "A", "D"] and found["Newest"][1] == 3
    assert found["Fastest Sales Growth"][0].index.tolist() == ["B", "A"] and found["Biggest Rise Since"][0].index.tolist() == ["A", "D", "B"]
