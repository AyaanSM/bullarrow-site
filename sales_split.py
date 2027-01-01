"""Where a company's sales come from: its products or businesses, and the places it sells to. Pure rules, nothing is drawn or fetched.

The figures are the parts that a company names in its yearly report to the SEC (fetch_sales_split.py). Companies often give the same
sales twice, as "Product" and again as phones and tablets, so a list is only used if its parts add up to the whole company's sales:

- The parts chosen are the largest set that adds up to the total, within rounding.
- What is left out must be a sum of chosen parts, or there must be so few parts that they can't add up by chance.
- Two different sets that fit equally well, or none, leave the list out. A blank is better than a wrong split.
"""

import re

import numpy as np
import pandas as pd

MOST_PARTS = 16  # with more, adding up by chance gets likely
BY_CHANCE = .01  # the most that a sum by chance may be expected
NEARLY_ALL = .95
ALL = .99  # of the sales, from which a list says nothing
AXES = {"products": "ProductOrService", "businesses": "BusinessSegments", "places": "Geographical"}
LABELS = {"Revenues": 0, "RevenuesNetOfInterestExpense": 1}  # the whole income comes before the sales alone
USED = {*AXES.values(), "ConsolidationItems", ""}
HEAD_OFFICE = "ConsolidationItems=CorporateNonSegment"
BETWEEN = re.compile(r"ConsolidationItems=(?!OperatingSegments)[^;]+")  # head office, and what is taken out or put back between the businesses and the whole
WITHOUT_MEANING = re.compile(r"ConsolidationItems=OperatingSegments;|ConcentrationRiskByBenchmark=[^;]*Revenue[^;]*;|ConcentrationRiskByType=GeographicConcentrationRisk;")
LOOSE = .01  # of all sales, the most that may belong to no part, such as currency hedges


def _rounded_to(values):
    """1,000,000 if every figure is in whole millions. Dollar amounts that end in other digits give 1."""
    unit = 1
    while unit < 1e9 and all(round(value) % (unit * 10) == 0 for value in values):
        unit *= 10
    return unit if unit in (1e3, 1e5, 1e6) else 1e6 if unit > 1e6 else 1e3 if unit > 1e3 else 1


def add_up(values, total):
    """The positions of the parts that make up the total, or None."""
    count = len(values)
    if not 2 <= count <= MOST_PARTS or total <= 0:
        return None
    values = np.asarray(values, float)
    unit = _rounded_to([*values, total])
    room = unit * (count + 1) / 2 + .5  # each figure can be off by half its last digit
    if values.sum() < total - room:
        return None
    chosen = ((np.arange(2 ** count)[:, None] >> np.arange(count)) & 1).astype(bool)
    sums = chosen @ values
    fits = chosen[(np.abs(sums - total) <= room) & (chosen.sum(axis=1) >= 2)]
    if not len(fits):
        return None
    sizes = fits.sum(axis=1)
    best = fits[sizes == sizes.max()]
    if len(best) > 1:
        return None
    best = best[0]
    kept = values[best]
    parents = chosen[:2 ** len(kept), :len(kept)] @ kept
    explained = all((np.abs(parents - value) <= room).any() for value in values[~best])
    apart = 2 * max(abs(kept.sum() - total), unit / 2)
    if not explained and 2 ** count * apart / total > BY_CHANCE:
        return None
    return np.flatnonzero(best).tolist()


def _named(lines, *axes):
    """Name and sales of the parts that are told apart by these axes only. With two axes the sales of one name are added up."""
    wanted, first, out = frozenset(axes), {}, {}
    rows = [(segments, value, not WITHOUT_MEANING.search(segments)) for kinds, segments, value in zip(lines["kinds"], lines["segments"], lines["value"]) if kinds == wanted]
    for segments, value, _ in sorted(rows, key=lambda row: not row[2]):  # a business can be there twice, the second time with what it sold to the company's others
        said = dict(one.split("=", 1) for one in segments.strip(";").split(";"))
        first.setdefault(tuple(said[axis] for axis in axes), value)
    for names, value in first.items():
        out[names[0]] = out.get(names[0], 0.0) + value
    return pd.Series(out, dtype=float).rename_axis("name")


