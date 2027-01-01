"""Research, the first tab of the Markets page, for both countries: what the index hides, signals that disagree, and more.

The numbers come from research_engine.py. Choosing a period, a sector or a signal changes only what is shown, with styles
and no Python, so it is instant on both sites. Each choice is a radio button inside its label, and page.js keeps the picked
ones when new prices redraw the page.
"""

import html
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import chart_tool
import company_news
import countries
import country_choice
import filings_engine as filings
import forensic_view
import home_today
import live_marks as live
import look
import market_board
import market_pulse as pulse
import market_today as market
import option_activity_view
import research_day
import research_engine as engine
import small_candles
import smart_money_view
import today_view as today
import tool_data as data
import visitor_tools

VIEW, ICON = "Research", "layers"
AMBER = {"light": "#eba91b", "dark": "#b98518"}  # warnings. Red would call each of them a problem
YELLOW = {"light": "#ffd976", "dark": "#3a3015"}  # behind the warning map
ON_YELLOW = {"light": "#3a3114", "dark": "#e6dcc0"}
PAIRS = {pair["light"]: pair["dark"] for pair in (AMBER, YELLOW, ON_YELLOW)}
FEW = 3  # companies named beside a signal
MOST_GROWTH = 3  # sales that more than quadrupled follow from a merger or a mistake in the data
LEAST_OPTIONS = 1e6  # dollars of unusual option trades in five days, from which the list of big movers says so
SHORTED = .15  # share of a company's stock that is sold short, from which the list of big movers says so

# How a country's page speaks: its index, what is counted, and the fund that holds the same amount of each stock
INDEXES = {
    "us": {"name": "S&P 500", "symbol": "^GSPC", "equal": "RSP", "stock": "of its stocks", "line": "The Real S&P 500", "other": "Every Company Counted Equally", "stocks": "S&P 500 stocks", "all": "its stocks", "count": lambda number: ordinal(number)},
    "in": {"name": "Nifty 50", "symbol": "^NSEI", "equal": None, "stock": "Indian stocks", "line": "Nifty 50", "other": "The Middle Stock", "stocks": "Indian stocks", "all": "Indian stocks", "count": lambda number: ordinal(number)},
}
SPAN = {"Day": "on {day}", "Week": "in a week", "Month": "in a month", "3 Months": "in three months"}
SIGNALS = {  # each with its heading, the line under it, and what a phone says above its list
    "price": ("Price", "middle stock, 3 months", "What the middle stock did in three months"),
    "raised": ("Profit Forecasts", "raised in 90 days", "Companies whose profit forecast went up in the past 90 days"),
    "invested": ("Top Investors", "{quarter}", "What the investors we follow bought, less what they sold, {quarter}"),
    "insiders": ("Company Insiders", "past 30 days", "Companies where insiders bought, and where they sold, in the past 30 days"),
    "sales": ("Sales", "latest quarter, in a year", "How sales of the middle company grew in a year"),
    "above": ("Rising Stocks", "above 200-day average", "Stocks above their average price of 200 days"),
    "warn": ("Warnings", "companies with any", "Checked companies with at least one warning in their reports"),
    "options": ("Unusual Options", "past 5 days", "Money in unusual option trades over the past 5 finished days. It can bet either way"),
}
SHORT = {"Information Technology": "Technology"}


# ---------------------------------------------------------------- words

def percent(value, digits=0):
    text = f"{abs(value) * 100:.{digits}f}%"
    return text if not float(text[:-1]) else f"{'−' if value < 0 else '+'}{text}"


def size(value):
    """4% for a large move and 0.7% for a small one, without a sign."""
    return f"{abs(value):.0%}" if abs(value) >= .0095 else f"{abs(value):.1%}"


def ordinal(number):
    """third, or 11th."""
    small = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
    return small[number - 1] if number <= len(small) else f"{number}{'th' if 10 < number % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')}"


def day_name(day):
    return f"{day:%B} {day.day}"


def tenths(share):
    """7 in 10, or most and few where that would say all or none."""
    count = round(share * 10)
    return "Nearly all" if count >= 10 else "Almost none" if count <= 0 else f"{count} in 10"


def surface_title(found, span, words):
    move, share, name = found["index"], found["up"] / found["total"], words["name"]
    first = f"The {name} barely moved {span}." if abs(move) < .001 else f"The {name} {'rose' if move > 0 else 'fell'} {size(move)} {span}."
    most = lambda part, verb: f"Most {words['stock']} {verb}." if part < .65 else f"{tenths(part)} {words['stock']} {verb}."
    if abs(share - .5) < .03:
        return f"{first} About half {'of its stocks' if words['stock'].startswith('of') else 'of ' + words['stock']} rose."
    return f"{first} {most(share, 'rose') if share > .5 else most(1 - share, 'fell')}"


def money(value, country, sign=False):
    text = countries.money(abs(value), country, 1 if abs(value) >= 1e9 or country is countries.INDIA else 0)
    return f"{'−' if value < 0 else '+'}{text}" if sign else text


def signal_text(key, row, country):
    """What a cell of the table says."""
    if key == "insiders":
        return f"{row['buying']:.0f} bought, {row['selling']:.0f} sold"
    value = row.get(key)
    if pd.isna(value):
        return "Not checked" if key == "warn" else "Too few"
    if key in ("price", "sales"):
        return percent(value, 1 if key == "price" else 0)
    if key == "invested":
        return money(value, country, sign=True)
    return money(value, country) if key == "options" else f"{value:.0%}"


def signal_words(key, row, country, quarter):
    """The same in a shared picture, where no heading explains it."""
    text = signal_text(key, row, country)
    after = {
        "price": " for the middle stock in 3 months", "raised": " were raised in 90 days", "invested": f" from {quarter}", "insiders": " in 30 days", "sales": " for the middle company in a year",
        "above": " are above their 200-day average", "warn": " of checked companies have one",
    }
    return f"{text}{after.get(key, '')}"


def sentence(key, good, row, country):
    """What a sector's title says about one of its signals."""
    if key == "price":
        return f"Its middle stock {'rose' if row['price'] >= 0 else 'fell'} {size(row['price'])}."
    if key == "raised":
        return f"{row['raised']:.0%} of profit forecasts went up." if good else f"Only {row['raised']:.0%} of profit forecasts went up."
    if key == "invested":
        return f"Top investors {'bought' if row['invested'] >= 0 else 'sold'} {money(row['invested'], country)}."
    if key == "insiders":
        return f"Insiders bought at {row['buying']:.0f} companies."
    if key == "sales":
        return f"Sales are {'up' if row['sales'] >= 0 else 'down'} {size(row['sales'])}."
    if key == "above":
        return f"{'' if good else 'Only '}{row['above']:.0%} of its stocks are rising."
    return f"{row['warn']:.0%} of its companies have a warning."


def sector_title(name, row, score, country):
    best, worst = engine.disagreement(score)
    return " ".join(sentence(key, good, row, country) for key, good in dict(((best, True), (worst, False))).items())


def short_name(name):
    """Deere for Deere & Company."""
    return company_news.trimmed(str(name)).removesuffix(" &")


def link(ticker, name):
    return f'<a href="stock?stock={quote(ticker)}" target="_self">{html.escape(short_name(name))}</a>'


def joined(parts):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"


# ---------------------------------------------------------------- the data

def option_sessions():
    return (option_activity_view._live().current() or {}).get("sessions", [])


def index_closes(symbol, fund, day):
    """The index itself, so that its moves are the same as on every other tab. India's can come without the last day, which the newest
    snapshot then has. Without that, a fund that follows it stands in."""
    closes = data.load_bars(symbol)["close"] if len(data.load_bars(symbol)) else pd.Series(dtype=float)
    if len(closes) and closes.index[-1] < day:
        snapshot = today.latest()
        now = ((snapshot or {}).get("board") or {}).get(symbol)
        if now and market.session_date(snapshot) == day.date() and not market.is_open(snapshot, today.now()):
            closes = pd.concat([closes, pd.Series({day: now["price"]})])
    return closes if len(closes) and closes.index[-1] >= day else fund


def _told(day, moves, past, index_past, table, words, day_, is_open):
    names = lambda ticker: short_name(table["company"].get(ticker, ticker))
    return research_day.facts(day, moves, past, index_past, words, "today" if is_open else f"on {day_:%A}", is_open, names, lambda past_day: day_name(past_day) + ("" if past_day.year == day_.year else f", {past_day.year}"))


