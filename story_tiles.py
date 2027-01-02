"""The stories that our rules find, as tiles on the Stories page: a logo, the change, the prices as candles, and a few words. The story's own page says the rest."""

import re

import streamlit as st

import countries
import home_stories
import landing_view
import story_record
import today_view
import tool_data

BIG = "Big Moves"
PILLS = ("Market", BIG, "Investors", "Warnings", "Options", "Company News")  # the last one only shows while there is such a story
ORDER = ("Investors", "Warnings", "Options", "Company News", BIG, "Market")  # within a day, below what the market did: what others don't have comes first
SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "of", "on", "or", "than", "the", "to", "with"}
SHORT_WARNINGS = {  # by the names of the two bars
    ("Sales", "Money Owed"): "Customers Owe More", ("Sales", "Unsold Goods"): "Goods Pile Up", ("A Year Ago", "Now"): "More Shares", ("Profit", "Cash Used"): "Spends More Than It Earns",
    ("Profit", "Cash from It"): "Profit Without the Cash", ("All Profit", "From Outside"): "Profit from Outside",
}
ENDS = 3  # of the strongest and of the weakest sectors
escaped = landing_view.escaped


def pill_of(one):
    topic = landing_view.topic_of(one)
    return {"Sectors": "Market", "Moves": BIG, "New Highs": BIG, "In Depth": "Market"}.get(topic, topic)


def in_capitals(text):
    """With the main words capitalized, as in every title."""
    words = text.split(" ")
    return " ".join(word if at and word.lower() in SMALL_WORDS or not word[:1].islower() or not word.islower() and "’" not in word else word[:1].upper() + word[1:] for at, word in enumerate(words))


def rare(story):
    """What makes a move rare, from the words of day_stories.rarity() and home_stories.big_move(), or nothing for a common one."""
    way = "Fall" if re.search(r" (?:fell|is down) ", story.title) else "Rise"
    if story.text.startswith("No other day of the past year"):
        return f"Its Biggest {way} in a Year"
    if since := re.match(r"Its largest one-day \w+ since ([^.]+)\.", story.text):
        return f"Its Biggest {way} Since {since[1]}"
    return "The Day’s Biggest Move" if story.text.startswith("No other large company moved more") else ""


def news_of(one, country):
    return landing_view.behind(one, today_view.now()) if country is countries.US and one["story"]["kind"] in landing_view.OF_PRICES else None


def says_something(one, country):
    """Whether a story is worth a tile. That a price moved can be read anywhere, so a move needs a report of its day or has to be rare. The others stay on the page of their month."""
    story = story_record.story_of(one)
    return not (story.kind == "move" and story.label in ("Big Move", "Biggest Move")) or bool(rare(story) or news_of(one, country))


# ---------------------------------------------------------------- pieces

def _tag(text, color="flat"):
    return f'<b class="tag {color}">{escaped(text)}</b>'


def _top(story, tag):
    """The logo, with the investor's photo before it, and the label that says it in a word."""
    face = landing_view.pictured(story) if story.kind == "investor" else ""
    logo = f'<span data-logo="{escaped(story.ticker)}"></span>' if story.ticker else ""
    return f'<span class="top"><span class="who">{f"<span{face}></span>" if face else ""}{logo}</span>{tag}</span>'


def _chart(story):
    drawing = story.drawing
    return f'<span class="chart">{landing_view.candle_picture(drawing["values"], drawing.get("mark", 0), 26)}</span>' if drawing["type"] == "line" else ""


def _bars(rows, colors=("plain", "main")):
    most = max(abs(size) for _, size, _ in rows) or 1
    return f'<span class="bars">{"".join(f'<span><em>{escaped(name)}</em><b>{escaped(text)}</b><i class="{color}" style="width: {max(abs(size) / most, .02):.0%}"></i></span>' for (name, size, text), color in zip(rows, colors))}</span>'


def _pair(drawing, colors=("plain", "main")):
    return _bars(list(zip(drawing["names"], drawing["sizes"], drawing["texts"]))[:2], colors)


def _signed(value):
    return f"{landing_view.signed(value)}%"


def _short_day(drawing):
    """Sep 30, from "$282.63 on September 30"."""
    day = re.search(r" on ([A-Z][a-z]{2})[a-z]* (\d+)$", drawing.get("marked", ""))
    return f"{day[1]} {day[2]}" if day else ""


