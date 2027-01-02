"""The page What Bosses Are Paid For, and its block on US stock pages. boss_pay.py has the rules and says where the lines come from.

Every row opens by the browser itself, so that a phone has all that a computer shows and no script is needed.
"""

import html
import re

import pandas as pd
import streamlit as st

import blocks
import boss_pay as rules
import boss_years_view
import home_stories
import tool_data as data
import tool_look
import visitor_tools

TITLE = "What Bosses Are Paid For"
FILTERS = (
    ("all", "All", lambda pay: True), ("lower", "Goal Below Last Year", lambda pay: bool(pay.lowered)), ("nothing", "Shares Paid 0%", lambda pay: pay.nothing),
    ("cut", "Bonus Cut", lambda pay: pay.cut), ("none", "No Goals", lambda pay: pay.aimless),
)
BELOW = "Below Last Year"
SMALL = 5  # percent of a bonus
FIRST = 10  # in view, the others open with a press
ALSO = {"GOOGL": "Google YouTube", "META": "Facebook Instagram WhatsApp", "XOM": "Exxon", "BRK-B": "Geico", "AMZN": "AWS", "PM": "Iqos", "MO": "Marlboro", "RTX": "Raytheon", "TJX": "Marshalls", "SPGI": "Standard & Poors", "MCD": "McDonalds", "GEV": "General Electric", "GE": "General Electric", "WFC": "Wells", "LLY": "Eli Lilly", "KLAC": "KLA", "C": "Citi"}  # other names that people type
NO_GOALS = {"BRK-B": "A salary only", "META": "A $1 salary; the rest is mostly security and planes", "PLTR": "No new shares; mostly security, travel and a fee"}  # what is left without a bonus and shares
OWN_COUNT = ("TSLA", "PANW", "ADP", "ORCL")  # their notes say how the pay was counted
TO_EARN = ("TSLA",)  # the whole pay waits for goals
NAMED = 2  # goals of a bonus that a row names, the others show when it opens


