"""Five years of a boss's pay beside what shareholders, sales and profit did: the tabs of What Bosses Are Paid For, and the picture on US stock pages.

The figures stand in data/boss_pay_years.json.gz. They come from the table "pay versus performance" that each company puts into its yearly letter to
shareholders and tags for computers. Sales and profit are those of its reports to the SEC. visitor_tools/boss_years.js draws the picture.
"""

import gzip
import html
import json
import re
from functools import lru_cache
from pathlib import Path

import streamlit as st

import home_stories
import logos

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "data" / "boss_pay_years.json.gz"
DRAWERS = 48
LARGE = 500  # the companies that the two lists choose from
LISTED = 6
LEAST = 5  # millions in five years. Below this the boss is paid by another company, or lives from shares held before
GAINED = 300  # what $100 became at least, for the list of large gains
NEXT = None  # saves the code of the new page, see script(), and gives its address. Also from fast_site/build.py
SAVE = None  # fast_site/build.py puts in what saves the files and gives the address of their folder. The Streamlit site sends all with the page
_part = st.components.v2.component("offherd_boss_years", isolate_styles=False, js=(ROOT / "visitor_tools" / "boss_years.js").read_text())


# The pairs that the new page opens with. We picked them to show the gap, and pairs() only lets through what fits the rule that the page names
PAIRS = (("PFE", "LLY", "Pfizer and Eli Lilly both make medicines."), ("NKE", "NVDA", "Nike sells shoes, Nvidia makes chips for AI."), ("INTC", "AAPL", "Intel makes computer chips, Apple makes iPhones."), ("CHTR", "GE", "Charter sells internet and cable TV, GE Aerospace builds jet engines."), ("DIS", "CSCO", "Disney makes films and runs parks, Cisco connects computers."), ("PYPL", "GM", "PayPal moves money, General Motors builds cars."))
ALIKE, DOUBLED = 0.1, 200  # how far the pay of a pair may lie apart, and what $100 became at least at the better one


def script():
    """The page as one tool. Its base is the look of Company Fears."""
    folder = ROOT / "visitor_tools"
    return (folder / "pay.js").read_text().replace('"/* pay.css */"', json.dumps((folder / "fears.css").read_text() + (folder / "pay.css").read_text()))


@lru_cache(maxsize=1)
def load():
    """{"companies": {ticker: {name, sector, cap, five: [$100 became, the same at its rivals], before: [sales, profit] of the year before the first,
    line: [[the same, and at its rivals, at the end of each year]] where the letter's years fit, changed: places of years with a new boss, years: [[end, pay, pay by the SEC's second count, share return, sales, profit, bosses]]}}, "test": [...]}. Money is in millions."""
    saved = json.loads(gzip.decompress(FILE.read_bytes()))
    for one in saved["companies"].values():
        one["name"] = home_stories.short_name(one["name"])
    return saved


def drawer(ticker):
    """The file a company is in. The same as in visitor_tools/boss_years.js."""
    number = 0
    for letter in ticker:
        number = (number * 31 + ord(letter)) % 65536
    return number % DRAWERS


def promised(one):
    return sum(year[1] for year in one["years"])


def index(goals):
    """[[ticker, name, sector, years, pay of all years, what $100 became, the same at its rivals, whether its goals were read, sales of the last year]], the largest company first."""
    rows = sorted(load()["companies"].items(), key=lambda pair: -pair[1]["cap"])
    return [[ticker, one["name"], one["sector"], len(one["years"]), round(promised(one), 2), *(one["five"] or [None, None]), int(ticker in goals), one["years"][-1][4]] for ticker, one in rows]


def bosses(one):
    """How many people led the company in these years, and the name if it was one person the whole time."""
    names = {re.sub(r",? (?:jr|sr|ii|iii|iv)\.?$", "", name.lower()).split()[-1]: name for year in one["years"] for name in year[6]}
    many = max(len(names), len(one["changed"]) + 1)
    return many, (next(iter(names.values()), "") or one["boss"] or "") if many == 1 else ""


def pairs():
    """The pairs whose figures still show what the page says: almost the same pay, shareholders of the first lost, those of the second at least doubled their money."""
    found = full()
    return [[lost_, won, words] for lost_, won, words in PAIRS if lost_ in found and won in found and abs(promised(found[lost_]) / promised(found[won]) - 1) <= ALIKE and found[lost_]["five"][0] < 100 and found[won]["five"][0] >= DOUBLED]


