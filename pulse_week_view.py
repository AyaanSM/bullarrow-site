"""The opening page of Market Pulse: what companies and their insiders did in the past week, each with what usually followed or what it means.
Only drawing happens here. market_pulse.py picks the events, and pulse_view.py draws the page behind each "See All" and has the rest.

The USA's page opens with companies' warnings to the SEC, by how many such companies went bankrupt (warning_odds.py). India's exchanges
charge for showing announcements, so its page has industries, bonus shares and dividends.
"""

import html
import re

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import market_pulse as pulse
import price_signals as signals
import research_view as research
import tool_data as data
import warning_odds as odds
import what_next_view as next_view

ROWS = 5  # events in a block
BUYERS, DEALS, KINDS = 7, 4, 4  # and in some of them, so that both columns end level. A phone shows ROWS - 1 buyers
NAMES = 4  # companies beside a warning before the rest are only counted
ENDS = 4  # industries at the top and at the bottom
RED = "#cf2b2b"
SAID = {  # a warning about one company, after its name
    "debt": "lenders can ask for their money early", "listing_price": "too small to stay on its exchange", "listing_late": "its exchange warned it about a late report",
    "accounts": "past accounts can't be relied on", "auditor_left": "its auditor won't continue", "auditor_changed": "it replaced its auditor",
    "late": "its report is late", "layoffs": "large job cuts or closures", "writedown": "it wrote down what it owns",
}
KIND = {**{sign: words[:1].upper() + words[1:] for sign, words in SAID.items()}, "listing_late": "Exchange warned about a late report", "auditor_left": "Auditor won't continue",
        "auditor_changed": "Replaced the auditor", "late": "Report is late", "writedown": "Wrote down what it owns"}
FEW = '<span class="pw-few">Too few</span>'


def draw_styles(c):
    st.html(f"""<style>
    [data-testid="stMain"]:has(.tl-head) {{background: {c['page']};}}
    .st-key-pw_top {{position: relative;}} .st-key-pw_top [data-testid="stElementContainer"]:has(.share-corner) {{top: 0; right: 0;}} .pw-top {{padding-right: 6rem;}} .pw-top .page-title {{margin: 0 0 .3rem; text-wrap: balance;}} .pw-top p {{margin: 0; line-height: 1.5; max-width: 60em;}} .pw-top a {{color: {c['link']}; font-weight: 600;}}
    .pw-top .pw-label {{color: {c['muted']}; font-size: var(--small);}} .st-key-block_pw_industries h3 {{margin: .5rem 0 0; padding: 0; font-size: var(--small); font-weight: 600; color: {c['muted']};}}
    .pw {{list-style: none; margin: 0 !important; padding: 0 !important; line-height: 1.4;}}
    .pw li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .1rem 1rem; align-items: start; margin: 0 !important; padding: .65rem 0 !important; border-top: 1px solid {c['line']};}}
    .pw li:first-child {{border-top: 0;}}
    .pw a {{color: {c['link']}; text-decoration: none;}} .pw a:hover {{text-decoration: underline;}} .pw b {{font-weight: 600;}}
    .pw small {{display: block; color: {c['muted']}; font-size: var(--small);}}
    .pw .pw-end {{text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap;}} .pw .pw-end a {{text-decoration: underline;}}
    .pw-who {{grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: .15rem 1rem;}} .pw-few {{color: {c['muted']}; font-weight: 400;}}
    .pw-bar {{grid-column: 1 / -1; height: 6px; border-radius: 3px; background: {c['panel']}; overflow: hidden; margin: .15rem 0 .25rem;}} .pw-bar i {{display: block; height: 100%; border-radius: 3px; background: {RED};}}
    .pw-more {{border-top: 1px solid {c['line']};}} .pw-more summary {{cursor: pointer; font-weight: 600; min-height: 2.75rem; line-height: 2.75rem;}}
    .pw-up {{color: {c['up']};}} .pw-down {{color: {RED};}}
    .pw-note {{color: {c['muted']}; font-size: var(--small); line-height: 1.5; margin: 0;}} .pw-note a {{color: {c['link']}; text-decoration: underline;}}
    [class*="st-key-block_pw_"] {{padding: 1.1rem 1.2rem; gap: .5rem;}}
    [class*="st-key-mp_rows_see"] .mp-row {{min-height: 2.75rem; border-top: 1px solid {c['line']}; font-weight: 600;}}
    @media (max-width: 900px) {{
      .st-key-pw_pair [data-testid="stHorizontalBlock"] {{flex-direction: column; gap: .75rem;}} .st-key-pw_pair :is([data-testid="stColumn"], [data-testid="stColumn"] > [data-testid="stVerticalBlock"]) {{display: contents;}}
      .st-key-pw_pair [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > * {{width: 100%; height: auto; flex: 0 0 auto;}} .st-key-pw_pair [data-testid="stVerticalBlock"] > :has(> .st-key-block_mp_rest) {{order: 9;}} /* the rest comes last */
    }}
    @media (max-width: 640px) {{.st-key-block_pw_bought .pw li:nth-child(n + {ROWS}) {{display: none;}} .st-key-block_pw_industries .mp-flows li {{grid-template-columns: minmax(0, 1fr) auto; gap: .3rem 1rem;}} .st-key-block_pw_industries .mp-bar {{grid-column: 1 / -1; grid-row: 2; height: .6rem;}}
      [class*="st-key-block_pw_"] {{padding: .85rem;}} .pw-top {{padding-right: 0;}} .pw-top .page-title {{padding-right: 4.8rem;}}}}
    </style>""")


