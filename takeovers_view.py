"""The page Companies Being Bought for visitors without scripts, and at ?old=1. deals_view.py has the page itself since January 2, 2027. Open offers, what holders get, how far the price is from it, and what comes next.

Only drawing happens here. takeovers.py has the rules, and data/takeovers.csv the terms, each read in the company's own SEC filing.
Every row opens, by the browser itself, so that a phone has all that a computer shows.
"""

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import chart_tool
import deals_view
import logos as logos_of
import look
import small_candles
import takeovers
import tool_data as data
import tool_look
import visitor_tools

TITLE = "Companies Being Bought"
LINE = "#1d4ed8"  # of the offer in a chart
FIRST = 10  # offers in view, the others open with a press
DATES = 7  # of the next days that are set
LEAD = "What holders would get, how close the price already is, and what still has to happen."
FILTERS = (
    ("all", "All", lambda offer: True), ("vote", "Vote or Offer Period", lambda offer: takeovers.stage(offer) == takeovers.VOTE), ("regulators", "Regulators or Court", lambda offer: takeovers.stage(offer) == takeovers.REGULATORS),
    ("closing", "Closing Soon", lambda offer: takeovers.stage(offer) == takeovers.CLOSING), ("wide", "Far Below Offer", lambda offer: offer.gap >= takeovers.WIDE), ("over", "Above Offer", lambda offer: offer.gap <= takeovers.ABOVE), ("shares", "Paid in Shares", lambda offer: pd.notna(offer.ratio)),
)


