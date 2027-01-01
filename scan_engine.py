"""Stock scans: the metrics, the query language and the ready-made scans.

Pure logic: no Streamlit, no network and no file access. The ready-made scans are in scan_library.py. A scan is a line of text such as

    Return on equity > 15 AND Forward P/E < 20 AND Total debt < 2 * EBITDA

Every ready-made scan is written in the same language, so anyone can read exactly what it asks for and
change it. Text typed by a visitor is parsed here and never handed to eval().

A blank number fails every comparison it appears in, including behind NOT, because it can't be checked.
"""

import re
from typing import NamedTuple

import numpy as np
import pandas as pd

import countries
from scan_library import SCANS
from screener_engine import in_core

PERCENT, TIMES, NUMBER, BILLIONS, DAYS, COUNT, LINK = "%", "x", "", "$B", "days", "count", "-1 to 1"
MAX_LENGTH = 1000
MAX_DEPTH = 10  # an opening bracket is read two ways, so deep nesting would get slow


class Field(NamedTuple):
    column: str
    unit: str
    group: str
    about: str
    aliases: tuple = ()


PRICE, TREND, VALUE, PROFIT, GROWTH, BALANCE, OWNERS, EVENTS, RISK, MARKET, TRADING = (
    "Price and Returns", "Trend", "Valuation", "Profitability", "Growth", "Balance Sheet", "Owners",
    "Results and Events", "Risk", "Against the Market", "Trading",
)

