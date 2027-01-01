"""The parts of a fund's page that come from its own reports to the SEC: what it costs over 20 years, what it owns and how much of it is
the same as in other funds. The math is in fund_report.py, the file from fetch_fund_reports.py, and visitor_tools/funds.js answers the
presses in the browser with the same words and rules as here."""

import functools
import html
import json

import pandas as pd
import streamlit as st

import blocks
import country_choice
import fund_report as report
import research_view as research
import tool_data as data
import visitor_tools

FILE = data.DATA_DIR / "fund_reports.json"
SHORT = {"SPCX": "SpaceX", "TSM": "TSMC"}  # as everybody calls them
COUNTRIES = {
    "US": "the USA", "JP": "Japan", "GB": "Britain", "CN": "China", "HK": "Hong Kong", "TW": "Taiwan", "KR": "South Korea", "IN": "India", "CH": "Switzerland", "FR": "France", "DE": "Germany", "NL": "the Netherlands", "CA": "Canada",
    "AU": "Australia", "IE": "Ireland", "KY": "the Cayman Islands", "BM": "Bermuda", "SE": "Sweden", "DK": "Denmark", "IT": "Italy", "ES": "Spain", "BR": "Brazil", "MX": "Mexico", "ZA": "South Africa", "SA": "Saudi Arabia", "SG": "Singapore",
    "IL": "Israel", "FI": "Finland", "NO": "Norway", "BE": "Belgium", "ID": "Indonesia", "TH": "Thailand", "MY": "Malaysia", "AE": "the United Arab Emirates", "PL": "Poland", "GR": "Greece", "TR": "Turkey", "QA": "Qatar", "KW": "Kuwait",
    "PH": "the Philippines", "CL": "Chile", "PE": "Peru", "AR": "Argentina", "AT": "Austria", "PT": "Portugal", "NZ": "New Zealand", "LU": "Luxembourg", "JE": "Jersey", "GG": "Guernsey", "VN": "Vietnam", "KZ": "Kazakhstan", "HU": "Hungary",
    "UY": "Uruguay", "CO": "Colombia", "PR": "Puerto Rico", "MO": "Macau", "EG": "Egypt", "RU": "Russia", "VG": "the British Virgin Islands", "LR": "Liberia", "PA": "Panama", "RO": "Romania", "BS": "the Bahamas", "MA": "Morocco", "MU": "Mauritius", "MH": "the Marshall Islands", "CW": "Curaçao", "CY": "Cyprus", "CZ": "the Czech Republic",
}
SAME_COMPANY = {"GOOG": "GOOGL", "BRK-A": "BRK-B", "FOX": "FOXA", "NWS": "NWSA"}
USUAL = ("VOO", "QQQ", "SCHD", "VXUS")  # what a fund is held against until the visitor picks others
BESIDE = 3
HOME = .75  # of a fund's stocks in US companies, and its sectors say more than its countries
PURE, SOME = .9, .1  # in stocks: from here a fund has nothing else worth showing, and below this it is a fund of bonds
AMOUNT = 10_000
NUMBERS = {1: "this fund", 2: "these two", 3: "these three", 4: "these four"}
TYPICAL = "The Typical US Fund"
ON_PHONES, SHOWN = 5, 3  # rows of a list before its button on a phone, and companies that are new or gone


def modified():
    return FILE.stat().st_mtime_ns if FILE.exists() else 0


@st.cache_resource(show_spinner=False, max_entries=1)
def _read(path, modified):
    return json.loads(path.read_text(encoding="utf-8")) if modified else {}


def reports():
    """The whole file, or {} where there is none, as in India."""
    return _read(FILE, modified()) if country_choice.has("Funds") else {}


def more():
    """The facts of the funds that we know from their own reports alone, by ticker: name, kind, size in billions, what it does, returns."""
    return {ticker: one for ticker, one in reports().get("funds", {}).items() if "name" in one}


