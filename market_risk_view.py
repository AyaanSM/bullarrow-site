"""The Market, Economy and Your Stocks parts of Risk Monitor, and the four answers on top of it. Only drawing happens here.
market_risk.py has the rules and docs/risk-monitor.md the limits. The part on companies is what_next_view.py."""

import html

import pandas as pd
import streamlit as st

import blocks
import browser_store
import company_worries_view
import countries
import market_board
import own_warnings_view
import portfolio_book as book
import portfolio_engine as xray
import portfolio_health as health
import portfolio_store as store
import market_risk as risk
import risk_dials as dials
import tool_data as data

MARKET, ECONOMY, COMPANIES, YOURS = "market", "economy", "companies", "yours"
NAMES = {MARKET: "Market", ECONOMY: "Economy", COMPANIES: "Companies", YOURS: "Your Stocks"}
TILES = {MARKET: "Market Risk", ECONOMY: "Economy Risk", COMPANIES: "Company Risk", YOURS: "Your Stocks"}
MARKS = {"Check Yours": ' class="rm-act"'}
CALM = {"trend": .1, "rough": 0, "lenders": 0, "curve": 1.5, "jobs": 0, "output": .05, "late": -.25}  # the figure at the left end of a sign's scale
LIMITS = {"trend": 0, "rough": risk.ROUGH, "lenders": risk.EXTRA_UP, "curve": 0, "jobs": risk.JOBS_UP, "output": 0, "late": risk.LATE_UP}  # where it turns on
PAGE = "/what-happens-next"  # with the slash, so that fast_site/pages.py makes a file of each part
NUMBERS = ("None", "One", "Two", "Three", "Four", "Five")
SECTORS = {"XLK": "Technology", "XLF": "Financials", "XLV": "Health Care", "XLE": "Energy", "XLI": "Industrials", "XLY": "Consumer Goods", "XLP": "Food and Household", "XLU": "Utilities", "XLC": "Media and Telecom", "XLB": "Materials", "XLRE": "Real Estate"}
SHORT = {"curve": "Short Loans", "jobs": "Unem&shy;ployment", "output": "Factories", "late": "Late Loans", "prices": "Inflation"}
HIGHER, LOWER = 1.25, .8  # times the average share, to be called higher or lower than usual
TROUBLE = {MARKET: "a fall of 20% or more", ECONOMY: "a recession"}


def address(part):
    return PAGE if part == MARKET else f"{PAGE}?part={part}"


def asked():
    part = str(st.query_params.get("part", MARKET)).lower()
    return part if part in NAMES else MARKET


def day_of(day, year=True):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}" if year else f"{day:%b} {day.day}"


def month_of(month):
    return f"{pd.Period(month, 'M').start_time:%b %Y}"


def in_100(share):
    return f"{share * 100:.0f} in 100" if share * 100 >= .95 else "Under 1 in 100"


@st.cache_data(show_spinner=False)
def _counted(modified):
    table, now = risk.read()
    if table is None:
        return None
    rates = {key: risk.rate(table, key) for key in risk.SIGNS}
    warned = {part: [key for key in risk.signs_of(part) if rates[key].warned] for part in risk.AFTER}
    return table, now, rates, warned, {part: risk.together(table, warned[part], risk.AFTER[part]) for part in risk.AFTER}, {key: risk.is_on(key, now["figures"][key]) for key in risk.SIGNS}


def counted():
    """(months, today's figures, the rate of each sign, the signs that warned by part, trouble by number of signs, which are on now), or None before the first download."""
    return _counted(tuple(path.stat().st_mtime_ns if path.exists() else 0 for path in (risk.MONTHS, risk.TODAY)))


def state(found, part):
    """(signs on now, share of such months that trouble followed, the same with none on, the first year counted)."""
    _, _, _, warned, together, on = found
    number, (groups, first) = sum(on[key] for key in warned[part]), together[part]
    return number, groups[min(number, max(groups))][1], groups[0][1], first


