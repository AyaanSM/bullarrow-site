import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import countries
import country_choice
import search_box
import pulse_view
import indian_market_view
import markets_view
import movers_view
import top_bar


def page_names():
    """The names in app.py's PAGES. Importing app.py would run the whole app."""
    pages = (ROOT / "app.py").read_text().split("PAGES = {", 1)[1].split("\n}", 1)[0]
    return set(re.findall(r'^    "?([\w ]+)"?: st\.Page', pages, re.M))


def test_every_link_leads_to_a_page():
    names = page_names()
    assert {item.page for item in top_bar.ITEMS} <= names


def test_every_page_is_in_the_menu():
    in_menu = {item.page for item in top_bar.ITEMS}
    assert page_names() - in_menu == {"Home", "Stock", "OLD_SCREENER", "OLD_SMART_MONEY", "OLD_SMART_INVESTORS", "OLD_UNUSUAL_OPTIONS", "OLD_OWNERS", "OLD_FILINGS", "Account", "Privacy", "Disclaimer and Terms"}  # the logo, tables, old links, Sign in and the footer lead to these


def test_more_repeats_nothing_from_the_bar():
    more = [item for items in top_bar.MENU.values() for item in items]
    assert not {item.name for item in more} & {item.name for item in top_bar.MAIN}
    assert all(item.params for item in more if item.page in {main.page for main in top_bar.MAIN})


def test_a_country_without_option_trades_has_the_strategies_in_their_place(monkeypatch):
    names = [item.name for item in top_bar.main_items()]
    assert "Unusual Options" in names and "Option Strategies" not in names
    monkeypatch.setattr(top_bar.country_choice, "current", lambda: countries.INDIA)
    names = [item.name for item in top_bar.main_items()]
    assert "Unusual Options" not in names and "Option Strategies" in names


def test_search_covers_tools_screens_and_stocks():
    options = top_bar.search_options({"AAPL": "Apple Inc.", "MSFT": "Microsoft"})
    assert options["tool", "Portfolio"] == "Portfolio"
    assert any(kind == "screen" for kind, _ in options)
    assert [key for key in options if key[0] == "stock"] == [("stock", "AAPL"), ("stock", "MSFT")]
    assert options["fund", "VOO"] == "VOO, Vanguard S&P 500" and list(options)[-1][0] == "fund"  # a stock comes first among equal matches
    assert options["stock", "AAPL"] == "AAPL, Apple Inc."


def test_search_takes_only_what_it_offered(monkeypatch):
    labels = top_bar.search_options({"AAPL": "Apple Inc."})
    assert {kind for kind, _ in labels} == set(search_box.KINDS) - {"firm", "compare"}  # only the search on Top Investors has firms, and two names make a comparison

    def pick(found):
        monkeypatch.setattr(search_box.st, "session_state", {search_box.KEY: SimpleNamespace(found=found)})
        return search_box.picked(labels)

    assert pick(["stock", "AAPL"]) == ("stock", "AAPL")
    assert pick(["stock", "AAPL", "debt-due"]) == ("stock", "AAPL") and pick(["compare", "AAPL,AAPL"])
    for wrong in (["compare", "AAPL,NOPE"], ["stock", "NOPE"], ["stock", ["AAPL"]], ["stock"], "stock", None):
        assert pick(wrong) is None


def test_the_page_script_names_parts_that_exist():
    """search_box/page.js finds these by their keys, so renaming one would quietly switch its help off."""
    script = (ROOT / "search_box" / "page.js").read_text()
    code = "".join(path.read_text() for path in ROOT.glob("*.py"))
    keys = set(re.findall(r"\.st-key-([\w-]+)", script))
    assert keys == {"menu", "insights_menu", "full_menu", "more", "insights", "all_pages", "portfolio_save"}
    assert all(re.search(rf'key="{key}"|_list\(.*"{key}"', code) for key in keys)


def test_the_lists_are_short_and_the_search_finds_the_rest(monkeypatch):
    monkeypatch.setattr(top_bar.country_choice, "has_filed", lambda: True)  # Over the Years is left out without its private file
    more = {item.name for items in top_bar.MENU.values() for item in items}
    found = top_bar.search_options({})
    assert len(more) <= 12
    for item in top_bar.ELSEWHERE:
        assert item.name not in more and ("tool", item.name) in found
    assert set(top_bar.PART_OF) <= {item.page for item in top_bar.ELSEWHERE}


