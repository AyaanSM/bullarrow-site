"""The news reporter: what counts as news, how filings are worded, what Home gets, and that one source that is down doesn't stop it."""

import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import requests

import company_news as news
import fetch_feed
import insider_reports
import market_files
import market_jobs
import news_feed as feed

ROOT = Path(__file__).resolve().parents[1]
NOW = 1798510000
COMPANIES, SIZES, TICKERS = {"NKE": "Nike, Inc.", "SML": "Small Tools Corp"}, {"NKE": 90e9, "SML": 2e8}, {1: "NKE", 2: "SML"}


@pytest.mark.parametrize("title, publisher, country, label", [
    ("US: Wall Street ends lower as Cuba attack dampens risk appetite", "The Business Times", "us", "Stock Market"),
    ("Firm dollar and Fed rate hike bets pressure gold prices", "Mining.com", "us", "Fed"),
    ("U.S. tariffs: Record trade deficit amid AI-led import surge", "BNN Bloomberg", "us", "Economy"),
    ("Oil prices settle lower, shaking off US strike on Cuba", "The Business Times", "us", "Oil and Gold"),
    ("Asian shares and US futures slip, while oil prices rise", "CNBC", "us", None),
    ("World stocks under pressure, dollar gains after US strike on Cuba", "CNBC", "us", "World Markets"),
    ("Asian shares edge higher as traders assess Cuba strike", "Business Standard", "us", "World Markets"),
    ("Asian shares edge higher as traders assess Cuba strike", "Business Standard", "in", "World Markets"),
    ("Wall Street closes lower as chip stocks fall", "Mint", "in", "World Markets"),
    ("Bitcoin slips under US$50,000 as China chip curbs dent appetite", "The Business Times", "us", "World Markets"),
    ("Oil prices edge higher as Hormuz shipping attacks stoke supply concern", "Business Standard", "us", "Oil and Gold"),
    ("South Korea Shares May Extend Monday's Losses", "RTTNews", "us", None),
    ("US Strikes in Cuba Targeted Crude-Looking, Seemingly Cheap Weapons", "Mint", "us", None),
    ("Brent crude falls below $60", "CNBC", "us", "Oil and Gold"),
    ("Stock market tax revenue rises 8.4 times in 9 years, trade body seeks investor relief in Budget 2027", "The Hindu BusinessLine", "us", None),
    ("Soft Boxing Day sales 2026 figures as shoppers hold out for discounts and inflation bites", "Australian Financial Review", "us", None),
    ("Federal Reserve minutes dominate a holiday-shortened week, providing insight into inflation fight", "Winnipeg Free Press", "us", "Fed"),
    ("Gold price fall raises risks for NBFCs with exposure to gold loans", "Business Standard", "us", None),
    ("S'pore investors, home owners can look to upcoming Fed minutes for clues on further rate hikes", "The Straits Times", "us", None),
    ("Wall St opens lower, chip stocks slump anew", "Australian Financial Review", "us", "Stock Market"),
    ("Gold drops over 1% as rate-hike bets, firm dollar weigh", "The Business Times", "us", None),
    ("Tencent seeks AI chip deal with Enflame through 2028", "DIGITIMES", "us", None),
    ("Stocks fall as China chip restrictions reignite AI trade concerns, US strikes Cuba", "Fox Business", "us", "Stock Market"),
    ("Families were fed at the shelter on Christmas Day", "CBS News", "us", None),
    ("Swiss Market Ends Higher For 6th Straight Session", "RTTNews", "us", None),
    ("Portugal Retail Sales Fall 0.1% In November", "RTTNews", "us", None),
    ("Camden County's feral cats, and homebuyers search for low mortgage rates", "Philadelphia Inquirer", "us", None),
    ("Our top 10 things to watch in the stock market Monday", "CNBC", "us", None),
    ("The Price of Gold Today, Dec. 28, 2026 — and the Best Places to Buy", "CNBC", "us", None),
    ("Is the stock market too expensive for new money?", "CNBC", "us", None),
    ("Flex Set to Join S&P 500; IonQ to Join S&P MidCap 400", "PR Newswire", "us", None),
    ("Rupee falls to over one-month closing low amid strong demand for dollar", "Business Standard", "in", "RBI and Rupee"),
    ("Nifty 50 prediction for tomorrow: Can Nifty reclaim 25,500? Check expert view", "Mint", "in", None),
    ("Rupee falls to over one-month closing low amid strong demand for dollar", "CNBC", "in", None),
])
def test_which_headlines_are_market_news(title, publisher, country, label):
    assert feed.topic_of(title, publisher, country) == label


