"""Unusual Options, a tab of the Options page: contracts that traded far more than usual, for the last ten finished trading days.

The most unusual contracts come first, each with a picture of what has to happen (option_picture.py). Then what became of an
earlier day's, the totals of each stock and every contract.

A day appears once the next trading day opens, because showing it earlier costs a license (see fetch_options.py). The rules
are in option_activity.py.
"""

import html
import math
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st

import blocks
import countries
import home_stories
import macro_engine as macro
import market_board
import market_feed as feed
import market_live
import members
import option_activity as activity
import option_greeks as greeks
import option_map
import option_picture as picture
import option_score as scoring
import stock_view
import tables
import tool_data as data

ABOUT = "Options that traded far more than usual. Who bought and who sold isn't known."
REBUILT = "We put this day together later, so it has at most about 6 in 10 of the unusual contracts."
TOP, FIRST = 10, 50  # rows of the first list, and contracts before all of them are asked for
NEXT = 3  # rows of What Happened Next and of the totals before the rest is opened
SHARES, FUNDS = "Stocks", "Funds"
SOON = "Ends Within a Week"
WEEK = 7  # days after the day that is shown
CROWDED = 100  # times: from here on the exact number says nothing more
WIDE = '<span class="oa-wide">{}</span>'  # words that a phone leaves out
MINUS, MULTIPLY = "\u2212", "\u00d7"


def _any_of(steps, write):
    return ", ".join(map(write, steps[:-1])) + f" and {write(steps[-1])}" if len(steps) > 1 else write(steps[0])


SCORE = [
    ("The List", "It has the contract with the highest score of each stock or fund. If scores are equal, the one with more money comes first"),
    (f"New Contracts, up to {len(activity.TIMES_STEPS)}", f"A point each when {_any_of(activity.TIMES_STEPS, lambda step: f'{step}')} times as many traded as were open before. None open before gets all {len(activity.TIMES_STEPS)}"),
    (f"Money, up to {len(activity.MONEY_STEPS)}", f"A point each at {_any_of(activity.MONEY_STEPS, lambda step: f'${step / 1e6:g} million')}"),
    (f"Time Left, up to {len(activity.DAYS_STEPS)}", f"A point each with {_any_of(activity.DAYS_STEPS, lambda step: f'more than {step - 1}')} days to go. Contracts that end soon are new every week, so they look unusual almost every time"),
    (f"Distance, up to {len(activity.AWAY_STEPS)}", f"A point when the share has to rise {activity.AWAY_STEPS[0]:.0%} for a call, or fall {activity.AWAY_STEPS[0]:.0%} for a put, just to reach the strike"),
    ("After the Point", f"How far a contract went past the steps it reached, up to {scoring.MOST_PAST}. So 9.7 is a rarer sight than 9.2, with the same whole points. Trades against open contracts count most, then money, time left and distance"),
    ("What the Numbers Mean", "The strike is the price at which a call starts to be worth something at the end, above it, or a put, below it. A buyer needs a bit more than that, to get back what the contract cost"),
    ("What It Doesn't Say", "The score measures how unusual a trade is, not whether it will make money. We haven't tested what shares did after high scores"),
]

METHOD = f"""
- **What counts as unusual:** on one day, more of a contract traded than were open before that day. At least {activity.MIN_VOLUME} contracts have to
  trade, worth ${activity.MIN_MONEY:,} or more.
- **The score** counts how unusual a contract's day was, up to {activity.MOST_POINTS} points: {len(activity.TIMES_STEPS)} for trades against open contracts, {len(activity.MONEY_STEPS)} for money, {len(activity.DAYS_STEPS)} for time left
  and {len(activity.AWAY_STEPS)} for the distance to the strike. The digit after the point says how far it went past
  the steps it reached: {scoring.PARTS["times"][0]:.0%} of it is trades, {scoring.PARTS["money"][0]:.0%} money, {scoring.PARTS["days"][0]:.0%} time and {scoring.PARTS["away"][0]:.0%} distance. We chose the steps ourselves. They don't measure
  the chance of a profit. Our record of what became of these trades uses the whole points only.
- **Left out:** contracts that end the same day, contracts more than {activity.DEEP:.0%} in the money, and options on indexes. Those trades are
  rarely a view on where a share goes.
- **Money** is the number of contracts times {activity.SHARES} shares times the last price. The real amount differs, because prices change during the day.
- **Implied volatility, delta, theta and vega** are our own estimates from the Black-Scholes formula. It uses the contract's and the share's last
  price of the day, the share's dividends and the US Treasury's interest rates. The two last prices can be hours apart, and using an option
  early is left out, so other sites can show somewhat different numbers. They are missing when a last price is too old to fit.
- **How late:** each day appears once the next trading day opens. Showing it sooner needs a license from the exchanges. The number of open
  contracts is counted once a day, overnight.
- **The next morning** compares the open contracts with those of the morning before. If they grew by at least half of the day's trades, most of the
  bets were kept. If they grew by a tenth or less, most were closed again or closed older bets.
- **What Happened Next** follows the {activity.FOLLOWED} most unusual contracts of each day, one for each stock, and as many for funds. It compares the
  day's last price with the last price since, up to the newest finished day. None are taken off the list. A contract that
  didn't trade again counts as neither risen nor fallen. A last price can be days old, and buying or selling at it may not have been possible.
- **Late counts:** Yahoo's count of open contracts sometimes leaves out the trades of the day before. We check this against the next morning's
  count. When it happened, we add all of those trades, so the number is the most that can have been open, and drop contracts that no longer count.
  Yahoo also renews its counts one by one through the morning, so the next morning stays empty where the new count isn't there yet or isn't clear.
- **Rebuilt days:** for days we didn't record, only the daily trades of each contract are known, not how many were open. Those days list contracts
  that traded more on that day than on all earlier days together. In a check against a recorded day this found 59% of the unusual contracts, with
  66% of the money. Contracts that have ended since may be missing too.
- **Not tested yet:** we haven't measured over a longer time whether shares or contracts rise or fall after unusual activity. We save every day since
  December 24, 2026, and judge them by rules written before any result: after 21 trading days, against ordinary contracts, once 60 trading days are in.
"""


