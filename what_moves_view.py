"""What Moves What, a tab of the Markets page: after a big move of oil, rates, bitcoin, gold and more, which stocks usually
lead or lag the S&P 500, or in India the Nifty 50, what they did this time, and how the visitor's own stocks usually do on such days.

what_moves.py makes the numbers once a day. Every event is on the page from the start and a radio button shows one, with styles and
no Python, as on Research. The visitor's own rows are written by visitor_tools/moves.js: on the Streamlit site from the numbers of
their stocks in the page, and on the fast site from a file with all stocks (SOURCE).
"""

import gzip
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks
import browser_store
import countries
import country_choice
import market_board
import market_today as market
import research_view as research
import today_view as today
import tool_data as data
import visitor_tools
import watchlist_view
import what_moves

VIEW, ICON = "What Moves What", "hub"
FILE = Path(__file__).resolve().parent / "data" / "what_moves.json.gz"
PLACES = {"us": what_moves.US, "in": what_moves.INDIA}
SHOWN = 6  # stocks in each list
SOURCE = None  # the address of the file with every stock's numbers. Only fast_site/build.py sets it
COUNT = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}


@st.cache_data(show_spinner=False, max_entries=2)
def _load(path, modified):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def place():
    """What is measured in the visitor's country."""
    return PLACES[country_choice.current().code]


def load():
    path = FILE.parent / country_choice.current().folder / FILE.name
    return _load(str(path), path.stat().st_mtime_ns) if path.exists() else None


# ---------------------------------------------------------------- words

def big_today(snapshot):
    """{the key of an event of this page: Moving}, for what made a big move in the newest session."""
    found = load()
    if not snapshot or not found or not (market.is_open(snapshot, today.now()) or snapshot["state"] != "REGULAR"):
        return {}
    since = pd.Timestamp(market.session_date(snapshot)).tz_localize(country_choice.current().zone).timestamp()
    return {one.key: one for one in what_moves.moving(snapshot.get("board") or {}, place().events, since) if one.part >= 1 and one.key in found["events"] and one.name not in ("S&P 500", "Nifty 50")}


def told_by(ticker, change, big):
    """(the event, its move, how often the stock did on such days what it did now) for a stock that usually goes this way when something else makes a big move, or None."""
    found = load()
    for key, one in big.items():
        number = list(found["events"]).index(key)
        for way, sign in (("up", 1), ("down", -1)):
            listed = found["events"][key]["lists"].get(way, {}).get("tickers", [])
            values = (found["stocks"].get(ticker) or [None] * (number + 1))[number]
            if ticker in listed and values and change * sign > 0:
                return place().events[key], one, values[1] if sign > 0 else 1 - values[1]
    return None


def again_text(found, key):
    """How many of the listed stocks did again what they usually do, of the last such day, or ""."""
    about, number = found["events"][key], list(found["events"]).index(key)
    for way, sign, did in (("up", 1, "beat"), ("down", -1, "trailed")):
        lasts = [values[2] for ticker in about["lists"].get(way, {}).get("tickers", []) if (values := (found["stocks"].get(ticker) or [None] * (number + 1))[number])][:SHOWN]
        if lasts:
            return f"{sum((last - about["market"]) * sign > 0 for last in lasts)} of the {len(lasts)} stocks that usually {did if did == 'beat' else 'trail'} the {place().index} on such days did so again."
    return ""


def move_text(event, move):
    return f"{abs(move):.2f} Points" if event and event.points else f"{abs(move):.1%}"


def signed(event, move):
    return f"{'−' if move < 0 else '+'}{abs(move):.2f} pts" if event.points else research.percent(move, 1)


def between(values):
    """79% to 87%, or one of them if both are the same."""
    low, high = f"{min(values):.0%}", f"{max(values):.0%}"
    return low if low == high else f"{low} to {high}"


def spread(moves):
    low, high = f"{min(map(abs, moves)):.1%}", f"{max(map(abs, moves)):.1%}"
    return low if low == high else f"{low} to {high}"


