"""The How it works page: every formula, and its limits."""

import datetime
import html

import streamlit as st

import blocks
import browser_store
import countries
import country_choice
import indian_market_view
import option_activity_view
import our_mistakes
import own_estimates
import smart_money_view
import tool_data
import tool_look
from forensic_view import draw_flag_methodology
from portfolio_view import draw_portfolio_method
from scans_view import draw_scans_method
from settings import CORRELATION_LIMIT, CORRELATION_STOCKS
from today_view import draw_market_method


SHOWN_BLANK = {
    "trailingPE": "P/E", "forwardPE": "expected P/E", "freeCashflow": "free cash flow", "beta": "beta", "operatingMargins": "operating margin",
}


KEPT_HERE = "stay in your own browser. BullArrow never receives a copy to keep."
KEPT_IN_ACCOUNT = "stay in your own browser until you sign in. From then on they are also saved in your account, so that you see them on all your devices."


def check_text(check, american):
    """The section about accuracy, in Markdown."""
    source = "the company's own report to the SEC" if american else "the yearly and quarterly accounts"
    lines = [f"""
Before new figures go live, they are corrected and checked. If too many of them change at once, disagree with the reports or don't
fit each other, none are saved, and the last good ones stay on the site.

- **Free cash flow** is cash from operations less spending on equipment, from {source}. Banks and insurers have none.
- **The P/E on expected profit** uses what analysts expect for the next 12 months. When two forecasts for the same year are far apart,
  it is left blank.
- **Beta** compares five years of monthly returns with the fund for the stock's own market. It needs three years of prices.
- **A dividend yield** is left blank when the last payment on record is more than 14 months old.
- **A value that can't be true is left blank,** such as insiders who own more than the whole company. n/a means that we don't know,
  not that the figure is zero."""]
    if american:
        lines.append("""- **Sales, margins and profit per share** come from the company's own report as well, one-off gains and costs included. Many
  sites leave those out, so ours can differ. Yahoo Finance's figure is shown where a newer quarter isn't on file yet.
- **After a company sold or bought a large business,** the last 12 months can't be added up fairly, so the P/E and some other ratios
  are blank until its next annual report.""")
    lines.append(f"""
**What we can't check:** analyst forecasts, price targets, short selling and ownership by insiders have only one free source, Yahoo
Finance. So do prices. {"Small and foreign companies without readable SEC reports" if american else "Accounts of Indian companies, apart from the few that also report to the SEC,"}
are shown as Yahoo Finance has them. Always confirm a figure in the company's own report before you invest.
""")
    if check:
        blank = ", ".join(f"{label} {check['blank'][name]:,}{' (mostly companies with a loss)' if name == 'trailingPE' else ''}" for name, label in SHOWN_BLANK.items() if check["blank"].get(name))
        if blank:
            lines.append(f"**Left blank at the last check:** {blank}.")
    return "\n".join(lines)


