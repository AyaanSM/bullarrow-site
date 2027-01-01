"""Collects the data for India: about 2,000 companies, with the same file and column names as the US data.

Usage:  python fetch_india.py                 everything, in about two hours
        python fetch_india.py companies ...   only the named steps, from STEPS
        python fetch_india.py live            the prices of this moment, in seconds
        python fetch_india.py watch           the same once a minute until the exchange closes, each one published

Writes  data/in/   and, beside it, price_history_in.parquet and intraday_history_in.parquet, which are published in the
                   release instead, as in price_bars.py. Three jobs in .github/workflows run this.

The companies are those of the Nifty 500 index, as listed on Wikipedia (CC BY-SA 4.0), and the others on the National
Stock Exchange that people really trade, as Yahoo lists them. Amounts are in rupees, and
statements in millions of rupees. Yahoo's figures for a company that reports in another currency, such as Infosys, are
worked out again from its converted statements, because Yahoo divides rupees by dollars.
"""

import io
import os
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf
from yfinance.data import YfData
from yfinance.exceptions import YFRateLimitError

import correct_figures
import countries
import fetch_bars
import fetch_data as source
import fetch_estimates
import fetch_market
import fetch_reactions
import fetch_volume
import forensic_checks as forensic
import indian_markets
import market_feed as feed
import market_today as market
import price_bars
import time_limit
import what_moves
import yahoo_statements

INDIA = countries.INDIA
MOST_APART = 5  # Yahoo's yearly sales against the last reported year's. Beyond this, it has mixed up thousands or units
WRONG_DAY = 1.8  # a close this many times the usual one of its week, or that small a part of it, is a mistake
NEW_LEVEL = (0.3, 1.8)  # a close outside these times the day before isn't trading: India's exchanges stop most stocks at 20% a day
LEAST_SPLIT, SAME_STEP = 1.3, 1.08  # a smaller split looks like any bad day, and the price also moves on the day of the step
PRICES = ["open", "high", "low", "close", "adj close"]
BUSIEST = 100  # stocks whose latest trades tell when the prices are from
DAY_MOVES = (-0.5, 0.8)  # a larger change for the day compares two sides of a split, as Yahoo did for Shivalik Bimetal on December 24, 2026
BELIEVABLE = {"profitMargins": (-10, 10), "revenueGrowth": (-1, 20), "trailingPE": (1, np.inf)}  # beyond these, a company hardly sells anything or had a one-time gain
EPS_APART = 0.05  # how far profit per share may be from what the reports support
OLDEST_TRADE = 30  # days
PAST_APART = 0.2  # the same for the profit of a year ago beside a forecast
RUPEES_FROM = 10  # a statement this many times the sales in dollars is in rupees, which are about ninety to the dollar
FOLDER = source.DATA_DIR / INDIA.folder
LIST_URL = "https://en.wikipedia.org/wiki/NIFTY_500"
INDEX = "Nifty 500"
SCREEN_PAGE = 250  # the most that Yahoo gives at once
LEAST_TRADED = 5 * countries.LAKH  # rupees a day over three months. Below this, a price can be days old
LEAST_OTHERS = 1200  # there were about 1,750 in December 2026
AGENT = {"User-Agent": "stock-screener/1.0"}
AT_ONCE = 3  # with ten at once, Yahoo refused everything after five minutes
ATTEMPTS = 6
AGAIN = (60, 240)  # seconds before asking again for what had no answer
FILLED = "filled_days.csv.gz"  # see keep_days
ACTION_DAYS = 31  # how far back the list of splits and dividends goes
WAITS = (3, 10, 30)
LONGEST_WAIT = 600  # seconds
ESTIMATE_ROUNDS = 3
WELL_KNOWN = "TCS.NS"  # always has an answer, unless Yahoo refuses
TABLES = ("income_stmt", "quarterly_income_stmt", "balance_sheet", "quarterly_balance_sheet", "cashflow")
RATE = "INR=X"
SECTORS = {  # by the index's own industry, for the few companies whose sector Yahoo doesn't know
    "Financial Services": "Financials", "Capital Goods": "Industrials", "Healthcare": "Health Care", "Services": "Industrials",
    "Automobile and Auto Components": "Consumer Discretionary", "Consumer Services": "Consumer Discretionary",
    "Fast Moving Consumer Goods": "Consumer Staples", "Information Technology": "Information Technology", "Chemicals": "Materials",
    "Metals & Mining": "Materials", "Power": "Utilities", "Oil Gas & Consumable Fuels": "Energy", "Construction": "Industrials",
    "Consumer Durables": "Consumer Discretionary", "Construction Materials": "Materials", "Realty": "Real Estate",
    "Telecommunication": "Communication Services", "Textiles": "Consumer Discretionary",
    "Media Entertainment & Publication": "Communication Services",
}


def bars_file(path):
    """Where the app looks for India's price bars, which GitHub publishes outside the repository."""
    return price_bars.of_country(FOLDER.parent / path.name, INDIA.folder)


def rupees(amount):
    return countries.money(abs(amount), INDIA)


# ---------------------------------------------------------------- the companies


def read_list(page):
    """The index's companies from Wikipedia's page."""
    for table in pd.read_html(io.StringIO(page)):
        table = table.astype(str)
        if "Symbol" in table.iloc[0].tolist():
            table = table.iloc[1:].set_axis(table.iloc[0], axis=1)
        if {"Company Name", "Symbol"} <= set(table.columns):
            break
    else:
        raise ValueError("Wikipedia's page has no table of companies any more")
    symbols = table["Symbol"].str.strip().str.upper()
    listed = pd.DataFrame({"ticker": symbols + INDIA.suffix, "company": table["Company Name"].str.strip(), "sector": "", "source": INDEX,
                           "industry": table["Industry"].str.strip()})
    return listed[~symbols.str.startswith("DUMMY")].drop_duplicates("ticker").reset_index(drop=True)


