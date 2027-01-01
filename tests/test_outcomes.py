"""Checks what came out of results and reports, beside what was expected. No network needed."""

import json

import pandas as pd
import pytest

import coming
import countries
import fetch_feed
import news_feed
import outcomes

NOW = int(pd.Timestamp("2027-01-12T18:00Z").timestamp())
SIZES = {"DAL": 6e10, "JPM": 9e11, "TINY": 1e9, **{f"L{n}": 2e11 + n for n in range(8)}}
JOBS = "Total nonfarm payroll employment was essentially unchanged in November (-6,000), and the unemployment rate changed little at 4.0 percent, the U.S. Bureau of Labor Statistics reported today."
PRICES = "The all items index rose 3.7 percent for the 12 months ending November. The all items less food and energy index rose 2.9 percent over the year. The energy index increased 13.9 percent over the 12 months ending in November."
PRODUCERS = "The Producer Price Index for final demand fell 0.1 percent in November. On an unadjusted basis, the index for final demand increased 5.7 percent for the 12 months ended in November."
FED = "Change From Month One Year Ago November 2026 +3.8% October 2026 +3.9% The PCE price index"


def _results(ticker, actual=None, expected=1.0, time=NOW - 3600):
    return {"id": f"{ticker} 2027-01-12", "kind": "results", "name": ticker, "ticker": ticker, "time": time, "link": "https://www.sec.gov/1", "expected": expected, "actual": actual, "said": []}


def _report(name="New Unemployment Claims", actual=195.0, expected=181.0, time=NOW - 7200):
    return {"id": f"{name} 2027-01-12", "kind": "report", "name": name, "ticker": "", "time": time, "link": "https://www.dol.gov/ui/data.pdf", "expected": expected, "actual": actual}


def test_a_profit_per_share_counts_only_as_the_company_says_it():
    said = outcomes.a_share("Revenue of $15.32 billion. Diluted earnings per share were $1.45, compared to $1.55 a year ago. " + "x " * 200 + "Net loss per share was $(0.12).")
    assert outcomes.confirms(said, 1.45) and outcomes.confirms(said, 1.449) and outcomes.confirms(said, -.12) and not outcomes.confirms(said, 1.44) and not outcomes.confirms(said, -1.45)


@pytest.mark.parametrize("text, name, actual, wrong", [
    (JOBS, "Jobs Report: Jobs Added", -6.0, 6.0), (JOBS, "Jobs Report: Unemployment Rate", 4.0, 6.0), (PRICES, "Consumer Inflation (CPI)", 3.7, 2.9), (PRICES, "Consumer Inflation Without Food and Energy", 2.9, 3.7),
    (PRODUCERS, "Producer Inflation (PPI)", 5.7, .1), (FED, "The Fed's Inflation Measure (PCE)", 3.8, 3.9), ("Real GDP increased at an annual rate of 4.3 percent in the third quarter.", "Economic Growth (GDP), Final", 4.3, -4.3),
])
def test_an_economic_figure_counts_only_as_its_office_says_it(text, name, actual, wrong):
    assert outcomes.agrees(text, name, actual) and not outcomes.agrees(text, name, wrong) and not outcomes.agrees("", name, actual)


def test_a_confirmed_figure_stays_and_old_ones_go():
    kept = outcomes.add([], [_results("DAL", 1.45), _results("JPM", time=NOW - 16 * 86400)], NOW)
    again = outcomes.add(kept, [_results("DAL", None, None, NOW)], NOW)
    assert [one["ticker"] for one in again] == ["DAL"] and (again[0]["actual"], again[0]["expected"], again[0]["time"]) == (1.45, 1.0, NOW - 3600)


def test_home_shows_the_report_first_then_the_largest_and_counts_the_rest():
    now = pd.Timestamp(NOW, unit="s", tz="UTC")
    lines, rest = coming.just_out([_report(), *[_results(f"L{n}", 1.0 + (n % 2) * .1) for n in range(8)], _results("TINY", 2.0), _results("JPM"), _results("DAL", 1.2, None)], now, SIZES)
    assert [line["what"] for line in lines] == ["New Unemployment Claims", "L7’s results", "L6’s results"] and lines[0]["said"] == "195,000 people, above the 181,000 expected."
    assert lines[1]["said"] == "$1.10 a share, above the $1.00 expected." and lines[2]["said"] == "$1.00 a share, as expected." and lines[1]["link"] == "stock?stock=L7"
    assert rest == "9 large companies reported in the past day. 4 of the 8 confirmed so far did better than expected."
    lines, rest = coming.just_out([_results("JPM")], now, SIZES)
    assert lines[0]["said"] == "Out now. Read the report." and lines[0]["link"].startswith("https://www.sec.gov") and rest == ""
    assert coming.just_out([_results("JPM", time=NOW - 90000)], now, SIZES) == ([], "")
    assert coming.just_out([_results("JPM", -.6, .08)], now, SIZES)[0][0]["said"] == "−$0.60 a share. Expected $0.08."  # a one-time cost is perhaps in only one of them
    assert coming.just_out([_report("Fed Minutes", None, None)], now, SIZES, stories={"Fed Minutes": "stories#a"})[0][0]["link"] == "stories#a"


