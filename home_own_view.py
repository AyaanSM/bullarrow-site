"""What changed in the visitor's own stocks on Home: a tile for each with its label, and the change behind the label of the one pressed.

home_page/home.js draws both the example and the visitor's own list. fast_site/site.js asks the server for the latter (fast_site/own_changes.js).
Where there is no such server, EXAMPLE stays None and Home keeps the plain list of landing_view.draw_changes.
"""

import html
import json

import my_stocks_view

EXAMPLE = None  # [{"t": ticker, "n": name, "s": its label, "e": its changes}], from fast_site/build.py, and in live.py from live.json
TITLE = "What Changed in Your Stocks"
SHOWN = 4
LABELS = ("W", "B", "M")  # worse, better, mixed


def example_of(stocks, tickers):
    """Four of the well-known companies that anyone may see, with different labels where there are any. stocks: {ticker: {"s": label, "e": changes}}."""
    known = [ticker for ticker in tickers if stocks.get(ticker, {}).get("e") and stocks[ticker]["s"] in LABELS]
    first = [next((ticker for ticker in known if stocks[ticker]["s"] == label), None) for label in LABELS]
    chosen = list(dict.fromkeys([*filter(None, first), *known]))[:SHOWN]
    return [{"t": ticker, "n": my_stocks_view.name_of(ticker), "s": stocks[ticker]["s"], "e": stocks[ticker]["e"]} for ticker in chosen] if len(chosen) == SHOWN else None


def block_html():
    return f'<div class="top"><h2>{TITLE}</h2><em class="eg">Example</em></div><div class="own" data-own="{html.escape(json.dumps({"rows": EXAMPLE}, ensure_ascii=False, separators=(",", ":")), quote=True)}"></div>'


def styles(c):
    light = c["surface"] == "#ffffff"
    worse, better, mixed = (("#fbdcd9", "#a01717"), ("#d4ecdf", "#075f3b"), ("#fbeccb", "#6b4700")) if light else (("#4b2020", "#ffb8b0"), ("#16402d", "#9fe3c0"), ("#4a3a10", "#ffe0a0"))
    paint = lambda name, colors: f".own .s{name} {{background: {colors[0]}; color: {colors[1]};}}"  # noqa: E731
    return f"""
.st-key-landing .eg {{margin: 0 auto 0 -.4rem; padding: .05rem .5rem; border-radius: 6px; font-size: var(--small); font-style: normal; font-weight: 600; background: {mixed[0]}; color: {mixed[1]};}} .eg[hidden] {{display: none;}}
.own {{display: flex; flex-direction: column; flex: 1; min-height: 12.6rem;}} .own .worth {{margin: 0 0 .8rem !important;}} .own .worth b {{font-size: var(--block-title); font-weight: 700; margin: 0 .5rem 0 .3rem;}} .own .up {{color: {c["up"]}; font-style: normal;}} .own .down {{color: {"#cf2b2b" if light else "#ff8f86"}; font-style: normal;}}
.own .tiles {{display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: .5rem;}}
.own .tiles button {{display: flex; flex-direction: column; align-items: center; gap: .4rem; min-width: 0; padding: .75rem .25rem .65rem; border: 0; box-shadow: inset 0 0 0 1px {c["line"]}; border-radius: 12px; background: none; color: {c["ink"]}; font: inherit; cursor: pointer;}}
.own .tiles button[aria-pressed="true"] {{box-shadow: inset 0 0 0 2px {c["accent"]};}} .own .tiles button:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.own .lg {{position: relative; display: grid; place-items: center; width: 2.6rem; height: 2.6rem; border-radius: 10px; background: {c["tint"]}; font-style: normal; font-weight: 700;}} .own .lg img {{position: absolute; inset: 0; width: 100%; height: 100%; border-radius: inherit; object-fit: contain; background: #fff;}}
.own .tiles small {{max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: var(--small); font-weight: 500;}} .own .tg {{padding: .1rem .55rem; border-radius: 7px; font-size: var(--text); font-weight: 600; line-height: 1.35; white-space: nowrap; background: {c["tint"]}; color: {c["ink"]};}}
.own .tiles[style*="6"] .tg, .own .tiles[style*="5"] .tg {{font-size: var(--small); padding: .1rem .4rem;}} {paint("W", worse)} {paint("B", better)} {paint("M", mixed)}
.own .say {{display: flex; align-items: center; gap: .9rem; flex: 1; min-height: 5rem; padding: .8rem .1rem;}} .own .say > div {{min-width: 0;}} .own .say > div:first-child {{flex: 1;}} .own .say b {{display: block; font-size: var(--block-title); font-weight: 700; line-height: 1.25; letter-spacing: -.015em; text-wrap: balance;}} .own .say small {{display: block; margin-top: .15rem; font-size: var(--small); line-height: 1.35; color: {c["muted"]};}}
.own .each {{display: none;}}
@media (min-width: 821px) {{.own :is(.tiles, .say) {{display: none;}} .own .each {{display: flex; flex-direction: column; flex: 1;}}}}
.own .each li {{display: grid; grid-template-columns: 2.6rem minmax(0, 1fr) auto 5.6rem; gap: 0 .9rem; align-items: center; flex: 1 1 auto; padding: .55rem 0 !important; border-top: 1px solid {c["line"]};}} .own .each li:first-child {{border-top: 0; padding-top: 0 !important;}} .own .each .tg {{grid-column: 4; justify-self: end;}}
.own .proof {{display: inline-block; padding: .7rem .3rem; margin: -.7rem 0 -.7rem .1rem; text-decoration: underline; text-underline-offset: 3px;}} .own .what b {{display: block; font-weight: 600; line-height: 1.3; text-wrap: balance;}} .own .what small {{display: block; font-size: var(--small); color: {c["muted"]};}} .own .each .ba {{max-width: 9rem;}} .own .each .ba b {{font-weight: 700;}}
.own .ba {{flex: none; max-width: 45%; text-align: right;}} .own .ba s {{display: block; font-size: var(--small); text-decoration: none; color: {c["muted"]};}} .own .rest {{margin: 0 0 .7rem !important; font-size: var(--small); color: {c["muted"]};}}
"""
