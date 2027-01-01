"""The list of the newest news and filings that Home shows. No Streamlit, and no network except read_remote().

fetch_feed.py looks for new items day and night and saves them. This decides what counts, what it is called and how much it
matters. No text is written by an AI and no article is copied: a headline is the publisher's own, with a link to it, and a
filing gets one of the fixed sentences below, which only says what kind of event the company reported.

An item is a dict:
    id       the same for the same item
    time     seconds since 1970: when the SEC took the filing, or when the article was first listed
    kind     "headline", "filing", "insider" or "official"
    label    a word or two for its topic, such as Stock Market or Bankruptcy
    title    ready to show
    source   who says it, such as CNBC or SEC filing
    link     the original. Never a site that competes with this one, see company_news.py
    tickers  the companies it is about, often none
    detail   a filing's own first words about it, in quotation marks, or an empty text
    weight   0 to 3, how many people it is likely to matter to. By rules, so it can be wrong
"""

import email.utils
import gzip
import html
import json
import re
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd

import background
import company_news as news
import countries
import filings_engine
import insider_reports
import market_files
import outcomes
import new_chiefs

LOCAL_FILE = Path(__file__).resolve().parent / "data" / "news_feed.json.gz"
REMOTE_FILE = market_files.RELEASE + LOCAL_FILE.name
COUNTRIES = ("us", "in")
DAYS = 5  # older items are dropped. Long enough for a weekend with a holiday
MOST = 500  # items saved for each country
HOUR = 3600
FADE = 4 * HOUR  # an item loses one point of weight in this time, so that newer ones pass it
SHOWN = 8
SEVERAL = 3  # publishers with the same story make it a bigger one
SAME_TIME = 18 * HOUR  # two headlines with the same words but further apart are two events, such as two days on the stock market
PER_LABEL, PER_SOURCE, FROM_SEC = 2, 2, 3  # of those shown together. One more of the stock market
FILING, OFFICIAL_LABELS = "SEC filing", {"Federal Reserve": "Fed", "Bureau of Labor Statistics": "Economy", "Bureau of Economic Analysis": "Economy"}

# ---------------------------------------------------------------- headlines about the whole market

STOCKS, FED, ECONOMY, GOODS = "Stock Market", "Fed", "Economy", "Oil and Gold"
_words = lambda text, flags=re.I: re.compile(rf"(?<![\w&])(?:{text})(?![\w&])", flags)
# The first that fits is the label. "Fed" only with a capital, or a story about people who were fed would count
TOPICS = {
    "us": (
        (STOCKS, _words(r"wall (?:street|st)|s&p 500|nasdaq|dow(?: jones)?|stock futures|u\.?s\.? (?:stock )?futures|(?:u\.?s\.? )?stocks (?:open|close|end|fall|rise|slip|drop|sink|slide|jump|rally|climb|gain|edge|tumble|plunge|surge|are|giv)\w*|stock market")),
        (FED, _words(r"Federal Reserve|Fed|FOMC|Treasury yields|Treasuries|[Ii]nterest rates?|[Mm]ortgage rates?", 0)),
        (ECONOMY, _words(r"inflation|consumer prices|jobs report|unemployment|jobless claims|u\.?s\.? economy|gdp|recession|consumer (?:spending|confidence)|retail sales|holiday sales|trade deficit|tariffs?|housing market|home (?:prices|sales)")),
        (GOODS, _words(r"(?:crude )?oil prices?|crude(?= (?:oil|prices?|futures|inventor|stock|exports?|falls?|rises?|slips?|jumps?|gains?|drops?|climbs?|settles?|steadies|edges)\w*)|(?:brent|wti) crude|opec\+?|gold prices?|natural gas prices|u\.s\. oil reserve")),
    ),
    "in": (
        (STOCKS, _words(r"sensex|nifty(?: 50)?|dalal street|indian (?:stocks|shares|equities)")),
        ("RBI and Rupee", _words(r"rbi|reserve bank of india|repo rate|rupee")),
        (ECONOMY, _words(r"india(?:'s|’s|n)? (?:economy|gdp|inflation|exports?|trade deficit)|gst|fiscal deficit|fpis?|fiis?|(?:retail|wholesale) inflation")),
        (GOODS, _words(r"(?:crude )?oil prices?|gold(?:,| and)? (?:silver )?prices?")),
    ),
}
# Markets never sleep all at once (the owner, 2026-12-29: "Market is 24/7 world around"), so both countries also get how the large ones
# elsewhere, the dollar and bitcoin are moving. Only a whole market, never a foreign company, and only what has happened
WORLD = "World Markets"
_MOVE = r"(?:open|close|end|fall|fell|rise|rose|slip|drop|sink|slide|jump|rally|rallie|climb|gain|edge|tumble|plunge|surge|advance|retreat|steady|steadie|hit|extend|under pressure|mixed|higher|lower|weaken|strengthen|firm|hold|top)\w*"
_LARGE = r"(?:asian?|asia[- ]pacific|europe(?:an)?|world|global|japan(?:ese|'s)?|chin(?:a|ese|a's)|hong kong|(?:south )?korean?|seoul|uk|london|german|emerging)"
WORLD_MOVES = re.compile(
    rf"\b{_LARGE} (?:stocks?|shares?|markets?|equities|bourses)\b.{{0,40}}\b{_MOVE}\b|\b(?:nikkei(?: 225)?|kospi|hang seng|stoxx(?: 600)?|ftse(?: 100)?|dax|shanghai composite)\b(?! asia).{{0,30}}\b{_MOVE}\b|"
    rf"^(?:the )?(?:u\.?s\.? )?dollar(?: index)? {_MOVE}\b|^bitcoin(?:'s)?(?: price)? {_MOVE}\b|^yen {_MOVE}\b", re.I)
