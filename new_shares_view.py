"""The page New Share Risk: how likely a company is to sell many new shares, why, and how often the rating was right.

Only drawing happens here. new_shares.py has the rules, build_new_shares.py makes the private file with all companies, data/new_shares_model.json
says what happened to those rated in past years, and visitor_tools/new_shares.js answers in the visitor's browser.
"""

import gzip
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks
import logos
import new_shares
import tool_data as data
import tool_look

ROOT = Path(__file__).resolve().parent
FILE = ROOT / ".cache" / "new-shares" / "new-shares.json.gz"  # private: see build_new_shares.py
MODEL = ROOT / "data" / "new_shares_model.json"
TITLE = "New Share Risk"
LEAD = "New shares shrink your part of a company."
DRAWERS = 64
EXAMPLES = 5
SAVE = None  # fast_site/build.py puts in what saves the files and gives their address. The Streamlit site has none of this
_part = st.components.v2.component("offherd_new_shares", isolate_styles=False, js=(ROOT / "visitor_tools" / "new_shares.js").read_text())


def drawer(ticker):
    """The file a company is in. The same as in visitor_tools/new_shares.js."""
    number = 0
    for letter in ticker:
        number = (number * 31 + ord(letter)) % 65536
    return number % DRAWERS


def load():
    return json.loads(gzip.decompress(FILE.read_bytes())) if FILE.exists() else None


def asked(sales):
    """The dollars a company registered to sell. The same as askedOf in visitor_tools/new_shares.js: a sale under a plan (424B) is part of the plan's sum."""
    total = lambda start: round(sum(amount or 0 for _, form, amount, _ in sales if form.startswith(start)))  # noqa: E731
    return total("S-") or total("424B")


def main_reasons(why):
    """The two strongest reasons. Losses and cash that runs out are told with the same date, so only the first of them counts."""
    return [name for place, name in enumerate(why) if name not in ("cash", "losses") or not {"cash", "losses"} & set(why[:place])][:2]


def listed(saved):
    """[(ticker, name, level, market value, months of cash, growth, dollars it registered to sell in a year, last filing to sell, its one or two main reasons, private sales reported in a year, day of its newest report)] of the stocks on this site, the largest first."""
    stocks = data.load("stocks").set_index("ticker")
    rows = []
    for ticker, one in saved["companies"].items():
        if ticker in stocks.index:
            worth = stocks["marketCap"].get(ticker)
            rows.append([ticker, stocks["company"][ticker], one["level"], None if pd.isna(worth) else round(worth), one["months"], one["grown"], asked(one["sales"]), one["sales"][0][0] if one["sales"] else None, main_reasons(one["why"]), sum(form.startswith("8-K") for _, form, *_ in one["sales"]), one["end"]])
    return sorted(rows, key=lambda row: -(row[3] or 0))


def files(saved):
    """{name: content} of all the page's script asks for."""
    rows = listed(saved)
    out = {"index.json": rows, **{f"{number}.json": {} for number in range(DRAWERS)}}
    for ticker, *_ in rows:
        out[f"{drawer(ticker)}.json"][ticker] = saved["companies"][ticker]
    return out


