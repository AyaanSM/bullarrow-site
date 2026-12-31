"""The page of one market: a coin, a commodity, a currency, an index or an interest rate. The search leads here, and so does the list of all of them.

    /market                 the list, by kind
    /market?of=bitcoin      one of them

It answers what an owner or a curious visitor asks: what happened, how far it can fall, what buyers got, whether it helps when stocks fall, and which
companies move with it. The counting is in market_facts.py. The chart that tells the story is story_view.py's, and all tools open over it.
"""

import html
import re
from typing import NamedTuple
from urllib.parse import urlencode

import pandas as pd
import streamlit as st

import blocks
import chart_symbols
import countries
import country_choice
import fund_report_view as reports
import live_marks as live
import market_board
import market_facts as facts
import market_groups
import market_names as names
import market_today as market
import research_view as research
import site_chart
import story_chart
import story_view
import today_view as today
import tool_data as data
import tool_look
import what_moves_view as moves

PARAM = names.PARAM
STOCKS = "^GSPC"


class Base(NamedTuple):
    """The stocks a market is held against."""
    symbol: str
    name: str
    inside: str  # within a sentence
    whose: str


US_STOCKS, INDIAN_STOCKS = Base(STOCKS, "S&P 500", "the S&P 500", "US Stocks"), Base("^NSEI", "Nifty 50", "the Nifty 50", "Indian Stocks")
US_INDEXES = {STOCKS, "^DJI", "^IXIC", "^NDX", "^RUT"}
SLIP = .03  # how far a currency's price of a day may reach beyond its open and close, or five usual days if that is more


def base_of(symbol):
    """India's own indexes and gold in rupees stand beside India's stocks, all others beside those of the USA. A fund of the Nifty 50 would only be held against itself."""
    return INDIAN_STOCKS if symbol in names.INDIAN_KINDS and symbol not in names.WORLD and symbol != "NIFTYBEES.NS" else US_STOCKS


def paid_of(symbol):
    """The prices of those stocks as an owner had them. Beside a coin or a metal, which pays nothing, stocks count with their dividends, as on the pages of funds. An index has none in it, so it stands beside one."""
    return "SPY" if base_of(symbol) is US_STOCKS and kind_of(symbol) in (names.CRYPTO, names.COMMODITY) else base_of(symbol).symbol


def own_money(symbol):
    return " Each is in its own currency." if kind_of(symbol) == names.INDEX and base_of(symbol) is US_STOCKS and symbol not in US_INDEXES else ""
TITLES = {names.CRYPTO: "Coins", names.COMMODITY: "Commodities", names.CURRENCY: "Currencies", names.INDEX: "Stock Indexes", names.RATE: "US Interest Rates"}
KIND = {names.CRYPTO: "Cryptocurrency", names.COMMODITY: "Commodity", names.CURRENCY: "Currency", names.INDEX: "Stock Index", names.RATE: "Interest Rate"}
LEVELS = {"^VIX", "^INDIAVIX"}  # go up and down around a level, as interest rates do, so a fall from a record means nothing
SHOWN = 5
FUND = "fund"  # funds_view.py draws some of the parts below for a fund, by its ticker
WIDE = ("movers", "funds")
CALLED = {  # inside a sentence, where the name of the search is too long for one
    "CL=F": "US oil", "BZ=F": "world oil", "HRC=F": "US steel", "^DJI": "the Dow", "^RUT": "the Russell 2000", "^VIX": "the fear gauge", "^IXIC": "the Nasdaq", "DX-Y.NYB": "the dollar index", "^INDIAVIX": "India's fear gauge",
    "^STI": "the Straits Times index", "NIFTYBEES.NS": "this Nifty 50 fund", "^NSEBANK": "the Nifty Bank", "NIFTY_FIN_SERVICE.NS": "the Nifty Financial Services",
    **{f"^CNX{code}": f"the Nifty {name}" for code, name in {"IT": "IT", "PHARMA": "Pharma", "AUTO": "Auto", "FMCG": "FMCG", "METAL": "Metal", "ENERGY": "Energy", "REALTY": "Realty", "INFRA": "Infra", "PSUBANK": "PSU Bank"}.items()},
}
MANY = {"ZS=F", "ZO=F", "HE=F", "LE=F"}  # soybeans were, corn was
MONEY = {  # (one of it, some of it)
    "EURUSD=X": ("euro", "euros"), "GBPUSD=X": ("British pound", "British pounds"), "JPY=X": ("Japanese yen", "Japanese yen"), "CHF=X": ("Swiss franc", "Swiss francs"), "INR=X": ("Indian rupee", "Indian rupees"),
    "CNY=X": ("Chinese yuan", "Chinese yuan"), "KRW=X": ("South Korean won", "South Korean won"), "MXN=X": ("Mexican peso", "Mexican pesos"), "BRL=X": ("Brazilian real", "Brazilian reais"), "SEK=X": ("Swedish krona", "Swedish kronor"),
    "TRY=X": ("Turkish lira", "Turkish lira"), "ZAR=X": ("South African rand", "South African rand"), "NOK=X": ("Norwegian krone", "Norwegian kroner"), "DKK=X": ("Danish krone", "Danish kroner"), "PLN=X": ("Polish zloty", "Polish zlotys"),
    "THB=X": ("Thai baht", "Thai baht"), **{f"{code}=X": (f"{land} dollar", f"{land} dollars") for code, land in {"AUDUSD": "Australian", "NZDUSD": "New Zealand", "CAD": "Canadian", "SGD": "Singapore", "HKD": "Hong Kong"}.items()},
}
FUNDS = {  # with a page of their own here, which has their fees from their own reports
    "GC=F": ("GLD", "IAU"), "SI=F": ("SLV",), "BTC-USD": ("IBIT",), "^GSPC": ("VOO", "IVV", "SPY"), "^NDX": ("QQQ", "QQQM"), "^IXIC": ("ONEQ",), "^DJI": ("DIA",), "^RUT": ("IWM",),
    "^TYX": ("TLT",), "^IRX": ("SGOV",),
}
OF_FUND = {fund: symbol for symbol in ("GC=F", "SI=F", "BTC-USD") for fund in FUNDS[symbol]}
EVENTS = {"CL=F": "oil", "GC=F": "gold", "HG=F": "copper", "BTC-USD": "bitcoin", "DX-Y.NYB": "dollar", "^TNX": "rates", "^VIX": "fear", "^NSEI": "nifty"}
ABOUT = {  # what a commodity or an index is, before the line on how it is counted
    "GC=F": "A metal that people hold as a store of value and make into jewelry.",
    "SI=F": "A metal used in jewelry, coins, solar panels and electronics.",
    "PL=F": "A rare metal used in the exhaust filters of cars and in jewelry.",
    "PA=F": "A rare metal used mostly in the exhaust filters of gasoline cars.",
    "HG=F": "The metal of wires, pipes and motors, so its price tells something about building and industry.",
    "ALI=F": "A light metal used in cars, planes, cans and buildings.",
    "CL=F": "The main oil of the USA, from which gasoline and diesel are made.",
    "BZ=F": "Oil from the North Sea, whose price much of the world's oil follows.",
    "NG=F": "The gas that heats homes and runs many power plants in the USA.",
    "RB=F": "What most cars run on. Stations charge more, as taxes, transport and their own costs come on top.",
    "HO=F": "A fuel close to diesel, used for heating and by trucks.",
    "ZC=F": "Feed for animals, and the source of most ethanol in the USA.",
    "ZW=F": "The grain of bread and pasta.",
    "ZS=F": "Beans pressed into feed for animals and into oil.",
    "ZL=F": "An oil for cooking, and for diesel made from plants.",
    "ZO=F": "A grain for breakfast and for horses.",
    "ZR=F": "Rice as it is harvested, still in its husk.",
    "KC=F": "Unroasted arabica beans, the kind in most good coffee.",
    "SB=F": "Raw cane sugar, as it is shipped around the world.",
    "CT=F": "The fiber of shirts and jeans.",
    "OJ=F": "Frozen juice, as it is shipped to those who bottle it.",
    "LE=F": "Cattle ready for the butcher, so its price comes before that of beef.",
    "HE=F": "Hogs ready for the butcher, so their price comes before that of pork.",
    "HRC=F": "Steel in rolls, for cars, pipes and machines.",
    "TIO=F": "The rock that steel is made of.",
    "LBR=F": "Boards for the frames of houses.",
    "^GSPC": "About 500 of the largest US companies. The larger one is, the more it counts.",
    "^DJI": "30 well-known US companies. The higher the price of a share, the more it counts.",
    "^IXIC": "Nearly all stocks on the Nasdaq exchange, many of them technology companies.",
    "^NDX": "About 100 of the largest companies on the Nasdaq exchange, without banks.",
    "^RUT": "About 2,000 smaller US companies.",
    "^NSEI": "50 of the largest companies of India.",
    "^BSESN": "30 large companies of India.",
}
WHAT = {  # what a coin or a fund is. The limits are from bitcoin.org, ethereum.org, xrpl.org, dogecoin.com and avax.network, read on 2026-12-31
    "GOLDBEES.NS": "A fund that holds gold. The price is for one unit, in rupees.", "NIFTYBEES.NS": "A fund that follows the Nifty 50. The price is for one unit, in rupees.",
    "BTC-USD": "Digital money that no central bank issues. Its rules allow 21 million coins at most.",
    "ETH-USD": "Its coin, ether, pays for running programs on the Ethereum network. No rule limits how many there can be.",
    "XRP-USD": "The coin of the XRP Ledger, a network made for payments. All 100 billion were made at the start.",
    "BNB-USD": "The coin of BNB Chain, a network started by the crypto exchange Binance.",
    "SOL-USD": "Pays for transactions on the Solana network.",
    "TRX-USD": "Pays for transactions on the TRON network.",
    "DOGE-USD": "Started as a joke in 2013. Five billion new coins are added every year, without an end.",
    "ADA-USD": "Pays for transactions on the Cardano network.",
    "LINK-USD": "Pays for Chainlink, which brings data from outside, such as prices, onto blockchains.",
    "BCH-USD": "Split off from Bitcoin in 2017 to fit more payments into each block.",
    "LTC-USD": "Made in 2011 after Bitcoin's example, with faster blocks.",
    "XLM-USD": "The coin of Stellar, a network for payments across borders.",
    "AVAX-USD": "Pays for transactions on the Avalanche network. Its rules allow 720 million coins at most.",
    "DOT-USD": "The coin of Polkadot, a network that connects other blockchains.",
}


