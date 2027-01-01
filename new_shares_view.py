"""The page New Share Risk: how likely a company is to sell many new shares, why, and how often the rating was right.

Only drawing happens here. new_shares.py has the rules, build_new_shares.py makes the private file with all companies, data/new_shares_model.json
says what happened to those rated in past years, and visitor_tools/new_shares.js answers in the visitor's browser.
"""

import gzip
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks
import logos
import new_shares
import tool_data as data
import tool_look

ROOT = Path(__file__).resolve().parent
FILE = ROOT / ".cache" / "new-shares" / "new-shares.json.gz"  # private: see build_new_shares.py
MODEL = ROOT / "data" / "new_shares_model.json"
TITLE = "New Share Risk"
LEAD = "What a company's new shares do to yours."
DRAWERS = 64
EXAMPLES = 5
MANY, MERGER, LONG = 1.25, 15, 36  # times as many shares to count as many, and as a merger into an empty company, and months of prices to follow one
CARDS = 8
NOTES = {"TSLA": ["Mostly stock for its CEO", "424M of its shares are pay that its CEO must still earn, and 286M came from the CEO's 2018 pay plan and can't be sold before 2028. Tesla doesn't count them in its earnings per share yet."]}  # sources in docs/new-shares.md. Only said while the reports still leave many shares out
UNCOUNTED = ["Not all count in its earnings per share", "Many of its shares aren't in its earnings per share, as with stock that is still to be earned or that a part of the company holds."]
SAVE = None  # fast_site/build.py puts in what saves the files and gives their address. The Streamlit site has none of this
_part = st.components.v2.component("offherd_new_shares", isolate_styles=False, js=(ROOT / "visitor_tools" / "new_shares.js").read_text())


def drawer(ticker):
    """The file a company is in. The same as in visitor_tools/new_shares.js."""
    number = 0
    for letter in ticker:
        number = (number * 31 + ord(letter)) % 65536
    return number % DRAWERS


def load():
    return json.loads(gzip.decompress(FILE.read_bytes())) if FILE.exists() else None


def months(companies):
    """Closes at each month's end and the newest price, without dividends.

    Without the stocks that merged shares since their last count and seem to have lost nearly everything in one month of the last year: there the merger may be counted twice."""
    closes = data.load("monthly_closes").copy()
    closes.index = pd.to_datetime(closes.index)
    today = pd.Timestamp.today().normalize()
    stocks = data.load("stocks").set_index("ticker")
    if closes.index[-1] < today:
        closes.loc[today] = stocks["price"].reindex(closes.columns)
    last = closes.tail(14).ffill()
    worst, counted = (last / last.shift()).min(), (stocks["marketCap"] / stocks["price"]).reindex(closes.columns)
    odd = [ticker for ticker in closes.columns if ticker in companies and worst[ticker] < .15 and counted[ticker] < companies[ticker]["shares"] / 2]
    return closes.drop(columns=odd)


def asked(sales):
    """The dollars a company registered to sell. The same as askedOf in visitor_tools/new_shares.js: a sale under a plan (424B) is part of the plan's sum, unless its plan is from an earlier year: then it may be the larger one."""
    total = lambda start: round(sum(amount or 0 for _, form, amount, _ in sales if form.startswith(start)))
    return max(total("S-"), total("424B"))


def main_reasons(why):
    """The two strongest reasons. Losses and cash that runs out are told with the same date, so only the first of them counts."""
    return [name for place, name in enumerate(why) if name not in ("cash", "losses") or not {"cash", "losses"} & set(why[:place])][:2]


def listed(saved):
    """[(ticker, name, level, market value, months of cash, growth, dollars it registered to sell in a year, last filing to sell, its one or two main reasons, private sales reported in a year, day of its newest report, what one share did in a year, a few words on shares that were given as pay)] of the stocks on this site, the largest first."""
    stocks = data.load("stocks").set_index("ticker")
    rows, closes = [], months(saved["companies"])
    for ticker, one in saved["companies"].items():
        if ticker in stocks.index:
            worth = stocks["marketCap"].get(ticker)
            rows.append([ticker, stocks["company"][ticker], one["level"], None if pd.isna(worth) else round(worth), one["months"], one["grown"], asked(one["sales"]), one["sales"][0][0] if one["sales"] else None, main_reasons(one["why"]), sum(form.startswith("8-K") for _, form, *_ in one["sales"]), one["end"], year_change(closes[ticker]) if ticker in closes else None, note(ticker, one)[0]])
    return sorted(rows, key=lambda row: -(row[3] or 0))


def note(ticker, one):
    """[in a few words, in full] on shares that the company itself doesn't count yet, or [None, None]."""
    return (NOTES.get(ticker) or UNCOUNTED) if one.get("uncounted") and (one["grown"] or 1) >= 1.05 else [None, None]


def year_change(prices, back=12):
    """What one share did over the last twelve months, 0.8 after a fall by a fifth."""
    prices = prices.dropna()
    return round(float(prices.iloc[-1] / prices.iloc[-1 - back]), 3) if len(prices) > back and prices.iloc[-1 - back] > 0 else None


def path(one, prices):
    """The whole company and one share month by month since the first share count, both 1 at the start: {"from": "2021-10-31", "to": ..., "company": [...], "share": [...]}.

    Prices and share counts are both as if today's splits had always been. Between two reports the count grows evenly, but one that more than doubled jumps on the day of the newer report. None without a year to show."""
    counts = [(pd.Timestamp(day), count) for day, count in one.get("quarters") or one["history"] if count]
    prices = prices.dropna()
    prices = prices[prices.index >= counts[0][0] - pd.Timedelta(days=16)]
    if len(counts) < 2 or len(prices) < 13 or prices.iloc[0] <= 0 or prices.index[0] > counts[-1][0]:
        return None

    def shares(day):
        before = [pair for pair in counts if pair[0] <= day]
        after = [pair for pair in counts if pair[0] > day]
        if not before or not after:
            return (before[-1] if before else after[0])[1]
        (start, had), (end, has) = before[-1], after[0]
        return had if has > 2 * had else had * (has / had) ** ((day - start) / (end - start))
    share = prices / prices.iloc[0]
    held = [shares(day) for day in prices.index]
    tidy = lambda value: float(f"{value:.3g}")
    return {"from": str(prices.index[0].date()), "to": str(prices.index[-1].date()), "company": [tidy(value * count / held[0]) for value, count in zip(share, held)], "share": [tidy(value) for value in share]}


