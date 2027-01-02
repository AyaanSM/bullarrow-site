"""Risk Monitor, its part on companies, and that part's lines on a stock's page: for each warning a company gives the SEC, how many of 100 such
companies went bankrupt within two years. Only drawing happens here. warning_odds.py has the rules and docs/warning-odds.md the limits."""

import html

import pandas as pd
import streamlit as st

import blocks
import browser_store
import company_risk_view as risk_view
import company_worries_view
import countries
import market_risk_view as wide
import risk_dials as dials
import members
import research_view as research
import risk_tool_view
import search_box
import tool_data as data
import tool_look
import warning_odds as odds

NEWEST = 5  # companies shown before the rest
TITLE = "Risk Monitor"
LEAD = "What warns today in the market, the economy, companies and your own stocks, and what usually came next."
TITLES = {"debt": "Breaking Debt Terms Is the Worst Sign"}
SHORT = {  # what a warning is, below its name
    "debt": "It missed a payment, for example", "listing_price": "Share price or value too low", "listing_late": "It can lose its listing",
    "accounts": "Old figures were wrong", "auditor_left": "The outside checker resigned", "auditor_changed": "A new outside checker",
    "late": "Its accounts aren't ready", "layoffs": "Costly job cuts or closed sites", "writedown": "What it owns is worth less",
}
LATELY = 4  # companies beside what a warning means
NONE = "none"
SEARCH = "warning_search"
ANSWERS = None  # fast_site/build.py puts in what saves every answer in a file and gives its address. The Streamlit site has none of this


def in_100(rate):
    """9 in 100, or what stands for it below one."""
    return f"{rate * 100:.0f} in 100" if rate * 100 >= .95 else "Under 1 in 100"


def enough(row):
    """Whether a rate rests on enough bankrupt companies to be shown."""
    return row["bankruptCompanies"] >= odds.FEWEST_BANKRUPT


def load(group=odds.EVERY):
    """(rates by sign, highest first, those without a warning) of a group of companies, or (None, None) before the first count."""
    counted = data.load("warning_odds")
    if counted.empty:
        return None, None
    counted = counted[counted["group"].eq(group)].set_index("sign", drop=False)
    return counted.drop(NONE).sort_values("rate", ascending=False), counted.loc[NONE]


def day_of(filed):
    day = pd.Timestamp(filed)
    return f"{day:%b} {day.day}, {day.year}"


