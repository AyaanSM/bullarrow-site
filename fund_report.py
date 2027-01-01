"""What a fund costs, owns and shares with other funds, worked out from its own reports to the SEC.

Pure logic: no Streamlit, no network and no file access. fetch_fund_reports.py brings the reports and saves the result.

read_holdings(xml)     one report on Form N-PORT: facts about it, and a row for each holding with its weight
name_companies(...)    one key per company across all funds, whatever number or spelling a fund uses
summary(now, before)   what a fund's page shows of its reports
same(one, other)       how much of two funds is in the same companies in the same amounts
cost(...)              what a fee takes from an amount over the years
"""

import re
import xml.etree.ElementTree as ElementTree

import numpy as np
import pandas as pd

FACTS = ("seriesName", "seriesId", "regName", "regCik", "repPdDate", "netAssets")
SHOWN = 50  # of a fund's companies on its page
EXTRA = 3  # of the largest companies of a fund, which are kept even when they are large in no fund it can be held against
ALIKE = .9  # a cheaper fund with this much in common is named beside a fund's cost
KNOWN = .95  # of a fund's stocks need a sector of ours before its sectors are shown
LARGE = 15  # a company this high up in any fund is added up over the funds a visitor picks
NOTICED = .001  # a company that is new or gone counts from this share of the fund
CHANGES = 3
STOCKS, FUNDS = "Stocks", "Other Funds and Cash"
YEARS, RETURN = 20, .07
_NO_NUMBER = ("", "N/A", "NA", "NONE", "000000000", "0", "999999999")
_ENDINGS = set("inc corp corporation co company companies plc nv n v ltd limited the class a b c holdings holding com group sa s se ag ab asa adr de incorporated".split())
_LETTERS = {"PLC": "PLC", "NV": "NV", "SA": "SA", "AG": "AG", "SE": "SE", "AB": "AB", "USA": "USA", "US": "US", "UK": "UK", "ASML": "ASML", "SAP": "SAP", "HSBC": "HSBC", "BHP": "BHP", "II": "II", "III": "III", "AT&T": "AT&T", "IBM": "IBM", "RTX": "RTX", "KLA": "KLA", "TSMC": "TSMC", "UBS": "UBS", "BP": "BP", "GSK": "GSK", "ING": "ING", "BNP": "BNP", "AIA": "AIA", "OPENAI": "OpenAI", "DBS": "DBS", "BAE": "BAE", "DSV": "DSV", "LVMH": "LVMH", "BYTEDANCE": "ByteDance"}


_FUND = re.compile(r"\b(Index|Money Market|Bond|Central|Cash Reserves?|Liquidity|Collateral) (Fund|ETF|Trust|Portfolio)\b|\bETF\b", re.IGNORECASE)


def _plain(tag):
    return tag.rsplit("}", 1)[-1]


def kind_of(row):
    """What a holding is, in plain words."""
    if row.get("assetCat") in ("EC", "EP") and _FUND.search(row.get("name") or ""):  # a fund sometimes files its own sister funds as companies
        return FUNDS
    asset, issuer, other = (str(row.get(name) or "").upper() for name in ("assetCat", "issuerCat", "otherAsset"))
    if issuer in ("RF", "PF") or asset in ("STIV", "RA"):
        return "US Government Bonds" if issuer == "UST" else FUNDS
    if asset == "SN" and issuer == "UST":  # Vanguard files the government's inflation-protected bonds as structured notes
        return "US Government Bonds"
    if asset in ("EC", "EP") or (not asset and re.search("ADR|DEPOSIT[AO]RY|REIT|STOCK|EQUITY|SHARE|GDR|NVDR", other)):
        return STOCKS
    if asset == "ABS-MBS":
        return "Mortgage Bonds"
    if asset.startswith("ABS"):
        return "Bonds Backed by Other Loans"
    if asset == "LON":
        return "Loans to Companies"
    if asset == "SN":
        return "Notes Tied to Stocks"
    if asset == "DBT":
        return {"UST": "US Government Bonds", "USGA": "US Agency Bonds", "USGSE": "US Agency Bonds", "MUN": "Bonds of States and Cities", "NUSS": "Bonds of Other Governments"}.get(issuer, "Company Bonds")
    return "Options, Futures and Other Contracts"