def draw_style(c):
    hidden = " ".join(f".bp-list:has(#bp-f-{key}:checked) .bp-item:not(.f-{key})," for key, _, _ in FILTERS).rstrip(",")
    st.html(f"""<style>
    .bp {{color: {c['ink']}; font-size: var(--text); line-height: 1.45;}} .bp p {{margin: 0;}} .bp small {{display: block; color: {c['muted']}; font-size: var(--small); font-weight: 400; line-height: 1.4;}} .bp b {{font-weight: 600;}} .bp a {{color: {c['link']}; text-decoration: underline; text-underline-offset: 3px;}}
    .bp-main {{display: grid; grid-template-columns: repeat(3, 1fr); padding: 14px 20px; border: 1px solid {c['line']}; border-radius: 14px; background: {c['surface']};}} .bp-main > span {{padding: 0 1.2rem; border-left: 1px solid {c['line']}; line-height: 1.4;}} .bp-main > span:first-child {{padding-left: 0; border: 0;}} .bp-main b {{display: block; white-space: nowrap; font-size: var(--number); line-height: 1.25; font-variant-numeric: tabular-nums;}}
    .bp-main > p {{grid-column: 1 / -1; margin-top: .6rem;}}
    .bp-pills {{display: flex; flex-wrap: wrap; gap: .5rem; margin: 0 0 .9rem;}} .bp-pills label {{position: relative; flex: none; display: inline-flex; align-items: center; min-height: 2.25rem; padding: 0 .85rem; border: 1px solid {c['line']}; border-radius: 99px; line-height: 1; cursor: pointer;}} .bp-pills i {{margin-left: .4rem; color: {c['muted']}; font-style: normal;}}
    .bp-pills input {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}} .bp-pills label:has(:checked) {{border-color: {c['accent']}; background: {c['tint']}; font-weight: 600;}} .bp-pills label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: 2px;}} .bp-pills::-webkit-scrollbar {{display: none;}}
    {hidden}, .bp-list:has(#bp-f-all:checked):not(:has(#bp-more:checked)) .bp-later {{display: none;}}
    .bp-find {{display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; margin: 0 0 .8rem; color: {c['muted']}; font-size: var(--small);}} .bp-find select {{min-height: 2.75rem; margin-left: .3rem; padding: .3rem .6rem; border: 1px solid {c['line']}; border-radius: 10px; background: {c['surface']}; color: {c['ink']}; font: inherit; font-size: var(--text);}} .bp-find input {{flex: 1 1 16rem; max-width: 24rem; min-height: 2.75rem; margin: 0; padding: 0 .9rem; border: 1px solid {c['line']}; border-radius: 10px; background: {c['surface']}; color: {c['ink']}; font: inherit; font-size: var(--text);}} .bp-find input:focus-visible {{outline: 2px solid {c['accent']};}} .bp .bp-own {{margin: 0 0 .8rem;}} .bp-own button {{padding: 0; border: 0; background: none; color: {c['link']}; font: inherit; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}} .bp .bp-nobody {{padding: 1rem 0; border-top: 1px solid {c['line']};}} .bp .bp-nobody[hidden] {{display: none;}}
    .bp-finding .bp-item:not(.bp-hit), .bp-finding .bp-rest {{display: none !important;}} .bp-list.bp-finding .bp-item.bp-hit {{display: block !important;}}
    .bp-rest {{position: relative; display: flex; align-items: center; justify-content: center; min-height: 2.75rem; border-top: 1px solid {c['line']}; font-weight: 600; cursor: pointer;}} .bp-rest input {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}} .bp-list:not(:has(#bp-f-all:checked)) .bp-rest, .bp-rest:has(:checked) .bp-open, .bp-rest:not(:has(:checked)) .bp-shut {{display: none;}} .bp-rest:has(:focus-visible) {{outline: 2px solid {c['accent']};}}
    .bp-row {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1.7fr) 5.6rem 6.4rem 6.4rem .8rem; gap: 0 1.4rem; align-items: center;}} .bp-head {{padding-bottom: .5rem; color: {c['muted']}; font-size: var(--small); line-height: 1.35;}} .bp-num {{text-align: right; font-variant-numeric: tabular-nums;}} .bp-keep {{white-space: nowrap;}} .bp-none {{color: {c['muted']};}}
    .bp-item {{border-top: 1px solid {c['line']};}} .bp-item > summary {{padding: .7rem 0; cursor: pointer; list-style: none;}} .bp-item > summary::-webkit-details-marker {{display: none;}} .bp-item > summary:hover {{background: {c['stripe']};}} .bp-item > summary:focus-visible {{outline: 2px solid {c['accent']};}}
    .bp-row > i {{width: .5rem; height: .5rem; justify-self: end; border: solid {c['muted']}; border-width: 0 2px 2px 0; transform: rotate(45deg);}} .bp-head > i {{visibility: hidden;}} .bp-item[open] .bp-row > i {{transform: rotate(225deg);}}
    .bp-name {{display: flex; align-items: center; gap: .7rem; min-width: 0;}} .bp-name .logo {{flex: none; width: 34px; height: 34px; margin: 0;}}
    .bp-low {{display: inline-block; padding: 0 .4rem; border-radius: 5px; background: {c['watch_back']}; color: {c['watch']}; font-size: var(--small); font-weight: 600; white-space: nowrap;}}
    .bp-more {{display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: 1.2rem 3rem; padding: .3rem 0 1.4rem;}} .bp-more h3 {{margin: 0 0 .3rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;}} .bp-tell {{grid-column: 1 / 3; display: grid; gap: .55rem; max-width: 62em;}} .bp-one {{grid-template-columns: minmax(0, 44rem);}} .bp-one .bp-tell {{grid-column: 1;}} .bp .bp-who {{margin-top: .3rem;}}
    .bp table {{width: 100%; margin: 0; border-collapse: collapse; font-variant-numeric: tabular-nums;}} .bp :is(th, td) {{padding: .5rem 0 .5rem .9rem; border: 0; border-bottom: 1px solid {c['rule']}; background: none; color: {c['ink']}; font-size: var(--table); font-weight: 400; text-align: right; vertical-align: top;}} .bp thead th {{color: {c['muted']}; font-size: var(--small);}} .bp :is(th, td):first-child {{padding-left: 0; text-align: left;}}
    .bp-shares {{list-style: none; margin: 0; padding: 0;}} .bp-shares li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .25rem 1rem; margin: 0; padding: .5rem 0; border-bottom: 1px solid {c['rule']}; font-size: var(--table);}} .bp-shares i {{grid-column: 1 / 3; height: 6px; border-radius: 3px; background: {c['bars']};}} .bp-shares b {{font-variant-numeric: tabular-nums;}}
    .bp .bp-says {{padding-left: .9rem; border-left: 3px solid {c['line']};}} .bp a.bp-source {{display: block; width: fit-content; margin-top: .6rem; line-height: 1.6;}} .bp-say {{font-size: var(--text); font-weight: 600; line-height: 1.4;}} .bp-who + .bp-more {{padding-top: 1rem; padding-bottom: 0;}}
    .bp-limits {{display: grid; gap: .7rem; max-width: 62em;}}
    @media (max-width: 900px) {{
      .bp-main {{padding: 12px 14px; grid-template-columns: 1fr; gap: .55rem;}} .bp-main > span {{display: grid; grid-template-columns: 7.6rem 1fr; align-items: center; padding: 0; border: 0;}} .bp-main small {{line-height: 1.35;}} .bp a.bp-source {{display: inline-flex; align-items: center; min-height: 2.75rem;}}
      .bp-pills {{gap: .35rem;}} .bp-pills label {{min-height: 2.75rem; padding: 0 .62rem; font-size: var(--small);}} .bp-pills i {{margin-left: .3rem;}} .bp-find {{flex-wrap: nowrap; gap: .5rem;}} .bp-find input {{flex: 1 1 0; min-width: 0; max-width: none; padding: 0 .7rem;}} .bp-find label {{flex: none; font-size: 0;}} .bp-find select {{width: 9.4rem; margin: 0;}}
      .bp-head {{display: none;}} .bp-row {{grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .6rem .6rem;}} .bp-row > .bp-name {{grid-area: 1 / 1 / 2 / 4; padding-right: 1.4rem;}} .bp-row > .bp-on {{grid-area: 2 / 1 / 3 / 4;}} .bp-row > i {{grid-area: 1 / 3;}}
      .bp-row > .bp-num {{text-align: left;}} .bp-row > .bp-num::before {{content: attr(data-what); display: block; color: {c['muted']}; font-size: var(--small); line-height: 1.35;}}
      .bp-more, .bp-one {{grid-template-columns: minmax(0, 1fr);}} .bp-tell {{grid-column: 1;}}
      .bp thead {{display: none;}} .bp :is(table, tbody) {{display: block;}} .bp tr {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .3rem .6rem; padding: .6rem 0; border-bottom: 1px solid {c['rule']};}} .bp :is(th, td) {{padding: 0 !important; border: 0; text-align: left;}} .bp tr:has(> td:nth-child(5):not(:empty)) {{grid-template-columns: 1fr 1fr;}} .bp tr > :first-child {{grid-column: 1 / -1;}} .bp tr.bp-short {{grid-template-columns: minmax(0, 1fr) auto;}} .bp tr.bp-short > :first-child {{grid-column: 1;}} .bp tr.bp-short td::before {{display: inline !important; content: "Paid " !important;}} .bp td.bp-none {{display: none;}} .bp-row {{align-items: start;}} .bp td[data-what]::before {{content: attr(data-what); display: block; color: {c['muted']}; font-size: var(--small); line-height: 1.35;}}
    }}
    </style>""")


