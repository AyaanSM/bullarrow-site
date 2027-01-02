"""Top Investors of the USA on the finished site: one tool with five tabs, visitor_tools/top_investors.js.

The figures are made here once for all of its addresses, before any page is (save_all), by investor_tool.py. What only people with an account get is in files
whose addresses stand in members.only(), which the server leaves out for everybody else. Below the tool, the same page is written in a few lines and tables for
search engines, browsers without scripts and the day the tool doesn't load. The older pages of smart_money_view.py show where the past quarters are missing.
"""

import html
import json
import multiprocessing
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks
import countries
import investor_list
import investor_past_view as past
import investor_story
import investor_story_view
import investor_tool as tool
import logos
import members
import smart_money as smart
import smart_money_view as view
import story_chart
import their_moves_view
import tool_data as data
import us_holidays

TOOLS = Path(__file__).resolve().parent / "visitor_tools"
SAVE, NEXT = None, None  # fast_site/build.py puts in what saves a file with figures, and what saves the code of the page. Each gives the address
FOUND = {}  # what save_all() saved: {"main", "stocks", "firms"}: address, {"open", "whole"}: {investor: address}
START = "2016-12-31"  # the first quarter shown
OPEN_CROWDS = 12  # crowded stocks that everybody can open
TILES = 18  # holdings on the small map beside the list
CHART_FILE = 20  # stocks whose charts share a file
_part = st.components.v2.component("offherd_top_investors", isolate_styles=False, js=(TOOLS / "top_investors_start.js").read_text())
_made = {}  # what the processes that save_all() starts read from their parent


def write(text):
    return html.escape(str(text), quote=True)


def script():
    return (TOOLS / "top_investors.js").read_text().replace('"/* top_investors.css */"', json.dumps((TOOLS / "top_investors.css").read_text()))


def is_ready():
    return bool(FOUND)


def _portfolios():
    """Every holding of the investors on our list in every quarter, or None without the private file. The newest reports are added if the file is older than they are."""
    path = past.FOLDER / "portfolios.parquet"
    return pd.read_parquet(path) if path.exists() else None


def with_newest(rows, holdings, last):
    """rows with the reports that came in since they were made. holdings are the newest ones, with what was held before, and last says of which quarter each investor's is.

    A stock that split since then has more shares in the newest report than rows know, which the number before shows."""
    ends = rows.groupby("key")["quarter"].max()
    out = [rows]
    for key, quarter in last["quarter"].items():
        if key not in ends.index or quarter <= ends[key]:
            continue
        own = holdings[holdings["investor"].eq(key) & holdings["kind"].eq(smart.STOCK)]
        old = rows[rows["key"].eq(key) & rows["quarter"].eq(ends[key])]
        by_name = dict(zip(old["name"], old["id"]))
        own = own.assign(id=[ticker or by_name.get(name, name) for ticker, name in zip(own["ticker"], own["name"])], quarter=quarter, key=key)
        before = old.set_index("id")["shares"]
        times = (own.set_index("id")["sharesBefore"] / before).dropna()
        times = times[~times.between(1 / 1.05, 1.05) & (times > 0)]
        if len(times):
            mine = rows["key"].eq(key)
            out[0] = out[0].assign(shares=out[0]["shares"] * out[0]["id"].where(mine).map(times).fillna(1.0))
        out.append(own.loc[own["shares"] > 0, ["shares", "value", "id", "ticker", "name", "quarter", "key"]])
    return pd.concat(out, ignore_index=True)


def _names(past_rows, buys, stocks, holdings, since):
    """{id: [name, change of the price since the quarter's end, whether it has a page and a logo]}"""
    funds = dict(zip(data.load("fund_list")["ticker"], data.load("fund_list")["name"]))
    every = pd.concat([past_rows[["id", "ticker", "name"]], buys[["id", "ticker", "name"]], holdings.loc[holdings["ticker"].ne(""), ["ticker", "name"]].assign(id=lambda table: table["ticker"])]).drop_duplicates("id", keep="last")
    out = {}
    for one, ticker, name in every.itertuples(index=False):
        symbol = name.rpartition("(")[2].rstrip(")") if name.endswith(")") else ""
        known = bool(ticker) and ticker in stocks.index
        said = view._short(ticker, stocks.at[ticker, "company"]) if known else funds.get(ticker) or (funds.get(symbol) if not ticker else None) or tool.plain(name)
        out[one] = [said, tool._round(since.get(ticker), 4) if ticker else None, int(known)]
    return out


