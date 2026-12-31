"""Company Results, the first part of the Markets page's Calendar: for the companies that report in the next three weeks, what analysts expect,
how the stock moved after its last 12 reports, and what analysts, insiders and our own warning checks say before this one. Those that
reported in the past two weeks stay, with what they earned, what was expected and how the stock moved (coming.py, outcomes.py).

The moves come from results_moves.py, once a day. They need the time of each report from the SEC, so India's page has none: it says who
reports when, and what is known before. A chip for each day shows its companies with styles and no Python, as on Research.
"""

import html

import pandas as pd
import streamlit as st

import blocks
import coming as dates
import countries
import country_choice
import forecast_changes
import forensic_view
import market_look as look
from own_estimates import AGAINST
import research_engine as engine
import research_view as research
import results_moves
import stock_view
import today_view as today
import tool_data as data
import visitor_tools

VIEW = "Company Results"
MOST, A_DAY, MOST_OUT = 8, 12, 40  # companies on a chip of all days, on that of a day, and among those that reported
LEAD, USUAL, OUT = "Next Large Companies", "Biggest Usual Moves", "Already Out"
FROM_SIZE = 1e9  # dollars, for the largest usual moves
INSIDER_DAYS = 90
LEAST_OPTIONS = research.LEAST_OPTIONS
SAME_QUARTER = 20  # days between two dates that mean the same quarter's end
LARGE = .1  # a move that fills a bar
PAST_DAYS, MOST_PAST = 60, 300  # of the table of those that reported, and its rows
ORDERS = {"Newest": ("daysSinceResults", True), "Fastest Sales Growth": ("revenueGrowth", False), "Biggest Rise Since": ("returnSinceResults", False)}


def known_moves(coming):
    """{ticker: its moves after its last reports, oldest first}, for those with enough of them."""
    table = data.load("results_moves")
    if table.empty:
        return {}
    table = table[table["ticker"].isin(coming["ticker"])].sort_values("day")
    found = {ticker: rows["move"].tolist() for ticker, rows in table.groupby("ticker")}
    return {ticker: moves for ticker, moves in found.items() if results_moves.usual(moves)}


def insiders(tickers):
    """{ticker: (insiders who bought, insiders who sold)} over INSIDER_DAYS. Two owners who report the same trade together are one."""
    both = pd.concat([part for part in (data.load("pulse_trades"), data.load("trades")) if len(part)] or [data.load("trades")])
    since = f"{data._today() - pd.Timedelta(days=INSIDER_DAYS):%Y-%m-%d}"
    recent = both[both["ticker"].isin(tickers) & both["date"].ge(since)].drop_duplicates(["ticker", "date", "kind", "shares", "price"])
    counts = recent.groupby(["ticker", "kind"])["insider"].nunique().unstack(fill_value=0)
    return {ticker: (int(row.get("Buy", 0)), int(row.get("Sale", 0))) for ticker, row in counts.iterrows()}


def forecasts(tickers):
    """{ticker: (analysts who raised, analysts who cut)} their profit forecast for the fiscal year that the coming report is part of."""
    table = data.load("forecast_changes")
    if table.empty:
        return {}
    left = (pd.to_datetime(table["thisEnd"], errors="coerce") - data._today()).dt.days
    table = table[table["ticker"].isin(tickers) & left.ge(-forecast_changes.STALE)].drop_duplicates("ticker")
    return {row.ticker: (int(row.thisRaised), int(row.thisCut)) for row in table.fillna({"thisRaised": 0, "thisCut": 0}).itertuples()}


def notes(tickers):
    """{ticker: [(kind of sign, words)]} of what happened before the report."""
    people, analysts = insiders(tickers), forecasts(tickers)
    _, flags = forensic_view.load_flags()
    warnings = {} if flags is None else flags[flags["ticker"].isin(tickers) & flags["flag"].ne(engine.NOT_A_WARNING)].groupby("ticker").size().to_dict()
    options = engine.option_money(research.option_sessions(), data.scan_table()).to_dict()
    found = {}
    for ticker in tickers:
        said = []
        up, down = analysts.get(ticker, (0, 0))
        if up or down:
            more, less = (f"{up} Raised", f"{down} Cut") if up >= down else (f"{down} Cut", f"{up} Raised")
            count = max(up, down)
            said.append(("g" if up >= 2 * down else "r" if down >= 2 * up else "", f"{count} Analyst{'s' if count > 1 else ''} {more.split(' ', 1)[1]} Forecasts{f', {less}' if min(up, down) else ''}"))
        bought, sold = people.get(ticker, (0, 0))
        if bought:
            said.append(("g", f"{bought} Insider{'s' if bought > 1 else ''} Bought"))
        if sold:
            said.append(("", f"{sold} Insider{'s' if sold > 1 else ''} Sold"))
        if warnings.get(ticker):
            said.append(("a", f"{warnings[ticker]} Warning{'s' if warnings[ticker] > 1 else ''}"))
        if options.get(ticker, 0) >= LEAST_OPTIONS:
            said.append(("", f"Unusual Options {research.money(options[ticker], country_choice.current())}"))
        found[ticker] = said
    return found


