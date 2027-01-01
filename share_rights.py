"""What can still turn into shares of a company: each warrant and each paper that can be converted, as its newest report has them in its data.

Pure logic: no Streamlit, no network and no file access. build_new_shares.py downloads the data of a report (XML) and calls read().

A report names an amount, a price and a day for each series of warrants or notes, each with the name of its series. The facts of one series are put
together here. Nothing is guessed: a series without a number of shares is left out, one without a price or an end is shown without it.
"""

import datetime
import html.parser
import io
import itertools
import re
from xml.etree import ElementTree

XBRL = "{http://www.xbrl.org/2003/instance}"
DIMENSION = "{http://xbrl.org/2006/xbrldi}"
WANTED = re.compile(r"Warrant(?!y)|Convert|Conversion|Antidilutive|TemporaryEquityShares|PreferredStockShares|DebtInstrument(Face|Carry|Maturity)|NotesPayable|SharesIssuable")
NUMBER = ("ClassOfWarrantOrRightOutstanding", "ClassOfWarrantOrRightNumberOfSecuritiesCalledByWarrantsOrRights")  # the first that there is, on the newest day
PRICE = ("ClassOfWarrantOrRightExercisePriceOfWarrantsOrRights1", "ClassOfWarrantOrRightExercisePriceOfWarrantsOrRights")
UNTIL = ("WarrantsAndRightsOutstandingMaturityDate", "ClassOfWarrantOrRightExpirationDate", "WarrantsExpirationDate")
TERM = ("WarrantsAndRightsOutstandingTerm", "ClassOfWarrantOrRightTerm", "WarrantsTerm")
SERIES = ("ClassOfWarrantOrRightAxis", "DebtInstrumentAxis", "SubsidiarySaleOfStockAxis", "LongtermDebtTypeAxis", "StatementClassOfStockAxis", "TypeOfArrangementAxis", "CounterpartyNameAxis", "RelatedPartyTransactionsByRelatedPartyAxis", "AwardTypeAxis", "BusinessAcquisitionAxis")  # what a series is called by, in this order
SILENT = re.compile(r"^(CommonStock|CommonClassA|Class[AB]?CommonStock|CommonStockWarrants?|Warrants?|SubsequentEvent|Minimum|Maximum)Member$")  # names that say nothing
GENERAL = re.compile(r"^(ConvertibleDebt|ConvertibleNotesPayable|SecuredDebt|SeniorNotes|NotesPayable\w*|RelatedParty|PrivatePlacement)$")  # names that only say what kind of paper it is
NOTES = re.compile(r"arrant|Convert|StockholdersEquity|Antidilutive|SubsequentEvent")
LATELY = 400  # days
MOSTLY_TURNED = .3  # books that hold less of a note than this have only the rest of it
PILED = 24  # series that a company has at most, the largest
ROUNDED = .02  # by how much a sum may be above the total that the report names
ALMOST_FREE = .05  # dollars. Below it a warrant was paid for with the share, and is as good as a share
FOREVER = 15  # years. Warrants that are said to run longer are a mistake in the data
TABLE = "AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount"
KINDS = (("warrants", r"warrant"), ("preferred", r"preferred|series [a-z]\b(?!.*(warrant|note))"), ("notes", r"convert|exchangeable|notes?(?![a-z])|debenture|debt|loan"), ("options", r"option"), ("awards", r"restricted|rsu|psu|performance|award|stock ?unit|share ?unit|espp|purchase ?plan|vest|phantom|deferred"))


