"""The news reporter: looks for new market news, company headlines and SEC filings day and night, and passes them on to the site.

Usage:  python fetch_feed.py --watch               until GitHub's limit, then the next run takes over (company-news.yml)
        python fetch_feed.py --out folder          one look, written to a folder. Publishes nothing

Reads   the SEC's list of the latest filings, every minute
        the GDELT Project's list of news articles, a new file every 15 minutes
        the feeds of the Fed and of the offices that publish the US economic figures, every 5 minutes
Writes  company_news.json.gz    headlines for each company, for the stock pages (company_news.py)
        news_feed.json.gz       the newest items for each country, for Home (news_feed.py)
                                and what came out of results and economic reports, beside what was expected (outcomes.py)
        feed_us.json, feed_in.json    the few that Home shows, for pages that are already open. Only in the private storage

A source that doesn't answer is asked again at the next look, and the others go on without it. This runs all week, also when no
market is open, so it also starts the jobs that follow the markets where GitHub forgot to (market_jobs.py).
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import requests

import company_news as news
import fetch_market
import fetch_news
import insider_reports
import market_files
import market_jobs
import market_today
import news_feed as feed
import outcomes
import sec_filings
import wording
from fetch_data import DATA_DIR, core_of
from yfinance.data import YfData

EVERY = 60  # seconds from one look to the next
LIMIT = 5.5 * 3600  # GitHub stops a job after six hours
OFFICIAL_EVERY, CLOCK_EVERY, DRAW_EVERY = 300, 600, 3600
SAVE_EVERY, SAVE_ANYWAY = 120, 1800  # seconds between two copies in the release, with something new and without
FIRST = 24 * 3600  # how far the first run of all looks back
TIMEOUT = 40

LATEST = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type={}&owner={}&start={}&count=100&output=atom"
REPORT = "https://www.sec.gov/Archives/edgar/data/{}/{}.txt"
LISTS = (("8-K", "exclude"), ("NT+10", "exclude"), ("SC+TO-T", "exclude"), ("SCHEDULE+13D", "exclude"), ("4", "only"))
MOST_PAGES = 12  # of one list in one look
KEPT_NUMBERS = 6000  # of reports that were read already
PAUSE = 0.15  # seconds, as the SEC allows ten requests a second
OFFICIAL = {
    "Federal Reserve": "https://www.federalreserve.gov/feeds/press_monetary.xml",
    "Bureau of Economic Analysis": "https://apps.bea.gov/rss/rss.xml",
    **{f"Bureau of Labor Statistics ({name})": f"https://www.bls.gov/feed/{name}.rss" for name in ("cpi", "empsit", "ppi", "jolts")},
}
FED = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
# Where each report is found: its text to compare the figure with, and the page for people. Others are only linked
RELEASES = {
    "Consumer Inflation": ("https://www.bls.gov/news.release/cpi.nr0.htm",) * 2, "Producer Inflation": ("https://www.bls.gov/news.release/ppi.nr0.htm",) * 2,
    "Jobs Report": ("https://www.bls.gov/news.release/empsit.nr0.htm",) * 2, "Job Openings": ("https://www.bls.gov/news.release/jolts.nr0.htm",) * 2,
    "The Fed's Inflation Measure Without": ("https://www.bea.gov/data/personal-consumption-expenditures-price-index-excluding-food-and-energy",) * 2,
    "The Fed's Inflation Measure": ("https://www.bea.gov/data/personal-consumption-expenditures-price-index",) * 2, "Economic Growth": ("https://www.bea.gov/data/gdp/gross-domestic-product",) * 2,
    "New Unemployment Claims": ("https://fred.stlouisfed.org/graph/fredgraph.csv?id=ICSA", "https://www.dol.gov/ui/data.pdf"),  # the labor department only has a PDF. The St. Louis Fed passes its figures on
    "Fed Minutes": (None, FED), "Federal Reserve Interest Rate Decision": (None, FED), "Retail Sales": (None, "https://www.census.gov/retail/sales.html"), "Factory Orders": (None, "https://www.census.gov/manufacturing/m3/adv/current/index.html"),
    "Factory Activity": (None, "https://www.ismworld.org/supply-management-news-and-reports/reports/ism-pmi-reports/"), "Services Activity": (None, "https://www.ismworld.org/supply-management-news-and-reports/reports/ism-pmi-reports/"),
    "Private Jobs": (None, "https://adpemploymentreport.com/"), "Consumer Confidence": (None, "https://www.conference-board.org/topics/consumer-confidence"), "Consumer Sentiment": (None, "https://www.sca.isr.umich.edu/"),
}
OUT_WAITS = (3, 10)  # seconds between tries, as the other sources wait meanwhile
JUST_OUT = 3 * 3600  # seconds. The labor office's own time is when it wrote the text, up to an hour before anybody may see it


def _get(url):
    time.sleep(PAUSE)
    answer = requests.get(url, headers=sec_filings.SEC_HEADERS, timeout=TIMEOUT)
    answer.raise_for_status()
    return answer.content


class Reporter:
    def __init__(self, saved, company_news):
        table = pd.read_csv(DATA_DIR / "stock_data.csv", keep_default_na=False).set_index("ticker")
        self.companies = table["company"].to_dict()
        self.sizes = pd.to_numeric(table["marketCap"], errors="coerce").fillna(0).to_dict()
        self.prices = pd.to_numeric(table["price"], errors="coerce").fillna(0).to_dict()
        based_here = set(table.index[table["country"] == "United States"])  # the USA's list holds only companies based there
        self.tickers = {}
        for ticker, cik in sec_filings.load_ciks().items():  # Alphabet and others have two tickers. The larger one stands for both
            if ticker in based_here and self.sizes[ticker] >= self.sizes.get(self.tickers.get(cik), -1):
                self.tickers[cik] = ticker
        self.finder = news.Finder(self.companies, set(self.companies) - set(core_of(self.companies)))
        self.known = news.Finder({ticker: name for ticker, name in self.companies.items() if ticker in based_here and self.sizes[ticker] >= feed.LARGE})
        saved = saved or {}
        self.items = {country: [item for item in saved.get("items", {}).get(country, []) if feed.still_fits(item, country)] for country in feed.COUNTRIES}
        self.items["us"] = feed.checked_again(self.items["us"], self.known, self.finder)
        self.seen = dict.fromkeys(saved.get("seen", []))
        self.articles_until = saved.get("until")
        self.news = company_news
        self.checked = saved.get("checked", 0)
        self.out = saved.get("out", [])
        world = pd.read_csv(DATA_DIR / "world_events.csv")
        world = world[world["country"].eq("United States") & world["expected"].notna()]
        self.last_time = {}  # name of a report -> the figure before the newest, from the office itself
        self.expected = {f"{wording.title(row.name)} {row.time[:10]}": float(row.expected) for row in world.itertuples(index=False)}  # Yahoo drops it once the report is out

    def add(self, country, found, now):
        """Whether any of them was new."""
        before = {item["id"] for item in self.items[country]}
        self.items[country] = feed.add(self.items[country], found, now)
        return any(item["id"] not in before for item in self.items[country])

    # ---------------------------------------------------------------- the three kinds of sources

    def filings(self, now):
        """New filings with the SEC, and insiders' reports with a large purchase."""
        fresh, problems = False, []
        for form, owner in LISTS:
            try:
                rows = self._newest(form, owner, now)
            except (requests.RequestException, ValueError, SyntaxError) as error:  # ParseError is a SyntaxError
                problems.append(f"{form}: {type(error).__name__}: {str(error)[:120]}")
                continue
            for row in rows[::-1]:
                try:
                    item = self._purchase(row) if owner == "only" else self._filing(row)
                except requests.RequestException as error:  # it stays unread, so the next look tries again
                    problems.append(f"{row[0]}: {type(error).__name__}")
                    continue
                except (ValueError, AttributeError, TypeError) as error:
                    problems.append(f"{row[0]} not understood: {error}")
                    item = None
                self.seen[row[0]] = None
                fresh |= bool(item) and self.add("us", [item], now)
        self.seen = dict.fromkeys(list(self.seen)[-KEPT_NUMBERS:])
        if problems:
            raise RuntimeError("; ".join(problems[:5]))
        return fresh

    def _newest(self, form, owner, now, everything=False):
        """The rows of one list that weren't there at the last look. The newest come first, so it stops at a page with nothing new."""
        found, since = {}, now - FIRST
        for page in range(MOST_PAGES):
            address = LATEST.format(form, owner, page * 100)
            rows = feed.read_list(_get(address)) or feed.read_list(_get(address))  # the SEC sometimes answers with an empty page
            for row in rows:
                if (everything or row[0] not in self.seen) and row[5] >= since and row[2] in self.tickers and (row[3] == "Issuer" if owner == "only" else row[3] in ("Filer", "Subject")):
                    found.setdefault(row[0], row)
            if not rows or rows[-1][5] < (since if everything else max(since, self.checked - 1800)):
                break
        return list(found.values())

    def _filing(self, row):
        read = row[1].startswith("8-K")
        item = feed.filing(row, self.companies, self.sizes, self.tickers, least=0 if read else 1)
        if item is None or not read:
            return item
        text, *attached = _get(REPORT.format(row[2], row[0])).decode("utf-8", "replace").split("</DOCUMENT>")
        ticker = item["tickers"][0]
        if "2.02" in row[4]:
            self._results(ticker, row, attached)
        item = feed.with_words(item, row, text, feed.short_name(self.companies[ticker]), self.sizes[ticker])
        return item if item["weight"] else None

    def _results(self, ticker, row, attached):
        """A company's results are out. Its own press release comes along with the filing."""
        release = " ".join(feed.plain(part) for part in attached if re.search(r"<TYPE>EX-99", part[:400]))
        day = f"{pd.Timestamp(row[5], unit='s', tz='UTC').tz_convert('America/New_York'):%Y-%m-%d}"
        self.out = outcomes.add(self.out, [{"id": f"{ticker} {day}", "kind": "results", "name": feed.short_name(self.companies[ticker]), "ticker": ticker, "time": row[5], "link": row[6], "said": outcomes.a_share(release)}], row[5])

    def _purchase(self, row):
        if row[1] != "4":  # an amendment repeats what was in the news before
            return None
        text = _get(REPORT.format(row[2], row[0])).decode("utf-8", "replace")
        xml = re.search(r"<XML>\s*(.*?)\s*</XML>", text, re.S)
        if not xml:
            return None
        report = insider_reports.Report(row[0], row[2], "", row[1], row[6])
        return feed.purchase(insider_reports.read(xml[1].encode(), report), row, self.companies, self.sizes, self.prices, self.tickers)

    def articles(self, now):
        """New files of the list of articles. Returns whether there was one."""
        moment, step = pd.Timestamp(now, unit="s", tz="UTC"), fetch_news.STEP
        starts = [self.articles_until or now - FIRST, self.news["until"] if self.news else now - fetch_news.FIRST_DAYS * 86400]
        since = max(pd.Timestamp(min(starts), unit="s", tz="UTC") + step, moment - pd.Timedelta(days=fetch_news.MOST_DAYS))
        times = list(pd.date_range(since.ceil("15min"), moment.floor("15min"), freq=step))
        while times and moment - times[-1] < fetch_news.LATE and requests.head(fetch_news.FILES.format(times[-1]), timeout=TIMEOUT).status_code != 200:
            times.pop()  # it isn't there yet
        if not times:
            return False
        found, share = fetch_news.collect(times)
        if share < fetch_news.MIN_READ:
            raise RuntimeError(f"only {share:.0%} of {len(times)} files could be read")
        kept = {ticker: listed for ticker, listed in (self.news or {"news": {}})["news"].items() if ticker in self.companies}
        self.articles_until = int(times[-1].timestamp())
        self.news = {"until": self.articles_until, "news": news.add(kept, found, self.finder, now)}
        for country, items in feed.headlines(found, self.known, self.sizes, now, self.finder).items():
            self.add(country, items, now)
        return True

    def reports(self, now):
        """What the Fed and the offices that publish economic figures announced."""
        fresh, problems = False, []
        for source, address in OFFICIAL.items():
            try:
                fresh |= self.add("us", [self._official(item, now) for item in feed.official(_get(address), source.split(" (")[0]) if self._is_new(item, now)], now)
            except (requests.RequestException, ValueError, SyntaxError) as error:
                problems.append(f"{source}: {type(error).__name__}: {str(error)[:120]}")
        if problems:
            raise RuntimeError("; ".join(problems))
        return fresh

    def figures(self, now, days=2):
        """What was reported, beside what was expected. Returns whether anything is new. An actual figure needs the report's own words."""
        before, moment = json.dumps(self.out), pd.Timestamp(now, unit="s", tz="UTC")
        since = moment - pd.Timedelta(days=days)
        for event in _calendar("economic_event", ["econ_release", "startdatetime", "period", "consensus_estimate", "after_release_actual"], since, moment, ["country_code", "US"]):
            name, time_ = fetch_market.plain_event(event["econ_release"]), int(pd.Timestamp(event["startdatetime"]).timestamp())
            if not name or time_ > now or now - time_ > days * 86400:
                continue
            name = wording.title(name)
            text, link = next((places for start, places in RELEASES.items() if name.startswith(start)), (None, ""))
            if link:
                one = {"id": f"{name} {pd.Timestamp(time_, unit='s'):%Y-%m-%d}", "kind": "report", "name": name, "ticker": "", "time": time_, "link": link, "expected": _number(event["consensus_estimate"])}
                one["expected"] = self.expected.get(one["id"]) if one["expected"] is None else one["expected"]
                known = next((kept for kept in self.out if kept["id"] == one["id"]), one)
                actual = _number(event["after_release_actual"])
                wanted = known.get("actual") is None or text and text.endswith("ICSA") and known.get("before") is None
                if wanted and actual is not None and text and _try(name, self._agrees, text, name, actual, time_):
                    one["actual"] = actual
                    if self.last_time.get(name) is not None:
                        one["before"] = self.last_time[name]
                self.out = outcomes.add(self.out, [one], now)
        self.out = outcomes.add(self.out, [{"id": f"Fed Minutes {time_:%Y-%m-%d}", "kind": "report", "name": "Fed Minutes", "ticker": "", "time": int(time_.timestamp()), "link": f"https://www.federalreserve.gov/monetarypolicy/fomcminutes{time_ - pd.Timedelta(days=21):%Y%m%d}.htm", "expected": None}
                                           for time_ in market_today.fed_minutes() if since <= time_ <= moment], now)  # Yahoo leaves them out
        if any(one["kind"] == "results" and outcomes.waits(one, now, days * 86400) for one in self.out):
            told = {row["ticker"]: row for row in _calendar("sp_earnings", ["ticker", "startdatetime", "epsestimate", "epsactual"], since, moment + pd.Timedelta(days=1), ["region", "us"])}
            for one in self.out:
                row = told.get(one["ticker"])
                if one["kind"] != "results" or not outcomes.waits(one, now, days * 86400) or not row:
                    continue
                actual, expected = _number(row["epsactual"]), _number(row["epsestimate"])
                one |= {"expected": expected} if expected is not None else {}
                if actual is not None and outcomes.confirms(one["said"], actual):
                    one |= {"actual": actual, "said": []}
        return json.dumps(self.out) != before

    def _agrees(self, address, name, actual, released):
        is_claims = address.endswith("ICSA")
        text = _get(f"{address}&_={time.time():.0f}" if is_claims else address).decode("utf-8", "replace")  # or a server on the way may answer with its copy from before the report
        if is_claims:
            (_, last), (day, value) = (line.split(",") for line in text.split()[-2:])
            self.last_time[name] = _number(float(last) / 1000)  # it was revised since it came out
            same = pd.Timestamp(released, unit="s") - pd.Timestamp(day) < pd.Timedelta(days=9) and round(float(value) / 1000) == round(actual)
            if not same:
                print(f"{time.strftime('%H:%M:%S')} {name}: {actual:g} isn't confirmed yet, the newest there is {value} of {day}", flush=True)
            return same
        return outcomes.agrees(feed.plain(text), name, actual)

    def _is_new(self, item, now):
        return now - item["time"] <= feed.DAYS * 86400 and not any(item["id"] == known["id"] for known in self.items["us"])

    def _official(self, item, now):
        if feed.DECISION in item["title"]:
            item = item | {"detail": feed.decided(_get(item["link"]).decode("utf-8", "replace"))}
        return item | {"time": now} if 0 <= now - item["time"] < JUST_OUT else item

    def saved(self):
        return {"checked": self.checked, "until": self.articles_until, "seen": list(self.seen), "items": self.items, "out": self.out}


