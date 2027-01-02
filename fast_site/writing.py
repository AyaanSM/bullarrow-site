"""Where things go and how they look once they are written: addresses, colors, and what stands in a page for each component.

build.py uses it for the finished pages, and runner.py for the pieces that a visitor's browser draws itself. They only
differ in save(), as a browser has no folder of the site to write to.
"""

import functools
import gzip
import hashlib
import html
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]

import page_writer  # noqa: E402

page_writer.install()

import look  # noqa: E402

LIVE = "https://automated-investment-screener-acksd3ewrcgscdudeffuy9.streamlit.app"
LIGHT, DARK = dict(look.LIGHT), dict(look.DARK)
real_colors, real_logo = look.colors, look.logo
look.colors = lambda dark: page_writer.shades(real_colors(False))
look.logo = lambda c: real_logo(LIGHT)

import charts_view  # noqa: E402
import chart_tool  # noqa: E402
import countries  # noqa: E402
import country_choice  # noqa: E402
import fresh_code  # noqa: E402
import landing_view  # noqa: E402
import fund_report_view  # noqa: E402
import logos  # noqa: E402
import market_board  # noqa: E402
import market_names  # noqa: E402
import moved_view  # noqa: E402
import option_activity_view  # noqa: E402
import page_look  # noqa: E402
import portfolio_store  # noqa: E402
import portfolio_view  # noqa: E402
import research_view  # noqa: E402
import search_box  # noqa: E402
import site_chart  # noqa: E402
import tables  # noqa: E402
import terms_view  # noqa: E402
import tool_data  # noqa: E402
import tool_look  # noqa: E402
import visitor_tools  # noqa: E402
import warm_up  # noqa: E402

fresh_code.forget_changed_modules = lambda *_: False
warm_up.start = lambda: None
visitor_tools.draw_stock_script = visitor_tools.draw_story_script = visitor_tools.draw_watch_script = visitor_tools.draw_follow_script = visitor_tools.draw_theirs_script = visitor_tools.draw_investors_script = visitor_tools.draw_held_script = visitor_tools.draw_moves_script = visitor_tools.draw_day_script = visitor_tools.draw_report_script = visitor_tools.draw_options_script = visitor_tools.draw_offers_script = visitor_tools.draw_bosses_script = fund_report_view.draw_script = lambda: None  # files of their own, see build.changing
terms_view.draw_notice = lambda c: None  # build.framed puts it into every page, outside of what a press changes
moved_view.draw = lambda: None  # visitors are sent here, and not on
# build.styles_of gives dark boxes their colors, and site.js changes the chart's. Which of the two names shows is up to site.css
page_look.kept = lambda: None  # build.LOOK reads the cookie instead
charts_view.own_list = lambda names: []
page_look.draw_switch = lambda dark: page_writer.boxed("stButton", [page_writer.Element("button", [
    page_writer.Element("span", page_writer.label_of(f"{name} Chart", icon), class_=f"to-{name.lower()}") for name, icon in page_look.ICONS.items()
], type="button", class_="button", data_testid="stBaseButton-secondary", data_look_switch=True)], "look_switch")
# Light or dark for the whole site. site.css shows the name that it leads to
page_look.draw_site_switch = lambda: page_writer.boxed("stButton", [page_writer.Element("button", [
    page_writer.Element("span", page_writer.label_of(name, icon), class_=f"to-{name.lower()}", title=f"Make the Site {name}") for name, icon in page_look.ICONS.items()
], type="button", class_="look-button", data_look_switch=True)], "site_look")
tables.folded, tables.folded_words, tables.folded_block = page_writer.folded, page_writer.folded_words, page_writer.folded_block

# Colors that the page files write out themselves, each with the one for dark screens
PAIRS = {market_board.FALLING["light"]: market_board.FALLING["dark"], **dict(zip(portfolio_view.AMBER["light"], portfolio_view.AMBER["dark"])), **research_view.PAIRS, **dict(zip(chart_tool.MANY[False], chart_tool.MANY[True]))}


