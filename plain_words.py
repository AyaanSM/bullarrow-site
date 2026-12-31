"""Turns a sentence such as "profitable companies with little debt" into the Screener's own rules.

There is no AI in it, only the phrases below. Each phrase that it knows becomes a rule that the visitor sees and can change.
Whatever it doesn't know comes back word for word, so that the page can say so. It never guesses.
"""

import re
from typing import NamedTuple

import scan_engine as scans

SMALL, MIDDLE = {"us": 2, "in": 25_000}, {"us": (2, 10), "in": (25_000, 100_000)}  # billions of dollars, or crores of rupees
LONGEST = 200

NOUN = r"(?:companies|company|stocks?|shares?|firms?|business(?:es)?|caps?|corporations?)"
SALES, PROFIT, PRICE = r"(?:sales|revenues?|turnover)", r"(?:profits?|earnings|(?:net )?income)", r"(?:(?:share |stock )?prices?|stocks?|shares?)"
UP = r"(?:growing|rising|increasing|climbing|going up|growth|grow|grows|grew|rise|increase)"
DOWN = r"(?:falling|shrinking|declining|dropping|decreasing|going down|fall|fell|shrink|decline)"
BE = r"(?:(?: (?:is|are|has been|have been|keeps?|that|which|were|was))*(?: still)?)"
ITS = r"(?:(?:its|their|the|a|an|any|own|in) )*"