def _number(value):
    value = pd.to_numeric(value, errors="coerce")
    return None if pd.isna(value) else float(value)


def _calendar(kind, fields, since, until, only):
    """The rows of one of Yahoo's calendars between two days, as dicts."""
    rows = []
    for offset in range(0, 1000, 100):
        body = {
            "sortType": "ASC", "entityIdType": kind, "sortField": "startdatetime", "includeFields": fields, "size": 100, "offset": offset,
            "query": {"operator": "and", "operands": [
                {"operator": "gte", "operands": ["startdatetime", f"{since:%Y-%m-%d}"]}, {"operator": "lte", "operands": ["startdatetime", f"{until + pd.Timedelta(days=1):%Y-%m-%d}"]},
                {"operator": "eq", "operands": only}]},
        }
        answer = fetch_market.ask(lambda: YfData().post(fetch_market.CALENDAR_URL, params={"lang": "en-US", "region": "US"}, body=body), OUT_WAITS)
        try:
            document = answer["finance"]["result"][0]["documents"][0]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(f"Yahoo's calendar gave no answer: {str(answer)[:200]}")
        names = [column["id"] for column in document["columns"]]
        rows += [dict(zip(names, row)) for row in document["rows"]]
        if len(document["rows"]) < 100:
            break
    return rows


