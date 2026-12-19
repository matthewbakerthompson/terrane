"""The drawing as PowerPoint shapes, so a reviewer can move a box.

The review pack puts a picture on each slide, exact and fixed. The slide
most reviewers ask for next is the one they can edit: a box they can move
to make room for a comment, a name they can correct, a line that follows
the box. This paints the painter's `Scene` (`svg.py`) as DrawingML: every
boundary a rounded rectangle with its name in the corner, every node a
custom shape of the same outline the SVG drew, in the same fill and ink,
with four connection sites, top, left, bottom and right; every edge a
connector glued to the sites it left from and arrived at, one of
PowerPoint's own presets set to the route the router laid down, with its
arrow head and its label card. The sheet's inches come from the drawing's
pixels at the scale that fits the slide's picture box, so the shapes
stand where the picture would. What the diagram draws of its own on the
canvas is there too, stacked as the canvas stacks it: a frame, note, text
or shape of the same outline and fill as the picture's, and a line a path
through its turns with its heads.

What stays on the picture: the provider marks and type glyphs in a node's
corner (a mark is an SVG file, which a slide cannot hold), the legend and
the title block (the slide has its own), the rounding of a line's corners,
and the fan of a bundle on a packed map, whose curves a preset cannot
take and which go straight. A tile map is the app's HTML and has no
scene; its slide keeps the picture.

PowerPoint refuses a connector with a geometry of its own (the first cut
drew each route as a custom path and the file would not open), so an
edge is a straight connector or a bent one of up to five runs, placed by
its rotation, its flips and its adjustments (`connector`). It sizes a
shape's own coordinate space by its `path`, so a node's path is the shape
at a thousand units a pixel and its connection sites are guides of half
its width and height. Angles are in sixty-thousandths of a degree,
clockwise.
"""

from __future__ import annotations

import math
import re
from typing import Callable, List, Sequence, Tuple
from xml.sax.saxutils import escape

from .. import uml
from . import annotations as own_module
from .annotations import Own
from .iconpath import strokes
from .metrics import default_metrics
from .uml import PAD as CLASS_PAD
from .shapes import HEADLESS, PILL_RADIUS
from .svg import (EDGE, INK_SOFT, Box, Point, Scene, SceneEdge, SceneNode, polygon_points, round_polygon_radius,
                  round_rect_radius)

EMU = 914400
#: A node's path is drawn at this many units a pixel.
K = 1000
CD4, CD2, CD3Q = 5400000, 10800000, 16200000
#: The four connection sites of every node: top, left, bottom, right, in
#: that order, so a connector's `idx` says which side it is glued to.
GUIDES = '<a:gdLst><a:gd name="cx" fmla="*/ w 1 2"/><a:gd name="cy" fmla="*/ h 1 2"/></a:gdLst>'
SITES = ('<a:cxnLst><a:cxn ang="16200000"><a:pos x="cx" y="0"/></a:cxn><a:cxn ang="10800000"><a:pos x="0" y="cy"/>'
         '</a:cxn><a:cxn ang="5400000"><a:pos x="cx" y="h"/></a:cxn><a:cxn ang="0"><a:pos x="w" y="cy"/></a:cxn>'
         '</a:cxnLst>')
TOP, LEFT, BOTTOM, RIGHT = 0, 1, 2, 3
FONT = "Calibri"
LABEL_FILL, LABEL_LINE, LABEL_INK = "FFFFFF", "CDD5E1", "3F4A5C"
#: The thinnest line a slide draws: half a point.
HAIRLINE = 6350


def _hex(color: str, fallback: str) -> str:
    text = str(color or "").strip().lstrip("#")
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    try:
        int(text, 16)
    except ValueError:
        return fallback
    return text.upper() if len(text) == 6 else fallback


def _color(color: str, fallback: str, alpha: float = 1.0) -> str:
    inner = '<a:alpha val="%d"/>' % int(round(alpha * 100000)) if alpha < 1 else ""
    return '<a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>' % (_hex(color, fallback), inner)


def _dash(style: str) -> str:
    if style == "dashed":
        return '<a:prstDash val="dash"/>'
    if style == "dotted":
        return '<a:prstDash val="sysDot"/>'
    return ""


def _pt(x: float, y: float) -> str:
    return '<a:pt x="%d" y="%d"/>' % (int(round(x)), int(round(y)))


def _move(x: float, y: float) -> str:
    return "<a:moveTo>%s</a:moveTo>" % _pt(x, y)


def _line(x: float, y: float) -> str:
    return "<a:lnTo>%s</a:lnTo>" % _pt(x, y)


def _quad(cx: float, cy: float, x: float, y: float) -> str:
    return "<a:quadBezTo>%s%s</a:quadBezTo>" % (_pt(cx, cy), _pt(x, y))


def _arc(wr: float, hr: float, start: int, sweep: int) -> str:
    return '<a:arcTo wR="%d" hR="%d" stAng="%d" swAng="%d"/>' % (int(round(wr)), int(round(hr)), start, sweep)


