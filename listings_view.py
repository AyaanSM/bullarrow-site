"""New Companies, a part of the Markets page's Calendar: companies that began trading in the past year against the market, and ones expected soon."""

import html

import pandas as pd
import streamlit as st

import blocks
import listings_engine as listings
import market_look as look
import research_view as research
import tables
import today_view as today
import tool_data as data
import visitor_tools
from market_sections import draw_heading

VIEW = "New Companies"
MOST = 10
FEWEST = 8  # settled companies in a sector, for its bar


def size_text(value):
    if pd.isna(value):
        return ""
    return f"${value / 1e12:.1f}T" if value >= 999.5e9 else f"${value / 1e9:,.1f}B" if value >= 1e9 else f"${value / 1e6:,.0f}M"


def name_html(row, known):
    """The name, which links to the company's page if there is one."""
    return research.link(row.ticker, row.company) if row.ticker in known else html.escape(research.short_name(row.company))


def row_html(row, known):
    day = f"{row.listed:%b} {row.listed.day}, {row.listed.year}"
    behind = row.vsMarket
    tags = [("g" if behind > 0 else "r", f"{abs(behind) * 100:,.0f} Points {'Ahead of' if behind > 0 else 'Behind'} the Market")] if pd.notna(behind) else []
    if row.days < listings.SETTLED_DAYS:
        tags.append(("", "Under a Month Old"))
    elif row.belowHigh <= listings.NEAR_HIGH and row.sinceFirst > 0:
        tags.append(("", "Near Its High"))
    if text := size_text(row.marketCap):
        tags.append(("", f"Worth {text}"))
    return (
        f'<li><div class="rw-name"><b>{name_html(row, known)}</b><span>Since {day}, {html.escape(row.industry)}</span></div>{look.move_html(row.sinceFirst, 0)}'
        f'<div class="rw-part">{look.two_html(row.sinceFirst)}</div>{look.tags_html(tags)}</li>'
    )


def coming_html(row):
    return f'<li><div class="rw-name"><b>{html.escape(research.short_name(row.company))}</b><span>{html.escape(row.ticker)}</span></div>{look.tags_html([("", f"Expected {today.day_text(pd.Timestamp(row.date))}")])}</li>'


def hero_html(facts, table):
    trail = 1 - facts["ahead"] / facts["count"]
    most = trail >= .5
    share = f"{research.tenths(trail if most else 1 - trail)}"
    title = f"{share} New Companies {'Did Worse' if most else 'Did Better'} Than the Market Since Their First Day."
    detail = f"The typical one {'fell' if facts['median'] < 0 else 'rose'} {research.size(facts['median'])}, while the S&amp;P 500 {'fell' if facts['marketMedian'] < 0 else 'rose'} {research.size(facts['marketMedian'])} over the same time. {facts['ahead']} of {facts['count']} are ahead."
    top = table[table["days"] >= listings.SETTLED_DAYS].nlargest(5, "sinceFirst")
    rows = [(research.short_name(row.company), research.percent(row.sinceFirst), round(min(row.sinceFirst, 3), 4)) for row in top.itertuples()]
    return look.hero("New in the Past Year", title, detail, research.share("move", "New Companies", title, {"type": "bars", "rows": rows}, "These five did best since their first day.", view="Calendar"))


def sectors_html(table):
    """The typical result by sector, for those with enough companies that traded for a month."""
    settled = table[table["days"] >= listings.SETTLED_DAYS]
    groups = settled.groupby("sector")["sinceFirst"].agg(["count", "median"])
    groups = groups[groups["count"] >= FEWEST].sort_values("median", ascending=False)
    if len(groups) < 3:
        return ""
    rows = "".join(f'<li><div class="rw-name"><b>{html.escape(name)}</b><span>{int(row["count"])} Companies</span></div>{look.two_html(row["median"])}<b>{research.percent(row["median"])}</b></li>' for name, row in groups.iterrows())
    return look.plain_card("The Typical New Company by Sector", "Half did better than this since their first day, and half did worse.", rows, kind="rw-sum")


def open_known(shown, key, known):
    row = tables.opened(st.session_state[key])
    if row is not None:
        ticker = shown["Ticker"].iloc[row]
        if ticker in known:
            data.stock_view.open_stock(ticker)
        else:
            st.toast(f"{ticker} is too small or too new for a full page here.")