def draw_style(c):
    tool_look.draw_styles(c)
    st.html(f"""<style>
    .how-facts {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem 1.6rem; margin: 0 !important; padding: 1.1rem 0 0 !important; border-top: 1px solid {c["line"]};}}
    .how-facts dt {{font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.4;}} .how-facts dd {{margin: 0 !important; font-size: var(--number); font-weight: 700; line-height: 1.3; font-variant-numeric: tabular-nums;}}
    .how-facts small {{display: block; font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.4;}}
    .how-steps {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem 1.6rem; list-style: none !important; margin: 0 !important; padding: 0 !important;}}
    .how-say {{margin: 0 0 .8rem; font-size: var(--text); line-height: 1.5; max-width: 46rem;}} .how-four {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .8rem 1.6rem; margin: 0 0 .7rem !important; padding: 0 !important; font-size: var(--table);}} .how-four dt {{font-weight: 600;}} .how-four dd {{margin: 0 !important; color: {c["muted"]}; line-height: 1.45;}}
    .how-steps li {{margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.5;}} .how-steps b {{display: block; font-weight: 600;}} .how-steps b span {{color: {c["accent"]}; margin-right: .45rem;}}
    /* A group of topics: its name on the left, its topics as rows without boxes on the right */
    [class*="st-key-how_group"] h2 {{margin: 0;}} [class*="st-key-how_group"] {{gap: .4rem;}} [class*="st-key-how_topics"] {{gap: 0;}}
    [class*="st-key-how_topics"] [data-testid="stExpander"] details {{border: 0 !important; border-radius: 0; border-top: 1px solid {c["line"]} !important; background: none;}} [class*="st-key-how_topics"] > :first-child details {{border-top: 0 !important;}} [class*="st-key-how_topics"] > :first-child summary {{padding-top: 0 !important; min-height: 2rem !important;}}
    [class*="st-key-how_topics"] summary::after {{margin-left: .9rem; font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.7; }} [class*="st-key-how_"]:has(> [data-testid="stExpander"]), [class*="st-key-how_"]:has(> * > [data-testid="stExpander"]) {{gap: 0;}}
    [class*="st-key-how_topics"] [data-testid="stExpander"] summary {{padding: .75rem 0; min-height: 2.75rem; align-items: flex-start;}} [class*="st-key-how_topics"] summary::before {{flex: none; margin-top: .28rem;}} [class*="st-key-how_topics"] [data-testid="stExpander"] details > :not(summary) {{padding-left: 0; padding-right: 0;}}
    [class*="st-key-how_topics"] [data-testid="stExpander"] :is(p, li) {{max-width: 46rem;}}
    @media (min-width: 900px) {{
      [class*="st-key-how_group"] {{display: grid !important; grid-template-columns: 15rem minmax(0, 1fr); gap: 0 2rem; align-items: start;}} [class*="st-key-how_group"] > * {{width: auto !important; min-width: 0;}}
      [class*="st-key-how_topics"] summary > :not(svg) {{flex: 0 0 19.5rem;}} [class*="st-key-how_topics"] summary::after {{margin-left: 0;}}
    }}
    [class*="st-key-how_topics"] summary {{align-content: center;}}
    .how-case {{margin: 0 0 1rem; padding: 0; font-size: var(--table);}} .how-case h3 {{margin: 0 0 .5rem; padding: 0; font-size: var(--text); font-weight: 600; line-height: 1.4;}} .how-case div {{display: grid; grid-template-columns: 11rem minmax(0, 24rem) 2.6rem; gap: .8rem; align-items: center; min-height: 1.75rem;}}
    .how-case i {{display: block; height: 8px; border-radius: 4px; background: linear-gradient({c["bars"]}, {c["bars"]}) 0 0 / var(--w) 100% no-repeat {c["panel"]};}} .how-case b {{font-weight: 500; text-align: right; font-variant-numeric: tabular-nums;}} .how-case .all {{font-weight: 600;}} .how-case .all i {{background-image: linear-gradient({c["mark"]}, {c["mark"]});}} .how-case .all b {{font-weight: 600;}}
    .how-wrong {{list-style: none !important; margin: 0 !important; padding: 0 !important; font-size: var(--text); line-height: 1.5;}} .how-wrong li {{margin: 0 !important; padding: 0 !important; border-top: 1px solid {c["line"]};}} .how-wrong li:first-child {{border-top: 0;}}
    .how-wrong summary {{display: flex; justify-content: space-between; align-items: baseline; gap: .2rem 1.4rem; padding: .7rem 0; min-height: 2.75rem; box-sizing: border-box; list-style: none; cursor: pointer;}} .how-wrong summary::-webkit-details-marker {{display: none;}}
    .how-wrong summary b {{flex: 1; font-weight: 600;}} .how-wrong summary::after {{content: ""; flex: none; width: 7px; height: 7px; margin: 0 4px 0 -.4rem; border: solid {c["soft"]}; border-width: 0 2px 2px 0; transform: translateY(-3px) rotate(45deg);}} .how-wrong [open] summary::after {{transform: rotate(-135deg);}} .how-wrong time {{flex: none; font-size: var(--small); color: {c["muted"]};}} .how-wrong summary:hover b {{color: {c["accent"]};}} .how-wrong summary:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
    .how-wrong p {{margin: 0 0 .4rem; max-width: 46rem;}} .how-wrong p:last-child {{margin-bottom: 1rem;}} .how-ask {{margin: .6rem 0 0; font-size: var(--text); color: {c["muted"]};}} .how-ask a {{color: {c["accent"]};}}
    .how-three {{grid-template-columns: repeat(3, minmax(0, 1fr));}}
    @media (max-width: 640px) {{.how-three {{grid-template-columns: minmax(0, 1fr) !important;}} [class*="st-key-how_topics"] summary {{flex-wrap: wrap; row-gap: 0 !important;}} [class*="st-key-how_group"] {{gap: .9rem;}} [class*="st-key-how_topics"] summary > p, [class*="st-key-how_topics"] summary > :not(svg) {{max-width: calc(100% - 2rem);}} [class*="st-key-how_topics"] summary::after {{flex: 0 0 100%; margin: 0; padding: 0 0 0 1.45rem; text-align: left; line-height: 1.4;}} .how-facts {{grid-template-columns: minmax(0, 1fr); gap: .7rem;}} .how-facts > div {{display: grid; grid-template-columns: 5.2rem minmax(0, 1fr); column-gap: .8rem; align-items: center;}} .how-facts dt {{grid-column: 2; grid-row: 1; font-size: var(--text); font-weight: 600; color: {c["ink"]};}} .how-facts dd {{display: contents;}} .how-facts small {{grid-column: 2;}} .how-four {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .how-steps {{grid-template-columns: minmax(0, 1fr); gap: .8rem;}}}}
    </style>""")


