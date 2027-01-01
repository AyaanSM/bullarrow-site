"""What usually happened after a company's warning to the SEC: how many of 100 went bankrupt within two years. No Streamlit, network or files.

The rules are in docs/warning-odds.md. A warning is one of the kinds in SIGNS. Some of them can't be told from the SEC's item number, so
reason() reads the text of the filing.

It says how such companies did, not what one of them will do, and nothing about share prices.
"""

import html
import itertools
import re
from typing import NamedTuple

import numpy as np
import pandas as pd

YEARS_AFTER = 2
FIRST_YEAR = 2017
SMALLEST = 50e6  # total assets. Below it are mostly shells
BLANK_CHECK = "6770"  # the SEC's industry number of companies that only hold cash to buy another one
LARGE = 5e9  # total assets. Large companies cut jobs or file late far more often without being in trouble, so they are counted apart
EVERY, SMALLER, LARGER = "all", "smaller", "large"  # the groups that rates() counts
FEWEST_BANKRUPT = 10  # companies. With fewer, a rate would rest on too little to be shown
BANKRUPT = "bankrupt"
CAME, BROKE, UNREAD = "came", "bankruptcy", "unread"  # what else fetch_warnings.py notes about a company it checked: its late report came, a filing is about a bankruptcy, or one couldn't be opened
EVENT_COLUMNS = ["cik", "name", "filed", "sign", "url"]


class Sign(NamedTuple):
    name: str
    about: str  # after "The company"
    then: str  # a case in a sentence, after "companies that"


SIGNS = {
    "debt": Sign("Broke the Terms of Its Debt", "missed a payment or broke another term of its debt, so that a lender can ask for its money early.", "broke the terms of their debt"),
    "listing_price": Sign("Too Small for Its Exchange", "was told by its stock exchange that its share price, market value or equity is too low to stay listed.",
                          "were told that they are too small for their exchange"),
    "listing_late": Sign("Exchange Warned About a Late Report", "was told by its stock exchange that it can lose its listing because a report is missing.",
                         "were warned by their exchange about a late report"),
    "accounts": Sign("Past Accounts Can't Be Relied On", "said that figures it published before are wrong and shouldn't be used.", "said that their past accounts can't be relied on"),
    "auditor_left": Sign("Auditor Walked Away", "was told by its auditor that it resigns or won't continue.", "lost their auditor because it resigned"),
    "auditor_changed": Sign("Auditor Replaced", "chose another firm to check its accounts.", "replaced their auditor"),
    "late": Sign("Report Is Late", "told the SEC that a yearly or quarterly report won't be ready on time.", "said that a report would be late"),
    "layoffs": Sign("Job Cuts or Closures", "decided on job cuts or closures that cost it a large amount.", "announced large job cuts or closures"),
    "writedown": Sign("Write-Down of Assets", "said that something it owns is worth much less than its accounts showed.", "wrote down the value of their assets"),
}
FROM_ITEM = {"4.02": "accounts", "2.05": "layoffs", "2.06": "writedown", "1.03": BANKRUPT}
READ = {"2.04": "debt", "3.01": "listing", "4.01": "auditor"}  # the text says which kind
LATE_FORMS = ("NT 10-K", "NT 10-Q")

# What the text of a notice about the listing says. No warnings: the exchange reacts to a bankruptcy, or the company was bought.
_NO_WARNING = (r"chapter (?:11|7)|bankruptcy (?:code|court|petition)|(?:completion|consummation|closing|effective time|effectiveness) of the (?:\w+ ){0,3}"
               r"(?:merger|acquisition|transactions?|offer|combination|arrangement|redemption|liquidation)\b|form 25\b.{0,200}merger|merger sub")
