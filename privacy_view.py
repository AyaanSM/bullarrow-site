"""The Privacy page: what is collected, where it goes and how to have it deleted.

Keep it true. A change to what the app stores, or to a company it relies on, belongs here in the same pull request,
with a new date. The parts about accounts appear once sign-in is set up.
"""

import streamlit as st

import account
import blocks
import browser_store
import my_stocks_view
import own_risks_view
import country_choice
import tool_data
from settings import BRAND

UPDATED = "January 2, 2027"
PAGES_SINCE = "January 4, 2027"  # when opened pages and the posts that bring people begin to count. The same day as COUNTS_SINCE in fast_site/desk.js
ADMINS_SINCE = "January 7, 2027"  # when the site's admins can open lists. The same day as LISTS_SINCE in fast_site/admin.js, and some days after this text is online
COPIES_SINCE = "January 4, 2027"  # when the nightly copies of accounts begin. The same day as COPIES_SINCE in fast_site/copies.js, and after this text is online
EMAILS_SINCE = ""  # the day when every member can turn on emails about their stocks, such as "January 12, 2027". Set it together with OPEN_TO in fast_site/alerts.js
HOST = "streamlit"  # who runs the website. fast_site/build.py sets another one for its pages, which are drawn in the visitor's own browser
HOSTS = {
    "streamlit": "- **Streamlit**, part of Snowflake, runs this website in the United States. Like any host it sees your IP address and browser type, and it counts visits.\n"
                 "- **Google Fonts** supplies the lettering, so Google sees your IP address when a page loads.\n",
    "cloudflare": "- **Cloudflare** runs this website from data centers around the world. Like any host it sees your IP address and browser type, and it counts visits.\n",
    "github": "- **GitHub**, part of Microsoft, runs this website. Like any host it sees your IP address and browser type.\n",
}


