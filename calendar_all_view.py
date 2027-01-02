"""All Together, the first part of the Calendar on the Markets page: three weeks with the days' economic reports and the companies that
report, and below them everything about the pressed day. The other parts hold each kind in full.

The grid is a static page: the days are radio buttons, so that a press needs no server. It opens with the next day that has a main
economic report or a very large company.
"""

import html

import pandas as pd
import streamlit as st

import blocks
import coming as dates
import countries
import country_choice
import market_look as look
import market_today as market
import payouts_view
import reports_view
import research_view as research
import results_moves
import results_week_view
import today_view as today
import tool_data as data
import us_holidays
import visitor_tools
from market_sections import draw_heading

VIEW = "All Together"
WEEKS = 3
LEAST = {"us": 2e9, "in": 5000 * countries.CRORE}  # companies whose results are counted, as on Company Results in the USA
HUGE = {"us": 50e9, "in": 1e5 * countries.CRORE}  # a company that makes a day important by itself
MAIN = ("Jobs Report: Jobs", "Consumer Inflation (CPI)", "Producer Inflation", "Federal Reserve")  # of the USA
LOGOS, ROWS = 4, 6


def is_main(name, place):
    return name.startswith(MAIN) if place == reports_view.HOME else name.startswith(("Consumer Inflation", "Reserve Bank"))


def short(name):
    """A report's name for a narrow box."""
    return name.split(":")[0].split(" Without ")[0].replace(" (CPI)", "").replace(" (PPI)", "").replace("New Unemployment Claims", "Jobless Claims").replace("Consumer Inflation", "Inflation")


def is_open_on(day, country):
    return us_holidays.trades_on(day) if country is countries.US else countries.trades_on(day, country)


def first_monday(now):
    day = pd.Timestamp(now.date())
    return day + pd.Timedelta(days=7 - day.weekday()) if day.weekday() >= 5 else day - pd.Timedelta(days=day.weekday())


def collected(snapshot, now, country):
    """(results, reports, dividends, splits, new companies) of the three weeks, each with a column day, a plain date."""
    plain = lambda when: pd.to_datetime(when).dt.tz_localize(None).dt.normalize()
    table = today.stocks_of(snapshot)
    results = market.coming_results(table, today.now(), 7 * WEEKS + 2, country)
    results = results[results["marketCap"].fillna(0) >= LEAST[country.code]]
    results = results.assign(day=plain(results["day"]))
    home = reports_view.HOME if country is countries.US else country.name
    events = [event for event in reports_view.coming(snapshot if country is countries.US else None, data.load("world_events", countries.US), today.now()) if event["country"] in (home, reports_view.HOME)]
    reports = pd.DataFrame([{"day": countries.local(event["time"], country).tz_localize(None).normalize(), "clock": market.clock(countries.local(event["time"], country)), "main": is_main(event["name"], event["country"]), **event} for event in events])
    dividends = splits = new = pd.DataFrame()
    if country is countries.US:
        dividends, splits, new = data.load("dividend_days"), data.load("splits"), data.load("coming_listings")
        if len(dividends):
            days = {own: payouts_view.last_buy(own) for own in dividends["own"].unique()}
            dividends = dividends.assign(day=pd.to_datetime(dividends["own"].map(days)))
        splits = splits.assign(day=pd.to_datetime(splits["date"])) if len(splits) else splits
        new = new.assign(day=pd.to_datetime(new["date"])) if len(new) else new
    return results, reports, dividends, splits, new


def on(table, day):
    return table[table["day"].eq(day)] if len(table) else table


def opening_day(days, results, reports, now, country):
    """The next day with a main report or a very large company, or else the first with anything."""
    ahead = [day for day in days if day >= pd.Timestamp(now.date())] or days
    for day in ahead:
        if len(reports) and len(on(reports, day)) and on(reports, day)["main"].any() or len(here := on(results, day)) and here["marketCap"].max() >= HUGE[country.code]:
            return day
    return next((day for day in ahead if len(on(results, day)) or len(on(reports, day))), ahead[0])


