"""The look every page shares: its colors, the logo and the styles.

White, black and gray. White blocks with a thin edge, one for each topic, so that it is clear where a topic ends. Black marks
what can be clicked and what is open. Green and red only say good and bad, up and down, and the logo keeps its green. The blocks are drawn by blocks.py. The site is light on every
device, whatever its own setting. Only the chart on Charts can be made dark, by a
visitor who likes that (page_look.py).
"""

import base64
import html
from pathlib import Path

FLAGS = Path(__file__).resolve().parent / "flags"

# Behind white words and logos, the same on light and dark screens: a price that hardly moved, that rose or fell by 1%, and by 3% or more. See company_map.heat()
MAP = {"map_flat": "#707070", "map_up": "#0f8250", "map_up_deep": "#025e38", "map_down": "#d03430", "map_down_deep": "#961012", "map_call": "#1d4ed8", "map_put": "#b45309", "on_map": "#ffffff"}
LIGHT = {
    "accent": "#111111", "up": "#08804f", "up_tint": "#e6f3ee", "brand": "#0b6b4f",  # what can be pressed or is open, what rose or is good, its back, and the logo's arrowhead
    "mark": "#444444", "heat": "#444444", "bars": "#d0d0d0", "herd": "#999999",  # bars and dots that are neither good nor bad: the one that counts, the others, and those far behind
    "zone": "rgba(0, 0, 0, 0.05)", "surface": "#ffffff", "page": "#ffffff",
    "panel": "#f3f3f3", "ink": "#111111", "muted": "#555555", "soft": "#666666", "line": "#dedede", "rule": "#dedede", "edge": "#b3b3b3", "faded": "#c8c8c8",
    "hero": "#f3f3f3", "hero_text": "#111111", "hero_muted": "#555555", "stripe": "#f7f7f7", "stripe2": "#efefef", "tint": "#f2f2f2", "on_accent": "#ffffff",
    "good": "#7de8ca", "bad": "#f3b4b4", "shadow": "rgba(0, 0, 0, .2)",
    "link": "#111111",  # links in tables and text, underlined under the mouse. Green is only for what rose or is good.
    **MAP, "on_tag": "#ffffff", "tag_up": "#08804f", "tag_down": "#cf2b2b", "tag_flat": "#444444", "tag_call": "#1d4ed8", "tag_put": "#b45309",  # filled tags, such as today's change
    "call": "#1d4ed8", "put": "#b45309",  # options. Not green and red: nobody knows who bought, so neither is good or bad news
    "watch": "#855600", "watch_mark": "#e0a100", "watch_back": "#ffe9ae",  # what is worth a look: words, a dot or an edge, and the back of a label. Red is for losses and serious flags
}
DARK = {
    "accent": "#eceeee", "up": "#4cc79b", "up_tint": "#1b2f28", "brand": "#4cc79b",
    "mark": "#b4bbb8", "heat": "#b4bbb8", "bars": "#4a4e52", "herd": "#7b8085",
    "zone": "rgba(255, 255, 255, 0.08)", "surface": "#16181a", "page": "#0e0f10",
    "panel": "#212427", "ink": "#eceeee", "muted": "#b4b8bb", "soft": "#a3a7aa", "line": "#34383b", "rule": "#33383d", "edge": "#5b6166", "faded": "#5b6166",
    "hero": "#212427", "hero_text": "#ffffff", "hero_muted": "#b4b8bb", "stripe": "#1c1f22", "stripe2": "#23272a", "tint": "#2b2f33", "on_accent": "#111111",
    "good": "#2f7d63", "bad": "#7f4747", "shadow": "transparent",
    "link": "#eceeee",
    **MAP, "on_tag": "#ffffff", "tag_up": MAP["map_up"], "tag_down": MAP["map_down"], "tag_flat": MAP["map_flat"], "tag_call": MAP["map_call"], "tag_put": MAP["map_put"],
    "call": "#8ab4ff", "put": "#f0b35a",
    "watch": "#e6b94f", "watch_mark": "#d9a520", "watch_back": "#4a3a10",
}


def colors(dark):
    return dict(DARK if dark else LIGHT)


def svg_image(svg, alt, size=""):
    """Wrap a drawing as an image, because Streamlit strips inline SVG from HTML."""
    data = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}" alt="{html.escape(alt)}" {size}>'


