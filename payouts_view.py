"""Dividends and Splits, a part of the Markets page's Calendar: the last day to buy a stock for its next dividend, whether the
company earns what it pays, and which coming splits are those of companies whose price fell. fetch_calendar.py collects the days once a day.
"""

import html

import pandas as pd
import streamlit as st

import blocks
import market_look as look
import market_today as market
import research_view as research
import stock_view
import today_view as today
import tool_data as data
import us_holidays
import visitor_tools
from market_sections import draw_heading

VIEW = "Dividends and Splits"
MOST = 10
SPLITS = 6
LARGE, FROM_SIZE = 10e9, 1e9  # dollars, for the first chip and for the highest yields
CLOSE = 16  # the hour in New York
MOST_YIELD = 25  # percent. Above it, the yearly dividend is likely an old or an extra one
AGREE = .1  # how close Yahoo's share of profit and our own have to be
RAISED = (.02, .6)
HOME = "United States"


def day_text(day):
    day = pd.Timestamp(day)
    return f"{day:%a, %b}&nbsp;{day.day}"


def last_buy(own):
    """The last trading day before own, on which buying the stock still brings the dividend."""
    day = pd.Timestamp(own) - pd.Timedelta(days=1)
    while not us_holidays.trades_on(day):
        day -= pd.Timedelta(days=1)
    return f"{day:%Y-%m-%d}"


def dollars(value):
    return f"${value:,.3f}".rstrip("0") if round(value, 2) != round(value, 3) else f"${value:,.2f}"


def with_profit(dividends, stocks):
    """Adds the share of the profit that is paid out (NaN where two ways to count it differ, and for property companies), and whether the company raised it."""
    about = stocks.drop_duplicates("ticker").set_index("ticker").reindex(dividends["ticker"])
    share = dividends["yearly"].to_numpy() / about["trailingEps"].where(about["trailingEps"] > 0).to_numpy()
    sure = (abs(about["payoutRatio"].to_numpy() - share) <= AGREE * pd.Series(share).clip(lower=1).to_numpy()) & about["sector"].ne("Real Estate").to_numpy()
    out = dividends.assign(ofProfit=pd.Series(share, index=dividends.index).where(sure), home=about["country"].eq(HOME).to_numpy())
    return out.assign(loss=(about["trailingEps"] < 0).to_numpy())


def news_tag(row):
    """What changed about the dividend, as a tag, or None. Dividends set in other money change with its rate, so only American companies get one."""
    if not row.home:
        return None
    if pd.notna(row.change) and abs(row.change) >= .005:
        return ("g", f"Raised {research.size(row.change)} in a Year") if row.change > 0 else ("r", f"Cut {research.size(row.change)} in a Year")
    return None


def row_html(row, ahead):
    paid = f"Paid {pd.Timestamp(row.paid):%b}&nbsp;{pd.Timestamp(row.paid).day}" if row.paid else "Pay Day Not Known Yet"
    when = f"Last Day to Buy {day_text(row.buy)}, {paid}" if ahead else f"{paid}, Last Day to Buy Was {day_text(row.buy)}"
    tags = [tag for tag in (news_tag(row),) if tag]
    if row.loss:
        tags.append(("a", "Made a Loss"))
    elif row.ofProfit > 1:
        tags.append(("a", "Pays More Than It Earns"))
    if pd.notna(row.last):
        tags.append(("", f"{'Last Time' if ahead else 'Pays'} {dollars(row.last)} a Share"))
    known = pd.notna(row.ofProfit)
    part = f'<div class="rw-part"><div class="rw-share"><i class="{"rw-over" if row.ofProfit > 1 else ""}" style="--w: {min(row.ofProfit, 1):.2f}"></i></div><span>{row.ofProfit:.0%} of Its Profit</span></div>' if known else '<div class="rw-part"></div>'
    return f'<li><div class="rw-name"><b>{research.link(row.ticker, row.company)}</b><span>{when}</span></div><div class="rw-usual"><b>{row.yieldNow:.1f}%</b><span>a Year</span></div>{part}{look.tags_html(tags)}</li>'


def split_html(row):
    fewer = row.before > row.after
    words = f"Every {row.before:g} Shares Become {row.after:g}" if fewer else f"Every {row.before:g} Share{'s' if row.before != 1 else ''} Become{'s' if row.before == 1 else ''} {row.after:g}"
    tags = [("a", "Reverse Split") if fewer else ("g", "Split")]
    if pd.notna(row.year):
        tags.append(("r" if row.year < 0 else "", f"{'Fell' if row.year < 0 else 'Rose'} {research.size(row.year)} in a Year"))
    return f'<li><div class="rw-name"><b>{research.link(row.ticker, row.company)}</b><span>{day_text(row.date)}</span></div><div class="rw-words">{words}</div>{look.tags_html(tags)}</li>'


