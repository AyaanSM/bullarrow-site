"""Accounts: the Sign in button, the Account page, and the invitation shown in place of a page that needs an account.

Auth0 keeps the accounts and shows the sign-in page, and Streamlit's own st.login connects to it, so this app never
sees a password. Everything here depends on the app's secret settings, which docs/accounts-setup.md explains:

- Without an [auth] section there is no sign-in, nothing is drawn, and every page is open.
- [auth.email], [auth.google] and [auth.apple] each add one button.
- lock_pages = true in [accounts] asks for an account on settings.ACCOUNT_PAGES and the parts that members.py keeps. It does nothing
  while sign-in isn't set up, so a mistake there can't shut everyone out.
- delete_client_id and delete_client_secret in [accounts] belong to a second Auth0 application, which can delete accounts
  and do nothing else. Without them the Account page asks people to write to the contact address instead.

An account holds a name and an email address. On this site the portfolio and the watchlist stay in the visitor's browser. On
bullarrow.com, which draws the same pages, they are saved in the account too (browser_store.IN_ACCOUNTS and fast_site/lists.js).
"""

import html
import logging
import time

import streamlit as st

import account_service
import blocks
import browser_store
import country_choice
import members
import portfolio_book as book
import scans_view
import terms_view
import tool_data
import watchlist_view
from settings import BRAND

WAYS = {"google": "Continue with Google", "apple": "Continue with Apple", "email": "Continue with Email"}
RETURN_TO = "return_to"  # its name in the visitor's browser
RETURN_WITHIN = 15 * 60  # seconds from the invitation to coming back signed in
DOWNLOADS = 5  # tables a month, as A_MONTH in fast_site/tables.js
FREE = f"{members.NOTE} There is nothing to pay."
LABELS = {"Market": "Market Dashboard", "Old Screener": "Screener"}  # pages whose name in app.py isn't their title

_GOOGLE = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E"
    "%3Cpath fill='%23EA4335' d='M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z'/%3E"
    "%3Cpath fill='%234285F4' d='M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z'/%3E"
    "%3Cpath fill='%23FBBC05' d='M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z'/%3E"
    "%3Cpath fill='%2334A853' d='M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z'/%3E%3C/svg%3E"
)
_APPLE = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014"
    "-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 "
    "3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376"
    "-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701'/%3E%3C/svg%3E"
)
_MAIL = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linejoin='round'%3E"
    "%3Crect x='2.5' y='4.5' width='19' height='15' rx='2.5'/%3E%3Cpath d='m3 6.5 9 7 9-7'/%3E%3C/svg%3E"
)


# ---------------------------------------------------------------- what is set up

def _settings(section):
    """A section of the app's secret settings, or nothing. Asking for one when there is no settings file is an error."""
    try:
        return st.secrets.get(section) or {}
    except FileNotFoundError:
        return {}


def ways():
    """The ways to sign in that are set up, in the order of the buttons."""
    auth = _settings("auth")
    if not (auth.get("redirect_uri") and auth.get("cookie_secret")):
        return []
    needed = ("client_id", "client_secret", "server_metadata_url")
    return [way for way in WAYS if all((auth.get(way) or {}).get(name) for name in needed)]


def is_set_up():
    return bool(ways())


def signed_in():
    return is_set_up() and bool(st.user.get("is_logged_in"))


def asks_for_accounts():
    """Whether this visitor only sees what is open to everyone."""
    return _settings("accounts").get("lock_pages") is True and is_set_up() and not signed_in()


def needs_account(name):
    """Whether this visitor has to sign in before seeing the page with this name in app.py's PAGES."""
    return name in members.whole_pages() and asks_for_accounts()


def contact():
    return str(_settings("accounts").get("contact") or "")


# ---------------------------------------------------------------- the top bar

