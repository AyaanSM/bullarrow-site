"""The page Is This Growth Realistic? Only drawing happens here: growth_odds.py has the counts and docs/growth-odds.md the rules."""

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import growth_odds as odds
import home_stories
import tool_data as data
import tool_look

TITLE = "Is This Growth Realistic?"
LEAD = "Enter the growth you expect. See how often companies like it really did it."
START = ("NVDA", 20, 5)  # the company, percent and years of the first visit
FIRST = 3  # companies in view, the others open with a press
SALES, PROFIT = "Sales", "Profit"
KINDS = {SALES: odds.SALES, PROFIT: odds.PROFIT}
SOURCE = "Yearly reports to the SEC, starts from 2009 on, results up to 2025"


def draw_style(c):
    st.html(f"""<style>
    .st-key-gr_ask {{display: grid !important; grid-template-columns: minmax(0, 1.5fr) minmax(0, .8fr) auto auto; gap: .9rem 1.4rem; align-items: start;}} .st-key-gr_ask > * {{width: auto !important; min-width: 0;}}
    .st-key-gr_ask label p {{white-space: nowrap;}} .st-key-gr_ask button {{min-height: 2.45rem;}} .st-key-gr_ask [class*="st-key-tl_pills"] [data-testid="stButtonGroup"] > div {{padding-right: 0; mask-image: none;}}
    .gr {{color: {c['ink']}; font-size: var(--text); line-height: 1.5;}} .gr :is(p, h2, h3) {{margin: 0; padding: 0;}} .gr small, .gr .gr-small {{color: {c['muted']}; font-size: var(--small); line-height: 1.45;}} .gr b {{font-weight: 600;}} .gr a {{color: {c['link']}; text-decoration: underline; text-underline-offset: 3px;}}
    .gr-main {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.4rem 3.5rem; margin-top: 1rem; padding-top: 1.4rem; border-top: 1px solid {c['line']};}}
    .gr-main h2 {{font-size: var(--number); font-weight: 700; line-height: 1.25; text-wrap: balance;}} .gr-top p {{margin-top: .6rem;}} .gr-top p b {{display: block; font-size: var(--opening); font-weight: 700; line-height: 1.2; font-variant-numeric: tabular-nums;}} .gr-means {{grid-column: 1 / 3; display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: .9rem 2rem; padding-top: 1.1rem; border-top: 1px solid {c['rule']}; line-height: 1.45;}}
    .gr-dots {{display: grid; grid-template-columns: repeat(20, 1fr); gap: 5px;}} .gr-dots i, .gr-key i {{aspect-ratio: 1; border-radius: 4px; border: 1.5px solid {c['bars']}; background: {c['bars']};}} .gr i.did {{background: {c['accent']}; border-color: {c['accent']};}} .gr i.gone {{background: none; border-style: dashed; border-color: {c['herd']};}}
    .gr-means p > b:first-child {{display: block;}} .gr-key {{display: grid; gap: .5rem; margin: 1.1rem 0 0 !important; padding: 0 !important; list-style: none; font-size: var(--text);}} .gr-key li {{display: grid; grid-template-columns: 1rem 1fr auto; gap: .7rem; align-items: center; margin: 0; padding: 0; line-height: 1.4;}} .gr-key b {{font-variant-numeric: tabular-nums;}}
    .gr-rows {{display: grid; gap: .1rem; margin: 0; padding: 0;}} .gr-rows > div {{display: grid; grid-template-columns: 9.5rem minmax(0, 1fr) 3.2rem; gap: .9rem; align-items: center; min-height: 2.1rem; font-size: var(--table); font-variant-numeric: tabular-nums;}} .gr-rows > div > span:last-child {{text-align: right;}}
    .gr-rows i {{display: block; height: 14px; min-width: 3px; width: var(--w); border-radius: 0 4px 4px 0; background: {c['bars']};}} .gr-rows i.none {{visibility: hidden;}} .gr-rows > div:has(em) {{padding: .3rem 0;}} .gr-rows .own i {{background: {c['accent']};}} .gr-rows .own {{font-weight: 600;}} .gr-rows .out i {{background: none; border: 1.5px dashed {c['herd']};}} .gr-rows em {{display: block; color: {c['muted']}; font-size: var(--small); font-style: normal; font-weight: 400; line-height: 1.3;}}
    .gr-say {{margin: 0 0 .9rem !important; max-width: 46em;}} .gr p.gr-more {{margin-top: .9rem; padding-top: .9rem; border-top: 1px solid {c['rule']};}}
    .gr-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.1rem;}}
    .gr-did {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .gr-did :is(th, td) {{padding: .6rem 0 .6rem 1rem; border: 0; border-bottom: 1px solid {c['rule']}; background: none; color: {c['ink']}; text-align: right; font-weight: 400; line-height: 1.35;}} .gr-did thead th {{color: {c['muted']}; font-size: var(--small);}} .gr-did :is(th, td):first-child {{padding-left: 0; text-align: left;}} .gr-did tbody tr:last-child > * {{border-bottom: 0;}}
    .gr-did th:first-child {{width: 36%; hyphens: auto; overflow-wrap: anywhere;}} .gr-did a {{text-decoration: none; font-weight: 600;}} .gr-did a:hover {{text-decoration: underline;}} .gr-did small {{display: block; white-space: nowrap;}}
    .gr-rest summary {{display: flex; align-items: center; justify-content: center; min-height: 2.75rem; border-top: 1px solid {c['rule']}; font-weight: 600; cursor: pointer; list-style: none;}} .gr-rest summary::-webkit-details-marker, .gr-rest[open] summary, .gr-rest thead {{display: none;}}
    .gr-did {{table-layout: fixed;}}
    .gr-limits {{display: grid; gap: .5rem; max-width: 62em;}} .gr-limits h3 {{margin-top: .3rem; font-size: var(--text); font-weight: 600; line-height: 1.4;}} .gr-limits ul {{display: grid; gap: .25rem; margin: 0; padding: 0 0 0 1.2rem;}} .gr-limits li {{margin: 0; padding: 0;}}
    @media (max-width: 900px) {{.gr-two {{grid-template-columns: minmax(0, 1fr);}} .st-key-gr_ask {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}}}}
    @media (max-width: 640px) {{
      .st-key-gr_ask {{grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: .7rem .8rem;}} .st-key-gr_ask :is(input:not([type="range"]), select, .finder, .field) {{height: 2.75rem; min-height: 0;}}
      .st-key-gr_ask button {{min-height: 2.75rem !important; padding: .3rem .6rem !important;}} .st-key-gr_ask label {{font-size: var(--small); white-space: nowrap; min-height: 1.3rem;}} .gr-main {{grid-template-columns: minmax(0, 1fr); gap: 1rem; margin-top: .8rem; padding-top: 1rem;}} .gr-means {{grid-column: auto; grid-template-columns: minmax(0, 1fr); gap: .55rem;}} .gr-dots {{gap: 4px;}} .gr-dots i {{border-radius: 3px;}} .gr-key {{gap: .25rem; margin-top: .8rem !important; font-size: var(--table);}}
      .gr-rows > div {{grid-template-columns: 7.8rem minmax(0, 1fr) 2rem; gap: .6rem;}} .gr-did :is(th, td) {{padding-left: .4rem;}} .gr-did th:first-child {{width: 39%;}} .gr-did th:last-child {{width: 17%;}} .gr-did a {{display: inline-flex; align-items: center; min-height: 2.75rem;}}
    }}
    </style>""")


