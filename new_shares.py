"""Will a company sell many new shares? What its own SEC filings said on a given day, and how much its share count grew.

Everything is worked out from what had been filed by that day, so the test of past years and today's page use the same code.

    company = Company(figures, filings)      figures: {tag: [(start, end, filed, value, report)]}, filings: [(filed, form, items, report, document)]
    company.look(day)                        the facts on that day, or None when no recent report can be read
    company.growth(day, later)               how many times the shares there were later, without splits

Days are datetime.date. docs/new-shares.md has the rules, the test and its limits.
"""

import bisect
import datetime
import math
import statistics

COVER = "EntityCommonStockSharesOutstanding"
AVERAGES = ("WeightedAverageNumberOfSharesOutstandingBasic", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted", "WeightedAverageNumberOfDilutedSharesOutstanding")
OPERATING = ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
CASH = ("CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "Cash")
INVESTED = ("ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "AvailableForSaleSecuritiesCurrent", "DebtSecuritiesCurrent",
            "DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent", "HeldToMaturitySecuritiesCurrent", "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLossCurrent",
            "OtherShortTermInvestments", "EquitySecuritiesFvNiCurrent", "TradingSecuritiesCurrent", "InvestmentsCurrent")
WITHIN_A_YEAR = ("AvailableForSaleSecuritiesDebtMaturitiesWithinOneYearFairValue", "AvailableForSaleSecuritiesDebtMaturitiesNextRollingTwelveMonthsFairValue")  # from the notes, for a balance sheet that has one line for all securities
LATER = ("MarketableSecuritiesNoncurrent", "AvailableForSaleSecuritiesDebtSecuritiesNoncurrent", "AvailableForSaleSecuritiesNoncurrent", "DebtSecuritiesNoncurrent", "DebtSecuritiesAvailableForSaleExcludingAccruedInterestNoncurrent",
         "HeldToMaturitySecuritiesNoncurrent", "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLossNoncurrent")  # bonds due in more than a year, which can be sold any day
LONG = "LongTermInvestments"  # can also be a stake in another company, so only as much as the notes name as securities
WHOLE, NOTES = "MarketableSecurities", "AvailableForSaleSecuritiesDebtSecurities"  # all securities in one line, and all of the notes, where some can be in cash already
CLEARLY = 1.5  # times the cash, from where on those of the notes can't be in it
TOGETHER = ("CashCashEquivalentsAndShortTermInvestments",)
FAR_APART = 20  # times as much plain cash as cash with equivalents, which should include it: the second is a mistake or a part
THOUSANDS = (900, 1100)  # times as much with restricted cash: the figure was filed in thousands
EQUITY = ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")
MORE = ("AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount", "ClassOfWarrantOrRightOutstanding")  # shares that warrants, options and convertible papers could still add
EQUIPMENT = ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsToAcquireOtherPropertyPlantAndEquipment", "PaymentsToAcquireOtherProductiveAssets", "PaymentsToAcquireMachineryAndEquipment",
             "PaymentsForCapitalImprovements", "PaymentsToExploreAndDevelopOilAndGasProperties", "PaymentsToAcquireOilAndGasProperty", "PaymentsToAcquireOilAndGasPropertyAndEquipment", "PaymentsToAcquireMiningAssets",
             "PaymentsToAcquireMineralRights", "PaymentsToAcquireBuildings", "PaymentsForConstructionInProcess", "PaymentsToDevelopSoftware", "PaymentsForSoftware", "PaymentsToAcquireSoftware")  # machines, buildings, wells, mines and software
LEAST_OF_A_YEAR = 80  # days that have to be known before they stand for a whole year
BALANCE = ("CommonStockSharesOutstanding", "CommonStockSharesIssued")  # shares on the day of the balance sheet, weeks before those on the cover
RAISED = {  # money from selling new shares or papers that can turn into them, as the cash flow statement has it
    "shares": ("ProceedsFromIssuanceOfCommonStock", "ProceedsFromIssuanceOfPrivatePlacement", "ProceedsFromIssuanceInitialPublicOffering", "ProceedsFromIssuanceOrSaleOfEquity", "ProceedsFromOtherEquity"),
    "warrants": ("ProceedsFromWarrantExercises", "ProceedsFromIssuanceOfWarrants"),
    "notes": ("ProceedsFromConvertibleDebt", "ProceedsFromConvertibleNotesPayable"),
    "preferred": ("ProceedsFromIssuanceOfPreferredStockAndPreferenceStock", "ProceedsFromIssuanceOfConvertiblePreferredStock", "ProceedsFromIssuanceOfRedeemableConvertiblePreferredStock", "ProceedsFromIssuanceOfPreferredStockPreferenceStockAndWarrants")}
IN_NOTES = ("ProceedsFromIssuanceInitialPublicOffering", "ProceedsFromIssuanceOrSaleOfEquity")  # also used in the notes for one sale that the cash flow statement has under another name
ALIKE = .1  # by how much the counts of several periods may differ in what a split did to them
FINANCING = ("NetCashProvidedByUsedInFinancingActivities", "NetCashProvidedByUsedInFinancingActivitiesContinuingOperations")  # loans too, less what was paid back
TAGS = (*FINANCING, *(tag for tags in RAISED.values() for tag in tags), *MORE, *EQUIPMENT, *BALANCE, COVER, *AVERAGES, *OPERATING, *CASH, *INVESTED, *WITHIN_A_YEAR, *LATER, LONG, WHOLE, NOTES, *TOGETHER, *EQUITY, "Assets", "NetIncomeLoss", "ProfitLoss")
FRESH = 200  # days since the newest report, at most
LEAST_ASSETS = 5e6
TWICE = 2  # as many shares promised as there are, from where on a figure with three zeros too many is looked for
YEAR = datetime.timedelta(days=365)
LEFT_OUT = 0.9  # an average this far below the count says that many shares aren't in it
SAME = 0.1  # a restated count this near to the old one is no split
START, END, FILED, VALUE, REPORT = range(5)


def _days(first, last):
    return (last - first).days


class Company:
    def __init__(self, figures, filings):
        self.figures = {tag: sorted(rows, key=lambda row: row[FILED]) for tag, rows in figures.items()}
        self.filed = {tag: [row[FILED] for row in rows] for tag, rows in self.figures.items()}
        self.filings = sorted(filings)
        self.by_report, self.splits = {}, {}
        for tag in AVERAGES:
            for row in self.figures.get(tag, ()):
                self.by_report.setdefault(row[REPORT], {})[tag, row[START], row[END]] = row[VALUE]

    def known(self, tag, day):
        """The rows of one figure that had been filed by that day."""
        return self.figures.get(tag, [])[:bisect.bisect_right(self.filed.get(tag, []), day)]

    def cover(self, day, thousands=False):
        """The newest count of shares on the cover of a report, as (count, its day, report, filed), or None. thousands also takes one whose report has its averages in thousands, as Ondas' in spring 2026: for a list of counts, not for the rating."""
        rows = [row for row in self.known(COVER, day)[-6:] if row[VALUE] > 0]
        if not rows or _days(rows[-1][FILED], day) > FRESH:
            return None
        newest = max((row for row in rows if row[FILED] == rows[-1][FILED]), key=lambda row: row[END])
        averages = [value for (_, start, end), value in self.by_report.get(newest[REPORT], {}).items() if value > 0 and _days(end, newest[END]) < 200]
        if averages and not any(max(averages) * times / 2 <= newest[VALUE] <= max(averages) * times * 5 for times in ((1, 1000) if thousands else (1,))):  # a mistake, or a reverse split that only the cover has
            return None
        return newest[VALUE], newest[END], newest[REPORT], newest[FILED]

    def newest_report(self, day):
        """The number of the newest report with a count, without its dashes."""
        cover = self.cover(day)
        return cover and cover[2].replace("-", "")

    def split(self, day, later):
        """How a later report restates share counts that were known on the first day: 0.1 after a one-for-ten reverse split, 1.0 without any, None when no figure is in both."""
        if (day, later) not in self.splits:
            self.splits[day, later] = self._split(day, later)
        return self.splits[day, later]

    def _split(self, day, later):
        old_cover, new = self.cover(day), self.cover(later)
        if not old_cover or not new:
            return None
        ratios = []
        for (tag, start, end), value in self.by_report.get(new[2], {}).items():
            old = [row for row in self.known(tag, day) if row[START] == start and row[END] == end and row[VALUE] > 0]
            if old and value > 0 and old[-1][VALUE] <= 2 * old_cover[0]:  # more would be from before a split that the cover already has
                ratio = value / old[-1][VALUE]
                if abs(ratio - 1) > SAME and old[-1][FILED] < old_cover[3]:  # a split between that older report and the cover is in both counts, so it is no split here
                    since = self.split(old[-1][FILED], day)
                    if not since:
                        continue
                    ratio /= since
                ratios.append((old[-1][FILED], ratio))
        if not ratios:
            return None
        newest = [ratio for filed, ratio in ratios if filed == max(ratios)[0]]
        ratio = statistics.median(newest)
        if 2 * sum(abs(each / ratio - 1) <= ALIKE for each in newest) < len(newest) + 1 and len(newest) > 1:  # a split changes every count by the same: here a merger with an owner's other company was written into the past
            return None
        return 1.0 if abs(ratio - 1) <= SAME else ratio

    def growth(self, day, later):
        """1.25 when there were a quarter more shares later. None when it can't be told."""
        old, new = self.cover(day), self.cover(later)
        if not old or not new or old[1] >= new[1]:
            return None
        split = self.split(day, later)
        return new[0] / (old[0] * split) if split else None

    def growth_after(self, day):
        """The same over a year that starts with the first count filed after the day, so that no share sold before it is in. None while the second count isn't there."""
        first, last = (next((row[FILED] for row in self.figures.get(COVER, ()) if row[FILED] > when), None) for when in (day, day + YEAR))
        return self.growth(first, last) if first and last and 300 <= _days(first, last) <= 430 else None

    def average_growth(self, day):
        """The same from the average counts of the newest quarter and of the one a year before, both as the newest report has them, so without splits."""
        cover, found = self.cover(day), []
        averages = self.by_report.get(cover[2], {}) if cover else {}
        for (tag, start, end), value in averages.items():
            for (other, first, last), before in averages.items():
                if other == tag and before > 0 and start and first and abs(_days(last, end) - 365) <= 12 and abs(_days(start, end) - _days(first, last)) <= 12:
                    found.append((end, -_days(start, end), value / before))
        return max(found)[2] if found else None

    def uncounted(self, day):
        """How many of today's shares a company leaves out of its earnings per share, as with stock that its managers must still earn. None when there are few.

        Only shares that were there before the newest quarter began: newer ones are merely too new for its average."""
        cover = self.cover(day)
        quarters = [(end, start, value) for (tag, start, end), value in self.by_report.get(cover[2], {}).items() if tag == AVERAGES[0] and start and 80 <= _days(start, end) <= 100] if cover else []
        if not quarters or self.split(day - YEAR, day) != 1:
            return None
        _, start, average = max(quarters)
        before = [row[VALUE] for row in self.known(COVER, day) if row[END] <= start + datetime.timedelta(days=20)]
        return cover[0] - average if before and average < LEFT_OUT * min(before[-1], cover[0]) else None

    def yearly(self, tags, day, end):
        """The sum of the four quarters up to end, from the year so far, the year before and its same part."""
        for tag in tags:
            rows = {}
            for row in self.known(tag, day):
                if row[START]:
                    rows[row[START], row[END]] = row[VALUE]
            ending = [(start, last) for start, last in rows if last == end and _days(start, last) <= 380]
            if not ending:
                continue
            start, last = min(ending)
            if _days(start, last) >= 350:
                return rows[start, last]
            before = [key for key in rows if abs(_days(key[1], start)) <= 8 and 350 <= _days(*key) <= 380]
            part = [key for key in rows if abs(_days(key[1], last) - 365) <= 10 and abs(_days(*key) - _days(start, last)) <= 10]
            if before and part:
                return rows[max(before, key=lambda key: key[1])] + rows[start, last] - rows[min(part, key=lambda key: abs(_days(key[0], start) - 365))]
        return None

    def spent(self, day, end):
        """What went into equipment in a year, under the name with the largest sum. Where the same months of the year before are missing, the year so far stands for all of it. None when no such spending is reported."""
        found, tags = [], list(EQUIPMENT)
        same = lambda tag: {(row[START], row[END], row[VALUE]) for row in self.figures.get(tag, []) if row[VALUE]}
        for main in EQUIPMENT[:2]:  # the same sum under two names: a company changed the name, and its year needs the rows of both
            twins = [tag for tag in tags if tag != main and same(main) & same(tag)] if main in tags else []
            if twins:
                both = sorted((row for tag in (main, *twins) for row in self.figures[tag]), key=lambda row: row[FILED])
                self.figures["equipment"], self.filed["equipment"] = both, [row[FILED] for row in both]
                tags = ["equipment", *(tag for tag in tags if tag not in (main, *twins))]
                break
        for tag in tags:
            whole = self.yearly((tag,), day, end)
            if whole is None and (so_far := self.so_far(tag, day, end)):
                whole = so_far[1] * 365 / so_far[0]
            if whole is not None:
                found.append(round(whole))
        return max(found, default=None)

    def so_far(self, tag, day, end):
        """(days, sum) of its business year up to end, or None."""
        rows = [(_days(row[START], end), row[VALUE]) for row in self.known(tag, day) if row[START] and row[END] == end and LEAST_OF_A_YEAR <= _days(row[START], end) <= 380]
        return max(rows) if rows else None

    def raised(self, day, end):
        """{"shares", "warrants", "notes", "preferred": dollars} that came in during the year up to end, and the days that the sums cover: fewer than 365 where a part is only known for the year so far.

        {"all": dollars} is the money from all financing, added where it is clearly more, as its sales can have names of the company's own. None when the report names nothing of the kind."""
        kinds, days = {}, 365
        for kind, tags in RAISED.items():
            sums = {}
            for tag in sorted(tags, key=lambda tag: tag in IN_NOTES):
                whole, part = self.yearly((tag,), day, end), self.so_far(tag, day, end)
                if whole is None and tag not in IN_NOTES:
                    whole = self._filled(tag, day, end)
                if whole is None and part and not (tag in IN_NOTES and sums):
                    whole, days = part[1], min(days, part[0]) if part[1] > 0 else days
                if whole and whole > 0:
                    sums[tag] = whole
            whole = sums.pop("ProceedsFromIssuanceOrSaleOfEquity", 0)  # often the sum of the others
            if total := round(max(whole, sum(sums.values()))):
                kinds[kind] = total
        whole = self.yearly(FINANCING, day, end)
        if whole is None and (part := self.so_far(FINANCING[0], day, end)):
            whole, days = part[1], min(days, part[0]) if part[1] > 1.25 * sum(kinds.values()) else days
        named = sum(kinds.values())
        if whole and whole > 1.25 * named:
            kinds["all"] = round(whole)
        elif days < 365 and whole and whole <= 1.1 * named and self.yearly(FINANCING, day, end) is not None:  # no room for more in the months before: the sums are those of the whole year
            days = 365
        return [kinds, days] if kinds else None

    def at(self, tags, day, end):
        """The first of these balance sheet figures that is there for that day."""
        for tag in tags:
            found = [row[VALUE] for row in self.known(tag, day) if row[END] == end]
            if found:
                return found[-1]
        return None

    def diluted(self, day, end):
        """Shares from options, awards, warrants and notes that the result per share already counts: the average with them less the one without, in the newest quarter. 0 at a loss, where a report leaves them all out."""
        basic, with_them = ({row[START]: row[VALUE] for row in self.known(tag, day) if row[END] == end and row[START]} for tag in (AVERAGES[0], AVERAGES[2]))
        both = [start for start in basic if start in with_them]
        if not both:
            return 0
        start, cover = max(both), self.cover(day)
        if not cover or basic[start] < cover[0] / 20:  # in thousands
            return 0
        more = with_them[start] - basic[start]
        return round(more) if 0 < more < basic[start] else 0

    def _filled(self, tag, day, end):
        """The sum of a year of a figure that reports only name when there is one: a report of the same months without it says that there was none."""
        rows = {(row[START], row[END]): row[VALUE] for row in self.known(tag, day) if row[START]}
        whole = {(row[START], row[END]) for name in FINANCING for row in self.known(name, day) if row[START]}
        year = max((key for key in whole if 350 <= _days(*key) <= 380 and 0 < _days(key[1], end) < 300), key=lambda key: key[1], default=None)
        now = year and next((key for key in whole if key[1] == end and abs(_days(year[1], key[0])) <= 8), None)
        part = now and next((key for key in whole if abs(_days(key[1], end) - 365) <= 10 and abs(_days(key[0], year[0])) <= 8), None)
        if not part or not any(key in rows for key in (year, now)):
            return None
        return max(0, rows.get(year, 0) + rows.get(now, 0) - rows.get(part, 0))

    def locked(self, day, end):
        """Cash that is pledged or set aside for something, which cash() leaves out."""
        both = sum(self.at((tag,), day, end) or 0 for tag in ("RestrictedCashCurrent", "RestrictedCashNoncurrent"))
        return both or self.at(("RestrictedCash", "RestrictedCashAndCashEquivalents"), day, end) or 0

    def cash(self, day, end):
        """Cash and the securities that a company could sell for it, or None when no cash is reported. Companies file it under many names, and some file a zero or a wrong unit under the usual one."""
        cash = self.at(CASH, day, end)
        if cash is None:
            return None
        one = lambda tag: self.at((tag,), day, end) or 0
        usual, restricted, plain = map(one, CASH)
        if plain > FAR_APART * max(usual, 0):
            cash = max(cash, plain)
        elif usual > 0 and THOUSANDS[0] <= restricted / usual <= THOUSANDS[1]:
            cash = usual * 1000
        soon, notes = max(map(one, INVESTED)), one(NOTES)
        if soon:
            later = max(map(one, LATER)) or min(one(LONG), max(notes - soon, 0))
        else:
            later = max(one(WHOLE), notes if notes > CLEARLY * cash else 0, *map(one, LATER), *(one(tag) for tag in WITHIN_A_YEAR))
        if cash + soon + later > (self.at(("Assets",), day, end) or math.inf):  # a part was counted twice
            later = 0
        return max(cash + soon + later, self.at(TOGETHER, day, end) or 0)

    def filed_since(self, day, since, forms, item=""):
        """[(filed, form, report, document)] of the filings after since, up to day."""
        first, last = bisect.bisect_right(self.filings, (since, "~")), bisect.bisect_right(self.filings, (day, "~"))
        return [(filed, form, report, document) for filed, form, items, report, document in self.filings[first:last] if form.startswith(forms) and (not item or item in items.split(","))]

    def more(self, day, last_quarter=False):
        """How many shares warrants, options and convertible papers could still add, as last reported within 400 days. None if nothing was. A report has them for the quarter and for the year so far: the largest counts, or with last_quarter the newest."""
        found, cover = [], self.cover(day)
        for tag in MORE:
            rows = [row for row in self.known(tag, day) if _days(row[END], day) <= 400]
            if rows:
                newest = max(row[END] for row in rows)
                rows = [row for row in rows if row[END] == newest]
                latest = max((row[START] for row in rows if row[START]), default=None) if last_quarter else None
                row = max((row for row in rows if not latest or row[START] == latest), key=lambda row: row[VALUE])
                if 0 < row[VALUE] < 1000 and row[VALUE] % 1:  # written in millions, "18.6"
                    row = (*row[:VALUE], row[VALUE] * 1e6, *row[VALUE + 1:])
                value = self._thousandfold(self.known(tag, day), row[VALUE], cover[0]) if cover else row[VALUE]
                split = self.split(row[FILED], day) if cover and value > cover[0] else None  # shares merged since are still counted one by one in it
                found.append(value * split if split and split < .7 else value)
        return max(found) if found else None

    @staticmethod
    def _thousandfold(rows, value, shares):
        """Without the three zeros too many that some reports have: then it is over twice all shares, ends in them, and no other report has anything near it that doesn't."""
        newest = sorted(rows, key=lambda row: row[END])[-3:]
        if value > (1 if shares > 1e8 else 5) * shares and value % 1000 == 0 and all(row[VALUE] % 1000 == 0 for row in newest) and value // 1000 < shares:
            return value // 1000
        limit = TWICE
        while value > limit * shares and value % 1000 == 0 and not any(row[VALUE] % 1000 and row[VALUE] > value / 30 for row in rows):
            value, limit = value // 1000, TWICE / 4  # once that is found, a second time is likely
        return value

    def sales(self, day):
        """The filings of the past year that offer shares or say that some were sold: a plan (S-3), a sale to the public (S-1), its terms (424B5, 424B4) and a private one (8-K, item 3.02)."""
        ago = day - YEAR
        found = self.filed_since(day, ago, ("S-3", "S-1", "424B5", "424B4")) + self.filed_since(day, ago, ("8-K",), "3.02")
        return sorted((one for one in found if not one[1].endswith("/A")), reverse=True)  # a corrected filing is no second one

    def look(self, day):
        """All facts that the rating uses, from what had been filed by that day."""
        cover, assets = self.cover(day), self.known("Assets", day)
        if not cover or not assets:
            return None
        end = max(row[END] for row in assets[-8:])
        total = self.at(("Assets",), day, end)
        if _days(end, day) > FRESH + 95 or not total or total < LEAST_ASSETS:
            return None
        operating, cash = self.yearly(OPERATING, day, end), self.cash(day, end)
        if operating is None or cash is None:
            return None
        ago, before = day - YEAR, day - 2 * YEAR
        splits = [self.split(before, ago), self.split(ago, day)]
        profit = self.yearly(("NetIncomeLoss", "ProfitLoss"), day, end)
        return {"end": end, "report": cover[2], "shares": cover[0], "counted": cover[1], "assets": total, "equity": self.at(EQUITY, day, end), "profit": profit, "operating": operating, "cash": cash,
                "months": cash / -operating * 12 if operating < 0 else None, "grown": self.growth(ago, day), "more": self.more(day), "grown2": self.growth(before, ago), "reverse": any(split is not None and split < .7 for split in splits),
                "takedowns": len(self.filed_since(day, ago, ("424B5", "424B4"))), "resales": len(self.filed_since(day, ago, ("424B3",))),
                "shelf": len(self.filed_since(day, day - 3 * YEAR, ("S-3",))), "s1": len(self.filed_since(day, ago, ("S-1",))),
                "private": len(self.filed_since(day, ago, ("8-K",), "3.02")), "delist": len(self.filed_since(day, ago, ("8-K",), "3.01"))}


LEVELS = ("Low", "Some", "High", "Very High")


def left_out(industry):
    """Banks, insurers, funds, real estate and companies that only hold cash to buy another one, by the SEC's industry code. They live from other people's money."""
    return not str(industry or "").isdigit() or 6000 <= int(industry) <= 6799


def _held(value, low, high):
    return min(max(value, low), high)


def signs(look):
    """What the weights are for, as numbers, from what look() gives."""
    assets, log = look["assets"], math.log
    months = 240 if look["months"] is None else _held(look["months"], 0, 240)
    return {
        "used": _held(look["operating"] / assets, -1.5, .4), "profit": _held((look["profit"] or 0) / assets, -2, .4), "loses": float(look["operating"] < 0), "months": math.log1p(months),
        "equity": _held((look["equity"] or 0) / assets, -1, 1), "cash": _held(look["cash"] / assets, 0, 1), "size": math.log10(assets),
        "grown": log(_held(look["grown"] or 1, .7, 4)), "before": log(_held(look["grown2"] or 1, .7, 4)), "unclear": float(look["grown"] is None),
        "terms": math.log1p(look["takedowns"]), "resales": math.log1p(look["resales"]), "plan": float(look["shelf"] > 0), "public": float(look["s1"] > 0), "private": math.log1p(look["private"]),
        "more": math.log1p(_held((look["more"] or 0) / look["shares"], 0, 3)), "reverse": float(look["reverse"]), "notice": float(look["delist"] > 0),
    }


def chance(look, model):
    """The chance, 0 to 1, of a quarter more shares within a year, as the weights have it."""
    found = signs(look)
    return 1 / (1 + math.exp(-model["start"] - sum(weight * found[name] for name, weight in model["weights"].items())))


def corrected(chance, model):
    """The chance as it came true: how often ratings near this one were followed by a quarter more shares, with a straight line between the groups."""
    said, came = model["said"], model["came"]
    place = next(place for place in range(1, len(said)) if chance <= said[place])
    part = (chance - said[place - 1]) / (said[place] - said[place - 1])
    return came[place - 1] + part * (came[place] - came[place - 1])


def true_chance(look, model):
    return round(corrected(chance(look, model), model), 3)


def level(chance, model):
    """0 to 3, see LEVELS."""
    return sum(chance >= limit for limit in model["limits"])


# What moves a rating: the ten signs that the page names, each with its weights
PARTS = {
    "losses": ("used", "profit", "loses"), "cash": ("months", "cash"), "debt": ("equity",), "small": ("size",), "sold": ("grown", "before", "unclear"),
    "plans": ("terms", "resales", "plan", "public"), "private": ("private",), "more": ("more",), "reverse": ("reverse",), "notice": ("notice",),
}


def pushes(look, model):
    """How much each of the ten signs moves the log-odds away from those of a usual company. With base() they add up to the chance."""
    found = signs(look)
    return [round(sum(model["weights"][name] * (found[name] - model["usual"][name]) for name in parts), 3) for parts in PARTS.values()]


def base(model):
    """The log-odds of a company with the usual number of each sign."""
    return model["start"] + sum(weight * model["usual"][name] for name, weight in model["weights"].items())
