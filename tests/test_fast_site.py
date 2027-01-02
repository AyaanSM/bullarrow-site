"""Checks for the finished pages in fast_site/: they get built, lead somewhere and have what the browser needs."""

import gzip
import html
import json
import os
import pickle
import re
import shutil
import subprocess
import sys
import textwrap
from itertools import accumulate
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import pytest

import account
import settings
import watchlist_view

ROOT = Path(__file__).resolve().parents[1]
BASE = "/a-folder"
LEFT_OUT = {"insights", "fund-reports", "industry-sales", "realistic-growth", "boss-pay", "takeovers", "private-loans", "share-dilution-risk", "company-worries", "what-happens-next", "screener", "top-investors", "options", "watchlist", "compare", "returns", "backtest", "listings", "methodology", "privacy", "terms"}  # not built here, to save time


# build.py with the prices of data/ only. While the market is open the newest ones change between two builds, which a test then takes for a mistake
BUILD = f"""import runpy, sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "fast_site")!r}]
import market_feed
market_feed.read_remote = lambda *_, **__: None
sys.argv[0] = {str(ROOT / "fast_site/build.py")!r}
runpy.run_path(sys.argv[0], run_name="__main__")"""


@pytest.mark.parametrize("script", sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "fast_site").glob("*.js")))
def test_every_script_can_be_read(script, tmp_path):
    """A name that was given twice in page.js once stopped every button of the site."""
    copy = tmp_path / "one.mjs"
    shutil.copy(ROOT / script, copy)
    done = subprocess.run(["node", "--check", copy], capture_output=True, text=True)
    assert not done.returncode, done.stderr


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """In a process of its own, as the builder puts a stand-in in place of Streamlit."""
    out = tmp_path_factory.mktemp("site")
    done = subprocess.run([sys.executable, "-c", BUILD, "--out", out, "--base", BASE, "--stocks", "NKE,KO", "--pages", "funds,calculators,strategies,portfolio,markets,charts,stories", "--workers", "2", "--host", "cloudflare", "--accounts"], capture_output=True, text=True)
    assert done.returncode == 0 and "Not built" not in done.stdout, done.stdout + done.stderr[-3000:]
    return out


@pytest.fixture(scope="module", params=["index.html", "stock/NKE.html", "funds.html", "calculators.html", "strategies.html", "all-stocks/n.html"])
def page(request, site):
    return (site / request.param).read_text(encoding="utf-8")


def test_the_bottom_of_every_page_leads_to_our_instagram_in_a_new_tab(page):
    link = re.search(rf'<a [^>]*href="{re.escape(settings.INSTAGRAM)}"[^>]*>', page.split("st-key-footer_links", 1)[1])
    assert link and 'target="_blank"' in link[0] and 'rel="noopener"' in link[0]


def test_pages_show_the_companys_own_figures(site):
    nike, coke = ((site / f"stock/{ticker}.html").read_text(encoding="utf-8") for ticker in ("NKE", "KO"))
    assert re.search("<h1[^>]*><img[^>]*/NKE.webp[^>]*>Nike", nike) and re.search("<h1[^>]*><img[^>]*/KO.webp[^>]*>Coca-Cola", coke)
    assert "Nike, Inc. is an" in nike and "Nike, Inc. is an" not in coke  # nothing is left over from the page before


def test_a_share_of_the_stocks_is_the_same_as_in_the_whole_site(site, tmp_path):
    """cloudflare.yml makes the site on a dozen computers. A share only gets live.json, and its files must fit all the others."""
    (tmp_path / "live.json").write_bytes((site / "live.json").read_bytes())
    done = subprocess.run([sys.executable, "-c", BUILD, "--out", tmp_path, "--part", "2/2", "--workers", "1"], capture_output=True, text=True)
    assert done.returncode == 0 and "Not built" not in done.stdout, done.stdout + done.stderr[-3000:]
    made = [path.relative_to(tmp_path) for path in tmp_path.rglob("*") if path.is_file()]
    assert Path("stock/NKE.html") in made and Path("prices/NKE.json") in made and Path("stock/KO.html") not in made
    same = lambda folder, name: re.sub(rb"/files/[0-9a-f]{8}/", b"/files/", (folder / name).read_bytes())  # a spreadsheet holds the time it was made, and so does its address
    assert not [name for name in made if name.parts[0] != "files" and (not (site / name).exists() or same(site, name) != same(tmp_path, name))]


def test_a_stock_page_can_take_more_numbers(site):
    """site.js needs a box for every number. Past 60 of them the page once got a list to search in, and lost its other buttons too."""
    page = (site / "stock/NKE.html").read_text(encoding="utf-8")
    assert len(re.findall(r'<input type="checkbox" value=', page[page.index('class="choices"'):page.index('id="more-numbers"')])) == page[page.index('id="more-numbers"'):].split("</template>")[0].count("<li>") > 60


def test_every_link_leads_somewhere(page, site):
    links = re.findall(r'<a [^>]*?href="([^"]*)"', page)
    assert len(links) > 12
    for link in links:
        assert link.startswith(("#", "https://", f"{BASE}/")), link
        if link.startswith(f"{BASE}/"):
            name = re.split(r"[#?]", link.removeprefix(f"{BASE}/"))[0] or "index"
            if name in LEFT_OUT:
                continue
            assert (site / name).is_file() or (site / f"{name}.html").is_file(), link


def _said(site, name):
    head = (site / f"{name}.html").read_text(encoding="utf-8").partition("<style>")[0]
    return [html.unescape(re.search(pattern, head)[1]) for pattern in ("<title>(.*?)</title>", 'name="description" content="(.*?)"', 'rel="canonical" href="(.*?)"')] + ["noindex" in head]


def test_every_page_has_words_of_its_own_for_search_engines(site):
    said = {path.relative_to(site).as_posix(): _said(site, path.relative_to(site).as_posix().removesuffix(".html")) for path in site.rglob("*.html") if 'rel="canonical"' in path.read_text(encoding="utf-8")}
    invited = {name: said.pop(name) for name in list(said) if name.startswith("invitation/")}  # worker.js shows these at the page's own address, so they have its title and address
    pages = {name: name.removeprefix("invitation/") for name in invited}
    assert len(invited) == 1 and all(invited[name][::2] == said[page][::2] for name, page in pages.items() if page in said)
    assert len(said) > 60
    titles = [title for title, *_ in said.values()]
    assert not {title for title in titles if titles.count(title) > 1}
    assert not [name for name, (title, about, *_) in said.items() if len(about) < 20 or about.endswith(" on BullArrow.")]
    assert all(address == "https://bullarrow.com" + BASE + "/" + name.removesuffix(".html").removesuffix("index") for name, (_, _, address, _) in said.items() if "=" not in address and "%" not in address)
    assert "Nike" in said["stock/NKE.html"][0] and "(NKE) stock" in said["stock/NKE.html"][0]


