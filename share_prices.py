"""Month-end closes of the companies in Share Dilution Risk, and their share splits."""
from pathlib import Path

import pandas as pd

import tool_data as data

SPLITS = Path(__file__).resolve().parent / "data" / "split_history.csv.gz"


def months(companies):
    """Closes at each month's end and the newest price, without dividends.

    Without the stocks that merged shares since their last count and seem to have lost nearly everything in one month of the last year: there the merger may be counted twice."""
    closes = data.load("monthly_closes").copy()
    closes.index = pd.to_datetime(closes.index)
    today = pd.Timestamp.today().normalize()
    stocks = data.load("stocks").set_index("ticker")
    if closes.index[-1] < today:
        closes.loc[today] = stocks["price"].reindex(closes.columns)
    last = closes.tail(14).ffill()
    worst, counted = (last / last.shift()).min(), (stocks["marketCap"] / stocks["price"]).reindex(closes.columns)
    odd = [ticker for ticker in closes.columns if ticker in companies and worst[ticker] < .15 and counted[ticker] < companies[ticker]["shares"] / 2]
    return closes.drop(columns=odd)


def splits():
    """{ticker: [(day, new shares for each old one)]}"""
    return {ticker: [(row.date, row.ratio) for row in some.itertuples()] for ticker, some in pd.read_csv(SPLITS).groupby("ticker")}
