"""Every story that Home has shown, kept for good. No Streamlit.

There is one file for each writer, all in the same format, so that nobody can overwrite the stories of another:
    stories_us.json.gz, stories_in.json.gz    what Home finds by its rules. Only fast_site/live.py writes them
    stories_written.json.gz                   what the news reporter writes

An entry is a dict:
    id           the same for the same story, within its country: both countries have a 2026-12-28-daily-market
    country      us or in
    added        when it was first shown, in seconds since 1970
    day          the trading day it belongs to, as 2026-12-28
    by           "close" for one that goes by the closing prices of its day, "day" for one found while the market was open, "daily" for what the market did that day,
                 "news" for one from the reporter
    place        its place among those of the same closing prices
    settled      whether its text is final. "Down 7% today" is not. It becomes "fell 5% on Monday" once the market has closed
    story        everything it showed: the fields of home_stories.Story, with the values of its chart
    sources      [{name, link}]
    first        how it was first shown, where that has changed since
    limits       what the story can't prove, and tickers, the companies it is about: see story_sheet.py
    chart        what a copy of the chart says when it stands alone: {title, about, from}. Only a chart that others may use has it, see publish_story.py
    cover        the large picture on the Stories page, where the writer chose one: see story_covers.py
    corrections  [{at, said}], shown under the story. With "words" only the wording changed, and it stands at the end of the whole story

A settled entry never changes. If one was wrong, a line in story_corrections.json corrects it, and says so under the story:
    {"country": "us", "id": "...", "at": "2026-12-29", "said": "The sales were $2.8B, not $2.5B.", "text": "the whole new text, or title, or both"}
It can change limits, tickers, sources and parts of the drawing as well.
"""

import gzip
import json
import tempfile
import time
import urllib.error
from pathlib import Path
from urllib.parse import quote

import background
import market_files
import market_stories
from home_stories import Story

WRITERS = ("us", "in", "written")
CORRECTIONS = Path(__file__).resolve().parent / "story_corrections.json"
NEEDED = {"id", "country", "added", "day", "by", "settled", "story"}
_most = {}  # writer -> how many stories this process has seen in the file. It can only grow


def file_name(writer):
    return f"stories_{writer}.json.gz"


def entry(story, country, added, day, by, key="", settled=True, place=0, sources=(), applies=None, chart=None, limits=None, tickers=None, cover=None):
    """limits and tickers are for the open story: see story_sheet.py. applies is what the story's question gives for each company, for a visitor who asks about their own, and chart is for Use This Chart: see publish_story.py."""
    day = f"{day:%Y-%m-%d}"
    return {
        "id": key or f"{day}-{story.kind}-{story.ticker or 'market'}", "country": country, "added": int(added), "day": day, "by": by, "place": place, "settled": bool(settled),
        "story": story._asdict(), "sources": [dict(one) for one in sources], "corrections": [],
        **({"applies": applies} if applies else {}), **({"chart": chart} if chart else {}), **({"limits": limits} if limits else {}), **({"tickers": tickers} if tickers else {}), **({"cover": cover} if cover else {}),
    }


# Kept stories hold the colors of their day. In 2026 the greens were the site's own color, and now green only says up or good, so bars that say
# neither are gray. What rose and what fell has the green and red that every page has now
NOW = {"#0b6b4f": "#444444", "#a5cdbb": "#c8c8c8"}
BRIGHTER = {"#0b6b4f": market_stories.UP_AND_DOWN[0], "#b93430": market_stories.UP_AND_DOWN[1]}


def link_of(one):
    """The story's own page, as a link on this site. It stays for good, so it only holds what never changes."""
    return f"stories?story={quote(one['id'], safe='')}"


def story_of(one):
    story = Story(**one["story"])
    colors = (story.drawing or {}).get("colors")
    if not colors:
        return story
    newer = NOW if story.kind == "written" and set(colors) <= NOW.keys() else BRIGHTER
    return story._replace(drawing={**story.drawing, "colors": [newer.get(color, color) for color in colors]})


