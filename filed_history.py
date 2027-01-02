"""What companies stated in their reports to the SEC, by year and by quarter, for the comparison over the years.

Pure logic: no Streamlit, no network. The tables come from company_database.py and company_quarters.py. pack() makes the one file that
the site reads, series() reads one figure out of it, and the rest puts it into words.
"""

from fractions import Fraction

import numpy as np
import pandas as pd

import company_database as database
import company_quarters
import statements

YEAR, QUARTER = "year", "quarter"
FIGURES = (*database.MAIN, *database.EXTRA)
LETTERS = {database.TAKEN: "t", database.ADDED_UP: "t", database.WORKED_OUT: "w", company_quarters.FIRST_VERSION: "f", database.STOPPED: "s"}  # how a figure was read. Blank ones have n
COLUMNS = ["cik", "kind", "end", "yearEnd", "quarter", "firstFiled", "report", "how", *FIGURES, *(f"{name}First" for name in FIGURES)]
NEWEST = {"liabilities", "liabilitiesFirst"}  # columns that a saved table may still lack, see complete()
CHANGED = 0.01  # a figure that a later report moved by more than this is shown with its first version beside it, see series()
ROUNDED = 1000, 0.001  # a smaller change than both, in dollars and as a share, is the same figure in thousands
BROKEN = 0.10  # sales moved by more than this: the years before are of another set of businesses
SWINGS = {"operatingIncome", "netIncome", "freeCash", "eps"}  # can be close to nothing for a while
NEAR = 1.6  # times the shares of the period after
SPLIT_LEAST = 0.3  # a smaller one is a stock dividend, or the count was corrected
SAME_LOANS = 0.02  # two ways to add up a company's debt that are closer than this count the same loans
SAME_SHARES = 0.005  # a later report that moves the number of shares by less than this didn't split them
CENT = 0.0099, 0.0051, 0.0201  # dollars: what moves earnings per share of the same shares, what rounding takes from each figure, and what moves those that were worked out
TINY = 0.20  # of its usual size: growth from so little says how bad the start was, not how good the end is


def given_away(splits):
    """The splits that are none: {day: ratio}. Yahoo writes a business that a company gave to its owners as a split of 1.281 for 1, and lowers all
    older prices by it, but the profit for one share of those years still has that business in it. Small stock dividends are splits."""
    out = {}
    for day, ratio in splits.items():
        near = Fraction(ratio).limit_denominator(10)
        simple = abs(float(near) / ratio - 1) < 1e-4 or abs(ratio - 1) <= .1 and abs(ratio * 100 - round(ratio * 100)) < 1e-4
        if .4 < ratio < 10 and not simple:
            out[day] = ratio
    return pd.Series(out, index=pd.DatetimeIndex(list(out)), dtype=float)


def on_todays_shares(table, splits):
    """The figures for one share of one company, for today's shares. splits is {day: how many shares one became}.

    company_quarters.py finds splits where later reports state old periods again, and splitDone has what it did. It misses those behind a new
    form or a new number at the SEC, and those of the last weeks. Then every figure for one share would be off by the whole split.
    """
    if "splitDone" not in table or not len(splits):
        return table
    real = splits.drop(given_away(splits).index)
    due = pd.Series([float(real[real.index > filed].prod()) for filed in table["firstFiled"]], index=table.index)
    left = due / table["splitDone"]
    for unit in (1e3, 1e6):  # a report that gave its shares in thousands and was corrected for that
        for size in (unit, 1 / unit):
            left = left.mask(np.log(left * size).abs() <= SPLIT_LEAST, 1)
    left = left.where(np.log(due).abs() > SPLIT_LEAST, 1).fillna(due)  # blank where the period's own report didn't have the figure
    shares, eps = table["shares"].copy(), table["eps"].copy()
    for at in table.index[np.log(left).abs() > SPLIT_LEAST][::-1]:
        later = shares[(table["kind"] == table["kind"][at]) & (table["end"] > table["end"][at])].dropna()
        after = later.iloc[0] if len(later) else np.nan
        away, before = abs(np.log(shares[at] * left[at] / after)), abs(np.log(shares[at] / after))
        told = pd.notna(table["splitDone"][at])
        part = left[at] if not len(later) and told or away < before else 1 if not told and before < np.log(NEAR) else np.nan
        shares[at], eps[at] = shares[at] * part, eps[at] / part  # blank where the years after it speak against the split
    return table.assign(shares=shares, eps=eps, epsFirst=table["epsFirst"] / (table["eps"] / eps).where(eps.ne(0) & table["eps"].ne(0), 1) if "epsFirst" in table else np.nan)