def _unpack(raw):
    """The saved days, each with what loans to the US government paid then, which the estimates of a contract need."""
    book, rates = activity.unpack(raw), macro.read_rates()
    for session in book["sessions"] if book else []:
        row = macro.on_or_before(rates, pd.Timestamp(session["day"])) if len(rates) else None
        session["rates"] = {} if row is None else {years: float(row[name]) for name, (_, years) in macro.MATURITIES.items() if pd.notna(row.get(name))}
    return book


@st.cache_resource(show_spinner=False)
def _live():
    """One copy for everyone. It looks for a new file in the background."""
    return market_live.LiveMarket(lambda: feed.read_local(feed.LOCAL_OPTIONS, _unpack), lambda: feed.read_remote(feed.REMOTE_OPTIONS, _unpack))


@st.cache_data(show_spinner=False, max_entries=20)
def _measure(taken, day, _session):
    return scoring.add(activity.measure(_session))


def _long_day(day):
    day = pd.Timestamp(day)
    return f"{day:%A, %B} {day.day}"


def _pick(table, kind, side, soon):
    table = table[table["type"].eq(activity.STOCK if kind == SHARES else activity.FUND)]
    if side != "Both":
        table = table[table["kind"].eq(side[:-1])]
    return table[table["days"].le(WEEK)] if soon else table


def _draw_table(shown, key, config, rows):
    """A table where a click on a ticker or a name opens the stock's page, for the ones that have one."""
    known = _known()

    def follow():
        row = tables.opened(st.session_state[key])
        if row is not None and (ticker := shown["Ticker"].iloc[row]) in known:
            stock_view.open_stock(ticker)

    tables.draw(shown, hide_index=True, key=key, on_select=follow, selection_mode="single-cell", row_height=36, placeholder="",
                height=36 * (min(len(shown), rows) + 1) + 3, column_config=config)


MONEY = st.column_config.NumberColumn(format="compact", help="About how much was paid for the contracts, in dollars")


def _known():
    """The tickers that have a page of their own."""
    return set(data.scan_table()["ticker"]) | set(data.load("fund_list")["ticker"])


def _short_name(company):
    """Anthropic for Anthropic, PBC Class A Common Stock."""
    return home_stories.short_name(re.sub(r"(,? PBC)?( Class [A-Z]\b.*| Common Stock.*| Ordinary Shares.*)$", "", str(company)))


def _named(ticker, company, known):
    """A ticker and its name, as a link if it has a page."""
    inside = f"<b>{html.escape(ticker)}</b><span>{html.escape(_short_name(company))}</span>"
    return f'<a class="oa-name" href="stock?stock={quote(ticker)}" target="_self">{inside}</a>' if ticker in known else f'<div class="oa-name">{inside}</div>'


def _dollars(price):
    return f"${price:,.2f}".removesuffix(".00")


def _short(amount):
    """$8.3M or $930K, for places with little room."""
    return f"${amount / 1000:.0f}K" if amount < 999_500 else countries.money(amount)


def _date(day):
    day = pd.Timestamp(day)
    return f"{day:%b} {day.day}, {day.year}"


def _times(times, at_most):
    if at_most and pd.notna(times):  # at least 142.9 can't be written as at least 143
        times = math.floor(times * 10) / 10 if times < 10 else math.floor(times)
    return "None" if pd.isna(times) else f"{'At Least ' if at_most else ''}{times:,.1f}×" if times < 10 else f"{'At Least ' if at_most else ''}{times:,.0f}×"


def _closes(tickers):
    """The daily closes of these stocks and funds, by ticker. Those we have none of are left out."""
    found = {}
    for name in ("prices", "funds"):
        table = data.load(name)
        known = [ticker for ticker in tickers if ticker not in found and ticker in table]
        if known:
            try:
                found.update({ticker: closes for ticker, closes in table[known].items()})
            except (KeyError, ValueError, OSError):  # in a visitor's browser: files of a newer version, or no connection
                pass
    return found


def _is_there(row, needs):
    """Whether the share already stands where a buyer earns money, or as good as. That is rare, and mostly an old last price."""
    return needs.move < .005 if row.kind == activity.CALL else needs.move > -.005


def _title(row, needs, newest):
    must = "Had to" if row.ends <= newest else "Must"
    if _is_there(row, needs):
        return f"{row.ticker} {must} End {'Above' if row.kind == activity.CALL else 'Below'} {picture.rounded(needs.even)} to Break Even"
    return f"{row.ticker} {must} {'Rise' if needs.move > 0 else 'Fall'} {abs(needs.move):.0%} to Break Even"


def _story(row, needs, newest):
    """What one contract cost and how its buyer ends up. The rest stands below, in the picture and the details."""
    over, calls = row.ends <= newest, row.kind == activity.CALL
    gain, lose = ("above", "below") if calls else ("below", "above")
    gains, loses = ("gained", "lost") if over else ("gains", "loses")
    return f"One contract ({activity.SHARES} shares) cost about {_dollars(row.price * activity.SHARES)}. A buyer who {'held' if over else 'holds'} it to the end {gains} {gain} {picture.rounded(needs.even)}, {loses} everything {lose} {_dollars(row.strike)} and a part in between."


def _next_results(row, newest, results):
    """The day of the company's next results, if the contract is still open then. They often move a share a lot."""
    if results is None or not newest < f"{results[0]:%Y-%m-%d}" <= row.ends:
        return ""
    return f"Next company results {WIDE.format('expected ') + 'around' if results[1] else 'due on'} {results[0]:%B} {results[0].day}{WIDE.format(', before this contract ends')}."


def _results():
    """{ticker: (the day of a company's next results, whether that day is only expected)}"""
    stocks = data.scan_table()
    if "nextEarnings" not in stocks:
        return {}
    days = pd.to_datetime(stocks["nextEarnings"], errors="coerce")
    guess = stocks["nextEarningsIsEstimate"].astype(str).str.lower().ne("false") if "nextEarningsIsEstimate" in stocks else [True] * len(stocks)
    return {ticker: (day, expected) for ticker, day, expected in zip(stocks["ticker"], days, guess) if pd.notna(day)}