def draw_style(c):
    red = "#cf2b2b"
    st.html(f"""
<style>
.wn-years div:not(.now) i {{opacity: .55;}}
/* The box for one's own stock, with the answer below it. What the search finds lies over whatever comes after it */
.st-key-wn_search {{max-width: 34rem; --search-tall: 3rem; --search-size: 1rem; --search-back: {c["surface"]}; --search-edge: {c["edge"]}; --go-back: {c["accent"]}; --go-ink: {c["on_accent"]};}}
[data-testid="stLayoutWrapper"]:has(> .st-key-wn_search) {{position: relative; z-index: 20;}}
[data-testid="stElementContainer"]:has([data-answers]:empty) {{display: none;}}
.wa {{line-height: 1.5; padding-top: .2rem;}} .wa p {{margin: 0;}} .wa h3 {{margin: 0; padding: 0; font-size: var(--block-title); font-weight: 600; line-height: 1.35;}} .wa h3 a {{color: inherit; text-decoration: none;}}
.wa ul {{list-style: none; margin: .5rem 0 0 !important; padding: 0 !important;}} .wa li {{margin: 0 !important; padding: .7rem 0 !important; border-top: 1px solid {c["line"]};}}
.wa li div {{display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 1rem;}} .wa li b {{font-weight: 600;}} .wa li a {{color: {c["link"]}; text-decoration: underline;}} .wa li p {{margin-top: .15rem; max-width: 60em;}}
.wa .wa-calm {{color: {c["muted"]}; font-size: var(--small);}}
.wn-list details, .wn-line {{border-bottom: 1px solid {c["line"]};}}
.wn-list summary, .wn-line {{display: grid; grid-template-columns: minmax(0, 19rem) minmax(0, 1fr) 7.6rem 1rem; gap: .3rem 1rem; align-items: center; min-height: 3.1rem; padding: .5rem 0;}}
.wn-list summary {{cursor: pointer; list-style: none;}} .wn-list summary::-webkit-details-marker {{display: none;}}
.wn-list summary::after {{content: ""; justify-self: center; width: .5rem; height: .5rem; border: solid {c["muted"]}; border-width: 0 2px 2px 0; transform: rotate(45deg); margin-top: -.25rem;}}
.wn-list details[open] summary::after {{transform: rotate(225deg); margin-top: .2rem;}}
.wn-list summary:hover .wn-name {{text-decoration: underline; text-underline-offset: 3px;}}
.wn-name {{font-weight: 500;}} .wn-rate {{font-weight: 600; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums;}} details[open] .wn-name {{font-weight: 600;}}
.wn-bar {{display: block; height: 8px; border-radius: 4px; background: {c["panel"]}; overflow: hidden;}}
.wn-bar i {{display: block; height: 100%; border-radius: 4px; background: {red};}} 
.wn-more {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem 2.5rem; padding: .5rem 0 1.5rem; line-height: 1.5;}} .wn-more p {{margin: 0 0 .6rem;}}
.wn-more h3 {{font-size: var(--text); font-weight: 600; margin: 0 0 .3rem; padding: 0; line-height: 1.5;}}
.wn-line {{border-bottom: 0;}} .wn-name small {{display: block; font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.35;}}
.wn-say {{margin: 0; font-size: var(--block-title); line-height: 1.5; max-width: 34em; text-wrap: balance;}}
.wn-top {{display: grid; grid-template-columns: 21.6rem minmax(0, 1fr); gap: 3.5rem; align-items: start; padding: .4rem 0 1.1rem; border-bottom: 1px solid {c["line"]};}} .wn-top .wn-pair {{grid-template-columns: repeat(2, minmax(0, 9.5rem)); gap: 2.6rem;}}
.wn-few {{color: {c["muted"]}; font-weight: 400;}}
/* A hundred companies as dots, those that went bankrupt in red */
.wn-pair {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.2rem; margin: 0;}} .wn-pair figure {{margin: 0;}}
.wn-pair figcaption {{font-size: var(--small); line-height: 1.4; margin-top: .55rem; color: {c["muted"]};}} .wn-pair figcaption b {{display: block; font-size: var(--block-title); line-height: 1.3; font-weight: 600; color: {c["ink"]}; white-space: nowrap;}}
.wn-dots {{position: relative; display: block; aspect-ratio: 1; --dot: {c["line"]}; --one: 10% 10%;}}
.wn-dots, .wn-dots i {{background: radial-gradient(circle closest-side, var(--dot) 74%, transparent 80%) 0 0 / var(--one);}}
.wn-dots i {{position: absolute; left: 0; --dot: {red}; background-color: {c["surface"]};}}
.wn-years {{display: flex; gap: .8rem; height: 10rem;}} .wn-years div, .wn-years p {{flex: 1; margin: 0; display: flex; flex-direction: column; justify-content: flex-end; text-align: center; min-width: 0; color: {c["muted"]}; font-variant-numeric: tabular-nums;}} .wn-years b {{font-weight: 500;}} .wn-years em {{font-style: normal;}} .wn-years i {{display: block; background: {c["bars"]}; border-radius: 3px 3px 0 0; flex: 0 0 auto;}} .wn-years span {{font-size: var(--small); border-top: 1px solid {c["line"]}; padding-top: .25rem;}} .wn-years .now {{color: {c["ink"]};}} .wn-years .now b {{font-weight: 700;}} .wn-years .now i {{background: {c["mark"]};}}
@media (max-width: 640px) {{.wn-years {{gap: .3rem;}} .wn-years em {{display: none;}}}}
.wn-news {{display: grid; margin: 0 !important; padding: 0 !important; list-style: none !important;}}
.wn-news li {{display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .1rem 1rem; padding: .6rem 0 !important; margin: 0 !important; border-top: 1px solid {c["line"]}; line-height: 1.4;}}
.wn-news li:first-child {{border-top: 0;}}
.wn-news a {{color: {c["link"]}; text-decoration: none; font-weight: 600;}} .wn-news a:hover, .wn-news a.wn-read {{text-decoration: underline;}}
.wn-news a.wn-read {{font-weight: 400;}} .wn-day {{white-space: nowrap;}}
.wn-wide li {{grid-template-columns: 19rem minmax(0, 1fr) auto; align-items: baseline;}} .wn-news span {{color: {c["muted"]};}} .wn-news .wn-right {{text-align: right;}}
.wn-note a {{color: {c["link"]}; text-decoration: underline;}}
.wn-note {{color: {c["muted"]}; font-size: var(--small); line-height: 1.5; margin: .8rem 0 0;}}
.wn-rules li {{line-height: 1.55; margin-bottom: .35rem;}}
.wn-how summary {{cursor: pointer; font-size: var(--block-title); font-weight: 600; line-height: 1.4;}} .wn-how[open] summary {{margin-bottom: .6rem;}} .wn-how ul {{margin: 0; padding-left: 1.2rem;}}
@media (max-width: 900px) {{
  .wn-list summary, .wn-line {{grid-template-columns: minmax(0, 1fr) auto 1rem;}}
  .wn-top {{display: block;}} .wn-say {{margin-top: 1rem; font-size: var(--text);}}
  .wn-bar {{grid-row: 2; grid-column: 1 / -1; height: 6px;}} 
  .wn-more {{grid-template-columns: minmax(0, 1fr); gap: 1rem; padding-bottom: 1.1rem;}} .wn-pair {{max-width: 24rem;}}
  .wn-wide li {{align-items: start;}} .wn-wide li > :first-child a:has(.logo) {{display: grid; grid-template-columns: auto minmax(0, 1fr); width: fit-content;}}
  .wn-wide li {{grid-template-columns: minmax(0, 1fr) auto;}} .wn-wide li > :nth-child(2) {{grid-row: 2; grid-column: 1 / -1; padding-left: 1.84rem; color: {c["muted"]};}}
}}
</style>
""")


