"""The markets that the search finds besides stocks and funds: commodities, cryptocurrencies, currencies, indexes and interest rates. No Streamlit.

Each one opens its chart. What people call them ("oil", "BTC", "USD to INR") is here, and the markets themselves are in market_groups.py. A market
that isn't listed there has no prices, so the search says that it isn't covered.
"""

import re

import chart_symbols
import countries
import indian_markets
import market_groups

COMMODITY, CRYPTO, CURRENCY, INDEX, RATE = KINDS = ("commodity", "crypto", "currency", "index", "rate")
GROUP_KINDS = {  # in the order that breaks ties between equal matches
    "commodities": COMMODITY, "cm_metals": COMMODITY, "cm_energy": COMMODITY, "cm_farm": COMMODITY, "cm_more": COMMODITY, "fx_crypto": CRYPTO, "us": INDEX,
    "fx_other": CURRENCY, "currencies": CURRENCY, "fx_dollars": CURRENCY, "fx_per_dollar": CURRENCY, "fx_more": CURRENCY,
    "wi_americas": INDEX, "wi_europe": INDEX, "wi_asia": INDEX, "wi_africa": INDEX, "yields": RATE,
}
NOT_YET = ["cocoa", "cacao", "uranium", "lithium", "nickel", "zinc", "cobalt", "shiba inu", "shiba", "shib"]  # no usable prices. The search says so instead of guessing at Coca-Cola
GENERAL = {  # words for all of a kind
    COMMODITY: "Commodities, Commodity, Raw Materials, Futures", CRYPTO: "Crypto, Cryptocurrency, Cryptocurrencies, Coins", CURRENCY: "Currency, Currencies, Forex, FX, Exchange Rate",
    INDEX: "Indexes, Indices, Stock Market", RATE: "Interest Rates, Treasury Yields, Bond Yields, Treasuries",
}
ALSO = {
    "GC=F": "Gold, XAU", "SI=F": "Silver, XAG", "HG=F": "Copper", "PL=F": "Platinum, XPT", "PA=F": "Palladium, XPD", "ALI=F": "Aluminum, Aluminium",
    "CL=F": "Oil, Crude, US Oil, WTI, Petroleum, West Texas", "BZ=F": "Oil, Crude, World Oil, Brent, Petroleum", "NG=F": "Gas, Nat Gas, LNG", "RB=F": "Gas, Petrol", "HO=F": "Oil, Diesel",
    "ZC=F": "Maize", "ZS=F": "Soya, Soy", "OJ=F": "OJ", "LE=F": "Cattle, Beef, Cows", "HE=F": "Hogs, Pork, Pigs",
    "ZR=F": "Rice", "ZL=F": "Soy Oil", "LBR=F": "Wood, Timber", "HRC=F": "Steel",
    "BTC-USD": "BTC, XBT", "ETH-USD": "ETH, Ether", "SOL-USD": "SOL", "XRP-USD": "XRP, Ripple", "BNB-USD": "BNB, Binance Coin", "TRX-USD": "TRX", "DOGE-USD": "DOGE, Doge Coin",
    "ADA-USD": "ADA", "LINK-USD": "LINK", "BCH-USD": "BCH", "LTC-USD": "LTC, Lite Coin", "XLM-USD": "XLM, Lumens", "AVAX-USD": "AVAX", "DOT-USD": "DOT",
    "DX-Y.NYB": "DXY, USD, Dollar, US Dollar", "EURUSD=X": "Euro, Euros", "GBPUSD=X": "Pound, Sterling, British Pound", "JPY=X": "Yen, Japanese Yen", "CNY=X": "Yuan, Renminbi, RMB",
    "INR=X": "Rupee, Rupees, Dollar to Rupee", "CHF=X": "Franc", "MXN=X": "Peso", "KRW=X": "Won", "TRY=X": "Lira", "ZAR=X": "Rand",
    "^GSPC": "S&P, S&P 500, SP500, S and P 500, SPX, US Stocks", "^DJI": "Dow, Dow Jones, Dow 30, DJIA", "^IXIC": "Nasdaq, Nasdaq Composite", "^NDX": "Nasdaq, Nasdaq 100, NDX",
    "^RUT": "Russell 2000, Russell, Small Caps", "^VIX": "VIX, Fear Index, Volatility", "^FTSE": "FTSE", "^GDAXI": "DAX", "^FCHI": "CAC", "^N225": "Nikkei", "^STOXX50E": "Stoxx",
    "^NSEI": "Nifty, Nifty 50", "^BSESN": "Sensex, BSE", "000001.SS": "SSE", "^KS11": "KOSPI", "^AXJO": "ASX", "^GSPTSE": "TSX",
    "^TNX": "10 Year Treasury, 10-Year Yield", "^FVX": "5 Year Treasury, 5-Year Yield", "^TYX": "30 Year Treasury, 30-Year Yield", "^IRX": "3 Month Treasury, T-Bill",
    "GOLDBEES.NS": "Gold", "NIFTYBEES.NS": "Nifty ETF", "^CRSLDX": "Nifty", "^INDIAVIX": "VIX, Fear Index, Volatility",
}
INDIAN_KINDS = {**dict.fromkeys(indian_markets.INDEXES, INDEX), **dict.fromkeys(indian_markets.SECTORS, INDEX), "NIFTYBEES.NS": INDEX, "GOLDBEES.NS": COMMODITY, "INR=X": CURRENCY}
HUNDREDS = {market.symbol for group in market_groups.INDIAN.values() for market in group.markets} - {"GOLDBEES.NS", "INR=X"}

