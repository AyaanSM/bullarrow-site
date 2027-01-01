"""Turns Yahoo's figures into the ones the site shows: corrected from the companies' reports and checked.

Usage:  python correct_figures.py us    or in
        python correct_figures.py us --accept    saves although much changed since last time, after a person looked at why

Reads   data/quoted_figures.csv.gz  Yahoo's figures as they came, from fetch_data.py or fetch_india.py
        the statements, estimates and prices beside it
Writes  data/stock_data.csv         what every page reads
        data/figure_checks.json     what was compared and corrected, for the Methodology page

For India everything is in data/in/. fetch_data.py, fetch_statements.py and fetch_india.py call save() themselves, so the
site never gets figures that weren't corrected. It is run once more after fetch_estimates.py.
When a check in data_checks.py fails, nothing is saved, and the figures of the week before stay on the site.
"""

import json
import sys

import pandas as pd

import countries
import data_checks as checks
import fetch_data as source
import share_mergers
import filed_figures as figures

QUOTED, SAVED, REPORT = "quoted_figures.csv.gz", "stock_data.csv", "figure_checks.json"
MORE = "statements_more.parquet"  # the smaller US companies, which are published beside the repository


def read(path):
    return pd.read_csv(path, keep_default_na=False, na_values=[""])


def save_quoted(stocks, folder):
    """Keep Yahoo's figures as they came. The filings are compared with these, never with figures that were already corrected."""
    stocks.to_csv(folder / QUOTED, index=False, compression={"method": "gzip", "mtime": 0})


def load_statements(folder, country):
    """Every company's statements, or a message about what is missing."""
    parts = [folder / "statements.parquet"] + ([folder / MORE] if country is countries.US else [])
    missing = [part.name for part in parts if not part.exists()]
    if missing:
        return f"{', '.join(missing)} is missing (gh release download market-data -p {MORE} -D data)"
    return pd.concat([pd.read_parquet(part) for part in parts], ignore_index=True)


def save(country=countries.US, folder=None, today=None, accept=False):
    """Correct, check and save the figures. Returns a message about what went wrong, or None.

    accept leaves out the comparison with the saved file. The other checks always run.
    """
    folder = folder or source.DATA_DIR / country.folder
    today = pd.Timestamp(today or pd.Timestamp.now(tz=country.zone).tz_localize(None)).normalize()
    statements = load_statements(folder, country)
    if isinstance(statements, str):
        return statements
    quoted, estimates = read(folder / QUOTED), read(folder / "estimates.csv").set_index("ticker")
    monthly, monthly_quoted, closes = (pd.read_csv(folder / name, index_col="date") for name in ("monthly_prices.csv.gz", "monthly_closes.csv.gz", "prices.csv"))
    american = country is countries.US
    if american:
        quoted = figures.mend_year_range(quoted, closes, share_mergers.lately(today))
    stocks, done = figures.correct(quoted, statements, estimates, monthly, monthly_quoted, closes, country.benchmark, today, own_reports=american)

    table = checks.numbers(stocks)
    core = source.core_of(table.index) if american else table.index
    old = checks.numbers(read(folder / SAVED)) if (folder / SAVED).exists() else None
    problems = ([] if accept else checks.against_last_time(table, old, core)) + checks.adds_up(table)
    compared = {}
    if american:
        found, compared = checks.against_reports(checks.numbers(quoted), figures.from_reports(statements), core)
        problems += found
    for name, count in done.items():
        print(f"    {name}: {count}")
    if problems:
        return "; ".join(problems)
    source.save_csv(stocks, folder / SAVED, index=False)
    (folder / REPORT).write_text(json.dumps(checks.report(today, compared, done, problems, table), indent=1) + "\n")
    print(f"Saved the figures of {len(stocks)} companies to {folder / SAVED}")
    return None


def main():
    failed, accept = False, "--accept" in sys.argv
    for code in [word for word in sys.argv[1:] if word != "--accept"] or ["us"]:
        problem = save(countries.named(code), accept=accept)
        if problem:
            print(f"NOT SAVED: {problem}. The figures from before stay in place.")
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