def facts(xml):
    """[(name, value, first day, last day, {axis: member})] on papers that can turn into shares."""
    root = ElementTree.parse(io.BytesIO(xml)).getroot()
    about = {}
    for context in root.iter(f"{XBRL}context"):
        period = {part.tag.removeprefix(XBRL): (part.text or "").strip()[:10] for part in context.find(f"{XBRL}period")}
        names = {part.get("dimension").split(":")[-1]: "".join(part.itertext()).strip().split(":")[-1] for part in context.iter() if part.tag.startswith(DIMENSION) and part.get("dimension")}
        about[context.get("id")] = (period.get("startDate"), period.get("instant") or period.get("endDate"), names)
    out = []
    for fact in root:
        name, text = fact.tag.rpartition("}")[2], (fact.text or "").strip()
        if fact.get("contextRef") in about and text and len(text) < 40 and not name.endswith("TextBlock") and WANTED.search(name):
            out.append((name, text, *about[fact.get("contextRef")]))
    return out


def number(text):
    try:
        return float(text)
    except ValueError:
        return None


def day(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def years(text):
    """5.5 from P5Y6M, or from 5.5."""
    found = re.fullmatch(r"P(?:([\d.]+)Y)?(?:([\d.]+)M)?(?:([\d.]+)D)?", text)
    if not found or not any(found.groups()):
        return None
    return sum(float(part or 0) / share for part, share in zip(found.groups(), (1, 12, 365)))


def series(names):
    """What a paper is called in the data, without what says nothing."""
    called = (re.sub(r"(Common|CommonStock|StockPurchase|Purchase|Stock)?Warrants?$", "", names[axis].removesuffix("Member")) for axis in SERIES if axis in names and not SILENT.match(names[axis]))
    return tuple(dict.fromkeys(name for name in called if name))


def plain(called):
    """"July 2026 Offering" from July2026OfferingMember."""
    called = [name for name in called if not GENERAL.match(name)] or called
    words = [re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[a-z])(?=\d)", " ", re.sub(r"^A(?=\d)", "", name)) for name in called]
    return ", ".join(dict.fromkeys(words))[:80]


def warrants(rows, end):
    """[[name, shares, price, last day, day of the facts]] of each series that is still there at the end of the report. rows are facts, end its last day."""
    groups = {}
    for name, text, _, last, names in rows:
        if "RangeAxis" in names or "StatementScenarioAxis" in names or any("Reserved" in member for member in names.values()):
            continue
        group = groups.setdefault(series(names), {"count": {}, "price": {}, "until": {}, "term": {}, "used": [], "left": {}})
        value = number(text)
        if name in NUMBER and value is not None:
            group["count"].setdefault(last, {})[NUMBER.index(name)] = value
        elif name in PRICE and value is not None:
            group["price"][last] = value
        elif name in UNTIL and day(text):
            group["until"][last] = text
        elif name in TERM and years(text):
            group["term"][last] = years(text)
        elif name == "WarrantsAndRightsOutstandingMeasurementInput" and "ExpectedTerm" in names.get("MeasurementInputTypeAxis", "") and value is not None:
            group["left"][last] = value
        elif "Exercise" in name and "Share" in name and not re.search("Price|Value|Proceeds|PerShare", name) and value:
            group["used"].append((last, value))
    out = []
    for called, group in groups.items():
        if not group["count"]:
            continue
        lots = {}  # one name can stand for two series of different years: then their prices differ
        for when in sorted(group["count"]):
            price = group["price"].get(when) or next((group["price"][near] for near in sorted(group["price"], key=lambda near: abs((day(near) - day(when)).days)) if len(set(group["price"].values())) == 1 or abs((day(near) - day(when)).days) <= 5), None)
            counts = group["count"][when]
            if 0 in counts or price not in lots:
                lots[price] = (when, counts[min(counts)], 0 in counts)
        newest_total = max((when for when, _, sure in lots.values() if sure), default=None)
        for price, (when, count, sure) in lots.items():
            if count < 1 or newest_total and when < newest_total and sure:
                continue
            if any(last >= when and abs(used / count - 1) < .01 for other, its in groups.items() if set(called) <= set(other) and called or other == called for last, used in its["used"]):  # all used up since
                continue
            until = group["until"].get(when) or (next(iter(group["until"].values())) if len(set(group["until"].values())) == 1 else None)
            if not until and (left := {near: day(near) + datetime.timedelta(days=round(365.25 * term)) for near, term in group["left"].items()}):
                whole = lambda last: abs((last - day(when)).days / 365.25 - round((last - day(when)).days / 365.25))
                best = min(left.values(), key=whole) if len(lots) > 1 else left[max(left)]
                until = str(best) if len(lots) == 1 or whole(best) < .15 else None
            if not until and (term := group["term"].get(when) or (next(iter(group["term"].values())) if len(set(group["term"].values())) == 1 else None)) and len(lots) == 1:
                until = str(day(when) + datetime.timedelta(days=round(365.25 * term)))
            if until and when == end and not group["until"] and _whole(group["term"]) and abs((day(until) - _years_after(day(end), day(until).year)).days) <= 2:
                until = None  # the term they were given for, not what is left of it: Eve's public warrants of 2022 would run until 2031
            if until and (day(until) - day(when)).days > FOREVER * 365.25:  # 24 years in place of 24 months
                until = None
            if until and until < end:
                continue
            if price and price > ALMOST_FREE and "prefunded" in "".join(called).lower():  # that is what was paid for it, not what is still due
                price = None
            out.append([called, round(count), price, until, when])
    return out


def _whole(terms):
    """Whether a company names whole years only, as when it gave its warrants out."""
    return bool(terms) and all(abs(term - round(term)) < .01 for term in terms.values())


def _years_after(one, year):
    """The same day of another year."""
    return one.replace(year=year, day=min(one.day, 28)) + datetime.timedelta(days=max(0, one.day - 28))


def fits(one, other):
    return abs(one[1] / other[1] - 1) < .002 and (one[2] is None or other[2] is None or one[2] == other[2])


def once(found):
    """Each series once. One that stands there twice, with and without its name, gives its price and its last day to the one that stays."""
    out = []
    for one in sorted(found, key=lambda each: (each[4], len(each[0])), reverse=True):
        twin = next((other for other in out if fits(one, other) and (set(one[0]) <= set(other[0]) or set(other[0]) <= set(one[0]))), None)
        if twin:
            twin[2], twin[3] = twin[2] or one[2], twin[3] or one[3]
        else:
            out.append(list(one))
    return out


def apart(found):
    """Without the lines that are the sum of others, such as all warrants of one sale next to its series A and B."""
    out = sorted(found, key=lambda one: -one[1])[:PILED]
    for whole in out[:]:
        parts = [one for one in out if one is not whole and 0 < one[1] < whole[1]]
        if any(abs(sum(one[1] for one in some) - whole[1]) <= max(2, whole[1] * .0005) for size in (2, 3, 4) for some in itertools.combinations(parts, size)):
            out.remove(whole)
    return out


def chosen(found, total, end):
    """([the series that are still there], whether their number is checked). total is what the report's note on earnings per share has for all warrants.

    Counts of the last day of the report come first. Older ones, such as those of the day of issue, may have been used or merged since. They only count
    while all fit into the total, or without a total, when they are of the last year."""
    found = once(found) if total else apart(once(found))
    later, now, old = ([one for one in found if keep(one[4])] for keep in (lambda when: when > end, lambda when: when == end, lambda when: when < end))
    sums = [one for one in now if not one[0]]
    named = [one for one in now if one[0]]
    if not total and len(sums) == 1 and len(named) > 1 and sums[0][1] >= .9 * sum(one[1] for one in named):
        total = sums[0][1]
    named += [one for one in sums if not any(abs(one[1] / (total or -1) - 1) < .02 for _ in (0,)) or not named and not old]
    if not total:
        recent = str(day(end) - datetime.timedelta(days=LATELY))
        return sorted(named + [one for one in old if one[4] >= recent and not any(fits(one, other) for other in named)], key=lambda one: -one[1]) + later, False
    out = []
    for one in sorted(named, key=lambda each: -each[1]) + sorted(old, key=lambda each: each[4], reverse=True):
        if sum(each[1] for each in out) + one[1] <= total * (1 + ROUNDED) and not any(one[4] < end and fits(one, other) and other[4] == end for other in out):
            out.append(one)
    if not out and sums:
        out = sums[:1]
    return sorted(out, key=lambda one: -one[1]) + later, True


def kind(name):
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name.removesuffix("Member")).lower()
    return next((kind for kind, pattern in KINDS if re.search(pattern, words)), "other")


