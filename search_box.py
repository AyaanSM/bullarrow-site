"""The search in the top bar, as a Streamlit component.

    search_box.draw(labels, on_found)

A search with a misspelled name shows the closest ones instead of nothing: search.js counts the letters that differ.
Another page can have a search of its own by passing its own key and place, as Top Investors does.

On a first visit it opens on well-known stocks, or on nothing where no first ones are given. After that it opens on what this visitor
picked before, newest first. That list stays in the visitor's own browser: no account, and nothing is kept on the
server, which only learns the one thing that was just picked. Clearing site data removes it.

On bullarrow.com each stock has today's price beside it, which search.js asks for once the list stands still. "/" goes to the search from
anywhere on a page.

Streamlit's own selectbox can't do this, because it opens on its whole list before anything is typed.
"""

from pathlib import Path

import streamlit as st

import browser_store
import market_names

FOLDER = Path(__file__).resolve().with_suffix("")
KEY = "top_search"
PLACE = browser_store.PREFIX + "searches"
KINDS = {"tool": "Page", "compare": "Page", "investor": "Investor", "firm": "Firm", "option": "Option Strategy", "screen": "Screen", "stock": "Stock", "fund": "Fund", "etf": "Fund",
         "commodity": "Commodity", "crypto": "Crypto", "currency": "Currency", "index": "Index", "rate": "Interest Rate"}  # the word beside each result

HINT = "Find a stock or investor"
MISSING = "We don't cover “{typed}” yet. You can find stocks{funds}, top investors, and markets such as gold, oil and Bitcoin, by name or ticker."
NO_FUND = "{typed} looks like a mutual fund that we don't cover yet."  # in the USA, their tickers have five letters and end in X

# Names that people know better than the company's own
BRANDS = {
    "GOOGL": "Google, YouTube", "META": "Facebook, Instagram, WhatsApp", "MSFT": "Xbox, LinkedIn", "SNAP": "Snapchat", "XYZ": "Square, Cash App", "YUM": "KFC, Taco Bell, Pizza Hut", "MDLZ": "Oreo",
    "TPR": "Coach", "SPCX": "SpaceX, Starlink", "INTU": "TurboTax", "VFC": "Vans, The North Face", "MTCH": "Tinder", "ETERNAL.NS": "Zomato, Blinkit",
}

_HTML = """
<div class="search">
  <label class="field">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
      <circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>
    <input type="text" role="combobox" aria-autocomplete="list"
      aria-expanded="false" aria-controls="found" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="search">
    <button type="button" class="empty" aria-label="Clear the Search" hidden>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6 18 18M18 6 6 18"/></svg></button>
    <button type="button" class="go" hidden></button>
  </label>
  <div class="panel" hidden>
    <div class="head"><span></span><button type="button">Clear</button></div>
    <ul id="found" role="listbox" aria-label="Search results"></ul>
    <p class="nothing" role="status"></p>
  </div>
</div>
"""
_component = st.components.v2.component(
    "offherd_search", html=_HTML, css=(FOLDER / "search.css").read_text(),
    js="\n".join((FOLDER / name).read_text() for name in ("page.js", "search.js")),
)


def picked(labels, key=KEY):
    """What was just picked, for use in the on_found callback. It comes from the browser, so it is checked."""
    found = st.session_state[key].found
    found = tuple(found[:2]) if isinstance(found, list) and all(isinstance(part, str) for part in found) else None  # a third one names a part of a stock's page
    if found and found[0] == "compare":  # "Apple vs Microsoft"
        return found if all(("stock", ticker) in labels for ticker in found[1].split(",")) else None
    return found if found in labels else None


def draw(labels, on_found, also=None, key=KEY, place=PLACE, hint=HINT, first=(), missing=None, button="", stays=False):
    """labels maps (kind, name) to the words shown, in the order that breaks ties between equal matches.

    also maps some of them to other words that find them. first lists what to offer before anything was ever picked.
    missing is what to say when even a misspelling can't explain the search, with {typed} for what was typed. button is the word on a button at its end, if it has one.
    stays is for a page that answers itself, where bullarrow.com must not go to what was picked."""
    also = {**{("stock", ticker): names for ticker, names in BRANDS.items()}, **(also or {})}
    funds = any(kind == "fund" for kind, _ in labels)
    _component(
        key=key, on_found_change=on_found,
        data={"options": [[kind, name, label, also.get((kind, name), "")] for (kind, name), label in labels.items()], "place": place, "kinds": KINDS,
              "hint": hint, "first": [list(item) for item in first], "button": button, "stays": stays, "missing": missing or MISSING.replace("{funds}", ", funds" if funds else ""), "noFund": NO_FUND if funds and not missing else "", "notYet": [] if missing else market_names.NOT_YET},
    )