def _headline(title, source="CNBC", hours=0.0, **more):
    return {"id": title + source, "time": int(NOW - hours * 3600), "kind": "headline", "label": "Stock Market", "title": title, "source": source, "link": "https://x", "tickers": [], "detail": "", "weight": 2} | more


def test_each_story_is_shown_once_and_newest_first():
    items = [_headline("US stocks fall following strikes on Cuba, pullback in big tech stocks", source, hours) for source, hours in (("CNBC", 3), ("Mercury News", 2), ("LA Times", 1))]
    items.append(_headline("Record trade deficit in November", hours=.5, label="Economy"))
    shown = feed.pick(items, now=NOW)
    assert [item["source"] for item in shown] == ["CNBC", "CNBC"] and shown[0]["label"] == "Economy"
    assert shown[1]["weight"] == 3  # three publishers have it


def test_news_about_the_open_is_gone_after_the_close():
    items = [_headline("Stock futures slip before the holiday", hours=4), _headline("Wall Street opens lower on chip worries", hours=6)]
    assert [item["title"] for item in feed.pick(items, now=NOW)] == ["Stock futures slip before the holiday"]


def test_the_open_is_old_news_by_lunchtime():
    noon = pd.Timestamp("2026-12-29 12:45", tz="America/New_York").timestamp()
    items = [_headline("Wall Street opens mostly lower") | {"time": int(noon - 900)}, _headline("Amazon shares are doing something unusual", "Fortune") | {"time": int(noon - 900)}, _headline("Treasury yields rise as investors await Fed minutes", "Reuters") | {"time": int(noon - 7000)}]
    assert [item["title"] for item in feed.pick(items, now=noon)] == ["Treasury yields rise as investors await Fed minutes"]
    assert len(feed.pick(items[:1], now=noon - 2 * 3600)) == 0 and len(feed.pick([items[0] | {"time": int(noon - 3 * 3600)}], now=noon - 2 * 3600)) == 1  # at 10:45 it is news


def test_no_topic_company_or_source_fills_the_list():
    items = [_headline(f"{word} {word} {word} {word}", f"Paper {number}", number / 10) for number, word in enumerate(("alpha", "bravo", "cargo", "delta", "eagle"))]
    assert len(feed.pick(items, now=NOW)) == feed.PER_LABEL + 1
    items = [_headline(f"{word} {word} {word}", "CNBC", label=word) for word in ("alpha", "bravo", "cargo")]
    assert len(feed.pick(items, now=NOW)) == feed.PER_SOURCE
    items = [_headline(word, word, label=word, tickers=["NKE"]) for word in ("alpha", "bravo")]
    assert len(feed.pick(items, now=NOW)) == 1


def test_an_article_keeps_its_first_time_and_old_ones_go():
    kept = [_headline("Stocks end the year higher", hours=5), _headline("Something old", hours=24 * 6)]
    found = feed.add(kept, [_headline("Stocks end the year higher", hours=1)], NOW)
    assert [(item["title"], item["time"]) for item in found] == [("Stocks end the year higher", NOW - 5 * 3600)]


ENTRY = """<entry><title>{form} - {name} ({cik:010d}) ({role})</title><link rel="alternate" type="text/html" href="https://www.sec.gov/Archives/edgar/data/{cik}/{number}-index.htm"/>
<summary type="html">&lt;b&gt;Filed:&lt;/b&gt; 2026-12-28 &lt;br&gt;Item 1.03: Bankruptcy or Receivership &lt;br&gt;Item 9.01: Financial Statements and Exhibits</summary>
<updated>2026-12-28T17:26:40-05:00</updated><category scheme="https://www.sec.gov/" label="form type" term="{form}"/><id>urn:tag:sec.gov,2008:accession-number={number}</id></entry>"""


def _page(*entries):
    return ('<?xml version="1.0" encoding="ISO-8859-1" ?><feed xmlns="http://www.w3.org/2005/Atom"><title>Latest Filings</title>' + "".join(ENTRY.format(**entry) for entry in entries) + "</feed>").encode()