def fetch_shares():
    """Yahoo's quote of every share on the National Stock Exchange, largest company first."""
    wanted = yf.EquityQuery("and", [yf.EquityQuery("eq", ["region", "in"]), yf.EquityQuery("eq", ["exchange", "NSI"])])
    rows, total = [], 1
    while len(rows) < total:
        page = yf.screen(wanted, offset=len(rows), size=SCREEN_PAGE, sortField="intradaymarketcap", sortAsc=False)
        if not page["quotes"]:
            break
        rows, total = rows + page["quotes"], page["total"]
        time.sleep(source.REQUEST_DELAY)
    return pd.DataFrame(rows).drop_duplicates("symbol")


def pick_shares(shares):
    """The shares that people really trade, in the columns of tickers.csv.

    Leaves out the exchange's lists for very small companies and for rights, whose tickers end in a dash and two letters
    (ZTECH-SM), shares worth under LEAST_TRADED a day, a company's second kind of share, and funds, for which Yahoo has
    neither a size nor the currency of their reports.
    """
    listing = shares["symbol"].str.fullmatch(r".+-[A-Z0-9]{2}\.NS")
    fund = shares["marketCap"].isna() & shares["financialCurrency"].isna()
    traded = shares["regularMarketPrice"] * shares["averageDailyVolume3Month"]
    kept = shares.assign(company=shares["longName"].fillna(shares["shortName"]).map(indian_markets.plain_name, na_action="ignore"), traded=traded)[~listing & ~fund & traded.ge(LEAST_TRADED)]
    kept = kept.dropna(subset="company").sort_values("traded", ascending=False).drop_duplicates("company")
    return pd.DataFrame({"ticker": kept["symbol"], "company": kept["company"], "sector": "", "source": "", "industry": ""}).sort_values("ticker")


def left_out(before, shares, listed):
    """The companies of last time that Yahoo's list of shares lacks today. On December 28, 2026, it lacked MCX, REC and 19 others.

    A company that really left the exchange has no fresh price, and fetch_company() skips it.
    """
    gone = ~before["ticker"].isin(shares["symbol"]) & ~before["ticker"].isin(listed["ticker"]) & ~before["company"].isin(listed["company"])
    return before[gone & before["source"].eq("")]


def is_current(info):
    """Whether a share was traded in the past weeks."""
    return time.time() - (source.to_number(info.get("regularMarketTime")) or 0) < OLDEST_TRADE * 24 * 3600


def save_list():
    before = load_list() if (FOLDER / "tickers.csv").exists() else None
    listed = read_list(requests.get(LIST_URL, headers=AGENT, timeout=30).text)
    if not 480 <= len(listed) <= 520:
        raise ValueError(f"The list has {len(listed)} companies instead of about 500")
    shares = fetch_shares()
    others = pick_shares(shares)
    others = others[~others["ticker"].isin(listed["ticker"])]
    if len(others) < LEAST_OTHERS:
        raise ValueError(f"Yahoo gave only {len(others)} more companies")
    listed = pd.concat([listed, others], ignore_index=True)
    if before is not None:
        listed = pd.concat([listed, left_out(before, shares, listed)], ignore_index=True)
    source.save_csv(listed, FOLDER / "tickers.csv", index=False)
    return listed


def load_list():
    return pd.read_csv(FOLDER / "tickers.csv", keep_default_na=False)


# ---------------------------------------------------------------- companies: figures and statements


class Pause:
    """One wait for all threads after Yahoo refuses, because asking on makes it refuse for longer.

    A refusal soon after a wait makes the next one twice as long, up to LONGEST_WAIT.
    """

    def __init__(self, seconds=60):
        self.seconds, self.length, self.until, self.lock = seconds, 0, 0, threading.Lock()

    def wait(self):
        time.sleep(max(self.until - time.monotonic(), 0))

    def start(self):
        with self.lock:
            if time.monotonic() >= self.until:
                again = self.length and time.monotonic() < self.until + self.seconds
                self.length = min(2 * self.length, LONGEST_WAIT) if again else self.seconds
                self.until = time.monotonic() + self.length
                print(f"    Yahoo refuses, waiting {self.length}s", flush=True)
                fetch_market.forget_login()


refused = Pause()


def is_complete(answer):
    """Whether every part came. While Yahoo is busy it leaves out some, and a few companies really have no statements."""
    return bool(answer["info"].get("sector")) and not any(answer[name].empty for name in TABLES if name != "quarterly_balance_sheet")


def fill_size(info, ticker, quarterly_income):
    """Yahoo's figures with the number of shares taken from the same company's listing in Bombay when they lack it, as TCS's did."""
    if source.to_number(info.get("marketCap")) is not None or info.get("currency") != INDIA.currency:
        return info
    twin, price = yf.Ticker(ticker.removesuffix(".NS") + ".BO").info or {}, source.to_number(info.get("regularMarketPrice"))
    shares = source.to_number(twin.get("sharesOutstanding"))
    if not price or not shares or not info.get("longName") or twin.get("longName") != info["longName"]:
        return info
    reported = yahoo_statements.share_count(quarterly_income())
    if reported and not 0.7 <= shares / reported <= 1.4:
        shares = reported  # the other listing can have an old number, as India Toners' did
    return info | {"marketCap": round(price * shares), "sharesOutstanding": shares, "impliedSharesOutstanding": twin.get("impliedSharesOutstanding")}


def fetch_company(ticker):
    """Yahoo's answers about one company, or None. Never raises."""
    answer, problem = None, ""
    for attempt in range(ATTEMPTS):
        refused.wait()
        try:
            stock = yf.Ticker(ticker)
            info = stock.info or {}
            if not info.get("currency"):  # an empty answer is how Yahoo refused two in three companies on December 26, 2026
                problem = "empty answers"
                if (yf.Ticker(WELL_KNOWN).info or {}).get("currency"):
                    break  # it does answer, so it has nothing about this company
                refused.start()
                continue
            info = fill_size(info, ticker, lambda: stock.quarterly_income_stmt)
            if source.to_number(info.get("marketCap")) is None or info.get("currency") != INDIA.currency:
                problem = "no figures in rupees"
            elif not is_current(info):
                problem = "no trade for weeks"
            else:
                answer = {"info": info, "splits": stock.splits, **{name: getattr(stock, name) for name in TABLES}}
            if attempt and (answer or problem) or answer and is_complete(answer):  # asked twice, or nothing is missing
                break
            time.sleep(WAITS[0])
        except YFRateLimitError:
            refused.start()
        except Exception as error:
            problem = f"{type(error).__name__}: {error}"
            time.sleep(WAITS[min(attempt, len(WAITS) - 1)])
    if answer is None:
        print(f"    {ticker} skipped: {problem or 'Yahoo kept refusing'}", flush=True)
    return answer


