"""The one-page report on a stock or on a visitor's portfolio: the words and figures of the page it is opened from, on one sheet.

This file writes the sheet's HTML into a button. visitor_tools/report.js opens it, and turns the same HTML into a PDF or a picture on the
visitor's own device, so a portfolio never leaves it. visitor_tools/report.css has the look. A stock's report is in the money and the
words of its country, a portfolio's is for the USA only.

A report is passed on without the site around it, so it says what it is and where the figures are from. It holds no rating and names nothing
to buy or sell. A portfolio's shows shares of the money and none of the visitor's amounts, purchases or share counts.
"""

import html
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import case_view
import company_sheet
import countries
import country_choice
import forensic_checks as forensic
import forensic_view
import home_stories
import portfolio_engine as xray
import portfolio_health as health
import settings
import statement_tables as tables
import stock_case as case
import stock_check
import tool_data as data
import visitor_tools
import what_next_view
from statements import LATEST, YEAR

YEARS = 5
MOST_WARNINGS = 4  # of each kind on one sheet
MOST_HELD, MOST_SECTORS = 10, 9
MOST_FOUND, MOST_DATES = 6, 5
POINTS = 130  # of the price line
OLD_CLOSES = 240  # days of prices that count as a year
NOT_ADVICE = ("<b>Information, not investment advice.</b> Nothing here is a recommendation to buy, sell or hold. You can lose money when you invest, and data can be late or wrong. "
              f"{settings.BRAND} is not a registered investment adviser.")
