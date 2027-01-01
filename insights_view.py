"""The front page of Insights: one finding from each page of our own research, grouped by the question that it answers. insights.py finds them."""

import html

import streamlit as st

import blocks
import insights
import logos
import tool_look

TITLE = "Insights"
LEAD = "What our own research found, and what it means. Press one to see all of it."


def draw_style(c):
    st.html(f"""<style>
.is {{color: {c["ink"]};}} .is :is(h2, h3, p) {{margin: 0; padding: 0;}}
.is-group {{margin: 1.9rem 0 .8rem !important; font-size: var(--block-title); font-weight: 600; line-height: 1.3;}}
.is-cards {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 1rem;}}
.is-card {{display: flex; flex-direction: column; box-sizing: border-box; min-width: 0; padding: 1.25rem; border: 1px solid {c["line"]}; border-radius: 16px; background: {c["surface"]}; color: {c["ink"]} !important; text-decoration: none !important;}}
.is-card:hover {{border-color: {c["accent"]};}} .is-card:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.is-from {{display: flex; align-items: center; gap: .45rem; min-height: 1.6rem; font-size: var(--small); font-weight: 600; color: {c["muted"]};}} .is-from::after {{content: ""; width: .42rem; height: .42rem; margin-left: auto; border: solid {c["muted"]}; border-width: 1.5px 1.5px 0 0; transform: rotate(45deg);}}
.is-from .icon {{font: 400 1.15rem/1 "Material Symbols Rounded"; font-feature-settings: "liga"; color: {c["ink"]};}} .is-from .logo {{width: 1.5rem; height: 1.5rem; margin: 0;}}
.is-card h3 {{margin: .55rem 0 .35rem; font-size: var(--block-title); font-weight: 700; line-height: 1.3; letter-spacing: -.01em; text-wrap: balance;}}
.is-card p {{font-size: var(--text); line-height: 1.5; color: {c["muted"]};}}
.is-show {{margin-top: auto; padding-top: 1rem;}} .is-show small {{display: block; margin-bottom: .7rem; color: {c["muted"]}; font-size: var(--small); line-height: 1.4;}}
.is-bars {{display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: .45rem .7rem; align-items: center; font-size: var(--small); font-variant-numeric: tabular-nums;}}
.is-bars i {{display: block; width: var(--w); min-width: 3px; height: 14px; border-radius: 0 3px 3px 0; background: {c["bars"]};}} .is-bars i.down {{background: {c["tag_down"]};}} .is-bars i.is-range {{background: linear-gradient(90deg, {c["bars"]} var(--sure), {c["line"]} 0);}} .is-bars.of i {{width: 100%; background: linear-gradient(90deg, {c["bars"]} var(--w), {c["tint"]} 0);}} .is-bars b {{font-weight: 600; text-align: right;}}
.is-name {{display: flex; align-items: center; gap: .5rem;}} .is-name .logo {{width: 1.5rem; height: 1.5rem; margin: 0;}}
.is-list {{display: grid; gap: .6rem;}} .is-list > div {{display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0 .7rem; align-items: center; font-size: var(--text); line-height: 1.35;}} .is-list .logo {{width: 2.1rem; height: 2.1rem; margin: 0;}}
.is-list span b {{display: block; font-weight: 600;}} .is-list span em {{display: block; font-style: normal; color: {c["muted"]}; font-size: var(--small);}} .is-list > div > b {{font-weight: 600; font-variant-numeric: tabular-nums;}}
.is-first {{display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 0 3rem; align-items: center; padding: 1.6rem;}} .is-first .is-from {{margin-bottom: .2rem;}} .is-first .is-from::after {{margin-left: 0;}} .is-first h3 {{font-size: var(--page-title); line-height: 1.15; letter-spacing: -.02em;}} .is-first .is-show {{margin: 0; padding: 0;}}
@media (max-width: 1000px) {{.is-cards {{grid-template-columns: repeat(2, minmax(0, 1fr));}}}}
@media (max-width: 700px) {{
  .is-cards, .is-first {{grid-template-columns: minmax(0, 1fr);}} .is-cards {{gap: .75rem;}} .is-card {{padding: 1rem;}} .is-cards .is-show {{padding-top: .8rem;}} .is-group {{margin-top: 1.5rem !important;}}
  .is-first {{gap: 1rem;}} .is-first h3 {{font-size: var(--number);}} .is-first .is-from::after {{margin-left: auto;}}
}}
</style>""")


def _write(text):
    return html.escape(str(text).replace("'", "’"))


def rows_html(rows, most=None):
    if rows[0].size is None:
        return '<div class="is-list">' + "".join(f'<div>{logos.picture(row.ticker)}<span><b>{_write(row.name)}</b><em>{_write(row.about)}</em></span><b class="{row.tone}">{_write(row.value)}</b></div>' for row in rows) + "</div>"
    whole, most = " of" if most else "", most or max(row.size for row in rows)
    return '<div class="is-bars' + whole + '">' + "".join(
        f'<span class="is-name">{logos.picture(row.ticker) if row.ticker else ""}{_write(row.name)}</span><i class="{"is-range" if row.sure else row.tone}" style="--w: {100 * row.size / most:.1f}%{f"; --sure: {100 * row.sure / row.size:.1f}%" if row.sure else ""}"></i><b>{_write(row.value)}</b>' for row in rows) + "</div>"


def card_html(item, found, address, first=False):
    about, show = f"<h3>{_write(found.title)}</h3><p>{_write(found.text)}</p>", f'<div class="is-show"><small>{_write(found.note)}</small>{rows_html(found.rows, found.most)}</div>'
    name = f'<div class="is-from"><span class="icon" aria-hidden="true">{item.icon}</span>{_write(item.name)}{"".join(map(logos.picture, found.tickers))}</div>'
    return f'<a class="is-card{" is-first" if first else ""}" href="{address}" target="_self">{f"<div>{name}{about}</div>{show}" if first else name + about + show}</a>'


def draw_page(c, groups, pages, promise):
    """groups: {question: the pages that answer it, as top_bar.py has them}. pages are those of app.py."""
    found = insights.everything()
    first = insights.lead(found)
    tool_look.draw_styles(c)
    draw_style(c)
    st.html(f'<header class="tl-head"><h1 class="page-title">{TITLE}</h1><details class="free-now"><summary>{blocks.PRO_MARK}</summary><div><p>{promise}</p></div></details><p class="page-lead">{LEAD}</p></header>')
    address = lambda item: pages[item.page].url_path  # noqa: E731
    out = [card_html(item, found[item.page], address(item), True) for items in groups.values() for item in items if item.page == first]
    for question, items in groups.items():
        if rest := [item for item in items if item.page in found and item.page != first]:
            cards = "".join(card_html(item, found[item.page], address(item)) for item in rest)
            out.append(f'<h2 class="is-group">{question}</h2><div class="is-cards" style="--n: {min(len(rest), 3)}">{cards}</div>')
    st.html(f'<div class="is">{"".join(out)}</div>')