def day_text(day):
    return f"{pd.Timestamp(day):%b} {pd.Timestamp(day).day}"


def linked(url, text):
    return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{text}</a>'


def signed(value, digits=0):
    """+4% in green, or nothing for a stock without a price that far back."""
    if pd.isna(value):
        return ""
    text = f"{value:+.{digits}%}".replace("-", "−")
    return text[1:] if not text.strip("+−0.%") else f'<span class="pw-{"up" if value > 0 else "down"}">{text}</span>'


# ---------------------------------------------------------------- the USA's blocks

def warnings_html(warned, counted, large, named):
    """The kinds of warnings, the worst first, each with the companies that gave it. Milder ones are folded unless they hold the newest warning. A large company has its own count, as those rarely fail."""
    rows, more, newest = [], [], set(warned.loc[warned["filed"].eq(warned["filed"].max()), "sign"])
    for sign, given in warned.groupby("sign", sort=False):
        rate = counted.loc[sign]
        known = next_view.enough(rate)
        shown = [named(ticker) for ticker in given["ticker"].head(NAMES)]
        if len(given) > NAMES:
            shown.append(f"and {len(given) - NAMES} more")
        about = ""
        if known and given["large"].any() and sign in large.index:
            big = large.loc[sign]
            about = f'<small>At the largest companies, with ${odds.LARGE / 1e9:.0f} billion of assets or more: {big["bankrupt"]:,} of {big["cases"]:,}.</small>'
        (rows if len(rows) < KINDS or sign in newest else more).append(f'<li><b>{html.escape(KIND[sign])}</b><b class="pw-end">{next_view.in_100(rate["rate"]) if known else FEW}</b>'
                    f'<span class="pw-bar"><i style="width: {rate["rate"] if known else 0:.0%}"></i></span><span class="pw-who">{"".join(f"<span>{one}</span>" for one in shown)}</span>{about}</li>')
    folded = f'<details class="pw-more"><summary>Show {len(more)} More {"Kind" if len(more) == 1 else "Kinds"}</summary><ul class="pw">{"".join(more)}</ul></details>' if more else ""
    return f'<ul class="pw">{"".join(rows)}</ul>{folded}'


def buyers_html(bought, named, moves):
    rows = ""
    for one in bought.head(BUYERS).itertuples():
        who = re.sub(r"\s+et al\.?$", " and others", one.who, flags=re.IGNORECASE) if one.people == 1 else f"{one.people} insiders"
        days = day_text(one.first) if one.first == one.last else f"{day_text(one.first)} to {day_text(one.last)}"
        move = signed(moves.get(one.ticker))
        rows += (f'<li><div>{named(one.ticker)}<small>{html.escape(who)}, {days}</small></div>'
                 f'<div class="pw-end"><b>{countries.money(one.value)}</b>{f"<small>Past 3 months {move}</small>" if move else ""}</div></li>')
    return f'<ul class="pw">{rows}</ul>'


def deals_html(deals, named):
    return '<ul class="pw">' + "".join(
        f'<li><div>{research.joined([named(ticker) for ticker in one.tickers])}<small>{html.escape(one.text)}</small></div><div class="pw-end">{linked(one.url, day_text(one.day))}</div></li>'
        for one in deals.head(DEALS).itertuples()) + "</ul>"


def warned_lately(day):
    """(each company's most serious warning of the past week, all counts, those of large companies, the share without a warning), or None."""
    counted, quiet = next_view.load()
    listed = data.load("warnings")
    if counted is None or listed.empty:
        return None
    large, _ = next_view.load(odds.LARGER)
    listed = listed[listed["ticker"].isin(data.scan_table().index) & listed["sign"].isin(counted.index)]
    warned = pulse.worst_warnings(listed, counted["rate"], day)
    return (warned, counted, large, quiet) if len(warned) else None


