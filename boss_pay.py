"""What each company's chief executive is paid for: the goals behind the yearly bonus and the shares. Rules only; boss_pay_view.py draws.

Both tables are written by somebody who read the company's yearly letter to shareholders (DEF 14A, on the SEC's website):
data/boss_pay.csv        one line for each company: the boss, the pay as the letter counts it, what the bonus and the last shares paid
                         in percent of what was planned for reaching every goal, a new boss since, what $100 in the stock became, as the letter gives it,
                         "yes" under free where the board decides the bonus and not a formula,
                         "yes" under oneTime where a one-time award makes more than half of the pay, and the later report that the note rests on
data/boss_pay_goals.csv  one line for each goal: its share of the bonus or of the yearly shares, the goal and the result where the
                         letter gives them in words, how the goal stood against the year before, and the letter's own words
A field stays empty where the letter doesn't say it, or only shows it in a picture.
"""

import functools
from pathlib import Path
from typing import NamedTuple

import pandas as pd

FOLDER = Path(__file__).resolve().parent / "data"
BONUS, SHARES = "Bonus", "Shares"
LOWER, SAME, HIGHER = "Lower", "Same", "Higher"
KINDS = ("Sales", "Profit", "Cash", "Returns", "Share Price", "Other Goals", "Staying")
OLDEST = 460  # days after which a newer letter should be out, so the lines are no longer the newest


class Pay(NamedTuple):
    ticker: str
    boss: str
    year: str
    total: float
    bonus: float  # percent of the planned bonus that was paid
    formula: float  # what the goals alone gave
    shares: str  # percent of the last shares tied to goals. Text, as a company can have two
    sharesYears: str
    newBoss: str
    newSince: str
    grew: float  # what $100 became in five years, with dividends
    earlier: bool  # the last shares went to people who came before this boss
    note: str
    filed: pd.Timestamp
    link: str
    free: bool  # the board decides the bonus, not a formula
    oneTime: bool  # a one-time award, or one for several years, makes more than half of the pay
    now: str  # what is different since, for the row
    news: str  # the later report to the SEC that the note rests on
    newsFiled: str
    read: str
    goals: tuple  # of the bonus
    held: tuple  # of the yearly shares

    @property
    def lowered(self):
        """The goals that were set below the last year's result."""
        return [goal for goal in self.goals if goal.bar == LOWER]

    @property
    def aimless(self):
        """No goals anywhere: neither the bonus nor the shares depend on one."""
        return not self.goals and not self.free and all(goal.kind == "Staying" for goal in self.held)

    @property
    def nothing(self):
        return self.shares == "0"

    @property
    def cut(self):
        return self.bonus < self.formula


@functools.cache
def load():
    companies = pd.read_csv(FOLDER / "boss_pay.csv", dtype=str, keep_default_na=False)
    goals = pd.read_csv(FOLDER / "boss_pay_goals.csv", dtype=str, keep_default_na=False)
    goals["weight"] = goals["weight"].astype(float)
    return companies, goals


def every(today, tables=None):
    """All companies whose letter is still the newest, in the order of the file."""
    companies, goals = tables or load()
    found = []
    for row in companies.itertuples():
        filed = pd.Timestamp(row.filed)
        if (pd.Timestamp(today) - filed).days > OLDEST:
            continue
        of = lambda plan: tuple(goals[goals["ticker"].eq(row.ticker) & goals["plan"].eq(plan)].itertuples(index=False))
        number = lambda text: float(text) if text else float("nan")
        link = f"https://www.sec.gov/Archives/edgar/data/{row.cik}/{row.number.replace('-', '')}/{row.document}"
        news = f"https://www.sec.gov/Archives/edgar/data/{row.cik}/{row.news.replace('-', '')}/{row.news}-index.htm" if row.news else ""
        found.append(Pay(row.ticker, row.boss, row.year, number(row.total), number(row.bonus), number(row.formula), row.shares, row.sharesYears, row.newBoss, row.newSince, number(row.grew), row.earlier == "yes", row.note, filed, link, row.free == "yes", row.oneTime == "yes", row.now, news, row.newsFiled, row.read, of(BONUS), of(SHARES)))
    return found


def of(ticker, today, tables=None):
    return next((pay for pay in every(today, tables) if pay.ticker == ticker), None)


def average(found, plan):
    """What the bonuses (or the yearly shares) of these companies depend on, each company counting the same: kind and percent, the largest first."""
    plans = [goals for goals in (pay.goals if plan == BONUS else pay.held for pay in found) if goals]
    sums = {kind: sum(goal.weight / sum(one.weight for one in goals) for goals in plans for goal in goals if goal.kind == kind) for kind in KINDS}
    return sorted(((kind, value / len(plans) * 100) for kind, value in sums.items() if value), key=lambda pair: -pair[1]), len(plans)
