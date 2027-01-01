"""Insider trades from the reports that insiders send the SEC (Form 4, and Form 5 for what was reported late).

Pure logic: no Streamlit, no network and no file access. fetch_insiders.py downloads what is asked for here.

Yahoo Finance offers the same trades, but it leaves out whole days for some companies and names the lowest price of a day's
orders instead of the average. So the reports are read themselves, and the SEC's own list of filings says whether one is missing.

Only purchases (code P) and sales (code S) of the company's shares count. Shares received as pay, gifts, used options and
shares withheld for taxes have other codes, and preferred shares, notes and warrants aren't the stock on the page.
"""

import io
import re
import xml.etree.ElementTree as ElementTree
from collections import Counter
from typing import NamedTuple

import pandas as pd

import ownership_engine as ownership

FORMS = ("4", "4/A", "5", "5/A")
KINDS = {"P": ownership.BUY, "S": ownership.SELL}
# One row per line of a report. A report without a purchase or sale has one row without a code, so that it isn't read again.
COLUMNS = ["accession", "issuer", "filed", "form", "original", "ownerCik", "owner", "position", "security", "date", "code", "shares", "price", "planned"]
OTHER_SECURITY = re.compile(r"\b(?:preferred|preference|warrants?|notes?|debentures?|bonds?|rights?|options?|swaps?)\b", re.I)
YES = ("1", "true")
LARGE = "Owner of More Than 10%"
MOST_ABOVE = 3  # a price more than this many times the day's close is wrong, or that of something else


class Report(NamedTuple):
    accession: str
    issuer: int
    filed: str
    form: str
    url: str  # of the report as XML


def listed(record, since):
    """Every insider report about a company since that day, from the SEC's list of its filings."""
    recent = (record or {}).get("filings", {}).get("recent", {})
    fields = ("accessionNumber", "form", "filingDate", "primaryDocument")
    found = []
    for number, form, filed, document in zip(*(recent.get(field, []) for field in fields)):
        if form in FORMS and filed >= since:
            cik = int(record["cik"])
            # The list names the page made for reading, in a folder of its own. The data has the same name without it.
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{number.replace('-', '')}/{document.rpartition('/')[2]}"
            found.append(Report(number, cik, filed, form, url))
    return found


def position_of(director, officer, large, title, other):
    """What the person is at the company, in plain words."""
    title = " ".join(str(title or "").split())
    if re.fullmatch(r"(see|refer).*(remark|footnote|note|below).*", title, re.I):
        title = ""
    parts = []
    if officer:
        parts.append(title or "Officer")
    elif director:
        parts.append("Director")
    if large:
        parts.append(LARGE)
    return " and ".join(parts) or " ".join(str(other or "").split())


def _marker(report, original="", issuer=None):
    return {**dict.fromkeys(COLUMNS), "accession": report.accession, "issuer": issuer or report.issuer, "filed": report.filed, "form": report.form, "original": original}


def _number(text):
    try:
        return float(str(text).replace(",", ""))
    except ValueError:
        return None


def read(xml, report):
    """A report's purchases and sales as rows of COLUMNS. Raises ValueError if it isn't one."""
    try:
        root = ElementTree.parse(io.BytesIO(xml)).getroot()
    except ElementTree.ParseError as error:
        raise ValueError(f"not XML: {error}") from None
    if root.tag != "ownershipDocument":
        raise ValueError(f"unexpected document {root.tag}")

    def text(item, path):
        return (item.findtext(path) or "").strip()

    # The company's list also has its reports about shares it owns of others
    issuer = int(text(root, "issuer/issuerCik"))
    base = _marker(report, text(root, "dateOfOriginalSubmission")[:10], issuer)
    owner = root.find("reportingOwner")  # several who report together own the same shares, so the first one stands for all
    base |= {
        "ownerCik": int(text(owner, "reportingOwnerId/rptOwnerCik")), "owner": text(owner, "reportingOwnerId/rptOwnerName"),
        "position": position_of(
            *(text(owner, f"reportingOwnerRelationship/{name}").lower() in YES for name in ("isDirector", "isOfficer", "isTenPercentOwner")),
            text(owner, "reportingOwnerRelationship/officerTitle"), text(owner, "reportingOwnerRelationship/otherText"),
        ),
        "planned": text(root, "aff10b5One").lower() in YES,
    }
    rows = [
        {**base, "security": text(line, "securityTitle/value"), "date": text(line, "transactionDate/value")[:10], "code": text(line, "transactionCoding/transactionCode"),
         "shares": _number(text(line, "transactionAmounts/transactionShares/value")), "price": _number(text(line, "transactionAmounts/transactionPricePerShare/value"))}
        for line in root.iterfind("nonDerivativeTable/nonDerivativeTransaction") if text(line, "transactionCoding/transactionCode") in KINDS
    ]
    return rows or [base]