FIELDS = {
    "Price": Field("price", NUMBER, PRICE, "Latest share price in dollars"),
    "Market Cap": Field("marketCap", BILLIONS, PRICE, "What the whole company is worth on the stock market, in billions of dollars"),
    "1-Day Return": Field("return1d", PERCENT, PRICE, "Change on the last trading day"),
    "1-Week Return": Field("return1w", PERCENT, PRICE, "Change over 5 trading days"),
    "1-Month Return": Field("return1m", PERCENT, PRICE, "Change over 21 trading days"),
    "3-Month Return": Field("return3m", PERCENT, PRICE, "Change over 63 trading days"),
    "6-Month Return": Field("return6m", PERCENT, PRICE, "Change over 126 trading days"),
    "1-Year Return": Field("return1y", PERCENT, PRICE, "Change over a year, dividends included"),
    "3-Year Return": Field("return3y", PERCENT, PRICE, "Average yearly return over 3 years, dividends included"),
    "5-Year Return": Field("return5y", PERCENT, PRICE, "Average yearly return over 5 years, dividends included"),
    "10-Year Return": Field("return10y", PERCENT, PRICE, "Average yearly return over 10 years, dividends included"),
    "Return This Year": Field("returnYtd", PERCENT, PRICE, "Change since the last close of the previous calendar year"),
    "Below 52-Week High": Field("belowHigh", PERCENT, PRICE, "How far under the highest close of the past year"),
    "Above 52-Week Low": Field("aboveLow", PERCENT, PRICE, "How far over the lowest close of the past year"),
    "Below All-Time High": Field("belowAllTimeHigh", PERCENT, PRICE, "How far under the highest price ever"),
    "Upside to Analyst Target": Field("analystUpside", PERCENT, PRICE, "Gap between the price and the average analyst target"),
    "Dollar Volume": Field("dollarVolume", BILLIONS, PRICE, "Average value of shares traded a day, in billions"),

    "RSI": Field("rsi", NUMBER, TREND, "How fast the price has moved over 14 days, from 0 to 100. Under 30 means it fell fast, over 70 that it rose fast"),
    "Strength": Field("strength", NUMBER, TREND, "How well the price has done against every stock here, from 0 to 100. The last 3 months count double", ("Relative Strength",)),
    "Above 50-Day Average": Field("overAverage50", PERCENT, TREND, "How far the price is above its own average of the past 50 days. Negative means below"),
    "Above 200-Day Average": Field("overAverage200", PERCENT, TREND, "How far the price is above its own average of the past 200 days. Negative means below"),
    "50-Day Over 200-Day Average": Field("average50Over200", PERCENT, TREND, "Gap between the two averages. Positive in an uptrend"),
    "200-Day Average Slope": Field("average200Slope", PERCENT, TREND, "Change of the 200-day average over the last month"),
    "Days Since Golden Cross": Field("sinceGoldenCross", DAYS, TREND, "Trading days since the 50-day average rose above the 200-day"),
    "Days Since Death Cross": Field("sinceDeathCross", DAYS, TREND, "Trading days since the 50-day average fell below the 200-day"),
    "Days Since 52-Week High": Field("sinceHigh", DAYS, TREND, "Trading days since the highest close of the past year"),
    "Days Since 52-Week Low": Field("sinceLow", DAYS, TREND, "Trading days since the lowest close of the past year"),
    "Above Old 3-Year High": Field("overOldHigh", PERCENT, TREND, "Price against the best month-end of the 3 years before the last quarter"),
    "Volume Surge": Field("volumeSurge", TIMES, TREND, "Shares traded a day over 10 days, against the 3-month average"),
    "3-Month Return vs Sector": Field("vsSector3m", PERCENT, TREND, "Points ahead of the sector's median stock over 3 months"),
    "1-Year Return vs Sector": Field("vsSector1y", PERCENT, TREND, "Points ahead of the sector's median stock over a year"),

    "Opening Gap": Field("openGap", PERCENT, TRADING, "Opening price on the last trading day against the close before it"),
    "Last Day's Volume": Field("dayVolume", TIMES, TRADING, "Shares traded on the last day, against the average of the 50 days before"),
    "Weekly Volume Record": Field("weekVolumeRecord", TIMES, TRADING, "Shares traded over 5 days, against the busiest earlier 5 days in five years. 1 or more is a record"),
    "Monthly Volume Record": Field("monthVolumeRecord", TIMES, TRADING, "Shares traded over 21 days, against the busiest earlier 21 days in five years. 1 or more is a record"),
    "Volume Trend": Field("volumeTrend", TIMES, TRADING, "Average volume over the last month, against the 3 months before it"),
    "Volume on Rising Days": Field("upVolumeShare", PERCENT, TRADING, "Share of the last 50 days' volume that traded on days when the price rose"),
    "Big Up Days": Field("bigUpDays", COUNT, TRADING, "Of the last 10 trading days, those up at least 4% on 1.5 times the usual volume"),
    "Big Down Days": Field("bigDownDays", COUNT, TRADING, "Of the last 10 trading days, those down at least 4% on 1.5 times the usual volume"),
    "Days Since a Higher Close": Field("highestInDays", DAYS, TRADING, "Trading days since it last closed above today's price. Counts back five years at most, dividends left out"),

    "1-Week Return vs SPY": Field("vsMarket1w", PERCENT, MARKET, "Points ahead of SPY over a week"),
    "1-Month Return vs SPY": Field("vsMarket1m", PERCENT, MARKET, "Points ahead of SPY over a month"),
    "3-Month Return vs SPY": Field("vsMarket3m", PERCENT, MARKET, "Points ahead of SPY over 3 months"),
    "6-Month Return vs SPY": Field("vsMarket6m", PERCENT, MARKET, "Points ahead of SPY over 6 months"),
    "Return This Year vs SPY": Field("vsMarketYtd", PERCENT, MARKET, "Points ahead of SPY since the last close of the previous calendar year"),
    "1-Year Return vs SPY": Field("vsMarket1y", PERCENT, MARKET, "Points ahead of SPY over a year"),
    "3-Year Return vs SPY": Field("vsMarket3y", PERCENT, MARKET, "Points a year ahead of SPY over 3 years"),
    "5-Year Return vs SPY": Field("vsMarket5y", PERCENT, MARKET, "Points a year ahead of SPY over 5 years"),
    "10-Year Return vs SPY": Field("vsMarket10y", PERCENT, MARKET, "Points a year ahead of SPY over 10 years"),
    "Years Ahead of SPY": Field("yearsAhead", COUNT, MARKET, "Of the last five stretches of 12 months, how many the stock beat SPY in"),
    "Return in SPY's Last Big Fall": Field("returnInFall", PERCENT, MARKET, "Change while SPY went from its high to its low in the past year's deepest fall", ("Return in Market Fall",)),
    "Downside Capture": Field("downCapture", PERCENT, MARKET, "Average move on days when SPY fell, as a share of SPY's. Under 100 means smaller falls, below 0 means it tended to rise"),
    "Upside Capture": Field("upCapture", PERCENT, MARKET, "Average move on days when SPY rose, as a share of SPY's. Over 100 means bigger rises"),
    "Correlation with SPY": Field("correlationMarket", LINK, MARKET, "How closely daily moves follow SPY over the past year. 1 is in step, 0 is unrelated"),

    "Forward P/E": Field("forwardPE", NUMBER, VALUE, "Price compared with the profit analysts expect over the next 12 months. Lower is cheaper", ("Forward PE",)),
    "P/E": Field("trailingPE", NUMBER, VALUE, "Price compared with the past year's profit. Lower is cheaper", ("PE", "Trailing P/E")),
    "Price to 10-Year Earnings": Field("priceToIncome10y", NUMBER, VALUE, "Company value compared with its average yearly profit over 10 years, losses included. Lower is cheaper"),
    "PEG": Field("pegRatio", NUMBER, VALUE, "P/E compared with how fast profit is expected to grow. Lower means cheaper growth"),
    "Price to Book": Field("priceToBook", NUMBER, VALUE, "Price compared with what the company owns after paying its debts", ("P/B", "PB")),
    "Price to Sales": Field("priceToSales", NUMBER, VALUE, "Price compared with a year of sales", ("P/S", "PS")),
    "EV to EBITDA": Field("evToEbitda", NUMBER, VALUE, "Company value with debt, compared with a year of profit before interest, tax and wear on equipment", ("EV/EBITDA",)),
    "Free Cash Flow Yield": Field("fcfYield", PERCENT, VALUE, "Cash left in a year after running the business and buying equipment, as a share of what the company is worth", ("FCF Yield",)),
    "Earnings Yield": Field("earningsYield", PERCENT, VALUE, "Operating profit in a year, as a share of what the company is worth with its debt"),
    "Dividend Yield": Field("dividendYield", PERCENT, VALUE, "Cash paid to shareholders in a year, as a share of the price"),
    "Payout Ratio": Field("payoutRatio", PERCENT, VALUE, "Share of the profit paid out to shareholders. Over 100% is more than it earned"),
    "Magic Formula Rank": Field("magicRank", COUNT, VALUE, "Joint rank on earnings yield and return on capital. 1 is best. Leaves out financials and utilities"),

    "Return on Equity": Field("returnOnEquity", PERCENT, PROFIT, "Yearly profit as a share of the owners' money in the business. Higher is better", ("ROE",)),
    "Return on Assets": Field("returnOnAssets", PERCENT, PROFIT, "Yearly profit as a share of everything the company owns", ("ROA",)),
    "ROCE": Field("roce", PERCENT, PROFIT, "Yearly operating profit as a share of all the money put in, by owners and lenders. Higher is better", ("Return on Capital Employed",)),
    "Gross Margin": Field("grossMargins", PERCENT, PROFIT, "Share of sales left after the cost of making the product"),
    "Operating Margin": Field("operatingMargins", PERCENT, PROFIT, "Share of sales left after running costs, latest quarter as reported, one-off costs included", ("OPM",)),
    "Net Margin": Field("profitMargins", PERCENT, PROFIT, "Share of sales left as profit"),
    "Piotroski Score": Field("piotroski", COUNT, PROFIT, "Nine yes or no tests of improving finances. 9 is best", ("F-score",)),
    "Weakest Yearly ROE": Field("weakestRoe", PERCENT, PROFIT, "Worst return on equity in up to 10 years, 5 at least"),
    "Years of Positive Free Cash Flow": Field("positiveFcfYears", COUNT, PROFIT, "Out of the last 11 years on file"),

    "Revenue Growth": Field("revenueGrowth", PERCENT, GROWTH, "Sales in the latest quarter compared with a year earlier", ("Sales Growth",)),
    "Profit Growth": Field("quarterIncomeGrowth", PERCENT, GROWTH, "Latest quarter's net income against a year earlier. Blank if either was a loss"),
    "3-Year Sales Growth": Field("revenueGrowth3y", PERCENT, GROWTH, "Average per year"),
    "5-Year Sales Growth": Field("revenueGrowth5y", PERCENT, GROWTH, "Average per year"),
    "10-Year Sales Growth": Field("revenueGrowth10y", PERCENT, GROWTH, "Average per year"),
    "5-Year Profit Growth": Field("incomeGrowth5y", PERCENT, GROWTH, "Average per year"),
    "Weakest Yearly Sales Growth": Field("weakestSalesGrowth", PERCENT, GROWTH, "Worst year in up to 10, 5 at least"),
    "Sales Speed-Up": Field("salesSpeedup", PERCENT, GROWTH, "Points by which the latest quarter grew faster than the year as a whole"),
    "Operating Margin Change": Field("quarterMarginChange", PERCENT, GROWTH, "Points gained since the same quarter a year earlier"),
    "Forecast Change": Field("forecastChange", PERCENT, GROWTH, "How much analysts raised or cut the profit they expect over the next 12 months, in the past 90 days. -100% means they now expect a loss"),
    "Analysts Forecasting": Field("forecastAnalysts", COUNT, GROWTH, "How many analysts forecast the company's profit"),
    "Analysts Raising": Field("analystsRaising", COUNT, GROWTH, "How many analysts raised their profit forecast in the past 30 days"),
    "Analysts Cutting": Field("analystsCutting", COUNT, GROWTH, "How many analysts cut their profit forecast in the past 30 days"),
    "Quarterly Profit": Field("quarterIncomeB", BILLIONS, GROWTH, "Latest quarter's net income, in billions"),
    "Quarterly Profit a Year Ago": Field("quarterIncomeYearAgoB", BILLIONS, GROWTH, "In billions"),

    "Debt to Equity": Field("debtToEquity", TIMES, BALANCE, "Borrowed money and leases compared with the owners' money in the business. Lower is safer", ("D/E",)),
    "Current Ratio": Field("currentRatio", TIMES, BALANCE, "Cash and money coming in within a year, compared with bills due within a year. Under 1 can be a warning"),
    "Cash": Field("totalCashB", BILLIONS, BALANCE, "Cash and short-term investments, in billions"),
    "Total Debt": Field("totalDebtB", BILLIONS, BALANCE, "In billions", ("Debt",)),
    "Free Cash Flow": Field("freeCashflowB", BILLIONS, BALANCE, "Cash left after running the business and buying equipment, over the past year, in billions", ("FCF",)),
    "Sales": Field("totalRevenueB", BILLIONS, BALANCE, "Past twelve months, in billions", ("Revenue",)),
    "EBITDA": Field("ebitdaB", BILLIONS, BALANCE, "Profit before interest, tax and wear on equipment, in billions"),
    "1-Year Debt Change": Field("debtChange1y", PERCENT, BALANCE, "Negative means debt was paid down"),
    "3-Year Debt Change": Field("debtChange3y", PERCENT, BALANCE, "Negative means debt was paid down"),
    "1-Year Plant Growth": Field("fixedAssetGrowth1y", PERCENT, BALANCE, "Growth of property, plant and equipment"),
    "3-Year Plant Growth": Field("fixedAssetGrowth3y", PERCENT, BALANCE, "Total growth of property, plant and equipment"),
    "1-Year Share Change": Field("shareChange1y", PERCENT, BALANCE, "Negative means the company bought back shares"),
    "3-Year Share Change": Field("shareChange3y", PERCENT, BALANCE, "Negative means the company bought back shares"),

    "Insider Ownership": Field("insiderShare", PERCENT, OWNERS, "Share of the company held by its executives, directors and largest private owners"),
    "Institutional Ownership": Field("institutionShare", PERCENT, OWNERS, "Share held by funds. Can pass 100% when shares are lent out"),
    "Insider Buyers": Field("insiderBuyers", COUNT, OWNERS, "Insiders who bought on the open market in the past 90 days"),
    "Insider Sellers": Field("insiderSellers", COUNT, OWNERS, "Insiders who sold on the open market in the past 90 days"),
    "Insider Buying": Field("insiderBoughtM", "$M", OWNERS, "Open-market purchases in the past 90 days, in millions"),
    "Insider Selling": Field("insiderSoldM", "$M", OWNERS, "Open-market sales in the past 90 days, in millions"),
    "Large Owners Adding": Field("institutionsAdding", COUNT, OWNERS, "Of the ten largest institutions, how many raised their stake by over 1%"),
    "Large Owners Cutting": Field("institutionsCutting", COUNT, OWNERS, "Of the ten largest institutions, how many cut their stake by over 1%"),
    "Short Interest": Field("shortShare", PERCENT, OWNERS, "Share of the traded stock sold short, a bet that it falls"),

    "Days to Results": Field("daysToResults", DAYS, EVENTS, "Calendar days until the next quarterly report. Often an estimate"),
    "Days Since Results": Field("daysSinceResults", DAYS, EVENTS, "Calendar days since the last quarterly report"),
    "Return Since Results": Field("returnSinceResults", PERCENT, EVENTS, "Change since the close before the last quarterly report"),
    "Years Listed": Field("yearsListed", NUMBER, EVENTS, "Years since the first trade that Yahoo has on record"),

    "Beta": Field("beta", NUMBER, RISK, "How strongly the stock moved with its own country's market over five years of months. 1 is average"),
    "Volatility": Field("volatility", PERCENT, RISK, "How much the price swings over a year. Higher is a bumpier ride"),
    "5-Year Worst Fall": Field("worstFall5y", PERCENT, RISK, "Deepest drop from a high in the past 5 years, from month-end prices"),
    "Red Flags": Field("redFlags", COUNT, RISK, "Warning signs found in the SEC filings. Blank when nothing could be checked"),
}