NOT_ADVICE_IN_INDIA = NOT_ADVICE.replace("is not a registered investment adviser", "is not registered with SEBI as an investment adviser or research analyst")
# bullarrow.com/portfolio as a square code, so that the visitor's browser needs no library for it. tests/test_one_page_report.py checks it
PORTFOLIO_CODE = (
    "29 M0 0H7V1H0ZM8 0H9V1H8ZM10 0H11V1H10ZM12 0H14V1H12ZM15 0H21V1H15ZM22 0H29V1H22ZM0 1H1V2H0ZM6 1H7V2H6ZM9 1H11V2H9ZM12 1H15V2H12ZM22 1H23V2H22ZM28 1H2"
    "9V2H28ZM0 2H1V3H0ZM2 2H5V3H2ZM6 2H7V3H6ZM10 2H13V3H10ZM15 2H17V3H15ZM18 2H21V3H18ZM22 2H23V3H22ZM24 2H27V3H24ZM28 2H29V3H28ZM0 3H1V4H0ZM2 3H5V4H2ZM6 3"
    "H7V4H6ZM9 3H10V4H9ZM14 3H18V4H14ZM22 3H23V4H22ZM24 3H27V4H24ZM28 3H29V4H28ZM0 4H1V5H0ZM2 4H5V5H2ZM6 4H7V5H6ZM8 4H10V5H8ZM12 4H15V5H12ZM16 4H21V5H16ZM2"
    "2 4H23V5H22ZM24 4H27V5H24ZM28 4H29V5H28ZM0 5H1V6H0ZM6 5H7V6H6ZM8 5H9V6H8ZM12 5H13V6H12ZM14 5H15V6H14ZM16 5H18V6H16ZM20 5H21V6H20ZM22 5H23V6H22ZM28 5H2"
    "9V6H28ZM0 6H7V7H0ZM8 6H9V7H8ZM10 6H11V7H10ZM12 6H13V7H12ZM14 6H15V7H14ZM16 6H17V7H16ZM18 6H19V7H18ZM20 6H21V7H20ZM22 6H29V7H22ZM9 7H10V8H9ZM12 7H13V8H"
    "12ZM20 7H21V8H20ZM1 8H8V9H1ZM9 8H12V9H9ZM15 8H18V9H15ZM23 8H25V9H23ZM28 8H29V9H28ZM1 9H2V10H1ZM3 9H4V10H3ZM8 9H10V10H8ZM12 9H15V10H12ZM17 9H21V10H17ZM"
    "22 9H27V10H22ZM28 9H29V10H28ZM2 10H3V11H2ZM5 10H8V11H5ZM10 10H11V11H10ZM12 10H13V11H12ZM15 10H16V11H15ZM21 10H24V11H21ZM26 10H27V11H26ZM0 11H2V12H0ZM3"
    " 11H6V12H3ZM7 11H8V12H7ZM11 11H13V12H11ZM15 11H17V12H15ZM18 11H19V12H18ZM20 11H24V12H20ZM25 11H26V12H25ZM27 11H28V12H27ZM0 12H4V13H0ZM6 12H7V13H6ZM10 "
    "12H12V13H10ZM13 12H14V13H13ZM15 12H18V13H15ZM20 12H22V13H20ZM23 12H24V13H23ZM26 12H29V13H26ZM1 13H3V14H1ZM5 13H6V14H5ZM8 13H9V14H8ZM13 13H16V14H13ZM17"
    " 13H23V14H17ZM24 13H26V14H24ZM27 13H29V14H27ZM1 14H2V15H1ZM4 14H5V15H4ZM6 14H7V15H6ZM8 14H9V15H8ZM10 14H11V15H10ZM13 14H15V15H13ZM16 14H17V15H16ZM21 1"
    "4H22V15H21ZM23 14H24V15H23ZM27 14H28V15H27ZM0 15H1V16H0ZM3 15H6V16H3ZM7 15H10V16H7ZM11 15H12V16H11ZM15 15H17V16H15ZM18 15H20V16H18ZM21 15H22V16H21ZM24"
    " 15H26V16H24ZM28 15H29V16H28ZM3 16H5V17H3ZM6 16H9V17H6ZM10 16H11V17H10ZM12 16H13V17H12ZM14 16H16V17H14ZM17 16H18V17H17ZM20 16H21V17H20ZM25 16H27V17H25"
    "ZM0 17H1V18H0ZM3 17H4V18H3ZM5 17H6V18H5ZM7 17H8V18H7ZM9 17H10V18H9ZM11 17H13V18H11ZM15 17H16V18H15ZM18 17H23V18H18ZM24 17H25V18H24ZM27 17H29V18H27ZM0 "
    "18H1V19H0ZM2 18H3V19H2ZM5 18H7V19H5ZM8 18H9V19H8ZM10 18H11V19H10ZM12 18H13V19H12ZM14 18H16V19H14ZM18 18H19V19H18ZM22 18H27V19H22ZM0 19H1V20H0ZM2 19H4V"
    "20H2ZM5 19H6V20H5ZM9 19H10V20H9ZM11 19H12V20H11ZM13 19H16V20H13ZM19 19H20V20H19ZM22 19H24V20H22ZM25 19H26V20H25ZM28 19H29V20H28ZM0 20H1V21H0ZM3 20H4V2"
    "1H3ZM5 20H7V21H5ZM8 20H9V21H8ZM15 20H16V21H15ZM17 20H18V21H17ZM20 20H25V21H20ZM26 20H27V21H26ZM28 20H29V21H28ZM8 21H9V22H8ZM10 21H11V22H10ZM13 21H15V2"
    "2H13ZM16 21H18V22H16ZM20 21H21V22H20ZM24 21H26V22H24ZM28 21H29V22H28ZM0 22H7V23H0ZM8 22H9V23H8ZM10 22H11V23H10ZM12 22H14V23H12ZM15 22H16V23H15ZM18 22H"
    "21V23H18ZM22 22H23V23H22ZM24 22H25V23H24ZM0 23H1V24H0ZM6 23H7V24H6ZM8 23H9V24H8ZM10 23H15V24H10ZM19 23H21V24H19ZM24 23H26V24H24ZM28 23H29V24H28ZM0 24H"
    "1V25H0ZM2 24H5V25H2ZM6 24H7V25H6ZM8 24H9V25H8ZM11 24H12V25H11ZM13 24H14V25H13ZM15 24H16V25H15ZM17 24H18V25H17ZM20 24H27V25H20ZM28 24H29V25H28ZM0 25H1V"
    "26H0ZM2 25H5V26H2ZM6 25H7V26H6ZM8 25H9V26H8ZM11 25H14V26H11ZM15 25H16V26H15ZM18 25H22V26H18ZM23 25H24V26H23ZM25 25H27V26H25ZM0 26H1V27H0ZM2 26H5V27H2Z"
    "M6 26H7V27H6ZM8 26H9V27H8ZM11 26H28V27H11ZM0 27H1V28H0ZM6 27H7V28H6ZM8 27H9V28H8ZM10 27H15V28H10ZM16 27H17V28H16ZM18 27H21V28H18ZM22 27H23V28H22ZM24 2"
    "7H26V28H24ZM27 27H28V28H27ZM0 28H7V29H0ZM10 28H11V29H10ZM14 28H15V29H14ZM16 28H18V29H16ZM19 28H20V29H19ZM22 28H23V29H22ZM24 28H25V29H24ZM26 28H27V29H2"
    "6Z"
)