def draw_style(c):
    red = c["tag_down"]
    st.html(f"""<style>
.ns a {{color: {c["link"]}; text-decoration: none;}} .ns a:hover {{text-decoration: underline;}} .ns :is(p, h2, h3, dl, dd, ul) {{margin: 0; padding: 0;}} .ns [hidden] {{display: none !important;}}
.ns h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3;}} .ns h3 {{font-size: var(--text); font-weight: 600; line-height: 1.4;}} .ns .logo {{flex: none; width: 1.9rem; height: 1.9rem; margin: 0;}} .ns-calm {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}}
.ns-tabs {{display: flex; gap: .3rem; margin: 0 0 1.2rem; padding: .3rem; background: {c["tint"]}; border-radius: 12px; max-width: 34rem;}} .ns-tabs button {{flex: 1; min-height: 2.75rem; padding: 0 .4rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["muted"]}; background: none; border: 0; border-radius: 9px; cursor: pointer; white-space: nowrap;}} .ns-tabs [aria-selected=true] {{color: {c["ink"]}; background: {c["surface"]}; font-weight: 600; box-shadow: 0 1px 2px #0002;}} .ns {{scroll-margin-top: calc(var(--bar) + 1rem);}} .nr-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 2rem 3.5rem;}} .ns-less, .ns-who b u {{display: none;}} .ns-who b u {{margin-left: .2rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400; text-decoration: none;}} .ns-cause {{display: flex; align-items: baseline;}} .ns-cause i {{flex: none;}} .ns-cause small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.3;}} .ns-facts .ns-any {{padding: 0 0 .4rem; border: 0; color: {c["muted"]}; font-size: var(--small);}} .nr-years {{margin-top: 1.2rem; border-top: 1px solid {c["line"]};}} .nr-years td, .nr-years th {{padding-block: .42rem !important;}} .nr-how {{margin-top: .8rem; border-top: 1px solid {c["line"]};}} .nr-how ul {{columns: 2; column-gap: 3.5rem;}} .nr-how li {{break-inside: avoid;}} .nr-two .nr-bars {{padding-bottom: 1.1rem;}} .ns-all + .ns-calm {{margin-left: .6rem;}} .ns p.nr-gone {{margin: 1.4rem 0 0;}} .ns-head button {{padding: 0; font: inherit; color: inherit; text-align: right; background: none; border: 0; cursor: pointer;}} .ns-head button::after {{content: " ↕";}} .ns-head button[aria-pressed] {{color: {c["ink"]}; font-weight: 600;}} .ns-head button[aria-pressed]::after {{content: " ↓";}} .nr-lead {{margin: .2rem 0 1.1rem !important; color: {c["muted"]}; line-height: 1.5;}} .nr-two .nr > h3 {{margin: 1.5rem 0 .2rem;}} .nr-two .nr-miss > h3:first-child {{margin-top: 0;}}
.ns-find {{position: relative; max-width: 34rem; scroll-margin-top: calc(var(--bar) + 1rem);}} .ns-ask {{display: flex; gap: .5rem;}}
.ns-ask input {{flex: 1; min-width: 0; height: 3rem; padding: 0 1rem; font: inherit; font-size: var(--text); color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .ns-ask input:focus {{outline: 2px solid {c["accent"]}; outline-offset: -1px;}}
.ns-ask button {{height: 3rem; padding: 0 1.3rem; font: inherit; font-weight: 600; color: {c["on_accent"]}; background: {c["accent"]}; border: 0; border-radius: 12px; cursor: pointer;}}
.ns-sug {{position: absolute; z-index: 5; top: 3.3rem; left: 0; right: 0; padding: .3rem; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .ns-sug button {{display: flex; align-items: center; gap: .6rem; width: 100%; min-height: 2.75rem; padding: 0 .6rem; font: inherit; font-size: var(--text); text-align: left; color: inherit; background: none; border: 0; border-radius: 8px; cursor: pointer;}} .ns-sug button:hover {{background: {c["tint"]};}} .ns-sug b {{font-weight: 500;}} .ns-sug small {{margin-left: auto; color: {c["muted"]}; font-size: var(--small);}}
.ns-own {{display: flex; align-items: center; gap: .4rem; margin: .8rem 0 0; overflow-x: auto; scrollbar-width: none;}} .ns-own > span {{flex: none; margin-right: .2rem; color: {c["muted"]}; font-size: var(--small);}} .ns-own button, .ns-pills button {{flex: none; display: inline-flex; align-items: center; gap: .45rem; min-height: 2.1rem; padding: .3rem .85rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}} .ns-own i {{width: .6rem; height: .6rem; border-radius: 50%;}}
.ns-tag {{display: inline-block; padding: .1rem .5rem; border-radius: 6px; font-size: var(--small); font-weight: 600; line-height: 1.5; white-space: nowrap;}}
.ns .ns-very {{background: {red}; color: {c["on_tag"]};}} .ns .ns-high {{background: {c["watch_mark"]}; color: #111111;}} .ns i.ns-high {{background: {c["watch_mark"]};}} .ns .ns-some {{background: {c["watch_back"]}; color: {c["watch"]};}} .ns i.ns-some {{background: color-mix(in srgb, {c["watch_mark"]} 45%, {c["surface"]});}} .ns .ns-low {{background: {c["tag_up"]}; color: {c["on_tag"]};}}
.ns-card {{margin-top: 1.1rem; padding-top: 1.3rem; border-top: 1px solid {c["line"]};}} .ns-top {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); grid-template-rows: auto 1fr; gap: 1.2rem 3rem;}} .ns-past {{grid-area: 1 / 2 / 3 / 3; display: flex; flex-direction: column;}} .ns-meter {{display: none; height: 14px; margin: .7rem 0 .5rem; border-radius: 7px; background: {c["bars"]}; overflow: hidden;}} .ns-meter i {{display: block; height: 100%;}}
.ns-name {{display: flex; align-items: center; gap: .75rem; font-size: var(--number) !important; font-weight: 700 !important; line-height: 1.15 !important;}} .ns-name .logo {{width: 2.75rem !important; height: 2.75rem !important;}} .ns-name small {{margin-left: .55rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
.ns-level {{display: flex; align-items: center; gap: .7rem; margin: 1rem 0 .7rem !important;}} .ns-level small {{color: {c["muted"]}; font-size: var(--text);}} .ns-level .ns-tag {{padding: .3rem .8rem; border-radius: 8px; font-size: var(--block-title);}}
.ns-scale {{display: flex; gap: 4px; max-width: 31rem; margin: .3rem 0 1.2rem !important; padding: 0 !important; list-style: none;}} .ns .ns-scale .ns-lead {{flex: none;}} .ns-who em {{display: none; font-style: normal;}} .ns-scale li {{flex: 1; margin: 0; padding: .3rem .2rem; border-radius: 8px; background: {c["tint"]}; color: {c["muted"]}; font-size: var(--text); line-height: 1.4; text-align: center; white-space: nowrap;}} .ns-scale li[aria-current] {{flex: 1.5; font-size: var(--block-title); font-weight: 600;}} .ns .ns-worth {{margin-left: -.4rem;}} .ns-fresh {{margin-top: .8rem !important; line-height: 1.5;}} .ns-fresh button {{padding: .2rem 0; font: inherit; font-weight: 600; color: inherit; background: none; border: 0; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}} .ns-of {{margin-top: .9rem !important; font-weight: 500;}} .ns-facts .ns-sum :is(dt, em) {{font-weight: 600;}} .ns .ns-over {{margin: 0 0 .25rem; color: {c["muted"]}; font-size: var(--text); font-weight: 500;}}
.ns-main {{font-size: var(--block-title); line-height: 1.45;}} .ns-main b {{font-weight: 700;}}
.ns-dots {{display: grid; grid-template-columns: repeat(25, 1fr); gap: 6px; max-width: 31rem; margin: 1rem 0 .5rem;}} .ns-dots i {{aspect-ratio: 1; border-radius: 50%; background: {c["bars"]};}} .ns-dots .on {{background: {red};}} .ns-dots .few {{background: {c["mark"]};}} 
.ns-past .ns-main .less {{color: {red};}} .ns-past .ns-main .gain {{color: {c["up"]};}} .ns-bars {{display: flex; gap: 10px; flex: 1; min-height: 13rem; margin: .9rem 0 .5rem;}} .ns-bars span {{flex: 1; min-width: 0; display: flex; flex-direction: column; text-align: center;}} .ns-bars u {{position: relative; flex: 1; margin-top: 1.6rem; text-decoration: none; border-bottom: 1px solid {c["edge"]};}} .ns-bars :is(s, i) {{position: absolute; bottom: 0; left: 0; right: 0; border-radius: 6px 6px 0 0;}} .ns-bars s {{background: {c["tint"]};}} .ns-bars i {{background: {c["mark"]}; font-style: normal;}} .ns-bars .less i {{background: {red};}} .ns-bars .next {{margin-left: 12px;}} .ns-bars .next b {{color: {c["muted"]}; font-weight: 500;}} .ns-bars .next s {{display: none;}} .ns-bars .next i {{box-sizing: border-box; background: repeating-linear-gradient(135deg, {c["bars"]} 0 3px, transparent 3px 8px); border: 1.5px dashed {c["muted"]}; border-bottom: 0;}} .ns-bars .gain i {{background: {c["tag_up"]};}} .ns-bars b {{position: absolute; bottom: calc(100% + .2rem); left: 0; right: 0; font-size: var(--text); font-weight: 600; font-variant-numeric: tabular-nums;}} .ns-bars small {{padding-top: .35rem; color: {c["muted"]}; font-size: var(--small); line-height: 1.4; white-space: nowrap;}}
.ns-card > h3 {{margin: 1.6rem 0 .3rem;}} .ns-card > h3 small {{margin-left: .4rem; color: {c["muted"]}; font-size: var(--text); font-weight: 400;}} .ns-facts > div {{display: grid; grid-template-columns: 15rem minmax(0, 1fr); gap: .1rem 1.2rem; align-items: baseline; padding: .6rem 0; border-top: 1px solid {c["line"]};}} .ns-facts dt {{font-weight: 400;}} .ns-facts dt i {{display: inline-block; width: .65rem; height: .65rem; margin-right: .6rem; border-radius: 50%; background: {c["herd"]};}} .ns-facts dt .bad {{background: {red};}} .ns-facts dt .watch {{background: {c["watch_mark"]};}} .ns-facts dt .good {{background: {c["tag_up"]};}}
.ns-facts em {{font-style: normal; text-align: right; font-variant-numeric: tabular-nums;}} .ns-facts em small {{display: none;}} .ns .ns-how {{margin: .2rem 0 .6rem;}} .ns-facts dd {{display: grid; grid-template-columns: 7.5rem minmax(0, 1fr) 10.5rem; gap: 0 1rem; align-items: baseline;}} .ns-facts dd b {{font-size: var(--text); font-weight: 700; font-variant-numeric: tabular-nums;}} .ns-facts dd span {{color: {c["muted"]}; line-height: 1.45;}}
.ns-why {{margin-top: 1rem;}} .ns-sales {{border-top: 1px solid {c["line"]};}} .ns-sales summary {{display: flex; align-items: center; min-height: 2.75rem; font-weight: 600; cursor: pointer;}} .ns-sales ul {{list-style: none;}} :is(.ns-sales, .nr details) summary::after {{content: ""; flex: none; width: 7px; height: 7px; margin: -4px 0 0 .7rem; border: solid {c["muted"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} :is(.ns-sales, .nr details)[open] > summary::after {{transform: rotate(225deg); margin-top: 4px;}} .ns-sales li {{display: grid; grid-template-columns: 7rem minmax(0, 1fr) auto; gap: 0 1rem; margin: 0; padding: .45rem 0; border-top: 1px solid {c["line"]}; line-height: 1.4;}} .ns-sales li span:first-child {{color: {c["muted"]};}} .ns-sales a {{text-decoration: underline; text-underline-offset: 3px;}} .ns-sales p {{padding: .5rem 0;}} .ns-foot {{margin-top: .6rem !important; padding-top: .7rem !important; border-top: 1px solid {c["line"]};}}
 .ns-pills {{display: flex; gap: .4rem; margin: .8rem 0 1rem; overflow-x: auto; scrollbar-width: none;}} .ns-own [aria-current], .ns-pills [aria-pressed=true] {{border-color: {c["accent"]}; background: {c["tint"]};}}
.ns-row {{display: grid; grid-template-columns: minmax(0, 2.1fr) minmax(0, 2.5fr) repeat(4, minmax(0, 1fr)) .6rem; gap: 0 1.1rem; align-items: center; width: 100%; min-height: 3.4rem; padding: .4rem 0; font: inherit; font-size: var(--table); text-align: right; color: inherit; background: none; border: 0; border-top: 1px solid {c["line"]}; cursor: pointer; font-variant-numeric: tabular-nums;}} .ns-row:not(.ns-head):hover {{background: {c["stripe"]};}} .ns-row > i {{width: .45rem; height: .45rem; border: solid {c["muted"]}; border-width: 1.5px 1.5px 0 0; transform: rotate(45deg);}} .ns-head {{min-height: 0; padding: 0 0 .45rem; border: 0; color: {c["muted"]}; font-size: var(--small); cursor: default;}} .ns-head > i {{visibility: hidden;}} .ns-row > .ns-cause {{text-align: left;}} .ns-cause i {{display: inline-block; width: .6rem; height: .6rem; margin-right: .5rem; border-radius: 50%;}} .ns-head span:first-child {{text-align: left;}}
.ns-who {{display: flex; align-items: center; gap: .7rem; min-width: 0; text-align: left;}} .ns-who b {{display: block; font-weight: 600; line-height: 1.3;}} .ns-who small {{display: flex; align-items: center; gap: .4rem; white-space: nowrap; color: {c["muted"]}; font-size: var(--small);}} .ns-red {{color: {red}; font-weight: 600;}}
.ns-all {{margin-top: .8rem; min-height: 2.75rem; padding: 0 1.1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 10px; cursor: pointer;}}
.nr :is(p, ul) {{margin: 0;}} .nr-bars {{display: grid; gap: 1.1rem; margin: .3rem 0 0;}} .nr-bars > div {{display: grid; grid-template-columns: 5.6rem minmax(0, 1fr); gap: .1rem 1rem; align-items: center;}} .nr-bars b {{font-weight: 600;}} .nr-bars span {{display: flex; align-items: center; gap: .6rem;}} .nr-bars i {{height: 26px; min-width: 3px; border-radius: 5px;}} .nr-bars small {{grid-column: 2; color: {c["muted"]}; font-size: var(--small);}} .nr-bars strong {{font-size: var(--block-title); font-weight: 700; font-variant-numeric: tabular-nums;}}
.nr table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .nr :is(th, td) {{padding: .5rem .4rem; border-top: 1px solid {c["line"]}; text-align: right; font-weight: 400;}} .nr th {{color: {c["muted"]}; font-size: var(--small); vertical-align: bottom; border: 0;}} .nr :is(th, td):first-child {{padding-left: 0; text-align: left;}} .nr td.nr-worst {{font-weight: 700;}}
.nr-note {{color: {c["muted"]}; font-size: var(--small);}} .nr-miss h3 {{margin: .2rem 0 .3rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;}} .nr-miss ul + h3 {{margin-top: 1.1rem;}} .nr-miss ul {{list-style: none; padding: 0;}} .nr-miss li {{display: flex; align-items: center; gap: .7rem; margin: 0; padding: .5rem 0; border-top: 1px solid {c["line"]}; line-height: 1.35;}} .nr-miss li span {{flex: 1; min-width: 0;}} .nr-miss li b {{display: block; font-weight: 600;}} .nr-miss li small {{color: {c["muted"]}; font-size: var(--small);}} .nr-miss li strong {{font-weight: 600; font-variant-numeric: tabular-nums;}} .nr-miss .logo {{flex: none; width: 1.9rem; height: 1.9rem; margin: 0;}}
.nr details summary {{min-height: 2.75rem; display: flex; align-items: center; font-weight: 600; cursor: pointer;}} .nr details li {{margin: 0 0 .5rem; line-height: 1.5;}}
@media (max-width: 900px) {{
  .ns-top {{grid-template-columns: minmax(0, 1fr); grid-template-rows: none;}} .ns-own button, .ns-pills button {{min-height: 2.75rem;}} .ns-own, .ns-pills {{margin-right: -1rem; padding-right: 1rem;}} .ns-dots {{gap: 4px;}} .ns-pills, .ns-own {{mask-image: linear-gradient(to right, #000 88%, transparent);}} .ns-scale li {{font-size: var(--small);}} .ns-scale li[aria-current] {{font-size: var(--text);}} .ns-past {{grid-area: auto;}} .ns-dots {{display: none;}} .ns-bars .next {{margin-left: 4px;}} .ns-card {{margin-top: .8rem; padding-top: 1rem;}} .ns-top {{gap: 1rem;}} .ns-less {{display: inline;}} .ns-facts > .ns-any {{display: none;}} .ns-who b u {{display: inline;}} .ns-bars {{min-height: 8.4rem; gap: 6px;}} .ns-bars b {{font-size: var(--small);}}
  .ns-facts > div {{grid-template-columns: minmax(0, 1fr) auto;}} .ns-facts dd {{display: contents;}} .ns-facts dd span {{grid-row: 2; grid-column: 1; padding-left: 1.25rem; font-size: var(--small);}} .ns-facts dd em {{grid-row: 2; grid-column: 2; color: {c["muted"]}; font-size: var(--small);}} .ns-facts em b {{color: {c["ink"]}; font-size: var(--small);}} .ns-facts > div {{padding: .5rem 0;}} .ns-sales li {{grid-template-columns: minmax(0, 1fr) auto;}} .ns-sales li span:nth-child(2) {{grid-column: 1 / -1; grid-row: 2;}}
  .ns-one {{display: flex; flex-direction: column;}} .ns-try .ns-own {{order: 2; margin-top: 1.2rem;}} .ns-tabs {{margin-bottom: 1rem;}} .nr-two {{grid-template-columns: minmax(0, 1fr);}} .nr-how ul {{columns: 1;}} .nr-miss li:nth-child(3) {{display: none;}} .ns-facts dd b {{text-align: right;}} .ns-who small > :not(em) {{display: none;}} .ns-more, .ns .ns-worth {{display: none;}}
  .ns-head {{display: none;}} .ns-row {{grid-template-columns: minmax(0, 1fr) auto; gap: 0 .8rem; padding: .55rem 0;}} .ns-row > :is(i, .ns-cause, [data-name="Last filing"], [data-name="Cash until"], [data-name="Filed to sell"]) {{display: none;}} .ns-who em {{display: inline; color: {c["ink"]};}} .ns-row > [data-name] {{font-weight: 600;}} 
  .nr-bars > div {{grid-template-columns: 5.1rem minmax(0, 1fr); gap: .1rem .5rem;}}
}}
</style>""")