def test_only_the_main_site_is_listed_and_never_a_visitors_own_pages(site):
    assert all(_said(site, name)[3] == (not settings.NEW_ADDRESS) for name in ("index", "stock/NKE", "funds", "all-stocks", "all-stocks/n"))
    assert _said(site, "account")[3] and _said(site, "move")[3]


def test_google_learns_the_name_of_the_site(site):
    said = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', (site / "index.html").read_text(encoding="utf-8"), re.S)[1])
    assert [(one["@type"], one["name"]) for one in said["@graph"]] == [("WebSite", "BullArrow"), ("Organization", "BullArrow")]


def test_the_list_of_all_stocks_leads_to_each(site):
    assert f'href="{BASE}/all-stocks/n"' in (site / "all-stocks.html").read_text(encoding="utf-8")
    assert f'href="{BASE}/stock/NKE"' in (site / "all-stocks/n.html").read_text(encoding="utf-8")


def test_the_sitemap_names_what_may_be_listed(tmp_path):
    page = lambda name, extra="": f'<!doctype html><head>{extra}<link rel="canonical" href="https://bullarrow.com/{name}"><style></style>'
    for name, text in {"index": page(""), "stock/M&M.NS": page("stock/M&amp;M.NS"), "account": page("account", '<meta name="robots" content="noindex">'), "scans": "<script></script>"}.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / f"{name}.html").write_text(text)
    subprocess.run([sys.executable, ROOT / "fast_site/sitemap.py", tmp_path], check=True)
    found = [one.text for one in ElementTree.parse(tmp_path / "sitemap.xml").iter() if one.tag.endswith("loc")]
    assert found == ["https://bullarrow.com/", "https://bullarrow.com/stock/M&M.NS"]
    assert "Sitemap: https://bullarrow.com/sitemap.xml" in (tmp_path / "robots.txt").read_text()


def test_nothing_is_announced_before_the_switch(tmp_path):
    (tmp_path / "index.html").write_text('<meta name="robots" content="noindex"><link rel="canonical" href="https://bullarrow.com/">')
    subprocess.run([sys.executable, ROOT / "fast_site/sitemap.py", tmp_path], check=True)
    assert not (tmp_path / "sitemap.xml").exists() and "Disallow" not in (tmp_path / "robots.txt").read_text()


def test_every_page_has_the_disclaimer(page):
    assert page.count("It is not investment advice, and nothing here is a recommendation") == 1 and page.count('class="terms-notice"') == 1
    assert f'<a href="{BASE}/terms"' in page and re.search(rf"{BASE}/assets/agree\.\w+\.js", page)


def test_files_that_a_page_asks_for_exist(page, site):
    files = set(re.findall(rf"{BASE}/(assets/[\w.-]+)", page))
    assert len(files) >= 8
    assert not [name for name in files if not (site / name).is_file()]


def test_no_leftovers_of_python_or_of_icon_names(page):
    assert not re.search(r">(nan|None|NaN)<|:material/|object at 0x", page)


def test_pages_are_light_unless_the_visitor_chose_dark(page):
    assert "prefers-color-scheme" not in page and "color-scheme: light" in page and "var(--c-page)" in page
    assert page.count("color-scheme: dark") == 1 and ":root[data-look=dark]{color-scheme: dark" in page and "bullarrow_look=dark" in page
    assert page.count('class="look-button"') == 1  # below Account


def test_no_style_keeps_a_white_that_dark_can_not_change(page):
    styles = "".join(re.findall(r"<style>(.*?)</style>", page, re.S))
    assert not re.search(r"background: #ffffff(?!; object-fit)", styles) and not re.search(r"(?<!-)color: #111111", styles)  # logos stand on white, as most were made for it


def test_colors_reach_the_edge_beside_a_camera(site):
    """Without viewport-fit=cover, an iPhone on its side leaves a strip on both sides of the top bar."""
    page = (site / "charts.html").read_text(encoding="utf-8")
    assert "viewport-fit=cover" in page and "--side-left: calc(env(safe-area-inset-left" in page


def test_older_prices_join_the_newer_ones(site):
    recent, older = (json.loads((site / f"prices/NKE{end}.json").read_text()) for end in ("", ".older"))
    if not recent["older"]:
        pytest.skip("only the short starter file is here")
    before, after = (list(accumulate(part["t"])) for part in (older, recent["daily"]))
    assert before == sorted(before) and after == sorted(after) and before[-1] < after[0]
    assert min(accumulate(recent["daily"]["c"])) > 0


def _start(site, name):
    return json.loads(re.search(r"<script>window\.offherdPage = (.*?)</script>", (site / f"{name}.html").read_text(encoding="utf-8"))[1])


@pytest.mark.parametrize("name", ["funds", "calculators", "strategies/pick-quality-leaders"])
def test_every_ready_press_has_its_file(site, name):
    ways = _start(site, name)["ways"]
    assert len(ways) > 3
    for way in ways.values():
        if way.startswith("/"):
            continue
        piece = json.loads(gzip.decompress((site / f"pieces/{way}.gz").read_bytes()))
        assert piece["html"] and piece["link"]
        assert not re.search(r">(nan|None|NaN)<|:material/|object at 0x", piece["html"])


def test_a_press_that_keeps_something_in_the_browser_has_no_finished_file():
    """A saved list was gone after a reload, as the file for Save only held what the page then shows."""
    _visit("""
import pages
_, first, presses, *_ = pages.look("/screener?view=build")
names = {name for name, _ in presses}
assert names and "sc_save_own" not in names
""")


def test_two_presses_on_the_big_movers_are_ready_too(site):
    """They need the price of every stock, which the browser doesn't get."""
    page = "markets/view-big-movers/movers-gainers"
    if not (site / f"{page}.html").exists():
        pytest.skip("the market had no gainers in the saved snapshot")
    piece = lambda name: json.loads(gzip.decompress((site / f"pieces/{name}.gz").read_bytes()))
    ways = _start(site, page)["ways"]
    shown = [piece(piece(ways["mk_period 2"])["ways"]["movers 2"]), piece(piece(ways["movers 2"])["start"]["ways"]["mk_period 2"])]
    assert shown[0]["html"] == shown[1]["html"] and "Return over 1 month" in shown[0]["html"] and "movers-losers" in shown[0]["link"]
    for way in shown[0]["ways"].values():
        assert way.startswith("/") or (site / f"pieces/{way}.gz").exists()