def draw_in_bar(pages):
    """The button at the right end of the bar, on computers. Draws nothing until sign-in is set up."""
    if not is_set_up():
        return
    st.html("""<style>
.st-key-account a {padding: .4rem .85rem; border-radius: 10px; border: 1px solid var(--button); background: var(--button);}
.st-key-account a:hover {background: var(--button); filter: brightness(1.12);}
.st-key-account a p {font-size: var(--bar-text); font-weight: 500; white-space: nowrap; color: #ffffff;}
/* With an account there is nothing left to ask for, so the button turns quiet. bullarrow.com marks the page itself */
:is(:root[data-account] .st-key-account, .st-key-account:has(.st-key-account_open)) a {background: none; border-color: var(--button-edge);}
:is(:root[data-account] .st-key-account, .st-key-account:has(.st-key-account_open)) a p {color: inherit;}
.st-key-full_menu > :has(> .st-key-account_in_menu), .st-key-account_in_menu > * {grid-column: 1 / -1;}
@media (max-width: 1240px) { /* where look.py swaps the links for the one Menu */
  .st-key-top_bar > :has(> .st-key-account) {display: none;}
}
</style>""")
    with st.container(key="account", width="content"), st.container(key="account_open" if signed_in() else "account_new", width="content"):
        st.page_link(pages["Account"], label="Account" if signed_in() else "Sign In")


def draw_in_menu(pages):
    """The same as the first line of the menu, where the bar has no room for it."""
    if is_set_up():
        with st.container(key="account_in_menu"):
            st.page_link(pages["Account"], label="Your Account" if signed_in() else "Sign In or Create a Free Account", icon=":material/person:")


# ---------------------------------------------------------------- signing in

def _buttons():
    st.html(f"""<style>
.st-key-ways {{max-width: 22rem; gap: .7rem;}}
.st-key-ways button {{min-height: 3rem;}}
.st-key-ways button p::before {{content: ""; display: inline-block; width: 1.15rem; height: 1.15rem; margin-right: .65rem; vertical-align: -.2rem;}}
.st-key-way_google button p::before {{background: url("data:image/svg+xml,{_GOOGLE}") center / contain no-repeat;}}
.st-key-way_apple button p::before {{background: currentColor; mask: url("data:image/svg+xml,{_APPLE}") center / contain no-repeat;}}
.st-key-way_email button p::before {{background: currentColor; mask: url("data:image/svg+xml,{_MAIL}") center / contain no-repeat;}}
.st-key-way_google button {{background: var(--c-accent); border-color: var(--c-accent); color: var(--c-surface);}} .st-key-way_google button p {{color: inherit;}}
[class*="st-key-block_in"] [data-testid="stPageLink"] a[href$="privacy"] {{padding-left: 0;}}
.st-key-ways button[data-used] {{position: relative;}} /* account.js marks the way that this browser used last */
.st-key-ways button[data-used]::after {{content: "Last used"; position: absolute; right: .7rem; font-size: var(--small); opacity: .75;}}
@media (max-width: 400px) {{.st-key-ways button[data-used]::after {{position: static;}}}}
</style>""")
    st.markdown(terms_view.agree_by("By pressing one of these buttons"))
    with st.container(key="ways"):
        for way in ways():
            if st.button(WAYS[way], key=f"way_{way}", width="stretch"):
                st.login(way)
    st.markdown("Google and email open **two separate accounts**, so use the same button every time.")
    st.caption("We get your name and email address, never your password." + ("" if browser_store.IN_ACCOUNTS else " Your portfolio and watchlist stay in this browser."))
    tool_data.link_to("Privacy", "What We Keep, and How to Delete It")


GIVES = {  # what a page is for, and what a visitor gets there with an account
    "Strategies": ("Fixed rules for picking stocks, explained in plain words.", ("The stocks that match each rule today", "Each rule, step by step")),  # only where they weren't tested, see members.whole_pages
    "Portfolio": ("Check the stocks you own for risks that are easy to miss.", ("How much depends on one company or sector", "Which of your stocks have warning signs", "Your portfolio on your phone and your computer")),
}

