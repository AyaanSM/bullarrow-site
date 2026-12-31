"""The Compare page: stocks side by side. Its other tabs are returns_view.py and years_view.py."""

import collections
import html
import math
import re
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import indian_markets
import live_marks
import scan_engine as scans
import tool_data as data
import tool_look
from portfolio_health import short_name

MOST = 10
OTHER_BUSINESS = 20
LIKE_SIZE = 100  # times larger or smaller. Beyond it, a company of the same industry says little about this one
ENOUGH = 3  # competitors of the same industry, so that no other business has to stand in
START = {"us": ["AAPL", "MSFT", "GOOGL"], "in": ["TCS.NS", "INFY.NS", "HCLTECH.NS"]}
# Metric: whether lower is better. None means neither, so nothing is marked.
GLANCE = "At a Glance"
SECTIONS = {
    GLANCE: {"Market Cap": None, "Forward P/E": True, "Revenue Growth": False, "Net Margin": False, "Return on Equity": False,
             "Debt to Equity": True, "1-Year Return": False, "Dividend Yield": False},
    "Valuation": {"Market Cap": None, "Forward P/E": True, "P/E": True, "PEG": True, "Price to Book": True,
                  "Price to Sales": True, "EV to EBITDA": True, "Free Cash Flow Yield": False, "Dividend Yield": False},
    "Profitability": {"Return on Equity": False, "ROCE": False, "Gross Margin": False, "Operating Margin": False,
                      "Net Margin": False, "Piotroski Score": False},
    "Growth": {"Revenue Growth": False, "Profit Growth": False, "3-Year Sales Growth": False, "5-Year Sales Growth": False,
               "10-Year Sales Growth": False, "5-Year Profit Growth": False},
    "Finances": {"Debt to Equity": True, "Current Ratio": False, "1-Year Debt Change": True, "3-Year Share Change": True, "Red Flags": True},
    "Performance": {"1-Month Return": False, "3-Month Return": False, "1-Year Return": False, "5-Year Return": False,
                    "Below 52-Week High": True, "Strength": False, "Volatility": True, "Beta": None},
    "Owners": {"Insider Ownership": None, "Institutional Ownership": None, "Short Interest": True},
}
MULTIPLES = {"Forward P/E", "P/E", "PEG", "Price to Book", "Price to Sales", "EV to EBITDA", "Debt to Equity"}


# Words that say nothing about what a company makes
EMPTY = set("""the and for with from that this its are was has have which also company companies inc corporation corp american based headquartered founded united states public publicly
traded multinational through other including products services provides largest world worldwide city new york california texas massachusetts illinois holdings group well more than
operates operating business known name formerly one major""".split())
ALIKE = 12  # how much a shared description counts against a difference in size


def _stems(text):
    return {re.sub(r"(ies|es|s|ing|ed)$", "", word) for word in re.findall(r"[a-z]{4,}", text.lower()) if word not in EMPTY}


