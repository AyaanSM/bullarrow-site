"""What decides whether a stock is worth owning: the profit that today's price asks for, and the questions its figures raise.

Pure logic: no Streamlit, no network, no file access.

What the price asks for is arithmetic, not a forecast. It assumes that a buyer wants WANTED a year, dividends included, and
that in YEARS years the stock sells for the P/E of an ordinary large company today. A company that keeps a higher P/E
needs less growth, and one that ends lower needs more. The page lets a visitor change both.
Without a profit there is no P/E, so sales are used, with the profit that a profitable company of the same kind keeps.
Reported profit can be far from what analysts count, because of a large write-down or the sale of a division (Pfizer and
Boeing in 2026). Then the sums start from what analysts expect for this fiscal year, or from sales if that is a loss.
Landlords (REITs) are left out: the wear on their buildings makes their profit look far too small.

The questions come from fixed rules. Each needs a figure behind it, and those that weigh more come first. The limits are
common rules of thumb. They haven't been tested for predicting returns, so a question is a reason to look, not to sell.
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

import answer_odds as odds
import home_stories
import stock_check
import stock_brief as brief
import stock_facts as facts
import statement_tables as tables
from statements import LATEST, QUARTER, YEAR

YEARS = 5
WANTED = {"us": 0.10, "in": 0.12}  # a year with dividends. About what shares have returned over many decades, in each country's money
LARGE = {"us": 1e10, "in": 2e11}  # companies above this market value count as large
TINY_PROFIT = 150  # above this P/E there is hardly a profit to grow from
MOST_SALES = 100  # times yearly sales. Above this the price has little to do with today's business
CLOSE = 0.03  # a year. Nearer than this, what is needed and what was done are about the same
MOST_DIVIDEND = 0.12  # a higher yield is usually a payment that won't come again
ONE_OFF = 2.0  # times. Reported profit and this year's forecast further apart than this don't describe the same business
FOREIGN = 3.0  # times. For a company from abroad, further apart means another currency
SAME_MONEY = 1.5
SPLITS = (1.5, 2, 3, 4, 5, 10, 20)  # a share count that moves by one of these from one year to the next may be a split that a report didn't adjust
NEAR_SPLIT = 0.04
AGREE = (0.75, 1 / 0.75)  # what the quoted profit may be of the one in the reports. Further apart, no sum is made from it
AGREE_SALES = (0.85, 1 / 0.85)
OLD_REPORT = 250  # days after which a report says little about today
LITTLE = 0.03  # a year of growth that asks for hardly more than holding on
EARLIER = 5  # years drawn
ORDINARY = {"eps": 0.08, "sales": 0.05}  # a year. About half of large US companies grew this fast over five years, see data/history_rates.json
FAST = 0.20  # a year. About one large US company in five kept up such growth in profit for five years
APART = 0.1  # of the P/E. A usual one nearer to the ordinary one gives about the same answer
MUCH_SHORT, SOME_SHORT = 0.10, 0.05  # of the tradable shares
MOVED = 0.05  # a change of the profit forecast over 90 days that counts
MOST = 3  # questions on the page


class Bar(NamedTuple):
    when: str
    kind: str  # past, now, forecast or needed
    value: float


class Asked(NamedTuple):
    """What today's price asks for. Rates are per year."""
    measure: str  # eps or sales
    price: float
    base: float  # the yearly profit per share the sums start from. For sales it is what one share would earn at margin
    dividend: float
    final_pe: float
    wanted: float
    needed: float
    past: float
    expected: float  # by analysts, over the next two years
    margin: float  # only for sales
    bars: list
    year: int  # the one the needed figure belongs to
    adjusted: bool  # whether reported profit is far from what analysts count, so that the sums don't start from it
    level: str  # high, between, low, margin where little growth is needed but a normal profit is, or empty when there is nothing to compare with
    usual: float = np.nan  # the P/E that the stock itself usually has, where that changes the answer
    kept: float = np.nan  # the growth needed at that P/E
    counted: int = 0  # the years that past covers


class Question(NamedTuple):
    key: str
    weight: float
    title: str
    text: str
    look: str  # what in the coming reports would answer it
    block: str  # the part of the page with the figures


# ---------------------------------------------------------------- what the price asks for


def ordinary_pe(table, country):
    """The middle P/E of the large companies that make money."""
    large = table[table["marketCap"].ge(LARGE[country]) & table["trailingPE"].gt(0)]
    return float(round(large["trailingPE"].median())) if len(large) else np.nan


def ordinary_margin(table, sector, country):
    """What a large, profitable company of the sector keeps of its sales."""
    alike = table[table["marketCap"].ge(LARGE[country]) & table["sector"].eq(sector) & table["profitMargins"].gt(0)]
    return float(alike["profitMargins"].median()) if len(alike) >= 5 else np.nan


