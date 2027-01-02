"""The Portfolio page. Only drawing happens here; the math is in portfolio_engine.py."""

import html
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import browser_store
import company_map
import countries
import country_choice
import forensic_view
import home_stories
import indian_markets
import live_marks as live
import market_board
import my_stocks_view as mine
import market_today
import one_page_report
import own_reasons_view
import own_risks_view
import own_warnings_view
import portfolio_book as book
import portfolio_editor as editor
import portfolio_engine as xray
import portfolio_health as health
import portfolio_helped_view as helped_view
import portfolio_news
import portfolio_news_view as own_news
import portfolio_store as store
import portfolio_top_view as top
import portfolio_try_view as try_view
import pulse_view
import scans_view
import since_view
import site_chart
import stock_view
import tables
import today_view
import tool_data as data
import visitor_tools
import watchlist_view
from screener_engine import flag_concentration_risk
from today_view import REDRAW_EVERY

MAX_BARS = 12
CLOSEST_PAIRS = 8
DOMINANT_RISK = 0.5  # one holding causing this share of the risk is worth a sentence
CHART_HEIGHT = 380
MOST_SECTORS = 5  # shown at first, and the rest below a line that opens them
MOST_FOUND = 6  # the same for what is worth a look
AMBER = own_warnings_view.AMBER
MOST_HOLDINGS = 30  # rows of the table at first, with a button for more
MOST_NAMED = 4  # holdings named beside a sector
NOTHING = {"value": 0.0, "change": None, "gain": None, "paid_count": 0}  # the totals of a portfolio in which everything was sold
HOLDINGS, GROWTH, RISK, NEWS, REASONS = VIEWS = "Holdings", "Gains", "Risk", "News", "Reasons"
RISKS = "Risks"
NEW_VIEWS = mine.OVERVIEW, mine.CHANGES, HOLDINGS, GROWTH, REASONS, RISKS  # where the server says what changed, see my_stocks_view.py
# What people open the page for comes first. On a phone the rest is a swipe away
COLUMNS = "Ticker", "Name", "Value", "Shares", "Today", "Today's Gain", "Gain %", "Gain or Loss", "Price", "Cost", "Share of Money"
UNDER = {"Ticker": "Name", "Value": "Shares", "Today": "Today's Gain", "Gain %": "Gain or Loss"}  # the second line of a cell


def name_list(names):
    names = [f"<b>{html.escape(countries.short(name))}</b>" for name in names]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _sector_mix():
    """What a portfolio's sectors are compared with. Nobody says freely what the Nifty 50 holds, so in India it is every company here."""
    return "SPY" if country_choice.current() is countries.US else "India's 500 largest companies"


def describe(weights, risk, market_volatility, groups, crowded, sectors, market, companies):
    """What the three facts of the Health Check don't say: groups that move together, more large sectors, large companies and the swing."""
    count, lines = len(weights), []
    for group in groups:
        # Holdings missing from the risk window can't be in a group, so every weight exists.
        lines.append(
            f"{name_list(group)} rise and fall together. That's {weights[group].sum():.0%} of your money "
            "riding on much the same thing."
        )
    if count > 1 and not groups:
        lines.append("No two of your holdings move in near lockstep.")
    for sector in crowded.index[1:]:  # the Health Check names the first
        lines.append(
            f"<b>{html.escape(sector)}</b> is {sectors[sector]:.0%} of your portfolio, "
            f"against {market[sector]:.0%} of {_sector_mix()}."
        )
    big = companies[companies["total"] > xray.COMPANY_LIMIT]
    if len(big):
        named = [f"<b>{html.escape(countries.short(t))}</b> {row.total:.0%}" for t, row in big.iterrows()]
        funds = ", counting your funds" if (big["throughFunds"] > 0.005).any() else ""
        lines.append(f"Single companies above {xray.COMPANY_LIMIT:.0%}{funds}: {', '.join(named)}.")
    ratio = risk["volatility"] / market_volatility
    if abs(ratio - 1) < 0.05:
        lines.append(data.words("Over the past year this mix would have swung about as much as SPY."))
    else:
        lines.append(data.words(
            f"Over the past year this mix would have swung {abs(ratio - 1):.0%} "
            f"{'more' if ratio > 1 else 'less'} than SPY."
        ))
    items = "".join(f"<li>{line}</li>" for line in lines)
    return f'<ul class="pf-points">{items}</ul>'


def draw_risk(weights, risk, colors):
    """Each holding's share of the money next to its share of the swings."""
    share = risk["share"].sort_values(ascending=False)
    share, weights = share.rename(countries.short), weights.rename(countries.short)
    shown = share.head(MAX_BARS).iloc[::-1]
    money = weights.reindex(share.index)
    money = (money / money.sum())[shown.index]
    figure = go.Figure()
    for ticker in shown.index:
        figure.add_shape(
            type="line", x0=money[ticker], x1=shown[ticker], y0=ticker, y1=ticker,
            line={"color": colors["line"], "width": 4}, layer="below",
        )
    for name, values, color in (("Share of Money", money, colors["muted"]), ("Share of Risk", shown, colors["accent"])):
        figure.add_scatter(
            x=values, y=list(values.index), name=name, mode="markers", marker={"size": 12, "color": color},
            hovertemplate=f"%{{y}}: %{{x:.1%}}<extra>{name}</extra>",
        )
    _finish(figure, len(shown))
    blocks.draw_figure(figure, key="xray_risk")
    note = "Black to the right of gray means a holding adds more risk than its size suggests."
    if len(share) > MAX_BARS:
        note += f" Showing the {MAX_BARS} biggest sources of risk out of {len(share)}."
    st.caption(note)


def _finish(figure, rows):
    figure.update_xaxes(tickformat=".0%", zeroline=False, rangemode="tozero")
    figure.update_yaxes(showgrid=False, title=None, type="category")
    figure.update_layout(
        height=110 + 34 * max(rows, 3), margin={"t": 40, "b": 10, "l": 10, "r": 10},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "traceorder": "normal"},
    )


def draw_pairs(returns, limit):
    pairs = flag_concentration_risk(returns.corr(), -1.1).head(CLOSEST_PAIRS)
    tables.draw(
        pd.DataFrame({
            "Pair": [f"{countries.short(one)} and {countries.short(other)}" for one, other in zip(pairs["ticker_a"], pairs["ticker_b"])],
            "Correlation": pairs["correlation"],
        }),
        hide_index=True,
        column_config={"Correlation": st.column_config.ProgressColumn(
            min_value=0, max_value=1, format="%.2f", color="primary", width="small",
        )},
    )
    st.caption(f"1 means lockstep and 0 means unrelated. Above {limit}, two holdings are close to one bet.")


def _closes_with(fund_prices, prices, tickers):
    """The daily closes of these stocks and funds, on the days that both files have."""
    tickers = list(dict.fromkeys(tickers))
    return prices[[ticker for ticker in tickers if ticker in prices]].join(fund_prices[[ticker for ticker in tickers if ticker in fund_prices and ticker not in prices]], how="inner")


