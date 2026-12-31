"""Six checks for the marks that a moat leaves in a company's figures, over its last seven fiscal years. No Streamlit, network or files.

A moat is what keeps rivals from taking a company's profit. No report states it, but a company that has one keeps a lot of each sale,
earns a lot on its money and holds up in bad years, and its reports show that. worked_out() makes the checks, both when fetch_moat_rates.py
counts how such companies did later and when a stock's page shows them. page() writes them as HTML.

The rules, the count and their limits are in docs/moat-checks.md. The checks say nothing about the price of a stock.
"""

import html
from typing import NamedTuple

import numpy as np
import pandas as pd

import statement_tables as tables
from statements import YEAR

YEARS = 7
MOST = 6  # of the seven years in which a yearly rule has to hold
KEEPS = 0.15  # operating profit of sales
EARNS = 0.15  # operating profit of the money in the business
LEAST_MONEY = 0.20  # of all assets. Buying back shares can push equity, and with it the money in the business, below zero
SLIP = 0.05  # how far the margin may stand below an earlier year
FALL = 0.25  # how far operating profit may fall from one year to the next
CASH = 0.80  # free cash flow of net profit, over all seven years
SEGMENTS = 0.03  # of sales. Above it in every year, the reported operating profit leaves out costs of the whole company, as Disney's does
NO_DEBT = 0.05  # debt of sales up to which a company without a figure for interest is taken to pay none

SMALLEST = 100e6  # dollars of sales in the newest year
FEWEST_RIVALS = 8
LEAST_KNOWN = 5  # checks. With fewer the page shows nothing
OLD = 550  # days since the newest fiscal year ended
BANDS = {"few": (0, 2, "0 to 2"), "some": (3, 4, "3 or 4"), "most": (5, 6, "5 or 6")}
FIGURES = {  # name here: name in statements.parquet
    "sales": "revenue", "reported": "operatingIncome", "pretax": "pretax", "interest": "interest", "profit": "netIncome", "operating": "operatingCash",
    "spending": "capitalSpending", "assets": "assets", "equity": "equity", "debt": "debt",
}


class Check(NamedTuple):
    key: str
    title: str
    passed: bool | None  # None if the figures can't tell
    text: str = ""
    rule: str = ""


TITLES = {
    "keeps": "Keeps a Lot of Each Sale", "earns": "Earns a Lot on Its Money", "rivals": "Beats Its Rivals",
    "holds": "Holds Its Margin", "tough": "Tough in Bad Years", "cash": "Turns Profit Into Cash",
}


# ---------------------------------------------------------------- the rules


def fiscal_year(day):
    """A year that ends in January to May counts as the year before."""
    day = pd.Timestamp(day)
    return day.year if day.month >= 6 else day.year - 1


def own_profit(years):
    """Operating profit for each year, always worked out in the same way for all of them, or None if a year is missing.

    A company that reports none gets profit before tax plus interest. So does one whose reported figure is higher than that by a
    clear part of sales every single year, because it is then the sum of its divisions, before costs of the whole company."""
    interest = years["interest"].abs().where(years["interest"].notna(), np.where(years["debt"] < NO_DEBT * years["sales"], 0, np.nan))
    whole, reported = years["pretax"] + interest, years["reported"]
    if reported.isna().any():
        return whole if whole.notna().all() else None
    return whole if whole.notna().all() and ((reported - whole) / years["sales"] > SEGMENTS).all() else reported


def _in_most(ok, known):
    """True or false as soon as the known years settle it."""
    held, missed = int((ok & known).sum()), int((~ok & known).sum())
    return True if held >= MOST else False if missed > YEARS - MOST else None