# The kind that is mentioned first is what the notice is about. The board is no warning.
_LISTING = {
    "listing_late": r"timely fil|fail\w* to (?:timely )?file|not (?:yet |timely )?(?:been )?filed|5250\(c\)|802\.01e|delay\w* (?:in )?(?:filing|the filing)|delinquen\w+ (?:in )?(?:fil|report)|late filer|periodic (?:financial )?(?:filing|reporting) requirement",
    "listing_price": r"bid price|average closing (?:share |stock )?price|abnormally low|closing price of|\$1\.00|market value|market capitalization|(?:stock|share)holders.? equity|802\.01[bc]\b|5450\(|5550\(|1003\((?:a|f)\)|low price per share|low selling price",
    None: r"audit committee|compensation committee|independent director|majority.{0,20}independent|annual (?:general )?meeting|5605|5620|5608|303a",
}
_REGAINED = r"\bregained compliance|has (?:now )?(?:been )?cured|matter is now closed|(?:back in|returned to|now in) compliance|is now compliant"
_REPRIMAND = r"letter of reprimand"  # it broke a rule, such as asking its owners first, and the exchange closes the matter with that letter
_ONLY_WARRANTS = r"(?:delist|trading in|suspend) (?:of )?(?:the )?(?:company's )?(?:\w+ )?warrants\b.*(?:common (?:stock|shares)|ordinary shares)[^.]{0,160}(?:continue|unaffected|not affected|remain)"
_SHARES_TOO = r"delist (?:the )?(?:company's )?(?:class \w )?(?:common|ordinary) (?:shares|stock)|delist the company's securities"
_STILL_SHORT = r"\bcompany (?:is|was|had|has|remains?) (?:currently |still |fallen )*(?:not in|no longer in|out of|below|not regained) (?:compliance|the)[^.]{0,80}(?:continued listing|standard|criteri|rule)"  # the shares break the rules too, next to the warrants
_ONLY_IF = r"\b(?:if|once|unless|until|before|will|would|may(?! \d)|deemed|partially|not|unable|failed)\b.*"
_ASKED = r"\b(?:must|should|needs? to|(?:has|have|had) to|in order to|to be)\b.*"  # before the words that also stand where compliance is only asked for
_WARNED_AGAIN = r"no longer|\bnot (?:currently )?in compliance|determin\w+ to delist|not (?:yet )?regain|below|less than|fail\w* to|deficien"
# No warnings: the audit firm itself was bought or merged, or the change is about the auditor of a pension plan
_AUDITOR_BOUGHT = (r"(?:acquir\w+|purchas\w+) (?:[^\s.]+ ){0,8}(?:attest|audit practice|assets of \S+ (?:\S+ )?(?:cpa|llp|llc)|(?:accounting|audit) (?:firm|business))|attestation? business|combined (?:audit )?practice"
                   r"|(?:llp|p\.?c\.?|firm|company|cpas|llc|associates)\W{1,3}(?:\(\S.{0,40}\)\W{1,3})?(?:has |had )?(?:merged|combined|joined)\b|merger of (?:\S+ ){0,6}(?:llp|cpa)")
# The same when the firm resigned because of that, or handed the work to its own office in another country
_AUDITOR_MOVED = (r"acquir\w+,?[^.]{0,80} (?:certain|substantially all|all)(?: of the)? (?:\w+ )?assets|\bmerged (?:in)?to\b|asset purchase agreement"
                  r"|resign\w*[^.]{0,60}(pricewaterhousecoopers|deloitte|ernst & young|kpmg|bdo|grant thornton|rsm|forvis mazars)[^.]{0,220}appoint\w* \1")
_PLAN = r"(?:savings|retirement|401\(k\)|pension|stock purchase|profit sharing|thrift)[^.]{0,60}\bplan\b"
_LEFT = r"(?<!not )\bresign(?:ed|ation|ing|s)?\b|declin\w+ to (?:stand|be re)|(?:not|n.t) (?:to )?(?:stand|seek|be standing) (?:for )?re-?(?:election|appoint|engage)|will not (?:continue|stand)"


_DEBT_TITLE = r"triggering events? that accelerate.{0,120}?(?:arrangement|obligation)\b"
_TROUBLE = r"events? of default|\bdefault(?:ed|s)?\b|\bbreach(?:ed)?\b(?! or cyber)|not in compliance|non-?compliance|fail(?:ed|ure) to (?:pay|make|comply|satisfy|maintain|meet)|forbear|accelerat|amortization event|borrowing base deficien|receiver|demand\w* (?:\S+ ){0,2}(?:repay|payment)"
_NO_NOTICE = r"receiv|deficien|not in compliance|no longer (?:satisf|compl|meet)|(?:notified|informed|advised) the company|did not meet|fails? to"


MOST, SHORT = 5000, 900
_POINTS = r"(?:\b(?:in|under|to|and|or|of|see|by|with|this|such|same|per|above|below|both)|,|\()\s*[\"\u201c\u201d']?\s*$"  # what stands before an item that is only mentioned