def fetch_rates():
    """Rupees for one dollar, by day."""
    closes = yf.Ticker(RATE).history(period="6y")["Close"].dropna()
    return closes.set_axis(closes.index.tz_localize(None).normalize())


def refigure(row, periods):
    """The ratios that Yahoo gets wrong, or the app leaves out, for a company that reports in another currency."""
    years, latest = (periods[periods["kind"].eq(kind)] for kind in ("year", "ttm"))
    sheet = periods[periods["assets"].notna()].tail(1)
    if years.empty or sheet.empty:
        return row
    now, sheet = (latest if len(latest) else years).iloc[-1], sheet.iloc[0]
    million = yahoo_statements.MILLION
    value, cash = row["marketCap"], np.nansum([sheet["cash"], sheet["shortInvestments"]]) * million
    ebitda = (now["operatingIncome"] + now["depreciation"]) * million
    over = lambda top, bottom: top / bottom if bottom > 0 else None  # noqa: E731
    return row | {
        "priceToBook": over(value, sheet["equity"] * million), "totalRevenue": now["revenue"] * million, "ebitda": ebitda,
        "totalDebt": sheet["debt"] * million, "totalCash": cash, "enterpriseValue": value + sheet["debt"] * million - cash,
        "evToEbitda": over(value + sheet["debt"] * million - cash, ebitda), "priceToSales": over(value, now["revenue"] * million),
        "trailingEps": now["eps"], "freeCashflow": (years["operatingCash"] - years["capitalSpending"].fillna(0)).iloc[-1] * million,
    }


def mend_size(row, periods, splits):
    """The figures with the right number of shares, where Yahoo gave none or, as for LIC, the number from before a split."""
    price, value, counted = row["price"], row["marketCap"], periods["shares"].dropna()
    if not price or not value:
        return row
    row = row | {"sharesOutstanding": row["sharesOutstanding"] or round(value / price)}
    if splits is None or not len(splits) or not len(counted) or counted.iloc[-1] <= 0:
        return row
    days = pd.DatetimeIndex(splits.index).tz_localize(None)
    times = splits[days >= pd.Timestamp.now() - pd.DateOffset(years=1)].prod()
    ratio = value / price / (counted.iloc[-1] * yahoo_statements.MILLION)
    if times > 1 and abs(np.log(ratio * times)) < abs(np.log(ratio)) / 2:  # the split explains most of the difference
        row |= {"marketCap": value * times, "sharesOutstanding": round(value / price * times)}
        row["priceToSales"] = row["priceToSales"] and row["priceToSales"] * times
    return row


def reported_per_share(periods):
    """(lowest, highest) profit per share of the last twelve months that a company's reports support, or None.

    There are several, because it can be counted with or without businesses that were sold, and with the shares of each quarter
    or today's.
    """
    latest, quarters = periods[periods["kind"].isin(("year", "ttm"))].tail(1), periods[periods["kind"].eq("quarter")].tail(4)
    counted = latest[["eps", "epsContinuing"]].iloc[-1].tolist() if len(latest) else []
    if len(latest) and latest["kind"].iloc[-1] == "ttm":
        counted += quarters[["eps", "epsContinuing"]].sum(min_count=4).tolist()
    counted = [value for value in counted if np.isfinite(value)]
    return (min(counted), max(counted), latest["periodEnd"].iloc[-1]) if counted else None


def mend_per_share(row, periods):
    """Yahoo's figures for each share, corrected where the company's reports don't support its profit per share.

    After a split Yahoo can divide one quarter twice, which gave MCX 57.97 rupees instead of 70.56, or count the new shares in
    some figures and the old ones in others, which gave Bosch a P/E of 3 instead of 65. In the second case all of its figures
    for each share can be off by the same number of times.
    """
    given, reported = row["trailingEps"], reported_per_share(periods)
    if given is None or not np.isfinite(given) or not reported:
        return row
    lowest, highest, end = reported
    if row["lastQuarter"] and pd.Timestamp(row["lastQuarter"]) > pd.Timestamp(end) + pd.Timedelta(days=20):
        return row  # Yahoo already counts a quarter that isn't in the statements
    nearest = min(max(given, lowest), highest)
    if abs(given - nearest) <= max(EPS_APART * abs(nearest), 0.05):
        return row
    row = row | {"trailingEps": nearest, "trailingPE": row["price"] / nearest if nearest > 0 else None}
    times, equity = given / nearest if nearest > 0 else 1, periods["equity"].dropna().tail(1).sum() * yahoo_statements.MILLION
    # The price to book shows whether the other figures are off as well. Yahoo puts those right weeks before the profit.
    if times > MOST_APART and equity > 0 and row["priceToBook"] and row["marketCap"] / equity / row["priceToBook"] > MOST_APART:
        row |= {name: row[name] and row[name] * times for name in ("forwardPE", "priceToBook")}
        row["forwardEps"] = row["forwardEps"] and row["forwardEps"] / times
    return row


def drop_doubtful_past(estimates, statements):
    """The estimates without a profit of a year ago that is far from the one the company reported for that quarter.

    Yahoo gave 12.04 rupees for a quarter in which MCX reported 15.73. Smaller gaps are one-off costs that analysts leave out.
    """
    quarters = statements[statements["kind"].eq("quarter")]
    month = lambda days: pd.to_datetime(days).dt.to_period("M").astype(str)  # noqa: E731
    reported = quarters.assign(month=month(quarters["periodEnd"])).drop_duplicates(["ticker", "month"], keep="last").set_index(["ticker", "month"])["eps"]
    estimates = estimates.copy()
    for name in fetch_estimates.QUARTERS.values():
        ended = pd.to_datetime(estimates[f"{name}End"]) - pd.DateOffset(years=1)
        made = reported.reindex(pd.MultiIndex.from_arrays([estimates["ticker"], month(ended)])).to_numpy()
        ago = estimates[f"{name}EpsAgo"].astype(float)
        estimates[f"{name}EpsAgo"] = ago.where(~((ago - made).abs() > PAST_APART * np.abs(made)))
    return estimates


