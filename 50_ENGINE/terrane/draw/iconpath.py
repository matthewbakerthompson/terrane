"""A plain icon as runs of straight line.

The canvas's plain icons (`canvas/own-icons.js`) are SVG markup in a box of
twenty-four: paths with curves and arcs, circles, rounded rectangles. The
picture carries that markup as it is. A painter with no SVG of its own, the
slide's, draws an icon as a shape of line, so each stroke is walked here
into points close enough together that a curve reads as one: `strokes`
gives every run and whether it closes.

Nothing here is drawn to a size: the points are the icon's own, nought to
twenty-four, and the painter scales them.
"""

from __future__ import annotations

import functools
import math
import re
import xml.etree.ElementTree as ET
from typing import List, Tuple

Point = Tuple[float, float]
Stroke = Tuple[Tuple[Point, ...], bool]

#: How many straight runs a curve or a quarter turn is walked in.
STEPS = 8

#: An arc's two flags are one digit each and may be written run together
#: with what follows (`a2 2 0 012 2`), so they are read a digit at a time.
_FLAG = re.compile(r"\s*,?\s*([01])")
_NUMBER = re.compile(r"\s*,?\s*(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
_COMMAND = re.compile(r"\s*([MmLlHhVvCcSsQqTtAaZz])")


def _cubic(p0: Point, p1: Point, p2: Point, p3: Point) -> List[Point]:
    out = []
    for i in range(1, STEPS + 1):
        t = i / STEPS
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _quad(p0: Point, p1: Point, p2: Point) -> List[Point]:
    out = []
    for i in range(1, STEPS + 1):
        t = i / STEPS
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def _bisect(u: Point, v: Point, positive: bool, depth: int) -> List[Point]:
    """The points of the unit circle between `u` and `v`, `v` included,
    going round the way asked: the arc's middle is where the two add up to,
    or straight across from there when that is the other way round, and
    each half is halved again. Nothing but the four operations and sqrt, so
    the points are the same number on every machine (the drawing code's
    rule; test_draw_layered holds it)."""
    if depth == 0:
        return [v]
    mx, my = u[0] + v[0], u[1] + v[1]
    size = math.sqrt(mx * mx + my * my)
    if size < 1e-9:
        # Half a turn: its middle is a quarter turn on from where it starts.
        mid = (-u[1], u[0]) if positive else (u[1], -u[0])
    else:
        mid = (mx / size, my / size)
        cross = u[0] * v[1] - u[1] * v[0]
        if (cross > 0) != positive and abs(cross) > 1e-12:
            mid = (-mid[0], -mid[1])
    return _bisect(u, mid, positive, depth - 1) + _bisect(mid, v, positive, depth - 1)


def _arc(p0: Point, rx: float, ry: float, turn: float, large: bool, sweep: bool, p1: Point) -> List[Point]:
    """An arc from end to end, as SVG gives it, walked about its center."""
    from .wheel import PI, cos as cosine, sin as sine

    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [p1]
    phi = turn * PI / 180
    cos, sin = (1.0, 0.0) if not turn else (cosine(phi), sine(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x, y = cos * dx + sin * dy, -sin * dx + cos * dy
    # Radii too small to reach are grown until they do.
    grow = (x * x) / (rx * rx) + (y * y) / (ry * ry)
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    under = rx * rx * y * y + ry * ry * x * x
    k = math.sqrt(max(0.0, (rx * rx * ry * ry - under) / under)) if under else 0.0
    if large == sweep:
        k = -k
    cx_, cy_ = k * rx * y / ry, -k * ry * x / rx
    cx = cos * cx_ - sin * cy_ + (p0[0] + p1[0]) / 2
    cy = sin * cx_ + cos * cy_ + (p0[1] + p1[1]) / 2
    # On the unit circle the ellipse is one of, from its start to its end.
    u = ((x - cx_) / rx, (y - cy_) / ry)
    v = ((-x - cx_) / rx, (-y - cy_) / ry)
    for name, w in (("u", u), ("v", v)):
        size = math.sqrt(w[0] * w[0] + w[1] * w[1]) or 1.0
        if name == "u":
            u = (w[0] / size, w[1] / size)
        else:
            v = (w[0] / size, w[1] / size)
    out = [(cos * rx * ex - sin * ry * ey + cx, sin * rx * ex + cos * ry * ey + cy)
           for ex, ey in _bisect(u, v, sweep, 4)]
    out[-1] = p1
    return out


def _path(d: str) -> List[Stroke]:
    out: List[Stroke] = []
    run: List[Point] = []
    at: Point = (0.0, 0.0)
    start: Point = (0.0, 0.0)
    last_control: Tuple[str, Point] = ("", (0.0, 0.0))
    pos = 0
    command = ""

    def number() -> float:
        nonlocal pos
        m = _NUMBER.match(d, pos)
        if m is None:
            raise ValueError("a number wanted at %d of %r" % (pos, d))
        pos = m.end()
        return float(m.group(1))

    def flag() -> bool:
        nonlocal pos
        m = _FLAG.match(d, pos)
        if m is None:
            raise ValueError("a flag wanted at %d of %r" % (pos, d))
        pos = m.end()
        return m.group(1) == "1"

    def shut(closed: bool) -> None:
        nonlocal run
        if len(run) > 1:
            out.append((tuple(run), closed))
        run = []

    while pos < len(d):
        m = _COMMAND.match(d, pos)
        if m is not None:
            command = m.group(1)
            pos = m.end()
        elif not d[pos:].strip():
            break
        elif not command:
            raise ValueError("no command at the head of %r" % d)
        elif command in "Mm":
            # More pairs after a move are lines.
            command = "L" if command == "M" else "l"
        kind, rel = command.upper(), command.islower()
        if kind == "Z":
            shut(True)
            at = start
            run = [at]
            last_control = ("", at)
            command = ""
            continue
        base = at if rel else (0.0, 0.0)
        if kind == "M":
            shut(False)
            at = (base[0] + number(), base[1] + number())
            start = at
            run = [at]
            last_control = ("", at)
        elif kind == "L":
            at = (base[0] + number(), base[1] + number())
            run.append(at)
            last_control = ("", at)
        elif kind == "H":
            at = ((base[0] if rel else 0.0) + number(), at[1])
            run.append(at)
            last_control = ("", at)
        elif kind == "V":
            at = (at[0], (base[1] if rel else 0.0) + number())
            run.append(at)
            last_control = ("", at)
        elif kind in "CS":
            if kind == "C":
                c1 = (base[0] + number(), base[1] + number())
            else:
                c1 = (2 * at[0] - last_control[1][0], 2 * at[1] - last_control[1][1]) if last_control[0] == "C" else at
            c2 = (base[0] + number(), base[1] + number())
            end = (base[0] + number(), base[1] + number())
            run.extend(_cubic(at, c1, c2, end))
            at = end
            last_control = ("C", c2)
        elif kind in "QT":
            if kind == "Q":
                c = (base[0] + number(), base[1] + number())
            else:
                c = (2 * at[0] - last_control[1][0], 2 * at[1] - last_control[1][1]) if last_control[0] == "Q" else at
            end = (base[0] + number(), base[1] + number())
            run.extend(_quad(at, c, end))
            at = end
            last_control = ("Q", c)
        elif kind == "A":
            rx, ry, turn = number(), number(), number()
            large, sweep = flag(), flag()
            end = (base[0] + number(), base[1] + number())
            run.extend(_arc(at, rx, ry, turn, large, sweep, end))
            at = end
            last_control = ("", at)
    shut(False)
    return out


def _ellipse(cx: float, cy: float, rx: float, ry: float) -> Stroke:
    # Twice half a turn, from its right-hand point round to it again.
    ring = [(1.0, 0.0)] + _bisect((1.0, 0.0), (-1.0, 0.0), True, 4) + _bisect((-1.0, 0.0), (1.0, 0.0), True, 4)[:-1]
    return (tuple((cx + rx * ex, cy + ry * ey) for ex, ey in ring), True)


def _points(text: str) -> List[Point]:
    numbers = [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", text or "")]
    return list(zip(numbers[0::2], numbers[1::2]))


@functools.lru_cache(maxsize=None)
def strokes(markup: str) -> Tuple[Stroke, ...]:
    """Every stroke of an icon's markup as points, and whether it closes.
    What cannot be read is left out, and the rest drawn."""
    try:
        root = ET.fromstring("<svg>%s</svg>" % markup)
    except ET.ParseError:
        return ()
    out: List[Stroke] = []
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        get = lambda name, default=0.0: float(el.get(name) or default)  # noqa: E731
        try:
            if tag == "path":
                out.extend(_path(el.get("d") or ""))
            elif tag == "circle":
                out.append(_ellipse(get("cx"), get("cy"), get("r"), get("r")))
            elif tag == "ellipse":
                out.append(_ellipse(get("cx"), get("cy"), get("rx"), get("ry")))
            elif tag == "line":
                out.append((((get("x1"), get("y1")), (get("x2"), get("y2"))), False))
            elif tag in ("polyline", "polygon"):
                pts = _points(el.get("points") or "")
                if len(pts) > 1:
                    out.append((tuple(pts), tag == "polygon"))
            elif tag == "rect":
                x, y, w, h = get("x"), get("y"), get("width"), get("height")
                rx = min(get("rx", el.get("ry") or 0), w / 2)
                ry = min(get("ry", el.get("rx") or 0), h / 2)
                if rx and ry:
                    out.extend(_path("M%s %sh%sa%s %s 0 0 1 %s %sv%sa%s %s 0 0 1 %s %sh%sa%s %s 0 0 1 %s %sv%sa%s %s 0 0 1 %s %sz" % (
                        x + rx, y, w - 2 * rx, rx, ry, rx, ry, h - 2 * ry, rx, ry, -rx, ry, -(w - 2 * rx), rx, ry, -rx, -ry,
                        -(h - 2 * ry), rx, ry, rx, -ry)))
                else:
                    out.append((((x, y), (x + w, y), (x + w, y + h), (x, y + h)), True))
        except ValueError:
            continue
    return tuple(out)