def summary():
    """One row a company for the lists of the new page, in the order of its FIELDS: ticker, name, sector, years, pay, $100 became, rivals, pay by the SEC's second count, sales of the last and the first year, net profit
    of all years, how many bosses, the only boss, start and end of the years, day of the letter, and a 1 where the pay only comes if every goal is met. Money is in millions."""
    rows = []
    for ticker, one in load()["companies"].items():
        years = one["years"]
        whole = lambda place: round(sum(year[place] for year in years), 2) if all(year[place] is not None for year in years) else None  # noqa: B023, E731
        rows.append([ticker, one["name"], one["sector"] or "", len(years), whole(1), *(one["five"] or [None, None]), whole(2), years[-1][4], years[0][4], whole(5), *bosses(one), years[0][0], years[-1][0], one["filed"], int(bool(one.get("only")))])
    return sorted(rows, key=lambda row: -(row[8] or 0))


def files(goals, read=None):
    """{name: content} of all that the script asks for. goals: {ticker: (the boss, what the pay depends on as HTML)} where a person read the goals. read: those goals as figures, for the new page."""
    out = {"index.json": index(goals), **{f"{number}.json": {} for number in range(DRAWERS)}, "list.json": summary(), "read.json": {"pairs": pairs(), "test": load()["test"], **(read or {})}}
    for ticker, one in load()["companies"].items():
        out[f"{drawer(ticker)}.json"][ticker] = one | ({"boss": goals[ticker][0], "goals": goals[ticker][1]} if ticker in goals else {})
    return out


def full():
    """The companies that can be compared over five years."""
    return {ticker: one for ticker, one in load()["companies"].items() if one["five"]}


def lost(found):
    return [one for one in found.values() if one["five"][0] < 100]


def lead():
    return f"What bosses were promised, and what their shareholders got, at {len(load()['companies']):,} US companies."


def _write(text):
    return html.escape(str(text).replace("'", "’"), quote=True)


def _money(millions):
    return f"${millions / 1000:.1f}B" if millions >= 999.5 else f"${millions:.0f}M" if millions >= 9.95 else f"${millions:.1f}M"


def _list(title, note, rows, most):
    lines = "".join(f'<li><button type="button" data-company="{_write(ticker)}">{logos.picture(ticker)}<b>{_write(one["name"])}</b>'
                    f'<span class="by-pay"><i style="width: {100 * promised(one) / most:.1f}%"></i><em>{_money(promised(one))}</em></span><span class="by-tag {"down" if one["five"][0] < 100 else "up"}">${one["five"][0]:,.0f}</span></button></li>' for ticker, one in rows)
    return f'<section class="by-b"><h2>{title}</h2><p class="by-note">{note}</p><div class="by-heads"><span>Company</span><span>5-Year Pay</span><span>$100 Became</span></div><ul class="by-list">{lines}</ul></section>'