# ---------------------------------------------------------------- one table with every metric


# Columns the derived ones are made from, or that a page shows as they are.
SOURCE_COLUMNS = {
    "allTimeHigh", "analystTarget", "averageVolume", "averageVolume10d", "operatingIncome", "enterpriseValue",
    "returnOnCapital", "totalCash", "totalDebt", "totalRevenue", "ebitda", "quarterIncome", "quarterIncomeYearAgo",
    "quarterSalesGrowth", "industry", "trailingEps", "nextEarnings", "nextEarningsIsEstimate", "lastEarnings",
    "listedSince", "insiderBought", "insiderSold", "averageIncome10y",
}


def company_unit(country):
    """What company-sized amounts are counted in: billions of dollars, or crores of rupees."""
    return countries.CRORE if country.currency == "INR" else 1e9


def _unit_of(table):
    return company_unit(countries.of(table.index[0]) if len(table) else countries.US)


def measurable(table):
    """Names of the metrics that have a value for at least one stock. Some can't be had in every country."""
    return [name for name, field in FIELDS.items() if table[field.column].notna().any()]


def build_table(stocks, signals, long_term, flags, insiders, institutions, today):
    """Join everything on ticker and add the derived columns. Missing tables may be empty frames."""
    out = stocks.set_index("ticker", drop=False)
    out.index.name = None
    for extra in (signals, long_term, insiders, institutions):
        out = out.join(extra[[column for column in extra if column not in out]])
    absent = sorted((SOURCE_COLUMNS | {field.column for field in FIELDS.values()}) - set(out))
    out = out.join(pd.DataFrame(np.nan, index=out.index, columns=absent))
    today = pd.Timestamp(today)

    def ratio(top, bottom):
        return out[top] / out[bottom].where(out[bottom] > 0)

    out["fcfYield"] = ratio("freeCashflow", "marketCap")
    out["belowAllTimeHigh"] = (1 - ratio("price", "allTimeHigh")).clip(lower=0)
    out["analystUpside"] = ratio("analystTarget", "price") - 1
    out["volumeSurge"] = ratio("averageVolume10d", "averageVolume")
    out["dollarVolume"] = out["averageVolume"] * out["price"]
    out["priceToIncome10y"] = ratio("marketCap", "averageIncome10y")
    out["earningsYield"] = ratio("operatingIncome", "enterpriseValue")
    for name in ("freeCashflow", "totalCash", "totalDebt", "totalRevenue", "ebitda", "quarterIncome", "quarterIncomeYearAgo"):
        out[f"{name}B"] = out[name] / _unit_of(out)
    dates = {name: pd.to_datetime(out[name], errors="coerce") for name in ("nextEarnings", "lastEarnings", "listedSince")}
    ahead, behind = (dates["nextEarnings"] - today).dt.days, (today - dates["lastEarnings"]).dt.days
    out["daysToResults"], out["daysSinceResults"] = ahead.where(ahead >= 0), behind.where(behind >= 0)
    out["yearsListed"] = (today - dates["listedSince"]).dt.days / 365.25

    # Nobody trading is a real zero here, as long as the file with the trades exists.
    if len(insiders):
        out["insiderBoughtM"], out["insiderSoldM"] = (out[c].fillna(0) / 1e6 for c in ("insiderBought", "insiderSold"))
        out[["insiderBuyers", "insiderSellers"]] = out[["insiderBuyers", "insiderSellers"]].fillna(0)
    if len(flags):
        checked = flags[flags["status"] != "unavailable"]
        out["redFlags"] = checked["flags"].reindex(out.index).astype(float)

    # Greenblatt leaves out financials and utilities, whose capital means something different, and very small companies.
    eligible = ~out["sector"].isin(["Financials", "Utilities"]) & in_core(out)
    pair = out.loc[eligible, ["earningsYield", "returnOnCapital"]].dropna().astype(float)
    if len(pair):
        out["magicRank"] = pair.rank(ascending=False).sum(axis=1).rank(method="min")
    return out.copy()  # joins the many columns added above into one block


