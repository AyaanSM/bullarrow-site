"""What happened on the days when a stock moved a lot, for the numbers on its chart. No Streamlit, no network and no file access.

    found(closes, ...)  which days of the past year were big ones for each stock
    explain(...)        what stands beside one of them: results, another filing, its industry, the market, or nothing
    cards(...)          the words that the stock page shows for them

A day is big if the stock moved at least LEAST and at least TIMES its usual day. What stands beside it happened between the close before and
the close of that day, by the time the SEC received the filing. That doesn't prove that it was the reason, and no sentence says so.

Of 12,112 such days of 1,199 US companies from January 2024 to December 24, 2026, 39% came with results, 3% with another filing that names
its subject and 27% with a move of the industry or the market. On ordinary days a filing that names its subject came 4% of the time.
"""

import bisect

import pandas as pd

import filings_engine as filings
import results_moves

LEAST = .05
TIMES = 3
USUAL = 60  # trading days that say what is usual
FEWEST_DAYS = 40  # of them
SPLIT = 1.4  # one new share for less than two old ones is rare
TRADED = 250_000  # dollars that changed hands on the day. With less, one order moves a price
SHORTER = {"Investor Took a 5%+ Stake to Seek Influence": "Investor Seeks Influence", "Past Accounts Can't Be Relied On": "Past Accounts Were Wrong", "Offer to Buy the Company's Shares": "Offer to Buy Shares", "Company Offers to Buy Back Shares": "Offer to Buy Back Shares"}
KEPT = 10  # numbers on a chart, also in moves.js
YEAR = pd.Timedelta(days=366)
CLOSE = pd.Timedelta(hours=results_moves.CLOSE)
OPEN = pd.Timedelta(hours=9, minutes=30)
LATER = pd.Timedelta(days=7)  # a company has four business days to tell the SEC what happened
PEERS = 5  # other companies that stand for an industry, at least
INDUSTRY, MARKET, PART = .03, .02, .3  # how far these have to move at least, also as a part of the stock's own move
ROUTINE = {"Shareholder Vote", "Change to Company Rules"}
VAGUE = {filings.OTHER, filings.INVESTORS}
REPORTS = {"Annual Report", "Quarterly Report", "Annual Report Corrected", "Quarterly Report Corrected"}
QUARTER_DAYS = (5, 95)  # from the end of a quarter to its results. One quarter earlier would be over 95 days ago
COLUMNS = ["ticker", "day", "move", "kind", "topics", "filed", "url", "industry", "peers", "market", "usual", "results"]
RESULTS, EARLY, FILING, LATE, SECTOR, WHOLE, REPORT, NEWS, NOTHING = "results", "early", "filing", "later", "industry", "market", "report", "news", "none"
NOTE = f"Numbers mark moves of {LEAST:.0%} or more in a day that are at least three times a usual day for this stock. Days with hardly any trading get none."
NO_PROOF = "News on the same day doesn't prove that it was the cause."


def missed_splits(closes, opens, volumes):
    """The days on which a price leapt only because several shares were made into one, which the prices from before don't know yet: a column per stock, True or False.
    The first price of the day stands far above the last close and fewer shares than usual changed hands. Real news of that size brings many more."""
    usual = volumes.rolling(20, min_periods=5).median().shift(1)
    return (opens >= SPLIT * closes.shift(1)) & (volumes < usual)


def doubtful(closes, volumes):
    """The days whose move gets no number: hardly anything changed hands, or the price more than doubled without the crowd that such a day brings, which comes from
    merged shares or a price of another market. Of 85,565 days since 2005, 65% of those with more trading had something beside them, and 21% of those with less."""
    moves, dollars = closes.pct_change(fill_method=None), closes * volumes
    crowd = dollars / dollars.rolling(20, min_periods=5).median().shift(1)
    return ~(dollars >= TRADED) | ((moves >= 1) & (crowd < 3)) | ((moves >= 3) & ~(crowd.where(crowd < float("inf")) >= 50 * moves))