def opening(warned, counted, named):
    """(the title, the sentences under it) from the week's warnings."""
    first = warned.iloc[0]
    newest = warned[warned["filed"].eq(warned["filed"].max()) & warned["ticker"].ne(first["ticker"])]
    since = day_text(warned.attrs["since"])
    title = f"{len(warned):,} US Companies Gave the SEC a Warning Since {since}" if len(warned) > 1 else f"One US Company Gave the SEC a Warning Since {since}"
    rate = counted.loc[first["sign"]]
    lead = f'The most serious is about {named(first["ticker"])}: {SAID[first["sign"]]}.'
    if next_view.enough(rate):
        lead += f' After that warning, about {next_view.in_100(rate["rate"])} companies went bankrupt within two years{", and most did not" if rate["rate"] < .5 else ""}.'
    if len(newest):
        told = [f'{named(one.ticker)} ({SAID[one.sign]})' for one in newest.head(2).itertuples()]
        if len(newest) > 2:
            told.append(f"{len(newest) - 2} more")
        lead += f' New on {day_text(newest["filed"].iloc[0])}: {research.joined(told)}.'
    return title, lead


def see_all(rows, key, title, texts):
    """The last line of a block, which opens the page with all of them. rows is the component of pulse_view.py."""
    rows(f"see_{key}", f'<button class="mp-row" data-key="{key}"><span class="mp-name">{html.escape(title)}</span><span class="mp-pill">{html.escape(texts[key])}</span></button>')


def draw_usa(found, texts, named, day, rows, draw_rest):
    lately, moves = warned_lately(day), data.scan_table()["return3m"]
    bought, deals = pulse.largest_buys(found.get("insiders"), day), pulse.deals([found.get(key) for key in ("stakes", "mergers")], day)
    if lately:
        warned, counted, large, quiet = lately
        title, lead = opening(warned, counted, named)
        shared = [(KIND[row.sign], f"{next_view.in_100(counted.loc[row.sign, 'rate'])} bankrupt within two years") for row in warned.drop_duplicates("sign").itertuples() if next_view.enough(counted.loc[row.sign])][:3]
    else:
        title, lead, shared = "What Companies and Insiders Did Lately", "No company here gave the SEC a serious warning in the past week.", []
    head(title, lead, shared, day)
    with st.container(key="pw_pair"):
        left, right = st.columns(2, gap="small")
        with left:
            if lately:
                with blocks.block("pw_warned", "How Serious Are These Warnings?", "Of 100 companies that gave the same warning, how many went bankrupt within two years."):
                    st.html(warnings_html(warned, counted, large, named))
                    st.html(f'<p class="pw-note">Without a warning, it was {next_view.in_100(quiet["rate"]).lower()}. Counted from SEC records, {int(counted["firstYear"].min())} to {int(counted["lastYear"].max())}. It says what happened to others, not what these will do. <a href="what-happens-next" target="_self">See Every Filing</a></p>')
            if len(deals):
                with blocks.block("pw_deals", "Mergers, Offers and Large Stakes", "The largest companies first. The day opens the filing.", fill=True):
                    st.html(deals_html(deals, named))
                    for key, words in (("mergers", "See All Takeovers and Mergers"), ("stakes", "See All Large Stakes")):
                        if key in texts:
                            see_all(rows, key, words, texts)
        with right:
            if len(bought):
                with blocks.block("pw_bought", "Where Insiders Bought the Most", "Directors, bosses and owners of more than 10%, in the past week."):
                    st.html(buyers_html(bought, named, moves))
                    st.html('<p class="pw-note">A purchase alone says little. A year after insiders bought, 37 in 100 stocks beat the S&amp;P 500, about the same as at other companies of their size.</p>')
                    see_all(rows, "insiders", "See All Insider Trades", texts)
            draw_rest({"mergers" if len(deals) else "", "stakes" if len(deals) else "", "insiders" if len(bought) else ""}, set(lately[0]["ticker"]) if lately else set())


# ---------------------------------------------------------------- India's blocks

def industries_html(groups):
    """The industries at both ends, with bars from a middle line."""
    ends = [("Best", groups.head(ENDS)), ("Worst", groups.tail(ENDS))] if len(groups) > 2 * ENDS else [("", groups)]
    most = groups["return1m"].abs().max() or 1
    line = lambda name, move: f'<li><span>{html.escape(str(name))}</span><i class="mp-bar"><i class="mp-{"up" if move >= 0 else "down"}" style="--w: {abs(move) / most * 50:.1f}%"></i></i><b>{signed(move, 1)}</b></li>'
    return "".join(f'{f"<h3>{title}</h3>" if title else ""}<ul class="mp-flows">{"".join(line(name, move) for name, move in part["return1m"].items())}</ul>' for title, part in ends)


