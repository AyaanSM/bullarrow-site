"""The sentence that opens a stock's page, and the question that opens each of its parts, both by fixed rules from its figures.

Pure logic: no Streamlit, no network, no file access.

The one thing to know is the first fact in RULES' order that is strong enough, with its numbers and the block that explains it.
Where nothing is strong enough there is no sentence. It states what the figures say and never what to do.
"""

from typing import NamedTuple

import pandas as pd

import stock_brief as brief
import stock_case as case
import statement_tables as tables
from statements import LATEST, YEAR

LARGE_LOSS = 0.05  # of sales
FAR_FROM_RIVALS, FAR_FROM_PAST = (0.55, 1.7), (0.6, 1.5)  # times the P/E of its competitors, and of its own past
HIGHEST_USUAL = 60  # a middle P/E above this comes from companies with hardly any profit
HIGHEST_PE = 300  # above this, the profit is so small that the P/E says little
FAST = 0.20  # growth a year
LEAP, DROP = 0.30, -0.15  # sales of a quarter against the same one a year before
NEAR_NOTHING = 0.005
MOST_LOST = 1000  # percent of sales. Beyond this the sales are too small to divide by
PROFIT_FALLS = 1.1  # times today's P/E. Above this on next year's profit, a stock only looks cheap


class Lead(NamedTuple):
    text: str
    block: str  # the part of the page that explains it
    short: str = ""  # what it comes down to, in a few plain words, where the sentence itself is hard
    tone: str = ""  # serious where it can't wait


def _multiple(value):
    return f"{value:,.0f}" if value >= 9.5 else f"{value:.1f}"


def _of(compared, key):
    return next((line for line in compared if line.key == key), None)


def _last(periods, kind):
    found = tables.pick(periods, kind) if len(periods) else periods
    return found.iloc[-1] if len(found) else None


def one_thing(name, periods, compared, sure, asks, changes, answered, moat, money, others="competitors"):
    """The Lead for a stock, or None. sure says whether its P/E can be trusted, changes is stock_brief.latest_quarter's, answered is a short
    answer that can't wait and that everybody may see, moat is moat_checks.Found, money writes an amount, and others is what the companies beside it are called."""
    owns = f"{name}'" if name.endswith("s") else f"{name}'s"
    if answered and answered.key == "cash":
        return Lead(f"{name} has cash for {answered.short[0].lower()}{answered.short[1:]}", "answers", tone="serious")
    latest = _last(periods, LATEST)
    if latest is not None and latest["netIncome"] < 0 and not -latest["netIncome"] < LARGE_LOSS * latest["revenue"]:
        sales = f", on sales of {money(latest['revenue'] * 1e6)}" if latest["revenue"] > 0 else ""
        return Lead(f"{name} lost {money(-latest['netIncome'] * 1e6)} over the last twelve months{sales}.", "financials")
    pe = _of(compared, "pe")
    if pe is not None and sure and 0 < pe.now <= HIGHEST_PE:
        for other, limits, says, block in (
            (pe.rivals, FAR_FROM_RIVALS, f"The middle of its {others} costs {{}}.", "peers"), (pe.usual, FAR_FROM_PAST, "In past years, {} times was usual.", "peers"),
        ):
            if 0 < other <= HIGHEST_USUAL and not limits[0] < pe.now / other < limits[1]:
                return Lead(f"{name} costs {_multiple(pe.now)} times its yearly profit. {says.format(_multiple(other))}", block)
    if asks is not None and asks.needed >= FAST:
        what = "profit per share" if asks.measure == "eps" else "sales"
        # How fast depends on the P/E that buyers will pay by then: an ordinary one, or the one that this stock usually has
        rates = sorted((asks.needed, asks.kept)) if asks.kept > NEAR_NOTHING and abs(asks.kept - asks.needed) > NEAR_NOTHING else [asks.needed]
        past = f" In the past {"three" if asks.counted == 3 else "five"} years it was {case.percent(asks.past)}." if NEAR_NOTHING < asks.past < rates[-1] else ""
        return Lead(f"To earn a buyer {asks.wanted:.0%} a year from today's price, {owns} {what} must grow {' to '.join(map(case.percent, rates))} a year for five years{', depending on its P/E by then' if len(rates) > 1 else ''}.{past}", "expects", f"Today's price counts on faster growth than in the past {'three' if asks.counted == 3 else 'five'} years." if asks.past < rates[0] else "Today's price counts on fast growth.")
    sales = next((line for line in changes if line.name == "Sales"), None)
    if sales is not None and pd.notna(sales.change) and not DROP < sales.change < LEAP:
        return Lead(f"{owns} sales {'grew' if sales.change > 0 else 'fell'} {case.percent(abs(sales.change))} in its latest quarter, to {money(sales.now)}.", "financials")
    if moat and moat.passed == moat.known == 6:
        return Lead(f"{name} passes all six of our moat checks, signs that rivals can't easily take its profit.", "moat")
    return None


