"""What an SEC filing says about a sale of shares: how many, at what price, for how much money, with which warrants.

terms() reads prospectuses (424B), their pages of fees and news filings (8-K). Nothing is guessed: what isn't said in so many words, or doesn't fit
the other figures of the same filing, stays None. say() puts it into a sentence.
"""

import datetime
import re

MONEY = r"(?:US)?\$ ?(\d[\d,]*(?:\.\d+)?)(?: ?(million|billion))?"
COUNT = r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)? (?:million|billion))"
STOCK = r"(?:(?:newly|new|issued|unregistered|restricted|registered|fully|paid|validly|of|its|our|the|Company’s|Company's|Class|A|B|authorized|but|unissued|aggregate) )*(?:shares|ordinary shares|common shares|American Depositary Shares|ADSs|common stock)\b"
NAMES = {"million": 1e6, "billion": 1e9}
HEAD = 30_000
SAME = .15  # by how much money and shares times price may differ


def number(text, unit=None):
    if unit is None and " " in text:
        text, unit = text.split(" ", 1)
    return float(text.replace(",", "").rstrip(".")) * NAMES.get(unit, 1)


def first(pattern, text, least=0.0, most=1e12):
    """The first number the pattern finds that is not out of the question."""
    for found in re.finditer(pattern, text, re.I):
        value = number(found[1], found[2] if found.re.groups > 1 else None)
        if least <= value <= most:
            return value
    return None


def warrants(text):
    """[number of shares, [prices]] of the paid-for warrants given with a sale."""
    count = []
    for found in re.finditer(r"warrants? ?(?:\([^)]{0,120}\) ?)?(?:to (?:purchase|acquire|buy)|exercisable for) (?:up to )?(?:an aggregate (?:of )?)?(?:up to )?(?:an additional )?" + COUNT, text, re.I):
        if not re.search(r"(?:pre-?funded|placement agent|underwriter|representative)[^ ]{0,4} $|outstanding|existing|previously|original", text[max(0, found.start() - 60):found.start()], re.I):
            count.append(number(found[1]))
    prices = []
    for found in re.finditer(r"(?:exercisable at|(?:exercise|strike) price(?: per (?:share|ADS|warrant share)[^$.]{0,40})? ?(?:of|equal to|is)|based on a per share price of [^$.]{0,40}of) " + MONEY, text, re.I):
        price = number(found[1], found[2])
        if .02 <= price <= 2000 and not re.search(r"pre-?funded|options?\b|placement agent|representative", text[max(0, found.start() - 90):found.start()], re.I) and price not in prices:
            prices.append(price)
    several = {}  # "Series A warrants for 12.5 million shares and series B warrants for 12.5 million" are 25 million
    for found in re.finditer(r"Series ([A-Z]|\d)(?:-\d)? (?:Common (?:Stock )?|Purchase )?Warrants? to (?:purchase|acquire|buy) (?:up to )?(?:an aggregate (?:of )?)?(?:up to )?" + COUNT, text, re.I):
        several[found[1].upper()] = max(several.get(found[1].upper(), 0), number(found[2]))
    if count and len(several) > 1:
        count.append(sum(several.values()))
    return [round(max(count)), sorted(prices)] if count and prices else None


def fees(text):
    """A page of fees: what kind of paper was registered, how many, at what price, for how much."""
    rows = re.search(r"Fees to be Paid (.{0,1500}?)(?:Fees Previously Paid|Total Offering)", text)
    row = rows[1] if rows else text[:2500]
    total = first(r"maximum aggregate offering price of the securities to which the prospectus relates is " + MONEY, text) or first(r"Total Offering Amounts: " + MONEY, text)
    if re.search(r"\bEquity\b", row) and not re.search(r"preferred|depositary shares", row, re.I):
        found = re.search(r"Equity (.{0,160}?) (?:457\([a-z]\)|Other) ([\d,]+) \$ ?([\d.,]+) \$ ?([\d,.]+)", row)
        one = {"kind": "resale" if re.search(r"resale|selling (?:stock|share)holder|secondary", text, re.I) else "sale", "gross": total}
        if not found or number(found[2]) <= 1000:  # only a sum of dollars: to be sold over time
            return one | ({"kind": "bit by bit"} if one["kind"] == "sale" else {})
        return one | {"shares": number(found[2]), "price": number(found[3])}
    return {"kind": "debt" if re.search(r"\bDebt\b|notes|preferred|depositary", row, re.I) else "other"}


NOT_YET = re.compile(r"potential|additional gross|if (?:all|fully|the)|exercise (?:of|in full)|exercised|not less than|at least|merger|effective time|up to \$", re.I)


def came(word, text):
    """The proceeds a news filing names as received for this sale, not what warrants or a merger may bring one day."""
    for found in re.finditer(word + r" proceeds[^.$]{0,170}?" + MONEY, text, re.I):
        value = number(found[1], found[2])
        if value >= 1e5 and not NOT_YET.search(text[max(0, found.start() - 170):found.end()].rsplit(". ", 1)[-1]):
            return value
    return None


