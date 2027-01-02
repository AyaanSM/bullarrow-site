"""Income statement, balance sheet and cash flow of one company, period by period, from its SEC filings.

Pure logic: no Streamlit, no network, no file access. The input is the tidy table that
point_in_time.tidy_facts() makes from the SEC's companyfacts JSON. statement_tables.py turns the result
into the tables on the stock page.

This is a view of the past as it is known today, so restated periods use the restated number. That is
right for reading a trend and wrong for a backtest, which must use point_in_time.snapshot().

Assumptions and known gaps:
- Companies choose their own tags. Each item tries several common ones and stays blank when none fits.
- Annual reports leave out the fourth quarter, so it is the year less the first nine months.
- Some companies, such as PepsiCo, have three quarters of 12 weeks and one of 16 or 17. They are shown as reported.
- Interest, tax and depreciation can come from another tag in one period than in the next.
- Earnings per share are the diluted figure the company reports. A quarter or twelve months without one of its own is
  worked out from the periods around it, and only when that isn't possible is profit divided by shares.
- Total sales can be checked against the price provider's figure, which decides between two tags that disagree.
- Per-share figures are adjusted for splits by finding share counts that a later filing restated.
"""

import numpy as np
import pandas as pd

import company_history as history
import point_in_time as pit

QUARTERS = 13
MAX_AGE = 550  # days; a last report older than this means the company stopped filing
MILLION = 1e6
LONGEST_QUARTER = 125  # days; 17 weeks and a little room
LONGEST_GAP = 220  # days between two quarters of a company that moved its fiscal year, as up to four months belong to neither
ROOM = 0.01  # of total assets, for rounding
SAME_EPS = 0.03, 0.1  # dollars and a share: two ways to work out earnings per share that are closer than one of these agree
FOUR_QUARTERS = (245, 295)  # days from the end of the first of four quarters in a row to the end of the last
RESTATED = 0.05  # a bigger change to last year's months means that the company sold or bought a business
MOVED = 0.25  # the same for cash flows, where small amounts often move from one line to another
ONE_CLASS = 5  # a company with this many times the shares its reports count has several classes, and they count only one
FEWER_SHARES = 0.45  # nobody buys back more than half of the shares in a year. It is a reverse split we can't see, or another company
NEW_SHARES = 2.5  # above this change in the number of shares, earnings per share of parts of a year can't be added
SPLIT_MATCH = 0.004  # restated share counts are rounded, so a ratio only comes close to the split
SPLITS = sorted({n for n in range(2, 51)} | {1.5, 2.5, 1.25} | {1 / n for n in range(2, 51)})

# Totals over a period. Tags run from most to least standard.
FLOWS = {
    "operatingIncome": pit.OPERATING_INCOME,
    "costOfSales": ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold",
                    "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"),
    "research": ("ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"),
    "selling": ("SellingGeneralAndAdministrativeExpense",),
    "depreciation": ("DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
                     "DepreciationAndAmortization", "DepreciationAmortizationAndOther"),
    "interest": ("InterestExpense", "InterestExpenseNonoperating", "InterestAndDebtExpense", "InterestExpenseDebt",
                 "InterestExpenseOperating"),
    "pretax": (
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    ),
    "tax": ("IncomeTaxExpenseBenefit",),
    "netIncome": pit.NET_INCOME,
    "commonIncome": ("NetIncomeLossAvailableToCommonStockholdersDiluted", "NetIncomeLossAvailableToCommonStockholdersBasic"),
    "netInterestIncome": ("InterestIncomeExpenseNet",),
    "operatingCash": pit.OPERATING_CASH,
    "investingCash": ("NetCashProvidedByUsedInInvestingActivities", "NetCashProvidedByUsedInInvestingActivitiesContinuingOperations"),
    "financingCash": ("NetCashProvidedByUsedInFinancingActivities", "NetCashProvidedByUsedInFinancingActivitiesContinuingOperations"),
    "stockPay": ("ShareBasedCompensation",),
    "capitalSpending": (*pit.CAPEX, "pooled"),  # one tag for the whole period where that works
    "acquisitions": ("PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesAndInterestInAffiliates",
                     "PaymentsToAcquireBusinessesGross"),
    "dividends": ("PaymentsOfDividends", "PaymentsOfDividendsCommonStock", "PaymentsOfOrdinaryDividends",
                  "PaymentsOfDividendsCommonStockAndPreferredStock"),
    "buybacks": ("PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"),
}
# Lines that name only a part of the spending on equipment. At many companies one of them is all there is, at others the
# total has a name of the company's own, and then it says far too little.
PARTIAL_SPENDING = {"PaymentsForCapitalImprovements", "PaymentsForConstructionInProcess", "PaymentsToAcquireOtherProductiveAssets",
                    "PaymentsToAcquireOtherPropertyPlantAndEquipment", "PaymentsToAcquireOilAndGasProperty"}