def in_units(table, name):
    """One metric as people write it: 15 for 15%, billions of dollars or crores of rupees for company-sized amounts."""
    field = FIELDS[name]
    values = pd.to_numeric(table[field.column], errors="coerce").astype(float)
    if field.unit == PERCENT:
        return values * 100
    if field.column in ("marketCap", "dollarVolume"):
        return values / _unit_of(table)
    return values


# ---------------------------------------------------------------- the query language


class QueryError(ValueError):
    """The message is written for the person who typed the query."""


_SPELLINGS = [  # with the names that India's pages show, such as 1-Year Return vs Nifty 50
    (alias, name) for name, field in FIELDS.items() for alias in (name, *field.aliases, countries.words(name, countries.INDIA))
]
NAMES = {alias.lower(): name for alias, name in _SPELLINGS}
SPELLED = {alias.lower(): alias for alias, _ in _SPELLINGS}
# Longest first, so that "Total debt" isn't read as "Debt". A name must not run on into another word.
_NAME = re.compile(
    "(?:" + "|".join(
        re.escape(name).replace(r"\ ", r"\s+") for name in sorted(NAMES, key=len, reverse=True)
    ) + r")(?![\w])", re.IGNORECASE,
)
_NUMBER = re.compile(r"(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)%?")
_SYMBOL = re.compile(r">=|<=|!=|==|[<>=()+\-*/]")
_WORD = re.compile(r"(AND|OR|NOT)\b", re.IGNORECASE)
COMPARE = {
    ">": lambda a, b: a > b, "<": lambda a, b: a < b, ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
    "=": lambda a, b: a == b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}