def draw_invitation(name, params):
    """What a visitor without an account sees in place of a page. params are the page's own, to come back to."""
    about, gives = GIVES[name]
    with blocks.block("invitation"):
        left, right = st.columns([1.15, 1], gap="large")
        with left:
            tool_data.page_title(f"Create a Free Account to Open {LABELS.get(name, name)}", about)
            st.markdown("\n".join(f"- {line}" for line in gives))
            st.markdown(f"**{FREE}**")
            _buttons()
        with right:
            st.html(
                '<h2 class="block-title">Open Without an Account</h2>'
                f'<p class="block-note">A Watchlist of up to {watchlist_view.FREE} stocks, all market information, and the main facts and any warnings for every stock.</p>'
            )
            for page in filter(country_choice.has, ("Watchlist", "Market", "Screener", "Top Investors", "How It Works")):
                tool_data.link_to(page, LABELS.get(page, page), ":material/arrow_forward:")
    browser_store.write(RETURN_TO, {"page": name, "params": params, "at": int(time.time())})
    browser_store.read(RETURN_TO)  # this is what sends it


def return_target(saved, names, now):
    """(page name, params) to go back to after signing in, or None. The browser held it, so nothing in it is trusted."""
    if not isinstance(saved, dict) or saved.get("page") not in names or not isinstance(saved.get("at"), int):
        return None
    if not 0 <= now - saved["at"] <= RETURN_WITHIN:
        return None
    params = saved.get("params") if isinstance(saved.get("params"), dict) else {}
    return saved["page"], {key: value for key, value in params.items() if isinstance(value, str) and len(value) < 500}


def go_back_after_sign_in(pages, page):
    """Signing in always ends on Home. Take the visitor on to the page that asked for the account."""
    if not signed_in():
        return
    saved = browser_store.read(RETURN_TO)
    if "going_back" not in st.session_state:
        if not browser_store.is_ready(RETURN_TO):
            return
        st.session_state["going_back"] = return_target(saved, pages, int(time.time())) if page is pages["Home"] else None
        if saved:
            browser_store.write(RETURN_TO, None)
    target = st.session_state["going_back"]
    # Another part of Home can answer at the same moment and restart it, which drops the change of page. So the target
    # is forgotten only once the visitor has left Home, and until then every run tries again.
    if target and page is pages["Home"]:
        st.switch_page(pages[target[0]], query_params=target[1])
    st.session_state["going_back"] = None


# ---------------------------------------------------------------- the Account page

def _delete_keys():
    keys = _settings("accounts")
    return keys.get("delete_client_id"), keys.get("delete_client_secret")


def _delete():
    address = _settings("auth")[ways()[0]]["server_metadata_url"]
    try:
        account_service.delete_account(address, *_delete_keys(), st.user.get("sub"))
    except (account_service.DeleteFailed, ValueError) as error:
        logging.getLogger(__name__).error("An account could not be deleted: %s", error)
        write = f"Write to {contact()} and we'll delete it for you." if contact() else "Please try again in a few minutes."
        st.error(f"Your account couldn't be deleted just now. {write}")
        return
    st.logout()


def _draw_delete():
    with blocks.block("delete", "Delete Your Account", f"This removes your name and email address from {BRAND} for good. It can't be undone."):
        if not all(_delete_keys()):
            st.markdown(f"Write to {contact()} from your email address, and we'll delete it." if contact() else "This isn't ready yet. Please come back soon.")
            return
        sure = st.checkbox("I want to delete my account", key="delete_sure")
        if st.button("Delete My Account", key="delete_account", disabled=not sure):
            _delete()


def _browser_words():
    return (
        "Your portfolio, watchlist, saved screens, searches and chart drawings are kept in this browser, not in an account. They stay "
        "here after you sign out, so remove them on a shared computer." if not browser_store.IN_ACCOUNTS else
        "Without an account, your portfolio, watchlist, saved screens, searches and chart drawings are kept only in this browser. Remove them on a shared computer."
    )


