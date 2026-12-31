"""Over the Years, the third tab of Compare: what companies stated in their own reports, year by year and quarter by quarter.

filed_history.py reads the figures. Each one links to the report that it comes from, and one that a later report changed says what it was at first.
"""

import html
from typing import NamedTuple
from urllib.parse import quote

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import compare_view
import countries
import country_choice
import filed_history as history
import tool_data as data
import tool_look
from long_record import money
from portfolio_health import short_name

MOST = 6  # companies, as more lines can't be told apart
FIVE, TEN, ALL, QUARTERS = "5 Years", "10 Years", "All Years", "Quarters"
STRETCHES = {FIVE: 6, TEN: 11, ALL: 99, QUARTERS: 13}  # points, so that there are five steps between six years
AMOUNT, GROWTH, SHARE = "Amounts", "Growth", "Per $100 of Sales"
START = ["AAPL", "MSFT", "GOOGL"]
REPORT = "https://www.sec.gov/Archives/edgar/data/{}/{}/{}-index.htm"


class Figure(NamedTuple):
    name: str
    unit: str  # money, a share's dollars, or a count
    noun: str  # as the words in a sentence have it
    limit: str  # what it doesn't show


FIGURES = {
    "Sales": Figure("sales", "money", "sales", "Growth can come from buying other companies, not only from selling more."),
    "Operating Profit": Figure("operatingIncome", "money", "operating profit", "It is before interest and taxes, and one-time costs can make a year look worse than the business is."),
    "Net Profit": Figure("netIncome", "money", "net profit", "One-time gains, costs and tax changes can move a single year or quarter a lot."),
    "Free Cash Flow": Figure("freeCash", "money", "free cash flow", "This is cash from the business less spending on equipment. A low year can mean trouble or heavy investment."),
    "Research": Figure("research", "money", "research spending", "It shows what was spent, not what came of it. Companies that don't state it apart are blank."),
    "Buybacks": Figure("buybacks", "money", "buybacks", "Buybacks can only make up for shares given to employees. Shares Outstanding shows whether the number really fell."),
    "Pay in Shares": Figure("stockPay", "money", "pay in shares", "It costs no cash, but it gives others a part of the company."),
    "Dividends": Figure("dividends", "money", "dividends paid", "A blank means that no payment could be read, which isn't always zero."),
    "Loans and Bonds": Figure("debt", "money", "debt", "Rented offices and loans named only in the notes aren't in it."),
    "Cash": Figure("cash", "money", "cash", "Money parked in bonds and other investments isn't counted."),
    "Shares Outstanding": Figure("shares", "count", "number of shares", "It is the average over the period, adjusted for splits."),
    "Earnings per Share": Figure("eps", "each", "earnings per share", "It also rises when a company buys back its own shares."),
}
FLOWS = {"Sales", "Operating Profit", "Net Profit", "Free Cash Flow", "Research", "Buybacks", "Pay in Shares", "Dividends"}  # what can be held against sales


def write(value, unit):
    if not np.isfinite(value):
        return "n/a"
    if unit == "money":
        return money(value)
    if unit == "each":
        return f"{'−' if value < 0 else ''}${abs(value):,.2f}"
    if unit == "share":
        return f"{'−' if value < 0 else ''}${abs(value):,.{0 if abs(value) >= 10 else 2}f}"
    size, word = (1e9, "B") if value >= 1e9 else (1e6, "M")
    return f"{value / size:,.{0 if value / size >= 100 else 1}f}{word}"


def change(fraction):
    if not np.isfinite(fraction):
        return "n/a"
    return f"{'+' if fraction >= .005 else '−' if fraction <= -.005 else ''}{abs(fraction):,.0%}"


def _whole(fraction):
    """Growth over several years, where a percentage of more than 100 is hard to picture."""
    return f"{fraction + 1:,.1f} times" if fraction >= .995 else change(fraction)


def _period(row, kind):
    """(year, quarter) of a figure. A quarter stands under the calendar's quarter that most of it falls in, as Nvidia's third ends in October and its second would otherwise stand next to others' third of another year."""
    middle = row.end - pd.Timedelta(days=45)
    return (row.yearEnd.year, 0) if kind == history.YEAR else (middle.year, middle.quarter)


