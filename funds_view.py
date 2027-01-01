"""The Funds page: popular ETFs and mutual funds, ready-made searches, and which funds hold a stock."""

import html
import re

import pandas as pd
import streamlit as st

import blocks
import countries
import fund_report_view as reports
import fund_words
import funds_engine as funds
import look
import market_names
import market_page
import research_view as research
import site_chart
import story_view
import tables
import tool_data as data
import tool_look

KINDS = {"ETFs": "ETF", "Mutual Funds": "Mutual Fund", "Both Kinds": None}  # ETFs first, because many mutual funds are the same fund a second time
ROWS = 12  # of the list before a button brings more
CHART_HEIGHT = 300


@st.cache_data(show_spinner=False)
def _measured(modified, reports_modified):
    return reports.with_fees(funds.measure(data.load("fund_list"), data.load("funds"), data.load("fund_monthly"), data.load("fund_holdings")))


def draw_style(c):
    tool_look.draw_styles(c)
    st.html(f"""<style>
    .st-key-fund_choose {{flex-wrap: nowrap;}} .st-key-fund_choose > * {{flex: 1 1 0 !important; min-width: 0; max-width: 21rem;}} .st-key-fund_choose > :first-child {{flex-grow: .72 !important;}} .st-key-fund_choose select {{text-overflow: ellipsis;}}
    .fund-count {{margin: -.7rem 0 0; font-size: var(--text); line-height: 1.5;}} .fund-count b {{font-weight: 600;}} .fund-count i {{font-style: normal; font-weight: 600; color: {c["up"]};}}
    .st-key-fund_list .stDataFrame table.two td:first-child {{white-space: normal; min-width: 17rem;}} .st-key-fund_list .stDataFrame table.two td:first-child b {{display: block; line-height: 1.3;}}
    .st-key-fund_list .stDataFrame table.two td:first-child small {{max-width: 24rem;}} .st-key-fund_list .stDataFrame table.two td:first-child b::after {{content: "\\203A"; margin-left: .4rem; color: {c["accent"]};}} .st-key-fund_list .stDataFrame table.two td {{height: 3.2rem !important;}}
    .fund-facts {{display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 1rem 1.2rem; margin: 0 !important; padding: 0 !important;}}
    .fund-facts dt {{font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.4;}} .fund-facts dd {{margin: 0 !important; font-size: var(--block-title); font-weight: 600; font-variant-numeric: tabular-nums; line-height: 1.4;}}
    .fund-facts dd small {{display: block; font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.35;}}
    [data-testid="stMain"] .st-key-block_list h2.block-title {{text-wrap: balance;}} [data-testid="stMain"]:has(.fund-facts) :is(.block-title, .page-lead) {{text-wrap: balance;}} .fund-title {{margin: .3rem 0 0; font-size: var(--text); font-weight: 600;}}
    .fund-parts {{list-style: none !important; margin: 0 !important; padding: 0 !important; font-variant-numeric: tabular-nums; font-size: var(--table);}}
    .fund-parts li {{display: grid; grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) 3.6rem; gap: .9rem; align-items: center; margin: 0 !important; padding: 0 !important; min-height: 2.6rem; border-top: 1px solid {c["line"]};}} .fund-parts li:first-child {{border-top: 0;}}
    :is(.st-key-back_link, .st-key-block_facts, .st-key-block_holds) [data-testid="stPageLink"] a {{padding-left: 0 !important;}} .st-key-fund_choose .finder input {{padding-right: 1.8rem; text-overflow: ellipsis;}}
    .fund-parts li > :first-child {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.8;}} .fund-parts a {{color: {c["ink"]}; text-decoration: none;}} .fund-parts a:hover {{text-decoration: underline; text-underline-offset: 3px;}}
    .fund-parts i {{display: block; height: 8px; border-radius: 4px; width: var(--w); min-width: 3px; background: {c["mark"]};}} .fund-parts b {{font-weight: 500; text-align: right;}}
    .fund-words {{margin: 0 0 12px !important; display: grid; gap: 6px; font-size: var(--small);}} .fund-words dt {{display: inline; font-weight: 600;}} .fund-words dt::after {{content: ": ";}} .fund-words dd {{display: inline; margin: 0 !important; color: {c["muted"]};}}
    @media (max-width: 900px) {{.fund-facts {{grid-template-columns: repeat(3, minmax(0, 1fr));}}}} @media (max-width: 640px) {{.of-market .fund-facts {{grid-template-columns: 1fr 1fr; gap: .7rem 1.2rem;}}}}
    @media (max-width: 640px) {{
      .st-key-fund_choose :is(select, .finder) {{height: 2.75rem; min-height: 2.75rem;}} .fund-parts li {{grid-template-columns: minmax(0, 1fr) auto; gap: .1rem .6rem; padding: .35rem 0 .5rem !important;}} .fund-parts i {{grid-row: 2; grid-column: 1 / -1; height: 5px;}}
      .fund-facts {{gap: .9rem .5rem; grid-template-columns: minmax(0, 1fr) minmax(0, 1.11fr) minmax(0, 1fr);}} .fund-facts small {{white-space: nowrap;}}
      /* A fund's name has a line of its own, and its numbers stand below it. The fund's page has the two that don't fit */
      .st-key-fund_list .stDataFrame table.two, .st-key-fund_list .stDataFrame table.two :is(thead, tbody) {{display: block; width: 100%; min-width: 0;}}
      .st-key-fund_list .stDataFrame table.two tr {{display: grid; grid-template-columns: var(--fund-columns, .88fr 1.1fr 1.1fr 1.1fr .95fr); border-bottom: 1px solid {c["line"]};}}
      .st-key-fund_list .stDataFrame table.two tr {{padding: 0 .3rem;}} .st-key-fund_list .stDataFrame table.two tr:has(td[style*="background"]) {{background: {c["panel"]};}}
      .st-key-fund_list .stDataFrame table.two :is(th, td) {{height: auto !important; min-width: 0 !important; max-width: none !important; width: auto !important; border: 0 !important; padding: 0 .2rem !important; text-align: right; background: none; white-space: normal; position: static;}} .st-key-fund_list .stDataFrame table.two td:first-child {{position: relative;}}
      .st-key-fund_list .stDataFrame table.two :is(th, td):first-child {{grid-row: 1; grid-column: 1 / -1; padding: .45rem .2rem .15rem !important; text-align: left;}} .st-key-fund_list .stDataFrame table.two thead th:first-child {{display: none;}} .st-key-fund_list .stDataFrame table.two :is(th, td):not(:first-child) {{grid-row: 2; padding-bottom: .45rem !important;}} .st-key-fund_list .stDataFrame table.two thead th {{padding-top: .45rem !important;}}
      .st-key-fund_list .stDataFrame table.two :is(th, td):nth-last-child(-n + 2) {{display: none;}}
      .st-key-fund_list .stDataFrame table.two td:first-child b {{display: inline !important;}} .st-key-fund_list .stDataFrame table.two td:first-child small {{display: block; margin: 0;}}
      .st-key-fund_list .stDataFrame table.two thead {{position: sticky; top: 0;}} .st-key-fund_list .stDataFrame table.two thead tr {{align-items: end; background: {c["surface"]};}}
    }}
    @media (max-width: 380px) {{.fund-facts small {{white-space: normal !important;}}}}
    </style>""")


