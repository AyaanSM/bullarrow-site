"""What every page is built from: white blocks on the tinted page, and plain words for terms.

    with blocks.block("prices", "Prices", "What each share costs today."):
        ...

The styles are in look.py. A page gets its tinted background by having at least one block.
"""

import html
import importlib

import streamlit as st

import fresh_code
import scan_engine as scans
from settings import BRAND

# For an app still running the version from before forget_app: take the new file and drop the old app.py.
# It can go once every running app has restarted.
if not hasattr(fresh_code, "forget_app"):
    importlib.reload(fresh_code).forget_app()


PRO_MARK = f"{BRAND} Pro · Free for Now"  # the only words for this, also in the menu
TOOL_MARK = f"{BRAND} Pro"
# The parts that will belong to a paid version: what becomes paid, and what stays free. Visitors read this as a promise, so change it only with the owner's yes.
GROWS = {
    "history": ("Full History and More Downloads", "The last five years of every company, the full history of 3 companies a month, and 5 Excel tables a month."),
    "past": ("Older Moves and What Came of Them", "Everything they own now, and what they bought and sold in the last two years."),
    "years": ("All Years Side by Side", "Up to six companies side by side over the last five years."),
    "fears": ("All of Company Fears", "The main finding, and one company in full."),
    "industries": ("All of Industry Sales", "The main finding, and one industry in full."),
    "shares": ("The Highest Risk List and All Details", "The rating of any company, and the full record of how often our ratings would have been right."),
    "offers": ("All of Companies Being Bought", "The list of open offers, and one offer in full."),
    "loans": ("All of Private Market", "The main finding, and one fund in full."),
    "bosses": ("All Companies Side by Side", "The main finding, and the answer for each company on its own stock page."),
    "funds": ("All of Fund Reports", "The summary of any fund: how it has done, what it costs and its largest holdings."),
    "growth": ("All of Is This Growth Realistic?", "The main finding, and one example in full."),
}


def grow_mark(part, mark=PRO_MARK):
    """A small label beside a title, which says at a press what will be paid later. fast_site/site.js closes it at a press elsewhere. A working tool has TOOL_MARK, and its promise stands only behind it."""
    what, free = GROWS[part]
    return (f'<details class="free-now"><summary>{mark}</summary><div><b>{what}</b><p>It will be part of {BRAND} Pro later. For now it is free for everybody, and we will tell you before that changes.</p>'
            f'<b>What Stays Free</b><p>{free}</p></div></details>')


def heading(key, title="", note="", face="", grows=""):
    """A block's title and one line about it. note may hold HTML, so escape anything in it that comes from data.
    face is the key of an investor whose photo bullarrow.com puts in front. grows is a part in GROWS."""
    if not title:
        st.html(f'<div class="block-anchor" id="{key}"></div>')
        return
    note, face = f'<p class="block-note">{note}</p>' if note else "", f' data-face="{html.escape(face, quote=True)}"' if face else ""
    st.html(f'<div class="block-head" id="{key}"><h2 class="block-title"{face}>{html.escape(title)}</h2>{grow_mark(grows) if grows else ""}{note}</div>')


def block(key, title="", note="", fill=False, face="", grows=""):
    """A white part of the page about one topic, for use in a with statement. Its container key is block_ and the key.

    fill makes it as tall as its column, so that blocks side by side end level.
    """
    frame = st.container(border=True, key=f"block_{key}", height="stretch" if fill else "content")
    with frame:
        heading(key, title, note, face, grows)
    return frame


_show_open = st.components.v2.component("offherd_open_view", js="""
export default function ({ data }) {
    setTimeout(() => {
        for (const button of document.querySelectorAll(":is(.st-key-mk_views, .st-key-mk_parts, .st-key-mk_shows) button[aria-checked=true]")) {
            const row = button.parentElement;
            if (row.offherdOpen === data.now) continue;
            row.offherdOpen = data.now;
            row.scrollLeft = button.offsetLeft - row.offsetLeft - (row.clientWidth - button.offsetWidth) / 2;
        }
    }, 300);
}
""")


