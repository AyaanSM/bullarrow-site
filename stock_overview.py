"""The first tab of a stock's page: the plain answers in large numbers and short bars, each with a link to the tab that has all of it.

Nothing here is worked out a second time. Every figure comes from what the other tabs show, so that the two can't differ, and a part
whose figures are missing is left out. company_page.py collects them. The functions give HTML and know nothing of Streamlit.
"""

import html
import re

import numpy as np
import pandas as pd

import answers
import debt_due_view
import sales_over_time_view
import statement_sheets as filed_sheets
import statement_tables as tables
import stock_brief as brief
import stock_case as case
import stock_facts as facts
import wording
from financials_view import REPORT, month
from financials_view import written as filed_figure
from statements import LATEST, YEAR

TABS = {  # the address of each tab and its name
    "overview": "Overview", "key-numbers": "Key Numbers", "financials": "Financials", "valuation": "Valuation", "business": "Business",
    "peers": "Peers", "owners": "Owners", "risks": "Risks", "reports": "Reports",
}
# Parts of the page before January 2027 that links from elsewhere still name
MOVED = {"quick-answer": "overview", "the-price": "valuation", "the-business": "business", "the-financials": "financials", "the-people": "owners", "the-news": "reports", "debt": "financials"}
MOST_SOLD, LEAST_REST = 5, 0.02  # parts of its sales, and how much the others must be to get a line
MOST_TILES = 8
SWINGS = (0.8, 1.25)  # the beta of a stock that moves about as much as the market
BELOW_BEST = 0.95  # sales further below their best year than this say so
ROWS = (  # of the table with six years: (statement, name, whether it is a main figure, the smaller lines below it)
    (filed_sheets.INCOME, "Revenue", True, ("Growth",)), (filed_sheets.INCOME, "Gross Profit", False, ("Margin",)), (filed_sheets.INCOME, "Net Interest Income", False, ()),
    (filed_sheets.INCOME, "Fees and Other Income", False, ()), (filed_sheets.INCOME, "Expenses and Bad Loans", False, ()), (filed_sheets.INCOME, "Operating Income", True, ("Margin",)),
    (filed_sheets.INCOME, "Net Income", True, ("Margin",)), (filed_sheets.INCOME, "Diluted EPS", True, ()), (filed_sheets.CASH, "Free Cash Flow", True, ()),
    (filed_sheets.CASH, "Dividends Paid", False, ()), (filed_sheets.CASH, "Share Buybacks", False, ()), (filed_sheets.BALANCE, "Cash and Equivalents", False, ()),
    (filed_sheets.BALANCE, "Total Debt", False, ()), (filed_sheets.BALANCE, "Shareholders' Equity", False, ()),
)
YEARS = 6
FEWEST = 3  # years of a company whose long record is short


def _write(text):
    return html.escape(str(text))


def go(tab, words):
    return f'<a class="ov-go" href="#{tab}" target="_self">{words}<span aria-hidden="true">→</span></a>'


def card(key, title, body, foot=""):
    return f'<section class="ov-card ov-{key}"><h2>{title}</h2>{body}{foot}</section>' if body else ""


def page(*cards):
    """The parts of the first tab below the chart."""
    return f'<div class="ov">{"".join(cards)}</div>'


def pair(*cards):
    """Two cards side by side on a computer. One alone takes the whole width."""
    cards = [one for one in cards if one]
    return f'<div class="ov-pair" data-n="{len(cards)}">{"".join(cards)}</div>' if cards else ""


def _last(periods):
    """The last twelve months, or the newest year."""
    for kind in (LATEST, YEAR):
        found = tables.pick(periods, kind) if len(periods) else periods
        if len(found):
            return found.iloc[-1]
    return None


def loses(periods):
    last = _last(periods)
    return last is not None and bool(last["netIncome"] < 0)


# ---------------------------------------------------------------- the top of the page


IS_A = re.compile(r"\b(?:is|was) an? (.+?)(?:,| headquartered| that | which | who | whose | based in| with its | founded| incorporated| and incorporated|\.(?:\s|$)|$)")


def what_it_is(text):
    """What Wikipedia calls the company, as one phrase: "American multinational technology company." Nothing where its words don't say it plainly."""
    found = IS_A.search(text[:400])
    if not found or not 12 <= len(found[1]) <= 130:
        return ""
    said = found[1].strip()
    return f"{said[0].upper()}{said[1:]}."


SHORTER = (  # what the six answers say, and how the same is said in a few words: (pattern, the answer, the line below it or None to keep that)
    (r"(\d+ of \d+) analysts cut their profit forecast.*? and (\d+) raised it.*", r"\1 analysts cut their forecast", r"Past month. \2 raised it"),
    (r"(\d+ of \d+) analysts cut their profit forecast.*", r"\1 analysts cut their forecast", "Past month. None raised it"),
    (r"(\d+ of \d+) analysts raised their profit forecast.*? and (\d+) cut it.*", r"\1 analysts raised their forecast", r"Past month. \2 cut it"),
    (r"(\d+ of \d+) analysts raised their profit forecast.*", r"\1 analysts raised their forecast", "Past month. None cut it"),
    (r"Cut its debt by (\d+%) in its last three.*", r"Debt down \1 in three years", None),
    (r"Good return on equity: (\d+%).*", r"Earns \1 a year on owners’ money", None),
    (r"Lost ([$₹].+?) over the last twelve.*", r"Lost \1 in twelve months", None),
    (r"Of every ([$₹])100 it sells, it keeps ([$₹]\d+).*", r"Keeps \2 of every \g<1>100 sold", None),
    (r"For every ([$₹])100 it sells, it loses ([$₹]\d+).*", r"Loses \2 for every \g<1>100 sold", None),
    (r"Of every ([$₹])100 it sells, it loses ([$₹]\d+).*", r"Loses \2 for every \g<1>100 sold", None),
    (r"Not easily: passes (\d of \d) moat checks", r"Not easily: \1 checks passed", ""),
    (r"Passes (\d of \d) moat checks", r"\1 checks passed", ""),
    (r"Sales (up|down) (\d[\d.]*%) on a year before", r"Sales \1 \2", "Latest quarter, on a year before"),
    (r"Nothing stood out\. That.*", "Nothing stood out", "That doesn’t make it safe"),
)


def shorter(asked):
    """stock_lead's six answers in fewer words. The full ones are in the tabs that they lead to."""
    out = []
    for one in asked:
        for pattern, said, below in SHORTER:
            if re.fullmatch(pattern, one.short):
                below = f"{below}. {told[0]}" if below and (told := re.search(r"It made a (?:profit|loss)[^.]*\.", one.text)) else below
                one = one._replace(short=re.sub(pattern, said, one.short), **({} if below is None else {"text": re.sub(pattern, below, one.short), "live": ()}))
                break
        if one.question == "Are There Red Flags?" and one.text == "In the one check that could run.":
            one = one._replace(text="Only 1 of 6 checks fits this company")
        out.append(one._replace(block=MOVED.get(one.block, one.block)))
    return out