def read(url, text):
    return f'<a class="wn-read" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{text}</a>'


def together(rows):
    """The newest warnings with those that a company gave on one day in one line: [(ticker, day filed, [(warning, the filing's address)])]."""
    return [(ticker, filed, [(odds.SIGNS[row.sign].name, row.url) for row in given.itertuples()]) for (ticker, filed), given in rows.groupby(["ticker", "filed"], sort=False)]


def news_html(lines, companies):
    """Companies with their warnings, the newest first. The day leads to the filing."""
    return '<ul class="wn-news wn-wide">' + "".join(
        f'<li><div>{research.link(ticker, companies.get(ticker, ticker))}</div><div>{"<br>".join(html.escape(name) for name, _ in given)}</div><div class="wn-right wn-day">{"<br>".join(read(url, "Filing of " + day_of(filed).split(",")[0]) for url in dict.fromkeys(url for _, url in given))}</div></li>'
        for ticker, filed, given in lines) + "</ul>"


def recent_html(rows, companies):
    """Who gave one kind of warning lately. The day leads to the filing."""
    return '<ul class="wn-news">' + "".join(
        f'<li><div>{research.link(row.ticker, companies.get(row.ticker, row.ticker))}</div><div class="wn-right wn-day">{read(row.url, "Filing of " + day_of(row.filed).split(",")[0])}</div></li>' for row in rows.itertuples()) + "</ul>"


def dots_html(rate, about):
    """A hundred companies as dots, with those that went bankrupt in red."""
    red = max(round(rate * 100), 1)
    part = f" clip-path: inset(0 {(1 - rate * 100) * 100:.0f}% 0 0);" if rate * 100 < .95 else ""  # less than one dot
    rows, rest = divmod(red, 10)
    drawn = f'<i style="top: 0; width: 100%; height: {rows * 10}%; --one: 10% {100 / rows:.4f}%"></i>' if rows else ""
    drawn += f'<i style="top: {rows * 10}%; width: {rest * 10}%; height: 10%; --one: {100 / rest:.4f}% 100%;{part}"></i>' if rest else ""
    return f'<figure><span class="wn-dots" role="img" aria-label="{in_100(rate)} dots are red">{drawn}</span><figcaption><b>{in_100(rate)}</b>{about}</figcaption></figure>'