def is_far_off(sales, periods):
    """Whether Yahoo's sales for the past year can't be right, as for Adani Enterprises, where they were a thirtieth."""
    years = periods.loc[periods["kind"].eq("year"), "revenue"].dropna()
    if not len(years) or not sales or years.iloc[-1] <= 0:
        return False
    ratio = years.iloc[-1] * yahoo_statements.MILLION / sales
    return not 1 / MOST_APART <= ratio <= MOST_APART


def already_in_rupees(answer):
    """Whether the statements of a company marked as reporting in dollars came in rupees, as for HCL Technologies.

    Yahoo's sales for the past year follow the mark, so statements in rupees are about ninety times as large.
    """
    income, sales = answer["income_stmt"], source.to_number(answer["info"].get("totalRevenue"))
    if "Total Revenue" not in income.index or not sales:
        return False
    years = income.loc["Total Revenue"].dropna()
    return bool(len(years)) and years.iloc[0] / sales > RUPEES_FROM


def describe(item, answer, rates):
    """(row of figures, statements, long-term measures, flags or None) for one company."""
    info = answer["info"]
    row = source.parse_info(item.ticker, info, "", item.sector)
    row["company"] = indian_markets.plain_name(row["company"])
    if row["sector"] == "Unknown":
        row["sector"] = SECTORS.get(getattr(item, "industry", ""), "Unknown")
    foreign = info.get("financialCurrency") not in (None, INDIA.currency)
    financial = row["sector"] == "Financials"
    periods = yahoo_statements.build(
        *(answer[name] for name in TABLES), splits=answer["splits"], rates=rates if foreign and not already_in_rupees(answer) else None,
        quoted_shares=row["sharesOutstanding"] or np.nan, financial=financial,
    )
    if foreign:
        row = refigure(row, periods) if info["financialCurrency"] == "USD" else row
        periods = periods if info["financialCurrency"] == "USD" else periods.iloc[:0]
    elif not financial and is_far_off(row["totalRevenue"], periods):
        row = refigure(row, periods)
    row = mend_per_share(mend_size(row, periods, answer["splits"]), periods)
    if not row["priceToSales"] and (row["totalRevenue"] or 0) > 0:
        row["priceToSales"] = row["marketCap"] / row["totalRevenue"]
    row |= {name: None for name, (low, high) in BELIEVABLE.items() if row[name] is not None and not low <= row[name] <= high}
    return row, periods.assign(ticker=item.ticker), {"ticker": item.ticker, **yahoo_statements.measures(periods, financial)}, \
        yahoo_statements.red_flags(periods, row["sector"], rupees)


def flag_rows(ticker, periods, results):
    """(summary row, rows for the raised flags), as forensic_checks.examine() makes them."""
    blank = dict.fromkeys(forensic.SUMMARY_COLUMNS, "") | {"ticker": ticker, "status": "unavailable", "flags": 0, "high": 0}
    if results is None:
        return blank, []
    day = periods.loc[periods["kind"].eq("year"), "periodEnd"].iloc[-1]
    names = lambda *ends: "; ".join(name for name, result in results.items() if result.outcome in ends)  # noqa: E731
    raised = {name: result for name, result in results.items() if result.raised}
    skipped = names(forensic.SKIPPED)
    summary = blank | {
        "status": "partial" if skipped else "checked", "flags": len(raised), "high": sum(result.outcome == forensic.HIGH for result in raised.values()),
        "checksRun": names(forensic.HIGH, forensic.WATCH, forensic.CLEAR), "checksSkipped": skipped, "notApplicable": names(forensic.NOT_APPLICABLE),
        "periodEnd": day,
    }
    return summary, [{
        "ticker": ticker, "flag": name, "severity": result.outcome, "title": forensic.CHECKS[name].title, "detail": result.detail,
        "value": round(result.value, 4), "since": "", "periodEnd": day, "filed": "",
    } for name, result in raised.items()]


def save_companies(fetch=fetch_company):
    listed, rates = save_list(), fetch_rates()
    if not source.wait_for_yahoo():
        return "Yahoo is refusing all requests"
    items = list(listed.itertuples(index=False))
    with ThreadPoolExecutor(AT_ONCE) as pool:
        answers = list(pool.map(lambda item: fetch(item.ticker), items))
    found = [(item, answer) for item, answer in zip(items, answers) if answer]
    if len(found) < source.MIN_COVERAGE * len(items):
        return f"only {len(found)} of {len(items)} companies answered"
    rows, statements, measures, summaries, flags = [], [], [], [], []
    for item, answer in found:
        row, periods, measured, results = describe(item, answer, rates)
        summary, raised = flag_rows(item.ticker, periods, results)
        rows.append(row)
        statements.append(periods)
        measures.append(measured)
        summaries.append(summary)
        flags += raised
    correct_figures.save_quoted(pd.DataFrame(rows, columns=source.STOCK_COLUMNS), FOLDER)
    table = pd.concat([periods for periods in statements if len(periods)]).sort_values("ticker", kind="stable")
    table[["ticker", *table.columns.drop("ticker")]].to_parquet(FOLDER / "statements.parquet", index=False, row_group_size=2000)
    pd.DataFrame(measures).to_csv(FOLDER / "long_term.csv", index=False, float_format="%.6g")
    source.save_csv(pd.DataFrame(summaries), FOLDER / "forensic_summary.csv", index=False)
    source.save_csv(pd.DataFrame(flags, columns=forensic.FLAG_COLUMNS), FOLDER / "forensic_flags.csv", index=False)
    print(f"Saved {len(rows)} companies, {table['ticker'].nunique()} with statements and {len(flags)} red flags")
    return None


