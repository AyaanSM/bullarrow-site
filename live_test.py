"""The 2027 Live Test: every strategy of the site and the S&P 500 with $10,000 of pretend money each, from the close of January 4 to December 31, 2027.

    python live_test.py    keeps the lists of a quarter that aren't here yet, and adds the closes since the last time

"Update the strategies" runs it for the new lists and "Update daily closes" for the values. No Streamlit. It only asks the network
for prices of stocks that the site has no page for.

It follows the rules of the tests on the past (backtest_engine.py): a list is made after the last trading day of a quarter and bought at the close of
the next one, in equal parts of at most 10%. Each trade costs 0.10% of its amount, dividends count, taxes don't. A list that is saved
late buys at the first close after that, never before. Lines are only ever added: no list and no value is changed or taken away later.
"""

import json
import sys
from pathlib import Path

import pandas as pd

import backtest_engine as backtest
import strategy_test
import strategy_update
import us_holidays

STARTS, ENDS = pd.Timestamp("2027-01-04"), pd.Timestamp("2027-12-31")
AMOUNT = 10_000
DATA = Path(__file__).parent / "data"
LISTS, DAYS = DATA / "live_test_lists.csv", DATA / "live_test.csv"  # a line for each strategy and quarter, and for each strategy and trading day
STOCKS = DATA / "live_test_stocks.json"  # {the day they were bought: {ticker: its growth since then}}, for a company whose prices are gone later
TRADES = DATA / "live_test_trades.csv"  # what each strategy had of a stock before and after it traded, in dollars, and the closing price at which it did
LAST_HOUR = 13  # a list saved after this hour in New York buys on the next day. Some days close at 13:00
MOST_MISSING = .05  # of the stocks of a day. With more, its prices aren't all in yet
LIST_COLUMNS, DAY_COLUMNS = ["picked", "buys", "saved", "name", "tickers"], ["day", "name", "value"]
TRADE_COLUMNS = ["day", "name", "ticker", "before", "after", "price"]


def load(path=None):
    """What each is worth at every close so far, a column for each, or None before the first close."""
    path = path or DAYS
    if not path.exists():
        return None
    return pd.read_csv(path, parse_dates=["day"]).pivot(index="day", columns="name", values="value").sort_index()


def has_page():
    """Whether the test has a page for each strategy, which it gets with the second close."""
    return (values := load()) is not None and len(values) > 1


def book(name):
    """(the trades of a strategy, the growth of each stock since the last time it traded)"""
    trades, stocks = pd.read_csv(TRADES), json.loads(STOCKS.read_text())
    return trades[trades["name"] == name], stocks[max(day for day in trades["day"].unique())]


def positions(trades, growth):
    """(what it holds, every trade) from the lines of one strategy. A sale takes its part of what the stock cost."""
    held, made = {}, []
    for day, some in trades.groupby("day", sort=True):
        for row in some.itertuples():
            one = held.get(row.ticker) or {"cost": 0.0, "since": day}
            change = row.after - row.before
            gain = (row.before - one["cost"]) if row.after == 0 else None
            made.append({"day": day, "ticker": row.ticker, "kind": "Sell" if row.after == 0 else "Buy" if row.before == 0 else "Even Out", "amount": abs(change), "more": change > 0, "price": row.price, "gain": gain, "cost": one["cost"]})
            one["cost"] = one["cost"] + change if change > 0 else one["cost"] * row.after / row.before if row.before else 0
            held[row.ticker] = {**one, "worth": row.after}
        held = {ticker: one for ticker, one in held.items() if one["worth"] > 0}
    table = pd.DataFrame(held).T.astype({"cost": float, "worth": float})
    table["worth"] *= [growth[ticker] for ticker in table.index]
    table["gain"] = table["worth"] - table["cost"]
    return table.assign(share=table["worth"] / table["cost"] - 1).sort_values("share", ascending=False), pd.DataFrame(made)


def places(values):
    """What each is worth now, the highest first."""
    return values.iloc[-1].sort_values(ascending=False, kind="stable")


def ahead(values):
    """How many strategies are worth more than the S&P 500, as whole dollars show it."""
    now = values.iloc[-1].round()
    return int((now.drop(backtest.BENCHMARK) > now[backtest.BENCHMARK]).sum())


# ---------------------------------------------------------------- the lists

def buys_on(picked, now):
    """The close at which a list buys: that of the next trading day, or the first one after it was saved."""
    here = now.tz_convert(strategy_update.NEW_YORK)
    today = here.tz_localize(None).normalize()
    return max(strategy_update.next_day(picked), today if us_holidays.trades_on(today) and here.hour < LAST_HOUR else strategy_update.next_day(today))