def read_holdings(xml):
    """(facts, holdings) of a report. A holding's weight is its share of the fund's net assets."""
    facts, rows, returns = {}, [], []
    for node in ElementTree.fromstring(xml).iter():
        name = _plain(node.tag)
        if name in FACTS:
            facts.setdefault(name, node.text)
        elif name == "monthlyTotReturn" and node.get("classId"):
            returns.append([node.get("classId"), *(node.get(f"rtn{at}") for at in (1, 2, 3))])
        elif name == "invstOrSec":
            row = {}
            for part in node:
                key = _plain(part.tag)
                if key == "identifiers":
                    row |= {_plain(one.tag): one.get("value") for one in part}
                elif key == "issuerConditional":
                    row["issuerCat"] = "OTHER"
                elif key == "assetConditional":
                    row["otherAsset"] = part.get("desc")
                elif len(part) == 0:
                    row[key] = part.text
            rows.append({
                "name": " ".join(str(row.get("name") or "").split()), "title": row.get("title") or "", "lei": row.get("lei") or "", "cusip": row.get("cusip") or "", "isin": row.get("isin") or "",
                "weight": float(row.get("pctVal") or 0) / 100, "value": float(row.get("valUSD") or 0), "balance": float(row.get("balance") or 0), "kind": kind_of(row), "country": row.get("invCountry") or "",
            })
    return facts | ({"returns": returns} if returns else {}), pd.DataFrame(rows, columns=["name", "title", "lei", "cusip", "isin", "weight", "value", "balance", "kind", "country"])


def plain_name(name):
    """A company's name without what each filer writes in its own way: capitals, points and legal endings."""
    words = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\(.*?\)|/.*?/", " ", name.lower().replace("'", "").replace("&", " and "))).split()
    kept = [word for word in words if word not in _ENDINGS]
    return " ".join(kept or words)


def _numbers(row):
    """The numbers that stand for a company in a row, the surest first. The first six characters of a CUSIP are the company's."""
    lei, cusip, isin = row.lei.strip().upper(), row.cusip.strip().upper(), row.isin.strip().upper()
    if re.fullmatch(r"[A-Z0-9]{18}\d\d", lei) and len(set(lei)) > 3:
        yield f"lei {lei}"
    if len(cusip) == 9 and cusip not in _NO_NUMBER:
        yield f"cusip {cusip[:6]}"
    if len(isin) == 12:
        yield f"cusip {isin[2:8]}" if isin[:2] in ("US", "CA") else f"isin {isin}"


def _owners(told, least):
    """For each key the owner's number that at least this part of its rows gives, and how many do."""
    told = told[told["key"].ne("") & told["lei"].ne("")].value_counts().reset_index(name="rows")
    return told[told["rows"] / told.groupby("key")["rows"].transform("sum") >= least].drop_duplicates("key").set_index("key")