WALL_STREET = re.compile(rf"\b(?:wall street|u\.?s\.? stocks|nasdaq|s&p 500|dow(?: jones)?)\b.{{0,40}}\b{_MOVE}\b", re.I)  # for India
NOT_YET = re.compile(r"\b(?:may|might|could|seen|set|poised|predicted|likely|expected|to (?:open|rise|fall)|signals?|futures|currencies)\b|\blive\b", re.I)
PAPERS = {"in": {"Business Standard", "Mint", "The Hindu BusinessLine"}}  # those that write about India
# For the USA a general newspaper counts only for the stock market and the Fed: "tariffs" and "inflation" are in too many of its other stories
GENERAL_TOPICS = {STOCKS, FED}
MORTGAGES = re.compile(r"mortgage|interest rate", re.I)  # in a general newspaper mostly advice for homebuyers
MARKET_PAPERS = {"CNBC", "BNN Bloomberg", "Fox Business", "Fortune", "Business Insider", "Forbes", "Financial Post", "RTTNews", "Oilprice.com", "Mining.com", "American Banker",
                 "The Business Times", "Australian Financial Review", "Nikkei Asia", "Barron's", "Wall Street Journal", "Reuters", "Bloomberg", "Financial Times"}
ELSEWHERE = _words(r"swiss|switzerland|europe(?:an|'s)?|eurozone|germany?|dax|uk|britain'?s?|ftse|asian?|portugal|spain|spanish|france|french|ital(?:y|ian)|brazil(?:ian)?|mexic(?:o|an)|turk(?:ey|ish)|poland|polish|swed(?:en|ish)|norw(?:ay|egian)|ireland|irish|israeli?|new zealand|philippines?|indonesian?|thai(?:land)?|vietnam(?:ese)?|pakistani?|"
                   r"south africa|nigerian?|argentin(?:a|e)|saudi|dubai|taiwan(?:ese)?|asx|australian?'?s?|sensex|nifty|rupee|rbi|india'?s?|sri lanka|korean?|kospi|dalal street|japan(?:ese)?|nikkei|china'?s?|chinese|"
                   r"hong kong|canad(?:a|ian)'?s?|tsx|alberta|singapore|malaysia|bursa|sti|toronto|cuba's|iran's|russian?'?s?")
AT_HOME = _words(r"u\.?s\.?|wall (?:street|st)|fed|trump'?s?|america(?:n|'s)?|dow|nasdaq|s&p 500")
# These write about their own country without naming it: "Soft Boxing Day sales" is Australia's. The USA's list takes their headlines
# about stocks and the economy only when they name the USA
ABROAD = {"Australian Financial Review", "BBC", "BNN Bloomberg", "Business Standard", "CBC", "CNA", "DealStreetAsia", "Euronews", "Financial Post", "Financial Times", "iTWire", "Mint", "Nikkei Asia", "Sydney Morning Herald", "The Business Times",
          "The Guardian", "The Hindu BusinessLine", "The Independent", "The Irish Times", "The Korea Herald", "The Korea Times", "The Star", "The Straits Times", "Winnipeg Free Press"}
