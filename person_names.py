"""Names of insiders with the first name first. No Streamlit and no network.

The SEC lists people as OLIVAN JAVIER, the family name first. In its lists a few are the other way round, and in some it isn't
clear where the family name ends. Those stay as the SEC wrote them: a list of name parts says when to be careful.

Usage:  python person_names.py    makes data/name_words.json again from the saved lists of insiders
"""

import functools
import json
import re
from collections import Counter
from pathlib import Path

WORDS = Path(__file__).resolve().parent / "data" / "name_words.json"
ORDINALS = {"ii": "II", "iii": "III", "iv": "IV", "v": "V", "jr": "Jr.", "sr": "Sr."}
TITLES = {"md": "MD", "phd": "PhD", "cpa": "CPA", "esq": "Esq.", "mba": "MBA", "dds": "DDS", "jd": "JD", "pharmd": "PharmD"}
# These begin a family name of several words
BEFORE = {"da", "das", "de", "del", "della", "den", "der", "di", "do", "dos", "du", "la", "le", "st", "ten", "ter", "van", "van't", "vande", "von", "zu"}
WHOLE_TOO = {"da", "do", "du", "la", "le"}  # of these, the ones that are a family name by themselves in Vietnam and China
INSIDE = BEFORE | {"al", "ben", "bin", "binti", "el", "ibn"}
NOT_A_PERSON = re.compile(
    r"[&\d/()]|\b(?:inc|llc|l\.?l\.?c|lp|l\.?p|llp|ltd|limited|corp|corporation|company|co|plc|n\.?v|b\.?v|s\.?a|s\.?a\.?r\.?l|ag|gmbh|ab|as|asa|se|gp|trust|trustee|estate|foundation|fund|funds|group|holding|holdings|"
    r"capital|partners|partnership|management|advis[eo]rs?|associates|investments?|investors?|ventures?|equity|bank|bancorp|insurance|family|board|plan|school|university|global|international|asset|assets|"
    r"master|enterprises?|industries|technologies|technology|pharma|therapeutics|securities|financial|realty|properties|energy|resources|systems|aggregator|sponsor|acquisition|growth|aktiengesellschaft|kg|of|the|and|for)\b\.?", re.I)


def _bare(word):
    return word.strip(".,").lower()


def _parts(name):
    """(words of the name, what stands behind it, such as Jr.), or None for a company or a name with a comma of its own."""
    name = re.sub(r"\bPH\.? ?D\b\.?", "PhD", " ".join(str(name).split()), flags=re.I)
    name = re.sub(r"\bM\. ?D\.", "MD", name, flags=re.I)
    if NOT_A_PERSON.search(name):
        return None
    words, behind = [], []
    for word in name.split():
        bare = _bare(word).replace(".", "")
        if words and bare in ORDINALS and not (bare == "v" and len(words) < 3):
            behind.append(ORDINALS[bare])
        elif words and bare in TITLES:
            behind.append(TITLES[bare])
        else:
            words.append(word)
    return words, behind


@functools.cache
def _known():
    """(parts that are nearly always first names, parts that are nearly always family names)."""
    found = json.loads(WORDS.read_text(encoding="utf-8"))
    return frozenset(found["first"]), frozenset(found["family"])


def _family(words):
    """How many of the words are the family name, or 0 if that isn't certain."""
    first, family = _known()
    bare = [_bare(word) for word in words]
    initial = [len(word) == 1 for word in bare]
    if words[0].endswith(","):
        return 1
    if any(word.endswith(",") for word in words) or initial[0]:
        return 0
    lead = next((at for at, word in enumerate(bare) if word not in BEFORE), 0)  # how many small words it begins with, as in De la Cruz Ana
    if any(word in INSIDE for word in bare[max(lead, 1):]) or words[-1].isupper() and len(bare[-1]) == 2:  # Shlomi Ben Haim, Ying DU
        return 0
    if lead and len(words) > 2:
        return lead + 1 if lead + 1 < len(words) and not (lead == 1 and bare[0] in WHOLE_TOO) else 0
    if initial[-1] and len(words) == 3 and not initial[1]:  # Doe Jane A
        return 1
    if bare[0] in first and (initial[1] or bare[-1] not in first):  # Jane Doe
        return 0
    if len(words) > 2 and (bare[1] in family or bare[1] not in first and bare[-1] in first and not initial[1]):  # Garcia Lopez Ana
        return 0
    return 1 if len(words) < 4 or bare[1] in first else 0


def first_name_first(name):
    """Olivan Javier as Javier Olivan. Companies and names whose order isn't certain stay as they are."""
    parts = _parts(name) if isinstance(name, str) else None
    if parts is None or len(parts[0]) < 2:
        return name
    words, behind = parts
    count = _family(words)
    if not count:
        return name
    family = [word.strip(",") for word in words[:count]]
    if len(family) == 1 and len(family[0]) == 2 and family[0].isupper():  # HO, which ownership_engine.tidy_name leaves alone
        family = [family[0].capitalize()]
    family = [re.sub(r"^(O'|Mc)([a-z])", lambda found: found[1] + found[2].upper(), word) for word in family]
    given = [f"{word}." if len(word) == 1 else word for word in words[count:]]
    return " ".join([*given, *family, *behind])


def count_words(names):
    """The two lists of _known, from names as the SEC writes them: which parts stand mostly first, and which mostly second."""
    first, family = Counter(), Counter()
    for name in set(names):
        parts = _parts(name)
        if parts and 2 <= len(parts[0]) <= 3 and _bare(parts[0][0]) not in BEFORE:
            family[_bare(parts[0][0])] += 1
            first[_bare(parts[0][1])] += 1
    keep = lambda one, other: sorted(word for word, count in one.items() if len(word) > 1 and count >= 3 and count >= 3 * other[word])
    return {"first": keep(first, family), "family": keep(family, first)}


def main():
    import pandas as pd

    holders = pd.read_csv(WORDS.parent / "holders.csv.gz")
    names = [*holders.loc[holders["group"].eq("Insider"), "holder"].dropna(), *pd.read_csv(WORDS.parent / "insider_trades.csv.gz")["insider"].dropna()]
    WORDS.write_text(json.dumps(count_words(names), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
