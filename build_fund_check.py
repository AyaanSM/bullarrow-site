"""The file for the check-up of funds and portfolios, from the tables in data/ alone, so with the largest companies of each fund only.

Usage:  python build_fund_check.py [file]        for tests, and to try the page on one's own computer

fetch_fund_reports.py makes the real one, with every company.
"""

import json
import sys
from pathlib import Path

import pandas as pd

import fund_check
from home_stories import short_name

DATA = Path(__file__).resolve().parent / "data"
OUT = Path(__file__).resolve().parent / ".cache" / "fund-check" / "check-up.bin"


def tables():
    """What pack() needs besides the reports: names of funds, sectors, stocks, prices and fees."""
    stocks = pd.read_csv(DATA / "stock_data.csv", keep_default_na=False, na_values=[""], usecols=["ticker", "company", "sector", "country"]).fillna("").set_index("ticker")[["company", "sector", "country"]]
    funds = pd.read_csv(DATA / "funds.csv", keep_default_na=False, na_values=[""], usecols=["ticker", "name", "expenseRatio"]).set_index("ticker")
    return funds["name"].to_dict(), stocks["sector"].to_dict(), {ticker: (short_name(company), sector, country) for ticker, company, sector, country in stocks.itertuples(name=None)}, pd.read_csv(DATA / "fund_monthly.csv", index_col=0, parse_dates=True), funds["expenseRatio"].to_dict()


def save(result, held=None, path=OUT):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fund_check.pack(result, *tables(), held=held))
    print(f"Check-up: {len(result['funds']):,} funds, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    save(json.loads((DATA / "fund_reports.json").read_text(encoding="utf-8")), path=Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