def lists(lines, axis):
    """The lists that could split the sales along an axis, the plainest first."""
    own = _named(lines, axis)
    rest = lines.loc[lines["segments"].fillna("").str.strip(";").eq(HEAD_OFFICE), "value"].sum()
    head = pd.Series({"CorporateNonSegment": rest}, dtype=float)
    yield own
    if axis != AXES["places"] or len(own) > 1:
        yield pd.concat([own, head])
    between = lines[lines["segments"].fillna("").str.strip(";").str.fullmatch(BETWEEN)].drop_duplicates("segments")["value"].sum()
    if between > 0 and between != rest and axis != AXES["places"]:  # such as JPMorgan, whose head office has sales that are partly taken out again
        yield pd.concat([own, pd.Series({"CorporateNonSegment": between}, dtype=float)])
    if axis == AXES["products"]:  # products named only inside the business that sells them, such as Search in Google Services
        inside = _named(lines, axis, AXES["businesses"])
        businesses = _named(lines, AXES["businesses"])
        if len(own) or len(inside):
            yield inside
            yield pd.concat([own, inside, businesses, head])
    else:  # places named only for one of its products or businesses, such as Netflix's for streaming
        for other in AXES.values():
            if other != axis:
                yield pd.concat([own, _named(lines, axis, other)])
    if axis == AXES["businesses"]:  # with what they sold to each other taken out of each, such as Exxon's
        for more in ((), (AXES["places"],)):
            yield pd.concat([_named(lines, axis, *more).add(_moved(lines, axis, *more), fill_value=0), head])


def _moved(lines, *axes):
    """What is taken out of each part or put back, for what the parts sold to each other."""
    wanted, out = frozenset((*axes, "ConsolidationItems")), {}
    for segments, value in {segments: value for kinds, segments, value in zip(lines["kinds"], lines["segments"], lines["value"]) if kinds == wanted}.items():
        name = segments.split(f"{axes[0]}=", 1)[1].split(";")[0]
        out[name] = out.get(name, 0.0) + value
    return pd.Series(out, dtype=float)


def _loose(lines, total):
    """What the parts add up to where a small amount of all sales belongs to none of them, the likeliest first."""
    own = {axis: _named(lines, axis) for axis in AXES.values()}
    between = lines[lines["segments"].fillna("").str.strip(";").str.fullmatch(BETWEEN)].drop_duplicates("segments")["value"]
    found = [total - between[between < 0].sum(), total - between.sum()] + [total - values[values < 0].sum() for values in own.values()]
    sums = [values.sum() for values in own.values() if len(values) > 1]
    found += [one for at, one in enumerate(sums) if any(abs(one - other) <= _rounded_to([one, other]) for other in sums[at + 1:])]  # two lists agree, such as Alphabet's businesses and places
    found += [value for values in own.values() for value in values]  # one part is nearly everything and is split itself, such as Netflix's streaming
    return list(dict.fromkeys(one for one in found if one != total and abs(one - total) <= LOOSE * total))


def _labels(lines, total):
    whole = lines[lines["segments"].isna()]
    return [name for name in dict.fromkeys(whole["tag"].sort_values(key=lambda tags: tags.map(LABELS).fillna(len(LABELS)))) if (whole.loc[whole["tag"].eq(name), "value"] - total).abs().le(LOOSE * total).any()]


def _of_one_kind(lines, total):
    """The figures under one label of the total at a time, as a company can cut its sales up in one way under each. Then all of them."""
    if "tag" in lines and lines["tag"].nunique() > 1:
        for name in _labels(lines, total):
            some = lines[lines["tag"].eq(name)]
            if some["segments"].notna().any():
                yield some
    yield lines