def test_the_secs_list_is_read():
    rows = feed.read_list(_page({"form": "8-K", "name": "NIKE, Inc. (old) /OR/", "cik": 1, "role": "Filer", "number": "0000000001-26-000001"}))
    assert rows == [("0000000001-26-000001", "8-K", 1, "Filer", "1.03,9.01", int(pd.Timestamp("2026-12-28 22:26:40Z").timestamp()), "https://www.sec.gov/Archives/edgar/data/1/0000000001-26-000001-index.htm")]


def _row(form="8-K", company=1, role="Filer", items="1.03"):
    return ("n1", form, company, role, items, NOW, "https://www.sec.gov/x")


def test_a_filing_matters_more_at_a_large_company():
    get = lambda row: feed.filing(row, COMPANIES, SIZES, TICKERS)
    assert get(_row())["weight"] == 3 and get(_row())["title"] == "Nike reported a bankruptcy or receivership"
    assert get(_row(company=2))["weight"] == 1
    assert get(_row(company=2, items="2.02")) is None and get(_row(company=3)) is None and get(_row(items="7.01")) is None
    assert get(_row(items="1.01,2.03"))["title"] == "Nike took on new debt"
    assert get(_row("SC TO-T", role="Filed by")) is None and "offer to buy" in get(_row("SC TO-T", role="Subject"))["title"]


def _document(code, text):
    return f"<html><head><title>8-K</title></head><body><p>Item {code} Some Heading of the SEC.</p><p>{text}</p>{'<p>More about it.</p>' * 20}<p>Item 9.01 Exhibits.</p></body></html>"


@pytest.mark.parametrize("code, text, label", [
    ("1.01", "On December 28, 2026, Nike, Inc. entered into an Agreement and Plan of Merger with Small Tools Corp.", "Merger"),
    ("1.01", "On December 28, 2026, Nike, Inc. entered into an amendment to the Merger Agreement with Small Tools Corp.", "Contracts"),
    ("1.01", "As previously disclosed, on December 28, 2026, Nike, Inc. entered into an Agreement and Plan of Merger with Small Tools Corp.", "Contracts"),
    ("1.01", "On December 28, 2026, Nike, Inc. entered into a lease for its headquarters in Oregon with a landlord.", "Contracts"),
    ("5.02", "On December 28, 2026, Jane Doe, the Chief Executive Officer of Nike, Inc., notified the Board of her decision to retire in March.", "New CEO"),
    ("5.02", "On December 28, 2026, the Board of Directors appointed John A. Roe as President and Chief Executive Officer of the Company.", "New CEO"),
    ("5.02", "On December 28, 2026, the Board appointed John A. Roe, the former Chief Executive Officer of Small Tools, as a director.", "Leadership"),
    ("5.02", "On December 28, 2026, the Board approved a bonus for Jane Doe, the Chief Executive Officer of the Company, for 2026.", "Pay"),
    ("5.02", "On December 28, 2026, the Board appointed John Roe as Chief Financial Officer, reporting to the Chief Executive Officer.", "Leadership"),
])
def test_only_the_filings_own_sentence_makes_it_a_merger_or_a_new_chief(code, text, label):
    row = _row(items=code + ",9.01")
    found = feed.with_words(feed.filing(row, COMPANIES, SIZES, TICKERS), row, _document(code, text), "Nike", SIZES["NKE"])
    assert found["label"] == label.replace("Pay", "Leadership") and found["weight"] == {"Merger": 3, "New CEO": 3, "Pay": 0}.get(label, 1)
    assert found["detail"].startswith(("“On December 28, 2026, ", "“As previously")) and text[:60] in found["detail"]


@pytest.mark.parametrize("text, weight", [
    ("On December 21, 2026, the Compensation Committee of Nike, Inc. granted each of its named executive officers an award of restricted stock units.", 0),
    ("On December 23, 2026, Nike, Inc. amended the employment agreements with each of its named executive officers, Jane Doe and John Roe, for 2027.", 0),
    ("On December 23, 2026, the Board appointed John Roe as Chief Financial Officer. He will receive a base salary and an annual bonus for 2027.", 1),
    ("On December 23, 2026, Jane Doe, a director of Nike, Inc., informed the Board of her decision to retire from it at the end of her term.", 1),
])
def test_what_managers_are_paid_is_not_a_change_among_them(text, weight):
    row = _row(items="5.02")
    assert feed.with_words(feed.filing(row, COMPANIES, SIZES, TICKERS), row, _document("5.02", text), "Nike", SIZES["NKE"])["weight"] == weight