def _days_before(found, closes, index, equal, table, words, country):
    """The changes of every stock on each day of a year, and what the last days told: found["said"] has (kind, sentence) of each, the newest last."""
    if "Day" not in found["surfaces"]:
        return {}
    changes, index = closes.ffill(limit=engine.GAP).pct_change(fill_method=None).iloc[1:], index.reindex(closes.index).ffill(limit=engine.GAP).pct_change(fill_method=None).iloc[1:]
    others = equal.reindex(closes.index).ffill(limit=engine.GAP).pct_change(fill_method=None).iloc[1:] if equal is not None else changes.median(axis=1)
    said, sizes, days = [], table["marketCap"], {}
    for at in range(-min(research_day.KEPT, len(changes) - 1), 0):
        day, moves = changes.index[at], changes.iloc[at].dropna()
        known = pd.notna(index.iloc[at]) and pd.notna(others.iloc[at])
        one = research_day.one_day(moves, index.iloc[at], others.iloc[at], changes.index[at - 1], day, sizes, country is countries.US) if known else None
        if one:
            said.append(research_day.choose(_told(one, moves, changes.iloc[:at], index.iloc[:at], table, words, day, False), [kind for kind, _ in said]))
            days = one
    if days.get("until") == found["day"]:
        found["surfaces"]["Day"] = days
    return {"changes": changes, "index_changes": index, "said": said}


def day_now(found, table_now, snapshot, country, table, words):
    """(the newest day, its headline, whether it still goes on). It is the one of the newest prices, before its closes are in the files."""
    last = found["surfaces"].get("Day")
    closed = last, found["said"][-1][1] if found.get("said") else "", False
    if last is None or not snapshot or table_now is None or "changes" not in found:
        return closed
    session, is_open, board = pd.Timestamp(market.session_date(snapshot)), market.is_open(snapshot, today.now()), snapshot.get("board") or {}
    moves = table_now["change"].reindex(found["changes"].columns).dropna()
    index = (board.get(words["symbol"]) or {}).get("change")
    other = (board.get(words["equal"]) or {}).get("change") if words["equal"] else moves.median() if len(moves) else None
    # A session that ended without its closing prices says nothing, and so do the first trades of a morning
    if session <= found["day"] or not (is_open or snapshot["state"] != "REGULAR") or len(moves) < .8 * len(found["changes"].columns):
        return closed
    day = research_day.one_day(moves, index, other, found["day"], session, table["marketCap"], country is countries.US)
    if not day:
        return closed
    return day, research_day.choose(_told(day, moves, found["changes"], found["index_changes"], table, words, session, is_open), [kind for kind, _ in found["said"]])[1], is_open


@data.shared(max_entries=2 * len(countries.COUNTRIES))
def _measured(modified, day, code, options_day, bars, closed):
    """Everything that only changes once a day, as a table of one row, because shared() copies tables."""
    country = countries.named(code)
    words, table, core = INDEXES[code], data.scan_table(), data.core_table()
    funds, prices = data.load("funds"), data.load("prices")
    found = {"day": prices.index[-1] if len(prices) else None}

    universe = data.load("universe")
    names = universe.loc[universe["source"].fillna("").str.contains(words["name"], regex=False), "ticker"] if country is countries.US else core.index
    closes = prices[[name for name in names if name in prices]]
    index = index_closes(words["symbol"], funds.get(country.benchmark, pd.Series(dtype=float)), found["day"]) if len(prices) else pd.Series(dtype=float)
    equal = funds.get(words["equal"]) if words["equal"] else None
    found["surfaces"] = {}
    for name, days in engine.periods(closes.index).items() if len(closes) else ():
        if part := engine.surface(closes, index, days, equal):
            moves, sizes = engine.returns(closes, days), table["marketCap"]
            part["points"] = engine.contributions(moves, sizes, part["index"]).head(5) if country is countries.US else None
            part["sizes"] = engine.by_size(moves, sizes)
            found["surfaces"][name] = part

    found |= _days_before(found, closes, index, equal, table, words, country)

    summary, flags = forensic_view.load_flags()
    moves = trades = options = None
    if country is countries.US:
        moves = engine.investor_moves(smart_money_view.load()[1], table)
        both = pd.concat([part for part in (data.load("pulse_trades"), data.load("trades")) if len(part)] or [data.load("trades")])
        trades = engine.insider_companies(both, table, day)
        options = engine.option_money(option_sessions(), table)
    found |= {"rows": engine.sectors(table, core, summary, flags, moves, trades, options), "moves": moves, "trades": trades, "options": options}
    found["warnings"] = engine.warning_map(table, summary, flags, day) if summary is not None else None
    found["warned"] = engine.warned(summary, flags)[0] if summary is not None else None
    found["weeks"] = engine.weeks_like_this(data.load_bars(words["symbol"])["close"]) if bars else None
    return pd.DataFrame({"found": [found]})


def measured():
    country = country_choice.current()
    sessions = option_sessions() if country is countries.US else []
    bars = len(data.load_bars(INDEXES[country.code]["symbol"]))
    snapshot = today.latest()
    closed = str(market.session_date(snapshot)) if snapshot and not market.is_open(snapshot, today.now()) else ""  # its prices can be the last ones of the index
    return _measured(tuple(data.modified(name) for name in data.SOURCES), data._today(), country.code, max((session["day"] for session in sessions), default=""), bars, closed)["found"].iloc[0]


# ---------------------------------------------------------------- pieces

def radio(group, value, chosen, label, extra=""):
    return f'<label{extra}><input type="radio" name="rs-{group}" value="{html.escape(value, quote=True)}"{" checked" if chosen else ""}>{label}</label>'


def shows(place, group, values, how="grid"):
    """The styles that show the part of the picked choice and hide the others."""
    return "".join(f'.rs-{place}:has([name="rs-{group}"][value="{value}"]:checked) .rs-{group}-{number} {{display: {how};}}' for number, value in enumerate(values))


def lines_image(found, colors, words):
    """The index as candles, one a day, and the other line over them. It stretches to its place, and its strokes keep their width."""
    both = [*found["line"], *found["other_line"], 0]
    low, high, wide = min(both), max(both), 600
    y = lambda value: small_candles.place(value, low, high, edge=16)
    step = wide / max(len(found["other_line"]) - 1, 1)
    stroke = 'fill="none" vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"'
    other = "L".join(f"{n * step:.1f} {y(value):.1f}" for n, value in enumerate(found["other_line"]))
    drawn = small_candles.stretched(
        found["line"], chart_tool.UP[False], chart_tool.DOWN[False], wide, edge=16, most=64, low=low, high=high,
        below=f'<path d="M0 {y(0):.1f}H{wide}" stroke="{look.LIGHT["herd"]}" stroke-dasharray="3 4" {stroke}/>',
        above=f'<path d="M{other}" stroke="{look.LIGHT["ink"]}" stroke-width="2" {stroke}/>',
    )
    alt = f"{words['line']} {percent(found['index'], 1)}, {words['other'].lower()} {percent(found['other'], 1)} since {day_name(found['since'])}"
    return look.svg_image(drawn, alt, 'class="rs-lines"')


