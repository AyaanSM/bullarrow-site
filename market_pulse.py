"""What is new in the market, as short lists of events. No Streamlit, no network and no file access.

Every list is a table with the columns in COLUMNS, whichever source it comes from, so pulse_view.py draws all of them in
one way. NEW is the past week for what has happened, and the coming week for what is still ahead.
"""

import html
import re
from typing import NamedTuple

import pandas as pd

import filings_engine as filings
import ownership_engine as ownership
from earnings_calls import with_attachments

COLUMNS = ["day", "ticker", "text", "amount", "way", "url", "topic", "size"]
WEEK, MONTH = 7, 30  # days
AHEAD, PAST = "ahead", "past"
PULSE, TRADES, ACTIONS = "Market Pulse", "Latest Trades", "Corporate Actions"
GROUPS = (PULSE, TRADES, ACTIONS)
BOUGHT, SOLD = "up", "down"
STAKE = "Investor Took a 5%+ Stake to Seek Influence"
BUYBACK = "Company Offers to Buy Back Shares"
LATE_REPORTS = ("NT 10-K", "NT 10-Q")  # a company says that its report won't be on time
MERGERS = {
    "Offer to Buy the Company's Shares": "Offer for a company's shares, as buyer or target",
    "Merger Paperwork": "Filed the plan for a merger",
    "Merger Vote": "Asks its owners to vote on a merger",
    "Change of Control": "Has a new owner in charge",
}


class Row(NamedTuple):
    key: str  # in the address, as in ?pulse=insiders
    title: str
    icon: str  # a Material Symbols name
    group: str
    about: str
    when: str = PAST
    note: str = ""  # below the list
    button: str = "Open"  # beside an event that has a document


ROWS = {row.key: row for row in (
    Row("announcements", "Announcements", "campaign", PULSE, "What companies told the government. They have four business days to report anything important.",
        note="Sorted by the codes companies give the SEC, not by reading the text, so open the filing before drawing a conclusion. Results and yearly reports have rows of their own. Companies based outside the US report in other ways and are mostly missing."),
    Row("industries", "Industries", "factory", PULSE, "How each industry is doing, from the strongest to the weakest."),
    Row("calls", "Earnings Calls", "call", PULSE, "Companies that just told investors how the last three months went. Open the press release to see the numbers.",
        note="Dated by the day the results were filed. Nearly all companies hold their call within a day of it. From the SEC.", button="Press Release"),
    Row("coming-calls", "Upcoming Calls", "phone_in_talk", PULSE, "When companies will talk about their results. Anyone can listen in on their websites.", AHEAD,
        note="New York time. Only calls that already have a time are listed. A day can still change. Source: Yahoo Finance."),
    Row("annual-reports", "Annual Reports", "menu_book", PULSE, "The long yearly report, with everything a company does, earns, owes and worries about.",
        note="From the SEC. Companies based outside the US file a different report, which isn't listed here.", button="Report"),
    Row("foreign", "Foreign Investors", "public", PULSE, "Whether people and governments outside the US put money into US stocks or took it out."),
    Row("results", "Upcoming Results", "event", PULSE, "When companies will say how much they sold and earned.", AHEAD,
        note="An expected day is a guess from past years. Source: Yahoo Finance."),
    Row("stakes", "Large Stakes", "pie_chart", TRADES, "Investors who now own more than 5% of a company and may push it to change.",
        note="From Schedule 13D reports to the SEC. The filing names the investor and says what they want. A listed company that owns a stake in another one is shown too."),
    Row("insiders", "Insider Trades", "badge", TRADES, "Bosses, directors and owners of more than 10% who bought or sold shares of their company. Neither says much about where a stock goes: a year later, 37 in 100 beat the S&P 500 after insiders bought, as at other companies of the same size.",
        note="Only trades on the open market. Shares received as pay, gifts and used options are left out. Many sales were planned months earlier. Source: the insiders' own reports to the SEC."),
    Row("splits", "Splits", "call_split", ACTIONS, "A split changes the number of shares. What you own is worth the same.", AHEAD,
        note="When many shares become one, the price was often very low, and the company may be trying to stay on the exchange. Source: Yahoo Finance."),
    Row("bonus", "Splits and Bonus Shares", "call_split", ACTIONS, "Owners got more shares, and the price fell to match. What they own is worth the same.",
        note="The day is the first one at the new price. The free data doesn't say which was a split and which a bonus. Source: Yahoo Finance."),
    Row("buybacks", "Buyback Offers", "currency_exchange", ACTIONS, "Companies that offer to buy their own shares back from the people who own them.",
        note="From offers filed with the SEC. Everyday buybacks on the exchange aren't filed one by one, so they are missing."),
    Row("dividends", "Dividends", "payments", ACTIONS, "Cash that companies are about to pay their owners.", AHEAD,
        note="The day the money is paid. To get it, you must have owned the stock on an earlier day. The amount is for a whole year. Source: Yahoo Finance."),
    Row("paid-dividends", "Dividends", "payments", ACTIONS, "Cash that companies are paying their owners.",
        note="The first day a buyer no longer gets the dividend. The money arrives later. Source: Yahoo Finance."),
    Row("mergers", "Takeovers and Mergers", "handshake", ACTIONS, "Companies that are being bought, or that want to join another one.",
        note="From the SEC's merger forms. The same form is sometimes used to swap old bonds for new ones."),
)}


