"""What top investors, analysts and insiders did with a stock lately, in plain words. No Streamlit, no network and no file access."""

import pandas as pd

import home_stories as stories
from ownership_engine import BUY, SELL

NAMES = {  # of a check that found nothing. They only name the subject, because a company with a loss passes some checks too
    "cash_gap": "Cash Behind the Profit", "negative_fcf": "Spending", "receivables": "Unpaid Bills", "inventory": "Unsold Goods", "dilution": "New Shares", "other_income": "Outside Income",
}
INSIDER_DAYS = 90
FEW = 0.2  # of the analysts


def analysts(row):
    """How many moved their profit forecast. The counts are of the past month, see forecast_changes.py."""
    if row is None:
        return ""
    total, up, down = (0 if pd.isna(row[name]) else int(row[name]) for name in ("thisAnalysts", "thisRaised", "thisCut"))
    if total < 3 or max(up, down) == 0 or max(up, down) > total:  # Yahoo sometimes counts more changes than analysts
        return ""
    if max(up, down) < FEW * total:
        return f"Few of the {total} changed their profit forecast for this year in the past month."
    most, word = (up, "raised") if up >= down else (down, "cut")
    other = f", and {min(up, down)} {'cut' if word == 'raised' else 'raised'} it" if min(up, down) else ""
    return f"{most} of {total} {word} their profit forecast for this year in the past month{other}."


def insiders(trades, money):
    """The people who run a company. trades are its open-market trades of the past INSIDER_DAYS days."""
    if not len(trades):
        return ""
    people = trades.groupby(["kind", "insider"])["value"].sum()
    bought, sold = (people[kind] if kind in people.index.get_level_values(0) else pd.Series(dtype=float) for kind in (BUY, SELL))
    say = lambda part, did: f"{len(part)} {'insider' if len(part) == 1 else 'insiders'} {did} {money(part.sum())} of shares"
    parts = [say(part, did) for part, did in ((bought, "bought"), (sold, "sold")) if len(part)]
    return f"{' and '.join(parts)} in the past three months."


def investors(moves, people, famous):
    """What the investors on Top Investors did with a stock in the newest quarter. moves has only its rows of that quarter."""
    if not len(moves):
        return ""
    end = pd.Timestamp(moves["quarter"].iloc[0])
    before, now = moves["sharesBefore"].fillna(0), moves["shares"].fillna(0)
    more, less = int((now > before).sum()), int((now < before).sum())
    parts = [f"{count} {word}" for count, word in ((more, "bought"), (less, "sold")) if count]
    if not parts:
        return ""
    parts[0] = parts[0].replace(" ", " of the investors we follow ", 1)
    text = f"At least {' and '.join(parts)} from {end - pd.DateOffset(months=2):%B} to {end:%B}."
    known = moves[moves["investor"].isin(famous)].sort_values("amount", key=abs, ascending=False)
    for row in known.itertuples():
        did = stories.what_changed(row.sharesBefore if pd.notna(row.sharesBefore) else 0, row.shares if pd.notna(row.shares) else 0)
        if did:
            who = stories.firm_name(people[row.investor])
            text += f" {who} {did.format(name='it').replace('all of its it', 'all of it').replace('of its it', 'of its shares').replace('more it', 'more shares').replace('as much it', 'as much')}."
            break
    return text


def stakes(table, people):
    """The same for India, from news reports."""
    return " ".join(f"{people[row.investor].name} held {row.stake:.2f}% at the end of {pd.Timestamp(row.quarter):%B}." for row in table.itertuples() if row.investor in people and pd.notna(row.stake) and pd.notna(row.quarter))
