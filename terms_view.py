"""The Disclaimer and Terms: the page, the line under every page, and the notice a first-time visitor accepts.

Every word of it is in this file, for both sites and both countries. The other pages don't need a disclaimer of their own.

- LINE stands under every page, next to the links to the whole text and to Privacy.
- NOTICE lies at the bottom of the screen until the visitor presses I Agree. The page stays usable meanwhile. The code for the
  browser is in visitor_tools/agree.js, and the browser keeps VERSION as the answer.
- SECTIONS is the page itself.

Keep it true, like the Privacy page. After a change that matters, set VERSION to the new date, and everyone is asked again.
No lawyer has checked it. A lawyer also has to add which law applies and who owns the site.
"""

import datetime as dt
import html
import os

import streamlit as st

import blocks
import tool_data
import visitor_tools
from settings import BRAND, INSTAGRAM

VERSION = "2026-12-27"
TITLE = "Disclaimer and Terms"
PAGE = "terms"  # its address
SITE = "bullarrow.com"
MOST_WE_PAY = "100 US dollars"

LINE = (
    f"{BRAND} is for information and learning only. It is not investment advice, and nothing here is a recommendation to buy, sell or hold anything. "
    f"You can lose money when you invest. Data can be late or wrong. {BRAND} is not a registered investment adviser, research analyst or broker."
)
NOTICE = (
    f"{BRAND} gives information, not investment advice. You can lose money when you invest, and what you do with your money is your own decision and risk."
)
NOTICE_ON_PHONES = "Not investment advice. You can lose money."
AGREE = "I Agree"
# Each is (key, title, text)
SECTIONS = [
    ("advice", "Information, Not Advice", f"""
Everything on {BRAND} is general information. None of it is written for you personally. That includes prices, scores, rankings, screens, strategies, test results, warning signs, forecasts, news, option examples and what well-known investors own.

- **Nothing here is a recommendation** to buy, sell or hold a stock, fund, option or anything else. That is also true where a page lists the stocks that match a strategy's rules or says what looks good or bad.
- **We don't know you.** {BRAND} doesn't know your goals, income, debts, taxes or how much you can afford to lose. When you enter a portfolio, the pages do math with it. They don't judge what is right for you.
- **Using {BRAND} doesn't make us your adviser**, broker or anyone else who has to look after your money.

Before you act, check the facts yourself and think about asking a licensed adviser. You can look one up at [adviserinfo.sec.gov](https://adviserinfo.sec.gov) in the USA and at [sebi.gov.in](https://www.sebi.gov.in) in India.
"""),
    ("registered", "We Are Not Registered", f"""
{BRAND} is not registered as an investment adviser, broker or dealer with the US Securities and Exchange Commission (SEC) or any US state. It is not registered as an investment adviser, research analyst or stock broker with the Securities and Exchange Board of India (SEBI).

No regulator or stock exchange has reviewed or approved this website. {BRAND} doesn't hold money, take orders or trade for anyone.
"""),
    ("risk", "You Can Lose Money", """
- **Any investment can lose value**, and you can lose everything you put in. With some option trades you can lose more than you put in.
- **The past doesn't tell the future.** A stock or strategy that did well can do badly from now on.
- **Test results are not real results.** They show what a set of rules would have earned with past prices. Nobody traded that way, the rules were chosen with some knowledge of the past, and taxes and some costs are left out.
- **Forecasts are opinions** of the analysts who made them, and they are often wrong.
"""),
    ("data", "The Data Can Be Wrong", f"""
Prices, figures and news come from other companies and from public filings. They can be late, incomplete or wrong, and our own calculations can have mistakes. Pages can also be out of reach at any time.

{BRAND} is offered as it is, without a promise that it is correct, complete, up to date or fit for any purpose. Check a number in the company's own reports, and a price with your broker, before you rely on it.
"""),
    ("responsibility", "What We Are Not Responsible For", f"""
**You alone decide what to do with your money, and you carry the risk.** As far as the law allows, {BRAND} and the people who run it are not responsible for any loss that comes from using this website, from relying on anything on it, or from not being able to use it. That includes investment losses, missed profits, lost data and any indirect loss, even if we knew that it could happen.

If a court still finds us responsible, the most we owe you in total is what you paid us in the 12 months before, or {MOST_WE_PAY} if that is more, as far as the law allows such a limit.

Some responsibility can't be excluded by law, such as for fraud or harm done on purpose. Nothing here tries to do that, and nothing here takes away rights that securities or consumer laws give you.
"""),
    ("interests", "Our Own Interests", f"""
The people who run {BRAND} may own investments that appear on it. No company, fund or investor pays to appear here or to be shown in a better light. Names and logos belong to their owners, who have not approved {BRAND} and have nothing to do with it.
"""),
    ("charts", "Using Our Charts", f"""
Some charts have a button that says Use This Chart. **You may publish the picture it gives you for free**, on paper or online, also in work you are paid for. You don't have to ask us first.

- **Keep the picture whole.** You may make it larger or smaller. Don't change, crop or cover it. "Source: {BRAND}" and "{SITE}" must stay easy to read.
- **Don't suggest that {BRAND} supports** you, a product, a person or an investment.
- **Don't sell the pictures on their own** or as a collection.
- **A chart shows what was known on its date.** We don't update copies, and it can have mistakes. It is information, not investment advice.

We can take the button away from a chart at any time. What you published before that, under these rules, can stay. These rules cover only the pictures from that button, and not the prices, logos or anything else on {BRAND}.
"""),
    ("use", "Using the Website", f"""
- {BRAND} is for your own personal use. Don't copy or sell its data in bulk, and don't try to break or overload it.
- If you are under 18, use it only with a parent or guardian who accepts these terms for you.
- We are not responsible for other websites that we link to.
- If local law where you live doesn't allow a service like this, please don't use it.
- If one part of these terms turns out not to be valid, the rest still counts.
- If these terms change in a way that matters, the new date appears at the top and we ask you to accept them again.
"""),
]