# "BULLARROW" as outlines, so that no page has to load a font for one word. The letters are Outfit SemiBold's (SIL Open
# Font License), but the A is drawn without its bar, so that it repeats the arrowhead's shape.
LETTERS = (
    'M14.2 102V86.2H40.3Q47.2 86.2 51.1 81.9Q55 77.7 55 71.8Q55 67.9 53.3 64.6Q51.6 61.3 48.3 59.4Q45 57.5 40.3 57.5H14.2V41.8H38.1Q44.'
    '1 41.8 47.7 38.8Q51.4 35.9 51.4 29.9Q51.4 23.8 47.7 20.8Q44.1 17.8 38.1 17.8H14.2V2H40.4Q50.4 2 57.1 5.6Q63.9 9.3 67.3 15.2Q70.7 2'
    '1.1 70.7 28Q70.7 36.6 65.5 42.8Q60.3 48.9 50.4 51.9L51.2 45.7Q62.3 48.8 68.3 56Q74.4 63.2 74.4 73.3Q74.4 81.2 70.5 87.7Q66.6 94.2 '
    '59.1 98.1Q51.6 102 41 102ZM0 102V2H19.2V102ZM136.3 103.4Q124.5 103.4 115.3 98.2Q106.1 93 100.9 83.9Q95.6 74.8 95.6 63.3V2H114.9V63'
    '.9Q114.9 70.6 117.7 75.4Q120.5 80.2 125.4 82.9Q130.3 85.5 136.3 85.5Q142.4 85.5 147.1 82.9Q151.8 80.2 154.6 75.4Q157.3 70.6 157.3 '
    '64V2H176.8V63.5Q176.8 75 171.6 84Q166.3 93 157.3 98.2Q148.2 103.4 136.3 103.4ZM203 102V2H222.3V102ZM217.2 102V84.8H268.1V102ZM289.'
    '2 102V2H308.5V102ZM303.4 102V84.8H354.3V102ZM494.3 60.2V45.1H517.5Q524.6 45.1 528.5 41.5Q532.4 37.8 532.4 31.4Q532.4 25.6 528.5 21'
    '.7Q524.6 17.8 517.5 17.8H494.3V2H519.2Q528.9 2 536.2 5.8Q543.5 9.5 547.6 16.1Q551.6 22.6 551.6 31.2Q551.6 40 547.6 46.5Q543.5 52.9'
    ' 536.1 56.6Q528.7 60.2 518.9 60.2ZM480.1 102V2H499.4V102ZM534.7 102 501.7 58.8 519.5 53.2 558.2 102ZM590.5 60.2V45.1H613.7Q620.8 4'
    '5.1 624.7 41.5Q628.6 37.8 628.6 31.4Q628.6 25.6 624.7 21.7Q620.8 17.8 613.7 17.8H590.5V2H615.4Q625 2 632.4 5.8Q639.7 9.5 643.7 16.'
    '1Q647.8 22.6 647.8 31.2Q647.8 40 643.7 46.5Q639.7 52.9 632.3 56.6Q624.9 60.2 615.1 60.2ZM576.2 102V2H595.6V102ZM630.9 102 597.9 58'
    '.8 615.6 53.2 654.3 102ZM718.5 103.6Q707.5 103.6 698.1 99.6Q688.6 95.6 681.6 88.6Q674.5 81.5 670.6 72.1Q666.6 62.6 666.6 51.8Q666.'
    '6 41 670.5 31.7Q674.4 22.3 681.4 15.3Q688.5 8.3 697.9 4.3Q707.3 0.4 718.2 0.4Q729.3 0.4 738.7 4.3Q748.1 8.3 755.1 15.3Q762.2 22.3 '
    '766.1 31.7Q770.1 41.1 770.1 51.9Q770.1 62.7 766.1 72.1Q762.2 81.5 755.1 88.6Q748.1 95.6 738.8 99.6Q729.4 103.6 718.5 103.6ZM718.2 '
    '85.5Q727.9 85.5 735 81.2Q742.1 77 746.2 69.4Q750.2 61.9 750.2 51.8Q750.2 44.4 747.9 38.3Q745.7 32.2 741.4 27.7Q737.1 23.2 731.3 20'
    '.8Q725.5 18.4 718.2 18.4Q708.8 18.4 701.6 22.6Q694.5 26.8 690.4 34.3Q686.3 41.8 686.3 51.8Q686.3 59.3 688.7 65.6Q691 71.8 695.2 76'
    '.3Q699.4 80.7 705.3 83.1Q711.2 85.5 718.2 85.5ZM813.9 102 781.5 2H800.6L824.6 79H818.2L841.8 2H856.2L879.8 79H873.3L897.4 2H916.5L'
    '883.9 102H869.6L845.8 25.2H852.1L828.4 102Z'
)
OPEN_A = "M413.1 -4L464.2 102H443.2L413.1 39.6L383.0 102H362.0Z"
ARROW = "M-78 -8L-28 104L-78 78ZM-86 -8V78L-136 104Z"


