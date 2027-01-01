"""The button on Charts that makes the chart dark, and the box that the chart stands on.

Every page is white, the chart too. A visitor who likes a dark chart, as traders' screens have, can pick it:

    box, colors = page_look.dark_box("chart", page_look.chart_is_dark())
    with box:
        st.html(f'<p style="color: {colors["muted"]}">...</p>')

The pick stays in the browser. A chart that was made dark is white for a moment until the browser has answered. A
cookie would be known earlier, but Streamlit's hosting keeps cookies from the app. The finished pages of fast_site/ do
use one, which their own script reads.
"""

import streamlit as st

import browser_store
import look

COOKIE = "bullarrow_look"  # on the finished pages only, where it makes the whole site dark
KEY = "look"  # what browser_store.py calls the pick
ICONS = {"Light": ":material/light_mode:", "Dark": ":material/dark_mode:"}
BOX = "dark_box_"  # how the key of every such box starts


def dark_box(name, dark=True):
    """A container on a dark background, and the colors for what goes into it. With dark=False, it is a light one."""
    c, key = look.colors(dark), BOX + name
    st.html(f"""<style>
.st-key-{key} {{background: {c["surface"]}; color: {c["ink"]}; border: 1px solid {c["line"]}; border-radius: 12px; padding: 1rem;}}
@media (max-width: 640px) {{.st-key-{key} {{padding: .6rem;}}}}
</style>""")
    return st.container(key=key), c


def draw_site_switch():
    """The moon or sun below Account, on every page: light or dark for the whole site. Only the finished pages of fast_site/ have it, see writing.py."""


def kept():
    return browser_store.read(KEY)


def chart_is_dark():
    """Whether the visitor has made the chart dark. Asks the browser, so call it once a run."""
    return kept() == "dark"


def draw_switch(dark):
    """The button for the chart. It names what it leads to."""
    other = "Light" if dark else "Dark"
    st.button(f"{other} Chart", icon=ICONS[other], key="look_switch", on_click=browser_store.write, args=(KEY, other.lower()))