def story(event, about, rows, names):
    """(title, the line under it) about whether the usual thing happened this time. rows are those of the list that is shown first."""
    way = 1 if about["lists"].get("up", {}).get("tickers") else -1
    first = f"{event.said} {move_text(event, about['move'])}."
    broke = [row for row in rows if (row["last"] - about["market"]) * way < 0]
    usually, did = ("Beat", "Beat") if way > 0 else ("Trail", "Trailed")
    kept = len(rows) - len(broke)
    if len(broke) >= 2 and len(broke) * 3 >= len(rows):
        fell = way > 0 and all(row["last"] < 0 for row in broke)
        title = f"{first} {COUNT[len(broke)]} Stocks That Usually {usually} the Market {'Fell' if fell else 'Lagged' if way > 0 else 'Beat It'} This Time."
        told = broke
    else:
        title = f"{first} {f'{COUNT[kept]} of {COUNT[len(rows)]}' if broke else f'All {COUNT[kept]}'} Stocks That Usually {usually} the Market Did So Again."
        told = [row for row in rows if row not in broke]
    told = sorted(told, key=lambda row: -abs(row["last"]))[:3]
    shares = [row["share"] if way > 0 else 1 - row["share"] for row in told]
    down = all(row["last"] < 0 for row in told)
    same = down or all(row["last"] > 0 for row in told)
    this = f"{'fell' if down else 'rose'} {spread([row['last'] for row in told])}" if same else f"moved {research.joined(research.percent(row['last'], 1) for row in told)}"
    detail = f"{research.joined(names(row['ticker']) for row in told)} {'beat' if way > 0 else 'trailed'} the {place().index} on {between(shares)} of such days. This time they {this}, and the {place().index} {'rose' if about['market'] >= 0 else 'fell'} {abs(about['market']):.1%}."
    return title, detail


# ---------------------------------------------------------------- pieces

FEW_LATER = 15  # big moves in the past year, under which the page says that they are few


def cells(average, share, last, way, market):
    """The numbers of one stock. share is how often it did what its list says, and market what the index did on the last such day."""
    again = (last - market) * way > 0
    did = f'<i class="wm-did wm-{"yes" if again else "no"}" role="img" aria-label="{"As usual" if again else "Not this time"}">{"✓" if again else "✕"}</i>'
    side = "" if abs(last) < .0005 else " wm-up" if last > 0 else " wm-dn"
    return (f'<td>{research.percent(average, 1)}</td><td><i class="wm-bar{"" if way > 0 else " wm-red"}" style="--w: {share:.2f}"></i>{share:.0%}</td>'
            f'<td><b class="wm-pill{side}">{research.percent(last, 1)}</b>{did}</td>')


def head(way, last):
    return f'<thead><tr><th scope="col">Company</th><th scope="col">Average {"Lead" if way > 0 else "Lag"}</th><th scope="col">{"Beat" if way > 0 else "Trailed"} Market</th><th scope="col">This Time,<br>{last:%b} {last.day}</th></tr></thead>'


def list_html(rows, way, about, last, names):
    held = about["lists"].get("up" if way > 0 else "down", {}).get("held")
    title = "Usually Beat the Market" if way > 0 else "Usually Trail the Market"
    if not rows:
        return f'<section class="wm-card wm-none"><h2>{title}</h2><p>No list to show. The stocks that did so before were right only {held or 0:.0%} of the time in the past year.</p></section>'
    body = "".join(f'<tr><th scope="row">{research.link(row["ticker"], names(row["ticker"], False))}</th>{cells(row["average"], row["share"] if way > 0 else 1 - row["share"], row["last"], way, about["market"])}</tr>' for row in rows)
    return f'<section class="wm-card"><h2>{title}</h2><p>This list was right {held:.0%} of the time in the past year{f", <b>but on only {about['later']} days</b>" if about["later"] < FEW_LATER else f", on {about['later']} days"}.</p><table>{head(way, last)}<tbody>{body}</tbody></table></section>'


def limit_text(event):
    return f"{abs(event.limit):.2f} points" if event.points else f"{abs(event.limit):.1%}".replace(".0%", "%")


