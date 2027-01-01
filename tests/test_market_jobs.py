"""market_jobs.py: which jobs have to follow a market, and that each is started when GitHub forgot to."""

import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

import market_jobs

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / ".github/workflows"


@pytest.mark.parametrize("moment, code", [
    ("2026-12-28 00:30Z", None), ("2026-12-28 00:50Z", "in"), ("2026-12-28 03:45Z", "in"), ("2026-12-28 10:05Z", "in"), ("2026-12-28 10:30Z", None),
    ("2026-12-28 11:35Z", "us"), ("2026-12-28 20:50Z", "us"), ("2026-12-28 21:30Z", None), ("2026-07-06 10:35Z", "us"),  # New York's summer
    ("2026-12-26 05:00Z", None), ("2026-12-25 05:00Z", None),  # a Saturday, and a day on which India's exchange is closed
])
def test_a_market_is_followed_from_before_it_opens_until_its_last_prices(moment, code):
    assert [country.code for country in market_jobs.followed(pd.Timestamp(moment))] == ([code] if code else [])


def _run(number, title, status="in_progress", began="2026-12-28T01:00:00Z", ended=None, conclusion=None):
    return {"id": number, "display_title": title, "status": status, "conclusion": conclusion, "run_started_at": began, "updated_at": ended or began}


def test_only_what_is_missing_is_started():
    now, started = pd.Timestamp("2026-12-28 03:00Z"), []
    runs = {"india-live.yml": [_run(1, "Follow India's market", "completed")], "cloudflare-live.yml": [_run(2, "Follow the day on the fast site (in)")]}
    market_jobs.start_missing(now, runs.get, lambda file, inputs: started.append((file, inputs)))
    assert started == [("india-live.yml", {})]


def test_the_other_country_and_headlines_do_not_count():
    now, started = pd.Timestamp("2026-12-28 14:00Z"), []
    runs = {"market-live.yml": [_run(1, "Follow the market", "queued")], "cloudflare-live.yml": [_run(2, "Follow the day on the fast site (in)"), _run(3, "Follow the day on the fast site (news)")]}
    market_jobs.start_missing(now, runs.get, lambda file, inputs: started.append((file, inputs)))
    assert started == [("cloudflare-live.yml", {"country": "us"})]


def test_a_job_that_ends_at_githubs_limit_does_not_count_itself():
    now, started = pd.Timestamp("2026-12-28 09:00Z"), []
    runs = {"india-live.yml": [_run(7, "Follow India's market")], "cloudflare-live.yml": [_run(8, "Follow the day on the fast site (in)")]}
    market_jobs.start_missing(now, runs.get, lambda file, inputs: started.append(file), leaving=7)
    assert started == ["india-live.yml"]


@pytest.mark.parametrize("began, ended, again", [
    ("2026-12-28T12:00:00Z", "2026-12-28T14:46:00Z", False),  # it saw that there is no trading, as on a holiday
    ("2026-12-28T12:00:00Z", "2026-12-28T17:40:00Z", True),  # GitHub's limit
    ("2026-12-28T12:00:00Z", "2026-12-28T12:01:00Z", True),  # before the market opened
    ("2026-12-27T14:00:00Z", "2026-12-27T15:00:00Z", True),  # another day
])
def test_a_job_that_found_the_market_closed_is_not_started_again(began, ended, again):
    started, done = [], _run(1, "Follow the market", "completed", began, ended, "success")
    runs = {"market-live.yml": [done], "cloudflare-live.yml": [_run(2, "Follow the day on the fast site (us)")]}
    market_jobs.start_missing(pd.Timestamp("2026-12-28 18:00Z"), runs.get, lambda file, inputs: started.append(file))
    assert started == ["market-live.yml"] * again
    runs["market-live.yml"] = [done | {"conclusion": "failure"}]
    started.clear()
    market_jobs.start_missing(pd.Timestamp("2026-12-28 18:00Z"), runs.get, lambda file, inputs: started.append(file))
    assert started == ["market-live.yml"]


def test_a_job_that_leaves_early_on_its_own_has_no_successor():
    runs = {"market-live.yml": [_run(7, "Follow the market", began="2026-12-28T12:00:00Z")], "cloudflare-live.yml": [_run(8, "Follow the day on the fast site (us)")]}
    market_jobs.start_missing(pd.Timestamp("2026-12-28 14:46Z"), runs.get, lambda *job: pytest.fail("started"), leaving=7)


def test_nothing_starts_at_night():
    market_jobs.start_missing(pd.Timestamp("2026-12-28 23:00Z"), lambda file: pytest.fail("no need to look"), lambda *job: pytest.fail("started"))


def test_one_that_cannot_be_started_does_not_stop_the_other():
    started = []

    def start(file, inputs):
        if file == "india-live.yml":
            raise RuntimeError("refused")
        started.append(file)
    assert market_jobs.start_missing(pd.Timestamp("2026-12-28 03:00Z"), lambda file: [], start) == ["india-live.yml: refused"]
    assert started == ["cloudflare-live.yml"]


def _daily(moment, runs):
    started = []
    assert market_jobs.start_daily(pd.Timestamp(moment), lambda file: runs.get(file, []), lambda file, inputs: started.append(file)) == []
    return started


