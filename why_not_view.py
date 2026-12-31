"""Why Isn't My Stock Here?: on every list of the Screener, one stock against each of the list's rules. why_not.py has the rules."""

import html
import re
from urllib.parse import quote

import streamlit as st

import countries
import look
import portfolio_health
import scan_engine as scans
import tool_data as data
import why_not

TITLE = "Why Isn't My Stock Here?"
MARK = {why_not.PASSES: ("✓", "Passes"), why_not.MISSES: ("✕", "Misses"), why_not.UNKNOWN: ("–", "No Figure")}


def _style():
    muted, line, up, down = look.LIGHT["muted"], look.LIGHT["line"], look.LIGHT["up"], "#cf3f3a"
    st.html(f"""<style>
.wn > h4 {{font-size: var(--text); font-weight: 600; margin: .25rem 0 .1rem; line-height: 1.45;}} .wn p {{color: {muted}; font-size: var(--table); line-height: 1.5; margin: 0 0 .5rem; max-width: 52em;}}
.wn table {{width: 100%; max-width: 52rem; border-collapse: collapse; font-size: var(--table); margin: .5rem 0;}}
.wn th, .wn td {{padding: .55rem .6rem; border-bottom: 1px solid {line}; text-align: left; vertical-align: top; line-height: 1.4;}} .wn thead th {{color: {muted}; font-weight: 500;}}
.wn tbody th {{font-weight: 500;}} .wn :is(th, td):last-child {{text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap;}}
.wn td.wn-answer {{white-space: nowrap;}} .wn-passes {{color: {up};}} .wn-misses {{color: {down}; font-weight: 600;}} .wn-unknown {{color: {muted};}}
.wn i {{display: inline-block; width: 1.1rem; font-style: normal;}} .wn :is(th, td):first-child {{width: 7.2rem;}} .wn small {{display: none;}}
.st-key-sc_why_row {{max-width: 26rem;}}
@media (max-width: 640px) {{.wn th, .wn td {{padding: .55rem .3rem;}} .wn :is(th, td):first-child {{width: 1.6rem;}} .wn :is(th, td):first-child span {{position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden;}}
  .wn :is(th, td):nth-child(3) {{display: none;}} .wn small {{display: block; font-size: inherit; font-weight: 400;}} .st-key-sc_why_row {{max-width: none;}}}}
</style>""")


def _tidy(words):
    """A rule that does sums, without the brackets around the whole of it and with a real minus sign."""
    words = words[1:-1] if words.startswith("(") and words.endswith(")") and "(" not in words[1:] else words
    return re.sub(r"(?<=[<>=] )- ?(?=[\d.])", "−", words)


def _has(rule):
    """What the stock has for a rule: one value, or each figure by name where the rule uses several."""
    said = []
    for name, value in rule.has:
        amount = "No figure" if value is None else why_not.written(rule, name, value, data._writer(name))
        said.append(html.escape(amount if len(rule.has) == 1 else f"{data.words(name)}: {amount}"))
    return "<br>".join(said)


def _verdict(name, rules):
    misses, unknown = (sum(rule.answer == answer for rule in rules) for answer in (why_not.MISSES, why_not.UNKNOWN))
    many = "the only rule" if len(rules) == 1 else f"all {len(rules)} rules"
    if not misses and not unknown:
        return f"{name} is on this list. It passes {many}."
    if misses:
        said = f"{name} misses {'the only rule' if len(rules) == 1 else f'{misses} of {len(rules)} rules'}"
        return said + (f", and {unknown} can't be checked." if unknown else ".")
    return f"{name} isn't on this list because {'the only rule' if len(rules) == 1 else f'{unknown} of {len(rules)} rules'} can't be checked."


def result(table, query, typed, say, others=()):
    """The answer for what a visitor typed, as HTML. say writes a rule in words. others are rules that are no figures, such as the
    sectors chosen on Create Your Own: (words, what each stock has, which stocks pass)."""
    ticker = why_not.find(table, typed)
    if ticker is None:
        return f'<div class="wn"><p role="status">“{html.escape(typed.strip())}” isn\'t among the {len(table):,} stocks here. Try its ticker. Funds and shares that trade outside the main exchanges aren\'t covered.</p></div>'
    rules = [(say(rule.text), _has(rule), rule) for rule in why_not.check(table, query, ticker)]
    keep = table.index if not query.strip() else scans.run_query(table, query)[0].index
    for words, has, passing in others:
        keep = keep[passing.reindex(keep)]
        rules.append((words, html.escape(str(has[ticker])), why_not.Rule(words, why_not.PASSES if passing[ticker] else why_not.MISSES, (), len(keep))))
    company = portfolio_health.short_name(table.at[ticker, "company"])
    rows = ""
    for words, has, rule in rules:
        icon, answer = MARK[rule.answer]
        rows += (
            f'<tr><td class="wn-answer wn-{rule.answer}"><i aria-hidden="true">{icon}</i><span>{answer}</span></td><th scope="row">{html.escape(_tidy(words))}<small class="wn-{rule.answer}">Has: {has}</small></th>'
            f'<td class="wn-{rule.answer}">{has}</td><td>{rule.left:,}</td></tr>'
        )
    missing = any(rule.answer == why_not.UNKNOWN for _, _, rule in rules)
    note = "A stock without a figure can't pass a rule. Banks and insurers, for example, don't report some of them. " if missing else ""
    link = f'<a href="stock?stock={quote(ticker)}" target="_self">{html.escape(company)}</a> ({html.escape(countries.short(ticker))})'
    return (
        f'<div class="wn" role="status"><h4>{_verdict("@", [rule for _, _, rule in rules]).replace("@", link)}</h4>'
        f'<table><thead><tr><th scope="col"><span>Answer</span></th><th scope="col">Rule</th><th scope="col">{html.escape(countries.short(ticker))} Has</th><th scope="col">Stocks Left</th></tr></thead><tbody>{rows}</tbody></table>'
        f'<p>Stocks Left counts how many of the {len(table):,} stocks pass this rule and every rule above it. {note}Missing a rule doesn\'t make a stock bad, and passing them all doesn\'t make it a good one.</p></div>'
    )


def draw(table, query, say, others=()):
    """The folded question below a list's rules."""
    _style()
    with st.expander(TITLE):
        with st.container(key="sc_why_row"):
            typed = st.text_input("Type a stock to see which rules it passes", key="sc_why", placeholder="Ticker or company, such as " + ("AAPL" if data.country_choice.current() is countries.US else "RELIANCE"), max_chars=60)
        if (typed or "").strip():
            st.html(result(table, query, typed, say, others))