def today_html(moving, events, is_open, day, at=""):
    """What everything does today, and how far it is from a big move. Without it the last big move, a week ago, looks like old news."""
    if not moving:
        return ""
    when, first = "Today" if is_open else f"on {day:%A}", moving[0]
    name = "The 10-Year Rate" if first.points else f"The {first.name}" if first.name in ("Dollar", "Fear Gauge", "S&P 500", "Nifty 50") else first.name
    are = "Are" if name.endswith("Stocks") else "Is"
    did = f"{'Up' if first.move > 0 else 'Down'} {move_text(None, first.move) if not first.points else f'{abs(first.move):.2f} Points'}"
    if first.part >= 1:
        title = f"{name} {are if is_open else 'Were' if are == 'Are' else 'Was'} {did} {when}. That {'Is' if is_open else 'Was'} a Big Move."
    elif first.part:
        title = f"No Big Move {when}. {name} {'Come' if are == 'Are' else 'Comes' if is_open else 'Came'} Closest: {did}."
    else:
        title = f"No Big Move {when}."
    note = f"It counts as big from {limit_text(events[first.key])}." if first.part and first.part < 1 else ""
    items = "".join(
        f'<li><span>{html.escape(one.name)}</span><b class="{"" if one.points or one.name == "Fear Gauge" or abs(one.move) < .0005 else "wm-u" if one.move > 0 else "wm-d"}">{f"{one.move:+.2f} pts".replace("-", "−") if one.points else research.percent(one.move, 1)}</b>'
        f'<i style="--w: {min(one.part, 1):.2f}"></i></li>' for one in moving)
    return (
        f'<section class="wm-now"><small>{at}</small><h1>{html.escape(title)}</h1><ul style="--n: {min(len(moving), 5)}">{items}</ul><p>{note} A full line is a big move, one that the stocks above usually react to.'
        f'{" Oil, gold and copper go by their futures here, so the count at the close can differ." if any(one.name == "Oil" for one in moving) else ""}</p></section>')


FOLLOWED = {"USO": "oil", "GLD": "gold", "GOLDBEES.NS": "gold", "CPER": "copper", "UUP": "the dollar", "BITO": "bitcoin"}


def event_html(number, key, about, stocks, table):
    event, last = place().events[key], pd.Timestamp(about["last"])

    def names(ticker, short=True):
        name = table["company"].get(ticker, ticker)
        return html.escape(research.short_name(name)) if short else name

    def rows(way):
        found = [(ticker, stocks[ticker][number]) for ticker in about["lists"].get(way, {}).get("tickers", []) if (stocks.get(ticker) or [None] * (number + 1))[number]]
        return [{"ticker": ticker, "average": values[0], "share": values[1], "last": values[2]} for ticker, values in found[:SHOWN]]
    up, down = rows("up"), rows("down")
    first = up or down
    title, detail = story(event, about, first, names)
    held = about["lists"]["up" if up else "down"]["held"]
    average = sum(row["average"] for row in first) / len(first)
    shared = research.share("move", f"{event.label}, {last:%B} {last.day}", title, {
        "type": "bars", "rows": [(research.short_name(names(row["ticker"], False)), research.percent(row["last"], 1), round(row["last"], 4)) for row in first[:5]],
    }, f"What the stocks that usually {'beat' if up else 'trail'} the market on such days did this time.", view=VIEW)
    proof = f'of the time the list was right in the past year, on {about["later"]} such days' if about["later"] >= FEW_LATER else f'of the time the list was right in the past year. <b>That is only {about["later"]} days, so weak proof</b>'
    near = "which closes at the same time as stocks" if country_choice.current() is countries.US or event.symbol.endswith(".NS") else "on the night before in New York"
    fund = f' Measured with a fund that follows {FOLLOWED[event.symbol]}, {near}. The price itself can move more or less.' if event.symbol in FOLLOWED else ""
    return (
        f'<div class="wm-event wm-event-{number}"><section class="wm-hero">{shared}<p>{"The Last Big Move" if not number else "The Last Time"}, {last:%b} {last.day}</p><h2>{title}</h2><p>{detail}{fund}</p>'
        f'<dl><div><dt>{about["days"]}</dt><dd>days in five years on which {event.what}</dd></div><div><dt>{research.percent(average, 1)}</dt><dd>against the {place().index} on such days, average of these {len(first)}</dd></div>'
        f'<div><dt>{held:.0%}</dt><dd>{proof}</dd></div></dl></section>'
        f'<div class="wm-two">{list_html(up, 1, about, last, names)}{list_html(down, -1, about, last, names)}</div></div>'
    )


# ---------------------------------------------------------------- the visitor's own stocks

def own_numbers(found, table, tickers=None):
    """{ticker: [short name, numbers per event]}. The fast site saves this for every stock."""
    stocks = found["stocks"]
    return {ticker: [research.short_name(table["company"].get(ticker, ticker)), stocks[ticker]] for ticker in (stocks if tickers is None else tickers) if ticker in stocks}