# ---------------------------------------------------------------- names

def symbol_of(text):
    return next((symbol for symbol, said in names.slugs(country_choice.current()).items() if said == str(text).lower() or symbol == str(text).upper()), None)


def kind_of(symbol):
    return names.kinds(country_choice.current()).get(symbol, FUND)


def is_level(symbol):
    return symbol in LEVELS or kind_of(symbol) == names.RATE


def per_dollar(symbol):
    """Whether its number says how much of this money a dollar buys."""
    return symbol.endswith("=X") and not symbol.endswith("USD=X")


def called(symbol):
    """Its name inside a sentence."""
    if symbol in CALLED:
        return CALLED[symbol]
    if symbol in MONEY:
        return "the dollar" if per_dollar(symbol) else f"the {MONEY[symbol][0]}"
    kind = kind_of(symbol)
    if kind == FUND:
        return symbol
    whole = names.name(symbol)
    if kind == names.INDEX:
        return f"the {whole.split(', ')[0]}"
    if kind == names.RATE:
        return f"the {whole.split(' ')[0].lower()} rate"
    return whole.split(" (")[0].lower() if kind == names.COMMODITY else whole


def against(symbol):
    """The other side of an exchange rate, or nothing."""
    return "" if symbol not in MONEY else f"the {MONEY[symbol][0]}" if per_dollar(symbol) else "the US dollar"


def was(symbol):
    return "Were" if symbol in MANY else "Was"


def title(text):
    """With capitals on the main words, as titles have here: "the British pound" is The British Pound at the start of one."""
    return first("-".join(part[:1].upper() + part[1:] for part in " ".join(word if word in ("in", "of", "and") else word[:1].upper() + word[1:] for word in text.split()).split("-")))


def other_side(symbol):
    """" against the Japanese Yen" for a title, or nothing."""
    return f" against the {title(against(symbol).removeprefix('the '))}" if symbol in MONEY else ""


def first(text):
    return text[:1].upper() + text[1:]


def written(symbol, value):
    """A price as this market counts it: $50,840, 1.0603, 445.75 cents or 5.06%."""
    if kind_of(symbol) == names.RATE:
        return f"{value:.2f}%"
    digits, sign = shape(symbol, value)
    cents = " cents" if (found := market_groups.MARKETS.get(symbol)) and found.kind == "cents" else ""
    return f"{sign}{value:,.{digits}f}{cents}"


def shape(symbol, value):
    """(digits after the point, what stands before the number)."""
    return 4 if value < 1 and not symbol.endswith("=X") else chart_symbols.decimals(symbol) if value < 1000 else 2 if value < 10_000 else 0, site_chart._sign(symbol)


def day(moment, year=True):
    return f"{moment:%b} {moment.day}{f', {moment.year}' if year else ''}"


def short_money(symbol):
    """The yen, the Canadian dollar: a currency as people say it after its country is known."""
    own = MONEY[symbol][0]
    return f"the {own if own.endswith('dollar') else own.split()[-1]}"


def pair(symbol):
    """USD/JPY, as professionals write it, or nothing."""
    code = symbol.removesuffix("=X")
    return "" if symbol not in MONEY else f"USD/{code}" if per_dollar(symbol) else f"{code[:3]}/{code[3:]}"


def times(count):
    return {1: "Once", 2: "Twice"}.get(count, f"{count} Times")


def share(value):
    """Without decimals from 10 percent on, as nobody needs them there."""
    text = research.percent(value, 0 if abs(value) >= .0995 else 1)
    return text if abs(value) < 9.995 else f"{text[0]}{abs(value):,.0%}"


def plain(value):
    return share(value).lstrip("+−")


# ---------------------------------------------------------------- the figures

@st.cache_data(show_spinner=False, max_entries=300)
def _facts(symbol, currency, level, points, against, version, paid=None):
    """Everything on the page that is counted from the closes. version changes when newer prices arrive."""
    closes, stocks = facts.clean(data.load_bars(symbol)["close"], currency), data.load_bars(against)["close"].dropna()
    if len(closes) < 30:
        return None
    return {
        "closes": closes, "usual": facts.usual_day(closes), "stocks_usual": facts.usual_day(stocks), "falls": [] if level or currency else facts.deepest(closes),
        "held": [] if level else facts.held(closes), "beside": [] if symbol in (against, "^VIX", "^INDIAVIX") else facts.beside(closes, stocks, points),
        "decades": facts.decades(closes) if level or currency else [], "years": [] if level or currency else facts.years(closes, None if symbol in (against, "DX-Y.NYB") else data.load_bars(paid)["close"].dropna() if paid else stocks), "lower": facts.higher_than(closes), "lower10": facts.higher_than(closes, 10),
    }


def facts_of(symbol):
    kind = kind_of(symbol)
    return _facts(symbol, symbol.endswith("=X"), is_level(symbol), kind == names.RATE, base_of(symbol).symbol, data.bars_version(), paid_of(symbol))


def about_dollar(text, metal):
    """What a day of the dollar has to do with a metal, in place of two sentences that say the same."""
    return re.sub(r"^The dollar (fell|rose) that day\. It \1 ([\d.]+%)\.", lambda found: f"The dollar {found[1]} {found[2]} that day. {metal} is priced in dollars, so {'a weaker dollar makes it cheaper' if found[1] == 'fell' else 'a stronger dollar makes it dearer'} for buyers abroad.", text)


