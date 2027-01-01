"""The file behind the check-up of funds and portfolios: every company in each fund with its share, what the fund costs, and how it did.

Pure logic: no Streamlit, no network and no file access. fetch_fund_reports.py has the reports in hand and calls pack(), fund-reports.yml puts
the file into the private storage, and fast_site/check_up.js reads one fund at a time out of it. The rules are in docs/fund-check-up.md.

    the length of the head as four bytes, the head as JSON, then each fund as gzipped JSON at the place that the head names
"""

import gzip
import json
import struct

import pandas as pd

import fund_report as report

MONTHS = 60
CHEAP = .001  # a year at most, for a fund that others are held against
LIKE = .3  # of a fund has to be the same as in a cheap one before the page works out what the rest costs
MARKET = "VOO"
NEARLY = .03

# What became of the US stock funds of 2016 in the ten years to the end of 2025, by the fee of their cheapest share class. fetch_fund_past.py
# counts it, docs/fund-check-up.md has the rule. gap is the middle one of all that are still there, a year. unknown have no ten-year figure.
PAST = {
    "from": "2016", "to": "2025", "groups": [
        {"name": "Under 0.60%", "below": .006, "ahead": 66, "behind": 172, "gone": 44, "unknown": 55, "gap": -.0020},
        {"name": "0.60% to 0.99%", "below": .01, "ahead": 162, "behind": 395, "gone": 250, "unknown": 212, "gap": -.0097},
        {"name": "1.00% and More", "below": 1, "ahead": 93, "behind": 239, "gone": 224, "unknown": 90, "gap": -.0135},
    ],
}


def growth(prices):
    """{"through": last month, "growth": 61 values from 10,000} of a fund's monthly prices with dividends, or {} for less than a year."""
    known = prices.dropna().iloc[-MONTHS - 1:]
    return {"through": f"{pd.Timestamp(known.index[-1]):%Y-%m}", "growth": [round(float(value / known.iloc[0] * 10_000)) for value in known]} if len(known) > 12 else {}


# Trusts that hold one thing and file no list of holdings with the SEC
TRUSTS = {"GLD": "Gold", "IAU": "Gold", "SLV": "Silver", "IBIT": "Bitcoin"}


def nearest(ticker, result):
    """The cheap index fund that has most in common with a fund, as [ticker, share], or None."""
    funds, order = result["funds"], result["compared"]
    own = result["series"].get(funds[ticker]["series"], {})
    if "same" not in own or (funds[ticker].get("fee") or 0) <= CHEAP:
        return None
    cheap = [(own["same"][order.index(one["series"])], -one["fee"], other) for other, one in funds.items() if one["series"] in order and one.get("fee") is not None and one["fee"] <= CHEAP and not one.get("charge") and len(other) < 5]
    share, _, other = max(cheap, default=(0, 0, ""))
    share, other = next(((part, one) for part, _, one in cheap if one == MARKET and part >= share - NEARLY), (share, other))  # the best known of two alike
    return [other, round(share, 4)] if share >= LIKE else None


def whole(own):
    """The companies of a fund that the file for the pages has: its 50 largest, and those that are large in any popular fund."""
    held = dict(own.get("large", []))
    held.update(own["held"])
    held.update((number, part) for number, part, _ in own.get("extra", []))
    return held


def pack(result, names, sectors, stocks, prices, fees=None, held=None):
    """The file as bytes. result is fund_reports.json, names has a name for each fund of ours, sectors ours by ticker, stocks (company, sector, country) by ticker, prices
    the monthly ones of our funds, fees the yearly ones of the trusts. held is {series: every company of the fund and its share, by the numbers of result["companies"]}; without it only the largest are there."""
    blobs, places, at = [], {}, 0
    for ticker, fund in result["funds"].items():
        own = result["series"].get(fund["series"])
        if own is None:
            continue
        companies = (held or {}).get(fund["series"]) or whole(own)
        about = {
            "name": fund.get("name") or names.get(ticker, ticker), "kind": fund.get("kind") or ("ETF" if len(ticker) < 5 else "Mutual Fund"), "fee": fund.get("fee"), "charge": fund.get("charge", 0), "feeLink": fund.get("feeLink"), "feeDay": fund.get("feeDay"),
            "cheaperThan": fund.get("cheaperThan"), "day": own["day"], "link": own["link"], "count": own["companies"], "kinds": own["kinds"], "countries": own.get("countries", {}), "sectors": own.get("sectors", {}),
            "classes": dict(fund.get("classes", [])), "like": nearest(ticker, result),
            **({"through": fund["through"], "growth": fund["growth"]} if "growth" in fund else growth(prices[ticker]) if ticker in prices else {}),
            "held": [value for number, part in sorted(companies.items(), key=lambda one: -one[1]) if part >= 5e-6 for value in (int(number), round(float(part), 6))],
        }
        blob = gzip.compress(json.dumps(about, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0)
        places[ticker] = [at, len(blob)]
        blobs.append(blob)
        at += len(blob)
    for ticker, thing in TRUSTS.items():
        if ticker in names and ticker in prices:
            fee = (fees or {}).get(ticker)
            blob = gzip.compress(json.dumps({"name": names[ticker], "kind": "ETF", "fee": None if fee is None or pd.isna(fee) else float(fee), "charge": 0, "count": 0, "kinds": {thing: 1}, "countries": {}, "sectors": {}, "classes": {}, "like": None, **growth(prices[ticker]), "held": []}, separators=(",", ":")).encode(), 9, mtime=0)
            places[ticker] = [at, len(blob)]
            blobs.append(blob)
            at += len(blob)
    head = {
        "made": result["made"], "market": result["market"], "past": PAST, "funds": places, "names": {ticker: one[0] for ticker, one in stocks.items()} | {ticker: result["funds"].get(ticker, {}).get("name") or names.get(ticker, ticker) for ticker in places}, "symbols": {symbol: page for symbol, page in result["symbols"].items() if page in places},
        "companies": [[stocks[ticker][0] if ticker in stocks else name, ticker, sectors.get(ticker, "")] if ticker else [name] for name, ticker in result["companies"]], "stocks": {ticker: list(one) for ticker, one in stocks.items()},
    }
    head = gzip.compress(json.dumps(head, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0)
    return b"".join([struct.pack("<I", len(head)), head, *blobs])


def unpack(data):
    """(head, {fund: what the file says}), for tests and for looking at it."""
    size = struct.unpack("<I", data[:4])[0]
    head = json.loads(gzip.decompress(data[4:4 + size]))
    return head, {ticker: json.loads(gzip.decompress(data[4 + size + at:4 + size + at + length])) for ticker, (at, length) in head["funds"].items()}
