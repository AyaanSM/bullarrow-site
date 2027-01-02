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
NET, INTEREST = "RevenuesNetOfInterestExpense", ("InterestExpense", "InterestExpenseOperating")
RECENT = 4  # periods; what a company reports now decides how it is read
# Banks tag their total in many ways, but nearly all of them report these two parts of it.
BANK_REVENUE = ("InterestIncomeExpenseNet", "NoninterestIncome")
# Rent, premiums and interest are parts of revenue, so a "total" below one of them isn't the total.
PIECES = ("OperatingLeaseLeaseIncome", "PremiumsEarnedNet", "InterestIncomeExpenseNet")
REVENUE = pit.REVENUE + ("RegulatedAndUnregulatedOperatingRevenue", "RegulatedOperatingRevenue")
# Two lines that add up to total sales on the income statement itself, so they show which of two totals is on it.
PRETAX = "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"
SUMS = (
    ("CostsAndExpenses", "OperatingIncomeLoss"), ("CostsAndExpenses", PRETAX), ("BenefitsLossesAndExpenses", PRETAX), ("OperatingExpenses", "OperatingIncomeLoss"),
    ("CostOfRevenue", "GrossProfit"), ("CostOfGoodsAndServicesSold", "GrossProfit"), ("CostOfGoodsSold", "GrossProfit"),
)
SUM_TAGS = {tag for pair in SUMS for tag in pair} | set(INTEREST)
EXACT = 0.002  # how far such a sum may be from the total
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
    both = np.flatnonzero(both)[-RECENT:]  # older ones can be of a company that it merged with
    return bool((stated[both] >= contracts[both] * (1 - SAME_TOTAL)).all() and (stated[both] > contracts[both] * (1 + SAME_TOTAL)).any())


<<<<<<< HEAD
def _rounded_to(values):
    """How finely each figure is stated: to the million, to the hundred thousand or to the thousand. Sums are only off by rounding."""
    whole = np.nan_to_num(values)
    return np.select([whole % 1e6 == 0, whole % 1e5 == 0], [1e6, 1e5], 1e3)


=======
>>>>>>> origin/claude/project-thread-7v592g
def _proven(known, ends, measure, read):
    """{line: the periods in which the income statement's own lines add up to it}, looking only at periods with two different totals."""
    values = np.array(list(read.values()))
    low, high = np.fmin.reduce(values), np.fmax.reduce(values)
    apart = high > low * (1 + SAME_TOTAL)
    fits = {tag: np.zeros(len(ends), dtype=bool) for tag in read}
    for pair in SUMS if apart.any() else ():
        one, two = (np.array([measure(known.get(tag, []), end) if use else np.nan for end, use in zip(ends, apart)], dtype=float) for tag in pair)
        for tag, total in read.items():
<<<<<<< HEAD
            fits[tag] |= np.abs(one + two - total) <= np.minimum(EXACT * np.abs(total), 2 * _rounded_to(total))
=======
            fits[tag] |= np.abs(one + two - total) <= EXACT * np.abs(total)
>>>>>>> origin/claude/project-thread-7v592g
    return fits


def _last_stated(known, end, value):
    """The day of the newest report that gives this total for a period ending on that day, 0 if it was worked out."""
    return max((fact.filed for tag in REVENUE for fact in known.get(tag, []) if fact.val == value and abs(fact.end - end) <= pit.TOLERANCE), default=0)