def squares_image(up, total, wide=42):
    """One square for each stock, the ones that rose first."""
    tall = -(-total // wide)

    def area(count):  # full rows and what is left of the last one
        full, rest = divmod(count, wide)
        return f"M0 0H{wide * 10}V{full * 10}H{rest * 10}V{full * 10 + (10 if rest else 0)}H0Z"
    drawn = (
        '<defs><pattern id="a" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="8" height="8" rx="1.6" fill="' + market_board.FALLING["light"] + '"/></pattern>'
        '<pattern id="b" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="' + look.LIGHT["hero"] + '"/><rect width="8" height="8" rx="1.6" fill="' + look.LIGHT["mark"] + '"/></pattern></defs>'
        f'<path d="{area(total)}" fill="url(#a)"/><path d="{area(up)}" fill="url(#b)"/>'
    )
    size_ = f'width="{wide * 10 - 2}" height="{tall * 10 - 2}"'  # without the gap after the last square, where Safari draws a line of the next one
    return look.svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" {size_} viewBox="0 0 {wide * 10 - 2} {tall * 10 - 2}">{drawn}</svg>', f"{up} of {total} stocks rose", f'class="rs-squares" {size_}')


def bars(rows, down=False):
    """rows are (label in HTML, length from 0 to 1, text)."""
    return f'<div class="rs-bars{" rs-down" if down else ""}">' + "".join(f'<span>{label}</span><i style="--w: {length:.3f}"></i><b>{text}</b>' for label, length, text in rows) + "</div>"


def groups_html(found):
    """How many stocks moved how far on a day. A line of one day would have only two ends."""
    most = max(count for *_, count in found["groups"]) or 1
    edge = lambda value: f"{'−' if value < 0 else '+'}{abs(value):.0%}"
    columns = "".join(f'<li class="{"rs-g" if low >= 0 else "rs-r"}"><b>{count:,}</b><i style="--h: {count / most:.3f}"></i></li>' for low, _, count in found["groups"])
    return f'<ul class="rs-moved" aria-label="Stocks by their move">{columns}</ul><p class="rs-moved-axis"><span>{edge(research_day.STEPS[0])} or worse</span><span>0%</span><span>{edge(research_day.STEPS[-1])} or better</span></p>'


def counted_over(found):
    """The day or days of a count, so that it isn't taken for that of another page."""
    return f"on {day_name(found['until'])}" if found["days"] == 1 else f"from {day_name(found['since'])} to {day_name(found['until'])}"


def beside_html(found, table, country, words, is_open=False):
    """The right half of the panel: which stocks rose, and what moved the index."""
    if country is not countries.US:
        rows = [(f"{name}<small>Middle stock {percent(middle, 1)}</small>", share, f"{share:.0%}") for name, _, share, middle in found["sizes"]]
        shares = [share for _, _, share, _ in found["sizes"]]
        falling = all(one > other for one, other in zip(shares, shares[1:]))
        title = "The Smaller the Company, the Fewer Rose" if falling else "How Many Rose, by Company Size"
        return f'<h2>{title}</h2><div class="rs-wide">{bars(rows)}</div><p>Share of {found["total"]:,} Indian stocks that rose {counted_over(found)}.</p>'
    text = f'<h2>{found["up"]} of {found["total"]} Stocks {"Are Up" if is_open else "Rose"}</h2>{squares_image(found["up"], found["total"])}<p>The stocks of the S&amp;P 500, {counted_over(found)}.</p>'
    points = found["points"]
    if points is None or points.empty:
        return text
    name = lambda ticker: short_name(table["company"].get(ticker, ticker))
    # A day's share can be a few hundredths of a point
    digits, most, first = 1 if abs(points.iloc[0]) >= .5 else 2, points.abs().max(), points.iloc[0]
    rows = [(link(ticker, name(ticker)), abs(value) / most, f"{'−' if value < 0 else '+'}{abs(value):.{digits}f}") for ticker, value in points.items()]
    verb = "Added" if first > 0 else "Took Off"
    title = f"{html.escape(name(points.index[0]))} Alone {verb} {abs(first):.{digits}f} Points"
    note = f"Points of the index's {size(found['index']) if abs(found['index']) < .0095 else f'{abs(found['index']):.1%}'} {'rise' if first > 0 else 'fall'}. We estimate them from what each company is worth."
    return f'{text}<h2>{title}</h2>{bars(rows, first < 0)}<p>{note}</p>'


MARKETS = "markets"


def share(kind, label, title, drawing, text="", place="", view="", part=""):
    """A card's Share button. view is the tab that the picture's address opens if it isn't the first, and part one of its parts other than the first."""
    page = f"{MARKETS}?{'&'.join(f'{name}={value}' for name, value in (('view', view), ('part', part)) if value)}".replace(" ", "+").rstrip("?")
    return visitor_tools.button(place, kind=kind, label=label, title=html.unescape(title), text=text, drawing=drawing, page=visitor_tools.public(page))


def first_period(surfaces):
    """The one that the page opens with: where the stocks went most against their index, or the longest one, if none stands out."""
    return max(reversed(surfaces), key=lambda name: engine.surprise(surfaces[name]))


def surface_html(found, table, country, headline="", is_open=False, at=""):
    """headline is what the newest day tells, which the panel then opens with."""
    words, surfaces = INDEXES[country.code], found["surfaces"]
    start = "Day" if headline and "Day" in surfaces else first_period(surfaces)
    parts, sides, shared = "", "", ""
    for number, (name, part) in enumerate(surfaces.items()):
        span = SPAN[name].format(day=day_name(part["until"]))
        is_day, live_day = bool(name == "Day" and headline and part.get("groups")), name == "Day" and is_open
        title = headline if is_day else surface_title(part, span, words)
        parts += f'<h1 class="rs-period-{number}">{html.escape(title)}</h1>'
        shared += share("investor", "Under the Surface", title, {
            "type": "pair", "names": ("Up", "Down or Flat"), "texts": (f"{part['up']:,}", f"{part['total'] - part['up']:,}"), "sizes": (part["up"], part["total"] - part["up"]), "colors": (look.LIGHT["up"], market_board.FALLING["light"]),
        } if is_day else {
            "type": "lines", "lines": [[round(value, 4) for value in part[line]] for line in ("line", "other_line")], "names": [words["line"], words["other"]], "ends": [percent(part[key], 1) for key in ("index", "other")],
        }, f"{part['up']:,} of {part['total']:,} stocks {'are up' if live_day else 'rose'}, from {day_name(part['since'])} to {day_name(part['until'])}.", f"rs-period-{number}")
        sides += f'<div class="rs-side rs-period-{number}">{beside_html(part, table, country, words, live_day)}</div>'
    keys = lambda part: (
        f'<span class="rs-equal">{words["other"]} <b>{percent(part["other"], 1)}</b></span><span class="rs-real">{words["line"]} <b>{percent(part["index"], 1)}</b></span>')
    charts = "".join(f'<div class="rs-chart rs-period-{number}">{groups_html(part) if part.get("groups") else lines_image(part, None, words)}<p class="rs-keys">{keys(part)}</p></div>' for number, part in enumerate(surfaces.values()))
    picks = "".join(radio("period", name, name == start, name) for name in surfaces)
    until = day_name(next(iter(surfaces.values()))["until"])
    return (
        f'<style>{shows("surface", "period", surfaces)}</style><section class="rs-surface" id="surface"><div class="rs-main"><p class="rs-over">Under the Surface, {at or until}</p>{shared}{parts}'
        f'<div class="rs-picks" role="radiogroup" aria-label="Period">{picks}</div>{charts}</div>{sides}</section>'
    )


# ---------------------------------------------------------------- sectors

# ---------------------------------------------------------------- before the open

EARLY = {"us": 4, "in": 6}  # the hour from which a trading day's morning begins
LARGE = {"us": 1e9, "in": 5000 * countries.CRORE}  # companies whose results are worth a line


def is_morning(snapshot, country):
    now = countries.local(today.now(), country)
    return bool(snapshot) and home_today.trades_on(now.date(), country) and EARLY[country.code] <= now.hour and now.time() < country.opens and not market.is_open(snapshot, today.now())


def morning_html(snapshot, found, table, country):
    """What is new since the last close and what comes today, or nothing at any other time."""
    if not is_morning(snapshot, country) or found["day"] is None:
        return ""
    import pulse_view  # it uses this file too

    now, events = countries.local(today.now(), country), pulse_view.events()
    day, last = now.tz_localize(None).normalize(), max(found["day"], pd.Timestamp(market.session_date(snapshot)))
    on = lambda key, when: events[key][when(events[key]["day"])] if len(events.get(key, ())) else pd.DataFrame({name: pd.Series(dtype="datetime64[ns]" if name == "day" else object) for name in pulse.COLUMNS})
    linked = lambda tickers: joined(link(ticker, table["company"].get(ticker, ticker)) for ticker in tickers)
    more = lambda count: f" and {count} more" if count > 0 else ""
    dated = lambda when: f" <small>{when:%b} {when.day}</small>"  # filings come without a time of day
    rows = []
    if early := home_today.early_of(snapshot, today.now()):
        first = early["futures"][0]
        rows.append(("Futures", f"{html.escape(first['name'])} futures are {'little changed' if abs(first['change']) < .0005 else ('up ' if first['change'] > 0 else 'down ') + f'{abs(first['change']):.1%}'}."))
    reports = [(event["name"], market.clock(countries.local(event["time"], country))) for event in (market.coming_events(snapshot, today.now()) if snapshot.get("events") else []) if countries.local(event["time"], country).date() == day.date()]
    if reports:
        rows.append(("Economic Reports", f"{joined(f'{html.escape(name)} at {time}' for name, time in reports[:3])}{more(len(reports) - 3)}."))
    due = on("results", lambda days: days.eq(day)).sort_values("size", ascending=False)
    due = due[due["size"].ge(LARGE[country.code]) & (due["text"].ne("Expected") | (country is not countries.US))].drop_duplicates("ticker")
    if len(due):
        rows.append(("Results Today" if country is countries.US else "Expected to Report Today", f"{linked(due['ticker'].head(3))}{more(len(due) - 3)}."))
    fresh = lambda days: days.ge(last)
    for key, label in (("announcements", "New Filing"), ("mergers", "Takeovers"), ("stakes", "Large Stake"), ("insiders", "Insider Buying"), ("bonus", "Splits and Bonus Shares"), ("paid-dividends", "Dividends")):
        if told := pulse.most_important(key, on(key, fresh), day, pulse.PAST, today.day_text):
            ticker, words = told
            days = events[key].loc[events[key]["ticker"].eq(ticker) & events[key]["day"].ge(last), "day"]
            rows.append((label, f"{html.escape(words).replace('{name}', link(ticker, table['company'].get(ticker, ticker)))}.{dated(days.max())}"))
    _, flags = forensic_view.load_flags()
    if flags is not None and "since" in flags:
        new = flags[pd.to_datetime(flags["since"], errors="coerce").ge(last) & flags["flag"].ne(engine.NOT_A_WARNING) & flags["ticker"].isin(table.index)]
        warned = table["marketCap"].reindex(new["ticker"].unique()).sort_values(ascending=False).index
        if len(warned):
            rows.append(("New Warning Signs", f"{linked(warned[:3])}{more(len(warned) - 3)}.{dated(pd.to_datetime(new['since']).max())}"))
    if len(rows) < 2:
        return ""
    names = [short_name(table["company"].get(ticker, ticker)) for ticker in due["ticker"]]
    title, said = research_day.morning({label: html.unescape(re.sub("<small>.*?</small>|<[^>]+>", "", text)).strip() for label, text in rows}, reports, names)
    if not title:
        return ""
    items = "".join(f"<li><b>{label}</b><p>{text}</p></li>" for label, text in rows if label != said)
    title = next((text for label, text in rows if label == said and label in research_day.TELLING), html.escape(title))  # the same words with a link
    return f'<section class="rs-morning"><p class="rs-over">{countries.stamp(today.now(), country)}</p><h1>{title}</h1><ul>{items}</ul></section>'


def tint(key, value, score):
    """The class and the strength of a cell's color. Missing numbers, insiders who only sell and option money get none."""
    if key == "options" or pd.isna(value) or pd.isna(score) or key == "insiders" and score == 0:
        return ""
    kind = "a" if key == "warn" else "g" if score >= 0 else "r"
    return f' class="rs-{kind}" style="--v: {abs(score):.2f}"'


def named(rows, table, text, joiner=joined):
    return joiner(f"{link(ticker, table['company'].get(ticker, ticker))} {text(value)}" for ticker, value in rows.items())


def details(key, sector, row, found, table, core, country):
    """One or two lines about the companies behind a signal, as HTML."""
    here = table[table["sector"].eq(sector)].sort_values("marketCap", ascending=False)
    commas = ", ".join
    if key == "price":
        return named(here.loc[here.index.isin(core.index), "return3m"].dropna().head(FEW), table, percent, commas)
    if key == "raised":
        return named(here.loc[here["forecastAnalysts"].ge(engine.ANALYSTS), "forecastChange"].dropna().head(FEW), table, percent, commas)
    if key == "sales":
        return named(here.loc[here["quarterSalesGrowth"].lt(MOST_GROWTH), "quarterSalesGrowth"].head(FEW), table, percent, commas)
    if key == "above":
        return f"{row['above'] * row['stocks']:.0f} of {row['stocks']:.0f} stocks are above their average price of 200 days"
    if key == "invested":
        moves = found["moves"]
        net = moves[moves["sector"].eq(sector)].groupby("ticker")["net"].sum()
        sold = row["invested"] < 0
        net = (net[net < 0].sort_values() if sold else net[net > 0].sort_values(ascending=False)).head(2).abs()
        return f"{'Mostly sold' if sold else 'Mostly bought'}: {named(net, table, lambda value: money(value, country), commas)}" if len(net) else ""
    if key == "insiders":
        trades = found["trades"]
        bought = trades[trades["sector"].eq(sector) & trades["kind"].eq("Buy")].sort_values("value", ascending=False).head(1)
        return "".join(f"Largest purchase: {money(trade.value, country)} of {link(trade.ticker, table['company'].get(trade.ticker, trade.ticker))} shares on {day_name(pd.Timestamp(trade.date))}" for trade in bought.itertuples())
    if key == "options":
        most = found["options"][found["options"].index.isin(here.index)].head(2)
        return f"Most in {named(most, table, lambda value: money(value, country))}" if len(most) else ""
    flagged = [ticker for ticker in here.index if found["warned"].get(ticker, False)][:FEW]
    among = f", among them {joined(link(ticker, table['company'][ticker]) for ticker in flagged)}" if flagged else ""
    return f"{row['warned']:.0f} of {row['checked']:.0f} checked companies{among}"


def quarter_name(moves):
    end = pd.Timestamp(moves["quarter"].max())
    return f"{end - pd.DateOffset(months=2):%B} to {end:%B}"


def signal_keys(rows, country):
    keys = ["price", "raised", *(["invested", "insiders", "warn", "options"] if country is countries.US else ["sales", "above", "warn"])]
    return [key for key in keys if ("buying" if key == "insiders" else key) in rows]


def sectors_html(found, table, core, country):
    rows, score = found["rows"], engine.scores(found["rows"])
    keys = signal_keys(rows, country)
    score = score.reindex(columns=[key for key in keys if key in score])
    start = engine.most_divided(score)
    rows = rows.sort_values("raised", ascending=False)
    quarter = quarter_name(found["moves"]) if "invested" in keys else ""
    short = lambda name: html.escape(SHORT.get(name, name))
    spelled = {3: "Three", 4: "Four", 5: "Five", 6: "Six"}[len(keys)]

    head = "".join(f'<th scope="col">{SIGNALS[key][0]}<small>{SIGNALS[key][1].format(quarter=quarter)}</small></th>' for key in keys)
    body, panels, lists = "", "", ""
    for number, (name, row) in enumerate(rows.iterrows()):
        value = lambda key: row["buying"] if key == "insiders" else row[key]
        cells = "".join(f"<td><i{tint(key, value(key), score.at[name, key] if key in score else None)}>{signal_text(key, row, country)}</i></td>" for key in keys)
        body += f'<tr><th scope="row">{radio("sector", name, name == start, short(name), f""" id="rs-at-{number}" """)}</th>{cells}</tr>'
        items = ""
        for key in sorted(keys, key=lambda key: -abs(score.at[name, key]) if key in score and pd.notna(score.at[name, key]) else 1):
            if pd.isna(value(key)):
                continue
            items += f'<li{tint(key, value(key), score.at[name, key] if key in score else None)}><b>{SIGNALS[key][0]}</b><strong>{signal_text(key, row, country)}</strong><p>{details(key, name, row, found, table, core, country)}</p></li>'
        title = sector_title(name, row, score.loc[name], country)
        said = [(SIGNALS[key][0], signal_words(key, row, country, quarter)) for key in sorted(score.columns, key=lambda key: -abs(score.at[name, key]) if pd.notna(score.at[name, key]) else 0)][:4]
        shared = share("investor", f"{SHORT.get(name, name)} Stocks", title, {"type": "list", "rows": said})
        panels += f'<aside class="rs-panel rs-sector-{number}">{shared}<p class="rs-over">{short(name)}</p><h2>{title}</h2><ul>{items}</ul></aside>'
    for number, key in enumerate(keys):
        ranked = rows.assign(rank=score[key] if key in score and key not in ("warn", "invested") else rows["buying"] if key == "insiders" else rows[key], place=range(len(rows)))
        if key == "insiders":
            ranked["rank"] = rows["buying"] / rows["selling"].clip(lower=1)
        ranked = ranked.sort_values("rank", ascending=False, na_position="last")
        measure = {"price": rows["price"], "raised": rows["raised"] - .5, "sales": rows["sales"], "above": rows["above"] - .5, "invested": rows.get("invested")}.get(key)
        lines = ""
        for name, row in ranked.iterrows():
            place = int(row["place"])  # iterrows makes every number a decimal one
            text = signal_text(key, row, country)
            if measure is not None:  # to the left of the middle for a bad sign
                length, side = (0 if pd.isna(measure[name]) else abs(measure[name]) / (measure.abs().max() or 1) / 2), "rs-g" if measure[name] >= 0 else "rs-r"
                bar = f'<i class="rs-both"><u class="{side}" style="--w: {length:.3f}"></u></i>'
            elif key == "insiders":
                bar = ""
            else:
                length = 0 if pd.isna(row[key]) else row[key] / (rows[key].max() or 1)
                bar = f'<i class="rs-one"><u class="rs-{"a" if key == "warn" else "n"}" style="--w: {length:.3f}"></u></i>'
            lines += f'<label for="rs-in-{place}" class="rs-line-{place}{"" if bar else " rs-plain"}"><span>{short(name)}</span>{bar}<b>{text}</b></label>'
        lists += f'<div class="rs-list rs-signal-{number}"><p>{SIGNALS[key][2].format(quarter=quarter)}</p>{lines}</div>'
    chips = "".join(radio("signal", key, key == "raised", SIGNALS[key][0]) for key in keys)
    # A label of a list needs the radio button's name to press it
    for number in range(len(rows)):
        body = body.replace(f' id="rs-at-{number}" ><input ', f'><input id="rs-in-{number}" ')
    marks = "".join(f'.rs-sectors:has([name="rs-sector"][value="{name}"]:checked) .rs-line-{number} {{background: var(--rs-soft); font-weight: 600;}}' for number, name in enumerate(rows.index))
    notes = {
        "us": "Insiders are counted by company. They sell for many reasons, so only buying is colored. Unusual option trades can bet either way. Investors report up to 45 days after the end of a quarter. Warnings leave out companies that only sold new shares.",
        "in": "Prices are updated every trading day, and forecasts, sales and warnings every week. Banks and insurers aren't checked for warnings.",
    }
    return (
        f'<style>{shows("sectors", "sector", rows.index, "block")}@media (max-width: 760px) {{{shows("sectors", "signal", keys, "block")}}}{marks}</style><section class="rs-sectors" id="sectors"><div class="rs-table">'
        f'<h2>{spelled} Signals for Every Sector</h2><p class="rs-lead">Look for rows where the colors disagree, and pick a sector to see the companies behind it.</p>'
        f'<div class="rs-chips" role="radiogroup" aria-label="Signal">{chips}</div>{lists}'
        f'<table><thead><tr><th scope="col">Sector</th>{head}</tr></thead><tbody>{body}</tbody></table><p class="rs-note">{notes[country.code]}</p></div>{panels}</section>'
    )


# ---------------------------------------------------------------- the cards

def warnings_html(found, table, country):
    warnings = found["warnings"]
    if not warnings:
        return ""
    groups, usual = warnings["groups"], warnings["usual"]
    first, part_ = groups.index[0], groups["share"].iloc[0]
    rows = "".join(f'<li><span>{html.escape(name)}</span><b>{part:.0%}</b><i style="--w: {part:.3f}; --m: {usual:.3f}"><u></u></i></li>' for name, part in groups["share"].items())
    recent = warnings["recent"]
    if recent:
        new = f"New in the past 30 days at {len(recent)} {'company' if len(recent) == 1 else 'companies'}, among them {joined(link(ticker, table['company'][ticker]) for ticker in recent[:FEW])}." if len(recent) > FEW else f"New in the past 30 days at {joined(link(ticker, table['company'][ticker]) for ticker in recent)}."
    else:
        new = "In some industries customers often pay late, which is one of the things we check."
    title = f"{tenths(part_)} companies in {first} have a warning in their reports."
    shared = share("warning", "Warning Map", title, {"type": "bars", "rows": [(name, f"{part:.0%}", round(part, 3)) for name, part in groups["share"].items()], "mark": round(usual, 3)}, f"The red line marks all checked companies: {usual:.0%}. A warning is a question, not proof of a problem.")
    return (
        f'<article class="rs-card rs-warnings">{shared}<p class="rs-over">Warning Map</p><h2>{html.escape(title)}</h2>'
        f'<ul>{rows}</ul><p class="rs-note">The line marks all checked companies: {usual:.0%}.</p><p class="rs-end">{new} A warning is a question to look into, not proof of a problem.</p></article>'
    )


def weeks_title(weeks, name):
    move, kind = weeks["move"], weeks["kind"]
    if kind == "quiet":
        first = f"The {name} had a quiet week."
    else:
        first = f"The {name} {'rose' if move > 0 else 'fell'} {abs(move):.1%} in a week."
    if not weeks["differs"]:
        return f"{first} That says little about the next month."
    return f"{first} A month after such weeks it was higher {'more' if weeks['differs'] > 0 else 'less'} often than usual."


def weeks_html(found, table, country):
    weeks = found["weeks"]
    if not weeks:
        return ""
    name, most = INDEXES[country.code]["name"], max(weeks["bins"])
    half = len(weeks["bins"]) // 2
    columns = "".join(f'<i class="{"rs-r" if n < half else "rs-g"}" style="--h: {count / most:.3f}" title="{count} times"></i>' for n, count in enumerate(weeks["bins"]))
    alike = {"quiet": "weeks with a move of less than 1%", "strong": "weeks that were as strong or stronger", "weak": "weeks that were as weak or weaker"}[weeks["kind"]]
    shared = share("investor", "Weeks Like This One", weeks_title(weeks, name), {
        "type": "pair", "names": ("After Any Day", "After Such Weeks"), "texts": (f"{weeks['usual']:.0%}", f"{weeks['share']:.0%}"), "sizes": (round(weeks["usual"], 3), round(weeks["share"], 3)),
    }, f"How often the {name} was higher a month later. {weeks['count']:,} {alike} since {weeks['since']}. This isn't a forecast.")
    return (
        f'<article class="rs-card rs-weeks">{shared}<p class="rs-over">Weeks Like This One</p><h2>{weeks_title(weeks, name)}</h2><p class="rs-note">What the {name} did in the month after each of them</p>'
        f'<div class="rs-columns">{columns}</div><p class="rs-axis"><span>−10% or worse</span><span>0%</span><span>+10% or better</span></p>'
        f'<div class="rs-two"><p><strong>{weeks["share"]:.0%}</strong>were higher a month after such weeks</p><p><strong>{weeks["usual"]:.0%}</strong>were higher a month after any day</p></div>'
        f'<p class="rs-end">{weeks["count"]:,} {alike} since {weeks["since"]}. Half of the next months ended above {percent(weeks["middle"], 1)}. This isn\'t a forecast.</p></article>'
    )


def times_text(times):
    return f"{times:.0f} times its usual trading" if times >= 2.95 else f"{times:.1f} times its usual trading"


def found_beside(table, snapshot, country):
    """(the big moves with what we found beside them, the day they are from)."""
    day = pd.Timestamp(market.session_date(snapshot))
    since = f"{day - pd.offsets.BDay(1):%Y-%m-%d}"
    papers, news = {}, {}
    if country is countries.US:
        filed = data.load("pulse_filings")
        filed = filed[filed["filed"].between(since, f"{day:%Y-%m-%d}") & filed["topic"].ne(filings.OTHER)].sort_values("filed")
        papers = {row.ticker: {"topic": row.topic, "filed": row.filed, "url": row.url} for row in filed.itertuples()}
        large = table[table["marketCap"].ge(2e9) & table["change"].abs().ge(.01)]
        # A story about the company names it early. Later in a title it's often one of several examples
        early = lambda ticker, title: 0 <= title.lower().find(short_name(table.at[ticker, "company"]).split()[0].lower()) < 25
        news = {
            ticker: item for ticker, item in data.news_about(large.index, today.now(), 40)
            if pd.Timestamp(since) <= pd.Timestamp(item["time"], unit="s") < day + pd.Timedelta(days=1.2) and early(ticker, item["title"])
        }
    return engine.big_moves(table, papers, news, least=2e9 if country is countries.US else 1000 * countries.CRORE, busy=2.0), day


def moves_html(table, snapshot, country):
    rows, day = found_beside(table, snapshot, country)
    if not rows:
        return ""
    items = ""
    for row in rows:
        notes = [times_text(row["times"])[:1].upper() + times_text(row["times"])[1:]] if row["times"] else []
        if row["filing"]:
            filing = row["filing"]
            notes.append(f'SEC filing on {day_name(pd.Timestamp(filing["filed"]))}: <a href="{html.escape(filing["url"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(filing["topic"])}</a>')
        elif row["headline"]:
            item = row["headline"]
            notes.append(f'<a href="{html.escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(item["title"])}</a> <small>{html.escape(item["publisher"])}, {countries.stamp(item["time"], country)}</small>')
        way = "up" if row["change"] > 0 else "down"
        items += f'<li><b>{link(row["ticker"], row["company"])}</b><strong class="rs-{way}"{live.figure(f"move {row['ticker']}")}>{percent(row["change"], 1)}</strong>{"".join(f"<p>{note}</p>" for note in notes)}</li>'
    first = rows[0]
    title = f"{html.escape(short_name(first['company']))} {'rose' if first['change'] > 0 else 'fell'} {size(first['change'])}{f' on {times_text(first['times'])}' if first['times'] else ''}."
    end = f"What we found beside the moves of {day_name(day)}. It may not be the reason for them."
    if country is not countries.US:
        end += " There is no free news for single Indian companies, so this list goes by trading."
    shared = share("move", f"Big Moves of {day_name(day)}", title, {"type": "bars", "rows": [(short_name(row["company"]), percent(row["change"], 1), round(row["change"], 4)) for row in rows]}, "What we found beside them is on BullArrow. It may not be the reason for the move.")
    return f'<article class="rs-card rs-moves">{shared}<p class="rs-over">Beside the Big Moves</p><h2>{title}</h2><ul>{items}</ul><p class="rs-end">{end}</p></article>'


def notes_on(tickers, day):
    """{ticker: up to three things we know about it}, for the list of big movers, the newest and rarest kinds first."""
    country, table, notes = country_choice.current(), data.scan_table(), {}
    day = pd.Timestamp(day)
    filed, bought, warnings, options = {}, set(), {}, {}
    if country is countries.US:
        listed = data.load("pulse_filings")
        near = listed[listed["ticker"].isin(tickers) & listed["filed"].between(f"{day - pd.offsets.BDay(1):%Y-%m-%d}", f"{day:%Y-%m-%d}") & listed["topic"].ne(filings.OTHER)]
        filed = near.drop_duplicates("ticker").set_index("ticker")["topic"].to_dict()
        trades, options = measured()["trades"], measured()["options"].to_dict()
        bought = set(trades.loc[trades["kind"].eq("Buy"), "ticker"])
    _, flags = forensic_view.load_flags()
    if flags is not None:
        warnings = flags[flags["ticker"].isin(tickers) & flags["flag"].ne(engine.NOT_A_WARNING)].groupby("ticker").size().to_dict()
    for ticker in tickers:
        found = [f"Filed: {filed[ticker]}"] if ticker in filed else []
        found += ["Insiders Bought"] if ticker in bought else []
        if options.get(ticker, 0) >= LEAST_OPTIONS:
            found.append(f"Unusual Options {money(options[ticker], country)}")
        if (short := table["shortShare"].get(ticker)) is not None and short >= SHORTED and short < 1:
            found.append(f"{short:.0%} Sold Short")
        if count := warnings.get(ticker):
            found.append(f"{count} Warning{'s' if count > 1 else ''}")
        change = table["forecastChange"].get(ticker)
        if pd.notna(change) and abs(change) >= .1 and table["forecastAnalysts"].get(ticker, 0) >= engine.ANALYSTS:
            found.append(f"Profit Forecast {percent(change)}")
        notes[ticker] = ", ".join(found[:3])
    return notes


def rare_text(symbol, move):
    """How often the index had a day like this one in ten years, in a few words, or nothing without its past."""
    closes = data.load_bars(symbol)
    every = engine.rarity(closes["close"], move) if len(closes) else None
    if every is None:
        return ""
    if not every:
        return f"No {'rise' if move > 0 else 'fall'} in the past ten years was this large."
    return f"About 1 day in {max(every, 2):.0f} {'rises' if move > 0 else 'falls'} this much."


# ---------------------------------------------------------------- the price line

# ---------------------------------------------------------------- the page

def draw_styles(colors):
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    mode = "light" if colors["surface"] == look.LIGHT["surface"] or colors["surface"].startswith("var") else "dark"
    red, amber = market_board.FALLING[mode], AMBER[mode]
    card = f"background: {colors['surface']}; border: 1px solid {colors['line']}; border-radius: 16px;"
    st.html(f"""<style>
    .block-container:has(.st-key-research) {{max-width: 1560px;}}
    [data-testid="stMain"]:has(.st-key-research) {{background: {colors['page']};}}
    .st-key-research [data-testid="stExpander"] details {{background: {colors['surface']};}}
    .st-key-research {{gap: .75rem; --rs-soft: {colors['panel']}; --rs-red: {red}; --rs-green: {colors['up']}; --rs-amber: {amber};}}
    .st-key-research :is(h1, h2, p, ul, li) {{margin: 0 !important; padding: 0; letter-spacing: -.01em;}}
    .st-key-research ul {{list-style: none; padding: 0 !important;}}
    .st-key-research h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.25; color: {colors['ink']}; text-wrap: balance;}}
    .st-key-research section {{scroll-margin-top: 5rem;}} .st-key-research section, .rs-cards {{font-variant-numeric: tabular-nums; line-height: 1.4;}}
    .st-key-research a {{color: inherit; text-decoration: none;}} .st-key-research a:is(:hover, :focus-visible) {{text-decoration: underline; text-underline-offset: 3px;}}
    .st-key-research label:has(:focus-visible) {{outline: 2px solid {colors['accent']}; outline-offset: 2px;}}
    .st-key-research input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}}
    .rs-over, .rs-note {{font-size: var(--small);}} .rs-over {{font-weight: 500; color: {colors['muted']};}} .rs-note {{color: {colors['muted']};}}
    .rs-up {{color: {colors['up']};}} strong.rs-down, i.rs-down {{color: {red};}}


    .rs-surface {{background: {colors['hero']}; color: {colors['hero_text']}; border-radius: 16px; padding: 1.3rem 1.6rem; display: grid; grid-template-columns: 1.55fr 1fr; gap: 1rem 2.4rem;}}
    .rs-surface > div {{min-width: 0; position: relative;}} .rs-main > .share-it {{position: absolute; top: 0; right: 0;}}
    .rs-surface [class*="rs-period-"] {{display: none;}}
    .rs-surface :is(h1, h2) {{color: {colors['hero_text']};}} .rs-surface .rs-over {{color: {colors['hero_muted']};}}
    .rs-surface h1 {{font-size: var(--page-title); font-weight: 700; line-height: 1.15; letter-spacing: -.025em; margin: .2rem 0 .8rem !important; max-width: 24em; text-wrap: balance;}}
    .rs-picks {{display: flex; align-items: center; gap: .4rem; position: relative;}}
    .rs-picks label {{position: relative; cursor: pointer; padding: .3rem .85rem; border: 1px solid transparent; border-radius: 99px; font-size: var(--text); color: {colors['hero_muted']};}}
    .rs-picks label:hover {{color: {colors['hero_text']};}}
    .st-key-research .rs-picks label:has(:focus-visible) {{outline-color: {colors['mark']};}}
    .rs-picks label:has(:checked) {{background: {colors['surface']}; color: {colors['accent']}; border-color: {colors['accent']}; font-weight: 500;}}
    .rs-lines {{display: block; width: 100%; height: 12.5rem; margin: .6rem 0 .4rem;}}
    .rs-keys {{display: flex; flex-wrap: wrap; gap: .3rem 1.8rem; font-size: var(--text); color: {colors['hero_muted']};}}
    .rs-keys span::before {{content: ""; display: inline-block; width: 1rem; height: 3px; border-radius: 2px; vertical-align: middle; margin-right: .5rem; background: {colors['hero_text']};}}
    .rs-keys .rs-real::before {{height: 1rem; border-radius: 0; background: linear-gradient(90deg, {chart_tool.UP[False]} 0 35%, transparent 35% 65%, {chart_tool.DOWN[False]} 65%);}}
    .rs-keys b {{font-size: var(--block-title); font-weight: 600; color: {colors['hero_text']}; margin-left: .3rem;}}
    .rs-side {{align-content: start; gap: .6rem;}}
    .rs-side h2:not(:first-child) {{margin-top: .7rem !important;}}
    .rs-side > p {{font-size: var(--small); color: {colors['hero_muted']};}}
    .rs-squares {{width: 100%; height: auto; display: block;}}
    .rs-bars {{display: grid; grid-template-columns: fit-content(9.5rem) 1fr auto; gap: .45rem .8rem; align-items: center; font-size: var(--table);}}
    .rs-bars span {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
    .rs-bars i {{height: .8rem; width: calc(var(--w) * 100%); min-width: 2px; border-radius: 0 4px 4px 0; background: {colors['mark']};}}
    .rs-down i {{background: {market_board.FALLING['light']};}}
    .rs-bars b {{font-weight: 600; text-align: right;}} .rs-bars small {{display: block; font-size: var(--small); color: {colors['hero_muted']};}}
    .rs-wide .rs-bars {{row-gap: 1rem;}} .rs-wide i {{height: 1.5rem;}}

    .rs-moved {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 4px; height: 12.5rem; margin: .8rem 0 0 !important;}}
    .rs-moved li {{display: flex; flex-direction: column; justify-content: flex-end; text-align: center;}} .rs-moved b {{font-weight: 600; font-size: var(--text); line-height: 1.5;}}
    .rs-moved i {{height: calc(var(--h) * (100% - 1.6rem)); min-height: 2px; border-radius: 5px 5px 0 0; background: {colors['mark']};}} .rs-moved .rs-r i {{background: {market_board.FALLING['light']};}}
    .rs-surface .rs-moved-axis {{display: flex; justify-content: space-between; border-top: 1px solid {colors['hero_muted']}; padding-top: .25rem; margin-bottom: .7rem !important; font-size: var(--small); color: {colors['hero_muted']};}}
    .rs-picks label {{white-space: nowrap;}} .rs-moved-axis + .rs-keys span::before {{display: none;}} /* no line to explain */

    .rs-morning {{{card} padding: 1.1rem 1.6rem .5rem;}}
    .st-key-research .rs-morning h1 {{font-size: var(--page-title); font-weight: 700; line-height: 1.15; letter-spacing: -.025em; color: {colors['ink']}; margin: .2rem 0 .7rem !important; max-width: 28em; text-wrap: balance;}}
    .rs-morning li {{display: grid; grid-template-columns: 13rem minmax(0, 1fr); gap: .1rem 1.2rem; padding: .55rem 0 !important; border-top: 1px solid {colors['line']}; font-size: var(--text);}}
    .rs-morning li b {{font-weight: 600;}} .rs-morning small {{font-size: var(--small); color: {colors['muted']}; font-weight: 400; letter-spacing: 0; white-space: nowrap; margin-left: .3rem;}} .rs-morning li a {{font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}

    .rs-sectors {{{card} display: grid; grid-template-columns: minmax(0, 1fr) 21.5rem; overflow: hidden;}}
    .rs-table {{padding: 1.1rem 1.2rem; min-width: 0;}}
    .rs-lead {{color: {colors['muted']}; font-size: var(--text); margin: .15rem 0 .6rem !important;}}
    .rs-table .rs-note {{margin-top: .6rem !important;}}
    .st-key-research table {{width: 100%; border-collapse: separate; border-spacing: 3px 2px; margin: 0; font-size: var(--table);}}
    .st-key-research :is(th, td) {{border: 0; padding: 0; text-align: center;}}
    .st-key-research thead th {{font-weight: 500; line-height: 1.2; vertical-align: bottom; padding: 0 .2rem .35rem; color: {colors['ink']};}}
    .st-key-research thead small {{display: block; font-size: var(--small); font-weight: 400; color: {colors['muted']};}}
    .st-key-research :is(thead th:first-child, tbody th) {{text-align: left; font-weight: 500; white-space: nowrap;}}
    .rs-table {{container-type: inline-size;}} .rs-table tbody th {{position: relative;}} /* as in market_board, for a press area as wide as the row */
    .rs-table tbody label {{display: block; cursor: pointer; padding: .3rem .6rem .3rem .3rem; color: {colors['ink']};}}
    .rs-table tbody label::after {{content: ""; position: absolute; inset: 0 auto 0 0; width: calc(100cqw - 6px); border-radius: 8px;}}
    .rs-table tbody tr:hover label::after {{box-shadow: inset 0 0 0 1px {colors['edge']};}}
    .rs-table tbody tr:has(:checked) label::after {{box-shadow: inset 0 0 0 2px {colors['ink']};}}
    .rs-table tbody tr:has(:checked) label {{font-weight: 600;}}
    .st-key-research tbody label:has(:focus-visible) {{outline: 0;}} .rs-table tbody tr:has(:focus-visible) label::after {{box-shadow: inset 0 0 0 3px {colors['accent']};}}
    td > i {{display: block; font-style: normal; white-space: nowrap; border-radius: 6px; padding: .3rem .25rem; color: {colors['ink']};}}
    td > .rs-g {{background: color-mix(in srgb, {colors['up']} calc(var(--v) * 48% - 14%), transparent);}}
    td > .rs-r {{background: color-mix(in srgb, {red} calc(var(--v) * 48% - 14%), transparent);}}
    td > .rs-a {{background: color-mix(in srgb, {amber} calc(var(--v) * 66% - 16%), transparent);}}
    .rs-panel {{display: none; border-left: 1px solid {colors['line']}; padding: 1.1rem 1.2rem;}}
      .rs-panel h2 {{margin: .5rem 0 .9rem !important;}}
    .rs-panel li {{display: grid; grid-template-columns: 1fr auto; gap: 0 .8rem; padding: .5rem 0 .55rem !important; border-top: 1px solid {colors['line']}; font-size: var(--table);}}
    .st-key-research .rs-panel .rs-g strong {{color: {colors['up']};}} .st-key-research .rs-panel .rs-r strong {{color: {red};}} .st-key-research .rs-panel .rs-a strong {{color: {colors['watch']};}}
    .rs-panel li b {{font-weight: 500;}} .st-key-research .rs-panel strong {{font-weight: 600;}}
    .rs-panel li p {{grid-column: 1 / -1; color: {colors['muted']}; font-size: var(--small); line-height: 1.4;}}
    .rs-chips, .rs-list {{display: none;}}
    :is(.rs-panel, .rs-card) .share-it {{position: absolute; top: .8rem; right: .9rem;}} .rs-panel, .rs-card {{position: relative;}}

    .rs-cards {{display: grid; grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr)); gap: .75rem;}}
    .rs-card {{{card} padding: 1.1rem 1.2rem; display: flex; flex-direction: column; min-width: 0; font-size: var(--text);}}
    .rs-card h2 {{margin: .5rem 0 .8rem !important;}}
    .rs-end {{margin-top: auto !important; padding-top: .8rem !important; font-size: var(--small); color: {colors['muted']};}}
    .rs-end a {{font-weight: 500;}}
    .rs-warnings {{background: {YELLOW[mode]}; border-color: {YELLOW[mode]};}}
    .rs-warnings :is(.rs-over, .rs-note, .rs-end) {{color: {ON_YELLOW[mode]};}}
    .rs-warnings ul {{display: grid; gap: .6rem;}}
    .rs-warnings li {{display: grid; grid-template-columns: 1fr auto; font-weight: 500;}} .rs-warnings b {{font-weight: 600;}}
    .rs-warnings i {{grid-column: 1 / -1; position: relative; height: .75rem; border-radius: 3px; background: color-mix(in srgb, {colors['ink']} 12%, transparent);}}
    .rs-warnings i::before {{content: ""; position: absolute; inset: 0 auto 0 0; width: calc(var(--w) * 100%); border-radius: 0 4px 4px 0; background: {colors['ink']};}}
    .rs-warnings u {{position: absolute; left: calc(var(--m) * 100%); top: -3px; bottom: -3px; width: 3px; background: {red}; outline: 1.5px solid {YELLOW[mode]};}}
    .rs-warnings .rs-note {{margin-top: .6rem !important;}}
    .rs-columns {{display: flex; align-items: flex-end; gap: 2px; height: 6rem; margin-top: .5rem;}}
    .rs-columns i {{flex: 1; height: calc(var(--h) * 100%); min-height: 1px; border-radius: 4px 4px 0 0; background: {colors['mark']};}} .rs-columns .rs-r {{background: {red}; opacity: .65;}}
    .rs-card .rs-axis {{display: flex; justify-content: space-between; border-top: 1px solid {colors['edge']}; padding-top: .2rem; font-size: var(--small); color: {colors['muted']};}}
    .rs-two {{display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: .7rem; line-height: 1.3;}}
    .st-key-research .rs-two strong {{display: block; font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.15;}}
    .rs-moves li {{display: grid; grid-template-columns: 1fr auto; gap: 0 .8rem; padding: .5rem 0 !important; border-top: 1px solid {colors['line']};}}
    .rs-moves li:first-child {{border: 0; padding-top: 0 !important;}}
    .rs-moves b {{font-weight: 500;}} .st-key-research .rs-moves strong {{font-weight: 600;}}
    .rs-moves li p {{grid-column: 1 / -1; font-size: var(--small); color: {colors['muted']}; line-height: 1.4;}} .rs-moves li p a {{color: {colors['ink']};}} .rs-moves small {{font-size: inherit;}}

    @media (max-width: 1080px) {{
      .rs-surface, .rs-sectors {{grid-template-columns: minmax(0, 1fr);}}
      .rs-panel {{border-left: 0; border-top: 1px solid {colors['line']};}}
    }}
    @media (max-width: 760px) {{
      .st-key-research {{gap: .6rem;}}
      .rs-surface {{padding: 1.1rem 1rem;}} .rs-lines {{height: 9.5rem;}} .rs-moved {{height: 9.5rem;}} .rs-moved b {{font-size: var(--small);}}
      .rs-morning {{padding: 1rem 1rem .3rem;}} .rs-morning li {{grid-template-columns: minmax(0, 1fr);}}
      .rs-picks {{justify-content: space-between; gap: 0;}} .rs-picks label {{padding: .65rem .7rem;}}
      .rs-keys {{display: grid;}} .rs-keys span {{display: flex; align-items: center; white-space: nowrap; letter-spacing: -.01em;}} .rs-keys b {{margin-left: auto;}}
      .rs-table {{padding: 1rem;}} .rs-panel {{padding: 1rem;}} :is(.rs-table table, .rs-lead) {{display: none;}} /* the labels of .rs-list still press the buttons in it */
      .rs-chips {{display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; margin: .7rem -1rem .7rem 0; padding-right: 1rem;}}
      .rs-chips label {{position: relative; flex: none; cursor: pointer; font-size: var(--text); border: 1px solid {colors['edge']}; border-radius: 99px; padding: .65rem .95rem;}}
      .rs-chips label:has(:checked) {{background: {colors['tint']}; color: {colors['accent']}; border-color: {colors['accent']};}}
      .rs-list > p {{color: {colors['muted']}; font-size: var(--small); margin-bottom: .3rem !important;}}
      .rs-list label {{display: grid; grid-template-columns: 11.4rem 1fr 4rem; gap: .4rem; align-items: center; min-height: 2.35rem; margin: 0 -.5rem; padding: 0 .5rem; border-radius: 8px; font-size: var(--table); cursor: pointer;}}
      .rs-list .rs-plain {{grid-template-columns: 1fr auto;}}
      .rs-list span {{white-space: nowrap; overflow: hidden; text-overflow: ellipsis; letter-spacing: -.02em;}} .rs-list b {{font-weight: 500; text-align: right; white-space: nowrap;}}
      .rs-list i {{position: relative; height: .85rem;}}
      .rs-list u {{position: absolute; inset-block: 0; width: calc(var(--w) * 100%); border-radius: 3px;}}
      .rs-both::before {{content: ""; position: absolute; left: 50%; top: -.75rem; bottom: -.75rem; width: 1px; background: {colors['line']};}}
      .rs-list .rs-g {{left: 50%; background: {colors['up']};}} .rs-list .rs-r {{right: 50%; background: {red};}} .rs-list .rs-a {{background: {amber};}} .rs-list .rs-n {{background: {colors['faded']};}}
      .rs-cards {{display: flex; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; margin-right: -.7rem; padding-right: .7rem;}}
      .rs-card {{flex: 0 0 88%; scroll-snap-align: start; padding: 1rem;}}
    }}
    </style>""")


def draw(colors, table_now, snapshot):
    """table_now holds today's stocks, or None where today's prices are missing."""
    country, found = country_choice.current(), measured()
    table, core = data.scan_table(), data.core_table()
    draw_styles(colors)
    with st.container(key="research"):
        if new := morning_html(snapshot, found, table, country):
            st.html(new)
        if found["surfaces"]:
            day, headline, is_open = day_now(found, table_now, snapshot, country, table, INDEXES[country.code])
            st.html(surface_html(found | {"surfaces": found["surfaces"] | ({"Day": day} if day else {})}, table, country, headline, is_open, market.priced_at(snapshot) if snapshot else ""))
        if len(found["rows"]):
            st.html(sectors_html(found, table, core, country))
        # The USA has every industry's warnings on the industry map of Prices
        cards = ("" if country is countries.US else warnings_html(found, table, country)) + weeks_html(found, table, country)
        if table_now is not None and len(table_now):
            cards += moves_html(table_now, snapshot, country)
        if cards:
            st.html(f'<div class="rs-cards" data-slides="cards">{cards}</div>')
        with st.expander("How This Page Works"):
            st.markdown(METHOD[country.code])
    visitor_tools.draw_script()


COMMON = """
- **The headline** goes by the newest day, also while the market is open. Fixed rules look for what was most unusual that day, such as an index that fell while most of its stocks rose, one company that made up most of a move, or the most falling
  stocks since a certain day. It is never of the same kind as on the day before. The morning before the open, a list above it says what is new since the last close and what comes today.
- **Weeks Like This One** counts weeks of five trading days that start at least a month apart, so that one storm doesn't count many times. When the share of higher
  months is about as far from the usual one as chance would explain, the page says that the week tells little. Dividends are left out.
- **Warnings** come from checks of company reports, such as profit that doesn't turn into cash or unpaid bills that grow faster than sales. Groups need at least 20 checked companies.
  Selling new shares doesn't count here, because it is normal for young drug makers. Banks and insurers don't get the other checks, so they are left out.
- **Profit forecasts** cover companies that at least three analysts follow. We compare their forecast for the next twelve months with the one from 90 days ago.
"""
METHOD = {
    "us": f"""
- **Under the Surface** compares the S&P 500, where the largest companies count most, with a fund that holds the same amount of each company. The index leaves out dividends, which add about 0.3 points in three months.
  The points that a company added or took off are our estimate from what it is worth today. We leave them out when they don't add up to the index.
- **Top Investors** adds up what the investors on our own list bought and sold in the newest quarter that they have reported.
- **Company Insiders** counts companies where bosses, directors or owners of more than 10% bought or sold shares on the market.
- **Unusual Options** adds up trades that were larger than all contracts open before, over the last five finished days. A day appears once the next trading day opens.
{COMMON.strip()}
- **Beside the Big Moves** lists companies worth $2 billion or more that moved at least 1%, if we found an SEC filing or a headline from that day or the day before, or at least twice the usual trading.
  A stock that isn't listed may still have had news.
""",
    "in": f"""
- **Under the Surface** compares the Nifty 50, without dividends, with the middle one of all Indian stocks covered here: half did better and half did worse.
- **Sales** compare the latest quarter with the same one a year earlier, for the middle company. **Rising Stocks** are above their average price of the past 200 days.
{COMMON.strip()}
- **Beside the Big Moves** lists companies worth ₹1,000 crore or more that moved at least 1% with at least twice their usual trading.
""",
}