def found(closes, wrong=None, since=None, doubted=None):
    """Each big day of the past year, or since a day, as (ticker, day, move). closes has a column per stock and a row per trading day.
    wrong comes from missed_splits() and doubted from doubtful()."""
    moves = closes.pct_change(fill_method=None)
    if wrong is not None:
        moves = moves.mask(wrong.reindex_like(moves).fillna(False).astype(bool))
    usual = moves.rolling(USUAL, min_periods=FEWEST_DAYS).std().shift(1)
    big = moves.where((moves.abs() >= LEAST) & (moves.abs() >= TIMES * usual))
    if doubted is not None:
        big = big.mask(doubted.reindex_like(big).fillna(True).astype(bool))
    big = big[big.index >= since if since is not None else big.index > closes.index[-1] - YEAR].stack().dropna()
    return [(ticker, day, float(move)) for (day, ticker), move in big.items()]


def biggest(big, last):
    """Those of found() that are among a stock's KEPT biggest of the last year, of the last two, or of any number of years, so that a chart can show the biggest ones of its range."""
    out = []
    for _, group in pd.DataFrame(big, columns=["ticker", "day", "move"]).groupby("ticker"):
        size, kept = group["move"].abs(), set()
        for years in range(1, int((last - group["day"].min()) / YEAR) + 2):
            kept |= set(size[group["day"] > last - years * YEAR].nlargest(KEPT).index)
        out += group.loc[sorted(kept)].itertuples(index=False, name=None)
    return out


def tidy(told, cik):
    """A company's filings worth a line, oldest first: at (New York), about, form, topics, url and full, which says whether it holds a quarter's results.
    told has form, items, about, accepted, number and document, as fetch_reactions.filings_of gives them."""
    told = told.reset_index(drop=True)
    quarters = {time for time, _ in results_moves.times(told)}
    accepted = pd.to_datetime(told["accepted"], utc=True)
    here, about = accepted.dt.tz_convert("America/New_York").dt.tz_localize(None), pd.to_datetime(told["about"].replace("", None))
    out = []
    for i, one in enumerate(told.itertuples()):
        topic, others = filings.classify(one.form, one.items)
        topics = [name for name in (topic, *others) if name and name not in ROUTINE]
        if topics:
            out.append({"at": here[i], "about": about[i], "form": one.form, "topics": topics,
                        "url": filings._address(cik, one.number, one.document), "full": accepted[i] in quarters})
    return sorted(out, key=lambda one: one["at"])


def _along(move, change, least):
    """Whether an industry or the market moved the same way, far enough to stand beside the stock's move."""
    return pd.notna(change) and change * move > 0 and abs(change) >= max(least, PART * abs(move))


def explain(move, before, day, told, industry, market):
    """What stands beside a move on day: {kind, topics, filed, url}. before is the trading day before it, and told comes from tidy().
    industry and market are how far these moved, or None."""
    opens, ends, until = (bisect.bisect_right(told, moment, key=lambda one: one["at"]) for moment in (before + CLOSE, day + CLOSE, day + LATER))
    during = told[opens:ends]
    later = [one for one in told[ends:until] if one["form"].startswith("8-K") and pd.notna(one["about"]) and before < one["about"] <= day]
    clear = lambda one: [topic for topic in one["topics"] if topic not in VAGUE | REPORTS]
    results = lambda one: filings.RESULTS in one["topics"]

    def says(kind, one, group):
        topics = list(dict.fromkeys(topic for other in (one, *group) for topic in (clear(other) or other["topics"][:1] if other is one else clear(other)) if topic != filings.RESULTS or kind not in (RESULTS, EARLY)))
        return {"kind": kind, "topics": topics, "filed": f"{one['at']:%Y-%m-%dT%H:%M}", "url": one["url"]}

    for group in (during, later):
        if one := next((one for one in group if results(one) and one["full"]), None):
            return says(RESULTS, one, group)
    for group in (during, later):
        if one := next((one for one in group if results(one)), None):
            return says(EARLY, one, group)
    for kind, group in ((FILING, during), (LATE, later)):
        order = [one for one in group if clear(one)]
        if order:
            return says(kind, min(order, key=lambda one: filings.TOPICS.index(clear(one)[0])), group)
    for kind, change, least in ((SECTOR, industry, INDUSTRY), (WHOLE, market, MARKET)):
        if _along(move, change, least):
            return {"kind": kind, "topics": [], "filed": "", "url": ""}
    for kind, group in ((REPORT, [one for one in during if REPORTS & set(one["topics"])]), (NEWS, during or later)):
        if group:
            return says(kind, group[0], [])
    return {"kind": NOTHING, "topics": [], "filed": "", "url": ""}


# ---------------------------------------------------------------- the words on the page

