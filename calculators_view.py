"""The Calculators page. Only drawing happens here; the math is in valuation.py."""

import datetime
import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import countries
import country_choice
import scan_engine
import tables
import tool_data as data
import tool_look
import valuation

REVERSE, EARNINGS, MARGINS, RETURNS = "Growth", "Earnings", "Margins", "My Return"
DEFAULT_STOCKS = {"us": "AAPL", "in": "TCS.NS"}


def _number(value, fallback):
    return float(value) if pd.notna(value) and np.isfinite(value) else fallback


def pick_stock(table, key):
    """A stock to start from. Its numbers fill the boxes, which can then be changed."""
    first = DEFAULT_STOCKS[country_choice.current().code]
    ticker = st.selectbox(
        "Start from a Stock", sorted(table.index), index=sorted(table.index).index(first) if first in table.index else 0,
        key=country_choice.stored(key), format_func=data.name_of(),
    )
    return ticker, table.loc[ticker]


def _unit():
    """(what company-sized amounts are counted in, its name in a label): billions of dollars or crores of rupees."""
    country = country_choice.current()
    return scan_engine.company_unit(country), "$B" if country is countries.US else "₹ crore"


def _large(amount, digits=1):
    """An amount that was typed in _unit(), in words: $1.2B or ₹4,500 crore."""
    if country_choice.current() is countries.US:
        return f"${amount:,.{digits}f}B"
    return countries.money(amount * countries.CRORE, countries.INDIA)


def _exact(amount, digits=0):
    return countries.exact(amount, country_choice.current(), digits)


def draw_style(c):
    tool_look.draw_styles(c, "repeat(4, auto)")
    st.html(f"""<style>
    /* A phone shows the stock, the answer, the inputs and then the picture. A computer has the first and third on the left */
    .st-key-calc {{gap: 1.1rem;}}
    .calc-answer h2 {{margin: 0 0 .2rem; font-size: var(--block-title); font-weight: 600; line-height: 1.35;}} .calc-number {{font-size: var(--number); font-weight: 700; line-height: 1.25; margin: .4rem 0 .5rem; font-variant-numeric: tabular-nums;}}
    .calc-answer > p {{margin: .3rem 0 0; font-size: var(--text); line-height: 1.5; max-width: 44em;}}
    .calc-bars {{margin: .9rem 0 0 !important; padding: 0 !important; display: grid; gap: .5rem; font-size: var(--table); font-variant-numeric: tabular-nums;}}
    .calc-bars div {{display: grid; grid-template-columns: minmax(8.6rem, 11rem) minmax(0, 1fr) auto; gap: .8rem; align-items: center;}} .calc-bars dt {{font-weight: 400; color: {c["muted"]};}} .calc-bars dd {{margin: 0 !important; font-weight: 500;}}
    .calc-bars i {{display: block; height: 12px; border-radius: 3px; width: var(--w); min-width: 3px; background: {c["bars"]};}} .calc-bars div:first-child i {{background: {c["mark"]};}} .calc-bars div:first-child dd {{font-weight: 600;}}
    .calc-title {{margin: 0 0 .5rem; font-size: var(--text); font-weight: 600; line-height: 1.4;}}
    .calc-grid {{width: 100%; border-collapse: collapse; table-layout: fixed; font-size: var(--table); font-variant-numeric: tabular-nums;}} .calc-grid :is(th, td) {{border: 1px solid {c["line"]}; padding: .6rem .5rem; text-align: right; font-weight: 400;}}
    .calc-grid th {{color: {c["muted"]};}} .calc-grid thead th:first-child, .calc-grid tbody th {{text-align: left;}} .calc-grid .good {{background: {c["up_tint"]};}} .calc-grid .down {{color: #cf2b2b;}} .calc-grid .now {{font-weight: 600; box-shadow: inset 0 0 0 2px {c["accent"]};}}
    .st-key-calc_boxes {{display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .9rem 1rem; align-items: end;}} .st-key-calc_boxes > * {{width: auto !important; min-width: 0;}} .st-key-calc_boxes > :is(:has([data-testid="stSlider"], .stSlider), :has(details, [data-testid="stExpander"])) {{grid-column: 1 / -1;}}
    @media (min-width: 900px) {{
      .st-key-calc {{display: grid !important; grid-template-columns: minmax(0, 21rem) minmax(0, 1fr); grid-template-rows: auto auto 1fr; gap: 1.1rem 0; align-items: start;}} .st-key-calc > * {{width: auto !important; min-width: 0;}}
      .st-key-calc > :nth-child(1) {{grid-area: 1 / 1;}} .st-key-calc > :nth-child(3) {{grid-area: 2 / 1 / 4 / 2;}}
      .st-key-calc > :nth-child(2) {{grid-area: 1 / 2 / 3 / 3;}} .st-key-calc > :nth-child(4) {{grid-area: 3 / 2;}} .st-key-calc > :is(:nth-child(2), :nth-child(4)) {{margin-left: 2.2rem;}}
    }}
    @media (max-width: 640px) {{.st-key-tl_tabs [data-testid="stButtonGroup"] button {{width: auto !important; justify-self: start;}} .calc-grid :is(th, td) {{padding: .6rem .3rem;}} .st-key-calc_boxes :is(input:not([type="range"]), select, .finder) {{min-height: 2.75rem;}} .calc-bars div {{grid-template-columns: 8.4rem minmax(0, 1fr) auto; gap: .6rem;}}}}
    </style>""")