def _draw_browser_data():
    with blocks.block("browser", "What This Browser Keeps", _browser_words()):
        sure = st.checkbox("I want to remove all of it from this browser", key="browser_sure")
        if st.button("Remove It", key="browser_remove", disabled=not sure):
            browser_store.forget_all()
            for key in [key for key in st.session_state if str(key).startswith("portfolio_lots")]:  # one for each country
                del st.session_state[key]
            st.success("Removed. This browser no longer keeps anything you entered.")


def _draw_comparison():
    """What an account adds, for bullarrow.com, where some things need one. Only what is true of both the page and members.py belongs here."""
    tested = country_choice.current().tested_strategies
    rows = [
        ("Stocks on your Watchlist", watchlist_view.FREE, watchlist_view.MOST),
        ("Portfolios with a risk check", "", book.MOST_BOOKS),
        ("Your lists on every device", "", "Yes"),
        ("Results of each stock screen", f"First {scans_view.OPEN_ROWS}", "All"),
        ("What top investors bought and sold", "Part", "All"),
        ("Our own sales and profit estimates", "", "Yes") if tested else ("Strategies, step by step", "", "Yes"),
        ("Excel tables of a company's figures", "", f"{DOWNLOADS} a month"),
    ]
    cell = lambda value: f"<td>{value}</td>" if value else '<td class="none">No</td>'
    st.html(f"""<style>
.compare {{width: 100%; border-collapse: collapse; margin-top: .6rem; font-size: var(--text); line-height: 1.4;}}
.compare :is(th, td) {{padding: .6rem .5rem; border-top: 1px solid var(--c-line); text-align: center; font-weight: 400;}}
@media (max-width: 640px) {{.st-key-block_intro [data-testid="stHorizontalBlock"] {{gap: 1.2rem;}}}}
.compare thead :is(th, td) {{border-top: 0; font-size: var(--small); color: var(--c-muted); vertical-align: bottom;}} .compare thead th:last-child {{color: var(--c-ink); font-weight: 600;}}
.compare tbody th {{text-align: left; padding-left: 0;}} .compare td {{white-space: nowrap;}} .compare td:last-child {{font-weight: 600;}} .compare :is(th, td):last-child {{background: var(--c-panel);}} .compare .none {{color: var(--c-muted);}}
</style><h2 class="block-title">What a Free Account Adds</h2><table class="compare"><thead><tr><td></td><th scope="col">No Account</th><th scope="col">Free Account</th></tr></thead>
<tbody>{"".join(f'<tr><th scope="row">{label}</th>{cell(without)}{cell(inside)}</tr>' for label, without, inside in rows)}</tbody></table>""")


def draw_account():
    """On bullarrow.com only for who is signed out. What a member sees there is made by fast_site/account.js, which has their lists."""
    if not is_set_up():
        with blocks.block("intro"):
            tool_data.page_title("Accounts Aren't Open Yet", f"Everything on {BRAND} works without one.")
    elif not signed_in():
        with blocks.block("intro"):
            left, right = st.columns([1, 1.15], gap="large") if members.IN_FILES else (st.container(), None)
            with left:
                tool_data.page_title("Sign In or Create a Free Account", f"Your portfolios and a Watchlist of {watchlist_view.MOST} stocks, the same on every device. Free, no card needed.")
                _buttons()
            if right:
                with right:
                    _draw_comparison()
    else:
        name, email = str(st.user.get("name") or ""), str(st.user.get("email") or "")
        with blocks.block("intro"):
            tool_data.page_title("Your Account", "What we know about you, and how to remove it.")
            known = [("Name", name)] * (name not in ("", email)) + [("Email", email)] * bool(email)
            st.html("".join(f'<p class="block-note"><b>{label}</b><br>{html.escape(value)}</p>' for label, value in known))
            if st.button("Sign Out", key="sign_out"):
                st.logout()
            tool_data.link_to("Privacy", "What We Keep, and How to Delete It")
    _draw_browser_data()
    if signed_in():
        _draw_delete()
