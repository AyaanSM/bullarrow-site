"""One company's complete statements from its own reports to the SEC: the same lines in the same order for every company.

Pure logic: no Streamlit, no network. The rows come from filed_history.pack(). financials_view.py draws them.

A figure is stated by the company, or worked out from figures that are ("calc"). What can't be read stays blank and is never a zero.
Lines called "Other" are what is left between a total and the lines that could be read, so that every statement adds up.
"""

from typing import NamedTuple

import numpy as np
import pandas as pd

import filed_history as history

MONEY, PERCENT, EACH, COUNT = "money", "percent", "each", "count"
INCOME, BALANCE, CASH = "Income Statement", "Balance Sheet", "Cash Flow"
LAST = "last"  # the kind of the column with the last twelve months
ADDED = ("sales", "costOfSales", "research", "selling", "depreciation", "stockPay", "interest", "netInterestIncome", "pretax", "tax", "operatingIncome", "netIncome",
         "operatingCash", "investingCash", "financingCash", "capitalSpending", "acquisitions", "dividends", "buybacks", "eps")  # four quarters of these make a year

GROWING = ("sales", "operatingIncome", "netIncome", "eps")
NEAR = 0.10  # operating profit is only worked out where it is this close to the profit before tax and interest
ADDS_UP = 0.005  # of total assets: how far the sides of a balance sheet can be apart from rounding
MATTERS = 0.05  # of a total: what is left of it means nothing where a part this large is missing


class Line(NamedTuple):
    label: str
    values: list
    unit: str = MONEY
    strong: bool = False  # a total
    calc: list = ()  # for each value, whether it was worked out here and not stated
    figure: str = ""  # its name in the table, for a line that is one of its figures
    about: str = ""
    plain: str = ""  # the same in everyday words, where the usual name isn't clear to a beginner
    under: str = ""  # its name right under the figure that it belongs to, such as Growth
    cost: bool = False  # money that goes out, which is written below zero


class Group(NamedTuple):
    title: str
    lines: list


def prepare(table):
    """{(kind, first): its rows, oldest first}: what the functions below take as ready. With first=True each figure is what the period's own report said."""
    ready, table = {}, history.complete(table)
    for kind in (history.YEAR, history.QUARTER):
        rows = table[table["kind"].eq(kind)].sort_values("end", ignore_index=True)
        calc = pd.DataFrame({f"{name}Calc": [how[at] in "wfWF" for how in rows["how"]] for at, name in enumerate(history.FIGURES)}, index=rows.index, dtype=bool)
        own = rows["report"].notna()
        new = {name: np.array([how[at].isupper() for how in rows["how"]], dtype=bool) for at, name in enumerate(history.FIGURES)}  # not in the period's own report
        old = {name: rows[f"{name}First"].fillna(rows[name].mask(new[name])).where(own) if name not in ("eps", "shares") else rows[name] for name in history.FIGURES}
        old["eps"] = rows["epsFirst"].fillna(rows["eps"])
        rest = rows[["cik", "kind", "end", "yearEnd", "quarter", "firstFiled", "report"]]
        ready[kind, False] = pd.concat([rest, rows[list(history.FIGURES)], calc], axis=1)
        ready[kind, True] = pd.concat([rest, pd.DataFrame(old), calc], axis=1)
    return ready


