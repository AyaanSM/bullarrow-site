"""The stocks of a list on the Screener's first two tabs: what makes each one fit in two plain figures, what to look out for, its price and half a year.

    board_html(rows, heads, first)        rows are Row, heads the two figures as (title, what all stocks have)
    tiles_html(tiles, note)               a few large numbers on what to know before trusting a list
    day_html(rose, fell, day)             how many rose and fell, in one line
    warnings(table, flags, summary)       {ticker: [(kind, words)]} of each stock. kind is "bad", "minor", "fell" or "none"

No Streamlit. Everything that explains itself in a number or two words is one, since nobody reads a paragraph above a list.
"""

import html
from typing import NamedTuple
from urllib.parse import quote

import pandas as pd

import list_picture
import live_marks as live
import market_board as board

# What a red flag says in two or three words. forensic_checks.py has the rule of each
SHORT_FLAGS = {
    "cash_gap": "Profit Without Cash", "negative_fcf": "Spends More Than It Makes", "receivables": "Customers Owe More",
    "inventory": "Unsold Goods Rising", "dilution": "Many New Shares", "other_income": "Large Side Income",
}
FELL = -0.15  # over six months. What fell further says so beside its flags
NOTHING, PARTLY, UNCHECKED = "No Red Flag Found", "Partly Checked", "Not Checked"


class Row(NamedTuple):
    ticker: str
    short: str  # as it is shown
    company: str
    figures: tuple  # the two figures, as people write them
    notes: list  # (kind, words) of what to look out for
    price: str
    change: float | None  # on the last day, in percent
    chart: str | None  # address of a picture


def warnings(table, flags, summary):
    """What to look out for in each stock of a table: a long fall and the red flags in its filings. flags and summary are forensic_view.load_flags(), or None."""
    found = {} if flags is None else {ticker: own.sort_values("severity") for ticker, own in flags[flags["ticker"].isin(table.index)].groupby("ticker")}  # "high" comes before "watch"
    out = {}
    for ticker, moved in table["return6m"].items():
        said = [("fell", f"−{abs(moved):.0%} in 6 Months")] if moved <= FELL else []
        if summary is not None:
            if ticker in found:
                said += [("bad" if flag.severity == "high" else "minor", SHORT_FLAGS.get(flag.flag, flag.title)) for flag in found[ticker].itertuples()]
            else:
                status = summary.at[ticker, "status"] if ticker in summary.index else "unavailable"
                said.append(("none", {"checked": NOTHING, "unavailable": UNCHECKED}.get(status, f"{NOTHING}, {PARTLY}")))
        out[ticker] = said
    return out


def is_serious(notes):
    return any(kind == "bad" for kind, _ in notes)


def notes_html(notes):
    return "".join(f'<span class="lb-{kind}">{html.escape(words)}</span>' for kind, words in notes)


def _row(row, heads):
    name = html.escape(row.company)
    change = "" if row.change is None else f'<span class="ml-{list_picture.way(row.change)}"{live.move(row.ticker)}>{list_picture.moved(row.change)}</span>'
    figures = "".join(f'<div class="lb-figure"><small>{html.escape(title)}</small><b>{html.escape(figure)}</b></div>' for (title, _), figure in zip(heads, row.figures))
    return (
        f'<li{" class=lb-serious" if is_serious(row.notes) else ""}><a class="ml-who" data-plain href="stock?stock={quote(row.ticker)}" target="_self"><span class="ml-logo" data-logo="{html.escape(row.ticker, quote=True)}"></span><b>{html.escape(row.short)}</b><span>{name}</span></a>'
        f'{figures}<div class="lb-notes">{notes_html(row.notes)}</div><div class="ml-price"><b{live.price(row.ticker)}>{html.escape(row.price)}</b>{change}</div>'
        f'<div class="ml-chart">{f"""<img src="{html.escape(row.chart, quote=True)}" alt="Half a year of prices" loading="lazy">""" if row.chart else ""}</div></li>')


