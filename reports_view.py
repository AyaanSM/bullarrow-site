"""Economic Reports, a part of the Markets page's Calendar: what comes out next, what it said last time, and how much the S&P 500
moved on the days of the four that investors watch most. The moves come from economic_days.py and the official days in data/report_days.csv.

India's page starts with India's own reports, then those of the USA, all in Indian time. We have no official list of the days on which India's
came out in the past, so it says nothing about moves.
"""

import html

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import economic_days as days
import economic_estimates_view as estimates
import market_look as look
import market_today as market
import news_feed
import outcomes
import research_view as research
import today_view as today
import tool_data as data
import visitor_tools
from market_sections import draw_heading

VIEW, OUT = "Economic Reports", "Already Out"
HOME = days.HOME
LARGE = .025  # a move that fills a bar
MORE = 1.2  # times the usual day, from which a report's days count as busier
MAIN = {  # name, the time in New York, and why it matters
    "jobs": ("The Jobs Report", "8:30 AM", "How many jobs companies added or cut, and unemployment"),
    "cpi": ("Consumer Inflation (CPI)", "8:30 AM", "How fast prices in shops rise. High inflation keeps interest rates up"),
    "fed": ("Federal Reserve Decision", "2:00 PM", "The interest rate that all others follow"),
    "ppi": ("Producer Inflation (PPI)", "8:30 AM", "What companies pay and charge each other, often before shops follow"),
}
NAMES = {"jobs": "Jobs Report", "cpi": "Consumer Inflation", "fed": "Federal Reserve", "ppi": "Producer Inflation"}
UNITS = (  # the start of a report's name, and what its number is
    (("Consumer Inflation", "Producer Inflation", "The Fed's Inflation"), "{:g}% in a Year"), (("Jobs Report: Unemployment", "Unemployment"), "{:g}% Without Work"),
    (("Jobs Report: Jobs", "Private Jobs"), "jobs"), (("New Unemployment Claims",), "{:,g},000 People"), (("Factory Activity", "Services Activity"), "score"),
    (("Retail Sales", "Factory Orders", "Economic Growth"), "change"),
)


def figure(name, value):
    """A report's number in words, or "" for one whose unit isn't known."""
    if pd.isna(value):
        return ""
    unit = next((unit for starts, unit in UNITS if name.startswith(starts)), None)
    if unit == "jobs":
        return f"{abs(value):,g},000 Jobs {'Added' if value > 0 else 'Lost'}" if value else "No Jobs Added"
    if unit == "score":
        return f"{value:g}, {'Growing' if value > 50 else 'Shrinking' if value < 50 else 'Unchanged'}"
    if unit == "change":
        return f"{'+' if value > 0 else '−' if value < 0 else ''}{abs(value):g}%"
    return unit.format(value) if unit else ""


def tags(name, event):
    said = [("", f"Last Time {text}")] if (text := figure(name, event.get("before"))) else []
    return said + ([("", f"Expected {text}")] if (text := figure(name, event.get("expected"))) else [])


def when_text(time):
    time = countries.local(time, country_choice.current())
    return f"{today.day_text(time)}, {market.clock(time)}"


def coming(snapshot, world, now):
    """Every report ahead, soonest first, as dicts. The market snapshot has the US ones when the calendar's file is missing."""
    rows = world.astype({"period": object}).fillna({"period": ""}).to_dict("records") if len(world) else []
    if snapshot and not any(row["country"] == HOME for row in rows):
        rows += [{**event, "country": HOME, "before": None, "expected": None} for event in market.coming_events(snapshot, now)]
    ahead = sorted((row for row in rows if pd.Timestamp(row["time"]) >= now - pd.Timedelta(hours=1)), key=lambda row: row["time"])
    found = {}
    for row in ahead:  # a report without a fixed day is listed on several, so only the first one counts
        found.setdefault((row["country"], row["name"], row["period"]), row)
    return list(found.values())


