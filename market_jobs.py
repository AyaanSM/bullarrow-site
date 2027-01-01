"""Starts the jobs that follow a market during the day, and those that renew the files after its close, where GitHub didn't.

    python market_jobs.py                 whatever is missing now
    python market_jobs.py --leaving 123   run 123 is about to end. If the market is still open, another takes over

It also keeps the news reporter going, which works day and night.

market-clock.yml asks every ten minutes, and so does the reporter itself. GitHub makes only some of the starts that a workflow is scheduled for, and late, so
any of them that comes in the hours before a market opens is enough. The jobs themselves wait for the open.
"""

import argparse
import json
import os
import subprocess
import sys

import pandas as pd

import countries

REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "AyaanSM/Automated-Investment-Screener")
DATA_REPOSITORY = os.environ.get("DATA_REPOSITORY", "")  # where the jobs that make the figures are, if not here. CLOCK_KEY may start them there
AHEAD = pd.Timedelta(hours=3)  # before the market opens
AFTER = pd.Timedelta(minutes=5)  # after its last prices, for a job that has to publish them
LONG = pd.Timedelta(hours=5)  # one that ran for this long ended at GitHub's limit, and not because the market is closed
WAITING = {"queued", "in_progress", "pending", "waiting", "requested"}
JOBS = {
    "in": (("india-live.yml", {}), ("cloudflare-live.yml", {"country": "in"})),
    "us": (("market-live.yml", {}), ("cloudflare-live.yml", {"country": "us"})),
}

# Once after each trading day: when GitHub should start it (UTC, as in the workflow), and which others have to be done first,
# because "Publish the whole site at Cloudflare" follows the last one and should find everything there.
DAILY = {
    "india-prices.yml": ("in", "10:40", ()),
    "market-today.yml": ("us", "21:20", ()),
    "price-bars.yml": ("us", "21:50", ()),
    "market-pulse.yml": ("us", "23:10", ("market-today.yml", "price-bars.yml")),
}
PATIENCE = pd.Timedelta(minutes=25)  # GitHub's own start is often this late
TOO_LATE = pd.Timedelta(hours=10)  # after that the next trading day is near


def _hours(country, now):
    """When its market opens and closes on the day of a moment."""
    return (pd.Timestamp.combine(countries.local(now, country).date(), hour).tz_localize(country.zone) for hour in (country.opens, country.closes))


def followed(now):
    """The countries whose market needs its jobs at a moment."""
    found = []
    for country in countries.COUNTRIES.values():
        opens, closes = _hours(country, now)
        if countries.trades_on(opens.date(), country) and opens - AHEAD <= now < closes + pd.Timedelta(minutes=country.delay) + AFTER:
            found.append(country)
    return found


def is_there(runs, inputs, now, opened, leaving=None):
    """Whether one of a workflow's runs does the work, waits in line for it, or found that there is none today, as on a US holiday."""
    ending = f"({inputs['country']})" if inputs else ""  # its title names the country, see run-name
    for run in runs:
        began = pd.Timestamp(run["run_started_at"])
        if not run["display_title"].endswith(ending):
            continue
        if run["status"] in WAITING and (run["id"] != leaving or now - began < LONG):
            return True
        ended = pd.Timestamp(run["updated_at"])
        if run["status"] == "completed" and run["conclusion"] == "success" and ended > opened and ended - began < LONG:
            return True
    return False


def start_missing(now, runs_of, start, leaving=None):
    """Returns what went wrong. One job that can't be started doesn't keep the others from it."""
    problems = []
    for country in followed(now):
        opened, _ = _hours(country, now)
        for file, inputs in JOBS[country.code]:
            try:
                if not is_there(runs_of(file), inputs, now, opened, leaving):
                    start(file, inputs)
            except RuntimeError as error:
                problems.append(f"{file}: {error}")
    return problems


def daily_due(now):
    """{workflow: when it was due}, for those of the past hours that GitHub had its chance to start."""
    found = {}
    for file, (code, clock, _) in DAILY.items():
        due = pd.Timestamp(f"{now:%Y-%m-%d} {clock}", tz="UTC")
        due -= pd.Timedelta(days=int(due > now))
        if countries.trades_on(due.date(), countries.COUNTRIES[code]) and PATIENCE <= now - due <= TOO_LATE:
            found[file] = due
    return found


def start_daily(now, runs_of, start):
    """Each at most once: one that failed isn't started again, because it would likely fail again."""
    problems = []
    for file, due in daily_due(now).items():
        try:
            since = lambda name, moment: [run for run in runs_of(name) if pd.Timestamp(run["run_started_at"]) >= moment]
            first = [since(name, pd.Timestamp(f"{due:%Y-%m-%d} {DAILY[name][1]}", tz="UTC")) for name in DAILY[file][2]]
            if not since(file, due) and all(runs and all(run["status"] == "completed" for run in runs) for runs in first):
                start(file, {})
        except RuntimeError as error:
            problems.append(f"{file}: {error}")
    return problems


OPTIONS = "options.yml"
OPTION_CLOCKS = ("14:52", "17:22", "21:52", "23:37")  # as in the workflow. Each pair has a second try. A day that isn't read by the next open is lost