write = html.escape


def square_code(address):
    """A QR code as one path, a unit for each small square, with its width in front."""
    import segno  # only where stock pages are drawn

    rows = [bytes(row) for row in segno.make(address, error="m", micro=False).matrix]
    path = ""
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            end = x
            while end < len(row) and row[end]:
                end += 1
            if end > x:
                path += f"M{x} {y}H{end}V{y + 1}H{x}Z"
            x = end + 1
    return f"{len(rows)} {path}"


def _lasting(text):
    """How new a price is, without the part that is only true for a minute."""
    return re.sub(r", (?:just now|[^,.]* ago)(?=\.)", "", text)


def _day(day):
    return f"{day:%B} {day.day}, {day.year}"


def _sheet(kind, name, today, body, sources, scan, code, look=""):
    """look is the class of a sheet with a look of its own."""
    size, path = code.split(" ", 1)
    address = scan[1].removeprefix("https://")
    sheet = (
        f'<div class="rp-bar"><span class="rp-logo"></span><span>{kind} · {_day(today)}</span></div>{body}'
        f'<footer><p>{sources}<br>{NOT_ADVICE_IN_INDIA if country_choice.current() is countries.INDIA else NOT_ADVICE}</p><p class="rp-scan" data-link="{write(scan[1], quote=True)}"><b>{scan[0]}</b><br>{address.replace("/", "/<br>", 1)}</p>'
        f'<svg class="rp-code" viewBox="0 0 {size} {size}" role="img" aria-label="Code that opens {address}"><path d="{path}"/></svg></footer>'
    )
    return f'<div class="{look}">{sheet}</div>' if look else sheet


def _button(sheet, title, file, page="", width="stretch"):
    """page is the address of the report itself, where it has one. The sheet names no colors, as the fast site would swap them in the dark."""
    st.html(f'<button type="button" class="rp-open" data-report="{write(sheet, quote=True)}" data-title="{write(title, quote=True)}" data-file="{write(file, quote=True)}" data-page="{write(page, quote=True)}">One-Page Report</button>', width=width)


def draw_style(c):
    st.html(f"""<style>
.rp-open {{font: inherit; font-size: var(--bar-text); font-weight: 500; line-height: 1.4; min-height: 44px; padding: 10px 16px; width: 100%; white-space: nowrap; cursor: pointer; color: {c["ink"]}; background: {c["surface"]}; border: 1px solid {c["edge"]}; border-radius: 12px;}}
.rp-open:hover {{border-color: {c["accent"]}; color: {c["accent"]};}}
.rp-open:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}}
@media (max-width: 640px) {{.rp-open {{padding: 8px 12px;}}}}
</style>""")


def _rows(rows, longest=None):
    """Bars with a name before them and a figure after them. rows holds (name as HTML, size, figure, whether it stands out)."""
    longest = longest or max((size for _, size, *_ in rows), default=1) or 1
    return '<div class="rp-rows">' + "".join(f'<span>{name}</span><i{" class=on" if on else ""} style="width: {min(max(size / longest, .006), 1):.1%}"></i><b>{text}</b>' for name, size, text, on in rows) + "</div>"


def _part(title, inside, note="", kind=""):
    return f'<section{f" class={kind}" if kind else ""}><h2>{title}</h2>{f"<p class=rp-soft>{note}</p>" if note else ""}{inside}</section>'


def _beside(*parts):
    parts = [part for part in parts if part]
    return f'<div class="rp-two">{"".join(parts)}</div>' if len(parts) > 1 else "".join(parts)


# ---------------------------------------------------------------- a stock


