"""The parts of a page that need a free account, with what everybody else sees in their place: what the part is, and that an account is free.

    members.part("estimates", "Our Own Estimates", "What we expect ...", draw)      draw() for members, an invitation for others
    members.only(draw)                                                                 for members, and nothing for others
    members.html_for(inside, outside)                                                  the same for a piece of HTML

What everybody can see stays outside of these. That a warning exists is never kept from anyone, only its details are.

On the Streamlit site the server knows who is signed in and draws one of the two. A page of bullarrow.com is the same file for
everybody, so it holds both, and site.css shows the right one. worker.js takes the members' parts out of the file for visitors who aren't signed in.
"""

import contextlib
import html

import streamlit as st

import country_choice
import look
from settings import ACCOUNT_PAGES

IN_FILES = False  # fast_site turns it on where a page holds both
SIGNED_IN = False  # there, runner.py sets it for the visitor whose browser draws the page
ONE_VISITOR = False  # there, whether that browser draws it, which then needs only the parts that this visitor sees
INSIDE, OUTSIDE = "signed_in_part_", "signed_out_part_"  # how the names of their containers start. site.css and worker.js look for these
NOTE = "Opening an account is free. No card needed."


def whole_pages():
    """The pages that need an account as a whole. Where the strategies were tested, everybody sees how they did, and only their lists of stocks are for members."""
    return ACCOUNT_PAGES - {"Strategies"} if country_choice.current().tested_strategies else ACCOUNT_PAGES


def _shown():
    """(whether to draw what members see, whether to draw what others see)"""
    if IN_FILES:
        return not ONE_VISITOR or SIGNED_IN, not (ONE_VISITOR and SIGNED_IN)
    import account  # here, as it uses pages that use this file
    asks = account.asks_for_accounts()
    return not asks, asks


def has_outsiders():
    """Whether what is drawn now is also, or only, for visitors without an account."""
    return IN_FILES or _shown()[1]


def is_outsider():
    """Whether this one visitor has no account, on a site that asks for one."""
    return not SIGNED_IN if IN_FILES else has_outsiders()


def _place(name):
    return st.container(key=name) if IN_FILES else contextlib.nullcontext()


def part(key, title, text, draw, first=None, small=False, after=None):
    """first() draws what others see of it before the invitation, such as the first lines of a list, and after() what they see below it. A small invitation is one line,
    for a page that has a large one already."""
    inside, outside = _shown()
    if inside:
        with _place(INSIDE + key):
            draw()
    if outside:
        with _place(OUTSIDE + key):
            if first:
                first()
            (remind if small else invite)(title, text)
            if after:
                after()


def only(key, draw):
    if _shown()[0]:
        with _place(INSIDE + key):
            draw()


def html_for(inside, outside):
    members, others = _shown()
    if members and others:
        return f'<div class="st-key-{INSIDE}html">{inside}</div><div class="st-key-{OUTSIDE}html">{outside}</div>'
    return inside if members else outside


def remind(title, text):
    c = look.colors(False)
    st.html(f"""<style>.members-line {{margin: 0; padding: 2px 0; font-size: var(--text); line-height: 24px; color: {c["muted"]};}} .members-line b {{font-weight: 600; color: {c["ink"]};}}
.members-line a {{display: inline-block; padding: 4px 0; font-weight: 500; color: {c["accent"]}; text-underline-offset: 3px;}}</style><p class="members-line"><b>{html.escape(title)}</b> {html.escape(text)} <a href="/account" target="_self">See It With a Free Account</a></p>""")


def invite(title, text):
    c = look.colors(False)
    st.html(f"""<style>
.members {{display: flex; flex-wrap: wrap; align-items: center; gap: .8rem 1.6rem; padding: 1rem 1.2rem; border-radius: 12px; background: {c["tint"]}; color: {c["ink"]}; font-size: var(--text); line-height: 1.5;}}
.members div {{flex: 1 1 18rem;}}
.members :is(b, p) {{display: block; margin: 0; padding: 0; font-size: var(--text);}} .members b {{font-weight: 600;}}
.members .join {{display: block; text-align: center; padding: .65rem 1.1rem; border-radius: 12px; background: {c["accent"]}; color: {c["on_accent"]}; font-weight: 500; text-decoration: none;}}
.members .join:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
.members small {{display: block; margin-top: .3rem; font-size: var(--small); color: {c["muted"]};}}
@media (max-width: 640px) {{.members > span {{flex: 1 1 100%;}} .members small {{text-align: center;}}}}
</style><div class="members"><div><b>{html.escape(title)}</b><p>{html.escape(text)}</p></div><span><a class="join" href="/account" target="_self">Create Your Free Account</a><small>{NOTE}</small></span></div>""")