def counted_from(ready, periods):
    """The day of the report behind a warning about cash, as money raised since then isn't in it. Nothing without such a warning."""
    last = _last(periods)
    if last is None or not any(one.key == "cash" and "at the pace" in one.short for one in ready):
        return ""
    return f'<p class="ov-at">Cash counted from {pd.Timestamp(last["periodEnd"]):%B %-d, %Y}, its newest report. Money raised since then isn’t in it.</p>'


def alerts(flags, ready, risky, periods):
    """What no reader of the other tabs should miss, in one line above them. flags is company_page._flags_of, risky the risky points."""
    checked, ran, serious, watch = flags
    out, last = [], _last(periods)
    cash = next((one for one in ready if one.key == "cash" and "at the pace" in one.short), None)
    if cash:
        out.append(("bad" if "month" in cash.short.split(" at ")[0] else "watch", "Cash", f"{cash.short.rstrip('.')}{f', counted from {pd.Timestamp(last["periodEnd"]):%B %-d, %Y}' if last is not None else ''}", "risks"))
    out += [("bad", "Red Flag", title, "risks") for title in serious] + [("watch", "Red Flag", title, "risks") for title in watch]
    if not checked:
        out.append(("none", "Red Flags", "Not checked", "risks"))
    elif not serious and not watch:
        out.append(("none", "Red Flags", "None, but only 1 check fits this company", "risks") if ran == 1 else ("ok", "Red Flags", f"None in {ran} checks", "risks"))
    points = [point for point in risky if "cash for about" not in point.lower() and brief.NOT_FOR_SUMMARY not in point]
    out += [("watch", "Watch", point.rstrip("."), "valuation" if re.search("analyst|forecast", point) else "financials") for point in points[:max(0, 3 - len(out))]]
    return '<div class="ov-alerts">' + "".join(f'<a class="{tone}" href="#{tab}" target="_self"><small>{kind}</small>{_write(text)}</a>' for tone, kind, text, tab in out[:4]) + "</div>"


# ---------------------------------------------------------------- key values


def _known(value):
    return bool(value) and value != "n/a"


def _ratio(compared, key, known, name):
    """A figure of the key numbers, or the one that the page compares with the past where that is all there is."""
    if name and _known(known.get(name)):
        return known[name]
    line = next((line for line in compared if line.key == key), None)
    return "" if line is None or pd.isna(line.now) else f"{line.now:.1%}" if line.percent else f"{line.now:,.1f}" if abs(line.now) >= 0.095 else f"{line.now:,.2f}"


def values(row, periods, compared, known, today, exact, money):
    """[(group, [(name, figure, its name in company_page.figures where the page renews it)])]. known is company_page.figures."""
    last, year = _last(periods), facts.number(row, "return1y")
    eps = last["eps"] if last is not None and case.same_money(row, periods) and pd.notna(last["eps"]) else facts.number(row, "trailingEps")
    _, free, _ = case.cash_flow(periods) if len(periods) and case.same_money(row, periods) else (np.nan,) * 3
    coming = pd.to_datetime(row.get("nextEarnings"))
    when = f"{'About ' if str(row.get('nextEarningsIsEstimate')).lower() == 'true' else ''}{coming:%b} {coming.day}" if pd.notna(coming) and coming >= today else ""
    of = lambda name: (known.get(name, ""), name)
    paid = known.get("Dividend Yield", "")
    groups = [
        ("Price", [("Market Cap", *of("Market Cap")), ("Return in a Year", f"{year:+.1%}" if pd.notna(year) else "", ""), ("Lowest in a Year", *of("Year Low")), ("Highest in a Year", *of("Year High")),
                   ("Dividend a Year", *(("Not Paid", "") if paid == "0.00%" else of("Dividend Yield")))]),
        ("Valuation", [("P/E", known.get("P/E") or "n/a", "P/E"), ("Forward P/E", *of("Forward P/E")), ("Price to Sales", _ratio(compared, "ps", known, ""), ""), ("Price to Book", *of("P / Book")), ("EV / EBITDA", *of("EV / EBITDA"))]),
        ("Profit", [("Profit per Share", (exact(eps) if eps >= 0 else f"−{exact(-eps)}") if pd.notna(eps) else "", ""), ("Operating Margin", _ratio(compared, "operatingMargin", known, ""), ""), ("Net Margin", _ratio(compared, "netMargin", known, ""), ""),
                    ("Return on Equity", *of("ROE")), ("Cash Used, 12 Months", money(-free) if free < 0 and loses(periods) and row["sector"] != "Financials" else "", "")]),
        ("Debt and Risk", [("Debt, with Leases", *of("Total Debt")), ("Cash and Investments", *of("Cash and Investments")), ("Beta", *of("Beta (5 Years)")), ("Short Interest", *of("Short Interest")), ("Next Results", when, "")]),
    ]
    return [(title, kept) for title, lines in groups if (kept := [line for line in lines if _known(line[1]) or line[0] == "P/E"])]


TALLEST = 54  # pixels of a line beside a tall chart
FIRST_ON_PHONE = ("Market Cap", "P/E", "Forward P/E", "Profit per Share", "Net Margin", "Dividend a Year", "Cash Used, 12 Months", "Debt, with Leases", "Return in a Year", "Lowest in a Year", "Highest in a Year", "Price to Sales", "Price to Book", "Return on Equity")


def _figure(figure, name):
    return f'<b{f' data-now="{_write(name)}"' if name else ""}>{_write(figure)}</b>'


def side(groups):
    """The key values beside the chart of a computer."""
    body = "".join(f'<h3>{title}</h3><ul style="max-height: {TALLEST * len(lines)}px">{"".join(f"<li><span>{name}</span>{_figure(figure, now)}</li>" for name, figure, now in lines)}</ul>' for title, lines in groups)
    return f'<div class="ov-side"><h2>Key Values</h2>{body}{go("key-numbers", "All Key Numbers")}</div>'


def strip(groups):
    """Twelve of them above the chart of a phone. A loss has no P/E, so its place goes to the next figure."""
    known = {name: (figure, now) for _, lines in groups for name, figure, now in lines if _known(figure)}
    names = [name for name in FIRST_ON_PHONE if name in known and not (name == "Price to Sales" and "P/E" in known)][:11 if "Next Results" in known else 12]
    names += ["Next Results"] if "Next Results" in known else []
    return f'<div class="ov-strip">{"".join(f"<div><span>{name}</span>{_figure(*known[name])}</div>" for name in names)}</div>{go("key-numbers", "All Key Numbers")}'


# ---------------------------------------------------------------- the business