def plain(page):
    """The words of a filing's web page, in small letters."""
    page = re.sub(r"(?is)<(script|style|ix:header)\b.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).replace("\u2019", "'").lower().strip()


def section(text, item):
    """What a filing says under one item number, up to MOST letters. All of it if the item isn't there or only points to another one."""
    heads = [head for head in re.finditer(r"item\s*(\d\.\d\d)", text) if not re.search(_POINTS, text[max(head.start() - 30, 0):head.start()])]
    start = next((head.start() for head in heads if head[1] == item), None)
    if start is None:
        return text[:MOST]
    told = text[start:min((head.start() for head in heads if head.start() > start), default=len(text))]
    points = re.search(r"by reference|(?:set forth|described|discussed|contained|included|disclosed|provided).{0,60}item\s*\d\.\d\d", told)
    return (told + " " + text if points and len(told) < SHORT else told)[:MOST]


def _fulfilled(sentence, mention):
    """Whether a sentence says that the company meets the rules again, and not that it would, must or didn't."""
    if "compliance" not in mention[0] and "compliant" not in mention[0]:
        return True  # the matter is closed or cured
    before = sentence[:mention.end()]
    return not re.search(_ONLY_IF + re.escape(mention[0]), before) and (mention[0] == "regained compliance" or not re.search(_ASKED + re.escape(mention[0]), before))


def _over(told):
    """Whether a notice says that the company meets the exchange's rules again, and names no new problem after that."""
    sentences = re.split(r"(?<=[a-z)\]”\"])[.;] (?=\S)", told)
    last = max((i for i, one in enumerate(sentences) if any(_fulfilled(one, mention) for mention in re.finditer(_REGAINED, one))), default=None)
    after = re.sub(r"(?:has|have) (?:resolved|cured) the [^.]{0,60}deficienc(?:y|ies)", " ", " ".join(sentences[last + 1:]) if last is not None else "")
    return last is not None and not re.search(_WARNED_AGAIN, after)


def auditor_moved(told):
    """Whether an auditor stopped only because another firm took it over, or its own office elsewhere goes on."""
    return bool(re.search(_AUDITOR_MOVED, told[:1500]))


def reason(item, text):
    """Which warning a filing under one of the items in READ is, or None if it is none."""
    told = section(text, item)
    if item == "2.04":
        told = re.sub(_DEBT_TITLE, " ", told)
        told = re.sub(r"accelerat\w+ (?:upon|following|after|on) (?:an|the occurrence of an?|any) events? of default as provided[^.;]*", " ", told)  # what the contract would allow
        told = re.sub(r"\bcustomary (?:\S+ ){0,6}events? of default[^.]*", " ", told)  # what a new loan's contract names
        told = re.sub(r"forward-looking.{0,1500}|unless [^.]{0,80}default[^.]*", " ", told)  # lists of risks name defaults that never happened
        return "debt" if re.search(_TROUBLE, told) else None  # else it paid notes back early, or let their owners swap them for shares
    if item == "4.01" and (re.search(_AUDITOR_BOUGHT, told) or re.search(_PLAN, told[:900])):
        return None
    if item == "4.01":
        left, sent_away = re.search(_LEFT, told), re.search(r"dismiss", told)
        return "auditor_left" if left and not (sent_away and sent_away.start() < left.start()) and not auditor_moved(told) else "auditor_changed"
    told = re.sub(r"par value,? (?:of )?\$[\d.]+", " ", told)
    if _over(told) or re.search(_REPRIMAND, told) or (re.search(_ONLY_WARRANTS, told) and not re.search(_SHARES_TOO + "|" + _STILL_SHORT, told)):
        return None
    if re.search(r"voluntar|transfer|dual list", told) and not re.search(_NO_NOTICE, told.split("transfer of listing", 1)[-1]):
        return None  # it moves to another exchange by choice
    first = {kind: mention.start() for kind, words in [*_LISTING.items(), ("none", _NO_WARNING)] if (mention := re.search(words, told))}
    kind = min(first, key=first.get) if first else None
    return None if kind == "none" else kind


def found(form, items):
    """The warnings and bankruptcies that a filing's form and item numbers tell of. Those whose text must be read come as their item number."""
    if form in LATE_FORMS:
        return ["late"]
    if form != "8-K":
        return []
    items = {item.strip() for item in str(items).split(",")}
    return [FROM_ITEM.get(item, item) for item in (*FROM_ITEM, *READ) if item in items]


def own_bankruptcies(events, wrong):
    """The events without the reports of a bankruptcy that wasn't the company's own. wrong lists them: data/not_bankrupt.csv."""
    listed = set(zip(wrong["cik"], wrong["filed"]))
    return events[[sign != BANKRUPT or (cik, filed) not in listed for cik, filed, sign in zip(events["cik"], events["filed"], events["sign"])]]


def cases(events, alive, last):
    """One row for each case: cik, year, sign ("none" without a warning), whether it was large and whether it went bankrupt.

    events has cik, filed and sign. alive has cik, year and large: the companies to count in that year. last is the newest day
    that the events cover.
    """
    events = events.assign(filed=pd.to_datetime(events["filed"])).sort_values("filed")
    broke = {cik: list(days) for cik, days in events[events["sign"].eq(BANKRUPT)].groupby("cik")["filed"]}
    warned = events[events["sign"].isin(SIGNS)]
    warned = warned.assign(year=warned["filed"].dt.year)
    first = warned.drop_duplicates(["cik", "year", "sign"])[["cik", "year", "sign", "filed"]].merge(alive, on=["cik", "year"])
    quiet = alive.assign(filed=pd.to_datetime(alive["year"].astype(str) + "-01-01"), sign="none")
    before = warned[["cik", "year"]].drop_duplicates().assign(year=lambda rows: rows["year"] + 1, warned=True)
    quiet = quiet.merge(before, on=["cik", "year"], how="left")
    quiet = quiet[quiet["warned"].isna()].drop(columns="warned")
    every = pd.concat([first, quiet], ignore_index=True)
    every = every[every["filed"] + pd.DateOffset(years=YEARS_AFTER) <= pd.Timestamp(last)]

    def outcome(row):
        days = broke.get(row.cik, [])
        if any(day <= row.filed for day in days):
            return None
        return any(day <= row.filed + pd.DateOffset(years=YEARS_AFTER) for day in days)
    every["bankrupt"] = [outcome(row) for row in every.itertuples()]
    every = every.dropna(subset="bankrupt")
    return every.assign(bankrupt=every["bankrupt"].astype(int))[["cik", "year", "sign", "large", "bankrupt"]].reset_index(drop=True)


def warned_by_year(events, alive):
    """year, companies (those counted in it) and warned (how many of them broke debt terms or became too small for their exchange)."""
    years = pd.to_datetime(events["filed"]).dt.year
    warned = events.assign(year=years)[events["sign"].isin(("debt", "listing_price"))].drop_duplicates(["cik", "year"]).merge(alive, on=["cik", "year"])
    table = pd.DataFrame({"companies": alive.groupby("year")["cik"].nunique(), "warned": warned.groupby("year")["cik"].nunique()}).fillna(0).astype(int)
    newest = pd.to_datetime(events["filed"]).max()
    if newest.month < 12:  # a year that has just begun would look like one with few warnings
        table = table[table.index < newest.year]
    return table.rename_axis("year").reset_index()


def likely_range(rows, draws=1000):
    """The middle 90% of the rates found when the companies are drawn again at random, each with all its cases."""
    each = rows.groupby("cik")["bankrupt"].agg(["sum", "size"]).to_numpy()
    picked = np.random.default_rng(1).integers(0, len(each), (draws, len(each)))
    totals = each[picked].sum(axis=1)
    return tuple(np.quantile(totals[:, 0] / totals[:, 1], [.05, .95]))


def rates(every):
    """One row for each group of companies and each sign, also "none": cases, companies, how many went bankrupt, the rate and its likely range."""
    rows = []
    groups = {EVERY: every, SMALLER: every[every["large"].eq(0)], LARGER: every[every["large"].eq(1)]}
    for group, sign in itertools.product(groups, (*SIGNS, "none")):
        own = groups[group][groups[group]["sign"].eq(sign)]
        if own.empty:
            continue
        low, high = likely_range(own)
        rows.append({"group": group, "sign": sign, "firstYear": own["year"].min(), "lastYear": own["year"].max(), "cases": len(own), "companies": own["cik"].nunique(),
                     "bankrupt": own["bankrupt"].sum(), "bankruptCompanies": own.loc[own["bankrupt"].eq(1), "cik"].nunique(),
                     "rate": own["bankrupt"].mean(), "low": low, "high": high})
    return pd.DataFrame(rows)
