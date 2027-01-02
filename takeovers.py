"""The rules behind Companies Being Bought: what an offer is worth, and how far the price is from it. No Streamlit and no network.

data/takeovers.csv has a line for every offer whose terms were read in the company's own SEC filing:
    ticker, buyer       who is bought, and by whom
    buyerTicker         the buyer's ticker for its logo, where it is a company of our own list and doesn't pay in shares
    cash, ratio, pays   what one share becomes: dollars, and shares of the ticker in pays
    extra               anything else that holders get, in words. It isn't counted in the worth
    signed              the day of the agreement, or of the offer
    before, beforeDay   the closing price before anybody spoke of a sale, as the filing gives it. Our own old prices are lowered for later dividends.
                        A beforeDay alone, where news came before the agreement or the agreement after the close, takes our own close of that day.
                        "unknown" as beforeDay: nobody can say which price the news hadn't moved yet, so none is shown
    beforeWhy           why that day was chosen, in a few words: Before the first reports. Or why nobody can say it
    premium             where the filing only says by how much the offer beat that price: .46 for 46%. The price is then worked out from it
    step, stepDay       what comes next, and its day if one is set
    headline            only where the price is far from the offer or something large happened: what happened, as a title of up to ten words. A fact, no guess
    expected, note      when the company expects it to be done, in its own terms, and one thing worth knowing
    status, statusDay   open, finished, ended (without a sale) or check (a new filing may have changed the terms, so it isn't shown)
    url, read           the filing with the terms, and the day somebody read it
"""

import calendar
import re
from typing import NamedTuple

import pandas as pd

COLUMNS = ["ticker", "company", "buyer", "buyerTicker", "cash", "ratio", "pays", "extra", "signed", "before", "premium", "beforeDay", "step", "stepDay", "expected", "note", "status", "statusDay", "url", "read", "beforeWhy", "headline"]
UNKNOWN = "unknown"  # a beforeDay that nobody can name
OPEN, FINISHED, ENDED, CHECK = "open", "finished", "ended", "check"
WIDE = .10  # a gap from which a deal stands out
ABOVE = -.03  # and a price this far above the offer
BEFORE, FEWEST = 60, 10  # days of prices drawn before an agreement, and the fewest prices that make a picture
WIDEST, OVER, LARGEST = "Widest Gap", "Price Above the Offer", "Largest Company"
DAYS_SHOWN = 45  # how long a finished or ended one stays on the page


def worth(offer, prices):
    """What one share gets today, in dollars, or NaN where the buyer's own price is needed and missing."""
    cash = 0 if pd.isna(offer.cash) else offer.cash
    if pd.isna(offer.ratio):
        return cash if cash else float("nan")
    return cash + offer.ratio * prices.get(offer.pays, float("nan"))


def measured(offers, closes, sizes):
    """The open offers, the largest company first, with price, worth, gap and what is lost if the price goes back to where it was.

    closes is the table of daily closes with a column for each stock, sizes the stocks' market values."""
    prices = closes.ffill(limit=3).iloc[-1]
    found = offers[offers["status"].eq(OPEN)].copy()
    found["price"] = found["ticker"].map(prices)
    found["worth"] = [worth(one, prices) for one in found.itertuples()]
    found["gap"] = found["worth"] / found["price"] - 1
    # An offer paid in shares moves with the buyer's price, and so do the shares being bought, so the old price says nothing about a failure
    found["about"] = found["before"].isna() & found["premium"].notna()  # the old price is worked out, so it is only near
    found["before"] = pd.to_numeric(found["before"]).fillna(pd.to_numeric(found["cash"]) / (1 + pd.to_numeric(found["premium"])))
    # Most filings name no such price. Then it is our own close of the day before the first news, which later dividends lower a little
    found["beforeDay"] = found["beforeDay"].astype(object)
    for row in found.index[found["before"].isna()]:
        last = found.at[row, "beforeDay"]
        if last == UNKNOWN:
            found.at[row, "beforeDay"] = None
            continue
        last = pd.Timestamp(last) if pd.notna(last) else pd.Timestamp(found.at[row, "signed"]) - pd.Timedelta(days=1)
        earlier = closes.get(found.at[row, "ticker"], closes.iloc[:0, 0]).loc[:last].dropna()
        if len(earlier):
            found.loc[row, ["before", "beforeDay", "about"]] = earlier.iloc[-1], f"{earlier.index[-1]:%Y-%m-%d}", True
    found["back"] = (found["before"] / found["price"] - 1).where(found["ratio"].isna() & found["before"].lt(found["price"]))
    found["size"] = found["ticker"].map(sizes)
    return found.dropna(subset=["price", "worth"]).sort_values("size", ascending=False, kind="stable").reset_index(drop=True)