def needed_growth(price, base, dividend, final_pe, wanted, years=YEARS):
    """The yearly growth in profit that turns price into wanted a year."""
    return (1 + wanted - dividend) * (price / (base * final_pe)) ** (1 / years) - 1


def outcome(price, base, growth, final_pe, dividend, years=YEARS):
    """(the price in years, the yearly return with dividends) for a growth and a final P/E. visitor_tools/stock.js does the same sums."""
    later = base * (1 + growth) ** years * final_pe
    return later, (later / price) ** (1 / years) - 1 + dividend


def _level(needed, others):
    known = [value for value in others if pd.notna(value)]
    if not known:
        return ""
    return "high" if needed > max(known) + CLOSE else "low" if needed < min(known) - CLOSE else "between"


def is_landlord(row):
    return str(row.get("industry")).startswith("REIT")


def same_money(row, periods):
    """Whether Yahoo's amounts are in the currency of the price. For a company from abroad they can be in its own, and only
    its reports to the SEC in dollars can confirm them."""
    if row.get("country") in ("United States", "India") or pd.isna(row.get("country")):
        return True
    found = pd.concat([tables.pick(periods, LATEST), tables.pick(periods, YEAR).tail(1)])["revenue"].dropna() if len(periods) else ()
    ratio = facts.over(facts.number(row, "totalRevenue"), found.iloc[0] * 1e6) if len(found) else np.nan
    return 1 / SAME_MONEY < ratio < SAME_MONEY


def comparable(years):
    """The newest fiscal years in a row whose profit per share can be compared: no year missing, no share count that looks like
    an unadjusted split, and a profit per share that fits the profit."""
    if len(years) < 2:
        return years
    apart = pd.to_datetime(years["periodEnd"]).diff().dt.days
    moved = years["shares"].astype(float) / years["shares"].astype(float).shift()
    moved = moved.where(moved >= 1, 1 / moved)
    broken = apart.notna() & ~apart.between(350, 380)
    for split in SPLITS:
        broken |= (moved / split - 1).abs() <= NEAR_SPLIT
    odd = years["eps"].astype(float) * years["netIncome"].astype(float) < 0
    starts = [at for at, wrong in enumerate(broken) if wrong] + [at + 1 for at, wrong in enumerate(odd) if wrong]
    return years.iloc[max(starts, default=0):]


def _newest(periods):
    found = tables.pick(periods, LATEST) if len(periods) else periods
    return found.iloc[-1] if len(found) else None


def _differ(quoted, reported, limits):
    return pd.notna(quoted) and pd.notna(reported) and reported != 0 and not limits[0] <= quoted / reported <= limits[1]


def disputed(row, periods):
    """Whether the quoted profit per share is far from the one in the company's reports. Often one of them counts a sale or a write-down that the other leaves out."""
    last, quoted = _newest(periods), facts.number(row, "trailingEps")
    return last is not None and abs(quoted - last["eps"]) >= 0.05 and _differ(quoted, last["eps"], AGREE)


def sure_of_pe(row, periods):
    """Whether today's P/E can be held against those of the past years."""
    years = tables.pick(periods, YEAR).tail(EARLIER + 1) if len(periods) else periods
    return not disputed(row, periods) and len(comparable(years)) == len(years)