class Line(NamedTuple):
    """One company's figure over the stretch. rows has end, value (as shown), stated (in dollars or shares), first, cik and report."""
    ticker: str
    rows: pd.DataFrame
    later: bool  # whether its older years were left out of the growth, as it was another set of businesses then
    least: float  # growth isn't measured from less than this


def lines_of(tickers, figure, stretch, view):
    kind, points, lines = history.QUARTER if stretch == QUARTERS else history.YEAR, STRETCHES[stretch], {}
    for ticker in tickers:
        table = data.filed_history(ticker)
        if not len(table):
            continue
        rows = history.series(table, figure.name, kind)
        basis = history.comparable_from(rows, kind)
        rows["stated"], rows["basis"] = rows["value"], np.arange(len(rows)) >= basis
        if view == SHARE:
            rows["value"], rows["first"] = history.as_share(rows), np.nan
        rows["yearAgo"] = [history.year_before(rows, at, kind, rows["value"]) for at in range(len(rows))]
        rows = rows.tail(points)
        rows = rows.loc[rows["value"].first_valid_index():].reset_index(drop=True) if rows["value"].notna().any() else rows.iloc[:0]
        if len(rows):
            lines[ticker] = Line(ticker, rows, not rows["basis"].all(), history.least_of(rows["value"], figure.name))
    return lines


def common_start(lines):
    """The first day from which every company has a figure, so that growth is measured over the same time."""
    return max(line.rows["end"].iloc[0] for line in lines.values()) - pd.Timedelta(days=200)


def since(line, start):
    """(growth from the start to the newest figure, the first row that counts), or (NaN, None)."""
    rows = line.rows[(line.rows["end"] >= start) & line.rows["basis"] & line.rows["value"].notna()]
    return (history.grew(rows["value"].iloc[0], rows["value"].iloc[-1], line.least), rows.iloc[0]) if len(rows) > 1 else (np.nan, None)


def headline(lines, label, view, start, names):
    """The answer in one sentence, and what it rests on. Only what the figures say, and nothing about which company is better."""
    figure = FIGURES[label]
    said = lambda ticker: names[ticker]
    newest = {ticker: line.rows["value"].iloc[-1] for ticker, line in lines.items() if np.isfinite(line.rows["value"].iloc[-1])}
    if not newest:
        return "The Newest Figures Couldn't Be Read", ""
    if view == SHARE:
        top = max(newest, key=newest.get)
        low = min(newest, key=newest.get)
        verb = "Kept" if label in ("Operating Profit", "Net Profit", "Free Cash Flow") else "Spent"
        if newest[top] <= 0:
            return ("Nobody Here Made Money" if len(lines) > 1 else f"{said(top)} Lost {write(-newest[top], 'share')} on Each $100 of Sales"), ""
        rest = f" {said(low)} {'lost' if newest[low] < 0 else 'kept' if verb == 'Kept' else 'spent'} {write(abs(newest[low]), 'share')}." if low != top else ""
        return f"{said(top)} {verb} {write(newest[top], 'share')} of Each $100 of Sales", f"That is {figure.noun} in the newest period.{rest}"
    grown = {ticker: found for ticker, line in lines.items() if np.isfinite((found := since(line, start))[0]) and not line.later}
    if not grown:
        top = max(newest, key=newest.get)
        return f"{said(top)}{'’s' if not said(top).endswith('s') else '’'} {label}: {write(lines[top].rows['stated'].iloc[-1], figure.unit)}", "Growth over this time can't be measured fairly, because of a loss, a tiny start, a gap or a large change in the business."
    top = max(grown, key=lambda ticker: grown[ticker][0])
    growth, first = grown[top]
    last = lines[top].rows.iloc[-1]
    years = max(round((last["end"] - first["end"]).days / 365.25), 1)
    time = f"in {years} Years" if years > 1 else "in a Year"
    label = f"Quarterly {label}" if (last["end"] - lines[top].rows["end"].iloc[0]).days < 120 * len(lines[top].rows) else label
    whose = f"{said(top)}{'’s' if not said(top).endswith('s') else '’'}"
    how = f"{growth + 1:.1f} Times as Much" if growth >= .995 else f"{'Up' if growth >= 0 else 'Down'} {abs(growth):.0%}"
    title = f"{whose} {label} {'Grew Most' if len(grown) > 1 and growth > 0 else ''}: {how} {time}".replace(" :", ":")
    others = sorted((ticker for ticker in grown if ticker != top), key=lambda ticker: -grown[ticker][0])
    rest = ", ".join(f"{said(ticker)} {_growth_words(grown[ticker][0])}" for ticker in others)
    without = [said(ticker) for ticker in lines if ticker not in grown]
    left = f" No fair growth figure for {' and '.join(filter(None, [', '.join(without[:-1]), without[-1]]))}." if without else ""
    return title, f"From {write(first['stated'], figure.unit)} to {write(last['stated'], figure.unit)}.{f' {rest}.' if rest else ''}{left}"