def draw_risk_check(lots, stocks, prices, limit, colors):
    """What the holdings have in common. Custom holdings have no past prices, so they aren't part of it."""
    funds, fund_holdings, fund_prices = store.fund_table()
    names = {**stocks.set_index("ticker")["company"].to_dict(), **funds["name"].to_dict()}
    # Only days in both files, in case one refresh ran later than the other.
    listed = [lot for lot in lots if not book.is_custom(lot) and lot["ticker"] in names]
    prices = _closes_with(fund_prices, prices, [*(lot["ticker"] for lot in listed), data.benchmark()])
    weights, _, _ = xray.compute_weights(book.as_rows(listed), prices.ffill().iloc[-1])
    returns = xray.aligned_returns(prices, weights.index)
    if returns.empty:
        with blocks.block("summary", "Nothing to Check Yet"):
            st.markdown("The risk check needs at least one stock or fund with six months of prices.")
        return

    risk = xray.measure_risk(weights, returns)
    sectors = xray.sector_exposure(weights, stocks.set_index("ticker")["sector"], funds)
    market = xray.sector_exposure(pd.Series({data.benchmark(): 1.0}), {}, funds)
    crowded = xray.crowded_sectors(sectors, market)
    companies = xray.company_exposure(weights, fund_holdings, funds)
    groups = xray.find_groups(returns.corr(), limit)
    spy = prices[data.benchmark()].pct_change(fill_method=None).reindex(returns.index)
    market_volatility = spy.std() * xray.TRADING_DAYS ** 0.5

    points = describe(weights, risk, market_volatility, groups, crowded, sectors, market, companies)
    left, right = st.columns(2)
    with left, blocks.block("risk", "Where Your Risk Comes From", "Each holding's share of your money, and its share of the ups and downs.", fill=True):
        draw_risk(weights, risk, colors)
        blocks.words([
            ("Share of Risk", "How much of your portfolio's ups and downs this one holding causes"),
            ("Swing", "How far the value moves up and down over a year"),
            ("SPY", "A fund that follows the S&P 500, about 500 of the largest US companies") if country_choice.current() is countries.US
            else ("Nifty 50", "India's 50 largest listed companies. Its numbers here are those of a fund that follows it"),
        ])
    with right, blocks.block("pairs", "What Moves Together", "Holdings that rise and fall on the same days are close to one bet.", fill=True):
        st.html(points)
        if len(returns.columns) > 1:
            draw_pairs(returns, limit)
    if unused := [ticker for ticker in weights.index if ticker not in returns.columns]:
        st.caption(f"Too little price history to measure risk: {', '.join(map(countries.short, unused))}. They still count in the sector and company shares.")
    if any(book.is_custom(lot) for lot in lots):
        st.caption("Custom holdings aren't part of the risk figures, because we have no past prices for them.")
    st.caption(
        f"Based on {len(returns)} trading days through {returns.index.max():%B %d, %Y}. "
        "The How It Works page explains the math and its limits."
    )


# ---------------------------------------------------------------- the overview