def split_words(splits):
    reverse = int((splits["before"] > splits["after"]).sum())
    fell, known = int((splits["year"] < 0).sum()), int(splits["year"].notna().sum())  # around its split a stock's past year is left blank
    title = f"{'All' if reverse == len(splits) else reverse} {'of the ' if reverse != len(splits) else ''}{len(splits)} Coming Splits Are Reverse Splits" if reverse else "Coming Splits"
    about = "A reverse split turns many shares into one, so the price looks higher and what you own is worth the same. Companies often do it after a long fall, because an exchange can remove stocks that trade below $1." if reverse else "A split cuts each share into smaller ones. What you own is worth the same."
    if reverse and fell:
        about += f" {fell} of the {known} whose past year we know fell." if known < len(splits) else f" {fell} of these {known} fell over the past year."
    return title, about


def hero_html(dividends):
    ahead = dividends[dividends["ahead"]]
    late, count = len(dividends) - len(ahead), len(dividends)
    large = ahead[ahead["marketCap"] >= LARGE]
    if late * 2 >= count:
        title = f"For {late} of {count} Coming Dividends, It's Too Late to Buy the Stock."
    else:
        title = f"{len(ahead)} Dividends Can Still Be Had. For {late} Others, It's Too Late to Buy the Stock."
    named = [f"{html.escape(research.short_name(row.company))} on {pd.Timestamp(row.buy):%B} {pd.Timestamp(row.buy).day}" for row in large.nlargest(3, "marketCap").sort_values("buy").itertuples()]
    detail = f"{f'The last day to buy is close for the largest payers: {research.joined(named)}. ' if named else ''}The next morning the price usually opens lower by about the dividend, so buying just before earns nothing extra."
    rows = [(research.short_name(row.company), today.day_text(pd.Timestamp(row.buy)), row.yieldNow / 100) for row in large.nlargest(5, "marketCap").sort_values("own").itertuples()]
    shared = research.share("move", "Last Day to Buy", title, {"type": "list", "rows": [row[:2] for row in rows]}, "The last day to buy each stock for its next dividend.", view="Calendar") if rows else ""
    return look.hero("Dividend Deadlines", title, detail, shared)


def draw(colors):
    now = f"{today.now().tz_convert(market.NEW_YORK):%Y-%m-%d}"
    dividends, splits = data.load("dividend_days"), data.load("splits")
    if len(dividends):
        dividends = dividends.assign(paid=dividends["paid"].fillna(""), yieldNow=dividends["yield"])
        dividends = dividends[(dividends["own"] > now) | (dividends["paid"] >= now)]
        clock = today.now().tz_convert(market.NEW_YORK)
        buy = dividends["own"].map({own: last_buy(own) for own in dividends["own"].unique()})
        dividends = dividends.assign(buy=buy, ahead=buy.gt(now) | buy.eq(now) & (clock.hour < CLOSE))
        dividends = with_profit(dividends[dividends["yieldNow"] > 0], data.load("stocks"))
    splits = splits[splits["date"] >= now] if len(splits) else splits
    if dividends.empty and splits.empty:
        with blocks.block("cal_dividends"):
            draw_heading(VIEW, "No dividend or split is on the calendar right now.")
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    parts = []
    if len(dividends):
        ahead, gone = dividends[dividends["ahead"]], dividends[~dividends["ahead"]]
        lists = {
            "Largest Companies": ahead.nlargest(MOST, "marketCap").sort_values(["buy", "marketCap"], ascending=[True, False]),
            "Highest Yields": ahead[(ahead["marketCap"] >= FROM_SIZE) & (ahead["yieldNow"] <= MOST_YIELD)].sort_values("yieldNow", ascending=False),
            "Raised Most": ahead[(ahead["marketCap"] >= FROM_SIZE) & ahead["home"] & (ahead["change"] >= .005)].sort_values("change", ascending=False),
            "Paid Soon, Too Late to Buy": gone[gone["marketCap"] >= LARGE].sort_values(["paid", "marketCap"], ascending=[True, False]),
        }
        choices = {name: look.Choice("".join(row_html(row, row.ahead) for row in rows.head(MOST).itertuples())) for name, rows in lists.items() if len(rows)}
        parts += [
            hero_html(dividends),
            look.own_line([[row.ticker, research.short_name(row.company), f"until {pd.Timestamp(row.buy):%B} {pd.Timestamp(row.buy).day}"] for row in ahead.itertuples()], "Dividends You Can Still Get on Your Watchlist"),
            look.card("dividends", "Who Pays, and Whether Profit Covers It", "The percentage is a year of dividends against today's price. The bar is how much of the past year's profit goes to owners.", choices,
                      "A dividend is never certain. A company can cut it, and a very high percentage often means that the price fell because investors expect that.") if choices else "",
        ]
    if len(splits):
        returns = data.load("price_returns").drop_duplicates("ticker").set_index("ticker")["price1y"]
        splits = splits.assign(year=splits["ticker"].map(returns))
        sizes = splits["ticker"].map(data.load("stocks").drop_duplicates("ticker").set_index("ticker")["marketCap"])
        shown = splits.loc[sizes.sort_values(ascending=False).index[:SPLITS]].sort_values("date")
        parts.append(look.plain_card(*split_words(splits), "".join(split_html(row) for row in shown.itertuples()), f"The {len(shown)} largest companies of {len(splits)}." if len(splits) > SPLITS else "", "rw-splits"))
    with st.container(key="rw_page"):
        look.draw(*parts)
        if len(dividends):
            draw_all(dividends)
        if len(splits) > SPLITS:
            draw_splits(splits)
        with st.expander("How This Page Works"):
            st.markdown(METHOD)
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()