def everyone():
    """For the fast site, or None before the first run of fetch_reactions.py."""
    found = load()
    return found and own_numbers(found, data.scan_table())


def own_html(found, table):
    if SOURCE is None:
        known = set(data.load("stocks")["ticker"])
        mine = watchlist_view.saved_list(known)
        inside = f' data-own="{html.escape(json.dumps(own_numbers(found, table, mine), separators=(",", ":")), quote=True)}" data-count="{len(mine)}"'
    else:
        inside = f' data-src="{SOURCE}"'
    dates = " ".join(about["last"] for about in found["events"].values())
    return (
        f'<section class="wm-card wm-own" data-list="{browser_store.PREFIX}{country_choice.stored(watchlist_view.NAME)}" data-dates="{dates}"{inside}><h2>Your Watchlist on Such Days</h2>'
        f'<p>Save the stocks you own or follow on your <a href="watchlist" target="_self">Watchlist</a>. This page then shows how each of them usually does after a move like this one.</p></section>'
    )


def any_html(found, table):
    """A field for one company, which visitor_tools/moves.js fills in. Without the file of all stocks there is none."""
    if SOURCE is None:
        return ""
    dates = " ".join(about["last"] for about in found["events"].values())
    words = html.escape(json.dumps([[place().events[key].label, place().events[key].what] for key in found["events"]], separators=(",", ":")), quote=True)
    return (
        f'<section class="wm-card wm-any" data-dates="{dates}" data-src="{SOURCE}" data-events="{words}"><h2>Check Any Stock</h2><p>How it usually does against the {place().index} when something big moves.</p>'
        f'<div class="wm-find"><input type="text" placeholder="Company or Ticker" aria-label="Company or Ticker" autocomplete="off" spellcheck="false" list="wm-names"><datalist id="wm-names"></datalist></div><div class="wm-found" aria-live="polite"></div></section>')


# ---------------------------------------------------------------- the page