# ---------------------------------------------------------------- passing it on


def _try(name, work, *words, **more):
    """What the work returns, or None where it failed. One source that is down doesn't end the watch."""
    try:
        return work(*words, **more)
    except Exception as error:
        print(f"{time.strftime('%H:%M:%S')} {name}: {type(error).__name__}: {str(error)[:400]}", flush=True)
        return None


def write(reporter, folder, company_news):
    """The files, in a folder. Returns their paths."""
    paths = [Path(folder) / feed.LOCAL_FILE.name]
    paths[0].write_bytes(feed.pack(reporter.saved()))
    if company_news:
        paths.append(Path(folder) / news.LOCAL_FILE.name)
        paths[1].write_bytes(news.pack(reporter.news))
    return paths


def _draw_headlines():
    """The stock pages at bullarrow.com take new headlines from a round of cloudflare-live.yml. While the market is open its own job does that."""
    if not any(country.code == "us" for country in market_jobs.followed(pd.Timestamp.now(tz="UTC"))):
        market_jobs._start("cloudflare-live.yml", {"country": "us", "once": "true"})


def watch(reporter, folder, until):
    due = dict.fromkeys(("official", "clock", "draw", "save"), 0.0)
    fresh = articles = undrawn = False  # what isn't saved or drawn yet
    while time.time() < until:
        started = time.time()
        now = int(started)
        fresh |= bool(_try("SEC", reporter.filings, now))
        if _try("Articles", reporter.articles, now):
            fresh = articles = undrawn = True
        if started >= due["official"]:
            fresh |= bool(_try("Official reports", reporter.reports, now))
            if _try("Figures", reporter.figures, now):
                fresh = undrawn = True
                due["draw"] = 0
            due["official"] = started + OFFICIAL_EVERY
        reporter.checked = now
        if market_files.bucket():
            for country in feed.COUNTRIES:
                _try("Open pages", market_files.put_quick, f"feed_{country}.json", feed.small(reporter.saved(), country, now))
            _try("Markets at night", fetch_market.send_night)
        if started >= due["save"] and (fresh or started >= due["save"] + SAVE_ANYWAY - SAVE_EVERY):
            if _try("Saving", lambda: market_files.put(*write(reporter, folder, articles)) or True):
                fresh = articles = False
            due["save"] = started + SAVE_EVERY
        if undrawn and not articles and started >= due["draw"]:
            _try("Stock pages", _draw_headlines)
            undrawn, due["draw"] = False, started + DRAW_EVERY
        if started >= due["clock"]:
            _try("Clock", subprocess.run, [sys.executable, str(Path(market_jobs.__file__))], timeout=300)
            due["clock"] = started + CLOCK_EVERY
        time.sleep(max(0, EVERY - (time.time() - started)))