def headline(results, reports, now, country):
    """(the title, a sentence about the next large company and the busiest day)."""
    count, said = len(results), []
    title = f"{count} {'Company Reports' if count == 1 else 'Companies Report'} in Three Weeks." if count else "No Large Company Reports in the Next Three Weeks."
    main = reports[reports["main"]] if len(reports) else reports
    if len(main):
        main = main.assign(ours=main["country"].eq(reports_view.HOME if country is countries.US else country.name)).sort_values("ours", ascending=False, kind="stable")
        prices = main[main["name"].str.startswith("Consumer Inflation")]
        first = (prices if len(prices) else main).iloc[0]
        title += f" {'Inflation' if len(prices) else short(first['name'])} Comes on {first['day']:%B} {first['day'].day}."
    huge = results[results["marketCap"] >= HUGE[country.code]]
    if len(huge):
        first = huge.sort_values(["day", "marketCap"], ascending=[True, False]).iloc[0]
        said.append(f"The next large one {'should be' if first['nextEarningsIsEstimate'] else 'is'} {html.escape(research.short_name(first['company']))}, on {first['day']:%B} {first['day'].day}.")
    counts = results.groupby("day").size()
    if len(counts) > 1 and counts.max() > 1:
        said.append(f"The busiest day is {counts.idxmax():%B} {counts.idxmax().day}, with {counts.max()}.")
    return title, " ".join(said)


def box_html(day, number, chosen, results, reports, first):
    """One day of the grid."""
    kinds, home = {}, country_choice.current() is countries.US
    for name, place, main in zip(reports["name"], reports["country"], reports["main"]) if len(reports) else ():
        name = short(name) if home or place != reports_view.HOME else f"US {short(name)}"
        kinds[name] = kinds.get(name, False) or main
    names = sorted(kinds.items(), key=lambda one: not one[1])
    said = "".join(f'<span class="ca-event{" ca-main" if main else ""}{" ca-second" if at else ""}">{html.escape(name)}</span>' for at, (name, main) in enumerate(names[:2]))
    if len(names) > 1:
        said += f'<span class="ca-rest ca-phone">+{len(names) - 1} more</span>' + (f'<span class="ca-rest ca-wide">+{len(names) - 2} more</span>' if len(names) > 2 else "")
    large = results.sort_values("marketCap", ascending=False)
    logos = "".join(f'<i data-logo="{html.escape(ticker, quote=True)}"{" class=ca-wide" if at >= 2 else ""}></i>' for at, ticker in enumerate(large["ticker"].head(LOGOS)))
    count = len(results)
    more = "".join(f'<em class="{kind}">{f"+{count - shown}"}</em>' for kind, shown in (("ca-wide", LOGOS), ("ca-phone", 2)) if count > shown)
    firms = f'<span class="ca-logos" aria-label="{count} companies report">{logos}{more}<b>{count} {"company" if count == 1 else "companies"}</b></span>' if count else ""
    when = f"{day:%b} {day.day}" if day == first or day.day == 1 else str(day.day)
    return f'<label class="ca-day"><input type="radio" name="rs-day" value="{day:%Y-%m-%d}"{" checked" if chosen else ""} aria-label="{day:%A, %B} {day.day}"><span class="ca-date">{when}</span>{said}{firms}</label>'


def reports_table(reports, country):
    """The day's economic reports with the last figure, and ours where we have one."""
    body = ""
    for event in reports.sort_values(["main", "time"], ascending=[False, True]).to_dict("records"):
        ours = dates.estimates_view.before(event["name"], event["time"]) if event["country"] == reports_view.HOME else None
        last = reports_view.figure(event["name"], event.get("before"))
        where = "" if country is countries.US else f"{'USA' if event['country'] == reports_view.HOME else event['country']}, "
        body += f'<tr><th scope="row">{html.escape(event["name"])}<small>{where}{event["clock"]}</small></th><td>{last or "–"}</td><td>{f"<b>{reports_view.figure(event["name"], ours["estimate"])}</b>" if ours is not None else "None"}</td></tr>'
    return f'<table><thead><tr><th scope="col">Economic Report</th><th scope="col">Last Time</th><th scope="col">BullArrow Estimate</th></tr></thead><tbody>{body}</tbody></table>'


