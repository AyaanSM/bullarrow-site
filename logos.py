"""The small pictures beside names: a company's logo, and an investor's photo.

Every company has a picture. fetch_logos.py collects the real ones, and a company without one gets its first letter, so a page can
name the picture of any ticker without knowing which kind it is. KNOWN holds logos that were picked and looked at by hand, for
well-known companies whose website gives none or another sign than the one people know, such as Coca-Cola's. Investors have a photo only
where one may be used, and else their initials. PHOTOS holds the photos, and CREDITS who took each and under which license.

Only bullarrow.com shows them: fast_site/ saves the files with save_all() and puts them in front of the names, see writing.with_logos().
"""

import csv
import functools
import html
import io
import re
import time
import zipfile
from pathlib import Path

import investor_list
import market_files

FILE = "logos.zip"  # among the files of market_files.py
SIZE = 88  # pixels. The largest place shows 44, and good screens have two for each
KNOWN = Path(__file__).resolve().parent / "known_logos"  # from Simple Icons and Logos by Gil Barbara, both CC0, or Wikimedia Commons
PHOTOS = Path(__file__).resolve().parent / "investor_photos"
CREDITS = PHOTOS / "credits.csv"  # key, author, license, license_url, source
SHOWN = False  # fast_site turns it on, as only bullarrow.com has these pictures
INVESTORS = {**investor_list.INVESTORS, **investor_list.INDIAN_INVESTORS}
COLORS = ("#1f6f54", "#2f5d8c", "#7a4a86", "#9a5a1e", "#a13f4b", "#3f6b2f", "#4b5563", "#0f6b78")  # behind letters, each dark enough for white ones


def file_name(ticker):
    """^GSPC as _GSPC, as in fast_site/writing.py and site.js."""
    return re.sub(r"[^A-Za-z0-9.-]", "_", ticker)


def color_of(name):
    return COLORS[sum(map(ord, name)) % len(COLORS)]


def lettered(name, letters):
    """A colored tile with a few letters, as WebP."""
    from PIL import Image, ImageDraw, ImageFont
    tile = Image.new("RGB", (SIZE, SIZE), color_of(name))
    ImageDraw.Draw(tile).text((SIZE / 2, SIZE / 2), letters, "#ffffff", ImageFont.load_default(SIZE * (0.55 if len(letters) == 1 else 0.42)), anchor="mm")
    out = io.BytesIO()
    tile.save(out, "WEBP", quality=85)
    return out.getvalue()


def first_letter(name):
    return next((sign for sign in name.upper() if sign.isalnum()), "?")


def initials(name):
    words = [word for word in re.split(r"[^\w]+", name) if word and word[0].isupper()]
    return "".join(word[0] for word in (words[:1] + words[-1:] if len(words) > 1 else words[:1])) or first_letter(name)


def collected():
    """{ticker: picture} of every company whose logo was found."""
    for wait in (2, 10, None):
        try:
            with market_files.open_file(market_files.RELEASE + FILE, 60) as answer:
                file = zipfile.ZipFile(io.BytesIO(answer.read()))
            return {name.removesuffix(".webp"): file.read(name) for name in file.namelist() if name.endswith(".webp")}
        except (OSError, zipfile.BadZipFile) as error:
            if wait is None:
                print(f"::warning::Every company shows a letter, as the logos couldn't be read: {error}")
                return {}
            time.sleep(wait)


def save_all(companies, save):
    """Saves the picture of each company, {ticker: name}, and of each investor. save takes a file's name and its content."""
    found = collected() | {path.stem: path.read_bytes() for path in KNOWN.glob("*.webp")}
    for ticker, name in companies.items():
        save(f"logos/{file_name(ticker)}.webp", found.get(ticker) or lettered(str(name), first_letter(str(name))))
    for key, item in INVESTORS.items():
        save(f"logos/investors/{key}.webp", (PHOTOS / f"{key}.webp").read_bytes() if key in credits() else lettered(item.name, initials(item.name)))
    print(f"Logos of {len(found.keys() & companies.keys())} of {len(companies)} companies, and {len(credits())} photos of investors")


def picture(ticker, root=""):
    """The logo as HTML. Its size is up to the styles, so that nothing moves when it arrives. It says nothing to a screen reader, as the name stands beside it."""
    return f'<img class="logo" src="{root}/logos/{html.escape(file_name(ticker), quote=True)}.webp" alt="" loading="lazy">'


@functools.cache
def credits():
    """{investor: who took the photo and under which license} of every investor with a photo."""
    if not CREDITS.exists():
        return {}
    with open(CREDITS, encoding="utf-8", newline="") as file:
        return {row["key"]: row for row in csv.DictReader(file) if (PHOTOS / f"{row['key']}.webp").exists()}


def face(key, root=""):
    """An investor's photo or initials as HTML."""
    return f'<img class="face" src="{root}/logos/investors/{key}.webp" alt="" loading="lazy">'


def credit(key):
    """Who took an investor's photo, as Markdown for below their name, or nothing where no photo is shown."""
    if not SHOWN or key not in credits():
        return ""
    about = credits()[key]
    license_ = f"[{about['license']}]({about['license_url']})" if about["license_url"] else about["license"]
    return f" [Photo]({about['source'].replace('(', '%28').replace(')', '%29')}): {about['author']}, {license_}, cropped."