def test_the_browser_gets_all_that_python_needs(site):
    settings = json.loads(next((site / "assets").glob("runner*.json")).read_text())
    assert {"snapshot", "news", "options"} <= settings["extra"].keys()
    folder = site / settings["python"]["folder"].removeprefix(f"{BASE}/")
    for name in ("pyodide.mjs", "packages.zip", *(("memory.gz", "parts.gz") if shutil.which("node") else ())):
        assert (folder / name).is_file()
    assert settings["python"]["memory"] == bool(shutil.which("node")) and settings["needed"]["portfolio"]
    for address in (settings["code"], settings["python"]["plotly"], *settings["tables"].values(), *settings["extra"].values()):
        assert (site / address.removeprefix(f"{BASE}/")).is_file()


VISIT = """
import sys
sys.path[:0] = ["fast_site", "."]
import page_writer, visits, writing
writing.Site.stocks = writing.Site.symbols = frozenset({"NKE", "KO"})
writing.save = lambda name, data, shared=False: None
"""


def _visit(code):
    done = subprocess.run([sys.executable, "-c", VISIT + code], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-3000:]


def test_a_press_changes_the_page():
    _visit("""
visit = visits.open("strategies", {"country": "in"}, {})
choose = [name for name, control in visit.page.controls.items() if control.kind == "button" and "choose_" in name]
after = next(after for name in choose if (after := visits.press(visit, name)).state["preset"] == "Six-Month Trend")
assert "Six-Month Risers:" in after.page.html() and "no track record for India" in after.page.html()
""")


def test_home_has_the_search_the_market_and_its_stories(site):
    home = (site / "index.html").read_text(encoding="utf-8")
    assert "Know What You Own" in home and 'data-id="home_search"' in home and home.count('<article class="story"') == 1 and home.count('<a class="on') == 3 and "data-tick=\"^GSPC\"" in home and all(f'st-key-{part}' in home for part in ("home_market", "home_stories", "home_new")) and "Add My Stocks" in home and "/assets/tools." in home
    changes = json.loads((site / "changes.json").read_text(encoding="utf-8"))
    assert all(day <= "2100" and text for _, rows in changes.values() for day, text in rows)


def test_each_basket_has_a_page_of_its_own_in_both_sizes(site):
    first = "".join((site / name).read_text(encoding="utf-8") for name in ("strategies.html", "strategies/list-themes.html"))
    links = set(re.findall(r'href="[^"]*(/strategies/(?:pick|theme)-[^"/]+)"', first))  # without two side by side, whose address goes on after a slash
    assert len(links) == 20, sorted(links)
    for link in links:
        page = (site / f"{link.strip('/')}.html").read_text(encoding="utf-8")
        assert "data-basket=" in page and "/baskets." in page, link
        if "/pick-" in link:
            smaller = re.search(r'href="[^"]*(/strategies/[^"]*size-10[^"]*)"', page)[1]
            assert 'data-basket="10"' in (site / f"{smaller.strip('/')}.html").read_text(encoding="utf-8"), smaller
    _visit("""
visit = visits.open("strategies", {"pick": "Deep Value"}, {})
assert visit.state["preset"] == "Deep Value" and "debt of at most 2.5 times" in visit.page.html()
""")


def test_the_options_page_has_two_tabs_and_one_in_india():
    _visit("""
first = visits.open("options", {}, {}).page.html()
assert "Every Unusual Contract" in first and 'href="/options?view=strategies"' in first
visit = visits.open("options", {"view": "strategies"}, {})
assert "It Will Rise" in visit.page.html()
other = next(name for name in visit.page.controls if "choose_iron-condor" in name)
after = visits.press(visit, other)
text = after.page.html()
assert after.link == "/options?strategy=iron-condor", after.link
assert text.index("Iron Condor") < text.index("Biggest Loss") < text.index("Call Butterfly"), "the example comes after its line"
assert "Buy a Put" in text and visits.press(after, other).link == "/options?view=strategies"
assert "Return a Year, Trades and Checks" in visits.open("strategies", {}, visit.state).page.html()
india = visits.open("options", {"country": "in"}, {})
text = india.page.html()
assert "It Will Rise" in text and "Every Unusual Contract" not in text and "st-key-page_tabs" not in text and "₹" in text
""")


def test_tables_come_as_streamlit_writes_them():
    _visit("""
import pandas as pd
page = page_writer.new_page()
page_writer.dataframe_call(pd.DataFrame({"Ticker": ["NKE"], "Company": ["<Nike>"], "Sector": ["Clothes"], "Gain": [0.1234], "Empty": [None]}), hide_index=True,
    column_config={"Gain": {"kind": "NumberColumn", "format": "percent"}})
text = page.html()
assert "&lt;Nike&gt;" in text and "12.34%" in text and ">nan<" not in text and ">None<" not in text, text
assert "named-2" in text and "last-3" in text, text
""")


def test_a_table_with_colors_leaves_a_missing_value_empty():
    _visit("""
import numpy as np, pandas as pd
page = page_writer.new_page()
table = pd.DataFrame({"Company": ["Lennar"], "Sector": [np.nan], "Gain": [np.nan]})
page_writer.dataframe_call(table.style.format({"Gain": "{:+.0f}%"}), hide_index=True)
assert "nan" not in page.html() and "Lennar" in page.html(), page.html()
""")


def test_a_choice_that_cannot_be_empty_has_nothing_to_remove_it():
    _visit("""
page_writer.LISTS = lambda names: "names"
many = [f"T{number}" for number in range(9999)]
for index, count in ((0, 0), (None, 0)):
    page = page_writer.new_page()
    page_writer.selectbox_call("Stock", many, index=index, key=f"stock{index}")
    assert page.html().count("data-drop") == count and ("T0</span>" in page.html()) == (index == 0), page.html()
""")


def test_words_that_other_sites_add_to_a_link_are_dropped(site):
    page = (site / "markets.html").read_text() if (site / "markets.html").exists() else (site / "index.html").read_text()
    script = re.search(r"<script>(if \(location\.search\) \{ const asked.*?)</script>", page)[1]
    if not shutil.which("node"):
        pytest.skip("needs Node")
    for search, left in (("?fbclid=x", ""), ("?view=Prices&utm_source=a&UTM_Medium=b", "?view=Prices"), ("?symbol=%5EGSPC", None), ("?stock=NKE&gclid=1", "?stock=NKE")):
        code = f'let to = null; const location = {{ search: "{search}", pathname: "/", hash: "" }}, history = {{ state: null, replaceState: (state, title, link) => {{ to = link.slice(1); }} }}; {script}; console.log(JSON.stringify(to));'
        assert json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout) == left


