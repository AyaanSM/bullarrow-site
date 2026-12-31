"""What the SEC asked a company about its reports. No Streamlit, network or files.

The SEC reads every company's reports from time to time and sends its questions as a letter. Both the letters and the answers become public some
weeks after it has finished. docs/sec-letters.md has the rules and the counts.
"""

import re

SPACE = re.compile(r"\s+")
RE = re.compile(r"(?i)\bRe:\s*(.{0,600}?)(?:Dear |Ladies|To Whom|We have|This is to)")
REPORT = re.compile(r"(?i)\b(?:form )?(?:10-?K|10-?KT|20-?F|40-?F|10-?Q|8-?K|6-?K)(?:/A)?\b")
DEAL = re.compile(r"(?i)\b(?:S-\d+|F-\d+|registration|offering|1-A|form 10\b(?!-)|14A|14C|proxy|TO-|13E|14D|preliminary|tender|T-3|N-\d)")
DONE = re.compile(r"(?i)we have completed our review")
SKIPPED = re.compile(r"(?i)(?:have not reviewed and will not|not reviewed and will not|will not review|no review of|not conduct(?:ed)? a review)")
APART = 300  # days without a letter, after which the next one starts a new review

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
PAGE = re.compile(rf"(?:\n[^\n.?;:]{{0,60}}(?:Inc\.|Corp\.|Ltd\.|Co\.)?[ \t]*(?=\n)){{0,2}}\n\s*(?:{MONTHS})\s+\d{{1,2}},\s+\d{{4}}\s*\n\s*Page\s+\d+[^\n]*")
END = re.compile(r"(?i)\bIn closing, we|\bWe remind you that|\bPlease contact\b|\bYou may contact\b|\bSincerely\b|\bPlease direct (?:any )?questions|\bWe urge all persons|\bIf you have (?:any )?questions|\bYou can contact")
SENTENCE = re.compile(r"(?<=[.?])(?<!U\.S\.)(?<!No\.)(?<!Inc\.)(?<!Corp\.)(?<!e\.g\.)(?<!i\.e\.)\s+(?=[A-Z])")
USUAL = re.compile(r"(?i)we have (?:limited our|reviewed your|the following)|please respond to (?:this|these|the)|do not believe (?:our|a|the) comments?|after reviewing|unless we note otherwise|we may (?:ask|have)|better understand your disclosure|ten business days")
HEADINGS = re.compile(r"^.{0,320}, pages? [\dF-]+\s+(?=[A-Z])")
NUMBER = re.compile(r"(?m)^[ \t]*(\d{1,2})\.\s+(?=\S)")

# What a question is about, in the order in which it is looked for: {key: (its name, as a part of a sentence, why it matters, the words)}
TOPICS = {
    "measures": ("Its Own Profit Measures", "profit measures of its own", "Companies may show a profit that leaves out some costs. The SEC checks that the official figure is as easy to see.", r"non-?GAAP|Item 10\(e\)|Regulation G\b|adjusted EBITDA|adjusted net income|free cash flow"),
    "writedown": ("Write-Downs", "whether assets had lost value", "When something a company bought is worth less than its books say, it has to take a loss. The SEC asks why it did or didn't.", r"goodwill|impairment"),
    "loans": ("Loans", "its loans", "Investors should be able to see to whom a lender lends and how much may not come back.", r"real estate loans?|loan portfolio|allowance for (?:loan|credit)|loan loss|credit loss|non-?accrual|troubled debt"),
    "sales": ("How It Counts Sales", "how it counts sales", "When a sale is counted, and how much of it, decides the sales and profit of a year.", r"disaggregat\w+ [^.]{0,40}revenue|sources? of revenue|revenue recogni|ASC 606|performance obligation|ASC 605|recogni\w+ (?:of )?revenue"),
    "segments": ("Results by Business", "the results of its single businesses", "A company has to show how its single businesses do, so that a weak one can't hide behind a strong one.", r"reportable segment|operating segment|ASC 280|segment (?:profit|measure|information|disclos)"),
    "taxes": ("Taxes", "taxes", "Taxes can lift or sink a year's profit without any change in the business.", r"income tax|valuation allowance|effective tax|deferred tax"),
    "inventory": ("Inventory", "inventory", "Goods that don't sell lose value, which costs profit later.", r"inventor(?:y|ies)"),
    "reserves": ("Oil, Gas and Mineral Reserves", "reserves in the ground", "What lies in the ground decides what such a company is worth, and it is an estimate.", r"proved (?:undeveloped )?reserves|mineral (?:reserve|resource)|Industry Guide 7|S-K 1300|Item 130\d"),
    "controls": ("Checks on Its Accounts", "how its accounts are checked", "The company's bosses and its auditor have to confirm that the figures can be relied on.", r"internal control|disclosure controls|material weakness|Item 30[78] of|audit report|report of (?:your )?independent registered"),
    "sanctions": ("Business With Sanctioned Countries", "business with countries under US sanctions", "Such business can cost a company fines or its good name.", r"Sudan|Syria|state sponsors? of terrorism"),
    "climate": ("Climate", "climate risks", "The SEC asks what climate rules and weather cost the company.", r"climate"),
    "china": ("Business in China", "its business in China", "Rules in China can change what shareholders own and get.", r"\bPRC\b|China|HFCAA|Holding Foreign"),
    "cash": ("Cash and Debt", "cash and debt", "Investors should be able to see whether the money lasts and what its lenders demand.", r"liquidity|going concern|covenant|capital resources"),
}
OTHER = "Other Questions"
_FOUND = {key: re.compile(f"(?i){words}") for key, (*_, words) in TOPICS.items()}


