"""What the Market Dashboard lists: every market by group, with a plain name and a few plain words about it.

GROUPS are on the first view and on Home. MORE holds the longer lists behind the other views, by the same rules, INDIAN those of
India, and FOUND what has a chart and is in no list, so that only the search leads there.

Only a list, so the job that collects prices, the charts and the pages can share it. A fund stands in for a
market when the market itself has no single price: XLE is a fund that holds the large energy companies.
"""

from typing import NamedTuple


class Market(NamedTuple):
    symbol: str  # at Yahoo Finance
    name: str
    about: str
    icon: str  # a Material symbol, or "flag:" and a country code for a file in flags/
    kind: str = "dollars"  # how the price is written: dollars, cents, number, rate or yield


class Group(NamedTuple):
    title: str
    about: str
    markets: tuple
    funds: bool = False  # measured with funds


GROUPS = {
    "us": Group("US Stock Market", "Many companies added up into one number.", (
        Market("^GSPC", "S&P 500", "500 of the biggest US companies", "groups", "number"),
        Market("^DJI", "Dow 30", "30 famous US companies", "star", "number"),
        Market("^IXIC", "Nasdaq", "Every company listed there", "computer", "number"),
        Market("^NDX", "Nasdaq 100", "100 big ones, mostly tech", "memory", "number"),
        Market("^RUT", "Small Companies", "About 2,000 smaller ones", "storefront", "number"),
        Market("^VIX", "Fear Gauge (VIX)", "Up when people worry", "speed", "number"),
    )),
    "sectors": Group("Sectors", "The kinds of companies that went up or down.", (
        Market("XLK", "Technology", "Computers, chips and software", "computer"),
        Market("XLF", "Financials", "Banks, cards and insurance", "account_balance"),
        Market("XLV", "Health Care", "Medicine and hospitals", "medical_services"),
        Market("XLE", "Energy", "Oil and gas", "local_gas_station"),
        Market("XLI", "Industrials", "Planes, trains and machines", "factory"),
        Market("XLY", "Consumer Discretionary", "Things people like to have", "shopping_bag"),
        Market("XLP", "Consumer Staples", "Food, soap and other basics", "shopping_cart"),
        Market("XLU", "Utilities", "Electricity, gas and water", "bolt"),
        Market("XLC", "Communication", "Social media and phones", "smartphone"),
        Market("XLB", "Materials", "Metals, chemicals and packaging", "layers"),
        Market("XLRE", "Real Estate", "Offices, shops, warehouses", "apartment"),
    ), True),
    "bonds": Group("Bonds", "A bond is a loan that pays interest.", (
        Market("GOVT", "US Government", "Loans to the US government", "account_balance"),
        Market("TIP", "Inflation-protected", "Grows with prices", "shield"),
        Market("MUB", "Cities and States", "Loans to US cities and states", "location_city"),
        Market("LQD", "Strong Companies", "Likely to pay back", "verified"),
        Market("HYG", "Riskier Companies", "More can go wrong", "warning"),
        Market("CWB", "Convertible", "Can turn into shares", "sync_alt"),
    ), True),
    "world": Group("Around the World", "Stock markets in other countries.", (
        Market("EFA", "Rich Countries", "Europe, Japan and more", "public"),
        Market("EEM", "Growing Countries", "China, India and more", "trending_up"),
        Market("EWQ", "France", "", "flag:fr"), Market("EWG", "Germany", "", "flag:de"),
        Market("EWU", "United Kingdom", "", "flag:gb"), Market("EWA", "Australia", "", "flag:au"),
        Market("EWJ", "Japan", "", "flag:jp"), Market("MCHI", "China", "", "flag:cn"),
        Market("INDA", "India", "", "flag:in"), Market("EWY", "South Korea", "", "flag:kr"),
        Market("EWZ", "Brazil", "", "flag:br"), Market("EWW", "Mexico", "", "flag:mx"),
        Market("EZA", "South Africa", "", "flag:za"),
    ), True),
    "currencies": Group("Currencies", "What the money of other countries is worth.", (
        Market("EURUSD=X", "Euro", "Dollars for 1 euro", "euro", "rate"),
        Market("GBPUSD=X", "British Pound", "Dollars for 1 pound", "currency_pound", "rate"),
        Market("JPY=X", "Japanese Yen", "Yen for 1 dollar", "currency_yen", "rate"),
        Market("BTC-USD", "Bitcoin", "Dollars for 1 bitcoin", "currency_bitcoin"),
    )),
    "commodities": Group("Gold, Oil and Gas", "What metals and fuels cost.", (
        Market("GC=F", "Gold", "Dollars for one ounce", "diamond"),
        Market("CL=F", "US Oil", "Dollars for one barrel", "oil_barrel"),
        Market("BZ=F", "World Oil (Brent)", "Dollars for one barrel", "oil_barrel"),
        Market("NG=F", "Natural Gas", "For heating and electricity", "local_fire_department"),
    )),
    "yields": Group("US Interest Rates", "What the US government pays each year to borrow.", (
        Market("^IRX", "3 Months", "", "calendar_month", "yield"),
        Market("^FVX", "5 Years", "", "calendar_month", "yield"),
        Market("^TNX", "10 Years", "", "calendar_month", "yield"),
        Market("^TYX", "30 Years", "", "calendar_month", "yield"),
    )),
    "styles": Group("Company Size and Style", "Did big or small companies do better? Value means cheaper stocks, growth means faster-growing ones.", (
        Market("IVE", "Large Value", "", ""), Market("IVV", "Large", "", ""), Market("IVW", "Large Growth", "", ""),
        Market("IJJ", "Medium Value", "", ""), Market("IJH", "Medium", "", ""), Market("IJK", "Medium Growth", "", ""),
        Market("IJS", "Small Value", "", ""), Market("IJR", "Small", "", ""), Market("IJT", "Small Growth", "", ""),
    ), True),
}