def node_path(shape: str, w: float, h: float) -> str:
    """The node's outline as a DrawingML path, for a node `w` by `h`
    pixels: the same shapes `shape_path` draws, corner for corner, in a
    space of a thousand units a pixel. The outline is worked out in pixels
    first, since a corner's cut and a curve's radius are fixed pixel
    sizes; the first cut was taken in path units and came out a thousandth
    of a pixel wide, a square corner."""
    pts: List[Point]
    if shape in ("round-rectangle", "pill"):
        r = min(PILL_RADIUS, w / 2, h / 2) if shape == "pill" else round_rect_radius(w, h)
        pts = [(r, 0), (w - r, 0), (w, h - r), (r, h), (0, r)]
        parts = [_move(r * K, 0), _line((w - r) * K, 0), _arc(r * K, r * K, CD3Q, CD4), _line(w * K, (h - r) * K),
                 _arc(r * K, r * K, 0, CD4), _line(r * K, h * K), _arc(r * K, r * K, CD4, CD4), _line(0, r * K),
                 _arc(r * K, r * K, CD2, CD4)]
    elif shape == "rectangle":
        parts = [_move(0, 0), _line(w * K, 0), _line(w * K, h * K), _line(0, h * K)]
    elif shape == "ellipse":
        parts = [_move(0, h * K / 2), _arc(w * K / 2, h * K / 2, CD2, CD2), _arc(w * K / 2, h * K / 2, 0, CD2)]
    elif shape == "barrel":
        # Cytoscape's barrel, as `barrel_path` has it: the top and bottom
        # edges curve down into the sides.
        h_off, w_off, f = min(15, 0.05 * h), min(100, 0.25 * w), 0.05 * w
        steps = [(0, h_off), (f, 0, w_off, 0), (w - w_off, 0), (w - f, 0, w, h_off), (w, h - h_off),
                 (w - f, h, w - w_off, h), (w_off, h), (f, h, 0, h - h_off)]
        parts = []
        for i, step in enumerate(steps):
            if len(step) == 2:
                parts.append((_move if i == 0 else _line)(step[0] * K, step[1] * K))
            else:
                parts.append(_quad(step[0] * K, step[1] * K, step[2] * K, step[3] * K))
    else:
        pts = polygon_points(shape, w / 2, h / 2, w, h)
        if shape.startswith("round-"):
            radius = round_polygon_radius(w, h)
            parts = []
            n = len(pts)
            for i in range(n):
                p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
                d1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1
                d2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1
                r = min(radius, d1 / 2, d2 / 2)
                a = (p1[0] - (p1[0] - p0[0]) / d1 * r, p1[1] - (p1[1] - p0[1]) / d1 * r)
                b = (p1[0] + (p2[0] - p1[0]) / d2 * r, p1[1] + (p2[1] - p1[1]) / d2 * r)
                parts.append((_move if i == 0 else _line)(a[0] * K, a[1] * K))
                parts.append(_quad(p1[0] * K, p1[1] * K, b[0] * K, b[1] * K))
        else:
            parts = [(_move if i == 0 else _line)(x * K, y * K) for i, (x, y) in enumerate(pts)]
    return '<a:path w="%d" h="%d">%s<a:close/></a:path>' % (int(round(w * K)), int(round(h * K)), "".join(parts))


def site(node: SceneNode, at: Point) -> int:
    """Which side of the node a point near its border is on."""
    dx = (at[0] - node.x) / (node.w / 2 or 1)
    dy = (at[1] - node.y) / (node.h / 2 or 1)
    if abs(dy) >= abs(dx):
        return TOP if dy < 0 else BOTTOM
    return LEFT if dx < 0 else RIGHT


class _Sheet:
    """Pixels of the drawing to EMUs on the slide: the drawing's extent fit
    into the box, kept in aspect and centered, as the picture is."""

    def __init__(self, extent: Box, box: Box) -> None:
        dx1, dy1, dx2, dy2 = extent
        dw, dh = max(dx2 - dx1, 1.0), max(dy2 - dy1, 1.0)
        bx, by, bw, bh = box
        self.scale = min(bw / dw, bh / dh)  # inches a pixel
        self.ox = bx + (bw - dw * self.scale) / 2 - dx1 * self.scale
        self.oy = by + (bh - dh * self.scale) / 2 - dy1 * self.scale

    def x(self, px: float) -> int:
        return int(round((self.ox + px * self.scale) * EMU))

    def y(self, px: float) -> int:
        return int(round((self.oy + px * self.scale) * EMU))

    def size(self, px: float) -> int:
        return max(1, int(round(px * self.scale * EMU)))

    def extent(self, px: float) -> int:
        """A length that may be nothing: a straight connector's box is as
        thin as its line is straight."""
        return max(0, int(round(px * self.scale * EMU)))

    def line(self, px: float) -> int:
        return max(HAIRLINE, self.size(px))

    def font(self, px: float) -> int:
        """A text size in hundredths of a point, never under a point."""
        return max(100, int(round(px * self.scale * 72 * 100)))


def _run(text: str, size: int, color: str, bold: bool, face: str = FONT, italic: bool = False,
         underline: bool = False, strike: bool = False) -> str:
    return ('<a:r><a:rPr lang="en-US" sz="%d"%s%s%s%s dirty="0">%s<a:latin typeface="%s"/></a:rPr><a:t>%s</a:t></a:r>'
            % (size, ' b="1"' if bold else "", ' i="1"' if italic else "", ' u="sng"' if underline else "",
               ' strike="sngStrike"' if strike else "", _color(color, "0F172A"), face, escape(text)))


#: A hard shadow, as the app's pictures cast one under a shape or a note:
#: ink, unblurred, down and right, so its distance is the diagonal of the
#: offset (a square root, the one call the painter's rule allows).
def _hard_shadow(sheet: "_Sheet") -> str:
    return ('<a:effectLst><a:outerShdw blurRad="0" dist="%d" dir="2700000" algn="tl" rotWithShape="0">'
            '<a:srgbClr val="%s"/></a:outerShdw></a:effectLst>'
            % (sheet.size(math.sqrt(2 * own_module.SHADOW * own_module.SHADOW)), _hex(own_module.INK, "2E2A25")))


def _paragraph(runs: str, align: str, bullet: int = 0) -> str:
    """A paragraph, and with `bullet` (its indent, in EMU) a list's item:
    a bullet at the margin and the words past it."""
    if bullet:
        return '<a:p><a:pPr marL="%d" indent="-%d" algn="%s"><a:buChar char="•"/></a:pPr>%s</a:p>' % (
            bullet, bullet, align, runs)
    return '<a:p><a:pPr algn="%s"/>%s</a:p>' % (align, runs)


