"""Which of the largest US funds get a page beside our first hundred, and what their own reports to the SEC say about them.

Pure logic: no Streamlit, no network and no file access. fetch_more_funds.py brings the tables and saves the result.

name_of(...)         a fund's name as people write it, with its company in front
pick_class(...)      the one share class whose fee and returns stand for the fund
goal_of(text)        the fund's goal in one sentence, from its prospectus
grown(...)           what $1 became, month by month, from the returns a fund reports itself
"""

import html
import re

import pandas as pd

MOST = 1000
MONTHS = 60
LONGEST = 175  # letters of what a fund does
_CAPITALS = {"ETF", "US", "U.S.", "USA", "S&P", "FTSE", "MSCI", "ESG", "II", "III", "IV", "VI", "TIPS", "REIT", "MLP", "AMT", "NYSE", "EAFE", "AAA", "CLO", "PIMCO", "MFS", "DFA", "TCW", "JPMORGAN", "BNY", "BMO", "SEI", "AB", "AQR", "GMO", "PGIM", "UBS", "BBH", "TIAA", "CREF", "NYLI", "SIIT", "SIMT", "LVIP", "GQG", "USAA", "Q", "SP", "JPM", "DWS", "WCM", "ALPS", "SDIT", "STET"}
_SMALL = {"OF", "AND", "THE", "FOR", "IN", "TO", "EX"}
_BRANDS = {"JPMORGAN": "JPMorgan", "FULLERTHALER": "FullerThaler", "ISHARES": "iShares", "BLACKROCK": "BlackRock", "AMCAP": "AMCAP", "SMALLCAP": "SMALLCAP", "DYNATECH": "DynaTech", "STAR": "STAR", "PRIMECAP": "PRIMECAP", "METWEST": "MetWest", "NEOS": "NEOS", "WCM": "WCM"}
_DAILY = re.compile(r"\b[23]00%|\b1[257]5%|\b150%|(?:two|three|2|3) times|-\s?1(?:\.0)?x|\binverse\b|\bdaily (?:investment )?(?:results|performance|leveraged)|\b[23]X\b|\bBull\b|\bBear\b", re.IGNORECASE)


def tidy(name):
    """VANGUARD 500 INDEX FUND as Vanguard 500 Index Fund. A name that already has small letters stays."""
    name = " ".join(re.sub(r"\((?:R|SM|TM)\)|[®™℠]", "", html.unescape(name)).split())
    if name != name.upper():
        return re.sub(r"\bMetwest\b", "MetWest", name)
    words = []
    for at, word in enumerate(name.split()):
        bare = word.strip("(),.")
        words.append(word.replace(bare, _BRANDS[bare]) if bare in _BRANDS else word if bare in _CAPITALS or any(letter.isdigit() for letter in bare) else word.lower() if at and bare in _SMALL else "-".join(part if part in _CAPITALS else part.lower() if part == "EX" else part.capitalize() for part in word.split("-")))
    return " ".join(words)


# The company in front of a name that says nothing by itself, by who files for the fund
_FILERS = (
    ("FIDELITY SELECT", "Fidelity Select"), ("FIDELITY", "Fidelity"), ("DFA INVESTMENT", "DFA"), ("DIMENSIONAL INVESTMENT", "DFA"), ("PRINCIPAL", "Principal"), ("AMERICAN CENTURY", "American Century"),
    ("NORTHERN", "Northern"), ("JOHN HANCOCK", "John Hancock"), ("MORGAN STANLEY", "Morgan Stanley"), ("RUSSELL", "Russell"), ("BLACKROCK", "BlackRock"), ("BERNSTEIN", "Bernstein"), ("SEI ", "SEI"),
    ("PERMANENT PORTFOLIO", ""), ("COLUMBIA", "Columbia"), ("INVESCO", "Invesco"), ("AIM ", "Invesco"), ("GOLDMAN", "Goldman Sachs"), ("NATIONWIDE", "Nationwide"), ("TIAA", "Nuveen"), ("USAA", "Victory"),
)