def _show_sources(reporter):
    """For the log of a try: what the filings of the past days and the official feeds say, to check the rules against."""
    now, named = int(time.time()), {one["id"] for one in reporter.out}
    for row in reporter._newest("8-K", "exclude", now - 14 * 86400, True):
        if "2.02" in row[4]:
            _try(row[0], reporter._filing, row)
    _try("Figures", reporter.figures, now, outcomes.KEEP / 86400)
    for text in dict.fromkeys(text for text, _ in RELEASES.values() if text):
        print(f"# {text}: {len(_try(text, _get, text) or '')} letters", flush=True)
    for one in reporter.out:
        print(f"* {'' if one['id'] in named else 'older '}{pd.Timestamp(one['time'], unit='s')} {one}")
    rows = [row for row in reporter._newest("8-K", "exclude", int(time.time()) - 5 * 86400, True) if any(code in row[4] for code in ("1.01", "5.02"))]
    for row in rows:
        item = feed.filing(row, reporter.companies, reporter.sizes, reporter.tickers, least=0)
        if item is None:
            continue
        text = feed.plain(_get(REPORT.format(row[2], row[0])).decode("utf-8", "replace").split("</DOCUMENT>")[0])
        found = feed.with_words(item, row, text, feed.short_name(reporter.companies[item["tickers"][0]]), reporter.sizes[item["tickers"][0]])
        close = [part for code in ("1.01", "5.02") for part in re.findall(r"[^.]*(?:Chief Executive Officer|[Mm]erger)[^.]*\.", feed.passage(text, code)[:3000])[:2]]
        if close or found["label"] in ("Merger", "New CEO"):
            print(f"= {row[4]} | {found['weight']} {found['label']} | {found['title']} | {found['detail']}\n    {close}")
    for source, address in OFFICIAL.items():
        for item in feed.official(_get(address), source.split(" (")[0])[:4]:
            print(f"+ {source} {pd.Timestamp(item['time'], unit='s')} {item['weight']} {item['title']} | {item['detail']}")
            if feed.DECISION in item["title"]:
                print(f"  {feed.decided(_get(item['link']).decode('utf-8', 'replace'))}")


