"""The files that the scheduled jobs replace every day or every minute: prices, headlines and what the fast site draws from them.

    python market_files.py put data/market_today.json.gz more.parquet       puts them where the others read them
    python market_files.py put part.tar.zst --as builds/7/part.tar.zst       under another name, which only the private storage has
    python market_files.py get builds/7/ folder                              everything whose name starts with that
    python market_files.py remove builds/7/
    python market_files.py check                                             makes the bucket if it isn't there, and tries it

They are attached to the "market-data" release of this repository, where anybody can download them. With PRIVATE_FILES set to the
name of a bucket at Cloudflare R2 they also go there, and the jobs read them from there first. With PUBLIC_FILES set to "off" they
don't go to the release any more, which has to wait until nothing reads them there: the Streamlit app does. With PRICES_FROM set to
"twelve", the two files with live US prices stay private at once, and the Streamlit app shows the closing prices of every evening.

The bucket needs no key of its own: Cloudflare makes one from the token that publishes the site. The token's number is the name of the
key, and the SHA-256 of the token is its secret (https://developers.cloudflare.com/r2/api/tokens/).
"""

import argparse
import functools
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit
from xml.etree import ElementTree

RELEASE = "https://github.com/AyaanSM/Automated-Investment-Screener/releases/download/market-data/"
TIMEOUT = 6  # seconds to read a file. A page of the app waits for it
SLOW = 600  # seconds to send one, as some have over 200 MB
TRIES = 3
LIVE_PRICES = ("market_today.json.gz", "live_us.bin")  # of the USA
QUICK = 5  # seconds for a file that comes every few seconds


def bucket():
    return os.environ.get("PRIVATE_FILES", "")


def is_public(name=""):
    """Whether a file goes where anybody can download it. The two with live prices don't while those come from Twelve Data, whose terms forbid it."""
    if bucket() and name in LIVE_PRICES and os.environ.get("PRICES_FROM") == "twelve":
        return False
    return not bucket() or os.environ.get("PUBLIC_FILES") != "off"


# ---------------------------------------------------------------- the storage at Cloudflare

@functools.cache
def _keys():
    account, token = os.environ["CLOUDFLARE_ACCOUNT_ID"], os.environ["CLOUDFLARE_API_TOKEN"]
    for owner in (f"accounts/{account}", "user"):  # a token belongs to the account or to a person
        ask = urllib.request.Request(f"https://api.cloudflare.com/client/v4/{owner}/tokens/verify", headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(ask, timeout=30) as answer:
                return account, json.load(answer)["result"]["id"], hashlib.sha256(token.encode()).hexdigest()
        except urllib.error.HTTPError:
            continue
    raise RuntimeError("Cloudflare doesn't know the token in CLOUDFLARE_API_TOKEN")


def sign(method, address, key, secret, now, region="auto"):
    """The headers that prove who asks, as Amazon's S3 defined them (Signature Version 4). The content itself isn't signed, as HTTPS protects it."""
    parts, stamp = urlsplit(address), time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(now))
    headers = {"host": parts.netloc, "x-amz-content-sha256": "UNSIGNED-PAYLOAD", "x-amz-date": stamp}
    names, scope = ";".join(sorted(headers)), f"{stamp[:8]}/{region}/s3/aws4_request"
    asked = "\n".join([method, parts.path, "&".join(sorted(parts.query.split("&"))), *(f"{name}:{headers[name]}" for name in sorted(headers)), "", names, "UNSIGNED-PAYLOAD"])
    text = "\n".join(["AWS4-HMAC-SHA256", stamp, scope, hashlib.sha256(asked.encode()).hexdigest()])
    made = f"AWS4{secret}".encode()
    for part in (*scope.split("/"), text):
        made = hmac.new(made, part.encode(), hashlib.sha256).digest()
    headers["Authorization"] = f"AWS4-HMAC-SHA256 Credential={key}/{scope}, SignedHeaders={names}, Signature={made.hex()}"
    del headers["host"]  # urllib sends it by itself
    return headers


def _ask(method, name="", body=None, size=None, timeout=TIMEOUT, **query):
    """The open answer to a request about one file, or about the whole bucket without a name."""
    account, key, secret = _keys()
    address = f"https://{account}.r2.cloudflarestorage.com/{bucket()}" + (f"/{quote(name)}" if name else "") + (f"?{urlencode(query, quote_via=quote)}" if query else "")
    headers = sign(method, address, key, secret, time.time())
    if size is not None:
        headers["Content-Length"] = str(size)
    return urllib.request.urlopen(urllib.request.Request(address, data=body, method=method, headers=headers), timeout=timeout)