# ---------------------------------------------------------------- a question for each part, with its short answer


class Answer(NamedTuple):
    question: str
    short: str
    text: str
    block: str  # where the figures behind it are
    tone: str = ""  # good, watch or serious
    live: tuple = ()  # (what the figure in the text is that moves with the share price, the figure)


def six(name, periods, compared, sure, ahead, moat, flags, changes, good, risky, others="competitors", sign="$", told=""):
    """The six questions at the top, each with a short answer. flags is (whether its reports could be checked, how many checks ran, the serious ones'
    titles, the others'), good and risky are (text, the part of the page it comes from)
    or None, and told is compared_with()'s, what the sentence above has just said."""
    out = [
        Answer("What Looks Good?", *(good[0], "", good[1]), "good") if good else Answer("What Looks Good?", "Nothing stood out in our checks.", "", "the-financials"),
        Answer("What Should I Watch?", *(risky[0], "", risky[1]), "serious" if risky[0].startswith("Lost ") else "watch") if risky else Answer("What Should I Watch?", "Nothing stood out. That doesn't make it safe.", "", "the-financials"),
        _price(compared, sure, ahead, others, told, _loses(periods)),
    ]
    kept = business(periods, sign)
    if moat:
        out.append(Answer("Can Rivals Beat It?", f"{'Not easily: passes' if moat.passed >= 5 else 'Passes'} {moat.passed} of {moat.known} moat checks", kept, "moat"))
    else:
        out.append(Answer("Does It Make Money?", kept or "Its reports can't be read yet.", "", "the-financials"))
    checked, ran, serious, watch = flags
    if not checked:
        out.append(Answer("Are There Red Flags?", "Not checked", "No recent figures that the checks can use.", "flags"))
    elif serious or watch:
        counted = " and ".join(f"{len(some)} {word}" for some, word in ((serious, "serious"), (watch, "to watch")) if some)
        out.append(Answer("Are There Red Flags?", counted[0].upper() + counted[1:], f"{[*serious, *watch][0]}{', and more' if len(serious) + len(watch) > 1 else ''}.", "flags", "serious" if serious else "watch"))
    else:
        out.append(Answer("Are There Red Flags?", "None found", f"In the {f'{ran} checks' if ran > 1 else 'one check'} that could run.", "flags"))
    out.append(_changed(changes, name, _loses(periods)))
    return out


def abroad(asked, years, sign, currency, grew):
    """The six answers with those from the yearly figures of a foreign company, whose reports no other part of the page can read.

    years holds its whole years, oldest first, with end, sales and netIncome. grew is False where prices rise so fast that growth says little.
    """
    if not len(years):
        return asked
    now, before = years.iloc[-1], years.iloc[-2] if len(years) > 1 and 350 < (years["end"].iloc[-1] - years["end"].iloc[-2]).days < 380 else None
    when = f"In the year to {now['end'] - pd.Timedelta(days=5):%B %Y}, in {currency}."
    kept = business(pd.DataFrame([{"kind": YEAR, "periodEnd": now["end"], "revenue": now["sales"], "netIncome": now["netIncome"]}]), sign)
    if not kept and pd.notna(now["netIncome"]):  # a bank's report often has no line for all its sales
        kept = f"It made a {'loss' if now['netIncome'] < 0 else 'profit'} in its last year."
    out = []
    for one in asked:
        if one.question == "Does It Make Money?" and kept:
            one = one._replace(short=kept, text=when)
        elif one.question == "What Changed Lately?" and grew and before is not None and before["sales"] > 0 and now["sales"] > 0:
            change = now["sales"] / before["sales"] - 1
            moved = "about unchanged" if abs(change) < NEAR_NOTHING else f"{'up' if change > 0 else 'down'} {case.percent(abs(change))}"
            one = one._replace(short=f"Sales {moved} in its last year", text=when)
        elif one.question == "Are There Red Flags?" and one.short == "Not checked":
            one = one._replace(text="Our checks can't read its reports yet.")
        out.append(one)
    return out