# Kinds of announcements that owners want to hear of first, before the many about routine matters
TELLING = ("Past Accounts Can't Be Relied On", "Bankruptcy", "Purchase or Sale of a Business", "Restructuring or Layoffs", "Write-Down of Assets", "Change of Auditor", "Leadership Change", "Major Contract Signed")


def most_important(key, table, today, when, day_text):
    """(ticker, words with {name} in the place of its company) of the event to show beside a row, or None.

    It is the one of the largest company, the largest purchase among insiders, or for announcements the most telling kind."""
    near = within(table, today, when)
    span = pd.Timedelta(days=WEEK)
    near = near[(near["day"] - today).abs() <= span] if ((near["day"] - today).abs() <= span).any() else near
    if key == "insiders":
        near = near[near["topic"].eq("Bought")]
    if key == "announcements":
        near = near[near["topic"].isin(TELLING)]
        near = near[near["topic"].eq(min(near["topic"], key=TELLING.index))] if len(near) else near
    if near.empty:
        return None
    top = near.loc[near["size"].idxmax()]
    if key == "insiders":
        return top["ticker"], f"{top['text'].split(', ')[0]} {top['amount'][:1].lower()}{top['amount'][1:]} of {{name}}"
    if key == "announcements":
        return top["ticker"], f"{{name}}: {top['topic']}"
    if key == "stakes":
        return top["ticker"], "An investor now owns more than 5% of {name}"
    if key == "mergers":
        return top["ticker"], f"{{name}}: {top['text'][:1].lower()}{top['text'][1:]}"
    if key in ("splits", "bonus"):
        return top["ticker"], f"{{name}}: {top['text'][:1].lower()}{top['text'][1:]}"
    return top["ticker"], f"{{name}}, {day_text(top['day'])}"


def _table(rows):
    table = pd.DataFrame(rows, columns=COLUMNS)
    return table.assign(day=pd.to_datetime(table["day"]))


def _filed(listed, texts):
    """Filings as events. texts gives each one's text, in the same order, or is one text for all."""
    return _table({
        "day": listed["filed"].to_numpy(), "ticker": listed["ticker"].to_numpy(), "text": texts if isinstance(texts, str) else list(texts), "amount": "", "way": "",
        "url": listed["url"].to_numpy(), "topic": listed["topic"].to_numpy(), "size": 0.0,
    })


def _topics(main, others):
    """All of a filing's topics. Most have an investor update beside the news itself, which says nothing more."""
    return "; ".join([main, *(name for name in others.split("; ") if name and name not in (filings.INVESTORS, filings.OTHER))])


def _is_results(listed):
    also = listed["alsoAbout"].fillna("").str.split("; ").map(lambda topics: filings.RESULTS in topics)
    return listed["form"].isin(["8-K", "8-K/A"]) & (listed["topic"].eq(filings.RESULTS) | also)


COVER, FIRST_PAGES = 8_000, 40_000  # letters


def is_merger(text):
    """Whether an S-4 is about a merger. Companies use the same form to swap their bonds for new ones. text is the whole filing in small letters."""
    cover = text[:COVER]
    if re.search(r"offers? to exchange|exchange offer", cover) and re.search(r"\bnotes\b|\bdebentures\b", cover) and "merger agreement" not in cover:
        return False
    return bool(re.search(r"merger agreement|agreement and plan of (?:merger|reorgani[sz]ation)|\bmerge with and into\b|business combination agreement|\bmergers?\b.{0,200}\bshareholders|\bmergers?\b.{0,200}\bstockholders", text[:FIRST_PAGES]))


