"""The part of the Portfolio page where visitors enter what they own, one by one or from a file.

Changes are made to a draft, which becomes the portfolio when the visitor saves it. The rules for what is allowed
are in portfolio_book.py.
"""

import datetime
import html

import pandas as pd
import streamlit as st

import blocks
import browser_store
import countries
import country_choice
import portfolio_book as book
import picture_reader
import portfolio_engine as xray
import portfolio_picture
import portfolio_store as store
import tables
import ticker_picker

DRAFT, EDITING, SOLD = "portfolio_draft", "portfolio_editing", "portfolio_sold"
SELLING, ADDING = "portfolio_selling", "portfolio_adding_sale"  # the line whose sale is being entered, and whether an old sale is
PICKER = "portfolio_picker"
PER_PAGE = 15
IMPORT_HELP = "Add many holdings at once from a screenshot, a CSV file or a pasted list."
SHOWN_PROBLEMS = 8
COLUMNS = [2.4, 1.5, 1.5, 1.6, 1.7]
OLDEST = datetime.date(1950, 1, 1)
TEMPLATES = {
    "us": b"Ticker,Quantity,Cost per share,Purchase date\nAAPL,10,150.25,2024-03-15\nVOO,12.5,410,\nMSFT,5,,\n",
    "in": b"Ticker,Quantity,Cost per share,Purchase date\nTCS,10,3550.25,2024-03-15\nNIFTYBEES,120,245,\nRELIANCE,5,,\n",
}
PASTED = {"us": "AAPL 10 @ 150\nMSFT 5\nVOO $2,000", "in": "TCS 10 @ 3550\nRELIANCE 5\nNIFTYBEES ₹20,000"}
MONEY_ICONS = {"us": ":material/attach_money:", "in": ":material/currency_rupee:"}


# ---------------------------------------------------------------- the draft

def is_open():
    return st.session_state.get(EDITING, False)


def start(lots=None):
    """Open the editor with these lots, or with what is saved."""
    if store.chosen() == book.ALL:  # only one portfolio at a time can be changed
        store.choose(0)
    st.session_state[DRAFT], st.session_state[SOLD] = [], []
    _add(store.lots() if lots is None else lots)
    _add(store.sales() if lots is None else [], SOLD)
    st.session_state[EDITING] = True


def stop():
    for name in (DRAFT, SOLD, EDITING, SELLING, ADDING, "portfolio_error"):
        st.session_state.pop(name, None)


def _draft():
    return st.session_state.setdefault(DRAFT, [])


def _sold():
    return st.session_state.setdefault(SOLD, [])


def _add(lots, to=DRAFT):
    """Every line gets a number of its own, so that its boxes keep their values when other lines go."""
    for lot in lots:
        number = st.session_state["portfolio_number"] = st.session_state.get("portfolio_number", 0) + 1
        st.session_state.setdefault(to, []).append({**lot, "id": number})


def _error(text=None):
    st.session_state["portfolio_error"] = text


def _reset(prefix):
    """Empty the boxes of a form by giving them new keys."""
    st.session_state[f"{prefix}_form"] = st.session_state.get(f"{prefix}_form", 0) + 1


def _key(prefix, name):
    return f"{prefix}_{name}_{st.session_state.get(f'{prefix}_form', 0)}"


def _entered(prefix):
    """The amounts and the date in a form, as a lot holds them."""
    values = {name: st.session_state.get(_key(prefix, name)) for name in ("shares", "cost", "date")}
    return {**values, "date": values["date"].isoformat() if values["date"] else None, "cost": values["cost"] or None}


def _is_full():
    """Whether no more lines fit. Says so to the visitor."""
    full = len(_draft()) >= store.room()[0]
    if full:
        _error(f"You can keep {book.MOST_LOTS} lines" + (", in all your portfolios together." if len(store.names()) > 1 else "."))
    return full


def _no_room_for_sales():
    full = len(_sold()) >= store.room()[1]
    if full:
        _error(f"You can keep {book.MOST_SALES} past sales" + (", in all your portfolios together." if len(store.names()) > 1 else "."))
    return full


def _wrong_sale(shares, sold_for, sold_on, bought):
    """What is missing or can't be, or None."""
    if not shares or not sold_for or not sold_on:
        return "Enter how many shares you sold, the price of one and the day."
    if bought and sold_on.isoformat() < bought:
        return "The sale can't be before the purchase."
    return None


