"""The stocks on the most ready-made lists, for a tab of the Screener: one row each, with a block for every list it is on.

    board_html(stocks, day, first)    stocks are Stock rows, day says when the counts were taken that they are compared with
    counted(matches, keys, changes)   {ticker: lists it was on then}

No Streamlit. The blocks count, and the names of the lists beside them say why, since a count alone means little.
"""

import html
from typing import NamedTuple
from urllib.parse import quote

import list_board
import list_picture
import live_marks as live
import market_board as board


class Stock(NamedTuple):
    ticker: str
    short: str  # as it is shown
    company: str
    price: str
    change: float | None  # on the last day, in percent
    good: list  # (key, name, what it looks for in a word or two) of each list
    bad: list  # the same for warnings
    was: int | None  # good lists it was on about a week ago
    chart: str | None  # address of a picture
    notes: list = ()  # (kind, words) of what else to look out for, from list_board.warnings()


class Line(NamedTuple):
    """One stock in the grid."""
    ticker: str
    short: str
    company: str
    count: int  # of good lists
    was: int | None
    kinds: int
    size: str
    notes: list
    on: set  # keys of its lists


def counted(now, changes):
    """{ticker: lists it was on then}. now is {ticker: lists today}, changes what list_history says of each of these lists. None without a saved day for each."""
    if not changes or any(change is None for change in changes):
        return None
    was = dict(now)
    for change in changes:
        for ticker in change.joined:
            if ticker in was:
                was[ticker] -= 1
        for ticker in change.left:
            if ticker in was:
                was[ticker] += 1
    return was


def _moved(stock, since):
    if stock.was is None or stock.was == len(stock.good):
        return ""
    return f"<small>Was {stock.was} on {since}</small>"


def _kinds(stock):
    """What the lists look for, each once, for a phone. Those of no kind say their own name."""
    said = {}
    for _, name, kind in stock.good:
        said[kind or name] = said.get(kind or name, 0) + 1
    return "".join(f"<span>{html.escape(kind)}{f' <b>{count}</b>' if count > 1 else ''}</span>" for kind, count in said.items())


def _row(stock, since):
    count, name = len(stock.good), html.escape(stock.company)
    link = lambda key, said: f'<a href="screener?scan={quote(key)}" target="_self">{html.escape(said)}</a>'

    def lists(found, kind=""):
        first, *others = [link(key, said) for key, said, _ in found]
        return (f"<span><b>{html.escape(kind)}</b> {first}</span>" if kind else first) + "".join(f", {one}" for one in others)  # what they look for never stands alone at the end of a line

    warned = f'<span class="ml-bad">{lists(stock.bad)}</span>' if stock.bad else ""
    told = [note for note in stock.notes if note[0] != "none"]
    warned += f'<span class="lb-notes">{list_board.notes_html(told)}</span>' if told else ""
    grouped = "".join(f"<span>{lists(own, kind)}</span>" for kind, own in ((kind, [one for one in stock.good if one[2] == kind]) for kind in dict.fromkeys(one[2] for one in stock.good)))
    warnings = f'<em> and {len(stock.bad)} {"Warning" if len(stock.bad) == 1 else "Warnings"}</em>' if stock.bad else ""
    change = "" if stock.change is None else f'<span class="ml-{list_picture.way(stock.change)}"{live.move(stock.ticker)}>{list_picture.moved(stock.change)}</span>'
    return (
        f'<li><a class="ml-who" data-plain href="stock?stock={quote(stock.ticker)}" target="_self"><span class="ml-logo" data-logo="{html.escape(stock.ticker, quote=True)}"></span><b>{html.escape(stock.short)}</b><span>{name}</span></a>'
        f'<div class="ml-count"><b>{count}</b> {"List" if count == 1 else "Lists"}{warnings}<i aria-hidden="true">{"<u></u>" * count}{"<s></s>" * len(stock.bad)}</i>{_moved(stock, since)}</div>'
        f'<div class="ml-why"><span class="ml-lists">{grouped}</span><span class="ml-kinds">{_kinds(stock)}</span>{warned}</div>'
        f'<div class="ml-chart">{f"""<img src="{html.escape(stock.chart, quote=True)}" alt="Half a year of prices">""" if stock.chart else ""}</div>'
        f'<div class="ml-price"><b{live.price(stock.ticker)}>{html.escape(stock.price)}</b>{change}</div></li>')