def settle(reports):
    """The same tables of holdings, with the owner's number (LEI) that most funds give a security. For name_companies() when thousands of funds are read: there
    one fund's wrong number is enough to join two companies, and a chain of them joined most of the market into one."""
    rows = pd.concat(reports, ignore_index=True)
    stock = rows["kind"].eq(STOCKS)
    lei = rows["lei"].str.strip().str.upper()
    lei = lei.where(lei.str.fullmatch(r"[A-Z0-9]{18}\d\d") & lei.map({one: len(set(one)) > 3 for one in lei.unique()}) & stock, "")
    cusip, isin = rows["cusip"].str.strip().str.upper(), rows["isin"].str.strip().str.upper()
    numbers = {"cusip": cusip.str[:6].where(cusip.str.len().eq(9) & ~cusip.isin(_NO_NUMBER) & stock, ""), "isin": isin.str[2:8].where(isin.str[:2].isin(["US", "CA"]), isin).where(isin.str.len().eq(12) & stock, "")}
    name = rows["name"].map({one: plain_name(one) for one in rows["name"].unique()})

    known = _owners(pd.concat([pd.DataFrame({"key": one, "lei": lei}) for one in numbers.values()]), .5)
    named = _owners(pd.DataFrame({"key": name.where(name.str.len().gt(2) & stock, ""), "lei": lei}), .9)
    first, second = (one.map(known["lei"].astype(object)).astype(object).fillna("") for one in numbers.values())
    votes = [one.map(known["rows"]).fillna(0) for one in numbers.values()]
    bare = numbers["cusip"].eq("") & numbers["isin"].eq("")
    by_name = name.map(named["lei"].astype(object)).astype(object).fillna("")
    owner = first.where(first.ne("") & (second.eq("") | first.eq(by_name) | (second.ne(by_name) & (votes[0] >= votes[1]))), second)  # where a row's two numbers disagree, its name decides
    owner = owner.where(owner.ne(""), by_name.where(bare | lei.eq(""), "")).where(lambda one: one.ne(""), lei)
    crowd = pd.concat([pd.DataFrame({"key": one, "name": name}) for one in numbers.values()]).drop_duplicates()["key"].value_counts()
    crowd = set(crowd.index[crowd > 5]) - set(known.index) - {""}  # a number without an owner that stands beside many names is a stopgap
    for column, one, its in zip(("cusip", "isin"), numbers.values(), (first, second)):
        rows[column] = rows[column].where(~(one.isin(crowd) | (its.ne("") & its.ne(owner))), "")
    rows["lei"] = owner.where(stock, rows["lei"])
    out, at = [], 0
    for table in reports:
        out.append(rows.iloc[at:at + len(table)].reset_index(drop=True))
        at += len(table)
    return out


def name_companies(reports):
    """Adds the column company to each table of holdings: one key for a company in all of them, and "" for what isn't a stock.

    A fund may give a company's old number, a code of its own country or none at all, so numbers and names are joined wherever any
    fund has both. An owner's number (LEI) comes first; names only join when they are the same without their legal endings."""
    parent = {}

    def find(key):
        while parent.setdefault(key, key) != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    owners = {}  # First Bancorp is three companies, so a name that several owners' numbers share joins nothing that has a number
    for table in reports:
        for name, lei in zip(table["name"], table["lei"].str.strip().str.upper()):
            if len(lei) == 20:
                owners.setdefault(plain_name(name), set()).add(lei)
    out = []
    for table in reports:
        table, keys = table.copy(), []
        for row in table.itertuples():
            if row.kind != STOCKS or row.weight <= 0:
                keys.append("")
                continue
            name = plain_name(row.name)
            found = [*_numbers(row)]
            if len(name) > 2 and not (found and len(owners.get(name, ())) > 1):
                found.append(f"name {name}")
            found = found or [f"title {row.title}"]
            for key in found[1:]:
                parent[find(key)] = find(found[0])
            keys.append(found[0])
        table["company"] = keys
        out.append(table)
    for table in out:
        table["company"] = [key and find(key) for key in table["company"]]
    return out


