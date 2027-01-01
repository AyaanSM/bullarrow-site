"""The groups that a stock's page is sorted into, and the short form that a part has on a phone.

    with stock_lines.group("the-price"):
        with stock_lines.block("estimates", "Analyst Estimates", short=stock_lines.estimates(expected)):
            ...

On a computer a block looks as every block does. On a phone it shows its main figures, and a press opens the rest. The
finished pages of bullarrow.com are the same file for every screen, so the styles decide which of the two it is. No script is
needed to open one: its head is a checkbox. company_page.py's script opens the one that a link leads to, and all of them at
once for a visitor who picked the full page with switch().
"""

import html
import re

import numpy as np
import pandas as pd
import streamlit as st

import moat_checks
import stock_brief as brief
import stock_facts as facts
import wording

GROUPS = {
    "the-price": "Is the Price Fair?", "the-business": "Business", "the-financials": "Financials", "the-people": "People", "the-news": "News and Reports",
}


def style(c):
    c = {**c, "down": "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"}
    chevron = f'content: ""; position: absolute; right: 4px; top: 18px; width: 9px; height: 9px; border-right: 2px solid {c["soft"]}; border-bottom: 2px solid {c["soft"]}; transform: rotate(45deg); pointer-events: none;'
    folded = '.st-key-company [class*="st-key-block_"]:has(> * .co-line > input'
    st.html(f"""<style>
    [class*="st-key-group_"] {{gap: 16px;}}
    .co-group {{margin: 14px 0 0; padding: 0; font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.3; color: {c["ink"]}; scroll-margin-top: calc(var(--bar) + 60px);}}
    .co-line > input, .co-line > :is(.main, .co-short, .co-aside, .co-all), .co-length {{display: none;}}
    @media (min-width: 641px) {{
      .co-line.phone {{height: 0; overflow: hidden;}}
      .st-key-company :has(> [data-testid="stHtml"] > .co-line.phone) {{position: absolute; width: 1px;}}
    }}
    @media (max-width: 640px) {{
      [class*="st-key-group_"] {{gap: 0; background: {c["surface"]}; border: solid {c["line"]}; border-width: 1px 0;}}
      .co-group {{margin: 0; padding: 18px 16px 14px; font-size: var(--number); line-height: 32px;}}
      .st-key-company [class*="st-key-group_"] [class*="st-key-block_"] {{border: 0; border-top: 1px solid {c["rule"]}; border-radius: 0; padding: 14px 16px;}}
      .st-key-company [class*="st-key-block_"]:has(> * .co-line) {{padding-top: 0; padding-bottom: 0;}}
      {folded}:checked) {{padding-bottom: 18px;}}
      {folded}:not(:checked)) > :not(:has(.co-line)) {{display: none;}}
      .st-key-company [class*="st-key-block_"] .block-head.co-line {{position: relative; padding: 12px 30px 12px 0;}}
      .co-line .block-title {{font-size: var(--text) !important; line-height: 24px !important; font-weight: 600;}}
      .co-line .main {{display: block; margin: 0; padding: 0; font-size: var(--text); line-height: 22px; color: {c["muted"]};}}
      .co-line > .co-short {{display: table; width: calc(100% + 30px); margin: 8px 0 0; border-collapse: collapse; font-size: var(--table); line-height: 20px; font-variant-numeric: tabular-nums;}}
      .co-line > .co-short + .co-short {{margin-top: 18px;}}
      .co-short :is(th, td) {{padding: 6px 0 6px 6px; border: 0; border-top: 1px solid {c["rule"]}; text-align: right; font-weight: 400; vertical-align: top; color: {c["ink"]}; background: none;}}
      .co-short thead th {{border-top: 0; padding-top: 2px; font-size: var(--small); color: {c["muted"]};}}
      .co-short :is(th, td):first-child {{padding-left: 0; text-align: left; color: {c["muted"]};}} .co-short tr.own > * {{font-weight: 600; color: {c["ink"]};}}
      .co-short td:not(.long) {{white-space: nowrap;}} .co-short td.long {{text-align: left; padding-left: 12px;}} .co-short th:has(+ .long) {{white-space: nowrap;}}
      .co-short .up {{color: {c["up"]};}} .co-short .down {{color: {c["down"]};}}
      .co-line > .co-all {{display: inline-block; margin: 8px 0 2px; font-size: var(--text); line-height: 24px; font-weight: 500; color: {c["accent"]}; text-decoration: underline; text-underline-offset: 3px;}}
      .co-line > .co-aside {{display: block; margin-top: 6px; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
      .co-length {{display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin: 2px 0 6px; padding: 4px; border-radius: 12px; background: {c["tint"]};}}
      .co-length button {{min-height: 40px; border: 0; border-radius: 9px; background: none; font: inherit; font-size: var(--text); font-weight: 500; color: {c["muted"]}; cursor: pointer;}}
      .co-length button[aria-pressed=true] {{background: {c["surface"]}; color: {c["accent"]}; box-shadow: 0 1px 3px rgb(0 0 0 / .14);}}
      .co-length button:focus-visible {{outline: 2px solid {c["accent"]};}}
      .co-line > input {{display: block; position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}}
      .co-line::after {{{chevron}}}
      .co-line:has(> input:checked)::after {{top: 23px; transform: rotate(-135deg);}}
      .co-line:has(> input:checked) > :is(.main, .co-short, .co-aside, .co-all), .co-line:has(> input:not(:checked)) .block-note {{display: none;}}
      .co-line:has(> input:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
      /* The button to share stands below the open line instead of on its arrow */
      .st-key-company [data-testid="stElementContainer"]:has(> * .share-corner):not(:first-child) {{z-index: 1;}}
      .st-key-company [class*="st-key-block_"]:has(> * .co-line) > [data-testid="stElementContainer"]:has(.share-corner) {{position: static;}}
    }}
    @media (max-width: 374px) {{.co-line > .co-short td:not(.long) {{white-space: normal;}}}}
    </style>""")


