"""A UML class as the picture draws it: its name in a band across its top
(over it the kind, in guillemets, for an interface, an abstract class or an
enumeration) and under the band a compartment for its attributes and one
for its operations, an enumeration's one for its values, a rule between
them. The rows are set from the text size alone (`terrane.uml`), so the box
is the height the canvas makes it.
"""

from __future__ import annotations

from typing import List, Mapping
from xml.sax.saxutils import escape

from .. import uml
from .annotations import (BAND, CAPTION_INK, CAPTION_STEP, INK, LEADING, NAME_FACE, NAME_FAMILIES, Box, _baseline,
                          fmt, weight_of)
from .metrics import Metrics

#: How far in from the box's edge a row starts, as an entity's do.
PAD = 10.0


def class_svg(item: Mapping, box: Box, m: Metrics, size: float, ink: str, edge: str) -> List[str]:
    """The band, the rules and the words of a class inside its box, which
    the caller has drawn the outline of. What does not fit the box's height
    is left off, as an entity's rows are; a row too wide is cut short with
    an ellipsis."""
    x1, y1, x2, y2 = box
    width = weight_of(item)
    stereotype, parts = uml.class_rows(item)
    band = min(uml.band_height(item), y2 - y1)
    room = max(1.0, x2 - x1 - 2 * PAD)
    small = size - CAPTION_STEP
    out = ['<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (
        fmt(x1), fmt(y1), fmt(x2 - x1), fmt(band), BAND, edge, fmt(width))]
    # The name, and over it the kind, the two set together in the middle of
    # the band.
    lines = str(item.get("label") or "").split("\n")
    name = lines[0].strip() if lines else ""
    block = size * LEADING + (small * LEADING if stereotype else 0.0)
    top = y1 + (band - block) / 2
    middle = fmt((x1 + x2) / 2)
    if stereotype:
        out.append('<text x="%s" y="%s" font-size="%s" font-weight="400" fill="%s" text-anchor="middle">%s</text>' % (
            middle, fmt(top + _baseline(m, ("Geist", 400), small)), fmt(small), CAPTION_INK, escape(stereotype)))
        top += small * LEADING
    if name:
        # In ink whatever the fill, as an entity's: the band keeps its own
        # pale color, and a deep fill's white words on it could not be read.
        slant = ' font-style="italic"' if item.get("kind") == "abstract" else ""
        out.append('<text x="%s" y="%s" font-size="%s" font-weight="%d" fill="%s" text-anchor="middle" '
                   'font-family="%s"%s>%s</text>' % (
                       middle, fmt(top + _baseline(m, NAME_FACE, size)), fmt(size), NAME_FACE[1], INK, NAME_FAMILIES,
                       slant, escape(m.fit(name, room, NAME_FACE[0], NAME_FACE[1], size))))
    row = uml.row_height(item)
    down = y1 + band
    for rows, deep in zip(parts, uml.compartment_heights(item)):
        if down + 0.5 >= y2:
            break
        out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>' % (
            fmt(x1), fmt(down), fmt(x2), fmt(down), edge, fmt(width)))
        at = down + (uml.COMPARTMENT_PAD if rows else 0.0)
        for each in rows:
            if at + row > y2 + 0.5:
                break  # what does not fit is clipped on the canvas too
            dress = ""
            if each.get("static"):
                dress += ' text-decoration="underline"'
            if each.get("abstract"):
                dress += ' font-style="italic"'
            out.append('<text x="%s" y="%s" font-size="%s" font-weight="400" fill="%s"%s>%s</text>' % (
                fmt(x1 + PAD), fmt(at + _baseline(m, ("Geist", 400), small)), fmt(small), ink, dress,
                escape(m.fit(each["text"], room, "Geist", 400, small))))
            at += row
        down += deep
    return out