def first_eps(table):
    """What each period's own report said of earnings per share, for the shares of the newest report, where a later one corrected it.

    Most changes only come from a split. Those are taken out, and where it isn't clear whether there was one, this stays blank. So it
    does where the profit stayed the same: small stock dividends, which some banks give every year, change only the shares.
    table has the periods of every company, each oldest first.
    """
    done = table["splitDone"]
    beside = [done.groupby(table["cik"]).ffill(), done.groupby(table["cik"]).bfill()]  # a last quarter has no number of shares of its own
    done = done.fillna(beside[0].where((beside[0] / beside[1] - 1).abs() <= SAME_SHARES))
    same = (done - 1).abs() <= SAME_SHARES
    times = np.maximum(done, 1 / done)
    split = (np.log(times) > SPLIT_LEAST) & ((times - (2 * times).round() / 2).abs() <= SAME_SHARES * times)  # 8 or 1.5 for 1
    done = done.where(~split, ((2 * times).round() / 2) ** np.sign(np.log(done)))
    first = (table["epsFirst"] / done.where(~same, 1)).where(same | split)
    least = pd.Series(np.where(split, CENT[1] * (1 + 1 / done), CENT[0]), index=table.index)
    least = least.mask(table["epsState"].eq(database.WORKED_OUT), np.maximum(least, CENT[2])) if "epsState" in table else least
    moved = (table["netIncome"] - table["netIncomeFirst"]).abs() > ROUNDED[1] * table["netIncomeFirst"].abs()
    return first.where(moved & ((table["eps"] - first).abs() >= least))


def with_newest_debt(table, periods):
    """One company's table with the debt of its newest quarter, which the lists of balance sheets behind the yearly debt reach months later.

    periods are its rows from statements.py. Theirs is only taken if it counted the same loans as the table at the last year's end:
    Caesars' has $12 billion there, without the $13 billion that it owes the owners of its casinos.
    """
    rows = periods[periods["debt"].notna()].assign(end=lambda own: pd.to_datetime(own["periodEnd"])) if len(periods) else periods
    quarters, years = table[table["kind"].eq(QUARTER)].sort_values("end"), table[table["kind"].eq(YEAR)].sort_values("end")
    if not len(rows) or not len(quarters) or not len(years):
        return table
    at, theirs = quarters.index[-1], lambda end: rows[(rows["end"] - end).dt.days.abs() <= 10].tail(1)
    new, year = theirs(quarters["end"].iloc[-1]), theirs(years["end"].iloc[-1])
    if pd.notna(table.at[at, "debt"]) or not len(new) or not len(year):
        return table
    close = lambda a, b: abs(a - b) <= SAME_LOANS * abs(b)  # also false for a blank
    if not close(year["debt"].iloc[0] * 1e6, years["debt"].iloc[-1]) or not close(new["assets"].iloc[0] * 1e6, table.at[at, "assets"]):
        return table
    table, place = table.copy(), FIGURES.index("debt")
    table.at[at, "debt"] = new["debt"].iloc[0] * 1e6
    table.at[at, "how"] = table.at[at, "how"][:place] + "t" + table.at[at, "how"][place + 1:]
    return table


def possible(table):
    """The table without last quarters' costs below zero that were worked out: the year and its nine months were stated differently.

    A cost below zero that a report states stays. Cheniere Energy had some, from the contracts for its gas.
    """
    if not len(table):
        return table
    worked_out, table = table["kind"].eq(QUARTER), table.copy()
    for name in statements.COSTS:
        wrong = worked_out & table[name].lt(0) & table["how"].str[FIGURES.index(name)].str.lower().isin(["w", "f"])
        if wrong.any():
            table.loc[wrong, [name, f"{name}First"]] = np.nan
            place = FIGURES.index(name)
            table.loc[wrong, "how"] = [how[:place] + "s" + how[place + 1:] for how in table.loc[wrong, "how"]]
    return table


def complete(table):
    """A saved table with the lines that came into the code after it was made, as blanks. They fill with the next run that reads every company."""
    if len(table) and table["how"].str.len().iloc[0] >= len(FIGURES):
        return table
    lacking = [name for name in COLUMNS if name not in table]
    return table.assign(how=table["how"].str.pad(len(FIGURES), "right", "n"), **dict.fromkeys(lacking, np.nan))