def _line(closes, wide=330, tall=78):
    closes = closes.dropna().tail(260)
    if len(closes) < 20 or not closes.max() > closes.min():
        return ""
    picked = closes.iloc[sorted({round(at * (len(closes) - 1) / (POINTS - 1)) for at in range(POINTS)})]
    x = [4 + at * (wide - 12) / (len(picked) - 1) for at in range(len(picked))]
    y = [tall - 6 - (value - closes.min()) / (closes.max() - closes.min()) * (tall - 14) for value in picked]
    return (f'<svg class="rp-line" viewBox="0 0 {wide} {tall}" role="img" aria-label="Its price over the past year"><polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, y))}"/>'
            f'<circle cx="{x[-1]:.1f}" cy="{y[-1]:.1f}" r="4"/></svg>')


def _top(ticker, row, price, closes):
    country, ticker = countries.of(ticker), countries.short(ticker)
    about = " · ".join(write(str(part)) for part in (f"{'Nasdaq' if str(row.get('exchange')).startswith('Nasdaq') else row['exchange']}: {ticker}" if pd.notna(row.get("exchange")) else ticker, row["sector"]) if pd.notna(part))
    left, right = f"<h1>{write(row['company'])}</h1><p class=rp-soft>{about}</p>", ""
    if settings.REPORT_MARKET_DATA and price:
        change = row.get("return1y")
        moved = f"{'Up' if change > 0 else 'Down'} {case.percent(abs(change))} in a year. " if pd.notna(change) and round(change, 3) else ""
        left += f'<p class="rp-price">{countries.exact(price[0], country)}</p><p class="rp-soft">{moved}{write(_lasting(price[2]))}</p>'
        if line := _line(closes):
            low, high = min(row["yearLow"], price[0]), max(row["yearHigh"], price[0])
            span = f"Past year: lowest {countries.exact(low, country)}, highest {countries.exact(high, country)}" if len(closes.dropna()) > OLD_CLOSES and high > low else "Since its first day here"
            right = f"<div>{line}<p class=rp-soft>{span}</p></div>"
    return f'<div class="rp-top"><div>{left}</div>{right}</div>'


def _bars(title, periods, column):
    """Up to five years and the past twelve months of one figure, in the words of its size. Amounts are in millions."""
    years, last = tables.pick(periods, YEAR).tail(YEARS), tables.pick(periods, LATEST).tail(1)
    if len(last) and len(years) and str(last["periodEnd"].iloc[0]) == str(years["periodEnd"].iloc[-1]):
        last = last.iloc[:0]
    found = pd.concat([years.assign(name=pd.to_datetime(years["periodEnd"]).dt.year.astype(str)), last.assign(name="12 Months")])
    found = found[found[column].notna()]
    if len(found) < 2:
        return ""
    values, most = found[column].astype(float), found[column].abs().max()
    country = country_choice.current()
    size, unit = (countries.CRORE / 1e6, "Crores of rupees") if country is countries.INDIA else (1e3, "Billions of dollars") if most >= 1e3 else (1, "Millions of dollars")
    digits = 0 if most / size >= 100 else 1
    ends = pd.to_datetime(years["periodEnd"])
    month = f"years to {ends.iloc[-1]:%B}" if len(ends) else ""
    note = f"{unit}, {month}{' and past 12 months' if len(last) else ''}"
    bars = "".join(
        f'<div{" class=on" if at == len(found) - 1 else ""}><b>{"−" if value < 0 and round(abs(value) / size, digits) else ""}{countries.grouped(abs(value) / size, digits, country)}</b><i{" class=loss" if value < 0 else ""} style="height: {max(abs(value) / most, .015) * 48:.1f}px"></i><span>{name}</span></div>'
        for at, (name, value) in enumerate(zip(found["name"], values)))
    return _part(title, f'<div class="rp-bars">{bars}</div>', note)