def start_options(now, runs_of, start):
    """The unusual options, which publish the day before after the open and read the new day after the close."""
    today = pd.Timestamp(f"{now:%Y-%m-%d}", tz="UTC")
    clocks = [day + pd.Timedelta(f"{clock}:00") for day in (today - pd.Timedelta(days=1), today) for clock in OPTION_CLOCKS]
    due = max(moment for moment in clocks if moment <= now)
    if not countries.trades_on(due.date(), countries.US) or not PATIENCE <= now - due <= TOO_LATE:
        return []
    try:
        if not any(pd.Timestamp(run["run_started_at"]) >= due for run in runs_of(OPTIONS)):
            start(OPTIONS, {})
    except RuntimeError as error:
        return [f"{OPTIONS}: {error}"]
    return []


QUARTERLY = "strategies.yml"
QUARTER_DAYS, QUARTER_CLOCK = (1, 5), "07:23"  # of the first month, as in the workflow. The first run has the new lists, which should be out before the strategies buy that day or later


def start_quarterly(now, runs_of, start):
    """The tests of the strategies, on the days when GitHub should have started them."""
    if now.month % 3 != 1:
        return []
    due = [pd.Timestamp(f"{now:%Y-%m}-{day:02} {QUARTER_CLOCK}", tz="UTC") for day in QUARTER_DAYS]
    due = [moment for moment in due if PATIENCE <= now - moment <= pd.Timedelta(days=3)]
    try:
        if due and not any(pd.Timestamp(run["run_started_at"]) >= due[-1] for run in runs_of(QUARTERLY)):
            start(QUARTERLY, {})
    except RuntimeError as error:
        return [f"{QUARTERLY}: {error}"]
    return []


# The owner's private records. A day that isn't saved is lost for some of them. The clocks are those of the workflows, and the nightly ones belong to the trading day before
RECORDS = (("announcements.yml", "04:37", 1), ("risk-changes.yml", "05:52", 1), ("official-lists.yml", "16:24", 0), ("official-lists.yml", "22:36", 0))


def start_records(now, runs_of, start):
    """Each once per clock, as start_daily does it. Of two clocks that passed only the later counts, so a job isn't started twice at once."""
    problems, latest = [], {}
    for file, clock, before in RECORDS:
        due = pd.Timestamp(f"{now:%Y-%m-%d} {clock}", tz="UTC")
        due -= pd.Timedelta(days=int(due > now))
        if countries.trades_on((due - pd.Timedelta(days=before)).date(), countries.US) and PATIENCE <= now - due <= TOO_LATE:
            latest[file] = max(due, latest.get(file, due))
    for file, due in latest.items():
        try:
            if not any(pd.Timestamp(run["run_started_at"]) >= due for run in runs_of(file)):
                start(file, {})
        except RuntimeError as error:
            problems.append(f"{file}: {error}")
    return problems


REPORTER = "company-news.yml"
FAILED_ENOUGH = 3  # runs in a row in the past hour. After that something is broken, and starting it again wouldn't help


def reporter_is_missing(now, runs_of):
    """Whether nobody looks for news. fetch_feed.py should at any hour of any day."""
    runs = runs_of(REPORTER)
    if any(run["status"] in WAITING for run in runs):
        return False
    failed = [run for run in runs if run["conclusion"] == "failure" and now - pd.Timestamp(run["updated_at"]) < pd.Timedelta(hours=1)]
    return len(failed) < FAILED_ENOUGH


def start_reporter(now, runs_of, start):
    try:
        if reporter_is_missing(now, runs_of):
            start(REPORTER, {})
    except RuntimeError as error:
        return [f"{REPORTER}: {error}"]
    return []


def _home(file):
    """(the repository of a workflow, what gh needs to know to reach it)"""
    if DATA_REPOSITORY and file in {*DAILY, OPTIONS, QUARTERLY, *(name for name, *_ in RECORDS)}:
        return DATA_REPOSITORY, {**os.environ, "GH_TOKEN": os.environ.get("CLOCK_KEY", "")}
    return REPOSITORY, None


def _github(*words, env=None):
    done = subprocess.run(["gh", "api", *words], capture_output=True, text=True, timeout=60, env=env)
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[:200])
    return done.stdout


def _runs_of(file):
    repository, env = _home(file)
    return json.loads(_github(f"repos/{repository}/actions/workflows/{file}/runs?per_page=30", env=env))["workflow_runs"]


def _start(file, inputs):
    repository, env = _home(file)
    _github("-X", "POST", f"repos/{repository}/actions/workflows/{file}/dispatches", "-f", "ref=main", *(word for name, value in inputs.items() for word in ("-f", f"inputs[{name}]={value}")), env=env)
    print(f"Started {file} {inputs or ''}", flush=True)


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--leaving", type=int, help="the run that asks, which is about to end")
    leaving = ask.parse_args().leaving
    now = pd.Timestamp.now(tz="UTC")
    problems = start_missing(now, _runs_of, _start, leaving) + (start_daily(now, _runs_of, _start) + start_options(now, _runs_of, _start) + start_quarterly(now, _runs_of, _start) + start_records(now, _runs_of, _start) + start_reporter(now, _runs_of, _start) if leaving is None else [])
    print("\n".join(problems) or "Everything that has to run does.")
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