def of(ticker):
    """(the fund's costs, its report on what it owns), or None if it has no report."""
    found = reports()
    fund = found.get("funds", {}).get(ticker)
    return (fund, found["series"][fund["series"]]) if fund and fund["series"] in found["series"] else None


def with_fees(table):
    """The funds with the fee from their own prospectus in place of the provider's, where we have read it."""
    fees = pd.Series({ticker: one["fee"] for ticker, one in reports().get("funds", {}).items() if one.get("fee") is not None}, dtype=float)
    return table.assign(expenseRatio=fees.reindex(table.index).fillna(table["expenseRatio"]))


def day(text):
    return f"{pd.Timestamp(text):%b} {pd.Timestamp(text).day}, {pd.Timestamp(text).year}"


def money(value):
    return f"${value:,.0f}"


def share(one, other):
    """The share that two funds have in common, by ticker. One of them is a fund that others can be held against."""
    found = reports()
    first, second = (found["funds"][ticker]["series"] for ticker in (one, other))
    if first == second:
        return 1.0
    if second not in found["compared"]:
        first, second = second, first
    return found["series"][first]["same"][found["compared"].index(second)]


def comparable():
    """The popular funds that own mostly stocks. A visitor can hold every fund of stocks against them."""
    found = reports()
    return [ticker for ticker, one in found.get("funds", {}).items() if one["series"] in found["compared"]]


def of_stocks(ticker):
    found = reports()
    return "same" in found["series"].get(found["funds"][ticker]["series"], {})