def story_of(symbol):
    """What the chart tells, or None for one with less than five years, for a level."""
    if is_level(symbol):
        return None
    if symbol in data.STORY_INDEXES:
        story = data.index_story(symbol)
        return story and {**story, "marks": facts.known(story["days"]), "sure": True, "kind": "market", "tools": "All Chart Tools"}
    bars = data.load_bars(symbol)
    closes = facts.clean(bars["close"], symbol.endswith("=X"))
    bars = bars.loc[closes.index]
    if symbol.endswith("=X"):  # these prices have a slip on many days, such as a rupee at 72 while it stood at 83
        reach, body = max(SLIP, 5 * facts.usual_day(closes)), bars[["open", "close"]]
        far = {"high": bars["high"] > body.max(axis=1) * (1 + reach), "low": bars["low"] < body.min(axis=1) * (1 - reach)}
        bars = bars.assign(high=bars["high"].mask(far["high"], body.max(axis=1)), low=bars["low"].mask(far["low"], body.min(axis=1)))
    kind, value = kind_of(symbol), float(closes.iloc[-1])
    cards = data.currency_story_days(symbol, closes) if symbol in MONEY else data.market_story_days(symbol)
    stood = "One unit cost" if symbol.endswith("BEES.NS") else "The index stood at" if kind == names.INDEX or symbol == "DX-Y.NYB" else "One coin cost" if kind == names.CRYPTO else "One dollar bought" if per_dollar(symbol) else "The price was"
    digits, sign = shape(symbol, value)
    cents = " cents" if written(symbol, value).endswith("cents") else ""
    label = {names.INDEX: "Fund" if symbol == "NIFTYBEES.NS" else "Index", names.CURRENCY: "Dollar" if per_dollar(symbol) or symbol not in MONEY else MONEY[symbol][0].split()[-1].capitalize()}.get(kind, title(called(symbol)))
    whole, base = called(symbol), base_of(symbol)
    name = f"Against {against(symbol)}, {whole}" if symbol in MONEY else first(whole)
    if symbol in METALS:
        cards = [{**card, "text": about_dollar(card["text"], "Silver" if symbol == "SI=F" else first(whole))} for card in cards]
    story = facts.story(name, whole, label, stood, bars, data.load_bars(paid_of(symbol)), cards, bool(cards) if symbol in MONEY else _is_marked(symbol), sign, digits, cents, kind == names.CURRENCY, _abroad(symbol, closes), base.name, base.inside, "without its dividends" if paid_of(symbol) == base.symbol else "with dividends", money="" if own_money(symbol) else "$" if base is US_STOCKS else "₹", held=kind != names.COMMODITY or symbol in (*METALS, "GOLDBEES.NS"), lowest_told=kind != names.CURRENCY)
    if story and per_dollar(symbol):  # someone who looks for the yen wants to know how the yen did
        story["turned"] = short_money(symbol)
        change = story["change"]
        lost = f", so {story['turned']} {'lost' if change > 0 else 'gained'} {abs(change / (1 + change)):.0%} of its value" if abs(change) >= .005 else ""
        story["head"] = f"The dollar {story_chart._went(change)} against {story['turned']} in five years{lost}."
        story["note"] = f"When the price rises, {story['turned']} loses value."
        story["figure"] = story["figure"].replace("Change in Each Calendar Year", "The Dollar in Each Year")
    return story and {**story, "slips": symbol.endswith("=X"), "metal": symbol in ("GC=F", "SI=F"), "some": symbol in MONEY, "future": symbol.endswith("=F"), **({"means": f"{story['means']} A fund of {whole} holds futures and can do far worse."} if kind == names.COMMODITY and symbol not in METALS and base is US_STOCKS else {})}


METALS = ("GC=F", "SI=F", "PL=F", "PA=F")  # what a fund can keep in a vault


def _abroad(symbol, closes):
    """What five years of an exchange rate mean for someone with dollars. Nothing for the dollar index."""
    past = facts.after_years(closes, 5)
    if symbol not in MONEY or not len(past):
        return ""
    now = -past.iloc[-1] / (1 + past.iloc[-1]) if per_dollar(symbol) else past.iloc[-1]
    some = MONEY[symbol][1]
    if abs(now) < .005:
        return f"A hotel whose price in {some} stayed the same costs an American as much as five years ago."
    return f"A hotel whose price in {some} stayed the same costs an American {abs(now):.0%} {'less' if now < 0 else 'more'} than five years ago."


def _is_marked(symbol):
    import market_moves

    return market_moves.kind_of(symbol) is not None


def funds_of(symbol):
    known = data.fund_names() if country_choice.has("Funds") else {}
    fees = data.load("fund_list", countries.US).set_index("ticker") if known else None
    if fees is None:
        return []
    fees = reports.with_fees(fees.reset_index().set_index("ticker", drop=False))
    return [(ticker, known[ticker], float(fees.at[ticker, "expenseRatio"])) for ticker in FUNDS.get(symbol, ()) if ticker in known and ticker in fees.index and pd.notna(fees.at[ticker, "expenseRatio"])]


# ---------------------------------------------------------------- the parts

def table(heads, rows, name=""):
    """rows are lists of HTML. The first column is a name, the others are numbers."""
    top = "".join(f"<th>{html.escape(head)}</th>" for head in heads)
    return f'<table class="mp-table {name}"><thead><tr>{top}</tr></thead><tbody>{"".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)}</tbody></table>'


def tone(value, text):
    return f'<span class="{"up" if value > 0 else "down"}">{text}</span>' if abs(value) >= .0005 else text


def since(closes):
    return f"{closes.index[0].year}"


def span(start, end):
    days = (end - start).days
    return ("1 year" if days < 384 else f"{days / 365.25:.1f} years".replace(".0 ", " ")) if days >= 365 else f"{round(days / 30.4)} months" if days >= 46 else f"{days} days"


def price_now(symbol):
    """(price, change today, when it is from) of the newest prices, or None. Most of these trade while the US stock market is closed, so each has its own time."""
    row = today.quote(symbol)
    if row is None or row.get("price") is None or row.get("change") is None:
        return None
    return row["price"], row["change"], f"Price from {countries.stamp(pd.Timestamp(row['time'], unit='s', tz='UTC'), country_choice.current())}." if row.get("time") else ""


def since_when(closes, price, change):
    """Which close a change of today is counted from, if the prices say so. One of a coin can be two days old, as single days are missing."""
    before = price / (1 + change)
    found = next((moment for moment, close in closes.iloc[:-6:-1].items() if abs(close / before - 1) < .0005), None)
    return f"since {day(found, False)}" if found is not None else "since the last close"


DAY_LONG = "in 24 hours"  # what Yahoo counts the change of a coin over, as a coin has no close