def _write(text):
    return html.escape(str(text).replace("'", "’"))


def money(amount):
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if amount >= size:
            value = amount / size
            return f"${value:,.{0 if value >= 100 and size < 1e12 else 1}f}".removesuffix(".0") + f"\u00a0{word}"
    return f"${amount:,.0f}"


def short(amount):
    return money(amount).replace("\u00a0", " ").replace(" trillion", "T").replace(" billion", "B").replace(" million", "M")


def month(when):
    return f"{pd.Timestamp(when + '-01'):%b %Y}"


def fitting(table):
    """The stocks whose company the counts can speak for."""
    return table[~table["sector"].isin(odds.LEFT_OUT) & (table["totalRevenue"] >= odds.SIZES[0][1])]


def asked(table):
    """What the address asks for, or the first visit's example: (ticker, percent, years, kind)."""
    said = st.query_params
    ticker = said.get("company", START[0]).upper()
    def whole(name, fallback, low, high):
        try:
            return min(max(round(float(said.get(name, fallback))), low), high)
        except (ValueError, OverflowError):
            return fallback
    years = whole("years", START[2], 1, 99)
    return ticker if ticker in table.index else START[0], whole("growth", START[1], odds.LEAST, odds.MOST), years if years in odds.YEARS else START[2], PROFIT if said.get("of") == odds.PROFIT else SALES