def table(rows, end):
    """{kind: shares} that the report's note on earnings per share leaves out, for the newest period. {} without it."""
    newest = {}
    for name, text, first, last, names in rows:
        value = number(text)
        if name == TABLE and last == end and value is not None and len(names) == 1:
            (member,) = names.values()
            if member not in newest or (first or "") > newest[member][0]:
                newest[member] = (first or "", value)
    out = {}
    for member, (_, value) in newest.items():
        if value:
            out[kind(member)] = out.get(kind(member), 0) + round(value)
    return out


OWED = ("DebtInstrumentFaceAmount", "DebtInstrumentCarryingAmount", "ConvertibleNotesPayable", "ConvertibleLongTermNotesPayable", "ConvertibleDebt", "ConvertibleDebtNoncurrent")
INTO = ("DebtInstrumentConvertibleConversionPrice1", "DebtInstrumentConvertibleConversionRatio1")


def same(one, other):
    return abs(one[1] / other[1] - 1) < .01 and abs(one[2] / other[2] - 1) < .01 and set(one[0]) & set(other[0])


def notes(rows, end, now=None):
    """[[name, amount owed, price of a share, last day, shares, day of the amount]] of notes that their owners can turn into shares.

    Only notes with an amount and a fixed price. A note whose newest amount is nothing is paid back or already turned into shares. now is
    the number of shares today: a sum that stands for a large part of it has to be called convertible, and ten times it is a mistake in the data."""
    recent = str(day(end) - datetime.timedelta(days=LATELY))
    groups = {}
    for name, text, _, last, names in rows:
        if "RangeAxis" in names or "StatementScenarioAxis" in names or not series(names):
            continue
        group = groups.setdefault(series(names), {"owed": {}, "price": {}, "until": {}, "left": {}})
        value = number(text)
        if name in OWED and value is not None:
            group["owed"].setdefault(last, []).append(value)
            if name == "DebtInstrumentCarryingAmount":
                group["left"][last] = value
        elif name == INTO[0] and value:
            group["price"][last] = value
        elif name == INTO[1] and value:
            # shares for each $1,000 as a rule, for each dollar in some reports
            group["price"].setdefault(last, round(1000 / value if value > 1 else 1 / value, 4))
        elif name == "DebtInstrumentMaturityDate" and day(text):
            group["until"][last] = text
    out = []
    for called, group in groups.items():
        if not group["owed"] or not group["price"]:
            continue
        when = max(group["owed"])
        amount, price = max(group["owed"][when]), group["price"][max(group["price"])]
        if 0 < group["left"].get(when, amount) < MOSTLY_TURNED * amount:  # Rocket Lab names what was still owed before, $154 million, next to the $1.3 million that are left
            amount = group["left"][when]
        until = group["until"][max(group["until"])] if group["until"] else None
        if amount < 1000 or when < recent or until and until < end:
            continue
        part = amount / price / now if now else 0
        if part > 10 or part > .5 and not re.search(r"Convert|Exchang", "".join(called)):
            continue
        out.append([called, round(amount), price, until, round(amount / price), when])
    single = []
    for one in sorted(out, key=lambda one: (one[5], len(one[0])), reverse=True):
        if not any(same(one, other) for other in single):
            single.append(one)
    return sorted(single, key=lambda one: -one[4])