def tidy_name(name):
    """NVIDIA CORP as Nvidia Corp. A name that already has small letters stays, without its legal ending."""
    name = re.sub(r"\s*(\(.*?\)|/[A-Z ]{2,8}/?|/The|(Pbc |PBC )?(Series [A-Z]\d?|Wts|WTS))\s*$", "", name.strip())
    name = re.sub(r"(?i)(?<=\w)\s+(PBC|Ser|Series|Cvt|Pfd|Lockup|Units|Wts|Class [A-C] Common)\b.*$", "", name)  # which of a private company's shares it is
    if name.upper() == name:
        name = " ".join(_LETTERS.get(word.strip(",."), "-".join(part.capitalize() for part in word.split("-"))) for word in name.split())
    ending = r"[,\s]+(Inc\.?|Incorporated|Corporation|Corp\.?|Company|Co\.?|Co\.?,? Ltd\.?|Limited|Ltd\.?|PLC|plc|L\.P\.|SA|S\.A\.|S A|NV|N\.V\.|AG|SE|AB|ASA|SpA|Spa|S\.p\.A\.|A/S|A/s|SCA|LLC|Llc|SAB de CV|Sab De Cv|KK|Class [A-C]|Cl [A-C])$"
    while (shorter := re.sub(ending, "", name).strip(" ,&")) != name and shorter:
        name = shorter
    return name


def weights(table):
    """{company: its share of the fund}, the largest first."""
    held = table[table["company"].ne("")]
    return held.groupby("company")["weight"].sum().sort_values(ascending=False)


def kinds(table):
    """{kind of holding: its share of the fund}, the largest first. They can add up to more than 1 for a fund that borrows or lends."""
    found = table.groupby("kind")["weight"].sum().sort_values(ascending=False)
    return {name: round(share, 5) for name, share in found.items() if abs(share) >= .0005}


def summary(now, before=None):
    """What a fund's page shows of its newest report, and which companies are new or gone since the one before."""
    held = weights(now)
    out = {"companies": len(held), "kinds": kinds(now), "held": held, "new": [], "gone": []}
    if len(held) and "country" in now:
        stocks = now[now["company"].ne("")]
        found = stocks.groupby("country")["weight"].sum().sort_values(ascending=False) / stocks["weight"].sum()
        out["countries"] = {country: round(float(share), 4) for country, share in found.items() if country and share >= .005}
    if before is not None and len(held):
        past = weights(before)
        for name, one, other in (("new", held, past), ("gone", past, held)):
            only = one[~one.index.isin(other.index) & (one >= NOTICED)]
            out[name], out[f"{name}Count"] = list(only.index[:CHANGES]), int((~one.index.isin(other.index)).sum())
        out["before"] = past
    return out


def same(one, other):
    """(the share of two funds that is in the same companies in the same amounts, how many companies both hold)."""
    both = one.index.intersection(other.index)
    return float(pd.concat([one[both], other[both]], axis=1).min(axis=1).sum()), len(both)


def cost(fee, charge=0, amount=10_000, back=RETURN, years=YEARS):
    """How much less there is after the years than without the fee and the charge for buying."""
    return amount * (1 + back) ** years * (1 - (1 - charge) * (1 - fee) ** years)


# ---------------------------------------------------------------- fees

FEE, NET_FEE = "ExpensesOverAssets", "NetExpensesOverAssets"
CHARGES = ("MaximumSalesChargeImposedOnPurchasesOverOfferingPrice", "MaximumSalesChargeImposedOnPurchasesOverOther", "MaximumCumulativeSalesChargeOverOfferingPrice")
MOST_FEE = .15


