"""Share and the time of the last visit, for any page. The code for the browser is in visitor_tools/tools.js.

A page that wants a Share button
1. calls draw_style(colors) once,
2. gives the card an attribute: data-share="{to_share(kind="move", label="Biggest Move", title="…", text="…", page=public("stock?stock=NKE"), drawing={…})}",
3. has <button type="button" data-send>Share</button> inside that card,
4. calls draw_script() once, at the end.

kind picks the colors (LOOKS in tools.js: investor, warning, option, move, high and quiz). label is the small line on top, title the
large one, text the rest. drawing is one of
  {"type": "line", "values": [...], "end": "$12.30", "mark": 0.6, "marked": "$10.00 on May 1"}      the last three are optional
  {"type": "pair", "names": (two), "texts": (two), "sizes": (two numbers)}                           two bars
  {"type": "ruler", "now": "$87", "aim": "$275", "part": 0.3, "up": True, "ends": "by January 21"}   from a price to another
  {"type": "lines", "lines": (two lists), "names": (two), "ends": (two texts)}                       two lines on one scale, the second in color
  {"type": "bars", "rows": [(name, text, size), ...], "mark": 0.18}                                  with mark, sizes are shares of 1 and a line stands there
  {"type": "list", "rows": [(name, words), ...]}                                                     up to four events

A button with data-use="{to_share(title="…", about="…", page="…", **{"from": "…"})}" inside such a card is Use This Chart: a picture of the chart alone that
others may publish, with our name and address on it. Only for charts made from official figures, see may_be_used() in publish_story.py and Using Our Charts in terms_view.py.

button() writes a card's small Share button for a page that has no cards of its own kind, with draw_button_style().

An element with data-visit="pulse" and data-days="2026-12-23:9,..." gets the number of those events since the last visit as its text.

In the browser, window.offherdTools.lastVisit("home") is the time of the visit before this one in ms, or null on the first. Each
page uses a name of its own.
"""

import html
import json
import re
from pathlib import Path

import streamlit as st

import countries
import country_choice
import look

ADDRESS = "https://bullarrow.com"


def safe(script):
    """Something like a tag inside a script makes Streamlit drop the whole script, so its "<" is written as \\x3c."""
    return re.sub(r"<(?=[/\w!])", r"\\x3c", script)


SCRIPT = safe((Path(__file__).resolve().parent / "visitor_tools" / "tools.js").read_text().replace("LOGO_PATHS", json.dumps({"letters": look.LETTERS + look.OPEN_A, "arrow": look.ARROW})))

WATCH = safe((Path(__file__).resolve().parent / "visitor_tools" / "watch.js").read_text())
LOOK = safe((Path(__file__).resolve().parent / "visitor_tools" / "look.js").read_text())
SINCE = safe((Path(__file__).resolve().parent / "visitor_tools" / "since.js").read_text())
OWN_RISKS = safe((Path(__file__).resolve().parent / "visitor_tools" / "own_risks.js").read_text())
MY_STOCKS = safe((Path(__file__).resolve().parent / "visitor_tools" / "my_stocks.js").read_text())
FOLLOW = safe((Path(__file__).resolve().parent / "visitor_tools" / "follow.js").read_text())
STOCK = safe((Path(__file__).resolve().parent / "visitor_tools" / "stock.js").read_text())
AGREE = safe((Path(__file__).resolve().parent / "visitor_tools" / "agree.js").read_text())
BASKETS = safe((Path(__file__).resolve().parent / "visitor_tools" / "baskets.js").read_text())
GROWTH = safe((Path(__file__).resolve().parent / "visitor_tools" / "growth.js").read_text())
INVESTORS = safe((Path(__file__).resolve().parent / "visitor_tools" / "investors.js").read_text())
THEIRS = safe((Path(__file__).resolve().parent / "visitor_tools" / "theirs.js").read_text())
_TOOLS = Path(__file__).resolve().parent / "visitor_tools"
REPORT = safe((_TOOLS / "report.js").read_text().replace("REPORT_CSS", json.dumps((_TOOLS / "report.css").read_text())).replace("LOGO_PATHS", json.dumps({"letters": look.LETTERS + look.OPEN_A, "arrow": look.ARROW})))
FUNDS = (_TOOLS / "funds.js").read_text()  # fund_report_view.py puts the funds in
OPTIONS = safe((_TOOLS / "options.js").read_text())
STORY = safe((_TOOLS / "story.js").read_text())
HELD = safe((_TOOLS / "held.js").read_text())
MOVES = safe((Path(__file__).resolve().parent / "visitor_tools" / "moves.js").read_text())
OFFERS = safe((Path(__file__).resolve().parent / "visitor_tools" / "offers.js").read_text())
BOSSES = safe((Path(__file__).resolve().parent / "visitor_tools" / "bosses.js").read_text())
DAY = safe((Path(__file__).resolve().parent / "visitor_tools" / "day.js").read_text())