def name_of(name, filer, goal="", etf_class=False):
    """A fund's name as people write it. An ETF that is a class of a Vanguard fund has a name of its own, which its goal gives."""
    name = tidy(name)
    name = re.sub(r"\s*(?:\((?:f/k/a|formerly)\b.*?\)|\bformerly\b.*)|,?\s+Inc\.?$", "", name, flags=re.IGNORECASE).strip(" ,")
    if etf_class:
        own = re.match(r"((?:Vanguard|DFA|Dimensional) [^,(]{3,70}? ETF)\b", " ".join(html.unescape(goal).split()))
        return own[1] if own else re.sub(r" Index Fund$| Fund$", "", name) + " ETF"
    if re.match(r"(?:The )?(?:[A-Z][\w.&-]*\s)?(?:U\.S\.|US|Large|Mid|Small|Micro|Core|Emerging|International|Global|Growth|Ultra|Select|Value|Equity|Bond|Stock|Balanced|Technology|Semiconductors|Software|Health|Blue|Multi|Multimanager|MidCap|LargeCap|SmallCap|Diversified|High|Income|Tax|Short|Strategic|Index|Fundamental|Disciplined|500|Insights?|Total|Inflation|Government|Discovery|Real|Opportunit|Heritage|Sustainable|Energy|Retail|Defense|Consumer|Financial|Medical|Pharma|Biotech|Communication|World|Alternative|Quality|Capital)", name):
        brand = next((ours for words, ours in _FILERS if filer.upper().startswith(words) or f" {words}" in f" {filer.upper()}"), "")
        if brand and brand.split()[0].lower() not in name.lower():
            name = f"{brand} {name}"
    return name


def is_etf(ticker):
    """Mutual funds have five letters with an X at the end."""
    return len(ticker) < 5


def resets_daily(name, goal):
    """Funds that aim at a multiple of one day's moves. Their returns over years say little, so they get no page here."""
    return bool(_DAILY.search(f"{name} {goal}"))


# Not sold to the public: parts of the same company's other funds, pension accounts and funds inside insurance contracts
_CLOSED = re.compile(r"^Fidelity Series |^Strategic Advisers|^College Retirement|\bCREF\b|\bVariable\b|\bVIP\b|\bVIT\b|\bVP\b|Insurance Series|^SIIT|Institutional Investments|Annuity|^Vanguard Total (?:International )?Bond Market II |^LVIP|\bMaster\b|Completion Portfolio|^Bridge Builder|^Old Westbury|Managed Account|\bSMASh\b|Allocation Series|^GuideStone|^Six Circles|^Fidelity (?:SAI|Flex) |Multi-Manager|^AB Municipal Income Shares|^Vanguard .*\bII Index|^State Street (?!SPDR).* Portfolio$", re.IGNORECASE)
# The class most people can buy comes first. Classes for plans at work and for millions in one order come last
_CLASSES = (r"etf", r"investor|retail|no[- ]load|ordinary", r"admiral", r"^(?:.*class |class )?a1?(?: shares)?$", r"class s$|class m$|service|class n$|^n$", r"class i\b|^i$|institutional|class y|^y$|class z|^z$")


def for_sale(name):
    return not _CLOSED.search(name)


def our_ticker(ticker):
    """Up to four letters for an ETF, five with an X at the end for a mutual fund. Others belong to insurance and pension accounts."""
    return bool(re.fullmatch(r"[A-Z]{1,4}|[A-Z]{4}X", ticker))


def by_class(name, classes):
    """The tickers of a fund's classes, the one that stands for the fund first. classes are (class name, ticker, fee), and a class named like the fund itself is the first one."""
    def rank(one):
        said, ticker, fee = one
        said = " ".join(said.lower().split())
        own = said == " ".join(name.lower().split()) or said in ("share class", "single class", "shares")
        place = 0 if is_etf(ticker) else 1 if own else next((at + 1 for at, words in enumerate(_CLASSES) if re.search(words, said)), 9)
        return 10 if "529" in said or re.search(r"\b[bcw](?: shares)?$", said) else place, -fee, ticker  # of two alike, the dearer one is for smaller amounts
    return [ticker for _, ticker, _ in sorted(classes, key=rank)]


_INDEX = re.compile(
    r"^.*?\bseeks? (?:to )?(?:track|replicate|provide|closely|investment|as closely|results|correspond|achieve).*?(?:\ban|\ba|\bthe) (?:\S+ ){0,6}?index(?:es)? (?:that (?:is )?)?"
    r"(?:composed of|comprised of|(?:that )?(?:measures?|tracks?|represents?)(?: the)?(?: (?:investment return|performance|return)s?)?(?: of)?|consisting of|which measures[^.]*? of|based (?:up)?on)\s+", re.IGNORECASE)