def draw_style(c):
    down = _red(c)
    tag = "display: inline-block; padding: .1rem .5rem; border-radius: 6px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap;"
    st.html(f"""<style>
    .to a {{color: {c['link']}; text-decoration: none;}} .to a:hover, .to .to-source {{text-decoration: underline; text-underline-offset: 3px;}} .to p {{margin: 0;}} .to small {{display: block; color: {c['muted']}; font-size: var(--small); font-weight: 400; line-height: 1.35;}} .to b {{font-weight: 600;}}
    .to-gap {{{tag} background: {c['tint']}; color: {c['ink']};}} .to-gap.wide {{background: {c['watch_back']}; color: {c['watch']};}} .to-gap.over {{background: {c['accent']}; color: {c['on_accent']};}}
    .to-count.wide, .to-count.over {{padding: 0 .5rem; border-radius: 8px;}} .to-count.wide {{background: {c["watch_back"]}; color: {c["watch"]};}} .to-count.over {{background: {c["accent"]}; color: {c["on_accent"]};}}
    .to-pair {{display: inline-flex; align-items: center; flex: none;}} .to-pair > span {{position: relative; display: inline-flex; align-items: center; justify-content: center; width: var(--logo, 34px); height: var(--logo, 34px); border-radius: 24%; background: {c['tint']}; box-shadow: 0 0 0 2px {c['surface']}; color: {c['muted']}; font-size: var(--small); font-weight: 600; overflow: hidden;}}
    .to-pair {{gap: 4px;}} .to-pair .logo {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; border-radius: 24%;}}
    .to-main {{display: grid; grid-template-columns: .7fr 1fr 1fr 1fr; padding: 14px 20px; border: 1px solid {c["line"]}; border-radius: 14px; background: {c["surface"]};}} .to-main > span {{padding-left: 1.2rem; border-left: 1px solid {c["line"]}; line-height: 1.4;}} .to-main > span:first-child {{padding: 0; border: 0;}} .to-main b {{display: block; font-size: var(--number); line-height: 1.25; font-variant-numeric: tabular-nums;}}
    .to-cards {{margin-top: .7rem; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px;}} .to-card {{display: flex; flex-direction: column; padding: 18px 20px; border: 1px solid {c['line']}; border-radius: 14px; background: {c['surface']}; color: {c['ink']} !important; text-decoration: none !important;}} .to-card:hover {{border-color: {c['edge']};}}
    .to-card .to-why {{color: {c['muted']}; font-size: var(--small); font-weight: 600;}} .to-card .to-who {{display: flex; align-items: center; gap: .75rem; margin: .55rem 0 .8rem; --logo: 42px;}} .to-card .to-who b {{display: block; font-size: var(--block-title); line-height: 1.3;}}
    .to-draw {{position: relative; height: 150px; margin-bottom: 1.5rem;}} .to-draw img {{position: absolute; inset: 0; width: 100%; height: 100%;}} .to-draw span {{position: absolute; top: calc(100% + .3rem); color: {c['muted']}; font-size: var(--small); line-height: 1; white-space: nowrap;}} .to-draw span:last-child {{right: 0;}}
    .to-two {{display: grid; grid-template-columns: 1fr 1fr auto; gap: .8rem; align-items: end; margin: .2rem 0 .8rem; font-variant-numeric: tabular-nums;}} .to-two b {{display: block; font-size: var(--block-title); line-height: 1.3;}} .to-card .to-said {{min-height: 3em; margin-bottom: .6rem; line-height: 1.5;}}
    .to-facts {{display: grid; gap: .35rem; margin-top: auto;}} .to-facts > span {{display: flex; justify-content: space-between; gap: 1rem;}} .to-facts > span > span {{color: {c["muted"]};}} .to-facts b {{text-align: right; }} .to-facts b .to-loss {{color: {down};}}
    .to-key {{display: inline-block; width: 1rem; height: 0; margin-right: .35rem; border-top: 2px solid {LINE}; vertical-align: .25em;}}
    .to-dates {{display: grid; grid-template-columns: repeat({DATES}, minmax(0, 1fr)); gap: 0;}} .to-dates a {{display: block; padding: .1rem .9rem; border-left: 1px solid {c['line']};}} .to-dates a:first-child {{border: 0; padding-left: 0;}} .to-dates .to-when {{font-size: var(--block-title); line-height: 1.3;}} .to-dates .to-pair {{display: flex; margin: .5rem 0 .45rem;}} .to-dates .to-name {{display: block; line-height: 1.35;}}
    .to .to-order {{margin: 0 0 .6rem; color: {c["muted"]}; font-size: var(--small);}} .to-order select {{margin-left: .3rem; padding: .3rem .5rem; border: 1px solid {c["line"]}; border-radius: 8px; background: {c["surface"]}; color: {c["ink"]}; font: inherit;}} .to.to-yours {{margin: 0 0 12px; padding: .65rem .9rem; border-radius: 10px; background: {c['tint']}; line-height: 1.5;}} .to-yours[hidden] {{display: none;}} .to-yours button {{padding: 0; border: 0; background: none; font: inherit; color: {c['link']}; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;}}
    .to-pills {{display: flex; gap: .5rem; margin: 0 0 .9rem; flex-wrap: wrap;}} .to-pills::-webkit-scrollbar {{display: none;}} .to-pills label {{position: relative; flex: none; display: inline-flex; align-items: center; min-height: 2.25rem; padding: 0 .85rem; border: 1px solid {c['line']}; border-radius: 99px; line-height: 1; cursor: pointer;}} .to-pills label i {{margin-left: .4rem; color: {c['muted']}; font-style: normal;}}
    .to-pills input {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}} .to-pills label:has(:checked) {{border-color: {c['accent']}; background: {c['tint']}; font-weight: 600;}} .to-pills label:has(:focus-visible) {{outline: 2px solid {c['accent']}; outline-offset: 2px;}}
    {" ".join(f".to-list:has(#to-f-{key}:checked) .to-item:not(.f-{key})," for key, _, _ in FILTERS)} .to-list:has(#to-f-all:checked):not(:has(#to-more:checked)) .to-later:not(.to-mine) {{display: none;}}
    .to-row {{display: grid; grid-template-columns: minmax(0, 2fr) 10rem minmax(0, 1.25fr) 5.6rem 8rem minmax(0, 1.4fr) 1rem; gap: 0 1.1rem; align-items: center;}} .to-head {{padding: 0 0 .5rem; color: {c['muted']}; font-size: var(--small); line-height: 1.35;}} .to-num {{text-align: right; font-variant-numeric: tabular-nums;}}
    .to-item {{border-top: 1px solid {c['line']};}} .to-item > summary {{padding: .6rem 0; min-height: 2.75rem; cursor: pointer; list-style: none; line-height: 1.35;}} .to-item > summary::-webkit-details-marker {{display: none;}} .to-item > summary:hover {{background: {c['stripe']};}}
    .to-name {{display: flex; align-items: center; gap: .7rem; min-width: 0;}} .to-name b {{overflow-wrap: anywhere;}} .to-mine .to-name b::after {{content: "On Your List"; margin-left: .5rem; padding: .05rem .4rem; border-radius: 5px; background: {c['accent']}; color: {c['on_accent']}; font-size: var(--small); font-weight: 500; white-space: nowrap;}} .to-row img.to-small {{display: block; width: 100%; height: 40px;}}
    .to-row > i {{width: .5rem; height: .5rem; justify-self: end; border: solid {c['muted']}; border-width: 0 2px 2px 0; transform: rotate(45deg);}} .to-head > i {{visibility: hidden;}} .to-head .to-key {{margin-left: .2rem;}} .to-item[open] .to-row > i {{transform: rotate(225deg);}}
    .to-more {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .3rem 3rem; padding: .2rem 0 1.1rem;}} .to-more dl {{display: grid; grid-template-columns: minmax(0, 1fr) auto; margin: 0;}} .to-more :is(dt, dd) {{margin: 0; padding: .45rem 0; border-bottom: 1px solid {c['line']}; font-weight: 400;}} .to-more dt {{color: {c['muted']};}} .to-more dd {{text-align: right; font-weight: 600; font-variant-numeric: tabular-nums;}}
    .to-more p {{line-height: 1.5; padding: .45rem 0;}} .to-loss {{color: {down};}}
    .to-rest {{position: relative; display: flex; align-items: center; justify-content: center; min-height: 2.75rem; border-top: 1px solid {c['line']}; font-weight: 600; cursor: pointer;}} .to-rest input {{position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer;}} .to-rest:has(:checked), .to-list:not(:has(#to-f-all:checked)) .to-rest {{display: none;}} .to-rest:has(:focus-visible) {{outline: 2px solid {c['accent']};}}
    .to-over {{list-style: none; margin: 0; padding: 0;}} .to-over li {{margin: 0; padding: .6rem 0; border-top: 1px solid {c['line']}; line-height: 1.45;}} .to-over li:first-child {{border: 0;}}
    @media (max-width: 900px) {{
      .to-main {{grid-template-columns: 1fr 1fr 1fr; padding: 12px 14px;}} .to-main > span:first-child, .to-main small {{display: none;}} .to-main > span {{padding-left: .8rem;}} .to-main > span:nth-child(2) {{padding: 0; border: 0;}}
      .to-cards {{display: flex; overflow-x: auto; scroll-snap-type: x mandatory; margin: .7rem -16px 0; padding: 0 16px; gap: 12px; scrollbar-width: none;}} .to-cards::-webkit-scrollbar {{display: none;}} .to-card {{flex: 0 0 86%; box-sizing: border-box; scroll-snap-align: center; padding: 16px;}}
      .to-dates {{display: flex; overflow-x: auto; scrollbar-width: none;}} .to-dates::-webkit-scrollbar {{display: none;}} .to-dates a {{flex: 0 0 8.4rem;}} .to-pills label {{min-height: 2.75rem;}} .to-order select {{min-height: 2.75rem;}}
      .to-pills {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none;}} .to-draw {{height: 90px;}} .to-card .to-who {{margin: .4rem 0 .6rem;}} .to-card .to-said {{min-height: 2.8em; line-height: 1.4;}} .to-facts {{gap: .2rem;}} .to-two {{gap: .5rem;}} .to-two small {{white-space: nowrap;}}
      .to-head {{display: none;}} .to-row {{grid-template-columns: 3.1rem minmax(0, 1fr) minmax(0, 1fr) 7rem; gap: .5rem .55rem;}} .to-item > summary {{padding: .75rem 0;}} .to-row > i {{display: none;}}
      .to-row > .to-name {{grid-area: 1 / 1 / 2 / 5; padding-right: 5.6rem;}} .to-row > .to-step {{grid-area: 1 / 4; justify-self: end; max-width: 5.4rem; text-align: right; font-size: var(--small); color: {c['muted']};}} .to-step small, .to-gets small {{display: none;}}
      .to-row > .to-line {{grid-area: 2 / 1;}} .to-row > .to-gets {{grid-area: 2 / 3;}} .to-row > .to-now {{grid-area: 2 / 2;}} .to-row > .to-far {{grid-area: 2 / 4;}} .to-now, .to-gets {{text-align: left; font-size: var(--small);}} .to-far::before {{content: "If it goes through"; display: block; color: {c['muted']}; font-size: var(--small);}} .to-far small {{white-space: nowrap;}} .to-far .to-gap {{padding: .1rem .35rem; font-size: var(--small);}} .to-now::before, .to-gets::before {{display: block; content: "Price"; color: {c['muted']}; font-size: var(--small);}} .to-gets::before {{content: "Offer";}}
      .to-mine .to-name b::after {{display: block; width: fit-content; margin: .1rem 0;}} .to-row img.to-small {{height: 36px;}}
      .to-more {{grid-template-columns: minmax(0, 1fr);}} .to-more dl {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}}
    }}
    /* The page itself, which visitor_tools/offers.js starts: over the whole width, and only the footer stays of the older one. Without scripts the older one shows */
    @media (scripting: enabled) {{html:not(.to-older) #page:has(.to-new) > :not(.deals, :has(> .st-key-footer)) {{display: none;}} html:not(.to-older) .block-container:has(.to-new) {{max-width: none; padding: var(--bar-full) 0 0;}}
      html:not(.to-older) #page:has(.to-new) {{gap: 0; min-height: 100dvh;}} html:not(.to-older) #page:has(.to-new) .st-key-footer {{padding-inline: 1rem; padding-bottom: 2rem;}}}}
    </style>""")