OFFERS = r"\bwe are (?:hereby )?(?:offering|selling) (?:an aggregate of |up to )?"
RECEIVE = r"(?:estimate|expect) (?:that )?(?:the |our )?net proceeds[^.$]{0,160}? " + MONEY


def expected(text):
    """The same where the sum stands first: "approximately $100.0 million in gross proceeds"."""
    for found in re.finditer(MONEY + r" (?:in|of) (?:aggregate |total )?gross proceeds", text, re.I):
        if number(found[1], found[2]) >= 1e5 and not re.search(NOT_YET.pattern + r"|up to|may receive", text[max(0, found.start() - 170):found.end()].rsplit(". ", 1)[-1], re.I):
            return number(found[1], found[2])
    return None


def prospectus(text):
    head, top = text[:HEAD], text[:5000]
    early = re.search(r"SUBJECT TO COMPLETION|preliminary prospectus supplement (?:and the accompanying prospectus )?(?:is|are) not", text[:9000], re.I)
    loan = re.search(OFFERS + MONEY + r" (?:in )?(?:aggregate )?principal amount of (?:our |the )?([^(]{0,90})", top, re.I)
    if loan and not early:
        if not re.search(r"convertible|exchangeable", loan[3], re.I):
            return {"kind": "debt"}
        return {"kind": "notes", "gross": number(loan[1], loan[2]), "net": first(RECEIVE, text, 1e5)}
    plain = re.search(OFFERS + COUNT + r" shares (?:\([^)]{0,40}\) )?of (?:our |the Company’s )?(?:class \w )?(?:common|ordinary)", top, re.I)  # a sale of notes at the same time is told in a filing of its own
    common = re.search(r"common (?:stock|shares)|ordinary shares|American depositary shares", text[:2500], re.I)
    if re.search(r"(?:notes|debentures|bonds) due|% [^.]{0,40}(?:notes|debentures)|principal amount|preferred (?:stock|shares)|preference share", text[:2000], re.I) and not plain and (not common or re.search(r"aggregate principal amount of[^.]{0,80}notes|\d{4} ?Notes", text[:1500], re.I)):
        return {"kind": "debt"}
    if early:
        return {"kind": "first version"}
    none = re.search(r"(?:will )?not (?:receive|receiving) any (?:of the )?(?:cash )?proceeds|we are not selling any", head, re.I)
    ours = first(r"\bwe are (?:hereby )?(?:offering|selling)[^.$]{0,160}? " + COUNT + r" " + STOCK, top, 1000)
    if re.search(r"(?:series \w+|perpetual|cumulative|convertible)[^.]{0,60}preferred|depositary shares", text[:1200], re.I) and not plain:
        return {"kind": "debt"}
    if none and not ours and re.search(r"selling (?:stock|share|security|unit) ?holders?|registered holders", text[:9000], re.I):
        return {"kind": "resale", "shares": first(r"(?:resale|resell|offer|sale|disposition)[^.]{0,300}? " + COUNT + r" " + STOCK, head, 1000) or first(COUNT + r" " + STOCK, top, 1000)}
    if re.search(r"prospectus supplement no\. ?\d", text[:3000], re.I) and not ours:  # news added to an older prospectus, mostly for the resale by holders
        return {"kind": "other"}
    firm = first(r"(?:we are|inc\.?|company|\bis) (?:hereby )?(?:offering|selling)[^.$]{0,160}? " + COUNT + r" " + STOCK, top, 1000)
    price = (first(r"(?:public offering|offering|purchase|sale) price (?:for|of|per)? ?(?:each |one )?[^$.]{0,110}?(?:is|of|equal to|at) " + MONEY, text[:9000], .01, 5000)
             or first(r"(?:public offering|offering|purchase) price(?: per \w+)?(?: ?\(\d\))? ?" + MONEY, text[:9000], .01, 5000) or first(r"at an? (?:public |offering |purchase )*price of " + MONEY, text[:9000], .01, 5000))
    bit = re.search(r"at[- ]the[- ]market|from time to time[^.]{0,80}(?:through|to or through)|(?:equity distribution|sales|distribution) agreement|controlled equity", text[:7000], re.I)
    if bit and not (firm and price):
        return {"kind": "bit by bit", "gross": first(r"(?:aggregate|maximum)[^.$]{0,120}?(?:up to )?" + MONEY, top, 1e5) or first(r"up to " + MONEY, top, 1e5)}
    ready = first(r"pre-?funded warrants?[^.]{0,260}?to (?:purchase|acquire) (?:up to )?(?:an aggregate of )?(?:up to )?" + COUNT, text[:9000], 1000) or 0
    ready = ready or first(COUNT + r" pre-?funded warrants", text[:9000], 1000) or 0
    shares = firm or first(COUNT + r" " + STOCK, text[:2500], 1000)
    net = first(RECEIVE, text, 1e5) or first(r"net proceeds (?:to us |from (?:this|the) offering |of |that we will receive )?[^$.]{0,200}?" + MONEY, text, 1e5)
    also = first(r"(?:also|and) (?:offering|selling) pre-?funded warrants to purchase (?:up to )?(?:an aggregate of )?" + COUNT, text[:9000], 1000)
    if shares and also:
        shares += also
    elif shares and ready:  # are they sold on top, or only what the warrants may be taken in? The money tells
        with_ready = not price or not net or abs(net / (price * (shares + ready)) - .93) < abs(net / (price * shares) - .93)
        lieu = re.search(r"warrants?,? to purchase (?:up to )?[^.]{0,90}\(or pre-?funded", text[:9000], re.I)
        shares += ready if with_ready and not (lieu and not net) else 0
    return {"kind": "sale", "shares": shares, "price": price, "net": net,
            "gross": first(r"gross proceeds[^.$]{0,160}?" + MONEY, text, 1e5), "warrants": warrants(head)}