def open_fund(ticker):
    st.query_params.from_dict({"fund": ticker})


def fund_table(table, base, key, extra=None, both=False):
    """The funds as a list. A click on a name opens that fund. base is SPY's row, and long returns that beat it are green."""
    percent = lambda column, digits=1: (table[column] * 100).round(digits)
    number = st.column_config.NumberColumn
    shown = pd.DataFrame({
        "Fund": table["name"], **(extra or {}),
        "Yearly Cost": percent("expenseRatio", 3), "1 Year": percent("return1y"), "5 Years": percent("return5y"), "10 Years": percent("return10y"),
        "Worst Fall": percent("worstFall"), "Dividend Yield": percent("yield"), "Size": table["assets"] / 1e9,
        "About": [", ".join(part for part in (row.ticker, row.kind if both else None, "the S&P 500 Itself" if row.ticker == base["ticker"] else plain(row.category)) if isinstance(part, str)) for row in table.itertuples()],
    })
    tickers = table["ticker"].tolist()

    def follow():
        row = tables.opened(st.session_state[key])
        if row is not None and row < len(tickers):
            open_fund(tickers[row])

    ahead = f"color: {look.LIGHT['up']}; font-weight: 600"
    best = {"1 Year": round(base["return1y"] * 100, 1), "5 Years": round(base["return5y"] * 100, 1), "10 Years": round(base["return10y"] * 100, 1)}
    styled = shown.style.apply(lambda column: [ahead if value > best[column.name] else "" for value in column], subset=list(best))
    styled = styled.apply(lambda row: [f"background-color: {look.LIGHT['panel']}" if row["About"].startswith(f"{base['ticker']},") else ""] * len(row), axis=1)
    with st.container(key="fund_list"):
        tables.draw(
            styled, hide_index=True, placeholder="n/a", key=key, on_select=follow, selection_mode="single-cell", under={"Fund": "About"}, first=ROWS,
            height=36 * (min(len(shown), ROWS) + 1) + 3, column_config={
                "Fund": st.column_config.TextColumn(width=250), "In the Fund": number(format="%.1f%%", help="Share of the fund in this stock"),
                "1 Year": number(format="%+.1f%%", help="Total return"), "5 Years": number(format="%+.1f%%", help="Return per year"),
                "10 Years": number(format="%+.1f%%", help="Return per year"),
                "Worst Fall": number(format="%.0f%%", help="Largest drop between month-ends in five years"),
                "Yearly Cost": number(format="%.2f%%", help="Yearly fee, already taken out of the returns"),
                "Dividend Yield": number(format="%.1f%%", help="Payouts over the past year"), "Size": number(format="$%,.0fB"),
            },
        )