def newest_fees(numbers, sent):
    """One row per share class, from the newest prospectus that gives its fee: series, fee after waivers, charge for buying, filing.

    numbers and sent are the tables num and sub of the SEC's data sets."""
    numbers = numbers[numbers["class"].ne("") & numbers["tag"].isin([FEE, NET_FEE, *CHARGES])].copy()
    numbers["value"] = pd.to_numeric(numbers["value"], errors="coerce")
    numbers = numbers.dropna(subset=["value"]).merge(sent[["adsh", "cik", "filed"]].drop_duplicates("adsh"), on="adsh").sort_values(["filed", "adsh"], kind="stable")
    wide = numbers.pivot_table(index=["class", "series", "filed", "adsh", "cik"], columns="tag", values="value", aggfunc="last").reset_index()
    wide = wide.reindex(columns=[*wide.columns, *(name for name in (FEE, NET_FEE, *CHARGES) if name not in wide)])
    wide["fee"] = wide[NET_FEE].fillna(wide[FEE])
    charge = wide[list(CHARGES)].max(axis=1)
    wide = wide.assign(charge=charge.fillna(0).clip(lower=0))
    wide = wide[wide["fee"].between(0, MOST_FEE)]
    # A supplement can repeat the fees without the charges, so the newest charge that was given counts
    given = wide.assign(given=charge).dropna(subset=["given"]).sort_values("filed").drop_duplicates("class", keep="last").set_index("class")["given"]
    last = wide.sort_values(["filed", "adsh"]).drop_duplicates("class", keep="last").set_index("class")
    last["charge"] = given.reindex(last.index).fillna(0).clip(0, .1)
    return last[["series", "fee", "charge", "filed", "adsh", "cik"]]


def all_funds(fees):
    """The fee of each US fund at its cheapest share class."""
    return fees[fees["series"].ne("")].groupby("series")["fee"].min()


# ---------------------------------------------------------------- the file for the pages


def best_names(tables, tickers, listed):
    """{company: (its name, our ticker or "")}. tickers gives ours for a CUSIP, listed has our names by ticker."""
    rows = pd.concat([table[table["company"].ne("")] for table in tables])
    ours = {}
    for ticker, name in listed.items():
        ours.setdefault(plain_name(name), ticker)
    rows = rows.groupby(["company", "name", "cusip"], sort=False)["weight"].sum().reset_index().sort_values("weight", ascending=False)
    out = {}
    for company, group in rows.groupby("company", sort=False):
        ticker = next((tickers[cusip] for cusip in group["cusip"] if cusip in tickers), None) or next((ours[plain] for name in group["name"] if (plain := plain_name(name)) in ours), "")
        out[company] = (listed.get(ticker) or tidy_name(next((name for name in group["name"] if name != name.upper()), group["name"].iloc[0])), ticker)
    return out


def overlaps(held):
    """How much of each two funds is in the same companies, as a table. held is {fund: its companies' shares}, as weights() gives them."""
    names = list(held)
    companies = pd.Index(sorted({company for one in held.values() for company in one.index}))
    table = np.zeros((len(names), len(companies)), dtype=np.float32)
    for at, name in enumerate(names):
        table[at, companies.get_indexer(held[name].index)] = held[name].to_numpy()
    out = np.zeros((len(names), len(names)), dtype=np.float32)
    for at in range(len(names)):
        own = np.flatnonzero(table[at])  # only what this fund owns can be in both
        out[at] = np.minimum(table[at, own], table[:, own]).sum(axis=1)
    return pd.DataFrame(out, index=names, columns=names)


def by_sector(held, names, sectors):
    """{sector: its share of the fund's stocks}, or {} unless we know the sector of nearly all. sectors has ours by ticker."""
    found = held.groupby([sectors.get(names[company][1], "") for company in held.index]).sum() / held.sum()
    return {name: round(float(share), 4) for name, share in found.sort_values(ascending=False).items() if name} if len(found) and found.get("", 0) <= 1 - KNOWN else {}


