"""The site's figures as one complete set in the private storage, so that the code that shows them needs no copy of them.

    python site_data.py send           packs data/ and makes it the newest set. For the side that makes the figures
    python site_data.py newest         prints the name of the newest set. A publish asks once, so that all its parts get the same one
    python site_data.py bring [NAME]   puts that set, or the newest, into data/

A set is sent under a name of its own before newest.json names it, so a reader gets the old set or the new one, never half of each.
What arrives is compared with the SHA-256 in its name before anything in data/ is touched. Files that no set had, such as prices, stay
where they are. Needs what market_files.py needs.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import market_files as files

FOLDER, NEWEST = "site-data/", "site-data/newest.json"
NAME = re.compile(r"site-data/\d{8}T\d{6}Z-[0-9a-f]{64}\.tar\.gz")
KEPT = 20  # sets, the newest among them. One is about 60 MB. live.py still reads the one that the site was made with
DATA = Path("data")
LIST = DATA / ".set.json"  # what the last set brought, so that the next one can take away what it doesn't have


def _digest(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def send():
    paths = subprocess.run(["git", "ls-files", "-z", "--", str(DATA)], capture_output=True, text=True, check=True).stdout.split("\0")[:-1]
    if not paths:  # an empty set would empty the site
        sys.exit("No figures to send")
    with tempfile.TemporaryDirectory() as folder:
        pack, note = Path(folder) / "set.tar.gz", Path(folder) / "newest.json"
        with tarfile.open(pack, "w:gz", compresslevel=6) as tar:
            for path in paths:
                tar.add(path)
        name = f"{FOLDER}{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{_digest(pack)}.tar.gz"
        files._send(pack, name)
        note.write_text(json.dumps({"set": name, "files": len(paths)}))
        files._send(note, NEWEST)
    for old in sorted(one for one in files.names(FOLDER) if NAME.fullmatch(one))[:-KEPT]:
        files._ask("DELETE", old, timeout=60).close()
    print(f"{name} with {len(paths)} files")


def newest():
    with files._ask("GET", NEWEST, timeout=60) as answer:
        return json.load(answer)["set"]


def bring(name=None):
    name = name or newest()
    if not NAME.fullmatch(name):
        sys.exit(f"{name} isn't the name of a set")
    with tempfile.TemporaryDirectory(dir=".") as folder:  # on the same disk, so that a file changes in one step
        pack, fresh = Path(folder) / "set.tar.gz", Path(folder) / "fresh"
        for left in range(files.TRIES)[::-1]:
            try:
                with files._ask("GET", name, timeout=120) as answer, open(pack, "wb") as file:
                    shutil.copyfileobj(answer, file, 1 << 20)
                if _digest(pack) == name[-71:-7]:
                    break
                problem = "it arrived damaged"
            except OSError as error:
                problem = repr(error)
            if not left:
                sys.exit(f"The private storage didn't give {name}: {problem}")
            time.sleep(2)
        with tarfile.open(pack) as tar:
            tar.extractall(fresh, filter="data")
        new = sorted(str(path.relative_to(fresh)) for path in fresh.rglob("*") if path.is_file())
        old = json.loads(LIST.read_text()) if LIST.exists() else []
        for path in new:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            os.replace(fresh / path, path)
        for path in set(old) - set(new):
            Path(path).unlink(missing_ok=True)
        LIST.write_text(json.dumps(new))
    print(f"{name} is in place")


if __name__ == "__main__":
    does = {"send": send, "newest": lambda: print(newest()), "bring": bring}
    if len(sys.argv) < 2 or sys.argv[1] not in does:
        sys.exit(__doc__)
    does[sys.argv[1]](*sys.argv[2:])