# ---------------------------------------------------------------- pieces

def out_html(one, move, is_today):
    """A company that has reported: what it earned, what was expected, and what the stock did."""
    when = countries.local(pd.Timestamp(one["time"], unit="s", tz="UTC"), countries.US)
    result = f'<div class="rw-usual">{look.move_html(move)}<span>{"So Far That Day" if is_today and countries.in_hours(today.now(), countries.US) else "That Day"}</span></div>' if move is not None else f'<div class="rw-usual"><span>{"No Trading Since" if today.now().timestamp() - one["time"] < 86400 else "Move Not Known"}</span></div>'
    return (f'<li><div class="rw-name"><b>{research.link(one["ticker"], one["name"])}</b><span>{when:%a, %b} {when.day}, {"After the Close" if when.hour >= 16 else "Before the Open" if when.hour * 60 + when.minute < 570 else "During Trading"}</span></div>'
            f'<div class="rw-came">{dates.came(one)} <a href="{html.escape(one["link"], quote=True)}" target="_blank" rel="noopener noreferrer">Read the Report</a></div>{result}</li>')


def _near(ours, theirs, share, least=0):
    """Whether two figures are at most a share, or least, apart. False if one is missing."""
    return pd.notna(ours) and pd.notna(theirs) and abs(ours - theirs) <= max(share * abs(theirs), least)


def own_figures(coming, estimates):
    """{ticker: (profit per share or None, sales, whether that profit is as reported)} that BullArrow expects of the coming report, from own_quarters.csv, or {} without that file.

    Ours come from SEC filings, and at oil refiners from oil prices too. Sales stand beside analysts' only where both count the same way, which last year's quarter shows.
    Profit that analysts count another way, without one-time costs, is shown as reported and says so."""
    table = data.load("own_quarters") if country_choice.current() is countries.US else ()
    if not len(table):
        return {}
    found = {}
    for row in table[table["ticker"].isin(coming["ticker"]) & table["ticker"].isin(estimates.index)].itertuples():
        theirs = estimates.loc[row.ticker]
        due = pd.to_datetime(theirs["soonEnd"], errors="coerce")
        same = pd.notna(due) and abs((pd.Timestamp(row.quarterEnd) - due).days) <= SAME_QUARTER
        if same and _near(theirs["soonSales"], row.sales, .25) and _near(row.salesAgo, theirs["soonSalesAgo"], .05):
            reported = row.profitKind == "reported"
            shown = pd.notna(row.eps) and (reported or _near(row.epsAgo, theirs["soonEpsAgo"], .05, .02))
            found[row.ticker] = (row.eps if shown else None, row.sales, bool(shown and reported))
    return found


def own_words(figures, country):
    """What BullArrow expects, the more important first: [profit per share, how it is counted, sales], or only the sales."""
    profit, sales, reported = figures
    return [*([f"{dates.a_share(profit, country)} a Share"] if profit is not None else []), *(["As Reported"] if reported else []), f"Sales {countries.money(sales, country)}"]


def own_html(figures, country):
    first, *rest = own_words(figures, country) if figures else ("",)
    said = f"<b>{first}</b>{f'<span>{"<br>".join(rest)}</span>' if rest else ''}" if first else "<span>No Estimate</span>"
    return f'<div class="rw-figure"><i>BullArrow Estimate</i>{said}</div>'


def head_html(country, own=False):
    """What the columns are, on a computer."""
    return f'<li class="rw-head" aria-hidden="true"><span>Company</span><span>Expected Profit a Share</span><span>Expected Sales</span>{"<span>BullArrow Estimate</span>" if own else ""}{"<span>Last 12 Reports</span><span>Usual Move</span>" if country.filings else ""}<span>What Stands Out</span></li>'