def _write(text):
    return html.escape(str(text).replace("'", "’").replace(" billion", "\u00a0billion").replace(" million", "\u00a0million"), quote=True)


def _day(when, day=True):
    when = pd.Timestamp(when)
    return f"{when:%B} {when.day}, {when.year}" if day else f"{when:%B %Y}"


def _percent(value):
    return f"{value:.1f}".rstrip("0").rstrip(".") + "%"


def money(value):
    for size, word in ((1e9, "billion"), (1e6, "million")):
        if value >= size:
            return f"${value / size:.{0 if value >= 100 * size else 1}f} {word}"
    return f"${value:,.0f}"


def _shares(text):
    """In whole percent, as 178% and 25%."""
    return f"{float(text):.0f}%" if text.replace(".", "").isdigit() else re.sub(r"\d+\.\d+", lambda found: f"{float(found[0]):.0f}", text)


def _low_first(name):
    return name if name.startswith("Intel") else name[0].lower() + name[1:]


def _below(goal, start=""):
    """The mark of a goal below the year before. Starbucks counts sales and profit as one, and lowered only one of them."""
    return f'<span class="bp-low">{"Partly " if goal.target.startswith("Above for") else start}{BELOW}</span>'


def _hangs_on(pay):
    """What the bonus and what the shares depend on, one line each."""
    def some(goals, most):
        below = [goal for goal in goals if goal.bar == rules.LOWER and goal.plan == rules.BONUS]
        largest = sorted(goals, key=lambda goal: -goal.weight)
        named = [goal for place, goal in enumerate(largest) if len(goals) <= most + 1 or place < most or goal in below]
        said = ", ".join(f"{goal.weight:.0f}% {_low_first(_write(goal.goal.split(' (')[0]))}{f' {_below(goal)}' if goal in below else ''}" for goal in named)
        return said + (f" and {len(goals) - len(named)} more" if len(goals) > len(named) else "")
    bonus = f"{'judged freely, ' if pay.free else ''}{some(pay.goals, NAMED)}" if pay.goals else "the board decides freely" if pay.free else "none"
    shares = some(pay.held, NAMED - 1) if pay.held else "none"
    return f"<small><b>Bonus:</b> {bonus}</small><small><b>Shares:</b> {shares}{f'. {NO_GOALS[pay.ticker]}' if pay.ticker in NO_GOALS else ''}</small>"