def draw_style(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
[data-testid="stMain"]:has(.rm-tiles) .st-key-page_tabs {{display: none;}}
.rm-tiles {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-bottom: 1px solid {c["line"]};}}
.rm-tiles a {{position: relative; display: block; padding: .8rem 1.2rem .95rem; color: {c["ink"]} !important; text-decoration: none !important; border-left: 1px solid {c["line"]}; line-height: 1.4;}} .rm-tiles a:first-child {{border-left: 0;}} .rm-tiles span::after {{content: " \\203A"; color: {c["muted"]}; font-weight: 400;}} .rm-tiles a[aria-current] span::after {{content: "";}}
.rm-tiles span {{display: block; font-weight: 500; color: {c["muted"]};}} .rm-tiles b {{display: block; font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.25; margin: .1rem 0 .15rem;}} .rm-tiles small {{display: block; font-size: var(--small); color: {c["muted"]};}}
.rm-tiles a[aria-current] {{box-shadow: inset 0 -3px 0 {c["accent"]}; background: {c["panel"]};}} .rm-tiles a[aria-current] span {{color: {c["ink"]}; font-weight: 600;}} .rm-tiles a:hover span {{text-decoration: underline; text-underline-offset: 3px;}}
.rm-tiles .rm-act {{text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 5px;}}
{dials.styles(c)}
.rm-tiles a {{text-align: center;}} .rm-tiles .rd-gauge {{max-width: 13rem; margin: .5rem auto .3rem;}} .rm-tiles .rm-act {{display: inline-block;}}
.rm-tiles .rm-lamps {{display: flex; justify-content: center; align-items: center; gap: .4rem; margin-top: .55rem; font-size: var(--small);}} .rm-lamps .rd-light {{width: .7rem; height: .7rem;}} .rm-tiles .rm-lamps span {{font-weight: 500; color: {c["ink"]}; margin-left: .2rem; text-decoration: none !important;}} .rm-tiles .rm-lamps span::after {{content: "" !important;}}
.rm-signs {{display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 1rem; margin: .4rem 0 0 !important; padding: 0 !important; list-style: none !important;}} .rm-signs li {{margin: 0 !important; padding: .9rem 1rem 1rem !important; border: 1px solid {c["line"]}; border-radius: 10px; line-height: 1.4;}}
.rm-signs .rm-lit {{border-color: {red}; box-shadow: inset 0 3px 0 {red};}} .rm-signs h3 {{display: flex; align-items: baseline; gap: .55rem; margin: 0; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.35;}} .rm-signs h3 .rd-light {{align-self: center;}} .rm-signs h3 span {{flex: 1;}} .rm-signs h3 b {{font-weight: 700;}}
.rm-signs .rd-meter {{margin: .95rem 0 .8rem;}} .rm-signs p {{margin: 0 0 .35rem; font-size: var(--text);}} .rm-signs small {{display: block; font-size: var(--small); color: {c["muted"]};}} .rm-signs small b {{color: {c["ink"]};}} .rm-signs .rm-from {{display: inline;}}
.rm-top {{display: grid; gap: 1.5rem;}}