def test_a_long_sentence_says_that_it_goes_on():
    assert feed.first_words("On December 28, 2026, " + "word " * 200 + "end.").endswith("word …”")
    long = feed.first_words("On December 28, 2026, " + "word " * 63 + "end, and " + "word " * 40 + "end.")
    assert long.endswith("word end …”") and len(long) <= feed.QUOTE + 4
    assert feed.first_words("Nothing that starts a sentence.") == ""


def _bought(**more):
    return {"code": "P", "shares": 50000.0, "price": 60.0, "issuer": 1, "position": "Director", "security": "Common Stock"} | more


@pytest.mark.parametrize("rows, title", [
    ([_bought()], "A director of Nike bought $3.0 million of its shares"),
    ([_bought(owner="COLISEUM CAPITAL MANAGEMENT, LLC")], "A fund with a seat on the board of Nike bought $3.0 million of its shares"),
    ([_bought(position="CHIEF FINANCIAL OFFICER")], "A top manager of Nike bought $3.0 million of its shares"),
    ([_bought(shares=100.0)], None), ([_bought(price=3e6)], None), ([_bought(security="Warrants")], None), ([_bought(), _bought(code="S")], None), ([_bought(issuer=9)], None),
])
def test_only_large_purchases_that_can_be_right_count(rows, title):
    found = feed.purchase(rows, _row("4", role="Issuer"), COMPANIES, SIZES, {"NKE": 61.0}, TICKERS)
    assert (found and found["title"]) == title


def test_an_official_feed_is_read():
    xml = b"<rss><channel><item><title>Federal Reserve issues FOMC statement</title><link>https://www.federalreserve.gov/a.htm</link><pubDate>Wed, 09 Dec 2026 19:00:00 GMT</pubDate></item><item><title>Minutes of the FOMC</title><link>https://www.federalreserve.gov/b.htm</link><pubDate>Wed, 16 Dec 2026 19:00:00 GMT</pubDate></item></channel></rss>"
    assert [(item["label"], item["weight"]) for item in feed.official(xml, "Federal Reserve")] == [("Fed", 3), ("Fed", 2)]


def test_the_file_comes_back_as_it_was():
    saved = {"checked": NOW, "until": NOW, "seen": ["a"], "items": {"us": [_headline("Stocks end higher")], "in": []}}
    assert feed.unpack(feed.pack(saved)) == saved
    small = json.loads(feed.small(saved, "us", NOW))
    assert small["checked"] == NOW and len(small["items"]) == 1 and json.loads(feed.small(saved, "in", NOW))["items"] == []


# ---------------------------------------------------------------- the watch


@pytest.fixture
def reporter(monkeypatch):
    monkeypatch.setattr(fetch_feed, "PAUSE", 0)
    made = fetch_feed.Reporter(None, {"until": NOW, "news": {}})
    made.companies, made.sizes, made.tickers, made.prices = COMPANIES, SIZES, TICKERS, {"NKE": 61.0}
    return made


def test_the_usas_list_is_only_about_companies_based_there():
    made = fetch_feed.Reporter(None, None)
    assert "NVDA" in made.tickers.values() and not {"HDB", "TSM", "TEAM"} & set(made.tickers.values())
    domain = next(domain for domain, name in feed.news.OUTLETS.items() if name == "Australian Financial Review")
    titles = ["Nvidia beats sales estimates in third quarter", "NextDC takeover bid: Board rejects proposal from Goodman Group and Digital Realty", "TSMC sales rise 30% in November", "Asian stocks, Nasdaq futures slip on chip concerns"]
    found = feed.headlines([{"domain": domain, "title": title, "link": title, "time": NOW} for title in titles], made.known, made.sizes, NOW)["us"]
    assert [item["title"] for item in found] == titles[:1]