def _largest(goals):
    """The names of the largest part, or parts, in a sentence."""
    top = max(goal.weight for goal in goals)
    on = [_low_first(goal.goal.split(" (")[0]) for goal in goals if goal.weight == top]
    return on[0] if len(on) == 1 else f"{', '.join(on[:-1])} and on {on[-1]}"


def _how(goals):
    """Whether one goal decides, or several count the same, or some count most."""
    if len(goals) == 1:
        return "only"
    return "equally" if len({goal.weight for goal in goals}) == 1 else "most"


def _pay(pay):
    return f"up to {money(pay.total)}, none earned yet" if pay.ticker in TO_EARN else f"{money(pay.total)}{', mostly a one-time award' if pay.oneTime else ''}"


def _held_line(pay):
    if not pay.held:
        return ""
    if max(pay.held, key=lambda goal: goal.weight).kind == "Staying":
        return " The largest part of the shares only needs time."
    return f" The shares depend {_how(pay.held)} on {_largest(pay.held)}."


def headline(pay, name):
    """The most telling fact about one boss's pay, in one or two sentences."""
    if pay.now:
        return f"The boss’s last bonus at {name} depended {_how(pay.goals)} on {_largest(pay.goals)}, and paid {_percent(pay.bonus)} of the planned amount. {pay.now}."
    if pay.lowered:
        low = sorted(pay.lowered, key=lambda goal: -goal.weight)
        partly = low[0].target.startswith("Above for")  # Starbucks counts sales and profit as one, and lowered only the profit
        goals = ["operating profit"] if partly else [_low_first(goal.goal) for goal in low]
        what = f"{', '.join(goals[:-1])} and {goals[-1]}" if len(goals) > 1 else goals[0]
        share = "part" if partly else f"{sum(goal.weight for goal in low):.0f}%"
        said = f"{home_stories.possessive(name)} {'goals' if len(low) > 1 else 'goal'} for {what}, {share} of the {pay.year.split()[0]} bonus, {'were' if len(low) > 1 else 'was'} set below the result of the year before."
        return f"{said} The boss got {_percent(pay.bonus)} of the planned bonus{f', cut from {_percent(pay.formula)}' if pay.cut else ''}."
    if pay.free:
        return f"{home_stories.possessive(name)} board decides the boss’s bonus freely, not by a formula.{_held_line(pay)}"
    if not pay.goals and not pay.held:
        return f"{name} ties its boss’s pay to no goals at all."
    if not pay.goals:
        only = len(pay.held) == 1 and pay.held[0]
        if only and only.kind == "Staying":
            return f"{name} sets no goals: its boss is paid mostly in shares that arrive for staying in the job."
        return f"{home_stories.possessive(name)} boss gets no yearly bonus, and is paid in shares.{_held_line(pay)}"
    said = f"The boss’s bonus at {name} depends {_how(pay.goals)} on {_largest(pay.goals)}. It {f'paid {_percent(pay.bonus)} of the planned amount' if pay.bonus == pay.bonus else 'has no planned amount'}."
    return f"{said} The last shares tied to goals paid nothing." if pay.nothing else said + _held_line(pay)