def asked(row, periods, expected, final_pe, margin, wanted, today, usual=np.nan):
    """What the price asks for, or None where neither a profit nor sales say anything about it. usual is the stock's own middle P/E of the past years."""
    price, pe, sales, value = (facts.number(row, name) for name in ("price", "trailingPE", "totalRevenue", "marketCap"))
    dividend = facts.number(row, "dividendYield")
    dividend = min(dividend, MOST_DIVIDEND) if dividend > 0 else 0.0
    if not price > 0 or not final_pe > 0 or is_landlord(row):
        return None
    coming, base = facts.estimates(expected), price / pe if pe > 0 else np.nan
    this = next((year.eps for year in coming if year.forecast), np.nan)
    apart = max(this / base, base / this) if this > 0 and base > 0 else np.inf if pd.notna(this) else 1
    if apart > FOREIGN and row.get("country") not in ("United States", "India"):
        coming, apart = [], 1
    adjusted = apart > ONE_OFF and this > 0
    if adjusted:
        base = this
    by_profit = price / base <= TINY_PROFIT and not (apart > ONE_OFF and not adjusted)
    if not by_profit and not (same_money(row, periods) and sales > 0 and value > 0 and margin > 0 and value / sales <= MOST_SALES):
        return None
    last_reported = _newest(periods)
    if by_profit and not adjusted and disputed(row, periods) or not by_profit and last_reported is not None and _differ(sales, last_reported["revenue"] * 1e6, AGREE_SALES):
        return None
    if not by_profit:
        base, adjusted = sales * margin * price / value, pe > 0 and this <= 0
    needed = needed_growth(price, base, dividend, final_pe, wanted)
    years = comparable(tables.pick(periods, YEAR)) if len(periods) else periods
    column, start = ("eps", base) if by_profit else ("revenue", sales)
    past, counted = np.nan, 0
    if len(years):
        past, counted = next(((rate, count) for count in (5, 3) if pd.notna(rate := tables.compound(years[column], count))), (np.nan, 0))
    figure = (lambda year: year.eps) if by_profit else (lambda year: year.sales)
    ahead = [year for year in coming if year.forecast and pd.notna(figure(year)) and (by_profit or figure(year) > 0)]
    # Analysts leave out one-off costs, so their forecasts are held against their own figure for the last full year
    last = next((figure(year) for year in coming if not year.forecast), np.nan)
    rate = (figure(ahead[-1]) / last) ** (1 / len(ahead)) - 1 if ahead and last > 0 and figure(ahead[-1]) > 0 else np.nan

    scale = 1.0 if by_profit else 1e6  # statements are in millions
    bars = []
    if len(years):
        kept = years[years[column].notna()].tail(EARLIER)
        # Statements in another currency than the price, as of a foreign company, can't stand beside it
        newest = tables.pick(periods, LATEST)[column].dropna()
        newest = (newest.iloc[-1] if len(newest) else kept[column].iloc[-1] if len(kept) else np.nan) * scale
        if pd.notna(newest) and (adjusted or start / 2 < newest < start * 2):
            bars = [Bar(facts.fiscal_year(end), "past", float(value) * scale) for end, value in zip(kept["periodEnd"], kept[column])]
    reported = facts.number(row, "trailingEps") if by_profit and adjusted else start
    if pd.notna(reported):
        bars.append(Bar("Last 12 Months", "now", reported))
    bars += [Bar(year.name, "forecast", figure(year)) for year in ahead]
    end = today.year + YEARS
    bars.append(Bar(str(end), "needed", start * (1 + needed) ** YEARS))
    level = _level(needed, (past, rate))
    if level == "low" and not by_profit:
        level = "margin"
    usual = float(round(usual)) if by_profit and sure_of_pe(row, periods) and not adjusted and 1 <= usual <= TINY_PROFIT and abs(usual / final_pe - 1) > APART else np.nan
    kept = needed_growth(price, base, dividend, usual, wanted)
    return Asked("eps" if by_profit else "sales", price, base, dividend, final_pe, wanted, needed, past, rate, np.nan if by_profit else margin, bars, end, adjusted, level, usual, kept, counted)


def label_of(asks):
    """The level in view of both P/Es: also "own" where the growth is only much for this company, and "depends" where the P/E decides."""
    levels = {asks.level, _level(asks.kept, (asks.past, asks.expected)) if pd.notna(asks.kept) else asks.level}
    if len(levels) > 1:
        return "depends" if "high" in levels else "fast" if np.nanmax([asks.needed, asks.kept]) > FAST else "between"
    most = np.nanmax([asks.needed, asks.kept])
    if asks.level == "high":
        return "own" if most <= ORDINARY[asks.measure] else "high"
    return "fast" if asks.level and most > FAST else asks.level


def against(asks):
    """What the level was held against, as only one of the two may be known: (what it has done, what analysts expect)."""
    return [text for text, rate in (("it has done", asks.past), ("analysts expect", asks.expected)) if pd.notna(rate)]


def needs(asks):
    """The growth that the price asks for in a few words, with both P/Es where they differ: 14% to 23% a year."""
    low, high = sorted((asks.needed, asks.kept if pd.notna(asks.kept) else asks.needed))
    return f"{percent(low)} to {percent(high)} a year" if low > 0.005 and percent(low) != percent(high) else f"{percent(high)} a year"


def how_many(history, asks, sales):
    """(for each speed from history["from"] on, how many of 100 US companies grew at least that fast over five years; how many
    stretches of five years that counts; whether they are large ones), or None where the company is too small to be held against them."""
    if history is None or not sales >= 1e8:
        return None
    size = "large" if sales >= 2e9 else "all"
    found = history["growth"]["eps" if asks.measure == "eps" else "revenue"][size]
    return found["share"], found["count"], size == "large"