def _sell(number):
    """Takes the shares that were sold out of a line, and keeps the sale."""
    lot = next(lot for lot in _draft() if lot["id"] == number)
    shares, sold_for, sold_on = (st.session_state.get(f"portfolio_sell_{name}_{number}") for name in ("shares", "price", "date"))
    if problem := _wrong_sale(shares, sold_for, sold_on, lot["date"]):
        return _error(problem)
    if shares > (lot["shares"] or 0) * (1 + 1e-9):
        return _error(f"This line has {lot['shares'] or 0:.10g} shares of {countries.short(lot['ticker'])}, so you can't sell {shares:.10g} from it.")
    if _no_room_for_sales():
        return None
    left, sale = book.sell(lot, shares, sold_for, sold_on.isoformat())
    if left is None:
        _remove(number)
    else:
        lot["shares"] = left["shares"]
        st.session_state[f"portfolio_shares_{number}"] = left["shares"]  # the box keeps its own number otherwise, and gives it back
    _add([sale], SOLD)
    st.session_state.pop(SELLING, None)
    return _error()


def _add_sale(known):
    """A sale of something that isn't in the list any more. The stock itself may be gone, so any ticker will do."""
    written, lot = (st.session_state.get(_key("sale", "ticker")) or "").strip(), _entered("sale")
    sold_for, sold_on = st.session_state.get(_key("sale", "sold_for")), st.session_state.get(_key("sale", "sold_on"))
    ticker, suffix = book.clean_ticker(written), country_choice.current().suffix
    if suffix and written and not written.upper().endswith(suffix):
        ticker = book.clean_ticker(written + suffix)
    if not ticker:
        return _error("Enter the ticker of what you sold, such as " + ("DIS." if not suffix else "WIPRO."))
    if problem := _wrong_sale(lot["shares"], sold_for, sold_on, lot["date"]):
        return _error(problem)
    if _no_room_for_sales():
        return None
    _add([{"ticker": ticker, **lot, "soldFor": sold_for, "soldOn": sold_on.isoformat()}], SOLD)
    st.session_state.pop(ADDING, None)
    _reset("sale")
    return _error()


def _add_listed():
    ticker, lot = st.session_state.get("portfolio_pick"), _entered("listed")
    if not ticker:
        return _error("Pick a ticker first.")
    if not lot["shares"]:
        return _error(f"Enter how many shares of {countries.short(ticker)} you own.")
    if _is_full():
        return None
    _add([{"ticker": ticker, **lot}])
    _error()
    _reset("listed")
    st.session_state["portfolio_pick"] = None


def _add_custom(known):
    entered = {name: st.session_state.get(_key("custom", name)) for name in ("name", "ticker", "price", "kind")}
    ticker, name, lot = book.clean_ticker(entered["ticker"] or ""), book.clean_name(entered["name"] or ""), _entered("custom")
    if not name:
        return _error("Give the holding a name.")
    if not ticker:
        return _error("Give it a short ticker of up to 12 letters and numbers, such as CASH.")
    if ticker in known:
        return _error(f"We have prices for {ticker}, so add it under Stocks and funds.")
    if any(other["ticker"] == ticker for other in _draft()):
        return _error(f"{ticker} is already in your list. Change it there, or use another ticker.")
    if not lot["shares"] or not entered["price"]:
        return _error("Enter a quantity and what one is worth now.")
    if _is_full():
        return None
    _add([{"ticker": ticker, **lot, "price": entered["price"], "name": name, "kind": entered["kind"]}])
    _error()
    _reset("custom")


def _change(number, name):
    value = st.session_state[f"portfolio_{name}_{number}"]
    if isinstance(value, datetime.date):
        value = value.isoformat()
    for lot in _draft():
        if lot["id"] == number:
            lot[name] = value or None
            if name == "price":  # every purchase of one custom holding has the same price today
                for other in _draft():
                    if other["ticker"] == lot["ticker"]:
                        other["price"] = value or None
    _error()


def _remove(number):
    st.session_state[DRAFT] = [lot for lot in _draft() if lot["id"] != number]


def _forget_sale(number):
    st.session_state[SOLD] = [sale for sale in _sold() if sale["id"] != number]


