"""The new page Companies Being Bought, which stands at ?new=1 until it takes the place of the one in takeovers_view.py: Big Picture, Offers and Past Deals.

visitor_tools/deals.js draws all of it. Here is what it gets: the open offers with what takeovers.py works out, and the list of past deals, which another
job makes from SEC filings. Nobody's chance of failing is in either: that is for the page of the admins.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

import takeovers

ROOT = Path(__file__).resolve().parent
PAST = ROOT / "data" / "past_takeovers.json"  # {"deals": rows in the order of FIELDS in deals.js, "waits": [[months, failed, still open then]], "why": reasons, "years", "usual": days}
EARLIER = 75  # days of prices drawn before an agreement
AGREED = re.compile(r"said yes|already agreed|were handed in")  # what a note says once the owners have voted
NEXT = SAVE = None  # fast_site/build.py puts in what saves the code and the data under a name, and gives the address


def script():
    folder = ROOT / "visitor_tools"
    return (folder / "deals.js").read_text().replace('"/* deals.css */"', json.dumps((folder / "deals.css").read_text()))


def _known(value):
    return None if value is None or value != value or value == "" else value


def _cents(value):
    return None if _known(value) is None else round(float(value), 2)


def _owners(words):
    """The same word for the owners of shares on the whole page."""
    return re.sub(r"\b([Hh])olders?\b", lambda found: ("O" if found[1] == "H" else "o") + found[0][1:].replace("older", "wner"), words) if _known(words) else ""


def _name(company):
    """Instacart for Maplebear (Instacart)."""
    known = re.search(r"\((.+)\)$", company)
    name = (known[1] if known else company).replace("Clayton, Dubilier & Rice", "CD&R")
    return re.sub(r"^A (?=[a-z])", "a ", name)


def then(offer, closes):
    """What an offer paid in shares was worth at the close before the agreement, or None."""
    if pd.isna(offer.ratio) or offer.pays not in closes:
        return None
    earlier = closes[offer.pays].dropna().loc[:pd.Timestamp(offer.signed) - pd.Timedelta(days=1)]
    return _cents((0 if pd.isna(offer.cash) else offer.cash) + offer.ratio * earlier.iloc[-1]) if len(earlier) else None


def _offer(one, closes):
    signed, prices = pd.Timestamp(one.signed), closes[one.ticker].dropna()
    prices = prices.loc[signed - pd.Timedelta(days=EARLIER):]
    theirs = closes[one.pays].ffill() if pd.notna(one.ratio) else None
    cash = 0 if pd.isna(one.cash) else one.cash
    note = _owners(one.note)
    return {
        "ticker": one.ticker, "name": _name(one.company), "buyer": _name(one.buyer), "logo": _known(one.pays) or _known(one.buyerTicker), "cash": _known(one.cash), "ratio": _known(one.ratio), "pays": _known(one.pays),
        "paysPrice": _cents(theirs.iloc[-1]) if theirs is not None else None, "extra": _owners(one.extra), "signed": one.signed, "before": _cents(one.before), "beforeDay": _known(one.beforeDay), "about": bool(one.about), "beforeWhy": _known(getattr(one, "beforeWhy", None)) or "",
        "price": _cents(one.price), "worth": _cents(one.worth), "gap": round(one.gap, 4), "step": _owners(one.step), "stepDay": _known(one.stepDay), "expected": _known(one.expected) or "", "note": note, "headline": _known(getattr(one, "headline", None)) or "",
        "stage": takeovers.stage(one), "voted": bool(AGREED.search(note)), "url": one.url, "read": one.read, "then": then(one, closes),
        "prices": [_cents(value) for value in prices], "gets": [_cents(cash + (one.ratio * theirs.get(day) if theirs is not None else 0)) if day >= signed else None for day in prices.index], "from": f"{prices.index[0]:%Y-%m-%d}",
    }


@lru_cache(maxsize=1)
def past():
    return json.loads(PAST.read_text()) if PAST.exists() else None


def offers(found, done, closes):
    """All that Big Picture and Offers show. found: takeovers.measured(), done: takeovers.over()."""
    known = past()
    return {
        "day": f"{closes.index[-1]:%Y-%m-%d}", "offers": [_offer(one, closes) for one in found.itertuples()],
        "ended": [{"ticker": one.ticker, "name": _name(one.company), "buyer": _name(one.buyer), "done": one.status == takeovers.FINISHED, "day": one.statusDay, "url": one.url, "note": _owners(one.note)} for one in done.itertuples()],
        "past": known and {"total": len(known["deals"]), "waits": known["waits"], "years": known["years"]},
    }


def addresses(found, done, closes):
    """Where the script and its data are, or None on the Streamlit site, which keeps the older page."""
    if not (NEXT and SAVE):
        return None
    return {"code": NEXT(), "file": SAVE("offers.json", offers(found, done, closes)), "past": SAVE("past-deals.json", past()) if past() else ""}