def draw_styles(colors):
    down = market_board.FALLING["light" if colors["surface"] == "#ffffff" else "dark"]
    amber = AMBER["light" if colors["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>{company_map.styles(colors)}.cm-own {{margin-top: .9rem; padding-top: 1.1rem; border-top: 1px solid {colors['line']};}}
[data-testid="stMain"] > * > [data-testid="stVerticalBlock"] > :has(> .st-key-browser-store-portfolio) {{position: absolute;}}
[data-testid="stLayoutWrapper"]:has(> .st-key-portfolio_scripts), .st-key-portfolio_scripts {{position: absolute;}}
.pf-tag {{display: inline-block; background: {colors['panel']}; color: {colors['muted']}; border-radius: 999px; font-family: Inter, sans-serif;
  font-size: var(--text); font-weight: 500; letter-spacing: 0; padding: .2rem .75rem; margin-left: .7rem; vertical-align: middle;}}
.pf-facts {{display: grid; gap: 1.1rem 1rem; margin-top: .2rem; font-variant-numeric: tabular-nums;}}
.pf-facts span {{display: block; color: {colors['muted']}; font-size: var(--table);}}
.pf-facts b {{display: block; font-size: var(--block-title); font-weight: 600; letter-spacing: -.01em; line-height: 1.5; white-space: nowrap;}}
.pf-facts div:first-child b {{font-size: var(--opening); font-weight: 700; line-height: 1.15; letter-spacing: -.025em;}}
.pf-facts small {{display: block; color: {colors['muted']}; font-size: var(--small);}}
.pf-sectors {{margin-top: .3rem; font-size: var(--table); font-variant-numeric: tabular-nums;}}
.pf-sector {{display: grid; grid-template-columns: minmax(0, 1fr) auto 3.4rem; gap: .35rem .8rem; align-items: center; padding: .6rem 0;}}
.pf-sector + .pf-sector {{border-top: 1px solid {colors['line']};}}
.pf-sectors span {{text-align: right;}}
.pf-sectors b {{text-align: right; font-weight: 500;}}
.pf-sectors small {{grid-column: 1 / -1; color: {colors['muted']}; font-size: var(--small); line-height: 1.35;}}
.pf-bar {{grid-row: 2; grid-column: 1 / -1; position: relative; height: 10px; background: {colors['panel']}; border-radius: 0 4px 4px 0;}}
.pf-bar u {{position: absolute; top: -3px; bottom: -3px; width: 2px; margin-left: -1px; background: {colors['ink']};}}
.pf-key {{display: inline-block; width: 2px; height: 1em; margin: 0 .35rem 0 .1rem; vertical-align: -.15em; background: {colors['ink']};}}
.pf-bar i {{display: block; background: {colors['herd']}; border-radius: 0 4px 4px 0; height: 100%; min-width: 2px;}}
.pf-bar.pf-outside i {{background: {colors['edge']};}}
@media (max-width: 640px) {{
  .pf-facts {{grid-template-columns: 1fr 1fr;}} .pf-wide {{display: none;}}
  .pf-facts div:first-child {{grid-column: 1 / -1;}}
}}
.pf-check {{display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 1.2rem 1.8rem; margin: .5rem 0 1.2rem; font-variant-numeric: tabular-nums;}}
.pf-check strong {{display: block; font-size: var(--number); font-weight: 600; letter-spacing: -.02em; line-height: 1.25; text-wrap: balance;}}
.pf-check p {{color: {colors['muted']}; font-size: var(--text); margin: .15rem 0 .6rem;}}
.pf-dots {{display: flex; flex-wrap: wrap; gap: .4rem; min-height: 2.3rem; align-items: center;}}
.pf-dots i {{width: 1.35rem; height: 1.35rem; border-radius: 50%; background: {colors['line']};}}
.pf-dots i.pf-full {{background: {colors['mark']};}}
.pf-pair {{display: grid; grid-template-columns: 4.8rem minmax(0, 1fr) 2.6rem; gap: .5rem; align-items: center; font-size: var(--small); line-height: 1.45;}}
.pf-pair u {{display: block; height: 9px; border-radius: 0 3px 3px 0; background: {colors['edge']}; min-width: 2px;}}
.pf-pair.pf-main u {{background: {colors['mark']};}} .pf-pair.pf-warn u {{background: {amber[0]};}}
.pf-pair span:last-child {{text-align: right;}}
.pf-look-title {{font-size: var(--text); font-weight: 600; margin: 0 0 .3rem;}}
.pf-look {{list-style: none; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.5;}}
.pf-look li {{display: grid; grid-template-columns: 11rem minmax(0, 1fr) auto; gap: 1rem; align-items: baseline; margin: 0 !important; padding: .7rem 0 !important; border-top: 1px solid {colors['line']};}}
.pf-look b {{font-weight: 600;}} .pf-look a {{color: {colors['link']}; text-decoration: none;}} .pf-look a:hover {{text-decoration: underline;}}
.pf-look small {{color: {colors['muted']}; font-size: var(--small); white-space: nowrap;}}
.pf-label {{display: inline-block; border-radius: 6px; padding: 0 .5rem; margin-right: .5rem; font-weight: 500; background: {colors['panel']};}}
.pf-label.pf-warn {{background: {amber[1]};}} .pf-label.pf-good {{background: {colors['tint']};}}
.st-key-block_health details.words .pf-look {{color: {colors['ink']};}}
@media (max-width: 640px) {{
  .pf-look li {{grid-template-columns: minmax(0, 1fr) auto; gap: .15rem .6rem;}}
  .pf-look li > :nth-child(2) {{grid-column: 1 / -1; grid-row: 2;}}
}}
.pf-points {{margin: 0 0 .6rem; padding-left: 1.2rem; line-height: 1.55;}} .pf-points li {{margin: 0 0 .35rem;}}
.pf-against {{font-size: var(--text); line-height: 1.5; margin: 0;}} .pf-against b {{font-weight: 600;}} .pf-against + .pf-mix {{margin-top: .6rem !important;}}
.pf-against small {{display: block; color: {colors['muted']}; font-size: var(--small);}}
.st-key-portfolio_view [role="radiogroup"] {{gap: .45rem; flex-wrap: nowrap;}}
.st-key-portfolio_view button {{border: 1px solid {colors['edge']} !important; border-radius: 999px !important; margin: 0 !important; min-height: 2.75rem; padding: 0 1.05rem !important; background: {colors['surface']};}}
.st-key-portfolio_view button p {{font-size: var(--text); font-weight: 500; white-space: nowrap; color: {colors['ink']};}}
.st-key-portfolio_view button[aria-checked="true"] {{background: {colors['tint']} !important; border-color: {colors['accent']} !important;}} .st-key-portfolio_view button[aria-checked="true"] p {{color: {colors['accent']};}}
@media (max-width: 640px) {{
  .st-key-portfolio_view, .st-key-portfolio_view :is([data-testid="stElementContainer"], [data-testid="stButtonGroup"]) {{width: 100% !important;}}
  .st-key-portfolio_view [role="radiogroup"] {{width: 100%;}} .st-key-portfolio_view button {{flex: 1 1 auto; padding: 0 .4rem !important;}}
}}
@media (max-width: 640px) {{
  [data-table="portfolio_table"] table.two :is(th, td) {{padding: .3rem .25rem;}} [data-table="portfolio_table"] table.two th {{white-space: nowrap;}} [data-table="portfolio_table"] table.two th:nth-child(4) {{white-space: normal;}} [data-table="portfolio_table"] table.two :is(th, td):first-child {{min-width: 6.4rem;}} [data-table="portfolio_table"] table.two td {{vertical-align: middle;}}
  [data-table="portfolio_table"][style*="--lead"] table.two :is(th, td):first-child {{min-width: var(--lead) !important; width: var(--lead);}} [data-table="portfolio_table"] table.two td:first-child small {{max-width: 5.6rem; white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;}} [data-table="portfolio_table"] table.two td:first-child .row:has(> .logo) small {{max-width: calc(var(--lead, 6.9rem) - 2.7rem);}} [data-table="portfolio_table"] td .row:has(> .logo) {{column-gap: .4rem; grid-template-columns: auto minmax(max-content, 1fr);}} {'[data-table="portfolio_table"] table.two td:first-child b {font-size: var(--small); letter-spacing: -.02em;} [data-table="portfolio_table"] table.two td .row:has(> .logo) {column-gap: .25rem !important;} [data-table="portfolio_table"] table.two :is(th, td) {padding: .3rem .25rem !important;} [data-table="portfolio_table"] table.two :is(th, td):first-child {min-width: 7.35rem !important;} [data-table="portfolio_table"] table.two td:first-child .row:has(> .logo) small {max-width: calc(var(--lead, 7.35rem) - 2.25rem) !important;}' if country_choice.current() is countries.INDIA else ""} [data-table="portfolio_table"] td .logo {{width: 24px; height: 24px;}}
}}
[data-table="portfolio_table"]:has(.logo) td:first-child .row:not(:has(> .logo)) {{display: block; padding-left: calc(28px + .6rem);}} @media (max-width: 640px) {{[data-table="portfolio_table"]:has(.logo) td:first-child .row:not(:has(> .logo)) {{padding-left: calc(24px + .45rem);}} [data-table="portfolio_table"]:has(.logo) td:first-child .row:not(:has(> .logo)) small {{max-width: 4rem;}}}}
.st-key-block_holdings .two td .row:not(:has(small)) > .logo {{grid-row: auto;}} .st-key-block_holdings .two td .row:not(:has(small)) > b {{align-self: center;}} [data-table="portfolio_table"] td .progress {{float: left; margin: .55em 0 0; width: calc(100% - 3.4rem) !important; min-width: 2.5rem;}}
.pf-up {{color: {colors['up']};}}
.pf-down {{color: {down};}}
.pf-swipe {{margin: 0; color: {colors['muted']}; font-size: var(--small);}} @media (min-width: 641px) {{.stElementContainer:has(> * .pf-swipe), .stElementContainer:has(> .pf-swipe), .pf-swipe {{display: none;}}}}
.pf-empty {{max-width: 40em;}}
.pf-empty h1 {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; padding: 0; margin: 0 0 .3rem;}}
.pf-empty p {{color: {colors['muted']}; font-size: var(--text); margin: 0;}}
@media (max-width: 640px) {{.st-key-portfolio_first_buttons > * {{flex: 1 1 40%;}} .st-key-portfolio_first_buttons button {{width: 100%;}}}}
</style>""")
    return down


def dollars(value, sign=False):
    """An amount in the visitor's currency."""
    lead = ("+" if value >= 0 else "\u2212") if sign else ""
    return lead + countries.exact(abs(value), country_choice.current(), 0 if abs(value) >= 100_000 else 2)


def percent(change):
    return f"{'+' if change >= 0 else chr(0x2212)}{abs(change):.2%}"


def _fact(label, value, move=None, note="", now=""):
    """now names a figure that the browser works out by itself on bullarrow.com, before Python is there: updateFacts in home_portfolio.js."""
    tone = "" if move is None or abs(move) < 0.00005 else ' class="pf-up"' if move > 0 else ' class="pf-down"'
    return f"<div{f' data-now-worth={chr(34)}{now}{chr(34)}' if now else ''}><span>{label}</span><b{tone}{live.figure(label)}>{value}</b>{f'<small>{note}</small>' if note else ''}</div>"


def _closes(lots):
    """Every daily close on file for each holding, adjusted for splits and dividends."""
    found = {lot["ticker"]: data.load_bars(lot["ticker"]) for lot in lots if not book.is_custom(lot)}
    return {ticker: bars["close"] for ticker, bars in found.items() if len(bars)}


def draw_facts(table, totals, found, strip=False):
    """strip is for the row of My Stocks, which has room for the fourth fact on a phone too."""
    gains, back = found.gains, found.back
    facts = [_fact("Total Value", dollars(totals["value"]), now="value")]
    if totals["change"] is not None:
        facts.append(_fact("Today", dollars(totals["gain"], sign=True), totals["change"], percent(totals["change"]), now="today"))
    if gains is not None:
        more = [word for word, shown in (("sales", gains.sales), ("dividends", gains.dividends)) if shown]
        part = f" with {' and '.join(more)}" if more else ""
        part += f", on {totals['paid_count']} of {len(table)} holdings" if totals["paid_count"] < len(table) else ""
        facts.append(_fact("Total Gain or Loss", dollars(gains.total, sign=True), gains.total / gains.spent, percent(gains.total / gains.spent) + part))
    if back is not None and back.rate is not None and back.days >= top.returns.YEAR and back.market_rate is not None:  # for the room beside the chart on a computer
        signed = lambda rate: f"{'+' if rate >= 0 else chr(0x2212)}{abs(rate):.1%}"
        facts.append(f'<div class="pf-wide"><span>True Yearly Return</span><b class="{"pf-up" if back.rate > 0 else "pf-down"}">{signed(back.rate)}</b><small>{html.escape(found.index_name)}: {signed(back.market_rate)}</small></div>')
    elif strip and back is not None and back.market_value is not None and back.market_value >= 0:
        ahead = back.value - back.market_value
        facts.append(_fact(f"Against the {html.escape(found.index_name)}", dollars(round(ahead), sign=True).split(".")[0], ahead, "Same money, same days"))
    st.html(f'<div class="pf-facts{" ms-strip" if strip else ""}">{"".join(facts)}</div>')


def _open_holding(key, tickers, known):
    row = tables.opened(st.session_state[key])
    if row is not None and tickers[row] in known:
        stock_view.open_stock(tickers[row])


def _short(value, sign=False):
    """An amount for a table: a thousand or more without decimals, which nobody reads there."""
    if pd.isna(value):
        return ""
    whole = abs(round(value)) >= (1000 if country_choice.current() is countries.US else 100)  # nobody in India counts paise either
    lead = ("+" if value >= 0 else "\u2212") if sign else ""
    return lead + countries.exact(abs(value), country_choice.current(), 0) if whole else dollars(value, sign)


def _known_as(name, ticker):
    """A company's name as people say it, which also fits a phone: SpaceX for Space Exploration Technologies."""
    said = home_stories.short_name(name)
    return health.short_name(name) if said in ("", countries.short(ticker)) else said


def draw_holdings(table, names, known, colors, down, example=False):
    """Every holding in one table. known holds the tickers that have a page of their own."""
    shown = pd.DataFrame({
        "Ticker": table.index, "Name": [_known_as(names.get(ticker, ""), ticker) for ticker in table.index], "Shares": table["shares"].to_numpy(),
        "Cost": table["cost"].to_numpy(), "Price": table["price"].to_numpy(), "Today": table["change"].to_numpy() * 100,
        "Today's Gain": (table["value"] - table["value"] / (1 + table["change"])).to_numpy(),
        "Value": table["value"].to_numpy(), "Gain or Loss": table["gain"].to_numpy(), "Gain %": table["gainShare"].to_numpy() * 100,
        "Share of Money": table["weight"].to_numpy() * 100,
    })
    if table["cost"].isna().all():
        shown = shown.drop(columns=["Cost", "Gain or Loss", "Gain %"])
    if table["change"].isna().all():
        shown = shown.drop(columns=["Today", "Today's Gain"])
    tone = lambda value: f"color: {colors['up']}" if value > 0 else f"color: {down}" if value < 0 else ""
    signed = [name for name in ("Today", "Today's Gain", "Gain or Loss", "Gain %") if name in shown]
    # Written out here, because a column format can't put the sign before the dollar, nor group digits as 1,23,456
    shown = shown[[name for name in COLUMNS if name in shown]]
    styled = shown.style.map(tone, subset=signed).map(lambda _: f"color: {colors['link']}; font-weight: 500", subset=["Ticker"])
    share = lambda digits: lambda value: "" if pd.isna(value) else f"{'+' if value >= 0 else chr(0x2212)}{abs(value):,.{digits}f}%"
    written = {
        "Ticker": countries.short, "Shares": lambda value: f"{value:,.6g} {'share' if value == 1 else 'shares'}", "Cost": lambda value: "" if pd.isna(value) else dollars(value), "Price": lambda value: "" if pd.isna(value) else dollars(value),
        "Value": _short, "Today's Gain": lambda value: _short(value, sign=True), "Gain or Loss": lambda value: _short(value, sign=True), "Today": share(2), "Gain %": share(1),
    }
    styled = styled.format({name: write for name, write in written.items() if name in shown})
    number, text, key = st.column_config.NumberColumn, st.column_config.TextColumn, "portfolio_table"
    tables.draw(
        styled, hide_index=True, key=key, on_select=lambda: _open_holding(key, list(table.index), known), selection_mode="single-cell",
        row_height=42, height=42 * min(len(shown), 20) + 38, placeholder="", 
        under=UNDER, first=5 if example else 10 if tables.on_phone() else MOST_HOLDINGS,
        column_config={
            "Ticker": text(width=countries.ticker_width(table.index, 80)), "Name": text(width=190), "Value": number(help="What your shares are worth now"),
            "Cost": number(help="What you paid for one share, on average"), "Today": number(help="How the price moved today, and what that did to your money"),
            "Gain %": number(label="Total Gain", help="Since you bought, with dividends. Those of a purchase without a date aren't known"),
            "Share of Money": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=float(max(shown["Share of Money"].max(), 1)), color="primary", width=110),
        },
    )