COSTS = ("costOfSales", "research", "selling", "depreciation")
MOST_LEFT_OUT = 0.2  # of the spending on equipment. A line that leaves out more doesn't stand for the total
# Used when the total has no tag of its own. The first part has to be there, the second is added if it is.
PARTS = {
    "depreciation": ("Depreciation", "AmortizationOfIntangibleAssets"),
    "selling": ("GeneralAndAdministrativeExpense", "SellingAndMarketingExpense"),
}
# A "total" below this share of depreciation alone is itself only a part: Intel named a part of its amortization so from 2015 to
# 2019, $200 million beside $9,204 million of depreciation. Further apart than the second number, one of the two is in the wrong units.
# Depreciation above the third number, as a share of sales, is more often the total of all past years. Then neither is trusted.
LEAST_OF_A_PART, UNITS_APART, MOST_OF_SALES = 0.8, 100, 0.5
CASH = ("CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "CashAndDueFromBanks", "Cash")
# Amounts on one day.
BALANCES = {
    "assets": ("Assets",),
    "equity": pit.EQUITY,
    "currentAssets": ("AssetsCurrent",),
    "currentLiabilities": ("LiabilitiesCurrent",),
    "cash": CASH,
    "receivables": ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent", "AccountsAndOtherReceivablesNetCurrent",
                    "AccountsNotesAndLoansReceivableNetCurrent", "AccountsReceivableNet"),
    "inventory": ("InventoryNet", "InventoryNetOfAllowancesCustomerAdvancesAndProgressBillings",
                  "InventoryFinishedGoodsNetOfReserves"),
    "property": ("PropertyPlantAndEquipmentNet",
                 "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization",
                 "PublicUtilitiesPropertyPlantAndEquipmentNet", "RealEstateInvestmentPropertyNet"),
    "goodwill": ("Goodwill",),
    "intangibles": ("IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"),
    "leased": ("OperatingLeaseRightOfUseAsset",),
    "construction": ("ConstructionInProgressGross",),
    "shortInvestments": ("MarketableSecuritiesCurrent", "ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
                         "AvailableForSaleSecuritiesCurrent", "DebtSecuritiesCurrent",
                         "DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent", "HeldToMaturitySecuritiesCurrent",  # the first is Nike's since 2022
                         "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLossCurrent", "OtherShortTermInvestments"),
    "longInvestments": ("MarketableSecuritiesNoncurrent", "LongTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesNoncurrent",
                        "AvailableForSaleSecuritiesNoncurrent", "DebtSecuritiesAvailableForSaleExcludingAccruedInterestNoncurrent",
                        "HeldToMaturitySecuritiesNoncurrent", "EquityMethodInvestments"),
    "allInvestments": ("Investments",),
    "loans": ("FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
              "LoansAndLeasesReceivableNetReportedAmount", "LoansAndLeasesReceivableNetOfDeferredIncome"),
    "payables": ("AccountsPayableCurrent", "AccountsPayableTradeCurrent", "AccountsPayableAndAccruedLiabilitiesCurrent", "AccountsPayableAndOtherAccruedLiabilitiesCurrent",
                 "AccountsPayableCurrentAndNoncurrent"),
    "deposits": ("Deposits",),
    "minority": ("MinorityInterest",),
    "liabilities": ("Liabilities",),
}
PARTS_OF_ASSETS = ("currentAssets", "cash", "receivables", "inventory", "property", "goodwill", "intangibles", "leased", "shortInvestments", "longInvestments", "allInvestments", "loans")
# Paid-in capital is one line at some companies and two at others.
PAID_IN = ("CommonStocksIncludingAdditionalPaidInCapital",)
PAID_IN_PARTS = (("CommonStockValue",), ("AdditionalPaidInCapital", "AdditionalPaidInCapitalCommonStock"))
TAGS = (
    history.TAGS | history.SUM_TAGS | {*PARTS["depreciation"], *PARTS["selling"], *PAID_IN, *PAID_IN_PARTS[0], *PAID_IN_PARTS[1]}
    | set(pit.EPS + pit.EPS_CONTINUING)
    | set(pit.DEBT_TAGS + pit.DEBT_SIGNS + pit.INTEREST + pit.BORROWING + pit.DILUTED_SHARES)
).union(*FLOWS.values(), *BALANCES.values()) - {"pooled"}
YEAR, QUARTER, LATEST = "year", "quarter", "ttm"
COLUMNS = ["kind", "periodEnd", "isBank", "revenue", *FLOWS, *BALANCES, "paidIn", "debt", "shares", "eps", "epsContinuing"]


# ---------------------------------------------------------------- reading one figure


def quarter(facts, end):
    """Total for the three months ending on the day, or NaN.

    Cash flows are reported for the year to date, and the fourth quarter isn't reported at all, so it can
    also be the difference between two totals that start on the same day.
    """
    ending = [f for f in facts if f.start is not None and abs(f.end - end) <= pit.TOLERANCE]
    for fact in ending:
        if 75 <= fact.end - fact.start <= 105:
            return fact.val
    for total in ending:
        for before in facts:
            if before.start is not None and abs(before.start - total.start) <= pit.TOLERANCE and 75 <= total.end - before.end <= 105:
                return total.val - before.val
    # Only when no ordinary quarter fits: the long quarter of a company that divides its year into 12, 12, 12 and 16 weeks.
    # It has whole weeks, unlike the first months of a company that was just formed.
    for total in ending:
        if 105 < total.end - total.start <= LONGEST_QUARTER and (total.end - total.start + 1) % 7 == 0:
            return total.val
        for before in facts:
            long = 105 < total.end - before.end <= LONGEST_QUARTER and (total.end - before.end) % 7 == 0
            if long and before.start is not None and abs(before.start - total.start) <= pit.TOLERANCE:
                return total.val - before.val
    return np.nan


def fix_fourth_quarters(known):
    """Some annual reports label the full year's figure as the last three months. Label it as the year again.

    It shows when a quarter equals the year exactly, or when a quarter's sales are above the nine months before. Unless the
    two add up to a year that is stated as well: Tesla sold more in the last quarter of 2012 than in the three before.
    A year that is stated is never replaced: if the two don't add up to it, the quarter is left out, as for Carpenter in 2023.
    """
    fixed = {}
    for tag, facts in known.items():
        periods = [f for f in facts if f.start is not None]
        annual = {(f.end, f.val) for f in periods if 350 <= f.end - f.start <= 380 and f.val}
        stated = {end for end, _ in annual}
        nine = {f.end: f for f in periods if 255 <= f.end - f.start <= 290}
        kept = []
        for fact in facts:
            if fact.start is not None and 75 <= fact.end - fact.start <= 105:
                before = next((nine[day] for day in range(fact.start - 4, fact.start + 3) if day in nine), None)
                if before and (fact.end, fact.val) in annual:
                    continue
                if before and tag in history.REVENUE and fact.val > before.val > 0 and not any(end == fact.end and abs(val - before.val - fact.val) <= .01 * val for end, val in annual):
                    if fact.end in stated:
                        continue
                    fact = fact._replace(start=before.start)
            kept.append(fact)
        fixed[tag] = kept
    return fixed