def _boundary_xml(shape_id: int, b, sheet: _Sheet) -> str:
    x1, y1, x2, y2 = b.box
    w, h = x2 - x1, y2 - y1
    radius = round_rect_radius(w, h)
    adj = int(round(radius / max(min(w, h), 1) * 100000))
    text = " ".join(b.lines)
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>'
            '%s<a:ln w="%d">%s%s</a:ln></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="0" anchor="t"/><a:lstStyle/>%s'
            '</p:txBody></p:sp>'
            % (shape_id, escape("Boundary %s" % b.id), sheet.x(x1), sheet.y(y1), sheet.size(w), sheet.size(h), adj,
               _color(b.fill, "F3F5FB"), sheet.line(b.width), _color(b.stroke, "8F9BB5"), _dash(b.dash),
               sheet.size(12), sheet.size(6), sheet.size(6),
               _paragraph(_run(text, sheet.font(11), b.ink, True), "l")))


def _node_xml(shape_id: int, n: SceneNode, sheet: _Sheet) -> str:
    alpha = 0.55 if n.faded else 1.0
    paragraphs = _paragraph(_run(n.label, sheet.font(12), n.ink, True), "ctr")
    if n.tech:
        paragraphs += _paragraph(_run(n.tech, sheet.font(8), INK_SOFT, False), "ctr")
    inset = sheet.size(4)
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:custGeom><a:avLst/>%s<a:ahLst/>%s<a:rect l="0" t="0" r="w" b="h"/><a:pathLst>%s</a:pathLst></a:custGeom>'
            '%s<a:ln w="%d">%s%s</a:ln></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="%d" anchor="ctr">'
            '<a:normAutofit/></a:bodyPr><a:lstStyle/>%s</p:txBody></p:sp>'
            % (shape_id, escape(n.label or n.id), sheet.x(n.x - n.w / 2), sheet.y(n.y - n.h / 2), sheet.size(n.w),
               sheet.size(n.h), GUIDES, SITES, node_path(n.shape, n.w, n.h),
               _color(n.fill, "FFFFFF", alpha), sheet.line(n.width), _color(n.stroke, "8F9BB5", alpha), _dash(n.dash),
               inset, inset, inset, inset, paragraphs))


#: Two points closer than this, in pixels, are one; a run shorter is none.
EPS = 0.5
BENT = {2: "bentConnector2", 3: "bentConnector3", 4: "bentConnector4", 5: "bentConnector5"}


def _runs(pts: Sequence[Point]) -> Tuple[List[Point], List[str]]:
    """The route as axis-aligned runs: consecutive points closer than
    `EPS` are one, and a run that keeps the direction of the one before it
    is folded into it; the kind of each run, `h`, `v`, or `x` for one that
    is neither."""
    points: List[Point] = []
    for p in pts:
        if not points or abs(p[0] - points[-1][0]) > EPS or abs(p[1] - points[-1][1]) > EPS:
            points.append(p)
    kinds: List[str] = []
    kept: List[Point] = points[:1]
    for p in points[1:]:
        a = kept[-1]
        dx, dy = abs(p[0] - a[0]), abs(p[1] - a[1])
        kind = "h" if dy <= EPS else "v" if dx <= EPS else "x"
        if kinds and kinds[-1] == kind and kind != "x":
            kept[-1] = p
        else:
            kept.append(p)
            kinds.append(kind)
    return kept, kinds


def connector(pts: Sequence[Point]) -> Tuple[str, int, bool, bool, Box, List[int]]:
    """The preset connector that draws this route, as PowerPoint stores one:
    its preset, its rotation, its flips, the box of its unrotated geometry
    (x, y, w, h in pixels) and its adjustments in hundred-thousandths.

    PowerPoint refuses a connector with a geometry of its own, so a route
    is one of the presets: a straight line, or an elbow of two to five
    axis-aligned runs. A preset's path always leaves its first corner
    along the horizontal and arrives at the opposite corner, so a route
    that leaves along the vertical is the same preset turned a quarter
    clockwise, and one that arrives above or to the left of where it left
    is flipped. Each bend sits at an adjustment measured from the start
    along the run it ends. A route with more runs than the presets have,
    one that is not axis-aligned (a curve, a free edge), or one that comes
    back to the line it left on, is drawn straight; a reviewer who moves a
    box gets PowerPoint's own elbows either way."""
    points, kinds = _runs(pts)
    q0, qn = points[0], points[-1]
    vx, vy = min(q0[0], qn[0]), min(q0[1], qn[1])
    vw, vh = abs(qn[0] - q0[0]), abs(qn[1] - q0[1])
    straight = ("straightConnector1", 0, qn[0] < q0[0], qn[1] < q0[1], (vx, vy, vw, vh), [])
    n = len(kinds)
    if n < 2 or n > 5 or "x" in kinds or vw <= EPS or vh <= EPS:
        return straight
    if kinds[0] == "h":
        rot, box = 0, (vx, vy, vw, vh)
        flip_h, flip_v = qn[0] < q0[0], qn[1] < q0[1]
        first = 0  # the first bend is measured along x
    else:
        # Turned a quarter clockwise: the unrotated box has the visual
        # height for its width, about the same center, and the first corner
        # of the geometry lands top right; flipped horizontally it lands
        # bottom right, vertically top left.
        rot = 5400000
        cx, cy = vx + vw / 2, vy + vh / 2
        box = (cx - vh / 2, cy - vw / 2, vh, vw)
        flip_h, flip_v = qn[1] < q0[1], qn[0] > q0[0]
        first = 1
    # Each bend sits at the end of its run, measured from the start along
    # the axis the run follows, which alternates from the first.
    adjustments = []
    for i in range(n - 2):
        axis = (first + i) % 2
        extent = vw if axis == 0 else vh
        adjustments.append(int(round(abs(points[i + 1][axis] - q0[axis]) / extent * 100000)))
    return BENT[n], rot, flip_h, flip_v, box, adjustments