def _paid(ticker):
    bars = data.load_bars(ticker)
    if not len(bars):
        return None
    payouts = data.load_payouts(ticker)
    return story_chart.paid_prices(bars, payouts) if payouts is not None else bars[["open", "high", "low", "close"]]


def _chart(ticker):
    """(the chart of one stock, its daily prices, its statements), or None if we have no prices of this company."""
    bars = _paid(ticker)
    if bars is None or len(bars) < 60 or not tool.fits(bars, _made["reported"].get(ticker, {})):
        return None
    periods = data.load_periods(ticker)
    days = _made["days"]
    return tool.chart_file(bars[pd.Timestamp(days[0]) - pd.DateOffset(years=1):], investor_story.business(periods, pd.Timestamp(days[0]), bars.index[-1]), days), bars, periods


def _save_charts(part):
    """Saves the charts of some stocks in one file, and gives (its address, the stocks in it, the sentences about everybody's holdings in them)."""
    charts, said = {}, []
    for ticker in part:
        found = _chart(ticker)
        if found:
            charts[ticker], bars, periods = found
        for key in _made["told"].get(ticker, ()) if found else ():
            own, item = _made["each"][key], investor_list.INVESTORS[key]
            name = _made["names"][ticker][0]
            if ticker not in _made["stocks"] or investor_story_view.is_own(item.firm, name):
                continue
            shares = own.shares.loc[ticker].iloc[own.start:]
            if (shares > 0).any():
                shares = shares.set_axis(pd.to_datetime(shares.index))
                said.append((key, ticker, tool.head(item.firm, name, shares, START, own.days[-1], bars, periods, _made["newest"])))
    return (SAVE("investor-charts.json", charts) if charts else "", list(charts), said)


def _save_investor(key):
    own, item, names = _made["each"][key], investor_list.INVESTORS[key], _made["names"]
    heads = dict(_made["said"].get(key, {}))
    for one in sum(own.told(), []):
        if one not in heads and one in names and not (one in _made["stocks"] and investor_story_view.is_own(item.firm, names[one][0])):
            shares = own.shares.loc[one].iloc[own.start:]
            if (shares > 0).any():
                heads[one] = tool.head(item.firm, names[one][0], shares.set_axis(pd.to_datetime(shares.index)), START, own.days[-1], None, None, _made["newest"])
    buys = _made["buys"].get(key, [])
    return key, SAVE("investor-some.json", own.file(names, buys, heads, own.open())), SAVE("investor-all.json", own.file(names, buys, heads))


def _credits():
    return {key: text for key in investor_list.INVESTORS if (text := logos.credit(key).strip())}


def _people(investors, holdings, moves, last, stocks, newest, since_all, own_buys, names, counts):
    """The list of the Overview: {investor: what its line and the card beside it show}"""
    changed = moves[moves["quarter"].eq(moves["investor"].map(last["quarter"]))]
    changes = {key: view._largest(part) for key, part in changed.assign(name=view._company(changed, stocks)).groupby("investor")}
    held = holdings[holdings["kind"].eq(smart.STOCK) & (holdings["shares"] > 0)].sort_values("weight", ascending=False)
    held = held.assign(change=held["shares"] / held["sharesBefore"].where(held["sharesBefore"] > 0) - 1)
    largest = dict(list(held.groupby("investor").head(TILES).groupby("investor")))

    def trade(row):
        return [row.ticker, names[row.ticker][0] if row.ticker in names else tool.plain(row.name), int(round(row.amount)), view._size_of_change(row), int(row.ticker in stocks.index)] if row else None

    out = {}
    for key, item in investors.items():
        about, own = last.loc[key], own_buys[own_buys["key"].eq(key)]
        bought, sold = changes.get(key, (None, None))
        tiles = [[row.ticker, names[row.ticker][0] if row.ticker in names else tool.plain(row.name), tool._round(row.weight, 4), "n" if row.sharesBefore == 0 else tool._round(row.change, 4)] for row in largest[key].itertuples()]
        out[key] = {"name": item.name, "firm": investor_list.NOW.get(key, item.firm), "short": item.firm, "kinds": view._kinds_of(key, item), "value": int(about["value"]), "count": counts[key], "buy": trade(bought), "sell": trade(sold),
                    "since": tool._round(since_all.get(key), 4), "beat": [tool.beat(own), tool.beat(own, "3")], "tiles": tiles} | ({"old": about["quarter"]} if about["quarter"] != newest else {})
    return out


