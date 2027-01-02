"""What BullArrow expects from the next inflation and jobs reports, and how close its method came on past ones. A block of the Calendar's
Economic Reports. data/economic_estimates.csv has one row per report: "made" is the day an estimate was saved, or "test" for those worked
out afterwards from what was known before the report. A row without an actual figure is the estimate for a report that isn't out yet.
"""

import html

import pandas as pd

import market_board
import countries
import tool_data as data

SHOWN = 12
BREAK = ("2020-03", "2021-12")  # left out of the averages, and said so
KINDS = {"Inflation": "cpi", "Jobs added": "jobs"}
REPORTS = {"Inflation": "Consumer Inflation (CPI)", "Jobs added": "Jobs Report: Jobs Added"}  # their names on the calendar

OTHERS = {"Consumer Inflation Without Food and Energy": "Core inflation", "Retail Sales": "Retail sales", "Producer Inflation (PPI)": "Producer prices"}
LAST_FIGURE = ("New Unemployment Claims", "Jobs Report: Unemployment Rate")  # in our tests nothing came closer than the last figure
ORDERS = "Factory Orders for Long-Lasting Goods"


def month(period, form="%B"):
    return pd.Timestamp(f"{period}-01").strftime(form)


def number(kind, value, signed=False):
    if kind == "Inflation":
        return f"{value:.1f}%"
    return f"{'−' if value < 0 else '+' if signed and value > 0 else ''}{abs(value):,.0f},000" if round(value) else "0"