_NAMED = re.compile(r"(?:\bcalled the|performance,? (?:before fees and expenses,? )?of the|return,? (?:before fees and expenses,? )?of the|results of the|yield of the|expenses, of the|represented by the|of the) ((?:[A-Z0-9][\w&./-]*[®™]? |(?:ex|of|and|the|to|for|&|-) ){1,12}Index(?: SM| TM)?)")
_PLAIN = (
    (r"\b(?:that )?exhibit(?:ing)? growth characteristics\b", "that grow fast"), (r"\b(?:that )?exhibit(?:ing)? value characteristics\b", "that look cheap"),
    (r"\bmitigat(?:es|ing) exposure to fluctuations between the value of the component currencies and the U\.S\. dollar\b", "keeping out the moves of currencies"),
    (r"^that follows an index of (?:the )?performance of ", "that follows an index of "), (r"\blarge- and small-capitalization\b", "large and small"), (r"\bsmall- and mid-size\b", "small and mid-size"), (r"\bdebt securities\b", "bonds"), (r"\bcurrent income\b", "income"), (r"\bequity securities\b", "stocks"),
    (r"\blarge-, mid-,? and small-capitalization\b", "large, mid-size and small"), (r"\blarge- and mid-capitalization\b", "large and mid-size"), (r"\blarge[- ]cap(?:italization)?\b", "large"), (r"\bmid[- ]cap(?:italization)?\b", "mid-size"),
    (r"\bsmall[- ]cap(?:italization)?\b", "small"), (r"\b(?:exchange traded )?(U\.S\. )?equit(?:y securities|ies)\b", r"\1stocks"), (r"\bcommon stocks\b", "stocks"), (r"\bcapital appreciation\b", "growth"), (r"\bgrowth of capital\b", "growth"), (r"\bcapital growth\b", "growth"),
)


_FOLLOWS = re.compile(r"\b(?:track|replicate|correspond|closely|results of)", re.IGNORECASE)
_AHEAD = re.compile(r"\b(?:exceed|greater|outperform|better|higher|above|similar)", re.IGNORECASE)
_YEAR = re.compile(r"\b(?:Target|Freedom|LifeTime|Lifecycle|LifePath|Retirement)\b.*?\b(20[2-9]\d)\b|\b(20[2-9]\d) Target Date\b")


def about(text, name=""):
    """What a fund does, to stand after "an ETF" or "a mutual fund", from its goal: that follows an index of ..., or whose managers aim for ... "" if unclear."""
    if year := _YEAR.search(name):
        return f"for people who retire around {year[1] or year[2]}, which moves from stocks to bonds as the year comes closer"
    goal = goal_of(text)
    if not goal:
        return ""
    if _AHEAD.search(goal) and re.search(r"\bindex\b", goal, re.IGNORECASE) and not re.search(r"\btrack", goal):
        return ""
    if found := _INDEX.match(goal):
        said = "that follows an index of " + goal[found.end():]
    elif (found := _NAMED.search(goal)) and _FOLLOWS.search(goal):
        return f"that follows the {re.sub(r' (?:SM|TM)', '', found[1]).replace('Standard & Poors', 'S&P').replace('Standard and Poors', 'S&P')}"
    elif found := re.match(r".*?correspond (?:generally )?to the total return of (.*)", goal):
        said = f"that follows {found[1]}"
    elif re.search(r"\bindex\b", goal, re.IGNORECASE):
        return ""
    elif found := re.match(r"^(?:.*?\b(?:seeks?|(?:objectives?|goal)(?: (?:of|for) .{3,140}?)? (?:is|are))\s+|(?=to |long-term |current |high |total |capital ))(?:to (?:seek|provide|achieve|obtain|produce|earn|generate|deliver|maximize) )?(?:investors with |shareholders with |you with |you, over the long term, with )?", goal, re.IGNORECASE):
        said = "whose managers aim " + (("" if goal[found.end():].startswith("to ") else "for ") + goal[found.end():])
    else:
        return ""
    for words, plain in _PLAIN:
        said = re.sub(words, plain, said, flags=re.IGNORECASE)
    said = re.sub(r",? consistent with the maturity and quality standards described in this prospectus,?", "", said)
    said = re.sub(r"\bU\.S$", "U.S.", said.strip(" ."))
    said = re.sub(r"^(that follows an index of )(?!the |all )(.*\b(?:segment|sector|markets?)(?: of .*)?)$", r"\1the \2", said)
    said = re.sub(r"(?<=aim for )([A-Z])(?=[a-z])", lambda found: found[1].lower(), said).replace("growth from growth", "growth").replace("risk -", "risk-").replace("exchange traded U.S.", "U.S.")
    return said if len(said) <= LONGEST and not re.search(r"\bfor you\b|asset allocation", said) else ""