HOLDERS = r"selling (?:stock|share|security|unit|warrant) ?holders?|registered holders|resale (?:from time to time )?by the"


def plan(text):
    """Who sells in a plan (S-3, S-1): "holders", "company" or "both", with the dollars the company may raise and the shares that holders may sell, where the first pages say so."""
    text = re.sub(r"\s+", " ", text)
    if re.search(r"Calculation of Filing Fee|EX-?FILING ?FEES", text[:600], re.I):  # only the page of fees: shares counted one by one are mostly those of holders, a round sum is the company's own
        count = first(r"(?:457\(\w\)|Other) ([\d,]{5,}) \$ ?[\d.,]+ \$", text, 1000)
        total = first(r"Total Offering Amounts:? " + MONEY, text, 1e5)
        ours = re.search(r"457\(o\)", text) or count and re.search(r"reinvestment|direct stock purchase", text, re.I)
        return {"who": "holders" if count and not ours else "both" if count else "company", "gross": None if count else total, "shares": count}
    start = re.search(r"subject to completion|preliminary prospectus|PROSPECTUS (?!SUPPLEMENT)", text[3000:])
    page = text[start.start() + 3000 if start else 0:][:HEAD]
    top = page[:9000]
    none = re.search(r"not (?:receive|receiving|be receiving) any (?:of the )?(?:cash |net )?proceeds|not (?:selling|offering) any (?:securities|shares|of our|common)|none of the proceeds", page, re.I)
    holders = re.search(HOLDERS, page, re.I)
    ours = re.search(r"\bwe(?:,? (?:and|or)[^.]{0,60}?)? may(?:,? from time to time,?| at any time| also)*,? (?:offer|sell|issue)\b|\bwe are (?:hereby )?(?:offering|selling)\b", top, re.I)
    may = first(r"\bwe(?:,? (?:and|or)[^.]{0,60}?)? may[^.$]{0,420}?(?:up to|exceed|aggregate)[^.$]{0,160}?" + MONEY, top, 1e5)
    if not holders or ours:
        may = may or first(r"up to " + MONEY + r"(?: in| of|,)?[^.]{0,120}?(?:securities|common stock|ordinary shares|shares|units|debt|preferred)", top, 1e5) or first(r"(?:aggregate|maximum|total)[^.$]{0,60}?offering price[^.$]{0,60}?" + MONEY, top, 1e5)
    sold = first(r"(?:resale|resell|offer|sale|disposition|sell|up to)[^.]{0,300}? " + COUNT + r" " + STOCK, top, 1000) or first(COUNT + r" " + STOCK, top, 1000) if holders else None
    return {"who": ("both" if ours or may else "holders") if holders and (none or not ours) else "both" if holders and sold else "company", "gross": may, "shares": sold}