def _warnings(ticker, row, history):
    """The six checks of its reports, each warning with what followed such warnings before."""
    summary, flags = forensic_view.stock_flags(ticker)
    ran = [name for name in str(summary["checksRun"]).split("; ") if name in stock_check.NAMES] if summary is not None and summary["status"] != "unavailable" else []
    filings = country_choice.current().filings
    if not ran:
        return _part("Warning Signs in Its Reports", "", f"Not checked: {'the SEC has' if filings else 'there are'} no recent numbers that these checks can use.")
    before, cards = case.past_warnings(row, history), ""
    for flag in list(flags.itertuples())[:MOST_WARNINGS]:
        harmless = forensic.CHECKS[flag.flag].innocent
        cards += f'<div class="rp-card"><h3>{write(flag.title)}</h3><p>{write(flag.detail + case.turned_out(before.get(flag.flag)))} Often harmless: {write(harmless[0].lower() + harmless[1:])}</p></div>'
    raised = set(flags["flag"])
    clear = ", ".join(stock_check.NAMES[name].lower() for name in ran if name not in raised)
    count = f"{len(ran)} Check{'s' if len(ran) > 1 else ''}"
    title = f"{len(raised)} of {count} of Its Reports Raise{'s' if len(raised) == 1 else ''} a Warning" if raised else f"None of {count} of Its Reports Raises a Warning"
    clear = f'<p class="rp-clear"><b>No warning from:</b> {clear}.</p>' if clear else ""
    return _part(title, (f'<div class="rp-cards">{cards}</div>' if cards else "") + clear, f"From its {'filings with the SEC' if filings else 'yearly reports'} through {_day(pd.Timestamp(summary['periodEnd']))}. A warning is a reason to look, not proof that something is wrong.")


def _what_next(tickers, names=None):
    """What usually followed the companies' own warnings to the SEC. names is for a portfolio, whose cards say which company it is."""
    cards, any_large = [], False
    for ticker in tickers:
        is_large, found = what_next_view.after_own(ticker)
        any_large |= is_large and bool(found)
        cards += [f'<div class="rp-card rp-next"><h3>{f"{write(ticker)}: " if names is not None else ""}{write(name)}</h3><p>It told the SEC on {day}. {after}</p></div>' for name, day, after, _ in found]
    if not cards:
        return ""
    more = f" {len(cards) - MOST_WARNINGS} more are on the site." if len(cards) > MOST_WARNINGS else ""
    note = f"What happened to other companies after the same warning, not what {'this one' if names is None else 'these'} will do. How it was counted: {visitor_tools.ADDRESS.removeprefix('https://')}/what-happens-next.{' Large means at least $5 billion of assets.' if any_large else ''}{more}"
    return _part("What Usually Happens Next", f'<div class="rp-cards">{"".join(cards[:MOST_WARNINGS])}</div>', note)


def _expects(asks, row, periods):
    if not settings.REPORT_MARKET_DATA:
        return ""
    if asks is None:
        return _part("What Today's Price Expects", f"<p>{write(case_view.missing(row, periods))}</p>")
    speeds = [("Needed", max(asks.needed, asks.kept if pd.notna(asks.kept) else asks.needed), case.needs(asks), True), ("Past Years", asks.past, None, False), ("Analysts Expect", asks.expected, None, False)]
    rows = [(name, max(rate, 0), text or f"{'−' if rate < -.0005 else ''}{case.percent(abs(rate))}", on) for name, rate, text, on in speeds if pd.notna(rate)]
    rows = [(name, size, text.removesuffix(" a year").replace("-", "−"), on) for name, size, text, on in rows]
    ends = f"{asks.final_pe:.0f} or {asks.usual:.0f}" if pd.notna(asks.kept) else f"{asks.final_pe:.0f}"
    kept = f", keeping {case.percent(asks.margin)} of sales as profit" if asks.measure != "eps" else ""
    return _part("What Today's Price Expects", _rows(rows) + f"<p class=rp-soft>Needed to earn {asks.wanted:.0%} a year for {case.YEARS} years, if the P/E ends at {ends}{kept}. Arithmetic, not a forecast.</p>",
                 f"Yearly growth in {'profit per share' if asks.measure == 'eps' else 'sales'}")


def _asks(found, row, today):
    lines = [f"<p>{write(one.title)}</p>" for one in found if settings.REPORT_MARKET_DATA or one.block == "flags"]
    when = pd.to_datetime(row.get("nextEarnings"))
    if pd.notna(when) and when >= today:
        about = "about " if str(row.get("nextEarningsIsEstimate")).lower() == "true" else ""
        lines.append(f"<p><b>Next results: {about}{when:%B} {when.day}.</b></p>")
    return _part("Questions to Ask", f'<div class="rp-asks">{"".join(lines)}</div>') if lines else ""