def results_table(results, estimates, moves, country):
    """The day's largest companies, what analysts expect of each and how far its stock usually goes."""
    body = ""
    for row in results.sort_values("marketCap", ascending=False).head(ROWS).itertuples():
        known = {what: figure for what, figure, _ in dates.expected_figures(row.ticker, row.day, estimates, country)}
        usual = f"±{results_moves.usual(moves[row.ticker]):.1%}" if row.ticker in moves else "–"
        when = row.session or ("Day is a guess" if row.nextEarningsIsEstimate else "")
        body += (f'<tr><th scope="row"><span data-logo="{html.escape(row.ticker, quote=True)}"></span><span>{research.link(row.ticker, row.company)}<small>{when}</small></span></th><td>{known.get(dates.PROFIT, "–")}</td><td class="ca-wide">{known.get(dates.SALES, "–")}</td>'
                 + (f"<td>{usual}</td>" if country.filings else "") + "</tr>")
    return (f'<table><thead><tr><th scope="col">Company</th><th scope="col">Analysts Expect, a Share</th><th scope="col" class="ca-wide">Sales They Expect</th>{"<th scope=col>Usual Move After</th>" if country.filings else ""}</tr></thead><tbody>{body}</tbody></table>')


def line_html(title, rows, more=""):
    return f'<p class="ca-line"><b>{title}:</b> {", ".join(rows)}{more}</p>' if rows else ""


def day_html(day, number, results, reports, dividends, splits, new, estimates, moves, known, country):
    """Everything about one day."""
    inside = reports_table(reports, country) if len(reports) else ""
    if count := len(results):
        said = f"{count} {'company reports' if count == 1 else 'companies report'}{f', the {ROWS} largest here' if count > ROWS else ''}"
        inside += f'<p class="ca-note">{said}</p>{results_table(results, estimates, moves, country)}'
    named = lambda row: research.link(row.ticker, row.company) if row.ticker in known else html.escape(research.short_name(row.company))
    if len(dividends):
        top = dividends.nlargest(5, "marketCap")
        inside += line_html("Last Day to Buy for the Next Dividend", [f"{named(row)} ({row.yieldNow:.1f}% a year)" for row in top.rename(columns={"yield": "yieldNow"}).itertuples()], f", and {len(dividends) - 5} more" if len(dividends) > 5 else "")
    if len(splits):
        inside += line_html("Splits", [f"{named(row)}, {row.before:g} shares become {row.after:g}" for row in splits.head(4).itertuples()], f", and {len(splits) - 4} more" if len(splits) > 4 else "")
    if len(new):
        inside += line_html("Expected to Start Trading", [html.escape(research.short_name(row.company)) for row in new.head(5).itertuples()])
    return f'<section class="ca-card ca-about ca-about-{number}"><h2>{day:%A, %B} {day.day}</h2>{inside or "<p>Nothing large is planned.</p>"}</section>'