def draw_styles(c):
    red = market_board.FALLING["light" if c["surface"] == "#ffffff" or c["surface"].startswith("var") else "dark"]
    card = f"background: {c['surface']}; border: 1px solid {c['line']}; border-radius: 16px;"
    st.html(f"""<style>
    [data-testid="stMain"]:has(.st-key-what_moves) {{background: {c['page']};}} .st-key-what_moves [data-testid="stExpander"] details {{background: {c['surface']};}}
    .st-key-what_moves {{gap: .75rem;}}
    .wm {{display: grid; grid-template-columns: 17.5rem minmax(0, 1fr); gap: .75rem; align-items: start; font-variant-numeric: tabular-nums; line-height: 1.4; color: {c['ink']};}}
    .wm :is(h1, h2, p, dl, dd) {{margin: 0 !important; padding: 0; letter-spacing: -.01em;}}
    .wm h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.25; color: {c['ink']};}}
    .wm a {{color: inherit; text-decoration: none;}} .wm a:is(:hover, :focus-visible), .wm-own p a {{text-decoration: underline; text-underline-offset: 3px;}}
    .wm-main {{display: grid; gap: .75rem; min-width: 0;}} .wm-event {{display: none; gap: .75rem; min-width: 0;}}
    .wm-card, .wm-list {{{card} min-width: 0;}} .wm-card {{padding: 1rem 0 .3rem;}}
    .wm-card > :is(h2, p) {{padding: 0 1.1rem;}} .wm-card > p, .wm-list > p {{color: {c['muted']}; font-size: var(--text);}} .wm-card > p:last-child {{padding-bottom: .9rem;}}
    .wm-list {{overflow: hidden; padding-top: 1rem;}} .wm-list > :is(h2, p) {{padding: 0 1.1rem;}} .wm-list > p {{padding-bottom: .7rem;}}
    .wm input {{position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none;}}
    .wm-picks label {{position: relative; display: grid; grid-template-columns: 1fr auto; gap: 0 .6rem; padding: .45rem 1.1rem; border-top: 1px solid {c['line']}; cursor: pointer; font-size: var(--table);}}
    .wm-picks b {{font-weight: 600;}} .wm-picks span {{font-size: var(--small); color: {c['muted']};}} .wm-picks label > :nth-child(odd) {{text-align: right;}}
    .wm-picks label:hover {{background: {c['panel']};}} .wm-picks label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: -2px;}}
    .wm-picks label:has(:checked) {{background: {c['hero']}; color: {c['hero_text']};}} .wm-picks label:has(:checked) span {{color: {c['hero_muted']};}}
    .wm-hero {{position: relative; background: {c['hero']}; color: {c['hero_text']}; border-radius: 16px; padding: 1.2rem 1.5rem;}} .wm-hero > p {{color: {c['hero_muted']}; font-size: var(--text); max-width: 60rem;}}
    .wm .wm-hero h2, .wm-now h1 {{font-size: var(--page-title); font-weight: 700; line-height: 1.15; letter-spacing: -.025em; color: {c['hero_text']}; margin: .3rem 0 .5rem !important; max-width: 26em; text-wrap: balance;}}
    .wm-hero .share-it {{position: absolute; top: 1rem; right: 1.2rem;}}
    .wm-hero dl {{display: grid; grid-template-columns: repeat(3, minmax(0, 15rem)); gap: 1.6rem; margin-top: 1rem !important;}}
    .wm-hero dd b {{color: {c['hero_text']}; font-weight: 600;}} .wm-card > p b {{color: {c['ink']}; font-weight: 600;}} .wm-did {{display: inline-block; width: 1.1rem; margin-left: .35rem; font-style: normal; font-weight: 700; text-align: center;}} .wm-yes {{color: {c['up']};}} .wm-no {{color: {c['muted']};}}
    .wm-ask {{grid-column: 1 / -1;}} .wm-ask p {{color: {c['muted']}; font-size: var(--text); margin-top: .2rem !important;}} .wm .wm-now h1 {{font-size: var(--block-title); letter-spacing: -.01em;}}
    .wm .wm-find input {{position: static; opacity: 1; width: min(22rem, 100%); height: 2.75rem; pointer-events: auto; box-sizing: border-box; font: inherit; color: {c['ink']}; background: {c['surface']}; border: 1px solid {c['edge']}; border-radius: 10px; padding: 0 .9rem;}} .wm-find {{padding: .2rem 1.1rem .9rem;}} .wm-find input:focus-visible {{outline: 2px solid {c['accent']}; outline-offset: 1px;}}
    .wm-found:not(:empty) {{padding-bottom: .6rem;}} .wm-found > p {{padding: 0 1.1rem .8rem; color: {c['muted']};}} .wm-any tbody th {{width: auto;}}
    .wm-hero dt {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.15;}} .wm-hero dd {{font-size: var(--small); color: {c['hero_muted']}; line-height: 1.35;}}
    .wm-two {{display: grid; grid-template-columns: 1fr 1fr; gap: .75rem;}}
    .wm table {{width: 100%; border-collapse: collapse; margin: .4rem 0 0; font-size: var(--table);}} .wm :is(th, td) {{border: 0; text-align: right; padding: .42rem .45rem; white-space: nowrap;}}
    .wm thead th {{font-size: var(--small); font-weight: 400; color: {c['muted']}; white-space: normal; vertical-align: bottom; line-height: 1.2; min-width: 4.8rem;}}
    .wm tbody :is(th, td) {{border-top: 1px solid {c['line']};}} .wm tbody th {{font-weight: 500; max-width: 0; width: 60%; overflow: hidden; text-overflow: ellipsis;}}
    .wm :is(th, td):first-child {{text-align: left; padding-left: 1.1rem;}} .wm :is(th, td):last-child {{padding-right: 1.1rem;}}
    .wm-bar {{display: inline-block; position: relative; width: 3rem; height: .6rem; border-radius: 3px; background: {c['line']}; margin-right: .5rem; overflow: hidden;}}
    .wm-bar::before {{content: ""; position: absolute; inset: 0 auto 0 0; width: calc(var(--w) * 100%); background: {c['mark']};}} .wm-red::before {{background: {red};}}
    .wm-pill {{display: inline-block; font-weight: 500; border-radius: 6px; padding: .1rem .45rem; background: {c['panel']};}}
    .wm-up {{color: {c['up']}; background: color-mix(in srgb, {c['up']} 14%, transparent);}} .wm-dn {{color: {red}; background: color-mix(in srgb, {red} 14%, transparent);}}
    .wm thead th:last-child {{white-space: nowrap;}} .wm-own tr[hidden] {{display: none;}}
    .wm-more {{font: inherit; font-weight: 500; color: {c['ink']}; background: none; border: 0; padding: .5rem 1.1rem .7rem; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}}
    .wm-now {{{card} grid-column: 1 / -1; padding: 1.1rem 1.5rem;}} .wm .wm-now h1 {{color: {c['ink']}; margin: 0 0 .8rem !important;}} .wm-now > small {{display: block; font-size: var(--small); font-weight: 500; color: {c['muted']}; margin-bottom: .15rem;}} .wm-now > p {{color: {c['muted']}; font-size: var(--small); margin-top: .7rem !important;}}
    .wm-now ul {{list-style: none; margin: 0 !important; padding: 0 !important; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: .8rem 1.6rem;}}
    .wm-now li {{display: grid; grid-template-columns: 1fr auto; gap: .25rem .6rem; margin: 0 !important; font-size: var(--text);}} .wm-now span {{white-space: nowrap;}} .wm-now b {{font-weight: 600; white-space: nowrap;}} .wm-now .wm-u {{color: {c['up']};}} .wm-now .wm-d {{color: {red};}}
    .wm-now i {{grid-column: 1 / -1; height: 4px; border-radius: 2px; background: linear-gradient({c['ink']} 0 0) no-repeat 0 / calc(var(--w) * 100%) 100%, {c['line']};}}
    .wm-picks b {{white-space: nowrap;}}
    @media (max-width: 1180px) {{.wm-two {{grid-template-columns: minmax(0, 1fr);}}}}
    @media (max-width: 900px) {{
      .wm {{grid-template-columns: minmax(0, 1fr); gap: .6rem;}} .wm-main, .wm-event {{gap: .6rem;}}
      .wm-list {{background: none; border: 0; padding: 0; border-radius: 0;}} .wm-list > :is(h2, p) {{display: none;}}
      .wm-picks {{display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; margin-right: -1rem; padding: 1px 1rem 2px 0;}}
      .wm-picks label {{display: block; flex: none; border: 1px solid {c['edge']}; border-radius: 99px; padding: .4rem .85rem; background: {c['surface']}; font-size: var(--text);}} .wm-picks label > :not(b:first-of-type, input) {{display: none;}} .wm-picks b {{font-weight: 500;}}
      .wm-now {{padding: 1rem;}} .wm-now ul {{grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .7rem 1.1rem;}} .wm-now li {{font-size: var(--table); letter-spacing: -.01em;}} .wm-hero > .share-it + p {{padding-right: 6rem;}}
      .wm-hero {{padding: 1rem;}} .wm-hero h2 {{margin-top: .8rem !important;}} .wm-hero .share-it {{top: .8rem; right: .9rem;}} .wm-hero dl {{grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .8rem;}}
    }}
    @media (max-width: 640px) {{.wm-bar {{display: none;}} .wm thead th {{min-width: 3.7rem;}} .wm :is(th, td) {{padding-inline: .3rem;}} .wm :is(th, td):first-child, .wm-card > :is(h2, p) {{padding-left: .95rem;}} .wm :is(th, td):last-child {{padding-right: .95rem;}}}}
    </style>""")