def _tokens(text):
    if len(text) > MAX_LENGTH:
        raise QueryError(f"That's longer than {MAX_LENGTH:,} characters. Try fewer rules.")
    found, at = [], 0
    while at < len(text):
        if text[at].isspace():
            at += 1
            continue
        for kind, pattern in (("word", _WORD), ("field", _NAME), ("number", _NUMBER), ("symbol", _SYMBOL)):
            match = pattern.match(text, at)
            if match:
                found.append((kind, match[0]))
                at = match.end()
                break
        else:
            rest = re.match(r"[^<>=()+*]{1,40}", text[at:])
            raise QueryError(f'"{(rest[0] if rest else text[at]).strip()}" isn\'t a metric or number this can read.')
    return found


class _Parser:
    """Reads a query and works it out over a whole table at once.

    Each condition gives two columns: whether it holds, and whether it could be checked at all.
    """

    def __init__(self, text, table):
        self.tokens, self.at, self.depth = _tokens(text), 0, 0
        self.table = table
        self.used = []

    def peek(self):
        return self.tokens[self.at] if self.at < len(self.tokens) else (None, "")

    def take(self, *wanted):
        kind, text = self.peek()
        if kind in ("symbol", "word") and text.upper() in wanted:
            self.at += 1
            return text.upper()
        return None

    def deeper(self):
        if self.depth >= MAX_DEPTH:
            raise QueryError("That has too many brackets inside each other.")
        self.depth += 1

    def finish(self):
        if self.at < len(self.tokens):
            raise QueryError(f'Add AND or OR before "{self.peek()[1]}".')

    def any_of(self):
        holds, known = self.all_of()
        while self.take("OR"):
            other, other_known = self.all_of()
            holds, known = holds | other, known & other_known
        return holds, known

    def all_of(self):
        holds, known = self.condition()
        while self.take("AND"):
            other, other_known = self.condition()
            holds, known = holds & other, known & other_known
        return holds, known

    def condition(self):
        self.deeper()
        try:
            if self.take("NOT"):
                holds, known = self.condition()
                return ~holds & known, known
            start, problem = self.at, None
            if self.take("("):
                # The bracket may hold conditions, or only the start of some arithmetic.
                try:
                    result = self.any_of()
                    if self.take(")") and self.peek()[1] not in (*COMPARE, "+", "-", "*", "/"):
                        return result
                except QueryError as error:
                    problem = error
                self.at = start
            left = self.total()
            sign = self.take(*COMPARE)
            if not sign:
                raise problem or QueryError("Each rule needs a comparison, such as Return on Equity > 15.")
            right = self.total()
            known = np.isfinite(left) & np.isfinite(right)
            return COMPARE[sign](left, right) & known, known
        finally:
            self.depth -= 1

    def total(self):
        value = self.product()
        while sign := self.take("+", "-"):
            other = self.product()
            value = value + other if sign == "+" else value - other
        return value

    def product(self):
        value = self.single()
        while sign := self.take("*", "/"):
            other = self.single()
            value = value * other if sign == "*" else value / other.where(other != 0)
        return value

    def single(self):
        self.deeper()
        try:
            if self.take("-"):
                return -self.single()
            if self.take("("):
                value = self.total()
                if not self.take(")"):
                    raise QueryError("A closing bracket is missing.")
                return value
            kind, text = self.peek()
            self.at += 1
            if kind == "number":
                return pd.Series(float(text.rstrip("%").replace(",", "")), index=self.table.index)
            if kind == "field":
                name = NAMES[" ".join(text.lower().split())]
                self.used.append(name)
                return in_units(self.table, name)
            raise QueryError(f'Expected a metric or a number{f" before {text!r}" if text else " at the end"}.')
        finally:
            self.depth -= 1