def _countries(*rows, kind="dollars"):
    return tuple(Market(symbol, name, about, f"flag:{flag}", kind) for symbol, name, about, flag in rows)


MORE = {
    "wi_americas": Group("Indexes of the Americas", "", _countries(
        ("^GSPC", "United States", "S&P 500", "us"), ("^IXIC", "US Technology", "Nasdaq Composite", "us"), ("^GSPTSE", "Canada", "S&P/TSX", "ca"),
        ("^BVSP", "Brazil", "Ibovespa", "br"), ("^MXX", "Mexico", "S&P/BMV IPC", "mx"), kind="number")),
    "wi_europe": Group("Indexes of Europe", "", _countries(
        ("^STOXX50E", "Eurozone", "Euro Stoxx 50", "eu"), ("^FTSE", "United Kingdom", "FTSE 100", "gb"), ("^GDAXI", "Germany", "DAX", "de"),
        ("^FCHI", "France", "CAC 40", "fr"), ("FTSEMIB.MI", "Italy", "FTSE MIB", "it"), ("^IBEX", "Spain", "IBEX 35", "es"),
        ("^AEX", "Netherlands", "AEX", "nl"), ("^SSMI", "Switzerland", "SMI", "ch"), ("^OMX", "Sweden", "OMX Stockholm 30", "se"),
        ("^BFX", "Belgium", "BEL 20", "be"), ("^ATX", "Austria", "ATX", "at"), ("XU100.IS", "Turkey", "BIST 100", "tr"), kind="number")),
    "wi_asia": Group("Indexes of Asia and the Pacific", "", _countries(
        ("^N225", "Japan", "Nikkei 225", "jp"), ("^NSEI", "India", "Nifty 50", "in"), ("^BSESN", "India, Mumbai", "Sensex", "in"),
        ("000001.SS", "China", "Shanghai Composite", "cn"), ("^HSI", "Hong Kong", "Hang Seng", "hk"), ("^KS11", "South Korea", "KOSPI", "kr"),
        ("^TWII", "Taiwan", "TAIEX", "tw"), ("^AXJO", "Australia", "S&P/ASX 200", "au"), ("^NZ50", "New Zealand", "S&P/NZX 50", "nz"),
        ("^STI", "Singapore", "Straits Times", "sg"), ("^JKSE", "Indonesia", "IDX Composite", "id"), ("^KLSE", "Malaysia", "KLCI", "my"), kind="number")),
    "wi_africa": Group("Indexes of the Middle East and Africa", "", _countries(
        ("^TA125.TA", "Israel", "TA-125", "il"), ("^J203.JO", "South Africa", "JSE All Share", "za"), kind="number")),
    "ct_americas": Group("Americas", "", _countries(
        ("SPY", "United States", "", "us"), ("EWC", "Canada", "", "ca"), ("EWZ", "Brazil", "", "br"), ("EWW", "Mexico", "", "mx"), ("ARGT", "Argentina", "", "ar"),
        ("ECH", "Chile", "", "cl"), ("EPU", "Peru", "", "pe")), True),
    "ct_europe": Group("Europe", "", _countries(
        ("EWU", "United Kingdom", "", "gb"), ("EWG", "Germany", "", "de"), ("EWQ", "France", "", "fr"), ("EWI", "Italy", "", "it"), ("EWP", "Spain", "", "es"),
        ("EWN", "Netherlands", "", "nl"), ("EWL", "Switzerland", "", "ch"), ("EWD", "Sweden", "", "se"), ("NORW", "Norway", "", "no"), ("EDEN", "Denmark", "", "dk"),
        ("EPOL", "Poland", "", "pl"), ("GREK", "Greece", "", "gr"), ("TUR", "Turkey", "", "tr")), True),
    "ct_asia": Group("Asia and Pacific", "", _countries(
        ("EWJ", "Japan", "", "jp"), ("INDA", "India", "", "in"), ("MCHI", "China", "", "cn"), ("EWH", "Hong Kong", "", "hk"), ("EWY", "South Korea", "", "kr"),
        ("EWT", "Taiwan", "", "tw"), ("EWA", "Australia", "", "au"), ("ENZL", "New Zealand", "", "nz"), ("EWS", "Singapore", "", "sg"), ("EIDO", "Indonesia", "", "id"),
        ("EWM", "Malaysia", "", "my"), ("THD", "Thailand", "", "th"), ("EPHE", "Philippines", "", "ph"), ("VNM", "Vietnam", "", "vn")), True),
    "ct_africa": Group("Middle East and Africa", "", _countries(
        ("EIS", "Israel", "", "il"), ("KSA", "Saudi Arabia", "", "sa"), ("EZA", "South Africa", "", "za")), True),
    "fx_dollars": Group("Dollars for One", "", (
        Market("EURUSD=X", "Euro", "", "flag:eu", "rate"), Market("GBPUSD=X", "British Pound", "", "flag:gb", "rate"),
        Market("AUDUSD=X", "Australian Dollar", "", "flag:au", "rate"), Market("NZDUSD=X", "New Zealand Dollar", "", "flag:nz", "rate"))),
    "fx_per_dollar": Group("One Dollar Buys", "", _countries(
        ("INR=X", "Indian Rupee", "", "in"), ("JPY=X", "Japanese Yen", "", "jp"), ("CNY=X", "Chinese Yuan", "", "cn"), ("CAD=X", "Canadian Dollar", "", "ca"),
        ("CHF=X", "Swiss Franc", "", "ch"), ("KRW=X", "South Korean Won", "", "kr"), ("MXN=X", "Mexican Peso", "", "mx"), ("BRL=X", "Brazilian Real", "", "br"),
        ("SGD=X", "Singapore Dollar", "", "sg"), ("SEK=X", "Swedish Krona", "", "se"), ("TRY=X", "Turkish Lira", "", "tr"), ("ZAR=X", "South African Rand", "", "za"), kind="rate")),
    "fx_other": Group("Dollar Index and Crypto", "", (
        Market("DX-Y.NYB", "US Dollar Index", "Against six currencies", "attach_money", "number"),
        Market("BTC-USD", "Bitcoin", "Dollars for 1 bitcoin", "currency_bitcoin"), Market("ETH-USD", "Ethereum", "Dollars for 1 ether", "token"))),
    "cm_energy": Group("Energy", "", (
        Market("CL=F", "US Oil", "One barrel", "oil_barrel"), Market("BZ=F", "World Oil (Brent)", "One barrel", "oil_barrel"),
        Market("NG=F", "Natural Gas", "One million BTU", "local_fire_department"), Market("RB=F", "Gasoline", "One gallon", "local_gas_station"),
        Market("HO=F", "Heating Oil", "One gallon", "mode_heat"))),
    "cm_metals": Group("Metals", "", (
        Market("GC=F", "Gold", "One ounce", "diamond"), Market("SI=F", "Silver", "One ounce", "diamond"), Market("PL=F", "Platinum", "One ounce", "diamond"),
        Market("PA=F", "Palladium", "One ounce", "diamond"), Market("HG=F", "Copper", "One pound", "cable"), Market("ALI=F", "Aluminum", "One ton", "layers"))),
    "cm_farm": Group("Farming", "", (
        Market("ZC=F", "Corn", "One bushel", "grass", "cents"), Market("ZW=F", "Wheat", "One bushel", "bakery_dining", "cents"),
        Market("ZS=F", "Soybeans", "One bushel", "eco", "cents"), Market("KC=F", "Coffee", "One pound", "coffee", "cents"),
        Market("SB=F", "Sugar", "One pound", "icecream", "cents"),
        Market("CT=F", "Cotton", "One pound", "checkroom", "cents"), Market("OJ=F", "Orange Juice", "One pound", "nutrition", "cents"),
        Market("LE=F", "Cattle", "One pound", "lunch_dining", "cents"), Market("HE=F", "Hogs", "One pound", "savings", "cents"))),
    "cb_grade": Group("By How Safe", "", (
        Market("QLTA", "Safest Companies", "Rated AAA to A", "verified"), Market("LQD", "Strong Companies", "Rated BBB or better", "verified"),
        Market("LQDB", "Just Strong Enough", "Rated BBB", "thumb_up"), Market("ANGL", "Fallen Angels", "Used to be strong", "trending_down"),
        Market("HYG", "Riskier Companies", "Rated BB or lower", "warning"), Market("BKLN", "Risky Bank Loans", "The rate moves with the Fed's", "account_balance"),
        Market("EMB", "Growing Countries", "Governments, in dollars", "public"), Market("CWB", "Convertible", "Can turn into shares", "sync_alt"),
        Market("PFF", "Preferred Shares", "Between a bond and a share", "star")), True),
    "cb_length": Group("By How Long", "", (
        Market("VCSH", "Short Loans", "1 to 5 years", "hourglass_top"), Market("VCIT", "Medium Loans", "5 to 10 years", "hourglass_bottom"),
        Market("VCLT", "Long Loans", "10 years or more", "hourglass_full"), Market("SHYG", "Short and Risky", "Up to 5 years", "warning"),
        Market("FLOT", "Changing Rate", "Up to 5 years", "waves")), True),
    "gb_length": Group("US Government", "", (
        Market("BIL", "Up to 3 Months", "", "hourglass_top"), Market("SHY", "1 to 3 Years", "", "hourglass_top"), Market("IEI", "3 to 7 Years", "", "hourglass_bottom"),
        Market("IEF", "7 to 10 Years", "", "hourglass_bottom"), Market("TLT", "20 Years or More", "", "hourglass_full"),
        Market("TIP", "Inflation-protected", "Grows with prices", "shield")), True),
    "factors": Group("Kinds of Stocks", "", (
        Market("SPY", "The Whole Market", "S&P 500", "groups"), Market("MTUM", "Recent Winners", "Momentum", "rocket_launch"),
        Market("QUAL", "Strong Businesses", "Quality", "workspace_premium"), Market("VLUE", "Cheap Stocks", "Value", "sell"),
        Market("VUG", "Fast Growers", "Growth", "trending_up"), Market("USMV", "Calm Stocks", "Low volatility", "spa"),
        Market("SPHB", "Wild Stocks", "High beta", "speed"), Market("SIZE", "Smaller Giants", "Size", "compress"),
        Market("VYM", "Dividend Payers", "High dividend", "payments"), Market("RSP", "Every Company Equal", "Equal weight", "balance")), True),
}
FOUND = {  # only the search leads to these, and to their charts
    "fx_crypto": Group("Crypto", "", (
        Market("BTC-USD", "Bitcoin", "Dollars for 1 bitcoin", "currency_bitcoin"), Market("ETH-USD", "Ethereum", "Dollars for 1 ether", "token"),
        *(Market(f"{code}-USD", name, "Dollars for 1 coin", "token") for code, name in (
            ("XRP", "XRP"), ("BNB", "BNB"), ("SOL", "Solana"), ("TRX", "TRON"), ("DOGE", "Dogecoin"), ("ADA", "Cardano"), ("LINK", "Chainlink"),
            ("BCH", "Bitcoin Cash"), ("LTC", "Litecoin"), ("XLM", "Stellar"), ("AVAX", "Avalanche"), ("DOT", "Polkadot"))))),
    "cm_more": Group("More Raw Materials", "", (  # cocoa has no past prices at Yahoo
        Market("HRC=F", "Steel (US, Hot-Rolled)", "One short ton", "layers"), Market("TIO=F", "Iron Ore", "One ton", "layers"), Market("LBR=F", "Lumber", "1,000 board feet", "forest"),
        Market("ZR=F", "Rough Rice", "100 pounds", "grass"), Market("ZO=F", "Oats", "One bushel", "grass", "cents"), Market("ZL=F", "Soybean Oil", "One pound", "eco", "cents"))),
    "fx_more": Group("More Currencies", "", _countries(
        ("HKD=X", "Hong Kong Dollar", "", "hk"), ("NOK=X", "Norwegian Krone", "", "no"), ("DKK=X", "Danish Krone", "", "dk"), ("PLN=X", "Polish Zloty", "", "pl"),
        ("THB=X", "Thai Baht", "", "th"), kind="rate")),
}
INDIAN = {  # the prices of India, which its own job collects. The USA's must not ask for them
    "in_indexes": Group("Indian Stock Market", "", (
        Market("^NSEI", "Nifty 50", "50 of the biggest companies", "groups", "number"),
        Market("^BSESN", "Sensex", "30 famous companies", "star", "number"),
        Market("NIFTYMIDCAP150.NS", "Midcap 150", "Medium-sized companies", "storefront", "number"),
        Market("^CRSLDX", "Nifty 500", "Nearly the whole market", "public", "number"),
        Market("^INDIAVIX", "Fear Gauge (VIX)", "India's, up when people worry", "speed", "number"),
    )),
    "in_sectors": Group("Sectors", "", (
        Market("^NSEBANK", "Banks", "Lending and saving", "account_balance", "number"),
        Market("NIFTY_FIN_SERVICE.NS", "Financial Services", "Banks, loans and insurance", "payments", "number"),
        Market("^CNXIT", "Technology", "Software and IT services", "memory", "number"),
        Market("^CNXPHARMA", "Medicines", "Drug makers", "medication", "number"),
        Market("^CNXAUTO", "Cars and Motorbikes", "Vehicles and their parts", "directions_car", "number"),
        Market("^CNXFMCG", "Everyday Goods", "Food, soap and tobacco", "shopping_basket", "number"),
        Market("^CNXMETAL", "Metals", "Steel, aluminum and mining", "construction", "number"),
        Market("^CNXENERGY", "Energy", "Oil, gas and electricity", "bolt", "number"),
        Market("^CNXREALTY", "Property", "Builders of homes and offices", "home_work", "number"),
        Market("^CNXINFRA", "Infrastructure", "Roads, ports and power", "engineering", "number"),
        Market("^CNXPSUBANK", "Government-Owned Banks", "Banks the state controls", "assured_workload", "number"),
    )),
    "in_others": Group("Gold and the Dollar", "", (
        Market("GOLDBEES.NS", "Gold", "In rupees, through a fund", "savings", "number"),
        Market("INR=X", "US Dollar", "Rupees for one dollar", "currency_exchange", "rate"),
    )),
}
_KNOWN = {market.symbol: market for group in [*FOUND.values(), *MORE.values(), *GROUPS.values(), *INDIAN.values()] for market in group.markets}
_pick = lambda *symbols: tuple(_KNOWN[symbol] for symbol in symbols)
_america = lambda: (_KNOWN["SPY"]._replace(name="United States", icon="flag:us"),)
_rate = lambda: (_KNOWN["^TNX"]._replace(name="US 10-Year Rate", about="What the US pays to borrow, changes in points"),)
MIXED = {  # lists of Prices on the Markets page whose markets are in other lists too
    "main_us": Group("US Stocks", "", _pick("^GSPC", "^IXIC", "^DJI", "^RUT", "^VIX")),
    "main_in": Group("Indian Stocks", "", _pick("^NSEI", "^BSESN", "NIFTYMIDCAP150.NS", "^CRSLDX", "^INDIAVIX")),
    "main_world": Group("Other Countries, Through Funds in Dollars", "", _pick("EWU", "EWG", "EWJ", "MCHI", "INDA")),
    "main_abroad": Group("Other Countries, Through Funds in Dollars", "", _america() + _pick("EWU", "EWG", "EWJ", "MCHI")),
    "main_other": Group("Rates, Money and Raw Materials", "", _rate() + _pick("DX-Y.NYB", "EURUSD=X", "GC=F", "CL=F", "BTC-USD")),
    "main_rupees": Group("Rates, Money and Raw Materials", "", _pick("INR=X", "GOLDBEES.NS") + _rate() + _pick("CL=F", "BTC-USD")),
    "dollar": Group("The Dollar Against Many", "", _pick("DX-Y.NYB")),
    "crypto": Group("Crypto", "", FOUND["fx_crypto"].markets),
}
MARKETS = {market.symbol: market for group in [*FOUND.values(), *MORE.values(), *GROUPS.values()] for market in group.markets}


def _named(group):
    return GROUPS.get(group) or MORE.get(group) or FOUND.get(group) or MIXED.get(group) or INDIAN[group]


def markets(group):
    return _named(group).markets


def known(symbol):
    """The market of this symbol, or None for anything else, such as a stock."""
    return _KNOWN.get(symbol)


def title(group):
    return _named(group).title


def is_calm(symbol):
    """Whether a rise is neither good nor bad, so that it gets no color: the fear gauges and interest rates."""
    return symbol in ("^VIX", "^INDIAVIX") or (market := MARKETS.get(symbol)) is not None and market.kind == "yield"