def cards(rows, companies, first):
    """[[ticker, name, level, path, yearly counts]] of the page's start: the example, then the largest rated Very High with at least a quarter more shares, whatever came of them."""
    closes, out = months(companies), []
    for ticker, name, level, *_ in sorted(rows, key=lambda row: row[0] != first):
        one = companies[ticker]
        way = path(one, closes[ticker]) if ticker in closes and len(one["history"]) > 3 and one["history"][-1][0] >= one["end"] else None
        if ticker == first or level == 3 and way and MANY <= way["company"][-1] / way["share"][-1] < MERGER:
            out.append([ticker, name, level, way, one["history"]])
        if len(out) == CARDS:
            break
    return out


def what_followed(rows, companies):
    """Did one share gain where many new shares came? All rated companies with at least three years of prices and share counts, each once.

    {"many": [companies with a quarter more shares, of 100 those whose share gained], "few": the same of the others, "torn": with many, how many grew while one share fell,
     "fell" and "paid": [[ticker, company, share, times as many shares, since]] the largest that grew while one share fell by a tenth or more, and the largest whose share gained}"""
    closes, ways, seen = months(companies), [], set()
    for ticker, *_ in rows:
        one = companies[ticker]
        if one["cik"] in seen or ticker not in closes or one["history"][-1][0] < one["end"]:
            continue
        way = path(one, closes[ticker])
        if way and len(way["share"]) >= LONG:
            seen.add(one["cik"])
            ways.append([ticker, way["company"][-1], way["share"][-1], round(way["company"][-1] / way["share"][-1], 2), way["from"]])
    many, few = [way for way in ways if way[3] >= MANY], [way for way in ways if way[3] < MANY]
    gained = lambda some: [len(some), round(100 * sum(way[2] > 1 for way in some) / max(1, len(some)))]
    usual = [way for way in many if way[3] < MERGER and not companies[way[0]].get("uncounted")]  # not the mergers into an empty company
    return {"many": gained(many), "few": gained(few), "torn": sum(way[1] > 1 > way[2] for way in many),
            "fell": [way for way in usual if way[1] > 1 and way[2] < .9][:3], "paid": [way for way in usual if way[2] > 1.1][:2]}


def files(saved):
    """{name: content} of all the page's script asks for."""
    rows, closes = listed(saved), months(saved["companies"])
    out = {"index.json": rows, **{f"{number}.json": {} for number in range(DRAWERS)}}
    for ticker, *_ in rows:
        one = saved["companies"][ticker]
        out[f"{drawer(ticker)}.json"][ticker] = {name: value for name, value in one.items() if name != "quarters"} | {"path": path(one, closes[ticker]) if ticker in closes else None, "note": note(ticker, one)[1]}
    return out


