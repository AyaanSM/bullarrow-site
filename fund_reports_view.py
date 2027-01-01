"""The page Fund Reports: a report on every US stock fund, from its papers at the SEC.

Only the title is drawn here. On bullarrow.com the Worker puts the reports where REPORTS stands: fast_site/fund_report.js answers and
fund_report_page.js is the page. Visitors get no grade, see docs/fund-grade.md. This Streamlit site has no reports and leads there.
"""

import streamlit as st

import tool_look

TITLE, LEAD = "Is Your Fund Worth Its Fee?", "Look up any of about 2,700 US stock funds: how it has done, every company it owns, what it costs, and a cheaper fund that owns much of the same."
REPORTS = '<div id="fund-reports"><p>The reports are on <a href="https://bullarrow.com/fund-reports">bullarrow.com/fund-reports</a>.</p></div>'


def draw_page(c):
    tool_look.draw_styles(c)
    tool_look.head(TITLE, LEAD, grows="funds")
    st.html(REPORTS)