def to_share(**about):
    """What tools.js needs to draw a picture of a card, as the value of data-share."""
    return html.escape(json.dumps(about, ensure_ascii=False, separators=(",", ":")), quote=True)


def public(link):
    """The address to share for a link of this site, such as stock?stock=NKE."""
    page = re.sub(r"^stock\?stock=", "stock/", link)
    return f"{ADDRESS}{'' if country_choice.current() is countries.US else '/' + country_choice.current().code}/{page}"


def button(name="", **about):
    """A small Share button that brings its picture along. name is a class for its place."""
    return f'<span class="share-it {name}" data-share="{to_share(**about)}"><button type="button" data-send>Share</button></span>'


def draw_button_style(c):
    st.html(f"""<style>
.share-it button {{font: inherit; font-size: var(--small); font-weight: 500; line-height: 1.2; cursor: pointer; color: inherit; background: none; border: 1px solid color-mix(in srgb, currentColor 35%, transparent); border-radius: 8px; padding: .35rem .75rem;}}
.share-it button:hover {{border-color: currentColor;}}
.share-it button:focus-visible {{outline: 2px solid currentColor; outline-offset: 2px;}}
[class*="st-key-block_"]:has(.share-corner) {{position: relative;}} [data-testid="stElementContainer"]:has(.share-corner) {{position: absolute; top: 1rem; right: 1.1rem; width: auto !important; z-index: 1;}} .share-corner {{color: {c["ink"]};}}
@media (max-width: 640px) {{.share-it button {{padding: .5rem .85rem;}} [data-testid="stElementContainer"]:has(.share-corner) {{top: .8rem; right: .85rem;}}}}
</style>""")


def draw_style(c):
    st.html(f"""<style>
.share-box {{outline: 0; border: 0; border-radius: 18px; padding: 1.1rem 1.2rem 1.3rem; background: {c["surface"]}; color: {c["ink"]}; width: min(24rem, calc(100vw - 2rem)); max-height: calc(100dvh - 2rem); box-sizing: border-box; margin: auto; font-size: var(--text);}}
.share-box::backdrop {{background: rgba(6, 20, 15, .6);}}
.share-box header {{display: flex; justify-content: space-between; align-items: center; margin-bottom: .6rem;}}
.share-box h2 {{margin: 0; padding: 0; font-size: var(--block-title); font-weight: 600;}}
.share-box img {{display: block; width: 100%; max-height: 52dvh; object-fit: contain; border-radius: 12px;}}
.share-box p {{margin: .9rem 0 .3rem !important; color: {c["muted"]};}}
.share-box :is(.go, .quiet) {{font: inherit; cursor: pointer;}}
.share-box :is(.go, a.go) {{display: inline-block; background: {c["accent"]}; color: {c["on_accent"]}; border: 0; padding: .55rem 1rem; border-radius: 10px; font-weight: 500; text-decoration: none;}}
.share-box .go.second {{background: none; color: {c["ink"]}; box-shadow: inset 0 0 0 1px {c["edge"]};}}
.share-box .quiet {{background: none; color: {c["ink"]}; border: 0; padding: .3rem 0; font-weight: 500; text-decoration: underline; text-underline-offset: 3px;}}
.share-box .ways a:not(.go) {{color: inherit;}}
.share-box :is(a, button):focus-visible {{outline: 2px solid currentColor; outline-offset: 2px;}}
.share-box .ways {{display: flex; flex-wrap: wrap; gap: .5rem 1.2rem; margin-top: .8rem;}}
.share-box p + .ways {{margin-top: 0; font-weight: 500;}}
.share-box.use {{width: min(36rem, calc(100vw - 2rem));}} .share-box.use img {{border: 1px solid {c["line"]}; box-sizing: border-box;}}
.share-box.use .ways {{justify-content: flex-start; gap: .6rem;}}
@media (max-width: 640px) {{.share-box.use img {{max-height: 40dvh;}}}}
.share-box.use p {{color: {c["ink"]}; line-height: 1.5;}} .share-box p a {{color: inherit; text-decoration: underline; text-underline-offset: 3px;}}
</style>""")


def draw_script():
    """In one place, so that fast_site/build.py can save it as a file instead."""
    st.html(f"<script>{SCRIPT}</script>", unsafe_allow_javascript=True)