NAMES_US = re.compile(rf"{AT_HOME.pattern}|\bfederal reserve\b|\btreasur(?:y yields|ies)\b", re.I)
THEIR_OWN = _words(r"s'?pore(?:an)?|s’pore|singapore(?:an)?|ringgit|bursa|nbfcs?|iip|rupee|rbi|sensex|nifty")
# The USA's list is only about its own market and companies (the owner, 2026-12-29), so not "Asian shares and US futures slip" there. See WORLD for the rest of the world
OTHER_MARKET = re.compile(rf"(?:{ELSEWHERE.pattern}|\b(?:world|global))(?: [\w-]+)? (?:stocks|shares|markets|equities|futures|index)\b", re.I)
FIRST_WORDS = 5  # a headline is about the company named in its first words. "Board rejects proposal from Digital Realty" is about another one
# Advice, opinions, lists and questions: not something that has happened
NOT_NEWS = re.compile(
    r"\?|^(?:why|how|what|when|where|who|we're|we are|our|my|i|here's|here are|meet|opinion|letters?|editorial|jill on money)\b|\b(?:cramer|opinions?|e-?book|expert view|predictions?|multibagger|in focus|to watch|things to|"
    r"(?:to|should you) buy|best|worst|explained|explainer|podcast|video|photos?|graphs|charts that|need to know|what to (?:know|expect)|what it means|household|savings accounts?|401\(k\)|ira|year in review|"
    r"check (?:amount|details|expert|top|list)|price of (?:gold|oil|silver) (?:today|as of)|current price of|(?:gold|silver|price)s? (?:rate )?today|tipped|bull case|bear case|investment case|picks?|starting positions|new rules|customers should|"
    r"says (?:bank of america|jpmorgan|goldman|morgan stanley|citi)|(?:bank of america|bofa|jpmorgan|goldman|morgan stanley|citi|jefferies|analysts?) says|will bounce back|winners|favorites|suze orman|don't buy|should ask|problem|ticker symbol|reverse (?:stock )?split|share consolidation|join s&p|outlook|week ahead|trading week|forecast 20\d\d|playbook|check latest|small-?cap stock|downside to|weekly news roundup|magic quadrant|stocks? in news)\b|"
    r"\b\d+ (?:\w+ )?(?:things|stocks|rules|factors|reasons|ways|charts|tips|takeaways|questions)\b|\bsees (?:up to )?\d+% |^nifty today|[®™]|\b20\d\d (?:predictions|outlook)|\bin 20\d\d: ", re.I)
# What stops being true within hours: a story about the open is old news once the market has closed
PASSING = re.compile(r"\b(?:futures|opens?|(?:might|may|set to|likely to|to) (?:open|see|advance|start|move|rise|fall|trade)|(?:cautious|muted|flat|weak|strong|positive|negative|gap-(?:up|down)) (?:opening|start)|opening (?:seen|likely|expected)|pre-?market|early trad\w+|initial (?:weakness|strength|pullback))\b", re.I)
PASSES = 5 * HOUR
OPENING = re.compile(r"\b(?:opens?|opened|opening|pre-?market|early trad\w+|(?:stock|index|nifty|dow|nasdaq|s&p 500|wall street) futures)\b", re.I)
SETTLES = pd.Timedelta(hours=2)  # after the open, by when nobody asks any more how it went
# How the market moves in the morning is old news once it has closed
MOVES = re.compile(r"^(?:us |u\.s\. |indian )?(?:stocks?|shares|markets?|wall street|dow|nasdaq|s&p 500|sensex|nifty)\b.*\b(?:slips?|falls?|drops?|sinks?|slides?|dips?|rises?|gains?|climbs?|jumps?|edges?|rally|rallies|trades?|tumbles?)\b", re.I)
# A headline that keeps back what it is about
SAYS_NOTHING = re.compile(r"\b(?:something|a move|a signal) (?:unusual|strange|unexpected|big|rare)\b|\b(?:doing|did) something\b|\bthis (?:one )?(?:stock|company|chart|move)\b|\bso (?:watch|buckle)\b|\byou (?:should|need|won't)\b", re.I)