def pack(entries):
    return gzip.compress(json.dumps({"stories": entries}, separators=(",", ":"), ensure_ascii=False, default=float).encode(), mtime=0)


def unpack(raw):
    entries = json.loads(gzip.decompress(raw))["stories"]
    if any(not NEEDED <= one.keys() for one in entries):
        raise ValueError("The saved stories are incomplete")
    return entries


def read(writer):
    """The saved stories of one writer. An empty list only if there is no file yet: anything else that goes wrong is an error, or save() would begin again from nothing."""
    try:
        with market_files.open_file(market_files.RELEASE + file_name(writer)) as answer:
            return unpack(answer.read())
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return []
        raise


def _which(one):
    return one.get("country", "us"), one["id"]


def corrected(entries, corrections=None):
    """The same entries with what story_corrections.json says about them. What was there before stays in "first"."""
    if corrections is None:
        corrections = json.loads(CORRECTIONS.read_text(encoding="utf-8"))
    out = {_which(one): one for one in entries}
    for wrong in corrections:
        one, note = out.get(_which(wrong)), {name: wrong[name] for name in ("at", "said", "words") if name in wrong}
        if one and note not in one.get("corrections", []):
            better = {name: wrong[name] for name in ("title", "text") if name in wrong}
            if "drawing" in wrong:
                better["drawing"] = one["story"]["drawing"] | wrong["drawing"]
            out[_which(wrong)] = one | {name: wrong[name] for name in ("limits", "tickers", "sources") if name in wrong} | {"first": one.get("first") or one["story"], "story": one["story"] | better, "corrections": [*one.get("corrections", []), note]}
    return list(out.values())


def joined(kept, found):
    """What was kept, with what is new. A settled story stays as it is, and so does the choice of stories for a day's closing prices."""
    out, chosen = {_which(one): one for one in kept}, {(one["country"], one["day"]) for one in kept if one["by"] == "close"}
    for one in found:
        before = out.get(_which(one))
        if before is None:
            if one["by"] != "close" or (one["country"], one["day"]) not in chosen:
                out[_which(one)] = one
        elif before["settled"]:
            out[_which(one)] = before | {name: one[name] for name in ("applies", "chart", "limits", "tickers", "cover") if one.get(name)}  # these can come later than the story, whose words stay
        else:
            changed = json.dumps(before["story"], default=float) != json.dumps(one["story"], default=float)
            ended = {"added": one["added"]} if one["story"]["kind"] in ("market", "written") and one["settled"] else {}  # what the market did that day has the time of the close
            out[_which(one)] = before | ended | {"story": one["story"], "settled": one["settled"], **({"first": before.get("first") or before["story"]} if changed else {})}
    return list(out.values())


def save(writer, found):
    """Adds to a writer's file. Returns how many stories are new. Raises an error, and changes nothing, if the file can't be read first."""
    kept = read(writer)
    if len(kept) < _most.get(writer, 0):
        raise RuntimeError(f"{file_name(writer)} has {len(kept)} stories and had {_most[writer]}")
    out = corrected(joined(kept, found))
    if pack(out) != pack(kept):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / file_name(writer)
            path.write_bytes(pack(out))
            market_files.put(path)
            if market_files.bucket():  # a copy for each day, in case the file is ever damaged
                market_files.put_quick(f"stories/{time.strftime('%Y-%m-%d', time.gmtime())}/{path.name}", path.read_bytes())
    _most[writer] = len(out)
    return len(out) - len(kept)


def _read_all():
    try:
        return corrected([one for writer in WRITERS for one in read(writer)])
    except (OSError, ValueError, EOFError, KeyError):  # HTTPError and timeouts are OSErrors
        return None


_kept = background.Kept(_read_all, every=120)


def current(country):
    """The kept stories of a country, or an empty list. Renewed in the background."""
    return [one for one in _kept.current() or [] if one["country"] == country]