def news(text):
    head = text[:HEAD]
    found = re.search(r"(?:issued?|issuance|sold|sell|sale|purchase|acquire|private placement)\b[^.$]{0,170}? " + COUNT + r" " + STOCK, head, re.I)
    one = {"kind": "private", "shares": found and number(found[1]), "warrants": warrants(head),
           "price": first(r"(?:purchase|offering|conversion|issue|subscription) price (?:per \w+ )?(?:of|equal to|was|is) " + MONEY + r"(?: per)?", head, .01, 5000) or first(r"at (?:an? (?:\w+ )?price of )?" + MONEY + r" per (?:share|ADS|unit)", head, .01, 5000),
           "gross": came("gross", text) or expected(head), "net": came("net", text)}
    if stake := first(r"price per (?:share|ADS|unit) of " + MONEY, head[:9000], .01, 5000):
        one["price"] = stake
    bought = {(found[1], found[2], "preferred" in found[3].lower()) for found in re.finditer(r"(?:purchase|sell|acquire|subscribe for) (?:an aggregate of |up to )?" + MONEY + r" of ((?:[^.$;]{0,60}?)(?:preferred|common|ordinary) (?:stock|shares))", head[:9000], re.I)}
    if bought and not one["gross"] and not one["net"]:  # "has agreed to purchase $550 million of Series C Convertible Preferred Stock"
        sums = [number(amount, unit) for amount, unit, _ in bought]
        if sum(sums) >= 1e5:
            return one | {"kind": "preferred" if max(zip(sums, (each[2] for each in bought)))[1] else "private", "gross": sum(sums), "shares": None, "price": None}
    turned = re.search(COUNT + r" shares of [^.$;]{0,70}?preferred stock", head[:9000], re.I)
    nominal = turned and re.search(r"price of \$ ?(?:1,000|10,000)(?:\.00)? per (?:share|preferred share)", head[:9000], re.I)
    if nominal and one["gross"]:
        into = first(r"conversion price (?:will be|is|of|equal to|was)[^$.]{0,40}" + MONEY, head, .001, 999)
        return one | {"kind": "preferred", "shares": round(one["gross"] / into) if into else None, "price": into}
    if (one["gross"] or one["net"]) and re.search(r"convertible (?:senior |secured |unsecured |promissory |subordinated )*(?:notes?|debentures?)|(?:notes?|debentures?)[^.]{0,60}convertible into", head, re.I):
        one["kind"] = "notes"
    got = one["gross"] or one["net"]
    if got and one["price"] and one["shares"] and abs(one["shares"] * one["price"] / got - 1) > SAME:  # the first number can be the least that was to be sold. The money tells which it is
        counts = [number(each[1]) for each in re.finditer(COUNT + r" " + STOCK, head, re.I)]
        one["shares"] = next((count for count in counts if abs(count * one["price"] / got - 1) < (.02 if one["gross"] else .1)), one["shares"])
    if one["price"] and one["price"] in (1000, 10000):  # the nominal value of a preferred share
        one |= {"price": None, "shares": None}
    got = one["gross"] or one["net"]
    if got and one["shares"] and got / one["shares"] > 400 and re.search(r"preferred", head, re.I):  # preferred shares that turn into many
        into = first(r"(?:each|per|one) (?:share of |preferred share)[^.;]{0,160}?convertible[^.;]{0,60}? into (?:approximately |up to )?(\d[\d,]*) ", head, 2, 1e6)
        one |= {"kind": "preferred", "shares": into and one["shares"] * into, "price": into and got / one["shares"] / into}
    ready = first(r"pre-?funded warrants?[^.]{0,200}?to (?:purchase|acquire) (?:up to )?(?:an aggregate of )?(?:up to )?" + COUNT, head[:9000], 1000)
    if one["kind"] == "private" and ready and one["gross"] and one["price"] and one["shares"] and abs((one["shares"] + ready) * one["price"] / one["gross"] - 1) < min(.05, abs(one["shares"] * one["price"] / one["gross"] - 1)):
        one["shares"] += ready
    if not one["gross"] and not one["net"]:
        if re.search(r"(?:conver(?:sion|ted)|exchange)[^.]{0,120}(?:notes?|preferred|debentures?|warrants?)", head, re.I):
            one["kind"] = "swap"
        elif re.search(r"(?:merger|acquisition|acquire|purchase agreement)[^.]{0,200}(?:consideration|shares)", head, re.I):
            one["kind"] = "payment"
    return one


def terms(form, text):
    """{"kind", "shares", "price", "gross", "net", "warrants"}. kind is sale, bit by bit, resale, debt, first version, private, payment, swap or other."""
    text = re.sub(r"\s+", " ", text)
    one = fees(text) if "EX-FILING FEES" in text[:200] or "Calculation of Filing Fee" in text[:300] else prospectus(text) if form.startswith("424") else news(text)
    one = {"shares": None, "price": None, "gross": None, "net": None, "warrants": None} | one
    if one["warrants"]:  # prices far from that of the sale belong to older warrants
        near = [price for price in one["warrants"][1] if not one["price"] or .5 <= price / one["price"] <= 3][:3]
        one["warrants"] = [one["warrants"][0], near] if near else None
    total = one["shares"] * one["price"] if one["shares"] and one["price"] else None
    if one["kind"] == "sale" and total:
        one["gross"] = total  # a sentence on proceeds may be about an older sale
        if one["net"] and not .7 <= one["net"] / total <= 1:
            one["net"] = None
    elif one["kind"] == "private" and total and one["gross"] and abs(total / one["gross"] - 1) > SAME:
        one["price"] = None
        if not .3 <= total / one["gross"] <= 2:
            one["shares"] = None
    if one["kind"] != "sale" and one["net"] and one["gross"] and not .6 <= one["net"] / one["gross"] <= 1.02:
        one["net"] = None
    if one["kind"] in ("sale", "private", "notes", "preferred"):
        one |= {"quiet": quiet(text), "years": years(text) if one["warrants"] else None}
    return one


SENTENCES = re.compile(r"(?<=[a-z0-9)” ]\.) (?=[A-Z“])")
DAYS = {"thirty": 30, "forty-five": 45, "sixty": 60, "ninety": 90, "one hundred eighty": 180, "one hundred and eighty": 180}


