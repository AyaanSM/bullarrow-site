"""The page Company Fears: which companies name a word among the risks of their yearly report, now and a year before.

Only drawing happens here. company_worries.py has the rules, build_company_worries.py makes the files, and visitor_tools/worries.js answers in
the visitor's browser, so nothing that is typed leaves it.
"""

import functools
import html
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import tool_data as data
import tool_look

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / ".cache" / "company-worries"  # private: see build_company_worries.py
PLAIN = ROOT / "data" / "plain_risks.json"
TITLE = "Company Fears"
ON_COMPANIES = "AI Tools"  # what the Companies part of Risk Monitor names, as its Market part has what the page opens with
LEAD = "The risks that companies must report to the SEC, and what they added this year."
SAVE = None  # fast_site/build.py puts in what saves the files and gives their address. The Streamlit site has none of this
_part = st.components.v2.component("offherd_worries", isolate_styles=False, js=(ROOT / "visitor_tools" / "worries.js").read_text())


def draw_style(c):
    st.html(f"""<style>
.cw a {{color: {c["link"]}; text-decoration: none;}} .cw a:hover {{text-decoration: underline;}} .cw p, .cw h2, .cw h3 {{margin: 0; padding: 0;}}
.cw-ask {{display: flex; gap: .5rem; max-width: 34rem;}}
.cw .cw-alert {{margin: .5rem 0 .7rem; padding: .65rem .9rem; font-weight: 600; background: {c["tint"]}; border-radius: 10px;}}
.cw-ask input {{flex: 1; min-width: 0; height: 3rem; padding: 0 1rem; font: inherit; font-size: var(--text); color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}}
.cw-ask input:focus {{outline: 2px solid {c["accent"]}; outline-offset: -1px;}}
.cw-ask button {{height: 3rem; padding: 0 1.3rem; font: inherit; font-weight: 600; color: {c["on_accent"]}; background: {c["accent"]}; border: 0; border-radius: 12px; cursor: pointer;}}
.cw-find {{position: relative; max-width: 34rem;}} .cw h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3; text-wrap: balance;}} .cw h3 {{font-size: var(--text); font-weight: 600;}} .cw [hidden] {{display: none !important;}}
.cw-sug {{position: absolute; z-index: 5; top: 3.3rem; left: 0; right: 0; padding: .3rem; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .cw-sug button {{display: flex; align-items: center; gap: .6rem; width: 100%; min-height: 2.75rem; padding: 0 .6rem; font: inherit; font-size: var(--text); text-align: left; color: inherit; background: none; border: 0; border-radius: 8px; cursor: pointer;}} .cw-sug button:hover {{background: {c["tint"]};}} .cw-sug b {{font-weight: 500;}} .cw-sug small {{margin-left: auto; color: {c["muted"]}; font-size: var(--small);}}
.cw .logo {{flex: none; width: 1.5rem; height: 1.5rem; margin: 0;}}
.cw-kinds button, .cw-tags button {{flex: none; min-height: 2.1rem; padding: .3rem .85rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}}
.cw-kinds {{display: flex; gap: .4rem; margin: 1.2rem 0 .3rem; overflow-x: auto; scrollbar-width: none;}} .cw button[aria-pressed=true] {{color: {c["accent"]}; background: {c["tint"]}; border-color: {c["accent"]};}}
.cw-lead {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem 3rem; margin-top: 1.5rem;}} .cw-lead h2 {{font-size: var(--number); font-weight: 700; line-height: 1.2;}} .cw-out > section + section {{margin-top: 1.6rem; padding-top: 1.4rem; border-top: 1px solid {c["line"]};}}
.cw-who h3 {{display: flex; align-items: center; gap: .6rem;}} .cw-who blockquote {{margin: .5rem 0 .5rem; padding: 0; line-height: 1.55;}} .cw mark {{background: {c["watch_back"]}; color: inherit; padding: 0 .1em; border-radius: 3px;}}
.cw-go {{margin-top: .8rem; min-height: 2.75rem; padding: 0 1.2rem; font: inherit; font-size: var(--text); font-weight: 600; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["accent"]}; border-radius: 10px; cursor: pointer;}}
.cw-mine {{display: grid; grid-template-columns: auto minmax(0, 14rem) minmax(0, 1fr) auto .5rem; gap: 0 .7rem; align-items: center; width: 100%; min-height: 3rem; padding: .35rem 0; font: inherit; font-size: var(--text); text-align: left; color: inherit; background: none; border: 0; border-top: 1px solid {c["line"]}; cursor: pointer;}} .cw-mine b, .cw-mine strong {{font-weight: 600;}} .cw-mine span b {{font-weight: 500;}} .cw-mine .cw-new-ones {{color: {c["ink"]}; line-height: 1.45;}} .cw-mine small {{color: {c["muted"]}; font-size: var(--small); font-variant-numeric: tabular-nums;}} .cw-mine:hover b, .cw-row:hover b {{text-decoration: underline; text-underline-offset: 3px;}} .cw-own .cw-mine:first-of-type {{margin-top: .7rem;}}
.cw-itself {{grid-template-columns: auto minmax(0, 1fr) .5rem; margin-bottom: 1rem; border-bottom: 1px solid {c["line"]};}}
.cw-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 2rem 3rem;}}
.cw-row {{display: grid; grid-template-columns: minmax(0, 1fr) 3.4rem 3.4rem 4rem .5rem; gap: .4rem .8rem; align-items: center; width: 100%; padding: .7rem 0; font: inherit; font-size: var(--text); text-align: left; color: inherit; background: none; border: 0; border-top: 1px solid {c["line"]}; cursor: pointer;}} .cw-row b {{font-weight: 500;}}
.cw-row > span {{text-align: right; font-variant-numeric: tabular-nums; color: {c["muted"]};}} .cw-row > span:last-of-type {{font-weight: 700; color: {c["ink"]};}}
.cw-row:not(.cw-head)::after, .cw-mine::after {{content: ""; width: .45rem; height: .45rem; border: solid {c["muted"]}; border-width: 1.5px 1.5px 0 0; transform: rotate(45deg); justify-self: end;}}
.cw-row.cw-head {{padding: 0 0 .3rem; border: 0; cursor: default;}} .cw-row.cw-head > span {{font-weight: 400; font-size: var(--small); color: {c["muted"]};}}
.cw-added > div {{margin-bottom: 1.1rem;}} .cw-list.cw-added blockquote {{margin-bottom: .3rem;}}
.cw-where b span {{font-weight: 400; color: {c["muted"]};}} .cw-last {{margin: 0 0 .9rem !important; padding-left: .9rem !important; color: {c["muted"]}; line-height: 1.5; max-width: 62em;}} .cw-side {{display: none;}} .cw-last b {{display: inline !important; font-weight: 600; color: {c["ink"]};}}
.cw-list .cw-one summary {{grid-template-columns: minmax(0, 1fr) 1rem; font-weight: 500; line-height: 1.4;}} .cw-row small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400; line-height: 1.35;}} .cw-list .cw-topic summary > span {{display: grid; grid-template-columns: 11rem minmax(0, 1fr); gap: 0 1rem; font-weight: 400;}} .cw-list .cw-topic summary b {{color: {c["ink"]} !important; font-size: var(--text) !important; font-weight: 600 !important; line-height: 1.4;}} .cw-one summary b {{display: block !important; color: {c["muted"]}; font-size: var(--small); font-weight: 500 !important;}} .cw-list .cw-one blockquote {{margin: 0 0 1rem;}} .cw-one .cw-rest {{margin-bottom: 1rem;}}
.cw h4 {{margin: 0 0 .3rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;}}
.cw-top {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.4rem 3rem;}} .cw-where p {{display: grid; grid-template-columns: 11.5rem minmax(0, 1fr) 6.2rem; gap: .8rem; align-items: center; min-height: 1.9rem;}} .cw-where i {{width: var(--w); height: 12px; border-radius: 6px; background: {c["mark"]};}} .cw-where summary {{font-weight: 600; list-style: none; cursor: pointer;}} .cw-where summary::-webkit-details-marker {{display: none;}} .cw-said {{margin: 0 0 .6rem !important;}} .cw-end {{margin-top: 1.2rem;}} .cw .cw-end a.cw-go {{display: inline-flex; align-items: center; color: {c["ink"]};}} .cw-list .cw-plain {{font-size: var(--text); color: {c["ink"]}; white-space: normal;}} .cw-where b {{font-weight: 600; text-align: right; font-variant-numeric: tabular-nums;}} .cw-where small {{color: {c["muted"]}; font-size: var(--small);}}
.cw-name {{display: flex; gap: .7rem; align-items: center;}} .cw-name .logo {{width: 2.4rem; height: 2.4rem;}} .cw-tags {{margin-top: 1.1rem;}} .cw-tags div {{display: flex; flex-wrap: wrap; gap: .4rem; padding-top: .5rem;}} .cw-what {{margin: 1.4rem 0 .8rem !important;}} .cw-rest {{padding: 0; font: inherit; color: {c["link"]}; text-decoration: underline; background: none; border: 0; cursor: pointer;}} .cw-note a {{text-decoration: underline;}}
.cw-change {{display: grid; grid-template-columns: auto minmax(0, 1fr) 3rem; gap: .25rem .7rem; align-items: center; margin-top: .9rem; font-variant-numeric: tabular-nums;}} .cw-change i {{height: 22px; min-width: 3px; border-radius: 5px; background: {c["edge"]};}} .cw-change i:last-of-type {{background: {c["mark"]};}} .cw-change span {{color: {c["muted"]}; font-size: var(--small);}} .cw-change b {{font-weight: 600; text-align: right;}}
.cw-main {{margin-top: .7rem !important; font-size: var(--block-title); line-height: 1.4;}} .cw-since {{margin-top: .4rem !important;}} .cw-since b {{font-weight: 600;}} .cw-then {{color: {c["muted"]}; margin-top: .25rem !important;}}
.cw-list details {{border-top: 1px solid {c["line"]};}} .cw-list summary {{display: grid; grid-template-columns: 15rem minmax(0, 1fr) 4.5rem 3.6rem 1rem; gap: .1rem 1rem; align-items: center; min-height: 3rem; padding: .35rem 0; cursor: pointer; list-style: none;}} .cw-list summary a {{color: {c["muted"]}; font-size: var(--small); text-decoration: underline;}} .cw-list summary::-webkit-details-marker {{display: none;}}
.cw-list summary::after {{content: ""; width: .5rem; height: .5rem; justify-self: center; border: solid {c["muted"]}; border-width: 0 2px 2px 0; transform: rotate(45deg); margin-top: -.25rem;}} .cw-list details[open] summary::after {{transform: rotate(225deg); margin-top: .2rem;}}
.cw-list b {{display: flex; align-items: center; font-weight: 600; line-height: 1.3;}} .cw-list b img {{flex: none;}} .cw-bit {{color: {c["muted"]}; font-size: var(--small); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}} details[open] .cw-bit {{visibility: hidden;}} .cw-worth {{text-align: right; font-variant-numeric: tabular-nums;}} .cw-list small, .cw-calm {{color: {c["muted"]}; font-size: var(--small);}} .cw-list blockquote {{margin: 0 0 .9rem; padding: 0 0 0 .9rem; border-left: 3px solid {c["line"]}; line-height: 1.55; max-width: 62em;}} .cw-list blockquote.cw-new {{border-color: {c["accent"]};}} .cw .cw-list .logo {{margin-right: .6rem;}}
.cw-list blockquote small {{display: block; margin-bottom: .15rem;}} .cw-list .cw-more {{padding: 0 0 1rem;}} .cw-list .cw-more a {{text-decoration: underline;}}
.cw-all {{margin-top: .8rem; min-height: 2.5rem; padding: 0 1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 10px; cursor: pointer;}}
.cw-note {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5; margin-top: 1rem !important; max-width: 60em;}}
.cw-tabs {{display: flex; gap: 1.8rem; margin-bottom: 1.2rem; border-bottom: 1px solid {c["line"]};}} .cw-tabs button {{min-height: 2.75rem; padding: 0 .1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["muted"]}; background: none; border: 0; border-bottom: 2px solid transparent; margin-bottom: -1px; cursor: pointer;}} .cw-tabs [aria-current] {{color: {c["ink"]}; font-weight: 600; border-color: {c["accent"]};}} .cw-tabs button:hover {{color: {c["ink"]};}}
body:has(.cw-deep) .tl-head .page-lead {{display: none;}} .cw-path {{display: flex; gap: .5rem; align-items: center; margin-bottom: .6rem; font-size: var(--text); color: {c["muted"]};}} .cw-path button {{min-height: 2.75rem; padding: 0; font: inherit; font-weight: 500; color: {c["link"]}; text-decoration: underline; text-underline-offset: 3px; background: none; border: 0; cursor: pointer;}} .cw-path i {{font-style: normal;}} .cw-path span {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .cw-find {{margin-bottom: 1.4rem;}} .cw-out > :first-child {{margin-top: 0 !important;}} .cw-more .cw-go {{margin-top: .7rem;}} .cw-list .cw-code {{color: {c["muted"]};}} .cw-large > div:last-child {{margin-top: .8rem;}} .cw-steps {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 1.1rem 0 0; border: 1px solid {c["line"]}; border-radius: 12px;}} .cw-steps > div {{padding: .7rem 1rem;}} .cw-steps > div + div {{border-left: 1px solid {c["line"]};}} .cw-steps b {{display: block; font-size: var(--number); line-height: 1.3;}} .cw-steps small {{color: {c["muted"]}; font-size: var(--small);}} .cw-back p:not(.cw-calm) {{display: grid; grid-template-columns: 11rem minmax(0, 1fr) 4.5rem; gap: .8rem; align-items: center; margin: .45rem 0;}} .cw-back i {{height: .7rem; background: {c["line"]}; border-radius: 4px; overflow: hidden;}} .cw-back u {{display: block; height: 100%; background: {c["mark"]};}} .cw-back b {{text-align: right;}} .cw-day-row {{grid-template-columns: minmax(0, 22rem) minmax(0, 1fr) auto .5rem;}} .cw-out > h3 {{margin-top: 1.6rem;}} .cw-path button, .cw-tabs button {{white-space: nowrap;}} .cw-scare td, .cw-scare th:not(:first-child) {{text-align: right;}} .cw-scare td.cw-up {{color: {c["up"]} !important;}} .cw-scare td.cw-down {{color: #cf2b2b !important;}} .cw-feared {{border-top: 1px solid {c["line"]};}} .cw-feared summary {{display: flex; justify-content: space-between; gap: 1rem; align-items: center; min-height: 2.9rem; padding: .5rem 0; cursor: pointer;}} .cw-feared summary b {{display: flex; gap: .6rem; align-items: center;}} .cw-feared summary small {{color: {c["muted"]};}} .cw-feared blockquote {{margin: .2rem 0 .6rem;}} .cw .cw-hook {{display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: .2rem 1.5rem; width: 100%; margin: 0 0 1.6rem; padding: 0 0 1.3rem; text-align: left; font: inherit; color: {c["ink"]}; background: none; border: 0; border-bottom: 1px solid {c["line"]}; border-radius: 0; cursor: pointer;}} .cw-hook b {{font-size: 1.35rem; line-height: 1.3; font-weight: 700; letter-spacing: -.01em;}} .cw-hook span {{text-decoration: underline; text-underline-offset: 3px;}} .cw .cw-whose {{margin: 0 0 1.1rem;}} .cw-feared summary {{list-style: none;}} .cw-feared summary::-webkit-details-marker {{display: none;}} .cw-feared summary b {{margin-right: auto;}} .cw-feared summary::after {{content: ""; flex: none; width: .5rem; height: .5rem; margin-right: .3rem; border: solid {c["muted"]}; border-width: 0 2px 2px 0; transform: rotate(45deg);}} .cw-feared[open] summary::after {{transform: rotate(225deg);}} .cw-feared a {{display: inline-block; margin-bottom: .9rem;}}
.cw-days {{margin-top: 1.6rem;}} .cw .cw-days > .cw-note {{margin: .2rem 0 .7rem;}} .cw-table th[scope=row] span {{overflow-wrap: anywhere; hyphens: auto;}}
@media (max-width: 900px) {{
  .cw-side {{display: flex; gap: .4rem;}} .cw-side button {{min-height: 2.75rem; padding: 0 1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px;}} .cw-two[data-side="0"] > :nth-child(3), .cw-two[data-side="1"] > :nth-child(2) {{display: none;}} .cw-two {{gap: 1rem;}}
  .cw-two, .cw-lead, .cw-top {{grid-template-columns: minmax(0, 1fr);}} .cw-lead {{margin-top: 1.2rem;}} .cw-kinds button, .cw-tags button {{min-height: 2.75rem;}} .cw-tabs button {{flex: 1 1 auto;}} .cw-tabs {{gap: .5rem;}} .cw-kinds button {{padding: .3rem .75rem;}}
  .cw-row > b + span {{display: none;}} .cw-row {{grid-template-columns: minmax(0, 1fr) 2.8rem 3.2rem .5rem; gap: .4rem .65rem; min-height: 3rem;}} .cw-list .cw-topic summary > span {{grid-template-columns: minmax(0, 1fr);}} .cw-list .cw-topic summary {{padding: .55rem 0;}} .cw-where summary {{min-height: 2.75rem; display: flex; align-items: center;}} .cw-where summary::before {{content: "▸"; margin-right: .5rem;}} .cw-where[open] summary::before {{content: "▾";}} .cw-kinds [data-kind="3"] {{order: -1;}} .cw-list summary .cw-plain {{display: block;}} .cw-list [open] .cw-plain {{display: none;}} .cw-where p {{grid-template-columns: minmax(0, 1fr) auto; gap: .15rem; margin-top: .8rem !important; min-height: 0;}} .cw-where small {{display: block; margin-top: .6rem;}} .cw-who {{display: none;}} .cw-where i {{grid-column: 1 / -1; grid-row: 2; height: 8px;}} .cw-where b {{white-space: nowrap;}} .cw-two h2 {{display: none;}}
  .cw-scare .cw-me th {{font-size: var(--small);}} .cw-hook b {{font-size: var(--text); line-height: 1.4;}} .cw-feared small {{white-space: nowrap;}}
  .cw-day-row.cw-mine {{grid-template-columns: minmax(0, 1fr) .5rem;}} .cw-day-row.cw-mine > * {{grid-column: 1;}} .cw-day-row.cw-mine::after {{grid-column: 2;}} .cw-steps {{grid-template-columns: 1fr 1fr;}} .cw-steps > div {{padding: .6rem .7rem;}} .cw-steps > div:nth-child(3) {{border-left: 0;}} .cw-steps > div:nth-child(n+3) {{border-top: 1px solid {c["line"]};}} .cw-steps b {{font-size: var(--block-title);}} .cw-tabs {{gap: .2rem !important;}} .cw-tabs button {{padding-left: .1rem; padding-right: .1rem;}} .cw-scare img.logo {{display: none;}} .cw-scare table {{table-layout: fixed; width: 100%;}} .cw .cw-scare th:not(:first-child) {{width: 3.45rem;}} .cw .cw-scare :is(th, td) {{padding-left: .1rem;}} .cw .cw-scare :is(th, td):first-child {{padding-left: 0;}} .cw-scare tbody th span {{white-space: normal; font-size: var(--small);}} .cw-scare td {{font-size: var(--small);}} .cw-back p:not(.cw-calm) {{grid-template-columns: 8.6rem minmax(0, 1fr) 4rem; gap: .6rem;}} .cw-scare td, .cw-scare th {{padding-left: .3rem; padding-right: .3rem;}}
  .cw-mine {{grid-template-columns: auto minmax(0, 1fr) .5rem;}} .cw-mine small {{grid-column: 2; grid-row: 3;}} .cw-mine .cw-new-ones {{font-size: var(--text) !important;}} .cw-mine::after {{grid-column: 3; grid-row: 1;}} .cw-mine span {{grid-column: 2; grid-row: 2; font-size: var(--small);}} .cw-mine span:empty {{display: none;}}
  .cw-list summary {{grid-template-columns: minmax(0, 1fr) auto auto 1rem; gap: .1rem .7rem;}} .cw-bit {{grid-row: 2; grid-column: 1 / 4; margin-left: 2.1rem; white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;}} details[open] .cw-bit {{display: none;}}
}}
.cw-ways {{display: flex; flex-wrap: wrap; gap: .6rem;}} .cw-out .cw-name {{align-items: center;}}
.cw-tiles {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; margin: 1.1rem 0 .4rem; border: 1px solid {c["line"]}; border-radius: 12px;}} .cw-tiles > div {{padding: .8rem 1rem; border-left: 1px solid {c["line"]};}} .cw-tiles > div:first-child {{border-left: 0;}}
.cw-tiles span, .cw-tiles small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}} .cw-tiles b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.3; font-variant-numeric: tabular-nums;}} .cw .cw-up {{color: {c["up"]};}} .cw .cw-down {{color: #cf2b2b;}}
.cw-tools {{display: flex; flex-wrap: wrap; gap: .5rem; margin: .7rem 0 .3rem;}} .cw-tools select, .cw-tools button {{height: 2.5rem; padding: 0 .8rem; font: inherit; font-size: var(--text); color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 10px; cursor: pointer; max-width: 100%;}} .cw-tools button {{margin-left: auto; font-weight: 500;}}
.cw-view {{margin-top: .8rem;}} .cw-view ins, .cw-view del {{border-radius: 3px; padding: 0 .12em;}} .cw-view ins {{background: color-mix(in srgb, {c["up"]} 14%, transparent); color: inherit; text-decoration: none; font-weight: 500;}} .cw-view del {{background: color-mix(in srgb, #cf2b2b 9%, transparent); color: #cf2b2b;}}
.cw-calmer :is(del, .cw-too) {{display: none;}} .cw-chart {{display: block; width: 100%; height: auto; margin-top: .8rem;}} .cw-chart line {{stroke: {c["edge"]};}} .cw-chart path {{fill: none; stroke: {c["ink"]}; stroke-width: 2.2; stroke-linejoin: round;}} .cw-chart path.cw-sp {{stroke: {c["muted"]}; stroke-width: 1.6; stroke-dasharray: 5 4;}} .cw-chart text {{font-size: var(--small); font-weight: 700; fill: {c["ink"]};}} .cw-chart text:is(.cw-sp, .cw-day) {{font-weight: 400; fill: {c["muted"]};}} .cw-key {{display: flex; gap: 1.4rem; font-size: var(--small);}} .cw-key span::before {{content: ""; display: inline-block; width: 1.4rem; margin-right: .45rem; vertical-align: middle; border-top: 2.5px solid {c["ink"]};}} .cw-key .cw-sp::before {{border-top: 2px dashed {c["muted"]};}} .cw .cw-swap {{min-height: 2.25rem; margin-bottom: .8rem; padding: 0 .85rem; font: inherit; font-size: var(--small); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}}
.cw .cw-out-link {{text-decoration: underline; text-underline-offset: 3px;}} .cw-list .cw-topic .cw-bare {{grid-template-columns: minmax(0, 1fr) !important;}} .cw-bare > b:empty {{display: none !important;}} .cw-after details {{border: 0;}} .cw .cw-near, .cw .cw-table .cw-near {{display: none;}} .cw-chart line.cw-grid {{stroke: {c["line"]};}} .cw-main b {{font-weight: 600;}} .cw-after summary {{display: flex; justify-content: space-between; align-items: center; gap: 1rem; min-height: 2.75rem; list-style: none; cursor: pointer;}} .cw-after summary::after {{content: ""; flex: none; width: .5rem; height: .5rem; margin-right: .3rem; border: solid {c["muted"]}; border-width: 0 2px 2px 0; transform: rotate(45deg);}} .cw-after summary::-webkit-details-marker {{display: none;}} .cw-line {{padding: 1rem 0; border-top: 1px solid {c["line"]}; line-height: 1.65; max-width: 62rem;}} .cw-list .cw-line {{padding: 0; max-width: none;}} .cw-list .cw-line > p {{max-width: 62rem; padding: .2rem 0 1.1rem;}} .cw-line[hidden] {{display: none;}} .cw-line small {{display: block; color: {c["muted"]}; font-size: var(--small); margin-bottom: .2rem;}} .cw-view .cw-calm {{margin-bottom: .7rem;}} .cw-topic em {{font-style: normal; color: {c["muted"]};}}
.cw-table {{overflow-x: auto; margin-top: .6rem;}} .cw-table table {{width: 100%; border-collapse: collapse; font-size: var(--text); font-variant-numeric: tabular-nums;}} .cw-table :is(th, td) {{padding: .55rem .6rem; text-align: right; font-weight: 400; border: 0; border-bottom: 1px solid {c["line"]}; white-space: nowrap;}} .cw-table :is(th, td):first-child {{padding-left: 0; text-align: left;}} .cw-table :is(th, td):last-child {{padding-right: 0; color: {c["muted"]};}}
.cw-table thead :is(th, button) {{font: inherit; font-size: var(--small); color: {c["muted"]}; background: none; border: 0;}} .cw-table thead th {{border-bottom: 1px solid {c["edge"]};}} .cw-table thead button {{padding: .4rem 0; cursor: pointer;}} .cw .cw-table thead button[aria-pressed=true] {{color: {c["ink"]}; background: none; font-weight: 700; text-decoration: underline; text-underline-offset: 4px;}}
.cw-table tbody tr {{cursor: pointer;}} .cw-table tbody button {{display: flex; align-items: center; gap: .7rem; padding: 0; font: inherit; font-weight: 600; text-align: left; color: {c["ink"]}; background: none; border: 0; cursor: pointer;}} .cw-table tbody small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}} .cw-table tr:hover button span {{text-decoration: underline; text-underline-offset: 3px;}} .cw-me :is(th, td) {{background: {c["tint"]};}}
.cw-when {{margin-top: 1.6rem;}} .cw-when > div {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: .6rem; margin-top: .9rem;}} .cw-when span {{display: grid; grid-template-rows: auto 7rem auto; text-align: center; align-items: end; justify-items: center; font-variant-numeric: tabular-nums;}} .cw-when span b {{font-size: var(--small); font-weight: 600;}} .cw-when i {{display: block; width: 100%; max-width: 3.4rem; background: {c["mark"]}; border-radius: 4px 4px 0 0;}} .cw-when > div > span {{grid-template-columns: minmax(0, 1fr); min-width: 0;}} .cw-when small span {{display: inline;}} .cw-when small {{color: {c["muted"]}; font-size: var(--small);}}
.cw-years {{display: flex; gap: .8rem; margin-top: .7rem; max-width: 34rem;}} .cw-years > span {{flex: 1; display: grid; grid-template-rows: auto 6.5rem auto; align-items: end; justify-items: center; font-variant-numeric: tabular-nums;}} .cw-years b {{font-size: var(--text); font-weight: 600;}} .cw-years i {{display: block; width: 100%; background: {c["edge"]}; border-radius: 4px 4px 0 0;}} .cw-years > span:last-child i {{background: {c["mark"]};}} .cw-years small {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}} .cw .cw-of-all {{margin-top: 1rem;}}
.cw-lasting {{margin: 1.2rem 0 2rem;}} .cw .cw-most {{margin-top: 1.2rem;}} :is(.cw-lasting h2, .cw .cw-most) {{font-size: var(--number); font-weight: 700; line-height: 1.2; max-width: 26em;}} .cw-first {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem 3rem; align-items: start;}} .cw-first:not(:has(.cw-who)) {{grid-template-columns: minmax(0, 1fr);}} .cw-first .cw-hook {{border: 0;}} .cw-hook .cw-change {{grid-column: 1 / -1; width: 100%; max-width: 34rem; margin-top: .6rem;}} .cw-hook .cw-change span {{text-decoration: none;}}
.cw-lasting .cw-row {{grid-template-columns: 14rem minmax(0, 1fr) 3.4rem 3.4rem .5rem;}} .cw-lasting .cw-head > b + span {{text-align: left;}} .cw-lasting .cw-row > i {{max-width: 30rem; height: 2.6rem;}} .cw .cw-spans {{margin: 1.1rem 0 0;}} .cw .cw-spans + div .cw-two {{margin-top: 1.2rem; border-top: 0; padding-top: 0;}} .cw-spans + div > .cw-lasting {{margin-bottom: 1rem;}} .cw-lasting .cw-row {{padding: .5rem 0;}} .cw-few {{display: flex; gap: 3px; align-items: flex-end; height: 1.7rem;}} .cw-few u {{flex: 1; background: {c["edge"]}; border-radius: 2px 2px 0 0;}} .cw-few u:last-child {{background: {c["mark"]};}} .cw-from {{display: grid; grid-template-columns: 9rem minmax(0, 1fr); gap: .4rem 1rem; align-items: start; padding: .7rem 0; border-top: 1px solid {c["line"]};}} .cw-view .cw-from > b {{font-weight: 600; padding-top: .45rem; text-align: left; justify-self: start; color: {c["ink"]};}} .cw-from .cw-tags {{margin: 0;}} .cw .cw-fresh {{font-weight: 600; color: {c["ink"]};}}
@media (max-width: 900px) {{.cw-first {{grid-template-columns: minmax(0, 1fr);}} .cw-lasting .cw-row {{grid-template-columns: minmax(0, 1fr) 5rem 2.6rem 2.8rem .5rem;}} .cw-lasting .cw-row.cw-head > b + span {{display: block; visibility: hidden;}} .cw-from {{grid-template-columns: minmax(0, 1fr);}} .cw-years {{gap: .5rem;}}}}
.cw-after {{margin-top: 1.6rem;}}
.cw-after details > p:not(.cw-calm, .cw-note) {{display: grid; grid-template-columns: 6rem minmax(0, 1fr) 2rem 7rem; gap: .8rem; align-items: center; padding: .28rem 0; font-size: var(--text);}} .cw-after .cw-calm {{margin-bottom: .7rem;}} .cw-after i {{height: 1rem; width: var(--w); background: {c["mark"]}; border-radius: 4px;}} .cw-after small {{color: {c["muted"]}; font-size: var(--small);}}
@media (max-width: 900px) {{.cw-tiles {{grid-template-columns: 1fr 1fr;}} .cw-tiles > div:nth-child(odd) {{border-left: 0;}} .cw-tiles > div:nth-child(-n+2) {{display: none;}} .cw-tiles:not(:has(> :nth-child(4))) > div {{display: block;}} .cw-table :is(.cw-c0, .cw-c1, .cw-c2, .cw-c4, .cw-c9) {{display: none;}} .cw-table + * + details > summary, .cw-table + details > summary {{min-height: 2.75rem; display: flex; align-items: center; text-decoration: underline; cursor: pointer;}} .cw-wide {{display: none;}} .cw-when b.cw-wide {{display: block; visibility: hidden; width: 0;}} .cw-when small span.cw-wide {{display: none;}} .cw .cw-near {{display: inline;}} .cw .cw-table .cw-near {{display: block; font-size: var(--small); color: {c["muted"]}; white-space: nowrap;}} .cw .cw-swap {{min-height: 2.75rem;}} .cw-table table {{table-layout: fixed;}} .cw-table :is(th, td) {{padding: .6rem 0 .6rem .3rem;}} .cw-table th:not(:first-child) {{width: 4.1rem;}} .cw-table th.cw-c8 {{width: 2.2rem;}} .cw-table th.cw-c3 {{width: 5.3rem;}} .cw-table td.cw-c3 .cw-near {{overflow: visible;}} .cw-table th.cw-c2:not(:first-child) {{width: 4.1rem;}} .cw-table tbody small {{overflow: hidden; text-overflow: ellipsis;}} .cw-table tbody button span {{min-width: 0;}} .cw-table th:first-child {{white-space: normal;}} .cw-tools select {{flex: 1 1 9rem; min-width: 0; height: 2.75rem;}} .cw-tools button {{height: 2.75rem; flex: 1 1 auto;}} .cw-when > div {{gap: .25rem;}}   .cw-company-parts {{flex-wrap: wrap;}} .cw-ways {{gap: 0 .5rem;}} .cw-ways .cw-go {{padding: 0 .85rem;}} .cw-after details > p:not(.cw-calm, .cw-note) {{grid-template-columns: 5rem minmax(0, 1fr) 1.6rem;}} .cw-after p:not(.cw-note, .cw-calm) small {{display: none;}} .cw-kinds button {{white-space: nowrap;}}}}
</style>""")