# ---------------------------------------------------------------- tables of the notes

HEADS = (("price", r"exercise ?price|strike|price per|price"), ("until", r"expir|maturit|terminat|end date"), ("skip", r"fair|liabilit|value|issu(ed|ance) date|date (of issu|issued)|grant|life|term|years|exercised|cancel|proceeds"), ("count", r"number|outstanding|warrants|shares|underlying|balance|20\d\d"))
TOTAL = re.compile(r"(?i)^(sub)?total|^balance|^outstanding|^warrants outstanding,? (at|as of|end)|^$")
IN_NAME = re.compile(r"(?i)exercise price of \$ ?([\d,]*\.?\d+)")
ABOUT = .35  # by how much a table of the last day may differ from the total, as that can leave out some or count others with them
CHANGE = re.compile(r"(?i)^(sub)?total|weighted|^vested|^(warrants )?(outstanding|exercisable)|^balance|granted|^issued?\b(?!.{12})|exercised|expired|forfeit|cancel")
DAY = r"[A-Z][a-z]+\.? ?(\d{1,2})?,? ?20\d\d|[\d/]+"
AVERAGE = "All warrants, average price"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def amount(text):
    """5000 from "5,000", 0 from a dash, None from words."""
    text = re.sub(r"[$\s]|\(\w\)$", "", text)
    if re.fullmatch(r"[\u2014\u2013-]+", text):
        return 0
    return float(text.replace(",", "")) if re.fullmatch(r"\d[\d,]*(\.\d+)?|\.\d+", text) else None


