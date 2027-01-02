"""Checks India's lists of markets and movers. No network needed."""

import html
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import countries
import fetch_india
import indian_market_view as view
import indian_markets
import market_groups
import market_sections
import market_today as market
import markets_view
import price_bars

TABLE = pd.DataFrame({
    "ticker": ["A.NS", "B.NS", "C.NS", "D.NS"], "marketCap": [1e12] * 4, "price": [10.0, 20.0, 30.0, 40.0], "averageVolume": [100.0, 5.0, 50.0, None],
    "return1d": [0.02, -0.03, 0.05, 0.0], "return1y": [-0.1, 0.4, 0.2, None],
}).set_index("ticker", drop=False)


def test_every_market_has_prices_collected_and_a_place():
    assert set(view.NAMES) <= set(indian_markets.NAMES)
    assert all(symbol in view.NAMES for tab in market_sections.SECTIONS["in"].tabs.values() for symbol in tab.compared)
    assert not set(market_groups.INDIAN) & {*market_groups.GROUPS, *market_groups.MORE}


def test_the_tabs_are_those_of_the_usa():
    """A new tab for the USA has to come to India too, or be named here with the reason."""
    assert list(view.VIEWS) == list(markets_view.VIEWS)
    assert [one.icon for one in view.VIEWS.values()] == [one.icon for one in markets_view.VIEWS.values()]
    without = {
        "How Our Estimates Did",  # of US reports and companies
        "Dividends and Splits",  # nobody gives the coming days of Indian dividends reliably
        "New Companies",  # needs the SEC's list
        "News",  # nobody collects headlines about Indian companies
        "US Stocks",  # India has Indian Stocks in its place
    }
    parts = lambda views: {part for one in views.values() for part in one.parts}  # noqa: E731
    assert parts(markets_view.VIEWS) - parts(view.VIEWS) == without and parts(view.VIEWS) - parts(markets_view.VIEWS) == {view.STOCKS, "Market Health"}  # the USA has that on Risk Monitor


@pytest.mark.parametrize("name, part", [(name, part) for name, one in view.VIEWS.items() for part in one.parts])
def test_every_part_opens_without_words_of_the_usa(name, part):
    def page():
        import streamlit as st

        import indian_market_view
        import look

        st.session_state["country"] = "in"
        indian_market_view.draw_markets(look.colors(False))

    app = AppTest.from_function(page, default_timeout=90)
    app.session_state["view"], app.session_state["part"] = name, part
    app.run()
    assert not app.exception
    if name == markets_view.FIRST:
        assert app.segmented_control(key="part").options[0] == "All Markets"  # the tab above it is already called Overview
    text = html.unescape(re.sub(r"<(style|script).*?</\1>|<[^>]+>", " ", " ".join(piece.proto.body for piece in app.get("html")), flags=re.S))
    if name != markets_view.FIRST or part in (markets_view.FIRST, view.STOCKS):
        assert "$" not in text and "S&P 500" not in text and "SEC " not in text and ".NS" not in text and not re.search(r"\bnan\b", text)


def test_last_move():
    move = view.last_move(pd.Series([100.0, 110.0, 99.0, None]))
    assert move["price"] == 99 and move["points"] == -11 and move["change"] == pytest.approx(-0.1)
    assert view.last_move(pd.Series([100.0])) is None


def test_headline():
    day = pd.Timestamp("2026-12-24")
    assert view.headline(TABLE, {"^NSEI": {"change": -0.01}}, day) == "The market went down on Thursday"
    assert view.headline(TABLE, {"^NSEI": {"change": 0.0001}}, day) == "The market barely moved on Thursday"
    assert view.headline(TABLE, {}, day) == "The market went up on Thursday"


# ---------------------------------------------------------------- prices during the day