def sign_html(row, now, companies, large):
    sign = odds.SIGNS[row["sign"]]
    shown = enough(row)
    rate = in_100(row["rate"]) if shown else '<span class="wn-few">Too few</span>'
    told = f'{row["bankrupt"]:,} of {row["cases"]:,} cases from {int(row["firstYear"])} to {int(row["lastYear"])} ended in a bankruptcy within two years.'
    if shown:
        told += f' Chance alone could move that to anywhere from {row["low"] * 100:.0f} to {row["high"] * 100:.0f} in 100.'
    if shown and large is not None:
        told += f' At the largest companies, with $5 billion of assets or more, it was {large["bankrupt"]:,} of {large["cases"]:,}.'
    lately = now.head(LATELY)
    recent = recent_html(lately, companies) if len(now) else "<p>No company on this site did in the past four months.</p>"
    return (
        f'<details name="wn"><summary><span class="wn-name">{html.escape(sign.name)}<small>{html.escape(SHORT.get(row["sign"], ""))}</small></span><span class="wn-bar"><i style="width: {row["rate"] if shown else 0:.0%}"></i></span>'
        f'<span class="wn-rate">{rate}</span></summary><div class="wn-more"><div><h3>What It Means</h3><p>The company {html.escape(sign.about)}</p><p>{told}</p></div>'
        f'<div><h3>Who Gave It Lately</h3>{recent}</div></div></details>')


def draw_page(c, load, limit):
    """The four answers on top, and one of the four parts. load() gives the stocks and their daily closes, and limit is from when on two holdings are close to one bet."""
    part, found = wide.asked(), wide.counted()
    if risk_tool_view.SAVE and found:
        return risk_tool_view.draw(found, limit, c)
    if found is None and part in (wide.MARKET, wide.ECONOMY):
        part = wide.COMPANIES
    tool_look.draw_styles(c)
    wide.draw_style(c)
    tool_look.head(TITLE, found and wide.verdict(found) or LEAD)
    st.html(wide.tiles_html(found, part))
    if part == wide.MARKET:
        wide.draw_market(found, c)
        import markets_view  # here, as the finished page needs none of it

        markets_view.draw_health(data.load("breadth"), c, blocks.block("health"))
    elif part == wide.ECONOMY:
        wide.draw_economy(found, c)
    elif part == wide.YOURS:
        wide.draw_yours(c, load, limit)
    else:
        draw_companies(c)


def years_html():
    """How many of 100 companies were warned by their exchange or lenders in each year."""
    if not (warned := wide.warned_companies()):
        return ""
    year, _, table = warned
    exact = table.set_index("year")["warned"] / table.set_index("year")["companies"]
    zone = lambda one: dict(dials.ZONES)[wide.usual(exact[one], exact.mean())]  # noqa: E731
    share = (table["warned"] / table["companies"] * 100).round()
    return '<div class="wn-years">' + "".join(
        f'<div class="{"now" if one == year else ""}"><p><b>{value:.0f}</b><i class="rd-{zone(one)}" style="height: {value / share.max() * 82:.0f}%"></i></p><span><em>{one // 100}</em>{one % 100}</span></div>' for one, value in zip(table["year"], share)) + "</div>"


def years_title(table):
    """How the newest year compares with the one before and with the worst."""
    share = (table["warned"] / table["companies"] * 100).round()
    newest, before, top = share.iloc[-1], share.iloc[-2], table["year"][share.idxmax()]
    said = "Level With" if newest == before else "Fewer Than in" if newest < before else "More Than in"
    peak = f", Half the {top} Peak" if .4 <= newest / share.max() <= .6 else f", Below the {top} Peak" if newest < share.max() and top != table["year"].iloc[-2] else ""
    return f"Warnings: {said} {table['year'].iloc[-2]}{peak}"