def from_filings(listed):
    """{row: its events} from the SEC's list."""
    results, notice = _is_results(listed), listed["form"].isin(["8-K", "8-K/A", *LATE_REPORTS])
    news, calls = listed[notice & ~results], listed[results & listed["form"].eq("8-K")].drop_duplicates(["ticker", "filed"])
    annual, stakes = listed[listed["form"].eq("10-K")], listed[listed["topic"].eq(STAKE)].drop_duplicates(["ticker", "filed"])
    buybacks, mergers = listed[listed["topic"].eq(BUYBACK)], listed[listed["topic"].isin(MERGERS)].drop_duplicates(["ticker", "topic"])
    return {
        "announcements": _filed(news, [_topics(*pair) for pair in zip(news["topic"], news["alsoAbout"].fillna(""))]),
        "calls": _filed(calls.assign(url=calls["url"].map(with_attachments)), ""),  # the numbers are in an attachment
        "annual-reports": _filed(annual, ""),
        "stakes": _filed(stakes, ["Stake of more than 5%"] * len(stakes)),
        "buybacks": _filed(buybacks, ["Offers to buy back its own shares"] * len(buybacks)),
        "mergers": _filed(mergers, mergers["topic"].map(MERGERS)),
    }


def insiders(trades, money):
    """One event per person, day and kind of trade, because a large order is often reported in many pieces. money writes an amount."""
    whole = trades.groupby(["date", "ticker", "insider", "kind"], as_index=False).agg(position=("position", "first"), value=("value", "sum"))
    bought = whole["kind"].eq(ownership.BUY)
    return _table({
        "day": whole["date"], "ticker": whole["ticker"],
        "text": [f"{name}, {role}" if role else name for name, role in zip(whole["insider"], whole["position"].fillna(""))],
        "amount": [f"{'Bought' if up else 'Sold'} {money(value)}" for up, value in zip(bought, whole["value"])],
        "way": bought.map({True: BOUGHT, False: SOLD}), "url": "", "topic": bought.map({True: "Bought", False: "Sold"}), "size": whole["value"],
    })


def split_text(before, after):
    """5 new shares for 1 old one, in words."""
    before, after = float(before), float(after)
    if after < before:
        return f"Every {before / after:g} shares become 1" if (before / after).is_integer() else f"Every {before:g} shares become {after:g}"
    return f"Every share becomes {after / before:g}" if (after / before).is_integer() else f"Every {before:g} shares become {after:g}"


def splits(table):
    return _table({
        "day": table["date"], "ticker": table["ticker"], "text": [split_text(*pair) for pair in zip(table["before"], table["after"])],
        "amount": "", "way": "", "url": "", "topic": "", "size": 0.0,
    })


def dividends(table, exact):
    """Coming payments. exact writes an amount per share."""
    return _table({
        "day": table["date"], "ticker": table["ticker"], "text": [f"{share:.1f}% of the price a year" if pd.notna(share) else "" for share in table["yield"]],
        "amount": [f"{exact(amount)} a year" for amount in table["yearly"]], "way": "", "url": "", "topic": "", "size": 0.0,
    })


def actions(table, exact):
    """{row: its events} from fetch_india.py's list of past splits and dividends."""
    cut, paid = table[table["kind"].eq("split")], table[table["kind"].eq("dividend")]
    return {
        "bonus": _table({"day": cut["date"], "ticker": cut["ticker"], "text": [_more_shares(times) for times in cut["amount"]], "amount": "", "way": "", "url": "", "topic": "", "size": 0.0}),
        "paid-dividends": _table({"day": paid["date"], "ticker": paid["ticker"], "text": "A share", "amount": [exact(amount) for amount in paid["amount"]], "way": "", "url": "", "topic": "", "size": 0.0}),
    }


def _more_shares(times):
    """Yahoo gives one number for a split, such as 1.5 for a bonus of one share for every two."""
    for before in range(1, 101):
        after = times * before
        if abs(after - round(after)) < 0.002 * before and round(after):
            return split_text(before, round(after))
    return f"Every share becomes {times:.3g}"


def calls(table, clock):
    """Coming earnings calls. clock writes a moment's time of day."""
    when = pd.to_datetime(table["time"], utc=True).dt.tz_convert("America/New_York")
    return _table({
        "day": when.dt.tz_localize(None).dt.normalize(), "ticker": table["ticker"], "text": "", "amount": [clock(moment) for moment in when],
        "way": "", "url": "", "topic": "", "size": 0.0,
    })