def save_all(workers):
    """Makes and saves every figure of the page. Nothing happens without the private file of the past quarters, and the older page shows."""
    rows, known = _portfolios(), past.load()
    if rows is None or known is None or not view.MOVES_FILE.exists():
        return 0
    investors, holdings, moves, quarters, last = view._reported(investor_list.INVESTORS)
    stocks, newest = data.scan_table(), smart.common(quarters)
    moved, market, day = view.since_report(newest)
    rows = with_newest(rows, holdings, last)
    days = sorted(rows["quarter"].unique())
    ours = {item.ciks[0]: key for key, item in investor_list.INVESTORS.items()}
    _, buys, _, _, _, _ = known
    own_buys = buys.assign(key=buys.index.map(ours)).dropna(subset=["key"])
    names = _names(rows, own_buys, stocks, holdings, moved)
    each = {key: tool.Portfolio(part, START) for key, part in rows[rows["key"].isin(list(investors))].groupby("key")}
    told = {}
    for key, own in each.items():
        for one in sum(own.told(), []):
            told.setdefault(one, []).append(key)
    with_symbol = rows[rows["ticker"].ne("")]
    price = (with_symbol["value"] / with_symbol["shares"]).groupby([with_symbol["id"], with_symbol["quarter"]]).median()
    _made.update(days=[one for one in days if one >= START], newest=newest, each=each, names=names, stocks=set(stocks.index), told=told, said={},
                 reported={one: part.droplevel(0).to_dict() for one, part in price.groupby(level=0)}, buys={key: tool.buy_rows(part) for key, part in own_buys.groupby("key")})
    tickers = sorted(_made["reported"])
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        charts = pool.map(_save_charts, [tickers[at:at + CHART_FILE] for at in range(0, len(tickers), CHART_FILE)], chunksize=1)
    for _, _, found in charts:
        for key, one, text in found:
            _made["said"].setdefault(key, {})[one] = text
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        files = pool.map(_save_investor, sorted(each, key=lambda key: -each[key].shares.size), chunksize=1)
    picked = smart.comparable(quarters)
    places = {key: place for place, key in enumerate(investors)}
    counted, history = tool.owners_by_quarter(rows, _made["days"])
    crowds = tool.crowd_rows(holdings, picked, history, places)
    table, chance = pd.read_parquet(past.FOLDER / "crowds.parquet"), pd.read_csv(past.FOLDER / "chance.csv").set_index("what")
    of_common = [key for key in investors if last.at[key, "quarter"] == newest]
    order, same, both = tool.alike(rows, of_common, newest)
    crowded = [ticker for ticker in crowds if ticker in stocks.index][:2 * OPEN_CROWDS]
    left = [[one, names.get(one, [tool.plain(table.loc[table["id"].eq(one), "name"].iloc[-1]), None, 0])[0], *rest] for one, *rest in tool.left_rows(table)[:6]]
    people = _people(investors, holdings, moves, last, stocks, newest, smart.since(holdings, moved).where(last["quarter"].eq(newest)), own_buys, names, {key: int((own.shares.iloc[:, -1] > 0).sum()) for key, own in each.items()})
    end = pd.Timestamp(newest)
    main = {
        "quarter": newest, "due": f"{smart.due(end + pd.offsets.QuarterEnd(1), us_holidays.trades_on):%Y-%m-%d}", "day": f"{pd.Timestamp(day):%Y-%m-%d}", "market": tool._round(market, 4), "days": _made["days"], "counted": counted, "people": people,
        "famous": [key for key in investor_list.FAMOUS if key in investors], "kinds": [[kind, name] for kind, (name, _) in view.KINDS.items()], "rated": tool.RATED, "rates": tool.rates(own_buys, buys, chance, table), "left": left, "crowd": {"owners": tool.CROWD, "picky": smart.PICKY},
        "copied": [{"day": f"{row['day']:%Y-%m-%d}", **{name: round(row[name], 4) for name in ("bought", "sold", "market")}} for row in view.copied_rows()], "most": investor_story.COPIED,
        "alike": {"order": order, "same": same, "both": both}, "crowded": [[ticker, *names[ticker], *crowds[ticker]["n"]] for ticker in crowded], "stocks": {ticker: crowds[ticker] for ticker in crowded[:OPEN_CROWDS]},
        "charts": [[held[0], held[-1], address] for address, held, _ in charts if address], "credits": _credits(),
    }
    FOUND.update(main=SAVE("investors.json", main), open={key: some for key, some, _ in files}, whole={key: whole for key, _, whole in files},
                 stocks=SAVE("investor-stocks.json", {ticker: [*names[ticker], crowds[ticker]] for ticker in crowds if ticker in names}),
                 firms=SAVE("investor-firms.json", [[key, name, city] for key, name, city in zip(*(view.load_firms().reset_index().iloc[:, 0], view.load_firms()["name"], view.load_firms()["city"]))]) if len(view.load_firms()) else "")
    charted = sum(len(held) for _, held, _ in charts)
    print(f"Top Investors: {len(files)} portfolios and {charted:,} charts of {len(tickers):,} stocks", flush=True)
    _made.clear()
    return len(files)


