"""The first parts of a stock's page: the questions its figures raise, what is new and what comes next, and what today's
price asks for, where a visitor can try a view of their own.

Only drawing happens here. The math is in stock_case.py. visitor_tools/stock.js then keeps what is newer than the last visit,
moves the visitor's own bar, and saves their view in their browser, on both sites.
"""

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

import answers
import countries
import country_choice
import growth_price
import home_stories
import investor_list
import members
import moat_checks as moat
import smart_money_view
import stock_case as case
import stock_check
import stock_facts as facts
import stock_lines
import tool_data as data
import visitor_tools
import watchlist_view

HISTORY = Path(__file__).resolve().parent / "data" / "history_rates.json"
ANSWERS = HISTORY.with_name("answer_odds.json")
MOAT = HISTORY.with_name("moat_rates.json")
MOAT_TYPES = HISTORY.with_name("moat_types.json")
KEPT_WORD = HISTORY.with_name("kept_word.csv")
SALES_PARTS = HISTORY.with_name("sales_parts.csv")
NEWEST = 5  # events shown. The rest open below them
SLOWEST, FASTEST = -30, 60  # percent a year on the slider
LOWEST_PE, HIGHEST_PE = 5, 80
ALL_TRADES = 90  # days of insiders' trades
SOON = 45  # days until a payment that is worth a line
LEVELS = {  # what the price asks for, against what was done and what analysts expect
    "high": ("A High Bar", "More than {more}."),
    "between": ("A Fair Bar", "Near {near}."),
    "low": ("A Low Bar", "Less than {less}."),
    "margin": ("It Hangs on Profit", "Less growth than {less}, but only if it becomes as profitable as others."),
    "own": ("High for {name}", "No fast growth, but more than {more}."),
    "fast": ("It Has to Stay Fast", "Not beyond {near}, but few companies keep up such a pace for five years."),
    "depends": ("It Hangs on the P/E", ""),
    "": ("", ""),
}


def _of_the_disk(path, modified):
    return json.loads(path.read_text())


_read = st.cache_resource(show_spinner=False, max_entries=3)(_of_the_disk)


def history():
    """What measure_history.py counted, or None for India, where the reports on hand cover too few years."""
    if country_choice.current() is not countries.US or not HISTORY.exists():
        return None
    return _read(HISTORY, HISTORY.stat().st_mtime_ns)


def how_many(asks, row, thing):
    """(how many of 100 US companies grew at least that fast over five years for each whole percent, the first percent, which companies, what grew, what
    was counted), or None. As on the page Is This Growth Realistic?, so that both give one number. That page leaves banks and property out: for them the older count stays."""
    if history() is None:
        return None
    found = growth_price.on_stock_page(asks, row)
    if found:
        shares, start, who, grew, cases = found
        return shares, start, who, f"their {grew}", f"The count of 100 comes from {cases:,} cases in SEC reports since 2009, by the growth of the whole company. Companies that were bought or went bankrupt are in it and count as not having done it."
    old = case.how_many(history(), asks, facts.number(row, "totalRevenue"))
    return old and (old[0], history()["from"], "large US companies" if old[2] else "US companies", thing, f"The count of 100 comes from {old[1]:,} stretches of five years in SEC reports since {history()['since']}. Companies that failed or were bought are missing from it, so in truth fewer grew this fast.")


def counted():
    """What happened to US companies like a stock, see answer_odds.py, or None."""
    return _read(ANSWERS, ANSWERS.stat().st_mtime_ns) if ANSWERS.exists() else None


def answers_of(row, periods, today):
    """The ready answers for a stock, see answers.found() and, for India, answers.found_in_india()."""
    if country_choice.current() is countries.INDIA:
        return answers.found_in_india(row, periods, home_stories.short_name(row["company"]), today)
    return answers.found(row, periods, home_stories.short_name(row["company"]), counted(), today, _of_stock(SALES_PARTS, row.name), _of_stock(KEPT_WORD, row.name), *(_lines_of(name, row.name) for name in ("filings", "reports")))


def moat_of(ticker, periods, today):
    """The six moat checks for a US stock, see moat_checks.of_stock(). None for India, whose accounts on hand cover four years and not seven."""
    if country_choice.current() is not countries.US or not MOAT.exists():
        return None
    return moat.of_stock(ticker, periods, _read(MOAT, MOAT.stat().st_mtime_ns), today)


def moat_types_of(ticker):
    """What kinds of moat its yearly report points to, for the companies in moat_types.json, or None."""
    if country_choice.current() is not countries.US or not MOAT_TYPES.exists():
        return None
    return _read(MOAT_TYPES, MOAT_TYPES.stat().st_mtime_ns).get(ticker)