def big_html():
    found = full()
    down, against = lost(found), [one for one in found.values() if one["five"][1]]
    behind = sum(one["five"][0] < one["five"][1] for one in against)
    large = sorted(found.items(), key=lambda pair: -pair[1]["cap"])[:LARGE]
    worst = sorted((pair for pair in large if pair[1]["five"][0] < 100), key=lambda pair: -promised(pair[1]))[:LISTED]
    best = sorted((pair for pair in large if pair[1]["five"][0] >= GAINED and promised(pair[1]) >= LEAST), key=lambda pair: promised(pair[1]))[:LISTED]
    most = promised(worst[0][1])  # both lists on one scale, so that the bars can be compared
    share = lambda part, whole, words, rest: f'<div class="by-share"><b>{100 * part / whole:.0f}%</b><p>{words}<small>{part:,} of {whole:,} companies</small></p><span><i style="width: {100 * part / whole:.1f}%"></i></span><small class="by-rest">{rest}</small></div>'  # noqa: E731
    test = load()["test"]
    words = ("Lowest", "Lower", "Middle", "Higher", "Highest")
    apart = max(abs(value - 100) for _, value, _ in test)  # each bar is the distance from the middle of the sector, so that a pattern would show
    bar = lambda value: f'<i style="height: {3 * abs(value - 100) / apart:.2f}rem"></i>'  # noqa: E731
    bars = "".join(f'<li><div>{f"<b>${value:.0f}</b>{bar(value)}" if value >= 100 else ""}</div><div>{f"{bar(value)}<b>${value:.0f}</b>" if value < 100 else ""}</div><span>{word}</span></li>' for (_, value, _), word in zip(test, words))
    return f"""<div class="by">
    <section class="by-b"><h2>Did Shareholders Do Well While Bosses Were Paid?</h2><div class="by-shares">{share(len(down), len(found), "lost money for their shareholders over five years", f"Their bosses were promised ${sum(map(promised, down)) / 1000:.0f} billion.")}{share(behind, len(against), "did worse than the rivals they chose themselves", "Each company names the group itself. Often it is an index of its industry.")}</div></section>
    <div class="by-two">{_list("High Pay, Shareholders Lost", f"Most pay among the {LARGE} largest companies where $100 became less than $100. Pay counts every boss of those years", worst, most)}{_list("Low Pay, Large Gains", f"Least pay among the {LARGE} largest where $100 became ${GAINED} or more. A boss who already owns many shares can earn far more from those", best, most)}</div>
    <section class="by-b by-tested"><div><h2>Does Higher Pay Bring Better Returns?</h2><p class="by-lead">Not in these years: there is no pattern.</p><p class="by-note">We put {sum(count for count, _, _ in test):,} companies into five equal groups by the boss’s pay in the first year, counted against their sales. Then we looked at the four years after it.</p><p class="by-note">The line is $100, the middle of each company’s own sector. The bars show how far the middle company of each group ended from it. Companies that failed or were bought since are missing.</p></div><div><ol class="by-test">{bars}</ol><p class="by-note by-axis">The boss’s pay against sales</p></div></section>
    </div>"""