def draw_style(c):
    red = c["tag_down"]
    st.html(f"""<style>
.ns a {{color: {c["link"]}; text-decoration: none;}} .ns a:hover {{text-decoration: underline;}} .ns :is(p, h2, h3, dl, dd, ul) {{margin: 0; padding: 0;}} .ns [hidden] {{display: none !important;}}
.ns h2 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3;}} .ns h3 {{font-size: var(--text); font-weight: 600; line-height: 1.4;}} .ns .logo {{flex: none; width: 1.9rem; height: 1.9rem; margin: 0;}} .ns-calm {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5;}}
.ns-tabs {{display: flex; gap: 2rem; margin: 0 0 1.2rem; border-bottom: 1px solid {c["line"]};}} .ns-tabs button {{min-height: 2.75rem; margin-bottom: -1px; padding: 0 .1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["muted"]}; background: none; border: 0; border-bottom: 2px solid transparent; cursor: pointer; white-space: nowrap;}} .ns-tabs [aria-selected=true] {{color: {c["ink"]}; border-color: {c["accent"]}; font-weight: 600;}} .ns {{scroll-margin-top: calc(var(--bar) + 1rem);}} .nr-two {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 2rem 3.5rem;}} .ns-who b u {{display: none;}} .ns-who b u {{margin-left: .2rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400; text-decoration: none;}} .ns-cause {{display: flex; align-items: baseline;}} .ns-cause i {{flex: none;}} .ns-cause small {{display: block; color: {c["muted"]}; font-size: var(--small); line-height: 1.3;}} .nr-years {{margin-top: 1.2rem; border-top: 1px solid {c["line"]};}} .nr-years td, .nr-years th {{padding-block: .42rem !important;}} .nr-how {{margin-top: .8rem; border-top: 1px solid {c["line"]};}} .nr-how ul {{columns: 2; column-gap: 3.5rem;}} .nr-how li {{break-inside: avoid;}}.ns-all + .ns-calm {{margin-left: .6rem;}}.ns-head button {{padding: 0; font: inherit; color: inherit; text-align: right; background: none; border: 0; cursor: pointer;}} .ns-head button::after {{content: " ↕";}} .ns-head button[aria-pressed] {{color: {c["ink"]}; font-weight: 600;}} .ns-head button[aria-pressed]::after {{content: " ↓";}} .nr-lead {{margin: .2rem 0 1.1rem !important; color: {c["muted"]}; line-height: 1.5;}} .nr-two .nr > h3 {{margin: 1.5rem 0 .2rem;}}
.ns-find {{position: relative; max-width: 34rem; scroll-margin-top: calc(var(--bar) + 1rem);}} .ns-ask {{display: flex; gap: .5rem;}}
.ns-ask input {{flex: 1; min-width: 0; height: 3rem; padding: 0 1rem; font: inherit; font-size: var(--text); color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .ns-ask input:focus {{outline: 2px solid {c["accent"]}; outline-offset: -1px;}}
.ns-ask button {{height: 3rem; padding: 0 1.3rem; font: inherit; font-weight: 600; color: {c["on_accent"]}; background: {c["accent"]}; border: 0; border-radius: 12px; cursor: pointer;}}
.ns-sug {{position: absolute; z-index: 5; top: 3.3rem; left: 0; right: 0; padding: .3rem; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .ns-sug button {{display: flex; align-items: center; gap: .6rem; width: 100%; min-height: 2.75rem; padding: 0 .6rem; font: inherit; font-size: var(--text); text-align: left; color: inherit; background: none; border: 0; border-radius: 8px; cursor: pointer;}} .ns-sug button:hover {{background: {c["tint"]};}} .ns-sug b {{font-weight: 500;}} .ns-sug small {{margin-left: auto; color: {c["muted"]}; font-size: var(--small);}}
.ns-own {{display: flex; align-items: center; gap: .4rem; margin: .8rem 0 0; overflow-x: auto; scrollbar-width: none;}} .ns-own > span {{flex: none; margin-right: .2rem; color: {c["muted"]}; font-size: var(--small);}} .ns-own button, .ns-pills button {{flex: none; display: inline-flex; align-items: center; gap: .45rem; min-height: 2.1rem; padding: .3rem .85rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 99px; cursor: pointer;}} .ns-own i {{width: .6rem; height: .6rem; border-radius: 50%;}}
.ns-tag {{display: inline-block; padding: .1rem .5rem; border-radius: 6px; font-size: var(--small); font-weight: 600; line-height: 1.5; white-space: nowrap;}}
.ns .ns-very {{background: {red}; color: {c["on_tag"]};}} .ns .ns-high {{background: color-mix(in srgb, {c["watch_mark"]} 45%, {red}); color: #111111;}} .ns .ns-some {{background: {c["watch_back"]}; color: {c["watch"]};}} .ns i.ns-some {{background: color-mix(in srgb, {c["watch_mark"]} 45%, {c["surface"]});}} .ns .ns-low {{background: {c["tag_up"]}; color: {c["on_tag"]};}}
.ns-card {{margin-top: 1.1rem; padding-top: 1.3rem; border-top: 1px solid {c["line"]};}} .ns-top {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 1.2rem 3.5rem;}}
.ns-name {{display: flex; align-items: center; gap: .75rem; font-size: var(--number) !important; font-weight: 700 !important; line-height: 1.15 !important;}} .ns-name .logo {{width: 2.75rem !important; height: 2.75rem !important;}} .ns-name small {{margin-left: .55rem; color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
 .ns-who em {{display: none; font-style: normal;}} .ns .ns-worth {{margin-left: -.4rem;}} .ns-fresh {{margin-top: .8rem !important; line-height: 1.5;}} .ns-fresh button {{padding: .2rem 0; font: inherit; font-weight: 600; color: inherit; background: none; border: 0; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}}

.ns-main {{font-size: var(--block-title); line-height: 1.45;}} .ns-main b {{font-weight: 700;}}
.ns-past .ns-main .less {{color: {red};}} .ns-past .ns-main .gain {{color: {c["up"]};}}
.ns-card > h3 + .ns-calm {{margin-bottom: .6rem;}} .ns-card > h3 {{margin: 1.6rem 0 .3rem;}} .ns-past dl {{margin: .5rem 0 .8rem;}} .ns-past .ns-facts > div {{grid-template-columns: 11rem minmax(0, 1fr);}} .ns-past .ns-facts dd {{grid-template-columns: 6rem minmax(0, 1fr);}} .ns-card > h3 small {{margin-left: .4rem; color: {c["muted"]}; font-size: var(--text); font-weight: 400;}} .ns-facts > div {{display: grid; grid-template-columns: 15rem minmax(0, 1fr); gap: .1rem 1.2rem; align-items: baseline; padding: .6rem 0; border-top: 1px solid {c["line"]};}} .ns-facts dt {{font-weight: 400;}} .ns-facts dt i {{display: inline-block; width: .65rem; height: .65rem; margin-right: .6rem; border-radius: 50%; background: {c["herd"]};}} .ns-facts dt .bad {{background: {red};}} .ns-facts dt .watch {{background: {c["watch_mark"]};}} .ns-facts dt .good {{background: {c["tag_up"]};}}
.ns-facts em {{font-style: normal; text-align: right; font-variant-numeric: tabular-nums;}} .ns-facts em small {{display: none;}} .ns-facts dd {{display: grid; grid-template-columns: 7.5rem minmax(0, 1fr); gap: 0 1rem; align-items: baseline;}} .ns-facts dd b {{font-size: var(--text); font-weight: 700; font-variant-numeric: tabular-nums;}} .ns-facts dd span {{color: {c["muted"]}; line-height: 1.45;}}
 .ns-sales {{border-top: 1px solid {c["line"]};}} .ns-sales summary {{display: flex; align-items: center; min-height: 2.75rem; font-weight: 600; cursor: pointer;}} .ns-sales ul {{list-style: none;}} :is(.ns-sales, .nr details) summary::after {{content: ""; flex: none; width: 7px; height: 7px; margin: -4px 0 0 .7rem; border: solid {c["muted"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} :is(.ns-sales, .nr details)[open] > summary::after {{transform: rotate(225deg); margin-top: 4px;}} .ns-sales li {{display: grid; grid-template-columns: 7rem minmax(0, 1fr) auto; gap: 0 1rem; margin: 0; padding: .45rem 0; border-top: 1px solid {c["line"]}; line-height: 1.4;}} .ns-sales li span:first-child {{color: {c["muted"]};}} .ns-sales a {{text-decoration: underline; text-underline-offset: 3px;}} .ns-sales p {{padding: .5rem 0;}} .ns-foot {{margin-top: .6rem !important; padding-top: .7rem !important; border-top: 1px solid {c["line"]};}}
 .ns-pills {{display: flex; gap: .4rem; margin: .8rem 0 1rem; overflow-x: auto; scrollbar-width: none;}} .ns-own [aria-current], .ns-pills [aria-pressed=true] {{border-color: {c["accent"]}; background: {c["tint"]};}}
.ns-row {{display: grid; grid-template-columns: minmax(0, 2.4fr) minmax(0, 2.6fr) minmax(0, 2fr) repeat(2, minmax(0, 1fr)) .6rem; gap: 0 1.1rem; align-items: center; width: 100%; min-height: 3.4rem; padding: .4rem 0; font: inherit; font-size: var(--table); text-align: right; color: inherit; background: none; border: 0; border-top: 1px solid {c["line"]}; cursor: pointer; font-variant-numeric: tabular-nums;}} .ns-row:not(.ns-head):hover {{background: {c["stripe"]};}} .ns-row > i {{width: .45rem; height: .45rem; border: solid {c["muted"]}; border-width: 1.5px 1.5px 0 0; transform: rotate(45deg);}} .ns-head {{min-height: 0; padding: 0 0 .45rem; border: 0; color: {c["muted"]}; font-size: var(--small); cursor: default;}} .ns-head > i {{visibility: hidden;}} .ns-row > .ns-cause {{text-align: left;}} .ns-cause i {{display: inline-block; width: .6rem; height: .6rem; margin-right: .5rem; border-radius: 50%;}} .ns-head span:first-child {{text-align: left;}}
.ns-who {{display: flex; align-items: center; gap: .7rem; min-width: 0; text-align: left;}} .ns-who b {{display: block; font-weight: 600; line-height: 1.3;}} .ns-who small {{display: flex; align-items: center; gap: .4rem; white-space: nowrap; color: {c["muted"]}; font-size: var(--small);}} .ns-red {{color: {red}; font-weight: 600;}}
.ns-all {{margin-top: .8rem; min-height: 2.75rem; padding: 0 1.1rem; font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 10px; cursor: pointer;}}
.nr :is(p, ul) {{margin: 0;}}
.nr table {{width: 100%; border-collapse: collapse; font-size: var(--table); font-variant-numeric: tabular-nums;}} .nr :is(th, td) {{padding: .5rem .4rem; border-top: 1px solid {c["line"]}; text-align: right; font-weight: 400;}} .nr th {{color: {c["muted"]}; font-size: var(--small); vertical-align: bottom; border: 0;}} .nr :is(th, td):first-child {{padding-left: 0; text-align: left;}} .nr td.nr-worst {{font-weight: 700;}}
.nr-note {{color: {c["muted"]}; font-size: var(--small);}}
.ns-lead {{margin: .2rem 0 0 !important; color: {c["muted"]}; line-height: 1.5;}}
.ns-title {{display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: .8rem 3.5rem; align-items: center; margin-bottom: 1.6rem;}} .ns-verdict small {{display: block; margin-bottom: .4rem; color: {c["muted"]}; font-size: var(--small);}} .ns-verdict ol {{display: grid; grid-template-columns: 1fr 1fr 1fr 1.35fr; gap: 4px; margin: 0 0 .5rem; padding: 0; list-style: none;}} .ns .ns-verdict li {{margin: 0; padding: .3rem 0; border-radius: 8px; text-align: center; line-height: 1.4; white-space: nowrap;}} .ns .ns-verdict li:not([class]) {{background: {c["tint"]}; color: {c["muted"]};}} .ns-verdict li[aria-current] {{font-weight: 700;}}
.ns-since {{color: {c["muted"]};}} .ns-pair {{display: grid; grid-template-columns: auto auto; justify-content: start; gap: 0 2.6rem; margin: .3rem 0 .8rem;}} .ns-pair small {{display: flex; align-items: center; gap: .45rem; font-size: var(--text); font-weight: 500;}} .ns-pair small i {{width: 1.1rem; height: 4px; border-radius: 2px; background: currentColor;}} .ns-pair .whole {{background: {c["muted"]};}} .ns-pair b {{font-size: var(--number); font-weight: 700; line-height: 1.25; letter-spacing: -.02em; font-variant-numeric: tabular-nums;}} .ns-pair .less :is(b, i) {{color: {red};}} .ns-pair .gain :is(b, i) {{color: {c["up"]};}}
.ns-chart {{position: relative; height: 15rem;}} .ns-chart, .ns-axis {{padding-right: 3.2rem;}} .ns-chart svg {{display: block; width: 100%; height: 100%; overflow: visible;}} .ns-chart :is(path, line) {{fill: none; stroke-width: 2.5px; vector-effect: non-scaling-stroke; stroke-linejoin: round;}} .ns-chart line {{stroke: {c["edge"]}; stroke-width: 1px; stroke-dasharray: 4 4;}} .ns-chart .whole {{stroke: {c["muted"]};}} .ns-chart.less .one {{stroke: {red}; stroke-width: 3.5px;}} .ns-chart.gain .one {{stroke: {c["up"]}; stroke-width: 3.5px;}} .ns-chart .gap {{stroke: none; fill: {c["tint"]};}} .ns-chart .lost {{fill: color-mix(in srgb, {red} 13%, transparent);}} .ns-chart .won {{fill: color-mix(in srgb, {c["up"]} 16%, transparent);}} .ns-chart .start {{position: absolute; right: 0; transform: translateY(-50%); color: {c["muted"]}; font-size: var(--small);}} .ns-axis {{display: flex; justify-content: space-between; margin: .3rem 0 .8rem; padding-top: .3rem; border-top: 1px solid {c["edge"]}; color: {c["muted"]}; font-size: var(--small);}}
.ns .ns-axis {{position: relative;}} .ns-axis .year {{position: absolute; transform: translateX(-50%);}}
.ns-who s {{text-decoration: none;}} .ns-up {{color: {c["up"]}; font-weight: 600;}} .ns-sales > h3 {{margin: 1.4rem 0 .4rem;}}
.nr-title {{font-size: var(--number) !important; font-weight: 700 !important;}} .nr-two h3 {{margin-top: 1.7rem !important; font-size: var(--block-title) !important;}} .nr-two > div > .nr:first-child {{margin-top: .4rem;}} .nr-two > .nr > h3:first-child {{margin-top: 0 !important;}} .nr-three {{display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem;}} .nr-three strong {{display: block; font-weight: 700; font-size: var(--number); line-height: 1.25; font-variant-numeric: tabular-nums;}} .nr-three span {{color: {c["ink"]}; line-height: 1.35; display: block;}} .nr-largest td > div {{display: flex; align-items: center; gap: .7rem;}} .nr-largest td:nth-child(2) {{white-space: nowrap;}} .nr-largest td b {{font-weight: 600;}} .nr-largest small {{display: block; color: {c["muted"]}; font-size: var(--small);}} .nr-largest:not(.every) tr:nth-child(n+7) {{display: none;}} .ns .nr-all {{margin-top: .7rem;}} .nr-none {{display: grid; place-items: center; border-radius: 6px; background: {c["tint"]}; color: {c["muted"]}; font-style: normal; font-weight: 600;}} .nr-largest .logo, .nr-none {{flex: none; width: 1.7rem; height: 1.7rem; margin: 0;}} .nr-up {{color: {c["up"]};}} .nr-down {{color: {red};}} .nr-years h3 {{margin: 1rem 0 .2rem;}}
.nr details summary {{min-height: 2.75rem; display: flex; align-items: center; font-weight: 600; cursor: pointer;}} .nr details li {{margin: 0 0 .5rem; line-height: 1.5;}}
.ns-by {{display: none;}} .ns-case > h2 {{margin-bottom: 1.2rem; font-size: var(--number); font-weight: 700; line-height: 1.25; letter-spacing: -.01em; text-wrap: balance;}} .ns-case h2 .less {{color: {red};}} .ns-case h2 .gain {{color: {c["up"]};}}
.ns-hero {{--right: 8.5rem; --low: 30%; position: relative; height: 21rem; margin-right: var(--right);}} .ns-hero svg {{position: absolute; inset: 0 0 var(--low); width: 100%; height: calc(100% - var(--low)); overflow: visible;}} .ns-hero :is(path, line) {{fill: none; stroke-width: 3px; vector-effect: non-scaling-stroke; stroke-linejoin: round;}} .ns-hero line {{stroke: {c["edge"]}; stroke-width: 1px; stroke-dasharray: 4 4;}} .ns-hero .whole {{stroke: {c["ink"]};}} .ns-hero .under {{stroke: none; fill: {c["tint"]};}} .ns-hero .gap {{stroke: none; fill: {c["tint"]};}} .ns-hero .lost {{fill: color-mix(in srgb, {red} 28%, transparent);}} .ns-hero .won {{fill: color-mix(in srgb, {c["up"]} 28%, transparent);}} .ns-hero.less .one {{stroke: {red}; stroke-width: 4px;}} .ns-hero.gain .one {{stroke: {c["up"]}; stroke-width: 4px;}}
.ns-hero .end {{position: absolute; left: calc(100% + .8rem); width: calc(var(--right) - .8rem); transform: translateY(-50%); font-size: var(--small); font-weight: 500; line-height: 1.25; white-space: nowrap;}} .ns-hero .end b {{display: block; font-size: var(--number); font-weight: 700; line-height: 1.15; letter-spacing: -.02em; font-variant-numeric: tabular-nums;}} .ns-hero.less .end + .end {{color: {red};}} .ns-hero.gain .end + .end {{color: {c["up"]};}} .ns-hero .start {{position: absolute; left: .4rem; padding-top: .7rem; color: {c["muted"]}; font-size: var(--small);}}
.ns-hero .count {{position: absolute; bottom: 0; width: 8%; transform: translateX(-50%); background: {c["watch_mark"]}; border-radius: 4px 4px 0 0; opacity: .5;}} .ns-hero .count + .much {{opacity: 1;}} .ns-hero .count:last-of-type {{opacity: 1;}} .ns-hero .much {{position: absolute; transform: translate(-50%, 0); font-size: var(--small); font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums;}} .ns-when {{position: relative; height: 1.7rem; margin-right: 8.5rem; padding-top: .3rem; border-top: 1px solid {c["edge"]}; color: {c["muted"]}; font-size: var(--small);}} .ns-when span {{position: absolute; transform: translateX(-50%); white-space: nowrap;}}
.ns-told {{display: flex; align-items: center; justify-content: space-between; gap: .8rem 2rem; margin: .9rem 0 1.5rem;}} .ns-told .ns-all {{flex: none; margin: 0;}} .ns-told .ns-main b {{white-space: nowrap;}} .ns-key {{display: inline-block; width: .8rem; height: .8rem; margin-right: .4rem; border-radius: 3px; vertical-align: -.05rem; background: {c["watch_mark"]};}}
.ns-cards {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .8rem; margin: .7rem 0 1.4rem;}} .ns-cards button {{display: grid; grid-template-columns: minmax(0, 1fr) 5.2rem; gap: .1rem .6rem; align-items: end; padding: .8rem .9rem; font: inherit; text-align: left; color: inherit; background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 12px; cursor: pointer;}} .ns-cards button:hover {{background: {c["stripe"]};}} .ns-cards [aria-pressed=true] {{background: {c["tint"]}; outline: 2px solid {c["accent"]}; outline-offset: -2px;}} .ns-cards .who {{grid-column: 1 / -1; display: flex; align-items: center; gap: .5rem; margin-bottom: .5rem; font-weight: 600; white-space: nowrap; overflow: hidden;}} .ns-cards .who s {{overflow: hidden; text-overflow: ellipsis; text-decoration: none;}} .ns-cards .logo {{width: 1.6rem; height: 1.6rem;}} .ns-cards b {{font-size: var(--number); font-weight: 700; line-height: 1.15; letter-spacing: -.02em; font-variant-numeric: tabular-nums;}} .ns-cards small {{grid-column: 1; color: {c["muted"]}; font-size: var(--small); white-space: nowrap;}} .ns-cards .less {{color: {red};}} .ns-cards .gain {{color: {c["up"]};}} .ns-cards .bars {{grid-row: 2 / 4; grid-column: 2; display: flex; align-items: end; gap: 3px; height: 3.2rem;}} .ns-cards .bars i, .ns-grew i {{flex: 1; border-radius: 2px 2px 0 0; background: {c["watch_mark"]}; opacity: .5;}} .ns-cards .bars i:last-child {{opacity: 1;}}
.ns-grew {{display: grid; grid-template-columns: minmax(0, 1fr) 5.8rem; align-items: center; gap: .3rem; white-space: nowrap;}} .ns-grew span {{display: flex; height: 1rem;}} .ns .ns-grew i {{flex: none; border-radius: 3px 0 0 3px; opacity: .4;}} .ns .ns-grew i + i {{border-radius: 0 3px 3px 0; opacity: 1;}} .ns-find2 {{display: flex; gap: .5rem; max-width: 34rem; margin-bottom: 1.3rem;}} .ns-find2 button {{height: 3rem; padding: 0 1.3rem; font: inherit; font-weight: 600; color: {c["on_accent"]}; background: {c["accent"]}; border: 0; border-radius: 12px; cursor: pointer;}} .ns-followed {{margin-top: 1.4rem; padding-top: 1.4rem; border-top: 1px solid {c["line"]};}} .ns-yours {{padding-bottom: 1.5rem;}} .ns-yours + .ns-after {{padding-top: 1.5rem; border-top: 1px solid {c["line"]};}} .ns-after {{padding-bottom: 1rem;}}
.ns-slice ol {{display: grid; gap: .55rem; margin: .9rem 0 .8rem; padding: 0; list-style: none;}} .ns .ns-slice li {{display: grid; grid-template-columns: 4.6rem minmax(0, 1fr) 3.6rem; align-items: center; gap: .6rem; margin: 0; color: {c["muted"]}; font-variant-numeric: tabular-nums;}} .ns-slice li span:nth-child(2) {{display: flex; align-items: center; gap: .5rem;}} .ns-slice li i {{height: 1.5rem; border-radius: 4px; background: {c["herd"]}; opacity: .5;}} .ns-slice li b {{text-align: right; font-weight: 500;}} .ns-slice [aria-current] {{color: {c["ink"]} !important;}} .ns-slice [aria-current] i {{opacity: 1;}} .ns-slice [aria-current] b {{font-weight: 700;}} .ns-slice h3 {{font-size: var(--block-title);}} .ns .ns-slice .ns-main {{margin-top: .7rem;}} .ns-slice li span {{white-space: nowrap;}} .ns-back {{margin: -.5rem 0 .6rem; min-height: 2.5rem; padding: 0; font: inherit; font-size: var(--text); font-weight: 500; color: {c["link"]}; background: none; border: 0; cursor: pointer;}} .ns-cases small {{white-space: nowrap;}} .ns-top.alone {{grid-template-columns: minmax(0, 1fr);}} .ns-jump {{width: 100%; min-height: 2.75rem; margin-bottom: 1.3rem; padding: .5rem .9rem; font: inherit; text-align: left; color: inherit; background: {c["tint"]}; border: 0; border-radius: 10px; cursor: pointer;}} .ns-jump u {{text-underline-offset: 3px; font-weight: 600;}}
.ns-yard {{margin: .9rem 0 .4rem;}} .ns-yard > :is(button, .ns-yhead) {{display: grid; grid-template-columns: minmax(0, 2.4fr) repeat(3, minmax(0, 1fr)) 8rem; gap: 0 1.2rem; align-items: center; width: 100%; min-height: 3.3rem; padding: .35rem 0; font: inherit; font-size: var(--table); text-align: right; color: inherit; background: none; border: 0; border-top: 1px solid {c["line"]}; cursor: pointer; font-variant-numeric: tabular-nums;}} .ns-yard > .ns-yhead {{min-height: 0; border: 0; color: {c["muted"]}; font-size: var(--small); cursor: default;}} .ns-yhead span:first-child {{text-align: left;}} .ns-yard > button:hover {{background: {c["stripe"]};}} .ns-yard .ns-tag {{justify-self: end;}} .ns-yard .ns-kept {{font-weight: 700;}} .ns-cases > :is(button, .ns-yhead) {{grid-template-columns: minmax(0, 2.4fr) repeat(3, minmax(0, 1fr));}} .ns-cases h3 {{padding: .8rem 0 .4rem;}}
.ns-search {{scroll-margin-top: calc(var(--bar) + 1rem); width: 100%; min-width: 0; height: 3rem; padding: 0 1rem; font: inherit; font-size: var(--text); color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}} .ns-search:focus {{outline: 2px solid {c["accent"]}; outline-offset: -1px;}}
.nr-bars {{display: grid; margin: .3rem 0 1rem;}} .nr-bars > div {{display: grid; grid-template-columns: 5.6rem minmax(0, 1fr) minmax(0, 1fr) 6rem; gap: 0 1.6rem; align-items: center; min-height: 3rem; border-top: 1px solid {c["line"]};}} .nr-bars .nr-heads {{min-height: 2.2rem; border: 0; color: {c["muted"]}; font-size: var(--small);}} .nr-bars b {{font-weight: 600;}} .nr-bars div:not(.nr-heads) > span {{display: flex; align-items: center; gap: .6rem;}} .nr-bars i {{width: var(--part); height: 26px; min-width: 3px; border-radius: 5px;}} .nr-bars strong {{font-size: var(--block-title); font-weight: 700; font-variant-numeric: tabular-nums;}} .nr-bars em {{font-style: normal; text-align: right; font-variant-numeric: tabular-nums;}} .nr-missing {{margin-top: .6rem;}}
@media (max-width: 900px) {{
  .ns-top {{grid-template-columns: minmax(0, 1fr); grid-template-rows: none;}} .ns-own button, .ns-pills button {{min-height: 2.75rem;}} .ns-own, .ns-pills {{margin-right: -1rem; padding-right: 1rem;}} .ns-pills, .ns-own {{mask-image: linear-gradient(to right, #000 88%, transparent);}} .ns-card {{margin-top: .8rem; padding-top: 1rem;}} .ns-top {{gap: 1rem;}} .ns-who > span {{min-width: 0;}} .ns-who b {{display: flex; align-items: baseline;}} .ns-who b s {{overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}} .nr-largest td b {{white-space: nowrap;}} .nr-largest td > div {{gap: .5rem;}} .nr-largest :is(th, td) {{padding-inline: .2rem !important;}} .nr-largest :is(th, td):first-child {{padding-left: 0 !important;}} .nr-largest :is(th, td):last-child {{padding-right: 0 !important;}} .nr-two > * {{min-width: 0;}} .nr-largest:not(.every) tr:nth-child(n+6) {{display: none;}} .ns .nr-all {{margin-bottom: .6rem;}} .nr .nr-largest td {{padding-block: .4rem;}}
  .ns .ns-facts > div {{grid-template-columns: minmax(0, 1fr) auto;}} .ns-facts dd {{display: contents;}} .ns-facts dd span {{grid-row: 2; grid-column: 1; padding-left: 1.25rem; font-size: var(--small);}} .ns-facts dd em {{grid-row: 2; grid-column: 2; color: {c["muted"]}; font-size: var(--small);}} .ns-facts em b {{color: {c["ink"]}; font-size: var(--small);}} .ns-facts > div {{padding: .5rem 0;}} .ns-sales li {{grid-template-columns: minmax(0, 1fr) auto;}} .ns-sales li span:nth-child(2) {{grid-column: 1 / -1; grid-row: 2;}}
  .ns-one {{display: flex; flex-direction: column;}} .ns-try .ns-own {{order: 2; margin-top: 1.2rem;}} .ns-tabs {{justify-content: space-between; gap: .4rem; margin-bottom: 1rem;}} .nr-two {{grid-template-columns: minmax(0, 1fr);}} .nr-how ul {{columns: 1;}} .ns-facts dd b {{text-align: right;}} .ns-who small > :not(em) {{display: none;}} .ns .ns-worth {{display: none;}}
  .ns-head {{display: flex; justify-content: flex-end; gap: 1.2rem; min-height: 2.75rem; padding: 0;}} .ns-head > :not(button, .ns-by) {{display: none;}} .ns-head .ns-by {{display: block; margin-right: auto;}} .ns .ns-pills {{margin-bottom: .2rem;}} .ns-pills button {{padding-inline: .7rem;}}.ns-head button {{min-height: 2.75rem; white-space: nowrap;}} .ns-head [data-sort="4"] {{display: none;}} .nr .nr-largest td + td + td {{padding-left: .6rem !important;}} .ns .ns-row > .ns-who > span {{flex: 1;}} .ns-row {{grid-template-columns: minmax(0, 1fr) auto; gap: 0 .8rem; padding: .55rem 0;}} .ns-row > :is(i, .ns-cause, [data-name="Cash until"]) {{display: none;}} .ns-row > [data-name] {{grid-column: 2; align-self: end; font-size: var(--small);}} .ns-row > .ns-one-year + span {{align-self: start;}} .ns-row > .ns-one-year:empty {{display: none;}} .ns-row > .ns-who {{grid-row: 1 / 3;}} .ns-who small {{white-space: normal;}} .ns-row > [data-name="New shares"]::after {{content: " shares";}} .ns-row > [data-name="One share"]::after {{content: " price"; font-weight: 400;}} .ns-pair b {{font-size: var(--number);}} .ns-chart {{height: 10.5rem;}} .ns-card {{display: flex; flex-direction: column;}} .ns-card > .ns-top {{display: contents;}}.ns-foot {{order: 4;}} .ns-title {{grid-template-columns: minmax(0, 1fr); margin-bottom: 1rem; gap: .8rem;}}.nr .nr-largest {{table-layout: fixed;}} .nr-largest th:nth-child(2) {{width: 4.4rem;}} .nr-largest th:nth-child(3) {{width: 5rem;}} .nr-largest td b {{display: block; overflow: hidden; text-overflow: ellipsis;}} .nr-largest td span {{min-width: 0;}}   .nr-three strong {{font-size: var(--number);}} .nr-three span {{font-size: var(--small);}}.ns-who em {{display: inline; color: {c["ink"]};}} 

  .ns-slice {{order: 1; margin-top: 1rem;}} .ns-hero {{--right: 5.3rem; height: 15rem;}} .ns-when {{margin-right: 5.3rem;}} .ns-hero .end {{left: calc(100% + .5rem);}} .ns-hero .end b {{font-size: var(--block-title);}} .ns-hero .count {{width: 11%;}} .ns-hero .much:not(.edge) {{display: none;}} .ns-told {{flex-direction: column; align-items: flex-start;}} .ns-cards {{grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;}} .ns-cards button {{grid-template-columns: minmax(0, 1fr) 2.9rem; padding: .7rem;}} .ns-cards .who {{white-space: normal; line-height: 1.25; height: 2.5em;}} .ns-cards .who s {{display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;}} .ns-cards b {{font-size: var(--block-title);}} .ns-cards .bars {{gap: 2px; height: 2.4rem;}} .ns-grew {{display: block;}} .ns-grew span {{display: none;}} .ns-yard:not(.ns-cases) > :is(button, .ns-yhead) {{grid-template-columns: minmax(0, 1fr) 4rem 6.2rem; gap: 0 .6rem;}} .ns-yard:not(.ns-cases) > * > span:is(:nth-child(2), :nth-child(4)) {{display: none;}} .ns-cases > :is(button, .ns-yhead) {{grid-template-columns: minmax(0, 1fr) repeat(3, 3.3rem); gap: 0 .4rem; font-size: var(--small);}} .ns-cases b {{font-size: var(--text);}} .ns-slice li {{grid-template-columns: 4.9rem minmax(0, 1fr) 3rem !important; gap: .4rem !important; font-size: var(--small);}} .ns-back {{align-self: flex-start; min-height: 2.75rem;}} .ns-yard .ns-who {{gap: .5rem;}} .ns-after button[data-more] {{display: none;}}
  .nr-bars > div {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .25rem .8rem; padding: .7rem 0;}} .nr-bars b {{grid-column: 1;}} .nr-bars .nr-heads {{display: none;}} .nr-bars em {{grid-row: 1; grid-column: 2; color: {c["muted"]}; font-size: var(--small);}} .nr-bars em::after {{content: " after 3 years";}} .nr-bars div > span::after {{content: none;}} .nr-bars div:not(.nr-heads) > span {{flex-wrap: wrap; gap: 0 .5rem;}} .nr-bars div:not(.nr-heads) > span::before {{content: attr(data-name); flex: 0 0 100%; color: {c["muted"]}; font-size: var(--small);}} .nr-bars i {{width: calc(var(--part) * .8); height: 18px;}} .nr-missing td:first-child {{white-space: nowrap;}} .nr-missing :is(th, td) {{padding-inline: .2rem !important;}}
}}
@media (max-width: 380px) {{ .ns-tabs {{gap: 0;}} .ns-tabs button {{padding: 0 .1rem; font-size: var(--small);}} .ns-pair {{column-gap: 1.4rem;}} }}
</style>""")