def read_set(sent, owners, lines, companies):
    """The same rows from the tables of the SEC's quarterly data set, for the given company numbers."""
    def day(column):
        return pd.to_datetime(column, format="%d-%b-%Y", errors="coerce").dt.strftime("%Y-%m-%d").fillna("")

    sent = sent[sent["DOCUMENT_TYPE"].isin(FORMS)].assign(issuer=pd.to_numeric(sent["ISSUERCIK"], errors="coerce"))
    sent = sent[sent["issuer"].isin(companies)]
    first = owners.drop_duplicates("ACCESSION_NUMBER").set_index("ACCESSION_NUMBER")
    is_a = first["RPTOWNER_RELATIONSHIP"].fillna("").str.lower()
    first = pd.DataFrame({
        "ownerCik": pd.to_numeric(first["RPTOWNERCIK"], errors="coerce"), "owner": first["RPTOWNERNAME"],
        "position": [position_of("director" in kind, "officer" in kind, "ten" in kind, title, other)
                     for kind, title, other in zip(is_a, first["RPTOWNER_TITLE"].fillna(""), first["RPTOWNER_TXT"].fillna(""))],
    })
    out = pd.DataFrame({
        "accession": sent["ACCESSION_NUMBER"], "issuer": sent["issuer"].astype("int64"), "filed": day(sent["FILING_DATE"]), "form": sent["DOCUMENT_TYPE"],
        "original": day(sent["DATE_OF_ORIG_SUB"]), "planned": sent["AFF10B5ONE"].fillna("").str.lower().isin(YES),
    }).join(first, on="accession")
    lines = lines[lines["TRANS_CODE"].isin(KINDS)]
    lines = pd.DataFrame({
        "accession": lines["ACCESSION_NUMBER"], "security": lines["SECURITY_TITLE"], "date": day(lines["TRANS_DATE"]), "code": lines["TRANS_CODE"],
        "shares": pd.to_numeric(lines["TRANS_SHARES"], errors="coerce"), "price": pd.to_numeric(lines["TRANS_PRICEPERSHARE"], errors="coerce"),
    })
    return out.merge(lines, on="accession", how="left")[COLUMNS]


def without_amended(rows):
    """The rows without those that a later amendment of the same person's report states again.

    An amendment repeats a day's trades, corrected, or only adds one that was forgotten, and doesn't say which. One with at
    least half of the shares counts as a correction, also of a purchase reported as a sale. With fewer, both reports stand.
    """
    key = ["issuer", "ownerCik", "date"]
    amended = rows.loc[rows["form"].str.endswith("/A"), key].drop_duplicates()
    if amended.empty:
        return rows
    gone = set()
    for name, part in rows.merge(amended, on=key).groupby(key):
        reports = part.groupby("accession").agg(filed=("filed", "first"), shares=("shares", "sum"), amends=("form", lambda form: form.iloc[0].endswith("/A")))
        for _, amendment in reports[reports["amends"]].iterrows():
            earlier = reports["filed"].lt(amendment["filed"]) | reports["filed"].eq(amendment["filed"]) & ~reports["amends"]
            gone |= {(other, *name) for other in reports.index[earlier & reports["shares"].mul(0.5).le(amendment["shares"])]}
    return rows[[item not in gone for item in zip(rows["accession"], *(rows[column] for column in key))]]


def once(rows):
    """The rows without a trade that is in two reports.

    A fund, its manager and its owner often each report the same shares. So among reports by owners of more than 10%, and by
    one person, a report whose lines are all in another one is left out. Two directors who buy alike stay two.
    """
    key = ["issuer", "date", "code"]
    several = rows[rows.groupby(key)["accession"].transform("nunique") > 1]
    gone = set()
    for name, part in several.groupby(key):
        reports = [
            (Counter(zip(lines["shares"], lines["price"])), number, lines["ownerCik"].iloc[0], LARGE in str(lines["position"].iloc[0]))
            for number, lines in part.groupby("accession")
        ]
        reports.sort(key=lambda report: (-sum(report[0].values()), report[1]))
        kept = []
        for lines, number, owner, large in reports:
            if any(lines <= others and (owner == other or large and also_large) for others, _, other, also_large in kept):
                gone.add((number, *name))
            else:
                kept.append((lines, number, owner, large))
    return rows[[item not in gone for item in zip(rows["accession"], *(rows[column] for column in key))]]