.rm-top table, .rm-table {{width: 100%; border-collapse: collapse; font-size: var(--table); line-height: 1.4;}}
.rm-top :is(td, th), .rm-table :is(td, th) {{border: 0; border-top: 1px solid {c["line"]}; padding: .7rem .8rem; text-align: right; font-weight: 400; vertical-align: middle; font-variant-numeric: tabular-nums;}}
.rm-top :is(td, th) + :is(td, th), .rm-table :is(td, th) + :is(td, th) {{border-left: 1px solid {c["line"]};}} .rm-top :is(td, th):first-child, .rm-table :is(td, th):first-child {{text-align: left; padding-left: 0;}} .rm-top :is(td, th):nth-child(4), .rm-table :is(td, th):last-child {{padding-right: 0;}}
.rm-top thead th, .rm-table thead th {{border-top: 0; font-size: var(--small); font-weight: 500; color: {c["muted"]}; padding-top: .2rem; padding-bottom: .5rem; vertical-align: bottom;}}
.rm-top td b {{font-weight: 600;}} .rm-top td small {{display: block; font-size: var(--small); color: {c["muted"]};}} .rm-top td:nth-child(3) {{font-weight: 600;}}
.rm-on, .rm-off {{display: inline-block; min-width: 2.6rem; text-align: center; border-radius: 6px; padding: .05rem .45rem; font-weight: 600; background: {c["watch_back"]}; color: {c["ink"]};}} .rm-off {{background: none; color: {c["muted"]}; font-weight: 400;}}
.rm-top td:nth-child(n + 2) {{white-space: nowrap;}} .rm-top :is(td, th):nth-child(2) {{text-align: center;}} .rm-top th:nth-child(n + 2) {{width: 9.6rem;}} .rm-top td small + small {{margin-top: .1rem;}} .rm-top td:first-child small:first-of-type {{color: {c["ink"]};}}
.rm-grid :is(td, th):nth-child(n + 3) {{text-align: center; color: {c["muted"]};}} .rm-grid td.rm-yes {{color: {c["ink"]}; font-weight: 600; background: {c["watch_back"]};}}
.rm-feared summary {{font-size: var(--text) !important;}} .rm-feared ul {{margin: .7rem 0 0 !important; padding: 0 !important; list-style: none !important;}} .rm-feared li {{margin: 0 0 .7rem !important; padding: 0 !important; line-height: 1.5;}} .rm-feared b {{font-weight: 600;}}
.rm-more h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .6rem; padding: 0; line-height: 1.4;}} .rm-more p {{margin: .8rem 0 0; font-size: var(--small); color: {c["muted"]}; line-height: 1.5;}}
.rm-bars {{display: grid; gap: .55rem;}} .rm-bars div {{display: grid; grid-template-columns: 5.4rem minmax(0, 1fr); gap: .7rem; align-items: center; color: {c["muted"]}; font-size: var(--table);}} .rm-bars em {{display: flex; gap: .7rem; align-items: center; font-style: normal;}} .rm-bars i {{flex: 0 0 auto; height: 12px; border-radius: 3px; background: {c["bars"]};}} .rm-bars b {{font-weight: 400; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums;}}
.rm-bars .now {{color: {c["ink"]}; font-weight: 600;}} .rm-bars .now b {{font-weight: 600;}} .rm-bars .now i {{background: {c["mark"]};}}
.rm-line {{position: relative; display: grid; gap: .9rem; padding: .3rem 0 1.6rem;}} .rm-line > section {{position: relative; display: grid; grid-template-columns: 15rem minmax(0, 1fr); gap: 1rem; align-items: center; line-height: 1.3;}} .rm-line u {{position: relative; display: block; height: 24px; background: {c["panel"]}; text-decoration: none; overflow: hidden;}}
.rm-line u i {{position: absolute; top: 6px; bottom: 6px; background: {c["mark"]}; min-width: 2px;}} .rm-back {{position: absolute; inset: 0 0 1.6rem 16rem;}} .rm-back i {{position: absolute; top: 0; bottom: 0; background: #cf2b2b; opacity: .28;}} .rm-years {{position: absolute; left: 16rem; right: 0; bottom: 0; height: 1.2rem;}} .rm-years span {{position: absolute; transform: translateX(-50%); font-size: var(--small); color: {c["muted"]};}}
.rm-years .rm-end {{right: 0; transform: none;}} .rm-key {{display: flex; flex-wrap: wrap; gap: .2rem 1.4rem; font-size: var(--small); color: {c["muted"]}; margin: 0 0 .7rem;}} .rm-key span::before {{content: ""; display: inline-block; width: .8rem; height: .8rem; margin-right: .4rem; vertical-align: -.1rem; background: {c["mark"]};}} .rm-key .bad::before {{background: #cf2b2b; opacity: .3;}}
.rm-note {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5; margin: .8rem 0 0;}} .rm-note a, .rm-own a {{color: {c["link"]}; text-decoration: underline;}}
.rm-tiles em {{font-style: normal;}} .rm-from, .rm-top .rm-say {{display: none;}} .rm-high .rm-bars {{gap: 1.05rem;}} .rm-high .rm-bars div {{grid-template-columns: 9.4rem minmax(0, 1fr);}}
.rm-own {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0 !important; padding: 0 !important; list-style: none !important;}} .rm-own li {{margin: 0 !important; padding: .2rem 1.6rem !important; border-left: 1px solid {c["line"]}; line-height: 1.5;}} .rm-own li:first-child {{border-left: 0; padding-left: 0 !important;}}
.rm-own span {{display: block; color: {c["muted"]};}} .rm-own b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.3; letter-spacing: -.02em;}} .rm-own p {{margin: 0;}}
.rm-example {{margin-top: 1.4rem !important;}} .rm-go:first-child {{margin-top: .3rem;}} .rm-go {{display: inline-block; margin-top: 1.1rem; padding: .65rem 1.3rem; border-radius: 8px; background: {c["accent"]}; color: {c["on_accent"]} !important; font-weight: 600; text-decoration: none !important;}}
.st-key-block_followed .rm-bars div:not(.now) i {{opacity: .4;}} .rm-few .rm-all {{display: block !important;}} .rm-few:not(:has(.rm-all[open])) .rm-bars div:nth-child(n + 6) {{display: none;}} .rm-more + .rm-how {{margin-top: 1.6rem;}} .st-key-block_followed .rm-bars {{gap: 1.05rem;}} .st-key-block_followed .rm-bars i {{height: 16px;}}
.rm-all {{display: none;}} .rm-all summary {{list-style: none; cursor: pointer; margin-top: .7rem; min-height: 44px; padding: 0 .9rem; display: flex; align-items: center; border: 1px solid {c["line"]}; border-radius: 8px; font-weight: 500;}} .rm-all summary::-webkit-details-marker {{display: none;}} .rm-all[open] summary {{display: none;}}
.rm-how summary {{cursor: pointer; font-size: var(--block-title); font-weight: 600; line-height: 1.4;}} .rm-how ul {{margin: .6rem 0 0; padding-left: 1.2rem;}} .rm-how li {{line-height: 1.55; margin-bottom: .35rem;}}
@media (max-width: 900px) {{
  .rm-own {{grid-template-columns: minmax(0, 1fr);}} .rm-own li, .rm-own li:first-child {{border-left: 0; border-top: 1px solid {c["line"]}; padding: .8rem 0 !important;}} .rm-own li:first-child {{border-top: 0;}}
}}
@media (max-width: 640px) {{
  .rm-tiles {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .rm-tiles a, .rm-tiles a:first-child {{padding: .6rem .7rem .7rem;}} .rm-tiles a:nth-child(3) {{border-left: 0;}} .rm-tiles a:nth-child(n + 3) {{border-top: 1px solid {c["line"]};}} .rm-tiles b {{font-size: var(--block-title);}}
  .rm-top :is(td, th), .rm-table :is(td, th) {{padding: .65rem .4rem;}} .rm-table td {{white-space: nowrap;}} .rm-rule {{display: none !important;}} .rm-from {{display: inline;}} .rm-tiles em {{display: none;}} .rm-top thead {{display: none;}} .rm-top caption {{display: block; text-align: left; font-size: var(--small); color: {c["muted"]}; padding-bottom: .5rem;}} .rm-top :is(table, tbody) {{display: block;}} .rm-top tr {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .35rem .8rem; border-top: 1px solid {c["line"]}; padding: .8rem 0;}} .rm-top td {{border: 0 !important; padding: 0 !important; white-space: normal !important;}} .rm-top td:nth-child(2) {{text-align: right !important;}} .rm-on {{min-width: 0;}} .rm-off {{min-width: 0; padding-right: 0;}}
  .rm-top td:nth-child(3), .rm-top td:nth-child(4) {{display: none;}} .rm-top .rm-say {{display: block; grid-column: 1 / -1; font-size: var(--small); text-align: left !important; font-weight: 500;}}
  .rm-grid :is(td, th):nth-child(2) {{display: none;}} .rm-grid :is(td, th) {{padding-left: .25rem; padding-right: .25rem;}} .rm-grid :is(td, th):last-child {{padding-right: .25rem;}}
  .rm-all {{display: block;}} .rm-fold:not(:has(.rm-all[open])) :is(tbody tr, .rm-bars div, .wn-list > *):nth-child(n + 6) {{display: none;}} .rm-grid span {{display: none;}} .rm-high .rm-bars {{gap: .55rem;}} [data-testid="stHorizontalBlock"]:has(.rm-fold) {{gap: 1rem !important;}}
  .rm-line {{gap: 0;}} .rm-line u {{height: 30px;}} .rm-line > section {{grid-template-columns: minmax(0, 1fr); gap: 0;}} .rm-line > section > span {{position: relative; z-index: 2; background: {c["surface"]}; padding: .8rem 0 .25rem;}} .rm-line > section:first-child > span {{padding-top: 0;}}  .rm-back {{left: 0; top: 1.7rem;}} .rm-years {{left: 0;}} .rm-years span:nth-child(even) {{display: none;}}
}}
</style>""")


# ---------------------------------------------------------------- the four answers on top

def warned_companies():
    """(year, share of companies warned by their exchange or lenders in it, the table), or None."""
    table = data.load("risk_companies")
    return None if table.empty else (int(table["year"].iloc[-1]), float(table["warned"].iloc[-1] / table["companies"].iloc[-1]), table)


def usual(share, average):
    """How a share compares with the average one."""
    return dials.HIGHER if share >= HIGHER * average else dials.LOWER if share <= LOWER * average else dials.ABOUT


def average(found, part):
    """How often trouble came after all months together, with any number of signs on."""
    groups = found[4][part][0].values()
    return sum(months * share for months, share in groups) / sum(months for months, _ in groups)


def verdict(found):
    """The page's first sentence: what usually followed times like now, or None if trouble did."""
    after = {(True, True): "big fall or recession", (False, True): "recession", (True, False): "big fall"}.get(tuple(state(found, part)[1] < .5 for part in risk.AFTER))
    raised = [NAMES[part].lower() for part in risk.AFTER if usual(state(found, part)[1], average(found, part)) == dials.HIGHER]
    start = f"{' and '.join(raised).capitalize()} risk is higher than usual, but after" if raised else "After"
    return after and f"{start} most times like this, no {after} came within a year. Not a forecast."