def test_a_filing_is_read_once_and_one_that_failed_again(reporter, monkeypatch):
    asked, broken = [], [True]
    page = _page({"form": "8-K", "name": "NIKE", "cik": 1, "role": "Filer", "number": "0000000001-26-000001"})

    def get(url):
        asked.append(url)
        if "Archives" in url:
            if broken.pop() if broken else False:
                raise requests.ConnectionError("gone")
            return b"<DOCUMENT><p>Item 1.03 Bankruptcy.</p></DOCUMENT>"
        return page if "type=8-K" in url and "start=0" in url else _page()
    monkeypatch.setattr(fetch_feed, "_get", get)
    now = int(pd.Timestamp("2026-12-28 23:00Z").timestamp())
    with pytest.raises(RuntimeError):
        reporter.filings(now)
    assert reporter.items["us"] == [] and reporter.filings(now) is True and len(reporter.items["us"]) == 1
    before = len([url for url in asked if "Archives" in url])
    assert reporter.filings(now) is False and len([url for url in asked if "Archives" in url]) == before


def test_one_source_that_is_down_does_not_stop_the_watch(reporter, monkeypatch, tmp_path):
    clock, sent, quick, ran = [float(NOW)], [], [], []
    monkeypatch.setattr(fetch_feed.time, "time", lambda: clock[0])
    monkeypatch.setattr(fetch_feed.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + max(seconds, 1)))
    monkeypatch.setattr(reporter, "filings", lambda now: 1 / 0)
    monkeypatch.setattr(reporter, "reports", lambda now: 1 / 0)
    monkeypatch.setattr(reporter, "articles", lambda now: now == NOW and reporter.add("us", [_headline("Stocks end higher")], now))
    monkeypatch.setattr(market_files, "bucket", lambda: "files")
    monkeypatch.setattr(market_files, "put_quick", lambda name, content: quick.append(name))
    monkeypatch.setattr(fetch_feed.fetch_market, "send_night", lambda: ran.append("night") or 1 / 0)
    monkeypatch.setattr(market_files, "put", lambda *paths, **_: sent.append([path.name for path in paths]))
    monkeypatch.setattr(fetch_feed.subprocess, "run", lambda *words, **_: ran.append("clock"))
    monkeypatch.setattr(fetch_feed, "_draw_headlines", lambda: ran.append("draw"))
    fetch_feed.watch(reporter, tmp_path, NOW + 1300)
    assert sent[0] == ["news_feed.json.gz", "company_news.json.gz"] and len(sent) == 1
    assert quick.count("feed_us.json") > 15 and quick.count("feed_in.json") > 15
    assert ran.count("draw") == 1 and ran.count("clock") == 3 and ran.count("night") > 15
    fetch_feed.watch(reporter, tmp_path, clock[0] + 4000)
    assert len(sent) >= 2  # also without anything new, so that everybody sees that it still looks


def _run(status="completed", conclusion="success", minutes=5):
    return {"status": status, "conclusion": conclusion, "updated_at": str(pd.Timestamp("2026-12-27 03:00Z") - pd.Timedelta(minutes=minutes))}


@pytest.mark.parametrize("runs, missing", [
    ([], True), ([_run("in_progress", None)], False), ([_run("pending", None)], False), ([_run()], True), ([_run(conclusion="failure")], True),
    ([_run(conclusion="failure")] * 3, False), ([_run(conclusion="failure", minutes=90)] * 3, True),
])
def test_the_reporter_is_started_again_at_any_hour_but_not_when_it_is_broken(runs, missing):
    started = []
    market_jobs.start_reporter(pd.Timestamp("2026-12-27 03:00Z"), lambda file: runs, lambda file, inputs: started.append(file))  # a Sunday
    assert started == ["company-news.yml"] * missing


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_an_open_page_gets_the_newest_items():
    script = f"""
const {{ feed }} = await import("{(ROOT / 'fast_site/newest.js').as_uri()}");
let now = 1e12, reads = 0, text = "one"; Date.now = () => now;
const env = {{ FILES: {{ get: async (name) => {{ reads++; if (text === "fail") throw new Error("gone"); return name === "feed_us.json" ? {{ text: async () => text }} : null; }} }} }};
const out = [await feed(env, "us"), await feed(env, "in"), await feed({{}}, "us")];
text = "two"; out.push(await feed(env, "us"), reads); now += 31000; out.push(await feed(env, "us")); now += 31000; text = "fail"; out.push(await feed(env, "us"));
console.log(JSON.stringify(out));"""
    done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == ["one", None, None, "one", 2, "two", "two"]