def _red(c):
    return "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"


def picture(prices, gets, most, wide, tall, kind="", said=""):
    """An image of candles made of closing prices, with what holders get as a line from the day of the agreement on. It stretches to its box."""
    values, line = prices.tolist(), gets.tolist()
    known = [value for value in line if value == value]
    low, high = min(values + known), max(values + known)
    y = lambda value: f"{small_candles.place(value, low, high, tall, 4):.1f}"
    last, parts = max(len(values) - 1, 1), {True: ["", ""], False: ["", ""]}
    for a, b, first, top, bottom, close in small_candles.grouped(values, most):
        x, body = (a + b) / 2 / last * wide, (b - a) / last * wide * .62
        upper, lower = sorted((float(y(first)), float(y(close))))
        part = parts[close >= first]
        part[0] += f"M{x:.1f} {y(top)}V{y(bottom)}"
        part[1] += f"M{x - body / 2:.1f} {upper:.1f}h{body:.1f}v{max(lower - upper, 1):.1f}h-{body:.1f}z"
    drawn = "".join(f'<path d="{wicks}" stroke="{color}" vector-effect="non-scaling-stroke"/><path d="{bodies}" fill="{color}"/>' for color, (wicks, bodies) in ((chart_tool.UP[False], parts[True]), (chart_tool.DOWN[False], parts[False])) if wicks)
    ends = {b for _, b, *_ in small_candles.grouped(values, most)}  # one point for each candle, so that the line stays as calm as they are
    ends.add(next((at for at, value in enumerate(line) if value == value), last))
    spots = [(at / last * wide, y(line[at])) for at in sorted(ends) if line[at] == line[at]]
    if len(set(spot[1] for spot in spots)) == 1:
        spots = [spots[0], spots[-1]]
    path = "M" + "L".join(f"{x:.1f} {height}" for x, height in spots) if len(spots) > 1 else ""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" preserveAspectRatio="none"><path d="{path}" fill="none" stroke="{LINE}" stroke-width="2" vector-effect="non-scaling-stroke"/>{drawn}</svg>'
    return look.svg_image(svg, said, f'class="{kind}"' if kind else "")


