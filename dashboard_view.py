"""The Market Dashboard: the whole market on one page, in words and pictures a child can follow."""

import html

import pandas as pd
import streamlit as st

import blocks
import market_board
import market_today as market
import research_view as research
import today_view as today
import tool_data as data
import visitor_tools

MOVERS = 5  # rows in each of the short lists
LARGEST = 150  # companies whose headlines count as market news
CHART_HEIGHT = 350
NEWS_ROWS = 9


def draw_styles(colors):
    down = market_board.FALLING["light" if colors["surface"] == "#ffffff" else "dark"]
    st.html(f"""<style>
    .block-container:has(.st-key-dashboard) {{max-width: 1560px;}}
    .st-key-dashboard {{gap: .75rem;}}
    .st-key-dashboard [class*="st-key-block_"] {{padding: 1rem 1.1rem; gap: .5rem;}}
    .hero.md-hero {{background: {colors['surface']}; border: 1px solid {colors['line']}; color: {colors['ink']};}} .hero.md-hero p {{color: {colors['muted']};}} .hero.md-hero p b {{color: {colors['ink']};}} /* green would say that the market rose */
    .md-hero {{padding: .8rem 1.3rem; border-radius: 16px; gap: .5rem 1.8rem; justify-content: space-between;}}
    .md-hero .finding {{font-size: var(--number); margin: 0;}}
    .hero.md-hero p {{font-size: var(--text); max-width: none; margin: .1rem 0 0;}}
    .hero.md-hero figure {{flex: 0 0 auto; display: flex; align-items: center; gap: .9rem;}}
    .md-dots {{display: flex; gap: .3rem;}}
    .md-dots i {{width: 1.35rem; height: 1.35rem; border-radius: 50%; display: grid; place-items: center; font-style: normal; font-size: .7rem; line-height: 1; color: {colors['surface']};
      animation: md-in .5s ease-out backwards; animation-delay: calc(var(--n) * 40ms);}}
    .md-dots .md-u {{background: {colors['up']};}} .md-dots .md-f {{background: {colors['herd']};}} .md-dots .md-d {{background: {down};}}
    @keyframes md-in {{from {{transform: scale(.4); opacity: 0;}}}}
    @media (prefers-reduced-motion: reduce) {{.md-dots i {{animation: none;}}}}
    .hero.md-hero figcaption {{color: {colors['ink']}; font-size: var(--text); margin: 0;}}
    .md-list {{list-style: none; margin: 0 !important; padding: 0 !important; font-variant-numeric: tabular-nums; font-size: var(--table);}}
    .md-list li {{margin: 0 !important; padding: 0 !important; border-top: 1px solid {colors['line']};}}
    .md-list li:first-child {{border-top: 0;}}
    .md-list a {{display: flex; align-items: baseline; gap: .7rem; padding: .4rem 0; color: {colors['ink']}; text-decoration: none; line-height: 1.35;}}
    .md-list li:has(> a + span) {{display: flex; align-items: baseline; gap: .7rem;}}  /* a stock, where only its name is the link */
    .md-list a:has(+ span) {{min-width: 0; margin-right: auto;}}
    .md-list a:is(:hover, :focus-visible) b {{text-decoration: underline;}}
    .md-list b {{font-weight: 500;}}
    .md-list a > span:nth-child(2) {{flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: {colors['muted']};}}
    .md-list .md-title {{flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
    .md-list time {{color: {colors['muted']}; font-size: var(--small); white-space: nowrap;}}
    @media (max-width: 1080px) {{
      .st-key-md_below [data-testid="stHorizontalBlock"] {{flex-direction: column; gap: .75rem;}}
      .st-key-md_below [data-testid="stColumn"] {{width: 100%; flex: 1 1 auto;}}
    }}
    @media (max-width: 640px) {{
      .st-key-dashboard {{gap: .6rem;}}
      .st-key-dashboard [class*="st-key-block_"] {{padding: .8rem .85rem;}}
      .md-hero {{padding: .8rem .95rem; border-radius: 14px;}}
      .hero.md-hero figure {{gap: .4rem .6rem; flex: 1 1 100%; min-width: 0; flex-wrap: wrap;}}
      .md-dots i {{width: 1.2rem; height: 1.2rem;}}
      .md-list li:nth-child(n+4) {{display: none;}}
      .md-list .md-title {{white-space: normal; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;}}
    }}
    </style>""")