# ---------------------------------------------------------------- the other steps


def tickers():
    return pd.read_csv(FOLDER / correct_figures.QUOTED, keep_default_na=False, usecols=["ticker"])["ticker"].tolist()


def fetch_bars_of(ticker, actions=False, **span):
    """One symbol's bars from Yahoo, or None. Never raises. A daily bar has its date and a shorter one its moment in UTC.
    actions keeps the column with the dividends."""
    for attempt in range(ATTEMPTS):
        refused.wait()
        try:
            bars = yf.Ticker(ticker).history(**span, auto_adjust=False)
            if len(bars):
                bars.index = bars.index.tz_localize(None).normalize() if span["interval"] == "1d" else bars.index.tz_convert("UTC")
                return bars.rename(columns=str.lower).drop(columns=["capital gains"] if actions else ["dividends", "capital gains"], errors="ignore").rename_axis("date").assign(ticker=ticker).reset_index()
            if attempt:
                return None
        except YFRateLimitError:
            refused.start()
        except Exception as error:
            if attempt == ATTEMPTS - 1:
                print(f"    {ticker} has no bars: {type(error).__name__}: {error}", flush=True)
        time.sleep(WAITS[0] if attempt else 0)
    return None


def payouts_of(bars):
    """Every dividend of the past, in today's shares. finish_splits must have seen the bars, as it mends old amounts too."""
    return bars.loc[bars["dividends"] > 0, ["ticker", "date", "dividends"]].rename(columns={"dividends": "paid"})


def fetch_all_bars(symbols, **span):
    """The bars of many symbols, one below the other, without those that failed. Yahoo can give an empty answer for one that it
    has, so those are asked for again at the end."""
    found = {}
    for wait in (0, *AGAIN):
        missing = [symbol for symbol in symbols if symbol not in found]
        if not missing:
            break
        time.sleep(wait)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            found |= {symbol: bars for symbol, bars in zip(missing, pool.map(lambda ticker: fetch_bars_of(ticker, **span), missing)) if bars is not None}
    if missing := [symbol for symbol in symbols if symbol not in found]:
        print(f"::warning::No {span['interval']} bars for {len(missing)} symbols: {', '.join(missing[:30])}")
    return pd.concat([found[symbol] for symbol in symbols if symbol in found], ignore_index=True) if found else pd.DataFrame(columns=["ticker"])


def past_actions(bars):
    """Splits, bonus shares and dividends of the past ACTION_DAYS, from bars with Yahoo's columns for them."""
    recent = bars[bars["date"] >= pd.Timestamp.now(tz=INDIA.zone).tz_localize(None).normalize() - pd.Timedelta(days=ACTION_DAYS)]
    parts = [
        recent.loc[recent[column] > 0, ["date", "ticker", column]].rename(columns={column: "amount"}).assign(kind=kind)
        for column, kind in (("stock splits", "split"), ("dividends", "dividend")) if column in recent
    ]
    return pd.concat(parts)[["date", "ticker", "kind", "amount"]].sort_values(["date", "ticker"], ascending=[False, True])


def save_actions():
    """What companies gave their owners lately. Yahoo has no list for India, so it comes from each stock's own past."""
    wanted = tickers()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        found = [bars for bars in pool.map(lambda ticker: fetch_bars_of(ticker, actions=True, period="1mo", interval="1d"), wanted) if bars is not None]
    if len(found) < source.MIN_COVERAGE * len(wanted):
        return f"got {len(found)} of {len(wanted)} stocks"
    table = past_actions(pd.concat(found, ignore_index=True))
    source.save_csv(table.assign(date=table["date"].dt.strftime("%Y-%m-%d")), FOLDER / "actions.csv", index=False)
    print(f"{len(table)} splits and dividends")
    return None


def drop_wrong_days(bars):
    """Leaves out days on which Yahoo's price is a multiple or a fraction of the price just before and after.

    Its older Indian prices have days that miss an adjustment for a split, such as December 19 and 20, 2019 for the Nifty 50 fund.
    A real jump or crash stays, because the days after it are at the new price.
    """
    bars = bars.sort_values(["ticker", "date"], ignore_index=True)
    usual = bars.groupby("ticker")["close"].transform(lambda closes: closes.rolling(7, center=True, min_periods=4).median())
    return bars[(bars["close"] / usual).between(1 / WRONG_DAY, WRONG_DAY)]


def finish_splits(bars):
    """Carries a split through to a stock's first day, where Yahoo changed only its later prices for it.

    Trent gave one share for every two in June 2026. Yahoo lowered its prices back to January 1 alone, which left a fall of a third there.
    """
    bars = bars.sort_values(["ticker", "date"], ignore_index=True)
    splits, places = bars[bars["stock splits"] >= LEAST_SPLIT], bars.groupby("ticker").indices
    days, closes = bars["date"].to_numpy(), bars["close"].to_numpy()
    shares = np.ones(len(bars))  # today's for one of that day
    for ticker, day, times in splits[["ticker", "date", "stock splits"]].itertuples(index=False):
        rows = places[ticker]
        rows = rows[days[rows] < np.datetime64(day)]
        moves = closes[rows[1:]] / closes[rows[:-1]] * times
        steps = np.flatnonzero((moves >= 1 / SAME_STEP) & (moves <= SAME_STEP) & (days[rows[1:]] >= np.datetime64(day - pd.DateOffset(years=1))))
        if len(steps):
            shares[rows[:steps[-1] + 1]] *= times
    amounts = [*PRICES, *(["dividends"] if "dividends" in bars else [])]
    bars[amounts] = bars[amounts].div(shares, axis=0)
    bars["volume"] = bars["volume"] * shares
    return bars.drop(columns="stock splits")