# Grays, pale backs and the green that styles write out, each with the one for dark screens. White turns dark and black turns light, so words stay readable
# on what is behind them. Only in styles, as scripts and Share pictures need real colors
GRAYS = {
    **dict(zip(tool_look.LINES, ("#7fa8f5", "#f5a066", "#c99bf0", "#ff8fc4", "#4fc4cf", "#e3c04f", DARK["soft"], "#d8896a", "#a5a9f2", "#b4cf5e", "#f08ab8"))),
    LIGHT["up"]: DARK["up"],
    "#ffffff": DARK["surface"], "#fff": DARK["surface"], "#fafafa": DARK["stripe"], "#f6f7f7": DARK["stripe"], "#f5f5f5": DARK["panel"], "#f3f3f3": DARK["panel"], "#f2f2f2": DARK["panel"], "#f1f2f3": DARK["panel"], "#eceeed": DARK["panel"],
    "#dedede": DARK["line"], "#c8c8c8": DARK["bars"], "#bbbbbb": DARK["edge"], "#b3b3b3": DARK["edge"], "#707070": "#9a9fa3", "#666666": DARK["soft"], "#555555": DARK["muted"], "#444444": DARK["mark"], "#111111": DARK["ink"],
    "#ffd976": "#4a3a10", "#4a4128": "#e0d3a8", "#b99b4f": "#8a733a", "#97590a": DARK["watch"],
    "#f8d9d5": "#3d2422", "#eda49c": "#7a3a34", "#fbf0d6": "#3a3018", "#f6d98f": "#6b5418", "#eeb84a": "#8a6810", "#e6f3ec": "#1b2f28", "#cfe8dc": "#24493a", "#8accaf": "#2f7d63",
    "#fbeaea": "#3d2422", "#cf3f3a": market_board.FALLING["dark"], "#e3e8e6": DARK["line"], "#c9cfcc": DARK["edge"], "#fdf8f7": DARK["stripe"], "#fbeeec": "#33201f",
}
_GRAY = re.compile(rf"({'|'.join(GRAYS)})(?![0-9a-fA-F])")
_STYLED = re.compile(r"""(?:(?<=\sstyle=")|(?<=\sfill=")|(?<=\sstroke="))[^"]*#[^"]*""")


def with_pairs(text):
    for light in PAIRS:
        text = re.sub(rf"{light}(?![0-9a-fA-F])", f"var(--p-{light[1:]})", text)
    return _STYLED.sub(lambda style: in_styles(style[0]), text)


def in_styles(text):
    return _GRAY.sub(lambda gray: f"var(--p-{gray[0][1:]})", text)


# ---------------------------------------------------------------- where things go

ASSETS = {}  # addresses of the files that pages share, once they are saved


class Site:
    """The files of one country. The USA's pages are at the top of the site, and India's in a folder of their own, /in.

    out and base are that country's folder and its address. top and root are the whole site's, where files that hold
    their content in their name are shared, so that a visitor of both countries gets the same code and fonts once."""

    country = countries.US
    top, root = Path("site"), ""
    out, base, stocks, symbols = Path("site"), "", frozenset(), frozenset()  # symbols has everything with prices, funds and indexes too
    live = False  # whether live.py draws the pages of a site that is online
    countries = {"us": ""}  # those on this site, with the addresses of their Home
    accounts = False  # whether visitors can sign in here, which takes sign_in.js
    follows = False  # whether pages ask for new prices during the day, which takes worker.js


def go_to(country, top, root=""):
    """Everything from here on is about this country."""
    folder = f"/{country.folder}" if country.folder else ""
    Site.country, Site.top, Site.root = country, Path(top), root
    Site.out, Site.base = Path(f"{top}{folder}"), root + folder
    page_writer.USUAL = {country_choice.KEY: country.code}
    page_writer.new_page()