def last_twelve_months(ready, first=False):
    """One row with the last four quarters together, or None right after a fiscal year ended or where a quarter is missing."""
    quarters, years = ready[history.QUARTER, first].tail(4), ready[history.YEAR, first]
    if len(quarters) < 4 or quarters["quarter"].iloc[-1] == 4 or not len(years) or quarters["end"].iloc[-1] <= years["end"].iloc[-1]:
        return None
    if (quarters["end"].diff().dt.days.dropna() > 125).any():
        return None
    newest = quarters.iloc[-1].copy()
    for name in ADDED:
        newest[name], newest[f"{name}Calc"] = quarters[name].sum(min_count=4) if quarters[name].notna().all() else np.nan, True
    newest["shares"], newest["kind"] = np.nan, LAST
    before = ready[history.QUARTER, first].iloc[-8:-4]  # the twelve months before these, for the growth
    whole = len(before) == 4 and 350 < (newest["end"] - before["end"].iloc[-1]).days < 380 and (before["end"].diff().dt.days.dropna() <= 125).all()
    if before["operatingIncome"].isna().all():  # as in with_operating(), which decides whether it is shown
        before = before.assign(operatingIncome=before["sales"] - before["costOfSales"] - before["selling"] - before["research"].fillna(0))
    for name in GROWING:
        newest[f"{name}Before"] = before[name].sum() if whole and before[name].notna().all() else np.nan
    return newest.to_frame().T.infer_objects()


def columns(ready, kind, count, first=False):
    """The newest periods of a statement, with the last twelve months behind the years."""
    rows = ready[kind, first]
    if kind == history.YEAR and (last := last_twelve_months(ready, first)) is not None:
        rows = pd.concat([rows, last], ignore_index=True)
        count += 1
    keep = rows[["sales", "netIncome", "assets", "operatingCash"]].notna().any(axis=1)
    return rows[keep].tail(count + 4).reset_index(drop=True)  # four more, for the growth of the first ones


def _over(top, bottom):
    return (top / bottom.where(bottom > 0)).astype(float)


def _growth(rows, name):
    """Growth on the same period a year before."""
    values = rows[name].astype(float)
    out = []
    for at in range(len(rows)):
        out.append(history.grew(rows[f"{name}Before"].iloc[at] if rows["kind"].iloc[at] == LAST else history.year_before(rows, at, None, values), values.iloc[at]))
    return pd.Series(out, index=rows.index, dtype=float)


class _Book:
    """Makes the lines of one company's columns."""

    def __init__(self, rows):
        self.rows = rows
        self.none = pd.Series(np.nan, index=rows.index)

    def __getitem__(self, name):
        return self.rows[name].astype(float)

    def line(self, label, name, unit=MONEY, minus=False, **more):
        values = -self[name] if minus else self[name]
        return Line(label, values.tolist(), unit, calc=self.rows[f"{name}Calc"].astype(bool).tolist(), figure=name, cost=minus, **more)

    def made(self, label, values, unit=MONEY, **more):
        return Line(label, values.astype(float).tolist(), unit, calc=[True] * len(values), **more)

    def growth(self, label, name):
        return self.made(label, _growth(self.rows, name), PERCENT, under="Growth")

    def margin(self, label, values):
        """What each dollar of sales left. It stands under the figure itself."""
        return self.made(label, _over(values, self["sales"]), PERCENT, under="Margin")

    def left(self, total, *parts):
        """What the parts leave of a total. Blank where no part is known, or where a large part that other periods state is missing."""
        known = pd.concat(parts, axis=1)
        return (total - known.fillna(0).sum(axis=1)).where(known.notna().any(axis=1) & self.whole(total, *parts))

    def whole(self, total, *parts):
        out = pd.Series(True, index=total.index)
        for part in parts:
            out &= part.notna() | ~(part.abs().median() > MATTERS * total.abs())
        return out


def is_bank(rows):
    return history.lends(rows)


def is_plain(rows):
    """An insurer, a property owner or a fund manager: neither a bank nor a company that sorts its costs and assets the usual way."""
    recent = rows.tail(4)
    return not is_bank(rows) and bool(recent[["costOfSales", "currentAssets"]].isna().all().all())