def answers(found):
    """{part: (how its risk compares with usual, the figures behind that, where its needle stands)} of each part that has figures."""
    told, place = {}, lambda share, all_of, every: dials.place_of(share, all_of, min(every), max(every), LOWER, HIGHER)
    if found:
        for name, what in ((MARKET, "A 20% fall"), (ECONOMY, "A recession")):
            share, all_months = state(found, name)[1], average(found, name)
            told[name] = usual(share, all_months), f"{what} came<em> within a year</em> {share * 100:.0f} times in 100, usually {all_months * 100:.0f}", place(share, all_months, [one for _, one in found[4][name][0].values()])
    if warned := warned_companies():
        year, share, table = warned
        shares = table["warned"] / table["companies"]
        told[COMPANIES] = usual(share, shares.mean()), f"{share * 100:.0f} in 100<em> companies</em> were warned in {year}, usually {shares.mean() * 100:.0f}", place(share, shares.mean(), list(shares))
    return told


def is_near(found, key):
    """Whether a sign that is off is close to turning on."""
    return not found[5][key] and dials.way(found[1]["figures"][key], CALM[key], LIMITS[key]) >= dials.NEAR


def light(found, key):
    return dials.light(found[5][key], is_near(found, key))


def word(found, key):
    on, near = found[5][key], is_near(found, key)
    return f'<b class="rd-word{" rd-lit" if on else " rd-near" if near else ""}">{"On" if on else "Close" if near else "Off"}</b>'


def lamps(found, part):
    """The clear signs of a part as a row of small lights."""
    keys, on = ordered(found, part), found[5]
    return f'<em class="rm-lamps">{"".join(light(found, key) for key in keys)}<span>{sum(on[key] for key in keys)} of {len(keys)} on</span></em>'


