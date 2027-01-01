"""The tiny chart beside a row of figures, as a picture that a table's cell has as its background.

A row holds it once, as --trend, and the cell that is shown draws it: beside the name on a computer and as the last column on a phone.
The figures themselves stand in the row, so a screen reader misses nothing.
"""

import numpy as np

WIDE, HIGH = 64, 20
LEAST = 3  # figures, below which there is nothing to see
QUIET, NEWEST = "%23b4b9bf", "%231b1e22"


def _picture(inside):
    return f"url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 {WIDE} {HIGH}%22%3E{inside}%3C/svg%3E')"


def _path(steps, color):
    return f"%3Cpath fill=%22{color}%22 d=%22{steps}%22/%3E" if steps else ""


def bars(values):
    """One bar for each period from zero, the newest in black. An empty text for too few figures."""
    values = np.array(values, dtype=float)
    known = np.isfinite(values)
    if known.sum() < LEAST or not np.abs(values[known]).max():
        return ""
    top, bottom = max(0, values[known].max()), min(0, values[known].min())
    size, step = HIGH / (top - bottom), WIDE / len(values)
    drawn = []
    for at, value in enumerate(values):
        high = max(abs(value) * size, 1) if known[at] else 0
        start = top * size - (high if value >= 0 else 0)
        drawn.append(f"M{at * step + step * .1:.1f} {min(max(start, 0), HIGH - high):.1f}h{step * .8:.1f}v{high:.1f}h-{step * .8:.1f}z" if high else "")
    return _picture(_path("".join(drawn[:-1]), QUIET) + _path(drawn[-1], NEWEST))


def line(values):
    """A line through the periods with a dot on the newest, for ratios, whose zero says little."""
    values = np.array(values, dtype=float)
    known = np.flatnonzero(np.isfinite(values))
    if len(known) < LEAST:
        return ""
    low, high = values[known].min(), values[known].max()
    across = lambda at: 3 + at * (WIDE - 6) / (len(values) - 1)
    down = lambda at: HIGH / 2 if high == low else HIGH - 3 - (values[at] - low) / (high - low) * (HIGH - 6)
    points = " ".join(f"{across(at):.1f},{down(at):.1f}" for at in known)
    dot = f"%3Ccircle cx=%22{across(known[-1]):.1f}%22 cy=%22{down(known[-1]):.1f}%22 r=%222.4%22 fill=%22{NEWEST}%22/%3E" if known[-1] == len(values) - 1 else ""
    return _picture(f"%3Cpolyline points=%22{points}%22 fill=%22none%22 stroke=%22%238a9096%22 stroke-width=%221.6%22/%3E{dot}")


def on_row(picture):
    return f' style="--trend: {picture}"' if picture else ""