def draw_style(c):
    st.html(f"""<style>
    .by {{color: {c['ink']}; font-size: var(--text); line-height: 1.45;}} .by :is(p, h2, h3, ul, ol, dl, dd) {{margin: 0; padding: 0;}} .by :is(ul, ol) {{list-style: none;}} .by [hidden], .by-off {{display: none !important;}} .by li {{margin: 0;}} .by small, .by-note {{color: {c['muted']}; font-size: var(--small); line-height: 1.45;}} .by b {{font-weight: 600;}}
    .by button {{font: inherit; color: inherit; cursor: pointer;}} .by .logo {{flex: none; width: 2rem; height: 2rem; margin: 0;}} .by h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3;}} .by a {{color: {c['link']}; text-decoration: underline; text-underline-offset: 3px;}}
    .by-tabs {{display: flex; gap: 0 1.6rem; margin: 0 0 1.1rem; border-bottom: 1px solid {c['line']};}} .by-tabs button {{min-height: 2.75rem; padding: 0 .1rem; border: 0; background: none; color: {c['muted']}; font-weight: 500; white-space: nowrap;}} .by-tabs button[aria-selected=true] {{color: {c['accent']}; box-shadow: inset 0 -3px 0 {c['accent']};}} .by button:focus-visible {{outline: 2px solid {c['accent']}; outline-offset: 2px;}}
    .by-b {{padding: 1.2rem 1.3rem; border: 1px solid {c['line']}; border-radius: 14px; background: {c['surface']};}} .by-b + .by-b, .by-two {{margin-top: 1rem;}} .by-two + .by-b {{margin-top: 1rem;}} .by-two {{display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;}} .by-two .by-b {{margin: 0;}} .by-note {{margin-top: .2rem !important; max-width: 62em;}}
    .by-find {{position: relative; display: flex; flex-wrap: wrap; gap: .5rem .5rem; align-items: center; margin-bottom: 1rem;}} .by-find input {{flex: 0 1 24rem; min-width: 0; height: 2.75rem; padding: 0 1rem; border: 1px solid {c['edge']}; border-radius: 10px; background: {c['surface']}; color: {c['ink']}; font: inherit; font-size: var(--text);}} .by-find input:focus {{outline: 2px solid {c['accent']};}}
    .by-sug {{position: absolute; z-index: 5; top: 3rem; left: 0; width: min(24rem, 100%); padding: .3rem; border: 1px solid {c['edge']}; border-radius: 12px; background: {c['surface']};}} .by-sug button {{display: flex; align-items: center; gap: .6rem; width: 100%; min-height: 2.75rem; padding: .2rem .6rem; border: 0; border-radius: 8px; background: none; text-align: left;}} .by-sug button:hover {{background: {c['stripe']};}} .by-sug small {{margin-left: auto;}}
    .by-chips {{display: flex; align-items: center; gap: .4rem; overflow-x: auto; scrollbar-width: none;}} .by-chips span {{flex: none; color: {c['muted']}; font-size: var(--small);}} .by-chips button, .by-pills button {{flex: none; min-height: 2.25rem; padding: 0 .8rem; border: 1px solid {c['line']}; border-radius: 99px; background: {c['surface']}; font-size: var(--small);}} .by-pills button[aria-pressed=true] {{border-color: {c['accent']}; background: {c['tint']}; font-weight: 600;}}
    .by-who {{display: flex; align-items: center; gap: .75rem;}} .by-who .logo {{width: 2.6rem; height: 2.6rem;}} .by-who h2 {{font-size: var(--number); font-weight: 700; line-height: 1.15;}} .by-who small {{display: block;}}
    .by-facts {{display: grid; grid-template-columns: repeat(3, 1fr); margin: 1rem 0 0 !important; padding: .9rem 0 !important; border-block: 1px solid {c['line']};}} .by-facts > div + div {{padding-left: 1.2rem; border-left: 1px solid {c['line']};}} .by-facts dt {{color: {c['muted']}; font-size: var(--small);}} .by-facts dd {{font-size: var(--number); font-weight: 700; line-height: 1.25; font-variant-numeric: tabular-nums;}} .by-facts dd small {{display: block; font-weight: 400;}}
    .by-say {{margin: 1rem 0 0 !important; max-width: 50em; font-size: var(--block-title); line-height: 1.45;}} .by .by-up {{color: {c['up']};}} .by .by-down {{color: {c['tag_down']};}}
    .by-tag {{display: inline-block; min-width: 3.6rem; padding: .1rem .5rem; border-radius: 6px; background: {c['tag_flat']}; color: {c['on_tag']}; font-size: var(--small); font-weight: 600; line-height: 1.6; text-align: center; font-variant-numeric: tabular-nums;}} .by-tag.up {{background: {c['tag_up']};}} .by-tag.down {{background: {c['tag_down']};}}
    .by-chart {{margin-top: 1.2rem;}} .by-line {{display: grid; grid-template-columns: 9.5rem minmax(0, 1fr); gap: 0 1.5rem; padding: .8rem 0; border-top: 1px solid {c['rule']};}} .by-line h3 {{font-size: var(--text); font-weight: 600; line-height: 1.35;}} .by-line h3 + p {{margin-top: .15rem; font-weight: 600; font-variant-numeric: tabular-nums;}} .by-years {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 0 .7rem;}}
    .by-line.names {{padding: 0 0 .35rem; border: 0;}} .by-line.names .by-years span {{text-align: center; font-size: var(--small); font-weight: 600; line-height: 1.35;}} .by-line.names em {{display: block; color: {c['watch']}; font-style: normal; font-weight: 600;}}
    .by-bar {{display: flex; flex-direction: column; justify-content: flex-end; height: 5.2rem;}} .by-bar span {{text-align: center; font-size: var(--small); font-weight: 500; line-height: 1.5; white-space: nowrap; font-variant-numeric: tabular-nums;}} .by-bar i {{display: block; width: min(100%, 4.6rem); margin: 0 auto; border-radius: 4px 4px 0 0; background: {c['bars']};}} .by-bar.pay i {{background: {c['mark']};}} .by-bar.new i {{outline: 2px solid {c['watch_mark']}; outline-offset: 1px;}}
    .by-bar i.up {{background: {c['tag_up']};}} .by-bar i.down {{background: {c['tag_down']}; border-radius: 0 0 4px 4px;}} .by-bar.both {{height: 7rem; justify-content: flex-start;}}
    .by-goals {{display: grid; gap: .25rem; margin-top: .4rem; padding: 1rem 0 0; border-top: 1px solid {c['rule']};}} .by-goals h3 {{font-size: var(--text); font-weight: 600;}} .by-goals small b {{color: {c['ink']};}} .by .by-goals .bp-low {{padding: 0 .4rem; border-radius: 5px; background: {c['watch_back']}; color: {c['watch']}; font-weight: 600;}} .by .by-link {{justify-self: start; min-height: 2.75rem; padding: 0 1rem; margin-top: .3rem; border: 1px solid {c['edge']}; border-radius: 10px; background: {c['surface']}; font-weight: 600;}} a.by-link {{display: inline-flex; align-items: center; margin-top: .8rem; color: {c['ink']} !important; text-decoration: none !important;}} .by-short {{display: none;}} .bp-item {{scroll-margin-top: 9rem;}} .st-key-by_big {{margin-top: -1rem;}} .st-key-by_goals {{margin-top: -2rem;}}
    .by-more summary {{display: inline-flex; align-items: center; min-height: 2.75rem; font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}} .by-more details ul {{padding: .2rem 0 .4rem;}} .by-seek {{width: min(24rem, 100%); height: 2.75rem; margin-top: .8rem; padding: 0 1rem; border: 1px solid {c['edge']}; border-radius: 10px; background: {c['surface']}; color: {c['ink']}; font: inherit; font-size: var(--text);}} .by-clear {{min-height: 2.75rem; border: 0; background: none; text-decoration: underline; text-underline-offset: 3px;}} .by-line.names small {{align-self: end;}}
    .by-more {{display: grid; gap: .5rem; margin-top: 1rem; max-width: 62em;}} .by-more ul {{display: grid; gap: .5rem;}}
    .by-shares {{display: grid; grid-template-columns: 1fr 1fr; gap: 1rem 3rem; margin-top: .9rem;}} .by-share {{display: grid; grid-template-columns: auto 1fr; gap: .4rem 1rem; align-items: center;}} .by-share > b {{font-size: var(--number); font-weight: 700; line-height: 1;}} .by-share p small {{display: block;}} .by-share > span {{grid-column: 1 / 3; height: .7rem; border-radius: 99px; background: {c['bars']}; overflow: hidden;}} .by-share > span i {{display: block; height: 100%; background: {c['tag_down']};}} .by-rest {{grid-column: 1 / 3;}}
    .by-heads, .by-list button {{display: grid; grid-template-columns: 2rem minmax(0, 1fr) minmax(0, 1fr) 5.6rem; gap: 0 .7rem; align-items: center;}} .by-heads {{margin-top: .7rem; padding-bottom: .4rem; color: {c['muted']}; font-size: var(--small);}} .by-heads span:first-child {{grid-column: 1 / 3;}} .by-heads span:last-child {{text-align: right; white-space: nowrap;}} .by-list button {{width: 100%; min-height: 3rem; padding: .25rem 0; border: 0; border-top: 1px solid {c['rule']}; background: none; text-align: left;}} .by-list button:hover {{background: {c['stripe']};}} .by-list b {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .by-list .by-tag {{justify-self: end;}}
    .by-pay {{display: flex; align-items: center; gap: .5rem;}} .by-pay i {{height: .8rem; min-width: 2px; border-radius: 3px; background: {c['mark']};}} .by-pay em {{font-style: normal; font-size: var(--small); font-variant-numeric: tabular-nums;}} .by-pay {{display: grid; grid-template-columns: minmax(0, 1fr) 3.4rem;}}
    .by-test {{display: grid; grid-template-columns: repeat(5, 1fr); margin: 0 !important; text-align: center;}} .by-test li {{display: grid; grid-template-rows: 4.7rem 4.7rem auto;}} .by-test div {{display: flex; flex-direction: column; align-items: center;}} .by-test div:first-child {{justify-content: flex-end; border-bottom: 1px solid {c['edge']};}} .by-test i {{width: min(70%, 4.6rem); background: {c['mark']};}} .by-test div:first-child i {{border-radius: 4px 4px 0 0;}} .by-test div + div i {{border-radius: 0 0 4px 4px;}} .by-test span {{color: {c['muted']}; font-size: var(--small);}} .by .by-axis {{text-align: center; max-width: none;}}
    .by-tested {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 1rem 3rem; align-items: end;}} .by-tested > div {{align-self: start;}} .by .by-lead {{margin: .5rem 0 .4rem; font-size: var(--block-title); font-weight: 600;}}
    .by-pills {{display: flex; flex-wrap: wrap; gap: .45rem; margin: .8rem 0;}} .by-pills select {{min-height: 2.25rem; max-width: 100%; padding: 0 .6rem; border: 1px solid {c['line']}; border-radius: 99px; background: {c['surface']}; color: {c['ink']}; font: inherit; font-size: var(--small);}} .by-pills i {{margin-left: .35rem; color: {c['muted']}; font-style: normal;}}
    .by table {{width: 100%; margin: 0; border-collapse: collapse; font-variant-numeric: tabular-nums;}} .by :is(th, td) {{padding: .55rem 0 .55rem 1rem; border: 0; border-bottom: 1px solid {c['rule']}; background: none; color: {c['ink']}; font-size: var(--table); font-weight: 400; text-align: right;}} .by :is(th, td):first-child {{padding-left: 0; text-align: left;}} .by thead button {{padding: .3rem 0; border: 0; background: none; color: {c['muted']}; font-size: var(--small); text-align: inherit;}} .by thead button[aria-pressed=true] {{color: {c['ink']}; font-weight: 600;}}
    .by td button {{display: flex; align-items: center; gap: .7rem; min-height: 2.4rem; padding: 0; border: 0; background: none; font-weight: 600; text-align: left;}} .by-next {{display: block; width: 100%; min-height: 2.75rem; border: 0; background: none; font-weight: 600;}}
    .by tbody tr {{cursor: pointer;}} .by tbody tr:hover {{background: {c['stripe']};}}
    @media (max-width: 700px) {{
      .by-wide {{display: none;}}
      .by-tabs {{gap: 0; justify-content: space-between;}} .by-tabs button {{font-size: var(--text);}} .by-long {{display: none;}} .by-short {{display: inline;}} .by-b {{padding: 1rem;}} .by-two, .by-shares, .by-tested {{grid-template-columns: minmax(0, 1fr);}} .by-find {{margin-bottom: .8rem;}} .by-find input {{flex: 1 1 100%;}} .by-chips {{max-width: 100%;}}
      .by-facts > div + div {{padding-left: .7rem;}} .by-facts dd {{font-size: var(--block-title);}} .by-say {{font-size: var(--text);}} .by-line {{grid-template-columns: minmax(0, 1fr); gap: .3rem;}} .by-line.names > small:empty {{display: none;}} .by-chips button, .by-pills button, .by-pills select, .by thead button {{min-height: 2.75rem;}} [data-part=one]:not([hidden]) {{display: flex; flex-direction: column; position: relative;}} .by-find {{display: contents;}} .by-find input {{flex: none; width: 100%; margin-bottom: .7rem;}} .by-chips {{order: 3; margin-top: .8rem;}} .by-line h3 {{display: inline;}} .by-line > div:first-child {{display: flex; justify-content: space-between; gap: 1rem;}} .by-line h3 + p {{margin: 0;}} .by-years {{gap: 0 .35rem;}}
      .by-list button, .by-heads {{grid-template-columns: 2rem minmax(0, 1fr) 4.9rem 5.3rem; gap: 0 .4rem;}} .by-list .by-pay {{display: block; text-align: right;}} .by-pay i {{display: none;}} .by-heads span:nth-child(2) {{text-align: right;}} .by-list b {{white-space: normal;}} .by-tag {{min-width: 3.2rem; padding: .1rem .3rem;}} .by :is(th, td) {{padding-left: .6rem;}} .by td .logo {{display: none;}}
    }}
    </style>""")