def over(offers, day):
    """Offers that finished or fell through lately, newest first."""
    since = f"{pd.Timestamp(day) - pd.Timedelta(days=DAYS_SHOWN):%Y-%m-%d}"
    return offers[offers["status"].isin([FINISHED, ENDED]) & offers["statusDay"].fillna("").ge(since)].sort_values("statusDay", ascending=False, kind="stable")


MONTHS = {name: number for number, name in enumerate(calendar.month_name) if name}
PARTS = (  # what companies call a part of a year, as its first and last month. The finer ones come first
    (r"early in the first quarter", 1, 1), (r"late in the first quarter", 3, 3), (r"first quarter", 1, 3), (r"second quarter", 4, 6), (r"third quarter", 7, 9), (r"fourth quarter", 10, 12),
    (r"first half", 1, 6), (r"second half", 7, 12), (r"(?:middle of|mid-?)", 6, 7), (r"spring", 3, 5), (r"summer", 6, 8), (r"(?:fall|autumn)", 9, 11), (r"early", 1, 3), (r"(?:towards the end|late|end)", 10, 12))
FROM_ON = 3  # "from February" says no end, so three months are taken


def closing(expected, day, vote=None):
    """(first day, last day) on which the company expects to be done, read from its own words, or None where they name no time that is still ahead.

    vote is the day of a vote that has to come first."""
    words = re.sub(r"\(was[^)]*\)", "", str(expected)).strip().lower() if pd.notna(expected) else ""
    day = pd.Timestamp(day)
    spans, by = [], words.startswith("by ")
    for name, date, year in re.findall(r"([a-z]+) (\d{1,2}), (\d{4})", words):
        if name.title() in MONTHS:
            exact = pd.Timestamp(int(year), MONTHS[name.title()], int(date))
            spans.append((exact, exact))
    if not spans:
        for before, year in re.findall(r"(.*?)\b(20\d\d)\b", words):
            month = next((number for name, number in MONTHS.items() if name.lower() in before), None)
            first, last = (month, month) if month else next(((one, two) for part, one, two in PARTS if re.search(part, before)), (1, 12))
            spans.append((pd.Timestamp(int(year), first, 1), pd.Timestamp(int(year), last, 1) + pd.offsets.MonthEnd(0)))
    if not spans:
        return None
    start, end = spans[0][0], spans[-1][1]
    if words.startswith("from "):
        end = (start if "end of" not in words else end) + pd.DateOffset(months=FROM_ON) - pd.Timedelta(days=1)
    ahead = max([day + pd.Timedelta(days=1), *([pd.Timestamp(vote)] if vote is not None and pd.notna(vote) else [])])
    start = max(ahead if by else start, ahead)
    return (f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}") if end >= start else None


def for_admins(offers, day, rates=None, ended=None):
    """The open offers for the page Takeover Odds (fast_site/odds_page.js), the oldest first. Its file is open to all, so it holds only what
    Companies Being Bought shows too: the odds are worked out in the page.

    rates are the Treasury's rates of that day as [(years, percent)], for what waiting is worth. ended are the offers that were over lately."""
    def said(value):
        return "" if pd.isna(value) else str(value)

    rows = [{"ticker": one.ticker, "company": one.company, "buyer": one.buyer, "logo": said(one.buyerTicker) or said(one.pays), "signed": one.signed, "days": (pd.Timestamp(day) - pd.Timestamp(one.signed)).days,
             "price": round(one.price, 2), "worth": round(one.worth, 2), "before": None if pd.isna(one.before) else round(one.before, 2), "beforeDay": said(one.beforeDay)[:10], "about": bool(one.about), "shares": bool(pd.notna(one.ratio)),
             "cash": None if pd.isna(one.cash) else float(one.cash), "ratio": None if pd.isna(one.ratio) else float(one.ratio), "pays": said(one.pays), "extra": said(one.extra), "deal": None if pd.isna(one.size) else round(one.size * one.worth / one.price),
             "step": said(one.step), "stepDay": said(one.stepDay), "stage": stage(one), "note": said(one.note), "expected": said(one.expected), "closing": closing(one.expected, day, one.stepDay if stage(one) == VOTE else None), "url": said(one.url), "read": said(one.read)}
            for one in offers.itertuples()]
    over_now = [] if ended is None else [{"ticker": one.ticker, "company": one.company, "status": one.status, "day": one.statusDay} for one in ended.itertuples()]
    return {"day": f"{pd.Timestamp(day):%Y-%m-%d}", "rates": [[round(years, 4), float(rate)] for years, rate in rates or []], "offers": sorted(rows, key=lambda row: -row["days"]), "over": over_now}


VOTE, REGULATORS, CLOSING = "vote", "regulators", "closing"


def stage(offer):
    """What an offer waits for now: its holders, regulators and courts, or the last papers."""
    step = str(offer.step).lower()
    return CLOSING if "closing" in step else REGULATORS if any(word in step for word in ("regulator", "hearing")) or step == "court" else VOTE