def _biggest(parts):
    """The holdings behind a sector's amount, such as "NVDA, AAPL, VOO and 2 more"."""
    parts = parts[parts > 0].sort_values(ascending=False, kind="stable")
    rest = f" and {len(parts) - MOST_NAMED} more" if len(parts) > MOST_NAMED else ""
    return ", ".join(map(countries.short, parts.index[:MOST_NAMED])) + rest


def _shares(lots, table, stocks, funds):
    """(money of each holding in each sector, each sector's share of the whole, the same shares of the index)."""
    custom = {lot["ticker"]: lot["kind"] for lot in lots if book.is_custom(lot)}
    amounts = xray.sector_amounts(table["value"], stocks.set_index("ticker")["sector"].to_dict(), funds, custom)
    total = amounts.sum()
    return amounts, total / total.sum(), xray.sector_exposure(pd.Series({data.benchmark(): 1.0}), {}, funds)


def largest_sector(share, market, example=False):
    """Where most of the money is, next to the index, in a sentence. A fact, so it doesn't say whether that is much."""
    inside = share[[name for name in share.index if name not in xray.OUTSIDE_SECTORS]]
    if inside.empty or not inside.max() or (name := inside.idxmax()) not in market:
        return ""
    index = "The S&amp;P 500 has" if country_choice.current() is countries.US else f"{_sector_mix()} have"
    return f"<b>{inside.max():.0%} of {'the example' if example else 'your money'} is in {html.escape(name.lower())}.</b> {index} {market[name]:.0%} there."


def draw_allocation(lots, table, stocks, funds):
    """How much money is in each sector, and its share of the whole portfolio."""
    amounts, share, market = _shares(lots, table, stocks, funds)
    custom, total = {lot["ticker"] for lot in lots if book.is_custom(lot)}, amounts.sum()
    write = lambda value: countries.exact(value, country_choice.current(), 0)
    inside = share[[name for name in share.index if name not in xray.OUTSIDE_SECTORS]]
    mark = lambda name: f'<u style="left: {min(market[name], 1):.1%}" title="{_sector_mix()}: {market[name]:.1%}"></u>' if name in market and name not in xray.OUTSIDE_SECTORS else ""
    note = f'Where your money sits. <i class="pf-key"></i>marks the share in {"the S&amp;P 500" if country_choice.current() is countries.US else _sector_mix()}.' if len(inside) else ""
    rows = [
        f'<div class="pf-sector" role="listitem">{html.escape(name)}<div class="pf-bar{" pf-outside" if name in xray.OUTSIDE_SECTORS else ""}" aria-hidden="true"><i style="width: {share[name]:.1%}"></i>{mark(name)}</div>'
        f"<span>{write(total[name])}</span><b>{share[name]:.1%}</b><small>{html.escape(_biggest(amounts[name]))}</small></div>"
        for name in share.index
    ]
    several = lambda some: f'<div class="pf-sectors" role="list">{"".join(some)}</div>'
    with blocks.block("allocation", "Sector Allocation", note, fill=True):
        # One more line than the limit is shown as it is, because a line that opens it would take as much room
        first = len(rows) if len(rows) <= MOST_SECTORS + 1 else MOST_SECTORS
        st.html(several(rows[:first]) + (f'<details class="words"><summary>The Rest of Your Money</summary>{several(rows[first:])}</details>' if rows[first:] else ""))
        held = [ticker for ticker in table.index if ticker in funds.index and ticker not in custom]
        if country_choice.current() is countries.INDIA:
            if any(funds.at[ticker, "stockShare"] for ticker in held):
                st.caption("The Nifty 50 fund is split like all Indian companies together, because we have no free list of what it holds.")
        elif held:
            st.caption("Funds are split into the sectors they hold.")


def _fact_html(fact):
    if fact.dots:
        full, count = fact.dots
        drawing = f'<div class="pf-dots" aria-hidden="true">{'<i class="pf-full"></i>' * full}{"<i></i>" * (count - full)}</div>'
    else:
        longest = max((share for _, share, _ in fact.bars), default=1) or 1
        drawing = "".join(
            f'<div class="pf-pair{(" pf-warn" if fact.warns else " pf-main") if stands_out else ""}"><span>{html.escape(name)}</span><u style="width: {share / longest:.1%}"></u><span>{share:.0%}</span></div>'
            for name, share, stands_out in fact.bars
        )
    return f"<div><strong>{html.escape(fact.title)}</strong><p>{html.escape(fact.text)}</p>{drawing}</div>"