def fit_to(settings, top=""):
    """Everything from here on belongs to a build that has its shared files and addresses already. settings is its live.json."""
    ASSETS.clear()
    ASSETS.update(settings["assets"])
    go_to(countries.named(settings["country"]), top, settings["root"])
    Site.stocks, Site.symbols, Site.countries = frozenset(settings["stocks"]), frozenset(settings["symbols"]), settings["countries"]
    PAGES.clear()
    PAGES.update(settings["pages"])
    PLACES.clear()
    PLACES.update(settings["places"])


def save(name, content, shared=False):
    path = (Site.top if shared else Site.out) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())


SHARDS = 256  # files for what is looked up by ticker, such as a check on Home. site.js counts the same way


def shard(ticker):
    number = 0
    for letter in ticker:
        number = (number * 31 + ord(letter)) % 65521
    return number % SHARDS


def named_by_content(name, content):
    """Saves a file under a name that changes with what is in it, so that browsers can keep it for good. Gives its address."""
    data = content if isinstance(content, bytes) else content.encode()
    stem, dot, ending = name.rpartition(".")
    name = f"assets/{stem}.{hashlib.md5(data).hexdigest()[:8]}{dot}{ending}"
    if Site.live:  # these only stay for a while, so they are with what else changes during the day
        save(f"live/{name}", data)
        return f"{Site.base}/live/{name}"
    save(name, data, shared=True)
    return f"{Site.root}/{name}"


def file_name(symbol):
    """^GSPC as _GSPC. site.js does the same."""
    return re.sub(r"[^A-Za-z0-9.-]", "_", symbol)


def live_name(link, name="", sent=""):
    """What a press at an address shows, by the press and not by its content. An open page asks for it again when prices have changed."""
    return f"live-{short_hash(f'{link} {name} {sent}')}"


def short_hash(text):
    return hashlib.md5(text.encode()).hexdigest()[:12]


def _download(name, content):
    """A file to download. The same name can hold something else on each page, so a folder for each keeps them apart."""
    data = content if isinstance(content, bytes) else content.encode()
    name = f"{"live/" if Site.live else ""}files/{hashlib.md5(data).hexdigest()[:8]}/{name}"
    save(name, data)
    return f"{Site.base}/{name}"


page_writer.FILES = landing_view.APPLIES = _download


PAGES = set()  # the names in the addresses of all pages in app.py
PLACES = {}  # address with a question mark -> its own finished file here


def place(page, params):
    """Where the finished file of an address goes: markets?view=US stocks is markets/view-us-stocks."""
    word = lambda text: re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return "/".join([page, *(f"{word(name)}-{word(value)}" for name, value in params.items())])


def address(link):
    """Where a link in the page files leads on this site, or on the Streamlit site for what isn't here."""
    link = html.unescape(link)
    if link.startswith(("#", "http", "data:", "mailto:", f"{Site.base}/files/", f"{Site.base}/live/files/")):
        return link
    parts = urlsplit(link)
    path, params, section = parts.path.strip("/"), dict(parse_qsl(parts.query)), f"#{parts.fragment}" if parts.fragment else ""
    stock = params.get("stock", "")
    code = countries.of(stock).code if stock else params.get("country", Site.country.code)
    if code != Site.country.code and code in Site.countries:
        rest = {name: value for name, value in params.items() if name not in ("country", "stock")}
        return f"{Site.countries[code]}/{f'stock/{stock}' if stock else path}{f'?{urlencode(rest)}' if rest else ''}{section}"
    if stock and path in ("", "stock") and stock in Site.stocks:
        return f"{Site.base}/stock/{stock}{section}"
    if not path and not params:
        return f"{Site.base}/{section}"
    plain = f"/{path}" + (f"?{urlencode(params)}" if params else "")
    if plain in PLACES:
        return f"{Site.base}/{PLACES[plain]}{section}"
    if stock in market_names.kinds(Site.country) and path in ("", "stock"):
        return address(f"/market?{urlencode(market_names.address(stock))}")
    if stock in Site.symbols and path in ("", "stock"):  # a fund, which has a chart and no page of its own
        return address(f"/charts?symbol={quote(stock)}")
    if path == "account":
        return f"{Site.base}/account"
    if path in PAGES and not {"stock", "country"} & set(params):  # page.js draws it
        return f"{Site.base}{plain}{section}"
    return f"{LIVE}/{'stock' if stock and not path else path}{'?' + parts.query.replace(' ', '%20') if parts.query else ''}"