def parts_html(parts, most):
    """Shares of a fund as rows with a bar. parts are (name as HTML, share), and most is the share of a full bar."""
    return '<ul class="fund-parts">' + "".join(f'<li><span>{name}</span><i style="--w: {share / most:.0%}"></i><b>{share:.1%}</b></li>' for name, share in parts) + "</ul>"


def _holding(ticker, companies):
    """A holding's name as a link. A second kind of a company's shares leads to the one that has a page."""
    if (page := reports.SAME_COMPANY.get(ticker, ticker)) not in companies:
        return html.escape(ticker)
    return research.link(page, companies[page]) + (f" ({html.escape(ticker)})" if page != ticker else "")


def write(value, form):
    return format(value, form).replace("-", "\u2212") if pd.notna(value) else "n/a"


MARKETS = {  # what a fund is held against: its name, its name in a sentence, what it means
    "SPY": ("S&P 500", "the S&P 500", "The 500 largest US companies together, measured with the fund SPY"),
    "AGG": ("US Bonds", "US Bonds", "Thousands of safer US bonds from the government, companies and mortgages, measured with the fund AGG"),
}


def held_against(ticker):
    """The fund that a page compares with: SPY, or AGG for a fund of bonds."""
    kinds = found[1]["kinds"] if (found := reports.of(ticker)) else {}
    bonds = sum(share for kind, share in kinds.items() if "Bonds" in kind or "Loans" in kind) >= .5 or re.search(r"\b(?:bond|duration|fixed income|short[- ]term|ultra[- ]short)\b", data.fund_names().get(ticker, ""), re.IGNORECASE)
    return "AGG" if kinds and kinds.get("Stocks", 0) < reports.SOME and bonds else "SPY"


def verdict(row, base, until=""):
    """The fund's cost and its long return beside its market's, in one sentence as HTML."""
    market = html.escape(MARKETS[base["ticker"]][1])
    cost, name = row["expenseRatio"], html.escape(row["ticker"])
    said = f"It costs ${cost * 10_000:,.0f} a year on every $10,000." if pd.notna(cost) else ""
    years, column = (5, "return5y") if pd.notna(row["return5y"]) else (1, "return1y")
    if row["ticker"] == base["ticker"] or pd.isna(row[column]):
        return f'<h2 class="block-title">{name} Follows {market}</h2><p class="block-note">{said}</p>' if row["ticker"] == base["ticker"] else f'<p class="block-note">{said}</p>'
    gap = round(row[column] * 100, 1) - round(base[column] * 100, 1)
    over = "over 5 Years" if years == 5 else "in the Past Year"
    against = f"Kept Up with {market} {over}" if abs(gap) < .15 else f"{'Beat' if gap > 0 else 'Trailed'} {market} {over}"
    deeper = row["worstFall"] - base["worstFall"] if years == 5 else 0  # both below zero
    against += f", with a {'Deeper' if deeper < 0 else 'Smaller'} Fall" if abs(deeper) >= .03 else ""
    both = lambda column: f"{write(row[column], '.1%')} a year, {market} {write(base[column], '.1%')}"
    said = [f"It made {both(column) if years == 5 else both(column).replace(' a year', '')}{until}."] if abs(gap) >= .05 else []
    if years == 5 and pd.notna(row["return10y"]):
        long = round(row["return10y"] * 100, 1) - round(base["return10y"] * 100, 1)
        said.append("Over 10 years it kept up." if abs(long) < .05 and said else "Over 10 years it kept up too." if abs(long) < .05 else f"Over 10 years it made {both('return10y')}.")
    return f'<h2 class="block-title">{name} {against}</h2><p class="block-note">{" ".join(said)}</p>'


