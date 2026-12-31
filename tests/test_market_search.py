"""The search finds gold, Bitcoin, currencies and indexes by the names that people use, and says so when something isn't covered."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

import chart_symbols
import countries
import market_groups
import market_names
import search_box
import site_chart
import top_bar

ROOT = Path(__file__).resolve().parent.parent
FIRST = {
    "gold": "GC=F", "Gold price": "GC=F", "oil": "CL=F", "crude oil": "CL=F", "brent": "BZ=F", "silver": "SI=F", "natural gas": "NG=F", "gas": "NG=F", "corn": "ZC=F", "coffee": "KC=F", "steel": "HRC=F",
    "rice": "ZR=F", "bitcoin": "BTC-USD", "bitcoins": "BTC-USD", "BTC": "BTC-USD", "eth": "ETH-USD", "ether": "ETH-USD", "crypto": "BTC-USD", "solana": "SOL-USD", "ripple": "XRP-USD", "doge": "DOGE-USD", "bitcon": "BTC-USD",
    "euro": "EURUSD=X", "yen": "JPY=X", "usd to inr": "INR=X", "rupee": "INR=X", "dollar": "DX-Y.NYB", "S&P 500": "^GSPC", "sp500": "^GSPC", "dow": "^DJI", "nasdaq": "^IXIC", "nikkei": "^N225", "vix": "^VIX",
    "10 year treasury": "^TNX", "commodities": "GC=F",
    "japan": "EWJ", "apple": "AAPL", "apple stock": "AAPL", "dow inc": "DOW", "gold fields": "GFI", "VOO": "VOO", "real": "O", "go": "GOOGL",
}
COMPANIES = {
    "AAPL": "Apple Inc.", "GOOGL": "Alphabet Inc.", "GFI": "Gold Fields", "DOW": "Dow Inc.", "NDAQ": "Nasdaq, Inc.", "O": "Realty Income", "ABTC": "American Bitcoin", "ETH": "Grayscale Ethereum", "HSDT": "Solana", "KO": "Coca-Cola",
    "GOLD": "Gold.com", "DG": "Dollar General", "OIS": "Oil States International", "STLD": "Steel Dynamics", "LINK": "Interlink Electronics", "CRN": "Corn Company",
}


@pytest.fixture
def india(monkeypatch):
    monkeypatch.setattr(top_bar.country_choice, "current", lambda: countries.INDIA)


@pytest.fixture
def find(tmp_path):
    if not shutil.which("node"):
        pytest.skip("needs Node")

    def ask(labels, words):
        also = {**{("stock", key): names for key, names in search_box.BRANDS.items()}, **top_bar.other_names()}
        options = [[kind, key, label, also.get((kind, key), "")] for (kind, key), label in labels.items()]
        script = (ROOT / "search_box" / "search.js").read_text().split("export default")[0]
        (tmp_path / "try.mjs").write_text(f"{script}\nconst options = {json.dumps(options)};\nconsole.log(JSON.stringify({json.dumps(words)}.map((text) => find(options, text, {json.dumps(market_names.NOT_YET)}))));")
        return json.loads(subprocess.run(["node", tmp_path / "try.mjs"], capture_output=True, text=True, check=True).stdout)

    return ask


def test_everyday_names_find_the_market(find):
    found = find(top_bar.search_options(COMPANIES), list(FIRST))
    assert {word: (one["found"] or [[None, None]])[0][1] for word, one in zip(FIRST, found)} == FIRST


def test_companies_with_the_same_name_stay_in_the_list(find):
    gold, dow = find(top_bar.search_options(COMPANIES), ["gold", "dow"])
    assert {"GOLD", "GFI"} <= {key for _, key, *_ in gold["found"]} and "DOW" in {key for _, key, *_ in dow["found"]}


def test_what_has_no_prices_is_not_taken_for_a_misspelling(find):
    cocoa, price, nothing, coca = find(top_bar.search_options(COMPANIES), ["Cocoa", "cocoa price", "qqzzxxw", "coca cola"])
    assert not cocoa["found"] and not price["found"] and not nothing["found"]
    assert coca["found"][0][1] == "KO"


def test_a_foreign_chart_leaves_the_names_of_the_others_alone(monkeypatch, india):
    names, days = {"^NSEI": "Nifty 50 Index", "GC=F": "Gold"}, pd.DataFrame({"close": [1.0, 2.0]}, index=pd.to_datetime(["2026-12-29", "2026-12-30"]))
    monkeypatch.setattr(site_chart, "names", lambda: names)
    monkeypatch.setattr(site_chart, "_bars", lambda symbol: (days, days))
    monkeypatch.setattr(site_chart, "_follow_prices", lambda *_: None)
    monkeypatch.setattr(site_chart.chart_tool, "draw", lambda *_: None)
    site_chart._draw("GC=F", {"surface": "#ffffff"}, "x", [], {"choices": {"Indexes": {"^NSEI": "", "GC=F": ""}}})
    assert names == {"^NSEI": "Nifty 50 Index", "GC=F": "Gold"}


def test_another_symbol_of_a_fund_finds_its_page(find, monkeypatch):
    monkeypatch.setattr(top_bar.tool_data, "fund_symbols", lambda: {"VFINX": "VFIAX"})
    found, = find(top_bar.search_options(COMPANIES), ["vfinx"])
    assert not found["guessed"] and found["found"][0][:2] == ["fund", "VFIAX"]


def test_india_finds_its_own_markets_first(find, india):
    gold, nifty, bitcoin, euro = find(top_bar.search_options({"TCS.NS": "Tata Consultancy Services"}), ["gold", "nifty", "bitcoin", "euro"])
    assert [one["found"][0][1] for one in (gold, nifty, bitcoin, euro)] == ["GOLDBEES.NS", "^NSEI", "BTC-USD", "EURUSD=X"]
    assert "GC=F" in {key for _, key, *_ in gold["found"]}
    assert set(market_names.kinds(countries.INDIA)) <= set(site_chart.names())  # or its chart would say that there is none


def test_every_market_has_a_chart():
    options = top_bar.search_options({})
    charts = {key for kind, key in options if kind == "etf" or kind in market_names.KINDS}
    assert charts <= set(site_chart.names()) and set(market_names.WORLD) <= set(chart_symbols.NAMES)
    assert not {key for kind, key in options if kind == "etf"} & {key for kind, key in options if kind == "fund"}
    assert set(market_names.ALSO) <= set(market_names.WORLD) | set(market_names.INDIAN_KINDS)
    assert len({market.symbol for market in market_groups.MARKETS.values()}) == len(market_groups.MARKETS)


def test_only_whole_dollars_have_a_dollar_sign():
    signs = {symbol: site_chart._sign(symbol) for symbol in ("GC=F", "BTC-USD", "EURUSD=X", "AAPL", "SPY", "ZC=F", "KC=F", "^N225", "INR=X", "^TNX", "DX-Y.NYB")}
    assert [symbol for symbol, sign in signs.items() if sign] == ["GC=F", "BTC-USD", "EURUSD=X", "AAPL", "SPY"]


def test_a_chart_says_what_its_number_means():
    said = {symbol: market_names.counted_in(symbol) for symbol in [*market_names.WORLD, "AAPL", "SPY"]}
    assert said["ZC=F"] == "The price is for one bushel, in US cents, from the nearest futures contract."
    assert said["AUDUSD=X"] == "It is what one Australian dollar costs in US dollars."
    assert not said["AAPL"] and not said["SPY"] and all(said[symbol] for symbol in market_names.WORLD)


def test_a_company_with_a_topic_opens_that_part_of_its_page(find):
    labels = top_bar.search_options({**COMPANIES, "TSLA": "Tesla, Inc.", "MSFT": "Microsoft", "TGT": "Target Corporation", "SPCX": "Space Exploration Technologies"})
    asked = {"Apple debt": ("AAPL", "debt-due"), "Apple's debt": ("AAPL", "debt-due"), "who owns apple?": ("AAPL", "investors"), "is Tesla overvalued": ("TSLA", "the-price"), "apple earnings date": ("AAPL", "estimates"),
             "tsla pe ratio": ("TSLA", "the-price"), "target earnings": ("TGT", "estimates"), "why is Tesla down": ("TSLA", "the-news")}
    for word, one in zip(asked, find(labels, list(asked))):
        assert (one["found"][0][1], one["found"][0][4]["part"]) == asked[word], word
        assert one["found"][1][1] == asked[word][0] and len(one["found"][1]) == 4  # the company itself comes next
    target, ratio = find(labels, ["target", "pe ratio"])
    assert target["found"][0][1] == "TGT" and len(target["found"][0]) == 4
    assert ratio["found"][0][0] == "screen"  # no company was named


def test_every_topic_is_a_part_of_the_stock_page():
    page = "".join((ROOT / name).read_text() for name in ("company_page.py", "company_sections.py") if (ROOT / name).exists())
    topics = (ROOT / "search_box" / "search.js").read_text().split("const TOPICS")[1].split("].map")[0]
    for part in re.findall(r'^    \[".*?", "([a-z-]+)"', topics, re.M):
        assert f'"{part}"' in page, part


def test_two_companies_lead_to_a_comparison(find):
    labels = top_bar.search_options({**COMPANIES, "MSFT": "Microsoft"})
    for one in find(labels, ["apple vs microsoft", "compare Apple and Microsoft"]):
        assert one["found"][0][:2] == ["compare", "AAPL,MSFT"]


def test_a_slip_in_a_famous_name_finds_it_before_a_small_ticker(find):
    aple, apple = find(top_bar.search_options({"AAPL": "Apple Inc.", **{f"T{at}": f"Filler {at}" for at in range(45)}, "APLE": "Apple Hospitality REIT"}), ["aple", "apple"])
    assert [key for _, key, *_ in aple["found"]][:2] == ["AAPL", "APLE"] and apple["found"][0][1] == "AAPL"


def test_everyday_words_find_the_page(find):
    pages = {"earnings calendar": "Earnings Calendar", "calendar": "Earnings Calendar", "ipo": "New Listings", "inflation": "Economic Reports", "gainers": "Biggest Gainers", "fear and greed": "Market Health", "recession": "Risk Monitor", "news": "Stories", "dividend stocks": "covered-dividends", "cheap stocks": "classic-value"}
    assert {word: one["found"][0][1] for word, one in zip(pages, find(top_bar.search_options(COMPANIES), list(pages)))} == pages
