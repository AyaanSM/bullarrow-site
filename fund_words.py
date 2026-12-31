"""One plain sentence on what each fund does, for the top of its page. A fund without one shows its category instead."""

import re

import pandas as pd

VAGUE = 48  # letters, as in "whose managers aim for growth". What the fund owns then says more
AIMS = "whose managers aim "
LEGAL = re.compile(r"consistent with|eligible|objective|compris|consisting|\(|\buniverse|diversif|obligation|rate of return|approximat|volatil|principal|degree|prudent|excluded|exemption|as high|maximiz|maximum|associated|preserv|stability|\bseek|level of|market cycle|minimi[sz]ing|tax implications|benchmark", re.IGNORECASE)
RATHER = (  # words of prospectuses that got through, and what they mean
    (r"that are characterized by high dividend yields?", "that pay high dividends"), (r"index of the developed world \(ex-US\) equity markets", "index of stocks of rich countries outside the USA"),
    (r"(?:an index of )?the ([^,]*?) sector of the United States Treasury (?:Bill )?market", r"an index of \1 US government bonds"),
    (r"investment-grade, mortgage-backed pass-through securities issued (?:and/or|or) guaranteed by U\.S\. government agencies", "mortgage bonds guaranteed by US government agencies"),
    (r"mortgage-backed pass-through securities issued (?:and/or|or) guaranteed by U\.S\. government agencies", "mortgage bonds guaranteed by US government agencies"),
    (r"index of the (?=U\.S\.|non-U\.S\.)", "index of "), (r"\bnon-U\.S\. companies\b", "companies outside the USA"),
)
_S500 = "that owns the 500 or so large US companies of the S&P 500"
_US = "that owns nearly the whole US stock market, large companies and small"
_WORLD = "that owns thousands of companies from all over the world, but none from the USA"
_BONDS = "that owns thousands of safer US bonds, from the government, companies and mortgages"
_SECTOR = "that owns the {} companies of the S&P 500"
ABOUT = {
    **dict.fromkeys(("SPY", "VOO", "IVV", "SPYM", "VFIAX", "FXAIX", "SWPPX"), _S500),
    "RSP": "that owns the companies of the S&P 500 in equal parts, so the small ones count as much as the giants",
    **dict.fromkeys(("VTI", "ITOT", "SCHB", "VTSAX", "FSKAX", "SWTSX"), _US),
    "SCHX": "that owns the 750 or so largest US companies", "VV": "that owns the largest US companies, about 85% of the market",
    "DIA": "that owns the 30 well-known US companies of the Dow Jones",
    **dict.fromkeys(("QQQ", "QQQM"), "that owns about 100 of the largest companies on the Nasdaq exchange"),
    **dict.fromkeys(("VUG", "VIGAX"), "that owns large US companies that grow fast"), "IWF": "that owns large US companies that grow fast", "SCHG": "that owns large US companies that grow fast",
    "MGK": "that owns the very largest US companies that grow fast", "VTV": "that owns large US companies that look cheap", "IWD": "that owns large and mid-size US companies that look cheap",
    "IWM": "that owns about 2,000 small US companies", "IJR": "that owns 600 small US companies, picked for making a profit", "IJH": "that owns 400 mid-size US companies",
    **dict.fromkeys(("VB", "VSMAX"), "that owns more than 1,000 small US companies"), **dict.fromkeys(("VO", "VIMAX"), "that owns mid-size US companies"),
    "AVUV": "that owns small US companies that look cheap and make good profits",
    "SCHD": "that owns 100 or so US companies with a long record of paying dividends", "VYM": "that owns US companies that pay more dividends than most",
    "VIG": "that owns US companies that raised their dividend ten years in a row", "DGRO": "that owns US companies that raised their dividend five years in a row",
    "JEPI": "that owns large US companies and sells options on the S&P 500 to pay a monthly income", "JEPQ": "that owns large Nasdaq companies and sells options on them to pay a monthly income",
    "USMV": "that owns US companies whose prices moved less than most", "QUAL": "that owns US companies with high profits and little debt", "MTUM": "that owns US companies whose prices rose the most lately",
    "XLK": _SECTOR.format("technology"), "XLF": _SECTOR.format("bank, insurance and other financial"), "XLV": _SECTOR.format("health care"), "XLE": _SECTOR.format("oil, gas and other energy"),
    "XLI": _SECTOR.format("industrial"), "XLY": _SECTOR.format("shopping, car and travel"), "XLP": _SECTOR.format("food and household goods"), "XLU": _SECTOR.format("power and water"),
    "XLC": _SECTOR.format("media, internet and telecom"), "XLB": _SECTOR.format("chemical, metal and other materials"), "XLRE": _SECTOR.format("real estate"),
    "VGT": "that owns US technology companies, large and small", "SMH": "that owns the 25 or so largest chip companies on US exchanges", "SOXX": "that owns 30 or so chip companies on US exchanges",
    "ARKK": "whose managers pick a few dozen young companies with new technology", "VNQ": "that owns US companies that rent out property",
    **dict.fromkeys(("VXUS", "VTIAX"), _WORLD), "VEA": "that owns companies of rich countries outside the USA", "IEFA": "that owns companies of rich countries outside North America",
    "VWO": "that owns companies of emerging markets such as China, Taiwan and India", "IEMG": "that owns companies of emerging markets such as Taiwan, China and Korea",
    "VT": "that owns nearly 10,000 companies of the whole world, the USA included",
    **dict.fromkeys(("BND", "AGG", "VBTLX", "FXNAX"), _BONDS), "TLT": "that owns US government bonds that run 20 years or longer", "SGOV": "that owns US government bonds that are paid back within three months",
    "BNDX": "that owns safer bonds from outside the USA, protected against changes of the dollar",
    "FCNTX": "whose managers pick mostly large US companies that grow", "FBGRX": "whose managers pick large US companies that grow fast", "FDGRX": "whose managers pick US companies that grow fast, some still private",
    "FMAGX": "whose managers pick a few dozen large US companies", "FLPSX": "whose managers pick hundreds of mostly smaller companies with a low share price", "FBALX": "whose managers keep about two thirds in stocks and the rest in bonds",
    "AGTHX": "whose managers pick companies that grow, mostly large US ones", "AIVSX": "whose managers pick large, established companies, mostly from the USA", "ANCFX": "whose managers pick companies that look undervalued with room to grow",
    "AWSHX": "whose managers pick large US companies, nearly all of which pay a dividend", "ANWPX": "whose managers pick large companies of the whole world that profit from trade", "ABALX": "whose managers keep about 60% in stocks and the rest in bonds",
    "DODGX": "whose managers pick 80 or so large companies that look cheap", "DODIX": "whose managers pick mostly safer US bonds", "VPMAX": "whose managers pick mostly large US companies and hold them for years",
    "VBINX": "that keeps 60% of its money in the whole US stock market and 40% in US bonds",
    "VWENX": "whose managers keep about two thirds in stocks and one third in bonds", "VWIAX": "whose managers keep about one third in stocks and two thirds in bonds", "VWUAX": "whose managers pick large US companies that grow fast",
    "VDIGX": "whose managers pick a few dozen companies that can keep raising their dividend", "TRBCX": "whose managers pick large US companies that grow fast", "PRWCX": "whose managers mix stocks, bonds and loans, aiming to fall less than the market",
    "PRGFX": "whose managers pick large US companies that grow fast", "PRNHX": "whose managers pick small companies that grow fast", "PIMIX": "whose managers pick bonds of many kinds for income, partly with borrowed money",
    "JLGMX": "whose managers pick large US companies that grow fast", "OAKMX": "whose managers pick 50 or so large companies that look cheap", "PARNX": "whose managers pick about 40 mid-size US companies that grow",
}


