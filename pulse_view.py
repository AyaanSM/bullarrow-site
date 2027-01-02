"""Market pulse on the Market Dashboard: a list of what is new, where a click on a row shows what stands behind its number.

    ?view=Movers&part=Market+Pulse                    the list
    ?view=Movers&part=Market+Pulse&pulse=insiders     one row

market_pulse.py holds the rows and turns each source into the same kind of events. A row without data, or without an event
in a month, is left out, so nobody opens an empty page.
"""

import functools
import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import country_choice
import filings_engine as filings
import market_board
import market_pulse as pulse
import market_today as market
import price_signals as signals
import pulse_week_view as week
import research_view as research
import today_view as today
import tool_data as data
import visitor_tools
import warning_odds as odds

VIEW, PARAM = "Market Pulse", "pulse"
ICON = "vital_signs"
SHOWN = 40  # events at first, and how many more each click adds
EVERYTHING = "All"
SPANS = {  # how far back a row can go, in days. Its first pages come from the small daily file, and older ones from the large weekly one
    "announcements": {"Past Month": pulse.MONTH, "Past 4 Months": filings.KEEP_DAYS},
    "insiders": {"Past Month": pulse.MONTH, "Past 3 Months": 90, "Past 6 Months": 180},
}
SERIOUS = "Serious Events Only"
SIZES = (0, 50_000, 250_000, 1_000_000)  # the smallest insider trade to show, in dollars
MOST = 10  # companies in the list of those where the most insiders traded
ELSEWHERE = {  # rows that the USA's page has in fuller form on another tab: (view, part). An old address opens the list, and on the fast site that tab
    "industries": ("Prices", "Industries"), "results": ("Calendar", "Company Results"), "splits": ("Calendar", "Dividends and Splits"), "dividends": ("Calendar", "Dividends and Splits"),
}
RAW = ("pulse_filings", "pulse_trades", "splits", "dividends", "calls", "actions", "stocks", "foreign_flows")


def address(key):
    """What stands in the address of the Markets page for one row."""
    return {"view": "Movers", "part": VIEW, PARAM: key}


