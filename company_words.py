"""What a company does in one sentence, and what it sells, read from its newest yearly report to the SEC. Pure rules: no network, no Streamlit.

Wikipedia has a text about fewer than half of all companies. For the others the report itself says it best, in a sentence such as
"We are a manufacturer of building products". Which one that is, is found by its first words, in the part of the report called Business.
The sentence is the company's own, praise included, so a page has to say whose words they are.
"""

import io
import re
import xml.etree.ElementTree as ElementTree

import pandas as pd

import company_text

SHORTEST, LONGEST = 45, 210  # letters of a sentence
EARLY = 8  # sentences from the start in which it says what it makes or sells. Later ones speak of single parts
MOST_LINES = 90  # of the part Business that are read. What a company does stands at its start
START = re.compile(r"^(?:part i\b[\s,.|:-]*)?item\s*(?:1|4)\b\W*(?:business|description of business|information on the company|our business)", re.I)
NUMBER = re.compile(r"(?:part i\b[\s,.|:-]*)?item\s*(?:1|4)\b\W*", re.I)
DOES = (r"designs?|develops?|manufactures?|makes?|provides?|operates?|owns?|offers?|sells?|produces?|supplies|supply|distributes?|markets?|builds?|explores?|invests?|acquires?|leases?|engages?|"
        r"serves?|delivers?|creates?|runs?|specializes?|focus(?:es)?|insures?|lends?|mines?|discovers?|commerciali[sz]es?|publish(?:es)?|transports?|refines?|franchis(?:es|e)|conducts?|manages?")
WHO = r"(?:we|our company|the company|the bank|the trust|the partnership|the fund|the corporation|{})"
BETWEEN = r"(?:,? (?:together|along|through|including|and its|a|an|inc|formerly|either)\b[^,]{0,90},| and (?:its|our) (?:\w+ )?subsidiaries| \([^)]*\)|,)?"
IS = r"^{who}{between} (?:(?:is|are) (?:currently |primarily |principally |also |now )?(?:an?|the|one of|engaged|focused|dedicated|in the business)\b)"
ACTS = r"^{who}{between} (?:primarily |principally |currently |also )?(?:{does})\b"
BARE = re.compile(  # says what it is by law, or when, and not what it does
    r"incorporated (?:in|under|on)|organized (?:in|under|as)|was (?:formed|founded|incorporated)|emerging growth|smaller reporting|accelerated filer|registered under|shell company|"
    r"subject to|required to|exempt|foreign private issuer|dependent|disclos|this (?:annual )?report|form 10-k|form 20-f|listed on|traded on|nasdaq|\bnyse\b|stock exchange|party to|"
    r"fiscal year|\bact\b|our (?:website|employees)|human capital|equal opportunity|employer|item \d|holding company (?:and|with no|whose|that has no)|committed to|not (?:a|an|currently)\b|"
    r"competit|believe|may |will |could |\bdepend|no assurance|forward-looking|\bas of\b|approximately [\d,]+ (?:full|employees)|pursuant|blank check|controlled company|see “|see note|refer to", re.I)
BESIDE = re.compile(  # speaks of one thing among several, of how it sells, who owns it or where it sits
    r"\balso\b|\bhopes?\b|\bpatents?\b|trademark|tradename|\bsuch as supervisor|majority-owned|wholly[- ]owned|indirect subsidiary|headquartered in [^.]*\.$|conducts? (?:its|our|all|substantially)|"
    r"\b(?:this|these|those|such) (?:category|market|segment|products?|services?|business|area|growing)|(?:sell|market|distribute|offer|provide)s? (?:our|its) [^,]{0,50}?\b(?:through|directly|via|to)\b|"
    r"sales force|direct premiums|our dealership|\bcarrier based on|vulnerable|\btalent\b|an office\b|significant resources|market share|\bongoing\b|material assets|legal entity|due diligence|general partner of|(?:broadening|penetrating|expanding|growing) (?:our|the|its)|conducts? business|jurisdictions|operates? (?:its|our) business(?:es)? (?:through|as|under)|\b(?:reportable|business) segments?\b|manages? and reports?|manages? (?:its|our) business|\bfhlb\b|home loan bank|organization of professionals|distributions to|\bVIEs?\b|working[- ]capital|currently (?:distributes?|serves?)|standard of care|\bPRC subsidiar|solid reputation|on monetizing|series of contractual|significant differentiator|conducts? business through|(?:owns?|leases?|operates?) (?:our|its) (?:headquarters|facilit|office)|technical support|training designed|intellectual property|"
    r"\b(?:delaware|nevada|maryland|new york|florida|texas) (?:corporation|limited liability company|limited partnership)\.?$|"
    r"(?:has|have|organized into|through) (?:\w+ )?(?:reportable|operating) segments?\.$", re.I)
ASIDE = re.compile(r"\s*[(\[](?=[^)\]]*(?:“|”|\"|\bwe\b|\bcompany\b|nyse|nasdaq|collectively|together|formerly|f/k/a|or the))[^)\]]*[)\]]", re.I)
SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "RevenuesNetOfInterestExpense")
XBRL, DIMENSION = "{http://www.xbrl.org/2003/instance}", "{http://xbrl.org/2006/xbrldi}explicitMember"