def draw_privacy():
    accounts, served = account.is_set_up(), HOST == "streamlit"
    emails = accounts and HOST == "cloudflare" and bool(EMAILS_SINCE)
    with blocks.block("intro"):
        tool_data.page_title("Privacy", f"What {BRAND} knows about you, where it is kept, and how to remove it. In effect since {EMAILS_SINCE if emails else UPDATED}.")
    with blocks.block("browser", "Kept in Your Browser" if browser_store.IN_ACCOUNTS else "Kept in Your Browser Only"):
        st.markdown(
            "Your portfolios with their past sales, the reasons why you bought a stock, your watchlists and the columns you chose for them, the strategies you follow, saved screens, recent searches, chart settings, the times of your last visits to Home, your Watchlist and each stock, with its price then and any view you saved on it, the times of your last visits to Company Fears and Industry Sales and the date of each of your stocks' reports then, and which warnings about your stocks you have been shown, are saved by your own browser. "
            + ("While you use a page, our server works with them to draw it, and forgets them when your visit ends." if served else "The pages that use them are drawn in your browser too, so "
               + ("drawing them sends us nothing." if browser_store.IN_ACCOUNTS else "they are never sent to us."))
            + (f" Without an account we keep no copy and can't look them up. {browser_store.CAN_VANISH} If you sign in, your portfolios, reasons and watchlists are also saved in your account, as described below. The rest stays in your browser."
               if browser_store.IN_ACCOUNTS else f" We keep no copy and can't look them up. {browser_store.CAN_VANISH}")
            + (" If you pick a country, a cookie remembers it for a year." if len(country_choice.available()) > 1 else "")
            + " If you choose light or dark, or accept the Disclaimer and Terms, your browser remembers that too."
            + "\n\nIf you add holdings from a screenshot, your own browser reads the picture, and the picture is never sent to us or anyone else."
            + (" Our server gets the words and numbers in it, with long numbers such as an account number left out, only to fill in your list." if served else "")
        )
        tool_data.link_to("Account", "Remove Them from This Browser")
    if HOST == "cloudflare":  # fast_site/visitors.js, which starts on the same day
        with blocks.block("counting", "How We Count Visits"):
            st.markdown(
                f"From December 29, 2026, we count how many people use {BRAND} and how many come back. No name or number tells you apart from anyone else.\n"
                "- **In your browser:** a cookie, kept for up to 13 months after your last visit, with the day of your first visit, the day and time of your last one, whether you came back "
                "within a week, and what you did that day: searched, used the Screener, added to a watchlist or portfolio, opened three pages or more, or were signed in. "
                f"From {PAGES_SINCE}, if you come by a link in one of our posts on a social network, also the name of that post and the time, for up to 7 days.\n"
                "- **With us:** only how many people did each of these on a day, and how many times each of our stories was opened, kept with Cloudflare. "
                f"From {PAGES_SINCE}, also how many times each page was opened on a day, stock pages included, and how many people came by each of our posts and then opened an account. "
                "To count that, we look once at when your account was opened. We keep only totals, never who opened a page or came by a post, so we don't keep which stocks you looked at, and we don't save any of it with your account.\n"
                "- **Where we don't count:** the European Union, the United Kingdom, Switzerland, Norway, Iceland and Liechtenstein."
            )
            tool_data.link_to("Account", "Remove the Cookie")
    if accounts:
        google, apple = "google" in account.ways(), "apple" in account.ways()
        others = " or ".join(["Google"] * google + ["Apple"] * apple)
        with blocks.block("accounts", "Kept If You Create an Account"):
            st.markdown(
                "- **What:** your name, email address and profile picture address, how you sign in, and the times and internet addresses (IP) you "
                "signed in from.\n"
                "- **Where:** with [Auth0](https://auth0.com), a sign-in company owned by Okta, on our behalf. If you choose a password, Auth0 stores it "
                "in scrambled form. We never see it.\n"
                + (f"- **{others}:** if you sign in that way, they tell Auth0 your name and email address, and they learn that you use {BRAND}.\n" if others else "")
                + ("- **Your portfolios and watchlists:** what you entered, such as tickers, numbers of shares, prices and dates of purchases and sales, the names you gave your "
                   "portfolios and watchlists, and the reasons why you bought a stock. They are kept with Cloudflare, which runs this website, in encrypted storage that is separate for each account. The lists already in a browser are added "
                   "when you sign in there. We never ask for a broker's password or an account number.\n" if browser_store.IN_ACCOUNTS else "")
                + ("- **Your downloads:** which tables of company figures you downloaded this month, only to count them. We keep this with your lists until your first download in a later month replaces it.\n" if browser_store.IN_ACCOUNTS else "")
                + ("- **Share Dilution Risk:** how many companies you opened there today, only the number and not which ones, so that nobody copies the whole list. It is replaced on the next day you open one.\n" if browser_store.IN_ACCOUNTS else "")
                + ("- **Risks on My Stocks:** the page sends us the tickers of your holdings, not how many you own, to get what we know of them. We don't keep the tickers, only how many you asked for today, so that nobody copies the whole list.\n" if own_risks_view.is_on() else "")
                + ("- **Changes on My Stocks:** the same goes for the stocks on your Portfolio and Watchlist when the page asks what changed at these companies. What you wait for on the Watchlist stays in your browser.\n" if my_stocks_view.is_on() else "")
                + "- **Why:** only to know that you have an account, "
                + ("to show you your own lists on every device, " if browser_store.IN_ACCOUNTS else "") + ("to email you about the stocks on them if you turn that on, " if emails else "") + "and to answer you if you write to us. "
                + ("We don't use your lists for anything else, except as the next point says, and we don't sell or share them.\n" if browser_store.IN_ACCOUNTS else "\n")
                + (f"- **Who can open it:** the few people who run {BRAND}. They can see your account details, sign you out, and block or delete an account. From {ADMINS_SINCE}, they can also open, correct or remove your "
                   "portfolios, reasons and watchlists. They do any of this only to help you, to repair a fault or to stop misuse. Each time, we write down who did it, when, what they did and a code for the account, and keep that for about a year, also after an account is deleted.\n" if browser_store.IN_ACCOUNTS else "")
                + (f"- **Backup copies:** from {COPIES_SINCE}, we copy your name, email address, when you joined, how you sign in, and your portfolios, reasons and watchlists once a night, so that a fault can't lose them for good. "
                   f"The copies are kept in private, encrypted storage with Cloudflare, each for 30 days. Only the few people who run {BRAND} can get to them, and they use them only to bring back what was lost.\n" if browser_store.IN_ACCOUNTS else "")
                + "- **How long:** until you delete it. "
                + (f"Deleting your account deletes your lists and both counts with it, and our copies too. Cloudflare can hold recovery copies for up to 30 days more. " if browser_store.IN_ACCOUNTS else "")
                + "A cookie keeps you signed in for up to 30 days, or until you sign out."
                + (" Another remembers for a year whether you used Google or email, only to mark that button the next time."
                   "\n- **If you join your Google and email accounts:** we remember that both open the same account. For 30 days we also keep the added account's old lists, so you can separate them again." if browser_store.IN_ACCOUNTS else "")
            )
            tool_data.link_to("Account", "See or Delete Your Account")
    if emails:  # fast_site/alerts.js
        with blocks.block("emails", "If You Turn On Emails"):
            st.markdown(
                "We keep your email address, that you turned emails on and when, which kind you chose, and when we last looked for news about your stocks. Before the market opens, our server compares the "
                "stocks in your account with the day's news, and writes to you only if there is some. The email names those companies, but not how many shares you have or what you paid. Cloudflare sends it for us. "
                "We don't track whether you open an email or press a link in it.\n\n"
                "You can stop in every email, below your Watchlist or on the Account page. Then we delete these records. Deleting your account deletes them too. If your address no longer takes our emails, we stop by ourselves."
            )
            tool_data.link_to("Account", "Turn Emails On or Off")
    with blocks.block("others", "Who Else Is Involved"):
        st.markdown(
            f"{HOSTS[HOST]}- We don't sell or rent personal information, and there are no ads. {BRAND} doesn't follow you to other websites, so a browser's "
            "\"do not track\" setting changes nothing here."
        )
    with blocks.block("rights", "Your Choices"):
        st.markdown(
            ("- You can see your details and delete your account on the Account page at any time, wherever you live.\n" if accounts else "")
            + ("- Accounts are for people aged 13 and over. If a younger child made one, tell us and we'll delete it.\n" if accounts else "")
            + "- If this page changes in a way that matters, the new version and its date appear here"
            + (" before it takes effect.\n" if accounts else ".\n")
            + (f"- Questions, corrections or requests: {account.contact()}" if account.contact() else "")
        )