def _payouts():
    """What each stock and fund pays its owners in a year, as a part of its price."""
    stocks, funds = data.scan_table(), data.load("fund_list")
    return {**dict(zip(funds["ticker"], funds["yield"].fillna(0))), **dict(zip(stocks["ticker"], stocks["dividendYield"].fillna(0)))}


def _moves(amount):
    """+$48 or \u2212$13, with cents below ten dollars. An amount that rounds to nothing has no sign."""
    text = f"{abs(amount):,.0f}" if abs(amount) >= 9.995 else f"{abs(amount):.2f}"
    return f"${text}" if not float(text.replace(",", "")) else f"{'+' if amount > 0 else MINUS}${text}"


def _details(row, rates, payouts, at_most, drawn=True):
    """The contract in one row, what moves its price, what its score is made of, and one note for all of it."""
    known = greeks.estimate(row.kind, row.share, row.strike, row.days, row.price, greeks.rate_for(rates, row.days), payouts.get(row.ticker, 0))
    contract = [(_dollars(row.strike), "Strike Price"), (_date(row.ends), "End Date"), (_dollars(row.price), "Price a Share"), (f"{row.volume:,.0f}", "Volume")]
    if pd.notna(row.open):
        contract.append((f"{'Up to ' if at_most and row.open else ''}{row.open:,.0f}", "Open Interest"))
    moves = [
        (f"{known.swing:.0%}", "Implied Volatility", "Yearly swing"),
        (_moves(known.delta * activity.SHARES), "Delta", "If share rises $1"),
        (_moves(known.theta * activity.SHARES), "Theta", "For each day"),
        (_moves(known.vega * activity.SHARES), "Vega", "Volatility up 1 point"),
    ] if known else []
    note = ("The areas are results, not chances. " if drawn else "") + ("Total paid and what moves the price are estimates." if known else "Total paid is an estimate.") + (" Open interest is the most it could be." if at_most and row.open else "")
    return ("<h4>The Contract</h4>" + _row_of(contract + [(_short(row.money), "Total Paid")]) + _points(row, at_most) + (f'<details class="oa-fold"><summary>What Moves the Price of One Contract</summary>{_row_of(moves)}</details>' if known else "")
            + f'<p class="oa-note">{note}</p>')


def _row_of(facts):
    """Figures side by side, each with its name, and with what it means where the name doesn't say it."""
    return '<dl class="oa-details">' + "".join(
        f'<div><dt>{title}</dt><dd class="oa-value">{value}</dd>{f"<dd>{meaning[0]}</dd>" if meaning else ""}</div>' for value, title, *meaning in facts) + "</dl>"


def _reasons(row, at_most):
    """What gave a contract its score, in plain words, each with its points and the most it can get."""
    times, money, days, away = activity.TIMES_STEPS, activity.MONEY_STEPS, activity.DAYS_STEPS, activity.AWAY_STEPS
    ahead = (row.away > 0) == (row.kind == activity.CALL) and f"{abs(row.away):.0%}" != "0%"
    return [
        ("None were open before that day" if pd.isna(row.times) else f"{WIDE.format('Traded ')}{'at least ' if at_most else ''}{f'{row.times:,.0f}' if row.times >= CROWDED else _multiple(row.times).removesuffix(MULTIPLY)} times what was open{WIDE.format(' before')}", row.times_points, times),
        (f"About {_short(row.money)} paid in one day", row.money_points, money),
        (f"{row.days:,} {'day' if row.days == 1 else 'days'} left", row.days_points, days),
        (f"{WIDE.format('The share was ')}{'' if row.away_points else 'only '}{abs(row.away):.0%} away from the strike price" if ahead else f"{WIDE.format('The share had ')}already reached the strike price", row.away_points, away),
    ]


def _points(row, at_most):
    return f'<h4>Why It Scores {row.score:.1f} of {activity.MOST_POINTS}</h4><dl class="oa-reasons">' + "".join(
        f"<div><dt>{reason}</dt><dd><b>{points}</b> of {len(steps)}</dd></div>" for reason, points, steps in _reasons(row, at_most)) + (f"<div><dt>How far it went past these steps</dt><dd><b>+{f'{row.past:.1f}'[1:]}</b></dd></div>" if row.past else "") + "</dl>"


def _multiple(times):
    """How many traded for each contract that was open, in a few letters. Beyond a hundred it says only that hardly any were open."""
    if pd.isna(times):
        return "All New"
    return f"{CROWDED}+{MULTIPLY}" if times >= CROWDED else f"{math.floor(times * 10) / 10 if times < 10 else math.floor(times):g}{MULTIPLY}"


def _per_one(times, at_most):
    """The same for the list: 83 contracts traded for each one that existed, or 83+ if it can have been more."""
    text = _multiple(times).removesuffix(MULTIPLY)
    return f"{text}+" if at_most and pd.notna(times) and times < CROWDED else text


def _ends(row, soon, newest):
    """When a contract ends, for its line in the list. Its details have the whole date."""
    if row.ends <= newest:
        return f"ended {picture.day_name(row.ends, False)}"
    return WIDE.format("ends ") + (f'in {row.days:,} {"day" if row.days == 1 else "days"}' if soon else f"{pd.Timestamp(row.ends):%b %Y}")


