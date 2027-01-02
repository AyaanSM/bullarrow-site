"""How Our Estimates Did, a part of the Markets page's Calendar: every estimate that we saved ahead of an economic report or a company's results,
beside the real figure, the misses as plainly as the hits, and the next ones that still wait for theirs (our_record.py)."""

import html

import pandas as pd
import streamlit as st

import coming
import countries
import market_look as look
import market_today as market
import news_feed
import our_record as record
import reports_view
import research_view as research
import today_view as today
import tool_data as data

VIEW = "How Our Estimates Did"
FEW = 30  # results, below which nothing is said about how good we are
AHEAD, NEXT_LARGE = 21, 8  # days and companies among those that wait
MOST = 60  # results on a chip. All of them are in the table below
ECONOMY, COMPANIES = "Economic Reports", "Companies"


def styles(c):
    return f"""<style>
    .rw .rw-list.or li {{grid-template-columns: minmax(0, 16rem) 11rem 10rem 10rem minmax(0, 1fr); gap: .3rem 1.2rem;}} .rw .rw-list.or.or-wait li {{grid-template-columns: minmax(0, 22rem) 17rem minmax(0, 1fr);}}
    .or .rw-name b {{white-space: normal;}} .rw .or .rw-figure a {{text-decoration: underline; text-underline-offset: 3px;}}
    @media (max-width: 900px) {{.rw .rw-list.or li, .rw .rw-list.or.or-wait li {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .4rem .8rem; align-items: start;}} .or .rw-name {{grid-column: 1 / -1;}} .or .rw-tags {{grid-column: 2; align-content: start;}}}}
    </style>"""


def number(row, value):
    """A figure of a row, as it is written for its report or company."""
    if pd.isna(value):
        return ""
    return reports_view.figure(row.name, value) if row.kind == "report" else f"{coming.a_share(value, countries.US)} a Share"


def day_of(moment, year=False):
    day = countries.local(pd.Timestamp(moment), countries.US) if "T" in str(moment) else pd.Timestamp(moment)
    return f"{day:%b} {day.day}" + (f", {day.year}" if year else "")


def _cell(label, main, small=""):
    return f'<div class="rw-figure"><i>{label}</i><b>{main}</b>{f"<span>{small}</span>" if small else ""}</div>'


def _name(row, when):
    name = research.link(row.ticker, row.name) if row.ticker else html.escape(row.name)
    return f'<div class="rw-name"><b>{name}</b><span>{when}</span></div>'


def _range(row):
    return "" if pd.isna(row.low) else f"Likely {coming.range_of(row.name, row.low, row.high)}"


def off_text(row):
    if not row.off:
        return "Exactly Right"
    size = coming.size_of(row.name, row.off) if row.kind == "report" else coming.a_share(abs(row.off), countries.US)
    return f"{size} Too {'High' if row.off > 0 else 'Low'}"


def result_html(row):
    source = f'<a href="{html.escape(row.source, quote=True)}" target="_blank" rel="noopener noreferrer">Read the Report</a>'
    when = f"Out {day_of(row.released, True)}"
    ours = _cell("Our Estimate", number(row, row.estimate), f"Saved {day_of(row.made)}")
    if pd.isna(row.actual):
        return f'<li>{_name(row, when)}{ours}{_cell("Real Figure", "Not Confirmed", source)}<div></div><div></div></li>'
    tags = []
    if row.inside is not None:
        tags.append(("g", "Inside Our Range") if row.inside else ("r", "Outside Our Range"))
    if row.closer is not None:
        than = "the Last Figure" if row.kind == "report" else "Last Year’s Figure"
        tags.append(("g", f"Closer Than {than}") if row.closer else ("r", f"Farther Off Than {than}"))
    return f'<li>{_name(row, when)}{ours}{_cell("Real Figure", number(row, row.actual), source)}{_cell("We Were", off_text(row), _range(row))}{look.tags_html(tags)}</li>'


def _head(names, kind=""):
    return f'<li class="rw-head" aria-hidden="true">{"".join(f"<span>{name}</span>" for name in names)}</li>'


def results_card(rows):
    head, groups = _head(("Result", "Our Estimate", "Real Figure", "We Were", "")), {"All": rows, ECONOMY: rows[rows["kind"] == "report"], COMPANIES: rows[rows["kind"] == "results"]}
    chips = {name: look.Choice(head + "".join(map(result_html, part.head(MOST).itertuples())), f"{name} ({len(part):,})") for name, part in groups.items() if len(part)}
    end = "Newest first. Nothing is taken out or changed after a result, and a figure that we couldn't confirm in the report itself says so. "
    end += "The last figure is that of the month before, last year’s that of the same quarter a year ago. An estimate that isn’t closer than those didn’t help."
    return look.card("record", "Our Estimates and the Real Figures", "", chips, end, "or")


