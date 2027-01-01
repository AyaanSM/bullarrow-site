"""What the pages behind the menu have in common: Compare, Funds, Calculators, Risk Monitor, How It Works and the most-listed stocks.

A page starts with its title on the page itself, not in a box, so that its data is on the first screen of a phone. Views of a page are
underlined words, and every smaller choice is a pill in one row, which a phone swipes. Both look as they do on Markets.

    tool_look.draw_styles(colors)                       once, before anything else
    tool_look.head("Funds", "What popular funds cost.")
    with st.container(key="tl_tabs"): ...               a segmented control in here is a row of tabs
    with st.container(key="tl_pills_kind"): ...         and one in here is a row of pills
"""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks

OPEN = 'button:is([aria-checked="true"], [data-testid*="Active"])'
TABS, PILLS = ".st-key-tl_tabs", '[class*="st-key-tl_pills"]'


def head(title, lead, grows=""):
    """The page's title and one sentence about it. grows is a part in blocks.GROWS."""
    st.html(f'<header class="tl-head"><h1 class="page-title">{html.escape(title)}</h1>{blocks.grow_mark(grows) if grows else ""}<p class="page-lead">{html.escape(lead)}</p></header>')


def draw_styles(c, columns="1fr 1fr"):
    """columns are those that the tabs stand in on a phone, so that none hides behind a swipe."""
    st.html(f"""<style>
    [data-testid="stMain"]:has(.tl-head) {{background: {c['page']};}}
    .tl-head .page-title {{margin: 0 0 .25rem;}} .tl-head .page-lead {{max-width: 60em; line-height: 1.45;}}
    {TABS}, .st-key-page_tabs {{border-bottom: 1px solid {c['line']}; width: 100% !important;}}
    {TABS} :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"]) {{width: 100% !important;}}
    {TABS} [role="radiogroup"], {TABS} [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; gap: 0 1.6rem;}}
    {TABS} button {{flex: 0 0 auto; background: transparent !important; border: 0 !important; border-radius: 0 !important; margin: 0 !important; min-height: 2.75rem; padding: 0 .1rem !important;}}
    {TABS} button p {{font-size: var(--text); font-weight: 500; white-space: nowrap; color: {c['muted']};}} {TABS} button:hover p {{color: {c['ink']};}}
    {TABS} {OPEN} {{box-shadow: inset 0 -3px 0 {c['accent']} !important;}} {TABS} {OPEN} p {{color: {c['accent']};}}
    .st-key-page_tabs {{gap: 0 1.6rem !important; flex-wrap: nowrap;}} .st-key-page_tabs [data-testid="stElementContainer"]:has(> [data-testid="stPageLink"]) {{margin: 0;}}
    .st-key-page_tabs a, .st-key-page_tab_open a {{border: 0; border-radius: 0; background: none !important; margin: 0; padding: 0 .1rem; min-height: 2.75rem;}}
    .st-key-page_tabs a p {{color: {c['muted']} !important;}} .st-key-page_tab_open a {{box-shadow: inset 0 -3px 0 {c['accent']};}} .st-key-page_tab_open a p {{color: {c['accent']} !important;}}
    {PILLS}, {PILLS} :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"]) {{width: 100% !important; min-width: 0;}}
    {PILLS} [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; gap: .4rem;}}
    {PILLS} button {{flex: 0 0 auto; border: 1px solid {c['line']} !important; border-radius: 99px !important; min-height: 2.1rem; padding: .3rem .85rem; margin: 0 !important; background: {c['surface']};}}
    {PILLS} button p {{font-size: var(--text); font-weight: 500; white-space: nowrap;}}
    {PILLS} {OPEN} {{background: {c['tint']} !important; border-color: {c['accent']} !important;}} {PILLS} {OPEN} p {{color: {c['accent']};}}
    .tl-two {{display: flex; gap: 2.4rem; margin: .7rem 0 0 !important; padding: 0 !important;}} .tl-two dt {{font-size: var(--small); font-weight: 400; color: {c['muted']}; line-height: 1.4;}} .tl-two dd {{margin: 0 !important; font-size: var(--number); font-weight: 700; line-height: 1.25; font-variant-numeric: tabular-nums;}}
    .tl-two small {{margin-left: .5rem; font-size: var(--text); font-weight: 500;}} .tl-two .ahead {{color: {c['up']};}}
    .tl-names {{display: flex; flex-wrap: wrap; gap: .2rem 1.6rem; margin: 0; font-size: var(--table);}} .tl-names span {{display: inline-flex; align-items: center; gap: .4rem;}} .tl-names span::before {{content: ""; width: 1rem; height: 3px; border-radius: 2px; background: var(--c);}} .tl-names b {{font-weight: 600; font-variant-numeric: tabular-nums;}}
    .tl-note {{color: {c['muted']}; font-size: var(--small); line-height: 1.5; margin: 0;}}
    @media (max-width: 640px) {{
      {TABS} [role="radiogroup"], {TABS} [data-testid="stButtonGroup"] > div {{display: grid !important; width: 100%; grid-template-columns: {columns}; gap: 0 .8rem; overflow: visible;}} {TABS} button {{justify-content: flex-start; text-align: left; width: 100%;}}
      {PILLS} button {{min-height: 2.75rem; padding: .3rem .65rem;}} {PILLS} button p {{font-size: var(--table);}}
      [class*="st-key-block_"] {PILLS} {{margin-right: -1rem; width: calc(100% + 1rem) !important;}} {PILLS} [data-testid="stButtonGroup"] > div {{padding-right: 1.6rem; mask-image: linear-gradient(90deg, #000 calc(100% - 1.8rem), transparent);}} /* up to the edge, so that a cut-off name shows that there is more */
    }}
    </style>""")