def _edge_xml(shape_id: int, e: SceneEdge, source_id: int, source: SceneNode, target_id: int, target: SceneNode,
              sheet: _Sheet, layered: bool) -> str:
    pts = e.points
    prst, rot, flip_h, flip_v, (bx, by, bw, bh), adjustments = connector(pts)
    xfrm = "".join([' rot="%d"' % rot if rot else "", ' flipH="1"' if flip_h else "", ' flipV="1"' if flip_v else ""])
    adj = "".join('<a:gd name="adj%d" fmla="val %d"/>' % (i + 1, a) for i, a in enumerate(adjustments))
    return ('<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="%d" name="%s"/><p:cNvCxnSpPr>'
            '<a:stCxn id="%d" idx="%d"/><a:endCxn id="%d" idx="%d"/></p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr>'
            '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="%s"><a:avLst>%s</a:avLst></a:prstGeom><a:noFill/>'
            '<a:ln w="%d" cap="rnd">%s%s<a:round/>%s</a:ln>'
            '</p:spPr></p:cxnSp>'
            % (shape_id, escape("Connector %s" % e.id), source_id, site(source, pts[0]), target_id,
               site(target, pts[-1]), xfrm, sheet.x(bx), sheet.y(by), sheet.extent(bw), sheet.extent(bh), prst, adj,
               sheet.line(1.6 if layered else 1.3), _color(EDGE, "7B8798", 1.0 if layered else 0.45), _dash(e.style),
               "" if e.kind in HEADLESS else '<a:tailEnd type="triangle" w="med" len="med"/>'))


def _label_xml(shape_id: int, e: SceneEdge, sheet: _Sheet) -> str:
    x1, y1, x2, y2 = e.label_box
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>%s<a:ln w="%d">%s</a:ln></p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>%s'
            '</p:txBody></p:sp>'
            % (shape_id, escape("Label %s" % e.id), sheet.x(x1), sheet.y(y1), sheet.size(x2 - x1), sheet.size(y2 - y1),
               _color(LABEL_FILL, LABEL_FILL, 0.96), HAIRLINE, _color(LABEL_LINE, LABEL_LINE),
               _paragraph(_run(e.label, sheet.font(10), LABEL_INK, False), "ctr")))


def _fill(color: str, opacity: float = 1.0) -> str:
    return "<a:noFill/>" if not color or color == "none" else _color(color, "FFFFFF", opacity)


def own_path(shape: str, w: float, h: float) -> str:
    """A shape of the diagram's own as a DrawingML path, from the same
    fractions of its box the picture draws it by (`annotations.PATHS`)."""
    parts = []
    for op in own_module.PATHS.get(shape) or own_module.PATHS["rectangle"]:
        if op[0] == "Z":
            parts.append("<a:close/>")
            continue
        pts = [(op[i] * w * K, op[i + 1] * h * K) for i in range(1, len(op), 2)]
        if op[0] == "M":
            parts.append(_move(*pts[0]))
        elif op[0] == "L":
            parts.append(_line(*pts[0]))
        elif op[0] == "Q":
            parts.append(_quad(pts[0][0], pts[0][1], pts[1][0], pts[1][1]))
        else:
            parts.append("<a:cubicBezTo>%s%s%s</a:cubicBezTo>" % (_pt(*pts[0]), _pt(*pts[1]), _pt(*pts[2])))
    return '<a:path w="%d" h="%d">%s</a:path>' % (int(round(w * K)), int(round(h * K)), "".join(parts))


def _outline(o: Own, sheet: _Sheet) -> str:
    return ("<a:ln><a:noFill/></a:ln>" if o.edge == "none" else '<a:ln w="%d">%s%s</a:ln>' % (
        sheet.line(o.weight), _color(o.edge, "A39C8D"), _dash("dotted" if o.dotted else "dashed" if o.dashed else "")))


def _own_xml(shape_id: int, o: Own, sheet: _Sheet) -> str:
    """A frame, note, text or shape of the diagram's own: its outline, its
    fill and edge, and its words where the canvas sets them, a frame's name
    in its corner, a note's at its top, a shape's in its middle."""
    if o.look == "tiles" and o.role == "shape" and o.tint:
        return _tile_xml(shape_id, o, sheet)
    x1, y1, x2, y2 = o.box
    w, h = x2 - x1, y2 - y1
    if o.corners:
        # roundRect's adjustment is the radius over the shorter side, at most
        # a half.
        geometry = ('<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>'
                    % min(50000, int(round(o.corners / max(min(w, h), 1) * 100000))))
    elif o.role == "shape" and o.shape != "rounded":
        geometry = ('<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="w" b="h"/>'
                    '<a:pathLst>%s</a:pathLst></a:custGeom>' % own_path(o.shape, w, h))
    else:
        geometry = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    edge = _outline(o, sheet)
    px, py = own_module.PADDING.get(o.role, (8, 8))
    middle = o.role == "shape"
    # Its plain icon is a shape of its own over its name (_icon_xml): the
    # name moves down by the room the icon takes.
    placed = own_module.icon_place(o)
    down = placed[5] if placed is not None else 0.0
    ink = own_module.TEXT_INK if o.role == "text" else o.words
    lines = o.label.split("\n") if o.label else [""]
    # Where the words sit, and how they are set (V16's words toolbar).
    algn = "l" if o.listed else {"left": "l", "center": "ctr", "right": "r"}.get(o.align, "ctr" if middle else "l")
    dress = {"italic": o.italic, "underline": o.underline, "strike": o.strike}
    if middle:
        # The name in the display face, bold; the rest a caption under it.
        caption = own_module.CAPTION_INK if o.words == own_module.INK else o.words
        kept = [p for p in lines if p.strip()] or [""]
        paragraphs = _paragraph(_run(kept[0], sheet.font(o.size), ink, True, "Libre Franklin", **dress), algn) + "".join(
            _paragraph(_run(p, sheet.font(o.size - own_module.CAPTION_STEP), caption, o.bold, **dress), algn)
            for p in kept[1:])
    else:
        bullet = sheet.size(o.size) if o.listed else 0
        paragraphs = "".join(_paragraph(_run(line, sheet.font(o.size), ink, o.role == "frame" or o.bold, **dress),
                                        algn, bullet if line.strip() else 0) for line in lines)
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>%s%s%s</p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="%d" anchor="%s"/><a:lstStyle/>%s'
            '</p:txBody></p:sp>'
            % (shape_id, escape("%s %s" % (o.role.capitalize(), o.key)),
               # Clockwise, in sixty-thousandths of a degree, about its middle.
               ' rot="%d"' % int(round((o.rotate % 360) * 60000)) if o.rotate else "", sheet.x(x1), sheet.y(y1),
               sheet.size(w),
               sheet.size(h), geometry, _fill(o.fill, o.opacity), edge + (_hard_shadow(sheet) if o.shadow else ""),
               sheet.size(px), sheet.size(py + down), sheet.size(px),
               sheet.size(py), "ctr" if middle else "t", paragraphs))