def topic(key, about):
    """Goes around an expander. about is one line on what it holds, which stands beside its name."""
    st.html(f'<style>.st-key-how_{key} summary::after {{content: "{about}";}}</style>')
    return st.container(key=f"how_{key}")


def group(key, title, note):
    """A block of topics. Use the answer in a with statement and draw one expander for each topic."""
    with blocks.block(key), st.container(key=f"how_group_{key}"):
        st.html(f'<h2 class="block-title">{html.escape(title)}</h2><p class="block-note">{html.escape(note)}</p>')
        return st.container(key=f"how_topics_{key}")


def _draw_first(american):
    """How a figure reaches a page, and what the last check found."""
    steps = [
        ("Collected", "Prices come from Yahoo Finance and accounts from the companies' reports to the SEC." if american else "Prices come from the National Stock Exchange and accounts from the companies, both through Yahoo Finance."),
        ("Checked", "Figures are worked out again and held against each other. If too many disagree, none go live."),
        ("Left Blank If in Doubt", "A value that can't be true isn't shown. n/a means we don't know, not zero."),
    ]
    with blocks.block("checked", "From the Report to Your Screen"):
        st.html('<ol class="how-steps">' + "".join(f"<li><b><span>{i}</span>{title}</b>{text}</li>" for i, (title, text) in enumerate(steps, 1)) + "</ol>")
        if check := tool_data.last_check():
            day = datetime.date.fromisoformat(check["day"])
            facts = [("Companies Checked", f"{check['companies']:,}", f"on {day:%B} {day.day}, {day.year}")]
            for name, (total, off) in check["compared"].items():
                facts.append((f"{'Profit per Share' if name != 'Sales' else name} Matched", f"{int((total - off) / total * 100)}%", f"of {total:,} large companies, within {10 if name == 'Sales' else 25}% of the official report"))
            if not check["compared"]:
                facts.append(("Prices Renewed", f"{check['corrected'].get('old prices', 0):,}", "with the last close"))
                facts.append(("Free Cash Flows", f"{check['corrected'].get('freeCashflow', 0):,}", "worked out from the accounts"))
            st.html('<dl class="how-facts">' + "".join(f"<div><dt>{name}</dt><dd>{number}<small>{note}</small></dd></div>" for name, number, note in facts) + "</dl>")


def _draw_mistakes(code):
    """What we got wrong, and what we did about it. The newest is open."""
    import account  # here, as it uses pages that use this file
    write_to = account.contact()
    ask = f'<p class="how-ask">Found another one? Write to us at <a href="mailto:{html.escape(write_to)}">{html.escape(write_to)}</a>.</p>' if write_to else ""
    with blocks.block("mistakes", "What We Got Wrong", "Mistakes we found in our own figures, when we corrected them, and what we do now."):
        lines = "".join(
            f'<li><details{" open" if not at else ""}><summary><b>{html.escape(one.title)}</b><time datetime="{one.day}">{_day(one.day)}</time></summary><p>{html.escape(one.wrong)}</p><p><b>Now:</b> {html.escape(one.now)}</p></details></li>'
            for at, one in enumerate(our_mistakes.of(code)))
        st.html(f'<ul class="how-wrong">{lines}</ul>{ask}')