@st.cache_resource(show_spinner=False, max_entries=2)
def _by_stock(path, changed):
    return dict(list(pd.read_csv(path).groupby("ticker")))


def _of_stock(path, ticker):
    return _by_stock(path, path.stat().st_mtime_ns).get(ticker) if path.exists() else None


def _lines_of(name, ticker):
    listed = data.load(name)
    return listed[listed["ticker"].eq(ticker)] if len(listed) else None


def _write(text):
    return html.escape(str(text), quote=True)


def style(c):
    visitor_tools.draw_style(c)
    visitor_tools.draw_button_style(c)
    down = "#cf2b2b" if c["surface"] == "#ffffff" else "#f4736e"
    st.html(f"""<style>
    .st-key-company [class*="st-key-block_"]:has(.share-corner) .block-head {{padding-right: 84px;}}
    .cs [hidden] {{display: none !important;}}
    .cs :is(p, h3, ol, ul) {{margin: 0; padding: 0;}}
    .cs-asks {{display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px 32px; margin: 6px 0 2px !important; padding: 0 !important; list-style: none; counter-reset: ask;}}
    .cs-asks li {{counter-increment: ask; display: flex; flex-direction: column; margin: 0; padding: 14px 0 0; border-top: 3px solid {c["accent"]}; font-size: var(--text); line-height: 23px; color: {c["muted"]};}}
    .cs-asks h3 {{font-size: var(--block-title); font-weight: 600; line-height: 25px; margin: 0 0 6px; color: {c["ink"]};}}
    .cs-asks .look {{margin-top: 10px; color: {c["ink"]};}} .cs-asks .look b {{font-weight: 500; color: {c["muted"]};}}
    .cs a {{color: {c["link"]}; font-weight: 500; text-decoration: underline; text-decoration-color: {c["edge"]}; text-underline-offset: 3px;}} .cs a:hover {{text-decoration-color: currentColor;}}
    .cs-asks a {{margin-top: auto; padding-top: 8px; align-self: flex-start;}}

    .cs-two {{display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px 48px;}}
    .cs-two h2 {{font-size: var(--block-title); font-weight: 600; line-height: 26px; margin: 0 0 4px; padding: 0; color: {c["ink"]};}}
    .cs-two .since {{font-size: var(--text); line-height: 23px; color: {c["muted"]};}} .cs-two .since b {{font-weight: 600;}}
    .cs-lines {{margin: 6px 0 0 !important; padding: 0 !important; list-style: none;}}
    .cs-lines li {{display: grid; grid-template-columns: 7.2rem minmax(0, 1fr); gap: 0 14px; margin: 0; padding: 7px 0; border-top: 1px solid {c["rule"]}; font-size: var(--text); line-height: 22px; color: {c["ink"]};}}
    .cs-lines li:has(.long) {{grid-template-columns: minmax(0, 1fr);}}
    .cs-lines time {{color: {c["muted"]};}} .cs-lines small {{display: block; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
    .cs-lines li.fresh time::after {{content: "New"; margin-left: 8px; padding: 1px 7px; border-radius: 999px; font-size: var(--small); font-weight: 500; background: {c["accent"]}; color: {c["on_accent"]};}}
    .cs-more {{font: inherit; font-size: var(--text); font-weight: 500; color: {c["ink"]}; background: none; border: 0; padding: 6px 0; cursor: pointer; text-decoration: underline; text-underline-offset: 3px;}}
    .cs b.up {{color: {c["up"]};}} .cs b.down {{color: {down};}}

    .cs-sides {{display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px 28px; margin: 6px 0 0 !important; padding: 0 !important; list-style: none;}}
    .cs-sides li {{margin: 0; padding: 0 0 0 14px; border-left: 3px solid {c["faded"]}; font-size: var(--text); line-height: 22px; color: {c["muted"]};}}
    .cs-sides li.up {{border-color: {c["up"]};}} .cs-sides li.down {{border-color: {c["watch_mark"]};}}
    .cs-sides h3 {{font-size: var(--text); font-weight: 500; line-height: 20px; color: {c["muted"]};}}
    .cs-sides p, .cs-sides li.up p, .cs-sides li.down p {{color: {c["muted"]};}}
    .cs-sides b {{display: block; font-size: var(--block-title); font-weight: 600; line-height: 26px; color: {c["ink"]};}} .cs-sides li.up b {{color: {c["up"]};}} .cs-sides li.down b {{color: {c["watch"]};}}

    .cs-odds {{margin: 14px 0 0 !important; padding: 12px 0 0 !important; border-top: 1px solid {c["rule"]}; font-size: var(--text); line-height: 23px; color: {c["ink"]};}}
    .cs-odds b {{font-weight: 600;}}
    .cs-dots {{display: grid; grid-template-columns: repeat(50, 1fr); gap: 3px; margin: 8px 0 0; max-width: 560px;}}
    .cs-dots i {{aspect-ratio: 1; border-radius: 50%; background: {c["rule"]};}} .cs-dots i.on {{background: {c["mark"]};}}

    .cs-price {{display: grid; grid-template-columns: 1.35fr 1fr; gap: 20px 48px; align-items: start;}}
    .cs-lead {{font-size: var(--text); line-height: 24px; color: {c["ink"]};}} .cs-lead b {{font-weight: 600;}}
    .cs-level {{display: inline-block; margin: 0 10px 0 0; padding: 2px 12px; border-radius: 999px; font-size: var(--text); font-weight: 600; line-height: 24px; background: {c["tint"]}; color: {c["accent"]};}}
    .cs-level.high {{background: {c["watch_back"]}; color: {c["ink"]};}}
    .cs-verdict {{margin: 0 0 8px !important; font-size: var(--text); line-height: 28px; color: {c["muted"]};}}
    .cs-bars {{display: flex; align-items: flex-start; gap: 8px; margin: 16px 0 0; padding: 0;}}
    .cs-bars div {{flex: 1 1 0; min-width: 0; text-align: center; font-size: var(--small); line-height: 18px; color: {c["muted"]};}}
    .cs-bars b {{display: block; font-weight: 500; color: {c["ink"]}; font-variant-numeric: tabular-nums; white-space: nowrap;}}
    .cs-bars span {{display: block; height: 150px; position: relative; margin: 2px 0 4px; border-bottom: 1px solid {c["soft"]};}}
    .cs-bars i {{position: absolute; bottom: 0; left: 50%; width: min(44px, 78%); transform: translateX(-50%); height: max(2px, var(--size)); border-radius: 4px 4px 0 0; background: {c["faded"]};}}
    .cs-bars .forecast i {{background: repeating-linear-gradient(135deg, {c["faded"]} 0 3px, {c["surface"]} 3px 6px); box-shadow: inset 0 0 0 1px {c["soft"]};}}
    .cs-bars .now i {{background: {c["soft"]};}} .cs-bars .needed i {{background: {c["mark"]};}} .cs-bars .own i {{background: {c["surface"]}; box-shadow: inset 0 0 0 2px {c["ink"]}; transition: height .15s;}}
    .cs-bars :is(.needed, .own) {{color: {c["ink"]}; font-weight: 500;}}
    .cs-key {{display: flex; flex-wrap: wrap; gap: 2px 18px; margin: 10px 0 0 !important; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
    .cs-try {{border: 1px solid {c["line"]}; border-radius: 12px; padding: 14px 18px 16px;}}
    .cs-try h3 {{font-size: var(--block-title); font-weight: 600; line-height: 26px; color: {c["ink"]};}}
    .cs-try label {{display: block; margin: 12px 0 0; font-size: var(--text); line-height: 22px; color: {c["ink"]};}}
    .cs-try label b {{float: right; font-weight: 600; font-variant-numeric: tabular-nums;}}
    .cs-try input[type=range] {{display: block; width: 100%; height: 32px; margin: 0; accent-color: {c["accent"]}; cursor: pointer; touch-action: pan-y;}}
    .cs-picks {{display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 0;}}
    .cs-picks button {{font: inherit; font-size: var(--text); line-height: 20px; color: {c["ink"]}; background: none; border: 1px solid {c["edge"]}; border-radius: 999px; padding: 7px 14px; cursor: pointer;}}
    .cs-picks button[aria-pressed=true] {{border-color: {c["accent"]}; color: {c["accent"]}; background: {c["tint"]};}}
    .cs-out {{margin: 14px 0 0 !important; padding: 12px 0 0 !important; border-top: 1px solid {c["rule"]}; font-size: var(--text); line-height: 23px; color: {c["muted"]};}}
    .cs-out b {{display: block; font-size: var(--number); font-weight: 700; line-height: 34px; letter-spacing: -.02em; font-variant-numeric: tabular-nums; color: {c["ink"]};}}
    .cs-save {{font: inherit; font-weight: 500; cursor: pointer; margin-top: 12px; padding: 9px 18px; border: 0; border-radius: 12px; background: {c["accent"]}; color: {c["on_accent"]};}}
    .cs-kept {{margin: 0 0 4px !important; padding: 10px 14px !important; border-radius: 10px; background: {c["tint"]}; font-size: var(--text); line-height: 22px; color: {c["ink"]};}}
    .cs :is(button, a, input):focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
    .cs-small {{margin: 12px 0 0 !important; font-size: var(--small); line-height: 20px; color: {c["muted"]};}}
    @media (max-width: 1000px) {{ .cs-two, .cs-price {{grid-template-columns: minmax(0, 1fr);}} }}
    @media (max-width: 640px) {{
      /* One question fills the screen's width and the next one shows at its edge, so that three don't make the page longer */
      .cs-asks {{display: flex; gap: 14px; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; margin-right: -16px !important; padding-right: 16px !important;}}
      .cs-asks li {{flex: 0 0 88%; scroll-snap-align: start;}} .cs-asks li:only-child {{flex-basis: 100%;}}
      .cs-sides li {{display: grid; grid-template-columns: 1fr auto; gap: 0 10px;}} .cs-sides h3 {{line-height: 26px;}} .cs-sides p {{grid-column: 1 / -1;}} .cs-dots {{grid-template-columns: repeat(25, 1fr); max-width: 300px;}}
      .cs-bars {{gap: 3px;}} .cs-bars span {{height: 120px;}} .cs-bars .early {{display: none;}}
      .cs-lines li {{gap: 0 10px;}} .cs-lines li:not(:has(.long)) {{grid-template-columns: 6.6rem minmax(0, 1fr);}}
      .cs-try {{padding: 12px 14px 14px;}} .cs-picks button {{padding: 10px 14px;}} .cs-save {{padding: 12px 20px;}}
      .cs-lines li.fresh time::after {{margin-left: 6px;}}
    }}
    </style>""")


