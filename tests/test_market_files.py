"""Where the jobs put their files: the public release, the private storage at Cloudflare, or both."""

import io
import urllib.error

import pytest

import market_files as files


@pytest.fixture
def net(monkeypatch):
    """Stands in for GitHub and Cloudflare. seen gets every request."""
    seen, kept = [], {}

    def urlopen(ask, timeout=None):
        address = ask if isinstance(ask, str) else ask.full_url
        method = "GET" if isinstance(ask, str) else ask.get_method()
        seen.append((method, address))
        if "r2.cloudflarestorage.com" not in address:
            return io.BytesIO(b"public")
        if method == "PUT":
            kept[address] = ask.data.read()
            return io.BytesIO()
        if address not in kept:
            raise urllib.error.HTTPError(address, 404, "Not Found", {}, None)
        return io.BytesIO(kept[address])
    monkeypatch.setattr(files.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(files, "_keys", lambda: ("account", "key", "secret"))
    monkeypatch.setattr(files.subprocess, "run", lambda command, **_: seen.append(("gh", command[4:-1])) or type("Done", (), {"returncode": 0}))
    monkeypatch.delenv("PRIVATE_FILES", raising=False)
    monkeypatch.delenv("PUBLIC_FILES", raising=False)
    return seen


@pytest.mark.parametrize("address, signature", [  # made with botocore, Amazon's own library
    ("https://a.r2.cloudflarestorage.com/b/builds/7/x%20y.gz", "8ba674f14fb17d3cd5799f0e7eaca1736612c5b9411047802509aaa0d26c3bcf"),
    ("https://a.r2.cloudflarestorage.com/b?list-type=2&prefix=builds%2F7%2F", "65d20c6732d28ea8a9f897802d6f5543393dedeecc091b6e0373314e1ef5533f"),
])
def test_the_signature_is_what_amazons_library_makes(address, signature):
    made = files.sign("GET", address, "ID", "secret", 1767225600)
    assert made["x-amz-date"] == "20260101T000000Z" and "host" not in made
    assert made["Authorization"] == f"AWS4-HMAC-SHA256 Credential=ID/20260101/auto/s3/aws4_request, SignedHeaders=host;x-amz-content-sha256;x-amz-date, Signature={signature}"


def test_without_a_bucket_everything_stays_at_github(net, tmp_path):
    (tmp_path / "a.gz").write_bytes(b"new")
    files.put(tmp_path / "a.gz")
    assert files.open_file(files.RELEASE + "a.gz").read() == b"public"
    assert net == [("gh", [str(tmp_path / "a.gz")]), ("GET", files.RELEASE + "a.gz")]


def test_a_private_file_comes_first_and_the_public_one_stays_for_the_app(net, tmp_path, monkeypatch):
    monkeypatch.setenv("PRIVATE_FILES", "prices")
    assert files.open_file(files.RELEASE + "a.gz").read() == b"public"  # none in the bucket yet
    (tmp_path / "a.gz").write_bytes(b"new")
    files.put(tmp_path / "a.gz")
    assert ("gh", [str(tmp_path / "a.gz")]) in net
    assert files.open_file(files.RELEASE + "a.gz").read() == b"new"
    assert files.open_file("https://example.com/a.gz").read() == b"public"  # not one of ours


def test_nothing_goes_to_the_public_release_once_that_is_off(net, tmp_path, monkeypatch):
    monkeypatch.setenv("PRIVATE_FILES", "prices")
    monkeypatch.setenv("PUBLIC_FILES", "off")
    (tmp_path / "a.gz").write_bytes(b"new")
    files.put(tmp_path / "a.gz")
    with pytest.raises(OSError):
        files.open_file(files.RELEASE + "gone.gz")
    assert not [one for one in net if one[0] == "gh" or "github.com" in one[1]]


def test_the_public_release_cannot_be_turned_off_without_a_bucket(monkeypatch):
    monkeypatch.delenv("PRIVATE_FILES", raising=False)
    monkeypatch.setenv("PUBLIC_FILES", "off")
    assert files.is_public()