def worth(value):
    size, word = next((size, word) for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")) if value >= size or size == 1e6)
    many = value / size
    return f"${many:.{0 if many >= 100 else 1 if many >= 10 else 2}f} {word}"


def coins(value):
    return worth(value)[1:].replace(".00 ", " ").replace(".0 ", " ")


def lead_html(words):
    """On a phone only the last sentence, which says what the price is for, so that the whole chart fits on the first screen."""
    first_part, _, last_part = words.rpartition(". ")
    return f'<span class="mp-wide">{html.escape(first_part)}. </span>{html.escape(last_part)}' if first_part else html.escape(words)


def head_html(symbol, found):
    closes, now = found["closes"], price_now(symbol)
    last, before = float(closes.iloc[-1]), float(closes.iloc[-2])
    price, change, detail = now if now else (last, last / before - 1, f"Last price on {day(closes.index[-1])}.")
    rate, coin = kind_of(symbol) == names.RATE, kind_of(symbol) == names.CRYPTO
    if rate:  # a rate moves in points, and the live marks count in shares
        points = price - price / (1 + change)
        moved = f'<span>{f"{points:+.2f}".replace("-", "−")} points</span>'
    else:
        moved = f'<span class="{"" if symbol in LEVELS else "up" if change > 0 else "down" if change < 0 else "flat"}"{live.move(symbol)}>{research.percent(change, 2)}</span>'
    words = WHAT.get(symbol) or f"{ABOUT.get(symbol, '')} {names.counted_in(symbol)}".strip()
    if per_dollar(symbol):
        words = f"How many {MONEY[symbol][1]} one US dollar buys."
    elif symbol in METALS:
        words = f"{ABOUT[symbol]} The price is for one {'pound' if symbol == 'HG=F' else 'ounce'}, in US dollars."
    unit = f"<i>{MONEY[symbol][1].split()[-1]}</i>" if per_dollar(symbol) else ""
    return (f'<header class="mp-head"><div><p>{KIND[kind_of(symbol)]}{f", {code}" if (code := pair(symbol)) else ""}</p><h1 class="page-title">{html.escape(names.name(symbol) if not per_dollar(symbol) else f"US Dollar in {title(MONEY[symbol][1])}")}</h1><p class="page-lead">{lead_html(words)}</p></div>'
            f'<div class="mp-price"{live.last(symbol, last, day(closes.index[-1], False))}><b{live.price(symbol) if not rate else ""}>{written(symbol, price)}</b>{unit}{moved}<em data-since="{DAY_LONG if coin else "for the dollar, since the last close" if per_dollar(symbol) else ""}">{(DAY_LONG if now else "in the last day") if coin else ("for the dollar, " if per_dollar(symbol) else "") + since_when(closes, price, change)}</em><small{live.when(symbol) if not rate else ""}>{html.escape(detail)}</small></div></header>')


def to_now(symbol, closes):
    """The closes with the price at the top of the page as the last one, so that every figure below counts to the same price."""
    row = today.quote(symbol) or {}
    if not row.get("price") or not row.get("time") or row["time"] < closes.index[-1].timestamp():
        return closes
    day_of = max(pd.Timestamp(row["time"], unit="s").normalize(), closes.index[-1])
    return pd.concat([closes[closes.index < day_of], pd.Series([float(row["price"])], [day_of])])


def strip_html(symbol, found):
    """Four figures that say where it stands, each with what it is held against."""
    found = {**found, "closes": to_now(symbol, found["closes"])}
    closes, out = found["closes"], []
    last, base = float(closes.iloc[-1]), base_of(symbol)
    other = html.escape(base.name)
    ago = facts.after_years(closes, 1)
    if is_level(symbol):
        year = closes[:closes.index[-1] - pd.DateOffset(years=1)]
        out.append(("A Year Ago", written(symbol, float(year.iloc[-1])), day(year.index[-1])))
        ten = closes[closes.index > closes.index[-1] - pd.DateOffset(years=10)]
        out.append(("10-Year Average", written(symbol, float(ten.mean())), "of all days"))
        out.append(("Lower Than Now", f"{found['lower10']:.0%}", "of days in 10 years"))
        top = closes.idxmax()
        out.append(("Highest Close", written(symbol, float(closes.max())), day(top)))
    else:
        if len(ago):
            stocks = facts.after_years(data.load_bars(paid_of(symbol))["close"].dropna(), 1)
            out.append(("Past 12 Months", f'<span class="{"up" if ago.iloc[-1] > 0 else "down"}"{live.gap(symbol, last / (1 + float(ago.iloc[-1])))}>{share(ago.iloc[-1])}</span>', f"for {called(symbol)}" if kind_of(symbol) == names.CURRENCY else "" if kind_of(symbol) == names.CURRENCY else f"{other} {share(stocks.iloc[-1])}" if symbol != STOCKS else "without dividends"))
        top = closes.idxmax()
        out.append(("From Highest Close", f'<span{live.gap(symbol, float(closes.max()))}>{share(last / float(closes.max()) - 1)}</span>' if last < closes.max() else "At it now", f"{written(symbol, float(closes.max()))}, {top:%b %Y}"))
        row = today.quote(symbol) or {}
        if row.get("supply"):
            most = row.get("most")
            out.insert(0, ("All Coins Together", f'<span{live.worth(symbol, row["supply"])}>{worth(row["price"] * row["supply"])}</span>', f"{coins(row['supply'])} coins{f' of {coins(most)} at most' if most and most > row['supply'] else ''}"))
        else:
            out.append(("Typical Day's Move", f"±{found['usual']:.1%}", f"{other} ±{found['stocks_usual']:.1%}" if symbol != STOCKS and kind_of(symbol) != names.CURRENCY else "in five years"))
        year = closes[closes.index > closes.index[-1] - pd.DateOffset(years=1)]
        low, high = float(year.min()), float(year.max())
        out.append(("Closes in 12 Months", f'<span class="both">{written(symbol, low)} <i>to</i> {written(symbol, high)}</span>', f'<u style="--at: {(last - low) / (high - low or 1):.0%}" role="img" aria-label="Where the last close stands between them"></u>'))
    return '<dl class="mp-strip">' + "".join(f"<div><dt>{name}</dt><dd>{value}<small>{note}</small></dd></div>" for name, value, note in out) + "</dl>"


def falls_block(symbol, found):
    closes, name, early = found["closes"], title(called(symbol)), [] if kind_of(symbol) == FUND else facts.under_way(found["falls"], found["closes"])
    falls = [fall for fall in found["falls"] if fall not in early] or found["falls"]
    def deep(step):
        return [fall for fall in falls if round(-fall.depth, 2) >= step]

    step = next((step for many in (3, 2) for step in (.5, .3, .2, .1) if len(deep(step)) >= many), .1)  # the table has exactly the falls that the title counts
    said = {.5: "Half or More", .3: "30% or More", .2: "20% or More", .1: "10% or More"}[step]
    heading = f"{name} Fell {said} {times(len(deep(step)))} since {since(closes)}"
    worst = falls[0]
    if worst.back is None and (closes.index[-1] - worst.high).days > 3 * 365:
        heading = f"{name} {'Are' if symbol in MANY else 'Is'} Still {plain(float(closes.iloc[-1] / closes[worst.high]) - 1)} below {'Their' if symbol in MANY else 'Its'} Record of {worst.high.year}"
    note = "Each fall runs from a record close to the lowest close before that record was reached again."
    late = worst.back is None and worst.depth <= -.3 and (closes.index[-1] - worst.high).days > 5 * 365  # then the table counts the falls since the low on their own
    foot = "On April 20, 2020, oil closed below zero, at −\u2060$37.63. That day isn't counted." if symbol == "CL=F" else f"Our prices begin in {closes.index[0].year}, in the middle of a fall, which isn't counted." if early and len(falls) < len(found["falls"]) else f"The fund began during the fall of {closes.index[0].year}, so that one was deeper than it shows." if kind_of(symbol) == FUND and facts.under_way(falls, closes) else ""
    if late:
        falls = sorted([*[fall for fall in falls if fall.depth <= -.3][:4], *facts.deepest(closes[worst.low:], .3)[:2]], key=lambda fall: fall.depth)
        note = "Falls of 30% or more, from a high to the lowest close before that high was reached again."
        foot = f"The high of {worst.high.year} never was reached again, so falls after {worst.low:%B %Y} are counted from the highest close since then. {foot}".strip()
    listed = falls if late else deep(step)[:8] or falls[:3]
    rows = [[f"{fall.high:%b %Y} <small>to {fall.low:%b %Y}</small>", f'<i style="--w: {abs(fall.depth):.0%}"></i>', f'<b class="down">{share(fall.depth)}</b>', span(fall.high, fall.back) if fall.back is not None else "Not yet"] for fall in listed]
    return heading, note, table(["High to Low", "", "Fall", "Time to Recover"], rows, "falls") + (f'<p class="tl-note">{foot}</p>' if foot else "")


def midway(symbol):
    """Its name in a title after the first word."""
    name = title(called(symbol))
    return "the " + name[4:] if name.startswith("The ") else name


def large(value):
    """A gain of many times without false precision: +1,000%, not +999%."""
    return share(round(value, 1) if value >= 5 else value)


def often(part):
    return "over 99%" if .995 <= part < 1 else "under 1%" if 0 < part < .005 else f"{part:.0%}"


def held_block(symbol, found):
    held = found["held"]
    longest = held[-1]
    heading = f"{'One Year Later' if kind_of(symbol) == names.COMMODITY and symbol not in (*METALS, 'GOLDBEES.NS') else 'One Year after Buying'}, {midway(symbol)} {was(symbol)} Higher {held[0].higher:.0%} of the Time"
    rows = [[f"{one.years} {'Year' if one.years == 1 else 'Years'}", often(one.higher), tone(one.middle, large(one.middle)), tone(one.worst, share(one.worst)), tone(one.latest, share(one.latest))] for one in held]
    few = "" if longest.fits > 6 else f"Only {longest.fits} separate stretches of {longest.years} {'year' if longest.years == 1 else 'years'} fit into this history, so it shows what happened, not what is likely."
    more = {names.INDEX: "Dividends aren't counted.", names.COMMODITY: "The fund's yearly cost is already taken off." if symbol == "GOLDBEES.NS" else "This is the price itself, without the yearly cost of a fund." if symbol in METALS else "This is the price itself. Nobody can simply hold it, and a fund that holds futures can end far lower.", FUND: "With dividends, before taxes."}.get(kind_of(symbol), "")
    return heading, f"Each day since {since(found['closes'])} counts once as the day of buying. Typical is the middle result: half did better, half worse. The last column is for who bought that long ago and still has it.", table(["Held For", "Went Up", "Typical", "Worst", "Until Now"], rows) + f'<p class="tl-note">{f"{few} {more}".strip()}</p>'


def beside_block(symbol, found):
    beside, points, money = found["beside"], kind_of(symbol) == names.RATE, kind_of(symbol) == names.CURRENCY
    up, many, name = sum(one.own > 0 for one in beside), len(beside), title(called(symbol))
    other, base = other_side(symbol), base_of(symbol)
    stocks = html.escape(base.name)
    if many == 1:
        heading = f"The Last Time {base.whose} Fell Hard, {midway(symbol)} {'Rose' if up else 'Fell Too'}{other}"
    elif up in (0, many):
        heading = f"When {base.whose} Fell Hard, {midway(symbol)} {'Rose' if up else 'Fell'} {many} of {many} Times{other}"
    else:
        heading = f"{name} Rose{other} in {up} of the Last {many} Hard Falls of {base.whose}"
    steadier = sum(one.own > one.market for one in beside)
    if points or money:
        note = f"Its change from the {stocks}'s record to its low, whenever stocks fell 15% or more{f' since {beside[-1].high.year}' if many > 6 else ''}."
    elif up == 0 and steadier < many / 2:
        note = f"It lost more than the {stocks} in {many - steadier} of {many}, so it didn't protect anyone who also owned stocks."
    elif up <= many / 2:
        note = f"It held up better than the {stocks} in {steadier} of {many}, and lost money in {many - up}."
    else:
        note = f"It held up better than the {stocks} in {steadier} of {many}. That is no promise for the next one."
    own = (lambda value: f"{value:+.2f} pts".replace("-", "−")) if points else share
    rows = [[f"{one.high:%b %Y} <small>to {one.low:%b %Y}</small>", tone(one.market, share(one.market)), f"<b>{own(one.own) if points else tone(one.own, share(one.own))}</b>"] for one in beside[:7]]
    return heading, note, table([f"{base.whose} Fell", base.name, "Rate" if points else "This Market" if len(name) > 14 else name.removeprefix("The ")], rows)


def years_block(symbol, found):
    """Each year beside the S&P 500. The newest ones stand below the chart already."""
    whole, name, base = found["years"], title(called(symbol)), base_of(symbol)
    full = [one for one in whole if one.year < found["closes"].index[-1].year or found["closes"].index[-1].month == 12 and found["closes"].index[-1].day >= 29]
    beside = [one for one in full if one.market is not None]
    if beside:
        heading = f"{name} Did Better Than {base.inside} in {sum(one.own > one.market for one in beside) or "None"} of {len(beside)} Years"
    else:
        heading = f"{name} Rose in {sum(one.own > 0 for one in full)} of {len(full)} Years"
    lines = {"": [(one.year, one.own) for one in full], base.name: [(one.year, one.market) for one in beside]}

    def across(name, tell):
        return [name, *(tell(sorted(line, key=lambda one: one[1])) for line in lines.values() if line)]

    def shown(one):
        return f"<b>{tone(one[1], share(one[1]))}</b> <small>{one[0]}</small>"

    rows = [across("Years It Rose", lambda line: f"{sum(move > 0 for _, move in line)} of {len(line)}"), across("Typical Year", lambda line: tone(middle := pd.Series([move for _, move in line]).median(), share(middle))),
            across("Best Year", lambda line: shown(line[-1])), across("Worst Year", lambda line: shown(line[0]))]
    note = f"Every year since {full[-1].year}{f', {full[0].year} up to {found["closes"].index[-1]:%b %-d}' if found["closes"].index[-1].year == full[0].year else ''}.{' With dividends.' if kind_of(symbol) == FUND else ' The S&amp;P 500 counts with its dividends.' if beside and paid_of(symbol) == 'SPY' else ' Dividends aren&#x27;t counted.' if beside or kind_of(symbol) == names.INDEX else ''}{own_money(symbol) if beside else ''}"
    return heading, note, table(["", name.removeprefix("The ") if len(name) <= 14 else "This Market", *([base.name] if beside else [])], rows)


def past_block(symbol, found):
    """The range of a currency in each ten years."""
    now, whole = float(found["closes"].iloc[-1]), found["closes"]
    lower = float((whole < now).mean())
    name = title(called(symbol))
    higher = lower >= .5
    share_of = often(max(lower, 1 - lower))
    near = max(lower, 1 - lower) >= .95 and symbol in MONEY
    heading = f"{name} Is Near Its {'Highest' if higher else 'Lowest'}{other_side(symbol)} since {since(whole)}" if near else f"One Dollar Bought {'Fewer' if higher else 'More'} {title(MONEY[symbol][1])} on {share_of} of Days since {since(whole)}" if per_dollar(symbol) else f"{name} Was {'Cheaper' if higher else 'More Expensive'} on {share_of} of Days since {since(whole)}"
    rows = [[one.name + (f" <small>from {whole.index[0]:%b %Y}</small>" if one is found["decades"][-1] and whole.index[0].dayofyear > 31 else ""), written(symbol, one.low), f"<b>{written(symbol, one.average)}</b>", written(symbol, one.high)] for one in found["decades"][:7]]
    return heading, f"How many {MONEY[symbol][1]} one dollar bought." if per_dollar(symbol) else "What one costs in US dollars." if symbol in MONEY else "The index in points.", table(["Years", "Lowest", "Average", "Highest"], rows)


def buys_block(symbol, found):
    """What $1,000 bought at several times, for a currency."""
    closes, some = to_now(symbol, found["closes"]), MONEY[symbol][1]
    amounts = {}
    for years in (0, 1, 5, 10, 20):
        part = closes[:closes.index[-1] - pd.DateOffset(years=years)]
        if len(part) and (closes.index[-1] - pd.DateOffset(years=years) - part.index[-1]).days <= facts.LATE:
            amounts[years] = part.index[-1], 1000 * float(part.iloc[-1]) if per_dollar(symbol) else 1000 / float(part.iloc[-1])
    last = amounts[0][1]
    rows = [[f"{'Now' if not years else '1 Year Ago' if years == 1 else f'{years} Years Ago'} <small>{day(when)}</small>", f"<b>{amount:,.0f}</b>", share(last / amount - 1) if years else ""] for years, (when, amount) in amounts.items()]
    heading = f"$1,000 Buys {last:,.0f} {title(some)}"
    if 5 in amounts:
        moved = last / amounts[5][1] - 1
        heading = f"$1,000 Buys {plain(moved)} {'More' if moved > 0 else 'Fewer'} {title(some)} Than 5 Years Ago" if abs(moved) >= .005 else f"$1,000 Buys as Many {title(some)} as 5 Years Ago"
    return heading, "At the market's rate. Banks and card companies give a little less.", table(["When", title(some), "Change to Now"], rows)


def year_block(symbol, found):
    """How far a currency goes in a year, as that is what a traveler or an investor abroad has to count with."""
    change = facts.after_years(to_now(symbol, found["closes"]), 1)
    size, low, high = float(change.abs().median()), change.idxmin(), change.idxmax()
    name = title(called(symbol))
    other = other_side(symbol)
    rows = [["A Usual Year", f"±{plain(size)}", "half moved less"], ["Largest Rise", tone(change.max(), share(change.max())), f"to {high:%b %Y}"], ["Largest Fall", tone(change.min(), share(change.min())), f"to {low:%b %Y}"], ["Past 12 Months", tone(change.iloc[-1], share(change.iloc[-1])), f"to {change.index[-1]:%b %Y}"]]
    return f"A Usual Year Moves {midway(symbol)} by {plain(size)}{other}", f"Every stretch of a year since {since(found['closes'])}. It matters for a trip, and for anybody who owns stocks priced in {MONEY[symbol][1] if symbol in MONEY and per_dollar(symbol) else 'another currency'}.", table(["", "Change", ""], rows, "words")


def level_block(symbol, found):
    name, lower = title(called(symbol)), found["lower"]
    last = float(found["closes"].iloc[-1])
    heading = f"{name} Is Higher Than on {lower:.0%} of Days since {since(found['closes'])}" if lower >= .5 else f"{name} Is Lower Than on {1 - lower:.0%} of Days since {since(found['closes'])}"
    note = f"It stands at {written(symbol, last)}. " + ("It is what the US government pays a year to borrow. When it rises, older bonds lose value and loans get dearer." if kind_of(symbol) == names.RATE else "It comes from the prices of options and says how large the swings are that traders pay to be safe from. It doesn't say which way stocks go.")
    rows = [[one.name, written(symbol, one.low), f"<b>{written(symbol, one.average)}</b>", written(symbol, one.high)] for one in found["decades"][:7]]
    return heading, note, table(["Years", "Lowest", "Average", "Highest"], rows)


NOISE = .015


PARTNERS = {"DX-Y.NYB": "The Dollar", "^TNX": "US Interest Rates", "^GSPC": "US Stocks", "GC=F": "Gold", "CL=F": "Oil"}
CHANCE = .09  # with 260 weeks and five partners, chance alone rarely gets further than this from half of them


def with_block(symbol, found):
    """In how many weeks a market went the same way as others, which is what moved it, or at least moved with it. A currency is told from its own side."""
    if kind_of(symbol) not in (names.COMMODITY, names.CRYPTO, names.CURRENCY):
        return None
    skip = {symbol, *(["DX-Y.NYB"] if symbol in MONEY else []), *(["GC=F"] if symbol == "GOLDBEES.NS" else []), *(["CL=F"] if symbol == "BZ=F" else [])}
    same = {name: facts.same_way(found["closes"], data.load_bars(other)["close"]) for other, name in PARTNERS.items() if other not in skip}
    same = {name: part for name, part in same.items() if part is not None}
    if not same:
        return None
    whom = title(called(symbol))
    best = max(same, key=lambda name: abs(same[name] - .5))
    part, inside = same[best], best.replace("The Dollar", "the Dollar")
    heading = f"{whom} Went {'the Same Way as' if part > .5 else 'against'} {inside} in {max(part, 1 - part):.0%} of Weeks" if abs(part - .5) >= CHANCE else f"{whom} Didn't Clearly Follow Any Other Market"
    strong = lambda part: f"<b>{part:.0%}</b>" if part >= .5 + CHANCE else f"{part:.0%}"
    rows = [[name, strong(part), strong(1 - part)] for name, part in sorted(same.items(), key=lambda one: -abs(one[1] - .5))]
    return heading, f"Whether both rose or both fell in the same week, over five years{f', with the dollar counted in {MONEY[symbol][1]}' if per_dollar(symbol) else ''}. Chance alone gives about 50%, and going together doesn't show which one moves the other.", table(["Beside", "Moved Together", "Moved Apart"], rows)


def movers_block(symbol):
    """The large US companies that usually do better or worse than the market when this market makes a big move, from what_moves.py, or None."""
    loaded, event = moves.load(), EVENTS.get(symbol)
    if not loaded or not event:
        return None
    ways = [(way, f"{event}_{way}") for way in ("up", "down") if f"{event}_{way}" in loaded["events"]]
    if not ways:
        return None
    order, companies = list(loaded["events"]), data.scan_table()["company"]
    way, key = ways[0]
    about, number, event = loaded["events"][key], order.index(key), moves.place().events[key]
    sides = {}
    for side in ("up", "down"):
        found = [(ticker, (loaded["stocks"].get(ticker) or [None] * (number + 1))[number]) for ticker in about["lists"].get(side, {}).get("tickers", [])]
        sides[side] = [(research.link(ticker, companies.get(ticker, ticker)), values) for ticker, values in sorted(found, key=lambda one: -abs((one[1] or [0])[0])) if values][:SHOWN]
    sides = {side: rows if rows and abs(rows[0][1][0]) >= NOISE else [] for side, rows in sides.items()}  # less than this is lost in what stocks do every day
    if not sides["up"]:
        return None
    note = (f"What large companies did against the {moves.place().index} on the {about['days']} days in five years on which {html.escape(event.what)}. "
            f"We chose them by the first four years. In the fifth, {'they beat it' if not sides['down'] else 'those on the left beat it'} on {about['lists']['up']['held']:.0%} of such days" + (f", and those on the right fell behind on {about['lists']['down']['held']:.0%}." if sides["down"] else "."))
    if sides["down"]:
        rows = [[better[0], tone(better[1][0], share(better[1][0])), worse[0], tone(worse[1][0], share(worse[1][0]))] for better, worse in zip(sides["up"], sides["down"])]
        body = table(["Usually Better", "", "Usually Worse", ""], rows, "pairs")
    else:
        body = table(["Usually Better", "On Average", "Days They Beat It"], [[name, tone(values[0], share(values[0])), f"{values[1]:.0%}"] for name, values in sides["up"]])
    more = f'<p class="tl-note"><a href="markets?{urlencode({'view': moves.VIEW})}" target="_self">More of what usually moves with what</a></p>'
    return f"Stocks That Did Better Than the Market When {event.label.replace('Jumps', 'Jumped').replace('Falls', 'Fell')}", note, body + more


def funds_block(symbol, asked=None):
    """The funds of a market with what they cost. asked is the one whose page this is."""
    found = funds_of(symbol)
    if not found:
        return None
    sizes = data.load("fund_list", countries.US).set_index("ticker")["assets"]
    rows = [[f'<a href="funds?fund={ticker}" target="_self">{html.escape(name)}</a> <small>{ticker}</small>', f"{fee:.2%}", f"${fee * 10_000:,.0f}", f"${sizes[ticker] / 1e9:,.0f}B" if pd.notna(sizes.get(ticker)) else ""] for ticker, name, fee in sorted(found, key=lambda one: one[2])]
    name = called(symbol)
    heading = {"^TYX": "A Fund of Long US Government Bonds", "^IRX": "A Fund of US Government Loans of up to 3 Months"}.get(symbol) or f"{'A Fund' if len(found) == 1 else 'Funds'} That {'Follow' if kind_of(symbol) == names.INDEX else 'Hold'}{'s' if len(found) == 1 else ''} {title(name) if not name.startswith('the ') else 'the ' + title(name[4:])}"
    if symbol not in ("^TYX", "^IRX") and len(found) <= 4:  # by name, as there are more funds than those that we have
        each = [f"{ticker} {fee:.2%}" for ticker, _, fee in sorted(found, key=lambda one: one[2])]
        kept = {names.INDEX: "Follow"}.get(kind_of(symbol), "Hold")
        heading = f"{'Funds' if len(found) > 1 else 'A Fund'} That {kept}{'' if len(found) > 1 else 's'} {title(name) if not name.startswith('the ') else 'the ' + title(name[4:])}: {each[0].replace(' ', ' Takes ')} a Year{f', {chr(44).join(each[1:-1])}' if each[1:-1] else ''}{f' and {each[-1]}' if len(each) > 1 else ''}".replace(",", ", ").replace(",  ", ", ")
    return heading, f"What {'each' if len(found) > 1 else 'it'} takes a year, and how large it is. Press a name for its returns. We only list funds that we have figures for, and this isn't a recommendation.", table(["Fund", "Yearly Cost", "On $10,000", "Fund Size"], rows)


# ---------------------------------------------------------------- the page

def draw_style(c):
    tool_look.draw_styles(c)
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    st.html(f"""<style>
    [data-testid="stMain"]:has(.mp-head) {{background: {c["page"]};}}
    .st-key-back_link [data-testid="stPageLink"] a {{padding-left: 0 !important;}}
    .mp-head {{display: flex; justify-content: space-between; align-items: flex-end; gap: .8rem 3rem; flex-wrap: wrap;}} .mp-head > :first-child {{flex: 1 1 24rem; min-width: 0;}}
    .mp-head p {{margin: 0;}} .mp-head > div > p:first-child {{font-size: var(--small); color: {c["muted"]};}} .mp-head .page-title {{margin: 0 0 .2rem;}} .mp-head .page-lead {{max-width: 44em; line-height: 1.45; text-wrap: pretty;}}
    .mp-price {{text-align: right; font-variant-numeric: tabular-nums;}} .mp-price b {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; margin-right: 10px;}}
    .mp-price span {{display: inline-block; padding: 1px 10px; border-radius: 8px; font-size: var(--block-title); font-weight: 600; line-height: 1.5; vertical-align: 4px; color: {c["on_tag"]}; background: {c["tag_flat"]};}} .mp-price span.up {{background: {c["tag_up"]};}} .mp-price span.down {{background: {c["tag_down"]};}}
    .mp-price i {{font-style: normal; font-size: var(--block-title); margin: 0 10px 0 -4px;}} .mp-price em {{font-style: normal; font-size: var(--small); color: {c["muted"]}; margin-left: 8px; white-space: nowrap;}}
    .mp-price small {{display: block; font-size: var(--small); color: {c["muted"]};}}
    .mp-strip {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .6rem 1.2rem; margin: 0 !important; padding: 0 0 .2rem !important;}} .mp-strip dt {{font-size: var(--small); font-weight: 400; color: {c["muted"]};}}
    .mp-strip dd i {{font-style: normal; font-weight: 400; font-size: var(--small); color: {c["muted"]};}} .mp-more .mp-table {{width: 100%;}} .mp-strip .both {{white-space: nowrap;}} .mp-strip u {{display: block; position: relative; height: 4px; margin: 8px 0 0; max-width: 150px; border-radius: 2px; background: {c["line"]}; text-decoration: none;}} .mp-strip u::after {{content: ""; position: absolute; left: var(--at); top: -3px; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: {c["ink"]};}}
    .mp-strip dd {{margin: 0 !important; font-size: var(--block-title); font-weight: 600; line-height: 1.35; font-variant-numeric: tabular-nums;}} .mp-strip small {{display: block; font-size: var(--small); font-weight: 400; color: {c["muted"]};}}
    .up {{color: {c["up"]};}} .down {{color: {down};}}
    .mp-table {{width: 100%; border-collapse: collapse; margin: .3rem 0 0; font-size: var(--table); font-variant-numeric: tabular-nums;}} .mp-table :is(th, td) {{border: 0; text-align: right; padding: .55rem 0 .55rem .7rem;}} .mp-table tbody td {{border-top: 1px solid {c["line"]};}}
    .mp-table th {{font-size: var(--small); font-weight: 400; color: {c["muted"]}; vertical-align: bottom; line-height: 1.25;}} .mp-table :is(th, td):first-child {{text-align: left; padding-left: 0;}} .mp-table b {{font-weight: 600;}} .mp-table small {{color: {c["muted"]}; font-size: var(--small);}}
    .mp-table a {{color: {c["ink"]}; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: {c["edge"]};}} .mp-table a:hover {{text-decoration-color: currentColor;}}
    .mp-says {{margin: .4rem 0 .2rem !important; padding: 0 !important; font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.025em; text-wrap: balance;}} .mp-table.falls td:nth-child(2) {{width: 34%;}} .mp-table i {{display: block; height: 8px; border-radius: 4px; width: var(--w); background: {down};}}
    .mp-table.words :is(th, td):last-child {{text-align: left; color: {c["muted"]}; font-size: var(--small);}} .mp-table.pairs :is(th, td):nth-child(3) {{text-align: left; padding-left: 2.6rem;}} .mp-table.pairs :is(th, td):nth-child(2) {{width: 14%;}} .mp-table.pairs :is(th, td):first-child {{width: 36%;}}
    [class*="st-key-market_blocks"] [data-testid="stColumn"] {{display: flex;}} [class*="st-key-market_blocks"] .block-note {{max-width: none; text-wrap: pretty;}} [class*="st-key-market_blocks"] .block-title {{text-wrap: balance;}}
    .mp-more {{margin: -.7rem 0;}} .mp-more details + details {{border-top: 1px solid {c["line"]};}} .mp-more summary {{display: flex; justify-content: space-between; align-items: center; gap: 1rem; min-height: 56px; padding: .4rem 0; cursor: pointer; list-style: none;}} .mp-more summary::-webkit-details-marker {{display: none;}}
    .mp-more summary::after {{content: "+"; font-size: var(--number); font-weight: 400; line-height: 1;}} .mp-more details[open] summary::after {{content: "\u2212";}} .mp-more summary:hover h2 {{text-decoration: underline; text-underline-offset: 3px;}}
    .mp-more h2 {{margin: 0 !important; padding: 0 !important; font-size: var(--text); font-weight: 600; line-height: 1.35; letter-spacing: 0;}} .mp-more details > div {{padding: 0 0 1rem;}} .mp-more details > div > p:first-child {{margin: 0 0 .4rem; color: {c["muted"]}; line-height: 1.5; text-wrap: pretty;}}
    .mp-list {{list-style: none; margin: 0 !important; padding: 0 !important; columns: 3; column-gap: 2.4rem; font-size: var(--text); font-variant-numeric: tabular-nums;}}
    .mp-list li {{margin: 0 !important; break-inside: avoid;}} .mp-list a {{display: grid; grid-template-columns: 1fr auto 4.4rem; gap: .8rem; align-items: center; min-height: 44px; border-bottom: 1px solid {c["line"]}; color: {c["ink"]}; text-decoration: none; line-height: 1.25;}} .mp-list a:hover b {{text-decoration: underline; text-underline-offset: 3px;}}
    .mp-list b {{font-weight: 500;}} .mp-list span {{text-align: right;}}
    @media (max-width: 1100px) {{.mp-list {{columns: 2;}}}}
    @media (max-width: 640px) {{
      .mp-list {{columns: 1;}} .mp-price {{text-align: left;}} .mp-price em[data-since^="for"] {{display: block; margin-left: 0;}} .mp-strip {{grid-template-columns: 1fr 1fr;}} .mp-strip .both {{font-size: var(--text);}} .mp-head > :first-child {{flex-basis: 100%;}} .mp-head .mp-wide, .mp-head > div > p:first-child:not(:only-child):not(.page-lead) {{display: none;}} .mp-head {{gap: .4rem;}}
      .mp-table.falls :is(th, td):nth-child(2) {{display: none;}} .mp-table :is(th, td) {{padding-left: .4rem;}} .mp-table.pairs :is(th, td):nth-child(3) {{padding-left: .8rem;}} .mp-table.pairs :is(th, td):nth-child(n) {{width: auto;}} .mp-table td small {{display: block;}}
    }}
    </style>""")


def says(symbol, found):
    """The sentence above a chart without a story: an interest rate, a fear gauge, or a market with less than five years of prices."""
    closes, name = found["closes"], first(called(symbol))
    last = float(closes.iloc[-1])
    if is_level(symbol):
        lower = found["lower10"]
        return f"{name} stands at {written(symbol, last)}, {'higher' if lower >= .5 else 'lower'} than on {max(lower, 1 - lower):.0%} of days in ten years."
    ago = facts.after_years(closes, 1)
    return f"{name} {'rose' if ago.iloc[-1] > 0 else 'fell'} {plain(ago.iloc[-1])} in a year." if len(ago) else f"{name} stands at {written(symbol, last)}."


def draw_chart(symbol, colors, strip):
    story, dark = story_of(symbol), site_chart._dark(colors)
    if story is None:
        st.html(strip)
        st.html(f'<h2 class="mp-says">{html.escape(says(symbol, facts_of(symbol)))}</h2>')
        return site_chart.stock(symbol, colors, "market_chart", height=380, store="stock", start={"indicators": [], "range": "5Y"}, grow=True)
    story_view.draw_style(colors, dark)
    with st.container(key="story_box"):
        story_view.draw_market(story, strip=strip)
        with st.container(key="chart_alone"):  # out of sight, for its tools
            site_chart.stock(symbol, colors, "market_chart", height=380, store="stock", start={"indicators": []}, grow=True)
    story_view.draw_script()


def answers(symbol, found):
    """Everything below the chart as (key, title, note, HTML), in the order in which people ask."""
    out = []
    if is_level(symbol):
        out.append(("level", *level_block(symbol, found)))
    elif symbol.endswith("=X"):
        out.append(("buys", *buys_block(symbol, found)))
        if len(facts.after_years(found["closes"], 1)):
            out.append(("year", *year_block(symbol, found)))
    else:
        if found["falls"]:
            out.append(("falls", *falls_block(symbol, found)))
        if found["held"]:
            out.append(("held", *held_block(symbol, found)))
    if found["beside"] and not symbol.endswith("=X"):
        out.append(("beside", *beside_block(symbol, found)))
    if together := with_block(symbol, found):
        out.append(("with", *together))
    if len(found["years"]) >= 3:
        out.append(("years", *years_block(symbol, found)))
    if kind_of(symbol) in (names.COMMODITY, names.CRYPTO):  # how far it falls and what it goes with come before what buyers got
        place = {"falls": 0, "held": 1, "beside": 2, "with": 3}
        out.sort(key=lambda part: place.get(part[0], 3))
    if symbol.endswith("=X"):
        out.append(("past", *past_block(symbol, found)))
    out += [(key, *block) for key, block in (("movers", movers_block(symbol)), ("funds", funds_block(symbol))) if block]
    return out


def fund_answers(ticker, base, whole):
    """What the page of a fund has of the parts above, with dividends counted. base is the fund it is held against, and whole adds how it did beside US stocks."""
    found = _facts(ticker, False, False, False, "SPY", data.bars_version())
    if not found or len(found["held"]) < 2:
        return []
    out = [("falls", *falls_block(ticker, found))] if found["falls"] else []
    out.append(("held", *held_block(ticker, found)))
    if whole and found["beside"]:
        out += [("beside", *beside_block(ticker, found)), ("years", *years_block(ticker, found))]
    return out


def fund_story(ticker, base, other, others):
    """The five years of $10,000 in a fund beside its market, both with dividends, as the closes in our files have those in them. None for a young one."""
    bars, market = data.load_bars(ticker)[["open", "high", "low", "close"]].dropna(), data.load_bars(base)
    begin = bars.index[-1] - pd.DateOffset(years=5)
    if not len(market) or bars.index[0] > begin:
        return None
    cards = data.market_story_days(ticker)
    if kind_holds(ticker) in METALS:
        cards = [{**card, "text": about_dollar(card["text"], first(called(kind_holds(ticker))))} for card in cards]
    start = float(bars["close"][begin:].iloc[0])
    beside = (bars["close"] / market["close"]).dropna()[begin:]
    twin = ticker != base and len(beside) > 1000 and float((beside / beside.iloc[0] - 1).abs().max()) < TWIN  # one line would lie on the other
    alone, plain_price = ticker == base or twin, kind_holds(ticker) is not None  # one that pays nothing out needs no other count than its price
    story = facts.story(ticker, ticker, ticker, "One share cost" if plain_price else "It was worth", bars if plain_price else bars / start * 10_000, market, cards, bool(cards), "$", 2 if plain_price else 0, "", alone, f"$10,000 put into it five years ago is ${float(bars['close'].iloc[-1]) / start * 10_000:,.0f} now, with dividends.", other, others, "with dividends" if plain_price else "both with dividends")
    own, its = story["change"], story["marketChange"]
    if twin:
        story["head"] = f"{ticker} did what {others} did: it {story_chart._went(own)} in five years."
    elif not alone:
        story["head"] = f"{ticker} {story_chart._went(own)} in five years, and {others} {story_chart._went(its)}." + story["way"]
    story["metal"] = kind_holds(ticker) in ("GC=F", "SI=F")
    return {**story, "twin": twin, "note": gold_words(ticker)} if plain_price else {**story, "became": True, "twin": twin, "note": "The chart shows what $10,000 became, not the price of a share." + (" The S&P 500 is here as the fund SPY had it, after its cost." if base == "SPY" and ticker != base else "")}


def gold_words(ticker):
    """Why a fund and what it holds didn't do the same."""
    own = story_of(kind_holds(ticker))
    name = first(called(kind_holds(ticker)))
    return f"{name} itself {story_chart._went(own['change'])}. It has no yearly fee, and our price of it is that of futures, which close at another hour." if own else f"The chart shows the price of one share. {ticker} pays no dividends."


TWIN = .02  # how far the growth of a fund and its market may be apart to count as the same


def kind_holds(ticker):
    """The market whose price a fund has because it keeps the thing itself, such as gold, or None."""
    return OF_FUND.get(ticker)


def found_fall(bars):
    """The deepest fall of the five years, as in the sentences below the chart."""
    begin = bars.index[-1] - pd.DateOffset(years=5)
    return story_chart._deepest(bars["close"][begin:], bars.index[bars.index >= begin][0])[0]


def fund_figures(ticker):
    """What a fund returned up to its newest day, with dividends, under the names that the list of funds has. The list itself counts from month-end to month-end."""
    bars = data.load_bars(ticker)
    closes = bars["close"].dropna()
    grown = {years: facts.after_years(closes, years) for years in (1, 5, 10)}
    return {**{f"return{years}y": float((1 + line.iloc[-1]) ** (1 / years) - 1) if len(line) else float("nan") for years, line in grown.items()}, "worstFall": found_fall(bars)}


def fund_price(ticker, daily=False):
    """The price of one share of a fund with the change of its last day, for the top of its page."""
    now, closes = None if daily else price_now(ticker), data.load_bars(ticker)["close"].dropna()
    if now:
        price, change, detail = now
    elif len(closes) > 1:
        price, change, detail = float(closes.iloc[-1]), float(closes.iloc[-1] / closes.iloc[-2] - 1), f"{'Set once a day, this one on' if daily else 'Price at the close of'} {day(closes.index[-1])}."
    else:
        return ""
    return f'<div class="mp-price"><b{live.price(ticker) if now else ""}>${price:,.2f}</b><span class="{"up" if change > 0 else "down" if change < 0 else "flat"}"{live.move(ticker) if now else ""}>{research.percent(change, 2)}</span><em data-since>{since_when(closes, price, change)}</em><small{live.when(ticker) if now else ""}>{html.escape(detail)}</small></div>'


def draw_answers(parts, name="", wide=2):
    """The first ones open beside each other. Of the others each title is the answer already, so they stand as lines that open to what it was counted from."""
    first, more = parts[:wide], parts[wide:]
    with st.container(key=f"market_blocks{name}"):
        for (key, title, note, body), place in zip(first, st.columns(2) if len(first) > 1 else [st.container()] * len(first)):
            with place, blocks.block(key, title, note, fill=len(first) > 1):
                st.html(body)
        if more:
            with blocks.block(f"more{name}"):
                st.html('<div class="mp-more">' + "".join(f'<details name="more{name}"><summary><h2>{html.escape(html.unescape(title))}</h2></summary><div><p>{html.escape(html.unescape(note))}</p>{body}</div></details>' for _, title, note, body in more) + "</div>")


def draw_one(symbol, colors):
    found = facts_of(symbol)
    with st.container(key="back_link"):
        data.link_to("One Market", "All Markets", ":material/arrow_back:")
    if found is None:
        tool_look.head(names.name(symbol), "There are no prices for it yet.")
        return
    st.html(head_html(symbol, found))
    with blocks.block("story"):
        draw_chart(symbol, colors, strip_html(symbol, found))
    draw_answers(answers(symbol, found))
    closes = found["closes"]
    st.html(f'<p class="tl-note">Counted by BullArrow from daily closing prices from {day(closes.index[0])} to {day(closes.index[-1])}, from Yahoo Finance.{' A day of a coin ends at midnight UTC, which is the evening before in the US.' if kind_of(symbol) == names.CRYPTO else ' Single prices that are plainly wrong are left out.' if symbol.endswith('=X') else ''} {f' {base_of(symbol).inside[0].upper() + base_of(symbol).inside[1:]} is counted {"without dividends" if paid_of(symbol) == base_of(symbol).symbol else "with dividends, as the fund SPY had them, except in its hard falls"}.' if not is_level(symbol) and kind_of(symbol) != names.CURRENCY and symbol != STOCKS else ''}{" The newest day may not be over yet." if kind_of(symbol) in (names.CRYPTO, names.CURRENCY) else ""}{" The price is that of the nearest futures contract. What dealers ask for the metal today can differ a little." if symbol in METALS else ""} The past doesn\'t say what comes next.</p>')


def draw_list(colors):
    tool_look.head("All Markets", "Coins, commodities, currencies, stock indexes and interest rates. Press one to see how far it fell, what buyers got and what it did when stocks fell.")
    found, code = names.kinds(country_choice.current()), names.slugs(country_choice.current())
    for kind, title in TITLES.items():
        rows = []
        for symbol in (symbol for symbol, its in found.items() if its == kind):
            closes = data.load_bars(symbol)["close"].dropna()
            if len(closes) < 30:
                continue
            row = price_now(symbol)
            price, change = row[:2] if row else (float(closes.iloc[-1]), float(closes.iloc[-1] / closes.iloc[-2] - 1))
            rate = kind == names.RATE
            moved = f"{price - price / (1 + change):+.2f}".replace("-", "−") if rate else research.percent(change, 2)
            way = "" if rate or symbol in LEVELS else ' class="up"' if change > 0 else ' class="down"' if change < 0 else ' class="flat"'
            rows.append(f'<li{live.last(symbol, float(closes.iloc[-1]), day(closes.index[-1], False))}><a href="market?{PARAM}={code[symbol]}" target="_self"><b>{html.escape(names.name(symbol).replace(" for One US Dollar", " per Dollar").replace(" in US Dollars", " in Dollars"))}</b><span{"" if rate else live.price(symbol)}>{written(symbol, price)}</span><span{way}{"" if rate else live.move(symbol)}>{moved}</span></a></li>')
        if rows:
            with blocks.block(f"list_{kind}", title):
                st.html(f'<ul class="mp-list">{"".join(rows)}</ul>')


def draw_page(colors):
    draw_style(colors)
    asked = st.query_params.get(PARAM, "")
    symbol = symbol_of(asked) if asked else None
    if symbol:
        draw_one(symbol, colors)
        return
    if asked:
        st.info(f"There is no page for {asked} here. Pick a market below.")
    draw_list(colors)