def _another(number):
    """A second purchase of the same thing, right below the first."""
    draft = _draft()
    if _is_full():
        return None
    at = next(at for at, lot in enumerate(draft) if lot["id"] == number)
    _add([{**draft[at], "shares": None, "cost": None, "date": None}])
    draft.insert(at + 1, draft.pop())


def _save(on_save):
    empty = [lot["ticker"] for lot in _draft() if not lot["shares"] or not lot.get("price", 1)]
    if empty:
        return _error(f"Enter a quantity for {', '.join(dict.fromkeys(map(countries.short, empty)))}, or remove the line.")
    plain = lambda items: [{name: value for name, value in item.items() if name != "id"} for item in items]
    try:
        store.save(plain(_draft()), plain(_sold()))
    except ValueError:
        return _error("Your portfolios are too large to keep in your browser. Combine some purchases of the same stock.")
    stop()
    on_save()


# ---------------------------------------------------------------- drawing

def draw_styles(colors):
    st.html(f"""<style>
.st-key-portfolio_rows {{gap: 0;}}
[class*="st-key-portfolio_row_"], .st-key-portfolio_labels {{border-bottom: 1px solid {colors['line']}; padding: .7rem 0;}}
.st-key-portfolio_labels p {{font-weight: 500; font-size: var(--text);}}
[class*="st-key-portfolio_sold_"] button {{min-width: 3.7rem; padding-inline: .7rem;}} [class*="st-key-portfolio_sold_"] button * {{overflow: visible; text-overflow: clip;}}
.pe-selling {{font-weight: 600; font-size: var(--text); margin: 0;}}
[class*="st-key-portfolio_sell_form_"], .st-key-portfolio_old_sale {{background: {colors['panel']}; border-radius: 12px; padding: 1rem 1.1rem;}}
.st-key-portfolio_past {{gap: 0; margin-top: 1.2rem;}}
[class*="st-key-portfolio_sale_row_"] .stButton {{display: flex; justify-content: flex-end;}} .st-key-portfolio_past > [data-testid="stLayoutWrapper"]:first-child {{margin-bottom: .8rem;}}
[class*="st-key-portfolio_sale_row_"] {{border-top: 1px solid {colors['line']}; padding: .6rem 0;}}
.pe-sale {{display: grid; grid-template-columns: 1.4fr 1fr 1fr 1fr; gap: .6rem; align-items: center; font-size: var(--text); font-variant-numeric: tabular-nums; line-height: 1.4;}}
.pe-sale > * {{text-align: right;}} .pe-sale > :first-child {{text-align: left;}} .pe-sale b {{font-weight: 500;}}
.pe-day {{white-space: nowrap;}} .pe-sale small {{display: block; color: {colors['muted']}; font-size: var(--small);}}
.pe-name b {{display: block; font-weight: 500; font-size: var(--text); line-height: 1.35;}}
.pe-name span {{display: block; color: {colors['muted']}; font-size: var(--table); line-height: 1.35; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
/* Nobody steps a share count up by one, so the boxes are only for typing */
.st-key-block_editor [data-testid^="stNumberInputStep"] {{display: none;}}
.pk-space {{height: .78rem;}}
.pk-label {{font-size: var(--table); line-height: 1.6; margin-bottom: -.62rem;}}
/* The open list has to lie over the lines and blocks below it */
.st-key-portfolio_new:focus-within {{position: relative; z-index: 50;}}
.st-key-portfolio_new > [data-testid="stHorizontalBlock"], .st-key-portfolio_new [data-testid="stColumn"] {{overflow: visible;}}
@media (max-width: 640px) {{
  .st-key-portfolio_labels {{display: none;}}
  [class*="st-key-portfolio_sale_row_"] > div > [data-testid="stHorizontalBlock"] {{flex-wrap: nowrap; gap: .4rem;}}
  [class*="st-key-portfolio_sale_row_"] [data-testid="stColumn"] {{min-width: 0 !important; flex: 1 1 auto !important;}} [class*="st-key-portfolio_sale_row_"] [data-testid="stColumn"]:last-child {{flex: 0 0 auto !important; width: auto;}}
  .pe-sale {{grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; white-space: nowrap;}} .pe-sale small {{white-space: normal;}} .pe-sale > :first-child {{grid-column: 1 / -1;}} .pe-sale > :nth-child(2) {{text-align: left;}}
  [class*="st-key-portfolio_row_"] [data-testid="stHorizontalBlock"] {{flex-direction: row; flex-wrap: wrap; gap: .6rem;}}
  [class*="st-key-portfolio_row_"] [data-testid="stColumn"] {{flex: 1 1 40% !important; min-width: 40% !important;}}
  .pk-space {{display: none;}}
  .st-key-portfolio_new > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"], .st-key-portfolio_new > [data-testid="stHorizontalBlock"] {{flex-direction: row; flex-wrap: wrap; gap: .8rem .6rem; align-items: flex-end;}}
  .st-key-portfolio_new [data-testid="stColumn"] {{flex: 1 1 40% !important; min-width: 40% !important;}} .st-key-portfolio_new [data-testid="stColumn"]:first-child {{flex: 1 1 100% !important;}}
  [class*="st-key-portfolio_row_"] [data-testid="stColumn"]:first-child {{flex: 1 1 40% !important; order: -2;}}
  [class*="st-key-portfolio_row_"] [data-testid="stColumn"]:last-child {{flex: 0 0 auto !important; min-width: 0 !important; order: -1;}}
  [class*="st-key-portfolio_row_"] [data-testid="stColumn"]:last-child * {{flex-wrap: nowrap;}}
  [class*="st-key-portfolio_row_"] [class*="st-key-portfolio_sell_form_"] [data-testid="stColumn"]:nth-child(n) {{order: 0; flex: 1 1 40% !important; min-width: 40% !important;}}
  [class*="st-key-portfolio_row_"] [class*="st-key-portfolio_sell_form_"] [data-testid="stColumn"]:nth-child(n + 3) {{min-width: 100% !important;}}
}}
</style>""")