def logo(c):
    """An arrowhead and the name. Small icons, such as the browser tab's, show only the arrowhead: tab_icon.png."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1056" height="118" viewBox="-136 -11 1056 118">'
        f'<path fill="{c["brand"]}" d="{ARROW}"/><path fill="{c["ink"]}" d="{LETTERS}{OPEN_A}"/></svg>'
    )


def flag(code):
    """The round flag of a country, for the styles."""
    return "data:image/svg+xml;base64," + base64.b64encode((FLAGS / f"{code}.svg").read_bytes()).decode()


def style(c):
    """The styles every page shares. A page's own styles live in its own file."""
    logo_url = "data:image/svg+xml;base64," + base64.b64encode(logo(c).encode()).decode()
    return f"""
<style>
:root {{--bar-full: 4rem; --bar: var(--bar-full);}} /* the height of the top bar, and what shows of it right now */
:root {{--bottom-bar: 0px;}} /* the height of the bar at the bottom of a phone. Whatever sticks to the bottom of the screen stands on it */
/* A phone on its side has its camera on one side. Colors reach the edge there and what is to read keeps clear of it. */
:root {{--side-left: calc(env(safe-area-inset-left, 0px) + 1rem); --side-right: calc(env(safe-area-inset-right, 0px) + 1rem);}}
/* Text sizes, the only ones to use. Nothing goes below --small. All text is Inter, and only the logo, a drawing, is not. */
:root {{
  --page-title: 1.75rem;    /* 28px, bold: one per page */
  --number: 1.75rem;        /* the same: the one main number of a block, such as a price */
  --opening: 2.25rem;       /* 36px, bold: only the line at the top of Home */
  --story: 1.5rem;          /* 24px, bold: only on Home, for the stories */
  --block-title: 1.125rem;  /* 18px, semi-bold (600): titles of blocks, and numbers that stand alone */
  --bar-side: 2.5rem; --bar-text: .9375rem;     /* 15px, medium (500): the top bar and its menus */
  --text: .9375rem;         /* 15px: normal text, buttons, labels and boxes to type in */
  --table: .9375rem;        /* 15px, on phones too: tables, lists of numbers and the labels beside them */
  --small: .8125rem;        /* 13px: notes, dates, units and sources */
}}
@media (max-width: 640px) {{
  /* 16px for text, because an iPhone zooms in on a box with smaller text */
  :root {{--page-title: 1.625rem; --number: 1.625rem; --opening: 1.85rem; --story: 1.9rem; --bar-text: 1rem; --text: 1rem;}}
}}
.block-container {{max-width: 1240px; padding: calc(var(--bar-full) + 1.4rem) max(2.5rem, var(--side-right)) 4rem max(2.5rem, var(--side-left));}}
/* Parts that show nothing in the page itself must not leave a gap */
[data-testid="stLayoutWrapper"]:is(:has(> .st-key-top_bar), :has(> .st-key-bottom_bar), :has(> [class*="st-key-browser-store"])) {{position: absolute;}}
.st-key-open_view, [data-testid="stLayoutWrapper"]:has(> [class*="st-key-script_"]) {{position: absolute;}}
h2, h3 {{letter-spacing: -.01em;}}

/* Text that sets no size of its own. Text inside buttons, labels and the like follows its part. */
[data-testid="stMain"] :is([data-testid="stMarkdown"] [data-testid="stMarkdownContainer"], [data-testid="stHtml"], [data-testid="stAlert"] p) {{font-size: var(--text);}}
.stApp :where([data-testid="stMain"] [data-testid="stHtml"]) :where(p, li, dl, dt, dd) {{font-size: inherit;}} /* weak, so that any class wins */

[data-testid="stMain"] strong {{font-weight: 500;}} /* bold is for titles and main numbers */
[data-testid="stMarkdownContainer"] th {{font-weight: 500;}}
[data-testid="stMarkdownContainer"] table {{border-collapse: collapse; margin: 0 0 1rem; font-size: var(--table);}}
[data-testid="stMarkdownContainer"] :is(th, td) {{text-align: left; vertical-align: top; padding: .45rem .8rem; border: 1px solid {c["line"]};}}

/* A long list of picks grows, so that the place to type is never hidden below it */
[data-testid="stMain"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]) {{max-height: none;}}

/* Streamlit gives the names, choices and values of its controls a size of their own */
.stApp :is([data-testid="stWidgetLabel"], [data-testid="stRadioOption"], [data-testid="stCheckbox"], [data-testid="stSliderThumbValue"], [data-testid="stButtonGroup"]) p,
.stApp [data-testid="stMultiSelectTagsContainer"] span, [data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stSelectboxVirtualDropdown"] *, [data-testid="stTooltipContent"] * {{font-size: var(--text);}}
.st-key-country * {{font-size: var(--bar-text);}}

/* Blocks: every topic on its own white card. The page is tinted once it has one. */
[data-testid="stMain"]:has([class*="st-key-block_"]) {{background: {c["page"]};}}
[class*="st-key-block_"] {{background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 16px; padding: 1.5rem;}}
.block-title {{font-size: var(--block-title); font-weight: 600; line-height: 1.25; margin: 0; padding: 0; color: {c["ink"]};}}
.block-note {{color: {c["muted"]}; font-size: var(--text); line-height: 1.55; margin: .2rem 0 0; max-width: 46em;}}
[data-testid="stElementContainer"]:has(> * > .block-anchor) {{position: absolute;}}
/* BullArrow Pro · Free for Now, beside the title of a part that will be paid later. See blocks.grow_mark */
:is(.block-head, .tl-head):has(> .free-now) > :is(h1, h2) {{display: inline; vertical-align: middle;}}
.free-now {{position: relative; display: inline-block; vertical-align: middle; margin-left: .75rem; font-size: var(--small); line-height: 1.5; color: {c["ink"]};}}
.free-now summary {{position: relative; display: flex; align-items: center; gap: .4rem; min-height: 1.75rem; padding: 0 .65rem; border-radius: 6px; background: {c["tint"]}; color: {c["ink"]}; font-size: var(--small); font-weight: 500; white-space: nowrap; list-style: none; cursor: pointer;}}
.free-now summary::-webkit-details-marker {{display: none;}} .free-now summary::before {{content: ""; position: absolute; inset: -.5rem 0;}}
.free-now summary::after {{content: "i"; box-sizing: border-box; width: 1.35rem; height: 1.35rem; margin: 0 -.2rem; border: 1.4px solid; border-radius: 50%; line-height: 1.2rem; text-align: center; transform: scale(.7); opacity: .7;}}
.free-now > div {{position: absolute; z-index: 20; top: 2.3rem; left: 0; box-sizing: border-box; width: min(20.6rem, calc(100vw - 4.5rem)); padding: 1rem 1.1rem; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px; font-size: var(--text); font-weight: 400;}}
.free-now b {{font-weight: 600;}} .free-now p {{margin: .1rem 0 0 !important; padding: 0; font-size: var(--text); line-height: 1.5; color: {c["ink"]};}} .free-now p + b {{display: block; margin-top: .75rem; padding-top: .75rem; border-top: 1px solid {c["line"]};}}
@media (max-width: 640px) {{.free-now {{display: block; width: max-content; margin: .6rem 0;}} :is(.block-head, .tl-head):has(> .free-now) > :is(h1, h2) {{display: block;}}}}
.block-head, .block-anchor {{scroll-margin-top: calc(var(--bar) + 1.2rem);}}

/* On a tinted page, a part that opens is a white block of its own */
[data-testid="stMain"]:has([class*="st-key-block_"]) [data-testid="stExpander"] details {{background: {c["surface"]};}}
[data-testid="stExpander"] summary p {{font-size: var(--text); font-weight: 500;}}

/* What a term means, in plain words */
.words summary {{cursor: pointer; width: fit-content; color: {c["muted"]}; font-weight: 500; padding: .35rem 0;}}
.words summary:hover {{color: {c["link"]}; text-decoration: underline;}}
.words dl {{display: grid; grid-template-columns: minmax(8rem, 15rem) 1fr; gap: .55rem 1.5rem; margin: .5rem 0 0; line-height: 1.5;}}
.words dt {{font-weight: 500; color: {c["ink"]};}}
.words dd {{margin: 0; color: {c["muted"]};}}

/* The bar across the top of every page. Streamlit's own bar keeps only its settings menu. */
[data-testid="stHeader"] {{background: transparent; height: var(--bar-full);}}
[data-testid="stHeader"], [data-testid="stHeader"] * {{pointer-events: none;}}
[data-testid="stHeader"] :is(button, button *) {{pointer-events: auto;}}
/* The "running" sign would cover the menu button while a page loads */
[data-testid="stStatusWidget"] {{position: fixed; top: auto; bottom: calc(var(--bottom-bar) + 1rem); right: 1.2rem;}}
.st-key-top_bar {{position: fixed; inset: 0 0 auto 0; height: var(--bar-full); padding: 0 max(var(--bar-side), var(--side-right)) 0 max(var(--bar-side), var(--side-left)); z-index: 999980;
  background: {c["surface"]}; border-bottom: 1px solid {c["line"]}; flex-wrap: nowrap; gap: clamp(.6rem, 1.2vw, 1.4rem);}}
/* The app's owner sees extra buttons on Streamlit Cloud. They sit in a corner, so that the bar is the same for everyone. */
[data-testid="stToolbarActions"]:not(:empty) {{position: fixed; bottom: calc(var(--bottom-bar) + 1rem); left: 1rem; background: {c["surface"]};
  border: 1px solid {c["line"]}; border-radius: 12px; padding: .2rem;}}
.st-key-top_bar > * {{width: auto; flex: 0 0 auto;}}
.st-key-top_bar > :has(> .st-key-search) {{flex: 1 1 200px; max-width: 30rem; min-width: 0; position: relative; z-index: 2;}}
.st-key-top_bar > :has(> .st-key-more) {{margin-left: calc(.1rem - clamp(.6rem, 1.2vw, 1.4rem));}} /* as close as the links are to each other */
.st-key-search {{--search-edge: {c["line"]};}}
.st-key-logo a {{padding: 0; background: none;}}
.st-key-logo a::before {{content: ""; width: 154px; height: 21.8px; background: url("{logo_url}") center / contain no-repeat;}}
/* The logo shows the name, and the text stays for screen readers */
.st-key-logo a p {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);}}
/* The country: its flag, its name and an arrow, without a box */
.st-key-country {{width: 6.2rem;}}
[class*="st-key-country_"] {{background: .55rem center / 1.15rem no-repeat; border-radius: 10px;}}
.st-key-country_us {{background-image: url("{flag("us")}");}}
.st-key-country_in {{background-image: url("{flag("in")}");}}
[class*="st-key-country_"]:hover {{background-color: {c["panel"]};}}
.st-key-country :is(.react-aria-ComboBox > div, .stSelectbox select) {{border-radius: 10px; border-color: transparent; background-color: transparent; font-weight: 500; cursor: pointer; padding-left: 1.55rem;}}
.st-key-country .react-aria-ComboBox input {{padding-right: 0;}} .st-key-country .react-aria-ComboBox button {{padding: 0 .2rem 0 0;}}
.st-key-country .stSelectbox select {{padding-left: 2.05rem; padding-right: 1.3rem;}}
.st-key-main_pages {{flex-wrap: nowrap; gap: .1rem;}}
.st-key-main_pages a:not(.st-key-insights_menu *) {{padding: .45rem clamp(.42rem, 2.4vw - 1.8rem, .85rem); border-radius: 10px;}}
.st-key-main_pages a:not(.st-key-insights_menu *):hover {{background: {c["panel"]};}}
.st-key-main_pages a:not(.st-key-insights_menu *) p {{white-space: nowrap; font-size: var(--bar-text); font-weight: 500; color: {c["ink"]};}}
.st-key-page_tabs {{gap: .9rem .4rem;}} /* the links are taller than their boxes, which shows when they wrap */
.st-key-page_tabs a {{padding: .4rem .9rem; border: 1px solid {c["edge"]}; border-radius: 999px;}}
.st-key-page_tabs a p {{text-decoration: none !important; white-space: nowrap;}}
.st-key-page_tab_open a {{background: {c["tint"]}; border-color: {c["accent"]};}}
.st-key-page_tab_open a p {{color: {c["accent"]} !important;}}
[class*="st-key-open_page"] a, [class*="st-key-open_page"] a:hover {{background: {c["tint"]};}}
.st-key-main_pages [class*="st-key-open_page"] a:not(.st-key-insights_menu *) p {{color: {c["accent"]};}}
:root {{--button: {c["accent"]}; --button-edge: {c["edge"]};}}

/* More stands beside the links as one of them. Menu, where the window is narrow, has a thin line around it. */
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"] {{background: none; color: {c["ink"]}; padding: .45rem clamp(.42rem, 2.4vw - 1.8rem, .85rem); border-radius: 10px;}}
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"]:is(:hover, :focus, :active, [aria-expanded="true"]) {{background: {c["panel"]}; color: {c["ink"]};}}
:is(.st-key-open_page_more, .st-key-open_page_insights) [data-testid="stPopoverButton"] {{background: {c["tint"]}; color: {c["accent"]};}}
.st-key-all_pages [data-testid="stPopoverButton"] {{padding: .4rem .8rem; border: 1px solid {c["edge"]};}}
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"] :is(p, span) {{color: inherit;}}
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"] p {{font-size: var(--bar-text); font-weight: 500; white-space: nowrap;}}
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"] > .icon:last-child {{transition: transform .15s;}}
:is(.st-key-more, .st-key-insights, .st-key-all_pages) [data-testid="stPopoverButton"][aria-expanded="true"] > .icon:last-child {{transform: rotate(180deg);}}

/* The menus behind them: a picture, the name, and under More also what the page is for */
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) :is([data-testid="stElementContainer"], [data-testid="stPageLink"]) {{width: 100%;}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) a {{background: none; width: 100%; padding: .4rem .5rem; margin: 0; border-radius: 10px; gap: .7rem; line-height: 1.3;}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) a > span:last-child {{overflow: visible;}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) a:hover {{background: {c["panel"]};}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) [class*="st-key-open_page"] a {{background: {c["tint"]};}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) a p {{font-size: var(--bar-text); font-weight: 500; line-height: 1.3; white-space: normal;}}
:is(.st-key-menu, .st-key-insights_menu, .st-key-full_menu) a :is(.icon, [data-testid="stIconMaterial"]) {{color: {c["accent"]}; font-size: 1.25rem; width: 1.25rem; height: 1.25rem;}}
:is(.st-key-menu, .st-key-insights_menu) {{gap: 1.1rem 1.5rem; flex-wrap: wrap; align-items: flex-start; width: 38rem; max-width: 100%;}}
:is(.st-key-menu, .st-key-insights_menu) > div {{flex: 1 1 100%;}}
:is(.st-key-menu, .st-key-insights_menu) > div > div:has(.menu-group) {{display: grid; grid-template-columns: 1fr 1fr; gap: .1rem 1.5rem;}}
:is(.st-key-menu, .st-key-insights_menu) [data-testid="stElementContainer"]:has(.menu-group) {{grid-column: 1 / -1;}}
:is(.st-key-menu, .st-key-insights_menu) :is([data-testid="stElementContainer"], [data-testid="stPageLink"]) {{height: auto; margin: 0;}}
.st-key-menu > div:last-child > div:has(.menu-group) {{grid-template-columns: 1fr;}} /* Read has one line */
.st-key-menu > div:last-child {{border-top: 1px solid {c["line"]}; padding-top: 1rem;}}
:is(.st-key-menu, .st-key-insights_menu) a p > span {{display: block; margin-top: .1rem; color: {c["muted"]} !important; font-size: var(--small); font-weight: 400;}}
[data-testid="stPopoverBody"]:has(:is(.st-key-menu, .st-key-insights_menu)) {{padding: 1.1rem 1rem 1.2rem;}}
.menu-group {{color: {c["muted"]}; font-size: var(--small); padding: 0 .5rem; margin-bottom: .3rem;}}
/* Insights: our logo and its name on top, then its pages in columns, under the question that they answer */
.st-key-insights_menu {{width: 100%; gap: 1.1rem 1.75rem;}} .st-key-insights_menu > div {{flex: 1 1 0; min-width: 0;}} .st-key-insights_menu > div:first-child {{flex: 1 1 100%;}} .st-key-insights_menu > div:nth-child(4) {{flex: 2 1 1.75rem;}}
.st-key-insights_menu > div > div:has(.menu-group) {{grid-template-columns: minmax(0, 1fr); align-content: start;}} .st-key-insights_menu > div:nth-child(4) > div:has(.menu-group) {{grid-template-columns: repeat(2, minmax(0, 1fr));}}
.st-key-insights_menu .menu-group {{margin: 0 0 .35rem; padding: 0 0 .5rem; border-bottom: 1px solid {c["line"]}; font-weight: 600;}}
.st-key-insights_menu a {{width: auto; margin: 0 -.6rem; padding: .6rem;}} .st-key-insights_menu a p {{font-weight: 600;}} .st-key-insights_menu a p > span {{line-height: 1.4;}} .st-key-insights_menu a p > span strong {{color: {c["ink"]}; font-weight: 600;}} .st-key-insights_menu a :is(.icon, [data-testid="stIconMaterial"]) {{display: none;}}
.st-key-insights_head {{flex-wrap: nowrap; justify-content: space-between;}} .st-key-insights_head > * {{width: auto !important; flex: none !important;}} .st-key-insights_head > :last-child {{margin-left: auto;}} .st-key-insights_head a, .st-key-insights_head a:hover {{margin: 0; padding: .3rem 0; background: none !important;}} .st-key-insights_head a p {{font-weight: 500; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap;}}
.menu-brand {{display: flex; align-items: center; gap: .7rem; white-space: nowrap; line-height: 1.3;}} .menu-brand i {{width: 127px; height: 18px; background: url("{logo_url}") center / contain no-repeat;}} .menu-brand b {{padding-left: .7rem; border-left: 1px solid {c["edge"]}; font-size: var(--block-title); font-weight: 600;}} .menu-brand span {{padding: .15rem .55rem; border-radius: 6px; background: {c["tint"]}; font-size: var(--small); font-weight: 500;}} .menu-promise {{margin: .45rem 0 0 !important; font-size: var(--small); line-height: 1.4; color: {c["muted"]};}}
/* On a phone one line leads to its front page */
/* Insights in the menu of phones and tablets: one line that opens the names of its pages below it */
.st-key-insights_row :is([data-testid="stExpander"], details) {{margin: 0; overflow: hidden; border: 0; border-radius: 12px; background: none;}} .st-key-insights_row details {{border: 1px solid {c["edge"]} !important;}}
.st-key-insights_row summary {{box-sizing: border-box; display: flex; align-items: center; gap: .7rem !important; min-height: 3rem !important; padding: 0 1rem 0 .5rem !important; background: {c["panel"]}; color: {c["ink"]};}} .st-key-insights_row summary p {{font-size: var(--bar-text); font-weight: 600;}} .st-key-insights_row summary :is(.icon, [data-testid="stIconMaterial"]) {{width: 1.25rem; height: 1.25rem; color: {c["accent"]}; font-size: 1.25rem !important;}}
.st-key-insights_row details[open] > summary {{border-bottom: 1px solid {c["line"]};}} .st-key-insights_row details > .stVerticalBlock {{gap: 0; padding: .3rem 0 !important;}}
.st-key-full_menu .st-key-insights_row a {{box-sizing: border-box; align-items: center; min-height: 2.75rem; padding: .32rem .8rem .32rem .5rem; border-radius: 0;}} .st-key-insights_row a p {{line-height: 1.25 !important;}} .st-key-insights_row a p > span {{display: block; margin-top: 1px; color: {c["muted"]} !important; font-size: var(--small); font-weight: 400;}}
.st-key-full_menu .st-key-insights_all a {{padding-left: 2.45rem;}} .st-key-insights_all a p {{text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: .2em;}}
.st-key-full_menu > :has(> .st-key-insights_row), .st-key-insights_row > * {{grid-column: 1 / -1;}}
@media (min-width: 641px) {{.st-key-insights_row details > .stVerticalBlock {{display: grid; grid-template-columns: 1fr 1fr;}} .st-key-insights_row details :is([data-testid="stElementContainer"], [data-testid="stPageLink"]) {{height: auto; margin: 0;}}}}

/* Titles */
.page-title {{font-size: var(--page-title); font-weight: 700; letter-spacing: -.02em; line-height: 1.15;
  margin: 0 0 .45rem; padding: 0;}}
.page-lead {{color: {c["muted"]}; font-size: var(--text); line-height: 1.5; margin: 0; max-width: 46em;}}
.result-title {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em; line-height: 1.2; margin-bottom: .4rem;}}

/* The panel: one per page at most, for the thing that page is about */
.hero {{background: {c["hero"]}; color: {c["hero_text"]}; border-radius: 22px; padding: 1.6rem 1.8rem;
  display: flex; flex-wrap: wrap; align-items: center; gap: 1.5rem 2.5rem;}}
.hero-text {{flex: 1 1 380px; min-width: 0;}}
.finding {{color: {c["hero_text"]}; font-size: var(--page-title); font-weight: 700; line-height: 1.15;
  letter-spacing: -.02em; margin: 0 0 .7rem; padding: 0; text-wrap: balance;}}
.finding span {{display: block;}}
.hero p {{color: {c["hero_muted"]}; font-size: var(--text); line-height: 1.55; margin: 0; max-width: 34em;}}
.hero p b {{color: {c["hero_text"]}; font-weight: 500;}}
.hero figure {{flex: 1 1 400px; min-width: 0; margin: 0;}}
.hero img {{display: block; width: 100%; height: auto;}}
.hero figcaption {{color: {c["hero_muted"]}; font-size: var(--small); line-height: 1.45; margin-top: .5rem;}}

/* Links in text stay underlined, because they are no longer green */
[data-testid="stMarkdownContainer"] a {{color: {c["link"]}; text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: .2em;}}
[data-testid="stMain"] [data-testid="stMultiSelect"] [data-tag] {{background: {c["panel"]}; border: 1px solid {c["line"]}; color: {c["ink"]};}}
[data-testid="stMarkdownContainer"] a:hover {{text-decoration-color: currentColor;}}

/* Buttons. type="primary" is the main one, at most one in each block. type="tertiary" and page links read as links. */
[data-testid^="stBaseButton-"]:not(.st-key-top_bar *) p, [data-testid="stPopoverButton"]:not(.st-key-top_bar *) p,
[data-testid="stPageLink"]:not(.st-key-top_bar *, .st-key-menu *, .st-key-insights_menu *, .st-key-full_menu *) p {{font-size: var(--text);}}
[data-testid="stMain"] :is(input, textarea):not(.st-key-top_bar *) {{font-size: var(--text);}}
[data-testid="stMain"] :is([data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"]) p {{font-weight: 500;}}
[data-testid="stMain"] [data-testid="stBaseButton-secondary"], [data-testid="stPopoverButton"]:not(.st-key-top_bar *) {{border-color: {c["edge"]};}}
[data-testid="stMain"] [data-testid="stBaseButton-secondary"]:hover {{border-color: {c["accent"]}; background: {c["tint"]};}}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"], [data-testid="stPageLink"]:not(.st-key-top_bar *, .st-key-menu *, .st-key-insights_menu *, .st-key-full_menu *) :is(a, p) {{color: {c["link"]};}}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"] p, [data-testid="stPageLink"]:not(.st-key-top_bar *, .st-key-menu *, .st-key-insights_menu *, .st-key-full_menu *) p {{font-weight: 500; text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: .2em;}}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"]:hover p, [data-testid="stPageLink"]:not(.st-key-top_bar *, .st-key-menu *, .st-key-insights_menu *, .st-key-full_menu *):hover p {{text-decoration-color: currentColor;}}

/* White on the bright green of dark mode is hard to read */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{color: {c["on_accent"]};}}

/* A finger that moves up or down over a drawing scrolls the page. See search_box/page.js too. */
.js-plotly-plot .plotly :is(.drag, .nsewdrag, svg) {{touch-action: pan-y !important;}}

/* The line under every page */
.st-key-footer {{align-items: center; padding-top: 1.5rem; gap: .4rem;}}
.terms-line {{color: {c["muted"]}; font-size: var(--small); line-height: 1.55; text-align: center; text-wrap: balance; max-width: 62em; margin: 0 auto !important;}}

/* Neutral notice, so that warnings don't bring in a second color */
.notice {{background: {c["tint"]}; border-radius: 14px; padding: 1rem 1.2rem; line-height: 1.5;}}
.pixel {{position: absolute; width: 1px; height: 1px; opacity: 0;}}

[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {{color: {c["muted"]}; font-size: var(--table);}}
[data-testid="stMetricValue"] {{font-size: var(--number); font-weight: 700; letter-spacing: -.02em;}}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5; opacity: 1;}}
[data-testid="stVerticalBlock"].st-key-kpis {{padding: .6rem 0;}}

/* Tabs as plain words with a line under the open one */
[data-testid="stTabs"] [role="tablist"] {{gap: 1.7rem; border-bottom: 1px solid {c["line"]};}}
[data-testid="stTab"] {{padding: .6rem 0 .7rem; height: auto; color: {c["muted"]};
  border-bottom: 2px solid transparent; margin-bottom: -1px;}}
[data-testid="stTab"] p {{font-size: var(--text); font-weight: 500;}}
[data-testid="stTab"][aria-selected="true"] {{color: {c["ink"]}; border-bottom-color: {c["accent"]};}}
[data-testid="stTabs"] :is(.react-aria-SelectionIndicator, [data-baseweb="tab-highlight"],
  [data-baseweb="tab-border"]) {{display: none;}}

/* On a computer the bar has two rows: the logo and a wide search in the middle, then the main pages under it. search_box/page.js sets
   data-scrolled while someone reads on. The pages then go until they scroll back up, unless More is open or the keyboard is on them. */
@media (min-width: 1241px) {{
  :root {{--bar-side: clamp(1.5rem, 9vw - 6.5rem, 2.5rem); --bar-full: 6.15rem; --row: 3.65rem; --links: 2.45rem; --pad: .75rem;}}
  :root[data-scrolled]:not(:has(.st-key-top_bar :is(.st-key-more, .st-key-insights) [aria-expanded="true"], .st-key-main_pages a:focus-visible)) {{--bar: var(--row);}}
  .st-key-top_bar {{height: var(--bar); flex-wrap: wrap; align-content: flex-start; row-gap: 0; transition: height .2s;}}
  .st-key-top_bar > * {{height: var(--row); display: flex; flex-direction: column; justify-content: center;}}
  .st-key-top_bar > * > [data-testid="stVerticalBlock"] {{justify-content: center;}} .st-key-main_pages {{align-items: center;}} /* Streamlit stretches them to the row */
  .st-key-top_bar::after {{content: ""; order: 1; flex: 0 0 100%;}} /* ends the first row */
  .st-key-top_bar > :has(> .st-key-search) {{position: absolute; top: 0; left: 50%; width: min(46rem, 54vw); max-width: none; margin-left: calc(min(46rem, 54vw) / -2);}}
  .st-key-search {{--search-tall: 2.6rem;}}
  .st-key-top_bar > :has(> .st-key-country) {{margin-left: auto;}}
  .st-key-top_bar > :is(:has(> .st-key-main_pages), :has(> .st-key-more)) {{order: 2; height: var(--links); transition: opacity .15s, visibility .15s;}}
  .st-key-top_bar > :has(> .st-key-main_pages) {{margin-left: auto;}} .st-key-top_bar > :has(> .st-key-more) {{margin-right: auto;}} /* in the middle, under the search */
  :root[data-scrolled]:not(:has(.st-key-top_bar :is(.st-key-more, .st-key-insights) [aria-expanded="true"], .st-key-main_pages a:focus-visible)) .st-key-top_bar > :is(:has(> .st-key-main_pages), :has(> .st-key-more)) {{opacity: 0; visibility: hidden;}}
  .st-key-main_pages a:not(.st-key-insights_menu *), :is(.st-key-more, .st-key-insights) [data-testid="stPopoverButton"] {{position: relative; box-sizing: border-box; height: var(--links); min-height: 0; padding: 0 var(--pad);}}
  .st-key-main_pages a:not(.st-key-insights_menu *) p, :is(.st-key-page_more, .st-key-page_insights) [data-testid="stPopoverButton"] {{color: {c["muted"]};}}
  .st-key-main_pages a:not(.st-key-insights_menu *), .st-key-main_pages a:not(.st-key-insights_menu *):hover, :is(.st-key-more, .st-key-insights) [data-testid="stPopoverButton"]:is(*, :hover, :focus, :active, [aria-expanded="true"]) {{background: none !important;}}
  .st-key-main_pages > :has(> .st-key-insights) {{margin-block: -4px;}} /* the links reach that far over their boxes, so it stands level with them */
  .st-key-main_pages a:not(.st-key-insights_menu *):hover p {{color: {c["ink"]};}}
  /* Home is an icon. Its name is there for screen readers */
  .st-key-main_pages a:not(.st-key-insights_menu *):has(:is(.icon, [data-testid="stIconMaterial"])) {{gap: 0;}} .st-key-main_pages a:not(.st-key-insights_menu *):has(:is(.icon, [data-testid="stIconMaterial"])) p {{position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);}}
  .st-key-main_pages a:not(.st-key-insights_menu *) :is(.icon, [data-testid="stIconMaterial"]) {{width: 1.25rem; height: 1.25rem; font-size: 1.25rem; color: {c["muted"]};}} .st-key-main_pages :is(a:hover, .st-key-open_page a) :is(.icon, [data-testid="stIconMaterial"]) {{color: {c["ink"]};}}
  /* What a page is for, once the mouse rests on its name or the keyboard gets there. Nothing in it can be pressed: the name leads to the page */
  .st-key-main_pages [data-testid="stVerticalBlock"] {{position: relative;}}
  .st-key-main_pages [data-testid="stElementContainer"]:has(.hint) {{position: absolute; top: 100%; left: 50%; width: 0; height: 0; pointer-events: none;}}
  .hint {{position: absolute; top: .35rem; left: 0; transform: translateX(-50%); z-index: 5; box-sizing: border-box; width: 17rem; padding: .8rem .9rem; display: flex; flex-wrap: wrap; gap: .7rem; align-items: center;
    background: {c["surface"]}; border: 1px solid {c["line"]}; border-radius: 12px; box-shadow: 0 8px 24px rgba(0, 0, 0, .1); opacity: 0; visibility: hidden; transition: opacity .12s, visibility .12s;}}
  .hint span {{flex: none; width: 1.4rem; height: 1.4rem; overflow: hidden; font: 400 1.4rem/1 "Material Symbols Rounded"; font-feature-settings: "liga"; color: {c["ink"]};}}
  .hint p {{flex: 1; margin: 0; font-size: var(--small); line-height: 1.4; text-wrap: balance; color: {c["ink"]};}}
  .hint ul {{flex: 1 0 100%; margin: 0; padding: .6rem 0 0; border-top: 1px solid {c["line"]}; list-style: none;}} /* what is new there, from fast_site/site.js */
  .hint li {{display: flex; justify-content: space-between; gap: .8rem; margin: 0; padding: .12rem 0; font-size: var(--small); line-height: 1.4; color: {c["ink"]};}}
  .hint li i {{font-style: normal;}} .hint li b {{font-weight: 600; white-space: nowrap;}} .hint li i:only-child {{font-weight: 600;}}
  .hint small {{flex: 1 0 100%; margin-top: -.4rem; font-size: var(--small); line-height: 1.4; color: {c["muted"]};}}
  .hint .up {{color: {c["up"]};}} .hint .down {{color: {c["map_down"]};}}
  .st-key-main_pages [data-testid="stVerticalBlock"]:is(:hover, :has(a:focus-visible)) .hint {{opacity: 1; visibility: visible; transition-delay: .35s;}}
  /* The open page, marked like the open tab of a page */
  .st-key-main_pages .st-key-open_page a:not(.st-key-insights_menu *) p, :is(.st-key-open_page_more, .st-key-open_page_insights) [data-testid="stPopoverButton"] p {{color: {c["ink"]}; font-weight: 600;}}
  :is(.st-key-main_pages .st-key-open_page a:not(.st-key-insights_menu *), :is(.st-key-open_page_more, .st-key-open_page_insights) [data-testid="stPopoverButton"])::after {{content: ""; position: absolute; inset: auto var(--pad) 0; height: 3px; background: {c["accent"]};}}
  /* Insights stands out by a gray back, which gets an edge on its own pages */
  .st-key-insights [data-testid="stPopoverButton"]:is(*, :hover, :focus, :active, [aria-expanded="true"]) {{margin: 0 clamp(0rem, 2vw - 1.7rem, .2rem); padding: 0 .6rem; color: {c["ink"]}; isolation: isolate;}}
  .st-key-insights [data-testid="stPopoverButton"]::before {{content: ""; position: absolute; z-index: -1; inset: calc(50% - 1.05rem) 0; border-radius: 10px; background: {c["stripe2"]};}} .st-key-insights [data-testid="stPopoverButton"]:is(:hover, [aria-expanded="true"])::before {{background: {c["line"]};}}
  .st-key-insights .st-key-open_page_insights [data-testid="stPopoverButton"]::before {{box-shadow: inset 0 0 0 1.5px {c["accent"]};}} .st-key-insights .st-key-open_page_insights [data-testid="stPopoverButton"]::after {{display: none;}}
}}
.st-key-bottom_bar {{display: none;}}
/* With less room, one menu holds every page and the direct links go */
.st-key-top_bar > :has(> .st-key-all_pages) {{display: none;}}
@media (max-width: 1240px) {{
  .st-key-top_bar > :is(:has(> .st-key-main_pages), :has(> .st-key-more)) {{display: none;}}
  .st-key-top_bar > :has(> .st-key-country) {{margin-left: auto;}}
  .st-key-top_bar > :has(> .st-key-all_pages) {{display: flex; order: 5;}}
  .st-key-top_bar > :has(> .st-key-search) {{max-width: 36rem;}}
  /* Read stands under Find Stocks, so that the columns end about level */
  .st-key-full_menu {{display: grid; grid-template-columns: repeat(3, 12.5rem); gap: 1.4rem 1rem; align-items: start;}}
  .st-key-full_menu > div:nth-last-child(4) {{grid-row: span 2;}}
  .st-key-full_menu > div {{gap: .1rem;}}
}}
/* On a phone the bar has two rows, the logo with the menu and then the search. search_box/page.js sets data-scrolled
   while someone reads on, and the first row then slides away until they scroll back up. */
@media (max-width: 640px) {{
  :root {{--bar-full: 7.1rem;}}
  :root {{--bottom-bar: calc(3.5rem + env(safe-area-inset-bottom, 0px));}}
  :root[data-scrolled] {{--bar: 3.5rem;}}
  .block-container {{padding: calc(var(--bar-full) + .75rem) .75rem 3rem;}}
  [data-testid="stToolbar"] {{display: none;}}
  .st-key-top_bar {{height: var(--bar-full); padding: .45rem .9rem .6rem; flex-wrap: wrap; align-content: space-between; gap: 0;
    transition: transform .2s;}}
  :root[data-scrolled] .st-key-top_bar {{transform: translateY(calc(var(--bar) - var(--bar-full)));}}
  .st-key-top_bar > :has(> .st-key-search) {{order: 3; flex: 0 0 100%;}}
  .st-key-top_bar > :has(> .st-key-country) {{margin-left: auto; margin-right: .4rem;}}
  .st-key-top_bar > :has(> .st-key-all_pages) {{order: 2;}}
  /* The name, the country and the menu share one row, so on a small phone the name and the gaps shrink */
  .st-key-logo a::before {{width: clamp(92px, 52vw - 78px, 142px);}}
  .st-key-all_pages [data-testid="stPopoverButton"] {{padding: .4rem clamp(.4rem, 2.3vw, .8rem); min-height: 2.75rem;}}
  .st-key-country :is(.react-aria-ComboBox > div, .stSelectbox select) {{min-height: 2.75rem;}}
  /* While the menu covers the page, its button says how to leave it */
  .st-key-all_pages [data-testid="stPopoverButton"][aria-expanded="true"] p {{position: relative; visibility: hidden;}}
  .st-key-all_pages [data-testid="stPopoverButton"][aria-expanded="true"] p::after {{content: "Close"; position: absolute; left: 0; visibility: visible;}}
  .st-key-all_pages [data-testid="stPopoverButton"][aria-expanded="true"] :is(.icon, [data-testid="stIconMaterial"], svg) {{visibility: hidden;}}
  /* The menu takes the screen under the first row */
  [data-testid="stPopoverBody"]:has(.st-key-full_menu) {{position: fixed !important; transform: none !important; inset: 3.5rem 0 var(--bottom-bar) 0 !important;
    width: 100% !important; max-width: none !important; max-height: none !important; border-radius: 0; border-width: 1px 0 0; padding: .9rem .9rem max(2rem, 5rem - var(--bottom-bar));
    overflow-y: auto; overscroll-behavior: contain; background: {c["surface"]}; box-shadow: none;}}
  .st-key-full_menu {{display: flex; flex-direction: column; gap: 0; align-items: stretch;}}
  .st-key-full_menu > div {{border-top: 1px solid {c["line"]}; padding: .85rem 0 .55rem;}}
  .st-key-full_menu > div:first-child {{border-top: 0; padding-top: 0;}}
  /* Two equal columns, because the longest name is on the left in one country and on the right in the other */
  .st-key-full_menu > div > div:has(.menu-group) {{display: grid; grid-template-columns: minmax(0, 1fr) var(--second, 50%); gap: 0;}}
  .st-key-full_menu [data-testid="stElementContainer"]:has(.menu-group) {{grid-column: 1 / -1;}}
  .st-key-full_menu a {{min-height: 2.75rem; padding: .3rem .35rem; gap: .6rem;}}
  .st-key-full_menu a p {{font-size: var(--bar-text); white-space: nowrap;}}
  .st-key-full_menu :is([data-testid="stElementContainer"], [data-testid="stPageLink"]) {{height: auto; margin: 0;}}
  .menu-group {{margin-bottom: 0; padding: 0 .35rem;}}
  .st-key-account_in_menu a, .st-key-account_in_menu a:hover {{justify-content: center; background: {c["accent"]};}}
  .st-key-account_in_menu a :is(p, [data-testid="stIconMaterial"]) {{color: {c["on_accent"]} !important;}}
  /* Home and the four main pages, always within reach of a thumb. A border keeps the page's end clear of the bar, because pages set
     paddings of their own. Safari colors its own bar like this one, so the background reaches the edge. */
  .block-container {{border-bottom: var(--bottom-bar) solid transparent;}}
  :root, [data-testid="stMain"] {{scroll-padding-bottom: var(--bottom-bar);}}
  .st-key-bottom_bar {{display: flex; position: fixed; inset: auto 0 0 0; z-index: 999970; box-sizing: border-box; width: auto; height: var(--bottom-bar); padding: 0 .25rem env(safe-area-inset-bottom, 0px);
    flex-wrap: nowrap; align-items: stretch; gap: 0; background: {c["surface"]}; border-top: 1px solid {c["line"]};}}
  .st-key-bottom_bar > * {{flex: 1 1 0; width: 0; min-width: 0;}}
  .st-key-bottom_bar :is([data-testid="stElementContainer"], [data-testid="stPageLink"]) {{width: 100%; height: 100%; margin: 0;}}
  .st-key-bottom_bar a, .st-key-bottom_bar a:hover {{box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; align-items: center; gap: .1rem; width: 100%; height: 3.45rem; margin: 0; padding: 0; border-radius: 0; background: none !important;
    -webkit-tap-highlight-color: transparent; touch-action: manipulation;}}
  .st-key-bottom_bar a > span {{overflow: visible;}}
  .st-key-bottom_bar a p {{margin: 0; font-size: var(--small) !important; font-weight: 500; line-height: 1.2; white-space: nowrap; text-decoration: none !important; color: {c["muted"]} !important;}}
  .st-key-bottom_bar a :is(.icon, [data-testid="stIconMaterial"]) {{box-sizing: border-box; width: 3.4rem; height: 1.75rem; padding: .15rem 0; border-radius: 999px; font-size: 1.45rem; line-height: 1.45rem; text-align: center; color: {c["muted"]};}}
  .st-key-bottom_bar a:active :is(.icon, [data-testid="stIconMaterial"]) {{background: {c["panel"]};}}
  .st-key-bottom_bar [class*="st-key-open_page"] a :is(.icon, [data-testid="stIconMaterial"]) {{background: {c["tint"]}; color: {c["accent"]};}}
  .st-key-bottom_bar [class*="st-key-open_page"] a p {{color: {c["accent"]} !important; font-weight: 600;}}
  /* A row of choices stays one row that slides sideways, and fingers get enough to hit */
  [data-testid="stButtonGroup"] [role="radiogroup"]:has([data-variant="segmented_control"]) {{flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none;}}
  [data-testid="stButtonGroup"] button[data-variant] {{flex: none; min-height: 2.6rem;}}
  /* The buttons of a table or drawing can't wait for a mouse on a phone, and would cover the words above */
  [data-testid="stElementToolbar"], .modebar-container {{display: none !important;}}
  [data-testid="stMarkdownContainer"] table {{display: block; overflow-x: auto;}}
  .st-key-kpis [data-testid="stHorizontalBlock"] {{flex-direction: row; flex-wrap: wrap;}}
  .st-key-kpis [data-testid="stColumn"] {{flex: 1 1 40%; min-width: 40%;}}
  [class*="st-key-block_"] {{padding: 1.1rem 1rem; border-radius: 14px;}}
  .words dl {{grid-template-columns: 1fr; gap: 0;}}
  .words dd {{margin-bottom: .7rem;}}
  .hero {{padding: 1.5rem 1.3rem; border-radius: 18px;}}
  [data-testid="stTabs"] [role="tablist"] {{gap: 1.2rem;}}
}}
@media (max-width: 359px) {{ /* the smallest phones: the country gives up some room too */
  .st-key-top_bar .st-key-country, .st-key-top_bar > :has(> .st-key-country) {{width: 5.8rem !important; min-width: 0;}}
  .st-key-top_bar .st-key-country * {{min-width: 0;}}
  .st-key-top_bar > :has(> .st-key-country) {{margin-right: 0;}}
  .st-key-logo a::before {{width: 86px;}}
}}
@media (max-width: 374px) {{.st-key-full_menu {{}} .st-key-full_menu a p {{font-size: var(--table);}}}}
@media (max-width: 359px) {{.st-key-full_menu {{--second: 50%;}} .st-key-full_menu a p {{white-space: normal;}}}}
@media print {{.st-key-bottom_bar {{display: none !important;}}}}
</style>
"""