def goal_of(text):
    """A fund's goal in one sentence, from the first section of its prospectus. "" where it can't be read."""
    text = " ".join(html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", text))).replace("\ufffd", "'").replace('"', "").replace("“", "").replace("”", "").split()).strip('" ')
    text = re.sub(r"\s*\(\s*(?:the\s+)?[\"“']*\s*(?:the\s+)?[\w&.' -]{0,60}(?:Fund|Index|Portfolio|ETF)s?[\"”',]*\s*(?:or\s+(?:the\s+)?[\"“']*\s*[\w&.' -]{0,40}(?:Fund|Index|Portfolio)[\"”']*)?\s*\)", "", text)
    text = re.sub(r", an exchange[d]?-traded share class of [^,]+,", "", text)
    text = re.sub(r"(?<![A-Z.])(?<!\bU\.S)(?<!\bvs)(?<!\bInc)(?<!\be\.g)\. (?=[A-Z]).*$", ".", text)
    text = re.sub(r"\s+([.,;])", r"\1", text)
    text = re.sub(r"\b([Ff]und|[Pp]ortfolio)s (investment|goal|objective|primary)", r"\1's \2", text)
    return text if text.endswith(".") else "" if re.search(r"(?:,|\b(?:a|an|the|and|or|of|to|while|with|its|in|as))$", text) else text and text + "."


def facts_of(called, filer, goal, sold, sound=None):
    """What a page needs to know about a fund, or None if it isn't for everybody. sold are its classes as (class name, ticker, fee).
    sound says of a ticker whether its monthly returns agree with the prospectus, see fits. The first class that does stands for the fund."""
    if re.search(r"VARIABLE|INSURANCE|JANUS ASPEN|ANNUIT|VALIC|\bVIP\b", filer.upper()) or not for_sale(name := name_of(called, filer)) or not for_sale(tidy(called)) or resets_daily(name, goal[:300]):
        return None
    order = by_class(called, sold)
    ticker = next((one for wanted in (True, None) for one in order if sound and sound(one) is wanted), order[0])
    if is_etf(ticker) and len(sold) > 1:
        name = name_of(name, filer, goal, etf_class=True)
    classes = sorted({(fee, symbol) for _, symbol, fee in sold})
    return {"ticker": ticker, "name": name, "kind": "ETF" if is_etf(ticker) else "Mutual Fund", "about": about(goal, name), "classes": [[symbol, round(fee, 6)] for fee, symbol in classes]}


def other_symbols(symbols, pages):
    """{symbol of another share class: the ticker of our page of that fund}. Of two pages, the one of the same kind."""
    by_series = {}
    for ticker, series in pages.items():
        by_series.setdefault(series, []).append(ticker)
    return {
        row.symbol: min(by_series[row.seriesId], key=lambda ticker: is_etf(ticker) != is_etf(row.symbol))
        for row in symbols.itertuples() if row.symbol not in pages and row.seriesId in by_series and our_ticker(row.symbol)
    }


# ---------------------------------------------------------------- returns

_THREE = ("MONTHLY_TOTAL_RETURN1", "MONTHLY_TOTAL_RETURN2", "MONTHLY_TOTAL_RETURN3")


def _spread(rows):
    """{share class: {month: return}} from rows of [class, three returns with the oldest month first, the last month's day], later rows winning."""
    out = {}
    for class_id, *three, day in rows:
        last = pd.Period(day, freq="M")
        for back, value in zip((2, 1, 0), three):
            value = pd.to_numeric(value, errors="coerce")
            if pd.notna(value):
                out.setdefault(class_id, {})[last - back] = float(value) / 100
    return out


def by_month(rows):
    """The returns of the N-PORT data sets as {share class: {month: return}}."""
    rows = rows.assign(day=pd.to_datetime(rows["REPORT_DATE"], format="%d-%b-%Y"), sent=pd.to_datetime(rows["FILING_DATE"], format="%d-%b-%Y")).sort_values("sent", kind="stable")
    return _spread(rows[["CLASS_ID", *_THREE, "day"]].itertuples(index=False, name=None))


def join(months, late):
    """The same with the returns of the newest reports, which the data sets don't have yet."""
    for class_id, found in _spread(late).items():
        months.setdefault(class_id, {}).update(found)
    return months


AVERAGE = "AvgAnnlRtrPct"  # of a prospectus: the yearly return over so many quarters to the end of a year


def said_of(numbers):
    """{share class: [(year, returns of that year, yearly returns over five)]}, one for each prospectus, without returns after tax.

    The year is the last full one before the prospectus came out. The day in the data itself is often a year off."""
    rows = numbers[numbers["tag"].eq(AVERAGE) & numbers["value"].ne("") & numbers["qtrs"].isin(["4", "20"]) & numbers["measure"].eq("") & numbers["class"].ne("")]
    rows = rows[~rows["otherdims"].str.replace(r"(?:DocumentInformationDocument|LegalEntity)=[^;]*;", "", regex=True).str.contains("tax|index", case=False)]
    out = {}
    for (key, _), found in rows.groupby(["class", "adsh"]):
        over = lambda quarters: sorted(set(found.loc[found["qtrs"].eq(quarters), "value"].astype(float)))
        out.setdefault(key, []).append((int(found["filed"].iloc[0][:4]) - 1, over("4"), over("20")))
    return out


def fits(returns, said, charge=0):
    """Whether a fund's monthly returns agree with what its prospectuses say: True, False, or None if nothing can be compared.

    Some funds take off their sales charge every month in their reports, and some report another month or class. A prospectus of the
    first months of a year still shows the year before the last, and its averages can be after the charge for buying."""
    def grown(last, years):
        months = pd.period_range(end=f"{last}-12", periods=years * 12, freq="M")
        return float((1 + pd.Series([returns[month] for month in months])).prod()) if all(month in returns for month in months) else None

    def near(whole, years, values, within):
        return any(abs((whole * (1 - part)) ** (1 / years) - 1 - value) <= within for part in {0, charge} for value in values)

    answers = []
    for year, ones, fives in said if returns else []:
        known = [last for last in (year, year - 1) if ones and grown(last, 1)]
        same = [last for last in known if near(grown(last, 1), 1, ones, .01)]
        if same:
            longer = [near(whole, 5, fives, .006) for last in same if fives and (whole := grown(last, 5))]
            answers.append(not longer or any(longer))
        elif len(known) == 2:
            answers.append(False)
    return all(answers) if answers else None


def alike(one, other):
    """Whether the monthly returns of two share classes of a fund grow alike, up to 1.5% a year for their fees."""
    shared = sorted(set(one or {}) & set(other or {}))
    whole = [float((1 + pd.Series([returns[month] for month in shared])).prod()) ** (12 / len(shared)) for returns in (one, other)] if len(shared) >= 12 else [0, 1]
    return abs(whole[0] - whole[1]) <= .015


def sound_of(months, said, charges, sisters):
    """A function that says of a share class whether its monthly returns can be shown: True if a prospectus agrees with them, or with
    those of a class of the same fund that grow alike. None if nothing speaks for them. sisters is {share class: classes of its fund}."""
    own = lambda key: fits(months.get(key), said.get(key, []), charges.get(key, 0))

    def sound(key):
        if (first := own(key)) is not None:
            return first
        near = [own(one) for one in sisters.get(key, []) if one != key and alike(months.get(key), months.get(one))]
        return True if near and False not in near else None
    return sound


def growth_of(returns):
    """{"through": its last month, "growth": what $10,000 became after each of up to MONTHS months}, or {} for less than a year without a gap."""
    if not returns:
        return {}
    last, values = max(returns), []
    while len(values) < MONTHS and (month := last - len(values)) in returns:
        values.append(returns[month])
    if len(values) < 12:
        return {}
    worth = (1 + pd.Series(values[::-1])).cumprod() * 10_000
    return {"through": str(last), "growth": [10_000, *worth.round().astype(int)]}


def leave_out(result, ours):
    """Takes away the funds outside ours that miss a fee, returns or holdings, and those whose figures can't be right."""
    for ticker, one in list(result["funds"].items()):
        if ticker in ours:
            continue
        own = result["series"].get(one["series"])
        total = sum(own["kinds"].values()) if own else 0
        steps = one.get("growth", [])
        if own is None or not .8 <= total <= 2.2 or sum(share for _, share in own["held"]) > 1.1 or one.get("fee") is None or (steps and max(abs(after / before - 1) for before, after in zip(steps, steps[1:])) > .6):
            print(f"Left out: {ticker} {one['name']}, holdings {total:.0%}, {len(steps)} months")
            result["funds"].pop(ticker)
            result["series"].pop(one["series"], None)
    for one in result["funds"].values():  # a twin needs a page
        if "twin" in one and one["twin"][0] not in result["funds"]:
            one.pop("twin")
    result["symbols"] = {symbol: page for symbol, page in result["symbols"].items() if page in result["funds"]}