# A link to a company or an investor, as the page files write it, and data-logo or data-face on a name that isn't a link
NAMED = re.compile(r'<a\b(?P<link>[^>]*?\bhref="(?:/?stock)?\?stock=(?P<stock>[^"&#]+)[^>]*)>|<a\b(?P<way>[^>]*?\bhref="/?top-investors\?investor=(?P<investor>[^"&#]+)[^>]*)>'
                   r'|<\w+\b[^>]*?\bdata-(?P<kind>logo|face)="(?P<key>[^"]+)"[^>]*>')
NO_NAMES = re.compile(r'\s*(?:<img|<span class="icon|Look Inside|See )')  # what such a link says when it isn't the name, or has its picture already


def picture(ticker=None, link=None, row=None, investor=None):
    """The logo of a company or the photo of an investor as HTML, or nothing for a fund and everything else without a page."""
    asked = dict(parse_qsl(urlsplit(html.unescape(link)).query)) if link else {}
    ticker, investor = asked.get("stock") or ticker, investor or asked.get("investor") or (row if not ticker and isinstance(row, str) else None)
    if investor:
        return logos.face(investor, Site.root) if investor in logos.INVESTORS else ""
    return logos.picture(ticker, Site.root) if ticker in Site.stocks else ""


page_writer.PICTURE = picture
logos.SHOWN = True


def with_logos(text):
    """Puts the picture in front of every name that links to a company or an investor. Tables do that themselves."""
    def one(found):
        tag = found[0]
        if NO_NAMES.match(text, found.end()) or 'class="row"' in tag or "data-plain" in tag:
            return tag
        kind, key = (found["kind"], found["key"]) if found["kind"] else ("logo", found["stock"]) if found["stock"] else ("face", found["investor"])
        key = unquote(html.unescape(key))
        return tag + (picture(key) if kind == "logo" else picture(investor=key))

    return NAMED.sub(one, text)


def with_addresses(text):
    text = with_logos(text)
    return re.sub(r'(<a\b[^>]*?\bhref=)"([^"]*)"', lambda found: f'{found[1]}"{html.escape(address(found[2]), quote=True)}"', text)


def below_the_bar(page):
    """What a press changes: everything below the bar at the top. Links and colors are still as the page files write them."""
    parts = page.body.inside
    first = next((at + 1 for at, part in enumerate(parts) if not isinstance(part, str) and "st-key-top_bar" in part.html()[:400]), 0)
    return "".join(part if isinstance(part, str) else part.html() for part in parts[first:])


def finished(text):
    return with_addresses(with_pairs(text))


def styles_only(page):
    """The page's own styles, for a piece that a browser drew itself and that can need some that the page came without."""
    return with_pairs("\n".join(dict.fromkeys(page.styles)))


# ---------------------------------------------------------------- parts with code

quotes = {}


def chart_part(data):
    """What the browser needs to put a chart together: which prices, and how to show them."""
    part = {"symbol": data["symbol"], "compare": list(data["compare"]), "options": data["options"]}
    if data["options"].get("only") == "lines":  # values that the page worked out, and no prices of anything
        part["values"] = {"daily": data["daily"], "compare": data["compare"]}
    return part