def examples(rows, companies):
    """The stocks to try for a visitor without any here: the two largest rated Very High, then the largest of each other rating."""
    clear = {ticker for ticker, one in companies.items() if one["history"][-1][0] >= one["end"] and len(one["history"]) > 3 and (one["grown"] or 9) < 3}  # a count of after the report, and some years to show
    of = lambda level, many: [row[0] for row in rows if row[2] == level and row[0] in clear][:many]  # noqa: E731
    return of(3, 2) + of(2, 1) + of(1, 1) + of(0, 1)


def share(value):
    """53%, and one digit more for small ones."""
    return f"{value:.0%}" if value >= .095 else f"{value:.1%}"


def record_html(record, c):
    """What happened to those rated in past years, one bar for each rating."""
    paint = (c["tag_up"], f"color-mix(in srgb, {c['watch_mark']} 45%, {c['surface']})", c["watch_mark"], c["tag_down"])
    most = max(one["share"] for one in record["levels"])
    rows = "".join(
        f'<div><b>{new_shares.LEVELS[level]}</b><span><i style="width: {one["share"] / most * 80:.1f}%; background: {paint[level]}"></i><strong>{share(one["share"])}</strong></span>'
        f'</div>'
        for level, one in reversed(list(enumerate(record["levels"]))))
    return f'<div class="nr"><div class="nr-bars">{rows}</div></div>'