def board_html(rows, heads, first, beside="", hide=True):
    """first is how many show before Show All, and beside what stands on top at the end of the line. hide offers to leave out the stocks with a serious red flag."""
    drawn = [_row(row, heads) for row in rows]
    rest = f'<details><summary>Show All {len(rows)}</summary><ol start="{first + 1}">{"".join(drawn[first:])}</ol></details>' if len(rows) > first else ""
    titles = "".join(f'<span>{html.escape(title)}{f"<small>Typical Stock: {html.escape(typical)}</small>" if typical else ""}</span>' for title, typical in heads)
    typical = ", ".join(f"{title} {figure}" for title, figure in heads if figure)
    serious = sum(is_serious(row.notes) for row in rows)
    choice = f'<label class="lb-hide"><input type="checkbox"><span>Hide {serious} With a Serious Red Flag</span></label>' if hide and serious else ""
    return (
        f'<section class="ml lb">{f"""<div class="lb-top">{choice}{beside}</div>""" if choice or beside else ""}{f"""<p class="lb-typical"><b>Typical Stock:</b> {html.escape(typical)}</p>""" if typical else ""}'
        f'<div class="lb-frame"><div class="ml-head" aria-hidden="true"><span>Stock</span>{titles}<span>What to Look Out For</span><span>Price</span><span>Past 6 Months</span></div>'
        f'<ol>{"".join(drawn[:first])}</ol>{rest}</div></section>')


def tiles_html(tiles, note=""):
    """tiles are (number, what it counts, a second line or "", "bad", "minor" or "")."""
    boxes = "".join(f'<div><b class="{kind and "lb-is-" + kind}">{html.escape(number)}</b><span>{html.escape(words)}{f"<br>{html.escape(more)}" if more else ""}</span></div>' for number, words, more, kind in tiles)
    return f'<section class="lb-before"><h3>Before You Trust This List</h3><div>{boxes}</div>{f"<p>{html.escape(note)}</p>" if note else ""}</section>'


def tiles(found, everywhere, notes, unknown):
    """The numbers of tiles_html for a list. notes is warnings() of its stocks, and unknown how many stocks a missing figure kept out."""
    out = []
    if any(kind != "fell" for own in notes.values() for kind, _ in own):
        serious = sum(is_serious(own) for own in notes.values())
        minor = sum(any(kind == "minor" for kind, _ in own) for own in notes.values() if not is_serious(own))
        out += [(f"{serious:,}", "With a Serious Red Flag", "", "bad" if serious else ""), (f"{minor:,}", "With Only Minor Red Flags", "", "minor" if minor else "")]
    here, all_of_them = (pd.to_numeric(table["return6m"], errors="coerce").median() * 100 for table in (found, everywhere))
    if pd.notna(here) and len(found) >= list_picture.FEWEST:
        out.append((list_picture.moved(here), "Typical Price Change, 6 Months", f"All Stocks {list_picture.moved(all_of_them)}", ""))
    out.append((f"{unknown:,}", "Left Out for a Missing Figure", "", ""))
    return out


def day_html(found, day):
    """How many stocks of a list rose and fell on the last day."""
    changes = pd.to_numeric(found["return1d"], errors="coerce").dropna() * 100
    up, down = int((changes >= list_picture.LEVEL).sum()), int((changes <= -list_picture.LEVEL).sum())
    if not up + down:
        return ""
    return f'<div class="lb-day"><span>On {html.escape(day)}</span><b class="lp-up">{up:,} Rose</b><i aria-hidden="true"><b style="flex: {up}"></b><b style="flex: {down}"></b></i><b class="lp-down">{down:,} Fell</b></div>'