def before_changes(facts, year_end, date):
    """What was known on the date, with the last fiscal year's parts as they stood when its annual report came out.

    After selling a business a company restates last year's quarters, while the year itself stays as it was until the next
    annual report. Taking restated months from the old year would count the business that was sold as if it were still there.
    """
    known = pit.known_on(facts, date)
    versions = {}
    for tag, rows in known.items():
        year = next((f for f in reversed(rows) if f.start is not None and 350 <= f.end - f.start <= 380 and abs(f.end - year_end) <= pit.TOLERANCE), None)
        changed = year and any(f.start is not None and f.filed > year.filed and year.start - pit.TOLERANCE <= f.start and f.end < year.end for f in rows)
        if not changed:
            continue
        if year.filed not in versions:
            versions[year.filed] = pit.known_on(facts, pd.Timestamp.fromordinal(year.filed) + pd.Timedelta(days=1))
        then = {(f.start, f.end): f for f in versions[year.filed].get(tag, [])}
        inside = lambda f: f.start is not None and year.start - pit.TOLERANCE <= f.start and f.end < year.end  # noqa: E731
        known[tag] = [then.get((f.start, f.end), f) if inside(f) else f for f in rows]
    return known


def same_basis(whole, before, whole_changed):
    """True if only the months before were restated, and a report after that gave the whole again without a change.

    Agilon Health's annual report for 2023 was without the business it had sold, and the nine months followed a year later.
    """
    return not whole_changed and whole.filed >= before.filed


def first_versions(facts, known, year_end):
    """known with an older year as its own annual report gave it, where only the year or only its first nine months were restated.

    Crown Castle sold a business and restated 2023 as a year, but not the nine months. Their difference was a fourth quarter with
    sales below zero.
    """
    year = pd.Timestamp.fromordinal(year_end)
    near = facts[facts["start"].notna() & facts["end"].between(year - pd.Timedelta(days=pit.YEAR), year + pd.Timedelta(days=pit.TOLERANCE))]
    versions, out = {}, dict(known)

    def parts(rows):
        whole = next((f for f in rows if f.start is not None and 350 <= f.end - f.start <= 380 and abs(f.end - year_end) <= pit.TOLERANCE), None)
        nine = whole and next((f for f in rows if f.start is not None and abs(f.start - whole.start) <= pit.TOLERANCE and 75 <= whole.end - f.end <= 105), None)
        return whole, nine

    def changed(tag, now, then):
        most = MOVED if tag in (*pit.CAPEX, *pit.OPERATING_CASH) else RESTATED
        return abs(now.val - then.val) > most * max(abs(then.val), 1)

    def of_then(tag, start, filed):
        """The line with the year that began on the day as it was known when the report came out."""
        def inside(fact):
            return fact.start is not None and start - pit.TOLERANCE <= fact.start and fact.end <= year_end + pit.TOLERANCE

        return sorted([f for f in known[tag] if not inside(f)] + [f for f in versions[filed].get(tag, []) if inside(f)], key=lambda f: f.end)

    is_year = (near["end"] - near["start"]).dt.days.between(350, 380) & ((near["end"] - year).abs().dt.days <= pit.TOLERANCE)
    mended = {}
    for tag, filed in near[is_year].groupby("tag")["filed"].min().items():
        now = parts(known.get(tag, []))
        alone = any(f.start is not None and 75 <= f.end - f.start <= 105 and abs(f.end - year_end) <= pit.TOLERANCE for f in known.get(tag, []))
        if not all(now) or alone:  # a fourth quarter that a report states needs no working out
            continue
        if filed not in versions:
            versions[filed] = pit.known_on(near, filed + pd.Timedelta(days=1))
        then = parts(versions[filed].get(tag, []))
        if all(then) and changed(tag, now[0], then[0]) != changed(tag, now[1], then[1]) and not same_basis(*now, changed(tag, now[0], then[0])):
            out[tag] = of_then(tag, now[0].start, filed)
            mended[tag] = now[0].start, filed
    parts_of_total = [mended[tag] for tag in history.BANK_REVENUE if tag in mended]
    if len(parts_of_total) == 1:  # Goldman Sachs moved income from one to the other, so only two of the same day make a total
        out |= {tag: of_then(tag, *parts_of_total[0]) for tag in history.BANK_REVENUE if tag in known}
    return out


def by_the_years_line(sales, known, ends, years, year_sales):
    """The sales of quarters from the same line as their year's, or as the newest year's in a year that isn't over.

    General Electric's year counts its insurance, and one of its quarters didn't.
    """
    sales = np.array(sales, dtype=float)
    for at, end in enumerate(ends):
        year = next((at for at, day in enumerate(years) if end <= day + pit.TOLERANCE), len(years) - 1)
        lines = [tag for tag in history.REVENUE if abs(history.yearly(known.get(tag, []), years[year]) - year_sales[year]) <= history.EXACT * abs(year_sales[year])]
        # Only as a report states it. Worked out from the year, it can hold a business that the quarter's own figure is without.
        found = [f.val for tag in lines for f in known.get(tag, []) if f.start is not None and 75 <= f.end - f.start <= 105 and abs(f.end - end) <= pit.TOLERANCE]
        if found and np.isfinite(sales[at]) and history._differ(np.array(found), sales[at]).all():
            sales[at] = found[0]
    return sales


# A fourth quarter this far from the three before it, as a logarithm, is given up for a figure this many times closer to them.
ODD_QUARTERS = ((0.45, 2), (0.08, 10))
MOST_BETWEEN_QUARTERS = 1.5  # times the smallest of the three. Beyond it the business has seasons