# ---------------------------------------------------------------- the questions


def first_sentence(text):
    """(the first sentence, the rest). A text without a clear end of its first sentence stays whole."""
    parts = re.fullmatch(r"(.{25,}?(?:[a-z0-9%]|\d[TBMK])\.) ([A-Z].*)", text)
    return parts.groups() if parts else (text, "")


def lead(found):
    """stock_lead.one_thing as the first thing on the page. It leads to the block that explains it."""
    if not found:
        return ""
    first, rest = (found.short, found.text) if found.short else first_sentence(found.text)
    said = f"<b>{_write(first)}</b>{f'<span>{_write(rest)}</span>' if rest else ''}"
    return f'<a class="co-lead{f" {found.tone}" if found.tone else ""}" href="#{found.block}" target="_self"><small>The One Thing to Know</small>{said}</a>'


def draw_answers(ticker, row, found, colors):
    share = visitor_tools.button(
        "share-corner", kind="check", label=f"{answers.NUMBERS[len(found)].title()} Answers About", title=home_stories.short_name(row["company"]), text=f"Worked out by BullArrow from its {'official filings' if country_choice.current().filings else 'published results'}.",
        page=visitor_tools.public(f"stock?stock={quote(ticker)}"), drawing={"type": "list", "rows": [(str(at), f"{one.question} {one.short}") for at, one in enumerate(found, 1)]},
    )
    def draw_all():
        st.html(share)  # on its own, as the place of this button moves everything that is drawn with it
        st.html(answers.page(found))

    st.html(answers.style(colors))
    free = answers.open_to_all(found)
    more = len(found) - len(free)
    if not more:
        draw_all()
        return
    members.part(
        "answers", f"The Proof Behind {'the Other Answer' if more == 1 else f'the Other {answers.NUMBERS[more].title()} Answers'}", "What we counted, and the figures year by year.",
        draw_all, lambda: st.html(answers.page(found, free)),
    )