def test_a_daily_job_that_github_skipped_is_started_once():
    old = {file: [_run(1, "", "completed", "2026-12-25T23:30:00Z")] for file in market_jobs.DAILY}
    assert _daily("2026-12-28 21:30Z", old) == []  # GitHub may still start it, and India's is too long ago
    assert _daily("2026-12-28 12:00Z", old) == ["india-prices.yml"]
    assert _daily("2026-12-29 00:16Z", old) == ["market-today.yml", "price-bars.yml"]  # after midnight, and the last one waits for both
    running, done = [_run(2, "", began="2026-12-29T00:16:00Z")], [_run(3, "", "completed", "2026-12-29T00:16:00Z", conclusion="failure")]
    assert _daily("2026-12-29 00:26Z", old | {"market-today.yml": done, "price-bars.yml": running}) == []
    assert _daily("2026-12-29 00:36Z", old | {"market-today.yml": done, "price-bars.yml": done}) == ["market-pulse.yml"]
    assert _daily("2026-12-29 00:46Z", dict.fromkeys(market_jobs.DAILY, done)) == []


def test_no_daily_job_on_a_day_without_trading_or_the_next_morning():
    assert _daily("2026-12-26 23:59Z", {}) == [] and _daily("2026-12-29 09:30Z", {}) == []
    assert _daily("2026-12-25 12:00Z", {}) == []  # India's exchange is closed
    assert "market-today.yml" in _daily("2026-12-26 01:00Z", {})  # Friday's, on Saturday


def _options(moment, *began):
    started = []
    assert market_jobs.start_options(pd.Timestamp(moment), lambda file: [_run(1, "", "completed", at) for at in began], lambda file, inputs: started.append(file)) == []
    return bool(started)


def test_unusual_options_are_collected_when_github_is_late():
    assert not _options("2026-12-28 15:00Z")  # GitHub may still start it
    assert _options("2026-12-28 15:20Z", "2026-12-28T04:00:00Z") and not _options("2026-12-28 15:20Z", "2026-12-28T15:01:00Z")
    assert _options("2026-12-28 22:20Z", "2026-12-28T17:50:00Z")  # the new day needs a run after the close
    assert _options("2026-12-29 00:10Z", "2026-12-28T22:20:00Z") and not _options("2026-12-29 00:10Z", "2026-12-29T00:05:00Z")
    assert not _options("2026-12-26 15:20Z") and not _options("2026-12-28 12:00Z")  # a Saturday, and before the open
    text = (FOLDER / market_jobs.OPTIONS).read_text(encoding="utf-8")
    for clock in market_jobs.OPTION_CLOCKS:
        hour, minute = clock.split(":")
        assert f'cron: "{int(minute)} {int(hour)} * * 1-5"' in text


def test_the_daily_times_are_those_of_the_workflows():
    for file, (_, clock, _) in market_jobs.DAILY.items():
        hour, minute = map(int, clock.split(":"))
        text = (FOLDER / file).read_text(encoding="utf-8")
        assert f'cron: "{minute} {hour} * * 1-5"' in text and "workflow_dispatch" in text, file


def test_the_workflows_fit():
    for country, jobs in market_jobs.JOBS.items():
        for file, inputs in jobs:
            text = (FOLDER / file).read_text(encoding="utf-8")
            assert "workflow_dispatch" in text and re.search(r"actions: write", text), file
            assert "market_jobs.py --leaving" in text, file  # a successor for one that ends at GitHub's limit
    assert "run-name: Follow the day on the fast site (${{" in (FOLDER / "cloudflare-live.yml").read_text(encoding="utf-8")
    clock = (FOLDER / "market-clock.yml").read_text(encoding="utf-8")
    assert all(f"name: {name}\n" in "".join(path.read_text(encoding="utf-8") for path in FOLDER.glob("*.yml")) for name in re.findall(r'"([A-Z][^"]+)"', clock))
    assert "actions: write" in clock and "python market_jobs.py" in clock


