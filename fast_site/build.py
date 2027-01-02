"""Writes every page as finished files that any plain web host can serve. No server has to run for them.

    python fast_site/build.py --out /tmp/site                             Home and every company with full price history
    python fast_site/build.py --out /tmp/site --stocks NKE,AAPL           a few, for a quick look
    python fast_site/build.py --out /tmp/site --base /Automated-Investment-Screener    for an address with a folder in it

All of it takes one computer most of an hour, so .github/workflows/cloudflare.yml shares it out with --part. "pages" comes
first and leaves live.json behind. The others, each on a computer of its own, need only that file in their folder: "firms",
and "1/8" to "8/8" for an eighth of the stocks each. All their folders together are the same site.

It runs the site's own app.py with page_writer.py in place of Streamlit, so both sites show the same words and figures.
Pages that aren't built yet are links to the Streamlit site (LIVE).

What a visitor gets: one HTML file with its styles inside, then site.js, then the chart and the prices behind it.
"""

import argparse
import base64
import functools
import gzip
import hashlib
import html
import json
import os
import multiprocessing
import re
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlencode

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OWN_RISKS = ROOT / ".cache" / "own-risks" / "own-risks.json.gz"  # private: the other repository makes it
OWN_CHANGES = ROOT / ".cache" / "what-changed" / "what-changed.json.gz"  # private too
sys.path[:0] = [str(HERE), str(ROOT)]

import page_writer  # noqa: E402
import writing  # noqa: E402  first, as it puts page_writer in place of Streamlit

import account  # noqa: E402
import alert_news  # noqa: E402
import browser_python  # noqa: E402
import browser_store  # noqa: E402
import chart_symbols  # noqa: E402
import chart_tool  # noqa: E402
import charts_view  # noqa: E402
import coming  # noqa: E402
import countries  # noqa: E402
import country_choice  # noqa: E402
import deals_view  # noqa: E402
import dilution_view  # noqa: E402
import home_findings  # noqa: E402
import home_own_view  # noqa: E402
import home_stories  # noqa: E402
import investor_list  # noqa: E402
import company_page  # noqa: E402
import company_risk_view  # noqa: E402
import company_worries_view  # noqa: E402
import company_signs_view  # noqa: E402
import private_loans_view  # noqa: E402
import boss_years_view  # noqa: E402
import engine  # noqa: E402
import own_prices  # noqa: E402
import firms  # noqa: E402
import forensic_view  # noqa: E402
import fund_report_view  # noqa: E402
import fund_reports_view  # noqa: E402
import fundamentals  # noqa: E402
import growth_view  # noqa: E402
import landing_view  # noqa: E402
import logos  # noqa: E402
import market_files  # noqa: E402
import look  # noqa: E402
import macro_engine  # noqa: E402
import market_today  # noqa: E402
import markets_view  # noqa: E402
import members  # noqa: E402
import news_feed  # noqa: E402
import stories_view  # noqa: E402
import story_picture  # noqa: E402
import story_record  # noqa: E402
import table_files  # noqa: E402
import backtest_view  # noqa: E402
import risk_tool_view  # noqa: E402
import basket_view  # noqa: E402
import option_strategies  # noqa: E402
import options_view  # noqa: E402
import page_look  # noqa: E402
import pages  # noqa: E402
import price_bars  # noqa: E402
import own_risks_view  # noqa: E402
import my_stocks_view  # noqa: E402
import portfolio_store  # noqa: E402
import privacy_view  # noqa: E402
import pulse_view  # noqa: E402
import research_view  # noqa: E402
import scan_library  # noqa: E402
import search_words  # noqa: E402
import site_chart  # noqa: E402
import smart_money_view  # noqa: E402
import indian_market_view  # noqa: E402
import market_names  # noqa: E402
import market_sections  # noqa: E402
import movers_view  # noqa: E402
import their_moves_view  # noqa: E402
import takeovers  # noqa: E402
import terms_view  # noqa: E402
import today_view  # noqa: E402
import what_next_view  # noqa: E402
import tool_data  # noqa: E402
import watchlist_view  # noqa: E402
import top_investors_view  # noqa: E402
import visits  # noqa: E402
import visitor_tools  # noqa: E402
import what_moves_view  # noqa: E402
from settings import LOCK_PAGES, NEW_ADDRESS  # noqa: E402
from writing import ASSETS, DARK, LIGHT, LIVE, PAIRS, Site, file_name, named_by_content, save, save_part, with_addresses, with_pairs  # noqa: E402

RECENT_YEARS = 3
TITLES = {}  # by the name in a page's address, its name in app.py
landing_view.draw_script = visitor_tools.draw_script = lambda: None  # pages ask for them as files, see framed and build_home
WITHOUT_PRICES = ("names", "_labels", "_bars", "_figures", "_follow_prices")  # what writing.charts_without_prices() replaces in site_chart.py
pd.set_option("mode.string_storage", "python")  # the browser has no pyarrow, and it opens the same tables
page_writer.BUTTONS = {
    "portfolio_open": "/watchlist",  # site.js leads those with an account to their Portfolio
    "Back to": "/", "peer_": "", "watch_": "#watch",
}


def made_with(commit):
    """What live.py has to run to draw pages that fit this build: the commit, and the set of figures where site_data.py brought them."""
    return " ".join(filter(None, (commit, os.environ.get("SITE_DATA")))) or None


@functools.cache
def save_answers():
    """What Risk Monitor answers for each stock, in one file, so that nobody waits for Python there. A company with a risk report has
    a 1 in it and a file of its own, as the reports are too large to send all of them to everybody."""
    companies, loaded, found = tool_data.scan_table()["company"], company_risk_view.load(), {}
    for ticker in tool_data.load("stocks")["ticker"]:
        if loaded and ticker in loaded[2]:
            name = research_view.link(ticker, companies.get(ticker, ticker))
            save(f"risk/{file_name(ticker)}.html", with_addresses(with_pairs(company_risk_view.report_html(ticker, name, loaded, LIGHT))))
            found[ticker] = 1
        else:
            found[ticker] = with_addresses(with_pairs(what_next_view.answer_html(ticker, companies)))
    print(f"Risk Monitor: {sum(answer == 1 for answer in found.values()):,} risk reports, {len(found):,} stocks", flush=True)
    return named_by_content("answers.json", page_writer.as_json(found))


what_next_view.ANSWERS = save_answers


@functools.cache
def save_worries():
    """The words and texts behind Company Fears, as files that visitor_tools/worries.js asks for. Gives the address of their folder, which
    changes with them, so that nobody has words of one day and companies of another."""
    files = [path for path in sorted(company_worries_view.FOLDER.rglob("*.json")) if path.name != "topics.json"]
    figures = (ROOT / "data" / "fear_figures.json").read_bytes()  # some fears beside the company's own figures
    folder = f"worries/{hashlib.md5((company_worries_view.FOLDER / 'companies.json').read_bytes() + figures).hexdigest()[:8]}"
    save(f"{folder}/figures.json", figures)
    for path in files:
        save(f"{folder}/{path.relative_to(company_worries_view.FOLDER).as_posix()}", path.read_bytes())
    print(f"Company Fears: {len(files):,} files", flush=True)
    return f"{Site.base}/{folder}"


company_worries_view.SAVE = save_worries
company_worries_view.NEXT = lambda: named_by_content("fears.js", company_worries_view.script())


@functools.cache
def save_private_loans():
    """Every loan and fund of Private Loans in one file, which visitor_tools/private_loans.js asks for. Gives its address."""
    return named_by_content("private-loans.json", tool_data.PRIVATE_LOANS_FILE.read_text())


private_loans_view.SAVE = save_private_loans
private_loans_view.ALONE = lambda: named_by_content("private-companies.json", tool_data.PRIVATE_COMPANIES_FILE.read_text())
private_loans_view.NEXT = lambda: named_by_content("private.js", private_loans_view.script())
company_signs_view.SAVE = lambda found: named_by_content("industries.json", page_writer.as_json(found))  # for visitor_tools/industries.js
company_signs_view.PROOF = lambda found: named_by_content("industry-proof.json", page_writer.as_json(found))  # for the new page, which also shows the reports
company_signs_view.NEXT = lambda: named_by_content("sales.js", company_signs_view.script())
growth_view.SAVE = lambda found: named_by_content("growth.json", page_writer.as_json(found))  # for visitor_tools/realistic.js
growth_view.NEXT = lambda: named_by_content("realistic.js", growth_view.script())
options_view.SAVE = lambda found: named_by_content("trades.json", page_writer.as_json(found))  # for Unusual Options, visitor_tools/trades.js
options_view.NEXT = lambda: named_by_content("trades.js", options_view.script())
basket_view.SAVE = lambda found: named_by_content("strategies.json", page_writer.as_json(found))  # for visitor_tools/strategies.js
basket_view.NEXT = lambda: named_by_content("strategies.js", basket_view.script())
basket_view.PLACE = lambda link: f"{Site.base}/{writing.place(*pages.split(pages.same(link)))}"
backtest_view.IN_TOOL = True
risk_tool_view.SAVE = lambda found: named_by_content("risks.json", page_writer.as_json(found))  # for visitor_tools/risks.js
risk_tool_view.KNOWN = lambda found: named_by_content("known.json", page_writer.as_json(found))
risk_tool_view.NEXT = lambda: named_by_content("risks.js", risk_tool_view.script())
risk_tool_view.STYLED = with_pairs
top_investors_view.SAVE = lambda name, found: named_by_content(name, page_writer.as_json(found))  # for visitor_tools/top_investors.js
top_investors_view.NEXT = lambda: named_by_content("top_investors.js", top_investors_view.script())
smart_money_view.FINISHED = top_investors_view.draw_page