def history(offer, closes):
    """(closing prices, what one share gets on each of those days since the agreement, else NaN), from two months before the agreement on, or None."""
    if offer.ticker not in closes:
        return None
    signed = pd.Timestamp(offer.signed)
    prices = closes[offer.ticker].ffill(limit=3).loc[signed - pd.Timedelta(days=BEFORE):].dropna()
    if len(prices) < FEWEST:
        return None
    pays = closes[offer.pays].ffill(limit=3).reindex(prices.index) * offer.ratio if pd.notna(offer.ratio) and offer.pays in closes else 0
    gets = pd.Series(0 if pd.isna(offer.cash) else offer.cash, prices.index, dtype=float) + pays
    return prices, gets.where(prices.index >= signed)


def to_watch(offers):
    """Up to three offers that say the most, as [(why, offer)]: the widest gap, the price furthest above its offer, and the largest company."""
    out = []
    for why, rows in ((WIDEST, offers[offers["gap"].ge(WIDE)].sort_values("gap", ascending=False)), (OVER, offers[offers["gap"].le(ABOVE)].sort_values("gap")), (LARGEST, offers)):
        rows = rows[~rows["ticker"].isin([one.ticker for _, one in out])]
        if len(rows):
            out.append((why, next(rows.itertuples())))
    return out


def dates(offers, day, most):
    """The next offers with a day set, the nearest first."""
    ahead = offers[offers["stepDay"].notna()]
    ahead = ahead[pd.to_datetime(ahead["stepDay"]) > pd.Timestamp(day)]
    return ahead.sort_values("stepDay", kind="stable").head(most)


def said_by_gap(offer):
    """What the gap can mean, without claiming to know it."""
    if offer.gap < 0 and pd.notna(offer.extra):
        return "The price is above the offer. Buyers may be counting on the extra payment, or on a better offer."
    if offer.gap <= ABOVE:
        return "The price is above the offer. Some buyers may expect a better one."
    if offer.gap < 0:
        return "The price is a little above the offer, so buying now and waiting would lose money at these terms."
    if offer.gap >= WIDE:
        return "A wide gap. Investors want a lot of pay for waiting, for the chance that it fails, or for both."
    return "The gap pays for the wait and for the chance that it fails."


# ---------------------------------------------------------------- what new filings mean for an offer

class Filed(NamedTuple):
    day: str
    form: str
    items: frozenset  # the item numbers of an 8-K
    url: str


ABOUT_AN_OFFER = {"PREM14A", "DEFM14A", "PREM14C", "DEFM14C", "SC TO-T", "SC 14D9", "SC 13E3"}
CHANGES = {f"{form}/A" for form in ABOUT_AN_OFFER} | {"DEFA14A"}
OFF_THE_EXCHANGE = {"25", "25-NSE", "15-12B", "15-12G"}
MAYBE = {"Major Contract Signed", "Purchase or Sale of a Business"}  # topics of an 8-K that can announce an offer, see filings_engine.ITEMS
AGREEMENT = r"(?:agreement and plan of merger|merger agreement|transaction agreement|business combination agreement)"
MERGER = re.compile(AGREEMENT, re.I)
SIGNS = re.compile(rf"entered into (?:an?|the|that certain) .{{0,120}}?{AGREEMENT}", re.I | re.S)
OTHER_PRICE = re.compile(r"(?:increas|rais|revis|amend|superior|unsolicited|competing|improved|proposal)[^.]{0,250}\$\d+\.\d\d\b[^.]{0,40}per share", re.I)


def signs_a_merger(text):
    return bool(SIGNS.search(text))


def what_happened(filings, read):
    """[(status, why, filing)] for what came after an offer was read. read gives the text behind an address, and is only asked where the form doesn't say enough.

    A purchase is over when the stock leaves its exchange or the filing reports a change of control (5.01). Ending a contract (1.02) or signing one (1.01)
    can be about a loan, so those are read. OPEN means that the offer stays on the page, though somebody should look."""
    for filed in filings:
        if filed.form in OFF_THE_EXCHANGE or filed.form == "8-K" and "5.01" in filed.items:
            return [(FINISHED, "Finished", filed)]
    found = []
    for filed in filings:
        if filed.form == "8-K" and filed.items & {"1.01", "1.02"}:
            if MERGER.search(read(filed.url)):
                found.append((CHECK, "The agreement was changed or ended", filed))
        elif filed.form in ABOUT_AN_OFFER:
            found.append((CHECK, "New papers about the offer", filed))
        elif filed.form == "8-K" and "5.07" in filed.items:
            found.append((OPEN, "Holders voted", filed))
        elif (filed.form in CHANGES or filed.form == "8-K") and OTHER_PRICE.search(read(filed.url)):
            found.append((CHECK, "Another price is named", filed))
    return found