def _differ(one, other):
    return np.abs(one - other) > SAME_TOTAL * np.fmax(np.abs(one), np.abs(other))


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
        return ((values < share * other) & (other > 0)).sum() >= 2  # not where both are below zero, which once dropped BGC's whole total

    series = {tag: by_period(tag) for tag in REVENUE}
    read = dict(series)
    # Molson Coors and Hasbro also tag sales before excise taxes or between their own parts as a total. The costs and the profit
    # beside them show which of two totals the statement is made of.
    proven = _proven(known, ends, measure, read)
    others = [(values, proven[tag], _differ(read[REVENUE[0]], values)) for tag, values in read.items() if tag != REVENUE[0]]
    for_it = sum((proven[REVENUE[0]] & np.logical_or.reduce([apart for _, _, apart in others])).tolist())
    # A proof from a newer report only says that the year was restated, as Jack Henry's was when it changed its line.
    against = sum(
        any(fits[at] and apart[at] and _last_stated(known, end, values[at]) <= _last_stated(known, end, read[REVENUE[0]][at]) for values, fits, apart in others)
        for at, end in enumerate(ends)
    )
    net, interest = read[NET], [by_period(tag) for tag in INTEREST]
    # Stifel and Jefferies state their sales before and after the interest they pay. What is left after it is the one we show for banks.
    after = [(net < read[REVENUE[0]]) & (np.abs(net + paid - read[REVENUE[0]]) <= 0.01 * read[REVENUE[0]]) for paid in interest]
    after_interest = np.logical_or.reduce(after)[-RECENT:].sum() >= 2
    set_aside = against > for_it or after_interest
    if set_aside:
        series[REVENUE[0]] = np.full(len(ends), np.nan)
    if after_interest:
        series[CONTRACTS] = np.full(len(ends), np.nan)  # a part of both totals
    stated, pieces = series[REVENUE[0]], [by_period(tag) for tag in PIECES]
    for tag, values in series.items():
        # A tag far below the stated total, or below one of its own pieces, covers one line of business.
        other_in_use = any(np.nansum(other) > 0 for other in series.values())
        unused = np.nansum(values) == 0 and other_in_use
        if unused or too_small(values, stated, PARTIAL) or any(too_small(values, p, 0.9) for p in pieces):
            series[tag] = np.full(len(ends), np.nan)
    # At equal coverage the order of REVENUE decides, which puts the stated total first.
    ordered = sorted(series.values(), key=lambda values: -np.isfinite(values).sum())
    if ordered[0] is not series[REVENUE[0]] and _is_whole(series[REVENUE[0]], series[CONTRACTS]):
        # Years without a stated total had nothing to add: the sales from contracts were all sales then. Only rent beside them
        # is added, where it makes up the difference in the other years. The total takes the
        # place of the contracts also where an older line has the most years.
        rent, with_rent = pieces[0], series[CONTRACTS] + pieces[0]
        beside = np.flatnonzero(np.isfinite(stated) & np.isfinite(with_rent))[-3:]
        explained = len(beside) > 1 and not _differ(stated, with_rent)[beside].any()
        whole = np.where(np.isfinite(stated), stated, np.where(explained & np.isfinite(rent), with_rent, series[CONTRACTS]))
        ordered = [whole if values is series[CONTRACTS] else values for values in ordered if values is not series[REVENUE[0]]]
    # The other source can leave out a part as well, such as the taxes in Centene's premiums. It doesn't count against the statement's own sums.
    if not _agrees(ordered[0][-last:], expected) and not for_it > against:
        ordered = [values for values in read.values() if _agrees(values[-last:], expected)][:1] + ordered
    total = ordered[0].copy()
    for other in ordered[1:]:
        ratio = other / np.where(total > 0, total, np.nan)
        ratio = ratio[np.isfinite(ratio)]
        if (np.abs(ratio - 1) <= AGREES).all():
            total = np.where(np.isfinite(total) | (other < 0) & (measure is yearly), total, other)  # a year below zero is a part (Mohawk 2014)
    if set_aside:
        # It is still the total of a period without any other, where the two were the same in the closest period that has both.
        both = np.flatnonzero(np.isfinite(total) & np.isfinite(read[REVENUE[0]]))
        for at in np.flatnonzero(np.isnan(total) & np.isfinite(read[REVENUE[0]])) if len(both) else ():
            near = both[np.abs(both - at).argmin()]
            if not _differ(total[near], read[REVENUE[0]][near]):
                total[at] = read[REVENUE[0]][at]
    # A year with a proof of its own is right whatever the others are, unless two different totals have one.
    right = np.array([np.where(fits, read[tag], np.nan) for tag, fits in proven.items()])
    low, high = np.fmin.reduce(right), np.fmax.reduce(right)
    other = ~_differ(low, high) & (_differ(low, total) | np.isnan(total)) & (high > 0)
    for at in np.flatnonzero(other):  # Kohl's stated 2017 again under new rules. The sums of the older report say nothing about that
        other[at] = np.isnan(total[at]) or _last_stated(known, ends[at], high[at]) >= _last_stated(known, ends[at], total[at])
    total = np.where(other, high, total)
    for i in range(1, len(total)):
        if total[i] == 0 and total[i - 1] > REAL_BUSINESS:
            total[i] = np.nan
    return total