def results(tickers, days, guesses, sessions=None):
    """Companies' next reports. A guessed day says so."""
    return _table({
        "day": pd.to_datetime(pd.Series(list(days))).dt.normalize(), "ticker": list(tickers), "text": ["Expected" if str(guess) == "True" else "Confirmed" for guess in guesses],
        "amount": list(sessions) if sessions is not None else "", "way": "", "url": "", "topic": "", "size": 0.0,
    })


# ---------------------------------------------------------------- choosing and counting

def within(table, today, when, days=MONTH):
    """The events of the coming or past days, today included in both, the nearest day first."""
    today = pd.Timestamp(today)
    first, last = (today, today + pd.Timedelta(days=days)) if when == AHEAD else (today - pd.Timedelta(days=days), today)
    return table[table["day"].between(first, last)].sort_values(["day", "size"], ascending=[when == AHEAD, False], kind="stable", ignore_index=True)


def worst_warnings(listed, rates, today):
    """Each company's most serious warning of the past week, the most serious kind first and in a kind the newest. listed is warnings.csv
    and rates how often such companies went bankrupt, by sign. attrs["since"] is the first day that counts."""
    since = pd.Timestamp(today) - pd.Timedelta(days=WEEK)
    near = listed[pd.to_datetime(listed["filed"]).between(since, pd.Timestamp(today))]
    near = near.assign(rate=near["sign"].map(rates)).sort_values(["rate", "filed"], ascending=False, kind="stable").drop_duplicates("ticker").reset_index(drop=True)
    near.attrs["since"] = since
    return near


def largest_buys(table, today):
    """One row for each company whose insiders bought in the past week, the largest amount first: people, who (the one who bought most), first and last day, value."""
    if table is None:
        return pd.DataFrame()
    near = within(table[table["topic"].eq("Bought")], today, PAST, WEEK)
    if near.empty:
        return near
    near = near.sort_values("size", ascending=False, kind="stable")
    return near.groupby("ticker", as_index=False).agg(
        people=("text", "nunique"), who=("text", lambda names: names.iloc[0].split(", ")[0]), first=("day", "min"), last=("day", "max"), value=("size", "sum"),
    ).sort_values("value", ascending=False, kind="stable", ignore_index=True)


def _number(url):
    """A filing's own number, which is in its address. Buyer and target have different addresses for the same filing."""
    found = re.search(r"/(\d{18})/", str(url))
    return found[1] if found else str(url)


BOTH = {STAKE: "A report of a stake above 5% involves both companies", "Offer to Buy the Company's Shares": "An offer to buy shares involves both companies"}
ALONE = {STAKE: "An owner of more than 5% reported its stake"}


def deals(tables, today):
    """The past week's mergers, offers and large stakes, one row for each filing, that of the largest company first: tickers, text, day, url."""
    tables = [table for table in tables if table is not None and len(table)]
    near = within(pd.concat(tables), today, PAST, WEEK) if tables else pd.DataFrame()
    if near.empty:
        return near
    rows = []
    for _, same in near.assign(number=near["url"].map(_number)).sort_values("size", ascending=False, kind="stable").groupby("number", sort=False):
        first, tickers = same.iloc[0], list(dict.fromkeys(same["ticker"]))
        text = BOTH.get(first["topic"], first["text"]) if len(tickers) > 1 else ALONE.get(first["topic"], first["text"])
        rows.append({"tickers": tickers, "text": text, "day": first["day"], "url": first["url"]})
    return pd.DataFrame(rows)


def count_text(table, today, when):
    """What stands beside a row, such as 12 new, or an empty text if nothing happened in a month."""
    week, month = (len(within(table, today, when, days)) for days in (WEEK, MONTH))
    if week:
        return f"{week:,} {'coming' if when == AHEAD else 'new'}"
    return f"{month:,} in {MONTH} days" if month else ""


# ---------------------------------------------------------------- foreign money

def flow_text(billions):
    """Bought $58.8B."""
    if abs(billions) < 0.05:
        return "Even"
    return f"{'Bought' if billions > 0 else 'Sold'} ${abs(billions):,.1f}B"


def flows_html(table, column="stocks"):
    """The months as bars from a middle line, newest first."""
    months = table[table["span"].eq("month")]
    largest = months[column].abs().max() or 1
    rows = "".join(
        f'<li><span>{pd.Timestamp(month):%b %Y}</span><i class="mp-bar"><i class="mp-{BOUGHT if value >= 0 else SOLD}" style="--w: {abs(value) / largest * 50:.1f}%"></i></i>'
        f"<b>{html.escape(flow_text(value))}</b></li>"
        for month, value in zip(months["month"][::-1], months[column][::-1])
    )
    return f'<ul class="mp-flows">{rows}</ul>'
