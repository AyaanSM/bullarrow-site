"""The page Industry Sales, USA only. Only drawing happens here: company_signs.py has the numbers and docs/company-signs.md the rules."""

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import streamlit as st

import blocks
import company_signs as signs
import home_stories
import industry_sales
import market_board
import monthly_sales
import table_files
import tool_data as data
import tool_look

TITLE = "Industry Sales"
LEAD = "Which US industries sell more than a year ago, which sell less, and how each company compares."
SOURCE = "Source: Quarterly reports to the SEC"
SAVE = None  # fast_site/build.py puts in what saves the figures and gives their address. The Streamlit site sends them all with the page
PROOF, NEXT = None, None  # the same for what stands behind each figure, and for the code of the page, see script()
_tabs = st.components.v2.component("offherd_industries", isolate_styles=False, js=(data.DATA_DIR.parent / "visitor_tools" / "industries.js").read_text())
MONTHLY = Path(__file__).parent / "data" / "monthly_sales.csv"
FILE = "INDUSTRY-"  # table_files.py keeps an industry's history under this and its name
NEAR = 21  # quarters in the small lines on a phone

TABS_STYLE = """<style>
.st-key-industry_tabs {{margin-bottom: 0;}} .in {{color: {ink}; font-size: var(--text); line-height: 1.5;}} .in :is(h2, h3, p) {{margin: 0; padding: 0;}} .in [hidden] {{display: none !important;}} .in b {{font-weight: 600;}} .in a {{color: inherit; font-weight: 600; text-decoration: underline; text-decoration-color: {edge}; text-underline-offset: 3px;}} .in small, .in-note {{color: {muted};}} .in small {{display: block; font-size: var(--small); line-height: 1.4;}}
.in-tabs {{display: flex; gap: 0 1.8rem; border-bottom: 1px solid {line}; margin-bottom: .25rem;}} .in-tabs button {{display: inline-flex; align-items: center; gap: .45rem; min-height: 2.75rem; padding: 0 .1rem; border: 0; background: none; color: {muted}; font: inherit; font-weight: 500; white-space: nowrap; cursor: pointer;}} .in-tabs button:hover {{color: {ink};}} .in-tabs [aria-selected=true] {{color: {ink}; box-shadow: inset 0 -3px 0 {accent};}} .in-new {{min-width: 1.3rem; padding: .05rem .4rem; border-radius: 99px; background: {tag_up}; color: {on_tag}; font-size: var(--small); font-weight: 600; text-decoration: none; line-height: 1.4; text-align: center;}}
.in-b {{border: 1px solid {line}; border-radius: 16px; background: {surface}; padding: 1.5rem; margin-top: .75rem; min-width: 0;}} .in h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3; text-wrap: balance;}} .in-view > div > .in-b:first-child > h2, .in-mine > h2, .in-ask + .in-b > h2 {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em;}} .in h3 {{font-size: var(--text); font-weight: 600; margin-bottom: .5rem;}} .in h2 + .in-note {{margin: .3rem 0 1rem; max-width: 62em;}}
.in-now {{display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .8rem 2rem; padding: .8rem 0 .2rem;}} .in-strip {{display: flex; flex-wrap: wrap; gap: .4rem 2.4rem; margin: 0; padding: 0;}} .in-strip dt {{color: {muted}; font-size: var(--small);}} .in-strip dd {{margin: 0; font-weight: 600; font-size: var(--table);}} .in-strip small {{display: inline; margin-left: .5rem; font-weight: 400;}}
.in-cards {{display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: .75rem;}} .in-cards button {{display: flex; flex-direction: column; border: 1px solid {line}; border-radius: 16px; background: {surface}; color: {ink}; padding: 1.1rem 1.2rem; font: inherit; text-align: left; cursor: pointer;}} .in-cards button:hover {{border-color: {ink};}} .in-cards span {{color: {muted}; font-size: var(--table);}} .in-cards b {{display: block; margin: .15rem 0 .3rem; font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em; font-variant-numeric: tabular-nums;}} .in .in-over {{margin: .9rem 0 .6rem;}}
.in-facts {{display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 1rem 2rem; margin-top: 1.2rem;}} .in-facts b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.015em; font-variant-numeric: tabular-nums;}} .in-facts span {{color: {muted}; font-size: var(--table); line-height: 1.4; display: block;}} .in-mine .in-facts {{margin-top: 0;}}
.in-end {{margin-top: 1.1rem !important; padding-top: .9rem !important; border-top: 1px solid {rule}; font-size: var(--table);}}
.in table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums; margin-top: .6rem;}} .in :is(th, td) {{padding: .55rem 0 .55rem .9rem; text-align: right; border: 0; border-top: 1px solid {rule}; background: none; color: inherit; line-height: 1.35;}} .in th {{border-top: 0; color: {muted}; font-size: var(--small); font-weight: 400; vertical-align: bottom;}} .in :is(th, td):first-child {{text-align: left; padding-left: 0;}} .in tr.on td {{background: {tint};}} .in td button {{padding: 0; border: 0; background: none; color: inherit; font: inherit; font-weight: 600; text-align: left; text-decoration: underline; text-decoration-color: {edge}; text-underline-offset: 3px; cursor: pointer;}}
.in small.in-fresh {{color: {ink}; font-weight: 500;}} .in .in-since {{margin: .75rem 0 1rem; font-size: var(--table); color: {muted};}} .in div.in-since {{padding: .8rem 1rem; border-radius: 12px; background: {tint}; color: {ink};}} .in-since p {{font-size: var(--small); color: {muted};}} .in-since ul {{list-style: none; margin: .25rem 0 0; padding: 0; max-width: 34rem;}} .in-since li {{display: grid; grid-template-columns: minmax(0, 1fr) auto 9rem; gap: 0 .8rem; align-items: center; margin: 0; padding: 0;}} .in-since li > span {{font-weight: 600;}} .in-since button {{min-height: 2rem; padding: 0; border: 0; background: none; color: {ink}; font: inherit; font-weight: 600; text-align: left; text-decoration: underline; text-decoration-color: {edge}; text-underline-offset: 3px; cursor: pointer;}} .in-since small {{font-size: var(--small); color: {muted}; text-align: right;}} .in-since summary {{padding: .4rem 0 0; font-weight: 600; cursor: pointer;}} .in-up {{color: {up};}} .in-down {{color: RED;}} .in-soft, .in td.in-soft {{color: {muted};}} :is(.in, .sg) .in-more {{width: 100%; min-height: 2.75rem; border: 0; border-top: 1px solid {rule}; background: none; color: inherit; font: inherit; font-weight: 600; cursor: pointer;}} .in-more:hover {{text-decoration: underline; text-underline-offset: 3px;}}
.in th small {{display: block; white-space: normal;}} .in-swap {{display: inline-flex; gap: .4rem; margin: 0 0 1rem;}} .in-swap button {{min-height: 2.5rem; padding: 0 1rem; border: 1px solid {edge}; border-radius: 99px; background: {surface}; color: {ink}; font: inherit; font-size: var(--table); font-weight: 500; cursor: pointer;}} .in-swap [aria-pressed=true] {{border-color: {ink}; background: {tint}; box-shadow: inset 0 0 0 1px {ink};}} .in-picks {{display: flex; flex-wrap: wrap; gap: .6rem 1.4rem;}} .in-roll {{overflow-x: auto; margin-top: .8rem;}} .in .in-grid {{margin: 0; border-collapse: separate; border-spacing: 0;}} .in .in-grid :is(th, td), .in .in-grid small {{white-space: nowrap;}} .in .in-grid :is(th, td) {{padding: .45rem .3rem; min-width: 3rem;}} .in .in-grid :is(th, td):first-child {{position: sticky; left: 0; z-index: 1; background: {surface}; padding-left: 0; min-width: 9.5rem;}} .in .in-grid tbody tr:first-child td {{font-weight: 600;}} .in td.g3 {{background: color-mix(in srgb, {up} 38%, {surface});}} .in td.g2 {{background: color-mix(in srgb, {up} 24%, {surface});}} .in td.g1 {{background: color-mix(in srgb, {up} 11%, {surface});}} .in td.r1 {{background: color-mix(in srgb, RED 12%, {surface});}} .in td.r2 {{background: color-mix(in srgb, RED 26%, {surface});}} .in td.r3 {{background: color-mix(in srgb, RED 42%, {surface});}} .in-rest:empty {{display: none;}} .in-eight .in-grid {{width: 100%;}} .in .in-eight td:first-child small {{white-space: normal; font-weight: 400;}} .in-word {{padding: 0; border: 0; background: none; color: inherit; font: inherit; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}} .in-ask {{display: flex; flex-wrap: wrap; gap: .7rem 1.6rem; margin-top: 1rem;}} .in-pick {{display: inline-flex; align-items: center; gap: .6rem; color: {muted}; font-size: var(--table);}} .in-pick :is(select, input) {{min-height: 2.75rem; padding: 0 .7rem; border: 1px solid {edge}; border-radius: 10px; background: {surface}; color: {ink}; font: inherit; font-size: var(--text); min-width: 0; max-width: 17rem;}} .in-pick :is(select, input):focus-visible {{outline: 2px solid {accent}; outline-offset: 1px;}}
.in-map {{position: relative;}} .in-map svg {{display: block; overflow: visible;}} .in-map path {{stroke: {edge}; fill: none;}} .in-map rect.good {{fill: {up}; fill-opacity: .07;}} .in-map rect.poor {{fill: {put}; fill-opacity: .08;}} .in-map text {{fill: {muted}; font-size: var(--small); font-family: inherit;}} .in-map .name {{fill: {ink}; font-weight: 500; pointer-events: none;}} .in-map .corner {{font-weight: 600;}} .in-map circle {{cursor: pointer; stroke: {surface}; stroke-width: 1.5; fill-opacity: .85;}} .in-map circle:is(:hover, :focus) {{fill-opacity: 1; stroke: {ink}; outline: none;}} .in-map .flat {{fill: {herd};}} .in-map .up {{fill: {up};}} .in-map .down {{fill: RED;}} .in-map .mixed {{fill: {put};}} .in-tip {{position: absolute; z-index: 3; pointer-events: none; padding: .5rem .7rem; background: {surface}; border: 1px solid {edge}; border-radius: 8px; font-size: var(--small); line-height: 1.5; white-space: nowrap;}} .in-key {{margin-top: .8rem !important; color: {muted}; font-size: var(--table);}} .in-key b {{color: {ink};}}
.in-sides {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 3rem;}} .in-side {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .1rem 1rem; padding: .55rem 0; border-top: 1px solid {rule};}} .in-side > b {{font-variant-numeric: tabular-nums;}} .in-side i {{grid-column: 1 / -1; height: 8px; border-radius: 4px;}} .in-side i.up {{background: {up};}} .in-side i.down {{background: RED;}} .in-side small {{grid-column: 1 / -1;}}
.in-heat > div {{display: grid; grid-template-columns: 12.5rem minmax(0, 1fr) 3.4rem; align-items: center; min-height: 1.45rem;}} .in-heat b {{font-weight: 500; font-size: var(--table);}} .in-heat > div > div {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 1px; align-items: center;}} .in-heat i {{height: 1.25rem; border-radius: 1px;}} .in-heat i.on {{outline: 2px solid {ink}; z-index: 1;}} .in-heat > div > div {{touch-action: pan-y; cursor: crosshair;}} .in-read button {{margin-left: .7rem; padding: .3rem 0; border: 0; background: none; color: {ink}; font: inherit; font-weight: 600; text-decoration: underline; text-decoration-color: {edge}; text-underline-offset: 3px; cursor: pointer;}} .in-years > em {{text-align: right;}} .in .in-heat > div > em {{font-style: normal; width: auto; text-align: right; color: {ink}; font-variant-numeric: tabular-nums;}} .in .in-read {{background: {surface}; padding: .45rem 0; font-size: var(--table);}} .in-heat .in-years em {{font-style: normal; font-size: var(--small); color: {muted}; white-space: nowrap; width: 0;}} .in-all {{margin-bottom: .5rem;}} .in-all b {{font-weight: 600;}} .in .in-tones {{display: flex; flex-wrap: wrap; gap: .2rem 1rem; margin: 0 0 1rem !important;}} .in-tones span {{display: inline-flex; align-items: center; gap: .35rem;}} .in-tones i {{width: 1rem; height: 1rem; border-radius: 3px;}}
.in i.u3 {{background: {up};}} .in i.u2 {{background: color-mix(in srgb, {up} 65%, {surface});}} .in i.u1 {{background: color-mix(in srgb, {up} 32%, {surface});}} .in i.flat {{background: {panel};}} .in i.d1 {{background: color-mix(in srgb, RED 35%, {surface});}} .in i.d2 {{background: color-mix(in srgb, RED 68%, {surface});}} .in i.d3 {{background: RED;}} .in-heat i.none {{background: none;}} .in-get {{margin-top: .8rem;}}
@media (min-width: 641px) {{.in .in-narrow {{display: none;}}}}
@media (max-width: 375px) {{.in .in-eight .in-grid :is(th, td):first-child {{min-width: 5.3rem;}} .in .in-eight .in-grid thead th {{white-space: normal;}} .in .in-eight .in-grid td:not(:first-child) {{letter-spacing: -.02em;}} .in-tabs {{gap: 0 .7rem !important;}} .in-tabs button {{font-size: var(--small) !important;}} .in-new {{padding-inline: .2rem !important;}}}}
@media (max-width: 640px) {{
  .in-long {{display: none;}} .in-eight:not(.old) .in-old, .in-eight.old .in-new4 {{display: none;}} .in .in-eight .in-grid :is(th, td) {{min-width: 0; padding-inline: .15rem;}} .in .in-eight .in-grid td:not(:first-child) {{font-size: var(--small);}} .in .in-eight .in-grid :is(th, td):first-child {{min-width: 6rem; max-width: 7.5rem; padding-left: 0;}} .in-tabs {{flex-wrap: wrap; gap: 0 1rem;}} .in-tabs button {{gap: .25rem; min-height: 2.5rem; font-size: var(--table);}} .in .in-grid td:first-child {{white-space: normal; min-width: 7.5rem; max-width: 7.5rem;}} .in .in-grid :is(th, td):first-child {{min-width: 7.5rem;}} .sg-read {{grid-template-columns: 1fr !important;}} .in-new {{padding-inline: .3rem;}} .in td :is(a, button) {{display: inline-flex; align-items: center; min-height: 2rem;}} .in-lines .in-side {{width: 100%; border: 0; border-top: 1px solid {rule}; background: none; color: inherit; font: inherit; text-align: left; cursor: pointer;}} .in-lines .in-side:first-child {{border-top: 0;}} .in-lines {{margin-top: .5rem;}} .in-last {{margin-top: .8rem !important; font-size: var(--small);}} .in-strip {{gap: .25rem .9rem;}} .in-strip > div {{display: flex; gap: .35rem; align-items: baseline;}} .in-strip dd {{font-size: var(--small);}} .in-strip small {{margin-left: .3rem;}} .in-read button {{display: block; margin-left: 0;}} .in-b:has(> .in-note:last-child) {{padding-bottom: 1rem;}} .in-b > .in-note:last-child {{margin-bottom: 0;}} .in-now {{gap: .7rem;}} .in-find {{white-space: nowrap;}} .in-cards {{grid-template-columns: minmax(0, 1fr);}} .in-cards button {{display: grid; grid-template-columns: 1fr auto; gap: 0 1rem; padding: .8rem 1rem;}} .in-cards small {{grid-column: 1 / -1; margin-top: .2rem;}} .in-cards b {{font-size: var(--block-title); margin: 0;}} .in-b {{padding: 1.1rem 1rem;}} .in .in-wide {{display: none;}} .in-facts {{grid-template-columns: 1fr 1fr; gap: 1rem;}} .in-sides {{grid-template-columns: minmax(0, 1fr);}} .in :is(th, td) {{padding-left: .5rem;}} .in td:first-child {{padding-block: .7rem;}} .in td:not(:first-child) {{white-space: nowrap;}} .in-pick {{display: flex; width: 100%;}} .in-pick > :is(select, input) {{flex: 1; min-width: 0; max-width: none;}} .in-pick:has([list]) {{gap: .45rem;}}
  .in-heat > div {{grid-template-columns: minmax(0, 1fr) auto; margin-bottom: .35rem; gap: 0 .5rem;}} .in-heat > div > div {{grid-column: 1 / -1; grid-row: 2; gap: 0;}} .in[data-at]:not([data-at=overview]) .in-strip > :last-child {{display: none;}} body:has(.in[data-at]:not([data-at=overview])) .page-lead {{display: none;}} .in-heat > div > b {{grid-area: 1 / 1;}} .in-heat > div > em {{grid-area: 1 / 2;}} .in-heat .in-years span {{display: none;}} .in-heat i {{height: 1.5rem; border-radius: 0;}} .in-heat b {{min-height: 1.6rem;}} .in-read {{position: sticky; top: var(--bar, 0px); z-index: 2;}}
}}
</style>"""