def draw_all(dividends):
    with st.expander(f"All {len(dividends)} Dividends in a Table"):
        stock_view.draw_clickable(
            pd.DataFrame({
                "Ticker": dividends["ticker"], "Company": dividends["company"], "Last Day to Buy": [today.day_text(pd.Timestamp(day)) for day in dividends["buy"]],
                "Paid": [today.day_text(pd.Timestamp(day)) if day else "" for day in dividends["paid"]], "A Year": dividends["yearly"], "Of the Price": dividends["yieldNow"], "Of Profit": dividends["ofProfit"] * 100,
            }), "cal_dividend_rows", row_height=36, height=36 * (min(len(dividends), 13) + 1) + 3, placeholder="",
            column_config={
                "Ticker": st.column_config.TextColumn(width=70), "Company": st.column_config.TextColumn(width=190),
                "A Year": st.column_config.NumberColumn(format="$%.2f", help="Dollars per share, for the whole year"), "Of the Price": st.column_config.NumberColumn(format="%.1f%%", help="The yearly dividend divided by the price of a share"),
                "Of Profit": st.column_config.NumberColumn(format="%.0f%%", help="The yearly dividend divided by the profit per share of the past twelve months"),
            },
        )
        st.caption("Click a ticker or a name to open its page. Source: Yahoo Finance.")


def draw_splits(splits):
    with st.expander(f"All {len(splits)} Splits in a Table"):
        stock_view.draw_clickable(
            pd.DataFrame({"Ticker": splits["ticker"], "Company": splits["company"], "Day": [today.day_text(day) for day in pd.to_datetime(splits["date"])], "Split": [f"{after:g} for {before:g}" for before, after in zip(splits["before"], splits["after"])], "Past Year": splits["year"] * 100}),
            "cal_split_rows", row_height=36, height=36 * (min(len(splits), 13) + 1) + 3, placeholder="",
            column_config={"Ticker": st.column_config.TextColumn(width=70), "Past Year": st.column_config.NumberColumn(format="%+.0f%%")},
        )


METHOD = f"""
- **The last day to buy** is the trading day before what exchanges call the ex-dividend date. Whoever owns the stock at that day's close gets the dividend, even after selling later. The days come from Yahoo Finance and can still change.
- **We leave a dividend out** when Yahoo's calendar and its list of past dividends don't fit together, so a company that isn't here can still pay one.
- **The share of profit** is a year of dividends against the profit per share of the past twelve months. It stays empty where our number and Yahoo's differ by more than {AGREE * 100:.0f} points, and for property companies, whose
  profit is lowered by bookkeeping costs for their buildings. One bad year can make it look worse than it is.
- **Raised and Cut** compare the last payment with the one a year earlier, for American companies whose payments are regular.
- **Highest Yields** and **Raised Most** are for companies worth $1 billion or more, and Paid Soon from $10 billion.
"""