LOANS = {"cb_grade": "Bonds", "cb_length": "Company Bonds", "gb_length": "US Government Bonds"}  # what the short names of these funds leave out


def _kinds():
    found = {}
    for key, kind in GROUP_KINDS.items():
        for market in market_groups.markets(key):
            found.setdefault(market.symbol, CRYPTO if market.symbol.endswith("-USD") else kind)
    return found


WORLD = _kinds()  # {symbol: kind}


def kinds(country):
    """{symbol: kind} of every market that a country's search finds. India's own come first there."""
    return WORLD if country is countries.US else {**INDIAN_KINDS, **{symbol: kind for symbol, kind in WORLD.items() if symbol not in INDIAN_KINDS}}


def name(symbol):
    """As its chart calls it, but an index by its own name before its country's: Nikkei 225, Japan."""
    if symbol in indian_markets.NAMES and symbol not in WORLD:
        return indian_markets.NAMES[symbol].removesuffix(" Index").replace(" Index,", ",")
    whole = chart_symbols.NAMES[symbol].removesuffix(", Percent")
    market = market_groups.MARKETS.get(symbol)
    if WORLD[symbol] != INDEX:
        return whole
    return whole.removesuffix(" Index").replace(" Index,", ",") if symbol in chart_symbols.INDEXES else f"{market.about}, {market.name.split(', ')[0]}"  # the search says Index beside it


def labels(country):
    return {(kind, symbol): name(symbol) for symbol, kind in kinds(country).items()}


def other_names(country):
    """More words that find a market, by (kind, symbol)."""
    found = {}
    for symbol, kind in kinds(country).items():
        words = [ALSO.get(symbol, ""), GENERAL[kind], symbol]
        if symbol.endswith("=X"):
            code = symbol[:3]
            words.insert(1, f"{code}, {code}USD, USD{code}, {code}/USD, USD/{code}, {code} to USD, USD to {code}")
        found[kind, symbol] = ", ".join(word for word in words if word)
    return found


def chart_funds(known):
    """{ticker: name} of the funds that have a chart and no page of their own. known are those with a page."""
    loans = {market.symbol: f"{words}, {market.name}" for key, words in LOANS.items() for market in market_groups.markets(key)}
    return {symbol: loans.get(symbol) or text.replace("(fund)", "(Fund)") for symbol, text in chart_symbols.NAMES.items() if symbol not in WORLD and symbol not in known}


def counted_in(symbol):
    """What the number on a market's chart means, as a sentence, or nothing for a stock or a fund."""
    if symbol in HUNDREDS:
        return "It counts in points, not in rupees."
    kind, market = WORLD.get(symbol), market_groups.MARKETS.get(symbol)
    if kind is None:
        return ""
    if kind == RATE:
        return "It is the interest the US government pays a year, in percent."
    if kind == INDEX or symbol == "DX-Y.NYB":
        return "It counts in points, not in dollars."
    if kind == COMMODITY:
        amount = market.about.removeprefix("Dollars for ")
        amount = UNITS.get(symbol, amount[:1].lower() + amount[1:])
        return f"The price is for {amount}, in US {'cents' if market.kind == 'cents' else 'dollars'}, from the nearest futures contract."
    if kind == CRYPTO:
        return "The price is for one coin, in US dollars."
    if symbol.endswith("USD=X"):
        *first, last = market.name.split()
        return f"It is what one {' '.join([*first, last.lower()])} costs in US dollars."
    return "It is how much of this money one US dollar buys, so a rise means a stronger dollar."


UNITS = {"NG=F": "one million BTU, a measure of heat"}  # where market_groups.py is too short


def sign(symbol, usual):
    """What stands before the price of a market: nothing where it isn't a whole amount of dollars. usual is for everything else."""
    market = market_groups.MARKETS.get(symbol)
    return "" if market and market.kind in ("cents", "number", "yield") or symbol in HUNDREDS or symbol in WORLD and symbol.endswith("=X") and not symbol.endswith("USD=X") else usual


PARAM = "of"  # what stands in the address of a market's own page, /market?of=bitcoin


def slug(symbol):
    """bitcoin, gold, nikkei-225-japan."""
    return re.sub(r"[^a-z0-9]+", "-", name(symbol).lower()).strip("-")


def slugs(country):
    """{symbol: what its address says}, for every market with a page (market_page.py)."""
    return {symbol: slug(symbol) for symbol in kinds(country)}


def address(symbol):
    return {PARAM: slug(symbol)}