def row_html(row, moves, said, when, expected, country, own=None):
    """expected comes from coming.expected_figures, own from own_figures, or None without that column."""
    name = f'<div class="rw-name"><b>{research.link(row.ticker, row.company)}</b><span>{when}</span></div>'
    known = {what: (value, beside) for what, value, beside in expected}
    figures = "".join(f'<div class="rw-figure"><i>{what}</i><b>{known[what][0]}</b><span>{known[what][1]}</span></div>' if what in known else f'<div class="rw-figure"><i>{what}</i><b>n/a</b></div>' for what in (dates.PROFIT, dates.SALES))
    if own is not None:
        figures += own_html(own.get(row.ticker), country)
    if moves:
        rose = sum(move > 0 for move in moves)
        drawn = f'{look.bars_html(moves, LARGE)}<div class="rw-usual rw-figure"><i>Usual Move</i><b>±{results_moves.usual(moves):.1%}</b><span>Rose {rose} of {len(moves)}</span></div>'
    else:
        drawn = '<p class="rw-none">Not enough history</p><div class="rw-usual rw-figure rw-phone"><i>Usual Move</i><b>n/a</b></div>' if country.filings else ""
    return f'<li>{name}{figures}{drawn}{look.tags_html(said) if said else "<div></div>"}</li>'


def hero_html(row, coming):
    """How much is ahead. row is the next large company."""
    count, name = len(coming), html.escape(research.short_name(row.company))
    title = f"{count} Companies Report in the Next Three Weeks." if count > 1 else f"{name} Reports in the Next Three Weeks."
    day = f"{row.day:%B} {row.day.day}"
    detail = f"The next large one {'should be' if row.nextEarningsIsEstimate else 'is'} {name}, on {day}." if count > 1 else f"It {'should report' if row.nextEarningsIsEstimate else 'reports'} on {day}."
    counts = coming.groupby("day").size()
    if len(counts) > 1 and counts.max() > 1:
        detail += f" The busiest day is {counts.idxmax():%B} {counts.idxmax().day}, with {counts.max()}."
    rows = [(research.short_name(one.company), f"{one.day:%b} {one.day.day}") for one in coming.nlargest(5, "marketCap").sort_values("day", kind="stable").itertuples()]
    return look.hero("Results Ahead", title, detail, research.share("move", "Results Ahead", title, {"type": "list", "rows": rows}, "The five largest companies that report soon, by their next day.", view="Calendar"))


def draw_all(coming, estimates, own):
    country = country_choice.current()
    expected = [estimates["soonEps"].get(row.ticker) if dates.expected_of(row.ticker, row.day, estimates, country) else None for row in coming.itertuples()]
    size, unit = (1e9, "$%,.0fB") if country is countries.US else (countries.CRORE, "₹%,.0f cr")
    with st.expander(f"All {len(coming)} Companies in a Table"):
        stock_view.draw_clickable(
            pd.DataFrame({
                "Ticker": coming["ticker"], "Company": coming["company"], "Day": [today.day_text(day) for day in coming["day"]], **({"Time": coming["session"]} if coming["session"].any() else {}),
                "Expected": pd.Series(expected, index=coming.index, dtype=float), **({"BullArrow Estimate": [", ".join(own_words(own[ticker], country)) if ticker in own else "No Estimate" for ticker in coming["ticker"]]} if own else {}), "Size": coming["marketCap"] / size, "Sure?": ["Not Yet" if guess else "Confirmed" for guess in coming["nextEarningsIsEstimate"]],
            }), "cal_results_rows", row_height=36, height=36 * (min(len(coming), 13) + 1) + 3, placeholder="",
            column_config={"Ticker": st.column_config.TextColumn(width=countries.ticker_width(coming["ticker"])), "Company": st.column_config.TextColumn(width=210), "Expected": st.column_config.NumberColumn(format=f"{'$' if country is countries.US else '₹'}%.2f", help="Profit per share that analysts expect, on average"), "BullArrow Estimate": st.column_config.TextColumn(width=190, help="Profit per share and sales that BullArrow expects, from SEC filings, and oil prices for oil refiners"), "Size": st.column_config.NumberColumn(format=unit, help="What the whole company is worth")},
        )
        st.caption(f"Click a ticker or a name to open its page. A day that isn't sure yet is a guess from past years. Source: Yahoo Finance{'' if not own else ', and SEC filings and the US Energy Information Administration for our estimates'}.")


def past_table(table, order):
    """The companies that reported in the past PAST_DAYS days, in one of the ORDERS, and how many there are."""
    done = table[table["daysSinceResults"].between(0, PAST_DAYS)].sort_values("marketCap", ascending=False)
    column, up = ORDERS[order]
    return done.dropna(subset=[column]).sort_values(column, ascending=up, kind="stable").head(MOST_PAST), len(done)