def draw_story(story, ticker, market, colors, figures):
    """The five years of $10,000 on the chart, with the days on which it moved a lot, and its tools."""
    dark = site_chart._dark(colors)
    story_view.draw_style(colors, dark)
    with st.container(key="story_box"):
        story_view.draw_market(story, strip=figures)
        with st.container(key="chart_alone"):  # out of sight, for its tools
            site_chart.stock(ticker, colors, "fund_chart", height=CHART_HEIGHT, store="stock", start={"indicators": []}, grow=True)
    story_view.draw_script()


def draw_growth(row, base, colors, monthly=None):
    """What $10,000 became in the fund and in its market, with dividends, as in the headline."""
    names = list(dict.fromkeys([row["ticker"], base["ticker"]]))
    monthly = (data.load("fund_monthly") if monthly is None else monthly)[names].dropna().iloc[-61:]  # five years of month-ends and the one they start from
    if len(monthly) < 13:
        return
    years = round((monthly.index[-1] - monthly.index[0]).days / 365.25)
    st.html(f'<h3 class="fund-title">What $10,000 Became in {years} {"Year" if years == 1 else "Years"}</h3>')
    tool_look.growth_chart((monthly / monthly.iloc[0] * 10_000).rename(columns={base["ticker"]: MARKETS[base["ticker"]][0]} if row["ticker"] != base["ticker"] else {}), colors, "fund_growth", height=CHART_HEIGHT, names_above=True)


PLAIN = {
    "Large Blend": "Mostly Large US Companies", "Large Value": "Large US Companies That Look Cheap", "Large Growth": "Large US Companies That Grow Fast", "Mid-Cap Blend": "Mid-Size US Companies",
    "Mid-Cap Growth": "Mid-Size US Companies That Grow Fast", "Small Blend": "Small US Companies", "Small Value": "Small US Companies That Look Cheap", "Foreign Large Blend": "Companies outside the USA",
    "Global Large-Stock Blend": "Companies of the Whole World", "Diversified Emerging Mkts": "Emerging Markets", "Intermediate Core Bond": "US Bonds", "Long Government": "Long US Government Bonds",
    "Ultrashort Bond": "Very Short Bonds", "Global Bond-USD Hedged": "Bonds outside the USA", "Commodities Focused": "Gold and Other Commodities", "Derivative Income": "Stocks and Options for Income",
    "Digital Assets": "Cryptocurrency", "Financial": "Banks and Insurers", "Health": "Health Care", "Equity Energy": "Oil, Gas and Energy", "Consumer Cyclical": "Cars, Shops and Travel", "Consumer Defensive": "Food and Household Goods",
    "Communications": "Media and Telecom", "Natural Resources": "Raw Materials",
}


def plain(category):
    """What a fund holds, in plain words instead of its category's name."""
    return PLAIN.get(category, category)


SIZES = {"Large": "large companies", "Mid-Cap": "middle-sized companies", "Small": "small companies"}
STYLES = {"Blend": "a mix of cheap and fast-growing ones", "Value": "those that look cheap", "Growth": "those that grow fast"}


def category_words(category):
    """What a category such as Large Blend means, or nothing if its name says it."""
    size, _, style = str(category).removeprefix("Foreign ").rpartition(" ")
    return f"Mostly {'foreign ' if str(category).startswith('Foreign') else ''}{SIZES[size]}, {STYLES[style]}" if size in SIZES and style in STYLES else ""


def sectors_of(row):
    sectors = row[[name for name in data.load("stocks")["sector"].dropna().unique() if name in row]].astype(float).sort_values(ascending=False)
    return sectors[sectors > .001]