def people(count):
    return "company" if count == 1 else "companies"


WAS = {"<5": "had grown less than 5% a year before", "5-15": "had grown 5% to 15% a year before", "15-30": "had grown 15% to 30% a year before", "30+": "had grown 30% or more a year before"}


def whom(what, years, size, own, start="companies"):
    """The companies that this one is held against, in words."""
    return f"{start} with more than $10 billion in sales that {WAS[own]}" if own and size in odds.TOP else f"{start} with {odds.group_name(what, years, size)} in sales" + (f" that {WAS[own]}" if own else "")


def main_html(name, row, what, growth, years, amount, counted, like, size, own, estimate, today):
    """The answer: how many of 100 did it, of the companies that were like this one. counted has all of its size, like those with a past like its own,
    or the same if own, the key of its past growth, is None."""
    results = odds.results(like, growth)
    value = odds.share(results[0], like["n"])
    number, squares = odds.in_100(value), odds.squares(results)
    kind = "sales" if what == odds.SALES else "profit"
    goal = amount * (1 + growth / 100) ** years
    said = [("What It Takes", f"{_write(name)} would need {kind} of <b>{money(goal)}</b>, up from {money(amount)} now.")]
    if what == odds.SALES:
        parts = [f"{row[column]:.0%} over the past {words}" for column, words in (("revenueGrowth3y", "three years"), ("revenueGrowth5y", "five")) if pd.notna(row.get(column))]
        if parts:
            said.append(("Its Past", f"Sales grew {' and '.join(parts).replace(' over', ' a year over', 1)}."))
        if estimate:
            left = years - (estimate[1] - today).days / 365.25
            after = (goal / estimate[0]) ** (1 / left) - 1
            said.append(("What Analysts Expect", f"{money(estimate[0])} for the year to {estimate[1]:%B %Y}. " + (f"From there it would take {after:.0%} a year until {today.year + years}." if after >= .005 else "That is already more.")))
    else:
        said.append(("Why Only by Size", "Profit growth jumps from year to year, so we compare only companies of the same size."))
    if own:
        all_ = odds.in_100(odds.share(counted["did"][growth], counted["n"]))
        said.append(("Whatever Their Past", f"Of all companies with {odds.group_name(what, years, size)} in sales, {all_.lower()} in 100 did it."))
    even = ", Even for Fast Growers" if own in ("15-30", "30+") and value < 20 else ""
    dots = "".join(f'<i class="{kind_}"></i>' * count for kind_, count in zip(("did", "", "gone"), squares))
    key = "".join(f'<li><i class="{kind_}"></i><span>{words}</span><b>{count}</b></li>' for kind_, words, count in zip(("did", "", "gone"), ("Did it", "Grew slower or shrank", "Stopped reporting: bought, bankrupt or left"), (number, *squares[1:])))
    return f"""<div class="gr gr-main"><div class="gr-top"><h2>{growth}% a Year for {years} Years Is {odds.word(value)}{even}</h2><p><b>{number} in 100</b> {whom(what, years, size, own)} did it.</p></div>
    <div class="gr-pic"><div class="gr-dots" role="img" aria-label="Of 100, {number} did it, {squares[1]} grew slower or shrank and {squares[2]} stopped reporting">{dots}</div><ul class="gr-key">{key}</ul></div>
    <div class="gr-means">{"".join(f"<p><b>{title}</b>{text}</p>" for title, text in said)}</div></div>"""


def expected(estimate, today):
    """What analysts expect of the next year but one: (sales, the day it ends), or None."""
    if estimate is None or not pd.notna(estimate.get("nextSales")) or not pd.notna(estimate.get("nextEnd")):
        return None
    end = pd.Timestamp(estimate["nextEnd"])
    return (float(estimate["nextSales"]), end) if 0 < (end - today).days < 900 else None


def rows_html(rows):
    """Bars that all start on one line. rows holds (name, small words, out of 100, class)."""
    most = max(value for _, _, value, _ in rows) or 1
    return '<div class="gr-rows">' + "".join(f'<div class="{kind}"><span>{name}{f"<em>{small}</em>" if small else ""}</span><i style="--w: {100 * value / most:.1f}%"{"" if value else ' class="none"'}></i><span>{"&lt;1" if 0 < value < .95 else f"{value:.0f}"}</span></div>' for name, small, value, kind in rows) + "</div>"