def share_at(shares, start, growth):
    """How many of 100 grew at least that fast, between the whole percents that were counted. stock.js does the same."""
    at = min(max(growth * 100 - start, 0), len(shares) - 1)
    low = int(at)
    return shares[low] + (shares[min(low + 1, len(shares) - 1)] - shares[low]) * (at - low)


# ---------------------------------------------------------------- who buys and who sells


class Side(NamedTuple):
    who: str
    did: str  # Buying, Selling, Both, Raising, Cutting, Betting Against or Quiet
    way: int  # 1 for the stock, -1 against it, 0 for neither
    text: str
    more: float = 0  # how many bought or raised, for insiders in dollars. Nothing where that isn't known
    less: float = 0  # the same for sold or cut


def _analysts(forecast, change):
    """What analysts did to their forecasts in the past month. A larger move over 90 days counts too, as many change them right after a report."""
    text, moved = stock_check.analysts(forecast), abs(change) >= MOVED
    since = f"{'raised' if change > 0 else 'cut'} their forecast for the next 12 months {'to a loss' if change <= -1 else 'by ' + percent(abs(change))} in the past 90 days" if moved else ""
    if text:
        up, down, total = (0 if pd.isna(forecast[name]) else int(forecast[name]) for name in ("thisRaised", "thisCut", "thisAnalysts"))
        if max(up, down) >= stock_check.FEW * total:
            did, way = ("Raising", 1) if up >= 2 * down else ("Cutting", -1) if down >= 2 * up else ("Both", 0)
            against = moved and way * change < 0
            return Side("Analysts", "Both" if against else did, 0 if against else way, f"{text} Even so, together they {since}." if against else text, up, down)
    if moved:
        return Side("Analysts", *(("Raising", 1) if change > 0 else ("Cutting", -1)), f"Together they {since}.{' Few changed it in the past month.' if text else ''}")
    return Side("Analysts", "Quiet", 0, text) if text else None


def sides(row, trades, moves, people, famous, owners, forecast, money):
    """What the groups that move a price did lately. trades are the insiders' of the past three months, and moves what the
    investors on Top Investors did in the newest quarter. Groups without a record are left out."""
    out = []
    if trades is not None:
        text = stock_check.insiders(trades, money)
        bought, sold = brief.insider_balance(trades) if len(trades) else (0, 0)
        did, way = ("Quiet", 0) if not text else ("Buying", 1) if bought > 2 * sold else ("Selling", -1) if sold > 2 * bought else ("Both", 0)
        out.append(Side("Insiders", did, way, text or "No managers or directors bought or sold on the open market in the past three months.", *((bought, sold) if text else (0, 0))))
    if text := stock_check.investors(moves, people, famous):
        before, now = moves["sharesBefore"].fillna(0), moves["shares"].fillna(0)
        more, less = int((now > before).sum()), int((now < before).sum())
        out.append(Side("Top Investors", *(("Buying", 1) if more >= 2 * less else ("Selling", -1) if less >= 2 * more else ("Both", 0)), text, more, less))
    if counted := brief.large_owners(owners):
        added, cut, known = counted
        out.append(Side("Largest Owners", *(("Buying", 1) if added >= 2 * cut else ("Selling", -1) if cut >= 2 * added else ("Both", 0)), f"Of its {known} largest institutions, {added} bought more and {cut} sold some in their newest reports.", added, cut))
    if side := _analysts(forecast, facts.number(row, "forecastChange")):
        out.append(side)
    short = facts.number(row, "shortShare")
    if short >= 0.0005:  # a zero is a missing figure
        did, way = ("Betting Against", -1) if short >= MUCH_SHORT else ("Some Doubt", 0) if short >= SOME_SHORT else ("Quiet", 0)
        out.append(Side("Short Sellers", did, way, f"{percent(short)} of its tradable shares are borrowed and sold, mostly by people who expect the price to fall."))
    return out


# ---------------------------------------------------------------- the questions


FLAG_TITLES = {
    "cash_gap": "Why does less cash come in than its profit suggests?", "negative_fcf": "Can it keep spending more cash than it brings in?", "receivables": "Are customers slower to pay?",
    "inventory": "Is it making more than it can sell?", "dilution": "How much of {name} will be yours after it issues more shares?", "other_income": "How much of its profit comes from its real business?",
}
FLAG_LOOKS = {
    "cash_gap": "Cash from operating activity catching up with net profit", "negative_fcf": "Free cash flow turning positive", "receivables": "Unpaid bills growing more slowly than sales",
    "inventory": "Unsold goods growing more slowly than sales", "dilution": "The number of shares holding steady", "other_income": "A higher operating profit",
}


def percent(value):
    """Whole percents, with a decimal under ten."""
    return f"{value * 100:.0f}%" if abs(value) >= 0.0995 else f"{value * 100:.1f}%"