def pack(years, quarters, companies):
    """One table for the site. companies is {ticker: [the SEC's numbers of the company, the newest first]}.

    A figure's First is only kept where a later report changed it, as it is the same otherwise. Where the period's own report
    didn't have the figure at all, its letter in how is a capital.
    """
    names = list(FIGURES)
    frames = []
    for kind, table, end in ((YEAR, years, "yearEnd"), (QUARTER, quarters, "quarterEnd")):
        table = table.rename(columns={end: "end"})
        table = table.assign(kind=kind, quarter=table["quarter"] if "quarter" in table else 0, yearEnd=table["yearEnd"] if "yearEnd" in table else table["end"])
        new, done = {}, table["shares"] / table["sharesFirst"]
        table["splitDone"] = done.where(done.gt(0) & np.isfinite(done))
        first = first_eps(table.sort_values(["cik", "end"], kind="stable"))
        for name in FIGURES:
            if name not in table:  # quarters have no debt yet
                table[name], table[f"{name}First"] = np.nan, np.nan
            new[name] = table["report"].notna() & table[name].notna() & table[f"{name}First"].isna() & (name not in database.PER_SHARE)
            moved = (table[name] - table[f"{name}First"]).abs()
            same = moved.lt(1) | moved.lt(ROUNDED[0]) & moved.le(ROUNDED[1] * table[f"{name}First"].abs())
            # Shares change with every split, which corrects nothing. For earnings per share see first_eps().
            table[f"{name}First"] = table[f"{name}First"].mask(same | table[name].isna() | (name in database.PER_SHARE)) if name != "eps" else first
        states = [table[f"{name}State"].map(LETTERS).fillna("n") if f"{name}State" in table else pd.Series("n", index=table.index) for name in names]
        states = [letters.mask(new[name], letters.str.upper()) for name, letters in zip(names, states)]
        table["how"] = states[0].str.cat(states[1:])
        frames.append(table[["cik", "kind", "end", "yearEnd", "quarter", "firstFiled", "report", "how", *names, *(f"{name}First" for name in names), "splitDone"]])
    whole = pd.concat(frames, ignore_index=True)
    by_number = dict(tuple(whole.groupby("cik", sort=False)))
    out = []
    for ticker, numbers in companies.items():
        parts = [by_number[number].assign(age=age) for age, number in enumerate(numbers) if number in by_number]
        if parts:
            # A company that got a new number states the last years under both. The newer number counts.
            both = pd.concat(parts).sort_values(["kind", "end", "age"], kind="stable")
            near = both.groupby("kind")["end"].diff().dt.days.lt(45)
            out.append(both[~near].drop(columns="age").assign(ticker=ticker))
    return pd.concat(out, ignore_index=True).sort_values(["ticker", "kind", "end"], ignore_index=True)


def lends(rows):
    """Whether these years are a bank's or an insurer's, which state their business without costs of sales or current assets."""
    recent = rows.tail(4)
    return bool(recent["deposits"].notna().any() or recent["netInterestIncome"].notna().any() and recent["currentAssets"].isna().all())


def long_rows(table):
    """A company's years as long_record.py reads them, oldest first. A figure that no later report changed was the same at first, if its own report had it."""
    rows = table[table["kind"].eq(YEAR)].sort_values("end", ignore_index=True)
    out = {"ticker": rows["ticker"], "yearEnd": rows["end"], "bank": lends(rows), "debt": rows["debt"]}
    for name in ("sales", "netIncome"):
        own = rows["report"].notna() & rows["how"].str[FIGURES.index(name)].str.islower()
        out |= {name: rows[name], f"{name}First": rows[f"{name}First"].fillna(rows[name].where(own))}
    return pd.DataFrame(out)


def how_read(row, name):
    """One of LETTERS for a figure of a row of pack(), or n."""
    return row["how"][FIGURES.index(name)].lower()


def series(table, name, kind):
    """One figure of one company, oldest first: end, yearEnd, quarter, value, first (blank if it changed by CHANGED at most), sales, cik and report."""
    rows = table[table["kind"].eq(kind)].sort_values("end", ignore_index=True)
    if name == "freeCash":  # known only where both parts are
        value = rows["operatingCash"] - rows["capitalSpending"]
        moved = rows[["operatingCashFirst", "capitalSpendingFirst"]].notna().any(axis=1)
        first = (rows["operatingCashFirst"].fillna(rows["operatingCash"]) - rows["capitalSpendingFirst"].fillna(rows["capitalSpending"])).where(moved)
    else:
        value, first = rows[name], rows[f"{name}First"]
    first = first.mask((value - first).abs() <= CHANGED * first.abs())
    return rows[["end", "yearEnd", "quarter", "sales", "salesFirst", "cik", "report", "firstFiled"]].assign(value=value.astype(float), first=first.astype(float))


def comparable_from(rows, kind=YEAR):
    """The place of the first row that is about the same businesses as the newest, going by later changes of its sales.

    A report that restates the past does so for the years that it shows, which are the two before its own, or for the four
    quarters before. General Electric's sales of 2022 are without the businesses it gave away, and those of 2021 still have some.
    """
    moved = ((rows["sales"] - rows["salesFirst"]).abs() > BROKEN * rows["salesFirst"].abs()).to_numpy()
    if not moved.any():
        return 0
    last = at = int(np.flatnonzero(moved)[-1])
    while at and moved[at - 1] and last - at < (1 if kind == YEAR else 3):
        at -= 1
    return at


def as_share(rows):
    """What each 100 dollars of sales left or cost."""
    return (rows["value"] / rows["sales"].where(rows["sales"] > 0) * 100).astype(float)


def grew(before, now, least=0):
    """Growth as a fraction, or NaN where it means nothing: from or to a loss, or from least or less (see least_of)."""
    return now / before - 1 if np.isfinite([before, now]).all() and before > least and now > 0 else np.nan


def least_of(values, name):
    """The size from which growth of a figure can be measured."""
    return TINY * float(values.abs().median()) if name in SWINGS and values.notna().any() else 0.0


def year_before(rows, at, kind, values):
    """The value a year before the row, or NaN."""
    away = (rows["end"].iloc[at] - rows["end"]).dt.days
    near = np.flatnonzero(away.between(350, 380).to_numpy())
    return float(values.iloc[near[-1]]) if len(near) else np.nan