def examples(rows, companies):
    """The stocks to try for a visitor without any here: the two largest rated Very High whose company grew while one share fell, then the largest of each other rating."""
    closes, out = months(companies), []
    for level, many in ((3, 2), (2, 1), (1, 1), (0, 1)):
        found = []
        for ticker, *_ in (row for row in rows if row[2] == level):
            one = companies[ticker]
            way = path(one, closes[ticker]) if len(one["history"]) > 3 and one["history"][-1][0] >= one["end"] and ticker in closes else None
            if way and (level < 3 or way["share"][-1] < .9 and 1.1 < way["company"][-1] < 12 * way["share"][-1]):
                found.append(ticker)
            if len(found) == many:
                break
        out += found
    return out


def share(value):
    """53%, and one digit more for small ones."""
    return f"{value:.0%}" if value >= .095 else f"{value:.1%}"


def years_html(record):
    """The same for each year, so that weak years show too."""
    head = "".join(f"<th>{name}</th>" for name in reversed(new_shares.LEVELS))
    worst = {level: min(one["shares"][level] for one in record["years"]) if level == 3 else None for level in range(4)}
    rows = "".join(f'<tr><td>{one["year"]}</td>' + "".join(f'<td{' class="nr-worst"' if one["shares"][level] == worst[level] else ""}>{share(one["shares"][level])}</td>' for level in (3, 2, 1, 0)) + "</tr>" for one in reversed(record["years"]))
    return f'<table><thead><tr><th>Rated in</th>{head}</tr></thead><tbody>{rows}</tbody></table><p class="nr-note">Bold: our weakest year for Very High.</p>'


