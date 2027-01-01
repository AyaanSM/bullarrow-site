"""Official monthly sales of US stores, restaurants, factories and wholesalers, from the Census Bureau's surveys. They are out weeks before the companies report.

Pure logic: no Streamlit, no network. fetch_monthly_sales.py renews data/monthly_sales.csv, a column for each kind of business and a row for each month, in
millions of dollars, adjusted for the season and the number of trading days. docs/company-signs.md has the rules.
"""

import csv
import io

import pandas as pd

# Our industries, what the Census Bureau counts that is closest to them, and the codes that are added up for it
INDUSTRIES = {
    "Stores": ("Stores, without car dealers and gas stations", ["442", "443", "444", "445", "446", "448", "451", "452", "453", "454"]), "Restaurants": ("Restaurants and bars", ["722"]), "Clothes and Shoes": ("Clothing and shoe stores", ["448"]),
    "Home Goods": ("Furniture and home stores", ["442"]), "Cars and Parts": ("Car and parts factories", ["MVP"]), "Machinery": ("Machinery factories", ["33S"]), "Chips and Electronics": ("Computer and electronics factories", ["34S"]),
    "Computers and Networks": ("Computer and network equipment factories", ["CRP", "34X"]), "Electrical Equipment": ("Electrical equipment factories", ["35S"]), "Defense, Aircraft": ("Aircraft factories, civil and defense", ["NAP", "DAP"]),
    "Mining and Metals": ("Metal producers", ["31S"]), "Lab and Test Tools": ("Measuring and medical instrument factories", ["34K"]), "Chemicals": ("Chemical factories, medicines included", ["25S"]), "Medicines": ("Medicine factories", ["25B"]),
    "Food and Drinks": ("Food and drink factories", ["11S", "12A"]), "Paper and Packaging": ("Paper and packaging factories", ["22S"]), "Oil and Gas": ("Refineries and coal products", ["24S"]), "Wholesale": ("Wholesalers", ["42"]),
}
STORES = {"Online and Mail Order": "454", "Groceries and Drinks": "445", "Supermarkets, Clubs and Department Stores": "452", "Drugstores and Personal Care": "446", "Building and Garden": "444", "Clothing and Shoes": "448", "Furniture and Home": "442", "Electronics and Appliances": "443", "Sports, Hobbies and Books": "451", "Car and Parts Dealers": "441", "Gas Stations": "447"}
# The surveys. Where two have the same code, the one that was renewed last counts: the early one is out sooner, the full one corrects it
SURVEYS = {"MARTS": "stores", "M3ADV": "factories", "M3": "factories", "MWTS": "wholesale"}
CODES = {code for _, codes in INDUSTRIES.values() for code in codes} | set(STORES.values())
SINCE = 2010
CLOSE, PARTLY = 0.75, 0.45  # how closely the listed companies' growth went with it
UNUSUAL = (2020, 2021)  # the pandemic moved everything together, so these years would make every pair look close
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def read(text):
    """One survey's file: {code: {month: millions}} and the day it was renewed. A file has several tables under each other, each with a title and an empty line after it."""
    text = text.replace("\r", "")

    def part(title):
        lines = text[text.index(f"\n{title}\n") + len(title) + 2:].split("\n")
        return list(csv.DictReader(lines[:lines.index("")] if "" in lines else lines))

    text = "\n" + text
    codes = {row["cat_idx"]: row["cat_code"] for row in part("CATEGORIES")}
    kinds = {row["dt_idx"] for row in part("DATA TYPES") if row["dt_code"] in ("SM", "VS")}  # sales of stores and wholesalers, shipments of factories
    names = {row["per_idx"]: f"{row['per_name'][4:]}-{MONTHS.index(row['per_name'][:3]) + 1:02}" for row in part("TIME PERIODS")}
    day = text[text.index("\nDATA UPDATED ON\n"):].split("\n")[2].split(",")[1].split()[0]
    found = {}
    for row in part("DATA"):
        code, month = codes.get(row["cat_idx"]), names[row["per_idx"]]
        if code in CODES and row["dt_idx"] in kinds and row["is_adj"] == "1" and row.get("et_idx", "0") == "0" and int(month[:4]) >= SINCE:
            try:
                found.setdefault(code, {})[month] = float(row["val"])
            except ValueError:
                continue  # "NA" or "(S)": not told
    return found, f"{pd.to_datetime(day, format='%d-%b-%y'):%Y-%m-%d}"