def draw_style(c):
    st.html(f"""<style>
    [data-cost] .block-note, [data-overlap] .block-note, .st-key-block_facts .block-note {{text-wrap: pretty; max-width: none;}} .block-note b {{font-weight: 600; color: {c["ink"]};}} .fr-sum {{text-wrap: pretty;}}
    .fr-over.fr-cost li:not(.names) i {{background: {c["bars"]}; width: var(--w); min-width: 3px;}} .fr-over.fr-cost li.me i {{background: {c["mark"]};}}
    .fr-over li > span {{font-weight: 600;}} .fr-over small {{font-weight: 400;}} .fr-over.fr-cost li:not(.me) > b {{font-weight: 500;}} .fr-over.fr-cost .me > em {{font-weight: 600;}} .fund-parts.fr-moves li {{grid-template-columns: minmax(0, 1fr) auto;}}
    .fr-pills, .fr-chips {{display: flex; flex-wrap: wrap; gap: .4rem; align-items: center;}} .fr-pills, .fr-chips {{margin: .8rem 0 .9rem;}}
    .fr-pills > span, .fr-chips > span {{font-size: var(--small); color: {c["muted"]}; margin-right: .3rem;}}
    .fr-pills button, .fr-chips button, .fr-add {{font: inherit; font-size: var(--table); font-weight: 500; border: 1px solid {c["line"]}; background: {c["surface"]}; color: {c["ink"]}; border-radius: 99px; padding: .3rem .85rem; min-height: 2.1rem; cursor: pointer;}}
    .fr-pills button[aria-pressed="true"] {{background: {c["tint"]}; border-color: {c["accent"]}; color: {c["accent"]};}} .fr-chips button i {{font-style: normal; color: {c["muted"]}; margin-left: .35rem;}}
    .fr-add {{color: {c["accent"]}; appearance: none; width: 4.7rem; padding: .3rem .8rem;}} :is(.fr-pills, .fr-chips) button:hover, .fr-add:hover {{border-color: {c["accent"]};}}
    .fr-more {{font: inherit; font-size: var(--table); font-weight: 600; color: {c["accent"]}; background: none; border: 0; padding: .3rem 0; margin-top: .3rem; min-height: 2.1rem; cursor: pointer; text-align: left;}} .fr-more, .fr-changes summary {{text-decoration: underline; text-underline-offset: 3px;}}
    .fund-parts[data-first="10"]:not(.open) li:nth-child(n + 11), .fr-more.fr-phone {{display: none;}} .fund-parts.open + .fr-foot .fr-more {{display: none;}}
    .fr-sum {{margin: .7rem 0 .4rem; font-size: var(--text); line-height: 1.5;}} .fr-sum b {{font-weight: 600;}}
    .fr-over {{list-style: none !important; margin: 0 !important; padding: 0 !important; font-size: var(--table); font-variant-numeric: tabular-nums;}}
    .fr-over li {{display: grid; align-items: center; margin: 0 !important; padding: .45rem 0 !important; border-top: 1px solid {c["line"]}; min-height: 3.2rem;}}
    .fr-over .names {{border-top: 0; min-height: 0; padding-top: 0 !important;}} .fr-over .names > * {{font-size: var(--small); font-weight: 400 !important; color: {c["muted"]};}}
    .fr-foot {{display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0 1.5rem;}} .fr-foot > [open] {{flex-basis: 100%;}} .fr-five {{display: none;}} .fr-changes {{margin-top: .3rem;}} .fr-changes summary {{font-size: var(--text); font-weight: 600; cursor: pointer; padding: .4rem 0;}}
    .fr-over small {{display: block; font-size: var(--small); color: {c["muted"]}; line-height: 1.35;}} .fr-over b {{font-weight: 600;}} .fr-over a {{color: {c["ink"]}; text-decoration: none;}} .fr-over a:hover {{text-decoration: underline; text-underline-offset: 3px;}}
    .fr-over li:not(.names) i {{height: 8px; border-radius: 4px; background: linear-gradient(90deg, {c["mark"]} var(--w), {c["tint"]} var(--w));}} .fr-over :is(li > b, em) {{text-align: right; font-style: normal;}}
    .fr-from {{max-width: none; line-height: 1.6;}} .fr-from a {{color: {c["ink"]}; text-decoration: underline; text-underline-offset: 3px;}} .fund-parts + .tl-note {{margin-top: .6rem;}}
    .fr-over li {{grid-template-columns: minmax(0, 1fr) 4.4rem 5.4rem; gap: .25rem .6rem;}} .fr-over:not(.fr-cost) li {{grid-template-columns: minmax(0, 1fr) 4.4rem; gap: .25rem .4rem;}} .fr-over .names i {{display: none;}} .fr-over li:not(.names) i {{grid-row: 2; grid-column: 1 / -1; height: 5px;}}
    .fr-over .names > * {{white-space: nowrap;}}
    @media (min-width: 641px) {{.st-key-block_kinds .fund-parts li {{grid-template-columns: minmax(0, 19rem) minmax(0, 1fr) 4.4rem;}}}}
    @media (max-width: 640px) {{
      :is(.fund-parts, .fr-over) a {{display: inline-flex; align-items: center; min-height: 2.75rem; margin: -.55rem 0;}} .fund-parts li > span:has(a) {{overflow: visible; white-space: normal;}} .fund-parts li > span > a {{max-width: 100%; line-height: 1.3;}}
      .fund-parts li:has(a) > b {{transform: translateY(-1.5px);}}
      .fr-pills button, .fr-chips button, .fr-add, .fr-more {{min-height: 2.75rem;}} .fr-pills > span, .fr-chips > span {{width: 100%;}} .fr-chips button {{padding: .3rem .7rem;}} .fr-add {{padding: .3rem .75rem; width: 4.5rem;}}
      .fund-parts[data-first]:not(.open) li:nth-child(n + {ON_PHONES + 1}), .fund-parts:has(+ .fr-foot .fr-phone):not(.open) li:nth-child(n + 4) {{display: none;}} .fund-parts:not(.open) + .fr-foot .fr-phone {{display: block;}} .fr-ten {{display: none;}} .fr-five {{display: inline;}}
    }}
    </style>""")