def money_html(record, c):
    """Beside each rating: how many added many shares, and what $1,000 became after one and after three years."""
    money, paint = record["money"], (c["tag_up"], f"color-mix(in srgb, {c['watch_mark']} 45%, {c['surface']})", f"color-mix(in srgb, {c['watch_mark']} 45%, {c['tag_down']})", c["tag_down"])
    bar = lambda part, color: f'<i style="--part: {part * 66:.1f}%; background: {color}"></i>'
    rows = "".join(
        f'<div><b>{name}</b><span data-name="Had 25% more shares">{bar(one["share"], color)}<strong>{share(one["share"])}</strong></span><span data-name="$1,000 became">{bar(value / max(money["middle"]), color)}<strong>${value:,}</strong></span><em>${three:,}</em></div>'
        for name, value, three, color, one in zip(new_shares.LEVELS, money["middle"], money["three"], paint, record["levels"]))
    return f'<div class="nr nr-bars"><div class="nr-heads"><span>Rated</span><span>Had 25% More Shares a Year Later</span><span>$1,000 Became, After a Year</span><em>After 3 Years</em></div>{rows}</div>'


def missing_html(money):
    """How many cases have no result, and how far those could move the result."""
    rows = "".join(f"<tr><td>{name}</td><td>{gone}%</td><td>${low:,}</td><td>${middle:,}</td><td>${high:,}</td></tr>" for name, gone, low, middle, high in zip(new_shares.LEVELS, money["missing"], money["least"], money["middle"], money["most"]))
    return (f'<h3>Results We Don\'t Have</h3><p class="nr-lead">For {money["missing"][3]} of 100 rated Very High there is no price, or the company is gone. If most of them did very well, Very High would look fine. But only {money["beat"]} of 100 we can follow did better than a usual Low company, and it would take {money["needed"]} of 100 of the missing.</p><details><summary>The Worst and Best They Could Do</summary><p class="nr-lead">What $1,000 became if the missing ones went as badly or as well as possible:</p>'
            f'<table class="nr-missing"><thead><tr><th>Rated</th><th>Missing</th><th>At Worst</th><th>As Known</th><th>At Best</th></tr></thead><tbody>{rows}</tbody></table></details>')