def kind(text):
    """What a letter is: "asked" with questions about a report, "done" when the review ended, or None for anything else, such as a sale of shares."""
    flat = SPACE.sub(" ", text)
    about = found[1] if (found := RE.search(flat)) else flat[:700]
    if not REPORT.search(about) or DEAL.search(about) or SKIPPED.search(flat):
        return None
    return "done" if DONE.search(flat) else "asked"


def topic(text):
    """What a question is about. The first words count most, as the heading and the start name the matter."""
    found = [(match.start(), key) for key, words in _FOUND.items() if (match := words.search(text))]
    return min(found)[1] if found else ""


def questions(text):
    """[(topic, question)] of a letter. A letter with one question has no number."""
    text = PAGE.sub("\n", text.replace("\r", ""))
    greeting = re.search(r"\n\s*(?:Dear |Ladies)", text)
    text = text[greeting.end():] if greeting else text
    starts, wanted = [], 1
    for match in NUMBER.finditer(text):
        if int(match[1]) == wanted:
            starts.append(match)
            wanted += 1
    # What stands before the first number: the usual sentences and headings, or the first question itself, where its number slipped behind it
    body = text[:starts[0].start()] if starts else text[:end.start()] if (end := END.search(text)) else text
    said = [part for part in SENTENCE.split(SPACE.sub(" ", body))[1:] if not USUAL.search(part)]
    loose = HEADINGS.sub("", " ".join(said)).strip()
    loose = loose if ASKS.search(loose) and len(loose) > (120 if starts else 25) else ""
    if not starts:
        return [(topic(loose), loose)] if loose else []
    found = []
    for at, start in enumerate(starts):
        part = text[start.end():starts[at + 1].start() if at + 1 < len(starts) else len(text)]
        part = part[:end.start()] if at + 1 == len(starts) and (end := END.search(part)) else part
        part = SPACE.sub(" ", part).strip()
        part = f"{loose} {part}".strip() if not at else part
        last = max(part.rfind(mark) for mark in (". ", "? ", ".", "?"))  # what follows is the heading of the next question
        part = part[:last + 1] if last > 40 else part
        before = SPACE.sub(" ", text[max(0, start.start() - 140):start.start()]).rsplit(". ", 1)[-1]
        if len(part) > 25:
            found.append((topic(part) or topic(before), part))
    return found


ASKS = re.compile(r"(?i)\bplease\b|\btell us\b|\?|\bexplain\b|\brevise\b|\bexpand\b|\bprovide\b")


def tidy(text):
    """The apostrophes that the SEC's own text files lost: the Company s assets."""
    return re.sub(r"(?<=[A-Za-z]{2}) s (?=[a-z])", "'s ", text)


def cut(text, most):
    return text if len(text) <= most else text[:text.rfind(" ", 0, most)].rstrip(",;:") + " …"


def short(question, most=170):
    """What the SEC saw and what it wants to know, each in a sentence of its own where the question has both."""
    parts = SENTENCE.split(tidy(question))
    first = cut(parts[0], most)
    if ASKS.search(parts[0]):
        return cut(parts[0], 2 * most)
    asks = next((at for at, part in enumerate(parts) if ASKS.search(part)), None)
    return first if asks is None else f"{first}{' …' if asks > 1 and not first.endswith('…') else ''} {cut(parts[asks], most)}"


def reviews(letters):
    """[[letter, ...], ...] with the newest review first. letters are (day, kind, ...) of one company, days as pandas timestamps."""
    found = []
    for letter in sorted(letters, key=lambda one: one[0]):
        if not found or (letter[0] - found[-1][-1][0]).days > APART:
            found.append([])
        found[-1].append(letter)
    return [review for review in found[::-1] if any(one[1] == "asked" for one in review)]


def join(names):
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