def _boxes(shares_key, cost_key, date_key, columns, label="collapsed", lot=None, change=None):
    """The three boxes of a purchase. change(name) is called for a line that is already in the list."""
    lot, today = lot or {}, datetime.date.today()
    options = lambda name: {"label_visibility": label, **({"on_change": change, "args": (lot["id"], name)} if change else {})}
    columns[0].number_input(
        "Quantity (Required)", min_value=0.0, max_value=book.LARGEST, value=lot.get("shares"), step=None, format="%.10g",
        placeholder="0.00", key=shares_key, **options("shares"),
    )
    columns[1].number_input(
        "Cost per Share", min_value=0.0, max_value=book.LARGEST, value=lot.get("cost"), step=None, format="%.10g", icon=MONEY_ICONS[country_choice.current().code],
        placeholder="0.00", key=cost_key, **options("cost"),
    )
    columns[2].date_input(
        "Purchase Date", value=datetime.date.fromisoformat(lot["date"]) if lot.get("date") else None, min_value=OLDEST, max_value=today,
        format="MM/DD/YYYY" if country_choice.current() is countries.US else "DD/MM/YYYY", key=date_key, **options("date"),
    )


def _draw_new_listed(options, names):
    def pick():
        st.session_state["portfolio_pick"] = ticker_picker.picked(PICKER, options) or st.session_state.get("portfolio_pick")
        _error()

    chosen = st.session_state.get("portfolio_pick")
    with st.container(key="portfolio_new"):
        columns = st.columns(COLUMNS, vertical_alignment="top")
        with columns[0]:
            st.html('<div class="pk-label">Ticker (Required)</div>')
            ticker_picker.draw(options, chosen, PICKER, pick)
            if chosen:
                st.caption(html.escape(names[chosen]))
        _boxes(_key("listed", "shares"), _key("listed", "cost"), _key("listed", "date"), columns[1:4], "visible")
        with columns[4]:
            st.html('<div class="pk-space"></div>')
            st.button("Add", icon=":material/add:", key="portfolio_add", on_click=_add_listed, width="stretch")