THEMES = (  # what a fund's own name says of its companies
    ("biotech", "biotech "), ("health|medical|pharma", "health care "), ("semiconductor", "chip "), ("software", "software "), ("internet", "internet "), ("cybersecurity", "cybersecurity "), ("tech(?:nology)?", "technology "),
    ("aerospace|defen[cs]e", "aerospace and defense "), ("real estate|reits?|realty", "real estate "), ("gold", "gold mining "), ("copper", "copper mining "), ("uranium", "uranium "), ("bank(?:s|ing)?", "banking "),
    ("financials?|financial services", "financial "), ("energy|mlp|oil", "energy "), ("infrastructure", "infrastructure "), ("utilit(?:y|ies)", "power and water "), ("natural resources", "raw material "), ("home(?:builders| construction)", "home building "),
)


def _companies(name, countries):
    """The companies of a fund in words: size and style by the fund's own name, the place by what it owns."""
    has = lambda words: re.search(rf"\b(?:{words})\b", name, re.IGNORECASE)
    home = countries.get("US", 0)
    size = "very small " if has("micro[- ]?cap") else "small " if has("small[- ]?cap|small company|small companies") else "mid-size " if has("mid[- ]?cap") else "large " if has("large[- ]?cap|mega cap|S&P 500|blue chip") else ""
    theme = next((said for words, said in THEMES if has(words)), "")
    style = " that pay dividends" if has("dividends?") else " that grow" if has("growth") and not has("income|value") else " that look cheap" if has("value") and not has("growth") else ""
    if has("emerging") and home < .5:
        return f"{size}{theme}companies of emerging markets{style}"
    if home > .9 or home < .1:
        return f"{size}US {theme}companies{style}" if home > .9 else f"{size}{theme}companies outside the USA{style}"
    return f"{size}{theme}companies{style}, {home:.0%} in the USA"