def _few_years(statements, record, money):
    """The same from the statements alone, for a company whose long record is too short, and for India. money writes an amount."""
    if len(statements) < FEWEST:
        return []
    table = pd.DataFrame({"yearEnd": pd.to_datetime(statements["periodEnd"]).to_numpy(), **{name: statements[column].to_numpy(dtype=float) * 1e6 if column in statements else np.nan for name, column in (("sales", "revenue"), ("netIncome", "netIncome"), ("debt", "debt"))}})
    cards = []
    for name, title in (("sales", "Sales"), ("netIncome", "Net Profit"), ("debt", "Loans and Bonds")):
        years = table[["yearEnd", name]].dropna().rename(columns={name: "value"}).reset_index(drop=True)
        if len(years) < FEWEST or name == "debt" and not years["value"].max() > 0:
            continue
        now, end, old, first = years["value"].iloc[-1], years["yearEnd"].iloc[-1], years["value"].iloc[0], years["yearEnd"].iloc[0].year
        best = years.loc[years["value"].idxmax()]
        highest = f"The highest since {first}" if best["yearEnd"] == end or money(best["value"]) == money(now) else f"Highest: {money(best['value'])} in {best['yearEnd'].year}"
        if name == "sales":
            span = record._years_apart(years["yearEnd"])
            rate = (now / old) ** (1 / span) - 1 if old > 0 and now > 0 and span else np.nan
            text = f"{rate:+.0%} a year since {first}".replace("-", "−") if abs(rate) < 1 else highest
        elif name == "netIncome":
            lost = int((years["value"] < 0).sum())
            text = f"Loss in {lost} of {len(years)} years" if lost else f"Profit every year since {first}"
        else:
            text = highest if now else "None now"
        cards.append(_grown(title, name, end, now, text, re.sub(r" title=\"[^\"]*\"", "", record._bars(table, name, None)), money))
    return cards


def _grown(title, name, end, now, text, bars, money):
    return f'<div class="ov-grown"><h3>{title} <small>{"" if name == "debt" else "Year to "}{month(end)}</small></h3><b class="ov-num{" down" if now < 0 else ""}">{"−" if now < 0 else ""}{money(abs(now))}</b><p>{text}</p>{bars}</div>'


def growing(table, statements, record, short, money):
    """Sales, profit and loans with a bar for every year. table and statements are what long_record.parts takes, and record is that file.
    short are the statements where they are in the money of the page and no bank's, and money writes an amount in it."""
    table = record._with_newer(table.reset_index(drop=True), statements)
    if len(table) < record.LEAST_YEARS:
        return _grow_card(_few_years(short, record, money))
    cards = []
    for name, title in (("sales", "Sales"), ("netIncome", "Net Profit"), ("debt", "Loans and Bonds")):
        if table[name].notna().sum() < record.LEAST_YEARS or name == "debt" and table["bank"].any() or not record._agrees(table, statements, name):
            continue
        years = table[["yearEnd", name]].dropna().rename(columns={name: "value"}).reset_index(drop=True)
        now, end, best = years["value"].iloc[-1], years["yearEnd"].iloc[-1], years.loc[years["value"].idxmax()]
        first = years["yearEnd"].iloc[0].year
        if name == "sales":
            broken = table["yearEnd"][(table["sales"] - table["salesFirst"]).abs() > record.BROKEN * table["salesFirst"].abs()]
            said = record.sentence(name, years, max(broken, default=None)).partition(". ")[0]
            found = re.match(r"(Grew|Shrank) (\d+%) a year since (\d+)(?:, and (grew |shrank |)(\d+%) a year over the past ten)?", said)
            if found and found[5]:
                down = found[4] == "shrank " or not found[4] and found[1] == "Shrank"
                text = f"{'−' if down else '+'}{found[5]} a year, past ten years"
            elif found:
                text = f"{'−' if found[1] == 'Shrank' else '+'}{found[2]} a year since {found[3]}"
            else:
                text = ""
            if now < BELOW_BEST * best["value"]:
                text = f"{f'{text}. ' if text else ''}Highest: {record.money(best['value'])} in {best['yearEnd'].year}"
        elif name == "netIncome":
            lost = int((years["value"] < 0).sum())
            text = f"Loss in {lost} of {len(years)} years" if lost else f"Profit every year since {first}"
        else:
            text = "None now" if not now else f"Highest: {record.money(best['value'])} in {best['yearEnd'].year}" if best["yearEnd"] != end else "The highest since " + str(first)
        cards.append(_grown(title, name, end, now, text, record._bars(table, name, None), record.money))
    return _grow_card(cards)


def _grow_card(cards):
    return card("grow", "Is the Business Growing?", f'<div class="ov-three" data-n="{len(cards)}">{"".join(cards)}</div>' if cards else "", go("financials", "See All Statements"))


def _whole(value):
    return f"{value:.0%}" if value >= 0.01 else "under 1%"


def sells(drives, name):
    """What brings in its sales: the largest parts, one that has lost most of its weight, and the rest."""
    if not drives:
        return ""
    view = drives.views[0]
    rows, total = view.rows, view.rows.iloc[:, -1].sum()
    named = rows[[not sales_over_time_view._leftover(part) for part in rows.index]]
    share = named.iloc[:, -1] / total
    shown = list(share.nlargest(MOST_SOLD).index)
    before = named.iloc[:, 0] / rows.iloc[:, 0].sum()
    faded = next((part for part in before.nlargest(2).index if before[part] >= 0.25 and share[part] < before[part] / 2 and part not in shown), None)
    if faded is not None:  # once its main business, as the fuel cells of Plug Power
        shown = [*shown[:MOST_SOLD - 1], faded]
    largest = max(share[part] for part in shown)
    lines = ""
    for part in shown:
        change, kind = sales_over_time_view.rate_cell(rows.loc[part].iloc[-1], rows.loc[part].iloc[-2], 1) if rows.shape[1] > 1 else ("n/a", "")
        was = f"<small>{_whole(before[part])} in {view.ends[0].year}</small>" if before[part] >= 0.25 and share[part] < before[part] / 2 else ""
        lines += f'<tr><th scope="row">{_write(part)}{was}</th><td class="ov-bar"><i style="width: {max(share[part] / largest, 0.01):.0%}"></i></td><td>{_whole(share[part])}</td><td class="{kind}">{change}</td></tr>'
    rest = 1 - sum(share[part] for part in shown)
    if rest >= LEAST_REST:
        lines += f'<tr><th scope="row">Everything Else</th><td class="ov-bar"><i class="rest" style="width: {min(rest / largest, 1):.0%}"></i></td><td>{_whole(rest)}</td><td></td></tr>'
    title = f"Where Does {_write(name)} Sell?" if view.key == "places" else f"What Does {_write(name)} Sell?"
    return card("sells", title, f'<table><thead><tr><th scope="col" class="ov-when">Year to {month(view.ends[-1])}</th><th class="ov-bar"></th><th>Part of Sales</th><th>Growth</th></tr></thead><tbody>{lines}</tbody></table>', go("business", "See Products and Places"))


# ---------------------------------------------------------------- the price