def _send(path, name):
    for left in range(TRIES)[::-1]:
        try:
            with open(path, "rb") as file:
                _ask("PUT", name, file, os.path.getsize(path), SLOW).close()
            return
        except OSError as error:  # HTTPError and timeouts are OSErrors
            refused = isinstance(error, urllib.error.HTTPError) and error.code < 500 and error.code != 429
            if refused or not left:
                raise RuntimeError(f"The private storage didn't take {name}: {error!r}") from error
            time.sleep(2)


def names(start):
    found, more = [], {}
    while more is not None:
        with _ask("GET", timeout=60, **{"list-type": "2", "prefix": start, **more}) as answer:
            page = ElementTree.fromstring(answer.read())
        space = re.match(r"\{.*\}|", page.tag)[0]
        found += [one.text for one in page.iter(f"{space}Key")]
        after = page.findtext(f"{space}NextContinuationToken")
        more = {"continuation-token": after} if after else None
    return found


def check():
    """Makes the bucket if it isn't there. It is private, as every new one is. Then writes a file, reads it and removes it."""
    try:
        _ask("PUT", timeout=60).close()
        print(f"Made {bucket()}")
    except urllib.error.HTTPError as error:
        if error.code != 409:  # it is ours already
            raise
    _ask("PUT", "check/file.txt", b"works", 5, 60).close()
    with _ask("GET", "check/file.txt", timeout=60) as answer:
        if answer.read() != b"works":
            raise RuntimeError("The private storage gave something else than it got")
    _ask("DELETE", "check/file.txt", timeout=60).close()
    print(f"{bucket()} works")


# ---------------------------------------------------------------- what the others use

def open_file(address, timeout=TIMEOUT):
    """An open file, given its address in the release. Raises an OSError if it can't be had."""
    if bucket() and address.startswith(RELEASE):
        try:
            return _ask("GET", address.removeprefix(RELEASE), timeout=timeout)
        except (OSError, KeyError, RuntimeError):
            if not is_public(address.removeprefix(RELEASE)):
                raise OSError(f"The private storage didn't give {address.removeprefix(RELEASE)}") from None
    return urllib.request.urlopen(address, timeout=timeout)


def put(*paths, timeout=120):
    """Replaces files. Raises a RuntimeError if they couldn't be."""
    if bucket():
        for path in paths:
            _send(path, Path(path).name)
    if paths := [path for path in paths if is_public(Path(path).name)]:
        done = subprocess.run(["gh", "release", "upload", "market-data", *map(str, paths), "--clobber"], capture_output=True, text=True, timeout=timeout)
        if done.returncode:
            raise RuntimeError(f"GitHub didn't take {', '.join(Path(path).name for path in paths)}: {done.stderr.strip()[:300]}")


def bring(path):
    """Brings the newest copy of a file that only the private storage has. Nothing happens without that storage, or before the file was first made."""
    if not bucket():
        return
    for left in range(TRIES)[::-1]:
        try:
            with _ask("GET", Path(path).name, timeout=60) as answer:
                content = answer.read()
            Path(path).write_bytes(content)
            return
        except OSError as error:
            if isinstance(error, urllib.error.HTTPError) and error.code == 404:
                return
            if not left:
                raise RuntimeError(f"The private storage didn't give {Path(path).name}: {error!r}") from error
            time.sleep(2)


def put_quick(name, content):
    """Replaces a small file that changes every few seconds. One try, as the next one comes at once. Only the private storage takes it."""
    _ask("PUT", name, content, len(content), QUICK).close()


def main():
    ask = argparse.ArgumentParser()
    does = ask.add_subparsers(dest="does", required=True)
    for name in ("put", "get", "remove", "check"):
        does.add_parser(name)
    does.choices["put"].add_argument("files", nargs="*")  # none is fine, as when a job had nothing new
    does.choices["put"].add_argument("--as", dest="name", help="its name in the private storage, for one file")
    does.choices["get"].add_argument("start")
    does.choices["get"].add_argument("folder", type=Path)
    does.choices["remove"].add_argument("start")
    asked = ask.parse_args()
    if asked.does == "check":
        return check()
    if asked.does == "put":
        if asked.name:
            _send(asked.files[0], asked.name)
        elif asked.files:
            put(*asked.files, timeout=SLOW)
        return
    if asked.does == "remove" and "/" not in asked.start:
        sys.exit("Only a folder can be removed")
    if asked.does == "get" and not asked.start.endswith("/") and not bucket():  # one file, from the release
        found = [asked.start]
    else:
        found = names(asked.start)
    if not found:
        sys.exit(f"Nothing there starts with {asked.start}")
    for name in found:
        if asked.does == "remove":
            _ask("DELETE", name, timeout=60).close()
            continue
        asked.folder.mkdir(parents=True, exist_ok=True)
        with open_file(RELEASE + name, 120) as answer, open(asked.folder / Path(name).name, "wb") as file:
            while part := answer.read(1 << 20):
                file.write(part)


if __name__ == "__main__":
    main()