def _growth_words(growth):
    return f"{growth + 1:.1f} times as much" if growth >= .995 else f"{'up' if growth >= 0 else 'down'} {abs(growth):.0%}"


def _paint(tickers, colors):
    others = iter(tool_look.LINES)
    return {ticker: colors["accent"] if at == 0 else next(others) for at, ticker in enumerate(tickers)}


def draw_chart(lines, figure, view, kind, start, colors, paint):
    """Each company as a line with its name at the end. Growth starts at 100 for everybody on the same day."""
    drawn = {}
    for ticker, line in lines.items():
        rows = line.rows
        if view == GROWTH:
            growth, first = since(line, start)
            if first is None or not first["value"] > line.least:
                continue
            rows = rows[(rows["end"] >= first["end"])].assign(value=lambda table: table["value"] / first["value"] * 100)
        drawn[ticker] = rows
    if not drawn:
        st.info("Growth can't be drawn from a loss, a tiny start or a gap. Amounts shows the figures themselves.")
        return
    biggest = max(rows["value"].abs().max() for rows in drawn.values())
    size, word = next(((size, word) for size, word in ((1e12, "T"), (1e9, "B"), (1e6, "M")) if biggest >= size), (1, "")) if view == AMOUNT and figure.unit != "each" else (1, "")
    sign = "$" if view == SHARE or view == AMOUNT and figure.unit != "count" else ""
    low, high = min(0, min(rows["value"].min() for rows in drawn.values())) / size, max(rows["value"].max() for rows in drawn.values()) / size
    high, low = high + (high - low) * .06, low - (high - low) * .06 * (low < 0)
    chart, height = go.Figure(), 330
    for ticker, rows in drawn.items():
        told = [write(row.stated, figure.unit) if view == AMOUNT else f"{row.value:,.0f}" if view == GROWTH else write(row.value, "share") for row in rows.itertuples()]
        chart.add_scatter(x=rows["yearEnd"].dt.year if kind == history.YEAR else rows["end"], y=rows["value"] / size, name=countries.short(ticker), mode="lines+markers", line={"color": paint[ticker], "width": 2.4}, marker={"size": 5}, connectgaps=False, customdata=told, hovertemplate="%{customdata}")
    ends = sorted((rows["value"].dropna().iloc[-1] / size, ticker) for ticker, rows in drawn.items())
    inside = height - 46
    for (_, ticker), place in zip(ends, tool_look._apart([(value - low) / (high - low) * inside for value, _ in ends], 18)):
        chart.add_annotation(x=1, xref="paper", xanchor="left", xshift=8, y=0, yref="paper", yanchor="middle", yshift=place, text=f"<b>{html.escape(countries.short(ticker))}</b>", font_color=paint[ticker], showarrow=False)
    chart.update_xaxes(showgrid=False, nticks=6, tickangle=0, **({"tickformat": "d", "hoverformat": "d"} if kind == history.YEAR else {"hoverformat": "%b %Y"}))
    chart.update_yaxes(gridcolor=colors["line"], zeroline=bool(low < 0), zerolinecolor=colors["muted"], nticks=5, tickformat=f"{sign},.4~r", ticksuffix=word, range=[low, high])
    chart.update_layout(height=height, showlegend=False, hovermode="x unified", margin={"t": 6, "b": 40, "l": 6, "r": 11 * max(len(countries.short(ticker)) for ticker in drawn) + 18})
    blocks.draw_figure(chart, key="years_lines")


def _cell(row, unit, view):
    shown = write(row.value, "share") if view == SHARE else write(row.stated, unit)
    if isinstance(row.report, str) and np.isfinite(row.value):
        shown = f'<a href="{REPORT.format(row.cik, row.report.replace("-", ""), row.report)}" target="_blank" rel="noopener">{shown}</a>'
    first = f"<small>first {write(row.first, unit)}</small>" if view != SHARE and np.isfinite(row.first) else ""
    return shown + first