def said(rate):
    """A yearly rate in words: grew 12% a year, or shrank 3% a year."""
    return "hardly changed" if abs(rate) < 0.005 else f"{'grew' if rate > 0 else 'shrank'} {percent(abs(rate))} a year"


def _month(day):
    return f"{pd.Timestamp(day):%B %Y}"


def cash_flow(periods):
    """(cash from the business, free cash flow, dividends) of the last twelve months, or of the last year. In full amounts."""
    for kind in (LATEST, YEAR):
        found = tables.pick(periods, kind) if len(periods) else periods
        if len(found) and pd.notna(found["operatingCash"].iloc[-1]):
            last = found.iloc[-1]
            spent = last["capitalSpending"] if pd.notna(last["capitalSpending"]) or last["operatingCash"] > 0 else 0
            return last["operatingCash"] * 1e6, (last["operatingCash"] - spent) * 1e6, last["dividends"] * 1e6
    return np.nan, np.nan, np.nan


def new_shares(cash, operating, free, profit, counted):
    """How many companies with as much cash, lasting as long, had clearly more shares a year later, in a sentence. Empty where too few were counted. See docs/answer-odds.md."""
    group = odds.cash_group(cash, operating, operating - free, profit) if counted else None
    size, length = group.split("-") if group else ("", "")
    found = counted["cash"].get(group) if length in ("under12", "under24") else None  # with more than two years left it is no question for now
    if not found or found["companies"] < odds.FEWEST:
        return ""
    return f" Of US companies that were losing money with similar cash and time left, {found['more'] * 100:.0f} in 100 had at least {odds.MORE_SHARES:.0%} more shares a year later."


def _money_questions(row, periods, name, money, today, counted=None):
    """How long the cash lasts, and whether the dividend and the interest are paid from what comes in."""
    operating, free, paid = cash_flow(periods)
    last = _newest(periods)
    if last is None and len(periods) and len(years := tables.pick(periods, YEAR)):  # a new company can have only quarters
        last = years.iloc[-1]
    if last is None or (today - pd.Timestamp(last["periodEnd"])).days > OLD_REPORT:
        return
    span = f"n the 12 months to {_month(last['periodEnd'])}"
    earned = facts.number(row, "trailingEps")
    if row["sector"] == brief.fundamentals.FINANCIALS or not same_money(row, periods):  # their cash flows and debts are their trade
        return
    cash = facts.number(row, "totalCash")
    if free < 0 and cash >= 0 and earned <= 0:
        months = cash / -free * 12
        lasts = f"about {months:.0f} months" if months < 24 else f"about {months / 12:.0f} years"
        title = f"How long will {home_stories.possessive(name)} cash last?" if months < 24 else f"When will {name} make money?"
        yield Question("cash", 95 if months < 12 else 80 if months < 24 else 58, title, f"I{span} it spent {money(-free)} more than it took in. It has {money(cash)}, enough for {lasts} at that pace. After that it has to borrow or sell new shares.{new_shares(cash, operating, free, last['netIncome'], None if row['sector'] == 'Real Estate' else counted)}",
                       "Spending falling, or how it raises new money", "financials")
    elif earned <= 0 and free > 0 and "Rental" not in str(row.get("industry")):  # new cars for hire aren't in this kind of spending
        yield Question("paper", 60, f"Is {home_stories.possessive(name)} loss real or only on paper?", f"It reported a loss, yet {money(free)} of cash was left after its spending i{span}. Large write-downs or pay in shares often explain the gap.",
                       "Whether the loss shrinks without help from pay in shares", "financials")
    dividend = facts.number(row, "dividendYield")
    if dividend >= 0.025 and paid > 0 and pd.notna(free) and row["sector"] != "Real Estate" and paid > 1.02 * free:  # a landlord's buildings count as spending
        left = f"only {money(free)} of cash was left after its spending" if free > 0 else "no cash was left after its spending"
        yield Question("dividend", 78 if free < 0.9 * paid else 72, f"Can {name} keep paying its dividend?", f"It yields {percent(dividend)}. I{span} it paid out {money(paid)}, while {left}. The rest came from savings or debt.",
                       "Free cash flow above what it pays out", "financials")
    latest = tables.pick(periods, LATEST) if len(periods) else periods
    latest = latest if len(latest) and latest["interest"].notna().any() else tables.pick(periods, YEAR) if len(periods) else periods
    if len(latest) and earned > 0:
        before_interest, interest = tables.earnings(latest)[0]["ebit"].iloc[-1], latest["interest"].iloc[-1]
        if interest > 0 and before_interest / interest < (1.5 if row["sector"] in ("Real Estate", "Utilities") else 2.5):
            yield Question("interest", 74, f"Is {home_stories.possessive(name)} debt too heavy?", f"Its operating income pays its interest only {max(before_interest / interest, 0):.1f} times. Many lenders like to see 3 or more, because one bad year can use up the rest.",
                           "Operating income rising, or debt coming down", "financials")