def out_html(one):
    """A report that has come out: its figure beside the expected one, and a link to the office's own text."""
    import coming as dates  # it needs this file's figures

    day = countries.local(pd.Timestamp(one["time"], unit="s", tz="UTC"), countries.US)
    return (f'<li><div class="rw-name"><b>{html.escape(one["name"])}</b><span>{day:%a, %b} {day.day}, {market.clock(day)}</span></div>'
            f'<div class="rw-came">{dates.report_came(one)} <a href="{html.escape(one["link"], quote=True)}" target="_blank" rel="noopener noreferrer">Read the Report</a></div></li>')


def head_html(main):
    """What the columns are, on a computer."""
    names = ("Report", "S&amp;P 500, Last 12 Days", "Usual Move", "Last Time", "BullArrow Estimate", "") if main else ("Report", "Last Time", "BullArrow Estimate")
    return f'<li class="rw-head {"ee-main" if main else "ee-row"}" aria-hidden="true">{"".join(f"<span>{name}</span>" for name in names)}</li>'


def figures_html(event, expected):
    """The last figure and our estimate. expected comes from economic_estimates_view.ahead."""
    last, ours = figure(event["name"], event.get("before")) if event else "", expected.get(event["name"]) if event else None
    own = f'<b>{figure(event["name"], ours)}</b>' if ours is not None else "<span>No Estimate</span>"
    return f'<div class="rw-figure"><i>Last Time</i>{f"<b>{last}</b>" if last else "<span>n/a</span>"}</div><div class="rw-figure"><i>BullArrow Estimate</i>{own}</div>'


def main_html(key, next_day, moves, events, expected):
    name, clock, why = MAIN[key]
    last = events.get(key)
    line = f"{today.day_text(pd.Timestamp(next_day))}, {clock}" if next_day else "No Day Set Yet"
    drawn = f'{look.bars_html([move for _, move in moves["moves"][-days.SHOWN:]], LARGE, days.SHOWN)}<div class="rw-usual"><b>±{moves["usual"]:.1%}</b><span>Rose {moves["rose"]} of {len(moves["moves"])}</span></div>' if moves else '<p class="rw-none">No past moves to show</p>'
    return f'<li class="ee-main"><div class="rw-name"><b>{name}</b><span>{line}</span></div>{drawn}{figures_html(last, expected)}<div class="rw-why"><span>{why}</span></div></li>'


def plain_html(event, home, expected=None):
    """expected is only given for lists with a column for our estimate."""
    name = event["name"]
    if expected is not None:
        return f'<li class="ee-row"><div class="rw-name"><b>{name}</b><span>{when_text(event["time"])}</span></div>{figures_html(event, expected)}</li>'
    where = f"{event['country']}, " if not home else ""
    return f'<li><div class="rw-name"><b>{name}</b><span>{where}{when_text(event["time"])}</span></div>{look.tags_html(tags(name, event))}</li>'


def hero_html(found, ahead):
    """The report whose days were the busiest, if they were busier than others, or the next one."""
    top = max(found, key=lambda key: found[key]["usual"])
    about, day = found[top], ahead.get(top)
    name = NAMES[top]
    on = f" The Next One Is on {pd.Timestamp(day):%B} {pd.Timestamp(day).day}." if day else ""
    if about["usual"] >= MORE * about["normal"]:
        title = f"The {name.removeprefix('The ')} Moves Stocks the Most.{on}"
    else:
        title = f"Big Reports Barely Moved Stocks Lately. The {name} Did the Most.{on}"
    calm = [NAMES[key].replace("Federal Reserve", "the Federal Reserve").replace("Consumer Inflation", "consumer inflation").replace("Producer Inflation", "producer inflation") for key, one in found.items() if key != top and one["usual"] < MORE * one["normal"]]
    detail = f"On its last {len(about['moves'])} days the S&amp;P 500 typically moved {about['usual']:.1%} up or down, against {about['normal']:.1%} on any day. It rose on {about['rose']} of them."
    if calm:
        detail += f" The days of {research.joined(calm)} were about as calm as any other."
    rows = [(NAMES[key], f"±{one['usual']:.1%}", round(one["usual"], 4)) for key, one in sorted(found.items(), key=lambda pair: -pair[1]["usual"])]
    return look.hero("What the Market Listens To", title, detail, research.share("move", "What Moves the Market", title, {"type": "bars", "rows": rows}, "The middle move of the S&P 500 on each report's last 24 days, up or down.", view="Calendar"))