def charts_without_prices(day):
    """page.js puts a chart's prices in itself. So the page files only have to know that a symbol has some, which saves reading them all."""
    bars = pd.DataFrame({name: [1.0, 1.0] for name in ("open", "high", "low", "close", "volume")}, index=pd.DatetimeIndex([day] * 2, name="date"))
    names, labels = functools.cache(lambda code, find=site_chart.names: find()), site_chart._labels
    site_chart.names = lambda: names(country_choice.current().code)
    kept = {}
    site_chart._labels = lambda known: kept.setdefault(id(known), labels(known))
    site_chart._bars = lambda symbol: (bars if symbol in Site.symbols else bars.iloc[:0], bars.iloc[:0])
    site_chart._figures = lambda *_: None
    site_chart._follow_prices = lambda *_: None


def all_prices():
    """{ticker: [price, today's change, name]} of everything a portfolio can hold, for home_portfolio.js."""
    names, quotes = portfolio_store.market_data(tool_data.load("stocks"))
    return {ticker: [round(float(row.price), 4), None if pd.isna(row.change) else round(float(row.change), 6), names.get(ticker, "")] for ticker, row in quotes.iterrows() if row.price > 0}


def save_part(name, key, data):
    """What stands in the page for a component. None for one that only a server needs."""
    if name == "offherd_search":
        parts = page_writer.COMPONENTS[name]
        inside = parts["html"].replace('<input type="text"', f'<input type="text" placeholder="{html.escape(data["hint"])}" aria-label="{html.escape(data["hint"])}"')
        if data["button"]:
            inside = inside.replace('class="go" hidden>', f'class="go">{html.escape(data["button"])}')
        if data["first"]:
            inside = inside.replace('<div class="search">', f'<div class="search" data-first="{html.escape(page_writer.as_json(data["first"]))}">')
        # The one in the bar gets its list of every stock from site.js. A page's own has a short one with it.
        # So does the one on Home.
        own = [] if key in (search_box.KEY, landing_view.SEARCH) else [f'<script type="application/json">{page_writer.as_json({**data, "options": page_writer.LISTS(data["options"])}).replace("</", "<\\/")}</script>']
        return [*own, f'<template shadowrootmode="open"><style>{parts["css"]}</style>{inside}</template>']
    if name == "offherd_market_rows":
        return [f'<div class="mb-box" data-chart="{html.escape(data["chart"], quote=True)}"{" data-under" if data.get("under") else ""}>{data["html"]}</div>']
    if name == "offherd_chart":
        return [f'<script type="application/json">{page_writer.as_json(chart_part(data)).replace("</", "<\\/")}</script>']
    if name == "offherd_pulse_rows":
        return [f'<div class="mp-box">{data["html"]}</div>']
    if name == "offherd_ticker_picker":
        parts = page_writer.COMPONENTS[name]
        shown = {**data, "options": page_writer.LISTS(data["options"])}
        return [f'<script type="application/json">{page_writer.as_json(shown)}</script><template shadowrootmode="open"><style>{parts["css"]}</style>{parts["html"]}</template>']
    if name == "offherd_picture_reader":
        parts = page_writer.COMPONENTS[name]
        return [f'<script type="application/json">{page_writer.as_json(data)}</script><template shadowrootmode="open"><style>{parts["css"]}</style>{parts["html"]}</template>']
    if name in ("offherd_worries", "offherd_dilution", "offherd_private_loans", "offherd_industries", "offherd_boss_years", "offherd_realistic", "offherd_trades", "offherd_strategies", "offherd_risks", "offherd_top_investors"):
        return [f'<script type="application/json">{page_writer.as_json(data).replace("</", "<\\/")}</script>']
    if name == "offherd_quote":
        quotes[data["symbol"]] = data
    return None


page_writer.PART = save_part


def save_list(names):
    return named_by_content("list.json", page_writer.as_json(names))


def packed(text):
    """A text as page.js's unpacked() reads it. There are thousands of these, and a free host allows one gigabyte."""
    return gzip.compress(text.encode(), mtime=0)


page_writer.LISTS, page_writer.ROWS = save_list, lambda lines: named_by_content("rows.gz", packed(with_addresses(with_pairs("".join(lines)))))