def _price_questions(row, periods, compared, expected, asks, name, today, exact):
    verdict, change = brief.price_verdict(compared), facts.number(row, "forecastChange")
    if verdict and verdict[1].key == "pe" and (asks and asks.adjusted or not sure_of_pe(row, periods)):  # a P/E from a year with a large one-off says nothing
        verdict = None
    _, ahead = facts.valuation(row, expected, today)["P/E"]
    fell = "to a loss" if change <= -1 else f"by {percent(-change)}"
    if verdict and verdict[1].key == "pe":
        level, line = verdict
        now, usual = f"{line.now:.1f}", f"{line.usual:.1f}"
        if level == "cheap" and change <= -0.05:
            further = f" On the profit they now expect, its P/E is {ahead:.1f}{', not ' + now if ahead > line.now * 1.1 else ''}." if pd.notna(ahead) else ""
            yield Question("trap", 88 if change <= -0.15 else 76, f"Is {name} cheap, or is its profit about to fall?", f"Its P/E of {now} looks low beside its usual {usual}. But analysts cut their profit forecast {fell} in 90 days.{further}",
                           "Analysts no longer cutting their forecasts", "estimates")
        elif level == "cheap" and change >= -0.01:
            yield Question("ignored", 62, f"Why is {name} cheaper than usual?", f"Its P/E is {now}, against a usual {usual}, although analysts {'raised their profit forecast by ' + percent(change) if change >= 0.005 else 'kept their profit forecast'} over the past 90 days. Either buyers see a problem that the forecasts don't, or the price is behind.",
                           "Profit coming in as analysts expect", "estimates")
        elif level == "expensive" and change <= -0.05:
            yield Question("both", 84, f"Why pay more for {name} while forecasts fall?", f"Its P/E of {now} is above its usual {usual}, and analysts cut their profit forecast {fell} in 90 days.", "Forecasts rising again", "estimates")
        elif level == "expensive" and change >= 0.05:
            yield Question("good_news", 64, f"Is the good news already in {home_stories.possessive(name)} price?", f"Analysts raised their profit forecast by {percent(change)} in 90 days. The P/E went up as well, to {now} from a usual {usual}.", "Profit coming in above the forecasts, not only at them", "estimates")
    if change <= -0.1 and not (verdict and verdict[1].key == "pe" and verdict[0] != "usual"):
        yield Question("cut", 70, f"What went wrong in {home_stories.possessive(name)} forecasts?", f"Analysts cut their profit forecast for the next 12 months {fell} in the past 90 days.", "Analysts no longer cutting their forecasts", "estimates")
    if asks and asks.level == "high":
        thing = "profit per share" if asks.measure == "eps" else "sales"
        short = "its profit" if asks.measure == "eps" else "its sales"
        least = np.nanmin([asks.needed, asks.kept])
        gap = least - max(rate for rate in (asks.past, asks.expected) if pd.notna(rate))
        title = f"Can {name} stop {short} from falling?" if asks.needed < LITTLE else f"Can {name} grow {short} {needs(asks)}?" if asks.needed < 1 else f"Can {name} more than double {short} every year?"
        if label_of(asks) == "depends":
            slower = f"to grow only {percent(asks.kept)} a year" if asks.kept > 0.005 else "to hold steady" if asks.kept > -0.005 else f"to fall no faster than {percent(-asks.kept)} a year"
            yield Question("growth", 61, f"Will {name} keep its high P/E?", f"If its P/E falls to {asks.final_pe:.0f}, like that of other large companies, today's price asks for profit per share to grow {percent(asks.needed)} a year. If it stays at its usual {asks.usual:.0f}, profit has {slower}. {track(asks)}", "Growth that earns it a higher P/E than others", "expects")
            return
        yield Question("growth", 82 if gap > 0.15 else 73 if gap > 0.08 else 61, title, f"By the sums below, that is what today's price asks for over five years{f', the less if its P/E stays at its usual {asks.usual:.0f}' if ' to ' in needs(asks) and asks.kept < asks.needed and asks.needed >= LITTLE else ''}. {track(asks)}", f"Growth in {thing} speeding up", "expects")
    if verdict and verdict[0] == "expensive" and not abs(change) >= 0.05:
        line = verdict[1]
        yield Question("pricier", 56, f"Is {name} worth more than its usual price?", f"Its {line.name} is {line.now:,.1f}, against a usual {line.usual:,.1f} over the past years. Paying more than usual only works out if the business is better than it was.", "Growth or margins above those of the past years", "ratios")
    low, middle, high = (facts.number(expected, f"next{part}") for part in ("EpsLow", "Eps", "EpsHigh"))
    if middle > 0 and facts.number(expected, "nextAnalysts") >= 5 and high - low > 0.6 * middle:
        yield Question("disagree", 54, f"Why do analysts disagree so much about {name}?", f"For the next fiscal year, the most careful one expects a {'loss' if low < 0 else 'profit'} of {exact(abs(low))} a share and the most hopeful one {exact(high)}. Their average of {exact(middle)} hides a wide range.", "The lowest and the highest forecast moving closer together", "estimates")


