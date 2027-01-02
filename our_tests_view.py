"""How the estimates of economic reports would have done on past reports: the last card of How Our Estimates Did (our_record_view.py).

data/economic_estimate_tests.csv has one row per past report: our estimate and its range, the real figure and a simple guess. They were worked out
afterwards, so they are never counted together with the estimates that were saved ahead of a result.
"""

import pandas as pd
import streamlit as st

import economic_estimates_view as estimates
import market_look as look
import tables
import tool_data as data

BREAK = ("2020-03", "2021-12")  # left out of the averages, and said so
JOBS = "Jobs added"
# {report: (its name on the page, the simple guess that came closest)}
REPORTS = {
    "Jobs added": (estimates.REPORTS["Jobs added"], "The average of 12 months"),
    "Inflation": (estimates.REPORTS["Inflation"], "Prices move as usual that month"),
    "Core inflation": ("Consumer Inflation Without Food and Energy", "Same as last month"),
    "Producer prices": ("Producer Inflation (PPI)", "Prices move as usual that month"),
    "Retail sales": ("Retail Sales", "The average of 12 months"),
    "Unemployment rate": ("Jobs Report: Unemployment Rate", "Same as last month"),
    "Economic growth": ("Economic Growth (GDP)", "The average of 4 quarters"),
}
ABOUT = "We worked these out on December 30 and 31, 2026, each only from what was known before its report. We did not publish them at the time, so they never count in the results above."


def styles(c):
    return """<style>
    .rw .rw-list.ot li {grid-template-columns: minmax(0, 16rem) 10.5rem 13.5rem 7.5rem 9rem minmax(0, 1fr); gap: .3rem 1.2rem;}
    .ot .rw-name b {white-space: normal;}
    @media (max-width: 900px) {.rw .rw-list.ot li {grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .4rem .8rem; align-items: start;} .ot .rw-name, .ot .rw-tags {grid-column: 1 / -1;}}
    </style>"""


def first_month(period):
    """2026-11, and 2026-10 for the fourth quarter of 2026."""
    return f"{period[:4]}-{int(period[5]) * 3 - 2:02d}" if "Q" in period else period


def month_text(period):
    return f"{period[4:]} {period[:4]}" if "Q" in period else estimates.month(period, "%b %Y")


def of(table, report):
    """The tests of one report, oldest first, with what each missed by and whether its month is among those left out of the averages."""
    rows = table[table["report"] == report].copy()
    rows["off"], rows["plainOff"] = (rows["estimate"] - rows["actual"]).round(1), (rows["plain"] - rows["actual"]).round(1)
    start = rows["month"].map(first_month)
    rows["left"] = start.between("2020-01" if rows["month"].str.contains("Q").any() else BREAK[0], BREAK[1])
    return rows


def miss_text(report, value):
    return f"{round(value) * 1000:,} Jobs" if report == JOBS else f"{value:.2f} Points"


def size_text(report, value):
    return f"{abs(value) * 1000:,.0f} Jobs" if report == JOBS else f"{abs(value):.1f} Points"


def row_html(report, rows):
    name, guess = REPORTS[report]
    calm = rows[~rows["left"]]
    ours, plain = calm["off"].abs().mean(), calm["plainOff"].abs().mean()
    worst, held = calm.loc[calm["off"].abs().idxmax()], calm["actual"].between(calm["low"], calm["high"]).sum()
    cell = lambda label, main, small: f'<div class="rw-figure"><i>{label}</i><b>{main}</b><span>{small}</span></div>'  # noqa: E731
    tag = ("g", "We Were Closer") if ours < plain else ("r", "Simple Guess Was Closer")
    return (
        f'<li><div class="rw-name"><b>{name}</b><span>{len(calm)} Tests, {month_text(rows["month"].iloc[0])} to {month_text(rows["month"].iloc[-1])}</span></div>'
        f'{cell("Our Average Miss", miss_text(report, ours), f"Closer in {(calm.off.abs() < calm.plainOff.abs()).sum()}, farther in {(calm.off.abs() > calm.plainOff.abs()).sum()}")}{cell("Simple Guess Missed by", miss_text(report, plain), guess)}'
        f'{cell("Our Worst Miss", size_text(report, worst["off"]), month_text(worst["month"]))}{cell("In Our Likely Range", f"{held} of {len(calm)}", "Meant to be 8 of 10")}{look.tags_html([tag])}</li>'
    )


def card(table):
    """The card, or "" without the tests."""
    parts = {report: rows for report in REPORTS if len(rows := of(table, report))} if len(table) else {}
    if not parts:
        return ""
    head = "".join(f"<span>{name}</span>" for name in ("Report", "Our Average Miss", "Simple Guess Missed by", "Our Worst Miss", "In Our Likely Range", ""))
    end = "Where the simple guess was closer, we don’t use our own method. Averages and worst misses leave out March 2020 to December 2021, when the pandemic broke every pattern. "
    if JOBS in parts:
        worst = parts[JOBS].loc[parts[JOBS]["off"].abs().idxmax()]
        end += f"In {estimates.month(worst['month'], '%B %Y')} we would have been off by {abs(worst['off']) / 1000:.1f} million jobs. "
    end += "Those months are in the table below. A few months without a full report, such as October 2025, could not be tested. Producer prices are compared with figures that were corrected later, all others with the first ones published."
    return look.plain_card("Tested on the Past, Worked Out Afterwards", ABOUT, f'<li class="rw-head" aria-hidden="true">{head}</li>{"".join(row_html(report, rows) for report, rows in parts.items())}', end, "ot")


def table_of(report, rows):
    """Every test of a report, newest first, in the report's own unit."""
    times = 1000 if report == JOBS else 1
    shown = {"Month": rows["month"].map(month_text)}
    for label, name in {"Our Estimate": "estimate", "Likely From": "low", "Likely To": "high", "Real Figure": "actual", "We Were Off by": "off", "Simple Guess": "plain", "It Was Off by": "plainOff"}.items():
        shown[label] = (rows[name] * times).round(1).astype("int64" if report == JOBS else "float64")
    return pd.DataFrame({**shown, "In the Averages": rows["left"].map({True: "No", False: "Yes"})}).iloc[::-1]


def draw_all(table):
    """Every test, one report at a time."""
    with st.expander(f"All {len(table):,} Past Tests"):
        names = [report for report in REPORTS if report in set(table["report"])]
        report = st.selectbox("Report", names, format_func=lambda one: REPORTS[one][0], key="ot_report")
        st.caption("Jobs, as first reported." if report == JOBS else "Percent. “Off by” is in points.")
        number = st.column_config.NumberColumn(format="localized" if report == JOBS else "%.1f")
        rows = table_of(report, of(table, report))
        tables.draw(rows, first=24, hide_index=True, column_config={name: number for name in rows.columns[1:-1]})


def load():
    return data.load("economic_estimate_tests")