def with_names(text):
    """The query with every metric spelled as on the site, because older ones were saved with small letters."""
    return re.sub(r"(?<!\w)" + _NAME.pattern, lambda found: SPELLED[" ".join(found[0].lower().split())], text, flags=re.IGNORECASE)


def split_rules(text):
    """The separate rules of a query, for showing them one by one. A query with OR stays in one piece."""
    tokens, depth, starts, words = _tokens(text), 0, [0], []
    for position, (kind, value) in enumerate(tokens):
        depth += {"(": 1, ")": -1}.get(value, 0) if kind == "symbol" else 0
        if kind == "word" and depth == 0:
            words.append(value.upper())
            if value.upper() == "AND":
                starts.append(position + 1)
    if "OR" in words:
        return [" ".join(value for _, value in tokens)]
    ends = [*(start - 1 for start in starts[1:]), len(tokens)]
    pieces = (" ".join(value for _, value in tokens[a:b]) for a, b in zip(starts, ends))
    return [piece.replace("( ", "(").replace(" )", ")") for piece in pieces]


def metrics_in(text):
    """Names of the metrics a query uses, in order, without running it."""
    return list(dict.fromkeys(NAMES[" ".join(value.lower().split())] for kind, value in _tokens(text) if kind == "field"))


def run_query(table, text):
    """(matching rows, names of the metrics used, rows that couldn't be fully checked)."""
    if not text.strip():
        raise QueryError("Write at least one rule, such as Return on Equity > 15.")
    parser = _Parser(text, table)
    holds, known = parser.any_of()
    parser.finish()
    return table[holds], list(dict.fromkeys(parser.used)), int((~known).sum())


def compute_ratio(table, text):
    """A custom column, such as Cash / Market Cap."""
    if not text.strip():
        raise QueryError("Write a formula, such as Cash / Market Cap.")
    parser = _Parser(text, table)
    value = parser.total()
    if parser.at < len(parser.tokens):
        raise QueryError(f'Can\'t use "{parser.peek()[1]}" in a formula. Use + - * / and brackets.')
    if not parser.used:
        raise QueryError("A formula needs at least one metric.")
    return value.replace([np.inf, -np.inf], np.nan)


def match_all(table, screens=SCANS):
    """True or False per stock (rows) and ready-made scan (columns)."""
    return pd.DataFrame({
        key: table.index.isin(run_query(table, scan.query)[0].index) for key, scan in screens.items()
    }, index=table.index)


def best_matches(matches):
    """Stocks by the number of ready-made scans they appear in, with the warnings counted apart."""
    warnings = [key for key, scan in SCANS.items() if scan.warning and key in matches]
    out = pd.DataFrame({
        "scans": matches.drop(columns=warnings).sum(axis=1), "warnings": matches[warnings].sum(axis=1),
    })
    return out[out["scans"] > 0].sort_values(["scans", "warnings"], ascending=[False, True], kind="stable")