def _joined(goals):
    """The goals of a bonus, with those under 5% in one line."""
    small = [goal for goal in goals if goal.weight < SMALL and goal.bar != rules.LOWER]
    if len(small) < 3:
        return goals
    weight = sum(goal.weight for goal in small)
    paid = f"{sum(goal.weight * float(goal.paid) for goal in small) / weight:.0f}" if all(goal.paid for goal in small) else ""
    return [*(goal for goal in goals if goal not in small), small[0]._replace(goal=f"{len(small)} smaller parts together", weight=weight, target="", result="", lastYear="", bar="", paid=paid)]


def _goals_table(pay):
    shown = [(field, head) for field, head in (("target", "Goal"), ("result", "Result"), ("lastYear", "Year Before"), ("paid", "Paid")) if any(getattr(goal, field) for goal in pay.goals)]
    rows = ""
    for goal in _joined(pay.goals):
        cells = "".join(f'<td data-what="{head}">{_write(getattr(goal, field))}{"%" if field == "paid" else ""}</td>' if getattr(goal, field) else f'<td class="bp-none" data-what="{head.title()}">–</td>' for field, head in shown)
        mark = f" {_below(goal, 'Goal ')}" if goal.bar == rules.LOWER else f"<small>Goal {'above' if goal.bar == rules.HIGHER else 'about the same as'} last year’s result{'' if goal.lastYear or 'last year' in goal.target else ', by the letter’s own words'}</small>" if goal.bar else ""
        short = " class=\"bp-short\"" if goal.paid and not (goal.target or goal.result or goal.lastYear) else ""
        rows += f'<tr{short}><th scope="row"><b>{goal.weight:.0f}%</b> {_low_first(_write(goal.goal))}{mark}</th>{cells}</tr>'
    return f'<div><h3>Yearly Bonus for {_write(pay.year)}</h3><table><thead><tr><th>Part of the Bonus</th>{"".join(f"<th>{head.title()}</th>" for _, head in shown)}</tr></thead><tbody>{rows}</tbody></table></div>'


def _shares_list(pay):
    rows = "".join(f'<li><span>{_write(goal.goal)}</span><b>{goal.weight:.0f}%</b>{f'<i style="width: {goal.weight:.1f}%"></i>' if len(pay.held) > 1 else ""}</li>' for goal in pay.held)
    return f'<div><h3>What the Shares Depend On</h3><ul class="bp-shares">{rows}</ul></div>'