def with_lists(lists, holdings, names, now):
    """The kept lists and those of every quarter of the test that aren't among them yet. holdings has the columns name, date and tickers."""
    new = []
    for picked in sorted(holdings["date"].unique()):
        day = pd.Timestamp(picked)
        first = strategy_update.next_day(day)
        if first.quarter == day.quarter or not STARTS <= first <= ENDS or picked in set(lists["picked"]):
            continue
        own = holdings[(holdings["date"] == picked) & holdings["name"].isin(names)].set_index("name")["tickers"]
        if missing := set(names) - set(own.index):
            raise ValueError(f"No list of {picked} for {', '.join(sorted(missing))}")
        buys = buys_on(day, now)
        if (buys.year, buys.quarter) != (first.year, first.quarter):
            raise ValueError(f"The quarter after {picked} is over. No list is dated back")
        new += [[picked, f"{buys:%Y-%m-%d}", f"{now:%Y-%m-%dT%H:%M:%SZ}", name, own[name]] for name in names]
    return pd.concat([lists, pd.DataFrame(new, columns=LIST_COLUMNS)], ignore_index=True) if new else lists


def without_lists(lists, now):
    """The quarter ends of the test whose lists should be there by now: the quarterly update runs in the night after."""
    ends = pd.date_range(STARTS - pd.Timedelta(days=7), ENDS, freq="D")
    ends = [day for day in ends if us_holidays.trades_on(day) and STARTS <= strategy_update.next_day(day) <= ENDS and strategy_update.next_day(day).quarter != day.quarter]
    return [f"{day:%Y-%m-%d}" for day in ends if now >= pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=31) and f"{day:%Y-%m-%d}" not in set(lists["picked"])]


# ---------------------------------------------------------------- the values

def finished(closes, now):
    """The closes without a day that is still trading."""
    here = now.tz_convert(strategy_update.NEW_YORK)
    over = here.hour * 60 + here.minute >= strategy_update.CLOSE * 60 + 15
    return closes[closes.index < here.tz_localize(None).normalize() + pd.Timedelta(days=int(over))]


def _share(count):
    return min(1 / count, backtest.MAX_WEIGHT) if count else 0.0


def _worth(growth):
    """(what each stock is worth, the money outside of stocks), as parts of what the strategy had on the day it bought."""
    share = _share(len(growth))
    return growth * share, 1 - share * len(growth)


def _missing(there, asked):
    return len(asked) - len(there) > max(1, len(asked) * MOST_MISSING)