def table_html(lines, figure, view, kind, start, names):
    """Every figure on screen, the newest period first, with its growth in a year and over the whole time in front."""
    order = sorted({_period(row, kind) for line in lines.values() for row in line.rows.itertuples()}, reverse=True)
    first_year = max(line.rows["end"].iloc[0] for line in lines.values()).year
    whole = "In a Year" if view != SHARE else "A Year Before"
    heads = f'<th scope="col">{whole}</th>' + (f'<th scope="col">Since {first_year}</th>' if view != SHARE and kind == history.YEAR else "") + "".join(f'<th scope="col">{f"Q{quarter} " if quarter else ""}{year}</th>' for year, quarter in order)
    grown = {ticker: np.nan if line.later else since(line, start)[0] for ticker, line in lines.items()}
    body = ""
    for ticker, line in lines.items():
        cells = {_period(row, kind): _cell(row, figure.unit, view) for row in line.rows.itertuples()}
        last = line.rows.iloc[-1]
        year = change(history.grew(last["yearAgo"], last["value"], line.least)) if view != SHARE else write(last["yearAgo"], "share")
        growth = "" if view == SHARE or kind != history.YEAR else f"<td>{_whole(grown[ticker])}</td>"
        until = f"Year to {last['yearEnd']:%B}" if kind == history.YEAR else f"Newest to {last['end']:%B}"
        blank = lambda period: "not yet" if period > max(cells) else "n/a"
        body += (f'<tr><th scope="row"><a href="stock?stock={quote(ticker)}" target="_self"><b>{html.escape(countries.short(ticker))}</b><i>{html.escape(names[ticker])}</i></a><small>{until}</small></th>'
                 f"<td>{year}</td>{growth}" + "".join(f"<td>{cells.get(name) or blank(name)}</td>" for name in order) + "</tr>")
    return f'<div class="yr" tabindex="0"><table><thead><tr><th></th>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def draw_style(c):
    st.html(f"""<style>
    .yr {{overflow-x: auto; border-top: 1px solid {c["line"]};}} .yr table {{border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums; min-width: 100%;}}
    .yr :is(th, td) {{padding: .6rem .9rem; border-bottom: 1px solid {c["line"]}; border-left: 1px solid {c["line"]}; text-align: right; font-weight: 400; white-space: nowrap; vertical-align: top;}} .yr thead th {{color: {c["muted"]};}} .yr tbody tr:last-child > * {{border-bottom: 0;}}
    .yr tr > :first-child {{position: sticky; left: 0; background: {c["surface"]}; text-align: left; border-left: 0; padding-left: 0; z-index: 1;}} .yr tr > :nth-child(2) {{border-left: 1px solid {c["line"]};}}
    .yr small {{display: block; font-size: var(--small); color: {c["muted"]};}} .yr td a {{color: {c["ink"]}; text-decoration: underline; text-decoration-color: {c["line"]}; text-underline-offset: 3px;}} .yr td a:hover {{text-decoration-color: {c["accent"]};}}
    .yr th a {{color: {c["ink"]}; text-decoration: none;}} .yr th b {{font-weight: 600;}} .yr th i {{font-style: normal; color: {c["muted"]}; margin-left: .45rem;}}
    .yr-says {{margin: .3rem 0 .4rem;}} .yr-says :is(h2, p) {{margin: 0;}}
    .st-key-yr_answer {{display: flex; flex-flow: row nowrap; gap: 1rem 2rem; align-items: flex-start; justify-content: space-between;}} .st-key-yr_answer > :first-child {{flex: 1 1 auto; min-width: 0;}} .yr-says .block-note {{max-width: 52rem;}}
    .st-key-yr_answer > :last-child {{flex: 0 0 auto;}} .st-key-yr_answer > :last-child, .st-key-yr_answer .st-key-tl_pills_view {{width: auto !important;}} .st-key-yr_answer .st-key-tl_pills_view * {{width: auto !important;}}
    @media (min-width: 641px) {{.st-key-yr_choices {{display: flex; flex-flow: row nowrap; align-items: center; gap: 1rem;}} .st-key-yr_choices > :first-child {{flex: 0 0 15rem; width: 15rem !important;}}}}
    @media (max-width: 640px) {{.yr :is(th, td) {{padding: .55rem .65rem;}} .yr th i {{display: none;}} .st-key-yr_answer {{flex-direction: column; gap: .6rem;}} .st-key-yr_answer > *, .st-key-yr_answer .st-key-tl_pills_view, .st-key-yr_answer .st-key-tl_pills_view * {{width: 100% !important;}} .st-key-yr_answer .st-key-tl_pills_view :is(button, button *) {{width: auto !important;}}}}
    </style>""")