def _finding_html(found, names):
    link = lambda ticker, name="": f'<a href="stock?stock={quote(ticker)}" target="_self"><b>{html.escape(countries.short(ticker))}</b>{f" {html.escape(name)}" if name and name != countries.short(ticker) else ""}</a>'
    who = link(found.tickers[0], health.short_name(names.get(found.tickers[0], ""))) if len(found.tickers) == 1 else ", ".join(map(link, found.tickers))
    tone = {health.CLEAR: " pf-good", health.UNKNOWN: ""}.get(found.kind, " pf-warn")
    return f'<li><span>{who}</span><span><span class="pf-label{tone}">{html.escape(found.label)}</span>{html.escape(found.text)}</span><small>{html.escape(found.when)}</small></li>'


def health_of(lots, table, names, stocks, funds, prices):
    """(what the holdings have in common, which need a look, notes), from the same figures as the Risk view."""
    custom = {lot["ticker"]: lot["kind"] for lot in lots if book.is_custom(lot)}
    fund_prices, us = store.fund_table()[2], country_choice.current() is countries.US
    listed = [ticker for ticker in table.index if ticker not in custom]
    own = _closes_with(fund_prices, prices, listed)
    returns = xray.aligned_returns(own, listed)
    known = set(stocks["ticker"])
    companies = [ticker for ticker in listed if ticker in known]
    say = lambda ticker: health.short_name(names[ticker]) if ticker in companies and names.get(ticker) else countries.short(ticker)

    facts = []
    if len(returns) and len(returns.columns):
        weights = table.loc[listed, "value"] / table.loc[listed, "value"].sum()
        risk = xray.measure_risk(weights, returns)
        variety, left_out = health.variety(risk), len(listed) - len(returns.columns)
        if variety and left_out:  # or its number wouldn't agree with the number of holdings elsewhere on the page
            variety = variety._replace(text=f"{variety.text} {left_out} more {'has' if left_out == 1 else 'have'} too few prices to count.")
        facts += [variety, health.largest_risk(weights, risk, say)]
    amounts = xray.sector_amounts(table["value"], stocks.set_index("ticker")["sector"].to_dict(), funds, custom).sum()
    market = xray.sector_exposure(pd.Series({data.benchmark(): 1.0}), {}, funds)
    facts.append(health.largest_sector(amounts / amounts.sum(), market, "The S&P 500" if us else "The whole Indian market", "S&P 500" if us else "Market"))
    facts = [fact for fact in facts if fact]

    summary, flags = forensic_view.load_flags()
    found = health.look(companies, summary, flags, data.rows_of(companies), data.load("pulse_filings") if us else None, own_warnings_view.signs_of(companies))
    young = [ticker for ticker in listed if ticker not in returns.columns]
    notes = [f"Not in the risk figures, because we have too few prices: {', '.join(map(countries.short, young))}."] if young else []
    notes += ["Your custom holdings aren't in them either." if young else "Your custom holdings aren't in the risk figures."] if custom and len(returns.columns) else []
    return facts, found, notes


def draw_health(facts, found, notes, names):
    if not facts and not found and not own_risks_view.is_on():
        return
    with blocks.block("health", "Health Check", "Facts from filings and prices, not advice."):
        parts = f'<div class="pf-check">{"".join(map(_fact_html, facts))}</div>' if facts else ""
        if own_risks_view.is_on():
            parts += own_risks_view.table_html()
        elif found:
            lines = [_finding_html(finding, names) for finding in found]
            first = len(lines) if len(lines) <= MOST_FOUND + 1 else MOST_FOUND
            parts += f'<p class="pf-look-title">Worth a Look</p><ul class="pf-look">{"".join(lines[:first])}</ul>'
            if lines[first:]:
                parts += f'<details class="words"><summary>The Rest of Your Companies</summary><ul class="pf-look">{"".join(lines[first:])}</ul></details>'
        st.html(parts)
        if notes:
            st.caption(" ".join(notes))


def draw_report_button(lots, table, names, stocks, funds, facts, found, notes, paid, example):
    custom = {lot["ticker"]: lot["kind"] for lot in lots if book.is_custom(lot)}
    sectors = xray.sector_amounts(table["value"], stocks.set_index("ticker")["sector"].to_dict(), funds, custom).sum()
    sectors = (sectors[sectors > 0] / sectors.sum()).sort_values(ascending=False)
    known = set(stocks["ticker"])
    companies = [ticker for ticker in table.index if ticker in known and ticker not in custom]
    snapshot = today_view.latest()
    prices_from = market_today.freshness(snapshot, today_view.now())["detail"] if snapshot else "Prices from the last close."
    coming = portfolio_news.coming(pulse_view.events(portfolio_news.AHEAD_DAYS), companies, pulse_view.this_day())
    one_page_report.draw_portfolio_button(table, names, facts, found, notes, sectors, coming, paid, companies, example, pulse_view.this_day(), prices_from)


def _own(quotes, lots, sales):
    """The quotes of what the visitor holds in any of their portfolios, of what they sold and of the index beside them."""
    every = [lot for place in range(len(store.names())) for lot in store.lots(place)]
    return store.only(quotes, [*(lot["ticker"] for lot in [*lots, *sales, *every]), own_news.chosen_index()[0], data.benchmark()])


def _priced(lots, sales, stocks):
    """(names, quotes, positions) at the newest prices, with the visitor's own ones."""
    names, quotes = store.market_data(stocks)
    quotes, names = book.with_custom(lots, _own(quotes, lots, sales), names)
    return names, quotes, book.positions(lots, quotes)


@st.fragment(run_every=REDRAW_EVERY)
def draw_worth(lots, sales, stocks, prices, example, colors, down):
    """The top of the page, which follows the market while it is open: what all of it is worth, and the same money in an index."""
    names, quotes, table = _priced(lots, sales, stocks)
    with blocks.block("worth"):
        report = top.draw_head(stocks, names, quotes, lots, sales, example)
        if note := st.session_state.get(store.NOTE):
            st.info(note.replace("$", "\\$"), icon=":material/info:")
        if missing := sorted({lot["ticker"] for lot in lots} - set(table.index)):
            st.caption(f"Not counted, because we have no price: {', '.join(map(countries.short, missing))}. You can edit your holdings and add your own price under Custom holdings.")
        if table.empty and not sales:
            return
        found = top.measure(lots, sales, quotes, _closes([*lots, *sales]))
        _, totals = xray.measure_value(book.as_rows(lots), quotes)
        with st.container(key="portfolio_top"):
            draw_facts(table, totals or NOTHING, found)
            mix = largest_sector(*_shares(lots, table, stocks, store.fund_table()[0])[1:], example) if len(table) > 1 else ""  # one holding is all in one place anyway
            top.draw_over_time(found, lots, colors, dollars, not example and store.chosen() != book.ALL, example, mix)
        st.html(moved_html(table, names, {*stocks["ticker"], *store.fund_table()[0].index}))
        if report and len(table):
            paid, funds = own_news.dividends(table, stocks, quotes), store.fund_table()[0]
            with report:
                draw_report_button(lots, table, names, stocks, funds, *health_of(lots, table, names, stocks, funds, prices), paid, example)


def moved_html(table, names, known):
    """What helped and what hurt today: a sentence with both, and a map with a tile for each holding, as large as the money in it."""
    rows = pd.DataFrame({"company": [names.get(ticker, ticker) for ticker in table.index], "marketCap": table["value"], "change": table["change"], "linked": table.index.isin(list(known))}, index=table.index)
    gains, said = table["dayGain"].dropna(), []
    for word, ticker, tone in (("Helped most", gains.idxmax(), "up"), ("Hurt most", gains.idxmin(), "down")) if len(gains) else ():
        if abs(gains[ticker]) >= .005 and (gains[ticker] > 0) == (tone == "up"):
            said.append(f'{word}: {html.escape(_known_as(names.get(ticker, ticker), ticker))} <b class="{tone}"{live.figure(f"Day {ticker}")}>{dollars(gains[ticker], sign=True)}</b>')
    return company_map.own_html(rows, "What Moved Your Money Today", ". ".join(said) + "." if said else "", "A larger tile is more of your money. The stronger the color, the larger the move.")