def is_over(item, now, country):
    """Whether a headline tells of a day's open or morning that has long passed."""
    moves = MOVES.search(item["title"])
    if item["kind"] != "headline" or not moves and not PASSING.search(item["title"]):
        return False
    then, there = (countries.local(pd.Timestamp(moment, unit="s", tz="UTC"), countries.named(country)) for moment in (item["time"], now))
    settled = pd.Timestamp.combine(there.date(), countries.named(country).opens).tz_localize(there.tz) + SETTLES
    closed = pd.Timestamp.combine(there.date(), countries.named(country).closes).tz_localize(there.tz)
    if moves and then < closed - SETTLES <= there - SETTLES:
        return True
    return bool(PASSING.search(item["title"])) and (now - item["time"] > PASSES) or bool(OPENING.search(item["title"])) and settled <= there and then < closed


def topic_of(title, publisher, country):
    """The label of a headline about the whole market, or None when it isn't one that people in this country should see."""
    if publisher == news.PRESS_RELEASES or NOT_NEWS.search(title):
        return None
    if country in PAPERS and publisher not in PAPERS[country]:
        return None
    label = next((label for label, words in TOPICS[country] if words.search(title)), None)
    if (label is None or country == "us" and OTHER_MARKET.search(title)) and publisher in MARKET_PAPERS | PAPERS["in"] and not NOT_YET.search(title):
        if WORLD_MOVES.search(title) or country == "in" and WALL_STREET.search(title):
            return WORLD
    if country == "us":
        if OTHER_MARKET.search(title):
            return None
        if (label not in GENERAL_TOPICS or MORTGAGES.search(title)) and publisher not in MARKET_PAPERS | (PAPERS["in"] if label == GOODS and not NOT_YET.search(title) else set()) or ELSEWHERE.search(title) and not AT_HOME.search(title):
            return None
        if publisher in ABROAD and (THEIR_OWN.search(title) or label != GOODS and not NAMES_US.search(title)):
            return None
    return label


def still_fits(item, country):
    """Whether a saved headline about the market passes the rules as they are now, so that a corrected rule also clears what is on Home."""
    return item["kind"] != "headline" or bool(item["tickers"]) or topic_of(item["title"], item["source"], country) == item["label"]


def logo_of(item):
    """The company whose logo stands beside an item, or nothing. fast_site/site.js does the same."""
    return item.get("about", "") if item["kind"] == "headline" else (item.get("tickers") or [""])[0]


def checked_again(items, finder, everyone):
    """The saved items, with headlines about companies read by the rules as they are now."""
    out = []
    for item in items:
        if item["kind"] == "headline" and item["tickers"]:
            title = news.tidy_title(item["title"])
            tickers = [ticker for ticker in item["tickers"] if ticker in finder.find(" ".join(title.split()[:FIRST_WORDS]))]
            if not tickers:
                continue
            item = item | {"title": title, "tickers": tickers, "about": everyone.about(title)}
        out.append(item)
    return out


def short_name(company):
    """Deere for Deere & Company."""
    return news.trimmed(company).removesuffix(" &")


def _item(found, kind, label, tickers, weight):
    return {"id": found["link"], "time": int(found["time"]), "kind": kind, "label": label, "title": found["title"], "source": found["publisher"], "link": found["link"], "tickers": tickers, "detail": "", "weight": weight}


def headlines(articles, finder, sizes, now, everyone=None):
    """{country: items} from the articles of fetch_news.collect(). sizes is {ticker: market value} of the US companies, finder knows the large ones and everyone all of them."""
    out = {country: [] for country in COUNTRIES}
    for article in articles:
        publisher, title = news.OUTLETS.get(article["domain"]), news.tidy_title(article["title"])
        if not publisher or not news.usable(title):
            continue
        # GDELT names the end of a quarter of an hour, which can be some minutes ahead
        found = {"title": title, "publisher": publisher, "link": article["link"], "time": min(article["time"], now)}
        labels = {country: topic_of(title, publisher, country) for country in COUNTRIES}
        for country, label in labels.items():
            if label:
                out[country].append(_item(found, "headline", label, [], 1 if label == WORLD else 2 if publisher in news.LEADING or country == "in" or label == STOCKS else 1))
        if labels["us"] or publisher not in news.BUSINESS.values() or publisher == news.PRESS_RELEASES or NOT_NEWS.search(title) or OTHER_MARKET.search(title) or not news.about_business(found) or news.worth(title):
            continue
        tickers = sorted((ticker for ticker in finder.find(" ".join(title.split()[:FIRST_WORDS])) if not finder.says_little(title, ticker)), key=lambda ticker: -sizes[ticker])
        if tickers:
            out["us"].append(_item(found, "headline", "Company News", tickers[:3], 2 if sizes[tickers[0]] >= HUGE else 1) | {"about": (everyone or finder).about(title)})
    return out