def places():
    """Where the stock, the answer, the inputs and the picture go, in the order of a phone. The answer is written once the inputs are known."""
    with st.container(key="calc"):
        return [st.container(key=f"calc_{name}") for name in ("stock", "answer", "boxes", "more")]


def result(place, title, number, body, bars=()):
    """The answer. bars are (name, amount, as text), the answer first and then what to hold it against."""
    most = max((abs(amount) for _, amount, _ in bars), default=0)
    rows = "".join(f'<div><dt>{html.escape(name)}</dt><i style="--w: {max(amount, 0) / most:.0%}"></i><dd>{html.escape(text)}</dd></div>' for name, amount, text in bars) if most else ""
    place.html(f'<section class="calc-answer"><h2>{html.escape(title)}</h2><div class="calc-number">{html.escape(number)}</div><p>{html.escape(body)}</p>{f"""<dl class="calc-bars">{rows}</dl>""" if rows else ""}</section>')


def percent_input(place, label, value, key, low=-50.0, high=100.0, step=0.5, help=None):
    return place.number_input(label, float(low), float(high), float(np.clip(round(value, 1), low, high)), step, "%.1f", key=key, help=help) / 100


def value_input(row, size, name, key):
    """What the whole company costs, in _unit(). The giants of the USA are typed in trillions, because 4995.60 billion is hard to read."""
    worth = _number(row["marketCap"], size)
    if name == "$B" and worth >= 1e12:
        return st.number_input("Market Value ($T)", 0.001, 1e5, round(worth / 1e12, 3), 0.1, "%.3f", key=key) * 1000
    return st.number_input(f"Market Value ({name})", 0.01, 1e8, max(round(worth / size, 2), 0.01), key=key)


