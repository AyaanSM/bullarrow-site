"""Draws the story chart of a US company, see story_chart.py. The chart itself is drawn in the browser, by visitor_tools/story.js."""

import html
import json

import pandas as pd
import streamlit as st

import chart_tool
import story_chart
import visitor_tools


def _day(day):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}"


def _percent(move):
    return f"{'−' if move < 0 else '+'}{abs(move):.0%}"


def _all_days(days, index=False, metal=False, future=False):
    """Every big day of the five years, folded, the newest first."""
    if not days:
        return ""
    unknown = sum(not day["known"] for day in days)
    count = "The Only Big Day" if len(days) == 1 else f"All {len(days)} Big Days"
    if unknown:
        count += ", without a Known Reason" if len(days) == 1 else f", {unknown} of Them without a Known Reason"
    rows = "".join(f'<li><time>{_day(one["day"])}</time><span>{html.escape(one["short"])}</span><b class="{"up" if one["move"] > 0 else "down"}">{_percent(one["move"])}</b></li>' for one in reversed(days))
    return f'<details class="sty-all"><summary>{count}</summary><p>A big day is a move {"" if index else "of 5% or more, and "}at least three times {"as large as on" if index else ""} a usual day{"" if index else " for this stock"}.{" A day that was that large for the metal or for a fund that holds it is on both pages." if metal else ""}{" The price follows the nearest contract, and the change from one that ends to the next can look like a move." if future else ""}</p><ul>{rows}</ul></details>'


MARKET_NOTE = "Average Stock is a fund that holds the same amount of every company in the index (RSP)."
SPANS = {1: "1 Month", 6: "6 Months", 12: "1 Year", 36: "3 Years", 60: "5 Years", 120: "10 Years"}  # story.js makes the shorter ones out of the whole


def _body(story, note, small=False):
    sent = html.escape(json.dumps(story, ensure_ascii=False, separators=(",", ":")), quote=True)
    said, days = f'<p class="sty-note">{note}</p>' if note else "", "" if small or story.get("some") else _all_days(story["days"], story.get("points") or story.get("kind") == "market", story.get("metal", False), story.get("future", False))
    folded = "</summary>" in days  # with the days that it is about, as these pages are long enough
    if folded and story.get("kind") != "market" and story.get("marks") and not small:
        days = f'<p class="sty-note">News on the same day doesn\'t prove that it was the cause.</p>{days}'
    below = "" if small else days.replace("</summary>", f"</summary>{said}", 1) if folded else said + days
    return f"""<div class="sty-body{" small" if small else ""}"><h2>{html.escape(story["head"])}</h2>{f'<p class="sty-cap">{html.escape(story["caption"])}</p>' if story.get("caption") else ""}
<div class="sty-chart" data-story="{sent}"></div>{below}</div>"""


def _frame(inside, rows=3, strip=""):
    """The time that the chart shows stands above it. Everything about it is on this one chart, and its tools open over it: nobody has to press through to another chart. rows are those of tools below it: a market has no Fundamental."""
    spans = "".join(f'<button type="button" data-months="{months}"{" hidden" if months > 60 else ""} aria-pressed="{"true" if months == 60 else "false"}" aria-label="{name}"><span>{name}</span><span>{name[:-len(name.split()[1])].strip()}{name.split()[1][0]}</span></button>' for months, name in SPANS.items())
    if rows == 2:
        spans += '<button type="button" data-months="999" hidden aria-pressed="false">All</button>'
    st.html(f"""<div class="sty{" of-market" if rows == 2 else ""}" style="--rows: {rows}">{strip}<div class="sty-tabs" role="group" aria-label="Time on the Chart">{spans}</div>
{inside}</div>""")


def draw(story, dark):
    """The sentence, the place for the chart and what stands below it. The page draws the price chart after this, out of sight, for its tools."""
    _frame(_body(story, f"{story_chart.NOTE if story['marks'] else 'No day in these years stood out. Dividends aren\'t in these prices.'} Profit and news come from the company's reports to the SEC."))