def fitting(first, latest, beside):
    """A fourth quarter's sales, worked out as first reported, or from the latest figures where only those fit the quarters beside it.

    Occidental's report for 2025 left out the chemicals it was selling from the year, but not yet from the nine months before.
    """
    sold = [value for value in beside if value > 0] or [np.nan]
    usual, seasonal = np.mean(sold), max(sold) > MOST_BETWEEN_QUARTERS * min(sold)

    def off(value):
        return abs(np.log(value / usual)) if value > 0 else np.inf

    # Half or double is off in any business. Less is off only if the other figure is much closer: Johnson Controls' year of 2024 was
    # without the business it had sold, and its nine months were restated later. So were Bank of America's of 2025. Madison Square
    # Garden's Christmas show is in one quarter only, so there nothing but half or double counts.
    wrong = off(first) > np.log(2) or not seasonal and any(off(first) > far and off(latest) < off(first) / closer for far, closer in ODD_QUARTERS)
    if wrong and off(first) <= np.log(2) and len(sold) < 2:
        return np.nan  # one quarter is too little to choose by: Global Net Lease had just bought another company in 2023
    if np.isnan(first) and off(latest) > ODD_QUARTERS[0][0]:
        return np.nan  # BrightSpring Health 2023: no first version to compare with, and half of its usual sales
    return latest if off(latest) <= np.log(2) and wrong else first if np.isnan(first) or first >= 0 or first == latest else np.nan


def stands_out(value, beside):
    """True for sales worked out from figures that can't be compared with their first version, and far from three steady quarters before."""
    sold = [each for each in beside if each > 0]
    steady = len(sold) == 3 and max(sold) <= MOST_BETWEEN_QUARTERS * min(sold)
    return steady and not np.exp(-ODD_QUARTERS[0][0]) <= value / np.mean(sold) <= np.exp(ODD_QUARTERS[0][0])


def comparable(known, unchanged, year_end):
    """unchanged without last year's months that were restated by more than RESTATED.

    The latest twelve months are then left blank. They would add up quarters with the sold business and quarters without it.
    """
    kept, cash = {}, {"pooled", *pit.CAPEX, *pit.OPERATING_CASH}
    for tag, rows in unchanged.items():
        most = MOVED if tag in cash else RESTATED
        now = {(f.start, f.end): f.val for f in known.get(tag, []) if f.start is not None}
        kept[tag] = [
            f for f in rows
            if f.start is None or not year_end - pit.YEAR - pit.TOLERANCE <= f.start < f.end < year_end - pit.TOLERANCE
            or abs(now.get((f.start, f.end), f.val) - f.val) <= most * abs(f.val)
        ]
    return kept


def without_parts(known):
    """known without the spending lines that this company's own reports show to be a part of a larger total.

    Delta gave its total until March 2026 and since then only aircraft and other equipment apart. The other equipment alone
    made its free cash flow 7.1 billion dollars instead of 3.0. What counts is the last period that has the line and a total.
    """
    totals = {}
    for tag in pit.CAPEX:
        if tag not in PARTIAL_SPENDING:
            for f in known.get(tag, []):
                if f.start is not None:
                    totals[f.start, f.end] = max(totals.get((f.start, f.end), 0), abs(f.val))
    named = [tag for tag in pit.CAPEX if tag in PARTIAL_SPENDING and tag in known]
    lines, partial = {tag: {(f.start, f.end): abs(f.val) for f in known[tag] if f.start is not None} for tag in named}, set()
    for tag, line in lines.items():
        both = [period for period in line if totals.get(period)]
        last = max(both, key=lambda period: (period[1], period[1] - period[0]), default=None)
        if last and line[last] < (1 - MOST_LEFT_OUT) * totals[last]:
            partial.add(tag)
    # Nor can a line stand for the total that is smaller than one of these.
    for tag, line in lines.items():
        for other in partial.copy():
            both = [period for period in line if period in lines[other]]
            last = max(both, key=lambda period: (period[1], period[1] - period[0]), default=None)
            if last and line[last] < lines[other][last]:
                partial.add(tag)
    return {tag: rows for tag, rows in known.items() if tag not in partial}


def _only_a_part(known, end, measure, spending):
    """True when the spending on equipment is one of several partial lines of the same period, and the others aren't small."""
    parts = {tag: abs(value) for tag in PARTIAL_SPENDING if np.isfinite(value := measure(known.get(tag, []), end))}
    if spending not in parts.values() or any(np.isfinite(measure(known.get(tag, []), end)) for tag in pit.CAPEX if tag not in PARTIAL_SPENDING):
        return False
    return sum(parts.values()) - spending > MOST_LEFT_OUT * spending


def twelve_months(facts, end):
    return pit.twelve_months_to([fact for fact in facts if fact.start is not None], end)


def _first(known, tags, end, measure):
    return next((value for tag in tags if np.isfinite(value := measure(known.get(tag, []), end))), np.nan)


def _on_day(facts, end):
    """The balance on the day itself, or on the closest day to it.

    New accounting rules are often applied to the balances of January 1, which aren't those of December 31.
    """
    match = [f for f in facts if f.start is None and abs(f.end - end) <= pit.TOLERANCE]
    return min(reversed(match), key=lambda f: abs(f.end - end)).val if match else np.nan


def _whole_depreciation(known, end, measure):
    """Depreciation and amortization from the first line that isn't smaller than depreciation alone. NaN if there is none."""
    alone = abs(measure(known.get(PARTS["depreciation"][0], []), end))
    values = [value for tag in FLOWS["depreciation"] if np.isfinite(value := measure(known.get(tag, []), end))]
    return next((value for value in values if not LEAST_OF_A_PART * alone > abs(value) >= alone / UNITS_APART), np.nan)


def _flows(known, end, measure):
    row = {name: _first(known, tags, end, measure) for name, tags in FLOWS.items()}
    row["depreciation"] = _whole_depreciation(known, end, measure)
    for name, tags in PARTS.items():
        if np.isnan(row[name]):
            parts = [measure(known.get(tag, []), end) for tag in tags]
            row[name] = np.nansum(parts) if np.isfinite(parts[0]) else np.nan
    sales = _first(known, history.REVENUE, end, measure)
    sales = sum(measure(known.get(tag, []), end) for tag in history.BANK_REVENUE) if np.isnan(sales) else sales
    if row["depreciation"] != (stated := _first(known, FLOWS["depreciation"], end, measure)) and np.isfinite(stated) and not row["depreciation"] <= MOST_OF_SALES * sales:
        row["depreciation"] = np.nan
    if np.isnan(row["pretax"]):
        # The tag for all owners' profit is the right partner for tax, so it is tried first here.
        profit = _first(known, ("ProfitLoss", "NetIncomeLoss"), end, measure)
        row["pretax"] = profit + row["tax"]
    # Some companies report spending as a negative number. As a cost it is always positive.
    for name in ("capitalSpending", "dividends", "buybacks", "interest", "depreciation"):
        row[name] = abs(row[name])
    if _only_a_part(known, end, measure, row["capitalSpending"]):
        row["capitalSpending"] = np.nan
    return row