def years_html(record):
    """The same for each year, so that weak years show too."""
    head = "".join(f"<th>{name}</th>" for name in reversed(new_shares.LEVELS))
    worst = {level: min(one["shares"][level] for one in record["years"]) if level == 3 else None for level in range(4)}
    rows = "".join(f'<tr><td>{one["year"]}</td>' + "".join(f'<td{' class="nr-worst"' if one["shares"][level] == worst[level] else ""}>{share(one["shares"][level])}</td>' for level in (3, 2, 1, 0)) + "</tr>" for one in reversed(record["years"]))
    return f'<table><thead><tr><th>Rated in</th>{head}</tr></thead><tbody>{rows}</tbody></table><p class="nr-note">Bold: our weakest year for Very High.</p>'


def misses_html(record):
    """The largest companies we rated too high and too low."""
    root = SAVE().split("/newshares/")[0]

    def rows(level):
        return "".join(
            f'<li>{logos.picture(one["ticker"], root)}<span><b>{html.escape(one["name"])}</b><small>Rated in {one["when"]}{f", {html.escape(one["why"])}" if one["why"] else ""}</small></span><strong>+{share(one["grew"])}</strong></li>'
            for one in record["misses"] if one["level"] == level)
    high, low = 1 - record["levels"][3]["share"], record["levels"][0]["share"]
    return (f'<div class="nr nr-miss"><h3>Very High: {high * 100:.0f} of 100 added under 25%</h3><ul>{rows(3)}</ul>'
            f'<h3>Low: {low * 100:.0f} of 100 added 25% or more</h3><ul>{rows(0)}</ul></div>')