def board_html(stocks, since, first):
    rows = [_row(stock, since) for stock in stocks]
    rest = f'<details><summary>Show the Top {len(rows)}</summary><ol start="{first + 1}">{"".join(rows[first:])}</ol></details>' if len(rows) > first else ""
    return (
        '<section class="ml"><div class="ml-head" aria-hidden="true"><span>Stock</span><span>On How Many</span><span>Which Ones</span><span>Past 6 Months</span><span>Price</span></div>'
        f'<ol>{"".join(rows[:first])}</ol>{rest}</section>')


def overlaps(matches, names, most=6):
    """[(a list, another, stocks on both, stocks on the smaller one)] of those that find the same stocks most."""
    counts, out = matches.sum(), []
    for at, one in enumerate(matches):
        for other in list(matches)[at + 1:]:
            smaller = int(min(counts[one], counts[other]))
            if smaller:
                out.append((names[one], names[other], int((matches[one] & matches[other]).sum()), smaller))
    return sorted(out, key=lambda pair: -pair[2] / pair[3])[:most]


def _flags(notes):
    bad, minor = (sum(kind == which for kind, _ in notes) for which in ("bad", "minor"))
    if bad or minor:
        return f'<b class="mg-{"bad" if bad else "minor"}">{bad or minor} {"Serious" if bad else "Minor"}</b>'
    said = next((words for kind, words in notes if kind == "none"), "")
    return "None" if said == list_board.NOTHING else list_board.PARTLY if list_board.PARTLY in said else said


def grid_html(lines, signs, warning, since, twice):
    """signs are {what lists look for: [(key, name, stocks on it)]}, and warning is the one that isn't good. A phone shows how many of each kind instead of every list."""
    keys = [(key, sign == warning, at == 0) for sign, own in signs.items() for at, (key, _, _) in enumerate(own)]
    top = "".join(f'<th colspan="{len(own)}" class="mg-all mg-first" scope="colgroup">{html.escape(sign)}</th>' for sign, own in signs.items())
    names = "".join(f'<th class="mg-all mg-name{" mg-first" if not at else ""}" scope="col"><a href="screener?scan={quote(key)}" target="_self">{html.escape(name)}</a></th>' for own in signs.values() for at, (key, name, _) in enumerate(own))
    few = "".join(f'<th class="mg-few mg-name" scope="col"><span>{html.escape(sign)}</span></th>' for sign in signs)
    sizes = "".join(f'<td class="mg-all{" mg-first" if not at else ""}">{count:,}</td>' for own in signs.values() for at, (_, _, count) in enumerate(own))
    rows = ""
    for line in lines:
        cells = "".join(f'<td class="mg-all{" mg-first" if first else ""}">{f"""<i class="mg-{"no" if bad else "yes"}"><span class="sc-hear">Yes</span></i>""" if key in line.on else ""}</td>' for key, bad, first in keys)
        counts = [(sum(key in line.on for key, _, _ in own), sign == warning) for sign, own in signs.items()]
        cells += "".join(f'<td class="mg-few{(" mg-no" if bad else " mg-yes") if count else ""}">{count or ""}</td>' for count, bad in counts)
        rows += (f'<tr><th scope="row"><a href="stock?stock={quote(line.ticker)}" target="_self" title="{html.escape(line.company, quote=True)}"><b>{html.escape(line.short)}</b></a></th>'
                 f'<td><b>{line.count}</b></td>{f"<td class=mg-wide>{line.was}</td>" if since else ""}<td class="mg-wide">{line.kinds}</td><td class="mg-wide mg-size">{html.escape(line.size)}</td><td class="mg-words">{_flags(line.notes)}</td>{cells}</tr>')
    span = '<th rowspan="2" scope="col"'
    both = "".join(f'<li><span>{html.escape(one)} and {html.escape(other)}</span><b>{count:,} of {smaller:,}</b><i><u style="width:{count / smaller:.0%}"></u></i></li>' for one, other, count, smaller in twice)
    return (f'<section class="mg"><div class="scrolls"><table><thead><tr>{span}>Stock</th>{span}>Lists</th>{f"{span} class=mg-wide>{since}</th>" if since else ""}{span} class="mg-wide">Kinds</th>{span} class="mg-wide mg-size">Market Cap</th>{span} class="mg-words">Red Flags</th>{top}{few.replace("<th ", """<th rowspan="2" """)}</tr><tr>{names}</tr></thead>'
            f'<tbody><tr class="mg-sum"><th scope="row">Stocks on It</th><td></td>{"<td class=mg-wide></td>" if since else ""}<td class="mg-wide"></td><td class="mg-wide mg-size"></td><td class="mg-words"></td>{sizes}{"<td class=mg-few></td>" * len(signs)}</tr>{rows}</tbody></table></div>'
            f'<aside><h3>Lists That Find the Same Stocks</h3><p>Stocks of the smaller list that are on both.</p><ul>{both}</ul></aside></section>')