def parts(lines, axis):
    """Name and sales of each part along one axis in one report's lines of one year, or None. The lines hold segments and value."""
    whole = lines[lines["segments"].isna()]
    if "tag" in whole:
        whole = whole.assign(rank=whole["tag"].map(LABELS).fillna(len(LABELS))).sort_values(["rank", "value"], ascending=[True, False])
    else:
        whole = whole.sort_values("value", ascending=False)
    whole = whole["value"]
    if whole.empty:
        return None
    lines = lines.drop_duplicates([name for name in ("tag", "segments", "value") if name in lines])
    lines = lines.assign(kinds=lines["segments"].fillna("").str.replace(WITHOUT_MEANING, "", regex=True).str.strip(";").str.split(";").map(lambda found: frozenset(one.split("=")[0] for one in found)))
    lines = lines[[kinds <= USED for kinds in lines["kinds"]]]
    if not any(axis in kinds for kinds in lines["kinds"]):
        return None
    trivial = None
    # Next to all of its income a company can give its sales alone, such as Walmart's without membership fees.
    totals = [total for total in whole.unique() if total >= NEARLY_ALL * whole.max() and total > 0]
    totals += [near for total in totals for near in _loose(lines, total)]
    kinds, tried = {}, set()
    def ways(total):
        for some in _of_one_kind(lines, total):
            key = tuple(some.index)
            if key not in kinds:
                kinds[key] = list(lists(some, axis))
            yield from kinds[key]
    for total, own in ((total, own) for total in totals for own in ways(total)):
        # A part named on two axes, such as Amazon Web Services, has the same sales on both.
        own = own[own.gt(0)].sort_values(ascending=False)
        own = own[~own.duplicated() & ~own.index.duplicated()]
        if (total, *own.items()) in tried:
            continue
        tried.add((total, *own.items()))
        found = add_up(own.to_numpy(), total)
        if found:
            table = own.iloc[found].rename("value").rename_axis("name").reset_index()
            table = table.assign(share=table["value"] / total)
            if table["share"].max() < ALL:
                return table
            trivial = table if trivial is None else trivial  # such as Chevron's reported businesses together and the rest
    return trivial


LONGEST_WORD = 18  # Telecommunications
GLUED = re.compile(r"(?<=[a-z]{3})(and|of|the)(?=[A-Z])")  # HomeandAccessories
WHOLE_WORDS = ("Brand", "Thailand", "Island", "Demand", "Poland", "Finland", "Ireland", "Iceland", "Zealand", "Switzerland", "Netherland", "Land", "Band", "Inland", "Strand", "Midland", "Maryland", "Cleveland", "Mainland", "England", "Homeland", "Command", "Highland", "Upland", "Sand", "Stand", "Farmland", "Woodland")
SAID = {
    "NonUs": "Outside the US", "OtherCountries": "Other Countries", "ProductAndServiceOther": "Other", "CorporateNonSegment": "Head Office and Other", "AllOtherSegments": "Other",
    "EMEA": "Europe, Middle East and Africa", "US": "United States", "GB": "United Kingdom", "CN": "China", "HK": "Hong Kong", "TW": "Taiwan", "KR": "South Korea", "Product": "Products", "Service": "Services",
    "APACGeographicRegion": "Asia Pacific", "LaccGeographicRegion": "Latin America, Canada and the Caribbean", "GoogleSearchOther": "Google Search and Other", "YouTubeAdvertisingRevenue": "YouTube Ads", "GoogleAdvertisingRevenue": "Google Advertising", "SubscriptionsPlatformsAndDevicesRevenue": "Subscriptions, Platforms and Devices", "GMPD": "Global Medical Products and Distribution",
    "ServiceOther": "Other Services", "ProductOther": "Other Products", "RestOfWorld": "Rest of the World", "RestOfTheWorld": "Rest of the World", "OilReserves": "Oil", "NaturalGasReserves": "Natural Gas", "NaturalGasLiquidsReserves": "Natural Gas Liquids", "SubscriptionAndCirculation": "Subscriptions", "NIKEBrand": "Nike Brand", "GeographicDistributionDomestic": "Domestic", "GeographicDistributionInternational": "International", "ESystemsSegment": "E-Systems", "ESystems": "E-Systems", "IPhone": "iPhone", "IPad": "iPad",
}
COUNTRIES = {
    "CA": "Canada", "DE": "Germany", "JP": "Japan", "MX": "Mexico", "AU": "Australia", "SG": "Singapore", "BR": "Brazil", "IL": "Israel", "FR": "France", "IN": "India", "MY": "Malaysia", "ES": "Spain",
    "NL": "Netherlands", "CH": "Switzerland", "IT": "Italy", "PL": "Poland", "IE": "Ireland", "PH": "Philippines", "VN": "Vietnam", "ID": "Indonesia", "ZA": "South Africa", "NO": "Norway", "CO": "Colombia",
    "TH": "Thailand", "AE": "United Arab Emirates", "SE": "Sweden", "BE": "Belgium", "DK": "Denmark", "AT": "Austria", "FI": "Finland", "NZ": "New Zealand", "AR": "Argentina", "CL": "Chile", "PE": "Peru", "TR": "Turkey",
    "SA": "Saudi Arabia", "PR": "Puerto Rico", "CZ": "Czechia", "PT": "Portugal", "RU": "Russia", "UA": "Ukraine", "HU": "Hungary", "RO": "Romania", "LU": "Luxembourg", "MO": "Macau", "BM": "Bermuda", "CR": "Costa Rica",
    "EG": "Egypt", "NG": "Nigeria", "KW": "Kuwait", "QA": "Qatar", "GR": "Greece", "PK": "Pakistan", "BD": "Bangladesh", "UY": "Uruguay", "PA": "Panama", "DO": "Dominican Republic", "GT": "Guatemala", "EC": "Ecuador",
}
LEFTOVER = re.compile(r"^(?:All )?(?:Other|Others|Head Office and Other|Rest of|Corporate)\b|(?<! and )\bOther$")  # these come last. "Insurance and Other" is a part of its own
GENERAL = {"Product", "Service", "ProductAndServiceOther", "ProductOther", "ServiceOther"}  # says nothing about what is sold
PLACE_WORDS = re.compile(r"^(Domestic|International|Foreign|NonUs|US|UnitedStates|NorthAmerica|Americas?|Europe|EMEA|Asia|APAC|LatinAmerica|GreaterChina|China|Japan|Canada|RestOf\w+|Other\w*)(Segment|AsiaPacific|MiddleEast\w*|Pacific)*$")
SMALL = {"And": "and", "Of": "of", "The": "the", "For": "for", "In": "in", "To": "to", "Excluding": "excluding", "Including": "including"}