def test_only_tickers_and_names_in_a_table_lead_to_a_stock():
    _visit("""
import re
import pandas as pd, stock_view
page = page_writer.new_page()
stock_view.draw_clickable(pd.DataFrame({"Ticker": ["NKE"], "Price": [70.5], "Company": ["Nike"], "Sector": ["Clothes"]}), "some_stocks")
links = re.findall(r'<a class="row" href="([^"]*)">(?:<img class="logo"[^>]*>)?([^<]*)</a>', page.html())
assert links == [("/stock?stock=NKE", "NKE"), ("/stock?stock=NKE", "Nike")], page.html()
""")


def test_a_fund_opens_from_its_name_only():
    _visit("""
import re
visit = visits.open("funds", {}, {})
row = visit.page.html().split("<tbody>")[1].split("</tr>")[0]
links = re.findall(r'<a class="row" href="([^"]*)">', row)
assert links == ["/funds?fund=VTI"] or links == ["/funds/fund-vti"], row
after = visits.open("funds", {"fund": "VTI"}, {}).page.html()
assert "of Its Money Is in" in after and "of Its Money Is in" not in visit.page.html()
""")


def test_a_window_stays_open_while_its_own_controls_are_used():
    _visit("""
visit = visits.open("portfolio", {}, {})
opened = next(after for name, control in visit.page.controls.items() if control.kind == "button" for after in [visits.press(visit, name)] if after.page and after.page.windows)
file = {"name": "mine.csv", "bytes": list(b"Symbol,Quantity,Average cost\\nNKE,10,70\\nKO,5,60\\n")}
read = visits.press(opened, "portfolio_file", file)
assert "Use these 2 lines" in read.page.html()
used = visits.press(read, "portfolio_use_file")
assert not used.page.windows and "2 holdings" in used.page.html()
""")


def test_a_ticker_picked_from_the_list_can_be_added():
    _visit("""
visit = visits.press(visits.open("portfolio", {}, {}), "portfolio_first")
picked = visits.press(visit, "portfolio_picker", {"picked": "NKE"})
assert "Nike" in picked.page.html()
added = visits.press(visits.press(picked, "listed_shares_0", "7"), "portfolio_add")
assert "Pick a ticker first" not in added.page.html() and "portfolio_shares_1" in added.page.controls
""")


def test_a_screenshot_can_be_chosen_and_read():
    _visit("""
import writing
page_writer.PART = writing.save_part
page_writer.LISTS = writing.save_list = lambda names: "names"
visit = visits.press(visits.open("portfolio", {}, {}), "portfolio_upload_start")
assert "Choose a Screenshot" in visit.page.html()
words = [[text, x, y, x + 60, y + 20, 95] for y, row in enumerate((("NKE", "10"), ("KO", "5"))) for text, x, y in ((row[0], 20, 60 * y + 20), (row[1], 300, 60 * y + 20))]
read = visits.press(visit, "portfolio_picture", {"found": [{"words": words}]})
assert "Use These 2 Lines".lower() in read.page.html().lower()
""")


def test_a_color_picked_for_light_screens_is_known_as_one():
    _visit("""
colors = page_writer.shades({"surface": "#ffffff"})
assert colors["surface"] == "#ffffff" and not colors["surface"] != "#ffffff"
""")


# ---------------------------------------------------------------- what changes during the day, and accounts

@pytest.fixture(scope="module")
def live(site, tmp_path_factory):
    """(about, files) of what live.py draws for the site."""
    out = tmp_path_factory.mktemp("live")
    done = subprocess.run([sys.executable, ROOT / "fast_site/live.py", "--site", site, "--out", out, "--once", "--workers", "2"], capture_output=True, text=True)
    assert done.returncode == 0 and "failed" not in done.stdout, done.stdout + done.stderr[-3000:]
    data = (out / "live_us.bin").read_bytes()
    size = int.from_bytes(data[:4], "little")
    about = json.loads(data[4:4 + size])
    return about, {name: gzip.decompress(data[4 + size + at:4 + size + at + length]) for name, (at, length, _) in about["files"].items()}


def test_live_pages_fit_the_site_that_they_are_for(site, live):
    about, files = live
    assert about["built"] == json.loads((site / "live.json").read_text())["built"]
    page = files["index.html"].decode()
    assert "<h1" in page or "page-title" in page
    for name in set(re.findall(rf"{BASE}/((?:live/)?assets/[\w.-]+)", page)):
        assert (site / name).is_file() or name in files, name


def test_the_newest_price_of_a_company(live):
    shard = next(json.loads(data) for name, data in live[1].items() if re.fullmatch(r"live/\d+\.json", name) and b'"NKE"' in data)
    nike = shard["NKE"]
    assert 'class="co-price"' in nike["price"] and {"Market Cap", "P/E", "Enterprise Value"} < set(nike["figures"]) and nike["bar"]["low"] <= nike["bar"]["close"] <= nike["bar"]["high"]


def test_an_open_page_can_ask_for_itself_again(live):
    pieces = {name: json.loads(data) for name, data in live[1].items() if name.startswith("pieces/")}
    starts = [piece["start"] for piece in pieces.values() if piece["start"]]
    assert starts and all(f"pieces/{start['own']}.gz" in pieces for start in starts)
    assert all(way.startswith(("/", "http")) or f"pieces/{way}.gz" in pieces for start in starts for way in start["ways"].values())


def test_jobs_wait_for_the_market_and_end_with_it():
    _visit("""
import live, countries, pandas as pd
at = lambda text, country=countries.US: live.phase(pd.Timestamp(text).tz_convert("UTC"), country)
assert [at(f"2026-12-28 {time}-05:00") for time in ("06:00", "06:35", "08:14", "11:00", "17:00")] == ["closed", "soon", "soon", "open", "closed"]
assert at("2026-12-26 11:00-05:00") == "closed" and at("2026-12-28 11:00+05:30", countries.INDIA) == "open"
""")


