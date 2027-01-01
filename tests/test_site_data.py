"""The figures as one complete set in the private storage."""

import io
import subprocess
import urllib.error

import pytest

import site_data


@pytest.fixture
def store(monkeypatch, tmp_path):
    """A folder under git with figures, and a dict that stands in for the storage."""
    kept, sent = {}, []

    def ask(method, name="", *_, **__):
        if method == "DELETE":
            del kept[name]
            return io.BytesIO()
        if name not in kept:
            raise urllib.error.HTTPError(name, 404, "Not Found", {}, None)
        return io.BytesIO(kept[name])

    def send(path, name):
        with open(path, "rb") as file:
            kept[name] = file.read()
        sent.append(name)
    monkeypatch.setattr(site_data.files, "_ask", ask)
    monkeypatch.setattr(site_data.files, "_send", send)
    monkeypatch.setattr(site_data.files, "names", lambda start: [name for name in kept if name.startswith(start)])
    monkeypatch.setattr(site_data.time, "sleep", lambda _: None)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data/in").mkdir(parents=True)
    (tmp_path / "data/a.csv").write_text("1")
    (tmp_path / "data/in/b.csv").write_text("2")
    subprocess.run("git init -q && git add data", shell=True, check=True)
    (tmp_path / "data/prices.parquet").write_text("not under git")
    kept["sent"] = sent
    return kept


def test_a_set_comes_back_as_it_was_sent(store, tmp_path):
    site_data.send()
    assert store["sent"][-1] == site_data.NEWEST  # named only once it is there
    (tmp_path / "data/a.csv").write_text("old")
    site_data.bring()
    assert [(tmp_path / "data" / name).read_text() for name in ("a.csv", "in/b.csv", "prices.parquet")] == ["1", "2", "not under git"]


def test_a_file_that_the_next_set_lacks_goes(store, tmp_path, monkeypatch):
    site_data.send()
    site_data.bring()
    subprocess.run("git rm -q --cached data/a.csv", shell=True, check=True)
    monkeypatch.setattr(site_data.time, "strftime", lambda *_: "29990101T000000Z")
    site_data.send()
    site_data.bring()
    assert not (tmp_path / "data/a.csv").exists() and (tmp_path / "data/in/b.csv").exists() and (tmp_path / "data/prices.parquet").exists()


def test_a_damaged_set_changes_nothing(store, tmp_path):
    site_data.send()
    store[site_data.newest()] = b"half"
    (tmp_path / "data/a.csv").write_text("today")
    with pytest.raises(SystemExit, match="damaged"):
        site_data.bring()
    assert (tmp_path / "data/a.csv").read_text() == "today"


def test_a_publish_keeps_its_set_when_a_newer_one_comes(store, tmp_path, monkeypatch):
    site_data.send()
    first = site_data.newest()
    monkeypatch.setattr(site_data.time, "strftime", lambda *_: "29990101T000000Z")
    (tmp_path / "data/a.csv").write_text("newer")
    site_data.send()
    assert site_data.newest() != first
    site_data.bring(first)
    assert (tmp_path / "data/a.csv").read_text() == "1"


def test_only_the_newest_sets_stay(store, monkeypatch):
    for day in range(10, 14 + site_data.KEPT):
        monkeypatch.setattr(site_data.time, "strftime", lambda *_, day=day: f"202701{day}T000000Z")
        site_data.send()
    left = sorted(name for name in store if site_data.NAME.fullmatch(name))
    assert len(left) == site_data.KEPT and left[-1] == site_data.newest()


def test_nothing_is_sent_without_figures(store, tmp_path):
    subprocess.run("git rm -rq --cached data", shell=True, check=True)
    with pytest.raises(SystemExit, match="No figures"):
        site_data.send()
    assert not store["sent"]


def test_only_the_name_of_a_set_is_taken(store):
    with pytest.raises(SystemExit):
        site_data.bring("records/lists/newest.json")


def test_the_site_says_which_code_and_figures_made_it(monkeypatch):
    monkeypatch.syspath_prepend(str(site_data.Path(site_data.__file__).parent / "fast_site"))
    import build
    monkeypatch.delenv("SITE_DATA", raising=False)
    assert build.made_with("abc") == "abc" and build.made_with(None) is None
    monkeypatch.setenv("SITE_DATA", "site-data/x")
    assert build.made_with("abc") == "abc site-data/x"