def with_operating(rows):
    """Operating profit where the company doesn't state it, as with Nike: gross profit less research, selling and administration.

    Only where little else stands between it and the profit before tax. Otherwise a large cost with a name of its own would be missing in it.
    """
    b = _Book(rows)
    found = (b["sales"] - b["costOfSales"] - b["selling"] - b["research"].fillna(0)).where(b.whole(b["sales"], b["research"]))
    close = (found - b["pretax"] - b["interest"].fillna(0)).abs() <= NEAR * found.abs()
    fill = b["operatingIncome"].isna() & close
    return rows.assign(operatingIncome=b["operatingIncome"].mask(fill, found), operatingIncomeCalc=rows["operatingIncomeCalc"].astype(bool) | fill)


def income(rows):
    bank, plain = is_bank(rows), is_plain(rows)
    b = _Book(rows if bank or plain else with_operating(rows))
    sales, cost, operating, pretax, tax, profit = (b[name] for name in ("sales", "costOfSales", "operatingIncome", "pretax", "tax", "netIncome"))
    gross = (sales - cost).where(cost.notna())
    after = gross.fillna(sales) - b["research"].fillna(0) - b["selling"].fillna(0)  # what is left of sales after the costs that are stated
    top = [b.line("Revenue", "sales", strong=True, about="A bank's sales are its interest and fees after the interest it pays" if bank else "Revenue, after returns and discounts"), b.growth("Revenue Growth", "sales")]
    if bank:
        costs = [b.line("Net Interest Income", "netInterestIncome", about="Interest earned less interest paid"), b.made("Fees and Other Income", b.left(sales, b["netInterestIncome"])),
                 b.made("Expenses and Bad Loans", -b.left(sales, pretax), cost=True)]
    elif plain:
        costs = [b.line("Interest Expense", "interest", minus=True), b.made("Other Expenses", pretax - sales + b["interest"].fillna(0), cost=True, about="Its reports don't sort costs the way a maker or seller of goods does"),
                 b.line("Operating Income", "operatingIncome", strong=True, about="Before interest and taxes. Some companies don't state it", plain="profit of the daily business"), b.growth("Operating Income Growth", "operatingIncome")]
    else:
        costs = [
            b.line("Cost of Revenue", "costOfSales", minus=True, about="What making or buying the goods cost", plain="making or buying what it sold"), b.made("Gross Profit", gross, strong=True), b.margin("Gross Margin", gross),
            b.line("Research and Development", "research", minus=True), b.line("SG&A", "selling", minus=True, plain="selling and administration"),
            b.made("Other Operating Expenses", (operating - after).where(b.whole(sales, cost, b["research"], b["selling"])), cost=True, about="What is left between the lines above and operating profit"),
            b.line("Operating Income", "operatingIncome", strong=True, about="Before interest and taxes. In italics where the company doesn't state it: gross profit less the costs above", plain="profit of the daily business"),
            b.growth("Operating Income Growth", "operatingIncome"), b.margin("Operating Margin", operating),
            b.line("Interest Expense", "interest", minus=True), b.made("Other Income and Expenses", (pretax - operating.fillna(after) + b["interest"].fillna(0)).where(operating.notna() | b.whole(sales, cost, b["research"], b["selling"])), about="Interest earned, gains, losses, one-time items, and costs that the company doesn't state apart"),
        ]
    bottom = [
        b.line("Pretax Income", "pretax", strong=True, plain="profit before tax"), b.line("Income Tax", "tax", minus=True),
        b.made("Minority Interest and Other", profit - (pretax - tax), about="The share of partners in subsidiaries, and businesses that were sold", plain="other owners, ended businesses"),
        b.line("Net Income", "netIncome", strong=True, about="What is left for shareholders", plain="profit after all costs"), b.growth("Net Income Growth", "netIncome"), b.margin("Net Margin", profit),
    ]
    share = [b.line("Diluted EPS", "eps", EACH, strong=True, about="Diluted, adjusted for splits", plain="profit per share"), b.growth("EPS Growth", "eps"), b.line("Diluted Shares", "shares", COUNT, about="Diluted, adjusted for splits", plain="average number")]
    more = [b.line("Depreciation and Amortization", "depreciation", about="Included in the costs above", plain="wear of what it owns"), b.line("Stock-Based Compensation", "stockPay", about="Included in the costs above", plain="pay in shares")]
    if not bank:
        more.insert(1, b.made("EBITDA", operating + b["depreciation"], about="Operating profit before depreciation"))
    return [Group("Revenue and Expenses", [*top, *costs]), Group("Profit", bottom), Group("Per Share", share), Group("Additional Items", more)]