# ---------------------------------------------------------------- filings with the SEC

HUGE, LARGE, MEDIUM = 200e9, 10e9, 1e9
# What each topic of filings_engine.py is called here, and how much it matters for a large company. A filing only names the
# kind of event, so the sentences stay as wide as the SEC's own: item 1.03 is about a bankruptcy or a receivership, also of a subsidiary.
SAID = {
    "Bankruptcy": ("Bankruptcy", "{} reported a bankruptcy or receivership", 3),
    "Past Accounts Can't Be Relied On": ("Accounting", "{} says some of its past accounts can no longer be relied on", 3),
    "Debt Called In Early": ("Debt", "{} reported an event that can make a debt due early", 3),
    "Risk of Being Delisted": ("Listing", "{} reported a notice or change about its stock exchange listing", 2),
    "Change of Auditor": ("Accounting", "{} is changing its auditor", 2),
    "Cyberattack": ("Cyberattack", "{} reported a serious cyberattack", 3),
    "Write-Down of Assets": ("Accounting", "{} will write down the value of some of its assets", 2),
    "Change of Control": ("Deals", "{} reported a change in who controls the company", 3),
    "Purchase or Sale of a Business": ("Deals", "{} completed a purchase or sale of a business", 1),
    "Restructuring or Layoffs": ("Layoffs", "{} reported the costs of a restructuring or layoffs", 2),
    "Major Contract Ended": ("Contracts", "{} reported the end of a major contract", 1),
    "New Debt": ("Debt", "{} took on new debt", 1),
    "Major Contract Signed": ("Contracts", "{} signed a major contract", 1),
    filings_engine.RESULTS: ("Results", "{} reported its results", 2),
    "Leadership Change": ("Leadership", "{} reported a change among its directors or top managers", 1),
    "Annual Report Is Late": ("Late Report", "{} says its annual report will be late", 2),
    "Quarterly Report Is Late": ("Late Report", "{} says its quarterly report will be late", 2),
    "Investor Took a 5%+ Stake to Seek Influence": ("Large Stake", "An investor with more than 5% of {} reported plans that may include influence on it", 2),
    "Offer to Buy the Company's Shares": ("Deals", "There is an offer to buy the shares of {}", 3),
}
ATOM = "{http://www.w3.org/2005/Atom}"


def read_list(xml):
    """The filings on a page of the SEC's list of the latest ones, as (accession, form, company number, role, items, time, link)."""
    out = []
    for entry in ElementTree.fromstring(xml).iterfind(f"{ATOM}entry"):
        title = re.match(r"(.+?) - .* \((\d{10})\) \(([^()]+)\)\s*$", entry.findtext(f"{ATOM}title") or "", re.S)
        number = re.search(r"accession-number=([\d-]+)", entry.findtext(f"{ATOM}id") or "")
        when, link = entry.findtext(f"{ATOM}updated"), entry.find(f"{ATOM}link")
        if title and number and when and link is not None:
            items = ",".join(dict.fromkeys(re.findall(r"Item (\d\.\d\d)", entry.findtext(f"{ATOM}summary") or "")))
            out.append((number[1], title[1].strip(), int(title[2]), title[3], items, int(pd.Timestamp(when).timestamp()), link.get("href")))
    return out


def _filing(kind, number, label, title, ticker, weight, when, link):
    return {"id": number, "time": when, "kind": kind, "label": label, "title": title, "source": FILING, "link": link, "tickers": [ticker], "detail": "", "weight": weight}


def filing(row, companies, sizes, tickers, least=1):
    """The item for one filing, or None when it isn't worth a place. tickers is {company number: ticker}. With least=0 also
    one that only its text can make worth it, see with_words()."""
    number, form, company, role, items, when, link = row
    ticker, (topic, _) = tickers.get(company), filings_engine.classify(form, items)
    # A stake or an offer is listed under both companies. The one that it is about is the subject
    if topic == "Major Contract Signed" and "2.03" in items:  # nearly always a loan or bonds
        topic = "New Debt"
    if ticker is None or topic not in SAID or role not in ("Filer", "Subject"):
        return None
    label, said, matters = SAID[topic]
    size = sizes[ticker]
    weight = matters - (0 if size >= LARGE else 1 if size >= MEDIUM else 2)
    return _filing("filing", number, label, said.format(short_name(companies[ticker])), ticker, weight, when, link) if weight >= least else None