def rare(counts, total, at_least):
    """How unusual such a count is, in a sentence. counts are the lists each stock is on."""
    many = int((counts >= at_least).sum())
    return f"Only {many:,} of {total:,} stocks {'is' if many == 1 else 'are'} on {at_least} or more."


def styles(c):
    grid = "13rem 9.8rem minmax(0, 1fr) 9rem 5.8rem"
    down = board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    return f"""
.mg {{display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.5rem;}} .mg .scrolls {{overflow-x: auto; border: 1px solid {c["line"]}; border-radius: 14px;}} .mg table {{width: 100%; border-collapse: separate; border-spacing: 0; font-size: var(--table); font-variant-numeric: tabular-nums;}} .mg :is(th, td) {{padding: .32rem .45rem; border-bottom: 1px solid {c["line"]}; text-align: center; font-weight: 400; line-height: 1.3; white-space: nowrap;}} .mg tr:last-child :is(th, td) {{border-bottom: 0;}} .mg thead th {{color: {c["muted"]}; font-size: var(--small); vertical-align: bottom;}} .mg thead tr:first-child .mg-all {{color: {c["ink"]}; font-weight: 600; white-space: normal;}}
@media (min-width: 641px) and (max-width: 1400px) {{.mg .mg-size {{display: none;}} .mg :is(th, td) {{padding: .32rem .28rem;}}}}
.mg :is(th:first-child:not(.mg-name), tbody th) {{text-align: left; position: sticky; left: 0; background: {c["surface"]}; z-index: 1;}} .mg tbody th a {{display: flex; align-items: center; gap: .5rem; color: {c["ink"]}; text-decoration: none;}} .mg tbody th a:hover {{text-decoration: underline;}} .mg .logo {{width: 1.6rem; height: 1.6rem;}} .mg-first {{border-left: 1px solid {c["line"]};}} .mg .mg-name {{height: 9.6rem; padding: .4rem .1rem;}} .mg-name :is(a, span) {{writing-mode: vertical-rl; transform: rotate(180deg); color: {c["muted"]}; text-decoration: none; max-height: 9rem; white-space: normal; line-height: 1.2; text-align: left;}} .mg-name a:hover {{color: {c["ink"]}; text-decoration: underline;}}
.mg i {{display: inline-block; width: 15px; height: 15px; border-radius: 4px; vertical-align: middle;}} .mg i.mg-yes {{background: {c["up"]};}} .mg i.mg-no {{background: {down};}} .mg-sum :is(th, td) {{background: {c["tint"]} !important; color: {c["muted"]}; font-size: var(--small);}} .mg b.mg-bad {{color: {down};}} .mg b.mg-minor {{color: {c["watch"]};}} .mg .mg-few {{display: none;}} .mg td b {{font-weight: 600;}} @media (hover: hover) {{.mg tbody tr:hover :is(th, td) {{background: {c["tint"]};}}}}
.mg h3 {{margin: 0; padding: 0; font-size: var(--text); font-weight: 600;}} .mg p {{margin: .2rem 0 .6rem; color: {c["muted"]}; font-size: var(--small);}} .mg ul {{list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 2rem;}} .mg li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .25rem .8rem; padding: .5rem 0; margin: 0; border-top: 1px solid {c["line"]}; font-size: var(--small); line-height: 1.35;}} .mg li i {{grid-column: 1 / -1; width: 100%; height: 8px; background: {c["tint"]}; overflow: hidden;}} .mg li u {{display: block; height: 100%; background: {c["herd"]}; border-radius: 4px;}}
@media (max-width: 800px) {{.mg .mg-all, .mg .mg-wide, .mg .mg-sum {{display: none;}} .mg .mg-few {{display: table-cell;}} .mg .scrolls {{margin: 0 -1rem; border-width: 1px 0; border-radius: 0;}} .mg :is(th, td) {{padding: .55rem .15rem; white-space: normal;}} .mg :is(th:first-child:not(.mg-name), tbody th) {{padding-left: .8rem;}} .mg .mg-name {{height: 7.4rem;}} .mg td.mg-yes {{background: {c["up_tint"]}; color: {c["up"]}; font-weight: 600;}} .mg td.mg-no {{background: {c["tag_down"]}; color: {c["on_tag"]}; font-weight: 600;}} .mg td.mg-words {{font-size: var(--small);}} .mg ul {{grid-template-columns: 1fr;}} .mg tbody th a {{min-height: 1.8rem; gap: .35rem;}} .mg .logo {{width: 1.35rem; height: 1.35rem;}}}}
.ml-key {{display: none;}} .ml {{border: 1px solid {c["line"]}; border-radius: 14px; overflow: hidden;}} .ml ol {{list-style: none; margin: 0; padding: 0;}} .ml :is(li, .ml-head) {{display: grid; grid-template-columns: {grid}; gap: 0 1.3rem; align-items: center; margin: 0; padding: .7rem 1rem;}}
.ml li {{border-top: 1px solid {c["line"]};}} .ml-head {{color: {c["muted"]}; font-size: var(--small); padding: .5rem 1rem !important;}} .ml-head span:last-child, .ml-price {{text-align: right;}} .ml details ol {{border-top: 0;}}
@media (hover: hover) {{.ml li:hover {{background: {c["tint"]};}}}}
.ml .ml-who {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 0 .7rem; align-items: center; color: {c["ink"]}; text-decoration: none; line-height: 1.35;}} .ml-who:hover b {{text-decoration: underline;}} .ml-who b {{font-weight: 700; align-self: end; overflow: hidden; text-overflow: ellipsis;}} .ml-who > span:last-child {{grid-column: 2; color: {c["muted"]}; font-size: var(--small); align-self: start; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.ml-logo {{grid-row: 1 / 3; line-height: 0;}} .ml-logo .logo {{width: 2.4rem; height: 2.4rem; margin: 0;}}
.ml-count {{font-size: var(--small); color: {c["muted"]}; line-height: 1.3;}} .ml-count > b {{font-size: var(--story); font-weight: 700; color: {c["ink"]}; font-variant-numeric: tabular-nums;}} .ml-count em {{font-style: normal; font-weight: 600; color: {down};}} .ml-count small {{display: block; font-size: var(--small); margin-top: .2rem;}}
.ml-count i {{display: flex; gap: 3px; margin-top: .2rem;}} .ml-count :is(u, s) {{width: 13px; height: 13px; border-radius: 3px; background: {c["up"]}; text-decoration: none;}} .ml-count s {{background: {down};}}
.ml-why {{line-height: 1.4; font-size: var(--table);}} .ml-why a {{white-space: nowrap; color: {c["ink"]}; text-decoration: none;}} .ml-why a:hover {{text-decoration: underline;}} .ml-lists {{display: flex; flex-wrap: wrap; gap: .1rem 1.2rem;}} .ml-lists b {{color: {c["up"]}; font-weight: 600;}} .ml-lists span span {{white-space: nowrap;}} .ml-kinds {{display: none;}}
.ml-bad {{display: block; margin-top: .2rem;}} .ml-bad a {{color: {down}; font-weight: 600;}} .ml-bad::before {{content: "Warning: "; color: {down}; font-weight: 600;}}
.ml-chart img {{display: block; width: 100%; height: 40px; object-fit: contain;}} .ml-price {{line-height: 1.4; font-variant-numeric: tabular-nums;}} .ml-price > * {{display: block;}} .ml-price b {{font-weight: 600;}}
.ml-up {{color: {c["up"]};}} .ml-down {{color: {down};}} .ml-flat {{color: {c["muted"]};}}
.ml summary {{cursor: pointer; list-style: none; text-align: center; font-weight: 600; padding: .8rem; border-top: 1px solid {c["line"]};}} .ml summary::-webkit-details-marker {{display: none;}} .ml details[open] > summary {{display: none;}}
@media (max-width: 1350px) {{.ml .ml-why a, .ml .ml-lists span span {{white-space: normal;}}}}
@media (max-width: 1000px) {{.ml-head {{display: none !important;}} .ml ol:first-of-type > li:first-child {{border-top: 0;}}}}
@media (min-width: 641px) and (max-width: 1000px) {{.ml :is(li, .ml-head) {{grid-template-columns: 11rem 8.6rem minmax(0, 1fr) 5.6rem;}} .ml-chart {{display: none;}}}}
@media (max-width: 640px) {{
  .ml :is(li, .ml-head) {{grid-template-columns: minmax(0, 1fr) 3.5rem minmax(4.5rem, max-content); gap: .5rem .6rem; padding: .75rem .8rem .8rem;}} .ml .ml-who {{grid-column: 1; min-height: 2.75rem;}} .ml-who > span:last-child {{white-space: normal; line-height: 1.25;}} .ml-chart {{grid-row: 1; grid-column: 2;}} .ml-price {{grid-row: 1; grid-column: 3;}}
  .ml .ml-who {{gap: 0 .5rem;}} .ml-logo .logo {{width: 2.1rem; height: 2.1rem;}} .ml-count {{grid-column: 1 / -1; display: flex; align-items: center; flex-wrap: wrap; gap: .1rem .35rem;}} .ml-count > b {{font-size: var(--block-title);}} .ml-count i {{margin: 0 0 0 .35rem;}} .ml-count small {{margin: 0 0 0 auto;}}
  .ml-why {{grid-column: 1 / -1; font-size: var(--small);}} .ml-lists {{display: none;}} .ml-kinds {{display: flex; flex-wrap: wrap; gap: .3rem;}} .ml-kinds span {{background: {c["up_tint"]}; color: {c["up"]}; border-radius: 99px; padding: .15rem .6rem; font-weight: 500;}} .ml-kinds b {{font-weight: 700;}} .ml-bad {{margin-top: .4rem;}}
  .ml summary {{padding: .9rem;}} .ml-price {{white-space: nowrap;}} .ml-key {{display: inline !important;}}
}}
@media (max-width: 411px) {{.ml :is(li, .ml-head) {{grid-template-columns: minmax(0, 1fr) 2.7rem minmax(4.5rem, max-content); column-gap: .45rem;}}}}
@media (max-width: 385px) {{.ml :is(li, .ml-head) {{grid-template-columns: minmax(0, 1fr) max-content;}} .ml-chart {{display: none;}} .ml-price {{grid-column: 2;}}}}
"""