JOINING = {"and", "of", "the", "for", "in", "to", "from", "with", "other", "non"}
GLUED_WORD = 13  # letters, from which a word that no other company uses may be several


def vocabulary(names):
    """The words that at least three companies use in the names of their parts. names has one collection for each company."""
    seen = {}
    for number, own in enumerate(names):
        for name in own:
            for word in re.findall(r"[A-Z]?[a-z]+", name):
                seen.setdefault(word.lower(), set()).add(number)
    return {word for word, users in seen.items() if len(users) >= 3 and len(word) >= 4} | JOINING


def unglued(name, words):
    """Babyandchildcareproducts as BabyAndChildcareProducts, if all of it can be read as words that others use."""
    def cut(found):
        text = found[0].lower()
        if len(text) < GLUED_WORD or text in words:
            return found[0]
        best = {0: []}
        for end in range(2, len(text) + 1):
            ways = [best[start] + [text[start:end]] for start in range(max(0, end - 20), end - 1) if start in best and text[start:end] in words]
            if ways:
                best[end] = min(ways, key=len)
        return "".join(word.title() for word in best[len(text)]) if len(text) in best else found[0]
    return re.sub(r"[A-Z]?[a-z]+", cut, name)


NO_NAME = re.compile(r"(?:Group|Segment|ProductLine|Region|Division)[A-Z0-9]?(?:Segment|Member)?$")


def readable(names):
    """Whether the names can be written in words and say something. Some are filed in small letters without spaces, such as Clearingandtransactionfees, or as Group1."""
    return sum(bool(NO_NAME.match(name)) for name in names) < 2 and max(len(word) for name in names for word in said(name).split()) <= LONGEST_WORD


def only_places(names):
    """Whether these businesses are regions, as at Best Buy, which has a domestic and an international one."""
    return all(PLACE_WORDS.match(name) or name == "CorporateNonSegment" for name in names)


def said(name):
    """The part's name in words. The SEC's file writes it without spaces and cuts some words short."""
    if name in SAID:
        return SAID[name]
    if name == "UnitedStatesOfAmerica":
        return "United States"
    if name in COUNTRIES:
        return COUNTRIES[name]
    filed = name
    name = re.sub(r"^EntityWideDisclosureOnGeographicAreas", "", re.sub(r"(Segment|Member)s?$", "", name)).replace("A.Pacific", "AsiaPacific").replace("U.S.", "US").replace("UnitedStatesOfAmerica", "UnitedStates").replace("UnitedStates", "US")
    name = re.sub(r"(?<=[a-z])(Revenues?|Sales)$", "", name)
    name = GLUED.sub(lambda found: found[1] if name[:found.end()].endswith(WHOLE_WORDS) else found[1].title(), name)
    words = re.findall(r"[A-Z]{2,}(?=[A-Z][a-z]|\d|$|and)|[A-Z]?[a-z.'’]+|[A-Z]+|\d+(?:\.\d+)?%?", name)
    return " ".join(word if not at else SMALL.get(word, word) for at, word in enumerate(words)) or filed