def grew_html(grew):
    """How often the whole company was worth more a year after Very High, and how often one share was."""
    return f'<div class="nr-three"><div><strong>{grew["company"]} of 100</strong><span>times the whole company was worth more</span></div><div class="nr-down"><strong>{grew["share"]} of 100</strong><span>times one share was worth more</span></div></div>'


def largest_html(money):
    """The largest company rated Very High in each year, picked by size alone, so that good and bad results both show."""
    rows, root = "", SAVE().split("/newshares/")[0]
    for name, ticker, year, grown, left, note in reversed(money["largest"]):
        sold = "Unknown" if grown is None else f"+{(grown - 1) * 100:.2g}%" if grown < 2 else f"+{grown - 1:.0%}"
        end = f'<b class="{"nr-up" if left > 1000 else "nr-down"}">${left:,}</b>' if left else ""
        rows += f'<tr><td><div>{logos.picture(ticker, root) if ticker else f'<i class="nr-none">{name[0]}</i>'}<span><b>{html.escape(name)}</b><small>June {year}</small></span></div></td><td>{sold}</td><td>{end}{f"<b class='nr-down'>{note}</b>" if note else ""}</td></tr>'
    return f'<table class="nr-largest"><thead><tr><th>Company</th><th>New Shares</th><th>$1,000 Became</th></tr></thead><tbody>{rows}</tbody></table><button class="ns-all nr-all">Show All {len(money["largest"])}</button><p class="nr-note">Nuverra was already in bankruptcy when rated, Nikola went bankrupt in February 2025. The $160 is from Nikola\'s reports, as we have no price.</p>'


