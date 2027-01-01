"""Would a grade given to US stock funds years ago have sorted them by what came after? The rule was written before any result.

python fund_grade.py first    shows only the grades of 2011 to 2013. "final" opens the years kept for the end.
Reads what fetch_fund_history.py saved. Prints counts, no fund's grade."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_fund_past import BROAD, FOREIGN, OTHER_KIND, family

DATA = Path(".cache/fund-history")
SIGNS = ["low fee", "past gap", "years ahead", "low turnover", "steady"]
VERSIONS = {"all five": SIGNS, "fee alone": ["low fee"], "past return alone": ["past gap"]}
KEPT_UP, YEARS, LETTERS = -.0025, 5, list("ABCDE")
SMALLER = re.compile("MidCap|SmallCap|2000|2500|Midcap|REIT")


def load():
    numbers, texts = [], []
    for path in sorted(DATA.glob("*-num.parquet")):
        rows, sub = pd.read_parquet(path), pd.read_parquet(str(path).replace("-num", "-sub")).drop_duplicates("adsh")
        rows = rows.merge(sub[["adsh", "cik", "filed"]], on="adsh")
        rows["value"] = pd.to_numeric(rows["value"], errors="coerce")
        dims = rows["otherdims"].fillna("")
        rows["class"] = rows["class"].where(~dims.str.contains("ShareClass=C0"), dims.str.extract(r"ShareClass=(C\d+)", expand=False))
        named = dims.str.extract(r"LegalEntity=(S\d{9})", expand=False)
        rows["series"] = rows["series"].where(rows["series"].ne(""), named.fillna(""))
        alone = rows[rows["series"].ne("")].groupby("adsh")["series"].agg(lambda one: one.iloc[0] if one.nunique() == 1 else "")
        rows["series"] = rows["series"].where(rows["series"].ne(""), rows["adsh"].map(alone).fillna(""))
        numbers.append(rows.loc[rows["value"].notna() & rows["series"].ne(""), ["adsh", "tag", "ddate", "qtrs", "series", "class", "measure", "value", "cik", "filed"]])
        texts.append(pd.read_parquet(str(path).replace("-num", "-txt")).loc[lambda one: one["tag"].eq("RiskReturnHeading") & one["series"].ne(""), ["adsh", "series", "value"]].merge(sub[["adsh", "filed"]], on="adsh"))
    return pd.concat(numbers, ignore_index=True), pd.concat(texts, ignore_index=True)


def lists():
    """Each fund's name in the SEC's list of each year."""
    found = []
    for path in DATA.glob("*.csv"):
        one = pd.read_csv(path, dtype=str, keep_default_na=False, encoding_errors="replace", on_bad_lines="skip", header=None, names=range(20))
        top = next(at for at in range(12) if one.iloc[at].str.contains(r"series.?name", case=False).any())  # some lists open with a title
        one, heads = one.iloc[top + 1:], one.iloc[top]
        one.columns = [re.sub(r"[\W_]+", " ", str(name)).strip().title().replace(" Id", " ID") for name in heads]
        one = one.loc[:, ~one.columns.duplicated()]
        year = re.search(r"20\d\d", path.name)
        if {"Series ID", "Series Name"} <= set(one.columns):
            found.append(one.drop_duplicates("Series ID")[["Series ID", "Series Name"]].assign(year=int(year[0]) if year else 2016))
        else:
            print("list not read", path.name, list(one.columns)[:8])
    return pd.concat(found).rename(columns={"Series ID": "series", "Series Name": "name"}).sort_values("year")


def prepare(numbers):
    old = numbers["tag"].str.extract(r"^AnnualReturn((?:19|20)\d\d)$", expand=False)
    new = numbers["tag"].str.fullmatch("AnnlRtrPct", case=False)
    bars = numbers[old.notna() | new].assign(year=old.where(old.notna(), numbers["ddate"].str[:4]))
    bars["year"] = bars["year"].astype(int)
    bars = bars[bars["value"].abs().lt(3) & (bars["year"] < bars["filed"].str[:4].astype(int))]
    size = bars.groupby(["adsh", "series", "class"])["year"].transform("count")
    bars = bars.assign(size=size).sort_values(["adsh", "series", "size", "class"], ascending=[True, True, False, True])
    one_class = bars.drop_duplicates(["adsh", "series"])[["adsh", "series", "class"]]
    bars = bars.merge(one_class, on=["adsh", "series", "class"]).drop_duplicates(["adsh", "series", "year"])
    last = bars.groupby(["adsh", "series"])["year"].max().rename("last").reset_index()
    one_year = numbers["tag"].eq("AverageAnnualReturnYear01") | (numbers["tag"].str.fullmatch("AvgAnnlRtrPct", case=False) & numbers["qtrs"].eq("4"))
    said = numbers[numbers["measure"].fillna("").ne("")].copy()
    known = {word: family(word) for word in said["measure"].unique()}
    said["family"] = said["measure"].map(known)
    said = said[said["family"].ne("")]
    index = said[one_year.reindex(said.index)].merge(last, on=["adsh", "series"])
    index = index.groupby(["family", "last"])["value"].agg(["median", "count"]).reset_index()
    index = index[index["count"] >= 5].set_index(["family", "last"])["median"]
    fee = numbers[numbers["tag"].isin(["ExpensesOverAssets", "NetExpensesOverAssets"])].pivot_table(index=["series", "class", "adsh", "filed"], columns="tag", values="value", aggfunc="last").reset_index()
    fee["fee"] = fee["NetExpensesOverAssets"].fillna(fee["ExpensesOverAssets"])
    fee = fee[fee["fee"].between(0, .15)]
    turnover = numbers[numbers["tag"].str.contains("PortfolioTurnover", case=False) & numbers["value"].between(0, 30)]
    return bars, index, said[["series", "filed", "family"]].drop_duplicates(), fee, turnover


def cheapest(fees, by):
    """The lowest fee among a fund's share classes. A class at 0.00% is mostly one that only the company's own funds and accounts can hold, so it counts only where no class costs anything."""
    return fees.assign(fee=fees["fee"].where(fees["fee"] > 0)).groupby(by)["fee"].min().fillna(0)


def older_years(bars, index, said, fee, names):
    """The years of an index that no fund states, from the middle of the funds that copy it."""
    copies = names[names["name"].str.contains(r"\bindex\b", case=False) & ~names["name"].str.contains(r"enhanced|plus|\bex\b|equal|advantage", case=False) & ~names["name"].str.contains(OTHER_KIND)]["series"].unique()
    families = said[said["series"].isin(copies)].groupby("series")["family"].agg(lambda one: list(dict.fromkeys(one)))
    families = families[families.map(lambda one: "Bonds" not in one)].map(lambda one: next((name for name in one if name not in BROAD), one[0]))
    own = bars[bars["series"].isin(families.index)].sort_values("filed").drop_duplicates(["series", "year"])
    own = own.assign(family=own["series"].map(families), gross=own["value"] + own["series"].map(fee.groupby("series")["fee"].min()).fillna(0))
    made = own.groupby(["family", "year"])["gross"].agg(["median", "count"])
    made = made[made["count"] >= 3]["median"]
    both = made.index.intersection(index.index)
    print("copies against what funds say, middle difference", round((made[both] - index[both]).abs().median(), 4), "over", len(both), "index years; added", len(made.index.difference(index.index)))
    print("S&P 500 before 2010", (made.get("S&P 500", pd.Series(dtype=float)).loc[lambda one: one.index < 2010] * 100).round(1).to_dict())
    return pd.concat([index, made[made.index.difference(index.index)]]).sort_index()


def grade_year(year, numbers_last, bars, index, said, fee, turnover, names, companies):
    """One row for each fund as known on June 30 of the year, with its signs and what came after."""
    until, since = f"{year}0630", f"{year - 1}0301"
    then = lambda rows: rows[rows["filed"].between(since, until)]
    families = then(said).sort_values("filed").groupby("series")["family"].agg(lambda one: list(dict.fromkeys(one)))
    families = families[families.map(lambda one: "Bonds" not in one)]
    called = names[names["year"] <= max(year, 2011)].drop_duplicates("series", keep="last").set_index("series")["name"]
    called = pd.concat([called, names.drop_duplicates("series").set_index("series")["name"].loc[lambda one: ~one.index.isin(called.index)]])
    funds = pd.DataFrame({"families": families}).join(called.rename("name"))
    funds = funds[funds["name"].notna() & ~funds["name"].fillna("").str.contains(OTHER_KIND)]
    funds["index"] = funds["families"].map(lambda one: next((name for name in one if name not in BROAD), one[0]))
    funds["kind"] = np.where(funds["index"].str.startswith(FOREIGN), "foreign", np.where(funds["index"].str.contains(SMALLER), "US smaller", "US large"))
    fees = then(fee).sort_values("filed").drop_duplicates(["series", "class"], keep="last")
    fees = cheapest(fees, "series")
    funds["fee"] = fees
    funds = funds[funds["fee"].notna()].copy()
    funds["turnover"] = then(turnover).sort_values("filed").drop_duplicates("series", keep="last").set_index("series")["value"]
    newest = then(bars).sort_values("filed").drop_duplicates("series", keep="last").set_index("series")["adsh"]
    past = then(bars)
    past = past[past["adsh"].eq(past["series"].map(newest)) & past["series"].isin(funds.index)]
    theirs = pd.MultiIndex.from_arrays([past["series"].map(funds["index"]), past["year"]])
    past = past.assign(gap=past["value"].to_numpy() - index.reindex(theirs).to_numpy()).dropna(subset=["gap"])
    recent = past[past["year"].between(year - 5, year - 1)].groupby("series")["gap"]
    funds["past gap"] = recent.mean()[recent.count() >= 3]
    all_years = past[past["year"].between(year - 10, year - 1)].groupby("series")["gap"]
    enough = all_years.count() >= 3
    funds["years ahead"], funds["steady"] = all_years.agg(lambda one: (one > 0).mean())[enough], all_years.min()[enough]
    funds["low fee"], funds["low turnover"] = -funds["fee"], -funds["turnover"]
    for sign in SIGNS:
        funds[f"rank {sign}"] = funds.groupby("kind")[sign].rank(pct=True).fillna(.5)
    after = bars[bars["series"].isin(funds.index) & bars["year"].between(year + 1, year + YEARS)].sort_values("filed").drop_duplicates(["series", "year"])
    theirs = pd.MultiIndex.from_arrays([after["series"].map(funds["index"]), after["year"]])
    after = after.assign(theirs=index.reindex(theirs).to_numpy()).dropna(subset=["theirs"])
    whole = after.groupby("series").agg(own=("value", lambda one: (1 + one).prod()), index=("theirs", lambda one: (1 + one).prod()), years=("year", "count"))
    whole = whole[whole["years"].eq(YEARS)]
    funds["gap after"] = whole["own"].clip(lower=0) ** (1 / YEARS) - whole["index"] ** (1 / YEARS)
    funds.loc[~(whole["own"].reindex(funds.index).clip(lower=0) ** (1 / YEARS) - 1).between(-.6, .6), "gap after"] = np.nan
    there = numbers_last.reindex(funds.index) >= f"{year + YEARS + 1}0101"
    funds["result"] = np.where(~there, "gone", np.where(funds["gap after"].isna(), "no figure", np.where(funds["gap after"] >= KEPT_UP, "kept up", "behind")))
    funds["company"], funds["year"] = companies.reindex(funds.index), year
    return funds


def graded(funds, signs):
    score = funds[[f"rank {sign}" for sign in signs]].mean(axis=1)
    place = score.groupby([funds["year"], funds["kind"]]).rank(pct=True, method="first")
    return pd.cut(place, [0, .2, .4, .6, .8, 1], labels=LETTERS[::-1]).astype(str)


def table(funds, letters):
    rows = funds.assign(grade=letters)
    known = rows[rows["result"].ne("no figure")]
    out = known.groupby("grade").agg(funds=("result", "size"), kept_up=("result", lambda one: (one == "kept up").mean() * 100), gone=("result", lambda one: (one == "gone").mean() * 100), ahead=("gap after", lambda one: 0))
    out["ahead"] = known.assign(up=(known["gap after"] > 0) & known["result"].ne("gone")).groupby("grade")["up"].mean() * 100
    out["middle gap of the rest"] = known[known["result"].ne("gone")].groupby("grade")["gap after"].median() * 100
    out["fee"] = known.groupby("grade")["fee"].median() * 100
    return out.round(2)


def spread(known, column="ok"):
    return known.loc[known["grade"].eq("A"), column].mean() - known.loc[known["grade"].eq("E"), column].mean()


def judge(funds, title, times=1000):
    print(f"\n######## {title}: {len(funds):,} grades, {funds.index.nunique():,} funds, results {funds['result'].value_counts().to_dict()}")
    found, boot = {}, {}
    draw = np.random.default_rng(7)
    codes, companies = pd.factorize(funds["company"].fillna("?"))
    weights = [np.bincount(draw.integers(0, len(companies), len(companies)), minlength=len(companies)) for _ in range(times)]
    for name, signs in VERSIONS.items():
        letters = graded(funds, signs)
        print(f"\n== {name}\n{table(funds, letters).to_string()}")
        known = funds.assign(grade=letters, ok=funds["result"].eq("kept up") * 100.0, company_code=codes)[funds["result"].ne("no figure").to_numpy()]
        found[name] = spread(known)
        a, e, ok, code = (known["grade"].eq("A").to_numpy(), known["grade"].eq("E").to_numpy(), known["ok"].to_numpy(), known["company_code"].to_numpy())
        boot[name] = np.array([np.average(ok[a], weights=one[code[a]]) - np.average(ok[e], weights=one[code[e]]) for one in weights])
        years = {int(year): round(spread(part), 1) for year, part in known.groupby("year")}
        kinds = {kind: round(spread(part), 1) for kind, part in known.groupby("kind")}
        print(f"A minus E {found[name]:.1f} points, range of chance {np.percentile(boot[name], 2.5):.1f} to {np.percentile(boot[name], 97.5):.1f}; by year {years}; by kind {kinds}")
    more = boot["all five"] - boot["fee alone"]
    print(f"\nall five over fee alone {found['all five'] - found['fee alone']:.1f} points, range {np.percentile(more, 2.5):.1f} to {np.percentile(more, 97.5):.1f}")
    print("\n== each sign alone, A minus E on kept up")
    for sign in SIGNS:
        known = funds.assign(grade=graded(funds, [sign]), ok=funds["result"].eq("kept up") * 100.0)[funds["result"].ne("no figure").to_numpy()]
        print(f"   {sign}: {spread(known):.1f}, share of funds with this sign {funds[sign].notna().mean():.0%}")


def main():
    numbers, _ = load()
    names = lists()
    print(f"{len(numbers):,} figures of {numbers['series'].nunique():,} funds; lists of {sorted(names['year'].unique())}")
    bars, index, said, fee, turnover = prepare(numbers)
    print("yearly returns by year", bars.drop_duplicates(["series", "year"])["year"].value_counts().sort_index().to_dict())
    print((index.unstack("last") * 100).round(1).dropna(axis=1, how="all").to_string())
    index.index = index.index.set_names(["family", "year"])
    index = older_years(bars, index, said, fee, names)
    last, companies = numbers.groupby("series")["filed"].max(), numbers.drop_duplicates("series").set_index("series")["cik"]
    make = lambda years: pd.concat([grade_year(year, last, bars, index, said, fee, turnover, names, companies) for year in years])
    if sys.argv[1:] == ["final"]:
        judge(make(range(2018, 2021)), "FINAL, grades of 2018 to 2020")
        judge(make(range(2014, 2018)), "EXTRA, grades of 2014 to 2017")
    funds = make(range(2011, 2014))
    judge(funds, "FIRST LOOK, grades of 2011 to 2013")
    print(funds.groupby("year")["kind"].value_counts().to_string())
    odd = funds.dropna(subset=["gap after"])
    print("largest gaps after\n", pd.concat([odd.nlargest(8, "gap after"), odd.nsmallest(8, "gap after")])[["name", "index", "year", "gap after"]].to_string())


if __name__ == "__main__":
    main()