def day_text(day, year=False):
    when = pd.Timestamp(day)
    return f"{when:%b} {when.day}" + (f", {when.year}" if year else "")


def percent(value, digits=1):
    text = f"{abs(value):.{digits}%}"
    return text if not text.strip("0.%") else f"{'+' if value > 0 else '−'}{text}"


def pay(offer):
    """What one share becomes, in words: $205.00 cash, or 4.5 MRVL shares and $10.00 cash."""
    parts = [f"{offer.ratio:g} {html.escape(offer.pays)} shares"] if pd.notna(offer.ratio) else []
    if pd.notna(offer.cash):
        parts.append(f"${offer.cash:,.2f} cash")
    return " and ".join(parts)


def step(offer, today):
    """Vote Feb 9, or Vote Was Due Feb 9 until somebody has read how it went."""
    if pd.isna(offer.stepDay):
        return html.escape(offer.step)
    return f'{html.escape(offer.step)} {"was due " if pd.Timestamp(offer.stepDay) < pd.Timestamp(today) else ""}{day_text(offer.stepDay)}'


def text(value):
    return "" if pd.isna(value) else html.escape(str(value))


def logos(offer):
    """The company and its buyer side by side. A buyer without a logo here shows its first letter."""
    ticker = next((value for value in (offer.pays, offer.buyerTicker) if pd.notna(value)), "")
    place = lambda key, name: f'<span{f' data-logo="{html.escape(key, quote=True)}"' if key else f' style="background: {logos_of.color_of(name)}; color: #ffffff"'}>{html.escape(name[0])}</span>'
    return f'<span class="to-pair" aria-hidden="true">{place(offer.ticker, offer.company)}{place(ticker, offer.buyer)}</span>'


