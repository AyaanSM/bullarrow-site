"""What our popular funds and the 1,000 largest others cost, own and return, from their own reports to the SEC. Takes about 25 minutes.

Usage:  python fetch_fund_reports.py

    Form N-PORT                  everything a fund owns, once a quarter, public about two months after it ends
    prospectus data sets         the fees of all US funds and ETFs
    N-PORT data sets             the size of every fund, and its return in each month of the past five years
    series and class list        what each fund and each of its share classes is called
    fails-to-deliver lists       which symbol a CUSIP number belongs to

Writes  data/fund_reports.json          what the pages of the funds show
        .cache/fund-reports/*.parquet   every holding of these reports and every fee, for our own records
        .cache/fund-check/check-up.bin  every company in each fund, for the admins' check-up (fund_check.py)

www.sec.gov only answers with SEC_USER_AGENT set. Trusts for gold, silver and bitcoin file neither form, and keep a page without this.
"""

import io
import json
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import build_fund_check
import fetch_institutions as institutions
import fund_report as report
import institution_history as history
import more_funds as more
import sec_filings

DATA_DIR = institutions.DATA_DIR
OUT = DATA_DIR / "fund_reports.json"
KEEP = sec_filings.BASE_DIR / ".cache" / "fund-reports"
TICKERS = "https://www.sec.gov/files/company_tickers_mf.json"
FEES_PAGE = "https://www.sec.gov/data-research/sec-markets-data/mutual-fund-prospectus-riskreturn-summary-data-sets"
LIST = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={}&type=NPORT-P&dateb=&owner=include&count=10&output=atom"
SETS_PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets"
NAMES_PAGE = "https://www.sec.gov/data-research/sec-markets-data/investment-company-series-class-information"
QUARTERS = more.MONTHS // 3 + 3  # of N-PORT data sets, as a fund's quarter can end two months before the set's
SPOKEN = ("ObjectivePrimaryTextBlock",)
TURNOVER = "PortfolioTurnoverRate"
BY_NUMBER = {"SPY": "0000884394", "DIA": "0001041130"}  # trusts without the series that other funds have, by company number
MONTHS = 16  # every fund renews its prospectus once a year


def read(url):
    answer = sec_filings._get(url)
    return answer.content if answer else None


def recent_sets(links, today):
    """The data sets of the past MONTHS months. They are named by quarter, as in 2026q2_rr1.zip, and since late 2026 by month."""
    found = []
    for link in links:
        if name := re.search(r"/(\d{4})(?:q([1-4])|[-_]?(\d\d))_rr1\.zip$", link):
            month = int(name[2]) * 3 if name[2] else int(name[3])
            if pd.Period(year=int(name[1]), month=month, freq="M") > pd.Period(today, freq="M") - MONTHS:
                found.append(link)
    return found


def table(pack, name, **options):
    path = next(item for item in pack.namelist() if item.lower().endswith(f"{name}.tsv".lower()))
    return pd.read_csv(pack.open(path), sep="\t", dtype=str, keep_default_na=False, quoting=3, on_bad_lines="skip", **options)


def read_prospectuses(today):
    """(the newest fee of each share class, the goal of each fund, how much of each fund is replaced in a year, the returns it names)."""
    numbers, words, sent = [], [], []
    for link in recent_sets(institutions.links(FEES_PAGE), today):
        with zipfile.ZipFile(io.BytesIO(institutions.download(link))) as pack:
            numbers.append(table(pack, "num").loc[lambda rows: rows["tag"].isin([report.FEE, report.NET_FEE, TURNOVER, more.AVERAGE, *report.CHARGES]), ["adsh", "tag", "series", "class", "value", "qtrs", "measure", "otherdims"]])
            words.append(table(pack, "txt").loc[lambda rows: rows["tag"].isin(SPOKEN), ["adsh", "series", "value"]])
            sent.append(table(pack, "sub")[["adsh", "cik", "filed"]])
        print(f"{link.rsplit('/', 1)[-1]}: {len(numbers[-1]):,} fees", flush=True)
    numbers, words, sent = (pd.concat(one, ignore_index=True) for one in (numbers, words, sent))
    newest = lambda rows: rows[rows["series"].ne("")].merge(sent.drop_duplicates("adsh")[["adsh", "filed"]], on="adsh").sort_values("filed", kind="stable").drop_duplicates("series", keep="last").set_index("series")["value"]
    return report.newest_fees(numbers, sent), newest(words), pd.to_numeric(newest(numbers[numbers["tag"].eq(TURNOVER)]), errors="coerce").dropna(), more.said_of(numbers.merge(sent.drop_duplicates("adsh")[["adsh", "filed"]], on="adsh"))


