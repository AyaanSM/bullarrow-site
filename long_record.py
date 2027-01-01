"""A company's sales, profit and debt since computer-readable filings began, and the figures it changed later.

The figures come from the yearly table of company_database.py. shown() picks what to say, page() writes it as HTML.
"""

import html

import numpy as np
import pandas as pd

import stock_lines

LEAST_YEARS = 8  # below this the ordinary tables show as much
SHOWN = {"sales": "Sales", "netIncome": "Net Profit", "debt": "Loans and Bonds"}
CHANGED = ("sales", "netIncome")
CLEAR = 0.05  # a later change of a figure below this isn't worth a line
SAME = 0.02  # how far apart a figure may be here and in the page's statements
BROKEN = 0.10  # sales changed later by more than this can't be compared over the whole time
LONG, TEN_YEARS = 13, 3670  # years of a record whose past ten are told as well, and the days in those ten
HEIGHT = 96  # pixels of the bars


def money(value):
    if value == 0:
        return "$0"
    size, word = next(((size, word) for size, word in ((1e12, "T"), (1e9, "B"), (1e6, "M")) if abs(value) >= size), (1e3, "K"))
    number = abs(value) / size
    return f"{'−' if value < 0 else ''}${number:,.{0 if number >= 100 else 1}f}{word}"


def _years_apart(days):
    return round((days.iloc[-1] - days.iloc[0]).days / 365.25)


def sentence(name, years, basis=None):
    """What one figure did over the whole time, in words. years has yearEnd and value, oldest first, without blanks. basis is the
    last year whose sales a later report changed a lot: only from there on are the years counted the same way."""
    values, first = years["value"], years["yearEnd"].iloc[0].year
    if name == "debt":
        if values.iloc[-1] == 0:
            return "None on its balance sheet today." if values.max() > 0 else f"None on its balance sheet since {first}."
        most = years.loc[values.idxmax()]
        if most["yearEnd"] == years["yearEnd"].iloc[-1]:
            return f"The highest since {first}."
        return f"Highest in {most['yearEnd'].year}, at {money(most['value'])}."
    if name == "netIncome":
        losses = int((values < 0).sum())
        return f"A profit in every year since {first}." if not losses else f"A loss in {losses} of {len(values)} years."
    if basis is not None:
        years = years[years["yearEnd"] >= basis]
        values, first = years["value"], basis.year
        if len(years) < LEAST_YEARS:
            return "It later changed past sales by a lot, so growth over the whole time can't be measured fairly."
    steps = years[(years["yearEnd"].diff().dt.days.between(330, 400))]
    fell = int((values.diff().loc[steps.index] < 0).sum())
    span = _years_apart(years["yearEnd"])
    down = f"Fell in {fell} of {len(steps)} years." if fell else f"Rose in each of {len(steps)} years."
    if values.iloc[0] <= 0 or values.iloc[-1] <= 0 or not span:
        return down
    speed = (values.iloc[-1] / values.iloc[0]) ** (1 / span) - 1
    return f"{'Grew' if speed >= 0 else 'Shrank'} {abs(speed):.0%} a year since {first}{_lately(years, span, speed)}. {down}"


def _lately(years, span, speed):
    """The past ten years, where a long record grew at another speed than that. Its first years would hide it."""
    recent = years[(years["yearEnd"].iloc[-1] - years["yearEnd"]).dt.days <= TEN_YEARS]
    apart = _years_apart(recent["yearEnd"])
    if span < LONG or apart != 10 or recent["value"].iloc[0] <= 0:
        return ""
    now = (recent["value"].iloc[-1] / recent["value"].iloc[0]) ** (1 / apart) - 1
    if abs(round(now, 2) - round(speed, 2)) < 0.03 - 1e-9:
        return ""
    return f", and {'' if (now >= 0) == (speed >= 0) else 'grew ' if now >= 0 else 'shrank '}{abs(now):.0%} a year over the past ten"