def draw(colors):
    found = load()
    if not found or not found["events"]:
        with blocks.block("intro"):
            data.page_title(VIEW, "These numbers haven't been collected yet.")
            data.missing("fetch_reactions.py")
        return
    table, events, now = data.scan_table(), found["events"], ""
    if snapshot := today.latest():
        day, is_open = pd.Timestamp(market.session_date(snapshot)), market.is_open(snapshot, today.now())
        since = day.tz_localize(country_choice.current().zone).timestamp()
        if is_open or snapshot["state"] != "REGULAR":
            now = today_html(what_moves.moving(snapshot.get("board") or {}, place().events, since), place().events, is_open, day, market.priced_at(snapshot))
    draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    picks = "".join(
        research.radio("event", key, not number, f'<b>{place().events[key].label}</b><b>{signed(place().events[key], about["move"])}</b><span>{pd.Timestamp(about["last"]):%b} {pd.Timestamp(about["last"]).day}</span>'
                       f'<span>Right {max(part["held"] for part in about["lists"].values()):.0%}</span>')
        for number, (key, about) in enumerate(events.items()))
    shows = "".join(f'.wm:has([name="rs-event"][value="{key}"]:checked) .wm-event-{number} {{display: grid;}}' for number, key in enumerate(events))
    with st.container(key="what_moves"):
        st.html(
            f'<style>{shows}</style><div class="wm"><header class="wm-ask"><h1 class="page-title">When Something Big Moves, Which Stocks Move With It?</h1><p>They move on the same day, so this is no tip for tomorrow.</p></header><div class="wm-list"><h2>The Last Big Moves</h2><p>The newest big move first, and how often its better list was right in the past year.</p>'
            f'<div class="wm-picks" role="radiogroup" aria-label="Event">{picks}</div></div><div class="wm-main">'
            f'{"".join(event_html(number, key, about, found["stocks"], table) for number, (key, about) in enumerate(events.items()))}{any_html(found, table)}{own_html(found, table)}</div>{now}</div>')
        with st.expander("How This Page Works"):
            st.markdown((METHOD if country_choice.current() is countries.US else INDIAN_METHOD).format(day=f"{pd.Timestamp(found['through']):%B} {pd.Timestamp(found['through']).day}"))
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()