def taken(at, state="REGULAR"):
    """A snapshot whose prices are from `at`, in Indian time."""
    moment = pd.Timestamp(at, tz="Asia/Kolkata")
    return {
        "country": "in", "taken": (moment + pd.Timedelta(minutes=15)).isoformat(), "marketTime": moment.isoformat(), "state": state,
        "indexes": [{"symbol": "^NSEI", "name": "Nifty 50", "price": 24000.0, "change": -0.01, "line": []}],
        "stocks": [{"ticker": "A.NS", "price": 10.0, "change": 0.02, "volume": 5.0, "averageVolume": 5.0, "time": moment.timestamp()}],
    }


def test_late_prices_say_so():
    snapshot, now = taken("2026-12-24 11:00"), pd.Timestamp("2026-12-24 11:17", tz="Asia/Kolkata")
    fresh = market.freshness(snapshot, now)
    assert fresh == {"label": "Market Open", "detail": "Prices from 11:00 AM India time, 17 minutes ago.", "late": False, "open": True}
    assert market.freshness(snapshot, now + pd.Timedelta(minutes=20))["late"]
    assert market.plain_title(snapshot, market.stock_table(snapshot), now) == "The market is down today"
    assert list(market.stock_table(snapshot).index) == ["A.NS"]


def test_after_the_close():
    now = pd.Timestamp("2026-12-24 18:00", tz="Asia/Kolkata")
    assert market.freshness(taken("2026-12-24 15:30", "CLOSED"), now)["detail"] == "Closing prices from Thursday, December 24."
    assert "before the close" in market.freshness(taken("2026-12-24 15:10"), now)["detail"]


def test_yahoo_says_closed_before_its_last_prices_arrive():
    at = lambda clock: pd.Timestamp(f"2026-12-24 {clock}", tz="Asia/Kolkata")  # noqa: E731
    assert fetch_india.state_of("CLOSED", at("15:40")) == "REGULAR"
    assert fetch_india.state_of("CLOSED", at("15:46")) == "CLOSED"
    assert fetch_india.state_of("PREPRE", at("08:00")) == "PREPRE"
    assert fetch_india.state_of("CLOSED", pd.Timestamp("2026-12-25 12:00", tz="Asia/Kolkata")) == "CLOSED"  # Christmas


def test_the_busiest_stocks_tell_when_prices_are_from():
    busy = [{"price": 100.0, "volume": 1e6, "time": 2000}] * fetch_india.BUSIEST
    assert fetch_india.time_of([{"price": 5.0, "volume": 10, "time": 1000}] * 500 + busy).timestamp() == 2000


def test_an_impossible_change_for_the_day_is_left_blank():
    assert [fetch_india.believable({"change": change})["change"] for change in (-0.669298, 0.15, None)] == [None, 0.15, None]


def test_a_past_starts_after_an_impossible_jump():
    days = pd.date_range("2026-04-15", periods=4)
    bars = pd.concat([
        pd.DataFrame({"ticker": "SPLIT.NS", "date": days, "close": [39.0, 40.0, 908.0, 900.0]}),
        pd.DataFrame({"ticker": "CRASH.NS", "date": days, "close": [100.0, 45.0, 50.0, 60.0]}),  # as Yes Bank in March 2020
    ])
    kept = fetch_india.drop_other_levels(bars)
    assert kept.groupby("ticker")["close"].apply(list).to_dict() == {"CRASH.NS": [100.0, 45.0, 50.0, 60.0], "SPLIT.NS": [908.0, 900.0]}


def test_a_split_that_yahoo_carried_only_part_of_the_way_is_finished():
    bars = pd.DataFrame({
        "ticker": "TRENT.NS", "date": pd.to_datetime(["2025-12-30", "2025-12-31", "2026-01-01", "2026-06-04"]), "close": [4200.0, 4279.0, 2865.0, 2900.0],
        "volume": [100.0, 100.0, 150.0, 150.0], "stock splits": [0.0, 0.0, 0.0, 1.5],
    })
    bars = bars.assign(**{name: bars["close"] for name in ("open", "high", "low", "adj close")})
    mended = fetch_india.finish_splits(bars)
    assert mended["close"].round(1).tolist() == [2800.0, 2852.7, 2865.0, 2900.0] and mended["volume"].tolist() == [150.0] * 4
    assert fetch_india.finish_splits(bars.assign(**{"stock splits": 0.0}))["close"].tolist() == bars["close"].tolist()