def price(asks, compared, expected, sign, others, lost):
    """What a dollar of profit costs now, usually and elsewhere, and the growth that the price needs beside what was and what is expected."""
    key, thing = ("ps", "Sales") if lost else ("pe", "Net Profit")
    line = next((line for line in compared if line.key == key), None)
    body = ""
    if line is not None and pd.notna(line.now):
        write = lambda value: "n/a" if pd.isna(value) else f"{sign}{value:,.1f}" if value >= 0.095 else f"{sign}{value:,.2f}"
        now = f'{sign}<span data-now="P/E">{brief.today(line)}</span>' if key == "pe" else write(line.now)
        cells = [(now, "Now"), (write(line.usual), "Usual for It"), (write(line.rivals), wording.title(others))]
        body = f'<h3>Price for {sign}1 of Yearly {thing}</h3><div class="ov-prices">{"".join(f"<div><b>{figure}</b><span>{name}</span></div>" for figure, name in cells)}</div>'
    if asks is not None:
        twice = pd.notna(asks.kept)
        rates = [(f"Needed at P/E {asks.final_pe:.0f}" if twice else "Needed", asks.needed, "need"), (f"Needed at Its P/E, {asks.usual:.0f}" if twice else "", asks.kept, "need"), ("Past Years", asks.past, ""), ("Analysts Expect", asks.expected, "")]
        rates = [one for one in rates if pd.notna(one[1])]
        most = max(abs(rate) for _, rate, _ in rates) or 1
        bars = "".join(f'<li class="{kind}"><span>{name}</span><i><u class="{"below" if rate < 0 else ""}" style="width: {max(abs(rate) / most, 0.01):.0%}"></u></i><b>{f"{rate:+.1%}".replace("-", "−")}</b></li>' for name, rate, kind in rates)
        body += f'<h3>{"Profit per Share" if asks.measure == "eps" else "Sales"}, Growth a Year</h3><ul class="ov-rates">{bars}</ul><p class="ov-note">“Needed” for a buyer to earn {asks.wanted:.0%} a year. A calculation, not a forecast.</p>'
        if asks.measure == "sales":
            ahead = [year for year in facts.estimates(expected) if year.forecast]
            more = f" Analysts expect a loss in {' and '.join(year.name for year in ahead)}." if ahead and all(year.eps < 0 for year in ahead) else ""
            body += f'<p class="ov-warn"><b>Only if it turns a profit:</b> it counts on {case.percent(asks.margin)} of sales as profit, and no new shares.{more}</p>'
    return card("price", "Is the Price Fair?", body, go("valuation", "See the Calculation and Analysts"))


# ---------------------------------------------------------------- what could go wrong


def _tile(tone, title, figure, below="", picture="", tag=""):
    mark = f' <em class="{tag.lower()}">{tag}</em>' if tag else ""
    return f'<li class="{tone}"><h3>{title}</h3><b>{figure}{mark}</b>{f"<small>{below}</small>" if below else ""}{picture}</li>'


def wrong(row, periods, flags, ready, due, fears, moves, counted, country, today):
    """Red flags, cash, debts, new shares and what happened to companies like it, each as one figure."""
    out = []
    checked, ran, serious, watch = flags
    if not checked:
        out.append(_tile("none", "Red Flags", "Not Checked", "No recent figures that the checks can use"))
    elif not serious and not watch:
        out.append(_tile("none", "Red Flags", "None Found", "But only 1 of 6 checks fits this company") if ran == 1 else _tile("ok", "Red Flags", "None Found", f"In {ran} checks"))
    else:
        out += [_tile("bad", "Red Flag", _write(title), tag="High") for title in serious] + [_tile("watch", "Red Flag", _write(title), tag="Watch") for title in watch]
    short = lambda value: answers._brief(value, country)
    cash = next((one for one in ready if one.key == "cash"), None)
    if cash and " at the pace" in cash.short:
        lasts = cash.short.split(" at the pace")[0].removeprefix("About ")
        out.append(_tile("bad" if "month" in lasts else "watch", "Cash Lasts About", lasts[0].upper() + lasts[1:], "At the pace of the past year"))
    elif cash:
        _, free, _ = case.cash_flow(periods)
        if free >= 0:
            out.append(_tile("ok", "Cash Left Over in a Year", f"+{short(free)}", "Before dividends and buybacks"))
        elif free < 0:
            out.append(_tile("watch", "Cash Short in a Year", f"−{short(free)}", "After buildings and equipment"))
    if due:
        soon = due.soon if due.soon is not None else due.first.amount if due.first else None
        if soon is not None:
            when = f"by {due.day + pd.DateOffset(years=1):%b %Y}" if due.soon is not None else due.first.name if not due.first.name.startswith("By") else f"by {pd.Timestamp(due.first.name[3:]):%b %Y}"
            most = max(soon, due.cash, 1)
            bars = f'<span class="ov-duo"><i style="width: {max(soon / most, .02):.0%}"></i><i style="width: {max(due.cash / most, .02):.0%}"></i></span>'
            out.append(_tile("bad" if due.short else "none", f"Debt Due {when}", debt_due_view.brief(soon), f"Cash: {debt_due_view.brief(due.cash)}{'' if due.years else '. Later years: not known'}", bars))
    points = answers.share_counts(row, periods) if any(one.key == "shares" for one in ready) else []
    if len(points) >= 3:
        (start, first, _), (end, now, _) = points[0], points[-1]
        span, past = round((end - start).days / 365.25), answers._past_year(points, periods, row)
        moved = "About as many shares as a year ago" if abs(past) < 0.01 else f"{f'{past:+.1%}'.replace('-', '−')} shares in a year"
        smaller = now / first - 1 > answers.CLEAR
        out.append(_tile("bad" if smaller and past >= answers.QUICK else "watch" if smaller else "ok", f"A 1% Stake of {answers._count(span).title()} Years Ago Is Now", f"{first / now:.2f}%", moved))
    alike = answers.alike(row, periods, counted) if counted and any(one.key == "like" for one in ready) and loses(periods) else None
    if alike and alike.total == 100 and alike.group.endswith("loss"):
        gone, good = alike.shares["bankrupt"], alike.shares["better"]
        dots = "".join(f'<i class="{"bad" if at < gone else "good" if at >= 100 - good else ""}"></i>' for at in range(100))
        out.append(_tile("watch", "Companies Like It, 5 Years Later", f"{gone} in 100 went bankrupt", f"{good} in 100 made a profit", f'<span class="ov-dots" aria-hidden="true">{dots}</span>'))
    if fears:
        subjects = [str(one) for one in fears[9]][:3]
        many = f"{fears[8]} new paragraph{'s' if fears[8] != 1 else ''}"
        out.append(_tile("none", "New in Its List of Risks", _write(", ".join(subjects)) if subjects else many, many if subjects else ""))
    falls = [one for one in moves if one["move"] < 0 and pd.Timestamp(one["day"]) > today - pd.DateOffset(years=5)]
    if falls and len(out) < 6:
        worst = min(falls, key=lambda one: one["move"])
        out.append(_tile("none", "Worst Day", f"−{abs(worst['move']):.0%}", f"{pd.Timestamp(worst['day']):%b %-d, %Y}, largest of five years"))
    beta = facts.number(row, "beta")
    if beta > 0 and (len(out) < 6 or len(out) == 7):
        out.append(_tile("none", "When the Market Moves 1%", f"It moves {beta:.1f}%", "Average of five years"))
    out = out[:MOST_TILES]
    return card("wrong", "What Could Go Wrong?", f'<ul class="ov-tiles" data-n="{len(out)}">{"".join(out)}</ul>', go("risks", "See Every Check"))


