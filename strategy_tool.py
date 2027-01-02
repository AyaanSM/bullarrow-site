"""The figures of the Strategies page for the finished site, visitor_tools/strategies.js. No Streamlit and no network.

    page_file(...)   every figure of the tabs Overview, Results, Holdings and Checks, which anybody may have
    lists(...)       the stocks of every strategy after the first few, and those that left: for people with an account (members.py)

Everything is worked out here from the saved tests, and the page only draws it.
"""

import backtest_engine as backtest
import baskets
import strategy_test

AMOUNT = 10_000
MARKET, NASDAQ, DOW = backtest.BENCHMARK, "QQQ", "DIA"
NAMES = {MARKET: "S&P 500", NASDAQ: "Nasdaq-100", DOW: "Dow Jones"}  # as the funds that follow them, so dividends count
HELD = (1, 3, 5)  # years somebody held it
SURE = 2  # from this t-statistic on, luck alone is unlikely. backtest_view.LUCK_LIMIT is the same


def _day(day):
    return None if day is None else f"{day:%Y-%m-%d}"


def _fall(values):
    fell = baskets.deepest_fall(values)
    return {"share": round(fell.share, 4), "top": _day(fell.top), "low": _day(fell.bottom), "back": _day(fell.back)}


def yearly(decade):
    """The return of every calendar year. The days before the first full year are left out, and the newest year may still be going on."""
    closes = decade.resample("YE").last()
    return closes.pct_change().iloc[1:].set_axis(closes.index.year[1:])


def newest(picks):
    """(the newest list, which of it are new, which of the list before are gone, the day it was made)"""
    days = sorted(picks)
    now, before = picks[days[-1]], picks[days[-2]] if len(days) > 1 else picks[days[-1]]
    return now, [one for one in now if one not in before], [one for one in before if one not in now], days[-1]


def _checks(row, market, numbers):
    return {"ok": [bool(row[check]) for check in strategy_test.CHECKS], "num": [numbers(row, market)[check] for check in strategy_test.CHECKS]}


def _live(values, names):
    """The live test: None before its first close, and what each is worth at the newest one."""
    if values is None or not len(values):
        return None
    return {"from": _day(values.index[0]), "day": _day(values.index[-1]), "days": len(values), "worth": {one: round(float(values[one].iloc[-1]), 2) for one in (*names, MARKET) if one in values}}


def page_file(record, markets, presets, words, buys, shown, about, numbers, trades, company, blends, named, live):
    """record is backtest_view.load_results(), markets the returns of the two indexes. words, buys, shown, about, company, numbers and trades say how things are called or counted. named is how
    many stocks everybody sees."""
    decade, metrics = record["decade"], record["metrics"]
    spy, years, tickers = metrics.loc[MARKET], yearly(decade), set()
    each, lines = {}, {}
    for name in [*presets, *NAMES]:
        own, values = name in presets, decade[name]
        row = metrics.loc[name] if own else markets.loc[name] if name in markets.index else None
        lines[name] = [round(value) for value in (values / values.iloc[0] * AMOUNT)]
        one = {"name": shown(name) if own else NAMES[name], "end": lines[name][-1], "fall": _fall(values), "years": [round(value, 4) for value in years[name]],
               "ret": None if row is None else [round(float(row[f"last{number}"]), 5) for number in strategy_test.LAST_YEARS]}
        if own:
            held, joined, left, _ = newest(record["holdings"][name])
            won = baskets.started(decade, name, HELD)
            one |= _checks(row, spy, numbers) | {
                "words": words[name], "buys": buys[name], "hold": held[:named], "count": len(held), "joined": len(joined), "new": [ticker for ticker in held[:named] if ticker in joined], "trades": trades(record["holdings"][name]),
                "often": [[int(count) for count in won.counts[number]] for number in HELD], "worst": round(won.worsts[HELD[0]], 4), "sure": bool(abs(row["tStatVsSPY"]) >= SURE)}
            tickers.update(held[:named])
        each[name] = one
    tested = [{"name": shown(name), "key": name if name in presets else None, "about": about(name), "cagr": round(float(metrics.at[name, "cagr"]), 5), "mix": len(blends.get(name, ())), **_checks(metrics.loc[name], spy, numbers)} for name in record["holdings"]]
    return {"days": [_day(day) for day in decade.index], "years": [int(year) for year in years.index], "periods": list(strategy_test.LAST_YEARS), "held": list(HELD), "own": list(presets), "lines": lines, "each": each, "tested": tested,
            "names": {ticker: company(ticker) for ticker in sorted(tickers)}, "picked": _day(max(max(record["holdings"][name]) for name in presets)), "live": _live(live, presets)}


def lists(record, presets, company):
    """What only people with an account get: {"each": {strategy: [its stocks, those that are new, those that left]}, "names": {ticker: company}}"""
    each = {name: list(newest(record["holdings"][name])[:3]) for name in presets}
    return {"each": each, "names": {ticker: company(ticker) for ticker in sorted({one for held, _, left in each.values() for one in (*held, *left)})}}