def tiles_html(found, part):
    told = answers(found) | {YOURS: ("Check Yours", "Your largest sector, company and warnings", None)}
    known = {dials.LOWER, dials.ABOUT, dials.HIGHER}
    return '<nav class="rm-tiles" aria-label="Kinds of risk">' + "".join(
        f'<a href="{address(name)}" target="_self"{" aria-current=page" if name == part else ""}><span>{TILES[name]}</span>{dials.gauge(TILES[name], told[name][0] if told[name][0] in known else None, told[name][2])}'
        f'<b{MARKS.get(told[name][0], "")}>{told[name][0]}</b><small>{told[name][1]}</small>{lamps(found, name) if name in risk.AFTER else ""}</a>' for name in NAMES if name in told) + "</nav>"


# ---------------------------------------------------------------- the signs

def now_text(key, now):
    """Where a sign stands today."""
    value, level = now["figures"][key], now["level"]
    points = f"{'up' if value > 0 else 'down'} {abs(value):.2f} points in a year"
    return {
        "trend": lambda: f"{abs(value):.1%} {'below' if value < 0 else 'above'} its 200-day average", "rough": lambda: f"{value:.2%} a day on average<span class='rm-from'>, turns on at 1%</span>", "runup": lambda: f"{'Up' if value > 0 else 'Down'} {abs(value):.0%}", "rates": lambda: points.capitalize(),
        "lenders": lambda: f"Up {value:.2f} points from its low<span class='rm-from'>, turns on at 0.50</span>" if value > 0 else "At its low of the past year", "curve": lambda: f"The government pays {level['y1']:.2f}% for 1 year and {level['y10']:.2f}% for 10",
        "jobs": lambda: f"{level['jobs']:.1f}%, " + (f"up {value:.1f} points" if value >= .05 else "no higher than its low") + '<span class="rm-from">, turns on at 0.5</span>', "output": lambda: f"{abs(value):.1%} {'more' if value >= 0 else 'less'} than a year ago",
        "late": lambda: f"{level['late']:.2f}%, {points}<span class='rm-from'>, turns on at 0.25</span>", "prices": lambda: f"{value:.1f}%",
    }[key]()


def short_day(day, today):
    """Nov 20 for a day of the past ten months, Aug 2024 for one of the past years, and only the year before that."""
    day, today = pd.Timestamp(day), pd.Timestamp(today)
    return day_of(day, False) if (today - day).days < 300 else f"{day:%b %Y}" if (today - day).days < 1100 else f"{day.year}"


def weak(rate):
    """The half of the record in which a sign made no clear difference."""
    (_, after, without), (half, late, quiet) = rate.halves
    first, second, when = (late, quiet, "Since") if late < risk.CLEAR * quiet else (after, without, "Before")
    return f"{when} {half}, it came {first * 100:.0f} times after it and {second * 100:.0f} times when it was off."


def others_html(found, part):
    """The signs that many people fear and that trouble didn't follow clearly more often."""
    _, _, rates, warned, _, on = found
    others = [key for key in risk.signs_of(part) if key not in warned[part]]
    if not others:
        return ""
    return f'<details class="rm-how rm-feared"><summary>Often Feared, but No Clear Sign</summary><ul>' + "".join(
        f'<li><b>{html.escape(risk.SIGNS[key].name)}</b>, {"on" if on[key] else "off"} now. {"A big fall" if part == MARKET else "A recession"} came after it {rates[key].after * 100:.0f} times in 100, and {rates[key].without * 100:.0f} times when it was off. {weak(rates[key])}</li>' for key in others) + '</ul><p class="rm-note">We call it clear only if trouble came 1.5 times as often after it, in both halves of the record.</p></details>'


def ordered(found, part):
    """The clear signs: those that are on first, then by how often trouble followed."""
    _, _, rates, warned, _, on = found
    return sorted(warned[part], key=lambda key: (not on[key], -rates[key].after))


def signs_html(found, part):
    """Each clear sign as a light, with a scale that shows how close it is to turning on."""
    _, now, rates, _, _, on = found
    what = "a big fall" if part == MARKET else "a recession"
    return '<ul class="rm-signs">' + "".join(
        f'<li{" class=rm-lit" if on[key] else ""}><h3>{light(found, key)}<span>{html.escape(risk.SIGNS[key].name)}</span>{word(found, key)}</h3>{dials.meter(now["figures"][key], CALM[key], LIMITS[key])}'
        f'<p>{now_text(key, now)}</p><small>{"On" if on[key] else "Off"} since <span class="rm-day">{short_day(now["since"][key], now["when"]["closes"])}</span>. While on, {what} followed <b>{rates[key].after * 100:.0f}</b> times in 100. While off, {rates[key].without * 100:.0f}.</small></li>' for key in ordered(found, part)) + "</ul>"


def bars_html(found, part):
    number = state(found, part)[0]
    groups = found[4][part][0]
    most, last = max(share for _, share in groups.values()), max(groups)
    named = lambda count: "No Light" if not count else f"{count}{'+' if count == last and last < len(found[3][part]) else ''} Light{'s' if count > 1 or count == last else ''}"  # noqa: E731
    color = lambda share: {dials.LOWER: "low", dials.ABOUT: "mid", dials.HIGHER: "high"}[usual(share, average(found, part))]  # noqa: E731
    rows = "".join(f'<div class="{"now" if count == min(number, last) else ""}"><span>{named(count)}</span><em><i class="rd-{color(share)}" style="width: calc((100% - 5.2rem) * {share / most:.3f})"></i><b>{in_100(share)}</b></em></div>' for count, (_, share) in groups.items())
    return f'<div class="rm-more"><div class="rm-bars">{rows}</div></div>'


