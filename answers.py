"""Ready answers on a stock's page, worked out from its own filings and from what we counted over other companies. No Streamlit.

found() gives the answers that this stock's figures allow, and page() writes them as HTML: a question, the answer in a sentence and,
after a press, the proof. A figure that is missing or doubtful leaves its answer out. The counts come from answer_odds.py.

India gets the answers that need nothing but the company's own figures (found_in_india). The counts are of US-listed companies and say
nothing about Indian ones, and forecasts and the split of sales come from filings with the SEC. Yahoo has Indian cash flows for whole years
only, so the cash answer is about the last fiscal year and says so.
"""

import html
from typing import NamedTuple

import numpy as np
import pandas as pd

import answer_odds as odds
import countries
import home_stories
import sales_split
import statement_tables as tables
import stock_case as case
import stock_facts as facts
from statements import QUARTER, YEAR

LEAST = 2  # answers. With fewer, the page keeps its questions
NO_CASH_ANSWER = (case.brief.fundamentals.FINANCIALS, "Real Estate")  # their cash flows are their trade
YEARS = 10  # of share counts
SAME_CASH = (0.90, 1.10)  # cash in the reports against the quoted figure. Below it, the report has investments under a name of its own
STEP = (0.6, 1.9)  # how far the shares may move in a year. Beyond it lies a split, a listing or another company, and what came before can't be compared
SAME_COUNT = (0.7, 1.4)  # the reports' shares against all shares. Outside, the reports count only one class or each share stands for several
SAME_IN_INDIA = (0.95, 1.05)  # its reports have one class. Farther apart, a one-time gain has spoiled the count worked out from the profit per share
QUICK, CLEAR = 0.10, 0.03  # more shares within a year, and a change worth a word
SAME_SALES = (0.98, 1.02)  # the parts together against the sales on the page
MOST_FORECASTS = (4, 8)  # the fewest and the most years
MOST_LINES = 8  # in a list of parts
OLD_QUARTER = 200  # days since the quarter's last day. By then a newer report should be out
FLAT, OTHER_PACE = 0.005, 0.02  # sales that hardly move, and how far growth has to move to be called faster or slower
MOST_NEWS = 4
ROUTINE = ("Quarterly Report", "Annual Report", "Quarterly Results", "Investor Update", "Other News", "Shareholder Vote", "Change to Company Rules", "Change to Shareholder Rights")
TOPIC_NAMES = {"Leadership Change": "A Change Among Its Managers or Directors"}
MANY_BANKRUPT = 5  # in 100
OLD_YEAR = 440  # the same for a yearly report. The next one comes within two months of the year's end, and Yahoo needs some days
LEAST_EPS = 1.0  # rupees. Yahoo works Indian share counts out from a profit per share with two decimals, so below this they are too rough
NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


class Answer(NamedTuple):
    key: str
    question: str
    short: str  # the answer in a few words
    text: str  # and the rest of the sentence
    proof: str  # HTML
    source: str