def money_years(money):
    head = "".join(f"<th>{name}</th>" for name in reversed(new_shares.LEVELS))
    rows = "".join(f"<tr><td>June {year}</td>" + "".join(f"<td>${value:,}</td>" for value in reversed(values)) + "</tr>" for year, *values in reversed(money["years"]))
    return f"<table><thead><tr><th>Rated in</th>{head}</tr></thead><tbody>{rows}</tbody></table>"


def whole_record(record, c):
    """The part Does It Work: how often the rating would have been right, what became of the money, what is missing, the largest company of each year, and how it is made."""
    money, small = record["money"], record["money"]["small"]
    return (f'<h2 class="nr-title">Rated Very High, $1,000 Became ${money["middle"][3]:,} in a Year</h2><p class="nr-lead">That is the middle case of the {100 - money["missing"][3]} in 100 we can follow. {money["halved"][3]} of 100 of them lost half or more. Very High did worse than Low in all {len(money["years"])} years.</p>{money_html(record, c)}'
            f'<div class="nr-two"><div class="nr"><h3>The Company Can Grow While You Lose</h3><p class="nr-lead">A year after a Very High rating:</p>{grew_html(money["grew"])}'
            f'<h3>It Isn\'t Only Their Size</h3><p class="nr-lead">Among companies with under ${small["under"]} million of assets, the middle result for $1,000 was ${small["middle"][0]:,} rated Low and ${small["middle"][3]:,} rated Very High.</p>{missing_html(money)}</div>'
            f'<div class="nr"><h3>The Largest One Rated Very High Each June</h3><p class="nr-lead">Picked by size alone, so our misses show too.</p>{largest_html(money)}</div></div>'
            f'<div class="ns-followed"></div><div class="nr nr-years"><details><summary>Each Year</summary><h3>What $1,000 Became</h3>{money_years(money)}<h3>How Many Added 25% More Shares</h3>{years_html(record)}</details></div>'
            f'<div class="nr nr-how"><details><summary>How This Works and What It Leaves Out</summary><ul>{"".join(f"<li>{line}</li>" for line in rules(record))}</ul></details></div>')