def together(surveys):
    """surveys: {name: what read() gives}. The table to keep, and {kind: [newest month, day it was out]}."""
    columns, days = {}, {}
    for name, (found, day) in sorted(surveys.items(), key=lambda one: one[1][1]):
        for code, values in found.items():
            columns[code] = columns.get(code, {}) | values
        days[SURVEYS[name]] = day
    table = pd.DataFrame(columns).sort_index().sort_index(axis=1)
    table.index.name = "month"
    return table, days


def problems(table, before=None):
    """Why a new table isn't to be trusted. Empty when all is well."""
    found = [f"{code} is missing" for code in sorted(CODES - set(table.columns))]
    if found:
        return found
    if table.index.duplicated().any() or (table.min() <= 0).any():
        found.append("a month twice, or sales of nothing")
    found += [f"{code} has holes" for code in table if table[code].loc[: table[code].last_valid_index()].isna().any()]
    if before is not None:
        if len(table) < len(before):
            found.append("it has fewer months than the one we have")
        moved = (table.reindex_like(before) / before - 1).abs().median()
        found += [f"{code} was changed by {100 * value:.0f}% in all years" for code, value in moved.items() if value > 0.1]
    return found


def growth(sales, months):
    """Sales of these months together against the same ones a year before, in percent. None where one isn't out."""
    earlier = [str(pd.Period(month, "M") - 12) for month in months]
    if not months or not {*months, *earlier} <= set(sales.index):
        return None
    now, was = sales[months].sum(skipna=False), sales[earlier].sum(skipna=False)
    return None if pd.isna(now) or pd.isna(was) else 100 * (now / was - 1)


def of_quarter(quarter):
    return [str(month) for month in pd.period_range(pd.Period(quarter).start_time, periods=3, freq="M")]


def closeness(sales, quarters, middles):
    """How the first two months of a quarter went with the typical growth that the listed companies reported for it later: 1 always together, 0 not at all."""
    pairs = [(growth(sales, of_quarter(quarter)[:2]), middle) for quarter, middle in zip(quarters, middles) if int(quarter[:4]) not in UNUSUAL]
    pairs = pd.DataFrame([pair for pair in pairs if None not in pair])
    return float(pairs[0].corr(pairs[1])) if len(pairs) >= 20 else None


def so_far(table, days, quarter, found):
    """What visitor_tools/industries.js says about a quarter that the companies haven't reported yet. found: the counts of industry_sales.longer()."""
    months, before = of_quarter(quarter), of_quarter(pd.Period(quarter) - 1)
    number = lambda value: None if value is None else round(value, 1)

    def line(codes):
        sales = table[codes].sum(axis=1, skipna=False).dropna()
        out = [month for month in months if month in sales.index]
        return sales, [number(growth(sales, before)), [number(growth(sales, [month])) for month in out], number(growth(sales, out))]

    industries = []
    for name, (counted, codes) in INDUSTRIES.items():
        if name not in found["industries"]:
            continue
        sales, told = line(codes)
        close = closeness(sales, found["quarters"], found["industries"][name]["middle"])
        if told[2] is not None:
            industries.append([name, counted, *told, None if close is None else 2 if close >= CLOSE else 1 if close >= PARTLY else 0])
    return {"industries": industries, "stores": [[name, *line([code])[1]] for name, code in STORES.items() if line([code])[1][2] is not None], "days": days}


def save(table, days, path):
    out = io.StringIO()
    out.write("# " + ", ".join(f"{kind} {day}" for kind, day in sorted(days.items())) + "\n")
    table.to_csv(out, float_format="%.0f")
    path.write_text(out.getvalue())


def load(path):
    with open(path) as file:
        days = dict(one.split() for one in file.readline().lstrip("# ").split(", "))
        return pd.read_csv(file, index_col="month", dtype={"month": str}), days