def _sides(sides):
    shown = [side for side in sides if settings.REPORT_MARKET_DATA or side.who not in ("Analysts", "Short Sellers")]
    items = "".join(f'<div class="{("down", "", "up")[side.way + 1]}"><span>{side.who}</span><b>{side.did}</b><p>{write(side.text)}</p></div>' for side in shown)
    return _part("Who Is Buying, Who Is Selling", f'<div class="rp-sides">{items}</div>') if shown else ""


def stock_sheet(ticker, row, periods, found, sides, asks, price, today, history, moat=None):
    page = visitor_tools.public(f"stock?stock={quote(ticker)}")
    if settings.REPORT_MARKET_DATA and country_choice.current() is countries.US and (whole := company_sheet.body(ticker, row, periods, sides, asks, price, today, moat)):
        return _sheet("One-Page Report", row["company"], today, *whole, ("Newest figures", page), square_code(page), "rp-co")
    closes = data.load("prices").get(ticker, pd.Series(dtype=float))
    body = _top(ticker, row, price, closes) + (_beside(_bars("Sales", periods, "revenue"), _bars("Net Profit", periods, "netIncome")) if len(periods) else "")
    body += _warnings(ticker, row, history) + (_what_next([ticker]) if country_choice.current().filings else "") + _beside(_expects(asks, row, periods), _asks(found, row, today)) + _sides(sides)
    if country_choice.current().filings:
        sources = "Statements, warnings, insiders and owners: SEC filings." + (" Prices, forecasts and short interest: Yahoo Finance." if settings.REPORT_MARKET_DATA else "")
    else:
        sources = "Statements, prices and forecasts: Yahoo Finance. Warnings: worked out from the statements. Top investors: news reports of their stakes."
    return _sheet("Stock Report", row["company"], today, body, sources, ("Newest figures", page), square_code(page))


def draw_stock_button(ticker, row, periods, found, sides, asks, price, today, history, moat=None):
    sheet = stock_sheet(ticker, row, periods, found, sides, asks, price, today, history, moat)
    _button(sheet, f"{home_stories.short_name(row['company'])}: One-Page Report", f"{settings.BRAND}-{countries.short(ticker)}-{today:%Y-%m-%d}", f"{visitor_tools.public(f'stock?stock={quote(ticker)}')}#report", "content")


# ---------------------------------------------------------------- a portfolio


def _fact(fact):
    if fact.dots:
        full, count = fact.dots
        drawing = f'<div class="rp-dots">{"<i class=on></i>" * full}{"<i></i>" * (count - full)}</div>'
    else:
        drawing = _rows([(write(name.replace("You", "Here")), share, f"{share:.0%}", stands_out) for name, share, stands_out in fact.bars])
    said = fact.text.replace("you have", "there is").replace("your money", "the money")
    return f"<div><h2>{write(fact.title.replace('your risk', 'the risk'))}</h2><p class=rp-soft>{write(said)}</p>{drawing}</div>"


def _finding(found, names):
    who = f"<b>{write(found.tickers[0])}</b> {write(health.short_name(names.get(found.tickers[0], '')))}" if len(found.tickers) == 1 else f"<b>{len(found.tickers)} Others</b>"
    text = found.text if len(found.tickers) == 1 else f"{', '.join(found.tickers[:12])}{f' and {len(found.tickers) - 12} more' if len(found.tickers) > 12 else ''}. {found.text}"
    return f'<li><span>{who}</span><em{"" if found.kind in ("clear", "unknown") else " class=on"}>{write(found.label)}</em><p>{write(text)}</p></li>'


def _dates(coming, names):
    """The next days with results, the companies of one day on one line."""
    results = coming[coming["text"].str.contains("results|Results")]
    lines = []
    for (day, about), some in results.assign(about=["expected results" if text.startswith("Expected") else "results" for text in results["text"]]).groupby(["day", "about"], sort=True):
        who = [health.short_name(names.get(ticker, ticker)) for ticker in some["ticker"]]
        shown = ", ".join(who[:3]) + (f" and {len(who) - 3} more" if len(who) > 3 else "")
        lines.append(f"<b>{pd.Timestamp(day):%b} {pd.Timestamp(day).day}</b><span>{write(shown)}, {about}</span>")
    return _part("Coming Up", f'<div class="rp-dates">{"".join(lines[:MOST_DATES])}</div>', "An expected day is a guess from past years.") if lines else ""


