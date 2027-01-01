"""Finds, in what a company files with the SEC, the sentence that says its own chief executive comes or goes.

The same item number (5.02) is used for directors, for other managers and for what they are paid, and most of these texts name
the chief executive somewhere. So this reads sentence by sentence, and leaves out what stands for somebody whose post doesn't
change, for another company's chief, and for a change that was told before. Checked by hand against the filings of the 1,919
US companies above $1 billion of five months in 2026.
"""

import re

import pandas as pd

CHIEF = r"(?:Co-)?(?:Chief Executive Officer|CEO)\b"
# The words that can stand between "as" and the post: other posts of the same person
POSTS = (r"(?:(?:Interim|Acting|Co-|Chair(?:man|woman|person)?|Vice|Executive|President|Director|Principal|Founder|member|of|the|Board|Directors|our|its|a|an|new|next|and|&|as|"
         r"\w+['’]s)[ ,]*|\((?:the )?“?\w+”?\)[ ,]*){0,14}")
STAYS = re.compile(
    rf"\b(?:continu\w+|remain\w*)\b[^.;]{{0,110}}?{CHIEF}|"
    rf"\b(?:advis[oe]r|assistant|report(?:s|ing)?|reports directly|counsel|responsibility|recommendation|input|support)\b[^.;,]{{0,30}}? (?:to|of|from|by)\b[^.;]{{0,60}}?{CHIEF}|"
    rf"\b(?:former|formerly|previously served|has served|had served|has been|served|serves|other than|determined by|including)\b(?:(?!Officer\b)[^.;]){{0,90}}?{CHIEF}", re.I)
ELSEWHERE = re.compile(rf"{CHIEF}(?: \([^)]*\))?(?:,? (?:and|&) (?:President|Director|Chair\w*))?,? (?:of|for|at) (?!the (?:Company|Corporation|Registrant|Bank|Trust|Firm|Partnership|General)|each|our|both)([A-Z][\w&.'’-]*|its|our|the [A-Z]\w*)", re.I)
A_PART = re.compile(r"(?:Chief Executive Officer|CEO)(?: \([^)]*\))?(?:,| [–—-])? (?!(?:President|Chair|Director|Principal|Chief|Executive|Interim|Mr|Ms|Dr|On|Effective|Transition|Succession)\b)[A-Z]")  # as in "CEO, Americas". Also leaves out "the CEO, Jane Doe"
TOLD_BEFORE = re.compile(
    r"^\W*(?:He|She) (?:has|had|served|was|is|joined|held|began)\b|^.{0,60}\bas (?:previously|reported|disclosed)\b|\$\d|"
    r"\b(?:current report on form 8-K|filed a form 8-K|original (?:filing|form)|prior report|prior to (?:his|her|joining)|absence|clawback|arrangements? or understandings?|named executive officers|employment agreement|offer letter|"
    r"consulting agreement|compensation committee|contingent on|in connection with (?:his|her|the|their|such|\w+\. \w+['’]s) (?:appointment|promotion|return|transition))\b", re.I)
COMES = re.compile(
    rf"\b(?:appoint(?:ed|s|ment)?|named|names|elect(?:ed|s)|promot(?:ed|es|ion)|succe(?:ed|eds|eded|eding)|selected|assum(?:e|es|ed)|becom(?:e|es)|became)\b[^;]{{0,400}}?"
    rf"\b(?:as|to|to serve as|positions? of|roles? of)\s+{POSTS}{CHIEF}|\bwill become\s+{POSTS}{CHIEF}", re.I)
LEAVES_THE_POST = re.compile(
    rf"\b(?:retir(?:e|es|ed|ement|ing)|resign(?:s|ed|ation|ing)?|step(?:s|ped|ping)? down|depart(?:s|ed|ure|ing)?|transition(?:s|ed|ing)?|ceas(?:e|es|ed|ing)(?: to serve| serving| to be)?|terminat(?:ed|ion)|separat(?:ed|ion)|passed away|died)\b[^;.]{{0,60}}?\b(?:as|from|of)\b\s+"
    rf"(?:(?:his|her|the|their|such)\s+)?(?:(?:current\s+)?(?:roles?|positions?|posts?|service|duties)\s+(?:as|of)\s+)?{POSTS}{CHIEF}", re.I)
THE_CHIEF_LEAVES = re.compile(
    rf"{CHIEF}[^;]{{0,170}}?\b(?:retir(?:e|es|ed|ing)|resign(?:s|ed|ing)?|step(?:ped|ping)? down|depart(?:ed|ing)?|terminated|passed away|died)\b(?!\s+(?:as|from)\s+(?:his|her|the|a|our)?\s*(?:Board|director|member|chair|President\b(?! and)))", re.I)
HEADING = re.compile(r"^.*?Compensatory Arrangements? of Certain Officers\.?\s*(?:\(\w\)\s*)*", re.I | re.S)
ENDS = re.compile(r"(?<!\bInc)(?<!\bCorp)(?<!\bCo)(?<!\bLtd)(?<!\bNo)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)(?<!\bJr)(?<!\bSr)(?<!\bU\.S)(?<!\b[A-Z])[.](?=\s+[A-Z“\"(•]|\s*$)")
DATE = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, 20\d\d")
POINT, GOES_ON = "\ue000", "\ue001"
FIRST = 8  # sentences. After them come the lives of the people named and their pay
JUST_NOW = pd.Timedelta(days=12)  # a company has four business days to report a change


def sentence(found, name, day):
    """The sentence that says so, or None. found is the filing's text under item 5.02, day when it was filed."""
    if HEADING.match(found[:400]):
        found = HEADING.sub("", found, count=1)
    # The point of an initial ends no sentence, and "; and" no list. Signs of their own stand for both until the end
    found = re.sub(r"\b([A-Z])\.(?= [A-Z])", "\\1" + POINT, found[:3500]).replace("; and ", GOES_ON + " and ")
    own = re.sub(r"\W.*", "", name).lower()
    for one in ENDS.split(found)[:FIRST]:
        dates = [pd.Timestamp(date) for date in DATE.findall(one)]
        if TOLD_BEFORE.search(one) or dates and max(dates) < pd.Timestamp(day) - JUST_NOW:
            continue
        left = A_PART.sub(" ", ELSEWHERE.sub(lambda match: match[0] if match[1].lower().startswith(own) else " ", STAYS.sub(" ", one)))
        if any(rule.search(left) for rule in (COMES, LEAVES_THE_POST, THE_CHIEF_LEAVES)):
            return re.sub(r"^(?:\W*\(\w\))*\W*(?=\w)", "", one).strip().replace(POINT, ".").replace(GOES_ON, ";") + "."
    return None