def gap_tag(offer):
    """What holders would gain or lose from today's price if the offer goes through."""
    kind = " over" if offer.gap <= takeovers.ABOVE else " wide" if offer.gap >= takeovers.WIDE else ""
    return f'<span class="to-gap{kind}">{percent(offer.gap)}</span>'


def away(offer):
    """How far the price is from the offer, in dollars and in words."""
    dollars = round(abs(offer.worth - offer.price), 2)
    return f"${dollars:,.2f} {'below' if offer.gap > 0 else 'above'}" if dollars else "The same"


def before_text(offer):
    """The price before the offer, and how far down it is from today's for an offer in cash. Shares move with the buyer's, so there it says less."""
    if pd.isna(offer.before):
        return "Not known"
    return f"{'About ' if offer.about else ''}${offer.before:,.2f}" + (f', <span class="to-loss">{abs(offer.back):.0%} lower</span>' if pd.notna(offer.back) and offer.back < 0 else "")


def if_it_fails(offer):
    """The way back to the price before the offer. Shares that are paid in the buyer's shares move with those, so there nobody can say."""
    if pd.notna(offer.back) and offer.back < 0:
        return f"{percent(offer.back, 0)} if it fails"
    return "Old price was higher" if pd.isna(offer.ratio) and pd.notna(offer.before) else "Unknown if it fails"


def stock_link(offer):
    return f'href="stock?stock={quote(offer.ticker)}" target="_self" data-plain'


def card_html(why, offer, closes):
    """One of the offers to watch: who buys whom, the price against the offer as a chart, and what it means."""
    found = takeovers.history(offer, closes)
    chart = ""
    if found:
        days = found[0].index
        said = f"Share price of {offer.company} from {day_text(days[0], True)} to {day_text(days[-1], True)}, with the offer as a line"
        chart = f'<div class="to-draw">{picture(*found, 40, 600, 200, said=said)}<span>{day_text(days[0], days[0].year != days[-1].year)}</span><span>{day_text(days[-1], True)}</span></div>'
    said = f"{text(offer.note)}. " if text(offer.note) else ""
    facts = (("Before the offer", before_text(offer)), ("Finish", text(offer.expected) or "No date given"))
    return (f'<a class="to-card" {stock_link(offer)}><span class="to-why">{why}</span><span class="to-who">{logos(offer)}<span><b>{html.escape(offer.company)}</b><small>Buyer: {html.escape(offer.buyer)}</small></span></span><span class="to-said">{said}</span>{chart}'
            f'<span class="to-two"><span><small>Price</small><b>${offer.price:,.2f}</b></span><span><small><i class="to-key"></i>Offer</small><b>${offer.worth:,.2f}</b></span><span class="to-num"><small>If It Goes Through</small>{gap_tag(offer)}</span></span>'
            f'<span class="to-facts">{"".join(f"<span><span>{name}</span><b>{value}</b></span>" for name, value in facts)}</span></a>')


def main_html(offers):
    """How many prices are close to their offer, well below it and above it. The same limits as the filters below."""
    wide, over = int(offers["gap"].ge(takeovers.WIDE).sum()), int(offers["gap"].le(takeovers.ABOVE).sum())
    parts = ((len(offers) - wide - over, "Close to Offer", "Investors seem fairly sure."), (wide, "Far Below", f"By {takeovers.WIDE:.0%} or more. Investors doubt."), (over, "Above Offer", f"By {-takeovers.ABOVE:.0%} or more. Some expect a better offer."))
    return f'<div class="to to-main"><span><b>{len(offers)}</b><span>Open Offers</span></span>' + "".join(f'<span><b><span class="to-count{kind}">{count}</span></b><span>{name}</span><small>{about}</small></span>' for (count, name, about), kind in zip(parts, ("", " wide", " over"))) + "</div>"