# The first that fits a place in the text takes it, so longer and more exact phrases stand first
MEANINGS = [
    # debt and cash
    (r"more cash than debt|net cash", "Cash > Total Debt"),
    (r"(?:no|zero|without(?: any)?|free of) (?:debts?|borrowings?|loans?)|debt free", "Total Debt = 0"),
    (r"(?:(?:very )?(?:little|low|lower|small|modest|less|manageable)|not (?:too |very )?much|not (?:a lot|too much) of|(?:a )?(?:small|low) (?:amount|level)s? of) (?:debts?|borrowings?|leverage)|not (?:too |very |deeply |heavily )*in debt|debts?" + BE + r" (?:low|small)", "Debt to Equity < 0.5"),
    (r"(?:(?:a )?lots? of|(?:too |very )?much|high|heavy|big|large) (?:debts?|borrowings?|leverage)|(?:deeply |heavily )(?:in debt|indebted)", "Debt to Equity > 2"),
    (r"(?:positive|good|strong|healthy|high) (?:free )?cash ?flows?|spare cash|(?:generat|mak|produc)(?:e|es|ing) (?:spare |free )?cash", "Free Cash Flow > 0"),
    # growth over years, then the latest
    *((rf"(?:{SALES}{BE} {UP}|{UP} {ITS}{SALES}) (?:for|over|in) (?:the )?(?:past |last )?(?:{words}) years", f"{years}-Year Sales Growth > 10") for years, words in ((3, "3|three"), (5, "5|five"), (10, "10|ten"))),
    (rf"(?:{PROFIT}{BE} {UP}|{UP} {ITS}{PROFIT}) (?:for|over|in) (?:the )?(?:past |last )?(?:5|five) years", "5-Year Profit Growth > 10"),
    (rf"{SALES} and {PROFIT}{BE} (?:both )?{UP}|{PROFIT} and {SALES}{BE} (?:both )?{UP}|{UP} {ITS}(?:{SALES} and {ITS}{PROFIT}|{PROFIT} and {ITS}{SALES})", "Revenue Growth > 10 AND Profit Growth > 10"),
    (rf"(?:(?:fast|rapidly|quickly) (?:growing|rising)|high growth)(?: {SALES})?|{SALES}{BE} (?:growing|rising) (?:fast|quickly|rapidly)|(?:grow|growing|grows) (?:{ITS}{SALES} )?(?:fast|quickly|rapidly)", "Revenue Growth > 20"),
    (rf"{PROFIT}{BE} {UP}|{UP} {ITS}{PROFIT}", "Profit Growth > 10"),
    (rf"{SALES}{BE} {DOWN}|{DOWN} {ITS}{SALES}", "Revenue Growth < 0"),
    (rf"{PROFIT}{BE} {DOWN}|{DOWN} {ITS}{PROFIT}", "Profit Growth < 0"),
    (rf"{SALES}{BE} {UP}|{UP} {ITS}{SALES}", "Revenue Growth > 10"),
    # the price's path. Before plain "growing", which means the business
    (r"near (?:its |their |an? |the )?all time highs?", "Below All-Time High < 5"),
    (r"(?:near|close to|at) (?:its |their |an? |the )?(?:52 week |1 year |one year |yearly |year )?highs?", "Below 52-Week High < 5"),
    (r"(?:near|close to|at) (?:its |their |an? |the )?(?:52 week |1 year |one year |yearly |year )?lows?", "Above 52-Week Low < 5"),
    (r"beat(?:ing|s|en)? the (?:stock )?market|outperform(?:ing|ed|s)?(?: the (?:stock )?market)?|(?:did|doing|does|done) better than the (?:stock )?market", "1-Year Return vs SPY > 0"),
    (r"up this year", "Return This Year > 0"),
    (r"down this year", "Return This Year < 0"),
    (rf"(?:rising|climbing|increasing) {PRICE}|{PRICE}{BE} (?:rising|climbing|increasing|going up)|momentum|(?:in an )?uptrends?", "6-Month Return > 10"),
    (rf"(?:falling|dropping|declining) {PRICE}|{PRICE}{BE} (?:falling|dropping|declining|going down)|(?:in a )?downtrends?", "6-Month Return < 0"),
    (r"beaten down", "Below 52-Week High > 30"),
    (rf"(?:low|lower|little) volatility|less volatile|not (?:too |very |so )?volatile|small(?:er)? (?:price )?swings|(?:stable|steady|calm) {PRICE}", "Volatility < 25"),
    (r"(?:very |highly )?volatile|high volatility|(?:big|large|wild) (?:price )?swings", "Volatility > 50"),
    # profit
    (rf"unprofitable|not profitable|los(?:e|es|ing) money|loss making|(?:with|making|make) (?:a )?loss(?:es)?", "Net Margin < 0"),
    (r"(?:very|highly|extremely|most) profitable|(?:high|good|strong) (?:return on equity|profitability|returns on equity)", "Return on Equity > 15"),
    (r"(?:high|good|strong) gross margins?", "Gross Margin > 50"),
    (r"(?:high|good|strong|fat|wide) (?:profit |net )?margins?", "Net Margin > 20"),
    (r"profitable|(?:mak(?:e|es|ing)|earn(?:s|ing)?|turn(?:s|ing)?) (?:a |any |real )?(?:profits?|money)|in profit|with (?:a )?profits?", "Net Margin > 0"),
    # price against profit
    (r"(?:not (?:too |very |so )?|in)expensive|cheap(?:er|ly)?(?: (?:price|priced|valuation|valued))?|undervalued|(?:modest|low|fair|reasonable|good|attractive)(?:ly)? (?:price[ds]?|valued|valuations?|value|p/e|pe)(?: ratios?)?|value stocks?|(?:reasonably|fairly|modestly|attractively) (?:priced|valued)", "Forward P/E > 0 AND Forward P/E < 20"),
    (r"(?:very |too )?expensive|overvalued|high (?:p/e|pe|valuations?)(?: ratios?)?", "Forward P/E > 40"),
    # what owners get
    (rf"(?:high|big|large|generous|fat) (?:dividends?|yields?)(?: yields?| payers?| stocks?)?|high yield", "Dividend Yield > 4"),
    (rf"(?:pay(?:s|ing)?|offer(?:s|ing)?|with) {ITS}(?:regular |steady |good |decent )?dividends?|dividend (?:pay(?:ers?|ing)|stocks?|companies|yields?)|dividends?", "Dividend Yield > 2"),
    (r"(?:buy|buys|buying|bought) back (?:(?:its|their|own|some) )*(?:shares?|stocks?)|(?:share |stock )?(?:buybacks?|repurchases?)", "1-Year Share Change < 0"),
    # who trades, and what is written about them
    (r"insiders?" + BE + r" (?:buy(?:ing)?|bought)|insider (?:buying|buys|buyers|purchases)|bought by insiders", "Insider Buyers > 0"),
    (r"insiders?" + BE + r" (?:sell(?:ing)?|sold)|insider (?:selling|sells|sellers|sales)|sold by insiders", "Insider Sellers > 0"),
    (r"analysts?" + BE + r" (?:raising|raised) (?:(?:its|their|the) )*(?:profit |earnings )?(?:forecasts?|estimates?)|(?:forecasts?|estimates?)" + BE + r" (?:rising|going up|raised)|rising (?:forecasts?|estimates?)", "Forecast Change > 0"),
    (r"(?:no|without(?: any)?|zero|free of) (?:accounting |serious )?(?:red flags?|warnings?(?: signs?)?|accounting problems?)|clean (?:books|accounts|accounting)", "Red Flags = 0"),
    (r"(?:reports?|reporting|results|earnings)(?: (?:due|coming|out))? (?:this|next|within a|in the next) week", "Days to Results <= 7"),
    # size
    (rf"large ?caps?|big ?caps?|blue ?chips?|(?:large|big|huge|giant|biggest|largest)(?=(?: [\w&/]+){{0,3}} {NOUN})", "Market Cap > {large}"),
    (rf"small ?caps?|micro ?caps?|(?:small|tiny|smaller)(?=(?: [\w&/]+){{0,3}} {NOUN})", "Market Cap < {small}"),
    (rf"(?:mid|medium|middle) ?sized?|mid ?caps?|medium(?= {NOUN})", "Market Cap >= {low} AND Market Cap <= {high}"),
    (r"growing|growth", "Revenue Growth > 10"),
]
MEANINGS = [(re.compile(rf"(?<![\w&/-])(?:{pattern})(?![\w/])"), rules) for pattern, rules in MEANINGS]