def own_parts(o: Own) -> List[Own]:
    """A shape the slide has no one shape for, as the parts it draws it in:
    a lifeline its head and the dashed line down from it; an entity its
    box, the band its name is in and its columns under the band, at the
    left; an event or a gateway its outline and its words under it. Any
    other is itself. Drawn as one shape each, PowerPoint filled a lifeline
    from head to foot, set an entity's columns in the middle with no band,
    and wrapped an event's name a syllable a line inside its circle."""
    if o.role != "shape" or o.corners or (o.look == "tiles"):
        return [o]
    x1, y1, x2, y2 = o.box
    plain = dict(source="", target="", from_at=(), to_at=(), labels=(), link="")
    if o.shape == "lifeline":
        head = min(own_module.LIFE_HEAD, y2 - y1)
        mid = (x1 + x2) / 2
        return [o._replace(shape="rectangle", box=(x1, y1, x2, y1 + head)),
                o._replace(key=o.key + "~line", role="line", shape="", label="", box=(mid, y1 + head, mid, y2),
                           points=((mid, y1 + head), (mid, y2)), ends="none", heads=("none", "none"), dashed=True,
                           dotted=False, route="straight", shadow=False, rotate=0.0, **plain)]
    if o.shape == "entity":
        head = min(own_module.ENTITY_HEAD, y2 - y1)
        lines = o.label.split("\n")
        rows = [" ".join(line.split()) for line in lines[1:] if line.strip()]
        parts = [o._replace(shape="rectangle", label=""),
                 o._replace(key=o.key + "~band", shape="rectangle", label=lines[0].strip() if lines else "",
                            box=(x1, y1, x2, y1 + head), fill=own_module.BAND, shadow=False, link="", align="", icon="")]
        if rows and y2 - y1 > head:
            parts.append(o._replace(key=o.key + "~rows", role="text", shape="", label="\n".join(rows),
                                    box=(x1 + own_module.ENTITY_PAD - 2, y1 + head + own_module.ENTITY_GAP - 2,
                                         x2 - own_module.ENTITY_PAD + 2, y2),
                                    size=o.size - own_module.CAPTION_STEP, fill="none", edge="none", shadow=False,
                                    align="left", link="", bold=False))
        return parts
    if o.shape == "class" and o.tiers:
        # A class: its box in its fill with its shadow, the band its name is
        # in, and a box for each compartment, whose rows are its words. The
        # room each takes is terrane.uml's, so the slide is as tall as the
        # picture and the canvas; what does not fit is left off as theirs is.
        band = min(o.tiers[0], y2 - y1)
        gone = dict(link="", shadow=False, stereotype="", tiers=())
        parts = [o._replace(label="", link="", stereotype="", compartments=(), row_marks=()),
                 o._replace(key=o.key + "~band", shape="rectangle", box=(x1, y1, x2, y1 + band), fill=own_module.BAND,
                            shadow=False, link="", compartments=(), row_marks=(), tiers=())]
        down = y1 + band
        for i, (rows, marks, deep) in enumerate(zip(o.compartments, o.row_marks, o.tiers[1:])):
            if down + 0.5 >= y2:
                break
            parts.append(o._replace(key="%s~c%d" % (o.key, i), shape="rectangle", box=(x1, down, x2, min(down + deep, y2)),
                                    fill="none", label="", compartments=(rows,), row_marks=(marks,), **gone))
            down += deep
        return parts
    if o.shape in own_module.WORDS_UNDER and o.label.strip():
        over = own_module.TILE_WORDS_OVER + 20
        kept = [line for line in o.label.split("\n") if line.strip()]
        return [o._replace(label=""),
                o._replace(key=o.key + "~words", role="text", shape="", label="\n".join(kept),
                           box=(x1 - over, y2 + own_module.TILE_GAP - 2, x2 + over,
                                y2 + own_module.TILE_GAP + 2 + len(kept) * 2 * o.size * own_module.LEADING),
                           fill="none", edge="none", shadow=False, align="center", link="", bold=True)]
    return [o]