def draw_indexes(stories):
    """The same for the stock indexes: the first with everything, the others small below it, each with its sentence and its largest day."""
    first, *others = stories
    _frame(_body(first, f"{story_chart.NOTE} {MARKET_NOTE}") + f'<div class="sty-others">{"".join(_body(one, "", True) for one in others)}</div>')


def draw_market(story, more="", strip=""):
    """The same for one market on its own page: a coin, a commodity, a currency, an index or a fund. more is a sentence for the note, and strip its key figures. On a phone story.js puts them below the chart."""
    if story.get("unmarked"):
        note = ""
    elif story.get("some"):
        note = "The numbers mark days with a large move for which we found an official source. Other days with large moves have no number."
    elif not story["days"]:
        note = "No day in these years stood out."
    elif not story["marks"]:
        note = "We don't know a dated reason for any of these days."
    else:
        note = "The numbers mark the largest days with a known reason, five at most. This list has all big days." + (f" {MARKET_NOTE}" if story.get("other") == "Average Stock" else "")
    _frame(_body(story, f"{note} {more}".strip()), rows=2, strip=strip)


def draw_style(c, dark):
    up, down = chart_tool.UP[dark], chart_tool.DOWN[dark]
    st.html(f"""<style>
.st-key-story_box {{gap: 0;}}
.st-key-story_box {{position: relative;}} .st-key-story_box > :is(.st-key-chart_with_moves, .st-key-chart_alone, .st-key-chart_of_markets), .st-key-story_box > :has(> :is(.st-key-chart_with_moves, .st-key-chart_alone, .st-key-chart_of_markets)) {{position: absolute; left: 0; right: 0; top: 0; height: 0; min-height: 0; overflow: hidden; visibility: hidden;}}
.sty {{--up: {up}; --down: {down}; --ink: {c["ink"]}; --muted: {c["muted"]}; --line: {c["line"]}; --faint: {c["stripe2"]}; --back: {c["surface"]}; --panel: {c["panel"]}; --bars: {chart_tool.MANY[dark][1]}; color: {c["ink"]}; font-size: var(--text);}}
.sty-tabs {{display: flex; gap: 24px; border-bottom: 1px solid var(--line); margin-bottom: 16px;}}
.sty-tabs span + span {{display: none;}}
.sty button {{font: inherit; color: inherit; cursor: pointer;}}
.sty-tabs button {{background: none; border: 0; border-bottom: 3px solid transparent; margin-bottom: -1px; padding: 0; min-height: 44px; color: var(--muted);}}
.sty-tabs button[aria-pressed="true"] {{color: var(--ink); font-weight: 600; border-color: var(--ink);}}
.sty :focus-visible {{outline: 2px solid var(--ink); outline-offset: 2px;}}
.sty h2 {{margin: 0; padding: 0; font-size: var(--number); font-weight: 700; line-height: 1.2; letter-spacing: -.025em; text-wrap: balance; max-width: 34em;}}
.st-key-company .sty h2 {{font-size: var(--story);}} /* smaller than the answer at the top of the page */
.sty-chart {{position: relative; min-height: 700px;}}
/* A stock's chart is followed by what it means and what happened, and then by its tools */
.sty:not(.of-market) .sty-chart {{display: flex; flex-direction: column;}} .sty:not(.of-market) .sty-chart > :is(.sty-rows, .sty-drawn) {{order: 1;}} .sty:not(.of-market) .sty-chart > :is(.sty-play, .sty-ask, .sty-moves) {{order: 2;}}
.sty-plot {{position: relative; margin-top: 12px; touch-action: pan-y;}}
.sty-plot svg {{display: block; width: 100%; overflow: visible;}}
.sty-plot text {{font-family: inherit; font-size: var(--small); font-weight: 500; fill: var(--muted);}}
.sty-plot .name, .sty-plot .title {{font-weight: 600; fill: var(--ink);}} .sty-plot .title {{font-size: var(--text);}} .sty-plot .up {{font-weight: 600; fill: var(--up);}} .sty-plot .down {{font-weight: 600; fill: var(--down);}}
.sty-plot .grid {{stroke: var(--faint);}} .sty-plot .mark {{cursor: pointer;}} .sty-plot .mark line {{stroke: var(--ink); stroke-width: 1.2;}}
.sty-plot .mark circle {{fill: var(--ink); stroke: var(--ink); stroke-width: 2;}} .sty-plot .mark .count {{fill: var(--back); font-weight: 600; text-anchor: middle;}}
.sty-plot .mark.none circle {{stroke-dasharray: 3 3; fill: var(--back);}} .sty-plot .mark.none .count {{fill: var(--ink);}}
.sty-plot .mark.on circle {{fill: var(--back); stroke-width: 3; stroke-dasharray: none;}} .sty-plot .mark.on .count {{fill: var(--ink);}}
.sty-plot .mark:hover .title {{text-decoration: underline;}}
.sty-tip {{position: absolute; top: 0; pointer-events: none; background: var(--ink); color: var(--back); border-radius: 8px; padding: 4px 10px; font-size: var(--small); white-space: nowrap; font-variant-numeric: tabular-nums;}}
.sty-play {{display: flex; gap: 6px 16px; align-items: center; margin-top: 12px;}}
.sty-play button {{background: {c["accent"]}; color: {c["on_accent"]}; border: 0; border-radius: 10px; min-height: 44px; width: 104px; font-weight: 600;}}
.sty-play input {{flex: 1; min-width: 0; height: 44px; margin: 0; accent-color: {c["accent"]};}}
.sty-play output {{font-weight: 600; min-width: 100px; text-align: right; font-variant-numeric: tabular-nums;}}
.sty-say {{background: var(--panel); border-radius: 12px; padding: 14px 18px; margin-top: 10px; min-height: 100px;}}
.sty-say h3 {{margin: 0 0 2px; padding: 0; font-size: var(--text); font-weight: 600; letter-spacing: 0;}} .sty-say p {{margin: 0 !important; max-width: 82ch; line-height: 1.5;}} .sty-say a {{color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}}
.sty .up {{color: var(--up);}} .sty .down {{color: var(--down);}} .sty b {{font-weight: 600;}}
.sty ul {{list-style: none; margin: 0; padding: 0;}} .sty li {{margin: 0;}}
.sty-ask {{display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; margin-top: 8px;}} .sty-ask p {{margin: 0 !important; flex: 1 1 300px; font-size: var(--small); color: var(--muted);}}
.sty-ask button {{background: var(--back); border: 1px solid {c["edge"]}; border-radius: 10px; min-height: 44px; padding: 0 16px; font-weight: 600;}} .sty-ask button[aria-pressed="true"] {{border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink);}}
.sty-plot .stretch {{fill: var(--ink); fill-opacity: .07;}} .sty-plot .edge {{stroke: var(--ink); stroke-width: 1.2;}}
.sty-say details {{border-top: 1px solid var(--line);}} .sty-say details:first-of-type {{margin-top: 10px;}} .sty-say summary {{display: grid; grid-template-columns: 1fr auto 14px; gap: 12px; align-items: center; min-height: 52px; padding: 6px 0; line-height: 1.35; cursor: pointer; list-style: none;}} .sty-say summary::-webkit-details-marker {{display: none;}} .sty-say summary:hover span {{text-decoration: underline;}} .sty-say summary::after {{content: "+"; text-align: right; color: var(--muted);}} .sty-say details[open] summary::after {{content: "−";}}
.sty-say summary small {{display: block; font-size: var(--small); color: var(--muted);}} .sty-say details p {{padding-bottom: 12px;}}
.sty-rows {{margin-top: 10px; min-height: calc(var(--rows) * 52px);}} .sty-row {{display: grid; grid-template-columns: 112px minmax(0, 1fr); align-items: center; min-height: 52px; border-top: 1px solid var(--faint);}} .sty-row > span {{font-weight: 600;}}
.sty-row > div {{display: flex; gap: 8px; align-items: center; overflow-x: auto; scrollbar-width: none; padding: 4px 2px;}} .sty-row.open > div {{flex-wrap: wrap;}} .sty-row.open > span {{align-self: start; line-height: 52px;}}
.sty-row button, .sty-found button {{background: var(--back); border: 1px solid {c["edge"]}; border-radius: 10px; min-height: 44px; padding: 0 12px; white-space: nowrap; flex: none;}} .sty-row button[aria-pressed="true"] {{border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink); font-weight: 600;}} .sty-row button i {{font-style: normal;}} .sty-tint {{display: inline-block; width: 14px; height: 3px; border-radius: 2px; margin-right: 7px; vertical-align: middle;}}
.sty-row button:not([aria-pressed]) {{border-color: transparent; text-decoration: underline; text-underline-offset: 3px;}}
.sty-row input {{font: inherit; color: inherit; background: var(--back); border: 1px solid {c["edge"]}; border-radius: 10px; height: 44px; padding: 0 12px; width: 220px; flex: none;}}
.sty-found {{display: flex; flex-wrap: wrap; gap: 8px;}} .sty-found:not(:empty) {{padding: 4px 0 8px;}} .sty-found p {{margin: 0 !important; color: var(--muted);}}
.sty-drawn p {{margin: 8px 0 0 !important; max-width: 90ch; line-height: 1.5;}}
.sty-others {{display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--line);}} .sty-others h2 {{font-size: var(--text); font-weight: 600; letter-spacing: 0; line-height: 1.35;}} .small .sty-chart {{min-height: 230px;}}
.sty-day {{margin: 8px 0 0 !important; line-height: 1.4;}} .sty-day small {{display: block; font-size: var(--small); color: var(--muted);}} .sty-day a {{color: inherit; text-decoration: underline; text-underline-offset: 3px;}}
.sty-list {{margin-top: 8px !important;}}
.sty-list button {{display: grid; grid-template-columns: 26px 1fr auto; gap: 12px; align-items: center; width: 100%; min-height: 56px; padding: 8px 2px; text-align: left; line-height: 1.35; background: none; border: 0; border-top: 1px solid var(--line);}}
.sty-list li:first-child button {{border-top: 0;}} .sty-list button[aria-pressed="true"] {{background: var(--panel);}}
.sty-list i {{font-style: normal; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--ink); color: var(--back); font-size: var(--small); font-weight: 600;}} .sty-list i.none {{background: none; color: var(--ink); border: 1.5px dashed var(--ink);}}
.sty-list small {{display: block; font-size: var(--small); color: var(--muted);}}
.sty > :is(.mp-strip, .fund-facts) {{margin-bottom: 14px !important;}} .sty-chart > :is(.mp-strip, .fund-facts) {{margin: 10px 0 6px !important; padding: 12px 0 !important; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);}} .sty > :is(.mp-strip, .fund-facts) {{display: none;}} .sty-list li > a {{display: none;}} .sty-list.folds {{margin-top: 14px !important; border-top: 1px solid var(--line);}} .sty-list.folds button {{min-height: 48px; padding: 6px 0;}} .sty-list.folds button b::after {{content: "+"; display: inline-block; width: 24px; text-align: right; color: var(--ink); font-weight: 400; font-size: var(--number); line-height: 1; vertical-align: -2px;}} .sty-list.folds button[aria-pressed="true"] {{background: none;}} .sty-list.folds button[aria-pressed="true"] b::after {{content: "−";}} .sty-list.folds button:not([aria-pressed="true"]) em {{display: none;}} .sty-list.folds button[aria-pressed="true"] + a {{display: inline-flex; align-items: center; min-height: 44px; margin-left: 38px; color: inherit; font-size: var(--small);}}
.sty-list.side li > a {{display: inline-block; margin-left: 30px; font-size: var(--small); color: var(--muted); text-decoration: underline; text-underline-offset: 3px;}}
.sty-lead {{margin: 6px 0 0 !important; max-width: 82ch; line-height: 1.5; text-wrap: pretty;}} .sty-lead:empty {{display: none;}} .of-market .mark text {{paint-order: stroke; stroke: var(--back); stroke-width: 5px; stroke-linejoin: round;}} .of-market .mark .count {{stroke: none;}}
.sty-foot {{margin: 10px 0 0 !important; font-size: var(--small); color: var(--muted); line-height: 1.5;}} .sty-foot:empty {{display: none;}} .sty-key {{margin: 6px 0 0 !important; font-size: var(--small); color: var(--muted); line-height: 1.5;}} .sty-key b {{color: var(--ink); font-weight: 600;}} .sty-key .up {{color: var(--up);}} .sty-key .down {{color: var(--down);}} .sty-key span {{white-space: nowrap; margin-right: 14px;}} .sty-key i {{display: inline-block; width: 14px; height: 3px; border-radius: 2px; margin-right: 6px; vertical-align: middle;}}
.sty-list.side {{display: grid; grid-template-columns: repeat(var(--many), minmax(0, 1fr)); gap: 16px;}} .sty-list.side button {{grid-template-columns: 22px 1fr; gap: 8px; align-items: start; border: 0; padding: 6px 0; min-height: 0;}} .sty-list.side i {{width: 22px; height: 22px;}} .sty-list.side b {{display: none;}} .sty-list small u {{display: none;}} .sty-list.side small u {{display: inline; text-decoration: none; font-weight: 600; margin-left: 6px;}} .sty-list.side span {{font-size: var(--small); font-weight: 600;}} .sty-list.side :is(small, em) {{font-weight: 400;}} .sty-list.side em {{margin-top: 0; line-height: 1.45; color: var(--ink);}} .sty-list.side .told span {{font-size: 0;}} .sty-list.side .told small {{display: none;}}
.sty-list em {{display: block; font-style: normal; font-size: var(--small); color: var(--ink); margin-top: 2px;}} .sty-cap {{margin: 4px 0 0 !important; color: var(--muted);}} .of-market .sty-play button {{background: none; color: inherit; border: 1px solid var(--muted);}} .of-market .sty-say {{min-height: 0;}} .sty-note:empty {{display: none;}}
.sty-note {{margin: 12px 0 0 !important; font-size: var(--small); color: var(--muted);}}
.sty-all {{margin-top: 12px; border-top: 1px solid var(--line);}} .sty-all summary {{display: flex; justify-content: space-between; align-items: center; min-height: 48px; font-weight: 600; cursor: pointer; list-style: none;}} .sty-all summary::-webkit-details-marker {{display: none;}} .sty-all summary::after {{content: "+"; font-size: var(--number); font-weight: 400;}} .sty-all[open] summary::after {{content: "−";}}
.sty-all p {{margin: 0 0 6px !important; font-size: var(--small); color: var(--muted);}}
.sty-all ul {{columns: 2; column-gap: 48px;}} .sty-all li {{display: grid; grid-template-columns: 100px 1fr auto; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--faint); break-inside: avoid;}} .sty-all time {{white-space: nowrap; color: var(--muted);}} .sty-all b, .sty-list b {{font-variant-numeric: tabular-nums;}}
@media (max-width: 760px) {{.sty.of-market h2 {{font-size: var(--block-title);}} .sty-tabs span {{display: none;}} .sty-tabs span + span {{display: inline;}} .sty-tabs button {{min-width: 44px;}} .sty-others {{grid-template-columns: 1fr; gap: 20px;}} .sty-tabs {{gap: 0; justify-content: space-between;}} .sty-row {{grid-template-columns: minmax(0, 1fr); padding: 6px 0;}} .sty-row > span, .sty-row.open > span {{line-height: 1.4;}} .sty h2 {{font-size: var(--story);}} .st-key-company .sty h2 {{font-size: var(--block-title); letter-spacing: -.01em;}} .sty-chart {{min-height: 860px;}} .sty-all ul {{columns: 1;}} .sty-play {{flex-wrap: wrap;}} .sty-play input {{order: 3; flex: 1 1 100%; height: 44px;}} .sty-play output {{margin-left: auto;}} .sty-say {{min-height: 120px; padding: 12px 14px;}}}}
</style>""")


def draw_script():
    """The fast site has it as a file of its own."""
    visitor_tools.draw_story_script()