def whole_record(record, c):
    """The part Past Test: how often the rating would have been right, where it would have been wrong, and how it is made."""
    cases = sum(one["cases"] for one in record["levels"])
    return (f'<div class="nr-two"><div><h2>How Often It Would Have Been Right</h2><p class="nr-lead">{cases:,} ratings for {record["span"]}, each from only what was filed by then. How many had at least 25% more shares a year later:</p>{record_html(record, c)}<p class="nr-lead nr-gone">{record["gone"]}</p>'
            f'</div><div><h2>Where It Would Have Been Wrong</h2><p class="nr-lead">The best-known cases, with the change in shares a year later.</p>{misses_html(record)}'
            f'</div></div><div class="nr nr-years"><details open><summary>Each Year</summary>{years_html(record)}</details></div><div class="nr nr-how"><details><summary>How This Works and What It Leaves Out</summary><ul>{"".join(f"<li>{line}</li>" for line in rules(record))}</ul></details></div>')


def draw_page(c):
    saved = load() if SAVE else None
    if saved is None:
        data.page_title(TITLE, LEAD)
        st.info("This page is only on bullarrow.com.")
        return
    model = json.loads(MODEL.read_text())
    record, rows = model["record"], listed(saved)
    draw_style(c)
    tool_look.draw_styles(c)
    tool_look.head(TITLE, LEAD, grows="shares")
    with blocks.block("new_shares"):
        _part(key="new_shares", data={"folder": SAVE(), "made": saved["made"], "rates": record["levels"], "span": record["span"], "signs": record["signs"], "lead": examples(rows, saved["companies"]), "record": whole_record(record, c)})


def rules(record):
    return [
        "We read each company's yearly and quarterly reports and its list of filings at the SEC. No share prices and no opinions go into the rating. Only what a company filed to sell is compared with its market value.",
        "The rating weighs its cash and losses, how many shares it sold in the past two years, its filings to sell, what warrants and loans could still add, and reverse splits.",
        f"The weights were learned from {record['learned']} and not changed since. All results here are from later years: {sum(one['cases'] for one in record['levels']):,} ratings, two a year for each company.",
        "What a company filed to sell can include shares that earlier buyers sell on, and bonds.",
        "Splits are taken out, so ten shares merged into one don't count as fewer.",
        "Companies that were bought, went bankrupt or stopped reporting within the year have no later count, so they aren't in the results.",
        "We count shares, not prices. The company gets the money, and a good use of it can be worth more than the slice you lost.",
        "New shares also come from takeovers that are paid in shares, and from loans that turn into shares. We can't tell these apart.",
        "Left out: banks, insurers, real estate, funds, foreign companies with other reports, companies with less than $5 million of assets, and those whose share count we can't read safely.",
    ]