def look(reporter, folder):
    """One look at everything, with what came of it in the log."""
    now = int(time.time())
    for name, work in (("SEC", reporter.filings), ("Articles", reporter.articles), ("Official reports", reporter.reports), ("Figures", reporter.figures)):
        began = time.time()
        print(f"{name}: {_try(name, work, now)}, {time.time() - began:.0f} s", flush=True)
    reporter.checked = now
    folder.mkdir(parents=True, exist_ok=True)
    write(reporter, folder, True)
    _try("Sources", _show_sources, reporter)
    for one in reporter.out:
        print(f"  {pd.Timestamp(one['time'], unit='s'):%a %H:%M} {one}")
    for country in feed.COUNTRIES:
        print(f"\n{country}: {len(reporter.items[country])} items. Home would show:")
        for item in feed.pick(reporter.items[country], now=now, country=country):
            print(f"  {pd.Timestamp(item['time'], unit='s'):%a %H:%M} [{item['label']}] {item['title']} ({item['source']}) {item['link']}")
            if item.get("detail"):
                print(f"      {item['detail']}")
        print("All others:")
        for item in reporter.items[country]:
            print(f"  {pd.Timestamp(item['time'], unit='s'):%a %H:%M} {item['weight']} [{item['label']}] {item['title']} ({item['source']}) {item.get('detail', '')}")


def main():
    options = argparse.ArgumentParser(description="Look for news day and night.")
    options.add_argument("--watch", action="store_true")
    options.add_argument("--out", type=Path, help="one look, written here")
    options.add_argument("--started", type=float, default=time.time(), help="when the job began, in seconds since 1970, if it had to start again since")
    asked = options.parse_args()
    if asked.watch == bool(asked.out):
        options.error("either --watch or --out")
    reporter = Reporter(feed.read_remote(), news.newest(news.read_remote(), news.read_local()))
    if asked.out:
        return look(reporter, asked.out)
    with tempfile.TemporaryDirectory() as folder:
        watch(reporter, folder, asked.started + LIMIT)


if __name__ == "__main__":
    main()