def draw_watch_script():
    """For the Watchlist. The fast site has both as files of their own."""
    with st.container(key="script_watch"):
        st.html(f"<script>{SCRIPT}\n{WATCH}</script>", unsafe_allow_javascript=True)


def draw_look_script():
    """For the Watchlist's first view. The fast site has both as files of their own."""
    with st.container(key="script_look"):
        st.html(f"<script>{SCRIPT}\n{LOOK}</script>", unsafe_allow_javascript=True)


def draw_since_script():
    """For the Portfolio. The fast site has both as files of their own."""
    with st.container(key="script_since"):
        st.html(f"<script>{SCRIPT}\n{SINCE}</script>", unsafe_allow_javascript=True)


def draw_own_risks_script():
    """For the Portfolio. The fast site has it as a file too."""
    with st.container(key="script_own_risks"):
        st.html(f"<script>{OWN_RISKS}</script>", unsafe_allow_javascript=True)


def draw_my_stocks_script():
    """For Portfolio and Watchlist. The fast site has it as a file too."""
    with st.container(key="script_my_stocks"):
        st.html(f"<script>{MY_STOCKS}</script>", unsafe_allow_javascript=True)


def draw_follow_script():
    """For the strategies a visitor follows, on Strategies and the Watchlist. The fast site has it as a file too."""
    with st.container(key="script_follow"):
        st.html(f"<script>{FOLLOW}</script>", unsafe_allow_javascript=True)


def draw_baskets_script():
    """For the amount and the list of a basket on Strategies. The fast site has it as a file too."""
    with st.container(key="script_baskets"):
        st.html(f"<script>{BASKETS}</script>", unsafe_allow_javascript=True)


def draw_growth_script():
    """For the charts of $10,000 on Strategies. The fast site has it as a file too."""
    with st.container(key="script_growth"):
        st.html(f"<script>{GROWTH}</script>", unsafe_allow_javascript=True)


def draw_stock_script():
    """For a stock's page. The fast site has both as files of their own."""
    with st.container(key="script_stock"):
        st.html(f"<script>{SCRIPT}\n{STOCK}</script>", unsafe_allow_javascript=True)


def draw_story_script():
    """For the story chart on a stock's page. The fast site has it as a file too."""
    with st.container(key="script_story"):
        st.html(f"<script>{STORY}</script>", unsafe_allow_javascript=True)


def draw_agree_script():
    """For the notice of terms_view.py, on every page. The fast site has it as a file too."""
    st.html(f"<script>{AGREE}</script>", unsafe_allow_javascript=True)


def draw_theirs_script():
    """For Your Stocks and Theirs on Top Investors. The fast site has it as a file too."""
    with st.container(key="script_theirs"):
        st.html(f"<script>{THEIRS}</script>", unsafe_allow_javascript=True)


def draw_investors_script():
    """For the list of investors on Top Investors. The fast site has it as a file too."""
    with st.container(key="script_investors"):
        st.html(f"<script>{INVESTORS}</script>", unsafe_allow_javascript=True)


def draw_held_script():
    """For the charts on Top Investors. The fast site has it as a file too."""
    with st.container(key="script_held"):
        st.html(f"<script>{HELD}</script>", unsafe_allow_javascript=True)


def draw_moves_script():
    """For the visitor's own stocks on What Moves What and Company Results. The fast site has it as a file too."""
    with st.container(key="script_moves"):
        st.html(f"<script>{MOVES}</script>", unsafe_allow_javascript=True)


def draw_day_script():
    """For Play the Day on Markets. The fast site has it as a file too."""
    with st.container(key="script_day"):
        st.html(f"<script>{DAY}</script>", unsafe_allow_javascript=True)


def draw_offers_script():
    """For the visitor's own stocks on Companies Being Bought. The fast site has it as a file too."""
    with st.container(key="script_offers"):
        st.html(f"<script>{OFFERS}</script>", unsafe_allow_javascript=True)


def draw_bosses_script():
    """For the search on What Bosses Are Paid For. The fast site has it as a file too."""
    with st.container(key="script_bosses"):
        st.html(f"<script>{BOSSES}</script>", unsafe_allow_javascript=True)


def draw_options_script():
    """For the slider on Option Strategies. The fast site has it as a file too."""
    with st.container(key="script_options"):
        st.html(f"<script>{OPTIONS}</script>", unsafe_allow_javascript=True)


def draw_report_script():
    """For one-page reports, see one_page_report.py. The fast site has it as a file too."""
    with st.container(key="script_report"):
        st.html(f"<script>{REPORT}</script>", unsafe_allow_javascript=True)