def opening(text):
    """The first sentence of a text about a company, or "" if it is too long for one line or two."""
    found = company_text.sentences(text) if text else []
    first = found[0].strip() if found else ""
    return first if len(first) <= LONGEST else ""


def _of(name):
    """The ways a company writes its own name."""
    core = re.split(r",? (?:inc|corp|corporation|co|company|ltd|limited|plc|llc|lp|l\.p|holdings?|group|trust|bancorp|n\.v|s\.a|ag|se)\b", name, flags=re.I)[0].strip(" ,.")
    words = core.split()
    return rf"(?:the )?{re.escape(' '.join(words[:3]))}[\w&.,’' -]{{0,45}}?" if words else "we"


def business(lines):
    """The start of the part Business. Its heading also stands in the table of contents, so the one with the most text behind it counts."""
    lines = list(lines)
    for i in range(len(lines) - 1):  # some have the number and the title of a heading in two lines
        if NUMBER.fullmatch(lines[i]):
            lines[i], lines[i + 1] = f"{lines[i]} {lines[i + 1]}", ""
    starts = [i for i, line in enumerate(lines) if len(line) < 120 and START.search(line)]
    parts = [[line for line in lines[start + 1:start + MOST_LINES] if line] for start in starts]
    return max(parts, key=lambda part: sum(len(line) for line in part if len(line) > 150), default=[])


def own_words(lines, name):
    """The sentence that says what the company does, or "". One that says what it is comes before one that says what it makes or sells, which counts only near the start."""
    who = WHO.format(_of(name))
    kinds = [re.compile(pattern.format(who=who, between=BETWEEN, does=DOES), re.I) for pattern in (IS, ACTS)]
    said = []
    for line in business(lines):
        if len(line) >= SHORTEST and " | " not in line:
            said += [re.sub(r"\s+", " ", ASIDE.sub("", one)).replace(" ,", ",").strip() for one in company_text.sentences(re.sub(r"^(?:overview|general|introduction|our company|company overview|our business)[\s.:—–-]+(?=[A-Z])", "", line, flags=re.I))]
    for kind, among in zip(kinds, (said, said[:EARLY])):
        for one in among:
            if SHORTEST <= len(one) <= LONGEST and one.endswith(".") and not one.isupper() and kind.search(one) and not BARE.search(one) and not BESIDE.search(one):
                return one[0].upper() + one[1:]
    return ""


def _local(name):
    return (name or "").strip().rpartition(":")[2]


def _month_end(day):
    """The end of the month next to a day, as in the SEC's own tables of figures: September 26 and October 2 are both September 30."""
    day = pd.Timestamp(day)
    return int(f"{(day - pd.Timedelta(days=15)) + pd.offsets.MonthEnd(1) if day.day > 15 else day.replace(day=1) - pd.Timedelta(days=1):%Y%m%d}")


def sales_lines(xml, cik):
    """Every yearly sales figure in one report, of the whole company and of its parts, in the shape that sales_split.py reads."""
    root = ElementTree.parse(io.BytesIO(xml)).getroot()
    years, units = {}, {}
    for unit in root.iter(f"{XBRL}unit"):
        units[unit.get("id")] = "/".join(_local(measure.text) for measure in unit.iter(f"{XBRL}measure"))
    for context in root.iter(f"{XBRL}context"):
        start, end = context.findtext(f"{XBRL}period/{XBRL}startDate"), context.findtext(f"{XBRL}period/{XBRL}endDate")
        number = context.findtext(f"{XBRL}entity/{XBRL}identifier", "0").strip()
        if not (start and end and number.isdigit() and int(number) == cik and 340 <= (pd.Timestamp(end.strip()[:10]) - pd.Timestamp(start.strip()[:10])).days <= 380):
            continue
        parts = sorted((re.sub(r"^Statement|Axis$", "", _local(part.get("dimension"))), re.sub(r"Member$", "", _local(part.text))) for part in context.iter(DIMENSION))
        if any(axis == "LegalEntity" for axis, _ in parts):  # a subsidiary with figures of its own
            continue
        years[context.get("id")] = _month_end(end.strip()[:10]), "".join(f"{axis}={member};" for axis, member in parts) or None
    rows = {}
    for fact in root:
        tag, context = fact.tag.rpartition("}")[2], years.get(fact.get("contextRef"))
        if tag in SALES and context and (fact.text or "").strip():
            decimals = fact.get("decimals", "")
            exact = 99 if decimals == "INF" else int(decimals) if decimals.lstrip("-").isdigit() else -99
            key = tag, context[1], context[0], units.get(fact.get("unitRef"))
            if key not in rows or exact > rows[key][0]:
                rows[key] = exact, float(fact.text)
    lines = pd.DataFrame([(*key, value) for key, (_, value) in rows.items()], columns=["tag", "segments", "end", "uom", "value"])
    return lines[lines["uom"].eq("USD")].sort_values(["tag", "end"], ignore_index=True)