def timeline_html(found, part):
    table, now, _, warned, _, _ = found
    start, end = pd.Period(risk.FIRST, "M"), table["day"].iloc[-1].to_period("M") + 1
    place = lambda first, last: f"left: {(first - start).n / (end - start).n * 100:.2f}%; width: {(last + 1 - first).n / (end - start).n * 100:.2f}%"  # noqa: E731
    bad = [(max(pd.Period(high[:7], "M"), start), pd.Period(low[:7], "M")) for high, low, _, _ in now["falls"]] if part == MARKET else [(pd.Period(first, "M"), pd.Period(last, "M")) for first, last in risk.RECESSIONS]
    rows = ""
    for key in ordered(found, part):
        begun = pd.Period(table.loc[table[key].notna(), "day"].iloc[0], "M")
        since = f" (from {begun.year})" if begun.year > start.year + 1 else ""
        rows += f'<section><span>{html.escape(risk.SIGNS[key].name)}{since}</span><u>{"".join(f"""<i style="{place(*run)}"></i>""" for run in risk.runs(table, key))}</u></section>'
    years = "".join(f'<span style="left: {(pd.Period(f"{year}-01", "M") - start).n / (end - start).n * 100:.2f}%">{year}</span>' for year in range(1970, end.year, 10)) + '<span class="rm-end">Today</span>'
    return (f'<div class="rm-key"><span>Sign on</span><span class="bad">{"S&amp;P 500 falling 20% or more, from high to low" if part == MARKET else "Recession"}</span></div>'
            f'<div class="rm-line">{rows}<div class="rm-back">{"".join(f"""<i style="{place(*one)}"></i>""" for one in bad)}</div><div class="rm-years">{years}</div></div>')


def length(first, last):
    months = round((pd.Timestamp(last) - pd.Timestamp(first)).days / 30.44)
    return f"{months} month{'s' if months != 1 else ''}" if months < 24 else f"{months / 12:.1f} years"


def show_all(many):
    """The button that opens the rest of a long list on phones. Computers show all of it."""
    return f'<details class="rm-all"><summary>&#8250;&ensp;Show All {many}</summary></details>' if many > 5 else ""


def falls_html(now):
    rows = "".join(f'<tr><td>{month_of(high[:7])}</td><td>{abs(depth):.0%}</td><td>{length(high, low)}</td><td>{length(low, back) if back else "Not yet"}</td></tr>' for high, low, depth, back in reversed(now["falls"]))
    return f'<table class="rm-table"><thead><tr><th>Began</th><th>Fell</th><th>High to Low</th><th>Low to New High</th></tr></thead><tbody>{rows}</tbody></table>'


def before_html(found):
    """The recessions, and which signs were on in the year before each."""
    table, keys, rows = found[0], ordered(found, ECONOMY), ""
    for first, last in reversed(risk.RECESSIONS):
        begun = pd.Period(first, "M")
        year = table[table["day"].dt.to_period("M").between(begun - 12, begun - 1)]
        cell = lambda key: '<td class="rm-yes">On</td>' if year[key].eq(1).any() else "<td>n/a</td>" if year[key].isna().all() else "<td>Off</td>"  # noqa: E731
        rows += f'<tr><td>{begun.start_time:%b %Y}</td><td>{(pd.Period(last, "M") - begun).n + 1}<span> months</span></td>{"".join(map(cell, keys))}</tr>'
    return f'<table class="rm-table rm-grid"><thead><tr><th>First Month</th><th>Months</th>{"".join(f"<th>{SHORT[key]}</th>" for key in keys)}</tr></thead><tbody>{rows}</tbody></table>'


def draw_sectors():
    closes = data.load("funds")
    known = [ticker for ticker in SECTORS if ticker in closes]
    if not known:
        return
    prices = closes[known].dropna(how="all").iloc[-252:]
    down = (prices.ffill().iloc[-1] / prices.max() - 1).sort_values()
    most = min(down.min(), -.01)
    rows = "".join(f'<div class="{"now" if n == 0 else ""}"><span>{SECTORS[ticker]}</span><em><i style="width: calc((100% - 3rem) * {value / most:.3f})"></i><b>{abs(value):.0%}</b></em></div>' for n, (ticker, value) in enumerate(down.items()))
    with blocks.block("industries", f"{SECTORS[down.index[0]]} Has Fallen Most", "How far each industry is below its highest close of the past year.", fill=True):
        st.html(f'<div class="rm-high rm-fold rm-few"><div class="rm-bars">{rows}</div>{show_all(len(down))}</div><p class="rm-note">Funds that hold the S&amp;P 500 companies of each industry, with dividends, to {day_of(prices.index[-1])}.</p>')