def details_html(pay, hint=""):
    parts = [part for part in (_goals_table(pay) if any(goal.target or goal.result or goal.paid for goal in pay.goals) else "", _shares_list(pay) if pay.held else "") if part]
    told = [f"<p>{_write(pay.note)}</p>"]
    if pay.goals and not any(goal.target for goal in pay.goals):
        told.append("<p><small>The letter’s text doesn’t say how high the bonus goals were.</small></p>")
    words = next((goal.barQuote for goal in pay.goals if (goal.bar == rules.LOWER or goal.bar == rules.SAME and not goal.lastYear) and len(goal.barQuote.split()) > 9 and re.match(r"(?:[Tt]he|20\d\d) ", goal.barQuote)), "").replace("the CC set", "the [pay committee] set")
    if words:
        told.append(f'<p class="bp-says">“{_write(words.split(" … ")[0])}”<small>The company’s own words</small></p>')
    if pay.newBoss:
        told.append(f"<p><b>{_write(pay.newBoss)}</b> has been the boss since {_day(pay.newSince)}. The figures here are {_write(home_stories.possessive(pay.boss))}.</p>")
    later = f' <a class="bp-source" href="{_write(pay.news)}" target="_blank" rel="noopener noreferrer">Read the Later Report of {_day(pay.newsFiled)}</a>' if pay.news else ""
    total = f"The pay of {money(pay.total)} counts any shares promised in that year at their value on that day. " if pay.held and pay.ticker not in OWN_COUNT else ""
    told.append(f'<p><small>{hint}{total}From the letter to shareholders of {_day(pay.filed)}{", and a later report to the SEC" if pay.news else ""}. The next one is due about {_day(pay.filed + pd.DateOffset(years=1), False)}.</small><a class="bp-source" href="{_write(pay.link)}" target="_blank" rel="noopener noreferrer">Read the Letter at the SEC</a>{later}</p>')
    return f'<div class="bp-more{"" if len(parts) == 2 else " bp-one"}">{"".join(parts)}<div class="bp-tell">{"".join(told)}</div></div>'


def _until(pay):
    """A boss who has left since says so in the row."""
    return f" (boss until {pd.Timestamp(pay.newSince) - pd.Timedelta(days=1):%b %Y})" if pay.newBoss else ""


def row_html(pay, name, later=False):
    kinds = " ".join(f"f-{key}" for key, _, fits in FILTERS if fits(pay))
    none = '<span class="bp-none">None</span>'
    bonus = f"<b>{pay.bonus:.0f}%</b>" if pay.bonus == pay.bonus else '<span class="bp-none">No set size</span>' if pay.goals or pay.free else none
    if pay.cut and round(pay.bonus) < round(pay.formula):
        bonus += f"<small>Cut from {pay.formula:.0f}%</small>"
    shares = _shares(pay.shares)
    if not shares and pay.held:
        shares = f'<span class="bp-none">{"No goals" if all(goal.kind == "Staying" for goal in pay.held) else "None finished"}</span>'
    else:
        shares = none if not shares else f"<b>{_write(shares)}</b>" if " and " not in shares else f"<b>{_write(shares.replace(' and ', ', '))}</b><small>Two awards</small>"
        shares = shares.replace("<b>", '<b class="bp-none">') if pay.earlier else shares
        shares += "<small>Not to this boss</small>" if pay.earlier else ""
    grew = f"<b>${pay.grew:,.0f}</b>" if pay.grew == pay.grew else '<span class="bp-none">Too new</span>'
    return (f'<details class="bp-item {kinds}{" bp-later" if later else ""}" data-ticker="{_write(pay.ticker)}" data-name="{_write(name)}" data-find="{_write(f"{name} {pay.boss} {pay.newBoss} {ALSO.get(pay.ticker, str())}")}" data-pay="{pay.total:.0f}" data-bonus="{pay.bonus if pay.bonus == pay.bonus else -1:g}"><summary class="bp-row"><span class="bp-name"><span data-logo="{_write(pay.ticker)}"></span><span><b>{_write(name)}</b><small>{_write(pay.boss)}{_until(pay)}, pay {_pay(pay)}</small>{f"<small>{_write(pay.now)}</small>" if pay.now else ""}</span></span>'
            f'<span class="bp-on">{_hangs_on(pay)}</span><span class="bp-num" data-what="Bonus Paid">{bonus}</span><span class="bp-num" data-what="Shares Paid">{shares}</span><span class="bp-num" data-what="$100 in 5 Years">{grew}</span><i></i></summary>{details_html(pay)}</details>')


