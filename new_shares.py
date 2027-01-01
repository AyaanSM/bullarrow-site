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
TOGETHER = ("CashCashEquivalentsAndShortTermInvestments",)
FAR_APART = 20  # times as much plain cash as cash with equivalents, which should include it: the second is a mistake or a part
THOUSANDS = (900, 1100)  # times as much with restricted cash: the figure was filed in thousands
EQUITY = ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")
MORE = ("AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount", "ClassOfWarrantOrRightOutstanding")  # shares that warrants, options and convertible papers could still add
TAGS = (*MORE, COVER, *AVERAGES, *OPERATING, *CASH, *INVESTED, *WITHIN_A_YEAR, *TOGETHER, *EQUITY, "Assets", "NetIncomeLoss", "ProfitLoss")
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

    def cover(self, day):
        """The newest count of shares on the cover of a report, as (count, its day, report, filed), or None."""
        rows = [row for row in self.known(COVER, day)[-6:] if row[VALUE] > 0]
        if not rows or _days(rows[-1][FILED], day) > FRESH:
            return None
        newest = max((row for row in rows if row[FILED] == rows[-1][FILED]), key=lambda row: row[END])
        averages = [value for (_, start, end), value in self.by_report.get(newest[REPORT], {}).items() if value > 0 and _days(end, newest[END]) < 200]
        if averages and not max(averages) / 2 <= newest[VALUE] <= max(averages) * 5:  # a mistake, or a reverse split that only the cover has
            return None
        return newest[VALUE], newest[END], newest[REPORT], newest[FILED]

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
        ratio = statistics.median(ratio for filed, ratio in ratios if filed == max(ratios)[0])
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

    def at(self, tags, day, end):
        """The first of these balance sheet figures that is there for that day."""
        for tag in tags:
            found = [row[VALUE] for row in self.known(tag, day) if row[END] == end]
            if found:
                return found[-1]
        return None

    def cash(self, day, end):
        """Cash and what can be turned into it within a year, or None when no cash is reported. Companies file it under many names, and some file a zero or a wrong unit under the usual one."""
        cash = self.at(CASH, day, end)
        if cash is None:
            return None
        usual, restricted, plain = (self.at((tag,), day, end) or 0 for tag in CASH)
        if plain > FAR_APART * max(usual, 0):
            cash = max(cash, plain)
        elif usual > 0 and THOUSANDS[0] <= restricted / usual <= THOUSANDS[1]:
            cash = usual * 1000
        invested = max((self.at((tag,), day, end) or 0) for tag in INVESTED) or self.at(WITHIN_A_YEAR, day, end) or 0
        return max(cash + invested, self.at(TOGETHER, day, end) or 0)

    def filed_since(self, day, since, forms, item=""):
        """[(filed, form, report, document)] of the filings after since, up to day."""
        first, last = bisect.bisect_right(self.filings, (since, "~")), bisect.bisect_right(self.filings, (day, "~"))
        return [(filed, form, report, document) for filed, form, items, report, document in self.filings[first:last] if form.startswith(forms) and (not item or item in items.split(","))]

    def more(self, day):
        """How many shares warrants, options and convertible papers could still add, as last reported within 400 days. None if nothing was."""
        found, cover = [], self.cover(day)
        for tag in MORE:
            rows = [row for row in self.known(tag, day) if _days(row[END], day) <= 400]
            if rows:
                newest = max(row[END] for row in rows)
                row = max((row for row in rows if row[END] == newest), key=lambda row: row[VALUE])
                value = self._thousandfold(self.known(tag, day), row[VALUE], cover[0]) if cover else row[VALUE]
                split = self.split(row[FILED], day) if cover and value > cover[0] else None  # shares merged since are still counted one by one in it
                found.append(value * split if split and split < .7 else value)
        return max(found) if found else None

    @staticmethod
    def _thousandfold(rows, value, shares):
        """Without the three zeros too many that some reports have: then it is over twice all shares, ends in them, and no other report has anything near it that doesn't."""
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


def level(chance, model):
    """0 to 3, see LEVELS."""
    return sum(chance >= limit for limit in model["limits"])


# What moves a rating, each with its signs and whether the reports bear it out: the name of a reason must be true by itself
REASONS = {
    "losses": (("used", "profit", "loses"), lambda look: look["operating"] < 0 or (look["profit"] or 0) < 0),
    "cash": (("months", "cash"), lambda look: look["months"] is not None and look["months"] < 24),
    "debt": (("equity",), lambda look: look["equity"] is not None and look["equity"] < 0),
    "small": (("size",), lambda look: look["assets"] < 1e8),
    "sold": (("grown", "before"), lambda look: max(look["grown"] or 1, look["grown2"] or 1) >= 1.1),
    "plans": (("terms", "resales", "plan", "public"), lambda look: look["takedowns"] + look["resales"] + look["shelf"] + look["s1"] > 0),
    "private": (("private",), lambda look: look["private"] > 0),
    "more": (("more",), lambda look: (look["more"] or 0) >= .1 * look["shares"]),
    "reverse": (("reverse",), lambda look: look["reverse"]),
    "notice": (("notice",), lambda look: look["delist"] > 0),
}


def reasons(look, model):
    """The names of what raises the rating most above that of a usual company, the strongest first."""
    found = signs(look)
    raised = {name: sum(model["weights"][sign] * (found[sign] - model["usual"][sign]) for sign in parts) for name, (parts, true) in REASONS.items() if true(look)}
    return sorted((name for name, much in raised.items() if much > .1), key=lambda name: -raised[name])