def counted_in(found, part):
    """How many falls or recessions the numbers rest on."""
    first = state(found, part)[3]
    many = sum(fall[0] >= f"{first}" for fall in found[1]["falls"]) if part == MARKET else sum(run[0] >= f"{first}" for run in risk.RECESSIONS)
    return f"{NUMBERS[many].lower() if many < 6 else many} {'big falls' if part == MARKET else 'recessions'} since {first}"


def headline(found, part):
    """The block's title."""
    number, signs = state(found, part)[0], len(found[3][part])
    return f"{NUMBERS[number]} of {NUMBERS[signs]} Warning Lights {'Is' if number == 1 else 'Are'} On" if number else f"No Warning Light Is On"


def source_of(found, part):
    when = found[1]["when"]
    return (f"S&amp;P 500 closes to {day_of(when['closes'])} (Yahoo Finance). Companies' rates for {month_of(when['extra'])} (US Treasury) and government rates to {day_of(when['rates'])} (Federal Reserve)." if part == MARKET else
            f"Rates to {day_of(when['rates'])}, factory output for {month_of(when['output'])} and late loans for {when['late'][:4]}, quarter {when['late'][-1]} (Federal Reserve). Unemployment for {month_of(when['jobs'])} and prices for {month_of(when['prices'])} (Labor Department, through the OECD).")


def draw_signs(found, part):
    with blocks.block("signs", headline(found, part), "Each bar shows how close a sign is to its line. Past the line, its light turns on."):
        st.html(signs_html(found, part) + f'<p class="rm-note">{source_of(found, part)}</p>')


def draw_followed(found, part):
    with blocks.block("followed", f"How Often {'a Big Fall' if part == MARKET else 'a Recession'} Followed", f"Within a year, by the number of lights on. Bold is today. From only {counted_in(found, part)}.", fill=True):
        st.html(bars_html(found, part) + others_html(found, part))


def draw_since(found, part):
    with blocks.block("since", f"The Record Since {risk.FIRST[:4]}", "Lights come on late, or come on and nothing happens."):
        st.html(timeline_html(found, part))


def draw_market(found, c):
    draw_signs(found, MARKET)
    left, right = st.columns(2, gap="medium")
    with left:
        draw_followed(found, MARKET)
    with right:
        draw_sectors()
    company_worries_view.draw_link("lead", c)
    draw_since(found, MARKET)
    falls = found[1]["falls"]
    longest = max((fall for fall in falls if fall[3]), key=lambda fall: pd.Timestamp(fall[3]) - pd.Timestamp(fall[0]))
    back = f"The S&amp;P 500 came back from all of them. The longest wait for a new high was {(pd.Timestamp(longest[3]) - pd.Timestamp(longest[0])).days / 365.25:.1f} years." if all(fall[3] for fall in falls) else "It hasn't come back from the newest yet."
    with blocks.block("falls"):
        st.html(f'<details class="rm-how"><summary>{len(falls)} Big Falls Since {falls[0][0][:4]}</summary><p class="rm-note">{back} Closes, without dividends.</p>{falls_html(found[1])}</details>')
    draw_rules(found, MARKET)


def draw_economy(found, c):
    draw_signs(found, ECONOMY)
    draw_followed(found, ECONOMY)
    draw_since(found, ECONOMY)
    table = found[0]
    before = sum(table[table["day"].dt.to_period("M").between(pd.Period(first, "M") - 12, pd.Period(first, "M") - 1)]["curve"].eq(1).any() for first, _ in risk.RECESSIONS)
    with blocks.block("before"):
        st.html(f'<details class="rm-how"><summary>Lights Before the {len(risk.RECESSIONS)} Recessions</summary><p class="rm-note">On at some point in the year before. Short loans warned before {"all" if before == len(risk.RECESSIONS) else before} of them, and also at times when none came. '
                f'Recessions as dated by the National Bureau of Economic Research, which names them only months later.</p>{before_html(found)}</details>')
    draw_rules(found, ECONOMY)


def draw_rules(found, part):
    table, _, rates, _, _, _ = found
    done = table.dropna(subset=risk.AFTER[part])
    after = ("<li><b>Big fall:</b> the S&amp;P 500 closed at least 20% below that day's price at some point in the next 12 months.</li>" if part == MARKET else
             "<li><b>Recession:</b> at least one of the next 12 months was in a recession. That counts months when one had already begun, because nobody knows it at the time.</li>")
    late = "" if part == MARKET else "<li><b>What was known then:</b> each month uses the figures of the month before, and late loans two months after the quarter. They are today's corrected figures, which can differ a little from the first ones.</li>"
    curve = risk.rate(table, "curve", risk.AFTER[risk.MARKET])
    moved = "" if part == ECONOMY else f"<li><b>Moved to Economy:</b> short loans that cost more than long ones. A big fall came after it {curve.after * 100:.0f} times in 100 and without it {curve.without * 100:.0f}. {weak(curve)} We moved it after seeing that, so that nothing stands on both parts.</li>"
    with blocks.block("rules"):
        st.html(
            f'<details class="rm-how"><summary>How It Was Counted</summary><ul><li><b>Days:</b> the last trading day of each month, {done["day"].iloc[0]:%B %Y} to {done["day"].iloc[-1]:%B %Y}, {len(done)} in all. Companies\' rates start in 1985 and late loans in 1986.</li>{after}{late}'
            f"<li><b>Higher or lower than usual:</b> months with as many signs on as today, compared with all months. At least a quarter more often is higher, at least a fifth less often is lower.</li><li><b>A clear sign:</b> trouble followed it at least 1.5 times as often as without it, in the first and in the second half of the record. We wrote this rule down before we saw any result, and we show the signs that failed it.</li>"
            "<li><b>What it doesn't prove:</b> months next to each other share the same fall or recession, so there are far fewer separate cases than months. We chose the signs because they are well known, which makes the past look clearer than the future will be.</li>"
            + moved + "".join(f"<li><b>{html.escape(risk.SIGNS[key].name)}:</b> {html.escape(risk.SIGNS[key].about)}. {html.escape(risk.SIGNS[key].why)}</li>" for key in risk.signs_of(part)) + "</ul></details>")


