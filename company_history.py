"""Finds a company's fiscal years and its total revenue in SEC filings. statements.py builds on it.

Pure logic: no Streamlit, no network, no file access. The input is the tidy table that
point_in_time.tidy_facts() makes from the SEC's companyfacts JSON.

This is a view of the past as it is known today, so restated years use the restated number. That
is right for reading a trend and wrong for a backtest, which must use point_in_time.snapshot().

Known gaps, which are also listed in the app:
- Companies that don't file US GAAP numbers in dollars have no history here.
- A period is left blank when a company used an unusual tag, rather than guessed.
- After a change of fiscal year end, only the years since the change are shown.
"""

import numpy as np

import point_in_time as pit

YEARS = 12
EARLY = 250  # days; a year's figure is normally repeated only in the next annual report
REAL_BUSINESS = 5e7  # dollars; sales this large don't fall to exactly zero, so a zero is a filing mistake
PARTIAL = 0.5  # a revenue tag below this share of the total covers only part of the business
AGREES = 0.2  # two revenue tags within this much of each other measure the same thing
SAME_TOTAL = 0.02  # two sources that state the same total differ by less than this
CONTRACTS = "RevenueFromContractWithCustomerExcludingAssessedTax"
RECENT = 4  # periods; what a company reports now decides how it is read
# Banks tag their total in many ways, but nearly all of them report these two parts of it.
BANK_REVENUE = ("InterestIncomeExpenseNet", "NoninterestIncome")
# Rent, premiums and interest are parts of revenue, so a "total" below one of them isn't the total.
PIECES = ("OperatingLeaseLeaseIncome", "PremiumsEarnedNet", "InterestIncomeExpenseNet")
REVENUE = pit.REVENUE + ("RegulatedAndUnregulatedOperatingRevenue", "RegulatedOperatingRevenue")
# The tags that show when a fiscal year ends, besides revenue itself.
TAGS = set(REVENUE + BANK_REVENUE + PIECES + pit.NET_INCOME + pit.OPERATING_INCOME + pit.OPERATING_CASH + pit.CAPEX)


def _is_year(fact):
    return fact.start is not None and 350 <= fact.end - fact.start <= 380


def fiscal_year_ends(known):
    """Day counts of the fiscal year ends, newest first, one year apart without gaps.

    Some companies, mostly utilities, also report twelve months ending in each quarter. A real
    fiscal year starts on the same day as a six or nine month year-to-date period.
    """
    facts = [fact for tag in TAGS for fact in known.get(tag, []) if fact.start is not None]
    years = {(fact.start, fact.end) for fact in facts if _is_year(fact)}
    year_starts = {fact.start for fact in facts if 170 <= fact.end - fact.start <= 290}
    confirmed = {end for start, end in years if start in year_starts}
    candidates = sorted(confirmed or {end for _, end in years}, reverse=True)
    every_end = sorted({end for _, end in years}, reverse=True)
    ends = candidates[:1]
    while ends and len(ends) < YEARS:
        before = [end for end in every_end if 350 <= ends[-1] - end <= 380]
        if not before:
            break
        # Prefer an end date confirmed as a fiscal year, then the one closest to a year earlier.
        ends.append(min(before, key=lambda end: (end not in confirmed, abs(ends[-1] - end - pit.YEAR))))
    return ends


def drop_mislabeled(facts):
    """Remove quarterly figures that a later quarterly report labels as the full year.

    They show up as a "restatement" filed within months that changes the figure by more than half.
    """
    facts = facts.sort_values("filed", kind="stable", ignore_index=True)
    period = facts.groupby(["tag", "start", "end"])
    first_filed, first = period["filed"].transform("first"), period["val"].transform("first")
    early = (facts["filed"] - first_filed).dt.days.between(1, EARLY)
    is_year = (facts["end"] - facts["start"]).dt.days.between(350, 380)
    return facts[~(is_year & early & ((facts["val"] - first).abs() > first.abs() / 2))]


def yearly(facts, end):
    match = [fact.val for fact in facts if _is_year(fact) and abs(fact.end - end) <= pit.TOLERANCE]
    return match[-1] if match else np.nan


def _agrees(values, expected):
    """True when the values add up to the expected total, give or take 2%."""
    return bool(expected and expected > 0 and abs(np.sum(values) / expected - 1) <= SAME_TOTAL)


def _is_whole(stated, contracts):
    """True when the stated total holds the sales from contracts with customers and more, such as rent, interest or royalties.

    Pfizer's total has its share of partners' sales, MercadoLibre's the interest on its loans. A total that
    is missing in the newest period, or below its own part in one, is more likely a filing mistake.
    """
    both = np.isfinite(stated) & np.isfinite(contracts) & (contracts > 0)
    if not np.isfinite(stated[-1]) or both.sum() < 2:
        return False
    return bool((stated[both] >= contracts[both] * (1 - SAME_TOTAL)).all() and (stated[both] > contracts[both] * (1 + SAME_TOTAL)).any())


def revenue_series(known, ends, measure=yearly, expected=None, last=1):
    """Total revenue for each period end, blank where only part of it can be read.

    measure reads one tag's total for the period ending on a day: a fiscal year unless told otherwise.

    Tags measure different things, such as sales before or after excise taxes. Switching between them
    would look like growth, so one tag supplies the whole series and others only fill its gaps.

    expected is the total of the last periods from another source, and last is how many periods it covers. If the tag that
    would be chosen misses it and another one matches it, the other one supplies the series.
    """
    def by_period(tag):
        return np.array([measure(known.get(tag, []), end) for end in ends], dtype=float)

    bank = sum(by_period(tag) for tag in BANK_REVENUE)
    if np.isfinite(bank[-RECENT:]).all():
        return bank  # older periods without both parts stay blank

    def too_small(values, other, share):
        """More than one year far below another figure. A single year is more likely a filing mistake."""
        return (values < share * other).sum() >= 2

    series = {tag: by_period(tag) for tag in REVENUE}
    read = dict(series)
    stated, pieces = series[REVENUE[0]], [by_period(tag) for tag in PIECES]
    for tag, values in series.items():
        # A tag far below the stated total, or below one of its own pieces, covers one line of business.
        other_in_use = any(np.nansum(other) > 0 for other in series.values())
        unused = np.nansum(values) == 0 and other_in_use
        if unused or too_small(values, stated, PARTIAL) or any(too_small(values, p, 0.9) for p in pieces):
            series[tag] = np.full(len(ends), np.nan)
    # At equal coverage the order of REVENUE decides, which puts the stated total first.
    ordered = sorted(series.values(), key=lambda values: -np.isfinite(values).sum())
    if ordered[0] is series[CONTRACTS] and _is_whole(series[REVENUE[0]], series[CONTRACTS]):
        # Years without a stated total had nothing to add: the sales from contracts were all sales then.
        whole = np.where(np.isfinite(series[REVENUE[0]]), series[REVENUE[0]], series[CONTRACTS])
        ordered = [whole] + [values for values in ordered if values is not series[REVENUE[0]]]
    if not _agrees(ordered[0][-last:], expected):
        ordered = [values for values in read.values() if _agrees(values[-last:], expected)][:1] + ordered
    total = ordered[0].copy()
    for other in ordered[1:]:
        ratio = other / np.where(total > 0, total, np.nan)
        ratio = ratio[np.isfinite(ratio)]
        if (np.abs(ratio - 1) <= AGREES).all():
            total = np.where(np.isfinite(total), total, other)
    for i in range(1, len(total)):
        if total[i] == 0 and total[i - 1] > REAL_BUSINESS:
            total[i] = np.nan
    return total