def cards_html(offers, closes):
    return f'<div class="to to-cards">{"".join(card_html(why, offer, closes) for why, offer in takeovers.to_watch(offers))}</div>'


def dates_html(offers, day):
    return '<div class="to to-dates">' + "".join(
        f'<a {stock_link(one)}><b class="to-when">{day_text(one.stepDay)}</b>{logos(one)}<span class="to-name">{html.escape(one.company)}</span><small>{html.escape(one.step)}</small></a>'
        for one in takeovers.dates(offers, day, DATES).itertuples()) + "</div>"


def row_html(offer, today, closes=None, later=False):
    facts = [("Holders get per share", pay(offer)), ("Agreed", day_text(offer.signed, True))]
    facts += [("Price vs. offer", away(offer)), ("If it goes through at these terms", percent(offer.gap)), (f"Price before the offer{f', {day_text(offer.beforeDay)}' if pd.notna(offer.beforeDay) else ''}", before_text(offer))]
    facts.append(("Expected finish", text(offer.expected) or "No date given"))
    told = "".join(f"<p>{words}</p>" for words in (text(offer.note), text(offer.extra), takeovers.said_by_gap(offer)) if words)
    found = takeovers.history(offer, closes) if closes is not None else None
    small = picture(*found, 14, 170, 40, "to-small") if found else ""
    kinds = " ".join(f"f-{key}" for key, _, fits in FILTERS if fits(offer))
    return (f'<details class="to-item {kinds}{" to-later" if later else ""}" data-offer="{html.escape(offer.ticker, quote=True)}" data-name="{html.escape(offer.company, quote=True)}" data-gap="{offer.gap:.4f}" data-day="{text(offer.stepDay) if pd.notna(offer.stepDay) and pd.Timestamp(offer.stepDay) > pd.Timestamp(today) else ""}"><summary class="to-row"><span class="to-name">{logos(offer)}<span><b>{html.escape(offer.company)}</b><small>{html.escape(offer.ticker)}, by {html.escape(offer.buyer)}</small></span></span>'
            f'<span class="to-line">{small}</span><span class="to-num to-gets"><b>${offer.worth:,.2f}</b><small>{f"{offer.ratio:g} {html.escape(offer.pays)} shares{' and cash' if pd.notna(offer.cash) else ''}" if pd.notna(offer.ratio) else "in cash"}</small></span><span class="to-num to-now"><b>${offer.price:,.2f}</b></span>'
            f'<span class="to-num to-far">{gap_tag(offer)}<small>{if_it_fails(offer)}</small></span><span class="to-step">{step(offer, today)}<small>{text(offer.expected) or "No date given"}</small></span><i></i></summary>'
            f'<div class="to-more"><dl>{"".join(f"<dt>{name}</dt><dd>{value}</dd>" for name, value in facts)}</dl>'
            f'<div>{told}<p><a {stock_link(offer)} class="to-source">Open {html.escape(offer.company)}</a> &nbsp; <a class="to-source" href="{html.escape(offer.url, quote=True)}" target="_blank" rel="noopener noreferrer">Read the SEC Filing</a>, checked {day_text(offer.read, True)}</p></div></div></details>')


def table_html(offers, day, closes=None):
    rows, later = "", 0
    for place, offer in enumerate(offers.itertuples()):
        hidden = place >= FIRST
        later += hidden
        rows += row_html(offer, day, closes, hidden)
    counts = {key: sum(fits(offer) for offer in offers.itertuples()) for key, _, fits in FILTERS}
    pills = "".join(f'<label><input type="radio" name="to-filter" id="to-f-{key}"{" checked" if key == "all" else ""}>{name}<i>{counts[key]}</i></label>' for key, name, _ in FILTERS if counts[key])
    rest = f'<label class="to-rest"><input type="checkbox" id="to-more">Show All {len(offers)}</label>' if later else ""
    head = (f'<div class="to-row to-head"><span>Company and Buyer</span><span>Price and <i class="to-key"></i>Offer</span><span class="to-num">Offer per Share</span><span class="to-num">Price, {day_text(day)}</span>'
            '<span class="to-num">If It Goes Through</span><span>Waiting For, Expected Finish</span><i></i></div>')
    return f'<div class="to to-list"><p class="to-order">Largest companies first</p><div class="to-pills" role="radiogroup" aria-label="Which offers">{pills}</div>{head}{rows}{rest}</div>'