def rows(parts, most, first=None, form=".1%", names="", beside=""):
    """Shares as rows with a bar, as (name as HTML, share). first is how many show before the button that opens the rest, and phones show ON_PHONES. beside comes next to that button."""
    lines = "".join(f'<li><span>{name}</span><i style="--w: {share / most:.1%}"></i><b>{share:{form}}</b></li>' for name, share in parts)
    more = f'<button type="button" class="fr-more{" fr-phone" if len(parts) <= first else ""}" data-more>{names}</button>' if first and len(parts) > min(first, ON_PHONES) else ""
    return f'<ul class="fund-parts"{f" data-first={first}" if more else ""}>{lines}</ul><div class="fr-foot">{more}{beside}</div>'


def named(number, pages):
    """(a company's short name, the ticker of its page or "")."""
    name, ticker = reports()["companies"][number]
    page = SAME_COMPANY.get(ticker, ticker)
    return (SHORT.get(page) or research.short_name(pages[page]), page) if page in pages else (name, "")


def company(number, pages):
    """A company's name as a link if it has a page here."""
    name, page = named(number, pages)
    return research.link(page, name) if page else html.escape(name)


# ---------------------------------------------------------------- cost


def beside_cost(ticker, names):
    """What a fund's cost is held against, cheapest first: (ticker or name, what it is, fee, charge for buying), and the cheaper fund that is almost the same or None."""
    found = reports()
    fund, market, funds = found["funds"][ticker], found["market"], found["funds"]
    less = fund.get("cheaperThan")
    lines = [(ticker, f"{less:.0%} have a higher fee" if less is not None else names[ticker], fund["fee"], fund.get("charge", 0)), (TYPICAL, f"Middle of {market['funds']:,} funds", market["median"], 0)]
    twin = fund.get("twin", [None])[0]
    usual = "VOO" if "VOO" in funds and of_stocks(ticker) and funds["VOO"]["series"] != fund["series"] else None
    lines += [(other, names[other], funds[other]["fee"], funds[other].get("charge", 0)) for other in dict.fromkeys(filter(None, [twin, usual]))]
    return sorted(lines, key=lambda line: report.cost(line[2], line[3])), twin


def draw_cost(ticker, names):
    fund, (lines, twin) = reports()["funds"][ticker], beside_cost(ticker, names)
    costs = {name: report.cost(fee, charge) for name, _, fee, charge in lines}
    own, charge = costs[ticker], fund.get("charge", 0)
    pills = "".join(f'<button type="button" data-amount="{value}" aria-pressed="{str(value == AMOUNT).lower()}">{money(value)}</button>' for value in (1000, AMOUNT, 100_000))
    with blocks.block("cost", fill=of_stocks(ticker)):
        st.html(f'''<div data-cost="{ticker}"><h2 class="block-title">On <span data-on>{money(AMOUNT)}</span>, {ticker} Costs About <span data-own>{money(own)}</span> in 20 Years</h2>
        <p class="block-note">What {"the fee and the charge for buying take" if charge else "the fee takes"} at 7% growth a year.{f" {twin} is here as the cheapest fund with nearly the same stocks ({fund['twin'][1]:.0%}), not as a recommendation." if twin else ""}</p>
        <div class="fr-pills" role="group" aria-label="Amount Invested"><span>Amount Invested</span>{pills}</div>
        <ul class="fr-over fr-cost"><li class="names"><span>Fund</span><i></i><b>Yearly Fee</b><em>20-Year Cost</em></li>''' + "".join(
            f'<li{" class=me" if name == ticker else " data-twin" if name == twin else ""} data-fee="{fee}" data-charge="{one}"><span>{name}<small>{html.escape(about)}</small></span><i style="--w: {costs[name] / max(costs.values()):.1%}"></i><b>{fee:.2%}</b><em>{money(costs[name])}</em></li>' for name, about, fee, one in lines
        ) + "</ul>" + (f'<p class="tl-note">{ticker} takes up to {charge * 100:.4g}% of what you pay in, often less for large amounts or in a plan at work.</p>' if charge else "") + classes(ticker, fund) + "</div>")