def _class_part_xml(shape_id: int, o: Own, sheet: _Sheet) -> str:
    """One part of a class (`own_parts`): its band, a compartment of its
    rows, or its box. The words are fitted to the box as the picture fits
    them, with an ellipsis; the rows' leading is the rows' height, so a
    compartment is as tall as `terrane.uml` says whatever face the viewer
    sets them in."""
    if not o.key.endswith("~band") and not o.compartments:
        return _own_xml(shape_id, o, sheet)
    x1, y1, x2, y2 = o.box
    m = default_metrics()
    room = max(1.0, x2 - x1 - 2 * CLASS_PAD)
    small = o.size - own_module.CAPTION_STEP
    if o.compartments:
        row = sheet.font(small * uml.ROW_LEADING)
        paragraphs = "".join(
            '<a:p><a:pPr algn="l"><a:lnSpc><a:spcPts val="%d"/></a:lnSpc></a:pPr>%s</a:p>' % (
                row, _run(m.fit(text, room, "Geist", 400, small), sheet.font(small), o.words, False,
                          italic="abstract" in mark, underline="static" in mark))
            for text, mark in zip(o.compartments[0], o.row_marks[0])) or _paragraph("", "l")
        fill, insets, anchor = _fill(o.fill, o.opacity), (CLASS_PAD, uml.COMPARTMENT_PAD, CLASS_PAD), "t"
    else:
        name = (o.label.split("\n")[0] if o.label else "").strip()
        # In ink whatever the fill: the band keeps its own pale color.
        paragraphs = (_paragraph(_run(o.stereotype, sheet.font(small), own_module.CAPTION_INK, False), "ctr")
                      if o.stereotype else "")
        paragraphs += _paragraph(_run(m.fit(name, room, own_module.NAME_FACE[0], own_module.NAME_FACE[1], o.size),
                                      sheet.font(o.size), own_module.INK, True, "Libre Franklin",
                                      italic=o.stereotype == uml.STEREOTYPES["abstract"]), "ctr")
        fill, insets, anchor = _color(own_module.BAND, "F3EEE5"), (0.0, 0.0, 0.0), "ctr"
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>%s%s</p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="%d" tIns="%d" rIns="%d" bIns="0" anchor="%s"/><a:lstStyle/>%s'
            '</p:txBody></p:sp>'
            % (shape_id, escape("Shape %s" % o.key), sheet.x(x1), sheet.y(y1), sheet.size(x2 - x1), sheet.size(y2 - y1),
               fill, _outline(o, sheet), sheet.size(insets[0]), sheet.size(insets[1]) if insets[1] else 0,
               sheet.size(insets[2]) if insets[2] else 0, anchor, paragraphs))


def _class_group_xml(take: Callable[[], int], o: Own, parts: Sequence[Own], sheet: _Sheet) -> str:
    """A class's parts as one group, so it moves and is picked as a class;
    its children are in the slide's own coordinates, the group's frame being
    the same box."""
    x1, y1, x2, y2 = o.box
    off, ext = (sheet.x(x1), sheet.y(y1)), (sheet.size(x2 - x1), sheet.size(y2 - y1))
    group = take()
    return ('<p:grpSp><p:nvGrpSpPr><p:cNvPr id="%d" name="%s"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/><a:chOff x="%d" y="%d"/>'
            '<a:chExt cx="%d" cy="%d"/></a:xfrm></p:grpSpPr>%s</p:grpSp>'
            % (group, escape("Class %s" % o.key), off[0], off[1], ext[0], ext[1], off[0], off[1], ext[0], ext[1],
               "".join(_class_part_xml(take(), part, sheet) for part in parts)))


def _icon_xml(shape_id: int, o: Own, sheet: _Sheet) -> str:
    """A shape's plain icon as a shape of line over it: every stroke of the
    icon walked into straight runs (iconpath), in the ink and at the place
    the picture draws it. Nothing where the shape carries none."""
    placed = own_module.icon_place(o)
    if placed is None:
        return ""
    markup, x, y, side, ink, _down = placed
    unit = 1000
    paths = "".join("%s%s%s" % (_move(pts[0][0] * unit, pts[0][1] * unit),
                                "".join(_line(px * unit, py * unit) for px, py in pts[1:]),
                                "<a:close/>" if closed else "") for pts, closed in strokes(markup))
    if not paths:
        return ""
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="w" b="h"/>'
            '<a:pathLst><a:path w="%d" h="%d" fill="none">%s</a:path></a:pathLst></a:custGeom><a:noFill/>'
            '<a:ln w="%d" cap="rnd">%s<a:round/></a:ln></p:spPr></p:sp>'
            % (shape_id, escape("Icon %s" % o.key), sheet.x(x), sheet.y(y), sheet.size(side), sheet.size(side),
               24 * unit, 24 * unit, paths, sheet.line(2 * side / 24), _color(ink, "211C18")))


def _tile_xml(shape_id: int, o: Own, sheet: _Sheet) -> str:
    """A shape as Icon tiles draw it: the tile, light at the top and deep
    at the foot, and its words under it, set past the tile's foot and left to
    run either side of it."""
    x1, y1, x2, y2 = own_module.tile_box(o.box)
    side = x2 - x1
    corners = own_module.TILE_ROUND if o.corners is None else o.corners
    radius = min(50000, int(round(corners / max(side, 1) * 100000)))
    def stop(color: str, fallback: str) -> str:
        if o.opacity >= 1:
            return '<a:srgbClr val="%s"/>' % _hex(color, fallback)
        return '<a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr>' % (_hex(color, fallback),
                                                                        int(round(o.opacity * 100000)))

    fill = ('<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0">%s</a:gs><a:gs pos="100000">%s</a:gs></a:gsLst>'
            '<a:lin ang="5400000" scaled="0"/></a:gradFill>' % (stop(o.tint[0], "6E7683"), stop(o.tint[1], "3B4049")))
    kept = [p for p in o.label.split("\n") if p.strip()] or [""]
    dress = {"italic": o.italic, "underline": o.underline, "strike": o.strike}
    paragraphs = _paragraph(_run(kept[0], sheet.font(o.size), own_module.TILE_INK, True, **dress), "ctr") + "".join(
        _paragraph(_run(p, sheet.font(o.size - own_module.CAPTION_STEP), own_module.TILE_CAPTION, o.bold, **dress),
                   "ctr") for p in kept[1:])
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>%s'
            '<a:ln><a:noFill/></a:ln></p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="%d" rIns="0" bIns="0" anchor="t"/><a:lstStyle/>%s'
            '</p:txBody></p:sp>'
            % (shape_id, escape("Shape %s" % o.key),
               ' rot="%d"' % int(round((o.rotate % 360) * 60000)) if o.rotate else "", sheet.x(x1), sheet.y(y1),
               sheet.size(side), sheet.size(side), radius, fill,
               sheet.size(side + (o.box[3] - y2) + own_module.TILE_GAP), paragraphs))


#: The heads PowerPoint draws at a line's end itself, by DrawingML's line
#: ends; the slide draws the rest from the picture's glyphs, as a shape of
#: their own at the end, the line stopping where the picture stops it.
DML_HEADS = {"arrow": "triangle", "triggering": "triangle", "flow": "triangle", "assignment": "triangle",
             "open-arrow": "arrow", "depends-on": "arrow", "serving": "arrow", "access": "arrow",
             "dot": "oval", "made-of": "diamond"}


