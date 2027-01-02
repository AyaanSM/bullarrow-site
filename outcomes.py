"""What came out of a company's results or of an economic report, beside what was expected. No Streamlit, no network and no file access.

fetch_feed.py asks Yahoo Finance for both figures. The actual one only counts once the company's or the office's own report has the same
number in it. Until then the site says that it is out, and links to that report. One entry:

    {"id", "kind": "results" or "report", "name", "ticker", "time", "link", "expected", "actual", "said"}

said holds what a company's report names per share, for as long as its actual figure isn't confirmed.
"""

import re

DAY = 86400  # seconds. So long is it "just out" on Home
KEEP = 15 * 86400  # seconds, for the Calendar
NEAR = 260  # letters between a figure and the words that say what it is
A_SHARE = re.compile(r"per\s+(?:diluted\s+|basic\s+|common\s+|ordinary\s+)*share|\bEPS\b|diluted", re.I)
AMOUNT = re.compile(r"(\()?\s*\$?\s*(?<![\d.,])(\d{1,3}(?:,\d{3})*\.\d\d)(?![\d%])\s*(\))?")
LOSS = re.compile(r"\bloss(?:es)?\b", re.I)
FELL = re.compile(r"\b(?:declin|decreas|fell|down|lost|contract|edged down)", re.I)
PERCENT = r"{}\s*(?:percent|%)"
# Where an office's own text has each figure: words that stand in the same sentence, words that don't, and how the figure is written
SAYS = {
    "Consumer Inflation Without": (r"less food and energy.*12 months|12 months.*less food and energy|less food and energy index \w+ [\d.]+ percent over the year", None, PERCENT),
    "Consumer Inflation": (r"all items index.*12 months|12 months.*all items index", r"less food and energy", PERCENT),
    "Producer Inflation": (r"final demand.*12 months|12 months.*final demand", r"less foods", PERCENT),
    "Jobs Report: Unemployment": (r"unemployment rate", None, PERCENT),
    "Jobs Report: Jobs": (r"nonfarm payroll employment|total payroll employment", None, "{}"),
    "Economic Growth": (r"annual rate", None, PERCENT),
    "New Unemployment Claims": (r"initial claims", None, "{}"),
}


IN_A_MONTH = re.compile(r"retail and food services sales for \w+ \d{4}[^$]*\$[\d.]+ billion, (?:(virtually unchanged)|(?:an? )?(up|down|increase of|decrease of) (\d+\.\d) percent) ?(?:\([^)]*\))?\*? from the previous month", re.I)
IN_A_YEAR = re.compile(r"Change From Month One Year Ago \w+ \d{4} ([+−-]?\d+\.\d)\s*%", re.I)  # the office's pages about the Fed's measure list the newest month first


def a_share(text):
    """The amounts that a company's report names per share, losses below zero."""
    found = set()
    for said in A_SHARE.finditer(text):
        around = text[max(0, said.start() - NEAR):said.end() + NEAR]
        for before, amount, after in AMOUNT.findall(around):
            value = float(amount.replace(",", ""))
            found |= {-value} if before and after else {value, -value} if LOSS.search(around) else {value}
    return sorted(found)


def confirms(said, actual):
    """Whether a company's report has this profit or loss per share."""
    return round(actual, 2) in said


def agrees(text, name, actual):
    """Whether an office's own text says the same number about this report. Yahoo counts jobs and claims in thousands."""
    if name.startswith("The Fed's Inflation"):
        newest = IN_A_YEAR.search(" ".join(text.split()))
        return bool(newest) and float(newest[1].replace("−", "-")) == round(actual, 1)
    if name.startswith("Retail Sales"):
        newest = IN_A_MONTH.search(" ".join(text.split()))
        return bool(newest) and (0 if newest[1] else float(newest[3]) * (-1 if newest[2].lower().startswith("d") else 1)) == round(actual, 1)
    rule = next((rule for start, rule in SAYS.items() if name.startswith(start)), None)
    if not rule:
        return False
    about, not_about, written = rule
    value = f"{round(abs(actual) * 1000):,}" if written == "{}" else f"{abs(actual):.1f}"
    figure = re.compile(r"(?<![\d.,])" + written.format(re.escape(value)) + r"(?!\d|[.,]\d)", re.I)
    for sentence in re.split(r"(?<=[a-z)%\d])\.\s+(?=[A-Z])", " ".join(text.split())):
        if re.search(about, sentence, re.I) and not (not_about and re.search(not_about, sentence, re.I)) and (at := figure.search(sentence)):
            before = sentence[:at.start()]
            if name.startswith(("Jobs Report: Unemployment", "New Unemployment")) or bool(FELL.search(before[-60:]) or re.search(r"[-−]$", before)) == (actual < 0):
                return True
    return False


def add(kept, found, now):
    """The entries with new ones. A figure that was confirmed stays, and so does the first time."""
    out = {one["id"]: one for one in kept if now - one["time"] <= KEEP}
    for one in found:
        before = out.get(one["id"], {})
        known = {name: before[name] for name in ("expected", "actual", "before", "time") if before.get(name) is not None}
        out[one["id"]] = one | known
    for one in out.values():
        if one.get("said") and not waits(one, now):
            one["said"] = []
    return sorted(out.values(), key=lambda one: -one["time"])


def newest(kept, now, seconds=DAY):
    return [one for one in kept if 0 <= now - one["time"] <= seconds]


def waits(one, now, most=2 * DAY):
    """Whether its figure is still looked for."""
    return one.get("actual") is None and now - one["time"] < most