def drop_other_levels(bars):
    """Starts a stock's past after its last impossible jump, such as Arihant's from 40 to 908 rupees over one weekend.

    The prices before it miss a split, or belong to a company before it was reorganized, so no gain may be measured from them.
    Yahoo's prices of dozens of large companies have such a jump on July 28, 2005.
    """
    bars = bars.sort_values(["ticker", "date"], ignore_index=True)
    jumps = ~(bars["close"] / bars.groupby("ticker")["close"].shift()).fillna(1).between(*NEW_LEVEL)
    return bars[jumps.groupby(bars["ticker"]).cumsum() == jumps.groupby(bars["ticker"]).transform("sum")]


def add_last_day(bars, snapshot):
    """Yahoo's past prices can miss the latest day for hours, for two in five stocks on December 24, 2026 and for every index on the 28th.
    Its quotes have it."""
    if not snapshot or snapshot["state"] == "REGULAR":
        return bars
    day = pd.Timestamp(market.session_date(snapshot))
    of_day = lambda row: row["time"] and countries.local(pd.Timestamp(row["time"], unit="s", tz="UTC"), INDIA).date() == day.date()  # noqa: E731
    traded = [{"ticker": symbol, **row} for symbol, row in snapshot["board"].items() if of_day(row)]  # indexes, funds and the rupee
    quotes = pd.DataFrame([*market.stock_table(snapshot).to_dict("records"), *traded]).rename(columns={"price": "close", "dayHigh": "high", "dayLow": "low"})
    known = bars.groupby("ticker")["date"].max()
    late = quotes[quotes["ticker"].isin(known.index[known < day])]
    rows = late.assign(date=day, **{"adj close": late["close"], "stock splits": 0.0, "dividends": 0.0})[[*bars.columns]].dropna()
    return pd.concat([bars, rows], ignore_index=True)


def keep_days(bars, from_yahoo):
    """Yahoo can lack a day for longer than one evening, so what add_last_day filled in is kept in FILLED until Yahoo has it.

    The first from_yahoo rows of bars are Yahoo's. The file has each price as it was that day, so later splits and dividends are
    taken off here, as Yahoo does with its own past prices.
    """
    path, columns = FOLDER / FILLED, ["ticker", "date", *PRICES, "volume"]
    filled = bars.iloc[from_yahoo:][columns]
    if path.exists():
        filled = pd.concat([pd.read_csv(path, keep_default_na=False, parse_dates=["date"]).astype({"volume": float}), filled]).drop_duplicates(["ticker", "date"], keep="last")
    known = pd.MultiIndex.from_frame(bars.iloc[:from_yahoo][["ticker", "date"]])
    filled = filled[~pd.MultiIndex.from_frame(filled[["ticker", "date"]]).isin(known)].sort_values(["date", "ticker"], ignore_index=True)
    filled.to_csv(path, index=False, date_format="%Y-%m-%d", compression={"method": "gzip", "mtime": 0})
    yahoo, rows = dict(tuple(bars.iloc[:from_yahoo].groupby("ticker"))), []
    for row in filled[filled["ticker"].isin(set(bars["ticker"]))].to_dict("records"):
        after = yahoo[row["ticker"]]
        after = after[after["date"] > row["date"]].sort_values("date")
        shares = after["stock splits"].where(after["stock splits"] > 0, 1).prod()
        row |= {name: row[name] / shares for name in PRICES} | {"volume": row["volume"] * shares, "stock splits": 0.0, "dividends": 0.0}
        paid = after["dividends"].iloc[0] / row["close"] if len(after) else 0
        rows.append(row | {"adj close": row["close"] * (1 - paid) * (after["adj close"].iloc[0] / after["close"].iloc[0] if len(after) else 1)})
    return pd.concat([bars.iloc[:from_yahoo], pd.DataFrame(rows, columns=bars.columns)], ignore_index=True) if rows else bars


def wide(bars, column):
    """One column per ticker and one row per day."""
    return bars.pivot(index="date", columns="ticker", values=column).sort_index().rename_axis(columns=None)


def month_ends(closes):
    """Ten years of month-end closes, without the month so far."""
    now = pd.Timestamp.now(tz=INDIA.zone).tz_localize(None)
    closes = closes[closes.index >= now - pd.DateOffset(years=10, months=3)]
    monthly = closes.groupby(closes.index.to_period("M")).last()
    monthly = monthly[monthly.index < now.to_period("M")]
    return monthly.set_axis(monthly.index.to_timestamp("M").strftime("%Y-%m-%d")).rename_axis("date").round(3)


def save_prices():
    """Every daily price file, worked out from one download of each company's whole past."""
    wanted = tickers()
    bars = fetch_all_bars([*wanted, *indian_markets.NAMES], period="max", interval="1d", actions=True)
    if bars["ticker"].nunique() < source.MIN_COVERAGE * len(wanted) or INDIA.benchmark not in bars["ticker"].unique():
        return f"got prices for {bars['ticker'].nunique()} of {len(wanted)} stocks"
    bars = bars.dropna(subset=PRICES).drop_duplicates(["ticker", "date"], keep="last")
    bars = source.drop_unfinished_day(bars.set_index("date").sort_index(), INDIA).reset_index()
    bars = finish_splits(drop_wrong_days(keep_days(add_last_day(bars, read_market()), len(bars))))
    last = bars.groupby("ticker")["date"].max().reindex([*indian_markets.INDEXES, *indian_markets.SECTORS])
    if len(late := last.index[last != last.max()]):  # their charts would compare today with the wrong close
        print(f"::warning::A day behind the other indexes, or missing: {', '.join(late)}")
    fetch_bars.save(payouts_of(bars), bars_file(price_bars.LOCAL_PAYOUTS))
    return write_prices(drop_other_levels(bars.drop(columns="dividends")), wanted)