def _head_xml(take: Callable[[], int], key: str, parts: Sequence[Tuple[str, Tuple[Tuple[float, float], ...], float]],
              o: Own, sheet: _Sheet) -> str:
    """A head DrawingML has no line end for, as one shape of paths: its
    filled parts in the line's ink, the rest drawn round as heavy as it."""
    xs = [p[0] + s * r for _, at, r in parts for p in at for s in (-1, 1)]
    ys = [p[1] + s * r for _, at, r in parts for p in at for s in (-1, 1)]
    bx1, by1 = min(xs), min(ys)
    w, h = max(max(xs) - bx1, EPS), max(max(ys) - by1, EPS)
    paths = []
    for kind, at, r in parts:
        rel = [((x - bx1) * K, (y - by1) * K) for x, y in at]
        if kind in ("dot", "ring"):
            body = _move(rel[0][0] + r * K, rel[0][1]) + _arc(r * K, r * K, 0, 21600000) + "<a:close/>"
        else:
            body = _move(*rel[0]) + "".join(_line(x, y) for x, y in rel[1:]) + (
                "<a:close/>" if kind in ("fill", "hollow") else "")
        paths.append('<a:path w="%d" h="%d"%s>%s</a:path>' % (
            int(round(w * K)), int(round(h * K)), ' stroke="0"' if kind in ("fill", "dot") else ' fill="none"', body))
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="w" b="h"/>'
            '<a:pathLst>%s</a:pathLst></a:custGeom>%s<a:ln w="%d" cap="rnd">%s<a:round/></a:ln></p:spPr></p:sp>'
            % (take(), escape("Head %s" % key), sheet.x(bx1), sheet.y(by1), sheet.extent(w), sheet.extent(h),
               "".join(paths), _color(o.edge, "5B6577"), sheet.line(o.weight), _color(o.edge, "5B6577")))


def _own_line_xml(take: Callable[[], int], o: Own, sheet: _Sheet) -> List[str]:
    """A line of the diagram's own as a path of its own, through the turns
    the picture draws it by, with its heads; and its words on a card at its
    middle. A line is a path here, not a connector: PowerPoint refuses a
    connector with a geometry of its own, and the canvas's line follows no
    preset."""
    pts = list(o.points)
    # A head DrawingML draws no end for is a shape of its own, the line
    # stopping short of it where the picture stops it; its words sit where
    # the picture sets them, from the line's own ends.
    path, drawn = list(pts), []
    for i, head, (tip, toward) in ((0, o.heads[0], (pts[0], pts[-1] if len(pts) < 2 else pts[1])),
                                   (-1, o.heads[1], (pts[-1], pts[0] if len(pts) < 2 else pts[-2]))):
        if head != "none" and head not in DML_HEADS:
            stop, parts = own_module.head_parts(tip, toward, head)
            path[i] = stop
            drawn.append(parts)
    bx1, by1 = min(p[0] for p in path), min(p[1] for p in path)
    w, h = max(max(p[0] for p in path) - bx1, EPS), max(max(p[1] for p in path) - by1, EPS)
    rel = [((x - bx1) * K, (y - by1) * K) for x, y in path]
    parts = [_move(*rel[0])]
    if o.route == "curved" and len(rel) > 2:
        # A quadratic through each turn to the middle of the next piece, as
        # the picture draws maxGraph's curve.
        for i in range(1, len(rel) - 2):
            parts.append(_quad(rel[i][0], rel[i][1], (rel[i][0] + rel[i + 1][0]) / 2, (rel[i][1] + rel[i + 1][1]) / 2))
        parts.append(_quad(rel[-2][0], rel[-2][1], rel[-1][0], rel[-1][1]))
    elif o.turns == "rounded" and len(rel) > 2:
        # Its turns rounded as the picture rounds them, in the path's units.
        parts = [_move(*rel[0])] + [_line(*op[1]) if op[0] == "L" else _quad(op[1][0], op[1][1], op[2][0], op[2][1])
                                    for op in own_module.rounded(rel, own_module.ROUND_TURN * K)[1:]]
    else:
        parts.extend(_line(x, y) for x, y in rel[1:])
    heads = "".join('<a:%s type="%s" w="sm" len="sm"/>' % (tag, DML_HEADS[head])
                    for tag, head in (("headEnd", o.heads[0]), ("tailEnd", o.heads[1])) if head in DML_HEADS)
    out = [('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="w" b="h"/>'
            '<a:pathLst><a:path w="%d" h="%d" fill="none">%s</a:path></a:pathLst></a:custGeom><a:noFill/>'
            '<a:ln w="%d" cap="rnd">%s%s<a:round/>%s</a:ln></p:spPr></p:sp>'
            % (take(), escape("Line %s" % o.key), sheet.x(bx1), sheet.y(by1), sheet.extent(w), sheet.extent(h),
               int(round(w * K)), int(round(h * K)), "".join(parts), sheet.line(o.weight), _color(o.edge, "5B6577"),
               _dash("dotted" if o.dotted else "dashed" if o.dashed else ""), heads))]
    out.extend(_head_xml(take, o.key, parts, o, sheet) for parts in drawn)
    # Its words on cards: its middle's halfway along it, its start's and its
    # end's a share in from each end, as the picture sets them.
    placed = {} if o.end_words else dict(o.labels)
    cards = [(o.label, own_module._halfway(pts))] + [
        (placed.get(place, ""), own_module.along(pts, share))
        for place, share in (("start", own_module.END_LABELS_AT), ("end", 1 - own_module.END_LABELS_AT))]
    for label, (cx, cy) in cards:
        if not label:
            continue
        # The card's width from the words at Geist's average width, as the
        # slide has no measure of its own; a little room either way.
        lw, lh = len(label) * o.size * 0.56 + 8, o.size + 6
        out.append('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                   '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
                   '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>%s<a:ln w="%d">%s</a:ln></p:spPr>'
                   '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>%s'
                   '</p:txBody></p:sp>'
                   % (take(), escape("Label %s" % o.key), sheet.x(cx - lw / 2), sheet.y(cy - lh / 2),
                      sheet.size(lw), sheet.size(lh), _color("FFFDF8", "FFFDF8"), HAIRLINE, _color("2E2A25", "2E2A25"),
                      _paragraph(_run(label, sheet.font(o.size), own_module.INK, False), "ctr")))
    # A relationship's role and multiplicity are plain words where the
    # picture sets them, not a card: on the class's side of the line, so a
    # face wider than the picture's grows away from the class.
    for place, said, (bx1, by1, bx2, by2) in o.end_words:
        tip = pts[0] if place == "start" else pts[-1]
        out.append('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
                   '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
                   '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
                   '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>%s'
                   '</p:txBody></p:sp>'
                   % (take(), escape("Words %s~%s" % (o.key, place)), sheet.x(bx1), sheet.y(by1), sheet.size(bx2 - bx1),
                      sheet.size(by2 - by1),
                      _paragraph(_run(said, sheet.font(o.size), own_module.CAPTION_INK, False),
                                 "r" if (bx1 + bx2) / 2 < tip[0] else "l")))
    return out


