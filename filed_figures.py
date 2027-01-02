"""Makes the key figures of every company right before they are saved: from its own reports where they allow it.

Pure logic: no Streamlit, no network, no file access. correct_figures.py reads and writes the files.

Yahoo's ready-made figures are good for prices and poor for some of the rest. Compared with the SEC filings in December
2026, its free cash flow was more than a quarter off for half of the companies, because it takes other items off as well.
It measures the beta of Indian stocks against the American market, caps the net margin of companies with large losses at
zero, and shows a yield for companies that stopped paying. So the rule is: the figure from the company's report wins
whenever the checks below pass, Yahoo's stays where there is no report to compare it with, and a figure that can't be true
is left blank. A blank is better than a wrong number.

Definitions, which the pages repeat:
- free cash flow: cash from operations less spending on equipment, for the last twelve months. Blank when the newest report
  doesn't state both, because an older figure would pass for a new one
- trailing earnings per share: diluted, as reported, from the businesses the company still has if it states those
- expected P/E: the price over what analysts expect for the next twelve months
- operating margin: the latest quarter as reported, with one-off costs. Yahoo's leaves those out
- beta: 60 months of returns against the fund that stands for the stock's own market

Limits:
- Yahoo's figure stays for companies without readable reports, mostly small or foreign ones. It can't be checked.
- Total debt, book value, return on equity, ownership and short interest are Yahoo's, checked only for impossible values.
- After a company sold a business, twelve months can't be added up until its next annual report. The ratios that need them
  are blank until then.
"""

import numpy as np
import pandas as pd

import stock_facts as facts

MILLION = 1e6
NEWER = 20  # days; a quarter this much later than the newest report means that the report is out of date
OLDEST_REPORT = 550  # days
CASH_BEHIND, CASH_BEHIND_ELSEWHERE = 20, 370  # days that the cash flows may be older than the rest of the reports, in the US and elsewhere
AGREE = (0.7, 1.4)  # the P/E from one share and the one from the whole company may differ this much. A split differs by more
STALE_PRICE = 0.01  # a price this far from the last close is an old one
MOVING = ["price", "marketCap", "trailingPE", "forwardPE", "priceToBook", "priceToSales", "pegRatio", "dividendYield", "trailingEps", "forwardEps",
          "yearHigh", "allTimeHigh", "enterpriseValue", "evToEbitda"]  # what a new price changes, or a split
OF_ONE_SHARE = ["trailingPE", "forwardPE", "priceToBook", "pegRatio", "dividendYield", "trailingEps", "forwardEps"]
SPLIT_SIZE = 0.25  # beyond this, the difference is probably a split, and what is a figure for one share is unknown, unless the closes show that the price really moved
SAVED_WITHIN, SAME_PRICE = 15, 0.02  # closes back to the day a price was saved, and how far it may lie from the close of its day
LEAP = 5  # more than this in two weeks without a split on record is a merger of shares that the closes miss
BETA_MONTHS, LEAST_MONTHS = 60, 36
PAID_WITHIN = 14  # months
OLD_FORECAST = 100  # days
FORECASTS_APART = 1.2  # Yahoo's two forecasts for next year may differ this much. Beyond it, one of them counts other costs
LEAST_SALES = 0.9  # of Yahoo's. Sales far below them can be a part of the total, so the last four quarters have to confirm them
BOOK_APART = 10  # Yahoo's price to book may differ from the reports' by minority owners and preferred stock, but not by more

# What a figure can be. Anything outside is a mistake in the source, or a ratio with next to nothing below the line.
BELIEVABLE = {
    "grossMargins": (-1, 1), "operatingMargins": (-10, 1), "profitMargins": (-10, 10), "returnOnEquity": (-10, 10),
    "returnOnAssets": (-10, 10), "revenueGrowth": (-1, 20), "earningsGrowth": (-1000, 1000), "beta": (-3, 6),
    "dividendYield": (0, 0.5), "payoutRatio": (0, 100), "insiderShare": (0, 1), "institutionShare": (0, 2), "shortShare": (0, 1.5),
    "priceToSales": (0, 1e5), "priceToBook": (-1000, 1000),
    "evToEbitda": (-1e4, 1e4), "debtToEquity": (0, 1000), "currentRatio": (0, 1000), "pegRatio": (-1000, 1000),
}
# A zero here means that Yahoo doesn't know.
ZERO_IS_UNKNOWN = ("grossMargins", "shortShare", "profitMargins", "operatingMargins", "returnOnEquity", "returnOnAssets", "beta")