def _saved(name):
    path = FOLDER / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


# ---------------------------------------------------------------- the ways to the page, from Risk Monitor and from a company's stock page

def draw_link(kind, c):
    """One finding on Risk Monitor. kind is "lead" for what the page opens with, or "spread" for ON_COMPANIES."""
    saved = _saved("topics")
    if not saved or "lead" not in saved:
        return
    label, word, now, before, *_ = saved["lead"][0] if kind == "lead" else next(row for row in saved["spread"] if row[0] == ON_COMPANIES)
    with blocks.block("fears", f"{now:,} Companies Now Mention {label} in Their Risks", f"A year before it was {before:,}, of {saved['companies']:,} US companies. They tell the SEC once a year what could go wrong."):
        address = f"/company-worries?word={quote(word)}"
        st.html(f"""<style>{_button(c)}</style><a class="cf-go" href="{address}" target="_self">See Who Mentions {html.escape(label)}</a><p class="cf-note">A mention isn't always a threat. From yearly reports up to {_day(saved["until"])}.</p>""")


@functools.cache
def _companies():
    return {row[0]: row for row in _saved("companies") or []}


@functools.cache
def _written():
    return json.loads(PLAIN.read_text())


def of(ticker):
    """What a company added to its risks, for its stock page: None without the file, as in a visitor's browser, and for one of whose
    new paragraphs there is nothing to say."""
    row = _companies().get(ticker)
    return row if row and row[8] and (row[9] or row[10]) else None


