"""How titles and labels are written: with a capital on every main word, as in Sales Growth. No Streamlit.

Every title, tab, menu entry, table heading, label and button follows this. Full sentences don't. Labels are typed out
where they are used. title() is for the names in data files, in addresses and in a visitor's browser that were saved
before December 2026, when only the first word had a capital, so that they still match.
"""

import re

SMALL = frozenset("a an and as at but by for from in into nor of on or per the to vs vs. with".split())
VERBS = ("called", "sign")  # with these, "in" belongs to the verb, as in Sign In
OPENS = re.compile(r"[(\"“'‘]*")


def _capital(word):
    """The word with a capital, unless it has its own spelling, as iShares has, or starts with a number, as 5y does."""
    start = OPENS.match(word).end()
    if not word[start:start + 1].islower() or word[start + 1:start + 2].isupper():
        return word
    return word[:start] + word[start].upper() + word[start + 1:]


def title(text):
    """The text with a capital on every main word. A text that has them already stays as it is."""
    words = text.split(" ")
    for at, word in enumerate(words):
        first = at == 0 or words[at - 1].endswith((":", ".", "?")) or word.startswith("(")
        small = word.strip("(),:;?!“”\"") in SMALL and not first and at != len(words) - 1
        if small and not (word == "in" and words[at - 1].lower() in VERBS) or word == "(x)":
            continue
        parts = word.split("-")
        words[at] = "-".join(part if place and part in SMALL else _capital(part) for place, part in enumerate(parts))
    return " ".join(words)


def titles(column, between=None):
    """The same for a column of a table, where a cell can hold several names."""
    def fix(cell):
        if not isinstance(cell, str):
            return cell
        return between.join(map(title, cell.split(between))) if between else title(cell)
    return column.map({cell: fix(cell) for cell in column.unique()})