def _newest(periods, kinds):
    rows = periods[periods["kind"].isin(kinds)].sort_values("periodEnd", kind="stable")
    return rows.drop_duplicates("ticker", keep="last").set_index("ticker")


def from_reports(periods):
    """One row per ticker with what its newest reports say, in dollars or rupees.

    changed is true for a company whose latest twelve months can't be added up, because it sold or bought a business.
    """
    latest, quarter = _newest(periods, ["year", "ttm"]), periods[periods["kind"].eq("quarter")]
    out = pd.DataFrame(index=latest.index)
    out["reported"] = pd.to_datetime(latest["periodEnd"])
    out["revenue"], out["netIncome"] = latest["revenue"] * MILLION, latest["netIncome"] * MILLION
    keep = latest["epsContinuing"] if "epsContinuing" in latest else pd.Series(np.nan, latest.index)
    out["eps"], out["epsTotal"] = keep.fillna(latest["eps"]), latest["eps"]
    # Indian companies report cash flows once or twice a year, so this can be from an earlier period than the rest.
    cash = _newest(periods.dropna(subset=["operatingCash", "capitalSpending"]), ["year", "ttm"])
    out["freeCashflow"] = ((cash["operatingCash"] - cash["capitalSpending"]) * MILLION).reindex(out.index)
    out["cashReported"] = pd.to_datetime(cash["periodEnd"]).reindex(out.index)
    out["isBank"] = latest["isBank"].astype(bool)

    quarter = quarter.sort_values(["ticker", "periodEnd"], kind="stable")
    last = quarter.drop_duplicates("ticker", keep="last").set_index("ticker").reindex(out.index)
    before = quarter[quarter.groupby("ticker").cumcount(ascending=False).eq(4)].set_index("ticker").reindex(out.index)
    a_year = (pd.to_datetime(last["periodEnd"]) - pd.to_datetime(before["periodEnd"])).dt.days.between(350, 380)
    out["quarterEnd"] = pd.to_datetime(last["periodEnd"])
    out["operatingMargins"] = last["operatingIncome"] / last["revenue"].where(last["revenue"] > 0)
    out["revenueGrowth"] = (last["revenue"] / before["revenue"].where(before["revenue"] > 0) - 1).where(a_year)
    out["earningsGrowth"] = (last["netIncome"] / before["netIncome"].where(before["netIncome"] > 0) - 1).where(a_year)
    sheet = periods[periods["equity"].notna()].sort_values("periodEnd", kind="stable").drop_duplicates("ticker", keep="last").set_index("ticker")
    out["equity"] = sheet["equity"].reindex(out.index) * MILLION
    # The latest quarter can only be trusted when it was read the same way as the twelve months.
    four = quarter.groupby("ticker").tail(4).groupby("ticker")["revenue"].agg(["sum", "count"]).reindex(out.index)
    out["changed"] = latest["kind"].eq("ttm") & latest["revenue"].isna() & four["count"].eq(4)
    out["confirmed"] = four["count"].eq(4) & ((four["sum"] / latest["revenue"] - 1).abs() <= 0.02)
    apart = latest["kind"].eq("ttm") & latest["revenue"].notna() & (four["count"].eq(4) & ((four["sum"] / latest["revenue"] - 1).abs() > 0.02))
    out.loc[apart, ["operatingMargins", "revenueGrowth"]] = np.nan
    return out


def betas(monthly, market):
    """How strongly each stock moved with its own market over 60 months, from month-end closes with dividends."""
    closes = monthly.where(monthly > 0).iloc[-BETA_MONTHS - 1:]
    returns = closes.pct_change(fill_method=None).iloc[1:]
    index = returns.pop(market)
    enough = returns.notna().sum() >= LEAST_MONTHS
    return pd.Series({ticker: own.cov(index) / index[own.notna()].var() for ticker, own in returns.loc[:, enough].items()}, name="beta", dtype=float)