def kinds_of(types):
    """The names of what could protect the company, or nothing."""
    return [moat.KINDS[one["kind"]][0] for one in types["types"]] if types else []


def draw_moat(found, types, colors):
    """Everybody sees each check and what it says. The figures of the seven years behind them need an account."""
    st.html(answers.style(colors) + moat.style(colors))
    members.part(
        "moat", "The Seven Years Behind Each Check.", "Its figures year by year, next to the middle company in its industry.",
        lambda: st.html(moat.page(found, types=types)), lambda: st.html(moat.page(found, proofs=False, types=types)), small=True,
    )


def draw_questions(ticker, row, found):
    name = home_stories.short_name(row["company"])
    items = "".join(
        f'<li><h3>{_write(one.title)}</h3><p>{_write(one.text)}</p><p class="look"><b>Look for:</b> {_write(one.look)}</p><a href="#{one.block}" target="_self">See the Figures</a></li>' for one in found
    )
    share = visitor_tools.button(
        "share-corner", kind="check", label=f"{len(found)} Questions About" if len(found) > 1 else "A Question About", title=name, text="What stands out in its figures, picked by fixed rules.",
        page=visitor_tools.public(f"stock?stock={quote(ticker)}"), drawing={"type": "list", "rows": [(str(at), one.title) for at, one in enumerate(found, 1)]},
    )
    st.html(share)
    st.html(f'<div class="cs"><ol class="cs-asks">{items}</ol></div>')