def draw_since(lots, sales, stocks, colors, down):
    """What changed since the last visit, for the script that knows when that was."""
    names, quotes, table = _priced(lots, sales, stocks)
    symbol, index_name = own_news.chosen_index()
    closes, market = _closes(lots), data.load_bars(symbol)
    if table.empty or market.empty:
        return
    day, now = top.today_of(quotes, closes), quotes["price"].get(symbol)
    market = market["close"]
    if now and pd.notna(now) and day > market.index[-1]:
        market = pd.concat([market, pd.Series([float(now)], index=[day])])
    since_view.draw(lots, table, names, closes, market, index_name, market.index[-1], colors, down)


@st.fragment(run_every=REDRAW_EVERY)
def draw_owned(lots, sales, stocks, example, colors, down):
    """Every holding, the sectors they are in and all of them as one company."""
    if "open_stock" in st.session_state:  # a click only redraws this part, and only the whole page can go elsewhere
        st.rerun()
    names, quotes, table = _priced(lots, sales, stocks)
    funds = store.fund_table()[0]
    table = _with_dividends(table, lots, quotes)
    with blocks.block("holdings", "Holdings in This Example" if example else "Your Holdings"):

        def draw_overview(left):
            draw_holdings(table.loc[left], names, {*stocks["ticker"], *funds.index}, colors, down, example)
            st.html('<p class="pf-swipe">Swipe the table to see all its columns.</p>')
            if table.loc[left, "partlyPaid"].any():
                st.caption("Where only some purchases have a cost, the gain covers only those.")
            if sales and table["gain"].notna().any():
                st.caption("What you gained or lost on past sales is in the total at the top, not in this table.")

        rows = data.rows_of(list(table.index))
        # The same change as in the overview, which follows the market during the day
        rows["return1d"], rows["price"] = table["change"].fillna(rows["return1d"]), table["price"].fillna(rows["price"])
        scans_view.draw_own(rows, "portfolio", draw_overview, data.closes_of(rows.index))
        if example:
            st.caption("This is an example. Nothing of it is saved.")
        else:
            browser_store.say_where(
                "holdings", f"**Keep a copy: More, then Download.** Your holdings are only in this browser. {browser_store.CAN_VANISH} Import brings them back.",
                "Your holdings are saved in your account, so they're here in every browser you sign in to.",
            )
    if example:  # enough to see what it is, and the other views show the rest
        return
    # Only companies have sales and profits, so a portfolio of funds has no second block
    owned = table.index.isin(stocks["ticker"]).any()
    left, right = st.columns(2) if owned else (st.container(), None)
    with left:
        draw_allocation(lots, table, stocks, funds)
    if owned:
        with right:
            top.draw_company(table, lots, names, stocks, dollars)


def draw_returns(lots, sales, stocks, example, colors, down):
    """What the money earned in a year, what the holdings pay, and which of them helped."""
    names, quotes, table = _priced(lots, sales, stocks)
    found = top.measure(lots, sales, quotes, _closes([*lots, *sales]))
    editable = not example and store.chosen() != book.ALL
    left, right = st.columns(2) if len(table) else (st.container(), None)
    with left:
        if found.back is None:
            top.draw_no_return(lots, editable)
        else:
            top.draw_return(found, dollars)
    if len(table):
        with right:
            own_news.draw_dividends(own_news.dividends(table, stocks, quotes), table, names, dollars)
        helped_view.draw_helped(lots, sales, quotes, _closes([*lots, *sales]), stocks, names, colors, down, example)
        draw_history(lots, colors)


def mix_sentence(lines, index_name):
    """What today's mix would have done in the past five years, or since the first price that all of it has. lines is the mix and the index, by day."""
    begin = lines.index[-1] - pd.DateOffset(years=5)
    whole = lines.index[0] <= begin
    start = lines[lines.index <= begin].iloc[-1] if whole else lines.iloc[0]
    if not (start > 0).all():
        return ""
    mix, market = (lines.iloc[-1] / start - 1)
    when = "in the past five years" if whole else f"since {lines.index[0]:%B %Y}"
    said = lambda move: "hardly moved" if abs(move) < .005 else f"{'risen' if move > 0 else 'fallen'} {abs(move):,.0%}"
    first = f"Today's mix would have {said(mix)} {when}".replace("have hardly moved", "hardly have moved")
    return f"{first}. The {index_name} {'hardly moved' if abs(market) < .005 else f'rose {market:,.0%}' if market > 0 else f'fell {-market:,.0%}'}."


def draw_history(lots, colors):
    """The value of today's shares on every past day, next to the market."""
    closes = _closes(lots)
    index, index_name = own_news.chosen_index()
    worth, market = book.value_over_time(lots, closes), data.load_bars(index)
    if len(worth) < 20 or market.empty:
        return
    youngest = max(closes, key=lambda ticker: closes[ticker].index[0])
    lines = pd.DataFrame({"Your Holdings": worth, index_name: market["close"]}).dropna()
    if lines.empty:
        return
    with blocks.block("history", f"Your Mix Against the {index_name}", f"{mix_sentence(lines, index_name)} It counts the shares you own today, with dividends.".strip()):
        site_chart.lines(lines, colors, "portfolio_history", height=CHART_HEIGHT, candles=True, simple=True, span="5Y")
        note = f"The longest view starts on {worth.index[0]:%B} {worth.index[0].day}, {worth.index[0].year}, when {countries.short(youngest)} has its first price. " if len(closes) > 1 else ""
        custom = "Custom holdings aren't in it. " if any(book.is_custom(lot) for lot in lots) else ""
        st.caption(
            f"{note}{custom}This isn't your own record: it assumes you held today's shares all along. "
            f"People tend to own what has already done well, which makes the result look better than the choices were. {site_chart.CANDLES_NOTE}"
        )


def _options(stocks):
    """What the ticker box offers, the largest companies first and then the largest funds."""
    if country_choice.current() is countries.INDIA:
        ranked = stocks.sort_values("marketCap", ascending=False)
        return [*((row.ticker, row.company, "stock") for row in ranked.itertuples()), *((ticker, name, "etf") for ticker, name in indian_markets.FUNDS.items())]
    funds = data.load("fund_list").sort_values("assets", ascending=False)
    return [
        *((row.ticker, row.company, "stock") for row in stocks.sort_values("marketCap", ascending=False).itertuples()),
        *((ticker, name, "fund" if kind == "Mutual Fund" else "etf") for ticker, name, kind in zip(funds["ticker"], funds["name"], funds["kind"])),
    ]


def draw_try(lots, table, names, stocks, prices, colors, down):
    """What one more stock, named by the visitor, would change. Funds are those with daily prices here."""
    funds, _, fund_prices = store.fund_table()
    custom = {lot["ticker"] for lot in lots if book.is_custom(lot)}
    values = table["value"][[ticker for ticker in table.index if ticker not in custom]].dropna()
    if values.empty:
        return
    options = [option for option in _options(stocks) if option[0] in (prices if option[2] == "stock" else fund_prices)]
    try_view.draw(values, names, options, lambda tickers: _closes_with(fund_prices, prices, tickers), stocks.set_index("ticker")["sector"].to_dict(), funds, colors, down)


def draw_start(stocks, names, quotes):
    """What an empty portfolio starts with. Returns whether an example comes below it."""
    several = len(store.names()) > 1
    with blocks.block("start"):
        if several:  # the way back to the others
            top.draw_books(stocks, quotes)
        if store.chosen() == book.ALL:
            st.markdown("None of your portfolios has a holding yet. Open one of them from the name above to add some.")
            return False
        with st.container(key="portfolio_start"):
            st.html(f'<div class="pf-empty"><h1>{"This One Is Empty" if several else "See What You Really Own"}</h1><p>Add your stocks and see what they earned against the {own_news.chosen_index()[1]}, how much hangs on one company, and what is new.</p></div>')
            with st.container(key="portfolio_first_buttons", horizontal=True):
                st.button("Add Ticker", icon=":material/add:", type="primary", key="portfolio_first", on_click=editor.start)
                editor.upload_button(names, quotes, "start")
            st.caption("Import reads a screenshot, a CSV file or a pasted list.")
        if browser_store.IN_ACCOUNTS:
            with st.container(key="signed_out_start"):
                st.caption("Made one in another browser? [Sign in](/account) there and here, and it shows up in both.")
    return not several