def draw_styles(c):
    st.html(f"""<style>
    .ca {{font-variant-numeric: tabular-nums; line-height: 1.35; display: grid; gap: .75rem;}} .ca :is(h1, h2, p) {{margin: 0 !important; padding: 0;}} .ca input {{position: absolute; opacity: 0; width: 1px; height: 1px; pointer-events: none;}}
    .ca-head {{display: flex; justify-content: space-between; align-items: flex-start; gap: .6rem 2rem;}} .ca-head p {{color: {c["muted"]}; font-size: var(--text); margin-top: .25rem !important;}} .ca-head .share-it {{flex: none;}}
    .ca-grid {{display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 1px; background: {c["line"]}; border: 1px solid {c["line"]}; border-radius: 16px; overflow: hidden;}} .ca-grid > p {{background: {c["surface"]}; color: {c["muted"]}; font-size: var(--small); padding: .45rem .8rem;}}
    .ca-day, .ca-shut {{background: {c["surface"]}; min-height: 7.4rem; padding: .6rem .8rem; display: flex; flex-direction: column; align-items: flex-start; gap: .25rem; cursor: pointer; box-sizing: border-box; min-width: 0;}} .ca-shut {{cursor: default; color: {c["muted"]}; font-size: var(--small); background: {c["panel"]};}} .ca-day:hover {{background: {c["tint"]};}}
    .ca-day:has(:checked) {{box-shadow: inset 0 0 0 2px {c["ink"]};}} .ca-day:has(:focus-visible) {{box-shadow: inset 0 0 0 3px {c["accent"]};}} .ca-date {{font-weight: 600; font-size: var(--text); color: {c["ink"]};}} .ca-past {{opacity: .55;}}
    .ca-event {{max-width: 100%; font-size: var(--small); font-weight: 500; line-height: 1.25; border-radius: 6px; padding: .12rem .45rem; background: {c["stripe2"]}; color: {c["ink"]};}} .ca-main {{background: {c["ink"]}; color: {c["surface"]};}} .ca-rest {{font-size: var(--small); color: {c["muted"]};}}
    .ca-logos {{display: flex; align-items: center; gap: .25rem; margin-top: auto; color: {c["muted"]}; font-size: var(--small);}} .ca-logos i {{line-height: 0;}} .ca-logos .logo {{width: 1.6rem; height: 1.6rem; margin: 0; border-radius: 6px;}} .ca-logos em {{font-style: normal;}} .ca-logos b {{font-weight: 400;}} .ca-logos:has(.logo) b {{display: none;}} .ca-logos:not(:has(.logo)) :is(i, em) {{display: none;}}
    .ca-key {{display: flex; flex-wrap: wrap; gap: .2rem 1.4rem; color: {c["muted"]}; font-size: var(--small);}} .ca-key span::before {{content: ""; display: inline-block; width: .85rem; height: .85rem; border-radius: 4px; margin-right: .4rem; vertical-align: -.1rem; background: {c["ink"]};}} .ca-key span:nth-child(2)::before {{background: {c["stripe2"]}; box-shadow: inset 0 0 0 1px {c["line"]};}} .ca-key span:nth-child(3)::before {{display: none;}}
    .ca-card {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 16px; padding: 1.1rem 1.2rem;}} .ca-about {{display: none;}} .ca-card h2 {{font-size: var(--block-title); font-weight: 600;}} .ca .ca-note, .ca-about > p {{color: {c["muted"]}; font-size: var(--small); margin-top: .9rem !important;}} .ca .ca-line {{color: {c["ink"]}; font-size: var(--text);}} .ca-line b {{font-weight: 600;}} .ca a {{color: {c["ink"]};}}
    .ca table {{width: 100%; border-collapse: collapse; margin: .5rem 0 0; font-size: var(--table); color: {c["ink"]};}} .ca :is(th, td) {{border: 0; border-top: 1px solid {c["line"]}; padding: .55rem 0 .55rem 1rem; text-align: right; font-weight: 400;}} .ca thead th {{border-top: 0; color: {c["muted"]}; font-size: var(--small); vertical-align: bottom; padding-bottom: .3rem;}}
    .ca :is(th, td):first-child {{text-align: left; padding-left: 0;}} .ca tbody th {{font-weight: 600;}} .ca tbody th:has([data-logo]) {{display: flex; align-items: center; gap: .6rem;}} .ca tbody th [data-logo] {{line-height: 0;}} .ca tbody th [data-logo]:empty {{display: none;}} .ca tbody th .logo {{width: 2rem; height: 2rem; margin: 0; border-radius: 8px;}} .ca tbody a {{text-decoration: none;}} .ca tbody a:hover {{text-decoration: underline;}} .ca tbody small {{display: block; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
    .ca-phone {{display: none;}} .ca-links {{display: flex; flex-wrap: wrap; gap: .5rem;}} .ca .ca-links a {{font-weight: 500; font-size: var(--text); border: 1px solid {c["edge"]}; border-radius: 99px; padding: .4rem .95rem; text-decoration: none;}} .ca-links a:hover {{background: {c["tint"]};}}
    @media (max-width: 640px) {{
      .ca-wide, .ca-second {{display: none !important;}} .ca-phone {{display: inline;}} .ca-head {{align-items: flex-start;}} .ca-grid {{margin: 0 -.35rem;}} .ca-grid > p {{padding: .35rem .3rem;}} .ca-day, .ca-shut {{padding: .4rem .25rem; min-height: 6.6rem; gap: .2rem;}} .ca-shut {{font-size: var(--small);}}
      .ca-event {{padding: .12rem .1rem; font-size: var(--small); letter-spacing: -.045em; overflow-wrap: anywhere; hyphens: auto;}} .ca-rest {{font-size: var(--small);}} .ca-logos {{flex-wrap: wrap; gap: .15rem;}} .ca-logos .logo {{width: 1.35rem; height: 1.35rem;}} .ca-logos b {{font-size: var(--small); letter-spacing: -.045em;}} .ca-card {{padding: 1rem;}} .ca :is(th, td) {{padding-left: .6rem;}}
    }}
    </style>""")