def draw_indian(colors):
    """What comes out next in India, the USA and elsewhere, with the last figures."""
    events, home = coming(None, data.load("world_events", countries.US), today.now()), countries.INDIA.name
    if not events:
        with blocks.block("cal_reports"):
            draw_heading(VIEW, "No major report is on the calendar right now.")
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    groups = {"India": [event for event in events if event["country"] == home], "The USA": [event for event in events if event["country"] == HOME],
              "Other Countries": [event for event in events if event["country"] not in (home, HOME)]}
    choices = {name: look.Choice("".join(plain_html(event, name != "Other Countries") for event in found), f"{name} ({len(found)})") for name, found in groups.items() if found}
    lead = (groups["India"] or groups["The USA"] or events)[0]
    day, where = countries.local(lead["time"], countries.INDIA), {HOME: "the USA"}.get(lead["country"], lead["country"])
    title = f"{lead['name']} in {where} Comes Out on {day:%B} {day.day}."
    last = figure(lead["name"], lead["before"])
    detail = " ".join(filter(None, (f"The last figure was {last.replace(' in a Year', ' in a year')}." if last else "", f"It is due at {market.clock(day)} Indian time.",
                                    "" if groups["India"] else "No report about India itself is due in the coming weeks.")))
    shared = research.share("move", "Reports Ahead", title, {"type": "list", "rows": [(event["name"], f"{(when := countries.local(event['time'], countries.INDIA)):%b} {when.day}") for event in (groups["India"] + groups["The USA"])[:5]]}, "The next reports about the economies of India and the USA.", view="Calendar")
    with st.container(key="rw_page"):
        look.draw(look.hero("The Next Report", title, detail, shared), look.card("reports", "What Comes Out Next", "", choices, "Times are Indian time."))
        with st.expander("How This Page Works"):
            st.markdown(INDIAN_METHOD)
    visitor_tools.draw_script()