def draw_past():
    """What everyone who reported lately earned, and how the stock did since. Only the USA has it."""
    with st.expander(f"Everyone Who Reported in the Past {PAST_DAYS} Days"):
        order = st.segmented_control("Sort By", list(ORDERS), default="Newest", required=True, key="results_sort", label_visibility="collapsed")
        done, count = past_table(data.scan_table(), order)
        if done.empty:
            st.caption("Nobody reported.")
            return
        stock_view.draw_clickable(
            pd.DataFrame({
                "Ticker": done["ticker"], "Company": done["company"], "Reported": pd.to_datetime(done["lastEarnings"]),
                "Sales Growth": done["revenueGrowth"] * 100, "Profit Growth": done["quarterIncomeGrowth"] * 100,
                "Margin Change": done["quarterMarginChange"] * 100, "Since Then": done["returnSinceResults"] * 100,
            }), "results_done", row_height=36, height=36 * (min(len(done), 13) + 1) + 3, placeholder="n/a",
            column_config={
                "Company": st.column_config.TextColumn(width=210), "Reported": st.column_config.DateColumn(format="MMM D, YYYY"),
                "Sales Growth": st.column_config.NumberColumn(format="%+.1f%%", help="Latest quarter against a year earlier"),
                "Profit Growth": st.column_config.NumberColumn(format="%+.1f%%", help="Net income. Blank if either quarter was a loss"),
                "Margin Change": st.column_config.NumberColumn(format="%+.1f pts", help="Operating margin against a year earlier"),
                "Since Then": st.column_config.NumberColumn(format="%+.1f%%", help="Share price since the close before the report"),
            },
        )
        st.caption(
            (f"The first {len(done):,} of {count:,} companies. " if count > len(done) else "") + "Sales growth comes from Yahoo Finance. Profit growth and margins come from the full SEC report, "
            "which can follow the announcement by a few weeks, so they may still describe the quarter before."
        )


def draw(colors, coming, came=()):
    """coming is market_today.coming_results of the next days, soonest first and the largest first within a day.
    came is [(what a company reported, how the stock moved or None, whether that is the newest trading day)], the newest first."""
    country = country_choice.current()
    if coming.empty and not came:
        with blocks.block("cal_results"):
            data.page_title(VIEW, "No company in BullArrow is due to report in the next three weeks.")
        return
    look.draw_styles(colors)
    visitor_tools.draw_style(colors)
    visitor_tools.draw_button_style(colors)
    moves, estimates, lists = known_moves(coming), data.load("estimates").set_index("ticker"), {}
    known = coming[~coming["nextEarningsIsEstimate"].astype(bool)]
    known = (known if country.filings and len(known) >= MOST else coming).assign(large=lambda table: table["marketCap"].ge(dates.LARGE[country.code]))
    largest = pd.concat([known[known["large"]].head(MOST), known[~known["large"]].nlargest(MOST, "marketCap")]).head(MOST).sort_values(["day", "marketCap"], ascending=[True, False])
    if len(largest):
        lists[LEAD] = largest
    for day, rows in coming.groupby("day", sort=True):
        lists[f"{day:%a, %b} {day.day}"] = rows.head(A_DAY)
    first = coming[coming["ticker"].isin(moves) & coming["marketCap"].ge(FROM_SIZE)]
    if len(first):
        lists[USUAL] = first.assign(usual=[results_moves.usual(moves[ticker]) for ticker in first["ticker"]]).sort_values("usual", ascending=False).head(MOST)
    said = notes(list(dict.fromkeys(ticker for rows in lists.values() for ticker in rows["ticker"])))
    own = own_figures(coming, estimates)
    shown, session = {}, {"Before the open": "Before the Open", "After the close": "After the Close"}
    for label, rows in lists.items():
        has_day = label in (LEAD, USUAL)
        items = head_html(country, bool(own))
        for row in rows.itertuples():
            when = [f"{row.day:%a, %b} {row.day.day}" if has_day else "", session.get(row.session, ""), "Expected Day" if row.nextEarningsIsEstimate else ""]
            items += row_html(row, moves.get(row.ticker), said[row.ticker], ", ".join(filter(None, when)) or ("Time Not Known Yet" if country.filings else ""), dates.expected_figures(row.ticker, row.day, estimates, country), country, own or None)
        shown[label] = look.Choice(items, label if has_day else f"{label} ({(coming['day'] == rows['day'].iloc[0]).sum()})")
    if came:
        chips = list(shown.items())
        shown = dict([*chips[:1], (OUT, look.Choice("".join(out_html(*one) for one in came[:MOST_OUT]), f"{OUT} ({len(came)})")), *chips[1:]])
    if USUAL in shown:  # beside the largest, not behind the days
        shown = {name: shown[name] for name in (LEAD, OUT, USUAL, *shown) if name in shown}
    everyone = [[row.ticker, research.short_name(row.company), f"on {row.day:%B} {row.day.day}"] for row in coming.itertuples()]
    everyone = [[one["ticker"], one["name"], f"reported on {(day := countries.local(pd.Timestamp(one['time'], unit='s', tz='UTC'), countries.US)):%B} {day.day}"] for one, *_ in came] + everyone
    top = next((largest[largest["large"]] if len(largest) and largest["large"].any() else largest).itertuples(), None)
    with st.container(key="rw_page"):
        end = f"Usual Move is how far the stock typically went after its last reports, up or down. It doesn't tell which way the next one goes. Analysts' changes are of the past 30 days, insiders' trades of the past {INSIDER_DAYS}." if country.filings else ""
        if own:
            end = f"BullArrow Estimate is made from each company's SEC filings, without news or company forecasts. For oil refiners, Exxon and Chevron we add oil, gas and gasoline prices. It typically misses by 5% on sales (7% for those) and {AGAINST['ours']:.0%} on profit. Analysts were closer on profit in {AGAINST['analystsCloser']} of 100 results. A profit \"As Reported\" includes one-time costs that analysts leave out, so it can't be compared with theirs. {end}"
        look.draw(hero_html(top, coming) if top else "", look.own_line(everyone),
                  look.card("results", "Who Reports, and What Analysts Expect", "Expected profit and sales, beside the same quarter a year ago.", shown, end, f"rw-due{'' if country.filings else ' rw-plain'}{' rw-ours' if own else ''}"))
        draw_all(coming, estimates, own)
        if country.filings:
            draw_past()
        with st.expander("How This Page Works"):
            st.markdown(METHOD if country.filings else INDIAN_METHOD)
    visitor_tools.draw_script()
    visitor_tools.draw_moves_script()