def group(key):
    """One of the parts of the page, under its title."""
    frame = st.container(key=f"group_{key}")
    with frame:
        st.html(f'<h2 class="co-group" id="{key}">{html.escape(GROUPS[key])}</h2>')
    return frame


def switch():
    """On a phone, the choice between the short page and the full one. company_page.py's script keeps it in the browser."""
    return '<div class="co-length" role="group" aria-label="How much to show"><button type="button" data-all="" aria-pressed="true">Main Figures</button><button type="button" data-all="1" aria-pressed="false">Show Everything</button></div>'


def block(key, title, note="", line="", short="", phone_title=False):
    """blocks.block, with a short form on a phone. note and short may hold HTML, and line may not. short is made by table(). phone_title
    is for a block whose content has titles of its own."""
    frame = st.container(border=True, key=f"block_{key}")
    note = f'<p class="block-note">{note}</p>' if note and not phone_title else ""
    main = f'<p class="main">{html.escape(line)}</p>' if line else ""
    more = '<span class="co-all" aria-hidden="true">Show All</span>' if short else ""
    with frame:
        st.html(f'<div class="block-head co-line{" phone" if phone_title else ""}" id="{key}"><h3 class="block-title">{html.escape(title)}</h3>{note}{main}{short}{more}<input type="checkbox" aria-label="Show {html.escape(title, quote=True)}"></div>')
    return frame


def more(text):
    """A line that opens on a phone what stands before it, which has the class co-rest. A computer shows that part as it is."""
    return f'<label class="co-older"><input type="checkbox"><span>{text}</span></label>'


def table(head, rows, own=False):
    """The short form of a part: a few rows of its own figures. A cell is a text, (text, class) or
    (text, class, the key number that it is, which the page renews with the share price). With own the first row is the stock's."""
    write = lambda cell: f"<td>{html.escape(cell)}</td>" if isinstance(cell, str) else f'<td class="{cell[1]}"{f" data-now=\'{html.escape(cell[2])}\'" if len(cell) > 2 else ""}>{html.escape(cell[0])}</td>'
    top = f'<thead><tr>{"".join(f"<th>{html.escape(name)}</th>" for name in head)}</tr></thead>' if head else ""
    body = "".join(f'<tr{" class=own" if own and not at else ""}><th scope="row">{html.escape(name)}</th>{"".join(map(write, cells))}</tr>' for at, (name, cells) in enumerate(rows))
    return f'<table class="co-short">{top}<tbody>{body}</tbody></table>' if rows else ""


def change(value, digits=1):
    """A change in percent and the class for its color."""
    if pd.isna(value):
        return ""
    text = f"{value * 100:+,.{digits}f}%"
    return (text, "up" if value > 0 else "down") if float(text[1:-1].replace(",", "")) else text[1:]


# ---------------------------------------------------------------- the short forms. Each is empty where its figures are unknown


FEW = ("pe", "evEbitda", "ps", "netMargin", "roe", "debtToEquity")  # the others, close to one of these, wait behind the press


def past(compared, years, write, others="competitors"):
    """Each ratio now, in its own past and among its competitors. compared is stock_brief.compare, and write is how its figures are written."""
    said = lambda value, line: "n/a" if pd.isna(value) else write(value, line.percent)
    few = FEW if any(line.key == "evEbitda" and pd.notna(line.now) for line in compared) else (*FEW, "pb")  # what counts for a bank, which has no company value
    now = lambda line: (brief.today(line), "", brief.LIVE[line.key]) if line.key in brief.LIVE and pd.notna(line.now) else said(line.now, line)
    rows = [(brief.SHORT.get(line.key, line.name), [now(line), said(line.usual, line), said(line.rivals, line)]) for line in compared if line.key in few]
    return table(["", "Now", f"Usual, {years} Years", wording.title(others)], rows)