def story(name, years, basis=None):
    """(the sentence above a figure's bars, a second one below them or nothing, the year that they are about or None). See sentence() for what is given."""
    said = sentence(name, years, basis)
    if name == "debt":
        most = years.loc[years["value"].idxmax(), "yearEnd"].year
        whole = {"None on": "It has no loans or bonds on", "The highest": "Loans and bonds are the highest", "Highest in": "Loans and bonds were highest in"}
        begin = next(begin for begin in whole if said.startswith(begin))
        return whole[begin] + said[len(begin):], "", None if begin == "None on" else most
    if name == "netIncome":
        worst = years.loc[years["value"].idxmin()]
        if said.startswith("A profit"):
            return f"It made {said[0].lower()}{said[1:]}", f"The smallest was {money(worst['value'])}, in {worst['yearEnd'].year}." if worst["value"] else "", worst["yearEnd"].year if worst["value"] else None
        lost = int((years["value"] < 0).sum())
        return f"It made {said[0].lower()}{said[1:]}", f"{'The largest' if lost > 1 else 'It'} was {money(-worst['value'])}, in {worst['yearEnd'].year}.", worst["yearEnd"].year
    if said.startswith("It later changed"):
        return "Its reports later changed past sales by a lot.", "So growth over the whole time can't be measured fairly.", None
    first, _, second = said.partition(". ")
    if not second:
        return f"Sales {first[0].lower()}{first[1:]}", "", None
    if first.startswith("Shrank") and second.startswith("Rose"):
        second = ""  # it shrank in a time without figures
    counted = years if basis is None else years[years["yearEnd"] >= basis]
    moves = (counted["value"] / counted["value"].shift() - 1)[counted["yearEnd"].diff().dt.days.between(330, 400) & (counted["value"].shift() > 0)]
    if not len(moves) or moves.min() > -CLEAR:
        return f"Sales {first[0].lower()}{first[1:]}.", second, None
    worst = counted.at[moves.idxmin(), "yearEnd"].year
    once = second.startswith("Fell in 1 of")
    return f"Sales {first[0].lower()}{first[1:]}.", f"{second[:-1]}{':' if once else ', most in'} {worst}, by {-moves.min():.0%}.", worst


def changed(table, name):
    """Which years of a figure a later report changed clearly."""
    first, now = table[f"{name}First"], table[name]
    return first.notna() & now.notna() & ((now - first).abs() > CLEAR * first.abs())


def _bars(table, name, told=None):
    values = table[name].to_numpy(dtype=float)
    top, bottom = max(0, np.nanmax(values)), min(0, np.nanmin(values))
    size = (top - bottom) or 1
    bars = []
    for end, value in zip(table["yearEnd"], values):
        if np.isnan(value):
            bars.append(f'<i class="gap" title="{end:%b %Y}: not clear from its reports"></i>')
            continue
        high, low = (top - max(value, 0)) / size, (top - min(value, 0)) / size
        bars.append(f'<i class="{"below" if value < 0 else ""}{" told" if end.year == told else ""}" title="{end:%b %Y}: {money(value)}"><b style="top: min({high:.1%}, 100% - 2px); height: max(2px, {low - high:.1%})"></b></i>')
    return f'<div class="lr-bars{" lr-one" if told else ""}" aria-hidden="true">{"".join(bars)}</div><div class="lr-ends"><span>{table["yearEnd"].iloc[0].year}</span><span>{table["yearEnd"].iloc[-1].year}</span></div>'


def _every_year(table, names):
    marks = {name: changed(table, name) for name in names if name in CHANGED}

    def cell(at, name):
        value = table.at[at, name]
        if pd.isna(value):
            return "<td>n/a</td>"
        before = f'<small>first {money(table.at[at, f"{name}First"])}</small>' if name in marks and marks[name][at] else ""
        return f"<td>{money(value)}{before}</td>"

    heads = "".join(f'<th scope="col">{table.at[at, "yearEnd"]:%b %Y}</th>' for at in table.index)
    lines = "".join(f'<tr><th scope="row">{SHOWN[name]}</th>{"".join(cell(at, name) for at in table.index)}</tr>' for name in names)
    return f'<div class="co-table lr-table" tabindex="0"><table><thead><tr><th scope="col">Year to</th>{heads}</tr></thead><tbody>{lines}</tbody></table></div>'


def _agrees(table, statements, name):
    """Whether a figure is the same here and in the statements on the same page, for the years that both have."""
    column = {"sales": "revenue"}.get(name, name)
    if column not in statements or not len(statements):
        return True
    ours = pd.Series(table[name].to_numpy(dtype=float) / 1e6, pd.to_datetime(table["yearEnd"]))
    theirs = pd.Series(statements[column].to_numpy(dtype=float), pd.to_datetime(statements["periodEnd"]))
    both = pd.concat([ours[~ours.index.duplicated()], theirs[~theirs.index.duplicated()]], axis=1, join="inner").dropna()
    return bool(((both[0] - both[1]).abs() <= SAME * both[1].abs() + 1).all())