def read_sizes_and_months(known):
    """(every fund with a symbol by size, the monthly returns that their share classes reported)."""
    def one_set(link):
        with zipfile.ZipFile(io.BytesIO(institutions.download(link))) as pack:
            sent = table(pack, "SUBMISSION", usecols=["ACCESSION_NUMBER", "FILING_DATE", "REPORT_DATE"])
            facts = table(pack, "FUND_REPORTED_INFO", usecols=["ACCESSION_NUMBER", "SERIES_NAME", "SERIES_ID", "NET_ASSETS"]).merge(table(pack, "REGISTRANT", usecols=["ACCESSION_NUMBER", "REGISTRANT_NAME"]))
            months = table(pack, "MONTHLY_TOTAL_RETURN").merge(sent)
        return facts, months[months["CLASS_ID"].isin(known["classId"])]

    with ThreadPoolExecutor(3) as pool:
        sets = list(pool.map(one_set, institutions.links(SETS_PAGE)[:QUARTERS]))
    sizes = sets[0][0].assign(size=lambda rows: pd.to_numeric(rows["NET_ASSETS"], errors="coerce"))
    months = pd.concat([one for _, one in sets], ignore_index=True)
    return sizes[sizes["SERIES_ID"].isin(known["seriesId"])].sort_values("size", ascending=False).drop_duplicates("SERIES_ID"), more.by_month(months)


def pick_more(sizes, known, fees, goals, ours, sound):
    """{ticker: its facts} of the largest funds that anybody can buy, without the series in ours."""
    link = re.search(r'href="([^"]+\.csv)"', institutions.download(NAMES_PAGE).decode("utf8", "replace"))[1]
    names = pd.read_csv(io.BytesIO(institutions.download(institutions.SITE + link if link.startswith("/") else link)), dtype=str, keep_default_na=False)
    called, classes = names.drop_duplicates("Series ID").set_index("Series ID")["Series Name"], names.drop_duplicates("Class ID").set_index("Class ID")["Class Name"]
    symbols, found = known.drop_duplicates("classId").groupby("seriesId"), {}
    for fund in sizes.itertuples():
        if len(found) == more.MOST:
            break
        rows = symbols.get_group(fund.SERIES_ID)
        sold = [(classes.get(row.classId, ""), row.symbol, float(fees.at[row.classId, "fee"])) for row in rows.itertuples() if row.classId in fees.index and more.our_ticker(row.symbol)]
        if fund.SERIES_ID not in ours and sold and (facts := more.facts_of(called.get(fund.SERIES_ID, fund.SERIES_NAME), fund.REGISTRANT_NAME, goals.get(fund.SERIES_ID, ""), sold, sound)):
            found[facts.pop("ticker")] = {"series": fund.SERIES_ID, "size": round(fund.size / 1e9, 2)} | facts
    return found


def newest_reports(who):
    """The two newest reports of a fund on different days, as (facts, holdings, address)."""
    found = []
    for link in re.findall(r"<filing-href>(.*?)</filing-href>", (read(LIST.format(who)) or b"").decode("utf8", "replace")):
        if content := read(link.rsplit("/", 1)[0] + "/primary_doc.xml"):
            facts, holdings = report.read_holdings(content)
            if len(holdings) and facts["repPdDate"] not in [one["repPdDate"] for one, *_ in found]:
                found.append((facts, holdings, link))
        if len(found) == 2:
            break
    return sorted(found, key=lambda one: one[0]["repPdDate"], reverse=True)


def costs_of(ticker, known, fees, all_fees):
    """What a fund's prospectus says about its cost, or {} for one that we haven't read."""
    if ticker not in known.index or (key := known.loc[ticker, "classId"]) not in fees.index:
        return {}
    one = fees.loc[key]
    return {
        "fee": round(float(one["fee"]), 6), "charge": round(float(one["charge"]), 4), "cheaperThan": round(float((all_fees > one["fee"] + 1e-9).mean()), 4), "feeDay": f"{pd.Timestamp(one['filed']):%Y-%m-%d}",
        "feeLink": f"https://www.sec.gov/Archives/edgar/data/{one['cik']}/{one['adsh'].replace('-', '')}/{one['adsh']}-index.htm",
    }