TICK = """
import { tick } from "%s";
const check = (fine, what) => { if (!fine) { console.error(what); process.exit(1); } };
let asked = [], status = 204;
globalThis.fetch = async (to, options) => { asked.push([to, options]); return new Response(status === 204 ? null : "Bad credentials", { status }); };
await tick({}); check(asked.length === 0, "without a key nothing is asked");
await tick({ CLOCK_KEY: "k" });
const [[to, { method, headers, body }]] = asked;
check(to === "https://api.github.com/repos/AyaanSM/Automated-Investment-Screener/actions/workflows/market-clock.yml/dispatches" && method === "POST", to);
check(headers.authorization === "Bearer k" && headers["user-agent"] && JSON.parse(body).ref === "main", "GitHub needs all of these");
await tick({ CLOCK_KEY: "k", REPOSITORY: "a/site" }); check(asked[1][0] === "https://api.github.com/repos/a/site/actions/workflows/market-clock.yml/dispatches", asked[1][0]);
status = 401;
const error = await tick({ CLOCK_KEY: "old" }).then(() => null, String);
check(error?.includes("401") && !error.includes("old"), `a refusal has to show in Cloudflare's list, without the key: ${error}`);
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_cloudflares_timer_starts_the_clock():
    done = subprocess.run(["node", "--input-type=module", "-e", TICK % (ROOT / "fast_site/clock.js").as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr[-1500:]


def test_the_timer_and_its_key_reach_cloudflare():
    from test_account_lists import config
    assert config()["triggers"]["crons"] == ["*/10 * * * *"]
    assert re.search(r"scheduled\(.*tick\(env\)", (ROOT / "fast_site/worker.js").read_text(encoding="utf-8"), re.S)
    publishing = (FOLDER / "cloudflare.yml").read_text(encoding="utf-8")
    assert publishing.count("CLOCK_KEY: ${{ secrets.CLOCK_KEY }}") == 2 and '.key == "CLOCK_KEY"' in publishing


@pytest.mark.parametrize("now, runs, expected", [
    ("2027-01-01 07:30Z", [], 0), ("2027-01-01 08:00Z", [], 1), ("2027-01-03 12:00Z", [], 1), ("2027-01-01 08:00Z", ["2027-01-01T07:40:00Z"], 0),
    ("2027-01-05 08:00Z", ["2027-01-01T07:40:00Z"], 1), ("2027-01-05 08:00Z", ["2027-01-05T07:40:00Z"], 0), ("2027-01-20 08:00Z", [], 0), ("2027-02-01 08:00Z", [], 0),
])
def test_the_strategies_get_their_new_lists_when_github_forgot(now, runs, expected):
    started = []
    assert market_jobs.start_quarterly(pd.Timestamp(now), lambda _: [_run(1, "", "completed", began=began) for began in runs], lambda file, inputs: started.append(file)) == []
    assert len(started) == expected


def test_the_quarterly_days_are_those_of_the_workflow():
    text = (FOLDER / market_jobs.QUARTERLY).read_text(encoding="utf-8")
    hour, minute = market_jobs.QUARTER_CLOCK.split(":")
    for day in market_jobs.QUARTER_DAYS:
        assert f'cron: "{int(minute)} {int(hour)} {day} 1,4,7,10 *"' in text


@pytest.mark.parametrize("moment, there, expected", [
    ("2026-12-31T02:10", {}, ["official-lists.yml"]),  # the evening's of December 30
    ("2026-12-31T02:10", {"official-lists.yml": "2026-12-30T22:50"}, []),
    ("2026-12-31T05:10", {"official-lists.yml": "2026-12-30T22:50"}, ["announcements.yml"]),
    ("2026-12-31T06:30", {"announcements.yml": "2026-12-31T05:10", "official-lists.yml": "2026-12-30T22:50"}, ["risk-changes.yml"]),
    ("2027-01-01T06:30", {"official-lists.yml": "2026-12-31T22:50"}, ["announcements.yml", "risk-changes.yml"]),
    ("2027-01-02T06:30", {"official-lists.yml": "2027-01-01T22:50"}, ["announcements.yml", "risk-changes.yml"]),  # Friday's, on Saturday
    ("2027-01-03T06:30", {}, []),
    ("2027-01-04T06:30", {}, []),  # Sunday has none
    ("2027-01-04T16:40", {}, []),  # GitHub may still start it
])
def test_the_private_records_are_saved_when_github_forgot(moment, there, expected):
    started = []
    market_jobs.start_records(pd.Timestamp(moment, tz="UTC"), lambda file: [{"run_started_at": f"{there[file]}:00Z"}] if file in there else [], lambda file, inputs: started.append(file))
    assert started == expected


def test_the_records_clocks_are_those_of_the_workflows():
    for file, clock, before in market_jobs.RECORDS:
        hour, minute = map(int, clock.split(":"))
        days = "2-6" if before else "1-5"
        assert f'cron: "{minute} {hour} * * {days}"' in (ROOT / ".github/workflows" / file).read_text(encoding="utf-8")


def test_the_jobs_of_the_figures_can_have_a_repository_of_their_own(monkeypatch):
    asked = []
    monkeypatch.setattr(market_jobs.subprocess, "run", lambda words, env=None, **_: asked.append((words, (env or {}).get("GH_TOKEN"))) or type("Done", (), {"returncode": 0, "stdout": '{"workflow_runs": []}'}))
    monkeypatch.setattr(market_jobs, "REPOSITORY", "a/site")
    monkeypatch.setenv("CLOCK_KEY", "k")
    for theirs, repository, key in (("", "a/site", None), ("a/figures", "a/figures", "k")):
        monkeypatch.setattr(market_jobs, "DATA_REPOSITORY", theirs)
        asked.clear()
        for file in ("price-bars.yml", "options.yml", "strategies.yml", "announcements.yml"):
            assert market_jobs._runs_of(file) == []
            market_jobs._start(file, {})
        assert all(f"repos/{repository}/" in " ".join(words) and with_key == key for words, with_key in asked) and len(asked) == 8
        asked.clear()
        market_jobs._runs_of("market-live.yml")  # stays with the site
        assert "repos/a/site/" in " ".join(asked[0][0]) and asked[0][1] is None