def headline(name, row):
    if row[10]:
        return row[10][0]
    subjects = [subject if subject.isupper() else subject.lower() for subject in row[9]]
    return f"{name} added {'one new paragraph' if row[8] == 1 else f'{row[8]} new paragraphs'} to its list of risks{', with more about ' + ', '.join(subjects) if subjects else ''}."


def draw_on_stock(ticker, name, c):
    """The block's content under its headline. of(ticker) says if there is any."""
    row, typical = of(ticker), (_saved("topics") or {}).get("typical")
    written = _written().get(ticker, {}) if row[10] else {}
    lines = "".join(f"<li><b>{html.escape(topic)}</b><span>{html.escape(line)}</span></li>" for _, line, topic in written.get("lines", [])[:3])
    since = f'<p class="cf-since">Since then: {html.escape(row[10][1])}</p>' if row[10] and row[10][1] else ""
    many = f"It added {row[8]} {'paragraph' if row[8] == 1 else 'paragraphs'}. " if row[10] else ""
    st.html(f"""<style>{_button(c)}
.cf-lines {{list-style: none; margin: 0 0 1rem !important; padding: 0 !important; color: {c["ink"]}; font-size: var(--text);}} .cf-lines li {{display: grid; grid-template-columns: 11rem minmax(0, 1fr); gap: 0 1rem; margin: 0; padding: .7rem 0; border-top: 1px solid {c["line"]}; line-height: 1.45;}}
.cf-lines b {{font-weight: 600;}} .cf-since {{margin: 0 0 1rem; color: {c["ink"]}; font-size: var(--text);}} @media (max-width: 700px) {{.cf-lines li {{grid-template-columns: minmax(0, 1fr);}}}}
.cf-say {{margin: 0 0 .8rem; color: {c["ink"]}; font-size: var(--text);}}
</style><p class="cf-say">{html.escape(headline(name, row))}</p>{since}{f'<ul class="cf-lines">{lines}</ul>' if lines else ""}<a class="cf-go" href="/company-worries?company={quote(ticker)}" target="_self">See What It Added</a>
<p class="cf-note">{many}{f"A typical company adds {typical}. " if typical else ""}Report of {_day(row[3])}, compared with {_day(row[5])}. It says what could go wrong, not what will.{" The short lines are ours, written with the help of AI." if row[10] else ""}</p>""")