def write_prices(bars, wanted):
    found = set(bars["ticker"].unique())
    listed = [ticker for ticker in wanted if ticker in found]
    own = bars[bars["ticker"].isin([*listed, *indian_markets.FUNDS])]
    dated = lambda table: table.set_axis(table.index.strftime("%Y-%m-%d")).rename_axis("date")  # noqa: E731
    adjusted, plain = wide(own, "adj close"), wide(own, "close")
    recent = adjusted[listed].iloc[-2 * source.YEAR:].dropna(how="all").round(4)
    source.save_daily_prices(dated(recent), FOLDER)
    funds = adjusted[list(indian_markets.FUNDS)].iloc[-source.YEAR:]
    source.save_csv(dated(funds).round(4), FOLDER / "fund_prices.csv", index=True)
    # Without dividends, over the same days as the returns that price_signals.py measures
    days = recent.index[-source.YEAR:]
    days = days[days >= funds[INDIA.benchmark].dropna().index[0]]
    returns = source.price_only(plain[listed].reindex(days).where(recent.loc[days].notna())).rename_axis("ticker")
    source.save_csv(returns.round(6), FOLDER / "price_returns.csv", index=True)
    for name, closes in (("monthly_prices", adjusted), ("monthly_closes", plain)):
        month_ends(closes[[*listed, INDIA.benchmark]]).to_csv(FOLDER / f"{name}.csv.gz", compression={"method": "gzip", "mtime": 0})
    five_years = own[own["date"] >= own["date"].max() - pd.DateOffset(years=5)].rename(columns=str.capitalize)
    days_of = {ticker: rows.set_index("Date")[fetch_volume.FIELDS] for ticker, rows in five_years[five_years["Ticker"].isin(listed)].groupby("Ticker")}
    source.save_csv(fetch_volume.measure_all(days_of).reindex(listed).rename_axis("ticker").round(4), FOLDER / "volume.csv", index=True)
    times = bars["adj close"] / bars["close"]
    fetch_bars.save(bars.assign(**{name: bars[name] * times for name in ("open", "high", "low", "close")}), bars_file(price_bars.LOCAL_FILE))
    return None


def save_estimates():
    """Forecasts, price targets and ownership. Yahoo has no named owners for India apart from a few insiders."""
    def read(ticker):
        answer = fetch_estimates.ask(lambda: YfData().get(fetch_estimates.URL.format(ticker), params=fetch_estimates.PARAMS, timeout=20), WAITS)
        found = ((answer or {}).get("quoteSummary") or {}).get("result")
        return (ticker, found[0]) if found else None

    wanted = tickers()
    results = {}
    for attempt in range(ESTIMATE_ROUNDS):  # Yahoo refuses a few in a row, and then takes a new login
        missing = [ticker for ticker in wanted if ticker not in results]
        if attempt and missing:
            print(f"    asking again for {len(missing)}", flush=True)
            time.sleep(refused.seconds)
            fetch_market.forget_login()
        with ThreadPoolExecutor(AT_ONCE) as pool:
            results |= dict(answer for answer in pool.map(read, missing) if answer)
    if len(results) < source.MIN_COVERAGE * len(wanted):
        return f"got estimates for {len(results)} of {len(wanted)} stocks"
    fetch_estimates.save(results, FOLDER, pd.Timestamp.now(tz=INDIA.zone).tz_localize(None))
    estimates = pd.read_csv(FOLDER / "estimates.csv", keep_default_na=False, na_values=[""])
    source.save_csv(drop_doubtful_past(estimates, pd.read_parquet(FOLDER / "statements.parquet")), FOLDER / "estimates.csv", index=False)
    return None


def save_reactions():
    """Which stocks usually lead or lag the Nifty 50 after a big move, see what_moves.py. It reads the prices that save_prices has just written."""
    place, path = what_moves.INDIA, bars_file(price_bars.LOCAL_FILE)
    path = path if path.exists() else price_bars.download(price_bars.RELEASE + path.name)
    if path is None:
        return "there are no prices to work with"
    stocks = pd.read_csv(FOLDER / "stock_data.csv", keep_default_na=False, na_values=[""]).set_index("ticker")
    since = price_bars.last_day(path) - fetch_reactions.FROM_DAY - pd.Timedelta(days=10)
    abroad = sorted({symbol for event in place.events.values() if event.night for symbol in (event.symbol, event.follows) if symbol})
    own = {event.symbol for event in place.events.values() if not event.night}
    closes = fetch_reactions.closes_of(path, {*stocks.index, place.market, *own}, since)
    days = closes.index[closes[place.market].notna()]
    night = source.drop_unfinished_day(source.download_closes(abroad, start=f"{since:%Y-%m-%d}"))
    if not {*abroad} <= {*night} or (days[-1] - night.index[-1]).days > 7:
        return "New York's prices didn't arrive"
    found = what_moves.measure(closes.loc[days].join(what_moves.night_before(night, days)), stocks["marketCap"].fillna(0), place)
    if not found["events"]:
        return "no event was found"
    fetch_reactions.save_what(found, FOLDER / fetch_reactions.WHAT_FILE.name)
    return None


def save_bars():
    """The bars of 15 minutes, for the charts of a day and of five days."""
    wanted = [*tickers(), *indian_markets.NAMES]
    bars = fetch_all_bars(wanted, period="60d", interval="15m")
    if bars["ticker"].nunique() < source.MIN_COVERAGE * len(wanted):
        return f"got bars of 15 minutes for {bars['ticker'].nunique()} of {len(wanted)} symbols"
    bars = bars.dropna(subset=["open", "high", "low", "close"])
    fetch_bars.save(drop_other_levels(bars).assign(volume=lambda rows: rows["volume"].fillna(0)), bars_file(price_bars.LOCAL_INTRADAY))
    return None


# ---------------------------------------------------------------- prices during the day


def state_of(state, now):
    """Yahoo calls the market closed at 3:30 PM, when its last prices can still be up to 15 minutes from coming."""
    now = countries.local(now, INDIA)
    last = pd.Timestamp.combine(now.date(), INDIA.closes).tz_localize(INDIA.zone) + pd.Timedelta(minutes=INDIA.delay)
    waiting = countries.trades_on(now.date(), INDIA) and now.time() >= INDIA.opens and now < last
    return "REGULAR" if waiting else state


def believable(row):
    """The stock's row, without its change for the day where that can't be right."""
    return row if row["change"] is None or DAY_MOVES[0] <= row["change"] <= DAY_MOVES[1] else row | {"change": None}