def draw_portfolio(stocks, prices, limit, colors, on_save):
    """Draw the page. It describes the visitor's holdings and never names a stock to add, as that would be personal advice."""
    down = draw_styles(colors)
    one_page_report.draw_style(colors)
    own_news.draw_styles(colors, down)
    top.draw_styles(colors, down)
    editor.draw_styles(colors)
    scans_view.draw_style(colors)
    store.restore(stocks)
    if not store.is_ready():  # the browser answers within a moment, and the page runs again
        with blocks.block("start"):
            data.page_title("My Portfolio", "Opening your portfolio.")
        return
    try:
        names, quotes = store.market_data(stocks)
    except FileNotFoundError:
        data.missing("fetch_funds.py")
        return
    top.open_windows()
    if st.session_state.pop("portfolio_open_upload", False):
        editor.open_upload(names, quotes)
    if editor.is_open():
        editor.draw_editor(_options(stocks), names, quotes, on_save)
        return
    lots, sales = store.lots(), store.sales()
    example = not lots and not sales
    if example:
        if not draw_start(stocks, names, quotes):
            return
        lots, sales = store.example()
    quotes = _own(quotes, lots, sales)
    with st.container(key="portfolio_scripts"):  # nothing to see, so it takes no room
        if country_choice.current() is countries.US:
            visitor_tools.draw_report_script()
        visitor_tools.draw_script()
    if mine.is_on() and any(not book.is_custom(lot) and lot["ticker"] in quotes.index for lot in lots):
        draw_changed(lots, sales, stocks, prices, limit, example, colors, down)
        return
    draw_worth(lots, sales, stocks, prices, example, colors, down)
    if not example:
        if st.session_state.get("portfolio_view") != NEWS:  # where the same lines are
            draw_since(lots, sales, stocks, colors, down)
        if not own_risks_view.is_on():
            own_warnings_view.draw(list(dict.fromkeys(lot["ticker"] for lot in lots if not book.is_custom(lot))), colors)
    if own_risks_view.is_on():
        names, _, table = _priced(lots, sales, stocks)
        own_risks_view.draw_line(table, names, {lot["ticker"] for lot in lots if book.is_custom(lot)}, _known_as, colors, down, example)
    if not any(book.is_custom(lot) or lot["ticker"] in quotes.index for lot in lots):
        if sales:
            draw_returns(lots, sales, stocks, example, colors, down)
        return
    views = VIEWS if country_choice.current() is countries.US else VIEWS[:-1]  # Reasons are checked with reports to the SEC
    if st.session_state.get("portfolio_view_kept") not in views:
        st.session_state["portfolio_view_kept"] = HOLDINGS
    if st.session_state.get("portfolio_view") not in views:
        st.session_state["portfolio_view"] = st.session_state["portfolio_view_kept"]
    # Kept apart from the buttons, which Streamlit forgets while another page is open
    view = st.segmented_control("Show", views, required=True, key="portfolio_view", label_visibility="collapsed")
    st.session_state["portfolio_view_kept"] = view
    if view == HOLDINGS:
        draw_owned(lots, sales, stocks, example, colors, down)
    elif view == GROWTH:
        draw_returns(lots, sales, stocks, example, colors, down)
    elif view == RISK:
        names, _, table = _priced(lots, sales, stocks)
        draw_health(*health_of(lots, table, names, stocks, store.fund_table()[0], prices), names)
        draw_risk_check(lots, stocks, prices, limit, colors)
        draw_try(lots, table, names, stocks, prices, colors, down)
    elif view == REASONS:
        own_reasons_view.draw(lots, store.market_data(stocks)[0], stocks, example, colors, editor.start)
    else:
        names, _, table = _priced(lots, sales, stocks)
        own_news.draw_news(table, names)


def draw_changed(lots, sales, stocks, prices, limit, example, colors, down):
    """My Stocks around what changed: the name and the buttons, six views, and the chosen one."""
    mine.draw_style()
    names, quotes, table = _priced(lots, sales, stocks)
    with blocks.block("ms_top"):
        report = top.draw_head(stocks, names, quotes, lots, sales, example, adds=True)
        if note := st.session_state.get(store.NOTE):
            st.info(note.replace("$", "\\$"), icon=":material/info:")
        if missing := sorted({lot["ticker"] for lot in lots} - set(table.index)):
            st.caption(f"Not counted, because we have no price: {', '.join(map(countries.short, missing))}. You can edit your holdings and add your own price under Custom holdings.")
        if report and len(table):
            paid, funds = own_news.dividends(table, stocks, quotes), store.fund_table()[0]
            with report:
                draw_report_button(lots, table, names, stocks, funds, *health_of(lots, table, names, stocks, funds, prices), paid, example)
    if st.session_state.get("portfolio_view_kept") not in NEW_VIEWS:
        st.session_state["portfolio_view_kept"] = mine.OVERVIEW
    if st.session_state.get("portfolio_view") not in NEW_VIEWS:
        st.session_state["portfolio_view"] = st.session_state["portfolio_view_kept"]
    view = st.segmented_control("Show", NEW_VIEWS, required=True, key="portfolio_view", label_visibility="collapsed")
    st.session_state["portfolio_view_kept"] = view
    if own_risks_view.is_on():
        # The line that says how much money needs a look stands above the risks. The other views need only what it carries
        own_risks_view.draw_line(table, names, {lot["ticker"] for lot in lots if book.is_custom(lot)}, _known_as, colors, down, example, shown=view == RISKS)
    if view in (mine.OVERVIEW, mine.CHANGES, HOLDINGS):
        saved = {ticker: {"why": why} for ticker, why in own_reasons_view.EXAMPLES.items()} if example else own_reasons_view.load()
        draw_live(view, lots, sales, stocks, saved, example, colors, down)
        mine.draw_script()
    if view == HOLDINGS:
        draw_owned(lots, sales, stocks, example, colors, down)
    elif view == GROWTH:
        draw_returns(lots, sales, stocks, example, colors, down)
    elif view == REASONS:
        own_reasons_view.draw(lots, names, stocks, example, colors, editor.start)
    elif view == RISKS:
        draw_health(*health_of(lots, table, names, stocks, store.fund_table()[0], prices), names)
        draw_risk_check(lots, stocks, prices, limit, colors)
        draw_try(lots, table, names, stocks, prices, colors, down)
    elif view == mine.CHANGES:
        companies = [ticker for ticker in table.index if ticker in set(stocks["ticker"])]
        watchlist_view.draw_lines(companies)
        own_news.draw_headlines(companies)


@st.fragment(run_every=REDRAW_EVERY)
def draw_live(view, lots, sales, stocks, saved, example, colors, down):
    """What follows the market while it is open: the money, and what the browser needs to say what changed."""
    names, quotes, table = _priced(lots, sales, stocks)
    found = top.measure(lots, sales, quotes, _closes([*lots, *sales]))
    _, totals = xray.measure_value(book.as_rows(lots), quotes)
    table = _with_dividends(table, lots, quotes)
    companies = [ticker for ticker in table.index if ticker in set(stocks["ticker"])]
    mine.draw_own("portfolio", mine.portfolio_rows(table, names, lots, stocks, saved), mine.soon_of(portfolio_news.coming(pulse_view.events(portfolio_news.AHEAD_DAYS), companies, pulse_view.this_day())), example)
    if view == mine.CHANGES:
        mine.draw_part("changes")
        return
    draw_facts(table, totals or NOTHING, found, strip=True)
    if view == HOLDINGS:
        return
    mine.draw_part("over")
    with blocks.block("ms_money", f"Your Money Against the {found.index_name}"), st.container(key="ms_money"):
        top.draw_over_time(found, lots, colors, dollars, not example and store.chosen() != book.ALL, example)
        if moved := mine.moved_html(table, names, dollars):
            st.html(moved)
    mine.draw_part("cards")


