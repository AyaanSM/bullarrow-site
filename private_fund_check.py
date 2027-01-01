"""Can owners of a fund that isn't on the stock market get their money out, what did it become and what does it cost?

data/private_fund_checks.json holds the figures of each fund, read by hand from its reports to the SEC (docs/private-fund-check.md).
visitor_tools/private_fund_check.js draws them on the fund's page of Private Loans, with the visitor's own amount.
"""

import json

import streamlit as st

import tool_data as data

FILE = data.DATA_DIR / "private_fund_checks.json"
CODE = (data.DATA_DIR.parent / "visitor_tools" / "private_fund_check.js").read_text()


def checks():
    return json.loads(FILE.read_text())


def draw_style(c):
    stripes = f"repeating-linear-gradient(135deg, {c['mark']} 0 5px, {c['herd']} 5px 10px)"
    st.html(f"""<style>
.pl .pf-tabs {{display: flex; gap: 1.6rem; margin-top: .9rem; border-bottom: 1px solid {c["line"]};}} .pl .pf-tabs button {{min-height: 2.75rem; padding: 0; font: inherit; font-weight: 500; color: {c["muted"]}; background: none; border: 0; border-bottom: 2px solid transparent; margin-bottom: -1px; cursor: pointer;}} .pl .pf-tabs button[aria-pressed=true] {{color: {c["ink"]}; font-weight: 600; border-color: {c["accent"]};}}
.pl-fund .pf-tabs + div > .pl-say, .pf-loans > .pl-say {{margin-top: 1rem !important;}}
.pf-ask {{display: flex; flex-wrap: wrap; align-items: flex-end; gap: 1rem 2rem; margin-top: 1.1rem;}} .pf-ask label {{display: grid; gap: .3rem; font-weight: 600;}} .pf-ask label span {{display: flex; align-items: center; height: 3rem; padding: 0 1rem; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px; font-size: var(--block-title);}} .pf-ask label span:focus-within {{outline: 2px solid {c["accent"]}; outline-offset: -1px;}} .pf-ask input {{width: 9rem; padding: 0 0 0 .2rem; font: inherit; color: inherit; background: none; border: 0; outline: 0; font-variant-numeric: tabular-nums;}}
.pf-ask small {{margin-bottom: .3rem; font-size: var(--text); color: {c["ink"]};}} .pf-ask small b {{margin-right: .4rem;}} .pf-ask button {{min-height: 3rem; padding: 0 1.1rem; margin-right: .4rem; font: inherit; font-weight: 500; color: inherit; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}} .pf-ask button[aria-pressed=true] {{background: {c["tint"]}; border-color: {c["accent"]};}}
.pl h2 + .pf-answer {{color: {c["ink"]}; font-weight: 600; margin-top: .25rem;}} .pf-q {{color: {c["muted"]}; margin-bottom: .7rem !important;}} .pf-say {{margin-top: .9rem !important;}} .pf-out {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.4rem 3rem; margin: 1rem 0;}}
.pf-stack {{display: flex; gap: 3px; height: 3rem;}} .pf-stack i {{display: flex; align-items: center; justify-content: center; min-width: 0; overflow: hidden; font-style: normal; font-size: var(--small); font-weight: 600; color: {c["surface"]}; border-radius: 5px; background: {c["mark"]};}} .pf-stack i:nth-child(2) {{background: {c["herd"]}; color: #111;}} .pf-stack i.est {{background: {stripes};}} .pf-stack i.left {{background: {c["bars"]}; color: {c["ink"]};}} .pf-stack .est span {{padding: 0 .35rem; border-radius: 4px; color: {c["ink"]}; background: {c["surface"]};}}
.pf-stack .banks, .pf-key .banks {{background: {c["herd"]};}} .pf-stack .manager, .pf-key .manager {{background: {c["mark"]};}} .pf-stack.pf-thin i.you, .pf-key .you {{background: {c["up"]};}} .pf-key .left {{background: {c["bars"]};}} .pf-stack.pf-thin {{height: 1.4rem;}} .pf-went {{margin: .9rem 0 .5rem !important;}} .pf-key {{display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; margin-top: .6rem;}} .pf-key i {{display: inline-block; width: .8rem; height: .8rem; margin-right: .4rem; border-radius: 3px;}}
.pf-rows {{margin-top: .8rem;}} .pf-rows > div {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1rem; padding: .6rem 0; border-top: 1px solid {c["line"]};}} .pf-rows b {{text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap;}} .pf-sum {{font-weight: 600;}}
.pl .pf-round {{display: grid; grid-template-columns: 4.8rem minmax(0, 1fr) 3rem; gap: .8rem; align-items: center; min-height: 2.3rem; color: inherit; text-decoration: none;}} .pf-round .go {{text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: 3px;}} .pf-round:hover .go {{text-decoration-color: currentColor;}} .pf-round i {{height: 1.3rem; border-radius: 5px; overflow: hidden; background: {c["bars"]};}} .pf-round u {{display: block; height: 100%; background: {c["mark"]};}} .pf-round u.est {{background: {stripes};}} .pf-round b {{text-align: right;}}
.pf-pair > .pl-b {{display: flex; flex-direction: column;}} .pf-pair .pf-say {{margin-top: auto !important; padding-top: .8rem !important;}} .pf-chart {{position: relative; margin-top: 1rem;}} .pf-chart > span {{position: absolute; color: {c["muted"]}; font-size: var(--small);}} .pf-top {{left: 0; top: -.2rem;}} .pf-low {{right: 0; bottom: 1.6rem;}} .pf-line {{display: block; width: 100%; height: 9.5rem; overflow: visible;}} .pf-line path {{fill: none; stroke-width: 3; vector-effect: non-scaling-stroke; stroke-linejoin: round;}} .pf-line .fund {{stroke: {c["ink"]};}} .pf-line .cash {{stroke: {c["herd"]}; stroke-dasharray: 7 5;}} .pf-line .base {{stroke: {c["line"]}; stroke-width: 1;}} .pf-days {{display: flex; justify-content: space-between; color: {c["muted"]}; font-size: var(--small);}}
.pf-rows .k {{display: inline-block; width: 1.1rem; height: 0; margin-right: .5rem; vertical-align: .25rem; border-top: 3px solid {c["ink"]};}} .pf-rows .k.cash {{border-top: 3px dashed {c["herd"]};}}
.pl .pf-card {{display: block; color: inherit; text-decoration: none;}} .pf-card b, .pf-card span {{display: block;}} .pf-card b {{font-size: var(--block-title);}} .pf-card span {{color: {c["muted"]}; margin-top: .15rem;}} .pf-card:hover b {{text-decoration: underline; text-underline-offset: 3px;}}
@media (max-width: 900px) {{.pf-out {{grid-template-columns: minmax(0, 1fr);}} .pf-ask {{gap: .8rem;}} .pf-ask label, .pf-ask label span {{width: 100%; box-sizing: border-box;}} .pf-ask input {{flex: 1; min-width: 0;}} .pf-line {{height: 9rem;}}}}
</style>""")