# What the text of a filing can say more exactly than its kind of event: a merger here, and a new chief executive in new_chiefs.py. Only where the sentence itself says so
MERGER = re.compile(r"\b(?:agreement and plan of merger|merger agreement|business combination agreement)\b", re.I)
SIGNED = re.compile(r"\bentered into\b", re.I)
# The same item number is used for what managers are paid. That isn't a change among them, unless the text also names someone who comes or goes
PAY = re.compile(r"\b(?:compensation (?:arrangement|program|plan|committee)|equity award|stock award|restricted stock|performance stock|stock units?|bonus|base salar|annual incentive|incentive plan|employment agreement|retention|granted)", re.I)
COMES_OR_GOES = re.compile(r"\b(?:resign|retire|step(?:s|ped|ping)? down|depart|terminat|appoint|elect(?:ed|s)\b|promot|succeed|successor|re-election|will leave|passed away|named (?!executive))", re.I)
ITEM = re.compile(r"\bItem\s+(\d\.\d\d)\b\.?", re.I)
START = re.compile(r"(?:(?<=[.\s])|^)(?:On|Effective|As of|In connection|Following|As previously|Pursuant)\b[^.]{0,30}")
ENDS = re.compile(r"(?<!\bInc)(?<!\bCorp)(?<!\bCo)(?<!\bLtd)(?<!\bNo)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)(?<!\bJr)(?<!\bSr)(?<!\bU\.S)(?<!\bN\.A)(?<!\bL\.P)(?<!\bS\.A)(?<!\b[A-Z])[.](?=\s+[A-Z“\"(]|\s*$)")
QUOTE = 360  # letters. A longer sentence ends before that, at a comma if one is near, with an ellipsis to say so
CODES = {topic: code for code, (topic, _) in filings_engine.ITEMS.items()}


def plain(document):
    """The text of a filing's first document, as people read it."""
    text = re.sub(r"(?s)<!--.*?-->", " ", document)
    text = re.sub(r"(?is)<(ix:header|head|script|style)\b.*?</\1>", " ", text)
    text = re.sub(r"(?i)</?(?:p|div|br|tr|td|li|h\d)\b[^>]*>", " ", text)  # a word can be cut by other tags, but not by these
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", text))).strip()


def passage(text, code):
    """What a filing says under one item number, or an empty text."""
    marks = list(ITEM.finditer(text))
    for at, mark in enumerate(marks):
        if mark[1] == code:
            found = text[mark.end():marks[at + 1].start() if at + 1 < len(marks) else mark.end() + 20000].strip()
            if len(found) > 200:  # shorter is a line that only names the item
                return found
    return ""


def first_words(found):
    """The first sentence, and the second if both fit, in quotation marks. An empty text where no clear start is found."""
    start = START.search(found[:1500])
    return _quoted(found[start.start():]) if start else ""


def _quoted(found):
    """The first sentence or two of a text, in quotation marks."""
    ends = []
    for end in ENDS.finditer(found[:QUOTE + 1]):
        ends.append(end.end())
    if ends and ends[0] < 40:
        return ""
    if ends:
        found = found[:ends[min(1, len(ends) - 1)]]
    else:
        commas = [comma.start() for comma in re.finditer(r"[,;] (?=\w)", found[:QUOTE])]
        found = found[:commas[-1] if commas and commas[-1] > QUOTE * .85 else found[:QUOTE].rfind(" ")] + " …"
    return "“" + found.replace("“", "‘").replace("”", "’").replace('"', "'") + "”"