def without_transfers(rows):
    """The rows without shares that a person moved from one of their own accounts to another, reported as a sale and a purchase of
    just as many shares at the same price on the same day."""
    side = rows.assign(value=rows["shares"] * rows["price"]).groupby(["accession", "date", "code"])[["shares", "value"]].sum().unstack()
    if not {"P", "S"} <= set(side.columns.get_level_values("code")):
        return rows
    same = (side["shares", "P"] - side["shares", "S"]).abs().lt(1) & (side["value", "P"] / side["value", "S"] - 1).abs().lt(0.001)
    moved = set(side.index[same])
    return rows[[item not in moved for item in zip(rows["accession"], rows["date"])]]


def plain_title(title):
    """CHIEF FINANCIAL OFFICER as Chief Financial Officer. Short words such as CEO and EVP stay."""
    if not str(title).isupper():
        return title
    return re.sub(r"[A-Z]+", lambda word: word[0].lower() if word[0] in ("AND", "OF", "THE", "FOR") else word[0].capitalize() if len(word[0]) > 4 else word[0], title)


def usable(rows, tickers, today):
    """The purchases and sales of the past months that have a number of shares, with the ticker. tickers is {company number: ticker}."""
    since = f"{pd.Timestamp(today) - pd.Timedelta(days=ownership.KEEP_DAYS):%Y-%m-%d}"
    rows = without_amended(rows[rows["code"].isin(KINDS) & rows["issuer"].isin(tickers)])
    rows = rows[
        rows["date"].ge(since) & rows["date"].le(rows["filed"]) & rows["shares"].gt(0) & ~rows["security"].fillna("").str.contains(OTHER_SECURITY)
    ]
    return rows.assign(ticker=rows["issuer"].map(tickers))


def fill_prices(rows, others):
    """Prices for reports that give theirs only in a footnote, from others: {ticker: rows of ownership.TRADE_COLUMNS from elsewhere}.

    Only a trade with exactly as many shares, on one of the report's days, counts as the same one.
    """
    rows = rows.copy()
    for (_, ticker, code), part in rows[~rows["price"].gt(0)].groupby(["accession", "ticker", "code"]):
        for other in others.get(ticker, ()):
            if other["kind"] == KINDS[code] and abs(other["shares"] - part["shares"].sum()) < 1 and other["date"] in set(part["date"]):
                rows.loc[part.index, "price"] = other["price"]
                break
    return rows


def against_close(rows, closes):
    """Each price divided by the stock's close of that day. closes has a column per ticker and is adjusted for later splits."""
    days = pd.to_datetime(rows["date"])
    closes = closes.reindex(closes.index.union(pd.DatetimeIndex(days.unique()))).ffill()
    known = closes.stack()
    return rows["price"] / pd.Series(known.reindex(pd.MultiIndex.from_arrays([days, rows["ticker"]])).to_numpy(), index=rows.index)


def check_prices(rows, closes, splits):
    """The rows whose price can be true. splits is {ticker: Series of split ratios by day}.

    Some people write the whole amount where the price belongs, which is put right. A price far above the stock's own, in another
    currency or for another security, is left out with its trade. Prices far below are real: discounts, and foreign shares of
    which several make one American share.
    """
    ratio = against_close(rows, closes)
    total = ratio.gt(MOST_ABOVE) & (ratio / rows["shares"]).between(0.5, 2)
    later = [splits[ticker][splits[ticker].index > pd.Timestamp(date)].prod() if ticker in splits else 1.0 for ticker, date in zip(rows["ticker"], rows["date"])]
    rows = rows.assign(price=rows["price"].mask(total, rows["price"] / rows["shares"]))
    return rows[total | ~(ratio / later).gt(MOST_ABOVE)]


def trades(rows):
    """Checked rows as a table of ownership.TRADE_COLUMNS, each trade once. The orders of a person on one day are one trade, at their average price."""
    rows = rows[rows["price"].gt(0)]
    if rows.empty:
        return pd.DataFrame(columns=ownership.TRADE_COLUMNS)
    rows = without_transfers(once(rows))
    if rows.empty:
        return pd.DataFrame(columns=ownership.TRADE_COLUMNS)
    out = rows.assign(value=rows["shares"] * rows["price"]).groupby(["ticker", "date", "ownerCik", "code"], as_index=False, sort=False).agg(
        insider=("owner", "first"), position=("position", "first"), shares=("shares", "sum"), value=("value", "sum"),
    )
    out = out.assign(kind=out["code"].map(KINDS), insider=out["insider"].map(ownership.tidy_name), position=out["position"].map(plain_title), price=out["value"] / out["shares"])
    return out.sort_values(["date", "ticker", "value"], ascending=[False, True, False], kind="stable")[ownership.TRADE_COLUMNS].reset_index(drop=True)