def _way(value):
    return "up" if value >= .05 else "down" if value <= -.05 else "flat"


@st.cache_resource(show_spinner=False)
def _tickers(modified, code):
    """{name as in a story: ticker} of the largest companies."""
    largest = tool_data.load("stocks", countries.COUNTRIES[code]).nlargest(60, "marketCap")
    return {home_stories.short_name(company): ticker for ticker, company in zip(largest["ticker"][::-1], largest["company"][::-1])}


# ---------------------------------------------------------------- one tile for each kind: (its class, what it shows)

def _move(one, story, country):
    name = re.split(r" (?:is|was|fell|jumped|rose|ended|hasn’t|hadn’t) ", story.title)[0]
    size = re.search(r" (fell|is down|jumped|rose|is up) ([\d.]+%)", story.title)
    down = bool(size) and size[1] in ("fell", "is down")
    tag = _tag(f"{'−' if down else '+'}{size[2]}", "down" if down else "up") if size else _tag("1-Year Low", "down word") if story.label == "At a Yearly Low" else ""
    if news := news_of(one, country):
        said = f'<span class="said">{escaped(news["title"])}<small>{escaped(news["publisher"])}, {countries.stamp(news["time"], country)}</small></span>'
    else:
        said = f'<span class="said">{rare(story)}</span>' if rare(story) else ""
    return "wide" if news else "", f"{_top(story, tag)}<h3>{escaped(name)}</h3>{said}{_chart(story)}"


def _high(one, story, country):
    name = re.split(r" (?:has|had)(?:n’t)? ", story.title)[0]
    return "", f'{_top(story, _tag("Record High" if "never" in story.title else "1-Year High", "up word"))}<h3>{escaped(name)}</h3>{_chart(story)}'


def _investor(one, story, country):
    did, _, after = story.title.removesuffix(".").rpartition(". The stock ")
    did = re.sub(r"^.*?(\S+’s? firm )", r"\1", did or story.title.removesuffix("."))  # Mandel’s firm, as the photo shows who that is
    since = re.search(r"(risen|dropped) (\d+%)", after)
    tag = _tag(f"{'+' if since[1] == 'risen' else '−'}{since[2]}", "up" if since[1] == "risen" else "down") if since else _tag("Flat", "flat word")
    said = f'<span class="said">The stock since {day}</span>' if (day := _short_day(story.drawing)) else ""
    return "", f"{_top(story, tag)}<h3>{escaped(in_capitals(did))}</h3>{said}{_chart(story)}"


def _warning(one, story, country):
    said = SHORT_WARNINGS.get(tuple(story.drawing.get("names", ())))
    title = f"{landing_view.companies_of(story, [story.ticker])[0][1]}: {said}" if said else in_capitals(story.title.removesuffix("."))
    return "", f'{_top(story, _tag("Warning", "warn word"))}<h3>{escaped(title)}</h3>{_pair(story.drawing) if story.drawing["type"] == "pair" else _chart(story)}'


def _option(one, story, country):
    title, drawing = in_capitals(story.title.removesuffix(".").replace(" changed hands on ", " on ")), story.drawing
    bars = ""
    if drawing["type"] == "ruler":
        small, large = (drawing["part"], 1) if drawing["up"] else (1, drawing["part"])
        bars = _bars([("Price Then", small, drawing["now"]), (drawing["ends"][:1].upper() + drawing["ends"][1:], large, drawing["aim"])])
    return "", f'{_top(story, _tag("Option Bet", "flat word"))}<h3>{escaped(title)}</h3>{bars}'