def draw_reverse(table, colors):
    stock, answer, boxes, more = places()
    with stock:
        ticker, row = pick_stock(table, "reverse_stock")
    short = countries.short(ticker)
    with boxes:
        size, name = _unit()
        wanted = percent_input(st, "Return You Want (%)", 9.0, "reverse_wanted", 1, 30, help="Per year")
        final = percent_input(st, "Later Growth (%)", 2.5, "reverse_final", 0, 5, help="Every year after the fast ones, forever. Above the growth of the whole economy, around 4%, a company would end up larger than the economy.")
        years = st.slider("Years of Fast Growth", 5, 20, 10, key="reverse_years")
        own = tables.folded(f"Change {short}'s Numbers")
    with own:
        cash = st.number_input(f"Free Cash Flow ({name})", 0.0, 1e8, max(round(_number(row["freeCashflow"], 0) / size, 2), 0.0), key=f"reverse_cash_{ticker}", help="Of the past year")
        value = value_input(row, size, name, f"reverse_value_{ticker}")
    title = f"What {short}'s Price Expects"
    if cash <= 0:
        result(answer, title, "No free cash flow", f"{short} didn't produce free cash flow over the past year, so this method can't price it. Try Margins.")
        return
    try:
        growth = valuation.implied_growth(value, cash, years, wanted, final)
    except ValueError as error:
        result(answer, title, "Check the inputs", str(error))
        return
    if growth is None:
        result(answer, title, "Off the scale", "No growth between -50% and 100% a year explains this price.")
        return
    past = row.get("revenueGrowth5y")
    verdict, title = "", f"What {short}'s Price Expects"
    if pd.notna(past) and past > 0.005 and growth > 0:
        times = growth / past
        title = f"The Price Expects {'Faster' if times >= 1.15 else 'About the Same' if times > .87 else 'Slower'} Growth Than {short} Has Had"
        verdict = f" That is {times:.1f} times as fast as its sales grew over the past five years." if times >= 1.15 else " Its sales grew about as fast over the past five years." if times > .87 else " Its sales grew faster than that over the past five years."
    result(
        answer, title, f"{growth:+.1%} a year",
        f"Free cash flow, the cash left after all bills and equipment, must grow this fast for {years} years to earn you {wanted:.1%} a year.{verdict}",
        [("Cash Flow Needed", growth, f"{growth:+.1%}"), ("Past Sales Growth", past, f"{past:+.1%}")] if pd.notna(past) else (),
    )
    rates = np.linspace(max(wanted - 0.03, final + 0.01), wanted + 0.03, 25)
    curve = [valuation.implied_growth(value, cash, years, rate, final) for rate in rates]
    figure = go.Figure(go.Scatter(x=rates, y=curve, mode="lines", line={"width": 2, "color": colors["mark"]}, hovertemplate="Want %{x:.1%}: needs %{y:.1%}<extra></extra>"))
    figure.add_annotation(x=wanted, y=growth, text=f"{growth:.1%} needed", showarrow=False, xanchor="left", yanchor="top", xshift=8, yshift=-6, bgcolor=colors["surface"])
    figure.add_scatter(x=[wanted], y=[growth], mode="markers", marker={"size": 11, "color": colors["accent"], "line": {"width": 2, "color": colors["surface"]}}, hoverinfo="skip")
    data.plain_layout(figure, colors, 230, top=4)
    figure.update_xaxes(tickformat=".0%", dtick=0.01, range=[rates[0], rates[-1] + 0.002],)
    figure.update_yaxes(tickformat=".0%")
    figure.update_layout(showlegend=False, hovermode="closest")
    said = "Growth Needed, by the Return You Want"
    with more, tables.folded("See Other Returns"):
        if not tables.on_phone():
            st.html(f'<h3 class="calc-title">{said}</h3>')
        blocks.draw_figure(figure, key="reverse_chart")
    return "Sales stand in for the past, because cash flow jumps from year to year. Debt and cash are ignored, and one unusual year of cash flow distorts the answer. Banks and insurers don't fit this method."


def draw_earnings(table):
    stock, answer, boxes, more = places()
    with stock:
        ticker, row = pick_stock(table, "earnings_stock")
    short, sign = countries.short(ticker), country_choice.current().sign
    with boxes:
        past = _number(row.get("revenueGrowth5y"), 0.08) * 100
        growth = percent_input(st, "Growth a Year (%)", min(max(past, 0), 20), f"earnings_growth_{ticker}", help="Of the earnings per share")
        multiple = st.number_input("P/E at the End", 1.0, 100.0, float(np.clip(round(_number(row["forwardPE"], 18.0), 1), 1, 30)), 0.5, key=f"earnings_pe_{ticker}")
        years = st.slider("Years", 1, 15, 5, key="earnings_years")
        own = tables.folded(f"Change {short}'s Numbers")
    with own:
        price = st.number_input(f"Share Price ({sign})", 0.01, 1e6, max(_number(row["price"], 100.0), 0.01), key=f"earnings_price_{ticker}")
        eps = st.number_input(f"Earnings/Share ({sign})", -1e4, 1e5, round(_number(row.get("trailingEps"), 0.0), 2), key=f"earnings_eps_{ticker}", help="Earnings per share of the past year")
    dividend = _number(row["dividendYield"], 0)
    title = f"What {short} Could Be Worth in {years} {'Year' if years == 1 else 'Years'}"
    if eps <= 0:
        result(answer, title, "No earnings to grow", f"{short} lost money over the past year. Try Margins, which starts from sales.")
        return
    found = valuation.earnings_outlook(price, eps, growth, years, multiple, dividend)
    title = f"On These Numbers, {short} {'Gains' if found['yearlyReturn'] >= 0 else 'Loses'} {abs(found['yearlyReturn']):.1%} a Year"
    result(
        answer, title, _exact(found["price"], 2),
        f"That is the share price in {years} {'year' if years == 1 else 'years'}, against {_exact(price, 2)} today" + (f". The gain counts a {dividend:.1%} dividend." if dividend > 0.0005 else "."),
        [(f"In {years} {'Year' if years == 1 else 'Years'}", found["price"], _exact(found["price"], 2)), ("Today", price, _exact(price, 2))],
    )
    with more:
        draw_grid(
            "Yearly Return, by Growth and P/E at the End", [growth + step for step in (-0.05, -0.025, 0, 0.025, 0.05)], [multiple * scale for scale in (0.6, 0.8, 1, 1.2, 1.4)],
            lambda g, m: valuation.earnings_outlook(price, eps, g, years, m, dividend)["yearlyReturn"], "Growth", lambda m: f"P/E {m:.0f}",
        )
    return f"The starting growth is {'the company\'s own sales growth over five years' if 'revenueGrowth5y' in row and pd.notna(row['revenueGrowth5y']) else 'a round 8%'}, capped at 20%. Few companies keep that up for long."


