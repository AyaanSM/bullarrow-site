"""The figures of Top Investors for the finished site, visitor_tools/top_investors.js. No Streamlit, no network and no files.

    Portfolio(...)      every report of one investor as tables, and the file that the page reads of them
    chart_file(...)     a stock's monthly candles, its average price in each quarter and what the company earned
    alike(...)          how much of two portfolios is the same money in the same stocks, for every pair
    crowd_rows(...)     who owns a stock, who bought and sold it, and how many owned it in every quarter
    rates(...)          how often large new buys beat the S&P 500

The past quarters come from the private records (investor_past_view.py) and the newest one from the reports that the page has anyway.
"""

import re

import numpy as np
import pandas as pd

import investor_story as story
import smart_money as smart

SHOWN = 24  # holdings on the map. Everybody gets those of every quarter
SAID = 4  # of the largest buys and of the largest sales of a quarter that everybody gets
OPEN = 10  # stocks whose chart and trades everybody can open, the largest
TOLD, TOLD_SOLD = 60, 60  # holdings with a sentence of their own: the largest now and, of those sold, the ones that were largest once
TINY = .0005  # a change in shares below this is none
CROWD, LEFT = 10, 4  # owners from which a stock is crowded, and one in so many of them that have to leave at once
RATED = 20  # large buys from which a rate is shown
WRONG_PRICE = .15  # how far a stock's price can be from what the reports say, as a logarithm
FUND_HOUSES = re.compile(r"^(iShares|Spdr|Vanguard|Invesco|Proshares|Wisdomtree|Vaneck|First Tr|Global X|Direxion|Schwab Strategic|Select Sector|Dbx|Kraneshares)\b", re.I)
LEGAL = re.compile(r"\b(Inc|Corp|Co|Ltd|Plc|Com|(?<=\s)New|Del|Hldgs?|Hldg|Holdings?|N V|S A|S P A|Cl [A-C]|Class [A-C]|Group|Grp|Sponsored Ad[rs]|Spon Ad[rs]|Ad[rs]|Ord|Shs|Md|Cap Stk)\b\.?", re.I)
LONGER = {"Centy": "Century", "Finl": "Financial", "Svcs": "Services", "Svc": "Service", "Intl": "International", "Entmt": "Entertainment", "Pete": "Petroleum", "Amer": "America", "Pwr": "Power", "Res": "Resources",
          "Mtrs": "Motors", "Technology": "Technology", "Commns": "Communications", "Cmnty": "Community", "Natl": "National", "Labs": "Labs", "Pptys": "Properties", "Ppty": "Property", "Rlty": "Realty", "Tr": "Trust",
          "Refng": "Refining", "Pharmactl": "Pharmaceutical", "Invt": "Investment", "Acqu": "Acquisition", "Mtn": "Mountain", "Engr": "Engineering", "Ins": "Insurance", "Wtr": "Water", "Bancshares": "Bancshares"}


WRITTEN = {"Vmware": "VMware", "Pg&e": "PG&E", "Cbs": "CBS", "Aes": "AES", "Hd": "HD", "Tivo": "TiVo", "Ihs": "IHS", "Cdk": "CDK", "Dowdupont": "DowDuPont", "Iac": "IAC", "Iaa": "IAA", "Linkedin": "LinkedIn", "Wework": "WeWork", "Cyberark": "CyberArk", "Centurylink": "CenturyLink", "Grubhub": "GrubHub", "Hashicorp": "HashiCorp"}
FUNDS = {  # what the funds that investors here own most are about, where our list of funds lacks them
    "ACWX": "iShares World Without US", "BKLN": "Invesco Senior Loan", "DBEF": "Xtrackers Developed Markets", "EEM": "iShares Emerging Markets", "EFA": "iShares Developed Markets", "EMB": "iShares Emerging Market Bonds", "EWG": "iShares Germany",
    "EWJ": "iShares Japan", "EWU": "iShares United Kingdom", "EWY": "iShares South Korea", "EWZ": "iShares Brazil", "EZU": "iShares Eurozone", "FXI": "iShares China Large-Cap", "GDX": "VanEck Gold Miners", "GDXJ": "VanEck Junior Gold Miners",
    "HYG": "iShares High Yield Bonds", "IBB": "iShares Biotechnology", "IEF": "iShares 7-10 Year Treasury Bonds", "INDA": "iShares India", "ITB": "iShares Home Builders", "IWN": "iShares Russell 2000 Value", "IWO": "iShares Russell 2000 Growth", "IYR": "iShares Real Estate", "JNK": "SPDR High Yield Bonds",
    "KBE": "SPDR Banks", "KRE": "SPDR Regional Banks", "KWEB": "KraneShares China Internet", "LQD": "iShares Corporate Bonds", "MCHI": "iShares China", "OEF": "iShares S&P 100", "OIH": "VanEck Oil Services", "URA": "Global X Uranium", "USHY": "iShares Broad High Yield Bonds",
    "VCSH": "Vanguard Short-Term Corporate Bonds", "XBI": "SPDR Biotech", "XHB": "SPDR Homebuilders", "XME": "SPDR Metals and Mining", "XOP": "SPDR Oil and Gas Producers", "XRT": "SPDR Retail",
}