def draw_styles(c):
    down = market_board.FALLING["dark" if c["surface"] != "#ffffff" else "light"]
    st.html(f"""<style>
    [class*="st-key-block_mp_"] {{padding: 1.1rem 1.2rem; gap: .5rem;}}
    .mp-box ul, .mp-list, .mp-flows {{list-style: none; margin: 0 !important; padding: 0 !important;}}
    .mp-box li, .mp-list li, .mp-flows li {{margin: 0 !important; padding: 0 !important; border-top: 1px solid {c['line']};}}
    .mp-box li:first-child, .mp-list li:first-child, .mp-flows li:first-child {{border-top: 0;}}
    .mp-row {{all: unset; box-sizing: border-box; width: 100%; min-height: 3.25rem; padding: .45rem 0; display: flex; align-items: center; gap: .75rem; cursor: pointer; color: {c['ink']}; font-size: var(--text); font-weight: 500;}}
    .mp-row:hover .mp-name {{text-decoration: underline;}}
    .mp-row:focus-visible {{outline: 2px solid {c['accent']}; outline-offset: 2px; border-radius: 8px;}}
    .mp-name {{flex: 1; min-width: 0; line-height: 1.35;}}
    .mp-name em:not(:empty) {{display: inline-block; font-style: normal; font-size: var(--small); font-weight: 600; color: {c['accent']};}}
    .mp-name small {{display: block; color: {c['muted']}; font-size: var(--small); font-weight: 400;}}
    .mp-icon, .mp-row::after {{font-family: "Material Symbols Rounded"; font-feature-settings: "liga"; font-weight: 400; line-height: 1; font-size: 1.35rem;}}
    .mp-icon {{color: {c['accent']}; width: 1.35rem; overflow: hidden;}}
    .mp-row::after {{content: "chevron_right"; color: {c['muted']}; width: 1.35rem;}}
    .mp-pill {{background: {c['tint']}; color: {c['accent']}; border-radius: 999px; padding: .25rem .7rem; font-size: var(--table); white-space: nowrap; font-variant-numeric: tabular-nums;}}
    .mp-day {{color: {c['muted']}; font-size: var(--small); font-weight: 600; margin: .9rem 0 .1rem;}}
    .mp-day:first-child {{margin-top: 0;}}
    .mp-list {{font-size: var(--text); line-height: 1.4;}}
    .mp-list li {{display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1.5fr) auto; gap: .1rem 1rem; align-items: center; padding: .6rem 0 !important;}}
    .mp-list a {{color: {c['ink']}; text-decoration: none;}}
    .mp-list a:is(:hover, :focus-visible) {{text-decoration: underline;}}
    .mp-who b {{font-weight: 600; margin-right: .45rem;}}
    .mp-what {{color: {c['muted']}; font-size: var(--table);}}
    .st-key-block_mp_row [data-testid="stSelectbox"] {{max-width: 24rem;}}
    .mp-end {{grid-column: 3; display: flex; gap: .9rem; align-items: center; justify-content: flex-end; font-size: var(--table); font-weight: 500; white-space: nowrap; font-variant-numeric: tabular-nums;}}
    .mp-end a {{border: 1px solid {c['edge']}; border-radius: 10px; padding: .3rem .7rem;}}
    .mp-end a:hover {{border-color: {c['accent']}; color: {c['accent']}; text-decoration: none;}}
    .mp-end .mp-up {{color: {c['up']};}} .mp-end .mp-down {{color: {down};}}
    .mp-flows li {{display: grid; grid-template-columns: 9rem minmax(0, 1fr) 8rem; gap: 1rem; align-items: center; padding: .7rem 0 !important; font-size: var(--text);}}
    .mp-flows b {{font-weight: 500; text-align: right; font-variant-numeric: tabular-nums;}}
    .mp-bar {{position: relative; height: 1.1rem; background: linear-gradient({c['edge']}, {c['edge']}) center / 1px 100% no-repeat;}}
    .mp-bar i {{position: absolute; top: 0; bottom: 0; width: var(--w); border-radius: 3px;}}
    .mp-bar .mp-up {{left: 50%; background: {c['up']};}} .mp-bar .mp-down {{right: 50%; background: {down};}}
    .mp-count {{font-size: var(--text); margin: 0;}} .mp-count b {{font-weight: 600;}}
    .mp-year {{font-size: var(--text); margin: 0;}} .mp-year b {{font-weight: 600;}}
    @media (max-width: 640px) {{
      [class*="st-key-block_mp_"] {{padding: .85rem;}}
      .st-key-block_mp_row [data-testid="stHorizontalBlock"] {{flex-direction: row; flex-wrap: wrap; gap: .6rem;}}
      .st-key-block_mp_row [data-testid="stColumn"] {{flex: 1 1 calc(50% - .3rem) !important; min-width: 0; width: auto;}} .st-key-block_mp_row [data-testid="stColumn"]:has(.st-key-mp_insiders) {{flex-basis: 100% !important;}}
      .st-key-block_mp_row [data-testid="stColumn"]:not(:has([data-testid="stElementContainer"], .stElementContainer)) {{display: none;}}
      .mp-list li {{grid-template-columns: minmax(0, 1fr) auto;}}
      .mp-who {{grid-column: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
      .mp-what {{grid-column: 1; grid-row: 2;}}
      .mp-end {{grid-column: 2; grid-row: 1 / span 2; flex-direction: column; align-items: flex-end; gap: .35rem;}}
      .mp-end a {{padding: .45rem .75rem;}}
      .mp-flows li {{grid-template-columns: 5.5rem minmax(0, 1fr) 6.7rem; gap: .6rem; font-size: var(--table);}}
    }}
    </style>""")


# ---------------------------------------------------------------- the events

@data.shared(max_entries=len(countries.COUNTRIES))
def _sizes(modified, code):
    return data.load("stocks", countries.named(code)).drop_duplicates("ticker").set_index("ticker")[["company", "marketCap"]]