def _balances(known, end):
    row = {name: _first(known, tags, end, _on_day) for name, tags in BALANCES.items()}
    # Leases joined the balance sheet on the first day of a year, so the day before must stay blank.
    row["leased"] = next((f.val for f in known.get("OperatingLeaseRightOfUseAsset", []) if f.start is None and f.end == end), np.nan)
    row["paidIn"] = _first(known, PAID_IN, end, _on_day)
    if np.isnan(row["paidIn"]):
        parts = [_first(known, tags, end, _on_day) for tags in PAID_IN_PARTS]
        row["paidIn"] = np.nansum(parts) if np.isfinite(parts).any() else np.nan
    # Only this day's balance sheet may be used, because debt from another date wouldn't add up.
    sheet = {
        tag: [f for f in known.get(tag, []) if f.end <= end + pit.TOLERANCE and (f.start is not None or f.end >= end - pit.TOLERANCE)]
        for tag in pit.DEBT_TAGS + pit.DEBT_SIGNS + pit.INTEREST + pit.BORROWING
    }
    row["debt"] = pit.total_debt(sheet, pd.Timestamp.fromordinal(end), row["equity"])
    return row


# ---------------------------------------------------------------- shares and splits


def closest_split(ratio):
    """The common split that a ratio stands for, such as 4 for 4:1, or None."""
    if not np.isfinite(ratio) or ratio <= 0:
        return None
    best = min(SPLITS, key=lambda split: abs(ratio / split - 1))
    return best if abs(ratio / best - 1) <= SPLIT_MATCH else None


def find_splits(facts):
    """[(day of the first filing on the new basis, ratio)], found from restated share counts.

    After a split, filings restate the share counts of earlier periods, so the same period then appears
    with two counts. One such pair can be a correction, so at least two periods must agree.
    """
    shares = facts[facts["tag"].isin(pit.DILUTED_SHARES) & (facts["val"] > 0)].sort_values("filed", kind="stable")
    pairs = []
    for (_, start, end), period in shares.groupby(["tag", "start", "end"]):
        # From the first filing with each count, because an old report is sometimes filed again without the split.
        first = period.drop_duplicates("val")
        values, filed = first["val"].to_numpy(), [day.toordinal() for day in first["filed"]]
        pairs += [(filed[i], filed[i - 1], values[i] / values[i - 1], (start, end)) for i in range(1, len(values))]
    # The split came between the two filings of a pair. Read in the order of the newer filing, each pair first gives up the
    # splits that are already known to lie between its two, and what remains is a new one.
    splits, waiting = [], []
    for new, old, ratio, period in sorted(pairs):
        between = [i for i, (day, _) in enumerate(splits) if old < day <= new]
        if abs(ratio - 1) <= SPLIT_MATCH:
            # Nothing changed, so the older filing already counted the new shares.
            for i in between:
                splits[i] = (old, splits[i][1])
            continue
        left = closest_split(ratio / np.prod([splits[i][1] for i in between]))
        if left is None:
            continue
        match = next((w for w in waiting if w[2] == left and w[3] != period and max(w[1], old) < min(w[0], new) + pit.TOLERANCE), None)
        if match:
            splits.append((min(match[0], new), float(left)))
            waiting = []
        else:
            waiting.append((new, old, left, period))
    return sorted(splits + _split_within_year(shares, splits))


def _split_within_year(shares, found):
    """A split seen only in quarters that were restated after the annual report, or nothing.

    The year's own count is restated a year later. Until then it is compared with the first six and nine
    months of the same year, using basic shares, which hardly differ between those periods.
    """
    basic = shares[shares["tag"].eq("WeightedAverageNumberOfSharesOutstandingBasic")]
    days = (basic["end"] - basic["start"]).dt.days
    annual = basic[days.between(350, 380)].tail(1)
    if annual.empty:
        return []
    year = annual.iloc[0]
    later = basic[days.between(170, 290) & basic["start"].eq(year["start"]) & (basic["filed"] > year["filed"])]
    ratios = later["val"] / year["val"]
    split = min(SPLITS, key=lambda ratio: abs(ratios.median() / ratio - 1)) if len(later) >= 2 else 1
    close = len(later) >= 2 and (ratios / split - 1).abs().max() <= 0.04 and not 0.6 < split < 1.9
    day = later["filed"].min().toordinal() if close else None
    return [(day, float(split))] if close and all(when <= year["filed"].toordinal() for when, _ in found) else []


def _shares(known, end, measure, splits):
    """Diluted shares for the period on today's split basis."""
    for tag in pit.DILUTED_SHARES:
        for fact in reversed(known.get(tag, [])):
            days = fact.end - fact.start if fact.start is not None else 0
            right = days >= 350 if measure is history.yearly else 75 <= days <= LONGEST_QUARTER
            if abs(fact.end - end) <= pit.TOLERANCE and right and 0 < fact.val <= pit.MOST_SHARES:
                return fact.val * float(np.prod([ratio for day, ratio in splits if day > fact.filed]))
    return np.nan


def _of_one_company(row):
    """A balance sheet without what can't be: a part larger than all assets.

    It comes from a filing slip, or from a company that went public through an empty shell, as its years before hold the shell's
    assets beside its own cash. One such part is left out. With two, or more equity than assets, nothing on the sheet can be trusted.
    """
    most = row["assets"] * (1 + ROOM)
    wrong = [name for name in PARTS_OF_ASSETS if row[name] > most]
    if len(wrong) > 1 or wrong and row["equity"] > most:
        wrong = [*BALANCES, "paidIn", "debt"]
    return row | dict.fromkeys(wrong, np.nan)


def _below_zero(known, tags, end, value):
    """Whether a quarter's sales or costs are below zero and no report says so. The year and the nine months are then mostly two versions of the accounts."""
    return value < 0 and not any(f.val < 0 and f.start is not None and abs(f.end - end) <= pit.TOLERANCE and 75 <= f.end - f.start <= 105 for tag in tags for f in known.get(tag, []))