def quiet(text):
    """The days for which the company has promised its buyers or banks not to sell more, as its filing on a sale says. None when it doesn't."""
    found = []
    for said in SENTENCES.split(re.sub(r"\s+", " ", text)):
        own = re.search(r"\b(?:we\b|the company\b(?!['’]s))[^.;]{0,160}?\b(?:agreed|agree|may not|will not|shall not|are prohibited|subject to)\b", said, re.I)
        if not own or len(said) > 4000:
            continue
        rest = said[own.end():]
        when = re.search(r"(?:\bfor\b|period of|until|within|ending|through|expir\w+)[^.;]{0,70}?\b(\d{2,3}|" + "|".join(DAYS) + r")(?: ?\(\d+\))?(?:th)?[- ](?:calendar |trading )?days?\b", rest, re.I)
        if when and re.search(r"(?:\bnot\b|\bneither\b|restrict|prohibit|refrain|lock)[^;]{0,300}?(?:issu|offer|sell|sales?\b|dispos)", said, re.I) and not re.search(r"variable rate|meeting|registration statement (?:is|to be) (?:declared )?effective|agreed to file|effectiveness", rest[:when.end()], re.I):
            days = int(when[1]) if when[1].isdigit() else DAYS[when[1].lower()]
            if 20 <= days <= 365:
                found.append(days)
    return max(found, key=found.count) if found else None