METHOD = f"""
- **A lead** is what a stock returned on a day less what the S&P 500 returned that day. So a stock can beat the market and still fall. Dividends are included, so a move can differ a little from other sites on the day of a dividend. Prices run through {{day}}.
- **How a list is made.** We take the days of the past five years with such a move, for the large companies worth $5 billion or more. The ten stocks with the steadiest lead before the past year are the list, and
  the past year then shows whether it went on being right. A list that was right less than {what_moves.HELD:.0%} of the time isn't shown.
  The average lead and how often a stock beat the market cover all five years, so also the days that the list was chosen with. The share of the past year is the fairer test.
- **Oil, gold, copper, the dollar and bitcoin** are measured with funds that follow them (USO, GLD, CPER, UUP and BITO), because these close at the same time as stocks. Bitcoin trades all night, so its move can look different elsewhere.
- **What it can't tell.** Past days say what was usual, not what comes next. The lead is on the same day, so somebody who hears of the move in the evening has missed it. Some lists had only a few such days in the past year.
  Companies that failed or were bought since are missing, and a move of oil or bitcoin isn't always the reason for a stock's move.
- **Today** shows how far each of them has come since the last close. Its line is full at the size of a big move below, in a direction that this page has a list for. A day joins the lists after the close.
- **Big moves** are oil 4%, bitcoin 6%, gold 2%, copper 2.5%, the dollar 0.7%, the 10-year rate 0.10 points, the fear gauge 20%, the S&P 500 1.5%, and funds of Chinese and Taiwanese stocks 3% and 2.5%.
"""
INDIAN_METHOD = f"""
- **A lead** is what a stock returned on a day less what the Nifty 50 returned that day. So a stock can beat the market and still fall. A stock's dividends are included and those of the index are not, so a move can differ a little from other sites. Prices run through {{day}}.
- **How a list is made.** We take the days of the past five years with such a move, for the companies worth ₹20,000 crore or more. The ten stocks with the steadiest lead before the past year are the list, and
  the past year then shows whether it went on being right. A list that was right less than {what_moves.HELD:.0%} of the time isn't shown, and neither is a kind of day without such a list. That is why days on which oil or US stocks jumped are missing, for example.
  The average lead and how often a stock beat the market cover all five years, so also the days that the list was chosen with. The share of the past year is the fairer test.
- **Gold** is a fund that holds gold in India, so its price is in rupees. **Copper** is a fund in New York. India's exchanges close before New York opens, so its move counts for the next trading day in India.
- **What it can't tell.** Past days say what was usual, not what comes next, and this is no advice to buy or sell. The lead is on the same day, so somebody who hears of the move in the evening has missed it. Some lists had only a few such days in the past year.
  Companies that failed or were bought since are missing, and a move of gold or copper isn't always the reason for a stock's move.
- **Today** shows how far each of them has come since the last close. Its line is full at the size of a big move below, in a direction that this page has a list for. A day joins the lists after the close.
- **Big moves** are the Nifty 50 1.5%, India's fear gauge 10%, gold 1.5%, copper 2.5%, oil 4%, the dollar 0.5% and the S&P 500 1.5%.
"""