def show_open(now):
    """On a phone a row of tabs is wider than the screen, so this brings the open one to where it can be seen. now is its
    name. fast_site/page.js does the same there."""
    _show_open(key="open_view", data={"now": now})


_show_picked = st.components.v2.component("offherd_show_picked", js="""
export default function ({ data }) {
    if (window.offherdPicked === data.now) return;
    window.offherdPicked = data.now;
    if (!data.now) return;
    setTimeout(() => {
        const line = document.querySelector('[class*="st-key-pickline_open"]'), result = document.querySelector(".st-key-picked, .st-key-rs_picked");
        if (!line || !result) return;
        const beside = result.getBoundingClientRect().left > line.getBoundingClientRect().right;
        if (!line.offsetParent) result.scrollIntoView(); // a phone shows either the list or what was opened
        else if (!beside) line.scrollIntoView();
        else if (result.getBoundingClientRect().top < 0) result.scrollIntoView();
    }, 300);
}
""")


def show_picked(now):
    """Brings what a picked line of a list opened to where it can be seen. now names the line, or is empty if the visitor picked
    none. fast_site/page.js does the same there."""
    _show_picked(key="show_picked", data={"now": now})


def pick_line(key, name, about, result, is_open, on_click, args=(), kwargs=None, disabled=False, picture="", hint=None):
    """One line of a list to pick from: a name, a few words and a number at the end. The whole line is the button. result and picture, which stands in front, may hold HTML. hint shows when the pointer rests on it."""
    with st.container(key=f"pickline_{'open' if is_open else 'other'}_{key}"):
        st.html(f'<div class="pick{" with-picture" if picture else ""}">{picture}<b>{html.escape(name)}</b><span class="short">{html.escape(about)}</span>{f'<span class="result">{result}</span>' if result or not picture else ""}</div>')
        st.button(f"Choose {name}", key=f"choose_{key}", on_click=on_click, args=args, kwargs=kwargs, disabled=disabled, help=hint)


def draw_pick_style(c):
    """For a page with pick_line."""
    st.html(f"""
<style>
[class*="st-key-pickline_"] {{position: relative; gap: 0; border: 1px solid {c["edge"]}; border-radius: 12px; padding: .5rem .8rem; background: {c["surface"]};}}
[class*="st-key-pickline_"]:is(:hover, :focus-within) {{border-color: {c["accent"]};}}
[class*="st-key-pickline_"]:has(:focus-visible) {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
[class*="st-key-pickline_open"] {{border-color: {c["accent"]}; box-shadow: inset 0 0 0 1px {c["accent"]}; background: {c["tint"]};}}
[class*="st-key-pickline_"] > [data-testid="stElementContainer"], [class*="st-key-pickline_"] [data-testid="stHtml"] {{height: 100%;}}
[class*="st-key-pickline_"] [data-testid="stElementContainer"]:has(button) {{position: absolute; inset: 0; width: 100% !important;}}
[class*="st-key-pickline_"] :is([data-testid="stButton"], button) {{width: 100%; height: 100%;}}
[class*="st-key-pickline_"] button {{opacity: 0 !important;}} /* also while it is off, on the open one */
.pick {{display: grid; grid-template-columns: 1fr auto; gap: 0 .8rem; align-items: center; height: 100%; line-height: 1.4;}}
.pick b {{font-size: var(--text); font-weight: 600;}}
.pick .short {{grid-column: 1; color: {c["muted"]}; font-size: var(--table); line-height: 1.3;}}
.pick.with-picture {{grid-template-columns: auto 1fr auto;}} .pick.with-picture > :first-child {{grid-row: 1 / 3;}}
.pick .bk-pic, .pick .bk-pic img {{display: block; width: 38px; height: 38px;}}
.pick.with-picture :is(b, .short) {{grid-column: 2;}} .pick.with-picture b {{align-self: end;}} .pick.with-picture .short {{align-self: start;}}
.pick .result {{grid-area: 1 / 2 / 3 / 3; font-weight: 600; font-variant-numeric: tabular-nums;}}
.pick.with-picture .result {{grid-column: 3 / 4;}}
.pick .result small {{color: {c["muted"]}; font-size: var(--small); font-weight: 400;}}
</style>
""")