def test_only_companies_that_people_trade_are_picked():
    share = {"longName": None, "marketCap": 1e9, "financialCurrency": "INR", "regularMarketPrice": 100.0, "averageDailyVolume3Month": 1e5}
    shares = pd.DataFrame([
        share | {"symbol": "GOOD-B.NS", "shortName": "GOOD LTD"}, share | {"symbol": "TINY-SM.NS", "shortName": "TINY"},
        share | {"symbol": "QUIET.NS", "shortName": "QUIET", "averageDailyVolume3Month": 10}, share | {"symbol": "DVR.NS", "shortName": "GOOD LTD", "averageDailyVolume3Month": 6e4},
        share | {"symbol": "ETF.NS", "shortName": "GOLD ETF", "marketCap": None, "financialCurrency": None}, share | {"symbol": "BIG.NS", "shortName": "BIG", "marketCap": None},
    ])
    assert fetch_india.pick_shares(shares)["ticker"].tolist() == ["BIG.NS", "GOOD-B.NS"]


def test_a_company_is_asked_again_when_a_part_is_missing(monkeypatch):
    full, asked = pd.DataFrame({"x": [1]}), []

    class Stock:
        def __init__(self, ticker):
            asked.append(ticker)
            self.info = {"marketCap": 1, "currency": "INR", "sector": "Energy", "regularMarketTime": fetch_india.time.time()}
            self.splits = pd.Series(dtype=float)
            for name in fetch_india.TABLES:
                setattr(self, name, full if len(asked) > 1 else full.iloc[:0])

    monkeypatch.setattr(fetch_india.yf, "Ticker", Stock)
    monkeypatch.setattr(fetch_india.time, "sleep", lambda seconds: None)
    assert fetch_india.is_complete(fetch_india.fetch_company("A.NS")) and len(asked) == 2


def _year_of_quarters(equity=500.0, **changes):
    """The rows of a company that earned 1, 2, 3 and 4 rupees a share in its last four quarters."""
    rows = [{"kind": "quarter", "periodEnd": end, "eps": eps, "epsContinuing": eps} for end, eps in
            (("2025-12-31", 1.0), ("2026-03-31", 2.0), ("2026-06-30", 3.0), ("2026-09-30", 4.0))]
    return pd.DataFrame([*rows, {"kind": "ttm", "periodEnd": "2026-09-30", "eps": 10.0, "epsContinuing": 10.0, "equity": equity} | changes])


@pytest.mark.parametrize("given, continuing, kept", [
    (8.0, 10.0, 10.0),  # one quarter was divided by a split twice, as at MCX
    (10.3, 10.0, 10.3),  # another way of counting
    (6.0, 6.0, 6.0),  # without a business that was sold, as at Hindustan Unilever
    (-2.0, 10.0, 10.0),
])
def test_profit_per_share_has_to_fit_the_reports(given, continuing, kept):
    row = {"trailingEps": given, "trailingPE": 1.0, "price": 200.0, "forwardPE": 20.0, "priceToBook": 2.0, "forwardEps": 10.0, "lastQuarter": "2026-09-30"}
    mended = fetch_india.mend_per_share(row, _year_of_quarters(epsContinuing=continuing))
    assert mended["trailingEps"] == kept and mended["forwardPE"] == 20.0
    assert mended["trailingPE"] == (1.0 if given == kept else 200.0 / kept)


@pytest.mark.parametrize("book, expected", [(0.1, (10.0, 20.0, 10.0, 2.0)), (2.0, (10.0, 1.0, 200.0, 2.0))])
def test_the_other_figures_for_each_share_are_mended_only_when_they_are_off_too(book, expected):
    row = {"trailingEps": 200.0, "trailingPE": 1.0, "price": 200.0, "forwardPE": 1.0, "priceToBook": book, "forwardEps": 200.0,
           "marketCap": 2e9, "lastQuarter": "2026-09-30"}
    mended = fetch_india.mend_per_share(row, _year_of_quarters(equity=1000.0))
    assert tuple(mended[name] for name in ("trailingEps", "forwardPE", "forwardEps", "priceToBook")) == expected