def written_day(text):
    """"2029-12-16" from "December 16, 2029", "12/16/2029", "Dec 2029" or "2029"."""
    if found := re.search(r"([A-Z][a-z]{2})[a-z]*\.? ?(\d{1,2})?,? ?(20\d\d)", text):
        month = next((number for number, name in enumerate(MONTHS, 1) if name.startswith(found[1])), None)
        try:
            return month and str(datetime.date(int(found[3]), month, int(found[2] or 28)))
        except ValueError:
            return None
    if found := re.search(r"(\d{1,2})/(\d{1,2})/(20)?(\d\d)\b", text):
        try:
            return str(datetime.date(2000 + int(found[4]), int(found[1]), int(found[2])))
        except ValueError:
            return None
    return f"{text}-12-31" if re.fullmatch(r"20\d\d", text) else None


def laid_out(rows):
    """({column: what it holds}, [(name, [(column, text)])]) of a table, from the words above its columns. rows are [[column, width, text]]."""
    rows = [cells for row in rows if (cells := [[at, width, text] for at, width, raw in row if (text := raw.replace("\u200b", "").strip())])]
    first = next((number for number, row in enumerate(rows) if number and any(amount(text) is not None and not re.fullmatch(r"20\d\d", text) for _, _, text in row)), None)
    if first is None:
        return {}, []
    heads = {}
    for row in rows[:first]:
        for at, width, text in row:
            heads[at] = [max(width, heads.get(at, [0])[0]), f"{heads[at][1] if at in heads else ''} {text}"]
    about = lambda at: " ".join(text for start, (width, text) in sorted(heads.items()) if start <= at < start + width).lower()
    lines, columns, kinds = [], {}, {}
    for row in rows[first:]:
        at, _, text = row[0]
        name = text if amount(text) is None and text != "$" and not (at and re.fullmatch(DAY, text)) else ""
        cells = [(at, text) for at, _, text in (row[1:] if name else row) if text not in ("$", ")", "%")]
        lines.append((name, cells))
        for at, text in cells:
            columns.setdefault(at, []).append(text)
    for at, texts in columns.items():
        words = about(at) or about(at - 1)
        kinds[at] = next((kind for kind, pattern in HEADS if re.search(pattern, words)), None)
        if kinds[at] != "until" and sum(bool(written_day(text)) and amount(text) is None for text in texts) > len(texts) / 2:
            kinds[at] = "until" if re.search("expir|matur|terminat", words) else "skip"
    return kinds, lines