def owned(name, report):
    """What a fund owns, in a few words: "US government bonds and mortgage bonds"."""
    kinds = {kind: share for kind, share in report["kinds"].items() if share >= .15}
    plain = lambda kind: kind.lower().replace("us ", "US ", kind.startswith("US "))
    stocks = kinds.get("Stocks", 0)
    if stocks >= .8 and report.get("countries"):
        return _companies(name, report["countries"])
    if kinds.get("Other Funds and Cash", 0) >= .5:  # the reports don't tell funds from short-term paper
        return "" if kinds["Other Funds and Cash"] >= .85 and not re.search(r"\b(?:ultra|short|hedge)", name, re.IGNORECASE) else f"about {kinds['Other Funds and Cash']:.0%} in other funds, cash and short-term paper"
    if [*kinds] == ["Options, Futures and Other Contracts"]:
        return "options, futures and other contracts"
    others = [plain(kind) for kind in kinds if kind not in ("Stocks", "Other Funds and Cash", "Options, Futures and Other Contracts")][:2]
    if stocks:
        return f"about {stocks:.0%} in stocks" + (f" and the rest mostly in {' and '.join(others)}" if others else "")
    return " and ".join(others)


def _by_what_it_owns(own, report):
    """A sentence for a fund whose prospectus only says what every fund wants, such as growth or income."""
    name, said, what = own["name"], own.get("about", ""), owned(own["name"], report)
    if not what:
        return "that puts its money into other funds" + (", for growth and income" if "growth" in said and "income" in said else "")
    if re.search(r"\bindex\b", name, re.IGNORECASE):
        return f"that follows an index of {what}" if not what.startswith("about") else f"that keeps {what}"
    goal = " for " + " and ".join(word for word in ("growth", "income") if re.search(rf"\b{word}\b", said)) if re.search(r"\bgrowth\b|\bincome\b", said) and " that " not in what else ""
    if not said:  # an index fund may be among these, so nobody is said to pick
        return f"that keeps {what}" if what.startswith("about") else f"that owns {what}"
    return f"whose managers keep {what}" if what.startswith("about") else f"whose managers pick {what}{',' if goal and ',' in what else ''}{goal}"


def lead(ticker, kind, category, own=None, report=None):
    """QQQ, an ETF that owns …. own are the facts of a fund that we know from its reports alone, report what it owns."""
    article = "an ETF" if kind == "ETF" else "a mutual fund"
    if ticker in ABOUT:
        return f"{ticker}, {article} {ABOUT[ticker]}"
    if own:
        said = own.get("about", "")
        for words, better in RATHER:
            said = re.sub(words, better, said)
        year = re.search(r"who retire around (\d{4})", said)
        if year and int(year[1]) <= pd.Timestamp.now().year:
            return f"{ticker}, {article} for people who retired around {year[1]}, with fewer stocks and more bonds as they grow older"
        if not said or (said.startswith(AIMS) and (len(said) <= VAGUE or LEGAL.search(said))):
            return f"{ticker}, {article} {_by_what_it_owns(own, report)}"
        what = owned(own["name"], report)
        if re.fullmatch(r"that follows the .*Index", said) and what and not what.startswith("about"):  # few people know an index by its name
            return f"{ticker}, {article} that owns {what}{',' if ',' in what else ''} and follows the {said.removeprefix('that follows the ')}"
        return f"{ticker}, {article} {said}"
    return ", ".join(part for part in (ticker, kind, category) if isinstance(part, str))