def test_a_newer_quarter_than_the_reports_keeps_yahoos_figure():
    row = {"trailingEps": 30.0, "trailingPE": 1.0, "price": 30.0, "lastQuarter": "2026-12-31"}
    assert fetch_india.mend_per_share(row, _year_of_quarters()) == row


def test_a_profit_of_a_year_ago_that_was_never_reported_is_left_out():
    estimates = pd.DataFrame({"ticker": ["A.NS", "B.NS"], "soonEnd": ["2026-12-31"] * 2, "soonEpsAgo": [0.7, 0.9],
                              "laterEnd": ["2027-03-31", None], "laterEpsAgo": [2.1, 5.0]})
    statements = pd.concat([_year_of_quarters().assign(ticker=ticker) for ticker in ("A.NS", "B.NS")])
    kept = fetch_india.drop_doubtful_past(estimates, statements)
    assert np.isnan(kept["soonEpsAgo"][0]) and kept["soonEpsAgo"][1] == 0.9 and kept["laterEpsAgo"].tolist() == [2.1, 5.0]


@pytest.mark.parametrize("refusing", [True, False])
def test_an_empty_answer_counts_as_a_refusal_unless_yahoo_answers_others(monkeypatch, refusing):
    paused = []

    class Stock:
        def __init__(self, ticker):
            self.info = {"currency": "INR"} if ticker == fetch_india.WELL_KNOWN and not refusing else {"trailingPegRatio": None}

    monkeypatch.setattr(fetch_india.yf, "Ticker", Stock)
    monkeypatch.setattr(fetch_india.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(fetch_india.refused, "start", lambda: paused.append(1))
    assert fetch_india.fetch_company("A.NS") is None and len(paused) == (fetch_india.ATTEMPTS if refusing else 0)


@pytest.mark.parametrize("name, reported, size", [("Tata Limited", 50, 5000), ("Tata Limited", 250, 25000), ("Tata Limited", None, 5000), ("Another Limited", 50, None)])
def test_a_missing_size_comes_from_the_same_companys_other_listing(monkeypatch, name, reported, size):
    class Stock:
        def __init__(self, ticker):
            assert ticker == "A.BO"
            self.info = {"longName": name, "sharesOutstanding": 50}

    monkeypatch.setattr(fetch_india.yf, "Ticker", Stock)
    info = {"currency": "INR", "marketCap": None, "regularMarketPrice": 100.0, "longName": "Tata Limited"}
    income = pd.DataFrame({pd.Timestamp("2026-09-30"): [reported]}, index=["Diluted Average Shares"]) if reported else None
    assert fetch_india.fill_size(info, "A.NS", lambda: income)["marketCap"] == size


def test_a_company_stays_on_the_list_when_yahoos_list_lacks_it_for_a_day():
    table = lambda *rows: pd.DataFrame(rows, columns=["ticker", "company", "source"])  # noqa: E731
    before = table(("A.NS", "A", ""), ("B.NS", "B", ""), ("C.NS", "C", "Nifty 500"), ("OLD.NS", "Renamed", ""))
    listed = table(("A.NS", "A", ""), ("NEW.NS", "Renamed", ""))
    assert fetch_india.left_out(before, pd.DataFrame({"symbol": ["A.NS", "NEW.NS"]}), listed)["ticker"].tolist() == ["B.NS"]
    now = fetch_india.time.time()
    assert fetch_india.is_current({"regularMarketTime": now - 3 * 86400}) and not fetch_india.is_current({"regularMarketTime": now - 90 * 86400})


@pytest.mark.parametrize("shares, value, mended", [(50, 5000.0, (100, 10000.0)), (100, 10000.0, (100, 10000.0)), (0, 10000.0, (100, 10000.0))])
def test_the_number_of_shares_is_the_one_after_a_split(shares, value, mended):
    splits = pd.Series([2.0], index=[pd.Timestamp.now(tz=countries.INDIA.zone) - pd.Timedelta(days=200)])
    row = {"price": 100.0, "marketCap": value, "sharesOutstanding": shares, "priceToSales": 1.0}
    row = fetch_india.mend_size(row, pd.DataFrame({"shares": [100 / 1e6]}), splits)
    assert (row["sharesOutstanding"], row["marketCap"]) == mended


def test_waits_grow_while_yahoo_keeps_refusing(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(fetch_india.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(fetch_india.fetch_market, "forget_login", lambda: None)
    pause, lengths = fetch_india.Pause(60), []
    for later in (0, 61, 121, 5000):  # two refusals right after a wait, then one much later
        clock[0] += later
        pause.start()
        lengths.append(pause.length)
    assert lengths == [60, 120, 240, 60]


def test_a_refusal_makes_everyone_wait(monkeypatch):
    pause = fetch_india.Pause(60)
    waits = []
    monkeypatch.setattr(fetch_india.time, "sleep", waits.append)
    pause.wait()
    pause.start()
    pause.wait()
    assert waits[0] == 0 and 55 < waits[1] <= 60


# ---------------------------------------------------------------- past prices

def history(ticker, days, close=10.0):
    return pd.DataFrame({"ticker": ticker, "date": pd.to_datetime(days), "open": close, "high": close, "low": close, "close": close, "adj close": close, "volume": 5.0})


def test_a_day_missing_from_yahoos_past_prices_comes_from_its_quotes():
    bars = pd.concat([history("A.NS", ["2026-12-22", "2026-12-23"]), history("B.NS", ["2026-12-23", "2026-12-24"])], ignore_index=True)
    snapshot = taken("2026-12-24 15:30", "CLOSED")
    row = snapshot["stocks"][0] | {"open": 9.0, "dayHigh": 11.0, "dayLow": 8.0, "price": 9.5}
    snapshot |= {"stocks": [row, row | {"ticker": "B.NS"}, row | {"ticker": "UNKNOWN.NS"}], "board": {}}
    added = fetch_india.add_last_day(bars, snapshot).iloc[len(bars):]
    assert added["ticker"].tolist() == ["A.NS"] and added["date"].iloc[0] == pd.Timestamp("2026-12-24")
    assert added[["open", "high", "low", "close", "adj close"]].iloc[0].tolist() == [9.0, 11.0, 8.0, 9.5, 9.5]
    assert len(fetch_india.add_last_day(bars, snapshot | {"state": "REGULAR"})) == len(fetch_india.add_last_day(bars, None)) == len(bars)


def test_the_indexes_get_the_missing_day_too():
    """On December 28, 2026 every index stayed a day behind, and its chart compared the next day with the wrong close."""
    bars = pd.concat([history(name, ["2026-12-22", "2026-12-23"]) for name in ("^NSEI", "^CNXIT", "NIFTYBEES.NS", "INR=X")], ignore_index=True)
    snapshot = taken("2026-12-24 15:30", "CLOSED")
    row = {"price": 9.5, "change": -.05, "points": -.5, "time": snapshot["stocks"][0]["time"], "open": 9.0, "dayHigh": 11.0, "dayLow": 8.0, "volume": 0}
    old = row | {"time": row["time"] - 86400}  # nothing new since the day before, so it has no bar of its own
    snapshot |= {"board": {"^NSEI": row, "^CNXIT": old, "NIFTYBEES.NS": row, "INR=X": row | {"open": None}}}
    added = fetch_india.add_last_day(bars, snapshot).iloc[len(bars):]
    assert added["ticker"].tolist() == ["^NSEI", "NIFTYBEES.NS"] and set(added["date"]) == {pd.Timestamp("2026-12-24")}
    assert added[["open", "high", "low", "close", "adj close", "volume"]].iloc[0].tolist() == [9.0, 11.0, 8.0, 9.5, 9.5, 0]


def test_a_day_from_the_quotes_stays_while_yahoo_lacks_it(tmp_path, monkeypatch):
    """On December 29, 2026 Yahoo still lacked the 28th for 1,663 symbols, so a second run lost what the first had filled in."""
    monkeypatch.setattr(fetch_india, "FOLDER", tmp_path)
    assert fetch_india.keep_days(history("A.NS", ["2026-12-23"]).assign(dividends=0.0, **{"stock splits": 0.0}), 1)["date"].tolist() == [pd.Timestamp("2026-12-23")]
    old = pd.concat([history("A.NS", ["2026-12-23"]), history("B.NS", ["2026-12-23"])], ignore_index=True).assign(dividends=0.0, **{"stock splits": 0.0})
    filled = pd.concat([old, history("A.NS", ["2026-12-24"], 11.0).assign(dividends=0.0, **{"stock splits": 0.0}), history("B.NS", ["2026-12-24"], 12.0).assign(dividends=0.0, **{"stock splits": 0.0})], ignore_index=True)
    assert len(fetch_india.keep_days(filled, len(old))) == 4
    # The next run: Yahoo has the day for B now. A paid 1.10 and then gave a share for each on the days after
    later = history("A.NS", ["2026-12-28", "2026-12-29"], 5.0).assign(dividends=[.55, 0.0], **{"stock splits": [0.0, 2.0]})
    fresh = pd.concat([old, later, history("B.NS", ["2026-12-24"], 12.5).assign(dividends=0.0, **{"stock splits": 0.0})], ignore_index=True)
    bars = fetch_india.keep_days(fresh, len(fresh))
    kept = bars[(bars["ticker"] == "A.NS") & (bars["date"] == "2026-12-24")].iloc[0]
    assert len(bars) == len(fresh) + 1 and kept["close"] == 5.5 and kept["volume"] == 10 and kept["adj close"] == pytest.approx(5.5 * .9)
    assert bars.loc[(bars["ticker"] == "B.NS") & (bars["date"] == "2026-12-24"), "close"].tolist() == [12.5]
    assert pd.read_csv(tmp_path / "filled_days.csv.gz")["ticker"].tolist() == ["A.NS"]  # what Yahoo has by now needs no keeping


def test_a_symbol_without_an_answer_is_asked_for_again(monkeypatch, capsys):
    """On December 29, 2026 Yahoo gave empty answers for 18 new companies in both runs, and right ones a quarter of an hour later."""
    asked = []
    monkeypatch.setattr(fetch_india, "fetch_bars_of", lambda ticker, **span: asked.append(ticker) or (None if ticker == "GONE.NS" or ticker == "LATE.NS" and asked.count(ticker) < 2 else history(ticker, ["2026-12-24"])))
    monkeypatch.setattr(fetch_india.time, "sleep", lambda seconds: None)
    bars = fetch_india.fetch_all_bars(["A.NS", "LATE.NS", "GONE.NS"], period="max", interval="1d")
    assert bars["ticker"].tolist() == ["A.NS", "LATE.NS"] and asked.count("A.NS") == 1
    assert "GONE.NS" in capsys.readouterr().out


def test_every_price_file_comes_from_one_download(tmp_path, monkeypatch):
    days = pd.bdate_range(end="2026-12-24", periods=700)
    bars = pd.concat([history(ticker, days) for ticker in ("A.NS", "NIFTYBEES.NS", "GOLDBEES.NS")], ignore_index=True)
    bars.loc[bars["ticker"].eq("A.NS") & bars["date"].lt("2026-06-01"), "adj close"] = 5.0  # it has paid a dividend since
    folder = tmp_path / "in"
    folder.mkdir()
    monkeypatch.setattr(fetch_india, "FOLDER", folder)
    assert fetch_india.write_prices(bars, ["A.NS", "FAILED.NS"]) is None
    read = lambda name, index="date": pd.read_csv(folder / name, index_col=index)  # noqa: E731
    assert list(read("prices.csv")) == ["A.NS"] and read("prices.csv")["A.NS"].iloc[[0, -1]].tolist() == [5, 10]
    assert read("monthly_prices.csv.gz")["A.NS"].iloc[0] == 5 and read("monthly_closes.csv.gz")["A.NS"].iloc[0] == 10
    assert read("price_returns.csv", "ticker").loc["A.NS", "price1y"] == 0 and list(read("volume.csv", "ticker").index) == ["A.NS"]
    chart = price_bars.read(str(tmp_path / "price_history_in.parquet"), "A.NS", "Asia/Kolkata")
    assert len(chart) == 700 and chart["open"].iloc[0] == pytest.approx(5)


# ---------------------------------------------------------------- publishing

def test_the_published_snapshot_has_a_name_of_its_own(tmp_path, monkeypatch):
    sent = []
    (tmp_path / "market_today.json.gz").write_bytes(b"prices")
    monkeypatch.setattr(fetch_india, "FOLDER", tmp_path)
    monkeypatch.setattr(fetch_india.fetch_market, "publish", lambda file: sent.append((Path(file).name, Path(file).read_bytes())))
    monkeypatch.setattr(fetch_india, "save_live", lambda waits, timeout: None)
    assert fetch_india.publish_live() is None and sent == [("market_today_in.json.gz", b"prices")]
    monkeypatch.setattr(fetch_india, "publish", lambda: 1 / 0)
    assert "ZeroDivisionError" in fetch_india.publish_live()  # one bad minute doesn't end the day


def test_the_watch_ends_without_an_error_on_a_holiday(monkeypatch):
    monkeypatch.setattr(fetch_india.countries, "trades_on", lambda day, country: False)
    monkeypatch.setattr(fetch_india, "publish_live", lambda: pytest.fail("nothing trades today"))
    assert fetch_india.watch() is None


def test_indian_price_bars_come_from_their_own_published_file():
    import tool_data
    looked = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(tool_data, "_bars_file", lambda local: looked.append(local.name))
        tool_data.load_bars("TCS.NS")
        tool_data.load_bars("^NSEI", within_day=True)
    assert looked == ["price_history_in.parquet", "intraday_history_in.parquet"]


@pytest.mark.parametrize("given, shown", [
    ("Tata Consultancy Services Limited", "Tata Consultancy Services"), ("SHUKRA MEDTECH LIMITED", "Shukra Medtech"), ("Bajaj Finserv Ltd.", "Bajaj Finserv"), ("The Tata Power Company Limited", "Tata Power Company"),
    ("JINDAL SUPREME (INDIA) L", "Jindal Supreme (India)"), ("HEG LIMITED", "HEG"), ("State Bank of India", "State Bank of India"), ("GAIL (India) Limited", "GAIL (India)"), ("Limited", "Limited"), ("ntc industries limited", "ntc industries"),
])
def test_a_company_goes_without_its_legal_ending(given, shown):
    assert indian_markets.plain_name(given) == shown


def test_a_chart_of_another_country_is_in_its_own_money(monkeypatch):
    import site_chart
    monkeypatch.setattr(site_chart.country_choice, "current", lambda: countries.INDIA)
    assert [site_chart.home(symbol).sign for symbol in ("CL=F", "EWJ", "INR=X", "^NSEI", "TCS.NS")] == ["$", "$", "₹", "₹", "₹"]
    monkeypatch.setattr(site_chart.country_choice, "current", lambda: countries.US)
    assert site_chart.home("CL=F") is countries.US


def test_the_fast_site_brings_the_prices_of_every_market_that_india_shows():
    abroad = market_sections.symbols_abroad()
    shown = {market.symbol for key in ("world", "bonds", "money") for tab in market_sections.SECTIONS[key].tabs.values() for group in tab.groups for market in market_groups.markets(group)}
    assert {"CL=F", "SPY", "TLT", "GC=F"} <= abroad and shown - abroad <= set(indian_markets.NAMES)