# ---------------------------------------------------------------- the visitor's own stocks

def own_facts(lots, stocks):
    """What the holdings say about their risk: [(label, figure, sentence)]."""
    funds = store.fund_table()[0]
    names, quotes = store.market_data(stocks)
    quotes, names = book.with_custom(lots, store.only(quotes, [lot["ticker"] for lot in lots]), names)
    table = book.positions(lots, quotes)
    values = table["value"].dropna()
    if values.empty or not values.sum():
        return []
    custom = {lot["ticker"]: lot["kind"] for lot in lots if book.is_custom(lot)}
    share = xray.sector_amounts(table["value"], stocks.set_index("ticker")["sector"].to_dict(), funds, custom).sum()
    share, index, facts = share / share.sum(), xray.sector_exposure(pd.Series({data.benchmark(): 1.0}), {}, funds), []
    inside = share.drop([name for name in xray.OUTSIDE_SECTORS if name in share.index])
    if len(inside) and inside.max() > 0:
        top = inside.idxmax()
        facts.append(("Largest Sector", f"{inside[top]:.0%}", f"is in {html.escape(health.SAID.get(top, top.lower()))}. The S&amp;P 500 has {index.get(top, 0):.0%} there."))
    single = values[[ticker for ticker in values.index if ticker in set(stocks["ticker"])]]
    if len(single):
        top = single.idxmax()
        half = single[top] / values.sum() / 2
        facts.append(("Largest Company", f"{single[top] / values.sum():.0%}", f"is in {html.escape(health.short_name(names.get(top, top)))}. If it halved, you would lose {half:.0%} of your money."))
    held = [ticker for ticker in dict.fromkeys(lot["ticker"] for lot in lots) if ticker in set(stocks["ticker"])]
    warned = [ticker for ticker in held if ticker in own_warnings_view.signs_of(held)]
    say = ", ".join(html.escape(health.short_name(names.get(ticker, ticker))) for ticker in warned[:3]) + (f" and {len(warned) - 3} more" if len(warned) > 3 else "")
    facts.append(("Reported a Warning", f"{len(warned)} of {len(held)}", f"companies in the past four months: {say}." if warned else "companies in the past four months."))
    return facts


def draw_yours(c, load, limit):
    """What the visitor's own holdings have in common: three facts and the whole check of the Portfolio page, so that nobody has to go there for it."""
    stocks, prices = load()
    store.restore(stocks)
    lots = store.lots() if store.is_ready() else []
    example = not lots
    if example:
        lots, _ = store.example()
    facts = own_facts(lots, stocks)
    title = "Example, Not Your Own Stocks" if example else "The Risk in What You Own"
    note = "This is what you see here once you add your own stocks." if example else "Three questions to ask first."
    with blocks.block("yours", title, note):
        shown = f'<ul class="rm-own{" rm-example" if example else ""}">{"".join(f"<li><span>{label}</span><b>{figure}</b><p>{text}</p></li>" for label, figure, text in facts)}</ul>'
        go = '<a class="rm-go" href="/portfolio" target="_self">Add Your Stocks</a>' if example else ""
        said = "With your own, you also see which holdings move together and which cause most of your risk." if example else 'From <a href="/portfolio" target="_self">the portfolio you saved</a>.'
        st.html(f'{go}{shown}<p class="rm-note">{said} It describes what you own and doesn\'t tell you what to do.</p>')
    if example or not facts:
        return
    own_warnings_view.draw(list(dict.fromkeys(lot["ticker"] for lot in lots if not book.is_custom(lot))), c)
    import portfolio_view as whole  # here, as Home uses this file too and needs none of it
    whole.draw_styles(c)
    names, quotes = store.market_data(stocks)
    quotes, names = book.with_custom(lots, store.only(quotes, [lot["ticker"] for lot in lots]), names)
    common, looked, notes = whole.health_of(lots, book.positions(lots, quotes), names, stocks, store.fund_table()[0], prices)
    whole.draw_health([fact for fact in common if not (fact.bars and fact.bars[0][0] == "You")], looked, notes, names)  # the sector is in the block above
    if len({lot["ticker"] for lot in lots}) > 1:  # one holding has nothing to be compared with
        whole.draw_risk_check(lots, stocks, prices, limit, c)