def draw_all(table, known):
    with st.expander(f"All {len(table)} Companies in a Table"):
        found = listings.pick(table, "All")
        shown = pd.DataFrame({
            "Ticker": found["ticker"], "Company": found["company"], "Industry": found["industry"], "First Day": found["listed"],
            "Since First Day": found["sinceFirst"] * 100, "Against SPY": found["vsMarket"] * 100, "Below High": found["belowHigh"] * 100, "Size": found["marketCap"] / 1e6,
        })
        number = st.column_config.NumberColumn
        tables.draw(
            shown, hide_index=True, row_height=36, height=36 * (min(len(shown), 12) + 1) + 3, placeholder="n/a", key="listing_rows",
            on_select=lambda: open_known(shown, "listing_rows", known), selection_mode="single-cell",
            column_config={
                "Ticker": st.column_config.TextColumn(width=70), "Company": st.column_config.TextColumn(width=210),
                "First Day": st.column_config.DateColumn(format="MMM D, YYYY"),
                "Since First Day": number(format="%+.0f%%", help="From the first day's close to the latest one"),
                "Against SPY": number(format="%+.0f%%", help="Percentage points ahead of or behind SPY since that day"),
                "Below High": number(format="%.0f%%", help="Below the highest close so far"), "Size": number(format="$%,.0fM", help="Company value in millions"),
            },
        )


def draw(colors):
    raw, funds, coming = data.load("new_listings"), data.load("funds"), data.load("coming_listings")
    if raw.empty or data.benchmark() not in funds:
        with blocks.block("list"):
            draw_heading(VIEW, "The list of new companies isn't here right now.")
            data.missing("fetch_listings.py")
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    known, table = set(data.load("stocks")["ticker"]), listings.measure(raw, funds[data.benchmark()])
    settled = table[table["days"] >= listings.SETTLED_DAYS]
    lists = {
        "Largest": listings.pick(table, "Largest"), "Newest": listings.pick(table, "All"),
        "Rose Most": settled[settled["sinceFirst"] > 0].sort_values("sinceFirst", ascending=False), "Fell Most": settled[settled["sinceFirst"] < 0].sort_values("sinceFirst"),
    }
    choices = {name: look.Choice("".join(row_html(row, known) for row in rows.head(MOST).itertuples())) for name, rows in lists.items() if len(rows)}
    now = f"{today.now():%Y-%m-%d}"
    coming = coming[pd.to_datetime(coming["date"]) >= now] if len(coming) else coming
    if len(coming):
        choices["Expected Soon"] = look.Choice("".join(coming_html(row) for row in coming.sort_values("date").itertuples()), f"Expected Soon ({len(coming)})")
    facts = listings.summary(table)
    through = funds[data.benchmark()].dropna().index[-1]
    with st.container(key="rw_page"):
        look.draw(
            hero_html(facts, table) if facts else "",
            look.own_line([[row.ticker, research.short_name(row.company), f"{research.percent(row.sinceFirst)} since {row.listed:%B} {row.listed.day}"] for row in table.itertuples()], "New Companies on Your Watchlist"),
            look.card("listings", "How Each One Has Done", "From the close of its first day. A full bar to either side is 100% or more.", choices, f"Through {through:%B} {through.day}. Days of coming companies often move, and some never start trading.", "rw-moves"),
            sectors_html(table),
        )
        draw_all(table, known)
        with st.expander("How This Page Works"):
            st.markdown(METHOD)
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()


METHOD = f"""
- **Since the first day** starts at that day's closing price, because the price of the offering itself isn't in the free data. Someone who got shares in the offering did better or worse than this.
- **The market** is SPY, a fund that follows the S&P 500, over the same days and with its dividends.
- **The summary** at the top leaves out companies that have traded for less than {listings.SETTLED_DAYS} days, and so do Rose Most, Fell Most and the sectors.
- **Who is here:** companies whose first price ever was in the past year. Funds, blank-check companies and companies that only moved to another exchange are left out. Largest starts at $10 billion.
- **A fall of 90% or more** is common among the smallest ones. Many of them combine shares again and again, and the prices here count that in. The list is renewed every Saturday. Source: Yahoo Finance.
"""