NEWEST = """
import { newest } from "%s";
const check = (is, want, what) => { if (JSON.stringify(is) !== JSON.stringify(want)) { console.error(what, JSON.stringify(is), JSON.stringify(want)); process.exit(1); } };
let now = Date.parse("2026-12-28T04:00:00Z"), answers = [], asked = 0;
Date.now = () => now;
const bundle = (built, taken) => { const head = new TextEncoder().encode(JSON.stringify({ built, taken, files: {} })), out = new Uint8Array(4 + head.length); new DataView(out.buffer).setUint32(0, head.length, true); out.set(head, 4); return new Response(out); };
globalThis.fetch = async () => { asked++; const next = answers.shift(); if (!next) return new Response("", { status: 404 }); await new Promise((done) => setTimeout(done, 20)); return bundle(...next); };
const env = { ASSETS: { fetch: async () => Response.json({ built: 5 }) } }, context = { waitUntil() {} };
const taken = async (code = "in") => (await newest(env, context, code))?.taken ?? null;
answers = [[5, "04:00"]]; check(await taken(), "04:00", "the first one is waited for");
now += 5e3; check([await taken(), asked], ["04:00", 1], "no second look so soon");
now += 25e3; answers = [[5, "04:01"]]; check(await taken(), "04:00", "a copy of half a minute is good enough while the next one comes");
await new Promise((done) => setTimeout(done, 40)); check(await taken(), "04:01", "and then it is there");
now += 600e3; answers = [[5, "04:11"]]; check(await taken(), "04:11", "nobody gets prices of ten minutes ago while the market is open");
now += 30e3; answers = [[5, "04:09"]]; await taken(); await new Promise((done) => setTimeout(done, 40)); check(await taken(), "04:11", "prices never go back");
now += 600e3; answers = []; check(await taken(), "04:11", "the last one stays while GitHub has none");
now += 6e3; answers = [[5, "04:21"]]; await taken(); await new Promise((done) => setTimeout(done, 40)); check(await taken(), "04:21", "and it looks again soon after that");
now = Date.parse("2026-12-28T12:00:00Z"); answers = [[5, "10:20"]]; check(await taken(), "04:21", "after the close nobody waits");
answers = [[4, "20:00"]]; check(await taken("us"), null, "one made for an older build of the site is not used");
now += 6e3; answers = [[5, "20:01"]]; check(await taken("us"), "20:01", "and the next one is waited for");
"""