def draw_companies(c):
    counted, quiet = load()
    if counted is None:
        data.missing("fetch_warning_odds.py")
        return
    draw_style(c)
    now, companies = data.load("warnings"), data.scan_table()["company"]
    known = counted[[enough(row) for _, row in counted.iterrows()]]
    large, _ = load(odds.LARGER)
    first, last = int(counted["firstYear"].min()), int(counted["lastYear"].max())
    draw_box(companies, c)
    if years := years_html():
        table = data.load("risk_companies")
        with blocks.block("by_year", years_title(table), "How many of 100 companies their exchange or lenders warned in each year. Green is a calm year and red a bad one. Bankruptcy followed these warnings most often."):
            st.html(years + '<p class="wn-note">Companies with at least $50 million of assets, counted from SEC filings, also those that have left the stock market since. Exchanges eased or tightened their price rules at times, which moves these numbers too.</p>')
    if len(now):
        lines = together(now)
        with blocks.block("newest", "Newest Warnings", "Companies on this site with at least $50 million of assets."):
            st.html(news_html(lines[:NEWEST], companies))
            if len(lines) > NEWEST:
                with st.expander(f"Show {min(len(lines), 100) - NEWEST} More"):
                    st.html(news_html(lines[NEWEST:100], companies))
    company_worries_view.draw_link("spread", c)
    with blocks.block("signs", TITLES.get(known.index[0], f"{odds.SIGNS[known.index[0]].name} Is the Worst Sign"), "How many companies went bankrupt within two years."):
        st.html(
            f'<div class="wn-top"><div class="wn-pair">{dots_html(known["rate"].iloc[0], "after breaking debt terms" if known.index[0] == "debt" else "after the worst warning")}{dots_html(quiet["rate"], "without any warning")}</div><p class="wn-say">Companies that {html.escape(odds.SIGNS[known.index[0]].then)} went bankrupt in {known["bankrupt"].iloc[0]:,} of {known["cases"].iloc[0]:,} cases. Most companies come through, even after the worst sign.</p></div>'
            '<div class="rm-fold"><div class="wn-list">' + "".join(
                sign_html(row, now[now["sign"].eq(sign)], companies, large.loc[sign] if sign in large.index else None) for sign, row in counted.iterrows())
            + f'</div>{wide.show_all(len(counted))}</div><p class="wn-note">Counted from the SEC\'s own records, {first} to {last}. A warning doesn\'t prove why a company failed, and it says nothing about the share price.</p>')
    if loaded := risk_view.load():
        stocks = data.load("stocks")
        many = len(risk_view.both(loaded, stocks))
        with blocks.block("both", f"{many} Companies Were Warned by Their Exchange or Lenders", f"In the past 12 months. About {loaded[0][3].rate * 100:.0f} in 100 such companies went bankrupt within two years. Highest market value first."):
            named = lambda ticker: research.link(ticker, companies.get(ticker, ticker))  # noqa: E731
            st.html(risk_view.styles(c) + risk_view.both_html(loaded, stocks, named, 0, NEWEST))
            with st.expander(f"Show {many - NEWEST} More"):
                st.html(risk_view.both_html(loaded, stocks, named, NEWEST, None))
    with blocks.block("rules"):
        st.html(
            f'<details class="wn-how"><summary>How It Was Counted</summary><ul class="wn-rules"><li><b>Who counts:</b> every company with at least $50 million of assets that reported to the SEC, {first} to {last}, also those that no longer exist. Companies that only hold cash to buy another one are left out.</li>'
            "<li><b>One case:</b> a company's first warning of a kind in a year. The same company can count again in another year.</li>"
            "<li><b>Bankrupt:</b> it reported its own bankruptcy or receivership to the SEC after the warning and within two years. A subsidiary's alone doesn't count.</li>"
            "<li><b>What is missing:</b> companies that failed without reporting it. Many companies in trouble are also bought cheaply or close down without a bankruptcy.</li>"
            "<li><b>Likely range:</b> how much the number moves when the companies are drawn again at random. Nine of ten such draws fall inside it.</li></ul>"
            '<p class="wn-note">It describes what happened to such companies, not what one of them will do. Not advice.</p></details>')


def after_own(ticker):
    """What a company's own warnings of the past four months were followed by elsewhere: (whether it is large, [(warning, day filed, sentence as HTML, the filing's address)])."""
    now = data.load("warnings")
    own = now[now["ticker"].eq(ticker)]
    if own.empty or load()[0] is None:
        return False, []
    is_large = bool(own["large"].iloc[0])
    counted, quiet = load(odds.LARGER if is_large else odds.SMALLER)
    size = "large " if is_large else ""
    lines = []
    for row in own.itertuples():
        sign, rate = odds.SIGNS[row.sign], counted.loc[row.sign] if row.sign in counted.index else None
        if rate is None:
            after = f"No other {size}company that {html.escape(sign.then)} could be counted."
        elif enough(rate) and rate["cases"] >= 100:
            after = f"Of 100 {size}companies that {html.escape(sign.then)}, about {rate['rate'] * 100:.0f} went bankrupt within two years. Without a warning it was {in_100(quiet['rate']).lower()}."
        else:  # so few cases that the plain count says more than a rate
            after = f"Of {rate['cases']:,} cases of {size}companies that {html.escape(sign.then)}, {rate['bankrupt']:,} went bankrupt within two years."
        lines.append((sign.name, day_of(row.filed), after, row.url))
    return is_large, lines