def draw(colors):
    snapshot, country = today.latest(), country_choice.current()
    if not snapshot:
        with blocks.block("cal_all"):
            draw_heading("Calendar", "Today's prices and dates aren't here right now.")
        return
    now = countries.local(today.now(), country)
    start = first_monday(now)
    days = [day for day in pd.date_range(start, periods=7 * WEEKS) if day.weekday() < 5]
    results, reports, dividends, splits, new = (table[table["day"].between(days[0], days[-1])] if len(table) else table for table in collected(snapshot, now, country))
    estimates = data.load("estimates")
    estimates = estimates.drop_duplicates("ticker").set_index("ticker") if len(estimates) else estimates
    moves = results_week_view.known_moves(results) if country.filings else {}
    trading = [day for day in days if is_open_on(day, country)]
    chosen, known = opening_day(trading, results, reports, now, country), set(data.scan_table().index)
    title, lead = headline(results, reports, now, country)
    top = results.nlargest(5, "marketCap").sort_values("day", kind="stable")
    shared = research.share("move", "The Next Three Weeks", title, {"type": "list", "rows": [(research.short_name(row.company), f"{row.day:%b} {row.day.day}") for row in top.itertuples()]}, lead, view="Calendar") if len(top) else ""
    boxes, about, shows = "".join(f"<p>{name}</p>" for name in ("Mon", "Tue", "Wed", "Thu", "Fri")), "", ""
    for number, day in enumerate(days):
        if day not in trading:
            boxes += f'<div class="ca-shut"><span class="ca-date">{f"{day:%b} {day.day}" if day == days[0] else day.day}</span>Market Closed</div>'
            continue
        here = [on(table, day) for table in (results, reports, dividends, splits, new)]
        box = box_html(day, number, day == chosen, here[0], here[1], days[0])
        boxes += box.replace('class="ca-day"', 'class="ca-day ca-past"') if day < pd.Timestamp(now.date()) else box
        about += day_html(day, number, *here, estimates, moves, known, country)
        shows += f'.ca:has([name="rs-day"][value="{day:%Y-%m-%d}"]:checked) .ca-about-{number} {{display: block;}}'
    key = '<p class="ca-key"><span>Main economic reports</span><span>Other economic reports</span><span>Logos are companies that report. +3 means 3 more</span></p>'
    parts = [("See All Company Results", "Company Results"), ("See All Economic Reports", "Economic Reports"), *([("See All Dividends and Splits", "Dividends and Splits")] if country is countries.US else [])]
    links = "".join(f'<a href="markets?view=Calendar&amp;part={part.replace(" ", "+")}" target="_self">{text}</a>' for text, part in parts)
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    draw_styles(colors)
    zone = "New York time" if country is countries.US else "Indian time"
    with st.container(key="rw_page"):
        st.html(f'<style>{shows}</style><div class="ca"><header class="ca-head"><div><h1 class="page-title">{title}</h1><p>{lead}</p></div>{shared}</header><div class="ca-grid" role="radiogroup" aria-label="Day">{boxes}</div>{key}{about}<div class="ca-links">{links}</div>'
                f'<p class="ca-note">Times are {zone}. {"Usual Move is how far the stock typically went after its last reports, up or down. It does not tell which way the next one goes. " if country.filings else ""}Companies worth {countries.money(LEAST[country.code], country)} or more are counted.</p></div>')
    visitor_tools.draw_script()
