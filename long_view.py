"""Has a company really grown? The Long Term tab of a US stock: growth a year over 5, 10 and 15 years, the worst year, and a sentence on top.

The figures are the whole fiscal years of filed_history.py. Growth from or to a loss, from next to nothing, or across the sale of a large
business can't be stated fairly and stays n/a. Past growth is only described, never drawn on into the future.
"""

import html

import numpy as np
import pandas as pd

import filed_history as history
import trend

SPANS = (5, 10, 15)
LEAST_YEARS = 6  # of sales or profit. With fewer there is no growth over 5 years
MOVED = 2, .25  # points, and a part of the old rate: growth that changed by less than either is about the same
JUMP = 3  # shares that rose or fell this many times in a year were split, swapped or first sold, which says nothing about growth
FEWER, MORE = -.10, .25  # changes of the number of shares that are worth a sentence


def figures(filed, bank):
    """{name: its yearly values by the day the year ended}, from the first year that can be compared with today."""
    rows = filed[filed["kind"].eq(history.YEAR)].sort_values("end", ignore_index=True)
    same = np.arange(len(rows)) >= history.comparable_from(rows)
    of = lambda values, kept: pd.Series(values.to_numpy(dtype=float), index=pd.DatetimeIndex(rows["end"])).where(kept)
    shares = rows["shares"].where(rows["shares"] > 0)
    turns = shares / shares.shift()
    jumps = np.flatnonzero(((turns >= JUMP) | (turns <= 1 / JUMP)).to_numpy())
    whole = np.arange(len(rows)) >= (jumps[-1] if len(jumps) else 0)
    out = {"Revenue": of(rows["sales"], same), "Net Income": of(rows["netIncome"], same)}
    if not bank:  # customers' money runs through a bank's cash flow
        out["Free Cash Flow"] = of(rows["operatingCash"] - rows["capitalSpending"], same)
    return out | {"Earnings per Share": of(rows["eps"], same & whole), "Shares": of(shares, whole)}


def _back(values, years):
    """The value so many years before the newest one, or NaN."""
    away = np.abs((values.index[-1] - values.index).days - 365.25 * years)
    return float(values.iloc[int(away.argmin())]) if len(values) and away.min() <= 25 else np.nan


def rate(name, values, years):
    """Growth a year over so many years, as a fraction."""
    least = 0 if name in ("Revenue", "Shares") else history.TINY * float(values.abs().median())
    grown = history.grew(_back(values, years), values.iloc[-1], least) if len(values) else np.nan
    return (1 + grown) ** (1 / years) - 1


def steps(values, most=SPANS[-1]):
    """The changes from one year to the next, of the newest years."""
    days = pd.Series(values.index, index=values.index).diff().dt.days
    return pd.DataFrame({"before": values.shift(), "now": values})[days.between(330, 400)].tail(most).dropna()


def _span(values):
    """The longest stretch that the sentence can speak of: 15 or 10 years, or else all there are."""
    known = values.dropna()
    if not len(known) or known.index[-1] != values.index[-1]:
        return 0
    whole = round((known.index[-1] - known.index[0]).days / 365.25)
    return next((years for years in (15, 10) if whole >= years and np.isfinite(_back(values, years))), whole)


def _moved(new, old):
    return 0 if abs(new - old) < max(MOVED[0], MOVED[1] * abs(old)) else 1 if new > old else -1


def _size(value):
    return f"{abs(value):.0f}%" if abs(value) >= .95 else "less than 1%"


def sentence(name, revenue):
    """(the answer, the figures behind it), or two empty texts where sales are too few, too small or missing in the newest year.

    The long run, the last 5 years and the last year are each compared with the one before, so that a good year doesn't hide slower
    growth, and slower growth doesn't hide a good year.
    """
    years = _span(revenue)
    if years < LEAST_YEARS - 1:
        return "", ""
    whole, five, one = (round(100 * rate("Revenue", revenue, count), 1) for count in (years, 5, 1))
    if not np.isfinite([whole, one]).all():
        return "", ""
    ask = f"Has {name} really grown?"
    short = years < 10 or not np.isfinite(five)  # the last 5 years are most of what there is
    start = "Yes." if whole >= 2 else "Barely." if whole > 0 else "No."
    newest = " It fell last year." if one < 0 else " It grew last year." if one >= .5 else " It stood still last year."
    if whole <= 0:
        said = f"Revenue is lower than {years} years ago{', though it grew over the last 5' if not short and five >= 2 else ''}.{newest}"
    elif short:
        last = _moved(one, whole)
        said = f"Revenue grew over {years} years, but fell last year." if one < 0 else f"Revenue grew over {years} years{'' if not last else ', and faster last year' if last > 0 else ', but more slowly last year'}."
    elif five < .5:
        said = f"Revenue grew over {years} years, but {'shrank' if five <= -.5 else 'stood still'} over the last 5.{newest}"
    else:
        change, last = _moved(five, whole), _moved(one, five)
        said = {0: "Growth has been about the same over the last 5 years", 1: "Growth got faster over the last 5 years", -1: "Growth slowed over the last 5 years"}[change]
        good = change >= 0
        said += (", but revenue fell last year" if good else ", and revenue fell last year") if one < 0 else "" if not last else \
            (", and picked up more last year" if change > 0 else ", and picked up last year" if good else ", but it picked up last year") if last > 0 else \
            (", but slowed last year" if good else ", and slowed more last year")
        said += "."
    parts = [(whole, f"a year over {years} years"), *([] if short else [(five, "a year over the last 5")]), (one, "in the last year")]
    grew = all(value > 0 for value, _ in parts)
    told = [f"{'' if grew and at else 'grew ' if value >= 0 else 'fell '}{_size(value)} {when}" for at, (value, when) in enumerate(parts)]
    return f"{ask} {start} {said}", f"Revenue {', '.join(told[:-1])}{',' if len(told) > 2 else ''} and {told[-1]}."