WAITING = """
import { newest } from "%s";
const [built, now] = process.argv.slice(1).map((time) => Date.parse(time));
Date.now = () => now;
let asked = 0, answer;
globalThis.fetch = () => { asked += 1; return new Promise((done) => { answer = done; }); }; // GitHub hasn't answered yet
const env = { ASSETS: { fetch: async () => Response.json({ built: built / 1000 }) } };
const waits = await Promise.race([newest(env, { waitUntil() {} }, "us").then((found) => found !== null), new Promise((done) => setTimeout(done, 100, "waits"))]);
answer(new Response(null, { status: 404 }));
console.log(JSON.stringify([waits, asked]));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
@pytest.mark.parametrize("built, now, expected", [
    ("2026-12-28T22:00Z", "2026-12-29T02:00Z", False),  # nothing moved since the evening's build
    ("2027-01-01T22:00Z", "2027-01-03T18:00Z", False),  # nor on a weekend
    ("2026-12-28T20:30Z", "2026-12-29T02:00Z", "waits"),  # the market was still open when the files were made
    ("2026-12-28T22:00Z", "2026-12-29T14:35Z", "waits"),
    ("2026-12-14T22:00Z", "2026-12-29T02:00Z", "waits"),
])
def test_nobody_waits_for_prices_that_cannot_have_moved(built, now, expected):
    done = subprocess.run(["node", "--input-type=module", "-e", WAITING % (ROOT / "fast_site/newest.js").as_uri(), built, now], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == [expected, 1]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_visitors_get_the_newest_prices_and_never_older_ones_again():
    done = subprocess.run(["node", "--input-type=module", "-e", NEWEST % (ROOT / "fast_site/newest.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_a_file_that_only_the_live_job_makes_is_waited_for():
    code = (WAITING % (ROOT / "fast_site/newest.js").as_uri()).replace('"us")', '"us", true)')
    done = subprocess.run(["node", "--input-type=module", "-e", code, "2026-12-28T22:00Z", "2026-12-29T02:00Z"], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == ["waits", 1]


PRIVATE = """
import { newest } from "%s";
const head = new TextEncoder().encode(JSON.stringify({ built: 5, taken: "10:00", files: {} })), file = new Uint8Array(4 + head.length);
new DataView(file.buffer).setUint32(0, head.length, true); file.set(head, 4);
let public_ = 0; globalThis.fetch = async () => { public_++; return new Response("", { status: 404 }); };
const env = { PUBLIC_FILES: "off", FILES: { get: async (name) => (name === "live_us.bin" ? new Response(file) : null) }, ASSETS: { fetch: async () => Response.json({ built: 5 }) } }, context = { waitUntil() {} };
console.log(JSON.stringify([(await newest(env, context, "us")).taken, await newest(env, context, "in"), public_]));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_live_files_can_come_from_the_private_storage_alone():
    done = subprocess.run(["node", "--input-type=module", "-e", PRIVATE % (ROOT / "fast_site/newest.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == ["10:00", None, 0]


COPYING = """
import { registerHooks } from "node:module"; // only Cloudflare has the module that lists_store.js starts from
registerHooks({ resolve: (name, about, next) => (name === "cloudflare:workers" ? { url: "data:text/javascript,export class DurableObject {}", shortCircuit: true } : next(name, about)) });
const { default: site } = await import("%s");
let left = 4;
const ASSETS = { fetch: async (asked) => { const { pathname } = new URL(asked.url ?? asked); return /NKE|KO|TCS/.test(pathname) ? new Response(`"${pathname}"`) : new Response(null, { status: 404 }); } };
const env = { ASSETS, LIVE_FILES: "http://127.0.0.1:9/", PRICES: { limit: async ({ delta }) => ({ success: (left -= delta) >= 0 }) } };
const ask = async (path) => { const answer = await site.fetch(new Request(`https://bullarrow.com${path}`), env, { waitUntil() {} }); return [answer.status, answer.status === 200 ? await answer.text() : answer.headers.get("cache-control")]; };
console.log(JSON.stringify([await ask("/closes-of?names=NKE,GONE,../x"), await ask("/in/closes-of?names=TCS.NS"), await ask("/prices/KO.json"), await ask("/prices/KO.json"), await ask("/closes-of?names="), (await ask("/closes-of?names=" + "A,".repeat(61)))[0]]));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_a_page_gets_some_closes_at_once_and_nobody_copies_them_all():
    done = subprocess.run(["node", "--input-type=module", "-e", COPYING % (ROOT / "fast_site/worker.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == [[200, '{"NKE":"/closes/NKE.json"}'], [200, '{"TCS.NS":"/in/closes/TCS.NS.json"}'], [200, '"/prices/KO.json"'], [429, "no-store"], [400, None], 400]


FIRST = """
import { registerHooks } from "node:module";
registerHooks({ resolve: (name, about, next) => (name === "cloudflare:workers" ? { url: "data:text/javascript,export class DurableObject {}", shortCircuit: true } : next(name, about)) });
import { gzipSync } from "node:zlib";
const { default: site } = await import("%s");
Date.now = () => Date.parse("2026-12-29T02:00Z"); // the market is closed, and was when the site was made
const page = gzipSync("with the new story"), head = new TextEncoder().encode(JSON.stringify({ built: Date.parse("2026-12-28T22:00Z") / 1000, taken: "21:00", files: { [process.argv[1]]: [0, page.length, "a"] } }));
const file = new Uint8Array(4 + head.length + page.length); new DataView(file.buffer).setUint32(0, head.length, true); file.set(head, 4); file.set(page, 4 + head.length);
const env = { FILES: { get: async () => { await new Promise((done) => setTimeout(done, 50)); return new Response(file); } }, ASSETS: { fetch: async (asked) => (String(asked.url ?? asked).endsWith("live.json") ? Response.json({ built: Date.parse("2026-12-28T22:00Z") / 1000 }) : new Response("as it was built")) } };
const answer = await site.fetch(new Request("https://bullarrow.com" + process.argv[2]), env, { waitUntil() {} });
console.log(answer.headers.get("etag"));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
@pytest.mark.parametrize("name, path", [("index.html", "/"), ("stories.html", "/stories")])
def test_the_first_visitor_of_the_evening_gets_the_newest_stories(name, path):
    done = subprocess.run(["node", "--input-type=module", "-e", FIRST % (ROOT / "fast_site/worker.js").as_uri(), name, path], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout.strip() == '"a"'


def test_no_file_for_the_browser_has_the_closes_of_every_company(site):
    """A new page that keeps such a table would send it along."""
    settings = json.loads(next((site / "assets").glob("runner*.json")).read_text())
    for name, address in settings["tables"].items():
        table = pickle.loads(gzip.decompress((site / address.removeprefix(f"{BASE}/")).read_bytes()))
        assert not (isinstance(table, pd.DataFrame) and len(table) > 60 and isinstance(table.index, pd.DatetimeIndex) and len(table.columns) > 1000), name
    assert not (site / "live/all.json").exists()
    assert "stocks" not in pickle.loads(gzip.decompress((site / settings["extra"]["snapshot"].removeprefix(f"{BASE}/")).read_bytes()))


def test_the_account_page_has_both_of_its_sides(site):
    page = (site / "account.html").read_text(encoding="utf-8").split("</head>")[1]
    assert 'data-id="way_google"' in page and 'data-id="way_email"' in page and "sign_out" not in page
    assert "What a Free Account Adds" in page and 'st-key-block_browser' in page
    script = (ROOT / "fast_site/account.js").read_text(encoding="utf-8")
    assert f"up to {watchlist_view.MOST} stocks" in script and f"A_MONTH = {account.DOWNLOADS};" in (ROOT / "fast_site/tables.js").read_text(encoding="utf-8")


SIGN_IN = """
import { signIn } from "%s";
const env = { AUTH0_DOMAIN: "x.auth0.com", AUTH0_CLIENT_ID: "id", AUTH0_CLIENT_SECRET: "s" }, site = "https://offherd.test";
const call = (path, options = {}) => { const request = new Request(site + path, options); return signIn(request, env, new URL(request.url)); };
const check = (fine, what) => { if (!fine) { console.error(what); process.exit(1); } };
const cookies = (answer) => answer.headers.getSetCookie().map((one) => one.split(";")[0]).join("; ");
let claims = {}; const asked = [];
globalThis.fetch = async (to, { body } = {}) => { asked.push([to, JSON.parse(body ?? "{}")]); return Response.json({ id_token: `x.${Buffer.from(JSON.stringify(claims)).toString("base64url")}.x` }); };
const begin = async (back) => { const answer = await call(`/sign-in/google?back=${encodeURIComponent(back)}`); return { cookie: cookies(answer), sent: new URL(answer.headers.get("location")).searchParams }; };
const end = async ({ cookie, sent }, change = {}, state = sent.get("state")) => { claims = { iss: "https://x.auth0.com/", aud: "id", nonce: sent.get("nonce"), exp: Date.now() / 1000 + 60, sub: "a|1", name: "Ann", email: "a@b.c", ...change }; return call(`/callback?code=c&state=${state}`, { headers: { cookie } }); };

const started = await begin("/portfolio"), done = await end(started);
check(done.headers.get("location") === "/portfolio" && asked[0][1].code_verifier, "comes back to the page");
check((await (await call("/account/me", { headers: { cookie: cookies(done) } })).json()).email === "a@b.c", "knows the visitor");
for (const back of ["//evil.test", "/\\\\evil.test", "https://evil.test"]) check((await end(await begin(back))).headers.get("location") === "/", `stays here: ${back}`);
const stopped = async (answer) => (await answer).headers.get("location") === "/account?sign-in=stopped";
check(await stopped(end(await begin("/"), {}, "other")), "another state");
check(await stopped(end(await begin("/"), { nonce: "other" })), "another nonce");
check(await stopped(end(await begin("/"), { aud: "other" })), "a token for another site");
check(await stopped(end({ ...(await begin("/")), cookie: "" })), "no cookie");
const forged = cookies(done).replace(/(__Host-offherd=)(.)/, (_, name, letter) => name + (letter === "A" ? "B" : "A"));
check((await call("/account/me", { headers: { cookie: forged } })).status === 401, "a changed cookie");
for (const path of ["/sign-out", "/account/delete"]) for (const headers of [{}, { origin: "https://evil.test" }]) check((await call(path, { method: "POST", headers: { cookie: cookies(done), ...headers } })).status === 403, `${path} from elsewhere`);
check((await call("/markets")) === null && (await call("/sign-in/constructor")) === null, "leaves the rest alone");
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_signing_in_takes_only_what_it_started(tmp_path):
    script = tmp_path / "check.mjs"
    (tmp_path / "package.json").write_text('{"type": "module"}')
    copy = tmp_path / "sign_in.js"
    for name in ("sign_in.js", "alerts.js", "alerts_mail.js", "visitors.js", "join.js", "lists.js", "tables.js"):  # with those it uses
        shutil.copy(ROOT / "fast_site" / name, tmp_path)
    script.write_text(SIGN_IN % copy.as_uri(), encoding="utf-8")
    done = subprocess.run(["node", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_price_files_are_there_before_the_live_pages_are_drawn():
    """Otherwise every worker downloads its own copy and deletes another's, which only shows on a computer without earlier copies."""
    _visit("""
import live, build
found = []
live.Live.follow_build = lambda self: setattr(self, "settings", {"built": 0})
live.tool_data._file = found.append
class Drawn(Exception): pass
def draw(workers, built):
    raise Drawn
live.draw_pages = draw
try:
    live.Live("https://example.com", 1).round({}, None)
except Drawn:
    assert found and found == sum(build.price_files(), [])
else:
    raise AssertionError
""")


def test_live_pages_are_only_drawn_by_the_code_of_the_site():
    """A job that began before a page was changed brought the old page back while the market was open, as on Home on 2026-12-28."""
    _visit("""
import json, live
site = {"built": 1, "code": "a", "host": "", "accounts": False}
live.Live._read = lambda self, name: json.dumps(site).encode()
live.writing.fit_to = lambda settings: None
job = live.Live("https://example.com", 1, code="a")
job.follow_build()
site.update(built=2, code="b")
try:
    job.follow_build()
except live.OtherCode as other:
    assert str(other) == "b"
else:
    raise AssertionError
live.Live("https://example.com", 1).follow_build()
site.update(built=3, code=None)
job.follow_build()
""")


@pytest.mark.parametrize("reachable, figures", [(True, ""), (False, ""), (True, " site-data/new.tar.gz")])
def test_the_live_job_goes_on_with_the_code_of_the_site(tmp_path, reachable, figures):
    """The lines of cloudflare-live.yml, with a small live.py that ends as the real one does. figures is the set that the site was made with, if it had one."""
    workflow = (ROOT / ".github/workflows/cloudflare-live.yml").read_text(encoding="utf-8")
    lines = textwrap.dedent(re.search(r"        run: \| # it ends with 3[^\n]*\n((?: {10}.*\n)+)", workflow)[1])
    origin, job, out = tmp_path / "origin", tmp_path / "job", tmp_path / "live"
    out.mkdir()

    def git(folder, *words):
        return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false", *words], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()

    (origin / "fast_site").mkdir(parents=True)
    git(origin, "init", "-q")
    (origin / "requirements.txt").write_text("")
    (origin / "site_data.py").write_text("import sys\nprint('brought', *sys.argv[2:], flush=True)\n")
    for name in ("old", "new"):
        (origin / "fast_site/live.py").write_text(f"""
import os, pathlib, subprocess, sys
code = pathlib.Path({str(tmp_path / "site")!r}).read_text()
print({name!r}, *sys.argv[1:], flush=True)
if "--any-code" not in sys.argv and subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() + " " * bool(os.environ.get("SITE_DATA")) + os.environ.get("SITE_DATA", "") != code:
    pathlib.Path({str(out / "code")!r}).write_text(code)
    sys.exit(3)
sys.exit(7)
""")
        git(origin, "add", ".")
        git(origin, "commit", "-qm", name)
        if name == "old":
            git(tmp_path, "clone", "-q", str(origin), str(job))
    (tmp_path / "site").write_text((git(origin, "rev-parse", "HEAD") if reachable else "0" * 40) + figures)
    done = subprocess.run(["bash", "-e", "-c", lines], cwd=job, capture_output=True, text=True, timeout=120, env={
        **os.environ, "SITE": "https://example.com", "COUNTRY": "in", "ONCE": "", "RUNNER_TEMP": str(tmp_path), "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"})
    ran = [line for line in done.stdout.splitlines() if "--publish" in line]
    assert done.returncode == 7 and len(ran) == 2, done.stdout + done.stderr  # what the last one ended with, so a failure stays one
    assert ran[0].startswith("old ") and ran[1].startswith("new " if reachable else "old ") and ("--any-code" in ran[1]) == (not reachable)
    assert ("brought" + figures in done.stdout) == bool(figures)
    assert re.search(r"--started (\d+)", ran[0])[1] == re.search(r"--started (\d+)", ran[1])[1]  # GitHub's limit counts from the first


def test_a_live_job_that_stops_starts_again_but_not_forever(tmp_path):
    workflow = (ROOT / ".github/workflows/cloudflare-live.yml").read_text(encoding="utf-8")
    lines = textwrap.dedent(re.search(r"        run: \| # it ends with 3[^\n]*\n((?: {10}.*\n)+)", workflow)[1]).replace("sleep 5", "sleep 0").replace("pkill -f", "echo pkill")
    (tmp_path / "fast_site").mkdir()
    (tmp_path / "fast_site/live.py").write_text("import sys\nprint('ran', *sys.argv[1:], flush=True)\nsys.exit(1)\n")
    for once, times in (("", 3), ("--once", 1)):
        done = subprocess.run(["bash", "-e", "-c", lines], cwd=tmp_path, capture_output=True, text=True, timeout=60, env={
            **os.environ, "SITE": "https://example.com", "COUNTRY": "in", "ONCE": once, "RUNNER_TEMP": str(tmp_path), "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"})
        assert done.returncode == 1 and done.stdout.count("ran --site") == times, done.stdout + done.stderr


@pytest.mark.parametrize("address, to", [
    ("http://bullarrow.com/stock/NKE?a=1#news", "https://bullarrow.com/stock/NKE?a=1#news"),
    ("https://www.bullarrow.com/stock/NKE", "https://bullarrow.com/stock/NKE"),
    ("https://bullarrow.com/stock/NKE", None),
    ("http://localhost:8000/stock/NKE", None),
    ("http://127.0.0.1:8000/stock/NKE", None),
])
def test_every_page_moves_to_the_one_address(site, address, to):
    script = re.search(r'<meta charset="utf-8"><script>(.*?)</script>', (site / "stock/NKE.html").read_text())[1]
    ran = subprocess.run(["node", "-e", f"let to = null; const location = Object.assign(new URL({json.dumps(address)}), {{replace: (next) => {{ to = next; }}}}); {script} console.log(JSON.stringify(to));"], capture_output=True, text=True, check=True)
    assert json.loads(ran.stdout) == to


def test_a_saved_list_is_never_shown_as_empty_while_it_loads(site):
    text = (site / "portfolio.html").read_text()
    assert 'setAttribute("data-waiting", "list")' in text and "[data-waiting=list] #page::before" in text
    assert 'setAttribute("data-waiting", "list")' not in (site / "calculators.html").read_text()


def test_a_page_that_the_browser_draws_says_that_it_is_loading(site):
    for name, waits_for in (("charts", "chart"), ("strategies", "page")):
        text = (site / f"{name}.html").read_text()
        assert f'else document.documentElement.setAttribute("data-waiting", "{waits_for}")' in text and f"[data-waiting={waits_for}]" in text


def test_professional_on_the_screener_follows_its_rules():
    _visit("""
visit = visits.open("screener", {"view": "pro"})
before = visit.page.html()
assert "Just Missed" in before and "Rules as Text" in before
fewer = visits.press(visit, "pro_drop_0")
assert "q=" in fewer.link and "PEG" not in fewer.link
again = visits.open("screener", {"view": "pro", "q": "Revenue Growth > 8.5"})
assert 'value="8.5"' in again.page.html()
none = visits.open("screener", {"view": "pro", "q": "Revenue Growth > 99999"})
broken = visits.open("screener", {"view": "pro", "q": "Revenue Growth >"})
assert "Traceback" not in none.page.html() + broken.page.html()
""")


def test_strategies_keeps_the_members_lists_apart(site):
    text = (site / "strategies.html").read_text(encoding="utf-8")
    assert 'data-part="offherd_strategies"' in text and "Return a Year, Trades and Checks" in text and "data-strategy-lists" in text.partition("st-key-signed_in_part_lists")[2]
    found = json.loads(next((site / "assets").glob("strategies.*.json")).read_text(encoding="utf-8"))
    assert all(len(found["each"][name]["hold"]) < found["each"][name]["count"] for name in found["own"])


def test_old_addresses_of_the_screener_still_lead_somewhere():
    _visit("""
for old, (page, kept) in {
    ("screener", "unusual-options"): ("options", {}), ("strategies", "options"): ("options", {"view": "strategies"}), ("screener", "smart-money"): ("top-investors", {}), ("scans", "smart-investors"): ("top-investors", {}),
    ("screener", "technical"): ("screener", {"kind": "technical"}), ("screener", "risk"): ("screener", {"kind": "risk"}),
}.items():
    visit = visits.open(old[0], {"kind": old[1], **({"list": "all"} if old[0] == "scans" else {})}, {})
    assert (visit.address, visit.params) == (page, kept), (old, visit.address, visit.params)
assert "The Strongest Tenth" in visit.page.html().partition("st-key-picked")[2].partition("st-key-pickline")[0]
assert visits.open("screener", {"investor": "buffett"}, {}).link == "/top-investors?investor=buffett"
assert visits.open("strategies", {"kind": "options", "strategy": "collar"}, {}).link == "/options?strategy=collar"
assert visits.open("unusual-options").link == "/options"
assert visits.open("smart-money").link == "/top-investors"
assert visits.open("smart-investors", {"investor": "ackman"}).link == "/top-investors?investor=ackman"
""")


def test_the_tab_that_was_called_prices_leads_to_the_overview(site):
    for old, to in (("view-prices", "markets"), ("view-prices/part-us-stocks", "markets/part-us-stocks"), ("view-prices/part-world/show-economies", "markets/part-world/show-economies")):
        assert f'location.replace("{BASE}/{to}" + location.hash)' in (site / f"markets/{old}.html").read_text()
        assert (site / f"{to}.html").exists()
    text = (site / "markets.html").read_text()
    for old, to in (("view-prices", ""), ("part-us-stocks/view-prices", "part-us-stocks"), ("part-world/view-overview", "part-world"), ("part-whole-market/view-prices", "")):
        assert f'"{old}":"{to}"' in text.replace('": "', '":"'), old
    assert (site / "markets/view-research.html").exists() and f'href="{BASE}/markets/view-research#surface"' in text


def test_a_screen_opens_and_closes_in_the_list():
    _visit("""
visit = visits.open("screener")
assert "st-key-picked_first" in visit.page.html()  # which a phone hides, as nobody picked it
line = lambda visit, key: next(name for name in visit.page.controls if f"choose_{key}" in name)
after = visits.press(visit, line(visit, "pullback"))
assert after.link == "/screener?scan=pullback" and "st-key-pickline_open_pullback" in after.page.html()
assert visits.press(after, line(after, "pullback")).link == "/screener"
retired = visits.open("screener", {"scan": "early-uptrend"})
assert "Golden Cross" in retired.page.html() and "pickline_open_" not in retired.page.body.html()
""")


def test_an_investor_has_a_page_of_their_own():
    _visit("""
import smart_money_view
visit = visits.open("top-investors")
text = visit.page.html()
assert "What they held on" in text and 'href="top-investors?investor=ackman"' in text.replace("/top-investors?", "top-investors?") and "Pershing Square" in text
assert text.count("ti-line") >= 126 and "See What Else They Bought and Sold" in text  # what a phone shows below a name, and the way to the table
assert "They Sold" in visits.open("top-investors", {"list": "together"}).page.html() and "They Sold" not in text  # how the stocks did after the reports
after = visits.open("top-investors", {"investor": "ackman"})
assert after.link == "/top-investors?investor=ackman" and "Bill Ackman" in after.page.html() and "What they held on" not in after.page.html()
when, what = (next(name for name in after.page.controls if name.startswith(start)) for start in ("sm_when", "sm_what"))
for name in (when, what):  # every quarter and every kind of change draws a table
    for sent in after.page.controls[name].choices:
        assert "What They Bought and Sold" in visits.press(after, name, sent).page.html(), sent
assert 'class="sm-map sm-wide"' in after.page.html() and "Portfolios Most Like This One" in after.page.html()
assert visits.open("top-investors", {"investor": "nobody"}).page.html() == text
for which in smart_money_view.OLD_LISTS:
    assert "What they held on" in visits.open("top-investors", {"list": which}).page.html()
for which, tab in smart_money_view.TABS["us"].items():
    opened = visits.open("top-investors", {"list": which} if which else {}).page.html()
    assert opened.count("aria-current=page>" + tab.name) == 1, which
""")


def test_a_page_has_its_own_search_with_a_list():
    _visit("""
import writing
page = visits.open("top-investors").page.html()
own = page[page.index('data-id="investor_search"'):].partition("<template")[0]
assert '"kinds"' in own and '"options"' in own  # which page.js starts the search with
assert "<script" not in page[page.index('data-id="top_search"'):].partition("<template")[0]  # site.js loads that list later
""")


def test_a_firm_fits_in_the_gap_of_its_page():
    _visit("""
import firms, page_writer, smart_money_view, writing
everyone = smart_money_view.load_firms()
assert len(everyone) > 5000 and everyone["value"].is_monotonic_decreasing
for key in (everyone.index[0], everyone.index[len(everyone) // 2], everyone.index[-1]):
    page = visits.open(firms.ADDRESS, {smart_money_view.FIRM: key})
    assert page.params == {smart_money_view.FIRM: key}
    assert writing.below_the_bar(page.page).count(firms.part(key)) == 1
    assert not [name for name, control in page.page.controls.items() if name in firms.part(key)]  # a press there would need Python and the whole file
assert "What they held on" in visits.open(firms.ADDRESS, {smart_money_view.FIRM: "nobody"}).page.html()
""")


def test_a_table_in_the_text_becomes_a_table():
    _visit("""
import page_writer
page = page_writer.new_page()
page_writer.markdown_call("Before\\n\\n| Pillar | Metrics |\\n|---|---|\\n| Value | P/E |\\n\\nAfter")
html = page.html()
assert "<table>" in html and '<th scope="col">Pillar</th>' in html and "<td>P/E</td>" in html and "|" not in html
""")


def test_every_row_of_the_sectors_list_presses_its_button(site):
    """On phones the rows are labels of buttons elsewhere on the page. They once named buttons that didn't exist."""
    page = (site / "markets/view-research.html").read_text(encoding="utf-8")
    pressed, buttons = set(re.findall(r'<label for="(rs-in-[^"]+)"', page)), set(re.findall(r'<input id="(rs-in-[^"]+)"', page))
    assert pressed == buttons and len(buttons) > 5