# ---------------------------------------------------------------- what is new, and what comes next


def dates_ahead(ticker, row, expected, today):
    """[(when, what, more)] of the dates ahead that say something about the stock."""
    out, country = [], country_choice.current()
    when, exact = pd.to_datetime(row.get("nextEarnings")), lambda value: countries.exact(value, country)
    if pd.notna(when) and when >= today:
        about, soon = str(row.get("nextEarningsIsEstimate")).lower() == "true", next(iter(facts.coming_quarters(expected, today)), None)
        more = []
        if soon is not None and pd.notna(soon.eps):
            ago = facts.number(expected, "soonEpsAgo")
            made = f", after {exact(ago)} a year before" if ago > 0 else f", after a loss of {exact(-ago)} a year before" if ago < 0 else ""
            more.append(f"Analysts expect a {'loss' if soon.eps < 0 else 'profit'} of {exact(abs(soon.eps))} a share{made}.")
        if soon is not None and soon.sales > 0:
            grown = f", {case.percent(abs(soon.sales_growth))} {'more' if soon.sales_growth > 0 else 'less'} than a year before" if pd.notna(soon.sales_growth) and abs(soon.sales_growth) < 10 else ""
            more.append(f"Sales of {countries.money(soon.sales, country)}{grown}.")
        out.append((when, f"{'About ' if about else ''}{when:%b} {when.day}", "Next Results", " ".join(more)))
    paid = data.load("dividends") if country is countries.US else ()
    paid = paid[paid["ticker"].eq(ticker) & paid["date"].ge(f"{today:%Y-%m-%d}") & paid["date"].le(f"{today + pd.Timedelta(days=SOON):%Y-%m-%d}")] if len(paid) else ()
    if len(paid):
        when = pd.Timestamp(paid.iloc[0]["date"])
        out.append((when, f"{when:%b} {when.day}", "Dividend Paid", f"{exact(paid.iloc[0]['yearly'])} a share over a whole year. Only for those who owned the stock some weeks before."))
    return [line[1:] for line in sorted(out)]


def news_of(ticker):
    return watchlist_view.news_of([ticker])


def draw_new(ticker, row, expected, today):
    """The past month's events, newest first. stock.js marks those since the visitor's last look at this stock."""
    news = news_of(ticker)
    lines = "".join(f'<li data-day="{one.day:%Y-%m-%d}"{" hidden" if at >= NEWEST else ""}><time>{one.day:%b} {one.day.day}</time><span>{_write(one.text)}</span></li>' for at, one in enumerate(news.itertuples()))
    more = f'<button type="button" class="cs-more">Show {len(news) - NEWEST} More</button>' if len(news) > NEWEST else ""
    quiet = '<li><span class="long">No warnings, new reports, insider trades or large moves in the past month.</span></li>' if country_choice.current().filings else '<li><span class="long">No new warnings or large moves in the past month.</span></li>'
    ahead = "".join(f"<li><time>{when}</time><span>{what}{f'<small>{_write(more_)}</small>' if more_ else ''}</span></li>" for when, what, more_ in dates_ahead(ticker, row, expected, today))
    st.html(
        f'<div class="cs cs-two" data-seen="{_write(ticker)}"><section><h2>What\'s New</h2><p class="since">The past month. Next time, you see what changed since today.</p><ul class="cs-lines">{lines or quiet}</ul>{more}</section>'
        f'<section><h2>What to Watch Next</h2><p class="since">The dates that can change the picture.</p><ul class="cs-lines">{ahead or "<li><span class=long>No date is known yet.</span></li>"}</ul></section></div>'
    )


# ---------------------------------------------------------------- who buys and who sells