# What isn't a figure is one of the filters above the table
SECTORS = {
    "Information Technology": r"tech|technology|information technology|it(?= (?:companies|stocks|sector))", "Health Care": r"health ?care|medical", "Financials": r"financials?|finance",
    "Energy": r"energy", "Utilities": r"utilit(?:y|ies)", "Real Estate": r"real estate|property", "Industrials": r"industrials?", "Materials": r"(?:raw )?materials",
    "Consumer Staples": r"consumer staples", "Consumer Discretionary": r"consumer discretionary", "Communication Services": r"communications?(?: services)?",
}
INDUSTRIES = {  # how the names of the industries begin
    "Software": r"software", "Banks": r"banks?|banking", "Semiconductor": r"semiconductors?|chips?|chip ?makers?", "Insurance": r"insurance|insurers?", "Biotechnology": r"biotech(?:nology)?",
    "Drug Manufacturers": r"drug ?makers?|drugs?|pharma(?:ceuticals?)?", "Oil & Gas": r"oil(?: (?:and|&) gas)?", "Airlines": r"airlines?", "Restaurants": r"restaurants?", "Auto Manufacturers": r"car ?makers?|cars?|automakers?",
    "Gold": r"gold(?: miners?)?", "Steel": r"steel(?:makers?)?", "REIT": r"reits?", "Solar": r"solar", "Railroads": r"railroads?|railways?", "Aerospace & Defense": r"defen[sc]e|aerospace", "Lodging": r"hotels?",
    "Tobacco": r"tobacco", "Telecom": r"telecoms?", "Trucking": r"trucking", "Uranium": r"uranium", "Electronic Gaming": r"video games?|gaming",
}
INDEXES = {"S&P 500": r"s ?(?:&|and) ?p ?500|sp ?500", "Nasdaq-100": r"nasdaq ?100", "Dow 30": r"dow(?: jones)?(?: 30)?", "S&P MidCap 400": r"s ?(?:&|and) ?p (?:mid ?cap )?400", "Nifty 500": r"nifty ?500"}
SECTORS, INDUSTRIES, INDEXES = ({name: re.compile(rf"(?<![\w&/])(?:{pattern})(?![\w&/])") for name, pattern in group.items()} for group in (SECTORS, INDUSTRIES, INDEXES))