def classes(ticker, fund):
    """What the same fund costs in its other share classes, the cheapest and the dearest one."""
    others = [one for one in fund.get("classes", []) if one[0] != ticker]
    if not others:
        return ""
    low, high = others[0], others[-1]
    if len(others) == 1 or round(low[1], 4) == round(high[1], 4):
        return f'<p class="tl-note">The same fund is also sold as {low[0]}, for {low[1]:.2%} a year.</p>'
    return f'<p class="tl-note">The same fund is also sold in {len(others)} other share classes, from {low[1]:.2%} ({low[0]}) to {high[1]:.2%} ({high[0]}) a year. The cheap ones often need a plan at work or a large sum.</p>'


# ---------------------------------------------------------------- what it owns


def mixed(fund):
    """Whether it is made of enough kinds of holdings to show them on their own. Else a line beside its companies says the rest."""
    return fund["kinds"].get(report.STOCKS, 0) < PURE and sum(share >= .01 for share in fund["kinds"].values()) > 2


def draw_kinds(fund):
    kinds = {name: share for name, share in fund["kinds"].items() if share >= .005}
    first = next(iter(kinds))
    whole = sum(kinds.values())
    borrows = " It adds up to more than 100%, because the fund also invests borrowed money." if whole > 1.2 else " It adds up to more than 100%, as in funds that borrow, or hold cash for bonds and stocks they lent out." if whole > 1.03 else ""
    if first == report.FUNDS and len(kinds) == 1:
        with blocks.block("kinds", "Its Money Is in Other Funds", f"As of {day(fund['day'])}. What those funds own isn't counted here."):
            return
    with blocks.block("kinds", f"{kinds[first]:.0%} Is in {first}", f"What the fund is made of, as of {day(fund['day'])}.{borrows}"):
        st.html(rows([(html.escape(name), share) for name, share in kinds.items()], max(kinds.values())))


def draw_companies(fund, pages):
    held = fund["held"]
    title = lambda count: f"{sum(share for _, share in held[:count]):.0%} of Its Money Is in {min(len(held), count)} Companies"  # as many as show
    other = sum(share for name, share in fund["kinds"].items() if name != report.STOCKS)
    rest = f", and {other:.0%} is in {'other funds and cash' if fund['kinds'].get(report.FUNDS, 0) > other * .9 else 'something else'}" if PURE > fund["kinds"][report.STOCKS] and not mixed(fund) else ""
    with blocks.block("holdings", fill=True):
        st.html(f'''<h2 class="block-title">{title(10)}</h2><p class="block-note">It owns {fund["companies"]:,} companies{rest}, as of {day(fund["day"])}.</p>''')
        st.html(rows([(company(number, pages), share) for number, share in held], held[0][1], 10, ".1%" if held[min(len(held), 10) - 1][1] >= .002 else ".2%", f"Show {'All' if fund['companies'] <= len(held) else 'the'} {len(held)}{'' if fund['companies'] <= len(held) else ' Largest'}", changes(fund, pages) if fund.get("before") else ""))


def changes(fund, pages):
    """What a fund bought for the first time and sold in full since the report before, behind a line that opens it."""
    moves = [(number, f"New ({share:.1%})") for number, share in fund["new"][:SHOWN]] + [(number, f"Gone ({share:.1%})") for number, share in fund["gone"][:SHOWN]]
    left = [(count, word) for count, word in ((fund["newCount"] - len(fund["new"][:SHOWN]), "new"), (fund["goneCount"] - len(fund["gone"][:SHOWN]), "gone")) if count > 0]
    return (f'<details class="fr-changes"><summary>What Changed since {day(fund["before"]).rsplit(",", 1)[0]}</summary>' + (
        '<ul class="fund-parts fr-moves">' + "".join(f"<li><span>{company(number, pages)}</span><b>{text}</b></li>" for number, text in moves) + "</ul>" if moves else ""
    ) + (f'<p class="tl-note">{" and ".join(f"{count:,} {'' if at else 'other ' if moves else 'small '}{'' if at else 'company is ' if count == 1 else 'companies are '}{word}" for at, (count, word) in enumerate(left))}.</p>' if left else "" if moves else '<p class="block-note">It owns the same companies.</p>') + "</details>")