def waiting(now):
    """The estimates whose result is still ahead: economic reports, and the next large companies."""
    lines = []
    for event in reports_view.coming(today.latest(), data.load("world_events"), now):
        ours = coming.estimates_view.before(event["name"], event["time"]) if event["country"] == reports_view.HOME and pd.Timestamp(event["time"]) > now else None
        if ours is not None:
            lines.append((pd.Timestamp(event["time"]), _Row("report", event["name"], "", ours["estimate"], ours["low"], ours["high"], ours["made"], ours.get("last")), reports_view.when_text(event["time"])))
    snapshot, own, count = today.latest(), data.load("own_quarters"), 0
    if snapshot and len(own):
        found = []
        for due in market.coming_results(today.stocks_of(snapshot), now, AHEAD, countries.US).itertuples():
            ours = coming.our_profit(due.ticker, due.day, own) if due.when > now else None
            if ours is not None:
                found.append((due.marketCap, due.when, _Row("results", research.short_name(due.company), due.ticker, ours["eps"], None, None, ours["made"], ours["epsAgo"]), f"{'Around ' if due.nextEarningsIsEstimate else ''}{today.day_text(pd.Timestamp(due.day))}"))
        count = len(found)
        lines += [line[1:] for line in sorted(found, key=lambda one: -one[0])[:NEXT_LARGE]]
    return sorted(lines, key=lambda line: (line[0], line[1].name not in coming.estimates_view.REPORTS.values())), count


class _Row:
    def __init__(self, kind, name, ticker, estimate, low, high, made, before):
        self.kind, self.name, self.ticker, self.estimate, self.low, self.high, self.made, self.before = kind, name, ticker, estimate, low, high, made, before


def waiting_card(lines, count):
    rows = _head(("Comes Out", "Our Estimate", "Figure Before"))
    for _, row, when in lines:
        before = _cell("Figure Before", number(row, row.before) or "n/a", "Last Month" if row.kind == "report" else "Same Quarter Last Year")
        rows += f'<li>{_name(row, f"{when}. Saved {day_of(row.made)}")}{_cell("Our Estimate", number(row, row.estimate), _range(row))}{before}</li>'
    more = f" Companies here are the largest of the {count} that report in the next {AHEAD} days and that we have a profit estimate for. The <a href=\"{coming.RESULTS}\" target=\"_self\">Calendar</a> has the others." if count else ""
    return look.plain_card("Saved and Waiting for the Result", "", rows, f"We may renew a company’s estimate until its result is out. It then has a new day.{more}", "or or-wait")


def hero_html(judged, lines):
    shown = judged[judged["kind"] == "report"]
    if not len(judged):
        first = next((line for line in lines if line[1].kind == "report"), lines[0] if lines else None)
        title = f"No Result Is In Yet. The First One Is Due {first[2].split(', ', 1)[-1] if first else 'Soon'}." if first else "No Result Is In Yet."
        return look.hero(VIEW, title, "We save each estimate before the result is known. The real figure will stand beside it here, whether we were close or not.")
    parts = []
    if len(shown):
        parts.append(f"{shown['inside'].eq(True).sum()} of {len(shown)} Economic Reports Landed in Our Likely Range")
    known = judged[judged["closer"].notna()]
    if len(known):
        parts.append(f"Closer Than the Figure Before in {known['closer'].eq(True).sum()} of {len(known)}")
    few = f" With {len(judged)} result{'s' if len(judged) > 1 else ''}, it is too early to say how good we are." if len(judged) < FEW else ""
    return look.hero(VIEW, ". ".join(parts) + "." if parts else f"{len(judged)} Results So Far.", f"Every estimate that we saved before its result, misses included.{few}")


def draw(colors):
    now = today.now()
    rows = record.all_of(news_feed.out(), data.load("own_quarters"), data.load("estimate_results"), now.timestamp())
    judged = record.judged(rows)
    both = rows.assign(off=judged["off"], inside=judged["inside"].astype(object), closer=judged["closer"].astype(object)).astype(object)
    both = both.where(both.notna(), None)
    lines, count = waiting(now)
    look.draw_styles(colors)
    with st.container(key="rw_page"):
        look.draw(styles(colors), hero_html(judged, lines), results_card(both) if len(both) else "", waiting_card(lines, count) if lines else "")
        if len(rows) > MOST:
            with st.expander("Every Result in One Table"):
                st.dataframe(table_of(rows), hide_index=True)
        with st.expander("How This Page Works"):
            st.markdown(METHOD)


def table_of(rows):
    return pd.DataFrame({
        "Result": rows["name"], "Out": pd.to_datetime(rows["released"]).dt.date, "Saved": rows["made"], "Our Estimate": rows["estimate"], "Likely From": rows["low"], "Likely To": rows["high"],
        "Real Figure": rows["actual"], "Figure Before": rows["before"]})


METHOD = f"""
- **Saved first.** An estimate is here only if we saved it on an earlier day than the result. Each has the day it was saved.
- **Nothing is taken out.** Once a result is in, its row stays as it is, good or bad.
- **The real figure** comes from the office's or the company's own report. We compare it with the number that Yahoo Finance gives, and show it only where both agree. Otherwise it says "Not Confirmed".
- **Economic reports** have a likely range. In our tests on past reports 8 to 9 of 10 results fell inside it. The chart of those tests is under [Economic Reports](markets?view=Calendar&part=Economic+Reports).
- **Companies** are here where we count profit per share the way analysts do. Our sales estimates, and profits that we count as reported, aren't here yet, because the real figure comes only with the company's full report.
- **Closer than the figure before** is the simplest test: did our estimate help more than just repeating last month's figure, or last year's for a company? We haven't compared ourselves with economists.
- With fewer than {FEW} results, luck decides too much to say how good we are.
- These are estimates, not advice.
"""