def speeds_html(counted, growth):
    rows = []
    for low, high, cases in odds.speeds(counted):
        name = "Shrank" if low is None else f"{low}% or More" if high is None else f"{low}% to {high}%"
        mine = low is not None and low <= growth and (high is None or growth < high)
        rows.append((name, "Your number" if mine else "", odds.share(cases, counted["n"]), "own" if mine else ""))
    rows.append(("Stopped Reporting", "Bought, bankrupt or left", odds.share(counted["gone"], counted["n"]), "out"))
    middle = usual(counted)
    say = f'<p class="gr-say">Half of those still reporting grew less than {middle + 1}% a year.</p>' if middle is not None else '<p class="gr-say">More than half of those still reporting shrank.</p>'
    return say + rows_html(rows)


def usual(counted):
    """The speed that half of those still there stayed under, in whole percent, or None if half of them shrank."""
    there = counted["n"] - counted["gone"]
    return next((x for x in range(odds.MOST) if counted["did"][x] >= there / 2 > counted["did"][x + 1]), None)


def changed_html(counted, growth, size):
    early, late = counted["then"]
    first, last = (odds.in_100(odds.share(part[3][growth], part[2])).lower() for part in (early, late))
    return f'<p class="gr-more"><b>{"It hasn’t changed much." if abs(odds.share(early[3][growth], early[2]) - odds.share(late[3][growth], late[2])) < 3 else "It has changed."}</b> Of all companies with {size} in sales that started from {early[0]} to {early[1]}, {first} in 100 did it. Of those from {late[0]} to {late[1]}, it was {last}.</p>'


def past_html(counted, growth, own, what, size, profit):
    """profit is the same size's counts of profit, for one sentence beside those of sales."""
    found = odds.pasts(counted, growth)
    if len(found) < 2:
        return ""
    slow, fast = found[0][2], found[-1][2]
    if fast > slow * 1.3 and fast - slow >= 2:
        say = "Those that had grown fast before did it more often" + (", but most of them still didn’t." if fast < 50 else ".")
    else:
        say = "Fast growth before made little difference."
    rows = [(title, f"{firms} companies", share, "own" if key == own else "") for key, title, share, _, firms in found]
    other = ""
    gains = odds.pasts(profit, growth) if what == odds.SALES else []
    if len(gains) > 1:
        low, high = gains[0][2], gains[-1][2]
        if gains[-1][0] == "30+" and gains[0][0] == "<5" and abs(high - low) < 4:
            other = f'<p class="gr-more"><b>Profit is different.</b> Whether it had grown fast or slowly before, about {(low + high) / 2:.0f} in 100 grew it {growth}% a year or more.</p>'
    return f'<p class="gr-say">{say}</p>{rows_html(rows)}{other}{changed_html(counted, growth, size)}'


def table_html(head, rows):
    """The first few rows, the others open with a press."""
    head = f'<thead><tr>{"".join(f"<th>{name}</th>" for name in head)}</tr></thead>'
    rest = f'<details class="gr-rest"><summary>Show {len(rows) - FIRST} More</summary><table class="gr-did">{head}<tbody>{"".join(rows[FIRST:])}</tbody></table></details>' if len(rows) > FIRST else ""
    return f'<table class="gr-did">{head}<tbody>{"".join(rows[:FIRST])}</tbody></table>{rest}'


def company_html(ticker, stocks):
    return f'<th scope="row"><a href="stock?stock={quote(ticker)}" target="_self">{_write(home_stories.short_name(stocks["company"][ticker]))}</a></th>'


def percent(value):
    return f"{value:.0%}".replace("-", "−")


def names_html(found, stocks):
    return table_html(("Company", "Sales Then", "Sales Later", "Growth"), [f"""<tr>{company_html(ticker, stocks)}<td>{short(start)}<small>{month(began)}</small></td><td>{short(end)}<small>{month(ended)}</small></td><td><b>{percent(growth)}</b><small>a year</small></td></tr>"""
                                                                   for ticker, began, start, ended, end, growth in found])