def draw_report(row, colors, through=None, before=None):
    """What a fund's own reports say, below its returns."""
    ticker, (costs, owns) = row["ticker"], reports.of(row["ticker"])
    reports.draw_style(colors)
    pages, in_stocks = data.load("stocks").set_index("ticker")["company"], owns["kinds"].get("Stocks", 0)
    draws = [lambda: reports.draw_cost(ticker, data.fund_names())] * (costs.get("fee") is not None) + [lambda: reports.draw_overlap(ticker, data.fund_names(), pages)] * reports.of_stocks(ticker)
    for draw, place in zip(draws, st.columns(2) if len(draws) > 1 else [st.container()]):
        with place:
            draw()
    if reports.mixed(owns) or in_stocks < reports.SOME:
        reports.draw_kinds(owns)
    if in_stocks >= reports.SOME:
        if "name" not in costs or ("sectors" in owns and owns["countries"].get("US", 0) >= reports.HOME):
            other = lambda: reports.draw_sectors(pd.Series(owns["sectors"]) if "name" in costs else sectors_of(row))
        else:  # one country alone is a block with a single full bar, and the fund's name or sentence says it already
            other = (lambda: reports.draw_countries(owns["countries"])) if len(reports.by_country(owns["countries"])) > 1 else None
        for draw, place in zip([lambda: reports.draw_companies(owns, pages), other], st.columns(2) if other else [st.container()]):
            with place:
                draw()
    if before:  # what it owns comes first, then how it did over the years
        before()
    reports.draw_sources(ticker, through or data.load("fund_monthly").index[-1], in_stocks >= reports.SOME, html.escape(MARKETS[held_against(ticker)][0]))
    reports.draw_script()


def reported(ticker):
    """(a fund's row, the row of its market, their month-ends) for a fund that we know from its own reports alone. Both cover the same months."""
    own = reports.more()[ticker]
    own = {"through": f"{pd.Timestamp.now():%Y-%m}", "growth": [float("nan")]} | own  # some have no returns that we can show
    ends = pd.period_range(end=pd.Period(own["through"], freq="M"), periods=len(own["growth"]), freq="M").to_timestamp("M").normalize()
    against = held_against(ticker)
    market = data.load("fund_monthly")[against]
    monthly = pd.DataFrame({ticker: own["growth"], against: market.groupby(market.index.to_period("M")).last().reindex(ends.to_period("M")).to_numpy()}, index=ends, dtype=float)
    years = lambda column, count: (monthly[column].iloc[-1] / monthly[column].iloc[-12 * count - 1]) ** (1 / count) - 1 if len(monthly) > 12 * count else float("nan")
    fall = lambda column: float((monthly[column] / monthly[column].cummax() - 1).min()) if len(monthly) > 60 else float("nan")
    rows = [pd.Series({"ticker": column, "return1y": years(column, 1), "return5y": years(column, 5), "return10y": float("nan"), "worstFall": fall(column)}) for column in (ticker, against)]
    rows[0] = pd.concat([rows[0], pd.Series({"name": own["name"], "kind": own["kind"], "category": None, "expenseRatio": own["fee"], "size": own["size"], "turnover": own.get("turnover", float("nan"))})])
    return *rows, monthly


UNSAID = {  # why a fund's page has no returns
    "differs": "Its returns are left out. The monthly returns in its reports to the SEC don't match the yearly ones in its own prospectus, and we can't tell which are right.",
    "new": "Its returns are left out, because nothing official confirms the monthly returns in its reports yet.",
}


def draw_reported(ticker, colors):
    """The page of a fund that we know from its own reports to the SEC alone."""
    own, (_, owns) = reports.more()[ticker], reports.of(ticker)
    row, base, monthly = reported(ticker)
    with st.container(key="back_link"):
        data.link_to("Funds", "All Funds", ":material/arrow_back:")
    tool_look.head(row["name"], fund_words.lead(ticker, row["kind"], None, own, owns))
    market = MARKETS[base["ticker"]]
    against = lambda column, form=".1%": f"{html.escape(market[0])} {write(base[column], form)}" if pd.notna(row[column]) else ""
    figures = [
        ("Yearly Cost", write(row["expenseRatio"], ".2%"), f"${row['expenseRatio'] * 10_000:,.0f} on $10,000"), ("1-Year Return", write(row["return1y"], "+.1%"), against("return1y")),
        ("5-Year Average", write(row["return5y"], "+.1%"), against("return5y")), ("Worst Fall", write(row["worstFall"], ".0%"), against("worstFall", ".0%")),
        ("Size", f"${row['size']:,.1f}B", "invested"), ("Replaced a Year", write(row["turnover"], ".0%"), "of its holdings" if pd.notna(row["turnover"]) else ""),
    ]
    if "growth" not in own:
        with blocks.block("facts", f"{ticker} Costs ${row['expenseRatio'] * 10_000:,.0f} a Year on Every $10,000", UNSAID[own.get("silent", "new")]):
            st.html(facts_html([figures[0], *figures[-2:]]))
            blocks.words([("Yearly Cost", "The fee, as a share of your money"), ("Replaced a Year", "The share of its holdings that a fund sells and buys anew in a year. More trading costs more")])
        return draw_report(row, colors)
    with blocks.block("facts"):
        last = monthly.index[-1]
        st.html(verdict(row, base, f" to {last:%B %Y}"))
        st.html(facts_html(figures))
        draw_growth(row, base, colors, monthly)
        st.html(f'<p class="tl-note">With dividends and after costs, before taxes and sales charges, to {last:%b} {last.day}, {last.year}, the last month in its reports.</p>')
        blocks.words([
            (market[0], market[2]), ("Yearly Cost", "The fee, as a share of your money"), ("5-Year Average", "What it returned per year on average"),
            ("Worst Fall", "The largest drop between two month-ends in five years"), ("Replaced a Year", "The share of its holdings that a fund sells and buys anew in a year. More trading costs more"),
        ])
    draw_report(row, colors)