# ---------------------------------------------------------------- who buys, and what is new


def _amounts(one, money):
    """(what was bought or raised, what was sold or cut) of a side, each with its words."""
    if one.who == "Insiders":
        return [(value, f"{money(value)} {word}") for value, word in zip((one.more, one.less), ("bought", "sold"))]
    words = ("raised", "cut") if one.who == "Analysts" else ("bought", "sold")
    return [(value, f"{value:.0f} {word}") for value, word in zip((one.more, one.less), words)]


def who(sides, money):
    """Each group with green for what it bought and red for what it sold."""
    lines = ""
    for one in sides:
        title = "Analysts’ Forecasts" if one.who == "Analysts" else one.who
        if one.who == "Short Sellers":
            said = f"{one.text.split(' ')[0]} of shares bet on a fall"
        elif one.more or one.less:
            (up, bought), (down, sold) = _amounts(one, money)
            bars = "".join(f'<i class="{kind}" style="flex: {value / (up + down):.3f}"></i>' for value, kind in ((up, "good"), (down, "bad")) if value)
            lines += f'<li><h3>{title}</h3><span class="ov-split">{bars}</span><p><b class="up">{bought if up else ""}</b><b class="down">{sold if down else ""}</b></p></li>'
            continue
        elif one.who == "Insiders":
            said = "None bought or sold"
        elif one.who == "Analysts":
            said = "Few changes" if one.did == "Quiet" else f"{one.did} in the past 90 days"
        elif one.did == "Holding":
            said = one.text
        else:
            said = "Few changes"
        lines += f"<li><h3>{title}</h3><p><b>{_write(said)}</b></p></li>"
    there = {one.who for one in sides}
    notes = [text for name, text in (("Insiders", "Insiders: past three months; they also sell to pay taxes."), ("Largest Owners", "Owners: newest reports, up to 45 days late."), ("Analysts", "Forecasts: the past month.")) if name in there]
    return card("who", "Who Is Buying, Who Is Selling?", f'<ul class="ov-sides" data-n="{len(sides)}">{lines}</ul><p class="ov-note">{" ".join(notes)}</p>' if sides else "", go("owners", "See All Owners and Trades"))


def _event(text):
    """An event in a few words, and a line below it: a name without the offices that its owner holds, and options by their amount."""
    if options := re.match(r"(\S+) of unusual options traded in one day, (\d+%) of it calls", text):
        calls = int(options[2][:-1])
        return f"Unusual options: {options[1]}", f"{calls}% calls" if calls >= 50 else f"{100 - calls}% puts"
    if trade := re.fullmatch(r"([^,]+?)(?:,? (?:Jr|Sr|II|III)\.?)?, .*?(bought|sold) (\S+) of shares", text):
        return f"{trade[1]} {trade[2]} {trade[3]}", ""
    return text.removesuffix(" of shares in the past month"), ""


def fresh(ahead, news):
    """The next date and the newest two or three events. ahead is case_view.dates_ahead and news case_view.news_of."""
    lines = []
    for when, what, more in ahead[:2]:
        told = re.match(r"Analysts expect a (profit|loss) of (\S+) a share(?:, after (a loss of )?(\S+) a year before)?\.", more)
        said = more
        if told:
            said = f"Expected: {'−' if told[1] == 'loss' else ''}{told[2]} a share.{f' A year before: {"−" if told[3] else ""}{told[4]}.' if told[4] else ''}"
        elif (yearly := re.match(r"(\S+) a share over a whole year", more)):
            said = f"{yearly[1]} a share in a year."
        lines.append((when, what, said))
    for one in list(news.itertuples())[:5 - len(lines)] if len(news) else ():
        lines.append((f"{one.day:%b} {one.day.day}", *_event(str(one.text))))
    body = "".join(f"<li><time>{when}</time><div><b>{_write(what)}</b>{f'<p>{_write(more)}</p>' if more else ''}</div></li>" for when, what, more in lines)
    return card("fresh", "What Is New, What Comes Next?", f'<ul class="ov-lines">{body}</ul>' if body else "", go("reports", "See All Reports"))


def headlines(items):
    """The newest three. items is company_page.headlines: [(title, source, address, time)]."""
    body = "".join(f'<li><a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{_write(title)}</a><small>{_write(source)}</small></li>' for title, source, url, _ in items[:3])
    return card("news", "Latest News", f'<ul class="ov-news">{body}</ul>' if body else "", go("reports", "See All News"))


# ---------------------------------------------------------------- the tab Key Numbers