EXPECTED = "- **Expected** is the average of what analysts forecast for the quarter, from Yahoo Finance. Many leave out one-time costs, which a company's own figure can include."
METHOD = f"""
{EXPECTED}
- **BullArrow Estimate** is our own forecast for the quarter, from each company's SEC filings: no news, no company forecasts and no analysts' figures. For oil refiners, Exxon and Chevron we add the quarter's oil, gas and gasoline prices from the US Energy Information Administration. The typical miss on sales is that of about 64,000 quarters since 2020.
  Profit per share was compared with analysts on {AGAINST['results']:,} results, where they typically missed by {AGAINST['analysts']:.0%}. Ours is profit as reported. Where last year's quarter shows that analysts count it another way, it says "As Reported": the typical miss there was 16% for banks and 23% for large companies.
  "No Estimate", or sales alone, means that our figure would miss by too much or that the company's filings can't be read well enough.
- **Already Out** has the companies of the past two weeks. Their profit per share comes from Yahoo Finance and shows only once the company's own report has the same number. The move is that of the first trading day after the report.
- **The moves** are from one close to the next, dividends included. We take the time from the company's own SEC filing about its results. After a filing in the evening, the next trading day counts. Reports
  whose day isn't sure, because the company filed late or twice and no day stood out in trading, are left out, and older ones take their place. Foreign companies and those with fewer than {results_moves.FEWEST} sure days have no bars.
- **Analysts** are those who raised or cut their profit forecast for the company's current fiscal year in the past 30 days. **Insiders** are bosses, directors and large owners who bought or sold on the market in the past {INSIDER_DAYS} days. They sell for many reasons.
- **Warnings** come from our checks of company reports, and are questions to look into. Selling new shares isn't counted here. **Unusual options** are those of the past five finished days, and can bet either way.
- **Days** come from Yahoo Finance. An expected one is a guess from past years.
"""
INDIAN_METHOD = f"""
{EXPECTED}
- **Days** come from Yahoo Finance. An expected one is a guess from past years, and most Indian companies announce theirs only shortly before.
- **Analysts** are those who raised or cut their profit forecast for the company's current fiscal year in the past 30 days.
- **Warnings** come from our checks of company reports, and are questions to look into. Selling new shares isn't counted here.
- **Past moves** aren't shown for India. We have no official record of the hour at which each report came out, and without it a move could be counted on the wrong day.
"""