def _day(day):
    day = datetime.date.fromisoformat(day)
    return f"{day:%b} {day.day}, {day.year}"


def _draw_estimates():
    """Our estimates against the analysts', the losses included."""
    record = own_estimates.AGAINST
    sides = [("Analysts Were Closer", record["analystsCloser"], ""), ("We Were Closer", record["oursCloser"], "us"), ("Equally Close", record["even"], "")]
    with blocks.block("estimates", "How Our Estimates Did", "Analysts have been closer more often than we have."):
        st.html('<div class="how-case">' + "".join(f'<div{f" class=all" if mine else ""}><span>{name}</span><i style="--w: {many}%"></i><b>{many}%</b></div>' for name, many, mine in sides) + "</div>"
                + f'<p class="how-say">That is the result of {record["results"]:,} quarterly profits of 2025 and 2026. Analysts typically missed by {record["analysts"]:.0%}, and we missed by {record["ours"]:.0%}. '
                f"Ours come only from official reports, by one fixed method.</p>"
                "<p class=\"how-say\">This was a test on the past. Since December 27, 2026, we also save every new estimate with its date, before the result is known. Most yearly results come from February 2027 on, and we will show here how those did, good or bad. "
                f'Economic reports and quarterly profits come sooner: <a href="markets?view=Calendar&part=How+Our+Estimates+Did" target="_self">see each estimate beside its result</a>.</p>')


LIMITS = [
    ("Data Can Be Late or Wrong", "Confirm a figure in the company's own report before you invest."),
    ("Failed Companies Are Missing", "Only today's companies are here, which makes the past look better than it was."),
    ("A High Score Isn't Advice", "It only says how a stock compares with the others on past figures."),
]


def _draw_limits():
    st.html('<dl class="how-four how-three">' + "".join(f"<div><dt>{name}</dt><dd>{about}</dd></div>" for name, about in LIMITS) + "</dl>")


def _draw_checks(american):
    with topic("check", "What we correct, compare and leave blank"), st.expander("Every Check in Detail"):
        st.markdown(check_text(tool_data.last_check(), american))


def _draw_scoring(core):
    with topic("formula", "How a strategy puts its stocks in order"), st.expander("The Score From 0 to 100"):
        st.markdown(
            f"""
Strategies use it to put stocks in order. It says how a stock compares with others on past figures, and isn't advice.
Each metric becomes a percentile rank against {core}, so 90 means better than
about 90% of them. Ranks keep one extreme number from dominating the result.

| Pillar | Metrics | Better Is |
|---|---|---|
| **Value** | Forward P/E, PEG, price/book, free cash flow yield | Low multiples, high yield |
| **Quality** | Return on equity, operating margin | High |
| **Growth** | Revenue growth, latest quarter vs. a year earlier | High |
| **Low Risk** | Beta (counts double), debt/equity | Low |

**Composite Score** = the weighted average of the four pillars, using the weights of the strategy, or your own, scaled to 100%.

- A negative P/E, PEG or price/book ranks as the worst value, not the cheapest.
- A missing metric scores a neutral 50.
- **Some strategies go by one figure instead**, such as cash yield or the six-month trend. Their score is the rank on that figure
  alone, and a stock without it is left out.
- **A trend** is how much the price rose, dividends included, leaving out the latest month because short moves tend to reverse.
- Scores always compare against all of these stocks, so moving a filter never changes a stock's score.
            """
        )
    with topic("rules", "What a stock must pass to be ranked"), st.expander("Rules That Remove a Stock"):
        st.markdown(
            """
A stock must pass every hard filter to be ranked. Missing data fails the filter, because it can't be
checked. The exception is Financials with no reported debt/equity or free cash flow, since customer
deposits make those figures meaningless for banks.
            """
        )
    with topic("twins", "Why ten alike are like one"), st.expander("Stocks That Move Together"):
        st.markdown(
            f"""
The Diversification view of Strategies compares one year of daily returns for the top {CORRELATION_STOCKS} stocks and
flags any pair above {CORRELATION_LIMIT}. Ten stocks that all move together behave like one large bet. The Moves With column applies
the same test to every stock shown in the shortlist.
            """
        )