def worked_out(years, middles):
    """({check: passed or None}, the yearly figures behind them), or None if the seven years can't be compared.

    years has the seven fiscal years, the oldest first, with the columns of FIGURES. middles has the middle margin of the industry for each."""
    if len(years) != YEARS or not (years["sales"] > 0).all():
        return None
    profit = own_profit(years)
    if profit is None:
        return None
    out = pd.DataFrame({"sales": years["sales"], "profit": profit, "margin": profit / years["sales"], "middle": np.asarray(middles, dtype=float)})
    money = np.maximum(years["debt"] + years["equity"], LEAST_MONEY * years["assets"])
    out["earned"] = (profit / money).where(money > 0)
    out["free"], out["net"] = years["operating"] - years["spending"], years["profit"]
    out["slip"] = out["margin"].cummax() - out["margin"]
    out["change"] = (profit / profit.shift() - 1).where(profit.shift() > 0)
    free, net = (out[name].sum() if out[name].notna().all() else np.nan for name in ("free", "net"))
    return {
        "keeps": _in_most(out["margin"] >= KEEPS, out["margin"].notna()),
        "earns": _in_most(out["earned"] >= EARNS, out["earned"].notna()),
        "rivals": _in_most(out["margin"] > out["middle"], out["middle"].notna()),
        "holds": bool(out["slip"].max() <= SLIP),
        "tough": bool((profit >= 0).all() and not (out["change"] < -FALL).any()),
        "cash": None if pd.isna(free) or pd.isna(net) else bool(net > 0 and free >= CASH * net),
    }, out


def score(passed):
    """(checks passed, checks that could be made)"""
    known = [one for one in passed.values() if one is not None]
    return sum(known), len(known)


def band_of(passed):
    return next(key for key, (low, high, _) in BANDS.items() if low <= passed <= high)


def middle_margins(margins):
    """{first digits of the SEC's industry number: {fiscal year: [middle margin, companies]}} for every group large enough.

    margins has year, industry (four digits) and margin, a row for each company and year."""
    found = {}
    for digits in (4, 3, 2):
        groups = margins.dropna(subset=["margin"]).groupby([margins["industry"].str[:digits], "year"])["margin"].agg(["median", "size"])
        for (code, year), group in groups[groups["size"] >= FEWEST_RIVALS].iterrows():
            found.setdefault(code, {})[str(year)] = [round(float(group["median"]), 4), int(group["size"])]
    return found


def middle_of(margins, industry, year):
    """(middle margin, companies, digits) of the narrowest group that is large enough. A year that wasn't counted yet takes the one before."""
    for one in (year, year - 1):
        for digits in (4, 3, 2):
            if found := margins.get(industry[:digits], {}).get(str(one)):
                return *found, digits
    return np.nan, 0, 0


# ---------------------------------------------------------------- a stock's page


class Found(NamedTuple):
    checks: list
    years: pd.DataFrame  # with the column name, such as 2026
    passed: int
    known: int
    industry: str
    rivals: int  # companies in the industry in the newest year
    exact: bool  # whether they are all in that industry, and not in ones close to it
    past: dict | None  # how companies with as many passed did


def of_stock(ticker, periods, counted, today):
    """The checks for one US stock, or None where fewer than LEAST_KNOWN can be made."""
    industry = (counted or {}).get("industry", {}).get(ticker)
    if industry is None or not len(periods):
        return None
    years = tables.pick(periods, YEAR).tail(YEARS).reset_index(drop=True)
    ends = pd.to_datetime(years["periodEnd"])
    if len(years) < YEARS or not ends.diff().dt.days.dropna().between(350, 380).all() or (today - ends.iloc[-1]).days > OLD:
        return None
    figures = pd.DataFrame({name: years[source].astype(float) * 1e6 for name, source in FIGURES.items()})
    middles = [middle_of(counted["margins"], industry, fiscal_year(end)) for end in ends]
    result = worked_out(figures, [one[0] for one in middles]) if figures["sales"].iloc[-1] >= SMALLEST else None
    if result is None:
        return None
    passed, table = result
    table["name"] = ends.dt.year.astype(str)
    held, known = score(passed)
    if known < LEAST_KNOWN:
        return None
    checks = [Check(key, title, passed[key], *_words(key, passed[key], table)) for key, title in TITLES.items()]
    return Found(checks, table, held, known, counted["names"].get(industry, ""), middles[-1][1], middles[-1][2] == 4, counted["bands"][band_of(held)] if known == len(TITLES) else None)


def _dollars(share):
    """$32, of every $100."""
    return f"{'-' if round(share * 100) < 0 else ''}${abs(round(share * 100)):,}"


