"""Professional on the Screener: the rules with what each one does, the stocks that fit, and the proof for each of them.

Only drawing happens here. screen_desk.py works the figures out, and scans_view.py has the table, its filters and the other tabs.
The rules are the same text as on Create Your Own, so that either can go on with what the other started.
"""

import html
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import forensic_view
import list_board
import look
import market_board
import members
import scan_engine as scans
import scans_view as view
import screen_desk as desk
import tables
import tool_data as data
import why_not_view

OWN = "Your Own Rules"
MOST_PROOFS = 100  # stocks with their proof. Each holds a line for every rule
NAMED = 5  # of those that just missed, before the rest is opened
FILINGS = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=10-&dateb=&owner=include&count=40"


def _style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""
<style>
.st-key-pro_desk {{gap: 1rem;}} .block-container:has(.st-key-pro_desk) {{max-width: 1680px;}}
.st-key-pro_rules_body {{gap: .5rem;}} .pr-label {{margin: .5rem 0 0; font-size: var(--small); font-weight: 600; color: {c["muted"]};}}
[class*="st-key-pro_rule_"] {{gap: .35rem; border-top: 1px solid {c["line"]}; padding-top: .65rem;}}
.pr-head {{display: flex; justify-content: space-between; gap: .6rem; align-items: baseline; font-size: var(--text); line-height: 1.35;}} .pr-head b {{font-weight: 600;}} .pr-head span {{color: {c["muted"]}; font-size: var(--small); white-space: nowrap;}}
.pr-bars {{display: flex; align-items: flex-end; gap: 1px; height: 34px; border-bottom: 1px solid {c["edge"]}; margin: .4rem 0 .15rem;}} .pr-bars i {{flex: 1; background: {c["bars"]}; min-height: 1px;}} .pr-bars i.in {{background: {c["accent"]};}}
.pr-says {{display: flex; justify-content: space-between; gap: .2rem .8rem; flex-wrap: wrap; font-size: var(--small); color: {c["muted"]}; line-height: 1.4;}} .pr-says b {{color: {c["ink"]}; font-weight: 600;}}
[class*="st-key-pro_limits_"] {{gap: .4rem; flex-wrap: nowrap;}} [class*="st-key-pro_limits_"] > :not(:last-child) {{flex: 1 1 0; min-width: 0; width: auto !important;}} [class*="st-key-pro_limits_"] > :last-child {{flex: none; width: auto !important;}} [class*="st-key-pro_limits_"] input {{height: 2.1rem; font-size: var(--small);}} [class*="st-key-pro_limits_"] button {{min-height: 2.1rem; padding: 0 .5rem;}}
[class*="st-key-pro_limits_"] .stNumberInput .field {{padding: 0;}} [class*="st-key-pro_limits_"] input {{padding: 0 .3rem; width: 100%; appearance: textfield; -moz-appearance: textfield;}} [class*="st-key-pro_limits_"] .stButton p {{position: absolute; clip-path: inset(50%); width: 1px; overflow: hidden;}} [class*="st-key-pro_limits_"] .stNumberInput {{display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: .25rem;}} [class*="st-key-pro_limits_"] .stNumberInput label p {{font-size: var(--small); color: {c["muted"]};}} [class*="st-key-pro_limits_"] .stNumberInput label {{margin: 0; min-height: 0;}}
.st-key-pro_add [data-testid="stHorizontalBlock"] {{display: grid; grid-template-columns: 1fr 1fr; gap: .5rem;}} .st-key-pro_add [data-testid="stColumn"] {{width: 100% !important; min-width: 0;}} .st-key-pro_add [data-testid="stColumn"]:is(:first-child, :last-child) {{grid-column: 1 / -1;}}
.st-key-block_pro_found .block-title, .st-key-block_pro_rules .block-title, .st-key-block_pro_proof .block-title {{line-height: 1.25;}} .st-key-block_pro_found > * > #pro_found_title .block-title, #pro_found_title .block-title {{font-size: var(--story); font-weight: 700; letter-spacing: -.02em;}}
.pr-three {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.2rem 1.8rem; border-top: 1px solid {c["line"]}; padding-top: 1rem;}} .pr-three h3 {{margin: 0 0 .4rem; padding: 0; font-size: var(--text); font-weight: 600;}} .pr-three h3 b {{font-weight: 700;}} .pr-three p {{margin: .2rem 0; font-size: var(--small); color: {c["muted"]};}}
.pr-near {{display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 0 .7rem; padding: .32rem 0; font-size: var(--table); line-height: 1.35; border-top: 1px solid {c["line"]};}} .pr-near a {{white-space: nowrap; color: {c["ink"]}; font-weight: 600; text-decoration: none;}} .pr-near a:hover {{text-decoration: underline;}} .pr-near span {{text-align: right; font-variant-numeric: tabular-nums;}} .pr-near small {{grid-column: 1 / -1; color: {c["muted"]}; font-size: var(--small);}}
.pr-three summary {{cursor: pointer; padding: .5rem 0; font-size: var(--small); font-weight: 600;}}
.pr-list {{max-height: 64rem; overflow-y: auto; margin: 0 -.5rem; scrollbar-width: thin;}} .pr-list details {{border-top: 1px solid {c["line"]};}} .pr-list summary {{display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0 .6rem; align-items: center; padding: .45rem .5rem; cursor: pointer; list-style: none; font-size: var(--table);}} .pr-list summary::-webkit-details-marker {{display: none;}} .pr-list summary b {{font-weight: 600;}} .pr-list summary small {{display: block; color: {c["muted"]}; font-size: var(--small); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .pr-list summary .ml-logo {{grid-row: auto;}} .pr-list summary .ml-logo .logo {{width: 1.7rem; height: 1.7rem;}} .pr-list summary i {{font-style: normal; font-size: var(--small); color: {c["muted"]};}} .pr-list summary i.bad {{color: {down}; font-weight: 600;}} .pr-list summary i.minor {{color: {c["watch"]}; font-weight: 600;}}
.pr-list details[open] > summary {{background: {c["tint"]}; border-radius: 8px;}} .pr-proof {{padding: .6rem .5rem 1rem;}} .pr-proof h4 {{margin: .9rem 0 .3rem; padding: 0; font-size: var(--small); font-weight: 600; color: {c["muted"]};}} .pr-proof h4:first-child {{margin-top: 0;}}
.pr-test {{padding: .3rem 0; font-size: var(--table);}} .pr-test div {{display: flex; justify-content: space-between; gap: .6rem; line-height: 1.35;}} .pr-test b {{font-variant-numeric: tabular-nums; font-weight: 600; text-align: right;}} .pr-test > i {{display: block; position: relative; height: 7px; border-radius: 4px; background: {c["tint"]}; margin: .35rem 0 .3rem;}} .pr-test > i > u {{position: absolute; inset: 0 auto; background: {c["faded"]}; border-radius: 4px;}} .pr-test > i > s {{position: absolute; top: -4px; width: 4px; height: 15px; margin-left: -2px; border-radius: 2px; background: {c["accent"]};}} .pr-test small {{display: flex; justify-content: space-between; gap: .6rem; color: {c["muted"]}; font-size: var(--small); line-height: 1.35;}} .pr-test small span:last-child {{text-align: right;}}
.pr-flag {{margin: .4rem 0; font-size: var(--small); line-height: 1.45;}} .pr-flag b {{display: block; font-size: var(--table); font-weight: 600;}} .pr-flag.bad b {{color: {down};}} .pr-flag.minor b {{color: {c["watch"]};}} .pr-flag small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .pr-proof p {{margin: 0; font-size: var(--small); color: {c["muted"]};}}
.lb-tags {{display: flex; flex-wrap: wrap; gap: .3rem;}} .lb-tags a {{border-radius: 6px; padding: .12rem .5rem; background: {c["tint"]}; color: {c["ink"]}; font-size: var(--small); font-weight: 500; text-decoration: none;}} .lb-tags a.bad {{color: {down}; font-weight: 600;}} .pr-links {{display: flex; gap: .5rem; margin-top: .9rem;}} .pr-links a {{flex: 1; text-align: center; border: 1px solid {c["edge"]}; border-radius: 10px; padding: .5rem .4rem; color: {c["ink"]}; text-decoration: none; font-size: var(--small); font-weight: 600;}} .pr-links a:first-child {{background: {c["accent"]}; border-color: {c["accent"]}; color: {c["on_accent"]};}}
@media (min-width: 1001px) {{.st-key-pro_desk {{display: grid; grid-template-columns: 18rem minmax(0, 1fr); align-items: start;}} .st-key-pro_desk > * {{width: 100% !important; min-width: 0;}} .st-key-pro_desk > :nth-child(3) {{grid-column: 1 / -1;}} .pr-rest {{display: none;}}}}
.pr-fold {{display: none;}}
@media (min-width: 1001px) and (max-width: 1599px) {{.pr-list {{max-height: 42rem; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 1.5rem; align-items: start; margin: 0;}}}}
@media (min-width: 1600px) {{.st-key-pro_desk {{grid-template-columns: 18rem minmax(0, 1fr) 17rem; gap: .8rem;}} .st-key-pro_desk > :nth-child(3) {{grid-column: auto;}}}}
@media (max-width: 1000px) {{
  .pr-rest summary {{cursor: pointer; list-style: none; font-weight: 600; min-height: 2.75rem; display: flex; align-items: center; justify-content: center; border: 1px solid {c["edge"]}; border-radius: 10px; box-sizing: border-box;}} .pr-rest summary::-webkit-details-marker {{display: none;}}
  .st-key-pro_rules_body:has(.pr-rest:not([open])) > :is([data-testid="stLayoutWrapper"], [data-testid="stElementContainer"]):not(:has(.pr-rest)), .st-key-pro_rules_body:has(.pr-rest:not([open])) > :is([class*="st-key-"], .stExpander) {{display: none;}}
  .pr-three {{grid-template-columns: 1fr;}} .pr-list {{max-height: 37rem;}} .pr-list summary {{min-height: 2.75rem;}} [class*="st-key-pro_limits_"] :is(input, button) {{height: 2.75rem; min-height: 2.75rem;}} .pr-near {{padding: .5rem 0;}} .pr-links a {{padding: .75rem .4rem;}} #pro_found_title .block-title {{font-size: var(--block-title) !important;}} .st-key-block_pro_found .st-key-sc_fit_head {{display: flex;}} .st-key-block_pro_found .st-key-sc_fit_head > :last-child {{position: static !important;}}
}}
@media (max-width: 640px) {{
  .pr-fold {{display: block;}} section:has(> .pr-fold) > h3, section:has(> .pr-fold:not([open])) > :not(.pr-fold) {{display: none !important;}}
  .pr-fold summary {{display: flex; align-items: center; gap: .6rem; min-height: 2.75rem; padding: 0 !important; cursor: pointer; list-style: none; font-size: var(--table) !important; font-weight: 600;}} .pr-fold summary::-webkit-details-marker {{display: none;}} .pr-fold summary span {{flex: 1; white-space: nowrap;}} .pr-fold summary b {{font-weight: 600; text-align: right; white-space: nowrap;}} .pr-fold summary > b:not(:has(b)) {{font-variant-numeric: tabular-nums;}}
  .pr-fold summary::after {{content: ""; flex: none; width: .45rem; height: .45rem; margin: 0 .2rem .2rem; border: solid {c["muted"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} .pr-fold[open] summary::after {{transform: rotate(225deg); margin-bottom: -.2rem;}}
  .pr-three, .st-key-block_pro_found .sc-alike {{gap: 0; padding-top: 0; border-top: 0;}} section:has(> .pr-fold) {{border-top: 1px solid {c["line"]};}} section:has(> .pr-fold[open]) {{padding-bottom: 1rem;}} .st-key-block_pro_found .sc-alike thead th {{padding-top: 0;}}
  .st-key-block_pro_found [data-testid="stElementContainer"]:has(> * > :is(.pr-three, .lp-day, .sc-alike)) {{margin-bottom: -1rem;}}
}}
</style>""")


# ---------------------------------------------------------------- what is open


def _put(query, **address):
    """These rules from now on, and the address that opens them again."""
    st.session_state["scan_query"] = query
    st.session_state["sc_pro_open"] = address.get("scan") or OWN
    view._go(view="pro", **(address or ({"q": query} if query.strip() else {})))


def _open(key):
    """A ready-made list with its own columns and order."""
    scan = data.every_screen()[key]
    st.session_state.update(scan_columns=list(scan.columns), scan_sort=scan.sort, scan_ascending=scan.ascending, scan_ratio="")
    view._any_kind()
    _put(scan.query, scan=key)


def _start():
    picked = st.session_state["pro_from"]
    if picked == OWN:
        _put(st.session_state.get("scan_query", ""))
    else:
        _open(picked)


def _settle():
    """What is open now: the key of a ready-made list, or None for a visitor's own rules."""
    state, asked, known = st.session_state, st.query_params, data.metrics()
    key = asked.get("scan") if asked.get("scan") in data.every_screen() else None
    if key is None and "q" not in asked and "sc_pro_open" not in state:
        key = view.FIRST_LIST if view.FIRST_LIST in data.screens() else next(iter(data.screens()))
    if key and state.get("sc_pro_open") != key:
        scan = data.every_screen()[key]
        state.update(scan_query=scan.query, scan_columns=list(scan.columns), scan_sort=scan.sort, scan_ascending=scan.ascending, scan_ratio="", sc_pro_open=key)
    elif key is None and state.get("sc_pro_open") is None:
        state["scan_query"] = scans.with_names(asked.get("q", "")[:scans.MAX_LENGTH])
        state["sc_pro_open"] = OWN
    if "scan_columns" not in state:
        view.start_columns()
    state["scan_columns"] = [name for name in state["scan_columns"] if name in known]  # some were chosen in another country
    return None if state["sc_pro_open"] == OWN else state["sc_pro_open"]


def _own():
    """After a change of the text or a rule, it isn't the ready-made list any more."""
    _put(st.session_state["scan_query"])


def _drop(rules):
    _put(" AND ".join(part for part in view._parts() if part not in rules))


def _limit(metric, rules, low_key, high_key):
    """A visitor changed the lowest or highest value of one rule."""
    low, high = st.session_state[low_key], st.session_state[high_key]
    written = [f"{metric} {sign} {value:g}".replace("-", "- ") for sign, value in ((">", low), ("<", high)) if value is not None]
    parts, out = view._parts(), []
    for part in parts:
        if part in rules:
            out += written
            written = []
        else:
            out.append(part)
    _put(" AND ".join(out))


def _add():
    view._add_rule()
    _own()


# ---------------------------------------------------------------- the rules


def _bars(table, test):
    found = desk.spread(table, test)
    if found is None:
        return ""
    most = max(found.counts)
    bars = "".join(f'<i{" class=in" if inside else ""} style="height:{count / most:.0%}"></i>' for count, inside in zip(found.counts, found.inside))
    return f'<div class="pr-bars" role="img" aria-label="How all stocks spread over {html.escape(data.words(test.metric), quote=True)}. Dark bars pass.">{bars}</div>'


def _losses(table, test):
    """A price against a profit is negative for a loss, which a highest value alone lets through."""
    if test.metric not in ("Forward P/E", "P/E") or test.low is not None:
        return ""
    below = int((scans.in_units(table, test.metric) < 0).sum())
    return f"<span>{below:,} of them {'expect a loss' if test.metric == 'Forward P/E' else 'made a loss'}</span>" if below else ""


def _draw_rule(table, at, test, several):
    missing = int(test.unknown.sum())
    with st.container(key=f"pro_rule_{at}"):
        name, _, limits = test.words.partition(" between ") if " between " in test.words else ("", "", "")
        st.html(
            f'<div class="pr-head"><b>{html.escape(data.words(test.metric) if test.metric else why_not_view._tidy(data.words(test.words)))}</b><span>{html.escape(f"{limits}".replace(" and ", " to ") if name else test.words.replace(data.words(test.metric), "").strip() if test.metric else "")}</span></div>'
            f'{_bars(table, test)}<div class="pr-says"><span><b>{int(test.passes.sum()):,}</b> pass</span>{f"<span><b>{test.without:,}</b> fit without it</span>" if several else ""}{f"<span>{missing:,} have no figure</span>" if missing else ""}{_losses(table, test)}</div>')
        with st.container(key=f"pro_limits_{at}", horizontal=True, vertical_alignment="center"):
            simple = test.metric and all(" = " not in rule and ">=" not in rule and "<=" not in rule for rule in test.rules)
            if simple:
                keys = f"pro_low_{at}", f"pro_high_{at}"
                for key, label, value in zip(keys, ("Over", "Under"), (test.low, test.high)):
                    st.session_state[key] = value
                    st.number_input(label, value=None, key=key, placeholder="Any", format="%g", on_change=_limit, args=(test.metric, test.rules, *keys))
            st.button("Remove", icon=":material/close:", key=f"pro_drop_{at}", type="tertiary", on_click=_drop, args=(test.rules,), help=f"Remove the rule on {test.metric or 'this'}")


def _draw_rules(table, open_list, tests, problem):
    state, known, screens = st.session_state, data.metrics(), data.screens()
    lists = {key: scan.name for key, scan in data.every_screen().items() if key in screens or key == open_list}
    blocks.heading("pro_rules_title", "Rules")
    state["pro_from"] = open_list or OWN
    st.selectbox("Start From", [*lists, OWN], key="pro_from", format_func=lambda key: lists.get(key, key), on_change=_start)
    with st.container(key="pro_rules_body"):
        st.html(f'<details class="pr-rest"{"" if open_list else " open"}><summary>{f"Change {len(tests)} Rules" if tests else "Add a Rule"}</summary></details>')  # a phone keeps those of a ready-made list closed, so that the stocks are close, and leaves them open for who changes them
        for at, test in enumerate(tests):
            _draw_rule(table, at, test, len(tests) > 1)
        st.html(f'<p class="pr-label">Add a Rule from {len(known)} Measures</p>')
        with st.container(key="pro_add"):
            metric, sign, value, add = st.columns([3, 1.2, 1.2, 1.2], vertical_alignment="bottom")
        metric.selectbox("Add a Rule", known, key="rule_metric", index=known.index("Return on Equity"), format_func=data.words, label_visibility="collapsed")
        sign.selectbox("Sign", list(view.SAID), key="rule_sign", format_func=view.SAID.get, label_visibility="collapsed")
        value.number_input("Value", value=10.0, key="rule_value", label_visibility="collapsed")
        add.button("Add Rule", on_click=_add, width="stretch", key="pro_add_rule")
        with st.expander("Rules as Text", expanded=bool(problem)):
            st.text_area("Your Rules as Text", key="scan_query", height=130, max_chars=scans.MAX_LENGTH, on_change=_own, label_visibility="collapsed",
                         help="Join rules with AND, OR and NOT. Compare metrics with + - * / and brackets.")
            st.caption(data.words("AND, OR, NOT, + - * / and brackets work. Write 15 for 15%, and 2 for $2 billion."))
        with st.expander("Columns and Order"):
            st.multiselect("Columns", known, key="scan_columns", format_func=data.words, max_selections=view.MOST_COLUMNS)
            st.text_input("Your Own Ratio", key="scan_ratio", placeholder="Cash / Market Cap", max_chars=200)
            options = known + (["Your Ratio"] if state["scan_ratio"].strip() else [])
            if state["scan_sort"] not in options:
                state["scan_sort"] = options[0]
            st.selectbox("Sort By", options, key="scan_sort", format_func=data.words)
            st.toggle("Smallest First", key="scan_ascending")


# ---------------------------------------------------------------- what fits


def _title(fit, tests):
    fits = f"{fit:,} {'Stock Fits' if fit == 1 else 'Stocks Fit'}"
    if len(tests) < 2:
        return fits, ""
    hardest = max(tests, key=lambda test: test.without)
    if hardest.without <= fit or hardest.metric is None:
        return fits, ""
    return f"{fit:,} Fit, and the Rule on {data.words(hardest.metric)} Decides Most", f"{hardest.without:,} fit without it. "


def _flags_said(found):
    notes = list_board.warnings(found, *reversed(forensic_view.load_flags()))
    tiles = list_board.tiles(found, found, notes, 0)
    return f"Red flags: {tiles[0][0]} serious, {tiles[1][0]} only minor." if tiles and tiles[0][1].startswith("With a Serious") else ""


def _folds(page, beside=None):
    """Every part of a page file with its title as a line that a phone opens, as all of them open are five screens. beside has what stands at the end of a line, by the start of its title."""
    def line(found):
        title, _, count = found[2].partition(": <b>")
        said = count.removesuffix("</b>") or next((text for start, text in (beside or {}).items() if title.startswith(start)), "")
        return f'{found[1]}<details class="pr-fold"><summary><span>{title.removesuffix(" on This List")}</span><b>{said}</b></summary></details><h3>{found[2]}</h3>'
    return re.sub(r"(<section[^>]*>)<h3>(.*?)</h3>", line, page)


def _link(table, ticker):
    return f'<a href="stock?stock={quote(ticker)}" target="_self" title="{html.escape(tables.plain_name(table.at[ticker, "company"]), quote=True)}">{html.escape(countries.short(ticker))}</a>'


def _some(lines):
    rest = f'<details><summary>All {len(lines)}</summary>{"".join(lines[NAMED:])}</details>' if len(lines) > NAMED else ""
    return "".join(lines[:NAMED]) + rest


def _draw_near(table, tests):
    """Who is just outside: short by a tenth, or without one figure."""
    missed, unchecked = desk.missed(table, tests), desk.unchecked(table, tests)
    said = lambda ticker, test: why_not_view.why_not.written(why_not_view.why_not.Rule(test.rules[0], why_not_view.why_not.MISSES, (), 0), test.metric, float(scans.in_units(table.loc[[ticker]], test.metric).iloc[0]), data._writer(test.metric))
    near = [f'<div class="pr-near">{_link(table, ticker)}<span>{html.escape(said(ticker, test))}</span><small>Rule: {html.escape(test.words)}</small></div>' for ticker, test in missed.items()]
    without = [f'<div class="pr-near">{_link(table, ticker)}<span>No {html.escape(data.words(test.metric)) if test.metric else "Figure for One Rule"}</span></div>' for ticker, test in unchecked.items()]
    return (f'<section><h3>Just Missed: <b>{len(missed):,}</b></h3><p>One rule short, by a tenth of its limit or less.</p>{_some(near)}</section>'
            f'<section><h3>Can\'t Be Checked: <b>{len(unchecked):,}</b></h3><p>They pass every rule but one, and have no figure for that.</p>{_some(without)}</section>')


def _change_html(table, found, key):
    change = data.list_change(key, found.sort_values("marketCap", ascending=False).index, table.index) if key else None
    if change is None:
        return ""
    left = table.loc[change.left].sort_values("marketCap", ascending=False).index
    tags = lambda tickers: f'<div class="lb-tags">{"".join(_link(table, ticker) for ticker in tickers)}</div>' if len(tickers) else "<p>None</p>"
    return f'<section><h3>Since {change.since:%B} {change.since.day}</h3><p>Joined: {len(change.joined):,}</p>{tags(change.joined)}<p>Left: {len(left):,}</p>{tags(left)}</section>'


# ---------------------------------------------------------------- the proof for each stock


def _proof(table, ticker, tests, spreads, ranks, matches, flags, summary):
    lines = ""
    for at, test in enumerate(tests):
        if test.metric is None or spreads[at] is None:
            has = " and ".join(f"{data.words(name)} {data._writer(name)(value) if pd.notna(value) else 'n/a'}" for name in dict.fromkeys(scans.metrics_in(" AND ".join(test.rules))) for value in [scans.in_units(table.loc[[ticker]], name).iloc[0]])
            lines += f'<div class="pr-test"><div><span>{html.escape(why_not_view._tidy(data.words(test.words)))}</span></div><small>{html.escape(has)}</small></div>'
            continue
        value, spread = ranks[at][0][ticker], spreads[at]
        low, high = (spread.place(limit) if limit is not None else end for limit, end in ((test.low, 0), (test.high, 1)))
        lines += (f'<div class="pr-test"><div><span>{html.escape(data.words(test.metric))}</span><b>{html.escape(data._writer(test.metric)(value))}</b></div>'
                  f'<i aria-hidden="true"><u style="left:{low:.1%};width:{max(high - low, .01):.1%}"></u><s style="left:{spread.place(value):.1%}"></s></i>'
                  f'<small><span>{html.escape(test.words.replace(data.words(test.metric), "").strip().capitalize())}</span><span>Higher than {ranks[at][1][ticker]:.0%} of all</span></small></div>')
    own = flags[flags["ticker"] == ticker].sort_values("severity") if flags is not None else []
    said = ""
    for flag in own.itertuples() if len(own) else ():
        serious = flag.severity == "high"
        when = ", ".join(part for part in (f"Quarter to {pd.Timestamp(flag.periodEnd):%b %-d, %Y}" if pd.notna(flag.periodEnd) and flag.periodEnd else "", f"filed {pd.Timestamp(flag.filed):%b %-d, %Y}" if pd.notna(flag.filed) and flag.filed else "") if part)
        said += f'<div class="pr-flag {"bad" if serious else "minor"}"><b>{"Serious" if serious else "Minor"}: {html.escape(flag.title)}</b>{html.escape(flag.detail)}<small>{when}</small></div>'
    row = summary.loc[ticker] if summary is not None and ticker in summary.index else None
    if not said:
        said = "<p>Not checked, as its figures are missing.</p>" if row is None or row["status"] == "unavailable" else f"<p>None found{'' if row['status'] == 'checked' else ', but not every check was possible'}.</p>"
    cik = row["cik"] if row is not None and "cik" in row and pd.notna(row["cik"]) and country_choice.current().filings else None
    screens = data.screens()
    on = [key for key in screens if key in matches and ticker in matches.index and bool(matches.at[ticker, key])]
    lists = "".join(f'<a href="screener?scan={quote(key)}" target="_self"{" class=bad" if screens[key].warning else ""}>{html.escape(screens[key].name)}</a>' for key in on)
    return (f'<div class="pr-proof"><h4>Why It Fits</h4>{lines}<h4>Red Flags in Its Filings</h4>{said}<h4>Ready-Made Lists It Is On</h4><div class="lb-tags">{lists or "<p>None</p>"}</div>'
            f'<div class="pr-links"><a data-plain href="stock?stock={quote(ticker)}" target="_self">Open Stock Page</a>{f"""<a href="{FILINGS.format(cik=int(cik))}" target="_blank" rel="noopener">Its SEC Filings</a>""" if cik else ""}</div></div>')


def _proofs(table, found, tests, matches):
    """Each stock with its figures against the rules, one open at a time."""
    summary, flags = forensic_view.load_flags()
    notes = list_board.warnings(found, flags, summary)
    spreads, ranks = [desk.spread(table, test) for test in tests], []
    for test in tests:
        values = scans.in_units(table, test.metric) if test.metric else None
        ranks.append((values, values.rank(method="min").sub(1) / values.notna().sum()) if test.metric else None)
    out = ""
    for at, ticker in enumerate(found.index):
        kinds = [kind for kind, _ in notes[ticker]]
        mark = f'<i class="bad">{kinds.count("bad")} Serious</i>' if "bad" in kinds else f'<i class="minor">{kinds.count("minor")} Minor</i>' if "minor" in kinds else "<i></i>"
        out += (f'<details name="proof"{" open" if not at else ""}><summary><span class="ml-logo" data-logo="{html.escape(ticker, quote=True)}"></span><span><b>{html.escape(countries.short(ticker))}</b><small>{html.escape(tables.plain_name(table.at[ticker, "company"]))}</small></span>{mark}</summary>'
                f'{_proof(table, ticker, tests, spreads, ranks, matches, flags, summary)}</details>')
    return f'<div class="pr-list">{out}</div>'


# ---------------------------------------------------------------- the page


def draw(table, matches, saved):
    c = look.colors(False)
    _style(c)
    key = _settle()
    view._draw_head(view.PRO)
    state = st.session_state
    query, tests, found, unknown, ratio, problem = state["scan_query"].strip(), [], table, 0, None, None
    try:
        if query:
            found, _, unknown = scans.run_query(table, query)
            tests = desk.tests(table, view.grouped_rules(scans.split_rules(query)))
        if state["scan_ratio"].strip():
            ratio = scans.compute_ratio(table, state["scan_ratio"])
    except scans.QueryError as error:
        problem = error
    with st.container(key="pro_desk"):
        with blocks.block("pro_rules"):
            _draw_rules(table, key, tests, problem)
        with blocks.block("pro_found"):
            if problem:
                st.warning(str(problem).replace("$", "\\$"), icon=":material/edit:")
                return
            listed = _draw_found(table, found, tests, unknown, ratio, key, saved, query)
        if tests and listed is not None and len(listed):
            with blocks.block("pro_proof", "Proof for Each Stock", "Press one to see its figures against your rules." if key is None else "Press one to see its figures against the rules."):
                def everything():
                    st.html(_proofs(table, listed.head(MOST_PROOFS), tests, matches))
                    if len(listed) > MOST_PROOFS:
                        st.html(f'<p class="sc-note">The first {MOST_PROOFS} of {len(listed):,}, in the order of the table. Filter it to see others.</p>')
                if len(listed) > view.OPEN_ROWS:
                    members.part("proof", f"Proof for All {len(listed):,}", "An account shows it for every stock on the list.", everything, lambda: st.html(_proofs(table, listed.head(view.OPEN_ROWS), tests, matches)), small=True)
                else:
                    everything()


def _draw_found(table, found, tests, unknown, ratio, key, saved, query):
    """The table and who is just outside. Gives the stocks that are left after the filters, in the order of the table."""
    state, name = st.session_state, "custom"
    kept = view._in_filters(found, name)[0]
    title, note = _title(len(found), tests) if query else (f"All {len(table):,} Stocks", "No rule is set yet. ")
    with st.container(key="sc_fit_head", horizontal=True, vertical_alignment="top"):
        blocks.heading("pro_found_title", title, html.escape(note + _flags_said(found)))
        if key:
            view._draw_save(st, saved, {"scan": key}, "sc_save")
        elif query:
            with st.popover("Save", icon=":material/bookmark:", key="sc_keep"):
                view._draw_save_named(saved, state["scan_query"])
    if found.empty:
        view._say("No stocks match right now.", "Loosen a rule to see some.")
    else:
        sort, ascending = state["scan_sort"], state["scan_ascending"]
        order = None if ratio is None or sort in scans.FIELDS else ratio
        caution = " ".join(view.notes_on(table, key, scans.metrics_in(query))) if key else ""
        fell = view.basket_view.odds_column(found.index)
        extra = {view.CHART: view._half_year} | ({view.ODDS: (fell, st.column_config.NumberColumn(format="%.0f in 100", width=120, help=view.ODDS_ABOUT))} if fell is not None else {}) | view._flags(found.index)
        used = scans.metrics_in(query) if query else []
        view.draw_found(table, found, state["scan_columns"], sort, ascending, name, order, unknown, extra=extra | ({} if ratio is None else {"Your Ratio": (ratio, "%,.3f")}), reasons_first=True, own=True, caution=caution, later=True,
                        words=[*((data.words(one), data.words(blocks.explain(one))) for one in used if one not in state["scan_columns"]), *([(view.ODDS, view.ODDS_ABOUT)] if fell is not None else [])])
        values = scans.in_units(kept, sort) if order is None else order.reindex(kept.index)
        kept = kept.assign(_order=values).sort_values(["_order", "marketCap"], ascending=[ascending, False], na_position="last")
    if tests:
        since = _change_html(table, found, key)
        counts = [int(number.replace(",", "")) for number in re.findall(r"<p>(?:Joined|Left): ([\d,]+)</p>", since)]
        members.only("near", lambda: st.html(f'<div class="pr-three">{_folds(_draw_near(table, tests) + since, {"Since ": "{:,} In, {:,} Out".format(*counts) if counts else ""})}</div>'))
    with st.container(key="sc_after"):
        if not found.empty:
            _draw_day(table, found)
            sectors = found["sector"].value_counts()
            if alike := view.alike_html(table, found):
                st.html(_folds(alike, {"Sectors": f"{html.escape(sectors.index[0])} {sectors.iloc[0]:,}" if len(sectors) else ""}))
        why_not_view.draw(table, query, view.plain_rule, view._kinds(table))
        if not found.empty:
            view.basket_view.draw_odds()
    return kept


def _draw_day(table, found):
    picture = view.list_picture.day_html(found, table, view._last_day(), look.colors(False))
    if picture:
        st.html(_folds(picture, {"How They Did": view.list_picture.mark(view.list_picture.typical(found))}))