def scene_links(scene: Scene) -> List[str]:
    """The addresses the diagram's own link to, each once, in drawing
    order: a slide's hyperlinks, `rIdLink1` on (`pptx.Slide.hyperlinks`)."""
    out: List[str] = []
    for o in scene.own:
        if o.link and o.link not in out:
            out.append(o.link)
    return out


def _hyperlinked(xml: str, o: Own, links: Sequence[str]) -> str:
    """A shape that links somewhere opens it when it is clicked in a slide
    show: its first non-visual properties carry the slide's hyperlink."""
    if not o.link:
        return xml
    click = '><a:hlinkClick r:id="rIdLink%d"/></p:cNvPr>' % (list(links).index(o.link) + 1)
    return re.sub(r"(<p:cNvPr [^>]*?)/>", lambda m: m.group(1) + click, xml, count=1)


def marked_tiles(scene: Scene, box: Box) -> List[Tuple[Own, object, Tuple[float, float, float, float]]]:
    """Each tile that carries a provider's or vendor's own mark, with the
    mark's file and the tile's place on the slide in inches: the deck puts
    a picture of the mark there (`pack`), a slide having no SVG of its own."""
    from ..icons import mark_file

    sheet = _Sheet(scene.extent, box)
    out = []
    for o in scene.own:
        mark = mark_file(o.icon) if o.role == "shape" and o.look == "tiles" and o.icon else None
        if mark is None:
            continue
        x1, y1, x2, y2 = own_module.tile_box(o.box)
        out.append((o, mark, (sheet.x(x1) / EMU, sheet.y(y1) / EMU, sheet.size(x2 - x1) / EMU, sheet.size(y2 - y1) / EMU)))
    return out


def slide_shapes(scene: Scene, box: Box, first_id: int, marks: bool = False) -> List[str]:
    """The scene as slide shapes, one XML element each, in drawing order:
    boundaries, then edges with their labels, then nodes; `box` is where
    they go on the slide, in inches, and the ids run up from `first_id`."""
    sheet = _Sheet(scene.extent, box)
    out: List[str] = []
    next_id = first_id

    def take() -> int:
        nonlocal next_id
        next_id += 1
        return next_id - 1

    # The diagram's own goes where the canvas stacks it: a frame on the bare
    # sheet under everything, one in a boundary on it, the rest over all.
    links = scene_links(scene)

    def own_layer(layer: object) -> None:
        for o in scene.own:
            if o.role != "line" and o.layer == layer and not (o.look == "tiles" and o.role == "shape"):
                if o.role == "shape" and o.shape == "class" and o.tiers:
                    out.append(_hyperlinked(_class_group_xml(take, o, own_parts(o), sheet), o, links))
                    continue
                for part in own_parts(o):
                    if part.role == "line":
                        out.extend(_own_line_xml(take, part, sheet))
                    else:
                        out.append(_hyperlinked(_own_xml(take(), part, sheet), part, links))
                if own_module.icon_place(o) is not None:
                    out.append(_icon_xml(take(), o, sheet))

    own_layer("under")
    for index, b in enumerate(scene.boundaries):
        out.append(_boundary_xml(take(), b, sheet))
        own_layer(index)
    node_ids = {n.id: take() for n in scene.nodes}
    by_id = {n.id: n for n in scene.nodes}
    node_xml = {n.id: _node_xml(node_ids[n.id], n, sheet) for n in scene.nodes}
    for e in scene.edges:
        if e.source not in by_id or e.target not in by_id or len(e.points) < 2:
            continue
        out.append(_edge_xml(take(), e, node_ids[e.source], by_id[e.source], node_ids[e.target], by_id[e.target],
                             sheet, scene.layered))
        if e.label and e.label_box is not None:
            out.append(_label_xml(take(), e, sheet))
    for n in scene.nodes:
        out.append(node_xml[n.id])
    own_layer("over")
    for o in scene.own:
        if o.role == "line" and len(o.points) >= 2:
            out.extend(_own_line_xml(take, o, sheet))
    # As tiles, every tile over the lines, its words under it unbroken. A
    # tile whose mark the deck draws as a picture (`marks`) is left bare for
    # it, as the picture draws no tile behind a mark.
    bare = {o.key for o, _mark, _at in marked_tiles(scene, box)} if marks else set()
    for o in scene.own:
        if o.look == "tiles" and o.role == "shape":
            xml = _own_xml(take(), o, sheet)
            if o.key in bare:
                at, end = xml.index("<a:gradFill"), xml.index("</a:gradFill>") + len("</a:gradFill>")
                xml = xml[:at] + "<a:noFill/>" + xml[end:]
            out.append(_hyperlinked(xml, o, links))
            if own_module.icon_place(o) is not None:
                out.append(_icon_xml(take(), o, sheet))
    return out