def splits_html(table, day, named):
    return '<ul class="pw">' + "".join(
        f'<li><div>{named(one.ticker)}<small>{html.escape(one.text)}</small></div><div class="pw-end">{day_text(one.day)}</div></li>'
        for one in pulse.within(table, day, pulse.PAST).head(ROWS).itertuples()) + "</ul>"


def paid_html(table, day, named, paid, prices):
    """The past month's dividends, each with its part of the stock's price. paid is {(ticker, day): the amount}."""
    rows = ""
    for one in pulse.within(table, day, pulse.PAST).head(ROWS).itertuples():
        price, amount = prices.get(one.ticker), paid.get((one.ticker, one.day))
        part = f"<small>{amount / price:.1%} of its price</small>" if amount and pd.notna(price) and price else ""
        rows += f'<li><div>{named(one.ticker)}<small>Too late since {day_text(one.day)}</small></div><div class="pw-end"><b>{html.escape(one.amount)} a share</b>{part}</div></li>'
    return f'<ul class="pw">{rows}</ul>'


def draw_india(found, texts, named, day, rows, draw_rest):
    groups = signals.group_strength(data.core_table(), "industry").sort_values("return1m", ascending=False).dropna(subset=["return1m"])
    if len(groups):
        rose, best, worst = int(groups["return1m"].gt(0).sum()), groups.iloc[0], groups.iloc[-1]
        title = f"{'Only ' if rose and rose < len(groups) / 4 else ''}{rose or 'None'} of {len(groups)} Indian Industries Rose in a Month"
        told = [f'{html.escape(str(name))}, where the typical stock {"rose" if move > 0 else "fell"} {abs(move):.1%}' for name, move in ((groups.index[0], best["return1m"]), (groups.index[-1], worst["return1m"]))]
        head(title, f"Best: {told[0]}. Worst: {told[1]}.", [(str(name), f"{move:+.1%}") for name, move in groups["return1m"].iloc[[0, 1, -1]].items()], day)
    else:
        head("What Is New in Indian Stocks", "", [], day)
    with st.container(key="pw_pair"):
        left, right = st.columns(2, gap="small")
        with left:
            if len(groups):
                with blocks.block("pw_industries", "The Best and Worst Industries", "What the typical stock of each did in a month: half did better and half worse. Industries with at least five stocks."):
                    st.html(industries_html(groups))
                    see_all(rows, "industries", "See All Industries", texts)
            draw_rest({"industries", "bonus", "paid-dividends"} if len(groups) else {"bonus", "paid-dividends"})
        with right:
            if "bonus" in texts:
                with blocks.block("pw_bonus", "Who Split Shares or Gave Bonus Shares?", "Owners have more shares and the price fell to match, so what they own is worth the same."):
                    st.html(splits_html(found["bonus"], day, named))
                    see_all(rows, "bonus", "See All Splits and Bonus Shares", texts)
            if "paid-dividends" in texts:
                with blocks.block("pw_paid", "Dividends That New Buyers Just Missed", "Whoever bought before the day shown gets the money. Later buyers don't.", fill=True):
                    paid = data.load("actions")
                    paid = paid[paid["kind"].eq("dividend")]
                    st.html(paid_html(found["paid-dividends"], day, named, dict(zip(zip(paid["ticker"], pd.to_datetime(paid["date"])), paid["amount"])), data.scan_table()["price"]))
                    see_all(rows, "paid-dividends", "See All Dividends", texts)


# ---------------------------------------------------------------- the page

def head(title, lead, shared, day):
    """The answer of the page as its title. lead is HTML. shared are the rows of a shared picture."""
    with st.container(key="pw_top"):
        st.html(f'<header class="tl-head pw-top"><p class="pw-label">Market Pulse</p><h1 class="page-title">{html.escape(title)}</h1><p>{lead}</p></header>')
        if shared:
            st.html(research.share("move", f"Market Pulse, {research.day_name(day)}", title, {"type": "list", "rows": shared}, place="share-corner", view="Movers", part="Market Pulse"))


def draw(found, texts, names, day, c, rows, draw_rest):
    """found is {row: its events} and texts {row: what stands beside it}. rows(key, html) draws lines that open a row, and draw_rest(taken) the
    list of those that have no block of their own."""
    draw_styles(c)
    named = lambda ticker: research.link(ticker, names.get(ticker, countries.short(ticker)))
    (draw_usa if country_choice.current() is countries.US else draw_india)(found, texts, named, day, rows, draw_rest)