def _made(before, after, values):
    """"Of every $100 it sold, it kept $24 to $33", or how much it lost and made."""
    low, high = _dollars(values.min()), _dollars(values.max())
    if low.startswith("-"):
        return f"{before.replace('Of every', 'On every')}, it " + (f"lost up to {low[1:]}" if high.startswith("-") else f"made between a loss of {low[1:]} and a profit of {high}")
    return f"{before}, it {after} {low if low == high else f'{low} to {high}'}"


def _of_years(count):
    return f"all {YEARS} years" if count == YEARS else f"{count} of {YEARS} years" if count else f"none of the {YEARS} years"


def _words(key, passed, years):
    """What its figures say, and the rule."""
    if passed is None:
        return "Its reports leave out figures that this check needs.", RULES[key]
    margin = years["margin"]
    if key == "keeps":
        text = f"{_made('Of every $100 it sold', 'kept', margin)} before interest and tax. It was $15 or more in {_of_years(int((margin >= KEEPS).sum()))}."
    elif key == "earns":
        text = f"{_made('On every $100 in the business', 'earned', years['earned'])} a year before interest and tax. It was $15 or more in {_of_years(int((years['earned'] >= EARNS).sum()))}."
    elif key == "rivals":
        text = f"It kept more of each sale than the middle company in its industry in {_of_years(int((margin > years['middle']).sum()))}."
    elif key == "holds":
        at = years["slip"].idxmax()
        best = margin.iloc[:at + 1].idxmax()
        text = "What it keeps of each sale never fell below an earlier year." if years["slip"].max() < 0.0005 else f"Its largest slip was from {margin[best] * 100:.1f}% of sales in {years['name'][best]} to {margin[at] * 100:.1f}% in {years['name'][at]}."
    elif key == "tough":
        losses, worst = years.loc[years["profit"] < 0, "name"].tolist(), years["change"].idxmin() if years["change"].notna().any() else None
        text = (
            f"It lost money on its business in {_listed(losses)}." if losses else "Its operating profit grew every year." if years["change"].min() >= 0
            else f"In its worst year, {years['name'][worst]}, operating profit fell {abs(years['change'][worst]) * 100:.0f}%."
        )
    else:
        net, free = years["net"].sum(), years["free"].sum()
        text = (
            "It made no net profit over the seven years together." if net <= 0 else "Over the seven years, more cash went out than came in, after spending on equipment." if free < 0
            else f"For every $100 of net profit over the seven years, {_dollars(free / net)} was left in cash after spending on equipment."
        )
    return text, RULES[key]