def with_days(lists, days, stocks, trades, closes, market):
    """(days, stocks, trades) with every close since the last time. closes has a column for each ticker, market is the S&P 500, both with dividends."""
    market = market.dropna().loc[:ENDS]
    closes = closes[closes.index.isin(market.index)]
    known = {start: dict(found) for start, found in stocks.items()}
    values = {(name, day): float(value) for day, name, value in days[DAY_COLUMNS].itertuples(index=False)}
    last = days["day"].max() if len(days) else ""
    quarters = sorted(lists["buys"].unique())
    rows, traded = [], []

    def growth(tickers, start, day):
        """Of each stock from a buying day to another. One without prices keeps the last that is known."""
        found = known.setdefault(start, {})
        for ticker in tickers:
            own = closes[ticker].loc[start:day].dropna() if ticker in closes else ()
            if len(own) and own.index[0] == pd.Timestamp(start):
                found[ticker] = round(float(own.iloc[-1] / own.iloc[0]), 6)
        return pd.Series({ticker: found[ticker] for ticker in tickers if ticker in found}, dtype=float)

    for at, start in enumerate(quarters):
        end = quarters[at + 1] if at + 1 < len(quarters) else f"{ENDS:%Y-%m-%d}"
        if end <= last or pd.Timestamp(start) not in closes.index:
            continue  # it was over the last time, or hasn't bought yet
        own = lists[lists["buys"] == start].set_index("name")["tickers"].str.split()
        begun = {}
        for name, asked in own.items():
            there = growth(asked, start, start)
            if _missing(there, asked):
                raise ValueError(f"{name}: only {len(there)} of {len(asked)} stocks have a price on {start}")
            target, before, amount = _worth(there)[0], pd.Series(dtype=float), AMOUNT
            if at:
                parts, cash = _worth(growth(lists[(lists["buys"] == quarters[at - 1]) & (lists["name"] == name)]["tickers"].iloc[0].split(), quarters[at - 1], start))
                before, amount = parts / (parts.sum() + cash), values[name, start]
            whole = amount * (1 - target.sub(before, fill_value=0).abs().sum() * strategy_test.COST_BPS / 10_000)
            begun[name] = list(there.index), whole
            if start not in set(trades["day"]):
                price = lambda ticker: closes.at[pd.Timestamp(start), ticker] if ticker in closes else float("nan")
                traded += [[start, name, ticker, round(before.get(ticker, 0) * amount, 2), round(target.get(ticker, 0) * whole, 2), round(price(ticker), 2)] for ticker in dict.fromkeys([*target.index, *before.index])]
        held = {ticker for tickers, _ in begun.values() for ticker in tickers}
        for moment in closes.loc[start:end].index:
            day = f"{moment:%Y-%m-%d}"
            if day <= last or at and day == start:
                continue  # on the day it trades, the list before gives the value
            priced = [ticker for ticker in held if ticker in closes and pd.notna(closes.at[moment, ticker])]
            if _missing(priced, held):
                break  # the prices of the day aren't all in yet
            for name, (tickers, amount) in begun.items():
                parts, cash = _worth(growth(tickers, start, day))
                values[name, day] = round(amount * (parts.sum() + cash), 2)
                rows.append([day, name, values[name, day]])
            index = market[moment] / market[pd.Timestamp(last)] * values[backtest.BENCHMARK, last] if last else AMOUNT
            values[backtest.BENCHMARK, day], last = round(float(index), 2), day
            rows.append([day, backtest.BENCHMARK, values[backtest.BENCHMARK, day]])
        if last < end:
            break  # the next list can only buy once this one is through
    added = lambda table, new: pd.concat([table, pd.DataFrame(new, columns=table.columns)], ignore_index=True) if new else table
    return added(days, rows), known, added(trades, traded)


def with_others(closes, lists, stocks, fetch):
    """The closes with those of the stocks that the site has no page for, such as a second share class (GOOG). fetch gives them, or None if there are none."""
    for start in sorted(lists["buys"].unique())[-2:]:
        for ticker in sorted({one for tickers in lists[lists["buys"] == start]["tickers"] for one in tickers.split()} - set(closes)):
            if (own := fetch(ticker)) is not None:
                closes = closes.assign(**{ticker: own.reindex(closes.index)})
            elif ticker not in stocks.get(start, {}):
                raise ValueError(f"No prices of {ticker}, which is on the list that buys on {start}")
    return closes


def _from_yahoo(ticker):
    import fetch_backtest_data

    found = fetch_backtest_data.load_prices(ticker)
    return None if found is None else found[1]


def main(fetch=_from_yahoo):
    from settings import PRESETS

    now = pd.Timestamp.now(tz="UTC").floor("s")
    read = lambda path, columns: pd.read_csv(path) if path.exists() else pd.DataFrame(columns=columns)
    lists, days, trades = read(LISTS, LIST_COLUMNS), read(DAYS, DAY_COLUMNS), read(TRADES, TRADE_COLUMNS)
    kept = with_lists(lists, pd.read_csv(DATA / "strategy_holdings.csv"), list(PRESETS), now)
    if len(kept) > len(lists):
        kept.to_csv(LISTS, index=False)
        print(f"{len(kept) - len(lists)} lists kept. They buy at the close of {kept['buys'].iloc[-1]}")
    if late := without_lists(kept, now):
        print(f"No lists of {', '.join(late)}. They must be saved before the next close to buy on time")
    if kept.empty:
        return int(bool(late))
    prices = lambda name: finished(pd.read_csv(DATA / name, index_col=0, parse_dates=True), now)
    stocks = json.loads(STOCKS.read_text()) if STOCKS.exists() else {}
    whole, stocks, traded = with_days(kept, days, stocks, trades, with_others(prices("prices.csv"), kept, stocks, fetch), prices("fund_prices.csv")[backtest.BENCHMARK])
    if len(whole) > len(days):
        whole.to_csv(DAYS, index=False, float_format="%.2f")
        traded.to_csv(TRADES, index=False, float_format="%.2f")
        STOCKS.write_text(json.dumps(stocks, separators=(",", ":"), sort_keys=True))
        print(f"{len(whole) - len(days)} values added, through {whole['day'].iloc[-1]}")
    return int(bool(late))


if __name__ == "__main__":
    sys.exit(main())