def with_words(item, row, document, name, size):
    """The item with the filing's own first words, and named more exactly where they allow it."""
    text = plain(document)
    code = next((code for code in filings_engine.ITEMS if code in row[4].split(",") and passage(text, code)), None)
    if item["label"] in ("Contracts", "Debt") and "1.01" in row[4]:
        code = "1.01"
    if code is None:
        return item
    found = passage(text, code)
    item = item | {"detail": first_words(found)}
    opening = found[:1500]
    lead = [sentence for sentence in ENDS.split(opening)]
    lower = 0 if size >= LARGE else 1 if size >= MEDIUM else 2
    if code == "1.01" and any(MERGER.search(sentence) and SIGNED.search(sentence) and not re.search(r"amendment|amended|previously", sentence, re.I) for sentence in lead[:3]):
        if not MERGER.search(item["detail"]):  # it was cut before it came to the point
            item = item | {"detail": ""}
        return item | {"label": "Merger", "title": f"{name} signed a merger agreement", "weight": 3 - lower}
    said = code == "5.02" and not row[1].endswith("/A") and new_chiefs.sentence(found, name, pd.Timestamp(row[5], unit="s"))  # "/A" corrects an earlier one
    if said:
        return item | {"detail": first_words(said) or _quoted(said), "label": "New CEO", "title": f"{name} reported a change of chief executive", "weight": 3 - lower}
    if code == "5.02" and PAY.search(opening) and not COMES_OR_GOES.search(" ".join(lead[:2])):
        return item | {"weight": 0}  # only pay
    return item


BIG_PURCHASE = 1e6  # dollars. An insider's purchases on the open market in one report
FUND = re.compile(r"\b(?:L\.?L\.?C|L\.?P|Ltd|Fund|Capital|Partners|Management|Advisors|Holdings)\b", re.I)
MOST_ABOVE = 3  # a price this many times the last one is a mistake in the report, or of something else


def purchase(rows, row, companies, sizes, prices, tickers):
    """The item for an insider's report with large purchases, or None. rows are from insider_reports.read()."""
    number, _, company, _, _, when, link = row
    ticker = tickers.get(company)
    bought = [line for line in rows if line["code"] == "P" and line["shares"] and line["price"]]
    if ticker is None or any(line["code"] == "S" for line in rows) or any(line["issuer"] != company for line in rows):
        return None
    if not prices.get(ticker) or any(line["price"] > MOST_ABOVE * prices[ticker] or insider_reports.OTHER_SECURITY.search(line["security"] or "") for line in bought):
        return None
    amount = sum(line["shares"] * line["price"] for line in bought)
    if amount < BIG_PURCHASE:
        return None
    who = bought[0]["position"]
    if "10%" in who:
        who = "A large owner"
    elif who == "Director":  # a fund counts as a director when one of its people sits on the board
        who = "A fund with a seat on the board" if FUND.search(str(bought[0].get("owner"))) else "A director"
    else:
        who = "A top manager"
    text = f"${amount / 1e9:.1f} billion" if amount >= 1e9 else f"${amount / 1e6:.1f} million"
    return _filing("insider", number, "Insider Purchase", f"{who} of {short_name(companies[ticker])} bought {text} of its shares", ticker, 2 if sizes[ticker] >= MEDIUM else 1, when, link)


# ---------------------------------------------------------------- official reports


MATTERS_TO_ALL = re.compile(r"FOMC statement|^CPI |payroll employment|\bGDP\b|gross domestic product", re.I)
DECISION = "FOMC statement"


def official(xml, source):
    """The items of an official feed, in either of the two forms that they come in: the Fed, or an office that publishes economic figures."""
    out = []
    for entry in (item for item in ElementTree.fromstring(xml).iter() if item.tag in ("item", f"{ATOM}entry")):
        space = ATOM if entry.tag.startswith(ATOM) else ""
        read = lambda *names: next((" ".join(text.split()) for name in names if (text := entry.findtext(space + name))), "")
        link = entry.find(f"{ATOM}link").get("href", "") if space else read("link")
        try:
            when = pd.Timestamp(read("published")) if space else pd.Timestamp(email.utils.parsedate_to_datetime(read("pubDate")))
        except (ValueError, TypeError):
            continue
        title, words = read("title"), html.unescape(re.sub(r"<[^>]*>", " ", html.unescape(read("description", "content"))))
        if title and link.startswith("https://") and pd.notna(when):
            out.append({
                "id": link, "time": int(when.timestamp()), "kind": "official", "label": OFFICIAL_LABELS[source], "title": title, "source": source, "link": link, "tickers": [],
                "detail": _quoted(" ".join(words.split())) if len(words.strip()) > len(title) + 40 else "", "weight": 3 if MATTERS_TO_ALL.search(title) else 2,
            })
    return out