def styles(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    return f"""<style>
    .ee-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); margin-top: .7rem;}} .ee-one {{min-width: 0;}} .ee-one:only-child {{grid-column: 1 / -1;}} .ee-one + .ee-one {{border-left: 1px solid {c['line']}; padding-left: 1.4rem;}} .ee-one:first-child {{padding-right: 1.4rem;}}
    .ee-one > span, .ee-key, .ee-axis, .ee-months {{font-size: var(--small); color: {c['muted']};}} .ee-one h3 {{font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.02em; margin: .1rem 0 .2rem !important; padding: 0;}} .ee-one > p {{font-size: var(--text);}} .ee-one > p b {{font-weight: 600;}}
    .ee-plot {{position: relative; height: 8.5rem; margin: .9rem 3.6rem 0 0; display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr);}}
    .ee-axis {{position: absolute; left: 0; right: 0; border-top: 1px solid {c['line']};}} .ee-axis span {{position: absolute; left: 100%; top: -.65rem; padding-left: .4rem; white-space: nowrap;}}
    .ee-col {{position: relative;}} .ee-col i {{position: absolute; left: 50%; transform: translateX(-50%);}} .ee-range {{width: .7rem; background: {c['edge']}; border-radius: 3px;}} .ee-ours {{width: 1.3rem; height: 2px; margin-bottom: -1px; background: {c['ink']};}}
    .ee-came {{width: .6rem; height: .6rem; margin-bottom: -.3rem; border-radius: 50%; background: {c['accent']}; box-shadow: 0 0 0 2px {c['surface']};}} .ee-came.ee-out {{background: {red};}}
    .ee-months {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); margin: .3rem 3.6rem 0 0; text-align: center;}} .ee-months b {{color: {c['ink']}; font-weight: 600;}}
    .rw .ee-card .ee-key {{display: flex; flex-wrap: wrap; gap: .2rem 1.1rem; margin-top: 1rem !important; font-size: var(--small);}} .ee-key span {{display: inline-flex; align-items: center; gap: .4rem;}} .ee-key i {{position: static; transform: none; margin: 0; flex: none;}} .ee-key .ee-range {{height: .9rem;}}
    .rw-card.ee-card {{padding-bottom: .6rem;}} .ee-card .rw-end {{margin-top: .7rem !important;}}
    .rw .rw-list li.ee-main {{grid-template-columns: minmax(0, 13rem) 10rem 6rem 9rem 10.5rem minmax(0, 1fr); gap: .3rem 1.2rem;}} .rw .rw-list li.ee-row {{grid-template-columns: minmax(0, 22rem) 12rem minmax(0, 1fr);}} .ee-main .rw-why > span {{font-size: var(--small); color: {c['muted']};}} .ee-main .rw-usual b {{font-size: inherit;}}
    @media (max-width: 900px) {{.rw .rw-list li.ee-main, .rw .rw-list li.ee-row {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .4rem .8rem; align-items: start;}} .ee-row .rw-name {{grid-column: 1 / -1;}} .ee-main .rw-name b {{white-space: normal;}} .rw .rw-list li.ee-main .rw-why {{display: none;}} .ee-two {{grid-template-columns: minmax(0, 1fr);}} .ee-one:first-child {{padding-right: 0;}} .ee-one + .ee-one {{border-left: 0; padding: .9rem 0 0; margin-top: .9rem; border-top: 1px solid {c['line']};}} .ee-plot {{height: 7rem;}} .ee-months > :nth-last-child(even) {{visibility: hidden;}}}}
    </style>"""


def plot_html(kind, rows):
    values = rows[["low", "high", "actual", "estimate"]].stack()
    step = 1 if kind == "Inflation" else 100
    low, high = values.min() // step * step, -(-values.max() // step) * step
    at = lambda value: f"{(value - low) / (high - low) * 100:.1f}%"  # noqa: E731
    lines = "".join(f'<div class="ee-axis" style="bottom: {at(tick)}"><span>{number(kind, tick)}</span></div>' for tick in range(int(low), int(high) + 1, step if (high - low) / step <= 4 else 2 * step))
    drawn = ""
    for row in rows.itertuples():
        came = "" if pd.isna(row.actual) else f'<i class="ee-came{"" if row.low <= row.actual <= row.high else " ee-out"}" style="bottom: {at(row.actual)}"></i>'
        told = f"{month(row.month, '%B %Y')}: estimate {number(kind, row.estimate)}" + (f", result {number(kind, row.actual)}" if came else "")
        drawn += f'<div class="ee-col" title="{told}"><i class="ee-range" style="bottom: {at(row.low)}; height: calc({at(row.high)} - {at(row.low)})"></i><i class="ee-ours" style="bottom: {at(row.estimate)}"></i>{came}</div>'
    names = "".join(f"<span>{'<b>' if pd.isna(row.actual) else ''}{month(row.month, '%b')}{'</b>' if pd.isna(row.actual) else ''}</span>" for row in rows.itertuples())
    return f'<div class="ee-plot" role="img" aria-label="Our estimate and the result of the last {len(rows) - 1} reports">{lines}{drawn}</div><div class="ee-months" aria-hidden="true">{names}</div>'


def one_html(kind, rows, last, day):
    ahead, past = rows[rows["actual"].isna()].iloc[-1], rows[rows["actual"].notna()]
    calm = past[~past["month"].between(*BREAK)]
    miss, held = (calm["estimate"] - calm["actual"]).abs().mean(), round(100 * calm["actual"].between(calm["low"], calm["high"]).mean())
    name = month(ahead["month"])
    if kind == "Inflation":
        title, before = f"Prices Up About {number(kind, ahead['estimate'])} in a Year", f"{last:.1f}% the month before"
        missed = f"{miss:.2f} points"
    else:
        title = f"About {number(kind, ahead['estimate'])} Jobs {'Added' if ahead['estimate'] >= 0 else 'Lost'}"
        before = f"{abs(last):,.0f},000 {'added' if last > 0 else 'lost'} the month before"
        missed = f"{miss:,.0f},000 jobs"
    label = "Inflation" if kind == "Inflation" else "Jobs"
    return (f'<div class="ee-one"><span>{label} in {name}, Out {day}</span><h3>{title}</h3><p>Likely <b>{number(kind, ahead["low"])} to {number(kind, ahead["high"])}</b>, after {before}.</p>'
            f'{plot_html(kind, rows.tail(SHOWN + 1))}<p style="margin-top: .6rem !important">Off by <b>{missed}</b> on average. {held} of 100 results were in the likely range.</p></div>')


def _open(days):
    """{kind: its rows}, for estimates of reports that are still ahead. days has each report's next day."""
    saved, found = data.load("economic_estimates"), {}
    for kind, key in KINDS.items():
        rows = saved[saved["report"] == kind] if len(saved) else saved
        if len(rows) and days.get(key) and rows["actual"].isna().any() and rows.loc[rows["actual"].isna(), "month"].iloc[-1] == f"{pd.Timestamp(days[key]) - pd.DateOffset(months=1):%Y-%m}":
            found[kind] = rows
    return found


def before(name, time):
    """Our estimate for the report of this name that comes out at this time, as a row, or None. Only one that was saved on an earlier day."""
    kind = next((kind for kind, shown in {**REPORTS, **{kind: shown for shown, kind in OTHERS.items()}}.items() if shown == name), None)
    saved, day = data.load("economic_estimates", countries.US), countries.local(time, countries.US)
    if kind is None or not len(saved):
        return None
    rows = saved[saved["report"].eq(kind) & saved["month"].eq(f"{day - pd.DateOffset(months=1):%Y-%m}")]
    made = pd.to_datetime(rows["made"], format="%Y-%m-%d", errors="coerce")  # "test" is no day
    rows = rows[made < pd.Timestamp(day.date())]
    return rows.iloc[-1] if len(rows) else None


def ahead(days, events=()):
    """{a report's name on the calendar: our estimate}. events are the calendar's coming reports, days the next days of the main ones."""
    found = {REPORTS[kind]: rows[rows["actual"].isna()].iloc[-1]["estimate"] for kind, rows in _open(days).items()}
    saved = data.load("economic_estimates")
    for event in events:
        name, when = event["name"], countries.local(event["time"], countries.US)
        if kind := next((kind for start, kind in OTHERS.items() if name == start), None):
            rows = saved[saved["report"].eq(kind) & saved["actual"].isna() & saved["month"].eq(f"{when - pd.DateOffset(months=1):%Y-%m}")] if len(saved) else saved
            if len(rows):
                found[name] = rows["estimate"].iloc[-1]
        # Orders for long-lasting goods come out twice. At 10 AM it is the full report, whose first count is out already.
        elif (name in LAST_FIGURE or name == ORDERS and when.hour == 10) and pd.notna(event.get("before")):
            found[name] = event["before"]
    return found


def block(days, last):
    """The block, or "" without an estimate for a report that is still ahead. last has each report's newest figure."""
    parts, made = [], []
    for kind, rows in _open(days).items():
        key = KINDS[kind]
        if not last.get(key):
            continue
        day = pd.Timestamp(days[key])
        made.append(rows.loc[rows["actual"].isna(), "made"].iloc[-1])
        parts.append(one_html(kind, rows, last[key]["before"], f"{day:%b} {day.day}"))
    if not parts:
        return ""
    legend = '<p class="ee-key"><span><i class="ee-ours"></i>Our Estimate</span><span><i class="ee-range"></i>Likely Range</span><span><i class="ee-came"></i>Result</span><span><i class="ee-came ee-out"></i>Result Outside the Range</span></p>'
    newest = pd.Timestamp(max(made))
    end = f"Made by BullArrow on {newest:%b} {newest.day}, {newest.year}. Past estimates up to November 2026 were worked out on Dec 30, 2026 as a test, only from what was known before each report since 2015. Averages leave out March 2020 to December 2021, when misses were much larger."
    return f'<section class="rw-card ee-card"><h2>What BullArrow Expects</h2><div class="ee-two">{"".join(parts)}</div>{legend}<p class="rw-end">{html.escape(end)}</p></section>'