def test_the_labor_offices_feed_and_the_feds_decision():
    xml = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>CPI for all items decreases 0.1% in November; gasoline falls</title><link href="https://www.bls.gov/a.htm"/>
<content>In November, the Consumer Price Index for All Urban Consumers fell 0.1 percent, seasonally adjusted (SA), and rose 3.7 percent over the last 12 months. The index for all items less food rose.</content><published>2026-12-10T08:00:44.161-05:00</published></entry></feed>'''
    [item] = feed.official(xml, "Bureau of Labor Statistics")
    assert item["weight"] == 3 and item["label"] == "Economy" and item["time"] == int(pd.Timestamp("2026-12-10 13:00:44Z").timestamp())
    assert item["detail"].startswith("\u201cIn November, the Consumer Price Index for All Urban Consumers fell 0.1 percent")
    page = "<p>Inflation is high.</p><p>In support of its goals, the Committee decided to raise the target range for the federal funds rate to 4 to 4.25 percent. More follows.</p>"
    assert feed.decided(page) == "\u201cthe Committee decided to raise the target range for the federal funds rate to 4 to 4.25 percent.\u201d" and feed.decided("<p>Nothing</p>") == ""


def test_a_report_is_dated_when_it_could_first_be_read(reporter, monkeypatch):
    item = {"id": "https://www.bls.gov/a.htm", "time": NOW - 1800, "kind": "official", "label": "Economy", "title": "CPI falls", "source": "Bureau of Labor Statistics", "link": "", "tickers": [], "detail": "", "weight": 3}
    monkeypatch.setattr(fetch_feed, "_get", lambda url: b"")
    monkeypatch.setattr(feed, "official", lambda xml, source: [item])
    assert reporter.reports(NOW) is True and reporter.reports(NOW + 600) is False
    assert reporter.items["us"][0]["time"] == NOW


def test_a_saved_headline_goes_once_the_rules_no_longer_take_it():
    kept = {"kind": "headline", "tickers": [], "label": "Oil and Gold", "title": "Brent crude falls below $60", "source": "CNBC"}
    assert feed.still_fits(kept, "us")
    assert not feed.still_fits(kept | {"title": "US Strikes in Cuba Targeted Crude-Looking, Seemingly Cheap Weapons", "source": "Mint"}, "us")
    assert feed.still_fits(kept | {"title": "Acme opens a plant", "label": "Company News", "tickers": ["ACME"]}, "us")


@pytest.mark.parametrize("title, about", [
    ("Meta halts smart glasses sales over privacy risks", "META"), ("The Hershey Company Announces a Deal", "HSY"), ("Snap agrees to pay up to $500M in youth safety settlement", ""),
    ("Netherlands orders Meta to halt smart glasses sales", ""), ("Hershey and Meta agree on a price", ""), ("Greg Abbott's data center audit cleared 344 Texas projects", ""),
    ("APA Group seeks $1.2 billion for power generation", ""), ("TPG Telecom forecasts lower depreciation", ""), ("EQT Healthcare Growth to acquire a majority stake", ""), ("Merck KGaA Completes $11.3 Bln Acquisition", ""), ("Merck raises its forecast", "MRK"), ("APA Stock Falls On Oil Prices", "APA"), ("Hershey Q2 Profit Climbs", "HSY"),
])
def test_a_logo_stands_only_beside_a_headline_about_that_company(title, about):
    names = {"META": "Meta Platforms, Inc.", "HSY": "The Hershey Company", "SNAP": "Snap Inc.", "ABT": "Abbott Laboratories", "APA": "APA Corporation", "TPG": "TPG Inc.", "EQT": "EQT Corporation", "QTWO": "Q2 Holdings, Inc.", "MRK": "Merck & Co., Inc."}
    assert feed.news.Finder(names).about(title) == about


def test_saved_headlines_follow_the_rules_of_today():
    finder = feed.news.Finder({"META": "Meta Platforms, Inc."})
    item = {"kind": "headline", "tickers": ["META"], "title": "Meta title: Snap agrees to pay up to $500M in youth safety settlement"}
    assert feed.checked_again([item, item | {"title": "Meta cuts jobs"}, {"kind": "filing", "tickers": ["APO"], "title": "x"}], finder, finder) == [
        {"kind": "headline", "tickers": ["META"], "title": "Meta cuts jobs", "about": "META"}, {"kind": "filing", "tickers": ["APO"], "title": "x"}]