# Figures with a number of the visitor's own
CALLED = {
    "sales growth": "Revenue Growth", "revenue growth": "Revenue Growth", "profit growth": "Profit Growth", "earnings growth": "Profit Growth", "dividend": "Dividend Yield", "dividends": "Dividend Yield", "yield": "Dividend Yield",
    "market capitalization": "Market Cap", "market value": "Market Cap", "worth": "Market Cap", "valued at": "Market Cap", "p/e ratio": "P/E", "pe ratio": "P/E", "price to earnings": "P/E", "forward p/e ratio": "Forward P/E",
    "profit margin": "Net Margin", "margin": "Net Margin", "margins": "Net Margin", "sales growing": "Revenue Growth", "revenue growing": "Revenue Growth", "growing sales": "Revenue Growth", "sales are growing": "Revenue Growth",
    "profit growing": "Profit Growth", "profits growing": "Profit Growth", "profits are growing": "Profit Growth", "earnings growing": "Profit Growth", "priced": "Price", "share price": "Price", "stock price": "Price", "costing": "Price", "cost": "Price",
}
MORE, LESS = r"over|above|more than|greater than|higher than|bigger than|larger than|exceeding|>", r"under|below|less than|lower than|smaller than|cheaper than|<"
LEAST, MOST = r"at least|minimum(?: of)?|or more than|>=", r"at most|up to|maximum(?: of)?|no more than|not more than|<="
SIGNS = {MORE: ">", LESS: "<", LEAST: ">=", MOST: "<="}
SIGN = rf"(?P<sign>no more than|not more than|{LEAST}|{MOST}|{MORE}|{LESS})"
NUMBER = r"(?P<coin>[$₹] ?)?(?P<number>\d+(?:,\d+)*(?:\.\d+)?) ?(?P<unit>%|percent|trillion|tn|billion|bn|b|million|mn|m|lakh crores?|crores?|cr)?(?![\w.])"
AND_NUMBER = NUMBER.replace("<coin>", "<coin2>").replace("<number>", "<number2>").replace("<unit>", "<unit2>")
NAMES = {**{name: found for name, found in scans.NAMES.items() if name not in ("cash", "price", "sales", "revenue", "debt", "ps", "pb")}, "cash": "Cash", "price": "Price", "sales": "Sales", "revenue": "Sales", "total debt": "Total Debt", **CALLED}
NAME = "(?P<name>" + "|".join(re.escape(name.replace("-", " ")) for name in sorted(NAMES, key=len, reverse=True)) + ")"
NAMES = {name.replace("-", " "): found for name, found in NAMES.items()}
AFTER = re.compile(rf"(?<![\w&/-]){NAME}(?:(?: (?:is|are|of|that|by|at|ratio|yield))*) {SIGN} {NUMBER}")
BEFORE = re.compile(rf"(?<![\w&/-]){SIGN} {NUMBER} (?:in |of |a )?{NAME}(?![\w/])")
BETWEEN = re.compile(rf"(?<![\w&/-]){NAME}(?: (?:is|are|of))* (?:between|from) {NUMBER} (?:and|to) {AND_NUMBER}")
GREW = re.compile(rf"(?<![\w&/-])(?:(?P<whose>{SALES}|{PROFIT}){BE} )?(?:growing|grew|grow) (?:by )?(?P<number>\d+(?:\.\d+)?) ?(?:%|percent)")
CHEAP_SHARES = re.compile(rf"(?<![\w&/-])(?:stocks?|shares?)(?: (?:that|which|are|is|cost|costing|priced|trading))* {SIGN} {NUMBER}")
SPANS = {"this year": "Return This Year", "week": "1-Week Return", "month": "1-Month Return", "3 months": "3-Month Return", "three months": "3-Month Return", "6 months": "6-Month Return", "six months": "6-Month Return", "year": "1-Year Return", "12 months": "1-Year Return"}
MOVED = re.compile(rf"(?<![\w&/-])(?P<way>up|gained|rose|risen|down|fell|fallen|lost|dropped)(?: by)? {SIGN} {NUMBER} (?:(?:in|over) (?:the )?)?(?:(?:past|last) )?(?P<span>{'|'.join(sorted(SPANS, key=len, reverse=True))})(?!\w)")
TIMES = {"us": {"trillion": 1000, "tn": 1000, "billion": 1, "bn": 1, "b": 1, "million": 0.001, "mn": 0.001, "m": 0.001}, "in": {"crore": 1, "crores": 1, "cr": 1, "lakh crore": 100_000, "lakh crores": 100_000}}