def six_years(ready, expected):
    """Six years of the main figures with the analysts' two next ones. ready is statement_sheets.prepare's, and nothing comes back without filed years."""
    if not ready:
        return ""
    found = {}
    for sheet in (filed_sheets.INCOME, filed_sheets.BALANCE, filed_sheets.CASH):
        rows, groups = filed_sheets.sheet(ready, sheet, filed_sheets.history.YEAR, YEARS)
        if not len(rows):
            return ""
        keep = rows["kind"].eq(filed_sheets.history.YEAR).to_numpy()
        found[sheet] = rows[keep].tail(YEARS), [line._replace(values=list(np.asarray(line.values, dtype=float)[keep][-YEARS:])) for group in groups for line in group.lines]
    columns = found[filed_sheets.INCOME][0]
    ends = list(columns["end"])
    if len(ends) < 2:
        return ""
    ahead = [year for year in facts.estimates(expected) if year.forecast][:2]
    last = found[filed_sheets.INCOME][1]
    newest = next((line.values[-1] for line in last if line.label == "Revenue"), np.nan)
    if ahead and not (newest > 0 and 1 / case.FOREIGN < ahead[0].sales / newest < case.FOREIGN):  # another currency, or sales counted in another way
        ahead = []
    body = ""
    for sheet, label, strong, below in ROWS:
        rows, lines = found[sheet]
        at = next((at for at, line in enumerate(lines) if line.label == label and np.isfinite(line.values).any()), None)
        if at is None or list(rows["end"]) != ends:
            continue
        line = lines[at]
        small = max(abs(value) for value in line.values if np.isfinite(value)) < 1e8
        later = [filed_figure(year.sales if label == "Revenue" else year.eps, line.unit, small) for year in ahead] if label in ("Revenue", "Diluted EPS") else [""] * len(ahead)
        cells = "".join(f'<td{" class=down" if text.startswith("(") and not line.cost else ""}>{text}</td>' for value in line.values for text in [filed_figure(value, line.unit, small)])
        body += f'<tr{" class=main" if strong else ""}><th scope="row">{"Loans and Bonds" if label == "Total Debt" else label}</th>{cells}{"".join(f"<td class=ahead>{text}</td>" for text in later)}</tr>'
        for under in below:
            more = next((line for line in lines[at + 1:at + 3] if line.under == under and np.isfinite(line.values).any()), None)
            if more:
                later = [filed_figure(year.sales_growth, more.unit) for year in ahead] if label == "Revenue" else [""] * len(ahead)
                cells = "".join(f'<td{" class=down" if value < 0 else ""}>{filed_figure(value, more.unit)}</td>' for value in more.values)
                body += f'<tr class="below"><th scope="row">{under}</th>{cells}{"".join(f"<td class=ahead>{text}</td>" for text in later)}</tr>'
    heads = "".join(f'<th scope="col">{_report(one)}</th>' for one in columns.itertuples()) + "".join(f'<th scope="col" class="ahead">{year.name}<small>expected</small></th>' for year in ahead)
    title = f"{wording.title(answers._count(len(ends)))} Years{' and What Analysts Expect' if ahead else ''}"
    told = " Expected figures are the analysts’ average from Yahoo Finance. Analysts often leave out one-off costs, so their profit per share can differ from the reported one." if ahead else ""
    bank = " Yahoo Finance counts a bank’s sales in another way, so its net margin above can differ." if filed_sheets.is_bank(columns) else ""
    return (f'<div class="ov-years"><header><h2>{title}</h2>{go("financials", "All Statements")}</header><div class="ov-scroll" tabindex="0"><table><thead><tr><th>$ million, except per share</th>{heads}</tr></thead><tbody>{body}</tbody></table></div>'
            f'<p class="ov-note">From its reports to the SEC: press a date to open the report. Loans and Bonds leave out leases, which Debt, with Leases above includes.{told}{bank}</p></div>')


def _report(one):
    name = month(one.end)
    return f'<a href="{REPORT.format(one.cik, one.report.replace("-", ""), one.report)}" target="_blank" rel="noopener">{name}</a>' if isinstance(one.report, str) and one.report else name


# ---------------------------------------------------------------- styles