def save_new_shares():
    """The ratings behind Share Dilution Risk. Nobody gets these files: dilution.js here reads them and answers what visitor_tools/dilution.js asks for. Gives the address of both."""
    texts = {name: page_writer.as_json(content).encode() for name, content in dilution_view.files(dilution_view.load()).items()}
    for name, text in texts.items():
        save(f"newshares/{name}", text)
    print(f"Share Dilution Risk: {len(texts):,} files", flush=True)
    return f"{Site.base}/newshares"


dilution_view.SAVE = save_new_shares


def free_examples():
    """The stocks whose changes anyone may see: those of the example portfolio and of the example of an empty Watchlist."""
    return [*(lot["ticker"] for lot in portfolio_store.example()[0]), *tool_data.scan_table()["marketCap"].nlargest(watchlist_view.QUICK).index]


def save_own_changes():
    """What changed at each company, in drawers that only own_changes.js here opens. Without the private file both pages stay as they were."""
    made = json.loads(gzip.decompress(OWN_CHANGES.read_bytes()))
    drawers = {number: {} for number in range(dilution_view.DRAWERS)}
    for ticker, entry in made["stocks"].items():
        drawers[dilution_view.drawer(ticker)][ticker] = entry
    save("ownchanges/about.json", page_writer.as_json({"made": made["made"], "since": made["since"], "examples": free_examples()}))
    for number, entries in drawers.items():
        save(f"ownchanges/{number}.json", page_writer.as_json(entries))
    print(f"What changed at companies: {len(made['stocks']):,}", flush=True)


def save_own_risks():
    """What the Portfolio says of each stock, in drawers that only own_risks.js here opens. Without the private file the page keeps its older list."""
    made = json.loads(gzip.decompress(OWN_RISKS.read_bytes()))
    drawers = {number: {} for number in range(dilution_view.DRAWERS)}
    for ticker, entry in made["stocks"].items():
        drawers[dilution_view.drawer(ticker)][ticker] = entry
    save("ownrisks/about.json", page_writer.as_json({"made": made["made"], "examples": [lot["ticker"] for lot in portfolio_store.example()[0]]}))
    for number, entries in drawers.items():
        save(f"ownrisks/{number}.json", page_writer.as_json(entries))
    print(f"Risks of own stocks: {len(made['stocks']):,}", flush=True)


def save_boss_years(goals, read=None):
    """Pay and returns of every company, as files that visitor_tools/boss_years.js asks for. Gives the address of their folder, as above."""
    texts = {name: page_writer.as_json(content).encode() for name, content in boss_years_view.files(goals, read).items()}
    folder = f"bosspay/{hashlib.md5(b''.join(texts.values())).hexdigest()[:8]}"
    for name, text in texts.items():
        save(f"{folder}/{name}", text)
    return f"{Site.base}/{folder}"


boss_years_view.SAVE = save_boss_years
boss_years_view.NEXT = lambda: named_by_content("pay.js", boss_years_view.script())
deals_view.NEXT = lambda: named_by_content("deals.js", deals_view.script())
deals_view.SAVE = lambda name, found: named_by_content(name, page_writer.as_json(found))


def drawn_apart(draw):
    """What draw() writes, without putting it on the page."""
    place, page = page_writer.Element("div"), page_writer.PAGE
    controls, page.controls = page.controls, {}  # the same ones can be on the page already
    with place:
        draw()
    page.controls = controls
    return place


# ---------------------------------------------------------------- what a click changes on a stock's page

_ratio_grid, _draw_peers = company_page.ratio_grid, company_page.draw_peers


def ratio_grid(row, extra, *others):
    """The key numbers, and a hidden copy of every other one that a visitor can add."""
    _ratio_grid(row, [], *others)
    usual = page_writer.PAGE.open[-1].inside[-1].html().count("<li>")
    names = [name for name in tool_data.metrics() if name not in company_page.SHOWN]
    lines = re.findall(r"<li>.*?</li>", drawn_apart(lambda: _ratio_grid(row, names, *others)).html(), re.S)[usual:]
    page_writer.add(f'<template id="more-numbers">{"".join(lines)}</template>')


def draw_peers(ticker, table, rivals, *past):
    _draw_peers(ticker, table, rivals, *past)
    state = page_writer.PAGE.state
    if "co_all_peers" in "".join(part.html() for part in page_writer.PAGE.open[-1].inside[-1:]).replace("-", "_"):
        state["co_all_peers"] = True
        everyone = drawn_apart(lambda: _draw_peers(ticker, table, rivals, *past)).html()
        state["co_all_peers"] = False
        save(f"peers/{file_name(ticker)}.html", with_addresses(re.search(r'<div class="co-table co-peers">.*?</table></div>', everyone, re.S)[0]))


company_page.ratio_grid, company_page.draw_peers = ratio_grid, draw_peers


# ---------------------------------------------------------------- the frame around a page

FONTS = """@font-face {{font-family: Inter; font-weight: 400 700; font-display: swap; src: url({inter}) format("woff2");}}
@font-face {{font-family: "Material Symbols Rounded"; font-display: block; src: url({icons}) format("woff2");}}"""


def _variables(colors, dark):
    names = {f"--c-{name.replace('_', '-')}": value for name, value in colors.items()}
    names |= {f"--p-{light[1:]}": pair if dark else light for light, pair in {**PAIRS, **writing.GRAYS}.items()}
    names |= {"--st-font": 'Inter, sans-serif', "--st-text-color": colors["ink"], "--st-background-color": colors["surface"], "--st-secondary-background-color": colors["hover"],
              "--st-border-color": colors["line"], "--st-primary-color": colors["accent"]}
    return "".join(f"{name}: {value}; " for name, value in names.items())