def _draw_most_unusual(table, kind, day, rebuilt, at_most, soon, newest, rates):
    one = kind.lower()[:-1]
    first = (scoring.soonest_first(table, newest) if soon else scoring.highest_first(table)).drop_duplicates("ticker").head(TOP)
    title, note = "Most Unusual Contracts", "A high score doesn't mean a likely gain. Bars show the money paid."
    if soon:
        title, note = "Unusual Contracts Ending Within a Week", f'One per {one}, soonest to end first.<br><b>These can lose everything in days.</b>'
    with blocks.block("option_top", title, note):
        known, payouts, results, closes, lines = _known(), _payouts(), _results(), _closes(list(first["ticker"])), []
        most = first["money"].max()
        for number, row in enumerate(first.itertuples()):
            needs, lesson = picture.needs(row), "long-call" if row.kind == activity.CALL else "long-put"
            drawn = picture.draw(row, closes.get(row.ticker), day)
            ends, told = _ends(row, soon, newest), _next_results(row, newest, results.get(row.ticker))
            lines.append(
                f'<li><details name="oa-contract"{"" if number else ' class="oa-first" open'}><summary class="oa-line">{_named(row.ticker, row.company, known)}'
                f'<p class="oa-what"><b class="oa-{row.kind.lower()}">{_dollars(row.strike)} {row.kind}</b> <span>{ends}</span></p><span class="oa-even">{"0%" if _is_there(row, needs) else _signed(needs.move)}</span>'
                f'<span class="oa-times">{_per_one(row.times, at_most)}</span><b class="oa-paid">{_short(row.money)}</b><b class="oa-score">{row.score:.1f}</b><span class="oa-bar oa-bar-{row.kind.lower()}"><i style="width:{max(row.money / most, .01):.1%}"></i></span></summary>'
                f'<div class="oa-open{"" if drawn else " no-picture"}"><h3>{html.escape(_title(row, needs, newest))}</h3><p>{html.escape(_story(row, needs, newest))}</p>{f'<p class="oa-results">{told}</p>' if told else ""}{drawn}{_details(row, rates, payouts, at_most, bool(drawn))}'
                f'<p class="oa-more"><a href="options?strategy={lesson}" target="_self">How Buying a {row.kind} Works</a></p></div></details></li>')
        st.html(f'<div class="oa-heads" aria-hidden="true"><span>Contract</span><span>To\u00a0Break Even</span><span>Traded per Existing\u00a0One</span><span>Paid</span><span>Score of {activity.MOST_POINTS}</span></div><ol class="oa-top">{"".join(lines)}</ol>')
        st.html(f'<p class="oa-record">{"<b>A high score doesn't mean a likely gain.</b> " if soon else ""}Whether unusual contracts pay off isn\'t known yet. We have kept count since December 24, 2026, and will publish the result, good or bad, in late April 2027 at the earliest.{f" {REBUILT}" if rebuilt else ""}</p>')
        blocks.words(SCORE, "How the Score Works")
        _draw_limits()


def _signed(change, digits=0):
    """+14.2% or \u22124%. A change that rounds to nothing has no sign."""
    text = f"{abs(change):.{digits}%}"
    return text if not float(text[:-1]) else f"{'+' if change > 0 else MINUS}{text}"


def _listed(name, lines):
    """The first lines of a list, and the rest behind a button."""
    whole = lambda rows: f'<ol class="{name}">{"".join(rows)}</ol>'
    rest = f'<details class="oa-rest"><summary><span>Show All {len(lines)}</span><span>Show Fewer</span></summary>{whole(lines[NEXT:])}</details>' if lines[NEXT:] else ""
    return whole(lines[:NEXT]) + rest


def _spread(changes):
    """A bar for each contract, the best first, with the best and the worst written out."""
    changes = changes.fillna(0).sort_values(ascending=False)
    most = max(changes.abs().max(), .01)
    bars = "".join(f'<i class="{"up" if change > 0 else "dn" if change < 0 else "no"}" style="height:{max(min(abs(change) / most, 1) * 50, 1):.1f}%"></i>' for change in changes)
    return f'<div class="oa-spread" aria-hidden="true"><div>{bars}</div><p><span>Best {_signed(changes.iloc[0])}</span><span>Worst {_signed(changes.iloc[-1])}</span></p></div>'


def _draw_next(sessions, chosen, kind, side, soon):
    """What became of a day's most unusual contracts. All of them are counted, and the losers are listed with the rest."""
    day = activity.day_to_follow(sessions, chosen)
    table = _pick(activity.what_next(sessions[day]), kind, side, soon) if day else pd.DataFrame()
    if table.empty:
        return
    one, known, lines = kind.lower()[:-1], _known(), []
    rose, fell = int(table["change"].gt(0).sum()), int(table["change"].lt(0).sum())
    for row in table.itertuples():
        still = pd.isna(row.change)
        way = "" if still or not row.change else "up" if row.change > 0 else "dn"
        lines.append(
            f'<li>{_named(row.ticker, row.company, known)}<p class="oa-what"><b>{_dollars(row.strike)} {row.kind}</b> <span>Ends {_date(row.ends)}</span></p>'
            f'<p class="oa-what oa-from"><b>{_dollars(row.price)}{"" if still else f" to {_dollars(row.now)}"}</b> <span>{"Not Traded Since" if still else f"Last Traded {pd.Timestamp(row.traded):%b} {pd.Timestamp(row.traded).day}"}</span></p>'
            f'<p class="oa-end"><b>{_signed(row.share_change, 1)}</b><span>{kind[:-1]}</span></p><p class="oa-end"><b class="{way}">{"0%" if still else _signed(row.change)}</b><span>Contract</span></p></li>')
    left = len(table) - rose - fell
    with blocks.block("option_next", "What Happened Next", f"{_long_day(day)}'s most unusual contracts since then, losers included."):
        st.html(
            f'{_spread(table["change"])}<p class="oa-count"><b class="up">{rose} Rose</b> and <b class="dn">{fell} Fell</b> of the {len(table)} contracts, one for each {one}.{f" The other {left} kept their price or didn't trade again." if left else ""} A high score means unusual, not profitable.</p>'
            f'{_listed("oa-next", lines)}')


def _draw_stocks(table, kind):
    found = activity.by_ticker(table)
    calls = table.loc[table["kind"].eq(activity.CALL), "money"].sum() / table["money"].sum()
    with blocks.block("option_stocks", f"Totals by {kind[:-1]}", f"All unusual contracts of each {kind.lower()[:-1]} together, most money first."):
        st.markdown(f"**{calls:.0%} of the money went into calls and {1 - calls:.0%} into puts,** across {len(found):,} {kind.lower() if len(found) != 1 else kind.lower()[:-1]}.")
        known, lines = _known(), []
        for ticker, row in found.iterrows():
            part = row[activity.CALL] / row["money"]
            sides = "".join(f'<span class="oa-{side}">{share:.0%} {side.title()}s</span>' for side, share in (("call", part), ("put", 1 - part)))
            lines.append(f'<li>{_named(ticker, row["company"], known)}<b class="oa-money">{countries.money(row["money"])}</b><div class="oa-split"><i style="width: {part:.1%}"></i></div><p>{sides}</p></li>')
        st.html(_listed("oa-stocks", lines))


def _draw_contracts(table, kind, at_most, soon, newest):
    with blocks.block("option_contracts", "Every Contract Ending Within a Week" if soon else "Every Unusual Contract", f"{'Soonest to end' if soon else 'Highest scores'} first. A ticker opens the stock's page."):
        names = table.drop_duplicates("ticker").set_index("ticker")["company"]
        ticker = st.selectbox(
            "Stock", names.index, index=None, format_func=lambda ticker: f"{ticker}, {names.get(ticker, '')}", key=f"oa_ticker_{kind}",
            placeholder="Show one stock" if kind == SHARES else "Show one fund", label_visibility="collapsed")
        if ticker:
            table = table[table["ticker"].eq(ticker)]
        table = scoring.soonest_first(table, newest) if soon else scoring.highest_first(table)
        everything = st.session_state.get("oa_all", False)
        listed = table if everything else table.head(FIRST)
        # What says most comes first, as a phone shows only that without a swipe
        shown = pd.DataFrame({
            "Ticker": listed["ticker"].to_numpy(), "Contract": [f"{_dollars(strike)} {kind}" for strike, kind in zip(listed["strike"], listed["kind"])], "Paid ($)": listed["money"].to_numpy(),
            "Score": listed["score"].to_numpy(), "Ends": pd.to_datetime(listed["ends"]).to_numpy(), "Traded": listed["volume"].to_numpy(), "Open Before": listed["open"].to_numpy(),
            "Times": (listed["times"] * 10 // 1 / 10 if at_most else listed["times"].round(1)).to_numpy(), "Strike vs. Share": listed["away"].to_numpy() * 100, "Price": listed["price"].to_numpy(),
        })
        if at_most:
            shown = shown.rename(columns={"Open Before": "Open, at Most", "Times": "Times, at Least"})
        if listed["after"].any():
            shown.insert(5, "Next Morning", listed["after"].to_numpy())
        _draw_table(shown, f"oa_contracts_{len(listed)}", {
            "Contract": st.column_config.TextColumn(help="The strike, at which the option lets its owner buy or sell the share. A call gains if the share rises, a put if it falls"),
            "Ends": st.column_config.DateColumn(format="MMM D, YYYY"), "Paid ($)": MONEY, "Score": st.column_config.NumberColumn(format="%.1f", help=f"How rare the trade was, out of {activity.MOST_POINTS}. It says nothing about a profit"), "Traded": st.column_config.NumberColumn(format="localized", help="Contracts traded that day"),
            "Open Before": st.column_config.NumberColumn(format="localized", help="Contracts open before the day began"), "Times": st.column_config.NumberColumn(format="localized", help="Traded divided by open before. Empty if none were open"),
            "Strike vs. Share": st.column_config.NumberColumn(format="%+.1f%%", help="How far the strike is above or below the share's price"), "Price": st.column_config.NumberColumn(format="$%,.2f", help="The option's last price, for one share"),
            "Open, at Most": st.column_config.NumberColumn(format="localized", help="No more than this can have been open before the day began"),
            "Times, at Least": st.column_config.NumberColumn(format="localized", help="Traded divided by the most that can have been open. Empty if none can have been open"),
            "Next Morning": st.column_config.TextColumn(help="Whether the contracts were still open the morning after. Empty if we can't tell"),
        }, 8)
        if len(table) > FIRST:
            if everything:
                st.button(f"Show the Top {FIRST}", on_click=_show_all, args=(False,), key="oa_less")
            else:
                st.button(f"Show All {len(table):,}", on_click=_show_all, args=(True,), key="oa_more")


def _show_all(everything):
    st.session_state["oa_all"] = everything


def _draw_limits():
    blocks.words([
        ("Call", "An option that gains if the share rises"),
        ("Put", "An option that gains if the share falls"),
        ("Volume and Open Interest", "How many contracts traded that day, and how many existed before it"),
        ("Implied Volatility", "How much the share would have to swing in a year to make the contract's price fair. A high number means an expensive contract. It says nothing about up or down"),
        ("Delta, Theta and Vega", "What one contract gains or loses if the share gains $1, with each day that passes, and if implied volatility gains one point. They change all the time, so they hold for small moves only"),
        ("Who Bet on What", "Every trade has a buyer and a seller, and the data doesn't say who started it. Many calls can mean that people expect a rise, or that owners sell calls to earn money"),
        ("Half of a Trade", "A large trade is often one part of a bigger plan, such as insurance for shares someone owns. The other part doesn't show"),
        ("Contracts That End Soon", "They are new every week, so more of them trade than were open almost every time. The ones that end later are the rarer sight"),
        ("It Is Not Advice", "Unusual activity is a reason to look closer, not to buy. Whoever buys an option can lose everything they paid"),
    ], "What This Can and Can't Tell You")


def _days():
    """The saved days by name, newest first, and when they were collected."""
    book = _live().current()
    return ({session["day"]: session for session in book["sessions"]}, book["taken"]) if book else ({}, "")


def saved_days():
    return list(_days()[0].values())


def draw_style(c):
    down = market_board.FALLING["light" if c["surface"] == "#ffffff" else "dark"]
    st.html(f"""
<style>
.oa-top, .oa-stocks, .oa-next {{list-style: none; margin: 0; padding: 0 !important;}} /* Streamlit indents every list */
:is(.oa-top, .oa-stocks, .oa-next) > li {{margin: 0 !important; padding: 0; border-top: 1px solid {c["line"]};}}
:is(.oa-stocks, .oa-next) > li {{padding: .75rem 0; display: grid; align-items: center; column-gap: 1.2rem;}}
:is(.oa-top, .oa-stocks, .oa-next) p {{margin: 0;}}
.oa-name {{display: flex; align-items: baseline; gap: .5rem; min-width: 0; color: {c["ink"]} !important; text-decoration: none !important; font-size: var(--text);}}
.oa-name b {{font-weight: 600;}}
.oa-name span {{color: {c["muted"]}; font-size: var(--table); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
a.oa-name:is(:hover, :focus-visible) b {{text-decoration: underline;}}
.oa-call {{color: {c["call"]};}} .oa-put {{color: {c["put"]};}}
.oa-what {{font-size: var(--table);}} .oa-what b {{font-weight: 600;}} .oa-what span {{color: {c["muted"]};}}

/* The list, whose open contract stands beside it, or below its line on a phone */
.oa-top .oa-line, .oa-heads {{display: grid; grid-template-columns: minmax(0, 1fr) var(--cols); gap: .1rem .6rem; --cols: 3.4rem 4.7rem 3.7rem 2.5rem;}}
.oa-top .oa-line {{list-style: none; cursor: pointer; align-items: center; padding: .6rem; border-radius: 10px; font-variant-numeric: tabular-nums;}}
.oa-top .oa-line::-webkit-details-marker {{display: none;}}
@media (hover: hover) {{.oa-top .oa-line:hover {{background: {c["stripe"]};}}}} .oa-top .oa-line:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: -2px;}}
.oa-top details[open] > .oa-line {{background: {c["tint"]};}}
.oa-top .oa-line .oa-name {{justify-self: start; max-width: 100%;}}
.oa-top .oa-line > :is(.oa-even, .oa-times, .oa-paid, .oa-score) {{grid-row: 1 / span 2; text-align: right; white-space: nowrap; font-size: var(--text);}} .oa-top .oa-line > .oa-even {{grid-column: 2;}} .oa-top .oa-line > .oa-times {{grid-column: 3;}} .oa-top .oa-line > .oa-paid {{grid-column: 4; font-weight: 500;}} .oa-top .oa-line > .oa-score {{grid-column: 5; font-weight: 600;}}
.oa-top .oa-line > .oa-name {{grid-area: 1 / 1; align-self: end;}} .oa-top .oa-line > .oa-what {{grid-area: 2 / 1; align-self: start;}}
.oa-top .oa-what b {{display: inline-block; padding: .1rem .5rem; border-radius: 6px; color: {c["on_tag"]}; line-height: 1.4;}} .oa-top .oa-call {{background: {c["tag_call"]};}} .oa-top .oa-put {{background: {c["tag_put"]};}}
.oa-top .oa-line > .oa-bar {{grid-area: 3 / 1 / 4 / -1; height: 6px; margin-top: .35rem;}} .oa-bar i {{display: block; height: 100%; border-radius: 3px;}} .oa-bar-call i {{background: {c["call"]};}} .oa-bar-put i {{background: {c["put"]};}}
.oa-heads {{color: {c["muted"]}; font-size: var(--small); padding: 0 .6rem .4rem; line-height: 1.3; align-items: end;}} .oa-heads span + span {{text-align: right;}}
.st-key-block_option_top .words {{margin: 0 !important; padding: 0 !important;}}
.oa-record {{margin: 1rem 0 0 !important; padding: 1.1rem 0 0 !important; border-top: 1px solid {c["line"]}; font-size: var(--text); line-height: 1.5; color: {c["muted"]};}} .oa-record b {{color: {c["ink"]}; font-weight: 600;}}

.oa-open {{display: flex; flex-direction: column; gap: .5rem;}} .oa-results {{font-size: var(--table);}}
.oa-open h3 {{font-size: var(--block-title); font-weight: 600; line-height: 1.3; margin: 0; padding: 0; color: {c["ink"]};}}
.oa-open > p {{color: {c["muted"]}; line-height: 1.5;}}
.oa-open h4 {{font-size: var(--text); font-weight: 600; margin: .9rem 0 0; padding: 0; color: {c["ink"]};}}
.oa-details {{display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 1px; background: {c["line"]}; border: 1px solid {c["line"]}; border-radius: 8px; overflow: hidden; margin: 0; padding: 0 !important; font-variant-numeric: tabular-nums;}}
.oa-details div {{display: flex; flex-direction: column; gap: .1rem; padding: .5rem .6rem; background: {c["surface"]};}} .oa-details dt {{font-size: var(--small); font-weight: 400; color: {c["muted"]}; line-height: 1.35;}}
.oa-details dd {{margin: 0 !important; font-size: var(--small); line-height: 1.35; color: {c["muted"]};}} .oa-details .oa-value {{font-size: var(--text); font-weight: 600; white-space: nowrap; color: {c["ink"]};}}
.oa-open > .oa-note {{margin-top: .6rem; font-size: var(--small); line-height: 1.4;}}
.oa-fold {{margin-top: .5rem;}} .oa-fold summary {{font-size: var(--text); font-weight: 600; color: {c["ink"]}; cursor: pointer; padding: .7rem 0;}} .oa-fold summary:focus-visible {{outline: 2px solid {c["accent"]}; outline-offset: 2px;}} /* for those who know options */
.oa-reasons {{margin: 0; padding: 0 !important; border: 1px solid {c["line"]}; border-radius: 8px; font-size: var(--table); font-variant-numeric: tabular-nums;}}
.oa-reasons div {{display: flex; justify-content: space-between; gap: 1rem; padding: .35rem .6rem;}} .oa-reasons div + div {{border-top: 1px solid {c["line"]};}}
.oa-reasons dt {{font-weight: 400; color: {c["ink"]};}} .oa-reasons dd {{margin: 0 !important; white-space: nowrap; color: {c["muted"]};}} .oa-reasons b {{color: {c["ink"]}; font-weight: 600;}}
.oa-open > .oa-more {{margin-top: .4rem;}} .oa-more a {{color: {c["accent"]}; font-weight: 500; text-underline-offset: 3px;}}
{option_map.styles(c)}
.om {{margin-bottom: 0;}}
{picture.style(c)}
@media (min-width: 1201px) {{.oa-details:has(:nth-child(5)) {{grid-auto-columns: auto;}} .oa-details:has(:nth-child(5)) div {{padding: .5rem .45rem;}}}}
@media (max-width: 1200px) {{.oa-details:has(:nth-child(5)) {{grid-auto-flow: row; grid-template-columns: 1fr auto 1fr;}}}}
@media (max-width: 600px) {{ /* a line for each, which takes less room than two by two and leaves its meaning beside it */
  .oa-details:not(:has(:nth-child(5))) {{grid-auto-flow: row;}} .oa-details:not(:has(:nth-child(5))) div {{display: grid; grid-template-columns: auto 1fr auto; align-items: baseline; column-gap: .5rem; padding: .35rem .6rem;}}
  .oa-details:not(:has(:nth-child(5))) dt {{font-size: var(--table); color: {c["ink"]};}} .oa-details:not(:has(:nth-child(5))) .oa-value {{grid-area: 1 / 3;}}
}}
@media (min-width: 1001px) {{
  .st-key-block_option_top {{position: relative; --pane: 59.6rem; --row: 5.2rem;}} .st-key-block_option_top :is([data-testid="stElementContainer"], [data-testid="stHtml"], .stHtml, .stElementContainer) {{position: static;}}
  .st-key-block_option_top .block-head, .oa-heads {{width: calc(47% - 1.6rem);}}
  .oa-top {{min-height: calc(var(--pane) - 7.6rem); display: flex; flex-direction: column; padding-right: calc(53% + 1.6rem) !important;}}
  .oa-top > li {{flex: 0 1 var(--row);}} .oa-open > * {{flex-shrink: 0;}} .oa-top .oa-line {{min-height: calc(var(--row) - 1px); box-sizing: border-box; align-content: center;}} /* not in percent, which Safari leaves out here */
  .oa-top > li:first-child {{border-top: 0;}} .oa-heads {{box-sizing: border-box;}}
  .oa-top details[open] > .oa-line {{pointer-events: none;}} .oa-top details[open] > .oa-line a {{pointer-events: auto;}} /* one always stays open here */
  .oa-open {{position: absolute; top: 1.5rem; height: var(--pane); right: 1.5rem; width: calc((100% - 3rem) * .53); box-sizing: border-box; padding-left: 1.6rem; border-left: 1px solid {c["line"]}; background: {c["surface"]};}}
  .oa-open .op-pic {{flex: 1; margin-top: 1.5rem;}}
}}
@media (min-width: 1001px) and (max-width: 1279px) {{.st-key-block_option_top {{--pane: 67.2rem; --row: 5.7rem;}}}}
@media (max-width: 1000px) {{
  .oa-top .oa-line, .oa-heads {{--cols: 3.3rem 3.5rem 2rem; column-gap: .5rem;}} .oa-top .oa-line {{margin: 0 -.6rem; padding-right: 1.55rem; position: relative;}} .oa-heads {{padding: 0 .95rem .4rem 0;}}
  .oa-first[open]:not(.oa-seen) .oa-open {{display: none;}} .oa-top .oa-first[open]:not(.oa-seen) > .oa-line {{background: none;}} /* a phone starts with the list: visitor_tools/options.js opens the first one */
  .oa-top .oa-line::after {{content: ""; position: absolute; right: .7rem; top: 2.75rem; width: .45rem; height: .45rem; border: solid {c["soft"]}; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg);}} .oa-top details[open]:not(.oa-first:not(.oa-seen)) > .oa-line::after {{top: 3rem; transform: rotate(225deg);}}
  .oa-top .oa-what {{line-height: 1.35; font-size: var(--small);}} .oa-top .oa-what > span {{white-space: nowrap;}} .oa-top .oa-line > :is(.oa-even, .oa-times, .oa-paid) {{font-size: var(--table); letter-spacing: -.01em;}}
  .oa-open {{padding: .8rem 0 1.2rem;}} .oa-record {{margin-top: 0 !important;}} :is(.oa-wide, .oa-top .oa-times, .oa-heads > :nth-child(3)) {{display: none;}} .oa-top .oa-line > .oa-paid {{grid-column: 3;}} .oa-top .oa-line > .oa-score {{grid-column: 4;}} .oa-top .oa-line {{row-gap: .1rem;}} .oa-reasons dt::first-letter {{text-transform: uppercase;}}
  .oa-top .oa-line > .oa-name {{grid-area: 1 / 1 / 2 / -1;}} .oa-top .oa-line > :is(.oa-even, .oa-paid, .oa-score) {{grid-row: 2; line-height: 1.35;}} .oa-top .oa-line > .oa-what {{align-self: center;}} /* the name has a line of its own, as wide as the list */
}}
@media (max-width: 380px) {{.oa-top .oa-name {{gap: .3rem;}}}}

.oa-spread > div {{display: flex; gap: 2px; height: 6rem; margin: .3rem 0 0; background: linear-gradient({c["line"]}, {c["line"]}) 0 50% / 100% 1px no-repeat;}}
.oa-spread i {{flex: 1; max-width: 26px; border-radius: 2px; background: {c["faded"]}; align-self: flex-start; margin-top: 3rem;}}
.oa-spread i.up {{background: {c["up"]}; align-self: flex-end; margin: 0 0 3rem;}} .oa-spread i.dn {{background: {down};}}
.oa-spread p {{display: flex; justify-content: space-between; color: {c["muted"]}; font-size: var(--small);}}
.oa-count {{margin: .7rem 0 .9rem !important;}}
:is(.oa-count, .oa-end) b {{font-weight: 600;}} :is(.oa-count, .oa-end) b.up {{color: {c["up"]};}} :is(.oa-count, .oa-end) b.dn {{color: {down};}}
.oa-next > li {{grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) minmax(0, 1.2fr) 5rem 5rem;}}
.oa-next .oa-what b {{display: block;}}
.oa-end {{text-align: right; font-size: var(--text); font-variant-numeric: tabular-nums;}}
.oa-end span {{display: block; color: {c["muted"]}; font-size: var(--small);}}
.oa-rest summary {{display: inline-block; list-style: none; cursor: pointer; color: {c["ink"]}; border: 1px solid {c["edge"]}; font-weight: 500; border-radius: .6rem; padding: .5rem 1rem; margin-top: .5rem;}}
.oa-rest summary:hover {{border-color: {c["accent"]};}}
.oa-rest summary::-webkit-details-marker {{display: none;}}
.oa-rest:not([open]) summary span + span, .oa-rest[open] summary span:first-child {{display: none;}}
.oa-rest[open] {{display: flex; flex-direction: column;}}
.oa-stocks > li {{grid-template-columns: minmax(0, 1.4fr) 5rem minmax(0, 1.6fr) 12rem;}}
.oa-money {{font-size: var(--table); font-weight: 600; text-align: right; font-variant-numeric: tabular-nums;}}
.oa-split {{height: 8px; border-radius: 4px; background: {c["put"]}; overflow: hidden;}}
.oa-split i {{display: block; height: 100%; background: {c["call"]}; border-right: 2px solid {c["surface"]};}}
.oa-stocks p {{display: flex; justify-content: space-between; font-size: var(--table);}}
@media (max-width: 900px) {{
  .oa-next > li {{grid-template-columns: minmax(0, 1fr) auto 3.8rem; gap: .15rem .8rem;}}
  .oa-next .oa-name {{grid-area: 1 / 1;}} .oa-next .oa-what {{grid-column: 1 / -1; grid-row: 2;}} .oa-next .oa-from {{grid-row: 3;}} .oa-next .oa-end {{grid-row: 1;}}
  .oa-next .oa-what b {{display: inline; margin-right: .3rem;}}
  .oa-stocks > li {{grid-template-columns: minmax(0, 1fr) auto; row-gap: .45rem;}}
  .oa-stocks > li {{position: relative; padding: .6rem 0;}} .oa-stocks p {{grid-column: 1 / -1; line-height: 1.3;}} .oa-split {{position: absolute; left: 6.2rem; right: 5.6rem; bottom: 1rem;}}
}}

/* One row of small choices, which swipes on a phone */
.st-key-oa_choices {{gap: .5rem;}}
.st-key-oa_choices [data-testid="stButtonGroup"] > div {{flex-wrap: nowrap; gap: .4rem;}}
.st-key-oa_choices [data-testid="stButtonGroup"] button {{flex: 0 0 auto; border: 1px solid {c["line"]} !important; border-radius: 99px !important; min-height: 2.3rem; padding: .3rem .9rem; margin: 0 !important; background: {c["surface"]};}}
.st-key-oa_choices [data-testid="stButtonGroup"] button p {{white-space: nowrap; font-weight: 500;}}
.st-key-oa_choices [data-testid="stButtonGroup"] button:is([aria-checked="true"], [data-testid*="Active"]) {{background: {c["tint"]} !important; border-color: {c["accent"]} !important;}}
.st-key-oa_choices [data-testid="stButtonGroup"] button:is([aria-checked="true"], [data-testid*="Active"]) p {{color: {c["accent"]};}}
.st-key-oa_choices > :nth-child(n+3) {{border-left: 1px solid {c["edge"]}; padding-left: .7rem; margin-left: .2rem;}} /* between the choices of one kind and the next */
.st-key-oa_choices :is([data-baseweb="select"] > div, select) {{border-radius: 99px; background-color: {c["surface"]}; border: 1px solid {c["line"]}; font-weight: 500;}}
@media (max-width: 640px) {{
  .st-key-oa_choices > * {{flex: 0 0 auto !important;}} .st-key-oa_choices [data-testid="stButtonGroup"] button {{min-height: 2.75rem; padding: .3rem .8rem;}}
  .st-key-oa_choices > :nth-child(1) {{width: 6.6rem !important;}} .st-key-oa_choices > :nth-child(n+3) {{border: 0; padding: 0; margin: 0;}} .st-key-oa_choices {{flex-wrap: wrap !important; gap: .4rem .35rem;}} .st-key-oa_choices > :nth-child(2) {{margin-right: 2rem !important;}} /* two rows: the day and the direction, then the kind */ .st-key-oa_choices [data-testid="stButtonGroup"] > div {{gap: .35rem;}}
  .st-key-oa_choices select {{height: 2.75rem;}}
}}
@media (max-width: 640px) {{.st-key-block_option_contracts [data-testid="stDataFrame"] {{max-height: 326px;}}}}
@media (max-width: 380px) {{
  .st-key-oa_choices [data-testid="stButtonGroup"] button {{padding: .3rem .6rem;}}
}}
</style>
""")


def draw_choices():
    """The date and the filters."""
    sessions, _ = _days()
    if not sessions:
        return
    if st.session_state.get("oa_day") not in sessions:
        st.session_state.pop("oa_day", None)
    with st.container(horizontal=True, vertical_alignment="center", key="oa_choices"):
        st.selectbox("Date", list(sessions), format_func=lambda day: f"{pd.Timestamp(day):%b} {pd.Timestamp(day).day}", key="oa_day", label_visibility="collapsed", width=115, filter_mode=None)
        st.segmented_control("Calls or Puts", ["Both", "Calls", "Puts"], default="Both", required=True, format_func=lambda side: "All" if side == "Both" else side, key="oa_side", label_visibility="collapsed")
        st.segmented_control("Kind", [SHARES, FUNDS], default=SHARES, required=True, key="oa_kind", label_visibility="collapsed")
        st.pills("End Date", [SOON], key="oa_ends", label_visibility="collapsed")


def draw_unusual_options():
    """What the choices leave. options_view.py draws the title and the choices above it."""
    sessions, taken = _days()
    if not sessions:
        with blocks.block("option_none"):
            st.info("The first day appears here once the next trading day opens, at 9:30 AM New York time.")
        return
    state = st.session_state
    day, kind = state.get("oa_day") or next(iter(sessions)), state.get("oa_kind") or SHARES
    rebuilt, at_most = sessions[day].get("rebuilt", False), activity.at_most(sessions[day])
    side, soon, newest = state.get("oa_side") or "Both", state.get("oa_ends") == SOON, max(max(sessions), f"{data.load('prices').index[-1]:%Y-%m-%d}")  # prices can be a day ahead
    table = _pick(_measure(taken, day, sessions[day]), kind, side, soon)
    if table.empty:
        with blocks.block("option_none"):
            st.info("We know of no contracts with these choices that ended within a week. Days that we put together later leave out those that have ended since." if soon and rebuilt else "Nothing unusual with these choices.")
        return
    if picture_of := option_map.map_html(table, _known(), f"{pd.Timestamp(day):%b %-d}", _short_name):
        st.html(picture_of)
    _draw_most_unusual(table, kind, day, rebuilt, at_most, soon, newest, sessions[day].get("rates", {}))

    def everything():
        _draw_next(sessions, day, kind, side, soon)
        _draw_stocks(table, kind)
        _draw_contracts(table, kind, at_most, soon, newest)
    members.part("options", "See What Happened to Earlier Ones", f"The most unusual contracts of the days before, losers included, and all {len(table):,} contracts of this day.", everything)