def _went(change):
    return "didn't move" if abs(change) < .0005 else f"{'rose' if change > 0 else 'fell'} {abs(change):.1%}"


def _when(filed, before, day):
    """When a filing came, seen from the day of the move."""
    if filed > day + CLOSE:
        return "later"
    if filed.date() == day.date():
        return "that morning" if filed < day + OPEN else "that day"
    return "the evening before" if filed.date() == before.date() else "before the market opened"


def _growth(now, ago, name):
    """(words, whether it got better) for one figure against a year before."""
    if now > 0 and ago > 0:
        change = now / ago - 1
        if abs(change) < .005:
            return f"{name} was about the same", None
        return f"{name} was {'up' if change > 0 else 'down'} {abs(change):.0%}", change > 0
    if now <= 0 and ago <= 0:
        return f"{name} was below zero, as a year before", None
    return (f"{name} was below zero, after a gain a year before", False) if now <= 0 else (f"{name} was above zero again", True)


def quarter_of(periods, day):
    """(sales, whether they grew, profit, whether it grew) in words, for the quarter whose results came out around that day, or None."""
    if periods is None or not len(periods):
        return None
    quarters = periods[periods["kind"].eq("quarter")]
    ends = pd.to_datetime(quarters["periodEnd"])
    ago = (day - ends).dt.days
    fits = quarters[ago.between(*QUARTER_DAYS)]
    if not len(fits):
        return None
    now = fits.iloc[-1]
    before = quarters[(pd.Timestamp(now["periodEnd"]) - ends).dt.days.between(350, 380)]
    if not len(before):
        return None
    before = before.iloc[-1]
    out = []
    for column, name in (("revenue", "Revenue"), ("netIncome", "net profit") if now["isBank"] or pd.isna(now["operatingIncome"]) or pd.isna(before["operatingIncome"]) else ("operatingIncome", "operating profit")):
        if pd.isna(now[column]) or pd.isna(before[column]) or (column == "revenue" and min(now[column], before[column]) <= 0) or (before[column] > 0 and now[column] / before[column] > 11):
            return None  # more than eleven times as much says more about the year before
        out.append(_growth(float(now[column]), float(before[column]), name))
    return out


def _results_words(periods, day, move):
    quarter = quarter_of(periods, day)
    if quarter is None:
        return ""
    (sales, more), (profit, better) = quarter
    sales = sales.replace("Revenue was", "Sales were")
    words = f"{sales} on a year before, and {profit}."
    if more and better and move < 0:
        words += " The stock still fell."
    if more is False and better is False and move > 0:
        words += " The stock still rose."
    return words