def answer_html(ticker, companies):
    """What the box answers for one stock."""
    name, (is_large, found) = research.link(ticker, companies.get(ticker, ticker)), after_own(ticker)
    short = html.escape(research.short_name(companies.get(ticker, ticker)))
    if found:
        now, (counted, quiet) = data.load("warnings"), load()
        lines = ""
        for row, (sign, day, after, url) in zip(now[now["ticker"].eq(ticker)].itertuples(), found):
            if not is_large:  # the numbers of the list below, so that one page never says two different ones
                rate = counted.loc[row.sign]
                after = f"{SHORT[row.sign]}. After this warning, <b>{in_100(rate['rate'])}</b> companies went bankrupt within two years." if enough(rate) else after
            lines += f'<li><div><b>{html.escape(sign)}</b><a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">Filing of {day.split(",")[0]}</a></div><p>{after}</p></li>'
        many = "1 Warning" if len(found) == 1 else f"{len(found)} Warnings"
        return f'<div class="wa"><h3>{name}: {many}</h3><p class="wa-calm">Given to the SEC in the past four months.</p><ul>{lines}</ul><p class="wa-calm">Without any warning, it was {in_100(quiet["rate"]).lower()}. This is what happened to other companies, not what {short} will do.{" Large means at least $5 billion of assets." if is_large else ""}</p></div>'
    checked = data.load("warning_checks")
    seen = checked[checked["ticker"].eq(ticker)]
    title, text = "No Warning", "None of the nine warnings below in its SEC filings of the past four months. No warning doesn't mean no risk."
    if seen.empty:
        title, text = "Not Checked", "We check companies that report to the SEC as US companies do, if their reports show at least $50 million of assets."
    elif (note := seen["note"].iloc[0]) == odds.BROKE:
        title, text = "One Filing to Read", f"{read(seen['url'].iloc[0], 'This filing')} is marked as being about a bankruptcy. That can be a mistake or about a company it owns, so we don't count it before we have read it."
    elif note == odds.CAME:
        text = "It told the SEC that a report would be late, and the report has come since. We found none of the other warnings below in the past four months."
    elif note == odds.UNREAD:
        title, text = "Not Checked", f"We couldn't read {read(seen['url'].iloc[0], 'one of its filings')}. We try again every trading evening."
    return f'<div class="wa"><h3>{name}: {title}</h3><p class="wa-calm">{text}</p></div>'


def _pick(labels):
    if found := search_box.picked(labels, SEARCH):
        st.session_state["warning_stock"] = found[1]


def draw_box(companies, c):
    """Type a stock, get its warnings."""
    stocks = data.load("stocks").sort_values("marketCap", ascending=False)
    labels = {("stock", ticker): f"{countries.short(ticker)}, {name}" for ticker, name in zip(stocks["ticker"], stocks["company"])}
    data.load("warning_checks")  # also before anyone asks, so that bullarrow.com sends it to the browser with the page's other tables
    with blocks.block("check", "Does Your Stock Have a Warning?"):
        with st.container(key="wn_search"):
            search_box.draw(labels, lambda: _pick(labels), key=SEARCH, place=browser_store.PREFIX + "warnings", hint="Type a ticker, like AAPL", button="Check", stays=True, first=list(labels)[:6])
        if picked := st.session_state.get("warning_stock"):
            if (loaded := risk_view.load()) and picked in loaded[2]:
                st.html(risk_view.styles(c) + risk_view.report_html(picked, research.link(picked, companies.get(picked, picked)), loaded, c))
            else:
                st.html(answer_html(picked, companies))
        elif ANSWERS:  # page.js puts the answer in here, without waiting for Python to start
            st.html(f'<div data-answers="{ANSWERS()}" role="status"></div>')


CLOSED = '<a href="/account" target="_self">Create your free account</a> to see how companies did after such a warning. No card needed.'


def draw_on_stock(ticker, c):
    """Those sentences on the stock's page. Nothing if it gave no warning."""
    is_large, found = after_own(ticker)
    if not found:
        return
    draw_style(c)
    lines = [
        f'<li><div><b>{html.escape(name)}</b></div><div class="wn-right"><a class="wn-read" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{day}</a></div>'
        f'<div style="grid-column: 1 / -1">{members.html_for(after, CLOSED)}</div></li>' for name, day, after, url in found]
    st.html(f'<ul class="wn-news">{"".join(lines)}</ul><p class="wn-note">{"Large means at least $5 billion of assets. " if is_large else ""}<a href="what-happens-next?part=companies" target="_self">Risk Monitor</a> shows how this was counted.</p>')