def by_country(countries):
    """The countries of a fund's companies by their names, as shares of its stocks."""
    return [(COUNTRIES.get(code, code), share) for code, share in countries.items() if code in COUNTRIES]


def draw_countries(countries):
    """Where the companies of a fund are, by the country it reports for each."""
    parts = by_country(countries)[:8]
    count, rest = len(parts), 1 - sum(share for _, share in parts)
    parts += [("Other Countries", rest)] * (rest >= .01)
    with blocks.block("countries", f"{parts[0][1]:.0%} Is in {parts[0][0]}", "Its stocks by the country of the company.", fill=True):
        st.html(rows([(html.escape(name[0].upper() + name[1:]).replace("The ", ""), share) for name, share in parts], parts[0][1], len(parts), names=f"Show {count} Countries"))


def draw_sectors(sectors):
    if len(sectors):
        with blocks.block("sectors", f"{sectors.iloc[0]:.0%} Is in {sectors.index[0]}", "Its stocks by sector.", fill=True):
            st.html(rows([(html.escape(name), share) for name, share in sectors.items()], sectors.iloc[0], len(sectors), names=f"Show All {len(sectors)} Sectors"))


# ---------------------------------------------------------------- the same in other funds


def over_title(ticker, others):
    most, other = max((share(ticker, one), one) for one in others)
    if most < .05:
        return f"{ticker} Has Little in Common with These Funds"
    return f"{ticker} and {other} Are {most:.0%} the Same"


def over_row(ticker, other, name):
    both = share(ticker, other)
    return f'<li><span><b><a href="funds?fund={other}" target="_self">{other}</a></b><small>{html.escape(name)}</small></span><i style="--w: {both:.0%}"></i><b>{both:.0%}</b></li>'


def together(tickers):
    """The largest company when the same amount is in each fund, as (company, share of all the money). The first fund may have companies that are large in no other."""
    found, total = reports(), {}
    for ticker in tickers:
        for number, part in found["series"][found["funds"][ticker]["series"]]["large"]:
            total[number] = total.get(number, 0) + part / len(tickers)
    for number, part, elsewhere in found["series"][found["funds"][tickers[0]]["series"]].get("extra", []):
        there = dict(zip(elsewhere[::2], elsewhere[1::2]))
        total[number] = (part + sum(there.get(found["compared"].index(found["funds"][ticker]["series"]), 0) for ticker in tickers[1:])) / len(tickers)
    return max(total.items(), key=lambda one: one[1])


def own_data(ticker, name, pages):
    """What the script needs to know of a fund that isn't in its own list, as an attribute."""
    if ticker in comparable():
        return ""
    found = reports()
    own = found["series"][found["funds"][ticker]["series"]]
    kept = {"name": name, "large": [value for pair in own["large"] for value in pair], "same": own["same"], "extra": own.get("extra", []), "companies": {one[0]: named(one[0], pages)[0] for one in own.get("extra", [])}}
    return f' data-own="{html.escape(json.dumps(kept, separators=(",", ":"), ensure_ascii=False), quote=True)}"'