def time_of(rows):
    """When the prices are from, by the busiest stocks. A small one's last trade can be long before the close."""
    busiest = sorted(rows, key=lambda row: (row["price"] or 0) * (row["volume"] or 0), reverse=True)[:BUSIEST]
    return pd.Timestamp(pd.Series([row["time"] for row in busiest]).median(), unit="s", tz="UTC")


def read_market(waits=WAITS, timeout=30):
    """A snapshot of India's market as fetch_market.py makes them for the USA, without a calendar. None if too few stocks answered."""
    now = pd.Timestamp.now(tz="UTC")
    known = pd.read_csv(FOLDER / correct_figures.QUOTED, keep_default_na=False, usecols=["ticker", "company", "sector"])
    quotes = fetch_market.fetch_quotes([*indian_markets.NAMES, *known["ticker"]], waits, timeout)
    stocks = [
        believable(fetch_market.stock_row(row.ticker, row.company, row.sector, quotes[row.ticker], now))
        for row in known.itertuples(index=False) if fetch_market.usable(quotes.get(row.ticker))
    ]
    if len(stocks) < source.MIN_COVERAGE * len(known) or not fetch_market.usable(quotes.get(INDIA.index)):
        print(f"Got {len(stocks)} of {len(known)} stocks, which is too few to use.")
        return None
    index = quotes[INDIA.index]
    return {
        "country": INDIA.code, "taken": now.isoformat(timespec="seconds"),
        "marketTime": time_of(stocks).isoformat(timespec="seconds"),
        "state": state_of(pd.Series([quotes[row["ticker"]].get("marketState") for row in stocks]).mode().iloc[0], now),
        "indexes": [{"symbol": INDIA.index, "name": INDIA.index_name, "price": index["regularMarketPrice"], "change": fetch_market.change_of(index), "line": []}],
        "board": {symbol: fetch_market.board_row(quotes[symbol]) for symbol in indian_markets.NAMES if fetch_market.usable(quotes.get(symbol))},
        "funds": [{"ticker": ticker, **fetch_market.board_row(quotes[ticker])} for ticker in indian_markets.FUNDS if fetch_market.usable(quotes.get(ticker))],
        "stocks": stocks, "others": [], "sectors": [], "events": [],
    }


HOME = (INDIA.index, "^BSESN")  # the row at the top of Home, as in home_today.ROWS
_lines = {"due": 0, "kept": {}}  # they are renewed less often than the prices
_told = {"kept": None}  # the stories so far


def day_lines():
    if time.monotonic() >= _lines["due"]:
        _lines.update(due=time.monotonic() + fetch_market.LINES_EVERY, kept=fetch_market.fetch_day_lines(HOME))
    return _lines["kept"]


def save_live(waits=WAITS, timeout=30):
    snapshot = read_market(waits, timeout)
    if snapshot is None:
        return "Yahoo didn't answer for enough stocks"
    snapshot["lines"] = day_lines()
    file = FOLDER / feed.LOCAL_FILE.name
    if _told["kept"] is None:
        _told["kept"] = fetch_market.told_before(file, feed.REMOTE_INDIA)
    snapshot = fetch_market.with_stories(snapshot, _told["kept"], FOLDER)
    _told["kept"] = snapshot["told"]
    temporary = file.with_suffix(".tmp")
    temporary.write_bytes(feed.pack(snapshot))
    os.replace(temporary, file)
    print(f"{countries.local(snapshot['taken'], INDIA):%H:%M:%S} saved {len(snapshot['stocks'])} prices from {countries.local(snapshot['marketTime'], INDIA):%A %H:%M}", flush=True)
    return None


def publish():
    """Replaces the snapshot on GitHub that the app reads. The release holds every country's, so India's has a name of its own."""
    with tempfile.TemporaryDirectory() as folder:
        fetch_market.publish(shutil.copy(FOLDER / feed.LOCAL_FILE.name, Path(folder) / feed.REMOTE_INDIA.rsplit("/", 1)[-1]))


def publish_live():
    """One round of the watch. Returns what went wrong, if anything did, since one bad minute must not end the day."""
    try:
        with time_limit.within(fetch_market.ROUND_LIMIT):
            problem = save_live(fetch_market.WATCH_WAITS, 15)
            if not problem:
                publish()
    except Exception as error:
        problem = f"{type(error).__name__}: {error}"
    if problem:
        print(f"    {problem}", flush=True)
    return problem


def watch():
    """Publishes new prices every minute, until the last ones of the day have come through or GitHub's time is nearly up."""
    began = time.monotonic()
    country_day = countries.local(pd.Timestamp.now(tz="UTC"), INDIA)
    if not countries.trades_on(country_day.date(), INDIA):
        print("The exchange is closed today.")
        return None
    last = pd.Timestamp.combine(country_day.date(), INDIA.closes).tz_localize(INDIA.zone) + pd.Timedelta(minutes=INDIA.delay + 5)
    failures = 0
    while pd.Timestamp.now(tz="UTC") < last and time.monotonic() - began < fetch_market.WATCH_LIMIT:
        started = time.monotonic()
        if countries.local(pd.Timestamp.now(tz="UTC"), INDIA).time() >= INDIA.opens:
            failures = failures + 1 if publish_live() else 0
        if failures >= fetch_market.MOST_FAILURES:
            return "too many failures in a row"
        time.sleep(max(fetch_market.WATCH_EVERY - (time.monotonic() - started), 1) + 60 * min(failures, 10))
    return None


NOW = {"live": save_live, "watch": watch}  # only when asked for by name
def save_figures():
    """stock_data.csv, once the prices and estimates that correct it are there."""
    return correct_figures.save(INDIA)


STEPS = {
    "companies": save_companies, "prices": save_prices, "actions": save_actions, "estimates": save_estimates, "figures": save_figures, "bars": save_bars, "reactions": save_reactions,
}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    chosen, failed = sys.argv[1:] or list(STEPS), False
    for name in chosen:
        print(f"== {name}", flush=True)
        problem = (STEPS | NOW)[name]()
        if problem:
            print(f"NOT SAVED: {problem}. The old files were left alone.")
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