def fourth_eps(known, end, row, stated, splits=()):
    """(earnings per share of a fiscal year's last quarter, whether two ways to work it out agree).

    Hardly any company states it. The year less nine months is off once the number of shares moves, as both are averages: Intel's
    loss of $126 million in late 2024 came out as 1 cent a share and was 3. Its profit divided by the quarter's own shares, which
    follow from both averages, fits what companies that do state it say in 68 of 100 cases to the cent, against 51.
    row has the quarter's profit, and stated is the year less nine months.
    """
    year, nine = _shares(known, end, history.yearly, splits), np.nan
    for tag in pit.DILUTED_SHARES:
        whole = [f for f in known.get(tag, []) if f.start is not None and abs(f.end - end) <= pit.TOLERANCE and f.end - f.start >= 350]
        found = [f for f in known.get(tag, []) for y in whole[-1:] if f.start is not None and abs(f.start - y.start) <= pit.TOLERANCE and 75 <= y.end - f.end <= LONGEST_QUARTER]
        if whole:
            nine = found[-1].val * float(np.prod([ratio for day, ratio in splits if day > found[-1].filed])) if found else np.nan
            break
    shares = 4 * year - 3 * nine
    if not (np.isfinite(shares) and 0.5 * year < shares < 2 * year and np.isfinite(stated)):
        return stated, True
    made = [row[name] / shares for name in ("commonIncome", "netIncome") if np.isfinite(row[name])]
    near = [value for value in made if abs(value - stated) <= max(SAME_EPS[0], SAME_EPS[1] * abs(value))]
    return (near[0], True) if near else (stated, not made)


def states_eps(known, end):
    """Whether a company gave its earnings per share for the three months themselves."""
    return any(f.start is not None and abs(f.end - end) <= pit.TOLERANCE and 75 <= f.end - f.start <= 105 for tag in pit.EPS for f in known.get(tag, []))


def _per_share(known, tags, end, measure, splits):
    """Reported earnings per share for the period on today's split basis, or NaN."""
    def today(fact):
        return fact._replace(val=fact.val / float(np.prod([ratio for day, ratio in splits if day > fact.filed])))

    return _first({tag: [today(fact) for fact in known.get(tag, [])] for tag in tags}, tags, end, measure)


def _wrong_units(reported, divided):
    """True where the reported figure can't be dollars per share, because it is far from profit divided by shares.

    A loss filed without its minus sign is the same amount with the other sign.
    """
    ratio = reported / divided
    unsigned = (reported > 0) & ((ratio + 1).abs() <= 0.1)
    return (ratio.abs() > 20) & (reported.abs() > 1) | (ratio.abs() < 0.002) & (divided.abs() > 1) | unsigned


def _new_shares(periods):
    """True for the latest twelve months when shares changed this much since the fiscal year.

    Earnings per share of the parts then don't add up. A company that just listed would show a profit after a loss.
    """
    year = periods.loc[periods["kind"].eq(YEAR), "shares"].iloc[-1]
    change = periods["shares"] / year
    return periods["kind"].eq(LATEST) & ~change.fillna(1).between(1 / NEW_SHARES, NEW_SHARES)


def _other_shares(periods, quoted_shares):
    """True for periods whose number of shares can't be held against today's, so that nothing per share is shown for them.

    Shift4 states only its smallest class of shares, which made its profit 72 dollars a share. Sirius XM's older reports
    count ten times as many shares as those since its merger, which looked like a buyback of 92%.
    """
    counted = periods.dropna(subset=["shares"]).sort_values("periodEnd", kind="stable")
    if counted.empty:
        return pd.Series(False, periods.index)
    if quoted_shares and quoted_shares > ONE_CLASS * counted["shares"].iloc[-1]:
        return pd.Series(True, periods.index)
    years = counted[counted["kind"].eq(YEAR)]
    fell = years.loc[years["shares"] / years["shares"].shift() < FEWER_SHARES, "periodEnd"]
    return periods["periodEnd"] < fell.iloc[-1] - pit.TOLERANCE if len(fell) else pd.Series(False, periods.index)


def one_year(known, end, splits=()):
    """Every figure of the fiscal year ending on the day except sales, which need the years beside it. In dollars."""
    row = _flows(known, end, history.yearly) | _balances(known, end)
    row["shares"] = _shares(known, end, history.yearly, splits)
    row["eps"] = _per_share(known, pit.EPS, end, history.yearly, splits)
    divided = pd.Series([row["netIncome"] / row["shares"]], dtype=float)
    if _wrong_units(pd.Series([row["eps"]], dtype=float), divided)[0]:
        row["eps"] = np.nan
    return row


# ---------------------------------------------------------------- all periods


def _filed_quarters(known):
    """Ends of the three months that a company filed as such, with its profit and a balance sheet of that day. Oldest first."""
    sheets = [f.end for f in known.get("Assets", []) if f.start is None]
    ends = {f.end for tag in pit.NET_INCOME for f in known.get(tag, []) if f.start is not None and 80 <= f.end - f.start <= 102}
    return sorted(end for end in ends if any(abs(end - day) <= 3 for day in sheets))


def _is_quarter(known, end):
    return np.isfinite(_first(known, pit.NET_INCOME, end, quarter))


def four_in_a_row(ends):
    """For each of a company's quarters, oldest first, whether it and the three before it make twelve months."""
    ends = pd.Series(pd.to_datetime(ends))
    return (ends - ends.shift(3)).dt.days.between(*FOUR_QUARTERS)