def paid_lately(with_dividends, quoted):
    """What each stock paid in the past PAID_WITHIN months, as a share of its price. NaN where that isn't known.

    Closes with dividends are lowered for each payment since, so their ratio to the quoted closes shows what was paid later.
    Yahoo has no payments at all for some stocks that do pay, and then the ratio is 1 in every month.
    """
    shared = with_dividends.columns.intersection(quoted.columns)
    ratio = with_dividends[shared] / quoted[shared].where(quoted[shared] > 0)
    paid = 1 - ratio.iloc[-PAID_WITHIN] / ratio.iloc[-PAID_WITHIN:].max().clip(lower=1)
    return paid.where((ratio - 1).abs().max() > 0.0005)


def expected_earnings(estimates, today):
    """Earnings per share that analysts expect for the next twelve months, by ticker."""
    if estimates.empty:
        return pd.Series(dtype=float)
    fresh = estimates[pd.to_datetime(estimates["thisEnd"]) >= pd.Timestamp(today) - pd.Timedelta(days=OLD_FORECAST)]
    return pd.Series({ticker: facts.forecasts(row, pd.Timestamp(today))[1] for ticker, row in fresh.iterrows()}, dtype=float)


YEAR_RANGE = 1.5  # how many times further than the year's closes a price within a day may lie


def _close_when_saved(price, closes):
    """Each stock's close on the day its figures were saved, in today's shares: the day whose closes are the saved prices of the most stocks."""
    recent = closes.iloc[-SAVED_WITHIN:].reindex(columns=price.index)
    same = ((recent / price - 1).abs() <= SAME_PRICE).sum(axis=1)
    return recent.loc[same.idxmax()] if same.any() else pd.Series(np.nan, index=price.index)


def _use_last_close(stocks, closes, apart=STALE_PRICE):
    """Put a price right that is further than that from the last close, with the figures that depend on it.

    Closes are in today's shares, and a saved price isn't after a split. So a saved price that was the close of its day moved for real, by any
    amount. After a split the company's value moved from that day's close, and what is a figure for one share is blank.
    """
    last = closes.iloc[-1].reindex(stocks.index)
    price = stocks["price"].where(stocks["price"] > 0)
    ratio, then = last / price, _close_when_saved(price, closes)
    old = (ratio - 1).abs() > apart
    believed = (last / then).between(1 / LEAP, LEAP)
    split = old & ((ratio - 1).abs() > SPLIT_SIZE) & ~(believed & ((then / price - 1).abs() <= SAME_PRICE))
    for name in ("marketCap", "priceToSales"):
        stocks.loc[split & believed, name] *= last / then
    for name in ("marketCap", "trailingPE", "forwardPE", "priceToBook", "priceToSales", "pegRatio"):
        stocks.loc[old & ~split, name] *= ratio
    stocks.loc[old & ~split, "dividendYield"] /= ratio
    stocks.loc[split, OF_ONE_SHARE] = np.nan
    stocks.loc[old, "price"] = last
    top = closes.max().reindex(stocks.index)
    for name in ("yearHigh", "allTimeHigh"):
        stocks[name] = stocks[name].where(~(top > stocks[name]), top)
    return old


def without_odd_earnings(stocks):
    """No profit for one share, and no P/E, where the company as a whole lost money in the same twelve months.

    Profit per share can't be added up over a year in which a company came to the stock market (SpaceX, 2026) or its preferred shares became common ones.
    """
    odd = stocks["profitMargins"].lt(0) & stocks["trailingEps"].gt(0)
    return stocks.assign(**{name: stocks[name].mask(odd) for name in ("trailingEps", "trailingPE", "pegRatio")})


def mend_year_range(stocks, closes, tickers):
    """The highest and lowest price of the year, where Yahoo's own is from before a share merger or split. tickers are the stocks that had one.
    closes are the year's, in today's shares. Only what lies far outside them is replaced, as prices within a day go a little further."""
    out = stocks.set_index("ticker")
    here = out.index.intersection(tickers).intersection(closes.columns)
    low, high = closes[here].min(), closes[here].max()
    too_low, too_high = out.loc[here, "yearLow"] * YEAR_RANGE < low, out.loc[here, "yearHigh"] > high * YEAR_RANGE
    same = too_high & (out.loc[here, "allTimeHigh"] == out.loc[here, "yearHigh"])
    for name, wrong, right in (("allTimeHigh", same, high), ("yearHigh", too_high, high), ("yearLow", too_low, low)):
        out.loc[here[wrong], name] = right[wrong]
    return out.reset_index()[list(stocks)]