def _market(one, story, country):
    drawing, title = story.drawing, in_capitals(re.sub(r"(?:, and most .*| on [A-Z][a-z]+day| today)$", "", re.sub(r"(?: on [A-Z][a-z]+day| today)(?=, and )", "", story.title.removesuffix("."))))
    if drawing["type"] == "points":
        rows = drawing["rows"]
        if story.label == "Sectors":
            most, rose = max(abs(value) for _, value in rows) or 1, sum(value > 0 for _, value in rows)
            shown = rows if len(rows) <= 2 * ENDS else [*rows[:ENDS], *rows[-ENDS:]]
            bars = [f'<span><em>{escaped(name)}</em><i><u class="{_way(value)}" style="width: {max(abs(value) / most, .02):.0%}"></u></i><b>{_signed(value)}</b></span>' for name, value in shown]
            if len(shown) < len(rows):
                bars.insert(ENDS, f"<small>{len(rows) - len(shown)} more in between</small>")
            return "wide", f'<h3>{f"{rose} of {len(rows)} Sectors Rose" if rose else f"All {len(rows)} Sectors Fell" if all(value < 0 for _, value in rows) else f"None of {len(rows)} Sectors Rose"}</h3><span class="sectors">{"".join(bars)}</span>'
        tickers = _tickers(tool_data.modified("stocks"), country.code)
        logos = "".join(f'<span><span data-logo="{escaped(tickers.get(name, ""))}"></span><em>{escaped(name)}</em><b class="{_way(value)}">{_signed(value)}</b></span>' for name, value in rows)
        return "wide", f'<h3>{escaped(re.sub(r"Largest \w+ Companies", "Largest Companies", title))}</h3><span class="eight">{logos}</span>'
    if drawing["type"] == "pair":
        names = tuple(drawing["names"])
        if story.label == "Far from the Top":
            title = re.sub(r"^(\d+) of the (\d+) .*", r"\1 of \2 Large Companies Are Down 30% or More", title)
        elif names[-1] == "Typical Company":
            title = "How Far Below Their High of the Year"
        elif story.label == "Strong and Weak":
            title = f"{names[0]}: Most Rose in a Month. {names[1]}: Few Did"
        return "wide", f'<h3>{escaped(title)}</h3>{_pair(drawing, ("up", "down") if names in (("Up", "Down"), ("Rose", "Fell"), ("Stocks Up", "Stocks Down")) else ("plain", "main"))}'
    return "wide", f"<h3>{escaped(title)}</h3>{_chart(story)}"


def _any(one, story, country):
    return "wide", f"{_top(story, '')}<h3>{escaped(in_capitals(story.title.removesuffix('.')))}</h3>{_chart(story)}"


def parts_of(one, country):
    """(its class, what it shows) of the tile of a story."""
    story = story_record.story_of(one)
    if one["by"] == "news" or story.kind == "written":
        draw = _any
    elif story.kind == "market" or story.label == "The Whole Market":
        draw = _market
    else:
        draw = {"move": _move, "high": _high, "investor": _investor, "warning": _warning, "option": _option}[story.kind]
    return draw(one, story, country)


# ---------------------------------------------------------------- the tiles of a day

ROW = 6  # tiles in a row on a computer, where a wide one counts twice. A phone has two


def in_rows(sizes, most=ROW):
    """How many tiles each row takes, so that all rows are about as full and none ends with a gap. sizes has 1 or 2 for each."""
    rows, left = [], sum(sizes)
    while sizes:
        aim, taken, count = left / -(-left // most), 0, 0
        while count < len(sizes) and taken + sizes[count] <= most and (taken + sizes[count] / 2 <= aim or not count):
            taken += sizes[count]
            count += 1
        rows.append(count)
        left, sizes = left - taken, sizes[count:]
    return rows


def tiles_html(its, country, link_of, slug):
    """Tiles of a day, in the order of their subjects. On a phone the last one is wide where it would stand alone."""
    its = sorted(its, key=lambda one: (one["by"] != "daily", not one["id"].endswith("day-largest"), ORDER.index(pill_of(one))))
    drawn = [(one, *parts_of(one, country)) for one in its]
    singles = [one["id"] for one, size, _ in drawn if not size]
    html = []
    for one, size, inside in drawn:
        date, _, time = landing_view.told_at(one, today_view.latest(), country).rpartition(", ")
        alone = " alone" if len(singles) % 2 and one["id"] == singles[-1] else ""
        html.append(f'<a class="tile told of-{slug(pill_of(one))}{" wide" if size else ""}{alone}" href="{escaped(link_of(one, country))}" target="_self">{inside}<time><span>{date}, </span>{time}</time></a>')
    out, at = "", 0
    for count in in_rows([2 if size else 1 for _, size, _ in drawn]):
        out += f'<div class="line">{"".join(html[at:at + count])}</div>'
        at += count
    return f'<div class="tiles">{out}</div>' if out else ""