def listed(rows):
    """[(sum, whether the table's own total says the same, [[name, shares, price, last day]])], one for each column of a table that counts warrants."""
    kinds, lines = laid_out(rows)
    named = sum(bool(IN_NAME.search(name)) for name, _ in lines) > 1
    if "price" not in kinds.values() and not named or "count" not in kinds.values():
        return []
    get = lambda cells, kind: next((text for at, text in cells if kinds.get(at) == kind), "")
    out = []
    for column in sorted(at for at, kind in kinds.items() if kind == "count"):
        found, own = [], False
        for name, cells in lines:
            value = next((amount(text) for at, text in cells if abs(at - column) <= 1 and amount(text) is not None), None)
            if not value:
                continue
            price, until = amount(get(cells, "price")), written_day(get(cells, "until"))
            if price is None and named and (said := IN_NAME.search(name)):
                price = float(said[1].replace(",", ""))
            if len(found) > 1 and (not name or TOTAL.search(name)) and abs(value / sum(line[1] for line in found) - 1) < .01:
                own = True
                break
            if CHANGE.search(name) or price is None and not until and not named:
                continue
            found.append([re.sub(r"(?i)[, ]*with (an )?exercise price.*", "", name) if named else name, value, price, until])
        if found:
            out.append((sum(line[1] for line in found), own, found))
    return out


def averaged(tables, total, end):
    """All warrants in one line with their average price, from the last line of a table of their changes. [] without one."""
    for rows in tables:
        kinds, lines = laid_out(rows)
        if "price" not in kinds.values() or "count" not in kinds.values() or not re.search(r"(?i)average", str(rows[:6])) or not re.search(r"(?i)warrant", str(rows)):
            continue
        for name, cells in lines[::-1]:
            at_end = written_day(name) == end
            if at_end or re.search(r"(?i)outstanding|balance|exercisable", name):
                count, price = ((next((amount(text) for at, text in cells if kinds.get(at) == kind), None)) for kind in ("count", "price"))
                times = next((times for times in (1, 1000) if count and price and abs(count * times / total - 1) < (ABOUT if at_end else .03)), None)
                if times:
                    return [[(AVERAGE,), round(count * times), price, None, end]]
    return []


def from_tables(tables, total, end):
    """The warrants of the table that adds up to the report's total, or by itself to about that, which can leave out those paid in advance: [[(name,), shares, price, last day, end]], else []."""
    best, off = [], None
    for rows in tables:
        if not re.search(r"(?i)warrant", str(rows)):
            continue
        for whole, sure, found in listed(rows):
            times = min((1, 1000), key=lambda times: abs(whole * times / total - 1))
            far = abs(whole * times / total - 1)
            if far < (ABOUT if sure else .03) and (sure or len(found) > 1 or far < .001) and (off is None or (far > .03, -len(found)) < off):
                off = (far > .03, -len(found))
                best = [[(re.sub(r"\s*\(\w\)$", "", name),), round(shares * times), price, until, end] for name, shares, price, until in found if not until or until >= end]
    return best


MOST = .6  # of the warrants have to have a price of their own. Else all are shown in one line with their average price
SHOWN = 12  # lines of one kind that a company gets at most, the largest first
STAFF = 1  # as many shares for staff as there are: such a figure has three zeros too many
SMALL = .001  # of its shares. Smaller lines only count in the total


def year_before(rows, end):
    """The last day of the business year before, from the first day of the newest period that the report tells of. None when it can't be told."""
    first = min((first for _, _, first, last, _ in rows if last == end and first), default=None)
    return first and str(day(first) - datetime.timedelta(days=1))