def quarter_ends(known, fiscal_ends):
    """Day counts of the latest quarter ends, oldest first.

    They are about 91 days apart, or 12 to 17 weeks at companies with uneven quarters. There is a gap only where a company
    moved its fiscal year: FedEx's quarters ended in May, and then, after a June on its own, in September.
    """
    facts = [f for tag in history.TAGS for f in known.get(tag, []) if f.start is not None and f.end - f.start <= 380]
    every = sorted({f.end for f in facts}, reverse=True)
    if not every:
        return []
    # A quarter ends a whole number of quarters away from the fiscal year end.
    def fits(end):
        away = abs(end - fiscal_ends[-1]) % (pit.YEAR / 4)
        return min(away, pit.YEAR / 4 - away) <= pit.TOLERANCE

    # With quarters of 12 and 16 weeks it doesn't. Then it shows by a year to date of whole weeks, as long as the one the
    # year before. Whole weeks tell it from a company that moved its fiscal year, as FedEx did in 2026.
    lengths = {(f.end, f.end - f.start) for f in facts if 75 <= f.end - f.start <= 290 and (f.end - f.start + 1) % 7 == 0}

    def uneven(end):
        to_date = [days for day, days in lengths if day == end and abs(end - days - fiscal_ends[-1]) <= 3]
        return any(
            abs(days - other) <= 3 and abs(end - before - pit.YEAR) <= pit.TOLERANCE for days in to_date for before, other in lengths
        )

    ends = [end for end in every if fits(end) or uneven(end)][:1]
    filed = _filed_quarters(known)
    # Another full year after the one we know means that a merger put another company's past in the place of its own.
    other = any(350 <= f.end - f.start <= 380 and f.end - fiscal_ends[-1] > pit.TOLERANCE for tag in pit.NET_INCOME for f in known.get(tag, []) if f.start is not None)
    moved = bool(ends and filed and filed[-1] - ends[0] > pit.TOLERANCE) and not other
    if moved:
        ends = filed[-1:]
    while ends and len(ends) < QUARTERS:
        before = [end for end in every if 80 <= ends[-1] - end <= 102] or [end for end in every if 102 < ends[-1] - end <= LONGEST_QUARTER]
        if moved:  # one month on its own, or the first five, can end 91 days before as well
            before = [end for end in before if _is_quarter(known, end)]
            if not before:
                before = [end for end in every if 80 <= ends[-1] - end <= LONGEST_GAP and _is_quarter(known, end)][:1]
        if not before:
            break
        ends.append(min(before, key=lambda end: abs(ends[-1] - end - 91)))
    return ends[::-1]


def free_cash_flow(periods):
    """Cash from operations less spending on equipment, in dollars by ticker, for the newest twelve months that have both.

    A company that doesn't report one of the two is left out.
    """
    yearly = periods[periods["kind"].isin([YEAR, LATEST])].dropna(subset=["operatingCash", "capitalSpending"])
    newest = yearly.sort_values("periodEnd", kind="stable").drop_duplicates("ticker", keep="last").set_index("ticker")
    return (newest["operatingCash"] - newest["capitalSpending"]) * MILLION


def _right_units(shares, quoted):
    """Counts filed in thousands or millions as single shares. Odd ones that remain are left blank.

    A count 100 times below today's is such a mistake if scaling it up lands near today's count.
    """
    for size in (1e3, 1e6):
        shares = shares.where(~((shares < quoted / 100) & (shares * size).between(quoted / 5, quoted * 5)), shares * size)
    middle = shares.median()
    return shares.where(shares.between(middle / 20, middle * 20))