def draw_tabs(goals, read=None):
    """The tabs above the page. The script shows one of the parts at a time. With NEXT it starts the tool in pay.js, and the written parts
    below are for browsers without scripts, and for the older page if the tool doesn't load."""
    if NEXT:
        st.html("<style>@media (scripting: enabled) {.block-container:not(.older) :is(.tl-head, .st-key-by_big, .st-key-by_goals) {display: none;}}</style>")
    _part(key="boss_years", data={"file": SAVE(goals, read), **({"next": NEXT()} if NEXT else {})} if SAVE else {"files": files(goals)})


def headline(ticker, name):
    """What was promised, and what $100 in the shares became, in a sentence for a stock page."""
    one = load()["companies"][ticker]
    said = f"{name} promised its boss{'es' if one['changed'] else ''} {_money(promised(one))} over {('two', 'three', 'four', 'five')[len(one['years']) - 2]} years."
    if not one["five"]:
        return said
    rivals = f", against ${one['five'][1]:,.0f} at its rivals" if one["five"][1] else ""
    return f"{said} $100 in the shares became ${one['five'][0]:,.0f}{rivals}."


def draw_company(ticker, c, boss=""):
    """The picture of one company, on its stock page."""
    draw_style(c)
    _part(key="boss_years", data={"one": load()["companies"][ticker] | ({"boss": boss} if boss else {}), "ticker": ticker})


def has(ticker):
    return ticker in load()["companies"]