def balance(rows):
    b, bank = _Book(rows), is_bank(rows)
    assets, equity, current, owed_soon, others = b["assets"], b["equity"], b["currentAssets"], b["currentLiabilities"], b["minority"].fillna(0)
    owed = assets - equity - others
    # Preferred and redeemable shares stand between the debts and the equity in many reports, and nobody has to be paid back for them
    # like a lender. A stated total that leaves them out counts, if it holds the debts due soon and the two sides still add up.
    told, room = b["liabilities"], ADDS_UP * assets
    even = (told - owed).abs() <= room
    told = told.where((told >= owed_soon.fillna(0) - room) & (told >= b["debt"].fillna(0) - room) & (told < owed - room))
    between, owed = (owed - told).mask(even, 0), told.fillna(owed)
    cash, short = b["cash"], b["shortInvestments"]
    fixed = [b.line("Property and Equipment", "property", plain="buildings and machines"), b.line("Goodwill", "goodwill", about="Paid for other companies above the value of what they owned"), b.line("Intangible Assets", "intangibles", plain="patents and brands")]
    lasting = [b["property"], b["goodwill"], b["intangibles"], b["longInvestments"]]
    if bank:
        owns = [b.line("Cash and Equivalents", "cash"), *fixed, b.made("Loans, Securities and Other", b.left(assets, cash, *lasting[:3]))]
        owes = [b.line("Customer Deposits", "deposits"), b.line("Total Debt", "debt", plain="loans and bonds"), b.made("Other Liabilities", b.left(owed, b["deposits"], b["debt"]))]
    elif is_plain(rows):
        owns = [b.line("Cash and Equivalents", "cash"), b.line("Accounts Receivable", "receivables", plain="unpaid by customers"), *fixed, b.made("Investments and Other", b.left(assets, cash, b["receivables"], *lasting[:3]))]
        owes = [b.line("Total Debt", "debt", plain="loans and bonds"), b.made("Other Liabilities", b.left(owed, b["debt"]), about="For an insurer mostly claims that it expects to pay")]
    else:
        owns = [
            b.line("Cash and Equivalents", "cash"), b.line("Short-Term Investments", "shortInvestments"), b.line("Accounts Receivable", "receivables", plain="unpaid by customers"), b.line("Inventory", "inventory"),
            b.made("Other Current Assets", b.left(current, cash, short, b["receivables"], b["inventory"])), b.line("Total Current Assets", "currentAssets", strong=True, about="What turns into cash within a year"),
            *fixed, b.line("Long-Term Investments", "longInvestments"), b.made("Other Long-Term Assets", b.left(assets - current, *lasting)),
        ]
        owes = [
            b.line("Accounts Payable", "payables", plain="unpaid bills"), b.made("Other Current Liabilities", b.left(owed_soon, b["payables"])), b.line("Total Current Liabilities", "currentLiabilities", strong=True, about="Due within a year"),
            b.made("Long-Term Liabilities", owed - owed_soon, about="Everything due later"),
        ]
    owns.append(b.line("Total Assets", "assets", strong=True))
    total = b.made("Total Liabilities", owed, strong=True, about="Total assets less what belongs to owners")
    owes.append(total._replace(calc=told.isna().tolist()))
    owners = [b.line("Minority Interest", "minority", plain="other owners of its subsidiaries"), b.line("Shareholders' Equity", "equity", strong=True)]
    if between.gt(0).any():
        owners.insert(1, b.made("Preferred Shares and Others", between, plain="owners who come before shareholders", about="Preferred or redeemable shares, and owners of subsidiaries whose part isn't stated. Total assets less the other lines"))
    debt = b["debt"]
    more = [b.line("Total Debt", "debt", about="Included above. Without rented offices", plain="loans and bonds"), b.made("Net Cash", (cash + short.fillna(0) - debt).where(b.whole(assets, short)), plain="cash and investments less debt")] if not bank and not is_plain(rows) else []
    groups = [Group("Assets", owns), Group("Liabilities", owes), Group("Equity", owners)]
    if more:
        groups.append(Group("Debt", more))
    return groups