def size_words(assets, kind=""):
    """How much money is in a fund, as a sentence behind what it is."""
    shares = ", all its share classes together" if kind == "Mutual Fund" else ""
    return f". About ${assets / 1e12:,.1f} trillion is in it{shares}" if pd.notna(assets) and assets >= 1e12 else f". About ${assets / 1e9:,.0f} billion is in it{shares}" if pd.notna(assets) and assets >= 1e9 else ""


def facts_html(figures):
    return '<dl class="fund-facts">' + "".join(f"<div><dt>{name}</dt><dd>{value}{f'<small>{note}</small>' if note else ''}</dd></div>" for name, value, note in figures) + "</dl>"


def draw_chart(ticker, colors):
    """The fund's price, with numbers on the days on which it moved a lot. See market_moves.py."""
    if data.load_bars(ticker).empty:
        return
    moves = bool(data.market_moves_of(ticker))
    with blocks.block("chart", "Chart"), st.container(key="chart_with_moves" if moves else "chart_alone"):
        site_chart.stock(ticker, colors, "fund_chart", height=CHART_HEIGHT, store="stock", start={"indicators": [], "range": "1Y"}, grow=True, moves=moves)


SAME_FUND = (("VOO", "VFIAX"), ("VTI", "VTSAX"), ("VXUS", "VTIAX"), ("BND", "VBTLX"), ("VO", "VIMAX"), ("VB", "VSMAX"), ("VUG", "VIGAX"))  # an ETF and a mutual fund that are share classes of one fund


def twin_words(row, twin):
    """One sentence on the other share class of the same fund, as HTML."""
    fees = data.load("fund_list").set_index("ticker")["expenseRatio"]
    cost = f" for {fees[twin]:.2%} a year" if twin in fees and pd.notna(fees[twin]) else ""
    other = f'<a href="funds?fund={twin}" target="_self">{twin}</a>'
    return f"{other} is the same fund as an ETF{cost}. It trades all day, while {row['ticker']} is bought and sold once a day at its closing value." if row["kind"] == "Mutual Fund" else f"{other} is the same fund as a mutual fund{cost}, bought and sold once a day at its closing value."