def draw_page(c):
    saved = load() if SAVE else None
    if saved is None:
        data.page_title(TITLE, LEAD)
        st.info("This page is only on bullarrow.com.")
        return
    model = json.loads(MODEL.read_text())
    record, rows = model["record"], listed(saved)
    lead = examples(rows, saved["companies"])
    draw_style(c)
    tool_look.draw_styles(c)
    tool_look.head(TITLE, LEAD, grows="shares")
    with blocks.block("new_shares"):
        _part(key="new_shares", data={"folder": SAVE(), "made": saved["made"], "rates": record["levels"], "money": record["money"], "span": record["span"], "signs": record["signs"], "lead": lead, "cards": cards(rows, saved["companies"], lead[0]), "followed": what_followed(rows, saved["companies"]), "record": whole_record(record, c)})


def rules(record):
    return [
        "We read each company's yearly and quarterly reports and its list of filings at the SEC. No share prices and no opinions go into the rating. Only what a company filed to sell is compared with its market value.",
        "The rating weighs its cash and losses, how many shares it sold in the past two years, its filings to sell, what warrants and loans could still add, and reverse splits.",
        f"The weights were learned from {record['learned']} and not changed since. All results here are from later years: {sum(one['cases'] for one in record['levels']):,} ratings, two a year for each company.",
        "What a company filed to sell can include shares that earlier buyers sell on, and bonds.",
        "Splits are taken out, so ten shares merged into one don't count as fewer.",
        "Companies that were bought, went bankrupt or stopped reporting within the year have no later count, so they aren't in the results.",
        "The ratings of past years were worked out in 2026 with only what had been filed by then. We didn't publish them at the time.",
        f"What $1,000 became: {record['money']['cases']:,} ratings of each June from 2017 to 2025, without dividends. Where our site has no price, mostly for companies that are gone, we used the market value and share count in their yearly reports. Checked against real prices, that is close on average but not exact for one company.",
        "The new shares aren't the only cause of a fall. Companies that need money are often in trouble, and the money they raise can also save them. Past results don't say what will happen next.",
        "New shares also come from takeovers that are paid in shares, and from loans that turn into shares. We can't tell these apart.",
        "Left out: banks, insurers, real estate, funds, foreign companies with other reports, companies with less than $5 million of assets, and those whose share count we can't read safely.",
    ]