def _draw_new_custom(known):
    st.caption("For cash, a house, coins or anything else we have no prices for. It counts in your total at the price you type, and isn't part of the risk check.")
    first = st.columns([2.2, 1.4, 1.4, 1.6])
    first[0].text_input("Name (Required)", key=_key("custom", "name"), max_chars=book.MOST_NAME, placeholder="Savings account")
    first[1].text_input("Ticker (Required)", key=_key("custom", "ticker"), max_chars=12, placeholder="CASH")
    first[2].selectbox("Type", book.KINDS, index=len(book.KINDS) - 1, key=_key("custom", "kind"))
    first[3].number_input(
        "Price of One Now (Required)", min_value=0.0, max_value=book.LARGEST, value=None, step=None, format="%.10g", icon=MONEY_ICONS[country_choice.current().code],
        placeholder="1.00", key=_key("custom", "price"), help="For cash, enter 1 here and the amount as the quantity.",
    )
    second = st.columns([1.6, 1.6, 1.6, 1.8], vertical_alignment="bottom")
    _boxes(_key("custom", "shares"), _key("custom", "cost"), _key("custom", "date"), second[:3], "visible")
    second[3].button("Add Custom Holding", icon=":material/add:", key="portfolio_add_custom", on_click=_add_custom, args=(known,), width="stretch")