def test_what_is_expected_belongs_to_the_quarter_that_is_reported():
    estimates = pd.DataFrame({"soonEnd": ["2026-12-31"], "soonEps": [1.393], "soonEpsAgo": [1.55]}, index=["DAL"])
    assert coming.expected_of("DAL", pd.Timestamp("2027-01-12", tz=countries.US.zone), estimates, countries.US) == "Expected $1.39 a share, $1.55 a year ago."
    assert coming.expected_of("DAL", pd.Timestamp("2027-04-12"), estimates, countries.US) == "" and coming.expected_of("XX", pd.Timestamp("2027-01-12"), estimates, countries.US) == ""


def test_the_reporter_waits_for_the_reports_own_words(monkeypatch):
    reporter = fetch_feed.Reporter(None, {"until": NOW, "news": {}})
    reporter.companies, reporter.sizes = {"DAL": "Delta Air Lines, Inc."}, {"DAL": 6e10}
    row = ("1", "8-K", "27904", "Filer", "2.02,9.01", NOW - 600, "https://www.sec.gov/1")
    reporter._results("DAL", row, ["<TYPE>EX-99.1\n<TEXT>Adjusted earnings per share of $1.45</TEXT>", "<TYPE>GRAPHIC per share $9.99"])
    assert reporter.out[0]["said"] == [1.45] and reporter.out[0]["name"] == "Delta Air Lines"
    actual = {"epsactual": None, "claims": None}

    def calendar(kind, *_):
        if kind == "economic_event":
            return [{"econ_release": "Initial Jobless Clm*", "startdatetime": "2027-01-12T13:30:00.000Z", "period": None, "consensus_estimate": 181.0, "after_release_actual": actual["claims"]}]
        return [{"ticker": "DAL", "startdatetime": "", "epsestimate": 1.39, "epsactual": actual["epsactual"]}]

    monkeypatch.setattr(fetch_feed, "_calendar", calendar)
    monkeypatch.setattr(fetch_feed, "_get", lambda address: b"observation_date,ICSA\n2027-01-02,181000\n2027-01-09,195000\n")
    find = lambda kind: next(one for one in reporter.out if one["kind"] == kind)
    assert reporter.figures(NOW) and find("report").get("actual") is None and find("results").get("actual") is None and find("results")["expected"] == 1.39
    actual.update(epsactual=1.44, claims="190")  # neither is in the report
    reporter.figures(NOW)
    assert find("report").get("actual") is None and find("results").get("actual") is None
    actual.update(epsactual=1.45, claims="195")
    assert reporter.figures(NOW) and find("report")["actual"] == 195.0 and find("report")["before"] == 181.0 and find("results")["actual"] == 1.45 and not reporter.figures(NOW)
    small = json.loads(news_feed.small(reporter.saved(), "us", NOW))
    assert small["out"] == {"DAL": [1.45, 1.39, "https://www.sec.gov/1"]} and "out" not in json.loads(news_feed.small(reporter.saved(), "in", NOW))


def test_the_calendar_keeps_who_reported_and_how_the_stock_moved():
    at = lambda text: int(pd.Timestamp(text).timestamp())
    evening, morning = _results("JPM", 5.9, 5.8, at("2027-01-08T22:00Z")), _results("DAL", 1.45, 1.39, at("2027-01-12T12:00Z"))
    old, tiny = _results("L1", 1.1, 1.0, NOW - 16 * 86400), _results("TINY", 1.1)
    now = pd.Timestamp(NOW, unit="s", tz="UTC")
    assert coming.results_out([old, evening, tiny, morning, _report()], now, SIZES, 2e9) == [morning, evening]
    moves = pd.DataFrame({"ticker": ["JPM", "JPM"], "day": ["2026-10-13", "2027-01-11"], "move": [.01, -.02]})
    assert coming.moved(evening, moves, {"JPM": .5}, "2027-01-12") == (-.02, False)  # Friday evening counts on Monday
    assert coming.moved(evening, moves.iloc[:0], {"JPM": .03}, "2027-01-11") == (.03, True)
    assert coming.moved(morning, moves, {"DAL": .04}, "2027-01-12") == (.04, True) and coming.moved(morning, moves, {"DAL": .04}, "2027-01-11") == (None, False)
    assert coming.came(morning) == "$1.45 a share, above the $1.39 expected." and "confirms" in coming.came(_results("JPM"))
    assert coming.report_came(_report()) == "195,000 people, above the 181,000 expected." and coming.report_came(_report(actual=None)) == "Out now."
    assert coming.report_came(_report(expected=None) | {"before": 181.0}) == "195,000 people, up from 181,000 last time." and coming.report_came(_report(expected=None) | {"before": 195.0}) == "195,000 people, the same as last time."
    assert coming.report_came(_report(expected=None)) == "195,000 people." and "expected" in coming.report_came(_report() | {"before": 182.0})


def test_expected_figures_stand_beside_a_year_ago():
    row = {"soonEnd": "2026-12-31", "soonSales": 51e9, "soonSalesAgo": 46e9, "soonEps": 5.81, "soonEpsAgo": 4.63}
    say = lambda **other: coming.expected_figures("JPM", pd.Timestamp("2027-01-14"), pd.DataFrame([row | other], index=["JPM"]), countries.US)
    assert say() == [(coming.PROFIT, "$5.81", "Was $4.63"), (coming.SALES, "$51.0B", "Up 11%")] and say(soonSales=46.1e9)[1][2] == "Unchanged"
    assert say(soonSalesAgo=float("nan"), soonEps=float("nan")) == [(coming.SALES, "$51.0B", "")] and say(soonEnd="2026-06-30") == [] and len(say(soonSales=float("nan"))) == 1