def _with_newer(table, statements):
    """The table with the years after its last one taken from the statements, because it is built less often than they are."""
    if not len(table) or not len(statements):
        return table
    days = pd.to_datetime(statements["periodEnd"])
    newer = statements[days > table["yearEnd"].iloc[-1] + pd.Timedelta(days=300)]
    if not len(newer):
        return table
    figures = {name: newer[column].to_numpy(dtype=float) * 1e6 if column in newer else np.nan for name, column in (("sales", "revenue"), ("netIncome", "netIncome"), ("debt", "debt"))}
    rows = pd.DataFrame({"yearEnd": days[newer.index], "bank": table["bank"].iloc[-1], **figures, "salesFirst": figures["sales"], "netIncomeFirst": figures["netIncome"]})
    return pd.concat([table, rows], ignore_index=True)


def page(table, statements):
    """The HTML of the tab: what parts() gives, and on a phone the years behind a button."""
    cards, note, years = parts(table, statements)
    return f'{cards}<div class="co-rest">{note}{years}</div>{stock_lines.more("Show Every Year")}' if cards else ""


def parts(table, statements):
    """(the cards with bars, a note, the table with every year) as HTML, or three empty texts for a company whose past is too short. table has its years, oldest first,
    and statements the years that the page's other tabs show, in millions. A figure that differs between the two is left out."""
    table = _with_newer(table.reset_index(drop=True), statements)
    names = [name for name in SHOWN if table[name].notna().sum() >= LEAST_YEARS and not (name == "debt" and table["bank"].any()) and _agrees(table, statements, name)]
    if len(table) < LEAST_YEARS or not {"sales", "netIncome"} & set(names):
        return "", "", ""
    cards = []
    for name in names:
        years = table[["yearEnd", name]].dropna().rename(columns={name: "value"}).reset_index(drop=True)
        last = years.iloc[-1]
        when = "" if last["yearEnd"] == table["yearEnd"].iloc[-1] else f" in {last['yearEnd'].year}"
        broken = table["yearEnd"][(table["sales"] - table["salesFirst"]).abs() > BROKEN * table["salesFirst"].abs()] if name == "sales" else []
        head, more, told = story(name, years, max(broken, default=None))
        cards.append(f'<div class="lr-card"><h3>{html.escape(head)}</h3><p class="lr-now">{SHOWN[name]}: <b>{money(last["value"])}</b>{when}</p>{_bars(table, name, told)}<p>{html.escape(more)}</p></div>')
    count = sum(int(changed(table, name).sum()) for name in names if name in CHANGED)
    note = (
        f"{count} of these figures {'was' if count == 1 else 'were'} changed by more than {CLEAR:.0%} in a later report, often because it sold a business or an accounting rule changed. The table shows what it first reported."
        if count else f"No sales or profit figure here was changed by more than {CLEAR:.0%} in a later report."
    )
    return f'<div class="lr-cards">{"".join(cards)}</div>', f'<p class="lr-note">{note}</p>', _every_year(table, names)


def style(c):
    """The styles, with the site's colors."""
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    return f"""<style>
.lr-cards {{display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.5rem;}}
.lr-cards {{grid-template-rows: auto auto auto auto auto;}} .lr-card {{display: grid; grid-row: span 5; grid-template-rows: subgrid; row-gap: 0;}}
.lr-card h3 {{font-size: var(--block-title); font-weight: 600; line-height: 1.35; margin: 0; padding: 0; text-wrap: balance;}}
.lr-card p {{font-size: var(--text); line-height: 1.5; margin: .5rem 0 0;}}
.lr-card .lr-now {{margin: .25rem 0 .7rem; color: {c["muted"]};}} .lr-now b {{font-weight: 600; color: {c["ink"]};}}
.lr-one i:not(.told, .below) b {{opacity: .38;}}  /* the year that the sentence names stands out */
.lr-bars {{display: flex; gap: 3px; height: {HEIGHT}px;}}
.lr-bars i {{flex: 1; position: relative;}}
.lr-bars b {{position: absolute; left: 0; right: 0; border-radius: 2px; background: {c["mark"]};}}
.lr-bars .below b {{background: {down};}}
.lr-bars .gap {{border-bottom: 2px dotted {c["muted"]};}}
.lr-ends {{display: flex; justify-content: space-between; font-size: var(--small); color: {c["muted"]}; margin-top: .25rem;}}
.lr-note {{font-size: var(--text); line-height: 1.5; margin: 1.25rem 0 0; color: {c["muted"]};}}
.lr-table {{margin-top: 1rem !important;}}
.lr-table small {{display: block; font-size: var(--small); color: {c["muted"]};}}
@media (max-width: 640px) {{
  .lr-cards {{grid-template-columns: 1fr; grid-template-rows: none; gap: 1.4rem;}} .lr-bars {{height: 44px;}}
  .lr-card {{display: block;}} .lr-card > p:last-child:empty {{display: none;}} .lr-card > p:last-child {{margin-top: .2rem;}}
}}
</style>"""