def _draw_indian():
    """The page for India: the same scores and checks, but other stocks, sources and gaps."""
    _draw_first(False)
    _draw_record(countries.INDIA)
    with group("data", "What to Be Careful With", "Where the numbers fall short, and which stocks are here."):
        _draw_limits()
        _draw_checks(False)
        with topic("cover", "About 2,300 companies"), st.expander("Which Stocks Are Covered"):
            st.markdown(f"""
The list holds about {len(tool_data.load("stocks")):,} companies on the National Stock Exchange: the 500 of the Nifty 500 index, which make up about
nine tenths of the value of the Indian stock market, and the smaller ones whose shares really change hands, worth at least ₹5 lakh a day.

- **Prices are usually one to two minutes old** while the exchange is open, and can be up to 15 minutes late. They come from the National Stock Exchange through Yahoo Finance.
- **Small companies are riskier to read.** Few people trade them, so one order can move the price, and more of their figures are missing.
  The Index filter of the Screener keeps only the Nifty 500.
- **Sectors** are Yahoo Finance's, or the index's own where Yahoo has none.
- **Only today's companies are here**, so those that failed or were bought are missing. That is survivorship bias.
- **Amounts are in rupees.** A lakh is 100,000, a crore is 10 million, and a lakh crore is a trillion. A few companies report in
  US dollars, such as Infosys. Their figures are converted at the exchange rate of the day they were collected.
        """)
        with topic("differ", "What free sources lack in India"), st.expander("What Is Different from the USA"):
            st.markdown("""
- **Company Accounts** come from Yahoo Finance, not from the filings themselves, and go back about four years and six quarters.
  So growth over five or ten years is missing, and so are the screens that need it.
- **Cash Flows Come Once a Year** in India. So How Long Will the Cash Last on a stock's page is about the last financial year, and interest on loans is shown
  apart, because Indian companies don't take it off the cash from the business.
- **Share Counts** are worked out from the profit per share. Where that is under ₹1, or the count doesn't fit the company's value today, the question
  about your share is left out.
- **Some Answers Are Missing:** what happened to similar companies, whether a company kept its word and where its sales come from. They need official
  filings that we can only read in the USA.
- **There is no free source** for trades by insiders, the largest institutions or short selling, so those columns are left out.
- **The strategies haven't been tested on Indian stocks.** Their past results were measured in the USA and aren't shown here.
- **Size limits are scaled.** Where a screen asks for a company worth $10 billion in the USA, it asks for ₹50,000 crore here, which marks
  about the same place on the list. Limits on growth, debt and price ratios are the same in both countries.
- **The Market** is the Nifty 50, measured with the NIFTYBEES fund, dividends included.
- **Financial Years** mostly end in March, so 2026 means April 2025 to March 2026.
        """)
        with topic("limit", "What to know before you use a list"), st.expander("All Limits"):
            st.markdown("""
- **This is a starting list, not advice.** Read the company's annual report before acting on any result.
- **The data can be late or wrong.** Confirm key figures in the company's own reports or on the exchange's website.
- **Sectors aren't adjusted for.** Use the sector filter to compare like with like.
- **Heavy investment can fail the cash flow filter**, even at a profitable company. Turn the toggle off to include them.
- **Red flags are only a first look.** They catch six patterns in reported numbers and never affect the score.
        """)
    with group("score", "How Strategies Rank Stocks", "The score, its rules, and the warning signs that never change it."):
        _draw_scoring("every stock on the list")
        with topic("flags", "Six warning signs in the accounts"), st.expander("Red Flags in the Accounts"):
            draw_flag_methodology()
    with group("pages", "Page by Page", "How the figures on each page are worked out."):
        with topic("screens", "How stocks get on a list"):
            draw_scans_method()
        with topic("risk", "Whether your stocks rise and fall together"):
            draw_portfolio_method()
        with topic("market", "Where prices come from and what each table counts"), st.expander("How the Market Dashboard Is Measured"):
            st.markdown(indian_market_view.METHOD)
        with topic("owners", "Where the holdings come from"), st.expander("Top Investors and Option Strategies"):
            st.markdown(smart_money_view.INDIAN_METHOD)