NOT = re.compile(r"(?<!\w)(?:not|no|non|without|never|isn't|aren't|don't|doesn't|didn't|won't|avoid(?:ing)?|except|excluding|hardly|less|nor|neither|none)(?: (?:a|an|any|the|very|too|so|really|in|pay|for|yet|of|necessarily))*[ -]*$")
SMALL_WORDS = set("a an the and or & i i'm im want need like show me find get give list see looking look for search all some any of to in on by with that which who whose where are is be being have has having their its it they them there also but plus while then as at please "
                  "companies company stocks stock shares share firms firm business businesses corporations sector sectors industry industries index really very quite now today currently right just only year per annually yearly out from still makers names ones each every both".split())
OWN_LAND = {"us": {"us", "usa", "american", "america", "u.s", "u.s."}, "in": {"india", "indian"}}
GONE, KIND = "\0", "\1"  # stand where a phrase was: one that is a rule, or a kind of company


class Understood(NamedTuple):
    rules: list  # as the Screener writes them
    sectors: list
    industries: list
    index: str | None
    missing: list  # figures that this country doesn't have
    unknown: list  # the visitor's own words


def _amount(name, country, coin, number, unit):
    """The number as the Screener counts this figure. None where its unit doesn't suit the figure, or is missing."""
    value, kind = float(number.replace(",", "")), scans.FIELDS[name].unit
    if kind == scans.BILLIONS:
        times = TIMES[country].get(unit)
        return None if times is None or coin and coin.strip() != ("₹" if country == "in" else "$") else round(value * times, 6)
    if unit in ("%", "percent"):
        return value if kind == scans.PERCENT else None
    return None if unit or coin and name != "Price" else value


def _sign(text):
    return next(sign for pattern, sign in (("no more than|not more than", "<="), *SIGNS.items()) if re.fullmatch(pattern, text))