def unprofitable(asks):
    """Why the sums start from sales."""
    return "Analysts expect a loss for this fiscal year, although it reported a profit over the last 12 months." if asks.adjusted else "It makes little or no profit next to its price today."


def track(asks):
    """What profit or sales did and what analysts expect, in a sentence."""
    thing = "profit per share" if asks.measure == "eps" else "sales"
    past = f"{thing} {said(asks.past)} over the past years" if pd.notna(asks.past) else ""
    ahead = "" if pd.isna(asks.expected) else "to stay about the same" if abs(asks.expected) < 0.005 else f"to {'grow' if asks.expected > 0 else 'fall'} {percent(abs(asks.expected))} a year"
    if past and ahead:
        return f"Its {past}, and analysts expect {'it' if asks.measure == 'eps' else 'them'} {ahead} over the next two."
    return f"Its {past}." if past else f"Analysts expect its {thing} {ahead} over the next two years." if ahead else ""


def _business_questions(compared, periods, row, name, today):
    margin = next((line for line in compared if line.key == "operatingMargin" and pd.notna(line.usual)), None)
    if margin and margin.usual > 0:
        gap = margin.now - margin.usual
        if gap > max(0.04, 0.25 * margin.usual):
            yield Question("peak", 66, f"Can {name} keep its margin this high?", f"It keeps {percent(margin.now)} of its sales as operating profit, against a usual {percent(margin.usual)}. If that goes back to normal, profit falls even when sales don't.", "The operating margin holding for another year", "quarter")
        elif gap < -max(0.03, 0.2 * margin.usual) and margin.now > 0:
            yield Question("margin", 63, f"Will {home_stories.possessive(name)} margin come back?", f"It keeps {percent(margin.now)} of its sales as operating profit, against a usual {percent(margin.usual)}. A return to normal would lift profit by about {percent(margin.usual / margin.now - 1)} on the same sales.", "The operating margin rising from quarter to quarter", "quarter")
    ended, moved = brief.latest_quarter(periods, row["sector"])
    if ended is None or (today - ended).days > OLD_REPORT:
        return
    quarter = f"Sales in the quarter to {_month(ended)}"
    sales = next((line for line in moved if line.name == "Sales"), None)
    years = tables.pick(periods, YEAR) if len(periods) else periods
    before = tables.compound(years["revenue"], 3) if len(years) else np.nan
    if sales and pd.notna(sales.change):
        if sales.change < -0.02:
            yield Question("shrinking", 71 if sales.change < -0.08 else 65, f"Can {name} sell more again?", f"{quarter} were {percent(-sales.change)} lower than a year before{f'. Over three years they {said(before)}' if pd.notna(before) else ''}.", "Sales above the same quarter a year before", "quarter")
        elif before - sales.change > 0.08:
            yield Question("slowing", 64, f"Is {home_stories.possessive(name)} growth slowing down?", f"{quarter} rose {percent(sales.change)} on a year before. Over three years they grew {percent(before)} a year.", "Whether the next quarter grows faster or slower", "quarter")
        elif sales.change - before > 0.10 and sales.change > 0.03:
            yield Question("faster", 52, f"Will {home_stories.possessive(name)} faster growth last?", f"{quarter} rose {percent(sales.change)} on a year before. Over three years they {said(before)}.", "The next quarter growing as fast", "quarter")


    years = comparable(years)
    for count in (5, 3):
        fewer = 1 - years["shares"].iloc[-1] / years["shares"].iloc[-1 - count] if len(years) > count else np.nan
        whole, each = (tables.compound(years[column], count) if len(years) else np.nan for column in ("netIncome", "eps"))
        if fewer > 0.02 * count and each > 0.02 and each - whole > max(0.015, 0.25 * each):
            yield Question("buybacks", 55, f"Is {name} growing, or only buying back its shares?", f"Profit per share grew {percent(each)} a year over {count} years, but the whole company's profit {said(whole)}. The rest came from having {percent(fewer)} fewer shares.", "Net profit of the whole company growing too", "financials")
            break