def draw_one(row, base, holdings, colors):
    """The page of one fund."""
    with st.container(key="back_link"):
        data.link_to("Funds", "All Funds", ":material/arrow_back:")
    market, holds = MARKETS[base["ticker"]], market_page.OF_FUND.get(row["ticker"])
    lead = f"{row['ticker']}, an ETF that holds {market_page.called(holds)}" if holds else fund_words.lead(row["ticker"], row["kind"], plain(row["category"]))
    if pd.notna(row["expenseRatio"]):
        lead = lead.rstrip(".") + f", for {row['expenseRatio']:.2%} a year"
    story = market_page.fund_story(row["ticker"], base["ticker"], market[0], market[1].replace("US Bonds", "US bonds"))
    market_page.draw_style(colors)
    st.html(f'<header class="mp-head"><div><h1 class="page-title">{html.escape(row["name"])}</h1><p class="page-lead">{html.escape(lead)}{f'<span class="mp-wide">{size}</span>' if (size := size_words(row.get("assets"), row["kind"]) if not holds else "") else ""}.</p></div>{market_page.fund_price(row["ticker"], row["kind"] == "Mutual Fund")}</header>')
    if story:  # up to the same day as the chart below, and counted in the same way
        row, base = row.copy(), base.copy()
        for one in (row, base):
            one.update(pd.Series(market_page.fund_figures(one["ticker"])))
    beside = "S&amp;P 500" if base["ticker"] == "SPY" else base["ticker"]
    against = lambda column: f"{beside} {write(base[column], '+.1%')}" if row["ticker"] != base["ticker"] and pd.notna(row[column]) else ""
    cost = row["expenseRatio"]
    figures = [
        ("Yearly Cost", write(cost, ".2%"), f"${cost * 10_000:,.0f} on $10,000" if pd.notna(cost) else ""), ("Past 12 Months", market_page.tone(row["return1y"], write(row["return1y"], "+.1%")), against("return1y")),
        ("Yearly, 5 Years", write(row["return5y"], "+.1%"), against("return5y")), ("Yearly, 10 Years", write(row["return10y"], "+.1%"), against("return10y")),
        ("5-Year Worst Fall", write(row["worstFall"], ".0%"), f"{beside} {write(base['worstFall'], '.0%')}" if row["ticker"] != base["ticker"] and pd.notna(row["worstFall"]) else ""),
        ("Fund Size", f"${row['assets'] / 1e9:,.0f}B", "") if holds and pd.notna(row.get("assets")) else ("Dividend Yield", write(row["yield"], ".1%"), "in the past year" if pd.notna(row["yield"]) else ""),
    ]
    with blocks.block("facts"):
        if not story:
            st.html(verdict(row, base))
            st.html(facts_html(figures))
        if story:
            draw_story(story, row["ticker"], market, colors, facts_html(figures))
        else:
            draw_growth(row, base, colors)
        last = (data.load_bars(row["ticker"]) if story else data.load("fund_monthly")).index[-1]
        measured = f" {base['ticker']} is a fund of {market[1].replace('US Bonds', 'US bonds')}, and stands for {'it' if base['ticker'] == 'SPY' else 'them'} here, after its cost." if row["ticker"] != base["ticker"] else ""
        counted = f"{'All figures are' if story else 'The figures at the top are'} {'' if holds else 'with dividends and '}after costs, before taxes and sales charges, to {last:%b} {last.day}, {last.year}.{measured}"
        meanings = [(row["category"], category_words(row["category"])), (market[0], market[2]), ("Yearly Cost", "The fee, as a share of your money"), ("Yearly, 5 Years", "What it returned per year, with each year growing on the one before"), ("5-Year Worst Fall", f"The largest drop from a high to a later {'close' if story else 'month-end'} in five years")]
        st.html(f'<details class="sty-all"><summary>How These Figures Are Counted</summary><p>{html.escape(counted)}</p><dl class="fund-words">{"".join(f"<div><dt>{html.escape(term)}</dt><dd>{html.escape(meaning)}.</dd></div>" for term, meaning in meanings if meaning)}</dl></details>')
        if twin := next((pair[1 - pair.index(row["ticker"])] for pair in SAME_FUND if row["ticker"] in pair), None):
            st.html(f'<p class="tl-note">{twin_words(row, twin)}</p>')
        if holds:
            data.link_to("One Market", f"See {market_page.first(market_page.called(holds))} since {data.load_bars(holds).index[0].year}", ":material/arrow_forward:", **market_names.address(holds))
        data.link_to("Returns", "Compare Its Returns", ":material/show_chart:", hold=row["ticker"])
    if not story:
        draw_chart(row["ticker"], colors)
    stocks = reports.of(row["ticker"]) and reports.of(row["ticker"])[1]["kinds"].get("Stocks", 0) >= reports.SOME
    others = market_page.funds_block(holds, row["ticker"]) if len(market_page.FUNDS.get(holds, ())) > 1 else None
    if others:
        market_page.draw_answers([("funds", *others)])
    past = lambda: market_page.draw_answers(market_page.fund_answers(row["ticker"], base["ticker"], not stocks), "more", 2 if holds or not reports.of(row["ticker"]) else 0)
    if holds or not reports.of(row["ticker"]):
        past()
    if holds:
        st.html(f'<p class="tl-note">Fee: Yahoo Finance and the fund\'s prospectus. Prices with dividends: Yahoo Finance. The past doesn\'t say what comes next.</p>')
        return None
    if reports.of(row["ticker"]):
        return draw_report(row, colors, last, past)
    inside = holdings[holdings["fund"].eq(row["ticker"])].sort_values("weight", ascending=False)
    companies = data.load("stocks").set_index("ticker")["company"]
    sectors = sectors_of(row)
    most = max([*inside["weight"], *sectors], default=1)  # one scale for both lists
    left, right = st.columns(2)
    with left, blocks.block("holdings", "Largest Holdings", f"Together {inside['weight'].sum():.0%} of the fund's money." if len(inside) else "", fill=True):
        if len(inside):
            st.html(parts_html([(_holding(one.ticker, companies), one.weight) for one in inside.itertuples()], most))
        else:
            st.html('<p class="block-note">This fund doesn\'t list single holdings.</p>')
    with right, blocks.block("sectors", "Its Stocks by Sector", "How its stocks are spread.", fill=True):
        if len(sectors):
            st.html(parts_html([(html.escape(name), share) for name, share in sectors.items()], most))
        else:
            st.html('<p class="block-note">This fund holds no stocks.</p>')