def understand(text, country, known, industries=(), large=10):
    """An Understood. known has the figures of the visitor's country, and industries the names that its companies have."""
    text = re.sub(r"\s+", " ", text[:LONGEST].lower().replace("’", "'").replace("“", " ").replace("”", " ").replace('"', " ")).strip()
    text = re.sub(r"(?<=[a-z\d])-(?=[a-z])", " ", text)
    whole, spots = text, {}  # start of each rule in the text: the rules
    missing, chosen = [], {"sector": [], "industry": [], "index": []}
    small, (low, high) = SMALL[country], MIDDLE[country]

    def take(found, mark=GONE):
        nonlocal text
        text = text[:found.start()] + mark * (found.end() - found.start()) + text[found.end():]

    def refuses(found):
        return NOT.search(text[:found.start()]) is not None

    def add(found, rules):
        parts = scans.split_rules(rules)
        names = [name for part in parts for name in scans.NAMES.values() if part.startswith(name + " ")]
        if any(name not in known for name in names):
            missing.append(whole[found.start():found.end()])
        else:
            spots[found.start()] = parts
        take(found)

    def each(pattern, act, at=0):
        while found := pattern.search(text, at):
            at = found.end()
            if not refuses(found):
                act(found)

    def moved(found):
        amount = _amount("1-Year Return", country, found["coin"], found["number"], found["unit"])
        if amount is not None:
            up, sign = found["way"] in ("up", "gained", "rose", "risen"), _sign(found["sign"])
            add(found, f"{SPANS[found['span']]} {sign if up else sign.replace('>', '~').replace('<', '>').replace('~', '<')} {'' if up else '-'}{amount:g}")

    def counted(found, name=None):
        name = name or NAMES[found["name"]]
        amount = _amount(name, country, found["coin"], found["number"], found["unit"])
        if amount is not None:
            add(found, f"{name} {_sign(found['sign'])} {amount:.10g}")

    def grew(found):  # "growing 20%" asks for that much or more
        add(found, f"{'Profit Growth' if re.fullmatch(PROFIT, found['whose'] or '') else 'Revenue Growth'} >= {float(found['number']):g}")

    def between(found):
        name = NAMES[found["name"]]
        unit = found["unit"] or found["unit2"]  # between 2 and 10 billion
        ends = [_amount(name, country, found[f"coin{n}"], found[f"number{n}"], unit if n == "" else found["unit2"] or unit) for n in ("", "2")]
        if None not in ends:
            add(found, f"{name} >= {min(ends):.10g} AND {name} <= {max(ends):.10g}")

    def pick(kind, name):
        def act(found):
            chosen[kind].append((name, whole[found.start():found.end()]))
            take(found, KIND)
        return act

    each(MOVED, moved)
    each(BETWEEN, between)
    each(AFTER, counted)
    each(BEFORE, counted)
    each(GREW, grew)
    each(CHEAP_SHARES, lambda found: counted(found, "Price"))
    for name, pattern in INDEXES.items():
        each(pattern, pick("index", name))
    for pattern, rules in MEANINGS:
        each(pattern, lambda found: add(found, rules.format(large=large, small=small, low=low, high=high)))
    for name, pattern in INDUSTRIES.items():
        each(pattern, pick("industry", name))
    for name, pattern in SECTORS.items():
        each(pattern, pick("sector", name))

    text = re.sub(rf"(?<={KIND}) or (?={KIND})", " and ", text)  # banks or insurers: a company can be either
    unknown = _left(text, whole, SMALL_WORDS | OWN_LAND[country])
    named = {name: [one for one in industries if one.startswith(name)] for name, _ in chosen["industry"]}
    missing += [words for name, words in chosen["industry"] if not named[name]]
    missing += [words for _, words in chosen["index"][1:]]  # one at a time
    rules = list(dict.fromkeys(part for at in sorted(spots) for part in spots[at]))
    return Understood(rules, list(dict.fromkeys(name for name, _ in chosen["sector"])), sorted({one for found in named.values() for one in found}),
                      chosen["index"][0][0] if chosen["index"] else None, missing, unknown)


def _left(text, whole, small):
    """What nobody took, in the visitor's words. "or" counts where it stands between two rules, as every rule has to fit."""
    out = []
    for piece in re.finditer(rf"[^{GONE}{KIND},;.!?]+(?:\.\d+[^{GONE}{KIND},;.!?]*)*", text):
        words = piece[0].split()
        if "or" in words and all(word in small for word in words):
            out.append("or")
            continue
        while words and words[0] in small:
            words.pop(0)
        while words and words[-1] in small:
            words.pop()
        if words:
            out.append(" ".join(words))
    return list(dict.fromkeys(out))
