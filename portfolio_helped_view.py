"""What Helped and What Hurt on the Portfolio page: how many dollars each holding put the visitor ahead of the same money in an
index, or behind it. Only drawing happens here. The math is in portfolio_return.helped()."""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import blocks
import countries
import country_choice
import portfolio_health as health
import portfolio_news_view as own_news
import portfolio_return as returns
import portfolio_top_view as top
import tables
import tool_data as data

PERIOD = "portfolio_period"
BOUGHT = "Since I Bought"
PERIODS = {"1 Month": pd.DateOffset(months=1), "3 Months": pd.DateOffset(months=3), "This Year": None, "1 Year": pd.DateOffset(years=1), "3 Years": pd.DateOffset(years=3), "5 Years": pd.DateOffset(years=5)}
MOST_BARS = 12
# Each sector has a fund that holds its companies of the S&P 500. India has none with a price history here.
SECTORS = {
    "Information Technology": "XLK", "Financials": "XLF", "Health Care": "XLV", "Energy": "XLE", "Industrials": "XLI", "Consumer Discretionary": "XLY",
    "Consumer Staples": "XLP", "Utilities": "XLU", "Communication Services": "XLC", "Materials": "XLB", "Real Estate": "XLRE",
}


def money(value, sign=False):
    """An amount in the visitor's currency, without cents."""
    lead = ("+" if value >= 0 else "\u2212") if sign else ""
    return lead + countries.exact(abs(value), country_choice.current(), 0)


def _start(period, last_day):
    return pd.Timestamp(last_day.year, 1, 1) - pd.Timedelta(days=1) if period == "This Year" else last_day - PERIODS[period]


def by_choice(table, sectors, against):
    """Where the whole difference comes from: {"sectors", "stocks", "rest"} in money, or None if it can't be split.

    sectors maps a ticker to its sector, and against(ticker, fund) is what helped() finds for that ticker next to the fund of its
    sector. What a stock did beyond its sector's fund is the choice of the stock. What that fund did beyond the index is the choice of
    the sector. rest is all that has no sector: funds, gold and bonds.
    """
    stocks, known = 0.0, []
    for ticker in table.index:
        if fund := SECTORS.get(sectors.get(ticker)):
            beside = against(ticker, fund)
            if len(beside) != 1 or beside["lots"].iloc[0] != table.loc[ticker, "lots"]:
                return None
            stocks += beside["effect"].iloc[0]
            known.append(ticker)
    if len(known) < 2:
        return None
    return {"sectors": table.loc[known, "effect"].sum() - stocks, "stocks": stocks, "rest": table.drop(index=known)["effect"].sum() if len(known) < len(table) else None}


def split_sentence(parts):
    amount = lambda value: f'<b class="pf-{"up" if value > 0 else "down"}">{money(value, sign=True)}</b>'
    said = [f'the sectors {amount(parts["sectors"])}', f'the choice of stocks within them {amount(parts["stocks"])}']
    if parts["rest"] is not None:
        said.append(f'funds and the rest {amount(parts["rest"])}')
    return f"Where that came from: {', '.join(said)}."


def draw_helped(lots, sales, quotes, closes, stocks, names, colors, down, example=False):
    symbol, name = own_news.chosen_index()
    day = top.today_of(quotes, closes)
    market, prices = top.market_until(symbol, quotes, day), top.prices_of(quotes)
    payouts = {ticker: data.load_payouts(ticker) if ticker in prices else None for ticker in closes}
    found = lambda start=None, index=market, only=None: returns.helped(
        [lot for lot in lots if only in (None, lot["ticker"])], [sale for sale in sales if only in (None, sale["ticker"])], prices, closes, payouts, index, day, start)
    dated = found() if len(market) else pd.DataFrame()
    periods = [*([BOUGHT] if len(dated) else []), *PERIODS]
    with blocks.block("effects", "What Helped and What Hurt", f"How much more or less each holding made than the same money in the {html.escape(name)} on the same days."):
        own_news.draw_index_choice()
        if market.empty:
            st.caption(f"The prices of the {name} can't be loaded right now. Try again in a few minutes.".replace("$", "\\$"))
            return
        st.session_state[PERIOD] = next(period for period in (st.session_state.get(f"{PERIOD}_kept"), periods[0] if len(dated) else "1 Year") if period in periods)
        period = st.segmented_control("Period", periods, key=PERIOD, required=True, label_visibility="collapsed", on_change=lambda: st.session_state.update({f"{PERIOD}_kept": st.session_state[PERIOD]}))
        before = market.index[market.index <= _start(period, market.index[-1])] if period != BOUGHT else []
        start = before[-1] if len(before) else None
        table = dated if period == BOUGHT else found(start) if len(before) else dated.head(0)
        if table.empty:
            st.caption("There are no prices from that far back for your holdings.")
            return
        said = sentence(table, name, period, example)
        if country_choice.current() is countries.US:
            parts = by_choice(table, dict(zip(stocks["ticker"], stocks["sector"])), lambda ticker, fund: found(start, top.market_until(fund, quotes, day), ticker))
            said += f"</p><p class='pf-from'>{split_sentence(parts)}" if parts else ""
        st.html(f'<p class="pf-said">{said}</p>')
        _draw_bars(table, colors, down)
        _notes(len(lots) + len(sales), table, period)
        with st.expander("Every Holding in Numbers"):
            _draw_table(table, name, names, colors, down)