def draw_margins(table):
    stock, answer, boxes, more = places()
    with stock:
        ticker, row = pick_stock(table, "margin_stock")
    short = countries.short(ticker)
    with boxes:
        size, name = _unit()
        growth = percent_input(st, "Sales Growth (%)", min(max(_number(row["revenueGrowth"], 0.08) * 100, 0), 25), f"margin_growth_{ticker}", help="Per year")
        margin = percent_input(st, "Final Margin (%)", max(_number(row.get("profitMargins"), 0.1) * 100, 1), f"margin_margin_{ticker}", 0, 80, help="The net margin")
        multiple = st.number_input("P/E at the End", 1.0, 100.0, 20.0, 0.5, key="margin_pe")
        dilution = percent_input(st, "New Shares (%)", _number(row.get("shareChange1y"), 0) * 100, f"margin_shares_{ticker}", -15, 30, help="Per year. Negative if the company buys back shares")
        years = st.slider("Years", 1, 15, 5, key="margin_years")
        own = tables.folded(f"Change {short}'s Numbers")
    with own:
        value = value_input(row, size, name, f"margin_value_{ticker}")
        sales = st.number_input(f"Sales ({name})", 0.0, 1e8, round(_number(row.get("totalRevenue"), 0) / size, 2), key=f"margin_sales_{ticker}", help="Of the past year")
    title = f"On These Numbers, What {short} Returns over {years} {'Year' if years == 1 else 'Years'}"
    if sales <= 0:
        result(answer, title, "No sales to work with", "Enter the company's yearly sales to continue.")
        return
    found = valuation.margin_outlook(value, sales, growth, years, margin, multiple, dilution)
    if not np.isfinite(found["yearlyReturn"]):
        result(answer, title, "Worth nothing", "On these numbers the company makes no profit. Raise the margin above zero.")
        return
    result(
        answer, title, f"{found['yearlyReturn']:+.1%} a year",
        f"Profit would reach {_large(found['profit'], 2)}. The bars show what today's shares would be worth together.",
        [(f"In {years} {'Year' if years == 1 else 'Years'}", found["value"], _large(found["value"])), ("Today", value, _large(value))],
    )
    with more:
        draw_grid(
            "Yearly Return, by Growth and Final Margin", [growth + step for step in (-0.1, -0.05, 0, 0.05, 0.1)], [margin * scale for scale in (0.5, 0.75, 1, 1.25, 1.5)],
            lambda g, m: valuation.margin_outlook(value, sales, g, years, m, multiple, dilution)["yearlyReturn"], "Growth", lambda m: f"{m:.0%}" if margin >= .08 else f"{m:.1%}",
        )
    return "This suits companies whose profits don't show their potential yet. Dividends aren't counted."


def draw_grid(title, rows, columns, measure, corner, name):
    """The answer for other inputs. The one in the middle is the answer above, and a gain of 10% a year or more is tinted."""
    head = "".join(f'<th scope="col">{html.escape(name(column))}</th>' for column in columns)
    body = ""
    for i, row in enumerate(rows):
        cells = ""
        for j, column in enumerate(columns):
            found = round(measure(row, column), 2) + 0.0  # as it is shown, so that no 10% is without its green
            tone = " ".join(part for part, applies in (("good", found >= .1), ("down", found < 0), ("now", i == j == 2)) if applies)
            cells += f'<td{f""" class="{tone}\"""" if tone else ""}>{f"{found:+.0%}" if found else "0%"}</td>'.replace("-", "\u2212")
        body += f'<tr><th scope="row">{row:.1%}</th>{cells}</tr>'
    st.html(f'<h3 class="calc-title">{html.escape(title)}</h3><table class="calc-grid"><thead><tr><th scope="col">{corner}</th>{head}</tr></thead><tbody>{body}</tbody></table>'
            '<p class="tl-note" style="margin-top: .6rem">The framed cell is your answer. A green cell is 10% a year or more.</p>')