def at_last_close(stocks, closes):
    """stock_data.csv, which is saved once a week, at the prices of the newest day."""
    out = stocks.set_index("ticker")
    out[MOVING] = out[MOVING].astype(float)
    before = out["marketCap"].copy()
    _use_last_close(out, closes, apart=0)
    out["price"] = out["price"].fillna(closes.iloc[-1])  # a few are saved without one
    whole = out["enterpriseValue"] + (out["marketCap"] - before).fillna(0)
    out["evToEbitda"] *= (whole / out["enterpriseValue"]).where(out["enterpriseValue"] > 0, 1)
    out["enterpriseValue"] = whole
    if "profitMargins" in out:
        out = without_odd_earnings(out)
    return out.reset_index()[list(stocks)]


def correct(stocks, periods, estimates, monthly, monthly_quoted, closes, market, today, own_reports=True):
    """(the stocks with right figures, {what was done: number of stocks}).

    stocks is stock_data.csv, periods the statements, estimates indexed by ticker, monthly and monthly_quoted month-end closes
    with and without dividends, closes the daily ones. own_reports is false where the statements come from Yahoo as well: then
    only what Yahoo works out badly itself is replaced. Always start from Yahoo's own figures, because two of them are compared.
    """
    columns, given = list(stocks.columns), stocks
    stocks = stocks.set_index("ticker").copy()
    numbers = stocks.columns.intersection([*BELIEVABLE, "price", "marketCap", "trailingEps", "forwardEps", "freeCashflow", "totalRevenue",
                                           "enterpriseValue", "ebitda", "yearHigh", "allTimeHigh", "totalDebt", "totalCash"])
    stocks[numbers] = stocks[numbers].astype(float)
    done = {"old prices": int(_use_last_close(stocks, closes).sum())}
    price, value = stocks["price"], stocks["marketCap"]

    reports = from_reports(periods).reindex(stocks.index)
    quarter = pd.to_datetime(stocks["lastQuarter"])
    age = (pd.Timestamp(today) - reports["reported"]).dt.days
    # Yahoo often has a quarter from the press release weeks before the filing with the full accounts.
    current = age.le(OLDEST_REPORT) & ~(quarter > reports["reported"] + pd.Timedelta(days=NEWER))
    changed = reports["changed"].eq(True) & current  # noqa: E712
    bank = reports["isBank"].eq(True)  # noqa: E712

    def use(name, figure, where):
        where = where & figure.notna()
        moved = where & ~((stocks[name] - figure).abs() <= 0.02 * figure.abs())
        stocks.loc[where, name] = figure
        done[name] = int(moved.sum())

    # A bank's cash from operations follows its trading and lending, and says little about what is left over.
    fits = age.le(OLDEST_REPORT) & ~bank & (stocks["sector"].ne("Financials") | stocks["freeCashflow"].notna())
    # Some companies stop stating what they spend on equipment. The last figure with it can be from many years ago.
    behind = (reports["reported"] - reports["cashReported"]).dt.days
    fits &= behind.le(CASH_BEHIND if own_reports else CASH_BEHIND_ELSEWHERE)
    stocks.loc[~(fits & reports["freeCashflow"].notna()), "freeCashflow"] = np.nan
    use("freeCashflow", reports["freeCashflow"], fits)

    if own_reports:
        # Yahoo leaves the interest that banks and brokers pay out of their sales, which is how they are usually compared.
        ordinary = current & stocks["sector"].ne("Financials")
        # Yahoo also leaves out gains and losses on hedges, which oil and power companies count as sales. The page would then
        # say two things about the same company, because its yearly and quarterly tables come from the reports.
        far_below = reports["revenue"] < LEAST_SALES * stocks["totalRevenue"]
        sales = reports["revenue"].where(~far_below | reports["confirmed"].eq(True))  # noqa: E712
        use("totalRevenue", sales, ordinary)
        use("profitMargins", reports["netIncome"] / sales.where(sales > 0), ordinary)
        same_quarter = ordinary & sales.notna() & ~(quarter > reports["quarterEnd"] + pd.Timedelta(days=NEWER))
        for name in ("operatingMargins", "revenueGrowth", "earningsGrowth"):
            use(name, reports[name], same_quarter)
        # Yahoo's figure stays when the report's doesn't fit the company's profit as a whole: one share stands for several, or
        # a split came after the report.
        fit = ((price / reports["epsTotal"]) / (value / reports["netIncome"])).between(*AGREE)
        use("trailingEps", reports["eps"], current & fit & ~changed)
        stocks.loc[changed, ["trailingEps", "trailingPE", "profitMargins", "priceToSales", "evToEbitda", "ebitda", "totalRevenue"]] = np.nan
        done["sold or bought a business"] = int(changed.sum())
    stocks = without_odd_earnings(stocks)
    earned = stocks["trailingEps"]
    use("trailingPE", price / earned.where(earned > 0), earned.gt(0))
    stocks.loc[earned.le(0), "trailingPE"] = np.nan
    # Yahoo's book value can be that of another kind of share, as at Berkshire Hathaway.
    book = value / reports["equity"].where(reports["equity"] > 0)
    use("priceToBook", book, book.notna() & stocks["priceToBook"].gt(0) & ~(stocks["priceToBook"] / book).between(1 / BOOK_APART, BOOK_APART))

    expected = expected_earnings(estimates, today).reindex(stocks.index)
    following = estimates["nextEps"].reindex(stocks.index).astype(float).where(expected.notna())
    # Some analysts count the shares given to employees as a cost and some don't. When Yahoo's two forecasts for next year
    # are far apart they are of different kinds, and no P/E can be made from them.
    apart = following.notna() & stocks["forwardEps"].notna() & ~(stocks["forwardEps"] / following).between(1 / FORECASTS_APART, FORECASTS_APART) \
        & ((stocks["forwardEps"] - following).abs() > 0.05) & ~((stocks["forwardEps"] / expected - 1).abs() < 0.02)
    use("forwardEps", expected, expected.notna() & ~apart)
    use("forwardPE", price / expected.where(expected != 0), expected.notna() & ~apart)
    stocks.loc[apart, ["forwardEps", "forwardPE", "pegRatio"]] = np.nan
    done["forecasts that disagree"] = int(apart.sum())

    sales = stocks["totalRevenue"]
    use("priceToSales", value / sales.where(sales > 0), sales.gt(0))
    whole = pd.Series({ticker: facts.enterprise_value(row) for ticker, row in stocks.iterrows()}, dtype=float)
    use("enterpriseValue", whole, whole.notna())
    use("evToEbitda", whole / stocks["ebitda"].where(stocks["ebitda"] > 0), stocks["ebitda"].gt(0))

    own = betas(monthly, market).reindex(stocks.index)
    use("beta", own, own.notna())
    stocks.loc[own.isna(), "beta"] = np.nan  # a stock that is new, or a beta that Yahoo measured against another country's market

    paid = paid_lately(monthly, monthly_quoted).reindex(stocks.index)
    silent = stocks["dividendYield"].gt(0) & (paid < 0.1 * stocks["dividendYield"].clip(upper=0.5))
    stocks.loc[silent, ["dividendYield"]] = np.nan
    done["yield without a payment"] = int(silent.sum())
    for name in ZERO_IS_UNKNOWN:
        stocks[name] = stocks[name].mask(stocks[name].eq(0))
    for name in ("trailingPE", "forwardPE"):  # no company earns more in a year than it costs, but a loss gives a negative P/E
        stocks[name] = stocks[name].mask(stocks[name].between(0, 1))
    for name, (low, high) in BELIEVABLE.items():
        wrong = stocks[name].notna() & ~stocks[name].between(low, high)
        stocks.loc[wrong, name] = np.nan
        done[f"impossible {name}"] = int(wrong.sum())
    stocks = stocks.reset_index()[columns]
    assert len(stocks) == len(given)
    return stocks, {name: count for name, count in done.items() if count}