MOST_POINTS = 66  # of a line. More can't be seen, and make a page slow
LINES = ["#2563c9", "#d9701a", "#8a3fd1", "#c93a78", "#0f8b8d", "#7a6a00", "#666666", "#a34a2a", "#3f51b5", "#4a7c2c", "#b0367a"]


def _apart(places, least):
    """The places, lowest first, moved so that none is nearer than least to the one below it, around where they were."""
    moved = []
    for place in places:
        moved.append(max(place, moved[-1] + least) if moved else place)
    shift = sum(new - old for new, old in zip(moved, places)) / max(len(places), 1)
    return [place - shift for place in moved]


def growth_chart(table, colors, key, sign="$", height=320, amounts=True, names_above=False):
    """How amounts of money grew, as lines that carry their name and last amount at their end. table has dates as its index.
    The first column is the answer of the page and the thickest line, and the second what it is held against. amounts=False leaves
    the last amount out of the names, for many lines on a phone. names_above puts them over the chart, which leaves a phone its whole width."""
    step = -(-len(table) // MOST_POINTS)
    table = pd.concat([table.iloc[:-1:step], table.iloc[-1:]])
    low, high = table.min().min(), table.max().max()
    low, high = low - (high - low) * .06, high + (high - low) * .06
    figure = go.Figure()
    paint = {name: colors["accent"] if i == 0 else colors["herd"] if i == 1 else LINES[(i - 2) % len(LINES)] for i, name in enumerate(table)}
    for i, name in reversed(list(enumerate(table))):  # the first on top
        figure.add_scatter(x=table.index, y=table[name], name=name, mode="lines", line={"color": paint[name], "width": 3 if i == 0 else 2 if i == 1 else 1.4}, opacity=1 if i < 2 else .6, hovertemplate=f"{sign}%{{y:,.0f}}")
    inside, ends = height - 46, table.iloc[-1].sort_values()
    if names_above:
        st.html('<p class="tl-names">' + "".join(f'<span style="--c: {paint[name]}">{html.escape(name)} <b>{sign}{ends[name]:,.0f}</b></span>' for name in table) + "</p>")
        ends = ends.iloc[:0]
        ticks = next(step for step in (1000, 2000, 2500, 5000, 10_000, 20_000, 25_000, 50_000, 100_000) if (high - low) / step <= 5)
        low, high = low // ticks * ticks, -(-table.max().max() // ticks) * ticks
    for name, place in zip(ends.index, _apart([(value - low) / (high - low) * inside for value in ends], 18)):
        said = html.escape(name) + (f" {sign}{ends[name]:,.0f}" if amounts else "")
        figure.add_annotation(x=1, xref="paper", xanchor="left", xshift=6, y=0, yref="paper", yanchor="middle", yshift=place, text=f"<b>{said}</b>" if name in table.columns[:2] else said, font_color=paint[name], showarrow=False)
    room = 7.4 * max((len(f"{name} {sign}{ends[name]:,.0f}" if amounts else name) for name in ends.index), default=0) + 6
    figure.update_xaxes(showgrid=False, nticks=4, tickangle=0, ticklabelposition="outside right")
    if (table.index[-1] - table.index[0]).days < 900:  # three months by name, so that they don't touch on a phone
        months = pd.date_range(table.index[0], table.index[-1], freq="MS")
        months = months[::max(round(len(months) * .35), 1)][:3]
        figure.update_xaxes(tickvals=months, ticktext=[f"{day:%b %Y}" for day in months])
    figure.update_yaxes(gridcolor=colors["line"], zeroline=False, nticks=5, tickprefix=sign, tickformat=",.0f", range=[low, high])
    if names_above:
        figure.update_yaxes(tickmode="array", tickvals=[low + ticks * at for at in range(round((high - low) / ticks) + 1)], range=[low, high + (high - low) * .02])  # the highest number shows too
    figure.update_layout(height=height, showlegend=False, hovermode="x unified", margin={"t": 8 if names_above else 6, "b": 24 if names_above else 40, "l": 6, "r": room})
    blocks.draw_figure(figure, key=key)