def draw_returns():
    this_year = datetime.date.today().year
    start = pd.DataFrame({
        "Date": [datetime.date(this_year - 3, 1, 15), datetime.date(this_year - 2, 6, 1), datetime.date(this_year - 1, 9, 1)],
        "Amount": [5000.0, 2500.0, -1000.0],
    })
    with st.container(key="calc"):
        inputs, answer = st.container(key="calc_flows"), st.container(key="calc_answer")
    with inputs:
        rows = st.data_editor(
            start, num_rows="dynamic", hide_index=True, key="return_flows",
            column_config={
                "Date": st.column_config.DateColumn(format="MMM D, YYYY", required=True, max_value=datetime.date.today()),
                "Amount": st.column_config.NumberColumn(format=f"{country_choice.current().sign}%,.2f", required=True, help="Positive for money you put in, negative for money you took out"),
            },
        )
        today = st.number_input(f"Worth Today ({country_choice.current().sign})", 0.0, 1e10, 8200.0, 100.0, key="return_today")
        st.html('<p class="tl-note">Money in is a positive number, money out a negative one. Nothing you type is saved.</p>')
    title = "Your Real Yearly Return"
    rows = rows.dropna()
    flows = pd.Series(-rows["Amount"].to_numpy(dtype=float), index=pd.to_datetime(rows["Date"])).groupby(level=0).sum()
    now = pd.Timestamp.now().normalize()
    final = pd.concat([flows, pd.Series([today], index=[now])])
    try:
        rate = valuation.money_weighted_return(final)
    except ValueError as error:
        result(answer, title, "Not enough to go on", str(error))
        return
    if rate is None:
        result(answer, title, "No single answer", "These amounts don't have one yearly return. Check the signs and dates.")
        return
    put_in = float(rows["Amount"].sum())
    gain = today - put_in
    monthly = data.load("monthly")
    market = None
    if data.benchmark() in monthly:
        latest = data.load("funds")[data.benchmark()].dropna().iloc[-1:]
        prices = pd.concat([monthly[data.benchmark()].dropna(), latest]).sort_index()
        market = valuation.grown_like(final, prices)
    body, bars = f"You put in {_exact(put_in)} after withdrawals and {'gained' if gain >= 0 else 'lost'} {_exact(abs(gain))}.", ()
    if market is not None:
        gap = today - market
        body += f" With the same deposits in SPY you'd have {_exact(market)}, so you're {_exact(abs(gap))} {'ahead' if gap >= 0 else 'behind'}."
        bars = [("Yours Today", today, _exact(today)), ("Same in SPY", market, _exact(market))]
    else:
        body += " Your first deposit is too old to compare with SPY here."
    result(answer, title, f"{rate:+.1%} a year", data.words(body), [(data.words(name), amount, text) for name, amount, text in bars])
    return data.words("This is the money-weighted return, called XIRR in spreadsheets: it counts when each amount went in or out. SPY uses month-end prices with dividends, before taxes and fees.")


ASKED = {  # what each of them answers
    REVERSE: "How fast must a company grow to be worth its price?", EARNINGS: "What could a share be worth if its earnings keep growing?",
    MARGINS: "What could a company be worth once its profit is normal?", RETURNS: "What did your own money really earn each year?",
}
WORDS = {
    REVERSE: [("Free Cash Flow", "The cash left over after running the business and paying for equipment"), ("Market Value", "What all the company's shares cost together"), ("Later Growth", "How fast cash flow grows in every year after the fast ones")],
    EARNINGS: [("Earnings per Share", "The profit that belongs to one share"), ("P/E", blocks.explain("P/E"))],
    MARGINS: [("Net Margin", blocks.explain("Net Margin")), ("P/E", blocks.explain("P/E")), ("New Shares", "How many shares the company adds in a year, below zero if it buys some back")],
    RETURNS: [("Yearly Return", "The steady yearly gain that would have turned your deposits into what they are worth today")],
}


def draw_calculators(colors):
    draw_style(colors)
    table = data.scan_table()
    top = st.container()
    with st.container(key="tl_tabs"):
        choice = st.segmented_control("Calculator", [REVERSE, EARNINGS, MARGINS, RETURNS], default=REVERSE, required=True, key="calculator", label_visibility="collapsed")
    with top:
        tool_look.head("Calculators", ASKED[choice])
    with blocks.block("sum"):
        note = draw_reverse(table, colors) if choice == REVERSE else draw_earnings(table) if choice == EARNINGS else draw_margins(table) if choice == MARGINS else draw_returns()
        if choice != RETURNS:
            note = f"{note or ''} These are what-if sums, not forecasts. Small changes to the inputs move the answer a lot.".strip()
        st.html(f'<p class="tl-note">{html.escape(note or "")}</p>')
        blocks.words(WORDS[choice])