def build(facts, today, quoted_eps=np.nan, quoted_shares=np.nan, quoted_revenue=np.nan):
    """Every period of one company, oldest first, in millions of dollars. Empty without recent annual figures.

    There is a row for each fiscal year, each quarter and the latest twelve months. Balances are on the
    fiscal year rows and on the latest quarter. The quoted figures are today's from the price provider. Earnings and
    shares show a split that came after the last filing, and sales tell which tag holds the total.
    """
    facts = history.drop_mislabeled(facts)
    tomorrow = pd.Timestamp(today) + pd.Timedelta(days=1)

    def ready(known):
        known = without_parts(known)
        return fix_fourth_quarters(known | pit.pooled(known, pit.CAPEX))

    known = ready(pit.known_on(facts, tomorrow))
    years = history.fiscal_year_ends(known)[::-1]
    if not years or years[-1] < pit.day(today) - MAX_AGE:
        return pd.DataFrame(columns=COLUMNS)
    splits = find_splits(facts)
    unchanged = ready(before_changes(facts, years[-1], tomorrow))
    same_business = comparable(known, unchanged, years[-1])
    quarters = quarter_ends(known, years)
    newer = [end for end in quarters if end > years[-1] + pit.TOLERANCE]
    latest = newer[-1:]
    if any(end - before > LONGEST_QUARTER for before, end in zip(quarters, quarters[1:])):
        # After a move of the fiscal year the newest quarters can't always be added up to twelve months. Then an older one can.
        latest = next(([end] for end in newer[::-1] if np.isfinite(_first(known, pit.NET_INCOME, end, twelve_months))), latest)

    frames, newest_sales = [], np.nan
    for kind, ends, measure in ((YEAR, years, history.yearly), (LATEST, latest, twelve_months), (QUARTER, quarters, quarter)):
        if not ends:
            continue
        rows = []
        # Both the latest twelve months and the last fiscal year's fourth quarter are the year less some of its months.
        source = same_business if kind == LATEST else known
        # One period is too little to tell total sales from a part of them, so the latest twelve months are
        # read together with the fiscal years.
        read = (lambda f, end: (history.yearly if end in years else twelve_months)(f, end)) if kind == LATEST else measure
        # The quoted figure covers the newest twelve months. Those then have to be the sum of the last four quarters.
        if kind == QUARTER:
            sales = history.revenue_series(known, ends, read, newest_sales, 4)
            fourths = {end: unchanged if end == years[-1] else ready(first_versions(facts, known, end)) for end in ends if end in years}
            sales = by_the_years_line(sales, known, ends, years, year_sales)
            for end, lines in fourths.items():
                at, mixed = ends.index(end), sales[ends.index(end)]
                first = by_the_years_line(history.revenue_series(lines, ends, read, newest_sales, 4), lines, ends, years, year_sales)
                sales[at] = fitting(first[at], mixed, sales[max(at - 3, 0):at])
        else:
            asked = years + ends if kind == LATEST else ends
            sales = history.revenue_series(source, asked, read, quoted_revenue if kind == LATEST or not latest else None)
            if kind == LATEST and history._differ(sales[-2], year_sales[-1]):
                # The latest twelve months come from the same line as the years: Chevron's other income is in both or in neither.
                same = history.revenue_series(source, asked, read)
                sales = same if np.isfinite(same[-1]) and not history._differ(same[-2], year_sales[-1]) else sales
            sales, newest_sales = sales[-len(ends):], sales[-1]
            year_sales = sales if kind == YEAR else year_sales
        for end, revenue in zip(ends, sales):
            row = {"kind": kind, "periodEnd": end, "revenue": revenue}
            source = same_business if kind == LATEST else fourths.get(end, known) if kind == QUARTER else known
            row |= _flows(source, end, measure)
            if kind == YEAR or kind == QUARTER and end in latest + newer[-1:]:
                row |= _balances(known, end)
                row = _of_one_company(row)
            if kind == QUARTER and not known.get("NoninterestIncome"):  # a bank's can be below zero in truth, after it sells bonds at a loss
                for name, tags in (("revenue", history.REVENUE), ("costOfSales", FLOWS["costOfSales"])):
                    row[name] = np.nan if _below_zero(source, tags, end, row[name]) else row[name]
            row["shares"] = _shares(known, end, history.yearly if kind == YEAR else quarter, splits)
            for name, tags in (("eps", pit.EPS), ("epsContinuing", pit.EPS_CONTINUING)):
                row[name] = _per_share(source, tags, end, measure, splits)
            if kind == QUARTER and end in years and not states_eps(source, end):
                row["eps"] = fourth_eps(source, end, row, row["eps"], splits)[0]
            rows.append(row)
        table = pd.DataFrame(rows)
        table["shares"] = _right_units(table["shares"].astype(float), quoted_shares)
        # Banks report what they earn on loans and what they pay on deposits as one net figure.
        table["isBank"] = table["netInterestIncome"].notna() & table["revenue"].notna() & bool(
            known.get("NoninterestIncome") and known["NoninterestIncome"][-1].end >= years[-1] - pit.TOLERANCE
        )
        frames.append(table)
    out = pd.concat(frames, ignore_index=True).reindex(columns=COLUMNS)
    # A company that began to use another tag this year, as Cummins did, has no twelve months in either. Its quarters add up.
    lately = out.index[out["kind"].eq(LATEST) & out["revenue"].isna()]
    four = out[out["kind"].eq(QUARTER) & out["periodEnd"].le(latest[0] if latest else 0)].tail(4)
    in_a_row = len(four) == 4 and FOUR_QUARTERS[0] <= four["periodEnd"].iloc[-1] - four["periodEnd"].iloc[0] <= FOUR_QUARTERS[1]
    restated = any(len(same_business.get(tag, [])) != len(unchanged.get(tag, [])) for tag in history.REVENUE)
    if len(lately) and in_a_row and not restated:
        out.loc[lately, "revenue"] = four["revenue"].sum(min_count=4)

    is_quarter = out["kind"].eq(QUARTER)
    # The fourth quarter has no share count of its own. The year's average is the closest there is.
    by_end = out[out["kind"].eq(YEAR)].set_index("periodEnd")["shares"]
    out["shares"] = out["shares"].where(out["shares"].notna() | ~is_quarter, out["periodEnd"].map(by_end))
    common = out["commonIncome"].where(out["commonIncome"].notna(), out["netIncome"])
    divided = common / out["shares"]
    # With many new shares the sum of the parts can be far off, and so can the division. The market's view of a stock is its
    # profit spread over today's shares, so the one closer to that is used.
    today_share = out["netIncome"] / quoted_shares
    summed_off = ((out["eps"] - today_share).abs() > (divided - today_share).abs()) | today_share.isna()
    for name in ("eps", "epsContinuing"):
        out[name] = out[name].mask(_wrong_units(out[name], divided) | _new_shares(out) & summed_off)
    out["eps"] = out["eps"].fillna(divided)
    late = _late_split(out, quoted_eps, quoted_shares)
    out["shares"] *= late
    out[["eps", "epsContinuing"]] /= late
    out.loc[_other_shares(out, quoted_shares), ["shares", "eps", "epsContinuing"]] = np.nan

    # A last quarter's costs below zero come from a year and nine months that were stated differently.
    last = out["kind"].eq(QUARTER) & out["periodEnd"].isin(years)
    for name in COSTS:
        out[name] = out[name].mask(last & out[name].lt(0))
    amounts = [column for column in COLUMNS if column not in ("kind", "periodEnd", "isBank", "eps", "epsContinuing")]
    out[amounts] = (out[amounts].astype(float) / MILLION).round(3)
    out[["eps", "epsContinuing"]] = out[["eps", "epsContinuing"]].round(4)
    out = pd.concat([out[out["kind"].eq(kind)] for kind in (YEAR, QUARTER, LATEST)])
    out["periodEnd"] = [f"{pd.Timestamp.fromordinal(int(end)):%Y-%m-%d}" for end in out["periodEnd"]]
    return out[out[["revenue", "netIncome"]].notna().any(axis=1)].reset_index(drop=True)


def _late_split(periods, quoted_eps, quoted_shares):
    """The ratio of a split since the last filing, or 1. Both earnings and shares have to show it."""
    newest = periods[periods["kind"].eq(LATEST)]
    newest = (newest if len(newest) else periods[periods["kind"].eq(YEAR)]).iloc[-1]
    shares, earnings = quoted_shares / newest["shares"], newest["eps"] / quoted_eps if quoted_eps else np.nan
    # New shares from a merger and the profit of a business that was sold can together look like a split, as at Kimberly-Clark.
    if quoted_eps and abs(newest["epsContinuing"] / quoted_eps - 1) <= 0.12:
        return 1.0
    if not (np.isfinite([shares, earnings]).all() and earnings > 0) or 0.75 < shares < 1.3:
        return 1.0
    split = min(SPLITS, key=lambda ratio: abs(shares / ratio - 1) + abs(earnings / ratio - 1))
    return split if max(abs(shares / split - 1), abs(earnings / split - 1)) <= 0.12 else 1.0