def plain(name):
    """A company's name from a report, which the SEC's lists shorten: Twenty First Century Fox for Twenty First Centy Fox Inc (FOXA)."""
    said, symbol = re.sub(r"\s*\([^()]*\)\s*$", "", name).strip(), re.search(r"\(([A-Z0-9.]{1,6})\)\s*$", name)
    if symbol and symbol[1] in FUNDS:
        return FUNDS[symbol[1]]
    if FUND_HOUSES.match(said):
        house = re.sub(r"\b(Tr|Trust|Inc|Ser|Series|Fds?|Index|Etf|Exch\w*|Traded|Scottsdale|Ii|Iv|Iii)\b\.?", "", said).strip()
        house = {"Spdr": "SPDR", "Proshares": "ProShares", "Vaneck": "VanEck", "Wisdomtree": "WisdomTree", "Kraneshares": "KraneShares", "Dbx": "Xtrackers"}.get(house, house)
        return f"{re.sub(r'\s+', ' ', house)} {symbol[1]}" if symbol else re.sub(r"\s+", " ", house)
    short = re.sub(r"\s+", " ", LEGAL.sub("", said)).strip(" ,.&-/")
    return " ".join(WRITTEN.get(word, LONGER.get(word, word)) for word in short.split()) if len(short) > 2 else said or name


def _round(value, digits):
    return None if value is None or pd.isna(value) else round(float(value), digits)


class Portfolio:
    """Every report of one investor. rows has id, ticker, quarter, shares and value, the quarter before the first one shown too, if there is one.

    shares and value are tables with a row per security and a column per report. Dates are texts."""

    def __init__(self, rows, first):
        self.shares, self.value = (rows.pivot_table(index="id", columns="quarter", values=what, aggfunc="sum").fillna(0) for what in ("shares", "value"))
        days = list(self.shares.columns)
        self.start = 1 if days[0] < first else 0  # the first report shown. One before it only says what was new in it
        self.days, self.total = days, self.value.sum()
        self.ticker = rows.drop_duplicates("id", keep="last").set_index("id")["ticker"]

    def changes(self, at):
        """(the change in shares as a fraction, what the shares that came or went were worth) in one report, for everything in it or in the one before."""
        now, before = self.shares.iloc[:, at], self.shares.iloc[:, at - 1]
        price = (self.value.iloc[:, at] / now.where(now > 0)).fillna(self.value.iloc[:, at - 1] / before.where(before > 0))
        part = now / before.where(before > 0) - 1
        moved = (now > 0) & (before == 0) | (part.abs() > TINY)
        return part[moved], ((now - before) * price)[moved]

    def counts(self):
        """How many it bought, how many it sold, and how many of those completely, in each report."""
        out = []
        for at in range(len(self.days)):
            if at == 0:
                out.append([0, 0, 0])
                continue
            part, amount = self.changes(at)
            out.append([int((amount > 0).sum()), int((amount < 0).sum()), int((part == -1).sum())])
        return out

    def open(self):
        """The securities that everybody gets: the largest of every quarter, which the map shows, and the largest buys and sales."""
        out = set()
        for at in range(len(self.days)):
            held = self.value.iloc[:, at]
            out.update(held[held > 0].nlargest(SHOWN).index)
            if at:
                amount = self.changes(at)[1]
                out.update(amount[amount > 0].nlargest(SAID).index)
                out.update(amount[amount < 0].nsmallest(SAID).index)
        return out

    def told(self):
        """The largest holdings now, and those that were sold and had been the largest."""
        now, most = self.value.iloc[:, -1], (self.value / self.total).max(axis=1)
        return list(now[now > 0].nlargest(TOLD).index), list(most[now == 0].nlargest(TOLD_SOLD).index)

    def file(self, names, buys, heads, some=None):
        """What the page reads. A holding is [id, the first report with it, shares from there on, their worth in thousands of dollars]. some are the only ones in it."""
        held = []
        order = self.value.iloc[:, -1].sort_values(ascending=False, kind="stable").index
        for one in order if some is None else [one for one in order if one in some]:
            shares, value = self.shares.loc[one].to_numpy(), self.value.loc[one].to_numpy()
            there = np.flatnonzero(shares)
            if len(there):
                held.append([one, int(there[0]), [int(round(count)) for count in shares[there[0]:there[-1] + 1]], [int(round(worth / 1000)) for worth in value[there[0]:there[-1] + 1]]])
        known = {one for one, *_ in held} | {row[0] for row in buys}
        now = self.value.iloc[:, -1]
        return {"days": self.days, "start": self.start, "total": [int(value) for value in self.total], "count": [int(count) for count in (self.shares > 0).sum()], "did": self.counts(), "held": held,
                "names": {one: names[one] for one in known if one in names}, "buys": buys, "heads": {one: text for one, text in heads.items() if one in known}, "open": list(now[now > 0].nlargest(OPEN).index), "whole": some is None}