def draw_list_style(c, key, lines):
    """For a list of pick_line and list_title in a container with this key, lines in all. The container picked or, before anybody picked,
    picked_first is what a line opened: beside the list, or below its line on a phone. The rows of the grid are as tall as the lines, and
    one more below them takes the rest of a long result."""
    draw_pick_style(c)
    panel, picks = f'background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 16px;', f".st-key-{key}"
    st.html(f"""
<style>
.list-title {{font-size: var(--block-title); font-weight: 600; line-height: 1.3; margin: .7rem 0 .1rem; padding: 0;}}
.list-title span {{display: block; color: {c["muted"]}; font-size: var(--table); font-weight: 400; letter-spacing: 0; line-height: 1.4;}}
{picks} {{gap: .4rem;}}
{picks} > :first-child .list-title {{margin-top: 0;}}
{picks} :is([class*="st-key-pickline_"], .st-key-picked) {{scroll-margin-top: calc(var(--bar) + .6rem);}}
@media (min-width: 1001px) {{
  {picks} {{display: grid; grid-template-columns: 21rem minmax(0, 1fr); grid-template-rows: repeat({lines}, auto) 1fr;
    column-gap: 2rem; padding: 1rem 0 1rem 1rem; position: relative; isolation: isolate;}}
  {picks}::before {{content: ""; position: absolute; z-index: -1; grid-area: 1 / 1 / span {lines} / 2; inset: -1rem; {panel}}}
  {picks} > * {{grid-column: 1; width: 100%; max-width: none;}}
  {picks} > :has(> [class*="st-key-picked"]) {{grid-area: 1 / 2 / span {lines + 1} / 3; margin: -1rem 0;}}
  {picks} [class*="st-key-pickline_open"] {{pointer-events: none;}}
}}
@media (max-width: 1000px) {{
  {picks} {{padding: 1rem; {panel}}}
  {picks} [class*="st-key-block_"] {{border: 0; padding: .4rem 0 1rem;}}
  /* What stands beside the list before anybody picked would hide the rest of it here */
  {picks} > :has(> .st-key-picked_first) {{display: none;}}
  {picks}:has(.st-key-picked_first) [class*="st-key-pickline_open"] {{border-color: {c["edge"]}; box-shadow: none; background: {c["surface"]};}}
}}
</style>
""")


def list_title(title, about=""):
    """The title of a part of a list to pick from."""
    st.html(f'<h2 class="list-title">{html.escape(title)}<span>{html.escape(about)}</span></h2>')


def draw_figure(figure, **options):
    """st.plotly_chart with the site's text size for notes (--small in look.py) on every part of the drawing."""
    small = {"size": 13}
    figure.update_layout(font=small, legend_font=small, hoverlabel_font=small)
    figure.update_xaxes(tickfont=small, title_font=small)
    figure.update_yaxes(tickfont=small, title_font=small)
    st.plotly_chart(figure, **options)


def explain(term):
    """What a metric means in a few plain words, by its name or another name for it. Empty if it isn't known."""
    name = scans.NAMES.get(" ".join(term.lower().split()))
    return scans.FIELDS[name].about if name else ""


def metric_words(names, title="What These Words Mean"):
    """words for metrics that scan_engine.py knows, by name."""
    words([(name, explain(name)) for name in names], title)


def words(pairs, title="What These Words Mean"):
    """A line that opens a list of terms. pairs holds a term and its meaning, and those without a meaning are left out."""
    lines = "".join(f"<dt>{html.escape(term)}</dt><dd>{html.escape(meaning)}.</dd>" for term, meaning in pairs if meaning)
    if lines:
        st.html(f'<details class="words"><summary>{html.escape(title)}</summary><dl>{lines}</dl></details>')