@st.cache_resource(show_spinner=False, max_entries=len(countries.COUNTRIES))
def _facts(modified, code):
    """What insiders, analysts and top investors did lately, looked up by ticker once instead of searched for each stock."""
    country = countries.named(code)
    trades, forecasts = data.load("trades"), data.load("forecast_changes")
    if len(trades):
        trades = trades[pd.to_datetime(trades["date"]) > pd.to_datetime(trades["date"]).max() - pd.Timedelta(days=ALL_TRADES)]
    moves = smart_money_view.load()[1] if country is countries.US else smart_money_view.load_indian()
    moves = moves[moves["quarter"].eq(moves["quarter"].max()) & moves["ticker"].notna()]
    by_ticker = lambda table: {ticker: part for ticker, part in table.groupby("ticker", sort=False)} if len(table) else {}
    return {"trades": by_ticker(trades), "forecasts": {row["ticker"]: row for row in forecasts.to_dict("records")}, "moves": by_ticker(moves)}


def _lately():
    return _facts(tuple(data.modified(name) for name in ("stocks", "trades", "forecast_changes")), country_choice.current().code)


def sides_of(ticker, row):
    """What each group did, see stock_case.sides."""
    country, saved = country_choice.current(), _lately()
    owners, moves = data.load("owners"), saved["moves"].get(ticker, pd.DataFrame(columns=["sharesBefore", "shares"]))
    trades = saved["trades"].get(ticker, pd.DataFrame(columns=["kind", "insider", "value"])) if country.filings else None
    found = case.sides(
        row, trades, moves if country is countries.US else (), investor_list.of_country(country.code), investor_list.FAMOUS, owners[owners["ticker"].eq(ticker)], saved["forecasts"].get(ticker),
        lambda value: countries.money(value, country),
    )
    if country is not countries.US and len(moves):
        found.insert(0, case.Side("Top Investors", "Holding", 0, stock_check.stakes(moves, investor_list.of_country(country.code))))
    return [side for side in found if side.text]


def points_of(found):
    """(good, risky): what analysts and short sellers did, for the box at the top, so that it agrees with the block below. Insiders aren't among them,
    as their stocks did no better or worse than others (docs/insider-years.md)."""
    named = lambda text: re.sub(r"^(\d+ of \d+) ", r"\1 analysts ", text.replace("Together they ", "Analysts together ", 1))  # there the group isn't beside its text
    return tuple([named(side.text) if side.who == "Analysts" else side.text for side in found if side.way == way and side.who in ("Analysts", "Short Sellers")] for way in (1, -1))


def draw_sides(found):
    """The groups side by side, and in one sentence whether they agree."""
    country = country_choice.current()
    if not found:
        return False
    up, down = ([side.who for side in found if side.way == way] for way in (1, -1))
    join = lambda names: " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
    if up and down:
        lead = f"They disagree: {join(up)} on one side, {join(down)} on the other."
    elif up or down:
        lead = f"{join(up or down)} {'lean toward' if up else 'lean against'} the stock, and nobody here leans the other way."
    else:
        lead = "Nobody here leans clearly to one side."
    items = "".join(f'<li class="{("down", "", "up")[side.way + 1]}"><h3>{side.who}</h3><b>{side.did}</b><p>{_write(side.text)}</p></li>' for side in found)
    delay = "These groups report with a delay: insiders within days, large investors up to 45 days after a quarter ends. Insiders also sell for reasons of their own, such as taxes." if country.filings else "India publishes less about who buys and sells than the USA does, so only these are known."
    with stock_lines.block("sides", "Who Is Buying, Who Is Selling", html.escape(lead), line=lead, short=stock_lines.sides(found)):
        st.html(f'<div class="cs"><ul class="cs-sides">{items}</ul><p class="cs-small">{delay}</p></div>')
    return True


# ---------------------------------------------------------------- what the price asks for