def over_html(offers):
    said = {takeovers.FINISHED: "was bought by", takeovers.ENDED: "will not be bought by"}
    return '<div class="to"><ul class="to-over">' + "".join(
        f'<li><b>{html.escape(one.company)}</b> {said[one.status]} {html.escape(one.buyer)}.{f" Each share turned into {pay(one)}." if one.status == takeovers.FINISHED else f" {text(one.note)}." if pd.notna(one.note) else ""}'
        f'<small><a class="to-source" href="{html.escape(one.url, quote=True)}" target="_blank" rel="noopener noreferrer">SEC filing</a>, {day_text(one.statusDay, True)}</small></li>'
        for one in offers.itertuples()) + "</ul></div>"


def strip_html(offer, day):
    """The open offer for one company, in two sentences for its stock page."""
    amount = f"{pay(offer)}{f', worth ${offer.worth:,.2f}' if pd.notna(offer.ratio) else ''}"
    side = "the same as" if abs(offer.gap) < .0005 else f"{abs(offer.gap):.1%} {'above' if offer.gap > 0 else 'below'}"
    return (f'<div class="to to-strip"><p><b>This company is being bought by {html.escape(offer.buyer)}.</b> Holders get {amount} per share, {side} the closing price of {day_text(day)}. '
            f'{f"Next step: {step(offer, day)}. " if text(offer.step) else ""}{f"{text(offer.note)}. " if text(offer.note) else ""}It can still fail or change. <a class="to-source" href="takeovers" target="_self">See All Open Offers</a></p></div>')


def draw_strip(ticker, c):
    """Goes below the top of a stock page, and shows nothing where no offer is open."""
    offers, closes = data.load("takeovers"), data.load("prices")
    if closes.empty or offers.empty or ticker not in set(offers["ticker"]):
        return
    found = takeovers.measured(offers[offers["ticker"].eq(ticker)], closes, {ticker: 0})
    if len(found):
        draw_style(c)
        with blocks.block("offer"):
            st.html(strip_html(next(found.itertuples()), closes.index[-1]))


def draw_page(c):
    tool_look.draw_styles(c)
    draw_style(c)
    offers, closes = data.load("takeovers"), data.load("prices")
    if offers.empty or closes.empty:
        tool_look.head(TITLE, LEAD)
        st.info("The offers aren't here right now.")
        return
    day = closes.index[-1]
    found, done = takeovers.measured(offers, closes, data.scan_table()["marketCap"]), takeovers.over(offers, day)
    if new := deals_view.addresses(found, done, closes):  # visitor_tools/offers.js starts it
        st.html(f'<div class="to-new" hidden data-code="{new["code"]}" data-file="{new["file"]}" data-past="{new["past"]}"></div>')
    tool_look.head(TITLE, LEAD, grows="offers")
    st.html(f'<p class="to to-yours" hidden></p>{main_html(found)}')
    st.html(f'<h2 class="block-title">Offers to Watch</h2>{cards_html(found, closes)}')
    with blocks.block("offers", f"{len(found)} Open Offers", "The percent is what a holder would gain or lose from today's price."):
        st.html(table_html(found, day, closes))
    if len(takeovers.dates(found, day, DATES)):
        with blocks.block("offers_next", "What Comes Next"):
            st.html(dates_html(found, day))
    visitor_tools.draw_offers_script()
    left, right = st.columns(2, gap="small") if len(done) else (None, st.container())
    if left:
        with left, blocks.block("offers_over", "Just Finished", fill=True):
            st.html(over_html(done))
    with right, blocks.block("offers_limits", "What This Doesn't Show", fill=bool(left)):
        st.html('<div class="to"><p>A small gap is no promise. Regulators can say no, a buyer can walk away, and a better offer can come. A price can also move for other reasons. '
                'If an offer fails, nobody knows where the price will land. The price before the offer is only a guide, and "About" marks one that we worked out ourselves. "If it fails" is the way back to it. It is unknown where holders get shares, as those move with the buyer\'s price.</p>'
                f'<p style="margin-top:.7rem"><small>Only US-listed companies on this site, and only offers whose terms we read in an SEC filing, so some are missing. Closing prices of {day_text(day, True)}.</small></p></div>')