def draw(colors):
    if country_choice.current() is countries.INDIA:
        draw_indian(colors)
        return
    now, saved = today.now(), data.load("report_days")
    events = coming(today.latest(), data.load("world_events"), now)
    closes = data.load_bars("^GSPC")
    found = days.reactions(saved, closes["close"].astype(float)) if len(saved) and len(closes) else {}
    if not events and not found:
        with blocks.block("cal_reports"):
            draw_heading(VIEW, "No major report is on the calendar right now.")
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    local = now.tz_convert(market.NEW_YORK)
    parts, choices = [], {}
    home, away = [event for event in events if event["country"] == HOME], [event for event in events if event["country"] != HOME]
    if found:
        today_ = f"{local:%Y-%m-%d}"
        # After its hour, today's report is no longer ahead
        out = {key: local > pd.Timestamp(f"{today_} {MAIN[key][1]}", tz=market.NEW_YORK) for key in MAIN}
        ahead = {key: days.next_day(saved, key, f"{local + pd.Timedelta(days=1):%Y-%m-%d}" if out[key] else today_) for key in MAIN}
        starts = {"jobs": "Jobs Report: Jobs", "cpi": "Consumer Inflation (CPI)", "ppi": "Producer Inflation", "fed": "Federal Reserve"}
        last = {key: next((event for event in home if event["name"].startswith(start)), None) for key, start in starts.items()}
        expected = estimates.ahead(ahead, home)
        parts += [estimates.styles(colors), hero_html(found, ahead), estimates.block(ahead, last)]
        order = sorted(MAIN, key=lambda key: ahead[key] or "9999")
        choices["The Main Four"] = look.Choice(head_html(True) + "".join(main_html(key, ahead[key], found.get(key), last, expected) for key in order))
    if home:
        choices["All in the US"] = look.Choice(head_html(False) * bool(found) + "".join(plain_html(event, True, expected if found else None) for event in home), f"All in the US ({len(home)})")
    came = [one for one in outcomes.newest(news_feed.out(), now.timestamp(), outcomes.KEEP) if one["kind"] == "report"]
    if came:
        choices[OUT] = look.Choice("".join(out_html(one) for one in came), f"{OUT} ({len(came)})")
        choices = {name: choices[name] for name in dict.fromkeys(("The Main Four", OUT, *choices)) if name in choices}
    if away:
        choices["Other Countries"] = look.Choice("".join(plain_html(event, False) for event in away), f"Other Countries ({len(away)})")
    parts.append(look.card("reports", "What Comes Out Next", "\"No Estimate\" means that we have no tested way to estimate that report yet." if found else "", choices,
                           "± is the middle size of the last 24 moves. Other news of the same day counts too, and past moves don't tell which way the next one goes. Times are New York time." if found else "Times are New York time."))
    with st.container(key="rw_page"):
        look.draw(*parts)
        with st.expander("How This Page Works"):
            st.markdown(METHOD)
    visitor_tools.draw_script()


METHOD = """
- **The days** of the four main reports come from the Bureau of Labor Statistics and the Federal Reserve. Reports that were canceled when the government closed in 2025 are left out, and those that came late count on the day they came out.
- **The moves** are those of the S&P 500 from one close to the next, over a report's last 24 days, without dividends. Three jobs reports since 2021 came out on a day without trading, and are left out.
- **Any day** is the middle size of all daily moves since the first of those 24 days.
- **Last time** is the number of the report before, from Yahoo Finance. For factories and services it is a score: above 50, more companies say that business grows than that it shrinks.
- **What BullArrow expects** is our own estimate, worked out from official figures only: past prices and jobs as first published, and gasoline prices. It hasn't been compared with economists' forecasts. The results are those first published, from the OECD and the Philadelphia Fed. Months whose report was canceled in 2025, or that can't be compared with a canceled one, are missing.
- **BullArrow Estimate** uses the way that came closest in tests on past reports. The average miss since 2015, without March 2020 to December 2021: consumer inflation 0.09 points, without food and energy 0.08, jobs 63,000, retail sales 0.44 points, producer inflation 0.28 points (since 2019), unemployment rate 0.1 points, new unemployment claims 7,000. For producer inflation we came closer than a simple guess (that prices rise as much as they usually do in that month), which missed by 0.34 points. But in 2024 and 2025 the simple guess was slightly better than ours. We tested it against figures that the government later corrected, so real misses may be a little larger.
  For the unemployment rate and claims, nothing we tried came closer than the last figure, so that is our estimate. For long-lasting goods it is the first count, published about ten days before the full report, which missed by 0.08 points.
- **Other days** come from Yahoo Finance and can still change. The list reaches a month ahead. China doesn't fix a day for some reports, so the first possible one is shown.
"""
INDIAN_METHOD = """
- **The days** come from Yahoo Finance and can still change. The list reaches a month ahead, so a decision of the Reserve Bank of India appears a month before it. China doesn't fix a day for some reports, so the first possible one is shown.
- **Last time** is the number of the report before, from Yahoo Finance. For factories and services it is a score: above 50, more companies say that business grows than that it shrinks.
- **How stocks moved** on such days is shown only for the USA, where the government publishes the exact days of the past.
"""