def test_pages_that_left_the_menu_are_linked_to():
    code = "".join(path.read_text() for path in (*ROOT.glob("*_view.py"), ROOT / "top_bar.py"))
    for item in top_bar.ELSEWHERE:
        if item.page == "Market" and pulse_view.PARAM not in item.params:
            views = indian_market_view.VIEWS if item.name == "Market Health" else markets_view.VIEWS  # in the USA that is on Risk Monitor
            view = views[item.params.get("view", markets_view.FIRST)]
            assert item.params.get("part", next(iter(view.parts))) in view.parts and item.params.get("movers", "Gainers") in movers_view.LISTS
        elif item.page == "Market":  # a row of Market Pulse
            assert (item.params["view"], item.params["part"]) == (markets_view.MOVERS, pulse_view.VIEW) and item.params[pulse_view.PARAM] in pulse_view.pulse.ROWS
        elif item.name != "New Listings":  # the Market Dashboard's calendar draws this page itself
            assert re.search(rf'(link_to\(|: \(|page_tabs\(.*)"{item.page}"', code), item.page
    assert "listings_view.draw" in (ROOT / "markets_view.py").read_text()


def test_the_order_of_the_menu(monkeypatch):  # the owner's, December 31, 2026
    names = lambda: [item.name for item in top_bar.main_items()]
    assert names() == ["Markets", "Risk Monitor", "Stories", "Strategies", "Screener", "Top Investors", "Unusual Options", "My Stocks"]
    monkeypatch.setattr(top_bar.country_choice, "current", lambda: countries.INDIA)
    assert "Unusual Options" not in names() and names()[-1] == "My Stocks"
    assert names().index("Top Investors") < names().index("Option Strategies")


def test_insights_holds_our_own_research_and_more_only_extras():  # the owner's, December 31, 2026
    names = {title: [item.name for item in items] for title, items in top_bar.MENU.items()}
    {"Companies Being Bought", "Share Dilution Risk", "Private Market", "What Bosses Are Paid For", "Is This Growth Realistic?"} < set(names[top_bar.INSIGHTS])
    assert names["Tools"] == ["Charts", "Compare", "Calculators"]  # Funds left on January 1, 2027, the owner's wish
    assert all(item.page in country_choice.US_PAGES for item in top_bar.MENU[top_bar.INSIGHTS])  # India has none, so no Insights


def test_my_stocks_is_one_link_and_its_two_pages_are_tabs(monkeypatch):
    bar = [item.name for item in top_bar.main_items()]
    assert "My Stocks" in bar and "Portfolio" not in bar and "Watchlist" not in bar
    assert top_bar.PART_OF["Portfolio"] == top_bar.PART_OF["Watchlist"] == "My Stocks"
    leads = lambda: next(item.page for item in top_bar.main_items() if item.name == "My Stocks")
    monkeypatch.setattr(top_bar.members, "has_outsiders", lambda: False)
    assert leads() == "Portfolio"
    monkeypatch.setattr(top_bar.members, "has_outsiders", lambda: True)
    assert leads() == "Watchlist"  # the Portfolio would only ask them for an account
    options = top_bar.search_options({})
    assert options["tool", "Portfolio"] == "Portfolio" and options["tool", "Watchlist"] == "Watchlist" and ("tool", "My Stocks") not in options


def test_more_says_in_a_few_words_what_each_page_is_for():
    under_more = [top_bar.HOME, *top_bar.MAIN, top_bar.OPTION_STRATEGIES, *(item for items in top_bar.MENU.values() for item in items)]
    assert all(0 < len(item.about) <= 50 for item in under_more)  # one line in the menu


def test_an_empty_search_offers_the_largest_companies():
    companies = {f"T{at}": f"Company {at}" for at in range(9)}  # largest first
    assert top_bar.well_known(top_bar.search_options(companies)) == [("stock", f"T{at}") for at in range(6)]


def test_the_bottom_bar_of_a_phone(monkeypatch):
    for country in (countries.US, countries.INDIA):
        monkeypatch.setattr(top_bar.country_choice, "current", lambda: country)
        assert [item.name for item in top_bar.bottom_items()] == ["Home", "Markets", "Strategies", "Screener", "My Stocks"]
    monkeypatch.setattr(top_bar.members, "has_outsiders", lambda: True)
    assert top_bar.bottom_items()[-1].page == "Watchlist"  # the Portfolio needs an account
    assert not any(item.params for item in top_bar.bottom_items())


def test_every_line_in_the_menu_has_an_icon_of_its_own():
    """Funds and the admins' page about funds both had the piggy bank and looked like one page twice (2026-12-31)."""
    listed = re.search(r"^const LISTED = (\[.*\]);$", (ROOT / "fast_site/admin.js").read_text(encoding="utf-8"), re.M)[1]
    icons = {item.name: item.icon for item in [top_bar.HOME, *top_bar.MAIN, top_bar.FRONT, *(item for group in top_bar.MENU.values() for item in group)]} | {name: icon for name, _, icon in json.loads(listed)}
    assert len(set(icons.values())) == len(icons), sorted(icons.items(), key=lambda pair: pair[1])
    assert set(icons.values()) <= set((ROOT / "fast_site/fonts/icons.txt").read_text().split())


def test_every_page_of_insights_answers_one_question():
    shown = [item.page for items in top_bar.questions().values() for item in items]
    assert sorted(shown) == sorted(item.page for item in top_bar.MENU[top_bar.INSIGHTS])
    assert "Insights" in country_choice.US_PAGES  # as its pages