def _scale(asks):
    """How the figures over the bars are written: (what to divide by, digits, the sign, the unit's name)."""
    country, most = country_choice.current(), max(abs(bar.value) for bar in asks.bars)
    sign = country.sign
    if asks.measure == "eps":
        return 1, 0 if most >= 1000 else 1 if most >= 100 else 2, sign, ""
    if country is countries.INDIA:
        return (1e12, 2, sign, "lakh crore") if most >= 1e12 else (1e7, 0, sign, "crore")
    size, unit = next((pair for pair in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")) if most >= pair[0]), (1, ""))
    return size, 2 if most / size < 10 else 1 if most / size < 100 else 0, sign, unit


def missing(row, periods):
    if case.disputed(row, periods) or facts.number(row, "trailingEps") > 0 and not case.is_landlord(row):
        return "The profit or sales quoted for this company differ too much from those in its own reports, or can't be read. One of them may count a sale or a write-down that the other leaves out. No sum is shown here, because it could mislead."
    if case.is_landlord(row):
        return "This is a landlord (REIT). It has to count wear on its buildings as a cost, which makes its profit look far smaller than the cash it earns, so these sums would mislead."
    return "It makes no profit and has hardly any sales yet, or its figures can't be read. Its price rests on what it might become, and no sum can check that today."


def draw_expects(ticker, row, asks, periods):
    if asks is None:
        st.html(f'<div class="cs"><p class="cs-lead">{missing(row, periods)}</p></div>')
        return
    country, name = country_choice.current(), home_stories.short_name(row["company"])
    exact = lambda value: countries.exact(value, country)
    eps = asks.measure == "eps"
    thing, now, then = "profit per share" if eps else "sales", asks.base if eps else next(bar.value for bar in asks.bars if bar.kind == "now"), asks.bars[-1].value
    show = exact if eps else lambda value: countries.money(value, country)
    begin = f"the {show(now)} that analysts expect this fiscal year" if eps and asks.adjusted else show(now)
    level, twice, known = case.label_of(asks), pd.notna(asks.kept), case.against(asks)
    title, meaning = (text.format(name=name, more=" and more than ".join(known), less=" and less than ".join(known), near=("or between " if len(known) > 1 and level != "fast" else "") + " and ".join(f"what {one}" for one in known)) for text in LEVELS[level])
    if level == "depends":
        meaning = f"A high bar if its P/E falls to {asks.final_pe:.0f}, but not if it keeps its usual {asks.usual:.0f}." if asks.level == "high" else f"A high bar only if its P/E goes back to its usual {asks.usual:.0f}."
    if asks.needed > 0.005:
        ask = f"{'' if eps else 'its '}{thing} {'has' if eps else 'have'} to go from {begin} to {show(then)} by {asks.year}. That is <b>{case.percent(asks.needed)} a year</b>"
    elif asks.needed > -0.005:
        ask = f"{thing if eps else 'its sales'} only {'has' if eps else 'have'} to <b>stay where {'it is' if eps else 'they are'}</b>, at {show(now)}"
    else:
        ask = f"{thing if eps else 'its sales'} could even <b>fall {case.percent(-asks.needed)} a year</b>, from {begin} to {show(then)} by {asks.year}"
    others = f"the middle of large {'Indian' if country is countries.INDIA else 'US'} companies"
    if twice:
        def pace(rate):
            return f"has to grow <b>{case.percent(rate)} a year</b>" if rate > 0.005 else "has to <b>stay where it is</b>" if rate > -0.005 else f"could even <b>fall {case.percent(-rate)} a year</b>"
        ask = f"{thing} {pace(asks.needed)} if the P/E is {asks.final_pe:.0f} in {asks.year}, {others}. At its own usual P/E of {asks.usual:.0f} it {pace(asks.kept)}"
    unless = "" if eps else f"That counts on it keeping {case.percent(asks.margin)} of its sales as profit. {case.unprofitable(asks)} "
    lead = f"To earn {asks.wanted:.0%} a year from today's price{' with dividends' if asks.dividend else ''}, {ask}. {unless}{_write(case.track(asks))}"
    size, digits, sign, unit = _scale(asks)
    top = max(bar.value for bar in asks.bars) * 1.0
    bars, early = "", sum(bar.kind == "past" for bar in asks.bars) - 3
    names = {"now": "Now", "needed": f"{asks.year}<br>Needed"}
    for at, bar in enumerate(asks.bars):
        text = f"{'−' if bar.value < 0 else ''}{abs(bar.value) / size:,.{digits}f}"
        bars += f'<div class="{bar.kind}{" early" if at < early else ""}"><b>{text}</b><span><i style="--size: {max(bar.value, 0) / top:.1%}" data-value="{bar.value / size:.6g}"></i></span>{names.get(bar.kind, bar.when.replace("FY ", ""))}</div>'
    bars += f'<div class="own"><b></b><span><i style="--size: 0%"></i></span>{asks.year}<br>You</div>'
    fastest = min(max(FASTEST, 10 * round(asks.needed * 10 + 1)), 150)
    highest = max(HIGHEST_PE, round(max(asks.final_pe * 2, asks.usual if twice else 0) / 10 + 0.5) * 10)
    first = [(f"Needed at a P/E of {pe:.0f}", rate, pe) for rate, pe in ((asks.needed, asks.final_pe), (asks.kept, asks.usual))] if twice else [("What the Price Needs", asks.needed, asks.final_pe)]
    picks = [(label, rate, *pe) for label, rate, *pe in (*first, ("Like the Past", asks.past), ("As Analysts Expect", asks.expected)) if pd.notna(rate) and SLOWEST <= rate * 100 <= fastest]
    odds, start, who, grew, cases = how_many(asks, row, thing) or (None, 0, "", "", "")
    about = {
        "ticker": ticker, "price": asks.price, "base": asks.base, "now": now / size, "dividend": asks.dividend, "wanted": asks.wanted, "year": asks.year, "years": case.YEARS, "digits": digits, "sign": sign,
        "odds": odds and [round(share, 2) for share in odds], "oddsFrom": start,
        "india": country is countries.INDIA, "growth": round(asks.needed * 100, 4), "pe": asks.final_pe,
    }
    what = f"{'Profit per share' if eps else 'Sales'}{f' in {sign}' if not unit else f' in {sign} {unit}'}"
    notes = [f"It assumes that the share sells for {asks.final_pe:.0f} times its profit in {asks.year}, the middle P/E of large {'Indian' if country is countries.INDIA else 'US'} companies today{f", or for {asks.usual:.0f}, its own middle P/E of the past years" if twice else ""}."]
    if not eps:
        notes.append(f"Sales are used, as if {name} kept {case.percent(asks.margin)} of them as profit. That is the middle of large, profitable companies in its sector.")
    if asks.adjusted and eps:
        notes.append("Its reported profit is far from what analysts count, usually because of large one-off costs or gains, so the sums start from the profit analysts expect for this fiscal year.")
    chance = ""
    if odds:
        many = case.share_at(odds, start, asks.needed)
        also = f" {case.percent(asks.kept)} a year was reached by {case.share_at(odds, start, asks.kept):.0f}." if twice and asks.kept > 0.005 else ""
        chance = f'<p class="cs-odds"><b data-out="odds">{many:.0f} of 100</b> {who} grew {grew} this fast over five years.{also}</p><div class="cs-dots" aria-hidden="true">{"".join(f"<i{' class=on' if at < round(many) else ''}></i>" for at in range(100))}</div>'
        notes.append(cases)
    notes.append("This is arithmetic, not a forecast.")
    slider = lambda key, label, low, high, start: f'<label>{label}<b data-out="{key}"></b><input type="range" data-in="{key}" min="{low}" max="{high}" step="{0.5 if key == "growth" else 1}" value="{start}" aria-label="{label}"></label>'
    chip = f'<p class="cs-verdict"><span class="cs-level {level}">{title}</span>{meaning}</p>' if title else ""
    rows = [("Price asks for", f"{asks.needed:+.1%} a year"), *([(f"At its usual P/E of {asks.usual:.0f}", f"{asks.kept:+.1%} a year")] if twice else []), *((label, f"{rate:+.1%} a year") for label, rate in (("Past years", asks.past), ("Analysts expect", asks.expected)) if pd.notna(rate))]
    st.html(visitor_tools.button(
        "share-corner", kind="move", label="What Today's Price Expects", title=f"{name}: {title}" if title else name, text=f"How fast {thing} would have to grow for a buyer to earn {asks.wanted:.0%} a year. Arithmetic, not a forecast.",
        page=visitor_tools.public(f"stock?stock={quote(ticker)}"), drawing={"type": "list", "rows": [(label, text.replace("-", "−")) for label, text in rows]},
    ))
    st.html(
        f'<div class="cs cs-price" data-view="{_write(json.dumps(about))}"><section>{chip}<p class="cs-lead">{lead}</p><div class="cs-bars" role="img" aria-label="{what} by year, with what is needed in {asks.year}">{bars}</div>'
        f'<p class="cs-key">{what}. Striped bars are forecasts by analysts.{f" Needed is at a P/E of {asks.final_pe:.0f}." if twice else ""}</p>{chance}</section>'
        f'<section class="cs-try"><h3>Try Your Own View</h3><p class="cs-kept" hidden></p>{slider("growth", f"{'Profit' if eps else 'Sales'} Growth a Year", SLOWEST, fastest, round(asks.needed * 200) / 2)}'
        f'<div class="cs-picks">{"".join(f"<button type=button data-pick={rate * 100:.4f}{f' data-pe={pe[0]:.0f}' if pe else ''}>{label}</button>" for label, rate, *pe in picks)}</div>{slider("pe", f"P/E in {asks.year}", LOWEST_PE, highest, f"{asks.final_pe:.0f}")}'
        f'<p class="cs-out" aria-live="polite"><b></b><span></span></p><button type="button" class="cs-save">Save My View</button></section></div><p class="cs-small co-small co-note">{_write(" ".join(notes))}</p>'
    )


def draw_script():
    visitor_tools.draw_stock_script()