@st.cache_resource(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _described(modified, code):
    """{ticker: {word: how rare it is}} from what Wikipedia says about each company. Words in one description only, or in a tenth of them, tell nothing."""
    about = data.load("about", countries.named(code))
    if about.empty:
        return {}
    words = {row.ticker: _stems(str(row.text)) - _stems(str(row.title)) for row in about.itertuples()}
    known = collections.Counter(word for found in words.values() for word in found)
    return {ticker: {word: math.log(len(words) / known[word]) ** 2 for word in found if 1 < known[word] < len(words) / 10} for ticker, found in words.items()}


def alike(ticker, others, words):
    """How much of what a company does it shares with each of the others, from 0 to 1. 0 where nothing is known. words is _described."""
    own = words.get(ticker, {})
    def share(other):
        theirs = words.get(other, {})
        both = sum(own[word] for word in own.keys() & theirs.keys())
        return both and both / math.sqrt(sum(own.values()) * sum(theirs.values()))
    return np.array([share(other) for other in others], dtype=float)


def closest_peers(table, ticker, count):
    """The companies most like this one in business and size, closest first. An industry can be wide: Yahoo puts makers of
    fuel cells and of household batteries in one, so companies that are described in the same words count as closer.

    With ENOUGH companies of the same industry and of LIKE_SIZE, only those count, even if they are fewer than asked for.
    Otherwise others of the sector join, and one goes ahead of the same industry when it is OTHER_BUSINESS times closer in
    size. Without that, the peers of a giant in a small industry, such as Apple, would be companies a thousandth of its size.
    """
    stock = table.loc[ticker]
    industry = table["industry"].eq(stock["industry"]) if pd.notna(stock.get("industry")) else pd.Series(False, index=table.index)
    others = table[(industry | table["sector"].eq(stock["sector"])) & table["company"].ne(stock["company"]) & (table["marketCap"] > 0)]
    apart = np.abs(np.log(others["marketCap"] / stock["marketCap"]))
    same = apart[industry[others.index] & (apart <= np.log(LIKE_SIZE))]
    words = _described(data.modified("about"), country_choice.current().code)
    if len(same) >= ENOUGH:
        return (same - ALIKE * alike(ticker, same.index, words)).sort_values().head(count).index.tolist()
    distance = apart - ALIKE * alike(ticker, others.index, words) + np.where(industry[others.index], 0, np.log(OTHER_BUSINESS))
    return distance.sort_values().head(count).index.tolist()


def same_business(table, ticker):
    """Whether closest_peers finds enough companies of its own industry. If not, others of its sector stand in, and they aren't all its competitors."""
    stock = table.loc[ticker]
    if pd.isna(stock.get("industry")):
        return False
    others = table[table["industry"].eq(stock["industry"]) & table["company"].ne(stock["company"]) & (table["marketCap"] > 0)]
    return int((np.abs(np.log(others["marketCap"] / stock["marketCap"])) <= np.log(LIKE_SIZE)).sum()) >= ENOUGH


def _add_peers(table):
    chosen = st.session_state["compare"]
    room = MOST - len(chosen)
    peers = [t for t in closest_peers(table, chosen[0], MOST) if t not in chosen]
    st.session_state["compare"] = chosen + peers[:min(room, 4)]


def show(value, unit):
    if pd.isna(value):
        return "n/a"
    value = round(value, 2) + 0.0  # turns -0.0 into 0.0
    if unit == scans.PERCENT:
        return f"{round(value, 1) + 0.0:,.1f}%"
    if unit == scans.TIMES:
        return f"{value:.2f}x"
    if unit == scans.BILLIONS:
        return f"${value:,.1f}B" if country_choice.current() is countries.US else f"₹{countries.grouped(value, 0, countries.INDIA)} cr"
    return f"{value:.0f}" if unit in (scans.COUNT, scans.DAYS) else f"{value:,.1f}"


def best_of(name, values, lower):
    """The winning ticker, or None. A negative multiple means losses or negative equity, so it can't win."""
    usable = values[values > 0] if name in MULTIPLES else values
    usable = usable.dropna()
    if lower is None or len(usable) < 2 or usable.nunique() < 2:
        return None
    return usable.idxmin() if lower else usable.idxmax()


def side_by_side(table, tickers, section):
    rows, best = [], []
    known = data.metrics()
    for name, lower in SECTIONS[section].items():
        if name not in known:
            continue
        values = scans.in_units(table.loc[tickers], name)
        unit = scans.FIELDS[name].unit
        rows.append({"Metric": name, **{countries.short(t): show(values[t], unit) for t in tickers}, "Median": show(values.median(), unit)})
        best.append(best_of(name, values, lower))
    return pd.DataFrame(rows).set_index("Metric"), best


def draw_tabs(current, tickers):
    """The numbers and the returns of the same stocks are two pages, with the list carried from one to the other."""
    data.page_tabs(current, {"Key Numbers": ("Compare", {"stocks": ",".join(tickers)}), "Returns": ("Returns", {"hold": ",".join(tickers)})}
                   | ({"Over the Years": ("Over the Years", {"stocks": ",".join(tickers)})} if data.filed_tickers() else {}))


def _drop(key, ticker):
    st.session_state[key] = [other for other in st.session_state[key] if other != ticker]


def _add(key):
    picked = st.session_state[f"{key}_add"]
    st.session_state[f"{key}_add"] = None
    if picked and picked not in st.session_state[key] and len(st.session_state[key]) < MOST:
        st.session_state[key] = [*st.session_state[key], picked]


def draw_picks(key, known, label, what, more=None, most=MOST):
    """The picked stocks as buttons that take one away, and a box that adds one. The list itself is in the session under key.
    label writes a choice for the box, and more draws what stands behind it."""
    chosen = st.session_state[key]
    with st.container(key="cmp_picks"):
        if chosen:
            with st.container(key="cmp_chosen", horizontal=True, gap="small"):
                for ticker in chosen:
                    st.button(countries.short(ticker), icon=":material/close:", key=f"drop_{key}_{ticker}", on_click=_drop, args=(key, ticker), help=f"Take {countries.short(ticker)} off")
        with st.container(key="cmp_add", horizontal=True, gap="small", vertical_alignment="center"):
            st.selectbox(f"Add a {what}", known, index=None, key=f"{key}_add", on_change=_add, args=(key,), format_func=label, placeholder="Add a Stock" if len(chosen) < most else f"{most} are the most",
                         label_visibility="collapsed", disabled=len(chosen) >= most)
            if more:
                more()
    return chosen


def draw_style(c):
    """For both pages of Compare."""
    tool_look.draw_styles(c)
    st.html(f"""<style>
    .st-key-cmp_picks {{display: flex; flex-flow: row wrap; gap: .6rem 1rem; align-items: center;}} .st-key-cmp_picks > * {{width: auto;}}
    .st-key-cmp_chosen {{gap: .4rem;}} .st-key-cmp_chosen button {{min-height: 2.4rem; padding: 0 .8rem 0 .55rem; border-radius: 10px; background: {c["panel"]}; border-color: {c["line"]};}}
    .st-key-cmp_chosen button p {{font-weight: 600;}} .st-key-cmp_chosen button :is(.icon, [data-testid="stIconMaterial"]) {{color: {c["muted"]}; font-size: 1rem;}}
    .st-key-cmp_picks > :last-child {{flex: 1 1 22rem;}} .st-key-cmp_add {{flex-wrap: nowrap;}} .st-key-cmp_add > :first-child {{flex: 0 1 19rem; min-width: 0;}} .st-key-cmp_add .button p {{white-space: nowrap;}}
    .st-key-tl_pills_period button {{padding-inline: .8rem;}} @media (max-width: 640px) {{[class*="st-key-block_"] div.st-key-tl_pills_period {{margin-right: 0 !important; width: 100% !important;}} .st-key-tl_pills_period [data-testid="stButtonGroup"] > div {{display: grid !important; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: .25rem; padding-right: 0 !important; mask-image: none !important;}} .st-key-tl_pills_period button {{padding-inline: 0; justify-content: center;}} .st-key-cmp_add :is(select, .finder) {{height: 2.75rem; min-height: 2.75rem;}}}}
    .cmp-best {{margin: 0 0 .9rem;}} .cmp-best :is(h2, p) {{margin: 0;}}
    /* The numbers side by side. The bar under a number is its size within the row */
    .cmp {{overflow-x: auto; scrollbar-width: none; border-top: 1px solid {c["line"]};}} .cmp table {{width: 100%; min-width: calc(13rem + var(--n) * 9.5rem); table-layout: fixed; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: var(--table);}}
    .cmp :is(th, td) {{text-align: left; font-weight: 400; padding: .6rem 1.1rem .65rem; border-bottom: 1px solid {c["line"]}; vertical-align: top; min-width: 9rem; line-height: 1.35;}} .cmp :is(td, thead th:not(:first-child)) {{border-left: 1px solid {c["line"]};}}
    .cmp tr > :first-child {{position: sticky; left: 0; z-index: 1; background: {c["surface"]}; padding-left: 0; width: 13rem; min-width: 11rem;}} .cmp tbody th small {{display: block; font-size: var(--small); color: {c["muted"]};}}
    .cmp tbody tr:last-child > * {{border-bottom: 0;}}
    .cmp thead a {{display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: .6rem; align-items: center; color: {c["ink"]}; text-decoration: none;}} .cmp thead a:hover b {{text-decoration: underline; text-underline-offset: 3px;}}
    .cmp thead a > .logo {{grid-row: span 2; width: 34px; height: 34px; margin: 0; border-radius: 8px;}} .cmp thead b {{font-size: var(--block-title); font-weight: 600; line-height: 1.2;}} .cmp thead b, .cmp thead i {{grid-column: 2;}}
    .cmp thead i {{font-style: normal; font-size: var(--small); color: {c["muted"]}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
    .cmp-price {{display: flex; flex-wrap: wrap; gap: 0 .5rem; margin-top: .45rem; font-weight: 500;}}
    .cmp-bar {{display: block; height: 5px; border-radius: 3px; margin: .4rem 0 0 var(--from); width: var(--w); min-width: 3px; background: {c["bars"]};}} .cmp-top {{font-weight: 600; color: {c["up"]};}} .cmp-top .cmp-bar {{background: {c["up"]};}}
    .cmp-zero {{position: relative;}} .cmp-zero::before {{content: ""; position: absolute; top: -3px; bottom: -3px; left: var(--zero); width: 1px; background: {c["muted"]};}} .cmp-zero .cmp-bar {{margin-top: .4rem;}} .cmp-below {{background: {c["bad"]} !important;}} .cmp thead .cmp-middle {{width: 7.5rem;}} .cmp-none, .cmp .cmp-middle {{color: {c["muted"]};}} .cmp-up {{color: {c["up"]};}} .cmp-down {{color: #cf2b2b;}}
    @media (max-width: 640px) {{
      .st-key-block_numbers .stDataFrame table {{table-layout: fixed; width: 100% !important; min-width: 0 !important;}} .st-key-block_numbers .stDataFrame :is(th, td) {{padding-left: .25rem !important; padding-right: .3rem !important; white-space: normal !important; min-width: 0 !important; width: auto !important; font-size: var(--small);}} .st-key-block_numbers .stDataFrame :is(th, td):first-child {{width: 24% !important;}}
      .st-key-cmp_picks > * {{width: 100%; flex: 0 0 auto !important;}} .st-key-cmp_chosen {{flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none;}} .st-key-cmp_chosen > * {{flex: none;}} .st-key-cmp_chosen button {{min-height: 2.75rem;}}
      .st-key-cmp_add > * {{flex: 1 1 0 !important; min-width: 0;}} .st-key-cmp_add select {{text-overflow: ellipsis;}} .st-key-cmp_add :is(.finder, .button, select) {{min-height: 2.75rem;}}
      /* A row's name stands above its numbers, so that three stocks fit */
      .cmp {{margin: 0 -1rem; padding: 0 1rem;}} .cmp table, .cmp thead, .cmp tbody {{display: block; width: 100%; min-width: calc(var(--n) * 6.2rem);}} .cmp tr {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); border-bottom: 1px solid {c["line"]}; padding: .5rem 0 .6rem;}}
      .cmp :is(th, td) {{border: 0 !important; padding: 0 .5rem 0 0; min-width: 0;}} .cmp tbody th {{grid-column: 1 / -1; width: auto !important; min-width: 0 !important; justify-self: start; color: {c["muted"]}; font-size: var(--small); padding-bottom: .2rem;}}
      .cmp thead th:first-child, .cmp .cmp-middle {{display: none;}} .cmp tbody th {{display: flex; gap: .5rem; align-items: baseline; justify-self: stretch !important; color: {c["ink"]} !important; font-weight: 500 !important;}} .cmp thead a {{grid-template-columns: minmax(0, 1fr); row-gap: .3rem;}} .cmp thead a > * {{grid-column: 1 !important; grid-row: auto !important;}}
      .cmp-price {{margin-top: .2rem; flex-direction: column;}} .cmp-bar {{max-width: 100%;}} .cmp tbody tr:last-child {{border-bottom: 0;}}
    }}
    </style>""")


def matrix_html(table, tickers, section):
    """The numbers of one section as a table with a column for each stock, and how many rows each of them leads."""
    known, rows, best = data.metrics(), [], []
    for name, lower in SECTIONS[section].items():
        if name not in known:
            continue
        values, unit = scans.in_units(table.loc[tickers], name), scans.FIELDS[name].unit
        write = data.stock_view.dollars if name == "Market Cap" else lambda value, unit=unit: show(value, unit)
        shown = table.loc[tickers, "marketCap"] if name == "Market Cap" else values
        first, most = best_of(name, values, lower), values.max()
        if first is not None and (values.round(2) == round(values[first], 2)).sum() > 1:  # a tie has no winner
            first = None
        best.append(first)
        cells = ""
        for ticker in tickers:
            if pd.isna(values[ticker]):
                cells += '<td class="cmp-none">n/a</td>'
                continue
            low, wide = min(values.min(), 0), max(most, 0) - min(values.min(), 0)
            bar = f'<i class="cmp-bar{" cmp-below" if values[ticker] < 0 else ""}" style="--w: {abs(values[ticker]) / wide:.0%}; --from: {(min(values[ticker], 0) - low) / wide:.0%}"></i>' if len(tickers) > 1 and wide > 0 else ""
            if bar and low < 0:
                bar = f'<span class="cmp-zero" style="display: block; --zero: {-low / wide:.0%}">{bar}</span>'
            cells += f'<td{" class=cmp-top" if ticker == first else ""}>{html.escape(write(shown[ticker]))}{bar}</td>'
        middle = html.escape(write(shown.median())) if len(tickers) > 2 and shown.notna().any() else ""
        rows.append(f'<tr><th scope="row">{html.escape(data.words(name))}<small>{"Size only, no winner" if name == "Market Cap" else "No winner" if lower is None else "Lower is better" if lower else "Higher is better"}</small></th>{cells}{f"""<td class="cmp-middle">{middle}</td>""" if len(tickers) > 2 else ""}</tr>')
    heads = ""
    for ticker in tickers:
        row = table.loc[ticker]
        move = row["return1d"] if "return1d" in row and pd.notna(row["return1d"]) else None
        tone = "" if move is None or abs(move) < .0005 else " cmp-up" if move > 0 else " cmp-down"
        price = countries.exact(row["price"], country_choice.current(), 2) if pd.notna(row["price"]) else "n/a"
        today = f'<span class="{tone.strip()}"{live_marks.move(ticker)}>{"" if abs(move) < .0005 else "+" if move > 0 else chr(0x2212)}{abs(move):.1%}</span>' if move is not None else ""
        heads += (f'<th scope="col"><a href="stock?stock={quote(ticker)}" target="_self"><b>{html.escape(countries.short(ticker))}</b><i>{html.escape(short_name(row["company"]))}</i></a>'
                  f'<div class="cmp-price"><span{live_marks.price(ticker)}>{price}</span>{today}</div></th>')
    middle = '<th scope="col" class="cmp-middle">Median</th>' if len(tickers) > 2 else ""
    return f'<div class="cmp" style="--n: {len(tickers)}"><table><thead><tr><th></th>{heads}{middle}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>', best


def leaders(best, tickers):
    """Who has the best value on how many rows, in one sentence as HTML."""
    counted = [(ticker, best.count(ticker)) for ticker in tickers if ticker in best]
    if not counted:
        return ""
    counted.sort(key=lambda pair: -pair[1])
    judged = sum(count for _, count in counted)
    (first, most), *rest = counted
    others = ", ".join(f"{html.escape(countries.short(ticker))} on {count}" for ticker, count in rest)
    return f'<header class="cmp-best"><h2 class="block-title">{html.escape(countries.short(first))} Leads on {most} of {judged} Numbers</h2><p class="block-note">{f"{others}. " if others else ""}Green marks the best value in a row.</p></header>'


def draw_compare(colors):
    draw_style(colors)
    table, kept = data.scan_table(), country_choice.stored("kept_compare")
    if "compare" in st.session_state and not set(st.session_state["compare"]) <= set(table.index):  # from another country
        del st.session_state["compare"]
    funds = data.load("fund_list")  # a fund has no numbers to compare, but comes along from the Returns tab
    unknown = data.unknown_in("stocks", {*table.index, *(funds["ticker"] if len(funds) else indian_markets.FUNDS)})
    if "compare" not in st.session_state:
        asked = st.query_params.get("stocks", "").upper().split(",")
        saved = st.session_state.get(kept, START[country_choice.current().code])
        st.session_state["compare"] = [t for t in (dict.fromkeys(asked) if any(asked) else saved) if t in table.index][:MOST]
    tool_look.head("Compare", "Up to ten stocks side by side, and which is best on each number.")
    draw_tabs("Key Numbers", st.session_state["compare"])
    with blocks.block("table"):
        data.say_unknown(unknown)
        chosen = st.session_state["compare"]

        def similar():
            st.button("Add Similar", icon=":material/add:", key="cmp_similar", on_click=_add_peers, args=(table,), disabled=not chosen or len(chosen) >= MOST,
                      help=f"Adds companies from {countries.short(chosen[0])}'s industry that are closest in size" if chosen else None)

        tickers = draw_picks("compare", sorted(table.index), data.name_of(), "Stock", similar)
        if not tickers:
            st.info("Pick at least one stock to start.")
            return
        st.session_state[kept] = tickers
        st.query_params["stocks"] = ",".join(tickers)
        sections = [name for name, metrics in SECTIONS.items() if set(metrics) & set(data.metrics())]
        with st.container(key="tl_pills_section"):
            section = st.segmented_control("Numbers", sections, default=GLANCE, required=True, key="compare_section", label_visibility="collapsed")
        shown, best = matrix_html(table, tickers, section)
        st.html(leaders(best, tickers) + shown)
        st.html('<p class="tl-note">A bar shows the size of a number, red if it is below zero. A low P/E or a high yield can also mean trouble, and debt lifts Return on Equity. To share this list, copy the page\'s address.</p>')
        data.explain([name for name in SECTIONS[section] if name in data.metrics()])
        export = pd.concat([side_by_side(table, tickers, name)[0].assign(Section=name) for name in sections if name != GLANCE])
        st.download_button("Download All Numbers", export.to_csv().encode("utf-8-sig"), "bullarrow-comparison.csv", "text/csv", icon=":material/download:")