def table_html(found, names):
    rows = "".join(row_html(pay, names[pay.ticker], place >= FIRST) for place, pay in enumerate(found))
    rest = f'<label class="bp-rest"><input type="checkbox" id="bp-more"><span class="bp-open">Show All {len(found)}</span><span class="bp-shut">Show Fewer</span></label>' if len(found) > FIRST else ""
    pills = "".join(f'<label><input type="radio" name="bp-filter" id="bp-f-{key}"{" checked" if key == "all" else ""}>{name}<i>{sum(fits(pay) for pay in found)}</i></label>' for key, name, fits in FILTERS if any(fits(pay) for pay in found))
    head = '<div class="bp-row bp-head"><span>Company and Boss</span><span>What the Pay Depends On</span><span class="bp-num">Bonus Paid</span><span class="bp-num">Shares Paid</span><span class="bp-num">$100 in 5 Years</span><i></i></div>'
    return f'<div class="bp bp-list"><div class="bp-find"></div><div class="bp-pills" role="radiogroup" aria-label="Which companies">{pills}</div>{head}{rows}{rest}</div>'


def main_html(found):
    said = [pay for pay in found if any(goal.bar for goal in pay.goals)]
    with_bonus = [pay for pay in found if pay.bonus == pay.bonus]
    low, whole = sum(bool(pay.lowered) for pay in said), sum(pay.bonus >= 100 for pay in with_bonus)
    held, _ = rules.average(found, rules.SHARES)
    parts = ((f"{100 * low / len(said):.0f}%", f"set a bonus goal below last year’s result ({low} of {len(said)} companies)"), (f"{100 * whole / len(with_bonus):.0f}%", f"paid the full planned bonus or more ({whole} of {len(with_bonus)})"),
             (f"{dict(held).get('Staying', 0):.0f}%", "of a boss’s shares need no goal, only time (average, without options)"))
    return '<div class="bp bp-main">' + "".join(f"<span><b>{number}</b><small>{words}</small></span>" for number, words in parts) + "<p><small>A lower goal isn’t proof of an easy one. We count only companies whose letters give these numbers.</small></p></div>"


def _counted(found):
    """Who stands behind the three numbers on top, and what the short words mean: each a few words in bold and a sentence."""
    said = [pay for pay in found if any(goal.bar for goal in pay.goals)]
    main = sum(sum(goal.weight for goal in pay.lowered) >= 50 for pay in said)
    held = [pay.held for pay in found if pay.held]
    options = sum(goal.weight for goals in held for goal in goals if "(options)" in goal.goal) / len(held)
    lines = (
        (f"Goals at {len(said)} companies.", f"The others have none, keep them secret or show them only in a picture. At {main} of the {sum(bool(pay.lowered) for pay in said)} with a lowered goal, it made up half of the bonus or more. “About the same” means equal after rounding, or in the letter’s own words."),
        (f"Bonuses at {sum(pay.bonus == pay.bonus for pay in found)} companies.", "The others pay none, or plan no amount: that is “no set size”."),
        ("Shares without a goal.", f"Options aren’t in it, as they pay only if the share price rises. They make another {options:.0f}%."),
        ("Shares paid.", "This is the last award tied to goals that ran its full time. “None finished” means that none has yet, “no goals” that the shares only need time."),
    )
    return "".join(f"<p><b>{bold}</b> {text}</p>" for bold, text in lines)