def decided(page):
    """What the Fed decided about its interest rate, from the page of its statement. An empty text where the sentence isn't found."""
    found = re.search(r"\b[Tt]he Committee (?:decided|voted) to [^.]*target range for the federal funds rate(?:[^.]|\.\d)*\.", plain(page))
    return f"“{found[0].strip()}”" if found and len(found[0]) <= QUOTE else ""


# ---------------------------------------------------------------- the list


def add(kept, found, now):
    """The saved items with new ones, newest first. An article is listed again when it is updated, and its first time counts."""
    first = {}
    for item in sorted([*kept, *found], key=lambda item: item["time"]):
        if now - DAYS * 24 * HOUR <= item["time"] <= now + HOUR:
            key = (item["source"], re.sub(r"\W", "", item["title"].lower())) if item["kind"] == "headline" else item["id"]
            first.setdefault(key, item)
    return sorted(first.values(), key=lambda item: -item["time"])[:MOST]


def _same(one, other):
    return one["kind"] == other["kind"] == "headline" and abs(one["time"] - other["time"]) <= SAME_TIME and news.same_story(one, other)


def _stories(items):
    """The items with each story once: from a leading publisher if one has it, and worth more when several do."""
    groups = []
    for item in items:
        group = next((group for group in groups if any(_same(item, other) for other in group)), None)
        groups.append([item]) if group is None else group.append(item)
    out = []
    for group in groups:
        best = max(group, key=lambda item: (item["weight"], item["source"] in news.LEADING, item["time"]))
        out.append(best | {"weight": best["weight"] + (len({item["source"] for item in group}) >= SEVERAL)})
    return out


def pick(items, count=SHOWN, now=None, country="us"):
    """The items to show together, newest first: what matters most and is new, each story once, with a mix of topics and sources."""
    now = now or pd.Timestamp.now(tz="UTC").timestamp()
    current = [item for item in items if item["time"] <= now + HOUR and not is_over(item, now, country) and not (item["kind"] == "headline" and SAYS_NOTHING.search(item["title"]))]
    chosen, used = [], {}
    limits = lambda item: ((("label", item["label"]), PER_LABEL + (item["label"] == STOCKS)), (("source", item["source"]), FROM_SEC if item["source"] == FILING else PER_SOURCE), *((("ticker", ticker), 1) for ticker in item["tickers"]))
    for item in sorted(_stories(current), key=lambda item: -(item["weight"] + item["time"] / FADE)):
        if len(chosen) < count and all(used.get(key, 0) < most for key, most in limits(item)):
            chosen.append(item)
            for key, _ in limits(item):
                used[key] = used.get(key, 0) + 1
    return sorted(chosen, key=lambda item: -item["time"])


# ---------------------------------------------------------------- the saved file


def pack(saved):
    return gzip.compress(json.dumps(saved, separators=(",", ":"), ensure_ascii=False).encode(), mtime=0)


def unpack(raw):
    saved = json.loads(gzip.decompress(raw))
    if not {"checked", "items"} <= saved.keys():
        raise ValueError("The feed is incomplete")
    return saved


def small(saved, country, now):
    """What an open page asks for: the items that Home would show now, and when the reporter last looked. Also {ticker: [profit per share, what was expected, link to the report]} for a day."""
    just_out = {one["ticker"]: [one.get("actual"), one.get("expected"), one["link"]] for one in outcomes.newest(saved.get("out", []), now) if one["ticker"] and one.get("expected") is not None} if country == "us" else {}
    return json.dumps({"checked": saved["checked"], "items": pick(saved["items"].get(country, []), SHOWN, now, country)} | ({"out": just_out} if just_out else {}), separators=(",", ":"), ensure_ascii=False).encode()


def read_local(path=LOCAL_FILE):
    try:
        return unpack(Path(path).read_bytes())
    except (OSError, ValueError, EOFError):
        return None


def read_remote(url=REMOTE_FILE):
    try:
        with market_files.open_file(url, news.TIMEOUT) as answer:
            return unpack(answer.read())
    except (OSError, ValueError, EOFError, KeyError):  # URLError and timeouts are OSErrors
        return None


_kept = background.Kept(read_remote, every=120)


def latest():
    """The newest saved copy: {checked, items: {country: items}}. Renewed in the background."""
    return _kept.current() or {"checked": 0, "items": {}}


def current(country="us"):
    """Every saved item for a country, newest first, or an empty list."""
    return latest()["items"].get(country, [])


def out():
    """What came out of results and reports in the past two weeks, newest first (outcomes.py)."""
    return latest().get("out", [])
