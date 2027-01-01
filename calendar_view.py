"""The first part of the Markets page's Calendar, with the companies that are due to report. The others are in reports_view.py, payouts_view.py and listings_view.py."""

import pandas as pd

import coming as dates
import country_choice
import market_today as market
import news_feed
import results_week_view
import today_view as today
import tool_data as data

DAYS = 21
LEAST = 2e9  # dollars, for the companies whose results stay on the page. The news reporter only follows larger ones


def draw_results(colors):
    snapshot, country = today.latest(), country_choice.current()
    if not snapshot:
        return results_week_view.draw(colors, pd.DataFrame(), [])
    table = today.stocks_of(snapshot)
    kept = dates.results_out(news_feed.out(), today.now(), table["marketCap"].to_dict(), LEAST) if country.filings else []
    coming = market.coming_results(table, today.now(), DAYS, country)
    just_told = {one["ticker"] for one in kept}  # Yahoo goes on naming their day for a while
    results_week_view.draw(colors, coming[~coming["ticker"].isin(just_told)], [(one, *dates.moved(one, data.load("results_moves"), table["change"], market.session_date(snapshot))) for one in kept])