def as_figures(found):
    """The goals that were read, for the new page (visitor_tools/pay.js), and what bonuses and shares depend on, on average."""
    day = lambda when: f"{pd.Timestamp(when):%Y-%m-%d}" if when else ""  # noqa: E731
    number = lambda value: None if value != value else value  # noqa: E731
    lines = lambda goals: [[goal.goal, goal.weight, goal.target, goal.result, goal.lastYear, goal.paid, goal.bar, goal.quote] for goal in goals]  # noqa: E731
    companies = {pay.ticker: {
        "boss": pay.boss, "year": pay.year, "total": number(pay.total), "bonus": number(pay.bonus), "formula": number(pay.formula), "shares": pay.shares, "earlier": pay.earlier, "newBoss": pay.newBoss, "newSince": day(pay.newSince), "note": pay.note, "now": pay.now,
        "filed": day(pay.filed), "link": pay.link, "news": pay.news, "newsFiled": day(pay.newsFiled), "free": pay.free, "oneTime": pay.oneTime, "toEarn": pay.ticker in TO_EARN, "none": NO_GOALS.get(pay.ticker, ""),
        "is": [key for key, _, fits in FILTERS if key != "all" and fits(pay)], "goals": lines(pay.goals), "held": lines(pay.held)} for pay in found}
    return {"companies": companies, "bonus": rules.average(found, rules.BONUS), "held": rules.average(found, rules.SHARES)}


def draw_page(c):
    tool_look.draw_styles(c)
    draw_style(c)
    stocks = data.scan_table()
    found = [pay for pay in rules.every(pd.Timestamp.now(tz="America/New_York").date()) if pay.ticker in stocks.index]
    tool_look.head(TITLE, boss_years_view.lead(), grows="bosses")
    boss_years_view.draw_style(c)
    boss_years_view.draw_tabs({pay.ticker: (pay.boss + _until(pay), _hangs_on(pay) + (f"<p>{_write(pay.note)}</p>" if pay.note == pay.note and pay.note else "")) for pay in found}, as_figures(found))
    with st.container(key="by_big"):
        st.html(boss_years_view.big_html())
    with st.container(key="by_goals"):
        _draw_goals(found, stocks)


def _draw_goals(found, stocks):
    """The tab with the goals behind bonuses and shares, for the companies whose letters were read."""
    if not found:
        st.info("The letters aren't here right now.")
        return
    found.sort(key=lambda pay: -(stocks["marketCap"].get(pay.ticker) or 0))
    names = {pay.ticker: home_stories.short_name(stocks["company"][pay.ticker]) for pay in found}
    st.html(main_html(found))
    with blocks.block("boss_pay", "Company by Company", "100% paid is the full plan, 200% is double. The last shares paid may be an earlier boss’s. Pay counts shares promised that year, not money received."):
        st.html(table_html(found, names))
        visitor_tools.draw_bosses_script()
    with blocks.block("boss_pay_limits", "What This Doesn't Show"):
        st.html(f"""<div class="bp bp-limits"><p>A goal below the year before isn't proof of an easy one. A company can expect a hard year, or pay for a turnaround, and most say why. A high bonus doesn't say that the stock will rise, and we haven't tested that.</p>
        {_counted(found)}
        <p>These are {len(found)} companies: nearly all the largest in the US, and a few smaller ones in the news. They don't stand for all companies. A dash means that the company keeps it secret, shows it only in a picture, or doesn’t say it where we read.</p>
        <p><small>"$100 in 5 years" is what $100 in the stock turned into over the five years before the letter. It is the company's own figure, with dividends. We read each letter and checked every quote and percentage against its text, and a second reader compared all of it with the letters. Rounded parts may not add up to 100%.</small></p></div>""")


def _who(pay):
    """The boss, the pay, and how much of the plan came of it."""
    came = [text for text in (f"last shares {_shares(pay.shares)} of the plan{', held by others' if pay.earlier else ''}" if pay.shares else "",) if text]
    return f"<b>{_write(pay.boss)}</b>{_until(pay)}: pay {_pay(pay)}{''.join(', ' + text for text in came)}."


def draw(pay, name, c):
    """The block on a stock's page."""
    draw_style(c)
    st.html(f'<div class="bp"><p class="bp-say">{_write(headline(pay, name))}</p><p class="bp-who">{_who(pay)}</p>{details_html(pay, '100% is the full planned amount. A high bonus doesn’t say that the stock will rise. ')}<a class="bp-source" href="boss-pay" target="_self">See Other Companies’ Bosses</a></div>')


def title(name):
    return f"What {home_stories.possessive(name)} Boss Is Paid For"