def draw_funds(colors):
    if data.load("fund_list").empty or data.load("fund_monthly").empty or "expenseRatio" not in data.load("fund_list"):
        data.missing("fetch_funds.py")
        return
    draw_style(colors)
    table = _measured(tuple(data.modified(name) for name in ("fund_list", "funds", "fund_monthly", "fund_holdings")), reports.modified())
    holdings, stocks, base = data.load("fund_holdings"), data.load("stocks").set_index("ticker"), table.loc["SPY"]
    if (asked := st.query_params.get("fund", "").upper()) in table.index:
        draw_one(table.loc[asked], table.loc[held_against(asked)], holdings, colors)
        return
    if asked in reports.more():
        draw_reported(asked, colors)
        return
    held = stocks.index[stocks.index.isin(holdings["ticker"])].tolist()
    tool_look.head("Funds", "A fund holds many stocks at once. See what popular ones cost, return and hold.")
    with blocks.block("list"):
        data.say_unknown(data.unknown_in("fund", table.index))
        with st.container(key="tl_pills_funds"):
            name = st.pills("Search", list(funds.SCANS), default="All", required=True, key="fund_scan", label_visibility="collapsed")
        with st.container(key="fund_choose", horizontal=True, gap="small"):
            kind = st.selectbox("Kind", list(KINDS), key="fund_kind", label_visibility="collapsed")
            ticker = st.selectbox(
                "Funds That Hold", held, index=None, key="fund_stock", label_visibility="collapsed", placeholder="Holding a Stock", format_func=data.name_of(),
            )
        found, extra = funds.pick(table, name), None
        if KINDS[kind]:
            found = found[found["kind"].eq(KINDS[kind])]
        count = f"{html.escape(funds.SCANS[name].replace('Every fund, largest first.', 'Largest first.'))}"
        if ticker:
            found = funds.holders(found, holdings, ticker)
            extra = {"In the Fund": found["weight"] * 100}
            st.html("<style>.st-key-fund_list {--fund-columns: .95fr .9fr 1.1fr 1.1fr 1.1fr;} @media (max-width: 640px) {.st-key-fund_list table.two tr > :nth-last-child(3) {display: none !important;}}</style>")
            count = f"<b>{len(found)} {'fund has' if len(found) == 1 else 'funds have'} {html.escape(countries.short(ticker))} among their ten largest holdings.</b>"
        ahead = int((found["return5y"].round(3) > round(base["return5y"], 3)).sum())
        if len(found):
            st.html(f'<h2 class="block-title">{'Only ' if ahead * 3 < len(found) else ''}{ahead} of {len(found)} Beat the S&amp;P 500 over 5 Years</h2>')
        st.html(f'<p class="fund-count">{count} Returns are per year, and <i>green</i> beat the S&amp;P 500.</p>')
        if found.empty:
            st.info("No fund fits that. Try Both Kinds, or another search." if KINDS[kind] else "No fund fits that.")
            return
        fund_table(found, base, f"fund_rows_{ticker or name}_{kind}", extra, KINDS[kind] is None)
        st.html('<p class="tl-note">Press a name to open a fund. Returns are with dividends and after costs, but before taxes and sales charges. These are large funds that survived, which flatters them as a group.' + (f' The search at the top finds {len(reports.more()):,} more funds.' if reports.more() else '') + '</p>')
        blocks.words([
            ("ETF", "A fund that you can buy and sell all day, like a stock"), ("Mutual Fund", "A fund that is bought and sold once a day, at one price"),
            ("Yearly Cost", "The fee, as a share of your money. 0.10% is $10 a year on $10,000"), ("Dividend Yield", "Cash paid out over the past year, as a share of the price"),
            ("Worst Fall", "The largest drop between two month-ends in five years"), ("S&P 500", "The 500 largest US companies together, measured with the fund SPY"),
        ])