def for_pages(funds, summaries, names, ours=None, sectors=None):
    """What the site needs, as plain lists. funds is {ticker: facts with its series}, summaries {series: (facts, summary)}. ours are the
    series that a visitor can hold any fund against, all of them if nothing is said.

    A fund's companies are numbers in one list for all funds. held has the largest of a fund, largest first; large has its share of each
    company that is large in any of ours, so that several funds can be added up; same has the share in common with each of ours, in the
    order of the list compared. extra are the largest companies of a fund outside ours that large leaves out: [number, share, [place in
    compared, share there, ...]]. twin is the cheapest ETF or fund of ours with ALIKE or more in common, as [ticker, share]."""
    stocks = {series: found for series, (_, found) in summaries.items() if found["kinds"].get(STOCKS, 0) >= .5}
    order = [series for series in stocks if ours is None or series in ours]
    large = {company for series in order for company in stocks[series]["held"].index[:LARGE]}
    number, companies = {}, []

    def numbered(company):
        if company not in number:
            number[company] = len(companies)
            companies.append(list(names[company]))
        return number[company]

    table = overlaps({series: found["held"] for series, found in stocks.items()}) if stocks else None
    out = {}
    for series, (facts, found) in summaries.items():
        held = found["held"]
        out[series] = facts | {
            "companies": found["companies"], "kinds": found["kinds"], "held": [[numbered(name), round(share, 5)] for name, share in held.iloc[:SHOWN].items()],
            "new": [[numbered(name), round(held[name], 5)] for name in found["new"]], "gone": [[numbered(name), round(found["before"][name], 5)] for name in found["gone"]],
            "newCount": found.get("newCount", 0), "goneCount": found.get("goneCount", 0),
        } | ({"countries": found["countries"]} if "countries" in found else {})
        if series in stocks:
            out[series]["large"] = [[numbered(name), round(share, 5)] for name, share in held.items() if name in large and share >= .00005]
            if sectors and (spread := by_sector(held, names, sectors)):
                out[series]["sectors"] = spread
            out[series]["same"] = [round(float(share), 4) for share in table.loc[series, order]]
            if series not in order and (left := [name for name in held.index[:EXTRA] if name not in large]):
                out[series]["extra"] = [[numbered(name), round(held[name], 5), [part for at, other in enumerate(order) if name in stocks[other]["held"].index for part in (at, round(stocks[other]["held"][name], 5))]] for name in left]
    price = {ticker: cost(one["fee"], one.get("charge", 0)) for ticker, one in funds.items() if one.get("fee") is not None and one["series"] in stocks}
    open_to_all = [ticker for ticker in price if len(ticker) < 5 or funds[ticker]["series"] in order]
    for ticker in price:
        series = funds[ticker]["series"]
        alike = [other for other in open_to_all if funds[other]["series"] != series and table.at[series, funds[other]["series"]] >= ALIKE and price[other] < price[ticker] and funds[other]["fee"] < funds[ticker]["fee"]]
        if alike:
            twin = min(alike, key=lambda other: (price[other], -table.at[series, funds[other]["series"]]))
            funds[ticker] = funds[ticker] | {"twin": [twin, round(float(table.at[series, funds[twin]["series"]]), 4)]}
    return {"funds": funds, "series": out, "companies": companies, "compared": order}


def problems(result, expected, others=0):
    """What is wrong with a finished file, as sentences. An empty list means that it can be saved. others is how many more funds were picked."""
    found = []
    funds, series = {ticker: one for ticker, one in result["funds"].items() if "name" not in one}, result["series"]
    if len(result["funds"]) - len(funds) < others * .9:
        found.append(f"Only {len(result['funds']) - len(funds)} of {others} more funds are complete.")
    for what, count in (("a fee", sum(one.get("fee") is not None for one in funds.values())), ("holdings", sum(one.get("series") in series for one in funds.values()))):
        if count < expected * .9:
            found.append(f"Only {count} of {expected} funds have {what}.")
    for key, one in series.items():
        total = sum(one["kinds"].values())
        if not .8 <= total <= 2.2:
            found.append(f"{key} adds up to {total:.0%}.")
        if sum(share for _, share in one["held"]) > 1.1:
            found.append(f"The companies of {key} add up to more than the fund.")
    found += [f"{ticker} costs {one['fee']:.2%}." for ticker, one in result["funds"].items() if one.get("fee") is not None and not 0 <= one["fee"] <= (.03 if ticker in funds else .08)]
    if not .003 <= result["market"]["median"] <= .012 or result["market"]["funds"] < 10_000:
        found.append(f"The median fee of {result['market']['funds']:,} funds is {result['market']['median']:.2%}.")
    return found