def _draw_record(country):
    _draw_mistakes(country.code)
    if country is countries.US:
        _draw_estimates()


def draw_methodology(counts_visits, colors):
    draw_style(colors)
    tool_look.head("How It Works", "Where the numbers come from, how they are checked, and where they fall short.")
    if country_choice.current() is not countries.US:
        _draw_indian()
        return
    _draw_first(True)
    _draw_record(countries.US)
    with group("data", "What to Be Careful With", "Where the numbers fall short, and which stocks are here."):
        _draw_limits()
        _draw_checks(True)
        with topic("cover", "About 5,100 companies"), st.expander("Which Stocks Are Covered"):
            st.markdown(
                """
The list holds about 5,100 companies: nearly every one with shares on the NYSE, Nasdaq or NYSE American.
It has two parts.

- **The core** is every member of the S&P 500, S&P MidCap 400, Nasdaq-100 and Dow 30, topped up to about
  1,200 with the most-traded other US companies. Most traded means average daily volume over three
  months times share price.
- **The other 3,900 or so** are smaller companies, and about 1,400 foreign ones whose shares trade in New York,
  from tiny ones to giants such as Toyota and Shell.

What is different for the companies outside the core:

- **They don't set the scale.** Scores, strength and sector medians compare every stock with the core, so thousands of tiny
  companies don't change what a good score means.
- **They have more gaps.** Many have no analyst estimates, and most foreign ones don't file the reports that the
  yearly figures come from.
- **Their prices are slower**, about every 5 minutes while the market is open.
- **Many are riskier.** About a third lose money, and some trade so little that a small order moves the price.

About the list as a whole:

- **One share class per company**, the most traded one. Alphabet appears as GOOGL, not GOOG.
- **Left out** are funds, preferred shares, warrants, shell companies looking for a business to buy, and shares that
  don't trade on an exchange. They are recognized by name, so a few can slip through.
- **Stocks without usable Yahoo data are skipped**, so the number scanned can be slightly lower.
- **Sectors** are the official GICS ones for the S&P 500 and Yahoo's closest match for the rest.
- **Index lists are free community copies** and can lag an official change by a few days.
- **Only today's companies are here**, so companies that failed or were bought are
  missing. That is survivorship bias.
            """
            )
        with topic("limit", "What to know before you use a list"), st.expander("All Limits"):
            st.markdown(
                """
- **This is a starting list, not advice.** Read the 10-K before acting on any result.
- **Sectors aren't adjusted for.** Utilities carry more debt and software earns higher margins by
  nature. Use the sector filter to compare like with like.
- **REIT earnings look weak** because depreciation is deducted, so their P/E is less useful.
- **Heavy investment can fail the cash flow filter.** Utilities and companies building data centers
  can show negative free cash flow while still being profitable. Turn the toggle off to include them.
- **Data can be late or wrong,** although it is checked before it goes live. Confirm key figures in SEC filings.
- **The weights are judgment calls.** The Backtest page shows how each strategy would have done, which one beat
  the S&P 500, and why that is weak evidence.
- **Survivorship bias:** the list holds companies that are large today, so past failures are missing.
- **Correlation is backward-looking.** It covers one year, and stocks often move together more in a crash.
- **Heavy trading isn't quality.** Some of the most-traded stocks are speculative or unprofitable. The
  hard filters are what remove them.
- **Foreign reporters have gaps.** Price/book and free cash flow are left blank for companies
  that don't report in US dollars, such as ASML.
- **Red flags are only a first look.** They catch six patterns in reported numbers and never affect the score.
            """
            )
        if counts_visits:
            with topic("count", "Visits, without cookies"), st.expander("What This App Counts"):
                st.markdown(
                    "Visits, preset changes, exports and saved portfolios are counted with GoatCounter, without cookies. "
                    "Your tickers, holdings and filter settings are never sent."
                )
    with group("score", "How Strategies Rank Stocks", "The score, its rules, and the warning signs that never change it."):
        _draw_scoring("the core of about 1,200 stocks")
        with topic("flags", "Six warning signs in the accounts"), st.expander("Red Flags in the Filings"):
            draw_flag_methodology()
    with group("pages", "Page by Page", "How the figures on each page are worked out."):
        with topic("stock", "Every figure there, and its source"), st.expander("How to Read a Stock's Page"):
            st.markdown(
                f"""
Click a ticker or a company's name in a table, or use the search at the top of every page. The page has its own address, so you can share it.

- **About** is shortened from the company's article on Wikipedia, which volunteers write. Sentences with yearly figures or
  rankings are left out, because they go out of date. A company without a matching article gets a few plain facts instead.
- **Latest News** comes from the [GDELT Project](https://www.gdeltproject.org/), a public list of news articles that is
  renewed every 15 minutes. A headline is picked when a known news publisher names the company in it. Sites that sell stock research are left out. Some large publishers, such as
  Reuters and Bloomberg, aren't in that list, but BNN Bloomberg, Bloomberg's Canadian channel, is, and some newspapers print stories from both. When there is little news, the company's own announcements to the SEC fill the list.
- **Next 12 Months** mixes what analysts expect for this fiscal year and the next, by how much of this year is left. Forecasts
  come from Yahoo Finance, reach two years ahead and are often too hopeful. Analysts leave out one-off costs, so the
  two P/E columns aren't measured in quite the same way. EV / EBITDA has no free forecast.
- **Enterprise Value** isn't shown for banks and insurers, because debt and cash are what they trade in.
- **Its Usual**, in the Peer Comparison, is the middle value of the past five years, because one odd year would
  pull an average away. Within 10% (or one point for a percentage) counts as similar. Competitors are the six companies
  of the peer comparison, and a foreign one counts only where its figures are known. A low price often has a reason, and none of this has been
  tested for predicting returns.
- **Peer Comparison** picks the companies closest in size from the same industry. A company of another industry in the
  same sector stands in when it is more than 20 times closer in size, because a giant tells little about a tiny company and
  the other way around. Growth compares the latest quarter with the same quarter a year before. For foreign companies it
  comes from Yahoo Finance, where profit growth can be measured per share.
- **ROE** is a year's profit divided by the average of the owners' money at the start and the end of that year.
- **Analyst Estimates, Price Targets and Ratings** come from Yahoo Finance and are the analysts' views, not ours.
- **Shareholding Pattern** of a US company: institutions come from the reports that investors with $100 million or more send
  the SEC every quarter (Form 13F), divided by the company's number of shares at the time and adjusted for splits. A quarter is
  left out when the number of shares isn't known or the result is impossible. Vanguard's reporting companies are added up. Where
  the reports are more than 15 points away from Yahoo's figure, only Yahoo's figure is shown. The filter "Institutional
  ownership" uses Yahoo's figure, which is about three points higher for most companies. Insiders and funds come from Yahoo,
  which only gives the latest quarter. India's owners come in three groups, with the names that recent filings give for
  about half of the companies.
- **Insider Trades** in the USA are read from the insiders' own reports to the SEC (Forms 4 and 5). Only purchases and sales count,
  each person's orders of a day together at their average price. Shares that a fund and its owner both report are counted once
  where the reports match, and moves between a person's own accounts are left out. So is a trade whose report gives no price that
  we can read, or one that can't be true. For a few banks and new companies that we can't find at the SEC, they come from Yahoo Finance.
- **What Changed This Quarter** compares sales, profit and margin with the same quarter a year before, and debt with the
  balance sheet before it. A change after a loss, or above 1,000%, is shown as the amount before instead. On stocks with ready answers, **What Changed Since the Last Report?** takes its place
  and sets the growth of the newest quarter beside that of the quarter before it.
- **Historical Returns** show growth per year. Under "Compare With", they use the same days for the price and dividend rows, so the gap between them is what dividends
  added. The S&P 500 row is the SPY fund with its dividends. Returns of 3 years and longer are averages per year. Year by
  year goes from one December's last close to the next, with dividends, and leaves out the year a stock was first listed.
  The deepest fall is measured between month-ends, so a fall within a month can have been deeper.
- **Quarterly Results, Profit & Loss, Balance Sheet and Cash Flows** come from SEC filings, restated where the company
  restated them. Years after a merger or spin-off may not compare with the years before. A figure filed under an
  unusual label is left blank, not guessed. Annual reports leave out the fourth quarter, so it is the year less the
  first nine months.
- **EBITDA** is profit before interest, tax and depreciation. Companies report operating income after depreciation, so
  depreciation is added back and taken out of Expenses. Where it isn't reported on its own, the row is called Operating Profit. **Other Income** is what is left between the reported lines.
- **EPS** is the diluted profit per share that the company reports, adjusted for splits. Where it reports none, it is net profit
  divided by diluted shares.
- **TTM is blank** for a company that sold or bought a large business and restated last year's quarters. Adding up quarters with
  that business and quarters without it would give a wrong total.
- **Pros and Cons** follow fixed rules of thumb, such as 15% yearly growth or debt above twice equity. They haven't been
  tested for predicting returns.
- **PE Ratio and Other Multiples Over Time** use the results that were out by then, taken as 45 days after a period
  ends. Prices there leave dividends out.
- **Ratios by Year** use the balance sheet at year end, so they can differ from the current figures. TTM uses the last
  twelve months and the newest balance sheet. Growth is left blank from or to a loss, and days ratios count 365 days.
  Most safety ratios are left out for banks and insurers, because debt is part of their business.
- **Some companies have no statements:** recent listings, and foreign companies that don't file US-style accounts in dollars.
            """
            )
        with topic("screens", "How stocks get on a list"):
            draw_scans_method()
        with topic("risk", "Whether your stocks rise and fall together"):
            draw_portfolio_method()
        with topic("market", "Where prices come from and what each table counts"), st.expander("How the Market Dashboard Is Measured"):
            draw_market_method()
        with topic("charts", "Where prices and dividends come from"), st.expander("Charts, Returns, Funds and Watchlists"):
            st.markdown("""
- **Charts** use daily prices as far back as Yahoo Finance has them, adjusted for splits and dividends, and 60 days of 15-minute prices adjusted for
  splits only, both from Yahoo Finance and updated after each close. Today's daily bar follows the price during the day, with a delay.
  Indicators use their usual definitions, and averages by Wilder start from a simple average, so they can differ a little from
  the screens. They describe the past and have a weak record as forecasts. Comparisons start at the left edge of the chart.
- **What You Draw** on a chart stays in your own browser. The chart is built on KLineChart, copyright lihu, with parts of
  TradingView Lightweight Charts, copyright [TradingView](https://www.tradingview.com). Both are under the Apache License 2.0.
- **Your Index** buys on the first day and never trades. Weighing it by company size uses today's sizes, which favors past
  winners. The year-by-year table goes back to the starting weights every January.
- **Interest Rates** of the US government and of companies rated A or better come from the US Treasury. The rates, growth, inflation and
  unemployment of other countries come from the [OECD](https://data-explorer.oecd.org), and the size of their economies from the
  [World Bank](https://data.worldbank.org) (CC BY 4.0). Countries publish at different speeds and revise old figures. Free sources have no daily
  rates for other countries, so those are monthly averages.
- **Kinds of Stocks and Bonds** (factors) are measured with funds, so fees and each fund's own rules are part of the result.
- **New Listings** come from Yahoo Finance's calendar. A company counts as new when its first price ever is within a week of
  its calendar date. Returns start at the first day's close, because offer prices aren't in the data.
- **Funds** are about a hundred large ETFs and mutual funds picked by hand, so funds that closed are missing. Returns are after
  costs and before taxes and sales charges. Yahoo lists only the ten largest holdings of each fund.
- **Mutual Fund Payouts** can take days to reach the data. Until then, that fund's last days are left out, so that a payout
  doesn't look like a loss.
- **Your Watchlist and Your Holdings** {KEPT}
""".replace("{KEPT}", KEPT_IN_ACCOUNT if browser_store.IN_ACCOUNTS else KEPT_HERE))
        with topic("options", "Which option trades we list"), st.expander("Unusual Options"):
            st.markdown(option_activity_view.METHOD.replace("$", "\\$"))
        with topic("owners", "Reports to the SEC, and their delay"), st.expander("Top Investors and Option Strategies"):
            st.markdown(smart_money_view.METHOD)