def _day(day):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}"


def _button(c):
    return f""".cf-go {{display: inline-flex; align-items: center; min-height: 2.75rem; padding: 0 1.1rem; border: 1px solid {c["ink"]}; border-radius: 10px; color: {c["ink"]} !important; font-size: var(--text); font-weight: 600; text-decoration: none !important;}}
.cf-note {{margin: .7rem 0 0; color: {c["muted"]}; font-size: var(--small); line-height: 1.45;}}"""


def draw_page(c):
    if SAVE is None or not (FOLDER / "topics.json").exists():
        data.page_title(TITLE, LEAD)
        st.info("This page is only on bullarrow.com.")
        return
    saved = json.loads((FOLDER / "topics.json").read_text())
    if "lead" not in saved:  # made before December 31, 2026. company-worries.yml has to run once
        data.page_title(TITLE, LEAD)
        st.info("This page is being renewed. Please come back later today.")
        return
    draw_style(c)
    tool_look.draw_styles(c)
    tool_look.head(TITLE, LEAD, grows="fears")
    with blocks.block("worries"):
        _part(key="worries", data={"folder": SAVE(), **saved})
    with blocks.block("worries_rules"):
        st.html(f'<details class="cw-how"><summary>How This Works</summary><ul><li>We read the part called Risk Factors in the yearly reports (10-K) that {saved["companies"]:,} companies on this site sent to the SEC in 2026, and in the reports of the year before.</li>'
                "<li>The search finds the word itself. A company that writes about the same thing in other words isn't found. A plural counts as the same word.</li>"
                "<li>A paragraph counts as new when under a quarter of its runs of three words were in the report before, and as rewritten when under half were. Beside a new mention we show the sentence of the year before that shares the most words with it, if at least three in ten are the same.</li>"
                "<li>The subject of a new paragraph, such as debt or competition, comes from the words that it uses most. A computer does this by fixed rules, so some are wrong. Without a clear subject it gets none.</li>"
                "<li>For about 500 of the largest companies we wrote short lines in plain words, with the help of AI. They leave out details, so the company's own words stand under each. They say what the report said on its date. Where we know that something has changed, it stands under Since Then. A line goes away when the company sends a new report.</li>"
                "<li>Text changed is the share of this year's words that stand in new or rewritten paragraphs. A paragraph counts as removed when nothing in the new report comes near it.</li>"
                "<li>Shares since the report run from the first close after the day it was sent. For the test by number of new paragraphs we counted the half year after each report against the S&P 500, without dividends. It covers one year and leaves out companies that have disappeared, so it can't show what always happens.</li>"
                "<li>A downloaded list has at most 100 companies, in the order that you chose.</li>"
                "<li>Writing about a risk doesn't mean that it happened. Lawyers often add risks to protect a company from being sued, and often use the same words as others. Some also write about their own products there.</li>"
                "<li>Left out: companies without such a part, and those whose two reports differ so much in length that we may have missed some of it. Foreign companies send other reports.</li></ul></details>")