def main():
    today = pd.Timestamp.now().normalize()
    listed = pd.read_csv(DATA_DIR / "funds.csv", keep_default_na=False, na_values=[""])
    known = json.loads(read(TICKERS))
    symbols = pd.DataFrame(known["data"], columns=known["fields"]).drop_duplicates("symbol")
    known = symbols.set_index("symbol")
    series = {ticker: known.loc[ticker, "seriesId"] for ticker in listed["ticker"] if ticker in known.index} | BY_NUMBER
    print("Not at the SEC under this symbol:", sorted(set(listed["ticker"]) - set(series)), flush=True)

    fees, goals, turnover, said = read_prospectuses(today)
    all_fees = report.all_funds(fees)
    funds = {ticker: {"series": who} | (costs_of(ticker, known, fees, all_fees) or {"fee": round(float(listed.set_index("ticker").loc[ticker, "expenseRatio"]), 6)}) for ticker, who in series.items()}  # two trusts don't file their fee as data
    sizes, months = read_sizes_and_months(symbols)
    sisters = {key: list(found) for found in known.groupby("seriesId")["classId"].unique() for key in found}
    shown = more.sound_of(months, said, fees["charge"].to_dict(), sisters)
    sound = lambda ticker: shown(known.loc[ticker, "classId"])
    others = pick_more(sizes, symbols, fees, goals, set(series.values()), sound)
    for ticker, one in list(others.items()):
        if (agrees := sound(ticker)) is not True:
            print(f"{ticker} {one['name']}: no returns shown, they {'can not be compared with' if agrees is None else 'differ from'} the prospectus", flush=True)
            others[ticker] = one | {"silent": "new" if agrees is None else "differs"}
    print(f"{len(others)} more funds, down to ${min(one['size'] for one in others.values())}B", flush=True)
    funds |= {ticker: one | costs_of(ticker, known, fees, all_fees) | ({"turnover": round(float(turnover[one["series"]]), 4)} if one["series"] in turnover else {}) for ticker, one in others.items()}

    ours = list(dict.fromkeys(series.values()))
    with ThreadPoolExecutor(4) as pool:
        reports = {who: found for who, found in zip([*ours, *(one["series"] for one in others.values())], pool.map(newest_reports, [*ours, *(one["series"] for one in others.values())])) if found}
    print(f"{len(reports)} of {len(ours) + len(others)} funds have a report on what they own", flush=True)
    late = [[*row, pd.Timestamp(facts["repPdDate"])] for found in reports.values() for facts, *_ in reversed(found) for row in facts.get("returns", [])]
    months = more.join(months, late)
    for ticker, one in others.items():
        funds[ticker] |= {} if one.get("silent") else more.growth_of(months.get(known.loc[ticker, "classId"]))

    flat = report.name_companies([holdings for found in reports.values() for _, holdings, _ in found])
    spelled = pd.concat([table.loc[table["company"].ne(""), ["company", "name"]] for table in flat]).assign(name=lambda rows: rows["name"].map(report.plain_name)).drop_duplicates()
    print("Most names for one company:", {key: list(rows["name"])[:12] for key, rows in sorted(spelled.groupby("company"), key=lambda one: -len(one[1]))[:12]}, flush=True)
    left, summaries = iter(flat), {}
    KEEP.mkdir(parents=True, exist_ok=True)
    for who, found in reports.items():
        tables = [next(left) for _ in found]
        facts, _, link = found[0]
        summaries[who] = {"day": facts["repPdDate"], "link": link, **({"before": found[1][0]["repPdDate"]} if len(found) > 1 else {})}, report.summary(*tables)
        for (one, *_), rows in zip(found, tables):
            rows.to_parquet(KEEP / f"{who}-{one['repPdDate']}.parquet", index=False)
    fees.reset_index().to_parquet(KEEP / "fees.parquet", index=False)
    pd.DataFrame(months).rename_axis("month").pipe(lambda rows: rows.set_axis(rows.index.astype(str))).to_parquet(KEEP / "months.parquet")

    stocks = pd.read_csv(DATA_DIR / "stock_data.csv", keep_default_na=False, na_values=[""], usecols=["ticker", "company", "sector"]).set_index("ticker")
    sectors, stocks = stocks["sector"].dropna().to_dict(), stocks["company"]
    tickers = history.symbols_of(institutions.read_fails(institutions.links(institutions.FAILS_PAGE)[:institutions.FAILS_FILES]), stocks.index)
    names = report.best_names(flat, tickers, stocks.to_dict())
    result = {
        "made": f"{today:%Y-%m-%d}", "market": {"funds": len(all_fees), "median": round(float(all_fees.median()), 5)}, "symbols": more.other_symbols(symbols, {ticker: one["series"] for ticker, one in funds.items()}),
        **report.for_pages(funds, summaries, names, set(ours), sectors),
    }
    for ticker, one in funds.items():
        if ticker in series and one.get("fee") is not None and abs(one["fee"] - (yahoo := listed.set_index("ticker")["expenseRatio"].get(ticker, one["fee"]))) > .0003:
            print(f"{ticker}: {one['fee']:.3%} at the SEC, {yahoo:.3%} at Yahoo", flush=True)
    more.leave_out(result, series)
    if wrong := report.problems(result, len(series), len(others)):
        sys.exit("The old file stays. " + " ".join(wrong))
    OUT.write_text(json.dumps(result, separators=(",", ":"), ensure_ascii=False).replace('},"', '},\n"') + "\n")
    number = {company: at for at, company in enumerate(names)}  # every company, where the file above only has the large ones
    build_fund_check.save(result | {"companies": [list(one) for one in names.values()]}, {who: {number[company]: share for company, share in found["held"].items()} for who, (_, found) in summaries.items()})
    print(f"Saved {len(funds)} funds, {OUT.stat().st_size / 1000:,.0f} KB")


if __name__ == "__main__":
    main()