def portfolio_sheet(table, names, facts, found, notes, sectors, coming, paid, companies, example, today, prices_from):
    """table is from portfolio_book.positions, facts, found and notes from portfolio_view.health_of, sectors a share of the money for each."""
    share = (table["value"] / table["value"].sum()).sort_values(ascending=False)
    yearly = paid["income"].sum() / table["value"].sum() if len(paid) and settings.REPORT_MARKET_DATA else 0
    count = f"{len(share)} holding{'s' if len(share) > 1 else ''}"
    about = f"{count}. {write(_lasting(prices_from))}{f' Dividends are {yearly:.1%} a year.' if yearly >= .0005 else ''}"
    body = f'<div class="rp-top"><div><h1>{"Example Portfolio" if example else "My Portfolio"}</h1><p class="rp-soft">{about}</p></div><p class="rp-soft rp-right">Percentages only.<br>The owner\'s amounts are left out.</p></div>'
    if facts:
        body += f'<section class="rp-facts">{"".join(map(_fact, facts))}</section>'
        if notes:  # the shares of the money above leave these out, and those below don't
            body += f'<p class="rp-note">{write(" ".join(notes).replace("Your custom", "The owner\'s custom"))}</p>'
    held = [(f"<b>{write(countries.short(ticker))}</b> {write(health.short_name(str(names.get(ticker, ''))) if str(names.get(ticker, '')) != ticker else '')}", part, f"{part:.1%}", True) for ticker, part in share.head(MOST_HELD).items()]
    rest = share.iloc[MOST_HELD:]
    if len(rest):
        held.append((f"{len(rest)} Smaller One{'s' if len(rest) > 1 else ''}", rest.sum(), f"{rest.sum():.1%}", False))
    sectors = sectors[sectors >= .0005]  # less would stand there as 0.0%
    outside = sectors[[name for name in sectors.index if name in xray.OUTSIDE_SECTORS]]
    inside = sectors.drop(outside.index)
    lines = [(write(name), part, f"{part:.1%}", True) for name, part in inside.head(MOST_SECTORS).items()]
    if len(inside) > MOST_SECTORS:
        lines.append(("Other Sectors", inside.iloc[MOST_SECTORS:].sum(), f"{inside.iloc[MOST_SECTORS:].sum():.1%}", False))
    lines += [(write(name), part, f"{part:.1%}", False) for name, part in outside.items()]
    body += _beside(_part("Holdings", _rows(held), kind="rp-held"), _part("Sectors", _rows(lines), "Funds are split into the sectors they hold."))
    found = [one for one in found if settings.REPORT_MARKET_DATA or one.kind != "forecast"]
    if found:
        ends = [one for one in found if one.kind in ("clear", "unknown")]
        first = [one for one in found if one not in ends]
        more = len(first) - MOST_FOUND
        body += _part("Worth a Look", f'<ul class="rp-look">{"".join(_finding(one, names) for one in [*first[:MOST_FOUND], *ends])}</ul>', f"The most serious {MOST_FOUND} of {len(first)}." if more > 0 else "")
    body += _what_next(companies, names) + _dates(coming, names)
    page = visitor_tools.public("portfolio")
    sources = "Warnings: SEC filings." + (" Prices, forecasts and dates: Yahoo Finance and company reports. Risk: daily prices of the past year." if settings.REPORT_MARKET_DATA else "")
    return _sheet("Portfolio Report", "", today, body, sources, ("Check your own", page), PORTFOLIO_CODE)


def draw_portfolio_button(*args):
    """Takes the parts of portfolio_sheet."""
    sheet, (example, today) = portfolio_sheet(*args), args[9:11]
    _button(sheet, f"{'Example' if example else 'My'} Portfolio: One-Page Report", f"{settings.BRAND}-Portfolio-{today:%Y-%m-%d}")
