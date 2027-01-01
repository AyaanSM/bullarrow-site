"""Writes static/report/inter.json: Inter in four weights with only the letters of Western Europe and the rupee sign, for the PDF of a one-page report.

    pip install fonttools brotli && python visitor_tools/make_report_fonts.py

The simple fonts of a PDF have no number for the rupee sign, so it takes that of ¤, which no page uses. It is in rupee.woff2, cut
from the same version of Inter (its license is in fast_site/fonts/LICENSES.txt), because the site's file leaves it out.

A PDF can't hold the site's own font file, which has all weights in one. Only needed again if fast_site/fonts/inter.woff2 changes.
"""

import base64
import io
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
CODES = range(32, 256)
LETTERS = {code: ord(letter) for code in CODES if (letter := bytes([code]).decode("cp1252", "ignore"))}  # by its number in a PDF


def cut(weight):
    font = instancer.instantiateVariableFont(TTFont(ROOT / "fast_site/fonts/inter.woff2"), {"wght": weight})
    other = instancer.instantiateVariableFont(TTFont(ROOT / "visitor_tools/rupee.woff2"), {"wght": weight})
    rupee, place = other.getBestCmap()[ord("₹")], font.getBestCmap()[ord("¤")]
    font["glyf"][place], font["hmtx"][place] = other["glyf"][rupee], other["hmtx"][rupee]
    options = subset.Options(layout_features=[], hinting=False, name_IDs=[1, 2, 6], notdef_outline=True)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=LETTERS.values())
    subsetter.subset(font)
    font.flavor = None
    file, scale, names = io.BytesIO(), 1000 / font["head"].unitsPerEm, font.getBestCmap()
    font.save(file)
    head, lines = font["head"], font["hhea"]
    return {
        "file": base64.b64encode(file.getvalue()).decode(), "widths": [round(font["hmtx"][names[LETTERS[code]]][0] * scale) if LETTERS.get(code) in names else 0 for code in CODES],
        "box": [round(value * scale) for value in (head.xMin, head.yMin, head.xMax, head.yMax)], "up": round(lines.ascent * scale), "down": round(lines.descent * scale),
    }


if __name__ == "__main__":
    out = ROOT / "static/report/inter.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({weight: cut(weight) for weight in (400, 500, 600, 700)}, separators=(",", ":")))
    print(f"{out.stat().st_size / 1024:.0f} KB")