def smaller(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.sub(r"\s*([{};])\s*", r"\1", re.sub(r"\s+", " ", css)).strip()


def styles_of(styles):
    """Everything the page's styles say, once. Light on every device, also one that is set to dark, unless the visitor chose dark."""
    light, dark = ({**writing.real_colors(is_dark), "hover": hover} for is_dark, hover in ((False, "#f3f3f3"), (True, "#212427")))  # hover is secondaryBackgroundColor in config.toml
    logo = base64.b64encode(writing.real_logo(DARK).encode()).decode()
    start = f""":root {{color-scheme: light; {_variables(light, False)}}} :root[data-look=dark] {{color-scheme: dark; {_variables(dark, True)}}}
:root[data-look=dark] .st-key-logo a::before, :root[data-look=dark] .menu-brand i {{background-image: url("data:image/svg+xml;base64,{logo}");}}"""
    return smaller("\n".join([start, FONTS.format(**ASSETS["fonts"]), (HERE / "site.css").read_text(), *(writing.in_styles(with_pairs(style)) for style in dict.fromkeys(styles))]))


# The worker sends http:// and www. to the one address, but most pages never pass through it. Browsers keep lists apart for each address.
# Only for names ending in letters, so not for a test on one's own computer
ONE_ADDRESS = r"""<script>if (/\.[a-z]+$/.test(location.hostname) && (location.protocol === "http:" || location.hostname.startsWith("www."))) location.replace("https://" + location.hostname.replace(/^www\./, "") + location.pathname + location.search + location.hash);</script>"""


# Facebook, Google and newsletters add words of their own to a link. With them an address has no finished file, and page.js would wait for
# Python and show an error on Markets. So they go before anything else looks at the address
NO_TRACKING = r"""<script>if (location.search) { const asked = new URLSearchParams(location.search), kept = asked.size; for (const name of [...asked.keys()]) if (/^(utm_\w+|\w*clid|gbraid|wbraid|igshid|igsh|mc_[ce]id|_ga|_gl|_hs\w+|ref|ref_src|ref_url|si|mibextid)$/i.test(name)) asked.delete(name); if (asked.size < kept) history.replaceState(history.state, "", location.pathname + (asked.size ? "?" + asked : "") + location.hash); }</script>"""


SIGNED_IN = """<script>if (/offherd_signed_in=1/.test(document.cookie)) document.documentElement.dataset.account = "in";</script>"""  # for site.css


# For a visitor who has made the site dark. Runs before anything is on the screen
LOOK = f"""<script>if (/{page_look.COOKIE}=dark/.test(document.cookie)) document.documentElement.dataset.look = "dark";</script>"""


NOT_LISTED = '<meta name="robots" content="noindex">'


def for_search_engines(name, listed):
    """Whether they may list the page saved under this name, and its one address, as old links and question marks lead to it too.

    None may be until settings.NEW_ADDRESS makes this the main site, and the test pages on GitHub never are. Of a
    page that needs an account they only get the invitation, which is the same for every view of it, so just its first address counts."""
    open_to_all = NOT_LISTED if not (NEW_ADDRESS and listed and Site.follows) or "/" in name and name.split("/")[0] in locked() else ""
    if not Site.follows:
        return open_to_all
    address = visitor_tools.ADDRESS + quote(f"{Site.base}/{'' if name == 'index' else name}", safe="/")
    return f'{open_to_all}<link rel="canonical" href="{html.escape(address)}"><meta property="og:url" content="{html.escape(address)}">'


# What the site is called in search results. Google reads it from the home page of the whole address only
WHO = """<script type="application/ld+json">{{"@context": "https://schema.org", "@graph": [
{{"@type": "WebSite", "name": "BullArrow", "alternateName": ["Bull Arrow", "bullarrow.com"], "url": "{address}/"}},
{{"@type": "Organization", "name": "BullArrow", "url": "{address}/", "logo": "{address}{icon}"}}]}}</script>"""


def framed(name, body, styles, title, about, scripts="", listed=True, picture=""):
    """A whole file around what stands on the screen. name is where it is saved, without .html. picture is the address of what chats show beside a link to it, for a page with one of its own."""
    title, about = html.escape(title, quote=True), html.escape(about, quote=True)
    if "data-send" in body or name in ("index", "portfolio"):  # which mark what is new, too
        scripts = f'<script src="{ASSETS["parts"]["code"]["tools"]}" defer></script>{scripts}'
    if "data-story=" in body:
        scripts += f'<script src="{ASSETS["parts"]["code"]["story"]}" defer></script>'
    if "data-report=" in body or name == "portfolio":  # the visitor's own list is drawn later
        scripts += f'<script src="{ASSETS["parts"]["code"]["report"]}" defer></script>'
    if name.startswith("stock/") and 'data-part="offherd_boss_years"' in body:  # page.js starts it elsewhere, which stock pages don't have
        scripts += f"""<script type="module">import run from "{ASSETS["parts"]["code"]["boss_years"]}";
const part = document.querySelector('[data-part="offherd_boss_years"]');
run({{ data: JSON.parse(part.querySelector("script").textContent), parentElement: part }});</script>"""
    notice, styles = with_addresses(terms_view.notice_html()), [*styles, *page_writer.STYLE.findall(terms_view.notice_style(look.colors(False)))]
    settings = page_writer.as_json({"base": Site.base, "root": Site.root, "countries": Site.countries, "live": LIVE, "locked": members.IN_FILES, **ASSETS["parts"]})
    return f"""<!doctype html>
<html lang="en" data-testid="stMain" data-country="{Site.country.code}">
<head><meta charset="utf-8">{ONE_ADDRESS}{NO_TRACKING}{LOOK}{SIGNED_IN if Site.accounts else ""}<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{title}</title>
<meta name="description" content="{about}">{for_search_engines(name, listed)}
<meta property="og:site_name" content="BullArrow"><meta property="og:title" content="{title}"><meta property="og:description" content="{about}"><meta property="og:image" content="{visitor_tools.ADDRESS}{picture or ASSETS["preview"]}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{ASSETS["icon"]}"><link rel="preload" href="{ASSETS["fonts"]["inter"]}" as="font" type="font/woff2" crossorigin>
<style>{styles_of(styles)}</style>
<script>window.offherdSite = {settings}</script>{scripts}<script src="{ASSETS["parts"]["code"]["agree"]}" defer></script><script src="{ASSETS["site"]}" type="module"></script>
<script type="speculationrules">{{"prefetch": [{{"where": {{"href_matches": "{Site.root}/*"}}, "eagerness": "moderate"}}]}}</script></head>
<body class="stApp"><main class="block-container" data-testid="stMainBlockContainer">{body}<p class="terms-line"><a style="display: inline-block; padding: .8rem" href="{Site.base}/{ALL}">All {Site.country.people} Stocks from A to Z</a></p></main>{notice}</body></html>"""


def whole(name, page, title, about, scripts=""):
    return framed(name, with_addresses(with_pairs(page.html())), page.styles, title, about, scripts)


def in_country_of_last_pick():
    """Home of the USA is the site's own address, so a visitor who picked India the last time goes on to India's."""
    if Site.country is not countries.US:
        return ""
    return f"<script>{{const last = document.cookie.match(/offherd_country=(\\w+)/)?.[1], asked = new URLSearchParams(location.search).get('country'), to = {page_writer.as_json(Site.countries)}[asked ?? last]; if (to) location.replace(to + '/');}}</script>"


# The buttons are on the screen a moment before page.js is there to hear them. It presses the last one that was tapped until then
TAPPED = """<script>addEventListener("click", (event) => { const button = event.target.closest?.("#page button[data-id]"); if (button && !offherdPage.heard) offherdPage.tapped = button; }, true);</script>"""


def changing(name, shown, styles, start):
    """A page whose lower part changes with every press. start is what page.js has to know of it."""
    words = lambda kind, usual: html.unescape(re.sub(r"<[^>]+>", "", found[1])).strip() if (found := re.search(rf'class="{kind}"[^>]*>(.*?)</', shown.html, re.S)) else usual
    title = words("page-title", shown.title)
    title, about = search_words.words(start["address"].strip("/"), start["params"]) or (search_words.heading(title, start["params"]), words("page-lead", f"{title} on BullArrow."))
    picture = ""
    if stories_view.STORY in start["params"] and (story := stories_view.named(start["params"][stories_view.STORY])):
        title, about = stories_view.words_of(story)
        save(f"{name}.png", story_picture.drawn(landing_view.with_words(story_record.story_of(story))))
        picture = f"{Site.base}/{name}.png"
    data = page_writer.as_json(start).replace("</", "<\\/")
    path = start["address"].strip("/")
    others = page_writer.as_json([place.removeprefix(f"{path}/") for place in writing.PLACES.values() if place.startswith(f"{path}/")])
    old = page_writer.as_json(old_markets() if path == "markets" else OLD_LISTS if path == "top-investors" and Site.country is countries.US else {})
    # An address with a question mark, as from an old link, goes to its finished file. Without one, page.js draws what it asks for
    # These pages' scripts read the address themselves, so they have nothing to wait for
    waits = "document.documentElement.removeAttribute('data-waiting')" if path in ("company-worries", "share-dilution-risk", "private-loans", "boss-pay", "takeovers", "realistic-growth", "what-happens-next") else f'document.documentElement.setAttribute("data-waiting", "{"chart" if path == "charts" else "page"}")'
    if path == "options":  # only the strategies have files. All else is for visitor_tools/trades.js
        waits = f"if (!params.has('view') && !params.has('strategy')) document.documentElement.removeAttribute('data-waiting'); else {waits}"
    if path == "strategies":  # and so does the tool there
        waits = f"if (params.has('of') || params.has('tab')) document.documentElement.removeAttribute('data-waiting'); else {waits}"
    if path == "top-investors" and Site.country is countries.US and top_investors_view.is_ready():
        waits = f"if (params.has('tab')) document.documentElement.removeAttribute('data-waiting'); else {waits}"
    hidden = f"""<script>if (location.search) {{
const params = new URLSearchParams(location.search), other = {page_writer.as_json(Site.countries)}[params.get("country")];
params.delete("country");
if (other !== undefined && other !== "{Site.base}") location.replace(other + "/{path}" + (params.size ? "?" + params : ""));
document.documentElement.toggleAttribute("data-waiting", true);
const word = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""), sorted = (parts) => parts.sort().join("/");
const asked = sorted([...new URLSearchParams(location.search)].map((part) => part.map(word).join("-"))), file = {others}.find((name) => sorted(name.split("/")) === asked) ?? {old}[asked];
if (file !== undefined) location.replace("{Site.base}/{path}" + (file && "/") + file + location.hash);
else {waits}; // that can take seconds, so site.css says so
}}</script>"""
    if lists := [name for name in start["personal"] if name.startswith(("portfolio", "watchlist"))]:
        # Python takes seconds to draw a visitor's list the first time. The finished file says that there is none, so it stays hidden until then
        hidden += f"""<script>try {{
if (!location.search && (document.documentElement.dataset.account || {page_writer.as_json(lists)}.some((name) => localStorage.getItem("offherd:" + name) !== null)) && !localStorage.getItem("offherd-seen:{start["address"]}")) document.documentElement.setAttribute("data-waiting", "list");
}} catch {{ /* a private window can refuse */ }}</script>"""
    # A chart's own code comes with the page, and not only once page.js asks for it
    code = [ASSETS["parts"]["page"], *([ASSETS["parts"]["code"]["chart"]] if path == "charts" else [])]
    hidden = "".join(f'<link rel="modulepreload" href="{address}">' for address in code) + (f'<link rel="preload" href="{ASSETS["parts"]["shared"]}" as="fetch" crossorigin>' if path == "charts" else "") + hidden
    # What is new on the Watchlist and which strategies a visitor follows are filled in by the browser
    if scripts := {"watchlist": ("tools", "look", "watch", "follow", "my_stocks"), "portfolio": ("since", "own_risks", "my_stocks"), "strategies": ("follow", "baskets", "growth"), "backtest": ("growth",), "top-investors": ("theirs", "investors", "held"), "markets": ("moves", "day"), "options": ("options",), "takeovers": ("offers",), "boss-pay": ("bosses",), "funds": ("funds",)}.get(path):
        hidden += "".join(f'<script src="{ASSETS["parts"]["code"][name]}" defer></script>' for name in scripts)
    if path in ("watchlist", "portfolio") and Site.accounts and Site.country is countries.US:
        hidden += f'<script type="module">import {{ offer }} from "{ASSETS["parts"]["emails"]}"; offer(document.querySelector("#page"));</script>'
    body = f'<div class="stVerticalBlock" data-testid="stVerticalBlock">{shown.top}<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{shown.html}</div></div>'
    return framed(name, with_addresses(with_pairs(body)), styles, f"{title} | BullArrow", about, f"<script>window.offherdPage = {data}</script>{TAPPED}{hidden}", listed=search_words.listed(path, start["params"]), picture=picture)


OLD_LISTS = {f"list-{which}": "" for which in smart_money_view.OLD_LISTS}  # the table of everyone is the page itself since December 2026


def old_markets():
    """{the words of an old address, in order: the file it leads to}, for the script in the head of the page."""
    found = {}
    for asked, now in markets_view.other_addresses(markets_view.VIEWS if Site.country is countries.US else indian_market_view.VIEWS):
        to = "/".join(writing.place("markets", {name: value for name, value in now.items() if (name, value) != ("view", markets_view.FIRST)}).split("/")[1:])
        if Site.country is countries.US and markets_view.market_screen.HEALTH in asked.values():
            to = f"..{markets_view.market_screen.HEALTH_PAGE}"
        found["/".join(sorted(writing.place("", {name: value}).strip("/") for name, value in asked.items()))] = to
    return found


def draw(path, params=None, **state):
    """Runs the app for one address and gives the finished page."""
    page = page_writer.new_page(path, params)
    page.state.update(came_from=("Home", {}), **state)
    exec(visits.APP, {"__name__": "__main__", "__file__": str(ROOT / "app.py")})
    return page


# ---------------------------------------------------------------- the pages

def build_home():
    """Home itself. What changed is only made once a day, by build_changes."""
    page = draw("")
    scripts = (WHO.format(address=visitor_tools.ADDRESS, icon=ASSETS["icon"]) if Site.country is countries.US and Site.follows else "") + in_country_of_last_pick() + f'<script src="{ASSETS["parts"]["code"]["home"]}" defer></script>'
    save("index.html", whole("index", page, f"BullArrow: know what you own. Free research on {Site.country.people} stocks", f"Type any of {len(tool_data.load('stocks')):,} {Site.country.people} stocks and get the answers that matter, free. And new stories every trading day.", scripts))


def build_changes():
    """What Home shows to a visitor with a list of their own: changes.json."""
    names = tool_data.load("stocks").set_index("ticker")["company"]
    page_writer.new_page()
    changes = {}
    for day, ticker, name, _, text in landing_view.changes_of(list(names.index)):
        changes.setdefault(ticker, [name, []])[1].append([day, text])
    save("changes.json", page_writer.as_json(changes))


def build_due():
    """When each company reports next and what is expected, for Home's Coming Up: due.json."""
    snapshot, country = today_view.latest(), Site.country
    if not snapshot:
        return save("due.json", "{}")
    estimates = tool_data.load("estimates").set_index("ticker")
    table = coming.due(market_today.stock_table(snapshot), today_view.now(), country, 100, 0)
    own = tool_data.load("own_quarters", country) if country is countries.US else coming.NONE
    save("due.json", page_writer.as_json({
        row["ticker"]: [home_stories.short_name(row["company"]), int(row["when"].timestamp()), coming.day_of(row), " ".join(filter(None, (coming.expected_of(row["ticker"], row["day"], estimates, country), coming.our_results(row["ticker"], row["day"], own, country))))] for row in table.to_dict("records")}))


def build_own_news():
    """The past days' warnings, results and mergers of every company, for the emails that alerts_store.js sends: own-news.json."""
    flags, warned = forensic_view.load_flags()[1], tool_data.load("warnings")
    names, today = tool_data.load("stocks").set_index("ticker")["company"], today_view.now().tz_convert(countries.US.zone).tz_localize(None).normalize()
    given = pd.to_datetime(warned["filed"]) > today - pd.Timedelta(days=alert_news.DAYS)
    after = {ticker: {(name, url): text for name, _, text, url in what_next_view.after_own(ticker)[1]} for ticker in warned["ticker"][given].unique()}
    lines = alert_news.lines_of(warned, flags, tool_data.load("pulse_filings"), news_feed.out(), after.get, lambda one: coming.came(one) if one.get("actual") is not None else "", today)
    save("mail-logo.png", (HERE / "mail_logo.png").read_bytes())
    save("own-news.json", page_writer.as_json({"built": int(time.time()), "news": {ticker: [home_stories.short_name(names[ticker]), own] for ticker, own in lines.items() if ticker in names.index}}))


def build_stock(ticker):
    page = draw("stock", {"stock": ticker})
    company = tool_data.scan_table().at[ticker, "company"]
    save(f"stock/{ticker}.html", whole(
        f"stock/{ticker}", page, *search_words.stock(company, ticker), f'<script src="{ASSETS["company"]}" defer></script><script src="{ASSETS["parts"]["code"]["stock"]}" defer></script>',
    ))


def build_account():
    """The page for a visitor who is signed out. account.js makes what one who is signed in sees.

    Without sign-in it still removes what the browser keeps."""
    out = draw("account")
    body, below = out.html(), writing.below_the_bar(out)
    if below not in body or "st-key-block_browser" not in below:
        raise RuntimeError("The Account page looks different now")
    body = body.replace(below, f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{below}</div>')
    hidden = '<script>document.documentElement.toggleAttribute("data-waiting", document.cookie.includes("offherd_signed_in=1"));</script>'
    save("account.html", framed("account", with_addresses(with_pairs(body)), out.styles, "Account: BullArrow", "Sign in to BullArrow or create an account." if Site.accounts else "What your browser keeps, and how to remove it.", f'{hidden}<script src="{ASSETS["account"]}" type="module"></script>', listed=False))


def locked():
    """{name in the address: name in app.py} of the pages that need an account. worker.js keeps them from everyone who is signed out."""
    return {} if not members.IN_FILES else {path: name for path, name in TITLES.items() if name in members.whole_pages()}


def build_invitations():
    """What a visitor without an account gets in place of each page that needs one: invitation/portfolio.html for all of Portfolio.

    worker.js asks for an account wherever there is such a file, so without any of them every page is open."""
    page_writer.st.secrets["accounts"]["lock_pages"] = True  # app.py draws the invitation itself then
    for path, name in locked().items():
        out = draw(path)
        body = writing.below_the_bar(out)
        if 'data-id="way_' not in body:
            raise RuntimeError(f"The invitation to {name} looks different now")
        body = out.html().replace(body, f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{body}</div>')
        title, about = search_words.words(path, {})
        save(f"invitation/{path}.html", framed(path, with_addresses(with_pairs(body)), out.styles, f"{title} | BullArrow", f"{about} {members.NOTE}", f'<script src="{ASSETS["invitation"]}" type="module"></script>'))
    del page_writer.st.secrets["accounts"]["lock_pages"]


def build_move():
    """Where moved_view.py on the Streamlit site sends visitors with what their browser kept there."""
    out = draw("privacy")
    lower = f"""<div class="stVerticalBlock st-key-block_move" data-testid="stVerticalBlock"><h1 class="page-title">Bring Your Lists Along</h1>
<p class="page-lead" id="move-text"{" data-account" if members.IN_FILES else ""}></p><p><button type="button" class="button" data-testid="stBaseButton-primary" id="move-button">Bring Them Along</button></p></div>"""
    body = out.html().replace(writing.below_the_bar(out), f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{lower}</div>')
    save("move.html", framed("move", with_addresses(with_pairs(body)), out.styles, "Bring Your Lists Along: BullArrow", "Your portfolio and watchlist from the earlier address.", f'<script src="{ASSETS["move"]}" type="module"></script>', listed=False))


def build_history():
    """Company Financials, which only admins can open so far. history.js draws everything below the title, and worker.js hides the file from everybody else."""
    out = draw("privacy")
    lower = """<div class="stVerticalBlock" data-testid="stVerticalBlock" id="history"><div><h1 class="page-title">Company Financials</h1>
<p class="page-lead" id="history-lead">What companies told the SEC in every year and quarter, as first reported and as corrected since, ready for Excel and for programs.</p></div></div>"""
    body = out.html().replace(writing.below_the_bar(out), f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{lower}</div>')
    code = (HERE / "history.js").read_text()
    for mark, name in {"WORKBOOK": "workbook.js", "DATA_PAGE": "data_page.js", "HISTORY_START": "history_start.js", "COMPANY_ONE": "company_one.js", "COMPANY_STATEMENTS": "company_statements.js"}.items():
        code = code.replace(f'"{mark}"', f'"{named_by_content(name, (HERE / name).read_text())}"')
    code = named_by_content("history.js", code)
    save("admin/history.html", framed("admin/history", with_addresses(with_pairs(body)), out.styles, "Company Financials | BullArrow", "Every year and quarter that a company reported to the SEC.", f'<script src="{code}" type="module"></script>', listed=False))


def build_admin_frame():
    """The site's bar, menu and foot around a page that the Worker writes for admins, such as Takeover Odds. framed() in admin.js puts the page where the mark is."""
    out = draw("privacy")
    below = writing.below_the_bar(out)
    foot = re.search(r'<div [^>]*\bst-key-footer\b.*', below, re.S)[0]  # it holds the disclaimer
    body = out.html().replace(below, f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page"><!--admin-page--></div>{foot}')
    save("admin/frame.html", framed("admin/frame", with_addresses(with_pairs(body)), out.styles, "Admin | BullArrow", "The menu around the pages that only admins can open.", "", listed=False))


def build_fund_reports():
    """Fund Reports with its title. worker.js puts the reports where the mark is, see openReports in admin.js."""
    out = draw("fund-reports")
    below = writing.below_the_bar(out)
    body = with_addresses(with_pairs(out.html().replace(below, f'<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page">{below}</div>')))
    if body.count(fund_reports_view.REPORTS) != 1:
        raise RuntimeError("Fund Reports has no place for the reports")
    save("fund-reports.html", framed("fund-reports", body.replace(fund_reports_view.REPORTS, "<!--admin-page-->"), out.styles, *search_words.words("fund-reports", {})))


ALL = "all-stocks"


def build_list():
    """Every company's page by its first letter. Search engines find pages through links, and little else links to most of the smaller companies."""
    companies, letters = tool_data.scan_table()["company"], {}
    for company, ticker in sorted(((str(companies[ticker]), ticker) for ticker in Site.stocks), key=lambda one: one[0].lower()):
        first = company[:1].upper()
        letters.setdefault(first if first.isascii() and first.isalpha() else "0-9", []).append((company, ticker))
    out = draw("privacy")
    below = writing.below_the_bar(out)
    if not (footer := re.search(r'<div [^>]*\bst-key-footer\b.*', below, re.S)):  # it holds the disclaimer
        raise RuntimeError("The pages have no footer")
    frame = with_addresses(with_pairs(out.html().replace(below, "<!--names-->" + footer[0])))  # the names have their addresses already

    def save_one(name, title, about, now="", rows=""):
        ways = "".join(f'<a href="{Site.base}/{ALL}/{letter.lower()}"{" aria-current=page" if letter == now else ""}>{letter}</a>' for letter in sorted(letters))
        body = f"""<div class="stVerticalBlock" data-testid="stVerticalBlock" id="page"><h1 class="page-title">{title}</h1>
<p class="page-lead">{about}</p><nav class="letters" aria-label="First letter">{ways}</nav>{rows}</div>"""
        save(f"{name}.html", framed(name, frame.replace("<!--names-->", body), [*out.styles, LETTERS], f"{title} | BullArrow", about))

    title = f"All {Site.country.people} Stocks"
    save_one(ALL, title, f"The {len(Site.stocks):,} companies with a page on BullArrow. Pick the first letter of a name.")
    for letter, found in letters.items():
        rows = "".join(f'<li><a href="{Site.base}/stock/{html.escape(ticker)}">{writing.picture(ticker)}{html.escape(company)} <small>{html.escape(search_words.code(ticker))}</small></a></li>' for company, ticker in found)
        start = "a number" if letter == "0-9" else letter
        save_one(f"{ALL}/{letter.lower()}", f"{title}: {letter}", f"Every company on BullArrow whose name starts with {start}: {len(found):,} in all.", letter, f'<ul class="all-names">{rows}</ul>')


def build_prices(symbol):
    """One file with a symbol's daily bars, its newest 15-minute ones and, for a company, its results over time."""
    daily, within = tool_data.load_bars(symbol), tool_data.load_bars(symbol, within_day=True)
    if daily.empty:
        return
    figures, paid = site_chart._figures(symbol, daily), tool_data.load_payouts(symbol)
    # A chart opens on a year or less, so the older days come in a file of their own once it is on the screen
    recent = daily[daily.index > daily.index[-1] - pd.DateOffset(years=RECENT_YEARS)]
    older = daily.iloc[:len(daily) - len(recent)]
    save(f"prices/{file_name(symbol)}.json", page_writer.as_json({
        "daily": chart_tool.pack(recent, country=site_chart.home(symbol)), "intraday": chart_tool.pack(within, country=site_chart.home(symbol)), "figures": figures, "quote": writing.quotes.get(symbol), "older": len(older) > 0,
        "facts": page_writer.words(charts_view.facts_of(symbol, daily["close"])) if symbol in Site.stocks else None,  # for the Charts page
        "told": site_chart.days_of(symbol)["results"],  # the days with results, which the Charts page marks
        "moves": tool_data.moves_of(symbol),  # the days on which it moved a lot, which its own page numbers
        "paid": None if paid is None else [[f"{day:%Y-%m-%d}", round(amount, 6)] for day, amount in paid.items()],  # for the yearly return on Portfolio
    }))
    if len(older):
        save(f"prices/{file_name(symbol)}.older.json", page_writer.as_json(chart_tool.pack(older, country=site_chart.home(symbol))))


def build_assets(symbols):
    """The files that pages share. Runs before any page."""
    ASSETS["fonts"] = {name: named_by_content(f"{name}.woff2", (HERE / "fonts" / f"{name}.woff2").read_bytes()) for name in ("inter", "icons")}
    ASSETS["icon"] = named_by_content("icon.png", (ROOT / "tab_icon.png").read_bytes())
    ASSETS["preview"] = named_by_content("preview.png", (HERE / "preview.png").read_bytes())  # what chats and social networks show beside a link
    ASSETS["site"] = named_by_content("site.js", (HERE / "site.js").read_text())
    ASSETS["move"] = named_by_content("move.js", (HERE / "move.js").read_text())
    ASSETS["account"] = named_by_content("account.js", (HERE / "account.js").read_text())
    script = re.search(r"<script>(.*)</script>", company_page.script(), re.S)[1]
    # A page that was left and is opened again keeps its place, so only a link to a section moves it
    ASSETS["company"] = named_by_content("company.js", "if (!location.hash) window.offherdStock = document.querySelector('.co-top h1')?.textContent ?? '';\n" + script)
    ASSETS["invitation"] = named_by_content("invitation.js", (HERE / "invitation.js").read_text())
    names = site_chart.names()
    shared = {
        "names": {symbol: names[symbol] for symbol in symbols if symbol in names}, "funds": [*chart_symbols.FUNDS, *chart_symbols.INDEXES], "brand": "BullArrow",
        "light": chart_tool.palette(LIGHT, False), "dark": chart_tool.palette(DARK, True), "lightMany": chart_tool.palette(LIGHT, False, True), "darkMany": chart_tool.palette(DARK, True, True),
        "groups": fundamentals.GROUPS, "measures": {key: measure._asdict() for key, measure in fundamentals.MEASURES.items()},
    }
    code = {name: named_by_content(f"{name}.js", page_writer.COMPONENTS[f"offherd_{name}"]["js"]) for name in ("search", "chart", "market_rows", "ticker_picker", "worries", "dilution", "private_loans", "industries", "boss_years", "realistic", "trades", "strategies", "risks", "top_investors")}
    code["tools"] = named_by_content("tools.js", visitor_tools.SCRIPT)
    code["watch"] = named_by_content("watch.js", visitor_tools.WATCH)
    code["look"] = named_by_content("look.js", visitor_tools.LOOK)
    code["since"] = named_by_content("since.js", visitor_tools.SINCE)
    code["own_risks"] = named_by_content("own_risks.js", visitor_tools.OWN_RISKS)
    code["my_stocks"] = named_by_content("my_stocks.js", visitor_tools.MY_STOCKS)
    code["follow"] = named_by_content("follow.js", visitor_tools.FOLLOW)
    code["baskets"] = named_by_content("baskets.js", visitor_tools.BASKETS)
    code["growth"] = named_by_content("growth.js", visitor_tools.GROWTH)
    code["stock"] = named_by_content("stock.js", visitor_tools.STOCK)
    code["story"] = named_by_content("story.js", visitor_tools.STORY)
    code["agree"] = named_by_content("agree.js", visitor_tools.AGREE)
    code["investors"] = named_by_content("investors.js", visitor_tools.INVESTORS)
    code["held"] = named_by_content("held.js", visitor_tools.HELD)
    code["theirs"] = named_by_content("theirs.js", visitor_tools.THEIRS)
    code["report"] = named_by_content("report.js", visitor_tools.REPORT)
    code["report_fonts"] = named_by_content("report-fonts.json", (ROOT / "static" / "report" / "inter.json").read_text())
    code["moves"] = named_by_content("moves.js", visitor_tools.MOVES)
    code["day"] = named_by_content("day.js", visitor_tools.DAY)
    code["offers"] = named_by_content("offers.js", visitor_tools.OFFERS)
    code["bosses"] = named_by_content("bosses.js", visitor_tools.BOSSES)
    code["options"] = named_by_content("options.js", visitor_tools.OPTIONS)
    code["funds"] = named_by_content("funds.js", fund_report_view.script())
    code["home"] = named_by_content("home.js", landing_view.SCRIPT)
    code["picture_reader"] = named_by_content("picture_reader.js", READER_FILES.sub(lambda _: f'const files = () => "{Site.root}/reader/";', page_writer.COMPONENTS["offherd_picture_reader"]["js"]))
    for path in (ROOT / "static" / "picture_reader").rglob("*"):
        if path.is_file():
            save(f"reader/{path.relative_to(ROOT / 'static' / 'picture_reader').as_posix()}", path.read_bytes(), shared=True)
    ASSETS["parts"] = {"code": code, "chartStyles": named_by_content("chart.css", page_writer.COMPONENTS["offherd_chart"]["css"]), "shared": named_by_content("chart.json", page_writer.as_json(shared))}
    ASSETS["parts"] |= {"page": named_by_content("page.js", (HERE / "page.js").read_text()), "runner": named_by_content("runner.js", (HERE / "runner.js").read_text()),
                        "homePortfolio": named_by_content("home_portfolio.js", (HERE / "home_portfolio.js").read_text()), "follow": Site.follows, "prices": named_by_content("prices.js", (HERE / "prices.js").read_text())}
    if Site.accounts:
        ASSETS["parts"]["lists"] = named_by_content("lists.js", (HERE / "lists.js").read_text())
        ASSETS["parts"]["emails"] = named_by_content("emails.js", (HERE / "emails.js").read_text())
    # The search needs every stock's name, and those come with the first page that is drawn
    page_writer.new_page("")
    seen = {}
    page_writer.PART = lambda name, key, data: seen.setdefault(name, data) and None
    page = draw("privacy")
    page_writer.PART = save_part
    TITLES.update({link.url_path: name for name, link in page.state["tool_pages"].items()})
    writing.PAGES.update(TITLES)
    return seen["offherd_search"]


def save_moves():
    """Every stock's numbers for the visitor's own on What Moves What, and its headlines for News. live.py needs its own copy, as the pages it draws name it."""
    if everyone := what_moves_view.everyone():
        what_moves_view.SOURCE = named_by_content("moves.json", page_writer.as_json(everyone))
    if Site.country is countries.US and (everyone := movers_view.everyone()):
        movers_view.SOURCE = named_by_content("news.json", page_writer.as_json(everyone))


def save_moved_pages():
    """Small files at the addresses that parts of Markets had before, which search engines and bookmarks still know. They lead to where the part is now."""
    views = markets_view.VIEWS if Site.country is countries.US else indian_market_view.VIEWS
    first = lambda asked: {name: value for name, value in asked.items() if (name, value) != ("view", markets_view.FIRST)}
    for asked, now in markets_view.other_addresses(views):
        old, to = writing.place("markets", asked), f"{Site.base}/{writing.place('markets', first(now))}"
        if Site.country is countries.US and markets_view.market_screen.HEALTH in asked.values():
            to = f"{Site.base}{markets_view.market_screen.HEALTH_PAGE}"
        if old != "markets" and not (Site.out / f"{old}.html").exists():
            save(f"{old}.html", f'<!doctype html><meta charset="utf-8"><title>BullArrow</title><script>location.replace("{to}" + location.hash)</script><noscript><meta http-equiv="refresh" content="0; url={to}"></noscript>')


def build_firms(workers):
    """The investors that only a search leads to."""
    started = time.time()
    saved, failed = firms.save_all(workers)
    print(f"{saved} firms in {time.time() - started:.0f} s. Not built: {failed[:5]}", flush=True)
    if len(failed) > saved * 0.02:
        sys.exit("Too many firms failed")


def build_pages(workers, search, only, with_firms=True):
    """Every page except Home and the stocks, and what the browser needs to go on with them by itself."""
    buttons, page_writer.BUTTONS = page_writer.BUTTONS, {}  # these pages press their buttons, and don't only link
    first = [f"/{name}" for name in (only or sorted(writing.PAGES - pages.OWN)) if country_choice.has(TITLES[name])]
    for name in tool_data.SOURCES:
        if tool_data.modified(name):
            tool_data.load(name)
    if "/top-investors" in first:
        their_moves_view.SOURCE = named_by_content("theirs.json", page_writer.as_json({ticker: with_addresses(with_pairs(row)) for ticker, row in their_moves_view.all_rows().items()}))
    if "/markets" in first:
        save_moves()
    if "/top-investors" in first and Site.country is countries.US:
        started = time.time()
        top_investors_view.save_all(workers)
        print(f"Their figures took {time.time() - started:.0f} s", flush=True)
    for link in first:  # fills the caches, which the workers then share and which the browser gets as well
        visits.open(link[1:])
    pages.ONLY = only
    before = {name: getattr(site_chart, name) for name in WITHOUT_PRICES}
    writing.charts_without_prices(tool_data._today())
    made = pages.Pages(workers)
    kinds = [f"/screener?kind={kind.slug}" for kind in scan_library.KINDS.values() if "/screener" in first]  # nothing links to these any more, but people may have kept them
    investors = [f"/top-investors?investor={key}" for key in investor_list.of_country(Site.country.code)] + [f"/top-investors?list={which}" for which in smart_money_view.TABS[Site.country.code] if which] if "/top-investors" in first else []
    held = [pages.same(f"/{address}") for address in basket_view.addresses()] if "/strategies" in first and Site.country is countries.US else []
    inside = [f"/funds?fund={ticker}" for ticker in tool_data.fund_names()] if "/funds" in first else []  # only the search leads to these
    markets = [f"/market?{market_names.PARAM}={said}" for said in market_names.slugs(Site.country).values()] if "/market" in first else []
    told = stories_view.addresses() if "/stories" in first else []  # its first page leads to the newest ones only
    views = markets_view.VIEWS if Site.country is countries.US else indian_market_view.VIEWS
    behind = [f"/markets?{urlencode({'view': name, 'part': part})}" for name, view in views.items() if view.quiet for part in list(view.parts)[1:]] if "/markets" in first else []  # these have no button
    made.find([*first, *behind, *kinds, *investors, *held, *inside, *markets, *told, *(pages.same(f"/charts?symbol={quote(symbol)}") for symbol in sorted(pages.with_chart()) if not only)])
    ASSETS["parts"]["search"] = named_by_content("search.json", page_writer.as_json({**search, "built": sorted(Site.stocks), "markets": market_names.slugs(Site.country), "places": sorted(writing.PLACES.values())}))
    files, charts = browser_python.collect(made.figures)
    folder = f"python/{writing.short_hash(''.join(hashlib.md5(name.encode() + files[name]).hexdigest() for name in sorted(files)))}/"
    for name, data in files.items():
        save(folder + name, data, shared=True)
    ASSETS["parts"] |= {"plotly": named_by_content("plotly.js", browser_python.plotly_js()), "engine": engine.save_all({"folder": f"{Site.root}/{folder}", "memory": set(browser_python.MEMORY) <= files.keys(), "plotly": named_by_content("plotly.zip", charts)})}
    count = made.save(changing)
    if "/markets" in first:
        save_moved_pages()
    if "/top-investors" in first and Site.country is countries.US and with_firms:
        build_firms(workers)
    for link, why in made.failed.items():
        print(f"Not built: {link}, {why}")
    if missing := [link for link in first if link in made.failed]:
        sys.exit(f"Pages without a file: {', '.join(missing)}")
    page_writer.BUTTONS = buttons
    for name, call in before.items():
        setattr(site_chart, name, call)
    print(f"{len(made.found)} addresses with {count} pieces", flush=True)


def _no_download(address):
    raise RuntimeError(f"{address} has to be loaded before the workers start")


def _worker(tickers):
    price_bars.download = _no_download
    failed = []
    for ticker in tickers:
        try:
            build_stock(ticker)
            build_prices(ticker)
        except Exception as error:  # one company with odd figures must not stop the others
            failed.append((ticker, f"{type(error).__name__}: {error}"))
    return failed


# A story found by a rule loses its page after a while (stories_view.KEPT), but the page of its day stays
OLD_STORY = '<script>const at = location.pathname.match(/^(.*\\/stories\\/)story-(20\\d\\d-\\d\\d-\\d\\d)-/); if (at) location.replace(at[1] + "day-" + at[2]);</script>'
READER_FILES = re.compile(r"^const files = .*$", re.M)  # where the reader of screenshots finds its parts on the Streamlit site
LETTERS = """.letters {display: flex; flex-wrap: wrap; gap: .4rem; margin: 1rem 0;} .letters a {min-width: 2.75rem; min-height: 2.75rem; box-sizing: border-box; padding: 0 .5rem; display: grid; place-items: center; border: 1px solid var(--c-edge); border-radius: 12px; background: var(--c-surface); color: var(--c-ink); font-weight: 500; text-decoration: none;}
.letters a[aria-current] {border-color: var(--c-accent); color: var(--c-accent); background: var(--c-tint);}
.all-names {list-style: none; margin: 0; padding: .6rem 1.2rem; background: var(--c-surface); border: 1px solid var(--c-line); border-radius: 14px; columns: 20rem; column-gap: 2rem;} .all-names li {break-inside: avoid; margin: 0;}
.all-names a {display: block; padding: .6rem 0; color: var(--c-ink); text-decoration: none;} .all-names a:hover {text-decoration: underline;} .all-names small {color: var(--c-muted); font-size: var(--small); margin-left: .3rem;}"""
OLD_ADDRESS = """<!doctype html><meta charset="utf-8"><title>BullArrow</title><script>
const stock = new URLSearchParams(location.search).get("stock"), places = {countries};
location.replace((/[.]NS$/i.test(stock) && places.in || "{base}") + "/" + (stock ? "stock/" + encodeURIComponent(stock.toUpperCase()) + location.hash : ""));</script>"""


# How long a browser keeps files without asking again, for Cloudflare. A name with a hash in it never holds anything else.
KEEP = """/*
  Strict-Transport-Security: max-age=31536000
/assets/*
  Cache-Control: public, max-age=31536000, immutable
/python/*
  Cache-Control: public, max-age=31536000, immutable
/pieces/*
  Cache-Control: public, max-age=31536000, immutable
/prices/*
  Cache-Control: public, max-age=600
/logos/*
  Cache-Control: public, max-age=604800, stale-while-revalidate=31536000
/closes/*
  Cache-Control: no-cache
/filed/*
  Cache-Control: no-cache
"""
MOVED = """<!doctype html><meta charset="utf-8"><title>BullArrow</title><script>location.replace("{to}" + (location.search || "{usual}"));</script>"""


def set_host(host, accounts):
    Site.follows, Site.accounts, privacy_view.HOST = host == "cloudflare", accounts, host
    browser_store.IN_ACCOUNTS = accounts
    own_risks_view.IS_ON = accounts and OWN_RISKS.exists()
    my_stocks_view.IS_ON = accounts and OWN_CHANGES.exists()
    home_own_view.EXAMPLE = None
    members.IN_FILES = accounts and LOCK_PAGES
    table_files.KEEP = (lambda ticker, files: writing.save(f"tables/{writing.file_name(ticker)}.bin", table_files.pack(files))) if members.IN_FILES else None
    page_writer.st.secrets = {"accounts": {"contact": os.environ.get("CONTACT", "")}}
    if accounts:
        keys = {"client_id": "-", "client_secret": "-", "server_metadata_url": "-"}  # the real ones are only in the worker
        page_writer.st.secrets["auth"] = {"redirect_uri": "-", "cookie_secret": "-", "google": keys, "email": keys}
        page_writer.st.secrets["accounts"] |= {"delete_client_id": "-", "delete_client_secret": "-"}


def part_of(text):
    """What --part asks for: a word, or (3, 8) for 3/8."""
    if text in ("all", "pages", "firms"):
        return text
    number, of = map(int, text.split("/"))
    if not 1 <= number <= of:
        raise ValueError
    return number, of


def keep_the_day():
    """The whole build has the day it started on. The tables are known by it, so past midnight a browser would look for ones that nobody made."""
    day = tool_data._today()
    tool_data._today = lambda: day


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--out", type=Path, required=True)
    ask.add_argument("--base", default="", help="the folder in the site's address, such as /Automated-Investment-Screener")
    ask.add_argument("--country", default="us", choices=list(countries.COUNTRIES), help="the USA first, as it empties the folder. The others add to it")
    ask.add_argument("--countries", default="us", help="every country that the site will have, such as us,in. The others are links to the Streamlit site")
    ask.add_argument("--stocks", default="", help="tickers with commas between them, or all. Without it, every company in the main price file")
    ask.add_argument("--pages", default="", help="only these of the other pages, such as markets,funds, for a quick look")
    ask.add_argument("--host", default="github", choices=["github", "cloudflare"], help="cloudflare runs worker.js, so pages look for new prices during the day")
    ask.add_argument("--accounts", action="store_true", help="visitors can sign in, which also takes worker.js. CONTACT in the environment is the address that they can write to")
    ask.add_argument("--part", default="all", type=part_of, help="pages, firms, or 3/8 for the third of eight equal shares of the stocks")
    ask.add_argument("--workers", type=int, default=multiprocessing.cpu_count())
    asked = ask.parse_args()
    started, country = time.time(), countries.named(asked.country)
    market_files.bring(country_choice.FILED_FILE)
    market_files.bring(country_choice.FOREIGN_FILE)
    top, root = asked.out.resolve(), asked.base.rstrip("/")
    writing.go_to(country, top, root)
    keep_the_day()
    if asked.part in ("all", "pages"):
        set_host(asked.host, asked.accounts)
        Site.countries = {code: f"{root}/{countries.named(code).folder}".rstrip("/") for code in asked.countries.split(",")}
        if top.exists() and any(top.iterdir()) and not (top / ".nojekyll").exists():
            ask.error(f"{top} holds something else")
        shutil.rmtree(Site.out, ignore_errors=True)
    elif (Site.out / "live.json").exists():
        settings = json.loads((Site.out / "live.json").read_text())
        writing.fit_to(settings, top)
        set_host(settings["host"], settings["accounts"])
    else:
        ask.error(f"{Site.out} has no live.json. It comes from --part pages")
    # Downloads go in a folder of this build's own, as the app tidies up older ones and could remove a file that is still being read
    with tempfile.TemporaryDirectory(prefix="fast-site-") as folder:
        tempfile.tempdir = folder
        news_feed._kept.wait()
        story_record._kept.wait()
        if Site.country.filings:  # no headlines of companies are collected for the others
            tool_data._kept_news().wait()  # or the pages made before it arrives would have older headlines than the others
        if asked.part in ("all", "pages"):
            build(asked, started)
        else:
            load_prices(",".join(Site.stocks))
            if asked.part == "firms":
                page_writer.BUTTONS = {}
                writing.charts_without_prices(tool_data._today())
                build_firms(asked.workers)
            else:
                number, of = asked.part
                build_stocks(sorted(Site.stocks)[number - 1::of], asked.workers, started)


def price_files():
    """The files of the country's daily bars, and the others that its pages read and that aren't in the repository.

    A few pages also show another country, such as the rates around the world."""
    if Site.country is not countries.US:
        folder = Site.country.folder
        return [price_bars.of_country(price_bars.LOCAL_FILE, folder)], [price_bars.of_country(price_bars.LOCAL_INTRADAY, folder), price_bars.of_country(price_bars.LOCAL_PAYOUTS, folder), price_bars.LOCAL_FILE, price_bars.LOCAL_INTRADAY, price_bars.LOCAL_PAYOUTS]
    parts = [[local, *(local.with_name(f"{local.stem}_more_{part}{local.suffix}") for part in range(price_bars.PARTS))] for local in (price_bars.LOCAL_FILE, price_bars.LOCAL_INTRADAY, price_bars.LOCAL_PAYOUTS)]
    return parts[0], [*parts[1], *parts[2], price_bars.LOCAL_STATEMENTS, price_bars.of_country(price_bars.LOCAL_FILE, countries.INDIA.folder)]


def load_prices(stocks):
    """Downloads everything that a page reads, before the workers start, or each of them would. Gives the symbols with daily prices."""
    import pyarrow.parquet as parquet
    daily, others = price_files()
    if stocks != "all" and Site.country is countries.US and not tool_data.small_companies(Site.country) & set(stocks.split(",")):
        daily, others = daily[:1], [others[0], price_bars.LOCAL_PAYOUTS, *others[-2:]]
    known, symbols_in = set(), lambda path: set(parquet.read_table(path, columns=["ticker"])["ticker"].unique().to_pylist())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(tool_data._file, others))
        for path in filter(None, pool.map(tool_data._file, daily)):
            known |= symbols_in(path)
    if Site.country is not countries.US and (path := tool_data._file(price_bars.LOCAL_FILE)):
        known |= symbols_in(path) & (market_sections.symbols_abroad() | market_names.WORLD.keys())
    return known


def build_stocks(stocks, workers, started):
    """The page and the prices of each company."""
    build_stock(stocks[0])  # fills the caches that every worker then shares
    parts = [stocks[start::max(workers * 8, 1)] for start in range(workers * 8)]
    with multiprocessing.get_context("fork").Pool(workers, pages.keep_downloads) as pool:
        failed = [each for some in pool.imap_unordered(_worker, [part for part in parts if part]) for each in some]
    for ticker, why in failed:
        print(f"Not built: {ticker}, {why}")
    size = sum(path.stat().st_size for path in Site.out.rglob("*") if path.is_file())
    print(f"{len(stocks) - len(failed)} stock pages, {size / 1e6:.0f} MB, {time.time() - started:.0f} s")
    if len(failed) > len(stocks) * 0.02:
        sys.exit("Too many pages failed")


def build(asked, started):
    if Site.country is countries.US:
        save("_headers", KEEP, shared=True)
        save(".nojekyll", "", shared=True)  # tells GitHub Pages to serve the files as they are, and marks the folder as one of ours
    listed = set(tool_data.scan_table().index)
    known = load_prices(asked.stocks)
    stocks = [name for name in asked.stocks.split(",") if name and name != "all"] or sorted(listed & known)
    Site.stocks = frozenset(stocks)
    Site.symbols = frozenset((known - listed) | Site.stocks)
    search = build_assets(sorted(Site.symbols))
    build_pages(asked.workers, search, [name for name in asked.pages.split(",") if name], with_firms=asked.part == "all")
    if my_stocks_view.IS_ON and Site.country is countries.US:
        home_own_view.EXAMPLE = home_own_view.example_of(json.loads(gzip.decompress(OWN_CHANGES.read_bytes()))["stocks"], free_examples())  # live.py draws Home too, without this private file: it has the example from live.json
    build_home()
    build_changes()
    build_due()
    if Site.country is countries.US and Site.accounts:
        try:
            build_own_news()
        except Exception as error:  # the site is worth more than one morning's emails, whose news then comes with the next ones
            print(f"::warning::No news for the emails: {type(error).__name__}: {error}")
    for symbol in sorted(known - listed):
        build_prices(symbol)
    for name, data in own_prices.newest_by_shard(writing.all_prices()).items():
        save(name, data)
    # What live.py has to know to draw pages that fit this build
    companies = tool_data.scan_table()["company"]
    logos.save_all({ticker: companies[ticker] for ticker in stocks}, lambda name, data: save(name, data, shared=True))
    save("live.json", page_writer.as_json({
        "built": int(started), "code": made_with(os.environ.get("GITHUB_SHA")), "host": privacy_view.HOST, "accounts": Site.accounts, "own_risks": own_risks_view.IS_ON, "my_stocks": my_stocks_view.IS_ON, **({"home_findings": home_findings.drawn, "home_own": home_own_view.EXAMPLE} if Site.country is countries.US else {}), "country": Site.country.code, "root": Site.root, "countries": Site.countries, "assets": ASSETS, "stocks": stocks, "symbols": sorted(Site.symbols), "pages": sorted(writing.PAGES), "places": writing.PLACES,
    }))
    build_account()
    build_invitations()
    build_list()
    if Site.country is countries.US:
        build_move()
        offers, closes = tool_data.load("takeovers"), tool_data.load("prices")
        if len(offers) and len(closes):
            newest = macro_engine.read_rates().iloc[-1]
            rates = [(years, newest[name]) for name, (_, years) in macro_engine.MATURITIES.items() if years <= 3 and pd.notna(newest[name])]
            save("takeovers.json", page_writer.as_json(takeovers.for_admins(takeovers.measured(offers, closes, tool_data.scan_table()["marketCap"]), closes.index[-1], rates, takeovers.over(offers, closes.index[-1]))))
    if Site.accounts and Site.country is countries.US:
        build_history()
        build_admin_frame()
        build_fund_reports()
    save("stock.html", OLD_ADDRESS.replace("{base}", Site.base).replace("{countries}", page_writer.as_json(Site.countries)))
    # Addresses from before December 2026, as in app.py
    save("scans.html", MOVED.replace("{to}", f"{Site.base}/screener").replace("{usual}", ""))
    investors, options = f"{Site.base}/top-investors", f"{Site.base}/options"
    save("smart-money.html", MOVED.replace("{to}", investors).replace("{usual}", ""))
    save("smart-investors.html", MOVED.replace("{to}", investors).replace("{usual}", ""))
    # The Screener's tabs until December 27, 2026, and the name that Top Investors had that day, by the names of their files
    lists = {f"list-{which}": investors if Site.country is countries.US else f"{investors}?list={smart_money_view.EVERYONE}" for which in smart_money_view.OLD_LISTS}
    people = {f"investor-{key}": f"{investors}?investor={key}" for key in investor_list.of_country(Site.country.code)}
    for name, to in {**lists, **people}.items():
        save(f"smart-investors/{name}.html", MOVED.replace("{to}", to).replace("{usual}", ""))
    old = {"kind-smart-investors": investors, **{f"kind-smart-investors/{name}": to for name, to in lists.items()}, **people}
    for name, to in {**old, "kind-unusual-options": options}.items():
        save(f"screener/{name}.html", MOVED.replace("{to}", to).replace("{usual}", ""))
    # Unusual Options was a page, and Option Strategies a tab of Strategies, until December 27, 2026
    moved = {"unusual-options": options, "strategies/kind-options": f"{options}?view={options_view.STRATEGIES}",
             **{f"strategies/kind-options/strategy-{key}": f"{options}?{options_view.PARAM}={key}" for key in option_strategies.STRATEGIES}}
    for name, to in moved.items():
        save(f"{name}.html", MOVED.replace("{to}", to).replace("{usual}", ""))
    if Site.country is countries.US:  # its name until January 1, 2027
        if own_risks_view.IS_ON:
            save_own_risks()
        if my_stocks_view.IS_ON:
            save_own_changes()
        save("markets/part-market-health.html", MOVED.replace("{to}", f"{Site.base}{markets_view.market_screen.HEALTH_PAGE}").replace("{usual}", "").replace("(location.search || \"\")", '""'))  # a part of Markets until January 2, 2027
        save("new-share-risk.html", MOVED.replace("{to}", f"{Site.base}/share-dilution-risk").replace("{usual}", ""))
    if Site.country.filings:  # pages of their own until December 30, 2026. What else a link brings, such as utm_source, follows the row
        for name, row in (("filings", "announcements"), ("owners", "insiders")):
            to = f"{Site.base}/markets?{urlencode(pulse_view.address(row))}"
            save(f"{name}.html", MOVED.replace("location.search", 'location.search.replace("?", "&")').replace("{to}", to).replace("{usual}", ""))
    save("404.html", shared=True, content=f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page Not Found</title><p style="font: 18px/1.6 sans-serif; padding: 2rem">This page isn\'t here. <a href="{Site.root}/">Go to Home</a> or see <a href="{Site.root}/all-stocks">all stocks</a>.</p>{OLD_STORY}')
    print(f"Home and shared files: {time.time() - started:.0f} s", flush=True)
    if asked.part == "all":
        build_stocks(stocks, asked.workers, started)


if __name__ == "__main__":
    main()