def _list(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _around(row, industry, index_name):
    """How the market and the industry did that day."""
    parts = [f"the {index_name} {_went(row.market)}"] if pd.notna(row.market) else []
    if pd.notna(row.industry) and industry:
        parts.append(f"the middle of {int(row.peers)} other companies in {industry.replace(' - ', ', ')} {_went(row.industry)}")
    return " and ".join(parts)


def _sentence(text):
    return text[:1].upper() + text[1:] + ("" if text.endswith((".", "!", "?")) else ".")


def _short(row, topics, periods, day):
    """A few words for a mark on the story chart."""
    way = "Rose" if row.move > 0 else "Fell"
    if row.kind == RESULTS:
        quarter = quarter_of(periods, day)
        if quarter is None:
            return "Quarterly Results"
        words = quarter[1][0]
        if "zero" in words:
            return "Profit after a Loss" if "above" in words else "A Quarter with a Loss"
        return "Profit about the Same" if "the same" in words else words.replace("operating profit was", "Operating Profit").replace("net profit was", "Net Profit")
    if row.kind in (FILING, LATE):
        return SHORTER.get(topics[0], topics[0])
    return {EARLY: "Early Look at Results", SECTOR: f"Its Industry {way} Too", WHOLE: f"The Whole Market {way}", REPORT: "Yearly Report" if topics and "Annual" in topics[0] else "Quarterly Report",
            NEWS: "Company News"}.get(row.kind, "Reason Not Known")


def _card(row, before, name, industry, index_name, periods, read):
    day, filed, topics = pd.Timestamp(row.day), pd.Timestamp(row.filed) if row.filed else None, row.topics.split("; ") if row.topics else []
    when, around, said = _when(filed, before, day) if filed is not None else "", _around(row, industry, index_name), read.get(row.url) or read.get(row.day)
    went, more, text = "rose" if row.move > 0 else "fell", [], ""
    if row.kind == RESULTS:
        title = f"{name} had published its results the evening before." if when == "the evening before" else f"{name} published its results {'that day' if when == 'later' else when}."
        text = " ".join(part for part in (_results_words(periods, day, row.move), _sentence(said) if said else f"It also told the SEC: {_list(topics)}." if topics else "") if part)
        if pd.notna(row.usual) and row.results >= results_moves.FEWEST:
            more.append(["Is That Usual?", f"On the trading days after its last {int(row.results)} results, the stock moved {row.usual:.0%} up or down in the middle case."])
    elif row.kind == EARLY:
        title = _sentence(said) if said else f"{name} gave the SEC figures on its business {'about that day' if when == 'later' else when}."
        text = f"It also told the SEC: {_list(topics)}." if topics and not said else ""
    elif row.kind in (FILING, LATE):
        title = _sentence(said) if said else f"{name} told the SEC: {topics[0]}."
        others = topics[1:] if not said else []
        text = " ".join(part for part in ("The filing came later and says that it happened that day." if row.kind == LATE else "", f"Also in its filings: {_list(others)}." if others else "") if part)
    elif row.kind == SECTOR:
        title, text = f"Its industry {went} too that day.", _sentence(around) + f" We found no filing from {name} that names another subject."
    elif row.kind == WHOLE:
        title, text = f"The whole market {went} that day.", _sentence(around) + f" We found no filing from {name} that names another subject."
    elif row.kind == REPORT:
        title, text = f"{name} sent the SEC its {'yearly' if 'Annual' in topics[0] else 'quarterly'} report {when}.", _sentence(around) if around else ""
    elif row.kind == NEWS:
        title, text = _sentence(said) if said else f"{name} sent news to the SEC {'about that day' if when == 'later' else when}.", "" if said else "The form doesn't say what it is about. The filing does."
    else:
        title, text = f"We found no filing from {name} that could explain this day.", f"The market gives no clear answer either: {around}." if around else ""
        more.append(["Where We Looked", f"In the news and reports that {name} sent to the SEC. Rumors and press reports aren't in there."])
    if row.kind not in (SECTOR, WHOLE, NOTHING, REPORT) and _along(row.move, row.industry, INDUSTRY):
        text = f"{text} Its industry {_went(row.industry)} that day too.".strip()
    return {
        "day": row.day, "move": round(float(row.move), 5), "found": row.kind != NOTHING, "title": title, "text": text, "short": _short(row, topics, periods, day), "url": row.url or None, "more": more,
        "filed": f"Sent to the SEC on {filed:%b} {filed.day}, {filed.hour % 12 or 12}:{filed:%M %p} ET" if filed is not None else None, "note": f"{NOTE} {NO_PROOF}" if row.kind != NOTHING else NOTE,
    }


def cards(rows, days, name, industry, index_name, periods=None, read=None):
    """What the chart shows for each big day of one stock, oldest first. days are its trading days, name is short, and read is {address or day: what a filing says}."""
    out = []
    for row in rows.sort_values("day").itertuples():
        at = days.searchsorted(pd.Timestamp(row.day))
        if 0 < at < len(days) and days[at] == pd.Timestamp(row.day):
            out.append(_card(row, days[at - 1], name, industry if isinstance(industry, str) else "", index_name, periods, read or {}))
    return out


def by_hand(cards, days):
    """cards with the words of the days whose papers somebody read: rows of ticker, day, short, text and url. A day of ticker "*" is one of the whole market, and only helps where nothing else is known."""
    whole, own = days[days["ticker"].eq("*")].set_index("day"), days[days["ticker"].ne("*")].set_index("day")
    out = []
    for card in cards:
        row = own.loc[card["day"]] if card["day"] in own.index else whole.loc[card["day"]] if card["day"] in whole.index and not card["found"] else None
        if row is None:
            out.append(card)
            continue
        filing = "sec.gov/" in row["url"]
        out.append({**card, "found": True, "title": f"{row['short']}.", "text": row["text"], "short": row["short"], "url": row["url"], "filed": card["filed"] or "", "more": [part for part in card["more"] if card["found"]],
                    **({} if filing else {"link": "Read the Announcement"}), "note": card["note"] if card["found"] else f"{card['note']} {NO_PROOF}", "read": True})
    return out