def buy_rows(buys):
    """An investor's large new buys, the newest first: [id, quarter, part of the portfolio, its change and that of the S&P 500 after one year, and after three]."""
    return [[row.id, row.quarter, _round(row.part, 4), *(_round(value, 3) for value in (row.moved, row.market, row.moved3, row.market3))] for row in buys.sort_values(["quarter", "part"], ascending=False).itertuples()]


def beat(buys, end=""):
    """[how many have a result, how many of them beat the S&P 500]"""
    done = buys.dropna(subset=[f"moved{end}", f"market{end}"])
    return [len(done), int((done[f"moved{end}"] > done[f"market{end}"]).sum())]


def rates(ours, everyone, chance, crowds):
    """How often a large new buy beat the S&P 500 after one and after three years: for our investors, for all, and for any stock. And what came after many owned a stock."""
    left, joined = crowds[crowds["gone"] >= crowds["owners"] / LEFT], crowds[crowds["new"] >= crowds["owners"] / LEFT]
    out = {"ours": [beat(ours), beat(ours, "3")], "all": [beat(everyone), beat(everyone, "3")], "any": [[int(chance.at[name, "cases"]), int(chance.at[name, "beat"])] for name in ("any stock", "any stock after 3 years")]}
    return out | {"crowd": beat(crowds), "left": beat(left), "joined": beat(joined)}


def left_rows(crowds):
    """The newest times that many owners left a crowded stock at once: [id, quarter, owners before, how many sold all]"""
    left = crowds[crowds["gone"] >= crowds["owners"] / LEFT].sort_values(["quarter", "gone", "owners"], ascending=False)
    return [[row.id, row.quarter, int(row.owners), int(row.gone)] for row in left.itertuples()]


def head(firm, name, shares, quarter, sent, bars, periods, last):
    """One sentence about a holding or one that was sold, and the quarter's last day with the newest report of all investors is last. shares has a day per report."""
    owned = shares[shares > 0]
    if shares.iloc[-1] > 0:
        first = shares.index[shares[::-1].gt(0).cummin()[::-1]][0]
        whole = first == shares.index[0] and first <= pd.Timestamp(quarter)
        found = story.of(firm, name, shares, first, whole, bars, periods) if bars is not None else None
        if found:
            return found["head"]
        if sent != last:
            return f"{firm} owned {name} in its last report, for {shares.index[-1]:%B %Y}."
        return f"{firm} has owned {name} since {f'before {first.year + 1}' if whole else story._at(first)}."
    gone = shares.index[list(shares.index).index(owned.index[-1]) + 1]
    said = f"{firm} sold its last {name} shares from {story.months(gone)}."
    closes = bars["close"] if bars is not None and len(bars) else None
    then = closes[(closes.index > gone - pd.offsets.QuarterEnd(1)) & (closes.index <= gone)].mean() if closes is not None else np.nan
    if pd.isna(then) or (pd.Timestamp(last) - closes.index[-1]).days > 0:
        return said
    change = closes.iloc[-1] / then - 1
    word = "about the same as" if abs(change) < .02 else f"{abs(change):.0%} {'above' if change > 0 else 'below'}" if change < 1 else f"{1 + change:.1f} times"
    return f"{said} The price is now {word} that quarter’s average."