def script():
    """The page itself, which industries.js starts."""
    folder = data.DATA_DIR.parent / "visitor_tools"
    return (folder / "sales.js").read_text().replace('"/* sales.css */"', json.dumps((folder / "sales.css").read_text()))


def draw_style(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    st.html(f"""<style>
    [data-testid="stMain"]:has(.st-key-signs) {{background: {c['page']};}} .st-key-signs {{gap: .75rem;}}
    .sg {{color: {c['ink']}; font-size: var(--text); line-height: 1.5;}} .sg :is(p, h1, h2, h3, dl, dd, ul) {{margin: 0; padding: 0;}} .sg small {{color: {c['muted']}; font-size: var(--small); line-height: 1.45;}} .sg b {{font-weight: 600;}}
    .sg-top {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr); gap: 1.4rem 3rem; align-items: start;}} .sg-top h2 {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em; text-wrap: balance;}} .sg-pic {{grid-column: 2; grid-row: 1 / 3;}} .sg-top {{row-gap: .2rem; grid-template-rows: auto 1fr;}} .sg-say > p, .sg-key > p {{margin-top: .6rem;}} .sg-say > p.sg-title {{margin: 0 0 .35rem; font-weight: 600; color: {c['muted']};}}
    .sg-facts {{display: grid; gap: .45rem; margin-top: 1rem !important; padding-top: .9rem !important; border-top: 1px solid {c['rule']};}} .sg-facts > div {{display: grid; grid-template-columns: 1fr auto; gap: 1rem;}} .sg-facts dd {{font-weight: 600; font-variant-numeric: tabular-nums;}}
    .sg-chart {{display: grid; grid-template-columns: minmax(0, 1fr) 2.3rem; gap: .25rem .5rem; font-size: var(--small); color: {c['muted']}; font-variant-numeric: tabular-nums; line-height: 1;}} .sg-chart svg {{width: 100%; height: 11.5rem; display: block; overflow: visible;}} .sg-plot {{position: relative;}} .sg-plot i {{position: absolute; width: 9px; height: 9px; margin: -4.5px; border-radius: 50%; background: {c['accent']}; box-shadow: 0 0 0 2px {c['surface']}; pointer-events: none;}} .sg-plot i b {{position: absolute; left: 50%; transform: translateX(-50%); bottom: 13px; color: {c['ink']}; font-size: var(--table); font-style: normal; background: {c['surface']}; padding: 1px 3px; border-radius: 3px;}} .sg-plot i:first-of-type b {{left: auto; right: 0; transform: none;}} .sg-plot i + i b {{bottom: auto; top: 13px;}} .sg svg path.bad {{fill: {c['line']}; fill-opacity: .6; stroke: none;}} .sg-y {{position: relative;}} .sg-y span {{position: absolute; transform: translateY(-50%);}} .sg-x {{position: relative; height: 1.1rem;}} .sg-x span {{position: absolute; transform: translateX(-50%); padding-top: .3rem;}}
    .sg svg path {{fill: none; stroke-width: 2.25; stroke-linejoin: round; vector-effect: non-scaling-stroke;}} .sg svg .own {{stroke: {c['accent']};}} .sg svg .all {{stroke: {c['herd']};}} .sg svg .grid {{stroke: {c['line']}; stroke-width: 1;}} .sg svg .half {{stroke: {c['herd']}; stroke-width: 1; stroke-dasharray: 3 4;}} .sg svg rect {{fill: transparent;}} .sg svg rect:hover {{fill: {c['ink']}; fill-opacity: .07;}}
    .sg-names {{display: flex; flex-wrap: wrap; gap: .1rem 1.4rem; margin-bottom: .7rem !important; font-size: var(--small);}} .sg-names span {{display: inline-flex; align-items: center; gap: .4rem;}} .sg-names span::before {{content: ""; width: 1rem; height: 3px; border-radius: 2px; background: {c['accent']};}} .sg-names .rec::before {{height: .8rem; background: {c['line']}; border: 1px solid {c['line']};}} .sg-names .all::before {{background: {c['herd']};}}
    .sg-row, .sg-head {{display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1.2fr) 7.4rem 7rem 8.6rem 1rem; gap: 0 1.4rem; align-items: center;}} .sg-head small {{display: block;}} .sg-read {{display: grid; grid-template-columns: 1fr 1fr; gap: .5rem 2.5rem; margin-bottom: 1rem; padding: .9rem 1.1rem; border-radius: 12px; background: {c['panel']}; font-size: var(--table);}} .sg-head {{color: {c['muted']}; font-size: var(--small); line-height: 1.3; padding-bottom: .5rem;}} .sg :is(.sg-row, .sg-head) > .num {{text-align: right; font-variant-numeric: tabular-nums;}}
    .sg details.sg-one {{border-top: 1px solid {c['rule']};}} .sg-row {{min-height: 3.4rem; cursor: pointer; list-style: none;}} .sg-row::-webkit-details-marker {{display: none;}} .sg-plain {{border-top: 1px solid {c['rule']}; cursor: default;}} .sg-plain::after {{visibility: hidden;}} summary.sg-row:hover b {{text-decoration: underline; text-underline-offset: 3px;}} .sg-row > b {{font-size: var(--text);}} .sg-row .now {{font-size: var(--block-title); font-weight: 700;}}
    .sg-line {{position: relative; display: block;}} .sg-line i {{position: absolute; right: 0; width: 7px; height: 7px; margin: -3.5px; border-radius: 50%; background: {c['accent']};}} .sg .near {{display: none;}} .sg-row > b small {{display: block; font-weight: 400;}} .sg-row svg {{width: 100%; height: 1.9rem; display: block; overflow: visible;}} .sg-row::after {{content: ""; width: .5rem; height: .5rem; border: solid {c['muted']}; border-width: 0 2px 2px 0; transform: rotate(45deg) translate(-2px, -2px); justify-self: end;}} .sg-one[open] .sg-row::after {{transform: rotate(-135deg) translate(-2px, -2px);}}
    .sg-tag {{justify-self: end; font-variant-numeric: tabular-nums; border-radius: 6px; padding: .12rem .5rem; font-size: var(--small); font-weight: 600; white-space: nowrap; background: {c['panel']};}} .sg-tag.up {{color: {c['up']}; background: color-mix(in srgb, {c['up']} 13%, transparent);}} .sg-tag.down {{color: {red}; background: color-mix(in srgb, {red} 13%, transparent);}}
    .sg-open {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 1.2rem 3rem; padding: .6rem 0 1.6rem;}} .sg h3 {{font-size: var(--text); font-weight: 600; margin-bottom: .5rem;}}
    .sg table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .sg :is(th, td) {{border: 0; border-top: 1px solid {c['rule']}; background: none; color: {c['ink']}; padding: .5rem 0 .5rem .9rem; text-align: right; font-weight: 400; line-height: 1.35;}} .sg thead th {{border-top: 0; color: {c['muted']}; font-size: var(--small); vertical-align: bottom;}} .sg :is(th, td):first-child {{padding-left: 0; text-align: left;}} .sg table a {{color: inherit; font-weight: 600; text-decoration: underline; text-decoration-color: {c['edge']}; text-underline-offset: 3px;}} .sg td.up {{color: {c['up']};}} .sg td.down {{color: {red};}} .sg td b {{font-size: var(--text);}}
    :is(.sg-fold, .sg-lesson) > summary {{display: inline-flex; align-items: center; min-height: 2.75rem; font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}} .sg-early {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .4rem 3rem; align-items: start;}} .sg-test {{grid-column: 1 / -1;}} .sg-test summary {{display: inline-flex; align-items: center; min-height: 2.75rem; font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}} .sg-test h3 {{margin-top: .4rem;}} .sg-test table {{max-width: 46rem;}} .sg-test td small {{margin-left: .5rem; white-space: nowrap;}} .sg-test td {{white-space: nowrap;}} .sg-early p + p {{margin-top: .7rem;}}  .sg-list {{display: grid; gap: .3rem; padding-left: 1.2rem !important; max-width: 62em;}} .sg-list li {{margin: 0; padding: 0;}}
    .sg-ex {{display: flex; flex-wrap: wrap; gap: .2rem .9rem; align-items: baseline;}} .sg-ex > b {{margin-right: .4rem;}} .sg-ex span b {{font-size: var(--block-title); font-weight: 700;}} .sg-steps {{display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem 3rem; margin-top: 1rem;}} .sg-steps h3 {{margin-bottom: .2rem;}} .sg .sg-title {{font-weight: 600; color: {c['muted']}; font-size: var(--table);}} .sg p a {{color: inherit; font-weight: 600; text-decoration: underline; text-decoration-color: {c['edge']}; text-underline-offset: 3px;}} .sg-more {{margin-top: .8rem !important;}} .sg-more a {{display: inline-flex; align-items: center; min-height: 2.75rem;}} .sg-gap {{margin-top: 1rem !important;}} .sg-mean {{margin-bottom: .8rem !important; font-weight: 600;}} .sg-title + .sg-facts {{margin-top: .4rem !important; padding-top: .5rem !important;}}
    .sg-rows {{display: flex; flex-direction: column;}} .sg-all:has([value="change"]:checked) .sg-one {{order: var(--by-change);}} .sg-all:has([value="growth"]:checked) .sg-one {{order: var(--by-growth);}} .sg-rest {{padding-top: .7rem !important; border-top: 1px solid {c['rule']};}}
    .sg-sort {{display: flex; align-items: center; gap: .4rem; border: 0; margin: 0 0 .7rem; padding: 0; font-size: var(--table);}} .sg-sort legend {{float: left; margin-right: .3rem; padding: 0; color: {c['muted']};}} .sg-sort label {{position: relative; display: inline-flex; align-items: center; min-height: 2.1rem; padding: 0 .85rem; border: 1px solid {c['line']}; border-radius: 99px; cursor: pointer; font-weight: 500;}} .sg-sort input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0;}} .sg-sort label:has(:checked) {{background: {c['tint']}; border-color: {c['accent']};}} .sg-sort label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: 2px;}}
    @media (min-width: 901px) {{.sg-pic .sg-chart svg {{height: 15.5rem;}}}}
    @media (max-width: 900px) {{.sg-top, .sg-open, .sg-early, .sg-steps {{grid-template-columns: minmax(0, 1fr);}} .sg-pic {{grid-area: auto;}} .sg-top {{row-gap: 1rem;}} .sg-top .sg-facts {{margin-top: 0 !important;}} .sg h3.sg-not {{margin-top: .7rem;}}}}
    @media (max-width: 640px) {{
      .sg-sort label {{min-height: 2.75rem;}} .sg-sort label.wide {{display: none;}}
      .sg-row, .sg-head {{grid-template-columns: minmax(0, 1fr) 3.2rem 3.2rem 4.4rem .8rem; gap: 0 .5rem;}} .sg-row {{padding: .5rem 0;}} .sg .sg-row > b {{line-height: 1.3;}} :is(.sg-row, .sg-head) > .last {{display: none;}} .sg-tag {{padding-inline: .35rem;}} :is(.sg-row, .sg-head, .sg-sort) .long {{display: none;}} .sg :is(.sg-row, .sg-head) .near {{display: block;}}
      .sg-chart svg {{height: 9.5rem;}} .sg table a {{display: inline-flex; align-items: center; min-height: 2.75rem;}} .sg-open :is(th, td), .sg-early :is(th, td) {{padding-left: .5rem;}} .sg-test small {{display: block; margin: 0;}} .sg-open :is(th, td) {{padding-block: .15rem;}}
    }}
    @media (max-width: 380px) {{.sg :is(.sg-row, .sg-head) .near {{display: none;}} .sg-row, .sg-head {{grid-template-columns: minmax(0, 1fr) 3.2rem 4.4rem .8rem;}}}} /* names need the room of the line */
    </style>""")


def _write(text):
    return html.escape(str(text).replace("'", "’"))


def path(values, wide=1000, high=100):
    step = wide / (len(values) - 1)
    spots = [None if value is None else f"{at * step:.1f} {high - value * high / 100:.1f}" for at, value in enumerate(values)]
    return " ".join(("M" if at == 0 or spots[at - 1] is None else "L") + spot for at, spot in enumerate(spots) if spot)


def spark(values, kind):
    """A line of quarters between nobody and everybody, with half as a thin line."""
    return f'<span class="sg-line {kind}"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><path class="half" d="M0 50H1000"/><path class="own" d="{path(values)}"/></svg><i style="top: {100 - values[-1]:.0f}%"></i></span>'


def chart(names, values, all_=None, label="All companies"):
    """The line of one group, over that of all companies if given. Every quarter says its numbers when pointed at."""
    step = 1000 / (len(names) - 1)
    lines = "".join(f'<path class="{"half" if height == 50 else "grid"}" d="M0 {height}H1000"/>' for height in (0, 50, 100))
    second = f'<path class="all" d="{path(all_)}"/>' if all_ else ""
    spots = "".join(f'<rect x="{at * step - step / 2:.1f}" y="0" width="{step:.1f}" height="100"><title>{signs.quarter(name)}: {values[at]:.0f}%{f", all companies {all_[at]:.0f}%" if all_ else ""}</title></rect>' for at, name in enumerate(names) if values[at] is not None)
    years = "".join(f'<span style="left: {at / (len(names) - 1) * 100:.1f}%">{name[:4]}</span>' for at, name in enumerate(names) if name.endswith("Q1") and int(name[:4]) % 4 == 0)
    low = min(range(len(names)), key=lambda at: 999 if values[at] is None else values[at])
    marks = [(len(names) - 1, f"{values[-1]:.0f}%")] + ([(low, f"{values[low]:.0f}%")] if not all_ else [])
    dots = "".join(f'<i style="left: {at / (len(names) - 1) * 100:.1f}%; top: {100 - values[at]:.1f}%"><b>{text}</b></i>' for at, text in marks)
    first = names.index("2020Q1") - .5
    bad = f'<path class="bad" d="M{first * step:.1f} 0H{(first + 2) * step:.1f}V100H{first * step:.1f}Z"/>'
    return f"""<div class="sg-chart"><div class="sg-plot"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label="{_write(label)}: share of companies that sold more than a year before, from {signs.quarter(names[0])} to {signs.quarter(names[-1])}">{bad}{lines}{second}<path class="own" d="{path(values)}"/>{spots}</svg>{dots}</div>
    <div class="sg-y"><span style="top: 0">100%</span><span style="top: 50%">50%</span><span style="top: 100%">0%</span></div><div class="sg-x">{years}</div></div>"""


def top_html(found, tabs=False):
    """The first block. Beside the tabs, which say what rose and fell the most themselves, it leaves these two out."""
    names, every = found["quarters"], found["all"]
    grew = signs.shares(every)
    moved = by_change(found)
    turn = lambda row: f"{row[2][-5]:.0f}% to {row[2][-1]:.0f}%"
    facts = [(f"{signs.months(names[-2])}, the quarter before", f"{grew[-2]:.0f}%"), (f"{signs.months(names[-5])}, a year before", f"{grew[-5]:.0f}%"), *([(f"Grew faster than inflation of {found['prices'][-1]:.1f}%, {signs.quarter(names[-1])}", f"{100 * every['real'][-1] / every['n'][-1]:.0f}%")] if every["real"][-1] is not None else []), *([] if tabs else [(f"Biggest rise in a year: {moved[-1][1]}", turn(moved[-1])), (f"Biggest fall in a year: {moved[0][1]}", turn(moved[0]))])]
    beaten = 10 * sum(value < grew[-1] for value in grew[:-1]) / (len(grew) - 1)
    rank = f"These {grew[-1]:.0f}% are more than in about {10 * round(beaten)}% of the quarters since {names[0][:4]}." if beaten >= 5 else f"These {grew[-1]:.0f}% are fewer than in about {100 - 10 * round(beaten)}% of the quarters since {names[0][:4]}."
    fewer = [name for _, name, values in moved if values[-1] < 50]
    broad = f"In {len(moved) - len(fewer)} of {len(moved)} industries most companies grew" + (f", but not in {' and '.join(sorted(fewer))}." if 0 < len(fewer) < 3 else ".")
    return f"""<div class="sg sg-top"><div class="sg-say"><p class="sg-title">{signs.months(names[-1])}</p><h2>{grew[-1]:.0f}% of Companies Sold More Than a Year Before</h2><p>We compare each company’s sales of {signs.months(names[-1])} with its sales of {signs.months(names[-5])}. {rank} {broad}</p></div>
    <div class="sg-pic"><p class="sg-names one"><b>Companies that sold more than a year before</b><span class="rec">Recession</span></p>{chart(names, grew)}</div>
    <div class="sg-key"><p class="sg-title">Companies that sold more than a year before</p><dl class="sg-facts">{"".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in facts)}</dl></div></div>"""


def by_change(found):
    """[(change of the share over a year, industry, its shares)], from the biggest fall to the biggest rise."""
    return sorted(((values[-1] - values[-5], name, values) for name, own in found["industries"].items() for values in [signs.shares(own)]), key=lambda row: row[0])


def example_html(found):
    """How to read the page, told with the industry that changed the most."""
    names = found["quarters"]
    _, name, values = by_change(found)[-1]
    own, now, was, first = found["industries"][name], signs.months(names[-1]), signs.months(names[-5]), signs.months(names[-9])
    middle = own["middle"][-1]
    steps = [
        ("What Was Counted", f"In {was}, {own['grew'][-5]} of {own['n'][-5]} companies sold more than in {first}: {values[-5]:.0f}%. In {now}, {own['grew'][-1]} of {own['n'][-1]} sold more than in {was}: {values[-1]:.0f}%."),
        ("What It Means", f"{signs.meaning(values[-1], values[-5])} Part of such a jump is that the year before was weak, which is easier to beat."),
        ("How You Can Use It", f"Compare a company with its industry. Here the typical one, in the middle of the list, sold {abs(middle):.1f}% {'more' if middle >= 0 else 'less'} than a year before. If a company did much worse, the reason may lie in the company and not in its industry."),
        ("What It Doesn’t Tell You", "Whether profits grew, or where share prices go next. Higher sales can also come from higher prices or from buying another company."),
    ]
    return f"""<details class="sg sg-lesson" open><summary>What {values[-5]:.0f}% to {values[-1]:.0f}% Means for You</summary><p class="sg-ex"><b>{name}</b><span>{signs.quarter(names[-5])} <b>{values[-5]:.0f}%</b></span><span aria-hidden="true">→</span><span>{signs.quarter(names[-1])} <b>{values[-1]:.0f}%</b></span></p><div class="sg-steps">{"".join(f"<div><h3>{title}</h3><p>{text}</p></div>" for title, text in steps)}</div></details>"""


def money(millions):
    return f"${millions / 1e3:,.1f}B" if millions >= 1e3 else f"${millions:,.0f}M"


def company_rows(named, stocks):
    rows = []
    for ticker, now, was in named:
        growth = 100 * (now / was - 1)
        name = _write(home_stories.short_name(stocks["company"][ticker])) if ticker in stocks.index else _write(ticker)
        name = f'<a href="stock?stock={quote(ticker)}" target="_self">{name}</a>' if ticker in stocks.index else name
        rows.append(f'<tr><th scope="row">{name}</th><td>{money(now)}</td><td class="{"up" if growth > 0 else "down"}">{percent(growth)}</td></tr>')
    return "".join(rows)


def signed(growth):
    return f"{growth:+.1f}".replace("-", "−")


def percent(growth):
    """With a decimal where a whole number would say 0."""
    return f"{signed(growth)}%" if abs(growth) < .95 else f"{growth:+.0f}%".replace("-", "−")


def cells(name, own):
    """What a closed row shows."""
    values = signs.shares(own)
    change = round(values[-1]) - round(values[-5])
    word = "up " if change > 0 else "down " if change < 0 else ""
    return f'<b>{name}<small>{own["grew"][-1]} of {own["n"][-1]} <span class="long">companies sold more</span><span class="near">Typical {signed(own["middle"][-1])}%</span></small></b>{spark(values, "long")}{spark(values[-NEAR:], "near")}<span class="num now">{values[-1]:.0f}%</span><span class="sg-tag {signs.color(change) if change < 0 or values[-1] >= 50 else ""}"><span class="long">{word}</span>from {values[-5]:.0f}%</span><span class="num last">{signed(own["middle"][-1])}%</span>'


def industry_html(industry, own, found, stocks, place, more=""):
    """A row that opens the industry's line and its largest companies. place is where it stands when the list is sorted by change."""
    names, every, values = found["quarters"], signs.shares(found["all"]), signs.shares(own)
    share = lambda at: f"{own['grew'][at]} of {own['n'][at]}, or {values[at]:.0f}%"
    facts = [(signs.months(names[-1]), share(-1)), (signs.months(names[-2]), share(-2) if values[-2] is not None else "Too few companies"), (signs.months(names[-5]), share(-5)), (f"Typical sales growth, {signs.quarter(names[-1])} against {signs.quarter(names[-5])}", f"{signed(own['middle'][-1])}%")]
    return f"""<details class="sg-one" name="sg" style="--by-change: {place}; --by-growth: {-round(10 * own["middle"][-1])}"><summary class="sg-row">{cells(industry, own)}</summary>
    <div class="sg-open"><div><p class="sg-mean">{signs.meaning(values[-1], values[-5])}</p><p class="sg-names"><span>{industry}</span><span class="all">All companies</span></p>{chart(names, values, every, industry)}<p class="sg-title sg-gap">Companies that sold more than a year before</p><dl class="sg-facts">{"".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in facts)}</dl></div>
    <div><h3>The Largest Companies</h3><table><thead><tr><th>Company</th><th>Sales, {signs.quarter(names[-1])}</th><th>Against {signs.quarter(names[-5])}</th></tr></thead><tbody>{company_rows(own["named"], stocks)}</tbody></table>{more}</div></div></details>"""


def industries_html(found, stocks, linked=False):
    names = found["quarters"]
    change = lambda own: signs.shares(own)[-1] - signs.shares(own)[-5]
    listed = signs.by_share(found)
    places = {name: place for place, (name, _) in enumerate(sorted(listed, key=lambda pair: -change(pair[1])))}
    rows = "".join(industry_html(name, own, found, stocks, places[name], f'<p class="sg-more"><a href="industry-sales?view=companies&amp;industry={quote(name)}" target="_self">Winners and Losers in {name}</a></p>' if linked else "") for name, own in listed)
    now, was = signs.quarter(names[-1]), signs.quarter(names[-5])
    rest = f'<p class="sg-rest"><small>Typical sales growth is that of the company in the middle, {now} against {was}. The dashed lines are 50%. Green: at least {signs.STANDS_OUT} more of every 100 companies grew than a year before, and most do. Red: at least {signs.STANDS_OUT} fewer.</small></p>'
    sort = '<fieldset class="sg-sort"><legend>Sort by</legend><label><input type="radio" name="sg-sort" value="now" checked>Most<span class="long">&nbsp;Companies</span>&nbsp;Growing</label><label><input type="radio" name="sg-sort" value="change">Biggest Rise</label><label class="wide"><input type="radio" name="sg-sort" value="growth">Sales Growth</label></fieldset>'
    return f'<div class="sg sg-all">{sort}<div class="sg-head"><span>Industry</span><span class="long">Since {names[0][:4]}</span><span class="near">5 Years</span><span class="num"><span class="long">Companies That </span>Sold More<small>{now}</small></span><span class="num">A Year Before<small>{was}</small></span><span class="num last">Typical Sales Growth<small>{now} against {was}</small></span><span></span></div><div class="sg-rows">{rows}</div><div class="sg-row sg-plain">{cells("All Others", found["others"])}</div>{rest}</div>'


def reading_html(found):
    """What the percentages of the list say, with the first industry as the example."""
    name, own = signs.by_share(found)[0]
    now, was, share, middle = signs.months(found["quarters"][-1]), signs.months(found["quarters"][-5]), signs.shares(own)[-1], own["middle"][-1]
    many = f"all {own['n'][-1]}" if own["grew"][-1] == own["n"][-1] else f"{own['grew'][-1]} of {own['n'][-1]}"
    return f"""<div class="sg sg-read"><p><b>{name}, {share:.0f}%:</b> {many} companies sold more in {now} than in {was}. This percentage counts companies. It isn’t how fast they grew.</p><p><b>How fast they grew</b> is the typical sales growth: the company in the middle of this industry sold {abs(middle):.1f}% {"more" if middle >= 0 else "less"}.</p></div>"""


def early_html(found):
    (rose, count), staff = found["rest"], found["industries"]["Staffing"]["n"][-1]
    of = lambda some, count: f"<b>{100 * some / count:.0f}%</b><small>{some} of {count}</small>"
    rows = "".join(f'<tr><th scope="row">{name}</th><td>{of(*own["up"])}</td><td>{of(*own["down"])}</td></tr>' for name, own in found["industries"].items() if "up" in own)
    return f"""<details class="sg-fold"><summary>See What We Tested</summary><div class="sg sg-early"><div><p>Home builders, truckers, staffing, cars, home goods, chips and electronics, restaurants and machinery are said to turn before everybody else. So we used each to forecast how many of the other companies would grow half a year later, in the {len(found['quarters']) // 4} years since 2011.</p>
    <p><b>Only chips and electronics did better than assuming no change, and only just:</b> forecasts made with them were off by 7.5 points on average, and assuming no change was off by 7.7. That can be luck.</p>
    <p>So read this page as a picture of now, not as a forecast.</p></div>
    <div><h3 class="sg-not">Good to Know</h3><ul class="sg-list"><li>This is about companies that report to the SEC. Most private companies are missing.</li>
    <li>There was only one recession in these years, the pandemic of 2020.</li><li>Small groups jump. Staffing has {staff} companies, so one of them moves its number by {100 / staff:.0f} points.</li></ul></div>
    <details class="sg-test"><summary>See the Test</summary><h3>How Often the Other Companies Picked Up Half a Year Later</h3><table><thead><tr><th>Industry</th><th>After It Picked Up</th><th>After It Slowed</th></tr></thead><tbody><tr><th scope="row">Any quarter</th><td colspan="2">{of(rose, count)}</td></tr>{rows}</tbody></table><p style="margin-top: .6rem"><small>Picking up means that more companies grew than half a year before. Staffing has too few years to say much.</small></p></details></div></details>"""


def with_heat(made, found):
    """The figures for the tabs, with every quarter's share of growing companies as whole numbers."""
    whole = lambda own: [None if value is None else round(value) for value in signs.shares(own)]
    typical = lambda own: [None if share is None else value for share, value in zip(signs.shares(own), own["middle"])]
    return made | {"heat": {"quarters": found["quarters"], "all": whole(found["all"]), "rows": {name: whole(own) for name, own in found["industries"].items()}, "growth": {name: typical(own) for name, own in [("All Companies", found["all"]), *found["industries"].items()]}}}


def slug(name):
    return re.sub("[^a-z]+", "-", name.lower())


def keep_files(found):
    """One Excel file for each industry's history, for members."""
    for name, own in {"All Companies": found["all"], **found["industries"]}.items():
        shares = [None if value is None else round(value, 1) for value in signs.shares(own)]
        lines = [("Companies counted", "", own["n"], "#,##0", False, None), ("Sold more than a year before", "", own["grew"], "#,##0", False, None), ("Share that sold more, %", "", shares, "0.0", True, None), ("Typical sales growth, %", "the company in the middle", own["middle"], "0.0", False, None)]
        heads = [signs.quarter(quarter) for quarter in found["quarters"]]
        table_files.KEEP(FILE + slug(name), {"history": (f"industry-sales-{slug(name)}.xlsx", table_files.workbook(name, "Industry Sales", "US companies with $25 million or more in sales in the quarter a year before", {"By Quarter": (heads, [None] * len(heads), [("", lines)])}))})


def newest():
    """The figures that the page shows: those of the file, with the newest quarters counted again. Insights takes its finding from here, too."""
    rows = data.industry_rows()
    return signs.table() if rows is None else industry_sales.longer(signs.table(), rows, data.company_industries())


def draw_page(colors):
    found, rows = newest(), data.industry_rows()
    if rows is not None:
        industries = data.company_industries()
        made = with_heat(industry_sales.put_together(rows, industries, {ticker: home_stories.short_name(name) for ticker, name in data.scan_table()["company"].items()}), found)
        table, days = monthly_sales.load(MONTHLY)
        made["monthly"] = monthly_sales.so_far(table, days, made["next"], found)
        made["tested"] = {"rest": found["rest"], "rows": [[name, *own["up"], *own["down"]] for name, own in found["industries"].items() if "up" in own]}
        made["real"] = None if found["all"]["real"][-1] is None else [found["prices"][-1], round(100 * found["all"]["real"][-1] / found["all"]["n"][-1])]
        new = {}
        if NEXT:
            proof = industry_sales.evidence(rows, data.load("reports"), {row[0] for part in ("companies", "fresh", "early") for row in made[part]})
            made["unsure"] = industry_sales.unproven(made["companies"], proof)
            new = {"next": NEXT(), "proof": PROOF(proof)}
        if table_files.KEEP:
            keep_files(found)
    tool_look.draw_styles(colors)
    draw_style(colors)
    tool_look.head(TITLE, LEAD, grows="industries")
    names = found["quarters"]
    if rows is not None:
        red = market_board.FALLING["light" if colors["surface"] == "#ffffff" or colors["surface"].startswith("var") else "dark"]
        st.html(TABS_STYLE.format(**colors).replace("RED", red))
        if NEXT:  # what stands below is for visitors without scripts, and for the page before, which industries.js draws when sales.js doesn't load
            st.html("<style>@media (scripting: enabled) {body:not(:has(.in-tabs)) .st-key-signs {display: none;}}</style>")
        with st.container(key="industry_tabs"):
            _tabs(key="industry_tabs_part", data=({"file": SAVE(made)} if SAVE else made) | {"get": table_files.button(FILE + "NAME", "history")} | new)
    with st.container(key="signs"):
        with blocks.block("sg_industries", "Every Industry", f"Of 100 companies in each industry, how many sold more in {signs.months(names[-1])} than in {signs.months(names[-5])}. Press one to see its companies."):
            st.html(reading_html(found))
            st.html(industries_html(found, data.scan_table(), rows is not None))
        st.html('<div class="in in-rest"></div>')  # visitor_tools/industries.js writes here what stands out
        with blocks.block("sg_top"):
            st.html(top_html(found, rows is not None))
            st.html(f'<div class="sg"><small>{found["all"]["n"][-1]:,} US companies with $25 million or more in sales in the quarter, without banks, insurers and property. {signs.months(names[-1])} means quarters that ended {signs.ends(names[-1])}, as most of their days are in these months. {SOURCE}. The next quarter is added once most companies have reported it.</small></div>')
        with blocks.block("sg_example", f"How to Read This: {by_change(found)[-1][1]}", "The industry that changed the most, step by step."):
            st.html(example_html(found))
        with blocks.block("sg_early", "Do Some Industries Warn Us Early?", "Not reliably. We tested eight of them."):
            st.html(early_html(found))
