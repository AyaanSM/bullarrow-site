"""The risks of a visitor's own stocks on the Portfolio: a line on top, a few words under each name, and one table in the Risk view.

Only the places for them are drawn here. visitor_tools/own_risks.js asks the server for the visitor's own stocks (fast_site/own_risks.js), which has
what is said of each of them. Where there is no such server, IS_ON is False and the page keeps its older list.
"""

import html
import json

import streamlit as st

import blocks
import countries
import country_choice
import own_warnings_view
import visitor_tools

IS_ON = False  # fast_site/build.py turns it on where the server can answer


def is_on():
    return IS_ON and country_choice.current() is countries.US


def draw_style(c, down):
    bar = own_warnings_view.AMBER["light" if c["surface"] == "#ffffff" else "dark"][0]
    st.html(f"""<style>
.st-key-block_risk_line:not(:has(.mr-line.on)) {{display: none;}}
.st-key-block_risk_line:has(.mr-line.r) {{border-left: 4px solid {down};}} .st-key-block_risk_line:has(.mr-line.a) {{border-left: 4px solid {bar};}} .st-key-block_risk_line:has(.mr-line.on) {{padding-block: .7rem;}}
.st-key-risk_line_kept {{position: absolute; width: 0; height: 0; overflow: hidden;}}
.mr-line {{display: none; justify-content: space-between; align-items: center; gap: .4rem 1.6rem; font-size: var(--text); line-height: 1.45;}} .mr-line.on {{display: flex;}} .mr-line b {{display: block; font-weight: 600;}} .mr-line small {{font-size: var(--table); color: {c["muted"]};}}
.mr-line button, .mr-open a, .mr-none button {{font: inherit; font-weight: 600; color: {c["ink"]}; background: none; border: 0; padding: .6rem 0; cursor: pointer; white-space: nowrap; text-decoration: underline; text-underline-offset: .2em; text-decoration-color: {c["edge"]};}}
.mr-say {{display: block; position: relative; z-index: 1; font: inherit; font-size: var(--small); line-height: 1.35; color: {c["muted"]}; background: none; border: 0; margin: 0; padding: .2rem 0 .3rem; text-align: left; white-space: normal; cursor: pointer; max-width: 15rem;}} .mr-say:hover {{color: {c["ink"]}; text-decoration: underline; text-underline-offset: .2em;}}
.mr-dot {{display: inline-block; width: .5rem; height: .5rem; border-radius: 50%; margin-right: .35rem; background: {c["muted"]};}} .mr-dot.r {{background: {down};}} .mr-dot.a {{background: {bar};}} .mr-dot.u {{background: none; box-shadow: inset 0 0 0 1.5px {c["muted"]};}}
:is(.mr-say, .mr-line button, .mr-table button, .mr-open a):focus-visible {{outline: 2px solid currentColor; outline-offset: 2px;}}
.mr-open {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .4rem 1.8rem; padding: .7rem .6rem .8rem; white-space: normal; text-align: left; font-size: var(--table); line-height: 1.5; color: {c["ink"]};}}
.mr-open h4 {{margin: 0 0 .2rem; padding: 0; font-size: var(--table); font-weight: 600; line-height: 1.5;}} .mr-open h4.watch {{color: {down};}} .mr-open h4.good {{color: {c["up"]};}} .mr-open p {{margin: 0 0 .35rem !important; font-size: var(--table);}} .mr-open p.q {{color: {c["muted"]};}} .mr-open a {{display: inline-block; padding: .3rem 0; margin-right: 1.1rem; font-size: var(--table);}} .mr-open p a {{display: inline; padding: 0; margin: 0;}}
.mr-bar {{height: .5rem; border-radius: 3px; overflow: hidden; margin: .4rem 0; background: {c["line"]};}} .mr-bar i {{display: block; height: 100%; background: {c["muted"]};}}
tr.mr-row > td {{background: color-mix(in srgb, {c["ink"]} 4%, {c["surface"]}) !important; max-width: none !important; position: static !important;}}
.mr-title {{margin: 1.5rem 0 0 !important; font-size: var(--block-title); font-weight: 600;}}
.mr-table table {{width: 100%; border-collapse: collapse; table-layout: fixed; font-size: var(--table); line-height: 1.4; font-variant-numeric: tabular-nums;}} .mr-table th {{text-align: left; vertical-align: bottom; font-weight: 500; color: {c["muted"]}; padding: .6rem .8rem .5rem 0; border-bottom: 1px solid {c["ink"]};}} .mr-table td {{vertical-align: top; padding: .65rem .8rem .65rem 0; border-bottom: 1px solid {c["line"]};}}
.mr-table th:first-child {{width: 19%;}} .mr-table th:nth-child(3) {{width: 26%;}} .mr-table td b {{display: block; font-weight: 600;}} .mr-table td small {{display: block; font-size: var(--small); color: {c["muted"]};}} .mr-table :is(.n, .u) > b {{font-weight: 400;}} .mr-table .u > b {{color: {c["muted"]};}} .mr-table .r > b {{color: {down};}}
.mr-table td button {{font: inherit; text-align: left; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; width: 100%;}} .mr-table td button b::after {{content: " \\2304"; color: {c["muted"]};}} .mr-table td button[aria-expanded=true] b::after {{content: " \\2303";}} .mr-table tr.is-open > td {{background: color-mix(in srgb, {c["ink"]} 4%, {c["surface"]}); border-bottom-color: transparent;}} .mr-table tr:is(.is-open, .mr-row) > td:first-child {{padding-left: .6rem;}}
.mr-note {{margin: .8rem 0 0 !important; font-size: var(--small); line-height: 1.5; color: {c["muted"]};}} .mr-none {{color: {c["muted"]}; padding: .6rem 0;}}
@media (max-width: 640px) {{
.mr-line {{flex-direction: column; align-items: flex-start; gap: 0;}} .mr-line button {{min-height: 44px;}} .mr-say {{font-size: var(--small); width: calc(100vw - 5rem); max-width: none; margin-right: calc(5rem - 100vw); padding-block: .3rem .5rem;}} [data-table="portfolio_table"] table.two tr:has(.mr-say) > td {{vertical-align: top;}} [data-table="portfolio_table"] table.two tr:has(.mr-say) > td:first-child {{overflow: visible;}} [data-table="portfolio_table"] table.two:has(.mr-say) :is(th, td) {{border-inline: 0 !important;}}
.mr-open {{grid-template-columns: minmax(0, 1fr); gap: .8rem; padding: .7rem .8rem;}} tr.mr-row > td > .mr-open {{position: sticky; left: 0; width: calc(100vw - 3.6rem); box-sizing: border-box;}} .mr-open a {{padding: .7rem 0;}} .mr-open p a {{padding: 0; position: relative;}} .mr-open p a::after {{content: ""; position: absolute; inset: -.7rem -.4rem;}}
.mr-table :is(table, tbody, tr, td) {{display: block; width: auto;}} .mr-table thead {{display: none;}} .mr-table tr {{border-bottom: 1px solid {c["line"]}; padding: .6rem 0;}} .mr-table td {{border: 0; padding: .3rem 0;}} .mr-table td[data-is] {{display: grid; grid-template-columns: 7.2rem minmax(0, 1fr); column-gap: .6rem;}} .mr-table td[data-is]::before {{content: attr(data-is); color: {c["muted"]}; font-size: var(--small); grid-row: 1 / 4;}} .mr-table td[data-is] > * {{grid-column: 2;}}
.mr-table td button {{min-height: 44px;}} .mr-table tr.is-open {{border-bottom: 0;}} .mr-table tr:is(.is-open, .mr-row) > td, .mr-table tr:is(.is-open, .mr-row) > td:first-child {{padding-inline: .6rem;}} .mr-table tr.mr-row {{padding-top: 0;}} .mr-table tr.mr-row > td > .mr-open {{position: static; width: auto; padding: .2rem 0 .6rem;}}
}}
</style>""")


def _own(lots_of, names, say):
    """[[ticker, name, value, share of the money]] of what has a listing."""
    whole = float(lots_of["value"].sum()) or 1
    return [[ticker, say(names.get(ticker, ""), ticker), round(float(value)), round(float(value) / whole, 4)] for ticker, value in lots_of["value"].dropna().sort_values(ascending=False).items()]


def draw_line(table, names, custom, say, c, down, example=False, shown=True):
    """The line on top, and what the browser needs to ask for. Comes before the views, as all of them use it."""
    if table.empty:
        return
    about = {"own": [row for row in _own(table, names, say) if row[0] not in custom], "count": len(table), "example": example}
    draw_style(c, down)
    with blocks.block("risk_line") if shown else st.container(key="risk_line_kept"):
        st.html(f'<div class="mr-line" aria-live="polite" data-own="{html.escape(json.dumps(about, separators=(",", ":"), ensure_ascii=False), quote=True)}"></div>')
    visitor_tools.draw_own_risks_script()


def table_html():
    """The place of the table in the Risk view."""
    return '<div class="mr-table"></div>'