def _money(value, country=countries.US):
    """$2.1 billion, for sentences."""
    if country is countries.INDIA:
        return countries.money(abs(value), country)
    size, word = next(((size, word) for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")) if round(abs(value) / size, 1) >= 1), (1, ""))
    amount = abs(value) / size
    return f"${amount:,.{0 if not word or word == 'million' and amount >= 9.95 else 1}f}{' ' + word if word else ''}"


def _brief(value, country=countries.US):
    """$2.1B, for figures that stand alone."""
    return _money(value, country).replace(" trillion", "T").replace(" billion", "B").replace(" million", "M")


def _day(day):
    return f"{pd.Timestamp(day):%B} {pd.Timestamp(day).day}, {pd.Timestamp(day).year}"


# ---------------------------------------------------------------- companies like this


class Alike(NamedTuple):
    group: str  # its size, how fast its sales grew, and whether it made a profit, see answer_odds.like_group
    growth: float
    companies: int
    total: int  # what the shares are out of: 100, or the companies where they are too few for that
    shares: dict  # how many had each of odds.FATES


def alike(row, periods, counted):
    """What became of the companies with its size, growth and profit or loss, or None."""
    years = tables.pick(periods, YEAR) if len(periods) else periods
    if row["sector"] in NO_CASH_ANSWER or len(years) <= odds.BACK or not case.same_money(row, periods):
        return None
    last, before = years.iloc[-1], years.iloc[-1 - odds.BACK]
    if abs((pd.Timestamp(last["periodEnd"]) - pd.Timestamp(before["periodEnd"])).days - 365.25 * odds.BACK) > 30:
        return None
    growth = odds.yearly_growth(last["revenue"], before["revenue"])
    group = odds.like_group(last["revenue"] * 1e6, growth, last["netIncome"])
    counts = counted["like"].get(group)
    if counts is None or counts["companies"] < odds.FEWEST:
        return None
    many = counts["companies"] >= odds.IN_100
    shares = dict(zip(odds.FATES, odds.in_100([counts[fate] for fate in odds.FATES]) if many else [counts[fate] for fate in odds.FATES]))
    return Alike(group, growth, counts["companies"], 100 if many else counts["companies"], shares)


def like_this(row, periods, name, counted):
    found = alike(row, periods, counted)
    if found is None:
        return None
    growth, total, shares, many = found.growth, found.total, found.shares, found.total == 100
    size, speed, made = found.group.split("-")
    better, worse = ("were making a profit five years later", "were still losing money") if made == "loss" else ("were selling more five years later", "were selling less")
    short = f"{shares['better']} in 100 {better}" if many else f"{shares['better']} of {total} {better}"
    if shares["bankrupt"] >= MANY_BANKRUPT * total / 100:
        short += f", and {shares['bankrupt']}{' in 100' if many else ''} went bankrupt"
    did = case.said(growth)
    text = f"{home_stories.possessive(name)} sales {did} over three years, {'at a loss' if made == 'loss' else 'but it made a profit' if growth < -0.005 else 'and it made a profit'}. We found {found.companies:,} US-listed companies in that spot."
    parts = [(shares[fate], look, words) for fate, look, words in zip(odds.FATES, odds.FATES, (better, worse, "were bought or merged", "went bankrupt", "stopped reporting, and their filings don't say why")) if shares[fate]]
    dots = "".join(f'<i class="{look}"></i>' * number for number, look, _ in parts)
    lines = "".join(f'<div><i class="{look}"></i><b>{number}</b><span>{words}</span></div>' for number, look, words in parts)
    first, final = odds.LIKE_YEARS
    source = (f"Companies with sales of {odds.SIZES[size][2]} and a {made}, whose sales {odds.SPEEDS[speed][2]} over three years, in their reports for {first} to {final}. Each counts once, and those that are gone count too. "
              f"Banks, insurers and real estate are left out. Some grew by buying others. This is what happened to them, not a forecast for {name}.")
    return Answer("like", "What Happened to Companies Like This?", f"{short}.", text, f'<div class="an-dots" aria-hidden="true">{dots}</div><div class="an-key">{lines}</div>', source)


# ---------------------------------------------------------------- how long the cash lasts


def _lasts(months):
    if months < 1:
        return "Less than a month"
    if months < 23.5:
        return f"About {_count(round(months))} month{'s' if round(months) > 1 else ''}"
    return f"About {_count(round(months / 12))} years" if months <= 126 else "More than ten years"


def _count(number):
    return NUMBERS[number] if number < len(NUMBERS) else str(number)


def _runways(size, own, counted):
    """How many companies with as much cash had clearly more shares a year later, as bars by how long the cash lasted."""
    rows = [(key, words, counted["cash"].get(f"{size}-{key}")) for key, words in (*((key, group[2]) for key, group in odds.RUNWAYS.items()), (odds.NO_BURN, "Cash wasn't running down"))]
    rows = [(key, words, found) for key, words, found in rows if found and found["companies"] >= odds.FEWEST]
    if own not in [key for key, _, _ in rows] or len(rows) < 2:
        return "", None
    most = max(found["more"] for _, _, found in rows)
    bars = "".join(f'<div{" class=me" if key == own else ""}><span>{words}</span><em style="width: {max(found["more"] / most, .01):.0%}"></em><span>{found["more"] * 100:.0f} in 100</span></div>' for key, words, found in rows)
    return bars, next(found for key, _, found in rows if key == own)


def cash_left(row, periods, name, counted, today):
    if row["sector"] in NO_CASH_ANSWER or not case.same_money(row, periods):
        return None
    last, (operating, free, dividends), cash = case._newest(periods), case.cash_flow(periods), facts.number(row, "totalCash")
    last = tables.pick(periods, YEAR).iloc[-1] if last is None and len(tables.pick(periods, YEAR)) else last
    if last is None or (today - pd.Timestamp(last["periodEnd"])).days > case.OLD_REPORT or pd.isna(free) or not cash >= 0:
        return None
    span, spent = f"the 12 months to {_day(last['periodEnd'])}", operating - free
    source = f"From its reports to the SEC, for {span}."
    reported = periods.dropna(subset=["cash"]).sort_values("periodEnd").tail(1)
    held = (reported["cash"].iloc[0] + np.nan_to_num(reported["shortInvestments"].iloc[0])) * 1e6 if len(reported) else 0
    if held > SAME_CASH[1] * cash:
        return None
    if held >= SAME_CASH[0] * cash:
        cash = held
    else:
        source += " Cash and short investments are the figure of Yahoo Finance, because the report names them in its own way."
    question = "How Long Will the Cash Last?"

    def numbers(*pairs):
        return '<div class="an-numbers">' + "".join(f"<div><b>{_brief(value)}</b>{words}</div>" for value, words in pairs) + "</div>"

    if free >= 0:
        given = (dividends if dividends > 0 else 0) + (last["buybacks"] * 1e6 if last["buybacks"] > 0 else 0)
        paid = "" if given <= 0 else f" Dividends and buybacks took {_money(given)}{' of it' if given <= free else ', which is more, so savings or loans paid for the rest'}."
        return Answer("cash", question, "It isn't running down.", f"The business brought in {_money(free)} more than it spent in {span}.{paid}",
                      numbers((operating, "came in from the business"), (spent, "went into buildings and equipment"), (free, "was left"), (cash, "in cash and short investments")), source)
    if operating >= 0:
        return Answer("cash", question, "The business earns cash, but spends more than that.", f"It brought in {_money(operating)} in {span} and put {_money(spent)} into buildings and equipment. The missing {_money(-free)} has to come from savings, loans or new shares.",
                      numbers((operating, "came in from the business"), (spent, "went into buildings and equipment"), (-free, "was missing"), (cash, "in cash and short investments")), source)
    if last["netIncome"] > 0:
        return Answer("cash", question, "It used up cash, although it made a profit.", f"In {span}, {_money(-free)} more went out than came in. That can happen when unsold goods and unpaid bills grow, or when the profit is only on paper. It has {_money(cash)}.",
                      numbers((-free, "used up"), (spent, "of it for buildings and equipment"), (last["netIncome"] * 1e6, "net profit"), (cash, "in cash and short investments")), source)
    group = odds.cash_group(cash, operating, spent, last["netIncome"])
    if group is None:  # its profit or loss isn't known
        return None
    months, (size, own) = odds.months_left(cash, operating, spent), group.split("-")
    bars, rate = _runways(size, own, counted)
    text = f"Of companies in that spot, {rate['more'] * 100:.0f} in 100 had at least 10% more shares a year later." if rate else f"It used up {_money(-free)} in {span}."
    proof = numbers((cash, "in cash and short investments"), (-free, "used up in the past 12 months"))
    if bars:
        first, final = odds.CASH_YEARS
        proof += f'<p class="an-lead">How many had at least 10% more shares a year later, by how long their cash lasted:</p><div class="an-bars">{bars}</div>'
        source += f" The bars are for US-listed companies with {odds.CASH_SIZES[size][2]} in cash, {first} to {final}. This is what happened to them, not a forecast for {name}."
    proof += "<p>Loans, new shares and spending since that report aren't in it.</p>"
    return Answer("cash", question, f"{_lasts(months)} at the pace of the past year.", text, proof, source)


# ---------------------------------------------------------------- the size of a share


def share_counts(row, periods):
    """[(end of the period, shares in millions, whether it is a quarter)], oldest first, as far back as they can be compared.
    Empty if the reports don't count all shares."""
    years, quarters = (_counted(tables.pick(periods, kind), row).dropna(subset=["shares"]) for kind in (YEAR, QUARTER))
    points = [(pd.Timestamp(end), float(count), False) for end, count in zip(years["periodEnd"], years["shares"]) if count > 0]
    if points and len(quarters) and (pd.Timestamp(quarters["periodEnd"].iloc[-1]) - points[-1][0]).days > 45 and quarters["shares"].iloc[-1] > 0:
        points.append((pd.Timestamp(quarters["periodEnd"].iloc[-1]), float(quarters["shares"].iloc[-1]), True))
    price, value = facts.number(row, "price"), facts.number(row, "marketCap")
    near = SAME_IN_INDIA if countries.of(row.name) is countries.INDIA else SAME_COUNT
    if not points or not price > 0 or not value > 0 or not near[0] <= value / price / (points[-1][1] * 1e6) <= near[1]:
        return []
    listed = pd.to_datetime(row.get("listedSince"), errors="coerce")
    kept = [points[-1]]
    for point in reversed(points[:-1]):
        gap = (kept[0][0] - point[0]).days
        early = pd.notna(listed) and point[0] - pd.Timedelta(days=360) < listed
        if gap > 380 or not kept[0][2] and gap < 350 or not STEP[0] <= kept[0][1] / point[1] <= STEP[1] or early:
            break
        kept.insert(0, point)
    return kept[-YEARS - 1:]


def _counted(some, row):
    """The periods whose share count is exact enough."""
    return some[some["eps"].abs() >= LEAST_EPS] if countries.of(row.name) is countries.INDIA else some


def _past_year(points, periods, row):
    """How the number of shares moved over the past year: the newest quarter against the same one a year before."""
    end, now, is_quarter = points[-1]
    if not is_quarter:
        return now / points[-2][1] - 1 if len(points) > 1 else np.nan
    quarters = _counted(tables.pick(periods, QUARTER), row).dropna(subset=["shares"])
    ago = quarters[(end - pd.to_datetime(quarters["periodEnd"])).dt.days.between(350, 380)]
    if countries.of(row.name) is countries.INDIA and len(ago):  # it has to fit the years around it
        around = [count for _, count, _ in points[-3:]]
        ago = ago[ago["shares"].between(min(around) * SAME_IN_INDIA[0], max(around) * SAME_IN_INDIA[1])]
    change = now / ago["shares"].iloc[-1] - 1 if len(ago) and ago["shares"].iloc[-1] > 0 else np.nan
    return change if STEP[0] <= change + 1 <= STEP[1] else np.nan


def _moved(change):
    return "hardly changed" if abs(change) < 0.01 else f"{'rose' if change > 0 else 'fell'} {case.percent(abs(change))}"


def share_size(row, periods, name):
    points = share_counts(row, periods)
    if len(points) < 3:
        return None
    (start, first, _), (end, now, is_quarter) = points[0], points[-1]
    span, change, past = round((end - start).days / 365.25), now / first - 1, _past_year(points, periods, row)
    if pd.isna(past) or span < 2:
        return None
    if change > CLEAR:
        short = "Yes, quickly." if past >= QUICK else "Yes, but not in the past year." if past < 0.01 else "Yes, slowly." if change < 0.02 * span else "Yes."
    elif change < -CLEAR:
        short = "No, it grew." if past < 0.01 else "It grew, but not in the past year."
    else:
        short = "Yes, in the past year." if past > CLEAR else "No, it grew in the past year." if past < -CLEAR else "Hardly."
    slice_now = first / now
    against = f"{now / first:.1f} times as many" if change >= 1 else f"{case.percent(abs(change))} {'more' if change > 0 else 'fewer'}"
    text = f"A 1% slice from {_count(span)} years ago would be about {slice_now:.2f}% today, because there are {against} shares. Over the past year their number {_moved(past)}."
    if abs(change) < 0.005:
        text = f"There are about as many shares as {_count(span)} years ago. Over the past year their number {_moved(past)}."
    most = max(count for _, count, _ in points)
    unit = (1000, "billions", 2) if most >= 9950 else (1, "millions", 0 if most >= 99.5 else 1)
    bars = "".join(
        f'<div{" class=ends" if at in (0, len(points) - 1) else " class=odd" if at % 2 else ""}><b>{count / unit[0]:,.{unit[2]}f}</b><em style="height: {count / most * 110:.0f}px"></em>{day:%b} ’{day:%y}</div>'
        for at, (day, count, _) in enumerate(points))
    proof = f'<div class="an-years">{bars}</div>'
    latest = case._newest(periods)
    amounts = [(latest[column] * 1e6, words) for column, words in (("buybacks", "spent {} on buying back shares"), ("stockPay", "paid its staff {} in shares")) if latest is not None and latest[column] > 0] if case.same_money(row, periods) else []
    if amounts:
        proof += f"<p>Over the past 12 months it {' and '.join(words.format(_money(value)) for value, words in amounts)}.</p>"
    if change > CLEAR or past > CLEAR:
        proof += "<p>A company that sells new shares, or pays for another company with them, gets something in return. So a smaller slice isn't always a loss.</p>"
    source = f"Shares in {unit[1]}, the average over each year that ends in the month shown{', and over the newest quarter' if is_quarter else ''}, from its reports {'through Yahoo Finance' if countries.of(row.name) is countries.INDIA else 'to the SEC'}. Splits{' and bonus shares' if countries.of(row.name) is countries.INDIA else ''} are taken out. While a company makes a profit, shares promised to its staff count too."
    return Answer("shares", "Is My Share Getting Smaller?", short, text, proof, source)


# ---------------------------------------------------------------- what changed since the last report


def _of_quarters(periods, sector):
    """(the newest quarter, the one before), each with its figures and how they moved against the same quarter a year before, or None."""
    quarters = tables.pick(periods, QUARTER)
    if len(quarters) < 6:
        return None
    ends = pd.to_datetime(quarters["periodEnd"])
    measured = case.brief.fundamentals._by_period(quarters, sector == case.brief.fundamentals.FINANCIALS)
    out = []
    for at in (-1, -2):
        end = ends.iloc[at]
        ago = case.brief._before(ends, end, case.brief.NEAR_YEAR)
        if ago.empty:
            return None
        now, then = measured.iloc[at], measured.loc[ago.index[-1]]
        out.append({"end": end, "sales": now["revenue"], "grew": facts.growth(now["revenue"], then["revenue"]), "margin": now["operatingMargin"], "margin_ago": then["operatingMargin"],
                    "profit": now["netIncome"], "buybacks": quarters["buybacks"].iloc[at] * 1e6, "shares": quarters["shares"].iloc[at]})
    gap = (out[0]["end"] - out[1]["end"]).days
    return out if case.brief.NEAR_QUARTER[0] <= gap <= case.brief.NEAR_QUARTER[1] else None


def _pace(now, before):
    """What happened to the growth of sales, in a few words. Both are against the same quarter a year before."""
    other = max(OTHER_PACE, abs(before) / 10)  # 103% after 106% is about the same
    if abs(now) < FLAT:
        return "Sales stopped growing." if before >= FLAT + OTHER_PACE else "Sales stopped shrinking." if before <= -FLAT - OTHER_PACE else "Sales hardly changed."
    if now > 0:
        return "Sales are growing again." if before <= -FLAT else "Sales grew faster." if now - before >= other else "Sales grew more slowly." if before - now >= other else "Sales grew at about the same pace."
    return "Sales began to shrink." if before >= FLAT else "Sales shrank faster." if before - now >= other else "Sales shrank more slowly." if now - before >= other else "Sales shrank at about the same pace."


def _grown(change):
    return f"{'up' if change > 0 else 'down'} {case.percent(abs(change))}" if abs(change) >= .0005 else "the same"


def told_since(filings, reports, before):
    """What the company told the SEC after its last report but one, without the routine: [(day, topic, address)], grave ones first.

    before is the last day of the quarter that report was about."""
    if filings is None or reports is None or not len(filings) or not len(reports):
        return []
    then = reports[reports["kind"].isin(["annual", "quarterly"])].dropna(subset=["period"])
    then = then[(pd.to_datetime(then["period"]) - before).abs() <= pd.Timedelta(days=10)]
    if then.empty:
        return []
    news = filings[(filings["filed"].astype(str) > str(then["filed"].min())) & ~filings["topic"].isin(ROUTINE)].sort_values("filed", ascending=False, kind="stable")
    news = pd.concat([news[news["serious"].astype(bool)], news[~news["serious"].astype(bool)]]).drop_duplicates("topic").head(MOST_NEWS)
    return [(one.filed, one.topic, one.url) for one in news.itertuples()]


def what_changed(row, periods, today, filings=None, reports=None):
    two = _of_quarters(periods, row["sector"])
    if not two or not case.same_money(row, periods):
        return None
    now, before = two
    country = countries.of(row.name)
    if (today - now["end"]).days > OLD_QUARTER or any(pd.isna(one["grew"]) or abs(one["grew"]) > case.brief.FARTHEST for one in two):
        return None
    text = f"In the quarter to {_day(now['end'])} they were {_grown(now['grew'])}{" as" if abs(now["grew"]) < .0005 else " on"} a year before. In the quarter before it, they were {_grown(before['grew'])}."

    def rate(value):
        return f"{value:+.1%}"

    lines = [("Sales", *(_brief(one["sales"], country) for one in two)), ("Sales on a Year Before", *(rate(one["grew"]) for one in two))]
    if all(pd.notna(one["margin"]) and pd.notna(one["margin_ago"]) and abs(one["margin"]) <= 1 and abs(one["margin_ago"]) <= 1 for one in two):
        lines += [("Operating Margin", *(f"{one['margin']:.1%}" for one in two)), ("Operating Margin a Year Before", *(f"{one['margin_ago']:.1%}" for one in two))]
    if all(pd.notna(one["profit"]) for one in two):
        lines.append(("Net Profit", *(f"{'-' if one['profit'] < 0 else ''}{_brief(one['profit'], country)}" for one in two)))
    if all(pd.notna(one["buybacks"]) for one in two) and any(one["buybacks"] > 0 for one in two):
        lines.append(("Buying Back Its Shares", *(_brief(one["buybacks"], country) if one["buybacks"] else "none" for one in two)))
    debt = next((one for one in case.brief.latest_quarter(periods, row["sector"])[1] if one.name == "Debt" and one.ago == "a quarter ago"), None)
    if debt:
        lines.append(("Debt", *(_brief(one, country) if one else "none" for one in (debt.now, debt.before))))
    body = "".join(f"<tr><td>{label}</td><td>{new}</td><td>{old}</td></tr>" for label, new, old in lines)
    table = f'<table class="an-word"><thead><tr><th>Quarter to</th><th>{now["end"]:%b %Y}</th><th>{before["end"]:%b %Y}</th></tr></thead><tbody>{body}</tbody></table>'
    news = told_since(filings, reports, before["end"])
    if news:
        table += f"<p>Since its report for the quarter to {_day(before['end'])}, it also told the SEC about:</p><ul class=\"an-told\">" + "".join(
            f'<li><a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(TOPIC_NAMES.get(topic, topic))}</a> {_day(day)}</li>' for day, topic, url in news) + "</ul>"
    source = f"From its {'results through Yahoo Finance' if country is countries.INDIA else 'reports to the SEC'} for the quarters to {_day(now['end'])} and {_day(before['end'])}. Many businesses have strong and weak seasons, so growth compares each quarter with the same one a year before. Buying other companies adds to sales."
    if reports is not None and (pd.to_datetime(reports.loc[reports["kind"].isin(["annual", "quarterly"]), "period"]) > now["end"] + pd.Timedelta(days=45)).any():
        source += " A newer report is out, and its figures aren't here yet."
    return Answer("changed", "What Changed Since the Last Report?", _pace(now["grew"], before["grew"]), text, table, source)


# ---------------------------------------------------------------- together


# ---------------------------------------------------------------- where the money comes from


def _split(parts, axis):
    table = parts[parts["axis"].eq(axis)]
    return table if len(table) >= 2 and sales_split.readable(table["name"]) else None


def _rows(table):
    """One line for each part: the largest first, what is left over last, and small ones together."""
    table = table.assign(said=table["name"].map(sales_split.said))
    table = table.assign(last=table["said"].str.contains(sales_split.LEFTOVER)).sort_values(["last", "value"], ascending=[True, False], ignore_index=True)
    if len(table) > MOST_LINES:
        rest = table.iloc[MOST_LINES - 1:]
        table = pd.concat([table.iloc[:MOST_LINES - 1], pd.DataFrame([{"said": f"{len(rest)} Smaller Ones", "value": rest["value"].sum(), "share": rest["share"].sum(), "before": rest["before"].sum(min_count=len(rest)), "last": True}])], ignore_index=True)
    return table


def _the(place):
    return f"the {place}" if place.startswith(("United ", "Netherlands", "Philippines", "US ")) or place == "US" else place


def _share(share):
    return f"{share:.0%}" if share >= .01 else f"{max(share, .001):.1%}"


def _part_bars(rows, title):
    longest = rows["share"].max()
    lines = []
    for one in rows.itertuples():
        change = one.value / one.before - 1 if one.before > 0 else np.nan
        moved = "" if not np.isfinite(change) or change > 9.995 else "no change" if abs(change) < .005 else f"{'up' if change > 0 else 'down'} {abs(change):.0%}"
        lines.append(f'<div><span>{html.escape(one.said)}</span><em style="width:{max(one.share / longest, .01):.1%}"></em><b>{_share(one.share)}</b><small>{moved}</small></div>')
    return f'<p class="an-lead">{title}</p><div class="an-bars an-parts">{"".join(lines)}</div>'


def sold(row, periods, parts):
    """(the last day of the year, what it sells, where), each list as _rows() gives it or None, or None if neither is known. parts holds the rows of data/sales_parts.csv for this stock."""
    years = tables.pick(periods, YEAR) if len(periods) else periods
    if parts is None or not len(parts) or not len(years) or not case.same_money(row, periods):
        return None
    end = pd.Timestamp(str(int(parts["end"].iloc[0])))
    own = years.tail(2)  # the SEC's files come out some months after a report, so the parts can be those of the year before
    own = own[(pd.to_datetime(own["periodEnd"]) - end).dt.days.abs() <= 10]
    if own.empty:
        return None
    last = own.iloc[-1]
    totals = parts.groupby("axis")["value"].sum() / (last["revenue"] * 1e6)
    parts = parts[parts["axis"].map(totals).between(*SAME_SALES)]
    products, businesses, places = (_split(parts, axis) for axis in ("products", "businesses", "places"))
    if products is None or set(products["name"]) <= sales_split.GENERAL:
        products = businesses if businesses is not None else products
    if products is not None and sales_split.only_places(products["name"]):
        products, places = None, places if places is not None else products
    if products is None and places is None:
        return None
    return pd.Timestamp(last["periodEnd"]), None if products is None else _rows(products), None if places is None else _rows(places)


def money_from(row, periods, name, parts):
    found = sold(row, periods, parts)
    if found is None:
        return None
    (end, products, places), lists, says = found, [], []
    if products is not None:
        rows = products
        lists.append(_part_bars(rows, "By what it sells:"))
        says.append(rows.iloc[0])
    if places is not None:
        rows = places
        lists.append(_part_bars(rows, "By place:"))
        says.append(rows.iloc[0])
    short = f"{says[0].said}, {_share(says[0].share)} of sales."
    text = []
    if products is not None:
        second = products.iloc[1]
        text += [f"Next comes {second.said} with {_share(second.share)}."] if not second["last"] else []
        text += [f"The largest place is {_the(says[1].said)} with {_share(says[1].share)}."] if places is not None else []
    source = f"From its yearly report to the SEC, for the year to {_day(end)}. The change is against the year before. The names are the ones {name} uses in the report's data, and each list adds up to all of its sales."
    return Answer("money", "Where Does the Money Come From?", f"Mostly {short}" if says[0].share > .5 else f"The largest part is {short}", " ".join(text), "".join(lists), source)


# ---------------------------------------------------------------- did they keep their word


def _kept(one):
    """What came of a forecast: 1 above it, 0 within, -1 below. A single number counts as met within a hundredth."""
    room = .01 if one.high == one.low else .001
    return 1 if one.result > one.high * (1 + room) else -1 if one.result < one.low * (1 - room) else 0


def _exact(value):
    """$1.18B, as the ends of a forecast can lie close together."""
    return f"${value / 1e9:.2f}B" if value >= 1e9 else f"${value / 1e6:.0f}M"


def _said(value):
    """$41.4B for a round forecast, so that both ends fit on one line of a phone."""
    return _exact(value).replace("0B", "B").replace(".0B", "B") if value >= 1e9 else _exact(value)


def kept_word(row, name, forecasts, today):
    """forecasts holds the rows of data/kept_word.csv for this stock: the sales forecast given at the start of each year and what came of it."""
    if forecasts is None or len(forecasts) < MOST_FORECASTS[0] or (today - pd.Timestamp(forecasts["end"].max())).days > 550:
        return None
    years = forecasts.sort_values("end").tail(MOST_FORECASTS[1])
    ends = [_kept(one) for one in years.itertuples()]
    met, count = sum(end >= 0 for end in ends), len(ends)
    off = years["result"] / years[["low", "high"]].mean(axis=1) - 1
    usual = off.median()
    short = f"In {_count(met) if met else 'none'} of {_count(count)} years."
    about = "about on" if abs(usual) < .005 else f"{abs(usual):.1%} {'above' if usual > 0 else 'below'}"
    text = f"That is how often sales reached the forecast that {name} gave at the start of the year. In the middle year they ended {about} the middle of the forecast."
    words = {1: "above", 0: "within", -1: "below"}
    lines = []
    for one, end in zip(reversed(list(years.itertuples())), reversed(ends)):
        said = _said(one.low) if one.low == one.high else f"{_said(one.low)} to {_said(one.high)}"
        lines.append(f'<tr><td>{pd.Timestamp(one.end):%b %Y}</td><td><a href="{html.escape(one.link)}" target="_blank" rel="noopener">{said}</a></td><td>{_exact(one.result)}</td><td class="{"below" if end < 0 else "met"}">{words[end]}</td></tr>')
    table = f'<table class="an-word"><thead><tr><th>Year to</th><th>Forecast</th><th>Sales</th><th>Result</th></tr></thead><tbody>{"".join(lines)}</tbody></table>'
    left = "" if _one_after_another(years["end"]) else " Years without a forecast that we could read are left out."
    source = f"The forecast of yearly sales in {home_stories.possessive(name)} own announcement at the start of each year, and the sales it then reported to the SEC. Press a forecast to see its filing. Buying other companies adds to sales, and selling parts of the business lowers them.{left} The past doesn't tell whether the next forecast will be met."
    return Answer("word", "Did They Keep Their Word?", short, text, table, source)


def _one_after_another(ends):
    return pd.to_datetime(ends).diff().dt.days.dropna().lt(400).all()


def found(row, periods, name, counted, today, parts=None, forecasts=None, filings=None, reports=None):
    """The answers for one US stock, or none where fewer than LEAST of the first three can be given."""
    if not counted or not len(periods):
        return []
    answers = [one for one in (like_this(row, periods, name, counted), cash_left(row, periods, name, counted, today), share_size(row, periods, name)) if one]
    if len(answers) < LEAST:
        return []
    *before, shares = answers if answers[-1].key == "shares" else (*answers, None)
    return [one for one in (kept_word(row, name, forecasts, today), *before, what_changed(row, periods, today, filings, reports), shares, money_from(row, periods, name, parts)) if one]


def cash_left_in_india(row, periods):
    """What the last fiscal year did to the cash. Indian companies report interest among their loans, not in the cash from the business, so it is looked at apart."""
    years = tables.pick(periods, YEAR)
    if row["sector"] in NO_CASH_ANSWER or not len(years):
        return None
    last, (operating, free, dividends) = years.iloc[-1], case.cash_flow(years)
    if pd.isna(free) or pd.isna(last["operatingCash"]):
        return None
    reported = periods.dropna(subset=["cash"]).sort_values("periodEnd").tail(1)
    cash = (reported["cash"].iloc[0] + np.nan_to_num(reported["shortInvestments"].iloc[0])) * 1e6 if len(reported) else np.nan
    if not cash >= 0:
        return None
    money, brief = (lambda value: _money(value, countries.INDIA)), (lambda value: _brief(value, countries.INDIA))
    span, spent, interest = f"the year to {_day(last['periodEnd'])}", operating - free, np.nan_to_num(last["interest"]) * 1e6
    held = (cash, f"in cash and short investments on {_day(reported['periodEnd'].iloc[0])}")
    source = f"From its yearly report through Yahoo Finance, for {span}. Indian companies publish their cash flows for whole years, so the months since then aren't in it."
    if 0 < interest and not 0 <= free < interest:  # there the answer itself says so
        source += f" Interest on its loans cost {money(interest)} and isn't part of what the business brought in."
    question = "How Long Will the Cash Last?"

    def answer(short, text, *pairs):
        proof = '<div class="an-numbers">' + "".join(f"<div><b>{brief(value)}</b>{words}</div>" for value, words in (*pairs, held)) + "</div>"
        return Answer("cash", question, short, text, proof, source)

    flows = ((operating, "came in from the business"), (spent, "went into buildings and equipment"))
    if free >= 0 and interest > free:
        return answer("The business earns cash, but less than its interest.", f"It brought in {money(free)} more than it spent in {span}, and interest on its loans cost {money(interest)}. The rest has to come from savings, new loans or new shares.", *flows, (interest, "was the cost of interest"))
    if free >= 0:
        bought = np.nan_to_num(last["buybacks"]) * 1e6
        given = np.nan_to_num(dividends) + bought
        named = "Dividends and buybacks" if bought > 0 and dividends > 0 else "Buybacks" if bought > 0 else "Dividends"
        paid = f" {named} took {money(given)}{' of it' if given <= free else ', which is more, so savings or loans paid for the rest'}." if given > 0 else ""
        return answer("It isn't running down.", f"The business brought in {money(free)} more than it spent in {span}.{paid}", *flows, (free, "was left"))
    if operating >= 0:
        return answer("The business earns cash, but spends more than that.", f"It brought in {money(operating)} in {span} and put {money(spent)} into buildings and equipment. The missing {money(-free)} has to come from savings, loans or new shares.", *flows, (-free, "was missing"))
    if last["netIncome"] > 0:
        return answer("It used up cash, although it made a profit.", f"In {span}, {money(-free)} more went out than came in. That can happen when unsold goods and unpaid bills grow, or when the profit is only on paper. It has {money(cash)}.",
                      (-free, "used up"), (spent, "of it for buildings and equipment"), (last["netIncome"] * 1e6, "net profit"))
    if not last["netIncome"] <= 0:
        return None
    one = answer(f"{_lasts(odds.months_left(cash, operating, spent))} at the pace of its last yearly report.", f"It used up {money(-free)} in {span} and has {money(cash)}.", (-free, "used up in that year"))
    return one._replace(proof=one.proof + "<p>Loans, new shares and spending since that report aren't in it.</p>")


def found_in_india(row, periods, name, today):
    """The answers for one Indian stock, or none where fewer than LEAST can be given."""
    years = tables.pick(periods, YEAR) if len(periods) else periods
    if not len(years) or (today - pd.Timestamp(years["periodEnd"].iloc[-1])).days > OLD_YEAR:
        return []
    answers = [one for one in (cash_left_in_india(row, periods), what_changed(row, periods, today), share_size(row, periods, name)) if one]
    return answers if len(answers) >= LEAST else []


def first(answers):
    """The one that matters most, for the top of a phone's first screen: cash that runs out, then a share that shrinks quickly."""
    urgent = [one for one in answers if one.key == "cash" and _is_urgent(one)] + [one for one in answers if _is_urgent(one)]
    return (urgent or answers)[0]


def urgent(answers):
    """The first one that can't wait, or None. Everybody may see it."""
    return next((one for one in [first(answers)] if _is_urgent(one)), None) if answers else None


def _is_urgent(one):
    return one.key == "cash" and "at the pace" in one.short and "year" not in one.short.split(" at ")[0] or one.short == "Yes, quickly."


OPEN = {"changed", "money"}  # the plain facts of its reports, with what it told the SEC since. Everybody may open their proof


def open_to_all(answers):
    """Those whose proof a visitor without an account sees too: the plain facts or else the most important one, and any that can't wait."""
    top = first(answers)
    return [one for one in answers if one.key in OPEN or one is top and _is_urgent(top)] or [top]


ASK = '<p class="an-ask">The figures behind this answer are part of a free account. <a href="/account" target="_self">See Them</a></p>'


def page(answers, open_proofs=None):
    """Everybody reads every answer and where it comes from. open_proofs has those whose figures everybody may see too, or None for all."""
    write = html.escape

    def one_of(one):
        proof = one.proof if open_proofs is None or one in open_proofs else ASK
        return (f'<details><summary><h3>{write(one.question)}</h3><p><b>{write(one.short)}</b> <span>{write(one.text)}</span></p><i aria-hidden="true"></i></summary>'
                f'<div class="an-proof">{proof}<p class="an-source">{write(one.source)}</p></div></details>')

    return '<div class="an">' + "".join(one_of(one) for one in answers) + "</div>"


def style(c):
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    return f"""<style>
    .an {{color: {c["ink"]}; font-size: var(--text); line-height: 24px;}}
    .an :is(p, h3) {{margin: 0; padding: 0; font-size: var(--text); line-height: 24px;}}
    .an details {{border-top: 1px solid {c["rule"]};}} .an details:first-child {{border-top: 0;}}
    .an summary {{display: grid; grid-template-columns: 15.5rem minmax(0, 1fr) 20px; gap: 4px 28px; align-items: start; padding: 15px 0; list-style: none; cursor: pointer;}}
    .an-ask a {{font-weight: 500; color: {c["accent"]}; text-underline-offset: 3px;}}
    .an summary::-webkit-details-marker {{display: none;}} .an summary:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
    .an h3 {{font-weight: 500; color: {c["muted"]};}} .an summary p {{color: {c["ink"]};}} .an summary p b {{font-weight: 600;}}
    .an summary > i {{width: 9px; height: 9px; margin: 6px 4px 0; border-right: 2px solid {c["soft"]}; border-bottom: 2px solid {c["soft"]}; transform: rotate(45deg);}}
    .an details[open] summary > i {{margin-top: 11px; transform: rotate(-135deg);}} .an summary:hover h3 {{color: {c["ink"]};}}
    .an-proof {{margin: 0 0 20px 17.25rem; color: {c["muted"]};}} .an-proof p {{margin-top: 12px;}} .an-proof .an-lead {{color: {c["ink"]};}}
    .an-proof .an-source {{max-width: 760px; font-size: var(--small); line-height: 19px;}}
    .an-dots {{display: grid; grid-template-columns: repeat(25, 1fr); gap: 4px; max-width: 480px; margin: 2px 0 12px;}}
    .an :is(.an-dots, .an-key) i {{aspect-ratio: 1; border-radius: 50%; background: {c["rule"]};}}
    .an :is(.an-dots, .an-key) i.better {{background: {c["up"]};}} .an :is(.an-dots, .an-key) i.worse {{background: {c["faded"]};}}
    .an :is(.an-dots, .an-key) i.bought {{background: {c["soft"]};}} .an :is(.an-dots, .an-key) i.bankrupt {{background: {down};}}
    .an :is(.an-dots, .an-key) i.unclear {{background: none; box-shadow: inset 0 0 0 2px {c["faded"]};}}
    .an-key {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 24px; max-width: 640px; color: {c["ink"]};}}
    .an-key div {{display: flex; gap: 9px; align-items: baseline;}} .an-key i {{flex: none; width: 11px;}}
    .an-key b {{min-width: 1.3rem; font-weight: 600; font-variant-numeric: tabular-nums; text-align: right;}}
    .an-numbers {{display: flex; flex-wrap: wrap; gap: 12px 40px;}} .an-numbers div {{max-width: 13rem;}}
    .an-numbers b {{display: block; font-size: var(--number); font-weight: 700; line-height: 32px; letter-spacing: -.02em; color: {c["ink"]};}}
    .an-bars {{display: grid; gap: 7px; max-width: 620px; margin-top: 8px; color: {c["ink"]};}}
    .an-bars div {{display: grid; grid-template-columns: 14.5rem minmax(0, 1fr) 5.6rem; gap: 2px 12px; align-items: center;}}
    .an-bars em {{display: block; height: 12px; border-radius: 3px; background: {c["faded"]};}} .an-bars .me {{font-weight: 600;}} .an-bars .me em {{background: {c["mark"]};}}
    .an-years {{display: flex; align-items: flex-end; gap: 8px; max-width: 680px;}}
    .an-years div {{flex: 1; max-width: 84px; min-width: 0; font-size: var(--small); line-height: 18px; text-align: center; white-space: nowrap;}}
    .an-years em {{display: block; margin: 3px 0 4px; border-radius: 4px 4px 0 0; background: {c["faded"]};}} .an-years .ends em {{background: {c["mark"]};}}
    .an-years b {{font-weight: 500; color: {c["ink"]}; font-variant-numeric: tabular-nums;}}
    .an-proof .an-lead:first-child {{margin-top: 0;}} .an-parts {{margin-bottom: 18px;}} .an-parts div {{grid-template-columns: 14.5rem minmax(0, 1fr) 4.2rem 5rem;}} .an-parts b {{font-weight: 600; font-variant-numeric: tabular-nums;}}
    .an-word {{border-collapse: collapse; color: {c["ink"]}; font-variant-numeric: tabular-nums;}} .an-word :is(th, td) {{padding: 6px 28px 6px 0; border: 0; border-bottom: 1px solid {c["rule"]}; text-align: left; font-weight: 400; background: none;}}
    .an-word th {{font-size: var(--small); color: {c["muted"]};}} .an-word a {{color: inherit; text-decoration: underline; text-underline-offset: 3px;}} .an-word .below {{color: {down};}} .an-word .met {{color: {c["up"]};}}
    .an-told {{margin: 6px 0 0; padding-left: 18px; color: {c["ink"]};}} .an-told a {{color: inherit; text-decoration: underline; text-underline-offset: 3px;}}
    .an-parts em {{background: {c["mark"]};}} .an-parts small {{font-size: var(--small); color: {c["muted"]};}}
    @media (max-width: 640px) {{
      .an summary {{grid-template-columns: minmax(0, 1fr) 20px; gap: 2px 10px; padding: 13px 0;}} .an summary p {{grid-column: 1; grid-row: 2;}} .an summary > i {{grid-column: 2; grid-row: 1;}}
      /* The answer in a few words is enough until a press opens it */
      .an details:not([open]) > summary p > span {{display: none;}}
      .an-proof {{margin: 0 0 18px;}} .an-key {{grid-template-columns: minmax(0, 1fr);}} .an-years {{gap: 6px;}} .an-years .odd {{display: none;}}
      .an-bars div {{grid-template-columns: minmax(0, 1fr) 5.2rem;}} .an-bars div > span:first-child {{grid-column: 1 / -1;}} .an-numbers {{display: grid; grid-template-columns: 1fr 1fr; gap: 12px 18px;}}
      .an-word {{width: 100%;}} .an-word :is(th, td) {{padding-right: 10px;}} .an-word :is(th, td):last-child {{padding-right: 0;}}
      .an-parts div {{grid-template-columns: minmax(0, 1fr) 3.9rem 4.4rem;}}
    }}
    </style>"""