def _draw_lines(names):
    draft = _draft()
    pages = -(-len(draft) // PER_PAGE)
    page = 1
    with st.container(key="portfolio_rows"):
        with st.container(key="portfolio_labels"):
            for column, label in zip(st.columns(COLUMNS), ("Your List", "Quantity", "Cost per Share", "Purchase Date", "")):
                column.markdown(label)
        if pages > 1:
            page = min(st.session_state.get("portfolio_page", 1), pages)
        for lot in draft[(page - 1) * PER_PAGE:page * PER_PAGE]:
            number, custom = lot["id"], book.is_custom(lot)
            with st.container(key=f"portfolio_row_{number}"):
                columns = st.columns(COLUMNS, vertical_alignment="center")
                name = f"{lot['name']} ({lot['kind'].lower()})" if custom else names.get(lot["ticker"], "No longer in our data")
                columns[0].html(f'<div class="pe-name"><b>{html.escape(countries.short(lot["ticker"]))}</b><span>{html.escape(str(name))}</span></div>')
                _boxes(f"portfolio_shares_{number}", f"portfolio_cost_{number}", f"portfolio_date_{number}", columns[1:4], lot=lot, change=_change)
                with columns[4].container(horizontal=True, gap="small", horizontal_alignment="right", vertical_alignment="center"):
                    if custom:
                        with st.popover("", icon=":material/edit:", help="Change its price"):
                            st.number_input(
                                f"Price of one {lot['ticker']} now", min_value=0.0, max_value=book.LARGEST, value=lot["price"], step=None, format="%.10g",
                                key=f"portfolio_price_{number}", on_change=_change, args=(number, "price"),
                            )
                    if not custom:
                        st.button("Sold", key=f"portfolio_sold_{number}", on_click=_open_sale, args=(number,), help=f"Enter a sale of {countries.short(lot['ticker'])}")
                    st.button("", icon=":material/add:", key=f"portfolio_more_{number}", on_click=_another, args=(number,), help=f"Add Another Purchase of {countries.short(lot['ticker'])}", type="tertiary")
                    st.button("", icon=":material/delete:", key=f"portfolio_remove_{number}", on_click=_remove, args=(number,), help=f"Remove {countries.short(lot['ticker'])}", type="tertiary")
                if st.session_state.get(SELLING) == number and not custom:
                    _draw_sale_form(lot, names)
    if pages > 1:
        st.segmented_control("Page", range(1, pages + 1), default=1, required=True, key="portfolio_page")


def _open_sale(number):
    st.session_state[SELLING] = None if st.session_state.get(SELLING) == number else number
    _error()


def _money_box(place, label, key):
    place.number_input(label, min_value=0.0, max_value=book.LARGEST, value=None, step=None, format="%.10g", icon=MONEY_ICONS[country_choice.current().code], placeholder="0.00", key=key)


def _day_box(place, label, key):
    place.date_input(label, value=None, min_value=OLDEST, max_value=datetime.date.today(), format="MM/DD/YYYY" if country_choice.current() is countries.US else "DD/MM/YYYY", key=key)


def _draw_sale_form(lot, names):
    """Below a line: how much of it was sold."""
    number = lot["id"]
    with st.container(key=f"portfolio_sell_form_{number}"):
        st.html(f'<p class="pe-selling">What Did You Sell of {html.escape(str(names.get(lot["ticker"]) or countries.short(lot["ticker"])))}?</p>')
        columns = st.columns([1, 1, 1, .8], vertical_alignment="bottom")
        columns[0].number_input("Quantity", min_value=0.0, max_value=book.LARGEST, value=None, step=None, format="%.10g", placeholder=f"Up to {lot['shares'] or 0:.10g}", key=f"portfolio_sell_shares_{number}")
        _money_box(columns[1], "Price per Share", f"portfolio_sell_price_{number}")
        _day_box(columns[2], "Sale Date", f"portfolio_sell_date_{number}")
        columns[3].button("Add Sale", type="primary", key=f"portfolio_sell_{number}", on_click=_sell, args=(number,), width="stretch")


def _sale_html(sale, names):
    price = lambda value, day: f"<span>{countries.exact(value, country_choice.current(), 2) if value else '?'}<small>{_short_day(day)}</small></span>"
    gain = sale["shares"] * (sale["soldFor"] - sale["cost"]) if sale["cost"] else None
    said = '<span>?<small>No cost given</small></span>' if gain is None else f'<span class="{"pf-up" if gain > 0 else "pf-down" if gain < 0 else ""}">{"+" if gain >= 0 else chr(0x2212)}{countries.exact(abs(gain), country_choice.current(), 2)}<small>{"Gain" if gain >= 0 else "Loss"}</small></span>'
    name = names.get(sale["ticker"], "")
    return (f'<div class="pe-sale"><span><b>{html.escape(countries.short(sale["ticker"]))}</b> {html.escape(str(name))}<small>{sale["shares"]:.10g} share{"" if sale["shares"] == 1 else "s"}</small></span>'
            f'{price(sale["cost"], "Bought " + sale["date"] if sale["date"] else None)}{price(sale["soldFor"], "Sold " + sale["soldOn"])}{said}</div>')


def _short_day(text):
    """Bought 2025-02-06 as Bought Feb 6, 2025."""
    if not text:
        return "Bought, no date"
    word, day = text.split(" ")
    day = datetime.date.fromisoformat(day)
    return f"{word} <span class=pe-day>{day:%b} {day.day}, {day.year}</span>"


def _draw_sales(names, known):
    """What was sold, and a form for a sale of something that isn't in the list."""
    sold = sorted(_sold(), key=lambda sale: sale["soldOn"], reverse=True)
    with st.container(key="portfolio_past"):
        title, more = st.columns([3, 1.4], vertical_alignment="center")
        title.html(f'<h2 class="block-title">Past Sales</h2>{"" if sold else "<p class=block-note>Add them to see what your money really earned.</p>"}')
        more.button("Add a Past Sale", icon=":material/add:", key="portfolio_old_sale_open", on_click=lambda: st.session_state.update({ADDING: not st.session_state.get(ADDING)}), width="stretch")
        if st.session_state.get(ADDING):
            with st.container(key="portfolio_old_sale"):
                first, second = st.columns(3, vertical_alignment="bottom"), st.columns(3, vertical_alignment="bottom")
                first[0].text_input("Ticker (Required)", key=_key("sale", "ticker"), max_chars=15, placeholder="WIPRO" if country_choice.current().suffix else "DIS")
                first[1].number_input("Quantity (Required)", min_value=0.0, max_value=book.LARGEST, value=None, step=None, format="%.10g", placeholder="0.00", key=_key("sale", "shares"))
                _money_box(first[2], "Cost per Share", _key("sale", "cost"))
                _day_box(second[0], "Purchase Date", _key("sale", "date"))
                _money_box(second[1], "Sale Price per Share (Required)", _key("sale", "sold_for"))
                _day_box(second[2], "Sale Date (Required)", _key("sale", "sold_on"))
                st.button("Add Sale", type="primary", key="portfolio_old_sale_add", on_click=_add_sale, args=(known,), width="stretch")
        pages, page = -(-len(sold) // PER_PAGE), 1
        if pages > 1:
            page = min(st.session_state.get("portfolio_sales_page", 1), pages)
        for sale in sold[(page - 1) * PER_PAGE:page * PER_PAGE]:
            with st.container(key=f"portfolio_sale_row_{sale['id']}"):
                line, remove = st.columns([20, 1], vertical_alignment="center")
                line.html(_sale_html(sale, names))
                remove.button("", icon=":material/delete:", key=f"portfolio_forget_{sale['id']}", on_click=_forget_sale, args=(sale["id"],), help="Remove this sale. The shares don't come back to your list", type="tertiary")
        if pages > 1:
            st.segmented_control("Page of Sales", range(1, pages + 1), default=1, required=True, key="portfolio_sales_page", label_visibility="collapsed")


def _exact(amount):
    return countries.exact(amount, country_choice.current(), 0).replace("$", "\\$")


def total_of(lots, quotes):
    """What the filled lines are worth together."""
    return sum(
        lot["shares"] * (lot["price"] if book.is_custom(lot) else quotes["price"].get(lot["ticker"], 0)) for lot in lots if lot["shares"] and lot.get("price", 1)
    )


def draw_editor(options, names, quotes, on_save):
    """The whole editor. on_save is called once the portfolio has been kept."""
    draft, first_time = _draft(), not store.lots() and not store.sales()
    several = len(store.names()) > 1
    with blocks.block("editor"):
        title, upload = st.columns([3, 1], vertical_alignment="center")
        title.html(f'<h1 class="page-title">{"Create Your Portfolio" if first_time else "Edit Your Holdings"}</h1>' + (f'<p class="block-note">{html.escape(store.names()[store.chosen()])}</p>' if several else ""))
        with upload:
            upload_button(names, quotes, "editor")
        listed, custom = st.tabs(["Stocks and Funds", "Custom Holdings"])
        with listed:
            _draw_new_listed(options, names)
        with custom:
            _draw_new_custom(set(quotes.index))
        if error := st.session_state.get("portfolio_error"):
            st.warning(error, icon=":material/info:")
        if draft:
            _draw_lines(names)
        else:
            st.caption("Nothing added yet. Cost and date are optional, and they let us show your total gain and compare it with the market.")
        _draw_sales(names, quotes.index)
        words, cancel, save = st.columns([3, 1, 1.5], vertical_alignment="center")
        if draft:
            words.markdown(f"**{len({lot['ticker'] for lot in draft})} holdings, about {_exact(total_of(draft, quotes))}** at the latest prices".replace("**1 holdings", "**1 holding"))
        cancel.button("Cancel", key="portfolio_cancel", on_click=stop, width="stretch")
        save.button(
            "Create Portfolio" if first_time else "Save Changes", type="primary", key="portfolio_save", on_click=_save, args=(on_save,),
            disabled=first_time and not draft and not _sold(), width="stretch",
        )
        browser_store.say_where("editor", f"Your holdings stay in this browser. We don't keep a copy. {browser_store.CAN_VANISH}", "Your holdings are saved in your account.")


# ---------------------------------------------------------------- files

def upload_button(names, quotes, place, **options):
    options = {"help": IMPORT_HELP, **options}
    if st.button("Import", icon=":material/upload:", key=f"portfolio_upload_{place}", width="stretch", **options):
        open_upload(names, quotes)


def _use(lots, replace):
    if not is_open():
        start()
    sales, lots = [lot for lot in lots if book.is_sale(lot)], [lot for lot in lots if not book.is_sale(lot)]
    if replace:
        st.session_state[DRAFT] = []
        if sales:  # a file from a broker has none, and then those that were typed in stay
            st.session_state[SOLD] = []
    most, most_sales = store.room()
    _add(lots[:max(most - len(_draft()), 0)])
    _add(sales[:max(most_sales - len(_sold()), 0)], SOLD)
    _error()


def _plain(text):
    """Keep what came from a file from being read as Markdown."""
    return "".join(f"\\{c}" if c in r"\`*_{}[]()#+-.!|~$:<>&" else c for c in str(text)[:60])


def _preview(lots, problems, notes, names, place):
    if problems:
        listed = "; ".join(f"**{_plain(what)}** ({reason})" for what, reason in problems[:SHOWN_PROBLEMS])
        more = f"; and {len(problems) - SHOWN_PROBLEMS} more" if len(problems) > SHOWN_PROBLEMS else ""
        st.warning(f"Left out: {listed}{more}.", icon=":material/info:")
    for note in notes:
        st.caption(note)
    if not lots:
        st.markdown("None of these lines could be used.")
        return
    dated, sold = any(lot["date"] for lot in lots), any(map(book.is_sale, lots))
    tables.draw(
        pd.DataFrame({
            "Ticker": [countries.short(lot["ticker"]) for lot in lots], "Name": [lot.get("name") or names.get(lot["ticker"], "") for lot in lots],
            "Quantity": pd.Series([lot["shares"] for lot in lots], dtype=float), "Cost per Share": pd.Series([lot["cost"] for lot in lots], dtype=float),
            **({"Purchase Date": [lot["date"] for lot in lots]} if dated else {}),
            **({"Sale Price": pd.Series([lot.get("soldFor") for lot in lots], dtype=float), "Sale Date": [lot.get("soldOn") for lot in lots]} if sold else {}),
        }),
        hide_index=True, height=36 * min(len(lots) + 1, 8) + 3, row_height=36, placeholder="",
        column_config={"Quantity": st.column_config.NumberColumn(format="%,.10g"), "Cost per Share": st.column_config.NumberColumn(format=f"{country_choice.current().sign}%,.2f"), "Sale Price": st.column_config.NumberColumn(format=f"{country_choice.current().sign}%,.2f")},
    )
    replace = True
    if _draft() if is_open() else store.lots():
        choice = st.segmented_control(
            "You Already Have Holdings", ["Replace Them", "Add to Them"], default="Replace Them", required=True, key=f"portfolio_mode_{place}",
        )
        replace = choice == "Replace Them"
    if st.button(f"Use {'this line' if len(lots) == 1 else f'these {len(lots)} lines'}", type="primary", key=f"portfolio_use_{place}", width="stretch"):
        _use(lots, replace)
        st.rerun()


@st.dialog("Add Your Holdings", width="medium")
def open_upload(names, quotes):
    """The window for a screenshot, a file or a pasted list. What it finds goes to the editor, to be checked and saved."""
    picture_tab, file_tab, list_tab = st.tabs(["Screenshot", "CSV File", "Paste a List"])
    with picture_tab:
        st.markdown("Take a screenshot of the list of holdings in your broker's app or website. We read the stocks, quantities and costs from it.")
        if pictures := picture_reader.draw("portfolio_picture"):
            try:
                lots, problems, notes = portfolio_picture.read_pictures(pictures, names, quotes["price"].to_dict(), country_choice.current().suffix)
            except portfolio_picture.NothingFound as error:
                st.warning(str(error), icon=":material/info:")
            else:
                if lots:
                    st.markdown("**Compare this with your picture.** Reading isn't perfect. You can correct every number in the next step, before anything is saved.")
                _preview(lots, problems, notes, names, "picture")
    with file_tab:
        st.markdown("Download your positions as a CSV from your broker, then choose that file here. You can check everything before it's saved.")
        file = st.file_uploader("CSV File", type=["csv", "txt"], max_upload_size=1, key="portfolio_file", label_visibility="collapsed")
        if file is None:
            st.markdown("It needs a **ticker** or **symbol** column and a **quantity** or **shares** column. Cost and purchase date are used if they're there. A line with a **sale price** and a **sale date** is a past sale.")
            st.download_button("Download a Template", TEMPLATES[country_choice.current().code], "portfolio-template.csv", "text/csv", icon=":material/download:", type="tertiary", on_click="ignore")
        else:
            try:
                lots, problems, notes = book.read_csv(file.getvalue(), set(quotes.index), country_choice.current() is countries.INDIA)
            except book.UnreadableFile as error:
                st.warning(str(error), icon=":material/info:")
            else:
                _preview(lots, problems, notes, names, "file")
    with list_tab:
        text = st.text_area(
            "One Holding per Line", key="portfolio_paste", height=150, max_chars=20_000, placeholder=PASTED[country_choice.current().code],
            help="Add @ and the price you paid for one share to see your total gain or loss.",
        )
        unit, total = st.columns(2)
        meaning = unit.segmented_control("The Numbers Are", list(store.UNITS), default="Shares", format_func=lambda unit: "Rupees" if unit == "Dollars" and country_choice.current().sign == "₹" else unit, required=True, key="portfolio_paste_unit")
        worth = store.NOTIONAL
        if meaning == "Percent" or "%" in text:
            worth = total.number_input("Portfolio's Total Value", min_value=1.0, max_value=book.LARGEST, value=float(store.NOTIONAL), step=None, format="%.10g", icon=MONEY_ICONS[country_choice.current().code], key="portfolio_paste_total")
        st.button("Check My List", key="portfolio_check")  # leaving the box is enough, but not everyone knows that
        if text.strip():
            rows, problems = xray.parse_holdings(text, names, store.UNITS[meaning])
            lots, more = book.lots_from_rows(rows, quotes["price"].to_dict(), worth)
            _preview(lots, problems + more, [], names, "list")