def compared_with(lead, others="competitors"):
    """What The One Thing to Know held the P/E against: rivals, past or nothing. The answer about the price leaves that out."""
    if lead is None or lead.block != "peers":
        return ""
    return "rivals" if f"of its {others} costs" in lead.text else "past"


def _loses(periods):
    latest = _last(periods, LATEST)
    return latest is not None and bool(latest["netIncome"] < 0)


def _price(compared, sure, ahead, others, told="", loses=False):
    question, verdict = "Is It Expensive?", brief.price_verdict(compared)
    if not verdict:
        return Answer(question, "Not enough history", "We can't say yet what is usual for this stock.", "the-price")
    level, line = verdict
    if line.key == "pe" and not sure:
        return Answer(question, "Can't be compared fairly", "Its profit differs between sources, or its share count changed.", "the-price")
    short = {"cheap": "Cheaper than usual", "usual": "About as usual", "expensive": "More than usual"}[level]
    if level == "cheap" and line.key == "pe" and ahead > PROFIT_FALLS * line.now:
        short = "Cheaper than usual, if profit holds"
    elif level == "cheap" and loses:
        short = "Cheaper than usual, but it loses money"
    beside = f", {others} {brief.written(line.rivals)}" if pd.notna(line.rivals) else ""
    if told == "rivals" and line.key == "pe":
        beside = ""
    usual = f"Its usual is {brief.written(line.usual)}{beside}."
    if told == "past" and line.key == "pe":
        usual = f"{beside[2].upper()}{beside[3:]}." if beside else ""
    return Answer(question, short, f"{line.name} {brief.today(line)}. {usual}".strip(), "peers", live=(brief.LIVE[line.key], brief.today(line)) if line.key in brief.LIVE else ())


def _changed(changes, name, loses=False):
    """Its latest quarter against the same one a year before."""
    sales, profit = (next((line for line in changes if line.name == name), None) for name in ("Sales", "Net Profit"))
    question = "What Changed Lately?"
    if sales is None or pd.isna(sales.change):
        return Answer(question, "No figures to compare yet", "", "the-financials")
    moved = lambda change: "unchanged" if abs(change) < NEAR_NOTHING else f"{'up' if change > 0 else 'down'} {case.percent(abs(change))}"
    if profit is None:
        text = ""
    elif profit.now < 0:
        text = "It made a loss" + (", as a year before." if profit.before < 0 else ", after a profit a year before." if profit.before > 0 else ".")
    elif profit.before < 0:
        text = "It made a profit in this quarter, and a loss over the year." if loses else "It made a profit, after a loss a year before."
    else:
        text = f"Net profit {moved(profit.change)}." if pd.notna(profit.change) else ""
    return Answer(question, f"Sales {moved(sales.change)} on a year before", text if "this quarter" in text else f"{text} Latest quarter.".strip(), "the-financials")


def business(periods, sign="$"):
    """What it keeps of its sales, in a sentence, or nothing where that isn't known."""
    latest = _last(periods, LATEST)
    latest = _last(periods, YEAR) if latest is None else latest
    if latest is None or pd.isna(latest["netIncome"]):
        return ""
    profit, sales = latest["netIncome"], latest["revenue"]
    if not sales > 0:  # no sales yet, or twelve months that can't be added up
        return "It made a loss over the last twelve months." if profit < 0 and latest["kind"] == LATEST else ""
    kept = profit / sales * 100
    if kept < -MOST_LOST:
        return "It loses many times what it sells."
    if kept < -100:
        return f"For every {sign}100 it sells, it loses {sign}{-kept:.0f}."
    if kept > 100:
        return "Its profit is larger than its sales, so much of it comes from outside its business."
    return f"Of every {sign}100 it sells, it {'keeps' if kept >= 0 else 'loses'} {sign}{abs(kept):.0f} after all costs." if abs(kept) >= 0.5 else "It keeps next to nothing of what it sells."