def years(text):
    """How many years the warrants of a sale run, or None."""
    found = re.search(r"warrants?\b[^.$]{0,260}?(?:expire|exercisable (?:for|until|through)|term of)[^.$]{0,90}?\b(one|two|three|four|five|seven|ten|\d{1,2}(?:\.\d)?)(?:[- ]and[- ](?:one|a)[- ]half)?(?: \(\d+\.?\d*\))?[- ]years?\b", re.sub(r"\s+", " ", text)[:HEAD], re.I)
    value = found and ({"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "seven": 7, "ten": 10}.get(found[1].lower()) or float(found[1]))
    return value if value and 1 <= value <= 10 else None


def short(value):
    for size, name in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= size * .9995:
            return f"{float(f'{value / size:.3g}'):g}{name}"
    return f"{value:g}"


def dollars(price):
    return f"${price:,.2f}" if price < 1000 else f"${price:,.0f}"


def money(one):
    """The dollars a sale brought the company, after costs where they are named. None when the filing doesn't say."""
    return (one["net"] or one["gross"]) if one["kind"] in ("sale", "private", "notes", "preferred") else None


def say(one):
    kind, shares, got = one["kind"], one["shares"] and short(one["shares"]), money(one)
    extra = f", with warrants for {short(one['warrants'][0])} more at {' and '.join(dollars(price) for price in one['warrants'][1])}" if one["warrants"] else ""
    if kind == "bit by bit":
        return f"May sell up to ${short(one['gross'])} of new shares bit by bit" if one["gross"] else "May sell new shares bit by bit"
    if kind == "resale":
        return f"Holders may resell {shares} shares. No money for the company" if shares else "Holders may resell their shares. No money for the company"
    if kind in ("debt", "first version"):
        return {"debt": "Bonds or preferred stock, no common shares", "first version": "First version, without the price"}[kind]
    if kind in ("payment", "swap"):
        return f"Gave {shares + ' ' if shares else ''}shares {'as part of a deal' if kind == 'payment' else 'for debt, preferred stock or warrants'}{extra}"
    if not shares and not got:
        return None
    if kind == "notes":
        return f"Sold notes that can turn into {shares + ' ' if shares else ''}shares, about ${short(got)}{' after costs' if one['net'] else ' before costs'}{extra}"
    if kind == "preferred":
        return f"Sold preferred stock{f' that can turn into {shares} shares' if shares else ''}, about ${short(got)}{' after costs' if one['net'] else ' before costs'}{extra}"
    if not got and kind == "private":
        return f"Gave out {shares} shares privately{f' at {dollars(one['price'])}' if one['price'] else ''}. No sum named{extra}"
    price, costs = f" at {dollars(one['price'])}" if one["price"] else "", " after costs" if one["net"] else " before costs"
    return f"{'Sold' if kind == 'sale' else 'Sold privately'} {shares + ' ' if shares else ''}shares{price}{f', about ${short(got)}{costs}' if got else ''}{extra}"


NEAR = re.compile(r"at[- ]the[- ]market|\bATM\b|sales agreement|equity distribution agreement|controlled equity", re.I)
LEFT = (re.compile(MONEY + r"(?! ?(?:per|a) share)[^.$]{0,130}?(?:remain(?:s|ed|ing)?\b|(?:was|were|is|are|still) (?:still )?available|available (?:for|to be) (?:future |sale|sold|issu))", re.I),
        re.compile(r"(?:remaining|available|unsold|unused)[^.$]{0,90}?(?:of|was|were|is|totaled|under|approximately) (?:approximately |up to |an additional )*" + MONEY, re.I))


ENDED = re.compile(r"(?:suspend(?:ed|ing)|terminat(?:ed|ing))\b[^.]{0,120}(?:agreement|prospectus|offering|program|ATM)|(?:agreement|prospectus|offering|program|ATM)[^.]{0,60}(?:was|were|been) (?:suspended|terminated)", re.I)


LOANS = r"credit|borrow|repurchase|buyback|loan|facility|cash and cash|notes?\b|revolv|lease|for-sale|public float|commitment|royalty|warrant|redeem|outstanding|full amount|expired"
PROGRAM = re.compile(NEAR.pattern + r"|\b(?:Sales|Distribution|Offering|Issuance) Agreement|(?:Open Market|At Market)", re.I)


def _room_near(text):
    """The same, from the words around each mention of such a plan."""
    text, best = re.sub(r"\s+", " ", text), None
    for near in NEAR.finditer(text):
        part = text[max(0, near.start() - 500):near.end() + 900]
        if best and near.start() < best[2] + 900:
            continue
        for look in LEFT:
            for found in look.finditer(part):
                value = number(found[1], found[2])
                around = part[max(0, found.start() - 130):found.end() + 130]
                if 1e5 <= value <= 5e10 and not re.search(r"credit|borrow|repurchase|buyback|loan|facility|cash and cash|notes?\b|revolv|lease|for-sale|shelf|public float|commitment|registration statement", around, re.I) and not ENDED.search(text[max(0, near.start() - 700):near.end() + 1500]):
                    best = (value, around.strip(), near.start())
    return best and best[:2]


def room(text):
    """(dollars it may still sell bit by bit, the sentence that says so) from a quarterly or yearly report. None when it doesn't say."""
    if near := _room_near(text):
        return near
    text, best = re.sub(r"\s+", " ", text), None
    sentences = SENTENCES.split(text)
    for place, said in enumerate(sentences):
        if len(said) > 1500 or "$" not in said or not re.search(r"remain|available|unsold|unused|left to sell", said, re.I):
            continue
        before = " ".join(each for each in sentences[max(0, place - 2):place] if len(each) < 1500)
        if not PROGRAM.search(said) and not (re.search(r"offering|prospectus|shares", said, re.I) and PROGRAM.search(before)):
            continue
        for look in (*LEFT, LEFT_ALL):
            for found in look.finditer(said):
                value, part = number(found[1], found[2]), found[0] + said[found.end():found.end() + 60]
                if 1e5 <= value <= 5e10 and not re.search(LOANS, part, re.I) and not ENDED.search(" ".join((before[-500:], said, *sentences[place + 1:place + 3]))) and not re.search(r"during the|had been|20(?:1\d|2[0-4]),? (?:there|we|the)", found[0], re.I):
                    best = (value, said[max(0, found.start() - 200):found.end() + 160].strip())
    return best


LEFT_ALL = re.compile(MONEY + r"[^$]{0,160}?(?:all of which (?:remain|is|was|were)|left to sell|unsold)", re.I)
MONTHS = {"three": 3, "six": 6, "nine": 9, "twelve": 12, "year": 12}


NUMBER = r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?(?: (?:million|billion))?)"


def _both(said):
    """The same from a sentence with the quarter and the year so far side by side: "During the three and nine months ended September 30, 2026, we sold 0.1 million and 2.3 million shares for $0.1 million and $5.7 million, respectively"."""
    when = re.search(r"three(?: months)? and (six|nine)[- ]months?(?: periods?)? ended (\w+ \d+, 20\d\d)(?!,? and)", said, re.I)
    if not when or len(said) > 1200 or "respectively" not in said or not PROGRAM.search(said) or re.search(r"repurchas|buyback|bought back|\bpurchase \d", said, re.I):
        return None
    shares = re.search(NUMBER + r"(?: shares)? and " + NUMBER + r" (?:shares|ordinary shares|common shares|ADSs)", said, re.I)
    money = re.search(MONEY + r"(?! per) and (?:approximately )?" + MONEY + r"(?! per)", said, re.I)
    if not shares or not money:
        return None
    count, value = number(shares[2]), number(money[3], money[4])
    if value < 1e5 or count < 1000 or not .01 <= value / count <= 5000:
        return None
    return [datetime.datetime.strptime(when[2].title(), "%B %d, %Y").date(), MONTHS[when[1].lower()], count, value, said[:420]]


def drip(text):
    """[shares, dollars, months, the sentence] of what the company sold bit by bit in its business year so far, from its newest report. None when it doesn't say."""
    text, found = re.sub(r"\s+", " ", text), []
    for said in SENTENCES.split(text):
        if both := _both(said):
            found.append(both)
            continue
        if len(said) > 1200 or "$" not in said or not PROGRAM.search(said) or not re.search(r"\b(?:sold|issued|sales? of)\b", said) or re.search(r"respectively|table sets forth|in thousands", said):
            continue
        when = re.search(r"(three|six|nine|twelve|year)(?:[- ]months?)?(?:[- ]period)? ended (\w+ \d+, 20\d\d)", said, re.I)
        count = re.search(r"(?:sold|issued|sales? of)\b[^.$]{0,90}? " + COUNT + r" (?:shares|ordinary shares|common shares|ADSs)|" + COUNT + r" " + STOCK + r"[^.$]{0,60}(?:were|was|have been) sold", said, re.I)
        got = re.search(r"(?:proceeds|for|receiv\w+|generat\w+|rais\w+)[^$]{0,80}?" + MONEY + r"(?! per)", said[count.end():] if count else "", re.I)
        if when and count and got and abs(when.start() - count.start()) < 420:
            shares, value = number(count[1] or count[2]), number(got[1], got[2])
            if value >= 1e5 and shares >= 1000 and .01 <= value / shares <= 5000:
                found.append([datetime.datetime.strptime(when[2].title(), "%B %d, %Y").date(), MONTHS[when[1].lower()], shares, value, said[:420]])
    if not found:
        return None
    last = max(each[0] for each in found)
    one = max((each for each in found if each[0] == last), key=lambda each: (each[1], each[3]))
    return [round(one[2]), round(one[3]), one[1], one[4], str(last)]


def doubt(text):
    """Whether the report says that it may not be able to go on for a year."""
    text = re.sub(r"\s+", " ", text)
    for found in re.finditer(r"substantial doubt", text, re.I):
        around = text[max(0, found.start() - 260):found.end() + 260]
        if not re.search(r"(?:our|Company['’]s) ability to continue", around, re.I):
            continue
        if re.search(r"(?:concluded|determined|believes?) that (?:there is|there exists|these \w+ raise) substantial doubt", around, re.I) and not re.search(r"substantial doubt[^.]{0,160}(?:alleviated|not exist|mitigated|has been resolved)|(?:whether|if|had|previously)[^.]{0,40}(?:concluded|determined) that", around, re.I):
            return True  # "after evaluating these conditions, we have concluded that there is ..."
        if re.search(r"(?:raise|there is|exists?|cast|conclude|creat|express|indicat)[^.]{0,120}substantial doubt|substantial doubt exists", around, re.I) and not re.search(r"\b(?:no|not|whether|if|evaluat\w*|alleviat\w*|could|may|might|would|mitigat\w*)\b[^.]{0,140}substantial doubt|substantial doubt[^.]{0,120}(?:alleviated|not exist|mitigated|has been resolved)", around, re.I):
            return True
    return False


UNTIL = (r"((?:into|through|until|beyond|past|to) (?:at least )?(?:the )?(?:(?:end|middle|beginning|start) of (?:the )?)?(?:(?:early|late|mid|first|second|third|fourth|fiscal|year)[- ]?)*(?:quarter|half|part)?(?: of)?(?: the)?(?: fiscal| calendar)?(?: year)? ?(?:ended |ending )?(?:(?:January|February|March|April|May|June|July|August|September|October|November|December) (?:\d+, )?)?20[23]\d"
         r"|for (?:at least |approximately |about |a period of |more than |less than |the |next )*(?:twelve|12|eighteen|18|twenty-four|24|one year|\d+|\w+)(?: \(\d+\))?(?:[- ]months?| year)?)")


def lasts(text):
    """(how long, the sentence) where a report says how long the company's cash will last, in its own words."""
    text = re.sub(r"\s+", " ", text)
    for found in re.finditer(r"(?:cash|capital|funds|liquidity|resources)[^.;]{0,300}?\b(?:sufficient|adequate|enough|enable|allow)\b[^.;]{0,230}?" + UNTIL, text, re.I):
        words = found[0]
        if not re.search(r"\b(?:fund|meet|support|satisfy|finance|sustain|operat|cover)", words, re.I) or not re.search(r"month|year|20[23]\d", found[1]):
            continue
        before = text[max(0, found.start() - 160):found.start()].rsplit(". ", 1)[-1]
        whole = before + words
        if re.match(r" (?:then )?ended", text[found.end():found.end() + 12]) or re.search(r"for the (?!next|following|coming|twelve|12)", found[1]):
            continue
        if re.search(r"\b(?:if|whether|may|could|would|in the event|no assurance|cannot assure|unless)\b", whole, re.I):
            continue
        return ("not " if re.search(r"\b(?:not|insufficient)\b", whole, re.I) else "") + found[1].strip(), whole.strip()[-420:]
    return None


PROMISES = {"warrants": r"warrants?\b", "options": r"options?\b|stock appreciation", "awards": r"restricted|\bRSUs?\b|\bPSUs?\b|(?:stock|share) units?|unvested|performance|awards?\b", "convertible": r"convert|preferred|\bnotes?\b|debentures?"}
OTHERS = r"conting|earn-?out|issuable|purchase plan|\bespp\b|\bsafes?\b"  # only where a row names none of these
MONTH = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
LEFT_OUT = re.compile(r"anti-?\s?dilutive|potential(?:ly)? dilutive|dilutive (?:securities|potential)|excluded from the (?:computation|calculation) of diluted", re.I)
ROW = r"([A-Za-z][^\d$%]{2,LONG}?)[\s(]*(?<![\d,.$])(\d{1,3}(?:,\d{3})+|\d{1,7}(?:\.\d+)?)(?![\d]| ?%)((?:[\s—–()-]*(?:\d[\d,.]*|[—–-]))*)"
ROW, SENTENCE = (re.compile(ROW.replace("LONG", str(longest))) for longest in (100, 150))
LEAST, MOST = 300, 8  # shares a row can name, and how many times all shares
ENOUGH = 1e9  # shares, where the number of all isn't known


def _kind(label):
    """Which promise of shares a row of the notes is about, "total", or None."""
    if re.search(r"\btotal\b", label) and not re.search(r"weighted|net ", label):
        return "total"
    if re.search(r"weighted|average|per share|net (?:loss|income)|\bnote\Z|exercise price|expire|years|million|billion|\$", label):
        return None
    where = {kind: max((found.start() for found in re.finditer(pattern, label)), default=-1) for kind, pattern in PROMISES.items()}
    kind = max(where, key=where.get)
    if kind == "convertible" and "convertible" not in label and re.search(r"warrants?|options?", label):  # "warrants to purchase preferred stock"
        kind = "warrants" if "warrant" in label else "options"
    return kind if where[kind] >= 0 else "others" if re.search(OTHERS, label) else None


def _rows(text, times, shares, prose):
    """Rows that follow each other, as lists of (kind, shares)."""
    runs, run, last = [], [], None
    for row in (SENTENCE if prose else ROW).finditer(text):
        label = row[1].lower().strip()
        label = re.split(r"(?<=[a-z]{3})\. ", label)[-1] if prose else label
        if re.search(MONTH + r"\s*\Z", label) or re.fullmatch(r"20[1-4]\d", row[2]):
            continue
        value, kind = float(row[2].replace(",", "")) * times, _kind(label)
        if not prose and last is not None and row.start() - last > 40:
            runs.append(run)
            run = []
        last = row.end()
        if kind and LEAST <= value <= (20 if kind == "total" else MOST) * shares:
            run.append((kind, value))
        elif run and not prose:
            runs.append(run)
            run = []
        if kind == "total" and run:
            runs.append(run)
            run = []
    return [*runs, run]


def promised(text, shares=ENOUGH):
    """({kind: shares}, how sure) of the warrants, options, stock awards and convertible papers that a report leaves out of its earnings per share. Sure is 2 when they add up to the total that it names, 1 for a table without one, 0.5 for a sentence."""
    text, best = re.sub("[\u200b\u200e\xad|]", "", text), ({}, 0, 0)
    for found in LEFT_OUT.finditer(text):
        near = text[max(0, found.start() - 500):found.end() + 700]
        times = 1000 if re.search(r"in thousands|\(in 000", near, re.I) else 1e6 if re.search(r"(?:shares )?in millions", near, re.I) else 1
        for prose, part in ((False, text[found.end():found.end() + 1600]), (True, text[found.end():found.end() + 600]), (True, text[max(0, found.start() - 600):found.start()])):
            for run in _rows(re.sub(r"\s+", " ", part), times, shares, prose):
                kinds, seen, total = {}, set(), None
                for kind, value in run:
                    if kind == "total":
                        total = value
                        break
                    if value not in seen:
                        seen.add(value)
                        kinds[kind] = kinds.get(kind, 0) + round(value)
                whole = sum(kinds.values())
                sure = (2 if abs(whole / total - 1) < .02 else 0) if total else .5 if prose else 1
                if kinds and (sure, len(kinds), whole) > (best[1], len(best[0]), best[2]):
                    best = (kinds, sure, whole)
    return best[:2] if best[0] else None


def cover(text):
    """(day in words, shares) on the first page of a report, where it names one count only."""
    text = re.sub(r"\s+", " ", re.sub("[\u200b\u200e\xad]", "", text[:16000]))
    day, count = r"(" + MONTH + r" \d{1,2}, 20\d\d)", r"(\d{1,3}(?:,\d{3})+)"
    found = []
    for sentence in re.finditer(r"[^☐☒]{0,260}\boutstanding\b[^☐☒]{0,160}", text, re.I):
        part = sentence[0]
        days, counts = re.findall(day, part, re.I), [number(each) for each in re.findall(r"(?<![\d$,.] )(?<![\d$,.])" + count + r"(?! (?:ADS|American|pre|warrants))", part)]
        if days and counts and not re.search(r"class [ab]\b|series [ab]\b|authorized|non-?affiliates|\bADSs?\b", part, re.I):
            found.append((days[-1], counts))
    return (found[0][0], found[0][1][0]) if found and len(set(found[0][1])) == 1 else None