def style(c, taller=0):
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    box = lambda key: f".st-key-company > :is(.st-key-group_{key}, :has(> .st-key-group_{key}))"
    hidden = "\n".join(f'html{"[data-stock-tab]" if key == "overview" else ""}:not([data-stock-tab="{key}"]) {box(key)} {{display: none;}}' for key in TABS)
    return f"""<style>
/* One tab at a time, the first unless the script says otherwise. Without a script every tab is open, one below the other */
{hidden}
html:not([data-stock-tab]) .st-key-company :is(.st-key-ov_alerts, :has(> .st-key-ov_alerts)), html[data-stock-tab="overview"] .st-key-company :is(.st-key-ov_alerts, :has(> .st-key-ov_alerts)) {{display: none;}}
@media (scripting: none) {{.st-key-company [class*="st-key-group_"]:not(#x), .st-key-company > :has(> [class*="st-key-group_"]):not(#x) {{display: flex;}}}}

.ov-card {{min-width: 0; padding: 18px 24px; border: 1px solid {c["line"]}; border-radius: 16px; background: {c["surface"]}; color: {c["ink"]};}}
.ov {{display: grid; gap: 16px;}}
:where(.ov, .ov-side, .ov-years) :where(h2, h3, p, ul) {{margin: 0 !important; padding: 0 !important;}} .ov ul, .ov-side ul {{list-style: none;}} .ov li, .ov-side li {{margin: 0;}}
.ov-card h2, .ov-side h2, .ov-years h2 {{font-size: var(--block-title); font-weight: 600; line-height: 26px; letter-spacing: -.01em; color: {c["ink"]};}}
.ov-card h3, .ov-side h3 {{font-size: var(--text); font-weight: 600; line-height: 22px; letter-spacing: 0; color: {c["ink"]};}}
.ov-card p {{font-size: var(--text); line-height: 22px;}} .ov-card small, .ov-note {{font-size: var(--small) !important; line-height: 19px !important; color: {c["muted"]};}}
.ov-go {{display: inline-flex; gap: 8px; align-items: center; min-height: 36px; margin-top: 8px; font-size: var(--text); font-weight: 500; color: {c["ink"]} !important; text-decoration: underline; text-underline-offset: 3px;}}
.ov-pair {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px;}} .ov-pair[data-n="1"] {{grid-template-columns: minmax(0, 1fr);}}
.ov-pair > .ov-card {{display: flex; flex-direction: column;}} .ov-pair .ov-go {{margin-top: auto; padding-top: 8px; align-self: flex-start;}}
.ov .up {{color: {c["up"]};}} .ov .down {{color: {down};}}
.ov-at {{margin: 6px 0 0; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}

/* The chart and its key values are one block each, side by side */
.st-key-ov_chart > [data-testid="stHorizontalBlock"] {{gap: 16px; align-items: stretch;}}
.st-key-ov_chart .stColumn:first-child {{flex: 1 1 0; min-width: 0;}} .st-key-ov_chart .stColumn:last-child {{flex: 0 0 320px; min-width: 0;}}
.st-key-ov_chart .stColumn:last-child :is(.stVerticalBlock, .stElementContainer, [data-testid="stElementContainer"], .stHtml) {{flex: 1 1 auto; display: flex; flex-direction: column;}}
.ov-side {{flex: 1 1 auto; padding: 18px 20px 10px; border: 1px solid {c["line"]}; border-radius: 16px; background: {c["surface"]}; display: flex; flex-direction: column;}}
.ov-side h3 {{margin-top: 12px !important; padding-bottom: 5px !important; border-bottom: 1px solid {c["edge"]};}}
.ov-side ul {{flex: 1 1 auto; display: flex; flex-direction: column;}} .ov-side li {{flex: 1 1 auto; display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 5px 0; border-bottom: 1px solid {c["rule"]}; font-size: var(--table); line-height: 20px; color: {c["muted"]};}}
.ov-side li:last-child {{border-bottom: 0;}} .ov-side b {{font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; color: {c["ink"]};}} .ov-side u, .ov-strip u {{text-decoration: none;}}
.st-key-group_overview :is(.st-key-block_ov-strip, :has(> .st-key-block_ov-strip)) {{display: none;}} .ov-tools {{display: none;}}

.ov-three {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 28px; margin-top: 10px;}} .ov-three[data-n="2"] {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .ov-three[data-n="1"] {{grid-template-columns: minmax(0, 1fr);}}
.ov-num {{display: block; font-size: var(--story); font-weight: 700; line-height: 1.35; letter-spacing: -.02em;}} .ov-grown p {{margin-bottom: 10px !important;}} .ov-card h3 small {{margin-left: 6px; font-weight: 400;}}
.ov-grown .lr-bars {{display: flex; gap: 3px; height: 76px;}} .ov-grown .lr-bars i {{flex: 1; position: relative;}} .ov-grown .lr-bars b {{position: absolute; left: 0; right: 0; border-radius: 2px; background: {c["bars"]};}} .ov-grown .lr-bars .below b {{background: {down}; opacity: .55;}}
.ov-grown .lr-bars i:last-child b {{background: {c["mark"]};}} .ov-grown .lr-bars .below:last-child b {{background: {down}; opacity: 1;}} .ov-grown .lr-bars .gap {{border-bottom: 2px dotted {c["muted"]};}}
.ov-grown .lr-ends {{display: flex; justify-content: space-between; margin-top: 4px; font-size: var(--small); color: {c["muted"]};}}

.ov-sells table {{width: 100%; margin: 8px 0 0; border-collapse: collapse; font-variant-numeric: tabular-nums;}}
.ov-sells :is(th, td) {{padding: 8px 0 8px 16px; border: 0; border-top: 1px solid {c["rule"]}; text-align: right; font-size: var(--text); line-height: 20px; font-weight: 500; white-space: nowrap; color: {c["ink"]}; background: none;}}
.ov-sells :is(th, td):first-child {{padding-left: 0; text-align: left; white-space: normal;}} .ov-sells thead th {{border-top: 0; padding-top: 0; font-size: var(--small); font-weight: 400; color: {c["muted"]};}} .ov-sells th small {{display: block; font-weight: 400;}}
.ov-sells .ov-bar {{width: 36%;}} .ov-bar i {{display: block; height: 12px; border-radius: 2px; background: {c["mark"]};}} .ov-bar .rest {{background: {c["bars"]};}}

.ov-price h3 {{margin-top: 8px !important;}} .ov-prices {{display: grid; grid-template-columns: repeat(3, 1fr); margin: 4px 0 10px;}} .ov-prices div {{padding-left: 16px; border-left: 1px solid {c["rule"]};}} .ov-prices div:first-child {{padding-left: 0; border: 0;}}
.ov-prices b {{display: block; font-size: var(--story); font-weight: 700; line-height: 1.35; letter-spacing: -.02em;}} .ov-prices div > span {{display: block; font-size: var(--small); line-height: 18px; color: {c["muted"]};}}
.ov-rates {{display: grid; gap: 7px; margin: 8px 0 10px !important;}} .ov-rates li {{display: grid; grid-template-columns: 168px minmax(0, 1fr) minmax(64px, auto); align-items: center; font-size: var(--text); line-height: 20px;}} .ov-rates b {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}}
.ov-rates u {{display: block; height: 12px; border-radius: 2px; background: {c["bars"]};}} .ov-rates .need u {{background: {c["mark"]};}} .ov-rates u.below {{background: none; border: 1px solid {c["mark"]};}}
.ov-warn {{margin-top: 10px !important; padding-left: 12px !important; border-left: 3px solid {down};}} .ov-warn b {{font-weight: 600; color: {down};}}

.ov-tiles {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px 0; margin-top: 10px !important;}} .ov-tiles:is([data-n="4"], [data-n="7"], [data-n="8"]) {{grid-template-columns: repeat(4, minmax(0, 1fr));}}
.ov-tiles li {{padding: 0 18px; border-left: 1px solid {c["rule"]};}} .ov-tiles:is([data-n="1"], [data-n="2"], [data-n="3"], [data-n="5"], [data-n="6"]) li:nth-child(3n+1), .ov-tiles:is([data-n="4"], [data-n="7"], [data-n="8"]) li:nth-child(4n+1) {{padding-left: 0; border: 0;}}
.ov-tiles h3 {{font-weight: 400; color: {c["muted"]};}} .ov-tiles h3::before, .ov-alerts small::before {{content: ""; display: inline-block; width: 9px; height: 9px; margin-right: 8px; border-radius: 50%; background: {c["faded"]};}}
.ov-tiles .ok h3::before, .ov-alerts .ok small::before {{background: {c["up"]};}} .ov-tiles .watch h3::before, .ov-alerts .watch small::before {{background: {c["watch_mark"]};}} .ov-tiles .bad h3::before, .ov-alerts .bad small::before {{background: {down};}}
.ov-tiles b {{display: block; font-size: var(--block-title); font-weight: 700; line-height: 26px; letter-spacing: -.01em; overflow-wrap: anywhere;}} .ov-tiles .bad > b {{color: {down};}} .ov-tiles small {{display: block;}}
.ov-tiles em {{display: inline-block; padding: 1px 8px; border-radius: 6px; font-size: var(--small); font-style: normal; font-weight: 600; line-height: 18px; letter-spacing: 0; vertical-align: 2px; color: {c["watch"]}; background: {c["watch_back"]};}} .ov-tiles em.high {{color: {c["on_tag"]}; background: {c["tag_down"]};}}
.ov-duo {{display: grid; gap: 3px; margin-top: 7px;}} .ov-duo i {{display: block; height: 8px; border-radius: 2px; background: {c["mark"]};}} .ov-duo i + i {{background: {c["bars"]};}}
.ov-dots {{display: grid; grid-template-columns: repeat(25, 1fr); gap: 3px; max-width: 250px; margin-top: 8px;}} .ov-dots i {{aspect-ratio: 1; border-radius: 50%; background: {c["bars"]};}} .ov .bad.bad:is(i) {{background: {down};}} .ov .good:is(i) {{background: {c["up"]};}}

.ov-sides {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); margin: 10px 0 12px !important;}} .ov-sides li {{padding: 0 18px; border-left: 1px solid {c["rule"]};}} .ov-sides li:first-child {{padding-left: 0; border: 0;}}
.ov-sides h3 {{font-weight: 400; color: {c["muted"]};}} .ov-sides b {{font-weight: 600;}} .ov-sides p {{display: flex; justify-content: space-between; gap: 8px;}} .ov-split {{display: flex; gap: 2px; height: 10px; margin: 6px 0 5px;}} .ov-split i {{border-radius: 2px;}}
.ov-lines li {{display: grid; grid-template-columns: 104px minmax(0, 1fr); gap: 12px; padding: 9px 0; border-top: 1px solid {c["rule"]}; font-size: var(--text); line-height: 22px;}} .ov-lines li:first-child, .ov-news li:first-child {{border: 0;}} .ov-lines time {{color: {c["muted"]};}} .ov-lines b {{font-weight: 600;}} .ov-lines p {{font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
.ov-news li {{padding: 9px 0; border-top: 1px solid {c["rule"]}; line-height: 22px;}} .ov-news li a {{font-size: var(--text); font-weight: 600; color: {c["ink"]}; text-decoration: none;}} .ov-news li a:hover {{text-decoration: underline;}} .ov-news small {{display: block;}}

.ov-alerts {{display: flex; flex-wrap: wrap; gap: 1px; overflow: hidden; border: 1px solid {c["line"]}; border-radius: 12px; background: {c["rule"]};}}
.ov-alerts a {{flex: 1 1 auto; max-width: 100%; padding: 9px 18px; background: {c["surface"]}; font-size: var(--text); font-weight: 500; line-height: 20px; color: {c["ink"]} !important; text-decoration: none;}} .ov-alerts a:hover {{text-decoration: underline; text-underline-offset: 3px;}}
.ov-alerts small {{display: block; font-size: var(--small); font-weight: 400; line-height: 18px; color: {c["muted"]};}}

.ov-years header {{display: flex; justify-content: space-between; align-items: center; gap: 16px;}} .ov-years .ov-go {{margin: 0;}} .ov-scroll {{overflow-x: auto; margin: 8px -24px 10px;}}
.ov-years table {{width: 100%; margin: 0; border-collapse: separate; border-spacing: 0; font-variant-numeric: tabular-nums; border: solid {c["edge"]}; border-width: 1px 0;}}
.ov-years :is(th, td) {{padding: 6px 12px 6px 8px; border: solid {c["rule"]}; border-width: 0 0 1px 1px; text-align: right; font-size: var(--table); line-height: 20px; font-weight: 400; white-space: nowrap; color: {c["ink"]}; background: {c["surface"]};}}
.ov-years :is(th, td):first-child {{position: sticky; left: 0; z-index: 1; padding-left: 24px; border-left: 0; text-align: left;}} .ov-years thead :is(th, th:first-child) {{background: {c["stripe2"]}; color: {c["muted"]}; font-weight: 500; vertical-align: bottom;}} .ov-years thead a {{color: {c["ink"]};}} .ov-years thead small {{display: block; font-size: var(--small); font-weight: 400;}}
.ov-years .main > * {{font-weight: 600;}} .ov-years .below > * {{color: {c["muted"]}; font-size: var(--small);}} .ov-years .below > :first-child {{padding-left: 38px;}} .ov-years .down {{color: {down};}} .ov-years td.ahead {{background: {c["stripe"]};}}

@media (min-width: 641px) {{.st-key-ov_chart .st-key-stock_chart {{--room: {486 + taller}px;}} .st-key-ov_chart .st-key-chart_with_moves .st-key-stock_chart {{--room: {575 + taller}px;}}}}
@media (min-width: 641px) and (max-width: 1150px) {{.st-key-ov_chart .stColumn:last-child {{flex-basis: 264px;}} .ov-side {{padding: 18px 14px 10px;}} .ov-rates li {{grid-template-columns: 148px minmax(0, 1fr) minmax(56px, auto); gap: 8px;}} .ov-tiles.ov-tiles {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .ov-tiles.ov-tiles li {{padding: 0 18px; border-left: 1px solid {c["rule"]};}} .ov-tiles.ov-tiles li:nth-child(odd) {{padding-left: 0; border: 0;}}}}
@media (max-width: 640px) {{
  .ov {{gap: 0;}} .ov-card {{padding: 16px; border-width: 1px 0 0; border-radius: 0;}} .ov-pair, .ov-pair[data-n="1"] {{grid-template-columns: minmax(0, 1fr); gap: 0;}} .ov-go {{min-height: 44px; margin-top: 4px;}}
  .st-key-ov_chart .stColumn:last-child {{display: none;}} .st-key-ov_chart > [data-testid="stHorizontalBlock"] {{gap: 0;}} .st-key-company .st-key-ov_chart .stColumn {{min-width: 100%;}}
  .st-key-group_overview :is(.st-key-block_ov-strip, :has(> .st-key-block_ov-strip)) {{display: flex;}} .st-key-company .st-key-block_ov-strip {{padding-bottom: 6px;}}
  .co-six {{grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px;}} .co-six a:nth-child(2) {{border-top: 0 !important;}}
  .ov-strip {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px 10px;}} .ov-strip div {{min-width: 0;}} .ov-strip span {{display: block; font-size: var(--small); line-height: 18px; color: {c["muted"]};}} .ov-strip b {{font-size: var(--text); font-weight: 600; line-height: 22px; white-space: nowrap; color: {c["ink"]};}}
  /* What can be drawn on the chart waits behind one press, which opens it right there. The words about a day come with the press on that day */
  .ov-tools {{position: relative; display: flex; justify-content: space-between; align-items: center; min-height: 44px; padding: 0 14px; border: 1px solid {c["edge"]}; border-radius: 12px; font-size: var(--text); font-weight: 600; color: {c["ink"]};}} .ov-tools::after {{content: "+"; font-size: var(--block-title);}} .ov-tools:has(:checked)::after {{content: "−";}}
  .ov-tools input {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}} .ov-tools:has(:focus-visible) {{outline: 2px solid {c["accent"]};}}
  .st-key-block_chart:has(.ov-tools input:not(:checked)) :is(.sty-rows, .sty-play, .sty-ask, .sty-drawn, .sty-all, .sty-note) {{display: none;}} .st-key-block_chart:has(.ov-tools input:not(:checked)) .sty-chart:not(:has(.sty-list [aria-pressed="true"])) .sty-say {{display: none;}} .st-key-block_chart .sty-chart {{min-height: 420px;}}
  .ov-three, .ov-three[data-n] {{grid-template-columns: minmax(0, 1fr); gap: 0;}} .ov-grown {{display: grid; grid-template-columns: minmax(0, 1fr) 128px; column-gap: 14px; padding: 12px 0; border-top: 1px solid {c["rule"]};}} .ov-grown:first-child {{border: 0; padding-top: 0;}} .ov-grown > * {{grid-column: 1;}} .ov-grown .lr-bars {{grid-column: 2; grid-row: 1 / 3; height: 52px;}} .ov-grown .lr-ends {{grid-column: 2; grid-row: 3; align-self: start;}} .ov-grown p {{margin-bottom: 0 !important;}}
  .ov-sells .ov-bar {{display: none;}} .ov-rates li {{grid-template-columns: 148px minmax(0, 1fr) minmax(54px, auto); gap: 8px;}}
  .ov-tiles, .ov-tiles[data-n][data-n] {{grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 14px;}} .ov-tiles[data-n][data-n] li.li, .ov-tiles[data-n][data-n] li {{padding: 0; border: 0;}}
  .ov-sides {{display: block;}} .ov-sides li {{padding: 9px 0; border-left: 0; border-top: 1px solid {c["rule"]};}} .ov-sides li:first-child {{padding-top: 0;}} .ov-lines li {{grid-template-columns: 92px minmax(0, 1fr);}}
  .ov-alerts {{flex-direction: column; border-width: 1px 0; border-radius: 0;}} .ov-alerts a {{display: flex; gap: 10px; min-height: 44px; align-items: center; padding: 8px 16px;}} .ov-alerts small {{flex: 0 0 84px;}}
  .ov-scroll {{margin: 8px -16px 10px;}} .ov-years :is(th, td):first-child {{max-width: 132px; padding-left: 16px; white-space: normal;}} .ov-years .below > :first-child {{padding-left: 26px;}}
}}
</style>"""