def peers(ticker, listed, short_name, billions):
    """listed is the scan table with the stock first, then its competitors."""
    ratio = lambda value: f"{value:,.1f}" if value > 0 else "n/a"
    percent = lambda value: "n/a" if pd.isna(value) else f"{value:.0%}"
    rows = [(short_name(line["company"]), [billions(line["marketCap"]), (ratio(line["trailingPE"]), "", "P/E") if not at and line["trailingPE"] > 0 else ratio(line["trailingPE"]), percent(line["profitMargins"]), percent(line["returnOnEquity"])]) for at, (_, line) in enumerate(listed.iterrows())]
    return table(["", "Market Cap", "P/E", "Net Margin", "ROE"], rows, own=True)


def expects(asks):
    if asks is None:
        return ""
    twice = pd.notna(asks.kept)
    rates = [(f"Needed at a P/E of {asks.final_pe:.0f}" if twice else "Needed", asks.needed), (f"Needed at Its Usual {asks.usual:.0f}", asks.kept), ("Past Years", asks.past), ("Analysts Expect", asks.expected)]
    return table([f"Growth of {'Profit per Share' if asks.measure == 'eps' else 'Sales'}", "A Year"], [(name, [f"{rate:+.1%}"]) for name, rate in rates if pd.notna(rate)])


def estimates(expected, sales, exact, note=""):
    """The last year and the two that analysts forecast. sales and exact write an amount, and note says how the last year's report differs."""
    rows = []
    for year in facts.estimates(expected):
        grown = [value if pd.notna(value) and abs(value) <= brief.FARTHEST else np.nan for value in (year.sales_growth, year.eps_growth)]
        rows.append((year.name if year.forecast else f"{year.name}, Past", ["" if pd.isna(year.sales) else sales(year.sales), change(grown[0]), "" if pd.isna(year.eps) else exact(year.eps), change(grown[1])]))
    return table(["Analysts Expect", "Sales", "Change", "EPS", "Change"], rows) + (f'<span class="co-aside">{html.escape(note)}</span>' if note and rows else "")


def owners(groups, names):
    """groups are stock_brief.owner_groups, and names says what each is called."""
    rows = []
    for group in groups:
        quarters = sorted(group["shares"])
        now, before = group["shares"][quarters[-1]], group["shares"][quarters[-2]] if len(quarters) > 1 and brief.next_to(*quarters[-2:]) else np.nan
        moved = (now - before) * 100
        points = "" if pd.isna(moved) else (f"{moved:+.2f} points", "up" if moved > 0 else "down") if abs(moved) >= 0.005 else "No change"
        rows.append((names[group["key"]], [f"{now:.1%}", points]))
    return table(["", "Owns", "In a Quarter"] if any(cells[1] for _, cells in rows) else ["", "Owns"], [(name, cells if any(line[1] for _, line in rows) else cells[:1]) for name, cells in rows])


def sides(found):
    """found is stock_case.sides."""
    return table([], [(side.who, [(side.did, ("down", "", "up")[side.way + 1])]) for side in found])


def moat(found, kinds):
    """What the six checks say, one by one unless it passed all of them, as the line above says that already. found is moat_checks.of_stock and kinds are the names of what could protect the company."""
    checks = [(one.title, [(moat_checks.SAID[one.passed][1], "up" if one.passed else "")]) for one in found.checks] if found.passed < len(found.checks) else []
    return (table([], [("Could Protect It", [(", ".join(kinds), "long")])]) if kinds else "") + table([], checks)


def documents(newest):
    """The newest paper of each kind, as (kind, what it is or covers, when it was filed)."""
    return table(["Newest", "", "Filed"], [(kind, [(what, "long"), when]) for kind, what, when in newest])


def news(events, first=3):
    """events are watchlist_view.news_of."""
    return table([], [(f"{one.day:%b} {one.day.day}", [(str(one.text), "long")]) for one in list(events.itertuples())[:first]])


# ---------------------------------------------------------------- one line, for the parts without a short table


DOES = re.compile(r"\b(designs?|makes?|manufactures?|operates?(?! (in|from|as|offices|under|through)\b)|sells?|provides?|develops?|produces?|offers?|suppl(y|ies)|distributes?|owns|runs|builds?|explores?|refines|specializ\w+ in|focus\w+ on|engaged in|generates|transports|serves|known for)\b")
LONGEST = 260  # letters of a sentence that still read well on a phone


def about(row, text=""):
    """What the company does, in one sentence. text is the start of its Wikipedia article, if it has one."""
    said = [one for one in re.split(r"(?<=[a-z0-9)\"][.])(?<!Inc[.])(?<!Ltd[.])(?<!\bDr[.])(?<!\bSt[.])(?<!\bCo[.])(?<!Bros[.])(?<!Corp[.])\s+(?=[A-Z])", text) if one and len(one) <= LONGEST]
    if said:
        return f"{next((one for one in said if DOES.search(one) and " also " not in one), said[0])} (Wikipedia)"
    staff = f", with about {row['employees']:,.0f} employees" if pd.notna(row.get("employees")) else ""
    return f"{row['industry'] if pd.notna(row.get('industry')) else row['sector']}{staff}."