def _listed(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


RULES = {
    "keeps": "Passes if operating profit was 15% of sales or more in at least 6 of the 7 years.",
    "earns": "Passes if operating profit was 15% or more of its debt and equity together in at least 6 of the 7 years.",
    "rivals": "Passes if its operating margin was above the middle one of its industry in at least 6 of the 7 years.",
    "holds": "Passes if its operating margin was never more than 5 points below an earlier one of the 7 years.",
    "tough": "Passes if it had no operating loss, and operating profit never fell more than 25% in a year. The 7 years include 2020 and 2022.",
    "cash": "Passes if cash from the business, less spending on equipment, was at least 80% of net profit over the 7 years together.",
}
# What a moat can be made of. data/moat_types.json names up to two for each of the largest companies, see docs/moat-checks.md
KINDS = {
    "brand": ("Brands and Patents", "Buyers want this name, or rivals may not copy the product."),
    "network": ("Network Effect", "Each new user makes it more useful for the others."),
    "switch": ("Switching Costs", "Leaving costs its customers money or a lot of work."),
    "cost": ("Cost Advantage", "It can make or sell things for less than its rivals."),
    "scale": ("Efficient Scale", "It is hard to build a second one, or there is room for only a few."),
}
SAID = {True: ("yes", "Passed"), False: ("no", "Not Passed"), None: ("open", "Can't Tell")}


def headline(found):
    return f"Passes {found.passed} of {found.known} Checks"


def summary(found):
    """The answer in one or two sentences, for the short form on a phone."""
    past = found.past
    before = f" Of 100 companies that passed {past['said']}, {past['strong']} earned at least as much five years later, without a loss on the way. Of 100 that passed {past['against']}, it was {past['other']}." if past else ""
    return f"Passes {found.passed} of {found.known} checks.{before} A sign of a moat, not proof."


def _past(past):
    """How companies with as many checks passed did later, next to those that passed few."""
    if not past:
        return ""
    return (
        f'<p class="mo-past"><b>What happened to such companies before?</b> Of 100 that passed {past["said"]}, <b>{past["strong"]}</b> earned at least as much five years later, without a loss on the way.'
        f' Of 100 that passed {past["against"]}, it was {past["other"]}.' + "</p>"
    )


def _bars(names, values, write):
    top = max(max(values), 0) or 1
    return '<div class="an-years">' + "".join(f"<div><b>{write(value)}</b><em style=\"height:{max(value, 0) / top * 84 + 2:.0f}px\"></em>{name}</div>" for name, value in zip(names, values)) + "</div>"


def _percent(value):
    return "n/a" if pd.isna(value) else f"{value * 100:.1f}%"


def _short(value):
    size, unit = (1e9, "B") if abs(value) >= 1e9 else (1e6, "M")
    return f"{'-' if value < 0 else ''}${abs(value) / size:,.{1 if abs(value) / size < 100 else 0}f}{unit}"


def _proof(check, found):
    years = found.years
    if check.passed is None:
        return ""
    if check.key == "rivals":
        rows = "".join(f"<tr><td>{name}</td><td>{_percent(margin)}</td><td>{_percent(middle)}</td></tr>" for name, margin, middle in zip(years["name"], years["margin"], years["middle"]))
        return f'<table class="an-word"><tr><th>Year</th><th>This Company Keeps</th><th>Middle Company</th></tr>{rows}</table><p>Its industry in the SEC\'s list: {html.escape(found.industry)}. Compared with {found.rivals} US companies {"in it" if found.exact else "in it and in industries close to it"}, with sales of $100 million or more.</p>'
    if check.key == "cash":
        return f'<div class="an-numbers"><div><b>{_short(years["net"].sum())}</b>net profit in seven years</div><div><b>{_short(years["free"].sum())}</b>cash left after spending on equipment</div></div>'
    if check.key == "tough":
        return "<p class=\"an-lead\">Operating profit</p>" + _bars(years["name"], years["profit"], _short)
    kept = years["earned"] if check.key == "earns" else years["margin"]
    if kept.isna().any():
        return ""
    return f'<p class="an-lead">{"Operating profit for every $100 of debt and equity" if check.key == "earns" else "Operating profit for every $100 of sales"}</p>' + _bars(years["name"], kept, _dollars)


def _types(types):
    """What kind of moat its yearly report points to, with a fact for each, or "" for a company whose report wasn't read."""
    if not types:
        return ""
    rows = "".join(f'<li><h3>{KINDS[one["kind"]][0]}</h3><p><span>{KINDS[one["kind"]][1]}</span> {html.escape(one["text"])}</p></li>' for one in types["types"])
    filed = pd.Timestamp(types["filed"])
    source = f'<a href="{html.escape(types["report"])}" target="_blank" rel="noopener">yearly report of {filed:%B} {filed.day}, {filed.year}</a>'
    return (
        f'<h3 class="mo-part">What Could Protect It</h3>{f"<ul class=mo-kinds>{rows}</ul>" if rows else "<p class=mo-none>No kind of moat clearly stands out in its yearly report.</p>"}'
        f'<p class="mo-note">Our reading of its {source}. Others may judge it differently.</p><h3 class="mo-part">What Its Figures Show</h3>'
    )


def page(found, proofs=True, types=None):
    """The checks as HTML, below the kinds of moat if there are any. Without proofs, as a visitor without an account sees them, the yearly figures are left out."""
    marks = "".join(f'<i class="{SAID[one.passed][0]}"></i>' for one in sorted(found.checks, key=lambda one: (one.passed is not True, one.passed is None)))
    lines = []
    for one in found.checks:
        kind, said = SAID[one.passed]
        line = f'<h3>{one.title}</h3><span class="mo-said {kind}">{said}</span><p>{html.escape(one.text)}</p>'
        lines.append(f'<details><summary>{line}<i aria-hidden="true"></i></summary><div class="an-proof">{_proof(one, found)}<p class="an-source">{one.rule}</p></div></details>' if proofs else f'<div class="mo-line">{line}</div>')
    span = f"{found.years['name'].iloc[0]} to {found.years['name'].iloc[-1]}"
    return (
        f'{_types(types)}<div class="mo-top"><div><b class="mo-score">{headline(found)}</b><span class="mo-marks" aria-hidden="true">{marks}</span></div>{_past(found.past)}</div><div class="an mo">{"".join(lines)}</div>'
        f'<p class="mo-note">From its yearly reports to the SEC, fiscal years {span}. These are marks of a moat, not proof of one, and they say nothing about whether the stock is cheap.{" The count of the past covers US companies from 2015 to 2025, also those that went bankrupt, but not those that were bought." if found.past else ""}</p>'
    )


def style(c):
    """Added to answers.style(), whose lines and bars this uses. The names say .an.mo, as the block after this one brings those styles again."""
    return f"""<style>
    .mo-top {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 10px 40px; align-items: center; margin: 4px 0 14px; padding: 14px 18px; border-radius: 12px; background: {c["tint"]}; color: {c["ink"]};}}
    .mo-score {{display: block; font-size: var(--number); font-weight: 700; line-height: 34px; letter-spacing: -.02em; white-space: nowrap;}}
    .mo-marks {{display: flex; gap: 4px; margin-top: 6px;}} .mo-marks i {{flex: 1; height: 8px; border-radius: 4px; background: {c["up"]};}}
    .mo-marks i:is(.no, .open) {{background: none; box-shadow: inset 0 0 0 1.5px {c["edge"]};}}
    .mo-past, .mo-note {{margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 24px;}} .mo-past b {{font-weight: 600;}}
    .mo-note {{margin-top: 12px !important; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
    .mo-part {{margin: 20px 0 8px !important; padding: 0 !important; font-size: var(--text); font-weight: 600; line-height: 24px; color: {c["ink"]};}} .mo-part:first-child {{margin-top: 4px !important;}}
    .mo-kinds {{display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; margin: 0 !important; padding: 0 !important; list-style: none;}}
    .mo-kinds li {{margin: 0; padding: 14px 18px; border-radius: 12px; border: 1px solid {c["edge"]};}}
    .mo-kinds h3 {{margin: 0; padding: 0; font-size: var(--text); font-weight: 600; line-height: 24px; color: {c["ink"]};}}
    .mo-kinds p, .mo-none {{margin: 2px 0 0 !important; font-size: var(--text); line-height: 23px; text-wrap: pretty; color: {c["ink"]};}} .mo-kinds span, .mo-none {{color: {c["muted"]};}} .mo-kinds span {{display: block;}} .mo-note a {{color: {c["accent"]};}}
    .an.mo summary, .mo-line {{grid-template-columns: 13rem 6.6rem minmax(0, 1fr) 20px; gap: 4px 20px;}} .an.mo h3, .an.mo summary:hover h3 {{color: {c["ink"]};}}
    .mo-line {{display: grid; padding: 15px 0; border-top: 1px solid {c["rule"]};}} .mo-line:first-child {{border-top: 0;}}
    .mo-said {{font-size: var(--text); line-height: 24px; font-weight: 500; white-space: nowrap; color: {c["muted"]};}} .mo-said.yes {{color: {c["up"]};}} .mo-said.no {{color: {c["watch"]};}}
    .an.mo .an-proof {{margin-left: 22.1rem;}} .an.mo .an-years em {{background: {c["mark"]};}} .an.mo .an-lead {{margin: 0 0 8px;}}
    @media (max-width: 640px) {{
      .mo-top {{grid-template-columns: minmax(0, 1fr); padding: 14px 16px;}} .mo-kinds {{grid-template-columns: minmax(0, 1fr); gap: 8px;}} .mo-kinds li {{padding: 10px 14px;}}
      .an.mo summary, .mo-line {{grid-template-columns: minmax(0, 1fr) auto 20px; gap: 2px 10px; padding: 13px 0;}} .mo-line {{grid-template-columns: minmax(0, 1fr) auto;}}
      .an.mo summary p, .mo-line p {{grid-column: 1 / -1; grid-row: 2;}} .an.mo summary > i {{grid-column: 3; grid-row: 1;}}
      .an.mo .an-proof {{margin-left: 0;}} .an.mo .an-years {{gap: 4px;}}
    }}
    </style>"""