def cash_flow(rows):
    b = _Book(rows)
    operating, investing, financing, spent = b["operatingCash"], b["investingCash"], b["financingCash"], b["capitalSpending"]
    made = [
        b.line("Net Income", "netIncome", plain="profit after all costs"), b.line("Depreciation and Amortization", "depreciation", about="A cost that takes no cash", plain="wear of what it owns"), b.line("Stock-Based Compensation", "stockPay", about="A cost that takes no cash", plain="pay in shares"),
        b.made("Working Capital and Other", b.left(operating, b["netIncome"], b["depreciation"], b["stockPay"]), plain="bills, inventory and the rest"), b.line("Operating Cash Flow", "operatingCash", strong=True, plain="cash from the business"),
    ]
    invested = [b.line("Capital Expenditures", "capitalSpending", minus=True, plain="buildings and equipment"), b.line("Acquisitions", "acquisitions", minus=True, plain="companies bought"), b.made("Investments and Other", investing - b.left(-0 * investing, spent, b["acquisitions"])),
                b.line("Investing Cash Flow", "investingCash", strong=True)]
    owners = [b.line("Dividends Paid", "dividends", minus=True), b.line("Share Buybacks", "buybacks", minus=True), b.made("Debt and Other", financing - b.left(-0 * financing, b["dividends"], b["buybacks"])),
              b.line("Financing Cash Flow", "financingCash", strong=True)]
    left = [b.made("Net Change in Cash", operating + investing + financing, strong=True, about="Before the effect of exchange rates")]
    groups = [Group("Operating", made), Group("Investing", invested), Group("Financing", owners), Group("Summary", left)]
    if not is_bank(rows):  # customers' money runs through a bank's cash flow
        free = operating - spent
        left += [b.made("Free Cash Flow", free, strong=True, about="Cash from the business less buildings and equipment"), b.margin("Free Cash Flow Margin", free)]
    return groups


SHEETS = {INCOME: income, BALANCE: balance, CASH: cash_flow}


def sheet(ready, name, kind, count, first=False):
    """(the columns, the groups of lines) of one statement, oldest first. Lines without any figure stay, so that every company has the same: see stated()."""
    rows = columns(ready, kind, count, first)
    if name == BALANCE:
        rows = rows.assign(kind=rows["kind"].replace(LAST, history.QUARTER))  # a balance sheet is of one day
    groups = SHEETS[name](rows) if len(rows) else []
    shown = count + int(kind == history.YEAR and len(rows) and rows["end"].iloc[-1] > ready[history.YEAR, False]["end"].iloc[-1])
    cut = max(len(rows) - shown, 0)
    return rows.iloc[cut:].reset_index(drop=True), [Group(group.title, [line._replace(values=line.values[cut:], calc=list(line.calc[cut:])) for line in group.lines]) for group in groups]


def stated(groups):
    """(the groups without lines that have no figure or only zeros, the names of the company's own lines that it doesn't state)"""
    out, missing = [], []
    for group in groups:
        lines = [line for line in group.lines if any(np.isfinite(value) and abs(value) > 1e-9 for value in line.values)]
        missing += [line.label for line in group.lines if line.figure and not np.isfinite(line.values).any()]
        if lines:
            out.append(group._replace(lines=lines))
    return out, list(dict.fromkeys(missing))