def styles(c):
    down = board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    return f"""
.ml.lb {{border: 0; border-radius: 0; overflow: visible; position: relative;}} .lb-frame {{border: 1px solid {c["line"]}; border-radius: 14px; overflow: hidden;}} .ml.lb :is(li, .ml-head) {{grid-template-columns: minmax(10rem, 1.2fr) 6.6rem 7.6rem minmax(0, 1.9fr) 5.4rem 8.6rem; gap: 0 1.1rem; padding: .6rem 1rem;}}
.ml.lb .ml-head {{align-items: end; line-height: 1.3;}} .lb .ml-head small {{display: block; font-size: var(--small); color: {c["soft"]};}} .lb .ml-head span:is(:nth-child(2), :nth-child(3), :nth-child(5)) {{text-align: right;}} .lb .ml-head span:last-child {{text-align: left;}}
.lb-figure {{text-align: right;}} .lb-figure b {{font-size: var(--block-title); font-weight: 600; font-variant-numeric: tabular-nums;}} .lb-figure small, .lb-typical {{display: none;}}
.lb-notes {{display: flex; flex-wrap: wrap; gap: .3rem .4rem;}} :is(.lb-notes, .lb-tags) span {{border-radius: 6px; padding: .12rem .5rem; font-size: var(--small); font-weight: 600; line-height: 1.5;}} .lb-bad {{background: {c["tag_down"]}; color: {c["on_tag"]};}} .lb-minor {{background: {c["watch_back"]}; color: {c["watch"]};}} .lb-fell {{background: {c["tint"]}; color: {c["ink"]}; border: 1px solid {c["line"]}; padding: calc(.12rem - 1px) .5rem !important;}} .lb-notes .lb-none {{padding-left: 0; padding-right: 0; color: {c["muted"]}; font-weight: 400;}}
.lb-top {{display: flex; align-items: center; justify-content: space-between; gap: .6rem 1.5rem; flex-wrap: wrap; margin-bottom: .7rem;}} .lb-top .lb-day:only-child {{margin-left: auto;}} .lb-hide {{display: flex; align-items: center; gap: .45rem; cursor: pointer; font-size: var(--small); font-weight: 500; border: 1px solid {c["edge"]}; border-radius: 99px; padding: .4rem .85rem; background: {c["surface"]};}} .lb-hide input {{margin: 0; accent-color: {c["accent"]};}} .lb:has(.lb-hide input:checked) .lb-serious {{display: none;}} .lb-hide:has(input:checked) {{background: {c["tint"]}; border-color: {c["accent"]};}}
.lb-before {{border-left: 3px solid {c["watch_mark"]}; padding-left: 1rem;}} .lb-before h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .5rem; padding: 0;}} .lb-before > div {{display: grid; grid-template-columns: repeat(4, auto); gap: .6rem 1.2rem;}} .lb-before div b {{display: block; font-size: 1.6rem; font-weight: 700; line-height: 1.2; letter-spacing: -.02em; font-variant-numeric: tabular-nums;}} .lb-before div span {{display: block; font-size: var(--small); color: {c["muted"]}; line-height: 1.35;}} .lb-before p {{margin: .7rem 0 0; font-size: var(--small); color: {c["muted"]}; line-height: 1.45;}} .lb-before .lb-is-bad {{color: {down};}} .lb-before .lb-is-minor {{color: {c["watch"]};}}
.lb-day {{display: flex; align-items: center; gap: .6rem; font-size: var(--small); white-space: nowrap;}} .lb-day > span {{color: {c["muted"]};}} .lb-day i {{display: flex; gap: 2px; width: 7rem; height: 8px;}} .lb-day i b {{background: {c["up"]}; border-radius: 3px; min-width: 3px;}} .lb-day i b:last-child {{background: {down};}}
@media (min-width: 641px) and (max-width: 1380px) {{.ml.lb :is(li, .ml-head) {{grid-template-columns: minmax(8rem, 1.1fr) 5.8rem 6.4rem minmax(0, 1.6fr) 5rem;}} .lb .ml-chart, .lb .ml-head span:last-child {{display: none;}} .lb-before > div {{grid-template-columns: 1fr 1fr;}}}}
@media (min-width: 641px) and (max-width: 1000px) {{.ml.lb .ml-head {{display: grid !important;}}}}
@media (max-width: 640px) {{
  .ml.lb {{margin: 0 -1rem;}} .lb-frame {{border-width: 1px 0; border-radius: 0;}} .ml.lb :is(li, .ml-head) {{grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr) 5.2rem; gap: .45rem .7rem; padding: .8rem 1rem .85rem;}} .ml.lb .ml-who {{grid-column: 1 / 3; grid-row: 1;}} .lb .ml-price {{grid-column: 3; grid-row: 1;}}
  .lb-figure {{text-align: left; grid-row: 2; line-height: 1.3; align-self: end;}} .lb-figure small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .lb .ml-chart {{display: block; grid-column: 3; grid-row: 2; align-self: end;}} .lb .ml-chart img {{height: 34px;}} .lb-notes {{grid-column: 1 / -1; grid-row: 3;}}
  .lb-typical {{display: block; margin: 0 1rem .6rem !important; font-size: var(--small); color: {c["muted"]};}} .lb-typical b {{color: {c["ink"]}; font-weight: 600;}} .lb-top {{margin: 0 1rem .7rem;}} .lb-hide {{ min-height: 2.75rem; box-sizing: border-box; font-size: var(--table);}}
  .lb-before > div {{grid-template-columns: 1fr 1fr;}} .lb-before div b {{font-size: 1.5rem;}} .lb-day i {{flex: 1;}} .lb-day {{width: 100%;}}
}}
"""