def draw_years(colors):
    table = data.scan_table()
    known = [ticker for ticker in data.filed_tickers() if ticker in table.index]
    kept = country_choice.stored("kept_compare")
    compare_view.draw_style(colors)
    draw_style(colors)
    unknown = data.unknown_in("stocks", set(table.index))
    if "years_picks" not in st.session_state:
        asked = st.query_params.get("stocks", "").upper().split(",")
        saved = st.session_state.get(kept, START)
        st.session_state["years_picks"] = [ticker for ticker in (dict.fromkeys(asked) if any(asked) else saved) if ticker in known][:MOST]
    tool_look.head("Compare", "How companies changed over the years, from their own reports to the SEC.")
    compare_view.draw_tabs("Over the Years", st.session_state["years_picks"])
    with blocks.block("years"):
        data.say_unknown(unknown)
        tickers = compare_view.draw_picks("years_picks", known, data.name_of(), "Stock", most=MOST)
        if not tickers:
            st.info("Pick at least one stock to start.")
            return
        st.session_state[kept] = tickers
        st.query_params["stocks"] = ",".join(tickers)
        with st.container(key="yr_choices"):
            label = st.selectbox("Figure", list(FIGURES), key="years_figure", label_visibility="collapsed")
            with st.container(key="tl_pills_stretch"):
                stretch = st.segmented_control("Time", list(STRETCHES), default=TEN, required=True, key="years_stretch", label_visibility="collapsed")
        views = [AMOUNT, GROWTH, SHARE] if label in FLOWS - {"Sales"} else [AMOUNT, GROWTH]
        answer = st.container(key="yr_answer")  # the view is chosen beside the answer, which depends on it
        with answer:
            says = st.container(key="yr_says")
            with st.container(key="tl_pills_view"):
                view = st.segmented_control("Show", views, default=AMOUNT, required=True, key=f"years_view_{len(views)}", label_visibility="collapsed")
        figure, names = FIGURES[label], {ticker: short_name(table.loc[ticker, "company"]) for ticker in tickers}
        if stretch == QUARTERS and label == "Loans and Bonds":
            st.info("Debt is only added up from yearly reports so far. Pick a number of years to see it.")
            return
        lines = lines_of(tickers, figure, stretch, view)
        missing = [names[ticker] for ticker in tickers if ticker not in lines]
        if missing:
            st.caption(f"No {figure.noun} could be read for {', '.join(missing)}. That doesn't mean it is zero.")
        if not lines:
            return
        start, kind = common_start(lines), history.QUARTER if stretch == QUARTERS else history.YEAR
        title, basis = headline(lines, label, view, start, names)
        with says:
            st.html(f'<header class="yr-says block-head"><h2 class="block-title">{html.escape(title)}</h2>{blocks.grow_mark("years") if stretch != FIVE else ""}<p class="block-note">{html.escape(basis)} {html.escape(figure.limit)}</p></header>')
        draw_chart(lines, figure, view, kind, start, colors, _paint(tickers, colors))
        st.html(table_html(lines, figure, view, kind, start, names))
        later, until = [names[ticker] for ticker, line in lines.items() if line.later], data.filed_until()
        notes = ["Each figure links to the report it comes from.", "“First” is what that report said, where a later one changed it."]
        if view == GROWTH:
            notes.insert(0, "Everybody starts at 100 in the chart.")
        if kind == history.QUARTER:
            notes.insert(0, "Quarters stand under the calendar quarter that most of their days fall in.")
        if later:
            notes.append(f"{', '.join(later)} later changed past sales by over 10%, mostly after selling a business, so growth over the whole time isn't shown.")
        st.html(f'<p class="tl-note">{html.escape(" ".join(notes))} Source: company reports to the SEC, through {until:%B} {until.day}, {until.year}.</p>')
