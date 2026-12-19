"""A UML class diagram's words and what its file may say.

A class is a canvas shape (`shape: class`) with its rows in the diagram's own
file, and a relationship is an ordinary line that says what it is by a name.
This module holds the words and the checks, and draws nothing: the painters
and the canvas read the same words from here and from `canvas/uml.js`.

`terrane.annotations` imports this module, so the errors it raises are
fetched from there when they are needed and not at the top.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

Point = Tuple[float, float]
Box = Tuple[float, float, float, float]

#: What a class box says it is. A class is the default, and is left out of
#: the file.
KINDS = ("class", "interface", "abstract", "enum")
#: How a member may be seen, and the mark it carries before its name.
VISIBILITY: Dict[str, str] = {"public": "+", "private": "-", "protected": "#", "package": "~"}
#: What a line between two classes may be.
RELATIONS = ("association", "aggregation", "composition", "inheritance", "realization", "dependency")

#: What a class has beside a box's keys, and a relationship beside a line's.
CLASS_KEYS = {"kind", "attributes", "operations", "values"}
RELATION_KEYS = {"relation", "roles", "multiplicity", "navigable"}

#: What a class's look may say: it has a fill and an edge, and its words
#: are set by its rows, so the rest of a look has no place on it.
CLASS_LOOKS = ("fill", "line", "text", "opacity", "weight", "shadow")

#: The relations that name what sits at an end, and say how many.
_ENDED = ("association", "aggregation", "composition")
#: A member's keys, an attribute's and an operation's.
_ATTRIBUTE_KEYS = ("name", "type", "visibility", "default", "static")
_OPERATION_KEYS = ("name", "params", "type", "visibility", "static", "abstract")
#: What a member says by being so, `true` or left out as a look's bold is.
_FLAGS = ("static", "abstract")
#: The words over a kind's name, and the room its box is made of: the band
#: its name is in, with and without them, a compartment's room over and
#: under its rows and when it has none, and a row's leading. Rows are set
#: from the text size alone and never measured, since the browser has to
#: reach the same height.
STEREOTYPES = {"interface": "\u00abinterface\u00bb", "abstract": "\u00ababstract\u00bb",
               "enum": "\u00abenumeration\u00bb"}
NAME_BAND = 30.0
STEREOTYPE_BAND = 46.0
COMPARTMENT_PAD = 6.0
EMPTY_COMPARTMENT = 10.0
ROW_LEADING = 1.32
#: The most words at an end of a relationship, as a line's end words are.
_MOST_WORDS = 120


def _error(message: str) -> Exception:
    from .annotations import AnnotationError
    return AnnotationError(message)


def article(word: str) -> str:
    return "an" if word[0] in "aeiou" else "a"


def check_class(item: Mapping, at: str) -> None:
    """A class's own keys: its kind, its rows and, for an enumeration, its
    values; and its look, which has fewer settings than a box's. Refused
    with what to change."""
    kind = item.get("kind", "class")
    if kind not in KINDS:
        raise _error("%s: kind is one of %s" % (at, ", ".join(KINDS)))
    if "rotate" in item:
        raise _error("%s: a class is not turned, since its rows would turn too" % at)
    for key, allowed, noun in (("attributes", _ATTRIBUTE_KEYS, "an attribute"),
                               ("operations", _OPERATION_KEYS, "an operation")):
        if key in item:
            _check_members(item[key], key, allowed, noun, at)
    if kind == "enum":
        if item.get("attributes") or item.get("operations"):
            raise _error("%s: an enumeration has values, and neither attributes nor operations" % at)
    elif "values" in item:
        raise _error("%s: only an enumeration has values" % at)
    if "values" in item:
        values = item["values"]
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise _error("%s: values is a list of words, one for each value of the enumeration" % at)
    look = item.get("look")
    if isinstance(look, dict):
        wrong = sorted(set(look) - set(CLASS_LOOKS))
        if wrong:
            raise _error("%s: look has %s, which a class does not take; it has %s"
                         % (at, ", ".join(wrong), ", ".join(CLASS_LOOKS)))


def _check_members(rows: Any, key: str, allowed: tuple, noun: str, at: str) -> None:
    if not isinstance(rows, list):
        raise _error("%s: %s is a list, a row for each member" % (at, key))
    for n, row in enumerate(rows, 1):
        where = "%s: %s %d" % (at, key, n)
        if not isinstance(row, dict):
            raise _error("%s is a mapping of %s" % (where, ", ".join(allowed)))
        extra = sorted(set(row) - set(allowed))
        if extra:
            raise _error("%s: %s has %s, which it does not; it has %s"
                         % (where, noun, ", ".join(extra), ", ".join(allowed)))
        for field in allowed:
            if field in _FLAGS:
                if field in row and row[field] is not True:
                    raise _error("%s: %s is true, or left out" % (where, field))
            elif field != "visibility" and field in row and not isinstance(row[field], str):
                raise _error("%s: %s is words" % (where, field))
        if row.get("visibility", "public") not in VISIBILITY:
            raise _error("%s: visibility is one of %s" % (where, ", ".join(VISIBILITY)))


def check_relation(item: Mapping, at: str) -> None:
    """A line's relationship: its name and what goes with the name. Its
    heads and its dash come from the name, so a line that says them too
    is refused; and roles, multiplicity and navigability go with the
    relations that have them. Refused with what to change."""
    said = [k for k in ("roles", "multiplicity", "navigable") if k in item]
    relation = item.get("relation")
    if "relation" not in item:
        if said:
            names = said[0] if len(said) == 1 else ", ".join(said[:-1]) + " and " + said[-1]
            raise _error("%s: %s %s a relation's; say which with relation, or take %s out"
                         % (at, names, "is" if len(said) == 1 else "are", "it" if len(said) == 1 else "them"))
        return
    if relation not in RELATIONS:
        raise _error("%s: relation is one of %s" % (at, ", ".join(RELATIONS)))
    if "heads" in item or "ends" in item:
        raise _error("%s: a relationship says its heads by its relation, not by heads or ends" % at)
    look = item.get("look")
    if isinstance(look, dict) and "line" in look:
        raise _error("%s: a relationship says its dash by its relation, not by look.line" % at)
    if "labels" in item:
        raise _error("%s: a relationship says its end words by roles and multiplicity, not by labels" % at)
    if "navigable" in item:
        if relation != "association":
            raise _error("%s: only an association is navigable; %s %s is not" % (at, article(relation), relation))
        if not isinstance(item["navigable"], bool):
            raise _error("%s: navigable is true or false" % at)
    for key in ("roles", "multiplicity"):
        if key not in item:
            continue
        if relation not in _ENDED:
            raise _error("%s: only an association, an aggregation or a composition has roles and multiplicity; "
                         "%s %s has no %s" % (at, article(relation), relation, key))
        words = item[key]
        if (not isinstance(words, dict) or not words or set(words) - {"start", "end"}
                or not all(isinstance(v, str) and v.strip() and len(v) <= _MOST_WORDS for v in words.values())):
            raise _error("%s: %s is its words at its start and its end, {start: ..., end: ...}, each up to "
                         "%d characters" % (at, key, _MOST_WORDS))


def misfit(relation: str, from_kind: str, to_kind: str, itself: bool = False) -> str:
    """Why UML has no such relationship between these two kinds of class, or
    an empty string when it has; `itself` when the line joins a class to
    itself. The file is read either way: a kind is changed under its lines,
    and the diagram must still save with the line saying what is wrong."""
    if relation == "inheritance":
        if "enum" in (from_kind, to_kind):
            return "an enumeration does not inherit"
        if (from_kind == "interface") != (to_kind == "interface"):
            return "a class realizes an interface; inheritance joins two classes or two interfaces"
    elif relation == "realization":
        if to_kind != "interface":
            return "a realization ends at an interface"
        if from_kind == "interface":
            return "an interface inherits from an interface; it does not realize one"
    if itself and relation == "inheritance":
        return "a class does not inherit from itself"
    if itself and relation == "realization":
        return "a class does not realize itself"
    return ""


#: What each relationship draws as: its heads at its start and its end, and
#: whether it is dashed. The whole is at the start of an aggregation or a
#: composition, the parent or the interface at the end of the rest.
_DRAWN = {"association": ("none", "none", False), "aggregation": ("has", "none", False),
          "composition": ("made-of", "none", False), "inheritance": ("none", "inherits", False),
          "realization": ("none", "inherits", True), "dependency": ("none", "open-arrow", True)}
#: How far the loop of a class to itself stands out from its right side,
#: and over its top.
LOOP_OUT = 36.0
LOOP_OVER = 30.0


def as_line(item: Mapping) -> Mapping:
    """A relationship as the ordinary line it draws as: its heads, its dash
    and its end words said outright, and the relation's own keys gone, so
    a painter knows lines and not relations. An end's words are its role
    then how many, either alone. The item itself is left as it is, since
    the file keeps the relation; a line that is not a relationship is given
    back as it came. `asLine` in canvas/uml.js."""
    # A name that is no relation is the reader's to refuse; here it is a
    # line like any other, as asLine has it.
    if item.get("relation") not in _DRAWN:
        return item
    start, end, dashed = _DRAWN[str(item["relation"])]
    if item["relation"] == "association" and item.get("navigable") is True:
        end = "open-arrow"
    labels = {}
    for place in ("start", "end"):
        words = " ".join(w for w in ((item.get("roles") or {}).get(place), (item.get("multiplicity") or {}).get(place))
                         if w)
        if words:
            labels[place] = words
    out = {k: v for k, v in item.items() if k not in RELATION_KEYS}
    out["heads"] = {"start": start, "end": end}
    out["look"] = dict(item.get("look") or {}, line="dashed" if dashed else "solid")
    out["labels"] = labels
    return out


def self_loop(box: Tuple[float, float, float, float]) -> List[Tuple[float, float]]:
    """A relationship of a class to itself, from end to end: out of the right
    side a quarter down, over the top and in at the top three quarters
    across, square, so it stands clear of the class's rows and its name.
    `selfLoop` in canvas/uml.js."""
    x1, y1, x2, y2 = box
    out, over, inside = x2 + LOOP_OUT, y1 - LOOP_OVER, x1 + (x2 - x1) * 0.75
    down = y1 + (y2 - y1) / 4
    return [(x2, down), (out, down), (out, over), (inside, over), (inside, y1)]


#: Where a relationship's end words sit, as UML sets them: plain words
#: beside the line next to the class, not a tag on it. Their box starts this
#: far along the stretch from where the line meets the class, past the
#: longest head (a diamond, 12), and this far off the line.
END_WORDS_ALONG = 16.0
END_WORDS_OFF = 6.0


def is_relation(item: Mapping) -> bool:
    """Whether a line is drawn as a relationship: it names one UML has."""
    return item.get("relation") in _DRAWN


def _crosses(p: Point, q: Point, box: Box) -> bool:
    """Whether the stretch from p to q passes through the box (Liang and
    Barsky's clip), touching its edge not counted."""
    x1, y1, x2, y2 = box
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for a, b in ((-dx, p[0] - x1), (dx, x2 - p[0]), (-dy, p[1] - y1), (dy, y2 - p[1])):
        if a == 0:
            if b <= 0:
                return False
            continue
        t = b / a
        if a < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 >= t1:
            return False
    return True


def _overlaps(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _end_box(pts: Sequence[Point], at_end: bool, box: Optional[Box], others: Sequence[Optional[Box]],
             w: float, h: float) -> Box:
    """Where one end's words go, as a box: END_WORDS_ALONG along the stretch
    from the class, then END_WORDS_OFF off it, square to it, reaching away from the
    class. Leaving by a side, the stretch runs across and they sit over it;
    by its top or its bottom, it runs up or down and they sit to its right.
    Where the line climbs into them across their width (or leans into them
    down their height) by more than the gap, or where they would cross the
    rest of the line or a class, they go to the other side."""
    p0, p1 = (pts[-1], pts[-2]) if at_end else (pts[0], pts[1])
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n = math.sqrt(dx * dx + dy * dy) or 1.0
    ux, uy = dx / n, dy / n
    ax, ay = p0[0] + END_WORDS_ALONG * ux, p0[1] + END_WORDS_ALONG * uy
    if box is not None:
        by_side = min(abs(p0[0] - box[0]), abs(p0[0] - box[2]))
        by_top = min(abs(p0[1] - box[1]), abs(p0[1] - box[3]))
        across = by_side < by_top or (by_side == by_top and abs(ux) >= abs(uy))
    else:
        across = abs(ux) >= abs(uy)
    if across:
        sx = 1.0 if ux >= 0 else -1.0
        x = ax if sx > 0 else ax - w
        far = ay + sx * w * uy / ux if ux else ay
        # The gap held square to the line, so a slanting head keeps clear.
        gap = END_WORDS_OFF / abs(ux) if ux else END_WORDS_OFF
        upper = (x, min(ay, far) - gap - h)
        lower = (x, max(ay, far) + gap)
        tries = [upper, lower] if ay - far <= END_WORDS_OFF else [lower, upper]
    else:
        sy = 1.0 if uy >= 0 else -1.0
        y = ay if sy > 0 else ay - h
        far = ax + sy * h * ux / uy if uy else ax
        gap = END_WORDS_OFF / abs(uy) if uy else END_WORDS_OFF
        right = (max(ax, far) + gap, y)
        left = (min(ax, far) - gap - w, y)
        tries = [right, left] if far - ax <= END_WORDS_OFF else [left, right]
    # The rest of the line: every stretch but the one they were set off.
    rest = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    rest = rest[:-1] if at_end else rest[1:]
    for x, y in tries:
        got = (x, y, x + w, y + h)
        if not any(_crosses(p, q, got) for p, q in rest) and not any(
                b is not None and _overlaps(got, b) for b in others):
            return got
    x, y = tries[0]
    return (x, y, x + w, y + h)


def end_words(pts: Sequence[Point], boxes: Tuple[Optional[Box], Optional[Box]], labels: Mapping[str, str],
              size: float, measure: Callable[[str, float], float]) -> List[Tuple[str, str, Box]]:
    """A relationship's words at its start and its end, each its place, its
    words and the box they are set in, top left first: plain words beside
    the line, next to the class (`_end_box`), `size` high at the rows'
    leading. `boxes` are the two classes, None where an end is no box;
    `measure(words, size)` is the painter's. `endWords` in canvas/uml.js."""
    out: List[Tuple[str, str, Box]] = []
    for place, at_end, box in (("start", False, boxes[0]), ("end", True, boxes[1])):
        words = str(labels.get(place) or "")
        if words:
            out.append((place, words, _end_box(pts, at_end, box, boxes, measure(words, size), size * ROW_LEADING)))
    return out


def member_text(member: Mapping, operation: bool = False) -> str:
    """A member as UML writes it: `+ name: Type = default` for an attribute,
    `+ name(params): Type` for an operation. Its mark is its visibility's."""
    out = "%s %s" % (VISIBILITY.get(str(member.get("visibility") or "public"), "+"), member.get("name", ""))
    if operation:
        out += "(%s)" % (member.get("params") or "")
    if member.get("type"):
        out += ": %s" % member["type"]
    if not operation and member.get("default"):
        out += " = %s" % member["default"]
    return out


def class_rows(item: Mapping) -> Tuple[str, List[List[Dict[str, Any]]]]:
    """The words over a class's name (empty for a class) and its
    compartments, each a list of rows: `{"text": ..., "static": True,
    "abstract": True}`, the last two only where the member is so. An
    enumeration has one compartment, its values; any other has two, its
    attributes and its operations, whether or not they hold a row."""
    kind = str(item.get("kind") or "class")
    if kind == "enum":
        return STEREOTYPES[kind], [[{"text": str(v)} for v in item.get("values") or []]]
    parts: List[List[Dict[str, Any]]] = []
    for key, operation in (("attributes", False), ("operations", True)):
        rows = []
        for member in item.get(key) or []:
            row: Dict[str, Any] = {"text": member_text(member, operation)}
            for flag in _FLAGS:
                if member.get(flag):
                    row[flag] = True
            rows.append(row)
        parts.append(rows)
    return STEREOTYPES.get(kind, ""), parts


def text_size(item: Mapping) -> float:
    """The size its rows and its name are set at, from its look's `text`."""
    from .annotations import TEXT_SIZES
    return float(TEXT_SIZES.get((item.get("look") or {}).get("text"), 13))


def row_height(item: Mapping) -> float:
    """What a row takes: its text, two smaller than the name's, at the
    canvas's leading."""
    return (text_size(item) - 2) * ROW_LEADING


def band_height(item: Mapping) -> float:
    return STEREOTYPE_BAND if class_rows(item)[0] else NAME_BAND


def compartment_heights(item: Mapping) -> List[float]:
    return [COMPARTMENT_PAD * 2 + len(rows) * row_height(item) if rows else EMPTY_COMPARTMENT
            for rows in class_rows(item)[1]]


def class_height(item: Mapping) -> int:
    """How tall a class is: its band and its compartments, rounded up. It
    follows from its rows and its text size alone, so the canvas reaches
    the same number without measuring a word."""
    # The sum of floats is rounded off a hair before it is rounded up, so a
    # whole number of pixels is not a pixel taller for the arithmetic.
    return int(math.ceil(band_height(item) + sum(compartment_heights(item)) - 1e-9))