def more(known):
    """What revenue alone doesn't show: years with a loss, and what the number of shares did to each one's part."""
    out = []
    profit = known["Net Income"].dropna()
    losses = int((profit < 0).sum())
    if len(profit) >= LEAST_YEARS and losses:
        out.append(f"It made a loss in {'each' if losses == len(profit) else losses} of the {len(profit)} years that we can compare.")
    shares = known["Shares"]
    for years in (10, 5):
        change = shares.iloc[-1] / _back(shares, years) - 1 if len(shares) else np.nan
        if np.isfinite(change):
            if change <= FEWER:
                out.append(f"Its number of shares fell {-change:.0%} in {years} years, so each share gets a larger part of the profit.")
            elif change >= MORE:
                out.append(f"Its number of shares {f'rose {change:.0%}' if change < 1 else f'became {1 + change:.1f} times as large'} in {years} years, so each share gets a smaller part of the profit.")
            break
    return " ".join(out)


def _percent(value):
    if not np.isfinite(value):
        return "n/a"
    text = f"{abs(value) * 100:.{0 if abs(value) >= .9995 else 1}f}%"
    return f"−{text}" if value < 0 and text != "0.0%" else text


def lines(known):
    """[(name, {span: growth a year}, (what the worst year was, which), (years it fell, of how many), values)]"""
    out = []
    for name, values in known.items():
        changes = steps(values)
        if len(changes) < LEAST_YEARS - 1 or not np.isfinite(values.iloc[-1]):
            continue
        worst = "", ""
        if name != "Shares":  # fewer shares are no bad year
            lowest = changes["now"].idxmin()
            if changes.at[lowest, "now"] < 0:
                worst = "Loss", f"{lowest.year}"
            else:
                rates = changes["now"] / changes["before"].where(changes["before"] > 0) - 1
                if rates.notna().any() and rates.min() < 0:
                    worst = f"−{-rates.min() * 100:.{0 if rates.min() <= -.095 else 1}f}%", f"{rates.idxmin().year}"
        out.append((name, {years: rate(name, values, years) for years in SPANS}, worst, (int((changes["now"] < changes["before"]).sum()), len(changes)), values.tail(SPANS[-1] + 1)))
    return out


def page(company, filed, bank, every_year=""):
    """The tab as HTML, or an empty text for a company with too few years. One that sold a large part of its business gets the reason and its years. every_year is the table behind the button."""
    known = figures(filed, bank)
    found = lines(known)
    if not any(name in ("Revenue", "Net Income") for name, *_ in found):
        cut = filed["kind"].eq(history.YEAR).sum() >= LEAST_YEARS and history.comparable_from(filed[filed["kind"].eq(history.YEAR)].sort_values("end", ignore_index=True))
        return f'<p class="fs-head">How fast it grew over many years can\'t be stated fairly.</p><p class="fs-more">A later report changed its past sales by a lot, often because it sold a large part of its business. The years before and after that don\'t compare.</p>{every_year}' if cut and every_year else ""
    answer, behind = sentence(company, known["Revenue"])
    if not answer and (losses := more({**known, "Shares": known["Shares"].iloc[:0]})):
        answer, behind = losses, more({**known, "Net Income": known["Net Income"].iloc[:0]})
    else:
        behind = f"{behind} {more(known)}".strip()
    spans = [years for years in SPANS if any(np.isfinite(rates[years]) for _, rates, *_ in found)]
    first = min(values.dropna().index[0].year for *_, values in found)
    body = ""
    for name, rates, (worst, year), (fell, of), values in found:
        cells = "".join(f'<td class="{"g" if np.isfinite(rates[years]) else "none"}">{_percent(rates[years])}</td>' for years in spans)
        body += (f'<tr{trend.on_row(trend.bars(values))}><th scope="row">{name}</th><td class="tl" aria-hidden="true"></td>{cells}'
                 f'<td>{f"{worst}<small>{year}</small>" if worst else "<span class=none>–</span>"}</td><td class="wide">{fell} of {of}</td></tr>')
    heads = "".join(f'<th scope="col">{years} Years</th>' for years in spans)
    unclear = any(not np.isfinite(rates[years]) for _, rates, *_ in found for years in spans)
    end = known["Revenue"].index[-1] - pd.Timedelta(days=5)
    notes = [f"Whole fiscal years, to {end:%B %Y}. Not adjusted for inflation.", "n/a where growth can't be stated fairly: from or to a loss, from a year with almost no profit, or from before a large part of the business was sold." if unclear else "",
             "Past growth doesn't show what comes next."]
    hidden = f'<details class="lt-all"><summary>Show Every Year</summary>{every_year}</details>' if every_year else ""
    top = f'<p class="fs-head">{html.escape(answer)}</p>' if answer else ""
    return (f'{top}{f"<p class=fs-more>{html.escape(behind)}</p>" if behind else ""}<div class="co-table lt" tabindex="0"><table><thead><tr><th scope="col">Growth a Year</th><th class="tl" aria-hidden="true">Since {first}</th>{heads}'
            f'<th scope="col">Worst</th><th scope="col" class="wide">Years It Fell</th></tr></thead><tbody>{body}</tbody></table></div><p class="co-note">{html.escape(" ".join(filter(None, notes)))}</p>{hidden}')