def updated():
    day = dt.date.fromisoformat(VERSION)
    return f"{day:%B} {day.day}, {day.year}"


def draw_terms(contact=""):
    """contact is the address that visitors can write to, if there is one."""
    with blocks.block("intro"):
        tool_data.page_title(TITLE, f"What {BRAND} is, what it is not, and who carries the risk. In effect since {updated()}.")
        st.markdown(
            "**In short:**\n\n"
            f"- {BRAND} gives information. It does not give investment advice.\n"
            "- You can lose money when you invest, and the data here can be wrong.\n"
            "- Your decisions are your own, and as far as the law allows, we are not responsible for losses."
        )
    for key, title, text in SECTIONS:
        with blocks.block(key, title):
            st.markdown(text.strip())
    if contact:
        with blocks.block("contact", "Questions"):
            st.markdown(f"Write to {contact}.")


def prices_line():
    """Whose prices the pages show, with the link that Twelve Data's terms ask for. Empty while its prices are off, see twelve_data.py and twelve_history.py."""
    if "twelve" not in (os.environ.get("PRICES_FROM"), os.environ.get("HISTORY_FROM")):
        return ""
    return ' US prices: Data provided by <a href="https://twelvedata.com" target="_blank" rel="noopener">Twelve Data</a>.'


def draw_line(pages):
    """What stands under every page."""
    st.html(f'<p class="terms-line">{html.escape(LINE)}{prices_line()}</p>')
    with st.container(key="footer_links", horizontal=True, horizontal_alignment="center"):
        st.page_link(pages[TITLE], label=TITLE)
        st.page_link(pages["Privacy"], label="Privacy")
        st.page_link(INSTAGRAM, label="Instagram")


def agree_by(action):
    """The sentence that stands above a button which also accepts the terms, such as the ones to sign in."""
    return f"{action}, you accept the [{TITLE}]({PAGE})."


def notice_style(c):
    return f"""<style>
.terms-notice[hidden] {{display: none;}}
.terms-notice {{position: fixed; z-index: 900; inset: auto 0 var(--bottom-bar, 0px) 0; box-sizing: border-box; padding: 1rem max(1.25rem, var(--side-right, 0px)) calc(1rem + env(safe-area-inset-bottom)) max(1.25rem, var(--side-left, 0px));
  background: {c["surface"]}; color: {c["ink"]}; border-top: 1px solid {c["edge"]}; box-shadow: 0 -6px 24px rgba(0, 0, 0, .12); font-family: Inter, sans-serif; font-size: var(--text); line-height: 1.5;}}
.terms-notice > div {{max-width: 68rem; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 1rem 2rem;}}
.terms-notice p {{margin: 0 !important; font-size: var(--text);}} .terms-notice p + p {{margin-top: .3rem !important;}}
.terms-notice a {{color: {c["ink"]}; font-weight: 500; text-decoration: underline; text-underline-offset: .2em;}}
.terms-notice button {{flex: none; font: inherit; font-weight: 500; cursor: pointer; min-height: 2.75rem; padding: .5rem 1.5rem; border: 0; border-radius: 12px; background: {c["accent"]}; color: {c["on_accent"]};}}
.terms-notice :is(a, button):focus-visible {{outline: 2px solid {c["ink"]}; outline-offset: 2px;}}
.terms-notice .short {{display: none;}}
/* On a phone it says the same in fewer words beside the button, so that it covers little of the page */
@media (max-width: 640px) {{
  .terms-notice {{padding: .5rem .9rem calc(.5rem + max(0px, env(safe-area-inset-bottom, 0px) - var(--bottom-bar, 0px)));}}
  .terms-notice > div {{gap: .9rem;}}
  .terms-notice .long {{display: none;}} .terms-notice .short {{display: inline;}}
  .terms-notice :is(div, p) {{font-size: var(--small); line-height: 1.35;}} .terms-notice p, .terms-notice div p + p {{display: inline; margin: 0 !important;}}
  .terms-notice button {{padding: .5rem 1.1rem;}}
}}
@media print {{.terms-notice {{display: none;}}}}
</style>"""


def notice_html():
    """Hidden until agree.js finds that this browser hasn't accepted this version."""
    return (
        f'<div class="terms-notice" role="region" aria-label="{TITLE}" data-version="{VERSION}" hidden><div><div><p><b class="long">{html.escape(NOTICE)}</b><b class="short">{html.escape(NOTICE_ON_PHONES)}</b></p> '
        f'<p>By pressing {AGREE}, you accept the <a href="{PAGE}" target="_self">{TITLE}</a>.</p></div>'
        f'<button type="button" data-agree>{AGREE}</button></div></div>'
    )


def draw_notice(c):
    """On the Streamlit site. The fast site puts the same into the frame of every page, see framed() in fast_site/build.py."""
    with st.container(key="terms_notice"):
        st.html(notice_style(c) + notice_html())
        visitor_tools.draw_agree_script()