def _draw_tool():
    """What starts the tool, which reads in the address what to open."""
    _part(key="top_investors", data={"next": NEXT(), "main": FOUND["main"], "open": FOUND["open"], "firms": FOUND["firms"], "locked": members.has_outsiders()})
    st.html("<style>@media (scripting: enabled) {.block-container:not(.older) .st-key-screener:has([data-part=offherd_top_investors]) > :not(:has([data-part=offherd_top_investors], .st-key-block_yours), [data-part=offherd_top_investors], .st-key-block_yours) {visibility: hidden;}}</style>")
    members.only("investors", lambda: st.html(f'<div hidden data-investor-files="{write(json.dumps({"whole": FOUND["whole"], "stocks": FOUND["stocks"]}))}"></div>'))


def draw_page(asked, investors, holdings, quarters, last, stocks):
    """Draws the finished page for an address, or nothing where the past quarters are missing. Gives whether it did."""
    if not is_ready():
        return False
    _draw_tool()
    key = asked.get(view.PARAM)
    if key:
        words_of_one(key, investors[key], holdings, last, stocks)
    else:
        words_of_everyone(investors, last)
        if not asked:
            their_moves_view.draw(f"The {len(smart.comparable(quarters))} investors here who own up to {smart.PICKY} stocks each, and what they did with yours from {view._months(smart.common(quarters))}.")
    return True


def words_of_everyone(investors, last):
    """The Overview in words: who is in it, with a link to each."""
    lines = "".join(f'<tr><td><a href="top-investors?{view.PARAM}={key}" target="_self">{write(item.name)}</a></td><td>{write(investor_list.NOW.get(key, item.firm))}</td><td class="num">{countries.money(last.at[key, "value"])}</td></tr>' for key, item in investors.items())
    with blocks.block("intro"):
        st.html(f'<div class="ti-page"><h1 class="page-title ti-title">{view.TITLE}</h1><p class="said">What {len(investors)} well-known investors own, what they bought and sold, and how often they were right. From their reports to the SEC for {view._day(smart.common(view.load()[2]))}.</p></div>')
    with blocks.block("list"):
        st.html(f'<table class="ti-some"><thead><tr><th>Investor</th><th>Firm</th><th>Portfolio</th></tr></thead><tbody>{lines}</tbody></table>')


def words_of_one(key, item, holdings, last, stocks):
    """One investor in words: the size of the portfolio and its ten largest stocks."""
    own = holdings[holdings["investor"].eq(key) & holdings["kind"].eq(smart.STOCK) & (holdings["shares"] > 0)].sort_values("weight", ascending=False).head(tool.OPEN)
    about = last.loc[key]
    with blocks.block("investor"):
        view.draw_head(item.name, f"{investor_list.NOW.get(key, item.firm)}. {item.style}.", key)
        st.html(f'<div class="ti-page"><p class="said">Its report for {view._day(about["quarter"])} has {about["positions"]:,} stocks worth {countries.money(about["value"])}.</p></div>')
    with blocks.block("largest", "Largest Holdings"):
        lines = "".join(f'<tr><td>{view._stock(row.ticker, name, known=stocks.index)}</td><td class="num">{row.weight:.1%}</td><td class="num">{countries.money(row.value)}</td></tr>' for row, name in zip(own.itertuples(), view._company(own, stocks)))
        st.html(f'<table class="ti-some"><thead><tr><th>Stock</th><th>Part of Portfolio</th><th>Worth</th></tr></thead><tbody>{lines}</tbody></table>')