def told(rows, end, now, tables=()):
    """What can still turn into shares of a company with now shares today: {"lines": [[kind, name, shares, price, last day, day of the count, amount owed]], "totals": {kind: shares}, "checked": whether the warrants add up to the report's total}.

    tables are those of its notes, [[[column, width, text]]]. One that adds up to the total takes the place of the series in the data, as it has names and last days."""
    totals = {kind: shares for kind, shares in table(rows, end).items() if not (kind in ("options", "awards") and shares > STAFF * now and shares % 1000 == 0)}
    for kind in ("other", "options", "awards"):  # a line for everything, or the same number under two names
        rest = [shares for other, shares in totals.items() if other != kind]
        if rest and any(abs(totals.get(kind, 0) / whole - 1) < .01 for whole in (*rest, sum(rest)) if whole > SMALL * now):
            del totals[kind]
    total = totals.get("warrants")
    found = warrants(rows, end)
    if any(name == NUMBER[0] and last == end and not names and number(text) == 0 for name, text, _, last, names in rows):  # "no warrants outstanding": those of the last year's end have ended
        found = [one for one in found if one[4] != year_before(rows, end)]
    found, checked = chosen(found, total, end)
    if total and (better := from_tables(tables, total, end)):
        holes = lambda some: sum(one[1] for one in some if one[2] is not None or one[3])
        if holes(better) >= .98 * holes([one for one in found if one[4] <= end]):
            found, checked = better + [one for one in found if one[4] > end], True
    if total and sum(one[1] for one in found if one[2] is not None and one[4] <= end) < MOST * total and (better := averaged(tables, total, end)):
        found, checked = better + [one for one in found if one[4] > end], True
    found = [one for one in found if one[1] <= 10 * now]
    got = sum(one[1] for one in found if one[4] <= end)
    lines = [["warrants", plain(one[0]) if len(one[0]) != 1 or " " not in one[0][0] else one[0][0][:80], *one[1:], None] for one in sorted(found, key=lambda one: -one[1]) if one[1] >= SMALL * now][:SHOWN]
    for line in lines:
        if line[3] is None and (said := re.search(r"(?<![\d.])(\d{1,3}\.\d\d)(?![\d.])", line[1])):  # "7.75 Warrants"
            line[3] = float(said[1])
    owed, most = [], totals.get("notes")
    for one in notes(rows, end, now):  # the report's own total says how many there can be
        if one[4] >= SMALL * now and (not most or sum(each[4] for each in owed) + one[4] <= most * 1.1):
            owed.append(one)
    lines += [["notes", plain(one[0]), one[4], one[2], one[3], one[5], one[1]] for one in owed[:SHOWN]]
    return {"lines": lines, "totals": totals, "checked": bool(checked and total and abs(got / total - 1) < .05)}


class Tables(html.parser.HTMLParser):
    """The tables of a note, each [[[column, width, text]]] without empty cells."""

    def __init__(self):
        super().__init__()
        self.done, self.open = [], []  # tables can stand in tables

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.open.append({"rows": [], "at": 0, "cell": None})
        elif self.open and tag == "tr":
            self.open[-1] |= {"at": 0, "cell": None}
            self.open[-1]["rows"].append([])
        elif self.open and tag in ("td", "th") and self.open[-1]["rows"]:
            table, width = self.open[-1], int(re.sub(r"\D", "", dict(attrs).get("colspan") or "") or 1)
            table["cell"] = [table["at"], width, ""]
            table["at"] += width
            table["rows"][-1].append(table["cell"])

    def handle_data(self, data):
        if self.open and self.open[-1]["cell"]:
            self.open[-1]["cell"][2] += data

    def handle_endtag(self, tag):
        if tag == "table" and self.open:
            rows = [[[at, width, words] for at, width, text in row if (words := " ".join(text.split()))] for row in self.open.pop()["rows"]]
            self.done.append([row for row in rows if row])
        elif self.open and tag in ("td", "th"):
            self.open[-1]["cell"] = None


def tables_of(xml):
    """The tables on warrants in the notes of a report."""
    out = []
    for fact in ElementTree.parse(io.BytesIO(xml)).getroot():
        if fact.tag.endswith("TextBlock") and NOTES.search(fact.tag) and re.search(r"(?i)warrant", fact.text or ""):
            reader = Tables()
            reader.feed(fact.text)
            out += [rows for rows in reader.done if 2 <= len(rows) <= 60 and re.search(r"(?i)warrant|exercise price", f"{fact.tag} {rows}") and rows not in out]
    return out


def read(xml, end, now):
    """told() for the data of a report as the SEC has them."""
    return told(facts(xml), end, now, tables_of(xml))