def draw_overlap(ticker, names, pages):
    found = reports()
    series = found["funds"][ticker]["series"]
    usual = sorted(USUAL, key=lambda other: other != "VXUS") if found["series"][series].get("countries", {"US": 1}).get("US", 0) < .5 else USUAL  # a fund of foreign companies beside one of them
    others = sorted([other for other in usual if other in found["funds"] and found["funds"][other]["series"] != series][:BESIDE], key=lambda other: -share(ticker, other))
    number, most = together([ticker, *others])
    chips = "".join(f'<button type="button" data-without="{other}" aria-label="Remove {other}">{other}<i aria-hidden="true">×</i></button>' for other in others)
    options = "".join(f'<option value="{other}">{other}, {html.escape(names[other])}</option>' for other in sorted(comparable()) if other != ticker)
    with blocks.block("overlap", fill=found["funds"][ticker].get("fee") is not None):
        st.html(f'''<div data-overlap="{ticker}"{own_data(ticker, names[ticker], pages)}><h2 class="block-title" data-title>{over_title(ticker, others)}</h2><p class="block-note">The share of their money that is in the same companies. The higher it is, the less a second fund spreads the risk.</p>
        <div class="fr-chips"><span data-whose>Overlap With</span><span hidden></span>{chips}<select class="fr-add" aria-label="Add a fund" data-with><option value="">+ Add</option>{options}</select></div>
        <ul class="fr-over" data-rows><li class="names"><span>Fund</span><i></i><b>Overlap</b></li>{"".join(over_row(ticker, other, names[other]) for other in others)}</ul>
        <p class="fr-sum">With equal amounts in {ticker} and <span data-all>{NUMBERS[len(others)]}</span>, <b data-largest>{html.escape(named(number, pages)[0])}</b> is your largest company at <b data-share>{most:.1%}</b>.</p></div>''')


# ---------------------------------------------------------------- where it comes from


def draw_sources(ticker, through, stocks, market="S&amp;P 500"):
    found = reports()
    fund = found["funds"][ticker]
    own = found["series"][fund["series"]]
    link = lambda address, name: f'<a href="{html.escape(address, quote=True)}" target="_blank" rel="noopener">{name}</a>'
    from_reports = "name" in fund
    yahoo = [market] * ("growth" in fund) + ["sectors"] * bool(stocks and "sectors" in own and own["countries"].get("US", 0) >= HOME) if from_reports else []
    fee = f"Fee{' and goal' if from_reports else ''}: {link(fund['feeLink'], 'SEC prospectus')}, {day(fund['feeDay'])}" if fund.get("feeLink") else "Fee: Yahoo Finance"
    st.html(f'''<p class="tl-note fr-from">{fee}. Holdings{' and returns' if 'growth' in fund else ''}: {link(own["link"], "SEC report")}, {day(own["day"])}. {f"{' and '.join(yahoo).replace('s', 'S', yahoo[0] == 'sectors')}: Yahoo Finance. " if yahoo else "" if from_reports else f"{'Returns and sectors' if stocks else 'Returns'}: Yahoo Finance, {day(through)}. "}Funds show what they own once a quarter, about two months later. Costs assume today's fee and leave out taxes and trading. A low fee doesn't make a fund good, and nobody knows future returns.</p>''')


@functools.lru_cache(maxsize=1)
def _script(made, names):
    """funds.js with the shares of every fund in it, so that a press needs no server."""
    found, names = reports(), dict(names)
    pages = data.load("stocks").set_index("ticker")["company"]
    can, series = comparable(), found["compared"]
    numbers = {number for key in series for number, _ in found["series"][key]["large"]}
    shown = {number: named(number, pages)[0] for number in numbers}
    kept = {
        "funds": {ticker: [names[ticker], found["funds"][ticker]["series"]] for ticker in can}, "companies": shown, "order": series,
        "series": {key: [[value for pair in found["series"][key]["large"] for value in pair], found["series"][key]["same"]] for key in series},
    }
    return visitor_tools.safe(visitor_tools.FUNDS.replace("FUND_DATA", json.dumps(kept, separators=(",", ":"), ensure_ascii=False)))


def script():
    return _script(modified(), tuple(data.fund_names().items())) if reports() else ""


def draw_script():
    """The fast site has it as a file of its own, see fast_site/build.py."""
    with st.container(key="script_funds"):
        st.html(f"<script>{script()}</script>", unsafe_allow_javascript=True)