def sentence(table, name, period, example=False):
    """What the holdings made, what the index would have made, and the one holding that decided most of the gap."""
    when = "Since the first purchase" if period == BOUGHT else "So far this year" if period == "This Year" else f"Over the past {period.removeprefix('1 ').lower()}"
    whose, who = ("the example's", "the example") if example else ("your", "you")
    name, gap = html.escape(name), table["effect"].sum()
    amount = lambda value: f"<b>{money(value, sign=True)}</b>"
    place = lambda value: f'{money(abs(value))} {"ahead" if value >= 0 else "behind"}'
    lead = f'{when}, {whose} holdings made {amount(table["gain"].sum())}. The same money in the {name} would have made {amount(table["indexGain"].sum())}, so {who} {"is" if example else "are"} <b class="pf-{"up" if gap >= 0 else "down"}">{place(gap)}</b>.'
    if len(table) < 2:
        return lead
    most = table["effect"].abs().idxmax()
    better = int((table["effect"] > 0).sum())
    return (
        f'{lead} <b>{html.escape(countries.short(most))}</b> made the biggest difference: with that money in the {name} instead, {who} would be {place(gap - table.loc[most, "effect"])}. '
        f'{better} of {len(table)} holdings did better than the {name}.'
    )


def _draw_bars(table, colors, down):
    effect = table["effect"].rename({ticker: f"{countries.short(ticker)} (sold)" if sold == "all" else countries.short(ticker) for ticker, sold in table["sold"].items()})
    if len(effect) > MOST_BARS:  # the rest go into one bar, so that the bars still add up
        kept = effect.abs().nlargest(MOST_BARS - 1).index
        rest = effect[~effect.index.isin(kept)]
        effect = pd.concat([effect[effect.index.isin(kept)], pd.Series({f"{len(rest)} others": rest.sum()})])
    effect = effect.iloc[::-1]
    # The amount stands beside the name, because next to a long bar it would lie over the names on a phone
    said = [f"{who}  <b>{money(value, sign=True).replace('$', '&#36;')}</b>" for who, value in effect.items()]
    figure = go.Figure(go.Bar(x=effect, y=said, orientation="h", width=0.6, marker={"color": [colors["up"] if value > 0 else down for value in effect]}, hovertemplate="%{y}<extra></extra>"))
    figure.update_xaxes(showgrid=False, showticklabels=False, zeroline=True, zerolinecolor=colors["muted"], fixedrange=True)
    figure.update_yaxes(showgrid=False, title=None, type="category", fixedrange=True, tickfont={"color": colors["ink"]})
    figure.update_layout(height=40 + 32 * max(len(effect), 3), margin={"t": 10, "b": 10, "l": 10, "r": 10}, showlegend=False)
    blocks.draw_figure(figure, key="portfolio_effects", config={"displayModeBar": False})


def _notes(purchases, table, period):
    notes = ["The bars add up to the whole difference. Dividends are included" + ("" if own_news.index_with_dividends() else ", but the index leaves its own out") + ", and so is what was sold."]
    if period != BOUGHT:
        notes.append("Shares count from the start of the period, or from the day you bought them if you entered a later date.")
        if late := list(table.index[table["late"]]):
            notes.append(f"{', '.join(map(countries.short, late))} {'has' if len(late) == 1 else 'have'} a shorter price history, so {'it counts' if len(late) == 1 else 'they count'} from the first price.")
    counted = int(table["lots"].sum())
    if counted < purchases:
        notes.append(f"{counted} of {purchases} purchases are counted. " + ("The others have no date or cost, or no prices." if period == BOUGHT else "The others were sold earlier or have no past prices."))
    notes.append("Being ahead or behind over a short time, or because of one holding, can be luck.")
    st.caption(" ".join(notes).replace("$", "\\$"))


def _draw_table(table, name, names, colors, down):
    index = f"{name} Made" if len(name) < 12 else "Index Made"
    shown = pd.DataFrame({
        "Ticker": [countries.short(ticker) for ticker in table.index],
        "Name": [health.short_name(names.get(ticker, "")) + {"all": ", sold", "part": ", partly sold"}.get(sold, "") for ticker, sold in table["sold"].items()],
        "Difference": table["effect"].to_numpy(), "You Made": table["gain"].to_numpy(), index: table["indexGain"].to_numpy(), "Money In": table["money"].to_numpy(),
    })
    tone = lambda value: f"color: {colors['up']}" if value > 0 else f"color: {down}" if value < 0 else ""
    signed = lambda value: money(value, sign=True)
    number = st.column_config.NumberColumn
    tables.draw(
        shown.style.map(tone, subset=["Difference"]).format({"Difference": signed, "You Made": signed, index: signed, "Money In": money}),
        hide_index=True, row_height=36, height=36 * (min(len(shown), 15) + 1) + 3, key="portfolio_effect_table", under={"Ticker": "Name"}, first=15,
        column_config={
            "Ticker": st.column_config.TextColumn(width=countries.ticker_width(table.index, 70)), "Difference": number(help="What the holding made, less what the same money would have made in the index"),
            "You Made": number(help="With dividends and sales"), index: number(help=f"What the same money in the {name} would have made over the same days"),
            "Money In": number(help="What the shares cost, or what they were worth at the start of the period"),
        },
    )