# ---------------------------------------------------------------- parts

def hero_html(snapshot, table, now):
    up, flat, down = market.out_of_ten(table)
    state = market.freshness(snapshot, now)
    marks = [("md-u", "▲")] * up + [("md-f", "")] * flat + [("md-d", "▼")] * down
    dots = "".join(f'<i class="{kind}" style="--n: {n}">{arrow}</i>' for n, (kind, arrow) in enumerate(marks))
    if state["open"]:
        verb = "is up" if up == 1 else "are up"
    else:
        verb = "went up"
    index = next((item for item in snapshot["indexes"] if item["symbol"] == "^GSPC"), None)
    rare = research.rare_text("^GSPC", index["change"]) if index and index.get("change") is not None else ""
    rows = [(item["name"], research.percent(item["change"], 2), round(item["change"], 5)) for item in snapshot["indexes"] if item.get("change") is not None][:4]
    shared = research.share("move", "The Market in Numbers", market.plain_title(snapshot, table, now), {"type": "bars", "rows": rows}, f"{state['detail']} {up or 'None'} of every 10 stocks {verb}. {rare}", part="US Stocks")
    return (
        f'<div class="hero md-hero"><div><h1 class="finding">{market.plain_title(snapshot, table, now)}</h1>'
        f'<p role="status"><b>{state["label"]}.</b> {html.escape(state["detail"])}{f" {rare}" if rare else ""}</p></div>'
        f'<figure><div class="md-dots" aria-hidden="true">{dots}</div>'
        f"<figcaption>{market.rose_and_fell(table)}</figcaption></figure>{shared}</div>"
    )


def no_prices():
    with blocks.block("intro"):
        data.page_title("Market Dashboard", "Prices haven't been collected yet.")
        data.missing("fetch_market.py")


def draw_top(colors):
    """What the market did, above the lists of US stocks."""
    snapshot = today.latest()
    if snapshot is None:
        no_prices()
        return
    draw_styles(colors)
    visitor_tools.draw_script()
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    with st.container(key="dashboard"):
        st.html(hero_html(snapshot, market.stock_table(snapshot), today.now()))


def draw_method():
    with st.expander("How This Page Works"):
        st.markdown(
            "**Industry map.** Prices and sales are those of the middle stock among the 1,200 largest and most-traded ones, so one giant can't decide an industry. Industries with fewer than five of them are left out. "
            "Warnings and insider buying are counted over all companies here. Warnings need at least 10 checked companies, and banks and insurers aren't checked. "
            "Insiders buy for many reasons, and none of the four signals tells where a price goes next.\n\n"
            "**What stands behind each name.** Sectors and kinds of stocks are measured with a fund that holds many of them, so the price is the price of one share of that fund.\n\n"
            "**Out of every 10 stocks** is a rounded share of the 1,200 largest and most-traded stocks in BullArrow."
        )
        today.draw_market_method()
        today.draw_last_check()


def share_movers(name, period, ranked, notes, through):
    """The Share button of the open list."""
    top = ranked.head(5)
    first, move = top.iloc[0], lambda change: research.percent(change, 1)
    note = notes.get(first["ticker"])
    title = f"{research.short_name(first['company'])} {'rose' if first['change'] > 0 else 'fell'} {research.size(first['change'])}{'' if period == '1 Day' else f' in {period.lower()}'}."
    st.html(research.share("move", f"{name}, {pd.Timestamp(through):%B} {through.day}", title, {"type": "bars", "rows": [(research.short_name(row.company), move(row.change), round(row.change, 4)) for row in top.itertuples()]},
                           f"What we know about it: {note}." if note else "", "share-corner", "Big Movers"))