def _with_dividends(table, lots, quotes):
    """With dividends, as in the total at the top. Two gains that differ by them look like a mistake."""
    owned_prices = {ticker: float(price) for ticker, price in quotes["price"].dropna().items()}
    return book.with_dividends(table, top.returns.received(lots, owned_prices, {lot["ticker"]: data.load_payouts(lot["ticker"]) for lot in lots if not book.is_custom(lot) and lot["date"] and lot["cost"]}))


REASONS_METHOD = """
**Are My Reasons Still True?**

- **What we check:** three reasons, with each company's yearly reports to the SEC: sales that grow 20% or more, a profit in each of the last
  five years, and an operating profit of $20 or more from each $100 of sales. Growth and margins need two years in a row.
- **Weaker** means 10% to 20% growth, or $15 to $20. **No Longer True** is anything lower, or a loss. We chose these lines.
- **What happened to other companies** is counted from SEC filings that start in 2010 to 2022 and are followed to 2025, with sales of $100 million
  or more and companies that no longer exist. It says nothing about share prices.
- **Not checked:** banks, insurers, real estate companies, funds, and what you write in your own words.
"""


RISKS_METHOD = """- **Risks, Stock by Stock** has four facts on each company. A **serious warning** is one of five that it gave the SEC in the past four months: broken
  debt terms, past figures withdrawn, an auditor that resigned, or a notice from its exchange about its price, size or a missing report.
  **Debt due soon** is from its newest report. It is amber where cash, short-term investments, money that came in since, unused credit
  and a year of its own cash don't cover it, or don't cover a year of spending. Banks, insurers, utilities, car dealers and property companies replace
  old debt with new as a rule, so theirs has no color. **New shares** is the rating of Share Dilution Risk. **Profit forecasts** is the change
  over three months, with at least three analysts. We read unused credit from the words of the report. Where they aren't clear, or a loan
  changed since, the page says so and gives no color.
"""


CHANGES_METHOD = """- **What Changed in Your Companies** covers the past 92 days: results, cash, analysts' forecasts, loans, deals, warnings, large owners, insiders and who
  runs the company. **Worse** means that sales and profit both fell, forecasts were cut by at least 10%, or there was a serious warning. **Better** means that sales and profit
  both rose, forecasts were raised by at least 10%, or a year's own cash turned positive. Good and bad news together is **Mixed**. Most changes have no direction.
  None of this says where the share price goes.
- **How often it was wrong.** A program reads the filings. On January 2, 2027 we held it against the filings of 95 companies picked at random: all 124 changes called
  better, worse or mixed were right. In the test before, one company was called better while its quarter had turned into a loss, and we repaired that rule.
  Notes about a chief executive or finance chief who comes or leaves are less sure: 4 of 90 were wrong. So each line links to its filing.
"""


def draw_portfolio_method():
    """The Portfolio page's section of the How it works page."""
    covered = "about 1,200 US stocks and 105 popular funds" if country_choice.current() is countries.US else f"{len(data.load("stocks")):,} Indian stocks and two funds"
    # India has no Risk Monitor, so a link to it would lead nowhere
    explained = " The numbers beside them are\n  explained on the page [Risk Monitor](what-happens-next?part=companies)." if country_choice.current() is countries.US else ""
    with st.expander("How the Portfolio Risk Check Works"):
        st.markdown(data.words(
            f"""
- **"They Act Like"** is the number of separate bets: the average volatility of your holdings divided by
  the volatility of the whole portfolio, squared. Ten equal, unrelated stocks score 10. Ten stocks in
  lockstep score 1. Researchers call it the squared diversification ratio.
- **A broad index fund counts as about one bet,** because one thing moves it: the market. A low number in
  a portfolio of index funds isn't a problem in itself.
- **Share of Risk** is how much of the portfolio's variance each holding causes. It depends on the
  holding's size, its own swings and how closely it follows the rest.
- **Overexposed** means a sector at least {xray.SECTOR_GAP * 100:.0f} points above SPY's share, or one company
  above {xray.COMPANY_LIMIT:.0%}. These limits are judgment calls.

- **What If You Moved Your Money?** adds the stock you name at the share you choose and shrinks every other holding by the
  same proportion. Both mixes are then measured over the same days of the past year. If you own the stock already, the share comes on top of that. **Usual Yearly Swing**
  is the yearly volatility, **Deepest Fall** the largest drop from a high to a later low.

**Limits**

- **One year of history.** Stocks often move together more in a crash, so real overlap can be higher.
- **Today's weights are applied to the whole year.** This describes the current mix, not your actual returns.
- **Funds are only partly visible.** Yahoo lists their ten largest holdings, so company totals are a
  minimum, and its fund sectors can differ slightly from the official ones used for stocks.
- **Coverage is limited** to {covered}. Custom holdings count in the total
  value but not in the risk check. Options and short positions aren't supported.
- **Holdings with under {xray.MIN_HISTORY} days of returns** are left out of the risk figures.

**Health Check**

- **The three facts** under Risk use the same math as this check. The sector is the one furthest above the market's share, or your
  largest one if none is at least {xray.SECTOR_GAP * 100:.0f} points above it.
- **Warning Signs** are the red flags explained on this page. **Nothing Found** means that the checks we could run raised none. It
  isn't a sign that a stock is good.
- **Forecasts Cut** means that analysts expect at least {-health.CUT:.0%} less profit over the next 12 months than they did 90 days ago, that
  more of them cut than raised, and that at least {health.LEAST_ANALYSTS} follow the company.
- **The warning line** is what companies told the SEC in the past four months, such as broken debt terms or an auditor
  that resigned. We look every trading evening, at US companies with at least $50 million of assets.{explained}
{CHANGES_METHOD if mine.is_on() else ""}{RISKS_METHOD if own_risks_view.is_on() else ""}- **Late Report** is a company's own notice to the SEC from the past month. India's companies have no such notice in our data.
{REASONS_METHOD if country_choice.current() is countries.US else ""}
**Value and Gains**

- **Total Gain or Loss** is the price now against the cost you entered, plus your past sales and the dividends since each purchase date.
  The table of your holdings counts the same way, without the sales.
- **Your True Yearly Return** is the money-weighted return, which spreadsheets call XIRR. Purchases are money that goes in. Sales and
  dividends are money that comes out, and what you still own counts at the latest price. A dividend counts on the first day on which a
  buyer no longer got it. Under a year, you see the return of the whole time, because a yearly one would exaggerate a short time.
  Enter shares and costs as they are after stock splits.
- **You Are Ahead or Behind** compares with an index that is bought and sold on the same days for the same amounts. The chart shows both. Its candles leave out money that you
  added or took out: that day's candle starts at the value of the day before plus the new money. If your sales took out more
  than the index would have had, the money would have run out.
- **Your Portfolio as One Company** adds up your part of every company's sales, profit and debt: owning a thousandth of a company is a
  thousandth of its sales. The index counts each company by its size. Growth is the newest quarter against the same one a year before,
  for companies whose quarter fits their year. Debt is measured in years of profit and leaves out financial companies. Companies whose
  figures don't fit their own published P/E are left out and named.
- **What Helped and What Hurt** takes each purchase and asks what the same money would have made in the index you pick, bought on the same
  day. Sales and dividends count as money taken out on their day. Under Since I Bought, purchases need a cost and a date, and the
  differences add up to the amount you are ahead or behind at the top of the page. Under the other periods each holding counts from
  the start of the period at that day's closing price. For the USA each index is a fund that follows it, so its dividends count too.
- **The sectors** there are judged by the fund that holds the sector's companies of the S&P 500. What a stock made beyond that fund is put
  down to the stock, and what the fund made beyond the index to the sector.
- **Yearly Dividends** are today's rates times your shares, before tax.
- **Your Mix Against an Index** applies today's shares to past prices. It isn't what you earned.
            """
        ))