def draw_page(c):
    tool_look.draw_styles(c)
    draw_style(c)
    tool_look.head(TITLE, LEAD, grows="growth")
    stocks = data.scan_table()
    table = fitting(stocks)
    first = asked(table)
    names = sorted(table.index)
    with blocks.block("gr_main"):
        with st.container(key="gr_ask"):
            ticker = st.selectbox("Company", names, index=names.index(first[0]), key="gr_company", format_func=data.name_of())
            growth = int(st.number_input("Yearly Growth %", odds.LEAST, odds.MOST, first[1], 1, key="gr_growth"))
            with st.container(key="tl_pills_gr_years"):
                years = st.segmented_control("Years", list(odds.YEARS), default=first[2], required=True, key="gr_years")
            with st.container(key="tl_pills_gr_of"):
                kind = st.segmented_control("What Grows", [SALES, PROFIT], default=first[3], required=True, key="gr_of")
        what, row = KINDS[kind], table.loc[ticker]
        for key, value in (("company", ticker), ("growth", str(growth)), ("years", str(years)), ("of", what)):
            st.query_params[key] = value
        name = home_stories.short_name(row["company"])
        sales, size = float(row["totalRevenue"]), odds.size_of(float(row["totalRevenue"]))
        margin = row.get("profitMargins")
        if what == odds.PROFIT and not margin >= odds.LEAST_MARGIN:
            st.info(f"{name} keeps less than $5 of every $100 of sales as profit, or loses money. From so little, profit can jump by any percentage, so we don't count such companies. Choose Sales instead.")
            return
        counted = odds.group(what, years, size)
        past = row.get("revenueGrowth3y")
        own = odds.past_of(float(past)) if what == odds.SALES and pd.notna(past) else None
        own = own if own in counted["past"] else None
        like = counted["past"][own] if own else counted
        today = pd.Timestamp.now().normalize()
        st.html(main_html(name, row, what, growth, years, sales * margin if what == odds.PROFIT else sales, counted, like, size, own, expected(data.estimates_of(ticker), today), today))
        st.html(f'<p class="tl-note">{like["did"][growth]:,} of {like["n"]:,} cases, from {like["firms"]:,} companies{". A small group, so the number is rough" if like["firms"] < 100 else ""}. Source: {SOURCE}.</p>')
    past_part = past_html(counted, growth, own, what, odds.group_name(what, years, size), odds.group(odds.PROFIT, years, size))
    left, right = st.columns(2) if past_part else (st.container(), None)
    with left, blocks.block("gr_speeds", f"How Fast They Grew over {years} Years", f"{kind} growth a year, of 100 {'like ' + name if own else 'of this size'}.", fill=bool(past_part)):
        st.html(f'<div class="gr">{speeds_html(like, growth)}</div>')
    if right:
        with right, blocks.block("gr_past", "Does Fast Growth Last?", f"How many of 100 {'companies over $10 billion' if size in odds.TOP else 'of this size'} grew {growth}% a year or more, by their growth in the three years before.", fill=True):
            st.html(f'<div class="gr">{past_part}</div>')
    if what == odds.SALES:
        did, fell = ([line for line in lines if line[0] in stocks.index][:20] for lines in odds.named(years, size, own, growth))
        places = st.columns(2) if did and fell else (st.container(), st.container())
        others = " A company can be in both, with other years." if {line[0] for line in did} & {line[0] for line in fell} else ""
        for place, key, title, words, lines in ((places[0], "gr_did", "Who Did It", "Each at its fastest.", did), (places[1], "gr_fell", "Who Didn’t", f"Each at its slowest.{others}", fell)):
            if lines:
                with place, blocks.block(key, title, f"The largest {'like ' + name if own else 'of this size'} with a stock today. {words}", fill=True):
                    st.html(f'<div class="gr">{names_html(lines, stocks)}</div>')
    with blocks.block("gr_limits", "What This Doesn’t Show"):
        st.html(f"""<div class="gr gr-limits"><p>What {_write(name)} will do. A new product or a boom can make any company the exception.</p><h3>How We Count</h3>
        <ul><li>A company counts once for each year it could start from, so cases overlap and prove less than their number suggests.</li><li>Companies that were bought, went bankrupt or left stay in the counts.</li>
        <li>Growth from buying other companies counts, and so does inflation.</li><li>Sizes are in today’s money: $40 billion of 2009 is more than $50 billion now.</li><li>Banks, insurers, property companies and foreign companies with other reports are left out.</li></ul></div>""")