def fits(bars, reported):
    """Whether these are the prices of the security in the reports. reported is what a share was worth in them, by quarter."""
    off = [abs(np.log(bars["close"][:day].iloc[-1] / price)) for day, price in reported.items() if price > 0 and bars.index[0] <= pd.Timestamp(day)]
    return bool(off) and float(np.median(off)) <= WRONG_PRICE


def chart_file(bars, figure, days):
    """{"c": [[month as yymm, open, highest, lowest, close]], "a": the average price of each quarter of days, "l": the newest price, "p": what the company earned}"""
    closes, ends = bars["close"], pd.to_datetime(days)
    months = bars.resample("ME").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    average = [closes[(closes.index > day - pd.offsets.QuarterEnd(1)) & (closes.index <= day)].mean() for day in ends]
    digits = 4 if closes.iloc[-1] < 1 else 2
    out = {"c": [[f"{day:%y%m}", *(round(float(value), digits) for value in row)] for day, row in zip(months.index, months.to_numpy())], "a": [_round(value, digits) for value in average], "l": round(float(closes.iloc[-1]), digits)}
    return out | ({"p": [figure[0], figure[1]]} if figure else {})


def alike(past, investors, quarter):
    """(investors, for every pair of them the part of the money that is in the same stocks, in thousandths, and how many stocks both own), the pairs as rows of a triangle.

    past has every holding of every quarter, as the list of the newest ones ends after the largest of an investor with thousands."""
    now = past[past["quarter"].eq(quarter) & past["key"].isin(investors)]
    now = now.assign(weight=now["value"] / now.groupby("key")["value"].transform("sum"))
    parts = now[now["ticker"].ne("")].pivot_table(index="ticker", columns="key", values="weight", aggfunc="sum").fillna(0).reindex(columns=list(investors)).fillna(0).to_numpy()
    same, both = [], []
    for at in range(1, parts.shape[1]):
        beside = np.minimum(parts[:, :at], parts[:, [at]])
        same.append([int(round(value * 1000)) for value in beside.sum(0)])
        both.append([int(count) for count in (beside > 0).sum(0)])
    return list(investors), same, both


def owners_by_quarter(past, days):
    """(how many of our investors with up to PICKY holdings reported in each quarter, {id: how many of those owned it in each})"""
    size = past.groupby(["key", "quarter"])["id"].transform("size")
    picky = past[size <= smart.PICKY]
    counts = picky.groupby(["id", "quarter"])["key"].nunique().unstack().reindex(columns=days).fillna(0).astype(int)
    return [int(count) for count in picky.groupby("quarter")["key"].nunique().reindex(days).fillna(0)], {one: row for one, row in zip(counts.index, counts.to_numpy().tolist())}


def crowd_rows(holdings, investors, history, places):
    """{ticker: {"n": [owners, bought, sold, of these new, of these sold all], "h": owners by quarter, "w": [[investor's place, part of the portfolio, dollars bought or sold, change in shares or "n"]]}}"""
    together = smart.shared(holdings, investors)
    table = holdings[holdings["investor"].isin(investors) & holdings["kind"].eq(smart.STOCK) & holdings["ticker"].ne("")]
    table = table.assign(amount=smart.amount(table), did=smart.action(table))
    who = {}
    for row in table.sort_values("weight", ascending=False).itertuples():
        moved = row.did in smart.COUNTS.values()
        who.setdefault(row.ticker, []).append([places[row.investor], _round(row.weight, 4) or 0, int(round(row.amount)) if moved and pd.notna(row.amount) else 0, "n" if row.did == smart.NEW else _round(row.shares / row.sharesBefore - 1, 3) if moved else 0])
    return {ticker: {"n": [int(row.owners), int(row.bought), int(row.sold), int(row.new), int(row.out)], "h": history.get(ticker, []), "w": who[ticker]}
            for ticker, row in together.sort_values(["owners", "value"], ascending=False).iterrows()}