@st.cache_resource(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _saved_events(modified, code):
    """{row: its events} from the saved files. Kept for every visitor and never changed."""
    country, found = countries.named(code), {}
    read = functools.partial(data.load, country=country)
    exact, money = functools.partial(countries.exact, country=country), functools.partial(countries.money, country=country)
    filed, trades, cuts, payments, calls, actions = (read(name) for name in RAW[:6])
    if len(filed):
        found |= pulse.from_filings(filed)
    if len(trades):
        found["insiders"] = pulse.insiders(trades, money)
    if len(cuts):
        found["splits"] = pulse.splits(cuts)
    if len(payments):
        found["dividends"] = pulse.dividends(payments, exact)
    if len(calls):
        found["coming-calls"] = pulse.calls(calls, market.clock)
    if len(actions):
        found |= pulse.actions(actions, exact)
    stocks = read("stocks")
    if "nextEarnings" in stocks:
        due = stocks.dropna(subset=["nextEarnings"])
        found["results"] = pulse.results(due["ticker"], due["nextEarnings"], due["nextEarningsIsEstimate"])
    sizes = _sizes((data.modified("stocks", country), data.modified("prices", country)), code)["marketCap"]
    # Only stocks with a page here. The largest companies of a day come first, but the largest trades among insiders.
    found = {key: table[table["ticker"].isin(sizes.index)] for key, table in found.items()}
    return {key: table if key == "insiders" else table.assign(size=table["ticker"].map(sizes).fillna(0.0)) for key, table in found.items()}


def joined(weekly, daily, day):
    """The large file that is renewed once a week, with the newest month from the small daily one. day is the column that says when."""
    return pd.concat([daily, weekly[weekly[day] < daily[day].min()]], ignore_index=True) if len(daily) else weekly


@st.cache_resource(show_spinner=False, max_entries=2)
def _long_events(key, modified):
    """The events of a row in SPANS as far back as they are saved. Only the USA has these rows."""
    if key == "insiders":
        table = pulse.insiders(joined(data.load("trades"), data.load("pulse_trades"), "date"), countries.money)
    else:
        table = pulse.from_filings(joined(data.load("filings"), data.load("pulse_filings"), "filed"))[key]
    sizes = _sizes((data.modified("stocks"), data.modified("prices")), countries.US.code)["marketCap"]
    table = table[table["ticker"].isin(sizes.index)]
    return table if key == "insiders" else table.assign(size=table["ticker"].map(sizes).fillna(0.0))


def long_events(key):
    return _long_events(key, tuple(data.modified(name) for name in ("stocks", *(("trades", "pulse_trades") if key == "insiders" else ("filings", "pulse_filings")))))


def events(days=pulse.MONTH):
    """{row: its events}. days is how far ahead the reports of the largest companies are listed."""
    country = country_choice.current()
    found = dict(_saved_events(tuple(data.modified(name) for name in RAW), country.code))
    snapshot = today.latest() if country is countries.US else None
    if snapshot and "results" in found:  # its dates are a day old at most and the saved ones up to a week, but it has only the core
        reports, core = today.reports_of(snapshot)
        due = market.coming_results(reports, today.now(), days)
        fresh = pulse.results(due["ticker"], due["day"].dt.tz_localize(None), due["nextEarningsIsEstimate"], due["session"])
        others = found["results"][~found["results"]["ticker"].isin(core)]
        found["results"] = pd.concat([fresh.assign(size=due["marketCap"].to_numpy()), others], ignore_index=True)
    return found


def this_day():
    """Today's date where the visitor's market is."""
    return today.now().tz_convert(country_choice.current().zone).tz_localize(None).normalize()


def pills(found):
    """{row: what stands beside it}, only for the rows that have something to show."""
    day, texts = this_day(), {}
    for key, row in pulse.ROWS.items():
        if key in ELSEWHERE and country_choice.current() is countries.US:
            continue
        if key == "industries":
            stocks = data.core_table()
            texts[key] = f"{len(signals.group_strength(stocks, 'industry'))} groups" if stocks["industry"].notna().any() else ""
        elif key == "foreign":
            flows = data.load("foreign_flows")
            texts[key] = pulse.flow_text(flows["stocks"].iloc[-1]) if len(flows) else ""
        else:
            texts[key] = pulse.count_text(found[key], day, row.when) if key in found else ""
    return {key: text for key, text in texts.items() if text}


# ---------------------------------------------------------------- the list

_rows = st.components.v2.component("offherd_pulse_rows", isolate_styles=False, js="""
export default function ({ data, parentElement, setTriggerValue }) {
    let box = parentElement.querySelector(".mp-box");
    if (!box) {
        box = document.createElement("div");
        box.className = "mp-box";
        parentElement.appendChild(box);
    }
    if (box.dataset.stamp !== data.html) {
        box.innerHTML = data.html;
        box.dataset.stamp = data.html;
    }
    box.onclick = (event) => {
        const row = event.target.closest(".mp-row");
        if (row) setTriggerValue("pick", row.dataset.key);
    };
}
""")


def _open(key):
    st.query_params[PARAM] = key
    if key == "industries":
        st.session_state["group_by"] = "Industries"


def close():
    """Takes the open row out of the address."""
    if PARAM in st.query_params:
        del st.query_params[PARAM]


def leads(found, texts):
    """{row: its most important event, in a few words}, so that the list says something before a click."""
    day, out = this_day(), {}
    names = _sizes((data.modified("stocks"), data.modified("prices")), country_choice.current().code)["company"]
    for key in texts:
        if key == "industries":
            groups = signals.group_strength(data.core_table(), "industry").sort_values("return1m")
            out[key] = f"{groups.index[-1]} leads with {groups['return1m'].iloc[-1]:+.0%} in a month" if len(groups) else ""
        elif key == "foreign":
            out[key] = f"In {pd.Timestamp(data.load('foreign_flows')['month'].iloc[-1]):%B}"
        elif event := pulse.most_important(key, found[key], day, pulse.ROWS[key].when, today.day_text):
            ticker, words = event
            out[key] = words.format(name=research.short_name(names.get(ticker, countries.short(ticker))))
    return out


def new_days(found):
    """{row: its events by day}, as "2026-12-22:14,2026-12-23:9", from which the browser counts those since the last visit."""
    day = this_day()
    return {key: ",".join(f"{when:%Y-%m-%d}:{count}" for when, count in pulse.within(table, day, pulse.PAST)["day"].value_counts().items()) for key, table in found.items() if pulse.ROWS[key].when == pulse.PAST}


def rows_html(rows, texts, said, days):
    return "<ul>" + "".join(
        f'<li><button class="mp-row" data-key="{row.key}"><span class="mp-icon" aria-hidden="true">{row.icon}</span>'
        f'<span class="mp-name">{row.title}<small>{html.escape(said.get(row.key, ""))}</small>{f'<em data-visit="pulse" data-days="{days[row.key]}"></em>' if days.get(row.key) else ""}</span><span class="mp-pill">{html.escape(texts[row.key])}</span></button></li>'
        for row in rows
    ) + "</ul>"


def draw_rows(key, inside):
    """Lines that open a row of the pulse."""
    key = f"mp_rows_{key}"

    def picked():
        choice = getattr(st.session_state.get(key), "pick", None)
        if choice in pulse.ROWS:  # it comes from the browser
            _open(choice)

    _rows(key=key, data={"html": inside}, on_pick_change=picked)


UNWARNED = ("Bankruptcy", "Cyberattack", "Change of Control")  # serious news that isn't one of the warnings of warning_odds.py


def told_by(found, warned, day):
    """The largest company's serious news of the week that isn't among the warnings, or what the row holds."""
    news = pulse.within(found["announcements"], day, pulse.PAST, pulse.WEEK) if "announcements" in found else pd.DataFrame()
    news = news[news["topic"].isin(UNWARNED) & ~news["ticker"].isin(warned)] if len(news) else news
    if news.empty:
        return "What companies told the SEC in the past week"
    top = news.loc[news["size"].idxmax()]
    return f"{research.short_name(names().get(top['ticker'], countries.short(top['ticker'])))}: {top['topic']}"


def draw_list(found, colors):
    """The past week in a few blocks, and a list of the rest."""
    texts, country = pills(found), country_choice.current()
    said, days = leads(found, texts), new_days(found)

    def draw_rest(taken, warned=frozenset()):
        """taken are the rows with a block of their own, and warned the companies whose warnings stand above already."""
        if country.filings:
            said["announcements"] = told_by(found, warned, day=this_day())
        rest = [row for row in pulse.ROWS.values() if row.key in texts and row.key not in taken]
        if rest:
            with blocks.block("mp_rest", "What Else Is New", "The largest or most telling one of each kind. Press a line to see all.", fill=True):
                draw_rows("rest", rows_html(rest, texts, said, days))

    week.draw(found, texts, _sizes((data.modified("stocks"), data.modified("prices")), country.code)["company"], this_day(), colors, draw_rows, draw_rest)
    note = f"New means the past {pulse.WEEK} days, and coming means the next {pulse.WEEK}."
    filed = data.load("pulse_filings")
    if country.filings and len(filed):
        note += f" Filings are updated after every trading day, last with those of {today.day_text(pd.Timestamp(filed['filed'].max()))}."
        note += f" Warnings are counted for companies with at least ${odds.SMALLEST / 1e6:.0f} million of assets."
    if country is countries.INDIA:
        note += " Company announcements, large trades, insider trades and what foreign investors buy belong to India's stock exchanges, which charge for showing them, so they aren't here."
    st.caption(note)
    visitor_tools.draw_script()


# ---------------------------------------------------------------- one row's events

def events_html(shown, names, button="Open"):
    """The events below a line for each day. button stands on the links to documents."""
    out = ""
    for day, table in shown.groupby("day", sort=False):
        rows = ""
        for event in table.itertuples():
            amount = f'<span class="{f"mp-{event.way}" if event.way else ""}">{html.escape(event.amount)}</span>' if event.amount else ""
            link = f'<a href="{html.escape(event.url, quote=True)}" target="_blank" rel="noopener noreferrer">{button}</a>' if event.url else ""
            what = f'<span class="mp-what">{html.escape(event.text)}</span>' if event.text else ""
            rows += (
                f'<li><a class="mp-who" href="stock?stock={quote(event.ticker)}" target="_self"><b>{html.escape(countries.short(event.ticker))}</b>{html.escape(str(names.get(event.ticker, "")))}</a>'
                f'{what}<span class="mp-end">{amount}{link}</span></li>'
            )
        out += f'<p class="mp-day">{today.day_text(day)}</p><ul class="mp-list">{rows}</ul>'
    return out


def about(table, topic):
    """The announcements about a topic, whether it is their first one or not."""
    said = table["text"].str.split("; ")
    if topic == SERIOUS:
        return table[said.map(lambda topics: not filings.SERIOUS.isdisjoint(topics))]
    return table if topic == EVERYTHING else table[said.map(lambda topics: topic in topics)]


def pick(row, table):
    """(the events that the visitor chooses, how far back) for the rows in SPANS."""
    spans = SPANS[row.key]
    if row.key == "insiders":
        kind_box, span_box, size_box = st.columns([1.2, 1.4, 1.4], vertical_alignment="bottom")
        kind = kind_box.segmented_control("Kind", ["Bought", "Sold"], default="Bought", required=True, label_visibility="collapsed", key="mp_insiders")
        span = span_box.selectbox("When", list(spans), index=1, label_visibility="collapsed", key="mp_span")
        least = size_box.selectbox("Smallest Trade", SIZES, index=1, label_visibility="collapsed", key="mp_size", format_func=lambda size: f"${size:,} or More" if size else "Any Size")
        chosen = lambda found: found[found["topic"].eq(kind) & found["size"].ge(least)]
    else:
        said = set(long_events(row.key)["text"].str.split("; ").explode())
        topic_box, span_box, _ = st.columns([1.8, 1.2, 1], vertical_alignment="bottom")
        topic = topic_box.selectbox(
            "About", [SERIOUS, EVERYTHING, *(topic for topic in filings.TOPICS if topic in said)], label_visibility="collapsed", key="mp_topic",
            format_func=lambda name: "All Kinds of News" if name == EVERYTHING else name,
        )
        span = span_box.selectbox("When", list(spans), label_visibility="collapsed", key="mp_span")
        chosen = lambda found: about(found, topic)
    return chosen(pulse.within(table if spans[span] <= pulse.MONTH else long_events(row.key), this_day(), row.when, spans[span])), span


def names():
    return _sizes((data.modified("stocks"), data.modified("prices")), country_choice.current().code)["company"]


def most_html(shown, names, moves):
    """The companies where the most insiders traded. moves is how far each stock went in three months."""
    by_stock = shown.groupby("ticker").agg(people=("text", "nunique"), value=("size", "sum"), latest=("day", "max"))
    by_stock = by_stock[by_stock["people"] > 1].sort_values(["people", "value"], ascending=False).head(MOST)
    rows = "".join(
        f'<li><a class="mp-who" href="stock?stock={quote(one.Index)}" target="_self"><b>{html.escape(countries.short(one.Index))}</b>{html.escape(str(names.get(one.Index, "")))}</a>'
        f'<span class="mp-what">{one.people} insiders, last on {one.latest:%B} {one.latest.day}{f". Stock {moves[one.Index]:+.0%} in 3 months" if pd.notna(moves.get(one.Index)) else ""}</span>'
        f'<span class="mp-end">{countries.money(one.value)}</span></li>'
        for one in by_stock.itertuples()
    )
    return f'<ul class="mp-list">{rows}</ul>' if rows else ""


def draw_events(row, shown):
    if shown.empty:
        st.caption("Nothing in the past month." if row.when == pulse.PAST else "Nothing in the coming month.")
        return
    # The number belongs to one row and choice, so another one starts short again
    place = (row.key, *(st.session_state.get(name) for name in ("mp_topic", "mp_insiders", "mp_span", "mp_size")))
    kept, count = st.session_state.get("mp_shown", (None, SHOWN))
    count = count if kept == place else SHOWN
    st.html(events_html(shown.head(count), names(), row.button))
    if len(shown) > count:
        st.button(f"Show More ({len(shown) - count:,} left)", key="mp_more", on_click=lambda: st.session_state.update(mp_shown=(place, count + SHOWN)))


def draw_chosen(row, table):
    """A row where the visitor chooses what to see and how far back."""
    with blocks.block("mp_row"):
        data.page_title(row.title, row.about)
        shown, span = pick(row, table)
        if shown.empty:
            st.caption("Nothing fits. Try a longer time or another choice.")
            return
        if row.key == "announcements":
            st.html(f'<p class="mp-count"><b>{len(shown):,}</b> {"announcement" if len(shown) == 1 else "announcements"} in the {span.lower()}</p>')
            draw_events(row, shown)
            st.caption(row.note)
            return
    done = shown["topic"].iloc[0]
    if most := most_html(shown, names(), data.scan_table()["return3m"]):
        with blocks.block("mp_most", f"Companies Where the Most Insiders {done}", f"With at least two insiders in the {span.lower()}. The amount is all their trades together."):
            st.html(most)
    with blocks.block("mp_every", "Every Purchase" if done == "Bought" else "Every Sale", f"{len(shown):,} in the {span.lower()}, the newest first."):
        draw_events(row, shown)
        st.caption(row.note)
        data.link_to("Top Investors", "See What Big Investors Own", ":material/arrow_forward:")


def draw_foreign():
    flows = data.load("foreign_flows")
    year = flows[flows["span"].eq("year")].iloc[0]
    last = pd.Timestamp(year["month"])
    st.html(pulse.flows_html(flows))
    st.html(f'<p class="mp-year">In the 12 months through {last:%B %Y}: <b>{pulse.flow_text(year["stocks"])}</b> in US stocks.</p>')
    st.caption(
        "What they bought minus what they sold, in billions of dollars. The US Treasury publishes it once a month, about six weeks after the month ends, "
        "and corrects it later, so the months don't always add up to the year."
    )


def draw_pulse(colors, draw_industries=lambda colors: None):
    """The view. draw_industries(colors) draws the page behind the row for industries, which the USA's page has on Prices."""
    draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    found, asked = events(), st.query_params.get(PARAM)
    row = pulse.ROWS.get(asked)
    if row is None or row.key not in pills(found):
        draw_list(found, colors)
        return
    st.button(VIEW, icon=":material/arrow_back:", type="tertiary", key="mp_back", on_click=close)
    if row.key == "industries":
        draw_industries(colors)
        return
    if row.key in SPANS:
        draw_chosen(row, found[row.key])
        return
    with blocks.block("mp_row"):
        data.page_title(row.title, row.about)
        if row.key == "foreign":
            draw_foreign()
            return
        draw_events(row, pulse.within(found[row.key], this_day(), row.when))
        if row.note:
            st.caption(row.note)