def _calm(row, asks, compared, name):
    """For a stock where little stands out: what a buyer still has to believe."""
    if asks:
        thing, most = "profit" if asks.measure == "eps" else "sales", np.nanmax([asks.needed, asks.kept])
        if asks.level == "margin":
            yield Question("profitable", 59, f"Can {name} become as profitable as others?", f"{unprofitable(asks)} By the sums below, its price makes sense if it keeps {percent(asks.margin)} of its sales as profit, as large, profitable companies in its sector do. A low price often means that buyers doubt it. {track(asks)}".strip(), "Losses shrinking while sales hold up", "expects")
        elif most < LITTLE and asks.level in ("low", ""):
            held = f"has to grow only {percent(most)} a year" if most > 0.005 else "could stay where it is" if most > -0.005 else f"could shrink {percent(-most)} a year"
            yield Question("low_bar", 45, f"What do buyers fear about {name}?", f"By the sums below, its {thing} {held} for five years, and a buyer would still earn {percent(asks.wanted)} a year. A price that asks for so little often has a reason. {track(asks)}".strip(), f"Whether {thing} hold{'s' if asks.measure == 'eps' else ''} up", "expects")
        elif asks.level != "high":
            yield Question("steady", 40, f"Will {name} go on growing?", f"By the sums below, today's price asks for its {thing} to grow {needs(asks)} for five years{', which depends on the P/E it sells for then' if ' to ' in needs(asks) else ''}. {track(asks)}".strip(), f"Growth in {thing} staying above that", "expects")
    short = facts.number(row, "shortShare")
    if short >= 0.1:
        yield Question("short", 57, f"What do people betting against {name} see?", f"{percent(short)} of its tradable shares are borrowed and sold, mostly by people who expect the price to fall. That is a lot.", "Short interest falling, or the problem coming out", "key-numbers")


def one_quarter(periods):
    """A sentence for profit that came almost all in one quarter, as after the sale of a business, or nothing. Such a gain brings little cash from operations."""
    profits = tables.pick(periods, QUARTER)["netIncome"].tail(4) if len(periods) else pd.Series(dtype=float)
    if len(profits) < 4 or profits.isna().any() or not profits.sum() > 0 or not 0.6 * profits.sum() < profits.max():
        return ""
    return " Most of that profit came in a single quarter, which often means a one-off gain, such as from selling a business."


def turned_out(record):
    """What followed such warnings in earlier years, as a sentence to add."""
    if not record or record["with"] - record["without"] < 5:
        return ""
    return f" In earlier years, profit fell by more than a fifth within a year after {record['with']} of 100 such warnings, and after {record['without']} of 100 reports without one."


def past_warnings(row, history):
    """How each kind of warning turned out before at companies like this one, or nothing where they can't be compared."""
    alike = history and facts.number(row, "totalRevenue") >= 1e8 and row["sector"] != brief.fundamentals.FINANCIALS and facts.number(row, "trailingEps") > 0
    return history["warnings"] if alike else {}


def questions(row, periods, compared, expected, flags, asks, name, money, exact, today, history=None, counted=None):
    """The questions that matter most for this stock, at most MOST. flags holds its raised warnings, history how such warnings turned out before,
    and counted what happened to US companies whose cash ran low."""
    past = past_warnings(row, history)
    found = [
        Question(flag.flag, 90 if flag.severity == "high" else 68, FLAG_TITLES[flag.flag].format(name=name), flag.detail + (one_quarter(periods) if flag.flag == "cash_gap" else "") + turned_out(past.get(flag.flag)), FLAG_LOOKS[flag.flag], "flags")
        for flag in flags.itertuples() if flag.flag in FLAG_TITLES
    ]
    found += [*_money_questions(row, periods, name, money, today, counted), *_price_questions(row, periods, compared, expected, asks, name, today, exact), *_business_questions(compared, periods, row, name, today), *_calm(row, asks, compared, name)]
    found.sort(key=lambda one: -one.weight)
    out, taken = [], set()
    alike = {"negative_fcf": "cash", "profitable": "growth", "steady": "growth", "low_bar": "growth", "pricier": "forecast", "slowing": "sales", "shrinking": "sales", "faster": "sales", "both": "forecast", "trap": "forecast", "cut": "forecast", "ignored": "forecast", "good_news": "forecast", "margin": "margin", "peak": "margin"}
    for one in found:  # two about the same thing would waste a place
        subject = alike.get(one.key, one.key)
        if subject not in taken:
            taken.add(subject)
            out.append(one)
    return out[:MOST]
